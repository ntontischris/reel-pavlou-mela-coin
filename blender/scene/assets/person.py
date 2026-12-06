"""Stylised cartoon townsfolk (adults and kids): big heads, bean bodies, readable clothes and hair.

Replaces the web's toy person (toys.js person(): cylinders + spheres). The web never animates the parts
separately (the whole group bobs, runs, turns and scales; the wave is a static pose), so one merged mesh
per figure keeps all motion. Prop space: Z-up, feet on z=0, front = -Y. Proportions are in the web's
unscaled units: the web shrinks kids by 0.7 on the parent group, so a kid is built at ~1.15 tall here.
"""

from __future__ import annotations

import math
import random

import bmesh
from mathutils import Matrix, Vector

from parts import Builder

SKINS = [
    (0.98, 0.80, 0.66),
    (0.95, 0.72, 0.56),
    (0.85, 0.60, 0.44),
    (0.66, 0.44, 0.30),
    (0.48, 0.31, 0.22),
    (1.0, 0.85, 0.74),
]
# mostly dark (a Greek town); the one blond is dark-honey so it never reads as bald skin
HAIRS = [
    (0.28, 0.18, 0.13),
    (0.16, 0.12, 0.11),
    (0.12, 0.1, 0.1),
    (0.36, 0.23, 0.15),
    (0.22, 0.15, 0.12),
    (0.5, 0.3, 0.17),
    (0.55, 0.24, 0.13),
    (0.66, 0.46, 0.22),
]
GREYS = [(0.82, 0.8, 0.78), (0.66, 0.64, 0.63)]
PANTS = [
    (0.3, 0.42, 0.62),
    (0.78, 0.68, 0.5),
    (0.3, 0.3, 0.36),
    (0.42, 0.47, 0.32),
    (0.22, 0.28, 0.45),
]
SHOES = [(0.32, 0.22, 0.18), (0.95, 0.95, 0.93), (0.2, 0.2, 0.24), (0.86, 0.34, 0.3)]
ACCENTS = [
    (0.98, 0.96, 0.9),
    (0.97, 0.78, 0.36),
    (0.42, 0.62, 0.86),
    (0.95, 0.52, 0.45),
]
EYE_DARK = (0.12, 0.09, 0.08)
MOUTH = (0.55, 0.2, 0.18)
BLUSH = (0.98, 0.55, 0.52)


def _rgb(v, fallback):
    if v is None:
        return fallback
    if isinstance(v, (int, float)):
        v = int(v)
        return (((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255)
    return tuple(v[:3])


def _shade(c, k):
    return tuple(min(1.0, x * k) for x in c)


class Fig:
    """Primitive helpers that place shapes through a figure matrix (for lineups and kid scale)."""

    def __init__(self, b: Builder, m: Matrix):
        self.b, self.m = b, m

    def ell(self, c, r, slot, col, rot: Matrix | None = None, seg=16):
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(
            tmp, u_segments=seg, v_segments=max(8, seg // 2 + 2), radius=1.0
        )
        local = (
            Matrix.Translation(Vector(c))
            @ (rot or Matrix())
            @ Matrix.Diagonal((*r, 1.0))
        )
        self.b._merge(tmp, self.m @ local, slot, col, smooth=True)

    def limb(self, p0, p1, r0, r1, slot, col, seg=12, caps=True):
        """Tapered capsule from p0 (radius r0) to p1 (radius r1)."""
        a, z = Vector(p0), Vector(p1)
        d = z - a
        tmp = bmesh.new()
        bmesh.ops.create_cone(
            tmp, cap_ends=False, segments=seg, radius1=r0, radius2=r1, depth=d.length
        )
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        self.b._merge(
            tmp, self.m @ Matrix.Translation((a + z) / 2) @ rot, slot, col, smooth=True
        )
        if caps:
            self.ell(a, (r0, r0, r0), slot, col, seg=seg)
            self.ell(z, (r1, r1, r1), slot, col, seg=seg)

    def mesh(self, tmp, local: Matrix, slot, col):
        self.b._merge(tmp, self.m @ local, slot, col, smooth=True)


# ---------------------------------------------------------------- look
def _look(p: dict) -> dict:
    seed = int(p.get("seed", 0))
    rnd = random.Random(seed * 7919 + 13)
    kid = bool(p.get("kid"))
    female = rnd.random() < 0.5
    old = (not kid) and rnd.random() < 0.1
    hair = _rgb(p.get("hair"), rnd.choice(GREYS if old else HAIRS))
    if kid:
        style = rnd.choice(
            ["pigtails", "bob", "ponytail"]
            if female
            else ["short", "cap", "curly", "short"]
        )
        outfit = rnd.choice(
            ["dress", "tee_shorts"]
            if female
            else ["tee_shorts", "tee_shorts", "overalls"]
        )
    elif female:
        style = rnd.choice(
            ["bun", "long", "bob", "ponytail"] if not old else ["bun", "bob"]
        )
        outfit = rnd.choice(["dress", "jacket", "tee"])
    else:
        style = (
            "bald"
            if old and rnd.random() < 0.6
            else rnd.choice(["short", "curly", "cap", "short"])
        )
        outfit = rnd.choice(["jacket", "tee", "sweater"])
    return {
        "kid": kid,
        "female": female,
        "old": old,
        "wave": bool(p.get("wave")),
        "body": _rgb(p.get("col"), (0.36, 0.56, 0.84)),
        "skin": _rgb(p.get("skin"), rnd.choice(SKINS)),
        "hair": hair,
        "pants": rnd.choice(PANTS),
        "shoes": rnd.choice(SHOES),
        "accent": rnd.choice(ACCENTS),
        "style": style,
        "outfit": outfit,
        "glasses": (not kid) and rnd.random() < (0.5 if old else 0.2),
        "beard": (not kid) and (not female) and rnd.random() < 0.3,
        # relaxed pose: arms away from the body and bent, weight on one leg, head tilt
        "arm_out": (rnd.uniform(0.03, 0.09), rnd.uniform(0.03, 0.09)),
        "arm_bend": (rnd.uniform(0.04, 0.12), rnd.uniform(0.04, 0.12)),
        "lean": rnd.choice((-1, 1)) * rnd.uniform(0.03, 0.06),
        "tilt": rnd.uniform(-0.14, 0.14),
        "turn": rnd.uniform(-0.18, 0.18),
        "nod": rnd.uniform(-0.04, 0.1),
    }


def _dims(kid: bool) -> dict:
    if kid:  # chibi: head ~40% of height
        return dict(
            hip=0.3,
            leg=0.072,
            torso_c=0.47,
            torso=(0.17, 0.14, 0.19),
            sh=0.6,
            shx=0.16,
            arm=0.042,
            neck=0.62,
            head_c=0.84,
            head=(0.235, 0.22, 0.235),
            foot=(0.075, 0.1, 0.055),
            fx=0.085,
        )
    return dict(
        hip=0.46,
        leg=0.062,
        torso_c=0.69,
        torso=(0.2, 0.15, 0.26),
        sh=0.87,
        shx=0.19,
        arm=0.048,
        neck=0.93,
        head_c=1.1,
        head=(0.195, 0.185, 0.205),
        foot=(0.065, 0.105, 0.05),
        fx=0.085,
    )


# ---------------------------------------------------------------- body
def _legs(f: Fig, L: dict, D: dict) -> None:
    hip, fx, leg = D["hip"], D["fx"], D["leg"]
    bare = L["outfit"] in ("dress", "tee_shorts")
    for s in (-1, 1):
        free = s * L["lean"] < 0  # contrapposto: the unweighted leg steps out and a bit forward
        x, y = s * (fx + (0.025 if free else 0.0)), -0.035 if free else 0.0
        yaw = Matrix.Rotation(s * (0.22 if free else 0.08), 4, "Z")
        top = (s * fx, 0, hip)
        f.ell((x, y - 0.035, D["foot"][2]), D["foot"], "trim", L["shoes"], rot=yaw)
        f.ell(
            (x, y - 0.075, D["foot"][2] * 0.55),
            (D["foot"][0] * 1.02, D["foot"][1] * 0.55, D["foot"][2] * 0.4),
            "trim",
            (0.95, 0.94, 0.9),
            rot=yaw,
        )  # pale sole/toe cap
        if bare:
            cut = hip * (0.55 if L["outfit"] == "tee_shorts" else 0.45)
            kl = 1.0 if L["kid"] else 0.8  # kids: chubby rounded legs with a knee
            knee = (x * 0.4 + top[0] * 0.6, y * 0.5, cut)
            f.limb((x, y, 0.07), knee, leg * kl * 0.95, leg * kl, "paint", L["skin"])
            if L["kid"]:
                f.ell((knee[0], knee[1] - 0.01, cut * 0.62), (leg * 1.08,) * 3, "paint", L["skin"], seg=12)
            f.ell((x, y, 0.085), (leg * 0.95,) * 3, "paint", (0.97, 0.96, 0.94), seg=12)  # sock
            if L["outfit"] == "tee_shorts":
                f.limb(knee, top, leg * 1.25, leg * 1.3, "paint", L["pants"], caps=False)
        else:
            f.limb((x, y, 0.08), top, leg * 0.95, leg * 1.1, "paint", L["pants"])
            f.limb((x, y, 0.07), (x, y, 0.1), leg * 1.08, leg * 1.08, "paint", _shade(L["pants"], 0.85), seg=12)
    f.ell(
        (0, 0.0, hip + 0.01),
        (D["torso"][0] * 0.9, D["torso"][1] * 0.95, 0.09),
        "paint",
        L["pants"] if L["outfit"] != "dress" else L["body"],
    )


def _torso(f: Fig, L: dict, D: dict) -> None:
    c, (rx, ry, rz) = D["torso_c"], D["torso"]
    body, o = L["body"], L["outfit"]
    f.ell((0, 0, c), (rx, ry, rz), "paint", body)
    if o == "dress":  # flared skirt
        tmp = bmesh.new()
        h = D["hip"] * 0.62
        bmesh.ops.create_cone(
            tmp,
            cap_ends=True,
            segments=24,
            radius1=rx * 1.35,
            radius2=rx * 0.85,
            depth=h,
        )
        f.mesh(
            tmp,
            Matrix.Translation((0, 0, D["hip"] + 0.02 - h / 2 + 0.04))
            @ Matrix.Diagonal((1, 0.85, 1, 1)),
            "paint",
            body,
        )
        f.ell(
            (0, 0, D["hip"] + 0.03 - h + 0.04),
            (rx * 1.35, rx * 1.15, 0.025),
            "paint",
            _shade(body, 0.85),
        )
    if o == "jacket":  # open jacket: shirt V at the neck, wide lapels, two buttons, darker hem
        f.ell((0, -ry * 0.55, c + rz * 0.62), (rx * 0.32, ry * 0.5, rz * 0.3), "paint", L["accent"])
        for s in (-1, 1):
            f.ell(
                (s * rx * 0.3, -ry * 0.8, c + rz * 0.5),
                (0.05, 0.022, 0.1),
                "paint",
                _shade(body, 0.8),
                rot=Matrix.Rotation(s * 0.45, 4, "Y"),
            )
        for z in (0.12, -0.2):
            f.ell((0, -ry * 0.99, c + rz * z), (0.017, 0.01, 0.017), "trim", _shade(body, 0.55), seg=10)
        f.ell((0, 0, c - rz * 0.78), (rx * 0.88, ry * 0.92, 0.045), "paint", _shade(body, 0.82))
    if o == "overalls":  # bib + straps over a pale tee
        f.ell(
            (0, -ry * 0.55, c - rz * 0.1),
            (rx * 0.62, ry * 0.5, rz * 0.6),
            "paint",
            L["pants"],
        )
        for s in (-1, 1):
            f.ell(
                (s * rx * 0.45, -ry * 0.62, c + rz * 0.45),
                (0.028, 0.03, 0.08),
                "paint",
                L["pants"],
            )
            f.ell(
                (s * rx * 0.32, -ry * 0.98, c + rz * 0.22),
                (0.015, 0.01, 0.015),
                "metal",
                (0.9, 0.8, 0.4),
            )
    if o in ("tee", "tee_shorts", "sweater"):  # collar ring
        f.ell(
            (0, 0, c + rz * 0.93),
            (rx * 0.42, ry * 0.5, 0.025),
            "paint",
            _shade(body, 0.82),
        )
    if o == "sweater":  # hem band
        f.ell(
            (0, 0, c - rz * 0.8),
            (rx * 0.85, ry * 0.88, 0.04),
            "paint",
            _shade(body, 0.82),
        )
    if o in ("tee", "sweater", "jacket") and not L["kid"]:  # belt + buckle
        z = D["hip"] + 0.05
        f.ell((0, 0, z), (rx * 0.9, ry * 0.95, 0.026), "trim", (0.3, 0.2, 0.15))
        f.ell((0, -ry * 0.92, z), (0.028, 0.01, 0.02), "metal", (0.92, 0.78, 0.4))
    if o in ("tee", "tee_shorts") and L["kid"]:  # big chest stripe, reads at distance
        f.ell(
            (0, 0, c + rz * 0.05),
            (rx * 1.02, ry * 1.03, rz * 0.16),
            "paint",
            L["accent"],
        )
    f.limb(
        (0, 0, D["neck"] - 0.04),
        (0, 0, D["head_c"] - D["head"][2] * 0.6),
        0.045,
        0.045,
        "paint",
        L["skin"],
    )


def _arm(f: Fig, L: dict, D: dict, s: int, up: bool) -> None:
    sh = Vector((s * D["shx"], 0, D["sh"]))
    a = D["arm"]
    if up:
        el = sh + Vector((s * 0.13, -0.02, 0.12))
        wr = el + Vector((s * 0.03, -0.03, 0.2))
    else:
        i, k = (s + 1) // 2, 0.7 if L["kid"] else 1.0
        out, bend = L["arm_out"][i], L["arm_bend"][i]
        el = sh + Vector((s * (0.035 + out), 0.02, -0.2)) * k
        wr = el + Vector((s * out * 0.5, -0.05 - bend, -0.18 + bend * 0.7)) * k
    short = L["outfit"] in ("tee", "tee_shorts", "dress", "overalls")
    sleeve = L["body"] if L["outfit"] != "overalls" else (0.97, 0.96, 0.92)
    f.ell(sh, (a * (1.35 if short else 1.18),) * 3, "paint", sleeve)  # shoulder
    if short:
        mid = sh + (el - sh) * 0.55
        f.limb(sh, mid, a * 1.3, a * 1.2, "paint", sleeve)
        f.ell(
            mid,
            (a * 1.32, a * 1.32, a * 0.45),
            "paint",
            _shade(sleeve, 0.85),
            rot=(el - sh).to_track_quat("Z", "Y").to_matrix().to_4x4(),
        )  # sleeve hem
        f.limb(mid, el, a * 0.95, a * 0.9, "paint", L["skin"])
        f.limb(el, wr, a * 0.9, a * 0.85, "paint", L["skin"])
    else:
        f.limb(sh, el, a * 1.15, a * 1.05, "paint", sleeve)
        f.limb(el, wr, a * 1.05, a, "paint", sleeve)
        f.ell(wr, (a * 1.05, a * 1.05, a * 0.5), "paint", _shade(sleeve, 0.85))
    d = (wr - el).normalized()
    hand = wr + d * a * 1.1
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    if not up:  # relaxed mitten
        f.ell(hand, (a * 1.1, a * 0.95, a * 1.35), "paint", L["skin"], rot=rot)
        return
    # open waving hand, palm to the front: palm + four spread fingers + thumb
    f.ell(hand, (a * 1.2, a * 0.55, a * 1.1), "paint", L["skin"], rot=rot)
    for i in range(4):
        ang = (i - 1.5) * 0.28
        base = hand + rot @ Vector((math.sin(ang) * a * 0.75, 0, a * 0.8))
        tip = hand + rot @ Vector(
            (math.sin(ang) * a * 1.5, 0, a * (1.85 - abs(i - 1.5) * 0.25))
        )
        f.limb(base, tip, a * 0.3, a * 0.27, "paint", L["skin"], seg=8)
    f.limb(
        hand + rot @ Vector((-s * a * 0.9, -a * 0.1, -a * 0.2)),
        hand + rot @ Vector((-s * a * 1.6, -a * 0.2, a * 0.4)),
        a * 0.33,
        a * 0.28,
        "paint",
        L["skin"],
        seg=8,
    )


# ---------------------------------------------------------------- head
def _hp(D, az, el, out=1.0) -> Vector:
    """Point on the head ellipsoid: az from front (-Y) towards +X, el up."""
    rx, ry, rz = D["head"]
    return (
        Vector((0, 0, D["head_c"]))
        + Vector(
            (
                rx * math.sin(az) * math.cos(el),
                -ry * math.cos(az) * math.cos(el),
                rz * math.sin(el),
            )
        )
        * out
    )


def _face(f: Fig, L: dict, D: dict) -> None:
    hr = D["head"][0]
    k = 1.15 if L["kid"] else 1.0
    yaw = lambda az: Matrix.Rotation(az, 4, "Z")  # noqa: E731
    for s in (-1, 1):
        az = s * 0.36
        c = _hp(D, az, 0.08, 0.93)
        f.ell(
            c,
            (hr * 0.2 * k, hr * 0.12, hr * 0.27 * k),
            "trim",
            (0.99, 0.99, 0.97),
            rot=yaw(az),
        )
        pc = _hp(D, az * 0.92, 0.06, 1.0)
        f.ell(
            pc, (hr * 0.14 * k, hr * 0.09, hr * 0.19 * k), "trim", EYE_DARK, rot=yaw(az)
        )
        f.ell(
            _hp(D, az * 0.8, 0.16, 1.035), (hr * 0.045,) * 3, "trim", (1, 1, 1)
        )  # catch-light
        brow0, brow1 = (
            _hp(D, s * 0.2, 0.42, 1.0),
            _hp(D, s * 0.52, 0.4 if not L["old"] else 0.36, 0.98),
        )
        f.limb(
            brow0, brow1, hr * 0.045, hr * 0.035, "wood", _shade(L["hair"], 0.8), seg=8
        )
        f.ell(
            _hp(D, s * 0.62, -0.2, 0.96),
            (hr * 0.15, hr * 0.06, hr * 0.1),
            "paint",
            BLUSH,
            rot=yaw(s * 0.62),
        )
        f.ell(
            _hp(D, s * 1.5, 0.0, 0.95),
            (hr * 0.12, hr * 0.17, hr * 0.2),
            "paint",
            _shade(L["skin"], 0.95),
            rot=yaw(s * 1.5),
        )  # ear
    f.ell(
        _hp(D, 0, -0.12, 1.0),
        (hr * 0.15, hr * 0.13, hr * 0.13),
        "paint",
        _shade(L["skin"], 0.97),
    )  # nose
    pts = [
        _hp(D, u * 0.3, -0.36 - 0.1 * math.cos(u * math.pi / 2), 0.985)
        for u in (-1, -0.5, 0, 0.5, 1)
    ]
    for a, b in zip(pts, pts[1:]):
        f.limb(a, b, hr * 0.045, hr * 0.045, "trim", MOUTH, seg=8)
    if L["glasses"]:
        for s in (-1, 1):
            c = _hp(D, s * 0.36, 0.08, 1.06)
            tmp = bmesh.new()
            bmesh.ops.create_circle(tmp, cap_ends=False, segments=16, radius=hr * 0.3)
            ring = bmesh.ops.extrude_edge_only(tmp, edges=tmp.edges[:])
            bmesh.ops.scale(
                tmp,
                vec=(0.82, 0.82, 1),
                verts=[v for v in ring["geom"] if isinstance(v, bmesh.types.BMVert)],
            )
            f.mesh(
                tmp,
                Matrix.Translation(c)
                @ yaw(s * 0.36)
                @ Matrix.Rotation(math.pi / 2, 4, "X"),
                "trim",
                (0.2, 0.16, 0.15),
            )
        f.limb(
            _hp(D, -0.12, 0.1, 1.06),
            _hp(D, 0.12, 0.1, 1.06),
            hr * 0.025,
            hr * 0.025,
            "trim",
            (0.2, 0.16, 0.15),
            seg=6,
        )
    if L["beard"]:
        f.ell(
            _hp(D, 0, -0.6, 0.9), (hr * 0.62, hr * 0.42, hr * 0.38), "wood", L["hair"]
        )
        f.ell(
            _hp(D, 0, -0.22, 1.0), (hr * 0.3, hr * 0.12, hr * 0.08), "wood", L["hair"]
        )  # moustache


def _helmet(
    f: Fig, D: dict, col, low: float, fringe: float, back: float = -0.55, grow=1.07
) -> None:
    """Hair shell over the head with an opening for the face. low: lowest z (unit) at the sides,
    fringe: hairline z (unit) at the forehead, back: lowest z at the back."""
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=44, v_segments=26, radius=1.0)
    for v in tmp.verts:
        x, y, z = v.co
        front = max(0.0, -y)  # 0 at the sides, 1 at the face
        line = (
            low + (fringe - low) * min(1.0, front * 1.6)
            if y < 0
            else low + (back - low) * min(1.0, y * 1.4)
        )
        # below the (wavy) hairline the shell tucks smoothly inside the head: a soft rounded edge
        under = line - 0.025 * math.cos(x * 9) - z
        k = min(1.0, max(0.0, under / 0.09))
        v.co *= 1.0 - 0.22 * k * k * (3 - 2 * k)
    rx, ry, rz = D["head"]
    local = Matrix.Translation((0, 0.01, D["head_c"] + 0.01)) @ Matrix.Diagonal(
        (rx * grow, ry * grow, rz * grow, 1)
    )
    f.mesh(tmp, local, "wood", col)


def _fringe(f: Fig, D: dict, col, el: float, n: int = 4) -> None:
    """Soft tufts across the forehead: volume that keeps short hair from reading as a cap."""
    rx, ry, rz = D["head"]
    for i in range(n):
        az = (i - (n - 1) / 2) * (0.95 / max(1, n - 1)) if n > 1 else 0.0
        f.ell(
            _hp(D, az, el - 0.04 * abs(az), 1.04),
            (rx * 0.3, ry * 0.2, rz * 0.26),
            "wood",
            col,
            rot=Matrix.Rotation(-az * 0.8, 4, "Y") @ Matrix.Rotation(0.3, 4, "X"),
            seg=14,
        )


def _hair(f: Fig, L: dict, D: dict) -> None:
    st, col, hc = L["style"], L["hair"], D["head_c"]
    rx, ry, rz = D["head"]
    if st == "bald":
        _helmet(f, D, col, low=-0.25, fringe=0.6, back=-0.45)
        f.ell(
            (0, 0, hc + rz * 0.05),
            (rx * 1.005, ry * 1.005, rz * 1.003),
            "paint",
            L["skin"],
        )  # shiny scalp
        return
    if st == "cap":
        _helmet(f, D, col, low=-0.3, fringe=0.2, back=-0.5)
        f.ell(
            (0, 0.0, hc + rz * 0.35),
            (rx * 1.1, ry * 1.1, rz * 0.75),
            "paint",
            L["accent"],
        )
        f.ell(
            (0, -ry * 1.05, hc + rz * 0.42),
            (rx * 0.75, ry * 0.55, 0.018),
            "paint",
            _shade(L["accent"], 0.85),
            rot=Matrix.Rotation(-0.12, 4, "X"),
        )
        f.ell(
            (0, 0, hc + rz * 1.08),
            (0.025, 0.025, 0.015),
            "paint",
            _shade(L["accent"], 0.85),
        )
        return
    if st in ("long", "bob", "pigtails"):
        _helmet(
            f, D, col, low=-0.7 if st != "pigtails" else -0.3, fringe=0.42, back=-0.75
        )
    else:
        _helmet(f, D, col, low=-0.25, fringe=0.48, back=-0.6)
    rnd = random.Random(len(st))
    if st == "short":  # swept quiff
        for i in range(4):
            a = -0.5 + i * 0.33
            f.ell(
                _hp(D, a * 0.6, 0.72 + rnd.random() * 0.08, 1.05),
                (rx * 0.34, ry * 0.3, rz * 0.2),
                "wood",
                col,
                rot=Matrix.Rotation(0.4, 4, "Y"),
            )
    elif st == "curly":
        for i in range(22):
            az, el = (i * 2.4) % (2 * math.pi) - math.pi, 0.2 + (i % 5) * 0.27
            if abs(az) < 0.7 and el < 0.45:
                continue
            f.ell(_hp(D, az, el, 1.06), (rx * 0.24,) * 3, "wood", col, seg=10)
    elif st == "bun":
        _fringe(f, D, col, 0.55, n=2)
        f.ell(
            (0, ry * 0.45, hc + rz * 1.0),
            (rx * 0.42, rx * 0.42, rx * 0.38),
            "wood",
            col,
        )
        f.ell(
            _hp(D, 0.25, 0.6, 1.05),
            (rx * 0.55, ry * 0.3, rz * 0.2),
            "wood",
            col,
            rot=Matrix.Rotation(-0.3, 4, "Y"),
        )
    elif st == "long":
        f.ell(
            (0, ry * 0.35, hc - rz * 0.65),
            (rx * 0.95, ry * 0.55, rz * 0.8),
            "wood",
            col,
        )
        f.ell(
            _hp(D, -0.3, 0.6, 1.05),
            (rx * 0.55, ry * 0.3, rz * 0.2),
            "wood",
            col,
            rot=Matrix.Rotation(0.3, 4, "Y"),
        )
    elif st == "bob":
        _fringe(f, D, col, 0.5)
        for s in (-1, 1):  # rounded side volume down to the jaw
            f.ell(_hp(D, s * 1.25, -0.25, 1.0), (rx * 0.42, ry * 0.55, rz * 0.6), "wood", col, seg=16)
        f.ell((0, ry * 0.25, hc + rz * 0.35), (rx * 1.12, ry * 1.08, rz * 0.82), "wood", col)  # crown
    elif st == "ponytail":
        f.ell((0, ry * 0.95, hc + rz * 0.35), (rx * 0.28,) * 3, "wood", col)
        f.limb(
            (0, ry * 1.15, hc + rz * 0.25),
            (0, ry * 1.35, hc - rz * 0.6),
            rx * 0.3,
            rx * 0.12,
            "wood",
            col,
        )
        f.ell(
            (0, ry * 0.98, hc + rz * 0.35),
            (rx * 0.16, rx * 0.12, rx * 0.12),
            "paint",
            L["accent"],
        )
    elif st == "pigtails":
        for s in (-1, 1):
            c = (s * rx * 1.15, ry * 0.2, hc + rz * 0.1)
            f.ell(c, (rx * 0.12, rx * 0.12, rx * 0.12), "paint", L["accent"])
            f.limb(
                (s * rx * 1.25, ry * 0.2, hc + rz * 0.05),
                (s * rx * 1.55, ry * 0.25, hc - rz * 0.55),
                rx * 0.24,
                rx * 0.13,
                "wood",
                col,
            )


# ---------------------------------------------------------------- assembly
def figure(b: Builder, p: dict, m: Matrix | None = None) -> None:
    L, D = _look(p), _dims(bool(p.get("kid")))
    m = m or Matrix()
    _legs(Fig(b, m), L, D)
    up = m @ _about((0, 0, D["hip"]), Matrix.Rotation(L["lean"], 4, "Y"))
    f = Fig(b, up)
    _torso(f, L, D)
    _arm(f, L, D, -1, False)
    _arm(f, L, D, 1, L["wave"])
    head = Matrix.Rotation(L["turn"], 4, "Z") @ Matrix.Rotation(L["tilt"] - L["lean"] * 1.5, 4, "Y") @ Matrix.Rotation(-L["nod"], 4, "X")
    h = Fig(b, up @ _about((0, 0, D["neck"]), head))
    h.ell((0, 0, D["head_c"]), D["head"], "paint", L["skin"], seg=24)
    _face(h, L, D)
    _hair(h, L, D)


def _about(pivot, rot: Matrix) -> Matrix:
    return Matrix.Translation(pivot) @ rot @ Matrix.Translation(-Vector(pivot))


def build(p: dict) -> Builder:
    """One figure at the web person's inner-group origin (feet on z=0); kid scale comes from the web group."""
    b = Builder()
    figure(b, p)
    return b


def lineup(p: dict) -> Builder:
    """Preview: a row of varied figures (kids at the web's 0.7 scale)."""
    b = Builder()
    n = int(p.get("n", 8))
    cols = [
        0x5C8FD6,
        0xF2766B,
        0xF7B955,
        0x6E9C78,
        0xE58F6E,
        0x9B7BD4,
        0x4FB3B0,
        0xF0A04B,
    ]
    for i in range(n):
        kid = i % 2 == 1 if "kid" not in p else bool(p["kid"])
        sc = 0.7 if kid else 1.0
        m = Matrix.Translation(((i - (n - 1) / 2) * 0.62, 0, 0)) @ Matrix.Scale(sc, 4)
        figure(
            b,
            {
                "seed": int(p.get("seed", 0)) + i,
                "kid": kid,
                "col": cols[i % len(cols)],
                "wave": i % 3 == 0,
            },
            m,
        )
    return b
