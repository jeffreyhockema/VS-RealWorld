"""Pronghorn rework of 2026-12-21 (docs/reviews/graphics/cats-pronghorn-f3.md): buck, doe and fawn rebuilt the way vanilla builds, on
make_badger_lib's rig (parts in model space with their joints and rest angles, an atlas at 2 texels a unit, skins painted from where each
texel sits on the animal).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pronghorn_body.py     writes the three shapes and skins
    CP_WC=<dir> writes them under <dir> instead

Only shapes and skins; entities, items and lang stay make_pronghorn_entity.py's. Every element an animation names keeps the gazelle rig's
name (make_pronghorn_shape's keyframes, the gazelle's walk, run, idle, sit, sleep, eat, hurt, die, swim and the run's rump flare, are kept
as they are), so the animals move as before. The animal faces -x, its left is +z, the ground y = 0.

Measured on pronghorn-male.jpg (side on, withers height WH 405 px): chest 0.47 WH deep, body from the point of the shoulder to the
buttock 0.91 WH, the poll 1.2 WH up, the head 0.3 WH long, the legs thin (cannon about 0.05 WH, drawn thicker as vanilla's gazelle).
The fixes asked for (FAUNA-REWORK): the chest slopes into the neck (a deep neck base overlapping the chest's front, its throat face
running down to the point of the shoulder), a narrow waist (the abdomen narrower and shallower than chest and rump), thinner legs."""
import copy
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_badger_lib as L  # noqa: E402
from make_badger_lib import mirror, part, ramp, smooth, strokes  # noqa: E402
from make_cougar_body import empty, grad, limb, patches  # noqa: E402
from make_badger_lib import rot  # noqa: E402
from make_rodents_f3 import mass  # noqa: E402   (the rolled-slab octagon of the whales, seals and rodents)

WC = Path(os.environ["CP_WC"]) if os.environ.get("CP_WC") else L.WC
D = "realworldassets"


def seg(name, parent, p0, p1, tx, tz, zc, e0=0.0, e1=0.0, faces=None):
    """A box along p0 -> p1 (x, y) with its joint at p0 (the base: a neck turns about where it leaves the body); tx across in the side
    plane, tz across the animal, e0 / e1 past each end."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    rz = math.degrees(math.atan2(-dx, dy))
    return part(name, parent, (p0[0], p0[1], zc), (tx, ln + e0 + e1, tz), (-tx / 2, -e0, -tz / 2), (0, 0, rz), faces)


def at(pivot, rz, local):
    """A point given in a part's own frame (from its joint), in the side plane of the model."""
    c, s = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    return (pivot[0] + c * local[0] - s * local[1], pivot[1] + s * local[0] + c * local[1])


def to_skull(p0, width, hp, hr, nape_local, iters=40):
    """f3-6: the axis end p1 of a neck box from joint p0 whose nape edge ends exactly on the skull's back face, at nape_local (a point
    in the head's own frame, from its joint): the box's top end then lies inside the skull, so no part of the neck rises behind it
    (run f3-5: the neck's top stood up behind the skull like a hood). Returns p1 (the box's end, e1 = 0)."""
    N = np.array(at(hp, hr, nape_local))
    p0 = np.array(p0, float)
    d = N - p0
    d /= np.linalg.norm(d)
    for _ in range(iters):
        back = np.array([d[1], -d[0]])
        p1 = N - back * width / 2
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
    return tuple(p1)


def in_head(pt, hp, hr):
    """A side-plane point in the head's own frame (from its joint)."""
    c, s = math.cos(math.radians(-hr)), math.sin(math.radians(-hr))
    x, y = pt[0] - hp[0], pt[1] - hp[1]
    return (c * x - s * y, s * x + c * y)


def barrel(name, parent, pivot, size, off, rz, oct):
    """f3-7: a trunk box given as before (pivot, size, low corner from the joint, rz) built as an octagon in section with
    make_rodents_f3.mass (run f3-6: the barrel a big sharp-cornered box): the named box the middle, a narrower box on top and one under
    it, the four long edges covered by rolled slabs (a sin(angle) + 0.25 thick, faces kept under them). The joint is unchanged."""
    Rm = rot(0, 0, rz)
    centre = np.array(pivot, float) + Rm @ (np.array(off, float) + np.array(size, float) / 2)
    return mass(name, parent, pivot, centre, size, rz, oct)


def chest_bevels(P, name, cut=0.38, ang=42.0):
    """The chest front rounded between the forelegs: each front vertical edge of the named mass covered by a slab rolled about the
    vertical (the equids' chest bevel), its outer face on the cut, thick enough to fill it, faces kept."""
    b = next(p for p in P if p["name"] == name)
    Rb = rot(*b["r"])
    lo = np.array(b["off"], float)
    sz = np.array(b["size"], float)
    hx, hh, hw = sz / 2
    c = np.array(b["pivot"], float) + Rb @ (lo + sz / 2)
    a_ = cut * hw
    v_ = a_ * math.tan(math.radians(ang))
    t = a_ * math.sin(math.radians(ang)) + 0.25
    Ls = math.hypot(a_, v_) + 0.2
    out = []
    for side, sfx in ((1, "L"), (-1, "R")):
        # the cut runs from (x -hx, z side*(hw - a)) to (x -hx + v, z side*hw); its outward normal toward the corner
        p1, p2 = np.array([-hx, 0, side * (hw - a_)]), np.array([-hx + v_, 0, side * hw])
        u = (p2 - p1) / np.linalg.norm(p2 - p1)
        nrm = np.array([-abs(u[2]), 0, side * abs(u[0])])
        nrm /= np.linalg.norm(nrm)
        mid = (p1 + p2) / 2 - nrm * t / 2
        th = -math.atan2(u[2], u[0])                          # about y: local x onto u
        Rl = rot(0, math.degrees(th), 0)
        if np.linalg.norm(Rl @ np.array([1.0, 0, 0]) - u) > 1e-6:
            Rl = rot(0, -math.degrees(th), 0)
        Rw = Rb @ Rl
        wc = c + Rb @ mid
        size = np.array([Ls, 2 * hh - 0.2, t])
        corner = wc - Rw @ (size / 2)
        out.append(part(f"{name} bevel {sfx}", name, wc, size, Rw.T @ (corner - wc), tuple(L.euler(Rw)), tags=("lid",)))
    return out


OCT_ADULT = dict(top=0.5, bot=0.4, rt=38, rb=32)
OCT_FAWN = dict(top=0.5, bot=0.4, rt=38, rb=32)


RENAME_ADULT = {"R back pastern": "R back paw", "R front pastern": "R front paw"}


def _pairs(P, ps, rename=None):
    for p in ps:
        q = mirror(p)
        for k in ("name", "parent"):
            if q[k] in (rename or {}):
                q[k] = rename[q[k]]
        P += [p, q]


# ---------------------------------------------------------------- adult

def rims(c, F, w, lit=True):
    """The edges of a slab on the body: the front column lit (x 1.12; the upper blade only, so the lower part does not draw a
    second line), the trailing one shaded (x 0.86)."""
    c = c.copy()
    if lit:
        c[F[..., 0] < 1.0 / w] *= 1.12
    c[F[..., 0] > 1 - 1.0 / w] *= 0.86
    return np.clip(c, 0, 255)


NECK_AXIS = ((2.6, 14.2), (-0.4, 21.6))     # the neck's base on the chest's front and the poll end of neck2 (the throat bars follow it)


def adult_parts(male=True):
    P = []
    a = P.append
    # f3-4: the trunk, neck and leg tops rebuilt on vanilla's deer (deer/whitetail/adult.json: Chest, Midsection and Rear in a row, the
    # Rear tilted -9 so the croup falls to the tail, the chest and midsection level; a 2-thick haunch slab on the rear's side with the
    # leg hanging from it, a 1.5-thick shoulder slab on the chest's side; trunk 20 long to 8.6 deep, the chest's floor at 0.55 of the
    # withers). The gazelle rig's names stay (Body = the deer's Chest, abdomen = Midsection, rump = Rear). Pronghorn proportions: a big
    # deep chest (8.4 of withers 18.2, floor at 0.53), a slim barrel, a shorter, more upright neck than the deer's, slim legs.
    # f3-7: each of the three an octagon in section (rolled slabs on the four long edges), the chest's front corners rolled too
    P += barrel("Body", None, (9.0, 13.4, 8), (7.6, 8.4, 6.2), (-8.4, -3.6, -3.1), 2, {**OCT_ADULT, "free_front": 1})
    P += chest_bevels(P, "Body")
    P += barrel("abdomen", "Body", (8.6, 16.9, 8), (6.2, 6.9, 5.4), (-1.2, -5.9, -2.7), 3, dict(OCT_ADULT))
    P += barrel("rump", "abdomen", (12.8, 18.2, 8), (6.6, 7.8, 5.8), (-0.2, -7.8, -2.9), -12, {**OCT_ADULT, "free_back": 1, "back": 1})
    # the rump flares: two white plates just inside the rump's back face, the run stretches them out (keyframes of make_pronghorn_shape)
    for s, z in (("L", 1.2), ("R", -1.2)):
        a(part(f"{s} rump flare", "abdomen", (18.0, 13.6, 8 + z), (0.3, 2.6, 1.7), (-0.3, -1.3, -0.85), (0, 0, -12)))
    # a small tail on the croup's end, lying close down the sloping rear
    a(part("tail", "rump", (18.8, 16.6, 8), (1.0, 1.8, 1.3), (-0.5, -1.6, -0.65), (0, 0, 20)))
    a(part("tail-end", "tail", (19.3, 15.1, 8), (0.8, 1.0, 1.0), (-0.4, -0.85, -0.5), (0, 0, 26)))
    # neck: a deep base out of the chest's front, then the upper neck steeper and thinner; a short dark mane along the back of both
    # f3-6: the neck tapers into the back of the skull (run f3-5: its top rose behind the skull like a hood, the head in front of a
    # box). The upper neck's nape edge ends on the skull's back face just below and behind the ears, its top end inside the skull, its
    # throat line running on under the skull into the jaw; the lower neck's top end sunk inside the upper neck; the manes stop short
    # of the skull. Joints (the keyframes' pivots) unchanged.
    hp, hr = (-0.4, 22.0), 44.0
    nb0 = NECK_AXIS[0]
    n0 = (0.9, 18.4)
    n1 = to_skull(n0, 3.0, hp, hr, (0.4, -0.1))
    nb1 = (0.6, 19.2)
    # the lower neck ends where its nape corner meets the upper neck's nape face, so the two nape lines join with a bend, no shelf
    d0 = (np.array(nb1) - nb0) / np.linalg.norm(np.array(nb1) - nb0)
    d2 = (np.array(n1) - n0) / np.linalg.norm(np.array(n1) - n0)
    W0, W2 = 4.6, 3.0
    A = np.array(nb0) + d0 * np.linalg.norm(np.array(nb1) - nb0) + np.array([d0[1], -d0[0]]) * W0 / 2
    B = np.array(n0) + np.array([d2[1], -d2[0]]) * W2 / 2
    e1, _t = np.linalg.solve(np.stack([d0, -d2], 1), B - A)
    # (f3-7: the lower neck 1.2 narrower on the throat side only, its nape edge where it was: its front top corner stood out at the
    # throat's base as a dark notch in run f3-6)
    lnk = seg("neck", "Body", nb0, nb1, W0 - 1.2, 3.8, 8, e0=1.2, e1=float(e1))
    lnk["off"] = (lnk["off"][0] + 0.6, lnk["off"][1], lnk["off"][2])
    a(lnk)
    nb1 = tuple(np.array(nb1) + d0 * float(e1))
    a(seg("neck2", "neck", n0, n1, W2, 2.8, 8, e0=3.5, e1=0.0))    # its foot runs down inside the short lower neck
    for nm, p0, p1, par, wd, cut in (("mane neck", nb0, nb1, "neck", W0, 0.3), ("mane neck2", n0, n1, "neck2", W2, 0.6)):
        d = np.array(p1) - np.array(p0)
        d = d / np.linalg.norm(d)
        back = np.array([d[1], -d[0]])                    # the nape side
        q0 = np.array(p0) + back * (wd / 2 - 0.15) + d * (0.4 if nm == "mane neck" else -2.4)
        q1 = np.array(p1) + back * (wd / 2 - 0.15) - d * cut
        a(seg(nm, par, q0, q1, 0.6, 0.7, 8))
    # head: the skull tipped down, the muzzle more so; big eyes on bulges high on the sides; long ears leaning back and out
    a(part("head", "neck2", (hp[0], hp[1], 8), (3.4, 3.1, 3.4), (-3.0, -1.9, -1.7), (0, 0, hr)))
    mp = at(hp, hr, (-2.5, -0.9))
    mr = 52.0
    a(part("mouth up", "head", (mp[0], mp[1], 8), (2.9, 2.1, 2.6), (-2.7, -1.05, -1.3), (0, 0, mr)))
    npnt = at(mp, mr, (-2.7, -0.2))
    a(part("nose", "mouth up", (npnt[0], npnt[1], 8), (0.4, 1.0, 2.0), (-0.12, -0.6, -1.0), (0, 0, mr)))
    jp = at(mp, mr, (-0.2, -1.0))
    a(part("jaw", "mouth up", (jp[0], jp[1], 8), (2.7, 0.8, 2.0), (-2.7, -0.4, -1.0), (0, 0, mr - 8)))
    for s, sz in (("L", 1), ("R", -1)):
        ep = at(hp, hr, (-1.6, 0.2))
        a(part(f"{s} eye bulge", "head", (ep[0], ep[1], 8 + sz * 1.7), (1.6, 1.4, 0.4), (-0.8, -0.7, -0.2 + sz * 0.2), (0, 0, hr - 30)))
    ear = part("L ear", "head", (*at(hp, hr, (-0.3, 1.2)), 8 + 1.2), (0.5, 3.4, 1.4), (-0.25, -0.2, -0.7), (30, 8, -30))
    _pairs(P, [ear])
    # horns: the buck's black sheath rising over the eye, a prong out of its front, the tip hooked back and in; the doe's two nubs
    if male:
        hb = at(hp, hr, (-1.2, 1.3))
        horn = [part("L horn base", "head", (hb[0], hb[1], 8 + 1.1), (1.0, 2.4, 0.6), (-0.5, -0.3, -0.3), (6, 0, -6)),
                part("L horn prong", "L horn base", (hb[0] - 0.3, hb[1] + 1.7, 8 + 1.1), (1.1, 0.5, 0.5), (-1.0, -0.25, -0.25), (0, 0, -42)),
                part("L horn upper", "L horn base", (hb[0] + 0.2, hb[1] + 1.9, 8 + 1.15), (0.55, 1.9, 0.5), (-0.27, 0, -0.25), (8, 0, -8)),
                part("L horn tip", "L horn upper", (hb[0] + 0.45, hb[1] + 3.7, 8 + 1.35), (0.5, 1.0, 0.45), (-0.25, -0.1, -0.22), (40, 0, -70))]
    else:
        hb = at(hp, hr, (-1.0, 1.4))
        horn = [part("L horn base", "head", (hb[0], hb[1], 8 + 1.0), (0.5, 0.9, 0.5), (-0.25, -0.3, -0.25), (6, 0, -10))]
    _pairs(P, horn)
    # legs (the deer's): the shoulder one slab on the chest's side, leaning back at the top, half a unit proud; the haunch one slab on
    # the rump's side over the ham, its back edge flush with the buttock; forearm, cannon and pastern slim, a black hoof
    zf, zh = 1.75, 1.85
    front = [
        limb("L front Thigh", "Body", (5.6, 17.4), (3.8, 11.4), 3.4, 0.9, 8 + 3.1 + 0.05, et=-0.6, eb=0.3),   # (top under the roof roll)
        limb("L front Upper Arm", "L front Thigh", (3.9, 11.6), (4.2, 5.4), 1.5, 1.2, 8 + zf, et=0.6, eb=0.3),
        limb("L front lower arm", "L front Upper Arm", (4.2, 5.6), (4.0, 1.5), 1.0, 0.95, 8 + zf, et=0.3, eb=0.1),
        limb("L front pastern", "L front lower arm", (4.0, 1.7), (3.6, 0.6), 1.0, 1.0, 8 + zf, et=0.2, eb=0.1),
        empty("L origin hoof", "L front pastern", (3.6, 0.6, 8 + zf)),
        part("L front hoof 1", "L origin hoof", (3.6, 0.6, 8 + zf), (1.5, 0.9, 1.1), (-1.0, -0.65, -0.55), (0, 0, 6)),
    ]
    _pairs(P, front, RENAME_ADULT)
    hind = [
        part("L back Thigh", "abdomen", (15.0, 15.6, 8 + 2.9), (4.6, 5.8, 1.0), (-1.2, -4.6, -0.5), (0, 0, 4)),   # (top under the roof roll)
        limb("L back Upper Arm", "L back Thigh", (14.4, 11.6), (17.0, 5.8), 1.7, 1.3, 8 + zh, et=0.6, eb=0.4),
        limb("L back lower arm", "L back Upper Arm", (17.0, 6.0), (16.7, 1.5), 1.05, 0.95, 8 + zh, et=0.4, eb=0.1),
        limb("L back pastern", "L back lower arm", (16.7, 1.7), (16.3, 0.6), 1.0, 1.0, 8 + zh, et=0.2, eb=0.1),
        empty("L origin hind hoof", "L back pastern", (16.3, 0.6, 8 + zh)),
        part("L hind hoof 1", "L origin hind hoof", (16.3, 0.6, 8 + zh), (1.5, 0.9, 1.1), (-1.0, -0.65, -0.55), (0, 0, 6)),
    ]
    _pairs(P, hind, RENAME_ADULT)
    return P


# ---------------------------------------------------------------- skins

TAN_M = [(96, 54, 26), (130, 78, 40), (162, 104, 58), (188, 128, 76), (206, 148, 94), (220, 168, 116), (232, 190, 144)]
WHITE = [(176, 168, 156), (204, 198, 188), (224, 220, 212), (238, 235, 228), (246, 244, 238)]
BLACK = [(20, 16, 14), (34, 27, 22), (50, 40, 32), (68, 54, 42)]
HOOF = [(22, 19, 18), (38, 33, 30)]
FAWN = [(80, 68, 56), (104, 90, 74), (128, 112, 92), (150, 132, 110), (170, 152, 128), (192, 176, 154), (214, 202, 184)]   # greyish tan


def edge2(d, s, w=0.3):
    """How much of a marking a texel takes, with a soft two-shade edge (f3-4: run f3-3's white patches had hard staircase edges):
    d > 0 inside (model units, 2 texels a unit), roughened by the strokes s; 0.35 and 0.7 on the two texels of the rim, 1 inside."""
    v = d + w * s
    return np.where(v > 0.9, 1.0, np.where(v > 0.45, 0.7, np.where(v > 0, 0.35, 0.0)))


def edge_crisp(d, s):
    """f3-7: the pronghorn's own tan/white border, sharp but curved: full inside, one half-shade texel on the line, nothing outside."""
    v = d + 0.15 * s
    return np.where(v > 0.3, 1.0, np.where(v > 0, 0.5, 0.0))


TRUNK = ("Body", "abdomen", "rump")


FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def facing(M, name, face, dn=0.7):
    """(side, top, down) of a face by its world normal, for the octagons' rolled slabs, whose 'down' face may look out sideways
    (f3-7 first build: the bilge rolls' outer faces were named 'down' and painted white along the tan flank)."""
    nrm = M[name][:3, :3] @ np.array(FACE_N[face], float)
    nrm /= np.linalg.norm(nrm)
    return abs(nrm[2]) > 0.7, nrm[1] > 0.7, nrm[1] < -dn


def trunk_base(base):
    """The mass a part belongs to: 'Body top', 'abdomen slab TL', 'Body bevel L' are all their mass's coat (f3-7 octagons)."""
    w0 = base.split(" ")[0]
    return w0 if w0 in TRUNK and "flare" not in base else base


def _soft(d, s, w=0.5):
    """A ragged inside test: d > 0 inside a marking (model units), roughened by the strokes s, about w units of fray."""
    return d + w * s > 0


def adult_painter(rig, kind, seed=5):
    male = kind == "male"
    TAN = TAN_M
    M = rig.matrices()
    HI = np.linalg.inv(M["head"])
    MI = np.linalg.inv(M["mouth up"])
    hs = rig.parts["head"]["size"]

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L ").replace(" paw", " pastern"))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        X, Y, Z, dz = P[..., 0], P[..., 1], P[..., 2] - 8, np.abs(P[..., 2] - 8)
        side, top, down = f in ("north", "south"), f == "up", f == "down"
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s0 = strokes(w, h, rng, slant=0, length=(2, 5), horizontal=side or top or down, mix=0.3)
        s = 0.5 * s0 + 0.5 * patches(P, 3.5, seed)

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        def mix(amt, col):
            amt = np.asarray(amt, float)[..., None] * np.ones((h, w, 1))
            out[..., :3] = out[..., :3] * (1 - amt) + np.asarray(col, float) * amt

        base = n.replace("L ", "").replace("R ", "").replace(" paw", " pastern")
        # cinnamon tan, the back a little darker, the lower flank warmer and lighter before the white
        lvl = 0.62 - 0.14 * smooth(14.5, 17.5, Y) + 0.08 * smooth(14, 11, Y) - (0.06 if top else 0)
        put(True, grad(TAN, lvl + 0.13 * s))
        slab = "Thigh" in base
        tb = trunk_base(base)
        if tb != base:
            side, top, down = facing(M, n, f)
        trunk = tb in ("Body", "abdomen", "rump", "rump flare", "tail", "tail-end") or slab and f not in ("east", "west")
        if trunk:
            # the white belly rises behind the elbow into the flank patch, about half way up the barrel, and drops in front of the thigh
            u = X
            line = 10.4 + 3.6 * smooth(5.0, 7.4, u) * (1 - smooth(12.6, 14.2, u)) + 0.25 * np.sin(1.1 * u)
            # (f3-7: wraps onto the lower roll by its height; a crisp, curved border rather than f3-4's two soft shades)
            mix(np.maximum(edge_crisp(line - Y, s), 1.0 * down), grad(WHITE, 0.62 + 0.18 * s))
            # the rump patch: a big white disc round the tail, on the croup's sloping rear and the back of the haunch
            rr = np.sqrt(((X - 17.6) / 2.9) ** 2 + ((Y - 14.2) / 3.6) ** 2)
            mix(edge2((1 - rr) * 2.6, s), grad(WHITE, 0.68 + 0.18 * s))
            if f == "east" and (tb != base or base == "rump") and tb == "rump" or f == "east" and base in ("tail", "tail-end", "rump flare"):
                put(True, grad(WHITE, 0.7 + 0.15 * s))
                put((dz < 0.35) & (Y > 15.0), grad(TAN, 0.45))          # a tan line down to the tail
            if base in ("rump flare",):
                put(True, grad(WHITE, 0.8 + 0.15 * s))
            if base.startswith("tail"):
                put(True, grad(WHITE, 0.62 + 0.18 * s))
                if top or f == "west":
                    put(True, grad(TAN, 0.4 + 0.12 * s))
            if top:
                put((dz < 0.5) & (X > 4) & (X < 16), grad(TAN, 0.40 + 0.1 * s))   # a darker line along the spine, one texel
            if tb == "Body" and (f == "west" or "bevel" in base):
                # the chest front: a white shield under the neck, tan wrapping round from the shoulders
                mix(edge2(12.6 - Y - 1.6 * (dz / 3.1) ** 2, s), grad(WHITE, 0.6 + 0.2 * s))
            if "slab B" in base and not down:
                # f3-8: the bilge roll's narrow faces look out and up and caught the sun as a hard bright line along the
                # belly's bottom (run f3-7): the belly's own white, a shade down
                out[..., :3] = np.minimum(out[..., :3], grad(WHITE, 0.45 + 0.1 * s)) * 0.9
        if base in ("neck", "neck2", "mane neck", "mane neck2"):
            # two white bands across the throat, chevrons pointing down the throat's front, stopping short of the mane
            ax0, ax1 = np.array(NECK_AXIS[0]), np.array(NECK_AXIS[1])
            d = (ax1 - ax0) / np.linalg.norm(ax1 - ax0)
            along = (X - ax0[0]) * d[0] + (Y - ax0[1]) * d[1]               # 0 at the chest .. 12.8 under the jaw
            across = (X - ax0[0]) * d[1] - (Y - ax0[1]) * d[0]            # + toward the nape
            q = np.clip(0.5 - across / 5.0, 0, 1)                         # 1 at the throat, 0 at the nape
            sb = along + 1.5 * (1 - q)
            bands = ((5.4, 6.9), (2.0, 3.6)) if male else ((4.6, 6.0), (1.4, 2.8))
            for b0, b1 in bands:
                mix(edge2(np.minimum(sb - b0, b1 - sb), s) * (q > 0.3), grad(WHITE, 0.62 + 0.2 * s))
            mix(edge2(0.8 - sb, s) * (q > 0.4), grad(WHITE, 0.62 + 0.2 * s))       # into the chest's white
            if base.startswith("mane"):
                put(True, grad(BLACK if male else TAN, (0.85 if male else 0.22) + 0.1 * s))
            if f == "east":
                put(True, grad(TAN, 0.42 + 0.1 * s))
        if slab:
            # the slabs carry the trunk's coat and markings (above); only their edges show, one texel each on the outer face
            inner = (f == "north" and n.startswith("L ")) or (f == "south" and n.startswith("R "))
            # (f3-4: no painted rims: run f3-3 read the lit and shaded rim columns as diagonal stripes across the shoulder; the
            # slab's own faces shade its edge, as on vanilla's deer)
        if base in ("front Upper Arm", "front lower arm", "front pastern", "back Upper Arm", "back lower arm", "back pastern"):
            put(True, grad(TAN, 0.6 + 0.12 * s))
            inner = (f == "north" and n.startswith("L ")) or (f == "south" and n.startswith("R "))
            if inner or f == "east" and "front" in base or f == "west" and "back" in base and "Upper" not in base:
                put(True, grad(WHITE, 0.55 + 0.2 * s))
            if "pastern" in base:
                put(True, grad(TAN, 0.42 + 0.1 * s))
        if "hoof" in base:
            put(True, ramp(HOOF, 0.4 + 0.5 * s))
        if "horn" in base:
            put(True, grad(BLACK, 0.35 + 0.35 * s - 0.2 * F[..., 1]) if male else grad(BLACK, 0.9 + 0.2 * s))
            if male and base == "horn prong":
                put(F[..., 0] < 0.3, grad(BLACK, 0.8))
        if base in ("head", "mouth up", "nose", "jaw", "eye bulge", "ear"):
            q = P @ HI[:3, :3].T + HI[:3, 3]
            hx, hy, hz = q[..., 0], q[..., 1], q[..., 2] - hs[2] / 2
            put(True, grad(TAN, 0.6 + 0.1 * s))
            if base == "head":
                if side:
                    # white cheek under the eye back to the jaw angle; the buck's black cheek patch at the jaw angle
                    put(_soft(np.minimum(1.4 - hy, 2.3 - hx), s, 0.3), grad(WHITE, 0.62 + 0.18 * s))
                    if male:
                        put((np.abs(hx - 2.9) < 0.55) & (hy > 0.5) & (hy < 1.6), grad(BLACK, 0.4 + 0.2 * s))
                if f == "west" or top:
                    if male:
                        put((np.abs(hz) < 0.7) & (hy > 0.6), grad(BLACK, 0.4 + 0.25 * s))   # the black mask from between the horns down
                    else:
                        put((np.abs(hz) < 0.6), grad(TAN, 0.45 + 0.1 * s))
                if down:
                    put(True, grad(WHITE, 0.62 + 0.15 * s))
            if base == "eye bulge":
                # a big dark eye, 2 x 2 texels with a lit texel, a dark lash line over it, pale round
                put(True, grad(TAN, 0.55 + 0.1 * s))
                if side:
                    ex, ey = np.abs(F[..., 0] - 0.5), F[..., 1]
                    put((ex < 0.33) & (ey > 0.2) & (ey < 0.75), (22, 18, 16))
                    put((ex < 0.33) & (ey >= 0.75), grad(BLACK, 0.5))
                    put((F[..., 0] < 0.5) & (F[..., 0] > 0.2) & (ey > 0.5) & (ey < 0.75), (92, 76, 64))
                    put((ey < 0.2), grad(WHITE, 0.5))
            if base in ("mouth up", "jaw", "nose"):
                mq = P @ MI[:3, :3].T + MI[:3, 3]
                mz = np.abs(mq[..., 2] - 1.3)
                put(True, grad(WHITE, 0.66 + 0.18 * s))
                if base == "mouth up":
                    if top or f == "west":
                        put(mz < 0.7, grad(BLACK, 0.45 + 0.2 * s) if male else grad(TAN, 0.5 + 0.1 * s))
                    if side:
                        put(F[..., 1] > 0.62, grad(TAN, 0.55 + 0.1 * s))
                if base == "nose":
                    put(True, grad(BLACK, 0.2 + 0.2 * s))
                    if down:
                        put(True, grad(WHITE, 0.55))
            if base == "ear":
                put(True, grad(TAN, 0.55 + 0.1 * s))
                if f == "west" or (f in ("north", "south") and False):
                    put(True, grad(WHITE, 0.55 + 0.2 * s))
                put(F[..., 1] > 0.82, grad(BLACK, 0.35))                                    # the dark tips
                if f == "west":
                    put((F[..., 2] < 0.15) | (F[..., 2] > 0.85), grad(TAN, 0.5))
        return out
    return paint


# ---------------------------------------------------------------- fawn

FAWN_NECK = []     # the fawn neck's base and skull end (set by fawn_parts; the faint throat marks follow it)


def fawn_parts():
    """Its own proportions: long legs (a fawn is mostly legs), a short body, a big head with big ears and a short muzzle."""
    P = []
    a = P.append
    # f3-4: the trunk rebuilt as the adult's on vanilla's deer: chest, midsection and a rear tilted down to the tail, one slab each for
    # shoulder and haunch; a fawn's long legs (the chest's floor at 0.63 of the withers) and a short, compact barrel
    P += barrel("Body", None, (9.0, 10.4, 8), (4.4, 4.6, 3.8), (-4.6, -2.4, -1.9), 2, {**OCT_FAWN, "free_front": 1})
    P += chest_bevels(P, "Body")
    P += barrel("abdomen", "Body", (8.6, 12.3, 8), (3.2, 3.8, 3.4), (-0.4, -3.6, -1.7), 3, dict(OCT_FAWN))
    P += barrel("rump", "abdomen", (11.0, 12.6, 8), (3.4, 4.2, 3.6), (-0.2, -4.2, -1.8), -12, {**OCT_FAWN, "free_back": 1, "back": 1})
    a(part("tail", "abdomen", (13.9, 11.7, 8), (0.7, 1.2, 0.7), (-0.35, -1.1, -0.35), (0, 0, 20)))
    a(part("tail-end", "tail", (14.3, 10.7, 8), (0.6, 0.7, 0.6), (-0.3, -0.6, -0.3), (0, 0, 26)))
    # f3-6: the neck no longer a long flat plank ending behind the skull: thinner, its nape edge ending on the skull's back face below
    # the ears, its top inside the skull, the throat running on under the jaw; a deeper base where it leaves the chest, so it tapers
    hp = (2.8, 16.3)
    hr = 34.0
    nb0 = (5.4, 10.8)
    nb1 = to_skull(nb0, 2.0, hp, hr, (0.4, -0.2))
    FAWN_NECK[:] = [nb0, nb1]
    a(seg("neck", "Body", nb0, nb1, 2.0, 1.9, 8, e0=0.9, e1=0.0))
    d = np.array(nb1) - np.array(nb0)
    d = d / np.linalg.norm(d)
    a(seg("neck base", "neck", nb0, tuple(np.array(nb0) + d * 2.4), 2.8, 2.4, 8, e0=0.9, e1=0.0))
    a(empty("head-origin", "neck", (hp[0], hp[1], 8)))
    # f3-11 (run f3-8: a donkey's head, a cube skull with a muzzle as deep as it and square in front): a small round skull, its top
    # edges and its poll rolled; a narrow, shallow muzzle stepped down from the skull's front, its top front edge rolled; joints of
    # head, mouth-up and jaw where they were
    P += barrel("head", "head-origin", (hp[0], hp[1], 8), (2.6, 2.4, 2.4), (-2.3, -1.5, -1.2), hr,
                dict(top=0.45, bot=0.3, rt=40, rb=30, back=1, re=40, free_front=1, free_back=1))
    mp = at(hp, hr, (-2.2, -0.9))
    mr = 44.0
    P += barrel("mouth-up", "head", (mp[0], mp[1], 8), (1.9, 1.15, 1.3), (-1.9, -0.6, -0.65), mr,
                dict(top=0.4, bot=0.25, rt=40, rb=30, front=1, re=40, free_front=1, free_back=1))
    np_ = at(mp, mr, (-1.9, -0.05))
    a(part("nose", "mouth-up", (np_[0], np_[1], 8), (0.25, 0.5, 0.9), (-0.08, -0.3, -0.45), (0, 0, mr)))
    jp = at(mp, mr, (-0.1, -0.8))
    a(part("jaw", "mouth-up", (jp[0], jp[1], 8), (1.5, 0.6, 1.1), (-1.5, -0.3, -0.55), (0, 0, mr - 8)))
    for s, sz in (("L", 1), ("R", -1)):
        # larger eyes, set high and to the side
        ep = at(hp, hr, (-1.15, 0.15))
        a(part(f"{s} eye bulge", "head", (ep[0], ep[1], 8 + sz * 1.2), (1.1, 1.1, 0.3), (-0.55, -0.55, -0.15 + sz * 0.15), (0, 0, hr - 30)))
    # (f3-3: smaller: at 3.0 long the head read as a donkey's; f3-11: medium length, set out 35 degrees)
    ear = part("L ear", "head", (*at(hp, hr, (-0.1, 0.8)), 8 + 0.8), (0.4, 1.8, 1.0), (-0.2, -0.2, -0.5), (38, 8, -26))
    _pairs(P, [ear])
    zf, zh = 1.15, 1.2
    legs = [
        limb("L front Thigh", "Body", (6.6, 12.2), (5.4, 8.6), 2.2, 0.6, 8 + 1.9 + 0.05, et=-0.4, eb=0.2),   # (top under the roof roll)
        limb("L front Upper Arm", "L front Thigh", (5.5, 8.8), (5.7, 4.8), 1.3, 1.1, 8 + zf, et=0.6, eb=0.2),
        limb("L front lower arm", "L front Upper Arm", (5.7, 5.0), (5.6, 1.4), 0.95, 0.9, 8 + zf, et=0.2, eb=0.1),
        limb("L front pastern", "L front lower arm", (5.6, 1.6), (5.3, 0.6), 0.85, 0.85, 8 + zf, et=0.2, eb=0.1),
        part("L front hoof", "L front pastern", (5.3, 0.6, 8 + zf), (1.2, 0.7, 0.9), (-0.8, -0.6, -0.45), (0, 0, 6)),
        part("L back Thigh", "abdomen", (11.8, 11.4, 8 + 1.8), (2.8, 3.4, 0.7), (-0.9, -2.8, -0.35), (0, 0, 4)),   # (top under the roof roll)
        limb("L back Upper Arm", "L back Thigh", (11.2, 9.0), (12.6, 4.6), 1.4, 1.1, 8 + zh, et=0.6, eb=0.3),
        limb("L back lower arm", "L back Upper Arm", (12.6, 4.8), (12.4, 1.4), 0.95, 0.9, 8 + zh, et=0.3, eb=0.1),
        limb("L back pastern", "L back lower arm", (12.4, 1.6), (12.1, 0.6), 0.85, 0.85, 8 + zh, et=0.2, eb=0.1),
        part("L hind hoof", "L back pastern", (12.1, 0.6, 8 + zh), (1.2, 0.7, 0.9), (-0.8, -0.6, -0.45), (0, 0, 6)),
    ]
    _pairs(P, legs)
    return P


def fawn_painter(rig, seed=9):
    MF = rig.matrices()
    HI = np.linalg.inv(MF["head"])
    hs = rig.parts["head"]["size"]

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        X, Y, dz = P[..., 0], P[..., 1], np.abs(P[..., 2] - 8)
        side, top, down = f in ("north", "south"), f == "up", f == "down"
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        s0 = strokes(w, h, rng, slant=0, length=(2, 4), horizontal=side or top or down, mix=0.3)
        # f3-4: a plain greyish tan coat (run f3-3's fawn read pinto-blotched): fine strokes over big, quiet patches, a faint pale belly
        # with a soft two-shade edge, no rump patch, no throat bars
        s = 0.6 * s0 + 0.4 * patches(P, 5.0, seed)

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        def mix(amt, col):
            amt = np.asarray(amt, float)[..., None] * np.ones((h, w, 1))
            out[..., :3] = out[..., :3] * (1 - amt) + np.asarray(col, float) * amt

        base = n.replace("L ", "").replace("R ", "")
        lvl = 0.54 - 0.12 * smooth(10.0, 12.6, Y) - (0.05 if top else 0)
        put(True, grad(FAWN, lvl + 0.09 * s))
        tb = trunk_base(base)
        if tb != base:
            side, top, down = facing(MF, n, f, 0.95)     # (the fawn's faint pale belly underneath only, not up the bilge rolls)
        if tb in ("Body", "abdomen", "rump", "tail", "tail-end", "neck", "neck base") or "Thigh" in base:
            mix(0.75 * np.maximum(edge2(8.9 + 0.5 * smooth(7.0, 9.0, X) - Y, s), 1.0 * down), grad(FAWN, 0.82 + 0.06 * s))
            if base.startswith("tail") or f == "east" and tb == "rump":
                mix(0.6, grad(FAWN, 0.8 + 0.06 * s))
            if top and tb in ("Body", "abdomen"):
                put(dz < 0.5, grad(FAWN, 0.36 + 0.06 * s))
            if "slab B" in base and not down:
                out[..., :3] *= 0.9                     # (f3-8: the bilge roll's narrow upper face, as the adult's)
            if base == "neck" and f == "east":
                put(True, grad(FAWN, 0.38 + 0.08 * s))
            if base == "neck" and f != "east":
                # f3-11: faint pale throat marks, the adult's two bands foreshadowed (35 %), on the throat half only
                ax0, ax1 = np.array(FAWN_NECK[0]), np.array(FAWN_NECK[1])
                d = (ax1 - ax0) / np.linalg.norm(ax1 - ax0)
                along = (X - ax0[0]) * d[0] + (Y - ax0[1]) * d[1]
                across = (X - ax0[0]) * d[1] - (Y - ax0[1]) * d[0]          # + toward the nape
                sb = along + 0.6 * np.clip(across + 0.5, 0, 1.5)
                band = ((sb > 2.6) & (sb < 3.3)) | ((sb > 4.2) & (sb < 4.9))
                mix(0.35 * (band & (across < 0.3)), grad(FAWN, 0.86 + 0.06 * s))
        if base in ("front Upper Arm", "front lower arm", "front pastern", "back Upper Arm", "back lower arm", "back pastern"):
            put(True, grad(FAWN, 0.5 + 0.12 * s))
            inner = (f == "north" and n.startswith("L ")) or (f == "south" and n.startswith("R "))
            if inner:
                put(True, grad(FAWN, 0.78 + 0.1 * s))
        if "hoof" in base:
            put(True, ramp(HOOF, 0.4 + 0.5 * s))
        w0 = base.split(" ")[0]
        if w0 in ("head", "mouth-up") and base != w0:
            side, top, down = facing(MF, n, f, 0.95)
            base = w0                                   # f3-11: the skull's and the muzzle's rolls wear their mass's coat
        if base in ("head", "mouth-up", "nose", "jaw", "eye bulge", "ear"):
            q = P @ HI[:3, :3].T + HI[:3, 3]
            hx, hy = q[..., 0], q[..., 1]
            put(True, grad(FAWN, 0.52 + 0.1 * s))
            if base == "head" and side:
                put(_soft(np.minimum(1.0 - hy, 1.8 - hx), s, 0.3), grad(FAWN, 0.84 + 0.08 * s))
            if base == "head" and (f == "west" or top):
                put(np.abs(q[..., 2] - hs[2] / 2) < 0.5, grad(FAWN, 0.36 + 0.08 * s))
            if base in ("mouth-up", "jaw"):
                # f3-11: the muzzle darker than the face (f3-8's pale muzzle made the donkey's mealy nose), the chin and lips pale
                put(True, grad(FAWN, 0.36 + 0.08 * s))
                if base == "jaw" or down:
                    put(True, grad(FAWN, 0.8 + 0.08 * s))
            if base == "nose":
                put(True, grad(BLACK, 0.7 + 0.2 * s))
            if base == "eye bulge" and side:
                # the young eye (stepcheck): one dark texel, a ring one step darker, no black and no catch-light
                # f3-11: larger: 2 x 2 dark texels (was one), the upper front one a step lighter, still no black (stepcheck: a big
                # young animal's eye up to 2 x 2 dark texels)
                put(True, (68, 54, 44))
                put((F[..., 1] < 0.5) & (F[..., 0] < 0.5), (80, 64, 52))
            if base == "ear":
                if f == "west":
                    put(True, grad(FAWN, 0.82 + 0.08 * s))
                    put((F[..., 2] < 0.15) | (F[..., 2] > 0.85), grad(FAWN, 0.4))
                put(F[..., 1] > 0.85, grad(FAWN, 0.22))
        return out
    return paint


# ---------------------------------------------------------------- build

NAMES = {"male": "adult-male", "female": "adult-female", "baby": "baby"}


def _grain_padding(at_, img):
    """The 1-texel edge margin round each face repeats its edge exactly; on these sheets of small faces (the fawn's most) that
    margin is a large share of the texels and reads to stylecheck as flat fill. Give it the faces' own grain (it shows only at mip edges)."""
    a = np.asarray(img, float).copy()
    inner = np.zeros(a.shape[:2], bool)
    for t in at_.texels():
        inner[t["y0"]:t["y0"] + t["h"], t["x0"]:t["x0"] + t["w"]] = True
    pad = (a[..., 3] > 0) & ~inner & (a[..., :3].max(axis=-1) > 30)
    rng = np.random.default_rng(11)
    a[..., :3] += np.clip(rng.normal(0, 4.0, a.shape[:2]), -7, 7)[..., None] * pad[..., None]
    return Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8), "RGBA")


def build(kind):
    import make_pronghorn_shape as ps
    old = ps.adult(True) if kind == "male" else ps.adult(False) if kind == "female" else ps.baby()
    rig = L.Rig(adult_parts(kind == "male") if kind != "baby" else fawn_parts())
    at_ = L.Atlas(rig)
    if kind == "baby":   # a little more texel-to-texel value on the fawn's small faces
        at_.jitter = lambda t, c: L.Atlas.jitter(t, c, amp=4.6)
    img = at_.image(adult_painter(rig, kind) if kind != "baby" else fawn_painter(rig))
    img = _grain_padding(at_, img)
    names = set(rig.order)
    anims = copy.deepcopy(old["animations"])
    for an in anims:
        for kf in an["keyframes"]:
            missing = set(kf["elements"]) - names
            assert not missing, (kind, an["code"], missing)
    return rig, at_, img, anims


def write(kind):
    rig, at_, img, anims = build(kind)
    nm = NAMES[kind]
    sh = rig.shape(at_, f"{D}:entity/animal/pronghorn/{nm}", anims)
    sh["textureSizes"] = {}
    out = WC / "shapes/entity/animal/pronghorn" / f"{nm}.json"
    tex = WC / "textures/entity/animal/pronghorn" / f"{nm}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    tex.parent.mkdir(parents=True, exist_ok=True)
    img.save(tex)
    L.save(sh, out)
    c = np.concatenate(list(rig.corners().values()))
    print(nm, "skin", img.size, "boxes", len(rig.order), "y", c[:, 1].min().round(2), c[:, 1].max().round(2),
          "x", c[:, 0].min().round(2), c[:, 0].max().round(2), "z", c[:, 2].min().round(2), c[:, 2].max().round(2))


if __name__ == "__main__":
    for k in (sys.argv[1:] or ("male", "female", "baby")):
        write(k)
