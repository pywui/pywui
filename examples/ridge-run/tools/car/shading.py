"""Contact shadows: how much sky each point sees, kept as a colour of the vertices."""

import bpy
import numpy as np

NAME = "contact"
DARKEST = 0.25
FARTHEST = 0.62  # at the bottom of the cabin


def bake(
    objects: list[bpy.types.Object], reach: float = 0.6, around: float | None = None
) -> None:
    """`reach`: metres; what is further hides nothing. Short in a cabin, or all is dark.

    `around`: another reach, that counts for half: how far a point is from the windows.
    """
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.render.bake.target = "VERTEX_COLORS"
    scene.world = scene.world or bpy.data.worlds.new("bake")
    scene.world.light_settings.distance = reach
    bpy.ops.mesh.primitive_plane_add(size=20)  # the road hides the sky from below
    road = bpy.context.object
    for glass in bpy.data.objects:
        glass.hide_render = glass.name.endswith(("glass", "lens"))
    for obj in objects:
        attribute = obj.data.color_attributes.new(NAME, "FLOAT_COLOR", "POINT")
        obj.data.color_attributes.active_color = attribute
        obj.data.color_attributes.render_color_index = 0
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.bake(type="AO")
        _lift(attribute)
        if around:
            near = _read(attribute)
            scene.world.light_settings.distance = around
            bpy.ops.object.bake(type="AO")
            scene.world.light_settings.distance = reach
            far = np.clip(_read(attribute), 0, 1) ** 0.5
            near[:, :3] *= FARTHEST + (1 - FARTHEST) * far[:, :3]
            attribute.data.foreach_set("color", near.ravel())
    bpy.data.objects.remove(road)
    for glass in bpy.data.objects:
        glass.hide_render = False


def lighten(objects: list[bpy.types.Object], least: float) -> None:
    """For what moves: a deep shadow would stay where nothing hides the sky any more."""
    for obj in objects:
        attribute = obj.data.color_attributes[NAME]
        attribute.data.foreach_set("color", np.maximum(_read(attribute), least).ravel())


def _lift(attribute: bpy.types.Attribute) -> None:
    colors = _read(attribute)
    colors[:, :3] = DARKEST + (1 - DARKEST) * np.clip(colors[:, :1], 0, 1)
    colors[:, 3] = 1
    attribute.data.foreach_set("color", colors.ravel())


def _read(attribute: bpy.types.Attribute) -> np.ndarray:
    colors = np.empty(len(attribute.data) * 4, np.float32)
    attribute.data.foreach_get("color", colors)
    return colors.reshape(-1, 4)
