"""The equid body, built the way vanilla builds its hooved animals (fauna rework 2026-12-21, docs/reviews/graphics/equids-f3.md).

Round 2 bent this rig toward smooth, flush, one-width boxes and the horse stalled at 3.6: one deep rectangle on posts, the neck
low, the head hanging in front of the chest. Vanilla's elk and moose do the opposite, and this follows them:

  * masses tilted against each other: the hindquarters falling to the tail, the barrel, a chest with a breast, each at its own
    angle; a croup cap rounding the rump; the barrel wider than the chest and the hindquarters (the spring of rib) under the
    saddle's flaps;
  * the shoulder blade and the hip as real slabs lying over the trunk, tilted, wider than the leg below, proud by about a voxel
    (vanilla's moose: 3 thick, proud of a 9-10 wide trunk);
  * legs in parts with visible joints: a muscular forearm tapering to a flat knee, a fine cannon, a fetlock bump, a sloped
    pastern and a hoof; behind, the thigh, a gaskin sloping back to a pointed hock, the cannon upright;
  * a deep neck rising from the withers in two boxes, each narrower than the one behind it, ending at a poll carried high;
  * a head of angled pieces: forehead, a round jowl, a narrower face, the soft muzzle, the chin, thin ears splayed outward.

The element names that the animations (make_equid_anim.py), the tack frames (make_equid_rig.add_tack_frames) and the entity
numbers (make_equid.stats) use are kept: Origin, BodyRear, Barrel, BodyChest, Neck, Neck2, HeadJoint, Skull, Nose, Jaw, the
ears and eyes, the leg chain (Shoulder, ArmUp ... Front Hoof1; Haunch, LegUp Taper ... Hind Hoof1), TailRoot and Tail.
"""
import math

import numpy as np


def Z(w, at=0.0):
    return (at - w / 2, at + w / 2)


def rot2(v, deg, about):
    a = math.radians(deg)
    x, y = v[0] - about[0], v[1] - about[1]
    return [about[0] + x * math.cos(a) - y * math.sin(a), about[1] + x * math.sin(a) + y * math.cos(a), v[2]]


def horse_body(R, P):
    """Builds the body into rig R from the species' parameters P (make_equid_rig.SPECIES); returns the landmarks."""
    sx, sy, sl, kz, kt, hs = P["sx"], P["sy"], P["sl"], P["kz"], P["kt"], P["hs"]
    tw = P["tack_w"] * kz                   # the width where the saddle's flaps and the bags hang
    lz = P["leg_z"] * kz
    XW = -7.25                               # the withers' x

    def X(x):                                # the trunk's length scale about the withers
        return XW + (x - XW) * sx

    def Y(y):                                # trunk depth above the belly line (14.5), leg length below it
        return 14.5 * sl + (y - 14.5) * sy if y >= 14.5 else y * sl

    def XR(r):
        return (X(r[0]), X(r[1]))

    def LX(r, c):                            # a leg box's fore-and-aft extent, its bone thickness kt about the line c
        return (c + (r[0] - c) * kt, c + (r[1] - c) * kt)

    def LZ(w, at):
        return Z(w * kt, at)

    S45 = math.sqrt(0.5)

    def _rx(d):
        c, s_ = math.cos(math.radians(d)), math.sin(math.radians(d))
        return np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])

    def _ry(d):
        c, s_ = math.cos(math.radians(d)), math.sin(math.radians(d))
        return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])

    def _rz(d):
        c, s_ = math.cos(math.radians(d)), math.sin(math.radians(d))
        return np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])

    def turned(name, parent, c, s, M, hide=()):
        """A leaf box of size s centred on world c, its axes the columns of the world rotation M (the game turns X @ Y @ Z, in
        the parent's frame; every ancestor turns about z only)."""
        Pz = R.world(parent)["rz"]
        L = _rz(-Pz) @ M
        b = math.asin(max(-1.0, min(1.0, L[0][2])))
        cz = math.atan2(-L[0][1], L[0][0])
        a = math.atan2(-L[1][2], L[2][2])
        a, b, cz = (math.degrees(v) for v in (a, b, cz))
        assert np.allclose(_rx(a) @ _ry(b) @ _rz(cz), L, atol=1e-6), name
        R.box(name, parent, (c[0] - s[0] / 2, c[0] + s[0] / 2), (c[1] - s[1] / 2, c[1] + s[1] / 2), (c[2] - s[2] / 2, c[2] + s[2] / 2),
              rz=cz + Pz, pivot=tuple(c), rx=a, ry=b, faces=set(hide) or True)

    def plate(name, parent, ctr, ex, sx, sy, t, g, surf, c0, dx, dy, a):
        """(f3 run 7: the shoulder and hip "planks laid on a barrel", their edges pale lines, their corners standing off): a muscle
        plate sunk into the trunk so only its front lower part stands proud. ctr: the outer face's centre (x, y) over the trunk
        face at `surf` across, on side g; ex: the plate's +x in world xy (toward its sunk rear edge), its +y (toward its sunk top)
        a quarter turn on. The outer face stands c0 proud at its centre and falls dx from the front edge to the rear and dy from
        the lower edge to the top, so the rear and top edges lie under the trunk's surface and the front lower corner stands
        c0 + dx/2 + dy/2 proud (at most 0.5). The front, lower and rear edges are rolled at 45 degrees by planks a wide
        ("<name> Roll", "<name> Foot", "<name> Rear"), the whales' rolled slabs; the top lies under the surface."""
        e_x = np.array([ex[0], ex[1], 0.0]) / math.hypot(*ex)
        e_y = np.array([-e_x[1], e_x[0], 0.0])
        M = np.column_stack([e_x, e_y, [0.0, 0.0, 1.0]]) @ _rx(-g * math.degrees(math.atan2(dy, sy))) @ _ry(g * math.degrees(math.atan2(dx, sx)))
        n_out = g * M[:, 2]
        C = np.array([ctr[0], ctr[1], g * surf]) + n_out * (c0 - t / 2)
        inner = "north" if g > 0 else "south"
        turned(name, parent, C + M @ np.array([0.0, a / 2, 0.0]), (sx - 2 * a, sy - a, t), M)
        th = a * S45 + 0.25
        zo = g * (t / 2 - a / 2) - g * S45 * th / 2
        turned(name + " Roll", parent, C + M @ np.array([-sx / 2 + a / 2 + S45 * th / 2, a / 2, zo]), (a / S45, sy - a, th),
               M @ _ry(-g * 45.0), hide=(inner,))
        turned(name + " Foot", parent, C + M @ np.array([0.0, -sy / 2 + a / 2 + S45 * th / 2, zo]), (sx - 2 * a, a / S45, th),
               M @ _rx(g * 45.0), hide=(inner,))
        turned(name + " Rear", parent, C + M @ np.array([sx / 2 - a / 2 - S45 * th / 2, a / 2, zo]), (a / S45, sy - a, th),
               M @ _ry(g * 45.0), hide=(inner,))


    def rolled(name, parent, x, y, z, rz=0.0, pivot=None, faces=True, edges=(), point=None, front=None):
        """(f3 run 6: "the trunk is a sharp-cornered box"): a trunk box with its edges rolled off, the whales' octagon. The box is
        cut short at each rolled edge; a narrower cap fills the middle back to the old line; on each side a plank whose outer
        face runs across the cut corner fills it, a*sin(angle)+0.25 thick, its back inside the box (the faces under it kept).
          edges: (u, a, at, cap, t0, t1) for the long edges: u = +1 the upper ("<name> Top", "L <name> Roof"), -1 the lower
            ("<name> Under", "L <name> Bilge"); the cut runs from `a` down the side to `at` in across the top (45 degrees when
            equal); t0, t1 shorten the cap and planks at the front and the back.
          front: (a, angle, plank name) for the front vertical edges: the box starts a*tan(angle) further back, a narrower
            "<name> Front" fills the middle, and a plank on each side ("L <plank name>") runs from `a` in on the front to
            a*tan(angle) back on the side. (f3 run 4 laid these planks inside the box, whose corner stayed: a narrow strip.)
          point: the lower front edge across the body rolled the same way ("<name> Point"), this half wide.
        The box keeps its old rotation origin, so the animations turn it as before."""
        hw = (z[1] - z[0]) / 2
        up = sum(e[1] for e in edges if e[0] > 0)
        lo = sum(e[1] for e in edges if e[0] < 0)
        fb = front[0] * math.tan(math.radians(front[1])) if front else 0.0
        pv = tuple(pivot) if pivot is not None else ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, 0.0)
        R.box(name, parent, (x[0] + fb, x[1]), (y[0] + lo, y[1] - up), z, rz=rz, pivot=pv, faces=faces, origin=pv)

        def put(nm, c, s, rx=0.0, ry=0.0, turn=0.0, hide=()):
            w = rot2(c, rz, pv) if rz else list(c)
            R.box(nm, name, (w[0] - s[0] / 2, w[0] + s[0] / 2), (w[1] - s[1] / 2, w[1] + s[1] / 2), (w[2] - s[2] / 2, w[2] + s[2] / 2),
                  rz=rz + turn, pivot=tuple(w), rx=rx, ry=ry, faces=set(hide) or True)
        for u, a, at, cap, t0, t1 in edges:
            t0 = max(t0, fb, a if (point is not None and u < 0) else 0.0)
            L_ = math.hypot(a, at)
            th = a * at / L_ + 0.25
            x0, x1 = x[0] + t0, x[1] - t1
            ye = y[1] if u > 0 else y[0]
            if cap:
                put(name + (" Top" if u > 0 else " Under"), ((x0 + x1) / 2, ye - u * (a + 0.3) / 2, 0.0), (x1 - x0 + 0.06, a + 0.3, 2 * (hw - at)),
                    hide=("down" if u > 0 else "up",))
            for s_, g in (("L", 1), ("R", -1)):
                c = ((x0 + x1) / 2, ye - u * (a / 2 + th / 2 * at / L_), g * (hw - at / 2 - th / 2 * a / L_))
                put("%s %s %s" % (s_, name, "Roof" if u > 0 else "Bilge"), c, (x1 - x0 + 0.1, L_, th), rx=-g * u * math.degrees(math.atan2(at, a)),
                    hide=("north" if g > 0 else "south",))
        if front:
            fa, fang, pn = front
            y0f, y1f = y[0] + (lo if point is not None else 0.0), y[1]
            put(name + " Front", (x[0] + (fb + 0.3) / 2, (y0f + y1f) / 2, 0.0), (fb + 0.3, y1f - y0f, 2 * (hw - fa)), hide=("east",))
            L_ = math.hypot(fa, fb)
            th = fa * fb / L_ + 0.25
            y0b, y1b = y[0] + lo, y[1] - up
            for s_, g in (("L", 1), ("R", -1)):
                c = (x[0] + fb / 2 + th / 2 * fa / L_, (y0b + y1b) / 2, g * (hw - fa / 2 - th / 2 * fb / L_))
                put(s_ + " " + pn, c, (th, y1b - y0b, L_), ry=g * fang, hide=("east",))
        if point is not None:
            th = lo * S45 + 0.25
            c = (x[0] + lo / 2 + th / 2 * S45, y[0] + lo / 2 + th / 2 * S45, 0.0)
            put(name + " Point", c, (th, lo / S45, 2 * min(point, hw - (front[0] if front else 0.0))), turn=45.0, hide=("east",))

    def limb(name, parent, x, y, z, rz=0.0, pivot=None, lines=()):
        """(f3 run 8: "every leg a stack of boxes stepping in and out at each joint"): a leg box whose front and back outline
        tapers: the box is the narrow core, and each line ((x top, y top), (x bottom, y bottom), side) is a plank whose outer
        face lies on the line, laid against the core (side +1 the front, the core behind it; -1 the back). Planks are leaves,
        "<name> T0" ...; the box keeps its rotation origin (pivot, or its centre)."""
        pv = tuple(pivot) if pivot is not None else ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)
        R.box(name, parent, x, y, z, rz=rz, pivot=pv, origin=pv)
        for i, (pt, pb, side) in enumerate(lines):
            L_ = math.hypot(pt[0] - pb[0], pt[1] - pb[1])
            th = math.atan2(pb[0] - pt[0], pt[1] - pb[1])
            gap = abs(pt[0] - pb[0]) * math.cos(th) + 0.25
            c = ((pt[0] + pb[0]) / 2 + side * math.cos(th) * gap / 2, (pt[1] + pb[1]) / 2 + side * math.sin(th) * gap / 2, (z[0] + z[1]) / 2)
            w = rot2(c, rz, pv) if rz else list(c)
            R.box("%s T%d" % (name, i), name, (w[0] - gap / 2, w[0] + gap / 2), (w[1] - L_ / 2, w[1] + L_ / 2),
                  (w[2] - (z[1] - z[0]) / 2 + 0.02, w[2] + (z[1] - z[0]) / 2 - 0.02), rz=rz + math.degrees(th), pivot=tuple(w))

    def rounded(name, parent, x, y, z, c, lines=()):
        """A joint (knee, hock, fetlock) as an octagon from the side: the box cut c short at top and bottom, a "<name> Cap"
        c narrower at the front and the back restores the height, and its four corners rolled by 45 degree planks; lines adds
        tapers as in limb()."""
        f, b = x
        y0, y1 = y
        corners = (((f + c, y1), (f, y1 - c), 1), ((f, y0 + c), (f + c, y0), 1), ((b - c, y1), (b, y1 - c), -1), ((b, y0 + c), (b - c, y0), -1))
        limb(name, parent, x, (y0 + c, y1 - c), z, lines=tuple(lines) + corners)
        R.box(name + " Cap", name, (f + c, b - c), y, (z[0] + 0.02, z[1] - 0.02))

    top = Y(P.get("chest_top", 26.8))
    R.joint("Origin", None, (0, 0, 0))
    # ---- trunk. BodyRear (the hindquarters) is the root body the gaits move; the barrel, the chest and the neck hang from it
    # (f3 run 1, the coordinator: "a straight-sided box; the back a flat line, the belly a straight line, no barrel". The top
    # line now rises to the withers, dips behind them under the saddle, rises over the loin to the point of the croup and falls
    # to the tail; the underline drops behind the elbow to the girth, runs deepest under the middle and rises to the stifle)
    dip = P.get("back_dip", 0.8) * sy
    roof = P.get("roof_a", 1.5) * kz                # (f3 run 6) the back's rolled edges, the cut across the top
    # where no taller neighbour stands beside the cap (the croup, the chest), the cut down the side stays within the 1.5 texel
    # step vanilla allows a box on a box (stepcheck), so the roll is flatter there
    rv = min(0.74, roof)
    # the hindquarters (the root body the gaits move), its rear falling to the buttock
    rt, ra = top - P.get("rear_top", 0.45) * sy, P.get("rear_ang", 13.0)
    R.box("BodyRear", "Origin", XR((5.5, 13.6)), (Y(17.2), rt), Z(tw + 0.2 * kz), rz=-ra, pivot=(X(5.5), rt, 0))
    # the loin rising to the point of the croup over the hip, and the croup falling from there to the tail's root
    cp = (X(P.get("croup_x", 7.8)), top - 0.25 * sy)
    # the loin's front meets the back at the barrel's top (f3 run 3: the top line one continuous line)
    ll_ = cp[0] + 0.3 - X(0.6)
    la = math.degrees(math.asin(min(0.5, max(0.0, (cp[1] - (top - dip)) / ll_))))
    rolled("Loin", "BodyRear", (X(0.6), cp[0] + 0.3), (cp[1] - 2.6 * sy, cp[1]), Z(tw - 0.6 * kz), rz=la, pivot=(cp[0], cp[1], 0),
           edges=((1, 0.8 * roof, 0.8 * roof, True, 0.0, 0.0),))
    rolled("Croup", "BodyRear", (cp[0] - 0.3, X(14.6)), (cp[1] - 2.8 * sy, cp[1]), Z(tw - 0.8 * kz), rz=-P.get("croup_ang", 19.0),
           pivot=(cp[0], cp[1], 0), edges=((1, min(rv, 0.8 * roof), 0.8 * roof, True, 0.0, 0.0),))
    # the barrel, its back the dip under the saddle
    rolled("Barrel", "BodyRear", XR((-6.6, 6.0)), (Y(16.2), top - dip), Z(tw), edges=((1, roof, roof, True, 0.0, 0.0),))
    # the underline: the girth deepest behind the elbow and under the middle, its front lifted a little toward the elbow; the
    # flank rising from the middle to the stifle. A little wider than the barrel below the saddle's flaps (the spring of
    # rib; f3 run 7: 0.2 a side, no longer rolled, its roll drew a pale line across the flank). (f3 run 6: "the belly a flat bottom with a step at the girth"): the lower
    # edges rolled (a flat belly about half the body's width), the front of the belly rolled up into the chest, and the
    # underline rising to the stifle in two pieces (12 degrees, then the flank), not one sharp turn
    bw = P["belly_w"] * kz
    bh = P.get("belly_h", 4.4) * sy
    bl = P.get("bilge", 0.22)
    gy = Y(14.5) - P.get("girth_drop", 1.0) * sy
    q1 = X(P.get("girth_x", -2.2))
    # (f3 run 6: the belly's front "a plank end" beside the elbow): its front vertical edges rolled off like the chest's
    be_a = P.get("belly_bevel", 1.2) * kz
    rolled("Belly", "Barrel", (X(-9.6), q1), (gy, gy + bh), Z(bw), rz=-3.5, pivot=(q1, gy, 0), faces=True,
           edges=((-1, bl * bw, bl * bw, True, 0.0, 0.0),), point=bw / 2 - bl * bw,
           front=(be_a, 45.0, "Belly Bevel"))
    gr = math.radians(P.get("girth_rise", 12.0))
    lg = (X(P.get("flank_x", 2.4)) - q1) / math.cos(gr)
    mw = bw - 0.2 * kz
    rolled("Midbelly", "Barrel", (q1 - 0.3, q1 + lg), (gy, gy + bh), Z(mw), rz=math.degrees(gr), pivot=(q1, gy, 0), faces=True,
           edges=((-1, bl * mw, bl * mw, True, 0.0, 0.0),))
    q2 = (q1 + lg * math.cos(gr), gy + lg * math.sin(gr))
    fx = X(7.8)
    fy = Y(14.5) + P.get("tuck", 2.9) * sy
    fslope = math.degrees(math.atan2(fy - q2[1], fx - q2[0]))
    lf = math.hypot(fy - q2[1], fx - q2[0])
    fw = bw - 0.4 * kz
    rolled("Flank", "Barrel", (q2[0] - 0.3, q2[0] + lf), (q2[1], q2[1] + bh), Z(fw), rz=fslope, pivot=(q2[0], q2[1], 0), faces=True,
           edges=((-1, bl * fw, bl * fw, True, 0.0, 0.0),))
    # the chest, its top rising forward into the withers (the neck covers its front), its floor rising to the breast
    # (f3 run 3: "a notch behind the withers", the chest's rear top 1.15 above the barrel's back.) The chest's top now starts
    # at the back's height and rises forward to the withers, so the top line runs on without a step
    wl = P.get("withers_lift", -0.5) * sy
    ca = math.degrees(math.atan2(dip + wl, X(-5.0) - X(P.get("chest_front", -10.8))))
    cf = X(P.get("chest_front", -10.8))
    # the front vertical edges' bevels: (cut on the front face, angle); the cut on the side is cut * tan(angle)
    # (f3 run 6: "the shoulder and chest flat walls meeting at a hard edge"): the chest's wider, at 45 degrees
    cbv = (P.get("chest_bevel", 2.0) * kz, 45.0)
    bbv = (P.get("bevel_a", 1.6) * kz, P.get("bevel", 35.0))
    c_lo, br_lo = P.get("chest_bilge", 1.6) * kz, P.get("breast_bilge", 1.3) * kz
    c_up = roof
    rolled("BodyChest", "Barrel", (cf, X(-5.0)), (Y(15.3) - dip, top - dip), Z(tw), rz=-ca, pivot=(X(-5.0), top - dip, 0),
           edges=((1, rv, c_up, True, 0.0, 0.0), (-1, c_lo, c_lo, True, 0.0, 0.0)), front=cbv + ("Chest Bevel",))
    # (f3 run 3: the chest "ending in a flat vertical face"): the neck's base widened and deepened down to the point of the
    # breast, so the chest's front tapers into the neck (placed after the neck, below). (f3 run 6) its lower edges and its
    # lower front edge rolled, so the breast reads as a curve between the forelegs
    bhw = (tw - 1.4 * kz) / 2
    rolled("Breast", "BodyChest", XR((-14.0, -11.0)), (Y(15.8), Y(21.6)), Z(2 * bhw), rz=9, pivot=(X(-14.0), Y(21.6), 0),
           edges=((-1, br_lo, br_lo, True, 0.0, 0.0),), point=bhw - br_lo, front=bbv + ("Breast Bevel",))
    # (f3 run 4: "from 3/4 front the chest ends in a vertical box corner"): each front vertical edge of the chest, the breast and
    # the belly rolled off (rolled(front=...), the whales' and seals' rolled slabs)
    # ---- neck: two boxes rising from the withers, the crest arcing (the base steeper), each narrower than the one behind
    WH = top
    C0 = (X(-6.6), top)
    pu, pv = P["poll"]
    poll_t = (XW + pu * WH, pv * WH)
    st, e_p = P.get("crest_step", 22.0), 0.6 * hs

    def crest(a, l):
        pts, q = [C0], C0
        for ang, ll in ((a + st / 2, l * P.get("base_k", 1.0)), (a - st / 2, l)):
            q = (q[0] - ll * math.cos(math.radians(ang)), q[1] + ll * math.sin(math.radians(ang)))
            pts.append(q)
        d3 = (math.cos(math.radians(a - st / 2)), -math.sin(math.radians(a - st / 2)))
        return pts, (pts[2][0] + e_p * d3[0], pts[2][1] + e_p * d3[1])
    a = math.degrees(math.atan2(poll_t[1] - C0[1], C0[0] - poll_t[0]))
    l = math.hypot(poll_t[0] - C0[0], poll_t[1] - C0[1]) / 2
    for _ in range(80):
        pts, pl = crest(a, l)
        a += math.degrees(math.atan2(poll_t[1] - C0[1], C0[0] - poll_t[0]) - math.atan2(pl[1] - C0[1], C0[0] - pl[0]))
        l *= math.hypot(poll_t[0] - C0[0], poll_t[1] - C0[1]) / math.hypot(pl[0] - C0[0], pl[1] - C0[1])
    pts, (px, py) = crest(a, l)
    nk = P.get("nd", 1.0) * sy ** 0.5
    nd = (P.get("neck_d", (8.2, 4.8))[0] * nk, P.get("neck_d", (8.2, 4.8))[1] * nk)
    nw = (P.get("neck_w", (5.8, 4.2))[0] * kz, P.get("neck_w", (5.8, 4.2))[1] * kz)
    angs = (a + st / 2, a - st / 2)
    lens = (l * P.get("base_k", 1.0), l)
    F = P["face"]
    hx, hy = px + 0.6 * hs, py + 0.6 * hs
    # (f3 run 4: "the throat a staircase" and "as thick at the poll as at the base".) The neck's underside is one straight line
    # from the point of the breast up to the throatlatch just inside the jowl's back corner, drawn by two throat pieces whose
    # floors lie on it; the neck boxes above are kept clear of it, so nothing steps below the line. The upper neck is 0.58 as
    # deep as the base, and the line closes on the crest toward the head, so the neck narrows behind the jaw and widens into
    # the shoulder
    T0 = (X(-14.0), Y(21.0))
    # the throatlatch: under the upper neck's front, at its full depth (0.58 of the base's), along its lower edge from its front
    J2, c2 = pts[1], P.get("neck2_cut", 0.0)
    T1 = rot2((J2[0] - lens[1] + c2 + P.get("throatlatch_back", 1.2), J2[1] - nd[1], 0), -angs[1], (J2[0], J2[1], 0))
    tang = math.degrees(math.atan2(T1[1] - T0[1], T0[0] - T1[0]))
    tlen = math.hypot(T1[0] - T0[0], T1[1] - T0[1])
    ux_, uy_ = (T1[0] - T0[0]) / tlen, (T1[1] - T0[1]) / tlen

    def above(q):                            # how far q lies above the throat line, toward the crest
        return -(ux_ * (q[1] - T0[1]) - uy_ * (q[0] - T0[0]))
    for i, (name, parent) in enumerate((("Neck", "BodyChest"), ("Neck2", "Neck"))):
        J = pts[i]
        back = 3.0 if i == 0 else 0.6        # the base reaches back into the chest under the withers (its top hidden there)
        kw = dict(origin=(X(-12.2), Y(20.4), 0)) if i == 0 else {}   # it turns low in the chest, so the head reaches the grass
        cut = P.get("neck2_cut", 0.0) if i == 1 else 0.0
        d = nd[i]
        while d > 1.5 and above(rot2((J[0] - lens[i] + cut, J[1] - d, 0), -angs[i], (J[0], J[1], 0))) < 0.25:
            d -= 0.05
        R.box(name, parent, (J[0] - lens[i] + cut, J[0] + back), (J[1] - d, J[1]), Z(nw[i]), rz=-angs[i], pivot=(J[0], J[1], 0), **kw)
    td = P.get("throat_d", 5.0) * nk
    sm = P.get("throat_split", 0.45) * tlen
    # the lower throat, wider than the neck (between it and the chest), flaring into the breast
    R.box("Neck Base", "Neck", (T0[0] - sm - 0.8, T0[0] + 0.6), (T0[1], T0[1] + td + 1.0), Z((nw[0] + tw) / 2), rz=-tang,
          pivot=(T0[0], T0[1], 0))
    # the upper throat, under the upper neck, reaching into the jowl's back corner
    R.box("Throat", "Neck", (T0[0] - tlen - 0.6, T0[0] - sm), (T0[1], T0[1] + td), Z(nw[1] - 0.2 * kz), rz=-tang, pivot=(T0[0], T0[1], 0))
    # mane: a crest strip on each neck box; the horse's falls to the off side as a ragged plane (painted with transparent ends)
    mh = P.get("mane_h", 1.3)
    for i, (mn, par) in enumerate((("Mane2", "Neck"), ("Mane", "Neck2"))):
        J = pts[i]
        m0, m1 = J[0] - lens[i] - (0.2 if i == 0 else -0.4), J[0] + (0.2 if i == 0 else 0.3)
        tufts = P.get("tuft", False)
        # (f3 run 5, the burro's mane "a stiff dark plank"): a low pale-rooted base strip with tufts of uneven height standing on
        # it, so the top edge is ragged in outline (cut-out texels would show the box's hollow inside)
        R.box(mn, par, (m0, m1), (J[1] - 0.25, J[1] + (0.55 * mh if tufts else mh)), Z(P.get("mane_w", 1.2) * kz ** 0.5), rz=-angs[i],
              pivot=(J[0], J[1], 0))
        if tufts:
            n_ = max(2, int(round((m1 - m0) / 1.1)))
            step = (m1 - m0) / n_
            for k in range(n_):
                hk = mh * (0.78 + 0.34 * ((k * 0.618 + i * 0.37 + 0.2) % 1.0))
                lean = (k % 2) * 0.15
                R.box(f"{mn} Tuft{k + 1}", mn, (m0 + k * step + lean, m0 + (k + 1) * step + 0.1), (J[1] + 0.2 * mh, J[1] + hk),
                      Z(P.get("mane_w", 1.2) * kz ** 0.5 * (0.86 if k % 2 else 1.0)), rz=-angs[i], pivot=(J[0], J[1], 0))
        if P["mane"] == "crest":
            fall = P.get("mane_fall", 3.0) * nk
            zf = -(nw[i] / 2 + 0.06)
            R.box(mn + " Fall", par, (J[0] - lens[i] - (0.2 if i == 0 else -0.4), J[0] + (-1.0 if i == 0 else 0.3)), (J[1] - fall, J[1] - 0.2),
                  (zf, zf), rz=-angs[i], pivot=(J[0], J[1], 0))
    R.joint("HeadJoint", "Neck2", (px, py, 0), rz=F)

    def hb(name, x, y, z, parent="Skull", faces=True, rx=0.0, rz=0.0, piv=None):
        if rz:
            # an extra local turn about piv (head-frame), on top of the face angle
            pc = (hx + piv[0] * hs, hy + piv[1] * hs, 0)
            c = ((hx + x[0] * hs + hx + x[1] * hs) / 2, (hy + y[0] * hs + hy + y[1] * hs) / 2, 0)
            c2 = rot2(rot2(c, rz, pc), F, (px, py, 0))
            sz = ((x[1] - x[0]) * hs, (y[1] - y[0]) * hs, (z[1] - z[0]) * hs)
            R.part(name, parent, [c2[0], c2[1], (z[0] + z[1]) / 2 * hs], sz, F + rz, None, faces, rx=rx)
            return
        R.box(name, parent, (hx + x[0] * hs, hx + x[1] * hs), (hy + y[0] * hs, hy + y[1] * hs), (z[0] * hs, z[1] * hs), rz=F,
              pivot=(px, py, 0), faces=faces, rx=rx)
    mz = P["muzzle"]
    # head frame: level, the forehead's top at y 0 and the poll at x 0, the muzzle toward -x; then turned F about the poll
    hb("Skull", (-7.2, 0.0), (-4.4, 0.0), Z(P.get("skull_w", 4.6)), parent="HeadJoint")
    hb("Cheek", (-6.6, -0.2), (-8.2, -3.6), Z(P.get("jowl_w", 5.2)))
    # the face narrows to the muzzle; the nasal line a hair under the forehead's (the straight profile)
    hb("Nose", (-mz + 2.0, -6.6), (-3.9, -0.25), Z(P.get("face_w", 3.8)))
    hb("Snout", (-mz, -mz + 2.4), (-4.7, -0.6), Z(P.get("muzzle_w", 3.6)))
    hb("Jaw", (-mz + 1.0, -6.2), (-5.8, -3.6), Z(P.get("chin_w", 3.0)))
    for s, g in (("L", 1), ("R", -1)):
        ew = P.get("ear_w", 1.6)
        hb(s + " Ear", (-2.1, -2.1 + ew), (-0.3, 3.4 * P["ears"]), Z(0.6, g * P.get("ear_z", 1.5)), rx=g * P.get("ear_splay", 14.0))
        es = P.get("eye_size", 1.0) / 2 / hs
        ez = P.get("skull_w", 4.6) / 2 + 0.05 / hs
        hb(s + " Eye", (-4.3 - es, -4.3 + es), (-2.0 - es, -2.0 + es), Z(0.3 / hs, g * (ez - 0.1 / hs)))
    head = dict(poll=(px, py, 0.0), tip=rot2((hx - mz * hs, hy - 2.5 * hs, 0), F, (px, py, 0)))
    # ---- tail
    tl = P["tail"]
    croup_rot = lambda p: rot2(p, -P.get("croup_ang", 19.0), cp)       # noqa: E731  (the root follows the falling croup)
    if P.get("tuft"):
        # the burro: a thin cow's tail from the croup's top to the hocks, a dark switch painted on its last segment
        tx, ty = croup_rot((X(14.0), cp[1] - 0.6 * sy, 0))[:2]
        R.joint("TailRoot", "BodyRear", (tx, ty, 0))
        # (f3 run 5: "a thin stick"): the cord thick at the dock and tapering, the switch a fuller dark tuft with a ragged end
        R.box("Tail", "TailRoot", (tx - 0.9, tx + 1.0), (ty - 3.0, ty + 0.2), Z(1.8 * kz ** 0.5), rz=30, pivot=(tx, ty, 0))
        end = Y(10.0) + 1.0 * tl
        sw = 3.6 * tl
        R.box("Tail2", "Tail", (tx + 0.5, tx + 1.8), (end + sw - 0.3, ty - 1.6), Z(1.3 * kz ** 0.5), rz=3, pivot=(tx + 1.1, ty - 1.6, 0))
        R.box("Tail3", "Tail2", (tx + 0.4, tx + 1.9), (end, end + sw), Z(1.3 * kz ** 0.5), rz=3, pivot=(tx + 1.1, ty - 1.6, 0))
    else:
        # the horse: the root on the croup, the dock arching out, the hair falling close behind the buttocks to the hock, widening
        tx, ty = croup_rot((X(13.8), cp[1] - 0.6 * sy, 0))[:2]
        R.joint("TailRoot", "BodyRear", (tx, ty, 0))
        # (f3 run 5: "a thin stick"): a hank widest under the dock, narrowing to a dark ragged end
        arch, hw, hw2 = P.get("tail_arch", 11.0), 3.0 * kz ** 0.5, 2.4 * kz ** 0.5
        hc = X(14.0) - 0.1 + hw / 2
        L1 = max(1.5, (hc - tx) / math.sin(math.radians(arch)))
        e1 = (hc, ty - L1 * math.cos(math.radians(arch)))
        end = ty - (ty - (Y(10.0) - 0.6)) * tl
        R.box("Tail", "TailRoot", (tx - 1.1, tx + 1.1), (ty - L1 - 0.6, ty + 0.3), Z(2.4 * kz ** 0.5), rz=arch, pivot=(tx, ty, 0))
        mid = e1[1] - 0.5 * (e1[1] - end)
        R.box("Tail2", "Tail", (hc - hw / 2, hc + hw / 2), (mid - 0.3, e1[1] + 0.6), Z(2.6 * kz ** 0.5), rz=3, pivot=(hc, e1[1], 0))
        R.box("Tail3", "Tail2", (hc - hw2 / 2, hc + hw2 / 2), (end, mid + 0.4), Z(2.0 * kz ** 0.5), rz=4, pivot=(hc, e1[1], 0))
    # ---- legs
    for s, g in (("L", 1), ("R", -1)):
        z = g * lz
        # the shoulder: a faceless pivot carrying the leg, and the shoulder blade a slab over the chest, tilted back to the withers
        R.box(s + " Shoulder", "BodyChest", XR((-14.0, -6.0)), (Y(16.0), Y(25.5)), Z(0.6, g * (tw / 2 - 0.18)), rz=-16,
              pivot=(X(-10.0), Y(16.0), 0), faces=False)
        # (f3 run 1: "flat vertical planks"; f3 run 2: scapula and humerus "read as armour plates", four outlined panels):
        # vanilla's wolf has one big simple shoulder slab, flush at its top and proud only at its foot. So one slab, laid
        # down and forward from under the withers to the point of the shoulder and the arm. (f3 run 7: still "planks on a
        # barrel"): sunk, its top and rear edges under the chest's surface, only the front lower part proud, those edges rolled
        st_ = P.get("slab_t", 1.3) * kz
        sa, sb = (X(-6.6), top - (2.8 + P.get("scap_drop", 0.6)) * sy), (X(-11.6), Y(17.0))
        sL = math.hypot(sa[0] - sb[0], sa[1] - sb[1])
        su = ((sa[0] - sb[0]) / sL, (sa[1] - sb[1]) / sL)
        sm = ((sa[0] + sb[0]) / 2 - 0.05 * su[0], (sa[1] + sb[1]) / 2 - 0.05 * su[1])          # (ext 0.3 above, 0.4 below)
        pk = P.get("plate_k", 1.0) * kz                         # the foals' masses rounder, less defined: everything proud scaled
        plate(s + " Scapula", s + " Shoulder", sm, (su[1], -su[0]), P.get("scap_w", 4.8) * sx ** 0.5, sL + 0.7, st_, g, tw / 2,
              -0.1 * pk, -0.4 * pk, 0.8 * pk, 0.45 * pk ** 0.5)
        fc = X(-10.3)
        # (f3 run 8: "a stack of boxes that step in and out by a voxel at the elbow, the knee and the fetlock"): one line from
        # the muscled forearm down to the slim cannon. The forearm and the cannon's top taper (limb planks), so the outlines
        # meet within a quarter voxel at each joint; the knee a slight bulge on that line and the fetlock a small rounded
        # step (octagons). Pivots, names and keyframes as before. Foals: slimmer cannons (cannon_k), a slimmer forearm (arm_k)
        ck, ak = P.get("cannon_k", 1.0), P.get("arm_k", 1.0)

        def FX(a_, k_=1.0):                         # a fore-and-aft offset from the leg's line fc, scaled by the bone and k_
            return fc + a_ * kt * k_
        ya, yb = Y(16.4), Y(11.2)
        limb(s + " ArmUp", s + " Shoulder", (FX(-1.45, k_=ak), FX(1.2, k_=ak)), (yb, ya), LZ(3.0 * ak, z), pivot=(fc, Y(16.4), z),
             lines=(((FX(-1.75, k_=ak), ya), (FX(-1.45, k_=ak), yb), 1), ((FX(1.65, k_=ak), ya), (FX(1.2, k_=ak), yb), -1)))
        yk = Y(8.8)
        limb(s + " ArmMid", s + " ArmUp", (FX(-1.25, k_=ak), FX(1.0, k_=ak)), (yk, Y(11.6)), LZ(2.6 * ak, z),
             lines=(((FX(-1.45, k_=ak), Y(11.6)), (FX(-1.25, k_=ak), yk), 1), ((FX(1.2, k_=ak), Y(11.6)), (FX(1.0, k_=ak), yk), -1)))
        # the knee: flat in front, a little proud of the line (0.1), rounded
        rounded(s + " ArmKnee", s + " ArmMid", (FX(-1.35, k_=ak), FX(1.1, k_=ak)), (Y(7.3), Y(9.0)), LZ(2.7 * ak, z), 0.3 * kt)
        # the cannon: its top as wide as the knee's foot, tapering to the slim cannon over 1.8 below the knee
        yc = Y(8.2) - 1.8 * sl
        limb(s + " ArmLow", s + " ArmMid", (FX(-0.95, k_=ck), FX(0.95, k_=ck)), (Y(3.6), Y(8.2)), LZ(1.9 * ck, z), pivot=(fc, Y(8.2), z),
             lines=(((FX(-1.2, k_=ak), Y(8.2)), (FX(-0.95, k_=ck), yc), 1), ((FX(1.0, k_=ak), Y(8.2)), (FX(0.95, k_=ck), yc), -1)))
        rounded(s + " Front Fetlock", s + " ArmLow", (FX(-1.2, k_=ck), FX(1.15, k_=ck)), (Y(2.9), Y(4.5)), LZ(2.25 * ck, z), 0.35 * kt * ck)
        R.box(s + " Front Pastern", s + " ArmLow", LX((fc - 0.85, fc + 0.85), fc), (Y(1.5), Y(3.9)), LZ(1.8, z), rz=-24, pivot=(fc, Y(3.7), z))
        hf = fc - 2.3 * math.sin(math.radians(24)) * sl
        R.box(s + " Front Hoof1", s + " Front Pastern", LX((hf - 1.75, hf + 1.15), hf), (0.0, Y(1.85)), LZ(2.7, z))
        # the hip: a faceless pivot, the hip and buttock a slab over the hindquarters; the thigh, the gaskin sloping back to the
        # point of the hock, the upright cannon, the fetlock, the pastern and the hoof
        R.box(s + " Haunch", "BodyRear", XR((6.4, 14.4)), (Y(14.5), Y(22.4)), Z(0.8, g * (tw / 2 - 0.25)), faces=False)
        # (f3 run 1: the hip "a vertical plank"; f3 run 2: hip and thigh "armour plates"): the quarter as one slab, its top edge
        # along the line from the point of the hip to the point of the buttock, reaching down over the thigh to the stifle.
        # (f3 run 7): sunk like the shoulder, its top under the croup and its rear end under the hindquarters' surface, only the
        # front lower part (the stifle's mass) proud, those edges rolled
        st_ = P.get("slab_t", 1.3) * kz
        ph, pb = (X(5.8), top - 2.6 * sy), (X(13.2), Y(21.4))
        L_ = math.hypot(pb[0] - ph[0], pb[1] - ph[1])
        ang = math.degrees(math.atan2(pb[1] - ph[1], pb[0] - ph[0]))
        dn = P.get("quarter_h", 3.6) * sy
        cx_, cy_ = (ph[0] + pb[0]) / 2 + dn * math.sin(math.radians(ang)), (ph[1] + pb[1]) / 2 - dn * math.cos(math.radians(ang))
        ea = math.radians(ang)
        # (f3 run 7: its front lower corner stood out under the flank as a spike on the foals): it starts 0.6 behind the point
        # of the hip, not 0.4 in front of it
        hf_ = P.get("hip_front", -0.6)
        hx0 = (0.3 - hf_) / 2                                      # the box's centre shift along the line, (ext back - ext front) / 2
        hm = (cx_ + hx0 * math.cos(ea) - 0.1 * sy * math.sin(ea), cy_ + hx0 * math.sin(ea) + 0.1 * sy * math.cos(ea))
        plate(s + " Hip", s + " Haunch", hm, (math.cos(ea), math.sin(ea)), L_ + 0.3 + hf_, 2 * dn + 0.2 * sy, st_, g, (tw + 0.2 * kz) / 2,
              -0.3 * pk, 0.4 * pk, 1.2 * pk, 0.45 * pk ** 0.5)
        hc = X(10.4)
        R.box(s + " LegUp Taper", s + " Haunch", XR((7.0, 12.6)), (Y(13.6), Y(19.0)), LZ(3.3, z), rz=5, pivot=(X(9.6), Y(21.0), z))
        # (f3 run 8) the gaskin muscled at the stifle, tapering to the hock (limb planks)
        ak = P.get("arm_k", 1.0)

        def GX(a_):
            return hc + a_ * kt * ak
        limb(s + " LegUp", s + " LegUp Taper", (GX(-1.1), GX(1.15)), (Y(9.8), Y(15.2)), LZ(2.8 * ak, z), rz=P.get("gaskin_ang", 15.0),
             pivot=(hc, Y(14.8), z), lines=(((GX(-1.75), Y(15.2)), (GX(-1.1), Y(9.8)), 1), ((GX(1.75), Y(15.2)), (GX(1.15), Y(9.8)), -1)))
        hk = hc + 5.0 * math.sin(math.radians(P.get("gaskin_ang", 15.0))) * sl        # the hock under the gaskin's lower end
        # (f3 run 8) the hock a rounded bulge with its point behind, the cannon's back tapering from the point of the hock
        # down the tendon, the fetlock a small rounded step
        def HX(a_, k_=1.0):
            return hk + a_ * kt * k_
        rounded(s + " Hind Hock", s + " LegUp", (HX(-1.0, ak), HX(1.5, ak)), (Y(8.4), Y(10.8)), LZ(2.35 * ak, z), 0.35 * kt)
        yh = Y(8.4) - 2.0 * sl
        limb(s + " LegLow", s + " LegUp", (HX(-0.95, ck), HX(0.9, ck)), (Y(3.6), Y(10.0)), LZ(1.9 * ck, z), pivot=(hk, Y(10.0), z),
             lines=(((HX(-1.0, ak), Y(8.6)), (HX(-0.95, ck), yh + 1.0 * sl), 1), ((HX(1.3, ak), Y(8.6)), (HX(0.9, ck), yh), -1)))
        rounded(s + " Hind Fetlock", s + " LegLow", (HX(-1.2, ck), HX(1.1, ck)), (Y(2.9), Y(4.5)), LZ(2.2 * ck, z), 0.35 * kt * ck)
        R.box(s + " Hind Pastern", s + " LegLow", LX((hk - 0.85, hk + 0.85), hk), (Y(1.5), Y(3.9)), LZ(1.75, z), rz=-20, pivot=(hk, Y(3.7), z))
        hf = hk - 2.3 * math.sin(math.radians(20)) * sl
        R.box(s + " Hind Hoof1", s + " Hind Pastern", LX((hf - 1.6, hf + 1.15), hf), (0.0, Y(1.8)), LZ(2.6, z))
    # the painter's landmarks
    return dict(head=head, withers_back=(X(-3.0), Y(26.3)), crest=[tuple(q) for q in pts], throat=(T0, tuple(T1[:2])),
                withers=(XW, top), belly=Y(14.5), top=top, knee=Y(8.2), hock=Y(10.0), hs=hs, face=F, mz=mz,
                rump_x=X(14.4), chest_x=X(-13.0))
