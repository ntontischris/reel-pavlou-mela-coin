"""Cartoon neoclassical town hall on the web hall's footprint: stepped base, columned portico, entablature,
pediment with a gold emblem, tall windows, a wooden door, lamps, planters and a Greek flag.

Prop space: Z-up, front = -Y, origin at the base centre (web: base 5 × 3.4, columns at z = +1.25).
"""

from __future__ import annotations

import math

from parts import Builder

CREAM = (0.98, 0.93, 0.83)
STONE = (0.9, 0.85, 0.76)
TRIM = (1.0, 0.98, 0.94)
TERRA = (0.8, 0.4, 0.27)
GOLD = (0.95, 0.72, 0.3)
WOOD = (0.45, 0.26, 0.15)
GLASS = (0.16, 0.22, 0.3)
BLUE = (0.05, 0.37, 0.75)
WHITE = (0.98, 0.98, 0.98)


def steps(b: Builder) -> None:
    for k, (w, d) in enumerate(((5.3, 3.7), (5.0, 3.45), (4.7, 3.2))):
        b.box((0, 0.05 * k, 0.05 + 0.1 * k), (w, d, 0.1), "stone", STONE, bevel=0.03)


def body(b: Builder) -> None:
    b.box((0, 0.2, 0.3 + 1.3), (4.4, 2.6, 2.6), "paint", CREAM, bevel=0.06, segments=3)
    for r in range(3):  # rusticated stone courses at the bottom
        z = 0.42 + r * 0.17
        off = 0.18 if r % 2 else 0.0
        for i in range(12):
            x = -2.05 + off + i * 0.36
            if abs(x) < 2.1:
                b.box((x, -1.12, z), (0.33, 0.05, 0.14), "stone", STONE, bevel=0.02)
    for x in (-1.2, 1.2):  # tall windows with pediment caps
        b.box((x, -1.12, 1.75), (0.6, 0.06, 1.15), "trim", TRIM, bevel=0.02)
        b.box((x, -1.14, 1.75), (0.46, 0.05, 1.0), "glass", GLASS, bevel=0.01)
        b.box((x, -1.16, 1.75), (0.03, 0.03, 1.0), "trim", TRIM)
        b.box((x, -1.16, 1.95), (0.46, 0.03, 0.03), "trim", TRIM)
        b.prism((x, -1.14, 2.36), 0.74, 0.12, 0.16, "trim", TRIM)
        b.box((x, -1.18, 1.16), (0.72, 0.14, 0.06), "trim", TRIM, bevel=0.02)
    b.box((0, -1.11, 1.15), (0.9, 0.07, 1.65), "trim", TRIM, bevel=0.03)  # door frame
    b.box((0, -1.14, 1.08), (0.72, 0.06, 1.48), "wood", WOOD, bevel=0.02)
    b.box((0, -1.17, 1.08), (0.02, 0.02, 1.4), "wood", tuple(c * 0.7 for c in WOOD))
    b.cylinder(
        (0, -1.13, 1.82), 0.36, 0.06, "glass", GLASS, axis="Y", segments=20
    )  # fanlight
    for x in (-0.08, 0.08):
        b.box((x, -1.19, 1.05), (0.03, 0.03, 0.12), "metal", GOLD)


def portico(b: Builder) -> None:
    for i in range(5):
        x = -1.6 + i * 0.8
        b.box((x, -1.25, 0.36), (0.42, 0.42, 0.12), "stone", STONE, bevel=0.03)
        b.cylinder(
            (x, -1.25, 0.42 + 1.12), 0.15, 2.2, "trim", TRIM, radius2=0.13, segments=16
        )
        for k in range(8):  # flutes
            a = k / 8 * math.tau
            b.box(
                (x + math.cos(a) * 0.145, -1.25 + math.sin(a) * 0.145, 1.5),
                (0.03, 0.03, 2.0),
                "stone",
                STONE,
            )
        b.cylinder((x, -1.25, 2.6), 0.2, 0.12, "trim", TRIM, radius2=0.15, segments=16)
        b.box((x, -1.25, 2.7), (0.46, 0.46, 0.08), "trim", TRIM, bevel=0.02)
    b.box((0, 0.0, 2.86), (4.9, 2.95, 0.26), "trim", TRIM, bevel=0.04)  # entablature
    b.box((0, -1.49, 2.86), (4.7, 0.04, 0.08), "stone", GOLD)  # gilded frieze line
    for i in range(16):  # dentils
        b.box((-2.25 + i * 0.3, -1.5, 2.74), (0.12, 0.06, 0.08), "trim", TRIM)


def pediment(b: Builder) -> None:
    b.prism(
        (0, 0.0, 2.99), 3.2, 5.0, 0.95, "roof", TERRA, rot_z=math.pi / 2
    )  # roof slab
    b.prism(
        (0, -0.05, 2.99), 2.98, 4.86, 0.86, "trim", TRIM, rot_z=math.pi / 2
    )  # tympanum
    b.cylinder(
        (0, -1.5, 3.33), 0.24, 0.06, "metal", GOLD, axis="Y", segments=24
    )  # emblem
    b.cylinder((0, -1.53, 3.33), 0.15, 0.04, "trim", TRIM, axis="Y", segments=24)
    for k in range(7):  # tile courses on both slopes
        t = (k + 0.5) / 7
        for side in (-1, 1):
            x = side * 2.5 * (1 - t)
            b.box(
                (x, 0.0, 3.0 + 0.95 * t),
                (5.0 / 14 * 1.15, 3.3, 0.08),
                "roof",
                tuple(c * (0.85 + 0.25 * ((k * 7) % 3) / 2) for c in TERRA),
                bevel=0.02,
                rot_z=0,
                rot_y=side * math.atan2(0.95, 2.5),
            )


def flag(b: Builder) -> None:
    b.cylinder((0, 0.6, 4.3), 0.035, 1.9, "metal", (0.3, 0.28, 0.3), segments=10)
    b.cylinder((0, 0.6, 5.27), 0.06, 0.06, "metal", GOLD, segments=10)
    for k in range(9):  # nine stripes, a gentle wave
        z = 5.15 - k * 0.055
        c = BLUE if k % 2 == 0 else WHITE
        for i in range(8):
            x = 0.06 + i * 0.1
            y = 0.6 + 0.04 * math.sin(i * 0.9)
            if k < 5 and i < 3:
                continue
            b.box((x, y, z), (0.1, 0.02, 0.056), "paint", c)
    for i in range(3):  # canton with white cross
        for k in range(5):
            x, z = 0.06 + i * 0.1, 5.15 - k * 0.055
            c = WHITE if (i == 1 or k == 2) else BLUE
            b.box(
                (x, 0.6 + 0.04 * math.sin(i * 0.9), z), (0.1, 0.02, 0.056), "paint", c
            )


def surrounds(b: Builder) -> None:
    for x in (-2.35, 2.35):
        b.box((x, -1.55, 0.35), (0.6, 0.6, 0.4), "stone", STONE, bevel=0.05)  # planters
        for k in range(4):
            b.blob(
                (x + (k % 2 - 0.5) * 0.25, -1.55 + (k // 2 - 0.5) * 0.25, 0.68),
                0.2,
                "leaf",
                (0.32, 0.56, 0.3),
                seed=k + x,
                subdiv=2,
            )
        b.blob((x, -1.55, 0.88), 0.12, "leaf", (0.95, 0.35, 0.4), seed=x, subdiv=1)
        b.cylinder(
            (x * 0.84, -1.75, 0.95), 0.04, 1.3, "metal", (0.2, 0.2, 0.22), segments=8
        )  # lamp
        b.blob(
            (x * 0.84, -1.75, 1.68),
            0.13,
            "glass",
            (1.0, 0.85, 0.55),
            seed=x,
            subdiv=2,
            rough=0.0,
        )


def build(p: dict) -> Builder:
    b = Builder()
    steps(b)
    body(b)
    portico(b)
    pediment(b)
    flag(b)
    surrounds(b)
    return b
