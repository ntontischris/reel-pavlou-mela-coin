"""The town around the neighbourhoods: the web's instanced boxes/spheres become cartoon houses and trees.

Variants are shared meshes (height bucket × wall colour), placed as linked duplicates at each instance.
"""

from __future__ import annotations

import base64

import bpy
import numpy as np
from mathutils import Matrix, Vector

import tree
from common import world
from swap import dwelling

STRIDE = 20  # index, matrix(16, column-major), rgb (linear)
TO_THREE = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
H_STEP = 0.8
TREE_VARIANTS = 8


def _srgb(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _rows(b64: str) -> np.ndarray:
    return np.frombuffer(base64.b64decode(b64), dtype=np.float32).reshape(-1, STRIDE)


def _mesh(builder, name: str, mats) -> bpy.types.Mesh:
    me = builder.to_mesh(name, TO_THREE)
    for m in mats:
        me.materials.append(m)
    return me


def _place(name, me, base: Matrix, pos, scale, coll) -> None:
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = base @ Matrix.Translation(Vector(pos)) @ Matrix.Scale(scale, 4)
    coll.objects.link(ob)


def houses(rows: np.ndarray, base: Matrix, coll, mats) -> int:
    cache: dict[tuple, bpy.types.Mesh] = {}
    for i, r in enumerate(rows):
        m = r[1:17]
        h = float(np.linalg.norm(m[4:7]))
        hq = max(2.0, round(h / H_STEP) * H_STEP)
        rgb = tuple(round(_srgb(float(c)), 3) for c in r[17:20])
        key = (hq, rgb)
        if key not in cache:
            p = {
                "w": 5.0,
                "h": hq,
                "d": 5.0,
                "rgb": rgb,
                "seed": len(cache) * 31 + 5,
                "lod": True,
            }
            cache[key] = _mesh(dwelling(p), f"town_house_{len(cache)}", mats)
        _place(f"town_h{i}", cache[key], base, (m[12], m[13], m[14]), 1.0, coll)
    return len(cache)


def trees(rows: np.ndarray, base: Matrix, coll, mats) -> None:
    variants = [
        _mesh(tree.build({"seed": 100 + k}), f"town_tree_{k}", mats)
        for k in range(TREE_VARIANTS)
    ]
    for i, r in enumerate(rows):
        m = r[1:17]
        s = float(np.linalg.norm(m[0:3]))
        pos = (m[12], 0.05, m[14])
        _place(f"town_t{i}", variants[i % TREE_VARIANTS], base, pos, 2.0 * s, coll)


def build(scene_json: dict, frame0: dict, coll, mats) -> dict:
    out = {}
    for o in scene_json["objects"]:
        p = o.get("proto")
        if o["kind"] != "inst" or not p:
            continue
        d, st = frame0["inst"].get(str(o["id"])), frame0["x"].get(str(o["id"]))
        if not d or not st:
            continue
        # world() gives C @ M; the instance offsets are in that object's three-space
        base = world(st)
        if p["type"] == "town_house":
            out["house_variants"] = houses(_rows(d), base, coll, mats)
            out["houses"] = len(_rows(d))
        elif p["type"] == "town_tree":
            trees(_rows(d), base, coll, mats)
            out["trees"] = len(_rows(d))
    return out
