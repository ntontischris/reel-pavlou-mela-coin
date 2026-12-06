"""three.js materials → Blender node materials (premium toy look), with the shared Tint group in front."""

from __future__ import annotations

import base64
import os

import bpy

from common import hex_rgb
from surfaces import BY_KIND

TEX_DIR = "/content/tex"
RING_COLOR = (1.0, 0.72, 0.3, 1.0)


def load_textures(scene_json: dict) -> dict:
    os.makedirs(TEX_DIR, exist_ok=True)
    out = {}
    for t in scene_json["textures"]:
        path = f"{TEX_DIR}/{t['id']}.png"
        with open(path, "wb") as fh:
            fh.write(base64.b64decode(t["png"].split(",", 1)[1]))
        out[t["id"]] = bpy.data.images.load(path)
    return out


def _base(nt, m: dict, first: list, images: dict):
    """The node feeding the albedo: an RGB node named 'Base' (keyframed), times texture / vertex colour."""
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.name = rgb.label = "Base"
    rgb.outputs[0].default_value = (*hex_rgb(first[0]), 1.0)
    out = rgb.outputs[0]
    for src in ("map", "vertexColors"):
        if src == "map" and m["map"]:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = images[m["map"]]
            factor, alpha = tex.outputs["Color"], tex.outputs["Alpha"]
        elif src == "vertexColors" and m["vertexColors"]:
            attr = nt.nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            factor, alpha = attr.outputs["Color"], None
        else:
            continue
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(out, mul.inputs[6])
        nt.links.new(factor, mul.inputs[7])
        out = mul.outputs[2]
        if alpha is not None:
            _base.alpha = alpha
    return out


def build_material(
    m: dict, first: list, images: dict, tint: bpy.types.NodeTree
) -> bpy.types.Material:
    """first = [color, emissive, emissiveIntensity, opacity, roughness, envMapIntensity] at frame 0."""
    mat = bpy.data.materials.new(f"{m['type']}_{m['id'][:8]}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    _base.alpha = None
    color = _base(nt, m, first, images)
    normal = None
    if m.get("kind") in BY_KIND:
        color, normal = BY_KIND[m["kind"]](nt, color)
    unlit = m["type"] in ("MeshBasicMaterial", "SpriteMaterial", "PointsMaterial")
    glow = None
    if not m["noGrey"] and not unlit:
        g = nt.nodes.new("ShaderNodeGroup")
        g.node_tree = tint
        nt.links.new(color, g.inputs["Color"])
        color, glow = g.outputs["Color"], g.outputs["Glow"]

    if unlit:
        em = nt.nodes.new("ShaderNodeEmission")
        em.name = "Unlit"
        nt.links.new(color, em.inputs["Color"])
        em.inputs["Strength"].default_value = 1.0
        shader = em.outputs[0]
        if m["transparent"] or _base.alpha is not None:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix = nt.nodes.new("ShaderNodeMixShader")
            mix.name = "Alpha"
            mix.inputs["Fac"].default_value = first[3]
            if _base.alpha is not None:
                op = nt.nodes.new("ShaderNodeMath")
                op.name = "Opacity"
                op.operation = "MULTIPLY"
                op.inputs[1].default_value = first[3]
                nt.links.new(_base.alpha, op.inputs[0])
                nt.links.new(op.outputs[0], mix.inputs["Fac"])
            nt.links.new(tr.outputs[0], mix.inputs[1])
            nt.links.new(shader, mix.inputs[2])
            shader = mix.outputs[0]
            mat.surface_render_method = "BLENDED"
        nt.links.new(shader, out.inputs["Surface"])
        return mat

    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.name = "BSDF"
    nt.links.new(color, p.inputs["Base Color"])
    if normal is not None:
        nt.links.new(normal, p.inputs["Normal"])
    p.inputs["Roughness"].default_value = first[4]
    p.inputs["Metallic"].default_value = m["metal"]
    if m["metal"] > 0.5:  # coins and metal props: polished, with a clear coat sheen
        p.inputs["Roughness"].default_value = min(first[4], 0.22)
        p.inputs["Metallic"].default_value = 1.0
        p.inputs["Coat Weight"].default_value = 0.3
        # toon gold: a little self-light in the albedo colour so it reads bright, like the reference coin
        nt.links.new(color, p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = 0.22
    p.inputs["Coat Weight"].default_value = m["clearcoat"]
    p.inputs["Coat Roughness"].default_value = 0.28
    p.inputs["Emission Color"].default_value = (*hex_rgb(first[1]), 1.0)
    p.inputs["Emission Strength"].default_value = first[2] if first[1] else 0.0
    if glow is not None:
        # golden ring of the colour wave rides on the emission
        add = nt.nodes.new("ShaderNodeEmission")
        add.inputs["Color"].default_value = RING_COLOR
        nt.links.new(glow, add.inputs["Strength"])
        both = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(p.outputs[0], both.inputs[0])
        nt.links.new(add.outputs[0], both.inputs[1])
        nt.links.new(both.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(p.outputs[0], out.inputs["Surface"])
    if first[3] < 0.999 or m["transparent"]:
        p.inputs["Alpha"].default_value = first[3]
        mat.surface_render_method = "BLENDED"
    return mat


def build_all(scene_json: dict, frame0: dict, tint) -> dict:
    images = load_textures(scene_json)
    return {
        m["id"]: build_material(m, frame0["m"][m["id"]], images, tint)
        for m in scene_json["materials"]
    }
