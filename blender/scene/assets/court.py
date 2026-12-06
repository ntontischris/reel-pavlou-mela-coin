"""Cartoon neighbourhood basketball court (refs/ref-aerial.jpg): terracotta apron, green playing field with
painted keys and white lines, two hoops with backboards and nets, a low rail fence and two floodlights.

Built per piece so the web build-up survives the swap: the web court (js/toys.js) is a group of sub-groups,
each tagged {type: "court", part: <name>}. part "all" assembles every piece (asset previews).

Prop space: Z-up, front = -Y, ground at z=0; court 7 (x) × 4.4 (y) like the web toy, hoops at x = ±3.1.
"""

from __future__ import annotations

import math

import bmesh
from mathutils import Matrix, Vector

from parts import Builder
from playground import _absorb, arc, ball, loft, ring, tube

APRON = (0.84, 0.43, 0.32)
FIELD = (0.3, 0.58, 0.45)
KEY = (0.8, 0.4, 0.3)
LINE = (0.98, 0.97, 0.93)
NAVY = (0.2, 0.3, 0.48)
PAD_BLUE = (0.25, 0.48, 0.82)
RIM = (0.98, 0.45, 0.18)
WHITE = (0.98, 0.98, 0.96)
IRON = (0.24, 0.25, 0.28)
FENCE = (0.27, 0.5, 0.36)
CAP = (0.99, 0.76, 0.27)
LAMP = (1.0, 0.93, 0.7)
STONE = (0.84, 0.8, 0.74)

ORIGIN = {
    "surface": (0, 0, 0),
    "fence": (0, 0, 0),
    "hoop_a": (-3.1, 0, 0),
    "hoop_b": (3.1, 0, 0),  # rotated half a turn about Z
    "light_a": (-3.6, 2.4, 0),
    "light_b": (3.6, 2.4, 0),
}
TOP = 0.11  # field surface height
LINE_PROFILE = [(-0.028, 0.0), (0.028, 0.0), (0.028, 0.012), (-0.028, 0.012)]


def line(b: Builder, path) -> None:
    loft(b, path, LINE_PROFILE, "trim", LINE, smooth=False)


def seg(b: Builder, p0, p1) -> None:
    line(b, [(p0[0], p0[1], TOP + 0.004), (p1[0], p1[1], TOP + 0.004)])


def surface(b: Builder) -> None:
    hx, hy = 3.1, 1.8
    b.box((0, 0, 0.05), (7.0, 4.4, 0.1), "paint", APRON, bevel=0.05)
    b.box((0, 0, 0.1), (6.3, 3.7, 0.02), "paint", FIELD, bevel=0.008)
    z = TOP
    for s in (-1, 1):
        b.box(
            (s * (hx - 0.5), 0, z - 0.002), (1.0, 1.2, 0.01), "paint", KEY
        )  # painted key
        b.cylinder((s * (hx - 1.0), 0, z - 0.002), 0.6, 0.01, "paint", KEY, segments=40)
        for y in (-0.6, 0.6):
            seg(b, (s * hx, y), (s * (hx - 1.0), y))
        seg(b, (s * (hx - 1.0), -0.6), (s * (hx - 1.0), 0.6))
        line(
            b,
            [
                (x, y, z + 0.004)
                for x, y, _ in arc((s * (hx - 1.0), 0), 0.6, 0, math.tau, 0, 36)
            ],
        )
        a = math.asin(1.5 / 1.62)  # three-point arc, straight to the baseline
        c = (s * 2.8, 0)
        a0, a1 = (math.pi - a, math.pi + a) if s > 0 else (-a, a)
        line(b, [(x, y, z + 0.004) for x, y, _ in arc(c, 1.62, a0, a1, 0, 30)])
        xe = c[0] - s * 1.62 * math.cos(a)
        for y in (-1.5, 1.5):
            seg(b, (xe, y), (s * hx, y))
        for k in (-1, 1):  # lane hash marks
            seg(b, (s * (hx - 0.55), k * 0.6), (s * (hx - 0.55), k * 0.72))
    b.cylinder((0, 0, z - 0.002), 0.55, 0.01, "paint", KEY, segments=40)
    line(b, [(x, y, z + 0.004) for x, y, _ in arc((0, 0), 0.55, 0, math.tau, 0, 36)])
    seg(b, (0, -hy), (0, hy))
    line(b, [(-hx, -hy, z + 0.004), (hx, -hy, z + 0.004)])
    line(b, [(-hx, hy, z + 0.004), (hx, hy, z + 0.004)])
    seg(b, (-hx, -hy - 0.028), (-hx, hy + 0.028))
    seg(b, (hx, -hy - 0.028), (hx, hy + 0.028))


def fence(b: Builder) -> None:
    hx, hy, top = 3.42, 2.12, 0.7
    for y in (-hy, hy):  # long sides, open in the middle of the front for the gate
        xs = [-hx + k * hx * 2 / 12 for k in range(13)]
        for i, x in enumerate(xs):
            if y < 0 and abs(x) < 0.4:
                continue
            b.cylinder((x, y, top / 2), 0.035, top, "metal", FENCE, segments=8)
            ball(b, (x, y, top + 0.02), 0.05, "paint", CAP)
        for z in (0.3, 0.62):
            if y < 0:
                tube(b, [(-hx, y, z), (-0.6, y, z)], 0.022, "metal", FENCE, n=8)
                tube(b, [(0.6, y, z), (hx, y, z)], 0.022, "metal", FENCE, n=8)
            else:
                tube(b, [(-hx, y, z), (hx, y, z)], 0.022, "metal", FENCE, n=8)
    for x in (-hx, hx):  # short ends
        for k in range(1, 7):
            y = -hy + k * hy * 2 / 7
            b.cylinder((x, y, top / 2), 0.035, top, "metal", FENCE, segments=8)
            ball(b, (x, y, top + 0.02), 0.05, "paint", CAP)
        for z in (0.3, 0.62):
            tube(b, [(x, -hy, z), (x, hy, z)], 0.022, "metal", FENCE, n=8)


def hoop(b: Builder) -> None:
    """Faces +x (towards the court from x = -3.1): base, padded pole, arm, backboard, rim, net."""
    b.box((-0.12, 0, 0.12), (0.62, 0.55, 0.24), "paint", NAVY, bevel=0.08, segments=3)
    b.cylinder((0, 0, 1.25), 0.065, 2.3, "metal", NAVY, segments=14)
    b.cylinder((0, 0, 0.7), 0.11, 0.9, "paint", PAD_BLUE, segments=16)  # safety pad
    tube(b, [(0, 0, 2.3), (0.05, 0, 2.38), (0.12, 0, 2.38)], 0.045, "metal", NAVY)
    tube(b, [(0, 0, 1.95), (0.1, 0, 2.08)], 0.03, "metal", NAVY)
    b.box((0.12, 0, 2.2), (0.05, 0.95, 0.62), "trim", WHITE, bevel=0.03)
    for y in (-0.47, 0.47):  # coloured frame
        b.box((0.15, y, 2.2), (0.02, 0.04, 0.64), "trim", RIM, bevel=0.01)
    for z in (1.89, 2.51):
        b.box((0.15, 0, z), (0.02, 0.98, 0.04), "trim", RIM, bevel=0.01)
    for y in (-0.15, 0.15):  # shooter's square
        b.box((0.152, y, 2.12), (0.01, 0.025, 0.2), "trim", RIM)
    for z in (2.02, 2.22):
        b.box((0.152, 0, z), (0.01, 0.325, 0.025), "trim", RIM)
    rc, rz = 0.33, 2.0
    ring(b, (rc, 0, rz), 0.18, 0.018, "metal", RIM, n=24)
    b.box((0.17, 0, rz - 0.01), (0.06, 0.08, 0.03), "metal", RIM, bevel=0.01)
    n, depth = 12, 0.32
    for k in range(n):  # net: criss-cross strings narrowing downwards
        for d in (-1, 1):
            pts = []
            for j in range(5):
                u = j / 4
                a = (k + d * u * 1.5) * math.tau / n
                r = 0.18 - 0.07 * u
                pts.append((rc + r * math.cos(a), r * math.sin(a), rz - depth * u))
            tube(b, pts, 0.006, "trim", WHITE, n=4)
    ring(b, (rc, 0, rz - depth), 0.11, 0.008, "trim", WHITE, n=16)


def light(b: Builder) -> None:
    """Floodlight mast; the lamp bank faces -y (towards the court) and glows (proto lit)."""
    b.cylinder((0, 0, 0.1), 0.2, 0.2, "stone", STONE, segments=14)
    b.cylinder((0, 0, 2.15), 0.08, 4.1, "metal", IRON, radius2=0.055, segments=12)
    tube(b, [(-0.4, 0, 4.12), (0.4, 0, 4.12)], 0.035, "metal", IRON)
    tilt = 0.45
    for x in (-0.24, 0.24):
        for z in (4.25, 4.52):
            b.box(
                (x, -0.02, z), (0.26, 0.14, 0.24), "metal", IRON, bevel=0.03, rot_x=tilt
            )
            b.box(
                (x, -0.1, z - 0.04),
                (0.2, 0.03, 0.18),
                "glass",
                LAMP,
                bevel=0.02,
                rot_x=tilt,
            )
    b.box((0, 0.06, 4.39), (0.66, 0.05, 0.6), "metal", IRON, bevel=0.02)


PIECES = {
    "surface": surface,
    "fence": fence,
    "hoop_a": hoop,
    "hoop_b": hoop,
    "light_a": light,
    "light_b": light,
}


def build(p: dict) -> Builder:
    part = p.get("part", "all")
    b = Builder()
    if part != "all":
        PIECES[part](b)
        return b
    for name, fn in PIECES.items():
        piece = Builder()
        fn(piece)
        m = Matrix.Translation(ORIGIN[name]) @ (
            Matrix.Rotation(math.pi, 4, "Z") if name == "hoop_b" else Matrix()
        )
        bmesh.ops.transform(piece.bm, matrix=m, verts=piece.bm.verts)
        _absorb(b, piece)
    return b
