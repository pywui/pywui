"""Real hands: a model with its skeleton, closed around the rim of the steering wheel."""

import math
from collections.abc import Iterator
from pathlib import Path

import bpy
import numpy as np
from mesh import (
    Mesh,
    from_blender,
    join,
    mirrored,
    refined,
    rim,
    smooth_normals,
    split,
    to_blender,
)
from primitives import placed
from sculpted import gear

MODEL = Path(__file__).parent / "models/right_hand.glb"
RIM = 0.0165  # radius of what they hold
LEATHER = 0.0012  # thickness of the gloves
# In the model: fingers along -z, thumb side +y, palm towards -x. On the wheel, the same
# axes put the right hand at three o'clock.
HELD = np.array([0.000, -0.014, -0.036])  # the middle of the rim, in the model
WRIST_JOINT = np.array([0.039, -0.009, 0.066])
LEAN = math.radians(17)  # the wrist is lower than the knuckles

# how much each joint closes, in degrees: knuckle, middle, last
FINGERS = {
    "index-finger": (46, 66, 40),
    "middle-finger": (49, 68, 42),
    "ring-finger": (52, 68, 42),
    "pinky-finger": (56, 64, 40),
}
# the thumb lies along the rim, on the side of the driver: degrees around x, y and z
THUMB = {
    "metacarpal": (1.5, -26.3, 1.8),
    "phalanx-proximal": (11.2, 39.7, 21.0),
    "phalanx-distal": (0.3, -12.6, -21.8),
}
JOINTS = ("proximal", "intermediate", "distal")

Part = tuple[str, Mesh]


def _lean(points: np.ndarray) -> np.ndarray:
    """Around the rim's own height, from the model to the wheel."""
    c, s = math.cos(LEAN), math.sin(LEAN)
    return points @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]])


WRIST = tuple(_lean((WRIST_JOINT - HELD)[None])[0])  # from the middle of the rim


def hands(grip: float) -> Iterator[Part]:
    """In gloves. `grip`: from the middle of the wheel to its rim. z comes to the driver."""
    hand = _closed_hand()
    hand = Mesh(_lean(hand.vertices - HELD), _lean(hand.normals), hand.faces).moved(
        LEATHER
    )
    back, palm = split(hand, _off_back)
    seam, back = split(refined(back), lambda p: -_off_back(p) - 0.0016)
    back = back.moved(0.0012)
    glove: list[Part] = [
        ("glove", palm),
        ("suit", join(back, rim(back, 0.003))),
        ("stitch", seam.moved(0.0004)),
    ]
    # its cuff, modelled along z: it points between the hand and the elbow
    turn = _rotation((1, 0, 0), 36) @ _rotation((0, 1, 0), -1)
    for look, mesh in gear("cuff").items():
        there = mesh.vertices @ _STAND.T @ turn.T + np.array(WRIST)
        glove.append((look, Mesh(there, mesh.normals @ _STAND.T @ turn.T, mesh.faces)))
    for look, mesh in glove:
        right = placed(mesh, (grip, 0, 0))
        yield look, join(right, mirrored(right))


# from up, for the cuff as modelled, to the driver
_STAND = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


def _off_back(p: np.ndarray) -> np.ndarray:
    """Negative where the glove is of cloth: the back of the hand and the root of the thumb,
    which the driver sees. In metres."""
    x, y, z = p.T
    back = _squircle((z - 0.041) / 0.031, (y - 0.002 + 0.15 * z) / 0.036)
    # along the thumb, then across it
    along, across = (
        0.91 * (y - 0.022) - 0.41 * (x - 0.021),
        0.91 * (x - 0.021) + 0.41 * (y - 0.022),
    )
    thumb = _squircle(along / 0.021, across / 0.0115)
    return np.minimum(np.maximum(back, 0.024 - x), np.maximum(thumb, 0.032 - z))


def _squircle(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return ((abs(a) ** 3 + abs(b) ** 3) ** (1 / 3) - 1) * 0.02


def _closed_hand() -> Mesh:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    new = [o for o in bpy.data.objects if o not in before]
    skeleton = next(o for o in new if o.type == "ARMATURE")
    skin = next(o for o in new if o.type == "MESH" and o.vertex_groups)
    place = np.array(skin.matrix_world)
    vertices = (
        np.array([v.co for v in skin.data.vertices]) @ place[:3, :3].T + place[:3, 3]
    )
    faces = [tuple(p.vertices) for p in skin.data.polygons]
    weights = np.zeros((len(vertices), len(skin.vertex_groups)))
    for i, v in enumerate(skin.data.vertices):
        for g in v.groups:
            weights[i, g.group] = g.weight
    names = [g.name for g in skin.vertex_groups]
    moves = _pose(
        {
            b.name: np.array(skeleton.matrix_world @ b.head_local)
            for b in skeleton.data.bones
        },
        {b.name: _parent(b.name) for b in skeleton.data.bones},
    )
    for o in new:
        bpy.data.objects.remove(o)

    weights /= weights.sum(1, keepdims=True)
    points = np.hstack([vertices, np.ones((len(vertices), 1))])
    closed = sum(
        weights[:, [k]] * (points @ moves[name].T)[:, :3]
        for k, name in enumerate(names)
    )
    return _smoother(closed, faces)


def _parent(bone: str) -> str | None:
    """The model does not say it: all its bones are on their own."""
    finger, _, joint = bone.partition("-phalanx-")
    if joint in ("intermediate", "distal"):
        before = (
            "intermediate" if joint == "distal" and finger != "thumb" else "proximal"
        )
        return f"{finger}-phalanx-{before}"
    if joint == "proximal":
        return f"{finger}-metacarpal"
    if bone.endswith("-tip"):
        return f"{bone.removesuffix('-tip')}-phalanx-distal"
    return None if bone == "wrist" else "wrist"


def _pose(
    heads: dict[str, np.ndarray], parents: dict[str, str | None]
) -> dict[str, np.ndarray]:
    """How each bone moves, from the open hand to the closed one."""
    turns: dict[str, np.ndarray] = {}
    for finger, angles in FINGERS.items():
        for joint, angle in zip(JOINTS, angles, strict=True):
            turns[f"{finger}-phalanx-{joint}"] = _rotation((0, 1, 0), angle)
    turns.update({f"thumb-{bone}": _turn(turn) for bone, turn in THUMB.items()})

    moves: dict[str, np.ndarray] = {}

    def move(name: str) -> np.ndarray:
        if name not in moves:
            here = np.eye(4)
            turn = turns.get(name, np.eye(3))
            here[:3, :3], here[:3, 3] = turn, heads[name] - turn @ heads[name]
            parent = parents[name]
            moves[name] = (move(parent) if parent else np.eye(4)) @ here
        return moves[name]

    for name in heads:
        move(name)
    return moves


def _turn(around: tuple[float, float, float]) -> np.ndarray:
    """All three at once: the direction is the axis, the length the angle."""
    angle = math.hypot(*around)
    x, y, z = (a / angle for a in around)
    return _rotation((x, y, z), angle)


def _rotation(axis: tuple[float, float, float], degrees: float) -> np.ndarray:
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]], float)
    a = math.radians(degrees)
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def _smoother(vertices: np.ndarray, faces: list) -> Mesh:
    obj = to_blender("hand", Mesh(vertices, np.zeros_like(vertices), faces))
    obj.modifiers.new("weld", "WELD").merge_threshold = 1e-5
    smooth = obj.modifiers.new("smooth", "SUBSURF")
    smooth.levels = smooth.render_levels = 1
    mesh = from_blender(obj)
    bpy.data.objects.remove(obj)
    return Mesh(mesh.vertices, smooth_normals(mesh.vertices, mesh.faces), mesh.faces)
