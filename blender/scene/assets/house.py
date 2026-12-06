"""Cartoon house: plastered walls with soft edges, framed windows with shutters and sills, a door with an
awning, balconies with railings and pots, a tiled gable roof with ridge and chimney.

Built Z-up around the footprint centre, ground at z=0, front facing -Y (three's +Z front).
"""

from __future__ import annotations

import colorsys
import math
import random

from parts import Builder

TRIM = (0.96, 0.93, 0.86)
WOOD = (0.45, 0.27, 0.16)
ROOFS = [(0.78, 0.33, 0.24), (0.72, 0.40, 0.25), (0.62, 0.30, 0.26)]
SHUTTERS = [
    (0.30, 0.52, 0.42),
    (0.27, 0.45, 0.62),
    (0.55, 0.36, 0.25),
    (0.85, 0.82, 0.74),
]
FLOWERS = [
    (0.92, 0.30, 0.35),
    (0.98, 0.72, 0.25),
    (0.85, 0.45, 0.75),
    (0.98, 0.95, 0.9),
]
GLASS = (0.16, 0.22, 0.30)


def srgb(h: int) -> tuple[float, float, float]:
    return tuple(((h >> s) & 255) / 255 for s in (16, 8, 0))


def grey_of(c):
    v = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    return (v, v, v * 1.02)


def window(b: Builder, x, y, z, face, rnd, shutter, sill=True, balcony=False, lod=False):
    """face: 'front' (normal -Y) or 'side' (normal +X / -X sign in face)."""
    ww, wh = 0.46, 0.6 if not balcony else 0.86

    def at(dx, dz, dn):
        # dx along the wall, dn outward from the wall
        if face == "front":
            return (x + dx, y - dn, z + dz)
        s = 1 if face == "right" else -1
        return (x + s * dn, y + dx, z + dz)

    def size(sx, sz, sn):
        return (sx, sn, sz) if face == "front" else (sn, sx, sz)

    b.box(at(0, 0, 0.0), size(ww + 0.12, wh + 0.12, 0.08), "trim", TRIM, bevel=0.025)
    b.box(at(0, 0, 0.025), size(ww, wh, 0.06), "glass", GLASS, bevel=0.01)
    b.box(at(0, 0, 0.05), size(0.035, wh, 0.03), "trim", TRIM)  # mullion
    b.box(at(0, wh * 0.1, 0.05), size(ww, 0.03, 0.03), "trim", TRIM)
    for s in (-1, 1):  # open shutters with two planks
        b.box(
            at(s * (ww / 2 + 0.17), 0, 0.05),
            size(0.2, wh + 0.04, 0.035),
            "wood",
            shutter,
            bevel=0.012,
        )
        b.box(at(s * (ww / 2 + 0.17), 0, 0.07), size(0.16, 0.03, 0.02), "wood", shutter)
    if sill and not balcony and not lod:
        b.box(
            at(0, -wh / 2 - 0.08, 0.06),
            size(ww + 0.22, 0.06, 0.16),
            "trim",
            TRIM,
            bevel=0.02,
        )
        if rnd.random() < 0.55:  # flower box
            b.box(
                at(0, -wh / 2 - 0.0, 0.12),
                size(ww, 0.1, 0.12),
                "wood",
                (0.62, 0.32, 0.22),
                bevel=0.02,
            )
            for k in range(4):
                c = FLOWERS[rnd.randrange(len(FLOWERS))]
                b.blob(
                    at(-ww / 2 + 0.07 + k * 0.105, 0.03 - wh / 2 + 0.08, 0.12),
                    0.06,
                    "leaf",
                    c,
                    seed=rnd.random(),
                    subdiv=1,
                )


def balcony(b: Builder, x, y, z, width, rnd, lod=False):
    b.box((x, y - 0.32, z - 0.04), (width, 0.62, 0.08), "stone", TRIM, bevel=0.03)
    rail = (0.22, 0.2, 0.22)
    b.box((x, y - 0.6, z + 0.42), (width, 0.04, 0.04), "metal", rail, bevel=0.012)
    b.box((x, y - 0.6, z + 0.08), (width, 0.03, 0.03), "metal", rail)
    n = int(width / 0.12)
    for i in range(n + 1):
        b.box(
            (x - width / 2 + i * width / n, y - 0.6, z + 0.24),
            (0.022, 0.022, 0.36),
            "metal",
            rail,
        )
    for s in (-1, 1):
        b.box(
            (x + s * width / 2, y - 0.32, z + 0.24), (0.03, 0.56, 0.03), "metal", rail
        )
    for k in range(0 if lod else rnd.randrange(1, 3)):  # potted plants
        px = x + (rnd.random() - 0.5) * (width - 0.3)
        b.cylinder(
            (px, y - 0.42, z + 0.1), 0.07, 0.16, "roof", (0.7, 0.36, 0.24), radius2=0.09
        )
        b.blob(
            (px, y - 0.42, z + 0.27),
            0.12,
            "leaf",
            (0.3, 0.55, 0.3),
            seed=rnd.random(),
            squash=1.1,
        )


def roof(b: Builder, w, d, h, rnd, grey):
    base = ROOFS[rnd.randrange(len(ROOFS))]
    pitch_h = 0.55 + w * 0.12
    over = 0.16
    b.box(
        (0, 0, h + 0.04), (w + 0.2, d + 0.2, 0.1), "trim", TRIM, bevel=0.03
    )  # eave band
    under = tuple(ch * 0.55 for ch in base)  # dark underlay shows between courses
    b.prism(
        (0, 0, h + 0.06),
        w,
        d,
        pitch_h,
        "roof",
        grey_of(under) if grey else under,
    )
    # tile courses: stepped slabs down each slope along the ridge (X)
    rows = 8
    half = d / 2 + over
    ang = math.atan2(pitch_h, half)
    for side in (-1, 1):
        for r in range(rows):
            t = (r + 0.5) / rows
            yy = side * half * (1 - t)
            zz = h + 0.12 + pitch_h * t
            v = 0.8 + 0.35 * rnd.random()
            c = tuple(min(1, ch * v) for ch in base)
            c = grey_of(c) if grey else c
            b.box(
                (0, yy, zz),
                (w + 2 * over, half / rows * 1.15 / math.cos(ang), 0.1),
                "roof",
                c,
                bevel=0.025,
                rot_x=-side * ang,  # lie on the slope
            )
    # ridge cap and chimney
    b.cylinder(
        (0, 0, h + 0.1 + pitch_h),
        0.09,
        w + 2 * over + 0.04,
        "roof",
        grey_of(base) if grey else base,
        axis="X",
    )
    cx = (rnd.random() - 0.5) * w * 0.5
    b.box(
        (cx, d * 0.18, h + pitch_h * 0.75),
        (0.32, 0.32, pitch_h + 0.4),
        "paint",
        (0.92, 0.86, 0.78),
        bevel=0.04,
    )
    b.box(
        (cx, d * 0.18, h + pitch_h * 1.18), (0.42, 0.42, 0.08), "trim", TRIM, bevel=0.02
    )
    return ang


def build(p: dict) -> Builder:
    """p: proto from the export (w, h, d, col | rgb (sRGB 0..1), grey, lit, seed, lod)."""
    rnd = random.Random(int(p.get("seed", 0)) * 7919 + int(p["h"] * 100))
    w, h, d, grey = p["w"], p["h"], p["d"], p.get("grey", False)
    wall = tuple(p["rgb"]) if "rgb" in p else srgb(p["col"])
    lod = p.get("lod", False)
    hh, ss, vv = colorsys.rgb_to_hsv(*wall)
    wall = colorsys.hsv_to_rgb(hh, ss * 0.85, min(1, vv * 1.02))  # soft plaster pastel
    shutter = SHUTTERS[rnd.randrange(len(SHUTTERS))]
    if grey:
        wall, shutter = grey_of(wall), grey_of(shutter)
    b = Builder()
    b.box(
        (0, 0, 0.13),
        (w + 0.12, d + 0.12, 0.26),
        "stone",
        (0.78, 0.74, 0.68),
        bevel=0.05,
    )  # plinth
    b.box((0, 0, h / 2 + 0.1), (w, d, h - 0.2), "paint", wall, bevel=0.1, segments=3)
    floors = max(1, int(h / 1.2))
    fh = (h - 0.3) / floors
    for f in range(floors):
        z = 0.3 + fh * (f + 0.55)
        if f > 0:
            b.box(
                (0, 0, 0.3 + fh * f),
                (w + 0.05, d + 0.05, 0.07),
                "trim",
                TRIM,
                bevel=0.02,
            )  # floor band
        has_balcony = f > 0 and rnd.random() < 0.6
        for i, wx in enumerate((-w * 0.24, w * 0.24)):
            if f == 0 and i == 0:
                continue  # door goes here
            window(
                b, wx, -d / 2, z, "front", rnd, shutter, balcony=has_balcony and i == 1, lod=lod
            )
        if has_balcony:
            balcony(b, w * 0.24, -d / 2, 0.3 + fh * f + 0.02, 0.95, rnd, lod)
        for side, sx in (("right", w / 2), ("left", -w / 2)):
            window(b, sx, 0, z, side, rnd, shutter, lod=lod)
    # door, step, awning, lamp
    dx = -w * 0.24
    b.box((dx, -d / 2 - 0.02, 0.3 + 0.48), (0.62, 0.1, 1.0), "trim", TRIM, bevel=0.03)
    b.box((dx, -d / 2 - 0.05, 0.3 + 0.45), (0.5, 0.08, 0.9), "wood", WOOD, bevel=0.02)
    b.box(
        (dx + 0.16, -d / 2 - 0.1, 0.3 + 0.45),
        (0.05, 0.04, 0.05),
        "metal",
        (0.85, 0.7, 0.3),
    )
    b.box(
        (dx, -d / 2 - 0.2, 0.18),
        (0.8, 0.4, 0.12),
        "stone",
        (0.8, 0.76, 0.7),
        bevel=0.03,
    )
    awn = grey_of(shutter) if grey else shutter
    for k in range(5):  # striped awning
        c = awn if k % 2 == 0 else (0.97, 0.95, 0.9)
        b.box(
            (dx - 0.36 + k * 0.18, -d / 2 - 0.22, 1.42),
            (0.18, 0.42, 0.05),
            "paint",
            c,
            bevel=0.015,
        )
    roof(b, w, d, h, rnd, grey)
    return b
