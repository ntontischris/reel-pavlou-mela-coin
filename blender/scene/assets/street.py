"""Street furniture (refs/ref-street.jpg): classic cast-iron lamp post and a wooden park bench.

Prop space: Z-up, centred, ground at z=0; sizes match the web toys (lamp 2.4 high, arm towards +X).
"""

from __future__ import annotations

from parts import Builder

IRON = (0.2, 0.22, 0.24)
GOLD = (0.85, 0.66, 0.3)
LIGHT = (1.0, 0.9, 0.65)
WOOD = (0.72, 0.48, 0.3)


def lamp(p: dict) -> Builder:
    b = Builder()
    b.cylinder(
        (0, 0, 0.12), 0.14, 0.24, "metal", IRON, segments=12, radius2=0.1
    )  # plinth
    b.cylinder((0, 0, 0.3), 0.09, 0.14, "metal", IRON, segments=12, radius2=0.06)
    b.cylinder((0, 0, 1.3), 0.045, 2.0, "metal", IRON, segments=10, radius2=0.035)
    for z in (0.42, 2.25):
        b.cylinder((0, 0, z), 0.07, 0.05, "metal", GOLD, segments=12)  # gilded rings
    b.box((0.17, 0, 2.38), (0.36, 0.04, 0.04), "metal", IRON, bevel=0.01)  # arm
    b.box((0.12, 0, 2.3), (0.03, 0.03, 0.16), "metal", IRON, rot_y=0.7)  # bracket
    x = 0.36
    b.cylinder((x, 0, 2.36), 0.11, 0.05, "metal", IRON, segments=8, radius2=0.03)  # cap
    b.cylinder(
        (x, 0, 2.24), 0.08, 0.18, "glass", LIGHT, segments=8, radius2=0.1
    )  # lantern
    b.cylinder((x, 0, 2.14), 0.06, 0.03, "metal", IRON, segments=8)
    b.cylinder((x, 0, 2.43), 0.015, 0.06, "metal", GOLD, segments=6)  # finial
    return b


def bench(p: dict) -> Builder:
    b = Builder()
    for k in range(3):  # seat slats
        b.box((0, -0.12 + k * 0.12, 0.42), (1.4, 0.1, 0.04), "wood", WOOD, bevel=0.012)
    for k in range(2):  # back slats
        b.box(
            (0, 0.2, 0.56 + k * 0.13),
            (1.4, 0.03, 0.09),
            "wood",
            WOOD,
            bevel=0.01,
            rot_x=-0.15,
        )
    for x in (-0.6, 0.6):  # cast-iron sides
        b.box((x, -0.12, 0.2), (0.05, 0.05, 0.4), "metal", IRON, bevel=0.01)
        b.box(
            (x, 0.17, 0.35), (0.05, 0.05, 0.7), "metal", IRON, bevel=0.01, rot_x=-0.15
        )
        b.box((x, 0.02, 0.4), (0.05, 0.38, 0.05), "metal", IRON, bevel=0.01)
        b.box((x, -0.05, 0.55), (0.05, 0.3, 0.04), "metal", IRON, bevel=0.01)  # armrest
    return b
