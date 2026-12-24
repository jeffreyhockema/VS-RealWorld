"""Shapes and animations of the cottontails and the snowshoe hare (make_lagomorphs.py; docs/reviews/graphics/lagomorphs-f3.md).

Rebuilt in fauna rework 3 (2026-12-21) the way vanilla builds its hare: few large boxes at different angles following the spine, the
haunch made by the tilted hips and rump and the thigh slab lying over them, legs in three parts, a wedge face, thin ears. The rig is
the tree squirrels' toolkit (make_treesquirrel_lib.Rig: boxes in their parent's frame, two-bone limbs solved from where the foot
stands), so every pose below is written as where the hips are, how each part of the spine leans and where each foot stands.

    rabbit(P) -> Rig        P: a table from table(kind, age)
    anims(m, P) -> [Anim]   vanilla's hare's twelve animation codes, with vanilla's end and stop behaviour

Model axes: the head looks to -x, y up, z across; the animal stands on y = 0 round x = z = 8. Units are 1/16 block at size 1, two
PNG pixels each.
"""
import copy
import math

import numpy as np

from make_treesquirrel_lib import Anim, Rig, euler, rx, ry, rz

# ------------------------------------------------------------------------------------------------ tables
# The trunk is laid out where it is seen: each box by its centre in the side view (c, model units), its size (long, high, wide), its
# lean (world, degrees; + lowers the head end) and the point it hinges on its parent (pivot, a fraction of its own size). Face, ears and
# tail are given in their parent's box coordinates (x from the parent's head end, y from its underside); joints of the limbs in the
# side view too (hip and ankle: x, y and the distance out from the midline).

BASE = dict(
    scale=1.0, lie=2.6,
    # the hips: the high mass of the back half, tilted tail-down; their front top corner is the top of the back (one arch, as vanilla's hare)
    hips=dict(size=(6.4, 5.6, 5.6), c=(11.2, 5.0), world=-20),
    # the rump: a second, steeper piece that rounds the back down into the tail
    rump=dict(size=(3.0, 4.8, 5.0), c=(14.0, 4.6), world=-58, pivot=(0.2, 0.6)),
    # the chest: narrower than the hips and tilted nose-down, so the back falls from the hips to low shoulders
    chest=dict(size=(5.2, 5.0, 4.2), c=(8.0, 4.9), world=20, pivot=(0.85, 0.6)),
    neck=dict(size=(2.4, 3.4, 3.2), c=(4.7, 6.6), world=-20, pivot=(0.7, 0.3)),
    head=dict(size=(3.6, 3.4, 3.8), c=(3.6, 7.5), world=14, pivot=(0.75, 0.3)),
    # the face a wedge: snout, muzzle and nose each lower and narrower than the one behind (in the head's own coordinates)
    snout=dict(size=(1.5, 2.5, 3.0), joint=(0.3, 1.3), at=(1.2, 1.4), rot=6),
    muzzle=dict(size=(1.0, 1.5, 2.0), joint=(0.2, 1.0), at=(0.8, 0.9), rot=6),
    nose=dict(size=(0.5, 0.5, 1.0), joint=(0.1, 1.05), at=(0.3, 0.25)),
    eye=dict(size=(1.0, 1.0, 0.3), at=(0.8, 1.7), out=0.12),
    # ears: a blade broad from the side and thin from the front, and a shorter, narrower tip that rounds it; rot = (outward, turned, back)
    ear=dict(size=(2.0, 4.0, 0.5), tip=(1.0, 0.5, 0.5), joint=(2.6, 3.2, 1.5), rot=(16, 12, -32)),
    # the tail, a puff on the rump's end, in the rump's coordinates
    tail=dict(size=(2.0, 2.0, 2.4), c=(15.7, 5.6), world=30, pivot=(0.2, 0.5)),
    # the hind leg folded under the haunch: the thigh a thick mass sunk into the hips (half the body's half-width deep), only its outer
    # curve proud (f3-10: thinned under a sunk, rolled haunch plate, rabbit(): _haunch); its outer face turned back by `out`;
    # the shin back to the heel, the long foot flat in front of it
    hind=dict(hip=(12.0, 4.4, 2.0), thigh=((4.4, 3.8, 2.3), (1.4, 3.1), (2.0, 0.8)), shin=((1.2, 4.2, 1.1), (0.6, 3.8), (0.6, 0.35)),
              foot=((4.5, 0.6, 1.3), (4.0, 0.55)), ankle=(14.0, 0.6, 2.3), pole=(-1, 0.25), toe=4, out=0.1),
    fore=dict(hip=(6.4, 3.6, 1.7), thigh=((1.6, 2.4, 1.1), (0.8, 2.0), (0.8, 0.4)), shin=((1.0, 2.4, 0.9), (0.5, 2.1), (0.5, 0.25)),
              foot=((1.5, 0.5, 1.0), (1.1, 0.35)), ankle=(6.1, 0.35, 1.3), pole=(1, -0.2), pitch=0),
)

# per species, over BASE (adults): what tells them apart in the outline
SPECIES = dict(
    # desert cottontail: long upright ears, long legs for a cottontail, a big white puff
    desert=dict(),
    # mountain cottontail: shorter ears with round tips, a little stockier
    mountain=dict(ear=dict(size=(1.5, 3.4, 0.5)), hips=dict(size=(6.4, 5.4, 6.0)), hind=dict(hip=(12.0, 4.4, 2.26))),
    # brush rabbit: small, compact and round, short rounded ears, short legs, a small tail
    brush=dict(ear=dict(size=(1.5, 2.8, 0.5), tip=(1.0, 0.5, 0.5), rot=(12, 20, -14)),
               tail=dict(size=(1.5, 1.5, 1.8), c=(15.4, 5.4), world=28),
               hind=dict(hip=(12.0, 4.4, 1.83), foot=((3.5, 0.6, 1.2), (3.1, 0.55))), fore=dict(ankle=(5.6, 0.35, 1.3))),
    # snowshoe hare: the great furred hind feet; ears shorter than a jackrabbit's; a small tail
    snowshoe=dict(ear=dict(size=(1.5, 3.6, 0.5), rot=(10, 20, -18)),
                  tail=dict(size=(1.5, 1.5, 1.8), c=(15.4, 5.4), world=28),
                  hind=dict(hip=(12.0, 4.4, 1.84), foot=((6.0, 0.8, 2.0), (5.4, 0.7)), ankle=(13.8, 0.75, 2.4), toe=3)),
)

# the young on top of their species' table: a big round head with a short face, short ears and legs, a round body
YOUNG = dict(
    scale=0.75, lie=2.1,
    hips=dict(size=(5.0, 4.6, 5.0), c=(10.6, 3.5), world=-18),
    rump=dict(size=(2.5, 3.6, 4.4), c=(12.9, 3.3), world=-56, pivot=(0.2, 0.6)),
    chest=dict(size=(3.8, 3.8, 3.6), c=(7.9, 3.4), world=16, pivot=(0.85, 0.6)),
    neck=dict(size=(2.0, 3.0, 2.8), c=(6.2, 4.6), world=-20, pivot=(0.7, 0.3)),
    head=dict(size=(4.0, 3.5, 4.0), c=(5.4, 5.6), world=8, pivot=(0.75, 0.3)),
    snout=dict(size=(1.0, 2.0, 2.6), joint=(0.3, 1.2), at=(0.8, 1.2), rot=6),
    muzzle=dict(size=(0.5, 1.5, 2.0), joint=(0.2, 0.8), at=(0.4, 0.9), rot=4),
    eye=dict(size=(1.0, 1.0, 0.3), at=(1.15, 1.15), out=0.12),      # with its dark rim painted round it on the head: a baby's large eye
    tail=dict(size=(1.5, 1.5, 1.6), c=(14.2, 4.2), world=26, pivot=(0.2, 0.5)),
    hind=dict(hip=(11.2, 3.0, 1.70), thigh=((4.2, 3.6, 2.3), (1.1, 2.8), (1.8, 0.6)), shin=((1.0, 3.0, 0.9), (0.5, 2.7), (0.5, 0.3)),
              foot=((3.0, 0.5, 1.0), (2.6, 0.45)), ankle=(12.4, 0.48, 1.8), out=0.1),
    fore=dict(hip=(7.6, 2.4, 1.5), thigh=((1.2, 1.8, 0.9), (0.6, 1.5), (0.6, 0.3)), shin=((0.9, 1.8, 0.8), (0.45, 1.6), (0.45, 0.2)),
              foot=((1.0, 0.5, 0.9), (0.7, 0.3)), ankle=(7.3, 0.3, 1.1)),
)
YOUNG_SP = dict(
    desert=dict(ear=dict(size=(1.5, 3.0, 0.5), tip=(1.0, 0.5, 0.5), joint=(3.0, 3.3, 1.4))),
    mountain=dict(ear=dict(size=(1.5, 2.6, 0.5), tip=(1.0, 0.5, 0.5), joint=(3.0, 3.3, 1.4))),
    brush=dict(ear=dict(size=(1.5, 2.2, 0.5), tip=(1.0, 0.5, 0.5), joint=(3.0, 3.3, 1.4)), hind=dict(hip=(11.2, 3.0, 1.52))),
    snowshoe=dict(ear=dict(size=(1.5, 2.6, 0.5), tip=(1.0, 0.5, 0.5), joint=(3.0, 3.3, 1.4)),
                  hind=dict(hip=(11.2, 3.0, 1.53), foot=((4.0, 0.6, 1.4), (3.5, 0.55)), ankle=(12.6, 0.6, 2.1))),
)


def merged(base, over):
    p = copy.deepcopy(base)
    for k, v in over.items():
        p[k] = {**p.get(k, {}), **v} if isinstance(v, dict) else v
    return p


# the tables are drawn at a comfortable size and brought to the animal's length by K (nose to tail, model units at the entity's size):
# lengths are multiplied by it, box sizes then snapped to whole texels (half units), angles and fractions kept
K = dict(desert=0.88, mountain=0.885, brush=0.82, snowshoe=0.815)
GEOM = {"size", "c", "joint", "at", "tip", "hip", "ankle", "thigh", "shin", "foot"}


def _snap(v):
    return max(0.5, round(v * 2) / 2) if v >= 0.75 else round(v, 3)


def _scaled(P, k):
    def sc(key, v):
        if key in ("c", "hip", "ankle"):
            return (8 + (v[0] - 8) * k, v[1] * k, *(x * k for x in v[2:]))
        if key in ("size", "tip"):
            return tuple(_snap(x * k) for x in v)
        if key in ("thigh", "shin", "foot"):
            return (tuple(_snap(x * k) for x in v[0]), *(tuple(x * k for x in j) for j in v[1:]))
        return tuple(x * k for x in v)
    out = {}
    for name, d in P.items():
        if isinstance(d, dict):
            out[name] = {key: (sc(key, v) if key in GEOM else v) for key, v in d.items()}
            if name == "eye":                                              # the eye on whole texels of the head, so its ring can be painted
                out[name]["at"], out[name]["size"] = tuple(round(x * k * 2) / 2 for x in d["at"]), d["size"]
        else:
            out[name] = d
    out["scale"] = P["scale"] * k
    out["lie"] = P["lie"] * k
    return out


def table(kind, age):
    P = merged(BASE, SPECIES[kind])
    if age == "baby":
        P = merged(P, YOUNG)
        P = merged(P, YOUNG_SP[kind])
    return _scaled(P, K[kind])


# ------------------------------------------------------------------------------------------------ the body

def _place(m, name, parent, part, d, parent_lean=0.0):
    """A trunk box from its place in the side view: centre c, lean, hinged on its parent at `pivot` (fractions of its size)."""
    size = np.array(d["size"], float)
    at = np.array([*(np.array(d.get("pivot", (0.5, 0.5))) * size[:2]), size[2] / 2])
    origin = np.array([*d["c"], 8.0]) + rz(d["world"]) @ (at - size / 2)
    if parent is None:
        return m.box(name, None, origin, size, at, (0, 0, d["world"]), part)
    Rp, tp = m.world(parent)
    return m.box(name, parent, Rp.T @ (origin - tp), size, at, (0, 0, d["world"] - parent_lean), part)


# f3-8: the trunk masses in octagon section, as the whales, seals, pronghorn and horses (make_rodents_f3.mass): the named box stays as
# the joint (its place, pivot and children unchanged, no faces of its own); under it a core cut down by the top and bottom chamfers, a
# narrower top and bottom, the four long edges covered by slabs rolled about the long axis (a sin(angle) + 0.25 thick, at least 0.6),
# and where asked the ends' top or bottom edge covered by a slab rolled about the cross axis, so the side outline rounds off there.
# top, bot: the cut as a share of the half-width; rt, rb: its angle from the horizontal; ends: (end, edge, angle) with end -1 the head
# end, +1 the tail end, edge +1 top, -1 bottom; run: how far the long slabs reach past an end that meets another mass.
OCT = dict(
    # run: (head end, tail end); 0 where the end is free or its neighbour sits lower (a slab end there would stand out as a shard)
    Hips=dict(top=0.5, bot=0.4, rt=40, rb=32, ends=((1, 1, 38),), run=(0.0, 0.0)),
    Rump=dict(top=0.55, bot=0.35, rt=42, rb=30, ends=((-1, 1, 40), (1, 1, 40)), run=(0.2, 0.0)),
    Chest=dict(top=0.5, bot=0.5, rt=40, rb=40, ends=((-1, 1, 34), (-1, -1, 40)), run=(0.0, 0.3)),
)


HIP = 2                                                                    # f3-9: steps in each hip triangle


def _rolled(m, name, o):
    b = m.by[name]
    Lx, H, W = (float(v) for v in b.size)
    part = b.part
    b.faces = ()
    hx, hh, hw = Lx / 2, H / 2, W / 2
    at, ab = o["top"] * hw, o["bot"] * hw
    vt, vb = at * math.tan(math.radians(o["rt"])), ab * math.tan(math.radians(o["rb"]))
    vt = min(vt, 0.74)                         # the top box rises at most 1.5 texels over the core (stepcheck); the roof slabs lie flatter
    rt = math.degrees(math.atan2(vt, at))
    run0, run1 = o.get("run", (0.2, 0.2))
    ends = {(e, g): a for e, g, a in o.get("ends", ())}
    cut = {(e, g): (vt if g > 0 else vb) / math.tan(math.radians(a)) for (e, g), a in ends.items()}

    def box(nm, ext, r=(0, 0, 0)):
        x0, x1, y0, y1, z0, z1 = ext
        sz = (x1 - x0, y1 - y0, z1 - z0)
        c = ((x0 + x1) / 2 + hx, (y0 + y1) / 2 + hh, (z0 + z1) / 2 + hw)          # centred coordinates to the box's own
        m.box(nm, name, c, sz, tuple(v / 2 for v in sz), r, part)

    up = lambda v: math.ceil(v * 2 - 1e-6) / 2                             # whole texels (vanilla's density): grown into the body


    yc = hh - vt
    box(name + "Core", (-hx, hx, -hh + vb, yc, -hw, hw))                # exact: a core grown down stands out of the bilge rolls
    tx0, tx1 = -hx + cut.get((-1, 1), 0), hx - cut.get((1, 1), 0)
    bx0, bx1 = -hx + cut.get((-1, -1), 0), hx - cut.get((1, -1), 0)
    # f3-9: lengths and widths exact (a slab grown along its cut stands out of the outline as a shard); only the depths grow, inward
    box(name + "Top", (tx0, tx1, hh - up(vt + 0.02), hh, -hw + at, hw - at))
    box(name + "Under", (bx0, bx1, -hh, -hh + up(vb + 0.02), -hw + ab, hw - ab))
    for tag, a_, v_, ang, sg, x0, x1 in (("T", at, vt, rt, 1, tx0, tx1), ("B", ab, vb, o["rb"], -1, bx0, bx1)):
        if a_ < 0.05:
            continue
        t = up(max(0.6, a_ * math.sin(math.radians(ang)) + 0.25))
        Ls = math.hypot(a_, v_)                                            # exactly the cut: the core and top/under lie under its ends
        k0, k1 = (-1, sg) in ends, (1, sg) in ends
        e0, e1 = x0 - (0 if k0 else run0), x1 + (0 if k1 else run1)        # a long roll stops where an end cap begins
        for side, sfx in ((1, "L"), (-1, "R")):
            my, mz = sg * (hh - v_ / 2), side * (hw - a_ / 2)
            ny, nz = sg * math.cos(math.radians(ang)), side * math.sin(math.radians(ang))
            cy, cz = my - ny * t / 2, mz - nz * t / 2                          # the outer face on the cut, the thickness inward
            box(f"{name}Slab{tag}{sfx}", (e0, e1, cy - t / 2, cy + t / 2, cz - Ls / 2, cz + Ls / 2), (sg * side * ang, 0, 0))
    for (e, g), a in ends.items():
        v_ = vt if g > 0 else vb
        ce = cut[(e, g)]
        t = up(max(0.6, v_ * math.cos(math.radians(a)) + 0.25))
        Ls = math.hypot(ce, v_)
        mx, my = e * (hx - ce / 2), g * (hh - v_ / 2)
        nx, ny_c = e * math.sin(math.radians(a)), g * math.cos(math.radians(a))
        cx, cy = mx - nx * t / 2, my - ny_c * t / 2
        zw = hw - (at if g > 0 else ab)                                    # the cap as wide as the top: its corners stay under the rolls' planes
        box(f"{name}Slab{'F' if e < 0 else 'K'}{'T' if g > 0 else 'B'}", (cx - Ls / 2, cx + Ls / 2, cy - t / 2, cy + t / 2, -zw, zw),
            (0, 0, -e * g * a))
        # f3-9: the hip where a long roll stops and this cap begins. The true corner is two right triangles, one in each roll's plane,
        # meeting on the hip line; each is filled by a staircase of HIP steps lying in that plane (the roll's own angle and depth),
        # every step's outer corner on or under the hip line, so nothing rises out of the outline and the hole is two-thirds closed.
        ang = rt if g > 0 else o["rb"]
        a_ = at if g > 0 else ab
        if a_ < 0.05:
            continue
        tr = up(max(0.6, a_ * math.sin(math.radians(ang)) + 0.25))
        Lr = math.hypot(a_, v_)
        xe = e * (hx - ce)
        for side, sfx in ((1, "L"), (-1, "R")):
            ny, nz = g * math.cos(math.radians(ang)), side * math.sin(math.radians(ang))
            for i in range(1, HIP + 1):
                s0, s1 = 0.0, Lr * (HIP + 1 - i) / (HIP + 1)            # up the roll's slope from its outer foot
                k0, k1 = ce * (i - 1) / (HIP + 1), ce * i / (HIP + 1)     # along the body past the roll's end
                sm = (s0 + s1) / 2
                py_, pz_ = g * (hh - v_) + g * v_ * sm / Lr, side * hw - side * a_ * sm / Lr
                cy_, cz_ = py_ - ny * tr / 2, pz_ - nz * tr / 2
                xm = xe + e * (k0 + k1) / 2
                box(f"{name}SlabS{i}{'a' if e < 0 else 'b'}{'T' if g > 0 else 'B'}{sfx}",
                    (xm - (k1 - k0) / 2, xm + (k1 - k0) / 2, cy_ - tr / 2, cy_ + tr / 2, cz_ - (s1 - s0) / 2, cz_ + (s1 - s0) / 2),
                    (g * side * ang, 0, 0))
                s0, s1 = 0.0, Ls * (HIP + 1 - i) / (HIP + 1)            # up the cap's slope from its outer foot
                z0, z1 = a_ * (i - 1) / (HIP + 1), a_ * i / (HIP + 1)     # across the body past the cap's side
                sm = (s0 + s1) / 2
                px_, py_ = e * hx - e * ce * sm / Ls, g * (hh - v_) + g * v_ * sm / Ls
                cx_, cy_ = px_ - nx * t / 2, py_ - ny_c * t / 2
                zm = side * (hw - a_ + (z0 + z1) / 2)
                box(f"{name}Slab{'F' if e < 0 else 'K'}{i}{'T' if g > 0 else 'B'}{sfx}",
                    (cx_ - (s1 - s0) / 2, cx_ + (s1 - s0) / 2, cy_ - t / 2, cy_ + t / 2, zm - (z1 - z0) / 2, zm + (z1 - z0) / 2),
                    (0, 0, -e * g * a))



# f3-10 ("the thigh a big flat board bolted on the flank, its front and top edges a lit rim and a hard shadow line"): the equids'
# method. The thigh box is thinned under the skin; a plate on it carries the haunch, tilted so its front and top corners lie
# `sink` under the trunk's surface and its rear corner stands `proud` out of it (both from the flank's width: over the belly's
# roll the lower front may show a little); its four edges are rolled at 45 degrees by planks `roll` wide, the corners left to the
# body. Joint, pivot and keys are the thigh's.
HAUNCH = dict(sink=0.15, proud=0.4, roll=0.5)


def _envelope(m):
    """The trunk's outline: per octagon frame its world transform, half-sizes and cut planes (as _rolled builds them)."""
    env = []
    for fr, o in OCT.items():
        Lx, H, W = (float(v) for v in m.by[fr].size)
        hx, hh, hw = Lx / 2, H / 2, W / 2
        at, ab = o["top"] * hw, o["bot"] * hw
        vt = min(at * math.tan(math.radians(o["rt"])), 0.74)
        vb = ab * math.tan(math.radians(o["rb"]))
        pl = [(np.array([0, at, vt]), vt * hw + at * (hh - vt)), (np.array([0, -ab, vb]), vb * hw + ab * (hh - vb))]
        for e, g, a in o.get("ends", ()):
            v = vt if g > 0 else vb
            ce = v / math.tan(math.radians(a))
            pl.append((np.array([v * e, ce * g, 0]), v * hx + ce * (hh - v)))
        R, t = m.world(fr)
        env.append((R, t, np.array([hx, hh, hw]), [(n / np.linalg.norm(n), k / np.linalg.norm(n)) for n, k in pl]))
    return env


def _outside(env, p):
    """How far the world point p lies outside the trunk (negative: inside)."""
    best = 1e9
    for R, t, h, pl in env:
        q = R.T @ (p - t) - h
        qa = np.array([q[0], q[1], abs(q[2])])
        best = min(best, max([abs(q[0]) - h[0], abs(q[1]) - h[1], abs(q[2]) - h[2]] + [n @ qa - k for n, k in pl]))
    return best


def _skin(env, x, y, flank):
    """The trunk's surface across (out from the midline) at the side-view point (x, y); the flank's when no trunk is there."""
    lo, hi = 0.0, 6.0
    if _outside(env, np.array([x, y, 8.0])) > 0:
        return flank
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _outside(env, np.array([x, y, 8.0 + mid])) <= 0 else (lo, mid)
    return lo


def _haunch(m, env, name, s, h):
    b = m.by[name]
    L, H, T = (float(v) for v in b.size)
    R, t = m.world(name)
    flank = float(m.by["Hips"].size[2]) / 2
    zo = T if s > 0 else 0.0                                             # the thigh's outer face (its z is the world's +z both sides)
    # the outward lift each corner needs, from the thigh's outer face: front (0, 0), top (0, H), rear (L, H) [bottom (L, 0) follows]
    def lift(u, v, want):
        p = R @ np.array([u, v, zo]) + t
        sk = _skin(env, p[0], p[1], flank)
        sk = max(sk, flank - 0.25)                                       # measured from the flank, not the belly's roll or the
                                                                         # narrower rump: the haunch hangs over them a little
        return s * (8.0 + s * (sk + want) - p[2]) / R[2, 2]
    of, ot = lift(0, 0, -h["sink"]), lift(0, H, -h["sink"])
    # sampled over the face where the body is behind it: the front and top edges kept `sink` under the skin all along (the roof
    # and the rump narrow it), and the fall to the rear held so no point stands more than `proud` out
    grid = [(u, v) for u in np.linspace(0, L, 9) for v in np.linspace(0, H, 9)]
    body = lambda u, v: _outside(env, (lambda p: np.array([p[0], p[1], 8.0]))(R @ np.array([u, v, zo]) + t)) <= 0
    grid = [(u, v) for u, v in grid if body(u, v)]
    base = lambda v: of + (ot - of) * v / H
    over = [base(v) - lift(u, v, -h["sink"]) for u, v in grid if u < 1e-6 or v > H - 1e-6]
    if over and max(over) > 0:
        of, ot = of - max(over), ot - max(over)
    g = lift(L, H, h["proud"]) - ot
    for u, v in grid:
        if u > L * 0.1:
            g = min(g, (lift(u, v, h["proud"]) - base(v)) * L / u)
    orr = ot + g
    o = lambda u, v: of + (ot - of) * v / H + (orr - ot) * u / L
    corners = [o(0, 0), o(0, H), o(L, H), o(L, 0)]
    # the thigh under the plate: its outer face under the rolls' feet (the roll's width and a little under the plate's lowest
    # corner). Thinned to half at most, the rest by moving the box inward on its pivot (pivot, joint and keys stay; the children
    # keep their places in the world)
    need = max(0.0, h["roll"] + 0.05 - min(corners))
    if need > 0:
        thin = min(need, T * 0.5)
        mv = need - thin                                                 # the inner face moves in by this, the outer by `need`
        b.size = np.array([L, H, T - thin])
        dz = -mv if s > 0 else need                                      # the box's from moves (its own z): L inward is -z, R is +z
        b.frm = b.frm + np.array([0, 0, dz])
        for c in m.boxes:
            if c.parent == name:
                c.origin = c.origin - np.array([0, 0, dz])
                c.frm = c.frm - np.array([0, 0, dz])
        T -= thin
        zo = T if s > 0 else 0.0
        corners = [c + need for c in corners]
        of, ot, orr = of + need, ot + need, orr + need
    P_ = lambda u, v: np.array([u, v, zo + s * o(u, v)])
    ex = P_(L, H / 2) - P_(0, H / 2)
    ey = P_(L / 2, H) - P_(L / 2, 0)
    z_ = np.cross(ex, ey)
    z_ = z_ / np.linalg.norm(z_) * (1 if z_[2] > 0 else -1)
    x_ = ex - (ex @ z_) * z_
    x_ /= np.linalg.norm(x_)
    y_ = np.cross(z_, x_)
    M = np.column_stack([x_, y_, z_])
    Lp, Hp = float(np.linalg.norm(ex)), float(ey @ y_)
    Co = P_(L / 2, H / 2)
    spread = max(corners) - min(corners)
    tp = math.ceil((spread + 0.6) * 2) / 2
    a = h["roll"]
    th = a * math.sqrt(0.5) + 0.25
    out = s * z_
    inner = "north" if s > 0 else "south"
    faces = [f for f in ("north", "east", "south", "west", "up", "down") if f != inner]

    def put(nm, ctr, size, Mb, fs):
        m.box(nm, name, tuple(ctr), tuple(size), tuple(np.array(size) / 2), tuple(euler(Mb)), "hind1", faces=fs, side=s)
    put(name + "Plate", Co - out * tp / 2, (Lp - 2 * a, Hp - 2 * a, tp), M, faces)
    # the rolls: each a plank whose outer face runs from the plate's face, `a` in from the edge, down 45 degrees to the edge
    r2 = math.sqrt(0.5)
    for tag, d, Mr in (("Rear", x_, M @ ry(45.0 * s)), ("Front", -x_, M @ ry(-45.0 * s)),
                       ("Foot", -y_, M @ rx(45.0 * s)), ("Top", y_, M @ rx(-45.0 * s))):
        along = tag in ("Rear", "Front")
        half = Lp / 2 if along else Hp / 2
        mid = Co + d * (half - a / 2) - out * (a / 2)
        nrm = (d + out) * r2
        size = (a / r2, Hp - 2 * a, th) if along else (Lp - 2 * a, a / r2, th)
        put(name + "Plate" + tag, mid - nrm * th / 2, size, Mr, faces)


def _local(m, parent, p):
    """A side-view point (x, y, out from the midline) in the parent box's coordinates, the out kept on the +z side."""
    Rp, tp = m.world(parent)
    q = Rp.T @ (np.array([p[0], p[1], 8.0]) - tp)
    return (q[0], q[1], m.by[parent].size[2] / 2 + p[2])


def rabbit(P):
    m = Rig()
    _place(m, "Hips", None, "hips", P["hips"])
    _place(m, "Rump", "Hips", "rump", P["rump"], P["hips"]["world"])
    _place(m, "Chest", "Hips", "chest", P["chest"], P["hips"]["world"])
    _place(m, "Neck", "Chest", "neck", P["neck"], P["chest"]["world"])
    _place(m, "Head", "Neck", "head", P["head"], P["neck"]["world"])
    hs = P["head"]["size"]
    z = hs[2] / 2
    w, c, n, e, y = P["snout"], P["muzzle"], P["nose"], P["ear"], P["eye"]
    m.box("Snout", "Head", (*w["joint"], z), w["size"], (*w["at"], w["size"][2] / 2), (0, 0, w["rot"]), "snout")
    m.box("Muzzle", "Snout", (*c["joint"], w["size"][2] / 2), c["size"], (*c["at"], c["size"][2] / 2), (0, 0, c["rot"]), "muzzle")
    m.box("Nose", "Muzzle", (*n["joint"], c["size"][2] / 2), n["size"], (*n["at"], n["size"][2] / 2), (0, 0, 0), "nose")
    for s, t in ((1, "L"), (-1, "R")):
        m.box(t + "Eye", "Head", (*y["at"], hs[2] + y["out"] - y["size"][2] if s > 0 else -y["out"]), y["size"], (0, 0, 0), (0, 0, 0), "eye", side=s)
        o = e["size"]
        m.box(t + "Ear", "Head", (*e["joint"][:2], z + s * e["joint"][2]), o, (o[0] / 2, 0.25, o[2] / 2), (e["rot"][0] * s, e["rot"][1] * s, e["rot"][2]), "ear", side=s)
        i = e["tip"]
        m.box(t + "EarTip", t + "Ear", (o[0] / 2, o[1], o[2] / 2), i, (i[0] / 2, 0, i[2] / 2), (0, 0, 0), "eartip", side=s)
    t = P["tail"]
    _place(m, "Tail", "Rump", "tail", t, P["rump"]["world"])
    q = lambda b, k: (b[k][0], (*b[k][1], b[k][0][2] / 2), (*b[k][2], b[k][0][2] / 2) if len(b[k]) > 2 else None)
    for key, parent in (("hind", "Hips"), ("fore", "Chest")):
        L = P[key]
        hx, hy, hz = _local(m, parent, L["hip"])
        zc = m.by[parent].size[2] / 2
        for s, tg in ((1, "L"), (-1, "R")):
            m.limb(tg + key.capitalize(), parent, (hx, hy, zc + s * (hz - zc)), q(L, "thigh"), q(L, "shin"), q(L, "foot"),
                   (L["ankle"][0], L["ankle"][1], 8 + s * L["ankle"][2]), L.get("pitch", 0), L["pole"], s, key, toe=L.get("toe", 0),
                   zref=(L.get("out", 0) * s, 0, 1))
    for nm, o in OCT.items():
        _rolled(m, nm, o)
    env = _envelope(m)
    for s, tg in ((1, "L"), (-1, "R")):
        _haunch(m, env, tg + "HindThigh", s, P.get("haunch", HAUNCH))
    return m


# ------------------------------------------------------------------------------------------------ poses

class Stage:
    """Poses in the terms one sees: where the hips are and how they lean, how chest, neck, head and tail lean, where each foot stands."""
    def __init__(self, m, P):
        self.m, self.P = m, P
        self.hx, self.hy = P["hips"]["c"]
        self.lean0 = {k: P[k.lower()]["world"] for k in ("Hips", "Rump", "Chest", "Neck", "Head", "Tail")}

    def pose(self, hips=None, rump=None, chest=None, neck=None, head=None, tail=None, ears=0, feet=None, yaw=None, roll=None, earx=0, plant=True):
        """hips (x, y, lean); rump, chest, neck, head, tail: leans in the side plane (None = as at rest, the rump and tail moving with
        the hips); ears: added back-turn (- folds them back); feet {tag: (x, y, pitch[, out])}: where the ankle is; yaw {part: deg}."""
        L0 = self.lean0
        hips = hips or (self.hx, self.hy, L0["Hips"])
        dh = hips[2] - L0["Hips"]
        lean = {"Hips": hips[2], "Chest": chest, "Neck": neck, "Head": head,
                "Rump": L0["Rump"] + dh if rump is None else rump}
        lean = {k: L0[k] if v is None else v for k, v in lean.items()}
        lean["Tail"] = (L0["Tail"] + lean["Rump"] - L0["Rump"]) if tail is None else tail
        out = {}
        for k, par in (("Hips", None), ("Rump", "Hips"), ("Chest", "Hips"), ("Neck", "Chest"), ("Head", "Neck"), ("Tail", "Rump")):
            out[k] = dict(rz=(lean[k] - (lean[par] if par else 0)) - (L0[k] - (L0[par] if par else 0)))
        for k, v in (yaw or {}).items():
            out.setdefault(k, {})["ry"] = v
        if ears or earx:
            out["LEar"], out["REar"] = dict(rz=ears, rx=earx), dict(rz=ears, rx=-earx)
        w = -hips[2] * math.pi / 180
        dx, dy = hips[0] - self.hx, hips[1] - self.hy
        out["Hips"].update(ox=dx * math.cos(w) - dy * math.sin(w), oy=dx * math.sin(w) + dy * math.cos(w))
        mv = {}
        for L in self.m.limbs:
            f = (feet or {}).get(L["tag"]) or (feet or {}).get(L["tag"][1:])
            if f:
                mv[L["tag"]] = (f[0] - L["ankle"][0], f[1] - L["ankle"][1], (f[3] if len(f) > 3 else 0) * (1 if L["tag"][0] == "L" else -1), f[2] - L["pitch"])
        if plant:
            out = self.m.plant(out, mv)
        if roll:
            a, y = roll
            out["Hips"]["rx"] = a
            c, s = math.cos(a * math.pi / 180), math.sin(a * math.pi / 180)
            ddx, ddy, ddz = dx, (y - self.hy) * c, -(y - self.hy) * s
            out["Hips"].update(ox=ddx * math.cos(w) - ddy * math.sin(w), oy=ddx * math.sin(w) + ddy * math.cos(w), oz=ddz)
        return out


def anims(m, P):
    S = Stage(m, P)
    k = P["scale"]
    L0 = S.lean0
    H, C, N, D, T = (L0[n] for n in ("Hips", "Chest", "Neck", "Head", "Tail"))
    hx, hy = S.hx, S.hy
    ax, g = P["hind"]["ankle"][:2]
    fx, fg = P["fore"]["ankle"][:2]
    reach = P["hind"]["foot"][1][0]                                       # heel to toe
    LF = next(L for L in m.limbs if L["tag"] == "LFore")
    fore_hip = LF["hip"]
    reach_f = float(np.linalg.norm(LF["v1"]) + np.linalg.norm(LF["v2"]))
    A = []

    def heel(x, y, pitch):
        """A hind foot by its toe tip: x units from the rest toe, y over the ground, the heel lifted by pitch (rolling over the toes)."""
        a = math.radians(pitch)
        return (ax - reach + x * k + reach * math.cos(a), g + y * k + reach * math.sin(a), pitch)

    def go(dx=0.0, dy=0.0, dl=0.0, chest=0.0, neck=0.0, head=0.0, tail=0.0, rump=None, ears=0, earx=0, hind=(0, 0, 0), fore=(0, 0, 0),
           lfore=None, rfore=None, sep=0.0, yaw=None, **kw):
        f = {}
        if sep:
            f["LHind"], f["RHind"] = heel(hind[0] + sep, *hind[1:]), heel(hind[0] - sep, *hind[1:])
        else:
            f["Hind"] = heel(*hind)
        spine = dict(hips=(hx + dx * k, hy + dy * k, H + dl), rump=None if rump is None else L0["Rump"] + rump, chest=C + chest, neck=N + neck,
                     head=D + head, tail=T + tail, ears=ears, earx=earx, yaw=yaw, **kw)
        bare = None

        def fo(d):
            """A forefoot: (dx, dy, pitch) from its rest place on the ground, or ("hang", along, down, pitch): held off the ground, the paw
            at fractions of the leg's reach forward of and below the shoulder wherever the chest is."""
            nonlocal bare
            if d[0] != "hang":
                return (fx + d[0] * k, fg + d[1] * k, P["fore"].get("pitch", 0) + d[2])
            if bare is None:
                bare = S.pose(**spine, plant=False)
            R, t = m.world("Chest", bare)
            sh = R @ fore_hip + t
            return (sh[0] - d[1] * reach_f, max(sh[1] - d[2] * reach_f, fg), d[3])
        f["LFore"], f["RFore"] = fo(lfore or fore), fo(rfore or fore)
        return S.pose(**spine, feet=f)

    def add(code, frames, keys, **kw):
        a = Anim(code, frames, **kw)
        for f, p in keys:
            a.key(f, go(**p))
        A.append(a)
        return a

    once = dict(end="Stop", stopped="PlayTillEnd")

    # idle: crouched, the nose working, one ear turning, a look round
    add("idle", 30, [(0, {}), (4, dict(head=-2)), (7, dict(head=0)), (10, dict(head=-2, ears=-6)), (14, dict(head=0, ears=-6)),
                     (20, dict(head=1, yaw={"Head": 10}, ears=-2)), (26, dict(head=0, yaw={"Head": 4}))])
    # sit: up on the haunches, the forepaws off the ground, ears high: on watch
    up = dict(dx=0.6, dy=0.5, dl=-26, rump=-14, chest=-34, neck=-6, head=-8, tail=-6, ears=8)
    add("sit", 30, [(0, dict(up, fore=("hang", 0.15, 0.85, 20))), (15, dict(up, fore=("hang", 0.15, 0.82, 20), head=-6, yaw={"Head": -8})),
                    (29, dict(up, fore=("hang", 0.15, 0.85, 20)))])
    # lie: flat on the belly, the hind feet out beside it, ears laid back
    flat = dict(dx=0.0, dy=-1.1, dl=-2, chest=-6, neck=6, head=-6, ears=-34, hind=(0.4, 0, 0), fore=(-1.2, 0, 0))
    add("lie", 30, [(0, flat), (15, dict(flat, dy=-1.05, head=-5)), (29, flat)])
    # sleep: the same, the head tucked down, ears along the back
    ball = dict(dx=0.2, dy=-1.2, dl=-2, chest=-2, neck=14, head=12, ears=-58, earx=-10, hind=(0.4, 0, 0), fore=(-0.6, 0, 0))
    add("sleep", 30, [(0, ball), (15, dict(ball, dy=-1.14, chest=-3)), (29, ball)])
    # sniff: sits half up, the nose raised and working, then down to the ground
    half = dict(dx=0.3, dy=0.3, dl=-12, rump=-6, chest=-16, neck=-4, fore=("hang", 0.1, 0.88, 8), ears=4)
    add("sniff", 57, [(0, {}), (8, dict(half, head=-10)), (14, dict(half, head=-6)), (20, dict(half, head=-10)), (26, dict(half, head=-6)),
                      (34, dict(half, head=-12, yaw={"Head": 12})), (44, dict(dl=4, chest=10, neck=22, head=16)), (52, dict(dl=4, chest=10, neck=22, head=20))], **once)
    # dig: down on the forelegs, the paws scraping the ground in turn
    dn = dict(dx=0.2, dy=0.2, dl=8, chest=14, neck=26, head=18, ears=-6)
    keys = []
    for i, f in enumerate(range(0, 40, 4)):
        a, b = ((-0.9, 0.9, 40), (0.5, 0, -10)) if i % 2 else ((0.5, 0, -10), (-0.9, 0.9, 40))
        keys.append((f, dict(dn, lfore=a, rfore=b, head=18 + 4 * (i % 2))))
    keys[0] = (0, {})
    add("dig", 40, keys + [(39, {})], **once)
    keys = []
    for i, f in enumerate(range(0, 75, 4)):
        a, b = ((-0.9, 1.0, 44), (0.6, 0, -10)) if i % 2 else ((0.6, 0, -10), (-0.9, 1.0, 44))
        keys.append((f, dict(dn, dl=10 + (i % 3), lfore=a, rfore=b, head=20 + 3 * (i % 2))))
    keys[0] = (0, {})
    add("longdig", 75, keys + [(74, {})], **once)
    # attack: rears up and boxes with the forepaws
    rear = dict(dx=0.9, dy=1.0, dl=-40, rump=-26, chest=-52, neck=-4, head=-4, tail=-10, ears=-20)
    add("attack", 55, [(0, {}), (10, dict(rear, lfore=("hang", 0.6, 0.5, 60), rfore=("hang", 0.3, 0.75, 40))), (16, dict(rear, lfore=("hang", 0.3, 0.75, 40), rfore=("hang", 0.6, 0.5, 70))),
                       (22, dict(rear, lfore=("hang", 0.6, 0.5, 60), rfore=("hang", 0.3, 0.75, 40))), (28, dict(rear, lfore=("hang", 0.3, 0.75, 40), rfore=("hang", 0.6, 0.5, 70))),
                       (40, dict(half)), (54, {})], **once)
    # walk: slow hops, the forefeet set down first, the hind feet swing up beside them
    add("walk", 18, [
        (0, dict(dx=0.0, dy=0.0, dl=0, hind=(0, 0, 0), fore=(0, 0, 0))),
        (4, dict(dx=-0.8, dy=0.4, dl=6, chest=6, neck=4, hind=(0, 0, 24), fore=("hang", 0.35, 0.85, 20), ears=-4)),
        (8, dict(dx=-1.8, dy=0.6, dl=10, chest=10, neck=6, head=2, hind=(0.2, 0.6, 30), fore=(-2.4, 0, 0), ears=-6)),
        (12, dict(dx=-1.2, dy=0.5, dl=0, chest=4, hind=(-1.2, 0.6, 0), fore=(-2.0, 0, 0), ears=-4)),
        (15, dict(dx=-0.3, dy=0.0, dl=-2, hind=(-0.6, 0, 0), fore=("hang", 0.1, 0.9, 10)))])
    # run: long bounds, the body stretched in the air, then gathered with the hind feet landing before the forefeet
    add("run", 20, [
        (0, dict(dx=0.6, dy=0.0, dl=6, chest=-4, neck=-6, hind=(-0.6, 0, 0), fore=("hang", -0.4, 0.8, 40), ears=-26, tail=10, sep=0.3)),
        (4, dict(dx=0.0, dy=1.2, dl=-6, chest=-16, neck=-14, head=-4, hind=(-1.6, 0, 50), fore=("hang", 0.5, 0.75, 10), ears=-34, tail=14, sep=0.3)),
        (8, dict(dx=-1.2, dy=2.4, dl=-12, chest=-20, neck=-14, head=-4, hind=(1.0, 1.9, 70), fore=("hang", 0.7, 0.6, -20), ears=-40, tail=18, sep=0.3)),
        (12, dict(dx=-1.4, dy=1.6, dl=10, chest=18, neck=10, head=6, hind=(-0.8, 1.6, 20), fore=(-2.6, 0.0, 0), ears=-34, tail=8, sep=0.3)),
        (16, dict(dx=-0.4, dy=0.6, dl=20, chest=24, neck=14, head=6, hind=(-2.6, 0.1, 0), fore=(-1.6, 0.0, 0), ears=-30, tail=6, sep=0.3))])
    # hurt: a flinch added to whatever it is doing
    a = Anim("hurt", 25, **once)
    zero = {n: {} for n in ("Hips", "Chest", "Neck", "Head", "Tail")}
    a.key(0, zero)
    a.key(8, dict(Hips=dict(rx=5, rz=-3, oy=0.2 * k), Chest=dict(rz=-8, ry=8), Neck=dict(rz=-6), Head=dict(rz=-10, ry=-10), Tail=dict(rz=20)))
    a.key(18, dict(zero, Chest=dict(rz=-2), Head=dict(rz=-2)))
    A.append(a)
    # death: tips over on its side, the legs loose, ears flat
    a = Anim("death", 45, end="Hold", stopped="PlayTillEnd")
    lie = P["lie"]
    limp = dict(hips=(hx, hy, H - 6), chest=C - 14, neck=N + 14, head=D + 4, ears=-50,
                feet={"Fore": (hx - 4.0 * k, hy - 2.4 * k, 30), "Hind": (hx + 3.4 * k, hy - 3.0 * k, 10)})
    a.key(0, S.pose())
    a.key(10, S.pose(hips=(hx, hy + 0.5 * k, H - 16), chest=C - 18, neck=N + 6, head=D + 8, ears=-30, roll=(30, hy + 0.5 * k)))
    a.key(22, S.pose(**limp, roll=(94, lie + 0.4 * k)))
    a.key(28, S.pose(**limp, roll=(84, lie + 0.2 * k)))
    a.key(36, S.pose(**limp, roll=(88, lie)))
    A.append(a)
    for a in A:
        if a.code in ("walk", "run"):
            a.end, a.stopped = "Repeat", "Stop"
    order = ("walk", "sniff", "attack", "death", "run", "dig", "longdig", "hurt", "idle", "sit", "lie", "sleep")   # vanilla's order
    return sorted(A, key=lambda a: order.index(a.code))
