"""Cartoon Greek polykatoikia (refs/ref-city.jpg): pilotis with a shop, full-width balconies with railings,
striped awnings, balcony doors under roller-shutter boxes, AC units, pots, and a flat roof with parapet,
solar water heater, tank and antenna.

Prop space: Z-up, front = -Y, footprint centred, ground at z=0.
"""

from __future__ import annotations

import random

from house import grey_of, window
from parts import Builder

WALLS = [
    (0.93, 0.72, 0.42),
    (0.95, 0.62, 0.48),
    (0.97, 0.9, 0.78),
    (0.62, 0.74, 0.82),
    (0.9, 0.55, 0.42),
    (0.96, 0.82, 0.55),
]
TRIM = (0.98, 0.95, 0.88)
AWNINGS = [(0.3, 0.6, 0.42), (0.27, 0.52, 0.72), (0.85, 0.5, 0.25), (0.75, 0.3, 0.3)]
RAIL = (0.25, 0.24, 0.26)
GLASS = (0.2, 0.28, 0.36)
WHITE = (0.95, 0.95, 0.93)
PILOTI_H = 0.75
FLOOR_H = 0.82
DEPTH = 0.42  # balcony projection


def _awning(b, x0, x1, y, z, colour, rnd):
    """Slanted striped awning hanging out over a balcony."""
    n = max(3, int((x1 - x0) / 0.16))
    ang = 0.55
    for k in range(n):
        c = colour if k % 2 == 0 else WHITE
        x = x0 + (k + 0.5) * (x1 - x0) / n
        b.box(
            (x, y - DEPTH * 0.5, z - 0.12),
            ((x1 - x0) / n, DEPTH * 1.15, 0.03),
            "paint",
            c,
            rot_x=ang,
        )
    b.box(
        ((x0 + x1) / 2, y - DEPTH * 0.98, z - 0.27),
        (x1 - x0, 0.03, 0.08),
        "paint",
        colour,
    )  # valance


def _floor(b, w, d, z, rnd, wall, lod, grey):
    """One residential floor: slab, doors, railing, optional awning, AC, pots."""
    g = (lambda c: grey_of(c)) if grey else (lambda c: c)  # noqa: E731
    b.box(
        (0, -d / 2 - DEPTH / 2, z + 0.035),
        (w + 0.12, DEPTH + 0.04, 0.07),
        "stone",
        g(TRIM),
        bevel=0.02,
    )
    for x in (-w * 0.25, w * 0.25):  # balcony doors + roller box
        b.box(
            (x, -d / 2 - 0.01, z + 0.38), (0.5, 0.05, 0.6), "trim", g(TRIM), bevel=0.015
        )
        b.box(
            (x, -d / 2 - 0.03, z + 0.36), (0.4, 0.04, 0.52), "glass", GLASS, bevel=0.01
        )
        b.box((x, -d / 2 - 0.05, z + 0.36), (0.025, 0.02, 0.52), "trim", g(TRIM))
        b.box(
            (x, -d / 2 - 0.04, z + 0.71),
            (0.52, 0.08, 0.08),
            "trim",
            g(TRIM),
            bevel=0.02,
        )
    yr = -d / 2 - DEPTH + 0.02
    solid = rnd.random() < 0.4 or lod
    if solid:  # low concrete parapet with a thin top rail
        b.box((0, yr, z + 0.17), (w + 0.1, 0.05, 0.2), "paint", g(wall), bevel=0.015)
        b.box((0, yr, z + 0.32), (w + 0.1, 0.03, 0.025), "metal", RAIL)
    else:
        b.box((0, yr, z + 0.32), (w + 0.1, 0.035, 0.035), "metal", RAIL, bevel=0.01)
        n = int(w / 0.1)
        for i in range(n + 1):
            b.box(
                (-w / 2 + i * w / n, yr, z + 0.19), (0.018, 0.018, 0.26), "metal", RAIL
            )
    for s in (-1, 1):
        b.box(
            (s * (w / 2 + 0.03), -d / 2 - DEPTH / 2, z + 0.19),
            (0.03, DEPTH, 0.03),
            "metal",
            RAIL,
        )
    if rnd.random() < 0.6:
        _awning(
            b,
            -w / 2 + 0.05,
            w / 2 - 0.05,
            -d / 2,
            z + FLOOR_H - 0.02,
            g(AWNINGS[rnd.randrange(len(AWNINGS))]),
            rnd,
        )
    if rnd.random() < 0.7:  # AC unit on the balcony
        ax = (rnd.random() - 0.5) * w * 0.7
        b.box(
            (ax, -d / 2 - 0.12, z + 0.16), (0.3, 0.18, 0.2), "trim", WHITE, bevel=0.025
        )
        b.cylinder(
            (ax + 0.04, -d / 2 - 0.215, z + 0.16),
            0.07,
            0.01,
            "metal",
            (0.55, 0.55, 0.57),
            axis="Y",
            segments=14,
        )
    if lod:
        return
    for k in range(rnd.randrange(1, 4)):  # potted plants
        px = -w / 2 + 0.15 + rnd.random() * (w - 0.3)
        b.cylinder(
            (px, yr + 0.1, z + 0.12),
            0.05,
            0.1,
            "roof",
            g((0.72, 0.38, 0.25)),
            radius2=0.065,
            segments=10,
        )
        b.blob(
            (px, yr + 0.1, z + 0.24),
            0.09,
            "leaf",
            g((0.3, 0.55, 0.3)),
            seed=rnd.random(),
            subdiv=2,
        )


def _ground(b, w, d, rnd, grey):
    g = (lambda c: grey_of(c)) if grey else (lambda c: c)  # noqa: E731
    for sx in (-1, 1):  # pilotis columns at the front corners
        b.box(
            (sx * (w / 2 - 0.09), -d / 2 + 0.09, PILOTI_H / 2),
            (0.16, 0.16, PILOTI_H),
            "paint",
            g(TRIM),
            bevel=0.03,
        )
    b.box(
        (0, -d / 2 + 0.35, PILOTI_H / 2),
        (w * 0.9, 0.06, PILOTI_H - 0.05),
        "glass",
        GLASS,
        bevel=0.01,
    )  # shop
    b.box((0, -d / 2 + 0.3, PILOTI_H - 0.12), (w * 0.9, 0.08, 0.12), "trim", g(TRIM))
    shutter_down = rnd.random() * 0.4
    if shutter_down > 0.05:
        b.box(
            (0, -d / 2 + 0.31, PILOTI_H - 0.12 - shutter_down / 2),
            (w * 0.88, 0.03, shutter_down),
            "metal",
            (0.7, 0.7, 0.72),
        )
    awn = g(AWNINGS[rnd.randrange(len(AWNINGS))])
    b.box(
        (0, -d / 2 + 0.05, PILOTI_H - 0.06),
        (w * 0.92, 0.55, 0.04),
        "paint",
        awn,
        bevel=0.015,
        rot_x=0.25,
    )


def _roof(b, w, d, z, rnd, wall, grey):
    g = (lambda c: grey_of(c)) if grey else (lambda c: c)  # noqa: E731
    b.box((0, 0, z + 0.03), (w + 0.06, d + 0.06, 0.06), "stone", g((0.75, 0.72, 0.68)))
    for cx, cy, sx, sy in (
        (0, -d / 2, w + 0.1, 0.08),
        (0, d / 2, w + 0.1, 0.08),
        (-w / 2, 0, 0.08, d),
        (w / 2, 0, 0.08, d),
    ):
        b.box(
            (cx, cy, z + 0.12), (sx, sy, 0.2), "paint", g(wall), bevel=0.02
        )  # parapet
    hx = (rnd.random() - 0.5) * w * 0.4  # solar water heater: tank + tilted collector
    b.cylinder(
        (hx, d * 0.18, z + 0.42), 0.11, 0.62, "trim", WHITE, axis="X", segments=14
    )
    b.box(
        (hx, d * 0.0, z + 0.25),
        (0.6, 0.5, 0.03),
        "glass",
        (0.15, 0.25, 0.45),
        rot_x=0.6,
    )
    for s in (-1, 1):
        b.box(
            (hx + s * 0.28, d * 0.12, z + 0.25),
            (0.03, 0.03, 0.36),
            "metal",
            (0.6, 0.6, 0.62),
        )
    if rnd.random() < 0.6:
        tx = -hx * 0.8
        b.cylinder(
            (tx, -d * 0.2, z + 0.2), 0.12, 0.26, "trim", (0.88, 0.85, 0.8), segments=14
        )  # water tank
    ax = (rnd.random() - 0.5) * w * 0.6  # TV antenna
    b.cylinder((ax, -d * 0.25, z + 0.55), 0.012, 0.9, "metal", RAIL, segments=6)
    for k in range(3):
        b.box(
            (ax, -d * 0.25, z + 0.75 + k * 0.1),
            (0.3 - k * 0.06, 0.012, 0.012),
            "metal",
            RAIL,
        )


def build(p: dict) -> Builder:
    """p: proto (w, h, d, col | rgb, grey, seed, lod). Floors follow the web height."""
    rnd = random.Random(int(p.get("seed", 0)) * 4099 + int(p["h"] * 100) + 7)
    w, d, grey, lod = p["w"], p["d"], p.get("grey", False), p.get("lod", False)
    floors = max(2, round((p["h"] - PILOTI_H) / FLOOR_H) + 1)
    key = int(sum(p["rgb"]) * 97) if "rgb" in p else int(p.get("seed", 0))
    wall = WALLS[key % len(WALLS)]
    wall = grey_of(wall) if grey else wall
    top = PILOTI_H + floors * FLOOR_H
    b = Builder()
    b.box(
        (0, 0.05, PILOTI_H + floors * FLOOR_H / 2),
        (w, d - 0.1, floors * FLOOR_H),
        "paint",
        wall,
        bevel=0.06,
        segments=2,
    )
    b.box(
        (0, 0.2, PILOTI_H / 2),
        (w - 0.1, d - 0.5, PILOTI_H),
        "paint",
        tuple(c * 0.92 for c in wall),
    )  # recessed ground
    _ground(b, w, d, rnd, grey)
    for f in range(floors):
        z = PILOTI_H + f * FLOOR_H
        _floor(b, w, d, z, rnd, wall, lod, grey)
        for side, sx in (("right", w / 2), ("left", -w / 2)):
            window(
                b,
                sx,
                0.15,
                z + 0.42,
                side,
                rnd,
                (0.85, 0.82, 0.74),
                sill=not lod,
                lod=lod,
            )
    _roof(b, w, d, top, rnd, wall, grey)
    return b
