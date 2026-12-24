"""Animations of the reworked rodents (make_rodents_f3.py), with the badger family's Poser (make_badger_anim.py): every pose is the trunk's,
head's and tail's turns plus where each paw stands; the legs are solved so the paws stay where they are put. Angles in degrees added to the
rest pose: rotationZ + lowers the front, rotationY + turns the head to the animal's left (+z), rotationX + rolls.

Every animation code the released shape had is written again (the entity files and their AI tasks name them):
    marmots and pika   walk sniff attack death run hurt idle dive sit lie sleep gather eat dig longdig
    ground squirrel    walk sniff attack death run dig longdig hurt idle sit lie sleep alert
    beaver             walk run idle sniff sit sleep eat gather swim swimidle hurt death attack
    mountain beaver    walk sniff attack death run hurt idle dive sit lie sleep gather eat
"""
import math

from make_badger_anim import Poser, breathe, report, run, walk

Z = (0, 0, 0)
CODES = {
    "marmot": ("walk", "sniff", "attack", "death", "run", "hurt", "idle", "dive", "sit", "lie", "sleep", "gather", "eat", "dig", "longdig"),
    "pika": ("walk", "sniff", "attack", "death", "run", "hurt", "idle", "dive", "sit", "lie", "sleep", "gather", "eat", "dig", "longdig"),
    "groundsquirrel": ("walk", "sniff", "attack", "death", "run", "dig", "longdig", "hurt", "idle", "sit", "lie", "sleep", "alert"),
    "beaver": ("walk", "run", "idle", "sniff", "sit", "sleep", "eat", "gather", "swim", "swimidle", "hurt", "death", "attack"),
    "mountainbeaver": ("walk", "sniff", "attack", "death", "run", "hurt", "idle", "dive", "sit", "lie", "sleep", "gather", "eat"),
}

# gait tables: walk (a waddle on short legs), run (a bound), how the tail swings
GAIT = {
    "marmot": dict(walk=dict(frames=32, stride=1.25, lift=0.8, duty=0.64, roll=4.5, yaw=3.5, nod=2.0, bob=0.12),
                   run=dict(frames=20, stride=1.9, lift=1.1, flex=12, pitch=6, bob=0.45, low=0.0, tail={"tail": 10, "tail end": 12}),
                   tailwag={"tail": (5, 2, 0.1), "tail end": (7, 3, 0.2)}),
    "pika": dict(walk=dict(frames=24, stride=0.8, lift=0.55, duty=0.6, roll=3.0, yaw=3.0, nod=2.5, bob=0.12),
                 run=dict(frames=16, stride=1.3, lift=0.8, flex=12, pitch=6, bob=0.4, low=0.0, tail={}), tailwag={}),
    "groundsquirrel": dict(walk=dict(frames=22, stride=1.0, lift=0.7, duty=0.58, roll=2.5, yaw=3.0, nod=2.5, bob=0.12),
                           run=dict(frames=16, stride=1.8, lift=1.0, flex=16, pitch=7, bob=0.55, low=0.05,
                                    tail={"tail": 8, "tail end": 8, "tail 3": 9, "tail 4": 10}),
                           tailwag={"tail": (3, 2, 0.05), "tail end": (5, 2, 0.15), "tail 3": (7, 2, 0.25), "tail 4": (8, 3, 0.35)}),
    "beaver": dict(walk=dict(frames=40, stride=1.3, lift=0.8, duty=0.66, roll=5.0, yaw=4.0, nod=2.0, bob=0.14),
                   run=dict(frames=24, stride=1.8, lift=1.0, flex=9, pitch=4, bob=0.4, low=0.0, tail={"tail": 6, "tail end": 6}),
                   tailwag={"tail": (4, 2, 0.1), "tail end": (5, 3, 0.2)}),
    "mountainbeaver": dict(walk=dict(frames=30, stride=1.0, lift=0.6, duty=0.64, roll=4.0, yaw=3.0, nod=2.0, bob=0.1),
                           run=dict(frames=20, stride=1.5, lift=0.9, flex=10, pitch=5, bob=0.4, low=0.0, tail={"tail": 6}),
                           tailwag={"tail": (4, 2, 0.1)}),
}

LIMP = {"L front leg": (8, 0, -18), "L front shin": (0, 0, 14), "L front feet": (0, 0, 20), "R front leg": (-14, 0, -30), "R front shin": (0, 0, 20), "R front feet": (0, 0, 24),
        "L back leg": (8, 0, 14), "L back shin": (0, 0, 10), "L back feet": (0, 0, 24), "R back leg": (-14, 0, 24), "R back shin": (0, 0, 6), "R back feet": (0, 0, 22)}
ALLF = ("LF", "RF", "LH", "RH")


def poses(kind, rig, young):
    """Every held pose and short act of one animal. Numbers are written for the adult marmot and scaled by k (the trunk's length)."""
    has = set(rig.order)
    k = (rig.parts["abdomen"]["pivot"][0] - rig.parts["body"]["pivot"][0] + 3.0) / 4.8
    tails = [n for n in ("tail", "tail end", "tail 3", "tail 4") if n in has]
    ears = [n for n in ("L ear", "R ear") if n in has]
    trunk = [n for n in ("body", "abdomen", "rump", "neck", "head", "mouth", "jaw") if n in has]
    names = trunk + tails + ears
    st = dict(turns={n: Z for n in names})
    up_k = {"marmot": 1.0, "pika": 0.8, "groundsquirrel": 1.15, "beaver": 0.9, "mountainbeaver": 0.75}[kind]

    def T(*v):
        """Tail turns, root first."""
        return {n: (0, *x) if len(x) == 2 else x for n, x in zip(tails, v)}

    def var(b, **t):
        c = dict(b)
        c["turns"] = {**b["turns"], **{a.replace("_", " "): v for a, v in t.items() if a.replace("_", " ") in has}}
        return c

    # ---- idle: breathing, a look round, an ear flick, the tail stirring
    idle = {0: st, 20: var(breathe(st, 0.9, 0.06), head=(0, 6, -2), **T((3, 1), (4, 1), (5, 2), (6, 2))),
            40: var(st, head=(2, 10, 0), **({"L ear": (-10, 0, 0)} if ears else {})),
            60: var(breathe(st, 0.9, 0.06), head=(0, -6, -1), **T((-3, 1), (-4, 1), (-5, 2), (-6, 2)), **({"R ear": (10, 0, 0)} if ears else {}))}

    # ---- nose to the ground
    def low(y, z, dn=0.0):
        return dict(turns={"body": (0, y * 0.1, 10 + dn), "abdomen": (0, 0, -6), "neck": (0, y * 0.4, 14 + dn), "head": (y * 0.2, y * 0.6, 10 + z),
                           **({"jaw": Z} if "jaw" in has else {}), **T((-y * 0.2, 4), (-y * 0.3, 2), (-y * 0.3, 0), (-y * 0.3, 0))},
                    shift=(-0.2 * k, -0.45 * k, 0), feet={"LF": (-0.4 * k, 0), "RF": (-0.2 * k, 0)})
    sniff = {0: st, 8: low(0, 0), 16: low(12, 4), 22: low(18, 0), 30: low(6, 4), 38: low(-10, 1), 46: low(-18, 4), 54: low(-6, 0), 64: st}
    eat = {0: low(0, 3), 6: var(low(0, -2), jaw=(0, 0, 14)), 12: low(3, 3), 18: var(low(5, -2), jaw=(0, 0, 14)), 24: low(2, 3), 30: var(low(-4, -2), jaw=(0, 0, 12)), 37: low(-3, 3)}

    # ---- digging: the forepaws scratch in turn, head down
    def digk(a, side, deep=1.0):
        f = {"LF": (-1.1 * k * a - 0.5 * k, 0.45 * k * max(0, a) + 0.05, -16 * a), "RF": (1.1 * k * a - 0.5 * k, 0.45 * k * max(0, -a) + 0.05, 16 * a),
             "LH": (0.4 * k, 0), "RH": (0.6 * k, 0)}
        return dict(turns={"body": (3 * a, 2 * a, 12 * deep), "abdomen": (0, 0, -8 * deep), "neck": (0, side, 8 * deep), "head": (2 * a, side * 0.7, 6 + 2 * abs(a)),
                           **T((0, 3 * a, -4), (0, 2 * a, -2))},
                    shift=(-0.2 * k, -0.55 * k * deep - 0.08 * abs(a), 0), feet=f)
    dig = {0: digk(1, 3), 5: digk(0.1, 3), 11: digk(-1, 2), 16: digk(-0.1, 1), 22: digk(1, -2), 27: digk(0.1, -4), 33: digk(-1, -3), 39: digk(-0.1, 0)}
    longdig = {0: digk(1, 3, 1.2), 6: digk(0.1, 3, 1.2), 12: digk(-1, 2, 1.25), 18: digk(-0.1, 1, 1.2), 24: digk(1, -2, 1.25), 30: digk(0.1, -4, 1.2),
               36: digk(-1, -3, 1.25), 43: digk(-0.1, 0, 1.2)}
    gather = {0: low(0, 2), 7: digk(0.7, 2), 14: low(4, 4), 21: digk(-0.7, -2), 28: var(low(-4, 0), jaw=(0, 0, 12)), 35: low(0, 2), 42: var(low(2, -2), jaw=(0, 0, 12))}

    # ---- up on the haunches: the marmot's and squirrel's watch, the beaver's and pika's sit
    def up(look=0.0, bite=0.0, breath=0.0, tall=1.0, paws=0.0):
        b = -62 * tall * up_k
        return dict(turns={"body": (0, 0, b - breath), "abdomen": (0, 0, 22 * tall + breath), "neck": (0, look * 0.4, -b * 0.55), "head": (look * 0.15, look * 0.6, -b * 0.42 + bite * 0.3),
                           **({"jaw": (0, 0, bite)} if "jaw" in has else {}), **T((0, 0, 30), (0, 0, 14), (0, 0, -6), (0, 0, -10)),
                           "L front leg": (6, -6, -30 + paws), "R front leg": (-6, 6, -30 + paws), "L front shin": (0, 0, -40 - paws), "R front shin": (0, 0, -40 - paws),
                           "L front feet": (0, 0, 50), "R front feet": (0, 0, 50)},
                    shift=(2.6 * k * tall * up_k, 0.6 * k, 0), feet={"LH": (-0.5 * k, 0), "RH": (-0.5 * k, 0)}, free=("LF", "RF"), rest=True)
    sit = {0: up(), 14: up(breath=1.2), 29: up()}

    # ---- lying: belly down, legs folded under
    lie = dict(turns={"body": (0, 0, -4), "abdomen": (0, 0, 5), "neck": (0, 0, 6), "head": (0, 0, 2), **T((0, 0, 8), (0, 0, 6))},
               shift=(0, -1.2 * k, 0), feet={"LF": (-1.0 * k, 0), "RF": (-1.0 * k, 0), "LH": (-0.8 * k, 0), "RH": (-0.8 * k, 0)}, rest=True)
    # ---- asleep: curled on its side into a ball, the head on the haunch, the tail round
    slp = dict(turns={"body": (0, 8, -2), "abdomen": (0, 24, 2), "neck": (0, 26, 10), "head": (14, 28, 14), **T((0, 40, 10), (0, 36, 10), (0, 30, 0), (0, 30, 0)),
                      **({"L ear": (12, 0, 0), "R ear": (-12, 0, 0)} if ears else {})},
               shift=(0, -1.3 * k, 0), feet={"LF": (-0.5 * k, 0), "RF": (-0.5 * k, 0), "LH": (-0.7 * k, 0), "RH": (-0.7 * k, 0)}, rest=True)
    # ---- attack: rears a little and lunges with the teeth
    base = {n: Z for n in names}
    att = {0: dict(turns=base),
           8: dict(turns={**base, "body": (0, 0, -8), "abdomen": (0, 0, 8), "neck": (0, 0, -6), "head": (0, 0, 4), **T((0, 0, 14))}, shift=(0.7 * k, 0.2, 0)),
           14: dict(turns={**base, "body": (2, 0, 6), "abdomen": (0, 0, -4), "neck": (0, 2, 8), "head": (6, 0, -6), **({"jaw": (0, 0, 30)} if "jaw" in has else {}), **T((0, 0, 20))},
                    shift=(-1.3 * k, -0.2, 0), feet={"LF": (-1.4 * k, 0.9, -14), "RF": (-1.0 * k, 0.4, -6)}),
           20: dict(turns={**base, "body": (0, 0, 6), "abdomen": (0, 0, -4), "neck": (0, 0, 6), "head": (2, 0, 4), **T((0, 0, 6))}, shift=(-1.1 * k, -0.3, 0),
                    feet={"LF": (-1.6 * k, 0), "RF": (-1.2 * k, 0)}),
           30: dict(turns=base)}
    hurt = {0: st, 5: var(st, body=(6, 0, -6), abdomen=(0, 8, 8), neck=(0, -12, -8), head=(0, -8, 8), **T((0, 10, 18)), **({"L ear": (20, 0, 0), "R ear": (-20, 0, 0)} if ears else {})) | {"shift": (0.4 * k, -0.3, 0)},
            14: var(st, body=(-2, 0, 2), abdomen=(0, -3, -2), neck=(0, 4, 3), **T((0, -4, 4))) | {"shift": (0.1, -0.1, 0)}, 22: st}

    def fall(a, f, hd=0):
        return dict(turns={**base, "body": (a, 0, -5 * f), "abdomen": (0, 0, -3 * f), "neck": (0, -8 * f, 8 * f), "head": (0, hd - 5 * f, 8 * f), **({"jaw": (0, 0, 8 * f)} if "jaw" in has else {}),
                           **T((0, -10 * f, 14 * f), (0, -6 * f, 8 * f)), **{n: tuple(v * f for v in r) for n, r in LIMP.items()}},
                    shift=(0, -1.2 * f * k, -0.9 * f * k), free=ALLF, rest=True)
    die = {0: dict(turns={**base, **{n: Z for n in LIMP}}, free=ALLF),
           8: dict(turns={**base, "body": (10, 0, 8), "abdomen": (0, 0, -6), "neck": (0, 8, 12), "head": (0, 0, 4), **T((0, 0, 8)), **{n: tuple(v * 0.2 for v in r) for n, r in LIMP.items()}},
                   shift=(0, -0.6 * k, 0), free=ALLF, rest=True),
           16: fall(48, 0.6), 23: fall(88, 1.0), 26: fall(82, 0.96, -3), 29: fall(86, 1.0)}

    A = [dict(code="idle", frames=80, keys=idle), dict(code="sniff", frames=65, keys=sniff, end="Stop"), dict(code="eat", frames=45, keys=eat),
         dict(code="gather", frames=50, keys=gather), dict(code="dig", frames=45, keys=dig), dict(code="longdig", frames=50, keys=longdig),
         dict(code="attack", frames=45, keys=att, stop="PlayTillEnd", end="Stop"), dict(code="hurt", frames=25, keys=hurt, stop="PlayTillEnd", end="Stop"),
         dict(code="death", frames=30, keys=die, stop="PlayTillEnd", end="Hold"), dict(code="sit", frames=30, keys=sit),
         dict(code="lie", frames=30, keys={0: lie, 15: breathe(lie)}), dict(code="sleep", frames=30, keys={0: slp, 15: breathe(slp, 1.2, 0.08)}),
         dict(code="dive", frames=90, keys={0: lie, 45: breathe(lie)})]
    if kind == "groundsquirrel":
        # alert: bolt upright, forepaws tucked to the chest, the head turning; sit is the lower, hunched sit
        A.append(dict(code="alert", frames=30, keys={0: up(tall=1.1), 8: up(look=-20, tall=1.1), 16: up(look=-20, tall=1.1, breath=1.0), 22: up(look=14, tall=1.1)}))
        A = [a if a["code"] != "sit" else dict(code="sit", frames=30, keys={0: up(tall=0.6), 15: up(tall=0.6, breath=1.0)}) for a in A]
    if kind in ("beaver", "mountainbeaver"):
        # sits up to eat with the food in its forepaws, the teeth working
        A = [a if a["code"] != "sit" else dict(code="sit", frames=30, keys={0: up(tall=0.85, paws=-10), 8: up(tall=0.85, bite=10, paws=-14), 15: up(tall=0.85, paws=-10, breath=1.0),
                                                                             22: up(tall=0.85, bite=10, paws=-14)}) for a in A]
    if kind == "beaver":
        A += swims(rig, k, T, names)
    return [a for a in A if a["code"] in CODES[kind]]


def swims(rig, k, T, names):
    """In the water: level and low, the forepaws tucked, the hind feet kicking in turn and the paddle sculling (swim); slower (swimidle)."""
    def sw(ph, f=1.0):
        s, c = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph)
        return dict(turns={"body": (0, 2 * s * f, -6), "abdomen": (0, -2 * s * f, 4), "neck": (0, -s * f, -10), "head": (0, -s * f, -4), **T((0, 6 * s * f, 2 * c * f), (0, 8 * s * f, 4 * c * f)),
                           "L front leg": (0, 0, 50), "R front leg": (0, 0, 50), "L front shin": (0, 0, -70), "R front shin": (0, 0, -70), "L front feet": (0, 0, 40), "R front feet": (0, 0, 40),
                           "L back leg": (0, 0, 30 + 28 * s * f), "R back leg": (0, 0, 30 - 28 * s * f), "L back shin": (0, 0, 20 + 18 * c * f), "R back shin": (0, 0, 20 - 18 * c * f),
                           "L back feet": (0, 0, 40 + 20 * s * f), "R back feet": (0, 0, 40 - 20 * s * f)},
                    shift=(0, 0.1 * c * f, 0), free=ALLF)
    swim = {i * 4: sw(i / 8) for i in range(8)}
    idle = {i * 6: sw(i / 8, 0.4) for i in range(8)}
    return [dict(code="swim", frames=32, keys=swim), dict(code="swimidle", frames=48, keys=idle)]


def animations(rig, kind, young=False, verbose=False):
    po = Poser(rig)
    S = GAIT[kind]
    out = []
    if "walk" in CODES[kind]:
        out.append(walk(po, S))
    if "run" in CODES[kind]:
        out.append(run(po, S))
    for a in poses(kind, rig, young):
        out.append(po.play(a["code"], a["frames"], a["keys"], a.get("stop", "EaseOut"), a.get("end", "Repeat")))
    if verbose:
        report(rig, out)
    order = CODES[kind]
    out.sort(key=lambda a: order.index(a["code"]))
    assert [a["code"] for a in out] == list(order), ([a["code"] for a in out], order)
    return out
