"""Skins of the desert iguana, southern alligator lizard and common chuckwalla (make_lizards.py), pixelled by whole texel.

A trunk or tail box knows the texel along the animal where it starts (meta s0), so a mark is placed by (s, t): s texels from the
shoulder, t texels from the spine down the back slab and on down its side. Marks are few and at least two texels apart (the fence
lizard's one-on-one-off marks read as a checkerboard); the ground between them moves in short strokes of three close tones, as
vanilla's hare does.
"""
import numpy as np


def C(*rgb):
    return np.array(rgb, float)


def rnd(*k):
    """A fixed pseudo-random number 0..1 per texel from whole-number keys."""
    h = np.zeros_like(np.asarray(k[0], float)).astype(np.int64) + 1469598103
    for v in k:
        h = ((h ^ (np.asarray(v).astype(np.int64) + 7919)) * 16777619) & 0x7FFFFFFF
        h = h ^ (h >> 13)
    return ((h * 48271) % 2147483647) / 2147483647.0


def strokes(col, F, amp=0.055, length=2, seed=0):
    """The ground's hand-made unevenness: three tones in strokes `length` texels long down the body's length."""
    k = sum(ord(c) * (i + 3) for i, c in enumerate(F.b.name.rstrip("LR"))) + seed
    side = 7 if F.b.name.endswith("R") else 0
    row = F.iy * 5 + F.iz
    r = rnd((F.ix + row % length) // length, row, np.full(len(F.ix), k + side), np.full(len(F.ix), "ns we ud".find(F.f[0])))
    lvl = np.where(r < 0.28, -1.0, np.where(r > 0.74, 1.0, 0.0))
    return col * (1 + amp * lvl)[:, None]


def across(F):
    """(t, half): texels from the spine of a back slab, over its top and on down its side."""
    b = F.b
    inner = F.iz if b.meta["side"] > 0 else F.nz - 1 - F.iz
    if F.f == "up":
        return inner
    if F.f in ("north", "south"):
        return F.nz + F.iy
    return np.maximum(inner, 0) + F.iy          # the end faces, hidden but for slivers


def ring(F):
    """Texels from the middle of the top of a tail or limb box, over the edge and down the side (negative: right side)."""
    if F.f == "up":
        return np.abs(2 * F.iz - (F.nz - 1)) // 2
    if F.f == "down":
        return np.full(len(F.ix), F.nz // 2 + F.ny + 1)
    if F.f in ("north", "south"):
        return (F.nz + 1) // 2 + F.iy
    return np.abs(2 * F.iz - (F.nz - 1)) // 2 + F.iy


def foot(F, col, claw):
    """A sole (its rear corners rounded off) or a toe: one texel wide, the last texel the claw."""
    rgb = np.repeat(np.asarray(col, float)[None], len(F.ix), 0)
    on = np.ones(len(F.ix), bool)
    if F.nz == 1:
        rgb[F.ix == 0] = claw
    elif F.nz > 2:
        on = ~((F.ix == F.nx - 1) & ((F.iz == 0) | (F.iz == F.nz - 1)))
    return np.concatenate([rgb, np.where(on, 255.0, 0.0)[:, None]], 1)


def blend(a, b, t):
    t = np.asarray(t, float)
    return a * (1 - t)[..., None] + b * t[..., None] if t.ndim else a * (1 - t) + b * t


# ------------------------------------------------------------------------------------------------ desert iguana

def desertiguana(F, sex="male", baby=False):
    b, part = F.b, F.b.part
    n = len(F.ix)
    pale, cream, tan, net, dark = C(226, 212, 184), C(236, 226, 204), C(208, 186, 150), C(140, 106, 80), C(100, 75, 58)
    skin = C(236, 209, 182)                                                   # the head, a little pinker than the body
    P = lambda c: np.repeat(c[None], n, 0)
    if part == "back":
        t = across(F)
        s = F.ix + b.meta["s0"]
        # a regular net: brown with single pale spots in every other cross row, staggered from row to row; down the flank the rows between
        # go first, so that thin cross dashes are left, and it pales toward the neck and the hips
        col = strokes(P(cream), F, 0.03)
        row, spot = s % 2 == 0, (t + s // 2) % 2 == 0
        k = np.array([1.0, 1.0, 1.0, 0.85, 0.6, 0.5, 0.0])[np.clip(t, 0, 6)]                       # its strength from the spine down
        k = k * np.array([0.5, 0.8])[np.clip(s, 0, 1)] ** (s < 2) * (1 - 0.6 * np.clip((s - 13) / 7.0, 0, 1))
        brown, between = row & ~spot, ~row & (t <= 4)
        open_ = k * np.array([1.0, 0.92, 0.7, 0.42, 0.15])[np.clip(t, 0, 4)]
        col[brown] = strokes(blend(P(cream), P(blend(net, dark, 0.3)), k), F, 0.05)[brown]
        col[between] = strokes(blend(P(cream), P(blend(net, tan, 0.15)), open_), F, 0.05)[between]
        return col
    if part == "belly":
        return strokes(P(cream), F, 0.04)
    if part == "neck":
        col = strokes(P(pale), F, 0.04)
        if F.f == "up":
            col[rnd(F.ix, F.iz) < 0.25] = blend(tan, net, 0.3)
        if F.f in ("north", "south"):
            col[F.iy == F.ny - 1] = cream
        return col
    if part in ("head", "snout", "nose", "crown"):
        col = strokes(P(skin), F, 0.03)
        lip = blend(skin, cream, 0.6)
        if F.f == "up":
            col[rnd(F.ix, F.iz, np.full(n, 29)) < 0.16] = blend(tan, net, 0.35)      # a few rufous flecks
        if F.f in ("north", "south"):
            if part == "head":
                col[F.iy == 0] = cream                        # the pale lid, the eye under it, a short shade behind
                col[(F.iy == 1) & (F.ix <= 1)] = C(26, 20, 18)
                col[(F.iy == 1) & (F.ix == 2)] = blend(tan, net, 0.4)
            elif part == "snout":
                col[F.iy == F.ny - 1] = lip
        if part == "snout" and F.f == "west":
            col[(F.iy == 0) & ((F.iz == 0) | (F.iz == F.nz - 1))] = blend(skin, net, 0.22)      # the nostrils
            col[F.iy == F.ny - 1] = lip
        if part == "head" and F.f == "west":
            col[(F.iy == 1) & ((F.iz == 0) | (F.iz == F.nz - 1))] = blend(tan, net, 0.8)     # the eye's socket, beside the snout
        return col
    if part == "tailback":
        s, t = F.ix + b.meta["s0"], across(F)
        col = strokes(P(blend(pale, tan, 0.2)), F, 0.04)
        band = (s % 3 == 2) & (F.f != "west") & (t % 3 != 1)                  # narrow broken rings
        col[band] = net
        return col
    if part == "tail":
        s, r = F.ix + b.meta["s0"], ring(F)
        col = strokes(P(blend(pale, tan, 0.2)), F, 0.04)
        band = (s % 3 == 2) & ((r % 3 != 1) | (F.nz < 3))
        col[band] = net
        if F.f in ("north", "south") and F.ny >= 2:
            col[F.iy == F.ny - 1] = strokes(P(cream), F, 0.04)[F.iy == F.ny - 1]
        if F.f == "down":
            col = strokes(P(cream), F, 0.04)
        return col
    if part == "leg":
        col = strokes(P(blend(pale, tan, 0.35)), F, 0.05, 1)
        if b.name.endswith("Thigh"):
            col[(rnd(F.ix, F.iy, F.iz, np.full(n, 5)) < 0.12)] = blend(tan, net, 0.3)
        return col
    if part == "foot":
        return foot(F, C(220, 198, 162), blend(tan, net, 0.7))
    raise KeyError(part)


# ------------------------------------------------------------------------------------------------ southern alligator lizard

def alligatorlizard(F, sex="male", baby=False):
    b, part = F.b, F.b.part
    n = len(F.ix)
    ground, rust, flank = C(143, 124, 86), C(148, 98, 64), C(152, 132, 106)
    dark, white, belly, olive = C(62, 50, 39), C(206, 197, 172), C(182, 174, 146), C(134, 122, 86)
    P = lambda c: np.repeat(c[None], n, 0)
    bands = lambda s, t: (s % 5 == 0)
    if part in ("back", "tailback"):
        t = across(F)
        s = F.ix + b.meta["s0"]
        if baby:                                                            # the hatchling: a plain pale back over dark sides
            col = strokes(np.where((t >= F.nz)[:, None], P(blend(dark, ground, 0.25)), P(C(182, 146, 104))), F, 0.05)
            col[(t == F.nz) & (s % 4 == 1)] = blend(white, ground, 0.4)
            return col
        # olive back, rust between the bands along the upper flank and in broken patches on the spine; the bands dark, their
        # flank bars with a white scale behind every other one
        k = s % 5
        col = np.where(((t == 2) | (t == 3) | ((t == 0) & (s % 10 < 5)))[:, None], P(rust), np.where((t >= 4)[:, None], P(flank), P(ground)))
        col = strokes(col, F, 0.07)
        col[(k == 0) & (t != 2)] = dark
        col[(k == 0) & (t == 2)] = blend(dark, rust, 0.5)
        col[(k == 1) & ((t == 1) | (t == 3) | (t == 5))] = white
        low = F.nz + F.ny - 1
        if F.nz > 3:                                                         # the wide middle hangs over its belly box: the belly's row
            col[t == low] = strokes(P(belly), F, 0.05)[t == low]             # is painted on its lower edge
            low -= 1
        col[t == low] *= 0.72                                                # the lateral fold: a shaded crease over the belly
        return col
    if part == "belly":
        col = strokes(P(belly), F, 0.05)
        s = F.ix + b.meta["s0"]
        if F.f in ("north", "south"):
            col[(s % 5 == 1) & (F.iy <= F.ny - 2)] = blend(belly, dark, 0.35)
        return col
    if part == "neck":
        col = strokes(P(ground), F, 0.07)
        if F.f in ("north", "south"):
            col[F.iy == F.ny - 1] = belly
            col[(F.ix == 1) & (F.iy < 2)] = dark
        if F.f == "down":
            col = strokes(P(belly), F, 0.05)
        return col
    if part in ("head", "snout"):
        col = strokes(P(olive), F, 0.07)
        if F.f == "up":
            r = rnd(F.ix, F.iz, np.full(n, 3 if part == "head" else 4))
            col[r < 0.2] = blend(olive, dark, 0.45)
        if F.f == "down":
            col = strokes(P(belly), F, 0.05)
        if F.f in ("north", "south"):
            col[F.iy == F.ny - 1] = belly
            if part == "head":
                col[(F.iy == 1) & (F.ix >= 2)] = blend(olive, dark, 0.5)
                col[(F.iy == 2) & (F.ix >= 3)] = blend(olive, dark, 0.25)
                col[(F.iy == 1) & (F.ix == 1)] = C(206, 176, 84)
                col[(F.iy == 1) & (F.ix == 0)] = C(36, 28, 22)
            else:
                col[(F.iy == F.ny - 2) & (F.ix % 2 == 0)] = blend(olive, dark, 0.3)
        if part == "snout" and F.f == "west":
            col[F.iy == F.ny - 1] = belly
        return col
    if part == "tail":
        s = F.ix + b.meta["s0"]
        if baby:
            return strokes(P(C(178, 138, 96)) if F.f == "up" else P(belly) if F.f == "down" else P(blend(dark, ground, 0.35)), F, 0.05)
        col = strokes(P(blend(ground, rust, 0.25)), F, 0.07)
        k = s % 5
        col[k == 0] = blend(dark, ground, 0.12 * b.meta["seg"])
        if F.f in ("north", "south"):
            col[(k == 1) & (F.iy == 0) & (F.ny > 1)] = blend(white, ground, 0.12 * b.meta["seg"])
            if F.ny > 1:
                col[F.iy == F.ny - 1] = blend(belly, ground, 0.35)
        if F.f == "down":
            col = strokes(P(belly), F, 0.05)
        return col
    if part == "leg":
        col = strokes(P(blend(ground, rust, 0.9) if b.name.startswith("Hind") else blend(ground, olive, 0.5)), F, 0.08, 1)
        col[(rnd(F.ix, F.iy, F.iz, np.full(n, 9)) < 0.14)] = blend(dark, ground, 0.3)
        return col
    if part == "foot":
        return foot(F, blend(ground, rust, 0.7) if b.name.startswith("Hind") else blend(ground, belly, 0.35), dark)
    raise KeyError(part)


# ------------------------------------------------------------------------------------------------ common chuckwalla

def chuckwalla(F, sex="male", baby=False):
    b, part = F.b, F.b.part
    n = len(F.ix)
    male = sex == "male" and not baby
    black, soot = C(52, 47, 45), C(74, 66, 61)
    tband = soot if baby else blend(C(92, 80, 68), C(196, 176, 136), 0.22)
    rusty, brick, sand = C(152, 100, 74), C(118, 76, 58), C(182, 142, 110)
    grey, dgrey, buff = C(140, 124, 104), C(92, 80, 68), C(180, 162, 132)
    straw = C(196, 176, 136)
    P = lambda c: np.repeat(c[None], n, 0)
    if part in ("back", "fold", "tailback"):
        s = F.ix + b.meta["s0"]
        t = across(F) + (b.meta.get("t0", 0) if part == "fold" else 0)
        if part == "tailback":
            s = s + 21
        if male:
            # black from the shoulders forward, breaking up into the rust-red back; the tail straw
            col = np.where((t >= 5)[:, None], P(brick), P(rusty))
            col[rnd(s // 2, t, np.full(n, 11 + b.meta["side"])) > 0.8] = sand
            edge = 4 + np.round(rnd(t, np.full(n, 3)) * 2)
            col[s < edge] = soot
            col[s < edge - 3] = black
            # the slack skin's wrinkles: broken dark ripples across the back, closer behind the shoulders
            col[(s >= edge) & (((s + (t // 3)) % 4) == 0) & (rnd(s, t // 3, np.full(n, 21 + b.meta["side"])) < 0.72)] = blend(brick, soot, 0.7)
            if part == "tailback":
                col = np.where((s < 25)[:, None], blend(rusty, straw, 0.5)[None], P(straw))
        else:
            col = np.where((t >= 5)[:, None], P(blend(grey, dgrey, 0.4)), P(grey))
            k = (s + (t >= 3) * 1 - (t >= 6) * 1) % 6
            col[(k < 2)] = dgrey if not baby else soot
            col[(k == 2) & (t % 3 == 1)] = buff
            if part == "tailback":
                col = np.where((s % 6 < 2)[:, None], P(tband), P(straw))
        return strokes(col, F, 0.08)
    if part == "belly":
        if b.name.startswith("tail"):
            return strokes(P(blend(straw, grey, 0.3)), F, 0.05)
        return strokes(P(blend(brick, soot, 0.4) if male else blend(grey, buff, 0.4)), F, 0.05)
    if part in ("neck", "neckfold", "head", "snout"):
        base = black if male else blend(grey, dgrey, 0.25)
        hi = soot if male else grey
        col = strokes(P(base), F, 0.09)
        col[rnd(F.ix // 2, F.iy, F.iz, np.full(n, len(b.name))) > 0.78] = hi
        if male:                                                             # the charcoal head's pale scales
            col[rnd(F.ix, F.iy, F.iz, np.full(n, 31 + len(b.name))) > 0.92] = C(112, 100, 90)
        if part == "neckfold":
            col[F.iy == 0] = hi
        if part == "head" and F.f in ("north", "south"):
            col[(F.iy == 1) & (F.ix == 1)] = C(20, 16, 14)
            col[(F.iy == 1) & (F.ix == 2)] = C(120, 84, 56) if male else C(122, 88, 58)
            col[(F.iy == 0) & (F.ix <= 2)] = hi if male else buff
            col[F.iy == F.ny - 1] = hi if male else buff
        if part == "snout" and F.f in ("north", "south", "west"):
            col[F.iy == F.ny - 1] = hi if male else buff
        return col
    if part == "tail":
        s = F.ix + b.meta["s0"] + 21
        if male:
            col = strokes(P(straw), F, 0.08)
            col[rnd(s // 2, F.iy, F.iz, np.full(n, 4)) > 0.85] = blend(straw, rusty, 0.4)
        else:
            col = strokes(np.where((s % 6 < 2)[:, None], P(tband), P(straw)), F, 0.07)
        if F.f == "down":
            col = strokes(P(blend(straw, grey, 0.3)), F, 0.05)
        return col
    if part in ("leg", "foot"):
        front = b.name.startswith("Front")
        if male:
            base = black if front else blend(soot, brick, 0.45)
        else:
            base = blend(grey, dgrey, 0.3)
        if part == "foot":
            return foot(F, blend(base, buff, 0.18), blend(base, C(20, 16, 14), 0.5))
        col = strokes(P(base), F, 0.09, 1)
        col[rnd(F.ix, F.iy, F.iz, np.full(n, 8)) > 0.8] = soot if male and front else blend(base, buff, 0.35)
        return col
    raise KeyError(part)
