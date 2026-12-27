"""Downloads the models into the app: `uv run python get_models.py`, once."""

import urllib.request
from pathlib import Path

FOLDER = Path(__file__).parent / "src-python" / "vision" / "models"
GITHUB = "https://github.com"
MODELS = {
    # finds the plates: MIT, https://github.com/ankandrew/open-image-models
    "plates.onnx": f"{GITHUB}/ankandrew/open-image-models/releases/download/assets/"
    "yolo-v9-t-384-license-plates-end2end.onnx",
    # reads them: MIT, https://github.com/ankandrew/fast-plate-ocr
    "letters.onnx": f"{GITHUB}/ankandrew/fast-plate-ocr/releases/download/arg-plates/"
    "cct_xs_v2_global.onnx",
    # 80 usual objects: Apache-2.0, https://github.com/Megvii-BaseDetection/YOLOX
    "objects.onnx": f"{GITHUB}/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/"
    "yolox_nano.onnx",
}

FOLDER.mkdir(exist_ok=True)
for name, url in MODELS.items():
    if not (FOLDER / name).is_file():
        print(f"{name}...", flush=True)
        part = FOLDER / f"{name}.part"
        urllib.request.urlretrieve(url, part)
        part.replace(FOLDER / name)
