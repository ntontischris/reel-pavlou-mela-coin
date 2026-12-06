"""Swap tagged web props (userData.proto) for the detailed cartoon models, keeping their animated objects.

The tagged mesh keeps its object (so its keyed transform/visibility stay) and gets the new mesh data; the
prop's other meshes (userData.skip) are deleted.
"""

from __future__ import annotations

import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import apartment  # noqa: E402
import car  # noqa: E402
import coin  # noqa: E402
import street  # noqa: E402
import hall  # noqa: E402
import house  # noqa: E402
import person  # noqa: E402
import playground  # noqa: E402
import court  # noqa: E402
import tree  # noqa: E402
from parts import SLOTS  # noqa: E402

# per slot: roughness, metallic, coat, emission (lit windows)
LOOK = {
    "paint": (0.78, 0.0, 0.0),
    "trim": (0.55, 0.0, 0.15),
    "glass": (0.08, 0.0, 0.6),
    "wood": (0.7, 0.0, 0.1),
    "roof": (0.62, 0.0, 0.1),
    "metal": (0.35, 0.7, 0.0),
    "leaf": (0.62, 0.0, 0.0),
    "bark": (0.85, 0.0, 0.0),
    "stone": (0.82, 0.0, 0.0),
}


def dwelling(p: dict):
    """Mostly polykatoikies (dense Pavlos Melas), the odd detached house in between."""
    return (house.build if int(p.get("seed", 0)) % 5 == 4 else apartment.build)(p)


BUILDERS = {
    "car": car.build,
    "coin": coin.build,
    "lamp": street.lamp,
    "bench": street.bench,
    "house": dwelling,
    "tree": tree.build,
    "hall": hall.build,
    "person": person.build,
    "playground": playground.build,
    "court": court.build,
}

# three local (Y-up) ← prop space (Z-up): (x, y, z)_three = (x, z, -y)_blender
TO_THREE = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def _local(elements: list[float]) -> Matrix:
    e = elements
    return Matrix([e[0:4], e[4:8], e[8:12], e[12:16]]).transposed()


def prop_material(slot: str, tint) -> bpy.types.Material:
    rough, metal, coat = LOOK[slot]
    mat = bpy.data.materials.new(f"toon_{slot}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Col"
    # painterly breakup: low-frequency noise nudges value ±8%
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = 0.92
    ramp.inputs["To Max"].default_value = 1.08
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(col.outputs["Color"], mul.inputs[6])
    nt.links.new(ramp.outputs["Result"], mul.inputs[7])
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = tint
    nt.links.new(mul.outputs[2], g.inputs["Color"])
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.name = "BSDF"
    nt.links.new(g.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    if slot == "leaf":
        p.inputs["Subsurface Weight"].default_value = 0.15
        p.inputs["Subsurface Radius"].default_value = (0.3, 0.5, 0.15)
    if slot == "glass":
        lit = nt.nodes.new("ShaderNodeAttribute")
        lit.attribute_type = "OBJECT"
        lit.attribute_name = "lit"
        p.inputs["Emission Color"].default_value = (1.0, 0.62, 0.28, 1)
        nt.links.new(lit.outputs["Fac"], p.inputs["Emission Strength"])
    shader = p.outputs[0]
    em = nt.nodes.new("ShaderNodeEmission")  # colour-wave golden ring
    em.inputs["Color"].default_value = (1.0, 0.72, 0.3, 1.0)
    nt.links.new(g.outputs["Glow"], em.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(shader, add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return mat


_TOON: list = []


def toon_materials(tint) -> list:
    """One shared material per slot, built once."""
    if not _TOON:
        _TOON.extend(prop_material(s, tint) for s in SLOTS)
    return _TOON


def swap_all(scene_json: dict, objs: dict, tint) -> dict:
    mats = toon_materials(tint)
    counts: dict[str, int] = {}
    swapping = False  # a prop's skipped meshes follow its tagged mesh in export order
    for o in scene_json["objects"]:
        ob = objs.get(o["id"])
        if ob is None:
            continue
        if o.get("skip"):
            if swapping:
                bpy.data.objects.remove(ob)
                del objs[o["id"]]
            continue
        p = o.get("proto")
        swapping = bool(p) and p["type"] in BUILDERS
        if not swapping:
            continue
        b = BUILDERS[p["type"]](p)
        to_local = _local(p["local"]).inverted() @ TO_THREE
        if hasattr(
            b, "dress"
        ):  # coins keep their keyed web material (grey→gold), restyled
            b.dress(ob, to_local)
            counts[p["type"]] = counts.get(p["type"], 0) + 1
            continue
        old = ob.data
        ob.data = b.to_mesh(f"{p['type']}_{o['id']}", to_local)
        for m in mats:
            ob.data.materials.append(m)
        for slot in ob.material_slots:
            slot.link = "DATA"
        ob["lit"] = 2.5 if p.get("lit") else 0.25
        if old.users == 0:
            bpy.data.meshes.remove(old)
        counts[p["type"]] = counts.get(p["type"], 0) + 1
    return counts
