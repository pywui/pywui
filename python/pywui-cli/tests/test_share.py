"""`[plugins.share-target] accept`: what each phone is told."""

from pathlib import Path
from typing import Any

import pytest
from pywui_cli import android, ios, share
from pywui_cli._ios_python import Settings

CONFIG: dict[str, Any] = {"plugins": {"share-target": {"accept": ["image", "text"]}}}


def test_the_kinds_are_checked() -> None:
    assert share.accepted(CONFIG) == ["image", "text"]
    assert share.accepted({}) == []
    for bad in ({}, {"accept": []}, {"accept": ["picture"]}, {"accept": "image"}):
        with pytest.raises(ValueError, match="share-target"):
            share.accepted({"plugins": {"share-target": bad}})


def test_android() -> None:
    text = android.merged_manifest([], shared=share.mime_types(CONFIG), schemes=["a"])
    assert text.count("<activity ") == 1
    assert text.count("<intent-filter>") == 2
    assert 'android:mimeType="image/*"' in text
    assert "action.SEND_MULTIPLE" in text


def test_ios(tmp_path: Path) -> None:
    info = ios.info_plist(CONFIG, [], Settings(), tmp_path / "none")
    (kind,) = info["CFBundleDocumentTypes"]
    assert kind["LSItemContentTypes"] == ["public.image", "public.plain-text"]
    assert info["LSSupportsOpeningDocumentsInPlace"] is False
