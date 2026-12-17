"""Cottontail and snowshoe hare shapes: vanilla's hare re-proportioned, element names and hierarchy kept (so the hare's twelve
animations drive them), every face given a fresh uv with no rotation at vanilla's density (2 texels a voxel), so the painter in
make_lagomorphs.py can colour each texel by where it sits on the animal (make_lagomorphs.py writes the files).

    cottontail(kind, age)   kind: brush, desert, mountain; age: adult, baby
    snowshoe(age)

Why vanilla's hare and not a new rig: it is vanilla's own lagomorph (15 boxes adult, 15 the leveret: vanilla's box budget for an
animal this size), its walk, run, sniff, dig, sit and sleep are vanilla's motion, and every identity mark the four animals need is
a proportion of a box it already has (ears, hind feet, tail, rump). A rig of our own would need twelve new animations for no box
the hare lacks. See docs/reviews/graphics/lagomorphs-r1.md "Shape: vanilla's hare or our own".
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_lagomorphs_lib import VANILLA, load_shape, find, walk, set_rot, scale_element, edit_box, boxes  # noqa: E402

HARE = VANILLA / "shapes/entity/animal/mammal/hare"
PPV = 2  # texels per voxel (vanilla's hare: a 64 px skin on a 32-unit uv)
EARS = ("L ear", "R ear")
FEET_B = ("L back feet", "R back feet")
FEET_F = ("left front feet", "right front feet")
LEGS_B = ("L back leg", "R back leg")
LEGS_F = ("L front leg", "R front leg")

# per animal: what changes from vanilla's European hare. ear = (length, width, thickness), ear_rot = (outward rx, back rz);
# feet = (hind foot length, hind foot width), tail = (length, height, width) of the puff, rump = abdomen scale (x, y, z)
# ear lengths from photo ratios (lagomorphs-r1.md, batch 8): the visible ear (root to tip) over the head's height (crown to
# chin), measured on the photos in reference/photos/graphics/lagomorphs/photos/: brush 0.84 (side), snowshoe 0.95 (side),
# mountain 0.80 (front, 0.69 as seen, its ears tipped about 30 degrees back); the desert's photo gives 1.49 but published ear and
# skull lengths give about 1.02, which it has, so it stays
SPEC = {
    # brush rabbit: small, round, dark; the shortest ears of the three, rounded; short legs; a small tail
    "brush": dict(ear=(0.895, 1.25, 1.0), ear_rot=(16, -30), feet=(0.72, 1.1), fleg=0.85, bleg=0.85, tail=(1.3, 1.25, 1.25), tail_out=(0.25, 0.5),
                  rump=(1.0, 1.1, 1.1), body=(1.0, 1.05, 1.05), head=(1.06, 1.06, 1.04), muzzle=0.86),
    # desert cottontail: the longest ears (tall, upright), long-legged for a cottontail, a big white puff
    "desert": dict(ear=(1.02, 1.2, 1.0), ear_rot=(12, -20), feet=(0.8, 1.1), fleg=0.95, bleg=0.9, tail=(1.8, 1.7, 1.7), tail_out=(0.45, 0.85),
                   rump=(1.0, 1.06, 1.06), body=(1.0, 1.0, 1.0), head=(1.03, 1.03, 1.0), muzzle=0.9),
    # mountain cottontail: medium ears with rounded tips, upright, stockier than the desert's, a big white puff
    "mountain": dict(ear=(0.853, 1.25, 1.0), ear_rot=(14, -26), feet=(0.78, 1.1), fleg=0.9, bleg=0.9, tail=(1.8, 1.7, 1.7), tail_out=(0.45, 0.85),
                     rump=(1.0, 1.08, 1.08), body=(1.0, 1.03, 1.03), head=(1.05, 1.05, 1.03), muzzle=0.88),
    # snowshoe hare: a hare, but short-eared for one; the great furred hind feet; a small tail
    "snowshoe": dict(ear=(0.959, 1.15, 1.0), ear_rot=(16, -22), feet=(1.22, 1.55), fleg=1.0, bleg=1.0, tail=(1.0, 1.0, 1.0), tail_out=(0.2, 0.4),
                     rump=(1.0, 1.05, 1.05), body=(1.0, 1.02, 1.02), head=(1.03, 1.03, 1.02), muzzle=0.95),
}

# the young on top of their species' SPEC (on vanilla's leveret): head, muzzle length, leg length, body depth and width
KIT = dict(head=1.14, muzzle=1.0, leg=0.86, round=1.08)  # (the bigger head alone takes 0.3 voxel off the muzzle's reach)


def _cap(s, name, cap_h=0.24, inset=1 / 6, narrow=0.9):
    """Fauna defect checklist 10 (brick cross-sections): a torso box becomes a wider lower box and a narrower top cap riding it
    (vanilla's bear and wolf build): the box a little narrower (narrow) and its top lowered by cap_h of its height; the cap a
    child spanning its length, inset by `inset` of the width each side, its top where the box's top was (the back line stays)."""
    e = find(s, name)
    f, t = e["from"], e["to"]
    w, h, ln = t[2] - f[2], t[1] - f[1], t[0] - f[0]
    cz = (f[2] + t[2]) / 2
    nf = [f[0], f[1], cz - w * narrow / 2]
    nt = [t[0], t[1] - h * cap_h, cz + w * narrow / 2]
    edit_box(s, name, frm=nf, to=nt)
    nw = w * narrow
    cap = {"name": name + " cap", "from": [0.0, round(h * (1 - cap_h), 4), round(nw * inset, 4)],
           "to": [round(ln, 4), round(h, 4), round(nw * (1 - inset), 4)], "rotationOrigin": [0, 0, 0],
           "faces": {k: {"texture": "#skin", "uv": [0, 0, 1, 1]} for k in ("north", "east", "south", "west", "up")}}
    e.setdefault("children", []).append(cap)


def _paw(s, name, baby):
    """The forefoot turned forward (coordinator, run 22095: the front legs read as two straight posts in the three-quarter
    front views): a flat box at the bottom of vanilla's lower foreleg, counter-rotated to lie near level and reaching forward."""
    e = find(s, name)
    w = e["to"][2] - e["from"][2]
    k = 0.6 if baby else 1.0
    paw = {"name": name + " paw", "from": [round(-0.55 * k, 3), 0.0, round(0.06 * k, 3)],
           "to": [round(0.85 * k, 3), round(0.5 * k, 3), round(w - 0.06 * k, 3)], "rotationOrigin": [round(0.5 * k, 3), 0.0, round(w / 2, 3)],
           "rotationZ": 32.0, "faces": {k_: {"texture": "#skin", "uv": [0, 0, 1, 1]} for k_ in ("north", "east", "south", "west", "up", "down")}}
    e.setdefault("children", []).append(paw)


def _box(e, f, t, o=None):
    e["from"], e["to"] = [round(v, 4) for v in f], [round(v, 4) for v in t]
    if o is not None:
        e["rotationOrigin"] = [round(v, 4) for v in o]


def _wedge(s, baby):
    """A head is a wedge, not a cube (FAUNA methodology reviews 4 and 5). Adults:
    - the head box is the cheeks; on it a crown one texel (0.5 voxel) high, inset one texel on every side, front and back too
      (review 5: a taper step at most a texel high and inset on every side the camera sees it from, or it reads as a helmet);
    - the muzzle (mouth) 1.5 high with its top a texel under the cheeks' top, so a voxel under the forehead in two one-texel
      steps; 2.5 wide (5 texels, odd, so the nose and the lip's Y have a middle texel);
    - the nose a voxel narrower than the muzzle (a texel in each side) and a texel under its top, standing a texel out of its
      front: from every view the muzzle narrows to the nose; the jaw under the muzzle, centred, its top tucked into it.
    The young keep vanilla's leveret head (review 5: the wedge crowns on kits read as helmets) with the muzzle's top lowered to
    the head's top."""
    hd, m = find(s, "head"), find(s, "mouth")
    hl, hh, hw = (hd["to"][i] - hd["from"][i] for i in range(3))
    if baby:
        mh = m["to"][1] - m["from"][1]
        dy = min((m["from"][1] + mh) - hh, mh - 0.75)
        if dy > 0:
            edit_box(s, "mouth", to=[m["to"][0], round(m["to"][1] - dy, 4), m["to"][2]])
            edit_box(s, "nose", move=[0, -dy, 0])
        return
    T = 0.5   # a texel
    box_h = hh - T
    # (batch 8, flat side render over the snowshoe and brush photos: the ears rose a voxel ahead of the photo's, over the eye)
    # the ears' roots moved back by a third of the head's length, to just in front of the head's back
    for n in EARS:
        edit_box(s, n, move=[round(0.35 * hl, 4), 0, 0])
    _box(hd, hd["from"], [hd["to"][0], hd["from"][1] + box_h, hd["to"][2]])
    hd.setdefault("children", []).append({
        "name": "head cap", "from": [T, round(box_h, 4), T], "to": [round(hl - T, 4), round(hh, 4), round(hw - T, 4)],
        "rotationOrigin": [0, 0, 0],
        "faces": {k: {"texture": "#skin", "uv": [0, 0, 1, 1]} for k in ("north", "east", "south", "west", "up")}})
    # (run 47411: from the 3/4 front the 2.5-wide muzzle read as a mule's or a dog's square block) 2.0 wide, the nose 1.0: cheeks
    # 3.0, muzzle 2.0, nose 1.0, a wedge in one-texel steps each side. Photo (mountaincottontail.jpg, front): whisker pads 0.44-0.5
    # of the cheeks' width, nose pad 0.28; the model's muzzle box 0.65 (the step between), its nose 0.33
    MH, MW = 1.5, 2.0
    top = box_h - T
    cz = hw / 2
    # the mouth's children (jaw, nose) are placed afresh below, in its own frame
    _box(m, [m["from"][0], top - MH, cz - MW / 2], [m["to"][0], top, cz + MW / 2],
         [m["rotationOrigin"][0], top - MH / 2, cz])
    _box(find(s, "nose"), [-T, 0.0, T], [T, MH - T, MW - T], [0.0, (MH - T) / 2, MW / 2])
    j = find(s, "jaw")
    jl = j["to"][0] - j["from"][0]
    _box(j, [j["from"][0], -0.3, (MW - 1.5) / 2], [j["from"][0] + jl, 0.3, (MW + 1.5) / 2], [j["rotationOrigin"][0], 0.0, MW / 2])


# the haunch from photos (lagomorphs-r1.md, batch 10): on the sitting snowshoe (snowshoehare-summer.jpg, side) the folded thigh's
# rounded mass has its front edge 0.44 of the nose-to-rump length forward of the rump's rearmost point and runs from 0.10 to
# 0.63 of the back's height (83 x 95 px haunch on a 328 px body, back 179 px high); on the brush rabbit (brushrabbit.jpg, side)
# about 0.49 and 0.55 of the height. Used: front edge 0.44, 0.10-0.63 high; its back a texel inside the rump's rear
HAUNCH_L, HAUNCH_Y = 0.44, (0.10, 0.63)
HAUNCH_OUT = 0.5   # one texel proud of the rump's side (FAUNA review 6: at most 1.5 texels)


def _haunch(s):
    """(run 44546, coordinator: the folded hind leg read as a large flat rectangular slab on the flank, a separate panel; it
    was the rump box's own side and its square lower-front corner.) The haunch as its own rounded mass on each side: a level box,
    a child of the rump (so it rides with it), sized from the photos, standing one texel out of the rump's side, its back a texel
    inside the rump's rear so it rounds into it; the painter shades it (lighter top, a darker crease in front, the back merging
    into the rump's coat), not its edges. The thigh boxes stay tucked inside and keep vanilla's leg animation."""
    bx = {n: pts for n, pts, *_ in boxes(s)}
    body = [p for n, pts in bx.items() if "ear" not in n and n != "tail" for p in pts]
    front, rear_all = min(p[0] for p in body), max(p[0] for p in body)
    L = rear_all - front
    H = max(p[1] for n in ("body", "abdomen", "abdomen cap") if n in bx for p in bx[n])
    ab = find(s, "abdomen")
    P = bx["abdomen"]   # corners: x in (f, t), then y, then z
    p0 = np.array(P[0])
    f, t = ab["from"], ab["to"]
    ex = (np.array(P[4]) - p0) / (t[0] - f[0])
    ey = (np.array(P[2]) - p0) / (t[1] - f[1])
    ez = (np.array(P[1]) - p0) / (t[2] - f[2])
    R = np.stack([ex, ey, ez], axis=1)
    tilt = math.degrees(math.atan2(ex[1], ex[0]))
    yb, yt = HAUNCH_Y[0] * H, HAUNCH_Y[1] * H
    # the rump's rear at the haunch's top and bottom: the side polygon's largest x on those lines
    side = [np.array(P[i])[:2] for i in (0, 4, 6, 2)]

    def x_at(y):
        xs = []
        for a, b in zip(side, side[1:] + side[:1]):
            if (a[1] - y) * (b[1] - y) <= 0 and a[1] != b[1]:
                xs.append(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]))
        return max(xs) if xs else max(q[0] for q in side)
    xr = x_at((yb + yt) / 2) - 0.5   # (the overlay: at its middle height, where the photo's haunch meets the rump's rear)
    xf = rear_all - HAUNCH_L * L
    zs = [p[2] for p in P]
    zm = float(np.mean(zs))
    for name, zo in (("L haunch", max(zs) + HAUNCH_OUT), ("R haunch", min(zs) - HAUNCH_OUT)):
        # (batch 10 renders: a 1.5-voxel plate left a hollow under the rump's lower front corner, so from the three-quarter view
        # its front face stood as a loose panel) each haunch reaches the midline: the two are one solid mass under the rump,
        # the inner face (never seen) left out
        zi = zm
        cw = np.array([(xf + xr) / 2, (yb + yt) / 2, (zo + zi) / 2])
        c = R.T @ (cw - p0)
        hx, hy, hz = (xr - xf) / 2, (yt - yb) / 2, abs(zo - zi) / 2
        inner = "north" if zo > zm else "south"
        ab.setdefault("children", []).append({
            "name": name, "from": [round(c[0] - hx, 4), round(c[1] - hy, 4), round(c[2] - hz, 4)],
            "to": [round(c[0] + hx, 4), round(c[1] + hy, 4), round(c[2] + hz, 4)],
            "rotationOrigin": [round(v, 4) for v in c], "rotationZ": round(-tilt, 2),
            "faces": {k: {"texture": "#skin", "uv": [0, 0, 1, 1]}
                      for k in ("north", "east", "south", "west", "up", "down") if k != inner}})



def _narrow(s, name, k):
    """A box made narrower (z) about its middle, the children kept in place."""
    e = find(s, name)
    cz = (e["from"][2] + e["to"][2]) / 2
    w = (e["to"][2] - e["from"][2]) * k
    edit_box(s, name, frm=[e["from"][0], e["from"][1], cz - w / 2], to=[e["to"][0], e["to"][1], cz + w / 2])


def _tuck(s, leg, torso, inset):
    """Move a limb box sideways (with its foot) until its outer face is `inset` voxels inside the torso box's side."""
    bx = {n: pts for n, pts, *_ in boxes(s)}
    tz = [p[2] for p in bx[torso]]
    lz = [p[2] for p in bx[leg]]
    if (min(lz) + max(lz)) / 2 > (min(tz) + max(tz)) / 2:   # the +z side
        d = min(0.0, (max(tz) - inset) - max(lz))
    else:
        d = max(0.0, (min(tz) + inset) - min(lz))
    if d:
        edit_box(s, leg, move=[0, 0, round(d, 4)])


def _low(s):
    return min(min(pt[1] for pt in pts) for n, pts, _, _ in boxes(s))


def _reground(s, low):
    """Lower or raise the whole model so its lowest point is where the hare's was (hitbox and ground contact unchanged)."""
    d = low - _low(s)
    root = s["elements"]
    for e in root:
        for k in ("from", "to", "rotationOrigin"):
            if k in e:
                e[k][1] = round(e[k][1] + d, 4)


def _scale(s, name, sx=1.0, sy=1.0, sz=1.0, about=None, keep=True):
    """scale_element, but with keep=False the children ride with the box's from corner (a shortened leg takes its foot along)."""
    e = find(s, name)
    o = about or e.get("rotationOrigin") or e["from"]
    k = (sx, sy, sz)
    frm = [o[i] + (e["from"][i] - o[i]) * k[i] for i in range(3)]
    to = [o[i] + (e["to"][i] - o[i]) * k[i] for i in range(3)]
    edit_box(s, name, frm=frm, to=to, keep_children=keep)


def _scale_about_base(s, name, sy=1.0, sx=1.0, sz=1.0):
    """Scale a limb box along its length from its attached top end (the rotation origin's y), not its middle; the foot below
    moves with the limb's lower end."""
    e = find(s, name)
    o = e.get("rotationOrigin") or e["from"]
    _scale(s, name, sx=sx, sy=sy, sz=sz, about=[o[0], e["to"][1], o[2]], keep=False)


def build(kind, age):
    spec = SPEC[kind]
    s = load_shape(HARE / ("baby.json" if age == "baby" else "european-male.json"))
    s.pop("editor", None)
    low = _low(s)
    el, ew, et = spec["ear"]
    if age == "baby":  # vanilla's leveret has the adult's long ears on a small head; a kit's are short
        el *= 0.78
    rx, rz = spec["ear_rot"]
    for n, side in (("L ear", 1), ("R ear", -1)):
        e = find(s, n)
        # length from the ear's root (its from.y), width across (z), thickness (x)
        scale_element(s, n, sx=et, sy=el, sz=ew, about=[e["rotationOrigin"][0], e["from"][1], e["rotationOrigin"][2]])
        # (run 47411: at 28 degrees round the snowshoe's far ear showed its edge, a thin stick beside the near ear's face) 40
        set_rot(s, n, rx=rx * side, ry=spec.get("ear_ry", 40) * side, rz=rz)
    # a kit or leveret is not the adult scaled down (fauna defect checklist 8): vanilla's leveret already has the bigger head,
    # but its muzzle is longer than its head and its legs are an adult's; a bigger head, a short muzzle, shorter legs and a
    # rounder body
    jv = KIT if age == "baby" else dict(head=1.0, muzzle=1.0, leg=1.0, round=1.0)
    rr = jv["round"]
    scale_element(s, "abdomen", sx=spec["rump"][0], sy=spec["rump"][1] * rr, sz=spec["rump"][2] * rr)
    scale_element(s, "body", sx=spec["body"][0], sy=spec["body"][1] * rr, sz=spec["body"][2] * rr)
    scale_element(s, "head", sx=spec["head"][0] * jv["head"], sy=spec["head"][1] * jv["head"], sz=spec["head"][2] * jv["head"])
    _scale(s, "mouth", sx=spec["muzzle"] * jv["muzzle"], about=find(s, "mouth")["to"], keep=False)
    fl, fw = spec["feet"]
    for n in FEET_B:
        # (run 18118: the hind foot read as a slab on its side) as long and as broad as the animal's, but low: 0.9 of vanilla's
        # thickness, so it lies under the haunch as a long low box
        _scale_about_base(s, n, sy=fl, sx=0.9, sz=fw)
    for n in LEGS_B:
        _scale_about_base(s, n, sy=spec["bleg"] * jv["leg"])
    for n in LEGS_F:
        _scale_about_base(s, n, sy=spec["fleg"] * jv["leg"])
    for n in FEET_F + ("L front feet", "R front feet"):
        if any(e["name"] == n for e, _ in walk(s["elements"])):
            _scale_about_base(s, n, sy=spec["fleg"] * jv["leg"])
    # (run 52200, coordinator: the body read as a pile of overlapping plates, shoulder plate, thigh plate, chest and rump caps
    # each with its own ledges.) One rounded torso: the rump (abdomen) a lower box and one cap; the chest (body) small and
    # plain, narrower than the rump; the shoulder and haunch boxes pulled inside the torso's outline so their edges do not stand
    # proud of the flank (the haunch is painted on the rump's side instead)
    _cap(s, "abdomen")
    # (run 27447, coordinator: on the winter hare's three-quarter front the rump stood out of the chest as a separate box with a
    # step, its front face a lit strip beside the narrower chest.) The chest as wide as the rump's lower box, a twentieth of a
    # voxel inside it each side (no z-fighting), so the flank runs on in one plane; the rump's cap carries the rounding
    ab, bd = find(s, "abdomen"), find(s, "body")
    _narrow(s, "body", (ab["to"][2] - ab["from"][2] - 0.1) / (bd["to"][2] - bd["from"][2]))
    _wedge(s, age == "baby")
    for legs in (LEGS_B, LEGS_F):
        for n in legs:   # (run 65086: the haunch one texel deeper still, 0.75)
            _tuck(s, n, "abdomen" if legs is LEGS_B else "body", inset=0.75 if legs is LEGS_B else 0.25)
    for n in FEET_B:   # (run 18118) the hind foot's outer face a tenth of a voxel inside the rump's side: no edge stands proud
        _tuck(s, n, "abdomen", inset=0.1)
    for n in FEET_F + ("L front feet", "R front feet"):
        if any(e["name"] == n for e, _ in walk(s["elements"])):
            _paw(s, n, age == "baby")
    tl, th, tw = spec["tail"]
    if age == "baby":  # a kit's puff half as much bigger as the adult's (at the adult's factor it was as big as the kit's rump)
        tl, th, tw = (1 + (v - 1) * 0.5 for v in (tl, th, tw))
    t = find(s, "tail")
    # the puff out of the rump: vanilla's tail sits mostly inside the abdomen, and in game (run 2196) the cottontails' white
    # puff did not show from the side; pushed back along the rump by tail_out voxels
    k = 0.5 if age == "baby" else 1.0
    dx, dy = spec.get("tail_out", (0.0, 0.0))
    edit_box(s, "tail", move=[dx * k, dy * k, 0])
    scale_element(s, "tail", sx=tl, sy=th, sz=tw, about=[t["from"][0], (t["from"][1] + t["to"][1]) / 2, (t["from"][2] + t["to"][2]) / 2])
    _reground(s, low)
    _haunch(s)
    reuv(s)
    return s


def cottontail(kind, age):
    return build(kind, age)


def snowshoe(age):
    return build("snowshoe", age)


# ---------------------------------------------------------------- uv

FACE_DIMS = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}  # (u axis, v axis)


def _snap(v):
    return max(0.5, math.floor(v * PPV + 0.3) / PPV)  # rounds down unless within 0.2 texel of the next: density just under 1, as vanilla


def reuv(s):
    """Every face its own rectangle, no rotation, sized to the box (snapped to whole texels), shelf-packed; texture size set."""
    rects = []
    for ei, (e, _) in enumerate(walk(s["elements"])):
        size = [e["to"][i] - e["from"][i] for i in range(3)]
        for f, fd in e.get("faces", {}).items():
            fd.pop("rotation", None)
            fd["texture"] = "#skin"
            ua, va = FACE_DIMS[f]
            rects.append((fd, _snap(abs(size[ua])), _snap(abs(size[va])), ei))
    # tallest first (shelf packing), and within a height the faces of one element side by side, so the atlas's neighbouring
    # texels are mostly of one colour region (stylecheck's loc counts the seams between packed faces too)
    rects.sort(key=lambda r: (-r[2], r[3], -r[1]))
    # a one-texel transparent gutter between faces of different elements and between shelves: unrelated colours never touch in
    # the atlas (no bleeding, and stylecheck's loc no longer counts packing seams as detail)
    G = 1.0 / PPV
    for W in (16, 24, 32, 48, 64):
        x = y = shelf = 0.0
        prev = None
        ok = True
        for fd, w, h, ei in rects:
            gap = G if prev is not None and ei != prev else 0.0
            if x + gap + w > W:
                x, y, shelf, gap = 0.0, y + shelf + G, 0.0, 0.0
            if w > W:
                ok = False
                break
            x += gap
            fd["_uv"] = [x, y, x + w, y + h]
            x += w
            prev = ei
            shelf = max(shelf, h)
        H = y + shelf
        if ok and H <= W:
            break
    rects = [r[:3] for r in rects]
    H = int(math.ceil(H / 8.0) * 8)
    for fd, w, h in rects:
        fd["uv"] = [round(v, 4) for v in fd.pop("_uv")]
    s["textureWidth"], s["textureHeight"] = W, max(H, 8)
    s["textureSizes"] = {}
    return s


# ---------------------------------------------------------------- texel geometry for the painter

FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}  # BL, BR, TR, TL seen from outside (the game's cube tessellation, as make_pinniped.py); uv BL=(u1,v2) TR=(u2,v1)
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def _m_rot(ax, deg):
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    if ax == "x":
        return np.array([[1, 0, 0, 0], [0, c, -s_, 0], [0, s_, c, 0], [0, 0, 0, 1.0]])
    if ax == "y":
        return np.array([[c, 0, s_, 0], [0, 1, 0, 0], [-s_, 0, c, 0], [0, 0, 0, 1.0]])
    return np.array([[c, -s_, 0, 0], [s_, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])


def _m_tr(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def texels(s):
    """For every face of every element: dict(name, face, uv px rect, fr (h,w,3 unit-cube coords), P (h,w,3 rest-pose model
    coords), N (world normal)). One entry per face."""
    out = []

    def rec(els, pm):
        for e in els:
            o = e.get("rotationOrigin", [0, 0, 0])
            m = _m_tr(*o) @ _m_rot("x", e.get("rotationX", 0)) @ _m_rot("y", e.get("rotationY", 0)) @ _m_rot("z", e.get("rotationZ", 0))
            m = m @ _m_tr(e["from"][0] - o[0], e["from"][1] - o[1], e["from"][2] - o[2])
            w = pm @ m
            size = np.array([e["to"][i] - e["from"][i] for i in range(3)])
            for f, fd in e.get("faces", {}).items():
                u1, v1, u2, v2 = fd["uv"]
                x0, y0 = int(round(u1 * PPV)), int(round(v1 * PPV))
                wp, hp = int(round((u2 - u1) * PPV)), int(round((v2 - v1) * PPV))
                c = [np.array(p, float) for p in FACE_DEF[f]]  # BL BR TR TL
                S = (np.arange(wp) + 0.5) / wp
                T = (np.arange(hp) + 0.5) / hp
                Sg, Tg = np.meshgrid(S, T)
                top = c[3][None, None] + (c[2] - c[3])[None, None] * Sg[..., None]
                bot = c[0][None, None] + (c[1] - c[0])[None, None] * Sg[..., None]
                fr = top + (bot - top) * Tg[..., None]
                loc = fr * size[None, None]
                P = loc @ w[:3, :3].T + w[:3, 3]
                n = w[:3, :3] @ np.array(NORMAL[f], float)
                out.append(dict(name=e["name"], face=f, x0=x0, y0=y0, w=wp, h=hp, fr=fr, P=P, N=n / np.linalg.norm(n)))
            rec(e.get("children", []), w)

    rec(s["elements"], np.eye(4))
    return out


def length_m(s):
    """Nose to tail (no ears) of the rest pose, in blocks at size 1."""
    xs = [p[0] for n, pts, _, _ in boxes(s) if "ear" not in n for p in pts]
    return (max(xs) - min(xs)) / 16.0


if __name__ == "__main__":
    for k in SPEC:
        for a in ("adult", "baby"):
            sh = build(k, a)
            print(k, a, sh["textureWidth"], sh["textureHeight"], "length %.3f" % length_m(sh))
