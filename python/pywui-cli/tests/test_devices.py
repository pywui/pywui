"""What the camera and the microphone need in the built apps."""

from pywui_cli.android import _for_the_page
from pywui_cli.bundle import _devices


def test_a_mac_app_says_why() -> None:
    assert _devices({}) == ({}, {})
    info, rights = _devices(
        {"plugins": {"scanner": {}, "microphone": {"reason": "Notes."}}}
    )
    assert info == {
        "NSCameraUsageDescription": "To scan a code.",
        "NSMicrophoneUsageDescription": "Notes.",
    }
    assert set(rights) == {
        "com.apple.security.device.camera",
        "com.apple.security.device.audio-input",
    }


def test_android_asks_only_for_the_page() -> None:
    assert _for_the_page({"camera": {}}, "camera") == []
    assert _for_the_page({"camera": {"page": True}}, "scanner") == []
    assert _for_the_page({"camera": {"page": True}}, "camera") == [
        "android.permission.CAMERA"
    ]
