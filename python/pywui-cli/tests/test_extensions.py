"""`[plugins.documents] extensions`: what each system is told."""

import plistlib
import re
from typing import Any
from xml.etree import ElementTree as ET

import pytest
from pywui_cli import bundle, documents

CONFIG: dict[str, Any] = {
    "plugins": {
        "documents": {"extensions": ["csv", "coins"]},
        "deep-link": {"schemes": ["my-app"]},
    }
}
FILES = {"plugins": {"documents": {"extensions": ["csv", "coins"]}}}


def test_the_extensions_are_checked() -> None:
    assert documents.extensions(CONFIG) == ["csv", "coins"]
    assert documents.extensions({}) == []
    for bad in ([], None, "csv", [".csv"], ["CSV"], ['a"'], ["exe"], ["py"]):
        with pytest.raises(ValueError, match="documents"):
            documents.extensions({"plugins": {"documents": {"extensions": bad}}})


def test_a_mac() -> None:
    info = plistlib.loads(plistlib.dumps(documents.apple(CONFIG, "com.example.a")))
    csv, coins = info["CFBundleDocumentTypes"]
    assert (csv["LSHandlerRank"], coins["LSHandlerRank"]) == ("Alternate", "Owner")
    (own,) = info["UTExportedTypeDeclarations"]
    assert coins["LSItemContentTypes"] == [own["UTTypeIdentifier"]]
    assert documents.apple({}, "com.example.a") == {}


def test_linux() -> None:
    both = bundle._desktop_entry("My App", "my-app", "my-app", CONFIG)
    assert "Exec=my-app %U\n" in both
    assert (
        "MimeType=x-scheme-handler/my-app;text/csv;application/x-my-app-coins;\n"
        in both
    )
    assert "Exec=my-app %F\n" in bundle._desktop_entry("A", "a", "my-app", FILES)
    root = ET.fromstring(documents.shared_mime_info(CONFIG, "my-app") or "")
    assert [m.get("type") for m in root] == ["application/x-my-app-coins"]
    known = {"plugins": {"documents": {"extensions": ["csv"]}}}
    assert documents.shared_mime_info(known, "my-app") is None


def test_windows() -> None:
    add, remove = documents.nsis(CONFIG, "My App", "com.example.a")
    # a `.csv` stays with the app that the user has
    assert not re.search(r'Classes\\\.csv" "" ', add)
    assert r'Classes\.coins" "" "com.example.a.coins"' in add
    assert remove.count("DeleteRegKey HKCU") == 2
    lines = documents.wix(CONFIG, "My App", "com.example.a")
    assert len(ET.fromstring(f"<a>{lines}</a>")) == 7
    assert documents.nsis({}, "My App", "com.example.a") == ("", "")
