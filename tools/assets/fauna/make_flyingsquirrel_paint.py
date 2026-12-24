"""Skins of the northern flying squirrel (make_flyingsquirrel.py; docs/reviews/graphics/flyingsquirrel-f2.md).

Soft grey-brown above, cream below, and the marks that name it: a big black eye in a dusky ring, a grey face with pale cheeks, the skin of
the flank with its near-black edge over a cream lining, a flat tail darkening to its end. Grain and strokes are the tree squirrels' Brush.
"""
import numpy as np

from make_treesquirrel_paint import Brush as FurBrush

COATS = {
    "male": dict(back=(154, 123, 90), top=(128, 100, 74), side=(170, 142, 109), low=(132, 109, 84), edge=(62, 48, 40), cream=(236, 222, 196), creamlow=(206, 188, 158),
                 face=(162, 152, 138), pink=(206, 152, 134), tail=(144, 122, 98), taildark=(84, 68, 56), fringe=(178, 158, 132)),
    "female": dict(back=(150, 124, 98), top=(124, 102, 80), side=(166, 142, 116), low=(134, 110, 84), edge=(64, 48, 38), cream=(238, 223, 194), creamlow=(208, 188, 156),
                   face=(166, 152, 134), pink=(208, 154, 134), tail=(150, 122, 92), taildark=(88, 68, 52), fringe=(184, 158, 126)),
    "baby": dict(back=(140, 124, 106), top=(120, 104, 88), side=(156, 142, 124), low=(126, 112, 96), edge=(76, 64, 56), cream=(230, 219, 198), creamlow=(204, 190, 166),
                 face=(162, 154, 142), pink=(212, 162, 146), tail=(136, 120, 102), taildark=(92, 78, 68), fringe=(172, 158, 138)),
}


class Brush(FurBrush):
    def __init__(self, coat, seed=0, young=False):
        self.k = {n: np.array(v, float) for n, v in COATS[coat].items()}
        self.seed, self.young, self.eye = seed, young, 0


def _fill(F, c):
    return np.tile(np.asarray(c, float), (F.n, 1))


def paint(B):
    k = B.k
    side = lambda F: F.f in ("north", "south")
    # the young's eye is as large but softer, as vanilla's young have it
    eye = ((60, 50, 45), (64, 55, 50)) if B.young else ((8, 7, 7), (18, 15, 14))
    ring = k["face"] * 0.7

    def trunk(F):
        """Back brown down to the fold's root, then the dark line and the cream lining that show behind the fold and in the glide."""
        n, b = F.ny, F.b.part
        up = {"hips": 3, "chest": 4, "neck": 2}[b]                         # cream rows from below
        col = _fill(F, k["side"])
        if side(F):
            edge = n - up + (B.rag(F, F.ix) if b != "neck" else 0)          # never above the open skin, which joins here
            col[F.iy <= 2] = k["back"]
            col[F.iy == 0] = k["top"]
            col[F.iy == edge - 1] = k["low"]
            col[F.iy >= edge] = k["cream"]
            col[F.iy == n - 1] = k["creamlow"]
        elif F.f == "up":
            col = _fill(F, k["back"])
            col[F.lat < 0.6] = k["top"]
            col[F.lat < 0.2] = k["top"] * 0.9
        elif F.f == "down":
            col = _fill(F, k["cream"])
            col[F.lat > 0.8] = k["creamlow"]
        else:
            col[F.iy <= 2] = k["back"]
            col[F.iy >= n - up] = k["cream"] if F.f == "west" else k["creamlow"]
        col *= B.grain(F)
        return B.strokes(F, col, "z" if F.f in ("east", "west") else "x", 0.03 if F.f == "down" else 0.12)

    def rump(F):
        n = F.ny
        col = _fill(F, k["side"])
        if F.f == "up":
            col = _fill(F, k["back"])
        elif F.f == "down":
            col = _fill(F, k["creamlow"])
        else:
            col[F.iy <= 2] = k["back"]
            col[F.iy >= n - 2] = k["creamlow"]
        return B.strokes(F, col * B.grain(F), "y", 0.1)

    def head(F):
        """A grey face and pale cheeks; the eye is a box of its own, here only its thin dusky ring."""
        n = F.ny
        col = _fill(F, k["face"])
        if side(F):
            col[F.iy == 0] = k["back"]
            col[F.ix == F.nx - 1] = k["side"]
            col[F.iy == n - 1] = k["cream"]
            col[(F.iy == n - 2) & (F.ix >= 3)] = k["cream"] * 0.96
            col *= B.grain(F)
            at = (F.ix <= 3) & (F.iy >= 1) & (F.iy <= 4)
            corner = ((F.ix == 0) | (F.ix == 3)) & ((F.iy == 1) | (F.iy == 4))
            col[at & ~corner] = ring
            return col
        if F.f == "up":
            col = _fill(F, k["back"])
        elif F.f == "west":                                                # the crown's brown runs down between the eyes in a wedge
            col[F.iy == 0] = k["back"]
            col[(F.lat < 0.65) & (F.iy == 1)] = k["back"]
            col[(F.lat < 0.45) & (F.iy == 2)] = k["back"]
            col[F.iy >= n - 1] = k["cream"]
        elif F.f == "down":
            col = _fill(F, k["cream"])
        elif F.f == "east":
            col = _fill(F, k["side"])
        col *= B.grain(F)
        return B.strokes(F, col, "x", 0.1) if F.f == "up" else col

    def eyebox(F):
        col = _fill(F, eye[1])
        if side(F):
            col[F.iy == 0] = eye[0]
        elif F.f == "up":
            col = _fill(F, eye[0])
        return col

    def crown(F):
        col = _fill(F, k["back"])
        if F.f == "up":
            col[F.lat < 0.5] = k["top"]
            col[F.ix == 0] = k["back"]
        return B.strokes(F, col * B.grain(F), "x", 0.1)

    def snout(F):
        col = _fill(F, k["cream"])
        if F.f == "up":
            col[:] = k["back"] * 0.5 + k["face"] * 0.5
            col[F.lat < 0.65] = k["back"]
        elif side(F) or F.f == "west":
            col[F.iy == 0] = k["face"]
            col[F.iy == 1] = k["face"] * 0.5 + k["cream"] * 0.5
            if F.f == "west":
                col[(F.iy == 0) & (F.lat < 0.45)] = k["back"]
        elif F.f == "down":
            col = _fill(F, k["creamlow"])
        return col * B.grain(F, 0.5, 0.5)

    def muzzle(F):
        col = _fill(F, k["cream"])
        if F.f == "up":
            col = _fill(F, k["back"] * 0.6 + k["face"] * 0.4)
        elif F.f == "down":
            col = _fill(F, k["creamlow"])
        return col * B.grain(F, 0.5, 0.5)

    def ear(F):
        """A little flesh inside, a thin pale rim, the back grey-brown as the head."""
        rim = k["fringe"]
        col = _fill(F, rim)
        if F.f == "west":
            col[(F.iz > 0) & (F.iz < F.nz - 1)] = k["pink"]
        elif F.f == "east":
            col = _fill(F, k["back"] * 0.5 + k["face"] * 0.5)
        return col * B.grain(F, 0.4, 0.4)

    def earrim(F):
        return _fill(F, k["back"] * 0.5 + k["face"] * 0.5 if F.f == "east" else k["fringe"]) * B.grain(F, 0.3, 0.3)

    def tail(F):
        s = F.b.meta["seg"]
        base = k["tail"] * (1 - 0.06 * s)
        col = _fill(F, base)
        if F.f == "up":
            col[F.lat < 0.45] = base * 0.88
        elif F.f == "down":
            col = _fill(F, k["fringe"] * (1 - 0.05 * s))
        if s == 3:                                                         # darker toward the end, not a black tip
            col[F.ix >= F.nx - 4 - B.rag(F, F.iz + F.iy)] = base * 0.55 + k["taildark"] * 0.45
        elif s == 0:
            col = col * 0.5 + k["side"] * 0.5
        return B.strokes(F, col * B.grain(F), "x", 0.2)

    def fringe(F):
        """The flat hair to both sides: paler at the rim, dark toward the end, ragged by whole texels; its tip rounded."""
        s = F.b.meta["seg"]
        j, n = F.iz, F.nz
        edge = np.minimum(j, n - 1 - j)
        ph = np.where(j >= n / 2, 1, 0)
        col = _fill(F, k["tail"] * (0.96 - 0.05 * s))
        col[edge == 1] = k["tail"] * (0.8 - 0.05 * s)
        col[edge == 0] = k["fringe"] * (1.0 - 0.08 * s)
        a = np.full(F.n, 255.0)
        a[(edge == 0) & ((F.ix + 2 * ph + s) % 6 == 0) & (s < 3)] = 0        # a soft edge: one hair in six
        if s == 0:
            a[(edge == 0) & (F.ix < 2)] = 0
        if s == 3:                                                         # one blunt end, its corners rounded
            end = F.nx - 1 - F.ix
            col[F.ix >= 3 + j % 2] = k["tail"] * 0.5 + k["taildark"] * 0.5
            a[(end == 0) & (edge <= 1)] = 0
            a[(end == 1) & (edge == 0)] = 0
        r = B.rng(F, "fur")
        return np.concatenate([col * (0.94 + 0.12 * (r.random(F.n)[:, None] > 0.5)), a[:, None]], 1)

    def skin(F):
        """Half the gliding skin: the back's fur above, whitish below, one near-black line along its outer edge."""
        far = F.iz if F.b.meta["side"] > 0 else F.nz - 1 - F.iz              # 0 at the body
        last = F.nz - 1
        if F.f == "up":
            col = _fill(F, k["side"])
            col[far <= 1 + B.rag(F, F.ix, 1, "skin")] = k["back"]
            col = B.strokes(F, col * B.grain(F), "z", 0.1)
            col[far == last] = k["edge"]
            return col
        if F.f == "down":
            col = _fill(F, k["cream"])
            col[far == last] = k["edge"] * 1.3
            return col * B.grain(F, 0.7, 0.7)
        if side(F):
            return _fill(F, k["edge"]) * B.grain(F, 0.5, 0.5)
        return _fill(F, k["side"] * 0.9) * B.grain(F, 0.5, 0.5)

    def hind1(F):
        """The haunch in the flank's own colours, so it swells out of the body instead of hanging on it."""
        col = _fill(F, k["side"])
        n = F.ny
        if side(F):
            if (F.f == "north") == (F.b.meta["side"] > 0):                 # the inside, seen in the glide
                return _fill(F, k["creamlow"]) * B.grain(F)
            if F.b.part == "hind1":
                col[F.iy == n - 1] = k["low"]
        elif F.f == "down":
            col = _fill(F, k["low"])
        return B.strokes(F, col * B.grain(F, 0.7, 0.7), "z" if F.f in ("east", "west") else "x", 0.08)

    def limb(F):
        """Arms and shanks: brown outside, shaded behind, cream inside."""
        inner = (F.f == "north") == (F.b.meta["side"] > 0) and side(F)
        col = _fill(F, k["creamlow"] if inner else k["side"])
        if not inner:
            if side(F) or F.f == "up":
                col[F.ix == F.nx - 1] = k["low"]
            if F.f == "up":
                col *= 0.9
            elif F.f == "east":
                col = _fill(F, k["low"] * 0.85)
            elif F.f == "down":
                col = _fill(F, k["creamlow"])
        return col * B.grain(F, 0.7, 0.7)

    def foot(F):
        col = _fill(F, k["creamlow"] * (1.0 if F.f == "up" else 0.86))
        if F.f == "west":
            col = _fill(F, k["pink"] * 0.8)
        elif F.f == "up":
            col[F.ix == 0] = k["pink"] * 0.92
        elif F.f == "down":
            col = _fill(F, k["pink"] * 0.8)
        return col * B.grain(F, 0.5, 0.5)

    fns = dict(hips=trunk, chest=trunk, neck=trunk, rump=rump, head=head, crown=crown, snout=snout, muzzle=muzzle, nose=lambda F: _fill(F, k["pink"] * 0.72), eye=eyebox, ear=ear, earrim=earrim, tail=tail,
               fringe=fringe, skin=skin, hind1=hind1, haunch=hind1, hind2=limb, hind3=foot, fore1=limb, fore2=limb, fore3=foot)
    return lambda F: fns[F.b.part](F)
