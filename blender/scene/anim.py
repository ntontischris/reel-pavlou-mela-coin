"""Replay frames.ndjson (per-frame deltas) into keyframes: objects, materials, tint, camera, lights, mood."""

from __future__ import annotations

import gzip
import json

import numpy as np
from common import action_for, fcurve, hex_rgb, point, world
from tint import VALUES


def read_frames(path: str):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


class Track:
    """Transform + visibility keys of one object, with hold keys so linear interpolation never drifts."""

    def __init__(self):
        self.keys: list[tuple[int, list[float]]] = []
        self.vis: list[tuple[int, bool]] = []
        self.hidden = False
        self.last: list[float] | None = None
        self.last_f = -10

    def add(self, f: int, st) -> None:
        if st == 0:
            if not self.hidden:
                self.vis.append((f, True))
                self.hidden = True
            return
        if self.hidden or self.last is None:
            if self.hidden:
                self.vis.append((f, False))
                self.hidden = False
            if f > 1:
                self.keys.append((f - 1, st))  # snap: no blur streak from an old pose
        elif self.last_f < f - 1:
            self.keys.append((f - 1, self.last))  # hold until the change
        self.keys.append((f, st))
        self.last, self.last_f = st, f


def write_track(ob, tr: Track) -> None:
    if len(tr.keys) == 1:
        ob.matrix_world = world(tr.keys[0][1])
    if len(tr.keys) > 1:
        act = action_for(ob, ob.name)
        frames = np.array([k[0] for k in tr.keys], dtype=np.float32)
        loc, rot, scl, prev = [], [], [], None
        for _, m in tr.keys:
            l, q, s = world(m).decompose()
            if prev is not None:
                q.make_compatible(prev)
            prev = q
            loc.append(l), rot.append(q), scl.append(s)
        for i in range(3):
            fcurve(act, "location", i, frames, [v[i] for v in loc])
            fcurve(act, "scale", i, frames, [v[i] for v in scl])
        for i in range(4):
            fcurve(act, "rotation_quaternion", i, frames, [v[i] for v in rot])
    if tr.vis:
        vf = [v[0] for v in tr.vis]
        vv = [1.0 if v[1] else 0.0 for v in tr.vis]
        if len(vf) == 1 and vf[0] == 1:
            ob.hide_render = ob.hide_viewport = bool(vv[0])
            return
        if vf[0] > 1:
            vf, vv = [1] + vf, [1.0 - vv[0]] + vv
        act = action_for(ob, ob.name)
        fcurve(act, "hide_render", 0, vf, vv, "CONSTANT")
        fcurve(act, "hide_viewport", 0, vf, vv, "CONSTANT")


def write_material_keys(mat, keys: list[tuple[int, list]]) -> None:
    if len(keys) < 2:
        return
    nt = mat.node_tree
    act = action_for(nt, mat.name)
    frames = [k[0] for k in keys]
    base = [(*hex_rgb(k[1][0]), 1.0) for k in keys]
    for i in range(3):
        fcurve(
            act,
            'nodes["Base"].outputs[0].default_value',
            i,
            frames,
            [c[i] for c in base],
        )
    if "BSDF" in nt.nodes:
        em = [hex_rgb(k[1][1]) for k in keys]
        for i in range(3):
            fcurve(
                act,
                'nodes["BSDF"].inputs["Emission Color"].default_value',
                i,
                frames,
                [c[i] for c in em],
            )
        fcurve(
            act,
            'nodes["BSDF"].inputs["Emission Strength"].default_value',
            0,
            frames,
            [k[1][2] if k[1][1] else 0 for k in keys],
        )
        cap = 0.22 if nt.nodes["BSDF"].inputs["Metallic"].default_value > 0.99 else 1.0  # keep polished metals
        fcurve(act, 'nodes["BSDF"].inputs["Roughness"].default_value', 0, frames, [min(k[1][4], cap) for k in keys])
        if mat.surface_render_method == "BLENDED":
            fcurve(
                act,
                'nodes["BSDF"].inputs["Alpha"].default_value',
                0,
                frames,
                [k[1][3] for k in keys],
            )
    elif "Opacity" in nt.nodes:
        fcurve(
            act,
            'nodes["Opacity"].inputs[1].default_value',
            0,
            frames,
            [k[1][3] for k in keys],
        )
    elif "Alpha" in nt.nodes:
        fcurve(
            act,
            'nodes["Alpha"].inputs["Fac"].default_value',
            0,
            frames,
            [k[1][3] for k in keys],
        )


def tint_values(t: dict | None) -> list[float]:
    if not t:
        return [0.0] * len(VALUES)
    wx, wy, wz = point(t["wave"][:3])
    out = [t["all"], wx, wy, wz, t["wave"][3], t["ring"]]
    for r in t["rev"]:
        out += [r[0], -r[1], r[2]]  # three (x, z) → blender (x, -z)
    return out


def replay(frames_path: str, objs: dict, mats: dict) -> dict:
    """Returns the per-frame globals (camera, lights, fog, mood, tint, instances) for look.py / fx."""
    tracks: dict[int, Track] = {}
    mkeys: dict[str, list] = {}
    glob = {
        "cam": [],
        "light": [],
        "fog": [],
        "mood": [],
        "tint": [],
        "inst": {},
        "pts": {},
    }
    for fr in read_frames(frames_path):
        f = fr["f"] + 1
        for k, st in fr["x"].items():
            tracks.setdefault(int(k), Track()).add(f, st)
        for mid, ms in fr["m"].items():
            mkeys.setdefault(mid, []).append((f, ms))
        for key in ("cam", "light", "fog", "mood"):
            glob[key].append((f, fr[key]))
        glob["tint"].append((f, tint_values(fr["tint"])))
        for k, d in fr["inst"].items():
            glob["inst"].setdefault(int(k), []).append((f, d))
        for k, d in fr["pts"].items():
            glob["pts"].setdefault(int(k), []).append((f, d))
    for xid, ob in objs.items():
        if xid in tracks:
            write_track(ob, tracks[xid])
    for mid, keys in mkeys.items():
        if mid in mats:
            write_material_keys(mats[mid], keys)
    return glob


def write_tint(nt, tint_frames: list) -> None:
    act = action_for(nt, "Tint")
    frames = [f for f, _ in tint_frames]
    for i, name in enumerate(VALUES):
        fcurve(
            act,
            f'nodes["{name}"].outputs[0].default_value',
            0,
            frames,
            [v[i] for _, v in tint_frames],
        )
