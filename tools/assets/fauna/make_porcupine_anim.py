"""Animations of the porcupine, with the badger family's Poser (make_badger_anim.py: trunk, head and tail are turned, the legs solved so the paws
stay where they are put). `bristle(k)` raises every quill plane at its front hinge, the back and rump most; in `attack` the whole animal swings its
back to the enemy (the game's melee task faces it, so the turn is in the animation), slaps with the tail and swings round again."""
import math

from make_badger_anim import Poser, breathe, report, run, walk

Z = (0, 0, 0)
FUR = {**{f"{s} top {i}": v for s in "LR" for i, v in ((1, 0.7), (2, 0.9), (3, 1.1), (4, 1.2))}, **{f"{s} crest {i}": 0.5 for s in "LR" for i in (6, 7)}, **{f"{s} brow {i}": 0.5 for s in "LR" for i in (3, 4)}, "brow 2": 0.6, "L corner 1": 0.6, "L corner 2": 0.8, "L corner 3": 1.0, "R corner 1": 0.6, "R corner 2": 0.8,
       "R corner 3": 1.0, "L side 1": 0.4, "R side 1": 0.4, "L side 2": 0.6, "R side 2": 0.6, "L side 3": 0.9, "R side 3": 0.9, "brow": 0.5, "fan 1": 1.1, "fan 2": 1.0,
       "L tail side": 0.8, "R tail side": 0.8, "crest 1": 0.3, "crest 2": 0.45, "crest 3": 0.5, "crest 4": 0.7, "crest 5": 0.9, "L cheek": 0.4, "R cheek": 0.4}


def bristle(k):
    """k in degrees: about 30 is fully raised."""
    return {n: (0, 0, round(k * v, 1)) for n, v in FUR.items()}


PORC = {
    "walk": dict(frames=40, stride=1.2, lift=0.7, duty=0.66, roll=5.5, yaw=4.0, nod=2.0, bob=0.14),
    "run": dict(frames=22, stride=1.5, lift=0.9, flex=6, pitch=3, bob=0.3, low=0.1, tail={"tail": 3, "tail end": 3}),
    "tailwag": {"tail": (7, 1, 0.1), "tail end": (8, 1, 0.2)},
}


def about(yaw, back=0.0, c=8.6, px=5.6):
    """World shift of the trunk's joint that makes a turn of `yaw` go round the animal's middle, moved `back` towards the enemy (-x)."""
    a, d = math.radians(yaw), px - c
    return (c + d * math.cos(a) - px - back, 0, -d * math.sin(a))


def poses(kit):
    k = 0.8 if kit else 1.0
    st = dict(turns={n: Z for n in ("body", "abdomen", "rump", "head", "tail", "tail end", "L ear", "R ear", "crest 1", "crest 2", "crest 4", "brow", "brow 2")})

    def var(b, **t):
        c = dict(b)
        c["turns"] = {**b["turns"], **{n.replace("_", " "): v for n, v in t.items()}}
        return c
    idle = {0: st, 22: var(breathe(st, 0.9, 0.05), head=(0, 4, -1), tail=(0, 3, 0), crest_2=(0, 0, 3)), 44: var(st, head=(3, 6, 1), brow=(0, 0, 4)),
            66: var(breathe(st, 0.9, 0.05), head=(0, -4, -1), tail=(0, -3, 0), crest_2=(0, 0, 3))}

    def low(y, z, **more):
        return dict(turns={"body": (0, y * 0.1, 8), "abdomen": (0, 0, -5), "rump": Z, "head": (y * 0.2, y, 8 + z), "jaw": Z, "tail": (0, -y * 0.3, -2), "tail end": Z, **more},
                    shift=(-0.1, -0.35 * k, 0), feet={"LF": (-0.4, 0), "RF": (-0.2, 0)})
    zero = low(0, 0)
    start = dict(turns={n: Z for n in zero["turns"]})
    sniff = {0: start, 9: low(0, 0), 17: low(14, 4), 25: low(20, 0), 33: low(6, 4), 42: low(-12, 0), 51: low(-20, 4), 59: low(-6, 0), 69: start}
    eat = {0: low(0, 2), 6: low(0, -3, jaw=(0, 0, 16)), 12: low(3, 2), 18: low(5, -3, jaw=(0, 0, 16)), 24: low(2, 2), 30: low(-4, -3, jaw=(0, 0, 14)), 37: low(-3, 2)}

    def up(bite, y=0, breath=0.0):
        """Up on the haunches, back on the tail, a twig between the paws at the mouth."""
        return dict(turns={"body": (0, 0, -58 - breath), "abdomen": (0, 0, 10 + breath), "rump": (0, 0, 14), "head": (0, y, 46 + bite * 0.3), "jaw": (0, 0, bite), "tail": (0, 0, 52), "tail end": (0, 0, 24),
                           "L front leg": (12, -14, -10 + bite * 0.4), "R front leg": (-12, 14, -10 + bite * 0.4), "L front shin": (0, 0, -24), "R front shin": (0, 0, -24),
                           "L front feet": (0, -16, 40), "R front feet": (0, 16, 40), "L skirt": (0, 0, 0), "R skirt": (0, 0, 0)},
                    shift=(2.6 * k, 0.8 * k, 0), feet={"LH": (-0.6 * k, 0), "RH": (-0.6 * k, 0)}, free=("LF", "RF"), rest=True)
    sit = {0: up(0), 6: up(16), 12: up(2), 18: up(16, 3), 24: up(0, 5, 0.8), 38: up(0, 5, 0), 46: up(15, 2), 52: up(2, 0), 58: up(15, -2), 64: up(0, -3, 0.8), 78: up(0, -2)}

    def hunch(lash, q=30, y=0.0):
        """Back arched, head tucked, every quill up, the tail lashing."""
        return dict(turns={"body": (0, y, 12), "abdomen": (0, -y * 0.5, -12), "rump": (0, lash * 0.25, -4), "head": (0, 0, 16), "tail": (0, lash, 20), "tail end": (0, lash * 0.9, 14), **bristle(q)},
                    shift=(0.5 * k, 0.1, 0), feet={"LF": (0.5 * k, 0), "RF": (0.7 * k, 0), "LH": (-0.5 * k, 0), "RH": (-0.4 * k, 0)})
    defend = {0: hunch(0), 5: hunch(26, 32, 1.5), 11: hunch(-28, 28, -1.5), 17: hunch(24, 32, 1.5), 23: hunch(-6, 27), 33: hunch(-4, 33), 43: hunch(0, 28)}
    flat = dict(turns={n: Z for n in hunch(0)["turns"]})

    def spun(yaw, lash, q, back=0.0, crouch=0.0):
        p = hunch(lash, q)
        t = dict(p["turns"])
        t["body"] = (0, yaw, 6 - crouch)
        s = about(yaw, back)
        return dict(turns=t, shift=(s[0], 0.1, s[2]))
    attack = {0: flat, 4: spun(45, -10, 24, 0.5), 8: spun(110, -20, 32, 1.8), 12: spun(158, -34, 34, 3.4, 3), 16: spun(166, 40, 34, 4.2, 4), 20: spun(162, -36, 34, 4.0, 3), 25: spun(156, 12, 32, 2.6),
              31: spun(90, 6, 24, 1.0), 37: spun(30, 0, 12, 0.2), 41: flat}
    hz = {n: Z for n in ("body", "abdomen", "rump", "head", "tail", "tail end", *FUR)}
    hurt = {0: dict(turns=hz), 5: dict(turns={**hz, "body": (5, 0, -4), "abdomen": (0, 7, -4), "head": (0, -10, 18), "tail": (0, 18, 22), **bristle(26)}, shift=(0.5, -0.3, 0)),
            13: dict(turns={**hz, "body": (-2, 0, 3), "abdomen": (0, -3, -3), "head": (0, 4, 6), "tail": (0, -10, 8), **bristle(18)}, shift=(0.1, -0.1, 0)), 22: dict(turns=hz)}
    limp = {"L front leg": (10, 0, -14), "L front shin": (0, 0, 12), "L front feet": (0, 0, 18), "R front leg": (-14, 0, -26), "R front shin": (0, 0, 18), "R front feet": (0, 0, 22),
            "L back leg": (8, 0, 12), "L back shin": (0, 0, 10), "L back feet": (0, 0, 22), "R back leg": (-14, 0, 20), "R back shin": (0, 0, 6), "R back feet": (0, 0, 20)}
    allf = ("LF", "RF", "LH", "RH")
    # on its side the planes of the lower flank lie flat against the ground
    lie_flat = {"R side 1": (0, 0, -6), "R side 2": (0, 0, -6), "R side 3": (0, 0, -7), "R skirt": (0, 0, -3), "R corner 1": (0, 0, -12), "R corner 2": (0, 0, -12), "R corner 3": (0, 0, -10), "R tail side": (0, 0, -5), "R cheek": (0, 0, -14)}
    names = ("body", "abdomen", "rump", "head", "jaw", "tail", "tail end")

    def fall(a, f, hd=0):
        return dict(turns={"body": (a, 0, -14 * f), "abdomen": (0, 0, 0), "rump": (0, 0, 8 * f), "head": (0, hd, 12 * f), "jaw": (0, 0, 8 * f), "tail": (0, -8 * f, 24 * f), "tail end": (0, 0, 10 * f),
                           **{n: tuple(v * f for v in r) for n, r in limp.items()}, **{n: tuple(v * f for v in r) for n, r in lie_flat.items()}}, shift=(0, -1.6 * f, -1.2 * f), free=allf, rest=True)
    base = {**{n: Z for n in names}, **{n: Z for n in limp}, **{n: Z for n in lie_flat}}
    die = {0: dict(turns=base, free=allf),
           9: dict(turns={**base, "body": (12, 0, 7), "abdomen": (0, 0, -6), "head": (0, 6, 12), "jaw": (0, 0, 14), "tail": (0, 0, 8), "L front leg": (4, 0, 22), "R front leg": (-4, 0, 28),
                          "L front shin": (0, 0, -32), "R front shin": (0, 0, -38)}, shift=(0, -0.7, 0), free=allf, rest=True),
           18: fall(50, 0.6), 25: fall(86, 1.0), 28: fall(80, 0.96, -3), 32: fall(84, 1.0)}
    ball = dict(turns={"body": (0, 10, 22), "abdomen": (0, 26, -14), "rump": (0, 24, -12), "head": (10, 40, 34), "tail": (0, 50, 30), "tail end": (0, 42, 26), **{n: (0, 0, v[2] * 0.25) for n, v in bristle(30).items()}},
                shift=(0.4 * k, -1.6 * k, 0), feet={"LF": (0.6 * k, 0), "RF": (0.6 * k, 0), "LH": (-1.0 * k, 0), "RH": (-1.0 * k, 0)}, rest=True)
    return [dict(code="idle", frames=88, keys=idle), dict(code="sniff", frames=70, keys=sniff, end="Stop"), dict(code="eat", frames=43, keys=eat),
            dict(code="sit", frames=88, keys=sit), dict(code="defend", frames=50, keys=defend), dict(code="attack", frames=42, keys=attack, stop="PlayTillEnd", end="Stop"),
            dict(code="hurt", frames=23, keys=hurt, stop="PlayTillEnd", end="Stop"), dict(code="death", frames=33, keys=die, stop="PlayTillEnd", end="Hold"),
            dict(code="sleep", frames=90, keys={0: ball, 45: breathe(ball, 1.6, 0.10)})]


def raised(a, code, k=24):
    """A copy of a gait with the quills up: it waddles away bristling."""
    b = {**a, "name": code, "code": code, "keyframes": []}
    for i, f in enumerate(a["keyframes"]):
        el = {**f["elements"]}
        for n, r in bristle(k + (3 if i % 2 else 0)).items():
            el[n] = {"rotationX": r[0], "rotationY": r[1], "rotationZ": r[2]}
        b["keyframes"].append({"frame": f["frame"], "elements": el})
    return b


def animations(rig, kit=False):
    po = Poser(rig)
    w = walk(po, PORC)
    out = [w, run(po, PORC), raised(w, "bristlewalk")]
    for a in poses(kit):
        out.append(po.play(a["code"], a["frames"], a["keys"], a.get("stop", "EaseOut"), a.get("end", "Repeat")))
    report(rig, out)
    return out
