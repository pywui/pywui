"""Model the car and export it to src/assets/car.glb.

blender --background --python tools/car/build.py            # export
blender --background --python tools/car/build.py -- DIR     # and render pictures in DIR
"""

import sys
from collections.abc import Iterable
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import body  # noqa: E402
import dashboard  # noqa: E402
import driver  # noqa: E402
import fittings  # noqa: E402
import interior  # noqa: E402
import materials  # noqa: E402
import mirrors  # noqa: E402
import preview  # noqa: E402
import shading  # noqa: E402
import shape  # noqa: E402
import steering  # noqa: E402
import traffic  # noqa: E402
import wheel  # noqa: E402
from mesh import Mesh, join, place, to_blender  # noqa: E402
from primitives import placed  # noqa: E402

ASSETS = HERE.parents[1] / "src/assets"
CLEAR = (
    "glass",
    "lens",
    "plate",
    "dials",
    "screen",
    "mirror_left",
    "mirror_right",
    "mirror_center",
)  # no contact shadow on them


def group(
    name: str,
    parts: Iterable[tuple[str, Mesh]],
    looks: dict,
    inside: bpy.types.Object | None = None,
) -> bpy.types.Object:
    """An empty object holding one mesh per material: one draw call each."""
    by_look: dict[str, list[Mesh]] = {}
    for look, mesh in parts:
        by_look.setdefault(look, []).append(mesh)
    empty = bpy.data.objects.new(name, None)
    empty.parent = inside
    bpy.context.collection.objects.link(empty)
    if name in driver.JOINTS:
        place(empty, *driver.JOINTS[name])
    for look, meshes in by_look.items():
        to_blender(f"{name}-{look}", join(*meshes), looks[look]).parent = empty
    return empty


def cabin_parts(skin: Mesh) -> Iterable[tuple[str, Mesh]]:
    yield from interior.parts(skin, body.outside_windows)
    yield from dashboard.parts()
    yield from mirrors.inside()
    for look, mesh in driver.body():
        yield look, placed(mesh, (driver.SEAT, 0, 0))


def solid(parent: bpy.types.Object) -> list[bpy.types.Object]:
    """Its own meshes that take a contact shadow."""
    return [
        o for o in parent.children if o.type == "MESH" and not o.name.endswith(CLEAR)
    ]


def export(name: str) -> None:
    path = ASSETS / name
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_animations=False,
        export_vertex_color="ACTIVE",
    )
    print(path.name, path.stat().st_size // 1000, "kB")


def build_traffic() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    looks = materials.create()
    vehicles = [
        group("saloon", traffic.parts(traffic.SALOON), looks),
        group("van", traffic.parts(traffic.VAN), looks),
    ]
    group("wheel", traffic.wheel(), looks)
    shading.bake(
        [p for v in vehicles for p in v.children if not p.name.endswith(CLEAR)]
    )
    export("traffic.glb")


def main() -> None:
    build_traffic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    looks = materials.create()
    skin = shape.skin()
    car = group("body", [*body.parts(skin), *fittings.parts(skin)], looks)
    cabin = group("cabin", cabin_parts(skin), looks, car)
    wheel_in_hands = group("steering", steering.parts(), looks, car)
    for joint in ("wrist_left", "wrist_right"):
        group(joint, [], looks, wheel_in_hands)
    head = group("helmet", driver.helmet(), looks, car)
    for joint in ("shoulder_left", "shoulder_right"):
        group(joint, [], looks, car)
    # the left arm, where it is when the car goes straight on; the game copies it
    arms = []
    for name in driver.ARM:
        arm = group(name, driver.arm(name), looks, car)
        start = driver.ARM[name][0] + driver.SIDE
        place(arm, tuple(start), driver.arm_turn(name))
        arms.append(arm)
    wheels = [
        group("wheel", wheel.parts(), looks),
        group("caliper", [("caliper", wheel.caliper())], looks),
    ]

    shading.bake(solid(car))
    sleeves = [part for arm in arms for part in solid(arm)]
    inside = solid(cabin) + solid(wheel_in_hands) + sleeves
    shading.bake(inside, reach=0.16, around=0.9)
    shading.lighten(sleeves, 0.6)
    shading.bake(solid(head), reach=0.2)
    for arm in arms:
        place(arm, (0, 0, 0), np.eye(3))
    export("car.glb")
    if "--" in sys.argv:
        preview.render(Path(sys.argv[sys.argv.index("--") + 1]), wheels, body.AXLES)


main()
