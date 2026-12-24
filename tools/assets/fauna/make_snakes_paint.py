"""Skins of make_snakes.py's five snakes, pixelled by whole texel in the body's own coordinates: s, texels from the snout along the
animal, and t, texels from the spine over the back slab and on down its side. A segment knows the s at which its box starts, so a
pattern runs through the joints without a break. Few flat colours, marks two or three texels long, a quiet ground.
"""
import numpy as np

from make_lizards_paint import C, blend, rnd


TOP, RISER, LEDGE, SIDE, BELLY = range(5)


def coords(F):
    """(s, zone, t): texels from the snout; which face of the stepped back it is; t from the spine out on top, or down the side."""
    b = F.b
    s = F.ix + b.meta["s0"]
    n = len(s)
    mid = np.abs(2 * F.iz - (F.nz - 1)) // 2
    if F.f == "down":
        return s, np.full(n, BELLY), mid
    if b.part == "back":
        return (s, np.full(n, TOP), mid) if F.f in ("up", "east", "west") else (s, np.full(n, RISER), np.zeros(n, int))
    if F.f == "up":
        return (s, np.full(n, LEDGE), np.zeros(n, int)) if b.part == "body" else (s, np.full(n, TOP), mid)
    return s, np.where(F.iy + 0.5 > b.meta["high"] - 1, BELLY, SIDE), F.iy


def flat(F, c):
    return np.repeat(np.asarray(c, float)[None], len(F.ix), 0)


def grain(col, F, s, z, t, amp=0.05):
    """Three close tones in strokes two scales long, and a fainter one from scale to scale."""
    k = np.full(len(s), 7 if F.f in ("north", "west") else 0) + 3 * z
    half = F.iz * 2 // max(1, F.nz)
    if F.f in ("east", "west"):                                               # only hairs of the end faces show, in a darker light than
        col = np.minimum(col * 1.08, 250)                                     # the back beside them
    r = rnd((s + t % 2) // 2, t + 9 * half, 5 + k)
    q = rnd(s, t + 9 * half, 11 + k)
    return col * (1 + amp * (np.where(r < 0.25, -1.0, np.where(r > 0.75, 1.0, 0.0)) + np.where(q < 0.3, -0.5, np.where(q > 0.7, 0.5, 0.0))))[:, None]


HEAD = ("head", "snout", "jaw", "jowl")


def headpaint(F, top, side, lip, bar=None, iris=(150, 110, 70)):
    """What all heads share: top, side and lip colour; the eye at the front corner of the skull, so that it shows from the side and, past
    the narrower snout, from the front; a dark bar behind it."""
    part = F.b.part
    if part == "jaw":
        return flat(F, lip)
    if part == "jowl":
        return flat(F, top if F.f == "up" else blend(side, lip, 0.3))
    col = flat(F, top if F.f == "up" else lip if F.f == "down" else side)
    col *= (1 + 0.05 * np.where(rnd(F.ix // 2, F.iy, F.iz, np.full(len(F.ix), len(part))) < 0.3, -1.0, 0.4))[:, None]
    if F.f in ("north", "south", "west"):
        if part == "snout" and F.ny > 1:
            col[F.iy == F.ny - 1] = blend(side, lip, 0.6)
        if part == "head":
            row = 0 if F.ny < 4 else 1
            if F.f == "west":
                col[(F.iy == row) & ((F.iz == 0) | (F.iz == F.nz - 1))] = C(24, 19, 17)
            else:
                if F.ny > 2:
                    col[(F.iy == F.ny - 1) & (F.ix > 0)] = blend(side, lip, 0.6)
                if bar is not None:
                    col[(F.iy == row) & (F.ix >= 2)] = bar
                col[(F.iy == row) & (F.ix == 0)] = C(24, 19, 17)
                col[(F.iy == row) & (F.ix == 1)] = C(*iris)
    return col


# ------------------------------------------------------------------------------------------------ the five

def gophersnake(F, m):
    straw, tan, pale, brown, black = C(208, 176, 114), C(186, 150, 94), C(224, 208, 164), C(98, 66, 44), C(62, 45, 34)
    n = len(F.ix)
    if F.b.part == "tongue":
        return flat(F, C(40, 26, 30))
    if F.b.part in HEAD:
        col = headpaint(F, tan, blend(tan, straw, 0.5), pale, bar=brown, iris=(190, 130, 60))
        if F.b.part == "head" and F.f == "up":
            col[(rnd(F.ix, F.iz, np.full(n, 3)) < 0.2) & (F.ix > 1)] = blend(tan, brown, 0.5)
            col[F.ix == 0] = blend(tan, brown, 0.75)                          # the dark bar from eye to eye
        return col
    s, z, t = coords(F)
    f = s / m.total
    k = s % 5
    col = np.select([(z == c)[:, None] for c in (BELLY, SIDE)], [flat(F, pale), flat(F, blend(straw, pale, 0.4))], flat(F, straw))
    col = grain(col, F, s, z, t)
    dark = grain(np.where((f < .22)[:, None], flat(F, blend(black, brown, 0.35)), flat(F, brown)), F, s + 40, z, t, 0.08)
    on = (k < 3) & (z <= RISER)                                               # the saddles: three scales long, squarish
    col[on] = dark[on]
    low = (z == SIDE) & (k >= 3) & (t <= 1)                                   # the smaller spots between them, on the flank
    col[low] = blend(dark, flat(F, straw), 0.12)[low]
    col[(z == BELLY) & (k == 1) & (F.f != "down")] = blend(pale, brown, 0.45)
    col[(f > .84) & (k < 2) & (z != BELLY)] = black                           # the tail is ringed
    col[(f > .84) & (k == 2) & (z <= RISER)] = grain(flat(F, straw), F, s, z, t)[(f > .84) & (k == 2) & (z <= RISER)]
    return col


def gartersnake(F, m):
    black, dark, yellow, cream, red = C(40, 40, 36), C(58, 60, 50), C(228, 212, 124), C(196, 198, 158), C(194, 84, 44)
    if F.b.part == "tongue":
        return flat(F, C(158, 34, 34))
    if F.b.part in HEAD:
        return headpaint(F, C(116, 84, 56), C(138, 100, 64), C(216, 206, 156), iris=(206, 160, 80))
    s, z, t = coords(F)
    col = grain(flat(F, dark), F, s, z, t, 0.08)
    col[(z == TOP) & (t == 0)] = yellow                                       # one stripe down the spine, one low on each side
    fleck = (s % 4 < 2) & (z == LEDGE)
    col[fleck] = grain(flat(F, red), F, s, z, t, 0.06)[fleck]                 # the coast form's red flecks between them
    col[(s % 4 >= 2) & (z == SIDE) & (t == 0)] = black
    col[z == BELLY] = grain(flat(F, cream), F, s, z, t, 0.03)[z == BELLY]
    line = (t == 1) & (z >= SIDE) & (F.f != "down")
    col[line] = grain(flat(F, yellow), F, s, z, t, 0.03)[line]
    return col


def kingsnake_california(F, m):
    dark, cream = C(62, 46, 38), C(230, 220, 190)
    if F.b.part == "tongue":
        return flat(F, C(120, 40, 40))
    if F.b.part in HEAD:
        col = headpaint(F, dark, dark, cream, iris=(150, 110, 70))
        if F.b.part == "snout":                                               # the pale plates of the nose and lip
            if F.f == "up":
                col[F.ix == 0] = cream
            if F.f in ("north", "south"):
                col[(F.iy > 0) | (F.ix == 0)] = cream
            if F.f == "west":
                col[:] = cream
        if F.b.part == "head" and F.f == "up":
            col[F.ix == F.nx - 1] = cream
        return col
    s, z, t = coords(F)
    k = (s - 1) % 6
    pale = (k < 2) | ((k == 2) & (z == BELLY)) | ((k == 5) & (z == BELLY))    # the bands widen at the belly
    return grain(np.where(pale[:, None], flat(F, cream), flat(F, dark)), F, s, z, t, 0.045)


def kingsnake_mountain(F, m):
    red, black, white = C(186, 62, 40), C(38, 32, 32), C(230, 221, 196)
    if F.b.part == "tongue":
        return flat(F, C(150, 40, 40))
    if F.b.part in HEAD:
        col = headpaint(F, black, black, black, iris=(110, 76, 56))
        if F.b.part == "head":
            col[F.ix >= F.nx - 2] = white                                     # the first white ring, behind the eyes
        return col
    s, z, t = coords(F)
    k = (s - m.neck0) % 8                                                     # black 1, red 4, black 1, white 2
    ring = (k == 0) | (k == 5)
    col = np.where((k >= 6)[:, None], flat(F, white), np.where(ring[:, None], flat(F, black), flat(F, red)))
    col[z == BELLY] = blend(col, flat(F, white), 0.25)[z == BELLY]
    return grain(col, F, s, z, t, 0.05)


def rosyboa(F, m):
    grey, pale, rust = C(186, 176, 156), C(214, 206, 186), C(146, 98, 70)
    if F.b.part == "tongue":
        return flat(F, C(60, 40, 44))
    if F.b.part in HEAD:
        col = headpaint(F, blend(grey, rust, 0.2), grey, pale, bar=blend(rust, grey, 0.2), iris=(170, 130, 90))
        if F.f == "up" and F.b.part != "jowl":
            col[np.abs(2 * F.iz - (F.nz - 1)) <= 1] = rust
        return col
    s, z, t = coords(F)
    col = np.where((z == BELLY)[:, None], flat(F, pale), flat(F, grey))
    col = grain(col, F, s, z, t, 0.045)
    line = ((z == TOP) & (t == 0)) | ((z == SIDE) & (t == 1 if F.ny > 3 else t == 0))      # three clean stripes
    col[line] = grain(flat(F, rust), F, s, z, t, 0.06)[line]
    return col


PAINT = {"gophersnake": gophersnake, "gartersnake": gartersnake, "kingsnake-california": kingsnake_california,
         "kingsnake-mountain": kingsnake_mountain, "rosyboa": rosyboa}
