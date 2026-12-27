"""`pywui ci` and `pywui release`."""

import json
import re
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from socketserver import TCPServer  # not HTTPServer: it asks the DNS, slow on a Mac
from typing import Any

import pytest
from pywui_cli import ci, legacy
from pywui_cli.ci import CiError
from pywui_cli.cli import main

APP = """productName = "My App"
version = "0.1.0"
identifier = "com.example.my-app"
"""


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    package = tmp_path / "src-python" / "my_app"
    package.mkdir(parents=True)
    (package / "app.toml").write_text(APP)
    (tmp_path / "package.json").write_text(
        '{\n  "name": "x",\n  "version": "0.0.0"\n}\n'
    )
    (tmp_path / "package-lock.json").write_text("{}")
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "my-app"\nversion = "0.1.0"\n\n'
        '[build-system]\nrequires = []\n\n[tool.pywui]\napp = "my_app:main"\n'
    )
    for command in (
        ["init", "-q", "-b", "main"],
        ["config", "user.email", "a@b.c"],
        ["config", "user.name", "Ada"],
        ["config", "commit.gpgsign", "false"],
        ["add", "."],
        ["commit", "-qm", "first"],
    ):
        subprocess.run(["git", *command], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def git(root: Path, *command: str) -> str:
    return subprocess.run(
        ["git", *command], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def test_the_files(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    yaml = pytest.importorskip("yaml")
    assert main(["ci"]) == 0  # no remote: GitHub
    path = project / ".github" / "workflows" / "release.yml"
    text = path.read_text("utf-8")
    assert "@@" not in text
    jobs = yaml.safe_load(text)["jobs"]
    assert list(jobs) == ["computer", "android", "release"]
    assert jobs["release"]["needs"] == ["computer", "android"]
    systems = [m["name"] for m in jobs["computer"]["strategy"]["matrix"]["include"]]
    assert systems == [
        "macos-aarch64",
        "macos-x86_64",
        "linux-x86_64",
        "windows-x86_64",
    ]
    assert "npm ci" in text
    assert '--title "My App ' in text

    assert main(["ci"]) == 1  # not twice
    assert "--force" in capsys.readouterr().err
    (project / "pnpm-lock.yaml").write_text("")
    assert main(["ci", "--github", "--gitlab", "--no-android", "-f"]) == 0
    jobs = yaml.safe_load(path.read_text("utf-8"))["jobs"]
    assert list(jobs) == ["computer", "release"]
    assert {"run": "npm install -g pnpm"} in jobs["computer"]["steps"]
    lab = yaml.safe_load((project / ".gitlab-ci.yml").read_text("utf-8"))
    assert "android" not in lab
    assert "pnpm install" in lab["linux-x86_64"]["script"]
    assert "npm install -g pnpm" in lab["windows-x86_64"]["before_script"]
    assert main(["ci", "--gitlab", "-f"]) == 0
    lab = yaml.safe_load((project / ".gitlab-ci.yml").read_text("utf-8"))
    assert lab["android"]["artifacts"]["paths"] == ["built/"]


def test_the_provider_is_the_one_of_the_repository(project: Path) -> None:
    git(project, "remote", "add", "origin", "https://gitlab.com/me/my-app.git")
    assert ci.provider(project) == "gitlab"


def _built(root: Path) -> Path:
    def latest(system: str, target: str, name: str) -> None:
        url = f"https://example.com/{name}"
        entry = {"signature": f"s-{target}", "url": url}
        data = {"version": "0.1.0", "platforms": {target: entry}}
        (root / system / "latest.json").write_text(json.dumps(data))

    for name in (
        "macos-aarch64/macos/My App.app.tar.gz",
        "macos-aarch64/macos/My App.app.tar.gz.sig",
        "macos-aarch64/macos/My App_0.1.0.dmg",
        "macos-aarch64/macos/My App.app/Contents/lib/inside.deb",
        "macos-x86_64/macos/My App.app.tar.gz",
        "macos-x86_64/macos/My App_0.1.0.dmg",
        "linux-x86_64/appimage/my-app_0.1.0_x86_64.AppImage",
        "linux-x86_64/deb/my-app_0.1.0_amd64.deb",
        "windows-x86_64/nsis/My App_0.1.0_x64-setup.exe",
        "windows-x86_64/app/My App/My App.exe",
        "android/app-release.apk",
        "android/app-release.aab",
    ):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    latest("macos-aarch64", "darwin-aarch64", "My%20App.app.tar.gz")
    latest("macos-x86_64", "darwin-x86_64", "My%20App.app.tar.gz")
    latest("linux-x86_64", "linux-x86_64", "my-app_0.1.0_x86_64.AppImage")
    latest("windows-x86_64", "windows-x86_64", "My%20App_0.1.0_x64-setup.exe")
    return root


def test_collect(project: Path) -> None:
    built = _built(project / "built")
    assert main(["ci", "collect", str(built), "release"]) == 0
    names = {p.name for p in (project / "release").iterdir()}
    assert names == {
        "latest.json",
        "My.App_aarch64.app.tar.gz",
        "My.App_aarch64.app.tar.gz.sig",
        "My.App_x86_64.app.tar.gz",
        "My.App_0.1.0_aarch64.dmg",
        "My.App_0.1.0_x86_64.dmg",
        "my-app_0.1.0_x86_64.AppImage",
        "my-app_0.1.0_amd64.deb",
        "My.App_0.1.0_x64-setup.exe",
        "My.App_0.1.0_android.apk",
        "My.App_0.1.0_android.aab",
    }
    platforms = json.loads((project / "release" / "latest.json").read_text())[
        "platforms"
    ]
    assert set(platforms) == {
        *("darwin-aarch64", "darwin-x86_64", "linux-x86_64", "windows-x86_64")
    }
    for entry in platforms.values():  # each address is a file of the release
        assert entry["url"].rpartition("/")[2] in names
    with pytest.raises(CiError, match="nothing in"):
        ci.collect(project / "nowhere", project / "out")


def test_gitlab_release(project: Path) -> None:
    calls: list[tuple[str, str, bytes]] = []

    class Server(BaseHTTPRequestHandler):
        def _answer(self) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            assert self.headers["JOB-TOKEN"] == "secret"
            calls.append((self.command, self.path, body))
            self.send_response(403 if "refused" in self.path else 201)
            self.end_headers()

        do_PUT = do_POST = _answer  # noqa: N815

        def log_message(self, format: str, *args: Any) -> None: ...  # noqa: A002

    files = project / "release"
    files.mkdir()
    (files / "app.deb").write_bytes(b"deb")
    (files / "latest.json").write_bytes(b"{}")
    with TCPServer(("127.0.0.1", 0), Server) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {
            "CI_API_V4_URL": f"http://127.0.0.1:{server.server_address[1]}/api/v4",
            "CI_PROJECT_ID": "7",
            "CI_PROJECT_URL": "https://gitlab.com/me/app",
            "CI_COMMIT_TAG": "v0.1.0",
            "CI_JOB_TOKEN": "secret",
        }
        url = ci.gitlab_release(files, env, title="App")
        (files / "refused.deb").write_bytes(b"")
        with pytest.raises(CiError, match="403"):
            ci.gitlab_release(files, env, title="App")
        server.shutdown()
    assert url == "https://gitlab.com/me/app/-/releases/v0.1.0"
    assert calls[0] == (
        "PUT",
        "/api/v4/projects/7/packages/generic/app/0.1.0/app.deb",
        b"deb",
    )
    method, path, body = calls[2]
    assert (method, path) == ("POST", "/api/v4/projects/7/releases")
    links = json.loads(body)["assets"]["links"]
    assert links[1]["direct_asset_path"] == "/latest.json"
    with pytest.raises(CiError, match="CI_API_V4_URL"):
        ci.gitlab_release(files, {}, title="App")


def test_release(
    project: Path,
    tmp_path_factory: pytest.TempPathFactory,
    capsys: pytest.CaptureFixture[str],
) -> None:
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "-q", "--bare")
    assert main(["release", "minor", "--yes"]) == 1
    assert "no remote" in capsys.readouterr().err
    git(project, "remote", "add", "origin", str(remote))
    assert main(["release", "minor"]) == 1  # nobody to answer
    assert "--yes" in capsys.readouterr().err
    assert (
        'version = "0.1.0"' in (project / "pyproject.toml").read_text()
    )  # nothing done

    assert main(["release", "minor", "--yes"]) == 0
    config = project / "src-python" / "my_app" / "app.toml"
    assert config.read_text() == APP.replace("0.1.0", "0.2.0")
    assert 'version = "0.2.0"' in (project / "pyproject.toml").read_text()
    assert json.loads((project / "package.json").read_text())["version"] == "0.2.0"
    assert git(project, "status", "--porcelain") == ""
    assert git(remote, "tag") == "v0.2.0"
    assert git(remote, "log", "-1", "--format=%s", "main") == "Release 0.2.0"
    assert main(["ci", "check-tag", "v0.2.0"]) == 0
    assert main(["ci", "check-tag", "v0.3.0"]) == 1

    assert main(["release", "0.2.0", "--yes"]) == 1
    assert "published once" in capsys.readouterr().err
    config.write_text(config.read_text() + "\n# not in git\n")
    assert main(["release", "patch", "--yes"]) == 1
    assert "commit your changes" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("current", "wanted", "expected"),
    [
        ("0.1.9", "patch", "0.1.10"),
        ("0.1.9", "minor", "0.2.0"),
        ("0.1.9", "major", "1.0.0"),
        ("1.0.0-beta.1", "v1.0.0", "1.0.0"),
    ],
)
def test_next_version(current: str, wanted: str, expected: str) -> None:
    assert ci.next_version(current, wanted) == expected


def test_wrong_versions() -> None:
    for current, wanted in (("0.1.0", "1.2"), ("0.1.0", "big"), ("0.1", "patch")):
        with pytest.raises(CiError):
            ci.next_version(current, wanted)


def test_secrets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def home_file(name: str) -> Path:
        return tmp_path / name

    monkeypatch.setattr(legacy, "home_file", home_file)
    found, missing = ci.secrets("my_app", updates=True, ask=lambda _: "typed")
    assert found == []
    assert len(missing) == 2
    (tmp_path / "my_app.key").write_text("key")
    (tmp_path / "my_app.keystore").write_bytes(b"\x00store")
    (tmp_path / "my_app.env").write_text(
        "PYWUI_ANDROID_KEYSTORE=/x\nPYWUI_ANDROID_KEYSTORE_PASSWORD='p w'\n"
    )
    found, missing = ci.secrets("my_app", updates=True, ask=lambda _: "typed")
    assert missing == []
    assert {s.name: s.value for s in found} == {
        "PYWUI_SIGNING_PRIVATE_KEY": "key",
        "PYWUI_SIGNING_PRIVATE_KEY_PASSWORD": "typed",
        "ANDROID_KEYSTORE": "AHN0b3Jl",
        "ANDROID_KEYSTORE_PASSWORD": "p w",
    }


@pytest.mark.skipif(shutil.which("actionlint") is None, reason="needs actionlint")
def test_actionlint(project: Path) -> None:
    assert main(["ci", "--github"]) == 0
    result = subprocess.run(
        ["actionlint"], cwd=project, capture_output=True, text=True, check=False
    )
    assert not re.search(r"error|:\d+:", result.stdout), result.stdout


def test_a_release_needs_git(tmp_path: Path) -> None:
    with pytest.raises(ci.CiError, match="not in git yet"):
        ci.release(
            tmp_path, tmp_path, tmp_path, "1.0.0", push=False, confirm=lambda _: True
        )
