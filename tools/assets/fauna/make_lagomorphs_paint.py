"""Skins of the cottontails and the snowshoe hare (make_lagomorphs.py; docs/reviews/graphics/lagomorphs-f3.md).

Every mark is one or two whole texels placed on its box (the rabbit is only 8 to 14 texels a side): a grizzled back of dark and light
hair tips over the coat, a paler flank, the white belly, the species' marks drawn bigger than life (the desert cottontail's rusty nape,
the mountain cottontail's black ear tips and buff flanks, the brush rabbit's warm speckle, the snowshoe's great pale feet), a big dark
eye in a pale ring. Over it lies vanilla's own brushwork: the light and dark of its hare and raccoon skins and one-texel strokes along
the fur (the tree squirrels' Brush).

    paint(Brush(coat, age)) -> fn(Face) -> colours         coat: desert, mountain, brush, summer, winter
"""
import numpy as np

from make_treesquirrel_paint import Brush as FurBrush

# back: the grizzled top; dusk: dark hair tips; tick: light hair tips; side: the flank; low: the lower flank; white: belly, chin, puff;
# shade: white in shadow; rust: nape and forelegs; ear: the ear's back; pink: inside the ear; tip: the ear's edge and tip; foot: the
# hind foot's top; nose
COATS = {
    "desert": dict(back=(150, 134, 108), dusk=(84, 72, 58), tick=(206, 192, 164), side=(178, 162, 134), low=(204, 186, 152),
                   white=(240, 236, 226), shade=(206, 200, 188), rust=(184, 142, 102), rustlight=(204, 170, 132), nape=0.95,
                   ear=(160, 146, 122), pink=(222, 176, 160), tip=(64, 54, 46), tiplen=1, foot=(222, 208, 182), sole=(150, 130, 104),
                   nose=(168, 120, 110), leg=(178, 146, 112)),
    "mountain": dict(back=(136, 126, 110), dusk=(74, 66, 58), tick=(200, 192, 176), side=(196, 168, 124), low=(214, 192, 152),
                     white=(244, 242, 236), shade=(214, 210, 200), rust=(176, 116, 70), rustlight=(206, 152, 102), nape=0.6,
                     ear=(146, 136, 120), pink=(214, 172, 156), tip=(30, 26, 24), tiplen=2, foot=(238, 234, 226), sole=(160, 146, 126),
                     nose=(160, 116, 108), leg=(186, 128, 80)),
    "brush": dict(back=(114, 96, 76), dusk=(62, 52, 42), tick=(190, 168, 130), side=(142, 122, 96), low=(164, 142, 112),
                  white=(204, 196, 180), shade=(170, 162, 148), rust=(150, 108, 72), rustlight=(176, 134, 94), nape=0.35,
                  ear=(124, 106, 86), pink=(184, 150, 132), tip=(58, 48, 40), tiplen=1, foot=(178, 158, 126), sole=(110, 94, 76),
                  nose=(132, 98, 90), leg=(156, 122, 88)),
    "summer": dict(back=(110, 96, 80), dusk=(58, 50, 42), tick=(170, 162, 146), side=(140, 128, 110), low=(168, 158, 140),
                   white=(234, 230, 220), shade=(200, 194, 182), rust=(132, 112, 90), rustlight=(158, 140, 116), nape=0.0,
                   ear=(118, 104, 88), pink=(196, 150, 126), tip=(28, 24, 22), tiplen=2, foot=(230, 224, 210), sole=(172, 160, 140),
                   nose=(140, 98, 86), leg=(128, 112, 92)),
    "winter": dict(back=(232, 230, 224), dusk=(204, 200, 194), tick=(248, 246, 240), side=(242, 240, 234), low=(246, 244, 238),
                   white=(248, 246, 241), shade=(222, 220, 214), rust=(236, 232, 224), rustlight=(242, 238, 230), nape=0.0,
                   ear=(234, 230, 222), pink=(232, 214, 206), tip=(30, 26, 24), tiplen=2, foot=(246, 243, 236), sole=(226, 222, 212),
                   nose=(170, 128, 120), leg=(240, 237, 230)),
}
EYE = ((10, 8, 8), (34, 26, 22))
YOUNG_IRIS = dict(winter=0.37)   # the young iris, a share of the coat's lightest flank tone (stepcheck's floor: 0.35 of the head); others 0.32
# the young eye, built as the adult's (stepcheck judges the eye box only: at most one black pixel, nothing under 0.35 of the head): a
# 2x2 box of near-black iris (as dark as the rule allows) with a black pupil and one dim catch-light at the upper front; on the head
# only a thin dark lid line above it, no pale ring (head())
EYE_YOUNG = dict(pupil=(14, 12, 14), iris=(1.0, 0.9, 0.84), dark=YOUNG_IRIS)


class Brush(FurBrush):
    def __init__(self, coat, age="adult", m=None, seed=0):
        self.coat, self.young, self.m = coat, age == "baby", m
        self.k = {n: (np.array(v, float) if isinstance(v, tuple) else v) for n, v in COATS[coat].items()}
        self.seed, self.eye = seed, 0
        # grizzle: how many hair tips are dark or light; the young are plainer, the white coat nearly plain
        self.griz = {"winter": 0.03, "brush": 0.34, "summer": 0.3}.get(coat, 0.26) * (0.65 if self.young else 1.0)


def _fill(F, c):
    return np.tile(np.asarray(c, float), (F.n, 1))


def paint(B):
    k = B.k
    side = lambda F: F.f in ("north", "south")
    eye = EYE
    if B.young:                                                            # shades set against the head's lightest likely ground
        lum = lambda c: float(np.dot(np.asarray(c, float), (0.299, 0.587, 0.114)))
        g = max(lum(k["low"]), lum(k["white"]) * 0.9)
        tone = lambda c, t: np.asarray(c, float) * (t * g / lum(c))
        yeye = dict(pupil=np.asarray(EYE_YOUNG["pupil"], float),
                    iris=tone(EYE_YOUNG["iris"], EYE_YOUNG["dark"].get(B.coat, 0.32) * max(lum(k["side"]), lum(k["back"]), lum(k["low"])) / g),
                    rim=tone(np.asarray(k["dusk"], float), 0.36))
        yeye["glint"] = yeye["iris"] * 1.7                                 # dim, as the adult's: a catch-light, not a white
    winter = B.coat == "winter"

    def ticks(F, col, share=None, where=None):
        """Agouti: single dark or light hair tips, two dark to one light, never next to each other in a row."""
        share = B.griz if share is None else share
        r = B.rng(F, "tick")
        u = r.random(F.n)
        m = np.ones(F.n, bool) if where is None else where
        dark = m & (u < share * 1.0) & ((F.ix + F.iy + F.iz) % 2 == 0)
        light = m & (u > 1 - share * 0.6) & ~dark
        col[dark] = col[dark] * 0.76 + k["dusk"] * 0.24
        col[light] = col[light] * 0.72 + k["tick"] * 0.28
        return col

    def finish(F, col, along, share=0.1, grain=1.0, tick=None, where=None):
        col = col * B.grain(F, 0.3 * grain, 0.12 * grain)
        col = B.strokes(F, col, along, share, 0.93, 1.06)
        col = col * (1 + B.rng(F, "jit").uniform(-0.03, 0.03, F.n))[:, None]   # every texel its own shade, as vanilla's are
        return ticks(F, col, tick, where)

    def rows(F, bands):
        """Countershading down a side face: bands [(fraction from the top, colour)], each edge stepped by a texel (vanilla's dither row)."""
        t = (F.iy + 0.5) / F.ny
        col = _fill(F, bands[0][1])
        for i, (f, c) in enumerate(bands[1:]):
            edge = f + (B.rag(F, F.ix, 1, f"b{i}") - 0.5) / F.ny
            col[t > edge] = c
        return col

    def wash(F, col, amt, d, reach=2.6):
        """Rust-buff laid on softly: full near d = 0, fading over `reach` texels, the edge broken by single texels left out or added."""
        r = B.rng(F, "wash").random(F.n)
        w = np.clip(1.0 - d / reach, 0, 1) * amt
        w = np.where((w > 0) & (r < 0.25), w * 0.35, w)                # a few texels left in the coat colour
        w = np.where((w == 0) & (d < reach + 1) & (r > 0.8), amt * 0.3, w)   # and a few stray beyond the edge
        return col * (1 - w[:, None]) + k["rust"] * w[:, None]

    def trunk(F):
        part = F.b.part
        nape = k["nape"] if part in ("neck", "chest") else 0
        nm = F.b.name
        if "Slab" in nm:                                                   # f3-8: the rolled slabs of the octagon trunk (rig._rolled)
            edge = nm[-2] if nm[-1] in "LR" else nm[-1]                    # T/B: a roof or bilge roll; the end rolls end in T/B
            if F.f in ("up", "down"):                                      # the outer face: between the back and the flank, or the
                if edge == "T":                                            # flank and the belly; no white line along the bilge
                    col = _fill(F, k["back"] * 0.55 + k["side"] * 0.45)
                    if part == "chest" and nape:
                        col = wash(F, col, nape * 0.8, F.ix * 1.0)
                    return finish(F, col, "x", 0.1, tick=B.griz * 1.2)
                c = k["low"] * 0.5 + k["white"] * 0.5 if part == "chest" and "F" in nm else k["low"] * 0.92 + k["shade"] * 0.08
                return finish(F, _fill(F, c), "x", 0.05, 0.6, tick=B.griz * 0.4)
            return finish(F, _fill(F, k["side"] if edge == "T" else k["low"]), "x", 0.06, tick=B.griz)
        if nm.endswith("Core") and F.f in ("up", "down"):                  # under the rolls: only a sliver shows at their edge
            return finish(F, _fill(F, k["side"] if F.f == "up" else k["low"]), "x", 0.06, tick=B.griz)
        if nm.endswith("Core") and side(F):                                # the flank under the roof rolls: no back band of its own
            if part == "chest":
                col = rows(F, [(0, k["side"]), (0.55, k["low"]), (0.88, k["low"] * 0.5 + k["shade"] * 0.5)])
                if nape:
                    col = wash(F, col, nape, F.ix + F.iy * 0.8)
            else:
                col = rows(F, [(0, k["side"]), (0.55, k["low"])])
            col = col * (0.95 + 0.08 * (F.iy + 0.5) / F.ny)[:, None]
            return finish(F, col, "x", 0.1, where=(F.iy < F.ny * 0.6))
        if side(F):
            if part == "hips":
                col = rows(F, [(0, k["back"]), (0.22, k["side"]), (0.62, k["low"]), (0.9, k["shade"])])
            elif part == "rump":
                col = rows(F, [(0, k["back"]), (0.3, k["side"]), (0.75, k["low"])])
            elif part == "chest":
                col = rows(F, [(0, k["back"]), (0.24, k["side"]), (0.62, k["low"]), (0.9, k["low"] * 0.5 + k["shade"] * 0.5)])
                if nape:                                                   # the nape: a soft wash behind the ear, broken edges
                    col = wash(F, col, nape, F.ix + F.iy * 0.8)
            else:                                                          # neck: mostly hidden; rust on top, pale throat
                col = rows(F, [(0, k["rust"] * nape * 0.6 + k["back"] * (1 - nape * 0.6)), (0.35, k["side"]), (0.7, k["white"])])
            col = col * (0.93 + 0.11 * (F.iy + 0.5) / F.ny)[:, None]     # darker along the spine, lighter toward the belly
            return finish(F, col, "x", 0.1, where=(F.iy < F.ny * 0.6))
        if F.f == "up":
            col = _fill(F, k["back"])
            col[F.lat < 0.45] = k["back"] * 0.8 + k["dusk"] * 0.2         # the darker line down the spine
            if nape:
                col = wash(F, col, nape, F.ix + np.abs(F.lat - 0.5) * F.nz * 0.6) if part == "chest" else col * (1 - nape * 0.5) + k["rust"] * nape * 0.5
            return finish(F, col, "x", 0.12, tick=B.griz * 1.3)
        if F.f == "down":
            col = _fill(F, k["white"] if part in ("chest", "neck") else k["shade"])
            col[F.lat > 0.75] = k["low"]
            return finish(F, col, "x", 0.03, 0.5, tick=0)
        if F.f == "west":                                                  # chest front: the throat and breast, buff over white
            col = rows(F, [(0, k["low"]), (0.7, k["low"] * 0.4 + k["white"] * 0.6)]) if part in ("chest", "neck") else _fill(F, k["side"])
            return finish(F, col, "y", 0.06, 0.6, tick=B.griz * 0.4)
        col = rows(F, [(0, k["back"]), (0.3, k["side"]), (0.7, k["low"])])   # rear faces: the rump round the tail
        return finish(F, col, "z", 0.08)

    def head(F):
        n = F.ny
        if side(F):
            if B.young:
                col = rows(F, [(0, k["back"]), (0.3, k["side"]), (0.66, k["low"]), (0.84, k["low"] * 0.5 + k["white"] * 0.5)])
            else:
                col = rows(F, [(0, k["back"]), (0.3, k["side"]), (0.72, k["low"]), (0.88, k["white"])])
            col = finish(F, col, "x", 0.08, 0.8, tick=B.griz * 0.7, where=F.iy < n * 0.5)
            # the pale ring round the eye (a box of its own, two texels): one texel all round, the corners left
            e = B.m.by[("L" if F.f == "south" else "R") + "Eye"]             # the eye's own box, in the head's coordinates
            ex0, ey0 = int(round(e.frm[0] * 2)), int(round((F.b.size[1] - e.frm[1] - e.size[1]) * 2))
            ew, eh = int(round(e.size[0] * 2)), int(round(e.size[1] * 2))
            ring = (F.ix >= ex0 - 1) & (F.ix <= ex0 + ew) & (F.iy >= ey0 - 1) & (F.iy <= ey0 + eh)
            corner = ((F.ix == ex0 - 1) | (F.ix == ex0 + ew)) & ((F.iy == ey0 - 1) | (F.iy == ey0 + eh))
            pale = k["white"] * 0.45 + k["low"] * 0.55
            if not B.young:
                col[ring & ~corner] = pale
                col[ring & ~corner & (F.iy == ey0 - 1)] = k["low"]
                return col
            # the young: no ring, only a thin dark lid line over the eye
            col[(F.iy == ey0 - 1) & (F.ix >= ex0) & (F.ix < ex0 + ew)] = yeye["rim"]
            return col
        if F.f == "up":
            col = _fill(F, k["back"])
            col[F.lat < 0.5] = k["back"] * 0.85 + k["dusk"] * 0.15
            if k["nape"] and not B.young:
                col = wash(F, col, k["nape"] * 0.7, (F.nx - 1 - F.ix) * 1.5)
            if B.young and B.coat != "winter":                             # the kit's star: one pale texel, a half-tone edge
                mid = np.abs(F.lat - 0.5) * F.nz < 0.6
                halo = (np.abs(F.lat - 0.5) * F.nz < 1.6) & (F.ix <= 2)
                col[halo] = col[halo] * 0.7 + k["white"] * 0.3
                col[mid & (F.ix == 1)] = col[mid & (F.ix == 1)] * 0.35 + k["white"] * 0.65
            return finish(F, col, "x", 0.1, 0.8, tick=B.griz)
        if F.f == "west":
            col = rows(F, [(0, k["back"]), (0.3, k["side"]), (0.75, k["white"])])
            return finish(F, col, "y", 0.05, 0.6, tick=0)
        if F.f == "down":
            return finish(F, _fill(F, k["white"]), "x", 0.02, 0.4, tick=0)
        col = rows(F, [(0, k["rust"] * k["nape"] * 0.6 + k["back"] * (1 - k["nape"] * 0.6)), (0.4, k["side"]), (0.8, k["low"])])   # the back of the head
        return finish(F, col, "z", 0.08, tick=B.griz * 0.8)

    def eyebox(F):
        if B.young:
            col = _fill(F, yeye["iris"])
            if side(F):                                                    # the pupil behind, a dim catchlight in front, on top
                col[(F.iy == 0) & (F.ix == 1)] = yeye["pupil"]
                col[(F.iy == 0) & (F.ix == 0)] = yeye["glint"]
            else:
                col[:] = yeye["rim"]
            return col
        col = _fill(F, eye[1])
        if side(F):
            col[F.iy == 0] = eye[0]
            if not B.young:
                col[(F.iy == 0) & (F.ix == 0)] = (70, 62, 58)              # the glint, front top
        elif F.f == "up":
            col = _fill(F, eye[0])
        return col

    def snout(F):
        if F.f == "up":
            col = _fill(F, k["side"])
            col[F.lat < 0.4] = k["back"] * 0.6 + k["side"] * 0.4
            return finish(F, col, "x", 0.06, 0.6, tick=B.griz * 0.6)
        col = _fill(F, k["low"] * 0.5 + k["white"] * 0.5)
        if side(F):
            col[F.iy == 0] = k["side"]
            col[F.iy >= F.ny - 1] = k["white"]
            if not B.young and not winter:                                  # the whisker line along the pad
                col[(F.iy == F.ny - 2) & (F.ix >= 1)] = k["low"] * 0.82
        elif F.f == "down":
            col = _fill(F, k["white"])
        return col * B.grain(F, 0.5, 0.5)

    def muzzle(F):
        col = _fill(F, k["white"])
        if F.f == "up":
            col = _fill(F, k["low"] * 0.6 + k["white"] * 0.4)
        elif F.f == "west":                                               # the split lip under the nose
            col[(F.lat < 0.3) & (F.iy >= 1)] = k["shade"] * 0.72
        elif side(F):
            col[F.iy == 0] = k["low"] * 0.7 + k["white"] * 0.3
        return col * B.grain(F, 0.4, 0.4)

    def nose(F):
        return _fill(F, k["nose"] * (1.0 if F.f == "up" else 0.88))

    def ear(F):
        """The broad side facing out is the ear's inside: flesh, with the coat as a rim front and back; the side facing in is the furred
        back. The thin edges in the coat; the dark edge or tip by species."""
        s = F.b.meta["side"]
        inside = (F.f == "south") if s > 0 else (F.f == "north")
        if F.f in ("north", "south"):
            if inside:
                col = _fill(F, k["pink"])
                col[(F.ix == 0) | (F.ix == F.nx - 1)] = k["ear"] * 1.05
                col[(F.ix == 1) & (F.iy % 3 == 1)] = k["pink"] * 0.9 + k["white"] * 0.1
                col[F.iy >= F.ny - 1] = k["ear"]
                if not B.young:
                    col[(F.ix == F.nx - 1) & (F.iy <= k["tiplen"])] = k["tip"]
            else:
                col = _fill(F, k["ear"])
                col[F.ix == 0] = k["ear"] * 1.1
                col[(F.ix == F.nx - 1) & (F.iy <= k["tiplen"] + 1)] = k["tip"]
                col = finish(F, col, "y", 0.06, 0.7, tick=B.griz * 0.6)
            return col * B.grain(F, 0.35, 0.35)
        col = _fill(F, k["ear"] * (0.9 if F.f in ("east", "down") else 1.05))
        if F.f in ("east", "west"):
            col[F.iy <= k["tiplen"] - 1] = k["tip"]
        return col

    def eartip(F):
        c = k["tip"] if (B.coat in ("mountain", "summer", "winter") or not B.young) else k["ear"] * 0.8
        if B.coat in ("desert", "brush") and not B.young and F.f not in ("up",):
            c = k["tip"] * 0.6 + k["ear"] * 0.4
        return _fill(F, c)

    def tail(F):
        """Cottontail: white wherever the puff faces back or down, the coat only on its top. Snowshoe and brush rabbit: a small tail,
        dark above, the white underside showing less."""
        dark = k["back"] * 0.7 + k["dusk"] * 0.3 if B.coat != "brush" else k["back"] * 0.8 + k["dusk"] * 0.2
        white = k["white"]
        cotton = B.coat in ("desert", "mountain")
        if F.f == "up":
            col = _fill(F, dark)
            if cotton:
                col[F.ix >= F.nx - 1] = white
        elif F.f in ("east", "down"):
            col = _fill(F, white)
            if B.coat == "brush":
                col = _fill(F, k["shade"] * 0.92)
        elif F.f == "west":
            col = _fill(F, dark)
        else:
            col = _fill(F, white if cotton or winter else k["shade"])
            col[F.iy == 0] = dark
            if not cotton:
                col[F.iy <= 1] = dark
        col = col * B.grain(F, 0.4, 0.4)
        return ticks(F, col, B.griz * 0.6, where=(np.abs(col - dark).sum(1) < 30))

    def flank_at(F):
        """f3-10: each texel's place on the hips' flank (0 at the top of the core's side, 1 at its foot), from its rest position."""
        b = F.b
        R, t = B.m.world(b.name)
        Rc, tc = B.m.world("HipsCore")
        sz = np.asarray(b.size, float)
        p = np.stack([(F.ix + 0.5) / F.nx * sz[0], sz[1] - (F.iy + 0.5) / F.ny * sz[1], (F.iz + 0.5) / F.nz * sz[2]], 1)
        q = (p @ R.T + t - tc) @ Rc
        hc = float(B.m.by["HipsCore"].size[1])
        return np.clip(1 - q[:, 1] / hc, 0, 1.2)

    def hind1(F):
        """The haunch (thigh and its roll): the flank's own coat carried over it, no lit rim and no crease, so it is one with the body;
        only a gentle fall of light toward its lower rear."""
        if "Plate" in F.b.name:                                            # f3-10: the sunk haunch plate and its rolls: the trunk's own
            h = flank_at(F)                                                # value at that height (the core's side), no rim, no edge
            r = B.rng(F, "pl").random(F.n)
            hh = h + (r - 0.5) * 0.12
            col = np.where((hh > 0.55)[:, None], k["low"][None, :], k["side"][None, :])
            col = np.where((hh > 1.0)[:, None], (k["side"] * 0.6 + k["low"] * 0.4)[None, :], col)   # below the belly: the leg's
            col = col * (0.95 + 0.08 * np.clip(h, 0, 1))[:, None]
            nrm = dict(up=(0, 1, 0), down=(0, -1, 0), north=(0, 0, -1), south=(0, 0, 1), east=(1, 0, 0), west=(-1, 0, 0))[F.f]
            ny = float((B.m.world(F.b.name)[0] @ np.array(nrm, float))[1])
            col = col * (1 - 0.15 * max(0.0, ny))                          # a roll turned to the sky where the haunch hangs below the
            return finish(F, col, "y", 0.1, tick=B.griz, where=(h < 0.6))  # body: held down, so it shows no lit rim
        if side(F):
            col = rows(F, [(0, k["back"] * 0.4 + k["side"] * 0.6), (0.3, k["side"]), (0.7, k["low"])])
            col = col * (0.97 + 0.04 * (F.iy + 0.5) / F.ny)[:, None]
            col[F.ix >= F.nx - 1] *= 0.95
            return finish(F, col, "y", 0.1, tick=B.griz)
        if F.f == "up":                                                    # the top edges face the light: a shade under the flank, so
            return finish(F, _fill(F, k["side"] * 0.8), "x", 0.08, tick=B.griz)   # they show no lit line
        if F.f == "west":                                                  # the faces a stretched leg turns out: the flank's coat, shaded
            return finish(F, _fill(F, k["side"] * 0.6 + k["low"] * 0.4), "y", 0.08, tick=B.griz)
        if F.f == "down":                                                  # lit when the leg kicks back: the flank's tone, not pale
            return finish(F, _fill(F, k["side"] * 0.7 + k["low"] * 0.3), "x", 0.05, tick=B.griz)
        return finish(F, _fill(F, k["side"] * 0.96), "y", 0.05, tick=B.griz)

    def shin(F):
        return _fill(F, k["low"] * (0.85 if F.f in ("east", "down") else 1.0)) * B.grain(F, 0.5, 0.5)

    def foot(F):
        """The long hind foot: pale on top and the toes, a darker sole and heel."""
        col = _fill(F, k["foot"])
        if F.f == "up":
            col[F.ix <= 0] = k["foot"] * 0.9
            col[(F.ix <= 1) & (F.iz == F.nz // 2)] = k["foot"] * 0.8         # the gap between the toes
            col[F.ix >= F.nx - 2] = k["low"]
        elif F.f in ("north", "south"):
            col[F.iy >= F.ny - 1] = k["sole"]
            col[F.ix >= F.nx - 2] = k["low"] * 0.9
        elif F.f == "down":
            col = _fill(F, k["sole"])
        elif F.f == "west":
            col = _fill(F, k["foot"] * 0.86)
        else:
            col = _fill(F, k["sole"])
        return col * B.grain(F, 0.4, 0.4)

    def fore1(F):
        col = _fill(F, k["leg"] * 0.6 + k["side"] * 0.4 if not winter else k["leg"])
        if F.f in ("east",):
            col *= 0.86
        return finish(F, col, "y", 0.06, 0.6, tick=0)

    def fore2(F):
        col = _fill(F, k["leg"])
        if F.f in ("east", "down"):
            col *= 0.84
        elif F.f == "west":
            col = col * 0.9 + k["rustlight"] * 0.1
        return col * B.grain(F, 0.5, 0.5)

    def paw(F):
        col = _fill(F, k["foot"] if F.f != "down" else k["sole"])
        if F.f == "west":
            col[F.iy == F.ny - 1] = k["foot"] * 0.78
        return col * B.grain(F, 0.4, 0.4)

    fns = dict(hips=trunk, rump=trunk, chest=trunk, neck=trunk, head=head, snout=snout, muzzle=muzzle, nose=nose, eye=eyebox, ear=ear, eartip=eartip,
               tail=tail, hind1=hind1, hind2=shin, hind3=foot, fore1=fore1, fore2=fore2, fore3=paw)

    def fn(F):
        c = np.asarray(fns[F.b.part](F), float)
        if c.shape[1] == 3:
            c = np.clip(c, 0, 248)                                         # no pure white: the winter coat at vanilla's arctic hare
        return c
    return fn
