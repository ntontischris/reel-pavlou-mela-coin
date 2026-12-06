"""Geometry and objects from scene.json: one Blender mesh per three.js geometry (shared), one object each."""

from __future__ import annotations

import bpy
import numpy as np

from common import f32, u32


def build_mesh(g: dict) -> bpy.types.Mesh:
    pos = f32(g["pos"]["b"]).reshape(-1, 3)
    idx = (
        u32(g["idx"]).reshape(-1, 3)
        if g["idx"]
        else np.arange(len(pos), dtype=np.uint32).reshape(-1, 3)
    )
    me = bpy.data.meshes.new(g["id"][:20])
    me.vertices.add(len(pos))
    me.vertices.foreach_set("co", pos.ravel())
    me.loops.add(idx.size)
    me.loops.foreach_set("vertex_index", idx.ravel().astype(np.int32))
    me.polygons.add(len(idx))
    me.polygons.foreach_set("loop_start", np.arange(0, idx.size, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(idx), 3, dtype=np.int32))
    if g["groups"]:
        mi = np.zeros(len(idx), dtype=np.int32)
        for start, count, m in g["groups"]:
            mi[start // 3 : (start + count) // 3] = m
        me.polygons.foreach_set("material_index", mi)
    loops = idx.ravel()
    if g["uv"]:
        uv = f32(g["uv"]["b"]).reshape(-1, 2)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[loops].ravel())
    if g["col"]:
        n = g["col"]["n"]
        col = f32(g["col"]["b"]).reshape(-1, n)
        rgba = np.ones((len(col), 4), dtype=np.float32)
        rgba[:, :3] = col[:, :3]
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", rgba.ravel())
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    if g["nrm"]:
        nrm = f32(g["nrm"]["b"]).reshape(-1, 3)
        me.normals_split_custom_set_from_vertices([tuple(v) for v in nrm])
    return me


def sprite_mesh() -> bpy.types.Mesh:
    me = bpy.data.meshes.new("sprite")
    me.from_pydata(
        [(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)],
        [],
        [(0, 1, 2, 3)],
    )
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    return me


def build_objects(
    scene_json: dict, mats: dict, collection
) -> dict[int, bpy.types.Object]:
    """Meshes and sprites become objects; instanced meshes and points are handled by fx/instances."""
    # sprites use their own quad (three's sprite geometry is interleaved), so only mesh geometries are built
    used = {o["geo"] for o in scene_json["objects"] if o["kind"] == "mesh"}
    meshes = {g["id"]: build_mesh(g) for g in scene_json["geometries"] if g["id"] in used}
    sprite = sprite_mesh()
    cam_target = None
    objs = {}
    for o in scene_json["objects"]:
        if o["kind"] not in ("mesh", "sprite"):
            continue
        data = sprite if o["kind"] == "sprite" else meshes[o["geo"]]
        ob = bpy.data.objects.new(f"{o['kind']}_{o['id']}", data)
        ob.rotation_mode = "QUATERNION"
        ob["xid"] = o["id"]
        # meshes are shared between objects with different colours, so materials live on the object
        while len(data.materials) < len(o["mats"]):
            data.materials.append(None)
        for slot, mid in zip(ob.material_slots, o["mats"]):
            slot.link = "OBJECT"
            slot.material = mats[mid]
        if o["kind"] == "sprite":
            cam_target = cam_target or bpy.data.objects.get("Camera")
            c = ob.constraints.new("DAMPED_TRACK")
            c.target = cam_target
            c.track_axis = "TRACK_Z"
        ob.visible_shadow = bool(o["shadow"]) and o["kind"] == "mesh"
        collection.objects.link(ob)
        objs[o["id"]] = ob
    return objs
