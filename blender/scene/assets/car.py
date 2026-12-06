"""Cartoon parked car (refs/ref-city.jpg): rounded body, cabin with windows, wheels, lights.

Prop space: Z-up, front = +X, centred, ground at z=0. Modelled 1.0 long, scaled to the web car (1.9).
"""

from __future__ import annotations

import random

from parts import Builder

BODIES = [
    (0.85, 0.2, 0.18),
    (0.2, 0.42, 0.75),
    (0.95, 0.95, 0.92),
    (0.98, 0.78, 0.2),
    (0.3, 0.6, 0.4),
    (0.55, 0.58, 0.62),
]
GLASS = (0.2, 0.3, 0.4)
TYRE = (0.12, 0.12, 0.13)
HUB = (0.8, 0.8, 0.82)
S = 1.9  # web car length


def build(p: dict) -> Builder:
    rnd = random.Random(int(p.get("seed", 0)) * 7919 + 3)
    body = BODIES[rnd.randrange(len(BODIES))]
    b = Builder()
    _box, _cyl = b.box, b.cylinder
    b.box = lambda c, sz, *a, **k: _box(tuple(v * S for v in c), tuple(v * S for v in sz), *a, **k)  # noqa: E731
    b.cylinder = lambda c, r, d, *a, **k: _cyl(tuple(v * S for v in c), r * S, d * S, *a, **k)  # noqa: E731
    b.box((0, 0, 0.2), (1.0, 0.46, 0.2), "paint", body, bevel=0.07, segments=3)
    b.box((-0.06, 0, 0.38), (0.56, 0.42, 0.2), "paint", body, bevel=0.08, segments=3)
    b.box(
        (-0.06, 0, 0.38), (0.5, 0.44, 0.14), "glass", GLASS, bevel=0.04
    )  # side windows
    b.box((-0.06, 0, 0.38), (0.58, 0.36, 0.14), "glass", GLASS, bevel=0.04)  # screens
    for x in (-0.32, 0.32):
        for y in (-0.21, 0.21):
            b.cylinder((x, y, 0.11), 0.11, 0.08, "metal", TYRE, axis="Y", segments=16)
            b.cylinder(
                (x, y * 1.05, 0.11), 0.05, 0.08, "metal", HUB, axis="Y", segments=12
            )
    for y in (-0.15, 0.15):
        b.box(
            (0.5, y, 0.22), (0.02, 0.08, 0.05), "glass", (1.0, 0.95, 0.75)
        )  # headlights
        b.box(
            (-0.5, y, 0.22), (0.02, 0.08, 0.05), "glass", (0.9, 0.15, 0.1)
        )  # tail lights
    b.box, b.cylinder = _box, _cyl
    return b
