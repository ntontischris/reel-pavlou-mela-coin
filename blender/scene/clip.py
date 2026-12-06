"""Render a frame range of reel.blend as a JPEG sequence (draft preview clips).

blender -b reel.blend -P clip.py -- <out_dir> <first> <last> [samples]
"""

from __future__ import annotations

import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1 :]
out, first, last = argv[0], int(argv[1]), int(argv[2])
sc = bpy.context.scene
sc.frame_start, sc.frame_end = first, last
if len(argv) > 3:
    sc.eevee.taa_render_samples = int(argv[3])
sc.render.filepath = f"{out}/f_"
bpy.ops.render.render(animation=True)
