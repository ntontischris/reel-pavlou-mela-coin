"""Render a few frames of reel.blend as JPEG stills for the live viewer.

blender -b reel.blend -P stills.py -- <out_dir> <frame> [<frame> ...]
"""

from __future__ import annotations

import sys
import time

import bpy


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :]
    out, frames = argv[0], [int(f) for f in argv[1:]]
    sc = bpy.context.scene
    for f in frames:
        t0 = time.time()
        sc.frame_set(f)
        sc.render.filepath = f"{out}/f{f:04d}.jpg"
        bpy.ops.render.render(write_still=True)
        print(f"still {f} · {time.time() - t0:.1f}s", flush=True)


main()
