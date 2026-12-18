"""Rigs and animations of the squamates (make_squamates.py): the western rattlesnake, the western fence lizard and the two horned
lizards. Real sizes in model units (16 per block = 1 m), the head toward -x, the entity's client size near 1.

    snake(horns=False)      a chain of 23 overlapping body boxes (neck, b1..b20, t1, t2) plus head, crown, snout, jaw, tongue and a
                            three-segment rattle, rooted at mid-body; idle = the resting coil (coil_spec), plus
                            walk (lateral undulation, a wave travelling to the tail), rattle (coil, neck raised in an S, the
                            rattle buzzing), attack (the front third straightens in a strike, the jaw drops), sleep, hurt, die
    fencelizard()           body, head, snout, a three-box tail and splayed legs (upper, lower, foot plate); idle, walk, run
                            (the walk played fast), pushup (the territorial display), bask, hurt, die (on its back)
    hornedlizard(kind)      a flat round body with a lateral fringe (two rows on the coast species), crown of six horns (long
                            on the coast horned lizard, stubby on the desert one), short tail and legs; the lizards' animations
Each returns (Model, [Anim]).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_squamates_lib import Anim, Model, fk  # noqa: E402

Z = 8.0  # the body's centre line (z), as vanilla's shapes

# ------------------------------------------------------------------------------------------------ rattlesnake

SNAKE_DENS = 8       # a placeholder: make_squamates.DENS sets each shape's one density before packing
N_BODY = 24          # body boxes, neck to tail tip: each loop of the coil reads as one tube, not a ring of bricks
SEG_L = 1.0          # box length; neighbours overlap by about 30 % (OV)
OV = 0.35          # round 3: a longer overlap (35 %), so no gap or step shows on the outside of a turn
HEAD_L = 1.12
CHAIN = ["neck"] + [f"b{i}" for i in range(1, N_BODY - 2)] + ["t1", "t2"]   # head side first
ROOT = CHAIN[N_BODY // 2]


def _width(f):
    """Body width along the body (f 0 = neck, 1 = tail tip), in units: a slim neck, the thickest third about 1/8 of the coil's
    width (real rattlesnakes are 1/8 to 1/10: the coordinator's round 2 look), tapering hard to the rattle."""
    if f < 0.25:
        return 0.27 + 0.11 * (f / 0.25) ** 0.8          # the neck about 70 % of the body, so the head reads as a broad triangle
    if f < 0.64:
        return 0.38
    return 0.38 - 0.15 * ((f - 0.64) / 0.36)            # the last third tapering to 60 % at the rattle


SECTIONS = [(n, SEG_L, round(_width(i / (N_BODY - 1)) + (0.012 if i % 2 else 0.0), 3)) for i, n in enumerate(CHAIN)]


def snake(horns=False):
    m = Model(SNAKE_DENS)
    # place the sections along x, head at 0
    xs = {}
    x = HEAD_L - OV
    for i, (n, L, w) in enumerate(SECTIONS):
        xs[n] = (x, x + L, w)
        x += L - OV
    rattle_x = x
    total = rattle_x + 3 * 0.22
    ri = CHAIN.index(ROOT)

    def ybox(w, i):
        h = 0.8 * w
        y0 = 0.012 * (i % 2)  # alternate bottoms (and widths) a hair apart: no coplanar faces in the overlaps
        return y0, y0 + h

    def add_section(i):
        n = CHAIN[i]
        x0, x1, w = xs[n]
        y0, y1 = ybox(w, i)
        if i == ri:
            parent, jx = None, (x0 + x1) / 2
        elif i < ri:
            parent, jx = CHAIN[i + 1], x1 - OV / 2       # front chain: the joint at the end toward the parent (the tail side)
        else:
            parent, jx = CHAIN[i - 1], x0 + OV / 2
        extra = {"attach": {"Center": ((x0 + x1) / 2, (y0 + y1) / 2, Z)}} if i == ri else {}
        m.add(n, parent, (x0, x1, y0, y1, Z - w / 2, Z + w / 2), (jx, (y0 + y1) / 2, Z), s=i, **extra)

    add_section(ri)
    for i in range(ri - 1, -1, -1):
        add_section(i)
    for i in range(ri + 1, len(CHAIN)):
        add_section(i)
    # the rattle: three keratin segments, laterally flattened, tapering, chained so the tip can buzz (a neonate: one button)
    prev, x0 = "t2", rattle_x
    for k in range(3):
        h, wd = 0.24 - 0.04 * k, 0.15 - 0.022 * k
        n = f"rattle{k + 1}"
        m.add(n, prev, (x0, x0 + 0.25, 0.03 + 0.02 * k, 0.03 + 0.02 * k + h, Z - wd / 2, Z + wd / 2), (x0 + 0.02, 0.03 + 0.12, Z),
              part="rattle")
        prev, x0 = n, x0 + 0.22     # each segment 2 texels long at 8 per unit: room for its dark joint line
    # head (round 6, the coordinator: round 5's long two-box stack read as a snout). Measured from the top view of the head in
    # rattlesnake-southernpacific.jpg (photo px): jaw width 120, neck just behind it 72, head length 150, mid-body 115: jaw / neck
    # 1.7, head length / jaw width 1.25, jaw about the body's width. So one head box 0.46 wide (1.7 x the 0.27 neck) and 0.46 long,
    # 2 texels deep, plus a snout step 1 texel long, inset 1 texel each side and under a texel lower: 0.58 in all (round 5:
    # 1.12). The triangle is painted: the dark stripe from the eye back and down to the jaw corner, the pale lip line in front.
    m.add("head", "neck", (0.66, HEAD_L, 0.06, 0.3, Z - 0.23, Z + 0.23), (HEAD_L - 0.05, 0.18, Z), part="head")
    m.add("snout", "head", (0.54, 0.68, 0.06, 0.21, Z - 0.105, Z + 0.105), part="head")
    m.add("jaw", "head", (0.58, 1.06, 0.0, 0.08, Z - 0.17, Z + 0.17), (1.04, 0.05, Z), part="jaw")
    m.add("tongue", "head", (0.6, 0.9, 0.085, 0.11, Z - 0.05, Z + 0.05), (0.9, 0.1, Z), part="tongue")
    if horns:  # the sidewinder's raised supraocular scales, over the eyes
        for side, sg in (("L", 1), ("R", -1)):
            z0, z1 = (Z + 0.1, Z + 0.21) if sg > 0 else (Z - 0.21, Z - 0.1)
            m.add(f"horn{side}", "head", (0.72, 0.86, 0.28, 0.4, z0, z1), (0.79, 0.29, (z0 + z1) / 2), rot=(-14 * sg, 0, 0), part="horn")
    m.meta = {"length": total, "blotch_x": [(xs[n][0] + xs[n][1]) / 2 for n in CHAIN[1:-2]], "tail_x": xs["t1"][0]}
    return m, snake_anims(m)


def _arc(m):
    """Arc position (centre of each section, head = 0) and length per chain element."""
    out = {}
    for n in CHAIN:
        b = m.by[n]
        out[n] = ((b.box[0] + b.box[1]) / 2, b.box[1] - b.box[0] - OV)
    return out


def chain_pose(m, psi, pitch=None):
    """Joint rotations for absolute orientations: psi[name] (degrees about Y: the travel direction head->tail turned by psi) and
    pitch[name] (degrees about the segment's own Z after the yaw: positive tilts the tail-side end up, negative the head-side end).
    Each segment's absolute rotation is A = Ry(psi) Rz(pitch); its joint is A_parent^-1 A, written as the game's X, Y, Z Euler
    angles (subtracting angles would mix pitch into yaw once the parent is turned)."""
    from make_squamates_lib import ry as RY, rz as RZ
    pitch = pitch or {}
    pose = {}
    ri = CHAIN.index(ROOT)
    names = CHAIN + (["head"] if "head" in psi or "head" in pitch else [])
    A = {n: (RY(psi.get(n, 0)) @ RZ(pitch.get(n, 0)))[:3, :3] for n in names}
    for n in names:
        i = CHAIN.index(n) if n in CHAIN else -1
        par = "neck" if n == "head" else (None if i == ri else (CHAIN[i + 1] if i < ri else CHAIN[i - 1]))
        J = A[n] if par is None else A[par].T @ A[n]
        pose[n] = euler_xyz(J)
    return pose


def euler_xyz(R):
    """(rx, ry, rz) in degrees with R = Rx Ry Rz (the game's element order)."""
    b = math.asin(max(-1.0, min(1.0, R[0, 2])))
    c = math.atan2(-R[0, 1], R[0, 0])
    a = math.atan2(-R[1, 2], R[2, 2])
    return {"rx": math.degrees(a), "ry": math.degrees(b), "rz": math.degrees(c)}


def _settle(m, pose, centre=True):
    """Moves the root so the posed body sits on the ground (lowest point y = 0) and, with centre, its footprint centred on
    the model centre (8, 8): the entity's hitbox then covers the coil."""
    P = fk(m, pose)
    pts = np.concatenate(list(P.values()))
    r = pose.setdefault(ROOT, {})
    d = np.array([0.0, -pts[:, 1].min(), 0.0])
    if centre:
        d[0] = 8 - (pts[:, 0].min() + pts[:, 0].max()) / 2
        d[2] = 8 - (pts[:, 2].min() + pts[:, 2].max()) / 2
    # the root's offset is applied inside its own rotation: off = R^-1 d
    from make_squamates_lib import rx, ry, rz
    R = (rx(r.get("rx", 0)) @ ry(r.get("ry", 0)) @ rz(r.get("rz", 0)))[:3, :3]
    off = R.T @ d
    for k, v in zip(("ox", "oy", "oz"), off):
        r[k] = r.get(k, 0) + float(v)
    return pose


# The resting coil, from the photos: a mound, not a flat ring (round 4, the coordinator's read of run 35455: round 3's single
# ring with the tail in the middle read flat). Tail first: the tail tip near the middle with the rattle raised, a ground spiral
# out to the outer ring, then a whole second tier climbing onto the ring's inner half and lying on it, then the neck climbing
# onto that tier (the third level) and the head resting on the top, turned back out. Each leg is (turns, end radius, end
# height); radius and height ease along it. The body is about 1/8 of the coil's width; a tier is one body height (h) up. The
# segments take their yaw and pitch from the path's tangent at their arc position, so the FK chain follows it.
COIL = dict(r_tip=0.3, h=0.29, legs=((0.6, 0.98, 0), (0.9, 1.04, 0), (0.2, 0.76, 1), (0.85, 0.72, 1), (0.25, 0.5, 2)),
            neck_len=0.9, neck_rise=0.12, neck_in=0.6)


def _coil_path(tight=1.0):
    """The mound's centre line, tail tip first, in (x, y, z) units, reversed to head end first (see COIL)."""
    TAU = 2 * math.pi
    c = COIL

    def ss(u):
        u = np.clip(u, 0, 1)
        return u * u * (3 - 2 * u)

    th_all, r_all, y_all = [], [], []
    th0, r0, y0 = 0.0, c["r_tip"], 0.0
    for turns, r1, lvl in c["legs"]:
        y1 = lvl * c["h"]
        n = max(int(turns * 400), 8)
        u = np.linspace(0, 1, n, endpoint=False)
        th_all.append(th0 + TAU * turns * u)
        r_all.append(r0 + (r1 - r0) * ss(u))
        y_all.append(y0 + (y1 - y0) * ss(u))
        th0, r0, y0 = th0 + TAU * turns, r1, y1
    th, r, y = np.concatenate(th_all), np.concatenate(r_all), np.concatenate(y_all)
    pts = np.stack([r * np.cos(th), y, r * np.sin(th)], 1)
    end, d = pts[-1], pts[-1] - pts[-2]
    d /= np.linalg.norm(d)
    inward = -np.array([end[0], 0, end[2]]) / math.hypot(end[0], end[2])
    neck, n = [], 120
    for k in np.linspace(0, 1, n)[1:]:
        dirn = d * (1 - c["neck_in"] * k) + inward * c["neck_in"] * k
        dirn[1] = 0
        dirn /= np.linalg.norm(dirn)
        prev = neck[-1] if neck else end
        q = prev + dirn * (c["neck_len"] / (n - 1))
        q[1] = end[1] + c["neck_rise"] * ss(k * 1.3)
        neck.append(q)
    pts = np.concatenate([pts, np.array(neck)])
    pts[:, [0, 2]] /= tight
    return pts[::-1]           # head end first


def coil_spec(m, tight=1.0):
    """Absolute yaw and pitch of every segment (and the head) in the resting coil (see above)."""
    arc = _arc(m)
    s0 = arc[CHAIN[0]][0]
    S = {n: arc[n][0] - s0 for n in CHAIN}
    P = _coil_path(tight)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    v = np.concatenate([[0], np.cumsum(seg)])
    psi, pitch = {}, {}
    for n in CHAIN:
        i = int(np.clip(np.searchsorted(v, S[n]), 1, len(P) - 2))
        t = P[min(i + 6, len(P) - 1)] - P[max(i - 6, 0)]          # head -> tail
        t /= np.linalg.norm(t)
        psi[n] = math.degrees(math.atan2(-t[2], t[0]))
        pitch[n] = math.degrees(math.asin(max(-1, min(1, t[1]))))
    # unwrap the yaw so neighbours differ by small angles
    prev = None
    for n in CHAIN:
        if prev is not None:
            while psi[n] - psi[prev] > 180:
                psi[n] -= 360
            while psi[n] - psi[prev] < -180:
                psi[n] += 360
        prev = n
    pitch["t2"] = pitch.get("t2", 0) + 26    # the tail tip up out of the middle, the rattle on it (round 4: clear of the tier)
    pitch["t1"] = pitch.get("t1", 0) + 12
    psi["head"] = psi["neck"] + COIL_HEAD_TURN      # the S: the neck curls in over the middle, the head turns back out
    off = psi["head"]          # turn the whole coil so the head faces forward (-x): the entity looks where its head points
    psi = {k: v - off for k, v in psi.items()}
    pitch["head"] = 0
    return psi, pitch


COIL_HEAD_TURN = 70


def snake_pose(m, psi, pitch, rattle=True, centre=True):
    pose = chain_pose(m, psi, pitch)
    if rattle:  # the tail tip and rattle stand up out of the coil
        pose["rattle1"] = {"rz": 34}
        pose["rattle2"] = {"rz": 6}
    return _settle(m, pose, centre)


def coil_pose(m, neck_up=0.0, head_down=0.0, tight=1.0):
    psi, pitch = coil_spec(m, tight)
    if neck_up:   # the defensive S: b1 and the neck rise higher over the coil, the head level
        pitch.update({"b1": -6 - 0.6 * neck_up, "neck": -32 - 0.5 * neck_up, "head": 0})
    pitch["head"] += head_down
    return snake_pose(m, psi, pitch)


def straight_pose(m):
    return _settle(m, {}, centre=False)


def _copy(p):
    return {k: dict(v) for k, v in p.items()}


def snake_anims(m):
    anims = []
    rest = straight_pose(m)
    coil = coil_pose(m)
    # idle: the coil, breathing, the tongue flicked twice
    a = Anim("idle", 80, stopped="PlayTillEnd")
    for f in (0, 20, 32, 40, 60, 66, 79):
        p = _copy(coil)
        breath = 0.012 * math.sin(f / 80 * 2 * math.pi)
        ri = CHAIN.index(ROOT)
        for n in CHAIN[ri - 2:ri + 3]:
            p.setdefault(n, {})["oy"] = p[n].get("oy", 0) + breath
        out = f in (20, 60)
        p["tongue"] = {"ox": -0.42 if out else 0.0, "ry": 6 if f == 20 else (-6 if f == 60 else 0)}
        a.key(f, p)
    a.key(23, {"tongue": {"ox": -0.42, "ry": -6}}, partial=True)
    a.key(26, {"tongue": {"ox": -0.1, "ry": 0}}, partial=True)
    a.key(63, {"tongue": {"ox": -0.42, "ry": 6}}, partial=True)
    anims.append(a)
    # sleep: a tighter coil, the head down on the body, the tongue in
    sl = coil_pose(m, head_down=6, tight=1.06)
    a = Anim("sleep", 40, stopped="PlayTillEnd")
    for f in (0, 39):
        a.key(f, sl)
    anims.append(a)
    # walk: lateral undulation; psi = atan(a k cos(k s - w t)), the amplitude growing from the head to the mid-body
    arc = _arc(m)
    lam, amp = 6.4, 0.85
    kk = 2 * math.pi / lam
    a = Anim("walk", 40)
    for f in range(0, 40, 4):
        t = f / 40 * 2 * math.pi
        psi = {}
        for n in CHAIN:
            s = arc[n][0]
            taper = min(1.0, 0.35 + s / 5.0) * (1.0 if s < 12 else max(0.6, 1 - (s - 12) * 0.08))
            psi[n] = math.degrees(math.atan(amp * kk * math.cos(kk * s - t))) * taper
        p = chain_pose(m, psi)
        p["head"] = {"ry": -0.6 * psi["neck"]}
        p = _settle(m, p, centre=False)
        a.key(f, p)
    anims.append(a)
    # rattle: the coil, the neck raised in an S over the centre, the head level and facing out, the rattle buzzing
    rp = coil_pose(m, neck_up=30)
    a = Anim("rattle", 8)
    for f, s in ((0, 1), (2, -1), (4, 1), (6, -1)):
        p = _copy(rp)
        p["rattle1"] = dict(p["rattle1"], rx=9 * s)
        p["rattle2"] = dict(p.get("rattle2", {}), rx=7 * s)
        p["rattle3"] = dict(p.get("rattle3", {}), rx=6 * s)
        p["t2"] = dict(p["t2"], rx=3 * s)
        a.key(f, p)
    anims.append(a)
    # attack: from the raised S, the front third straightens forward (-x, where the entity faces) in a strike, the jaw drops,
    # then it draws back into the S
    a = Anim("attack", 16, end="Stop")
    a.key(0, rp)
    psi, pitch = coil_spec(m)
    psi.update({"b4": psi["b4"] * 0.6, "b3": psi["b3"] * 0.3, "b2": 0, "b1": 0, "neck": 0, "head": 0})
    pitch.update({"b4": 0, "b3": 6, "b2": 10, "b1": 12, "neck": 8, "head": 4})   # from the top loop, forward and down at the target
    strike = snake_pose(m, psi, pitch, centre=False)
    strike[ROOT].update(ox=rp[ROOT]["ox"], oz=rp[ROOT]["oz"])   # the coil stays put, only the front strikes
    strike["jaw"] = {"rz": 38}
    a.key(4, strike)
    a.key(7, dict(strike, jaw={"rz": 10}))
    a.key(15, rp)
    anims.append(a)
    # hurt: a flinch of the front third
    a = Anim("hurt", 10, end="Stop", stopped="Stop")
    a.key(0, {"neck": {"ry": 0}, "b1": {"ry": 0}, "head": {"ry": 0}})
    a.key(3, {"neck": {"ry": 28}, "b1": {"ry": 16}, "head": {"ry": -12}})
    a.key(9, {"neck": {"ry": 0}, "b1": {"ry": 0}, "head": {"ry": 0}})
    anims.append(a)
    # die: limp in a loose S, the mid-body rolled belly up, the mouth a little open
    psi = {n: 28 * math.sin(arc[n][0] / 4.5) for n in CHAIN}
    p = chain_pose(m, psi)
    ri = CHAIN.index(ROOT)
    roll = {ROOT: 165}
    for k, r in ((1, -22), (2, -24), (3, -22), (4, -18), (5, -14)):
        roll[CHAIN[ri - k]] = r
        roll[CHAIN[ri + k]] = r
    for n, r in roll.items():
        p[n]["rx"] = r
    p["jaw"] = {"rz": 16}
    p = _settle(m, p, centre=False)
    a = Anim("die", 20, end="Hold", stopped="Stop")
    a.key(0, coil)
    a.key(19, p)
    anims.append(a)
    return anims


# ------------------------------------------------------------------------------------------------ lizards

LIZARD_DENS = 7      # a placeholder: make_squamates.DENS sets each shape's one density before packing


def _legs(m, parent, front, rear):
    """Splayed lizard legs: the upper leg out sideways from the body (the elbow or knee well out), a short lower leg down to the
    ground and a flat foot turned out (front: forward and out, rear: out and back), so they read as a lizard's sprawl, not
    posts. front/rear: dict(x, y0, y1, z_in, z_out, lw, lower=(x0, x1, y0), foot=(x0, x1, zw), turn=degrees)."""
    for tag, g in (("F", front), ("B", rear)):
        for side, s in (("L", 1), ("R", -1)):
            def zz(a, b):
                return (Z + a, Z + b) if s > 0 else (Z - b, Z - a)
            x0, x1 = g["x"]
            z0, z1 = zz(g["z_in"], g["z_out"])
            jz = Z + s * g["z_in"]
            up = m.add(f"{tag}{side}upper", parent, (x0, x1, g["y0"], g["y1"], z0, z1), ((x0 + x1) / 2, (g["y0"] + g["y1"]) / 2, jz), part="leg")
            lx0, lx1, ly0 = g["lower"]
            lz0, lz1 = zz(g["z_out"] - g["lw"], g["z_out"])
            lo = m.add(f"{tag}{side}lower", up.name, (lx0, lx1, ly0, g["y1"] - 0.02, lz0, lz1),
                       ((lx0 + lx1) / 2, g["y1"] - 0.04, (lz0 + lz1) / 2), part="leg")
            fx0, fx1, fw = g["foot"]
            zc = g["z_out"] - g["lw"] / 2 + fw * 0.25          # the foot reaches a little further out than the leg
            fz0, fz1 = zz(zc - fw / 2, zc + fw / 2)
            # painted at 4x so the toes can be cut out of it (make_squamates_paint.cut_toes): the palm by the leg, the toes fanning
            # outward from it
            fh = g.get("fh", 0.03)
            m.add(f"{tag}{side}foot", lo.name, (fx0, fx1, 0.0, fh, fz0, fz1), ((lx0 + lx1) / 2, fh, (lz0 + lz1) / 2),
                  rot=(0, g.get("turn", 0) * s, 0), part="foot", toes=((lz0 + lz1) / 2, s))


def _centre_shift(m):
    """x shift that puts the lizard's middle (head tip to tail tip) on the entity's origin, x 8: built from x 0, the models
    sat 0.4 block in front of their own hitbox, so the rig's cameras aimed at bare sand (run 19885)."""
    lo = min(b.box[0] for b in m.boxes)
    hi = max(b.box[1] for b in m.boxes)
    return round(8 - (lo + hi) / 2, 4)


def fencelizard():
    m = Model(LIZARD_DENS)
    # round 2b: the body held low between splayed legs, the head bigger so the 1-texel eye has a rim, the tail tapering in four
    # steps to a point
    # round 4 (one grid, 7 per unit): the body one box, 7 texels long, 3 wide (a midline row and one each side) and 2 high; the
    # round 2b mid-body cap was under half a texel proud at this grid and only added lit ledges (FAUNA checklist 10, plate piles)
    # round 5: 8.5 per unit, the back 8 texel rows long and 4 wide (z +-0.222), so each chevron is a V across the spine
    m.add("body", None, (0.55, 1.55, 0.06, 0.345, Z - 0.222, Z + 0.222), (1.06, 0.19, Z), part="body",
          attach={"Center": (1.06, 0.19, Z)})
    # round 5 (the coordinator: "a long flat box"): a wedge measured from fencelizard-male-dorsal.jpg (photo px: head 220 long,
    # snout to shoulder 360, so the head is 0.6 of it; the head 130 deep at its rear, 0.59 of its length): the head 0.33 long
    # with the shoulder at 0.75, 0.21 deep; the snout one voxel (1/8.5) lower than the head's top and half a voxel in each side
    m.add("head", "body", (0.33, 0.6, 0.08, 0.29, Z - 0.125, Z + 0.125), (0.58, 0.18, Z), part="head")
    m.add("snout", "head", (0.2, 0.36, 0.08, 0.18, Z - 0.07, Z + 0.07), part="head")
    m.add("tail1", "body", (1.5, 2.08, 0.06, 0.24, Z - 0.115, Z + 0.115), (1.54, 0.15, Z), part="tail")
    m.add("tail2", "tail1", (2.02, 2.56, 0.04, 0.18, Z - 0.08, Z + 0.08), (2.05, 0.11, Z), part="tail")
    m.add("tail3", "tail2", (2.5, 3.04, 0.02, 0.12, Z - 0.052, Z + 0.052), (2.53, 0.07, Z), part="tail")
    m.add("tail4", "tail3", (2.98, 3.52, 0.0, 0.06, Z - 0.026, Z + 0.026), (3.01, 0.03, Z), part="tail")
    _legs(m, "body",
          # round 6 (the coordinator: flat plates wider than the toes would make them): the feet 30 % narrower and a little
          # thicker, the toes painted on them (make_squamates_paint.fencelizard_skin)
          dict(x=(0.7, 0.8), y0=0.12, y1=0.21, z_in=0.18, z_out=0.5, lw=0.08, lower=(0.71, 0.79, 0.02), foot=(0.6, 0.84, 0.126), turn=28,
               fh=0.045),
          dict(x=(1.42, 1.54), y0=0.11, y1=0.22, z_in=0.18, z_out=0.58, lw=0.09, lower=(1.43, 1.53, 0.02), foot=(1.4, 1.74, 0.14), turn=48,
               fh=0.045))
    m.meta = {"length": 3.52, "shift_x": _centre_shift(m)}
    return m, lizard_anims(m, pushup=True)


def hornedlizard(kind):
    coast = kind == "coast"
    m = Model(LIZARD_DENS)
    # round 2b: a flat, round pancake: a low wide body with narrower caps front, back and on top for the oval; the body
    # painted at 1.4x so the paired blotches, their pale rear edges and the pale spine stripe each get whole texels
    # round 3: about 28 % flatter and 6 % wider than round 2 (a pancake, not a brick)
    m.add("body", None, (0.52, 1.7, 0.04, 0.19, Z - 0.47, Z + 0.47), (1.1, 0.12, Z), part="body",
          attach={"Center": (1.1, 0.12, Z)})
    m.add("bodyW", "body", (0.7, 1.52, 0.04, 0.155, Z - 0.58, Z + 0.58), part="body")    # the widest, lowest step
    m.add("bodyN", "body", (0.42, 1.8486, 0.04, 0.21, Z - 0.357, Z + 0.357), part="body")   # the dome: 10 x 5 texels at 7 per unit
    # the fringe: a row of small pale pointed scales along each side at the belly edge, each a tiny box turned 45 degrees so it
    # shows a point outward (round 3: the painted serrated plank read as a solid pale plank in game)
    n_sp = 6 if coast else 5
    for side, sg in (("L", 1), ("R", -1)):
        for k in range(n_sp):
            xc = 0.72 + k * (0.78 / (n_sp - 1))
            zc = Z + sg * (0.6 - 0.035 * abs(k - (n_sp - 1) / 2))      # following the body's oval
            m.add(f"spike{side}{k}", "body", (xc - 0.04, xc + 0.04, 0.05, 0.1, zc - 0.04, zc + 0.04), rot=(0, 45, 0), part="spike")
    m.add("head", "body", (0.1, 0.56, 0.05, 0.28, Z - 0.29, Z + 0.29), (0.52, 0.15, Z), part="head")
    sn = (0.0, 0.17, 0.07, 0.23, Z - 0.19, Z + 0.19) if coast else (0.03, 0.15, 0.07, 0.22, Z - 0.21, Z + 0.21)
    m.add("snout", "head", sn, part="head")
    # the crown: the long occipital pair standing up and back from the rear of the head, the temporal horns fanning out
    # either side of them, all along the head's back edge, so they read as one crest behind the head
    # round 6 (the coordinator: long pale sticks fanned up read as a bristle brush): measured on hornedlizard-coast-top.jpg (photo
    # px: head 150 long, the occipital pair 75 pointing straight back, the temporals 85 back and out), so horn / head 0.5-0.57 on
    # the coast species (round 5: 0.65, pitched 30 degrees up); the desert species' horns are stubs, about 0.3 of the head. All
    # point back along the body, lifted only 6-10 degrees.
    hl = 0.46                              # the head box's length
    occ = 0.5 + (0.5 if coast else 0.3) * hl
    tem = 0.46 + (0.57 if coast else 0.35) * hl
    for side, s in (("L", 1), ("R", -1)):
        def zz(a, b):
            return (Z + a, Z + b) if s > 0 else (Z - b, Z - a)
        z0, z1 = zz(0.04, 0.12)
        m.add(f"occ{side}", "head", (0.5, occ, 0.2, 0.27, z0, z1), (0.52, 0.235, (z0 + z1) / 2), rot=(0, -4 * s, 8), part="horn")
        z0, z1 = zz(0.15, 0.22)
        m.add(f"tem{side}", "head", (0.46, tem, 0.18, 0.25, z0, z1), (0.48, 0.215, (z0 + z1) / 2), rot=(0, -24 * s, 10), part="horn")
        z0, z1 = zz(0.23, 0.29)
        m.add(f"tem2{side}", "head", (0.4, tem - 0.06, 0.14, 0.2, z0, z1), (0.42, 0.17, (z0 + z1) / 2), rot=(0, -46 * s, 6), part="horn")
    m.add("tail1", "body", (1.74, 2.2, 0.04, 0.16, Z - 0.14, Z + 0.14), (1.78, 0.1, Z), part="tail")
    m.add("tail2", "tail1", (2.14, 2.56, 0.02, 0.09, Z - 0.065, Z + 0.065), (2.17, 0.055, Z), part="tail")
    _legs(m, "body",
          dict(x=(0.62, 0.74), y0=0.08, y1=0.17, z_in=0.44, z_out=0.74, lw=0.09, lower=(0.63, 0.73, 0.02), foot=(0.54, 0.8, 0.17), turn=28),
          dict(x=(1.46, 1.58), y0=0.07, y1=0.18, z_in=0.44, z_out=0.8, lw=0.1, lower=(1.47, 1.57, 0.02), foot=(1.42, 1.74, 0.19), turn=48))
    m.meta = {"length": 2.56, "shift_x": _centre_shift(m)}
    return m, lizard_anims(m, pushup=False)


def _gait(phase, swing=32, lift=14):
    """(ry, rx) of an upper leg (left side) at gait phase 0..1: forward swing with the foot lifted, then the push back planted."""
    if phase < 0.5:     # swing forward
        u = phase / 0.5
        ry = swing * (1 - 2 * u)          # +swing (back) -> -swing (forward)
        rx = -lift * math.sin(math.pi * u)
    else:               # stance: drawn back along the ground
        u = (phase - 0.5) / 0.5
        ry = -swing + 2 * swing * u
        rx = 0.0
    return -ry, rx      # left legs point +z: ry > 0 swings the foot back, so forward is negative


def lizard_anims(m, pushup):
    anims = []
    legs = [b.name for b in m.boxes if b.name.endswith("upper")]
    tails = [n for n in ("tail1", "tail2", "tail3", "tail4") if n in m.by]
    # the resting sprawl (round 2c): the upper arm out and back from the shoulder, the forearm and hand turned forward again; the
    # thigh out and forward from the hip, the shin and foot turned back; seen from above, a lizard's bent limbs, not posts
    sprawl = {}
    for n in legs:
        sg = 1 if n[1] == "L" else -1
        front = n[0] == "F"
        sprawl[n] = {"ry": (26 if front else -30) * sg}
        sprawl[n.replace("upper", "lower")] = {"ry": (-34 if front else 40) * sg}
    a = Anim("idle", 60, stopped="PlayTillEnd")
    for f, hy, hz, br in ((0, 0, 0, 0), (15, 8, -4, 0.006), (30, 0, 0, 0), (45, -6, 3, 0.006), (59, 0, 0, 0)):
        a.key(f, {"head": {"ry": hy, "rz": hz}, "body": {"oy": br}, tails[0]: {"ry": hy * 0.4}, **sprawl})
    anims.append(a)
    # walk: diagonal pairs (front left with back right), the body and tail swinging against the legs
    a = Anim("walk", 20)
    for f in range(0, 20, 2):
        ph = f / 20
        p = {"body": {"ry": 7 * math.sin(2 * math.pi * ph)}, "head": {"ry": -6 * math.sin(2 * math.pi * ph)}}
        for i, t in enumerate(tails):
            p[t] = {"ry": -10 * math.sin(2 * math.pi * ph - 0.9 * (i + 1))}
        for n in legs:
            front, left = n[0] == "F", n[1] == "L"
            lp = (ph + (0.0 if front == left else 0.5)) % 1
            ry, rx = _gait(lp)
            if not left:
                ry, rx = -ry, -rx
            p[n] = {"ry": ry, "rx": rx}
        a.key(f, p)
    anims.append(a)
    if pushup:  # the fence lizard's display: the front pushed up on straightened arms, twice, the throat shown
        a = Anim("pushup", 30, end="Stop")
        up = {"body": {"oy": 0.07, "rz": -11}, "head": {"rz": 6}, "FLupper": {"oy": -0.1, "rx": 8}, "FRupper": {"oy": -0.1, "rx": -8},
              "BLupper": {"oy": -0.04}, "BRupper": {"oy": -0.04}, tails[0]: {"rz": 8}}
        down = {k: {kk: 0 for kk in v} for k, v in up.items()}
        for f, p in ((0, down), (6, up), (12, down), (18, up), (24, down), (29, down)):
            a.key(f, p)
        anims.append(a)
    # bask: pressed flat on the warm rock, legs splayed, the head resting
    bask = {"body": {"oy": -0.07}, "head": {"rz": 5}, tails[0]: {"oy": -0.02}}
    for n in legs:
        s = 1 if n[1] == "L" else -1
        bask[n] = {"oy": 0.06, "rx": -10 * s, "ry": (-14 if n[0] == "F" else 18) * s}
    a = Anim("bask", 20, stopped="PlayTillEnd")
    a.key(0, bask)
    a.key(19, bask)
    anims.append(a)
    a = Anim("hurt", 8, end="Stop", stopped="Stop")
    a.key(0, {"body": {"ry": 0}, "head": {"ry": 0}})
    a.key(2, {"body": {"ry": 12, "oy": 0.03}, "head": {"ry": -14}})
    a.key(7, {"body": {"ry": 0, "oy": 0}, "head": {"ry": 0}})
    anims.append(a)
    # die: on its back, the legs in the air (rolled about the body's long axis)
    a = Anim("die", 16, end="Hold", stopped="Stop")
    a.key(0, {"body": {"rx": 0, "oy": 0}})
    a.key(15, {"body": {"rx": 178}, "head": {"rz": -10}})
    anims.append(a)
    return anims


# ------------------------------------------------------------------------------------------------ juveniles

def _subtree(m, name):
    out = [name]
    for c in m.children(name):
        out += _subtree(m, c.name)
    return out


def _scale(m, names, k, about):
    """Scales the boxes and joints of `names` about the point `about` (geometry only: the uv rectangles stay, so a juvenile
    shares its adult's skin, the scaled parts' texels a little larger or smaller)."""
    a = np.array(about, float)
    for n in names:
        b = m.by[n]
        lo = a + (np.array(b.box[0::2]) - a) * k
        hi = a + (np.array(b.box[1::2]) - a) * k
        b.box = [lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]]
        b.joint = tuple(a + (np.array(b.joint) - a) * k)


def juvenile(builder, *args):
    """A juvenile's own proportions (defect checklist 8): the head a third bigger, the snake's rattle a single button, the
    horned lizard's horns short stubs. Returns (Model, anims) like the adult builders; copy the adult's uv in after packing."""
    m, _ = builder(*args)
    m.meta["young"] = True       # the painters give the young one dark-mid eye texel (methodology review 5)
    hb = m.by["head"]
    rear = (hb.box[1] - 0.05, hb.box[2], Z)
    _scale(m, _subtree(m, "head"), 1.32, rear)
    if "rattle2" in m.by:   # the neonate's single button: the rest of the rattle shrunk to nothing visible
        _scale(m, _subtree(m, "rattle1"), 0.8, m.by["rattle1"].joint)
        _scale(m, _subtree(m, "rattle2"), 0.05, m.by["rattle2"].joint)
        return m, snake_anims(m)
    for n in [b.name for b in m.boxes if b.meta.get("part") == "horn" and b.name != "head"]:
        _scale(m, [n], 0.45, m.by[n].joint)
    return m, lizard_anims(m, pushup="pushup" in [a.code for a in builder(*args)[1]])
