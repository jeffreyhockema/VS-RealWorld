"""Animations of the badger family. Every pose is the trunk's, head's and tail's turns plus where each paw stands; Rig.solve_leg finds the
legs, so in walk, dig, sit, sleep the paws stay where they are put. Angles in degrees added to the rest pose: rotationZ + lowers
the front, rotationY + turns the head to the animal's left (+z), rotationX + rolls."""
import math

import numpy as np

from make_badger_lib import anim, rot

LEGS = {"LF": ("L front leg", "L front shin", "L front feet"), "RF": ("R front leg", "R front shin", "R front feet"),
        "LH": ("L back leg", "L back shin", "L back feet"), "RH": ("R back leg", "R back shin", "R back feet")}


class Poser:
    def __init__(self, rig):
        self.rig = rig
        self.home = {k: rig.point(v[2], (0, 0, 0))[:2] for k, v in LEGS.items()}

    def make(self, turns, shift=(0, 0, 0), feet=None, free=(), rest=False):
        """rest: the trunk lies on the ground: raised or lowered until its lowest box corner (legs aside) is at 0."""
        if rest:
            for _ in range(2):
                pose = self.make(turns, shift, feet, free)
                low = min(float(c[:, 1].min()) for n, c in self.rig.corners(pose).items() if min(self.rig.parts[n]["size"]) > 0
                          and (free or not any(k in n for k in ("leg", "shin", "feet", "claw"))) and not n.startswith("R claw") and not n.startswith("L claw"))
                shift = (shift[0], shift[1] - low + 0.02, shift[2])
        """turns {part: (rx, ry, rz)}; shift: the trunk moved in the world; feet {leg: (dx, dy, pitch)} from the standing place;
        free: legs left to hang with the turns given for them."""
        rig, pose = self.rig, {}
        for n, r in turns.items():
            if n in rig.parts:
                pose[n] = {"r": list(r)}
        b = rig.order[0]
        br = pose.get(b, {}).get("r", [0, 0, 0])
        R = rot(*[rig.parts[b]["lr"][i] + br[i] for i in range(3)])
        pose[b] = {"r": br, "o": list(R.T @ np.array(shift, float))}
        for k, leg in LEGS.items():
            if k in free:
                continue
            dx, dy, pitch = (list((feet or {}).get(k, (0, 0, 0))) + [0, 0, 0])[:3]
            h = self.home[k]
            rig.solve_leg(pose, leg, (h[0] + dx, h[1] + dy), pitch)
            miss = float(np.hypot(*(rig.point(leg[2], (0, 0, 0), pose)[:2] - (h[0] + dx, h[1] + dy))))
            self.miss = max(getattr(self, "miss", 0), miss)
        # every track of an animation has the same channels at every key
        for n in rig.order:
            if n in self.tracks and n not in pose:
                pose[n] = {"r": [0, 0, 0]}
        return pose

    def play(self, code, frames, poses, stop="EaseOut", end="Repeat"):
        """poses {frame: kwargs of make}."""
        self.tracks = {n for p in poses.values() for n in p.get("turns", {}) if n in self.rig.parts}
        self.miss = 0
        out = anim(code, frames, {f: self.make(**p) for f, p in poses.items()}, stop, end)
        if self.miss > 0.15:
            print("  ", code, "a paw misses its place by", round(self.miss, 2))
        return out


def gait(phase, duty, stride, lift):
    """Foot (dx, dy, pitch) at phase 0..1 of one leg: on the ground for `duty`, pushed back at even speed, then swung forward."""
    p = phase % 1
    if p < duty:
        u = p / duty
        return (-stride + 2 * stride * u, 0.0, 0.0 if u < 0.85 else -14)
    u = (p - duty) / (1 - duty)
    e = u * u * (3 - 2 * u)
    return (stride - 2 * stride * e, lift * math.sin(math.pi * u), -22 * math.sin(math.pi * u) * (1 - 0.6 * u))


def walk(po, S):
    n, poses = 8, {}
    F = S["walk"]["frames"]
    w = S["walk"]
    for i in range(n):
        t = i / n
        c, s = math.cos(2 * math.pi * t), math.sin(2 * math.pi * t)
        c2 = math.cos(4 * math.pi * t)
        poses[round(F * t)] = dict(
            turns={"body": (w["roll"] * s, w["yaw"] * c, 1.0 * c2), "abdomen": (-w["roll"] * 0.6 * s, -2 * w["yaw"] * c, -1.0 * c2),
                   "rump": (0, -w["yaw"] * c, 0), "neck": (-w["roll"] * 0.4 * s, -w["yaw"] * 0.6 * c, 2 * c2), "head": (-w["roll"] * 0.6 * s, -w["yaw"] * 0.7 * c, w["nod"] * c2),
                   **{k: (0, v[0] * math.cos(2 * math.pi * (t - v[2])), v[1] * math.cos(4 * math.pi * (t - v[2]))) for k, v in S["tailwag"].items()}},
            shift=(0, w["bob"] * c2, 0),
            feet={"LH": gait(t, w["duty"], w["stride"], w["lift"]), "LF": gait(t - 0.25, w["duty"], w["stride"], w["lift"]),
                  "RH": gait(t - 0.5, w["duty"], w["stride"], w["lift"]), "RF": gait(t - 0.75, w["duty"], w["stride"], w["lift"])})
    return po.play("walk", F, poses)


def run(po, S):
    r = S["run"]
    n, F, poses = 10, r["frames"], {}
    for i in range(n):
        t = i / n
        a = math.cos(2 * math.pi * (t - 0.10))          # +1: gathered under the trunk, -1: stretched
        b = math.sin(2 * math.pi * (t - 0.10))
        poses[round(F * t)] = dict(
            turns={"body": (0, 0, r["pitch"] * b + r["flex"] * 0.4 * a), "abdomen": (0, 0, -r["flex"] * a), "rump": (0, 0, -r["flex"] * 0.7 * a),
                   "neck": (0, 0, -r["pitch"] * 0.8 * b - r["flex"] * 0.2 * a), "head": (0, 0, -r["pitch"] * 0.4 * b),
                   **{k: (0, 0, v * math.cos(2 * math.pi * (t - 0.10 - 0.12 * j))) for j, (k, v) in enumerate(r["tail"].items())}},
            shift=(0, r["bob"] * math.sin(2 * math.pi * (t - 0.02)) + r["low"], 0),
            feet={"LH": gait(t + 0.02, 0.42, r["stride"], r["lift"]), "RH": gait(t - 0.06, 0.42, r["stride"], r["lift"]),
                  "LF": gait(t - 0.46, 0.42, r["stride"] * 0.95, r["lift"]), "RF": gait(t - 0.56, 0.42, r["stride"] * 0.95, r["lift"])})
    return po.play("run", F, poses)


def simple(po, S):
    out = []
    for a in S["poses"]:
        out.append(po.play(a["code"], a["frames"], a["keys"], a.get("stop", "EaseOut"), a.get("end", "Repeat")))
    return out


def breathe(base, amount=0.9, up=0.10):
    """A resting pose that breathes: keys at 0 and half way."""
    b = dict(base)
    t = dict(base["turns"])
    ab = t.get("abdomen", (0, 0, 0))
    bo, ne = t.get("body", (0, 0, 0)), t.get("neck", (0, 0, 0))
    t["body"] = (bo[0], bo[1], bo[2] - amount * 0.5)
    t["abdomen"] = (ab[0], ab[1], ab[2] + amount)
    t["neck"] = (ne[0], ne[1], ne[2] + amount * 0.8)
    b["turns"] = t
    s = base.get("shift", (0, 0, 0))
    b["shift"] = (s[0], s[1] + up, s[2])
    return b


BADGER = {
    "walk": dict(frames=32, stride=1.35, lift=0.9, duty=0.62, roll=3.5, yaw=3.0, nod=2.0, bob=0.14),
    "run": dict(frames=20, stride=1.75, lift=1.2, flex=8, pitch=5, bob=0.4, low=-0.1, tail={"tail": 9, "tail end": 9}),
    "tailwag": {"tail": (6, 2, 0.1), "tail end": (7, 3, 0.2)},
}


def badger_poses(kit):
    k = 0.85 if kit else 1.0
    Z = (0, 0, 0)
    sit = dict(turns={"body": (0, 0, -6), "abdomen": (0, 0, -12), "rump": (0, 0, 6), "neck": (0, 0, 2), "head": (0, 0, 3), "tail": (0, 0, 40), "tail end": (0, 0, 14)},
               shift=(1.3 * k, -0.35 * k, 0), feet={"LF": (0.6 * k, 0), "RF": (0.6 * k, 0), "LH": (-1.0 * k, 0), "RH": (-1.0 * k, 0)}, rest=True)
    lie = dict(turns={"body": (0, 0, -6), "abdomen": (0, 0, 3), "rump": (0, 0, 11), "neck": (0, 0, 8), "head": (0, 0, 8), "tail": (0, 0, 22), "tail end": (0, 0, 14)},
               shift=(0, -1.75 * k, 0), feet={"LF": (-1.6 * k, 0), "RF": (-1.6 * k, 0), "LH": (-1.3 * k, 0), "RH": (-1.3 * k, 0)}, rest=True)
    slp = dict(turns={"body": (0, 6, -3), "abdomen": (0, 24, 0), "rump": (0, 20, 0), "neck": (0, 30, 10), "head": (14, 26, 12), "tail": (0, 40, 22), "tail end": (0, 30, 14)},
               shift=(0, -1.85 * k, 0), feet={"LF": (-0.6 * k, 0), "RF": (-0.6 * k, 0), "LH": (-0.9 * k, 0), "RH": (-0.9 * k, 0)}, rest=True)
    down = {"body": (0, 0, 13), "abdomen": (0, 0, -9), "rump": (0, 0, -4)}

    def digk(a, side, dirt=0.0):
        """a -1..1: which paw is forward."""
        f = {"LF": (-1.5 * a - 0.7, 0.55 * max(0, a) + 0.05, -18 * a), "RF": (1.5 * a - 0.7, 0.55 * max(0, -a) + 0.05, 18 * a), "LH": (0.6, 0), "RH": (0.9, 0)}
        return dict(turns={**down, "body": (4 * a, 2 * a, 13), "neck": (0, side, 4), "head": (3 * a, side * 0.7, 1 + 2 * abs(a)), "tail": (0, 4 * a, -6)},
                    shift=(-0.3, -0.75 * k - 0.1 * abs(a), 0), feet=f)
    dig = {0: digk(1, 3), 4: digk(0.1, 3), 8: digk(-1, 2), 12: digk(-0.1, 1), 16: digk(1, -2), 20: digk(0.1, -4), 24: digk(-1, -3), 28: digk(-0.1, 0)}
    eat0 = dict(turns={"body": (0, 0, 9), "abdomen": (0, 0, -6), "neck": (0, 0, 9), "head": (0, 0, 5), "jaw": Z, "tail": (0, 0, 0)}, shift=(0, -0.55 * k, 0),
                feet={"LF": (-0.7, 0), "RF": (-0.7, 0)})

    def var(b, **t):
        c = dict(b)
        c["turns"] = {**b["turns"], **t}
        return c
    eat = {0: eat0, 6: var(eat0, jaw=(0, 0, 16), head=(0, 0, -3)), 12: var(eat0, head=(6, 0, 5)), 18: var(eat0, jaw=(0, 0, 16), head=(6, 5, -3)),
           24: var(eat0, head=(-3, 4, 5)), 30: var(eat0, jaw=(0, 0, 14), head=(-6, -4, -4), neck=(0, -3, 7)), 36: var(eat0, head=(0, -3, 5))}
    st = dict(turns={"body": Z, "abdomen": Z, "neck": Z, "head": Z, "tail": Z, "tail end": Z, "L ear": Z, "R ear": Z})
    idle = {0: st, 20: var(breathe(st), head=(0, 0, -1.5), tail=(0, 2, 1)), 40: var(st, head=(1.5, 2, 0), **{"L ear": (-7, 0, 0)}), 60: var(breathe(st), head=(0, -2, -1), tail=(0, -2, 1), **{"R ear": (7, 0, 0)})}
    sn = lambda y, z, j=0: dict(turns={"body": (0, y * 0.12, 7), "abdomen": (0, 0, -5), "neck": (0, y * 0.5, 9), "head": (y * 0.2, y * 0.5, 1 + z), "nose": (0, 0, j), "tail": (0, -y * 0.3, 0)},  # noqa: E731
                                shift=(-0.2, -0.45 * k, 0), feet={"LF": (-0.5, 0), "RF": (-0.2, 0)})
    sniff = {0: st | {"turns": {**st["turns"], "nose": Z}}, 8: sn(0, 0), 16: sn(12, 3, 8), 22: sn(18, 0, -4), 30: sn(6, 4, 8), 38: sn(-10, 1, -4), 46: sn(-18, 4, 8), 54: sn(-6, 0, 0), 64: st | {"turns": {**st["turns"], "nose": Z}}}
    att = {0: dict(turns={"body": Z, "abdomen": Z, "neck": Z, "head": Z, "jaw": Z, "tail": Z}),
           8: dict(turns={"body": (0, 0, -6), "abdomen": (0, 0, 6), "neck": (0, 0, -14), "head": (0, 0, 4), "jaw": (0, 0, 12), "tail": (0, 0, 12)}, shift=(0.9, -0.3, 0)),
           14: dict(turns={"body": (3, 0, -9), "abdomen": (0, 0, 3), "neck": (0, 4, -10), "head": (8, 0, -6), "jaw": (0, 0, 34), "tail": (0, 0, 20)}, shift=(-1.2, 0.5, 0),
                    feet={"LF": (-1.7, 1.6, -20), "RF": (-1.2, 0.7, -10)}),
           18: dict(turns={"body": (0, 0, 7), "abdomen": (0, 0, -4), "neck": (0, 0, 6), "head": (4, 0, 4), "jaw": Z, "tail": (0, 0, 6)}, shift=(-1.6, -0.3, 0),
                    feet={"LF": (-2.2, 0, 0), "RF": (-1.8, 0, 0)}),
           24: dict(turns={"body": (-3, 0, 6), "abdomen": (0, 0, -4), "neck": (0, -10, 6), "head": (-14, -8, 4), "jaw": (0, 0, 6), "tail": Z}, shift=(-1.2, -0.3, 0),
                    feet={"LF": (-2.0, 0, 0), "RF": (-1.6, 0, 0)}),
           34: dict(turns={"body": Z, "abdomen": Z, "neck": Z, "head": Z, "jaw": Z, "tail": Z})}
    hurt = {0: st, 5: dict(turns={"body": (6, 0, -6), "abdomen": (0, 8, 8), "neck": (0, -14, -12), "head": (0, -8, 6), "tail": (0, 10, 24), "tail end": Z, "L ear": (24, 0, 0), "R ear": (-24, 0, 0)}, shift=(0.5, -0.5, 0)),
            14: dict(turns={"body": (-2, 0, 2), "abdomen": (0, -3, -2), "neck": (0, 4, 4), "head": (0, 2, 2), "tail": (0, -4, 4), "tail end": Z, "L ear": (8, 0, 0), "R ear": (-8, 0, 0)}, shift=(0.1, -0.2, 0)), 22: st}
    limp = {"L front leg": (10, 0, -16), "L front shin": (0, 0, 12), "L front feet": (0, 0, 18), "R front leg": (-14, 0, -30), "R front shin": (0, 0, 20), "R front feet": (0, 0, 24),
            "L back leg": (8, 0, 14), "L back shin": (0, 0, 10), "L back feet": (0, 0, 24), "R back leg": (-14, 0, 24), "R back shin": (0, 0, 6), "R back feet": (0, 0, 22)}
    zero = {n: Z for n in limp}
    allf = ("LF", "RF", "LH", "RH")
    w = 3.25 if kit else 3.75
    side = lambda a, f, hd=0: dict(turns={"body": (a, 0, -6 * f), "abdomen": (0, 0, -3 * f), "rump": (0, 0, -4 * f), "neck": (0, -8 * f, 8 * f), "head": (0, hd, 6 * f), "jaw": (0, 0, 8 * f), "tail": (0, -14 * f, 10 * f),  # noqa: E731
                                          **{n: tuple(v * f for v in r) for n, r in limp.items()}}, shift=(0, (w - 5.0 + 0.1) * f, -1.2 * f), free=allf, rest=True)
    die = {0: dict(turns={**{n: Z for n in ("body", "abdomen", "rump", "neck", "head", "jaw", "tail")}, **zero}, free=allf),
           8: dict(turns={"body": (10, 0, 8), "abdomen": (0, 0, -6), "rump": Z, "neck": (0, 8, 14), "head": (0, 0, 6), "jaw": (0, 0, 16), "tail": (0, 0, 6), **{n: tuple(v * 0.2 for v in r) for n, r in limp.items()},
                          "L front leg": (4, 0, 24), "R front leg": (-4, 0, 30), "L front shin": (0, 0, -34), "R front shin": (0, 0, -40)}, shift=(0, -0.9, 0), free=allf, rest=True),
           16: side(48, 0.6), 23: side(88, 1.0), 26: side(82, 0.96, -3), 30: side(86, 1.0)}
    return [dict(code="idle", frames=80, keys=idle), dict(code="sniff", frames=65, keys=sniff, end="Stop"), dict(code="eat", frames=42, keys=eat),
            dict(code="dig", frames=32, keys=dig), dict(code="attack", frames=35, keys=att, stop="PlayTillEnd", end="Stop"),
            dict(code="hurt", frames=23, keys=hurt, stop="PlayTillEnd", end="Stop"), dict(code="death", frames=31, keys=die, stop="PlayTillEnd", end="Hold"),
            dict(code="sit", frames=60, keys={0: sit, 30: breathe(sit)}), dict(code="lie", frames=60, keys={0: lie, 30: breathe(lie)}),
            dict(code="sleep", frames=80, keys={0: slp, 40: breathe(slp, 1.4, 0.12)})]


def animations(rig, kit=False):
    po = Poser(rig)
    S = dict(BADGER, poses=badger_poses(kit))
    out = [walk(po, S), run(po, S)] + simple(po, S)
    report(rig, out)
    return out


def report(rig, anims, frames=6):
    """The lowest corner of every animation's poses (planes left out): below about -0.4 a part is in the ground."""
    import make_pinniped_preview as pp
    for a in anims:
        lo = (9, "")
        for f in sorted({k["frame"] for k in a["keyframes"]}):
            for n, c in rig.corners(pp.pose_at(a, f)).items():
                if min(rig.parts[n]["size"]) > 0 and "claw" not in n:
                    lo = min(lo, (round(float(c[:, 1].min()), 2), n + f"@{f}"))
        print("  ", a["code"], "lowest", lo)


# ---------------------------------------------------------------- ringtail

RINGTAIL = {
    "walk": dict(frames=26, stride=1.5, lift=0.8, duty=0.6, roll=2.0, yaw=3.0, nod=2.0, bob=0.10),
    "run": dict(frames=16, stride=2.0, lift=1.0, flex=15, pitch=7, bob=0.6, low=0.1, tail={"tail": 9, "tail 2": 9, "tail 3": 9, "tail 4": 10}),
    "tailwag": {"tail": (4, 2, 0.05), "tail 2": (6, 2, 0.15), "tail 3": (8, 2, 0.25), "tail 4": (9, 3, 0.35)},
}
T4 = ("tail", "tail 2", "tail 3", "tail 4")


def _tail(*v):
    return {n: (0, *r) for n, r in zip(T4, v)}


def ringtail_poses(kit):
    k = 0.8 if kit else 1.0
    Z = (0, 0, 0)
    names = ("body", "abdomen", "neck", "head", "jaw", "L ear", "R ear") + T4
    st = dict(turns={n: Z for n in names})

    def var(b, **t):
        c = dict(b)
        c["turns"] = {**b["turns"], **{a.replace("_", " "): v for a, v in t.items()}}
        return c
    idle = {0: st, 14: var(breathe(st, 0.8, 0.06), head=(0, 6, -2), **{"tail 3": (0, 5, 2), "tail 4": (0, 9, 4)}),
            30: var(st, head=(0, 8, 0), **{"L ear": (0, -14, 0), "tail 3": (0, 2, 0), "tail 4": (0, 4, 0)}),
            46: var(breathe(st, 0.8, 0.06), head=(3, -5, -2), **{"R ear": (0, 14, 0), "tail 3": (0, -5, 2), "tail 4": (0, -9, 4)}),
            62: var(st, head=(0, -6, 0), **{"tail 4": (0, -4, 0)})}
    sit = dict(turns={"body": (0, 0, -20), "abdomen": (0, 0, -8), "neck": (0, 0, 6), "head": (0, 0, 13), **_tail((14, 40), (30, -2), (34, -14), (30, -16))},
               shift=(1.2 * k, 0.4, 0), feet={"LF": (1.0 * k, 0), "RF": (1.0 * k, 0), "LH": (-0.9 * k, 0), "RH": (-0.9 * k, 0)}, rest=True)
    stand = dict(turns={"body": (0, 0, -68), "abdomen": (0, 0, 8), "neck": (0, 0, 34), "head": (0, 0, 30), **_tail((0, 78), (0, -6), (0, -14), (0, -12)),
                        "L front leg": (0, 0, 30), "R front leg": (0, 0, 24), "L front shin": (0, 0, -50), "R front shin": (0, 0, -40), "L front feet": (0, 0, 40), "R front feet": (0, 0, 40)},
                 shift=(2.4 * k, 1.6 * k, 0), feet={"LH": (-0.2, 0), "RH": (0.2, 0)}, free=("LF", "RF"))
    lie = dict(turns={"body": (0, 0, -8), "abdomen": (0, 0, 8), "neck": (0, 0, 6), "head": (0, 0, 0), **_tail((8, -8), (14, 20), (16, -14), (16, -16))},
               shift=(0, -2.2 * k, 0), feet={"LF": (-1.4 * k, 0), "RF": (-1.4 * k, 0), "LH": (-1.0 * k, 0), "RH": (-1.0 * k, 0)}, rest=True)
    slp = dict(turns={"body": (0, 14, -8), "abdomen": (0, 42, 6), "neck": (0, 40, 16), "head": (12, 34, 10), "L ear": (14, 0, 0), "R ear": (-14, 0, 0), **_tail((46, -6), (46, 20), (44, -14), (40, -16))},
               shift=(0, -2.3 * k, 0), feet={"LF": (-0.8 * k, 0), "RF": (-0.8 * k, 0), "LH": (-1.2 * k, 0), "RH": (-1.2 * k, 0)}, rest=True)
    low = {"body": (0, 0, 14), "abdomen": (0, 0, -9)}
    eat0 = dict(turns={**low, "neck": (0, 0, 27), "head": (0, 0, 2), "jaw": Z, **_tail((0, 6), (0, 4), (0, 0), (0, 0))}, shift=(-0.2, -1.15 * k, 0), feet={"LF": (-0.8, 0), "RF": (-0.6, 0)})
    eat = {0: eat0, 5: var(eat0, jaw=(0, 0, 18), head=(0, 0, -3)), 10: var(eat0, head=(6, 0, 2)), 15: var(eat0, jaw=(0, 0, 18), head=(5, 4, -3)),
           20: var(eat0, head=(-4, 3, 2)), 26: var(eat0, jaw=(0, 0, 14), head=(-5, -4, -4), tail_4=(0, 8, 0)), 32: var(eat0, head=(0, -2, 2), tail_4=(0, -4, 0))}

    def sn(y, z):
        return dict(turns={**low, "neck": (0, y * 0.5, 25), "head": (y * 0.2, y * 0.6, 1 + z), **_tail((-y * 0.2, 8), (-y * 0.3, 4), (-y * 0.4, 0), (-y * 0.5, 0))},
                    shift=(-0.2, -0.8 * k, 0), feet={"LF": (-0.6, 0), "RF": (-0.3, 0)})
    sniff = {0: st, 7: sn(0, 0), 13: sn(14, 4), 19: sn(20, 0), 26: sn(8, 4), 33: sn(-10, 0), 40: sn(-20, 4), 47: sn(-8, 0), 54: st}
    base = {n: Z for n in names}
    att = {0: dict(turns=base), 7: dict(turns={**base, "body": (0, 0, 6), "abdomen": (0, 0, -16), "neck": (0, 0, 4), "tail": (0, 0, 26), "L ear": (22, 0, -10), "R ear": (-22, 0, -10)}, shift=(1.0, -0.5, 0)),
           12: dict(turns={**base, "body": (0, 0, -10), "abdomen": (0, 0, 10), "neck": (0, 0, 4), "head": (6, 0, -8), "jaw": (0, 0, 34), "tail": (0, 0, 40), "L ear": (22, 0, -10), "R ear": (-22, 0, -10)}, shift=(-1.6, 0.9, 0),
                    feet={"LF": (-2.4, 1.8, -20), "RF": (-1.8, 1.3, -14)}),
           16: dict(turns={**base, "body": (0, 0, 8), "abdomen": (0, 0, -4), "neck": (0, 0, 14), "head": (4, 0, 4), "tail": (0, 0, 20)}, shift=(-1.8, -0.4, 0), feet={"LF": (-2.2, 0), "RF": (-1.8, 0)}),
           21: dict(turns={**base, "body": (0, 0, 6), "neck": (0, -14, 10), "head": (-12, -10, 2), "jaw": (0, 0, 6), "tail": (0, 0, 10)}, shift=(-1.2, -0.3, 0), feet={"LF": (-1.8, 0), "RF": (-1.4, 0)}),
           29: dict(turns=base)}
    hurt = {0: st, 5: var(st, body=(6, 0, -8), abdomen=(0, 10, 12), neck=(0, -16, -10), head=(0, -10, 8), tail=(0, 14, 30), **{"tail 2": (0, 10, 10), "L ear": (26, 0, 0), "R ear": (-26, 0, 0)}) | {"shift": (0.5, -0.4, 0)},
            13: var(st, body=(-2, 0, 2), abdomen=(0, -3, -3), neck=(0, 4, 4), tail=(0, -5, 6), **{"L ear": (8, 0, 0), "R ear": (-8, 0, 0)}) | {"shift": (0.1, -0.15, 0)}, 21: st}
    limp = {"L front leg": (8, 0, -20), "L front shin": (0, 0, 14), "L front feet": (0, 0, 24), "R front leg": (-16, 0, -34), "R front shin": (0, 0, 22), "R front feet": (0, 0, 28),
            "L back leg": (6, 0, 16), "L back shin": (0, 0, 12), "L back feet": (0, 0, 26), "R back leg": (-16, 0, 28), "R back shin": (0, 0, 6), "R back feet": (0, 0, 26)}
    free = ("LF", "RF", "LH", "RH")

    def fall(a, f, hd=0):
        return dict(turns={**base, "body": (a, 0, -5 * f), "abdomen": (0, 0, -4 * f), "neck": (0, -10 * f, 10 * f), "head": (0, hd - 6 * f, 8 * f), "jaw": (0, 0, 10 * f),
                           **{n: (0, r[0] * f, r[1] * f) for n, r in zip(T4, ((-10, 22), (-6, 14), (-2, -2), (0, -14)))}, **{n: tuple(v * f for v in r) for n, r in limp.items()}},
                    shift=(0, -2.2 * f, -0.9 * f), free=free, rest=True)
    die = {0: dict(turns={**base, **{n: Z for n in limp}}, free=free),
           7: dict(turns={**base, "body": (12, 0, 12), "abdomen": (0, 0, -8), "neck": (0, 8, 18), "head": (0, 0, 4), "jaw": (0, 0, 18), "tail": (0, 0, 12), **{n: tuple(v * 0.2 for v in r) for n, r in limp.items()},
                          "L front leg": (4, 0, 28), "R front leg": (-4, 0, 34), "L front shin": (0, 0, -40), "R front shin": (0, 0, -46)}, shift=(0, -0.9, 0), free=free, rest=True),
           14: fall(48, 0.6), 20: fall(88, 1.0), 23: fall(82, 0.95, -3), 27: fall(86, 1.0)}
    look = {0: stand, 16: var(breathe(stand), head=(0, 24, 28)), 32: var(stand, head=(4, 30, 30), **{"L ear": (0, -12, 0)}), 52: var(breathe(stand), head=(0, -22, 28)), 66: var(stand, head=(-4, -26, 30), **{"R ear": (0, 12, 0)})}
    return [dict(code="idle", frames=80, keys=idle), dict(code="sniff", frames=55, keys=sniff, end="Stop"), dict(code="eat", frames=38, keys=eat),
            dict(code="attack", frames=30, keys=att, stop="PlayTillEnd", end="Stop"), dict(code="hurt", frames=22, keys=hurt, stop="PlayTillEnd", end="Stop"),
            dict(code="death", frames=28, keys=die, stop="PlayTillEnd", end="Hold"), dict(code="sit", frames=60, keys={0: sit, 30: breathe(sit)}),
            dict(code="stand", frames=84, keys=look), dict(code="lie", frames=60, keys={0: lie, 30: breathe(lie)}),
            dict(code="sleep", frames=70, keys={0: slp, 35: breathe(slp, 1.4, 0.10)})]


def ringtail_animations(rig, kit=False):
    po = Poser(rig)
    S = dict(RINGTAIL, poses=ringtail_poses(kit))
    out = [walk(po, S), run(po, S)] + simple(po, S)
    report(rig, out)
    return out
