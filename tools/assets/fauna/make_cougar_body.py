"""Cougar rework of 2026-12-21 (docs/reviews/graphics/cats-pronghorn-f3.md): the adult and the kitten rebuilt the way vanilla builds,
on make_badger_lib's rig (parts in model space, each with its joint and rest angles; an atlas packed at 2 texels a unit; skins painted
texel by texel from where each texel sits on the animal).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_cougar_body.py      writes the two shapes and the two skins
    CP_WC=<dir> writes them under <dir> instead (a scratch copy)

Only the shapes and skins: the entities, creature items, lang and patches stay make_cougar.py's (unchanged). Every element that an
animation names keeps its wolf (or wolf pup) name and its place in the tree, so the keyframes of cougar_shape (vanilla's wolf set, the
stalk, the low run tail) drive the new bodies; the parts that the wolf's face animations throw about (cheeks, jowls, snout, the
'Fur down' ruff) are kept as empty joints. New boxes have new names and follow their parent.

The animal faces -x, its left side is +z (z = 8 the middle), the ground is y = 0."""
import copy
import math
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_badger_lib as L  # noqa: E402
from make_badger_lib import mirror, part, ramp, smooth, strokes  # noqa: E402

WC = Path(os.environ["CP_WC"]) if os.environ.get("CP_WC") else L.WC
D = "realworldassets"


# ---------------------------------------------------------------- geometry helpers

def limb(name, parent, top, bottom, tx, tz, zc, et=0.0, eb=0.0, rx=0.0, faces=None, tags=()):
    """A leg bone hanging from its joint `top` (x, y) to `bottom` (x, y) in the side plane at z = zc: tx front to back, tz across;
    et / eb: the box runs this far past the top joint / the bottom one."""
    dx, dy = bottom[0] - top[0], bottom[1] - top[1]
    ln = math.hypot(dx, dy)
    rz = math.degrees(math.atan2(dx, -dy))
    return part(name, parent, (top[0], top[1], zc), (tx, ln + et + eb, tz), (-tx / 2, -ln - eb, -tz / 2), (rx, 0, rz), faces, tags)


def repivot(p, pivot):
    """The same box turning about another joint (rest angle about z only): the wolf animations swing the shoulder and the haunch
    about the joints the released model had, and a joint at the top of the new slab threw the haunch up in `lie`."""
    q = dict(p)
    a = math.radians(p["r"][2])
    c, s_ = math.cos(-a), math.sin(-a)
    d = p["pivot"] - np.array(pivot, float)
    q["pivot"] = np.array(pivot, float)
    q["off"] = p["off"] + np.array([c * d[0] - s_ * d[1], s_ * d[0] + c * d[1], d[2]])
    return q


def empty(name, parent, at):
    """A joint with no box: the wolf animations name it (the face rig: cheeks, jowls, snout, eyes)."""
    return part(name, parent, at, (0, 0, 0), (0, 0, 0), faces=[])


def pair(P, p):
    P += [p, mirror(p)]


# ---------------------------------------------------------------- adult

X0 = -2.0     # the whole animal this far along x (the trunk's middle near the wolf's)


def adult_parts():
    """Measures in withers heights (WH = 17 units; photos side-walking-zoo, side-standing-p13, literature): body from the point of the
    shoulder to the buttock 1.6 WH (was 1.35), chest 0.56 WH deep hanging below the belly line, the flank 0.45 deep at the waist,
    head 0.35 WH from nose to the back of the skull, the hips a little over the withers, the tail 1.15 WH."""
    P = []
    a = P.append
    x = lambda v: v + X0  # noqa: E731
    a(part("Origin", None, (x(11), 0, 8), (0, 0, 0), (0, 0, 0), faces=[]))
    # trunk: three masses tilted against each other along the spine
    # the rear (hips, croup) the root of the trunk as the wolf's: its top falls to the tail
    a(part("Rear", "Origin", (x(16.5), 17.7, 8), (9.0, 7.6, 6.2), (-1.0, -7.6, -3.1), (0, 0, -11)))
    # the middle (loin and belly): its underside rises to the flank
    a(part("Midsection", "Rear", (x(17.0), 17.3, 8), (12.0, 8.0, 5.8), (-12.0, -8.0, -2.9), (0, 0, 6)))
    # the chest: deep, its front end lower (the brisket), its back end under the withers
    a(part("Chest", "Midsection", (x(8.0), 17.0, 8), (11.5, 9.6, 6.4), (-11.0, -9.6, -3.2), (0, 0, 7)))
    # a loose belly fold under the middle, pale, ragged edge (the cat's primordial pouch)
    a(part("belly fold", "Midsection", (x(13.5), 9.6, 8), (7.0, 0, 4.6), (-5.0, 0, -2.3), (0, 0, 6), faces=["down"]))
    # neck: thick, from inside the chest, rising a little forward
    a(part("Neck", "Chest", (x(1.2), 14.0, 8), (6.8, 5.4, 5.0), (-6.6, -2.8, -2.5), (0, 0, 5)))
    a(part("throat", "Neck", (x(-0.6), 11.6, 8), (5.0, 1.6, 4.2), (-4.6, -0.4, -2.1), (0, 0, -6)))
    # head: a round skull, a short broad muzzle tilted down, a small jaw
    hx, hy = x(-4.8), 14.4
    a(part("Head", "Neck", (hx, hy, 8), (4.6, 4.3, 5.2), (-4.6, -2.4, -2.6), (0, 0, 4)))
    a(part("Nose", "Head", (hx - 4.1, hy - 0.5, 8), (2.4, 2.1, 4.2), (-2.2, -1.8, -2.1), (0, 0, 14)))
    # the nose leather small (f3-4: a 3 x 1.5 texel pink square read as a clown's nose): 2 texels wide, 1 tall, and a 1-texel point
    # under it, an inverted triangle
    a(part("nosepad", "Nose", (hx - 6.23, hy - 0.9, 8), (0.25, 0.5, 1.0), (-0.12, -0.5, -0.5), (0, 0, 14)))
    a(part("nosetip", "nosepad", (hx - 6.23, hy - 0.9, 8), (0.25, 0.5, 0.5), (-0.12, -1.0, -0.25), (0, 0, 14)))
    a(part("Jaw", "Nose", (hx - 3.8, hy - 2.25, 8), (2.2, 0.8, 3.0), (-2.2, -0.6, -1.5), (0, 0, 8)))
    for n, at in (("Snout", (hx - 5.6, hy - 0.5, 8)), ("TeethUp", (hx - 4.6, hy - 2.0, 8)), ("TeethLow", (hx - 4.6, hy - 2.2, 8)),
                  ("MouthInner", (hx - 4.6, hy - 2.1, 8))):
        a(empty(n, "Nose" if n not in ("TeethLow",) else "Jaw", at))
    for s in ("L", "R"):
        zz = 8 + (1.6 if s == "L" else -1.6)
        a(empty(f"{s} Jowl", "Nose", (hx - 4.2, hy - 1.5, zz)))
        a(empty(f"{s} Cheek", "Nose", (hx - 3.0, hy - 1.0, zz)))
    a(empty("Fur down", "Neck", (x(-2.5), 11.5, 8)))
    # ears: short, round, set wide on the top corners, turned out and a little back
    ear = part("L Ear", "Head", (hx - 1.2, hy + 1.7, 8 + 2.0), (0.5, 1.6, 1.8), (-0.25, 0, -0.9), (26, 16, -8))
    pair(P, ear)
    # eyes: painted on the skull; the joints stay for the blink and the sleep, with a lid that slides out over the eye in `sleep`
    for s, sz in (("L", 1), ("R", -1)):
        ez = 8 + sz * 1.35
        a(empty(f"{s} Eye", "Head", (hx - 4.6, hy + 0.6, ez)))
        a(empty(f"{s} EyeUpper", f"{s} Eye", (hx - 4.6, hy + 0.9, ez)))
        a(part(f"{s}sleepline", f"{s} Eye", (hx - 4.6 + 0.12, hy + 0.05, ez), (0, 1.0, 1.1), (0, 0, -0.55), (0, 0, 4), faces=["west"]))
    # front legs: the shoulder blade a slab over the chest's side, wider at the top, leaning back; the upper arm back to the elbow,
    # a thick forearm, a short pastern, a big round paw
    zs, zl = 3.2, 2.15
    P += _pair_list([
        # the blade: thin (under a texel proud of the chest), sloping back from the point of the shoulder to the withers, widest at
        # the top; its lower half a narrower child that runs into the upper arm (the taper)
        repivot(limb("L Shoulder", "Chest", (x(3.8), 15.6), (x(1.2), 11.0), 4.2, 1.0, 8 + zs - 0.05, et=0.3), (x(2.2), 13.4, 8 + zs - 0.05)),
        limb("L shoulder low", "L Shoulder", (x(1.3), 11.4), (x(-0.4), 8.2), 2.8, 1.0, 8 + zs - 0.1, eb=0.2),
        limb("L ArmUp", "L Shoulder", (x(-1.0), 10.6), (x(2.2), 6.6), 3.2, 2.4, 8 + zl + 0.3, et=1.2, eb=0.8),
        limb("L ArmMid", "L ArmUp", (x(2.2), 7.0), (x(1.5), 2.0), 2.7, 2.3, 8 + zl, et=0.6, eb=0.3),
        limb("L ArmLow", "L ArmMid", (x(1.5), 2.2), (x(1.1), 0.9), 2.3, 2.2, 8 + zl, et=0.2, eb=0.2),
        part("L Front Paw", "L ArmLow", (x(1.6), 1.4, 8 + zl), (3.6, 1.5, 2.9), (-3.0, -1.5, -1.45)),
    ])
    # hind legs: the thigh a broad slab over the rear's side, the shank back to the hock, the long metatarsus, the paw
    zh = 2.2
    P += _pair_list([
        # the haunch: a thin slab over the rear's side (under a texel proud), along the femur forward and down from the hip, wide over
        # the ham and narrowing into the stifle
        repivot(limb("L Haunch", "Rear", (x(21.2), 16.4), (x(19.8), 12.4), 5.6, 1.0, 8 + 3.1 - 0.05, et=0.3), (x(20.3), 14.6, 8 + 3.1 - 0.05)),
        # on the rear, not the haunch: the wolf `lie` turns the haunch by -133 degrees, which threw a child slab up into the air
        limb("L thigh", "Rear", (x(19.9), 12.7), (x(17.9), 8.4), 3.6, 1.0, 8 + 3.1 - 0.1, eb=0.3),
        limb("L LegUp", "L Haunch", (x(17.6), 8.0), (x(22.0), 4.4), 2.8, 2.2, 8 + zh + 0.2, et=1.0, eb=0.6),
        limb("L LegLow", "L LegUp", (x(22.0), 4.6), (x(21.2), 1.1), 2.0, 2.0, 8 + zh, et=0.4, eb=0.2),
        part("L Hind Paw", "L LegLow", (x(22.2), 1.4, 8 + zh), (3.4, 1.4, 2.6), (-3.2, -1.4, -1.3)),
    ])
    # tail: thick and long, hanging in a J, the tip curled up; each segment a little thinner
    tail = [("Tail", (x(23.8), 15.0), 3.0, 2.5, -55), ("Tail1", None, 4.2, 2.3, -76), ("Tail2", None, 4.0, 2.2, -84),
            ("Tail3", None, 3.2, 2.1, -30), ("Tail4", None, 2.8, 2.1, 22)]
    pt, prev = None, "Rear"
    for n, at, ln, th, ang in tail:
        if at is not None:
            pt = np.array(at)
        r = math.radians(ang)
        a(part(n, prev, (pt[0], pt[1], 8), (ln + 0.6, th, th), (-0.3, -th / 2, -th / 2), (0, 0, ang)))
        pt = pt + ln * np.array([math.cos(r), math.sin(r)])
        prev = n
    return P


def _pair_list(ps):
    out = []
    for p in ps:
        out += [p, mirror(p)]
    return out


# ---------------------------------------------------------------- adult skin

# tawny: the back greyer and darker, the flanks warm; cream-white underside; black ear backs, whisker spots, tail tip
TAWNY = [(70, 52, 38), (96, 72, 51), (122, 93, 65), (146, 113, 80), (168, 132, 94), (188, 151, 109), (206, 170, 126), (222, 190, 148)]
CREAM = [(170, 150, 124), (196, 180, 156), (216, 204, 184), (232, 223, 206), (243, 237, 224)]
DARK = [(22, 17, 15), (36, 28, 23), (52, 40, 32), (70, 54, 42)]
# the nose leather pink-tan (f3-8: f3-5's dusky 78..106 read with the dark muzzle as blood; f3-4's 118..174 red was loud)
NOSE = [(170, 128, 112), (184, 142, 124), (196, 156, 136)]
EYE = (196, 164, 64)


def grad(cols, v):
    """A continuous blend along the colour stops (dark to light), v 0..1, as vanilla's soft coats."""
    cols = np.asarray(cols, float)
    t = np.clip(np.asarray(v, float), 0, 1) * (len(cols) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(cols) - 2)
    f = (t - i)[..., None]
    return cols[i] * (1 - f) + cols[i + 1] * f


def patches(P, cell, seed):
    """Soft value patches over the animal (-1..1), two octaves."""
    from make_coyote_cougar_lib import vnoise3
    return (vnoise3(P, cell, seed) * 0.7 + vnoise3(P, cell / 2.3, seed + 5) * 0.3) * 2 - 1


SLABS = ("Shoulder", "shoulder low", "Haunch", "thigh")


def rims(c, F, w, lit=True):
    """The edges of a slab on the body: the front column lit (x 1.12; the upper blade only, so the lower part does not draw a
    second line), the trailing one shaded (x 0.86)."""
    c = c.copy()
    if lit:
        c[F[..., 0] < 1.0 / w] *= 1.12
    c[F[..., 0] > 1 - 1.0 / w] *= 0.86
    return np.clip(c, 0, 255)


def adult_painter(rig, seed=3):
    M = rig.matrices()
    HI = np.linalg.inv(M["Head"])
    hs = rig.parts["Head"]["size"]

    def paint(t):
        rng = np.random.default_rng([seed, sum(map(ord, t["name"].replace("R ", "L "))), "nsewud".index(t["face"][0])])
        n, f, P, F, w, h = t["name"], t["face"], t["P"], t["F"], t["w"], t["h"]
        X, Y, dz = P[..., 0], P[..., 1], np.abs(P[..., 2] - 8)
        side, top, down = f in ("north", "south"), f == "up", f == "down"
        out = np.zeros((h, w, 4))
        out[..., 3] = 255
        back = 1 if f == "south" else -1
        s0 = strokes(w, h, rng, slant=0.35 * back if side else 0, length=(2, 5), horizontal=side or top or down, mix=0.3)
        pt = patches(P, 4.0, seed)
        s = 0.45 * s0 + 0.55 * pt          # strokes over soft patches; the amplitudes below are for this mix

        def put(mask, col):
            out[..., :3] = np.where(np.asarray(mask)[..., None], col, out[..., :3])

        base = n.replace("L ", "").replace("R ", "")
        # the coat by height on the body: a darker, greyer back, warm flanks, the cream underside rising up the tuck
        lvl = 0.62 - 0.22 * smooth(13.0, 17.5, Y) + 0.06 * smooth(9, 6, Y)
        if top:
            lvl = lvl - 0.08 - 0.12 * smooth(2.4, 0.4, dz)
        coat = grad(TAWNY, lvl + 0.16 * s)
        put(True, coat)
        trunk = base in ("Rear", "Midsection", "Chest", "Neck", "throat", "belly fold")
        if trunk:
            # underside: cream, its edge one stroke ragged, higher on the chest and throat
            edge = 9.2 + 1.2 * smooth(x0(14), x0(19), X) - 1.0 * smooth(x0(6), x0(1), X)
            cream = (Y + 0.9 * s < edge) | down
            put(cream, grad(CREAM, 0.62 + 0.18 * s))
            put((Y + 0.9 * s >= edge) & (Y + 0.9 * s < edge + 0.7), grad(TAWNY, 0.80 + 0.12 * s))
            if base in ("Neck", "throat"):
                put((Y + 0.8 * s < 12.6 + 0.12 * (X - x0(-2))) | down, ramp(CREAM, 0.72 + 0.22 * s))
            if base == "belly fold":
                put(True, ramp(CREAM, 0.45 + 0.3 * s))
                al = np.full((h, w), 255.0)
                cut = (rng.random(w) * 3).astype(int)
                for i in range(w):
                    if cut[i]:
                        al[:cut[i], i] = 0 if F[0, i, 2] < 0.5 else 255
                out[..., 3] = al
            # the spine a little darker, a stroke wide
            if top:
                put(dz + 0.4 * s < 0.8, grad(TAWNY, 0.22 + 0.12 * s))
        if base in SLABS:
            # the slabs carry the trunk's coat (the same height ramp, the same cream edge where they reach it); only the edges show:
            # a lit front rim and a darker trailing edge, one texel each, on the outer face
            edge = 9.2 + 1.2 * smooth(x0(14), x0(19), X) - 1.0 * smooth(x0(6), x0(1), X)
            put((Y + 0.9 * s < edge) | down, grad(CREAM, 0.62 + 0.18 * s))
            put((Y + 0.9 * s >= edge) & (Y + 0.9 * s < edge + 0.7), grad(TAWNY, 0.80 + 0.12 * s))
            inner = (f == "north" and n.startswith("L ")) or (f == "south" and n.startswith("R "))
            if base in ("shoulder low", "thigh") and inner:
                put(True, ramp(CREAM, 0.42 + 0.2 * s))
            if side and not inner:
                out[..., :3] = rims(out[..., :3], F, w, lit=base not in ("shoulder low", "thigh") and "low" not in base)
        if base in ("ArmUp", "ArmMid", "ArmLow", "Front Paw", "LegUp", "LegLow", "Hind Paw"):
            # legs: tawny outside, cream at the back and inside; the paws a little paler
            put(True, grad(TAWNY, 0.58 + 0.14 * s - 0.08 * (F[..., 0] > 0.7)))
            inner = (f == "north" and n.startswith("L ")) or (f == "south" and n.startswith("R "))
            if inner or f == "east" and base in ("ArmMid", "ArmLow"):
                put(True, ramp(CREAM, 0.40 + 0.25 * s))
            if base in ("LegUp",) and f == "east":
                put(True, ramp(TAWNY, 0.36 + 0.2 * s))
            if base in ("LegLow",) and f == "east":
                put(True, grad(TAWNY, 0.18 + 0.1 * s))      # the dusky heel of the metatarsus
            if "Paw" in base:
                put(True, grad(TAWNY, 0.68 + 0.12 * s))
                if f == "west":
                    put((np.arange(w)[None, :] % 2 == 1) & (F[..., 1] < 0.7), ramp(TAWNY, 0.42 + 0.1 * s))   # the toes
                if down:
                    put(True, DARK[1])
        if base.startswith("Tail"):
            put(True, grad(TAWNY, 0.52 + 0.14 * s))
            if f == "down":
                put(True, ramp(CREAM, 0.30 + 0.25 * s))
            if top:
                put(True, grad(TAWNY, 0.32 + 0.12 * s))
            if base == "Tail4":
                put(True, ramp(DARK, 0.4 + 0.5 * s))
            if base == "Tail3":
                put(F[..., 0] + 0.15 * s > 0.62, ramp(DARK, 0.5 + 0.5 * s))
        def blend(wt, col):
            wt = np.broadcast_to(np.asarray(wt, float), (h, w))[..., None]
            out[..., :3] = out[..., :3] * (1 - wt) + np.broadcast_to(col, (h, w, 3)) * wt

        if base in ("Head", "brow", "Nose", "Jaw", "Ear", "cheekfur", "nosepad", "nosetip", "sleepline"):
            q = P @ HI[:3, :3].T + HI[:3, 3]          # head frame: from the skull box's corner
            hx, hy, hz = q[..., 0], q[..., 1], q[..., 2] - hs[2] / 2
            put(True, grad(TAWNY, 0.58 + 0.12 * s - 0.12 * (hy > 3.0)))
            if base in ("Head", "brow"):
                if top:
                    put(True, grad(TAWNY, 0.42 + 0.12 * s))
                    put((np.abs(hz) < 0.6) & (hx < 2.5), ramp(TAWNY, 0.30 + 0.1 * s))
                if f == "west" and base == "Head":
                    # the face: eyes high on the corners over the muzzle, 2 x 2 texels (amber, the pupil inside), a pale ring
                    # under each, a dark brow line over it; the forehead tawny with a darker middle line
                    az = np.abs(hz)
                    put((az > 0.6) & (az < 2.1) & (hy > 1.9) & (hy < 2.5), ramp(CREAM, 0.7 + 0.2 * s))
                    put((az > 0.9) & (az < 1.9) & (hy > 2.4) & (hy < 3.4), EYE)
                    put((az > 0.9) & (az < 1.4) & (hy > 2.4) & (hy < 3.4), (24, 20, 14))
                    put((az > 0.8) & (az < 2.0) & (hy > 3.4) & (hy < 3.9), grad(TAWNY, 0.22 + 0.06 * s))
                    put((az > 0.4) & (az < 0.9) & (hy > 1.5) & (hy < 3.0), ramp(DARK, 0.7 + 0.3 * s))   # tear line, the inner corner down
                    put((az < 0.4) & (hy > 2.0), grad(TAWNY, 0.40 + 0.1 * s))
                if side and base == "Head":
                    # the eye shows round the corner: one column on the side, under a dark brow line; the cheek pale below
                    put((hx < 0.5) & (hy > 2.4) & (hy < 3.4), EYE)
                    put((hx < 0.5) & (hy > 3.4) & (hy < 3.9), grad(TAWNY, 0.22))
                    put((hx > 0.5) & (hx < 1.0) & (hy > 2.4) & (hy < 3.4), ramp(DARK, 0.5))
                    put((hy < 1.6) & (hx < 2.6), ramp(CREAM, 0.6 + 0.2 * s))
                    put((hx > 3.2) & (hy > 1.2) & (hy < 3.6), ramp(DARK, 1.0 + 0.2 * s))   # the dusky patch behind the eye to the ear
                if down:
                    put(True, ramp(CREAM, 0.6 + 0.2 * s))
            if base == "sleepline":
                put(True, ramp(TAWNY, 0.55 + 0.1 * s))
                put(F[..., 1] > 0.55, ramp(DARK, 0.3))
            if base in ("Nose", "Jaw", "cheekfur"):
                put(True, ramp(CREAM, 0.72 + 0.22 * s))
                if base == "Nose":
                    # f3-8 (run f3-7: the dark muzzle with red-brown texels at the nose and mouth corners read as blood): the upper lip
                    # white, the bridge tawny only above the nose, a soft black patch at the whisker base each side, a thin dark lip
                    # line along the bottom, the nose leather pink-tan (nosepad); no red anywhere. Rows of the front: 0.525 a texel
                    nh = rig.parts["Nose"]["size"][1]
                    yt = (1 - F[..., 1]) * nh                  # units down from the muzzle's top edge
                    az_ = np.abs(hz)
                    tan = grad(TAWNY, 0.66 + 0.1 * s)
                    white = grad(CREAM, 0.80 + 0.12 * s)
                    blk = grad(DARK, 0.25 + 0.15 * s)
                    put(True, white)
                    if top:
                        put(True, tan)
                        put(az_ < 0.55, grad(TAWNY, 0.56 + 0.1 * s))
                        blend(0.3 * ((az_ > 0.55) & (az_ < 1.05)), ramp(DARK, 1.0))      # faint tear lines down the bridge's sides
                    if f == "west":
                        put((az_ < 0.55) & (yt < 0.5), grad(TAWNY, 0.58 + 0.1 * s))       # the bridge, down to the nose
                        blend(0.45 * ((az_ > 1.6) & (yt < 0.5)), tan)                      # the muzzle's top corners into the cheek
                        blend(0.85 * ((az_ > 1.05) & (az_ < 1.6) & (yt > 0.5) & (yt < 1.05)), blk)   # whisker-base patch
                        blend(0.35 * ((az_ > 1.6) & (yt > 0.5) & (yt < 1.05)), blk)                  # its soft edge outward
                        blend(0.3 * ((az_ > 1.05) & (az_ < 1.6) & (yt >= 1.05) & (yt < 1.55)), blk)  # and below
                        blend(0.75 * ((az_ < 1.3) & (yt > 1.6)), grad(DARK, 0.45))         # the thin dark lip line
                    if side:
                        put(yt < 0.5, tan)
                        blend(0.4 * ((yt >= 0.5) & (yt < 1.05)), tan)
                        fx = F[..., 0]
                        blend(0.85 * ((yt > 0.5) & (yt < 1.05) & (fx < 0.2)), blk)            # the patch round the corner
                        blend(0.55 * ((yt > 0.5) & (yt < 1.05) & (fx >= 0.2) & (fx < 0.4)), blk)
                        blend(0.3 * ((yt >= 1.05) & (yt < 1.55) & (fx < 0.2)), blk)
                        blend(0.6 * ((yt > 1.6) & (fx < 0.6)), grad(DARK, 0.45))            # the lip line running back
                        blend(0.5 * (fx > 0.8), tan)                                         # into the cheek
                if base == "cheekfur":
                    if side or top:
                        put(F[..., 1] > 0.55, grad(TAWNY, 0.64 + 0.1 * s))
                if base == "Jaw":
                    put(True, ramp(CREAM, 0.85 + 0.15 * s))                                       # the chin white
                    if top:
                        put(True, grad(DARK, 0.45))              # f3-8: the seam under the lip dark, not a white line like teeth
            if base in ("nosepad", "nosetip"):
                put(True, ramp(NOSE, 0.5 + 0.4 * s))
                if f != "west":
                    put(True, grad(DARK, 0.4))                  # the dark rim: the leather's edges round its pink-tan front
            if base == "Ear":
                put(True, ramp(DARK, 0.5 + 0.4 * s))          # black backs
                if f == "west":
                    put(True, ramp(CREAM, 0.30 + 0.25 * s))    # the pale inside, a dark rim
                    put((F[..., 2] < 0.15) | (F[..., 2] > 0.85) | (F[..., 1] > 0.85), ramp(DARK, 0.6))
                if f == "east":
                    put((F[..., 1] > 0.25) & (F[..., 1] < 0.6) & (F[..., 2] > 0.3) & (F[..., 2] < 0.7), ramp(TAWNY, 0.55))
        return out
    return paint


def x0(v):
    return v + X0


# ---------------------------------------------------------------- build

def animations(old):
    return copy.deepcopy(old["animations"])


def build_adult():
    import cougar_shape
    old = cougar_shape.cougar_adult()
    rig = L.Rig(adult_parts())
    at = L.Atlas(rig)
    img = at.image(adult_painter(rig))
    return rig, at, img, animations(old)


def write(rig, at, img, anims, name):
    sh = rig.shape(at, f"{D}:entity/animal/cougar/{name}", anims)
    sh["textureSizes"] = {}
    out = WC / "shapes/entity/animal/cougar" / f"{name}.json"
    tex = WC / "textures/entity/animal/cougar" / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    tex.parent.mkdir(parents=True, exist_ok=True)
    img.save(tex)
    L.save(sh, out)
    c = np.concatenate(list(rig.corners().values()))
    print(name, "skin", img.size, "boxes", len(rig.order), "y", c[:, 1].min().round(2), c[:, 1].max().round(2),
          "x", c[:, 0].min().round(2), c[:, 0].max().round(2), "z", c[:, 2].min().round(2), c[:, 2].max().round(2))


def main(which=("adult", "kitten")):
    if "adult" in which:
        write(*build_adult(), "adult")
    if "kitten" in which:
        from make_cougar_kitten import build_kitten
        write(*build_kitten(), "baby")


if __name__ == "__main__":
    main(sys.argv[1:] or ("adult", "kitten"))
