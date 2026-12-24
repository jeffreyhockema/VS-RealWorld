"""River otter and sea otter, rebuilt the vanilla way (fauna rework 2026-12-21, docs/reviews/graphics/weasels-f3.md): shapes, skins and
animations, adults and pups, with make_badger_lib.py as the mustelids (make_mustelids_f3.py). Same files, element-independent codes:
riverotter-{adult,pup}.json, seaotter-{adult,pup}.json; skins riverotter-adult, riverotter-pup, seaotter-male, seaotter-female,
seaotter-pup; the released animation codes. The nose-to-tail lengths stay those of make_otters_entity.py MODEL_LEN (19.4, 18.14,
21.4, 20.35), so the entities' sizes are unchanged.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters.py        (calls build() here; then make_otters_entity.py as before)
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters_f3.py     only the shapes and skins

Model units; faces -x, left +z, ground y = 0.
"""
import math
import os
from pathlib import Path

import numpy as np

import make_badger_lib as L
from make_badger_lib import WC, mirror, part, ramp, smooth, strokes, rot
from make_mustelids_f3 import leg, octagon, ragged

SHAPES = WC / "shapes/entity/animal/otter"
TEX = WC / "textures/entity/animal/otter"
if os.environ.get("WEASELS_OUT"):
    SHAPES = TEX = Path(os.environ["WEASELS_OUT"])
REF = "realworldassets:entity/animal/otter"
LENGTH = {"riverotter": 19.4, "riverotterpup": 18.14, "seaotter": 21.4, "seaotterpup": 20.35}


# f3-9: the front roll of a trunk slab: (depth, drop of the top, inset of the sides)
FRONT_ROLL = {"cs": (0.75, 0.6, 0.5), "ln": (1.0, 0.75, 0.6)}


def front_roll(P, name, parent, pivot, rz, size, off, at, vt, ab, vb, af, vf, sf, pre, t=0.5, over=0.125):
    """An octagon slab (make_mustelids_f3.octagon) whose front end is rolled as well: the slab starts af back, a smaller octagon
    (the top dropped by vf, the sides in by sf) fills the front, and slabs rolled to the cut close the step over the top and the sides.
    The added boxes are pre+F* (FS the top roll, FL/FR the sides): no class names, as the long chamfers."""
    l, h, w = size
    ox, oy, oz = off
    Rz = rot(0, 0, rz)
    pv = np.array(pivot, float)
    octagon(P, name, parent, tuple(pv), rz, (l - af, h, w), (ox + af, oy, oz), at, vt, ab, vb, pre=pre, t=t, over=over)
    at2, ab2 = max(at - sf, 0.3), max(ab - sf, 0.25)
    vt2, vb2 = vt * at2 / at, vb * ab2 / ab
    octagon(P, pre + "F", name, tuple(pv), rz, (af + 0.1, h - vf, w - 2 * sf), (ox, oy, oz + sf), at2, vt2, ab2, vb2, pre=pre + "F", t=t, over=over)
    # a ring half way (pre+G*) in the back half of the roll: its edges lie on the roll, and at the four corners, where the top and side
    # rolls do not meet, it turns the corner in half steps instead of leaving the notch open
    at3, ab3 = max(at - sf / 2, 0.3), max(ab - sf / 2, 0.25)
    octagon(P, pre + "G", name, tuple(pv), rz, (af / 2 + 0.1, h - vf / 2, w - sf), (ox + af / 2, oy, oz + sf / 2), at3, vt * at3 / at, ab3, vb * ab3 / ab,
            pre=pre + "G", t=t, over=over)
    over = 0.0          # the rolls end on the edges they join: reaching past them they stood proud as a ridge
    # over the top: a slab across the back, its outer face on the cut
    L_ = math.hypot(af, vf)
    nrm = np.array([-vf, af, 0]) / L_
    c = np.array([ox + af / 2, oy + h - vf / 2, oz + w / 2]) - nrm * t / 2
    wt = w - 2 * at
    P.append(part(pre + "FS", name, tuple(pv + Rz @ c), (L_ + 2 * over, t, wt), (-(L_ + 2 * over) / 2, -t / 2, -wt / 2),
                  (0, 0, round(rz + math.degrees(math.atan2(vf, af)), 3)), faces=["up", "north", "south"]))
    # down the sides: upright slabs, the left one first (+z), then its mirror
    L_ = math.hypot(af, sf)
    nrm = np.array([-sf, 0, af]) / L_
    y0, y1 = oy + vb2, oy + h - vf - vt2
    c = np.array([ox + af / 2, (y0 + y1) / 2, oz + w - sf / 2]) - nrm * t / 2
    r = tuple(round(float(v), 3) for v in L.euler(Rz @ rot(0, -math.degrees(math.atan2(sf, af)), 0)))
    q = part(pre + "FL", name, tuple(pv + Rz @ c), (L_ + 2 * over, y1 - y0, t), (-(L_ + 2 * over) / 2, -(y1 - y0) / 2, -t / 2), r,
             faces=["south", "up", "down"])
    q2 = mirror(q)
    q2["name"] = pre + "FR"
    P += [q, q2]


def spec(kind):
    sea = kind.startswith("sea")
    pup = kind.endswith("pup")
    if not sea:
        # long, low and sleek; the back rising to the hips; a thick tail from a wide root; a flat, broad head on a thick neck
        S = dict(chest=(4.6, 2.9, 3.2), ch_r=6, abd=(4.4, 3.0, 3.4), ab_r=-6, rump=(2.6, 2.8, 3.2), ru_r=-16, sh=4.2,
                 neck=(2.4, 2.5, 3.0), ne_r=-10, skull=(2.8, 2.2, 3.4), sk_r=-2, muz=(1.3, 1.3, 2.6), mu_r=6, ear=(0.5, 0.7, 0.8),
                 fleg=(1.7, 1.6, 1.3), fshin=(1.2, 1.2, 1.1), ffoot=(2.2, 0.5, 1.6), hleg=(2.4, 1.9, 1.5), hshin=(1.2, 1.3, 1.1), hfoot=(2.8, 0.5, 1.8),
                 tail=[(3.0, 2.5, -10), (2.8, 1.8, -4), (2.6, 1.1, 0)], fa=(14, -18), ha=(-20, 24))
    else:
        # ashore: chunky but soft, the back arched highest over the loins, the chest lower and narrower, the rump sloping down
        # into a short flat tail; a small round head carried low, small fore paws and big flipper-like hind feet (f3-2)
        # f3-8: no fur planes; a fuller core with its long edges cut by rolled slabs (a sleek, rounded back); pear-shaped from above
        S = dict(chest=(4.4, 3.8, 4.4), ch_r=13, abd=(5.6, 4.4, 5.2), ab_r=4, ab_up=0.5, rump=(3.6, 4.0, 5.0), ru_r=-30, sh=5.0,
                 neck=(2.2, 2.8, 3.4), ne_r=14, skull=(3.0, 2.8, 3.4), sk_r=-6, muz=(1.0, 1.3, 2.6), mu_r=8, ear=(0.5, 0.6, 0.7),
                 fleg=(1.8, 1.6, 1.5), fshin=(1.3, 1.1, 1.2), ffoot=(1.6, 0.5, 1.4), hleg=(2.6, 2.0, 1.7), hshin=(1.4, 1.2, 1.3), hfoot=(3.8, 0.4, 2.6),
                 tail=[(3.2, 1.6, -8), (2.8, 1.2, -2)], tw=(2.8, 2.4), fa=(10, -14), ha=(-16, 24))
    S["sea"], S["pup"], S["kind"] = sea, pup, kind
    if pup:
        for n, f in {"chest": (0.85, 0.95, 0.95), "abd": (0.72, 0.95, 0.95), "rump": (0.8, 0.95, 0.95)}.items():
            S[n] = tuple(a * b for a, b in zip(S[n], f))
        kf, mf = (1.12, 1.3) if sea else (1.25, 1.45)          # the sea otter pup's head smaller under its new pelt (f3-3)
        S["skull"] = tuple(a * kf for a in S["skull"])
        S["muz"] = (S["muz"][0] * 0.8, S["muz"][1] * 1.1, S["muz"][2] * mf)
        S["ear"] = (S["ear"][0], S["ear"][1] * 1.2, S["ear"][2] * 1.2)
        S["neck"] = (S["neck"][0] * 0.75, S["neck"][1] * 1.1, S["neck"][2] * 1.1)
        S["sh"] *= 0.95
    return S


def parts(kind):
    """The model scaled as a whole so its nose-to-tail length is LENGTH[kind]."""
    P, S = _parts(kind)
    rig = L.Rig([dict(p) for p in P])
    c = np.concatenate([v for n, v in rig.corners().items() if not n.startswith(("L whiskers", "R whiskers"))])
    k = LENGTH[kind] / float(np.ptp(c[:, 0]))
    for p in P:
        p["pivot"] = (p["pivot"] - [0, 0, 8]) * k + [0, 0, 8]
        p["size"] = p["size"] * k
        p["off"] = p["off"] * k
    S["k"] = k
    S["sh"] *= k
    return P, S


def _parts(kind):
    S = spec(kind)
    sea, pup = S["sea"], S["pup"]
    P = []
    a = P.append
    cl, chh, cw = S["chest"]
    al, ah, aw = S["abd"]
    rl, rh, rw = S["rump"]
    sh = S["sh"]
    cy = sh - chh / 2
    M = rot(0, 0, S["ch_r"])
    j = np.array([6.0, cy, 8]) + M @ np.array([cl / 2 - 0.5, 0.1, 0])
    M2 = rot(0, 0, S["ab_r"])
    j2 = j + M2 @ np.array([al - 0.7, S.get("ab_up", 0), 0])
    M3 = rot(0, 0, S["ru_r"])
    boxes = [("body", None, (6.0, cy, 8), (cl, chh, cw), (-cl / 2, -chh / 2, -cw / 2), S["ch_r"], "cs"),
             ("abdomen", "body", tuple(j), (al, ah, aw), (-0.2, S.get("ab_up", 0) - ah / 2, -aw / 2), S["ab_r"], "ln"),
             ("rump", "abdomen", tuple(j2), (rl, rh, rw), (-0.3, -rh / 2, -rw / 2), S["ru_r"], "hp")]
    for nm, par, pv, sz, off, rz, pre in boxes:
        if sea:
            # the rolled-slab chamfer (make_pinniped3.py, make_mustelids_f3.octagon): the back's long edges cut ~30 deg, the belly's lighter
            at = {"cs": 0.9, "ln": 1.1, "hp": 1.1}[pre]
            if pre in FRONT_ROLL:
                # f3-9: the front edges rolled too (top and sides), so the shoulders and the loins have no flat square front
                af, vf, sf = FRONT_ROLL[pre]
                front_roll(P, nm, par, pv, rz, sz, off, at, 0.6, 0.75, 0.5, af, vf, sf, pre)
            else:
                octagon(P, nm, par, pv, rz, sz, off, at, 0.6, 0.75, 0.5, pre=pre)
        else:
            a(part(nm, par, pv, sz, off, (0, 0, rz)))
    # neck and head
    nl, nh, nw = S["neck"]
    nj = np.array([6.0, cy, 8]) + M @ np.array([-cl / 2 + 1.0, 0.2, 0])
    nr = S["ne_r"]
    a(part("neck", "body", tuple(nj), (nl, nh, nw), (-nl, -nh / 2, -nw / 2), (0, 0, nr)))
    hj = nj + rot(0, 0, nr) @ np.array([-nl + 0.6, 0.15 if not sea else 0.1, 0])
    kl, kh, kw = S["skull"]
    hr = S["sk_r"]
    a(part("head", "neck", tuple(hj), (kl, kh, kw), (-kl + 0.6, -kh / 2, -kw / 2), (0, 0, hr)))
    H = rot(0, 0, hr)
    ml, mh, mw = S["muz"]
    mj = hj + H @ np.array([-kl + 0.6 + 0.15, -kh / 2 + mh * 0.55, 0])
    mr = hr + S["mu_r"]
    a(part("mouth", "head", tuple(mj), (ml + 0.15, mh, mw), (-ml, -mh * 0.55, -mw / 2), (0, 0, mr)))
    MM = rot(0, 0, mr)
    # the nose pad sits on top of the muzzle's front edge (2 texels wide), not as a slot across its face
    nose = mj + MM @ np.array([-ml + 0.3, mh * 0.45, 0])
    nzw = 1.0
    a(part("nose", "mouth", tuple(nose), (0.6, 0.3, nzw), (-0.35, -0.2, -nzw / 2), (0, 0, mr)))
    jj = mj + MM @ np.array([-0.05, -mh * 0.55 + 0.05, 0])
    a(part("jaw", "mouth", tuple(jj), (ml - 0.2, 0.5, mw - 0.6), (-ml + 0.25, -0.45, -(mw - 0.6) / 2), (0, 0, mr - 3)))
    el, eh, ew = S["ear"]
    ej = hj + H @ np.array([0.0, kh / 2 - 0.3, kw / 2 - 0.15])
    ear = part("L ear", "head", tuple(ej), (el, eh, ew), (-el / 2, -0.2, -ew / 2), (20, 0, 0))
    P += [ear, mirror(ear)]
    if sea:
        # a round head: a narrower crown on the skull (the pale cheeks are paint: stepcheck)
        a(part("crown", "head", tuple(hj + H @ np.array([-kl + 1.2, kh / 2 - 0.15, 0])), (kl - 1.4, 0.55, kw - 1.0),
               (0, 0, -(kw - 1.0) / 2), (0, 0, hr)))
        # whiskered cheeks: the pale pads flare a little at the sides of the muzzle
        wj = mj + MM @ np.array([-ml * 0.5, -mh * 0.1, mw / 2 - 0.05])
        wk = part("L whiskers", "mouth", tuple(wj), (ml * 0.9, mh * 0.8, 0), (-ml * 0.45, -mh * 0.4, 0), (0, 0, mr), faces=["south"])
        P += [wk, mirror(wk)]
    # tail: the river otter's thick and tapering, round; the sea otter's short and flat
    tr = j2 + M3 @ np.array([rl - 0.7, rh * 0.15, 0])
    x, y, par = tr[0], tr[1], "rump"
    for i, (ln, t, ang) in enumerate(S["tail"]):
        n = "tail" if i == 0 else f"tail {i + 1}"
        ln = ln * (0.75 if pup else 1.0)
        t = round(t * 2) / 2 - 0.06 * (i % 2)
        wz = S["tw"][i] if sea else t
        a(part(n, par, (x, y, 8), (ln, t, wz), (-0.2, -t / 2, -wz / 2), (0, 0, ang)))
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x, y, par = x + (ln - 0.35) * c, y + (ln - 0.35) * s, n
    # legs
    fl, fs, ff = S["fleg"], S["fshin"], S["ffoot"]
    hl, hs, hf = S["hleg"], S["hshin"], S["hfoot"]
    zf = cw / 2 - fl[2] / 2 + 0.3
    zh = rw / 2 - hl[2] / 2 + 0.4

    def fit(top_y, segs, fy, angs, share):
        drop = sum((ln - 0.15 - sx * 0.18) * math.cos(math.radians(r)) for (sx, ln, _), r in zip(segs, angs))
        err = top_y - fy * 0.85 - drop
        e = err / sum(sh_ * math.cos(math.radians(r)) for sh_, r in zip(share, angs))
        return [(sx, ln + e * k, sz) for (sx, ln, sz), k in zip(segs, share)]
    ftop = np.array([6.0, cy, 8]) + M @ np.array([-cl / 2 + fl[0] / 2 + 0.4, -chh * 0.05, 0])
    fl2, fs2 = fit(ftop[1], [fl, fs], ff[1], S["fa"], (0.55, 0.45))
    legs_ = leg("L", "body", ftop[:2], [("front leg", fl2, S["fa"][0], -4), ("front shin", fs2, S["fa"][1], 0)], ("front feet", ff, 0.5), 8 + zf)
    htop = j2 + M3 @ np.array([0.8, -rh * 0.05, 0])
    hl2, hs2 = fit(htop[1], [hl, hs], hf[1], S["ha"], (0.5, 0.5))
    hleg = leg("L", "rump", htop[:2], [("back leg", hl2, S["ha"][0], -3), ("back shin", hs2, S["ha"][1], 0)],
               ("back feet", hf, (hf[0] - 0.8) if sea else 0.6), 8 + zh)
    if sea:
        hleg[-1]["r"] = (0, -28, 0)            # flippers reaching back from the ankle, splayed out, flat on the ground
    legs_ += hleg
    for q in legs_:
        P += [q, mirror(q)]
    return P, S


def fit_length(kind):
    """Scales the tail so the model's nose-to-tail length is make_otters_entity.py's MODEL_LEN (the entity sizes stay)."""
    P, S = parts(kind)
    rig = L.Rig(P)
    c = np.concatenate([v for n, v in rig.corners().items() if not n.startswith(("L whiskers", "R whiskers"))])
    return float(np.ptp(c[:, 0]))


# ---------------------------------------------------------------- skins

PAL = {
    "river": dict(coat=[(34, 25, 19), (46, 34, 25), (60, 45, 33), (76, 58, 43), (94, 73, 55), (114, 90, 68), (136, 110, 85)],
                  pale=[(118, 104, 86), (142, 127, 106), (166, 151, 128), (188, 175, 152), (208, 197, 176)],
                  dark=[(20, 15, 12), (28, 21, 17), (38, 29, 22), (50, 38, 29)]),
    "sea": dict(coat=[(30, 23, 19), (41, 31, 25), (54, 41, 33), (68, 52, 41), (84, 65, 51), (102, 80, 63), (122, 97, 77)],
                pale=[(128, 116, 98), (152, 140, 120), (174, 163, 143), (194, 185, 166), (212, 205, 188), (228, 223, 208)],
                dark=[(18, 14, 12), (25, 19, 16), (33, 26, 21), (44, 34, 27)]),
    "seapup": dict(coat=[(96, 76, 52), (116, 93, 65), (136, 111, 79), (156, 129, 94), (174, 148, 110), (190, 166, 128), (204, 184, 148)],
                   pale=[(170, 150, 118), (190, 172, 140), (208, 192, 162), (222, 210, 182), (234, 225, 202)],
                   dark=[(40, 31, 25), (52, 41, 32), (66, 52, 40), (80, 64, 49)]),
}
# f3-10: the sea otter's face is a grizzled warm cream-grey, not white (the pup's a soft buff)
FACE = {"sea": [(112, 100, 84), (136, 123, 104), (158, 145, 124), (176, 164, 142), (192, 181, 158), (204, 194, 171)],
        "seapup": [(150, 128, 96), (172, 151, 117), (190, 170, 136), (204, 186, 152), (216, 200, 168), (226, 212, 182)]}
EYE = (14, 11, 10)
KEYE = (52, 40, 34)
KEYE_PALE = (100, 82, 70)          # on the sea otter pup's pale face: over 0.35 of its ground


def painter(rig, S, skin, seed):
    Mx = rig.matrices()
    Hi = np.linalg.inv(Mx["head"])
    hsz = rig.parts["head"]["size"]
    sea, pup = S["sea"], S["pup"]
    C = PAL["seapup" if skin == "seaotter-pup" else ("sea" if sea else "river")]
    female = skin == "seaotter-female"
    sh = S["sh"]
    sh_x = rig.parts["L front leg"]["pivot"][0]
    root_x = rig.parts["tail"]["pivot"][0]
    cn = rig.corners()
    ab_x = float(min(v[:, 0].min() for n, v in cn.items() if n.startswith("ln"))) if sea else 0.0   # the loins' front, at rest

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        x, y, dz = P[..., 0], P[..., 1], np.abs(P[..., 2] - 8)
        side, top = f in ("north", "south"), f == "up"
        back = 1 if f == "south" else -1
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        # wet, spiky fur: short strokes leaning back
        s = strokes(w, h, rng, slant=0.8 * back if side else 0, length=(2, 4), horizontal=top or f == "down", mix=0.25, kind="bear")

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])
        base = n.replace("L ", "").replace("R ", "")
        base = {"cs": "body", "ln": "abdomen", "hp": "rump"}.get(base[:2], base) if base[:2] in ("cs", "ln", "hp") else base
        hy_rel = y / sh
        legp = any(k in base for k in ("leg", "shin", "feet"))
        headp = base in ("head", "mouth", "jaw", "nose", "ear", "whiskers", "crown")
        # the coat: a lit back (the wet sheen), darker flanks, the belly a little paler again (otters are not countershaded much)
        lvl = 0.42 + 0.25 * smooth(0.6, 1.0, hy_rel) + 0.10 * top
        if f == "down":
            lvl = 0.30 + 0 * lvl
        put(True, ramp(C["coat"], lvl + 0.16 * s))
        if not sea:
            # the pale throat and chest bib, the lips and chin (identity of the river otter)
            if base in ("neck", "body") and f != "up":
                put((y + 0.4 * s < sh * 0.55) & (x < sh_x + 0.8 + 0.6 * s), ramp(C["pale"], 0.45 + 0.2 * s))
            if base == "body" and f == "down":
                put(x < sh_x + 1.0 + s, ramp(C["pale"], 0.35 + 0.2 * s))
        else:
            # f3-8: the fur in paint: a fine grizzle of lighter tips through the coat, sparse pale guard hairs on the dark adults
            if base in ("body", "abdomen", "rump", "neck"):
                put(rng.random((h, w)) < 0.08, ramp(C["coat"], lvl + 0.22 + 0.1 * s))
                if skin != "seaotter-pup":
                    put(rng.random((h, w)) < 0.02, ramp(C["pale"], 0.1))
            # the frosted head and neck fade back into the dark brown: solid in front, a thinning dither behind (the male's further)
            # f3-9: the fade runs over the shoulders (cs) onto the front of the loins (ln), where the hard line was: ~3 texels of dither,
            # and in it and just behind it pale-tipped guard hairs on the brown
            if base in ("neck", "body", "abdomen"):
                reach = ab_x + (0.0 if not female else -1.6)
                xq = x + 0.8 * s + (0.0 if f != "up" else -0.5)
                keep = smooth(reach + 1.4, reach - 1.4, xq)
                rnd = rng.random((h, w))
                notdown = ~np.array(f == "down")
                put((rnd < keep) & notdown, ramp(C["pale"], 0.38 + 0.16 * s - 0.15 * female))
                tips = smooth(reach + 3.0, reach + 0.6, xq) * (1 - keep)
                put((rng.random((h, w)) < 0.35 * tips) & (rnd >= keep) & notdown, ramp(C["pale"], 0.12 + 0.1 * s - 0.08 * female))
        if base.startswith(("cape", "pelt")):
            lv = 0.40 + 0.28 * (1 - F[..., 1]) + 0.16 * s if f != "down" else 0.3 + 0 * s
            put(True, ramp(C["coat"], lv))
            if skin != "seaotter-pup":
                put(rng.random((h, w)) < 0.02, ramp(C["pale"], 0.1))
            if base == "cape neck":
                put(True, ramp(C["pale"], (0.55 if not female else 0.3) + 0.16 * s - 0.15 * F[..., 1]))
            elif base == "cape front" and not female:
                put(x + 1.2 * s < sh_x + 0.2, ramp(C["pale"], 0.4 + 0.16 * s))
            out[..., 3] = ragged(t, 1 if (pup or base.startswith("pelt")) else 2, rng)
        if base.startswith("fringe"):
            put(True, ramp(C["coat"], 0.28 + 0.2 * s))
            out[..., 3] = ragged(t, 1 if pup else 2, rng)
        if base.startswith("tail"):
            put(True, ramp(C["coat"], lvl - 0.08 + 0.16 * s - 0.15 * smooth(root_x + 1, root_x + 6, x)))
        if legp:
            put(True, ramp(C["dark"], 0.5 + 0.3 * s))
            if base in ("front leg", "back leg"):
                hi = F[..., 1] + 0.15 * s
                put(hi > 0.5, ramp(C["coat"], 0.35 + 0.16 * s + 0.2 * (F[..., 0] < 0.25) - 0.2 * (F[..., 0] > 0.8)))
            if "feet" in base:
                put(True, ramp(C["dark"], 0.45 + 0.25 * s + 0.25 * top))
                if top or f == "west":                                   # toes and webs
                    idx = np.arange(h)[:, None] if top else np.arange(w)[None, :]
                    put(np.broadcast_to(idx % 2 == 1, (h, w)) & (F[..., 0] < 0.45 if top else True), ramp(C["dark"], 0.0))
                if sea and "back" in base and top:                       # the flipper's long toes
                    put(np.broadcast_to(np.arange(h)[:, None] % 2 == 1, (h, w)), ramp(C["dark"], 0.1))
        if headp:
            q = P @ Hi[:3, :3].T + Hi[:3, 3]
            hx, hy = q[..., 0], q[..., 1]
            if not sea:
                put(True, ramp(C["coat"], 0.5 + 0.16 * s + 0.1 * top))
                put(hy + 0.3 * s < 0.7, ramp(C["pale"], 0.4 + 0.2 * s))                 # pale cheeks under the eye
            else:
                FC = FACE["seapup" if pup else "sea"]
                fro = 0.62 if not female else 0.42
                if skin == "seaotter-pup":
                    fro = 0.6
                put(True, ramp(FC, fro + 0.15 * s))
                if base in ("crown",) or (base == "head" and top):
                    put(True, ramp(FC, fro - 0.14 + 0.15 * s))                  # the crown a shade greyer than the cheeks
                if base == "head" and side:                                      # the puffed palest cheeks, painted
                    put((hx + 0.4 * s < 1.8) & (hy + 0.3 * s < hsz[1] * 0.5), ramp(FC, min(0.95, fro + 0.14) + 0.1 * s))
                # f3-10: 1-texel ticking, darker tips through the pale (fewer on the fluffy pup), so the face is no flat block
                if base in ("head", "crown", "jaw", "ear"):
                    tk = rng.random((h, w))
                    put(tk < (0.12 if not pup else 0.1), ramp(FC, fro - 0.36 + 0.1 * s))
                    put(tk > 0.975, ramp(FC, fro - 0.55 + 0.1 * s))
                if female and (top or side):
                    put((hx > 1.6 + 0.6 * s) & (hy > 1.0), ramp(C["coat"], 0.55 + 0.15 * s))  # the female's browner crown
            if base == "head" and sea:
                # f3-10: a small dark eye, no patch. Adult: the eye one texel wide and two high (black below, a wet dark above), with a
                # faint shade texel behind each; the pup: one black texel and one shade behind. On the front face only a faint shade.
                ey0 = math.floor(hsz[1] * 0.52 * 2) / 2
                shade = ramp(FACE["seapup" if pup else "sea"], 0.25 if not pup else 0.3)
                if side:
                    col0, col1 = hx < 0.5, (hx >= 0.5) & (hx < 1.0)
                    lo, up = (hy > ey0) & (hy < ey0 + 0.5), (hy >= ey0 + 0.5) & (hy < ey0 + 1.0)
                    if pup:
                        put(col1 & up, shade)
                        put(col0 & up, EYE)
                    else:
                        put(col1 & (lo | up), shade)
                        put(col0 & lo, EYE)
                        put(col0 & up, (62, 51, 44))
                if f == "west":
                    ez = dz > hsz[2] / 2 - 0.5
                    put(ez & (hy > ey0 + (0.5 if pup else 0.0)) & (hy < ey0 + 1.0), shade)
                if f == "down":
                    put(True, ramp(FACE["seapup" if pup else "sea"], 0.4 + 0.2 * s))
            elif base == "head":
                ey0 = math.floor(hsz[1] * 0.52 * 2) / 2
                ey1 = ey0 + 1.0
                if side:
                    ex = hx < (1.0 if sea else 1.0)
                    eye = ex & (hy > ey0) & (hy < ey1)
                    if pup:
                        put(ex & (hy > ey0) & (hy < ey0 + 0.5) & (hx < 0.5), EYE)
                        put(eye & ~((hy < ey0 + 0.5) & (hx < 0.5)), KEYE_PALE if sea else KEYE)
                    else:
                        put(eye, EYE)
                        put(ex & (hy > ey1 - 0.5) & (hy < ey1) & (hx > 0.5), (96, 82, 70))
                if f == "west":
                    ez = dz > hsz[2] / 2 - 0.5
                    eye = ez & (hy > ey0) & (hy < ey1)
                    put(eye & (hy < ey0 + 0.5), EYE)
                    put(eye & ~(hy < ey0 + 0.5), (KEYE_PALE if sea else KEYE) if pup else EYE)
                if f == "down":
                    put(True, ramp(C["pale"], 0.4 + 0.2 * s))
            if base == "mouth":
                # whisker pads: pale, with rows of darker whisker roots; no dark mouth line
                MC = FACE["seapup" if pup else "sea"] if sea else C["pale"]
                put(True, ramp(MC, (0.7 if sea else 0.45) + 0.12 * s))
                if top:
                    put(True, ramp(MC if sea else C["coat"], (0.55 if sea else 0.55) + 0.12 * s))
                if side or f == "west":
                    roots = (np.arange(h)[:, None] % 2 == 0) & (np.arange(w)[None, :] % 2 == 1) & (F[..., 1] > 0.25) & (F[..., 1] < 0.75)
                    if sea:
                        # f3-10: a few dark whisker dots on the pale muzzle, not a grid
                        put(roots & (rng.random((h, w)) < 0.55), ramp(C["coat"], 0.45) if not pup else ramp(MC, 0.0))
                    else:
                        put(roots, ramp(C["coat"], 0.3))
            if base == "whiskers":
                put(True, ramp(C["pale"], 0.85))
                al = np.zeros((h, w))
                al[np.arange(h) % 2 == 0, :] = 255
                al[:, np.arange(w) % 3 == 2] = 0
                out[..., 3] = al
            if base == "jaw":
                put(True, ramp(FACE["seapup" if pup else "sea"] if sea else C["pale"], 0.55 + 0.15 * s))
            if base == "nose":
                put(True, (24, 19, 18))
                if top:
                    put(True, (40, 33, 30))
            if base == "ear":
                put(True, ramp(C["coat"] if not sea else C["pale"], 0.35 + 0.1 * s))
                if f == "west":
                    put(True, ramp(C["coat"], 0.15))
        return out
    return paint


SKINS = {"riverotter-adult": "riverotter", "riverotter-pup": "riverotterpup", "seaotter-male": "seaotter", "seaotter-female": "seaotter",
         "seaotter-pup": "seaotterpup"}
SHAPE_OF = {"riverotter": "riverotter-adult", "riverotterpup": "riverotter-pup", "seaotter": "seaotter-adult", "seaotterpup": "seaotter-pup"}
DEFAULT = {"riverotter": "riverotter-adult", "riverotterpup": "riverotter-pup", "seaotter": "seaotter-male", "seaotterpup": "seaotter-pup"}


def build(kind):
    P, S = parts(kind)
    rig = L.Rig(P)
    at = L.Atlas(rig)
    from make_otters_f3anim import animations
    sh = rig.shape(at, f"{REF}/{DEFAULT[kind]}", animations(rig, S))
    skins = {k: at.image(painter(rig, S, k, sum(map(ord, k)) * 17)) for k, v in SKINS.items() if v == kind}
    return rig, sh, skins


def main(only=None):
    for kind in ("riverotter", "riverotterpup", "seaotter", "seaotterpup"):
        if only and kind not in only:
            continue
        rig, sh, skins = build(kind)
        L.save(sh, SHAPES / f"{SHAPE_OF[kind]}.json")
        for k, im in skins.items():
            im.save(TEX / f"{k}.png")
        c = np.concatenate([v for n, v in rig.corners().items() if not n.startswith(("L whiskers", "R whiskers"))])
        print(kind, "skin", next(iter(skins.values())).size, "boxes", len(rig.order), "length", round(float(np.ptp(c[:, 0])), 2), "want", LENGTH[kind],
              "high", c[:, 1].max().round(2), "z", (c[:, 2] - 8).max().round(2))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
