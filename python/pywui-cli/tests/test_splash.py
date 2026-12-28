"""`[plugins.splash]`: what Android and iOS show before Python starts."""

import json
import plistlib
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from pywui_cli import _splash, android, ios

A = "{http://schemas.android.com/apk/res/android}"


def _app(root: Path, table: str) -> Path:
    from PIL import Image  # noqa: PLC0415

    (root / "pyproject.toml").write_text("[project]\nname = 'x'\n", "utf-8")
    app = root / "src-python" / "x"
    app.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (300, 150), "red").save(app / "day.png")
    Image.new("RGBA", (64, 64), "blue").save(app / "night.png")
    (app / "app.toml").write_text(
        'productName = "x"\nversion = "1.0.0"\nidentifier = "com.example.x"\n'
        f'[bundle]\nicon = ["day.png"]\n{table}',
        "utf-8",
    )
    return app


DARK = (
    '[plugins.splash]\nbackground = "#FFFFFF"\nbackground_dark = "#17191c"\n'
    'image_dark = "night.png"\ncolor = "#ffd43b"\ntext = "A \\\\ B"\n'
)


def test_android(tmp_path: Path) -> None:
    app = _app(tmp_path, DARK)
    host = android.sync_host(tmp_path, app, native=[])
    res = host / "app" / "src" / "main" / "res"
    assert "#17191c" in (res / "values-night" / "pywui_splash.xml").read_text("utf-8")
    for path in res.glob("*/pywui_splash*.xml"):
        ET.parse(path)
    style = (res / "values-v31" / "pywui_splash.xml").read_text("utf-8")
    assert 'parent="Theme.App"' in style
    assert "windowSplashScreenAnimatedIcon" in style

    from PIL import Image  # noqa: PLC0415

    day = Image.open(res / "drawable-xhdpi" / "pywui_splash_image.png")
    assert day.size == (224, 224)
    assert day.getpixel((112, 112)) == (255, 0, 0, 255)
    assert day.getpixel((112, 10)) == (0, 0, 0, 0)  # not stretched
    assert (res / "drawable-night-xhdpi" / "pywui_splash_image.png").is_file()

    manifest = ET.parse(host / ".pywui" / "AndroidManifest.xml").getroot()
    activity = manifest.find("application/activity")
    assert activity is not None
    assert activity.get(f"{A}theme") == "@style/Theme.PywuiSplash"
    found = manifest.findall("application/meta-data")
    values = {m.get(f"{A}name"): m.get(f"{A}value") for m in found}
    assert values["pywui.splash.color"] == "=#ffd43b"
    assert values["pywui.splash.text"] == "=A \\\\ B"

    # removed from app.toml: nothing is left
    android.sync_host(tmp_path, _app(tmp_path, ""), native=[])
    assert not list(res.glob("*/pywui_splash*"))
    assert "Splash" not in (host / ".pywui" / "AndroidManifest.xml").read_text("utf-8")


def test_ios(tmp_path: Path) -> None:
    host = ios.sync_host(tmp_path, _app(tmp_path, DARK), plugins=[])
    info = plistlib.loads((host / ".pywui" / "Info.plist").read_bytes())
    assert info["UILaunchScreen"]["UIImageName"] == "PywuiSplash"
    assert info["PywuiSplash"] == {"color": "#ffd43b", "text": "A \\ B"}
    assets = host / "App" / "Assets.xcassets"
    colors = json.loads(
        (assets / "PywuiSplashBackground.colorset" / "Contents.json").read_text("utf-8")
    )["colors"]
    assert [c["color"]["components"]["blue"] for c in colors] == ["0xFF", "0x1C"]
    images = json.loads(
        (assets / "PywuiSplash.imageset" / "Contents.json").read_text("utf-8")
    )["images"]
    assert len(images) == 6
    assert all(
        (assets / "PywuiSplash.imageset" / i["filename"]).is_file() for i in images
    )

    ios.sync_host(tmp_path, _app(tmp_path, ""), plugins=[])
    info = plistlib.loads((host / ".pywui" / "Info.plist").read_bytes())
    assert info["UILaunchScreen"] == {}
    assert not list(assets.glob("PywuiSplash*"))


def test_a_wrong_setting_stops_the_build(tmp_path: Path) -> None:
    for table, message in (
        ('background = "red"', "#17191c"),
        ('image = "none.png"', "not a PNG"),
    ):
        app = _app(tmp_path, f"[plugins.splash]\n{table}\n")
        with pytest.raises(_splash.SplashError, match=message):
            android.sync_host(tmp_path, app)
