"""`pywui ci` and `pywui release`: build the app on every system when a version is tagged.

The files for GitHub Actions and GitLab CI stay short: what is delicate is here, tested.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from importlib.metadata import version as installed
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

from pywui_cli import legacy
from pywui_cli.create import detect_manager

__all__ = [
    "CiError",
    "bump",
    "check_tag",
    "collect",
    "generate",
    "gitlab_release",
    "next_version",
    "provider",
    "release",
    "secrets",
]

_TEMPLATES = Path(__file__).parent / "templates" / "ci"
_VERSION = re.compile(r"\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?")
_FILES = {"github": ".github/workflows/release.yml", "gitlab": ".gitlab-ci.yml"}
# what a user downloads, and what the updates need
_SUFFIXES = (
    *(".dmg", ".app.tar.gz", ".AppImage", ".deb", ".rpm", "-setup.exe", ".msi"),
    *(".apk", ".aab"),
)


class CiError(Exception):
    """An error reported to the user without a traceback."""


def _run(*command: str, cwd: Path, data: str | None = None) -> str:
    result = subprocess.run(
        command, cwd=cwd, input=data, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        error = (result.stderr or result.stdout).strip()
        raise CiError(f"`{' '.join(command[:3])}` failed: {error}")
    return result.stdout.strip()


# --- the files of the CI ----------------------------------------------------------


def provider(root: Path) -> str | None:
    """`github` or `gitlab`, from the address of the repository."""
    result = subprocess.run(
        ["git", "remote", "-v"], cwd=root, capture_output=True, text=True, check=False
    )
    return next((name for name in _FILES if name in result.stdout), None)


def _javascript(manager: str, name: str, *, locked: bool) -> tuple[str, str]:
    """How the CI `name` gets the package manager, and installs the packages."""
    install = {
        "npm": "npm ci" if locked else "npm install",
        "pnpm": "pnpm install",
        "yarn": "yarn install",
        "bun": "bun install",
    }[manager]
    if name == "gitlab":
        get = "" if manager == "npm" else f"    - npm install -g {manager}\n"
        return get, install
    node = (
        "      - uses: actions/setup-node@v4\n        with:\n          node-version: 22"
    )
    if manager == "npm":
        return node, install
    # `corepack` is no longer in Node: from npm, on every system
    return f"{node}\n      - run: npm install -g {manager}", install


def generate(
    root: Path, frontend: Path, name: str, *, title: str, android: bool, force: bool
) -> Path:
    """Write the file of the CI `name` in the project; returns its path."""
    path = root / _FILES[name]
    if path.exists() and not force:
        raise CiError(f"{path} exists (use --force to replace it)")
    if (root / ".git").exists() is False:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if top and Path(top).resolve() != root.resolve():
            raise CiError(
                f"the repository starts at {top}: {_FILES[name]} only works there. Write it "
                "there yourself, with this project as the `working-directory`"
            )
    manager = detect_manager(frontend).name
    lock = (frontend / "package-lock.json").is_file()
    setup, install = _javascript(manager, name, locked=lock)
    text = (_TEMPLATES / f"{name}.yml").read_text("utf-8")
    phone = (_TEMPLATES / f"{name}-android.yml").read_text("utf-8") if android else ""
    if frontend != root:
        where = frontend.relative_to(root).as_posix()
        install = f"cd {shlex.quote(where)} && {install}"
        if name == "gitlab":  # the next lines run in the same shell
            install += " && cd -"
    values = {
        "ANDROID": phone,
        "SETUP_JS": setup,
        "INSTALL": install,
        "NEEDS": "computer, android" if android else "computer",
        "TITLE": re.sub(r"[^\w .-]", "", title),
        "VERSION": installed("pywui-cli").partition("+")[0],
    }
    for key, value in values.items():
        text = text.replace(f"@@{key}@@", value)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8", newline="\n")
    return path


def check_tag(tag: str, version: str) -> None:
    """Fail when a tag is not the version of the app: its updates would never end."""
    if tag.removeprefix("v") != version:
        raise CiError(
            f"the tag is {tag}, and the version of app.toml {version}: use `pywui release`"
        )


# --- the files of a release -----------------------------------------------------------


def _asset(name: str, system: str) -> str:
    """The name of a file in a release: with its system when it says nothing of it.

    Without spaces: GitHub makes them dots, and `latest.json` must have the final names.
    """
    name = name.replace(" ", ".")
    for suffix in (".app.tar.gz.sig", ".app.tar.gz", ".dmg"):
        if name.endswith(suffix) and system.startswith("macos-"):
            arch = system.removeprefix("macos-")
            stem = name.removesuffix(suffix)
            return name if arch in stem else f"{stem}_{arch}{suffix}"
    return name


def _merge(merged: dict[str, Any], manifest: Path, system: str) -> dict[str, Any]:
    """Add the `latest.json` of a system to those of the others."""
    data = json.loads(manifest.read_text("utf-8"))
    for entry in data["platforms"].values():
        base, _, name = entry["url"].rpartition("/")
        name = quote(_asset(unquote(name), system))
        entry["url"] = f"{base}/{name}" if base else name
    return {**data, "platforms": {**merged.get("platforms", {}), **data["platforms"]}}


def _published(system: Path) -> list[Path]:
    """What a system built that goes in the release."""
    return [
        path
        for path in sorted(system.rglob("*"))
        if path.is_file()
        and path.name.removesuffix(".sig").endswith(_SUFFIXES)
        # not what is inside an app
        and not any(d.name.endswith(".app") for d in path.relative_to(system).parents)
    ]


def collect(
    built: Path, out: Path, *, title: str = "app", version: str = ""
) -> list[Path]:
    """Gather what each system built (`built/<system>/...`) in `out`, ready to publish.

    One `latest.json` replaces those of the systems, so that one address serves the
    updates of all of them.
    """
    systems = sorted(d for d in built.iterdir() if d.is_dir()) if built.is_dir() else []
    if not systems:
        raise CiError(f"nothing in {built}")
    out.mkdir(parents=True, exist_ok=True)
    merged: dict[str, Any] = {}
    files: dict[str, Path] = {}
    phone = "_".join(filter(None, (title.replace(" ", "."), version, "android")))
    for system in systems:
        for manifest in sorted(system.rglob("latest.json")):
            merged = _merge(merged, manifest, system.name)
        for path in _published(system):
            name = _asset(path.name, system.name)
            if path.suffix in (".apk", ".aab"):
                test = "_test" if "debug" in path.stem else ""
                name = f"{phone}{test}{path.suffix}"
            if name in files:
                raise CiError(f"two files are named {name}: {files[name]} and {path}")
            files[name] = path
            shutil.copyfile(path, out / name)
    if merged:
        (out / "latest.json").write_text(json.dumps(merged, indent=2) + "\n", "utf-8")
    if not files:
        raise CiError(f"no bundle in {built}")
    return sorted(out.iterdir())


def gitlab_release(
    directory: Path, env: Mapping[str, str], *, title: str, description: str = ""
) -> str:
    """Publish the files of `directory` as the GitLab release of the tag, from its CI."""
    try:
        api = f"{env['CI_API_V4_URL']}/projects/{env['CI_PROJECT_ID']}"
        tag, token = env["CI_COMMIT_TAG"], env["CI_JOB_TOKEN"]
    except KeyError as e:
        raise CiError(f"no variable {e}: this runs in GitLab CI, for a tag") from None

    def call(method: str, url: str, data: bytes, kind: str) -> None:
        request = urllib.request.Request(url, data, method=method)
        request.add_header("JOB-TOKEN", token)
        request.add_header("Content-Type", kind)
        try:
            urllib.request.urlopen(request, timeout=600).close()
        except urllib.error.HTTPError as e:
            answer = e.read().decode("utf-8", "replace")[:500]
            raise CiError(f"GitLab refused {method} {url}: {e.code} {answer}") from None

    version = tag.removeprefix("v")
    links: list[dict[str, str]] = []
    for path in sorted(directory.iterdir()):
        url = f"{api}/packages/generic/app/{quote(version)}/{quote(path.name)}"
        call("PUT", url, path.read_bytes(), "application/octet-stream")
        # the address of the updates: .../-/releases/permalink/latest/downloads/latest.json
        links.append(
            {"name": path.name, "url": url, "direct_asset_path": f"/{path.name}"}
        )
    body = {
        "tag_name": tag,
        "name": f"{title} {version}",
        "description": description or f"{title} {version}",
        "assets": {"links": links},
    }
    call("POST", f"{api}/releases", json.dumps(body).encode(), "application/json")
    return f"{env.get('CI_PROJECT_URL', '')}/-/releases/{tag}"


# --- secrets ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Secret:
    """A secret of the CI; its value is never printed."""

    name: str
    value: str
    source: str


def _env_file(path: Path) -> dict[str, str]:
    pairs = (line.partition("=") for line in path.read_text("utf-8").splitlines())
    return {key: "".join(shlex.split(value)) for key, _, value in pairs if value}


def secrets(
    app: str, *, updates: bool, ask: Callable[[str], str]
) -> tuple[list[Secret], list[str]]:
    """The secrets found on this computer for the app, and what is missing."""
    found: list[Secret] = []
    missing: list[str] = []
    if updates:
        key = legacy.home_file(f"{app}.key")
        if key.is_file():
            password = ask(f"Password of {key} (empty for none): ")
            found += [
                Secret("PYWUI_SIGNING_PRIVATE_KEY", key.read_text("utf-8"), str(key)),
                Secret(
                    "PYWUI_SIGNING_PRIVATE_KEY_PASSWORD", password, "what you typed"
                ),
            ]
        else:
            missing.append(f"{key}: the key of the updates, `pywui signer generate`")
    store = legacy.home_file(f"{app}.keystore")
    if store.is_file() and store.with_suffix(".env").is_file():
        env = _env_file(store.with_suffix(".env"))
        password = next(v for k, v in env.items() if k.endswith("KEYSTORE_PASSWORD"))
        text = base64.b64encode(store.read_bytes()).decode()
        found += [
            Secret("ANDROID_KEYSTORE", text, str(store)),
            Secret(
                "ANDROID_KEYSTORE_PASSWORD", password, str(store.with_suffix(".env"))
            ),
        ]
    else:
        missing.append(f"{store}: the key of Android, `pywui android keystore`")
    return found, missing


def send(root: Path, name: str, secret: Secret) -> None:
    """Give a secret to the repository, through `gh` or `glab`; never on a command line."""
    if name == "github":
        _run("gh", "secret", "set", secret.name, cwd=root, data=secret.value)
    elif secret.value:  # GitLab refuses an empty variable
        _run("glab", "variable", "set", secret.name, cwd=root, data=secret.value)


def repository(root: Path, name: str) -> str:
    """The repository that `gh` or `glab` works on here."""
    tool = "gh" if name == "github" else "glab"
    if shutil.which(tool) is None:
        raise CiError(f"`{tool}` is needed to send the secrets, and to be logged in")
    if name == "github":
        return _run(
            *("gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"),
            cwd=root,
        )
    return _run("git", "remote", "get-url", "origin", cwd=root)


# --- `pywui release` -----------------------------------------------------------------------


def next_version(current: str, wanted: str) -> str:
    """The version `wanted`: a number, or `patch`, `minor`, `major` after `current`."""
    if wanted not in ("patch", "minor", "major"):
        number = wanted.removeprefix("v")
        if not _VERSION.fullmatch(number):
            raise CiError(
                f"a version is like 1.2.0, or patch, minor, major: not {wanted!r}"
            )
        return number
    if not _VERSION.fullmatch(current):
        raise CiError(
            f"the version {current!r} of app.toml is not like 1.2.0: give one"
        )
    numbers = [int(n) for n in current.partition("-")[0].split(".")]
    at = ("major", "minor", "patch").index(wanted)
    numbers = [*numbers[:at], numbers[at] + 1, *(0 for _ in numbers[at + 1 :])]
    return ".".join(map(str, numbers))


def bump(root: Path, config: Path, frontend: Path, version: str) -> list[Path]:
    """Write the version in `app.toml`, `pyproject.toml` and `package.json`."""
    changed: list[Path] = []
    toml = (r'(?m)^(version\s*=\s*)"[^"]*"', rf'\g<1>"{version}"')
    package = (r'(?m)^(\s*"version"\s*:\s*)"[^"]*"', rf'\g<1>"{version}"')
    for path, (pattern, new) in (
        (config, toml if config.suffix == ".toml" else package),
        (root / "pyproject.toml", toml),
        (frontend / "package.json", package),
    ):
        if not path.is_file():
            continue
        before = path.read_text("utf-8")
        after = re.sub(pattern, new, before, count=1)
        if after == before:
            if path == config and not re.search(pattern, before):
                raise CiError(f"no `version` in {path}")
            continue
        path.write_text(after, "utf-8")
        changed.append(path)
    return changed


def release(  # noqa: C901
    root: Path,
    config: Path,
    frontend: Path,
    version: str,
    *,
    push: bool,
    confirm: Callable[[str], bool],
) -> str | None:
    """Write the version, commit, tag, and push: the CI does the rest. Returns the tag."""
    tag = f"v{version}"
    if not any((folder / ".git").exists() for folder in (root, *root.parents)):
        raise CiError(
            "this project is not in git yet: put it on GitHub or GitLab first, see "
            "https://pywui.vercel.app/guide/ci"
        )
    if _run("git", "status", "--porcelain", "--untracked-files=no", cwd=root):
        raise CiError("commit your changes first: a release is made of what is in git")
    if _run("git", "tag", "--list", tag, cwd=root):
        raise CiError(f"the tag {tag} exists: a version is published once")
    branch = _run("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=root)
    remote = ""
    if push:
        remotes = _run("git", "remote", cwd=root).split()
        if not remotes:
            raise CiError("no remote repository: add one, or use --no-push")
        remote = "origin" if "origin" in remotes else remotes[0]
    what = f"commit and tag {tag}" + (
        f", and push {branch} to {remote}" if push else ""
    )
    if not confirm(f"{what}?"):
        return None
    changed = bump(root, config, frontend, version)
    if (root / "uv.lock").is_file() and shutil.which("uv"):
        _run("uv", "lock", cwd=root)
        changed.append(root / "uv.lock")
    if changed:
        _run("git", "add", "--", *map(str, changed), cwd=root)
        if _run("git", "diff", "--cached", "--name-only", cwd=root):
            _run("git", "commit", "-m", f"Release {version}", cwd=root)
    _run("git", "tag", "-a", tag, "-m", f"Version {version}", cwd=root)
    if push:  # both, or none
        _run("git", "push", "--atomic", remote, branch, tag, cwd=root)
    return tag


def interactive() -> bool:
    """Whether somebody can answer."""
    return sys.stdin.isatty() and os.environ.get("CI") != "true"
