"""Painted sky for the world shader (refs: warm hazy horizon, clear blue zenith, big sunlit cumulus).

Everything is a function of the view direction, so it costs nothing per object: a gradient, a warm glow
around the sun, a band of hazy distant hills on the horizon and a layer of puffy clouds projected on a dome,
shaded light-to-shadow by sampling their density a step towards the sun.
"""

from __future__ import annotations

from mathutils import Vector

GRADIENT = (  # linear RGB by elevation (0 = horizon, 1 = zenith)
    (0.0, (1.0, 0.74, 0.55)),
    (0.02, (0.92, 0.82, 0.8)),
    (0.08, (0.5, 0.68, 0.97)),
    (0.3, (0.26, 0.5, 0.92)),
    (1.0, (0.16, 0.36, 0.82)),
)
HILLS = (0.48, 0.52, 0.7)
BLUE_HOUR = (  # the opening / pre-flip silence: deep blue zenith, lighter lavender-rose horizon
    (0.0, (0.42, 0.36, 0.52)),
    (0.04, (0.22, 0.26, 0.55)),
    (0.2, (0.06, 0.1, 0.32)),
    (1.0, (0.012, 0.025, 0.1)),
)
NIGHT_CLOUD = (0.1, 0.11, 0.22)
NIGHT_HILLS = (0.07, 0.08, 0.17)
CLOUD_LIT = (1.35, 1.12, 0.9)
CLOUD_SHADE = (0.5, 0.5, 0.7)
SUN_GLOW = (1.0, 0.6, 0.3)
CLOUD_RING = 2.6  # cloud count around the horizon
CLOUD_TALL = 6.0  # vertical stretch of the cloud space (by elevation)
CLOUD_BASE = 0.03  # elevation of the flat cloud bases


def _n(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _range(nt, x, lo, hi, smooth=True):
    m = _n(nt, "ShaderNodeMapRange", **{"From Min": lo, "From Max": hi})
    if smooth:
        m.interpolation_type = "SMOOTHSTEP"
    nt.links.new(x, m.inputs["Value"])
    return m.outputs["Result"]


def _mix(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    nt.links.new(fac, m.inputs["Factor"])
    for sock, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            m.inputs[sock].default_value = (*v, 1.0)
        else:
            nt.links.new(v, m.inputs[sock])
    return m.outputs[2]


def _gradient(nt, z, stops=GRADIENT):
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], (*stops[0][1], 1)
    els[1].position, els[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        els.new(pos).color = (*col, 1)
    nt.links.new(z, ramp.inputs["Fac"])
    return ramp.outputs["Color"]


def _ring(nt, sep):
    """Unit horizontal direction: seamless coordinate around the horizon."""
    flat = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], flat.inputs[0])
    nt.links.new(sep.outputs["Y"], flat.inputs[1])
    nrm = _n(nt, "ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    nt.links.new(flat.outputs[0], nrm.inputs[0])
    return nrm.outputs[0]


def _cloud_space(nt, ring, z, shift=(0.0, 0.0, 0.0)):
    """Cylinder around the camera: clouds stand upright on the horizon instead of smearing into streaks."""
    sc = _n(nt, "ShaderNodeVectorMath")
    sc.operation = "MULTIPLY_ADD"
    sc.inputs[1].default_value = (CLOUD_RING, CLOUD_RING, 0.0)
    sc.inputs[2].default_value = shift
    nt.links.new(ring, sc.inputs[0])
    up = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(_math(nt, "MULTIPLY", z, CLOUD_TALL), up.inputs[2])
    add = _n(nt, "ShaderNodeVectorMath")
    add.operation = "ADD"
    nt.links.new(sc.outputs[0], add.inputs[0])
    nt.links.new(up.outputs[0], add.inputs[1])
    return add.outputs[0]


def _density(nt, p, height):
    """Cumulus: billowy cells (voronoi) broken by fbm noise, thinning with height above a flat base."""
    noise = _n(nt, "ShaderNodeTexNoise", Scale=0.8, Detail=6.0, Roughness=0.6, Distortion=0.2)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"  # before setting inputs: Smoothness only exists for this feature
    vor.inputs["Scale"].default_value = 1.1
    vor.inputs["Smoothness"].default_value = 1.0
    for n in (noise, vor):
        nt.links.new(p, n.inputs["Vector"])
    puffs = _math(nt, "SUBTRACT", 1.0, vor.outputs["Distance"])
    d = _math(nt, "ADD", _math(nt, "MULTIPLY", noise.outputs["Fac"], 1.0), _math(nt, "MULTIPLY", puffs, 0.55))
    d = _math(nt, "SUBTRACT", d, _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", height, 0.0), 1.0))
    return _range(nt, d, 0.72, 0.84)


def _clouds(nt, sep, sun: Vector):
    ring, z = _ring(nt, sep), sep.outputs["Z"]
    height = _math(nt, "SUBTRACT", z, CLOUD_BASE)
    d = _density(nt, _cloud_space(nt, ring, z), height)
    toward = Vector((sun.x, sun.y, 0.0)).normalized() * 0.25  # sample a step up and towards the sun
    probe = _cloud_space(nt, ring, z, (toward.x, toward.y, 0.3))
    shade = _math(nt, "SUBTRACT", d, _density(nt, probe, _math(nt, "ADD", height, 0.3 / CLOUD_TALL)))
    lit = _math(nt, "ADD", _math(nt, "ADD", _math(nt, "MULTIPLY", shade, 1.8), 0.08), _math(nt, "MULTIPLY", height, 4.5), True)
    col = _mix(nt, lit, CLOUD_SHADE, CLOUD_LIT)
    base = _range(nt, height, -0.012, 0.012)  # flat-bottomed, softly
    return _math(nt, "MULTIPLY", d, base), col


def _hills(nt, sep):
    """Soft band of distant hazy hills along the horizon."""
    noise = _n(nt, "ShaderNodeTexNoise", Scale=2.2, Detail=3.0, Roughness=0.5)
    nt.links.new(_ring(nt, sep), noise.inputs["Vector"])
    top = _math(nt, "ADD", _math(nt, "MULTIPLY", noise.outputs["Fac"], 0.12), -0.035)
    return _range(nt, _math(nt, "SUBTRACT", top, sep.outputs["Z"]), -0.003, 0.004)


def build(nt, sun: Vector):
    """Returns the sky colour socket. sun = unit direction towards the key light (Blender space)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    col = _gradient(nt, sep.outputs["Z"])
    dot = _n(nt, "ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = sun
    nt.links.new(tc.outputs["Generated"], dot.inputs[0])
    glow = _math(nt, "POWER", _math(nt, "MAXIMUM", dot.outputs["Value"], 0.0), 6.0)
    low = _range(nt, sep.outputs["Z"], 0.5, -0.05)
    col = _mix(
        nt, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", glow, low), 0.55), col, SUN_GLOW
    )
    amt, cloud = _clouds(nt, sep, sun)
    col = _mix(nt, amt, col, cloud)
    haze = _mix(nt, _range(nt, sep.outputs["Z"], 0.0, 0.03), GRADIENT[1][1], HILLS)
    hills = _hills(nt, sep)
    day = _mix(nt, _math(nt, "MULTIPLY", hills, 0.85), col, haze)
    return _mix(nt, _night(nt), day, _blue_hour(nt, sep, amt, hills))


def _night(nt):
    """Value node "Night" (keyed from the web's void weight by look.world_shader): 1 = blue hour."""
    v = nt.nodes.new("ShaderNodeValue")
    v.name = "Night"
    return v.outputs[0]


def _blue_hour(nt, sep, clouds, hills):
    """Evening sky: the gradient with the same clouds as dim blue-violet silhouettes and dark hills."""
    col = _gradient(nt, sep.outputs["Z"], BLUE_HOUR)
    col = _mix(nt, _math(nt, "MULTIPLY", clouds, 0.7), col, NIGHT_CLOUD)
    return _mix(nt, _math(nt, "MULTIPLY", hills, 0.9), col, NIGHT_HILLS)
