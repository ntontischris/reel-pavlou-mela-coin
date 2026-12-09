"""three.js materials → Blender node materials (premium toy look), with the shared Tint group in front."""

from __future__ import annotations

import base64
import os

import bpy

from common import hex_rgb
from surfaces import BY_KIND

TEX_DIR = "/content/tex"
RING_COLOR = (1.0, 0.72, 0.3, 1.0)
METAL_GLOW = 0.22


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


def _emission(nt, color, strength, name: str = ""):
    """Emission shader output; color and strength are values or sockets."""
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = name or em.name
    for name, v in (("Color", color), ("Strength", strength)):
        if isinstance(v, (tuple, float, int)):
            em.inputs[name].default_value = v
        else:
            nt.links.new(v, em.inputs[name])
    return em.outputs[0]


def _variation(nt, color):
    """Painterly tone drift in world space so large flat colours never read as plastic."""
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.35
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(pos, noise.inputs["Vector"])
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 0.9, 1.07
    nt.links.new(noise.outputs["Fac"], rng.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(color, mul.inputs[6])
    nt.links.new(rng.outputs["Result"], mul.inputs[7])
    return mul.outputs[2]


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
    unlit = m["type"] in ("MeshBasicMaterial", "SpriteMaterial", "PointsMaterial")
    if m.get("kind") in BY_KIND:
        color, normal = BY_KIND[m["kind"]](nt, color)
    elif not unlit and m["metal"] <= 0.5:
        color = _variation(nt, color)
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
            if m["type"] == "SpriteMaterial":  # glows add light like the web's additive sprites, never a flat disc
                add = nt.nodes.new("ShaderNodeAddShader")
                nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], add.inputs[0])
                nt.links.new(shader, add.inputs[1])
                shader = add.outputs[0]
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
    p.inputs["Coat Weight"].default_value = m["clearcoat"]
    p.inputs["Coat Roughness"].default_value = 0.28
    p.inputs["Emission Color"].default_value = (*hex_rgb(first[1]), 1.0)
    p.inputs["Emission Strength"].default_value = first[2] if first[1] else 0.0
    glows = []
    if m["metal"] > 0.5:  # metal props: polished with a clear coat, plus a toon self-light in their colour
        p.inputs["Roughness"].default_value = min(first[4], 0.22)
        p.inputs["Metallic"].default_value = 1.0
        p.inputs["Coat Weight"].default_value = max(m["clearcoat"], 0.3)
        glows.append(_emission(nt, color, METAL_GLOW, "MetalGlow"))  # own node: keyed BSDF emission can't zero it
    else:  # soft velvet sheen: grazing edges catch the light like a painted toy
        p.inputs["Sheen Weight"].default_value = 0.35
        p.inputs["Sheen Roughness"].default_value = 0.45
        p.inputs["Sheen Tint"].default_value = (1.0, 0.95, 0.88, 1.0)
    if glow is not None:  # golden ring of the colour wave rides on the emission
        glows.append(_emission(nt, RING_COLOR, glow))
    shader = p.outputs[0]
    for e in glows:
        both = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(shader, both.inputs[0])
        nt.links.new(e, both.inputs[1])
        shader = both.outputs[0]
    nt.links.new(shader, out.inputs["Surface"])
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


def unglow_polished() -> None:
    """Coins restyle themselves (assets/coin.py polish) with their own self-light: drop the generic metal glow."""
    for mat in bpy.data.materials:
        if mat.get("coin_polished") and mat.node_tree and "MetalGlow" in mat.node_tree.nodes:
            mat.node_tree.nodes["MetalGlow"].inputs["Strength"].default_value = 0.0
