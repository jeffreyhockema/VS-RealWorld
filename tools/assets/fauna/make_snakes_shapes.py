"""The one slender snake of make_snakes.py (docs/reviews/graphics/snakes-f2.md): gopher snake, garter snake, two kingsnakes, rosy boa and
their hatchlings are the same builder with other numbers.

Head toward -x, left side +z, ground y 0, 2 PNG pixels a unit. The body is a chain of short segments hung on one in the middle. A segment is
a box with a narrower one on top (a stepped cross-section), all its faces level or upright: at a bend neighbours then hide in each other
instead of stabbing through a sloped face, and only a hair's difference in height and width keeps their faces from flickering. How many
segments, and where, follows from the resting curve: no joint turns more than JOINT degrees. A box passes its joint by half its width
times tan(half the angle), so the outer corners meet and nothing sticks out.

The skin's texels lie on one grid that runs through the whole body from the snout: a box is cut from it wherever it begins (its uv has
fractions), so a pattern does not jump at a joint, and width and height taper freely.

A pose is a heading and a pitch per segment (Snake.solve): the joints' own angles are solved from it. So the resting S, the slither (one
fixed curve in the ground along which the body runs: every part passes where the head passed) and the raised display are all curves.
"""
import math

import numpy as np

from make_lizards_lib import PPU, Anim, Face, Rig, euler, rx, ry, rz

# heading key points along the body (0 = head, 1 = tail) in degrees, one list per resting curve: long, easy bends
RESTS = {
    "gophersnake": [(0, 14), (.10, -8), (.27, -66), (.47, 62), (.67, -50), (.85, 34), (1, 2)],
    "gartersnake": [(0, -12), (.12, 10), (.32, 56), (.56, -48), (.79, 32), (1, -14)],
    "kingsnake-california": [(0, 16), (.11, -10), (.27, -56), (.49, 68), (.72, -44), (.90, 14), (1, 34)],
    "kingsnake-mountain": [(0, -16), (.11, 10), (.29, 60), (.51, -62), (.75, 44), (1, -22)],
    "rosyboa": [(0, 18), (.12, -8), (.31, -58), (.55, 60), (.80, -42), (1, 8)],
}

# size: client size; L: length in units along the curve (size / 16 blocks each); W: the greatest width; at: where along the body it is
# thickest; neck, end: width there as a share of W; tail: where the tail begins; skull, snout: length, height, width
SPEC = {
    "gophersnake": dict(size=0.25, L=83, W=3.3, at=.42, neck=.68, end=.16, tail=.82, skull=(3.0, 1.5, 3.0), snout=(2.0, 1.5, 2.5), hood=True),
    "gartersnake": dict(size=0.2, L=56, W=2.3, at=.45, neck=.70, end=.22, tail=.74, skull=(2.5, 1.5, 2.0), snout=(1.5, 1.0, 1.5), odd=True),
    "kingsnake-california": dict(size=0.2, L=80, W=3.0, at=.45, neck=.78, end=.18, tail=.84, skull=(2.5, 1.5, 2.5), snout=(2.0, 1.5, 2.0)),
    "kingsnake-mountain": dict(size=0.2, L=64, W=2.6, at=.45, neck=.76, end=.2, tail=.83, skull=(2.5, 1.5, 2.0), snout=(1.5, 1.0, 1.5)),
    "rosyboa": dict(size=0.2, L=56, W=3.4, at=.5, neck=.66, end=.42, tail=.86, skull=(2.5, 1.5, 2.5), snout=(1.5, 1.0, 2.0)),
}
# the hatchlings, on their own grid at client size 0.1 (320 texels a block, the cap): 35-40 % of the adult's length, a big head
YOUNG = {
    "gophersnake": dict(size=0.1, L=80, W=3.3, neck=.7, skull=(3.0, 2.0, 3.0), snout=(2.0, 1.5, 2.5)),
    "gartersnake": dict(size=0.1, L=44, W=2.3, neck=.8, skull=(2.5, 1.5, 2.0), snout=(1.5, 1.0, 1.5)),
    "kingsnake-california": dict(size=0.1, L=62, W=2.8, neck=.78, skull=(2.5, 1.5, 2.5), snout=(1.5, 1.0, 2.0)),
    "kingsnake-mountain": dict(size=0.1, L=48, W=2.5, neck=.76, skull=(2.5, 1.5, 2.0), snout=(1.5, 1.0, 1.5)),
    "rosyboa": dict(size=0.1, L=44, W=3.2, neck=.7, skull=(2.5, 1.5, 2.5), snout=(1.5, 1.0, 2.0)),
}
GAIT = {"walk": (1.5, 44.0, 30), "run": (1.15, 34.0, 20)}      # waves along the body, greatest heading, frames
JOINT = 18.0                       # the most a joint turns at rest and in a slither


def half(v):
    return round(v * 2) / 2


def curve(keys, f):
    """The heading at fraction f of the body, eased between the key points."""
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if f <= b:
            t = (f - a) / (b - a)
            return u + (v - u) * (0.5 - 0.5 * math.cos(math.pi * t))
    return keys[-1][1]


class Grid:
    """What a painter's Face reads of a body box: the box as if it were made of the whole texels it is cut from."""
    def __init__(self, b, n):
        self.name, self.part, self.meta, self.size = b.name, b.part, b.meta, np.array(n) / PPU


class Snake(Rig):
    def __init__(self, sp, baby=False):
        super().__init__()
        c = dict(SPEC[sp], **(YOUNG[sp] if baby else {}))
        self.c, self.sp, self.baby = c, sp, baby
        head_len = c["skull"][0] + c["snout"][0] - 0.75
        body = c["L"] - head_len

        def width(f):
            """The girth along the body: swelling to `at`, a little less at the vent, then the tail's own quicker taper."""
            if f < c["at"]:
                return c["neck"] + (1 - c["neck"]) * math.sin(math.pi / 2 * f / c["at"]) ** 0.8
            v = 0.78 if c["end"] < .3 else 0.86
            if f < c["tail"]:
                return 1 - (1 - v) * ((f - c["at"]) / (c["tail"] - c["at"])) ** 1.6
            return v + (c["end"] - v) * (f - c["tail"]) / (1 - c["tail"])

        # the cuts: a joint after every JOINT degrees of the resting curve or of the slithers' waves, whichever comes first
        F = np.linspace(0, 1, 2001)
        bend = np.abs(np.gradient(np.array([self.rest(f) for f in F]), F))
        wave = max(2 * math.pi * waves * amp for waves, amp, _ in GAIT.values())
        dens = np.maximum(np.maximum(bend, wave) / JOINT, body / np.where(F > c["tail"], 2.6, 3.6))
        cum = np.concatenate([[0], np.cumsum((dens[1:] + dens[:-1]) / 2 * np.diff(F))])
        n = math.ceil(cum[-1])
        cuts = np.interp(np.linspace(0, cum[-1], n + 1), cum, F)
        self.pitch = [float(v) for v in np.diff(cuts) * body]
        self.f = [float(v) for v in (cuts[1:] + cuts[:-1]) / 2]
        self.hp = half(c["W"] * 0.4)                       # the height of the joints: the axis of the thick body
        self.nodes = ["head"] + [f"b{i}" for i in range(n)]
        self.root = 1 + int(n * 0.45)
        W = [c["W"] * width(f) for f in self.f]
        turn = [max(abs(self.rest(b) - self.rest(a)), wave * (b - a)) for a, b in zip([0.0] + self.f, self.f)]
        past = [math.tan(math.radians(min(30.0, max(26.0 if c.get("hood") else 8.0, t)) / 2)) * w / 2 + 0.03 for t, w in zip(turn, W)]
        past[0] = 0.4                                       # the neck reaches into the skull
        self.fj, self.rj, self.start, self.sec, self.off = {}, {}, {}, {}, {}   # joints in the node's own x; the skin's first texel
        pos = head_len
        for i in range(n):
            nm = f"b{i}"
            self.sec[nm] = dict(W=W[i] - 0.02 * (i % 2), H=0.8 * W[i])
            self.fj[nm], self.rj[nm] = past[i], past[i] + self.pitch[i]
            self.sec[nm]["L"] = self.rj[nm] + (past[i + 1] if i + 1 < n else 0.0)
            self.start[nm] = 2 * (pos - past[i])
            pos += self.pitch[i]
        self.total = 2 * pos
        self.neck0 = int(round(2 * head_len))               # the texel at which the neck begins
        self.rj["head"] = c["skull"][0] - 0.5
        self.hang()
        self.abs = {}
        self.meta = dict(tails=[], spine=self.nodes[1:])

    def rest(self, f):
        """The resting curve's heading at f."""
        return 1.18 * curve(RESTS[self.sp], f)

    def zw(self, nm):
        return self.c["skull"][2] if nm == "head" else self.sec[nm]["W"]

    def cut(self, name, parent, joint, size, at, nm, part, **meta):
        """A body box and the whole texels it is cut from: along the body on the grid from the snout, across from the middle."""
        a = self.start[nm]
        i0 = math.floor(a + 1e-6)
        across = 2 * math.ceil(size[2] - 0.5 - 1e-6) + 1 if self.c.get("odd") else 2 * math.ceil(size[2] - 1e-6)      # odd: a texel on the spine
        n = (math.ceil(a + 2 * size[0] - 1e-6) - i0, math.ceil(2 * size[1] - 1e-6), across)
        b = self.box(name, parent, joint, size, at, (0, 0, 0), part, s0=i0, high=2 * size[1], **meta)
        b.n, b.lead = n, (a - i0, 0.0, n[2] / 2 - size[2])
        return b

    def hang(self):
        """The boxes, from the root out to both ends."""
        for k in [self.root] + list(range(self.root - 1, -1, -1)) + list(range(self.root + 1, len(self.nodes))):
            nm = self.nodes[k]
            if k == self.root:
                par, joint, atx = None, (8.0, self.hp, 8.0), (self.fj[nm] + self.rj[nm]) / 2
            else:                                          # toward the head: on the front joint of the one behind; else the other way
                par = self.nodes[k + 1 if k < self.root else k - 1]
                joint = ((self.fj if k < self.root else self.rj)[par], self.hp - self.off[par], self.zw(par) / 2)
                atx = (self.rj if k < self.root else self.fj)[nm]
            if nm == "head":
                self.head(par, joint, atx)
                continue
            lift = 0.025 if k % 2 else 0.0                 # the level faces of neighbours never in one plane where they overlap
            self.off[nm] = lift
            q = self.sec[nm]
            L, W, H = q["L"], q["W"], q["H"]
            step = 0.5 if W >= min(1.9, 0.66 * self.c["W"]) else 0.0
            q["low"] = H - step
            self.cut(nm, par, joint, (L, H - step, W), (atx, self.hp - lift, W / 2), nm, "body" if step else "tail", k=k)
            if step:                                       # the back, one texel narrower a side and one higher
                self.cut(nm + "T", nm, (0, H - step - 0.25, 0.5), (L, 0.25 + step, W - 1), (0, 0, 0), nm, "back", k=k)

    # ------------------------------------------------------------ the skin's grid
    def face_px(self, b, f):
        if not hasattr(b, "n"):
            return super().face_px(b, f)
        nx, ny, nz = b.n
        return {"north": (nx, ny), "south": (nx, ny), "east": (nz, ny), "west": (nz, ny), "up": (nx, nz), "down": (nx, nz)}[f]

    def pack(self):
        super().pack()
        for b in self.boxes:
            b.px = dict(b.uv)
            if hasattr(b, "n"):
                size = b.size * PPU
                for f, (u, v, _, _) in b.px.items():
                    if f in ("east", "west"):
                        du, w, dv, h = b.lead[2] * 1.0, size[2], 0.0, size[1]
                    else:
                        du = b.n[0] - b.lead[0] - size[0] if f == "north" else b.lead[0]
                        w, dv, h = size[0], (0.0 if f in ("north", "south") else b.lead[2]), (size[1] if f in ("north", "south") else size[2])
                    b.uv[f] = tuple(round(float(x), 4) for x in (u + du, v + dv, u + du + w, v + dv + h))
        return self.W

    def paint(self, fn):
        img = np.zeros((self.W, self.W, 4))
        for b in self.boxes:
            g = Grid(b, b.n) if hasattr(b, "n") else b
            for f in b.faces:
                u1, v1, u2, v2 = b.px[f]
                F = Face(g, f, u2 - u1, v2 - v1)
                img[F.r + v1, F.c + u1, :3] = np.asarray(fn(F), float)
                img[F.r + v1, F.c + u1, 3] = 255
        return np.clip(np.rint(img), 0, 255)

    def head(self, par, joint, atx):
        sk, sn = self.c["skull"], self.c["snout"]
        y0 = max(0.5, self.sec["b0"]["H"] - sk[1] + 0.2)
        self.off["head"] = y0
        self.box("head", par, joint, sk, (atx, self.hp - y0, sk[2] / 2), part="head")
        self.box("snout", "head", (0.5, sk[1] - 0.12, sk[2] / 2), sn, (sn[0], sn[1], sn[2] / 2), (0, 0, 9), "snout")
        jl = half(sk[0] + sn[0] - 1.0)
        self.box("jaw", "head", (sk[0] - 0.25, max(0.1, sk[1] - 0.17 - sn[1]), sk[2] / 2), (jl, 0.5, sn[2] - 0.06), (jl, 0.5, sn[2] / 2 - 0.03), (0, 0, 2), "jaw")
        # the tongue: strips with an up face only (two faces in one plane flicker), hidden in the head
        self.box("tongue", "head", (0.5, 0.12, sk[2] / 2), (2.0, 0.0, 0.5), (0.0, 0.0, 0.25), (0, 0, 0), "tongue", faces=("up",))
        for sd, s in (("L", 1), ("R", -1)):
            self.box("tine" + sd, "tongue", (0.25, 0.02 * (1 + s), 0.25), (1.0, 0.0, 0.5), (1.0, 0.0, 0.25), (0, s * 24, 0), "tongue", faces=("up",))
            if self.c.get("hood"):                         # the corners of the jaw, folded into the skull until the display spreads them
                self.box("jowl" + sd, "head", (0.75, 0.15, sk[2] / 2 + s * 0.6), (2.0, 1.0, 1.0), (0.25, 0.0, 0.5 + s * 0.25), (0, 0, 0), "jowl", side=s)

    # ------------------------------------------------------------ poses: {node: (heading, pitch, roll)}
    def headings(self, fn, lift=()):
        return {nm: (fn(0.0 if k == 0 else self.f[k - 1]), lift[k] if k < len(lift) else 0.0, 0.0) for k, nm in enumerate(self.nodes)}

    def place(self, ang, anchor=None):
        """World turn and rear joint of every node. anchor: where the head's joint lies (x, z); else the outline is centred on 8, 8."""
        R = {k: ry(a[0]) @ rz(-a[1]) @ rx(a[2]) for k, a in ang.items()}
        P = {"head": np.zeros(3)}
        for i, nm in enumerate(self.nodes[1:]):
            P[nm] = P[self.nodes[i]] + R[nm] @ np.array([self.pitch[i], 0, 0])
        a = np.array(list(P.values()))
        mid = (a.min(0) + a.max(0)) / 2
        d = np.array([8 - mid[0], 0, 8 - mid[2]]) if anchor is None else np.array([anchor[0], 0, anchor[1]])
        return R, {k: v + d for k, v in P.items()}

    def solve(self, ang, prev=None, anchor=None):
        """The pose as turns from the rest shape. The tail's end lies on the ground; a pitch lifts what is in front of it."""
        R, P = self.place(ang, anchor)
        out = {}
        for k, nm in enumerate(self.nodes):
            par = None if k == self.root else self.nodes[k + 1 if k < self.root else k - 1]
            rest = self.by[nm].rot
            near = rest + np.array([prev[nm][a] for a in ("rx", "ry", "rz")]) if prev else rest
            e = euler(R[nm] if par is None else R[par].T @ R[nm], near)
            out[nm] = dict(rx=e[0] - rest[0], ry=e[1] - rest[1], rz=e[2] - rest[2])
        r = self.nodes[self.root]
        j = P[r] - R[r] @ np.array([self.pitch[self.root - 1] / 2, 0, 0])
        off = R[r].T @ (np.array([j[0], self.hp + j[1] - P[self.nodes[-1]][1], j[2]]) - self.by[r].origin)
        out[r].update(ox=off[0], oy=off[1], oz=off[2])
        return out

    def set_rest(self, ang):
        """Makes a pose the shape's own rest: the boxes themselves carry its angles."""
        p = self.solve(ang)
        r = self.by[self.nodes[self.root]]
        for nm in self.nodes:
            self.by[nm].rot = np.array([p[nm][a] for a in ("rx", "ry", "rz")])
        d = rx(r.rot[0]) @ ry(r.rot[1]) @ rz(r.rot[2]) @ np.array([p[r.name][a] for a in ("ox", "oy", "oz")])
        r.origin, r.frm = r.origin + d, r.frm + d
        self.abs = ang

    def stay(self, ang):
        """The anchor that leaves the root where it lies at rest, for a pose that moves the front only."""
        r = self.nodes[self.root]
        d = self.place(self.abs)[1][r] - self.place(ang, (0, 0))[1][r]
        return d[0], d[2]

    def clear(self, ang):
        """The least gap between parts of the body that are not neighbours, in units (below 0: they run into each other)."""
        _, P = self.place(ang)
        pts, wid, idx = [], [], []
        prev, s = P["head"], 0.0
        for i, nm in enumerate(self.nodes[1:]):
            q = self.sec[nm]
            for t in (0.25, 0.5, 0.75, 1.0):
                pts.append(prev + (P[nm] - prev) * t)
                wid.append(q["W"])
                idx.append(s + t * self.pitch[i])
            prev, s = P[nm], s + self.pitch[i]
        a, w, s = np.array(pts), np.array(wid), np.array(idx)
        d = np.linalg.norm(a[:, None] - a[None], axis=2) - (w[:, None] + w[None]) / 2
        far = np.abs(s[:, None] - s[None]) > 1.6 * (w[:, None] + w[None]) + 3
        return float(d[far].min()) if far.any() else 9.0


STRIKES = ("gophersnake", "kingsnake-california", "kingsnake-mountain")      # those that hunt here have the strike
LIFT = (-6.0, 5.0, 7.0, 3.0)       # at rest: the neck a little off the ground, the head nearly level


def build(sp, baby=False):
    m = Snake(sp, baby)
    m.set_rest(m.headings(m.rest, LIFT))
    return m


# ------------------------------------------------------------------------------------------------ animations



def slither(m, code):
    """The body runs along one curve that stays where it is in the ground: the heading at f of the body at phase ph is the curve's at
    ph / waves - f. The head and neck swing less."""
    waves, amp, frames = GAIT[code]
    a = Anim(code, frames)
    L = sum(m.pitch) / waves
    u = np.linspace(0, 1, 241)
    way = np.concatenate([[0], np.cumsum(np.sin(np.radians(amp * np.sin(2 * math.pi * u)))[1:] / 240)]) * L       # the curve, sideways
    way -= (way.min() + way.max()) / 2
    prev = None
    for f in range(0, frames, 2):
        ph = f / frames
        ang = m.headings(lambda x: amp * (0.45 + 0.55 * min(1.0, x / 0.22)) * math.sin(2 * math.pi * (ph - waves * x)), (-3.0, 3.0, 4.0))
        x = m.place(ang)[1]["head"][0]
        prev = m.solve(ang, prev, (x, 8.0 - float(np.interp(ph, u, way))))
        a.key(f, prev)
    return a


def travel(m, code):
    """How far the animal goes in one cycle of a slither, in units: the curve's wave length along the ground."""
    waves, amp, _ = GAIT[code]
    u = np.linspace(0, 1, 400)
    return sum(m.pitch) / waves * float(np.mean(np.cos(np.radians(amp * np.sin(2 * math.pi * u)))))


def flick(pose, out, wag=0.0):
    p = {k: dict(v) for k, v in pose.items()}
    p["tongue"] = dict(ox=-2.6 * out, rz=wag)
    p["jaw"] = dict(rz=2.0 * out)
    return p


def anims(m):
    out = []
    rest = m.rest
    # idle: the resting curve, slow breathing (the neck and head rise and sink), the head turned a little, the tongue out twice
    a = Anim("idle", 120, stopped="PlayTillEnd")
    prev = None
    for f, lift, turn, tongue, wag in ((0, 0, 0, 0, 0), (24, 1.6, 4, 0, 0), (40, .4, 7, 0, 0), (43, .4, 7, 1, 14), (47, .4, 7, 1, -14), (51, .4, 7, 1, 14),
                                       (54, .4, 7, 0, 0), (72, 1.8, 0, 0, 0), (90, 0, -7, 0, 0), (93, 0, -7, 1, 14), (97, 0, -7, 1, -14), (100, 0, -7, 0, 0)):
        ang = m.headings(rest, (LIFT[0] - lift, LIFT[1] + lift, LIFT[2] + lift, LIFT[3]))
        for nm, s in (("head", 1.0), ("b0", 0.6), ("b1", 0.25)):
            ang[nm] = (ang[nm][0] + turn * s, ang[nm][1], 0)
        prev = m.solve(ang, prev, m.stay(ang))
        a.key(f, flick(prev, tongue, wag))
    out += [a, slither(m, "walk"), slither(m, "run")]
    # bask: let out long in the sun, one easy bend after another, the head on the ground
    easy = lambda f: 38 * math.sin(2 * math.pi * (1.35 * f + 0.1)) + 8
    a = Anim("bask", 60, stopped="PlayTillEnd")
    p = m.solve(m.headings(easy))
    a.key(0, p)
    a.key(30, m.solve(m.headings(easy, (-1.2, 1.2, 0)), p))
    out.append(a)
    if m.c.get("hood"):
        out.append(defend(m))
    if m.sp in STRIKES and not m.baby:
        out.append(attack(m))
    a = Anim("hurt", 10, end="Stop", stopped="Stop")
    a.key(0, {"b0": {"ry": 0}})
    a.key(3, {nm: {"ry": 9 * (-1) ** i} for i, nm in enumerate(m.nodes[:9]) if i != m.root})
    a.key(9, {"b0": {"ry": 0}})
    out.append(a)
    # death: gone slack, the middle of the body rolled belly up, the jaw open
    roll = lambda f: 165 * min(1, max(0, (f - .08) / .22)) * min(1, max(0, (.80 - f) / .22))
    a = Anim("die", 24, end="Hold", stopped="Stop")
    prev = None
    for f, t in ((0, 0.0), (6, 0.35), (12, 0.7), (18, 1.0), (23, 1.0)):
        ang = {}
        for k, nm in enumerate(m.nodes):
            x = 0.0 if k == 0 else m.f[k - 1]
            ang[nm] = (rest(x) * (1 - 0.2 * t) + 10 * t, m.abs[nm][1] * (1 - t), roll(x) * t)
        prev = m.solve(ang, prev, m.stay(ang))
        a.key(f, dict(prev, jaw=dict(rz=24 * t)))
    out.append(a)
    return out


def defend(m):
    """The gopher snake's bluff: the rear body in a loose coil, the front third raised into an S over it, the head spread wide and held
    level at the intruder, the tail shaken in the leaves like a rattle."""
    # found by a search: no part runs into another, the head some 12 units up and in front of the coil
    keys = [(0, 0), (.05, -25), (.12, -46), (.20, 9), (.28, 62), (.37, -30), (.48, -112), (.60, -208), (.74, -222), (.88, -269), (1, -336)]
    a = Anim("defend", 24)
    prev = None
    for f in range(0, 24, 2):
        w = math.sin(2 * math.pi * f / 24)
        ang = {}
        for k, nm in enumerate(m.nodes):
            x = 0.0 if k == 0 else m.f[k - 1]
            yaw = curve(keys, x) + 5 * w * max(0, 1 - x / .2)
            pitch = 2 * w - 4 if k == 0 else 10 if x < .06 else 46 * math.sin(math.pi * (x - .03) / .31) if x < .34 else 0
            if x > .90:
                yaw, pitch = yaw + (13 if (f // 2) % 2 else -13) * (x - .86) / .14, -7
            ang[nm] = (yaw, pitch, 0)
        prev = m.solve(ang, prev)
        a.key(f, dict(prev, jaw=dict(rz=7), jowlL=dict(ry=20, oz=0.35), jowlR=dict(ry=-20, oz=-0.35), tongue=dict(ox=-2.4 if f in (6, 8, 10) else 0)))
    return a


def attack(m):
    """The strike at a mouse or lizard: the neck drawn back into an S, then shot out straight with the mouth open."""
    a = Anim("attack", 18, end="Stop", stopped="Stop")
    prev = None
    for f, back, out, gape in ((0, 0, 0, 0), (5, 1, 0, 4), (8, 0, 1, 26), (10, 0, 1, 4), (17, 0, 0, 0)):
        ang = {}
        for k, nm in enumerate(m.nodes):
            x = 0.0 if k == 0 else m.f[k - 1]
            yaw, pitch, roll = m.abs[nm]
            w = max(0.0, 1 - x / 0.34) ** 0.6
            yaw += back * w * 52 * math.sin(2 * math.pi * x / 0.24 + 0.4) - out * w * yaw * 0.8
            ang[nm] = (yaw, pitch + (4 * (back + out) if 0 < k < 4 else 0), roll)
        prev = m.solve(ang, prev, m.stay(ang))
        a.key(f, dict(prev, jaw=dict(rz=gape)))
    return a
