"""Fisher, Pacific marten and wolverine, rebuilt the vanilla way (fauna rework 2026-12-21, docs/reviews/graphics/weasels-f3.md): shapes,
skins and animations, adults and kits. Built with make_badger_lib.py (the round-2 badger and ringtail, 4.5): every part has its joint and
angles in model space; tilted trunk masses, shoulder and thigh slabs, legs in three parts, angled head pieces, ragged fur planes.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_mustelids.py         writes these shapes and skins (calls build() here),
                                                                                 the entities, creature items and lang
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_mustelids_f3.py      only the shapes and skins

Model units; the animal faces -x, its left side is +z, the ground is y = 0. Client sizes: make_mustelids.py SIZE x RENDER below.
"""
import math
import os
from pathlib import Path

import numpy as np

import make_badger_lib as L
from make_badger_lib import WC, mirror, part, ramp, smooth, strokes, rot

SHAPES = WC / "shapes/entity/animal/mustelid"
TEX = WC / "textures/entity/animal/mustelid"
if os.environ.get("WEASELS_OUT"):          # a scratch folder for offline work while rig runs build the shared tree
    SHAPES = TEX = Path(os.environ["WEASELS_OUT"])
REF = "realworldassets:entity/animal/mustelid"
# the model is drawn this many times larger than life and the entity's client size divided by it (more texels on a small animal)
RENDER = {"fisher": 0.72, "marten": 0.55, "wolverine": 0.8}


# ---------------------------------------------------------------- shape helpers

def leg(side_name, parent, top, segs, foot, z):
    """A leg hanging from `top` (x, y) at depth z: segs = [(name, (sx, length, sz), rz, rx)] each hanging from the end of the one before
    (rz + swings its lower end back), foot = (name, (fx, fy, fz), heel) a flat box under the last joint reaching `heel` behind it."""
    out = []
    p = np.array([top[0], top[1], z], float)
    par = parent
    for name, (sx, ln, sz), rz, rx in segs:
        q = part(f"L {name}", par, tuple(p), (sx, ln, sz), (-sx / 2, -ln + 0.15, -sz / 2), (rx, 0, rz))
        out.append(q)
        p = p + rot(rx, 0, rz) @ np.array([0, -(ln - 0.15 - sx * 0.18), 0])
        par = f"L {name}"
    name, (fx, fy, fz), heel = foot
    out.append(part(f"L {name}", par, (p[0], fy * 0.85, p[2]), (fx, fy, fz), (-(fx - heel), -fy * 0.85, -fz / 2), (0, 0, 0)))
    return out


def tailchain(P, parent, start, pieces, kit_k=1.0, fur=1.0, prefix="tail"):
    """pieces [(length, thickness, angle)] from the root; each with two crossed fur planes (up-down and side to side) a little wider."""
    x, y = start
    par = parent
    for i, (ln, t, ang) in enumerate(pieces):
        n = prefix if i == 0 else f"{prefix} {i + 1}"
        t = round(t * 2) / 2 - 0.08 * (i % 2)
        P.append(part(n, par, (x, y, 8), (ln, t, t), (-0.2, -t / 2, -t / 2), (0, 0, ang)))
        if fur:
            f = round((t + fur) * 2) / 2
            o = 0.03 + 0.05 * i
            P.append(part(f"{prefix} fur {i + 1}a", n, (x, y, 8), (ln + 0.2, 0, f), (-0.1, o, -f / 2), (0, 0, ang), faces=["up"]))
            P.append(part(f"{prefix} fur {i + 1}b", n, (x, y, 8), (ln + 0.2, f, 0), (-0.1, -f / 2, o), (0, 0, ang), faces=["north"]))
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x, y, par = x + (ln - 0.4) * c, y + (ln - 0.4) * s, n


# ---------------------------------------------------------------- species

def spec(sp, kit):
    """Proportions, model units (marten drawn 1/0.6 of life). The kit has its own: bigger head, shorter trunk, muzzle, legs and tail."""
    if sp == "fisher":
        S = dict(chest=(4.6, 2.8, 3.4), ch_r=11, abd=(5.2, 2.9, 3.6), ab_r=-9, rump=(2.6, 2.6, 3.2), ru_r=-26, sh=5.0,
                 neck=(2.4, 2.3, 2.5), ne_r=-24, skull=(2.8, 2.5, 3.1), sk_r=2, muz=(1.3, 1.3, 1.8), mu_r=8, ear=(1.5, 1.0, 1.5), ear_r=(12, 6, 0), ear_sink=0.75, ear_tip=(1.0, 0.5, 'in'),
                 fleg=(1.9, 2.2, 1.4), fshin=(1.2, 1.7, 1.1), ffoot=(1.9, 0.6, 1.4), hleg=(2.6, 2.4, 1.5), hshin=(1.1, 1.8, 1.0), hfoot=(2.4, 0.6, 1.4),
                 tail=[(3.0, 1.7, -24), (3.0, 1.9, -14), (2.8, 1.6, -6)], tfur=1.0, fringe=1.2)
    elif sp == "marten":
        S = dict(chest=(4.2, 2.8, 3.1), ch_r=11, abd=(4.6, 2.9, 3.2), ab_r=-9, rump=(2.2, 2.5, 2.9), ru_r=-26, sh=5.4,
                 neck=(2.4, 2.2, 2.3), ne_r=-24, skull=(3.0, 2.7, 3.3), sk_r=2, muz=(1.5, 1.2, 1.5), mu_r=12, ear=(1.0, 1.0, 1.0), ear_r=(0, 4, 0), ear_sink=0.5, ear_tip=(0.5, 0.5, 'in'), ear_in=0.3,
                 fleg=(1.8, 2.4, 1.3), fshin=(1.0, 2.0, 0.9), ffoot=(1.8, 0.5, 1.3), hleg=(2.5, 2.6, 1.4), hshin=(1.0, 2.1, 0.9), hfoot=(2.3, 0.5, 1.3),
                 tail=[(2.7, 1.6, -28), (2.7, 1.9, -16), (2.7, 1.7, -6)], tfur=1.1, fringe=0.0)
    else:  # wolverine
        S = dict(chest=(4.6, 4.2, 5.6), ch_r=6, abd=(4.4, 4.4, 6.0), ab_r=-10, rump=(2.6, 3.8, 5.4), ru_r=-30, sh=6.8,
                 neck=(2.2, 3.2, 4.2), ne_r=-8, skull=(3.0, 3.2, 4.4), sk_r=0, muz=(1.6, 1.8, 3.5), mu_r=10, ear=(1.5, 1.0, 1.5), ear_r=(16, 6, 0), ear_sink=0.75, ear_tip=(0.5, 0.5, 'in'),
                 fleg=(2.6, 3.0, 2.0), fshin=(1.8, 2.0, 1.6), ffoot=(2.6, 0.8, 2.2), hleg=(3.2, 3.2, 2.1), hshin=(1.7, 2.1, 1.6), hfoot=(3.0, 0.8, 2.2),
                 tail=[(2.6, 2.0, -16), (2.8, 2.2, -6)], tfur=1.2, fringe=2.2)
    S["kit"] = kit
    # chamfers (f3-5): (across, down) of each cut. Top: about half the skull's half-width at ~35 deg; bottom (the cheeks) light
    S["cut_top"], S["cut_bot"] = {"fisher": ((0.75, 0.5), (0.5, 0.5)), "marten": ((0.75, 0.5), (0.5, 0.5)),
                                  "wolverine": ((1.0, 0.75), (0.5, 0.5))}[sp]
    S["cut_muz"] = (0.5, 0.5) if sp != "marten" else (0.5, 0.25)
    if kit:
        k = {"chest": (0.85, 0.9, 0.9), "abd": (0.7, 0.9, 0.9), "rump": (0.8, 0.9, 0.9)}
        for n, f in k.items():
            S[n] = tuple(a * b for a, b in zip(S[n], f))
        S["skull"] = tuple(a * 1.12 for a in S["skull"])
        S["muz"] = (S["muz"][0] * 0.7, S["muz"][1] * 0.95, S["muz"][2] * 1.2)
        S["ear"] = (S["ear"][0], S["ear"][1], S["ear"][2] + 0.5)          # a texel wider each side: a little larger for the head
        S["neck"] = (S["neck"][0] * 0.7, S["neck"][1], S["neck"][2])
        for n in ("fleg", "hleg", "fshin", "hshin"):
            S[n] = (S[n][0] * 1.05, S[n][1] * 0.82, S[n][2] * 1.05)
        S["sh"] = S["sh"] * 0.85
        S["tail"] = [(a * 0.6, b * 0.9, c) for a, b, c in S["tail"]]
        S["fringe"] *= 0.5
        # rounder: bigger cuts on the kit's bigger skull
        S["cut_top"] = {"fisher": (1.0, 0.75), "marten": (1.0, 0.75), "wolverine": (1.25, 0.75)}[sp]
    return S


def parts(sp, kit=False):
    S = spec(sp, kit)
    P = []
    a = P.append
    cl, chh, cw = S["chest"]
    al, ah, aw = S["abd"]
    rl, rh, rw = S["rump"]
    sh = S["sh"]                                      # top of the withers
    # trunk: chest, abdomen and rump tilted against each other; the back arches up over the loin and falls to the tail
    cy = sh - chh / 2
    a(part("body", None, (6.0, cy, 8), (cl, chh, cw), (-cl / 2, -chh / 2, -cw / 2), (0, 0, S["ch_r"])))
    M = rot(0, 0, S["ch_r"])
    j = np.array([6.0, cy, 8]) + M @ np.array([cl / 2 - 0.5, 0.15, 0])
    a(part("abdomen", "body", tuple(j), (al, ah, aw), (-0.2, -ah / 2, -aw / 2), (0, 0, S["ab_r"])))
    M2 = rot(0, 0, S["ab_r"])
    j2 = j + M2 @ np.array([al - 0.7, 0.1, 0])
    a(part("rump", "abdomen", tuple(j2), (rl, rh, rw), (-0.3, -rh / 2 - 0.05, -rw / 2), (0, 0, S["ru_r"])))
    M3 = rot(0, 0, S["ru_r"])
    tail_root = j2 + M3 @ np.array([rl - 0.6, rh * 0.22, 0])
    # neck and head: the neck rises forward out of the chest; skull, then the muzzle tilted down, nose, jaw, ears as thin slabs
    nl, nh, nw = S["neck"]
    nj = np.array([6.0, cy, 8]) + M @ np.array([-cl / 2 + 1.0, 0.35, 0])
    nr = S["ne_r"]
    a(part("neck", "body", tuple(nj), (nl, nh, nw), (-nl, -nh / 2, -nw / 2), (0, 0, nr)))
    hj = nj + rot(0, 0, nr) @ np.array([-nl + 0.6, 0.25, 0])
    kl, kh, kw = S["skull"]
    hr = S["sk_r"]
    # f3-5: the skull's top long edges cut ~35 deg (half the half-width), its lower cheek edges lightly; the kit's cuts bigger
    ct, cb = S["cut_top"], S["cut_bot"]
    octagon(P, "head", "neck", tuple(hj), hr, (kl, kh, kw), (-kl + 0.6, -kh / 2, -kw / 2), ct[0], ct[1], cb[0], cb[1], pre="hd")
    H = rot(0, 0, hr)
    ml, mh, mw = S["muz"]
    mj = hj + H @ np.array([-kl + 0.6 + 0.15, -kh / 2 + mh * 0.62, 0])
    mr = hr + S["mu_r"] * 0.6
    mc = S["cut_muz"]                                  # the muzzle's top edges cut lightly: it tapers into the nose
    octagon(P, "mouth", "head", tuple(mj), mr, (ml + 0.15, mh, mw), (-ml, -mh * 0.62, -mw / 2), mc[0], mc[1], pre="mz")
    MM = rot(0, 0, mr)
    nose = mj + MM @ np.array([-ml - 0.05, mh * 0.38 - 0.25, 0])
    nzw = min(1.0, mw * 0.5) if sp != "wolverine" else 1.5            # the wolverine's broad black nose (f3-w1)
    a(part("nose", "mouth", tuple(nose), (0.5, 0.5, nzw), (-0.3, -0.25, -nzw / 2), (0, 0, mr)))
    jj = mj + MM @ np.array([-0.05, -mh * 0.62 + 0.05, 0])
    a(part("jaw", "mouth", tuple(jj), (ml - 0.1, 0.5, mw - 0.4), (-ml + 0.15, -0.45, -(mw - 0.4) / 2), (0, 0, mr - 4)))
    # ears (f3-4): a short thick lobe set into the skull's upper rear corner (sunk, not standing on top), tilted out, its top rounded
    # by a narrower tip box: a corner step on the outer side (fisher, wolverine) or both (marten). No thin plates, no stalks.
    el, eh, ew = S["ear"]
    ej = hj + H @ np.array([-0.35, kh / 2 - S["ear_sink"], kw / 2 - ew / 2 + 0.15 - S.get("ear_in", 0.0)])   # the marten's on the skull
    ear = part("L ear", "head", tuple(ej), (el, eh, ew), (-el / 2, 0, -ew / 2), S["ear_r"])
    tw, th, align = S["ear_tip"]
    tz = -ew / 2 if align == "in" else -tw / 2
    td = el if S.get("ear_in") else el - 0.5          # the marten's small ear: no step behind (it read as a spike from the side)
    tip = part("L ear tip", "L ear", tuple(ej), (td, th, tw), (-el / 2, eh, tz), S["ear_r"])    # front-aligned: a step behind too
    P += [ear, mirror(ear), tip, mirror(tip)]
    # cheek ruff: a ragged plane flared back from the skull's lower side
    cj = hj + H @ np.array([-0.4, -kh / 2 + 0.3, kw / 2 - 0.1])
    if sp == "wolverine":
        ch = part("L cheek", "head", tuple(cj), (0, kh * 0.75, kl * 0.45), (0, -kh * 0.15, 0), (0, 52, hr), faces=["west"])
        P += [ch, mirror(ch)]
    # tail
    tailchain(P, "rump", (tail_root[0], tail_root[1]), S["tail"], fur=S["tfur"])
    # legs: shoulder and thigh slabs proud of the trunk, thin shins, flat feet
    fl, fs, ff = S["fleg"], S["fshin"], S["ffoot"]
    hl, hs, hf = S["hleg"], S["hshin"], S["hfoot"]
    zf = cw / 2 - fl[2] / 2 + 0.35
    zh = rw / 2 - hl[2] / 2 + 0.45
    ftop = np.array([6.0, cy, 8]) + M @ np.array([-cl / 2 + fl[0] / 2 + 0.3, chh * 0.22, 0])
    # the lengths are fitted so the paws stand on y = 0
    def fit(top_y, segs, fy, angs):
        drop = sum((ln - 0.15 - sx * 0.18) * math.cos(math.radians(r)) for (sx, ln, _), r in zip(segs, angs))
        return top_y - fy * 0.85 - drop
    fa = (18, -22)
    err = fit(ftop[1], [fl, fs], ff[1], fa)
    e = err / (0.55 * math.cos(math.radians(fa[0])) + 0.45 * math.cos(math.radians(fa[1])))
    fl2 = (fl[0], fl[1] + e * 0.55, fl[2])
    fs2 = (fs[0], fs[1] + e * 0.45, fs[2])
    legs_ = leg("L", "body", ftop[:2], [("front leg", fl2, fa[0], -4), ("front shin", fs2, fa[1], 0)], ("front feet", ff, 0.55), 8 + zf)
    htop = j2 + M3 @ np.array([0.7, rh * 0.15, 0])
    ha = (-26, 30)
    err = fit(htop[1], [hl, hs], hf[1], ha)
    e = err / (0.5 * math.cos(math.radians(ha[0])) + 0.5 * math.cos(math.radians(ha[1])))
    hl2 = (hl[0], hl[1] + e * 0.5, hl[2])
    hs2 = (hs[0], hs[1] + e * 0.5, hs[2])
    legs_ += leg("L", "rump", htop[:2], [("back leg", hl2, ha[0], -3), ("back shin", hs2, ha[1], 0)], ("back feet", hf, 0.6), 8 + zh)
    for q in legs_:
        P += [q, mirror(q)]
    # flank fur: a ragged plane along the lower flank (shaggy species), flared out
    if S["fringe"] > 0:
        fr = S["fringe"]
        f1 = part("L fringe front", "body", tuple(np.array([6.0, cy, 8 + cw / 2 - 0.08]) + M @ np.array([0, -chh / 2 + 0.6, 0])),
                  (cl - 0.4, fr, 0), (-(cl - 0.4) / 2, -fr, 0), (-12, 0, S["ch_r"]), faces=["south"])
        f2 = part("L fringe back", "abdomen", tuple(j + M2 @ np.array([al / 2, -ah / 2 + 0.6, aw / 2 - 0.08])),
                  (al - 0.2, fr, 0), (-(al - 0.2) / 2, -fr, 0), (-12, 0, S["ab_r"]), faces=["south"])
        P += [f1, mirror(f1), f2, mirror(f2)]
    return P, S


# ---------------------------------------------------------------- skins

def octagon(P, name, parent, pivot, rz, size, off, at, vt, ab=0.0, vb=0.0, pre="hd", t=0.5, over=0.125):
    """A box with its long (front-to-back) edges cut, the rolled-slab chamfer of make_pinniped3.py: `name` keeps the full width between
    the cuts (its bottom raised by vb), a narrower box on top (and under it), and the four edges cut by slabs rolled to the cut's angle,
    reaching `over` into their neighbours so no slit shows. pivot/off/size as part(); rz the box's angle. The added boxes are named
    pre+T/B/TL/TR/BL/BR (as pinniped3's seg<k>TL)."""
    l, h, w = size
    ox, oy, oz = off
    Rz = rot(0, 0, rz)
    pv = np.array(pivot, float)
    P.append(part(name, parent, tuple(pv), (l, h - vt - vb, w), (ox, oy + vb, oz), (0, 0, rz)))
    ends = ["west", "east"]
    if vt > 0:
        P.append(part(pre + "T", name, tuple(pv), (l, vt, w - 2 * at), (ox, oy + h - vt, oz + at), (0, 0, rz), faces=["up"] + ends))
    if vb > 0:
        P.append(part(pre + "B", name, tuple(pv), (l, vb, w - 2 * ab), (ox, oy, oz + ab), (0, 0, rz), faces=["down"] + ends))
    yc, zc, hw = oy + h / 2, oz + w / 2, w / 2
    for tag, a_, v_, sgn in (("T", at, vt, 1), ("B", ab, vb, -1)):
        if a_ <= 0 or v_ <= 0:
            continue
        ang = math.degrees(math.atan2(v_, a_))
        Lc = math.hypot(a_, v_) + 2 * over
        my, mz = yc + sgn * (h / 2 - v_ / 2), zc + (hw - a_ / 2)
        ny, nz = sgn * math.cos(math.radians(ang)), math.sin(math.radians(ang))
        c = np.array([ox + l / 2, my - ny * t / 2, mz - nz * t / 2])
        r = tuple(round(float(v), 3) for v in L.euler(Rz @ rot(sgn * ang, 0, 0)))
        q = part(pre + tag + "L", name, tuple(pv + Rz @ c), (l - 0.04, t, Lc), (-(l - 0.04) / 2, -t / 2, -Lc / 2), r,
                 faces=["up" if sgn > 0 else "down"] + ends)
        q2 = mirror(q)
        q2["name"] = pre + tag + "R"
        P += [q, q2]


def ragged(t, depth, rng):
    w, h = t["w"], t["h"]
    al = np.full((h, w), 255.0)
    c = rng.integers(0, depth + 1)
    for i in range(w):
        c = max(0, min(depth, c + rng.choice([-2, -1, 1, 2, 1])))
        if c:
            al[h - c:, i] = 0
    return al


PAL = {
    "fisher": dict(
        coat=[(30, 22, 18), (42, 31, 24), (56, 42, 32), (72, 55, 41), (90, 69, 51), (108, 84, 62)],              # chocolate brown
        griz=[(58, 48, 38), (82, 69, 54), (108, 93, 74), (136, 119, 96), (164, 146, 119), (190, 173, 145)],     # hoary head and shoulders
        dark=[(16, 13, 12), (21, 17, 15), (27, 21, 18), (33, 26, 21), (40, 32, 26), (48, 38, 30)],
        pale=[(150, 132, 108), (178, 160, 134), (204, 190, 166)]),
    "marten": dict(
        coat=[(70, 38, 20), (94, 52, 27), (120, 68, 34), (146, 86, 43), (170, 104, 54), (192, 124, 68)],        # rufous brown
        griz=[(104, 82, 58), (130, 106, 78), (156, 130, 98), (180, 155, 120), (202, 180, 145), (220, 202, 170)],  # pale buff-grey head
        dark=[(26, 18, 14), (36, 25, 18), (48, 33, 23), (62, 43, 29)],
        pale=[(222, 168, 92), (236, 190, 118), (244, 210, 148), (250, 228, 184)]),                               # the orange-cream bib
    "wolverine": dict(
        coat=[(30, 23, 19), (42, 32, 25), (56, 43, 33), (72, 55, 41), (90, 69, 51), (110, 86, 63)],             # dark brown
        griz=[(126, 96, 64), (150, 118, 80), (172, 139, 98), (192, 160, 118), (210, 182, 140), (226, 202, 164)],  # the buff side band and brow
        dark=[(20, 16, 14), (27, 21, 18), (35, 28, 23), (45, 35, 28)],
        pale=[(170, 140, 100), (196, 168, 126), (218, 196, 156)]),
}


def painter(rig, sp, S, seed):
    Mx = rig.matrices()
    Hi = np.linalg.inv(Mx["head"])
    hsz = np.array(S["skull"], float)                   # the whole skull (the "head" box is its middle band between the cuts)
    hvb = S["cut_bot"][1]
    kit = S["kit"]
    C = PAL[sp]
    root_x = rig.parts["tail"]["pivot"][0]
    sh_x = rig.parts["L front leg"]["pivot"][0]
    hip_x = rig.parts["L back leg"]["pivot"][0]
    sh = S["sh"]
    EYE = (16, 12, 11)
    KEYE = {"fisher": (58, 44, 38), "marten": (88, 66, 54), "wolverine": (34, 26, 22)}[sp]      # over 0.35 of the head's ground

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        x, y, dz = P[..., 0], P[..., 1], np.abs(P[..., 2] - 8)
        side, top = f in ("north", "south"), f == "up"
        back = 1 if f == "south" else -1
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s = strokes(w, h, rng, slant=0.6 * back if side else 0, length=(2, 5), horizontal=top or f == "down", mix=0.3,
                    kind="bear" if sp != "marten" else "raccoon")

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])
        base = n.replace("L ", "").replace("R ", "")
        slab = base.startswith(("hd", "mz"))                           # the chamfer pieces: the head's field, but no eyes
        if base.startswith("hd"):
            base = "head"
        elif base.startswith("mz"):
            base = "mouth"
        hy_rel = y / sh                                               # 0 at the ground, 1 at the withers
        trunk = base in ("body", "abdomen", "rump", "neck") or base.startswith("fringe")
        legp = any(k in base for k in ("leg", "shin", "feet"))
        tail = base.startswith("tail")
        headp = base in ("head", "mouth", "jaw", "nose", "ear", "ear tip", "cheek")

        # ---- the coat: a light top, darker flanks, a dark belly line (vanilla's form shading in the paint)
        lvl = 0.55 + 0.22 * smooth(0.55, 0.95, hy_rel) - 0.25 * smooth(0.6, 0.3, hy_rel)
        if f == "down":
            lvl = 0.12 + 0 * lvl
        if top:
            lvl = lvl + 0.08
        if sp == "fisher":
            put(True, ramp(C["coat"], lvl + 0.23 * s - 0.25 * smooth(hip_x - 1, root_x + 1, x)))
            # grizzled hoary head, neck and shoulders, the frosting thinning back along the spine and down the flank
            g = smooth(sh_x + 3.5, sh_x - 0.5, x) * (0.3 + 0.7 * smooth(0.45, 0.85, hy_rel)) + 0.45 * smooth(sh_x + 6.5, sh_x + 2.0, x) * smooth(0.82, 1.0, hy_rel)
            put((g + 0.45 * s > 0.62) & ~np.array(f == "down"), ramp(C["griz"], 0.50 + 0.22 * s + 0.15 * top))
        elif sp == "marten":
            put(True, ramp(C["coat"], lvl + 0.16 * s))
            # the head and neck paler, buff-grey
            g = smooth(sh_x + 1.0, sh_x - 1.5, x)
            put(g + 0.3 * s > 0.6, ramp(C["griz"], 0.40 + 0.18 * s + 0.1 * top))
            # the bib: orange-cream from the chin down the throat and onto the chest, seen from the side
            bib = (y < sh * 0.78 + 0.4 * s) & (x < sh_x + 0.8 + 0.5 * s)
            if base in ("neck", "body") and f != "up":
                put(bib, ramp(C["pale"], 0.45 + 0.22 * s))
        else:  # wolverine
            put(True, ramp(C["coat"], lvl * 0.95 + 0.16 * s))
            # the pale band: from the shoulder along the side, sweeping up over the hips to meet across the rump
            if trunk or tail:
                yb = sh * (0.60 + 0.16 * smooth(sh_x, hip_x + 1.5, x))                   # its centre line rises toward the rump
                band = (np.abs(y - yb) < 0.85 + 0.22 * s) & (x > sh_x - 0.3 + 0.6 * s) & side
                put(band, ramp(C["griz"], 0.50 + 0.18 * s))
                rumpband = top & (x > hip_x - 0.5 + 0.8 * s) & (x < root_x + 0.5) & (base == "rump")
                put(rumpband & (dz > 0.6 + 0.3 * s), ramp(C["griz"], 0.45 + 0.18 * s))
                saddle = top & (x > sh_x - 0.5) & (x < hip_x - 0.5 + 0.8 * s)
                put(saddle & (dz < (S["abd"][2] / 2 - 0.6) + 0.6 * s), ramp(C["coat"], 0.25 + 0.25 * s))
                # pale throat patch
                if base in ("neck", "body") and f in ("down", "west"):
                    put((dz < 0.9 + 0.5 * s) & (y < sh * 0.62), ramp(C["pale"], 0.45 + 0.4 * s))
        if base.startswith("fringe"):
            put(True, ramp(C["coat"], 0.35 + 0.45 * (1 - F[..., 1]) * 0 + 0.30 * s))
            if sp == "wolverine":
                put(F[..., 1] > 0.75, ramp(C["griz"], 0.3 + 0.3 * s))
            if sp == "fisher":
                put(F[..., 1] > 0.6, ramp(C["coat"], 0.5 + 0.3 * s))
            out[..., 3] = ragged(t, 2 if not kit else 1, rng)
        # ---- legs: coat on the shoulder and thigh with a lit front rim and a dark rear, then dark lower legs and feet
        if legp:
            dk = C["dark"]
            put(True, ramp(dk, 0.55 + 0.35 * s))
            if base in ("front leg", "back leg"):
                hi = F[..., 1] + 0.15 * s
                if sp == "marten":
                    put(hi > 0.55, ramp(C["coat"], 0.35 + 0.25 * s + 0.25 * (F[..., 0] < 0.25) - 0.25 * (F[..., 0] > 0.8)))
                elif sp == "fisher":
                    put(hi > 0.6, ramp(C["coat"], 0.45 + 0.25 * s + 0.25 * (F[..., 0] < 0.25) - 0.3 * (F[..., 0] > 0.8)))
                    if base == "front leg":
                        put((hi > 0.75) & (F[..., 0] < 0.6), ramp(C["griz"], 0.35 + 0.3 * s))
                else:
                    put(hi > 0.55, ramp(C["coat"], 0.42 + 0.25 * s + 0.3 * (F[..., 0] < 0.25) - 0.3 * (F[..., 0] > 0.8)))
                    if base == "back leg" and side:
                        yb = sh * (0.60 + 0.16 * smooth(sh_x, hip_x + 1.5, x))
                        put(np.abs(y - yb) < 0.85 + 0.22 * s, ramp(C["griz"], 0.50 + 0.18 * s))
                if f == "west":
                    put(F[..., 1] > 0.35, ramp(C["coat"], 0.7 + 0.2 * s))
            if "feet" in base:
                put(True, ramp(dk, 0.35 + 0.35 * s + 0.25 * top))
                if f == "west" or top:                     # toes: dark lines between, pale claw tips at the front edge
                    col = np.arange(w)[None, :] if f == "west" else (np.arange(h)[:, None])
                    put(np.broadcast_to(col % 2 == 1, (h, w)), ramp(dk, 0.0))
                if f == "west" and sp == "wolverine" and "front" in base:
                    put((np.arange(h)[:, None] >= h - 1) & (np.arange(w)[None, :] % 2 == 0), C["pale"][1])
        # the wolverine's pale band last: over the flank, the fur fringe and the thigh alike
        if sp == "wolverine" and side and (trunk or base in ("back leg",)):
            yb = sh * (0.60 + 0.16 * smooth(sh_x, hip_x + 1.5, x))
            band = (np.abs(y - yb) < 0.85 + 0.22 * s) & (x > sh_x - 0.3 + 0.6 * s)
            put(band, ramp(C["griz"], 0.50 + 0.18 * s))
        # ---- tail
        if tail:
            if sp == "fisher":
                put(True, ramp(C["dark"], 0.55 + 0.4 * s))
                put(x < root_x + 1.0 + s, ramp(C["coat"], 0.35 + 0.3 * s))
            elif sp == "marten":
                put(True, ramp(C["coat"], 0.32 + 0.3 * s))
                put(x > root_x + 2.5 + s, ramp(C["dark"], 0.6 + 0.35 * s))
            else:
                put(True, ramp(C["coat"], 0.45 + 0.2 * s + 0.15 * top))
                put(x < root_x + 1.0 + 0.6 * s, ramp(C["griz"], 0.4 + 0.2 * s))
                put(x > root_x + 3.6 + s, ramp(C["dark"], 0.65 + 0.3 * s))
            if "fur" in base:
                e = np.abs((F[..., 2] if f == "up" else F[..., 1]) - 0.5)
                edge = e > e.max() - 0.02
                keep = rng.random((h, w)) > 0.3
                out[..., 3] = np.where(edge & ~keep, 0, 255)
                tipcut = (F[..., 0] > 0.88) & (e > 0.25)
                last = base.endswith(f"{len(S['tail'])}a") or base.endswith(f"{len(S['tail'])}b")
                if last:
                    out[..., 3] = np.where(tipcut, 0, out[..., 3])
                if base.startswith("tail fur 1"):
                    out[..., 3] = np.where(F[..., 0] < 0.25, 0, out[..., 3])
        # ---- head
        if headp:
            q = P @ Hi[:3, :3].T + Hi[:3, 3]
            hx, hy = q[..., 0], q[..., 1] + hvb              # from the skull's front and from its underside (below the cheek cut)
            if sp == "fisher":
                # f3-7: a darker, more grizzled grey-brown face (a pale face framed the eye like a mask)
                put(True, ramp(C["griz"], 0.3 + 0.3 * s))
                put(rng.random((h, w)) < 0.3, ramp(C["coat"], 0.45 + 0.2 * s))
                put(hy + 0.4 * s < 0.9, ramp(C["coat"], 0.55 + 0.3 * s))
            elif sp == "marten":
                put(True, ramp(C["griz"], 0.55 + 0.3 * s))
                put(hy + 0.4 * s < 0.8, ramp(C["pale"], 0.55 + 0.3 * s))
            else:
                put(True, ramp(C["coat"], 0.35 + 0.18 * s))
            if base == "head":
                ey0 = math.floor(hsz[1] * (0.45 if sp == "wolverine" else 0.55) * 2) / 2
                ey1 = ey0 + 1.0                                          # 2 texels high
                if sp == "wolverine":
                    # f3-w1: a brown head, the dark mask round the eyes, and a grizzled silvery-buff brow band that is fur, not a lid: it
                    # starts on the forehead just above the eyes, runs over the crown in front of the ears and down the sides between
                    # eye and ear, every edge dithered over ~2 texels, buff mixed with brown tips; the crown behind the ears brown
                    put(True, ramp(C["coat"], 0.42 + 0.15 * s))
                    by = math.floor(hsz[1] * 0.45 * 2) / 2 + 1.0              # the eye's top
                    if side or f == "west":
                        put((hx < 2.0 + 0.3 * s) & (hy < by + 0.25), ramp(C["coat"], (0.3 if kit else 0.2) + 0.1 * s))  # the mask
                    ex_ = 2.6 if not kit else 2.9
                    lift = 0.35 if f == "west" else 0.0                         # on the forehead it comes down to the eyes
                    bv = smooth(by - 0.25 - lift, by + 0.85 - lift, hy + 0.35 * s) * smooth(ex_ + 0.6, ex_ - 0.6, hx + 0.4 * s)
                    rb = rng.random((h, w))
                    inb = rb < bv
                    put(inb, ramp(C["griz"], 0.3 + 0.25 * s + 0.15 * (bv > 0.85)))
                    put(inb & (rng.random((h, w)) < 0.22), ramp(C["coat"], 0.55 + 0.2 * s))   # brown tips: grizzled, silvery
                small = sp in ("fisher", "marten")
                up_row, lo_row = (hy > ey1 - 0.5) & (hy < ey1), (hy > ey0) & (hy < ey0 + 0.5)
                if side and small and not slab:
                    # f3-7: a small sharp eye, no surround: the adult's iris one texel wide and two high at the skull's front, its upper texel
                    # the catch-light (a lighter wet dark); the kit's a single black texel with a softer one behind it
                    if kit:
                        put((hx < 0.5) & up_row, EYE)
                        put((hx > 0.5) & (hx < 1.0) & up_row, KEYE)
                    else:
                        put((hx < 0.5) & lo_row, EYE)
                        put((hx < 0.5) & up_row, (74, 62, 56))
                if f == "west" and small and not slab:
                    ez = (dz > hsz[2] / 2 - 0.5)
                    put(ez & (up_row if kit else lo_row), KEYE if kit else (40, 32, 28))       # the eye's curve round the corner: one soft texel
                if side and not small and not slab:
                    # f3-w1: the eye reads on the dark mask by a wet highlight at its upper front and a lighter brown rim behind it.
                    # Adult: 2x2, three black and the highlight. Kit: 2x2 too (bigger on its head), one black, two soft dark, the highlight.
                    c0, c1, c2 = hx < 0.5, (hx >= 0.5) & (hx < 1.0), (hx >= 1.0) & (hx < 1.5)
                    put(c2 & (lo_row | up_row), ramp(C["coat"], 0.6))
                    if kit:
                        put(c0 & lo_row, EYE)
                        put((c1 & (lo_row | up_row)), KEYE)
                    else:
                        put((c0 & lo_row) | (c1 & (lo_row | up_row)), EYE)
                    put(c0 & up_row, (150, 132, 116))
                if f == "west" and not small and not slab:
                    ez = (dz > hsz[2] / 2 - 0.5)
                    put(ez & lo_row, KEYE if kit else EYE)
                if f == "down":
                    put(True, ramp(C["pale"] if sp != "fisher" else C["coat"], 0.4 + 0.3 * s))
            if base == "mouth":
                if sp == "wolverine":
                    # f3-w1: the muzzle a box of its own: a mid brown, its bridge lighter (it catches the light), the front darker round
                    # the nose, a one-texel buff lip line along the bottom of the sides and the front
                    put(True, ramp(C["coat"], 0.32 + 0.12 * s))
                    if top:
                        put(True, ramp(C["coat"], 0.5 + 0.15 * s))
                    if f == "west":
                        put(True, ramp(C["coat"], 0.22 + 0.1 * s))
                    if (side or f == "west") and not slab:
                        put(np.arange(h)[:, None].repeat(w, 1) == h - 1, ramp(C["griz"], 0.15 + 0.15 * s))
                elif sp == "fisher":
                    put(True, ramp(C["griz"], 0.22 + 0.15 * s))
                    if top:
                        put(True, ramp(C["griz"], 0.35 + 0.15 * s))
                    put(F[..., 1] < 0.35, ramp(C["coat"], 0.4 + 0.2 * s))
                else:
                    put(True, ramp(C["griz"], 0.6 + 0.3 * s))
                    if top:
                        put(True, ramp(C["griz"], 0.45 + 0.25 * s))
                    if side or f == "down":
                        put(F[..., 1] < 0.45, ramp(C["pale"], 0.75 + 0.2 * s))
            if base == "jaw":
                put(True, ramp(C["pale"], 0.35 + 0.3 * s) if sp != "fisher" else ramp(C["coat"], 0.5 + 0.3 * s))
            if base == "nose":
                put(True, (22, 17, 16))
                if top:
                    put(True, (54, 44, 40))
            if base in ("ear", "ear tip"):
                # head colour; the tip (the rounded top) a one-texel paler rim; one darker inner texel low on the front of the lobe
                head_col = {"fisher": ramp(C["griz"], 0.42 + 0.2 * s), "marten": ramp(C["griz"], 0.28 + 0.12 * s),
                            "wolverine": ramp(C["coat"], 0.3 + 0.15 * s)}[sp]
                rim = {"fisher": ramp(C["griz"], 0.8), "marten": ramp(C["griz"], 0.62), "wolverine": ramp(C["griz"], 0.4)}[sp]
                inner = {"fisher": ramp(C["coat"], 0.15), "marten": ramp(C["griz"], 0.2), "wolverine": ramp(C["dark"], 0.3)}[sp]
                put(True, head_col)
                if base == "ear tip" and f != "down":
                    if sp == "marten":                      # the marten's tip head-brown, cream only on its rim (its front)
                        if f == "west":
                            put(True, rim)
                    else:
                        put(True, rim)
                if base == "ear" and f == "west":
                    # the lobe's front: its lowest visible row (above the part sunk in the skull) has the dark inner texel(s) in the middle;
                    # the marten's top row is the pale rim beside the tip
                    rows, cols = np.mgrid[0:h, 0:w]
                    r_in = max(0, h - 1 - int(S["ear_sink"] * 2))
                    put((rows == r_in) & (np.abs(cols - (w - 1) / 2) < (1.0 if w >= 4 else 0.6)), inner)
                    if sp == "marten" and r_in > 0:
                        put(rows < r_in, rim)
                if base == "ear" and top:
                    put(True, rim)
            if base == "cheek":
                if sp == "wolverine":
                    put(True, ramp(C["coat"], 0.45 + 0.4 * s))
                elif sp == "marten":
                    put(True, ramp(C["pale"], 0.6 + 0.3 * s))
                else:
                    put(True, ramp(C["griz"], 0.5 + 0.4 * s))
                free = F[..., 2] if n[0] == "L" else 1 - F[..., 2]
                cut = np.array([0.5, 0, 0.34, 0, 0.5, 0.17])[np.arange(h) % 6][:, None]
                out[..., 3] = np.where(free > 1 - cut, 0, 255)
        return out
    return paint


# ---------------------------------------------------------------- build

def build(sp, age):
    kit = age == "baby"
    P, S = parts(sp, kit)
    rig = L.Rig(P)
    at = L.Atlas(rig)
    img = at.image(painter(rig, sp, S, sum(map(ord, sp + age)) * 31))
    from make_mustelids_f3anim import animations
    sh = rig.shape(at, f"{REF}/{sp}-{age}", animations(rig, sp, S))
    return rig, sh, img


def main(only=None):
    for sp in ("fisher", "marten", "wolverine"):
        for age in ("adult", "baby"):
            if only and f"{sp}-{age}" not in only and sp not in only:
                continue
            rig, sh, img = build(sp, age)
            img.save(TEX / f"{sp}-{age}.png")
            L.save(sh, SHAPES / f"{sp}-{age}.json")
            c = np.concatenate(list(rig.corners().values()))
            print(sp, age, "skin", img.size, "boxes", len(rig.order), "low", c[:, 1].min().round(2), "high", c[:, 1].max().round(2),
                  "x", c[:, 0].min().round(2), c[:, 0].max().round(2), "z", (c[:, 2] - 8).max().round(2))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
