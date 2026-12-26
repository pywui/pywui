"""`[plugins.deep-link] schemes`: what each system is told."""

import plistlib
import re
from pathlib import Path
from typing import Any

import pytest
from pywui_cli import android, bundle, ios, links
from pywui_cli._ios_python import Settings

CONFIG: dict[str, Any] = {"plugins": {"deep-link": {"schemes": ["my-app", "x+y"]}}}


def test_the_schemes_are_checked() -> None:
    assert links.schemes(CONFIG) == ["my-app", "x+y"]
    assert links.schemes({}) == links.schemes({"plugins": {"deep-link": {}}}) == []
    # the keys of Tauri
    for desktop in ({"schemes": ["a"]}, [{"schemes": ["a"]}]):
        assert links.schemes({"plugins": {"deep-link": {"desktop": desktop}}}) == ["a"]
    for bad in (["https"], ["My-App"], ['a" b'], ["a://"], "my-app"):
        with pytest.raises(ValueError, match="deep-link"):
            links.schemes({"plugins": {"deep-link": {"schemes": bad}}})


def test_apple(tmp_path: Path) -> None:
    info = ios.info_plist(CONFIG, [], Settings(), tmp_path / "none")
    (kind,) = plistlib.loads(plistlib.dumps(info))["CFBundleURLTypes"]
    assert kind["CFBundleURLSchemes"] == ["my-app", "x+y"]
    assert "CFBundleURLTypes" not in ios.info_plist({}, [], Settings(), tmp_path / "no")


def test_android() -> None:
    text = android.merged_manifest([], orientation="portrait", schemes=["my-app"])
    assert text.count("<activity ") == 1
    assert 'android:scheme="my-app"' in text
    assert "category.BROWSABLE" in text
    assert "screenOrientation" in text
    assert "<activity" not in android.merged_manifest([])


def test_linux() -> None:
    text = bundle._desktop_entry("My App", "my-app", "/usr/bin/my-app", CONFIG)
    assert "Exec=/usr/bin/my-app %u\n" in text
    assert "MimeType=x-scheme-handler/my-app;x-scheme-handler/x+y;\n" in text
    plain = bundle._desktop_entry("My App", "my-app", "my-app", {})
    assert "Exec=my-app\n" in plain
    assert "MimeType" not in plain


def test_windows() -> None:
    add, remove = links.nsis(CONFIG, "My App")
    assert r"""'"$INSTDIR\My App.exe" "%1"'""" in add
    assert remove.count("DeleteRegKey HKCU") == 2
    names = {"product", "version", "identifier", "out", "source", "icon", "webview2"}
    script = bundle._NSIS.format(**dict.fromkeys(names, "x"), links=add, unlinks=remove)
    assert "{links}" not in script
    assert re.search(r'Classes\\my-app" "URL Protocol" ""', script)
    assert "&quot;%1&quot;" in links.wix(CONFIG, "My App")


def test_a_digit_on_linux() -> None:
    config = {"plugins": {"deep-link": {"schemes": ["my-app", "app2"]}}}
    assert links.not_on_linux(config) == ["app2"]
