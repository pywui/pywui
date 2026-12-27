"""The shapes of the driver made by other tools: gear.sculta and suit.py say how."""

import math
from functools import cache
from pathlib import Path

import bpy
from mesh import Mesh, from_blender

MODELS = Path(__file__).parent / "models"
SHARP = math.radians(40)


def gear(part: str) -> dict[str, Mesh]:
    """The meshes of a part, by material."""
    shapes = _shapes("gear.glb", SHARP)
    split = {tuple(name.split("_")): mesh for name, mesh in shapes.items()}
    return {look: mesh for (name, look), mesh in split.items() if name == part}


def suit(part: str) -> Mesh:
    """Sitting at the wheel, x = 0 in the middle of the seat."""
    return _shapes("suit.glb", math.pi)[part]


@cache
def _shapes(file: str, sharp: float) -> dict[str, Mesh]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / file))
    shapes = {}
    for obj in set(bpy.data.objects) - before:
        if obj.type == "MESH":
            obj.data.transform(obj.matrix_world)
            obj.modifiers.new("weld", "WELD").merge_threshold = 1e-6
            if sharp < math.pi:
                obj.modifiers.new("sharp", "EDGE_SPLIT").split_angle = sharp
            # Blender adds a number when the car already has this name
            shapes[obj.name.split(".")[0]] = from_blender(obj)
        bpy.data.objects.remove(obj)
    return shapes
