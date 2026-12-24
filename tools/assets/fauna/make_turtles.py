"""West Coast turtles: the Mojave desert tortoise (Gopherus agassizii) and the western pond turtle (Actinemys marmorata north,
A. pallida south): shapes, animations and skins (docs/reviews/graphics/turtles-r1.md; brief docs/reviews/graphics/FAUNA-2026-12-14.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_turtles.py          # shapes and skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_turtles_entity.py   # entities, creature items, lang (then merge_lang.py)
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_turtles_sheet.py    # offline sheets (reference/, untracked)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/reptile/{deserttortoise,pondturtle}-{adult,baby}.json
    textures/entity/animal/reptile/{deserttortoise,pondturtle}-{adult,baby}.png

Vanilla has no turtle, so the rig is built here as vanilla builds its small animals (hare 18 boxes, fox 19): few large boxes, a skin at
2 texels per voxel. 19 boxes (one an invisible pivot):

    body (pivot) > plastron, gular (tortoise), rim, mid, upper (tortoise), cap        the shell: a stepped dome of overlapping tiers
                 > neck > head > snout                                               withdraws into the shell (hide, sleep)
                 > armL/R > handL/R, legL/R > footL/R, tail

The dome: the rim (the marginal scutes, widest and lowest) under a mid tier that overhangs it at the front (the head opening's roof),
then narrower tiers up to the cap. No two faces are coplanar (each tier overlaps the next by 0.1 voxel).

Skins are painted from 3D: every texel of every face is turned into its point on the rest-pose model and coloured from that point.
The scutes come from one shell map (vertebral and costal scutes on the top in a projected plan, marginals by azimuth round the edge),
so seams and growth rings run across the tiers' box edges. Real sizes: the shapes are built at a convenient voxel scale (shell 12.2
voxels for the tortoise, 10.2 for the pond turtle) and the entity's client size scales them to the real animal (make_turtles_entity).
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402
from make_turtles_lib import (El, LEFT, RIGHT, NORMAL, PPV, S, C, bump, smooth, keyframes, face_points, face_rect, srgb,  # noqa: E402
                              vnoise, stepped_jitter, pack, to_shape, mirror_box)

SHAPES_DIR = CONTENT / "shapes" / "entity" / "animal" / "reptile"
TEX_DIR = CONTENT / "textures" / "entity" / "animal" / "reptile"
TEX_PREFIX = f"{CONTENT_DOMAIN}:entity/animal/reptile"
KINDS = ("deserttortoise-adult", "deserttortoise-baby", "pondturtle-adult", "pondturtle-baby")


# ---------------------------------------------------------------- rigs

def sided(E, name, parent_of, box, origin, rot, part):
    """A left element (+z, as given) and its mirror on the right; parent_of(side) names the parent; rot is the left side's."""
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        b = box if side == LEFT else mirror_box(box)
        o = origin if side == LEFT else (origin[0], origin[1], -origin[2])
        r = rot if side == LEFT else (-rot[0], -rot[1], rot[2])
        E.append(El(name + sfx, parent_of(sfx), b, o, part, rot=r))


def tier(E, name, x0, x1, y0, y1, hw, end_dx, end_hw, end_drop=0.0):
    """One tier of the dome as two overlapping boxes: the full-width middle and a narrower, longer one, so the plan has cut corners
    (an octagon: the shell reads oval from above, not as a table). end_dx: one cut, or (front, rear) cuts (a longer front cut rounds
    the front corners). The longer box sits 0.08 lower at the top and 0.08 higher at the bottom (no coplanar faces)."""
    fdx, rdx = end_dx if isinstance(end_dx, tuple) else (end_dx, end_dx)
    E.append(El(name, "body", (x0 + fdx, x1 - rdx, y0, y1, -hw, hw), part="shell"))
    E.append(El(name + "End", "body", (x0, x1, y0 + 0.08, y1 - 0.08 - end_drop, -end_hw, end_hw), part="shell"))


def q(v, step=0.25):
    return round(v / step) * step


def stack(E, yb, top, tiers):
    """The carapace as a domed stack (fauna defect checklist items 1 and 10, coordinator's r1 verdict): a wide base (the marginals),
    a middle tier inset about one texel at the sides, and a narrower cap, each tier overlapping the one below by 0.05 (no coplanar
    faces), each with cut corners (tier()). tiers: (t0, t1, x0, x1, half width, (front cut, rear cut), end half width) with t the
    fraction of the shell's height. The ledges are painted in the side colour (paint_shell), so the steps fade in a 3/4 view."""
    names = ["rim", "mid", "cap"][:len(tiers) - 1] + ["cap"]   # the top tier is always "cap" (no ledge darkening)
    for i, (t0, t1, x0, x1, w, cuts, ew, *drop) in enumerate(tiers):
        y0 = yb + (top - yb) * t0 - (0.05 if i else 0.0)
        y1 = yb + (top - yb) * t1 + (0.05 if i < len(tiers) - 1 else 0.0)
        tier(E, names[i], x0, x1, y0, y1, w, cuts, ew, drop[0] if drop else 0.0)
    return tiers[0][2]


def tortoise(baby=False):
    """Gopherus agassizii. Adult: a high dome (height 0.44 of the shell length, width 0.74), the gular horn of the plastron under the
    neck, flattened forelegs angled out and forward (big scales on the front), columnar hind legs with stump feet, a short tail.
    Hatchling: a rounder, lower shell (width 0.85), a big head, thick short legs."""
    E = []
    add = lambda *a, **k: E.append(El(*a, **k))
    zw = 1.12 if baby else 1.0          # hatchling shell: as wide as it is long, nearly
    yh = 0.86 if baby else 1.0          # and lower
    hs = 1.3 if baby else 1.0           # head scale
    top = 1.0 + 5.35 * yh
    add("body", None, (3.0, 15.2, 1.0, top, -4.5 * zw, 4.5 * zw), (9.0, 1.0, 0.0), faces=())
    add("plastron", "body", (3.5, 14.5, 1.0, 1.85, -3.7 * zw, 3.7 * zw), part="plastron")
    if not baby:
        add("gular", "body", (2.3, 3.6, 1.15, 1.85, -1.2, 1.2), part="plastron")
    # the dome: a wide base (the marginals), a middle tier one texel in at the sides, a cap 0.75 in; the base flares a little past
    # the middle tier at the rear, and two thin plates flare the marginals over the neck and the tail
    W = 4.5 * zw
    # three tiers (methodology review 5: a dome needs three or more tiers of shrinking footprint; run 6's two read as a crate on a
    # crate): base 100 %, middle 78 %, top 50 % of the footprint, each inset on all four sides and each thinner than the one below;
    # each tier's longer, narrower box sits one texel lower (g: one texel of the hatchling's coarse grid is a voxel of this rig), and
    # the top tier's corners are cut by 1 voxel. The side profile follows the photo overlay (deserttortoise_side2.jpg, turtles-r1.md):
    # the highest point a little ahead of the middle, the front ending higher than the rear (the nuchal over the head opening).
    # (the hatchling's shell is about 4 texels high on its coarse grid: tiers of 2, 1 and 1 texels, only the base's ends lowered)
    g = 2.0 if baby else 1.0
    # run 7: the base walls lowered by a quarter (0.62 to 0.47 of the height), the middle tier carrying it and a little longer
    # (4.3-14.4) so the outline stays on the overlay's curve
    t1, t2, d2 = (0.47, 0.84, 0.5) if not baby else (0.5, 0.75, 0.0)
    rim_x0 = stack(E, 1.7, top, [(0.0, t1, 3.6, 15.5, W, (0.5 * g, 0.9 * g), 0.8 * W, 0.5 * g),
                                 (t1, t2, 4.3 if not baby else 4.5, 14.4 if not baby else 14.0, 0.78 * W, (0.5 * g, 0.6 * g), 0.58 * W, d2),
                                 (t2, 1.0, 6.2, 12.2, 0.5 * W, (1.0, 1.0), 0.5 * W - 1.0, d2)])
    # neck and head: the neck held a little up (rz -6), the head level on it; the head big and blunt, the snout a smaller block in
    # front and below (the beak)
    ny0, ny1 = 2.0, 3.7
    add("neck", "body", (1.4, 5.0, ny0, ny1, -1.05 * hs, 1.05 * hs), (4.6, 2.85, 0.0), "neck", rot=(0, 0, -6))
    # head and snout sized in whole texels (half voxels), so the eye and the mouth line land on texel rows
    # the snout one voxel narrower than the head and a voxel lower at the front (a tapered beak, not a box)
    hl, hh, hw2, sl, sh_, sw = (2.5, 2.0, 1.25, 1.0, 1.0, 0.75) if not baby else (3.0, 2.5, 1.5, 1.0, 1.5, 1.0)
    hx0 = 1.7 - hl
    # the head's top front edge cut one texel back (a crown on a lower head block), so the head steps down to a beaked front
    add("head", "neck", (hx0, 1.7, 2.35, 2.35 + hh - 0.5, -hw2, hw2), (1.4, 3.2, 0.0), "head", rot=(0, 0, 4))
    add("crown", "head", (hx0 + 0.5, 1.7, 2.35 + hh - 0.5, 2.35 + hh, -hw2, hw2), part="head")
    add("snout", "head", (hx0 - sl, hx0, 2.45, 2.45 + sh_, -sw, sw), part="snout")
    # forelegs: broad and flattened front to back, angled out (rx) and a little forward (rz); the foot levelled under them
    lw = 1.15 if baby else 1.0
    sided(E, "arm", lambda s: "body", (3.95, 3.95 + 1.5 * lw, 0.55, 3.0, 2.9 * zw, 2.9 * zw + 1.8 * lw), (4.7, 2.8, 3.6 * zw), (-14, 0, -8), "arm")
    sided(E, "hand", lambda s: "arm" + s, (3.4, 3.4 + 2.2 * lw, 0.0, 1.0, 3.1 * zw, 3.1 * zw + 1.9 * lw), (4.5, 0.4, 4.0 * zw), (14, 0, 8), "hand")
    # hind legs: columns under the rear of the shell, stump feet
    sided(E, "leg", lambda s: "body", (12.2, 12.2 + 2.0 * lw, 0.45, 2.7, 2.5 * zw, 2.5 * zw + 1.8 * lw), (13.2, 2.4, 3.4 * zw), (-6, 0, 4), "leg")
    sided(E, "foot", lambda s: "leg" + s, (12.0, 12.0 + 2.5 * lw, 0.0, 0.6, 2.3 * zw, 2.3 * zw + 2.2 * lw), (13.2, 0.3, 3.4 * zw), (6, 0, -4), "foot")
    add("tail", "body", (14.7, 16.1 if not baby else 15.6, 1.3, 2.0, -0.45, 0.45), (14.7, 1.65, 0.0), "tail", rot=(0, 0, -22))
    # the draped scute map (tortoise_cells): vertebrals and costals between x0 and x1, the vertebrals vw either side of the midline,
    # a band of marginals mh high round the base, pw wide
    shell = dict(xc=9.1, half_len=6.1, hw=4.5 * zw, yb=1.7, H=top - 1.7, x_open=rim_x0, open_hw=2.7 * zw, open_top=1.7 + 0.38 * (top - 1.7),
                 x0=4.1, x1=15.0, vw=1.25 * zw, mh=1.5 if not baby else 1.0, pw=2.0 if not baby else 3.0)
    return E, shell


def pondturtle(baby=False):
    """Actinemys marmorata / pallida. Adult: a low oval shell (height 0.33 of the length, width 0.73), a thick neck and a medium head,
    the limbs sprawled a little with webbed feet, a longer tail. Hatchling: a round, keeled shell, a big head and a tail 0.3 of the
    shell."""
    E = []
    add = lambda *a, **k: E.append(El(*a, **k))
    zw = 1.18 if baby else 1.0
    hs = 1.3 if baby else 1.0
    top = 3.15 if not baby else 3.7   # run 7: the adult's carapace half a voxel lower (it stood too high); its tiers' top
    add("body", None, (2.6, 12.9, 0.6 if baby else 0.35, top, -3.75 * zw, 3.75 * zw), (7.5, 0.6, 0.0), faces=())
    py = 0.6 if baby else 0.35   # the adult's plastron a quarter voxel lower (with the lower top: the shell 0.28 of its length high)
    add("plastron", "body", (3.0, 12.2, py, py + 0.65, -3.05 * zw, 3.05 * zw), part="plastron")
    # a low, flat dome: base, middle and cap, the front corners well rounded (long front cuts)
    W = 3.75 * zw
    if not baby:
        rim_x0 = stack(E, 0.9, top, [(0.0, 0.40, 2.9, 12.9, W, (1.6, 1.0), 0.74 * W),
                                      (0.40, 0.75, 3.2, 12.5, W - 0.5, (1.6, 1.1), 0.74 * (W - 0.5)),
                                      (0.75, 1.0, 4.6, 11.4, W - 1.25, (1.1, 0.9), 0.7 * (W - 1.25))])
        # run 8: a low crown on the vertebral scutes, one texel over the cap (coordinator: the shell read as a flat slab at 0.28 of
        # its length; published carapace height 0.33-0.36). The side margins keep their height; with it the shell stands 3.3
        # over the plastron's 0.35, 0.33 of the 10-voxel length. Its plan from the photo overlay (pondturtle5.jpg): the dome's
        # high part runs about 5-10.5, a little ahead of the middle.
        tier(E, "ridge", 4.8, 10.8, top - 0.05, top + RIDGE, 1.0, (0.6, 0.8), 0.5)
    else:
        # the hatchling's shell more keeled (coordinator, run 6): on its coarse grid (one texel = 1.25 voxels of this rig) the tiers
        # are 7, 5 and 3 texels wide, their narrow boxes 5, 3 and 1, so the cap runs as a ridge along the middle
        t = 1.25 / 2
        rim_x0 = stack(E, 1.15, top, [(0.0, 0.45, 2.9, 12.9, W, (1.25, 1.25), 5 * t),
                                      (0.45, 0.75, 3.5, 12.4, 5 * t, (1.25, 1.25), 3 * t),
                                      (0.75, 1.0, 4.0, 11.8, 3 * t, (1.25, 1.25), 1 * t)])
    add("neck", "body", (1.3, 4.2, 1.1, 2.5, -1.05 * hs, 1.05 * hs), (3.8, 1.8, 0.0), "neck", rot=(0, 0, -10))
    # run 7: the adult's head as wide as the neck, the nose one voxel narrower (a wedge)
    hl, hh, hw2, sl, sh_, sw = (2.0, 1.5, 1.0, 0.5, 1.0, 0.5) if not baby else (2.5, 2.0, 1.0, 0.5, 1.5, 0.75)
    hx0 = 1.4 - hl
    add("head", "neck", (hx0, 1.4, 1.25, 1.25 + hh, -hw2, hw2), (1.2, 1.9, 0.0), "head", rot=(0, 0, 8))
    add("snout", "head", (hx0 - sl, hx0, 1.35, 1.35 + sh_, -sw, sw), part="snout")
    sided(E, "arm", lambda s: "body", (3.4, 4.5, 0.3, 1.6, 2.7 * zw, 2.7 * zw + 1.3), (3.95, 1.4, 3.2 * zw), (-18, 0, -12), "arm")
    sided(E, "hand", lambda s: "arm" + s, (3.0, 4.5, 0.0, 0.5, 3.0 * zw, 3.0 * zw + 1.0), (3.8, 0.2, 3.6 * zw), (18, 0, 12), "hand")
    sided(E, "leg", lambda s: "body", (10.4, 11.7, 0.3, 1.5, 2.5 * zw, 2.5 * zw + 1.4), (11.0, 1.3, 3.0 * zw), (-18, 0, 10), "leg")
    sided(E, "foot", lambda s: "leg" + s, (10.4, 11.9, 0.0, 0.5, 2.8 * zw, 2.8 * zw + 1.0), (11.2, 0.2, 3.5 * zw), (18, 0, -10), "foot")
    tl = 2.2 if not baby else 3.0   # the hatchling's tail 0.3 of the shell (10 voxels; coordinator, run 6)
    add("tail", "body", (12.4, 12.4 + tl, 0.75, 1.3, -0.35, 0.35), (12.4, 1.05, 0.0), "tail", rot=(0, 0, -12 if not baby else -6))
    yb = 1.15 if baby else 0.9
    shell = dict(xc=7.7, half_len=5.1, hw=3.75 * zw, yb=yb, H=top - yb, x_open=rim_x0, open_hw=2.2 * zw)
    return E, shell


# hatchlings: their own coarser grid (FAUNA checklist 11: at most 320 texels per block for the young). The rig is built at the
# hatchling's proportions, then its boxes, origins and animation offsets scaled by SCALE for the shape, while the skin is painted on
# the unscaled rig sampled at the scaled texel counts: the same pattern at half (tortoise) or 0.4 (pond turtle) the texels, and a
# 3 x 3 scute grid with 12 marginals instead of 5 + 2 x 4 and 24.
SCALE = {"deserttortoise-baby": 0.5, "pondturtle-baby": 0.4}
COARSE = dict(nv=3, nc=3, nm=12, coarse=True)


def rig(kind):
    E, sh = _rig(kind)
    if kind in SCALE:
        sh = dict(sh, **COARSE)
    return E, sh


def _rig(kind):
    return {"deserttortoise-adult": lambda: tortoise(False), "deserttortoise-baby": lambda: tortoise(True),
            "pondturtle-adult": lambda: pondturtle(False), "pondturtle-baby": lambda: pondturtle(True)}[kind]()


# ---------------------------------------------------------------- animations

def anims(kind):
    """{code: (frames, loop, fn(t) -> {element: {rx, ry, rz, ox, oy, oz, sx, sy, sz}})}. Angles are added to the rest rotation.
    Signs (the animal faces -x): rz < 0 lifts the head end of a neck or swings a leg's foot forward; rx < 0 swings a left limb's
    foot out (+z)."""
    pond = kind.startswith("pondturtle")
    baby = kind.endswith("baby")
    A = {}
    drop = 0.55 if pond else 0.9                       # body down onto the plastron (hide, sleep)
    pull = 2.6 if pond else 3.6                        # the neck back into the shell

    def legphase(p, amp):
        """(angle, lift) of one limb at gait phase p: stance 62 % (forward to back, on the ground), swing 38 % (lifted, back to front)."""
        p %= 1.0
        if p < 0.62:
            return -amp + 2 * amp * (p / 0.62), 0.0
        s = (p - 0.62) / 0.38
        return amp - 2 * amp * smooth(s), math.sin(math.pi * s)

    def walker(amp, lift, sway):
        def fn(t):
            d = {}
            # diagonal pairs: left fore with right hind, right fore with left hind (tortoises and turtles walk this way)
            for limb, foot, ph, fore in (("armL", "handL", 0.0, True), ("legR", "footR", 0.0, False),
                                         ("armR", "handR", 0.5, True), ("legL", "footL", 0.5, False)):
                a, l = legphase(t + ph, amp)
                side = LEFT if limb.endswith("L") else RIGHT
                if fore:
                    d[limb] = dict(rz=a, oy=lift * l, rx=-side * 6 * l)
                    d[foot] = dict(rz=-a * 0.7, rx=side * 6 * l)
                else:
                    d[limb] = dict(rz=a * 0.8, oy=lift * 0.8 * l)
                    d[foot] = dict(rz=-a * 0.6)
            d["body"] = dict(oy=0.06 * C(2 * t), ry=sway * S(t), rx=1.2 * sway * S(t + 0.25))
            d["neck"] = dict(ox=-0.12 * S(2 * t), ry=-sway * 1.2 * S(t))
            d["head"] = dict(rz=2.0 * S(2 * t + 0.1))
            d["tail"] = dict(ry=6 * S(t))
            return d
        return fn

    A["walk"] = (40, True, walker(16 if not pond else 20, 0.35 if not pond else 0.3, 2.0))
    A["run"] = (24, True, walker(22 if not pond else 26, 0.45 if not pond else 0.4, 2.6))

    def idle(t):
        look = S(t) * (0.6 + 0.4 * S(2 * t))
        return {"body": dict(sy=1 + 0.012 * S(2 * t), sx=1 + 0.006 * S(2 * t)), "neck": dict(ox=-0.12 * S(t), ry=10 * look, rz=-1.5 * S(2 * t)),
                "head": dict(ry=8 * look, rz=2 * S(2 * t + 0.2))}
    A["idle"] = (120, True, idle)

    def hidden(k):
        """The withdrawn pose at strength k (0..1)."""
        d = {"body": dict(oy=-drop * k), "neck": dict(ox=pull * k, oy=-0.25 * k), "head": dict(rz=-4 * k),
             "tail": dict(ox=-0.8 * k, rz=-8 * k)}
        for s, side in (("L", LEFT), ("R", RIGHT)):
            # forelegs drawn in across the opening (their scaly fronts shield the head), hind legs pulled up into the shell
            d["arm" + s] = dict(oy=(drop * 0.45) * k, oz=-side * 0.8 * k, rx=side * (14 if not pond else 26) * k, rz=10 * k)
            d["hand" + s] = dict(oy=(drop * 0.55) * k, rx=-side * 4 * k, rz=-10 * k)
            d["leg" + s] = dict(oy=(drop * 0.6) * k, oz=-side * 0.45 * k, rx=side * (6 if not pond else 20) * k)
            d["foot" + s] = dict(oy=(drop * 0.4) * k)
        return d

    A["hide"] = (24, False, lambda t: hidden(smooth(t / 0.7)))

    def sleep(t):
        d = hidden(0.85)
        d["body"]["sy"] = 1 + 0.01 * S(t)
        return d
    A["sleep"] = (120, True, sleep)

    def eat(t):
        down = bump(t, 0.0, 0.25, 0.85, 1.0)
        bite = max(0.0, S(3 * t)) * down
        return {"neck": dict(rz=(16 if not pond else 22) * down, ox=-0.3 * down), "head": dict(rz=8 * down + 6 * bite, ox=-0.1 * bite),
                "body": dict(rz=2 * down)}
    A["eat"] = (48, True, eat)

    def swimmer(amp):
        def fn(t):
            d = {"body": dict(rz=-6, oy=0.05 * S(2 * t)), "neck": dict(rz=-8, ox=-0.3), "head": dict(rz=6), "tail": dict(ry=10 * S(t))}
            for limb, foot, ph, fore in (("armL", "handL", 0.0, True), ("legR", "footR", 0.0, False),
                                         ("armR", "handR", 0.5, True), ("legL", "footL", 0.5, False)):
                side = LEFT if limb.endswith("L") else RIGHT
                a = amp * S(t + ph)
                if fore:   # the limb held out sideways and swept fore and aft
                    d[limb] = dict(rx=-side * 50, rz=a, oy=0.3)
                    d[foot] = dict(rx=side * 36, rz=-0.3 * a)
                else:
                    d[limb] = dict(rx=-side * 46, rz=0.8 * a + 10, oy=0.25)
                    d[foot] = dict(rx=side * 30, rz=-0.4 * a)
            return d
        return fn
    A["swim"] = (36, True, swimmer(34 if pond else 26))
    A["swimfast"] = (22, True, swimmer(44 if pond else 32))

    def bask(t):
        """Pond turtles on a log: neck stretched out and up, hind legs stretched back with the soles up, forelegs splayed."""
        br = 0.01 * S(t)
        d = {"body": dict(oy=-drop * 0.75, sy=1 + br), "neck": dict(rz=-16 + 2 * S(t), ox=-0.5), "head": dict(rz=6, ry=6 * S(t))}
        for s, side in (("L", LEFT), ("R", RIGHT)):
            d["leg" + s] = dict(rz=58, rx=-side * 14, oy=drop * 0.55)
            d["foot" + s] = dict(rz=-30, rx=side * 30)
            d["arm" + s] = dict(rx=-side * 22, rz=-10, oy=drop * 0.5)
            d["hand" + s] = dict(rx=side * 20, oy=0.05)
        return d
    A["bask"] = (120, True, bask)

    def hurt(t):
        k = math.sin(math.pi * t)
        return {"neck": dict(ox=1.4 * k), "head": dict(rz=-10 * k), "body": dict(oy=-0.25 * k, rx=3 * k),
                "armL": dict(oy=0.3 * k), "armR": dict(oy=0.3 * k)}
    A["hurt"] = (12, False, hurt)

    def die(t):
        k = smooth(t / 0.7)
        d = {"body": dict(rx=12 * k, oy=-0.45 * drop * k), "neck": dict(ox=-0.3 * k, rz=26 * k), "head": dict(rz=14 * k, ry=-10 * k),
             "tail": dict(rz=-8 * k)}
        for s, side in (("L", LEFT), ("R", RIGHT)):
            d["arm" + s] = dict(rx=-side * 30 * k, rz=-10 * k)
            d["leg" + s] = dict(rx=-side * 26 * k, rz=14 * k)
        return d
    A["die"] = (30, False, die)
    if baby:   # hatchlings: the same set; a hatchling's long tail swings wider in the walk
        pass
    return A


NAMES = {"idle": "Idle", "walk": "Walk", "run": "Run", "hide": "Hide", "sleep": "Sleep", "eat": "Eat", "swim": "Swim",
         "swimfast": "Swim fast", "bask": "Bask", "hurt": "Hurt", "die": "Die"}


def animations_json(kind, E):
    present = {e.name for e in E}
    out = []
    for code, (frames, loop, fn) in anims(kind).items():
        kf = keyframes(frames, loop, fn, present)
        used = set()
        for k in kf:
            used |= set(k["elements"])
        for e in E:
            if e.name in used:
                e.animated = True
        out.append({"name": NAMES[code], "code": code, "quantityframes": frames,
                    "onActivityStopped": "PlayTillEnd" if code in ("die", "hurt") else "EaseOut",
                    "onAnimationEnd": "Repeat" if loop else "Hold", "keyframes": kf})
    return out


# ---------------------------------------------------------------- skins

# palettes: vanilla's muted earth tones (hare, raccoon, wolf), sampled from the reference photos and pulled into vanilla's bands
PAL = {
    "deserttortoise-adult": dict(
        seam="#5e4c36", ring="#76634a", scute="#8a7454", areola="#a99068", wear=0.10, rings=4,
        plastron="#b09a6c", plastron_seam="#76644a", underside="#8e7a58", opening="#3e3428",
        skin="#87745c", skin_dark="#5e4f3e", skin_pale="#b19e7e", scale_rim="#6a5844", scale="#b49c78",
        beak="#5a4b3b", eye="#1d1914", eye_ring="#9c8858", claw="#d0c3a2"),
    "deserttortoise-baby": dict(
        seam="#7a6444", ring="#9a8254", scute="#a68b58", areola="#c2a66e", wear=0.05, rings=0,
        plastron="#c2ac78", plastron_seam="#8c7650", underside="#a08a60", opening="#3e3428",
        skin="#9a8664", skin_dark="#6a5a44", skin_pale="#bfac88", scale_rim="#66543e", scale="#b29a72",
        beak="#625240", eye="#1d1914", eye_ring="#a89460", claw="#d0c3a2"),
    "pondturtle-adult": dict(
        seam="#4e4430", scute="#ab9a6c", areola="#b4a375", fleck="#d2c48e", fleck_dark="#5a4e34", rings=0,
        plastron="#b9a764", plastron_seam="#6f6036", blotch="#4c3e26", underside="#7a6e44", opening="#2a2819",
        skin="#6a6446", head="#605a36", skin_dark="#3e3a28", skin_pale="#d0be72", scale_rim="#4a4430", scale="#ae9852",
        beak="#3c3a28", eye="#151410", eye_ring="#a89a5a", claw="#2a281e"),
    "pondturtle-baby": dict(
        seam="#5c5036", scute="#a09268", areola="#aa9c70", fleck="#c0b47e", fleck_dark="#665a3c", rings=0,
        plastron="#b7a268", plastron_seam="#6a5a34", blotch="#3a2e1e", underside="#5e5638", opening="#262418",
        skin="#5e5a40", head="#6e6844", skin_dark="#38341f", skin_pale="#bca864", scale_rim="#423c2a", scale="#9a864a",
        beak="#34321f", eye="#151410", eye_ring="#9c8e54", claw="#24221a"),
}


LEDGE_K = 0.74
TOPS = ("cap", "ridge", "ridgeEnd")   # the shell's top boxes: their up faces are not ledges
RIDGE = 0.5   # the pond turtle's vertebral crown over the cap (one texel)
SEAM_RUN = 0.72   # the pond shell's dark seam runs: where a noise field is over this
LEDGE = LEDGE_K * 0.94 / 1.04   # paint() shades a side 0.94 and an up face 1.04 (the shell's height gradient the same on both)


def mix(a, b, k):
    k = np.asarray(k, float)
    if k.ndim:
        k = k[..., None]
    return a * (1 - k) + b * k


def tortoise_cells(P, sh):
    """The tortoise's scutes as one pattern draped over the stepped dome (coordinator, run 7: the radial map's seams zigzagged
    across every ledge): vertebrals and costals split by planes x = const, so a transverse seam runs straight over the tiers'
    sides and ledges; the vertebral strip by |z| (it runs down the front and back too); a band of squarish marginals round the
    base by height. Each cell's local (cu, cw) in -1..1: the costal's across-coordinate is the unrolled surface distance from the
    midline (|z| plus the drop from the top), continuous across the ledges."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    az = np.abs(z)
    nv, nc = sh.get("nv", 5), sh.get("nc", 4)
    x0, x1, vw, mh, pw = sh["x0"], sh["x1"], sh["vw"], sh["mh"], sh["pw"]
    ytop = sh["yb"] + sh["H"]
    marg = y < sh["yb"] + mh
    vert = ~marg & (az < vw)
    # vertebrals and costals along x
    vl, cl = (x1 - x0) / nv, (x1 - x0) / nc
    vi = np.clip(np.floor((x - x0) / vl), 0, nv - 1)
    ci = np.clip(np.floor((x - x0) / cl), 0, nc - 1)
    v_cu = np.clip((x - (x0 + (vi + 0.5) * vl)) / (vl / 2), -1, 1)
    c_cu = np.clip((x - (x0 + (ci + 0.5) * cl)) / (cl / 2), -1, 1)
    w = az + np.maximum(0.0, ytop - y)
    w_end = sh["hw"] + (ytop - (sh["yb"] + mh))
    c_cw = (w - (vw + w_end) / 2) / ((w_end - vw) / 2)
    v_cw = z / vw
    # marginals: the perimeter of the plan as a square (front/rear walls by z, the sides by x), plates pw wide; the nuchal and the
    # supracaudal centred on the midline
    dx = (x - sh["xc"]) / sh["half_len"]
    dz = z / sh["hw"]
    ends = np.abs(dx) >= np.abs(dz)
    p = np.where(ends, z, x - sh["xc"])
    k = np.floor(p / pw + 0.5)
    region = np.where(ends, np.where(dx < 0, 0, 1), np.where(dz > 0, 2, 3))
    m_cu = (p - k * pw) / (pw / 2)
    m_cw = (y - (sh["yb"] + mh / 2)) / (mh / 2)
    cell = np.where(marg, 1000 + region * 100 + (k.astype(int) % 100),
                    np.where(vert, vi.astype(int), 10 + ci.astype(int) + 10 * (z > 0)))
    cu = np.where(marg, m_cu, np.where(vert, v_cu, c_cu))
    cw = np.where(marg, m_cw, np.where(vert, v_cw, c_cw))
    a, b = np.abs(cu), np.abs(cw)
    d = np.maximum(np.maximum(a, b), 0.78 * (a + b))
    return cell, d, cu, cw


def shell_cells(P, sh, pond):
    """Scute map of carapace points P (..., 3): (cell id, distance to the cell centre 0..~1 (1 = the seam), the cell's local
    coordinates (cu, cw)). Vertebrals and costals from a plan projection of the dome, marginals by azimuth round the edge.
    The tortoise has its own draped map (tortoise_cells)."""
    if not pond and "x0" in sh:
        return tortoise_cells(P, sh)
    vx = (P[..., 0] - sh["xc"]) / sh["half_len"]
    vy = np.clip((P[..., 1] - sh["yb"]) / sh["H"], 0.0, None)
    vz = P[..., 2] / sh["hw"]
    n = np.sqrt(vx ** 2 + vy ** 2 + vz ** 2) + 1e-9
    un, wn = vx / n, vz / n
    th = np.degrees(np.arccos(np.clip(vy / n, -1, 1)))
    TH = 60.0 if pond else 63.0
    rlim = math.sin(math.radians(TH))
    cell = np.zeros(P.shape[:-1], int)
    d = np.zeros(P.shape[:-1])
    cu = np.zeros(P.shape[:-1])
    cw = np.zeros(P.shape[:-1])
    # marginals: 24 round the rim (12 on the hatchlings' coarse grid), the nuchal at the front (psi 0), the supracaudal at the rear (psi 180)
    psi = np.degrees(np.arctan2(vz, -vx))
    nm = sh.get("nm", 24)
    step = 360.0 / nm
    k = np.round(psi / step)
    m_cu = (psi - step * k) / (step / 2)
    m_cw = (th - (TH + 92) / 2) / ((92 - TH) / 2)
    marg = th >= TH
    # vertebrals: 5 along the midline (hatchlings 3); costals: 4 a side (hatchlings 3), their seams staggered against the vertebrals'
    VW = 0.27 if not pond else 0.25
    vert = ~marg & (np.abs(wn) < VW)
    nv, nc = sh.get("nv", 5), sh.get("nc", 4)
    vi = np.clip(np.floor((un + rlim) / (2 * rlim) * nv), 0, nv - 1)
    vlen = 2 * rlim / nv
    v_cu = (un - (-rlim + (vi + 0.5) * vlen)) / (vlen / 2)
    v_cw = wn / VW
    ci = np.clip(np.floor((un + rlim * 0.92) / (2 * rlim * 0.92) * nc), 0, nc - 1)
    clen = 2 * rlim * 0.92 / nc
    c_cu = (un - (-rlim * 0.92 + (ci + 0.5) * clen)) / (clen / 2)
    edge = np.sqrt(np.clip(rlim ** 2 - un ** 2, 0.0, None))
    mid = (VW + edge) / 2
    c_cw = (np.abs(wn) - mid) / np.maximum(0.05, (edge - VW) / 2)
    cu = np.where(marg, m_cu, np.where(vert, v_cu, c_cu))
    cw = np.where(marg, m_cw, np.where(vert, v_cw, c_cw))
    cell = np.where(marg, 100 + (k.astype(int) % nm), np.where(vert, vi.astype(int), 10 + ci.astype(int) + 10 * (wn > 0)))
    a, b = np.abs(cu), np.abs(cw)
    d = np.maximum(np.maximum(a, b), 0.78 * (a + b))   # an octagon: scutes read as rounded hexagons at this size
    return cell, d, cu, cw


def hash01(ids, seed):
    x = (np.asarray(ids, np.int64) * 2654435761 + seed * 40503) & 0xFFFFFFFF
    x = ((x ^ (x >> 15)) * 2246822519) & 0xFFFFFFFF
    return ((x ^ (x >> 13)) & 0xFFFF) / 65535.0


def face_steps(e, f, w, h):
    """The 3D step of one texel along the face (du, to the right) and down it (dv)."""
    from make_turtles_lib import FACE_DEF
    org = np.array([e.box[0], e.box[2], e.box[4]])
    size = np.array(e.size)
    bl, br, tr, tl = [org + np.array(c) * size for c in FACE_DEF[f]]
    return (br - bl) / w, (bl - tl) / h


def edges(fn, P, du, dv):
    """Texels where fn (an integer map of points) changes to the next texel right or down: crisp one-texel lines that run on across
    the box seams (they come from the 3D points, not the face)."""
    a = fn(P)
    return (a != fn(P + du)) | (a != fn(P + dv))


def paint_shell(P, f, e, sh, col, pond, rng, du, dv):
    cell, d, cu, cw = shell_cells(P, sh, pond)
    var = (hash01(cell, 7) - 0.5) * 0.12          # each scute a little lighter or darker
    seam = edges(lambda Q: shell_cells(Q, sh, pond)[0], P, du, dv)
    if not pond:
        # a pale areola, the scute's ground, growth-ring lines round the areola (one or two at this size), a dark seam: every line
        # one texel wide, found where the scute (or the ring) changes from one texel to the next
        nr = 1   # one growth ring (run 7: two drew vertical stripes down the tier sides)
        ringn = lambda Q: np.floor(np.clip((shell_cells(Q, sh, pond)[1] - 0.34) / 0.62, 0, 0.999) * (nr + 1)).astype(int)
        c = mix(col["scute"], col["areola"], np.clip((0.40 - d) / 0.1, 0, 1))
        margc = cell >= 1000   # the draped map's marginals: small squarish plates, a plain ground and no rings (run 7: ringed,
        # the 2-texel plates were all line and read as a dark stripe band)
        c[margc] = mix(c[margc], col["scute"], 0.6)
        if col.get("rings", 2) > 0:
            line = edges(ringn, P, du, dv) & ~seam & ~margc
            c[line] = mix(c[line], col["ring"], 0.45)
        c = c * (1 + var)[..., None]
        w = vnoise(P, (0.45, 0.45, 0.45), 41)          # broad weathering
        c = c * (1 + col["wear"] * (w - 0.5))[..., None]
        c[seam] = col["seam"] * (0.95 + 0.1 * rng.random(seam.sum()))[:, None]
    else:
        # an even olive-brown ground (run 6: the pale flecks, dark specks and net together read as a three-colour checker), a dark
        # seam, and per scute a few sparse dark radiating lines and specks, most of them near the seams: about 15 % dark texels
        c = np.broadcast_to(col["scute"], P.shape).copy()
        c = mix(c, col["areola"], np.clip((0.35 - d) / 0.3, 0, 1))
        c = c * (1 + 0.5 * var)[..., None]
        if not sh.get("coarse"):
            ang = np.arctan2(cw, cu)
            h = hash01(cell, 3)
            rays = (np.mod(ang / (2 * np.pi) * 5 + h * 5, 1.0) < 0.12) & (d > 0.45) & (d < 0.9)
            brk = vnoise(P, (2.6, 2.6, 2.6), 17) > 0.45
            hs = hash01(np.floor(P[..., 0] * PPV) * 37 + np.floor(P[..., 1] * PPV) * 101 + np.floor(P[..., 2] * PPV) * 7, 29)
            speck = (d > 0.7) & (hs > 0.8)
            dk = ((rays & brk) | speck) & ~seam
            c[dk] = mix(c[dk], col["fleck_dark"], 0.6)
        else:   # a hatchling's scute is two or three texels: a few dark specks only
            dk = (vnoise(P, (1.6, 1.6, 1.6), 19) > 0.78) & ~seam
            c[dk] = mix(c[dk], col["fleck_dark"], 0.4)
        if not sh.get("coarse"):
            # at 2 texels a voxel the seams alone were 40-50 % of the shell (run 6's grid): every seam a shade darker, a dark line
            # only in broken runs, so the dark texels (seams, rays, specks) come to about 15 %
            run = vnoise(P, (1.2, 1.2, 1.2), 43) > SEAM_RUN
            c[seam & ~run] = mix(c[seam & ~run], col["seam"], 0.22)
            c[seam & run] = mix(c[seam & run], col["seam"], 0.7)
        else:
            c[seam] = mix(c[seam], col["seam"], 0.45)
    # the rim's front: the head opening, in shadow, under the mid tier's overhang
    if e.name.startswith("rim") and f == "west":
        hole = (np.abs(P[..., 2]) < sh["open_hw"]) & (P[..., 1] > sh["yb"] + 0.15) & (P[..., 1] < sh.get("open_top", 99))
        c[hole] = col["opening"] * (0.9 + 0.2 * rng.random(hole.sum()))[:, None]
    if e.name.startswith("rim") and f == "east":   # the rear opening over the tail and hind legs, low in the middle
        hole = (np.abs(P[..., 2]) < sh["open_hw"] * 0.75) & (P[..., 1] < sh["yb"] + 0.6)
        c[hole] = col["opening"]
    if f == "up" and e.name not in TOPS:   # every ledge (all but the top box) in the side colour, so the tier steps read as slope
        c = c * LEDGE   # the ledge top at LEDGE_K of its side's texture value (FAUNA brief): sides painted ~0.96, tops 1.04
    if f == "down":   # undersides of the tiers (the marginals' undersides and the overhang over the head)
        c = mix(c, col["underside"], 0.7) * 0.8
        if e.name.startswith("mid") or e.name.startswith("flareF"):
            over = P[..., 0] < sh["x_open"] + 0.1
            c[over] = col["opening"]
    return c


def paint_plastron(P, f, e, sh, col, pond, rng):
    # the plastron: yellowish plates, a seam down the middle and across; the pond turtle's dark blotches at the seams
    x0, x1 = e.box[0], e.box[1]
    u = (P[..., 0] - x0) / (x1 - x0)
    c = np.broadcast_to(col["plastron"], P.shape).copy()
    seams_x = np.array([0.12, 0.3, 0.52, 0.74, 0.9])
    near = np.min(np.abs(u[..., None] - seams_x), -1) * (x1 - x0)
    midline = np.abs(P[..., 2]) < 0.26
    s = (near < 0.26) | midline
    if pond:
        bl = (vnoise(P, (1.4, 1.4, 1.4), 51) > 0.52) & ((near < 0.9) | (np.abs(P[..., 2]) < 0.9))
        c[bl] = mix(c[bl], col["blotch"], 0.8)
    c[s & (f in ("down",))] = col["plastron_seam"]
    if f != "down":   # the bridge and the plastron's edge: the side faces
        c = mix(c, col["underside"], 0.35)
        if e.name == "plastron" and f == "west":
            c = mix(c, col["opening"], 0.45)
    return c


def scales(P, size, offset=0.0):
    """Big rounded scales on a stagger: (distance from the scale's centre 0..1, scale id). size in voxels."""
    a = P[..., 1] / size
    row = np.floor(a)
    b = (P[..., 0] + P[..., 2]) / size + 0.5 * (row % 2) + offset
    col_ = np.floor(b)
    fa, fb = a - row - 0.5, b - col_ - 0.5
    return np.maximum(np.abs(fa), np.abs(fb)) * 2, row * 1000 + col_


def paint_skin(P, f, e, sh, col, pond, rng, kind, ab):
    part = e.part
    c = np.broadcast_to(col["head"] if part in ("head", "snout") and "head" in col else col["skin"], P.shape).copy()
    baby = kind.endswith("baby")
    if part in ("neck", "tail"):
        if not pond:   # loose, wrinkled skin: darker folds across the neck
            y = P[..., 1] * PPV
            folds = (np.floor(P[..., 0] * PPV * 0.5 + 0.5 * np.floor(y / 2)) % 2 == 0) & (vnoise(P, (1.8, 1.8, 1.8), 61) > 0.45)
            c[folds] = mix(c[folds], col["skin_dark"], 0.35)
        else:          # dark flecks and yellowish speckle; the throat yellowish
            fl = vnoise(P, (2.8, 2.8, 2.8), 63) > 0.62
            c[fl] = mix(c[fl], col["skin_dark"], 0.55)
            sp = (vnoise(P, (3.4, 3.4, 3.4), 67) > 0.66) & ~fl
            c[sp] = mix(c[sp], col["skin_pale"], 0.5)
        if f == "down" or (f in ("north", "south") and part == "neck"):
            low = (P[..., 1] - e.box[2]) / max(1e-6, e.box[3] - e.box[2])
            k = np.clip((0.55 - low) / 0.4, 0, 1) if f != "down" else np.ones(P.shape[:-1])
            c = mix(c, col["skin_pale"], k * (0.75 if pond else 0.45))
    elif part in ("head", "snout"):
        ys = (P[..., 1] - e.box[2]) / max(1e-6, e.box[3] - e.box[2])
        if not pond:   # small head scales on top, a darker crown, paler cheeks and jaw
            d, sid = scales(P, 0.5 if not baby else 0.45)
            c = c * (0.94 + 0.12 * (hash01(sid, 5) - 0.5))[..., None]
            if f == "up":
                c = mix(c, col["skin_dark"], 0.35)
            elif f in ("north", "south", "west"):
                c = mix(c, col["skin_pale"], np.clip((0.45 - ys) / 0.45, 0, 1) * 0.6)
        else:          # olive with dark reticulation; the jaw and throat yellow
            # a dark net over the olive-yellow head (the isolines of a noise field: lines, not blots)
            ret = np.abs(vnoise(P, (2.4, 2.4, 2.4), 71) - 0.5) < (0.04 if not sh.get("coarse") else 0.02)
            c[ret] = mix(c[ret], col["skin_dark"], 0.5)
            if f in ("north", "south", "west"):
                jaw = ys < 0.42
                c[jaw] = mix(c[jaw], col["skin_pale"], 0.8)
            if e.name == "head" and f in ("north", "south") and not sh.get("coarse"):
                # fine pale yellow flecks on the sides of the darker olive head (single texels above the cheek mark)
                h = hash01(np.floor(P[..., 0] * PPV) * 37 + np.floor(P[..., 1] * PPV) * 101 + np.floor(P[..., 2] * PPV) * 7, 23)
                fk = (h > 0.62) & (ys >= 0.42) & ~ret
                c[fk] = mix(c[fk], col["skin_pale"], 0.85)
        if f == "down":
            c = mix(c, col["skin_pale"], 0.7 if pond else 0.5)
        sn, hd = ab["snout"], ab["head"]
        htop = ab["crown"].box[3] if "crown" in ab else hd.box[3]
        if e.name == "crown" and f != "down":   # the darker crown
            c = mix(c, col["skin_dark"], 0.15)
        coarse = sh.get("coarse")
        if part == "snout":
            c = mix(c, col["beak"], 0.25)
        if coarse:
            # a hatchling's head is a few texels: no mouth line or nostrils, the eye one dark texel (the one nearest the eye point)
            if part == "head" and e.name == "head" and f in ("north", "south"):
                ex = hd.box[0] + (1.0 if not pond else 0.75) + 0.25
                ey = hd.box[2] + (htop - hd.box[2]) * 0.62
                dist = np.abs(P[..., 0] - ex) + np.abs(P[..., 1] - ey)
                ground = col["head"] if pond else col["skin"]
                c[dist == dist.min()] = ground * 0.55   # one dark-mid texel, no black (FAUNA brief: a black square reads as a hole)
            return c
        # the mouth: one dark texel row a third of the way up the snout, along its sides and on along the front of the head's sides
        ym = sn.box[2] + round((sn.box[3] - sn.box[2]) * 0.35 * PPV) / PPV
        row = (P[..., 1] < ym) & (P[..., 1] >= ym - 1.0 / PPV)
        if part == "snout":
            if f in ("north", "south"):
                c[row] = col["skin_dark"] * 0.75
            if f == "west":   # nostrils: the two outer texels of the front's top row
                nost = (P[..., 1] >= sn.box[3] - 1.0 / PPV) & (np.abs(P[..., 2]) > 0.25)
                c[nost] = col["skin_dark"] * 0.6
        if part == "head" and f in ("north", "south"):
            front = P[..., 0] < hd.box[0] + 1.0
            c[row & front] = mix(c[row & front], col["skin_dark"], 0.6)
            # the eye (fauna defect checklist 2): two texels wide, one high, a black pupil in front and a dark amber iris behind it,
            # in a one-texel rim of dark skin (the lids); no pale ring, no 2 x 2 hole
            ex = hd.box[0] + (1.0 if not pond else 0.75) + (0.25 if baby else 0.0)
            ey = hd.box[2] + round((htop - hd.box[2]) * 0.66 * PPV) / PPV
            dx, dy = P[..., 0] - ex, P[..., 1] - ey
            eye = (np.abs(dx) < 0.5) & (dy >= 0) & (dy < 0.5)
            rim = (np.abs(dx) < 1.0) & (dy >= -0.5) & (dy < 1.0) & ~eye
            c[rim] = mix(c[rim], col["skin_dark"], 0.45)
            c[eye & (dx < 0)] = col["eye"]
            c[eye & (dx >= 0)] = mix(col["eye"], col["eye_ring"], 0.5)
    elif part in ("arm", "hand", "leg", "foot"):
        big = part in ("arm", "hand") and not pond
        sz = 0.75 if big else (0.5 if not pond else 0.45)
        d, sid = scales(P, sz, offset=0.3 if part in ("leg", "foot") else 0.0)
        outer = f in ("west", "north" if e.name.endswith("R") else "south", "up")
        if big and outer:   # the foreleg's armour: big tan scales outlined dark
            c = mix(col["scale"], col["scale"] * 1.08, hash01(sid, 9))
            c[d > 0.72] = mix(c[d > 0.72], col["scale_rim"], 0.6)
        elif not pond:
            c = c * (0.93 + 0.14 * hash01(sid, 11))[..., None]
            c[d > 0.8] = mix(c[d > 0.8], col["skin_dark"], 0.5)
            if part in ("leg", "foot"):
                c = c * 0.92
        else:
            # yellow-ochre scales in a dark net (reticulated), brightest on the limb fronts and outer sides
            k = (0.45 + 0.35 * hash01(sid, 13)) * (1.0 if outer else 0.6)
            c = mix(col["scale_rim"], col["scale"], k)
            c[d > 0.74] = mix(c[d > 0.74], col["scale_rim"], 0.8)
            if part in ("hand", "foot"):   # flat paddles: the reticulated scales, a darker web rim round the top
                c = mix(c, col["skin_dark"], 0.1)
                if f == "up" and not sh.get("coarse"):
                    x0, x1, z0, z1 = e.box[0], e.box[1], e.box[4], e.box[5]
                    rim = (P[..., 0] < x0 + 0.5) | (P[..., 0] > x1 - 0.5) | (P[..., 2] < z0 + 0.5) | (P[..., 2] > z1 - 0.5)
                    c[rim] = mix(c[rim], col["skin_dark"], 0.45)
        if pond and part in ("hand", "foot") and not sh.get("coarse"):
            # clawed feet, not flippers: the toe row at the tip a step paler, two dark claw texels on the tip face (forefeet point
            # forward, hind feet outward)
            tip = "west" if part == "hand" else ("south" if e.name.endswith("L") else "north")
            if f == "up":
                row = (P[..., 0] < e.box[0] + 0.5) if part == "hand" else (
                    (P[..., 2] > e.box[5] - 0.5) if e.name.endswith("L") else (P[..., 2] < e.box[4] + 0.5))
                c[row] = mix(c[row], col["skin_pale"], 0.35)
            if f == tip:
                c[:] = mix(c, col["skin_pale"], 0.2)
                u = np.floor(((P[..., 2] - e.box[4]) if part == "hand" else (P[..., 0] - e.box[0])) * PPV)
                cl = (u % 2 == 0)
                c[cl] = col["claw"]
        elif part in ("hand", "foot") and f == "west":   # claws along the front's bottom row, every other texel
            low = P[..., 1] < e.box[2] + 0.5
            cl = low & (np.floor((P[..., 2] - e.box[4]) * PPV) % 2 == 0)
            c[cl] = col["claw"]
        if part in ("hand", "foot") and f == "down":
            c = c * 0.75
    return c


def paint(kind, E, W, H, sh):
    pond = kind.startswith("pondturtle")
    col = {k: srgb(v) if isinstance(v, str) else v for k, v in PAL[kind].items()}
    rng = np.random.default_rng(sum(map(ord, kind)) * 7919)
    img = np.zeros((H * PPV, W * PPV, 4), float)
    ab = {x.name: x for x in E}
    for e in E:
        for f in e.faces:
            px0, py0, w, h = face_rect(e, f)
            if w <= 0 or h <= 0:
                continue
            P = face_points(e, f, w, h)
            if e.part == "shell":
                du, dv = face_steps(e, f, w, h)
                c = paint_shell(P, f, e, sh, col, pond, rng, du, dv)
                amp = 0.045 if not pond else 0.025   # the pond shell nearly flat (run 6: the grain read as a checker)
            elif e.part == "plastron":
                c = paint_plastron(P, f, e, sh, col, pond, rng)
                amp = 0.04
            else:
                c = paint_skin(P, f, e, sh, col, pond, rng, kind, ab)
                amp = 0.055
            # vanilla's baked light: tops a little lighter than the sides, the undersides darker; a low shadow on shell sides
            shade = {"up": 1.04, "down": 0.8}.get(f, 0.94)
            if e.part == "shell":
                # paint the volume (FAUNA brief): one value gradient over the whole shell, +8 % at the top to -12 % at the rim,
                # not each box's own (that made every tier a band)
                vy = np.clip((P[..., 1] - sh["yb"]) / sh["H"], 0, None)   # (the pond's crown a little over 1: its lightest)
                c = c * (0.88 + 0.20 * vy)[..., None]
            g = stepped_jitter(rng, c.shape[:2])
            c = c * (shade + 2 * amp * g)[..., None]
            img[py0:py0 + h, px0:px0 + w, :3] = np.clip(c, 0, 255)
            img[py0:py0 + h, px0:px0 + w, 3] = 255
    return Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- build

def build(write=True):
    built = {}
    for kind in KINDS:
        E, sh = rig(kind)
        an = animations_json(kind, E)
        k = SCALE.get(kind, 1.0)
        Es = [scaled(e, k) for e in E] if k != 1.0 else E
        # the narrowest atlas of the smallest area (height a power of 2)
        best = min((pack(Es, width=w)[0] * pack(Es, width=w)[1], w) for w in range(16, 100, 4))[1]
        W, H = pack(Es, width=best)
        if k != 1.0:
            for e, es in zip(E, Es):
                e.uv, es.animated = es.uv, e.animated
            for a in an:
                for kf in a["keyframes"]:
                    for el in kf["elements"].values():
                        for o in ("offsetX", "offsetY", "offsetZ"):
                            if o in el:
                                el[o] = round(el[o] * k, 3)
        center = (Es[0].box[0] + Es[0].box[1]) / 2
        shape = to_shape(Es, center, W, H, f"{TEX_PREFIX}/{kind}", an)
        img = paint(kind, E, W, H, sh)
        if write:
            SHAPES_DIR.mkdir(parents=True, exist_ok=True)
            TEX_DIR.mkdir(parents=True, exist_ok=True)
            (SHAPES_DIR / f"{kind}.json").write_text(json.dumps(shape, indent=1) + "\n", encoding="utf-8")
            img.save(TEX_DIR / f"{kind}.png", optimize=True)
        built[kind] = (Es, sh, W, H, an)
    return built


def scaled(e, k):
    """A copy of element e with its box and origin scaled by k (about the origin: x, y = 0 ground, z = 0 midline)."""
    c = copy.copy(e)
    c.box = [v * k for v in e.box]
    # every side a multiple of 0.5 (whole texels), so each face's uv span equals its size: one grid over the model (a 0.3 tail or a
    # 0.4 tier rounded up to a texel would be painted denser than the rest). x and z about the box's centre; y from the bottom (feet
    # stay on the ground), the shell's tiers rounded up (overlapping the tier above, never a gap)
    up = e.part in ("shell", "plastron")
    for a_, b_ in ((0, 1), (2, 3), (4, 5)):
        n = (c.box[b_] - c.box[a_]) * PPV
        side = max(1.0, math.ceil(n - 1e-6) if (up and a_ == 2) else round(n)) / PPV
        if a_ == 2:
            c.box[b_] = c.box[a_] + side
        else:
            m = (c.box[a_] + c.box[b_]) / 2
            c.box[a_], c.box[b_] = m - side / 2, m + side / 2
    c.origin = tuple(v * k for v in e.origin)
    c.uv = {}
    return c


def extent(E):
    xs = [v for e in E if e.faces for v in e.box[0:2]]
    ys = [v for e in E if e.faces for v in e.box[2:4]]
    zs = [v for e in E if e.faces for v in e.box[4:6]]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def shell_length(E):
    """Carapace length in voxels (the tiers front to back; the flare plates left out)."""
    b = [e.box for e in E if e.part == "shell" and not e.name.startswith("flare")]
    return max(x[1] for x in b) - min(x[0] for x in b)


def validate(built):
    errs = []
    for kind, (E, sh, W, H, an) in built.items():
        names = [e.name for e in E]
        if len(set(names)) != len(names):
            errs.append(f"{kind}: duplicate element names")
        n_anim = sum(1 for e in E if e.animated)
        for e in E:
            for f, (u1, v1, u2, v2) in e.uv.items():
                if u1 < 0 or v1 < 0 or u2 > W + 1e-6 or v2 > H + 1e-6:
                    errs.append(f"{kind}: {e.name}.{f} uv outside the atlas")
        print(f"{kind}: {len(E)} elements ({sum(1 for e in E if e.faces)} with faces, {n_anim} animated), atlas {W}x{H} voxels = "
              f"{W * PPV}x{H * PPV} px, shell {shell_length(E):.1f} voxels, extent {tuple(round(v, 2) for v in extent(E))}")
    return errs


if __name__ == "__main__":
    # since the fauna rework of 2026-12-21 (docs/reviews/graphics/reptiles-f3.md) the shapes and skins are make_turtles_f3.py's; the
    # tiered shells above are kept for reference (`--r1` writes them, and would undo the rework)
    if "--r1" in sys.argv:
        b = build()
        errs = validate(b)
        for e in errs:
            print("ERROR", e)
        sys.exit(1 if errs else 0)
    import make_turtles_f3
    make_turtles_f3.build_art()
    print("turtles: make_turtles_f3.py's shapes and skins written")
