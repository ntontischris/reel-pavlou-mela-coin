"""Cartoon trees: a round broadleaf (tapered trunk, clustered lumpy foliage) or a cypress.
Built Z-up, base at z=0, ~1.8 units tall like the web tree."""

from __future__ import annotations

import math
import random

from parts import Builder

LEAVES = [
    (0.33, 0.56, 0.30),
    (0.40, 0.62, 0.32),
    (0.28, 0.50, 0.30),
    (0.47, 0.64, 0.28),
]
BARK = (0.42, 0.28, 0.2)


def grey_of(c):
    v = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    return (v, v, v * 1.02)


def broadleaf(b: Builder, rnd, grey):
    col = lambda c: grey_of(c) if grey else c  # noqa: E731
    b.cylinder((0, 0, 0.5), 0.07, 1.0, "bark", col(BARK), radius2=0.045, segments=9)
    base = LEAVES[rnd.randrange(len(LEAVES))]
    for k in range(7):
        ang = k / 7 * math.tau + rnd.random() * 0.5
        r = 0.0 if k == 0 else 0.32 + rnd.random() * 0.12
        z = 1.35 + (0.25 if k == 0 else (rnd.random() - 0.3) * 0.35)
        v = 0.85 + rnd.random() * 0.3
        c = col(tuple(min(1, ch * v) for ch in base))
        size = 0.5 if k == 0 else 0.34 + rnd.random() * 0.12
        b.blob(
            (math.cos(ang) * r, math.sin(ang) * r, z),
            size,
            "leaf",
            c,
            seed=rnd.random(),
            squash=0.85, rough=0.12, subdiv=3,
        )


def cypress(b: Builder, rnd, grey):
    col = lambda c: grey_of(c) if grey else c  # noqa: E731
    b.cylinder((0, 0, 0.2), 0.05, 0.4, "bark", col(BARK), segments=8)
    base = (0.22, 0.40, 0.26)
    for k in range(5):
        z = 0.45 + k * 0.33
        rad = 0.3 * (1 - k / 6)
        v = 0.85 + rnd.random() * 0.25
        b.blob(
            (0, 0, z),
            rad,
            "leaf",
            col(tuple(ch * v for ch in base)),
            seed=rnd.random(),
            squash=1.8,
            rough=0.15,
        )


def build(p: dict) -> Builder:
    rnd = random.Random(int(p.get("seed", 0)))
    b = Builder()
    (cypress if rnd.random() < 0.3 else broadleaf)(b, rnd, p.get("grey", False))
    return b
