"""The mustelid rig: fisher, Pacific marten and wolverine (adult and kit) on one parametric shape (docs/reviews/graphics/mustelids-r1.md).

    build(species, age)   species: fisher, marten, wolverine; age: adult, baby

Element names and hierarchy are vanilla's red fox (fox-male.json: body > neck > head > mouth > jaw, nose; head > ears; body >
abdomen > tail > tail end, back legs > back feet; body > front legs > front feet), so the fox's twelve animations (walk, run,
sniff, attack, sit, lie, sleep, dive, yip, hurt, death, idle) drive every mustelid. The boxes are our own: a long low trunk on
short legs, a broad wedge head with a short muzzle, low rounded ears, big paws, a bushy tail. A few child boxes the fox lacks
(paws, a tail tip, the cheeks) ride on their parents and are never animated. The fox's animation offsets (body drops, leg lifts)
are scaled by the leg length, so a lying mustelid rests its belly on the ground, not under it.

Every face gets a fresh unrotated uv at vanilla's fox density (2 texels a voxel; make_mustelids_lib.reuv) so make_mustelids.py
can paint each texel from where it sits on the animal. Sizes are real at entity size 1 (1 block = 1 m, 16 voxels): the male's
nose-to-tail length is the number in SPEC; the female and the kit scale by the entity's client size.
"""
import copy
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_mustelids_lib import VANILLA, load_shape, walk, find, boxes, reuv  # noqa: E402

FOX = VANILLA / "shapes/entity/animal/mammal/fox/fox-male.json"
ZC = 8.0  # the fox's centre line across (z)

# Per species, in voxels (1/16 m), rest pose, head toward -x. Box = (length x, height y, width z).
# chest_y: the chest's underside above the ground (the front legs' length); arch: degrees the abdomen tips rump-up; neck_rz /
# head_rz: the neck raised (negative lifts its front) and the head levelled again; tail_rz: the tail's droop at the root.
SPEC = {
    # Fisher: about 1.0 m nose to tail tip (male), a long low dark body, the tail a third of the length, thick and tapering;
    # a broad, rather cat-like face with low rounded ears wide apart; short legs, big paws.
    "fisher": dict(
        chest=(3.6, 2.0, 2.5), chest_y=2.4, abd=(3.9, 2.4, 2.4), abd_ov=0.5, arch=-6, body_rz=8, abd_rise=0.0,
        neck=(2.3, 1.8, 1.8), neck_rz=-16, head=(1.35, 1.55, 1.95), head_rz=10, muzzle=(0.8, 0.75, 1.2), jaw=(0.7, 0.35, 1.0),
        nose=(0.3, 0.4, 0.55), ear=(0.3, 0.6, 0.6), ear_rx=10, ear_rz=-8,   # fisher.jpg: ear 0.32 wide, 0.24 high of the head's height
        wedge=(0.35, 0.5, 0.3, 0.3, 0.45, 0.6),   # inset, crown_h, crown_x0, cheek_out, cheek_x0, cheek_h
        fleg=(1.3, 1.1), ffoot=(0.8, 0.75), fpaw=(1.3, 0.45, 1.15), hleg=(1.6, 1.1), hfoot=(0.85, 0.8), hpaw=(1.55, 0.45, 1.15),
        tail=[(2.4, 2.1, 2.1, -12), (2.9, 1.7, 1.7, 4), (1.6, 1.15, 1.15, 5)]),
    # Pacific marten: about 0.62 m (male), slim and lithe, a bushy tail about half the head-and-body, bigger, more pointed ears
    # set higher; a narrower, more pointed face; legs a little longer for its size (it climbs). Boxes a little chunkier than
    # life, as vanilla draws its small animals (at 2 texels a voxel a true-to-life marten head is two texels high).
    "marten": dict(
        chest=(2.3, 1.5, 1.55), chest_y=1.55, abd=(2.5, 1.4, 1.5), abd_ov=0.35, arch=-3, body_rz=6,
        neck=(1.5, 1.3, 1.3), neck_rz=-20, head=(1.55, 1.25, 1.45), head_rz=12, muzzle=(1.0, 0.6, 1.0), jaw=(0.85, 0.25, 0.9),
        nose=(0.25, 0.3, 0.4), ear=(0.25, 0.8, 0.5), ear_rx=14, ear_rz=-8,   # marten.jpg: ear 0.4 wide, 0.4 high of the head's height
        wedge=(0.25, 0.5, 0.35, 0.25, 0.5, 0.6),
        # no trunk caps (batch 6): on a trunk 1.5 wide the cap's ledge is under a texel and read as a long proud flank plank;
        # one box a segment, as vanilla's fox, the roundness painted (countershading)
        caps=False,
        fleg=(0.85, 0.66), ffoot=(0.48, 0.46), fpaw=(0.85, 0.32, 0.68), hleg=(1.05, 0.62), hfoot=(0.5, 0.46), hpaw=(1.05, 0.32, 0.66),
        tail=[(1.4, 1.45, 1.45, -7), (1.7, 1.35, 1.35, 6), (1.0, 1.05, 1.05, 4)]),
    # Wolverine: about 1.0 m (male), a small bear: deep, broad trunk rising to high hips, a short thick neck carrying a broad
    # round head low, small round ears, thick legs on great paws, a short bushy tail held down.
    "wolverine": dict(
        chest=(3.5, 4.2, 4.0), chest_y=3.0, abd=(4.0, 4.0, 3.88), fx_off=0.1, hind_end=0.15, abd_ov=0.6, arch=-2, body_rz=1,
        neck=(1.55, 3.0, 3.1), neck_rz=0, head=(2.6, 2.6, 3.4), head_rz=2, muzzle=(1.2, 1.3, 2.4), jaw=(1.05, 0.5, 2.0),
        nose=(0.4, 0.6, 1.0), ear=(0.6, 0.85, 1.2), ear_rx=10, ear_rz=-8,
        wedge=(0.5, 0.5, 0.3, 0.4, 0.4, 0.55),
        # paws broad but no plates (batch 6): at most 1.3x the leg's width, a voxel deep, the claw row painted on the front
        fleg=(1.9, 2.0), ffoot=(1.5, 1.9), fpaw=(2.0, 1.0, 2.4), hleg=(1.9, 2.0), hfoot=(1.5, 1.9), hpaw=(2.0, 1.0, 2.4),
        tail=[(2.0, 2.3, 2.3, -12), (1.8, 2.1, 2.1, 5), (0.9, 1.6, 1.6, 3)]),
}

# the kit: its own proportions, not the adult scaled (defect checklist 8): a bigger head, a shorter muzzle, a shorter, rounder
# (deeper) trunk, shorter legs, a short tail
BABY_HEAD = {"marten": 1.12}   # the marten kit's head: its adult's is already drawn large
BABY = dict(head=1.22, muzzle=0.85, ear=1.1, trunk=0.86, depth=1.08, tail=0.62, leg=0.85)

ELEMENT_ORDER = ["body", "neck", "head", "mouth", "jaw", "nose", "L ear", "R ear", "crown", "cheek", "back ridge", "abdomen", "rump ridge", "tail",
                 "tail end", "tail tip", "L back leg", "L back feet", "L back paw", "R back leg", "R back feet", "R back paw",
                 "L front leg", "left front feet", "L front paw", "R front leg", "right front feet", "R front paw"]


def _box(name, frm, to, origin=None, rot=(0, 0, 0), faces=("north", "east", "south", "west", "up", "down")):
    e = {"name": name, "from": [round(v, 4) for v in frm], "to": [round(v, 4) for v in to],
         "faces": {f: {"texture": "#skin", "uv": [0, 0, 1, 1]} for f in faces}}
    e["rotationOrigin"] = [round(v, 4) for v in (origin or frm)]
    for ax, v in zip("XYZ", rot):
        if v:
            e["rotation" + ax] = v
    return e


def _abs_to_rel(e, parent_from):
    """Turns an element authored in absolute (unrotated) coordinates into its parent's frame (relative to the parent's from)."""
    own = list(e["from"])
    for k in ("from", "to", "rotationOrigin"):
        e[k] = [round(e[k][i] - parent_from[i], 4) for i in range(3)]
    for c in e.get("children", []):
        _abs_to_rel(c, own)


def _spec(species, age):
    p = copy.deepcopy(SPEC[species])
    if age == "baby":
        b = BABY
        bh = BABY_HEAD.get(species, b["head"])
        for k in ("head", "nose"):
            p[k] = tuple(v * bh for v in p[k])
        p["jaw"] = tuple(v * bh * b["muzzle"] * 0.94 for v in p["jaw"])
        p["muzzle"] = tuple(v * bh * b["muzzle"] for v in p["muzzle"])
        p["neck"] = (p["neck"][0] * 0.85, p["neck"][1] * 1.05, p["neck"][2] * 1.05)
        # kit ears low rounded lobes, never pegs (batch 6): wider, not taller; the kit's wedge rounder (the crown longer and less
        # inset, the cheeks a little less out)
        p["ear"] = (p["ear"][0] * b["ear"], p["ear"][1] * 0.85, p["ear"][2] * b["ear"])
        i_, c_, x0_, co_, cx_, chh_ = p["wedge"]
        p["wedge"] = (i_ * 0.8, c_, 0.2, co_ * 0.8, cx_, chh_)
        p["chest"] = (p["chest"][0] * b["trunk"], p["chest"][1] * b["depth"], p["chest"][2] * b["depth"])
        p["abd"] = (p["abd"][0] * b["trunk"], p["abd"][1] * b["depth"], p["abd"][2] * b["depth"])
        p["chest_y"] = p["chest_y"] * b["leg"]
        p["tail"] = [(l * b["tail"], h * 0.84, w * 0.84, r) for l, h, w, r in p["tail"]]
        p["arch"] = p["arch"] * 0.5
        p["body_rz"] = p.get("body_rz", 0) * 0.5
    return p


def _rig(p):
    """The element tree in absolute coordinates (rotations as rest-pose values, applied after)."""
    cl, ch, cw = p["chest"]
    cy = p["chest_y"]
    cx0 = 4.0                                     # the chest's front (the fox's body starts at x 4)
    # The trunk's cross-section reads round, not as a brick (defect checklists 1 and 10): as vanilla's bear and wolf, each trunk
    # segment is a wide lower box with a narrower cap riding on it (inset a sixth of the width each side, a third of the height),
    # the silhouette's height unchanged. The cap is the segment's child, so it tilts and moves with it.
    def cap(h):
        return max(0.5, round(h / 3 * 2) / 2)          # a third of the height, whole texels
    al, ah, aw = p["abd"]
    caps = p.get("caps", True)
    rb = cap(min(ch, ah)) if caps else 0.0        # one cap height and half width for both segments
    # (batch 6: the lower box read as a flank slab) the lower box at most 0.45 proud of the cap a side, so its ledge is one texel
    cz = max(min(cw, aw) / 3, min(cw, aw) / 2 - 0.45)
    brz = p.get("body_rz", 0)        # (round 2) the chest tilted about its middle: + lowers the front (hips high, a back arched over the loin)
    body = _box("body", (cx0, cy, ZC - cw / 2), (cx0 + cl, cy + ch - rb, ZC + cw / 2), origin=(cx0 + cl / 2, cy + ch / 2, ZC),
                rot=(0, 0, brz))
    body_r = _box("back ridge", (cx0 + 0.15, cy + ch - rb - 0.1, ZC - cz), (cx0 + cl + 0.06, cy + ch, ZC + cz),
                  faces=("north", "south", "up", "west", "east"))
    # ---- abdomen: from inside the chest's back, a hair narrower and lower on top (no coplanar faces), tipped rump-up about its
    # front top edge, so the back line runs on from the chest's without a step (defect checklist 1)
    ax0 = cx0 + cl - p["abd_ov"]
    ay = cy + ch - ah - 0.06 + p.get("abd_rise", 0)   # (round 2) a loin standing above the shoulders
    ra = rb
    abd = _box("abdomen", (ax0, ay, ZC - aw / 2), (ax0 + al, ay + ah - ra, ZC + aw / 2), origin=(ax0 + p["abd_ov"], ay + ah - ra, ZC),
               rot=(0, 0, p["arch"]), faces=("east", "north", "south", "up", "down"))
    # the abdomen's cap starts at the pivot, where the chest's ends (the chest's reaching 0.06 into it, a hair wider, so no two
    # faces share a plane), and stands 0.06 taller (the abdomen box sits 0.06 lower) so the two caps' tops meet flush
    abd_r = _box("rump ridge", (ax0 + p["abd_ov"] + 0.03, ay + ah - ra - 0.1, ZC - cz + 0.03), (ax0 + al - 0.15, ay + ah + 0.06, ZC + cz - 0.03),
                 faces=("north", "south", "up", "east", "west"))
    # ---- neck: from inside the chest's front, near the top; raised by neck_rz about its root
    nl, nh, nw = p["neck"]
    nx1 = cx0 + 0.7
    ny0 = cy + ch - nh - 0.12
    neck = _box("neck", (nx1 - nl, ny0, ZC - nw / 2), (nx1, ny0 + nh, ZC + nw / 2), origin=(nx1 - 0.3, ny0 + nh / 2, ZC),
                rot=(0, 0, p["neck_rz"] - brz), faces=("down", "north", "south", "up", "west"))
    # ---- head on the neck's front, its back sunk into the neck; levelled by head_rz
    hl, hh, hw = p["head"]
    inset, crown_h, crown_x0, cheek_out, cheek_x0, cheek_h = p["wedge"]
    hx1 = nx1 - nl + 0.45
    hy0 = ny0 + nh / 2 - hh * 0.48
    hb = hh - crown_h                              # the head box under the crown (make_rodents_shape._wedge adds the crown and cheeks)
    head = _box("head", (hx1 - hl, hy0, ZC - hw / 2), (hx1, hy0 + hb, ZC + hw / 2), origin=(hx1 - 0.3, hy0 + hh / 2, ZC),
                rot=(0, 0, p["head_rz"]))
    ml, mh, mw = p["muzzle"]
    mw = max(mw, hw - 1.0)                         # (batch 8) at most a texel narrower than the head each side (kits too)
    hx0 = hx1 - hl
    # (batch 6, methodology review 4: a wedge, not a cube) the muzzle's top a voxel under the forehead (the head box's front top),
    # less on the small heads, so the face steps down crown > brow > muzzle
    # (batch 8: a voxel's step read as a snout plug) the muzzle's top at most a texel under the brow
    my1 = hy0 + hb - min(0.5, 0.45 * hb)
    my0 = my1 - mh
    mouth = _box("mouth", (hx0 - ml, my0, ZC - mw / 2), (hx0 + 0.15, my1, ZC + mw / 2),
                 origin=(hx0, my0 + mh / 2, ZC), faces=("down", "north", "south", "up", "west"))
    jl, jh, jw = p["jaw"]
    jaw = _box("jaw", (hx0 - ml + 0.12, my0 - jh + 0.08, ZC - jw / 2), (hx0 - ml + 0.12 + jl, my0 + 0.08, ZC + jw / 2),
               origin=(hx0 - ml + 0.12 + jl, my0, ZC), faces=("down", "north", "south", "west", "up"))
    sl, sh_, sw = p["nose"]
    nose = _box("nose", (hx0 - ml - 0.12, my0 + mh - sh_ + 0.07, ZC - sw / 2), (hx0 - ml + sl - 0.12, my0 + mh + 0.07, ZC + sw / 2),
                origin=(hx0 - ml, my0 + mh, ZC))
    mouth["children"] = [jaw, nose]
    # ears: low, wide and rounded (batch 6: ear/head ratios from front photos), straddling the crown's side edges over its back
    # half, their base sunk into the crown so only a low lobe stands above it; tipped outward a little
    ex, ey, ez = p["ear"]
    ears = []
    for side, n in ((1, "L ear"), (-1, "R ear")):
        z0 = ZC + side * (hw / 2 - inset)
        zs = sorted((z0 - ez / 2, z0 + ez / 2))
        ex0 = hx1 - 0.25 - ex
        eb = hy0 + hb + crown_h * 0.45
        ears.append(_box(n, (ex0, eb, zs[0]), (ex0 + ex, eb + ey, zs[1]),
                         origin=(ex0 + ex / 2, eb, z0), rot=(side * p["ear_rx"], 0, p["ear_rz"])))
    head["children"] = [mouth] + ears
    neck["children"] = [head]
    # ---- tail: from the abdomen's back top, three segments, each starting inside the one before
    tails = []
    tx = ax0 + al - 0.35
    t0l, t0h, t0w, t0r = p["tail"][0]
    tyc = ay + ah - t0h / 2 - 0.25
    names = ["tail", "tail end", "tail tip"]
    prev = None
    x = tx
    for i, (l, h, w, r) in enumerate(p["tail"]):
        e = _box(names[i], (x, tyc - h / 2, ZC - w / 2), (x + l, tyc + h / 2, ZC + w / 2), origin=(x, tyc, ZC), rot=(0, 0, r - (brz if i == 0 else 0)),
                 faces=("north", "east", "south", "up", "down") if i == 0 else ("north", "east", "south", "west", "up", "down"))
        if prev is not None:
            prev["children"] = [e]
        else:
            tails.append(e)
        prev = e
        x = x + l - min(0.3, l * 0.2)
    # ---- legs: upper leg, foot to the ground, paw forward on the ground
    legs_f, legs_b = [], []
    fl, ft = p["fleg"]
    fx = cx0 + p.get("fx_off", 0.55)
    for side, n, fn, pn in ((1, "L front leg", "left front feet", "L front paw"), (-1, "R front leg", "right front feet", "R front paw")):
        zo = ZC + side * (cw / 2 - ft / 2 - 0.08)
        top = cy + min(1.0, ch * 0.45)
        up = _box(n, (fx, cy - fl * 0.45, zo - ft / 2), (fx + fl, top, zo + ft / 2), origin=(fx + fl / 2, top - 0.2, zo))
        fw, fd = p["ffoot"]
        foot = _box(fn, (fx + (fl - fw) / 2, 0.25, zo - fd / 2), (fx + (fl + fw) / 2, cy - fl * 0.45 + 0.2, zo + fd / 2),
                    origin=(fx + fl / 2, cy - fl * 0.45 + 0.1, zo))
        pl, ph, pw = p["fpaw"]
        pz = zo + side * max(0.0, (pw - ft) / 2 + 0.03)
        paw = _box(pn, (fx + (fl + fw) / 2 - pl, 0.0, pz - pw / 2), (fx + (fl + fw) / 2 + 0.05, ph, pz + pw / 2))
        foot["children"] = [paw]
        up["children"] = [foot]
        legs_f.append(up)
    hl_, ht = p["hleg"]
    bx = ax0 + al - p.get("hind_end", 1.0) - hl_
    for side, n, fn, pn in ((1, "L back leg", "L back feet", "L back paw"), (-1, "R back leg", "R back feet", "R back paw")):
        zo = ZC + side * (aw / 2 - ht / 2 - 0.06)
        top = min(ay + ah * 0.72, ay + ah - ra - 0.2)
        bot = ay - 0.15
        up = _box(n, (bx, bot, zo - ht / 2), (bx + hl_, top, zo + ht / 2), origin=(bx + hl_ / 2, top - 0.3, zo))
        fw, fd = p["hfoot"]
        foot = _box(fn, (bx + hl_ - fw - 0.1, 0.25, zo - fd / 2), (bx + hl_ - 0.1, bot + 0.3, zo + fd / 2),
                    origin=(bx + hl_ - fw / 2 - 0.1, bot + 0.2, zo))
        pl, ph, pw = p["hpaw"]
        pz = zo + side * max(0.0, (pw - ht) / 2 + 0.03)
        paw = _box(pn, (bx + hl_ - 0.05 - pl, 0.0, pz - pw / 2), (bx + hl_ - 0.05, ph, pz + pw / 2))
        foot["children"] = [paw]
        up["children"] = [foot]
        legs_b.append(up)
    abd["children"] = ([abd_r] if caps else []) + tails + legs_b
    body["children"] = ([body_r] if caps else []) + [neck, abd] + legs_f
    return body


def _low_of(s, names):
    return min(p[1] for n, pts, _, _ in boxes(s) if n in names for p in pts)


def _ground(s):
    """Counter-rotates the back legs against the abdomen's arch, then stretches or shortens every foot so its paw meets y 0."""
    ab = find(s, "abdomen")
    bz = find(s, "body").get("rotationZ", 0)
    for n in ("L back leg", "R back leg"):
        find(s, n)["rotationZ"] = -ab.get("rotationZ", 0) - bz
    for n in ("L front leg", "R front leg"):         # (round 2) the tilted chest must not tilt the forelegs
        if bz:
            find(s, n)["rotationZ"] = -bz
    for _ in range(4):
        for foot, paw in (("left front feet", "L front paw"), ("right front feet", "R front paw"),
                          ("L back feet", "L back paw"), ("R back feet", "R back paw")):
            low = _low_of(s, {paw})
            if abs(low) < 0.005:
                continue
            f = find(s, foot)
            f["from"][1] = round(f["from"][1] - low, 4)
            for c in f.get("children", []):          # the paw is relative to the foot's from: keep it on the foot's bottom
                for k in ("from", "to", "rotationOrigin"):
                    c[k][1] = round(c[k][1], 4)
    return s


def _animations(s, p):
    """The fox's animations; every offset scaled by our leg length over the fox's (its chest stands 4 voxels up)."""
    fox = load_shape(FOX)
    k = p["chest_y"] / 4.0
    anims = copy.deepcopy(fox["animations"])
    for a in anims:
        for kf in a["keyframes"]:
            for n, v in kf["elements"].items():
                for key in ("offsetX", "offsetY", "offsetZ"):
                    if key in v:
                        v[key] = round(v[key] * k, 3)
    # the eat the fox's tasks ask for (vanilla's fox shape has none): the raccoon's, its front feet renamed onto the fox's, its
    # offsets scaled by our leg length over the raccoon's (its chest stands 2.6 up)
    rac = load_shape(VANILLA / "shapes/entity/animal/mammal/raccoon/common-male.json")
    eat = copy.deepcopy(next(a for a in rac["animations"] if a["code"] == "eat"))
    ren = {"L front feet": "left front feet", "R front feet": "right front feet"}
    kr = p["chest_y"] / 2.6
    for kf in eat["keyframes"]:
        kf["elements"] = {ren.get(n, n): v for n, v in kf["elements"].items()}
        for v in kf["elements"].values():
            for key in ("offsetX", "offsetY", "offsetZ"):
                if key in v:
                    v[key] = round(v[key] * kr, 3)
    anims.append(eat)
    s["animations"] = anims
    # the fox's sit, lie and sleep and the raccoon's eat put a long, short-legged body's rump or belly under the ground: lift the
    # body in every keyframe so the pose rests on it (a little sunk into the grass, as vanilla's fox's own poses are)
    rest = {"sit": -0.3, "eat": -0.3, "lie": -0.35, "sleep": -0.4}
    for _ in range(4):                              # the offset is in the body's own (tilted) frame: a few passes converge
        lows = anim_lows(s, step=5)
        for a in anims:
            if a["code"] in rest:
                d = round(rest[a["code"]] - lows[a["code"]][0], 3)
                for kf in a["keyframes"]:
                    b = kf["elements"].setdefault("body", {})
                    b["offsetY"] = round(b.get("offsetY", 0) + d, 3)
    # every key element sets a whole triplet or none: the engine's lerpKeyFrameElement reads X, Y and Z together with .Value, so a
    # lone offsetY throws "Nullable object must have a value" every tick (the lift above added offsetY to the raccoon eat's body
    # keys that had none; checklist item 9, shapecheck refuses it)
    for a in anims:
        for kf in a["keyframes"]:
            for v in kf["elements"].values():
                for base, dflt in (("offset", 0), ("rotation", 0), ("stretch", 1)):
                    keys = [base + ax for ax in "XYZ"]
                    if any(k in v for k in keys):
                        for k in keys:
                            v.setdefault(k, dflt)
    return s


def build(species, age="adult"):
    p = _spec(species, age)
    body = _rig(p)
    _abs_to_rel_tree(body)
    s = {"textureWidth": 32, "textureHeight": 32, "textureSizes": {}, "textures": {"skin": "game:entity/animal/mammal/fox/red-male"},
         "elements": [body]}
    # the wedge head (batch 6, methodology review 4): new-rodents' helper adds the crown (narrower by `inset` a side, over the back
    # of the head) and the cheek box (wider by `cheek_out` a side, over the back lower part) to the head box
    from make_rodents_shape import _wedge
    inset, crown_h, crown_x0, cheek_out, cheek_x0, cheek_h = p["wedge"]
    _wedge(s, inset, crown_h, crown_x0, cheek_out, cheek_x0, cheek_h)
    hd = find(s, "head")
    hl = hd["to"][0] - hd["from"][0]
    # (batch 8: the cheek box stood proud behind the eye as a separate block on every form) no cheek box: the cheek is painted
    # (a lighter zone behind and below the eye fading into the crown and neck); the wedge is the crown's inset and the muzzle
    hd["children"] = [c for c in hd["children"] if c["name"] != "cheek"]
    cr = find(s, "crown")
    cr["faces"].pop("down", None)            # sits on the head box: never seen
    # (batch 7, methodology review 5: a step meant as a taper is at most a texel high and inset on every side the camera sees) the
    # crown one texel (0.5) high, inset at the back too, so it reads as the top of one sloping surface, not a helmet
    cr["to"][0] = round(hl - 0.25, 4)
    _ground(s)
    _animations(s, p)
    reuv(s)
    return s


def _abs_to_rel_tree(root):
    for c in root.get("children", []):
        _abs_to_rel(c, root["from"])


def length_m(s):
    """Nose to tail tip of the rest pose, in blocks at size 1."""
    xs = [p[0] for n, pts, _, _ in boxes(s) for p in pts]
    return (max(xs) - min(xs)) / 16.0


def heights(s):
    """(shoulder, hip, top of head) above the ground in blocks, rest pose."""
    def top(names):
        return max(p[1] for n, pts, _, _ in boxes(s) if n in names for p in pts) / 16.0
    return top({"body"}), top({"abdomen"}), top({"head", "L ear", "R ear"})


def coplanar(s, tol=0.02):
    """Pairs of overlapping boxes (rest pose, world space) with a face in the same plane: they z-fight in game."""
    import numpy as np
    bx = [(n, np.array(p)) for n, p, _, _ in boxes(s)]
    out = []
    for i in range(len(bx)):
        for j in range(i + 1, len(bx)):
            (na, a), (nb, b) = bx[i], bx[j]
            lo_a, hi_a, lo_b, hi_b = a.min(0), a.max(0), b.min(0), b.max(0)
            if np.any(hi_a < lo_b - tol) or np.any(hi_b < lo_a - tol):
                continue
            for ax in range(3):
                for va in (lo_a[ax], hi_a[ax]):
                    for vb in (lo_b[ax], hi_b[ax]):
                        if abs(va - vb) < tol:
                            o = [k for k in range(3) if k != ax]
                            ov = all(min(hi_a[k], hi_b[k]) - max(lo_a[k], lo_b[k]) > 0.05 for k in o)
                            if ov:
                                out.append((na, nb, "xyz"[ax], round(float(va), 2)))
    return out


def anim_lows(s, step=3):
    """Per animation: (lowest, highest) of the model's lowest point over its frames, in voxels (0 = the ground). Standing and
    moving poses should keep it near 0 (a paw down), lying ones too (the belly down), never well under it."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import entityrender as er                       # importable helper (FAUNA-2026-12-14.md); never edited here
    import make_pinniped_preview as pp              # (entityrender's own pose sampler)
    out = {}
    for a in s["animations"]:
        n = int(a.get("quantityframes", 30))
        lows = []
        for fr in range(0, n, step):
            qs = er.quads2(s, pp.pose_at(a, fr))
            lows.append(min(p[1] for q in qs for p in q[1]))
        out[a["code"]] = (round(min(lows), 2), round(max(lows), 2))
    return out


if __name__ == "__main__":
    for sp in SPEC:
        for a in ("adult", "baby"):
            sh = build(sp, a)
            n = sum(1 for e, _ in walk(sh["elements"]))
            print(sp, a, "tex", sh["textureWidth"], sh["textureHeight"], "boxes", n, "length %.3f" % length_m(sh),
                  "shoulder/hip/head %.3f %.3f %.3f" % heights(sh), "coplanar", coplanar(sh))
