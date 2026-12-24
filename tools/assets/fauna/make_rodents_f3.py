"""Fauna rework 2026-12-21 (docs/reviews/graphics/rodents-f3.md): the shapes and skins of the six released rodents, rebuilt the way vanilla
builds (tilted masses, slab limbs, strong contrast) on the badger family's rig (make_badger_lib.py), with its leg solver and walk cycle
(make_badger_anim.py), as the porcupine of round 2 was.

    hoary marmot, yellow-bellied marmot, marmot pup     (family smallrodents; make_smallrodent.py calls this for its shapes and skins)
    American pika and pup                                (family smallrodents)
    California ground squirrel and pup                   (family rodents; make_rodents.py calls this for its shapes and skins)
    American beaver and kit, mountain beaver and kit     (family rodents)

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_rodents_f3.py [names...] [--to DIR]

Writes only shapes and skins (realworldassets/assets/realworldassets/{shapes,textures}/entity/animal/rodent/...). The entity files, items, lang,
spawn rows and AI stay as released (worlds of 0.910 to 0.930 keep loading): every animation code the old shapes had is written again.

Each animal is one table (SPECIES below): its masses as boxes given by their centre, size and lean in the side plane (+ lowers the head
end), joints given in model space, legs as hip, knee and ankle points, tail as a chain of segments, fur planes as ragged fringes. Model units,
16 a block at client size 1; the animal faces -x, its left is +z, it stands on y = 0 about z = 8. 2 texels a unit (vanilla's grid).
"""
import copy
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_badger_lib as L  # noqa: E402
from make_badger_lib import WC, mirror, part, rot  # noqa: E402

SHP = WC / "shapes/entity/animal/rodent"
TEX = WC / "textures/entity/animal/rodent"
REF = "realworldassets:entity/animal/rodent/"


def cbox(name, parent, pivot, centre, size, a=0.0, r=None, faces=None, tags=()):
    """A box by its centre at rest; a: lean in the side plane (degrees, + lowers the head end, as rotationZ); r: full (rx, ry, rz)."""
    r = r if r is not None else (0, 0, a)
    R = rot(*r)
    size = np.array(size, float)
    corner = np.array(centre, float) - R @ (size / 2)
    off = R.T @ (corner - np.array(pivot, float))
    return part(name, parent, pivot, size, off, r, faces, tags)


def seg(name, parent, a, b, w, d, top=0.0, bot=0.0, faces=None, tags=()):
    """A limb box from joint a to joint b (side plane, x and y; z of a), w wide in x, d deep in z, reaching `top` past a and `bot` past b."""
    a3, b3 = np.array(a, float), np.array(b, float)
    v = b3[:2] - a3[:2]
    ln = float(np.hypot(*v))
    ang = math.degrees(math.atan2(v[0], -v[1]))
    u = v / ln
    c = a3[:2] + u * (ln + bot - top) / 2
    return cbox(name, parent, a3, (c[0], c[1], a3[2]), (w, ln + top + bot, d), ang, faces=faces, tags=tags)


def plane(name, parent, pivot, size, off, r, face, tags=()):
    return part(name, parent, pivot, size, off, r, faces=[face], tags=tags)


def build_parts(T):
    """The parts of one animal from its table."""
    P = []
    a = P.append
    zc = 8.0
    t = T["trunk"]
    octs = T.get("oct", {})
    free = {"chest": dict(free_front=1), "belly": {} if "rump" in t else dict(free_back=1), "rump": dict(free_back=1), "head": dict(free_front=1)}
    for nm, par, key in (("body", None, "chest"), ("abdomen", "body", "belly"), ("rump", "abdomen", "rump")):
        if key in t:
            m = t[key]
            o = octs.get(key)
            P += mass(nm, par, (*m["j"], zc), (*m["c"], zc), m["s"], m["a"], {**free[key], **o} if o else None)
    n = T["neck"]
    a(cbox("neck", "body", (*n["j"], zc), (*n["c"], zc), n["s"], n["a"]))
    h = T["head"]
    P += mass("head", "neck", (*h["j"], zc), (*h["c"], zc), h["s"], h["a"], {**free["head"], **octs["head"]} if "head" in octs else None)
    m = T["mouth"]
    a(cbox("mouth", "head", (*m["j"], zc), (*m["c"], zc), m["s"], m["a"]))
    if "nose" in T:
        q = T["nose"]
        a(cbox("nose", "mouth", (*q["j"], zc), (*q["c"], zc), q["s"], q.get("a", m["a"])))
    if "jaw" in T:
        q = T["jaw"]
        a(cbox("jaw", "mouth", (*q["j"], zc), (*q["c"], zc), q["s"], q["a"]))
    e = T["ear"]
    if T.get("ear_round"):
        # f3-8: a round ear by two crossed plates, every texel opaque (f3-7's cut corners let the eye through the far ear): the ear
        # itself half as wide, a slightly thinner plate across it half as tall, so the 4 x 4 texel disc has its corners missing
        sx, sy, sz = e["s"]
        ear = cbox("L ear", "head", e["j"], e["c"], (sx, sy, sz / 2), r=e["r"], tags=("ear",))
        cross = cbox("L ear cross", "L ear", e["c"], e["c"], (sx * 0.8, sy / 2, sz), r=e["r"], tags=("ear",))
        P += [ear, mirror(ear), cross, mirror(cross)]
    else:
        ear = cbox("L ear", "head", e["j"], e["c"], e["s"], r=e["r"], tags=("ear",))
        P += [ear, mirror(ear)]
    # tail: a chain of segments, each from the end of the one before
    tl = T.get("tail")
    if tl:
        parent = tl.get("parent", "rump" if "rump" in t else "abdomen")
        j = np.array([*tl["root"], zc])
        for i, (ln, hh, ww, ang) in enumerate(tl["segs"]):
            nm = ("tail", "tail end", "tail 3", "tail 4")[i]
            u = np.array([math.cos(math.radians(ang)), -math.sin(math.radians(ang)), 0.0])     # ang: degrees below the horizontal, toward +x
            back = tl.get("over", 0.4)
            c = j + u * (ln / 2 - back)
            a(cbox(nm, parent, j, c, (ln, hh, ww), -ang, tags=("tail",)))
            parent, j = nm, j + u * (ln - 2 * back)
    # legs
    for key, par in (("fore", "body"), ("hind", "rump" if "rump" in t and T[ "hind"].get("on") == "rump" else "abdomen")):
        g = T[key]
        nm = ("L front leg", "L front shin", "L front feet") if key == "fore" else ("L back leg", "L back shin", "L back feet")
        z = zc + g["z"]
        hip, knee, ank = (*g["hip"], z), (*g["knee"], z), (*g["ankle"], z)
        w1, d1, top = g["thigh"]
        w2, d2 = g["shin"]
        lf, hf, df, heel = g["foot"]
        a(seg(nm[0], par, hip, knee, w1, d1, top=top, bot=0.3, tags=("leg", key)))
        a(seg(nm[1], nm[0], knee, ank, w2, d2, top=0.3, bot=hf * 0.5, tags=("shin", key)))
        a(cbox(nm[2], nm[1], ank, (ank[0] - lf / 2 + heel, hf / 2, z), (lf, hf, df), g.get("pitch", 0), tags=("foot", key)))
        for p in P[-3:]:
            P.append(mirror(p))
    for extra in T.get("extra", []):
        for p in extra(T):
            P.append(p)
    if T.get("coat"):
        P += coat(P, T["coat"])
    return P


def mass(name, parent, pivot, centre, size, a, oct=None):
    """One mass (trunk or skull), its box given by centre, size and lean a. With oct, an octagon in section (f3-4, the gray whale's and
    the seals' rolled slabs, make_whales_f3.py and make_pinniped3.py): the named box is the middle, full width, cut down by the top and
    bottom chamfers' heights; a narrower box on top and one under it; the four long edges covered by slabs rolled about the long axis
    with their outer face on the cut. oct: top, bot (the cut as a share of the half-width), rt, rb (degrees from the horizontal), and
    front, back (1: cut the top front or top rear edge too, by a slab rolled re degrees about the cross axis, so the side outline
    rounds off at that end), run (how far the slabs reach past an end that meets another mass: they overlap the neighbour's).
    Every slab is thick enough to fill the cut it covers and reaches 0.1 past it into the boxes beside, so no slit shows."""
    if not oct:
        return [cbox(name, parent, pivot, centre, size, a)]
    R = rot(0, 0, a)
    c = np.array(centre, float)
    Lx, H, W = (float(v) for v in size)
    hx, hh, hw = Lx / 2, H / 2, W / 2
    at, ab = oct["top"] * hw, oct.get("bot", 0.3) * hw
    rt, rb, re = oct.get("rt", 38), oct.get("rb", 30), oct.get("re", 35)
    vt, vb = at * math.tan(math.radians(rt)), ab * math.tan(math.radians(rb))
    ce = vt / math.tan(math.radians(re))
    run = oct.get("run", 0.12)
    fr, bk = oct.get("front", 0), oct.get("back", 0)
    fb, bb = oct.get("front_b", 0), oct.get("back_b", 0)                 # the bottom front and rear edges cut too (f3-8, the pika's egg)
    reb = oct.get("reb", 40)
    ceb = vb / math.tan(math.radians(reb))
    out = []

    def box(nm, par, ext, Rl=None, tags=("lid",)):
        x0, x1, y0, y1, z0, z1 = ext
        lc = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
        sz = np.array([x1 - x0, y1 - y0, z1 - z0])
        Rw = R if Rl is None else R @ Rl
        wc = c + R @ lc
        corner = wc - Rw @ (sz / 2)
        piv = np.array(pivot, float) if par == parent else wc
        out.append(part(nm, par, piv, sz, Rw.T @ (corner - piv), tuple(L.euler(Rw)), tags=tags))

    box(name, parent, (-hx, hx, -hh + vb, hh - vt, -hw, hw), tags=())
    xt0, xt1 = -hx + ce * fr, hx - ce * bk                   # the top box and the top slabs stop short of a cut end
    box(f"{name} top", name, (xt0, xt1, hh - vt - 0.02, hh, -hw + at, hw - at))
    xb0, xb1 = -hx + ceb * fb, hx - ceb * bb
    box(f"{name} under", name, (xb0, xb1, -hh, -hh + vb + 0.02, -hw + ab, hw - ab))
    for tag, a_, v_, ang, sg, x0, x1 in (("T", at, vt, rt, 1, xt0, xt1), ("B", ab, vb, rb, -1, xb0, xb1)):
        if a_ < 0.05:
            continue
        t = max(0.6, a_ * math.sin(math.radians(ang)) + 0.25)     # no empty wedge behind a big cut (the seals, f3-5)
        Ls = math.hypot(a_, v_) + 0.2
        e0 = x0 - (0 if oct.get("free_front") or (tag == "T" and fr) or (tag == "B" and fb) else run)      # past an end that meets another mass only
        e1 = x1 + (0 if oct.get("free_back") or (tag == "T" and bk) or (tag == "B" and bb) else run)
        for side, sfx in ((1, "L"), (-1, "R")):
            my, mz = sg * (hh - v_ / 2), side * (hw - a_ / 2)
            ny, nz = sg * math.cos(math.radians(ang)), side * math.sin(math.radians(ang))
            cy, cz = my - ny * t / 2, mz - nz * t / 2
            box(f"{name} slab {tag}{sfx}", name, (e0, e1, cy - t / 2, cy + t / 2, cz - Ls / 2, cz + Ls / 2), rot(sg * side * ang, 0, 0))
    for end, sg in (("F", -1), ("K", 1)):
        if not (fr if end == "F" else bk):
            continue
        t = max(0.6, vt * math.cos(math.radians(re)) + 0.25)
        Ls = math.hypot(ce, vt) + 0.2
        mx, my = sg * (hx - ce / 2), hh - vt / 2
        nx, ny = sg * math.sin(math.radians(re)), math.cos(math.radians(re))
        cx, cy = mx - nx * t / 2, my - ny * t / 2
        zw = hw - at + 0.15
        box(f"{name} slab {end}", name, (cx - Ls / 2, cx + Ls / 2, cy - t / 2, cy + t / 2, -zw, zw), rot(0, 0, -sg * re))
    for end, sg in (("FB", -1), ("KB", 1)):
        if not (fb if end == "FB" else bb):
            continue
        t = max(0.6, vb * math.cos(math.radians(reb)) + 0.25)
        Ls = math.hypot(ceb, vb) + 0.2
        mx, my = sg * (hx - ceb / 2), -(hh - vb / 2)
        nx, ny = sg * math.sin(math.radians(reb)), -math.cos(math.radians(reb))
        cx, cy = mx - nx * t / 2, my - ny * t / 2
        zw = hw - ab + 0.15
        box(f"{name} slab {end}", name, (cx - Ls / 2, cx + Ls / 2, cy - t / 2, cy + t / 2, -zw, zw), rot(0, 0, sg * reb))
    return out


def on_box(P, host, f, size, r_local, name, faces=("up",), off=(0, 0, 0), tags=("fur",)):
    """A part hinged at fraction f (0..1 on x from the head end, y from the bottom, z from the right) of the box `host` as it lies at rest,
    turned r_local (rx, ry, rz) in the host's own axes; its own x runs along the host's (toward the tail)."""
    h = next(p for p in P if p["name"] == host)
    R = rot(*h["r"])
    corner = h["pivot"] + R @ h["off"]
    piv = corner + R @ (np.array(f, float) * h["size"])
    Rw = R @ rot(*r_local)
    return part(name, host, piv, size, off, tuple(L.euler(Rw)), faces=list(faces), tags=tags)


def coat(P, rows):
    """Shingles of fur, each a plane hinged at its front edge with its rear edge free and ragged; the right side's twin is mirrored.
    rows: (host, fx, kind, length, width, lift, name) with kind
        top     on the back beside the midline, rolled a little so the pair makes a low roof whose eaves hang over the box's top edge
        corner  hinged on the top edge, hanging down the upper flank, flared out 22 degrees
        side    hinged at mid-flank, hanging nearly straight down
    """
    out = []
    for host, fx, kind, ln, w, lift, nm in rows:
        h = next(p for p in P if p["name"] == host)
        hw, hh = h["size"][2] / 2, h["size"][1]
        if kind == "top":
            roll = 11
            f = (fx, 1 + (hw * math.tan(math.radians(roll)) + 0.12) / hh, 0.5 + 0.06 / (2 * hw))
        elif kind == "corner":
            roll = 74
            f = (fx, 1 + 0.05 / hh, 1 + 0.10 / (2 * hw))
        else:
            roll = 84
            f = (fx, 0.6, 1 + 0.12 / (2 * hw))
        p = on_box(P, host, f, (ln, 0, w), (roll, 0, lift), f"L {nm}", tags=("fur", "coat", kind))
        out += [p, mirror(p)]
    return out


def skirt(par, x0, x1, ytop, z, h, flare=12, tilt=0, name="skirt", face="south", tags=("fur",)):
    """A ragged fringe hung on the left flank from its top edge (x0 front to x1 back), flared out at the bottom; the right one mirrored."""
    p = plane(f"L {name}", par, (x0, ytop, 8 + z), (x1 - x0, h, 0), (0, -h, 0), (-flare, 0, tilt), face, tags)
    return [p, mirror(p)]


# ------------------------------------------------------------------------------------------------ tables

def marmot(pup=False):
    """Hoary and yellow-bellied marmot (one rig, so the yellow-bellied skin also fits the hoary shape the creature item uses).
    A heavy pear: the hips the widest and highest mass, the back falling to the shoulders, the broad head held up on a short thick neck;
    the coat coarse and long, in shingles over the top corners and a ragged skirt along the flanks."""
    if not pup:
        T = dict(
            trunk=dict(
                chest=dict(j=(6.6, 4.8), c=(5.8, 4.7), s=(5.2, 5.6, 6.6), a=2),
                belly=dict(j=(8.0, 4.8), c=(10.2, 4.9), s=(6.8, 6.8, 8.6), a=-4),
                rump=dict(j=(12.9, 5.0), c=(14.1, 4.4), s=(3.4, 6.2, 7.8), a=-34)),
            neck=dict(j=(4.4, 5.4), c=(3.3, 5.7), s=(3.0, 4.8, 6.4), a=-14),
            # f3-5: the head short, broad and blunt (it read as a badger's, long, low and flat): a deep skull, its forehead cut down
            # into a short square muzzle a third of the head's length, small round ears low and wide on the skull's rolled edge
            head=dict(j=(2.6, 6.0), c=(1.15, 6.3), s=(3.8, 4.6, 5.6), a=4),
            mouth=dict(j=(-0.6, 5.4), c=(-1.45, 5.45), s=(1.9, 2.2, 3.6), a=6),
            nose=dict(j=(-2.3, 6.2), c=(-2.45, 6.2), s=(0.5, 0.7, 1.3), a=6),
            jaw=dict(j=(-0.6, 4.4), c=(-1.15, 4.3), s=(1.5, 0.6, 2.8), a=4),
            ear=dict(j=(2.4, 7.6, 10.3), c=(2.35, 7.95, 10.4), s=(1.1, 1.1, 0.5), r=(20, 26, 0)),
            tail=dict(root=(15.6, 5.4), segs=((3.2, 2.6, 3.0, 24), (3.2, 2.8, 3.4, 38)), over=0.5),
            fore=dict(hip=(5.4, 3.8), knee=(5.2, 1.7), ankle=(5.0, 0.6), z=2.5, thigh=(2.6, 2.2, 1.3), shin=(1.6, 1.6), foot=(2.0, 0.6, 1.8, 0.5)),
            hind=dict(hip=(11.3, 4.2), knee=(10.3, 2.0), ankle=(11.2, 0.6), z=2.9, thigh=(3.6, 2.4, 1.6), shin=(1.8, 1.7), foot=(3.0, 0.6, 2.0, 0.6)),
        )
        # f3-6: the fringes pulled up to end near the belly line (hung lower, in yellow, they read as dripping teeth)
        T["extra"] = [lambda T: skirt("abdomen", 7.4, 13.6, 2.6, 4.25, 1.2, flare=8, name="skirt")
                      + skirt("body", 3.8, 8.0, 2.4, 3.45, 0.9, flare=6, name="bib")
                      + [plane("tail fur", "tail", (15.6, 5.4, 8), (6.8, 0, 4.8), (-0.4, 0.2, -2.4), (0, 0, -31), "up", ("fur", "tailfur"))]
                      + _cheeks(T, 1.0)]
        return T
    T = dict(
        trunk=dict(
            chest=dict(j=(5.0, 3.6), c=(4.6, 3.45), s=(4.0, 4.0, 5.0), a=10),
            belly=dict(j=(6.4, 3.6), c=(7.8, 3.75), s=(4.6, 5.0, 6.2), a=-6),
            rump=dict(j=(9.4, 3.8), c=(10.2, 3.4), s=(2.5, 4.4, 5.6), a=-32)),
        neck=dict(j=(3.2, 3.9), c=(2.7, 4.0), s=(2.5, 3.6, 4.8), a=-10),
        head=dict(j=(2.2, 4.3), c=(1.05, 4.6), s=(3.4, 4.2, 4.8), a=4),
        mouth=dict(j=(-0.5, 3.6), c=(-1.1, 3.6), s=(1.5, 1.8, 2.9), a=6),
        nose=dict(j=(-1.75, 4.25), c=(-1.9, 4.25), s=(0.5, 0.5, 1.0), a=6),
        jaw=dict(j=(-0.5, 2.8), c=(-0.9, 2.65), s=(1.1, 0.5, 2.2), a=4),
        ear=dict(j=(2.0, 5.7, 10.1), c=(1.95, 5.95, 10.2), s=(0.9, 0.9, 0.5), r=(20, 26, 0)),
        tail=dict(root=(11.4, 4.1), segs=((2.4, 1.8, 2.2, 20), (2.4, 1.8, 2.4, 36)), over=0.4),
        fore=dict(hip=(4.4, 2.9), knee=(4.3, 1.3), ankle=(4.1, 0.5), z=1.7, thigh=(2.0, 1.6, 1.0), shin=(1.3, 1.3), foot=(1.6, 0.5, 1.4, 0.4)),
        hind=dict(hip=(8.4, 3.1), knee=(7.7, 1.5), ankle=(8.5, 0.5), z=2.1, thigh=(2.8, 1.8, 1.2), shin=(1.4, 1.4), foot=(2.2, 0.5, 1.6, 0.5)),
        coat=[("abdomen", 0.05, "corner", 3.0, 2.0, 4, "corner 2"), ("abdomen", 0.5, "corner", 2.6, 2.0, 0, "corner 3")],
    )
    T["extra"] = [lambda T: skirt("abdomen", 5.8, 9.8, 2.3, 3.15, 1.1, flare=14, name="skirt")
                  + [plane("tail fur", "tail", (11.4, 4.1, 8), (4.8, 0, 3.4), (-0.3, 0.2, -1.7), (0, 0, -28), "up", ("fur", "tailfur"))]
                  + _cheeks(T, 0.8)]
    return T


def _cheeks(T, k):
    """Ragged fur planes on the jowls, flared out and back (vanilla's raccoon and wolf have them): the broad face of a marmot."""
    h = T["head"]
    x = h["c"][0] - h["s"][0] / 2 + 0.6
    y = h["c"][1] - h["s"][1] / 2 + 0.2
    z = h["s"][2] / 2 - 0.15
    p = plane("L cheek", "head", (x, y + 2.4 * k, 8 + z), (2.6 * k, 2.4 * k, 0), (0, -2.4 * k, 0), (0, -26, 4), "south", ("fur", "cheek"))
    return [p, mirror(p)]


def pika(pup=False):
    """A round ball of fur, the head set into it, big round ears with pale rims, no tail, the feet hidden under the fur."""
    k = 1.0 if not pup else 0.9
    T = dict(
        trunk=dict(
            # one ball: the belly box is the body (rounded by its tops); the head low and forward in front of it, the chest tucked under
            # the head (f3-3: a loaf with a crate front), the rump small inside the ball's rear
            # f3-8: an egg, longer than tall, its top front and top rear rolled deep (a cube with a gabled lid before); the head
            # brought back into the ball's front roll, the ears on the ball's shoulder
            chest=dict(j=(4.6, 2.4), c=(4.4, 2.2), s=(2.6, 2.8, 4.6), a=0),
            belly=dict(j=(5.0, 2.8), c=(5.8, 2.8), s=(6.4, 5.2, 6.0), a=0),
            rump=dict(j=(7.4, 2.6), c=(7.6, 2.1), s=(1.6, 2.8, 4.4), a=-30)),
        neck=dict(j=(4.0, 2.6), c=(3.9, 2.6), s=(1.8, 3.0, 4.6), a=-6),
        head=dict(j=(3.9, 3.0), c=(2.3, 3.0), s=(3.6, 3.4, 4.4), a=10),
        ear=dict(j=(3.4, 4.4, 9.6), c=(3.45, 5.35, 9.75), s=(0.5, 2.0, 2.0), r=(8, 22, 0)),
        ear_round=True,
        fore=dict(hip=(4.4, 2.0), knee=(4.1, 1.0), ankle=(4.0, 0.45), z=1.5, thigh=(1.4, 1.2, 0.8), shin=(1.0, 1.0), foot=(1.5, 0.45, 1.0, 0.3)),
        hind=dict(hip=(7.2, 2.0), knee=(6.6, 0.9), ankle=(7.4, 0.45), z=1.9, thigh=(2.2, 1.4, 1.0), shin=(1.0, 1.0), foot=(2.2, 0.45, 1.2, 0.4)),
    )
    T["extra"] = [lambda T: skirt("abdomen", 4.0, 8.4, 1.6, 2.8, 1.2, flare=8, name="skirt")]
    if pup:
        T["head"] = dict(j=(3.9, 3.0), c=(2.25, 3.1), s=(3.8, 3.6, 4.6), a=10)
        T["ear"] = dict(j=(3.4, 4.6, 9.7), c=(3.45, 5.55, 9.85), s=(0.5, 2.0, 2.0), r=(8, 22, 0))
    # f3-9: the face short and round (a box muzzle with a big nose on its flat front read as a pig's snout): a small pad on the lower
    # front of the skull, a quarter unit proud, the nose a 2 x 1 texel stud at its top (1 x 1 on the pup), barely past the pad
    _face_on_skull(T, pad=(0.75, 1.5, 2.5), proud=0.25, drop=0.45 if not pup else 0.5,
                   nose=(0.5, 0.5, 1.0) if not pup else (0.5, 0.5, 0.5))
    return T


def _face_on_skull(T, pad, proud, drop, nose):
    """The mouth (a pad) and the nose set on the skull's front face, in the head's own lean: the pad `proud` past the face, its middle
    `drop` below the skull's middle; the nose 0.1 past the pad, its top at the pad's top."""
    h = T["head"]
    a = h["a"]
    R = rot(0, 0, a)[:2, :2]
    hc = np.array(h["c"], float)
    fx = -h["s"][0] / 2
    pc = hc + R @ np.array([fx - proud + pad[0] / 2, -drop])
    pj = hc + R @ np.array([fx + 0.2, -drop])
    T["mouth"] = dict(j=tuple(pj), c=tuple(pc), s=pad, a=a)
    ntop = -drop + pad[1] / 2
    nc = hc + R @ np.array([fx - proud - 0.1 + nose[0] / 2, ntop - nose[1] / 2])
    T["nose"] = dict(j=tuple(hc + R @ np.array([fx - proud + 0.1, ntop - nose[1] / 2])), c=tuple(nc), s=nose, a=a)


def groundsquirrel(pup=False):
    """Slim: a long body with an arched back, a pointed head, the ears short and upright, a long tail of feathered planes curving down
    and up behind."""
    if not pup:
        T = dict(
            trunk=dict(
                chest=dict(j=(5.0, 3.9), c=(4.7, 3.85), s=(4.4, 3.4, 3.6), a=-4),
                belly=dict(j=(6.6, 4.0), c=(8.0, 4.05), s=(4.4, 3.8, 4.0), a=-10),
                rump=dict(j=(9.8, 4.2), c=(10.6, 3.85), s=(2.6, 3.6, 3.8), a=-34)),
            neck=dict(j=(3.4, 4.1), c=(2.9, 4.45), s=(2.4, 2.8, 2.8), a=-26),
            head=dict(j=(2.4, 5.1), c=(1.1, 5.3), s=(3.4, 3.0, 3.2), a=6),
            mouth=dict(j=(-0.4, 4.8), c=(-0.95, 4.65), s=(1.6, 1.75, 2.0), a=14),
            nose=dict(j=(-1.7, 4.8), c=(-1.8, 4.85), s=(0.5, 0.75, 1.0), a=14),
            jaw=dict(j=(-0.2, 4.0), c=(-0.65, 3.9), s=(1.2, 0.5, 1.4), a=10),
            ear=dict(j=(2.2, 6.6, 9.2), c=(2.2, 7.0, 9.25), s=(0.5, 1.0, 0.8), r=(12, 10, 6)),
            tail=dict(root=(11.6, 4.4), segs=((2.6, 1.4, 1.6, -8), (2.6, 1.4, 1.8, 14), (2.6, 1.4, 1.8, 34), (2.4, 1.4, 1.6, 52)), over=0.3),
            fore=dict(hip=(4.4, 3.2), knee=(4.6, 1.7), ankle=(4.1, 0.45), z=1.2, thigh=(1.8, 1.4, 1.0), shin=(1.0, 1.0), foot=(1.5, 0.45, 1.0, 0.3)),
            hind=dict(hip=(9.6, 3.6), knee=(8.6, 1.8), ankle=(9.8, 0.5), z=1.5, thigh=(2.8, 1.6, 1.2), shin=(1.0, 1.1), foot=(2.8, 0.5, 1.2, 0.5)),
        )
        T["extra"] = [_gs_tailfur]
        return T
    T = dict(
        trunk=dict(
            chest=dict(j=(4.6, 3.5), c=(4.35, 3.45), s=(3.6, 3.2, 3.4), a=-4),
            belly=dict(j=(5.9, 3.6), c=(7.0, 3.6), s=(3.6, 3.6, 3.8), a=-10),
            rump=dict(j=(8.4, 3.7), c=(9.0, 3.4), s=(2.2, 3.4, 3.6), a=-34)),
        neck=dict(j=(3.2, 3.7), c=(2.75, 4.1), s=(2.2, 2.8, 2.8), a=-24),
        head=dict(j=(2.4, 4.8), c=(1.1, 4.95), s=(3.2, 3.0, 3.2), a=6),
        mouth=dict(j=(-0.4, 4.4), c=(-0.85, 4.3), s=(1.1, 1.5, 1.8), a=12),
        nose=dict(j=(-1.35, 4.4), c=(-1.45, 4.4), s=(0.5, 0.5, 0.8), a=12),
        ear=dict(j=(2.0, 6.25, 9.1), c=(2.0, 6.55, 9.15), s=(0.5, 0.75, 0.75), r=(12, 10, 6)),
        tail=dict(root=(9.9, 3.9), segs=((2.0, 1.2, 1.4, -6), (2.0, 1.2, 1.5, 16), (2.0, 1.2, 1.5, 36), (1.8, 1.2, 1.4, 54)), over=0.3),
        fore=dict(hip=(4.2, 2.9), knee=(4.3, 1.5), ankle=(3.9, 0.45), z=1.1, thigh=(1.6, 1.2, 0.8), shin=(1.0, 1.0), foot=(1.3, 0.45, 1.0, 0.3)),
        hind=dict(hip=(8.2, 3.2), knee=(7.4, 1.6), ankle=(8.4, 0.45), z=1.4, thigh=(2.4, 1.4, 1.0), shin=(1.0, 1.0), foot=(2.3, 0.45, 1.1, 0.45)),
    )
    T["extra"] = [_gs_tailfur]
    return T


def _gs_tailfur(T):
    """The tail's long hair: on every segment one plane across (seen from above and behind) and one along it (seen from the side), each
    on its own level so neighbours never share a plane."""
    out = []
    tl = T["tail"]
    pup = tl["segs"][0][0] < 2.4
    for i, (ln, hh, ww, ang) in enumerate(tl["segs"]):
        nm = ("tail", "tail end", "tail 3", "tail 4")[i]
        fw = (2.6, 3.6, 4.0, 3.4)[i] * (0.8 if pup else 1.0)
        fh = (2.0, 3.0, 3.4, 3.0)[i] * (0.8 if pup else 1.0)
        dy, dz = ((0.12, -0.25), (-0.12, 0.2), (0.12, -0.1), (-0.12, 0.3))[i]
        out.append(part(f"{nm} fur", nm, (0, 0, 0), (ln + 0.4, 0, fw), (0, 0, 0), (0, 0, 0), faces=["up"], tags=("fur", "tailfur", f"seg{i}")))
        out.append(part(f"{nm} hair", nm, (0, 0, 0), (ln + 0.4, fh, 0), (0, 0, 0), (0, 0, 0), faces=["south"], tags=("fur", "tailfur", f"seg{i}")))
        out[-2]["_on"] = (nm, (-0.2, hh / 2 + dy, -fw / 2 + ww / 2 + 0 * dz), True)
        out[-1]["_on"] = (nm, (-0.2, hh / 2 - fh / 2, ww / 2 + dz), True)
    return out


def beaver(kit=False):
    """Hunched: the back highest over the hips and falling steeply to the tail, the head low and blunt; big webbed hind feet; the tail a
    flat scaly paddle lying behind."""
    if not kit:
        T = dict(
            trunk=dict(
                chest=dict(j=(6.4, 4.4), c=(5.6, 4.1), s=(5.6, 5.2, 6.4), a=16),
                belly=dict(j=(8.2, 4.6), c=(10.2, 5.0), s=(6.0, 7.4, 7.8), a=-6),
                rump=dict(j=(12.6, 5.0), c=(13.9, 4.25), s=(3.6, 6.2, 7.0), a=-38)),
            neck=dict(j=(3.8, 4.4), c=(3.1, 4.4), s=(2.8, 4.8, 5.8), a=6),
            head=dict(j=(2.4, 4.4), c=(0.85, 4.2), s=(4.2, 4.2, 5.4), a=8),
            mouth=dict(j=(-0.9, 3.6), c=(-1.7, 3.25), s=(1.8, 2.6, 4.4), a=14),
            nose=dict(j=(-2.5, 3.8), c=(-2.65, 3.85), s=(0.5, 1.0, 1.8), a=14),
            jaw=dict(j=(-0.7, 2.2), c=(-1.25, 2.05), s=(1.4, 0.6, 2.4), a=10),
            ear=dict(j=(2.2, 6.2, 10.4), c=(2.2, 6.45, 10.5), s=(0.75, 1.0, 0.5), r=(16, 20, 0)),
            fore=dict(hip=(5.4, 3.4), knee=(5.0, 1.6), ankle=(4.6, 0.55), z=2.2, thigh=(2.4, 2.0, 1.2), shin=(1.4, 1.4), foot=(1.8, 0.55, 1.6, 0.4)),
            hind=dict(hip=(11.4, 3.6), knee=(10.4, 1.8), ankle=(11.8, 0.6), z=3.0, thigh=(3.0, 2.4, 1.0), shin=(1.8, 1.8), foot=(4.2, 0.6, 2.6, 0.6)),
        )
        T["extra"] = [lambda T: _paddle(T, (16.4, 1.8), 6.4, 5.0, 1.0) + _teeth(T, (-2.35, 1.55), 0.5, 1.0, 1.0)
                      + skirt("abdomen", 7.4, 13.2, 3.0, 3.85, 1.8, flare=10, name="skirt")]
        return T
    T = dict(
        trunk=dict(
            chest=dict(j=(5.2, 3.6), c=(4.6, 3.4), s=(4.4, 4.4, 5.2), a=14),
            belly=dict(j=(6.6, 3.8), c=(8.2, 4.0), s=(4.8, 5.8, 6.2), a=-6),
            rump=dict(j=(10.2, 4.0), c=(11.2, 3.45), s=(2.8, 5.0, 5.6), a=-36)),
        neck=dict(j=(3.2, 3.8), c=(2.6, 3.8), s=(2.4, 4.0, 4.8), a=6),
        head=dict(j=(2.1, 3.9), c=(0.65, 3.8), s=(3.8, 3.8, 4.6), a=6),
        mouth=dict(j=(-0.9, 3.3), c=(-1.45, 3.0), s=(1.3, 2.0, 3.6), a=12),
        nose=dict(j=(-2.05, 3.4), c=(-2.15, 3.45), s=(0.5, 0.75, 1.4), a=12),
        ear=dict(j=(1.9, 5.6, 10.1), c=(1.9, 5.8, 10.15), s=(0.75, 0.75, 0.5), r=(16, 20, 0)),
        fore=dict(hip=(4.4, 2.7), knee=(4.1, 1.3), ankle=(3.8, 0.5), z=1.8, thigh=(1.9, 1.6, 1.0), shin=(1.2, 1.2), foot=(1.5, 0.5, 1.3, 0.35)),
        hind=dict(hip=(9.1, 3.0), knee=(8.3, 1.5), ankle=(9.4, 0.5), z=2.4, thigh=(2.4, 2.0, 0.8), shin=(1.4, 1.4), foot=(3.2, 0.5, 2.0, 0.5)),
    )
    T["extra"] = [lambda T: _paddle(T, (13.0, 1.5), 4.4, 3.6, 0.75)]
    return T


def _paddle(T, at, ln, w, th):
    """The tail: a short furred root and a flat paddle lying almost level behind, its front under the rump."""
    root = part("tail", "rump", (at[0] - 1.6, at[1] + 1.0, 8), (2.4, 1.4, w * 0.55), (-0.6, -0.7, -w * 0.275), (0, 0, -24), tags=("tail",))
    pad = part("tail end", "tail", (at[0] - 0.2, at[1], 8), (ln, th, w), (-0.2, -th / 2, -w / 2), (0, 0, -6), tags=("tail", "paddle"))
    return [root, pad]


def _teeth(T, at, w, h, d):
    """The orange incisors under the nose, a pair with a dark line between, set back into the lips."""
    return [cbox("teeth", "mouth", (at[0] + 0.3, at[1] + 0.6, 8), (at[0] + w / 2, at[1] + h / 2, 8), (w, h, d), 14, tags=("teeth",))]


def mountainbeaver(kit=False):
    """A plump, blunt-headed ball of dark fur: a short thick trunk, the head as wide as the neck and nearly level, tiny eyes and round
    ears, short legs, a stub of tail hidden in the fur."""
    if not kit:
        T = dict(
            trunk=dict(
                chest=dict(j=(5.0, 3.8), c=(4.5, 3.75), s=(4.0, 5.4, 6.4), a=2),
                belly=dict(j=(6.2, 3.8), c=(7.4, 3.95), s=(4.6, 6.2, 7.2), a=-6),
                rump=dict(j=(9.2, 3.9), c=(9.9, 3.4), s=(2.4, 5.4, 6.6), a=-36)),
            neck=dict(j=(3.2, 3.4), c=(2.75, 3.3), s=(2.0, 3.6, 6.2), a=0),
            head=dict(j=(2.2, 3.9), c=(0.75, 3.8), s=(3.6, 3.8, 5.8), a=4),
            mouth=dict(j=(-0.9, 3.2), c=(-1.45, 2.95), s=(1.4, 2.2, 4.8), a=10),
            nose=dict(j=(-2.1, 3.2), c=(-2.2, 3.2), s=(0.5, 0.75, 1.2), a=10),
            jaw=dict(j=(-0.7, 2.1), c=(-1.1, 2.0), s=(1.0, 0.5, 2.4), a=8),
            ear=dict(j=(2.0, 5.3, 10.6), c=(2.0, 5.6, 10.7), s=(1.0, 1.0, 0.5), r=(16, 24, 0)),
            tail=dict(root=(11.0, 3.6), segs=((1.4, 1.0, 1.4, 40),), over=0.3),
            fore=dict(hip=(4.2, 2.7), knee=(4.0, 1.2), ankle=(3.7, 0.45), z=2.4, thigh=(2.0, 1.6, 1.0), shin=(1.2, 1.2), foot=(1.6, 0.45, 1.4, 0.35)),
            hind=dict(hip=(8.2, 2.9), knee=(7.5, 1.3), ankle=(8.5, 0.45), z=2.6, thigh=(2.6, 1.8, 1.0), shin=(1.3, 1.3), foot=(2.2, 0.45, 1.5, 0.45)),
        )
        T["extra"] = [lambda T: skirt("abdomen", 5.2, 10.4, 2.0, 3.55, 1.6, flare=10, name="skirt") + skirt("body", 2.8, 6.0, 1.9, 3.15, 1.4, flare=8, name="bib")]
        return T
    T = dict(
        trunk=dict(
            chest=dict(j=(4.4, 3.2), c=(4.0, 3.2), s=(3.4, 4.6, 5.4), a=2),
            belly=dict(j=(5.4, 3.2), c=(6.4, 3.35), s=(3.8, 5.2, 6.0), a=-6),
            rump=dict(j=(7.9, 3.3), c=(8.5, 2.9), s=(2.0, 4.6, 5.6), a=-36)),
        neck=dict(j=(2.9, 3.0), c=(2.5, 2.9), s=(1.8, 3.2, 5.2), a=0),
        head=dict(j=(2.0, 3.4), c=(0.7, 3.35), s=(3.4, 3.6, 5.0), a=4),
        mouth=dict(j=(-0.8, 2.85), c=(-1.25, 2.65), s=(1.0, 1.8, 4.0), a=10),
        nose=dict(j=(-1.75, 2.85), c=(-1.85, 2.85), s=(0.5, 0.5, 1.0), a=10),
        ear=dict(j=(1.9, 5.0, 10.3), c=(1.9, 5.25, 10.4), s=(0.75, 0.75, 0.5), r=(16, 24, 0)),
        fore=dict(hip=(3.7, 2.3), knee=(3.6, 1.0), ankle=(3.3, 0.4), z=2.0, thigh=(1.6, 1.4, 0.8), shin=(1.0, 1.0), foot=(1.3, 0.4, 1.2, 0.3)),
        hind=dict(hip=(7.0, 2.5), knee=(6.4, 1.1), ankle=(7.2, 0.4), z=2.2, thigh=(2.2, 1.6, 0.8), shin=(1.1, 1.1), foot=(1.9, 0.4, 1.3, 0.4)),
    )
    T["extra"] = [lambda T: skirt("abdomen", 4.4, 8.8, 1.7, 3.0, 1.3, flare=10, name="skirt")]
    return T


# name: (table, shape file, skin files, client size of the entity)
SPECIES = {
    "marmot-hoary": (lambda: marmot(), "marmot-adult", ["marmot-hoary-adult"], 0.56),
    "marmot-yellowbellied": (lambda: marmot(), "marmot-yellowbellied-adult", ["marmot-yellowbellied-adult"], 0.49),
    "marmot-pup": (lambda: marmot(True), "marmot-baby", ["marmot-hoary-baby", "marmot-yellowbellied-baby"], 0.39),
    "pika": (lambda: pika(), "pika-adult", ["pika-american-adult"], 0.3),
    "pika-pup": (lambda: pika(True), "pika-baby", ["pika-american-baby"], 0.22),
    "groundsquirrel": (lambda: groundsquirrel(), "groundsquirrel-adult", ["groundsquirrel-adult"], 0.45),
    "groundsquirrel-pup": (lambda: groundsquirrel(True), "groundsquirrel-baby", ["groundsquirrel-baby"], 0.30),
    "beaver": (lambda: beaver(), "beaver-adult", ["beaver-adult"], 0.9),
    "beaver-kit": (lambda: beaver(True), "beaver-baby", ["beaver-baby"], 0.6),
    "mountainbeaver": (lambda: mountainbeaver(), "mountainbeaver-adult", ["mountainbeaver-adult"], 0.52),
    "mountainbeaver-kit": (lambda: mountainbeaver(True), "mountainbeaver-baby", ["mountainbeaver-baby"], 0.34),
}


# the masses' octagonal sections (mass()), per kind; the ground squirrel keeps its plain boxes (4.15 in f3-1). The young the same.
OCT = {
    "marmot": dict(chest=dict(top=0.5, front=1), belly=dict(top=0.5), rump=dict(top=0.5, back=1), head=dict(top=0.5, bot=0.3, front=1, re=40)),
    "pika": dict(belly=dict(top=0.7, bot=0.5, rt=45, rb=40, front=1, back=1, re=45, front_b=1, back_b=1, reb=40, free_front=1, free_back=1),
                 head=dict(top=0.45, bot=0.3, front=1, re=40)),
    "beaver": dict(chest=dict(top=0.5, front=1), belly=dict(top=0.5), rump=dict(top=0.5, back=1), head=dict(top=0.4, bot=0.2)),
    "mountainbeaver": dict(chest=dict(top=0.5, front=1), belly=dict(top=0.55), rump=dict(top=0.55, back=1, re=40), head=dict(top=0.45, bot=0.25)),
}


def _rounded(T, kind, young):
    o = OCT.get(kind)
    if o:
        T["oct"] = o
    return T


def rig_of(name):
    T = _rounded(SPECIES[name][0](), KIND[name], any(x in name for x in ("pup", "kit")))
    P = build_parts(T)
    # parts placed on another part's own frame (the tail's fur): turn their place into model space at rest
    tmp = L.Rig([copy.deepcopy(p) for p in P if "_on" not in p])
    M = tmp.matrices()
    for p in P:
        if "_on" in p:
            host, local, _ = p.pop("_on")
            h = tmp.parts[host]
            W = M[host]
            piv = (W @ np.append(np.array(local, float), 1))[:3]
            p["pivot"] = piv
            p["r"] = tuple(L.euler(W[:3, :3]))
    return L.Rig(P), T


# ------------------------------------------------------------------------------------------------ writing

KIND = {"marmot-hoary": "marmot", "marmot-yellowbellied": "marmot", "marmot-pup": "marmot", "pika": "pika", "pika-pup": "pika",
        "groundsquirrel": "groundsquirrel", "groundsquirrel-pup": "groundsquirrel", "beaver": "beaver", "beaver-kit": "beaver",
        "mountainbeaver": "mountainbeaver", "mountainbeaver-kit": "mountainbeaver"}
# the texture path the released shape carried (the entity's own texture overrides it; kept so nothing else changes)
SHAPE_TEX = {"marmot-adult": REF + "marmot-hoary-adult", "marmot-yellowbellied-adult": REF + "marmot-yellowbellied-adult", "marmot-baby": REF + "marmot-hoary-baby",
             "pika-adult": REF + "pika-american-adult", "pika-baby": REF + "pika-american-baby"}


def build(name, verbose=False):
    """(shape JSON, {skin file: PIL image}) of one animal."""
    import make_rodents_f3_anim as AN
    import make_rodents_f3_paint as PA
    rig, T = rig_of(name)
    at = L.Atlas(rig)
    _, shp, skins, _ = SPECIES[name]
    young = any(k in name for k in ("pup", "kit"))
    an = AN.animations(rig, KIND[name], young, verbose)
    sh = rig.shape(at, SHAPE_TEX.get(shp, REF + skins[0]), an)
    _rope(sh["elements"], rig.parts["neck"]["size"])                      # the released shapes carried a rope point on the neck: kept
    imgs = {s: at.image(PA.painter(rig, s, young)) for s in skins}
    return sh, imgs


def _rope(els, size):
    for e in els:
        if e["name"] == "neck":
            e.setdefault("attachmentpoints", []).append({"code": "rope", "posX": str(round(size[0] / 2, 1)), "posY": str(round(size[1] / 2, 1)),
                                                         "posZ": str(round(size[2] / 2, 1)), "rotationX": "0.0", "rotationY": "0.0", "rotationZ": "0.0"})
            return True
        if _rope(e.get("children", []), size):
            return True
    return False


def write(names, to=None):
    for nm in names:
        sh, imgs = build(nm)
        shp = SPECIES[nm][1]
        L.save(sh, (Path(to) if to else SHP) / f"{shp}.json")
        for s, im in imgs.items():
            p = (Path(to) if to else TEX) / f"{s}.png"
            p.parent.mkdir(parents=True, exist_ok=True)
            im.save(p)
        print("wrote", nm, shp, list(imgs), "texture", sh["textureWidth"], sh["textureHeight"])


if __name__ == "__main__":
    args = sys.argv[1:]
    to = None
    if "--to" in args:
        i = args.index("--to")
        to = args[i + 1]
        del args[i:i + 2]
    write(args or list(SPECIES), to)
