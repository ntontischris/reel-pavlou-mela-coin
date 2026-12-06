"""Cartoon playground (refs/ref-street.jpg, ref-aerial.jpg): rubber safety surface, low fence, swing set,
slide tower, climbing dome, spring rider, see-saw, bench and a small tree.

Built per piece so the web build-up (each piece drops in, the see-saw rocks) survives the swap: the web
playground (js/toys.js) is a group of sub-groups, each tagged {type: "playground", part: <name>}, and each
piece is modelled around its sub-group's origin. part "all" assembles every piece (asset previews).

Prop space: Z-up, front = -Y, ground at z=0; the surface is 5 × 4 like the web toy.
"""

from __future__ import annotations

import math
import random

import bmesh
from mathutils import Matrix, Vector

from parts import Builder

CORAL = (0.95, 0.42, 0.36)
SUN = (0.99, 0.76, 0.27)
SKY = (0.33, 0.6, 0.9)
LEAF = (0.42, 0.72, 0.4)
PLUM = (0.58, 0.42, 0.78)
TEAL = (0.36, 0.7, 0.66)
TEAL_DK = (0.3, 0.6, 0.58)
CREAM = (0.96, 0.9, 0.78)
STONE = (0.84, 0.8, 0.74)
WOOD = (0.76, 0.5, 0.3)
IRON = (0.24, 0.25, 0.28)
WHITE = (0.98, 0.97, 0.94)
ORANGE = (0.98, 0.55, 0.2)
BARK = (0.45, 0.3, 0.2)
LEAVES = [(0.33, 0.56, 0.3), (0.4, 0.63, 0.32), (0.29, 0.5, 0.29), (0.47, 0.65, 0.3)]

# sub-group origins (prop space x, y; three: x, -y) — keep in step with toys.js playground()
ORIGIN = {
    "pad": (0, 0, 0),
    "fence": (0, 0, 0),
    "swing": (-1.2, 1.1, 0),
    "seat_a": (-1.65, 1.1, 0),
    "seat_b": (-0.75, 1.1, 0),
    "slide": (1.55, 1.0, 0),
    "climber": (0.25, -0.05, 0),
    "rider": (0.55, -1.3, 0),
    "bench": (1.85, -1.62, 0),
    "tree": (0.42, 1.52, 0),
    "seesaw": (-1.2, -1.15, 0.45),
    "seesaw_base": (-1.2, -1.15, 0),
}


# ---------- swept geometry (shared with court.py) ----------
def circle(r: float, n: int = 10) -> list:
    return [
        (r * math.cos(a * math.tau / n), r * math.sin(a * math.tau / n))
        for a in range(n)
    ]


def loft(
    b: Builder,
    path,
    profile,
    slot: str,
    color,
    closed: bool = False,
    smooth: bool = True,
) -> None:
    """Sweep a closed 2D profile (side, up) along a 3D path; open paths get end caps."""
    pts = [Vector(p) for p in path]
    n = len(pts)
    tmp = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if (closed or i > 0) else p
        c = pts[(i + 1) % n] if (closed or i < n - 1) else p
        t = (c - a).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        side = t.cross(up).normalized()
        nrm = side.cross(t).normalized()
        if nrm.z < 0 or (abs(t.z) >= 0.9 and nrm.x < 0):
            nrm = -nrm
        rings.append([tmp.verts.new(p + side * u + nrm * v) for u, v in profile])
    m = len(profile)
    for i in range(n if closed else n - 1):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(m):
            tmp.faces.new((r0[k], r0[(k + 1) % m], r1[(k + 1) % m], r1[k]))
    if not closed:
        tmp.faces.new(rings[0])
        tmp.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
    b._merge(tmp, Matrix(), slot, color, smooth=smooth)


def tube(
    b: Builder, path, r: float, slot: str, color, n: int = 10, closed: bool = False
) -> None:
    loft(b, path, circle(r, n), slot, color, closed=closed)


def ring(
    b: Builder,
    center,
    radius: float,
    r: float,
    slot: str,
    color,
    n: int = 28,
    tilt=None,
) -> None:
    """Horizontal torus (tilt: optional rotation matrix about its centre)."""
    c = Vector(center)
    path = []
    for k in range(n):
        v = Vector(
            (
                radius * math.cos(k * math.tau / n),
                radius * math.sin(k * math.tau / n),
                0,
            )
        )
        path.append(c + (tilt @ v if tilt else v))
    tube(b, path, r, slot, color, n=8, closed=True)


def ball(b: Builder, center, r: float, slot: str, color) -> None:
    b.blob(center, r, slot, color, rough=0.0, subdiv=2)


def arc(c, r: float, a0: float, a1: float, z: float, n: int = 16) -> list:
    return [
        (
            c[0] + r * math.cos(a0 + (a1 - a0) * k / n),
            c[1] + r * math.sin(a0 + (a1 - a0) * k / n),
            z,
        )
        for k in range(n + 1)
    ]


# ---------- pieces ----------
def pad(b: Builder) -> None:
    b.box((0, 0, 0.05), (4.8, 3.8, 0.1), "paint", TEAL, bevel=0.04)
    for x, y, rx, ry in (
        (0, 1.92, 5.0, 0.16),
        (0, -1.92, 5.0, 0.16),
        (2.42, 0, 0.16, 4.0),
        (-2.42, 0, 0.16, 4.0),
    ):
        b.box((x, y, 0.08), (rx, ry, 0.16), "stone", CREAM, bevel=0.05)  # rounded kerb
    for x in (-1.65, -0.75):  # soft landing under the swings
        b.cylinder((x, 1.1, 0.105), 0.5, 0.02, "paint", CORAL, segments=32)
    b.box(
        (1.55, -1.1, 0.105), (0.9, 0.6, 0.02), "paint", SUN, bevel=0.2
    )  # slide runout
    b.cylinder((0.25, -0.05, 0.105), 0.95, 0.02, "paint", TEAL_DK, segments=40)
    for k in range(1, 10):  # rubber tile seams
        b.box((-2.4 + k * 0.48, 0, 0.1), (0.018, 3.8, 0.008), "paint", TEAL_DK)
    for k in range(1, 8):
        b.box((0, -1.9 + k * 0.475, 0.1), (4.8, 0.018, 0.008), "paint", TEAL_DK)
    b.cylinder((-1.2, -1.15, 0.105), 0.6, 0.02, "paint", PLUM, segments=32)
    rnd = random.Random(3)
    cols = [SUN, CORAL, SKY, LEAF, WHITE]
    for k in range(14):  # stepping-stone dots
        x, y = -0.6 + rnd.random() * 1.6, -1.75 + rnd.random() * 0.4
        if k < 7:
            x, y = 2.0 + rnd.random() * 0.3, -0.5 + k * 0.28
        b.cylinder(
            (x, y, 0.11),
            0.07 + rnd.random() * 0.04,
            0.02,
            "paint",
            cols[k % 5],
            segments=14,
        )


def fence(b: Builder) -> None:
    hx, hy, top = 2.42, 1.92, 0.62
    xs = [-hx + k * hx * 2 / 10 for k in range(11)]
    ys = [-hy + k * hy * 2 / 8 for k in range(9)]
    posts = [(x, y) for x in xs for y in (-hy, hy)] + [
        (x, y) for x in (-hx, hx) for y in ys[1:-1]
    ]
    gate = lambda x, y: y < 0 and abs(x) < 0.5 and abs(y + hy) < 0.01  # noqa: E731
    cols = [CORAL, SUN, SKY, LEAF]
    for i, (x, y) in enumerate(posts):
        if gate(x, y):
            continue
        b.cylinder((x, y, top / 2), 0.04, top, "paint", WHITE, segments=10)
        ball(b, (x, y, top + 0.03), 0.065, "paint", cols[i % 4])
    for z in (0.28, 0.5):  # rails, open at the front gate
        tube(
            b,
            [
                (-0.5, -hy, z),
                (-hx, -hy, z),
                (-hx, hy, z),
                (hx, hy, z),
                (hx, -hy, z),
                (0.5, -hy, z),
            ],
            0.025,
            "paint",
            LEAF,
            n=8,
        )
    for x in (-0.5, 0.5):  # gate arch
        b.cylinder((x, -hy, 0.55), 0.05, 1.1, "paint", SUN, segments=12)
    tube(
        b,
        [
            (
                0.5 * math.cos(a * math.pi / 12),
                -hy,
                1.1 + 0.18 * math.sin(a * math.pi / 12),
            )
            for a in range(13)
        ],
        0.055,
        "paint",
        CORAL,
    )


def swing(b: Builder) -> None:
    h, w = 2.02, 1.0
    tube(b, [(-w - 0.08, 0, h), (w + 0.08, 0, h)], 0.065, "paint", CORAL, n=12)
    for x in (-w, w):
        for y in (-0.55, 0.55):
            tube(
                b,
                [(x * 1.04, y, 0.0), (x, y * 0.06, h - 0.02)],
                0.055,
                "paint",
                SKY,
                n=12,
            )
            b.cylinder((x * 1.04, y, 0.06), 0.11, 0.12, "stone", STONE, segments=12)
        ball(b, (x * 1.08, 0, h), 0.11, "paint", SUN)
        tube(b, [(x, -0.3, 1.0), (x, 0.3, 1.0)], 0.035, "paint", SKY)  # A-frame brace
    for x in (-0.65, -0.25, 0.25, 0.65):
        b.cylinder((x, 0, h - 0.07), 0.04, 0.06, "metal", IRON, segments=8)  # hangers


def seat(b: Builder, col) -> None:
    for x in (-0.2, 0.2):  # chains of little links
        for k in range(16):
            z = 1.93 - k * 0.085
            ring(
                b,
                (x, 0, z),
                0.045,
                0.009,
                "metal",
                IRON,
                n=8,
                tilt=Matrix.Rotation(math.pi / 2, 3, "Y" if k % 2 else "X"),
            )
    strap = [
        (-0.24 + 0.48 * k / 8, 0, 0.58 + 0.06 * ((k - 4) / 4) ** 2) for k in range(9)
    ]
    loft(
        b,
        strap,
        [(-0.15, -0.03), (0.15, -0.03), (0.15, 0.03), (-0.15, 0.03)],
        "trim",
        col,
    )
    for x in (-0.22, 0.22):
        b.box((x, 0, 0.6), (0.05, 0.2, 0.06), "metal", IRON, bevel=0.015)


def slide(b: Builder) -> None:
    s, deck = 0.42, 1.15
    for x in (-s, s):
        for y in (-s, s):
            b.cylinder((x, y, 1.0), 0.065, 2.0, "paint", CORAL, segments=12)
            b.cylinder((x, y, 0.05), 0.1, 0.1, "stone", STONE, segments=12)
    b.box((0, 0, deck), (0.96, 0.96, 0.08), "wood", WOOD, bevel=0.03)
    b.prism((0, 0, 2.0), 1.0, 1.0, 0.5, "roof", SUN, overhang=0.1)
    b.cylinder((0, 0, 2.75), 0.018, 0.5, "metal", IRON, segments=6)  # pennant
    ball(b, (0, 0, 3.0), 0.04, "paint", SUN)
    b.box((0.17, 0, 2.88), (0.3, 0.015, 0.18), "trim", CORAL, bevel=0.007, rot_y=-0.08)
    b.box(
        (s + 0.02, 0, deck + 0.33), (0.05, 0.78, 0.5), "paint", LEAF, bevel=0.04
    )  # side panel
    b.cylinder(
        (s + 0.05, 0, deck + 0.33), 0.15, 0.03, "paint", SUN, axis="X", segments=20
    )  # porthole
    b.box((-s - 0.02, 0, deck + 0.33), (0.05, 0.78, 0.5), "paint", SKY, bevel=0.04)
    for k in range(4):
        b.box(
            (-s - 0.05, -0.27 + k * 0.18, deck + 0.33),
            (0.03, 0.1, 0.1),
            "paint",
            (SUN, CORAL, LEAF, WHITE)[k],
            bevel=0.03,
        )
    for y in (-0.36, 0.36):  # front handrail hoop
        b.cylinder((y, -s, deck + 0.3), 0.03, 0.55, "paint", SUN, segments=8)
    # ladder at the back (+y)
    for x in (-0.24, 0.24):
        tube(b, [(x, s + 0.42, 0), (x, s + 0.02, deck + 0.55)], 0.04, "paint", SKY)
    for k in range(5):
        u = (k + 1) / 6
        b.cylinder(
            (0, s + 0.42 - 0.4 * u, deck * u),
            0.03,
            0.48,
            "paint",
            SUN,
            axis="X",
            segments=8,
        )
    # chute: U profile down the front (-y) with a flat runout
    chute = []
    for k in range(15):
        u = k / 14
        y = -s - u * 1.55
        z = deck + 0.06 - (deck - 0.2) * (3 * u * u - 2 * u**3)
        chute.append((0, y, z))
    prof = [
        (-0.3, 0.22),
        (-0.3, 0.0),
        (0.3, 0.0),
        (0.3, 0.22),
        (0.25, 0.22),
        (0.25, 0.05),
        (-0.25, 0.05),
        (-0.25, 0.22),
    ]
    loft(b, chute, prof, "trim", SKY, smooth=False)
    for x in (-0.3, 0.3):
        tube(
            b, [(x * 0.92 + c[0], c[1], c[2] + 0.24) for c in chute], 0.035, "trim", SKY
        )
    b.box((0, -s - 1.45, 0.08), (0.12, 0.1, 0.16), "metal", IRON, bevel=0.02)


def climber(b: Builder) -> None:
    r = 0.72
    cols = [CORAL, SUN, SKY]
    for k in range(3):  # three arches crossing at the top
        a = k * math.pi / 3
        rot = Matrix.Rotation(a, 3, "Z")
        path = [
            rot
            @ Vector(
                (r * math.cos(t * math.pi / 14), 0, r * math.sin(t * math.pi / 14))
            )
            for t in range(15)
        ]
        tube(b, path, 0.04, "paint", cols[k], n=10)
        for v in (path[0], path[-1]):
            b.cylinder((v.x, v.y, 0.04), 0.08, 0.08, "stone", STONE, segments=10)
    for z, col in ((0.3, LEAF), (0.56, PLUM)):
        rr = math.sqrt(r * r - z * z)
        ring(b, (0, 0, z), rr, 0.03, "paint", col, n=24)
    ball(b, (0, 0, r + 0.02), 0.09, "paint", WHITE)


def rider(b: Builder) -> None:
    b.cylinder((0, 0, 0.03), 0.28, 0.06, "stone", STONE, segments=20)
    coil = [
        (0.11 * math.cos(t * 0.6), 0.11 * math.sin(t * 0.6), 0.06 + t * 0.011)
        for t in range(30)
    ]
    tube(b, coil, 0.022, "metal", (0.55, 0.57, 0.6), n=6)
    b.blob((0, 0, 0.5), 0.26, "paint", SUN, squash=0.75, rough=0.0)  # duck body
    b.blob((0, 0.2, 0.55), 0.1, "paint", SUN, squash=1.4, rough=0.0)  # tail
    b.blob((0, -0.18, 0.78), 0.15, "paint", SUN, rough=0.0)  # head
    b.box((0, -0.34, 0.76), (0.12, 0.12, 0.05), "trim", ORANGE, bevel=0.03)  # beak
    for x in (-0.08, 0.08):
        b.blob((x, -0.29, 0.83), 0.025, "trim", IRON, rough=0.0)
        b.blob(
            (x * 3.2, 0.02, 0.53),
            0.1,
            "paint",
            (0.98, 0.84, 0.45),
            squash=0.5,
            rough=0.0,
        )  # wings
    b.cylinder(
        (0, -0.14, 0.82), 0.02, 0.38, "metal", CORAL, axis="X", segments=8
    )  # handle
    for x in (-0.19, 0.19):
        ball(b, (x, -0.14, 0.82), 0.035, "paint", CORAL)
    b.box((0, 0.02, 0.62), (0.18, 0.22, 0.04), "trim", CORAL, bevel=0.02)  # saddle


def bench(b: Builder) -> None:
    for k in range(3):  # seat faces +y (into the playground), back at -y
        b.box((0, 0.1 - k * 0.1, 0.4), (1.0, 0.085, 0.04), "wood", WOOD, bevel=0.012)
    for k in range(2):
        b.box(
            (0, -0.17, 0.53 + k * 0.12),
            (1.0, 0.03, 0.08),
            "wood",
            WOOD,
            bevel=0.01,
            rot_x=0.15,
        )
    for x in (-0.42, 0.42):
        b.box((x, 0.08, 0.2), (0.05, 0.05, 0.4), "metal", IRON, bevel=0.012)
        b.box(
            (x, -0.14, 0.33), (0.05, 0.05, 0.66), "metal", IRON, bevel=0.012, rot_x=0.15
        )
        b.box((x, -0.02, 0.38), (0.05, 0.3, 0.04), "metal", IRON, bevel=0.012)


def tree(b: Builder) -> None:
    rnd = random.Random(7)
    b.cylinder((0, 0, 0.15), 0.26, 0.1, "stone", CREAM, segments=20)  # planter ring
    b.cylinder((0, 0, 0.75), 0.07, 1.4, "bark", BARK, radius2=0.045, segments=9)
    for k in range(7):
        ang = k / 7 * math.tau + rnd.random() * 0.5
        rr = 0.0 if k == 0 else 0.26 + rnd.random() * 0.08
        z = 1.75 + (0.2 if k == 0 else (rnd.random() - 0.3) * 0.3)
        c = LEAVES[k % 4]
        b.blob(
            (math.cos(ang) * rr, math.sin(ang) * rr, z),
            0.38 if k == 0 else 0.26 + rnd.random() * 0.08,
            "leaf",
            c,
            seed=rnd.random(),
            squash=0.85,
            rough=0.12,
            subdiv=3,
        )


def seesaw(b: Builder) -> None:
    """Plank around its pivot (origin at the pivot, 0.45 up); rocks about the Y axis in the web."""
    b.box((0, 0, 0.04), (2.2, 0.24, 0.06), "paint", LEAF, bevel=0.025)
    b.cylinder((0, 0, 0), 0.06, 0.3, "metal", IRON, axis="Y", segments=12)
    for s in (-1, 1):
        b.box(
            (s * 0.88, 0, 0.11), (0.34, 0.28, 0.08), "trim", SUN, bevel=0.04
        )  # saddle
        tube(
            b,
            [
                (s * 0.62, -0.12, 0.06),
                (s * 0.62, -0.12, 0.34),
                (s * 0.62, 0.12, 0.34),
                (s * 0.62, 0.12, 0.06),
            ],
            0.025,
            "paint",
            CORAL,
        )
        b.cylinder(
            (s * 1.05, 0, -0.03), 0.07, 0.04, "trim", IRON, segments=12
        )  # bumper


def seesaw_base(b: Builder) -> None:
    for y in (-0.15, 0.15):
        b.box((0, y, 0.22), (0.3, 0.06, 0.44), "paint", PLUM, bevel=0.03)
    b.box((0, 0, 0.04), (0.5, 0.5, 0.08), "stone", STONE, bevel=0.03)
    for s in (-1, 1):  # half tyres under the ends
        b.cylinder(
            (s * 1.05, 0, 0.04), 0.17, 0.08, "trim", (0.2, 0.2, 0.22), segments=16
        )


PIECES = {
    "pad": pad,
    "fence": fence,
    "swing": swing,
    "seat_a": lambda b: seat(b, CORAL),
    "seat_b": lambda b: seat(b, SUN),
    "slide": slide,
    "climber": climber,
    "rider": rider,
    "bench": bench,
    "tree": tree,
    "seesaw": seesaw,
    "seesaw_base": seesaw_base,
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
        bmesh.ops.transform(
            piece.bm, matrix=Matrix.Translation(ORIGIN[name]), verts=piece.bm.verts
        )
        _absorb(b, piece)
    return b


def _absorb(b: Builder, piece: Builder) -> None:
    import bpy

    me = bpy.data.meshes.new("_piece")
    piece.bm.to_mesh(me)
    piece.bm.free()
    b.bm.from_mesh(me)
    bpy.data.meshes.remove(me)
