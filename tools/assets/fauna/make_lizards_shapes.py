"""Rigs of the desert iguana, southern alligator lizard and common chuckwalla (make_lizards.py; docs/reviews/graphics/lizards-f2.md).

Head toward -x, left side +z, ground y 0, 2 PNG pixels a unit. The trunk is a chain of three boxes (chest, body, rump) turned at
their joints; over each lie two back slabs, one a side, meeting at the spine and rolled down outward, so the back is a low roof
and not a lid: it takes the light like a round back does and has no ledge. The belly shows below as a narrower box.
"""
import math

import numpy as np

from make_lizards_lib import Anim, Rig, euler, rx, ry, rz


# toes, inner to outer: (length, degrees outward); the fourth hind toe is the longest, the fifth stands off to the side
FORE = ((1.0, -42), (1.5, -14), (1.5, 14), (1.0, 42))
HIND = ((1.0, -38), (1.5, -16), (2.0, 4), (2.5, 24), (1.5, 58))
HIND_SHORT = ((0.5, -40), (1.0, -18), (1.5, 4), (1.5, 26), (1.0, 58))
SMALL_FORE = ((0.5, -48), (1.0, -16), (1.0, 16), (0.5, 48))
SMALL_HIND = ((0.5, -46), (1.0, -18), (1.5, 10), (1.0, 46))


def trunk(m, name, parent, joint, size, at, rot, w, h, roll, s0=0, part="back", **kw):
    """One trunk segment: the belly box `size`, and the pair of back slabs (each w wide, h deep, rolled `roll` degrees) lying over
    it, their spine line high enough that the belly box never shows through. s0: the texel along the animal where its skin starts."""
    L, H, W = size
    over = W / 2 * math.tan(math.radians(roll)) + 0.12
    m.box(name, parent, joint, size, at, rot, "belly", s0=s0, **kw)
    for sd, s in (("L", 1), ("R", -1)):
        e = 0.05 if s > 0 else 0.1                         # no two end faces in one plane
        m.box(name + sd, name, (0, H + over, W / 2), (L, h, w), (-e, h, 0 if s > 0 else w), (roll * s, 0, 0), part, s0=s0, side=s, **kw)


def tail(m, parent, joint, segs, s0=0, roof=0):
    """segs: (length, height, width, yaw, end): each box hangs on the one before and is pitched until the underside of its rear
    end stands `end` units over the ground, so the tail comes down off the hips and then lies along the ground. The first `roof`
    segments have back slabs like the trunk's (their width and height are the whole segment's)."""
    p, j, s = parent, joint, s0
    for i, (L, h, w, yaw, end) in enumerate(segs):
        n = f"tail{i + 1}"
        if i < roof:
            size, at = (L, h - 0.5, w - 0.5), (0.5, h / 2 - 0.35, w / 2 - 0.25)
            trunk(m, n, p, j, size, at, (0, yaw, 0), w / 2, h - 0.5, 18, s0=s, part="tailback", seg=i)
        else:
            size, at = (L, h, w), (0.5, h / 2, w / 2)
            m.box(n, p, j, size, at, (0, yaw, 0), "tail", s0=s, seg=i)
        b = m.by[n]
        best = None
        for k in range(-900, 901):
            b.rot[2] = k / 20
            y = min(m.point(n, (L, 0, 0))[1], m.point(n, (L, 0, size[2]))[1])
            if best is None or abs(y - end) < best[0]:
                best = (abs(y - end), k / 20)
        b.rot[2] = best[1]
        p, j, s = n, (L - 0.25, size[1] / 2, size[2] / 2), s + int(round(2 * (L - 0.75)))
    return [f"tail{i + 1}" for i in range(len(segs))]


def pair(m, tag, parent, hip, foot, L1, L2, t1, t2, pole, yaw, fsize, w, skew=0.0, **kw):
    """A left and a right leg. hip: in the parent's coordinates, z out from its middle; foot: the ankle's place from the hip, (back,
    out), along the way the parent points, so a bent spine carries its legs with it; skew: one foot ahead of the other."""
    for sd, s in (("L", 1), ("R", -1)):
        h = (hip[0], hip[1], w / 2 + s * hip[2])
        H = m.point(parent, h)
        d = m.point(parent, (hip[0] + 1, hip[1], h[2])) - H
        a = math.atan2(-d[2], d[0])                      # the parent's heading (its yaw)
        dx, dz = foot[0] + skew * s, foot[1] * s
        c, q = math.cos(a), math.sin(a)
        ln = math.hypot(pole[0], pole[2])
        m.leg(tag + sd, parent, h, (H[0] + dx * c + dz * q, H[2] - dx * q + dz * c), L1, L2, t1, t2,
              (pole[0] * c + pole[2] * s * q, pole[1], -pole[0] * q + pole[2] * s * c), yaw + math.degrees(a) * s, fsize, side=s, **kw)


def desertiguana(baby=False):
    """Dipsosaurus dorsalis: a barrel body propped on its forelegs, a small blunt head held up, a long tapering tail."""
    m = Rig()
    if not baby:
        trunk(m, "body", None, (8.0, 2.3, 8), (5.0, 2.5, 3.0), (2.5, 1.25, 1.5), (0, 3, -7), 2.0, 2.5, 18, s0=6)
        trunk(m, "chest", "body", (0.4, 1.3, 1.5), (3.0, 2.0, 2.5), (2.6, 0.74, 1.25), (0, 7, -10), 1.5, 2.0, 18, s0=1)
        trunk(m, "rump", "body", (4.7, 1.25, 1.5), (3.0, 2.0, 2.5), (0.35, 0.72, 1.25), (0, -8, 6), 1.5, 2.0, 18, s0=15)
        m.box("neck", "chest", (0.5, 1.4, 1.25), (2.5, 1.5, 1.5), (2.1, 0.7, 0.75), (0, 8, -18), "neck")
        m.box("head", "neck", (0.5, 0.95, 0.75), (2.0, 1.5, 2.0), (1.65, 0.75, 1.0), (0, 8, 38), "head")
        m.box("snout", "head", (0.35, 1.45, 1.0), (1.5, 1.0, 1.5), (1.0, 1.0, 0.75), (0, 0, 14), "snout")
        m.box("nose", "snout", (0.0, 0.5, 0.75), (0.5, 0.5, 1.0), (0.25, 0.25, 0.5), (0, 0, 0), "nose")      # and of the muzzle's front
        m.box("crown", "head", (1.1, 0.12, 1.0), (1.5, 0.5, 1.5), (0.75, 0.25, 0.75), (0, 0, 12), "crown")      # the round of the skull
        t = tail(m, "rump", (2.75, 1.4, 1.25), [(4.5, 2.0, 2.0, 6, 1.1), (5.0, 1.5, 2.0, 15, 0.35), (5.0, 1.0, 1.5, 12, 0.1),
                                                (5.0, 1.0, 1.0, -18, 0.05), (4.5, 0.5, 0.5, -26, 0.1)], roof=1)
        pair(m, "Front", "chest", (1.0, 0.8, 0.9), (-0.2, 2.5), 2.75, 2.5, (1.5, 1.5), (1.0, 1.0), (0.9, 0.45, 0.8), 25, (1.5, 2.0), 2.5, toes=FORE)
        pair(m, "Hind", "rump", (1.5, 0.8, 0.9), (1.1, 3.1), 3.5, 3.5, (1.5, 2.0), (1.0, 1.0), (-1.0, 0.45, 0.6), 35, (1.5, 2.0), 2.5, toes=HIND)
    else:                                                 # the hatchling: a big head on a short slim body
        trunk(m, "body", None, (8.0, 1.7, 8), (3.0, 1.5, 1.5), (1.5, 0.75, 0.75), (0, 3, -8), 1.0, 1.5, 18, s0=4)
        trunk(m, "chest", "body", (0.4, 0.75, 0.75), (2.0, 1.5, 1.5), (1.65, 0.72, 0.75), (0, 7, -9), 1.0, 1.0, 18, s0=1)
        trunk(m, "rump", "body", (2.7, 0.75, 0.75), (2.0, 1.5, 1.5), (0.35, 0.72, 0.75), (0, -8, 7), 1.0, 1.0, 18, s0=10)
        m.box("neck", "chest", (0.4, 0.9, 0.75), (1.5, 1.5, 1.0), (1.2, 0.8, 0.5), (0, 8, -14), "neck")
        m.box("head", "neck", (0.4, 0.9, 0.5), (2.0, 1.5, 1.5), (1.65, 0.75, 0.75), (0, 8, 30), "head")
        m.box("snout", "head", (0.35, 1.45, 0.75), (1.0, 1.0, 1.0), (0.75, 1.0, 0.5), (0, 0, 14), "snout")
        t = tail(m, "rump", (1.8, 0.85, 0.75), [(3.0, 1.5, 1.5, 6, 0.6), (3.5, 1.0, 1.0, 15, 0.1), (3.5, 0.5, 0.5, -16, 0.1), (3.0, 0.5, 0.5, -26, 0.1)])
        pair(m, "Front", "chest", (0.8, 0.6, 0.6), (-0.2, 1.7), 2.0, 1.75, (1.0, 1.0), (0.5, 0.5), (0.9, 0.45, 0.8), 25, (1.0, 1.5), 1.5, ankle=0.35, toes=SMALL_FORE)
        pair(m, "Hind", "rump", (1.0, 0.6, 0.6), (0.8, 2.1), 2.5, 2.25, (1.0, 1.0), (0.5, 0.5), (-1.0, 0.45, 0.6), 35, (1.0, 1.5), 1.5, ankle=0.35, toes=SMALL_HIND)
        m.meta = dict(k=0.62)
    m.meta.update(tails=t, spine=["body", "chest", "rump"])
    return m


def alligatorlizard(baby=False):
    """Elgaria multicarinata: a long low body on legs far too short for it, a big wedge of a head, a tail like a second body."""
    m = Rig()
    if not baby:
        trunk(m, "body", None, (8.0, 1.45, 8), (6.0, 1.5, 2.0), (3.0, 0.75, 1.0), (0, -4, 0), 1.5, 1.5, 13, s0=7)
        trunk(m, "chest", "body", (0.4, 0.8, 1.0), (4.0, 1.5, 2.0), (3.6, 0.62, 1.0), (0, 14, -5), 1.5, 1.5, 13, s0=0)
        trunk(m, "rump", "body", (5.6, 0.8, 1.0), (4.0, 1.5, 2.0), (0.4, 0.64, 1.0), (0, 16, 0), 1.5, 1.5, 13, s0=18)
        m.box("neck", "chest", (0.4, 0.8, 1.0), (2.0, 1.5, 2.0), (1.6, 0.6, 1.0), (0, -8, -6), "neck")
        m.box("head", "neck", (0.4, 0.75, 1.0), (2.5, 2.0, 3.0), (2.2, 0.85, 1.5), (0, -10, 10), "head")
        m.box("snout", "head", (0.4, 1.9, 1.5), (2.0, 1.5, 2.0), (1.75, 1.5, 1.0), (0, 0, 9), "snout")
        t = tail(m, "rump", (3.7, 0.8, 1.0), [(4.5, 2.0, 2.0, 14, 0.25), (4.5, 1.5, 2.0, 4, 0.15), (4.5, 1.5, 1.5, -18, 0.1), (4.5, 1.0, 1.5, -26, 0.05),
                                              (4.0, 1.0, 1.0, -24, 0.05), (3.5, 0.5, 0.5, -14, 0.1)], roof=1, s0=0)
        pair(m, "Front", "chest", (1.3, 0.75, 0.7), (-0.6, 2.4), 2.25, 2.0, (1.0, 1.0), (1.0, 1.0), (0.8, 0.5, 0.8), 25, (1.5, 2.0), 2.0, toes=FORE)
        pair(m, "Hind", "rump", (2.7, 0.75, 0.7), (0.9, 2.7), 2.5, 2.25, (1.0, 1.5), (1.0, 1.0), (-1.0, 0.5, 0.6), 40, (1.5, 2.0), 2.0, toes=HIND)
    else:
        trunk(m, "body", None, (8.0, 1.1, 8), (3.5, 1.0, 1.5), (1.75, 0.5, 0.75), (0, -4, 0), 1.0, 1.0, 13, s0=4)
        trunk(m, "chest", "body", (0.4, 0.55, 0.75), (2.5, 1.0, 1.0), (2.2, 0.5, 0.5), (0, 13, -5), 1.0, 1.0, 13, s0=0)
        trunk(m, "rump", "body", (3.2, 0.55, 0.75), (2.5, 1.0, 1.0), (0.4, 0.52, 0.5), (0, 16, 0), 1.0, 1.0, 13, s0=10)
        m.box("neck", "chest", (0.4, 0.6, 0.5), (1.5, 1.0, 1.5), (1.2, 0.45, 0.75), (0, -8, -6), "neck")
        m.box("head", "neck", (0.4, 0.55, 0.75), (2.0, 1.5, 2.0), (1.7, 0.7, 1.0), (0, -10, 10), "head")
        m.box("snout", "head", (0.4, 1.4, 1.0), (1.5, 1.0, 1.5), (1.25, 1.0, 0.75), (0, 0, 9), "snout")
        t = tail(m, "rump", (2.3, 0.55, 0.5), [(3.0, 1.0, 1.0, 14, 0.1), (3.0, 1.0, 1.0, -8, 0.05), (3.0, 0.5, 0.5, -26, 0.05), (2.5, 0.5, 0.5, -24, 0.05)])
        pair(m, "Front", "chest", (0.9, 0.5, 0.4), (-0.4, 1.7), 1.5, 1.5, (1.0, 1.0), (0.5, 0.5), (0.8, 0.5, 0.8), 25, (1.0, 1.5), 1.0, ankle=0.35, toes=SMALL_FORE)
        pair(m, "Hind", "rump", (1.6, 0.5, 0.4), (0.6, 1.9), 1.75, 1.5, (1.0, 1.0), (0.5, 0.5), (-1.0, 0.5, 0.6), 40, (1.0, 1.5), 1.0, ankle=0.35, toes=SMALL_HIND)
        m.meta = dict(k=0.62)
    m.meta.update(tails=t, spine=["body", "chest", "rump"])
    return m


def chuckwalla(baby=False):
    """Sauromalus ater: wide and flat, its loose skin hanging in folds along the flanks and neck, a thick blunt tail."""
    m = Rig()

    def seg(name, parent, joint, size, at, rot, w, sk, s0, cut=0.0):    # cut: the fold shorter than the back, for the oval outline
        trunk(m, name, parent, joint, size, at, rot, w, 1.5, 9, s0=s0)
        for sd, s in (("L", 1), ("R", -1)):          # the loose flank: a third facet a side, hanging from the back slab's edge
            e = 0.12 if s > 0 else 0.16
            m.box(name + sd + "Fold", name + sd, (0, 1.4, w - 0.15 if s > 0 else 0.15), (size[0] - cut, sk[1], sk[0]), (-e - cut / 2, sk[1], 0 if s > 0 else sk[0]),
                  (32 * s, 0, 0), "fold", s0=s0, side=s, t0=int(2 * w))

    if not baby:
        seg("body", None, (8.0, 1.75, 8), (6.0, 2.0, 4.0), (3.0, 1.0, 2.0), (0, 0, -3), 2.5, (1.5, 1.5), 6, cut=1.0)
        seg("chest", "body", (0.5, 1.15, 2.0), (3.5, 1.5, 3.0), (3.2, 0.85, 1.5), (0, 8, -7), 2.0, (1.0, 1.0), 0)
        seg("rump", "body", (5.6, 1.15, 2.0), (3.5, 1.5, 3.0), (0.4, 0.85, 1.5), (0, -9, 6), 2.0, (1.0, 1.0), 17)
        m.box("neck", "chest", (0.5, 0.95, 1.5), (2.5, 2.0, 3.0), (2.0, 1.0, 1.5), (0, 8, -8), "neck")
        for sd, s in (("L", 1), ("R", -1)):              # the neck's loose fold, a pleat standing off its side
            m.box("neckFold" + sd, "neck", (2.0, 1.2, 1.5 + 1.4 * s), (2.0, 1.5, 0.5), (1.8, 1.1, 0.25), (22 * s, -14 * s, 0), "neckfold", side=s)
        m.box("head", "neck", (0.5, 1.05, 1.5), (3.0, 2.5, 3.0), (2.6, 1.25, 1.5), (0, 8, 14), "head")
        m.box("snout", "head", (0.4, 2.4, 1.5), (1.5, 2.0, 2.5), (1.25, 2.0, 1.25), (0, 0, 18), "snout")
        t = tail(m, "rump", (3.2, 0.95, 1.5), [(4.0, 2.0, 3.0, -4, 0.5), (4.0, 2.0, 2.5, -12, 0.15), (3.5, 1.5, 2.0, -14, 0.1), (3.5, 1.0, 1.0, 14, 0.05),
                                               (3.0, 0.5, 0.5, 18, 0.1)], roof=1)
        pair(m, "Front", "chest", (1.2, 0.85, 1.2), (-0.5, 3.0), 3.0, 2.5, (1.5, 1.5), (1.5, 1.0), (0.9, 0.45, 0.8), 25, (1.5, 2.0), 3.0, ankle=0.65, toes=FORE)
        pair(m, "Hind", "rump", (2.2, 0.85, 1.2), (1.0, 3.3), 3.5, 3.0, (1.5, 2.0), (1.5, 1.0), (-1.0, 0.4, 0.6), 38, (1.5, 2.0), 3.0, ankle=0.65, toes=HIND)
    else:
        seg("body", None, (8.0, 1.2, 8), (3.5, 1.0, 2.5), (1.75, 0.5, 1.25), (0, 0, -3), 1.5, (1.0, 0.5), 4, cut=0.5)
        seg("chest", "body", (0.4, 0.55, 1.25), (2.0, 1.0, 2.0), (1.7, 0.55, 1.0), (0, 8, -7), 1.5, (0.5, 0.5), 0)
        seg("rump", "body", (3.2, 0.55, 1.25), (2.0, 1.0, 2.0), (0.4, 0.55, 1.0), (0, -9, 6), 1.5, (0.5, 0.5), 10)
        m.box("neck", "chest", (0.4, 0.65, 1.0), (1.5, 1.5, 2.0), (1.2, 0.75, 1.0), (0, 8, -8), "neck")
        m.box("head", "neck", (0.4, 0.8, 1.0), (2.5, 2.0, 2.5), (2.1, 1.0, 1.25), (0, 8, 14), "head")
        m.box("snout", "head", (0.4, 1.95, 1.25), (1.0, 1.5, 2.0), (0.75, 1.5, 1.0), (0, 0, 16), "snout")
        t = tail(m, "rump", (1.8, 0.65, 1.0), [(2.5, 1.5, 2.0, -4, 0.3), (2.5, 1.0, 1.5, -12, 0.1), (2.5, 1.0, 1.0, -12, 0.05), (2.0, 0.5, 0.5, 18, 0.1)])
        pair(m, "Front", "chest", (0.8, 0.55, 0.9), (-0.3, 1.8), 2.0, 1.75, (1.0, 1.0), (1.0, 0.5), (0.9, 0.45, 0.8), 25, (1.0, 1.5), 2.0, ankle=0.35, toes=SMALL_FORE)
        pair(m, "Hind", "rump", (1.3, 0.55, 0.9), (0.6, 2.0), 2.25, 2.0, (1.0, 1.0), (1.0, 0.5), (-1.0, 0.4, 0.6), 38, (1.0, 1.5), 2.0, ankle=0.35, toes=SMALL_HIND)
        m.meta = dict(k=0.62)
    m.meta.update(tails=t, spine=["body", "chest", "rump"])
    return m


# ------------------------------------------------------------------------------------------------ animations

def add(*poses):
    """The sum of poses, axis by axis."""
    out = {}
    for p in poses:
        for n, d in p.items():
            e = out.setdefault(n, {})
            for k, v in d.items():
                e[k] = e.get(k, 0) + v
    return out


def lay_tail(m, pose):
    """The pose with every tail segment pitched so its rear end stands as high over the ground as in the rest shape."""
    out = add(pose)
    for n in m.meta["tails"]:
        b = m.by[n]
        ends = [(b.size[0], y, z) for y in (0, b.size[1]) for z in (0, b.size[2])]
        want = min(m.point(n, e)[1] for e in ends)
        best = None
        base = dict(out.get(n, {}))
        for k in range(-240, 241):
            out[n] = dict(base, rz=k / 4)
            y = min(m.point(n, e, out)[1] for e in ends)
            c = abs(y - want) + 0.002 * abs(k / 4)
            if best is None or c < best[0]:
                best = (c, k / 4)
        out[n] = dict(base, rz=best[1])
    return out


def gait(p, reach, lift, duty=0.6):
    """(back, up) of a foot at phase p of its step: planted and drawn back, then lifted and swung forward."""
    if p < duty:
        return -reach + 2 * reach * p / duty, 0.0
    u = (p - duty) / (1 - duty)
    return reach - 2 * reach * (u * u * (3 - 2 * u)), lift * math.sin(math.pi * u)


def stride(m, code, frames, reach, lift, bend, swing=1.0, upright=False):
    """Walk or run: diagonal feet together, the trunk bending toward the stepping forefoot, the bend running on down the tail."""
    a = Anim(code, frames)
    step = 2
    prev = None
    for f in range(0, frames, step):
        ph = f / frames
        c = math.cos(2 * math.pi * ph)
        pose = {"body": {"ry": 0.25 * bend * c}, "chest": {"ry": -bend * c}, "rump": {"ry": -bend * c}, "neck": {"ry": 0.4 * bend * c},
                "head": {"ry": 0.35 * bend * c}}
        for i, n in enumerate(m.meta["tails"]):
            pose[n] = {"ry": swing * bend * (0.9 + 0.1 * i) * math.cos(2 * math.pi * ph - 0.9 * (i + 1))}
        feet = {}
        for leg in m.legs:
            t = leg["tag"]
            lp = (ph + (0.0 if (t[0] == "F") == (t[-1] == "L") else 0.5)) % 1
            dx, dy = gait(lp, reach, lift)
            feet[t] = (dx, dy, 0, -8 * dx / reach)
        if upright:                                       # a desert iguana at speed runs on its hind legs, the front ones held off
            pose = add(pose, {"body": {"rz": -20, "oy": 0.9}, "neck": {"rz": 6}, "head": {"rz": 12}, "tail1": {"rz": 26}, "tail2": {"rz": 6},
                              "tail3": {"rz": 0}})
            for t in ("FrontL", "FrontR"):
                feet[t] = (1.2 + 0.3 * c, 2.6, 0, 20)
        pose = m.plant(pose, feet, prev)
        prev = pose
        a.key(f, pose)
    return a


def anims(m, sp):
    tails = m.meta["tails"]
    out = []
    # idle: breathing, the head turned to look, the tail's end moving; the feet stand
    a = Anim("idle", 90, stopped="PlayTillEnd")
    prev = None
    for f, hy, hz, br, tl in ((0, 0, 0, 0, 0), (15, 9, -5, 0.05, 2), (30, 9, -5, 0, 4), (45, 0, 0, 0.05, 1), (60, -9, 3, 0, -3), (75, -9, 3, 0.05, -4)):
        pose = {"body": {"oy": br}, "head": {"ry": hy, "rz": hz}, "neck": {"ry": hy * 0.5}}
        for i, n in enumerate(tails[-3:]):
            pose[n] = {"ry": tl * (i + 1)}
        prev = m.plant(pose, prev=prev)
        a.key(f, prev)
    out.append(a)
    k = {"desertiguana": (1.5, 0.9, 9, 0.9), "alligatorlizard": (1.0, 0.5, 14, 0.55), "chuckwalla": (1.3, 0.8, 7, 0.9)}[sp]
    s = m.meta.get("k", 1.0)
    out.append(stride(m, "walk", 20, k[0] * s, k[1] * s, k[2], k[3]))
    out.append(stride(m, "run", 12, k[0] * s * 1.35, k[1] * s * 1.6, k[2] * 1.25, k[3], upright=sp == "desertiguana"))
    if sp != "alligatorlizard":                           # the iguana's and chuckwalla's display: the front bobbed up on straight arms
        a = Anim("pushup", 36, end="Stop")
        up = {"body": {"rz": -9, "oy": 0.55 * s}, "neck": {"rz": -4}, "head": {"rz": 8}, "tail1": {"rz": 9}}
        prev = m.plant({n: {} for n in up})
        a.key(0, prev)
        for f, p in ((6, up), (12, {}), (18, up), (24, {}), (35, {})):
            prev = m.plant(p, prev=prev)
            a.key(f, prev)
        out.append(a)
    # bask: let down flat on the warm rock, the head resting low, the feet where they were
    low = min(m.point(n, (x, 0, z))[1] for n in m.meta["spine"] for x in (0, m.by[n].size[0]) for z in (0, m.by[n].size[2])) - 0.12
    drop = max(0.1, low)
    level = {"body": {"oy": -drop, "rz": -m.by["body"].rot[2] * 0.7}, "chest": {"rz": -m.by["chest"].rot[2] * 0.3}, "neck": {"rz": 5}, "head": {"rz": 3}}
    low2 = min(m.point(n, (x, 0, z), level)[1] for n in m.meta["spine"] for x in (0, m.by[n].size[0]) for z in (0, m.by[n].size[2])) - 0.1
    level["body"]["oy"] -= low2
    flat = m.plant(lay_tail(m, level))
    a = Anim("bask", 40, stopped="PlayTillEnd")
    a.key(0, flat)
    a.key(20, add(flat, {"body": {"oy": 0.04}}))
    out.append(a)
    a = Anim("hurt", 10, end="Stop", stopped="Stop")
    a.key(0, {"body": {"ry": 0}})
    a.key(3, {"body": {"ry": 10}, "chest": {"ry": 14}, "head": {"ry": -16}, tails[0]: {"ry": -14}, tails[1]: {"ry": -14}})
    a.key(9, {"body": {"ry": 0}})
    out.append(a)
    # die: over on its back, the legs drawn up, lying on the ground
    pose = {"body": {"rx": 172, "rz": -m.by["body"].rot[2]}, "head": {"ry": 14}}
    for n in ("chest", "neck", "head", "rump"):           # the spine limp and straight
        pose.setdefault(n, {})["rz"] = -float(m.by[n].rot[2])
    for leg in m.legs:
        t = leg["tag"]
        pose[t + "Shin"] = {"rx": -30}
        pose[t + "Foot"] = {"rx": 25}
    R = rx(m.by["body"].rot[0] + 172) @ ry(m.by["body"].rot[1]) @ rz(0)
    for _ in range(2):
        lo = min(c[:, 1].min() for n, c in m.corners(pose).items() if "Foot" not in n and not n.startswith("tail"))
        off = R.T @ np.array([0, 0.05 - lo, 0])
        for i, ax in enumerate(("ox", "oy", "oz")):
            pose["body"][ax] = pose["body"].get(ax, 0) + off[i]
    pose = lay_tail(m, pose)
    a = Anim("die", 20, end="Hold", stopped="Stop")
    a.key(0, {n: {} for n in pose})
    a.key(12, pose)
    a.key(19, pose)
    out.append(a)
    return out
