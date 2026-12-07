"""Compositor finish: aerial haze by depth, bloom on highlights, split-tone grade, gentle vignette.

Haze follows the shot: it starts a little behind the focus distance (keyed from the camera) and takes its
colour from the keyed hemisphere light, so the grey act stays grey and the void act (sky off) gets none.
"""

from __future__ import annotations

import bpy

from common import action_for, fcurve

HAZE_MAX = 0.4
HAZE_TINT = (0.95, 0.9, 0.92)  # times the hemisphere colour
SKY_DEPTH = 500.0  # beyond this the pixel is the painted sky (clip_end 600)


def _curve(idblock, path: str, index: int = 0) -> tuple[list, list]:
    fc = idblock.animation_data.action.fcurves.find(path, index=index)
    pts = fc.keyframe_points
    return [k.co[0] for k in pts], [k.co[1] for k in pts]


def _key(nt, node, frames, values, index=0, attr="outputs[0].default_value"):
    fcurve(
        action_for(nt, "Grade"), f'nodes["{node.name}"].{attr}', index, frames, values
    )


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("CompositorNodeMath")
    n.operation, n.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _value(nt, name):
    v = nt.nodes.new("CompositorNodeValue")
    v.name = name
    return v


def _haze_factor(nt, depth, sc):
    """0 near the focus → HAZE_MAX far away; 0 on the sky; scaled by the lit amount (void act = 0)."""
    cam, world = sc.camera.data, sc.world.node_tree
    frames, focus = _curve(cam, "dof.focus_distance")
    near, far, lit = (
        _value(nt, "HazeNear"),
        _value(nt, "HazeFar"),
        _value(nt, "HazeLit"),
    )
    _key(nt, near, frames, [f * 0.8 + 15 for f in focus])
    _key(nt, far, frames, [f * 3 + 220 for f in focus])
    lf, lv = _curve(world, 'nodes["Sky"].inputs[1].default_value')
    _key(nt, lit, lf, lv)
    t = _math(
        nt,
        "DIVIDE",
        _math(nt, "SUBTRACT", depth, near.outputs[0]),
        _math(nt, "SUBTRACT", far.outputs[0], near.outputs[0]),
    )
    t = _math(nt, "POWER", _math(nt, "MINIMUM", _math(nt, "MAXIMUM", t, 0.0), 1.0), 0.8)
    ground = _math(nt, "LESS_THAN", depth, SKY_DEPTH)
    amt = _math(
        nt,
        "MULTIPLY",
        _math(nt, "MULTIPLY", t, ground),
        _math(nt, "MULTIPLY", lit.outputs[0], HAZE_MAX),
    )
    soft = nt.nodes.new(
        "CompositorNodeBlur"
    )  # soften the haze edge around motion-/DOF-blurred silhouettes
    soft.filter_type = "GAUSS"
    soft.size_x = soft.size_y = 3
    nt.links.new(amt, soft.inputs["Image"])
    return soft.outputs[0]


def _haze_colour(nt, sc):
    world = sc.world.node_tree
    rgb = nt.nodes.new("CompositorNodeRGB")
    rgb.name = "HazeColour"
    for i in range(3):
        frames, vals = _curve(world, 'nodes["Hemi"].outputs[0].default_value', i)
        _key(nt, rgb, frames, [v * HAZE_TINT[i] for v in vals], i)
    return rgb.outputs[0]


def _vignette(nt, image):
    coords = nt.nodes.new("CompositorNodeImageCoordinates")
    sep = nt.nodes.new("CompositorNodeSeparateXYZ")
    nt.links.new(coords.outputs["Normalized"], sep.inputs[0])
    sq = [_math(nt, "MULTIPLY", sep.outputs[i], sep.outputs[i]) for i in range(2)]
    r = _math(nt, "SQRT", _math(nt, "ADD", sq[0], _math(nt, "MULTIPLY", sq[1], 0.55)))
    v = _math(
        nt,
        "SUBTRACT",
        1.0,
        _math(
            nt,
            "MULTIPLY",
            _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", r, 0.45), 0.0),
            0.45,
        ),
    )
    mul = nt.nodes.new("CompositorNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    nt.links.new(image, mul.inputs[1])
    nt.links.new(v, mul.inputs[2])
    return mul.outputs[0]


def _bloom(nt, image):
    g = nt.nodes.new("CompositorNodeGlare")
    g.glare_type = "BLOOM"
    g.inputs["Threshold"].default_value = 1.3
    g.inputs["Smoothness"].default_value = 0.4
    g.inputs["Strength"].default_value = 0.5
    g.inputs["Size"].default_value = 0.55
    nt.links.new(image, g.inputs["Image"])
    return g.outputs[0]


def _tone(nt, image):
    """Split tone: cool lifted shadows, warm highlights, a touch more saturation."""
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = (0.98, 1.0, 1.04)
    cb.gamma = (1.0, 1.0, 1.0)
    cb.gain = (1.04, 1.0, 0.95)
    nt.links.new(image, cb.inputs["Image"])
    hs = nt.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = 1.2
    nt.links.new(cb.outputs[0], hs.inputs["Image"])
    return hs.outputs[0]


def build(sc) -> None:
    sc.use_nodes = True
    sc.view_layers[0].use_pass_z = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    haze = nt.nodes.new("CompositorNodeMixRGB")
    nt.links.new(_haze_factor(nt, rl.outputs["Depth"], sc), haze.inputs[0])
    nt.links.new(rl.outputs["Image"], haze.inputs[1])
    nt.links.new(_haze_colour(nt, sc), haze.inputs[2])
    out = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(
        _vignette(nt, _tone(nt, _bloom(nt, haze.outputs[0]))), out.inputs["Image"]
    )
    ad = nt.animation_data  # keyed after build.bind_slots ran: bind the slot here
    if ad.action_slot is None:
        ad.action_slot = ad.action.slots[0]
