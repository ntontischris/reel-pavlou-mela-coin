"""Shared helpers: three.js → Blender coordinates, colours, base64 arrays, fast F-curve writing."""

from __future__ import annotations

import base64

import numpy as np
from mathutils import Matrix

# three.js is Y-up, Blender Z-up: (x, y, z) → (x, -z, y). Object-local data stays untouched; only world
# matrices are converted, so geometry is imported as-is.
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def world(elements: list[float]) -> Matrix:
    """three.js column-major matrixWorld → Blender world matrix."""
    m = Matrix(
        [elements[0:4], elements[4:8], elements[8:12], elements[12:16]]
    ).transposed()
    return C @ m


def point(p: list[float]) -> tuple[float, float, float]:
    return (p[0], -p[2], p[1])


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h: int, linear: bool = True) -> tuple[float, float, float]:
    rgb = ((h >> 16) & 255, (h >> 8) & 255, h & 255)
    return tuple(srgb_to_linear(v / 255) if linear else v / 255 for v in rgb)


def f32(b: str) -> np.ndarray:
    return np.frombuffer(base64.b64decode(b), dtype=np.float32)


def u32(b: str) -> np.ndarray:
    return np.frombuffer(base64.b64decode(b), dtype=np.uint32)


INTERP = {"CONSTANT": 0, "LINEAR": 1}


def fcurve(
    action, path: str, index: int, frames, values, interp: str = "LINEAR"
) -> None:
    """Write a whole F-curve in one go (keyframe_insert is far too slow for ~350k keys)."""
    n = len(frames)
    if n == 0:
        return
    fc = action.fcurves.new(path, index=index)
    fc.keyframe_points.add(n)
    co = np.empty(2 * n, dtype=np.float32)
    co[0::2] = frames
    co[1::2] = values
    fc.keyframe_points.foreach_set("co", co)
    fc.keyframe_points.foreach_set("interpolation", [INTERP[interp]] * n)
    fc.update()


def action_for(id_data, name: str):
    import bpy

    ad = id_data.animation_data or id_data.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(name)
    return ad.action


def bind_slots() -> int:
    """Blender 4.4+ slotted actions: an action assigned before it had F-curves leaves the ID without a slot,
    so nothing animates. Bind every such ID to the action's first slot."""
    import bpy

    owners = [
        *bpy.data.objects,
        *bpy.data.cameras,
        *bpy.data.lights,
        *bpy.data.node_groups,
        *(m.node_tree for m in bpy.data.materials if m.node_tree),
        *(w.node_tree for w in bpy.data.worlds if w.node_tree),
    ]
    n = 0
    for idb in owners:
        ad = idb.animation_data
        if ad and ad.action and ad.action_slot is None and len(ad.action.slots):
            ad.action_slot = ad.action.slots[0]
            n += 1
    return n
