"""The parametric equid rig: our own horse shape and our own keyframes (docs/reviews/graphics/equids-r2.md, "Fix plan").

The elk-derived shapes (make_equid_shape.py) bent vanilla's elk toward a horse for 14 batches; the elk's deer gaits, its broken
graze on our rest pose and the narrow elk boxes stayed. This rig is built in world space from one parameter set per species
(HORSE now; the burro moves here once the horse is accepted), with keyframes written for a horse.

Layout: voxels, front -x, y up, z across (L is +z), centred on x = z = 0 and moved to the game's (8, 0, 8) at the end.
Each part: name, parent, world centre, size, world rotationZ (the game's sign: negative lifts the front end), world pivot;
place() turns that into the game's parent-relative from/to/rotationOrigin with local rotations.

Vanilla's elk tack (saddle, blanket, bridle, bags, lantern, pots, weapons) hangs by stepParentName on Chest, Hump,
Midsection, Rear and Head, offset from those elements' `from` corners, and the rideable slots name the elk's storage elements'
attachment points (MidAP, HeadAP ...). So those five names are faceless frame elements here, posed so that each sits against
our body as the elk's sits against the elk's (mapped by landmarks: the withers and the back for the trunk, the poll and the
face line for the head), and they carry the elk's storage elements and attachment points (Rider, Rider2 ...) unchanged. Our
visible boxes have their own names (BodyRear, Barrel, BodyChest, Skull); make_equid.ROLE maps them for the coat
painter. The tack is narrower than a real horse's barrel: the body stays within the elk's straps (about +-4.3) at the girth
and under the saddle and bags, and the barrel's spring of rib bulges below them.
"""
import copy
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from vsjson import load  # noqa: E402
import equid_paint as EP  # noqa: E402

VANILLA = os.environ.get("VS_ASSETS") or r"G:\Games\Vintagestory\assets\survival"
ELK = os.path.join(VANILLA, "shapes", "entity", "animal", "mammal", "hooved", "deer", "elk", "female.json")
ALL = ("north", "east", "south", "west", "up", "down")
PPU = 2                     # texels per voxel, the elk's density

# the visible boxes standing in for the elk's tack hosts (make_equid.py paints them by these roles)
ROLE = {"BodyRear": "Rear", "Barrel": "Midsection", "BodyChest": "Chest", "Skull": "Head"}


def rot2(v, deg, about):
    a = math.radians(deg)
    x, y = v[0] - about[0], v[1] - about[1]
    return [about[0] + x * math.cos(a) - y * math.sin(a), about[1] + x * math.sin(a) + y * math.cos(a), v[2]]


class Rig:
    def __init__(self):
        self.parts = []
        self.extra = {}         # name -> raw child elements (the elk's storage subtrees)
        self.aps = {}           # name -> attachment points

    def part(self, name, parent, c, s, rz=0.0, pivot=None, faces=True, rx=0.0, ry=0.0):
        """rx: a tilt about the fore-and-aft axis after rz (leaf elements only: ears and slabs splayed outward). ry: a turn about
        the upright axis, also leaves only (the chest's rolled corners)."""
        self.parts.append(dict(name=name, parent=parent, c=list(c), s=list(s), rz=rz, p=list(pivot) if pivot else list(c), faces=faces, rx=rx,
                               ry=ry))

    def box(self, name, parent, x, y, z, rz=0.0, pivot=None, faces=True, origin=None, rx=0.0, ry=0.0):
        """x, y, z = (lo, hi) in world space before the turn rz about pivot (default the centre). origin: the joint the
        animations turn it about, when that is not the pivot it was posed with (the rest pose is the same either way)."""
        c = [(x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2]
        s = [x[1] - x[0], y[1] - y[0], z[1] - z[0]]
        if rz and pivot is not None:
            c = rot2(c, rz, pivot)
        self.part(name, parent, c, s, rz, origin or pivot or c, faces, rx, ry)

    def joint(self, name, parent, at, rz=0.0):
        """An empty pivot (no faces) that animations turn."""
        self.part(name, parent, at, (0, 0, 0), rz, at, False)

    def frame(self, name, parent, frm, size, rz):
        """A faceless element whose `from` corner sits at world frm, turned rz about it."""
        c = [frm[0] + size[0] / 2, frm[1] + size[1] / 2, frm[2] + size[2] / 2]
        c = rot2(c, rz, frm)
        self.part(name, parent, c, size, rz, frm, False)

    def place(self, shift=(8.0, 0.0, 8.0)):
        by = {p["name"]: p for p in self.parts}
        assert len(by) == len(self.parts), "duplicate part names"

        def chain(p):
            out = []
            while p["parent"]:
                p = by[p["parent"]]
                out.append(p)
            return out[::-1]

        def prz(p):
            return by[p["parent"]]["rz"] if p["parent"] else 0.0

        memo = {}

        def to_frame(pt, p):
            q = list(pt)
            for a in chain(p):
                if a["rz"] - prz(a):
                    if a["name"] not in memo:
                        memo[a["name"]] = to_frame(a["p"], a)
                    q = rot2(q, -(a["rz"] - prz(a)), memo[a["name"]])
            return q

        local = {}
        for p in self.parts:
            pv = to_frame(p["p"], p)
            c = to_frame(p["c"], p)
            lr = p["rz"] - prz(p)
            c0 = rot2(c, -lr, pv)
            local[p["name"]] = dict(f=[c0[i] - p["s"][i] / 2 for i in range(3)], t=[c0[i] + p["s"][i] / 2 for i in range(3)], o=pv, rz=lr)

        def build(p):
            L = local[p["name"]]
            pf = local[p["parent"]]["f"] if p["parent"] else [-shift[0], -shift[1], -shift[2]]
            e = {"name": p["name"], "from": [round(L["f"][i] - pf[i], 4) for i in range(3)],
                 "to": [round(L["t"][i] - pf[i], 4) for i in range(3)],
                 "rotationOrigin": [round(L["o"][i] - pf[i], 4) for i in range(3)]}
            if abs(L["rz"]) > 1e-6 or p.get("rx") or p.get("ry"):
                e["rotationX"], e["rotationY"], e["rotationZ"] = round(p.get("rx", 0.0), 3), round(p.get("ry", 0.0), 3), round(L["rz"], 3)
                if p.get("rx") or p.get("ry"):
                    assert not any(k["parent"] == p["name"] for k in self.parts), "rx/ry on a parent: " + p["name"]
            if p["faces"]:
                hide = p["faces"] if isinstance(p["faces"], (set, tuple, list)) else ()
                e["faces"] = {fn: ({"texture": "#skin", "uv": [0, 0, 1, 1]} if fn not in hide else
                                   {"texture": "#skin", "uv": [0, 0, 1, 1], "enabled": False}) for fn in ALL}
            else:
                e["faces"] = {}
            if p["name"] in self.aps:
                e["attachmentpoints"] = copy.deepcopy(self.aps[p["name"]])
            e["children"] = [build(k) for k in self.parts if k["parent"] == p["name"]] + copy.deepcopy(self.extra.get(p["name"], []))
            return e
        return [build(p) for p in self.parts if not p["parent"]]

    def world(self, name):
        p = next(p for p in self.parts if p["name"] == name)
        return p


def Z(w, at=0.0):
    return (at - w / 2, at + w / 2)


# ----------------------------------------------------------------------------- the parameters
# Batch 5 (equids-r2.md, "Photo overlay"): fitted on side conformation photos scaled to our withers height (a Quarter Horse
# and a Kiger mustang mare, leaning mustang): poll 1.15 WH, the crest about 25 degrees off the withers' front, body 1.05 WH,
# chest 0.47, head 0.39, a deep neck base tapering to the throatlatch, the belly tucked up into the flank.
# The body is written in the horse's numbers (WH 27.5 voxels at size 1); the foal and the burro are the same parts through
# region scales: sx (trunk length), sy (trunk depth), sl (leg length, ground to the belly), kz (trunk width), kt (leg
# bone), hs (head), with their own neck and head angles.
HORSE = dict(
    W=27.5, sx=1.0, sy=1.0, sl=1.0, kz=1.0, kt=1.0, hs=0.96,
    # fauna rework (equids-f3): the poll carried higher, 0.50 WH ahead of the withers and 1.31 WH up (Steens dun, photo 01:
    # 0.54 and 1.29; the crest rising from the withers, steeper at its base). WH is the chest's top
    poll=(-0.50, 1.31), face=50.0,
    muzzle=12.4,            # the poll to the muzzle's front, along the face, before hs (10.9: head 0.40 of WH)
    tack_w=8.6,             # body width where the elk's straps, saddle flaps and bags sit (their inner faces at +-4.0)
    belly_w=9.0,            # the spring of rib under the saddle's flaps (f3 run 7: 9.6 drew a pale line across the flank; now 0.2 a side)
    leg_z=2.6,
    ears=1.0, mane="crest", tail=1.0, tack=True, neck2_cut=0.4,
    graze=dict(neck=100.0, neck2=0.0, head=-20.0),    # solved on the rig (equids-f3): the muzzle 0.6 over the grass, 9 ahead of the forehooves
)


# The foal (a few weeks old, about 1.07 m at size 0.92), fitted on the Kiger foal beside its dam in photo 02: legs 0.85 of the
# dam's, a short shallow body, a big head carried high on a short neck, a short upright brush of a mane, a short fluffy tail.
HORSE_FOAL = dict(HORSE, W=18.6, sx=0.5, sy=0.48, sl=0.85, kz=0.58, kt=0.68, hs=0.70, poll=(-0.36, 1.34), face=46.0,
                  nd=0.8, muzzle=11.0, ears=1.2, mane="brush", mane_h=1.3, tail=0.45, tack=False, neck2_cut=0.0, eye_size=0.5,
                  graze=dict(neck=106.0, neck2=0.0, head=-75.0),
                  quarter_h=2.2, hip_front=-1.2, plate_k=0.5, cannon_k=0.82, arm_k=0.88)   # (f3 run 7) the foal: quarter shorter (its front corner stood out under the flank), the plates barely proud
# The feral burro (about 1.1 m at size 0.7): a deep chest on shorter, finer legs, low flat withers, a big head with long
# ears on a short thick neck carried lower, an upright brush of a mane, a thin cow's tail with a dark switch.
BURRO = dict(HORSE, W=25.6, sx=0.92, sy=1.0, sl=0.9, kz=1.0, kt=0.85, hs=1.04, poll=(-0.44, 1.16), face=56.0, chest_top=26.5,
             nd=1.1, neck_w=(6.6, 4.8), muzzle=12.0, ears=1.7, ear_w=1.7, mane="brush", mane_h=2.0, mane_w=1.4, tail=1.0, tuft=True,
             neck2_cut=0.0, jowl_w=5.6, skull_w=5.0, face_w=4.2, muzzle_w=4.0, chin_w=3.4,
             graze=dict(neck=97.0, neck2=10.0, head=-45.0))
BURRO_FOAL = dict(BURRO, W=16.0, sx=0.53, sy=0.49, sl=0.66, kz=0.58, kt=0.66, hs=0.66, poll=(-0.40, 1.18), face=54.0,
                  nd=0.9, muzzle=11.2, ears=1.9, mane_h=1.2, tail=0.6, tack=False, neck2_cut=0.0, eye_size=0.5,
                  graze=dict(neck=97.0, neck2=0.0, head=-70.0),
                  quarter_h=2.2, hip_front=-1.2, plate_k=0.5, cannon_k=0.82, arm_k=0.88)   # (f3 run 7) the foal: quarter shorter (its front corner stood out under the flank), the plates barely proud
SPECIES = {"horse": HORSE, "horse-foal": HORSE_FOAL, "burro": BURRO, "burro-foal": BURRO_FOAL}


from make_equid_body import horse_body  # noqa: E402,F401  (fauna rework 2026-12-21: the body rebuilt the vanilla way)


# ----------------------------------------------------------------------------- the elk's tack frames

STORAGE = {"Rear": ("RearStorage", "RearSideStorage", "TempGear1", "TempGear2", "TempGear3"),
           "Midsection": ("MidStorage", "MidUnderStorage"), "Chest": ("LeftFrontStorage", "RightFrontStorage"),
           "Hump": (), "Head": ("HeadStorage",)}


def elk_world():
    """{name: (element, world from corner (x, y, z) centred on 0, world rotationZ, size)} for every element of the elk."""
    sh = load(ELK)
    out = {}

    def walk(els, M):
        for e in els:
            f = np.array(e["from"], float); t = np.array(e["to"], float)
            o = np.array(e.get("rotationOrigin", [0, 0, 0]), float)
            Rm = np.eye(4)
            for axis, key in ((0, "rotationX"), (1, "rotationY"), (2, "rotationZ")):
                a = math.radians(e.get(key, 0) or 0)
                c_, s_ = math.cos(a), math.sin(a)
                r = np.eye(4)
                i, j = [(1, 2), (2, 0), (0, 1)][axis]
                r[i, i], r[i, j], r[j, i], r[j, j] = c_, -s_, s_, c_
                Rm = Rm @ r
            T = lambda v: np.array([[1, 0, 0, v[0]], [0, 1, 0, v[1]], [0, 0, 1, v[2]], [0, 0, 0, 1]], float)
            m = M @ T(o) @ Rm @ T(f - o)
            p0 = (m @ np.array([0, 0, 0, 1.0]))[:3]
            ax = m[:3, 0]
            out[e["name"]] = (e, p0 - np.array([8.0, 0, 8.0]), math.degrees(math.atan2(ax[1], ax[0])), t - f)
            walk(e.get("children") or [], m)
    walk(sh["elements"], np.eye(4))
    return out


def add_tack_frames(R, land):
    """The elk's five tack hosts as faceless frames on our body, with their storage subtrees and attachment points."""
    E = elk_world()

    def top(name):
        e, p0, rz, s = E[name]
        return p0, rz, s
    # trunk: the elk's withers' rear end and its back over the saddle onto ours
    hump_p, hump_rz, hump_s = top("Hump")
    hump_rear_x = rot2([hump_p[0] + hump_s[0], hump_p[1] + hump_s[1], 0], hump_rz, hump_p)[0]
    mid_p, mid_rz, mid_s = top("Midsection")
    mid_top = max(rot2([mid_p[0] + dx, mid_p[1] + dy, 0], mid_rz, mid_p)[1] for dx in (0, mid_s[0]) for dy in (0, mid_s[1]))
    d = np.array([land["withers_back"][0] - hump_rear_x, land["withers_back"][1] - mid_top, 0.0])

    def trunk(p):
        return np.array(p) + d
    # head: the elk's poll and face line onto ours
    hd, hp0, hrz, hs = E["Head"]
    poll_e = np.array(rot2([hp0[0] + hs[0], hp0[1] + hs[1], 0], hrz, hp0))
    no, np0, nrz, ns = E["Nose"]
    tip_e = np.array(rot2([np0[0], np0[1] + ns[1] / 2, 0], nrz, np0))
    poll_o, tip_o = np.array(land["head"]["poll"]), np.array(land["head"]["tip"])
    dth = math.degrees(math.atan2(*(tip_o - poll_o)[1::-1]) - math.atan2(*(tip_e - poll_e)[1::-1]))

    def headmap(p):
        q = rot2(list(p), dth, poll_e)
        return np.array(q) - poll_e + poll_o
    hosts = (("Rear", "BodyRear", trunk, 0.0), ("Midsection", "Barrel", trunk, 0.0), ("Chest", "BodyChest", trunk, 0.0),
             ("Hump", "BodyChest", trunk, 0.0), ("Head", "Skull", headmap, dth))
    for name, parent, mp, dr in hosts:
        e, p0, rz, s = E[name]
        R.frame(name, parent, list(mp(p0)), list(s), rz + dr)
        kids = [copy.deepcopy(c) for c in e.get("children") or [] if c["name"] in STORAGE[name]]
        R.extra[name] = kids
        if e.get("attachmentpoints"):
            R.aps[name] = copy.deepcopy(e["attachmentpoints"])
    # the face (FaceAP, under the elk's nose) and the neck's lantern (NeckAP) as their own frames
    e, p0, rz, s = E["FaceStorage"]
    R.frame("FaceStorage", "Head", list(headmap(p0)), list(s), rz + dth)
    R.aps["FaceStorage"] = copy.deepcopy(e["attachmentpoints"])
    e, p0, rz, s = E["NeckStorage"]
    R.frame("NeckStorage", "Neck", list(trunk(p0)), list(s), rz)
    R.aps["NeckStorage"] = copy.deepcopy(e["attachmentpoints"])
    R.extra["NeckStorage"] = copy.deepcopy(e.get("children") or [])
    # the leash rope on the upper neck
    R.aps["Neck2"] = [{"code": "rope", "posX": "5.0", "posY": "3.0", "posZ": "2.5", "rotationX": "0.0", "rotationY": "0.0", "rotationZ": "0.0"}]
    return dict(trunk=d.tolist(), head_turn=dth)


# ----------------------------------------------------------------------------- shapes

def build(kind="horse", anims=True):
    """kind: horse, burro, horse-foal or burro-foal (the foals carry no tack and take the `hide` texture code)."""
    P = SPECIES[kind]
    R = Rig()
    land = horse_body(R, P)
    if P["tack"]:
        add_tack_frames(R, land)
    tex = "hide" if kind.endswith("foal") else "skin"
    coat = "bay" if kind.startswith("horse") else "grey"
    sh = {"textureWidth": 64, "textureHeight": 64, "textureSizes": {tex: [64, 64]},
          "textures": {tex: "realworldassets:entity/equid/%s/%s-%s" % (kind.split("-")[0], coat, "baby" if kind.endswith("foal") else "adult")},
          "elements": R.place(), "animations": []}
    if anims:
        import make_equid_anim as A
        sh["animations"] = A.animations(P)
    if tex != "skin":
        for e in _walk(sh["elements"]):
            for fc in (e.get("faces") or {}).values():
                fc["texture"] = "#" + tex
    EP.relayout(sh, PPU, texname=tex)
    return sh


def _walk(els):
    for e in els:
        yield e
        yield from _walk(e.get("children") or [])


def adult(kind="horse"):
    return build(kind)


def baby(kind="horse"):
    return build(kind + "-foal")


if __name__ == "__main__":
    import json
    out = sys.argv[1] if len(sys.argv) > 1 else "rig-horse.json"
    s = build(anims="--noanim" not in sys.argv)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    print("wrote", out)
