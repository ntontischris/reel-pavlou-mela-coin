"""The colour-wave shader of the web version as a shared Blender node group.

Everything is grey except inside: the wave sphere from the flipping coin (limited to the main-street band),
the three neighbourhood reveal discs, and the global finale amount. Its Value nodes are keyframed per frame
from the exported tint uniforms (see anim.tint_keys). Positions are Blender world space.
"""

from __future__ import annotations

import bpy

VALUES = ["all", "wx", "wy", "wz", "wr", "ring"] + [
    f"r{i}{k}" for i in range(3) for k in "xyr"
]


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _smooth_off(nt, x, lo, hi):
    """1 - smoothstep(lo, hi, x)."""
    m = nt.nodes.new("ShaderNodeMapRange")
    m.interpolation_type = "SMOOTHSTEP"
    m.inputs["To Min"].default_value = 1.0
    m.inputs["To Max"].default_value = 0.0
    nt.links.new(x, m.inputs["Value"])
    for sock, v in (("From Min", lo), ("From Max", hi)):
        if isinstance(v, (int, float)):
            m.inputs[sock].default_value = v
        else:
            nt.links.new(v, m.inputs[sock])
    return m.outputs["Result"]


def build() -> bpy.types.NodeTree:
    nt = bpy.data.node_groups.new("Tint", "ShaderNodeTree")
    nt.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor")
    nt.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    nt.interface.new_socket("Glow", in_out="OUTPUT", socket_type="NodeSocketFloat")
    gin = nt.nodes.new("NodeGroupInput")
    gout = nt.nodes.new("NodeGroupOutput")
    v = {}
    for name in VALUES:
        n = nt.nodes.new("ShaderNodeValue")
        n.name = n.label = name
        v[name] = n.outputs[0]
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs[0])
    px, py = sep.outputs[0], sep.outputs[1]

    # wave sphere, limited to |three z| = |blender y| < 11 (+3 soft edge)
    wc = nt.nodes.new("ShaderNodeCombineXYZ")
    for i, k in enumerate("xyz"):
        nt.links.new(v["w" + k], wc.inputs[i])
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    nt.links.new(pos, dist.inputs[0])
    nt.links.new(wc.outputs[0], dist.inputs[1])
    d0 = dist.outputs["Value"]
    band = _smooth_off(nt, _math(nt, "ABSOLUTE", py), 11.0, 14.0)
    on = _math(nt, "GREATER_THAN", v["wr"], 0.01)
    wave = _math(
        nt,
        "MULTIPLY",
        _math(
            nt,
            "MULTIPLY",
            _smooth_off(nt, d0, _math(nt, "SUBTRACT", v["wr"], 2.5), v["wr"]),
            band,
        ),
        on,
    )
    col = _math(nt, "MAXIMUM", v["all"], wave)

    # three neighbourhood discs in the ground plane
    for i in range(3):
        dx = _math(nt, "SUBTRACT", px, v[f"r{i}x"])
        dy = _math(nt, "SUBTRACT", py, v[f"r{i}y"])
        d = _math(
            nt,
            "SQRT",
            _math(
                nt, "ADD", _math(nt, "MULTIPLY", dx, dx), _math(nt, "MULTIPLY", dy, dy)
            ),
        )
        r = v[f"r{i}r"]
        disc = _math(
            nt,
            "MULTIPLY",
            _smooth_off(nt, d, _math(nt, "SUBTRACT", r, 4.0), r),
            _math(nt, "GREATER_THAN", r, 0.01),
        )
        col = _math(nt, "MAXIMUM", col, disc)

    # grey = luminance with a cool tint, mixed back towards the true colour by `col`
    rgb = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(gin.outputs["Color"], rgb.inputs[0])
    lum = _math(
        nt,
        "ADD",
        _math(
            nt,
            "ADD",
            _math(nt, "MULTIPLY", rgb.outputs[0], 0.299),
            _math(nt, "MULTIPLY", rgb.outputs[1], 0.587),
        ),
        _math(nt, "MULTIPLY", rgb.outputs[2], 0.114),
    )
    grey = nt.nodes.new("ShaderNodeCombineColor")
    for i, k in enumerate((0.93, 0.97, 1.05)):
        nt.links.new(_math(nt, "MULTIPLY", lum, k), grey.inputs[i])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(col, mix.inputs["Factor"])
    nt.links.new(grey.outputs[0], mix.inputs[6])
    nt.links.new(gin.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], gout.inputs["Color"])

    # golden ring on the wave front
    x = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", d0, v["wr"]), 1.4)
    ring = _math(
        nt,
        "MULTIPLY",
        _math(
            nt,
            "MULTIPLY",
            _math(
                nt, "EXPONENT", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", x, x), -1.0)
            ),
            band,
        ),
        _math(nt, "MULTIPLY", on, v["ring"]),
    )
    nt.links.new(ring, gout.inputs["Glow"])
    return nt
