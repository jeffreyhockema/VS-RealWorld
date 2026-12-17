"""The parametric equid rig: our own horse shape and our own keyframes (docs/reviews/graphics/equids-r2.md, "Fix plan").

The elk-derived shapes (make_equid_shape.py) bent vanilla's elk toward a horse for 14 batches; the elk's deer gaits, its broken
graze on our rest pose and the narrow elk boxes stayed. This rig is built in world space from one parameter set per species
(HORSE now; the burro moves here once the horse is accepted), with keyframes written for a horse.

Layout: voxels, front -x, y up, z across (L is +z), centred on x = z = 0 and moved to the game's (8, 0, 8) at the end.
Each part: name, parent, world centre, size, world rotationZ (the game's sign: negative lifts the front end), world pivot;
place() turns that into the game's parent-relative from/to/rotationOrigin with local rotations.

Vanilla's elk tack (saddle, blanket, bridle, bags, lantern, pots, weapons) hangs by stepParentName on Chest, Hump,
Midsection, Rear and Head, offset from those elements' `from` corners, and the rideable slots name the elk's storage elements'
attachment points (MidAP, HeadAP ...). So those five names are faceless frame elements here, posed so that each sits against
our body as the elk's sits against the elk's (mapped by landmarks: the withers and the back for the trunk, the poll and the
face line for the head), and they carry the elk's storage elements and attachment points (Rider, Rider2 ...) unchanged. Our
visible boxes have their own names (BodyRear, Barrel, BodyChest, Skull); make_equid.ROLE maps them for the coat
painter. The tack is narrower than a real horse's barrel: the body stays within the elk's straps (about +-4.3) at the girth
and under the saddle and bags, and the barrel's spring of rib bulges below them.
"""
import copy
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from vsjson import load  # noqa: E402
import equid_paint as EP  # noqa: E402

VANILLA = os.environ.get("VS_ASSETS") or r"G:\Games\Vintagestory\assets\survival"
ELK = os.path.join(VANILLA, "shapes", "entity", "animal", "mammal", "hooved", "deer", "elk", "female.json")
ALL = ("north", "east", "south", "west", "up", "down")
PPU = 2                     # texels per voxel, the elk's density

# the visible boxes standing in for the elk's tack hosts (make_equid.py paints them by these roles)
ROLE = {"BodyRear": "Rear", "Barrel": "Midsection", "BodyChest": "Chest", "Skull": "Head"}


def rot2(v, deg, about):
    a = math.radians(deg)
    x, y = v[0] - about[0], v[1] - about[1]
    return [about[0] + x * math.cos(a) - y * math.sin(a), about[1] + x * math.sin(a) + y * math.cos(a), v[2]]


class Rig:
    def __init__(self):
        self.parts = []
        self.extra = {}         # name -> raw child elements (the elk's storage subtrees)
        self.aps = {}           # name -> attachment points

    def part(self, name, parent, c, s, rz=0.0, pivot=None, faces=True):
        self.parts.append(dict(name=name, parent=parent, c=list(c), s=list(s), rz=rz, p=list(pivot) if pivot else list(c), faces=faces))

    def box(self, name, parent, x, y, z, rz=0.0, pivot=None, faces=True, origin=None):
        """x, y, z = (lo, hi) in world space before the turn rz about pivot (default the centre). origin: the joint the
        animations turn it about, when that is not the pivot it was posed with (the rest pose is the same either way)."""
        c = [(x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2]
        s = [x[1] - x[0], y[1] - y[0], z[1] - z[0]]
        if rz and pivot is not None:
            c = rot2(c, rz, pivot)
        self.part(name, parent, c, s, rz, origin or pivot or c, faces)

    def joint(self, name, parent, at, rz=0.0):
        """An empty pivot (no faces) that animations turn."""
        self.part(name, parent, at, (0, 0, 0), rz, at, False)

    def frame(self, name, parent, frm, size, rz):
        """A faceless element whose `from` corner sits at world frm, turned rz about it."""
        c = [frm[0] + size[0] / 2, frm[1] + size[1] / 2, frm[2] + size[2] / 2]
        c = rot2(c, rz, frm)
        self.part(name, parent, c, size, rz, frm, False)

    def place(self, shift=(8.0, 0.0, 8.0)):
        by = {p["name"]: p for p in self.parts}
        assert len(by) == len(self.parts), "duplicate part names"

        def chain(p):
            out = []
            while p["parent"]:
                p = by[p["parent"]]
                out.append(p)
            return out[::-1]

        def prz(p):
            return by[p["parent"]]["rz"] if p["parent"] else 0.0

        memo = {}

        def to_frame(pt, p):
            q = list(pt)
            for a in chain(p):
                if a["rz"] - prz(a):
                    if a["name"] not in memo:
                        memo[a["name"]] = to_frame(a["p"], a)
                    q = rot2(q, -(a["rz"] - prz(a)), memo[a["name"]])
            return q

        local = {}
        for p in self.parts:
            pv = to_frame(p["p"], p)
            c = to_frame(p["c"], p)
            lr = p["rz"] - prz(p)
            c0 = rot2(c, -lr, pv)
            local[p["name"]] = dict(f=[c0[i] - p["s"][i] / 2 for i in range(3)], t=[c0[i] + p["s"][i] / 2 for i in range(3)], o=pv, rz=lr)

        def build(p):
            L = local[p["name"]]
            pf = local[p["parent"]]["f"] if p["parent"] else [-shift[0], -shift[1], -shift[2]]
            e = {"name": p["name"], "from": [round(L["f"][i] - pf[i], 4) for i in range(3)],
                 "to": [round(L["t"][i] - pf[i], 4) for i in range(3)],
                 "rotationOrigin": [round(L["o"][i] - pf[i], 4) for i in range(3)]}
            if abs(L["rz"]) > 1e-6:
                e["rotationX"], e["rotationY"], e["rotationZ"] = 0, 0, round(L["rz"], 3)
            if p["faces"]:
                hide = p["faces"] if isinstance(p["faces"], (set, tuple, list)) else ()
                e["faces"] = {fn: ({"texture": "#skin", "uv": [0, 0, 1, 1]} if fn not in hide else
                                   {"texture": "#skin", "uv": [0, 0, 1, 1], "enabled": False}) for fn in ALL}
            else:
                e["faces"] = {}
            if p["name"] in self.aps:
                e["attachmentpoints"] = copy.deepcopy(self.aps[p["name"]])
            e["children"] = [build(k) for k in self.parts if k["parent"] == p["name"]] + copy.deepcopy(self.extra.get(p["name"], []))
            return e
        return [build(p) for p in self.parts if not p["parent"]]

    def world(self, name):
        p = next(p for p in self.parts if p["name"] == name)
        return p


def Z(w, at=0.0):
    return (at - w / 2, at + w / 2)


# ----------------------------------------------------------------------------- the parameters
# Batch 5 (equids-r2.md, "Photo overlay"): fitted on side conformation photos scaled to our withers height (a Quarter Horse
# and a Kiger mustang mare, leaning mustang): poll 1.15 WH, the crest about 25 degrees off the withers' front, body 1.05 WH,
# chest 0.47, head 0.39, a deep neck base tapering to the throatlatch, the belly tucked up into the flank.
# The body is written in the horse's numbers (WH 27.5 voxels at size 1); the foal and the burro are the same parts through
# region scales: sx (trunk length), sy (trunk depth), sl (leg length, ground to the belly), kz (trunk width), kt (leg
# bone), hs (head), with their own neck and head angles.
HORSE = dict(
    W=27.5, sx=1.0, sy=1.0, sl=1.0, kz=1.0, kt=1.0, hs=0.88,
    # batch 7: the poll from the Kiger mare's side photo (overlay-b6): 0.48 WH ahead of the withers, 1.19 WH up (the crest
    # there a near-straight 20 degrees; the arc of 30/20/10 keeps that mean). WH is now the chest's top (no withers box)
    poll=(-0.48, 1.19), face=52.0,
    muzzle=12.4,            # the poll to the muzzle's front, along the face, before hs (10.9: head 0.39 of WH)
    tack_w=8.6,             # body width where the elk's straps, saddle flaps and bags sit (their inner faces at +-4.0)
    belly_w=8.8,            # the spring of rib below the saddle flaps (batch 6: 9.8 stood out as a panel; batch 8: 9.0 still a ledge)
    leg_z=2.6,              # batch 6: the forearm and the thigh inside the body's outline (they stood off it as trousers)
    ears=1.0, mane="crest", tail=1.0, tack=True, neck2_cut=1.6,
    graze=dict(neck=100.0, neck2=-25.0, head=-55.0),    # solved on the rig (batch 7): the muzzle 0.4 over the grass, 14 ahead of the forehooves
)


# The foal (a few weeks old, about 1.07 m at size 0.92), fitted on the Kiger foal beside its dam in photo 02 (batch 6: it
# read as a small adult): legs 0.85 of the dam's (0.66 of its WH to the belly), a short shallow body (0.9), a big head (0.45)
# carried high on a short neck (poll 1.3 of WH), a short upright brush of a mane, a short fluffy tail.
HORSE_FOAL = dict(HORSE, W=18.6, sx=0.5, sy=0.48, sl=0.85, kz=0.58, kt=0.68, hs=0.70, poll=(-0.33, 1.29), face=46.0,
                  nd=0.75, muzzle=11.0, ears=1.2, mane="brush", mane_h=1.3, tail=0.45, tack=False, neck2_cut=0.0, eye_size=0.5,
                  graze=dict(neck=116.0, neck2=-20.0, head=-75.0))   # its muzzle 0.7 over the grass
# The feral burro (about 1.1 m at size 0.7): a deep chest on shorter, finer legs, low flat withers, a big head (0.5 of WH)
# with long ears on a short thick neck carried low, an upright brush of a mane, a thin cow's tail with a dark switch.
BURRO = dict(HORSE, W=25.6, sx=0.92, sy=1.0, sl=0.9, kz=1.0, kt=0.85, hs=1.04, poll=(-0.42, 1.10), face=56.0, chest_top=26.5,
             nd=1.12, neck_w=6.8, muzzle=12.0, ears=1.9, mane="brush", mane_h=2.0, tail=1.0, tuft=True, neck2_cut=1.6,
             graze=dict(neck=92.0, neck2=-20.0, head=-60.0))
BURRO_FOAL = dict(BURRO, W=16.0, sx=0.53, sy=0.49, sl=0.66, kz=0.58, kt=0.66, hs=0.66, poll=(-0.40, 1.13), face=54.0,
                  nd=0.9, muzzle=11.2, ears=2.1, mane_h=1.2, tail=0.6, tack=False, neck2_cut=1.2, eye_size=0.5,
                  graze=dict(neck=100.0, neck2=-25.0, head=-65.0))
SPECIES = {"horse": HORSE, "horse-foal": HORSE_FOAL, "burro": BURRO, "burro-foal": BURRO_FOAL}


def horse_body(R, P):
    W = P["W"]
    sx, sy, sl, kz, kt, hs = P["sx"], P["sy"], P["sl"], P["kz"], P["kt"], P["hs"]
    tw, bw, lz = P["tack_w"] * kz, P["belly_w"] * kz, P["leg_z"] * kz
    XW = -7.25

    def X(x):                       # the trunk's length scale about the withers
        return XW + (x - XW) * sx

    def Y(y):                       # trunk depth above the belly line, leg length below it
        return 14.5 * sl + (y - 14.5) * sy if y >= 14.5 else y * sl

    def XR(r):
        return (X(r[0]), X(r[1]))

    def YR(r):
        return (Y(r[0]), Y(r[1]))

    def LX(r, c):                   # a leg box's fore-and-aft extent: thickened about its centre line c
        return (c + (r[0] - c) * kt, c + (r[1] - c) * kt)

    def LZ(w, at):
        return Z(w * kt, at)
    R.joint("Origin", None, (0, 0, 0))
    # trunk: BodyRear is the root body; the barrel, the chest and the neck hang from it
    # (batch 6: no top caps. Inset 1/6 per side they showed as a raised rectangle with a ledge along the back in game; the
    # trunk boxes reach the back line themselves and the croup slopes down into the tail root at the full width)
    # (batch 8, run 52288: the shoulder and the haunch read as armour panels proud of the barrel, three hard vertical edges
    # along the side: the chest, the barrel and the hindquarters are now one width and butt end to end, no box standing
    # proud of the next; the croup a twentieth of a voxel a side wider, so its overlap with the hindquarters cannot flicker)
    R.box("BodyRear", "Origin", XR((4.6, 13.6)), YR((18.0, 24.4)), Z(tw))
    R.box("Croup", "BodyRear", XR((4.4, 14.6)), YR((23.6, 26.4)), Z(tw + 0.1), rz=-10, pivot=(X(4.4), Y(26.4), 0))
    top = Y(P.get("chest_top", 26.8))
    # (batch 8, run 52288: a step at the withers broke the top line: the barrel's top now half a texel under the chest's)
    R.box("Barrel", "BodyRear", XR((-6.0, 4.6)), (Y(16.4), top - 0.25), Z(tw))
    # the underline (batch 8, run 52288: a step under the mid-barrel where the girth box ended and the flank box began):
    # one straight, slightly sloped line from the girth behind the elbow to the flank, measured on the Kiger mare's side
    # photo: girth depth 0.45 of the withers height, flank depth 0.38 (the barrel's top line there under the withers')
    gx, fx = X(-9.0), X(7.6)
    fy = (top - 0.25) - P.get("flank_depth", 0.38) * top
    slope = math.degrees(math.atan2(fy - Y(14.5), fx - gx))
    R.box("Belly", "Barrel", (gx, fx), (Y(14.5), Y(14.5) + 5.5 * sy), Z(bw), rz=slope, pivot=(gx, Y(14.5), 0), faces={"up"})
    # one chest and shoulder mass (batch 5: the breast and the shoulder slabs read as a pile of plates); the point of the
    # shoulder and the shoulder's muscle are painted
    # (batch 7: the chest front pulled back to half a voxel ahead of the forearm, from 1.8: in the three-quarter view it was
    # a flat slab standing proud of the shoulder line; the photo overlay puts the breast there too. No withers box: it read
    # as a bump behind the mane. The chest's top stands a texel over the barrel's and the withers are painted)
    R.box("BodyChest", "Barrel", XR((-12.9, -6.0)), (Y(15.2), top), Z(tw))
    # neck (batch 7, run 19278: a straight board with a seam down the throat): one crest arc of three boxes whose top edges
    # meet (the base, the mid and the upper neck, each turned `crest_step` degrees less than the one behind it), all
    # the same width; the throat a separate box whose underside is one straight line from the breast up under the jaw,
    # a hair narrower. The crest ends at the poll, measured on the photos (POLL: x from the withers and height,
    # in withers heights); the arc's mean angle and the boxes' length are solved to land it there.
    WH = top
    C0 = (X(-7.0), top)
    pu, pv = P["poll"]
    poll_t = (XW + pu * WH, pv * WH)
    st, e_p = P.get("crest_step", 10.0), 0.6 * hs

    def crest(a, l):
        pts, q = [C0], C0
        for ang in (a + st, a, a - st):
            q = (q[0] - l * math.cos(math.radians(ang)), q[1] + l * math.sin(math.radians(ang)))
            pts.append(q)
        d3 = (math.cos(math.radians(a - st)), -math.sin(math.radians(a - st)))
        return pts, (pts[3][0] + e_p * d3[0], pts[3][1] + e_p * d3[1])
    a, l = math.degrees(math.atan2(poll_t[1] - C0[1], C0[0] - poll_t[0])), math.hypot(poll_t[0] - C0[0], poll_t[1] - C0[1]) / 3
    for _ in range(60):                     # a few Newton-free corrections: angle from the height error, length from the reach
        pts, pl = crest(a, l)
        a += math.degrees(math.atan2(poll_t[1] - C0[1], C0[0] - poll_t[0]) - math.atan2(pl[1] - C0[1], C0[0] - pl[0]))
        l *= math.hypot(poll_t[0] - C0[0], poll_t[1] - C0[1]) / math.hypot(pl[0] - C0[0], pl[1] - C0[1])
    pts, (px, py) = crest(a, l)
    # (one width for the three: narrowing a texel a side at each joint showed the wider box's front face as a line down the
    # neck in the three-quarter view; the neck steps in from the chest at its root instead)
    nd, nw = [v * sy ** 0.5 * P.get("nd", 1.0) for v in (5.8, 4.9, 4.3)], [P.get("neck_w", 6.4) * kz] * 3
    names = ("Neck", "NeckMid", "Neck2")
    parents = ("BodyChest", "Neck", "NeckMid")
    angs = (a + st, a, a - st)
    for i in range(3):
        J = pts[i]
        back = 2.4 if i == 0 else 0.0      # the base box reaches back into the chest under the withers (its top hidden there)
        kw = dict(origin=(X(-12.6), Y(20.6), 0)) if i == 0 else {}   # (it turns low in the chest, so the head reaches the grass)
        # (batch 8, run 52255: the grey mare's and the burro's eyes had vanished: the upper neck, as wide as the base since
        # batch 7, reached forward past the poll and buried them; its front end is pulled back until the eye clears)
        cut = P.get("neck2_cut", 0.0) if i == 2 else 0.0
        R.box(names[i], parents[i], (J[0] - l + cut, J[0] + back), (J[1] - nd[i], J[1]), Z(nw[i]), rz=-angs[i], pivot=(J[0], J[1], 0), **kw)
    # the head, built level with the poll at its top back corner, then turned nose-down about the poll; hs scales it about it
    F = P["face"]
    hx, hy = px + 0.6 * hs, py + 0.6 * hs
    # the throat: from the breast, half a voxel ahead of the chest, straight up under the jaw's back corner
    T0 = (X(-13.4), Y(19.2))
    T1 = rot2((hx + P.get("throatlatch", (-5.2, -7.6))[0] * hs, hy + P.get("throatlatch", (-5.2, -7.6))[1] * hs, 0), F, (px, py, 0))
    tang = math.degrees(math.atan2(T1[1] - T0[1], T0[0] - T1[0]))
    tlen = math.hypot(T1[0] - T0[0], T1[1] - T0[1])
    R.box("Throat", "Neck", (T0[0] - tlen - 0.8, T0[0] + 1.6), (T0[1], T0[1] + 4.2 * sy ** 0.5 * P.get("nd", 1.0)), Z(nw[1] - 0.1),
          rz=-tang, pivot=(T0[0], T0[1], 0))
    # mane: a thin crest strip on each neck box, the three meeting in the arc; the lowest runs down onto the withers (the
    # fall down the off side is painted on the neck). The burro's is an upright brush.
    mh = 1.2 if P["mane"] == "crest" else P.get("mane_h", 2.2)
    mw = (1.6, 1.7, 1.8) if P["mane"] == "crest" else (1.4, 1.4, 1.4)
    for i, (mn, par) in enumerate((("Mane3", "Neck"), ("Mane2", "NeckMid"), ("Mane", "Neck2"))):
        J = pts[i]
        # (batch 8: the lowest strip stops at the withers instead of running 1.6 past them: its end stood as a step on the back)
        R.box(mn, par, (J[0] - l - (0.3 if i < 2 else 0.0), J[0] + (0.4 if i == 0 else 0.2)), (J[1] - 0.2, J[1] + mh), Z(mw[2 - i]),
              rz=-angs[i], pivot=(J[0], J[1], 0))
    R.joint("HeadJoint", "Neck2", (px, py, 0), rz=F)

    def hb(name, x, y, z, parent="Skull", faces=True):
        R.box(name, parent, (hx + x[0] * hs, hx + x[1] * hs), (hy + y[0] * hs, hy + y[1] * hs), (z[0] * hs, z[1] * hs), rz=F,
              pivot=(px, py, 0), faces=faces)
    mz = P["muzzle"]
    hb("Skull", (-7.6, 0.0), (-6.0, 0.0), Z(5.2), parent="HeadJoint")
    hb("Cheek", (-6.8, -0.8), (-7.6, -3.0), Z(4.6))
    # the face narrows to the muzzle by a texel a side, the nostrils' end a little deeper (a horse's soft muzzle)
    hb("Nose", (-mz + 2.4, -7.0), (-4.3, -0.5), Z(3.9))
    hb("Snout", (-mz, -mz + 2.6), (-4.6, -0.9), Z(3.4))
    hb("Jaw", (-mz + 1.4, -6.4), (-5.6, -4.1), Z(3.2))
    # (batch 8, run 52288: the forelock box and the ears stacked as a block crown in the side view; the forelock is painted
    # on the forehead now, and the ears stand alone)
    for s, g in (("L", 1), ("R", -1)):
        hb(s + " Ear", (-2.0, -0.6), (0.0, 3.0 * P["ears"]), Z(1.3 + 0.2 * (P["ears"] - 1), g * 1.5))
        if P.get("eye_size"):           # batch 8 (rule 4): the foals' eye one texel (half a voxel), wherever hs puts it
            eh = P["eye_size"] / 2 / hs
            hb(s + " Eye", (-3.8 - eh, -3.8 + eh), (-2.3 - eh, -2.3 + eh), Z(5.5))
        else:
            hb(s + " Eye", (-4.4, -3.2), (-2.8, -1.8), Z(5.5))
        # the brow: the bony ridge over the eye, a half voxel proud of the forehead
        hb(s + " Brow", (-4.8, -2.8), (-1.8, -1.1), Z(0.5, g * 2.6))
    head = dict(poll=(px, py, 0.0), tip=rot2((hx - mz * hs, hy - 2.5 * hs, 0), F, (px, py, 0)))
    # tail (batch 6): the root at the croup's top, just under the top line; a narrow dock widening into the hair, which
    # falls straight close behind the buttocks and ends between the hock and the fetlock
    tl = P["tail"]
    if P.get("tuft"):
        tx, ty = rot2((X(14.4), Y(26.0), 0), -10, (X(4.4), Y(26.4), 0))[:2]
        R.joint("TailRoot", "BodyRear", (tx, ty, 0))
        R.box("Tail", "TailRoot", (tx - 0.7, tx + 0.9), (ty - 3.0, ty + 0.2), Z(1.4), rz=32, pivot=(tx, ty, 0))
        # the burro: a thin cow's tail hanging from the croup's top to the hocks, with a dark switch at the end (batch 7: it
        # was a short slab tucked against the buttock)
        # (batch 8, run 52255: it ended in a flat dark square plate; now a cow's tail: a thin cord tapering into a still
        # narrower last segment whose darker tip, the switch, is painted. Burro photo 10 (side): the tail ends at about
        # 0.41 of the rump height, near the hock)
        end = Y(10.0) + 1.0 * tl
        sw = 3.6 * tl
        R.box("Tail2", "Tail", (tx + 0.5, tx + 1.6), (end + sw - 0.3, ty - 1.4), Z(1.1 * kz ** 0.5), rz=4, pivot=(tx + 1.0, ty - 1.4, 0))
        R.box("Tail3", "Tail2", (tx + 0.65, tx + 1.45), (end, end + sw), Z(0.8 * kz ** 0.5), rz=4, pivot=(tx + 1.0, ty - 1.4, 0))
    else:
        # batch 8 (run 52288: a flat slab squared at the end, standing off the rump): the root on the croup's top, the dock
        # arching out `tail_arch` degrees from the vertical, then the hair falling close behind the buttocks in two tapering
        # boxes to the hock (the Kiger mare's side photo: the point of the hock at 0.37 of the rump height)
        tx = X(13.0)
        ty = rot2((tx, Y(26.4), 0), -10, (X(4.4), Y(26.4), 0))[1] - 0.3
        tx = rot2((tx, Y(26.4), 0), -10, (X(4.4), Y(26.4), 0))[0]
        R.joint("TailRoot", "BodyRear", (tx, ty, 0))
        arch, hw, hw2 = P.get("tail_arch", 15.0), 2.4 * kz ** 0.5, 1.7 * kz ** 0.5
        hc = X(13.6) - 0.15 + hw / 2                    # the hair's front face against the buttock's rear
        L1 = (hc - tx) / math.sin(math.radians(arch))
        e1 = (hc, ty - L1 * math.cos(math.radians(arch)))
        end = ty - (ty - (Y(10.0) - 0.4)) * tl
        R.box("Tail", "TailRoot", (tx - 0.9, tx + 0.9), (ty - L1 - 0.6, ty + 0.3), Z(1.9 * kz ** 0.5), rz=arch, pivot=(tx, ty, 0))
        mid = e1[1] - 0.55 * (e1[1] - end)
        R.box("Tail2", "Tail", (hc - hw / 2, hc + hw / 2), (mid - 0.3, e1[1] + 0.6), Z(2.2 * kz ** 0.5), rz=2, pivot=(hc, e1[1], 0))
        R.box("Tail3", "Tail2", (hc - hw2 / 2 + 0.25, hc + hw2 / 2 + 0.25), (end, mid + 0.4), Z(1.6 * kz ** 0.5), rz=3, pivot=(hc, e1[1], 0))
    for s, g in (("L", 1), ("R", -1)):
        z = g * lz
        # foreleg: a faceless shoulder pivot (the chest is the shoulder), the forearm (turns at the elbow; real mass, as the
        # photos' forearms), the lower forearm, the knee, the fine cannon (at the knee), the sloped pastern and the hoof
        R.box(s + " Shoulder", "BodyChest", XR((-14.0, -6.0)), YR((16.0, 25.5)), Z(0.6, g * (tw / 2 - 0.18)), rz=-16, pivot=(X(-10.0), Y(16.0), 0), faces=False)
        fc = X(-10.5)
        # (batch 6: the forearm's top sunk into the chest, tapering to the knee)
        R.box(s + " ArmUp", s + " Shoulder", LX((fc - 1.9, fc + 1.9), fc), (Y(11.4), Y(16.2)), LZ(3.0, z), pivot=(fc, Y(16.4), z))
        R.box(s + " ArmMid", s + " ArmUp", LX((fc - 1.45, fc + 1.45), fc - 0.1), (Y(8.8), Y(11.8)), LZ(2.6, z))
        R.box(s + " ArmKnee", s + " ArmMid", LX((fc - 1.4, fc + 1.3), fc - 0.1), (Y(7.6), Y(9.2)), LZ(2.6, z))
        R.box(s + " ArmLow", s + " ArmMid", LX((fc - 0.85, fc + 0.95), fc), (Y(3.4), Y(8.4)), LZ(1.9, z), pivot=(fc, Y(8.4), z))
        R.box(s + " Front Pastern", s + " ArmLow", LX((fc - 0.85, fc + 0.85), fc), (Y(1.6), Y(3.9)), LZ(1.8, z), rz=-22, pivot=(fc, Y(3.6), z))
        R.box(s + " Front Hoof1", s + " Front Pastern", LX((fc - 1.9, fc + 0.9), fc), (0.0, Y(1.9)), LZ(2.6, z))
        # hind leg: the haunch slab, the thigh (turns at the hip), the gaskin (at the stifle, sloped back), the hock, the
        # cannon (at the hock), the pastern and the hoof (batch 5: the lower leg 2.2 voxels forward, under the hip)
        hc = X(10.4)
        # (batch 6: the haunch slab is a faceless pivot, the hip painted on the one body; the thigh inside the outline)
        R.box(s + " Haunch", "BodyRear", XR((6.4, 14.4)), YR((14.5, 22.4)), Z(0.8, g * (tw / 2 - 0.25)), faces=False)
        R.box(s + " LegUp Taper", s + " Haunch", XR((6.4, 13.4)), (Y(13.4), Y(18.8)), LZ(3.2, z), rz=8, pivot=(X(9.6), Y(21.0), z))
        R.box(s + " LegUp", s + " LegUp Taper", LX((hc - 2.0, hc + 1.7), hc), (Y(9.6), Y(15.0)), LZ(2.8, z), rz=12, pivot=(hc, Y(14.6), z))
        R.box(s + " Hind Hock", s + " LegUp", LX((hc - 0.6, hc + 2.0), hc + 0.7), (Y(8.2), Y(10.6)), LZ(2.4, z))
        R.box(s + " LegLow", s + " LegUp", LX((hc - 0.4, hc + 1.6), hc + 0.6), (Y(3.4), Y(10.0)), LZ(1.9, z), pivot=(hc + 0.6, Y(10.0), z))
        R.box(s + " Hind Pastern", s + " LegLow", LX((hc - 0.4, hc + 1.2), hc + 0.4), (Y(1.5), Y(3.8)), LZ(1.7, z), rz=-18, pivot=(hc + 0.4, Y(3.6), z))
        R.box(s + " Hind Hoof1", s + " Hind Pastern", LX((hc - 1.1, hc + 1.5), hc + 0.2), (0.0, Y(1.8)), LZ(2.5, z))
    # (the painter's landmarks: the crest, the throat line, the shoulder's and the haunch's back edges, the withers)
    return dict(head=head, withers_back=(X(-3.0), Y(26.3)), crest=[tuple(q) for q in pts], throat=(T0, tuple(T1[:2])),
                withers=(XW, top), belly=Y(14.5), shoulder=((X(-5.6), top - 0.6 * sy), (X(-8.4), Y(15.6))),
                haunch=((X(4.6), Y(25.4)), (X(7.0), Y(15.8))), rump_x=X(14.4), knee=Y(8.4), hock=Y(10.0))


# ----------------------------------------------------------------------------- the elk's tack frames

STORAGE = {"Rear": ("RearStorage", "RearSideStorage", "TempGear1", "TempGear2", "TempGear3"),
           "Midsection": ("MidStorage", "MidUnderStorage"), "Chest": ("LeftFrontStorage", "RightFrontStorage"),
           "Hump": (), "Head": ("HeadStorage",)}


def elk_world():
    """{name: (element, world from corner (x, y, z) centred on 0, world rotationZ, size)} for every element of the elk."""
    sh = load(ELK)
    out = {}

    def walk(els, M):
        for e in els:
            f = np.array(e["from"], float); t = np.array(e["to"], float)
            o = np.array(e.get("rotationOrigin", [0, 0, 0]), float)
            Rm = np.eye(4)
            for axis, key in ((0, "rotationX"), (1, "rotationY"), (2, "rotationZ")):
                a = math.radians(e.get(key, 0) or 0)
                c_, s_ = math.cos(a), math.sin(a)
                r = np.eye(4)
                i, j = [(1, 2), (2, 0), (0, 1)][axis]
                r[i, i], r[i, j], r[j, i], r[j, j] = c_, -s_, s_, c_
                Rm = Rm @ r
            T = lambda v: np.array([[1, 0, 0, v[0]], [0, 1, 0, v[1]], [0, 0, 1, v[2]], [0, 0, 0, 1]], float)
            m = M @ T(o) @ Rm @ T(f - o)
            p0 = (m @ np.array([0, 0, 0, 1.0]))[:3]
            ax = m[:3, 0]
            out[e["name"]] = (e, p0 - np.array([8.0, 0, 8.0]), math.degrees(math.atan2(ax[1], ax[0])), t - f)
            walk(e.get("children") or [], m)
    walk(sh["elements"], np.eye(4))
    return out


def add_tack_frames(R, land):
    """The elk's five tack hosts as faceless frames on our body, with their storage subtrees and attachment points."""
    E = elk_world()

    def top(name):
        e, p0, rz, s = E[name]
        return p0, rz, s
    # trunk: the elk's withers' rear end and its back over the saddle onto ours
    hump_p, hump_rz, hump_s = top("Hump")
    hump_rear_x = rot2([hump_p[0] + hump_s[0], hump_p[1] + hump_s[1], 0], hump_rz, hump_p)[0]
    mid_p, mid_rz, mid_s = top("Midsection")
    mid_top = max(rot2([mid_p[0] + dx, mid_p[1] + dy, 0], mid_rz, mid_p)[1] for dx in (0, mid_s[0]) for dy in (0, mid_s[1]))
    d = np.array([land["withers_back"][0] - hump_rear_x, land["withers_back"][1] - mid_top, 0.0])

    def trunk(p):
        return np.array(p) + d
    # head: the elk's poll and face line onto ours
    hd, hp0, hrz, hs = E["Head"]
    poll_e = np.array(rot2([hp0[0] + hs[0], hp0[1] + hs[1], 0], hrz, hp0))
    no, np0, nrz, ns = E["Nose"]
    tip_e = np.array(rot2([np0[0], np0[1] + ns[1] / 2, 0], nrz, np0))
    poll_o, tip_o = np.array(land["head"]["poll"]), np.array(land["head"]["tip"])
    dth = math.degrees(math.atan2(*(tip_o - poll_o)[1::-1]) - math.atan2(*(tip_e - poll_e)[1::-1]))

    def headmap(p):
        q = rot2(list(p), dth, poll_e)
        return np.array(q) - poll_e + poll_o
    hosts = (("Rear", "BodyRear", trunk, 0.0), ("Midsection", "Barrel", trunk, 0.0), ("Chest", "BodyChest", trunk, 0.0),
             ("Hump", "BodyChest", trunk, 0.0), ("Head", "Skull", headmap, dth))
    for name, parent, mp, dr in hosts:
        e, p0, rz, s = E[name]
        R.frame(name, parent, list(mp(p0)), list(s), rz + dr)
        kids = [copy.deepcopy(c) for c in e.get("children") or [] if c["name"] in STORAGE[name]]
        R.extra[name] = kids
        if e.get("attachmentpoints"):
            R.aps[name] = copy.deepcopy(e["attachmentpoints"])
    # the face (FaceAP, under the elk's nose) and the neck's lantern (NeckAP) as their own frames
    e, p0, rz, s = E["FaceStorage"]
    R.frame("FaceStorage", "Head", list(headmap(p0)), list(s), rz + dth)
    R.aps["FaceStorage"] = copy.deepcopy(e["attachmentpoints"])
    e, p0, rz, s = E["NeckStorage"]
    R.frame("NeckStorage", "Neck", list(trunk(p0)), list(s), rz)
    R.aps["NeckStorage"] = copy.deepcopy(e["attachmentpoints"])
    R.extra["NeckStorage"] = copy.deepcopy(e.get("children") or [])
    # the leash rope on the upper neck
    R.aps["Neck2"] = [{"code": "rope", "posX": "5.0", "posY": "3.0", "posZ": "2.5", "rotationX": "0.0", "rotationY": "0.0", "rotationZ": "0.0"}]
    return dict(trunk=d.tolist(), head_turn=dth)


# ----------------------------------------------------------------------------- shapes

def build(kind="horse", anims=True):
    """kind: horse, burro, horse-foal or burro-foal (the foals carry no tack and take the `hide` texture code)."""
    P = SPECIES[kind]
    R = Rig()
    land = horse_body(R, P)
    if P["tack"]:
        add_tack_frames(R, land)
    tex = "hide" if kind.endswith("foal") else "skin"
    coat = "bay" if kind.startswith("horse") else "grey"
    sh = {"textureWidth": 64, "textureHeight": 64, "textureSizes": {tex: [64, 64]},
          "textures": {tex: "realworldassets:entity/equid/%s/%s-%s" % (kind.split("-")[0], coat, "baby" if kind.endswith("foal") else "adult")},
          "elements": R.place(), "animations": []}
    if anims:
        import make_equid_anim as A
        sh["animations"] = A.animations(P)
    if tex != "skin":
        for e in _walk(sh["elements"]):
            for fc in (e.get("faces") or {}).values():
                fc["texture"] = "#" + tex
    EP.relayout(sh, PPU, texname=tex)
    return sh


def _walk(els):
    for e in els:
        yield e
        yield from _walk(e.get("children") or [])


def adult(kind="horse"):
    return build(kind)


def baby(kind="horse"):
    return build(kind + "-foal")


if __name__ == "__main__":
    import json
    out = sys.argv[1] if len(sys.argv) > 1 else "rig-horse.json"
    s = build(anims="--noanim" not in sys.argv)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    print("wrote", out)
