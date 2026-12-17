"""Striped skunk, western spotted skunk and Virginia opossum shapes (fauna push 2026-12-14, docs/reviews/graphics/skunkopossum-r1.md).

Built on vanilla's raccoon (the nearest vanilla animal: a low, hunched, plantigrade night forager): its element names and hierarchy
are kept, so every raccoon animation (walk, run, idle, sniff, sit, lie, sleep, eat, gather, attack, hurt, death, dive) drives ours,
and the boxes are re-made from scratch for each animal. Boxes are written here in absolute model units (16 per block) as if every
ancestor were unrotated, then turned into the game's parent-relative form; the whole model is then scaled so its length is the real
animal's times K (the entity's client size is 1 / K, so in game the animal is its real size, at about the raccoon's texel size).

    skunk()          striped skunk: small low head, wide high hips, short legs, long front claws, a plume tail carried up and back
    skunk(baby=True) a kit: bigger head and feet for the body, a shorter plume
    opossum()        Virginia opossum: long pointed snout, round naked ears, grizzled body on short legs, long naked tapering tail
    opossum(baby=True)
Each comes with the raccoon's animations plus our own: warnwalk (the walk with the plume straight up), spray (two stamps, then
the U-turn: head and rump both to the threat, tail up), handstand (the spotted skunk's threat), playdead (the opossum on its side, mouth open) and
hiss (the opossum's open-mouthed threat).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_skunkopossum_shape.py [out.png]    (a quick box preview)
"""
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_coyote_cougar_lib import VANILLA, load_shape, boxes, render_preview  # noqa: E402

RACCOON = VANILLA / "shapes/entity/animal/mammal/raccoon/common-male.json"
K = 1.25          # model / real size; client size = 1 / K = 0.8
REAL_CM = {"skunk": 65, "opossum": 76}   # nose to tail tip, the plume's hair included (skunk 57-80 cm, opossum 64-100 cm)
BABY = {"skunk": (30, 1.6), "opossum": (35, 1.6)}   # weaned kit / joey off the back: (cm, model scale K)
CM_PER_BLOCK = 100.0


def E(name, frm, to, origin=None, rot=(0, 0, 0), children=(), faces=True):
    """An element in absolute units (ancestors unrotated). faces=False: a bone with no faces (kept for the animations)."""
    o = origin if origin is not None else [(frm[i] + to[i]) / 2 for i in range(3)]
    return {"name": name, "from": list(frm), "to": list(to), "origin": list(o), "rot": list(rot), "children": list(children),
            "faces": faces}


def mirror(el, cz=8.0):
    """The right-hand copy of a left-hand element (z mirrored about the centre line, X and Y turns negated)."""
    out = copy.deepcopy(el)

    def rec(e):
        e["name"] = e["name"].replace("L ", "R ")
        f, t, o = e["from"], e["to"], e["origin"]
        e["from"], e["to"] = [f[0], f[1], 2 * cz - t[2]], [t[0], t[1], 2 * cz - f[2]]
        e["origin"] = [o[0], o[1], 2 * cz - o[2]]
        e["rot"] = [-e["rot"][0], -e["rot"][1], e["rot"][2]]
        for c in e["children"]:
            rec(c)
    rec(out)
    return out


FACE_NAMES = ("north", "east", "south", "west", "up", "down")


def to_vs(el, parent_from=(0, 0, 0)):
    f = el["from"]
    out = {"name": el["name"],
           "from": [round(f[i] - parent_from[i], 4) for i in range(3)],
           "to": [round(el["to"][i] - parent_from[i], 4) for i in range(3)],
           "rotationOrigin": [round(el["origin"][i] - parent_from[i], 4) for i in range(3)]}
    for ax, v in zip("XYZ", el["rot"]):
        if v:
            out["rotation" + ax] = v
    if el["faces"]:
        out["faces"] = {fn: {"texture": "#skin", "uv": [0, 0, 1, 1]} for fn in FACE_NAMES}
    else:
        out["faces"] = {fn: {"texture": "#skin", "uv": [0, 0, 0, 0], "enabled": False} for fn in FACE_NAMES}
    if el["children"]:
        out["children"] = [to_vs(c, f) for c in el["children"]]
    return out


def scale_shape(shape, k, cz=8.0):
    """Scales the whole model by k about (0, 0, cz) (root elements) and every child's relative numbers by k; animation offsets too."""
    def rec(e, root):
        for key in ("from", "to", "rotationOrigin"):
            v = e[key]
            e[key] = [round(v[0] * k, 4), round(v[1] * k, 4), round((v[2] - cz) * k + cz if root else v[2] * k, 4)]
        for c in e.get("children", []):
            rec(c, False)
    for e in shape["elements"]:
        rec(e, True)
    for a in shape.get("animations", []):
        for kf in a["keyframes"]:
            for el in kf["elements"].values():
                for ax in "XYZ":
                    if "offset" + ax in el:
                        el["offset" + ax] = round(el["offset" + ax] * k, 3)


def ground(shape):
    """Moves the roots so the lowest rest-pose point sits on y = 0."""
    low = min(p[1] for _, pts, _, _ in boxes(shape) for p in pts)
    for e in shape["elements"]:
        for key in ("from", "to", "rotationOrigin"):
            e[key][1] = round(e[key][1] - low, 4)


def length(shape):
    xs = [p[0] for _, pts, _, _ in boxes(shape) for p in pts]
    return max(xs) - min(xs)


# ---------------------------------------------------------------- animations

def kf(frame, **els):
    """A keyframe: els name -> dict(o=(x,y,z), r=(x,y,z)); both written as full triples as the game expects."""
    out = {}
    for n, d in els.items():
        e = {}
        if "o" in d:
            e.update(offsetX=d["o"][0], offsetY=d["o"][1], offsetZ=d["o"][2])
        if "r" in d:
            e.update(rotationX=d["r"][0], rotationY=d["r"][1], rotationZ=d["r"][2])
        out[n.replace("_", " ")] = e
    return {"frame": frame, "elements": out}


def anim(name, code, frames, keyframes, stopped="EaseOut", end="Repeat"):
    return {"name": name, "code": code, "quantityframes": frames, "onActivityStopped": stopped, "onAnimationEnd": end,
            "keyframes": keyframes}


def raccoon_anims():
    return copy.deepcopy(load_shape(RACCOON)["animations"])


def skunk_anims(anims):
    """warnwalk: the raccoon's walk with the plume held straight up (the skunk's slow, tail-up retreat); spray: two stamps, then
    the U-turn (head and raised rump both to the threat); handstand: the spotted skunk's threat."""
    walk = next(a for a in anims if a["code"] == "walk")
    ww = copy.deepcopy(walk)
    ww["name"], ww["code"] = "Warnwalk", "warnwalk"
    for k in ww["keyframes"]:
        k["elements"]["tail"] = {"rotationX": 0, "rotationY": 0, "rotationZ": 50}
        k["elements"]["tail end"] = {"rotationX": 0, "rotationY": 0, "rotationZ": 40}
    stamp = lambda f, side: kf(f, body=dict(o=(0, 0.35, 0), r=(0, 0, -4)), tail=dict(r=(0, 0, 50)), tail_end=dict(r=(0, 0, 40)),  # noqa: E731
                                **{side: dict(o=(0, 0.8, 0), r=(0, 0, -24))})
    flat = lambda f: kf(f, body=dict(o=(0, 0, 0), r=(0, 0, 0)), tail=dict(r=(0, 0, 50)), tail_end=dict(r=(0, 0, 40)),  # noqa: E731
                        L_front_leg=dict(o=(0, 0, 0), r=(0, 0, 0)), R_front_leg=dict(o=(0, 0, 0), r=(0, 0, 0)))
    # the U: the forequarters turn one way, the rump the other, so the head and the raised rump both face the threat
    u = dict(body=dict(o=(0, 0, 0), r=(0, 38, 0)), neck=dict(r=(0, 30, 0)), head=dict(r=(0, 16, -6)),
             abdomen=dict(r=(0, -62, 0)), tail=dict(r=(0, 0, 52)), tail_end=dict(r=(0, 0, 40)),
             L_back_leg=dict(r=(0, 30, 0)), R_back_leg=dict(r=(0, 30, 0)), L_front_leg=dict(r=(0, -30, 0)), R_front_leg=dict(r=(0, -30, 0)))
    rest = {k: dict(o=(0, 0, 0), r=(0, 0, 0)) if "o" in v else dict(r=(0, 0, 0)) for k, v in u.items()}
    s0 = stamp(5, "L_front_leg"); s1 = flat(9); s2 = stamp(13, "R_front_leg"); s3 = flat(17)
    spray = anim("Spray", "spray", 50, [kf(0, **rest), s0, s1, s2, s3, kf(26, **u), kf(40, **u), kf(49, **rest)],
                 stopped="PlayTillEnd", end="Stop")
    # the spotted skunk's handstand: the hind end thrown up over the forefeet, the tail fanned over
    hs = dict(body=dict(o=(0, 1.2, 0), r=(0, 0, 58)), neck=dict(r=(0, 0, -40)), head=dict(r=(0, 0, -14)),
              abdomen=dict(r=(0, 0, 6)), tail=dict(r=(0, 0, 30)), tail_end=dict(r=(0, 0, 30)),
              L_front_leg=dict(o=(0, 0, 0), r=(0, 0, -58)), R_front_leg=dict(o=(0, 0, 0), r=(0, 0, -58)),
              L_back_leg=dict(r=(0, 0, -50)), R_back_leg=dict(r=(0, 0, -50)))
    hrest = {k: dict(o=(0, 0, 0), r=(0, 0, 0)) if "o" in v else dict(r=(0, 0, 0)) for k, v in hs.items()}
    hand = anim("Handstand", "handstand", 50, [kf(0, **hrest), kf(12, **hs), kf(36, **hs), kf(49, **hrest)], stopped="PlayTillEnd", end="Stop")
    return [ww, spray, hand]


def opossum_anims(anims):
    death = next(a for a in anims if a["code"] == "death")
    last = copy.deepcopy(max(death["keyframes"], key=lambda k: k["frame"]))
    # playing dead: the death pose, held, the mouth agape and the tail curled
    last["elements"]["jaw"] = {"rotationX": 0, "rotationY": 0, "rotationZ": 34}
    last["elements"]["tail end"] = {"rotationX": 0, "rotationY": -20, "rotationZ": -60}
    first = {"frame": 0, "elements": {n: {k: 0 for k in e} for n, e in last["elements"].items()}}
    hold = copy.deepcopy(last); hold["frame"] = 60
    last["frame"] = 14
    play = anim("Playdead", "playdead", 61, [first, last, hold], stopped="EaseOut", end="Hold")
    hiss = anim("Hiss", "hiss", 40, [
        kf(0, body=dict(o=(0, 0, 0), r=(0, 0, 0)), neck=dict(r=(0, 0, 0)), head=dict(r=(0, 0, 0)), jaw=dict(r=(0, 0, 0))),
        kf(10, body=dict(o=(0.4, -0.3, 0), r=(0, 0, 6)), neck=dict(r=(0, 0, -10)), head=dict(r=(0, 0, -16)), jaw=dict(r=(0, 0, 40))),
        kf(30, body=dict(o=(0.4, -0.3, 0), r=(0, 0, 6)), neck=dict(r=(0, 0, -10)), head=dict(r=(0, 0, -16)), jaw=dict(r=(0, 0, 40))),
        kf(39, body=dict(o=(0, 0, 0), r=(0, 0, 0)), neck=dict(r=(0, 0, 0)), head=dict(r=(0, 0, 0)), jaw=dict(r=(0, 0, 0))),
    ], stopped="PlayTillEnd", end="Stop")
    return [play, hiss]


# ---------------------------------------------------------------- the animals (raccoon-scale numbers; scaled to K x real after)

def _legs(front_x, front_top, back_x, back_top, hip_z, sh_z, leg_w, foot_len, claw=0.0):
    """Four legs: upper leg box plus a foot box flat on the ground (plantigrade), the front feet with long claws forward."""
    fx0, bx0 = front_x, back_x
    lf = E("L front leg", [fx0, 0.75, sh_z], [fx0 + leg_w, front_top, sh_z + leg_w], [fx0 + leg_w / 2, front_top, sh_z + leg_w / 2],
           rot=(0, 0, 0), children=[E("L front feet", [fx0 - 0.25 - claw, 0, sh_z - 0.05], [fx0 + leg_w + 0.05, 0.85, sh_z + leg_w + 0.05],
                                      [fx0 + leg_w / 2, 0.85, sh_z + leg_w / 2])])
    lb = E("L back leg", [bx0, 0.8, hip_z], [bx0 + leg_w * 1.3, back_top, hip_z + leg_w * 1.05], [bx0 + leg_w * 0.65, back_top - 0.3, hip_z + leg_w / 2],
           children=[E("L back feet", [bx0 - foot_len + leg_w * 1.3, 0, hip_z], [bx0 + leg_w * 1.3 + 0.05, 0.85, hip_z + leg_w * 1.05],
                       [bx0 + leg_w * 0.65, 0.85, hip_z + leg_w / 2])])
    return lf, mirror(lf), lb, mirror(lb)


def _head(x0, y0, hl, hh, hw, snout_l, snout_h, snout_w, nose_w, ear, ear_rx, droop=0.0, cz=8.0, crown=0.22, inset=0.3,
          cheek=0.18, cheek_x0=0.42, cheek_h=0.55):
    """A wedge, not a cube (methodology review 4): the lower head box (the cheeks' width) under a crown box narrower by `inset` a
    side over the back of the head, a cheek box wider by `cheek` a side over the back lower part, and the snout in front lower and
    narrower again; nose pad, jaw under the snout, ears on the crown's side edges. hh is the whole height, crown its top share."""
    hz0, hz1 = cz - hw / 2, cz + hw / 2
    sx0 = x0 - snout_l
    ylo = y0 + hh * (1 - crown)                              # the lower head's top: the crown sits on it
    nose = E("nose", [sx0 - 0.3, y0 + snout_h - 0.55, cz - nose_w / 2], [sx0 + 0.05, y0 + snout_h + 0.02, cz + nose_w / 2])
    jaw = E("jaw", [sx0 + 0.25, y0 - 0.38, cz - snout_w / 2 + 0.12], [x0 + 0.3, y0 + 0.02, cz + snout_w / 2 - 0.12], [x0 + 0.2, y0, cz])
    item = E("itemInMouth", [sx0 + 0.3, y0 - 0.2, cz - 0.4], [sx0 + 1.1, y0 + 0.6, cz + 0.4], faces=False)
    mouth = E("mouth", [sx0, y0, cz - snout_w / 2], [x0 + 0.2, y0 + snout_h, cz + snout_w / 2], [x0 + 0.1, y0 + snout_h / 2, cz],
              rot=(0, 0, droop), children=[jaw, nose, item])
    cx0 = x0 + 0.2 * hl
    crown_el = E("crown", [cx0, ylo, hz0 + inset], [x0 + hl - 0.2, y0 + hh, hz1 - inset])     # inset at the back too (review 5)
    ex = x0 + hl - ear[0] - 0.25
    ez = hz1 - inset                                         # the crown's side edge: the ear straddles it
    le = E("L ear", [ex, y0 + hh - 0.25, ez - ear[2] * 0.5], [ex + ear[0], y0 + hh - 0.25 + ear[1], ez + ear[2] * 0.5],
           [ex + ear[0] / 2, y0 + hh - 0.25, ez], rot=(ear_rx, 0, 0))
    cheeks = [E("R cheek", [x0 + 0.5, y0, hz0], [x0 + 0.5, y0 + 1, hz0 + 0.5], faces=False),
              E("L cheek", [x0 + 0.5, y0, hz1 - 0.5], [x0 + 0.5, y0 + 1, hz1], faces=False)]
    head = E("head", [x0, y0 - 0.05, hz0], [x0 + hl, ylo, hz1], [x0 + hl - 0.2, y0 + hh / 2, cz],
             children=[mouth, crown_el, le, mirror(le)] + cheeks)   # no cheek box: cheeks are paint (stepcheck, review 6)
    return head


def skunk(baby=False, spotted=False):
    # head small, low and pointed; the neck short and thick. Kits: a rounder head, a shorter snout (checklist 8)
    if baby:
        head = _head(1.45, 2.0, 2.15, 2.45, 2.75, 0.75, 1.05, 1.4, 0.85, (0.5, 0.6, 0.85), 18)
    else:
        head = _head(1.25, 2.0, 1.95, 2.2, 2.35, 1.05, 1.1, 1.4, 0.85, (0.45, 0.45, 0.8), 18)
    # the neck rises to the shoulders' top so the back runs on from the crown without a step (checklist 1)
    neck = E("neck", [2.3, 2.15, 6.75], [3.8, SK["nt"], 9.25], [3.6, 3.5, 8.0], rot=(0, 0, 14), children=[head])
    # the plume: a slim root, then a brush widening toward the tip (run 24794: widening toward the tip, its white edge painted,
    # not boxed). The western spotted skunk (its own shape, batch 9) has no tip box: its white tip is painted on the last two
    # voxels of the tail end itself (run 24794: "a pale cube on top of the tail")
    if spotted:
        tip = None
        tail_end = (E("tail end", [12.0, 3.9, 6.9], [15.3, 6.1, 9.1], [12.2, 5.0, 8.0], rot=(0, 0, -20)) if baby else
                    E("tail end", [12.0, 3.7, 6.7], [16.6, 6.3, 9.3], [12.2, 5.0, 8.0], rot=(0, 0, -20)))
    elif baby:
        tip = E("tail tip", [14.2, 3.75, 6.7], [15.9, 6.25, 9.3], [14.3, 5.0, 8.0], rot=(0, 0, -6))
        tail_end = E("tail end", [12.0, 3.9, 6.9], [14.4, 6.1, 9.1], [12.2, 5.0, 8.0], rot=(0, 0, -20), children=[tip])
    else:
        tip = E("tail tip", [15.0, 3.45, 6.45], [17.2, 6.55, 9.55], [15.1, 5.0, 8.0], rot=(0, 0, -8))
        tail_end = E("tail end", [12.0, 3.7, 6.7], [15.2, 6.3, 9.3], [12.2, 5.0, 8.0], rot=(0, 0, -20), children=[tip])
    t1, t2 = SK["t1"], SK["t2"]
    tail = E("tail", [9.9, 4.25, 7.2], [12.7, 5.75, 8.8], [10.2, 5.0, 8.0], rot=(0, 0, 34 - t1 - t2), children=[tail_end])   # its carriage kept under the tilted trunk
    lf, rf, lb, rb = _legs(3.75, 3.0, 8.15, 3.9, 8.6, 8.35, 1.2, 2.15)
    low = 0.35 if baby else 0.0      # kits: a deeper, rounder body over shorter legs
    # The arch (batch 10; run 58625: "the skunk body is one tall rectangular box, a black crate with a small head stuck low on the
    # front"). Overlay and ratios on stripedskunk.jpg (round doc, batch 10): over the nose-to-tail-root length the photo's
    # shoulders stand 0.43 high, its hips 0.73, its nose 0.14; ours stood 0.65, 0.72 and 0.21. Built from the trunk chain, no box
    # added: the body (the chest) is shallower and turns down to the front about the shoulder joint (t1), so the front legs,
    # turned back by the same angle, stay planted and the neck and head go down with it; the abdomen turns up to the rear about
    # the hip joint (t2), its front-top meeting the chest's top at the joint, so the back climbs in one slope to the hips, and
    # its tilted rear face falls to the tail. The hind legs are turned back by t1 + t2 and lengthened to reach the ground
    _tilt_legs(lf, rf, -t1)
    _tilt_legs(lb, rb, -(t1 + t2))
    for leg in (lb, rb):
        _lengthen(leg, SK["hind"])
    abdomen = E("abdomen", [6.0, SK["ab"] - low, 6.1], [SK["ax"], SK["at"], 9.9], [8.75, 3.9, 8.0], rot=(0, 0, t2), children=[tail, lb, rb])
    body = E("body", [2.9, 1.4 - low, 6.4], [6.7, SK["bt"], 9.6], [4.35, 3.0, 8.0], rot=(0, 0, t1), children=[neck, abdomen, lf, rf])
    return body


# the skunk's arch (batch 10): chest top, its turn down to the front (deg), abdomen top and bottom, its turn up to the rear (deg),
# the hind legs' extra length, the neck's top, the abdomen's rear end (so the peak sits over the hind legs); fitted by a search to
# the photo ratios (round doc, batch 10)
SK = dict(bt=4.4, t1=6, at=5.4, ab=2.4, t2=22, hind=0.58, nt=4.5, ax=10.0)


def _lengthen(leg, d):
    """A leg made d longer at its lower end (its foot moved down with it)."""
    if not d:
        return
    leg["from"][1] -= d
    for c in leg["children"]:
        for k in ("from", "to", "origin"):
            c[k][1] -= d


HIP_TILT = 10      # the abdomen's tilt up to the rear about the hip joint (skunk; the opossum's is 8)


def _tilt_legs(lb, rb, ang):
    """The hind legs turned about their tops by ang (Z), to stand upright again under a tilted abdomen."""
    for leg in (lb, rb):
        leg["rot"] = [leg["rot"][0], leg["rot"][1], leg["rot"][2] + ang]


def opossum(baby=False):
    if baby:   # joey: a bigger, rounder head with a much shorter snout (checklist 8)
        head = _head(1.35, 2.4, 2.4, 2.65, 2.9, 1.55, 1.15, 1.35, 0.75, (0.4, 1.15, 1.3), 14, droop=4)
    else:
        head = _head(0.75, 2.45, 2.45, 2.4, 2.6, 2.4, 1.2, 1.3, 0.75, (0.4, 0.95, 1.2), 14, droop=5, inset=0.25)
    neck = E("neck", [2.3, 2.55, 6.8], [3.9, 5.5, 9.2], [3.7, 3.85, 8.0], rot=(0, 0, 12), children=[head])
    tip = E("tail tip", [17.4, 3.68, 7.64], [20.6 if not baby else 18.8, 4.4, 8.36], [17.5, 4.04, 8.0], rot=(0, 0, 10))
    tail_end = E("tail end", [13.8, 3.6, 7.6], [17.7, 4.45, 8.4], [14.0, 4.03, 8.0], rot=(0, 0, 9), children=[tip])
    tail = E("tail", [10.6, 3.25, 7.25], [14.2, 4.8, 8.75], [11.0, 4.0, 8.0], rot=(0, 0, -28), children=[tail_end])   # -20 under the tilted abdomen
    lf, rf, lb, rb = _legs(3.95, 3.25, 8.75, 4.05, 8.75, 8.4, 1.15, 2.1, claw=-0.1)
    low, wide = (0.35, 0.25) if baby else (0.0, 0.0)
    # one box per trunk segment, the volume painted (methodology review 5, run 24794: the hip a separate raised box). The chest
    # (2.8 wide) tapers into the hips (3.7); the abdomen's top meets the body's at the joint and its tilt lifts the rump
    # the overlay on opossum.jpg (r1/b9/overlay-opossum.png): the photo's back peaks over the hips, ours was level. The abdomen
    # tilts 8 degrees up to the rear about the hip joint, meeting the body's top at the joint; the hind legs turned back upright
    _tilt_legs(lb, rb, -8)
    abdomen = E("abdomen", [6.6, 1.55 - low, 6.15 - wide], [11.1, 6.25, 9.85 + wide], [9.3, 4.05, 8.0], rot=(0, 0, 8), children=[tail, lb, rb])
    body = E("body", [3.1, 1.7 - low, 6.6 - wide], [7.3, 5.7, 9.4 + wide], [5.2, 3.75, 8.0], children=[neck, abdomen, lf, rf])
    return body


def _lowest(shape, a):
    """Lowest point of the body (tails excluded: a tail may lie on the ground) over the animation, or in its held end pose."""
    import entityrender as er
    import make_pinniped_preview as pp
    frames = [max(k["frame"] for k in a["keyframes"])] if a["code"] in FROM_REST else range(0, a["quantityframes"], 2)
    return min(min(p[1] for q in er.quads2(shape, pp.pose_at(a, f)) if not q[4].startswith("tail") for p in q[1]) for f in frames)


def damp_tail(shape, codes, k=0.4):
    """The opossum's long tail swung by the raccoon's hurt and gather goes into the ground: those swings at k of the raccoon's."""
    for a in shape["animations"]:
        if a["code"] in codes:
            for kf_ in a["keyframes"]:
                for n in ("tail", "tail end"):
                    e = kf_["elements"].get(n)
                    if e:
                        for ax in "XYZ":
                            if "rotation" + ax in e:
                                e["rotation" + ax] = round(e["rotation" + ax] * k, 2)


RAC_LOW = {"sit": -0.68, "lie": -0.98, "sleep": -0.86, "eat": -0.39, "death": -0.91, "playdead": -0.91}
FROM_REST = ("death", "playdead")    # these start standing: frame 0 keeps its place


def lift_poses(shape, k):
    """The raccoon's sit, lie, sleep, eat, death... lower its body by offsets meant for its longer legs: on our short-legged
    animals the body sank up to 2.5 voxels into the ground. Each such animation gets a constant body offsetY so its lowest point
    matches the raccoon's (scaled)."""
    sys.path.insert(0, str(HERE.parent))
    for a in shape["animations"]:
        if a["code"] not in RAC_LOW:
            continue
        for _ in range(4):
            d = RAC_LOW[a["code"]] * k - _lowest(shape, a)
            if d <= 0.05:
                break
            have = [kf_ for kf_ in a["keyframes"] if "offsetY" in kf_["elements"].get("body", {})]
            if not have:     # no body offsets yet: a constant offset on every keyframe (rotations untouched)
                if any("rotationX" in kf_["elements"].get("body", {}) for kf_ in a["keyframes"]):
                    for kf_ in a["keyframes"]:
                        b = kf_["elements"].get("body")
                        if b is not None and "rotationX" in b:
                            b.update(offsetX=0.0, offsetY=0.0, offsetZ=0.0)
                    have = [kf_ for kf_ in a["keyframes"] if "offsetY" in kf_["elements"].get("body", {})]
                else:
                    for kf_ in a["keyframes"]:
                        kf_["elements"].setdefault("body", {}).update(offsetX=0.0, offsetY=0.0, offsetZ=0.0)
                    have = a["keyframes"]
            for kf_ in have:
                if a["code"] in FROM_REST and kf_["frame"] == 0:
                    continue
                kf_["elements"]["body"]["offsetY"] = round(kf_["elements"]["body"]["offsetY"] + d, 3)


def build(kind, baby=False, spotted=False):
    """The finished shape: elements, the raccoon's animations plus ours, scaled to K x the real length, standing on y = 0.
    spotted: the western spotted skunk's shape (no tail tip box), scaled by the striped shape's factor so all else matches."""
    root = skunk(baby, spotted) if kind == "skunk" else opossum(baby)
    anims = raccoon_anims()
    anims += skunk_anims(anims) if kind == "skunk" else opossum_anims(anims)
    shape = {"textureWidth": 16, "textureHeight": 16, "textures": {"skin": "game:entity/animal/mammal/raccoon/common-male1"},
             "elements": [to_vs(root)], "animations": anims}
    real, k = BABY[kind] if baby else (REAL_CM[kind], K)
    want = real / CM_PER_BLOCK * 16 * k
    ref = {"elements": [to_vs(skunk(baby))]} if spotted else shape
    k = want / length(ref)
    scale_shape(shape, k)
    ground(shape)
    if kind == "opossum":
        damp_tail(shape, ("hurt",))
    lift_poses(shape, k)
    centre_point(shape)
    return shape


def centre_point(shape):
    """The body's Center attachment point (the raccoon has one on its body; FloatUpWhenStuck uses it: rig run 45318 warned
    without it), at the middle of the body box in its own coordinates."""
    body = shape["elements"][0]
    w = [round((b - a) / 2, 3) for a, b in zip(body["from"], body["to"])]
    body["attachmentpoints"] = [{"code": "Center", "posX": w[0], "posY": w[1], "posZ": w[2],
                                 "rotationX": 0.0, "rotationY": 0.0, "rotationZ": 0.0}]


def size(kind, baby=False):
    """client.size: 1 / K (the model is K x real)."""
    return round(1 / (BABY[kind][1] if baby else K), 4)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "_skunkopossum_preview.png")
    rac = load_shape(RACCOON)
    shapes = [rac, build("skunk"), build("opossum"), build("skunk", True), build("opossum", True)]
    print(render_preview(shapes, out, scale=22, labels=["raccoon (size 1)", "skunk (x K)", "opossum (x K)", "skunk kit", "opossum joey"]))
    for s, n in zip(shapes[1:], ["skunk", "opossum", "skunk kit", "opossum joey"]):
        kd, bb = n.split()[0], " " in n
        print(n, "length %.2f blocks in game" % (length(s) / 16 * size(kd, bb)))
