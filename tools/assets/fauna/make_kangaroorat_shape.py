"""Shape and animations of the desert kangaroo rat (make_kangaroorat.py; docs/reviews/graphics/kangaroorat-f2.md).

rat(P) builds the animal from a table of sizes, joints and angles: RAT for the adult, PUP for the young. The rest pose is its own
stance: an egg leaning on two long hind feet, the paws tucked under the chin, the tail out behind in an S with the plume held up.
Poses are written with the Stage of the tree squirrels (where the hips are, how each part leans, where the feet stand).

Model axes: the head looks to -x, y up, z across; the animal stands on y = 0 round x = z = 8.
"""
import math

from make_treesquirrel_lib import Anim, Rig
from make_treesquirrel_shape import Stage, merged

RAT = dict(
    scale=1.0, lie=3.05,
    hips=dict(size=(5.5, 5.5, 5.5), at=(9.6, 5.6), world=-32),
    rump=dict(size=(2.0, 4.0, 4.0), joint=(5.0, 2.9), at=(1.0, 2.0), world=-58),
    chest=dict(size=(4.0, 5.0, 5.0), joint=(1.4, 2.8), at=(3.0, 2.3), world=-14),
    neck=dict(size=(2.0, 4.0, 4.5), joint=(1.0, 2.3), at=(1.5, 1.9), world=2),
    # the face is a wedge: head, snout and muzzle each lower and narrower than the one behind, to a nose of two texels
    head=dict(size=(3.5, 3.5, 4.0), joint=(1.0, 2.5), at=(3.0, 1.9), world=10),
    snout=dict(size=(1.5, 2.5, 3.0), joint=(0.2, 1.3), at=(1.3, 1.25), rot=9),
    muzzle=dict(size=(1.5, 1.5, 2.0), joint=(0.2, 1.1), at=(1.2, 0.85), rot=8),
    nose=dict(size=(0.5, 0.5, 1.0), joint=(0.1, 1.15), at=(0.3, 0.25)),
    # round, low behind the eye and out to the side, under the line of the crown: a blade and a shorter rim on top of it
    ear=dict(size=(0.5, 1.0, 1.5), rim=(0.4, 0.5, 0.5), joint=(2.65, 2.4, 4.45), rot=(20, 44, 4)),
    eye=dict(size=(1.0, 1.0, 0.3), at=(0.6, 1.6), out=0.12),
    # widths differ a little from segment to segment: sides in one plane would flicker where the segments overlap
    tail=dict(joint=(5.6, 2.4), world=(-8, 10, 34, 54),
              core=((4.5, 1.0, 1.0), (4.5, 1.0, 0.9), (4.0, 1.0, 1.0), (3.0, 1.0, 0.9)),
              fur=(None, None, (2.0, 2.0), (2.5, 2.0)), over=(0, 0, 0, 1.0)),
    # out: how far the haunch's outer face looks back (its front edge stands off the belly)
    hind=dict(hip=(3.6, 2.6, 5.0), thigh=((4.0, 4.5, 1.5), (2.2, 3.3), (1.8, 0.9)), shin=((1.0, 4.0, 1.0), (0.5, 3.5), (0.5, 0.2)),
              foot=((5.5, 0.3, 1.0), (5.0, 0.62)), ankle=(11.6, 0.64, 2.3), pole=(-1, 0.2), toe=8, out=0.1),
    fore=dict(hip=(0.9, 0.9, 3.9), thigh=((1.0, 2.5, 1.0), (0.5, 2.1), (0.5, 0.3)), shin=((1.0, 2.5, 0.9), (0.5, 2.2), (0.5, 0.2)),
              foot=((1.0, 0.5, 0.8), (0.75, 0.25)), ankle=(6.6, 2.75, 0.75), pole=(0.6, -1), pitch=-4),
)

# a young one out of the burrow: nearly all head, a short body, a thin tail without a plume yet
PUP = merged(RAT, scale=0.85, lie=2.8,
             hips=dict(size=(4.5, 4.5, 5.0), at=(9.4, 4.5), world=-28),
             rump=dict(size=(1.5, 3.5, 3.5), joint=(4.1, 2.3), at=(0.75, 1.75), world=-54),
             chest=dict(size=(3.0, 4.5, 4.5), joint=(1.2, 2.2), at=(2.2, 2.1), world=-10),
             neck=dict(size=(1.5, 3.5, 3.5), joint=(0.8, 2.1), at=(1.1, 1.7)),
             head=dict(size=(3.5, 3.5, 4.0), joint=(0.8, 2.2), at=(3.0, 1.9), world=8),
             snout=dict(size=(1.0, 2.5, 3.0), joint=(0.2, 1.2), at=(0.85, 1.25)),
             muzzle=dict(size=(1.0, 1.5, 2.0), joint=(0.2, 1.1), at=(0.8, 0.85)),
             tail=dict(joint=(4.6, 1.6), core=((3.5, 1.0, 1.0), (3.5, 1.0, 0.9), (3.0, 1.0, 1.0), (2.0, 1.0, 0.9)),
                       fur=(None, None, None, (2.0, 2.0)), over=(0, 0, 0, 1.0)),
             hind=dict(hip=(3.0, 2.1, 4.5), thigh=((3.5, 3.5, 1.5), (2.0, 2.5), (1.6, 0.7)), shin=((1.0, 3.0, 1.0), (0.5, 2.6), (0.5, 0.2)),
                       foot=((4.5, 0.3, 1.0), (4.0, 0.62)), ankle=(10.9, 0.64, 2.1)),
             fore=dict(hip=(0.8, 0.9, 3.5), thigh=((1.0, 2.0, 1.0), (0.5, 1.7), (0.5, 0.2)), shin=((1.0, 2.0, 0.9), (0.5, 1.8), (0.5, 0.2)),
                       ankle=(7.0, 2.2, 0.7)))


def rat(P):
    m = Rig()
    h = P["hips"]
    m.box("Hips", None, (*h["at"], 8.0), h["size"], [v / 2 for v in h["size"]], (0, 0, h["world"]), "hips")
    c = P["rump"]
    m.box("Rump", "Hips", (*c["joint"], h["size"][2] / 2), c["size"], (*c["at"], c["size"][2] / 2), (0, 0, c["world"] - h["world"]), "rump")
    prev, pw, ps = "Hips", h["world"], h["size"]
    for name in ("Chest", "Neck", "Head"):
        c = P[name.lower()]
        m.box(name, prev, (*c["joint"], ps[2] / 2), c["size"], (*c["at"], c["size"][2] / 2), (0, 0, c["world"] - pw), name.lower())
        prev, pw, ps = name, c["world"], c["size"]
    z = ps[2] / 2
    c, n, e = P["muzzle"], P["nose"], P["ear"]
    w = P["snout"]
    m.box("Snout", "Head", (*w["joint"], z), w["size"], (*w["at"], w["size"][2] / 2), (0, 0, w["rot"]), "snout")
    m.box("Muzzle", "Snout", (*c["joint"], w["size"][2] / 2), c["size"], (*c["at"], c["size"][2] / 2), (0, 0, c["rot"]), "muzzle")
    m.box("Nose", "Muzzle", (*n["joint"], c["size"][2] / 2), n["size"], (*n["at"], n["size"][2] / 2), (0, 0, 0), "nose")
    for s, t in ((1, "L"), (-1, "R")):
        m.box(t + "Ear", "Head", (*e["joint"][:2], z + s * (e["joint"][2] - z)), e["size"], (0.25, 0.25, e["size"][2] / 2),
              (e["rot"][0] * s, e["rot"][1] * s, e["rot"][2]), "ear", side=s)
        y = P["eye"]
        m.box(t + "Eye", "Head", (*y["at"], P["head"]["size"][2] + y["out"] - y["size"][2] if s > 0 else -y["out"]), y["size"], (0, 0, 0), (0, 0, 0), "eye", side=s)
        i, o = e["rim"], e["size"]
        m.box(t + "EarRim", t + "Ear", (0.25, o[1], o[2] / 2), i, (i[0] / 2, 0, i[2] / 2), (0, 0, 0), "earrim", side=s)
    t = P["tail"]
    prev, pw, joint = "Hips", h["world"], (*t["joint"], h["size"][2] / 2)
    for i, ((l, d, w), fur, w_, ov) in enumerate(zip(t["core"], t["fur"], t["world"], t["over"])):
        nm = f"Tail{i + 1}"
        m.box(nm, prev, joint, (l, d, w), (0.3, d / 2, w / 2), (0, 0, w_ - pw), "tail", seg=i)
        if fur:                                                            # each plane on its own level: no two lie in one plane
            dy, dz = ((0.2, -0.2), (-0.2, 0.2))[i % 2]
            m.box(nm + "Across", nm, (0.5, d / 2 + dy, w / 2), (l + ov - 0.5, 0, fur[1]), (0, 0, fur[1] / 2), (0, 0, 0), "plume", faces=("up",), seg=i)
            m.box(nm + "Along", nm, (0.5, d / 2, w / 2 + dz), (l + ov - 0.5, fur[0], 0), (0, fur[0] / 2, 0), (0, 0, 0), "plume", faces=("south",), seg=i)
        prev, pw, joint = nm, w_, (l - 0.3, d / 2, w / 2)
    q = lambda b, k: (b[k][0], (*b[k][1], b[k][0][2] / 2), (*b[k][2], b[k][0][2] / 2) if len(b[k]) > 2 else None)
    for key, parent in (("hind", "Hips"), ("fore", "Chest")):
        L = P[key]
        zc = P[parent.lower()]["size"][2] / 2
        for s, tg in ((1, "L"), (-1, "R")):
            m.limb(tg + key.capitalize(), parent, (*L["hip"][:2], zc + s * (L["hip"][2] - zc)), q(L, "thigh"), q(L, "shin"), q(L, "foot"),
                   (L["ankle"][0], L["ankle"][1], 8 + s * L["ankle"][2]), L.get("pitch", 0), L["pole"], s, key, toe=L.get("toe", 0), zref=(L.get("out", 0) * s, 0, 1))
    return m


def anims(m, P):
    S = Stage(m, P)
    k = P["scale"]
    H, C, N, D = (P[n]["world"] for n in ("hips", "chest", "neck", "head"))
    T = P["tail"]["world"]
    hx, hy = S.hx, S.hy
    ax, g = P["hind"]["ankle"][:2]
    reach = P["hind"]["foot"][1][0]                                        # heel to toe
    fp = P["fore"]["pitch"]
    R, t = m.world("Chest")
    paw0 = R.T @ ([P["fore"]["ankle"][0], P["fore"]["ankle"][1], 8.0] - t)  # the tucked paws, in the chest's own coordinates
    tl = lambda *d: tuple(a + b for a, b in zip(T, d))

    def tuck(spine, dx=0.0, dy=0.0, pitch=0):
        """The paws held under the chin wherever the chest is."""
        x, y, lean = spine["hips"]
        a = math.radians(-lean)
        ox, oy = x - hx, y - hy
        Rc, tc = m.world("Chest", {"Hips": dict(rz=lean - H, ox=ox * math.cos(a) - oy * math.sin(a), oy=ox * math.sin(a) + oy * math.cos(a)),
                                   "Chest": dict(rz=(spine["chest"] - lean) - (C - H))})
        p = Rc @ paw0 + tc
        return (p[0] + dx * k, p[1] + dy * k, fp + pitch)

    def heel(x, y, pitch):
        """A hind foot by its toe tip: x units from the rest toe, y over the ground, pitched up on its toes."""
        a = math.radians(pitch)
        return (ax - reach + x * k + reach * math.cos(a), g + y * k + reach * math.sin(a), pitch)

    def go(dx=0.0, dy=0.0, dl=0.0, hind=(0, 0, 0), paws=(0, 0, 0), chest=0.0, neck=0.0, head=0.0, tail=(0, 0, 0, 0), yaw=None, ears=0, sep=0.0, **kw):
        sp = dict(hips=(hx + dx * k, hy + dy * k, H + dl), chest=C + chest, neck=N + neck, yaw=yaw)
        f = {"Fore": tuck(sp, *paws)}
        if sep:
            f["LHind"], f["RHind"] = heel(hind[0] + sep, *hind[1:]), heel(hind[0] - sep, *hind[1:])
        else:
            f["Hind"] = heel(*hind)
        f.update(kw.pop("feet", {}))
        return S.pose(**sp, head=D + head, tail=tl(*tail), ears=ears, feet=f, **kw)

    A = []

    def add(code, frames, keys, **kw):
        a = Anim(code, frames, **kw)
        for f, p in keys:
            a.key(f, go(**p))
        A.append(a)

    # idle: sits and sniffs the air, the plume swaying
    add("idle", 60, [(0, {}), (5, dict(head=-3)), (9, dict(head=0)), (13, dict(head=-3, tail=(0, 1, 2, 4))), (17, dict(head=0)),
                     (30, dict(chest=-1.5, dl=-1, tail=(0, 2, 6, 12), yaw={"Head": -8})), (42, dict(chest=-1.5, dl=-1, tail=(0, 2, 7, 10), yaw={"Head": -8}, paws=(0, 0.15, 0))),
                     (52, dict(chest=-0.5, tail=(0, 1, 3, 2)))])
    # wash: sits up, both paws rub from the ears over the eyes to the nose
    up = dict(dx=0.5, dy=0.1, dl=-10, chest=-14, neck=12, tail=(6, -2, -4, 0))
    a = Anim("wash", 48)
    for f, along, high, hd in ((0, 1.0, 1.5, 24), (5, 0.4, 0.4, 36), (10, 1.0, 1.7, 26), (15, 0.4, 0.4, 36), (20, 1.0, 1.9, 28), (26, 0.3, 0.3, 38), (32, 0.1, -0.1, 6), (42, 0.2, 0.0, 6)):
        a.key(f, _paws_on_head(S, P, m, go, up, hd, along, high, wide=1.0 if f < 30 else 0))
    A.append(a)
    # eat: a seed held to the mouth, quick nibbles
    a = Anim("eat", 48)
    up2 = dict(dx=0.2, dy=0.05, dl=-4, chest=-5)
    for f, hd in ((0, 0), (4, 6), (8, 0), (12, 6), (16, 0), (20, 6), (24, -3), (34, -3), (40, 6), (44, 0)):
        a.key(f, _paws_on_head(S, P, m, go, {**up2, "tail": (0, 1, 2, hd)}, hd, -0.1, -0.35))
    A.append(a)
    # sniff: nose down to the sand, the hips up, the tail out behind as the balance
    dn = dict(dx=0.4, dy=0.2, dl=22, chest=20, neck=22)
    add("sniff", 48, [(f, dict(dn, head=24 + d, paws=(0.4, -1.0, 0), tail=(16, 10 + s, 0, -10 + 2 * s))) for f, d, s in
                      ((0, 0, 0), (5, 6, 1), (10, 0, 2), (15, 6, 1), (22, -10, -1), (34, -10, 0), (40, 4, 1))])
    # dig: the paws scrape under the chest, then both hind feet kick the sand away behind
    a = Anim("dig", 40)
    for i, f in enumerate((0, 4, 8, 12, 16, 20)):
        l, r = ((-0.7, 0.4), (0.7, -0.2)) if i % 2 else ((0.7, -0.2), (-0.7, 0.4))
        p = go(**dn, head=22, tail=(16, 12 + 2 * (i % 2), 4, 0))
        base = tuck(dict(hips=(hx + 0.4 * k, hy + 0.2 * k, H + 22), chest=C + 20, neck=N + 22), 0.3, -1.3)
        a.key(f, go(**dn, head=22, tail=(16, 12 + 2 * (i % 2), 4, 0), feet={"LFore": (base[0] + l[0] * k, base[1] + l[1] * k, 30), "RFore": (base[0] + r[0] * k, base[1] + r[1] * k, 30)}))
    a.key(25, go(**{**dn, "dy": 0.6}, head=16, hind=(1.6, 0.5, 26), paws=(0, -1.2, 0), tail=(26, 24, 14, 0)))
    a.key(29, go(**{**dn, "dy": 0.7}, head=16, hind=(4.0, 0.9, 34), paws=(0, -1.2, 0), tail=(30, 30, 22, 8)))
    a.key(34, go(**dn, head=20, hind=(0.4, 0.3, 8), paws=(0, -1.0, 0), tail=(18, 14, 6, 0)))
    A.append(a)
    # drum: bolt upright, the feet beating the ground in bursts
    st = dict(dx=0.3, dy=0.35, dl=-12, chest=-8, neck=-6, head=-4)
    keys = []
    for i, f in enumerate((0, 2, 4, 6, 8, 10, 12, 14, 16, 18)):
        beat = i % 2
        keys.append((f, dict(st, dy=0.35 + 0.12 * beat, hind=(0, 0, 0) if not beat else (0.0, 0.7, -10), tail=(4, 4 + 3 * beat, 8, 8 + 5 * beat))))
    keys += [(22, dict(st, yaw={"Head": 14}, tail=(4, 4, 8, 10))), (34, dict(st, yaw={"Head": 14}, tail=(4, 5, 10, 14)))]
    add("drum", 40, keys)
    # walk: small two-footed hops, the paws tucked
    add("walk", 18, [
        (0, dict(dx=0.2, dy=-0.7, dl=4, chest=2, head=2, hind=(-0.8, 0, 0), tail=(6, 8, 6, 4))),
        (4, dict(dx=-0.5, dy=0.5, dl=0, head=-2, hind=(0.8, 0, 34), tail=(-4, -4, 0, 6))),
        (8, dict(dx=-0.4, dy=2.2, dl=2, chest=2, hind=(1.2, 1.8, 42), tail=(-8, -10, -8, 0))),
        (12, dict(dx=0, dy=1.7, dl=6, chest=4, head=2, hind=(-0.8, 1.7, 2), tail=(4, 0, -6, -8))),
        (15, dict(dx=0.2, dy=-0.3, dl=8, chest=5, head=3, hind=(-1.4, 0, 0), tail=(12, 12, 4, -4)))])
    # run: long bounds, the trunk stretched low, the tail swinging against it as a rudder
    add("run", 14, [
        (0, dict(dx=0.6, dy=-0.5, dl=14, chest=10, neck=2, head=2, hind=(-2.4, 0, 0), tail=(16, 18, 10, 2), sep=0.3)),
        (3, dict(dx=-0.4, dy=0.6, dl=6, chest=4, hind=(1.6, 0, 40), tail=(0, 4, 8, 10), sep=0.3)),
        (6, dict(dx=-0.8, dy=2.8, dl=8, chest=6, head=2, hind=(3.6, 1.9, 62), tail=(-10, -16, -10, 4), sep=0.3)),
        (9, dict(dx=-0.4, dy=3.4, dl=18, chest=12, neck=2, head=4, hind=(1.0, 3.0, 30), tail=(4, -8, -20, -20), sep=0.3)),
        (12, dict(dx=0.2, dy=1.2, dl=20, chest=14, neck=2, head=4, hind=(-2.6, 0.7, 0), tail=(22, 14, -4, -18), sep=0.3))])
    # sleep: down on its feet, the head tucked under, the tail curled round
    ball = dict(dx=0.0, dy=-1.25, dl=18, neck=30, head=30, paws=(1.0, 0.2, 0), hind=(0, 0, 0), yaw={"Tail1": 14, "Tail2": 38, "Tail3": 44, "Tail4": 44})
    add("sleep", 60, [(0, dict(ball, chest=26, tail=(-4, -16, -38, -54))), (30, dict(ball, chest=23, tail=(-4, -16, -38, -54)))])
    # hurt: a flinch added to whatever it is doing
    a = Anim("hurt", 25)
    zero = {n: {} for n in ("Hips", "Chest", "Neck", "Head", "Tail1", "Tail2", "Tail3")}
    a.key(0, zero)
    a.key(8, dict(Hips=dict(rx=5, rz=3, oy=0.15 * k), Chest=dict(rz=10, ry=8), Neck=dict(rz=8), Head=dict(rz=12, ry=-10), Tail1=dict(rz=-10), Tail2=dict(rz=-18), Tail3=dict(rz=-20)))
    a.key(18, dict(zero, Chest=dict(rz=3), Head=dict(rz=3)))
    A.append(a)
    # death: tips over on its side, the long legs loose, the tail flat behind
    a = Anim("death", 30, end="Hold", stopped="PlayTillEnd")
    lie = P["lie"]
    limp = dict(hips=(hx, hy, -14), chest=-4, neck=4, head=18, tail=(-6, 4, 12, 6),
                feet={"Fore": (hx - 5.2 * k, hy - 2.6 * k, 40), "Hind": (hx + 0.4 * k, hy - 4.6 * k, 34)})
    a.key(0, S.pose())
    a.key(9, S.pose(hips=(hx, hy + 0.4 * k, -26), chest=-12, neck=4, head=22, tail=(-4, 14, 30, 30), roll=(28, hy + 0.5 * k)))
    a.key(18, S.pose(**limp, roll=(94, lie + 0.4 * k)))
    a.key(23, S.pose(**limp, roll=(84, lie + 0.25 * k)))
    a.key(29, S.pose(**limp, roll=(88, lie)))
    A.append(a)
    return A


def _paws_on_head(S, P, m, go, spine, head, along, high, wide=0.0):
    """The paws at the head: along units back from the muzzle's front, high units over its underside, wherever the head is."""
    k = P["scale"]
    p0 = go(**spine, head=head)
    R, t = m.world("Muzzle", p0)
    p = R @ [along * k, high * k - 0.3, P["muzzle"]["size"][2] / 2] + t
    return go(**spine, head=head, feet={"Fore": (p[0] + P["fore"]["foot"][1][0] * 0.4, p[1], P["fore"]["pitch"] + 20, wide * k)})
