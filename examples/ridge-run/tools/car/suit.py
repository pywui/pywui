"""The driver in a race suit: a real anatomy, at the wheel, in cloth that falls by itself.

blender --background --python tools/car/suit.py     # writes models/suit.glb for driver.py

Only to change the pose or the suit. It needs MPFB, the MakeHuman extension of Blender
(https://extensions.blender.org/add-ons/mpfb/): its human is CC0. The hands, the helmet and
the boots are not from here.
Axes of Blender: x to the left of the driver, -y towards the road, z up; the seat is x = 0.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import bl_ext.user_default.mpfb  # noqa: E402, F401
from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402
from bl_ext.user_default.mpfb.services.targetservice import (  # noqa: E402
    TargetService,
)
from mesh import Mesh, from_blender, keep, to_blender  # noqa: E402

BUILD = {
    "gender": 1.0,
    "muscle": 0.6,
    "weight": 0.45,
    "height": 0.5,
    "proportions": 0.7,
}
SCALE = 0.095  # 1.70 m
HIPS = Vector((0, 0.02, 0.425))  # between both
RECLINE = 24  # degrees
KNEE, ANKLE = Vector((0.165, -0.345, 0.575)), Vector((0.125, -0.70, 0.375))
WRIST = Vector((0.211, -0.2157, 0.7905))  # as put by driver.py on the wheel
NECK = 0.93  # above, the collar
LOOSE = 0.075  # how much larger than the body
FRAMES = 45


def person() -> tuple[bpy.types.Object, bpy.types.Object]:
    build = TargetService.get_default_macro_info_dict() | BUILD
    human = HumanService.create_human(
        mask_helpers=False, macro_detail_dict=build, scale=SCALE
    )
    TargetService.bake_targets(human)
    rig = HumanService.add_builtin_rig(human, "game_engine")
    return human, rig


def sit(rig: bpy.types.Object) -> None:
    bones = rig.pose.bones

    def turn(name: str, rotation: Matrix) -> None:
        """Around its own head, in the axes of the car."""
        bpy.context.view_layer.update()
        bone = bones[name]
        head = Matrix.Translation(bone.matrix.translation)
        bone.matrix = head @ rotation.to_4x4() @ head.inverted() @ bone.matrix
        bpy.context.view_layer.update()

    def head_of(name: str) -> Vector:
        bpy.context.view_layer.update()
        return bones[name].matrix.translation.copy()

    def aim(name: str, child: str, target: Vector) -> None:
        now, wanted = head_of(child) - head_of(name), target - head_of(name)
        turn(name, now.rotation_difference(wanted).to_matrix())

    def bend(names: tuple[str, str, str], end: Vector, towards: Vector) -> None:
        """Two bones, so that the third starts at `end`."""
        a, b, c = (head_of(n) for n in names)
        upper, lower = (b - a).length, (c - b).length
        line = end - a
        far = min(line.length, upper + lower - 0.001)
        line.normalize()
        along = (upper**2 - lower**2 + far**2) / (2 * far)
        aside = (towards - line * towards.dot(line)).normalized()
        elbow = a + line * along + aside * math.sqrt(max(0, upper**2 - along**2))
        aim(names[0], names[1], elbow)
        aim(names[1], names[2], end)

    x = Vector((1, 0, 0))
    turn("pelvis", Matrix.Rotation(math.radians(-RECLINE - 8), 3, x))
    hips = (head_of("thigh_l") + head_of("thigh_r")) / 2
    bones["Root"].matrix = Matrix.Translation(HIPS - hips) @ bones["Root"].matrix
    # the back curls forward again, the head looks at the road
    for name, angle in (("spine_02", 6), ("spine_03", 8), ("neck_01", 12), ("head", 4)):
        turn(name, Matrix.Rotation(math.radians(angle), 3, x))
    for side, s in (("l", 1), ("r", -1)):
        flip = Vector((s, 1, 1))
        out = Vector((s * 0.35, -0.1, 1))
        bend((f"thigh_{side}", f"calf_{side}", f"foot_{side}"), ANKLE * flip, out)
        turn(f"foot_{side}", Matrix.Rotation(math.radians(-38), 3, x))
        aim(
            f"clavicle_{side}",
            f"upperarm_{side}",
            head_of(f"upperarm_{side}") + Vector((0, -0.02, 0.0)),
        )
        down = Vector((s * 0.45, 0, -1))
        bend(
            (f"upperarm_{side}", f"lowerarm_{side}", f"hand_{side}"), WRIST * flip, down
        )
    for name in (
        "head",
        "neck_01",
        "upperarm_l",
        "lowerarm_l",
        "hand_l",
        "thigh_l",
        "calf_l",
        "foot_l",
    ):
        print("JOINT", name, [round(v, 4) for v in head_of(name)])


def region(human: bpy.types.Object, name: str, group: str) -> bpy.types.Object:
    """A copy, posed, of what is in a group."""
    evaluated = human.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = bpy.data.meshes.new_from_object(evaluated)
    data.transform(human.matrix_world)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    index = human.vertex_groups[group].index
    out = [
        v.index for v in human.data.vertices if index not in [g.group for g in v.groups]
    ]
    _delete(obj, out)
    return obj


def _limbs(human: bpy.types.Object, suit: bpy.types.Object, group: str) -> None:
    """How much each point of the suit follows the arms, then the forearms: 0 to 1."""
    names = {g.index: g.name for g in human.vertex_groups}
    chosen = [
        v for v in human.data.vertices if group in {names[g.group] for g in v.groups}
    ]
    fore = ("lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
    for name, bones in (("arm", ("upperarm", *fore)), ("forearm", fore)):
        weights = suit.vertex_groups.new(name=name)
        for i, v in enumerate(chosen):
            follows = [g.weight for g in v.groups if names[g.group].startswith(bones)]
            weights.add([i], min(1, sum(follows)), "REPLACE")


def _weights(obj: bpy.types.Object, group: str) -> np.ndarray:
    index = obj.vertex_groups[group].index
    return np.array(
        [sum(g.weight for g in v.groups if g.group == index) for v in obj.data.vertices]
    )


def cut(suit: bpy.types.Object) -> dict[str, Mesh]:
    """The left arm in two parts, as the game bends it, and the rest without the right one.

    A part goes on under the one before it, a little deeper: no hole when the arm moves.
    """
    arm, forearm = _weights(suit, "arm"), _weights(suit, "forearm")
    whole = from_blender(suit)
    left = whole.vertices[:, 0] > 0

    def under(follows: np.ndarray) -> Mesh:
        deeper = 0.004 * np.clip((0.5 - follows) / 0.2, 0, 1)
        return Mesh(
            whole.vertices - whole.normals * deeper[:, None], whole.normals, whole.faces
        )

    return {
        "body": keep(whole, 0.5 - arm),
        "upperarm": keep(
            under(arm), np.where(left, np.minimum(arm - 0.12, 0.5 - forearm), -1)
        ),
        "forearm": keep(under(forearm), np.where(left, forearm - 0.12, -1)),
    }


def _delete(obj: bpy.types.Object, vertices: list[int]) -> None:
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.verts.ensure_lookup_table()
    bmesh.ops.delete(mesh, geom=[mesh.verts[i] for i in vertices], context="VERTS")
    mesh.to_mesh(obj.data)
    mesh.free()


def dress(suit: bpy.types.Object, body: bpy.types.Object) -> None:
    """Thick cloth, larger than the body: it falls on it and folds where the limbs bend."""
    _apply(suit, "SUBSURF", levels=1)
    _apply(suit, "DISPLACE", strength=0.011, mid_level=0)
    body.modifiers.new("collision", "COLLISION")
    body.collision.thickness_outer = 0.004
    body.collision.cloth_friction = 12
    held = suit.vertex_groups.new(name="held")
    for v in suit.data.vertices:
        ends = (v.co - WRIST * Vector((math.copysign(1, v.co.x), 1, 1))).length
        if v.co.z > NECK or v.co.y < ANKLE.y + 0.02 or ends < 0.035:
            held.add([v.index], 1, "REPLACE")
    cloth = suit.modifiers.new("cloth", "CLOTH")
    settings, contact = cloth.settings, cloth.collision_settings
    settings.quality = 10
    settings.mass = 0.4
    settings.tension_stiffness = settings.compression_stiffness = 25
    settings.shear_stiffness = 12
    settings.bending_stiffness = 5
    settings.shrink_min = -LOOSE
    settings.vertex_group_mass = "held"
    contact.collision_quality = 4
    contact.distance_min = 0.003
    contact.use_self_collision = True
    contact.self_distance_min = 0.003
    scene = bpy.context.scene
    cloth.point_cache.frame_end = scene.frame_end = FRAMES
    for frame in range(1, FRAMES + 1):
        scene.frame_set(frame)
    data = bpy.data.meshes.new_from_object(
        suit.evaluated_get(bpy.context.evaluated_depsgraph_get())
    )
    suit.modifiers.clear()
    suit.data = data
    body.modifiers.clear()
    _apply(suit, "SUBSURF", levels=1)


def _apply(obj: bpy.types.Object, kind: str, **settings: float) -> None:
    modifier = obj.modifiers.new(kind, kind)
    for name, value in settings.items():
        setattr(modifier, name, value)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=kind)


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
human, rig = person()
sit(rig)
body = region(human, "body", "body")
suit = region(human, "suit", "helper-tights")
_limbs(human, suit, "helper-tights")
bpy.data.objects.remove(human)
bpy.data.objects.remove(rig)
dress(suit, body)
if "--" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
skin = from_blender(body)
head = skin.vertices[skin.vertices[:, 1] > 0.98]
print("HEAD", head.min(0).round(3), head.max(0).round(3))
parts = cut(suit)
# all that shows of the person: a balaclava, from the collar into the helmet
from_middle = np.linalg.norm(skin.vertices[:, [0, 2]] - [0, -0.20], axis=1)
height = abs(skin.vertices[:, 1] - 0.94)
parts["neck"] = keep(skin.moved(0.003), np.minimum(0.085 - from_middle, 0.06 - height))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
for name, mesh in parts.items():
    obj = to_blender(name, mesh)
    bpy.context.view_layer.objects.active = obj
    obj.modifiers.new("fewer", "DECIMATE").ratio = 0.45
    bpy.ops.object.modifier_apply(modifier="fewer")
    v = mesh.vertices
    print("PART", name, len(obj.data.vertices), v.min(0).round(3), v.max(0).round(3))
v = parts["body"].vertices
for y in np.arange(0.35, 0.95, 0.05):
    ring = v[(abs(v[:, 1] - y) < 0.012) & (abs(v[:, 0]) < 0.06)]
    if len(ring):
        print(
            "SLICE",
            y.round(2),
            "back",
            ring[:, 2].min().round(3),
            "front",
            ring[:, 2].max().round(3),
        )
bpy.ops.export_scene.gltf(
    filepath=str(HERE / "models/suit.glb"), export_animations=False
)
