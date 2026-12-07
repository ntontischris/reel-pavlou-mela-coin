"""Builds the dense city laid out by city_plan.py: shared meshes for polykatoikies, cars, trees, lamps, bins, pots,
crossings and kerbs, placed as linked duplicates; new sidewalk / asphalt slabs reuse the web filler's materials.
"""

from __future__ import annotations

import numpy as np

from city_plan import (
    DEPTH, FLOORS, PAVE, RESERVED, WIDTHS, Site, _cams, filler_cells, occupied, plan, square_trees, squares,
)

SCALE = 1.25  # city buildings are modelled at the hood houses' size and scaled up to sit with cars and lamps
CAR_S, LAMP_S = 0.72, 0.62
PAVE_TOP, ROAD_TOP = 0.1, 0.04  # web filler paving / asphalt tops
VARIANTS = 12  # per building width
KERB = (0.82, 0.8, 0.76)


def _ground_mats(scene_json: dict) -> dict:
    """The baked web filler's paving / asphalt materials (instances.py), so new ground matches the old."""
    import bpy

    kinds = {m["id"]: m.get("kind") for m in scene_json["materials"]}
    out = {}
    for o in scene_json["objects"]:
        if o["kind"] != "inst" or o.get("proto"):
            continue
        ob = bpy.data.objects.get(f"town_{o['id']}")
        if ob is None or not ob.data.materials:
            continue
        key = "pave" if kinds.get(o["mats"][0]) == "paving" else "road"
        out.setdefault(key, ob.data.materials[0])
    return out


def _variants(mats) -> dict:
    import apartment
    import car
    import street
    import tree
    from mathutils import Matrix

    def mesh(b, name):
        me = b.to_mesh(name, Matrix.Identity(4))
        for m in mats:
            me.materials.append(m)
        return me

    out = {}
    for w in WIDTHS:
        out[w] = []
        for k in range(VARIANTS):
            fl = FLOORS[(k * 7 + int(w * 10)) % len(FLOORS)]
            p = {"w": w / SCALE, "d": DEPTH / SCALE, "h": 0.75 + (fl - 1) * 0.82 + 0.01,
                 "seed": 6 * (50 + k * 7 + int(w * 10)) + (k + int(w)) % 6,  # seed % 6 picks the wall colour
                 "lod": k % 3 != 0}
            out[w].append(mesh(apartment.build(p), f"city_bld_{w}_{k}"))
    out["car"] = [mesh(car.build({"seed": 50 + k}), f"city_car_{k}") for k in range(8)]
    out["tree"] = [mesh(tree.build({"seed": 400 + k}), f"city_tree_{k}") for k in range(6)]
    out["lamp"] = [mesh(street.lamp({}), "city_lamp")]
    out["bench"] = [mesh(street.bench({}), "city_bench")]
    out["bin"] = [mesh(_bin(c), f"city_bin_{i}") for i, c in enumerate(BINS)]
    out["pot"] = [mesh(_pot(k), f"city_pot_{k}") for k in range(3)]
    out["zebra"] = [mesh(_zebra(), "city_zebra")]
    out["kerb"] = [mesh(_kerb_ring(), "city_kerb")]
    return out


BINS = [(0.25, 0.5, 0.3), (0.3, 0.42, 0.62), (0.55, 0.56, 0.58)]


def _bin(colour):
    from parts import Builder

    b = Builder()
    b.box((0, 0, 0.28), (0.42, 0.46, 0.56), "paint", colour, bevel=0.04)
    b.box((0, 0.02, 0.58), (0.46, 0.5, 0.05), "paint", tuple(c * 0.8 for c in colour), bevel=0.02)
    for x in (-0.15, 0.15):
        b.cylinder((x, 0.22, 0.06), 0.06, 0.04, "metal", (0.15, 0.15, 0.16), axis="X", segments=10)
    return b


def _pot(k: int):
    from parts import Builder

    b = Builder()
    b.cylinder((0, 0, 0.16), 0.17, 0.32, "roof", (0.72, 0.4, 0.26), radius2=0.22, segments=12)
    b.blob((0, 0, 0.45), 0.26 + 0.05 * k, "leaf", (0.3, 0.55 + 0.04 * k, 0.3), seed=k, subdiv=2)
    return b


def _zebra():
    """Crossing stripes across a street that runs along Y (3.6 wide)."""
    from parts import Builder

    b = Builder()
    for i in range(6):
        b.box((-1.55 + i * 0.62, 0, 0.012), (0.34, 1.1, 0.02), "trim", (0.95, 0.95, 0.92))
    return b


def _kerb_ring():
    from parts import Builder

    b = Builder()
    e, t = PAVE, 0.24
    for cx, cy, sx, sy in ((0, -e, 2 * e + t, t), (0, e, 2 * e + t, t), (-e, 0, t, 2 * e), (e, 0, t, 2 * e)):
        b.box((cx, cy, 0.06), (sx, sy, 0.17), "stone", KERB, bevel=0.04)
    return b


def _kerb(p: dict, mats, coll) -> None:
    import bpy
    from mathutils import Matrix
    from parts import Builder

    b = Builder()
    b.box((p["x"], -p["z"], PAVE_TOP), (2 * p["hx"], 2 * p["hz"], 0.17), "stone", KERB, bevel=0.04)
    me = b.to_mesh("city_kerb_strip", Matrix.Identity(4))
    for m in mats:
        me.materials.append(m)
    coll.objects.link(bpy.data.objects.new(me.name, me))


def _plate(p: dict, mat, coll) -> None:
    """A slab of the web's own paving / asphalt (white vertex colour: the tinted material multiplies it)."""
    import bpy
    import bmesh

    top = PAVE_TOP if p["kind"] == "pave" else ROAD_TOP
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    hx, hz = p["hx"], p["hz"]
    for v in bm.verts:
        v.co.x, v.co.y = v.co.x * 2 * hx + p["x"], v.co.y * 2 * hz - p["z"]
        v.co.z = top if v.co.z > 0 else -0.06
    me = bpy.data.meshes.new(f"city_{p['kind']}")
    bm.to_mesh(me)
    bm.free()
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", [1.0] * 4 * len(me.vertices))
    me.materials.append(mat)
    coll.objects.link(bpy.data.objects.new(me.name, me))


def _squares_mesh(quads: list, mat, coll) -> None:
    """All leftover paving as one flat mesh (top faces only, nothing looks under it)."""
    import bpy

    q = np.array(quads, dtype=np.float32)
    n = len(q)
    v = np.empty((n, 4, 3), dtype=np.float32)
    v[:, :, 2] = PAVE_TOP
    v[:, 0, :2] = np.c_[q[:, 0], -q[:, 2]]
    v[:, 1, :2] = np.c_[q[:, 1], -q[:, 2]]
    v[:, 2, :2] = np.c_[q[:, 1], -q[:, 3]]
    v[:, 3, :2] = np.c_[q[:, 0], -q[:, 3]]
    me = bpy.data.meshes.new("city_squares")
    me.vertices.add(4 * n)
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(4 * n)
    me.loops.foreach_set("vertex_index", (np.arange(n, dtype=np.int32)[:, None] * 4 + [0, 3, 2, 1]).ravel())  # face up
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * n, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.ones(16 * n, dtype=np.float32))
    me.materials.append(mat)
    coll.objects.link(bpy.data.objects.new(me.name, me))


def build(scene_json: dict, frame0: dict, coll, mats, cams: list) -> dict:
    import bpy
    from mathutils import Matrix

    fill = filler_cells(scene_json, frame0)
    site = Site(occupied(scene_json, frame0), _cams(cams))
    parts = plan(fill, site)
    quads = squares(fill, parts, site.r[len(RESERVED):])
    parts += square_trees(quads, site)
    var = _variants(mats)
    gmats = _ground_mats(scene_json)
    sub = bpy.data.collections.new("City")
    coll.children.link(sub)
    counts: dict[str, int] = {}
    for i, p in enumerate(parts):
        k = p["kind"]
        counts[k] = counts.get(k, 0) + 1
        if k == "kerb":
            _kerb(p, mats, sub)
            continue
        if k in ("pave", "road"):
            if k in gmats:
                _plate(p, gmats[k], sub)
            continue
        if k == "bld":
            me, s, z = var[p["w"]][p["v"] % VARIANTS], SCALE, PAVE_TOP
        elif k == "car":
            me, s, z = var["car"][p["v"] % len(var["car"])], CAR_S, ROAD_TOP
        elif k == "tree":
            me, s, z = var["tree"][p["v"] % len(var["tree"])], p["s"], PAVE_TOP
        elif k in ("bin", "pot", "zebra"):
            me, s = var[k][p["v"] % len(var[k])], 1.0 if k == "zebra" else 0.75
            z = ROAD_TOP if k == "zebra" else PAVE_TOP
        else:
            me, s, z = var[k][0], LAMP_S, PAVE_TOP
        sx = -s if p.get("flip") else s
        ob = bpy.data.objects.new(f"city_{k}_{i}", me)
        ob.matrix_world = (
            Matrix.Translation((p["x"], -p["z"], z)) @ Matrix.Rotation(p.get("rot", 0.0), 4, "Z")
            @ Matrix.Diagonal((sx, s, s, 1.0))
        )
        ob["lit"] = 0.0 if k == "car" else 0.25
        sub.objects.link(ob)
    for cx, cz in fill:
        ob = bpy.data.objects.new("city_kerb", var["kerb"][0])
        ob.location = (cx, -cz, PAVE_TOP - 0.06)
        sub.objects.link(ob)
    if "pave" in gmats:
        _squares_mesh(quads, gmats["pave"], sub)
    counts["blocks"], counts["squares"] = len(fill), len(quads)
    return counts
