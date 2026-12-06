"""Turntable-free still of one asset builder, in the reel's toon materials and warm sun (for asset work).

ASSET_DIR=<optional dir> blender -b --python-exit-code 1 -P preview.py -- <out.jpg> <module> <function> ['{"json": "params"}']
"""

from __future__ import annotations

import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
if os.environ.get("ASSET_DIR"):  # an agent's work-in-progress modules win
    sys.path.insert(0, os.environ["ASSET_DIR"])

import swap  # noqa: E402
import tint  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :]
out, module, func = argv[0], argv[1], argv[2]
params = json.loads(argv[3]) if len(argv) > 3 and argv[3].strip() else {}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
tnt = tint.build()
tnt.nodes["all"].outputs[0].default_value = 1.0  # fully coloured
mats = swap.toon_materials(tnt)

me = getattr(importlib.import_module(module), func)(params).to_mesh("asset", Matrix())
for m in mats:
    me.materials.append(m)
ob = bpy.data.objects.new("asset", me)
ob["lit"] = 0.25
sc.collection.objects.link(ob)

ground = bpy.data.meshes.new("ground")
ground.from_pydata(
    [(-50, -50, 0), (50, -50, 0), (50, 50, 0), (-50, 50, 0)], [], [(0, 1, 2, 3)]
)
g = bpy.data.objects.new("ground", ground)
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
    0.45,
    0.62,
    0.3,
    1,
)
g.data.materials.append(gm)
sc.collection.objects.link(g)

lo = Vector([min(v.co[i] for v in me.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in me.vertices) for i in range(3)])
centre, size = (lo + hi) / 2, max((hi - lo).length, 0.5)

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.color = 4.0, (1.0, 0.92, 0.8)
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
sc.collection.objects.link(sun)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.lens = 50
d = Vector((0.75, -1.0, 0.55)).normalized() * size * 2.0
cam.location = centre + d
cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(cam)
sc.camera = cam

w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.72, 0.95, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
sc.world = w

sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = 32
sc.render.resolution_x = sc.render.resolution_y = 900
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.render.image_settings.file_format = "JPEG"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("preview", out, "verts", len(me.vertices))
