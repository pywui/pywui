"""Downloads the models into the app: `uv run python get_models.py`, once."""

import urllib.request
from pathlib import Path

FOLDER = Path(__file__).parent / "src-python" / "vision" / "models"
GITHUB = "https://github.com"
ZOO = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models"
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
    # finds the faces: MIT, https://github.com/opencv/opencv_zoo
    "faces.onnx": f"{ZOO}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    # tells one from another: Apache-2.0, the same place
    "who.onnx": f"{ZOO}/face_recognition_sface/face_recognition_sface_2021dec_int8.onnx",
}

RAW = "https://raw.githubusercontent.com"
LICENSES = {  # they go with the models, in the app
    "plates.LICENSE": f"{RAW}/ankandrew/open-image-models/main/LICENSE",
    "letters.LICENSE": f"{RAW}/ankandrew/fast-plate-ocr/master/LICENSE",
    "objects.LICENSE": f"{RAW}/Megvii-BaseDetection/YOLOX/main/LICENSE",
    "faces.LICENSE": f"{RAW}/opencv/opencv_zoo/main/models/face_detection_yunet/LICENSE",
    "who.LICENSE": f"{RAW}/opencv/opencv_zoo/main/models/face_recognition_sface/LICENSE",
}

FOLDER.mkdir(exist_ok=True)
for name, url in {**MODELS, **LICENSES}.items():
    if not (FOLDER / name).is_file():
        print(f"{name}...", flush=True)
        part = FOLDER / f"{name}.part"
        urllib.request.urlretrieve(url, part)
        part.replace(FOLDER / name)
