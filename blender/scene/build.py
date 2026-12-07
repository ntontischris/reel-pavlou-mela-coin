"""Build the Blender scene from the exported motion.

blender -b --python-exit-code 1 -P build.py -- <motion_dir> <out.blend> [draft|final]
"""

from __future__ import annotations

import gzip
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

from common import bind_slots  # noqa: E402

import anim  # noqa: E402
import instances  # noqa: E402
import look  # noqa: E402
import materials  # noqa: E402
import meshes  # noqa: E402
import tint  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"))
import swap  # noqa: E402
import town  # noqa: E402


def load_json(path: str) -> dict:
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def first_frame(path: str) -> dict:
    return next(anim.read_frames(path))


def pick(motion: str, name: str) -> str:
    return next(
        p for p in (f"{motion}/{name}.gz", f"{motion}/{name}") if os.path.exists(p)
    )


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :]
    motion, out = argv[0], argv[1]
    quality = argv[2] if len(argv) > 2 else "draft"
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sj = load_json(pick(motion, "scene.json"))
    frames_path = pick(motion, "frames.ndjson")
    f0 = first_frame(frames_path)
    coll = bpy.data.collections.new("Reel")
    bpy.context.scene.collection.children.link(coll)

    tint_nt = tint.build()
    mats = materials.build_all(sj, f0, tint_nt)
    print(f"materials {len(mats)} · {time.time() - t0:.0f}s", flush=True)

    objs = meshes.build_objects(sj, mats, coll)
    print(f"objects {len(objs)} · {time.time() - t0:.0f}s", flush=True)

    g = anim.replay(frames_path, objs, mats)
    print(f"keyframes · {time.time() - t0:.0f}s", flush=True)
    cam = look.camera(g["cam"], tuple(sj["size"]), sj["viewOffsetY"])
    for ob in objs.values():
        for c in ob.constraints:
            c.target = cam  # sprites face the camera
    anim.write_tint(tint_nt, g["tint"])
    print(
        f"swapped {swap.swap_all(sj, objs, tint_nt)} · {time.time() - t0:.0f}s",
        flush=True,
    )
    look.lights(g["light"])
    look.world_shader(g["light"], g["mood"])
    dynamic = {k for k, v in g["inst"].items() if len(v) > 1}
    instances.build_static(sj, f0, mats, coll, dynamic)
    print(
        f"town {town.build(sj, f0, coll, swap.toon_materials(tint_nt), g['cam'])} · {time.time() - t0:.0f}s",
        flush=True,
    )
    print(f"bound {bind_slots()} animated datablocks", flush=True)
    look.render_settings(len(g["cam"]), tuple(sj["size"]), sj["fps"], quality)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print(f"saved {out} · {time.time() - t0:.0f}s", flush=True)


main()
