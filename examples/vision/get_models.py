"""Downloads the models into the app: `uv run python get_models.py`, once."""

import hashlib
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

SHA256 = {  # those that were tested
    "plates.onnx": "888397b96d761c89db40bc9c305838e8652660f5e282c2cadebbe8d2951a77a8",
    "letters.onnx": "8031afb5fdc6b4d80462c9d542f1284ebd2cfddf5dbacd62609848d7e2855f44",
    "objects.onnx": "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d",
    "faces.onnx": "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    "who.onnx": "2b0e941e6f16cc048c20aee0c8e31f569118f65d702914540f7bfdc14048d78a",
}

FOLDER.mkdir(exist_ok=True)
for name, url in {**MODELS, **LICENSES}.items():
    if not (FOLDER / name).is_file():
        print(f"{name}...", flush=True)
        part = FOLDER / f"{name}.part"
        urllib.request.urlretrieve(url, part)
        digest = hashlib.sha256(part.read_bytes()).hexdigest()
        if SHA256.get(name, digest) != digest:
            raise SystemExit(f"{name} is not the file that was tested")
        part.replace(FOLDER / name)
