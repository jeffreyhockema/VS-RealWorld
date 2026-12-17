"""Our own keyframes for the parametric equid rig (make_equid_rig.py): every animation code the horse's entities name
(idle, walk, walkback, trot, canter, run, gallop, jump, swim, charge, stot, turn-left/right, eat, sit, sleep, roar, attack,
hurt, die, dead and the wounded set), written for a horse rather than borrowed from the elk.

Conventions (the game's): a keyframe's rotation is added to the element's rest rotation; rotationZ turns about the joint so that
a positive value swings the lower end of a hanging segment backward (+x), and lifts the back end of a level one; offsets are
in voxels in the element's own frame. Leg joints: the forearm turns at the elbow (ArmUp), the cannon at the knee (ArmLow),
the pastern at the fetlock; the thigh at the hip (LegUp Taper), the gaskin at the stifle (LegUp), the hind cannon at the hock
(LegLow, flexion is negative: the foot comes forward), the pastern at the fetlock.

Gaits are generated from a footfall table: per leg the phase at which the hoof strikes, the stance fraction, the reach and
the fold; between keyframes the game interpolates linearly, so the gaits are sampled every few frames.
"""
import math

LEGS = ("L F", "R F", "L H", "R H")


def sin01(t):
    return math.sin(math.pi * max(0.0, min(1.0, t)))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def R(z=0.0, x=0.0, y=0.0):
    return {"rotationX": round(x, 2), "rotationY": round(y, 2), "rotationZ": round(z, 2)}


def O(x=0.0, y=0.0, z=0.0):
    return {"offsetX": round(x, 3), "offsetY": round(y, 3), "offsetZ": round(z, 3)}


def J(*ds):
    """One element's rotation and offset together."""
    out = {}
    for d in ds:
        out.update(d)
    return out


def merge(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            out.setdefault(k, {}).update(v)
    return out


def anim(code, frames, keys, end="Repeat", stopped="EaseOut"):
    """keys: [(frame, {element: {rotation/offset}})]; every element named anywhere gets a value at every keyframe (zero if
    missing), so the game never holds an earlier frame's value.
    Every key frame must be below `frames` (the game refuses a key at frame == quantityframes: run 1142 crashed on it). As in
    vanilla's elk, a loop ends one key short and the game wraps to frame 0 (the closing key equals the first, so it is
    dropped); a played-once animation (Hold, EaseOut, Stop) has its last key moved to frames - 1."""
    if end == "Repeat":
        keys = [(f, k) for f, k in keys if f < frames]
    else:
        last = max(f for f, _ in keys)
        if last >= frames:
            final = [k for f, k in keys if f == last][-1]
            keys = [(f, k) for f, k in keys if f < frames - 1] + [(frames - 1, final)]
    names = sorted({n for _, k in keys for n in k})
    kfs = []
    for f, k in keys:
        el = {}
        for n in names:
            v = dict(k.get(n, {}))
            rot = {"rotationX": 0.0, "rotationY": 0.0, "rotationZ": 0.0}
            rot.update({a: b for a, b in v.items() if a.startswith("rotation")})
            el[n] = rot
            offs = {a: b for a, b in v.items() if a.startswith("offset")}
            if offs or any("offsetX" in kk.get(n, {}) for _, kk in keys):
                o = {"offsetX": 0.0, "offsetY": 0.0, "offsetZ": 0.0}
                o.update(offs)
                el[n].update(o)
        kfs.append({"frame": int(f), "elements": el})
    assert max(kf["frame"] for kf in kfs) < frames, (code, frames)
    return {"name": code, "code": code, "quantityframes": frames, "onActivityStopped": stopped, "onAnimationEnd": end, "keyframes": kfs}


# ----------------------------------------------------------------------------- legs

def leg_pose(side_kind, sw, flex, past, hip=0.0):
    """One leg's joints. sw: the whole leg's swing (positive back); flex: the knee or hock fold; past: the fetlock."""
    s, k = side_kind.split()
    if k == "F":
        return {s + " ArmUp": R(sw), s + " ArmLow": R(flex), s + " Front Pastern": R(past)}
    # hind: the swing is shared between the hip (thigh) and the stifle (gaskin); the hock folds the other way
    return {s + " LegUp Taper": R(sw * 0.45 + hip), s + " LegUp": R(sw * 0.55), s + " LegLow": R(-flex * 0.9), s + " Hind Pastern": R(past)}


def gait_leg(p, g, fore):
    """(swing, fold, fetlock) at phase p of the stride: 0 = the hoof strikes ahead."""
    st, (fwd, back), fold = g["stance"], g["reach"], g["fold"]
    if p < st:                                  # stance: the planted leg sweeps from forward to back
        q = p / st
        sw = fwd + (back - fwd) * q
        return sw, 0.0, -g.get("sink", 8.0) * sin01(q) + (g.get("push", 0.0) * max(0.0, q - 0.75) / 0.25)
    q = (p - st) / (1 - st)                     # swing: lift and fold, then reach forward and straighten
    sw = back + (fwd - back) * (1 - (1 - q) ** 2.2)
    lift = sin01(min(1.0, q * 1.15))
    if fore:                                    # the forearm comes up as the knee folds (else the folded cannon kneels in the air)
        sw -= g.get("flift", 0.25) * fold * lift
    return sw, fold * lift * (1.0 if fore else g.get("hfold", 0.85)), fold * 0.5 * lift


def gait(code, frames, g, step=2, reverse=False):
    keys = []
    for f in range(0, frames + 1, step):
        f = min(f, frames)
        t = f / frames
        if reverse:
            t = 1.0 - t
        k = {}
        for leg, ph in g["phases"].items():
            p = (t + ph) % 1.0
            sw, fl, pa = gait_leg(p, g, leg.endswith("F"))
            k.update(leg_pose(leg, sw, fl, pa))
        # the body: a bob twice a stride (once for the 3-beat canter), a rock fore and aft, the head's nod against it
        n = g.get("beats", 2)
        k["BodyRear"] = J(O(y=-g.get("bob", 0.3) * (0.5 + 0.5 * math.cos(2 * math.pi * n * t))),
                              R(z=g.get("rock", 0.0) * math.sin(2 * math.pi * t + g.get("rock_ph", 0.0))))
        k["Neck"] = R(z=g.get("neck", 0.0) + g.get("nod", 2.0) * math.sin(2 * math.pi * n * t + g.get("nod_ph", 0.0)))
        k["HeadJoint"] = R(z=g.get("head", 0.0) - g.get("nod", 2.0) * 0.4 * math.sin(2 * math.pi * n * t + g.get("nod_ph", 0.0)))
        k["TailRoot"] = R(z=g.get("tail", 0.0), x=g.get("tail_sway", 3.0) * math.sin(2 * math.pi * t))
        for s, sg in (("L", 1), ("R", -1)):
            k[s + " Ear"] = R(z=g.get("ears", 0.0))
        keys.append((f, k))
        if f == frames:
            break
    return anim(code, frames, keys)


# footfalls: the phase added to the time, so a leg strikes at t = 1 - phase
WALK = dict(phases={"L H": 0.0, "L F": 0.75, "R H": 0.5, "R F": 0.25}, stance=0.62, reach=(-16.0, 15.0), fold=42.0,
            bob=0.25, nod=6.0, nod_ph=0.6, sink=6.0, tail=4.0)
TROT = dict(phases={"L H": 0.0, "R F": 0.0, "R H": 0.5, "L F": 0.5}, stance=0.44, reach=(-20.0, 18.0), fold=64.0,
            bob=0.6, nod=1.2, head=-4.0, sink=9.0, push=6.0, tail=8.0)
CANTER = dict(phases={"L H": 0.0, "R H": 0.78, "L F": 0.78, "R F": 0.58}, stance=0.40, reach=(-26.0, 22.0), fold=78.0,
              bob=0.8, beats=1, rock=4.0, rock_ph=0.4, nod=5.0, nod_ph=0.4, head=-6.0, neck=4.0, sink=10.0, push=8.0, tail=18.0)
GALLOP = dict(phases={"L H": 0.0, "R H": 0.9, "L F": 0.62, "R F": 0.52}, stance=0.30, reach=(-34.0, 30.0), fold=95.0,
              bob=1.0, beats=1, rock=6.0, rock_ph=0.4, nod=7.0, nod_ph=0.4, head=-10.0, neck=10.0, sink=10.0, push=10.0,
              tail=30.0, ears=-25.0, hfold=0.55)
SWIM = dict(phases={"L H": 0.0, "R F": 0.0, "R H": 0.5, "L F": 0.5}, stance=0.5, reach=(-30.0, 22.0), fold=70.0,
            bob=0.4, nod=2.0, head=-14.0, neck=-6.0, sink=0.0, tail=40.0)


# ----------------------------------------------------------------------------- still poses

# the body's drop scales with the species' legs (the rig's sl) and its turn onto the side with the trunk's height and width;
# animations(P) sets them (1 for the horse)
KL, KM, KZ = 1.0, 1.0, 1.0


def lying(head_down=0.0):
    """Lying on the brisket, the legs folded under (sit, sleep, the wounded set)."""
    k = {"BodyRear": J(O(y=-12.6 * KL), R(z=-1.0))}
    for s, sg in (("L", 1), ("R", -1)):
        k.update({s + " ArmUp": R(z=96.0), s + " ArmLow": R(z=-168.0), s + " Front Pastern": R(z=-20.0)})
        k.update({s + " LegUp Taper": R(z=-38.0), s + " LegUp": R(z=112.0), s + " LegLow": R(z=-140.0), s + " Hind Pastern": R(z=-30.0)})
    # the near hind leg out to the side a little, as a horse lies
    k["L LegUp Taper"]["rotationX"] = 14.0
    k["Neck"] = R(z=6.0 + head_down * 0.6)
    k["Neck2"] = R(z=head_down * 0.4)
    k["HeadJoint"] = R(z=-8.0 + head_down * 0.5)
    k["TailRoot"] = R(z=55.0)                   # the tail laid out behind on the ground
    return k


def on_side():
    """Flat on the near side (die's end, dead): the whole animal turned over on the ground, the legs out."""
    # turned about the ground under the middle: local y becomes world z, local z world -y
    k = {"Origin": J(R(x=90.0), O(y=-19.0 * KM, z=-5.0 * KZ)), "BodyRear": R()}
    for s in ("L", "R"):
        k.update({s + " ArmUp": R(z=-18.0), s + " ArmLow": R(z=24.0), s + " Front Pastern": R(z=6.0)})
        k.update({s + " LegUp Taper": R(z=-10.0), s + " LegUp": R(z=14.0), s + " LegLow": R(z=-22.0), s + " Hind Pastern": R(z=6.0)})
    k["Neck"] = R(z=24.0)
    k["HeadJoint"] = R(z=-30.0)
    k["TailRoot"] = R(z=72.0)
    k["Jaw"] = R(z=8.0)
    return k


def stand():
    return {}


def blend(a, b, t):
    """Pose between a and b (missing values are zero)."""
    out = {}
    for n in set(a) | set(b):
        va, vb = a.get(n, {}), b.get(n, {})
        out[n] = {key: (va.get(key, 0.0) * (1 - t) + vb.get(key, 0.0) * t) for key in set(va) | set(vb)}
    return out


def seq(points, frames, step=2):
    """[(frame, pose)] eased between the given poses, sampled every `step` frames."""
    keys = []
    for i in range(len(points) - 1):
        (f0, p0), (f1, p1) = points[i], points[i + 1]
        f = f0
        while f < f1:
            keys.append((f, blend(p0, p1, ease((f - f0) / (f1 - f0)))))
            f += step
    keys.append(points[-1])
    return keys


# ----------------------------------------------------------------------------- the set

GRAZE_NOW = None
GRAZE = dict(neck=108.0, neck2=-30.0, head=-65.0)   # the horse's (make_equid_rig.HORSE carries each species' own)


def graze_pose(chew=0.0, step=0.0):
    # solved on the rest pose: the muzzle just over the ground, ahead of the forehooves
    G = GRAZE_NOW
    k = {"Neck": R(z=G["neck"]), "Neck2": R(z=G["neck2"]), "HeadJoint": R(z=G["head"]), "Jaw": R(z=chew),
         "BodyRear": O(y=-0.3),
         "L ArmUp": R(z=-6.0 - step), "R ArmUp": R(z=5.0), "L ArmLow": R(z=4.0),
         "TailRoot": R(z=-4.0)}
    return k


def idle_keys():
    keys = []
    for f in range(0, 121, 6):
        t = f / 120
        k = {"BodyRear": O(y=-0.12 * (0.5 + 0.5 * math.cos(2 * math.pi * 2 * t))),
             "Neck": R(z=1.5 * math.sin(2 * math.pi * t)), "HeadJoint": R(z=-1.0 * math.sin(2 * math.pi * t)),
             "TailRoot": R(x=6.0 * math.sin(2 * math.pi * 3 * t) * sin01(t * 2 if t < 0.5 else 0)),
             "L Ear": R(z=-14.0 * sin01((t - 0.55) / 0.1)), "R Ear": R(z=-10.0 * sin01((t - 0.8) / 0.08)),
             # resting the off hind: the hip drops, the hoof tips on its toe
             "R LegUp Taper": R(z=-3.0), "R LegLow": R(z=-10.0), "R Hind Pastern": R(z=26.0), "R LegUp": R(z=4.0)}
        keys.append((f, k))
    return keys


def eat_keys():
    down, up = graze_pose(), {}
    pts = [(0, up), (30, down)]
    keys = seq(pts, 220)[:-1]
    for f in range(30, 190, 5):
        t = (f - 30) / 160
        k = graze_pose(chew=6.0 * sin01(((f - 30) % 10) / 10), step=4.0 * sin01((t - 0.45) / 0.2))
        k["Neck"]["rotationZ"] += 2.0 * math.sin(2 * math.pi * 2 * t)
        k["Neck"]["rotationY"] = 6.0 * math.sin(2 * math.pi * t)
        k["TailRoot"]["rotationX"] = 8.0 * math.sin(2 * math.pi * 4 * t) * sin01((t - 0.3) / 0.3)
        keys.append((f, k))
    keys += seq([(190, graze_pose()), (220, up)], 220)
    return keys


def animations(P=None):
    global KL, KM, KZ, GRAZE_NOW
    P = P or {}
    sl, sy = P.get("sl", 1.0), P.get("sy", 1.0)
    KL = sl
    KM = (14.5 * sl + 5.2 * sy) / 19.7
    KZ = P.get("kz", 1.0)
    GRAZE_NOW = P.get("graze", GRAZE)
    A = []
    A.append(anim("idle", 120, idle_keys()))
    A.append(gait("walk", 80, WALK))
    A.append(gait("walkback", 80, WALK, reverse=True))
    A.append(gait("trot", 33, TROT, step=3))
    A.append(gait("canter", 25, CANTER, step=2))
    A.append(gait("run", 25, GALLOP, step=2))
    A.append(gait("gallop", 25, GALLOP, step=2))
    A.append(gait("charge", 20, dict(GALLOP, head=6.0, neck=16.0, ears=-40.0), step=2))
    A.append(gait("swim", 60, SWIM, step=4))
    # the jump: gather, lift the forehand with the forelegs tucked, clear, land on the forelegs
    # (the gather keeps the hind hooves planted under the body: the hips sink, the hocks bend a little)
    gather = {"BodyRear": J(O(y=-0.4), R(z=-2.0)), "L ArmUp": R(z=-10.0), "R ArmUp": R(z=-6.0), "L LegUp Taper": R(z=-8.0),
              "R LegUp Taper": R(z=-8.0), "L LegUp": R(z=6.0), "R LegUp": R(z=6.0), "L LegLow": R(z=-6.0), "R LegLow": R(z=-6.0),
              "Neck": R(z=10.0)}
    lift = {"BodyRear": J(O(y=0.8), R(z=-14.0)), "L ArmUp": R(z=-40.0), "R ArmUp": R(z=-34.0), "L ArmLow": R(z=110.0),
            "R ArmLow": R(z=104.0), "L LegUp Taper": R(z=10.0), "R LegUp Taper": R(z=12.0), "L LegUp": R(z=18.0), "R LegUp": R(z=18.0),
            "Neck": R(z=-8.0), "TailRoot": R(z=20.0)}
    over = {"BodyRear": J(O(y=1.0), R(z=6.0)), "L ArmUp": R(z=-30.0), "R ArmUp": R(z=-26.0), "L ArmLow": R(z=60.0),
            "R ArmLow": R(z=60.0), "L LegUp Taper": R(z=26.0), "R LegUp Taper": R(z=24.0), "L LegLow": R(z=-60.0), "R LegLow": R(z=-60.0),
            "Neck": R(z=14.0), "TailRoot": R(z=30.0)}
    land = {"BodyRear": J(O(y=-0.6), R(z=8.0)), "L ArmUp": R(z=-12.0), "R ArmUp": R(z=4.0), "L LegUp Taper": R(z=16.0),
            "R LegUp Taper": R(z=12.0), "L LegLow": R(z=-30.0), "R LegLow": R(z=-36.0), "Neck": R(z=6.0)}
    A.append(anim("jump", 31, seq([(0, {}), (6, gather), (12, lift), (20, over), (26, land), (31, {})], 31), end="EaseOut"))
    # stot (a stiff bounce: young horses at play)
    bounce = {"BodyRear": O(y=1.6), "L ArmUp": R(z=-12.0), "R ArmUp": R(z=-12.0), "L LegUp Taper": R(z=10.0), "R LegUp Taper": R(z=10.0),
              "Neck": R(z=-6.0), "TailRoot": R(z=24.0)}
    A.append(anim("stot", 20, seq([(0, {}), (6, bounce), (12, {}), (20, {})], 20)))
    # turning the head and neck (held)
    A.append(anim("turn-left", 1, [(0, {"Neck": R(y=10.0), "Neck2": R(y=8.0, x=4.0), "HeadJoint": R(y=8.0)})], end="Hold"))
    A.append(anim("turn-right", 1, [(0, {"Neck": R(y=-10.0), "Neck2": R(y=-8.0, x=-4.0), "HeadJoint": R(y=-8.0)})], end="Hold"))
    A.append(anim("eat", 220, eat_keys()))
    A.append(anim("eat2", 220, eat_keys()))
    # lying down: sit (head up, ears moving) and sleep (head low)
    A.append(anim("sit", 60, [(0, lying()), (30, merge(lying(), {"L Ear": R(z=-12.0)})), (60, lying())]))
    A.append(anim("sleep", 120, [(0, lying(30.0)), (60, merge(lying(32.0), {"BodyRear": O(y=-10.75 * KL)})), (120, lying(30.0))]))
    A.append(anim("sleep-antlers", 120, [(0, lying(30.0)), (60, merge(lying(32.0), {"BodyRear": O(y=-10.75 * KL)})), (120, lying(30.0))]))
    # the call: the head up and out, mouth open, a pawing foreleg
    call = {"Neck": R(z=-14.0), "Neck2": R(z=-6.0), "HeadJoint": R(z=-24.0), "Jaw": R(z=14.0), "L Ear": R(z=-10.0), "R Ear": R(z=-10.0)}
    paw = merge(call, {"L ArmUp": R(z=-34.0), "L ArmLow": R(z=70.0)})
    A.append(anim("roar", 90, seq([(0, {}), (14, call), (40, paw), (52, call), (70, call), (90, {})], 90), end="Stop", stopped="PlayTillEnd"))
    # attack: ears flat, a lunge and a strike with a foreleg (a stallion's fight)
    cock = {"BodyRear": J(O(x=1.0, y=-0.6), R(z=3.0)), "Neck": R(z=6.0), "HeadJoint": R(z=-10.0), "L Ear": R(z=-40.0), "R Ear": R(z=-40.0),
            "L LegLow": R(z=-16.0), "R LegLow": R(z=-16.0)}
    strike = {"BodyRear": J(O(x=-2.0, y=1.4), R(z=-14.0)), "Neck": R(z=-10.0), "HeadJoint": R(z=-6.0), "Jaw": R(z=10.0),
              "L Ear": R(z=-40.0), "R Ear": R(z=-40.0), "L ArmUp": R(z=-62.0), "L ArmLow": R(z=50.0), "R ArmUp": R(z=-40.0), "R ArmLow": R(z=80.0)}
    A.append(anim("attack", 50, seq([(0, {}), (10, cock), (20, strike), (30, merge(strike, {"L ArmUp": R(z=-30.0)})), (40, cock), (50, {})], 50),
                  end="Stop", stopped="PlayTillEnd"))
    # hurt: a flinch away, head up, ears back
    flinch = {"BodyRear": J(O(x=1.0, y=0.5), R(z=-3.0)), "Neck": R(z=-8.0, y=-6.0), "HeadJoint": R(z=-14.0), "L Ear": R(z=-36.0),
              "R Ear": R(z=-36.0), "TailRoot": R(z=24.0)}
    A.append(anim("hurt", 15, seq([(0, {}), (4, flinch), (15, {})], 15, step=1), end="EaseOut"))
    # die: the knees give, the body goes down on its brisket, then over onto its side (held)
    down = lying(10.0)
    A.append(anim("die", 60, seq([(0, {}), (22, down), (40, blend(down, on_side(), 0.6)), (60, on_side())], 60), end="Hold"))
    A.append(anim("dead", 2, [(0, on_side()), (2, on_side())], end="Hold"))
    # the wounded set: lying, looking about, the head resting, trying to stand, standing
    A.append(anim("wounded-idle", 30, [(0, lying(6.0)), (15, merge(lying(8.0), {"BodyRear": O(y=-10.4 * KL)})), (30, lying(6.0))]))
    A.append(anim("wounded-breath", 50, [(0, lying(6.0)), (25, merge(lying(6.0), {"BodyRear": O(y=-10.3 * KL)})), (50, lying(6.0))]))
    A.append(anim("wounded-resthead", 30, [(0, lying(60.0)), (30, lying(60.0))]))
    look_l = merge(lying(0.0), {"Neck": R(y=24.0), "HeadJoint": R(y=12.0)})
    look_r = merge(lying(0.0), {"Neck": R(y=-24.0), "HeadJoint": R(y=-12.0)})
    A.append(anim("wounded-look", 180, seq([(0, lying(6.0)), (40, look_l), (100, look_l), (130, look_r), (180, lying(6.0))], 180, step=5), end="EaseOut"))
    A.append(anim("wounded-call", 130, seq([(0, lying(6.0)), (30, merge(lying(-14.0), {"Jaw": R(z=12.0)})), (100, lying(-14.0)), (130, lying(6.0))], 130, step=5), end="EaseOut"))
    half = merge(lying(-6.0), {"BodyRear": J(O(y=-6.5 * KL), R(z=-12.0)), "L ArmUp": R(z=-20.0), "L ArmLow": R(z=10.0),
                               "R ArmUp": R(z=40.0), "R ArmLow": R(z=-80.0)})
    A.append(anim("wounded-trystand", 60, seq([(0, lying(6.0)), (25, half), (40, half), (60, lying(6.0))], 60, step=3), end="EaseOut"))
    A.append(anim("wounded-stand", 120, seq([(0, lying(6.0)), (40, half), (80, merge(blend(half, {}, 0.6), {"BodyRear": O(y=-3.0 * KL)})), (120, {})], 120, step=4),
                  end="EaseOut"))
    A.append(anim("wounded-spasm", 60, seq([(0, lying(6.0)), (10, merge(lying(0.0), {"L LegUp Taper": R(z=-20.0, x=14.0)})), (30, lying(6.0)), (60, lying(6.0))], 60, step=3),
                  end="EaseOut"))
    return A
