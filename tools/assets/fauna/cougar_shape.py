"""The cougar's adult and baby shapes, re-proportioned copies of vanilla's wolf (imported by make_cougar.py; run it alone to draw
the previews). The coyote's were removed 2026-12-14: Fauna of the Stone Age's Caninae brings it (realworldassets/src/ModFauna.cs).

Every element keeps its wolf name and place in the hierarchy, so vanilla's wolf animations (walk, run, attack, hurt, sleep ...)
drive the new shapes unchanged. Edits are to sizes, positions, pivots and the rest rotation of the tail; textures stay vanilla's
wolf layout (the faces keep their uv, so a stretched box stretches its texels a little).
"""
from make_coyote_cougar_lib import *  # noqa: F401,F403
from make_coyote_cougar_lib import _shift


def _tail_scale(s, k_len, k_thick, names=("Tail1", "Tail2", "Tail3", "Tail4")):
    """Longer and thicker tail: each segment's length (x) times k_len, its child's offset likewise, thickness (y, z) about its middle."""
    for n in names:
        e = find(s, n)
        f, t = e["from"], e["to"]
        cy, cz = (f[1] + t[1]) / 2, (f[2] + t[2]) / 2
        e["to"][0] = round(f[0] + (t[0] - f[0]) * k_len, 4)
        e["from"][1] = round(cy + (f[1] - cy) * k_thick, 4)
        e["to"][1] = round(cy + (t[1] - cy) * k_thick, 4)
        e["from"][2] = round(cz + (f[2] - cz) * k_thick, 4)
        e["to"][2] = round(cz + (t[2] - cz) * k_thick, 4)
        o = e.get("rotationOrigin")
        if o:
            o[0] = round(f[0] + (o[0] - f[0]) * k_len, 4)
        for c in e.get("children", []):
            for k in ("from", "to", "rotationOrigin"):
                if k in c:
                    c[k][0] = round(c[k][0] * k_len, 4)


def _set_thick(s, name, th):
    """An element `th` thick in y and z about its middle, its children left where they are in the model."""
    e = find(s, name)
    f, t = e["from"], e["to"]
    d = []
    for i in (1, 2):
        c = (f[i] + t[i]) / 2
        nf = round(c - th / 2, 4)
        d.append(nf - f[i])
        f[i], t[i] = nf, round(c + th / 2, 4)
    for ch in e.get("children", []):
        for k in ("from", "to", "rotationOrigin"):
            if k in ch:
                ch[k][1] = round(ch[k][1] - d[0], 4)
                ch[k][2] = round(ch[k][2] - d[1], 4)


def _scale_children_yz(e, ky, kz, about):
    """Scales an element and everything under it in y and z about the point `about` (y, z) of the element's own frame."""
    def sc(c, first):
        for k in ("from", "to", "rotationOrigin"):
            if k in c:
                c[k][1] = round(about[0] + (c[k][1] - about[0]) * ky, 4) if first else round(c[k][1] * ky, 4)
                c[k][2] = round(about[1] + (c[k][2] - about[1]) * kz, 4) if first else round(c[k][2] * kz, 4)
        for cc in c.get("children", []):
            sc(cc, False)
    sc(e, True)


def ground(s, paws=("Paw",)):
    """Lowers or raises the whole model (the root element) so the lowest paw sits where the wolf's does (y -0.1)."""
    low = min(min(pt[1] for pt in pts) for n, pts, _, _ in boxes(s) if any(k in n for k in paws))
    root = s["elements"][0]
    for k in ("from", "to", "rotationOrigin"):
        if k in root:
            root[k][1] = round(root[k][1] - 0.1 - low, 4)
    return s


def _grow(s, name, dfrom=(0, 0, 0), dto=(0, 0, 0)):
    """Moves an element's from and to corners by the given deltas (its children stay where they are in the model)."""
    e = find(s, name)
    edit_box(s, name, frm=[e["from"][i] + dfrom[i] for i in range(3)], to=[e["to"][i] + dto[i] for i in range(3)])


def _scale_tree(s, name, k):
    """Scales an element and everything under it by k about its rotation origin (a uniformly larger head, ears, eyes and all)."""
    e = find(s, name)
    o = e.get("rotationOrigin") or e["from"]
    for key in ("from", "to"):
        e[key] = [round(o[i] + (e[key][i] - o[i]) * k, 4) for i in range(3)]

    def sub(c):
        for key in ("from", "to", "rotationOrigin"):
            if key in c:
                c[key] = [round(v * k, 4) for v in c[key]]
        for cc in c.get("children", []):
            sub(cc)
    # children are placed against the parent's from, which moved: shift them by the difference, then scale their offsets
    for c in e.get("children", []):
        sub(c)


def model_extents(s):
    """{name: ((x0, x1), (y0, y1), (z0, z1))} by adding up the from offsets down the tree (rotations ignored: right for the
    unrotated body boxes and their parents)."""
    out = {}

    def rec(es, base):
        for e in es:
            f = [base[i] + e["from"][i] for i in range(3)]
            out[e["name"]] = tuple((f[i], f[i] + e["to"][i] - e["from"][i]) for i in range(3))
            rec(e.get("children", []), f)
    rec(s["elements"], [0.0, 0.0, 0.0])
    return out


def _flush_body(s, z0, z1, tops, bottoms):
    """Gives Chest, Midsection and Rear one width (z0..z1 in the model) and the given tops and bottoms (run 30960: where the
    body boxes met, the side faces of the wider ones showed as light seam lines). Needs the current model extents."""
    ext = model_extents(s)
    for n in ("Chest", "Midsection", "Rear"):
        (x0, x1), (y0, y1), (a0, a1) = ext[n]
        e = 0.03 if n == "Midsection" else 0.0   # the middle a hair inside where it overlaps: coplanar faces would z-fight
        _grow(s, n, (0, bottoms[n] - y0, z0 - a0 + e), (0, tops[n] - y1 - e, z1 - a1 - e))


def _place(s, name, frm, to, origin=None, rot=None):
    """Sets an element's box (parent frame), keeping its children where they are in the model; origin and rot (rx, ry, rz)
    are set when given."""
    edit_box(s, name, frm=frm, to=to)
    e = find(s, name)
    if origin is not None:
        e["rotationOrigin"] = [round(v, 4) for v in origin]
    if rot is not None:
        set_rot(s, name, *rot)
    return e


def _hide(s, name, at):
    """Shrinks an element to a 0.1 cube at `at` (its parent's frame), inside a bigger box: it stays for the animations that name it."""
    _place(s, name, at, [at[0] + 0.1, at[1] + 0.1, at[2] + 0.1], origin=at, rot=(0, 0, 0))
    for c in find(s, name).get("children", []):
        _hide(s, c["name"], [0, 0, 0])


def _add(s, parent, name, frm, to, faces=("north", "east", "south", "west", "up", "down"), origin=None, rz=0.0):
    """A new box under `parent` (its frame: relative to the parent's from), no rotation, every listed face on the skin
    (relayout gives it uv). New names have no animation keys: the box follows its parent."""
    e = {"name": name, "from": [round(v, 4) for v in frm], "to": [round(v, 4) for v in to],
         "rotationOrigin": [round(v, 4) for v in (origin or frm)], "faces": {f: {"texture": "#skin", "uv": [0, 0, 1, 1]} for f in faces}}
    if rz:
        e["rotationZ"] = rz
    find(s, parent).setdefault("children", []).append(e)
    return e


def _tilt_z(e, theta, p):
    """Turns an element (rotationZ only) by theta degrees about the point p (x, y in its parent's frame), keeping its own pivot
    in the box: the box, its origin and its children shift by (I - R)(p - o) and the rotation grows by theta."""
    import math
    assert not e.get("rotationX") and not e.get("rotationY"), e["name"]
    o = e.get("rotationOrigin", e["from"])
    c, sn = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    dx, dy = p[0] - o[0], p[1] - o[1]
    _shift(e, [dx - (c * dx - sn * dy), dy - (sn * dx + c * dy), 0.0])
    e["rotationZ"] = round(e.get("rotationZ", 0.0) + theta, 4)


def _tuckup(s, rise=0.63, chest=0.5, deepen=1.02, rear=0.3):
    """cougar-r2 batch 8 (coordinator, run 60231: the trunk one long straight box, flat on top and on the belly; the one fault
    this batch). Photo side-walking-zoo.jpg (shankar s., CC BY 2.0), measured against the withers' height WH: the chest
    0.59 WH deep, the waist in front of the stifle 0.47 WH deep with its underline 0.60 WH over the ground (the chest's 0.41),
    the hips 0.05-0.10 WH over the withers (0.0 in side-walking-odfw.jpg). Here: the rear (hips and croup) `rise` higher
    with the tail root on it (its other children, the legs and the body in front, stay), the chest one texel deeper, the
    middle deeper below so it meets the chest's underside within 1.5 texels, the rear a little deeper so it meets the
    middle's end within 1.5; _topline then tilts the middle up to the higher hips (about 5.6
    degrees), which carries its underside up toward the waist; the rear's underside, tilted down to the tail, rises to the
    waist from behind. The underline: deep chest, a step under 1.5 texels, the middle rising, the waist at the middle's end,
    the rear's underside falling into the thigh."""
    edit_box(s, "Rear", move=[0.0, rise, 0.0], keep_children=True)
    _shift(find(s, "Tail"), [0.0, rise, 0.0])   # the tail root on the higher rump (it is the rear's child: shifted back up)
    _grow(s, "Chest", (0.0, -chest, 0.0), (0.0, 0.0, 0.0))        # the chest a texel deeper (0.57 WH; photo 0.59)
    _grow(s, "Midsection", (0.0, -deepen, 0.0), (0.0, 0.0, 0.0))  # its underside within 1.5 texels of the chest's
    _grow(s, "Rear", (0.0, -rear, 0.0), (0.0, 0.0, 0.0))          # and the rear's within 1.5 texels of the middle's end


def _topline(s):
    """The back's top line. Batches 2-4 shaped it with narrow cap strips over lowered trunk tops; in game (runs 51080, 4591,
    52439) the caps read as a lit plank down the back however they were inset or painted. Batch 5: no caps, the roundness
    painted (a dorsal band, a darker top row on each side, make_cougar.paint_adult), but the rear 0.35 over a level middle
    showed in game (run 53638) as a riser in the top line. Batch 6 (coordinator: no height step, the rear's top at the
    middle's at their joint): the middle tilts up about its front top edge (inside the chest, so the two meet flush at the
    chest's back) until its top reaches the rear's front top corner (about 2 degrees, the loin's rise, as batch 4's line);
    the rear keeps its croup tilt down to the tail, so the line runs withers, loin, hips, croup with no step. The middle is
    cut back to end at that corner (past it, rising, it would stand out of the falling croup); the chest turns back by the
    same angle about the same edge, so it and the head stay where they were. The faces inside a neighbour go (run 58034:
    a dark seam where the chest's back face stood 0.03 proud of the middle); the rear keeps a front face (vanilla's wolf rear
    has none) in case a sliver of the joint shows."""
    import math
    for n, fs in (("Chest", ("east",)), ("Midsection", ("west", "east"))):
        for f in fs:
            find(s, n)["faces"].pop(f, None)
    find(s, "Rear")["faces"]["west"] = {"texture": "#skin", "uv": [0, 0, 1, 1]}

    def tops():
        out = {}
        for nm, pts, _, _ in boxes(s):
            if nm in ("Midsection", "Rear"):
                hi = max(p[1] for p in pts)
                top = [p for p in pts if p[1] > hi - 1.5]                 # the top four corners (tilts under 8 degrees)
                out[nm] = (min(top, key=lambda p: p[0]), max(top, key=lambda p: p[0]))
        return out
    t = tops()
    (mx, my, _), (rx, ry, _) = t["Midsection"][0], t["Rear"][0]
    theta = math.degrees(math.atan2(ry - my - 0.02, rx - mx))
    m = find(s, "Midsection")
    o, a = m.get("rotationOrigin", m["from"]), math.radians(m.get("rotationZ", 0.0))
    cx, cy = m["from"][0] - o[0], m["to"][1] - o[1]                 # its top front edge, in its parent's frame
    p = (o[0] + math.cos(a) * cx - math.sin(a) * cy, o[1] + math.sin(a) * cx + math.cos(a) * cy)
    h = m["to"][1] - m["from"][1]
    _tilt_z(m, theta, p)
    _tilt_z(find(s, "Chest"), -theta, (0.0, h))
    back = tops()["Midsection"][1][0]
    m["to"][0] = round(m["to"][0] - (back - rx) / math.cos(math.radians(theta)), 4)


def _scale_subtree(s, name, k):
    """Scales an element's box about its own from by k = (kx, ky, kz), and its children's boxes and offsets with it."""
    e = find(s, name)
    f = e["from"]
    e["to"] = [round(f[i] + (e["to"][i] - f[i]) * k[i], 4) for i in range(3)]
    if "rotationOrigin" in e:
        e["rotationOrigin"] = [round(f[i] + (e["rotationOrigin"][i] - f[i]) * k[i], 4) for i in range(3)]

    def sub(c):
        for key in ("from", "to", "rotationOrigin"):
            if key in c:
                c[key] = [round(c[key][i] * k[i], 4) for i in range(3)]
        for cc in c.get("children", []):
            sub(cc)
    for c in e.get("children", []):
        sub(c)


def _resize_xz(s, name, sx, sz, dx=0.0):
    """An element `sx` long (x) and `sz` wide (z) about its middle (moved dx in x), its height kept (leg segments: the thickness
    changes, the bone and its joints stay)."""
    e = find(s, name)
    f, t = e["from"], e["to"]
    cx, cz = (f[0] + t[0]) / 2 + dx, (f[2] + t[2]) / 2
    edit_box(s, name, frm=[cx - sx / 2, f[1], cz - sz / 2], to=[cx + sx / 2, t[1], cz + sz / 2])


def _move_world(s, name, d):
    """Moves an element (and everything under it) by d = (dx, dy, dz) in the model's rest-pose frame, whatever its parents'
    rotations: the move is turned into the parent's frame."""
    import numpy as np
    from make_coyote_cougar_lib import _rot

    def chain(es, target, acc):
        for e in es:
            if e["name"] == target:
                return acc
            r = np.array(_rot(e.get("rotationX", 0), e.get("rotationY", 0), e.get("rotationZ", 0)))[:3, :3]
            got = chain(e.get("children", []), target, acc @ r)
            if got is not None:
                return got
        return None
    R = chain(s["elements"], name, np.eye(3))
    loc = R.T @ np.array(d, float)
    _shift(find(s, name), [float(v) for v in loc])


def _cat_head(s):
    """cougar-r2 batch 1: a cat's head, not a wolf's. Photos (reference/photos/graphics/cougar/photos): a small round skull carried
    about level, a short broad muzzle (about a third of the head's length in front of the eyes), the nose leather on its front top,
    whisker pads at its lower front corners, a short chin flush under it (mouth closed at rest), big forward eyes, rounded upright
    ears set wide on the top. Every wolf element keeps its name (the wolf animations drive them); the wolf's lip sides, cheek fur,
    throat ruff and inner-ear plates are hidden inside bigger boxes (they read as loose pale chips under the throat)."""
    # the neck thicker (a cougar's neck is nearly as deep as its head), the head a box 5.0 long, 4.6 high, 5.6 wide on its centre
    scale_element(s, "Neck", 1.0, 1.08, 1.12, about=[(a + b) / 2 for a, b in zip(find(s, "Neck")["from"], find(s, "Neck")["to"])])
    h = find(s, "Head")
    cz = (h["from"][2] + h["to"][2]) / 2
    L, H, W = 4.5, 4.5, 5.0   # (batch 3: 5.0 wide, was 5.4, with the body narrowed to 4.8)
    x0, y0 = h["from"][0] + 0.6, h["from"][1] + 0.35
    _place(s, "Head", [x0, y0, cz - W / 2], [x0 + L, y0 + H, cz + W / 2], origin=[x0 + 3.6, y0 + 3.0, cz], rot=(0, 0, 4))
    set_rot(s, "Neck", rz=2)   # the neck a little down from the withers (was 10 degrees up): the head carried just under the back line
    edit_box(s, "Neck", move=[-1.6, -0.7, 0.0], keep_children=False)   # and 1.6 further out of the chest: a neck shows between chest and head
    # head frame from here: x 0 = the face (front), y 0 = the chin line, z 0 = the right side
    # muzzle: 2.0 out in front of the face, 2.2 high, 3.2 wide, its top a little under the eyes; slight nose-down tilt
    nl, nh, nw = 2.3, 2.1, 3.4   # (batch 5: 3.4 wide, 7 texels, an odd count so the philtrum has a middle texel; was 3.1)
    nz0 = (W - nw) / 2
    # batch 5 (coordinator, 3/4 front: a flat face): the muzzle one texel further out of the face (its back stays), the cheek
    # box one texel further back, so the three-quarter view shows a snout stepping forward
    _place(s, "Nose", [-2.2, 0.4, nz0], [-1.7 + nl, 0.4 + nh, nz0 + nw], origin=[0.6, 0.4 + nh, W / 2], rot=(0, 0, 4))
    # muzzle frame: x 0 = its front
    # batch 3 (coordinator: the pink nose too large, the chin one big bright box): the nose leather 1 x 2 texels, the chin narrower and shorter
    _place(s, "Snout", [-0.2, nh - 0.6, nw / 2 - 0.5], [0.2, nh - 0.1, nw / 2 + 0.5], origin=[0.0, nh - 0.35, nw / 2], rot=(0, 0, 0))
    _place(s, "Jaw", [0.25, -0.6, nw / 2 - 0.8], [2.05, 0.02, nw / 2 + 0.8], origin=[2.0, -0.05, nw / 2], rot=(0, 0, -3))
    for side, z0 in (("L", nw - 0.55), ("R", -0.25)):     # whisker pads: the muzzle's lower front corners, a little proud
        _place(s, f"{side} Jowl", [-0.12, 0.2, z0], [1.1, 1.45, z0 + 0.8], origin=[1.1, 1.45, z0 + 0.4], rot=(0, 0, 0))
        _hide(s, f"{side} Cheek", [1.2, 1.0, 1.2])
    # the teeth: inside the closed mouth (the attack animations open the jaw); the mouth's inside plane at the back of the jaw
    _place(s, "TeethUp", [0.25, 0.05, nw / 2 - 0.8], [0.6, 0.4, nw / 2 + 0.8], origin=[0.4, 0.2, nw / 2 - 0.8], rot=(0, 0, 0))
    _scale_subtree(s, "TeethUp", (0.45, 0.45, 0.45))     # (batch 3: 0.6 / 0.55; the fangs showed under the shorter chin)
    _scale_subtree(s, "TeethLow", (0.45, 0.45, 0.45))
    # eyes: big, on the face above the muzzle, 1.5 apart. The wolf's eye is two halves, Eye and EyeUpper on top of it (the
    # snarl and sleep animations slide the upper half down as a lid), with the pupil across both (Pupil, UpperPupil): each half
    # 0.45 high and 1.1 wide here (the wolf's 0.33 read as a dot), the pupil a round 0.45 in the middle
    # (batch 3: smaller, each half 0.4 high and 0.95 wide; coordinator: a heavy yellow fill)
    for side, ez in (("L", W / 2 + 0.75), ("R", W / 2 - 0.75 - 0.95)):
        e = find(s, f"{side} Eye")
        k = (1.0, 0.4 / (e["to"][1] - e["from"][1]), 0.95 / (e["to"][2] - e["from"][2]))
        _scale_subtree(s, f"{side} Eye", k)
        _place(s, f"{side} Pupil", [-0.03, 0.17, 0.28], [1.0, 0.4, 0.67])
        _place(s, f"{side} UpperPupil", [-0.03, 0.0, 0.28], [1.0, 0.2, 0.67])
        ey = 2.6
        e = find(s, f"{side} Eye")
        sz = [e["to"][i] - e["from"][i] for i in range(3)]
        d = [-0.06 - e["from"][0], ey - e["from"][1], ez - e["from"][2]]
        _shift(e, d)
        e["rotationX"] = 0
    # ears: rounded, upright, wide-set on the head's top behind the eyes, a little out and back; 1.7 wide, 1.4 high base with a
    # narrower rounded top (the tip box); the inner-ear plate hidden (the inside is painted on the front face)
    # (batch 3, coordinator: set a bit lower and wider)
    for side, z0, rx in (("L", W - 1.9, 16), ("R", 0.0, -16)):
        _place(s, f"{side} Ear", [2.1, H - 0.6, z0], [3.0, H + 0.7, z0 + 1.9], origin=[2.55, H - 0.6, z0 + 0.95], rot=(rx, 0, -8))
        _place(s, f"{side} EarTipOuter", [0.0, 1.25, 0.3], [0.9, 1.75, 1.6], origin=[0.45, 1.25, 0.95], rot=(0, 0, 0))
        _hide(s, f"{side} EarTipInner", [0.3, 0.5, 0.8])
    # the cheek fur and the throat ruff: hidden inside the head and the neck
    for side in ("L", "R"):
        _hide(s, f"{side} FurCheek1", [2.5, 1.5, 2.5])
    _hide(s, "Fur down", [3.5, 2.0, 2.0])
    # batch 2 (defect checklist 2: a box head with a muzzle box hanging off it): the face tapers in two steps, skull 5.4 wide,
    # cheeks 4.2 under the eyes, muzzle 3.1; the nose bridge a narrow box between the eyes down to the muzzle's top
    _add(s, "Head", "Cheekbase", [-0.45, 0.3, W / 2 - 1.95], [0.05, 2.55, W / 2 + 1.95], faces=("north", "south", "west", "up", "down"))
    # batch 6 (methodology review 4, coordinator: still a box with a muzzle on the front): a wedge, as new-rodents' _wedge
    # (make_rodents_shape.py) builds it from the head's size. The skull box one texel lower under a crown one texel in from
    # each side, starting 1.0 behind the face; a cheek ruff one texel wider than the skull each side over the back lower
    # half (a cougar's broad cheeks); the nose bridge up to the forehead, so from the side the face steps down from crown
    # to forehead to bridge to muzzle, and from the front it narrows from the cheeks to the crown and to the muzzle
    _add(s, "Head", "Nosebridge", [-0.45, 2.5, W / 2 - 0.65], [0.05, H - 0.55, W / 2 + 0.65], faces=("north", "south", "west", "up"))
    find(s, "Head")["to"][1] = round(find(s, "Head")["to"][1] - 0.5, 4)
    _add(s, "Head", "Crown", [1.0, H - 0.5, 0.5], [L, H, W - 0.5], faces=("north", "south", "west", "up", "east"))
    _add(s, "Head", "CheekRuff", [1.4, 0.2, -0.5], [L - 0.3, 2.2, W + 0.5], faces=("north", "south", "west", "up", "down", "east"))


def _cat_limbs(s):
    """cougar-r2 batch 1: heavy forearms and big round paws, a deep thigh and a thick gaskin (photos: the forearm about 0.18 of
    the withers' height front to back, the forepaw 0.2 long, the thigh 0.38 deep at the stifle). Thickness only, about each
    segment's middle: the bones, their lengths and the joints stay the wolf's (longer legs broke the joints in the walk)."""
    for side in ("L", "R"):
        # batch 3 (coordinator: uniform posts): a thicker forearm tapering to the wrist, a bigger forepaw than the hind
        # (batch 4, coordinator: still straight columns of even width) the forearm 3.4 x 2.7 down to a 2.0 x 2.0 wrist, the
        # paw one texel wider than the wrist (2.5) and 2.9 long
        # (batch 5, coordinator: a stronger taper, 3.6 at the elbow to a 1.9 wrist)
        # (batch 7, coordinator: still columns; taper to the paw, the forearm wider than the pastern, the paws broad)
        _resize_xz(s, f"{side} ArmMid", 3.6, 2.9)
        _resize_xz(s, f"{side} ArmLow", 1.7, 1.75)
        p = find(s, f"{side} Front Paw")
        _place(s, f"{side} Front Paw", [p["from"][0] - 0.6, p["from"][1], p["from"][2] - 0.2],
               [p["from"][0] + 2.3, p["from"][1] + 1.55, p["from"][2] + 2.3])
        _resize_xz(s, f"{side} LegUp", 2.9, 2.45)
        _resize_xz(s, f"{side} LegLow", 1.85, 1.95)
        p = find(s, f"{side} Hind Paw")
        _place(s, f"{side} Hind Paw", [p["from"][0] - 0.25, p["from"][1], p["from"][2] - 0.05],
               [p["from"][0] + 2.25, p["from"][1] + 1.45, p["from"][2] + 2.1])
        e = find(s, f"{side} Haunch")
        mid = [(e["from"][i] + e["to"][i]) / 2 for i in range(3)]
        scale_element(s, f"{side} Haunch", 1.25, 1.0, 1.0, about=mid)
        # the upper arm's front stood 0.5 out of the breast as a wedge, the shoulder slab's 0.2: both inside the chest now
        _move_world(s, f"{side} ArmUp", (0.75, 0.0, 0.0))
        _move_world(s, f"{side} Shoulder", (0.3, 0.0, 0.0))


def cougar_adult():
    s = load_shape(WOLF_SHAPE / "eurasian-adult.json")
    # --- a longer, lower body: the middle of the back is 4.5 units longer (the whole front half slides forward, the box
    #     grows back to the rump), the legs a fifth shorter, the chest narrower than a wolf's deep one
    mid = find(s, "Midsection")
    old_to = mid["to"][0]
    edit_box(s, "Midsection", move=[-4.5, 0, 0], keep_children=False)
    mid["to"][0] = round(old_to, 4)            # grows back to where it ended
    mid["rotationOrigin"][0] = round(mid["rotationOrigin"][0] + 4.5, 4)  # still hinged at the rump end
    # the limbs: the wolf's leg lengths (canids run 9148: the 35% longer legs of ebc3359 made a cat taller than the wolf, and in
    # the walk the long lower forelegs swung out flat and the paws read as loose boxes; a cougar is wolf-sized at the shoulder,
    # longer and lower). Each segment hangs from its joint, so growing one downward carries everything below it along; the
    # root is lowered afterwards by ground() so the paws stay on the floor
    for side in ("L", "R"):
        # (run 22434: the lower hind leg's extra length left a step at the hock; all segments at the wolf's lengths now)
        for seg, d in ((f"{side} ArmUp", 0.0), (f"{side} ArmMid", 0.0), (f"{side} ArmLow", 0.0), (f"{side} LegUp", 0.0), (f"{side} LegLow", 0.0)):
            e = find(s, seg)
            e["from"][1] = round(e["from"][1] - d, 4)
        # forelegs and paws a little heavier than the wolf's (run 18650: at 1.3-1.5 times the wolf's width the legs, paws and the
        # widened shoulders read as flat flaps beside the body and a stack of loose boxes); the shoulder and haunch slabs thinner
        # (about their middle) so they sit nearly flush with the body side, a cat's short coat
        for seg in (f"{side} ArmUp", f"{side} ArmMid", f"{side} ArmLow"):
            scale_element(s, seg, 1.12, 1.0, 0.95 if seg.endswith("ArmUp") else 1.08)   # (26121: the upper arm stood 0.3 out of the chest side)
        edit_box(s, f"{side} ArmUp", move=[0.0, 0.0, -0.25 if side == "L" else 0.25])
        # paws: compact blocks about as wide as the lower leg (run 26121: flat plates)
        scale_element(s, f"{side} Front Paw", 0.85, 1.35, 1.05)
        scale_element(s, f"{side} Hind Paw", 0.85, 1.35, 1.0)
        for seg in (f"{side} Shoulder", f"{side} Haunch"):
            e = find(s, seg)
            mid = [(e["from"][i] + e["to"][i]) / 2 for i in range(3)]
            scale_element(s, seg, 1.0, 1.0, 0.25, about=mid)   # (22434: a slab proud of the chest)
            if seg.endswith("Shoulder"):   # run 26121: still a thin plate sticking out at the front legs: now inside the chest's side and front
                scale_element(s, seg, 0.85, 1.0, 1.0, about=mid)
                edit_box(s, seg, move=[0.0, 0.0, -0.3 if side == "L" else 0.3])
    # --- a short round head: the muzzle slid back into the skull, a tad more skull, small round ears
    edit_box(s, "Nose", move=[2.6, -0.2, 0], keep_children=False)
    scale_element(s, "Head", 0.95, 0.99, 1.0)   # run 18650: the head too big and square (was 1.12, 1.16, 1.18 of the wolf's)
    for side in ("L", "R"):
        ear = find(s, f"{side} Ear")
        _scale_children_yz(ear, 0.55, 0.6, (ear["rotationOrigin"][1], ear["rotationOrigin"][2]))
        ear["from"][0] = round(ear["from"][0] - 0.3, 4)  # a little lower and further back, as a cat's
        for t in ("Inner", "Outer"):
            tip = find(s, f"{side} EarTip{t}")
            tip["to"][0] = round(tip["to"][0] + 0.4, 4)      # thicker, rounder ears
    # --- a cat's head and neck, not a wolf's: no neck ruff or big fur cheeks (they made the head read as a block), a slimmer
    #     neck, a short deep muzzle with a broad nose pad, the head carried more level
    # (run 18650: the remaining cheek tufts and throat ruff stood out of the smaller head as loose pale boxes: now nearly gone)
    scale_element(s, "Fur down", 0.35, 0.35, 0.5)
    for side in ("L", "R"):
        scale_element(s, f"{side} FurCheek1", 0.4, 0.4, 0.5)
        scale_element(s, f"{side} FurCheek2", 0.35, 0.35, 0.45)
    scale_element(s, "Neck", 1.0, 0.88, 0.86)
    scale_element(s, "Nose", 1.0, 1.4, 1.18)
    set_rot(s, "Head", rz=22)
    # --- a long rope-like tail (about 0.7 of the body, the same thickness along it), hanging in a curve that lifts a little at the tip
    # run 30960 (4.25): light seam lines where the body boxes met (the wider chest's side faces), a long straight box, the head a
    # little small. Chest, middle and rear one width; the chest deeper below (behind the forelegs), the back from the middle on
    # 0.3 higher than the shoulders (a cat's hips stand above its withers); the shoulder slab and upper arm moved in to the new
    # chest side; the head 10 % larger and the muzzle half a voxel further out, a clear block
    # (cougar-r2: the hips 0.4 higher than the withers, about 1.05 of the withers' height in the photos)
    # (batch 2: the chest, middle and rear tops one level, 15.85: steps of 0.32 and 0.35 along the back read as stacked boxes;
    # the rear's tilt still slopes the croup down to the tail from the hip)
    # (batch 3, coordinator: the body a wide flat brick from the three-quarter front, as wide as deep; a cougar is narrow and
    # deep, flat-sided: 4.8 wide (was 5.8), about 0.6 of the chest's depth; shoulders and haunches 0.5 in on each side. The
    # rear 0.35 higher again: the hips over the withers, shaped by the ridges)
    _flush_body(s, 5.7, 10.5, tops={"Chest": 15.85, "Midsection": 15.85, "Rear": 16.2},
                bottoms={"Chest": 6.7, "Midsection": 7.9, "Rear": 8.5})
    for side in ("L", "R"):
        k = -1 if side == "L" else 1
        edit_box(s, f"{side} Shoulder", move=[0.0, 0.0, 0.35 * k])
        edit_box(s, f"{side} ArmUp", move=[0.0, 0.0, 0.4 * k])
        _move_world(s, f"{side} Shoulder", (0.0, 0.0, 0.5 * k))     # batch 3: in with the narrower body
        _move_world(s, f"{side} Haunch", (0.0, 0.0, 0.5 * k))
    _scale_tree(s, "Head", 1.1)
    edit_box(s, "Nose", move=[-0.5, 0.0, 0.0], keep_children=False)
    # run 53760: the head one more voxel wide at the cheeks (eyes and ears out with its sides)
    _grow(s, "Head", (0, 0, -0.5), (0, 0, 0.5))
    for c in find(s, "Head").get("children", []):
        if c["name"][:2] in ("L ", "R "):
            _shift(c, [0, 0, 0.5 if c["name"][0] == "L" else -0.5])
    _cat_head(s)
    _cat_limbs(s)
    _tuckup(s)
    _topline(s)
    # run 18650: read as a short dark stub; a cougar's tail is about 2/3 of the body
    # run 26121: then as thick as a leg, plank-wide, 3 straight segments and a big dark tip box. The wolf's tail segments each
    # start partway along the one before (a bushy brush of overlapping layers); scaled longer and bent, they splayed into a fork
    # with the tip box out at the side. Now a chain: each segment starts 0.3 voxel before its parent's end, on its centre line,
    # square sections tapering 2.0 to 1.5 voxels, five segments with small increasing bends (a smooth J), and the last 3 voxels
    # (the dark tip) at the same thickness as the segment before
    # cougar-r2: 1.43 of the withers' height was long (real tail about 0.6 of head and body, 1.1-1.3 of the withers): 15 % shorter
    chain = (("Tail", 4.0, 2.0, -10), ("Tail1", 5.2, 1.9, -18), ("Tail2", 5.0, 1.8, -14), ("Tail3", 4.8, 1.7, 22), ("Tail4", 2.8, 1.6, 30))
    prev_th = None
    for n, L, th, rz in chain:
        e = find(s, n)
        if prev_th is None:   # the root keeps its place on the rump; only its section and length change
            cy, cz = (e["from"][1] + e["to"][1]) / 2, (e["from"][2] + e["to"][2]) / 2
            x0 = e["from"][0]
            e["from"] = [x0, round(cy - th / 2, 4), round(cz - th / 2, 4)]
            e["to"] = [round(x0 + L, 4), round(cy + th / 2, 4), round(cz + th / 2, 4)]
            e["rotationOrigin"] = [x0, round(cy, 4), round(cz, 4)]
        else:                 # in the parent's frame (relative to its from): start just before its end, on its centre line
            x0 = round(prev_L - 0.3, 4)
            c = prev_th / 2
            e["from"] = [x0, round(c - th / 2, 4), round(c - th / 2, 4)]
            e["to"] = [round(x0 + L, 4), round(c + th / 2, 4), round(c + th / 2, 4)]
            e["rotationOrigin"] = [x0, round(c, 4), round(c, 4)]
        set_rot(s, n, rz=rz)
        prev_th, prev_L = th, L
    _run_tail(s)
    _stalk(s)
    _full_triplets(s)
    return rename_texture(ground(s))


# The stalk's crouch, added to every key of the slowed walk (degrees; offsets in voxels). Tuned offline
# (r2/offline-b7-stalk.png): the paws stay on the ground with the body 2.6 lower, the head carried level with the shoulders.
STALK_POSE = {"Origin": {"o": (0.0, -2.6, 0.0)}, "Neck": {"r": (0.0, 0.0, 4.0)}, "Head": {"r": (0.0, 0.0, -4.0)},
              "L ArmUp": {"r": (0.0, 0.0, 38.0)}, "R ArmUp": {"r": (0.0, 0.0, 38.0)},
              "L ArmMid": {"r": (0.0, 0.0, -48.0)}, "R ArmMid": {"r": (0.0, 0.0, -48.0)},
              "L LegUp": {"r": (0.0, 0.0, 34.0)}, "R LegUp": {"r": (0.0, 0.0, 34.0)},
              "L LegLow": {"r": (0.0, 0.0, -40.0)}, "R LegLow": {"r": (0.0, 0.0, -40.0)},
              "Tail": {"r": (0.0, 0.0, -6.0)}}
# (the leg angles from a grid search that keeps each paw's height and place through the slowed walk as in the walk:
# scratch stalktune.py, batch 7)


def _interp(anim, name, keys, frame):
    """The value of one triplet (keys) of one element at a key frame, as the game interpolates it (cyclic, linear), or None."""
    qf = anim["quantityframes"]
    pts = sorted((kf["frame"], [kf["elements"][name][k] for k in keys]) for kf in anim["keyframes"]
                 if name in kf["elements"] and keys[0] in kf["elements"][name])
    if not pts:
        return None
    for f, v in pts:
        if f == frame:
            return v
    left = max((p for p in pts if p[0] < frame), default=pts[-1], key=lambda p: p[0])
    right = min((p for p in pts if p[0] > frame), default=pts[0], key=lambda p: p[0])
    span = (right[0] - left[0]) % qf or qf
    t = ((frame - left[0]) % qf) / span
    return [a + (b - a) * t for a, b in zip(left[1], right[1])]


def _stalk(s, pose=None, slow=1.6, swing=0.8):
    """cougar-r2 batch 7 (coordinator: unlocked once the side read 4): a stalk, the walk slowed (slow x its length), its
    swing scaled by `swing`, with a crouch added to every key: the body low, the legs folded under it, the head lowered
    to the shoulders' height and carried level, the tail low. Elements the crouch moves are written into every key (their
    walk value interpolated there first), so the game's per-element interpolation keeps the walk's motion."""
    import copy
    pose = pose or STALK_POSE
    walk = next(a for a in s["animations"] if a["code"] == "walk")
    a = copy.deepcopy(walk)
    a["code"], a["name"] = "stalk", "Stalk"
    trip = {"o": ("offsetX", "offsetY", "offsetZ"), "r": ("rotationX", "rotationY", "rotationZ")}
    for kf in a["keyframes"]:
        for name, d in pose.items():
            v = kf["elements"].setdefault(name, {})
            for g, add in d.items():
                keys = trip[g]
                cur = _interp(walk, name, keys, kf["frame"]) or [0.0, 0.0, 0.0]
                for k, c, dv in zip(keys, cur, add):
                    v[k] = round(c * (swing if g == "r" else 1.0) + dv, 3)
        for name, v in kf["elements"].items():
            if name not in pose:
                for k in trip["r"]:
                    if k in v:
                        v[k] = round(v[k] * swing, 3)
    fr = [round(kf["frame"] * slow) for kf in a["keyframes"]]
    assert len(set(fr)) == len(fr), fr
    for kf, f in zip(a["keyframes"], fr):
        kf["frame"] = f
    a["quantityframes"] = round(walk["quantityframes"] * slow)
    s["animations"].append(a)


def _full_triplets(s):
    """Every animation key element sets all of a triplet (offset, rotation, stretch) or none: the game's
    Animation.lerpKeyFrameElement reads all three with .Value and throws every tick on a partial one (run 55093: the canter's
    Tail1 had rotationZ from _run_tail beside offsets only). Missing members are 0 (1 for stretch). tools/clientrig/shapecheck.py
    refuses a partial triplet."""
    for a in s.get("animations", []):
        for kf in a.get("keyframes", []):
            for v in kf.get("elements", {}).values():
                for tri, fill in ((("offsetX", "offsetY", "offsetZ"), 0.0), (("rotationX", "rotationY", "rotationZ"), 0.0),
                                  (("stretchX", "stretchY", "stretchZ"), 1.0)):
                    if any(k in v for k in tri):
                        for k in tri:
                            v.setdefault(k, fill)


def _run_tail(s):
    """Batch 3 (coordinator: the wolf's run carried the tail high): in the run and the canter the tail streams low and long
    behind, the tip curling up. The wolf's tail keys kept at a quarter of their swing, on a base that straightens the hanging
    rest pose toward level (the curl of Tail3 and Tail4 stays)."""
    base = {"Tail": 2.0, "Tail1": 5.0, "Tail2": 5.0, "Tail3": 0.0, "Tail4": 4.0}
    for a in s.get("animations", []):
        if a.get("code") not in ("run", "canter"):
            continue
        seen = set()
        for kf in a["keyframes"]:
            for n, v in kf["elements"].items():
                if n in base:
                    v["rotationZ"] = round(base[n] + 0.25 * (v.get("rotationZ") or 0.0), 3)
                    seen.add(n)
        first = a["keyframes"][0]["elements"]
        for n in base:
            if n not in seen:
                first[n] = {"rotationX": 0.0, "rotationY": 0.0, "rotationZ": base[n]}


def cougar_kitten():
    """The spotted kitten on vanilla's wolf pup (names kept: the pup's animations drive it). cougar-r2 batch 1 (photos: a round
    head with a short muzzle, big rounded ears with dark backs, big blue eyes, heavy paws, a thick tail carried low with a curl):
    the pup's long muzzle and tall pointed ears read as a hyena pup."""
    s = load_shape(WOLF_SHAPE / "eurasian-baby.json")
    # head: rounder and wider (2.9 long, 3.1 high, 3.4 wide on its middle); the muzzle 0.85 out in front, broad and short
    h = find(s, "head")
    cz = (h["from"][2] + h["to"][2]) / 2
    # batch 2 (defect checklist 8: a scaled-down adult): the head bigger (3.0 x 3.5 x 3.9), the legs 0.6 shorter, the body rounder
    L, H, W = 3.0, 3.5, 3.9
    x0, y0 = h["from"][0] - 0.1, h["from"][1] - 0.15
    _place(s, "head", [x0, y0, cz - W / 2], [x0 + L, y0 + H, cz + W / 2], origin=[x0 + 1.4, y0 + 1.6, cz], rot=(0, 0, 26))
    # (batch 3, coordinator: a flatter, broader face: the muzzle 0.45 out, 2.2 wide)
    _place(s, "mouth", [-0.45, 0.35, W / 2 - 1.1], [0.95, 1.45, W / 2 + 1.1], origin=[0.95, 1.0, W / 2], rot=(0, 0, 8))
    _place(s, "nose", [-0.12, 0.7, 0.85], [0.3, 1.14, 1.35], origin=[0.1, 0.9, 1.1], rot=(0, 0, 0))
    _place(s, "jaw", [-0.3, -0.05, W / 2 - 0.75], [0.95, 0.4, W / 2 + 0.75], origin=[0.95, 0.3, W / 2], rot=(0, 0, 4))
    # (batch 5, coordinator: the ears a fifth smaller, 0.92 high and 1.25 wide on the same outer edges, leaning out, not upright)
    for side, z0, rx in (("L", W - 1.25, 24), ("R", 0.05, -24)):
        _place(s, f"{side} ear", [1.3, H - 0.3, z0], [1.8, H + 0.62, z0 + 1.25], origin=[1.55, H - 0.3, z0 + 0.62], rot=(rx, 0, -4))
    for side, ez in (("L", W / 2 + 0.42), ("R", W / 2 - 0.42 - 0.8)):
        _place(s, f"Eye{side}low", [-0.04, 1.7, ez], [0.96, 2.05, ez + 0.8], origin=[0.0, 1.7, ez])
        _place(s, f"Eye{side}high", [0.0, 0.35, 0.0], [1.0, 0.7, 0.8], origin=[0.02, 0.35, 0.0])
    # heavy paws: the lower legs a quarter thicker
    for n in ("R front feet", "L front feet", "L back feet", "R back feet"):
        _resize_xz(s, n, 1.5, 1.45)
    # the tail: thick, hanging from the rump and curling up at the end
    _place(s, "tail", [3.1, 2.55, 1.15], [5.6, 3.85, 2.45], origin=[3.1, 3.2, 1.8], rot=(0, 0, -58))
    _place(s, "tail end", [2.3, 0.05, 0.1], [5.6, 1.25, 1.2], origin=[2.3, 0.65, 0.65], rot=(0, 0, 14))
    # batch 4 (coordinator, run 4591: the head one big cube): the head box one texel lower and a cap one texel in from the
    # front and both sides on top, so the top corners read cut, round
    hd = find(s, "head")
    hd["to"][1] = round(hd["to"][1] - 0.5, 4)
    hl, hh, hw = (hd["to"][i] - hd["from"][i] for i in range(3))
    _add(s, "head", "headtop", [0.5, hh, 0.5], [hl, hh + 0.5, hw - 0.5], faces=("north", "south", "west", "up", "east"))
    # (batch 6 added a cheek ruff box here; run 29941: two ear-muffs beside a cube head. Batch 7: painted instead)
    # shorter legs: the feet 0.6 further up into the legs and the whole body 0.6 lower (the paws stay on the ground)
    for n in ("R front feet", "L front feet", "L back feet", "R back feet"):
        _shift(find(s, n), [0, 0.6, 0])
    b = find(s, "body")
    for k in ("from", "to", "rotationOrigin"):
        b[k][1] = round(b[k][1] - 0.6, 4)
    # a rounder body: the abdomen as deep and wide as the chest (no step down the back), 0.4 shorter
    _place(s, "abdomen", [3.0, 0.05, 0.05], [6.6, 3.95, 3.95])
    _full_triplets(s)
    return s


if __name__ == "__main__":
    from PIL import Image
    T = WC / "textures/entity/animal"
    wolf = rename_texture(load_shape(WOLF_SHAPE / "eurasian-adult.json"))
    shapes = [wolf, cougar_adult()]
    texs = [Image.open(VANILLA / "textures/entity/animal/mammal/wolf/eurasian-adult5.png"), Image.open(T / "cougar/adult.png")]
    print([tuple(round(v, 1) for v in extent(x)) for x in shapes])
    print(render_preview(shapes, SCRATCH / "adults.png", labels=["wolf (vanilla)", "cougar"], textures=texs))
    kit = [load_shape(WOLF_SHAPE / "eurasian-baby.json"), cougar_kitten()]
    ktex = [Image.open(VANILLA / "textures/entity/animal/mammal/wolf/eurasian-baby2.png"), Image.open(T / "cougar/baby.png")]
    print(render_preview(kit, SCRATCH / "babies.png", scale=18, labels=["wolf pup", "kitten"], textures=ktex))
