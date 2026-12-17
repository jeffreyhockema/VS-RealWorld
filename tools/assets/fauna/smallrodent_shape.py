"""Marmot and pika shapes: vanilla's raccoon and raccoon kit re-proportioned (element names kept, so the raccoon's animations drive
them; the hare's dig and longdig are added as the raccoon's eat and gather).

    marmot_adult()  stout, short-legged, small round ears, a short bushy tail held low (hoary and yellow-bellied marmots, 4-5 kg)
    marmot_baby()   the raccoon kit with the same changes, the head carried up
    pika_adult()    the raccoon kit as a round egg: big round head on no visible neck, round pale-rimmed ears, no tail, short legs
    pika_baby()     the same with a slightly bigger head and ears
The entity's client size does the rest of the scaling. The old hare-based shapes stay as _marmot_hare_adult, _pika_hare_adult,
_pika_hare_baby (and _base, _ears, _rodent_legs, _low for other rodents built on the hare).
"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_coyote_cougar_lib import *  # noqa: E402,F401,F403

HARE = VANILLA / "shapes/entity/animal/mammal/hare"
RACCOON = VANILLA / "shapes/entity/animal/mammal/raccoon"


def _base(name):
    s = load_shape(HARE / name)
    s["textures"] = {"skin": "game:entity/animal/mammal/hare/european-male1" if name != "baby.json" else "game:entity/animal/mammal/hare/european-baby"}
    return s


def _ears(s, ysc, xsc, zsc):
    """Short rounded ears set upright: the hare's lie back and out at 50 degrees, which on a short ear reads as a wing."""
    for n, side in (("L ear", 1), ("R ear", -1)):
        scale_element(s, n, sx=xsc, sy=ysc, sz=zsc)
        set_rot(s, n, rx=14 * side, rz=-22)


def _low(s):
    return min(min(pt[1] for pt in pts) for n, pts, _, _ in boxes(s))


def _rodent_legs(s, abdomen_rz, back_k, front_k, foot_w):
    """Not a hare: the hare's hindquarters are hunched 29 degrees and stand on 4-unit hind feet laid flat forward, which read as a
    hare at any size. Level the rump a little, cut the hind feet to a rodent's (and the front ones), make them a bit stouter, then
    lower the model so the lowest point stays where the hare's is (its hitbox and the ground contact unchanged)."""
    low = _low(s)
    set_rot(s, "abdomen", rz=abdomen_rz)
    for n in ("L back feet", "R back feet"):
        scale_element(s, n, sx=foot_w, sy=back_k, sz=foot_w)
    for n in ("left front feet", "right front feet"):
        scale_element(s, n, sx=foot_w, sy=front_k, sz=foot_w)
    d = low - _low(s)
    root = s["elements"][0]
    for k in ("from", "to", "rotationOrigin"):
        root[k][1] = round(root[k][1] + d, 4)


def _raccoon(name):
    """Vanilla's raccoon (a low plantigrade body, a two-part bushy tail, an upright sit on the haunches: a marmot's build and its
    sentinel pose, where the hare's long hind feet and crouch read as a hare at any size). The texture key becomes #skin (the
    entity's), the cheek-ruff planes lose their faces (a marmot's cheeks are round, not tufted; the elements stay for the
    animations), the neck is closed at both ends, and the hare's dig and longdig (the entity's idle tasks) are the raccoon's eat and gather."""
    s = rename_texture(load_shape(RACCOON / name))
    for n in ("L cheek", "R cheek"):
        find(s, n)["faces"] = {}
    # the neck gets its two end faces (vanilla leaves them off, buried in the chest and head; our necks carry the head higher,
    # and the open rear end showed the inside of the neck as pale shards over the shoulders)
    nf = find(s, "neck")["faces"]
    for f in ("east", "west"):
        nf.setdefault(f, {"texture": "#skin", "uv": [0, 0, 1, 1]})
    an = s.get("animations", [])
    for new, old in (("dig", "eat"), ("longdig", "gather")):
        if not any(a["code"] == new for a in an):
            a = copy.deepcopy(next(a for a in an if a["code"] == old))
            a["code"], a["name"] = new, new
            an.append(a)
    return s


def _cap(s, parent, name, side=1 / 6, hf=0.24, inset_x=0.3):
    """Vanilla's torso build (bear, wolf; the fauna checklist's "brick cross-sections"): the box's top comes down by hf of its
    height and a narrower cap takes its place, inset `side` of the width on each side and inset_x at the ends, riding the same
    segment as a child (so it moves with it). The cross-section reads as a loaf, not a brick, and the profile keeps its height."""
    e = find(s, parent)
    sx, sy, sz = (e["to"][i] - e["from"][i] for i in range(3))
    h = sy * hf
    e["to"][1] = round(e["to"][1] - h, 4)
    o = e.get("rotationOrigin") or e["from"]
    c = {"name": name, "from": [round(inset_x, 4), round(sy - h, 4), round(sz * side, 4)],
         "to": [round(sx - inset_x, 4), round(sy, 4), round(sz * (1 - side), 4)],
         "rotationOrigin": [round(o[i] - e["from"][i], 4) for i in range(3)],
         "faces": {f: {"texture": "#skin", "uv": [0, 0, 1, 1]} for f in ("north", "east", "south", "west", "up", "down")}}
    e.setdefault("children", []).append(c)


def _regrounded(s, low):
    d = low - _low(s)
    root = s["elements"][0]
    for k in ("from", "to", "rotationOrigin"):
        root[k][1] = round(root[k][1] + d, 4)
    return s


def _marmot_hare_adult():
    """The round-1 marmot on the hare (kept for comparison sheets)."""
    s = _base("european-male.json")
    _ears(s, 0.32, 1.5, 1.6)
    scale_element(s, "body", sy=0.9, sz=1.2)
    scale_element(s, "abdomen", sy=0.9, sz=1.25, sx=1.05)
    scale_element(s, "neck", sz=1.3, sy=1.1)
    scale_element(s, "head", sz=1.25, sy=1.05, sx=0.95)
    scale_element(s, "mouth", sz=1.2)
    for n in ("L back leg", "R back leg"):
        scale_element(s, n, sx=0.9, sy=0.75, sz=1.1)
    for n in ("L front leg", "R front leg"):
        scale_element(s, n, sy=0.8, sz=1.1)
    # the tail: long, thick, low
    t = find(s, "tail")
    t["from"] = [3.3, 2.0, 0.9]
    t["to"] = [8.3, 4.2, 3.3]
    t["rotationOrigin"] = [3.3, 3.1, 2.1]
    t["rotationZ"] = 6
    # a marmot is a heavy ground squirrel: a broad, low, level-backed body on short legs
    scale_element(s, "abdomen", sz=1.12, sy=1.08)
    _rodent_legs(s, -15, 0.55, 0.72, 1.25)
    return s


def _marmot_raccoon_adult():
    """A heavy ground squirrel on the raccoon: broad flat head with a short blunt muzzle and small round ears, a short thick neck,
    a deep wide chest and a bigger pear-shaped rump carried level, short stout legs, a bushy tail a third of the body held low."""
    s = _raccoon("common-male.json")
    low = _low(s)
    # trunk: a short deep chest and a taller, wider rump whose top is the high point of a domed back
    edit_box(s, "body", frm=[4.2, 2.3, 5.85], to=[8.2, 6.8, 10.45])
    set_rot(s, "body", rz=4)
    edit_box(s, "abdomen", frm=[2.8, -0.7, -0.75], to=[7.4, 4.7, 5.35])
    set_origin(s, "abdomen", [3.0, 2.4, 2.3])
    set_rot(s, "abdomen", rz=-12)
    # head carried up at the line of the back: a short thick neck, a round high-browed head, a short blunt muzzle
    edit_box(s, "neck", frm=[-1.0, 0.9, 0.55], to=[1.2, 4.0, 4.05])
    set_origin(s, "neck", [1.2, 2.4, 2.3])
    set_rot(s, "neck", rz=-26)
    edit_box(s, "neck", move=[0.0, 0.9, 0])   # the head carried up over the shoulders (it sank into them from the front)
    edit_box(s, "head", frm=[-1.3, -0.3, -0.05], to=[1.2, 2.6, 3.45])
    set_origin(s, "head", [1.2, 1.0, 1.7])
    set_rot(s, "head", rz=18)
    # the muzzle a broad step down from the head (a taper, not a small box hanging off a cube), the nose on its upper front
    edit_box(s, "mouth", frm=[-0.7, 0.0, 0.55], to=[0.5, 1.75, 2.85])
    set_origin(s, "mouth", [0.4, 0.9, 1.7])
    set_rot(s, "mouth", rz=6)
    edit_box(s, "nose", frm=[-0.2, 1.1, 0.85], to=[0.3, 1.6, 1.45])
    edit_box(s, "jaw", frm=[0.1, -0.4, 0.3], to=[1.4, 0.1, 1.6])
    for n, z0 in (("L ear", 2.6), ("R ear", -0.35)):
        edit_box(s, n, frm=[1.2, 2.2, z0], to=[1.8, 3.0, z0 + 1.0])
        set_origin(s, n, [1.5, 2.2, z0 + 0.5])
        set_rot(s, n, rx=18 if n[0] == "L" else -18, ry=0, rz=-12)
    # bushy tail, low, about a third of the body
    edit_box(s, "tail", frm=[4.2, 1.6, 1.1], to=[6.6, 3.4, 3.5])
    set_origin(s, "tail", [4.4, 2.5, 2.3])
    set_rot(s, "tail", rz=-14)
    edit_box(s, "tail end", frm=[2.1, -0.1, -0.1], to=[4.4, 1.8, 2.5])
    set_origin(s, "tail end", [2.1, 0.9, 1.2])
    set_rot(s, "tail end", rz=8)
    # short stout legs straight under the wide body (the raccoon's stand slants them; a marmot plants them)
    for n, z0 in (("L back leg", 3.55), ("R back leg", -0.95)):
        edit_box(s, n, frm=[1.1, -0.2, z0], to=[3.7, 2.7, z0 + 2.0])
        set_origin(s, n, [2.3, 2.6, z0 + 1.0])
        set_rot(s, n, rz=4)
    for n in ("L back feet", "R back feet"):
        edit_box(s, n, frm=[0.6, -1.6, 0.2], to=[2.1, 0.7, 1.8])
        set_origin(s, n, [1.3, 0.7, 1.0])
        set_rot(s, n, rz=-2)
    for n, z0 in (("L front leg", 3.0), ("R front leg", -0.9)):
        edit_box(s, n, frm=[0.7, -0.1, z0], to=[2.6, 2.5, z0 + 1.9])
        set_origin(s, n, [1.6, 2.4, z0 + 0.95])
        set_rot(s, n, rz=-4)
    for n in ("L front feet", "R front feet"):
        edit_box(s, n, frm=[0.25, -1.4, 0.2], to=[1.75, 0.6, 1.7])
        set_origin(s, n, [1.0, 0.6, 0.95])
        set_rot(s, n, rz=0)
    _cap(s, "abdomen", "rump cap")
    _cap(s, "body", "chest cap")
    return _regrounded(s, low)


def _marmot_raccoon_baby():
    """The raccoon kit with the adult marmot's changes: round head carried up, small round ears, short blunt muzzle, a stout body
    on short legs, a short bushy tail."""
    s = _raccoon("common-baby.json")
    low = _low(s)
    edit_box(s, "body", frm=[5.0, 1.6, 6.2], to=[7.6, 4.8, 9.4])
    set_rot(s, "body", rz=6)
    edit_box(s, "abdomen", frm=[1.7, -0.6, -0.55], to=[4.6, 3.3, 3.55])
    set_origin(s, "abdomen", [1.9, 1.4, 1.5])
    set_rot(s, "abdomen", rz=-12)
    set_rot(s, "neck", rz=-34)
    edit_box(s, "neck", move=[0.3, 0.9, 0])   # the head carried up over the shoulders, not level with them
    scale_element(s, "neck", sy=1.15, sz=1.25)
    edit_box(s, "head", frm=[-1.0, -0.6, -0.35], to=[1.1, 1.7, 2.15])
    set_rot(s, "head", rz=22)
    edit_box(s, "mouth", frm=[-0.55, 0.2, 0.2], to=[0.4, 1.45, 1.8])
    set_rot(s, "mouth", rz=6)
    edit_box(s, "nose", frm=[-0.15, 0.55, 0.3], to=[0.3, 0.95, 0.8])
    edit_box(s, "jaw", frm=[-0.4, 0.15, 0.6], to=[0.4, 0.55, 1.4])   # the chin tucked under the muzzle
    set_origin(s, "jaw", [0.4, 0.35, 1.0])
    for n, z0 in (("L ear", 1.7), ("R ear", -0.2)):
        edit_box(s, n, frm=[0.8, 1.6, z0], to=[1.3, 2.2, z0 + 0.8])
        set_rot(s, n, rx=18 if n[0] == "L" else -18, ry=0, rz=-12)
    edit_box(s, "tail", frm=[2.6, 1.3, 0.8], to=[4.3, 2.6, 2.3])
    set_rot(s, "tail", rz=-14)
    edit_box(s, "tail end", frm=[1.5, -0.1, -0.1], to=[3.1, 1.3, 1.6])
    set_rot(s, "tail end", rz=8)
    for n in ("L back leg", "R back leg"):
        scale_element(s, n, sx=1.1, sy=0.85, sz=1.3)
    for n in ("L back feet", "R back feet", "L front feet", "R front feet"):
        scale_element(s, n, sx=1.3, sy=0.75, sz=1.3)
    for n in ("L front leg", "R front leg"):
        scale_element(s, n, sx=1.2, sy=0.85, sz=1.2)
        set_rot(s, n, rz=-4)
    _cap(s, "abdomen", "rump cap")
    _cap(s, "body", "chest cap")
    return _regrounded(s, low)


def _pika_ears(s, h, w, t, lean, back=0.0):
    """Big round pika ears standing up from the back of the head (the hare's lie back along the neck); back: voxels further back
    on the crown, so they clear the eye."""
    for n, side in (("L ear", 1), ("R ear", -1)):
        e = find(s, n)
        e["rotationOrigin"][0] = round(e["rotationOrigin"][0] + back, 4)
        o = e["rotationOrigin"]
        zc = (e["from"][2] + e["to"][2]) / 2
        e["from"] = [round(o[0] - t / 2, 4), round(o[1], 4), round(zc - w / 2 + 0.25 * side, 4)]
        e["to"] = [round(o[0] + t / 2, 4), round(o[1] + h, 4), round(zc + w / 2 + 0.25 * side, 4)]
        set_rot(s, n, rx=10 * side, ry=-38 * side, rz=lean)


def _pika_hare_adult():
    """A round egg of a lagomorph: the head set close on the body (no neck to speak of), big round ears with pale rims standing up,
    no tail, the feet hidden under the fur."""
    s = _base("european-male.json")
    low = _low(s)
    scale_element(s, "body", sx=0.8, sy=1.0, sz=1.25)
    scale_element(s, "abdomen", sx=0.9, sy=1.08, sz=1.42)
    scale_element(s, "neck", sx=0.55, sy=1.1, sz=1.3)
    scale_element(s, "head", sx=1.15, sy=1.25, sz=1.4)
    scale_element(s, "mouth", sx=0.6, sy=0.8, sz=1.0)
    scale_element(s, "nose", sx=0.4, sy=0.6, sz=0.7)
    scale_element(s, "jaw", sx=0.6, sy=0.8, sz=0.9)
    _pika_ears(s, 2.2, 2.3, 0.5, -28, back=0.9)
    for n in ("L back leg", "R back leg"):
        scale_element(s, n, sx=0.8, sy=0.55, sz=0.9)
    for n in ("L front leg", "R front leg"):
        scale_element(s, n, sy=0.7)
    t = find(s, "tail")
    t["to"] = [t["from"][0] + 0.4, t["from"][1] + 0.5, t["from"][2] + 0.6]
    _rodent_legs(s, -24, 0.38, 0.45, 1.2)
    return s


def _pika_hare_baby():
    s = _base("baby.json")
    scale_element(s, "body", sz=1.25)
    scale_element(s, "abdomen", sz=1.35, sy=1.05)
    scale_element(s, "neck", sx=0.65, sz=1.2)
    scale_element(s, "head", sz=1.25, sy=1.1)
    _pika_ears(s, 1.4, 1.5, 0.4, -28, back=0.6)
    t = find(s, "tail")
    t["to"] = [t["from"][0] + 0.3, t["from"][1] + 0.4, t["from"][2] + 0.4]
    return s


def _pika_on_kit(s, k=1.0):
    """The raccoon kit made a pika (k scales the head and ears for the pup): an egg of a body as high at the shoulder as at the
    rump, the big round head set straight on it (no neck to see), a short blunt nose, big round ears standing out from the
    crown with pale rims, the legs short and mostly hidden, no tail."""
    low = _low(s)
    edit_box(s, "body", frm=[4.9, 1.6, 6.15], to=[7.6, 4.7, 9.45])
    set_rot(s, "body", rz=4)
    edit_box(s, "abdomen", frm=[1.6, -0.7, -0.55], to=[4.7, 3.0, 3.55])
    set_origin(s, "abdomen", [1.9, 1.4, 1.5])
    set_rot(s, "abdomen", rz=-6)
    # the neck: a short collar inside the shoulders that carries the head close in front of them
    edit_box(s, "neck", frm=[-0.2, 0.6, 0.15], to=[1.4, 2.9, 3.0])
    set_rot(s, "neck", rz=-8)
    hw = 2.9 * k
    edit_box(s, "head", frm=[-1.5 * k + 0.3, -0.75, 1.58 - hw / 2], to=[1.1, -0.75 + 2.5 * k, 1.58 + hw / 2])
    set_rot(s, "head", rz=-2)
    h = find(s, "head")
    hx0, hy0, hz0 = h["from"]
    hl, hh, hwz = (h["to"][i] - h["from"][i] for i in range(3))
    # muzzle: a short rounded block on the lower front of the head; nose leather on its tip; the chin under it
    mw = 1.8 * k
    edit_box(s, "mouth", frm=[-0.5, 0.24 * hh, hwz / 2 - mw / 2], to=[0.45 * k, 0.28 * hh + 1.25 * k, hwz / 2 + mw / 2])
    set_origin(s, "mouth", [0.45 * k, 0.28 * hh + 0.5 * k, hwz / 2])
    set_rot(s, "mouth", rz=4)
    edit_box(s, "nose", frm=[-0.12, 0.75 * k, mw / 2 - 0.3 * k], to=[0.3, 1.15 * k, mw / 2 + 0.3 * k])
    set_origin(s, "nose", [0.3, 0.7 * k, mw / 2])
    edit_box(s, "jaw", frm=[-0.35 * k, 0.12 * hh, hwz / 2 - 0.5 * k], to=[0.55 * k, 0.12 * hh + 0.5 * k, hwz / 2 + 0.5 * k])
    set_origin(s, "jaw", [0.55 * k, 0.12 * hh + 0.25 * k, hwz / 2])
    # ears: round discs on the back of the crown, flat to the side (the round back of the ear is what the side view shows), set
    # out from the crown and turned to open forward
    eh, ew, et = 1.75 * k, 2.0 * k, 0.45
    for n, side in (("L ear", 1), ("R ear", -1)):
        zc = hwz / 2 + side * (hwz / 2 - 0.45 * k)
        ox = hl - 0.85 * k
        edit_box(s, n, frm=[ox - ew / 2, hh - 0.3, zc - et / 2], to=[ox + ew / 2, hh - 0.3 + eh, zc + et / 2])
        set_origin(s, n, [ox, hh - 0.3, zc])
        set_rot(s, n, rx=10 * side, ry=-40 * side, rz=-8)
    # no tail to see: the raccoon's tail folded to a stub inside the rump
    edit_box(s, "tail", frm=[2.4, 1.6, 1.3], to=[2.9, 2.1, 1.8])
    set_rot(s, "tail", rz=-10)
    edit_box(s, "tail end", frm=[0.1, 0.1, 0.1], to=[0.4, 0.4, 0.4])
    set_rot(s, "tail end", rz=0)
    for n in ("L back leg", "R back leg"):
        scale_element(s, n, sx=1.05, sy=0.7, sz=1.15)
    for n in ("L front leg", "R front leg"):
        scale_element(s, n, sx=1.0, sy=0.62, sz=1.05)
    for n in ("L back feet", "R back feet", "L front feet", "R front feet"):
        scale_element(s, n, sx=1.15, sy=0.55, sz=1.1)
    _cap(s, "abdomen", "rump cap")
    _cap(s, "body", "chest cap")
    return _regrounded(s, low)


def _pika_kit_adult():
    """A pika on vanilla's raccoon kit (the hare's long legs and ears are the wrong animal; the kit is a compact, short-legged
    round body to start from, and its sit is the pika's hunched rest on a rock)."""
    return _pika_on_kit(_raccoon("common-baby.json"))


def _pika_kit_baby():
    return _pika_on_kit(_raccoon("common-baby.json"), k=1.15)   # a pup: bigger head and ears on the same body


# ---------------------------------------------------------------------------------------------------------------------------
# Dedicated shapes (round 2, after the in-game grades of run 16434: re-proportioned raccoons stalled at 2.5 / 2). Every box is
# set here in absolute rest-pose coordinates (nose towards -x, feet on y = 0, centred on z = 8, 16 units a block, no rest
# rotation unless given), then written into vanilla's raccoon skeleton by element name, so the raccoon's animations (walk, run,
# sit, sleep, eat ...) still drive them. New boxes (torso caps, breast, crown, ear plates) ride a named element as children.
# Ratios from the photos (reference/photos/graphics/smallrodents/photos; hoarymarmot-walk-1, -front-1, pika-side-1, -front-1)
# are in docs/reviews/graphics/smallrodents-r2.md, "Dedicated shapes".

C = 8.0
ALL_FACES = ("north", "east", "south", "west", "up", "down")


def _faces():
    return {f: {"texture": "#skin", "uv": [0, 0, 1, 1]} for f in ALL_FACES}


def _zc(w, c=C):
    return c - w / 2, c + w / 2


def _box(x0, x1, y0, y1, z0, z1):
    return [x0, x1, y0, y1, z0, z1]


def _build(base, spec, extra):
    """Writes absolute boxes into the raccoon skeleton `base` (a raccoon or raccoon-kit file). spec: element name -> (box, origin,
    (rx, ry, rz)); extra: [(name, parent, box, origin, rot)] new child boxes. Elements not in spec keep no faces (itemInMouth)."""
    s = _raccoon(base)
    extras = {}
    for name, parent, box, origin, rot in extra:
        extras.setdefault(parent, []).append({"name": name, "_abs": (box, origin, rot), "children": []})

    def put(e, box, origin, rot, pf):
        e["from"] = [round(box[0] - pf[0], 4), round(box[2] - pf[1], 4), round(box[4] - pf[2], 4)]
        e["to"] = [round(box[1] - pf[0], 4), round(box[3] - pf[1], 4), round(box[5] - pf[2], 4)]
        e["rotationOrigin"] = [round(origin[i] - pf[i], 4) for i in range(3)]
        for k, v in zip(("rotationX", "rotationY", "rotationZ"), rot):
            if v:
                e[k] = v
            else:
                e.pop(k, None)
        e["faces"] = _faces()

    def place(e, pf):
        n = e["name"]
        if "_abs" in e:
            box, origin, rot = e.pop("_abs")
        elif n in spec:
            box, origin, rot = spec[n]
        else:   # an attachment-only element: a unit box at the parent's from, no faces
            e["from"], e["to"], e["rotationOrigin"] = [0, 0, 0], [1, 1, 1], [0.5, 0.5, 0.5]
            e["faces"] = {}
            for k in ("rotationX", "rotationY", "rotationZ"):
                e.pop(k, None)
            return
        put(e, box, origin, rot, pf)
        e.setdefault("children", []).extend(extras.pop(n, []))
        for c in e.get("children", []):
            place(c, (box[0], box[2], box[4]))

    for e in s["elements"]:
        place(e, (0.0, 0.0, 0.0))
    assert not extras, f"extra boxes on unknown parents: {list(extras)}"
    return s


def _mid(b):
    return [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2]


def _marmot_spec(p):
    """A marmot from a few measures (16 units a block): leg (ground to belly), chest / rump length, depth and width, head
    length / height / width, muzzle, tail, ear."""
    leg, Lc, Lr, Dc, Dr, Wc, Wr = p["leg"], p["Lc"], p["Lr"], p["Dc"], p["Dr"], p["Wc"], p["Wr"]
    hk = p.get("head_k", 1.0)     # head scale from the side photo (see MARMOT)
    hl, hh, hw, ml, mh, mw = (p[k_] * hk for k_ in ("hl", "hh", "hw", "ml", "mh", "mw"))
    tl, tt, ear = p["tl"], p["tt"], p["ear"] * hk
    sp, ex = {}, []
    hx0 = 1.2
    hx1 = hx0 + hl
    ctop = leg + Dc
    ht = ctop + p.get("lift", 0.3)                 # the flat crown carried a little over the line of the back
    hb = ht - hh
    cx0 = hx1 + p.get("neck", 0.5)
    cx1 = cx0 + Lc
    rx1 = cx1 + Lr
    rb = leg - 0.25
    rt = max(leg - 0.25 + Dr, ctop)
    # trunk: a wide low chest narrowing to the neck, a taller, wider rump; each capped (a sixth in on each side), so the back
    # reads as a loaf, not a brick
    chest = _box(cx0, cx1, leg, ctop, *_zc(Wc))
    sp["body"] = (chest, [cx1, leg + Dc / 2, C], (0, 0, 0))
    # the back as one line from shoulder to rump: chest and rump the same height, their caps the same height and width and
    # meeting flush (two caps at two heights read as stacked blocks at three-quarter front); the rump cap ends short of the
    # rump's back edge so the back slopes down there. Two caps, one on each segment, so the sit's bend doesn't lift a plank
    ch = 0.5     # one texel proud (methodology review 5: a taper step at most a texel; run 24590 read the 0.86 caps as a plank)
    ex.append(("chest cap", "body", _box(cx0 + 0.4, cx1, rt, rt + ch, *_zc(Wc * 2 / 3)), [cx1, ctop, C], (0, 0, 0)))
    ex.append(("rump cap", "abdomen", _box(cx1, rx1 - 1.3, rt, rt + ch, *_zc(Wc * 2 / 3)), [cx1, rt, C], (0, 0, 0)))
    ex.append(("breast", "body", _box(cx0 - 0.7, cx0, leg + 0.35, ctop - 0.5, *_zc(Wc - 1.6)), [cx0, leg + Dc / 2, C], (0, 0, 0)))
    rump = _box(cx1, rx1, rb, rt, *_zc(Wr))
    sp["abdomen"] = (rump, [cx1, rb + Dr / 2, C], (0, 0, 0))
    ex.append(("rump round", "abdomen", _box(rx1, rx1 + 0.8, rb + 0.7, rt - 0.7, *_zc(Wr - 2.0)), [rx1, rb + Dr / 2, C], (0, 0, 0)))
    # neck: short and thick, the head set straight on it
    sp["neck"] = (_box(hx1 - 1.0, cx0 + 1.2, hb + 0.4, ht - 0.3, *_zc(hw - 0.4)), [cx0 + 0.4, (hb + ht) / 2, C], (0, 0, 0))
    # head: a wedge, not a cube (methodology review 4): the skull box under a crown narrower by 0.3 a side over the back 0.7 of
    # its length, cheek boxes 0.4 wider a side over the back-lower half, the muzzle a voxel under the forehead and narrower
    hf = ht - CROWN_H                # the forehead: the skull box's top
    head = _box(hx0, hx1, hb, hf, *_zc(hw))
    sp["head"] = (head, [hx1 - 0.5, (hb + ht) / 2, C], (0, 0, 0))
    ex.append(("crown", "head", _box(hx0 + 0.3 * hl, hx1, hf, ht, *_zc(hw - 0.6)), [hx1 - 0.5, hf, C], (0, 0, 0)))
    for n, sd in (("L cheek", 1), ("R cheek", -1)):
        z0 = C + sd * hw / 2
        sp[n] = (_box(hx0 + hl * 0.5, hx1, hb, hb + hh * 0.55, *sorted((z0, z0 + sd * 0.4))), [hx1, hb, z0], (0, 0, 0))
    mx0 = hx0 - ml
    # the adults' muzzle a texel under the forehead and a texel in at each side (run 51159: a voxel down and 0.8 in, the pale
    # box read as a separate snout from the side); the pups keep the voxel step
    mtop = hf - p.get("mstep", 1.0)
    if "mw_in" in p:
        mw = hw - 2 * p["mw_in"]
    sp["mouth"] = (_box(mx0, hx0 + 0.6, hb + 0.1, mtop, *_zc(mw)), [hx0 + 0.3, (hb + mtop) / 2, C], (0, 0, 0))
    sp["nose"] = (_box(mx0 - 0.15, mx0 + 0.1, mtop - 0.6, mtop - 0.05, *_zc(0.9)), [mx0, mtop - 0.3, C], (0, 0, 0))
    sp["jaw"] = (_box(mx0 + 0.35, hx0 + 0.9, hb - 0.3, hb + 0.2, *_zc(mw - 0.7)), [hx0 + 0.9, hb, C], (0, 0, 0))
    # ears: small, round, low, straddling the crown's side edges at its back; a quarter of the head's height (the front photos:
    # the ear a quarter of the crown-to-chin height, its top about level with the crown), not sized by eye
    for n, sd in (("L ear", 1), ("R ear", -1)):
        z0 = C + sd * (hw / 2 - 0.3 - 0.15)
        b = _box(hx1 - 1.1, hx1 - 1.1 + ear, ht - ear, ht, *sorted((z0, z0 + sd * 0.35)))
        sp[n] = (b, [hx1 - 1.1 + ear / 2, ht - ear, z0], (14 * sd, 0, 0))
    # legs: short and thick, planted straight; dark paws reaching forward
    lw = p.get("lw", 1.7)
    for n, sd in (("L front leg", 1), ("R front leg", -1)):
        zo = C + sd * (Wc / 2 - 0.15)
        z = sorted((zo, zo - sd * lw))
        sp[n] = (_box(cx0 + 0.5, cx0 + 0.5 + lw + 0.2, 0.7, leg + 1.4, *z), [cx0 + 1.4, leg + 1.2, sum(z) / 2], (0, 0, 0))
        sp[n.replace("leg", "feet")] = (_box(cx0 + 0.1, cx0 + 0.6 + lw + 0.2, 0, 0.8, z[0] - 0.1, z[1] + 0.1), [cx0 + 1.4, 0.8, sum(z) / 2], (0, 0, 0))
    for n, sd in (("L back leg", 1), ("R back leg", -1)):
        zo = C + sd * (Wr / 2 - 0.1)     # the haunch inside the rump's outline (0.25 proud read as a slab with a lit edge)
        z = sorted((zo, zo - sd * (lw + 0.3)))
        sp[n] = (_box(rx1 - 3.6, rx1 - 0.5, 0.7, leg + Dr * 0.55, *z), [rx1 - 2.0, leg + 1.6, sum(z) / 2], (0, 0, 0))
        sp[n.replace("leg", "feet")] = (_box(rx1 - 4.3, rx1 - 1.3, 0, 0.75, z[0], z[1]), [rx1 - 2.0, 0.75, sum(z) / 2], (0, 0, 0))
    # tail: bushy, from the base of the rump, held low behind
    # tail: bushy and round in section, about 2 x 2 at the root tapering in three boxes to a darker tip, held low with a slight
    # upward curve (a flat wide box read as a beaver's paddle)
    ty0 = rb + Dr * 0.36
    t1 = _box(rx1 - 0.3, rx1 - 0.3 + tl * 0.42, ty0, ty0 + tt, *_zc(tt))
    sp["tail"] = (t1, [rx1 - 0.3, ty0 + tt / 2, C], (0, 0, p.get("tail_rz", -18)))
    t2w = tt * 0.8
    t2 = _box(t1[1] - 0.2, t1[1] - 0.2 + tl * 0.36, ty0 + (tt - t2w) / 2, ty0 + (tt + t2w) / 2, *_zc(t2w))
    sp["tail end"] = (t2, [t1[1] - 0.2, ty0 + tt / 2, C], (0, 0, p.get("tail_end_rz", 10)))
    t3w = tt * 0.55
    # a cap along the root's top (a sixth in on each side, on the tail itself so it bends with it): round in section, not a
    # flat board from the side (run 61930)
    ex.append(("tail cap", "tail", _box(t1[0] + 0.3, t1[1] - 0.3, ty0 + tt, ty0 + tt * 1.2, *_zc(tt * 2 / 3)),
               [rx1 - 0.3, ty0 + tt / 2, C], (0, 0, 0)))
    ex.append(("tail tip", "tail end", _box(t2[1] - 0.15, t2[1] - 0.15 + tl * 0.26, ty0 + (tt - t3w) / 2, ty0 + (tt + t3w) / 2, *_zc(t3w)),
               [t2[1] - 0.15, ty0 + tt / 2, C], (0, 0, 8)))
    return sp, ex


CROWN_H = 0.45

# head_k 1.2 (run 24590): hoarymarmot-side-1.jpg measures nose to the back of the skull 122 px of 372 nose to rump, 0.33; ours
# was 4.45 of 16.35, 0.27. The photo's animal is hunched (its trunk shortened), so 1.2x (0.31), not the full 1.32x.
MARMOT = dict(leg=1.9, head_k=1.2, Lc=4.8, Lr=5.8, Dc=4.8, Dr=5.4, Wc=5.8, Wr=6.8, hl=3.0, hh=2.8, hw=3.8, ml=1.0, mh=1.8, mw=2.4,
              mstep=0.5, mw_in=0.5,
              tl=7.0, tt=2.1, ear=0.7)
# the pup: a bigger head on a shorter, rounder body, a short muzzle, shorter legs, a thinner shorter tail (item 8)
MARMOT_PUP = dict(leg=1.5, Lc=3.4, Lr=4.0, Dc=3.9, Dr=4.3, Wc=4.6, Wr=5.3, hl=2.9, hh=2.8, hw=3.6, ml=0.9, mh=1.5, mw=2.1,
                  tl=4.2, tt=1.6, ear=0.7, lw=1.5, neck=0.3, lift=0.5)
MARMOT_YB = dict(MARMOT, head_k=1.2)


def marmot_adult():
    """A marmot built for the job (hoary and yellow-bellied): a low broad loaf on short planted legs, the rump wider and higher
    than the chest, a flat-topped wedge head with the muzzle in line with it, small round ears set low, a bushy tail held low."""
    return _build("common-male.json", *_marmot_spec(MARMOT))


def marmot_yellowbellied_adult():
    """The yellow-bellied: the same build with a head a tenth bigger, and in the sit its chest tilted 8 degrees forward (the
    head and rump keep their angles), so it sits alert, not as a sack (run 45512, the upright photos)."""
    s = _build("common-male.json", *_marmot_spec(MARMOT_YB))
    for a in s["animations"]:
        if a["code"] == "sit":
            for kf in a["keyframes"]:
                el = kf["elements"]
                if "body" in el and "rotationZ" in el["body"]:
                    el["body"]["rotationZ"] += 8
                    if "head" in el and "rotationZ" in el["head"]:
                        el["head"]["rotationZ"] -= 8
                    if "abdomen" in el and "rotationZ" in el["abdomen"]:
                        el["abdomen"]["rotationZ"] -= 8
    return s


def marmot_baby():
    """The pup: its own proportions (big head, short muzzle and legs, round body), on the raccoon kit's skeleton."""
    return _build("common-baby.json", *_marmot_spec(MARMOT_PUP))


def _pika_spec(p):
    """A pika: an egg of three capped boxes (breast, chest, rump), the big round head merged into its front with no neck to see,
    round ears of stacked plates standing out from the crown, the legs inside the fur, no tail."""
    k = p.get("k", 1.0)          # head and ear scale (the pup)
    L1, L2, D, W = p["L1"], p["L2"], p["D"], p["W"]
    sp, ex = {}, []
    leg = 0.9
    hl, hh, hw = 3.6 * k, 3.5 * k, 4.2 * k
    hx0 = 0.6
    hx1 = hx0 + hl
    cx0 = hx1 - 1.0
    cx1 = cx0 + L1
    rx1 = cx1 + L2
    top = leg + D
    # chest and rump, the rump the widest part of the egg; one line of back, both the same height, and one inset tier on top
    # (methodology review 5: a texel high, inset on every side it shows, its top painted as the back running on), one per
    # segment, flush at the joint; the rest of the rounding painted (make_smallrodent's volume shading)
    bt = top + 0.3
    cw = W - 0.6 - 1.2
    # the top front and rear corners of the egg cut back a texel (a breast slab and a rump slab half a unit lower and shorter),
    # so the profile reads round, not box-cornered; their tops are painted as side (the brief's ledge colour)
    # the chest 0.2 narrower than the rump (pika-other-2.jpg, sitting: hip 295 px, chest 280, 1.05): no ledge where the upright
    # chest meets the haunch in the sit (run 51159: a bust on a plinth, the rump 0.6 wider)
    sp["body"] = (_box(cx0 + 0.5, cx1, leg, bt, *_zc(W - 0.2)), [cx1, leg + D / 2, C], (0, 0, 0))
    ex.append(("breast", "body", _box(cx0, cx0 + 0.5, leg + 0.5, bt - 0.5, *_zc(W - 1.6)), [cx0, leg + D / 2, C], (0, 0, 0)))
    ex.append(("chest cap", "body", _box(cx0 + 1.3, cx1, bt, bt + 0.5, *_zc(cw)), [cx1, bt, C], (0, 0, 0)))
    sp["abdomen"] = (_box(cx1, rx1 - 0.5, leg - 0.2, bt, *_zc(W)), [cx1, leg + D / 2, C], (0, 0, 0))
    ex.append(("rump cap", "abdomen", _box(cx1, rx1 - 1.2, bt, bt + 0.5, *_zc(cw)), [cx1, bt, C], (0, 0, 0)))
    ex.append(("rump round", "abdomen", _box(rx1 - 0.5, rx1 + 0.2, leg + 0.3, bt - 0.5, *_zc(W - 1.0)), [rx1, leg + D / 2, C], (0, 0, 0)))
    # the head: as wide as the chest, seated low into the front of the body (no neck), its crown well under the back
    ht = top - 0.8
    hb = ht - hh
    sp["neck"] = (_box(hx1 - 1.4, cx0 + 1.0, hb + 0.5, ht - 0.4, *_zc(hw - 0.6)), [cx0, (hb + ht) / 2, C], (0, 0, 0))
    # a wedge (methodology review 4): the skull box under a crown narrower by 0.3 a side over the back 0.7, cheek boxes 0.4 wider
    # a side over the back-lower half (they start half the head back, so from the front they don't frame the face as a hood)
    # the crown a texel high and inset on every side (run 24590: a 0.45 crown flush at the back read as a helmet)
    hf = ht - 0.5
    sp["head"] = (_box(hx0, hx1, hb, hf, *_zc(hw)), [hx1 - 0.6, (hb + ht) / 2, C], (0, 0, 0))
    ex.append(("crown", "head", _box(hx0 + 0.3 * hl, hx1 - 0.5, hf, ht, *_zc(hw - 1.0)), [hx1 - 0.6, hf, C], (0, 0, 0)))
    for n, sd in (("L cheek", 1), ("R cheek", -1)):
        z0 = C + sd * hw / 2
        sp[n] = (_box(hx0 + 0.5 * hl, hx1, hb, hb + hh * 0.55, *sorted((z0, z0 + sd * 0.4))), [hx1, hb, z0], (0, 0, 0))
    # a short blunt nose under the eyes, the nose leather on its tip, the chin under it
    mx0 = hx0 - 0.6 * k
    mt = hb + hh * 0.52
    sp["mouth"] = (_box(mx0, hx0 + 0.4, hb + 0.35, mt, *_zc(1.9 * k)), [hx0, (hb + mt) / 2, C], (0, 0, 0))
    sp["nose"] = (_box(mx0 - 0.12, mx0 + 0.1, mt - 0.55, mt - 0.05, *_zc(0.8)), [mx0, mt - 0.3, C], (0, 0, 0))
    sp["jaw"] = (_box(mx0 + 0.3, hx0 + 0.6, hb + 0.05, hb + 0.4, *_zc(1.3 * k)), [hx0 + 0.6, hb, C], (0, 0, 0))
    # ears: round discs, as wide as tall, of stacked plates (a wide middle a texel short of the full height, a narrower top
    # plate a texel high), standing at the back of the crown and turned well forward so the front and three-quarter views see
    # the disc, not its edge (run 24590: edge-on plates read as pegs). Size from the photos (EAR_K): pika-front-1.jpg ear 63 px
    # tall, 55 wide, on a 145 px crown-to-chin head (0.43); pika-side-1.jpg 40 of 80 (0.5); used 0.5
    H = EAR_K * hh
    ew = max(H, 2.0)   # four texels: a one-texel rim each side round a two-texel dark inner (the grid's minimum for a rim)
    for n, sd in (("L ear", 1), ("R ear", -1)):
        zc = C + sd * (hw / 2 - 0.5)      # at the crown's side edge
        ex0 = hx1 - 1.0 * k - ew / 2
        y0 = ht - 0.2
        z = sorted((zc - 0.2, zc + 0.2))
        sp[n] = (_box(ex0, ex0 + ew, y0, y0 + H - 0.5, *z), [ex0 + ew / 2, y0, zc], (8 * sd, -58 * sd, 0))
        ex.append((n + " top", n, _box(ex0 + ew * 0.18, ex0 + ew * 0.82, y0 + H - 0.5, y0 + H, *z), [ex0 + ew / 2, y0, zc], (0, 0, 0)))
        ex.append((n + " foot", n, _box(ex0 + ew * 0.15, ex0 + ew * 0.85, y0 - 0.4, y0, *z), [ex0 + ew / 2, y0, zc], (0, 0, 0)))
    # legs inside the fur: only the paws show under the egg
    for n, sd in (("L front leg", 1), ("R front leg", -1)):
        z = sorted((C + sd * (W / 2 - 1.1), C + sd * (W / 2 - 2.3)))
        sp[n] = (_box(cx0 + 0.4, cx0 + 1.6, 0.35, leg + 1.0, *z), [cx0 + 1.0, leg + 0.8, sum(z) / 2], (0, 0, 0))
        sp[n.replace("leg", "feet")] = (_box(cx0 + 0.1, cx0 + 1.6, 0, 0.4, *z), [cx0 + 1.0, 0.4, sum(z) / 2], (0, 0, 0))
    for n, sd in (("L back leg", 1), ("R back leg", -1)):
        z = sorted((C + sd * (W / 2 - 0.1), C + sd * (W / 2 - 1.5)))
        sp[n] = (_box(rx1 - 3.0, rx1 - 0.8, 0.35, leg + 1.8, *z), [rx1 - 1.9, leg + 1.4, sum(z) / 2], (0, 0, 0))
        sp[n.replace("leg", "feet")] = (_box(rx1 - 3.6, rx1 - 1.2, 0, 0.4, *z), [rx1 - 1.9, 0.4, sum(z) / 2], (0, 0, 0))
    # no visible tail: the raccoon's two tail boxes as stubs inside the rump
    sp["tail"] = (_box(rx1 - 0.8, rx1 - 0.3, leg + 1.4, leg + 1.9, *_zc(0.5)), [rx1 - 0.8, leg + 1.6, C], (0, 0, 0))
    sp["tail end"] = (_box(rx1 - 0.6, rx1 - 0.4, leg + 1.5, leg + 1.7, *_zc(0.2)), [rx1 - 0.6, leg + 1.6, C], (0, 0, 0))
    return sp, ex


EAR_K = 0.5
PIKA_SHAPE = dict(L1=3.0, L2=3.2, D=5.0, W=5.8)
PIKA_PUP = dict(L1=2.4, L2=3.0, D=4.5, W=5.2, k=1.0)


def _faceless(s, names):
    for n in names:
        find(s, n)["faces"] = {}
    return s


def pika_adult():
    """A pika built for the job on the raccoon kit's skeleton (see _pika_spec)."""
    return _build("common-baby.json", *_pika_spec(PIKA_SHAPE))


def pika_baby():
    """The pup: the same head and ears on a shorter body (item 8: a bigger head for its body)."""
    return _build("common-baby.json", *_pika_spec(PIKA_PUP))


if __name__ == "__main__":
    shapes = [_base("european-male.json"), marmot_adult(), pika_adult(), marmot_baby(), pika_baby()]
    out = sys.argv[1] if len(sys.argv) > 1 else str(SCRATCH / "smallrodent.png")
    print(render_preview(shapes, out, scale=22, labels=["hare", "marmot", "pika", "marmot baby", "pika baby"]))
