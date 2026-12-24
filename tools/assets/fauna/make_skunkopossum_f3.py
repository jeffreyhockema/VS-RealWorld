"""Striped skunk, western spotted skunk and Virginia opossum, rebuilt the vanilla way (fauna rework 2026-12-21,
docs/reviews/graphics/skunks-f3.md). Shapes are written with make_badger_lib.py (parts with joints and model-space angles, an atlas
of unrotated rectangles at vanilla's 2 texels a unit, skins painted texel by texel in 3D), as the round-2 badger and ringtail were.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_skunkopossum_f3.py         writes the 6 shapes and 7 skins

The entity files, items, lang and spawn rows are make_skunkopossum.py's and are not touched here; the file names, the texture key
(`skin`) and every animation code the entities use stay as they were (make_skunkopossum_f3anim.py).

Model units; the animal faces -x, its left side is +z, the ground is y = 0. Client sizes (unchanged): striped skunk and opossum 0.8
(40 texels a block), spotted skunk 0.528 (61), kits 0.625 (51) and the spotted kit 0.4125 (78).
"""
import numpy as np

import make_badger_lib as L
from make_badger_lib import WC, mirror, part, ramp, smooth, strokes

import os
from pathlib import Path

D = "realworldassets"
ROOT = Path(os.environ["SKOP_SCRATCH"]) if os.environ.get("SKOP_SCRATCH") else WC     # SKOP_SCRATCH: write a trial build elsewhere
SHAPES = ROOT / "shapes/entity/animal"
TEX = ROOT / "textures/entity/animal"


def ang_step(x, y, seg, ang):
    return x + seg * np.cos(np.radians(ang)), y + seg * np.sin(np.radians(ang))


# ---------------------------------------------------------------- shapes

def plume(P, parent, root, segs, kit=False, planes=True, tip_off=0.3, overlap=0.0):
    """A bushy tail: per segment (angle, length, core thickness, fur width) a core box and two crossed planes of ragged fur, wider
    than the core (one standing, one lying, each carried round the core). root: (x, y) of the first joint."""
    x, y = root
    names = []
    for i, (ang, seg, t, fw) in enumerate(segs):
        n = "tail" if i == 0 else ("tail end" if i == len(segs) - 1 else f"tail {i + 1}")
        names.append(n)
        t = round(t * 2) / 2 - 0.06 * (i % 2)            # neighbours never share a plane (they would flicker)
        # overlap: each core runs on past the next joint, so the bend opens no wedge (run f3-2: the end faces showed as crossbars)
        ov = overlap if i < len(segs) - 1 else 0.0
        P.append(part(n, parent, (x, y, 8), (seg + ov, t, t * 1.08), (-0.3 if i else -0.5, -t / 2, -t * 0.54), (0, 0, ang)))
        if planes:
            o = 0.04 + 0.05 * i
            P.append(part(f"tail fur {i + 1}a", n, (x, y, 8), (seg + 0.4, 0, fw * 0.92), (-0.4, o, -fw * 0.46), (0, 0, ang), faces=["up"]))
            P.append(part(f"tail fur {i + 1}b", n, (x, y, 8), (seg + 0.4, fw, 0), (-0.4, -fw / 2, o), (0, 0, ang), faces=["north"]))
        parent = n
        x, y = ang_step(x, y, seg - tip_off, ang)
    return names


def at(pivot, r, local):
    """A point given in a part's own axes from its joint (pivot, model-space angles r), in model space."""
    return np.asarray(pivot[:2], float) + (L.rot(0, 0, r) @ np.array([local[0], local[1], 0.0]))[:2]


def limb(P, side, parent, S, E, W, z, upper, shin, foot, foot_back=0.4, yaw=4, ztoe=0.0):
    """One leg the vanilla way, in three parts: a slab (shoulder or thigh, wider than the leg below, reaching up into the trunk), a shin,
    and a flat foot on the ground. S the joint at the top, E the elbow or knee, W the wrist or heel (the foot's joint), all (x, y) in
    model space; z the leg's centre line. upper/shin (thickness x, thickness z, reach above the joint); foot (length, height, width)."""
    import math
    names = (f"L {side} leg", f"L {side} shin", f"L {side} feet")
    for n, A, B, (tx, tz, up), par in ((names[0], S, E, upper, parent), (names[1], E, W, shin, names[0])):
        d = np.subtract(B, A)
        ln = float(np.hypot(*d))
        rz = math.degrees(math.atan2(d[0], -d[1]))
        P.append(part(n, par, (A[0], A[1], z), (tx, ln + up, tz), (-tx / 2, -ln, -tz / 2), (0, 0, rz)))
    fl, fh, fw = foot
    P.append(part(names[2], names[1], (W[0], W[1], z + ztoe), (fl, fh, fw), (-fl + foot_back, -fh, -fw / 2), (0, yaw, 0)))
    return names


def skunk_parts(kit=False, spotted=False):
    """Striped skunk: a small pointed head held low, the back rising in one slope from the shoulders to high hips and falling to the tail,
    short legs with long front claws, and a plume as long as the body carried up and back, widest in the middle. The spotted skunk is slimmer
    and lower, weasel-like, with a shorter plume; the kits have their own proportions (a bigger round head, shorter legs and muzzle)."""
    P = []
    a = P.append
    g = dict(chest=(6.0, 3.6, 3.9, 3.4, 4.2, 15), abd=(4.0, 4.9, 5.2, -2.5, 12), rump=(9.1, 4.5, 2.6, 4.2, 4.6, -36),
             neck=(3.0, 3.5, 1.6, 2.8, 3.2, 24), head=(2.3, 2.3, 3.0, 14), muz=(1.1, 1.1, 2.0, 18), ear=(0.5, 0.9, 1.0),
             fs=(4.2, 2.7), fe=(0.25, -1.3), hip=(8.6, 3.5), he=(0.7, -1.4), hw=(-0.55, None),
             tail=(11.3, 5.5), segs=[(40, 1.8, 1.8, 3.2), (20, 2.4, 2.6, 4.8), (2, 2.6, 3.0, 5.6), (-14, 2.4, 2.6, 5.0), (-30, 1.8, 1.8, 3.6)],
             fringe=1.5)
    if kit:
        g.update(chest=(5.4, 3.3, 3.4, 3.3, 3.6, 10), abd=(3.4, 4.2, 4.2, -2.3, 7), rump=(8.2, 3.9, 2.2, 3.6, 3.8, -34),
                 neck=(2.6, 3.4, 1.2, 2.8, 3.0, 16), head=(2.6, 2.7, 3.3, 8), muz=(0.75, 1.0, 2.3, 14), ear=(0.5, 1.0, 1.2),
                 fs=(3.7, 2.4), fe=(0.2, -1.15), hip=(7.8, 3.2), he=(0.6, -1.2),
                 tail=(10.0, 4.7), segs=[(44, 1.4, 1.4, 2.6), (22, 1.8, 2.0, 3.8), (0, 1.8, 2.0, 3.8), (-20, 1.4, 1.4, 2.8)], fringe=1.1)
    if spotted:
        g.update(chest=(6.0, 3.2, 3.9, 2.8, 3.2, 6), abd=(4.2, 3.6, 3.6, -1.9, 2), rump=(9.6, 3.6, 2.4, 3.2, 3.4, -28),
                 neck=(3.0, 3.2, 1.8, 2.4, 2.7, 12), head=(2.0, 2.0, 2.5, 8), muz=(0.95, 0.95, 1.7, 14), ear=(0.5, 0.9, 1.0),
                 fs=(4.2, 2.4), fe=(0.25, -1.15), hip=(9.0, 3.0), he=(0.6, -1.2),
                 tail=(11.4, 4.55), segs=[(26, 1.8, 1.6, 2.8), (10, 2.2, 2.2, 4.0), (-4, 2.2, 2.2, 4.2), (-18, 2.0, 1.6, 3.2)], fringe=1.2)
        if kit:
            g.update(chest=(5.4, 3.1, 3.4, 2.9, 3.2, 6), abd=(3.4, 3.6, 3.6, -1.9, 3), rump=(8.6, 3.5, 2.2, 3.2, 3.4, -28),
                     neck=(2.6, 3.2, 1.3, 2.6, 2.8, 10), head=(2.4, 2.4, 2.9, 6), muz=(0.7, 0.9, 2.0, 12), ear=(0.5, 1.0, 1.1),
                     fs=(3.7, 2.3), fe=(0.2, -1.1), hip=(8.2, 3.0), he=(0.55, -1.15),
                     tail=(10.2, 4.4), segs=[(30, 1.4, 1.4, 2.4), (10, 1.8, 2.0, 3.4), (-10, 1.6, 1.4, 2.6)], fringe=0.9)
    # trunk: three tilted masses (vanilla's raccoon: body +15, abdomen -20): the chest rising to the rear, the abdomen rising less to the
    # hips, the rump falling steeply to the tail
    cx, cy, cl, ch_, cw, cr = g["chest"]
    # the striped skunk's back rolled (run f3-8: square lit corners read as a white brick): each trunk box a texel lower, a cap a texel
    # narrower each side on top, the badger family's chamfer; the spotted skunk's boxes stay as they are
    rl_ = 0.0 if spotted else 0.5
    # run f3-9: the back stepped up into the hips (a vertical face on the abdomen's front). The striped chest is taller at the top
    # and tilted further, so its rear top meets the abdomen's front top and the back rises in one arch; its belly line is kept
    lift, tilt, rise = (0.0, 0, 0.0) if spotted else ((0.8, 7, 0.3) if not kit else (0.45, 5, 0.15))
    # run f3-9 too: the rump's front face showed in a notch behind the abdomen's top-rear edge, and the chest was narrower than the
    # abdomen (its front face showed beside the chest): the striped rump reaches further forward, its top meeting the abdomen's
    # top-rear edge, and the chest is a little wider (the legs kept where they were)
    rext, cwide = (0.0, 0.0) if spotted else ((0.5, 0.5) if not kit else (0.25, 0.4))
    cw0 = cw
    cw = cw + cwide
    cr = cr + tilt
    cb = -ch_ / 2 - 0.1 + rise                    # the chest box's bottom and top, local
    ct = -ch_ / 2 - 0.1 + ch_ + lift
    # the striped trunk's end faces buried in the next box are not drawn (stylecheck: their seams in the atlas lifted loc out of band)
    hid = (lambda *f: None) if spotted else (lambda *f: [x for x in ("north", "south", "east", "west", "up", "down") if x not in f])
    a(part("body", None, (cx, cy, 8), (cl, ct - cb - rl_, cw), (-cl + 0.3, cb, -cw / 2), (0, 0, cr), faces=hid("east")))
    al, ah, aw, aoy, ar = g["abd"]
    J = (cx - 0.2, cy + 0.1)
    a(part("abdomen", "body", (J[0], J[1], 8), (al, ah - rl_, aw), (-0.3, aoy, -aw / 2), (0, 0, ar), faces=hid("west")))
    rx, ry, rl, rh, rw, rr = g["rump"]
    a(part("rump", "abdomen", (rx, ry, 8), (rl + rext, rh - rl_, rw), (-0.5 - rext, -rh / 2, -rw / 2), (0, 0, rr), faces=hid("west")))
    if rl_:
        a(part("body roll", "body", (cx, cy, 8), (cl, rl_, cw - 2 * rl_), (-cl + 0.3, ct - rl_, -(cw - 2 * rl_) / 2),
               (0, 0, cr), faces=["up", "north", "south", "west"]))
        a(part("abdomen roll", "abdomen", (J[0], J[1], 8), (al, rl_, aw - 2 * rl_), (-0.3, aoy + ah - rl_, -(aw - 2 * rl_) / 2), (0, 0, ar),
               faces=["up", "north", "south", "east"]))
        a(part("rump roll", "rump", (rx, ry, 8), (rl + rext - rl_, rl_, rw - 2 * rl_), (-0.5 - rext, rh / 2 - rl_, -(rw - 2 * rl_) / 2), (0, 0, rr),
               faces=["up", "north", "south", "east", "west"]))
    # neck and head: the head small, wedge-shaped and carried low
    nx, ny, nl, nh, nw, nr = g["neck"]
    a(part("neck", "body", (nx, ny, 8), (nl + 0.4, nh, nw), (-nl, -nh / 2, -nw / 2), (0, 0, nr), faces=None if kit else hid("east")))
    hp = at((nx, ny), nr, (-nl + 0.3, -0.1))
    hl, hh, hw, hr = g["head"]
    a(part("head", "neck", (hp[0], hp[1], 8), (hl, hh, hw), (-hl + 0.2, -hh / 2, -hw / 2), (0, 0, hr)))
    ml, mh, mw, mr = g["muz"]
    mp_ = at(hp, hr, (-hl + 0.35, -hh / 2 + mh * 0.55))
    a(part("mouth", "head", (mp_[0], mp_[1], 8), (ml + 0.35, mh, mw), (-ml, -mh * 0.6, -mw / 2), (0, 0, mr)))
    np_ = at(mp_, mr, (-ml, -mh * 0.05))
    a(part("nose", "mouth", (np_[0], np_[1], 8), (0.5, 0.5, 0.9), (-0.3, -0.3, -0.45), (0, 0, mr - 6)))
    jp = at(mp_, mr, (0.3, -mh * 0.6))
    a(part("jaw", "mouth", (jp[0], jp[1], 8), (ml + 0.1, 0.5, mw - 0.4), (-ml - 0.05, -0.35, -(mw - 0.4) / 2), (0, 0, mr + 2)))
    er = g["ear"]
    ep = at(hp, hr, (-0.55, hh / 2 - 0.15))
    ear = part("L ear", "head", (ep[0], ep[1], 8 + hw / 2 - 0.4), er, (-0.25, -0.1, -er[2] / 2), (14, 22, hr))
    P += [ear, mirror(ear)]
    cp = at(hp, hr, (-0.9, 0.2))
    chk = part("L cheek", "head", (cp[0], cp[1], 8 + hw / 2 - 0.15), (0, 1.6, 1.1), (0, -1.35, 0), (0, 52, hr), faces=["west"])
    P += [chk, mirror(chk)]
    plume(P, "rump", g["tail"], g["segs"], kit, overlap=0.0 if spotted else 0.4)
    # legs: short; the shoulder and thigh slabs reach up into the trunk
    S = np.array(g["fs"])
    E = S + g["fe"]
    W = (E[0] - 0.15, 0.55)
    zf = cw0 / 2 - 0.65
    limb(P, "front", "body", S, E, W, 8 + zf, (1.9, 1.5, 1.0), (1.1, 1.1, 0.3), (1.8, 0.55, 1.4), foot_back=0.5)
    fp = np.array(W) + (-1.3, -0.35)
    a(part("L front claws", "L front feet", (fp[0], fp[1], 8 + zf), (0.8, 0, 1.2), (-0.8, 0, -0.6), (0, 4, 16), faces=["up"]))
    Hh = np.array(g["hip"])
    K = Hh + g["he"]
    Wb = (K[0] + 0.35, 0.55)
    zh = aw / 2 - 0.6
    limb(P, "back", "abdomen", Hh, K, Wb, 8 + zh, (2.5, 1.7, 1.2), (1.15, 1.15, 0.3), (2.3, 0.55, 1.4), foot_back=0.45, yaw=6)
    for q in [q for q in P if q["name"].startswith("L ") and ("leg" in q["name"] or "shin" in q["name"] or "feet" in q["name"] or "claws" in q["name"])]:
        P.append(mirror(q))
    # long coat: a ragged skirt along each flank nearly to the ground, flared outward
    lo = g["fringe"]
    fb = at((cx, cy), cr, (0.2, cb + 0.45))
    ab = at(J, ar, (al - 0.4, aoy + 0.35))
    fr = [part("L fringe front", "body", (fb[0], fb[1], 8 + cw / 2 - 0.08), (cl, lo, 0), (-cl + 0.1, -lo, 0), (-14, 0, cr), faces=["south"]),
          part("L fringe back", "abdomen", (ab[0], ab[1], 8 + aw / 2 - 0.08), (al - 0.2, lo + 0.2, 0), (-al + 0.4, -lo - 0.2, 0), (-14, 0, ar), faces=["south"])]
    for q in fr:
        P += [q, mirror(q)]
    if not spotted:
        # the long white hair over the hips stands out of the back as a ragged crest
        cr_ = at(J, ar, (al * 0.55, aoy + ah - 0.25))
        a(part("crest", "abdomen", (cr_[0], cr_[1], 8), (al * 0.95, 0.9, 0), (-al * 0.55, -0.1, 0), (0, 0, ar), faces=["north"]))
    return P


def opossum_parts(kit=False):
    """Virginia opossum: a long white wedge of a face to a pink nose, black round naked ears, a low heavy body highest over the hips with long
    white guard hair standing out of it in ragged planes, black legs with pale toes, and a long naked tail, black at the root, tapering and
    curling down at the end. The joey: a bigger, rounder head with a short snout, a short body and short legs."""
    P = []
    a = P.append
    g = dict(chest=(7.0, 3.6, 4.6, 3.6, 4.2, 9), abd=(4.6, 4.7, 5.0, -2.4, 9), rump=(10.9, 4.2, 2.4, 4.2, 4.6, -32),
             neck=(3.0, 3.6, 1.8, 2.8, 3.4, 8), head=(2.4, 2.4, 3.2, 4), muz=(2.2, 1.6, 2.2, 10), snout=(1.5, 1.05, 1.3, 15),
             ear=(0.5, 1.7, 1.7), fs=(4.6, 2.6), fe=(0.2, -1.3), hip=(9.6, 3.3), he=(0.7, -1.45),
             tail=(12.4, 3.75), tsegs=[(-16, 3.0, 1.5), (-6, 3.0, 1.05), (0, 2.8, 0.8), (-30, 2.2, 0.55)], fringe=1.7)
    if kit:
        # the joey off the mother's back (run f3-7: "the adult scaled down"): the trunk a quarter shorter and a little deeper (rounder),
        # set a quarter unit lower on shorter legs; the head 15% larger, the muzzle and snout shorter
        g.update(chest=(6.2, 3.05, 2.9, 3.4, 3.8, 6), abd=(2.9, 4.1, 4.4, -2.25, 6), rump=(8.6, 3.45, 1.8, 3.5, 4.0, -30),
                 neck=(3.55, 3.05, 1.1, 2.8, 3.3, 10), head=(2.9, 3.2, 4.0, 6), muz=(1.1, 1.5, 2.6, 12), snout=(0.75, 1.0, 1.5, 16),
                 ear=(0.5, 1.8, 1.8), fs=(4.9, 2.2), fe=(0.15, -1.0), hip=(7.7, 2.85), he=(0.45, -1.1),
                 tail=(9.75, 3.2), tsegs=[(-20, 2.4, 1.2), (-6, 2.4, 0.9), (-30, 1.8, 0.6)], fringe=1.0)
    cx, cy, cl, ch_, cw, cr = g["chest"]
    # one topline from the shoulders to the hips (run f3-4: the chest's top sat a step below the abdomen's, two crates in a row): the
    # chest is raised at the top only (its belly line and everything hung from it stay put) to sit flush under the abdomen's slope,
    # a tenth of a unit below it, and widened toward the abdomen's width
    lift, wide = (0.65, 0.4) if not kit else (0.30, 0.4)
    cwb = cw + wide
    rl_ = 0.5 if kit else 0.0      # the joey's back rolled: the box a texel lower, a cap a texel narrower each side on top
    a(part("body", None, (cx, cy, 8), (cl, ch_ + lift - rl_, cwb), (-cl + 0.3, -ch_ / 2 - 0.1, -cwb / 2), (0, 0, cr)))
    al, ah, aw, aoy, ar = g["abd"]
    J = (cx - 0.2, cy + 0.1)
    a(part("abdomen", "body", (J[0], J[1], 8), (al, ah - rl_, aw), (-0.3, aoy, -aw / 2), (0, 0, ar)))
    if kit:
        a(part("body roll", "body", (cx, cy, 8), (cl, rl_, cwb - 2 * rl_), (-cl + 0.3, -ch_ / 2 - 0.1 + ch_ + lift - rl_, -(cwb - 2 * rl_) / 2),
               (0, 0, cr), faces=["up", "north", "south", "west"]))
        a(part("abdomen roll", "abdomen", (J[0], J[1], 8), (al, rl_, aw - 2 * rl_), (-0.3, aoy + ah - rl_, -(aw - 2 * rl_) / 2), (0, 0, ar),
               faces=["up", "north", "south", "east"]))
    rx, ry, rl, rh, rw, rr = g["rump"]
    a(part("rump", "abdomen", (rx, ry, 8), (rl, rh, rw), (-0.5, -rh / 2, -rw / 2), (0, 0, rr)))
    nx, ny, nl, nh, nw, nr = g["neck"]
    a(part("neck", "body", (nx, ny, 8), (nl + 0.4, nh, nw), (-nl, -nh / 2, -nw / 2), (0, 0, nr)))
    hp = at((nx, ny), nr, (-nl + 0.3, -0.1))
    hl, hh, hw, hr = g["head"]
    a(part("head", "neck", (hp[0], hp[1], 8), (hl, hh, hw), (-hl + 0.2, -hh / 2, -hw / 2), (0, 0, hr)))
    # the face: a long white wedge, the muzzle narrower and lower than the skull, the snout narrower again, a pink nose at its tip
    ml, mh, mw, mr = g["muz"]
    mp_ = at(hp, hr, (-hl + 0.4, -hh / 2 + mh * 0.6))
    a(part("mouth", "head", (mp_[0], mp_[1], 8), (ml + 0.4, mh, mw), (-ml, -mh * 0.6, -mw / 2), (0, 0, mr)))
    sl_, sh_, sw_, sr_ = g["snout"]
    sp_ = at(mp_, mr, (-ml + 0.3, -mh * 0.6 + sh_ * 0.55))
    a(part("snout", "mouth", (sp_[0], sp_[1], 8), (sl_ + 0.3, sh_, sw_), (-sl_, -sh_ * 0.55, -sw_ / 2), (0, 0, sr_)))
    np_ = at(sp_, sr_, (-sl_, -sh_ * 0.1))
    a(part("nose", "snout", (np_[0], np_[1], 8), (0.5, 0.65, 1.0), (-0.3, -0.35, -0.5), (0, 0, sr_)))
    jp = at(mp_, mr, (0.3, -mh * 0.6))
    a(part("jaw", "mouth", (jp[0], jp[1], 8), (ml + sl_ * 0.3, 0.5, 1.3), (-ml - sl_ * 0.3 + 0.2, -0.3, -0.65), (0, 0, mr + 3)))
    er = g["ear"]
    ep = at(hp, hr, (-0.6, hh / 2 - 0.25))
    ear = part("L ear", "head", (ep[0], ep[1], 8 + hw / 2 - 0.35), er, (-0.25, -0.1, -er[2] / 2), (22, 30, hr))
    P += [ear, mirror(ear)]
    cp = at(hp, hr, (-0.8, 0.1))
    chk = part("L cheek", "head", (cp[0], cp[1], 8 + hw / 2 - 0.15), (0, 1.9, 1.3), (0, -1.6, 0), (0, 46, hr), faces=["west"])
    P += [chk, mirror(chk)]
    # tail: naked, round, tapering from a thick root, carried low and curling down at the end
    tx, ty = g["tail"]
    parent = "rump"
    ts = g["tsegs"]
    for i, (ang, seg, t) in enumerate(ts):
        n = "tail" if i == 0 else ("tail end" if i == len(ts) - 1 else f"tail {i + 1}")
        t = round(t * 4) / 4 - 0.03 * (i % 2)
        a(part(n, parent, (tx, ty, 8), (seg, t, t), (-0.25, -t / 2, -t / 2), (0, 0, ang)))
        parent = n
        tx, ty = ang_step(tx, ty, seg - 0.3, ang)
    S = np.array(g["fs"])
    E = S + g["fe"]
    W = (E[0] - 0.1, 0.55)
    zf = cw / 2 - 0.7
    limb(P, "front", "body", S, E, W, 8 + zf, (2.0, 1.6, 1.0), (1.2, 1.2, 0.3), (1.7, 0.55, 1.7), foot_back=0.5, yaw=14)
    Hh = np.array(g["hip"])
    K = Hh + g["he"]
    Wb = (K[0] + 0.3, 0.55)
    zh = aw / 2 - 0.7
    limb(P, "back", "abdomen", Hh, K, Wb, 8 + zh, (2.6, 1.8, 1.2), (1.25, 1.25, 0.3), (2.2, 0.55, 1.9), foot_back=0.5, yaw=18)
    for q in [q for q in P if q["name"].startswith("L ") and any(k in q["name"] for k in ("leg", "shin", "feet"))]:
        P.append(mirror(q))
    # the shaggy coat: long guard hair standing out of the flanks and back in ragged planes
    lo = g["fringe"]
    fb = at((cx, cy), cr, (0.2, -ch_ / 2 + 0.35))
    ab = at(J, ar, (al - 0.4, aoy + 0.35))
    cb = at(J, ar, (al - 0.3, aoy + ah - 0.9))
    fr = [part("L fringe front", "body", (fb[0], fb[1], 8 + cwb / 2 - 0.08), (cl, lo, 0), (-cl + 0.1, -lo, 0), (-16, 0, cr), faces=["south"]),
          part("L fringe back", "abdomen", (ab[0], ab[1], 8 + aw / 2 - 0.08), (al - 0.2, lo + 0.2, 0), (-al + 0.4, -lo - 0.2, 0), (-16, 0, ar), faces=["south"]),
          part("L cape", "abdomen", (cb[0], cb[1], 8 + aw / 2 - 0.05), (al + cl * 0.6, 1.6, 0), (-al - cl * 0.6 + 0.2, -1.4, 0), (-26, 0, ar), faces=["south"])]
    for q in fr:
        P += [q, mirror(q)]
    c1 = at((cx, cy), cr, (-cl + 0.6, ch_ / 2 + lift - 0.35))
    a(part("crest", "body", (c1[0], c1[1], 8), (cl - 0.2, 0.9, 0), (0, -0.1, 0), (0, 0, cr), faces=["north"]))
    c2 = at(J, ar, (0.0, aoy + ah - 0.25))
    a(part("crest 2", "abdomen", (c2[0], c2[1], 8), (al, 1.0, 0), (0, -0.1, 0), (0, 0, ar), faces=["north"]))
    return P


# ---------------------------------------------------------------- paint helpers

def ragged(t, depth, rng, edge="bottom"):
    """Alpha of a fur plane: whole at the root, tufts of uneven length (at most `depth` texels missing) at the free edge."""
    w, h = t["w"], t["h"]
    al = np.full((h, w), 255.0)
    cut = []
    while len(cut) < w:
        c = rng.integers(0, depth + 1) if not cut else int(max(0, min(depth, cut[-1] + rng.choice([-2, -1, 1, 2, 2]))))
        cut.append(c)
    for i in range(w):
        if cut[i]:
            if edge == "bottom":
                al[h - cut[i]:, i] = 0
            else:
                al[:cut[i], i] = 0
    return al


def girth(t, p):
    """Distance round the surface from the spine (units) of every texel of a trunk face: top faces |dz|, side faces half the width plus
    the way down from the box's top edge."""
    F, f, s = t["F"], t["face"], p["size"]
    if f == "up":
        return np.abs(F[..., 2] - 0.5) * s[2]
    if f in ("north", "south"):
        return s[2] / 2 + (1 - F[..., 1]) * s[1]
    if f == "down":
        return s[2] / 2 + s[1] + np.abs(F[..., 2] - 0.5) * s[2]
    return np.abs(F[..., 2] - 0.5) * s[2] + (1 - F[..., 1]) * s[1] * 0.6     # ends


def dense(cols, n):
    """A ramp of n steps through the given colours (more steps: fewer equal neighbours, as vanilla's)."""
    c = np.asarray(cols, float)
    t = np.linspace(0, len(c) - 1, n)
    return [tuple(int(round(np.interp(x, np.arange(len(c)), c[:, k]))) for k in range(3)) for x in t]


BLACK = dense([(12, 11, 13), (19, 17, 20), (27, 24, 28), (37, 33, 37), (49, 44, 48), (64, 58, 61), (82, 75, 77)], 13)
WHITE_ALL = WHITE = dense([(150, 144, 134), (178, 172, 160), (202, 197, 185), (222, 218, 207), (236, 233, 224), (245, 243, 236)], 11)
COOL = dense([(150, 152, 156), (172, 174, 178), (194, 196, 199), (212, 213, 215)], 7)       # the white's cool-grey ticks
KN = dict(wb=0.80, lv=0.08, frost=0.5, griz=0.35, wg=0.08, tick=-1.0, jit=0.5, black=0.16)     # the striped coat's knobs (lv, black: the black's lift and grain, for stylecheck's flat)
ROLLS = ("body roll", "abdomen roll", "rump roll")
CLAW = [(128, 118, 104), (166, 156, 138), (198, 190, 172)]


def skunk_painter(rig, variant, kit, seed):
    """variant: narrow (striped-adult1), broad (striped-adult2), spotted."""
    # the striped skunk's white two steps short of the brightest (run f3-9: with the grain, the ragged edges and the rolled caps the
    # skins' loc stood above vanilla's band; the white against the black is most of it)
    WHITE = WHITE_ALL if variant == "spotted" else WHITE_ALL[:-2]
    H = np.linalg.inv(rig.matrices()["head"])
    spotted = variant == "spotted"
    hsz = rig.parts["head"]["size"]
    tails = [n for n in rig.order if n.startswith("tail") and "fur" not in n]
    xs = {n: rig.point(n, (0, 0, 0))[0] for n in ("neck", "body", "abdomen", "rump")}
    xtail = rig.point(tails[0], (0, 0, 0))[0] if tails else xs["rump"] + 2.0

    M0 = rig.matrices()
    # the back line: the highest top edge of the trunk boxes at each x (the spotted coat's stripes follow it, not each box's own top,
    # so they run on unbroken from box to box)
    _gx = np.linspace(-2, 16, 181)
    _gy = np.full_like(_gx, -9.0)
    for _n in ("neck", "body", "abdomen", "rump"):
        _sz = rig.parts[_n]["size"]
        _e = np.array([(M0[_n] @ [u * _sz[0], _sz[1], _sz[2] / 2, 1])[:2] for u in np.linspace(0, 1, 21)])
        _o = np.argsort(_e[:, 0])
        _y = np.interp(_gx, _e[_o, 0], _e[_o, 1], left=-9, right=-9)
        _gy = np.maximum(_gy, _y)

    _jr = np.random.default_rng([seed, 4241])
    JIT = []
    for _k in range(2):
        _a = np.zeros((2, 64), int)
        for _sd in range(2):
            v = 0
            for _i in range(64):
                v = int(np.clip(v + (_jr.choice([-1, 1]) if _jr.random() < KN['jit'] else 0), -1, 1))
                _a[_sd, _i] = v
        JIT.append(_a)

    def backline(x):
        return np.interp(x, _gx, _gy)

    def dashes(key, x0, x1, top_):
        """One stripe's dashes along x as (start, length, nudge) rows, from a generator of its own (key), so neighbouring stripes and
        the two sides never line up. Lengths vary from one to four texels (the flank's shorter and more broken than the top's), the
        gaps too; toward the rump both shorten into spots."""
        r = np.random.default_rng([seed, 7919, key[0], key[1] + 1])
        out_, xc = [], x0 - r.uniform(0, 1.5)
        xr = xs["rump"]
        while xc < x1:
            hipf = float(smooth(xr - 0.8, xr + 0.6, xc))
            lo, hi = ((0.5, 2.0) if top_ else (0.5, 1.25)) if not kit else ((0.5, 2.0) if top_ else (0.5, 1.0))
            ln = r.uniform(lo, hi) * (1 - 0.5 * hipf)
            ln = max(0.5, round(ln * 2) / 2)                                          # whole texels, one to four
            gap = (r.uniform(0.5, 0.8) if not kit else 0.5) if top_ else r.uniform(0.75, 1.75)
            gap = max(0.5, round(gap * 2) / 2)
            # two texels high only on the adult's top stripes, and there only on the dashes three or more texels long
            hh = 0.5 if (top_ and not kit and ln >= 1.5) else 0.25
            out_.append((xc, ln, 0.25 * r.choice([-1, 0, 0, 1]), hh))
            xc += ln + gap
        return np.array(out_)

    _dash_cache = {}

    def spotcoat(x, d, z, top):
        """The spotted skunk's marks at model x and side z. d: on a top face the distance from the spine, on a side face the depth below
        the back line. Every mark is a straight lengthwise dash: on the adult's two top stripes two texels high, everywhere else (the
        flank, and all the kit's) one; dash lengths from one to four texels, each dash nudged up or down by up to half a texel, each
        stripe with its own spacing so neighbours never line up; the ends of the longer dashes a frosted column, so they taper.
        On top one stripe each side of the black spine, on the side one just under the back line, all clear of the box edges (run
        f3-5: marks bent over the edges read as maze glyphs; run f3-6: even, same-size bars in step read as a ladder of bricks)."""
        xa, xr, xn = xs["abdomen"], xs["rump"], xs["neck"]
        if top:
            # a black spine two texels wide or more between the pair, so the two sides' dashes never meet in a rung
            c, half, key, x0, x1 = (0.95, 0.5) if not kit else (0.85, 0.25), None, 0, xn - 1.3, xr + 1.4
            c, half = c
        else:
            c, half, key, x0, x1 = 1.0, 0.25, 1, xn - 1.0, xr + 1.8
        x = np.asarray(x, float)
        on = np.zeros(x.shape, bool)
        end = np.zeros(x.shape, bool)
        for sd in (-1, 1):
            k = (key, sd)
            if k not in _dash_cache:
                _dash_cache[k] = dashes(k, x0, x1, top)
            D = _dash_cache[k]
            sel = (np.sign(z) == sd) | ((z == 0) & (sd == 1))
            j = np.clip(np.searchsorted(D[:, 0], x, side="right") - 1, 0, len(D) - 1)
            st, ln, nu, hh = D[j, 0], D[j, 1], D[j, 2], D[j, 3]
            inside = (x >= st) & (x < st + ln)
            off = d - c - nu
            band = (off >= -hh) & (off < hh)
            m = sel & inside & band
            on |= m
            end |= m & (ln >= 1.5) & (np.minimum(x - st, st + ln - x) < 0.5)
        return on & ~end, end

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        x, y, z = P[..., 0], P[..., 1], P[..., 2] - 8
        dz = np.abs(z)
        side, top = f in ("north", "south"), f == "up"
        back = 1 if f == "south" else -1
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s = strokes(w, h, rng, slant=0.6 * back if side else 0, length=(2, 5), horizontal=top or f == "down", mix=0.3)

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        base = n.replace("L ", "").replace("R ", "")
        p = rig.parts[n]
        # glossy black: lighter on top, a sheen of brown-grey strokes, darkest low
        lv = 0.36 + 0.16 * smooth(2.0, 5.0, y) + 0.08 * top - 0.12 * (f == "down")
        put(True, ramp(BLACK, lv + (KN['black'] if not spotted else 0.12) * s + (KN['lv'] if not spotted else 0)))
        white = np.zeros((h, w), bool)
        if base in ("neck", "body", "abdomen", "rump", "crest") + ROLLS or base.startswith("fringe"):
            g = girth(t, p) if not base.startswith(("fringe", "crest")) else np.full((h, w), 9.0)
            if spotted:
                # a black animal with long wavy white stripes broken into dashes, running front to back (Spilogale gracilis): on each
                # side one along the back and one along the upper flank, a short third low on the shoulder; on the hips they break into
                # spots; a spot each side of the tail root. Stripes two texels wide, no crossbars; about 35-40% white from above.
                # (run f3-3: short hard bars running every way, with a ladder over the back, read as a maze or a zebra print)
                if base in ("neck", "body", "abdomen", "rump"):
                    on, end = spotcoat(x, dz if top else backline(x) - y, z, top)
                    ok = f in ("up", "north", "south")                                     # the boxes' ends black (they showed as bars)
                    white |= on & ok
                    soft_end = end & ok
            else:
                # a black animal: a white cap on the nape, parting over the shoulders into two white bands along the top of the back and
                # the upper flanks to the hips, black between them (the narrow coat) or almost none (broad); clean, nearly straight edges
                # (run f3-1: a coat white all over the back with ragged black blobs read as a cow or a panda)
                # run f3-8: the white was a flat block with straight edges. Now: one cap on the nape splitting into two stripes, a black
                # centre line widening toward the rump (behind the shoulders on the narrow coat, from mid-back on the broad), the
                # stripes tapering and fading toward the tail, the edge one texel ragged and frosted, the white grained like the black
                gw, gr, bo = {"narrow": (0.6, 0.6, 3.4), "broad": (0.0, 1.0, 3.5)}[variant]
                if kit:
                    gw, gr, bo = (0.45, 0.55, 2.9)
                along = smooth(xs["neck"] + 0.3, xs["neck"] + 2.2, x)               # 0 at the nape (one cap), 1 behind the shoulders
                # run f3-9: the black between the stripes widened to the tail root and read as a square hole in the rump. Now it opens
                # from mid-back to the hips and closes again to a point at the tail root, the two stripes converging over the rump
                xh, xt = xs["rump"] - 0.3, xtail
                split = smooth(xs["abdomen"] - 0.8, xh, x)                           # 0 at mid-back, 1 over the hips
                close = smooth(xh, xt, x)                                             # 0 over the hips, 1 at the tail root
                tail_ = close
                inner = (gw * along + gr * split) * (1 - close)
                outer = (1.3 + (bo - 1.3) * along) * (1 - (0.55 if not kit else 0.5) * close)
                if base in ("neck", "body", "abdomen", "rump") + ROLLS:
                    sd = (z >= 0).astype(int)
                    ti = np.clip(np.floor(x * 2).astype(int) + 8, 0, len(JIT[0]) - 1)
                    jo, ji = 0.5 * JIT[0][sd, ti], 0.5 * JIT[1][sd, ti]              # the edges a texel ragged, the two sides apart
                    oj = outer + jo
                    ij = np.where(inner > 0.15, inner + ji, inner)
                    white |= ((g > ij) | (ij < 0.05)) & (g < oj)
                    # the edge texels: about half the white's outer texels frosted grey-white, a third of the black's next to it grizzled
                    edge_in = white & ((oj - g < 0.5) | ((ij >= 0.05) & (g - ij < 0.5)))
                    edge_out = ~white & (((g - oj >= 0) & (g - oj < 0.5)) | ((ij >= 0.25) & (ij - g >= 0) & (ij - g < 0.5)))
                    frost = edge_in & (rng.random((h, w)) < KN['frost'])
                    grizzle = edge_out & (rng.random((h, w)) < KN['griz']) & (f != "down")
                    fall = np.clip(g / np.maximum(oj, 0.5), 0, 1)                    # 0 on the spine, 1 at the edge
                    wv = KN['wb'] - 0.22 * fall - 0.18 * tail_ + KN['wg'] * s
        if not spotted and base in ("neck", "body", "abdomen", "rump") + ROLLS:
            put(white, ramp(WHITE, np.clip(wv - 0.25 * (f == "down"), 0, 1)))
            # soft cool-grey ticks: the darkest strokes of the grain
            put(white & (s < KN['tick']), ramp(COOL, np.clip(0.75 + 0.3 * s - 0.3 * fall, 0, 1)))
            put(frost, ramp(WHITE, np.clip(0.18 + 0.12 * s, 0, 1)))
            put(grizzle, ramp(BLACK, np.clip(0.85 + 0.15 * s, 0, 1)))
            # texels no one sees, painted flat (stylecheck: their detail and their seams in the atlas lifted loc out of band): the
            # middle of a trunk box's top under its rolled cap, and the abdomen's rear end inside the rump below its top row
            if f == "up" and base in ("body", "abdomen", "rump") and f"{base} roll" in rig.parts:
                cap = rig.parts[f"{base} roll"]["size"][2] / 2 - 0.25
                under = np.abs(F[..., 2] - 0.5) * p["size"][2] < cap
                put(under, ramp(WHITE, 0.6 + 0.06 * s))
            if f == "east" and base == "abdomen" and "abdomen roll" in rig.parts:
                put(F[..., 1] < 0.85, ramp(BLACK, 0.40 + 0.12 * s))
            if f == "west" and base == "body" and "body roll" in rig.parts:              # the chest's front behind the neck
                nw_ = rig.parts["neck"]["size"][2]
                put((dz < nw_ / 2 - 0.25) & (F[..., 1] > 0.3), ramp(BLACK, 0.40 + 0.12 * s))
        else:
            put(white, ramp(WHITE, 0.66 + 0.10 * s - 0.25 * (f == "down")))
        if spotted and base in ("neck", "body", "abdomen", "rump"):
            put(soft_end, ramp(WHITE, np.clip(0.05 + 0.10 * s, 0, 1)))
        if False and spotted and white.any():                                     # run f3-5: the frosted ring blurred the bars into blocks
            # the stripes' edges frosted as the striped plume's: about half the texels round them a soft grey-white
            rg = np.zeros_like(white)
            rg[1:] |= white[:-1]; rg[:-1] |= white[1:]; rg[:, 1:] |= white[:, :-1]; rg[:, :-1] |= white[:, 1:]
            put(rg & ~white & (s > 0.35), ramp(WHITE, np.clip(0.05 + 0.10 * s, 0, 1)))
        if base.startswith("fringe"):
            low = 1 - F[..., 1]
            put(True, ramp(BLACK, 0.30 + 0.12 * (1 - low) + 0.25 * s))
            out[..., 3] = ragged(t, 2, rng)
            if side:
                lx = [rig.parts[k]["pivot"][0] for k in ("L front shin", "L back shin")]
                near = np.minimum(np.abs(x - lx[0] + 0.1), np.abs(x - lx[1] - 0.2))
                out[..., 3] = np.where((near < 1.0) & (low > 0.45), 0, out[..., 3])
        if base == "crest":
            # the hair standing over the hips: white where the stripes join (broad, kit), the black spine between them (narrow)
            put(True, ramp(WHITE, 0.62 + 0.12 * s) if variant == "broad" and not kit else ramp(BLACK, 0.55 + 0.15 * s))
            out[..., 3] = ragged(t, 2, rng, edge="top")
            if variant == "broad" and not kit:
                # run f3-5: the stray dark texel on the white saddle was this plane: its ragged top left one texel standing above the
                # back, which the game shades dark from the side the plane faces away from. Hidden on the broad coat.
                out[..., 3] = 0
        # tail: black hair with white tips in streaks running along it, the white on top running on from the stripes, the outer edge
        # frosted and ragged in tufts, the tip frosted white (striped); black with a big white tip (spotted)
        if base.startswith("tail"):
            fur = "fur" in base
            i = int(base.split()[2][0]) - 1 if fur else tails.index(base)
            nt = len(tails)
            along = (i + F[..., 0]) / nt
            sl = strokes(w, h, rng, length=(3, 7), horizontal=True, mix=0.2)
            put(True, ramp(BLACK, 0.40 + 0.14 * sl))
            if fur:
                e = np.abs((F[..., 2] if f == "up" else F[..., 1]) - 0.5) * 2         # 0 at the axis, 1 at the edge
                upper = (F[..., 1] - 0.5) * 2 if f == "north" else np.zeros((h, w))
            else:
                e = np.zeros((h, w)) if f in ("up", "down") else np.abs(F[..., 1] - 0.5) * 2
                upper = (F[..., 1] - 0.5) * 2 if side else (np.ones((h, w)) if top else -np.ones((h, w)))
            if spotted:
                put(along + 0.12 * sl > 0.66, ramp(WHITE, 0.58 + 0.3 * sl))
                put((e + 0.5 * sl > 0.92) & (along > 0.3), ramp(BLACK, 0.75 + 0.25 * sl))
            else:
                # black, a clean white streak down the top running on from the stripes, the hair tips frosted grey-white at the edge and
                # the tip (run f3-1: a jumble of white and black planes read as quills)
                # run f3-2: the streak read as white tiles with black grout (the cores' dark end faces and the black of the standing
                # plane above the core top showed at every joint); now the streak runs on unbroken over the joints, its edges frosted
                put(True, ramp(BLACK, 0.42 + 0.10 * sl))
                streak = along < 0.9 - 0.05 * sl
                core = rig.parts[tails[i]]["size"]
                WS = ramp(WHITE, 0.62 + 0.05 * sl)                                      # the streak
                FR = ramp(WHITE, np.clip(0.08 + 0.12 * sl, 0, 1))                       # its frosted fringe, a soft grey-white
                if fur and f == "up":
                    put(streak & (e + 0.08 * sl < 0.30), WS)
                if fur and f == "north":
                    fw = rig.parts[f"tail fur {i + 1}b"]["size"][1]
                    ct = core[1] / fw                                                   # the core top, as a fraction of the plane's half
                    put(streak & (upper > ct - 0.05), WS)
                if not fur and top:
                    put(streak, WS)
                    put(streak & (np.abs(F[..., 2] - 0.5) * 2 > 1 - 2.0 / max(h, 2)), FR)
                if not fur and side:
                    put(streak & (F[..., 1] > 1 - 1.0 / max(h, 1)), FR)
                if not fur and f in ("east", "west"):
                    put(streak & (F[..., 1] > 0.2), WS)
                    put(streak & (F[..., 1] > 0.2) & (np.abs(F[..., 2] - 0.5) * 2 > 1 - 2.0 / max(w, 2)), FR)
                if fur:
                    rim = e > 1 - 2.0 / max(3, h if f == "north" else h)
                    put(rim & (sl > 0.05), ramp(BLACK, 0.92))                                    # frosted tips: grey ...
                    put(rim & (sl > 0.45), ramp(WHITE, 0.25 + 0.1 * sl))                        # ... and a few whiter
                put((along + 0.06 * sl > 0.88) & (sl > -0.1), ramp(WHITE, 0.35 + 0.15 * sl))     # the frosted tip
                if f == "down":
                    put(True, ramp(BLACK, 0.30 + 0.10 * sl))
            if fur:
                # soft ragged edges: locks of hair one texel short in runs of two or three columns, the tip rounded
                rows = np.arange(h)[:, None]

                def runs():
                    out_, c = [], 0
                    while len(out_) < w:
                        out_ += [c] * int(rng.integers(2, 4))
                        c = 1 - c if rng.random() < 0.7 else c
                    return np.array(out_[:w])
                al = np.where((rows < runs()[None]) | (rows >= h - runs()[None]), 0, 255)
                if i == nt - 1:
                    al = np.where((F[..., 0] > 0.82) & (e > 0.55) | (F[..., 0] > 0.93) & (e > 0.25), 0, al)
                if i == 0:
                    al = np.where((F[..., 0] < 0.3) & (e > 0.55), 0, al)
                out[..., 3] = al
        # legs black, the feet a little browner; long pale front claws
        if any(k in base for k in ("leg", "shin", "feet")):
            put(True, ramp(BLACK, 0.30 + 0.28 * s + 0.10 * (F[..., 0] < 0.3) - 0.08 * (F[..., 0] > 0.8)))
            if "feet" in base:
                put(True, ramp(BLACK, 0.22 + 0.25 * s + 0.15 * top))
        if base == "front claws":
            put(True, ramp(CLAW, np.clip(1 - F[..., 0], 0, 1) * 0.8 + 0.1))
            out[..., 3] = np.where(np.arange(h)[:, None] % 2 == 0, 255, 0) if h > 1 else 255
        # head: black, the white blaze up the middle of the face to the crown cap (striped); white spots (spotted)
        if base in ("head", "mouth", "jaw", "nose", "ear", "cheek"):
            q = P @ H[:3, :3].T + H[:3, 3]
            hx, hy = q[..., 0], q[..., 1]
            put(True, ramp(BLACK, 0.48 + 0.26 * s) if not kit else ramp(BLACK, 0.74 + 0.12 * s))     # the kits' face browner, so the eye reads
            eye_y = (hy > hsz[1] * 0.42) & (hy < hsz[1] * 0.42 + 0.5)
            if base == "head":
                if side:
                    put((hx < 0.5) & eye_y, (6, 5, 7))
                    put((hx < 0.5) & (hy > hsz[1] * 0.42 + 0.5) & (hy < hsz[1] * 0.42 + 1.0), (96, 88, 88))      # a lit brow over the eye
                    put((hx > 0.5) & (hx < 1.0) & eye_y, (70, 62, 62))
                    if spotted:
                        put((hx > hsz[0] - 1.0) & (hx < hsz[0] - 0.05) & (hy > hsz[1] * 0.55) & (hy < hsz[1] * 0.55 + 0.9),
                            ramp(WHITE, 0.66 + 0.1 * s))                                                  # the patch below the ear
                if f == "west":
                    put((dz > hsz[2] / 2 - 0.5) & eye_y, (6, 5, 7))
                    put((dz < 0.45) & (hy > hsz[1] * 0.25), ramp(WHITE, 0.66 + 0.1 * s))                    # blaze
                    if spotted:
                        put((dz < 0.55) & (hy > hsz[1] * 0.6), ramp(WHITE, 0.66 + 0.1 * s))               # the forehead spot
                        put((dz < 0.5) & (hy <= hsz[1] * 0.55), ramp(BLACK, 0.5 + 0.2 * s))
                if top:
                    if spotted:
                        put((hx < 0.7) & (dz < 0.55), ramp(WHITE, 0.66 + 0.1 * s))
                    else:
                        put((dz < 0.45) | (hx > 1.3) & (dz < 0.6 + 0.5 * smooth(1.3, 2.4, hx)), ramp(WHITE, 0.68 + 0.1 * s))
                if f == "east" and not spotted:
                    put((dz < 1.1) & (hy > hsz[1] * 0.45), ramp(WHITE, 0.68 + 0.1 * s))
            if base == "mouth":
                put(True, ramp(BLACK, 0.45 + 0.25 * s))
                if top and not spotted:
                    put((dz < 0.4) & (F[..., 0] > 0.35), ramp(WHITE, 0.62 + 0.1 * s))
                if spotted and side:
                    put((F[..., 0] > 0.55) & (F[..., 1] > 0.5), ramp(WHITE, 0.55 + 0.3 * s))                 # the spot below the eye
            if base == "nose":
                put(True, (20, 17, 19))
                if top:
                    put(True, (58, 50, 52))
            if base == "jaw":
                put(True, ramp(BLACK, 0.40 + 0.2 * s))
            if base == "ear":
                put(True, ramp(BLACK, 0.55 + 0.2 * s))
                if f == "west" or top:
                    put(True, ramp(BLACK, 0.75 + 0.2 * s))
            if base == "cheek":
                put(True, ramp(BLACK, 0.52 + 0.3 * s))
                free = F[..., 2] if n[0] == "L" else 1 - F[..., 2]
                cut = np.array([0, 0.34, 0.67, 0.34, 0, 0.34])[np.arange(h) % 6][:, None]
                out[..., 3] = np.where(free > 1 - cut, 0, 255)
        return out
    return paint


GRIZ = dense([(28, 26, 27), (48, 45, 46), (72, 69, 69), (98, 95, 93), (126, 123, 119), (154, 151, 146), (182, 179, 172), (208, 205, 198), (228, 226, 220)], 17)
OBLACK = [(14, 13, 15), (22, 20, 23), (32, 29, 32), (44, 40, 43), (58, 53, 56)]
FACE = dense([(176, 170, 160), (198, 193, 183), (218, 214, 205), (234, 231, 223), (244, 242, 236)], 9)
PINK = [(150, 100, 102), (178, 124, 124), (202, 150, 148), (222, 178, 172)]


def opossum_painter(rig, kit, seed):
    H = np.linalg.inv(rig.matrices()["head"])
    hsz = rig.parts["head"]["size"]
    tails = [n for n in rig.order if n.startswith("tail")]

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        x, y, z = P[..., 0], P[..., 1], P[..., 2] - 8
        dz = np.abs(z)
        side, top = f in ("north", "south"), f == "up"
        back = 1 if f == "south" else -1
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s = strokes(w, h, rng, slant=0.8 * back if side else 0, length=(2, 5), horizontal=top or f == "down", mix=0.3)
        if kit:
            # the joey's coat (run f3-7: the adult's harsh grizzle of white dashes): a fine soft speckle, texel by texel, at half the
            # adult's contrast; no long white hair
            s = 0.5 * (rng.random((h, w)) * 2 - 1)

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        base = n.replace("L ", "").replace("R ", "")
        p = rig.parts[n]
        # grizzled grey: whitish underfur through dark-tipped guard hair; darker down the spine line and the lower flanks and legs,
        # paler on the shoulders and the neck; long white hair tips in strokes
        trunk = ("neck", "body", "abdomen", "rump", "body roll", "abdomen roll")
        if base in trunk or base.startswith(("fringe", "cape", "crest")):
            g = girth(t, p) if base in trunk else np.full((h, w), 2.5)
            # (run f3-4: the lower flanks went near black in blotches; now darker grey at most)
            lv = 0.52 + 0.08 * smooth(1.2, 3.0, g) - 0.12 * smooth(3.6, 5.6, g) + 0.08 * (base == "neck") - 0.08 * (g < 0.7)
            put(True, ramp(GRIZ, lv + (0.15 - 0.04 * smooth(3.6, 5.6, g)) * s))
            hair = (rng.random((h, w)) < 0.05) & (g < 3.6) & (not kit)
            put(hair & (s > 0.2), ramp(GRIZ, 0.90 + 0.08 * s))
            if f == "down":
                put(True, ramp(GRIZ, 0.30 + 0.3 * s))
            if base == "neck" and (f in ("west", "down") or side):
                put((y < 3.1 + 0.5 * s) | (f == "west"), ramp(FACE, 0.30 + 0.35 * s))
        if base.startswith(("fringe", "cape", "crest")):
            low = 1 - F[..., 1]
            if base.startswith("fringe"):
                put(True, ramp(GRIZ, 0.44 + 0.14 * (1 - low) + 0.14 * s))
            else:
                put(True, ramp(GRIZ, 0.58 + 0.25 * s))
            put((rng.random((h, w)) < 0.15) & (low > 0.5 if not base.startswith("crest") else low < 0.5),
                ramp(GRIZ, (0.92 if not kit else 0.68) + 0.08 * s))                       # white tips (the joey's soft)
            out[..., 3] = ragged(t, 3, rng, edge="top" if base.startswith("crest") else "bottom")
            if side and base.startswith("fringe"):
                lx = [rig.parts[k]["pivot"][0] for k in ("L front shin", "L back shin")]
                near = np.minimum(np.abs(x - lx[0] + 0.1), np.abs(x - lx[1] - 0.2))
                out[..., 3] = np.where((near < 1.0) & (low > 0.45), 0, out[..., 3])
        if any(k in base for k in ("leg", "shin", "feet")):
            # the legs black from the elbow and the knee down, with a clean edge (one texel of dark grey between), the coat's grey
            # above it over shoulder and thigh; pale pink feet (run f3-4: black blotches ran up onto the flanks and haunches)
            put(True, ramp(OBLACK, 0.40 + 0.25 * s + 0.12 * (F[..., 0] < 0.3)))
            if "leg" in base:
                ye = rig.parts[n.replace("leg", "shin")]["pivot"][1] - 0.15              # the elbow / knee: the slab grey to its last texel
                put(y > ye, ramp(GRIZ, 0.22 + 0.06 * s))                                  # the soft edge: dark grey
                put(y > ye + 0.5, ramp(GRIZ, 0.46 + 0.12 * s + 0.08 * smooth(ye + 0.5, ye + 2.5, y)))   # the flank's grey
            if "feet" in base:
                put(True, ramp(PINK, 0.62 + 0.15 * s + 0.15 * top - 0.25 * (f == "down")))
                if top or f == "west":
                    toes = (np.arange(w)[None] % 2 == 0) if f == "west" else ((F[..., 0] < 0.4) & (np.arange(h)[:, None] % 2 == 0))
                    put(toes, ramp(PINK, 0.88 + 0.1 * s))
                if side or f == "east":
                    put(F[..., 1] > 0.75, ramp(OBLACK, 0.7))                               # the black of the leg runs onto the foot's top edge
        if base.startswith("tail"):
            i = tails.index(base)
            along = (i + F[..., 0]) / len(tails)
            put(True, ramp(PINK, 0.55 + 0.25 * s - 0.15 * (f == "down") + 0.1 * top))
            put(along + 0.08 * s < 0.30, ramp(OBLACK, 0.40 + 0.3 * s))                             # the black root, a ragged end
            put((along < 0.12), ramp(GRIZ, 0.35 + 0.4 * s))
            put((np.floor(F[..., 0] * w) % 2 == 1) & (along > 0.3), ramp(PINK, 0.30 + 0.2 * s))   # ring scales
        if base in ("head", "mouth", "snout", "jaw", "nose", "ear", "cheek"):
            q = P @ H[:3, :3].T + H[:3, 3]
            hx, hy = q[..., 0], q[..., 1]
            put(True, ramp(FACE, 0.55 + 0.4 * s))
            if base == "head":
                eye_y = (hy > hsz[1] * 0.45) & (hy < hsz[1] * 0.45 + 0.5)
                if side:
                    put(hx > 1.4 + 0.4 * s, ramp(GRIZ, 0.62 + 0.35 * s))                                  # the grey crown behind
                    if not kit:
                        put((hx < 1.0) & (hy > hsz[1] * 0.45 - 0.5) & (hy < hsz[1] * 0.45 + 1.0), ramp(OBLACK, 0.85 + 0.2 * s))   # dark ring
                    put((hx < 0.5) & eye_y, (8, 7, 9))
                    if not kit:
                        put((hx < 0.5) & (hy > hsz[1] * 0.45 + 0.5) & (hy < hsz[1] * 0.45 + 1.0), (32, 30, 33))
                    else:
                        put((hx < 1.0) & (hy > hsz[1] * 0.45 - 0.5) & (hy < hsz[1] * 0.45 + 1.0) & ~((hx < 0.5) & eye_y), ramp(GRIZ, 0.55 + 0.1 * s))
                if f == "west":
                    put((dz > hsz[2] / 2 - 0.5) & eye_y, (8, 7, 9))
                    if not kit:
                        put((dz > hsz[2] / 2 - 1.0) & (dz <= hsz[2] / 2 - 0.5) & eye_y, ramp(OBLACK, 0.9))
                    put(hy > hsz[1] - 0.5, ramp(GRIZ, 0.75 + 0.2 * s))
                if top:
                    put(hx > 0.9 + 0.5 * s - 0.6 * smooth(0, 1.2, dz), ramp(GRIZ, 0.60 + 0.35 * s))         # grey crown, the white face a V into it
                    put((dz < 0.5) & (hx < 2.0), ramp(GRIZ, 0.45 + 0.3 * s))                               # a dark line up the forehead
                if f == "east":
                    put(True, ramp(GRIZ, 0.55 + 0.4 * s))
                if f == "down":
                    put(True, ramp(FACE, 0.30 + 0.3 * s))
            if base in ("mouth", "snout"):
                put(True, ramp(FACE, 0.65 + 0.35 * s))
                if top:
                    put(dz < 0.5, ramp(FACE, 0.40 + 0.3 * s))
                if side:
                    put(F[..., 1] < 0.3, ramp(FACE, 0.35 + 0.3 * s))
            if base == "nose":
                put(True, ramp(PINK, 0.65 + 0.2 * s))
                if f == "west":
                    put((F[..., 1] < 0.5) & (np.abs(F[..., 2] - 0.5) > 0.2), (96, 58, 62))
            if base == "jaw":
                put(True, ramp(FACE, 0.30 + 0.3 * s))
                if side:
                    put(F[..., 1] > 0.6, ramp(PINK, 0.35 + 0.2 * s))                                   # the lip line
            if base == "ear":
                put(True, ramp(OBLACK, 0.55 + 0.3 * s))
                put(F[..., 1] > 0.78, ramp(FACE, 0.45 + 0.3 * s))                                         # pale rim
                if f == "west":
                    put((F[..., 1] < 0.6) & (np.abs(F[..., 2] - 0.5) < 0.25), (98, 70, 74))
                if f in ("west", "east"):                                                                    # round: corners cut
                    out[..., 3] = np.where((F[..., 1] > 0.8) & (np.abs(F[..., 2] - 0.5) > 0.3), 0, 255)
                if side:
                    out[..., 3] = np.where(F[..., 1] > 0.8, 0, 255)
                if top:
                    out[..., 3] = np.where(np.abs(F[..., 2] - 0.5) > 0.3, 0, 255)
            if base == "cheek":
                put(True, ramp(FACE, 0.55 + 0.4 * s))
                free = F[..., 2] if n[0] == "L" else 1 - F[..., 2]
                cut = np.array([0, 0.34, 0.67, 0.34, 0, 0.34])[np.arange(h) % 6][:, None]
                out[..., 3] = np.where(free > 1 - cut, 0, 255)
        return out
    return paint


# ---------------------------------------------------------------- build

# file: (kind, shape name, parts, skins {png: painter args})
MODELS = {
    "skunk/adult": (lambda: skunk_parts(False), {"skunk/striped-adult1": ("narrow", 31), "skunk/striped-adult2": ("broad", 32)}),
    "skunk/baby": (lambda: skunk_parts(True), {"skunk/striped-baby": ("narrow", 33)}),
    "skunk/spotted-adult": (lambda: skunk_parts(False, True), {"skunk/spotted-adult": ("spotted", 34)}),
    "skunk/spotted-baby": (lambda: skunk_parts(True, True), {"skunk/spotted-baby": ("spotted", 35)}),
    "opossum/adult": (lambda: opossum_parts(False), {"opossum/adult": (None, 36)}),
    "opossum/baby": (lambda: opossum_parts(True), {"opossum/baby": (None, 37)}),
}


def build(name):
    mk, skins = MODELS[name]
    rig = L.Rig(mk())
    at = L.Atlas(rig)
    kit = name.endswith("baby")
    imgs = {}
    for png, (variant, seed) in skins.items():
        pt = opossum_painter(rig, kit, seed) if name.startswith("opossum") else skunk_painter(rig, variant, kit, seed)
        imgs[png] = at.image(pt)
    return rig, at, imgs


def main(only=None, anims=True, shapes=True):
    """shapes=False (SKOP_TEX_ONLY=1): the skins only, onto the shapes already written (the atlas does not depend on the paint)."""
    from make_skunkopossum_f3anim import animations
    out = {}
    for name in MODELS:
        if only and name not in only:
            continue
        rig, at, imgs = build(name)
        first = next(iter(imgs))
        an = animations(rig, name) if anims and shapes else []
        shape = rig.shape(at, f"{D}:entity/animal/{first}", an)
        for png, img in imgs.items():
            (TEX / png).parent.mkdir(parents=True, exist_ok=True)
            img.save(TEX / f"{png}.png")
        if shapes:
            L.save(shape, SHAPES / f"{name}.json")
        c = np.concatenate([v for k, v in rig.corners().items() if min(rig.parts[k]["size"]) > 0])
        print(name, "skin", next(iter(imgs.values())).size, "boxes", len(rig.order), "low", c[:, 1].min().round(2), "high", c[:, 1].max().round(2),
              "x", c[:, 0].min().round(2), c[:, 0].max().round(2))
        out[name] = shape
    return out


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None, shapes=not os.environ.get("SKOP_TEX_ONLY"))
