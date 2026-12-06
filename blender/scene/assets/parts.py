"""Mesh-building toolkit for the cartoon props: a bmesh accumulator with per-part colour and material slot."""

from __future__ import annotations

import bmesh
import bpy
from mathutils import Matrix, Vector

# material slots shared by every prop (materials.py in assets builds them in this order)
def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


SLOTS = ["paint", "trim", "glass", "wood", "roof", "metal", "leaf", "bark", "stone"]


class Builder:
    """Collects parts into one bmesh. Each face gets a material slot and a colour (attribute 'Col')."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new("Col")

    def _finish(self, geom_faces, slot: str, color) -> None:
        idx = SLOTS.index(slot)
        rgba = (*(_lin(c) for c in color[:3]), 1.0)  # palettes are authored in sRGB
        for f in geom_faces:
            f.material_index = idx
            f.smooth = False
            for lp in f.loops:
                lp[self.col] = rgba

    def box(self, center, size, slot, color, bevel=0.0, segments=2, rot_z=0.0, rot_x=0.0, rot_y=0.0):
        """Box, optionally yawed (rot_z) and tilted (rot_x), bevelled for soft cartoon edges."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=Vector(size), verts=tmp.verts)
        if bevel > 0:
            b = min(bevel, min(size) * 0.45)
            bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=b, segments=segments, profile=0.5, affect="EDGES")
        m = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(rot_x, 4, "X") @ Matrix.Rotation(rot_y, 4, "Y")
        self._merge(tmp, m, slot, color, smooth=bevel > 0)

    def cylinder(
        self, center, radius, depth, slot, color, segments=12, radius2=None, axis="Z"
    ):
        tmp = bmesh.new()
        bmesh.ops.create_cone(
            tmp,
            cap_ends=True,
            segments=segments,
            radius1=radius,
            radius2=radius if radius2 is None else radius2,
            depth=depth,
        )
        rot = {
            "Z": Matrix(),
            "X": Matrix.Rotation(1.5708, 4, "Y"),
            "Y": Matrix.Rotation(1.5708, 4, "X"),
        }[axis]
        self._merge(
            tmp, Matrix.Translation(Vector(center)) @ rot, slot, color, smooth=True
        )

    def blob(
        self, center, radius, slot, color, squash=1.0, seed=0, subdiv=2, rough=0.18
    ):
        """Lumpy icosphere: foliage clumps, bushes, flower heads."""
        import random

        rnd = random.Random(seed)
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=radius)
        for v in tmp.verts:
            k = 1 + rough * (rnd.random() - 0.5) * 2
            v.co = Vector((v.co.x * k, v.co.y * k, v.co.z * k * squash))
            if v.co.z < -radius * 0.45 * squash:
                v.co.z = (
                    -radius * 0.45 * squash + (v.co.z + radius * 0.45 * squash) * 0.3
                )  # flatter underside
        self._merge(tmp, Matrix.Translation(Vector(center)), slot, color, smooth=True)

    def prism(self, center, width, depth, height, slot, color, overhang=0.0, rot_z=0.0):
        """Gable roof volume along X: triangle profile (width = along X)."""
        w, d, h = width / 2 + overhang, depth / 2 + overhang, height
        tmp = bmesh.new()
        vs = [
            tmp.verts.new(p)
            for p in (
                (-w, -d, 0),
                (w, -d, 0),
                (w, d, 0),
                (-w, d, 0),
                (-w, 0, h),
                (w, 0, h),
            )
        ]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
            tmp.faces.new([vs[i] for i in f])
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        self._merge(tmp, Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"), slot, color, smooth=False)

    def _merge(self, tmp, matrix, slot, color, smooth):
        bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
        me = bpy.data.meshes.new("_tmp")
        tmp.to_mesh(me)
        tmp.free()
        n0 = len(self.bm.faces)
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        self.bm.faces.ensure_lookup_table()
        faces = self.bm.faces[n0:]
        self._finish(faces, slot, color)
        for f in faces:
            f.smooth = smooth

    def to_mesh(self, name: str, to_local: Matrix) -> bpy.types.Mesh:
        """to_local maps the Blender-space prop (Z-up, front = -Y) into the target object's mesh space."""
        bmesh.ops.transform(self.bm, matrix=to_local, verts=self.bm.verts)
        if to_local.determinant() < 0:
            bmesh.ops.reverse_faces(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.set_sharp_from_angle(angle=0.75)  # smooth bevels, crisp flat faces
        return me
