"""Skins of the tree squirrels (make_treesquirrel.py; docs/reviews/graphics/treesquirrel-f2.md).

A squirrel is only 6 to 10 texels a side, so every mark is one or two whole texels, placed by hand on its box: the orange belly, the
black flank line over it, the pale ring round the eye, the orange front edge of the haunch, the pale ragged fringe of the tail. Over
that lies vanilla's own brushwork: the light and dark of vanilla's hare and raccoon skins (their brightness against its own surroundings,
a patch per face, never their colours or marks) and a few one-texel strokes along the fur.
"""
import zlib

import numpy as np
from PIL import Image

from texlib import VANILLA

BLACK, DARK = (30, 25, 22), (58, 44, 34)
# coat: back (spine), side, low (shaded side), warm (orange), warmlight, pale (eye ring, fringe), tail
COATS = {
    "douglas-male": dict(back=(146, 104, 68), side=(142, 117, 83), low=(110, 88, 62), warm=(216, 137, 58), warmdeep=(184, 106, 42), warmlight=(236, 172, 96),
                         pale=(238, 208, 152), tail=(122, 83, 55), fringe=(226, 200, 150), black=BLACK, dark=DARK),
    "douglas-female": dict(back=(142, 107, 75), side=(143, 123, 93), low=(112, 94, 71), warm=(211, 141, 70), warmdeep=(178, 110, 52), warmlight=(233, 178, 110),
                           pale=(236, 210, 160), tail=(122, 90, 64), fringe=(224, 204, 164), black=BLACK, dark=DARK),
    "douglas-baby": dict(back=(150, 117, 84), side=(151, 130, 98), low=(120, 101, 75), warm=(222, 164, 98), warmdeep=(192, 132, 74), warmlight=(238, 196, 136),
                         pale=(238, 214, 168), tail=(118, 84, 56), fringe=(222, 200, 158), black=(62, 48, 38), dark=(76, 58, 44)),
}


def _grain():
    out = []
    for n, box in (("hare/european-male1", (0, 34, 60, 46)), ("raccoon/common-male1", (0, 36, 60, 56))):
        a = np.asarray(Image.open(f"{VANILLA}/textures/entity/animal/mammal/{n}.png").convert("L"), float)[box[1]:box[3], box[0]:box[2]]
        p = np.pad(a, 2, mode="reflect")
        m = np.mean([p[i:i + a.shape[0], j:j + a.shape[1]] for i in range(5) for j in range(5)], 0)
        out.append(a / m)
    return out


GRAIN = _grain()


class Brush:
    def __init__(self, coat, seed=0, eye=0):
        self.eye = eye
        self.k = {n: np.array(v, float) for n, v in COATS[coat].items()}
        self.seed = seed

    def rng(self, F, tag=""):
        name = F.b.name
        name = name[1:] if name[0] in "LR" and F.b.meta.get("side") else name       # left and right limbs match, as in vanilla
        return np.random.default_rng(zlib.crc32(f"{name}{F.f}{tag}{self.seed}".encode()))

    def grain(self, F, amt=1.0, blotch=1.0):
        """Vanilla's brightness pattern on a w x h face."""
        g = np.ones(F.n)
        for src, k in ((GRAIN[0], 1.3 * amt), (GRAIN[1], 0.9 * blotch)):
            r = self.rng(F, "grain")
            y, x = r.integers(0, max(1, src.shape[0] - F.h)), r.integers(0, max(1, src.shape[1] - F.w))
            g *= 1 + (src[(F.r + y) % src.shape[0], (F.c + x) % src.shape[1]] - 1) * k
        return np.clip(g, 0.84, 1.16)[:, None]

    def strokes(self, F, col, along, share=0.11, dark=0.78, light=1.17):
        """One-texel strokes, two or three texels long, lying along the fur (along: the texel index the fur runs along)."""
        r = self.rng(F, "strokes")
        across = {"x": (F.iy + F.iz), "y": (F.ix + F.iz), "z": (F.ix + F.iy)}[along]
        run = {"x": F.ix, "y": F.iy, "z": F.iz}[along]
        n = max(1, int(round(F.n * share / 2.4)))
        for _ in range(n):
            a, s, l = r.integers(across.min(), across.max() + 1), r.integers(run.min(), run.max() + 1), r.integers(2, 4)
            q = (across == a) & (run >= s) & (run < s + l)
            col[q] *= dark if r.random() < 0.55 else light
        return col

    def rag(self, F, idx, amt=1, tag="rag"):
        """A whole-texel jitter that changes from line to line: a stepped, ragged edge."""
        r = self.rng(F, tag)
        return r.integers(0, amt + 1, 64)[idx]


def _fill(F, c):
    return np.tile(np.asarray(c, float), (F.n, 1))


def _where(col, q, c):
    col[q] = c


def paint(B):
    k = B.k

    def trunk(F):
        """Hips and chest: brown over the back, the black line low on the flank, orange belly."""
        b = F.b.part
        col = _fill(F, k["side"])
        n = F.ny
        line = {"hips": n - 5, "chest": n - 3}[b]                         # row of the black line
        if F.f in ("north", "south"):
            t = F.iy / (n - 1)
            _where(col, F.iy <= 1, k["back"])
            _where(col, F.iy >= line - 1 - B.rag(F, F.ix), k["low"])
            rag = B.rag(F, F.ix, 1, "line")
            if b == "chest":
                warm = F.iy > line
                _where(col, warm, k["warm"])
                _where(col, F.iy == n - 1, k["warmlight"])
                _where(col, (F.iy == line) & (F.ix >= 3), k["black"])
                _where(col, (F.iy == line - 1) & (F.ix >= 6), k["dark"])
                _where(col, warm & (F.ix <= 1), k["warmdeep"])
            else:
                warm = (F.iy > line) & (F.ix <= 6)
                _where(col, warm, k["warm"])
                _where(col, (F.iy == line) & (F.ix <= 6), k["black"])
                _where(col, (F.iy == line - 1) & (F.ix <= 3), k["dark"])
                _where(col, (F.iy > line) & (F.ix > 6), k["low"] * 0.9)
                if B.eye < 0:                                             # the young's haunch leaves bits of the line bare, which read as holes:
                    _where(col, (F.iy >= line - 1) & ((F.iy <= line) | (F.ix > 2)), k["side"])    # plain flank instead, shaded below
                    _where(col, (F.iy > line) & (F.ix > 2), k["low"])
        elif F.f == "up":
            _where(col, F.lat < 0.62, k["back"])
            _where(col, F.lat < 0.24, k["back"] * np.array([1.08, 0.97, 0.9]))
        elif F.f == "down":
            col = _fill(F, k["warm"])
            _where(col, F.lat > 0.72, k["warmdeep"])
            _where(col, F.lat < 0.3, k["warmlight"])
            if b == "hips":
                _where(col, F.ix >= 8, k["low"])
        elif F.f == "west":
            _where(col, F.iy >= n - 4, k["warm"])
        else:                                                             # rump end
            _where(col, F.iy >= 4, k["low"])
            _where(col, F.iy >= 8, k["low"] * 0.85)
        col *= B.grain(F)
        return B.strokes(F, col, "z" if F.f in ("east", "west") else "x", 0.03 if F.f == "down" else 0.11)

    def neck(F):
        col = _fill(F, k["side"])
        if F.f in ("north", "south"):
            _where(col, F.iy <= 1, k["back"])
            _where(col, F.iy >= F.ny - 2 - B.rag(F, F.ix), k["warm"])
            _where(col, F.iy == F.ny - 3, k["low"])
            _where(col, F.iy >= F.ny - 2 + 0 * F.ix, k["warm"])
        elif F.f in ("up",):
            _where(col, F.lat < 0.7, k["back"])
        elif F.f in ("down", "west"):
            col = _fill(F, k["warm"])
            _where(col, F.lat < 0.7, k["warmlight"])
        col *= B.grain(F)
        return B.strokes(F, col, "x")

    def head(F):
        col = _fill(F, k["side"])
        n = F.ny
        if F.f in ("north", "south"):
            _where(col, F.iy == 0, k["back"])
            _where(col, F.iy == n - 1, k["warmlight"])                    # chin and cheek
            _where(col, (F.iy == n - 2) & (F.ix <= 1), k["warm"])
            _where(col, F.ix == F.nx - 1, col[F.ix == F.nx - 1] * 0.86)
            ex, ey = B.eye, 2
            ring = (np.abs(F.ix - ex) + np.maximum(0, np.maximum(ey - F.iy, F.iy - ey - 1)) == 1)
            g = B.grain(F)
            col *= g
            _where(col, ring, k["pale"])
            if B.eye < 0:                                                 # a young one: the eye is a box of its own, here only its ring
                at = (F.ix <= 3) & (F.iy >= 1) & (F.iy <= 4)
                corner = ((F.ix == 0) | (F.ix == 3)) & ((F.iy == 1) | (F.iy == 4))
                _where(col, at & ~corner, k["pale"] * 0.96)
                return col
            _where(col, ring & (F.iy == ey + 2), k["pale"] * 0.88)
            _where(col, (F.ix == ex) & (F.iy == ey), (8, 7, 7))
            _where(col, (F.ix == ex) & (F.iy == ey + 1), (40, 32, 27))
            return col
        if F.f == "up":
            _where(col, F.lat < 0.7, k["back"])
            _where(col, (F.lat < 0.4) & (F.ix <= 2), k["back"] * 0.84)
        elif F.f == "west":                                               # brow over the muzzle, cheeks beside it
            _where(col, F.iy == 0, k["back"])
            _where(col, (F.iy >= 2) & (F.lat > 0.7), k["pale"] * np.array([0.93, 0.88, 0.8]))
            _where(col, F.iy >= n - 1, k["warmlight"])
            if B.eye == 0:                                                # the eye wraps the corner, as on vanilla's hare
                col *= B.grain(F)
                e = F.lat > 0.7
                _where(col, (F.lat > 0.3) & ((F.iy == 1) & e | ((F.iy == 2) | (F.iy == 3)) & ~e | (F.iy == 4) & e), k["pale"] * 0.96)
                _where(col, e & (F.iy == 2), (8, 7, 7))
                _where(col, e & (F.iy == 3), (40, 32, 27))
                return col
        elif F.f == "down":
            col = _fill(F, k["warmlight"])
        col *= B.grain(F)
        return B.strokes(F, col, "x", 0.08) if F.f == "up" else col

    def muzzle(F):
        col = _fill(F, k["pale"] * np.array([0.92, 0.84, 0.74]))
        if F.f == "up":
            _where(col, F.lat < 0.6, k["low"])
            _where(col, (F.lat < 0.6) & (F.ix == 0), k["dark"])
        elif F.f in ("north", "south"):
            _where(col, F.iy == 0, k["side"])
            _where(col, F.iy == F.ny - 1, k["warmlight"])
        elif F.f == "west":
            _where(col, (F.iy == 0), k["side"])
            _where(col, (F.iy == F.ny - 1) & (F.lat < 0.6), k["warmdeep"])    # the mouth
        elif F.f == "down":
            col = _fill(F, k["warmlight"])
        return col * B.grain(F, 0.6, 0.6)

    def ear(F):
        inner = F.f == "west"
        col = _fill(F, k["warmlight"] * np.array([1.0, 0.92, 0.88]) if inner else k["low"])
        if inner:                                                         # the rim over the top and down the outer side
            out = F.iz if F.b.meta["side"] > 0 else F.nz - 1 - F.iz
            _where(col, F.iy == 0, k["side"])
            _where(col, (F.iy == F.ny - 1) & (out == F.nz - 1), k["side"])
        else:
            _where(col, F.iy == 0, k["dark"])
        return col * B.grain(F, 0.7, 0.7)

    def tuft(F):
        col = np.concatenate([_fill(F, k["black"]), np.full((F.n, 1), 255.0)], 1)
        out = F.iz if F.b.meta["side"] > 0 else F.nz - 1 - F.iz           # 0 = toward the middle
        _where(col[:, :3], F.iy == 1, k["dark"])
        col[(F.iy == 0) & (out != 1), 3] = 0
        return col

    def tail(F):
        s = F.b.meta["seg"]
        col = _fill(F, k["tail"])
        if F.f in ("north", "south"):
            col = _fill(F, k["tail"] * 0.86)
        if F.f == "up":                                                   # toward the back: paler rufous
            _where(col, F.lat < 0.5, k["tail"] * np.array([1.18, 1.12, 1.02]))
        if F.f == "down":                                                 # the outside, seen from behind: rufous with a dark edge
            _where(col, F.lat > 0.7, k["dark"])
            _where(col, F.lat < 0.45, k["tail"] * np.array([1.12, 1.05, 1.0]))
        if s == 0:
            col = col * 0.5 + k["side"] * 0.5
        if s == 3:
            _where(col, F.ix >= F.nx - 2 - B.rag(F, F.iz + F.iy), k["black"] * 1.3)
        elif s == 2:
            _where(col, F.ix >= F.nx - 1 - B.rag(F, F.iz + F.iy), k["dark"])
        col *= B.grain(F)
        return B.strokes(F, col, "x", 0.2)

    def tailfur(F):
        """The hair of the tail: rufous at the core, a dark band, and pale ragged tips that lean toward the tail's end."""
        s = F.b.meta["seg"]
        across = F.f == "up"
        j = F.iz if across else F.iy
        n = F.nz if across else F.ny
        edge = np.minimum(j, n - 1 - j)                                   # texels in from the fringe
        side = (j >= n / 2).astype(int)
        r = B.rng(F, "fur")
        seq = np.stack([np.roll(np.arange(48) % 3, r.integers(0, 3)) for _ in range(2)])
        p = seq[side, F.ix + edge * 0]
        col = _fill(F, k["tail"])
        _where(col, edge == 1, k["dark"])
        _where(col, (edge == 1) & (p == 1), k["black"])
        _where(col, edge == 0, k["fringe"])
        _where(col, (edge == 0) & (p == 2), k["fringe"] * 0.84)
        a = np.full(F.n, 255.0)
        a[(edge == 0) & (p == 0)] = 0
        if s == 3:                                                        # the brush: brown into black hair, narrowing, pale points
            hair = B.rag(F, j, 1, "tip") + np.array([4, 2, 1, 0, 0, 0])[np.minimum(edge, 5)]
            _where(col, (edge >= 1) & (F.ix >= max(1, F.nx - 5) + (j % 2)), k["black"] * 1.2)
            end = F.nx - 1 - F.ix
            _where(col, (end == hair) & (j % 2 == 0), k["fringe"] * 0.88)
            a[end < hair] = 0
        col = np.concatenate([col * (0.94 + 0.12 * (r.random(F.n)[:, None] > 0.5)), a[:, None]], 1)
        return col

    def hind1(F):
        """The haunch: a slab in the back's brown, its front edge orange, a dark notch where the flank line meets it."""
        col = _fill(F, k["side"])
        side = F.f in ("north", "south")
        if side:
            rag = B.rag(F, F.iy)
            _where(col, F.iy <= 1, k["back"])
            _where(col, F.ix >= F.nx - 1, k["low"])
            _where(col, F.iy >= F.ny - 2, k["low"])
            _where(col, F.ix <= 1 + rag, k["warm"])
            _where(col, F.ix == 0, k["warmlight"])
            _where(col, (F.ix == 2 + rag), k["low"])
            _where(col, (F.iy == 0) & (F.ix <= 3), k["black"])
        elif F.f == "west":
            col = _fill(F, k["warm"])
            _where(col, F.iy == 0, k["black"])
        elif F.f == "up":
            _where(col, F.ix <= 3, k["dark"])
        elif F.f == "down":
            col = _fill(F, k["warmdeep"])
        else:
            col = _fill(F, k["low"])
        col *= B.grain(F)
        return B.strokes(F, col, "y")

    def limb(top, low, split):
        def f(F):
            col = _fill(F, top)
            _where(col, F.iy >= split - B.rag(F, F.ix + F.iz), low)
            _where(col, (F.ix == F.nx - 1) & (F.nx > 1), col[(F.ix == F.nx - 1) & (F.nx > 1)] * 0.84)
            if F.f == "west":
                col *= 1.08
            elif F.f == "up":                                             # a ledge the sun hits: painted down so it reads as the side
                col *= 0.74
            return col * B.grain(F, 0.8, 0.8)
        return f

    def foot(F):
        col = _fill(F, k["warm"])
        if F.f == "up":
            _where(col, F.ix <= 0, k["warmdeep"])
        elif F.f in ("north", "south"):
            col *= 0.9
        elif F.f == "west":
            col = _fill(F, k["warmdeep"] * 0.85)                          # claws
        return col * B.grain(F, 0.7, 0.7)

    def paw(F):
        """The forepaw: one dark orange block, so the pair reads against the lighter breast."""
        col = _fill(F, k["warmdeep"] * (0.92 if F.f in ("west", "up") else 0.8))
        if F.f in ("west", "north", "south"):
            _where(col, F.iy == F.ny - 1, k["warmdeep"] * 0.62)              # the fingers' shade
        return col * B.grain(F, 0.6, 0.6)

    # the young: the adult's marks, calmer
    def kit_eye(F):
        col = _fill(F, (60, 49, 43))
        _where(col, F.iy > 0, (66, 54, 47))
        return col

    def kit_snout(F):
        col = _fill(F, k["warmlight"])
        if F.f == "up":
            col = _fill(F, k["back"])
            _where(col, F.lat > 0.6, k["side"])
        elif F.f != "down":
            _where(col, F.iy == 0, k["side"])
            _where(col, F.iy == 1, k["pale"] * 0.92)
        return col * B.grain(F, 0.5, 0.5)

    def kit_muzzle(F):
        col = _fill(F, k["pale"] * np.array([0.98, 0.92, 0.84]))
        if F.f == "up":
            col = _fill(F, k["side"])
        return col * B.grain(F, 0.5, 0.5)

    def kit_haunch(F):
        """The back's brown running into the flank's olive, orange only as the front rim."""
        col = _fill(F, k["back"] * 0.5 + k["side"] * 0.5)
        if F.f in ("north", "south"):
            _where(col, F.iy <= 1, k["back"])
            _where(col, (F.iy == F.ny - 1) | (F.ix == F.nx - 1), k["low"])
            _where(col, F.ix == 0, k["warm"])
        elif F.f == "west":
            col = _fill(F, k["warm"])
        elif F.f == "up":
            col = _fill(F, k["back"])
        elif F.f == "down":
            col = _fill(F, k["warmdeep"])
        else:
            col = _fill(F, k["low"])
        return B.strokes(F, col * B.grain(F, 0.8, 0.7), "y", 0.06)

    def kit_ear(F):
        col = _fill(F, k["warmlight"] * 0.95 if F.f == "west" else k["side"])
        _where(col, F.iy == 0, k["back"])
        return col * B.grain(F, 0.5, 0.5)

    def kit_tuft(F):
        out = F.iz if F.b.meta["side"] > 0 else F.nz - 1 - F.iz           # one texel, on the ear's outer half
        return np.concatenate([_fill(F, k["dark"]), np.where(out == 1, 255.0, 0.0)[:, None]], 1)

    young = dict(ear=kit_ear, tuft=kit_tuft, eye=kit_eye, snout=kit_snout, muzzle=kit_muzzle, nose=lambda F: _fill(F, (74, 54, 46)), hind1=kit_haunch) if B.eye < 0 else {}
    fns = dict(hips=trunk, chest=trunk, neck=neck, head=head, muzzle=muzzle, nose=lambda F: _fill(F, (28, 22, 20)), ear=ear, tuft=tuft, tail=tail,
               tailfur=tailfur, hind1=hind1, hind2=limb(k["low"], k["warm"], 2), hind3=foot,
               fore1=limb(k["side"], k["low"], 4), fore2=limb(k["side"], k["low"], 4), fore3=paw)
    fns.update(young)
    return lambda F: fns[F.b.part](F)
