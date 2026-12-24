"""The squamates rebuilt the round-2 way (fauna rework 2026-12-21, docs/reviews/graphics/reptiles-f3.md): shapes and skins of the western
rattlesnake (all five skins: the rattlesnake and rattlesnake-horned shapes and their hatchlings, make_rattlesnake_f3.py), the western
fence lizard and the coast and desert horned lizards (here, on make_lizards_lib.py's rig and make_lizards_shapes.py's trunk, tail, legs and
animations, imported and not changed). Entities, tasks, sounds and codes stay as make_squamates.py wrote them; only the client sizes change
(the shapes are now made at the round-2 scale, 2 PNG pixels a unit, so 32 / size texels a block).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_squamates_f3.py [--art-to DIR]

make_squamates.py calls build_art() from here for its shapes and skins.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from make_lizards_lib import Anim, Rig, dump  # noqa: E402
from make_lizards_paint import C, across, blend, foot, ring, rnd, strokes  # noqa: E402
import make_lizards_shapes as LS  # noqa: E402
import make_rattlesnake_f3 as RS  # noqa: E402

D = "realworldassets"
WC = HERE.parents[2] / "realworldassets" / "assets" / D
SHP = WC / "shapes" / "entity" / "animal" / "reptile"
TEX = WC / "textures" / "entity" / "animal" / "reptile"
ENT = WC / "entities" / "reptile"
REF = f"{D}:entity/animal/reptile/"
SNAKE_TYPES = ["northernpacific", "southernpacific", "greatbasin", "mojave", "sidewinder"]

# client sizes (entity sizeByType): 160 texels a block for adults, 320 for the young (the caps); real lengths in the comments
FENCE_SIZE, FENCE_BABY = 0.2, 0.1            # 16 units = 20 cm; hatchling 12.5 units = 7.8 cm
HORNED_SIZE = {"coast": 0.2, "desert": 0.2}  # coast 15.5 units = 19 cm with tail... see the shape's own lengths in reptiles-f3.md
HORNED_BABY = {"coast": 0.1, "desert": 0.1}

# toes, inner to outer: (length, degrees outward); the fence lizard's are long and thin, the fourth hind toe longest
# f3-6: short slender digits one texel wide held close together (they were a long flat star, the feet bigger than the head)
F_FORE = ((0.5, -26), (0.5, -9), (0.5, 8), (0.5, 24))
F_HIND = ((0.5, -24), (0.5, -10), (0.5, 4), (1.0, 16), (0.5, 34))
B_FORE = ((0.5, -24), (0.5, -8), (0.5, 8), (0.5, 24))
B_HIND = ((0.5, -22), (0.5, -8), (0.5, 6), (1.0, 18), (0.5, 34))
H_FORE = ((0.5, -22), (0.5, -7), (0.5, 8), (0.5, 22))
H_HIND = ((0.5, -20), (0.5, -7), (0.5, 6), (1.0, 16), (0.5, 30))


# ------------------------------------------------------------------------------------------------ fence lizard

HEAD_SLOPE, NOSE_DIP, JAW_RISE = 18, 14, 16   # f3-9: the fence lizard's head wedge (degrees)


def fencelizard(baby=False):
    """Sceloporus occidentalis: a spiny keeled body on high bent legs, a wedge head held up, long toes, a tail longer than the body."""
    m = Rig()
    tr = LS.trunk
    if not baby:
        tr(m, "body", None, (8.0, 1.4, 8), (2.5, 1.0, 1.5), (1.25, 0.5, 0.75), (0, 2, -4), 1.0, 1.0, 16, s0=4)
        tr(m, "chest", "body", (0.3, 0.55, 0.75), (1.5, 1.0, 1.5), (1.25, 0.5, 0.75), (0, 6, -8), 1.0, 1.0, 16, s0=0)
        tr(m, "rump", "body", (2.2, 0.55, 0.75), (1.5, 1.0, 1.5), (0.3, 0.5, 0.75), (0, -6, 5), 1.0, 1.0, 16, s0=8)
        m.box("neck", "chest", (0.3, 0.65, 0.75), (1.0, 1.0, 1.0), (0.8, 0.45, 0.5), (0, 6, -12), "neck")
        # f3-2: a wedge: the crown, a narrower snout tilted down from the crown's top edge, the jaw under both
        m.box("head", "neck", (0.3, 0.6, 0.5), (1.5, 1.0, 2.0), (1.3, 0.5, 1.0), (0, 6, 14), "head")
        # f3-9: a short blunt wedge, stepping in from the hinge (the crown, 2.0 wide) to the snout (1.5) and the rounded tip (1.0):
        # the snout hangs from the crown's top front edge and slopes down from it; the lower jaw (1.0 wide, inset) hangs under
        # the snout, its rear on the crown's underside line, rising a little to the chin and ending under the tip's back edge
        m.box("snout", "head", (0.0, 1.0, 1.0), (1.0, 0.5, 1.5), (1.0, 0.5, 0.75), (0, 0, HEAD_SLOPE), "snout")
        m.box("nose", "snout", (0.0, 0.5, 0.75), (0.5, 0.5, 1.0), (0.5, 0.5, 0.5), (0, 0, NOSE_DIP), "snout")
        m.box("jaw", "snout", (1.0, 0.0, 0.75), (1.0, 0.5, 1.0), (1.0, 0.5, 0.5), (0, 0, -JAW_RISE), "jaw")
        t = LS.tail(m, "rump", (1.2, 0.85, 0.75), [(2.5, 1.0, 1.0, 8, 0.45), (2.5, 1.0, 1.0, 14, 0.12), (2.5, 0.5, 0.5, -8, 0.08),
                                                   (2.0, 0.5, 0.5, -22, 0.05), (1.5, 0.5, 0.5, -26, 0.05)])
        LS.pair(m, "Front", "chest", (0.6, 0.5, 0.5), (-0.3, 1.7), 1.5, 1.25, (1.0, 1.0), (0.5, 0.5), (0.8, 0.6, 0.8), 25, (0.5, 1.0), 1.5,
                ankle=0.35, toes=F_FORE)
        LS.pair(m, "Hind", "rump", (1.1, 0.5, 0.5), (0.9, 2.0), 1.75, 1.75, (1.0, 1.0), (0.5, 0.5), (-1.0, 0.55, 0.6), 40, (0.5, 1.0), 1.5,
                ankle=0.35, toes=F_HIND)
        m.meta = dict(k=0.5)
    else:                                                  # the hatchling: a big head, short body, the same long legs
        tr(m, "body", None, (8.0, 1.25, 8), (1.5, 1.0, 1.0), (0.75, 0.5, 0.5), (0, 2, -5), 0.75, 1.0, 16, s0=3)
        tr(m, "chest", "body", (0.3, 0.5, 0.5), (1.5, 1.0, 1.0), (1.25, 0.5, 0.5), (0, 6, -8), 0.75, 1.0, 16, s0=0)
        tr(m, "rump", "body", (1.25, 0.5, 0.5), (1.5, 1.0, 1.0), (0.3, 0.5, 0.5), (0, -6, 6), 0.75, 1.0, 16, s0=5)
        m.box("neck", "chest", (0.3, 0.6, 0.5), (1.0, 1.0, 1.0), (0.8, 0.45, 0.5), (0, 6, -14), "neck")
        m.box("head", "neck", (0.3, 0.6, 0.5), (2.0, 1.5, 2.0), (1.7, 0.75, 1.0), (0, 6, 24), "head")
        m.box("snout", "head", (0.3, 1.45, 1.0), (1.0, 1.0, 1.0), (0.8, 1.0, 0.5), (0, 0, 16), "snout")
        t = LS.tail(m, "rump", (1.2, 0.7, 0.5), [(2.0, 1.0, 1.0, 8, 0.35), (2.0, 0.5, 0.5, 14, 0.1), (2.0, 0.5, 0.5, -12, 0.05),
                                                 (1.5, 0.5, 0.5, -24, 0.05)])
        LS.pair(m, "Front", "chest", (0.6, 0.5, 0.3), (-0.3, 1.6), 1.25, 1.25, (1.0, 0.5), (0.5, 0.5), (0.8, 0.7, 0.8), 25, (0.5, 0.75), 1.0,
                ankle=0.3, toes=B_FORE)
        LS.pair(m, "Hind", "rump", (1.0, 0.5, 0.3), (0.6, 1.9), 1.5, 1.5, (1.0, 0.5), (0.5, 0.5), (-1.0, 0.7, 0.6), 40, (0.5, 0.75), 1.0,
                ankle=0.3, toes=B_HIND)
        m.meta = dict(k=0.38)
    m.meta.update(tails=t, spine=["body", "chest", "rump"])
    return m


def fence_paint(F, sex="male", baby=False):
    b, part = F.b, F.b.part
    n = len(F.ix)
    male = sex == "male" and not baby
    ground, light, dark, pale = C(118, 110, 98), C(150, 140, 122), C(46, 40, 36), C(196, 188, 168)
    belly, blue, teal, orange = C(204, 198, 180), C(62, 102, 168), C(78, 132, 140), C(206, 150, 64)
    blue2, edge = C(86, 128, 192), C(34, 32, 40)      # f3-7: medium cobalt with a one-step lighter centre, the patch's dark margin
    # the male's belly patch: on the middle trunk segment only, behind the forelimb, about a third of the trunk long
    patch = lambda: (b.name.startswith("body")) & (F.ix >= 1) & (F.ix <= 3)
    if baby:
        ground, light = C(126, 116, 100), C(156, 146, 126)
    P = lambda c: np.repeat(np.asarray(c, float)[None], n, 0)
    if part in ("back", "tailback"):
        t = across(F)
        s = F.ix + b.meta["s0"]
        col = strokes(np.where((t >= 4)[:, None], P(light), P(ground)), F, 0.06)
        # f3-8: not bars across the back but a row of small wavy chevrons each side of the spine (the spine row itself left
        # plain, so the two rows never join into a bar): a dark mark on the top's outer texel, stepping one texel back and down
        # onto the side's first row (a V pointing back), a paler texel behind each; one every three texels, the two sides offset
        side = b.meta.get("side", 1)
        k = (s + (1 if side < 0 else 0)) % 3
        chev = ((t == 1) & (k == 0)) | ((t == 2) & (k == 1))
        chev &= s >= 1
        col[chev] = blend(col, P(dark), 0.72)[chev]
        trail = ((t == 1) & (k == 1)) | ((t == 2) & (k == 2))
        col[trail & (s >= 1)] = blend(col, P(pale), 0.3)[trail & (s >= 1)]
        # the faint pale dorsolateral line: the side's first row where no chevron sits
        dl = (t == 2) & ~chev & ~trail
        col[dl] = blend(col, P(pale), 0.22)[dl]
        col[t == 0] = blend(col, P(light), 0.25)[t == 0]
        # the keeled scales: single-texel ticks, a little darker or lighter, over the ground colour
        tick = rnd(s, t, np.full(n, 31))
        dk, lt = (tick > 0.82) & ~chev, (tick < 0.12) & ~chev
        col[dk] = blend(col, P(dark), 0.25)[dk]
        col[lt] = blend(col, P(light), 0.45)[lt]
        if male:                                         # the male's blue-green flecks on the back scales
            fl = (rnd(s, t, np.full(n, 7)) > 0.9) & ~chev & (t <= 3)
            col[fl] = blend(col, P(teal), 0.55)[fl]
        low = t >= F.nz + F.ny - 1
        col[low] = blend(col, P(belly), 0.4)[low]
        if male and F.f in ("north", "south") and part == "back":
            # the patch's dark upper margin: the slab side's lowest row over it (the slab's side is in shade: a blend, not black)
            on = low & patch()
            col[on] = blend(col, P(edge), 0.55)[on]
        return col
    if part == "belly":
        col = strokes(P(belly), F, 0.04)
        if male and F.f in ("north", "south", "down"):    # f3-7: a blue patch low on each flank, on round onto the belly, edged dark
            on = patch()
            if F.f == "down":                                # on the belly: the outer column blue, the next one in its black inner edge
                out = (F.iz == 0) | (F.iz == F.nz - 1)
                inner = (F.iz == 1) | (F.iz == F.nz - 2)
                col[on & out] = blue
                col[on & inner & ~out] = edge
            else:                                            # on the side: two texels high, the middle two texels a step lighter
                col[on] = blue
                mid = on & (F.ix == 2)
                col[mid] = blue2
        return col
    if part in ("neck", "head", "snout", "crown"):
        col = strokes(P(ground if part != "neck" else blend(ground, light, 0.3)), F, 0.05)
        if F.f == "up" and part in ("head", "crown"):
            col[rnd(F.ix, F.iz, np.full(n, 3)) < 0.18] = blend(ground, dark, 0.5)
        if F.f in ("north", "south"):
            col[F.iy == F.ny - 1] = pale
            if part == "head":
                eye(F, col, ground, pale)
            if part == "neck":
                col[(F.iy == 0) & (F.ix == 0)] = dark                     # the dark shoulder bar
        if F.f == "down":
            col = chin(F, belly, dark, n)
            if male and part == "head":                                   # f3-9: the blue on the throat's sides, not across it
                on = ((F.iz == 0) | (F.iz == F.nz - 1)) & (F.ix >= F.nx - 2)    # (the neck's underside is only 2 texels wide)
                col[on] = blue
        if male and part == "neck" and F.f in ("north", "south"):
            col[F.iy == F.ny - 1] = blue
        if part == "snout" and F.f == "west":
            col[F.iy == F.ny - 1] = pale
        return col
    if part == "tail":
        s, r = F.ix + b.meta["s0"], ring(F)
        col = strokes(P(blend(ground, light, 0.3)), F, 0.05)
        # f3-8: the tail only faintly banded (a third of the old contrast), fading out toward the tip; scale ticks over it
        i = b.meta.get("seg", 0)
        fade = max(0.0, 1 - i / 4)
        band_ = (s % 3 == 0) & (r <= 1)
        col[band_] = blend(col, P(dark), 0.23 * fade)[band_]
        tick = rnd(s, r, np.full(n, 37)) > 0.85
        col[tick] = blend(col, P(dark), 0.18)[tick]
        if F.f == "down":
            col = strokes(P(belly), F, 0.04)
        return col
    if part == "leg":
        col = strokes(P(blend(ground, light, 0.4)), F, 0.06, 1)
        bars = (F.iy % 2 == 1)
        col[bars] = blend(col, P(dark), 0.35)[bars]
        if b.name.startswith("Hind") and b.name.endswith("Thigh"):
            col[F.iy == 0] = blend(col, P(orange), 0.6)[F.iy == 0]        # the yellow-orange of the thighs
        return col
    if part == "foot":
        return toe(F, blend(ground, light, 0.5), dark)
    if part == "jaw":
        if F.f == "down":                                                 # f3-9: the chin, pale with faint fine lines
            return chin(F, belly, dark, n)
        if F.f == "up":
            return strokes(P(ground), F, 0.04)
        col = strokes(P(blend(ground, pale, 0.5)), F, 0.04)               # the lower lip: ground paling to the chin
        col[F.iy == 0] = blend(col, P(pale), 0.6)[F.iy == 0]
        return col
    raise KeyError(part)


def chin(F, belly, dark, n):
    """f3-9: the chin and throat of a fence lizard: pale, crossed by faint single-texel dark lines running obliquely back
    (dashes on a diagonal, never a full bar)."""
    P = lambda c: np.repeat(np.asarray(c, float)[None], n, 0)
    col = strokes(P(belly), F, 0.04)
    line = ((F.ix + F.iz) % 3 == 0) & (rnd(F.ix, F.iz, np.full(n, 41)) > 0.3)
    col[line] = blend(col, P(dark), 0.2)[line]
    return col


def eye(F, col, ground, pale):
    """f3-2: the eye high on the side of the head, just under the brow: one dark texel, a pale lid ring round it (on the face's top
    row the lids either side, the lower lid under it)."""
    ex = F.nx // 2
    lid = blend(ground, pale, 0.7)
    col[(F.iy == 0) & (np.abs(F.ix - ex) == 1)] = lid
    col[(F.iy == 1) & (F.ix == ex)] = lid
    col[(F.iy == 0) & (F.ix == ex)] = C(36, 28, 22)


def toe(F, col, claw):
    """make_lizards_paint.foot, but a toe one texel long is not all claw."""
    out = foot(F, col, blend(claw, col, 0.35))
    if F.nz == 1 and F.nx < 2:
        out[:, :3] = col
    return out


# ------------------------------------------------------------------------------------------------ horned lizards

HORN_UP, FRINGE_TIP, FRINGE_BACK = 18, -40, 20   # f3-10: horn tilt up; fringe spikes rolled back toward level, swept back


def q4(v):
    return round(v * 4) / 4


def spike(m, name, parent, joint, rot, pieces, part, **meta):
    """f3-10: a tapered spike along its own +x: stacked boxes (length, square cross-section), each centred on the last's far
    face; the first rooted at `joint`. Pieces are named name, name + "b", name + "c"; meta tier 0 (base) up to the tip."""
    prev, prev_len, prev_c = parent, None, None
    for i, (ln, c) in enumerate(pieces):
        nm = name + ("", "b", "c", "d")[i]
        if i == 0:
            m.box(nm, parent, joint, (ln, c, c), (0.0, c / 2, c / 2), rot, part, tier=i, tiers=len(pieces), **meta)
        else:
            m.box(nm, prev, (prev_len, prev_c / 2, prev_c / 2), (ln, c, c), (0.0, c / 2, c / 2), (0, 0, 0), part, tier=i,
                  tiers=len(pieces), **meta)
        prev, prev_len, prev_c = nm, ln, c


def hornedlizard(kind, baby=False):
    """Phrynosoma: a wide, flat, round body fringed with spines; a short broad head with a crown of horns; short splayed legs."""
    m = Rig()
    tr = LS.trunk
    k = 1.0 if kind == "coast" else 0.88                  # the desert horned lizard is a little smaller
    q = lambda v: round(v * k * 2) / 2
    if not baby:
        tr(m, "body", None, (8.0, 1.15, 8), (q(2.5), 1.0, q(3.5)), (q(2.5) / 2, 0.5, q(3.5) / 2), (0, 0, -2), q(3.5) / 2, 1.0, 9, s0=4)
        tr(m, "chest", "body", (0.3, 0.5, q(3.5) / 2), (q(1.5), 1.0, q(2.0)), (q(1.5) - 0.3, 0.5, q(2.0) / 2), (0, 0, -5), q(2.0) / 2, 1.0, 11, s0=0)
        tr(m, "rump", "body", (q(2.5) - 0.3, 0.5, q(3.5) / 2), (q(1.5), 1.0, q(2.0)), (0.3, 0.5, q(2.0) / 2), (0, 0, 4), q(2.0) / 2, 1.0, 11,
           s0=9)
        m.box("neck", "chest", (0.3, 0.5, q(2.5) / 2), (1.0, 1.0, 2.0), (0.8, 0.45, 1.0), (0, 0, -4), "neck")
        m.box("head", "neck", (0.3, 0.5, 1.0), (1.5, 1.0, 3.0), (1.3, 0.5, 1.5), (0, 0, 8), "head")
        m.box("snout", "head", (0.15, 1.0, 1.5), (1.0, 0.5, 2.0), (0.85, 0.5, 1.0), (0, 0, 26), "snout")
        m.box("jaw", "head", (0.3, 0.0, 1.5), (1.5, 0.5, 2.0), (1.4, 0.25, 1.0), (0, 0, 6), "jaw")
        t = LS.tail(m, "rump", (q(1.5) - 0.3, 0.6, q(2.5) / 2), [(1.5, 1.0, 1.5, 4, 0.3), (1.5, 0.5, 1.0, 8, 0.1), (1.5, 0.5, 0.5, -10, 0.05)])
        LS.pair(m, "Front", "chest", (0.6, 0.5, q(1.0)), (-0.5, 1.2), 1.0, 1.0, (1.0, 1.0), (0.5, 0.5), (0.8, 0.5, 0.8), 30, (0.5, 0.75),
                q(2.5), ankle=0.35, toes=H_FORE)
        LS.pair(m, "Hind", "rump", (q(1.0), 0.5, q(1.0)), (0.8, 1.4), 1.25, 1.25, (1.0, 1.0), (0.5, 0.5), (-1.0, 0.5, 0.6), 45, (0.5, 0.75),
                q(2.5), ankle=0.35, toes=H_HIND)
        horn = (1.5 if kind == "coast" else 1.25)
        m.meta = dict(k=0.4)
    else:
        tr(m, "body", None, (8.0, 1.05, 8), (1.5, 1.0, 2.0), (0.75, 0.5, 1.0), (0, 0, -2), 1.0, 1.0, 10, s0=3)
        tr(m, "chest", "body", (0.3, 0.5, 1.0), (1.0, 1.0, 1.5), (0.7, 0.5, 0.75), (0, 0, -6), 0.75, 1.0, 12, s0=0)
        tr(m, "rump", "body", (1.2, 0.5, 1.0), (1.0, 1.0, 1.5), (0.3, 0.5, 0.75), (0, 0, 5), 0.75, 1.0, 12, s0=6)
        m.box("neck", "chest", (0.3, 0.5, 0.75), (0.5, 1.0, 1.5), (0.4, 0.45, 0.75), (0, 0, -6), "neck")
        m.box("head", "neck", (0.2, 0.55, 0.75), (1.5, 1.5, 2.5), (1.3, 0.7, 1.25), (0, 0, 14), "head")
        m.box("snout", "head", (0.3, 1.35, 1.25), (0.5, 1.0, 1.5), (0.4, 1.0, 0.75), (0, 0, 20), "snout")
        t = LS.tail(m, "rump", (0.7, 0.6, 0.75), [(1.5, 1.0, 1.0, 4, 0.2), (1.0, 0.5, 0.5, -8, 0.05)])
        LS.pair(m, "Front", "chest", (0.5, 0.5, 0.5), (-0.4, 1.1), 1.0, 1.0, (1.0, 0.5), (0.5, 0.5), (0.8, 0.6, 0.8), 30, (0.5, 0.5), 1.5,
                ankle=0.3, toes=H_FORE[1:3])
        LS.pair(m, "Hind", "rump", (0.6, 0.5, 0.5), (0.6, 1.3), 1.0, 1.0, (1.0, 0.5), (0.5, 0.5), (-1.0, 0.6, 0.6), 45, (0.5, 0.5), 1.5,
                ankle=0.3, toes=H_HIND[1:4])
        horn = 1.0
        m.meta = dict(k=0.3)
    sk = m.by["head"].size
    # f3-10: the crown, tapered spikes of stacked shrinking boxes (darker base, pale tip), each started a quarter inside the
    # skull's back: the centre pair longest, nearly straight back; a shorter pair fanned 30 degrees out beside them; on adults a
    # short temporal spike at each back corner fanned 55 degrees. All tilted up 15 (the temporals 10) from the head's line.
    crown = [(0.5, 10, HORN_UP, 1.0, 0.0), (1.0, 30, HORN_UP, 0.7, 0.0)]
    if not baby:
        crown.append((sk[2] / 2 - 0.3, 55, HORN_UP - 5, 0.5, 0.5))
    for sd, s in (("L", 1), ("R", -1)):
        for i, (dz, yaw, up, f, back) in enumerate(crown):
            ln = horn * f
            if i == 0 and not baby:
                pieces = [(0.5, 0.75), (q4(ln * 0.5), 0.5), (max(0.5, q4(ln * 0.35)), 0.25)]
            else:
                pieces = [(0.5, 0.5), (max(0.25, q4(ln - 0.25)), 0.25)]
            spike(m, f"horn{i}{sd}", "head", (sk[0] - 0.25 - back, sk[1] - 0.3, sk[2] / 2 + s * dz), (0, -s * yaw, up), pieces, "horn",
                  side=s)
    # f3-5: the flanks rounded: a slab rolled 48 degrees down and out from each back slab's outer edge to near the ground, so the
    # body is a low flat oval in section, not a box. f3-10: along each flank slab's lower edge the fringe, small spikes pointing
    # out, a little down and back, alternately larger (a base and a tip) at the edge and smaller (one thin point) a little higher
    # up the flank, so the row waves
    segs = ("chest", "body", "rump")
    lens = [m.by[g].size[0] for g in segs]
    nsp = 6 if baby else (8 if kind == "coast" else 7)
    flank_w = {}
    for seg in segs:
        b = m.by[seg]
        L, H, W = b.size
        bl = m.by[seg + "L"]
        w, roll = bl.size[2], abs(bl.rot[0])
        over = W / 2 * math.tan(math.radians(roll)) + 0.12
        ye = H + over - w * math.sin(math.radians(roll))              # the back slab's outer top edge
        ze = w * math.cos(math.radians(roll))
        th, ang = 0.5, 48
        wf = round(max(0.5, (ye - 0.3) / math.sin(math.radians(ang))) * 2) / 2
        flank_w[seg] = wf
        for sd, s_ in (("L", 1), ("R", -1)):
            fl = f"flank{seg}{sd}"
            m.box(fl, seg, (0, ye, W / 2 + s_ * (ze - 0.05)), (L, th, wf), (0.0, th, 0.0 if s_ > 0 else wf), (s_ * ang, 0, 0), "flank",
                  side=s_, seg=seg, s0=b.meta.get("s0", 0))
    tot = sum(lens)
    for j in range(nsp):
        x = (j + 0.5) * tot / nsp
        gi = 0
        while gi < 2 and x >= lens[gi]:
            x -= lens[gi]
            gi += 1
        seg, big = segs[gi], j % 2 == 0
        wf = flank_w[seg]
        for sd, s_ in (("L", 1), ("R", -1)):
            fl = f"flank{seg}{sd}"
            up = 0.0 if big else 0.25                                  # the small ones a little higher up the flank
            zedge = (wf - up) if s_ > 0 else up
            pieces = [(0.5, 0.5), (0.75, 0.25)] if big else [(0.75, 0.25)]
            if baby:
                pieces = [(0.5, 0.5), (0.5, 0.25)] if big else [(0.5, 0.25)]
            # each spike starts a quarter inside the flank slab; its own +x points out from the flank (yaw -90 a side),
            # then turned back and tipped down toward level
            spike(m, f"fringe{seg}{sd}{j}", fl, (x, 0.25, zedge - s_ * 0.25), (s_ * FRINGE_TIP, -s_ * (90 - FRINGE_BACK), 0), pieces,
                  "fringe", side=s_, seg=seg)
    m.meta.update(tails=t, spine=["body", "chest", "rump"])
    return m


def horned_paint(F, kind="coast", baby=False):
    b, part = F.b, F.b.part
    n = len(F.ix)
    if kind == "coast":
        ground, light, dark, pale, belly = C(132, 116, 96), C(164, 150, 128), C(58, 44, 36), C(214, 204, 180), C(210, 198, 172)
    else:
        ground, light, dark, pale, belly = C(196, 172, 136), C(214, 196, 164), C(132, 100, 74), C(232, 222, 198), C(226, 216, 192)
    horncol, hornbase = C(218, 204, 174), C(150, 132, 108)
    P = lambda c: np.repeat(np.asarray(c, float)[None], n, 0)
    tip = C(236, 224, 192)                              # f3-10: pale buff tips, darker toward the base
    if part == "horn":
        f = b.meta["tier"] / max(1, b.meta["tiers"] - 1)
        c = blend(hornbase, horncol, 2 * f) if f <= 0.5 else blend(horncol, tip, 2 * f - 1)
        col = P(c)
        if b.meta["tier"] == 0 and F.nx > 1:
            col[F.ix == 0] = blend(c, hornbase, 0.5)          # the root, where it leaves the skull
        if F.f == "down":
            col = blend(col, P(hornbase), 0.25)
        return col
    if part == "fringe":                                # a point of the fringe: tan at the root, pale at the tip, underside darker
        last = b.meta["tier"] == b.meta["tiers"] - 1
        c = blend(light, pale, 0.45) if not last else blend(pale, tip, 0.5)
        if b.meta["tiers"] > 1 and b.meta["tier"] == 0:
            c = blend(ground, light, 0.6)
        return P(c if F.f != "down" else blend(c, ground, 0.5))
    if part == "flank":                                 # the rounded side: the ground colour, small pale scale points, paler low down
        col = strokes(P(blend(ground, light, 0.3)), F, 0.06)
        lowside = F.iz >= F.nz - 1 if b.meta["side"] > 0 else F.iz == 0
        col[lowside] = blend(col, P(pale), 0.3)[lowside]
        dots = (rnd(F.ix + b.meta["s0"], F.iz, np.full(n, 29)) > 0.8)
        col[dots] = blend(col, P(pale), 0.5)[dots]
        return col
    if part in ("back", "tailback"):
        t = across(F)
        s = F.ix + b.meta["s0"]
        col = strokes(np.where((t >= 4)[:, None], P(light), P(ground)), F, 0.07)
        # paired dark blotches either side of the spine, their rear edges pale; pale tubercles scattered
        row = (s + (t >= 3)) % 4
        blot = (row < 2) & (t >= 1) & (t <= 3) & (s >= 1) & ~((row == 0) & (t == 3))
        col[blot] = blend(col, P(dark), 0.82 if kind == "coast" else 0.6)[blot]
        rim = (row == 2) & (t >= 1) & (t <= 3) & (s >= 1)
        col[rim] = blend(col, P(pale), 0.65)[rim]
        tub = (rnd(s, t, np.full(n, 13)) > 0.86) & ~blot & ~rim
        col[tub] = blend(col, P(pale), 0.5)[tub]
        col[t == 0] = blend(col, P(light), 0.5)[t == 0]                 # a paler line down the spine
        return col
    if part == "belly":
        col = strokes(P(belly), F, 0.04)
        if F.f == "down":
            col[rnd(F.ix, F.iz, np.full(n, 3)) > 0.8] = blend(belly, dark, 0.4)
        return col
    if part in ("neck", "head", "snout"):
        col = strokes(P(ground), F, 0.06)
        if part == "neck" and F.f in ("north", "south"):                 # the big dark patches on the neck
            col[F.iy == 0] = dark
        if F.f in ("north", "south"):
            col[F.iy == F.ny - 1] = pale
            if part == "head":
                eye(F, col, ground, pale)
        if F.f == "up" and part == "head":
            col[rnd(F.ix, F.iz, np.full(n, 5)) > 0.75] = blend(ground, pale, 0.6)
        if F.f == "down":
            col = strokes(P(belly), F, 0.04)
        return col
    if part == "tail":
        s, r = F.ix + b.meta["s0"], ring(F)
        col = strokes(P(blend(ground, light, 0.3)), F, 0.06)
        col[(s % 3 == 0) & (r <= 1)] = blend(col, P(dark), 0.6)[(s % 3 == 0) & (r <= 1)]
        if F.f == "down":
            col = strokes(P(belly), F, 0.04)
        return col
    if part == "leg":
        col = strokes(P(blend(ground, light, 0.4)), F, 0.07, 1)
        col[F.iy % 2 == 1] = blend(col, P(dark), 0.3)[F.iy % 2 == 1]
        return col
    if part == "foot":
        return toe(F, blend(ground, light, 0.5), dark)
    if part == "jaw":
        return strokes(P(belly if F.f != "up" else ground), F, 0.04)
    raise KeyError(part)


# ------------------------------------------------------------------------------------------------ writing

def lizard_anims(m, pushup):
    """make_lizards_shapes.anims with the chuckwalla's gait numbers (scaled by the rig's own k); the horned lizards have no push-up."""
    out = LS.anims(m, "chuckwalla")
    return [a for a in out if pushup or a.code != "pushup"]


def save(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.asarray(img).astype(np.uint8), "RGBA").save(path)


def build_art(shp=None, tex=None):
    shp, tex = shp or SHP, tex or TEX
    for name in ("rattlesnake", "rattlesnake-horned", "rattlesnake-baby", "rattlesnake-horned-baby"):
        m = RS.build(name)
        m.pack()
        baby = name.endswith("-baby")
        types = ["sidewinder"] if "horned" in name else SNAKE_TYPES[:4]
        sfx = "-baby" if baby else ""
        root = m.by[m.nodes[m.root]]
        # the coil's chain re-hung so the game's JSON reader (depth about 30 levels) reads it (RS.flatten)
        flat, depth = RS.flat_shape(m.shape(RS.anims(m), REF + f"rattlesnake-{types[0]}{sfx}",
                                            attach={"Center": tuple(float(v) for v in root.size / 2)}))
        assert depth <= 20, (name, depth)
        dump(flat, shp / f"{name}.json")
        for t in types:
            save(m.paint(lambda F: RS.paint(F, m, t)), tex / f"rattlesnake-{t}{sfx}.png")
    for baby in (False, True):
        sfx = "-baby" if baby else ""
        m = fencelizard(baby)
        m.pack()
        default = "fencelizard-female-baby" if baby else "fencelizard-male"
        dump(m.shape(lizard_anims(m, True), REF + default, attach={"Center": tuple(float(v) for v in m.boxes[0].size / 2)}),
             shp / f"fencelizard{sfx}.json")
        for sex in (("female",) if baby else ("male", "female")):
            save(m.paint(lambda F: fence_paint(F, sex, baby)), tex / f"fencelizard-{sex}{sfx}.png")
        for kind in ("coast", "desert"):
            m = hornedlizard(kind, baby)
            m.pack()
            dump(m.shape(lizard_anims(m, False), REF + f"hornedlizard-{kind}{sfx}", attach={"Center": tuple(float(v) for v in m.boxes[0].size / 2)}),
                 shp / f"hornedlizard-{kind}{sfx}.json")
            save(m.paint(lambda F: horned_paint(F, kind, baby)), tex / f"hornedlizard-{kind}{sfx}.png")


def set_sizes():
    """The entities' client sizes for the new scale; nothing else in them changes (the files are edited in place, key order kept)."""
    want = {
        "rattlesnake-adult": {f"*-{t}-*": s for t, s in RS.TYPE_SIZE.items()},
        "rattlesnake-baby": RS.BABY_SIZE,
        "fencelizard-adult": {"*": FENCE_SIZE}, "fencelizard-baby": {"*": FENCE_BABY},
        "hornedlizard-adult": {f"*-{k}-*": v for k, v in HORNED_SIZE.items()},
        "hornedlizard-baby": {f"*-{k}-*": v for k, v in HORNED_BABY.items()},
    }
    for name, sizes in want.items():
        p = ENT / f"{name}.json"
        e = json.loads(p.read_text(encoding="utf-8"))
        assert set(e["client"]["sizeByType"]) == set(sizes), (name, e["client"]["sizeByType"])
        e["client"]["sizeByType"] = sizes
        p.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--art-to" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--art-to") + 1])
        build_art(out / "shapes", out / "textures")
        print("art written to", out)
        sys.exit(0)
    build_art()
    set_sizes()
    print("squamates (f3) done")
