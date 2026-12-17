"""Shapes of the California ground squirrel, the American beaver and the mountain beaver (make_rodents.py writes them).

Each is a vanilla animal's rig re-proportioned box by box, element names and hierarchy kept, so vanilla's animations drive it:
    groundsquirrel   vanilla's hare (18 boxes + a bushy tail end; walk, run, sniff, dig, sit, sleep) plus an "alert" animation:
                     sitting bolt upright on the haunches, forepaws tucked, the way it watches from a burrow mouth
    beaver           vanilla's raccoon (a pear-shaped body humped at the hips, a small head with a blunt muzzle and orange
                     incisors, short legs, big webbed hind feet, a flat paddle tail) plus a "swim" animation
    mountainbeaver   vanilla's raccoon (a stocky barrel, blunt head nearly as broad as the body, tiny ears, short legs, a stub
                     of a tail)
Model voxels are not real centimetres: the entity's client size scales them (make_rodents.py SIZE).
Coordinates: x runs head (low) to tail, y up, z across (centre 8). Positive rotationZ tips an element's -x end down.
"""
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_coyote_cougar_lib import VANILLA, load_shape, find  # noqa: E402
from make_rodents_lib import put, add, drop, skin_key, ground, ground_anim, plant, anim, anim_drop_elements, anim_scale, anim_offset_scale, cube_faces  # noqa: E402

M = VANILLA / "shapes/entity/animal/mammal"


def _hare():
    return skin_key(load_shape(M / "hare/european-male.json"))


def _raccoon():
    return skin_key(load_shape(M / "raccoon/common-male.json"))


# ---------------------------------------------------------------- California ground squirrel

def groundsquirrel(baby=False):
    s = _hare()
    # torso: a compact, low, level body; chest, rump and neck flush along the back line (no steps between the boxes), the rump
    # a little deeper and wider for the haunches, sloping gently to the tail
    # each torso segment is a wider lower box with a narrower cap on top (inset about 1/6 per side): round, not a brick
    put(s, "body", f=[6.0, 1.5, 6.05], t=[9.6, 4.3, 9.95], o=[7.8, 3.3, 8.0], r=(0, 0, -2))
    put(s, "abdomen", f=[3.0, -0.25, 0.0], t=[7.4, 2.75, 3.9], o=[3.0, 2.75, 1.95], r=(0, 0, -4))   # flush with the chest's sides
    # the neck continues the back cap forward (same width, top flush): no slab standing up at the shoulders
    put(s, "neck", f=[-1.4, 0.65, 0.6], t=[0.7, 3.7, 3.3], o=[0.7, 2.2, 1.35], r=(0, 0, -8))
    # the head tapers to the muzzle in two steps (head, muzzle, nose), the muzzle in line with the head and flush with its chin
    # the head box stops half a voxel short of the top; a crown the head's width (added below) covers all but the front texel,
    # so the top front corner is cut and the muzzle slopes
    # a wedge, not a cube: the head 2.6 wide, a cheek box wider at the back and a narrower crown (both added by _wedge after
    # the young's re-proportioning); the muzzle steps down and in from the forehead
    put(s, "head", f=[-2.2, 0.0, 0.05], t=[0.4, 2.3, 2.65], o=[0.2, 1.4, 1.35], r=(0, 0, 10))
    put(s, "mouth", f=[-0.95, 0.0, 0.5], t=[0.25, 1.6, 2.1], o=[0.25, 0.8, 1.3], r=(0, 0, 4))
    put(s, "nose", f=[-0.3, 1.0, 0.4], t=[0.15, 1.55, 1.2], o=[0.15, 1.3, 0.8], r=(0, 0, 0))   # a small nose pad, not a box
    put(s, "jaw", f=[0.05, -0.2, 0.1], t=[1.15, 0.25, 1.5], o=[1.15, 0.0, 0.8], r=(0, 0, -4))
    put(s, "L ear", f=[1.6, 2.7, 1.95], t=[2.3, 3.6, 2.3], o=[1.95, 2.7, 2.1], r=(12, 0, -8))
    put(s, "R ear", f=[1.6, 2.7, 0.3], t=[2.3, 3.6, 0.65], o=[1.95, 2.7, 0.5], r=(-12, 0, -8))
    # forelegs: short and sturdy (about a third of the chest's width each), a small paw
    for n, z0 in (("L front leg", 2.45), ("R front leg", 0.15)):   # inside the chest's outline
        put(s, n, f=[0.45, -0.85, z0], t=[1.7, 0.9, z0 + 1.3], o=[1.05, 0.7, z0 + 0.65], r=(0, 0, 6))
    for n in ("left front feet", "right front feet"):
        put(s, n, f=[0.1, -0.8, 0.1], t=[1.1, 0.25, 1.2], o=[0.55, 0.25, 0.65], r=(0, 0, -40))
    # hind legs: a rounded haunch on the rump's side, a short hind foot laid forward (not the hare's 4-voxel foot)
    for n, z0 in (("L back leg", 2.5), ("R back leg", 0.1)):   # the haunches inside the rump's outline, not slabs on its sides
        put(s, n, f=[1.6, -0.55, z0], t=[3.9, 2.4, z0 + 1.3], o=[2.7, 2.4, z0 + 0.65], r=(0, 0, 10))
    for n in ("L back feet", "R back feet"):
        put(s, n, f=[0.6, -1.45, 0.1], t=[1.5, 0.55, 1.1], o=[1.0, 0.55, 0.6], r=(0, 0, -64))
    # the tail: a grizzled brush about 3/4 of the head and body, rooted in the rump (no gap), carried out behind and drooping, the
    # brush broader than deep, the end lifting a little
    # a bushy, rounded brush about half the body's length: root, full middle, tapering tip (no flat slab)
    put(s, "tail", f=[3.7, 1.6, 0.8], t=[5.7, 3.6, 3.4], o=[3.8, 2.6, 2.1], r=(0, 0, -20))
    add(s, "tail", "tail end", f=[1.5, -0.3, -0.2], t=[4.5, 2.4, 2.8], o=[1.5, 1.0, 1.3], r=(0, 0, 8))
    add(s, "tail end", "tail tip", f=[2.7, 0.45, 0.4], t=[4.5, 2.05, 2.2], o=[2.7, 1.25, 1.3], r=(0, 0, 6))
    # caps: the same width (2.7) and height (0.9) on chest and rump, meeting flush over the joint
    add(s, "body", "back cap", f=[0.0, 2.8, 0.6], t=[3.6, 3.7, 3.3], o=[1.8, 2.8, 1.95])
    add(s, "abdomen", "rump cap", f=[0.0, 2.95, 0.6], t=[4.25, 3.85, 3.3], o=[2.1, 2.95, 1.95])
    if baby:
        _babyfy(s, head=1.16, muzzle=0.6, legs=0.72, torso=0.8, tail=0.7)
    # California ground squirrel ears, measured from photos (rodents-r1.md, "Ear measurement"): from the front each ear is 0.19
    # of the head's width at the eyes wide; in profile 0.30 of the head's height long and 0.24 of it tall over the crown. Head
    # 2.6 wide, 2.8 tall with its crown: ears 0.5 thick, 0.84 long, 0.7 over the crown, on the crown's edges
    _wedge(s, inset=0.3, crown_h=0.5, crown_x0=0.52, cheek_out=0.4, cheek_x0=0.5, cheek_h=0.5, ear=(0.5, 0.82, 0.5, 1.0), ear_y=0.2)
    # the hare's animations were made for its long legs and big hops: calm the strides for short legs, and the tail flick for a
    # long brush (the hare's scut cocks straight up)
    for code in ("walk", "run"):
        for n in ("L back leg", "R back leg", "L back feet", "R back feet", "L front leg", "R front leg", "left front feet", "right front feet"):
            anim_scale(s, code, n, 0.75)
    for a in s["animations"]:
        anim_scale(s, a["code"], "tail", 0.35)
    anim_offset_scale(s, 0.7)
    _alert_squirrel(s)
    ground(s)
    _plant(s, ("L front leg", "left front feet"), ("R front leg", "right front feet"), ("L back leg", "L back feet"), ("R back leg", "R back feet"))
    ground(s)
    ground_anim(s, "alert")
    return s


def _alert_squirrel(s):
    """Bolt upright on the haunches: the body stands about 70 degrees up from the rump, the head level and alert, forepaws tucked
    against the chest, the tail flat on the ground behind. A slow breath (frames 0-15-30) so it is not frozen."""
    def kf(lift):
        return {
            "body": {"rotationZ": -74 - lift, "offsetX": 1.6, "offsetY": 1.2},
            "abdomen": {"rotationZ": 12},
            "neck": {"rotationZ": 20},
            "head": {"rotationZ": 48 + lift * 0.3},
            "L front leg": {"rotationZ": 70, "offsetX": 0.2},
            "R front leg": {"rotationZ": 70, "offsetX": 0.2},
            "left front feet": {"rotationZ": 40},
            "right front feet": {"rotationZ": 40},
            "L back leg": {"rotationZ": 62, "offsetY": 0.6},
            "R back leg": {"rotationZ": 62, "offsetY": 0.6},
            "L back feet": {"rotationZ": -6},
            "R back feet": {"rotationZ": -6},
            "tail": {"rotationZ": 66},
            "tail end": {"rotationZ": -14},
            "L ear": {"rotationZ": -6},
            "R ear": {"rotationZ": -6},
        }
    anim(s, "alert", [(0, kf(0)), (15, kf(1.5)), (29, kf(0))], qf=30, name="Alert")


# ---------------------------------------------------------------- beavers (vanilla's raccoon rig)

def _raccoon_common(s):
    # the raccoon's fur cheek planes and its item-in-mouth slot are not part of either animal
    for n in ("R cheek", "L cheek", "itemInMouth"):
        drop(s, n)
    anim_drop_elements(s, {"R cheek", "L cheek", "itemInMouth"})


def _el(name, f, t, o=None, r=(0, 0, 0), children=()):
    e = {"name": name, "from": [round(v, 4) for v in f], "to": [round(v, 4) for v in t],
         "rotationOrigin": [round(v, 4) for v in (o or f)], "faces": cube_faces()}
    for k, v in zip(("rotationX", "rotationY", "rotationZ"), r):
        if v:
            e[k] = v
    if children:
        e["children"] = list(children)
    return e


def beaver(baby=False):
    """A dedicated shape (round 1 batch 7; the raccoon rig gained nothing in two graded runs): 15 boxes. A loaf torso in two
    animated segments (chest, hips), each a lower box with its own cap (inset 1/6 per side, same height and width, meeting flush
    at the joint, which is also the hips' pivot); legs and haunches inside the outline, only forearms and the big webbed hind
    feet showing; a low blunt head tapering to the muzzle, incisors under it; a furred tail root and the flat scaly paddle.
    Animations of its own for every code the entity and its AI call: walk, run, idle, sniff, sit, sleep, eat, gather, swim,
    hurt, death, attack."""
    W = 5.0                      # torso width (both segments), cap inset W/6 per side
    ci = round(W / 6, 3)
    # the caps stand only half a voxel proud (run 20889: a full voxel read as a raised plank); the trunk boxes are half a voxel
    # taller instead, so the top line and the hips' pivot stay where they were
    hips = _el("abdomen", f=[5.0, -0.3, 0.0], t=[10.2, 3.9, W], o=[5.1, 4.4, W / 2], r=(0, 0, -14), children=[
        _el("rump cap", f=[0.0, 4.2, ci], t=[5.2, 4.7, W - ci], o=[2.6, 4.2, W / 2]),
        _el("L back leg", f=[1.4, -1.2, 2.9], t=[4.4, 2.2, 4.7], o=[2.9, 2.0, 3.8], r=(0, 0, 10), children=[
            _el("L back feet", f=[-2.2, -0.15, -0.4], t=[1.6, 0.65, 2.2], o=[1.4, 0.3, 0.9], r=(0, 0, -10))]),
        _el("R back leg", f=[1.4, -1.2, 0.3], t=[4.4, 2.2, 2.1], o=[2.9, 2.0, 1.2], r=(0, 0, 10), children=[
            _el("R back feet", f=[-2.2, -0.15, -0.4], t=[1.6, 0.65, 2.2], o=[1.4, 0.3, 0.9], r=(0, 0, -10))]),
        _el("tail", f=[4.8, 0.7, 1.0], t=[7.0, 2.3, 4.0], o=[5.0, 1.5, 2.5], r=(0, 0, -12), children=[
            _el("tail end", f=[1.8, 0.3, -0.4], t=[7.2, 1.3, 3.4], o=[1.8, 0.8, 1.5], r=(0, 0, 12))]),
    ])
    # a wedge: the skull 3.2 wide, cheeks wider at the back and a narrower crown (added by _wedge, with the ears, after the
    # young's re-proportioning); the muzzle a voxel lower than the forehead and narrower, the incisors under it
    head = _el("head", f=[-3.0, 0.3, 0.9], t=[0.4, 2.8, 4.1], o=[0.2, 1.5, 2.5], r=(0, 0, 4), children=[
        _el("mouth", f=[-1.2, 0.0, 0.6], t=[0.15, 1.6, 2.6], o=[0.15, 0.8, 1.6], children=[
            _el("teeth", f=[-0.05, -0.28, 0.6], t=[0.25, 0.3, 1.4], o=[0.25, 0.0, 1.0])]),
    ])
    body = _el("body", f=[3.5, 1.6, 8 - W / 2], t=[8.6, 5.5, 8 + W / 2], o=[8.6, 6.0, 8.0], r=(0, 0, 5), children=[
        _el("back cap", f=[0.0, 3.9, ci], t=[5.1, 4.4, W - ci], o=[2.5, 3.9, W / 2]),
        head,
        _el("L front leg", f=[0.9, -1.6, 2.9], t=[2.5, 1.6, 4.5], o=[1.7, 1.4, 3.7], r=(0, 0, -5)),
        _el("R front leg", f=[0.9, -1.6, 0.5], t=[2.5, 1.6, 2.1], o=[1.7, 1.4, 1.3], r=(0, 0, -5)),
        hips,
    ])
    s = {"textureWidth": 16, "textureHeight": 16, "textures": {"skin": "game:entity/animal/mammal/raccoon/common-male1"},
         "elements": [body], "animations": []}
    if baby:
        _babyfy(s, head=1.16, muzzle=0.6, legs=0.75, torso=0.8, tail=0.7)
    _wedge(s, inset=0.35, crown_h=0.5, crown_x0=0.48, cheek_out=0.4, cheek_x0=0.5, cheek_h=0.6, ear=(0.68, 0.84, 0.3, 0.45))
    _beaver_anims(s)
    ground(s)
    for leg in ("L front leg", "R front leg"):
        plant(s, leg, leg, target=0.0)
    for leg, foot in (("L back leg", "L back feet"), ("R back leg", "R back feet")):
        plant(s, leg, foot, target=0.0)
    ground(s)
    for code in ("sit", "sleep", "death", "eat", "gather"):
        ground_anim(s, code)
    return s


SWIM_LIFT = 0.6


def _beaver_anims(s):
    LEGS = ("L front leg", "R front leg", "L back leg", "R back leg")

    def gait(code, qf, amp_f, amp_h, bob, pitch, diag=True):
        fr = []
        n = 4
        for i in range(n):
            ph = (1, 0, -1, 0)[i]
            oth = -ph if diag else ph
            fr.append((i * qf // n, {
                "L front leg": {"rotationZ": amp_f * ph}, "R front leg": {"rotationZ": amp_f * oth},
                "L back leg": {"rotationZ": -amp_h * oth}, "R back leg": {"rotationZ": -amp_h * ph},
                "body": {"rotationZ": pitch * ph, "offsetY": bob * abs(ph)},
                "abdomen": {"rotationZ": -pitch * ph * 1.3},
                "head": {"rotationZ": 3 * ph},
                "tail": {"rotationY": 5 * ph}, "tail end": {"rotationY": 4 * ph}}))
        anim(s, code, fr, qf=qf, name=code.capitalize())

    gait("walk", 40, 20, 18, 0.12, 1.5)
    gait("run", 24, 34, 32, 0.3, 6, diag=False)   # a bounding gallop: forelegs together, hind legs together
    anim(s, "idle", [(0, {"body": {"offsetY": 0.0}, "head": {"rotationZ": 0}}),
                     (30, {"body": {"offsetY": 0.06}, "head": {"rotationZ": -2}})], qf=60, name="Idle")
    anim(s, "sniff", [(0, {"head": {"rotationZ": 0}}), (12, {"head": {"rotationZ": -14, "rotationY": 10}}),
                      (28, {"head": {"rotationZ": -12, "rotationY": -12}}), (44, {"head": {"rotationZ": -6, "rotationY": 4}}),
                      (58, {"head": {"rotationZ": 0}})], qf=60, name="Sniff", on_end="Stop")
    # sitting up on the haunches and the tail: the chest raised, the hips staying flat, the forepaws held at the chest
    # the whole loaf tips back onto the rump (the hips hinge at the top of the joint, so they must not open against the chest:
    # they bend only a little, which closes the belly side); the head levelled, the hind feet flat, the paddle along the ground
    sit = {"body": {"rotationZ": -40}, "abdomen": {"rotationZ": 6}, "head": {"rotationZ": 30},
           "L front leg": {"rotationZ": -25}, "R front leg": {"rotationZ": -25},
           "L back leg": {"rotationZ": 34}, "R back leg": {"rotationZ": 34}, "tail": {"rotationZ": 40}, "tail end": {"rotationZ": -6}}
    sit2 = {k: dict(v) for k, v in sit.items()}
    sit2["head"] = {"rotationZ": 36, "rotationY": 6}
    anim(s, "sit", [(0, sit), (15, sit2), (29, sit)], qf=30, name="Sit")
    # lying on the belly, legs folded under, head resting forward, breathing
    lie = {"L front leg": {"rotationZ": -80}, "R front leg": {"rotationZ": -80}, "L back leg": {"rotationZ": 60},
           "R back leg": {"rotationZ": 60}, "L back feet": {"rotationZ": -55}, "R back feet": {"rotationZ": -55},
           "head": {"rotationZ": 10}, "abdomen": {"rotationZ": 6}, "tail": {"rotationZ": 8}, "tail end": {"rotationZ": -6}}
    lie2 = {k: dict(v) for k, v in lie.items()}
    lie2["abdomen"] = {"rotationZ": 7.5}
    anim(s, "sleep", [(0, lie), (15, lie2), (29, lie)], qf=30, name="Sleep")
    anim(s, "eat", [(0, {"head": {"rotationZ": 22}, "body": {"rotationZ": 4}}), (10, {"head": {"rotationZ": 27}, "body": {"rotationZ": 4}}),
                    (20, {"head": {"rotationZ": 22}, "body": {"rotationZ": 4}}), (30, {"head": {"rotationZ": 27}, "body": {"rotationZ": 4}})],
         qf=40, name="Eat")
    anim(s, "gather", [(0, {"head": {"rotationZ": 0}}), (15, {"head": {"rotationZ": 34}, "body": {"rotationZ": 8}}),
                       (32, {"head": {"rotationZ": 30}, "body": {"rotationZ": 7}}), (48, {"head": {"rotationZ": 0}, "body": {"rotationZ": 0}})],
         qf=50, name="Gather", on_end="Stop", on_stop="PlayTillEnd")
    # swimming low at the surface: level, forepaws tucked, the webbed hind feet kicking together, the paddle sculling
    # SWIM_LIFT: the model rides that many voxels over the entity's position afloat (floatatsurface holds the position at its
    # depth under the surface; the lift brings the eyes, nose and the top of the back clear of it)
    def sw(ph, amp=1.0):
        k = (1, 0.2, -1, 0.2)[ph] * amp
        return {"body": {"rotationZ": -5, "offsetY": SWIM_LIFT}, "abdomen": {"rotationZ": 10}, "head": {"rotationZ": -8},
                "L front leg": {"rotationZ": -65}, "R front leg": {"rotationZ": -65},
                "L back leg": {"rotationZ": -8 + 10 * k}, "R back leg": {"rotationZ": -8 + 10 * k},   # the haunch stays in the outline
                "L back feet": {"rotationZ": -28 + 26 * k}, "R back feet": {"rotationZ": -28 + 26 * k},
                "tail": {"rotationZ": 6 + 3 * k}, "tail end": {"rotationZ": -10 - 6 * k}}
    anim(s, "swim", [(0, sw(0)), (8, sw(1)), (16, sw(2)), (24, sw(3))], qf=32, name="Swim")
    # afloat and still (the Idle + Swim controls): the same low pose, a slow gentle paddle
    anim(s, "swimidle", [(0, sw(0, 0.3)), (12, sw(1, 0.3)), (24, sw(2, 0.3)), (36, sw(3, 0.3))], qf=48, name="Swimidle")
    anim(s, "hurt", [(0, {"body": {"offsetX": 0}, "head": {"rotationZ": 0}}), (6, {"body": {"offsetX": 0.4}, "head": {"rotationZ": -12}}),
                     (18, {"body": {"offsetX": 0}, "head": {"rotationZ": 0}})], qf=20, name="Hurt", on_end="Stop", on_stop="PlayTillEnd")
    anim(s, "death", [(0, {"body": {"rotationX": 0}}), (12, {"body": {"rotationX": 80}, "head": {"rotationZ": 10}}),
                      (29, {"body": {"rotationX": 88}, "head": {"rotationZ": 12}, "L front leg": {"rotationZ": -20}, "R back leg": {"rotationZ": 15}})],
         qf=30, name="Death", on_end="Hold", on_stop="PlayTillEnd")
    anim(s, "attack", [(0, {"body": {"offsetX": 0}, "head": {"rotationZ": 0}}), (10, {"body": {"offsetX": -0.8}, "head": {"rotationZ": 14}}),
                       (18, {"body": {"offsetX": -0.6}, "head": {"rotationZ": -6}}), (28, {"body": {"offsetX": 0}, "head": {"rotationZ": 0}})],
         qf=30, name="Attack", on_end="Stop", on_stop="PlayTillEnd")


def mountainbeaver(baby=False):
    s = _raccoon()
    _raccoon_common(s)
    # a stocky barrel on short legs, level backed, the rump round; chest, rump and neck flush along the back line
    # round and low: a short chest and rump the same width, the rump deeper; the neck inside the chest (none shows)
    put(s, "body", f=[4.6, 1.5, 6.05], t=[7.9, 4.3, 9.95], o=[6.25, 3.3, 8.0], r=(0, 0, 3))
    put(s, "abdomen", f=[3.1, -0.4, 0.0], t=[6.5, 2.8, 3.9], o=[3.2, 3.7, 1.95], r=(0, 0, -6))
    put(s, "neck", f=[-0.4, 0.4, 0.6], t=[0.6, 3.2, 3.3], o=[0.6, 2.0, 1.35], r=(0, 0, -3))
    # a blunt head nearly as broad as the body; the muzzle in line, flush with the chin and almost as wide, the pink nose one step
    # narrower on top; tiny round ears, small eyes
    # the head sunk into the shoulders (its back half a voxel inside the chest, its top below the back line); a wedge: cheeks
    # wider at the back, a narrower crown (added by _wedge with the tiny ears), the muzzle a voxel lower and narrower
    # run 20889: the head was as tall as the body; now about 0.75 of it with the crown, short and round, its top at the chest's
    # top under the back cap; the snout blunt (a short muzzle)
    put(s, "head", f=[-1.8, -0.4, 0.05], t=[0.8, 2.0, 2.65], o=[0.8, 1.0, 1.35], r=(0, 0, -1))
    put(s, "mouth", f=[-0.6, 0.0, 0.4], t=[0.3, 1.4, 2.2], o=[0.3, 0.7, 1.3], r=(0, 0, 4))
    put(s, "nose", f=[-0.2, 0.85, 0.55], t=[0.3, 1.35, 1.25], o=[0.3, 1.1, 0.9], r=(0, 0, 0))   # a small pink pad, not a square
    put(s, "jaw", f=[0.1, -0.3, 0.2], t=[1.0, 0.2, 1.6], o=[1.0, -0.05, 0.9], r=(0, 0, -5))
    # stout legs, coat to the wrist, broad pale feet with long claws in front (it digs)
    for n, z0 in (("L front leg", 2.15), ("R front leg", 0.2)):   # inside the chest's outline
        put(s, n, f=[0.5, -0.75, z0], t=[2.1, 1.3, z0 + 1.55], o=[1.3, 1.1, z0 + 0.75], r=(0, 0, -6))
    for n in ("L front feet", "R front feet"):
        put(s, n, f=[-0.55, -0.6, -0.05], t=[1.25, 0.05, 1.6], o=[0.6, 0.05, 0.75], r=(0, 0, -2))
    for n, z0 in (("L back leg", 2.3), ("R back leg", 0.1)):   # the haunches inside the rump's outline
        put(s, n, f=[0.8, -0.5, z0], t=[3.2, 2.5, z0 + 1.5], o=[2.0, 2.3, z0 + 0.75], r=(0, 0, 8))
    for n in ("L back feet", "R back feet"):
        put(s, n, f=[-0.9, -0.75, -0.05], t=[1.55, -0.05, 1.6], o=[1.2, -0.05, 0.75], r=(0, 0, -3))
    # a stub of a tail, half hidden in the rump fur; no tail end
    put(s, "tail", f=[3.2, 1.5, 1.4], t=[4.0, 2.3, 2.5], o=[3.3, 1.9, 1.95], r=(0, 0, -30))
    drop(s, "tail end")
    anim_drop_elements(s, {"tail end"})
    # each torso segment a wider lower box under a narrower cap (inset about 1/6 per side): a rounded barrel, not a brick
    # caps the same width (2.7) and height (1.0) on chest and rump, meeting flush over the joint
    add(s, "body", "back cap", f=[0.0, 2.8, 0.6], t=[3.3, 3.8, 3.3], o=[1.65, 2.8, 1.95])
    add(s, "abdomen", "rump cap", f=[0.0, 3.2, 0.6], t=[3.4, 4.2, 3.3], o=[1.7, 3.2, 1.95])
    if baby:
        _babyfy(s, head=1.15, muzzle=0.85, legs=0.75, torso=0.8, tail=1.0)
    _wedge(s, inset=0.3, crown_h=0.4, crown_x0=0.45, cheek_out=0.4, cheek_x0=0.5, cheek_h=0.55, ear=(0.6, 0.76, 0.25, 0.35))
    ground(s)
    _plant(s, *RACCOON_LEGS)
    ground(s)
    return s


def _wedge(s, inset, crown_h, crown_x0, cheek_out, cheek_x0, cheek_h, ear=None, ear_y=None):
    """A rodent head is a wedge, not a cube: on the head box (front at its low x) a crown narrower by `inset` per side over the
    back (from crown_x0 of its length), and a cheek box wider by `cheek_out` per side over the back lower part, so the face
    tapers to the nose from above and from the front. Built from the head's final size (after _babyfy). `ear` = (x0, x1 as
    fractions of the head's length, width, height): small ears straddling the crown's side edges, their base ear_y over the
    head box's top. The crown is one texel high and starts behind the eyes; its top and the head's ledge are painted as one
    surface (make_rodents.LEDGE), so it reads as the skull's taper, not a helmet (run 20889)."""
    hd = find(s, "head")
    hl, hh, hw = (hd["to"][i] - hd["from"][i] for i in range(3))
    add(s, "head", "crown", f=[crown_x0 * hl, hh, inset], t=[hl, hh + crown_h, hw - inset], o=[hl / 2, hh, hw / 2])
    add(s, "head", "cheek", f=[cheek_x0 * hl, 0.0, -cheek_out], t=[hl, cheek_h * hh, hw + cheek_out], o=[hl / 2, 0.0, hw / 2])
    if ear:
        x0, x1, ew, eh = ear
        y = hh + (crown_h * 0.4 if ear_y is None else ear_y)
        for n, z in (("L ear", hw - inset - ew / 2), ("R ear", inset - ew / 2)):
            f, t = [x0 * hl, y, z], [x1 * hl, y + eh, z + ew]
            o = [(f[0] + t[0]) / 2, y, z + ew / 2]
            try:
                put(s, n, f=f, t=t, o=o)
            except KeyError:
                add(s, "head", n, f, t, o)


RACCOON_LEGS = (("L front leg", "L front feet"), ("R front leg", "R front feet"), ("L back leg", "L back feet"), ("R back leg", "R back feet"))


def _plant(s, *pairs):
    """Every foot on the ground (y = 0 after ground()): legs lengthened or shortened at the lower end to reach it."""
    for leg, foot in pairs:
        plant(s, leg, foot, target=0.0)


# ---------------------------------------------------------------- young

def _babyfy(s, head, muzzle, legs, torso, tail):
    """A young animal with its own proportions, not a scaled adult: the head larger (about its centre), the muzzle shorter, the
    legs shorter (the body sits lower), the rump shorter and so the body rounder, the tail shorter; the entity's size does the
    rest."""
    def scale(name, k, about="center", axes=(1, 1, 1)):
        e = find(s, name)
        c = [(e["from"][i] + e["to"][i]) / 2 for i in range(3)] if about == "center" else e["rotationOrigin"]
        ks = [k if a else 1 for a in axes]
        frm = [c[i] + (e["from"][i] - c[i]) * ks[i] for i in range(3)]
        to = [c[i] + (e["to"][i] - c[i]) * ks[i] for i in range(3)]
        put(s, name, f=frm, t=to)
    scale("head", head)
    # the shorter muzzle: its nose, jaw and teeth ride back with its front (put() would leave them floating ahead of it)
    kids = [(c, copy.deepcopy({k: c[k] for k in ("from", "to", "rotationOrigin")})) for c in find(s, "mouth").get("children") or []]
    scale("mouth", muzzle, about="origin", axes=(1, 0, 0))
    for c, was in kids:
        c.update(was)
    for n in ("L front leg", "R front leg", "L back leg", "R back leg"):
        # the foot rides up with the shortened leg's lower end (put() would keep it where it was, leaving a gap under the leg)
        kids = [(c, copy.deepcopy({k: c[k] for k in ("from", "to", "rotationOrigin")})) for c in find(s, n).get("children") or []]
        scale(n, legs, about="origin", axes=(0, 1, 0))
        for c, was in kids:
            c.update(was)
    # a shorter rump: its children (hind legs, tail, ridge) ride back with the rump's end, keeping their own sizes
    ab = find(s, "abdomen")
    ln = ab["to"][0] - ab["from"][0]
    ab["to"][0] = round(ab["from"][0] + ln * torso, 4)
    for c in ab.get("children") or []:
        if c["name"] == "rump cap":   # the cap shortens with the rump
            for key in ("from", "to", "rotationOrigin"):
                c[key][0] = round(c[key][0] * torso, 4)
            continue
        d = (c["from"][0] + c["to"][0]) / 2 * (torso - 1)
        for key in ("from", "to", "rotationOrigin"):
            c[key][0] = round(c[key][0] + d, 4)
    for n in ("tail", "tail end"):
        try:
            scale(n, tail, about="origin", axes=(1, 0, 0))
        except KeyError:
            pass
    try:   # the tip rides in with the shortened tail end, keeping its own size
        tip = find(s, "tail tip")
        d = tip["from"][0] * (tail - 1)
        for key in ("from", "to", "rotationOrigin"):
            tip[key][0] = round(tip[key][0] + d, 4)
    except KeyError:
        pass


# the entity's client size (model voxels to blocks), adult and young: head and body 26 cm (ground squirrel), 85 cm (beaver), 35 cm
SIZE = {"groundsquirrel": (0.45, 0.3), "beaver": (0.9, 0.6), "mountainbeaver": (0.52, 0.34)}

SHAPES = {"groundsquirrel": groundsquirrel, "beaver": beaver, "mountainbeaver": mountainbeaver}


def build(kind, age):
    return copy.deepcopy(SHAPES[kind](baby=(age == "baby")))
