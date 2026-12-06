"""The hero coin (and every coin of the rain and the plaza stacks): thick rounded rim with reeding, a raised
inner ring and an embossed € on both faces, in polished cartoon gold.

Coins keep their web materials: those carry the keyed grey→gold of the hero coin and the colour wave, so the
swap only replaces the geometry (shared per radius) and restyles those materials once (polish).
Prop space is the web cylinder's own space turned Z-up: axis = Z, radius r, thickness 0.18 r; the € reads
upright (+Y) seen from +Z and from -Z, which is upright on the hanging hero coin.
"""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix

GROOVES = 84  # reeding on the edge
SEG_PER_GROOVE = 6  # flat-topped grooves
REED_DEPTH = 0.022  # × r
GLYPH_HEIGHT = 1.0  # × r
GLYPH_RELIEF = 0.055  # × r above the field

_HALF = 0.09  # half thickness × r (web: cyl depth 0.18 r)
_FIELD = 0.035  # recessed field height
# top half, centre → edge: (radius, z, reeding weight), all × r
_TOP = [
    (0.30, _FIELD, 0),
    (0.60, _FIELD, 0),
    (0.675, _FIELD, 0),
    (0.69, _FIELD + 0.008, 0),
    (0.705, 0.072, 0),
    (0.725, 0.077, 0),
    (0.745, 0.072, 0),
    (0.76, _FIELD + 0.008, 0),
    (0.775, _FIELD, 0),
    (0.815, _FIELD, 0),
    (0.83, _FIELD + 0.007, 0),
    (0.848, 0.084, 0),
    (0.87, _HALF, 0),
    (0.93, _HALF, 0),
]
_CORNER = 0.042  # rounded rim corner radius


def _profile() -> list[tuple[float, float, float]]:
    cx, cz = 1.0 - _CORNER, _HALF - _CORNER
    arc = [
        (cx + _CORNER * math.cos(a), cz + _CORNER * math.sin(a), max(0.0, 1 - a / 0.9))
        for a in (math.radians(d) for d in (70, 45, 22, 0))
    ]
    side = [(1.0, cz * k, 1.0) for k in (0.5, 0.0, -0.5)]
    top = _TOP + arc
    bottom = [(rr, -z, w) for rr, z, w in reversed(top)]
    return top + side + bottom


def _reed(theta: float) -> float:
    """1 on a ridge, 0 in a groove, short flanks."""
    return 0.5 + 0.5 * max(-1.0, min(1.0, 1.8 * math.cos(GROOVES * theta)))


def _body(bm, r: float) -> None:
    prof = _profile()
    n = GROOVES * SEG_PER_GROOVE
    rings = []
    for rr, z, w in prof:
        ring = []
        for j in range(n):
            th = 2 * math.pi * j / n
            rad = r * (rr - REED_DEPTH * w * (1 - _reed(th)))
            ring.append(bm.verts.new((rad * math.cos(th), rad * math.sin(th), z * r)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    top = bm.verts.new((0, 0, _FIELD * r))
    bot = bm.verts.new((0, 0, -_FIELD * r))
    for j in range(n):
        k = (j + 1) % n
        bm.faces.new((top, rings[0][j], rings[0][k]))
        bm.faces.new((bot, rings[-1][k], rings[-1][j]))


def _c_outline() -> list[tuple[float, float]]:
    """The € body: a thick C opening to the right (units of glyph height)."""
    a0, a1, ro, ri, n = math.radians(44), math.radians(316), 0.47, 0.33, 40
    arc = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    outer = [(ro * math.cos(a), ro * math.sin(a)) for a in arc]
    inner = [(ri * math.cos(a), ri * math.sin(a)) for a in reversed(arc)]
    return outer + inner


def _bar(y: float) -> list[tuple[float, float]]:
    x0, x1, h = -0.56, 0.16, 0.04
    return [(x0, y - h), (x1 - 0.03, y - h), (x1, y + h), (x0 + 0.03, y + h)]


def _solid(outline: list[tuple[float, float]]) -> bpy.types.Mesh:
    """Filled, extruded and round-bevelled 2D outline (z ≥ 0 after the caller normalises)."""
    cu = bpy.data.curves.new("_euro", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = 0.015, 0.04, 4
    sp = cu.splines.new("POLY")
    sp.points.add(len(outline) - 1)
    for pt, (x, y) in zip(sp.points, outline):
        pt.co = (x, y, 0, 1)
    sp.use_cyclic_u = True
    ob = bpy.data.objects.new("_euro", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return me


def _glyph_mesh() -> bpy.types.Mesh:
    """Cartoon €: a C and two bars as separate rounded solids (bars a touch lower: no coplanar overlap);
    centred, height 1, z in [0, 1]."""
    bm = bmesh.new()
    for outline, zs in ((_c_outline(), 1.0), (_bar(0.09), 0.93), (_bar(-0.09), 0.93)):
        me = _solid(outline)
        me.transform(Matrix.Diagonal((1, 1, zs, 1)))
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    h = hi[1] - lo[1]
    bmesh.ops.transform(
        bm,
        matrix=Matrix.Diagonal((1 / h, 1 / h, 1 / (hi[2] - lo[2]), 1))
        @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])),
        verts=bm.verts,
    )
    me = bpy.data.meshes.new("_glyph")
    bm.to_mesh(me)
    bm.free()
    return me


def _add_glyphs(bm, r: float) -> None:
    me = _glyph_mesh()
    s, relief = GLYPH_HEIGHT * r, (GLYPH_RELIEF + 0.012) * r
    base = Matrix.Diagonal((s, s, relief, 1))
    sink = (_FIELD - 0.012) * r  # roots just under the field
    for face in (
        Matrix(),
        Matrix.Rotation(math.pi, 4, "Y"),
    ):  # back face: turned over, still upright
        tmp = bmesh.new()
        tmp.from_mesh(me)
        bmesh.ops.transform(
            tmp,
            matrix=face @ Matrix.Translation((0, 0, sink)) @ base,
            verts=tmp.verts,
        )
        if face.determinant() < 0:
            bmesh.ops.reverse_faces(tmp, faces=tmp.faces[:])
        part = bpy.data.meshes.new("_g")
        tmp.to_mesh(part)
        tmp.free()
        bm.from_mesh(part)
        bpy.data.meshes.remove(part)
    bpy.data.meshes.remove(me)


_MESHES: dict = {}


RECESS = "coin_recess"  # 1 on the sunken field: the material shades it a little deeper


def _mark_recess(bm, r: float) -> None:
    layer = bm.verts.layers.float.new(RECESS)
    for v in bm.verts:
        flat = abs(abs(v.co.z) - _FIELD * r) < 1e-5 * r
        v[layer] = 1.0 if flat and v.co.xy.length < 0.82 * r else 0.0


def _coin_mesh(r: float, to_local: Matrix) -> bpy.types.Mesh:
    key = (round(r, 4), tuple(round(v, 5) for row in to_local for v in row))
    me = _MESHES.get(key)
    if me is not None and me.name in bpy.data.meshes:
        return me
    bm = bmesh.new()
    _body(bm, r)
    _add_glyphs(bm, r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _mark_recess(bm, r)
    for f in bm.faces:
        f.smooth = True
        f.material_index = 0
    bmesh.ops.transform(bm, matrix=to_local, verts=bm.verts)
    if to_local.determinant() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f"coin_{r:.2f}")
    bm.to_mesh(me)
    bm.free()
    me.set_sharp_from_angle(angle=1.0)
    me.materials.append(None)
    _MESHES[key] = me
    return me


def _node(nt, kind: str, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _emission(nt, color, strength):
    em = _node(nt, "ShaderNodeEmission")
    nt.links.new(color, em.inputs["Color"])
    nt.links.new(strength, em.inputs["Strength"])
    return em.outputs[0]


def _self_light(nt, albedo):
    """Facing-weighted glow in the albedo: a bright painterly face whatever the mirror reflects."""
    lw = _node(nt, "ShaderNodeLayerWeight", Blend=0.45)
    ramp = _node(nt, "ShaderNodeMapRange", **{"To Min": 0.3, "To Max": 0.05})
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Value"])
    return _emission(nt, albedo, ramp.outputs["Result"])


def _edge_glint(nt, albedo):
    """Cartoon glints where the surface turns away: bevels, rim, reeding and the € edges catch light."""
    lw = _node(nt, "ShaderNodeLayerWeight", Blend=0.25)
    ramp = _node(nt, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.72, "To Max": 2.0})
    ramp.interpolation_type = "SMOOTHSTEP"
    nt.links.new(lw.outputs["Fresnel"], ramp.inputs["Value"])
    pale = _node(nt, "ShaderNodeMix", Factor=0.45)
    pale.data_type = "RGBA"
    pale.inputs[7].default_value = (1.0, 0.95, 0.75, 1.0)
    nt.links.new(albedo, pale.inputs[6])
    return _emission(nt, pale.outputs[2], ramp.outputs["Result"])


def _rich_gold(nt, color):
    """Warmer, more saturated and brighter yellow gold, a touch deeper in the sunken field. Hue, saturation
    and gamma leave greys neutral, so the pre-flip grey coin stays grey."""
    hsv = _node(nt, "ShaderNodeHueSaturation", Hue=0.5, Saturation=1.3, Value=1.0)
    nt.links.new(color, hsv.inputs["Color"])
    lift = _node(nt, "ShaderNodeGamma", Gamma=0.62)
    nt.links.new(hsv.outputs[0], lift.inputs["Color"])
    rec = nt.nodes.new("ShaderNodeAttribute")
    rec.attribute_name = RECESS
    deep = _node(nt, "ShaderNodeMix")
    deep.data_type, deep.blend_type = "RGBA", "MULTIPLY"
    deep.inputs[7].default_value = (0.7, 0.68, 0.66, 1.0)
    nt.links.new(rec.outputs["Fac"], deep.inputs["Factor"])
    nt.links.new(lift.outputs[0], deep.inputs[6])
    return deep.outputs[2]


def _add(nt, a, b):
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(a, add.inputs[0])
    nt.links.new(b, add.inputs[1])
    return add.outputs[0]


def polish(mat: bpy.types.Material | None) -> None:
    """Restyle a web coin material once: mirror metal with clear-coat glints, a yellower albedo, a soft
    self-light and edge glints (all colour-neutral: the grey coins stay grey, the keyed colour still rules)."""
    if mat is None or not mat.use_nodes or mat.get("coin_polished"):
        return
    nt = mat.node_tree
    p = nt.nodes.get("BSDF")
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if p is None or out is None or not p.inputs["Base Color"].links or not out.inputs["Surface"].links:
        return
    mat["coin_polished"] = 1
    p.inputs["Metallic"].default_value = 0.85  # some warm diffuse under the mirror
    p.inputs["Coat Weight"].default_value = 0.8
    p.inputs["Coat Roughness"].default_value = 0.05
    nt.links.new(_node(nt, "ShaderNodeValue").outputs[0], p.inputs["Roughness"])
    p.inputs["Roughness"].links[0].from_node.outputs[0].default_value = 0.13  # hot, tight highlights
    albedo = _rich_gold(nt, p.inputs["Base Color"].links[0].from_socket)
    nt.links.new(albedo, p.inputs["Base Color"])
    shader = out.inputs["Surface"].links[0].from_socket
    shader = _add(nt, shader, _self_light(nt, albedo))
    nt.links.new(_add(nt, shader, _edge_glint(nt, albedo)), out.inputs["Surface"])


class Coin:
    """swap.py contract: to_mesh(name, to_local); dress() swaps in place keeping the keyed web material."""

    def __init__(self, p: dict):
        self.r = float(p.get("r", 0.5))

    def to_mesh(self, name: str, to_local: Matrix) -> bpy.types.Mesh:
        return _coin_mesh(self.r, to_local)

    def dress(self, ob: bpy.types.Object, to_local: Matrix) -> None:
        web = [s.material for s in ob.material_slots]
        old = ob.data
        ob.data = self.to_mesh(ob.name, to_local)
        slot = ob.material_slots[0]
        slot.link = "OBJECT"
        slot.material = (
            web[0] if web else None
        )  # side material: no € texture map, carries the keyed colour
        polish(slot.material)
        if old.users == 0:
            bpy.data.meshes.remove(old)


def build(p: dict) -> Coin:
    return Coin(p)
