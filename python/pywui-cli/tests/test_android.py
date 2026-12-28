"""`android`: the release signing patch, keystore file, and Python root staging."""

import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tarfile
import threading
import zipfile
from pathlib import Path
from typing import Any, ClassVar, cast

import pytest
from pywui_cli import _android_dev, _android_python, _ios_python, android

if sys.version_info >= (3, 11):
    pass
else:
    pass

GRADLE = """import java.util.Properties

android {
    buildTypes {
        getByName("debug") {
            isDebuggable = true
        }
        getByName("release") {
            optimization {
               enable = true
            }
        }
    }
}
"""


def test_patch_gradle_adds_release_signing_once(tmp_path: Path) -> None:
    gradle = tmp_path / "build.gradle.kts"
    gradle.write_text(GRADLE, "utf-8")

    assert android.patch_gradle(gradle) is True
    once = gradle.read_text("utf-8")
    assert 'signingConfig = signingConfigs.getByName("release")' in once
    assert once.index("signingConfigs {") < once.index("buildTypes {")

    assert android.patch_gradle(gradle) is False  # idempotent
    assert gradle.read_text("utf-8") == once


def test_patch_gradle_rejects_unknown_layout(tmp_path: Path) -> None:
    gradle = tmp_path / "build.gradle.kts"
    gradle.write_text("android {}\n", "utf-8")
    with pytest.raises(android.AndroidError, match="buildTypes"):
        android.patch_gradle(gradle)


def test_keystore_properties_only_when_all_set(tmp_path: Path) -> None:
    env = {
        "PYWUI_ANDROID_KEYSTORE": "/k/up.jks",
        "PYWUI_ANDROID_KEYSTORE_PASSWORD": "p1",
        "PYWUI_ANDROID_KEY_ALIAS": "upload",
        "PYWUI_ANDROID_KEY_PASSWORD": "p2",
    }
    assert android.write_keystore_properties(tmp_path, env) is True
    text = (tmp_path / "keystore.properties").read_text("utf-8")
    assert "storeFile=/k/up.jks" in text
    assert "keyAlias=upload" in text

    partial = tmp_path / "partial"
    partial.mkdir()
    assert (
        android.write_keystore_properties(partial, {"PYWUI_ANDROID_KEY_ALIAS": "x"})
        is False
    )
    assert not (partial / "keystore.properties").exists()


def test_stage_python_root_packs_one_zip(tmp_path: Path) -> None:
    root = tmp_path / "pyroot"
    (root / "lib" / "python3.14" / "_path").mkdir(parents=True)
    (root / "lib" / "python3.14" / "_path" / "__init__.py").write_text("x", "utf-8")
    (root / "lib" / "python3.14" / "__pycache__").mkdir()
    (root / "lib" / "python3.14" / "__pycache__" / "a.pyc").write_bytes(b"x")
    (root / "lib" / "libpython3.14.so").write_bytes(b"so")
    gen = tmp_path / "gen" / "android"

    zip_path, libpython = android.stage_python_root(root, gen)

    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        assert (
            "lib/python3.14/_path/__init__.py" in names
        )  # `_*` dirs kept inside the zip
        assert not any(
            "__pycache__" in n or n.startswith("lib/libpython") for n in names
        )
        assert all(info.compress_type == zipfile.ZIP_DEFLATED for info in z.infolist())
    assert libpython.read_bytes() == b"so"


def test_stage_python_root_rejects_wrong_dir(tmp_path: Path) -> None:
    with pytest.raises(android.AndroidError, match="not a Python root"):
        android.stage_python_root(tmp_path, tmp_path / "gen")


def test_stage_python_root_moves_native_libs_to_jnilibs(tmp_path: Path) -> None:
    root = tmp_path / "pyroot"
    (root / "lib" / "python3.14").mkdir(parents=True)
    (root / "lib" / "libpython3.14.so").write_bytes(b"py")
    (root / "lib" / "libssl_python.so").write_bytes(b"ssl")
    gen = tmp_path / "gen"

    zip_path, _ = android.stage_python_root(root, gen)

    jni = gen / "app" / "src" / "main" / "jniLibs" / android.ABI
    assert (jni / "libssl_python.so").read_bytes() == b"ssl"
    with zipfile.ZipFile(zip_path) as z:
        assert not any(n.endswith(".so") for n in z.namelist())


def test_ignore_build_outputs_once(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("node_modules\n", "utf-8")
    assert android.ignore_build_outputs(tmp_path) is True
    text = (tmp_path / ".gitignore").read_text("utf-8")
    assert text.startswith("node_modules\n")
    assert "src-android/.pywui/" in text
    assert android.ignore_build_outputs(tmp_path) is False
    assert (tmp_path / ".gitignore").read_text("utf-8") == text


def test_dev_files_and_changes_name_the_same_paths(tmp_path: Path) -> None:
    package = tmp_path / "src" / "my_app"
    (package / "api").mkdir(parents=True)
    (package / "frontend").mkdir()
    (package / "__pycache__").mkdir()
    (package / "app.toml").write_text("", "utf-8")
    (package / "api" / "a.py").write_text("x = 1", "utf-8")
    (package / "frontend" / "index.html").write_text("", "utf-8")
    (package / "__pycache__" / "a.pyc").write_bytes(b"")

    files = android.dev_files(package, {"PYWUI_APP": "my_app:main"})
    assert {n for n in files if n.startswith("my_app/")} == {
        "my_app/app.toml",
        "my_app/api/a.py",
    }
    assert {"main.py", "env.json", "changes", "pywui_cli/_runner.py"} <= set(files)

    class Recorder:
        sent: ClassVar[list[tuple[str, bytes]]] = []

        def run_as(self, script: str, data: bytes = b"") -> None:
            self.sent.append((script, data))

    gone = package / "gone.py"
    android.push_changes(
        cast("android.Device", Recorder()), package, [package / "api" / "a.py", gone]
    )
    (deleted, _), (_, archive), (_, line) = Recorder.sent
    assert deleted == "rm -rf files/dev/my_app/gone.py"
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        assert tar.getnames() == ["my_app/api/a.py"]
    assert json.loads(line) == ["my_app/api/a.py"]


def test_the_archives_can_be_read_by_android() -> None:
    name = "a/" * 80 + "x.py"  # longer than the 100 characters of the old format
    data = android.tar({name: b"x"})
    assert b"PaxHeader" not in data
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        assert archive.getnames() == [name]


def test_changes_waits_for_whole_lines_and_drops_the_pyc(tmp_path: Path) -> None:
    source = tmp_path / "a.py"
    cached = Path(importlib.util.cache_from_source(str(source)))
    cached.parent.mkdir()
    cached.write_bytes(b"stale")
    changes = tmp_path / "changes"
    changes.write_text('["a.', "utf-8")
    lines = iter(_android_dev.Changes(changes, interval=0.01))

    def finish() -> None:
        with changes.open("a", encoding="utf-8") as f:
            f.write('py"]\n')

    threading.Timer(0.05, finish).start()
    assert json.loads(next(lines)) == [str(source)]
    assert not cached.exists()


def test_fingerprint_ignores_the_python_of_the_app(tmp_path: Path) -> None:
    app = tmp_path / "app"
    (app / "camera" / "android").mkdir(parents=True)

    def fingerprint() -> str:
        return android.build_fingerprint(tmp_path, app, [], None)

    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\ndependencies = ["a"]\n', "utf-8")
    before = fingerprint()
    (app / "app.py").write_text("x", "utf-8")
    assert fingerprint() == before
    # the packages go next to the APK, not in it
    pyproject.write_text('[project]\ndependencies = ["a", "b"]\n', "utf-8")
    assert fingerprint() == before
    (app / "camera" / "android" / "Camera.kt").write_text("x", "utf-8")
    kotlin = fingerprint()
    assert kotlin != before
    # a plugin has permissions, and maybe Kotlin
    (app / "app.toml").write_text("[plugins.camera]\n", "utf-8")
    assert fingerprint() != kotlin


def _app(root: Path, plugins: str = "") -> Path:
    app = root / "src-python" / "my_app"
    app.mkdir(parents=True)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "my-app"\n[tool.pywui]\napp = "my_app:main"\n',
        "utf-8",
    )
    (app / "app.toml").write_text(
        'productName = "My app"\nversion = "1.2.3"\nidentifier = "com.example.my-app"\n'
        f'[[app.windows]]\nbackgroundColor = "#102030"\n{plugins}',
        "utf-8",
    )
    return app


def _library(runtime: Path, name: str, version: str) -> None:
    for variant in ("debug", "release"):
        directory = runtime / "maven" / "pywui" / variant / name / version
        directory.mkdir(parents=True)
        (directory / f"{name}-{version}.aar").write_text("", "utf-8")


def _runtime(root: Path) -> Path:
    """What the Android wheel of pywui brings."""
    runtime = root / "runtime"
    for name in (
        "pywui-host",
        "tauri-android",
        "tauri-plugin-dialog",
        "tauri-plugin-fs",
    ):
        _library(runtime, name, "1.0.0")
    (runtime / "proguard.pro").write_text("", "utf-8")
    return runtime


def test_the_project_follows_the_app(tmp_path: Path) -> None:
    app = _app(tmp_path, "[plugins.dialog]\n[plugins.updater]\n")
    runtime = _runtime(tmp_path)

    def sync() -> Path:
        return android.sync_host(tmp_path, app, runtime=runtime, native=[])

    host = sync()
    properties = (host / ".pywui" / "app.properties").read_text("utf-8")
    assert "applicationId=com.example.my_app\n" in properties
    assert "versionName=1.2.3\nversionCode=1002003\n" in properties
    assert "name=My app\n" in properties
    # only the libraries of what `app.toml` enables, and that exist on Android
    gradle = (host / ".pywui" / "app.gradle.kts").read_text("utf-8")
    for name in ("pywui-host", "tauri-android", "tauri-plugin-dialog"):
        assert f'"debugImplementation", "pywui.debug:{name}:1.0.0"' in gradle
        assert f'"releaseImplementation", "pywui.release:{name}:1.0.0"' in gradle
    assert "tauri-plugin-fs" not in gradle
    assert "updater" not in gradle

    # nothing changed: nothing is written, or Gradle would build again
    before = {p: p.stat().st_mtime_ns for p in host.rglob("*") if p.is_file()}
    sync()
    assert {p: p.stat().st_mtime_ns for p in host.rglob("*") if p.is_file()} == before

    # an update of pywui, in a project with the sources of a previous version
    (host / ".pywui" / "modules" / "tauri-android" / "build").mkdir(parents=True)
    (host / ".pywui" / "java").mkdir()
    shutil.rmtree(runtime / "maven" / "pywui" / "debug" / "tauri-android")
    shutil.rmtree(runtime / "maven" / "pywui" / "release" / "tauri-android")
    _library(runtime, "tauri-android", "1.1.0")
    sync()
    gradle = (host / ".pywui" / "app.gradle.kts").read_text("utf-8")
    assert "tauri-android:1.1.0" in gradle
    assert "tauri-android:1.0.0" not in gradle
    assert not (host / ".pywui" / "modules").exists()
    assert not (host / ".pywui" / "java").exists()


@pytest.mark.parametrize("name", ["app", "com.1x.app", 'com.a"b.app', ""])
def test_the_identifier_must_be_a_name_for_android(name: str) -> None:
    with pytest.raises(android.AndroidError, match="identifier"):
        android.application_id({"identifier": name})


def test_the_activity_of_the_user_is_kept(tmp_path: Path) -> None:
    app = _app(tmp_path)
    host = android.sync_host(tmp_path, app)
    (path,) = host.rglob("MainActivity.kt")
    assert '"#102030"' in path.read_text("utf-8")
    mine = path.read_text("utf-8").split("\n", 1)[1] + "// mine\n"
    path.write_text(mine, "utf-8")
    android.sync_host(tmp_path, app)
    assert path.read_text("utf-8") == mine


def test_a_game_takes_the_whole_screen(tmp_path: Path) -> None:
    app = _app(tmp_path)
    project = tmp_path / "pyproject.toml"
    before = project.read_text("utf-8")
    table = "[tool.pywui.android]\n"
    project.write_text(
        f'{before}\n{table}fullscreen = true\norientation = "landscape"\n', "utf-8"
    )
    runtime = _runtime(tmp_path)
    host = android.sync_host(tmp_path, app, runtime=runtime, native=[])
    (activity,) = host.rglob("MainActivity.kt")
    assert "systemBars()" in activity.read_text("utf-8")
    assert '"#102030"' in activity.read_text("utf-8")
    manifest = host / ".pywui" / "AndroidManifest.xml"
    assert 'screenOrientation="sensorLandscape"' in manifest.read_text("utf-8")

    # and back
    project.write_text(before, "utf-8")
    android.sync_host(tmp_path, app, native=[])
    assert "systemBars()" not in activity.read_text("utf-8")
    assert "screenOrientation" not in manifest.read_text("utf-8")

    project.write_text(f'{before}\n{table}orientation = "paysage"\n', "utf-8")
    with pytest.raises(android.AndroidError, match="orientation"):
        android.sync_host(tmp_path, app)


def _kotlin(site: Path, name: str, extra: str = "") -> None:
    directory = site / name / "android"
    directory.mkdir(parents=True)
    (directory / "plugin.toml").write_text(
        f'name = "{name}"\nclass = "com.example.{name}.P"\n{extra}', "utf-8"
    )
    (directory / "P.kt").write_text("class P", "utf-8")


def test_kotlin_plugins_come_and_go(tmp_path: Path) -> None:
    app = _app(tmp_path)
    site = tmp_path / "site"
    _kotlin(
        site,
        "camera",
        'permissions = ["android.permission.CAMERA"]\ndependencies = ["a.b:c:1.0"]\n',
    )
    native = android.find_native(site, {})
    host = android.sync_host(tmp_path, app, runtime=_runtime(tmp_path), native=native)
    generated = host / ".pywui"
    manifest = generated / "AndroidManifest.xml"
    assert manifest.read_text("utf-8").count("android.permission.CAMERA") == 1
    assert '"implementation", "a.b:c:1.0"' in (generated / "app.gradle.kts").read_text(
        "utf-8"
    )
    assert (generated / "plugins" / "camera" / "P.kt").is_file()

    android.sync_host(tmp_path, app, native=[])
    assert "CAMERA" not in manifest.read_text("utf-8")
    assert not list(host.rglob("P.kt"))


def test_a_plugin_is_only_in_the_apps_that_enable_it(tmp_path: Path) -> None:
    _kotlin(tmp_path, "gps", 'enabled-by = "location"\n')
    assert android.find_native(tmp_path, {}) == []
    assert android.find_native(tmp_path, {"plugins": {"location": {}}})


def test_the_manifests_of_the_plugins_are_merged(tmp_path: Path) -> None:
    _kotlin(tmp_path, "bg", 'permissions = ["a.A"]\n')
    (tmp_path / "bg" / "android" / "AndroidManifest.xml").write_text(
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
        '<uses-permission android:name="a.{{SERVICE_TYPE}}" />'
        '<application><service android:name="x.S" /></application></manifest>',
        "utf-8",
    )
    _kotlin(tmp_path, "other")
    text = android.merged_manifest(android.find_native(tmp_path, {}))
    assert text.count("<application>") == 1
    for value in ("a.A", "a.DATA_SYNC", "x.S"):
        assert f'android:name="{value}"' in text

    (tmp_path / "bg" / "android" / "plugin.toml").write_text(
        'name = "bg"\nclass = "a.B"\nenabled-by = "bg"\n', "utf-8"
    )
    with pytest.raises(android.AndroidError, match="service_type"):
        android.find_native(tmp_path, {"plugins": {"bg": {"service_type": "x"}}})


def test_a_plugin_written_for_tauri_is_refused(tmp_path: Path) -> None:
    _kotlin(tmp_path, "old")
    (tmp_path / "old" / "android" / "P.kt").write_text("import app.tauri.x", "utf-8")
    with pytest.raises(android.AndroidError, match=r"pywui\.Plugin"):
        android.find_native(tmp_path, {})


def test_a_project_of_the_previous_version_is_upgraded(tmp_path: Path) -> None:
    app = _app(tmp_path)
    host = android.sync_host(tmp_path, app)
    gradle = host / "app" / "build.gradle.kts"
    new = gradle.read_text("utf-8")
    apply = 'apply(from = rootProject.file(".pywui/app.gradle.kts"))\n'
    mark = new.index("// the permissions and services of the plugins")
    gradle.write_text(f"{new[:mark]}{apply}// mine\n", "utf-8")
    for _ in range(2):
        android.sync_host(tmp_path, app)
        text = gradle.read_text("utf-8")
        assert text.count(apply.strip()) == 1
        assert text.count("pywui.compress") == 1
        assert "// mine" in text


def test_gradle_and_we_sign_with_the_same_debug_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANDROID_HOME", str(tmp_path))
    monkeypatch.setenv("ANDROID_USER_HOME", str(tmp_path / "user"))
    (tmp_path / "user").mkdir()
    (tmp_path / "user" / "debug.keystore").write_bytes(b"")
    key = android._debug_key(android.sdk_env())["PYWUI_ANDROID_KEYSTORE"]
    assert Path(key) == tmp_path / "user" / "debug.keystore"
    monkeypatch.delenv("ANDROID_USER_HOME")
    assert android.sdk_env()["ANDROID_USER_HOME"] == str(Path.home() / ".android")


def test_java_of_android_studio_is_used_when_the_other_is_too_old(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("JAVA_HOME", str(tmp_path / "java8"))
    monkeypatch.setattr(android.shutil, "which", lambda _: None)
    monkeypatch.setattr(
        android, "_java_version", lambda home: 21 if "jbr" in str(home) else 8
    )
    assert "jbr" in str(android.java_home())
    monkeypatch.setattr(android, "_java_version", lambda _: 0)
    assert android.java_home() is None


def test_the_key_made_for_the_app_is_found_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(android.Path, "home", lambda: tmp_path)
    assert android.saved_key("app") is None
    (tmp_path / ".pywui").mkdir()
    (tmp_path / ".pywui" / "app.env").write_text(
        "PYWUI_ANDROID_KEYSTORE='/a b/k.keystore'\n"
        "PYWUI_ANDROID_KEYSTORE_PASSWORD=x=y\n"
        "PYWUI_ANDROID_KEY_ALIAS=upload\nPYWUI_ANDROID_KEY_PASSWORD=z\n",
        "utf-8",
    )
    found = android.saved_key("app")
    assert found is not None
    assert found[1]["PYWUI_ANDROID_KEYSTORE"] == "/a b/k.keystore"
    assert found[1]["PYWUI_ANDROID_KEYSTORE_PASSWORD"] == "x=y"


@pytest.mark.parametrize(
    ("output", "advice"),
    [
        ("Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: ...]", "uninstall com.x"),
        ("java.io.IOException: Requested internal only, but not enough space", "full"),
        ("Failure [INSTALL_FAILED_USER_RESTRICTED]", "Install via USB"),
        (
            "a\n\tat b.c\nFailure [INSTALL_PARSE_FAILED_X: y]\n\tat d",
            "PARSE_FAILED_X: y",
        ),
    ],
)
def test_a_refused_installation_says_what_to_do(output: str, advice: str) -> None:
    device = object.__new__(android.Device)
    device.package, device.serial = "com.x", "s"
    assert advice in device._why_not_installed(output)


def test_a_package_without_wheel_nor_rust_says_what_to_do(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[build-system]\nbuild-backend = "maturin"\n', "utf-8"
    )
    monkeypatch.setattr(_android_python, "download_sdist", lambda *_: tmp_path)
    monkeypatch.setattr(_android_python.shutil, "which", lambda _: None)
    abi = android.ABIS["aarch64"]
    with pytest.raises(android.AndroidError, match="index-urls"):
        _android_python.build_wheel("x", "1.0", abi, {}, tmp_path / "out")


@pytest.mark.parametrize(
    "extra",
    [
        'permissions = ["x\\" /><evil"]\n',
        'dependencies = ["a:b:1\\")\\nexec("]\n',
        "unknown = 1\n",
    ],
)
def test_a_plugin_cannot_inject_code_in_the_build(tmp_path: Path, extra: str) -> None:
    _kotlin(tmp_path, "bad", extra)
    with pytest.raises(android.AndroidError, match=r"plugin\.toml"):
        android.find_native(tmp_path, {})


def test_the_root_of_an_architecture_is_a_library_of_it(tmp_path: Path) -> None:
    root = tmp_path / "root"
    (root / "lib" / "python3.14" / "_x").mkdir(parents=True)
    (root / "lib" / "python3.14" / "_x" / "native.so").write_bytes(b"ext")
    (root / "lib" / "libpython3.14.so").write_bytes(b"py")
    jni = tmp_path / "jni"
    (jni / "arm64-v8a").mkdir(parents=True)
    (jni / "arm64-v8a" / "libold.so").write_bytes(b"")
    abi = android.ABIS["aarch64"]
    _android_python.stage(root, abi, jni)
    assert {p.name for p in (jni / "arm64-v8a").iterdir()} == {
        "libpython3.14.so",
        "libpyroot.so",
    }
    first = (jni / "arm64-v8a" / "libpyroot.so").read_bytes()
    with zipfile.ZipFile(io.BytesIO(first)) as z:
        assert z.namelist() == ["lib/python3.14/_x/native.so"]
    _android_python.stage(root, abi, jni)
    assert (jni / "arm64-v8a" / "libpyroot.so").read_bytes() == first  # reproducible


def test_prune_keeps_what_packages_import(tmp_path: Path) -> None:
    for name in (
        "a/__init__.py",
        "a/bin/tool.py",
        "a/tests/test_a.py",
        "a/a.pyi",
        "a/data.txt",
        "a/big/x.py",
        "bin/script",
        "a-1.0.dist-info/METADATA",
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", "utf-8")
    _android_python.prune(tmp_path, ["a/big"])
    left = {
        p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()
    }
    assert left == {
        "a/__init__.py",
        "a/bin/tool.py",
        "a/data.txt",
        "a-1.0.dist-info/METADATA",
    }


def test_settings_reject_a_typo(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[tool.pywui.android]\nindex-url = "x"\n', "utf-8")
    with pytest.raises(android.AndroidError, match="index-url"):
        _android_python.settings(tmp_path)


def test_a_built_wheel_is_found_with_an_empty_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The first build on a computer: the cache does not exist before the first wheel."""
    cache = tmp_path / "cache"
    calls: list[list[str]] = []

    def run(cmd: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(_android_python, "CACHE", cache)
    monkeypatch.setattr(_android_python, "host_python", lambda: "python")
    monkeypatch.setattr(_android_python, "uv", lambda: "uv")
    monkeypatch.setattr(_android_python.subprocess, "run", run)
    abi = next(iter(_android_python.ABIS.values()))
    _android_python.install(
        ["x"], tmp_path / "site", abi, env={}, wheels=[], index_urls=[]
    )
    assert str(cache / "wheels") in calls[0]


def test_an_index_that_is_down_does_not_stop_the_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """uv gives up at the first index that does not answer: the others must do."""
    flet, fallback = "https://pypi.flet.dev", _android_python.FALLBACK
    page = f"error: Failed to read `--find-links` URL: {fallback}\n  cause: 503"
    index = f"error: Request failed\n  cause: Failed to fetch: {flet}/idna/\n"
    errors = [index, page, ""]
    calls: list[list[str]] = []

    def run(cmd: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        error = errors[len(calls) - 1]
        return subprocess.CompletedProcess(cmd, 1 if error else 0, "", error)

    monkeypatch.setattr(_android_python, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(_android_python, "host_python", lambda: "python")
    monkeypatch.setattr(_android_python, "uv", lambda: "uv")
    monkeypatch.setattr(_android_python.subprocess, "run", run)
    abi = next(iter(_android_python.ABIS.values()))
    _android_python.install(
        ["x"], tmp_path / "site", abi, env={}, wheels=[], index_urls=[flet]
    )
    assert [(flet in c, fallback in c) for c in calls] == [
        (True, True),
        (False, True),
        (False, False),
    ]
    # PyPI down, or a package that does not exist: not the fault of an index
    assert not _android_python._is_down(flet, "Failed to fetch: https://pypi.org/x/")
    assert not _android_python._is_down(flet, f"x was not found in {flet}")


@pytest.mark.parametrize(
    ("errors", "says"),
    [
        (
            [
                f"Failed to read `--find-links` URL: {_android_python.FALLBACK}",
                "all versions of x have no wheels with a matching platform tag",
            ],
            "^https://github.*did not answer.*x does not exist for Android",
        ),
        (["Failed to fetch: https://pypi.org/simple/x/"], "check your connection"),
    ],
)
def test_a_network_error_is_not_taken_for_a_missing_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, errors: list[str], says: str
) -> None:
    answers = iter(errors)

    def run(cmd: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, "", next(answers))

    monkeypatch.setattr(_android_python, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(_android_python, "host_python", lambda: "python")
    monkeypatch.setattr(_android_python, "uv", lambda: "uv")
    monkeypatch.setattr(_android_python.subprocess, "run", run)
    abi = next(iter(_android_python.ABIS.values()))
    with pytest.raises(android.AndroidError, match=f"(?s){says}"):
        _android_python.install(
            ["x"], tmp_path / "site", abi, env={}, wheels=[], index_urls=[]
        )


def test_keystore_properties_escape_what_java_reads(tmp_path: Path) -> None:
    env = {
        "PYWUI_ANDROID_KEYSTORE": r"D:\a\_temp\app.keystore",
        "PYWUI_ANDROID_KEYSTORE_PASSWORD": " é\\n",
        "PYWUI_ANDROID_KEY_ALIAS": "app",
        "PYWUI_ANDROID_KEY_PASSWORD": "p=#!:",
    }
    assert android.write_keystore_properties(tmp_path, env)
    text = (tmp_path / "keystore.properties").read_text("utf-8")
    assert r"storeFile=D:\\a\\_temp\\app.keystore" in text
    assert r"password=\ \u00e9\\n" in text
    assert "=p=#!:" in text  # only special before the first `=`


def test_a_package_that_does_not_exist_for_android_is_named() -> None:
    error = """error: No solution found when resolving dependencies
  cause: Because all versions of ifcopenshell have no wheels with a matching platform
  tag (e.g., `android_24_arm64_v8a`) and you require ifcopenshell, we can conclude"""
    with pytest.raises(
        android.AndroidError, match="^ifcopenshell does not exist for Android"
    ):
        _android_python._check_exists(error, "Android")
    pinned = "Because torch==2.9.0 has no wheels with a matching Python ABI tag"
    with pytest.raises(android.AndroidError, match="^torch does not exist"):
        _android_python._check_exists(pinned, "Android")
    _android_python._check_exists("Because a==1 depends on b", "Android")


def test_native_modules_with_the_wrong_name(tmp_path: Path) -> None:
    good = "a/x.cpython-314-aarch64-linux-android.so"
    info = tmp_path / "a-1.dist-info"
    info.mkdir()
    (tmp_path / "a").mkdir()
    for name in ("a/state.cpython-314.so", good):
        (tmp_path / name).touch()
    (info / "RECORD").write_text(f"a/state.cpython-314.so,sha256=0,1\n{good},,\n")
    _android_python._loadable(tmp_path)
    assert sorted(p.name for p in (tmp_path / "a").iterdir()) == [
        "state.so",
        good.removeprefix("a/"),
    ]
    assert (info / "RECORD").read_text() == f"a/state.so,sha256=0,1\n{good},,\n"


def test_rust_packages_are_compiled_without_python_in_the_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Python given to maturin is the one of uv: `python3.14` may not be a command."""
    src = tmp_path / "src"
    src.mkdir()
    (src / "pyproject.toml").write_text(
        '[build-system]\nbuild-backend = "maturin"\n', "utf-8"
    )
    commands: list[list[str]] = []

    def run(cmd: list[str], **_: object) -> None:
        commands.append(cmd)
        out = Path(cmd[cmd.index("--out") + 1])
        out.mkdir()
        (out / "x-1-cp314-cp314-android_24_arm64_v8a.whl").touch()

    monkeypatch.setattr(_android_python, "download_sdist", lambda *_: src)
    monkeypatch.setattr(_android_python, "host_python", lambda: "/uv/python3.14")
    monkeypatch.setattr(_android_python, "python_prefix", lambda _: tmp_path)
    monkeypatch.setattr(_android_python, "cross_env", lambda env, *_: env)
    monkeypatch.setattr(_android_python.shutil, "which", lambda name: name)
    monkeypatch.setattr(_android_python, "_run", run)
    abi = next(iter(_android_python.ABIS.values()))
    wheel = _android_python.build_wheel("x", "1", abi, {}, tmp_path / "wheels")
    assert wheel.is_file()
    assert commands[0][commands[0].index("-i") + 1] == "/uv/python3.14"


def test_the_lock_says_which_files_a_phone_gets(tmp_path: Path) -> None:
    def package(name: str, wheel: str, *needs: str, version: str = "1.0") -> str:
        found = f"{name}-{version}-{wheel}.whl"
        deps = ", ".join(f'{{ name = "{n}" }}' for n in needs)
        return (
            f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
            f'source = {{ registry = "https://pypi.org/simple" }}\n'
            f"dependencies = [{deps}]\n"
            f'sdist = {{ url = "https://x/{name}.tar.gz", hash = "sha256:s-{name}" }}\n'
            f'wheels = [{{ url = "https://x/{found}", hash = "sha256:w-{name}" }}]\n'
        )

    (tmp_path / "uv.lock").write_text(
        "version = 1\n"
        '[[package]]\nname = "app"\nversion = "0"\nsource = { editable = "." }\n'
        + package("pure", "py3-none-any")
        + package("phone", "cp314-cp314-android_24_arm64_v8a")
        + package("later", "cp314-cp314-android_33_arm64_v8a")
        + package("desktop", "cp314-cp314-macosx_11_0_arm64")
        + package("near", "py3-none-any", "desktop")
        + package("far", "py3-none-any", "near")
        + package("mine", "py3-none-any")
        + package("pywui", "cp314-cp314-android_24_arm64_v8a")
        + package("twice", "py3-none-any")
        + package("twice", "py3-none-any", version="2.0"),
        "utf-8",
    )
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    (wheels / "mine-2.0-py3-none-any.whl").touch()
    abi = _android_python.ABIS["aarch64"]
    pins = _android_python.locked(tmp_path, abi, [wheels], {})
    assert set(pins.lines) == {"pure", "phone", "near", "far", "pywui"}
    assert pins.lines["pure"] == "pure==1.0 --hash=sha256:w-pure --hash=sha256:s-pure"
    assert pins.loose == {"near", "far"}
    assert pins.indexes == ("https://pypi.org/simple",)
    # Pywui Go, or a checkout, has its own
    assert (
        "pywui" not in _android_python.locked(tmp_path, abi, [], {}, ours=False).lines
    )
    phone = _ios_python.SLICES["device"]
    assert "phone" not in _android_python.locked(tmp_path, phone, [], {}).lines
    assert _android_python.locked(wheels, abi, [], {}) == _android_python.Pins()


def test_a_lock_without_build_for_the_phone_is_loosened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    asked: list[list[str]] = []

    def run(cmd: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        lines = Path(cmd[cmd.index("--constraints") + 1]).read_text("utf-8")
        asked.append(lines.splitlines())
        code = 1 if len(asked) == 1 else 0
        return subprocess.CompletedProcess(cmd, code, "", "no solution" if code else "")

    monkeypatch.setattr(_android_python, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(_android_python, "host_python", lambda: "python")
    monkeypatch.setattr(_android_python, "uv", lambda: "uv")
    monkeypatch.setattr(_android_python.subprocess, "run", run)
    lines = {"a": "a==1 --hash=sha256:x", "b": "b==1 --hash=sha256:y"}
    _android_python.install(
        ["a"],
        tmp_path / "site",
        _android_python.ABIS["aarch64"],
        env={},
        wheels=[],
        index_urls=[],
        pins=_android_python.Pins(lines, frozenset({"b"})),
    )
    assert asked == [[lines["a"], lines["b"]], [lines["a"]]]
    assert "they were not asked for b" in capsys.readouterr().out


def test_push(tmp_path: Path) -> None:
    """`[plugins.push.android]` becomes what Firebase reads when it starts."""
    values = {
        "project_id": "a",
        "sender_id": "1",
        "app_id": "1:1:android:<x>",
        "api_key": "k",
    }
    path = tmp_path / "app/src/main/res/values/pywui_push.xml"

    def config(**push: Any) -> dict[str, Any]:
        return {"plugins": {"notification": {}, "push": push}}

    android.write_push(tmp_path, config(android=values))
    text = path.read_text("utf-8")
    assert '<string name="gcm_defaultSenderId" translatable="false">1</string>' in text
    assert "1:1:android:&lt;x&gt;" in text
    with pytest.raises(android.AndroidError, match="needs sender_id, api_key"):
        android.write_push(tmp_path, config(android={"project_id": "a", "app_id": "b"}))
    with pytest.raises(android.AndroidError, match="notification"):
        android.write_push(tmp_path, {"plugins": {"push": {"android": values}}})
    android.write_push(tmp_path, {"plugins": {}})
    assert not path.exists()
