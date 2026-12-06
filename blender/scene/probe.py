"""Diagnostics: camera state at a frame, then a quick still without depth of field.

blender -b reel.blend -P probe.py -- <out.jpg> <frame>
"""

import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1 :]
out, f = argv[0], int(argv[1])
sc = bpy.context.scene
sc.frame_set(f)
cam = sc.camera
cd = cam.data
print(
    "cam",
    tuple(round(v, 2) for v in cam.matrix_world.translation),
    "rot",
    tuple(round(v, 1) for v in cam.matrix_world.to_euler()),
)
print(
    "lens",
    round(cd.lens, 2),
    "focus",
    round(cd.dof.focus_distance, 2),
    "fstop",
    round(cd.dof.aperture_fstop, 3),
    "shift",
    cd.shift_y,
)
vis = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
print("visible meshes", len(vis), "of", sum(o.type == "MESH" for o in bpy.data.objects))
cd.dof.use_dof = False
sc.render.use_motion_blur = False
sc.render.resolution_percentage = 25
sc.eevee.taa_render_samples = 4
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
