"""Static instanced meshes (the town filler) baked into single meshes with a per-instance colour attribute."""

from __future__ import annotations

import bpy
import numpy as np

from common import f32, u32, world

STRIDE = 20  # index, matrix(16, column-major), rgb


def bake(
    o: dict, geo: dict, inst_b64: str, base_world: list[float], mat
) -> bpy.types.Object | None:
    data = f32(inst_b64).reshape(-1, STRIDE)
    if not len(data):
        return None
    pos = f32(geo["pos"]["b"]).reshape(-1, 3)
    idx = (
        u32(geo["idx"]).reshape(-1, 3)
        if geo["idx"]
        else np.arange(len(pos), dtype=np.uint32).reshape(-1, 3)
    )
    n = len(data)
    mats = data[:, 1:17].reshape(n, 4, 4).transpose(0, 2, 1)  # column-major → row-major
    homo = np.c_[pos, np.ones(len(pos))]
    verts = np.einsum("nij,vj->nvi", mats, homo)[:, :, :3].reshape(-1, 3)
    faces = (idx[None, :, :] + (np.arange(n)[:, None, None] * len(pos))).reshape(-1, 3)
    me = bpy.data.meshes.new(f"town_{o['id']}")
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(faces), 3, dtype=np.int32))
    rgba = np.ones((n, len(pos), 4), dtype=np.float32)
    rgba[:, :, :3] = data[:, None, 17:20]
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set(
        "color", rgba.ravel()
    )
    me.update(calc_edges=True)
    me.shade_flat()
    ob = bpy.data.objects.new(me.name, me)
    ob.matrix_world = world(base_world)
    me.materials.append(mat)
    return ob


def tinted_copy(mat):
    """The same material, multiplied by the per-instance colour."""
    m = mat.copy()
    nt = m.node_tree
    base = nt.nodes["Base"]
    target = base.outputs[0].links[0].to_socket
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(base.outputs[0], mul.inputs[6])
    nt.links.new(attr.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], target)
    return m


def build_static(
    scene_json: dict, frame0: dict, mats: dict, collection, dynamic: set[int]
) -> None:
    geos = {g["id"]: g for g in scene_json["geometries"]}
    for o in scene_json["objects"]:
        if o["kind"] != "inst" or o["id"] in dynamic or o.get("proto"):  # tagged: assets/town.py
            continue
        d = frame0["inst"].get(str(o["id"]))
        st = frame0["x"].get(str(o["id"]))
        if not d or not st:
            continue
        ob = bake(o, geos[o["geo"]], d, st, tinted_copy(mats[o["mats"][0]]))
        if ob:
            collection.objects.link(ob)
