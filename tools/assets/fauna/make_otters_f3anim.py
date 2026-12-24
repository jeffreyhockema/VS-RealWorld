"""Animations of the reworked otters (make_otters_f3.py), the released codes: walk, run, idle, sniff, stand, rest, sleep, attack, hurt,
die, swim, swimfast, and swimidle (river otter) or floatback and swimback (sea otter). Written as make_badger_anim.py writes poses
(trunk, head and tail turns plus where each paw stands, legs solved); in the water the legs are turned freely and the whole animal is
placed so its trunk rides where the released model rode (the game's waterline is set by the entity, not here)."""
import numpy as np

from make_badger_anim import Poser, breathe, report, run, simple, walk

Z = (0, 0, 0)
LEGS = ("L front leg", "L front shin", "L front feet", "R front leg", "R front shin", "R front feet",
        "L back leg", "L back shin", "L back feet", "R back leg", "R back shin", "R back feet")
FREE = ("LF", "RF", "LH", "RH")
TRUNK = ("body", "abdomen", "rump") + tuple(p + t for p in ("cs", "ln", "hp") for t in ("T", "B", "TL", "TR", "BL", "BR"))
# (the sea otter's chamfer pieces, f3-8: absent on the river otter, so its poses are unchanged)
# where the released model's trunk rode in the water (its lowest trunk corner, model units): kept so the waterline is unchanged
WATER = {"riverotter": 0.2, "riverotterpup": 0.4, "seaotter": 0.6, "seaotterpup": 0.8}
BACK = {"seaotter": 2.4, "seaotterpup": 1.5}          # floatback / swimback: the lowest point of the back (released: 2.37, 1.48)


class OtterPoser(Poser):
    def placed(self, low, measure=TRUNK, **kw):
        """A pose whose lowest corner among `measure` parts is at y = low (the shift's y is found)."""
        sh = list(kw.pop("shift", (0, 0, 0)))
        for _ in range(3):
            pose = self.make(shift=tuple(sh), **kw)
            c = self.rig.corners(pose)
            m = min(float(c[n][:, 1].min()) for n in measure if n in c)
            sh[1] += low - m
        return dict(kw, shift=tuple(sh))


def tails(S):
    return ["tail"] + [f"tail {i + 1}" for i in range(1, len(S["tail"]))]


def legturns(lf, ls, lp, hl, hs, hp, rxf=0, rxh=0, sf=0.0, sh_=0.0):
    """Free legs: upper, lower and foot turns of the fore (lf, ls, lp) and hind (hl, hs, hp) pairs; sf, sh_ phase offsets for R."""
    return {"L front leg": (rxf, 0, lf + sf), "L front shin": (0, 0, ls), "L front feet": (0, 0, lp),
            "R front leg": (-rxf, 0, lf - sf), "R front shin": (0, 0, ls), "R front feet": (0, 0, lp),
            "L back leg": (rxh, 0, hl + sh_), "L back shin": (0, 0, hs), "L back feet": (0, 0, hp),
            "R back leg": (-rxh, 0, hl - sh_), "R back shin": (0, 0, hs), "R back feet": (0, 0, hp)}


def poses(po, S):
    kind, sea, pup = S["kind"], S["sea"], S["pup"]
    k = 0.85 if pup else 1.0
    T = tails(S)
    names = ("body", "abdomen", "rump", "neck", "head", "jaw", "L ear", "R ear") + tuple(T)
    base = {n: Z for n in names}
    st = dict(turns=dict(base))

    def tl(*v):
        return {n: r for n, r in zip(T, v)}

    def var(b, **t):
        c = dict(b)
        c["turns"] = {**b["turns"], **{a.replace("_", " "): v for a, v in t.items()}}
        return c
    if sea:
        # ashore the sea otter hunches: the back arched, highest over the hips, head and chest low
        hunch = {"body": (0, 0, 5), "abdomen": (0, 0, -4), "rump": (0, 0, -6), "neck": (0, 0, 6), "head": (0, 0, -6)}
        st = dict(turns={**base, **hunch}, feet={"LF": (-0.2, 0), "RF": (-0.2, 0), "LH": (0.3, 0), "RH": (0.3, 0)})
    idle = {0: st, 25: var(breathe(st, 0.8, 0.05), head=(0, 10, (-6 if sea else 0) - 2), **tl((0, 4, 1), (0, 4, 1))),
            50: var(st, head=(2, 14, -6 if sea else 0), **{"L ear": (-6, 0, 0)}), 75: var(breathe(st, 0.8, 0.05), head=(0, -10, (-6 if sea else 0) - 1), **tl((0, -4, 1), (0, -4, 1)))}
    sn = lambda y, z: dict(turns={**base, "body": (0, 0, 8), "abdomen": (0, 0, -6), "neck": (0, y * 0.5, 20), "head": (y * 0.2, y * 0.6, 4 + z), **tl((0, -y * 0.3, 4))},  # noqa: E731
                           shift=(-0.2, -0.5 * k, 0), feet={"LF": (-0.5, 0), "RF": (-0.3, 0)})
    sniff = {0: dict(turns=base), 7: sn(0, 0), 13: sn(14, 4), 19: sn(20, 0), 26: sn(8, 4), 33: sn(-10, 0), 40: sn(-18, 4), 49: dict(turns=base)}
    # stand: the river otter's periscope on its hind feet, the tail a prop; the sea otter sits up hunched
    if not sea:
        stand0 = dict(turns={**base, "body": (0, 0, -52), "abdomen": (0, 0, 6), "rump": (0, 0, 14), "neck": (0, 0, 34), "head": (0, 0, 22),
                             **tl((0, 0, 22), (0, 0, 8), (0, 0, 2)), **{n: v for n, v in legturns(-10, -40, 50, 0, 0, 0).items() if "front" in n}},
                      shift=(2.6 * k, 0, 0), feet={"LH": (-2.2 * k, 0), "RH": (-2.2 * k, 0)}, free=("LF", "RF"), rest=True)
    else:
        stand0 = dict(turns={**base, "body": (0, 0, -30), "abdomen": (0, 0, -2), "rump": (0, 0, 8), "neck": (0, 0, 22), "head": (0, 0, 12),
                             **tl((0, 0, 14), (0, 0, 4)), **{n: v for n, v in legturns(30, -70, 40, 0, 0, 0).items() if "front" in n}},
                      shift=(1.6 * k, 0, 0), feet={"LH": (-1.2 * k, 0), "RH": (-1.2 * k, 0)}, free=("LF", "RF"), rest=True)
    stand = {0: stand0, 20: var(breathe(stand0), head=(0, 20, stand0["turns"]["head"][2])), 40: var(stand0, head=(3, 26, stand0["turns"]["head"][2] + 2)),
             60: var(breathe(stand0), head=(0, -20, stand0["turns"]["head"][2])), 79: stand0}
    lie = dict(turns={**base, "body": (0, 0, -4), "abdomen": (0, 0, 3), "rump": (0, 0, 4), "neck": (0, 0, 8), "head": (0, 0, 6), **tl((0, 6, 4), (0, 8, 0))},
               shift=(0, -1.8 * k, 0), feet={"LF": (-1.6 * k, 0), "RF": (-1.6 * k, 0), "LH": (1.2 * k, 0), "RH": (1.2 * k, 0)}, rest=True)
    rest_ = {0: lie, 40: breathe(lie), 60: var(lie, neck=(0, 10, -6), head=(0, 14, -4)), 80: var(lie, neck=(0, 10, -6), head=(0, 18, -4)), 100: breathe(lie), 119: lie}
    slp = dict(turns={**base, "body": (0, 14, -4), "abdomen": (0, 34, 4), "rump": (0, 26, 4), "neck": (0, 36, 12), "head": (10, 30, 10),
                      **tl((0, 36, 4), (0, 34, 0), (0, 30, 0))},
               shift=(0, -1.9 * k, 0), feet={"LF": (-0.8 * k, 0), "RF": (-0.8 * k, 0), "LH": (-1.0 * k, 0), "RH": (-1.0 * k, 0)}, rest=True)
    att = {0: dict(turns=base),
           5: dict(turns={**base, "body": (0, 0, 5), "abdomen": (0, 0, -8), "neck": (0, 0, 2)}, shift=(0.8, -0.4, 0)),
           9: dict(turns={**base, "body": (0, 0, -6), "abdomen": (0, 0, 6), "neck": (0, 0, -8), "head": (4, 0, -6), "jaw": (0, 0, 30)},
                   shift=(-1.4, 0.5, 0), feet={"LF": (-1.8, 1.0, -16), "RF": (-1.4, 0.7, -10)}),
           13: dict(turns={**base, "body": (0, 0, 6), "neck": (0, 0, 8), "head": (0, 0, 2), "jaw": (0, 0, 4)}, shift=(-1.4, -0.3, 0), feet={"LF": (-1.6, 0), "RF": (-1.4, 0)}),
           19: dict(turns=base)}
    hurt = {0: dict(turns=base), 4: var(dict(turns=base), body=(6, 0, -6), abdomen=(0, 10, 8), neck=(0, -14, -10), head=(0, -10, -8), jaw=(0, 0, 18), tail=(0, 12, 14)) | {"shift": (0.4, -0.3, 0)},
            13: dict(turns=base)}
    limp = {"L front leg": (8, 0, -20), "L front shin": (0, 0, 14), "L front feet": (0, 0, 20), "R front leg": (-16, 0, -30), "R front shin": (0, 0, 20), "R front feet": (0, 0, 24),
            "L back leg": (6, 0, 14), "L back shin": (0, 0, 10), "L back feet": (0, 0, 22), "R back leg": (-16, 0, 24), "R back shin": (0, 0, 6), "R back feet": (0, 0, 22)}

    def fall(a, f, hd=0):
        return dict(turns={**base, "body": (a, 0, -4 * f), "abdomen": (0, 0, -3 * f), "neck": (0, -8 * f, 8 * f), "head": (0, hd - 6 * f, 8 * f), "jaw": (0, 0, 10 * f),
                           **{n: (0, -8 * f, 4 * f) for n in T}, **{n: tuple(v * f for v in r) for n, r in limp.items()}}, free=FREE, rest=True)
    die = {0: dict(turns={**base, **{n: Z for n in limp}}, free=FREE), 8: fall(40, 0.5), 16: fall(86, 1.0), 20: fall(80, 0.95, -3), 29: fall(86, 1.0)}

    # ---- in the water
    wl = WATER[kind]

    def swimpose(t, amp, fast):
        c, s_ = np.cos(2 * np.pi * t), np.sin(2 * np.pi * t)
        turns = {**base, "body": (0, 0, -4 + 2 * amp * s_), "abdomen": (0, 0, 4 * amp * np.sin(2 * np.pi * (t - 0.12))), "rump": (0, 0, 6 * amp * np.sin(2 * np.pi * (t - 0.25))),
                 "neck": (0, 0, -16), "head": (0, 0, 12 - 2 * amp * s_), "jaw": Z,
                 **{n: (0, 0, (8 + 5 * i) * amp * np.sin(2 * np.pi * (t - 0.35 - 0.12 * i))) for i, n in enumerate(T)},
                 **legturns(62 + 10 * amp * c, 20, 30, 64 + 26 * amp * np.sin(2 * np.pi * (t - 0.2)), 10, 20 + 30 * amp * np.sin(2 * np.pi * (t - 0.3)),
                            rxf=-10, rxh=-8)}
        return po.placed(wl + 0.25 * amp * np.sin(2 * np.pi * (t + 0.25)), turns=turns, free=FREE)
    swim = {round(30 * i / 8): swimpose(i / 8, 1.0, False) for i in range(8)}
    swimfast = {round(18 * i / 8): swimpose(i / 8, 1.7, True) for i in range(8)}
    out = [dict(code="idle", frames=100, keys=idle), dict(code="sniff", frames=50, keys=sniff, stop="PlayTillEnd", end="Stop"),
           dict(code="stand", frames=80, keys=stand), dict(code="rest", frames=120, keys=rest_), dict(code="sleep", frames=120, keys={0: slp, 60: breathe(slp, 1.4, 0.1)}),
           dict(code="attack", frames=20, keys=att, stop="PlayTillEnd", end="Stop"), dict(code="hurt", frames=14, keys=hurt, stop="PlayTillEnd", end="Stop"),
           dict(code="die", frames=30, keys=die, stop="PlayTillEnd", end="Hold"),
           dict(code="swim", frames=30, keys=swim), dict(code="swimfast", frames=18, keys=swimfast)]
    if not sea:
        def tread(t):
            s1, s2 = np.sin(2 * np.pi * t), np.sin(4 * np.pi * t)
            turns = {**base, "body": (0, 0, -10), "abdomen": (0, 0, 4), "rump": (0, 0, 6), "neck": (0, 0, -16), "head": (0, 18 * s1, 14), **tl((0, 8 * s1, 6), (0, 8 * s1, 2), (0, 6 * s1, 0)),
                     **legturns(20 + 30 * s2, -20, 10, 30 + 30 * np.sin(4 * np.pi * t + 1.5), 10, -10, sf=10 * s2, sh_=10 * s2)}
            return po.placed(wl + 0.1 * s1, turns=turns, free=FREE)
        out.append(dict(code="swimidle", frames=48, keys={round(48 * i / 8): tread(i / 8) for i in range(8)}))
    else:
        # f3-8: afloat it lies in the water. The released model rode with its lowest point at BACK, on the surface; now the trunk's middle
        # (half its depth in the pose) sits there: belly, chest, head and paws out, the back and lower flanks under
        bk = BACK[kind]
        lift = 10 if S["pup"] else 0                 # the pup's big head held a little higher, its chin clear of the water

        def floatk(t, groom=0.0, scull=None):
            s1 = np.sin(2 * np.pi * t)
            hl = 30 + 4 * s1
            turns = {**base, "body": (180, 0, -2 * s1), "abdomen": (0, 0, 2), "rump": (0, 0, 4), "neck": (0, 12 * s1 * (1 - groom), 40 + lift + 8 * groom),
                     "head": (0, 10 * np.sin(2 * np.pi * (t + 0.3)) * (1 - groom), -18 + 14 * groom), "jaw": Z, **tl((0, 0, 8 + 3 * s1), (0, 0, -2)),
                     **legturns(100 - 30 * groom, -70 + 10 * groom, -30, hl + 20, 10, 70, rxf=18, rxh=-14, sf=8 * groom * np.sin(12 * np.pi * t))}
            if scull is not None:
                for nm, ph in (("L", 0.0), ("R", 0.5)):
                    turns[f"{nm} back leg"] = ((-14 if nm == "L" else 14), 0, 24 + 22 * np.sin(2 * np.pi * (scull + ph)))
                    turns[f"{nm} back feet"] = (0, 0, 40 + 20 * np.sin(2 * np.pi * (scull + ph + 0.15)))
                turns["tail"] = (0, 0, 8 + 10 * np.sin(2 * np.pi * (scull - 0.2)))
            first = po.placed(bk, measure=TRUNK, turns=turns, free=FREE)
            c = po.rig.corners(po.make(**first))
            ys = np.concatenate([c[n][:, 1] for n in TRUNK if n in c])
            return po.placed(bk - 0.5 * float(ys.max() - ys.min()) + (0.5 if S["pup"] else 0.0) + 0.12 * s1, measure=TRUNK, turns=turns, free=FREE)
        fb = {}
        for i in range(12):
            t = i / 12
            g = max(0.0, min(1.0, (t - 0.55) / 0.07)) * max(0.0, min(1.0, (0.88 - t) / 0.08))
            fb[round(120 * t)] = floatk(t, g)
        out.append(dict(code="floatback", frames=120, keys=fb))
        out.append(dict(code="swimback", frames=36, keys={round(36 * i / 8): floatk(0.1, 0.0, scull=i / 8) for i in range(8)}))
    return out


def gaits(S):
    T = tails(S)
    k = 0.85 if S["pup"] else 1.0
    if S["sea"]:
        w = dict(frames=34, stride=1.0 * k, lift=0.7 * k, duty=0.62, roll=3.0, yaw=3.0, nod=2.0, bob=0.12)
        r = dict(frames=22, stride=1.5 * k, lift=0.9 * k, flex=10, pitch=5, bob=0.4, low=-0.05, tail={n: 6 for n in T})
    else:
        w = dict(frames=28, stride=1.2 * k, lift=0.7 * k, duty=0.6, roll=2.0, yaw=3.5, nod=2.0, bob=0.12)
        r = dict(frames=16, stride=1.9 * k, lift=1.0 * k, flex=16, pitch=6, bob=0.55, low=0.0, tail={n: 7 + 2 * i for i, n in enumerate(T)})
    return {"walk": w, "run": r, "tailwag": {n: (4 + 2 * i, 2, 0.05 + 0.1 * i) for i, n in enumerate(T)}}


def animations(rig, S):
    po = OtterPoser(rig)
    po.tracks = set()
    G = dict(gaits(S), poses=poses(po, S))
    out = [walk(po, G), run(po, G)] + simple(po, G)
    report(rig, out)
    return out
