"""Layout of the dense city around the story (refs/ref-city.jpg): perimeter blocks of adjoining polykatoikies facing narrow
streets, kerbed sidewalks with street trees and lamps, cars parked along the kerbs, a tree in each courtyard.

Every 22-unit cell of the web filler grid becomes one block. Cells the web left empty because they touch the
story areas are filled piece by piece: each building / car / tree / lamp is placed only where it clears every
static story object, the reserved story areas and the low cameras' lines of sight. Parts are linked duplicates
of a few shared meshes (city.py builds them).

Pure Python in three.js x/z ground coordinates, so the layout can be checked without Blender.
"""

from __future__ import annotations

import base64
import math
import random

import numpy as np

CELL = 22.0
GRID_X = (-14.0, 160.0)  # web town.js filler grid
GRID_Z = (-210.0, 130.0)
PAVE = 9.2  # half paving block (sidewalk edge / kerb line)
FRONT = 7.6  # building front line from the block centre
DEPTH = 5.0  # building depth
WIDTHS = (3.8, 5.1)  # 4 or 3 buildings along a long side; the short sides take one 5.1
WALK = 8.55  # trees and lamps on the sidewalk
PARK = 9.78  # parked cars on the asphalt, along the kerb
FLOORS = (3, 4, 4, 5, 5, 6)

# story areas the camera works in, three (x0, x1, z0, z1): hoods, signs, main street, plaza (cues.js layout)
RESERVED = [
    (19, 61, -56, -16),  # Σταυρούπολη (centre 40, -36)
    (19, 61, 16, 56),  # Ευκαρπία (40, 36)
    (61, 127, -20, 20),  # Πολίχνη (94, 0)
    (41, 63, -66, -56),  # sign S (+ its three work badges)
    (95, 117, -30, -20),  # sign P
    (41, 63, 6, 16),  # sign E
    (-24, 61, -10, 13),  # main street
    (44, 88, -22, 22),  # plaza, hall, park
]
LOW_CAM = 22.0  # cameras below this height get a clear line of sight


def _cams(cams: list) -> np.ndarray:
    """(n, 6): ground position x, z, forward x, z (normalised), reach, plus height, for low cameras."""
    out = []
    for _, c in cams[::3]:
        px, py, pz = c["p"]
        if py > LOW_CAM:
            continue
        x, y, z, w = c["q"]
        fx, fz = -(2 * (x * z + w * y)), -(1 - 2 * (x * x + y * y))
        n = math.hypot(fx, fz) or 1.0
        out.append(
            (px, pz, fx / n, fz / n, min(60.0, max(12.0, c.get("focus", 20) * 1.1)), py)
        )
    return np.array(out, dtype=np.float64).reshape(-1, 6)


def _rect_of(o: dict, x: list, geo: dict):
    m = np.array(x, dtype=np.float64).reshape(4, 4).T
    p = geo.get(o["geo"])
    if p is None:
        t = m[:3, 3]
        return (t[0] - 0.5, t[0] + 0.5, t[2] - 0.5, t[2] + 0.5)
    w = p @ m[:3, :3].T + m[:3, 3]
    return (w[:, 0].min(), w[:, 0].max(), w[:, 2].min(), w[:, 2].max())


def occupied(scene_json: dict, frame0: dict) -> np.ndarray:
    """Ground rects (x0, x1, z0, z1) of every story mesh at frame 0, plus the reserved story areas."""
    geo = {}
    for g in scene_json["geometries"]:
        a = np.frombuffer(base64.b64decode(g["pos"]["b"]), dtype=np.float32)
        if a.size % 3 == 0 and a.size:
            geo[g["id"]] = a.reshape(-1, 3).astype(np.float64)
    rects = list(RESERVED)
    for o in scene_json["objects"]:
        x = frame0["x"].get(str(o["id"]))
        if o["kind"] != "mesh" or not x:
            continue
        r = _rect_of(o, x, geo)
        if (r[1] - r[0]) * (r[3] - r[2]) < 2500:  # skip the ground plane
            rects.append(r)
    return np.array(rects, dtype=np.float64)


class Site:
    """Free-space test: story rects (with a margin) and the low cameras' view cones."""

    def __init__(self, rects: np.ndarray, cams: np.ndarray):
        self.r, self.c = rects, cams

    def free(self, x: float, z: float, hx: float, hz: float, margin: float) -> bool:
        r = self.r
        hit = (r[:, 0] - margin < x + hx) & (r[:, 1] + margin > x - hx)
        hit &= (r[:, 2] - margin < z + hz) & (r[:, 3] + margin > z - hz)
        if hit.any():
            return False
        if not len(self.c):
            return True
        c = self.c
        dx, dz = x - c[:, 0], z - c[:, 1]
        along = dx * c[:, 2] + dz * c[:, 3]
        lat = np.abs(dx * c[:, 3] - dz * c[:, 2])
        rad = math.hypot(hx, hz)
        near = np.hypot(dx, dz) < 6.0 + rad
        cone = (
            (along > -rad)
            & (along < c[:, 4] + rad)
            & (lat < 2.0 + 0.35 * np.maximum(along, 0) + rad)
        )
        return not (near | cone).any()


def _side_frames():
    """Four block sides: (outward normal, tangent, run half-length for buildings)."""
    return [
        ((0, -1), (1, 0), FRONT),
        ((0, 1), (-1, 0), FRONT),
        ((1, 0), (0, 1), FRONT - DEPTH),
        ((-1, 0), (0, -1), FRONT - DEPTH),
    ]


def _yaw(nx: float, nz: float) -> float:
    """Blender Z rotation turning a prop's front (-Y) towards the three-space direction (nx, nz)."""
    return math.atan2(nx, nz)


def block(cx: float, cz: float, rnd: random.Random, site: Site | None) -> list[dict]:
    """One perimeter block centred at (cx, cz); with a site, each part only where it is free and built on."""
    ok = (lambda x, z, hx, hz, m: True) if site is None else site.free  # noqa: E731
    out: list[dict] = []
    for (nx, nz), (tx, tz), run in _side_frames():
        w = WIDTHS[1] if run < FRONT or rnd.random() < 0.45 else WIDTHS[0]
        n = max(1, round(2 * run / w))
        spans = []
        for k in range(n):
            s = -run + (k + 0.5) * (2 * run / n)
            off = FRONT - DEPTH / 2
            x, z = cx + nx * off + tx * s, cz + nz * off + tz * s
            hx, hz = (abs(nx) * DEPTH + abs(tx) * w) / 2, (abs(nz) * DEPTH + abs(tz) * w) / 2
            if ok(x, z, hx + 0.3, hz + 0.3, 1.0):
                out.append({"kind": "bld", "x": x, "z": z, "rot": _yaw(nx, nz), "w": w,
                            "v": rnd.randrange(1 << 16), "flip": rnd.random() < 0.5})
                spans.append((s - w / 2, s + w / 2))
        if site is not None:
            if not spans:
                continue
            spans = _merge(spans, run)
            out += _plates(cx, cz, (nx, nz), (tx, tz), spans)
        _sidewalk(out, cx, cz, ((nx, nz), (tx, tz)), rnd, ok, None if site is None else spans)
        if site is None and nz <= 0 and nx >= 0:  # each street once: crossings on the block's east and south
            mid = CELL / 2  # street centre line
            for s in (-8.3, 8.3):
                out.append({"kind": "zebra", "x": cx + nx * mid + tx * s, "z": cz + nz * mid + tz * s,
                            "rot": 0.0 if nx else math.pi / 2, "v": 0})
    if site is None or ok(cx, cz, 1.0, 1.0, 0.5) and len(out) > 12:
        out.append({"kind": "tree", "x": cx, "z": cz, "s": 1.7 + rnd.random() * 0.4, "v": rnd.randrange(64)})
    return out


def _merge(spans, run):
    """Contiguous built stretches of a side; the end ones reach round the block corner to the kerb."""
    out = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] < 0.2:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    grow = PAVE - run
    return [(a - grow if a <= -run + 0.1 else a, b + grow if b >= run - 0.1 else b) for a, b in out]


def _plates(cx, cz, n, t, spans) -> list[dict]:
    """Sidewalk (under the buildings, to the kerb) and half a street of asphalt along each built stretch."""
    (nx, nz), (tx, tz) = n, t
    out = []
    for a, b in spans:
        kmid, khalf = (a + b) / 2, (b - a) / 2
        for kind, d0, d1 in (("pave", FRONT - DEPTH, PAVE), ("road", PAVE - 0.05, CELL / 2)):
            if kind == "road":  # the asphalt runs on into the crossing at a corner
                a, b = (-CELL / 2 if a <= -PAVE + 0.01 else a), (CELL / 2 if b >= PAVE - 0.01 else b)
            mid, half = (a + b) / 2, (b - a) / 2
            c, h = (d0 + d1) / 2, (d1 - d0) / 2
            out.append({"kind": kind, "x": cx + nx * c + tx * mid, "z": cz + nz * c + tz * mid,
                        "hx": abs(nx) * h + abs(tx) * half, "hz": abs(nz) * h + abs(tz) * half})
        out.append({"kind": "kerb", "x": cx + nx * PAVE + tx * kmid, "z": cz + nz * PAVE + tz * kmid,
                    "hx": abs(nx) * 0.12 + abs(tx) * khalf, "hz": abs(nz) * 0.12 + abs(tz) * khalf})
    return out


def _sidewalk(out, cx, cz, frame, rnd, ok, spans) -> None:
    (nx, nz), (tx, tz) = frame
    inside = (lambda s: True) if spans is None else (lambda s: any(a + 0.6 < s < b - 0.6 for a, b in spans))  # noqa: E731
    for k, s in enumerate((-6.2, -2.1, 2.1, 6.2)):  # lamps and trees alternate along the kerb
        x, z = cx + nx * WALK + tx * s, cz + nz * WALK + tz * s
        kind = "lamp" if k % 2 == 0 else "tree"
        if kind == "tree" and rnd.random() < 0.25 or not inside(s):
            continue
        if ok(x, z, 0.6, 0.6, 0.5):
            out.append({"kind": kind, "x": x, "z": z, "rot": _yaw(-nx, -nz) + math.pi / 2,
                        "s": 1.0 + rnd.random() * 0.3, "v": rnd.randrange(64)})
    if inside(0.0) and rnd.random() < 0.7 and ok(cx + nx * WALK, cz + nz * WALK, 0.4, 0.4, 0.3):
        out.append({"kind": "bin", "x": cx + nx * WALK, "z": cz + nz * WALK, "rot": _yaw(nx, nz), "v": rnd.randrange(64)})
    for s in (-4.1, 4.1):  # potted shrubs by the entrances
        x, z = cx + nx * (FRONT + 0.25) + tx * s, cz + nz * (FRONT + 0.25) + tz * s
        if inside(s) and rnd.random() < 0.5 and ok(x, z, 0.3, 0.3, 0.3):
            out.append({"kind": "pot", "x": x, "z": z, "v": rnd.randrange(64)})
    s = -7.0 + rnd.random() * 0.3  # clear of the zebra crossings at the corners
    while s < 7.0:
        if rnd.random() < 0.72 and inside(s):
            x, z = cx + nx * PARK + tx * s, cz + nz * PARK + tz * s
            if ok(x, z, 1.1, 1.1, 0.4):
                yaw = math.atan2(-tz, tx) + (math.pi if rnd.random() < 0.5 else 0.0)
                out.append({"kind": "car", "x": x, "z": z, "rot": yaw, "v": rnd.randrange(64)})
        s += 2.35 + rnd.random() * 0.5


# open ground the city does not pave but the story keeps (hood interiors, main street verges, plaza and park)
KEEP = [
    (21.4, 58.6, -56.5, -15.5),
    (21.4, 58.6, 15.5, 56.5),
    (61, 127, -20.5, 20.5),
    (31, 56, -13, 3.5),  # main street south verge by the tower and bars; the rest of the verges are paved
    (44, 88, -22, 22),
]
RES = 1.0


def squares(fill: set, parts: list, rects: np.ndarray) -> list[tuple]:
    """Leftover grass between the blocks and the story areas, paved: row runs of free 1-unit raster cells."""
    xs, zs = zip(*cells())
    x0, z0 = min(xs) - CELL / 2, min(zs) - CELL / 2
    nx, nz = int((max(xs) - min(xs) + CELL) / RES), int((max(zs) - min(zs) + CELL) / RES)
    used = np.zeros((nz, nx), dtype=bool)

    def span(v0, v1, n, inner):
        e = 1e-6 if inner else -1e-6  # inner: fully covered cells only; else every cell touched
        lo, hi = (math.ceil, math.floor) if inner else (math.floor, math.ceil)
        return max(0, int(lo(v0 / RES - e))), min(n, int(hi(v1 / RES + e)))

    def mark(a, b, c, d, inner=False):
        """Raster cells under story / asphalt (touched) or under paving that may be overlapped (covered)."""
        i0, i1 = span(a - x0, b - x0, nx, inner)
        j0, j1 = span(c - z0, d - z0, nz, inner)
        if i0 < i1 and j0 < j1:
            used[j0:j1, i0:i1] = True

    for cx, cz in fill:
        mark(cx - CELL / 2, cx + CELL / 2, cz - CELL / 2, cz + CELL / 2)
    for p in parts:
        if p["kind"] in ("pave", "road"):
            mark(p["x"] - p["hx"], p["x"] + p["hx"], p["z"] - p["hz"], p["z"] + p["hz"], p["kind"] == "pave")
    for r in [*rects, *KEEP]:
        mark(*r)
    out = []
    for j in range(nz):
        row = ~used[j]
        i = 0
        while i < nx:
            if row[i]:
                k = i
                while k < nx and row[k]:
                    k += 1
                out.append((x0 + i * RES, x0 + k * RES, z0 + j * RES, z0 + (j + 1) * RES))
                i = k
            i += 1
    return out


def square_trees(quads: list, site: Site) -> list[dict]:
    """A few trees on the new paving, where they clear the story and the cameras."""
    rnd = random.Random(23)
    cells_ = {(round(x), round(z0)) for x0, x1, z0, _ in quads for x in np.arange(x0, x1, RES)}
    out = []
    for x, z in sorted(cells_):
        if x % 6 or z % 6 or rnd.random() < 0.35:
            continue
        if all((x + dx, z + dz) in cells_ for dx in (-1, 0, 1) for dz in (-1, 0, 1)) and site.free(x + 0.5, z + 0.5, 0.8, 0.8, 0.8):
            out.append({"kind": "tree", "x": x + 0.5, "z": z + 0.5, "s": 1.5 + rnd.random() * 0.4, "v": rnd.randrange(64)})
            if rnd.random() < 0.5 and site.free(x + 0.5, z - 0.6, 0.6, 0.3, 0.5):
                out.append({"kind": "bench", "x": x + 0.5, "z": z - 0.6, "rot": math.pi, "v": 0})
    return out


def cells():
    x = GRID_X[0]
    while x <= GRID_X[1]:
        z = GRID_Z[0]
        while z <= GRID_Z[1]:
            yield x, z
            z += CELL
        x += CELL


def plan(filler: set, site: Site) -> list[dict]:
    """filler: web-filled cell centres (rounded). Those blocks are complete; other cells place what fits."""
    rnd = random.Random(1717)
    out = []
    for cx, cz in cells():
        full = (round(cx), round(cz)) in filler
        out += block(cx, cz, rnd, None if full else site)
    return out


def filler_cells(scene_json: dict, frame0: dict) -> set:
    cells_ = set()
    for o in scene_json["objects"]:
        p = o.get("proto")
        d = frame0["inst"].get(str(o["id"]))
        if o["kind"] != "inst" or not p or p["type"] != "town_house" or not d:
            continue
        rows = np.frombuffer(base64.b64decode(d), dtype=np.float32).reshape(-1, 20)
        for m in rows:
            gx = round((m[13] - GRID_X[0]) / CELL) * CELL + GRID_X[0]
            gz = round((m[15] - GRID_Z[0]) / CELL) * CELL + GRID_Z[0]
            cells_.add((round(gx), round(gz)))
    return cells_
