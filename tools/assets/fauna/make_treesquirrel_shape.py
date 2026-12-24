"""Shapes and animations of the tree squirrels (make_treesquirrel.py; docs/reviews/graphics/treesquirrel-f2.md).

One parametric body: squirrel(P) builds it from a table of sizes, joints and angles, so the flying squirrel (or a red squirrel) can
reuse it with its own table: DOUGLAS for the adult, KIT for the young. The rest pose is the squirrel's own: hunched on its haunches,
tail in an S up the back, forepaws at the mouth. Every animation is written as where the trunk leans and where the feet stand; the
limb solver of make_treesquirrel_lib.py turns that into joint angles, so feet do not slide or sink.

Model axes: the head looks to -x, y up, z across; the animal stands on y = 0 round x = z = 8.
"""
import copy
import math

from make_treesquirrel_lib import Anim, Rig

# sizes (x, y, z) in units, angles in degrees. world_* angles are the box's lean in the side plane: + lowers the head end.
DOUGLAS = dict(
    scale=1.0, lie=2.9,
    hips=dict(size=(5.0, 5.0, 4.5), at=(10.4, 3.3), world=-66),
    chest=dict(size=(4.5, 4.0, 4.0), joint=(0.9, 2.7), at=(3.6, 2.0), world=-46),
    neck=dict(size=(2.5, 3.0, 2.5), joint=(0.8, 2.3), at=(1.9, 1.5), world=-30),
    head=dict(size=(3.0, 3.0, 3.0), joint=(0.7, 1.9), at=(2.8, 1.2), world=6),
    muzzle=dict(size=(1.5, 1.5, 2.0), joint=(0.2, 0.9), at=(1.1, 0.7), rot=10),
    nose=dict(size=(0.5, 0.5, 1.0), joint=(0.1, 1.2), at=(0.25, 0.25)),
    ear=dict(size=(0.5, 1.5, 1.0), joint=(2.2, 2.7, 2.45), rot=(16, 35, -8), tuft=1.0),
    tail=dict(joint=(4.6, 3.7), world=(58, 96, 112, 48),
              core=((2.5, 1.5, 1.5), (3.5, 1.5, 2.0), (3.5, 1.5, 1.9), (3.0, 1.5, 2.0)),
              fur=((2.5, 3.0), (3.5, 4.0), (4.0, 5.0), (3.5, 4.5)), over=(0.5, 0.5, 0.5, 1.0)),
    hind=dict(hip=(2.7, 2.4, 4.0), thigh=((4.0, 4.0, 1.5), (2.4, 2.9), (1.3, 0.9)), shin=((1.5, 2.5, 1.0), (0.75, 2.1), (0.75, 0.3)),
              foot=((3.0, 0.5, 1.0), (2.6, 0.4)), ankle=(9.4, 0.42, 1.95), pole=(-1, 0.6), toe=6),
    fore=dict(hip=(1.6, 1.4, 4.0), thigh=((1.5, 3.0, 1.0), (0.75, 2.4), (0.75, 0.5)), shin=((1.0, 3.0, 1.0), (0.5, 2.6), (0.5, 0.3)),
              foot=((1.0, 1.0, 1.0), (0.75, 0.5)), ankle=(5.6, 5.3, 1.05), pole=(0.4, -1), pitch=-8),
)


def merged(base, **over):
    p = copy.deepcopy(base)
    for k, v in over.items():
        p[k] = {**p.get(k, {}), **v} if isinstance(v, dict) else v
    return p


# a young one just out of the nest: a big round head on a small body, a short fine face with a large eye (a box of its own), one-texel
# tufts, the adult's tail at 0.7 of its length and 0.8 of its width
KIT = merged(DOUGLAS, scale=0.82, lie=2.55,
             hips=dict(size=(4.0, 4.0, 4.0), at=(10.0, 2.65), world=-58),
             chest=dict(size=(3.5, 3.5, 3.5), joint=(0.7, 2.1), at=(2.8, 1.75), world=-36),
             neck=dict(size=(2.0, 2.5, 2.5), joint=(0.6, 1.9), at=(1.5, 1.2), world=-22),
             head=dict(joint=(0.6, 1.5), at=(2.8, 1.1), world=6),
             snout=dict(size=(1.0, 1.5, 2.0), joint=(0.2, 0.9), at=(0.6, 0.7), rot=8),
             muzzle=dict(size=(1.0, 1.0, 1.5), joint=(0.2, 0.6), at=(0.75, 0.45), rot=4), nose=dict(size=(0.5, 0.5, 0.5), joint=(0.1, 0.8)),
             eye=dict(size=(1.0, 1.0, 0.3), at=(0.5, 1.0), out=0.12),
             ear=dict(size=(0.5, 1.0, 1.0), tuft=0.5),
             tail=dict(joint=(3.6, 2.9), core=((2.0, 1.0, 1.0), (2.5, 1.0, 1.5), (2.5, 1.0, 1.4), (2.0, 1.0, 1.5)),
                       fur=((2.0, 2.5), (3.0, 3.0), (3.0, 4.0), (3.0, 3.5)), over=(0.5, 0.5, 0.5, 1.0)),
             hind=dict(hip=(2.1, 1.9, 3.55), thigh=((3.0, 3.5, 1.5), (1.9, 2.6), (1.0, 0.8)), shin=((1.0, 2.0, 1.0), (0.5, 1.7), (0.5, 0.3)),
                       foot=((2.5, 0.5, 1.0), (2.1, 0.4)), ankle=(9.0, 0.42, 1.65)),
             fore=dict(hip=(1.3, 1.2, 3.2), thigh=((1.0, 2.5, 1.0), (0.5, 2.0), (0.5, 0.4)), shin=((1.0, 2.5, 1.0), (0.5, 2.1), (0.5, 0.3)),
                       ankle=(5.4, 3.9, 0.75)))


def squirrel(P):
    m = Rig()
    q = lambda b, n: ((b[n][0][0], b[n][0][1], b[n][0][2]), (*b[n][1], b[n][0][2] / 2), (*b[n][2], b[n][0][2] / 2) if len(b[n]) > 2 else None)
    h = P["hips"]
    m.box("Hips", None, (*h["at"], 8.0), h["size"], [v / 2 for v in h["size"]], (0, 0, h["world"]), "hips")
    prev, pw, ps = "Hips", h["world"], h["size"]
    for name, part in (("Chest", "chest"), ("Neck", "neck"), ("Head", "head")):
        c = P[name.lower()]
        m.box(name, prev, (*c["joint"], ps[2] / 2), c["size"], (*c["at"], c["size"][2] / 2), (0, 0, c["world"] - pw), part)
        prev, pw, ps = name, c["world"], c["size"]
    z = ps[2] / 2
    c, on = P["muzzle"], "Head"
    if "snout" in P:                                                      # the face in two steps
        w = P["snout"]
        m.box("Snout", "Head", (*w["joint"], z), w["size"], (*w["at"], w["size"][2] / 2), (0, 0, w["rot"]), "snout")
        on, z = "Snout", w["size"][2] / 2
    m.box("Muzzle", on, (*c["joint"], z), c["size"], (*c["at"], c["size"][2] / 2), (0, 0, c["rot"]), "muzzle")
    n = P["nose"]
    m.box("Nose", "Muzzle", (*n["joint"], c["size"][2] / 2), n["size"], (*n["at"], n["size"][2] / 2), (0, 0, 0), "nose")
    e, z = P["ear"], ps[2] / 2
    for s, t in ((1, "L"), (-1, "R")):
        if "eye" in P:
            y = P["eye"]
            m.box(t + "Eye", "Head", (*y["at"], ps[2] + y["out"] - y["size"][2] if s > 0 else -y["out"]), y["size"], (0, 0, 0), (0, 0, 0), "eye", side=s)
        ez = z + s * (e["joint"][2] - z)
        m.box(t + "Ear", "Head", (*e["joint"][:2], ez), e["size"], (0.25, 0.25, e["size"][2] / 2), (e["rot"][0] * s, e["rot"][1] * s, e["rot"][2]), "ear", side=s)
        if e["tuft"]:
            m.box(t + "Tuft", t + "Ear", (0.25, e["size"][1], e["size"][2] / 2), (0, e["tuft"], e["size"][2]), (0, 0, e["size"][2] / 2), (0, 0, 0), "tuft",
                  faces=("west",), side=s)
    # tail: tilted, widening boxes, each with a fur plane across (seen from behind) and one along it (seen from the side)
    t = P["tail"]
    prev, pw = "Hips", h["world"]
    joint = (*t["joint"], h["size"][2] / 2)
    for i, ((l, d, w), (fy, fz), w_, ov) in enumerate(zip(t["core"], t["fur"], t["world"], t["over"])):
        nm = f"Tail{i + 1}"
        m.box(nm, prev, joint, (l, d, w), (0.4, d / 2, w / 2), (0, 0, w_ - pw), "tail", seg=i)
        fl = l + ov
        # the planes of neighbouring segments overlap at the joint: each lies on its own level, or they flicker through each other
        dy, dz = ((0.15, -0.3), (-0.15, 0.2), (0.15, -0.1), (-0.15, 0.35))[i]
        m.box(nm + "FurAcross", nm, (0, d / 2 + dy, w / 2), (fl, 0, fz), (0, 0, fz / 2), (0, 0, 0), "tailfur", faces=("up",), seg=i)
        m.box(nm + "FurAlong", nm, (0, d / 2, w / 2 + dz), (fl, fy, 0), (0, fy / 2, 0), (0, 0, 0), "tailfur", faces=("south",), seg=i)
        prev, pw, joint = nm, w_, (l - 0.4, d / 2, w / 2)
    for key, parent, part in (("hind", "Hips", "hind"), ("fore", "Chest", "fore")):
        L = P[key]
        zc = P["hips" if key == "hind" else "chest"]["size"][2] / 2
        for s, tg in ((1, "L"), (-1, "R")):
            m.limb(tg + key.capitalize(), parent, (*L["hip"][:2], zc + s * (L["hip"][2] - zc)), q(L, "thigh"), q(L, "shin"), q(L, "foot"),
                   (L["ankle"][0], L["ankle"][1], 8 + s * L["ankle"][2]), L.get("pitch", 0), L["pole"], s, part, toe=L.get("toe", 0))
    return m


class Stage:
    """Writes poses in the terms one sees: where the hips are, how each part of the spine leans, where each foot stands."""
    def __init__(self, m, P):
        self.m, self.P = m, P
        self.hx, self.hy = P["hips"]["at"]

    def pose(self, hips=None, chest=None, neck=None, head=None, tail=None, feet=None, yaw=None, ears=0, roll=None):
        """hips (x, y, lean); chest, neck, head: lean in the side plane; tail: the four segments' directions (0 = straight back, 90 = up);
        feet {tag: (x, y, pitch)}: where the ankle is; yaw {part: degrees} turns a part sideways; roll (degrees, y): the whole animal
        tipped on its side. What is left out stays as in the rest pose."""
        P, out = self.P, {}
        lean0 = {"Hips": P["hips"]["world"], "Chest": P["chest"]["world"], "Neck": P["neck"]["world"], "Head": P["head"]["world"]}
        hips = hips or (self.hx, self.hy, lean0["Hips"])
        lean = {"Hips": hips[2], "Chest": chest, "Neck": neck, "Head": head}
        lean = {k: lean0[k] if v is None else v for k, v in lean.items()}
        prev = None
        for k in ("Hips", "Chest", "Neck", "Head"):
            out[k] = dict(rz=(lean[k] - (lean[prev] if prev else 0)) - (lean0[k] - (lean0[prev] if prev else 0)))
            prev = k
        t0 = P["tail"]["world"]
        t = tail or t0
        for i in range(4):
            a, a0 = (t[i - 1], t0[i - 1]) if i else (lean["Hips"], lean0["Hips"])
            out[f"Tail{i + 1}"] = dict(rz=(t[i] - a) - (t0[i] - a0))
        for k, v in (yaw or {}).items():
            out.setdefault(k, {})["ry"] = v
        if ears:
            out["LEar"], out["REar"] = dict(rz=ears), dict(rz=ears)
        w = -hips[2] * math.pi / 180                                       # an offset moves the box along its own turned axes
        dx, dy = hips[0] - self.hx, hips[1] - self.hy
        out["Hips"].update(ox=dx * math.cos(w) - dy * math.sin(w), oy=dx * math.sin(w) + dy * math.cos(w))
        mv = {}
        for L in self.m.limbs:
            f = (feet or {}).get(L["tag"]) or (feet or {}).get(L["tag"][1:])
            if f:
                mv[L["tag"]] = (f[0] - L["ankle"][0], f[1] - L["ankle"][1], (f[3] if len(f) > 3 else 0) * (1 if L["tag"][0] == "L" else -1), f[2] - L["pitch"])
        out = self.m.plant(out, mv)
        if roll:                                                           # tip the finished pose over: turn about x, then lift
            a, y = roll
            out["Hips"]["rx"] = a
            c, s = math.cos(a * math.pi / 180), math.sin(a * math.pi / 180)
            # wanted: hips origin at height y; the offset is in the turned frame Rx Rz: undo x first, then z
            ddx, ddy, ddz = dx, (y - self.hy) * c, -(y - self.hy) * s
            out["Hips"].update(ox=ddx * math.cos(w) - ddy * math.sin(w), oy=ddx * math.sin(w) + ddy * math.cos(w), oz=ddz)
        return out


    def mouth(self, head, spine, drop=0.0):
        """Where the forepaws are when they hold something to the lips in a pose."""
        R, t = self.m.world("Muzzle", self.pose(**spine, head=head))
        s = self.P["muzzle"]["size"]
        p = R @ [0.35, -0.45 - drop, s[2] / 2] + t
        w = self.P["fore"]["foot"][1][0]
        return (p[0] + w, p[1], self.P["fore"]["pitch"])


def anims(m, P, baby=False):
    S = Stage(m, P)
    k = P["scale"]                                                         # leg-length units of the table: 1 for the adult
    H, C, N, D = (P[n]["world"] for n in ("hips", "chest", "neck", "head"))
    T = P["tail"]["world"]
    hx, hy = S.hx, S.hy
    fx, fy = P["fore"]["ankle"][:2]
    ground = P["hind"]["ankle"][1]
    A = []
    tl = lambda *d: tuple(a + b for a, b in zip(T, d))

    # idle: hunched, nibbling, the tail flicking in its S
    a = Anim("idle", 60)
    a.key(0, S.pose())
    a.key(6, S.pose(head=D + 5, feet={"Fore": (fx + 0.1, fy - 0.25, -6)}))
    a.key(12, S.pose(chest=C - 1.5, head=D, tail=tl(0, 1, 4, 8)))
    a.key(18, S.pose(chest=C - 1.5, head=D + 5, tail=tl(0, 2, 8, 16), feet={"Fore": (fx + 0.1, fy - 0.25, -6)}))
    a.key(22, S.pose(chest=C - 1.5, head=D, tail=tl(0, -1, -6, -18)))
    a.key(28, S.pose(chest=C - 1, head=D + 2, tail=tl(0, 1, 5, 12)))
    a.key(36, S.pose(chest=C, head=D - 3, yaw={"Head": 9}))
    a.key(48, S.pose(chest=C - 1, head=D - 3, yaw={"Head": 9}, tail=tl(0, 1, 2, 4)))
    A.append(a)

    # eat: sits up on its haunches, forepaws to the mouth, quick bites
    a = Anim("eat", 60)
    up = dict(hips=(hx + 0.35 * k, hy + 0.25 * k, H - 7), chest=C - 13, neck=N - 8)
    for f, dh, t in ((0, 0, 0), (5, 7, 1), (10, 0, 2), (15, 7, 3), (20, 0, 2), (25, 7, 0), (30, -4, -3), (42, -4, -1), (47, 7, 2), (53, 0, 1)):
        a.key(f, S.pose(**up, head=D + dh, tail=tl(2, 3 + t * 0.5, 2 + t * 2, t * 5), feet={"Fore": S.mouth(D + dh, up, drop=0.25 if dh < 0 else 0)}))
    A.append(a)

    # alert: bolt upright, paws on the chest, tail jerking (the scold)
    a = Anim("alert", 40)
    st = dict(hips=(hx + 0.5 * k, hy + 0.75 * k, H - 12), chest=C - 28, neck=N - 30)
    paw = {"Fore": (fx + 2.1 * k, fy + 1.4 * k, 55)}
    for f, hd, yw, t in ((0, -4, 0, (0, 0, 0, 0)), (4, -6, 0, (4, 10, 22, 34)), (8, -4, 0, (0, -3, -8, -14)), (12, -6, 12, (4, 10, 22, 34)), (16, -4, 16, (0, 0, 0, 0)), (30, -4, 16, (0, 1, 2, 3))):
        a.key(f, S.pose(**st, head=D + hd, yaw={"Head": yw}, tail=tl(*t), feet=paw))
    A.append(a)

    # on all fours
    g = ground
    four = lambda x=0, y=0, lean=0: (hx + (0.3 + x) * k, hy + (0.75 + y) * k, -20 + lean)
    A.append(sniff_(S, k, four, g, hx, D, "sniff"))
    A.append(sniff_(S, k, four, g, hx, D, "dig", dig=True))

    # walk: short hops. Hind feet land behind the forepaws, push, the forepaws reach, the back closes again
    hop = lambda code, frames, keys: _hop(S, code, frames, keys, k, hx, hy, g)
    #            frame  hips x   y    lean chest neck head  tail                 hind toe x  y  pitch  fore tip x  y  pitch
    A.append(hop("walk", 18, [
        (0, 0.2, 0.55, -26, 0, -44, 6, (34, 56, 12, -40), (-3.4, 0, 0), (-5.2, 0, 0)),
        (4, 0.0, 0.95, -32, -18, -52, 4, (26, 50, 18, -26), (-2.2, 0, 12), (-6.0, 0.9, 30)),
        (8, -0.2, 1.1, -20, -10, -48, 6, (20, 42, 16, -20), (-0.9, 0, 42), (-6.9, 0.5, 10)),
        (11, 0.0, 0.95, -10, 2, -40, 6, (24, 44, 8, -32), (0.4, 0.3, 42), (-6.9, 0, 0)),
        (15, 0.1, 0.75, -14, 8, -38, 6, (32, 52, 8, -44), (-2.2, 0.8, 14), (-5.9, 0, 0))]))
    # run: long bounds, the body opening and closing, the tail streaming behind in a wave
    A.append(hop("run", 16, [
        (0, 0.4, 0.75, -34, 16, -18, 4, (8, 26, 12, -14), (-4.6, 0, 0), (-4.9, 0.5, 40)),
        (4, -0.2, 1.35, -28, -12, -28, 4, (-8, 14, 22, 6), (-2.6, 0, 18), (-6.4, 1.9, 35)),
        (7, -0.6, 1.95, -10, -6, -20, 6, (-14, -2, 14, 22), (-0.4, 0, 55), (-7.6, 1.6, 10)),
        (10, -0.4, 1.65, 4, 6, -14, 6, (-4, -6, 0, 14), (2.3, 0.5, 48), (-7.9, 0, 0)),
        (13, 0.2, 1.3, -4, 20, -10, 4, (10, 10, -2, -6), (-2.6, 1.3, 20), (-6.2, 0, 0))]))

    # sleep: a ball, the chin on the paws, the tail wrapped over the back to the nose
    a = Anim("sleep", 60)
    ball = dict(hips=(hx - 0.2 * k, hy + 0.05 * k, -14), neck=32, head=32, feet={"Fore": (hx - 5.0 * k, g, 0), "Hind": (hx - 0.4 * k, g, 0)})
    a.key(0, S.pose(**ball, chest=12, tail=(80, 140, 176, 200)))
    a.key(30, S.pose(**ball, chest=9, tail=(80, 138, 174, 199)))
    A.append(a)

    # hurt: a flinch added to whatever it is doing
    a = Anim("hurt", 25)
    zero = {n: {} for n in ("Hips", "Chest", "Neck", "Head", "Tail1", "Tail2", "Tail3")}
    a.key(0, zero)
    a.key(8, dict(Hips=dict(rx=5, rz=2, oy=0.15 * k), Chest=dict(rz=12, ry=8), Neck=dict(rz=10), Head=dict(rz=14, ry=-10), Tail1=dict(rz=-14), Tail2=dict(rz=-18), Tail3=dict(rz=-16)))
    a.key(18, dict(zero, Chest=dict(rz=3), Head=dict(rz=3)))
    A.append(a)

    # death: tips over on its side, limbs loose, the tail flat behind
    a = Anim("death", 30, end="Hold", stopped="PlayTillEnd")
    lie = P["lie"]
    limp = dict(hips=(hx, hy, -14), chest=-4, neck=2, head=16, tail=(-4, 8, 14, 6), feet={"Fore": (hx - 4.4 * k, hy - 3.4 * k, 60), "Hind": (hx + 0.8 * k, hy - 3.6 * k, 50)})
    a.key(0, S.pose())
    a.key(9, S.pose(hips=(hx, hy + 0.5 * k, -48), chest=-26, neck=-10, head=20, tail=(40, 70, 60, 20), roll=(28, hy + 1.1 * k)))
    a.key(18, S.pose(**limp, roll=(94, lie + 0.4 * k)))
    a.key(23, S.pose(**limp, roll=(84, lie + 0.25 * k)))
    a.key(29, S.pose(**limp, roll=(88, lie)))
    A.append(a)
    return A


def sniff_(S, k, four, g, hx, D, code, dig=False):
    """On all fours, nose to the ground; dig: the forepaws bury or uncover a cone."""
    a = Anim(code, 48)
    hind = (hx + 0.2 * k, g, 0)
    fr = hx - 4.4 * k
    if not dig:
        for f, hd, dn, t in ((0, 22, 0, 0), (6, 30, 3, 4), (12, 22, 0, 8), (18, 30, 3, 2), (26, 8, -14, -6), (36, 8, -14, 4), (42, 24, 0, 2)):
            a.key(f, S.pose(hips=four(0, 0.35, 8), chest=24 + dn * 0.5, neck=42 + dn * 1.6, head=hd + 8, tail=(38, 74 + t, 62 + t, 8 + 2 * t), feet={"Hind": hind, "Fore": (fr, g, 0)}))
        return a
    for i, f in enumerate(range(0, 48, 6)):
        l, r = ((0.9, 0.8), (-0.7, 0)) if i % 2 else ((-0.7, 0), (0.9, 0.8))
        a.key(f, S.pose(hips=four(0, 0.35, 8), chest=24, neck=40, head=36 if i % 4 < 3 else 28, tail=(38, 74 + 3 * (i % 2), 62, 8 + 6 * (i % 3)),
                        feet={"Hind": hind, "LFore": (fr + l[0] * k, g + l[1] * k * 0.6, 25 * l[1]), "RFore": (fr + r[0] * k, g + r[1] * k * 0.6, 25 * r[1])}))
    return a


def _hop(S, code, frames, keys, k, hx, hy, g):
    """Feet are given by the toe (hind) or finger tip (fore), so a foot that pushes off rolls over its toes and never sinks."""
    a = Anim(code, frames)

    def on(t, dx, reach):
        p = t[2] * math.pi / 180
        return (hx + (t[0] + dx) * k + reach * math.cos(p), g + t[1] * k + reach * math.sin(p), t[2])
    hl, fl = (S.P[n]["foot"][1][0] for n in ("hind", "fore"))
    for f, x, y, lean, ch, nk, hd, tail, h, p in keys:
        a.key(f, S.pose(hips=(hx + x * k, hy + y * k, lean), chest=ch, neck=nk, head=hd, tail=tail, ears=-14 if code == "run" else 0,
                        feet={"LHind": on(h, 0.15, hl), "RHind": on(h, -0.15, hl), "LFore": on(p, 0.25, fl), "RFore": on(p, -0.25, fl)}))
    return a
