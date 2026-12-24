"""Shape and animations of the northern flying squirrel (make_flyingsquirrel.py; docs/reviews/graphics/flyingsquirrel-f2.md).

flyer(P) builds the animal from a table: FLYER for the adult, PUP for the young. It crouches on all fours, the loose skin of the flank
hanging as a fold between arm and haunch, the tail a flat feather behind.

The gliding skin is one sheet a side, of two thin slabs that meet at mid-flank: one on the hips, one on the chest. On the ground they hang
aslant, their upper part inside the body, so only the lower fold with its dark edge shows. In `glide` and `flatten` they slide out and turn
level; the arm lies along the front edge with the wrist at its corner, the leg runs to the back corner with the ankle on it.

Model axes: the head looks to -x, y up, z across; the animal stands on y = 0 round x = z = 8.
"""
import math

from make_treesquirrel_lib import Anim, Rig
from make_treesquirrel_shape import Stage, merged

HANG, OUT = 78, dict(rear=0.35, fore=0.12)                      # the slabs' turn at rest, nearly upright in the flank, and how far their lower edge stands out of it
SINK = dict(rear=-7, fore=0)               # the rear one turns into the flank toward the tail, so no edge shows along the haunch
FLYER = dict(
    scale=1.0, lie=3.35, lift=1.0,        # lift: how far the body rises off its low crouch to sit up or to hop
    hips=dict(size=(5.0, 5.0, 4.5), at=(10.2, 3.2), world=-11),
    rump=dict(size=(2.0, 4.0, 3.5), joint=(4.4, 2.4), at=(1.0, 2.0), world=-38),
    chest=dict(size=(4.0, 4.5, 4.0), joint=(1.0, 2.5), at=(3.2, 2.2), world=5),
    neck=dict(size=(2.0, 3.0, 3.0), joint=(0.8, 2.8), at=(1.5, 1.4), world=-12),
    head=dict(size=(3.0, 3.0, 3.5), joint=(0.7, 1.9), at=(2.6, 1.5), world=6),
    crown=dict(size=(2.5, 1.0, 2.5), joint=(1.6, 2.75), at=(1.25, 0.6), rot=12),
    snout=dict(size=(1.0, 2.0, 2.5), joint=(0.2, 1.05), at=(0.8, 1.0), rot=8),
    muzzle=dict(size=(1.0, 1.0, 1.5), joint=(0.2, 0.8), at=(0.75, 0.5), rot=8),
    nose=dict(size=(0.5, 0.5, 1.0), joint=(0.1, 0.7), at=(0.3, 0.25)),
    # thin and round on the skull's upper back corners, above and behind the eye: a blade and a shorter rim on top of it
    ear=dict(size=(0.4, 1.0, 1.5), rim=(0.3, 0.5, 1.0), joint=(2.4, 2.6, 3.2), rot=(30, 28, 0)),
    eye=dict(size=(1.0, 1.0, 0.3), at=(0.5, 1.0), out=0.12),
    tail=dict(joint=(5.2, 2.3), world=(-6, 0, 5, 10), core=((3.0, 1.0, 2.5), (3.5, 1.0, 3.5), (3.5, 0.9, 3.6), (2.5, 1.0, 3.5)),
              fur=(3.5, 4.5, 4.5, 4.5), over=(0, 0, 0, 1.0)),
    skin=dict(rear=dict(size=(5.0, 0.3, 3.5), x=-0.3, top=3.5), fore=dict(size=(4.0, 0.3, 3.5), x=0.6, top=3.3)),
    # elbows point out. The haunch is one tilted slab half sunk in the flank (the thigh), and a step half a texel lower (cap: size, corner)
    # that goes on behind it and stops short of its lower edge, so the rear lower corner reads as rounded
    hind=dict(hip=(3.6, 2.5, 4.0), thigh=((3.0, 3.0, 1.5), (1.9, 2.0), (0.9, 0.25)), cap=((3.0, 2.5, 1.25), (0.5, 0.35)), shin=((1.0, 2.5, 1.0), (0.5, 2.1), (0.5, 0.2)),
              foot=((2.5, 0.5, 1.0), (2.0, 0.55)), ankle=(10.7, 0.57, 2.4), pole=(-1, 0.4, -0.12), toe=14),
    fore=dict(hip=(0.9, 1.6, 4.0), thigh=((1.5, 3.0, 1.0), (0.75, 2.4), (0.7, 0.4)), shin=((1.0, 2.5, 1.0), (0.5, 2.1), (0.5, 0.4)),
              foot=((1.5, 0.5, 1.0), (1.0, 0.55)), ankle=(5.2, 0.57, 2.5), pole=(0.8, 0.3, 0.7), pitch=0, toe=12),
)
PUP = merged(FLYER, scale=0.84, lie=2.95, lift=0.85,
             hips=dict(size=(4.0, 4.5, 4.5), at=(9.8, 2.85)), rump=dict(size=(1.5, 3.5, 3.5), joint=(3.5, 2.1), at=(0.75, 1.75)),
             chest=dict(size=(3.0, 4.0, 4.0), joint=(0.8, 2.3), at=(2.4, 1.95)), neck=dict(size=(1.5, 2.5, 2.5), joint=(0.6, 2.4), at=(1.1, 1.2)),
             head=dict(joint=(0.5, 1.5)), ear=dict(size=(0.4, 0.5, 1.5), rim=(0.3, 0.5, 1.0), joint=(2.4, 2.85, 3.2)),
             tail=dict(joint=(3.9, 2.0), core=((2.5, 1.0, 1.5), (2.5, 1.0, 2.0), (2.5, 0.9, 2.1), (2.0, 1.0, 2.0)), fur=(2.5, 3.0, 3.0, 3.0), over=(0, 0, 0, 0.5)),
             skin=dict(rear=dict(size=(4.0, 0.3, 3.0), x=-0.3, top=3.1), fore=dict(size=(3.5, 0.3, 3.0), x=0.6, top=2.95)),
             hind=dict(hip=(2.8, 2.2, 4.0), thigh=((2.5, 2.5, 1.5), (1.6, 1.7), (0.75, 0.25)), cap=((2.5, 2.0, 1.25), (0.5, 0.35)), shin=((1.0, 2.5, 1.0), (0.5, 2.1), (0.5, 0.4)), ankle=(10.1, 0.57, 2.1)),
             fore=dict(hip=(0.8, 1.4, 4.0), thigh=((1.5, 2.5, 1.0), (0.75, 2.0), (0.7, 0.4)), shin=((1.0, 2.5, 1.0), (0.5, 2.1), (0.5, 0.4)), ankle=(5.9, 0.57, 2.4)))


def flyer(P):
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
    w = P["crown"]
    m.box("Crown", "Head", (*w["joint"], z), w["size"], (*w["at"], w["size"][2] / 2), (0, 0, w["rot"]), "crown")
    w = P["snout"]
    m.box("Snout", "Head", (*w["joint"], z), w["size"], (*w["at"], w["size"][2] / 2), (0, 0, w["rot"]), "snout")
    m.box("Muzzle", "Snout", (*c["joint"], w["size"][2] / 2), c["size"], (*c["at"], c["size"][2] / 2), (0, 0, c["rot"]), "muzzle")
    m.box("Nose", "Muzzle", (*n["joint"], c["size"][2] / 2), n["size"], (*n["at"], n["size"][2] / 2), (0, 0, 0), "nose")
    for s, t in ((1, "L"), (-1, "R")):
        m.box(t + "Ear", "Head", (*e["joint"][:2], z + s * (e["joint"][2] - z)), e["size"], (0.2, 0.25, e["size"][2] / 2),
              (e["rot"][0] * s, e["rot"][1] * s, e["rot"][2]), "ear", side=s)
        y = P["eye"]
        m.box(t + "Eye", "Head", (*y["at"], P["head"]["size"][2] + y["out"] - y["size"][2] if s > 0 else -y["out"]), y["size"], (0, 0, 0), (0, 0, 0), "eye", side=s)
        i, o = e["rim"], e["size"]
        m.box(t + "EarRim", t + "Ear", (o[0] / 2, o[1], o[2] / 2), i, (i[0] / 2, 0, i[2] / 2), (0, 0, 0), "earrim", side=s)
    t = P["tail"]
    prev, pw, joint = "Hips", h["world"], (*t["joint"], h["size"][2] / 2)
    for i, ((l, d, w), fz, w_, ov) in enumerate(zip(t["core"], t["fur"], t["world"], t["over"])):
        nm = f"Tail{i + 1}"
        m.box(nm, prev, joint, (l, d, w), (0.4, d / 2, w / 2), (0, 0, w_ - pw), "tail", seg=i)
        # the flat fringe: one plane across, one face; neighbours lie on different levels
        m.box(nm + "Fringe", nm, (0, d / 2 + (0.15, -0.15)[i % 2], w / 2), (l + ov, 0, fz), (0, 0, fz / 2), (0, 0, 0), "fringe", faces=("up",), seg=i)
        prev, pw, joint = nm, w_, (l - 0.4, d / 2, w / 2)
    for key, parent, tag in (("rear", "Hips", "Rear"), ("fore", "Chest", "Fore")):
        c = P["skin"][key]
        zs = P[parent.lower()]["size"][2]
        l, d, w = c["size"]
        deep = w * math.cos(math.radians(HANG)) - OUT[key]                  # how far the hidden upper edge lies inside the flank
        for s, tg in ((1, "L"), (-1, "R")):
            m.box(f"{tg}Skin{tag}", parent, (c["x"], c["top"], zs - deep if s > 0 else deep), (l, d, w), (0, d / 2, 0.0 if s > 0 else w), (HANG * s, 0, SINK[key]), "skin", side=s, flap=key)
    q = lambda b, k: (b[k][0], (*b[k][1], b[k][0][2] / 2), (*b[k][2], b[k][0][2] / 2) if len(b[k]) > 2 else None)
    for key, parent in (("hind", "Hips"), ("fore", "Chest")):
        L = P[key]
        zc = P[parent.lower()]["size"][2] / 2
        for s, tg in ((1, "L"), (-1, "R")):
            m.limb(tg + key.capitalize(), parent, (*L["hip"][:2], zc + s * (L["hip"][2] - zc)), q(L, "thigh"), q(L, "shin"), q(L, "foot"),
                   (L["ankle"][0], L["ankle"][1], 8 + s * L["ankle"][2]), L.get("pitch", 0), L["pole"], s, key, toe=L.get("toe", 0))
            if "cap" in L:
                w, (c, at) = L["thigh"][0], L["cap"]
                m.box(f"{tg}Haunch", f"{tg}{key.capitalize()}Thigh", (*at, 0.0 if s > 0 else w[2] - c[2]), c, (0, 0, 0), (0, 0, 0), "haunch", side=s)
    return m


def sheet(P):
    """Where the open skin lies: {"rear"/"fore": (x, y, z) of the slab's inner front corner line in its parent's coordinates, z from the middle}.
    The corners sit where the nearly straight arm and leg end, so the sheet is stretched between wrist and ankle."""
    out = {}
    for key, body, limb in (("rear", "hips", "hind"), ("fore", "chest", "fore")):
        L, mid = P[limb], P[body]["size"][2] / 2
        v = lambda b: math.dist(b[1][:2], b[2][:2])
        reach = 0.97 * (v(L["thigh"]) + v(L["shin"]))
        l, d, w = P["skin"][key]["size"]
        z0 = P["chest"]["size"][2] / 2 - 0.1
        dz = z0 + w - (L["hip"][2] - mid)
        dx = math.sqrt(max(0.0, reach ** 2 - dz ** 2))
        out[key] = (L["hip"][0] - dx if key == "fore" else L["hip"][0] + dx - l, L["hip"][1] + (0.35 if key == "fore" else 0.25), z0)
    gap = out["rear"][0] - (out["fore"][0] + P["skin"]["fore"]["size"][0] + P["chest"]["joint"][0] - P["chest"]["at"][0])
    assert -2.0 < gap < -0.05, f"the two halves of the skin should just overlap: {gap:.2f}"
    return out


def spread(P, pose, open_=1.0, dihedral=0.0):
    """Adds the turns and shifts that open the skin: 0 folded, 1 level; dihedral lifts the outer edge."""
    at = sheet(P)
    for s, tg in ((1, "L"), (-1, "R")):
        for tag, key, body in (("Rear", "rear", "hips"), ("Fore", "fore", "chest")):
            c, zs = P["skin"][key], P[body]["size"][2]
            deep = c["size"][2] * math.cos(math.radians(HANG)) - OUT[key]
            x, y, z = at[key]
            a = math.radians(dihedral)
            oy, oz = y - c["top"], z - (zs / 2 - deep)                     # in the body's frame; the slab's own frame is turned by the dihedral
            pose[f"{tg}Skin{tag}"] = dict(rx=s * (-HANG - dihedral) * open_, rz=-SINK[key] * open_, ox=(x - c["x"]) * open_,
                                          oy=(oy * math.cos(a) - oz * math.sin(a)) * open_, oz=s * (oy * math.sin(a) + oz * math.cos(a)) * open_)
    return pose


def anims(m, P):
    S = Stage(m, P)
    k = P["scale"]
    H, C, N, D = (P[n]["world"] for n in ("hips", "chest", "neck", "head"))
    T = P["tail"]["world"]
    hx, hy = S.hx, S.hy
    up_ = P["lift"]
    ax, g = P["hind"]["ankle"][:2]
    fx = P["fore"]["ankle"][0]
    rh, rf = P["hind"]["foot"][1][0], P["fore"]["foot"][1][0]
    tl = lambda *d: tuple(a + b for a, b in zip(T, d))
    A = []

    def on(a0, r, x, y, pitch):
        """A foot by its toe tip: x units from its rest place, y over the ground, pitched up on the toes."""
        a = math.radians(pitch)
        return (a0 - r + x * k + r * math.cos(a), g + y * k + r * math.sin(a), pitch)

    # idle: crouched, the nose working, the head turning, the tail lifting a little
    a = Anim("idle", 60)
    for f, p in ((0, {}), (5, dict(head=D - 3)), (10, {}), (15, dict(head=D - 3)), (20, {}), (32, dict(head=D - 6, neck=N - 4, yaw={"Head": 12}, tail=tl(2, 4, 6, 8))),
                 (46, dict(head=D - 6, neck=N - 4, yaw={"Head": 12}, tail=tl(1, 2, 3, 3)))):
        a.key(f, S.pose(**p))
    A.append(a)

    # eat: sits up on its haunches, the tail flat against the back, the paws at the mouth
    a = Anim("eat", 60)
    up = dict(hips=(hx + 0.4 * k, hy + 0.35 * k + 0.6 * up_, H - 36), chest=C - 40, neck=N + 2)
    hind = {"Hind": on(ax, rh, -0.6, 0, 0)}
    for f, dh, t in ((0, 0, 0), (5, 7, 1), (10, 0, 2), (15, 7, 3), (20, 0, 2), (25, 7, 0), (30, -4, -3), (42, -4, -1), (47, 7, 2), (53, 0, 1)):
        R, tr = m.world("Muzzle", S.pose(**up, head=D + 10 + dh, feet=hind))
        p = R @ [0.2, -0.35, P["muzzle"]["size"][2] / 2] + tr
        a.key(f, S.pose(**up, head=D + 10 + dh, tail=(34 + t, 74 + t, 100 + 2 * t, 96 + 3 * t), feet={**hind, "Fore": (p[0] + rf * 0.5, p[1] - 0.1, 20, -0.75 * k)}))
    A.append(a)

    # sniff and dig: nose in the litter for truffles
    low = lambda x=0, y=0, l=0: (hx + x * k, hy + (0.35 + y) * k + 0.45 * up_, H + 12 + l)
    a = Anim("sniff", 48)
    for f, hd, dn, t in ((0, 26, 0, 0), (6, 34, 3, 3), (12, 26, 0, 6), (18, 34, 3, 2), (26, 10, -14, -4), (36, 10, -14, 3), (42, 27, 0, 1)):
        a.key(f, S.pose(hips=low(), chest=C + 14 + dn * 0.4, neck=N + 40 + dn, head=hd, tail=tl(12, 8 + t, 4 + t, 2 * t)))
    A.append(a)
    a = Anim("dig", 48)
    for i, f in enumerate(range(0, 48, 6)):
        l, r = ((0.7, 0.8), (-0.9, 0)) if i % 2 else ((-0.9, 0), (0.7, 0.8))
        a.key(f, S.pose(hips=low(), chest=C + 14, neck=N + 40, head=34 if i % 4 < 3 else 24, tail=tl(12, 8 + 3 * (i % 2), 4, 6 * (i % 3)),
                        feet={"LFore": on(fx, rf, l[0], l[1] * 0.7, 25 * l[1]), "RFore": on(fx, rf, r[0], r[1] * 0.7, 25 * r[1])}))
    A.append(a)

    # walk and run: hops, the skin of the flank swinging, the flat tail streaming behind
    def hop(code, frames, keys):
        b = Anim(code, frames)
        for f, x, y, lean, ch, nk, hd, tail, hp, fp, sk in keys:
            p = S.pose(hips=(hx + x * k, hy + y * k + up_ * (0.95 if code == "run" else 0.75), lean), chest=ch, neck=nk, head=hd, tail=tail, ears=-12 if code == "run" else 0,
                       feet={"LHind": on(ax, rh, hp[0] + 0.15, *hp[1:]), "RHind": on(ax, rh, hp[0] - 0.15, *hp[1:]),
                             "LFore": on(fx, rf, fp[0] + 0.25, *fp[1:]), "RFore": on(fx, rf, fp[0] - 0.25, *fp[1:])})
            b.key(f, spread(P, p, sk) if sk else p)
        A.append(b)
    hop("walk", 18, [
        (0, 0.0, 0.0, -20, 10, -14, 6, (-10, 0, 6, 10), (-1.0, 0, 0), (0.6, 0, 0), 0),
        (4, -0.2, 0.4, -26, 0, -22, 4, (-14, -4, 4, 14), (0.4, 0, 14), (-0.4, 0.9, 25), 0),
        (8, -0.4, 0.5, -14, 4, -18, 6, (-18, -8, 0, 12), (1.6, 0, 42), (-1.4, 0.4, 8), 0),
        (11, -0.2, 0.4, -6, 14, -10, 6, (-10, -6, -2, 6), (2.0, 0.4, 40), (-1.2, 0, 0), 0),
        (15, 0.0, 0.2, -10, 18, -8, 6, (-4, 0, 2, 4), (-0.4, 0.8, 14), (-0.2, 0, 0), 0)])
    hop("run", 16, [
        (0, 0.4, 0.2, -30, 20, -8, 4, (0, 10, 6, 0), (-2.8, 0, 0), (0.2, 0.6, 40), 0),
        (4, -0.2, 0.9, -22, -6, -22, 2, (-10, 0, 8, 10), (-0.6, 0, 18), (-1.4, 1.8, 35), 0.1),
        (7, -0.6, 1.5, -8, -2, -16, 4, (-16, -10, 2, 14), (1.8, 0.2, 52), (-3.0, 1.6, 10), 0.22),
        (10, -0.4, 1.2, 4, 8, -10, 6, (-8, -12, -6, 6), (3.4, 0.6, 46), (-2.1, 0, 0), 0.12),
        (13, 0.2, 0.8, -4, 22, -4, 4, (4, 0, -8, -6), (-1.0, 1.3, 20), (-0.8, 0, 0), 0)])

    # glide: arms and legs flung out, the kite open, the tail trimming; the air ripples the edge
    def kite(y, lean, fold, head, tail, hands=0.0):
        """The body level, the skin open; wrists and ankles are put on the corners the skin has in this pose, the paws pointing out."""
        body = dict(hips=(hx, y, lean), chest=lean, neck=lean - 6, head=head, tail=tail)
        q = spread(P, S.pose(**body), 1.0, dihedral=fold)
        feet = {}
        for L in m.limbs:
            t, hind = L["tag"][0], "Hind" in L["tag"]
            n = f"{t}Skin{'Rear' if hind else 'Fore'}"
            R, tr = m.world(n, q)
            l, d, w = m.by[n].size
            c = R @ [l if hind else 0.0, d / 2, w if t == "L" else 0.0] + tr
            feet[L["tag"]] = c
            L["zref"], L["keep"], L["toe"] = (0, 1 if t == "L" else -1, 0.0), L["toe"], (1 if t == "L" else -1) * (115 if hind else 62)
        p = S.pose(**body, feet={n: (c[0], c[1] + hands, 0, (c[2] - 8) * (1 if n[0] == "L" else -1) - P["hind" if "Hind" in n else "fore"]["ankle"][2])
                                 for n, c in feet.items()})
        for L in m.limbs:
            L["zref"], L["toe"] = None, L.pop("keep")
        return spread(P, p, 1.0, dihedral=fold)
    a = Anim("glide", 24)
    for f, d, t in ((0, 4, 0), (6, 8, 3), (12, 5, -2), (18, 1, 1)):
        a.key(f, kite(hy + 0.1 * k * (f % 12) / 6, -8 + t * 0.5, d, 0, (-8 + t, -3 + t, 2 + 2 * t, 6 + 2 * t)))
    A.append(a)
    # flatten: pressed to the bark or the ground with the skin spread, so it throws no shadow
    a = Anim("flatten", 48)
    for f, b, hd in ((0, 0, 8), (12, 0.1, 8), (24, 0, 2), (36, 0.1, 8)):
        a.key(f, kite(2.6 * k + b, 0, -19 - 2 * b, hd, (-2, -2, 0, 2)))
    A.append(a)

    # sleep: a ball, the flat tail laid round it
    a = Anim("sleep", 60)
    ball = dict(hips=(hx - 0.2 * k, hy - 0.05 * k, -4), neck=28, head=22, feet={"Fore": (fx + 1.0 * k, g, 0), "Hind": (ax - 0.4 * k, g, 0)})
    for f, c in ((0, 26), (30, 23)):
        a.key(f, S.pose(**ball, chest=c, tail=(-4, 0, 4, 8), yaw={"Tail1": 30, "Tail2": 48, "Tail3": 50, "Tail4": 40}))
    A.append(a)

    a = Anim("hurt", 25)
    zero = {n: {} for n in ("Hips", "Chest", "Neck", "Head", "Tail1", "Tail2", "Tail3")}
    a.key(0, zero)
    a.key(8, dict(Hips=dict(rx=5, rz=2, oy=0.15 * k), Chest=dict(rz=8, ry=8), Neck=dict(rz=8), Head=dict(rz=12, ry=-10), Tail1=dict(rz=8), Tail2=dict(rz=12), Tail3=dict(rz=12)))
    a.key(18, dict(zero, Chest=dict(rz=3), Head=dict(rz=3)))
    A.append(a)

    a = Anim("death", 30, end="Hold", stopped="PlayTillEnd")
    lie = P["lie"]
    limp = dict(hips=(hx, hy, -10), chest=2, neck=4, head=16, tail=(-8, 0, 8, 6), feet={"Fore": (hx - 5.0 * k, hy - 3.2 * k, 50), "Hind": (hx + 1.4 * k, hy - 3.6 * k, 40)})
    a.key(0, S.pose())
    a.key(9, S.pose(hips=(hx, hy + 0.5 * k, -16), chest=2, neck=-4, head=18, tail=(-6, 10, 20, 12), roll=(28, hy + 0.8 * k)))
    a.key(18, S.pose(**limp, roll=(94, lie + 0.4 * k)))
    a.key(23, S.pose(**limp, roll=(84, lie + 0.25 * k)))
    a.key(29, S.pose(**limp, roll=(88, lie)))
    A.append(a)
    return A
