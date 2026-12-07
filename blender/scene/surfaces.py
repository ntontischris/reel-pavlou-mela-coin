"""Procedural surface detail by material kind (refs: cobbled plaza, dark asphalt, lush grass).

Each function takes the albedo socket and returns (albedo, normal or None). Coordinates are world space, so
neighbouring objects tile seamlessly.
"""

from __future__ import annotations


def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _mul(nt, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = "MULTIPLY"
    m.inputs["Factor"].default_value = 1.0
    nt.links.new(a, m.inputs[6])
    nt.links.new(b, m.inputs[7])
    return m.outputs[2]


def _pos(nt):
    return nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]


def _bump(nt, height, strength, distance=0.02):
    b = _node(nt, "ShaderNodeBump", Strength=strength, Distance=distance)
    nt.links.new(height, b.inputs["Height"])
    return b.outputs["Normal"]


def paving(nt, color):
    """Cobbles: offset rows of stones, each a slightly different tone, dark mortar, rounded bump."""
    brick = _node(
        nt,
        "ShaderNodeTexBrick",
        Scale=1.1,
        **{"Mortar Size": 0.035, "Mortar Smooth": 0.6, "Bias": 0.0},
    )
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1)
    brick.inputs["Color2"].default_value = (0.8, 0.78, 0.76, 1)
    brick.inputs["Mortar"].default_value = (0.45, 0.42, 0.4, 1)
    nt.links.new(_pos(nt), brick.inputs["Vector"])
    noise = _node(nt, "ShaderNodeTexNoise", Scale=9.0, Detail=2.0)
    nt.links.new(_pos(nt), noise.inputs["Vector"])
    grain = _node(nt, "ShaderNodeMapRange", **{"To Min": 0.9, "To Max": 1.06})
    nt.links.new(noise.outputs["Fac"], grain.inputs["Value"])
    stone = nt.nodes.new("ShaderNodeMix")  # pull the web's salmon towards warm limestone (refs)
    stone.data_type = "RGBA"
    stone.inputs["Factor"].default_value = 0.65
    nt.links.new(color, stone.inputs[6])
    stone.inputs[7].default_value = (0.74, 0.66, 0.56, 1)
    col = _mul(nt, _mul(nt, stone.outputs[2], brick.outputs["Color"]), grain.outputs["Result"])
    return col, _bump(nt, brick.outputs["Fac"], 0.35)


def asphalt(nt, color):
    """Fine aggregate grain and soft darker patches."""
    fine = _node(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=4.0)
    nt.links.new(_pos(nt), fine.inputs["Vector"])
    big = _node(nt, "ShaderNodeTexNoise", Scale=0.6, Detail=2.0)
    nt.links.new(_pos(nt), big.inputs["Vector"])
    a = _node(nt, "ShaderNodeMapRange", **{"To Min": 0.86, "To Max": 1.1})
    nt.links.new(fine.outputs["Fac"], a.inputs["Value"])
    b = _node(nt, "ShaderNodeMapRange", **{"To Min": 0.85, "To Max": 1.05})
    nt.links.new(big.outputs["Fac"], b.inputs["Value"])
    col = _mul(nt, _mul(nt, color, a.outputs["Result"]), b.outputs["Result"])
    return col, _bump(nt, fine.outputs["Fac"], 0.12, 0.01)


def grass(nt, color):
    """Lush, uneven lawn: two scales of tone variation plus a soft mown-stripe hint."""
    n1 = _node(nt, "ShaderNodeTexNoise", Scale=1.2, Detail=3.0)
    nt.links.new(_pos(nt), n1.inputs["Vector"])
    n2 = _node(nt, "ShaderNodeTexNoise", Scale=25.0, Detail=2.0)
    nt.links.new(_pos(nt), n2.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.78, 0.86, 0.62, 1)
    ramp.color_ramp.elements[1].color = (1.08, 1.05, 0.9, 1)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    g = _node(nt, "ShaderNodeMapRange", **{"To Min": 0.88, "To Max": 1.08})
    nt.links.new(n2.outputs["Fac"], g.inputs["Value"])
    lush = nt.nodes.new("ShaderNodeMix")  # pull the web's lime towards a deep, rich lawn green (refs)
    lush.data_type = "RGBA"
    lush.inputs["Factor"].default_value = 0.55
    nt.links.new(color, lush.inputs[6])
    lush.inputs[7].default_value = (0.07, 0.3, 0.03, 1)
    col = _mul(nt, _mul(nt, lush.outputs[2], ramp.outputs["Color"]), g.outputs["Result"])
    return col, _bump(nt, n2.outputs["Fac"], 0.25, 0.01)


BY_KIND = {"paving": paving, "asphalt": asphalt, "grass": grass}
