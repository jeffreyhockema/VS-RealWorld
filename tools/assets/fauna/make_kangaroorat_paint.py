"""Skins of the desert kangaroo rat (make_kangaroorat.py; docs/reviews/graphics/kangaroorat-f2.md).

The animal is sandy and lives on sand, so the marks carry it: a warm cinnamon back clearly darker than sand, a dusky saddle of dark-tipped
hairs, pure white below, a white bar over the haunch to the tail, white behind the ear and over the eye, a big black eye, a dark whisker
line, a tail dusky on top and white along the side with a dark crest before its white plume. Strokes and the light and dark of the fur
come from the tree squirrels' Brush (vanilla's hare and raccoon, brightness only).
"""
import numpy as np

from make_treesquirrel_paint import Brush as FurBrush

COATS = {
    "male": dict(back=(204, 163, 110), dusk=(168, 131, 89), side=(220, 170, 112), low=(232, 200, 154), white=(246, 241, 231), shade=(224, 214, 196),
                 pink=(228, 176, 156), dark=(78, 58, 45), black=(20, 16, 15)),
    "female": dict(back=(198, 162, 116), dusk=(162, 130, 93), side=(214, 169, 117), low=(228, 199, 158), white=(245, 240, 231), shade=(222, 213, 197),
                   pink=(228, 180, 160), dark=(80, 62, 49), black=(20, 16, 15)),
    "baby": dict(back=(182, 151, 114), dusk=(150, 124, 95), side=(200, 163, 121), low=(216, 190, 156), white=(240, 234, 223), shade=(216, 206, 190),
                 pink=(226, 180, 162), dark=(90, 72, 58), black=(34, 27, 23)),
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
    eye = ((76, 62, 54), (80, 66, 58)) if B.young else ((8, 7, 7), (26, 21, 19))        # softer in the young, as vanilla has it

    def clean(F, col, at):
        """White fur stays white: hardly any grain where the mask is set."""
        col[at] = (k["white"] * B.grain(F, 0.25, 0.25))[at]
        return col

    def trunk(F):
        """Hips, chest and neck: golden sand with a light grizzle along the spine, a warm orange flank, a stepped edge to the clean white belly."""
        n, b = F.ny, F.b.part
        up = {"hips": 3, "chest": 4, "neck": 3}[b]                         # white rows from below
        col = _fill(F, k["side"])
        white = np.zeros(F.n, bool)
        if side(F):
            edge = n - up + B.rag(F, F.ix)
            col[F.iy <= 2] = k["back"]
            col[(F.iy == 0) & (F.ix % 2 == 0)] = k["dusk"]
            col[F.iy == edge - 1] = k["low"]
            white = F.iy >= edge
            if b == "neck":                                                # the white patch behind the ear runs down into the cheek
                white |= (F.ix <= 1) & (F.iy >= 1)
        elif F.f == "up":
            col = _fill(F, k["back"])
            col[F.lat < 0.62] = k["back"] * 0.6 + k["dusk"] * 0.4
            col[(F.lat < 0.7) & ((F.ix + 2 * F.iz) % 5 == 0)] = k["dusk"]     # the grizzle: dark hair tips
            col[F.lat < 0.2] = k["dusk"]
        elif F.f == "down":
            white = F.lat <= 0.8
            col = _fill(F, k["shade"])
        else:
            col[F.iy <= 2] = k["back"]
            white = F.iy >= n - up
        col *= B.grain(F, 0.8, 0.8)
        col = B.strokes(F, col, "z" if F.f in ("east", "west") else "x", 0.03 if F.f == "down" else 0.1, 0.84, 1.12)
        return clean(F, col, white)

    def rump(F):
        col = _fill(F, k["side"])
        n = F.ny
        if F.f == "up":
            col = _fill(F, k["back"])
            col[F.lat < 0.5] = k["dusk"]
        elif F.f == "down":
            col = _fill(F, k["shade"])
        else:
            col[F.iy <= 2] = k["back"]
            col[F.iy >= n - 2] = k["white"]                                # the white ring round the tail's root
            col[(F.iy == n - 3)] = k["low"]
        col *= B.grain(F)
        return B.strokes(F, col, "y", 0.1)

    def head(F):
        """Crown sandy, the eye (a box of its own) in a thin pale ring high on the side, an orange cheek behind it, the lower face white."""
        n = F.ny
        col = _fill(F, k["side"])
        if side(F):
            col[F.iy == 0] = k["back"]
            col *= B.grain(F, 0.8, 0.8)
            clean(F, col, (F.iy >= n - 2) | ((F.iy == n - 3) & (F.ix <= 2)))
            return clean(F, col, (F.ix <= 3) & (F.iy >= 1) & (F.iy <= 4) & ~((F.ix == 3) & ((F.iy == 1) | (F.iy == 4))))
        if F.f == "up":
            col = _fill(F, k["back"])
            col[F.lat < 0.55] = k["back"] * 0.5 + k["dusk"] * 0.5
            col[F.ix <= 1] = k["back"]
        elif F.f == "west":
            col[F.iy == 0] = k["back"]
            col[(F.iy <= 2) & (F.lat < 0.4)] = k["back"]
            col *= B.grain(F, 0.8, 0.8)
            return clean(F, col, (F.iy >= n - 3) | ((F.lat > 0.8) & (F.iy >= 1)))
        elif F.f == "down":
            return clean(F, col, F.iy >= 0)
        elif F.f == "east":
            col[F.iy <= 2] = k["back"]
        col *= B.grain(F, 0.8, 0.8)
        return B.strokes(F, col, "x", 0.1, 0.84, 1.12) if F.f == "up" else col

    def eyebox(F):
        col = _fill(F, eye[1])
        if side(F):
            col[F.iy == 0] = eye[0]
        elif F.f == "up":
            col = _fill(F, eye[0])
        return col

    def snout(F):
        """The first step of the wedge: sandy ridge, white cheeks, the one thin whisker line running back from the nose."""
        col = _fill(F, k["white"])
        if F.f == "up":
            col = _fill(F, k["side"])
            col[F.lat < 0.4] = k["back"]
        elif side(F):
            col[F.iy == 0] = k["side"]
            if not B.young:
                col[(F.iy == 2) & (F.ix >= 1)] = k["dark"] * 1.7
        elif F.f == "west":
            col[F.iy == 0] = k["side"]
        elif F.f == "down":
            col = _fill(F, k["shade"])
        return col * B.grain(F, 0.5, 0.5)

    def muzzle(F):
        col = _fill(F, k["white"])
        if F.f == "up":
            col = _fill(F, k["side"])
        elif F.f == "west":
            col[(F.iy == F.ny - 1) & (F.lat < 0.5)] = k["shade"] * 0.72    # the mouth
        elif F.f == "down":
            col = _fill(F, k["shade"])
        return col * B.grain(F, 0.5, 0.5)

    def nose(F):
        return _fill(F, k["pink"] * (0.98 if F.f == "up" else 0.88))

    def ear(F):
        """Flesh inside, a pale rim all round, so it stands off the brown of the head."""
        rim = k["white"] * 0.6 + k["low"] * 0.4
        col = _fill(F, rim)
        if F.f == "west":
            col[F.iz == F.nz // 2] = k["pink"]
            col[(F.iy == F.ny - 1)] = k["pink"] * 0.95
            col[(F.iy == 0) & (F.iz == (0 if F.b.meta["side"] < 0 else F.nz - 1))] = k["pink"]
        elif F.f == "east":
            col[F.iz == F.nz // 2] = k["low"]
        return col * B.grain(F, 0.3, 0.3)

    def earrim(F):
        return _fill(F, k["white"] * 0.6 + k["low"] * 0.4)                 # the pale top of the ear

    def tail(F):
        """Dusky on top and below, a white line along each side; the end white."""
        s = F.b.meta["seg"]
        dark, light = k["dusk"] * (1.0 if s < 2 else 0.8), k["white"]
        col = _fill(F, light)
        if F.f == "up":
            col = _fill(F, dark)
        elif side(F):
            col[F.iy == 0] = dark
            col[F.iy == 1] = light
        elif F.f == "down":
            col = _fill(F, k["shade"] * 0.9)
        if s == 3:
            col = _fill(F, light if not B.young else k["shade"])
            col[F.ix <= 1] = k["dark"]
        if s == 0 and F.f != "down":
            col[F.ix <= 0] = k["side"]
        col *= B.grain(F, 0.7, 0.7)
        return col

    def plume(F):
        """The crest: dark ragged hairs before the tip, then the white plume, ragged at its end."""
        s = F.b.meta["seg"]
        across = F.f == "up"
        j, n = (F.iz, F.nz) if across else (F.iy, F.ny)
        edge = np.minimum(j, n - 1 - j)
        r = B.rng(F, "fur")
        a = np.full(F.n, 255.0)
        ph = np.array([0, 2])[(j >= n / 2).astype(int)]
        if s == 3:
            col = _fill(F, k["white"])
            col[edge == 0] = k["white"] * 0.93
            dark = F.ix <= 1 + ((j + ph) % 2)
            col[dark] = k["dark"]
            end = F.nx - 1 - F.ix
            hair = np.array([2, 1, 0, 0])[np.minimum(edge, 3)] - ((j + ph) % 3 == 1)
            a[end < hair] = 0
            a[(edge == 0) & (F.ix == 0)] = 0
        else:
            col = _fill(F, k["dark"])
            col[(F.ix + ph) % 3 == 1] = k["dark"] * 1.3
            a[(edge == 0) & (F.ix < 2)] = 0                                # the crest grows out of the thin tail
            a[(edge == 0) & ((F.ix + ph) % 4 == 3) & (F.ix < F.nx - 1)] = 0
        return np.concatenate([col * (0.94 + 0.12 * (r.random(F.n)[:, None] > 0.5)), a[:, None]], 1)

    def hind1(F):
        """The haunch: sandy above, orange, one straight white stripe back to the tail's root, orange again, the underside clean white."""
        col = _fill(F, k["side"])
        n = F.ny
        white = np.zeros(F.n, bool)
        if side(F) or F.f == "east":
            col[F.iy <= 0] = k["back"]
            col[F.iy == 5] = k["low"]
            white = (F.iy == 3) | (F.iy >= 6)
        elif F.f == "west":
            white = F.iy >= 4
            col[F.iy == 3] = k["low"]
        elif F.f == "up":
            col = _fill(F, k["back"])
        else:
            white = F.iy >= 0
        return clean(F, col * B.grain(F, 0.7, 0.7), white)

    def leg(F):
        col = _fill(F, k["white"] * 0.95)
        if F.f in ("east", "down"):
            col = _fill(F, k["dusk"] * 1.1)                                # the dark sole and back of the shank
        elif side(F):
            col[(F.ix == F.nx - 1)] = k["shade"] * 0.9
        return col * B.grain(F, 0.6, 0.6)

    def foot(F):
        col = _fill(F, k["white"])
        if F.f == "up":
            toe = (F.ix <= 2) & (F.iz == F.nz // 2)
            col[F.ix <= 2] = k["white"] * 0.94
            col[toe] = k["shade"] * 0.82                                   # the gap between the toes
        elif F.f == "west":
            col = _fill(F, k["pink"] * 0.85)
        elif F.f == "down":
            col = _fill(F, k["dusk"])
        else:
            col = _fill(F, k["shade"])
        return col * B.grain(F, 0.5, 0.5)

    def arm(F):
        col = _fill(F, k["low"])
        if F.f == "up":
            col *= 0.86
        return col * B.grain(F, 0.6, 0.6)

    def fore(F):
        return _fill(F, k["white"] * (0.86 if F.f == "up" else 0.95)) * B.grain(F, 0.5, 0.5)

    def paw(F):
        return _fill(F, k["white"] * 0.6 + k["pink"] * 0.4) * B.grain(F, 0.4, 0.4)

    fns = dict(hips=trunk, chest=trunk, neck=trunk, rump=rump, head=head, muzzle=muzzle, snout=snout, nose=nose, eye=eyebox, ear=ear, earrim=earrim, tail=tail,
               plume=plume, hind1=hind1, hind2=leg, hind3=foot, fore1=arm, fore2=fore, fore3=paw)
    return lambda F: fns[F.b.part](F)
