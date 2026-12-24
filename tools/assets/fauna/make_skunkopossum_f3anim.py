"""Animations of the rebuilt skunks and opossum (make_skunkopossum_f3.py). The codes are the ones the released entities use and stay:
walk, run, sniff, attack, death, hurt, idle, dive, sit, lie, sleep, gather, eat; skunks warnwalk, spray, handstand; the opossum
playdead, hiss (frame counts and end modes as before). Written with the badger family's Poser (make_badger_anim.py, imported, not
changed): each pose is the turns of the trunk, head and tail plus where each foot stands; the legs are solved so the feet stay put.
Angles in degrees added to the rest pose: rotationZ + lowers the front (tips +x up), rotationY + turns the head to the animal's left
(+z), rotationX + rolls."""
import math

from make_badger_anim import Poser, breathe, gait, report

Z = (0, 0, 0)


def tails(rig):
    return [n for n in rig.order if n.startswith("tail") and "fur" not in n]


def tl(names, *v):
    """Tail turns: one (ry, rz) per segment from the root, the last repeated."""
    v = list(v) + [v[-1]] * (len(names) - len(v))
    return {n: (0, r[0], r[1]) for n, r in zip(names, v)}


def aim(rig, T, targets):
    """Tail turns (rotationZ deltas, one per segment) that bring each segment to the given model-space angle (deg; 90 straight up, over 90
    leaning forward over the back): each delta takes off what the segments before it have already turned."""
    targets = list(targets) + [targets[-1]] * (len(T) - len(targets))
    out, done = [], 0.0
    for n, want in zip(T, targets):
        d = want - rig.parts[n]["r"][2] - done
        out.append(round(d, 1))
        done += d
    return out


def var(b, shift=None, **t):
    c = dict(b)
    c["turns"] = {**b["turns"], **{k.replace("_", " "): x for k, x in t.items()}}
    if shift is not None:
        c["shift"] = shift
    return c


def walk(po, T, code="walk", frames=30, stride=1.1, lift=0.7, duty=0.62, roll=3.0, yaw=3.0, nod=2.0, bob=0.12, tail_up=None, wag=(5, 2)):
    poses = {}
    n = 8
    for i in range(n):
        t = i / n
        c, s = math.cos(2 * math.pi * t), math.sin(2 * math.pi * t)
        c2 = math.cos(4 * math.pi * t)
        tt = {}
        for j, name in enumerate(T):
            base = tail_up[j] if tail_up and j < len(tail_up) else (tail_up[-1] if tail_up else 0)
            tt[name] = (0, wag[0] * (0.5 + 0.3 * j) * math.cos(2 * math.pi * (t - 0.1 * j)), base + wag[1] * math.cos(4 * math.pi * (t - 0.1 * j)))
        poses[round(frames * t)] = dict(
            turns={"body": (roll * s, yaw * c, 1.0 * c2), "abdomen": (-roll * 0.6 * s, -2 * yaw * c, -1.0 * c2), "rump": (0, -yaw * c, 0),
                   "neck": (-roll * 0.4 * s, -yaw * 0.6 * c, 2 * c2), "head": (-roll * 0.6 * s, -yaw * 0.7 * c, nod * c2), **tt},
            shift=(0, bob * c2, 0),
            feet={"LH": gait(t, duty, stride, lift), "LF": gait(t - 0.25, duty, stride, lift),
                  "RH": gait(t - 0.5, duty, stride, lift), "RF": gait(t - 0.75, duty, stride, lift)})
    return po.play(code, frames, poses)


def run(po, T, frames=24, stride=1.5, lift=1.0, flex=10, pitch=5, bob=0.5, tail=8):
    poses = {}
    n = 8
    for i in range(n):
        t = i / n
        a = math.cos(2 * math.pi * (t - 0.10))
        b = math.sin(2 * math.pi * (t - 0.10))
        poses[round(frames * t)] = dict(
            turns={"body": (0, 0, pitch * b + flex * 0.4 * a), "abdomen": (0, 0, -flex * a), "rump": (0, 0, -flex * 0.6 * a),
                   "neck": (0, 0, -pitch * 0.8 * b - flex * 0.2 * a), "head": (0, 0, -pitch * 0.4 * b),
                   **{k: (0, 0, tail * math.cos(2 * math.pi * (t - 0.10 - 0.12 * j))) for j, k in enumerate(T)}},
            shift=(0, bob * math.sin(2 * math.pi * (t - 0.02)), 0),
            feet={"LH": gait(t + 0.02, 0.42, stride, lift), "RH": gait(t - 0.06, 0.42, stride, lift),
                  "LF": gait(t - 0.46, 0.42, stride * 0.95, lift), "RF": gait(t - 0.56, 0.42, stride * 0.95, lift)})
    return po.play("run", frames, poses)


LIMP = {"L front leg": (10, 0, -16), "L front shin": (0, 0, 12), "L front feet": (0, 0, 18), "R front leg": (-14, 0, -30), "R front shin": (0, 0, 20),
        "R front feet": (0, 0, 24), "L back leg": (8, 0, 14), "L back shin": (0, 0, 10), "L back feet": (0, 0, 24), "R back leg": (-14, 0, 24),
        "R back shin": (0, 0, 6), "R back feet": (0, 0, 22)}
ALLF = ("LF", "RF", "LH", "RH")


def common(rig, po, T, opossum=False, kit=False, spotted=False):
    """The poses every one of them has."""
    k = 0.8 if kit else 1.0
    base = {n: Z for n in ("body", "abdomen", "rump", "neck", "head", "jaw", "L ear", "R ear") + tuple(T)}
    st = dict(turns=dict(base))
    dip = 0.5 if opossum else 1.0
    out = []
    # idle (added over the others, so small): breathing, a look about, an ear turned, the tail stirring
    idle = {0: st, 8: var(breathe(st, 0.7, 0.05), head=(0, 4, -1), **{T[-1]: (0, 3, 1)}), 15: var(st, head=(1.5, 6, 0), L_ear=(-8, 0, 0)),
            23: var(breathe(st, 0.7, 0.05), head=(0, -4, -1), R_ear=(8, 0, 0), **{T[-1]: (0, -3, 1)})}
    out.append(dict(code="idle", frames=30, keys=idle))
    # sniff: nose to the ground, side to side
    low = {"body": (0, 0, 8), "abdomen": (0, 0, -5)}

    def sn(y, z):
        return dict(turns={**base, **low, "neck": (0, y * 0.5, 2 * dip), "head": (y * 0.2, y * 0.5, (1 + z) * dip), **tl(T, (-y * 0.2, 0))},
                    shift=(-0.15, -0.2 * k, 0), feet={"LF": (-0.4, 0), "RF": (-0.2, 0)})
    out.append(dict(code="sniff", frames=65, end="Stop", keys={0: st, 8: sn(0, 0), 16: sn(12, 3), 24: sn(18, 0), 32: sn(6, 4), 40: sn(-10, 0),
                                                                    48: sn(-18, 4), 56: sn(-6, 0), 64: st}))
    # eat: head down, jaw working
    eat0 = dict(turns={**base, **low, "neck": (0, 0, 4 * dip), "head": (0, 0, 3 * dip)}, shift=(-0.2, -0.3 * k, 0), feet={"LF": (-0.6, 0), "RF": (-0.5, 0)})
    out.append(dict(code="eat", frames=45, keys={0: eat0, 7: var(eat0, jaw=(0, 0, 9), head=(0, 0, 4)), 14: var(eat0, head=(5, 0, 8)),
                                                  21: var(eat0, jaw=(0, 0, 9), head=(5, 4, 4)), 28: var(eat0, head=(-3, 4, 8)),
                                                  35: var(eat0, jaw=(0, 0, 14), head=(-5, -4, 3)), 42: var(eat0, head=(0, -2, 8))}))

    # gather: scratch the ground with the forefeet, nose down
    def dg(a, sd):
        f = {"LF": (-1.0 * a - 0.5, 0.45 * max(0, a) + 0.05, -16 * a), "RF": (1.0 * a - 0.5, 0.45 * max(0, -a) + 0.05, 16 * a), "LH": (0.4, 0), "RH": (0.6, 0)}
        return dict(turns={**base, "body": (3 * a, 2 * a, 9), "abdomen": (0, 0, -6), "neck": (0, sd, -6), "head": (3 * a, sd * 0.7, -2 + 2 * abs(a))},
                    shift=(-0.2, -0.3 * k, 0), feet=f)
    out.append(dict(code="gather", frames=50, stop="PlayTillEnd", end="Stop",
                    keys={0: st, 6: dg(1, 3), 12: dg(-1, 2), 18: dg(1, -2), 24: dg(-1, -3), 30: dg(1, 0), 36: dg(-1, 2), 42: dg(0.2, 0), 49: st}))
    # attack: a lunge and a snap
    att = {0: dict(turns=dict(base)),
           8: dict(turns={**base, "body": (0, 0, -5), "abdomen": (0, 0, 5), "neck": (0, 0, -10), "head": (0, 0, 2), "jaw": (0, 0, 10)}, shift=(0.6, -0.2, 0)),
           16: dict(turns={**base, "body": (2, 0, -6), "neck": (0, 3, -8), "head": (6, 0, -6), "jaw": (0, 0, 32)}, shift=(-1.0, 0.3, 0),
                    feet={"LF": (-1.4, 1.0, -16), "RF": (-1.0, 0.5, -8)}),
           22: dict(turns={**base, "body": (0, 0, 6), "abdomen": (0, 0, -3), "neck": (0, 0, 6), "head": (3, 0, 3)}, shift=(-1.2, -0.25, 0),
                    feet={"LF": (-1.6, 0, 0), "RF": (-1.3, 0, 0)}),
           32: dict(turns={**base, "body": (-2, 0, 4), "neck": (0, -8, 4), "head": (-10, -6, 3), "jaw": (0, 0, 4)}, shift=(-0.8, -0.2, 0),
                    feet={"LF": (-1.4, 0, 0), "RF": (-1.1, 0, 0)}),
           44: dict(turns=dict(base))}
    out.append(dict(code="attack", frames=45, keys=att, stop="PlayTillEnd", end="Stop"))
    hurt = {0: st, 5: var(st, body=(6, 0, -6), abdomen=(0, 8, 6), neck=(0, -12, -10), head=(0, -8, 6), L_ear=(22, 0, 0), R_ear=(-22, 0, 0),
                          **tl(T, (10, 14), (6, 8), (0, 0))) | {"shift": (0.4, -0.4, 0)},
            14: var(st, body=(-2, 0, 2), abdomen=(0, -3, -2), neck=(0, 4, 4), head=(0, 2, 2), L_ear=(8, 0, 0), R_ear=(-8, 0, 0)) | {"shift": (0.1, -0.15, 0)}, 24: st}
    out.append(dict(code="hurt", frames=25, keys=hurt, stop="PlayTillEnd", end="Stop"))
    # sit: rump down, forelegs straight, tail round the side
    sit = dict(turns={**base, "body": (0, 0, -16), "abdomen": (0, 0, -14), "rump": (0, 0, 4), "neck": (0, 0, 10), "head": (0, 0, 10),
                      **tl(T, (30, 30), (24, -10), (14, -16))} if not opossum else
               {**base, "body": (0, 0, -16), "abdomen": (0, 0, -14), "rump": (0, 0, 4), "neck": (0, 0, 10), "head": (0, 0, 10), **tl(T, (16, 26), (20, 6), (16, 0), (10, -14))},
               shift=(1.0 * k, 0.2, 0), feet={"LF": (0.8 * k, 0), "RF": (0.8 * k, 0), "LH": (-0.8 * k, 0), "RH": (-0.8 * k, 0)}, rest=True)
    out.append(dict(code="sit", frames=30, keys={0: sit, 15: breathe(sit)}))
    lie = dict(turns={**base, "body": (0, 0, -5), "abdomen": (0, 0, 4), "rump": (0, 0, 6), "neck": (0, 0, 6), "head": (0, 0, 4),
                      **(tl(T, (10, -10), (16, -6), (16, -4)) if not opossum else tl(T, (8, 14), (14, 4), (10, 0), (6, -10)))},
               shift=(0, -1.3 * k, 0), feet={"LF": (-1.2 * k, 0), "RF": (-1.2 * k, 0), "LH": (-1.0 * k, 0), "RH": (-1.0 * k, 0)}, rest=True)
    out.append(dict(code="lie", frames=30, keys={0: lie, 15: breathe(lie)}))
    slp = dict(turns={**base, "body": (0, 10, -3), "abdomen": (0, 26, 2), "rump": (0, 22, 2), "neck": (0, 30, 10), "head": (12, 28, 10),
                      "L ear": (12, 0, 0), "R ear": (-12, 0, 0), **(tl(T, (40, -12), (40, -4), (36, 0)) if not opossum else tl(T, (40, 14), (44, 2), (40, 0), (30, -6)))},
               shift=(0, -1.4 * k, 0), feet={"LF": (-0.6 * k, 0), "RF": (-0.6 * k, 0), "LH": (-0.8 * k, 0), "RH": (-0.8 * k, 0)}, rest=True)
    out.append(dict(code="sleep", frames=30, keys={0: slp, 15: breathe(slp, 1.2, 0.1)}))

    # death: falls onto its side
    zero = {n: Z for n in LIMP}

    def side(a, f, hd=0, jaw=0.0):
        return dict(turns={**base, "body": (a, 0, -5 * f), "abdomen": (0, 0, -3 * f), "rump": (0, 0, -4 * f), "neck": (0, -8 * f, 8 * f), "head": (0, hd, 6 * f),
                           "jaw": (0, 0, (8 + jaw) * f), **tl(T, (-12 * f, 8 * f), (-6 * f, 4 * f), (0, 0)), **{n: tuple(v * f for v in r) for n, r in LIMP.items()}},
                    shift=(0, -1.6 * f, -1.0 * f), free=ALLF, rest=True)
    die = {0: dict(turns={**base, **zero}, free=ALLF),
           8: dict(turns={**base, "body": (10, 0, 8), "abdomen": (0, 0, -6), "neck": (0, 8, 12), "head": (0, 0, 6), "jaw": (0, 0, 14),
                          **{n: tuple(v * 0.2 for v in r) for n, r in LIMP.items()}, "L front leg": (4, 0, 22), "R front leg": (-4, 0, 28)},
                    shift=(0, -0.7, 0), free=ALLF, rest=True),
           16: side(48, 0.6), 22: side(88, 1.0), 25: side(82, 0.96, -3), 29: side(86, 1.0)}
    out.append(dict(code="death", frames=30, keys=die, stop="PlayTillEnd", end="Hold"))
    # dive (swimming): level, head up, paddling
    dv = {}
    for i in range(6):
        t = i / 6
        c = math.cos(2 * math.pi * t)
        dv[round(90 * t)] = dict(turns={**base, "body": (0, 0, -6), "abdomen": (0, 0, 2), "neck": (0, 0, -10), "head": (0, 0, -10), **tl(T, (6 * c, -4))},
                                 feet={"LF": (0.8 * c, 0.6 + 0.4 * c, 20 * c), "RF": (-0.8 * c, 0.6 - 0.4 * c, -20 * c),
                                       "LH": (-0.8 * c, 0.5 - 0.3 * c, -20 * c), "RH": (0.8 * c, 0.5 + 0.3 * c, 20 * c)}, shift=(0, 0.3, 0))
    out.append(dict(code="dive", frames=90, keys=dv, end="Stop"))
    return out, base, st, side


def skunk_extra(rig, po, T, base, st, spotted, kit):
    out = []
    n = len(T)
    upd = aim(rig, T, [80, 90, 100, 112, 128][:n] if not spotted else [76, 90, 106, 124][:n])
    out.append(walk(po, T, "warnwalk", frames=30, stride=0.8, lift=0.75, duty=0.64, roll=2.0, yaw=2.0, nod=1.0, bob=0.18, tail_up=upd, wag=(2, 1)))
    raised = tl(T, *[(0, d) for d in upd])

    # spray: two stamps of the forefeet, tail raised, then the U: forequarters turned one way and the hindquarters the other, so the head
    # and the raised rump both face the threat; held, then back
    def stamp(side_):
        return dict(turns={**base, **raised, "body": (0, 0, -4)}, shift=(0, 0.3, 0),
                    feet={"LF": (0, 0.9, -20) if side_ == "L" else (0, 0, 0), "RF": (0, 0.9, -20) if side_ == "R" else (0, 0, 0)})
    flat = dict(turns={**base, **raised})
    u = dict(turns={**base, **raised, "body": (0, 34, 0), "abdomen": (0, -40, 0), "rump": (0, -26, 0), "neck": (0, 26, 0), "head": (0, 16, -4)},
             feet={"LF": (0.3, 0, 0), "RF": (-0.3, 0, 0), "LH": (0.5, 0, 0), "RH": (0.1, 0, 0)})
    out.append(dict(code="spray", frames=50, stop="PlayTillEnd", end="Stop", keys={0: st, 5: stamp("L"), 9: flat, 13: stamp("R"), 17: flat, 26: u, 40: u, 49: st}))
    # handstand (the spotted skunk's threat): up on the forefeet, hindquarters and fanned tail over the head
    hs = dict(turns={**base, "body": (0, 0, 62), "abdomen": (0, 0, 8), "rump": (0, 0, 10), "neck": (0, 0, -46), "head": (0, 0, -18),
                     **tl(T, *[(0, d) for d in aim(rig, T, [40, 60, 80, 92])]),
                     "L back leg": (0, 0, -40), "R back leg": (0, 0, -40), "L back shin": (0, 0, 30), "R back shin": (0, 0, 30),
                     "L back feet": (0, 0, 20), "R back feet": (0, 0, 20)},
              shift=(-1.2, 2.2 if not kit else 1.8, 0), feet={"LF": (-0.4, 0, 0), "RF": (-0.4, 0, 0)}, free=("LH", "RH"))
    hs0 = dict(turns={**base, **{k: Z for k in ("L back leg", "R back leg", "L back shin", "R back shin", "L back feet", "R back feet")}})
    out.append(dict(code="handstand", frames=50, stop="PlayTillEnd", end="Stop", keys={0: hs0, 12: hs, 36: hs, 49: hs0}))
    return out


def opossum_extra(rig, po, T, base, st, side):
    out = []
    # playdead: rolls onto its side into the death pose, mouth agape, tail curled; held
    d0 = dict(turns={**base, **{n: Z for n in LIMP}}, free=ALLF)
    pd = side(86, 1.0, -4, jaw=26)
    pd["turns"].update(tl(T, (-20, 10), (-16, 24), (-10, 30), (0, 40)))
    out.append(dict(code="playdead", frames=61, stop="EaseOut", end="Hold", keys={0: d0, 14: pd, 60: pd}))
    hs = dict(turns={**base, "body": (0, 0, 6), "abdomen": (0, 0, -3), "neck": (0, 0, -8), "head": (0, 0, -16), "jaw": (0, 0, 38), "L ear": (-14, 0, 0), "R ear": (14, 0, 0)},
              shift=(0.3, -0.3, 0), feet={"LF": (0.2, 0), "RF": (0.2, 0)})
    out.append(dict(code="hiss", frames=40, stop="PlayTillEnd", end="Stop", keys={0: st, 10: hs, 30: hs, 39: st}))
    return out


def animations(rig, name):
    po = Poser(rig)
    T = tails(rig)
    opossum = name.startswith("opossum")
    kit = name.endswith("baby")
    spotted = "spotted" in name
    out = []
    if opossum:
        out.append(walk(po, T, frames=30, stride=1.2 if not kit else 0.95, lift=0.7, roll=3.5, yaw=3.5, wag=(4, 1.5)))
    else:
        out.append(walk(po, T, frames=30, stride=1.0 if not kit else 0.8, lift=0.65, roll=3.0, yaw=2.5, bob=0.16, wag=(4, 2)))
    simple, base, st, side = common(rig, po, T, opossum, kit, spotted)
    out.append(run(po, T, stride=1.4 if not kit else 1.1, tail=6 if not opossum else 8))
    for a in simple:
        out.append(po.play(a["code"], a["frames"], a["keys"], a.get("stop", "EaseOut"), a.get("end", "Repeat")))
    extra = skunk_extra(rig, po, T, base, st, spotted, kit) if not opossum else opossum_extra(rig, po, T, base, st, side)
    for a in extra:
        out.append(a if "keyframes" in a else po.play(a["code"], a["frames"], a["keys"], a.get("stop", "EaseOut"), a.get("end", "Repeat")))
    report(rig, out)
    return out
