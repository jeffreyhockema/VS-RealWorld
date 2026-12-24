"""Animations of the reworked fisher, marten and wolverine (make_mustelids_f3.py). The codes are the released ones (vanilla fox's plus
the raccoon's eat): walk, run, idle, sniff, eat, attack, hurt, death, sit, lie, sleep, dive, yip. Poses are written as in
make_badger_anim.py: trunk, head and tail turns plus where each paw stands, the legs solved so the paws stay put.
Angles in degrees added to the rest pose: rotationZ + lowers the front, rotationY + turns the head to the animal's left (+z)."""
from make_badger_anim import Poser, breathe, report, run, simple, walk

Z = (0, 0, 0)


def tails(S):
    return ["tail"] + [f"tail {i + 1}" for i in range(1, len(S["tail"]))]


def gaits(sp, S):
    T = tails(S)
    k = 0.8 if S["kit"] else 1.0
    if sp == "wolverine":
        w = dict(frames=34, stride=1.5 * k, lift=1.0 * k, duty=0.62, roll=3.0, yaw=3.0, nod=2.0, bob=0.14)
        r = dict(frames=20, stride=2.1 * k, lift=1.3 * k, flex=10, pitch=5, bob=0.45, low=-0.1, tail={n: 9 for n in T})
    else:
        # the bounding mustelid: a strongly flexing back in the run
        w = dict(frames=26, stride=1.3 * k, lift=0.8 * k, duty=0.6, roll=2.0, yaw=3.5, nod=2.0, bob=0.10)
        r = dict(frames=16, stride=2.0 * k, lift=1.1 * k, flex=16, pitch=7, bob=0.6, low=0.05, tail={n: 8 + 2 * i for i, n in enumerate(T)})
    wag = {n: (4 + 2 * i, 2, 0.05 + 0.1 * i) for i, n in enumerate(T)}
    return {"walk": w, "run": r, "tailwag": wag}


def poses(sp, S):
    kit = S["kit"]
    k = 0.8 if kit else 1.0
    T = tails(S)
    big = sp == "wolverine"
    names = ("body", "abdomen", "rump", "neck", "head", "jaw", "L ear", "R ear") + tuple(T)
    st = dict(turns={n: Z for n in names})

    def tl(*v):
        return {n: r for n, r in zip(T, v)}

    def var(b, **t):
        c = dict(b)
        c["turns"] = {**b["turns"], **{a.replace("_", " "): v for a, v in t.items()}}
        return c
    idle = {0: st, 20: var(breathe(st, 0.8, 0.06), head=(0, 6, -2), **tl((0, 3, 1), (0, 4, 1))),
            40: var(st, head=(2, 10, 0), **{"L ear": (-8, 0, 0)}), 60: var(breathe(st, 0.8, 0.06), head=(0, -8, -1), **{"R ear": (8, 0, 0)}, **tl((0, -3, 1), (0, -4, 1)))}
    # sit: up on the haunches, the long back tilted, the tail round on the ground
    sit = dict(turns={"body": (0, 0, -22 if not big else -14), "abdomen": (0, 0, -10), "rump": (0, 0, 4), "neck": (0, 0, 10), "head": (0, 0, 14),
                      **tl((0, 30, 30), (0, 30, -8), (0, 20, -6))},
               shift=(1.4 * k, 0.3, 0), feet={"LF": (1.0 * k, 0), "RF": (1.0 * k, 0), "LH": (-1.0 * k, 0), "RH": (-1.0 * k, 0)}, rest=True)
    lie = dict(turns={"body": (0, 0, -6), "abdomen": (0, 0, 4), "rump": (0, 0, 8), "neck": (0, 0, 6), "head": (0, 0, 4), **tl((0, 0, 20), (0, 10, -10), (0, 10, -6))},
               shift=(0, -1.9 * k, 0), feet={"LF": (-1.4 * k, 0), "RF": (-1.4 * k, 0), "LH": (-1.1 * k, 0), "RH": (-1.1 * k, 0)}, rest=True)
    slp = dict(turns={"body": (0, 12, -6), "abdomen": (0, 36, 4), "rump": (0, 24, 4), "neck": (0, 36, 14), "head": (12, 32, 10),
                      "L ear": (12, 0, 0), "R ear": (-12, 0, 0), **tl((0, 40, 12), (0, 40, -6), (0, 36, -6))},
               shift=(0, -2.0 * k, 0), feet={"LF": (-0.8 * k, 0), "RF": (-0.8 * k, 0), "LH": (-1.0 * k, 0), "RH": (-1.0 * k, 0)}, rest=True)
    low = {"body": (0, 0, 12), "abdomen": (0, 0, -8)}
    eat0 = dict(turns={**low, "neck": (0, 0, 24), "head": (0, 0, 4), "jaw": Z, **tl((0, 4, 0), (0, 2, 0))}, shift=(-0.2, -0.9 * k, 0),
                feet={"LF": (-0.7, 0), "RF": (-0.5, 0)})
    eat = {0: eat0, 6: var(eat0, jaw=(0, 0, 18), head=(0, 0, -3)), 12: var(eat0, head=(6, 0, 4)), 18: var(eat0, jaw=(0, 0, 18), head=(5, 4, -3)),
           24: var(eat0, head=(-4, 3, 4)), 30: var(eat0, jaw=(0, 0, 14), head=(-5, -4, -4)), 36: var(eat0, head=(0, -2, 4))}

    def sn(y, z):
        return dict(turns={**low, "neck": (0, y * 0.5, 22), "head": (y * 0.2, y * 0.6, 2 + z), **tl((-y * 0.2, 0, 6), (-y * 0.3, 0, 2))},
                    shift=(-0.2, -0.7 * k, 0), feet={"LF": (-0.6, 0), "RF": (-0.3, 0)})
    sniff = {0: st, 7: sn(0, 0), 13: sn(14, 4), 19: sn(20, 0), 26: sn(8, 4), 33: sn(-10, 0), 40: sn(-20, 4), 47: sn(-8, 0), 54: st}
    base = {n: Z for n in names}
    att = {0: dict(turns=base),
           7: dict(turns={**base, "body": (0, 0, 6), "abdomen": (0, 0, -12), "neck": (0, 0, 4), "tail": (0, 0, 20), "L ear": (20, 0, -10), "R ear": (-20, 0, -10)}, shift=(1.0, -0.5, 0)),
           12: dict(turns={**base, "body": (0, 0, -8), "abdomen": (0, 0, 8), "neck": (0, 0, 2), "head": (6, 0, -8), "jaw": (0, 0, 34), "tail": (0, 0, 30), "L ear": (20, 0, -10), "R ear": (-20, 0, -10)},
                    shift=(-1.6, 0.8, 0), feet={"LF": (-2.2, 1.5, -20), "RF": (-1.7, 1.1, -14)}),
           16: dict(turns={**base, "body": (0, 0, 8), "abdomen": (0, 0, -4), "neck": (0, 0, 12), "head": (4, 0, 4), "tail": (0, 0, 16)}, shift=(-1.8, -0.4, 0), feet={"LF": (-2.0, 0), "RF": (-1.7, 0)}),
           21: dict(turns={**base, "body": (0, 0, 6), "neck": (0, -14, 10), "head": (-12, -10, 2), "jaw": (0, 0, 6), "tail": (0, 0, 8)}, shift=(-1.2, -0.3, 0), feet={"LF": (-1.7, 0), "RF": (-1.3, 0)}),
           29: dict(turns=base)}
    hurt = {0: st, 5: var(st, body=(6, 0, -8), abdomen=(0, 10, 10), neck=(0, -16, -10), head=(0, -10, 8), tail=(0, 14, 26), **{"L ear": (24, 0, 0), "R ear": (-24, 0, 0)}) | {"shift": (0.5, -0.4, 0)},
            13: var(st, body=(-2, 0, 2), abdomen=(0, -3, -3), neck=(0, 4, 4), tail=(0, -5, 6), **{"L ear": (8, 0, 0), "R ear": (-8, 0, 0)}) | {"shift": (0.1, -0.15, 0)}, 21: st}
    limp = {"L front leg": (8, 0, -20), "L front shin": (0, 0, 14), "L front feet": (0, 0, 24), "R front leg": (-16, 0, -34), "R front shin": (0, 0, 22), "R front feet": (0, 0, 28),
            "L back leg": (6, 0, 16), "L back shin": (0, 0, 12), "L back feet": (0, 0, 26), "R back leg": (-16, 0, 28), "R back shin": (0, 0, 6), "R back feet": (0, 0, 26)}
    free = ("LF", "RF", "LH", "RH")
    half = S["chest"][2] / 2

    def fall(a, f, hd=0):
        return dict(turns={**base, "body": (a, 0, -5 * f), "abdomen": (0, 0, -4 * f), "rump": (0, 0, -3 * f), "neck": (0, -10 * f, 10 * f), "head": (0, hd - 6 * f, 8 * f),
                           "jaw": (0, 0, 10 * f), **{n: (0, -10 * f + 6 * i * f, 10 * f - 10 * i * f) for i, n in enumerate(T)}, **{n: tuple(v * f for v in r) for n, r in limp.items()}},
                    shift=(0, (half - S["sh"] + S["chest"][1] / 2) * f, -0.9 * f), free=free, rest=True)
    die = {0: dict(turns={**base, **{n: Z for n in limp}}, free=free),
           7: dict(turns={**base, "body": (12, 0, 12), "abdomen": (0, 0, -8), "neck": (0, 8, 18), "head": (0, 0, 4), "jaw": (0, 0, 18), "tail": (0, 0, 12),
                          **{n: tuple(v * 0.2 for v in r) for n, r in limp.items()}, "L front leg": (4, 0, 28), "R front leg": (-4, 0, 34), "L front shin": (0, 0, -40), "R front shin": (0, 0, -46)},
                   shift=(0, -0.9, 0), free=free, rest=True),
           14: fall(48, 0.6), 20: fall(88, 1.0), 23: fall(82, 0.95, -3), 27: fall(86, 1.0)}
    # dive: the fox's mousing pounce: a crouch, a high leap, forepaws and nose down onto the prey
    crouch = dict(turns={**base, "body": (0, 0, 6), "abdomen": (0, 0, -6), "neck": (0, 0, 10), "head": (0, 0, 8), "tail": (0, 0, 10)},
                  shift=(0.6, -0.8 * k, 0), feet={"LF": (-0.6, 0), "RF": (-0.4, 0), "LH": (0.4, 0), "RH": (0.4, 0)})
    leap = dict(turns={**base, "body": (0, 0, -24), "abdomen": (0, 0, 6), "neck": (0, 0, -4), "head": (0, 0, 4), "tail": (0, 0, -20)},
                shift=(-1.0, 2.2 * k, 0), feet={"LF": (-0.6, 2.8 * k, -20), "RF": (-0.4, 2.6 * k, -20), "LH": (1.2, 0.6, 30), "RH": (1.0, 0.5, 30)})
    down = dict(turns={**base, "body": (0, 0, 28), "abdomen": (0, 0, -10), "neck": (0, 0, 22), "head": (0, 0, 10), "jaw": (0, 0, 10), "tail": (0, 0, -30)},
                shift=(-2.2, 1.0 * k, 0), feet={"LF": (-2.6, 0, 0), "RF": (-2.4, 0, 0), "LH": (-0.6, 1.4, 20), "RH": (-0.8, 1.2, 20)})
    land = dict(turns={**base, "body": (0, 0, 14), "abdomen": (0, 0, -8), "neck": (0, 0, 16), "head": (0, 0, 10), "tail": (0, 0, -6)},
                shift=(-2.2, -0.6 * k, 0), feet={"LF": (-2.6, 0), "RF": (-2.4, 0), "LH": (-2.0, 0), "RH": (-2.0, 0)})
    dive = {0: dict(turns=base), 8: crouch, 14: leap, 20: down, 26: land, 40: land, 48: dict(turns=base)}
    # yip: the head lifted, three quick calls
    yp = dict(turns={**base, "body": (0, 0, -3), "neck": (0, 0, -12), "head": (0, 0, -14)})
    yip = {0: dict(turns=base), 6: yp, 9: var(yp, jaw=(0, 0, 20), head=(0, 0, -18)), 12: yp, 15: var(yp, jaw=(0, 0, 20), head=(0, 0, -18)), 18: yp,
           21: var(yp, jaw=(0, 0, 22), head=(0, 0, -20)), 26: yp, 34: dict(turns=base)}
    return [dict(code="idle", frames=80, keys=idle), dict(code="sniff", frames=55, keys=sniff, end="Stop"), dict(code="eat", frames=42, keys=eat),
            dict(code="attack", frames=30, keys=att, stop="PlayTillEnd", end="Stop"), dict(code="hurt", frames=22, keys=hurt, stop="PlayTillEnd", end="Stop"),
            dict(code="death", frames=28, keys=die, stop="PlayTillEnd", end="Hold"), dict(code="sit", frames=60, keys={0: sit, 30: breathe(sit)}),
            dict(code="lie", frames=60, keys={0: lie, 30: breathe(lie)}), dict(code="sleep", frames=80, keys={0: slp, 40: breathe(slp, 1.4, 0.10)}),
            dict(code="dive", frames=50, keys=dive, stop="PlayTillEnd", end="Stop"), dict(code="yip", frames=35, keys=yip, end="Stop")]


def animations(rig, sp, S):
    po = Poser(rig)
    G = dict(gaits(sp, S), poses=poses(sp, S))
    out = [walk(po, G), run(po, G)] + simple(po, G)
    report(rig, out)
    return out
