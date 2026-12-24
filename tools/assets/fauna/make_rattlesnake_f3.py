"""The western rattlesnake rebuilt the round-2 way (fauna rework 2026-12-21, docs/reviews/graphics/reptiles-f3.md): the slender snake of
make_snakes_shapes.py (a box with a narrower box on its back per segment, cut where the resting curve bends, one texel grid from the
snout), with a rest that is a coil: a flat spiral on the ground from the rattle in the middle outward, the front body climbed onto the
outer loop, the neck in an S over the middle and the head lying on top. A pit viper's head: a broad skull widened behind by jowls,
a narrower snout, brows over the eyes (horns on the sidewinder). The rattle is a stack of pale segments on the tail's tip.

Imported by make_squamates.py (shapes and skins of rattlesnake, rattlesnake-horned and their -baby). Make_snakes_shapes.py is imported
and not changed.
"""
import math

import numpy as np

import make_snakes_shapes as SS
from make_lizards_lib import Anim, rx, ry, rz
from make_lizards_paint import C, blend, rnd
from make_snakes_paint import BELLY, LEDGE, RISER, SIDE, TOP, coords, flat, grain

# size: the entity's client size at which the shape is made (16 / size units a block: 2 PNG pixels a unit, so 32 / size texels a block)
# L: units along the curve from snout to the rattle's end; W: the greatest width; at: where it is thickest; neck, end: widths as shares
SPEC = {
    "rattlesnake": dict(size=0.21, L=72, W=3.3, at=.48, neck=.50, end=.34, tail=.90, skull=(2.5, 1.5, 3.0), snout=(1.5, 1.0, 2.0),
                        jowl=(2.0, 1.0, 1.0), rattle=4),
    "rattlesnake-horned": dict(size=0.2, L=50, W=2.9, at=.5, neck=.52, end=.34, tail=.90, skull=(2.5, 1.5, 3.0), snout=(1.0, 1.0, 2.0),
                               jowl=(1.5, 1.0, 1.0), rattle=3, horns=True),
    "rattlesnake-baby": dict(size=0.1, L=45, W=2.4, at=.48, neck=.6, end=.4, tail=.90, skull=(2.5, 1.5, 2.5), snout=(1.0, 1.0, 1.5),
                             jowl=(1.5, 1.0, 0.5), rattle=1),
    "rattlesnake-horned-baby": dict(size=0.1, L=32, W=2.1, at=.5, neck=.6, end=.42, tail=.90, skull=(2.0, 1.5, 2.5), snout=(1.0, 1.0, 1.5),
                                    jowl=(1.0, 1.0, 0.5), rattle=1, horns=True),
}
# entity client sizes by type (texels a block 32 / size: 133 to 152 for adults, the cap is 160)
TYPE_SIZE = {"northernpacific": 0.21, "southernpacific": 0.225, "greatbasin": 0.24, "mojave": 0.205, "sidewinder": 0.2}
BABY_SIZE = {"*-sidewinder-*": 0.1, "*": 0.1}
GAIT = {"walk": (1.5, 40.0, 30)}


def widthf(c, f):
    """The girth along the body (make_snakes_shapes.Snake's own formula)."""
    if f < c["at"]:
        return c["neck"] + (1 - c["neck"]) * math.sin(math.pi / 2 * f / c["at"]) ** 0.8
    v = 0.86
    if f < c["tail"]:
        return 1 - (1 - v) * ((f - c["at"]) / (c["tail"] - c["at"])) ** 1.6
    return v + (c["end"] - v) * (f - c["tail"]) / (1 - c["tail"])


def coil_path(c, body, du=0.05):
    """The resting coil's centre line as (f, heading, pitch) samples, f from the neck (0) to the tail's end (1).
    Built from the tail's end outward: a flat spiral whose every loop lies a body's width outside the one before, then the front climbs
    onto the outer loop and runs on round on top of it, then the neck turns in over the middle in an S."""
    H = lambda f: 0.8 * c["W"] * widthf(c, f)
    n = int(body / du) + 1
    u = np.arange(n) * du                       # from the tail's end
    f = 1 - u / body
    r0 = 0.5 * c["W"]
    climb_at = 0.40                             # f where the front leaves the ground loop
    top_end = 0.17                              # f where the neck begins its S
    alpha, rad, y = np.zeros(n), np.zeros(n), np.zeros(n)
    a, r = 0.0, r0
    rise = max(H(x) for x in np.linspace(climb_at, 1, 50)) + 0.06
    for i in range(n):
        if i:
            a += du / r
        wf = c["W"] * widthf(c, f[i])
        if f[i] > climb_at:
            j = np.searchsorted(alpha[:i], a - 2 * math.pi)        # the same direction one loop inside
            want = r0 + c.get("grow", 0.36) * a
            if 0 < j < i and a > 2 * math.pi:
                want = max(want, rad[j] + (wf + c["W"] * widthf(c, f[j])) / 2 + 0.12)
            r = r + max(0.0, min(want - r, 0.6 * du))             # outward only, and gently: no kinks
            y[i] = 0.0
        else:
            t = min(1.0, (climb_at - f[i]) / c.get("climb", 0.12))
            y[i] = rise * (0.5 - 0.5 * math.cos(math.pi * t))
            j = np.searchsorted(alpha[:i], a - 2 * math.pi)        # on top of the loop below it
            up = min(1.0, max(0.0, (y[i] / rise - 0.93) / 0.07))                                 # in only as it rises clear of the loop inside
            beside = rad[j] + (wf + c["W"] * widthf(c, f[j])) / 2 + 0.12
            want = beside * (1 - up) + (rad[j] + c.get("top_out", 0.3)) * up
            r = r + max(-0.6 * du, min(want - r, 0.6 * du))
        alpha[i], rad[i] = a, r
    x, z = rad * np.cos(alpha), rad * np.sin(alpha)
    # the neck: from top_end on, a curvature that turns it in over the middle and back out (an S), level on top of the coil
    k0 = np.searchsorted(-f, -top_end)
    hd = math.atan2(z[k0] - z[k0 - 1], x[k0] - x[k0 - 1])
    L = top_end * body
    for i in range(k0, n):
        s = (u[i] - u[k0]) / L
        # in by `turn` radians over the first `cut` of the neck, then back out by `back`
        turn, back, cut = c.get("neck_s", (2.5, 1.3, 0.5))
        kappa = (turn * math.pi / (2 * cut * L) * math.sin(math.pi * s / cut) if s < cut
                 else -back * math.pi / (2 * (1 - cut) * L) * math.sin(math.pi * (s - cut) / (1 - cut)))
        hd += kappa * du
        x[i], z[i] = x[i - 1] + math.cos(hd) * du, z[i - 1] + math.sin(hd) * du
        # where the neck crosses its own top loop it lies on it: up by a body's depth, eased in
        g = min(1.0, s / 0.3)
        y[i] = y[k0] + c.get("neck_up", 0.0) * rise * (0.5 - 0.5 * math.cos(math.pi * g))
    P = np.stack([x, y, z], 1)
    d = -np.gradient(P, axis=0)                 # toward the tail (u falls toward the tail)
    d /= np.linalg.norm(d, axis=1)[:, None]
    head = np.degrees(np.unwrap(np.arctan2(-d[:, 2], d[:, 0])))
    pitch = np.degrees(np.arcsin(np.clip(-d[:, 1], -1, 1)))
    return f[::-1], head[::-1], pitch[::-1]


class Rattler(SS.Snake):
    """make_snakes_shapes.Snake with the coil for its rest and a pit viper's head and rattle."""

    def __init__(self, name):
        c = SPEC[name]
        self.name = name
        SS.SPEC[name] = c                         # Snake reads its numbers from there (our own key: no other snake's entry changes)
        SS.YOUNG.pop(name, None)
        head_len = c["skull"][0] + c["snout"][0] - 0.75
        self._f, h, p = coil_path(c, c["L"] - head_len)
        h = h - h[0] + 180.0 - 26.0               # the head points ahead (the body runs back from it), a little turned
        self._h, self._p = h, p
        joint, SS.JOINT = SS.JOINT, c.get("joint", 24.0)      # a coil bends all along: a little more a joint than the slender snakes
        try:
            super().__init__(name)
        finally:
            SS.JOINT = joint

    def rest(self, f):
        return float(np.interp(f, self._f, self._h))

    def lift(self, f):
        return float(np.interp(f, self._f, self._p))

    def coil(self):
        ang = {}
        for k, nm in enumerate(self.nodes):
            x = 0.0 if k == 0 else self.f[k - 1]
            ang[nm] = (self.rest(x), (-4.0 if k == 0 else self.lift(x)), 0.0)
        return ang

    def solve(self, ang, prev=None, anchor=None):
        """As Snake.solve, but the lowest joint, not the tail's end, lies on the ground (the rattle is held up)."""
        R, P = self.place(ang, anchor)
        out = {}
        for k, nm in enumerate(self.nodes):
            par = None if k == self.root else self.nodes[k + 1 if k < self.root else k - 1]
            rest = self.by[nm].rot
            near = rest + np.array([prev[nm][a] for a in ("rx", "ry", "rz")]) if prev else rest
            from make_lizards_lib import euler
            e = euler(R[nm] if par is None else R[par].T @ R[nm], near)
            out[nm] = dict(rx=e[0] - rest[0], ry=e[1] - rest[1], rz=e[2] - rest[2])
        r = self.nodes[self.root]
        j = P[r] - R[r] @ np.array([self.pitch[self.root - 1] / 2, 0, 0])
        low = min(v[1] for k, v in P.items() if k != "head")
        off = R[r].T @ (np.array([j[0], self.hp + j[1] - low, j[2]]) - self.by[r].origin)
        out[r].update(ox=off[0], oy=off[1], oz=off[2])
        return out

    def hang(self):
        super().hang()
        c = self.c
        par = self.nodes[-1]
        # the rattle: segments a little deeper than the tail's end, each lapping the one before, the last smaller; held up
        ps = self.by[par].size
        w, h = SS.half(ps[2] + 0.4) or 0.5, SS.half(ps[1] + 0.6) or 1.0
        for i in range(c["rattle"]):
            ww, hh = (w, h) if i < c["rattle"] - 1 or c["rattle"] == 1 else (max(0.5, w - 0.5), max(0.5, h - 0.5))
            self.box(f"rattle{i}", par, (ps[0] - 0.25, ps[1] / 2, ps[2] / 2), (1.0, hh, ww), (0.0, hh / 2, ww / 2),
                     (0, 0, 22 if i == 0 else 4), "rattle", seg=i)
            par, ps = f"rattle{i}", np.array([1.0, hh, ww])

    def head(self, par, joint, atx):
        sk, sn, jw = self.c["skull"], self.c["snout"], self.c["jowl"]
        y0 = max(0.5, self.sec["b0"]["H"] - sk[1] + 0.2)
        self.off["head"] = y0
        self.box("head", par, joint, sk, (atx, self.hp - y0, sk[2] / 2), part="head")
        self.box("snout", "head", (0.5, sk[1] - 0.12, sk[2] / 2), sn, (sn[0], sn[1], sn[2] / 2), (0, 0, 7), "snout")
        jl = SS.half(sk[0] + sn[0] - 1.0)
        self.box("jaw", "head", (sk[0] - 0.25, max(0.1, sk[1] - 0.17 - sn[1]), sk[2] / 2), (jl, 0.5, sk[2] - 0.56),
                 (jl, 0.5, (sk[2] - 0.56) / 2), (0, 0, 2), "jaw")
        self.box("tongue", "head", (0.5, 0.12, sk[2] / 2), (2.0, 0.0, 0.5), (0.0, 0.0, 0.25), (0, 0, 0), "tongue", faces=("up",))
        for sd, s in (("L", 1), ("R", -1)):
            self.box("tine" + sd, "tongue", (0.25, 0.02 * (1 + s), 0.25), (1.0, 0.0, 0.5), (1.0, 0.0, 0.25), (0, s * 24, 0), "tongue", faces=("up",))
            # the venom glands' jowls: the back of the head flares out past the neck, so from above the head is a broad arrow
            self.box("jowl" + sd, "head", (sk[0] - 0.1, 0.0, sk[2] / 2 + s * (sk[2] / 2 - 0.35)), jw,
                     (jw[0], 0.0, jw[2] / 2 - s * 0.15), (0, s * 16, 0), "jowl", side=s)
            # the brow plate over each eye; the sidewinder's is a raised horn
            if self.c.get("horns"):
                self.box("horn" + sd, "head", (0.85, sk[1] - 0.1, sk[2] / 2 + s * (sk[2] / 2 - 0.25)), (0.5, 1.0, 0.5), (0.25, 0.0, 0.25),
                         (s * 14, 0, 14), "horn", side=s)
            else:
                self.box("brow" + sd, "head", (0.5, sk[1] - 0.05, sk[2] / 2 + s * (sk[2] / 2 - 0.25)), (1.0, 0.25, 0.5), (0.0, 0.0, 0.25),
                         (0, 0, 0), "brow", side=s)


def clearance(m, ang):
    """The worst overlap between parts that are not neighbours, by an elliptic section (width across, height up), so that a loop lying
    on another is not counted. Below 0: they run into each other."""
    R, P = m.place(ang)
    pts, wid, hei, idx = [], [], [], []
    prev, s = P["head"], 0.0
    for i, nm in enumerate(m.nodes[1:]):
        q = m.sec[nm]
        for t in (0.25, 0.5, 0.75, 1.0):
            pts.append(prev + (P[nm] - prev) * t)
            wid.append(q["W"])
            hei.append(q["H"])
            idx.append(s + t * m.pitch[i])
        prev, s = P[nm], s + m.pitch[i]
    a, w, h, s = np.array(pts), np.array(wid), np.array(hei), np.array(idx)
    dh = np.hypot(a[:, None, 0] - a[None, :, 0], a[:, None, 2] - a[None, :, 2])
    dv = np.abs(a[:, None, 1] - a[None, :, 1])
    gap = np.maximum(dh - (w[:, None] + w[None]) / 2, dv - (h[:, None] + h[None]) / 2)
    far = np.abs(s[:, None] - s[None]) > 1.6 * (w[:, None] + w[None]) + 3
    return float(gap[far].min()) if far.any() else 9.0


def build(name):
    m = Rattler(name)
    m.set_rest(m.coil())
    return m


# ------------------------------------------------------------------------------------------------ animations

def flick(pose, out, wag=0.0):
    p = {k: dict(v) for k, v in pose.items()}
    p["tongue"] = dict(ox=-2.6 * out, rz=wag)
    p["jaw"] = dict(rz=2.0 * out)
    return p


def raised(m, k, t):
    """The defensive S: the front f < 0.24 lifted off the coil into an S, the head held level and aimed ahead. t 0..1 how far."""
    ang = {}
    for i, nm in enumerate(m.nodes):
        x = 0.0 if i == 0 else m.f[i - 1]
        yaw, pitch, roll = m.abs[nm]
        if x < 0.24:
            w = 1 - x / 0.24
            yaw += t * 55 * math.sin(2 * math.pi * x / 0.2 + 0.4) * w
            up = -4 if i == 0 else 62 * math.sin(math.pi * min(1, (x + 0.02) / 0.24)) if x > 0.02 else 20
            pitch = pitch * (1 - t) + t * up
        ang[nm] = (yaw, pitch, roll)
    return ang


def buzz(pose, m, k):
    """The tail end held up and shaken: the last segments and the rattle turned a few degrees back and forth."""
    p = {a: dict(b) for a, b in pose.items()}
    for nm in m.nodes[-4:]:
        d = p.setdefault(nm, {})
        d["ry"] = d.get("ry", 0) + (7 if k % 2 else -7)
        d["rz"] = d.get("rz", 0) + 14
    return p


def anims(m):
    out = []
    rest = m.abs
    # idle: lying coiled; breathing (the top loop rises and sinks a little), the head turned, the tongue out twice
    a = Anim("idle", 120, stopped="PlayTillEnd")
    prev = None
    for f, br, turn, tongue, wag in ((0, 0, 0, 0, 0), (24, 1, 4, 0, 0), (40, .3, 7, 0, 0), (43, .3, 7, 1, 14), (47, .3, 7, 1, -14), (51, .3, 7, 1, 14),
                                     (54, .3, 7, 0, 0), (72, 1, 0, 0, 0), (90, 0, -7, 0, 0), (93, 0, -7, 1, 14), (97, 0, -7, 1, -14), (100, 0, -7, 0, 0)):
        ang = {nm: tuple(v) for nm, v in rest.items()}
        for nm, s in (("head", 1.0), ("b0", 0.6), ("b1", 0.3)):
            y, p, r = ang[nm]
            ang[nm] = (y + turn * s, p - br * 2 * s, r)
        prev = m.solve(ang, prev, m.stay(ang))
        a.key(f, flick(prev, tongue, wag))
    out.append(a)
    # sleep: the same coil, the head laid down on it
    a = Anim("sleep", 60, stopped="PlayTillEnd")
    ang = {nm: tuple(v) for nm, v in rest.items()}
    ang["head"] = (ang["head"][0] + 10, 8.0, 0)
    p = m.solve(ang, None, m.stay(ang))
    a.key(0, p)
    a.key(30, {k: dict(v, oy=v.get("oy", 0) - (0.05 if k == m.nodes[m.root] else 0)) for k, v in p.items()})
    out.append(a)
    # walk (and run: the same at 2.4 times): the round-2 slither, the body running along one curve that lies still in the ground
    # frames such that at the entity's playback speed 1 and its wander pace (0.005) the body runs along its curve without sliding
    waves, amp, _ = GAIT["walk"]
    k = 0.005 * 90 / (travel(m) * m.c["size"] / 16) / 30
    SS.GAIT["rattle-walk"] = (waves, amp, int(min(40, max(10, round(1 / k / 2) * 2))))
    try:
        w = SS.slither(m, "rattle-walk")
    finally:
        SS.GAIT.pop("rattle-walk")
    w.code = "walk"
    out.append(w)
    # rattle: the front raised into an S over the coil, the head aimed, the tail up and shaken
    a = Anim("rattle", 24)
    prev = None
    for f in range(0, 24, 2):
        ang = raised(m, f, 1.0)
        ang["head"] = (ang["head"][0] + 3 * math.sin(2 * math.pi * f / 24), ang["head"][1], 0)
        prev = m.solve(ang, prev, m.stay(ang))
        a.key(f, flick(buzz(prev, m, f // 2), 1 if f in (8, 10) else 0, 14 if f == 8 else -14))
    out.append(a)
    # attack: from the S, the front shot out straight, the mouth wide, and back
    a = Anim("attack", 18, end="Stop", stopped="Stop")
    prev = None
    for f, out_, gape in ((0, 0, 0), (4, 0, 8), (7, 1, 40), (10, 1, 30), (17, 0, 0)):
        ang = raised(m, f, 1.0)
        for i, nm in enumerate(m.nodes):
            x = 0.0 if i == 0 else m.f[i - 1]
            if x < 0.22 and out_:
                y, p, r = ang[nm]
                ang[nm] = (y * (1 - out_ * 0.85) + out_ * 0.85 * ang["head"][0], p * (1 - 0.8 * out_) + (6 if 0 < i < 5 else 0), r)
        prev = m.solve(ang, prev, m.stay(ang))
        a.key(f, dict(buzz(prev, m, f // 2), jaw=dict(rz=gape)))
    out.append(a)
    a = Anim("hurt", 10, end="Stop", stopped="Stop")
    a.key(0, {"b0": {"ry": 0}})
    a.key(3, {nm: {"ry": 9 * (-1) ** i} for i, nm in enumerate(m.nodes[:9]) if i != m.root})
    a.key(9, {"b0": {"ry": 0}})
    out.append(a)
    # die: the coil let go and opened out flat, the middle rolled belly up, the jaw open
    roll = lambda x: 165 * min(1, max(0, (x - .1) / .2)) * min(1, max(0, (.78 - x) / .2))
    a = Anim("die", 24, end="Hold", stopped="Stop")
    prev = None
    for f, t in ((0, 0.0), (6, 0.35), (12, 0.7), (18, 1.0), (23, 1.0)):
        ang = {}
        h0 = rest[m.nodes[m.root]][0]
        for k, nm in enumerate(m.nodes):
            x = 0.0 if k == 0 else m.f[k - 1]
            ang[nm] = (h0 + (rest[nm][0] - h0) * (1 - 0.45 * t), rest[nm][1] * (1 - t), roll(x) * t)
        prev = m.solve(ang, prev, m.stay(ang))
        a.key(f, dict(prev, jaw=dict(rz=24 * t)))
    out.append(a)
    return out


def travel(m):
    waves, amp, _ = GAIT["walk"]
    u = np.linspace(0, 1, 400)
    return sum(m.pitch) / waves * float(np.mean(np.cos(np.radians(amp * np.sin(2 * math.pi * u)))))


# ------------------------------------------------------------------------------------------------ skins

# ground, blotch, blotch rim, side, belly, tail band dark, tail band pale, head top, lip, rattle
SKINS = {
    "northernpacific": dict(ground=C(128, 112, 84), blotch=C(70, 50, 36), rim=C(214, 204, 172), side=C(120, 104, 80), belly=C(206, 196, 160),
                            band=C(56, 44, 36), pale=C(196, 186, 156), head=C(108, 90, 66), lip=C(214, 206, 176), every=8, long=5),
    "southernpacific": dict(ground=C(112, 92, 66), blotch=C(52, 38, 30), rim=C(206, 192, 158), side=C(104, 86, 64), belly=C(198, 184, 148),
                            band=C(36, 30, 28), pale=C(150, 130, 100), head=C(92, 74, 54), lip=C(206, 196, 164), every=8, long=5),
    "greatbasin": dict(ground=C(184, 170, 136), blotch=C(110, 90, 66), rim=C(222, 214, 188), side=C(176, 162, 128), belly=C(222, 214, 186),
                       band=C(110, 90, 66), pale=C(200, 190, 160), head=C(170, 154, 120), lip=C(224, 216, 190), every=8, long=4),
    "mojave": dict(ground=C(160, 158, 118), blotch=C(96, 84, 60), rim=C(226, 222, 196), side=C(152, 150, 112), belly=C(214, 210, 180),
                   band=C(44, 40, 36), pale=C(226, 222, 204), head=C(146, 142, 104), lip=C(220, 216, 190), every=8, long=5, diamond=True,
                   white=True),
    "sidewinder": dict(ground=C(208, 188, 150), blotch=C(168, 140, 104), rim=C(226, 212, 182), side=C(202, 182, 146), belly=C(230, 222, 200),
                       band=C(150, 124, 92), pale=C(220, 204, 172), head=C(196, 176, 140), lip=C(228, 218, 196), every=6, long=3, faint=True),
}
EYE, IRIS = C(26, 20, 18), C(170, 140, 90)


def paint(F, m, kind):
    k = SKINS[kind]
    n = len(F.ix)
    part = F.b.part
    P = lambda c: flat(F, c)
    if part == "tongue":
        return P(C(46, 30, 34))
    if part == "rattle":
        col = P(blend(C(196, 182, 150), C(150, 132, 104), 0.35 if F.b.meta["seg"] % 2 else 0.0))
        if F.f in ("north", "south", "up", "down") and F.nx > 1:
            col[F.ix == F.nx - 1] = blend(C(196, 182, 150), C(110, 96, 76), 0.5)
        return col
    if part in ("head", "snout", "jaw", "jowl", "brow", "horn"):
        top, side, lip = k["head"], blend(k["head"], k["ground"], 0.4), k["lip"]
        if part == "jaw":
            return grain(P(lip), F, F.ix, np.zeros(n, int), F.iz, 0.03)
        if part in ("brow", "horn"):
            return P(blend(top, k["blotch"], 0.25) if part == "brow" else blend(top, k["pale"], 0.5))
        col = P(top if F.f == "up" else lip if F.f == "down" else side)
        col *= (1 + 0.05 * np.where(rnd(F.ix // 2, F.iy, F.iz, np.full(n, len(part))) < 0.3, -1.0, 0.4))[:, None]
        if part == "jowl":
            if F.f in ("north", "south", "east"):              # the dark band from the eye to the jaw's corner, pale below it
                col[F.iy == 0] = blend(k["blotch"], top, 0.15)
                col[F.iy >= 1] = lip
            return col
        if part == "head":
            if F.f == "up":                                    # a dark crossbar between the eyes, small spots behind
                col[F.ix == 1] = blend(top, k["blotch"], 0.55)
                col[(F.ix >= 3) & (rnd(F.ix, F.iz, np.full(n, 5)) < 0.22)] = blend(top, k["blotch"], 0.6)
            if F.f in ("north", "south"):
                row = 1 if F.ny >= 3 else 0
                col[F.iy > row] = lip                          # the pale lip below the eye line
                young = m.name.endswith("-baby")
                col[(F.iy == row) & (F.ix >= 1)] = blend(k["blotch"], top, 0.58 if young else 0.1)       # the dark stripe back from the eye
                col[(F.iy == row) & (F.ix == 0)] = EYE if not young else blend(EYE, top, 0.4)
                col[(F.iy == row - 1 if row else F.iy < 0) & (F.ix <= 2)] = k["rim"]  # the pale line over the stripe
            if F.f == "west":                                  # the eyes seen past the snout
                col[(F.iy == (1 if F.ny >= 3 else 0)) & ((F.iz == 0) | (F.iz == F.nz - 1))] = EYE
            return col
        if part == "snout":
            if F.f in ("north", "south", "west"):
                col[F.iy == F.ny - 1] = lip
            if F.f == "west" and F.nz > 2:                     # the nostrils and the pits
                col[(F.iy == 0) & ((F.iz == 0) | (F.iz == F.nz - 1))] = blend(top, EYE, 0.6)
            if F.f in ("north", "south") and F.nx > 1:
                col[(F.iy == 0) & (F.ix == F.nx - 1)] = blend(top, EYE, 0.7)          # the pit in front of the eye
            return col
    s, z, t = coords(F)
    f = s / m.total
    col = np.select([(z == c)[:, None] for c in (BELLY, SIDE)], [P(k["belly"]), P(k["side"])], P(k["ground"]))
    col = grain(col, F, s, z, t, 0.06)
    tail = f > m.c["tail"] - 0.06
    # the dorsal blotches: one every `every` texels, `long` texels long, their corners off; a pale rim one texel round them, shorter
    # than the blotch across, so that it reads as an edge and not as a rung; the ground between
    ph = (s - m.neck0 - 2) % k["every"]
    L = k["long"]
    across = np.where(z == TOP, t, np.where(z == RISER, 2, np.where(z == LEDGE, 3, 3 + t)))
    half = 2 if not k.get("faint") else 1
    inside = (ph < L) & (across <= half) & ~((across == half) & ((ph == 0) | (ph == L - 1)))
    if k.get("diamond"):                                   # the Mojave's diamonds narrow toward their ends
        inside &= ~((across >= half - 1) & ((ph == 0) | (ph == L - 1)))
    rim = ~inside & ((((ph == L) | (ph == k["every"] - 1)) & (across <= half - 1)) |
                     ((across == half) & ((ph == 0) | (ph == L - 1))) | ((across == half + 1) & (ph >= 1) & (ph < L - 1)))
    dark = grain(P(k["blotch"]), F, s + 31, z, t, 0.05)
    core = inside & (across <= half - 1) & (ph >= 1) & (ph < L - 1)
    dark[core] = blend(dark, P(k["blotch"] * 0.82), 0.6)[core]          # darker in the middle
    col[inside & ~tail] = dark[inside & ~tail]
    col[rim & ~tail] = blend(col, P(k["rim"]), 0.62 if not k.get("faint") else 0.35)[rim & ~tail]
    # the flank blotches: smaller, between the dorsal ones, on the side
    side = (z == SIDE) & (((ph - L) % k["every"]) < k["every"] - L) & (t >= 1) & (t <= 2) & ~tail
    col[side] = blend(col, P(k["blotch"]), 0.7)[side]
    # the tail: rings, dark and pale; the Mojave's white wider than the black
    if tail.any():
        q = (s - int(m.total * (m.c["tail"] - 0.06))) % (4 if not k.get("white") else 5)
        band = q < 2
        tc = np.where(band[:, None], P(k["band"]), P(k["pale"]))
        tc = grain(tc, F, s, z, t, 0.04)
        col[tail & (z != BELLY)] = tc[tail & (z != BELLY)]
    return col


# ------------------------------------------------------------------------------------------------ nesting depth
# The game's JSON reader stops at a nesting depth of about 30 (run 20261221-141008: "MaxDepth of 64 has been exceeded"; every
# element level is two JSON levels), and shapecheck refuses more than 28 element levels. A coil needs many short segments, each the
# child of the one before. So every HOP-th segment of a chain is hung on the segment HOP levels up instead, with its rest turn and
# joint worked out in that ancestor's frame, and in every keyframe its turn and an offset that put it exactly where the chain
# put it (VS: a point p of an element goes to O + R(rot + anim) (from + offset + p - O), in its parent's frame; R = Rx Ry Rz).
HOP = 6


def _local(e, k=None):
    """The element's own transform (A, b) in its parent's frame: rest, or with keyframe values k."""
    O, F = np.array(e["rotationOrigin"], float), np.array(e["from"], float)
    r = np.array([e.get("rotationX", 0.0), e.get("rotationY", 0.0), e.get("rotationZ", 0.0)], float)
    off = np.zeros(3)
    if k:
        r = r + np.array([k["rotationX"], k["rotationY"], k["rotationZ"]], float)
        off = np.array([k["offsetX"], k["offsetY"], k["offsetZ"]], float)
    A = rx(r[0]) @ ry(r[1]) @ rz(r[2])
    return A, O + A @ (F + off - O)


def flatten(shape, hop=HOP):
    """Re-hangs chains deeper than `hop` (in place) so no element lies deeper than about 2 hop; returns the deepest level."""
    from make_lizards_lib import euler
    par, by, order = {}, {}, []

    def walk(es, p):
        for e in es:
            by[e["name"]], par[e["name"]] = e, p
            order.append(e["name"])
            walk(e.get("children", []), e["name"])
    walk(shape["elements"], None)

    def world(n, keys):
        A, b = np.eye(3), np.zeros(3)
        chain = []
        while n:
            chain.append(n)
            n = par[n]
        for n in reversed(chain):
            a2, b2 = _local(by[n], keys.get(n) if keys else None)
            A, b = A @ a2, A @ b2 + b
        return A, b

    # which: walking down, a run of `hop` levels since the last anchor; the element there (if the chain goes on) hangs on the anchor
    moves, run = {}, {}
    for n in order:
        p = par[n]
        if p is None:
            run[n] = (n, 0)
            continue
        anchor, d = run[p]
        d += 1
        if d >= hop and by[n].get("children"):
            moves[n] = anchor
            run[n] = (n, 0)
        else:
            run[n] = (anchor, d)
    frames = [(a, kf) for a in shape["animations"] for kf in a["keyframes"]]
    old = {n: [world(n, None)] + [world(n, kf["elements"]) for _, kf in frames] for n in moves}
    olda = {a: [world(a, None)] + [world(a, kf["elements"]) for _, kf in frames] for a in set(moves.values())}
    new = {}
    for n, a in moves.items():
        e = by[n]
        q = np.array(e["rotationOrigin"], float) - np.array(e["from"], float)
        (Aa, ba), (Aj, bj) = olda[a][0], old[n][0]
        A0, b0 = Aa.T @ Aj, Aa.T @ (bj - ba)
        O = A0 @ q + b0
        r0 = euler(A0)
        new[n] = dict(O=O, F=O - q, r0=r0, q=q)
    # the keyframes: each moved element's turn and offset in its new parent's frame
    near = {n: new[n]["r0"] for n in moves}
    last_anim = None
    for i, (anim, kf) in enumerate(frames):
        if anim is not last_anim:
            near, last_anim = {n: new[n]["r0"] for n in moves}, anim
        for n, a in moves.items():
            (Aa, ba), (Aj, bj) = olda[a][i + 1], old[n][i + 1]
            A, b = Aa.T @ Aj, Aa.T @ (bj - ba)
            r = euler(A, near[n])
            near[n] = r
            off = A.T @ (b - new[n]["O"]) + new[n]["q"]
            d = r - new[n]["r0"]
            kf["elements"][n] = {"offsetX": round(float(off[0]), 4), "offsetY": round(float(off[1]), 4), "offsetZ": round(float(off[2]), 4),
                                 "rotationX": round(float(d[0]), 3), "rotationY": round(float(d[1]), 3), "rotationZ": round(float(d[2]), 3)}
    # the tree: rest turn and place in the new parent's frame
    for n, a in moves.items():
        e, w = by[n], new[n]
        size = np.array(e["to"], float) - np.array(e["from"], float)
        e["from"] = [round(float(v), 4) for v in w["F"]]
        e["to"] = [round(float(v), 4) for v in w["F"] + size]
        e["rotationOrigin"] = [round(float(v), 4) for v in w["O"]]
        for k, v in zip(("rotationX", "rotationY", "rotationZ"), w["r0"]):
            e.pop(k, None)
            if abs(v) > 1e-3:
                e[k] = round(float(v), 3)
        sib = by[par[n]]["children"]
        sib.remove(e)
        if not sib:
            del by[par[n]]["children"]
        by[a].setdefault("children", []).append(e)
        par[n] = a

    def depth(es, k=1):
        return max([k] + [depth(e.get("children", []), k + 1) for e in es])
    return depth(shape["elements"])


def check_flat(before, after, tol=0.02):
    """The largest move (units) of any element's corners between two shapes, at rest and at every keyframe."""
    def worlds(shape):
        par, by = {}, {}

        def walk(es, p):
            for e in es:
                by[e["name"]], par[e["name"]] = e, p
                walk(e.get("children", []), e["name"])
        walk(shape["elements"], None)

        def world(n, keys):
            A, b, chain = np.eye(3), np.zeros(3), []
            while n:
                chain.append(n)
                n = par[n]
            for n in reversed(chain):
                a2, b2 = _local(by[n], keys.get(n) if keys else None)
                A, b = A @ a2, A @ b2 + b
            return A, b
        out = []
        for keys in [None] + [kf["elements"] for a in shape["animations"] for kf in a["keyframes"]]:
            for n, e in sorted(by.items()):
                A, b = world(n, keys)
                c = A @ (np.array(e["to"], float) - np.array(e["from"], float)) + b
                out.append(np.concatenate([b, c]))
        return np.array(out)
    return float(np.abs(worlds(before) - worlds(after)).max())


CH = ("offsetX", "offsetY", "offsetZ", "rotationX", "rotationY", "rotationZ")


def _gaps(a):
    """(i, j, f0, f1) of each keyframe gap of an animation, the loop's last one included."""
    ks, out = a["keyframes"], []
    for i in range(len(ks)):
        j = i + 1
        if j == len(ks):
            if a["onAnimationEnd"] != "Repeat" or len(ks) < 2:
                break
            j = 0
        f0, f1 = ks[i]["frame"], ks[j]["frame"] + (a["quantityframes"] if j == 0 else 0)
        out.append((i, j, f0, f1))
    return out


def _lerp(k0, k1, t):
    z = dict.fromkeys(CH, 0.0)
    return {n: {c: k0["elements"].get(n, z)[c] * (1 - t) + k1["elements"].get(n, z)[c] * t for c in CH}
            for n in list(k0["elements"]) + sorted(set(k1["elements"]) - set(k0["elements"]))}   # in the keyframe's own order


def flat_shape(shape, tol=0.25, rounds=5):
    """flatten() on a copy; where the game's straight-line blend between two keyframes would part the re-hung segments from the
    chain by more than `tol` units half way, the original gets a keyframe there (the blend the game would play) and it is done again."""
    import copy
    for _ in range(rounds):
        f = copy.deepcopy(shape)
        depth = flatten(f)
        add = []
        for a0, a1 in zip(shape["animations"], f["animations"]):
            for i, j, f0, f1 in _gaps(a0):
                if f1 - f0 < 2:
                    continue
                x = dict(shape, animations=[dict(a0, keyframes=[{"frame": 0, "elements": _lerp(a0["keyframes"][i], a0["keyframes"][j], .5)}])])
                y = dict(f, animations=[dict(a1, keyframes=[{"frame": 0, "elements": _lerp(a1["keyframes"][i], a1["keyframes"][j], .5)}])])
                if check_flat(x, y) > tol:
                    mid = (f0 + f1) // 2
                    add.append((a0, mid % a0["quantityframes"], _lerp(a0["keyframes"][i], a0["keyframes"][j], (mid - f0) / (f1 - f0))))
        if not add:
            return f, depth
        for a, fr, els in add:
            a["keyframes"].append({"frame": fr, "elements": {n: {c: round(v, 4) for c, v in d.items()} for n, d in els.items()}})
            a["keyframes"].sort(key=lambda k: k["frame"])
    return f, depth
