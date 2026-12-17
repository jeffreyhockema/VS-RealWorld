"""Pronghorn (Antilocapra americana) shapes, derived from vanilla's Thomson's gazelle rig (gazelle/thomson/thomson-male and
-baby): the nearest vanilla animal in build and gait, so every gazelle animation (walk, run, idle, sit, sleep, eat, hurt, die,
swim) drives the pronghorn. Re-proportioned toward the real animal (reference/photos/graphics/pronghorn/photos/, sources.txt):

    real buck (CMR photo, side on), as fractions of the withers' height (WH):  chest 0.48, legs (elbow to ground) 0.52,
    body (point of shoulder to buttock) 0.95, head 0.35; vanilla gazelle: chest 0.43, legs 0.57, body 0.96, head 0.49

- trunk deeper (chest 8.2 of WH 17.3) and wider (6.8, the gazelle 6.0): the pronghorn is the stockier animal;
- the barrel a little longer behind, the hind legs carried back with it;
- a thicker neck (4.2 / 3.6 wide, the gazelle 3.0 / 2.6), a little shorter;
- a bigger, wider head (4.0 wide, 4.4 deep), a deeper muzzle, longer ears;
- the buck's horns: a black blade rising nearly straight above the eye, a forward prong at mid height, the tip hooked back
  and in (about 30 cm at the buck's size); the doe's: two short nubs;
- a short tail;
- the rump flare: two white rosette plates hidden inside the rump that the Run animation pushes out and spreads (the
  pronghorn raises its white rump hair when it flees).

    make_pronghorn_shape.adult(male=True) / adult(male=False) / baby()  -> shape dict (gazelle uv still on the faces;
    make_pronghorn.py relayouts and paints)
"""
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vsjson  # noqa: E402
from texlib import VANILLA  # noqa: E402

GAZ = Path(VANILLA) / "shapes" / "entity" / "animal" / "mammal" / "hooved" / "gazelle" / "thomson"


def walk(els):
    for e in els:
        yield e
        yield from walk(e.get("children") or [])


def index(shape):
    return {e["name"]: e for e in walk(shape["elements"])}


def parent_of(shape, name):
    for e in walk(shape["elements"]):
        for c in e.get("children") or []:
            if c["name"] == name:
                return e
    return None


def add(v, d):
    return [round(v[i] + d[i], 4) for i in range(3)]


def move(e, d):
    """Moves an element and its subtree by d (its parent's frame)."""
    e["from"], e["to"] = add(e["from"], d), add(e["to"], d)
    if "rotationOrigin" in e:
        e["rotationOrigin"] = add(e["rotationOrigin"], d)


def rebox(e, frm, to):
    """New box for e; its children keep their place in the world (they are relative to e's from)."""
    d = [e["from"][i] - frm[i] for i in range(3)]
    for c in e.get("children") or []:
        move(c, d)
    e["from"], e["to"] = [round(x, 4) for x in frm], [round(x, 4) for x in to]


def box(name, frm, to, origin=None, rot=(0, 0, 0), faces="nsewud", children=None):
    """A new element; faces off where not in `faces` (n s e w u d)."""
    names = {"n": "north", "s": "south", "e": "east", "w": "west", "u": "up", "d": "down"}
    e = {"name": name, "from": list(frm), "to": list(to), "rotationOrigin": list(origin if origin is not None else frm),
         "faces": {v: ({"texture": "#skin", "uv": [0, 0, 1, 1]} if k in faces else {"texture": "#skin", "uv": [0, 0, 1, 1], "enabled": False})
                   for k, v in names.items()}}
    for k, a in zip(("rotationX", "rotationY", "rotationZ"), rot):
        if a:
            e[k] = a
    if children:
        e["children"] = children
    return e


def remove(shape, name):
    p = parent_of(shape, name)
    lst = p["children"] if p else shape["elements"]
    lst[:] = [c for c in lst if c["name"] != name]


def clean_animations(shape):
    """Drops keyframe entries of elements that no longer exist."""
    names = set(index(shape))
    for a in shape.get("animations", []):
        for k in a["keyframes"]:
            k["elements"] = {n: v for n, v in k["elements"].items() if n in names}


# ---------------------------------------------------------------------------------------------------------------- adult

def _horns_buck(head_w):
    """The buck's horns in the head's frame (x forward -, y up, z across; the head is head_w wide, its crown at y 4.4). Each
    side three thin boxes and a prong, one texel across (0.5), so the horn reads as a line, not a lump (round 2: r1's blade
    1.3 deep and 0.8 thick read as a black lump in game): a base blade 1.0 front to back standing over the eye, leaning a
    little back and out; a short prong out of its front a third of the way up, pointing forward and up; the upper horn leaning
    back and in; the tip hooked back and inward. 4.5 voxels over the crown (about 25 cm at the buck's 0.88)."""
    out = []
    mid = head_w / 2
    for side, s in (("L", 1), ("R", -1)):
        z0 = mid + s * 1.25 - 0.25                # the horn's centre 1.25 from the midline, over the eye
        tip = box(f"{side} horn tip", [0.0, 2.2, 0.0], [0.5, 3.2, 0.5], origin=[0.25, 2.3, 0.25], rot=(-s * 18, 0, -50), faces="nsewu")
        # round 6: the base 0.6 deeper, down into the skull (the wedge head's skull top is 0.8 under the old crown), its
        # children 0.6 up in its frame so they keep their height; and 0.7 further back, behind the eye (offline, the
        # base's foot hid the eye from a camera a little above it)
        upper = box(f"{side} horn upper", [0.25, 2.6, 0.0], [0.75, 5.0, 0.5], origin=[0.5, 2.6, 0.25], rot=(-s * 3, 0, -8),
                    faces="nsewu", children=[tip])
        prong = box(f"{side} horn prong", [-1.0, 2.35, 0.0], [0.25, 2.85, 0.5], origin=[0.25, 2.6, 0.25], rot=(0, 0, -35),
                    faces="nsewud")
        base = box(f"{side} horn base", [2.2, 3.3, z0], [3.2, 6.6, z0 + 0.5], origin=[2.7, 3.3, z0 + 0.25], rot=(s * 6, 0, -6),
                   faces="nsewu", children=[prong, upper])
        out.append(base)
    return out


def _horns_doe(head_w):
    out = []
    for side, s in (("L", 1), ("R", -1)):
        z0 = head_w / 2 + s * 0.75 - 0.25        # round 6: on the narrower crown
        # round 7: the foot down into the 0.5 crown (top 4.1)
        out.append(box(f"{side} horn nub", [1.9, 3.9, z0], [2.4, 5.45, z0 + 0.5], origin=[2.15, 3.9, z0 + 0.25], rot=(s * 6, 0, -8),
                       faces="nsewu"))
    return out


SHOULDER_SINK = 0.35   # the shoulder slabs into the chest (round 5)
SHOULDER_DROP = 1.0    # round 6: the shoulder slab's top under the chest's top, so no lit ledge or side shows over it
NECK_FWD = 17          # degrees the neck leans further forward (round 5)


def HEADDIM(hd):
    return tuple(hd["to"][i] - hd["from"][i] for i in range(3))


def _wedge(hd, frame, dims, crown, eyes, crown_faces):
    """Round 6 (coordinator on run 22835, methodology review 4's shared fault; after new-rodents' _wedge): the head a wedge, not
    a cube with a box muzzle. On the (already narrowed and lowered) head box: a crown cap narrower than the skull over its back
    part, between the horn bases, and an eye bulge each side, high on the skull, standing out past the skull's side; so the head
    is widest at the eyes and narrows to the crown above and the muzzle in front. `frame(b0, b1, u0, u1, z0, z1)` turns head
    coordinates (b back from the face, u up from the jaw line, z across) into the head box's own frame (the fawn's head box lies
    rotated in the gazelle's rig); dims = (length, height, width) in head coordinates. crown = (b0, inset, height, back
    inset): round 7 (coordinator on run 45692, brief rule 1: r6's 0.8 crown flush at the back read as a cap or helmet) one
    texel high and inset on every side;
    eyes = (b0, b1, u0, u1, out)."""
    hl, hh, hw = dims
    b0, inset, ch, bk = crown
    f, t = frame(b0, hl - bk, hh, hh + ch, inset, hw - inset)
    kids = [box("crown", f, t, faces=crown_faces)]
    e0, e1, u0, u1, out = eyes
    for side, z0, z1, fc in (("L", hw, hw + out, "eswud"), ("R", -out, 0.0, "enwud")):
        f, t = frame(e0, e1, u0, u1, z0, z1)
        kids.append(box(f"{side} eye bulge", f, t, faces=fc))
    hd.setdefault("children", []).extend(kids)


def adult(male=True):
    s = vsjson.load(GAZ / "thomson-male.json")
    E = index(s)

    # ---- trunk: deeper and wider chest; barrel as wide, a little deeper and 0.6 longer behind
    rebox(E["Body"], [0.6, 9.0, 4.6], [9.2, 17.2, 11.4])
    ab = E["abdomen"]
    # round 2: top 8.2 (flush with the chest's top at the join; r1's 8.0 left a step on the back in game) and 6.68 wide,
    # 0.06 inside the chest's sides (r1's 6.4 left a step on the flank)
    rebox(ab, [ab["from"][0], 0.5, 0.06], [ab["to"][0] + 0.6, 8.2, 6.74])
    for n in ("L back Thigh", "R back Thigh"):
        move(E[n], [0.45, 0, 0.3 if n.startswith("L") else -0.3])
    # the shoulder slabs: outer face 0.2 proud of the wider chest (the gazelle's stood 0.9 out: a plate on the side)
    for n in ("L front Thigh", "R front Thigh"):
        move(E[n], [0, 0, -0.32 if n.startswith("L") else 0.32])
    # the barrel's front end lies inside the chest: no end face there
    ab["faces"]["west"]["enabled"] = False

    # ---- cross-section (fauna checklist 1 and 10): narrow and deep, as the pronghorn is (width 0.66 of depth; r2's 6.8 wide
    # by 8.2 deep read as a brick head-on). Chest and barrel each a wider lower box under a top cap inset 0.9 a side (about
    # 1/6) riding the same segment, the cap's top the back line, both flush at the join. Round 6 (coordinator on run 22835:
    # the shoulder read as a block before the trunk, a vertical seam and a lit top edge): r3-r5's narrower "chest front" box
    # (0.6 in from the chest's sides, 1.2 long) and its "chest cap" are merged back into the chest, which runs to the front
    # again; the shoulder is painted on its side (make_pronghorn.py)
    bd = E["Body"]
    CAP_H, INSET, NARROW = 2.0, 0.9, 0.7
    rebox(bd, [bd["from"][0], bd["from"][1], bd["from"][2] + NARROW], [bd["to"][0], bd["to"][1] - CAP_H, bd["to"][2] - NARROW])
    bs = [bd["to"][i] - bd["from"][i] for i in range(3)]
    bd.setdefault("children", []).append(box("back cap", [0.6, bs[1], INSET], [bs[0], bs[1] + CAP_H, bs[2] - INSET], faces="nswu"))
    rebox(ab, [ab["from"][0], ab["from"][1], ab["from"][2] + NARROW], [ab["to"][0], ab["to"][1] - CAP_H, ab["to"][2] - NARROW])
    as_ = [ab["to"][i] - ab["from"][i] for i in range(3)]
    ab.setdefault("children", []).append(box("rump cap", [0, as_[1], INSET], [as_[0], as_[1] + CAP_H, as_[2] - INSET],
                                             faces="nseu"))
    # the chest's rear end lies inside the barrel: no end face (round 4b: the barrel being 0.06 narrower, the chest's end face
    # showed as a thin lit line down the flank at the join, the "seam")
    bd["faces"]["east"]["enabled"] = False
    # the legs in with the narrower trunk; the hind slabs' outer faces 0.2 proud of it, the shoulder slabs sunk 0.35 more so
    # they sit inside the chest and the foreleg comes out under it (round 5, coordinator on run 50763: the upper foreleg box
    # read as a separate slab on the chest with lit edges, side and three-quarter)
    for n in ("L front Thigh", "R front Thigh", "L back Thigh", "R back Thigh"):
        sink = SHOULDER_SINK if "front" in n else 0.0
        move(E[n], [0, 0, -(NARROW + sink) if n.startswith("L") else NARROW + sink])
    # round 6 (coordinator on run 22835: the shoulder still read as a block before the trunk, a seam down its back and a lit
    # top): the slab's top SHOULDER_DROP lower (the pivot stays), under the chest's top, so the slab sits wholly inside the
    # chest and the shoulder is painted on the chest's side (make_pronghorn.py)
    for n in ("L front Thigh", "R front Thigh"):
        E[n]["to"][1] = round(E[n]["to"][1] - SHOULDER_DROP, 4)

    # ---- tail: shorter, from the barrel's new end
    # round 7 (coordinator on run 45692: the white tail stood out behind the haunch as a separate plate, rear three-quarter):
    # 0.7 further in, its end within 0.25 (half a texel) of the rump's back face
    move(E["tail"], [-0.1, 0, 0])
    tl = E["tail-end"]
    rebox(tl, [tl["from"][0], -1.6, tl["from"][2]], tl["to"])

    # ---- neck: thicker (4.0 at the shoulder, 3.4 at the throat), the upper neck 0.8 longer and the whole neck 5 degrees more
    # upright (the buck carries his head high: CMR photo); the head rides up with it
    nk = E["neck"]
    # centred on the chest (round 6: r2-r5 set 1.4..5.4, centred on the chest before it was narrowed, so the neck and head
    # sat 0.7 to the left)
    zc = bs[2] / 2
    # round 6: 4.6 wide at the base (r5 4.0), 0.4 a side inside the chest, so no strip of the chest's front shows beside it
    rebox(nk, [nk["from"][0] - 0.4, nk["from"][1], zc - 2.3], [nk["to"][0], nk["to"][1], zc + 2.3])
    # round 5: then 17 degrees forward (coordinator on run 50763: straight up, the head sat like a periscope; a pronghorn's
    # neck is upright, not vertical) and the head back by as much, so it keeps its carriage and rides further forward
    nk["rotationZ"] = nk.get("rotationZ", 0) - 5 + NECK_FWD
    n2 = E["neck2"]
    # (round 6: 3.2 wide, 0.1 a side inside the wedge head's 3.4 skull: flush, their sides z-fought under the jaw)
    nkc = (nk["to"][2] - nk["from"][2]) / 2
    rebox(n2, [n2["from"][0] - 0.3, n2["from"][1], nkc - 1.6], [n2["to"][0], n2["to"][1] + 0.8, nkc + 1.6])
    move(E["head"], [0, 0.8, 0])
    E["head"]["rotationZ"] = E["head"].get("rotationZ", 0) + 5 - NECK_FWD

    # ---- the short erect mane on the nape (fauna checklist 6: a shape, not a painted stripe), 0.6 proud, 0.8 wide
    for e, y0, y1 in ((nk, 1.0, 4.8), (n2, 0.8, 7.2)):
        d = [e["to"][i] - e["from"][i] for i in range(3)]
        e.setdefault("children", []).append(box(f"mane {e['name']}", [d[0] - 0.05, y0, d[2] / 2 - 0.4], [d[0] + 0.6, y1, d[2] / 2 + 0.4],
                                                faces="nsewu" if e is n2 else "nsewud"))

    # ---- head (round 6, the wedge): the skull 3.4 wide (the neck's width) and its top 0.8 lower, under a crown 2.2 wide over
    # its back three quarters between the horn bases, an eye bulge each side 0.4 out (4.2 across the eyes); the muzzle 2.2
    # wide and set 0.8 lower, its top a voxel under the forehead, the nose 1.4 wide. Round 2-5's cube (4.0 x 4.4) with a
    # square box muzzle read as a llama in three-quarter front (run 22835)
    hd = E["head"]
    hw = 3.4
    zc = (n2["to"][2] - n2["from"][2]) / 2
    mu = E["mouth up"]
    MW = 2.2
    rebox(hd, [hd["from"][0] - 0.2, hd["from"][1] - 0.2, zc - hw / 2], [hd["to"][0], hd["to"][1] - 0.6, zc + hw / 2])
    rebox(mu, [mu["from"][0], mu["from"][1], hw / 2 - MW / 2], [mu["to"][0], mu["to"][1], hw / 2 + MW / 2])
    # the gazelle's long face is 0.49 of the withers' height, the pronghorn's about 0.35: the muzzle 1.0 shorter (moved back
    # whole, nose and jaw with it, and cut at its back end inside the cranium); and 0.8 lower
    move(mu, [1.0, -0.8, 0])
    mu["to"][0] -= 1.0
    for n, w in (("nose bridge", 1.6), ("jaw", 1.8), ("nose", 1.4)):
        e = E[n]
        c = MW / 2
        rebox(e, [e["from"][0], e["from"][1], c - w / 2], [e["to"][0], e["to"][1], c + w / 2])
    nl = E["noseline"]
    move(nl, [0, 0, 0.7 - (nl["from"][2] + nl["to"][2]) / 2])
    # ears in with the narrower skull (0.3 a side) and 0.4 longer
    for n, s_ in (("L ear", 1), ("R ear", -1)):
        e = E[n]
        move(e, [0, 0, -0.05 * s_])
        if s_ > 0:
            e["to"][2] += 0.4
        else:
            e["from"][2] -= 0.4
    hl, hh, _ = HEADDIM(hd)
    _wedge(hd, lambda b0, b1, u0, u1, z0, z1: ([b0, u0, z0], [b1, u1, z1]), (hl, hh, hw),
           crown=(1.2, 0.6, 0.5, 0.5), eyes=(0.9, 2.9, hh - 1.4, hh, 0.4), crown_faces="nsewu")

    # ---- horns
    remove(s, "HornAttachment")
    hd.setdefault("children", []).extend(_horns_buck(hw) if male else _horns_doe(hw))

    # ---- rump flare plates: hidden inside the rump at rest (the rump disc is painted on the haunch); Run pushes them 0.3 out
    # behind and spreads them across, a white disc round the tail. They stay under the back line (r1's plates stretched up
    # and stood 0.3 over the croup: a white box in game)
    L = ab["to"][0] - ab["from"][0]
    H = ab["to"][1] - ab["from"][1]
    W = ab["to"][2] - ab["from"][2]
    zc = W / 2
    plates = []
    for side, a, b in (("L", zc + 0.3, W - 0.6), ("R", 0.6, zc - 0.3)):
        plates.append(box(f"{side} rump flare", [L - 0.4, H * 0.32, a], [L - 0.1, H - 1.3, b],
                          origin=[L - 0.1, H * 0.55, (a + b) / 2], faces="nsewud"))
    ab.setdefault("children", []).extend(plates)
    for a in s["animations"]:
        if a["code"] == "run":
            k0 = a["keyframes"][0]["elements"]
            for side in ("L", "R"):
                k0[f"{side} rump flare"] = {"offsetX": 0.3, "offsetY": 0.0, "offsetZ": 0.0, "rotationX": 0.0, "rotationY": 0.0,
                                             "rotationZ": 0.0, "stretchX": 1.0, "stretchY": 1.0, "stretchZ": 1.15}
    clean_animations(s)
    s["textures"] = {"skin": "realworldassets:entity/animal/pronghorn/adult-" + ("male" if male else "female")}
    return s


# ---------------------------------------------------------------------------------------------------------------- fawn

def baby():
    s = vsjson.load(GAZ / "thomson-baby.json")
    E = index(s)
    # a little stockier body and a bigger head with the pronghorn fawn's long ears
    b = E["Body"]
    rebox(b, [b["from"][0], b["from"][1] - 0.3, b["from"][2] - 0.2], [b["to"][0], b["to"][1], b["to"][2] + 0.2])
    ab = E["abdomen"]
    # round 2: the barrel 0.06 inside the chest's sides (r1 left a 0.15 step on the flank in game)
    bwid = b["to"][2] - b["from"][2]
    rebox(ab, [ab["from"][0], ab["from"][1] - 0.1, 0.06], [ab["to"][0], ab["to"][1], bwid - 0.06])
    ab["faces"]["west"]["enabled"] = False
    # cross-section (fauna checklist 10): narrower than deep under a top cap inset 0.6 a side, as the adult
    CAP_H, INSET, NARROW = 1.2, 0.6, 0.5
    rebox(b, [b["from"][0], b["from"][1], b["from"][2] + NARROW], [b["to"][0], b["to"][1] - CAP_H, b["to"][2] - NARROW])
    bs = [b["to"][i] - b["from"][i] for i in range(3)]
    b.setdefault("children", []).append(box("back cap", [0, bs[1], INSET], [bs[0], bs[1] + CAP_H, bs[2] - INSET], faces="nswu"))
    b["faces"]["east"]["enabled"] = False
    rebox(ab, [ab["from"][0], ab["from"][1], ab["from"][2] + NARROW], [ab["to"][0], ab["to"][1] - CAP_H, ab["to"][2] - NARROW])
    as_ = [ab["to"][i] - ab["from"][i] for i in range(3)]
    ab.setdefault("children", []).append(box("rump cap", [0, as_[1], INSET], [as_[0], as_[1] + CAP_H, as_[2] - INSET], faces="nseu"))
    for n in ("L front Thigh", "R front Thigh", "L back Thigh", "R back Thigh"):
        move(E[n], [0, 0, -NARROW if n.startswith("L") else NARROW])
    # the head (round 6, the wedge, as the adult's): the fawn's head box lies rotated in the gazelle calf's rig, its x pointing
    # down (x 0 the crown) and its y back (y 0 the face). The muzzle first: 0.4 shorter (moved back whole and cut inside the
    # head), 0.4 lower, 1.2 wide (the gazelle calf's 1.6); then the skull 2.2 wide and 0.5 lower, under a crown 1.2 wide over
    # its back two thirds, and big eye bulges (1.6 x 1.3, 0.4 out) high on the skull. Round 5's head read as a uniform box
    hd = E["head"]
    hw0 = hd["to"][2] - hd["from"][2]
    mu = E["mouth-up"]
    rebox(mu, [mu["from"][0], mu["from"][1], hw0 / 2 - 0.6], [mu["to"][0], mu["to"][1], hw0 / 2 + 0.6])
    move(mu, [0.4, 0.4, 0])
    mu["to"][1] -= 0.4
    jw = E["jaw"]
    rebox(jw, [jw["from"][0], jw["from"][1], 0.1], [jw["to"][0], jw["to"][1], 1.1])
    nz = E["nose"]
    rebox(nz, [nz["from"][0], nz["from"][1], 0.3], [nz["to"][0], nz["to"][1], 0.9])
    HW, DROP = 2.2, 0.5
    rebox(hd, [hd["from"][0] + DROP, hd["from"][1], hd["from"][2] + (hw0 - HW) / 2], [hd["to"][0], hd["to"][1], hd["to"][2] - (hw0 - HW) / 2])
    hx, hy, _ = HEADDIM(hd)            # hx: the height (down), hy: the length (back)
    for n, s_ in (("L ear", 1), ("R ear", -1)):
        e = E[n]
        move(e, [0, 0, -0.15 * s_])
        e["from"][0] -= 0.5   # longer ear (the ear lies along x here): bigger for the head, as a fawn's
        if s_ > 0:
            e["to"][2] += 0.3
        else:
            e["from"][2] -= 0.3
    _wedge(hd, lambda b0, b1, u0, u1, z0, z1: ([hx - u1, b0, z0], [hx - u0, b1, z1]), (hy, hx, HW),
           crown=(0.9, 0.5, 0.5, 0.4), eyes=(0.3, 1.9, hx - 1.3, hx, 0.4), crown_faces="nswud")
    tl = E["tail-end"]
    rebox(tl, [tl["from"][0], tl["from"][1], tl["from"][2]], [tl["to"][0] - 0.5, tl["to"][1], tl["to"][2]])
    clean_animations(s)
    s["textures"] = {"skin": "realworldassets:entity/animal/pronghorn/baby"}
    return s


if __name__ == "__main__":
    import json
    for nm, sh in (("adult-male", adult(True)), ("adult-female", adult(False)), ("baby", baby())):
        print(nm, len(list(walk(sh["elements"]))), "elements")
