"""Pinnipeds, fauna rework 2026-12-21 (docs/reviews/graphics/pinnipeds-f3.md): the eight shapes and twelve skins, rebuilt the way
vanilla builds (FAUNA-2026-12-21.md) instead of tweaking the old stepped boxes of make_pinniped.py's rig().

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped3.py            # writes shapes/entity/pinniped/*.json and the skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped3.py --out DIR  # writes them to DIR (offline trials)

Kept from the released models (worlds made with 0.910 to 0.930 keep loading): the shape files and skin names, the animation codes
(idle rest sleep stand walk run swim swimfast bark hurt die) and the animated element names (belly chest neck head hip jaw foreL/R
foreTipL/R hindL/R hindTipL/R). make_pinniped.py keeps its helpers (other families import them) and hands its main over to this file.

How it is built (and why):

  * A body is a spine of nodes (x, y, depth, half width) from the back of the head to the tail, measured on the photos, in the
    pose the animal is seen in most (a seal lying, a sea lion sitting up on its fore flippers, the elephant bull half reared).
    The boxes of the body are laid along it (see the chain below); the skin is painted from the spine's coordinates.
  * (f3-4) The trunk and neck are a chain of six boxes, each one box all round, a spindle: the fattest at the shoulders (sea lions)
    or mid-body (seals), every box away from it a little smaller and tucked into its neighbour, as vanilla's wolf and bear. The
    earlier middle-plus-back-and-belly-slab sections read as a crate of flush slabs in game (f3-1 to f3-3).
  * A head is a rounded skull (a core box, a wider lower cheek box, the long top edges and the front corners cut by 45-degree slabs)
    and one muzzle box (vanilla's bear: head and mouth), tilted, a chin under the muzzle; the eye painted flush on the front corner
    slab so it shows from the side, the front and three quarters; ear flaps as thin planes on the sea lions.
  * Flippers are slabs along measured 3D directions: an arm and a paddle.
  * Skins are painted from 3D: every texel is placed on the model and coloured from where it sits on the body (along the spine,
    round the cross section), so the countershading, the spots and the fur strokes run on across every seam.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_pinniped as mp  # noqa: E402
from make_pinniped import El, NORMAL, PPV, bump, face_points, keyframes, pack, smooth, srgb, to_shape, vnoise, world_points  # noqa: E402

ALL = ("north", "east", "south", "west", "up", "down")
LEFT, RIGHT = 1, -1
D = math.degrees


def q(v, lo=0.5):
    """A size in whole texels (half voxels)."""
    return max(lo, round(v * 2) / 2)


def mirror(b):
    return (b[0], b[1], b[2], b[3], -b[5], -b[4])


def add(E, name, parent, box, origin=None, part="body", faces=ALL, rot=(0.0, 0.0, 0.0)):
    e = El(name, parent, box, origin, part, tuple(faces))
    e.rot = tuple(float(v) for v in rot)
    E.append(e)
    return e


# ------------------------------------------------------------------------------------------------------------------ the body

class Spine:
    """nodes [(x, y, depth, half width)] from the head end to the tail; x forward is -x (the animal faces -x), y up."""

    def __init__(self, nodes):
        self.N = [tuple(float(v) for v in n) for n in nodes]
        self.th = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(self.N, self.N[1:])]
        self.len = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(self.N, self.N[1:])]
        self.s0 = np.concatenate([[0.0], np.cumsum(self.len)])

    def coords(self, P):
        """For world points P (..., 3): s (arc length from the head end), v (-1 belly .. 1 back, across the depth), lat (z / half
        width) and the depth and half width there."""
        pts = P[..., :2]
        best = None
        for i, (a, b) in enumerate(zip(self.N, self.N[1:])):
            A, B = np.array(a[:2]), np.array(b[:2])
            d = B - A
            L2 = float(d @ d)
            t = np.clip(((pts - A) @ d) / L2, -0.6 if i == 0 else 0.0, 1.0 if i < len(self.N) - 2 else 1.6)
            proj = A + t[..., None] * d
            r = pts - proj
            dist = np.hypot(r[..., 0], r[..., 1])
            nrm = np.array([-d[1], d[0]]) / math.sqrt(L2)
            v = r @ nrm
            dep = a[2] + (b[2] - a[2]) * np.clip(t, 0, 1)
            hw = a[3] + (b[3] - a[3]) * np.clip(t, 0, 1)
            s = self.s0[i] + t * self.len[i]
            cand = (dist, s, v, dep, hw)
            if best is None:
                best = list(cand)
            else:
                m = dist < best[0]
                for k in range(5):
                    best[k] = np.where(m, cand[k], best[k])
        _, s, v, dep, hw = best
        return s, v / np.maximum(0.3, dep / 2), P[..., 2] / np.maximum(0.3, hw), dep, hw


# the chamfer sleeve's run-on (f3-9 trial): at 1.0 (and 0.5) it stood off the smaller box by the size step as tabs, the slab ends
# lit as pale triangles under the belly and a broken ring on the back, worst in the straight poses (rest, swim) where the bend cap
# does not reach: armour plates, f3-1 again. Off until the boxes' steps are matched; set above 0 to try it again
SLEEVE = 0.0


def chain(E, sp, P):
    """The trunk and neck as a chain of six boxes, each one box all round (no back or belly slabs, no lids), a spindle: the fattest
    box (the shoulders on the sea lions, mid-body on the seals) and every box away from it a little smaller than its neighbour and
    tucked into it, so only the bigger box's end shows round the smaller, as vanilla's wolf and bear are built (f3-3: slabs laid
    flush on a middle read as a crate). Where the spine bends the bigger box runs on past the joint by its half depth times
    tan(bend / 2), closing the wedge on the outside of the bend, and the smaller one reaches 0.6 plus its half depth times sin(bend)
    into it, so the joint stays shut as the animation turns it."""
    N = sp.N
    cuts = P["cuts"]

    def at(f):
        i = min(int(math.floor(f)), len(N) - 2)
        t = f - i
        a, b = N[i], N[i + 1]
        return [a[k] + (b[k] - a[k]) * t for k in range(4)]

    segs = []
    for fa, fb in zip(cuts, cuts[1:]):
        A, B, M = at(fa), at(fb), at((fa + fb) / 2)
        th = math.atan2(B[1] - A[1], B[0] - A[0])
        segs.append(dict(A=A, n=math.hypot(B[0] - A[0], B[1] - A[1]), th=th, d=M[2], w=M[3],
                         parent=P["spans"][min(int(math.floor(fa + 1e-6)), len(N) - 2)]))
    root = max(range(len(segs)), key=lambda k: (segs[k]["d"], segs[k]["w"]))
    for rng_ in (range(root - 1, -1, -1), range(root + 1, len(segs))):
        for k in rng_:
            j = k + 1 if k < root else k - 1
            # a step of a texel a side at least (a half-texel step read as a seam line on square boxes, offline f3-4; f3-8's thirteen
            # boxes at half a voxel a side made twelve ring lines, a grub: back to six)
            segs[k]["d"] = max(1.0, min(segs[k]["d"], segs[j]["d"] - 1.0))
            segs[k]["w"] = max(0.5, min(segs[k]["w"], segs[j]["w"] - 0.5))
    ext = [[0.0, 0.0] for _ in segs]          # [front, rear] run-on past the cut
    for k in range(1, len(segs)):
        a, b = segs[k - 1], segs[k]
        bend = abs(b["th"] - a["th"])
        # (f3-6: no run-on of the bigger box past the joint any more: with every end face drawn there is no wedge to close, and with
        # the boxes of different sizes the run-on stood out on the outside of a bend as a lip, a hollow frame on the sea lions'
        # throats; f3-5's pale slits were the smaller box's open end)
        if a["d"] >= b["d"]:      # the front one is the bigger
            ext[k][0] = 0.6 + b["d"] / 2 * math.sin(bend)
        else:
            ext[k - 1][1] = 0.6 + a["d"] / 2 * math.sin(bend)
    # a sleeve (sea lions, f3-9): at every junction the bigger box's four chamfer slabs (the roll above, the bilge below) run on
    # SLEEVE past its end over the smaller box, so the chamfer reads as one facet carried across the joint and not as two slab ends
    # meeting in a ring line round the body (f3-7's six drums; f3-8's thirteen boxes made twelve such rings, a grub)
    # On the outside of a bend the smaller box turns away from the sleeve, which would stand off it as a flap: there the sleeve is
    # cut to what stands off by under a quarter voxel (the inside of a bend dives into the smaller box and keeps the full run-on).
    sleeve = [{"T": [0.0, 0.0], "B": [0.0, 0.0]} for _ in segs]       # per roll (T) and bilge (B) slabs: [front, rear] run-on
    if P["kind"] == "otariid":
        for k in range(1, len(segs)):
            a, b = segs[k - 1], segs[k]
            dth = b["th"] - a["th"]      # > 0: the chain turns toward its back, the back is the inside of the bend
            out = min(SLEEVE, 0.25 / max(1e-6, math.sin(abs(dth))))
            for tag in ("T", "B"):
                inside = (dth > 0) == (tag == "T")
                L = SLEEVE if inside else out
                if a["d"] >= b["d"]:
                    sleeve[k - 1][tag][1] = L
                else:
                    sleeve[k][tag][0] = L
    xs = P["xsec"]
    for g in segs:
        g["w"] *= xs.get("ws", 1.0)
        g["d"] *= xs.get("ds", 1.0)
    for k, g in enumerate(segs):
        x, y = g["A"][0], g["A"][1]
        f0, f1 = ext[k]
        x0, x1 = x - f0, x + g["n"] + f1
        h, w = g["d"] / 2, g["w"]
        ends = ["west", "east"]    # (kept even where tucked into the bigger box: a hidden face costs texture, a missing one a slit)
        part = "neck" if g["parent"] == "neck" else "body"
        nm = f"seg{k}"
        rot = (0, 0, D(g["th"]))
        if w < 1.0 or h < 1.0:
            add(E, nm, g["parent"], (x0, x1, y - h, y + h, -w, w), (x, y, 0.0), part=part, faces=["north", "south", "up", "down"] + ends, rot=rot)
            continue
        # an octagon: a middle box the full width, a narrower box on top and one under it, the four long edges cut by rolled slabs
        # (the top ones rolled xsec["rt"] degrees, the bottom ones xsec["rb"]), so the section reads round from the front and from
        # three quarters (f3-4: square sections read as crates; the gray whale's rolled roof, make_whales_f3.py)
        at_, ab_ = xs["top"] * w, xs["bot"] * w
        vt, vb = at_ * math.tan(math.radians(xs["rt"])), ab_ * math.tan(math.radians(xs["rb"]))
        # (the faces under the slabs are kept too: where a slab's edge missed by a hair they showed as dark slits, f3-5)
        add(E, nm, g["parent"], (x0, x1, y - h + vb, y + h - vt, -w, w), (x, y, 0.0), part=part, faces=["north", "south", "up", "down"] + ends, rot=rot)
        add(E, nm + "Top", nm, (x0, x1, y + h - vt, y + h, -(w - at_), w - at_), part=part, faces=["up", "north", "south"] + ends)
        add(E, nm + "Bot", nm, (x0, x1, y - h, y - h + vb, -(w - ab_), w - ab_), part=part, faces=["down", "north", "south"] + ends)
        e0, e1 = x0 + 0.02, x1 - 0.02     # the slabs' ends a hair behind the boxes' so the end faces do not fight
        for tag, a_, v_, ang, sgn in (("T", at_, vt, xs["rt"], 1), ("B", ab_, vb, xs["rb"], -1)):
            s0, s1 = e0 - sleeve[k][tag][0], e1 + sleeve[k][tag][1]
            # thick enough to reach the boxes' inner corner behind the cut (a sin(angle) from it), or the end face has a wedge of
            # nothing in it: the slits of f3-5 (the elephant pup's back, the sea lions' throats)
            t = a_ * math.sin(math.radians(ang)) + 0.25
            # 0.02 past the cut at each edge, and its edges drawn: run 0.1 past, its open edges poked out of the body and showed as hollow
            # frames on the sea lions' throats offline (f3-6); a hairline between slab and box now shows the box's own face, not a slit
            L = math.hypot(a_, v_) + 0.04
            for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
                my, mz = y + sgn * (h - v_ / 2), side * (w - a_ / 2)
                # the outer face on the cut; the slab reaches t inward, along the face's normal (0, sgn cos, side sin)
                ny, nz = sgn * math.cos(math.radians(ang)), side * math.sin(math.radians(ang))
                cy, cz = my - ny * t / 2, mz - nz * t / 2
                add(E, nm + tag + sfx, nm, (s0, s1, cy - t / 2, cy + t / 2, cz - L / 2, cz + L / 2), (x, cy, cz), part=part,
                    faces=["up" if sgn > 0 else "down", "north", "south"] + ends, rot=(sgn * side * ang, 0, 0))
    return segs


def octagon(h, w, xs):
    """The eight edges of a section (half depth h, half width w) as ((y0, z0), (y1, z1)) pairs, round from the top flat."""
    at_, ab_ = xs["top"] * w, xs["bot"] * w
    vt, vb = at_ * math.tan(math.radians(xs["rt"])), ab_ * math.tan(math.radians(xs["rb"]))
    v = [(h, -(w - at_)), (h, w - at_), (h - vt, w), (-h + vb, w), (-h, w - ab_), (-h, -(w - ab_)), (-h + vb, -w), (h - vt, -w)]
    return [(np.array(v[i]), np.array(v[(i + 1) % 8])) for i in range(8)]


FIN = 99.0   # (f3-11 trial: spans cut into several planks a facet to keep each plank's error under FIN; the cuts showed as pale stripes)
FAST = 0.25  # a span whose planks are out by more than this at the corners is a fast-tapering one (the hip, the neck)
FAST_MODE = "none"


def loft_chain(E, sp, P):
    """The true seals' trunk (f3-10): the same six spans as chain(), but each a lofted octagon whose ends are the body's own sections
    at the cuts, so neighbours meet in the same octagon and there is no size step at a joint, only a crease (f3-9: from three
    quarters front the harbor seal and the elephant pup showed three or four hard rings where one box's octagon was a voxel bigger
    than the next, stacked hoops). Each of the eight faces is one plank laid from the front section's edge to the rear's (the taper
    is in the planks' slope, not in steps), its outer face on the facet, its ends mitred on the joint's bisector so the outer
    surfaces meet. A core box under the planks (the smaller end's octagon less 0.15, tucked into its neighbours as chain() does)
    fills the shell, so a joint opened by the animation shows coat, not sky."""
    N = sp.N
    cuts = P["cuts"]
    xs = P["xsec"]

    def at(f):
        i = min(int(math.floor(f)), len(N) - 2)
        t = f - i
        a, b = N[i], N[i + 1]
        r = [a[k] + (b[k] - a[k]) * t for k in range(4)]
        return r[0], r[1], r[2] / 2 * xs.get("ds", 1.0), r[3] * xs.get("ws", 1.0)    # x, y, half depth, half width

    # the ends (at the head and the tail) as full as chain()'s end boxes, which took the profile half a span in: lofted to the
    # profile's own end the neck came out thinner than the head and the tail a point (offline, f3-10)
    J = [at(c) for c in cuts]
    for j, c in ((0, (cuts[0] + cuts[1]) / 2), (len(cuts) - 1, (cuts[-2] + cuts[-1]) / 2)):
        J[j] = J[j][:2] + at(c)[2:]
    segs = []
    for k, (fa, fb) in enumerate(zip(cuts, cuts[1:])):
        A, B = J[k], J[k + 1]
        segs.append(dict(A=A, B=B, n=math.hypot(B[0] - A[0], B[1] - A[1]), th=math.atan2(B[1] - A[1], B[0] - A[0]),
                         parent=P["spans"][min(int(math.floor(fa + 1e-6)), len(N) - 2)]))
    K = len(segs)
    bend = [0.0] + [segs[k]["th"] - segs[k - 1]["th"] for k in range(1, K)] + [0.0]    # bend[k]: at joint k (0 and K: the ends)
    for k, g in enumerate(segs):
        x, y = g["A"][0], g["A"][1]
        n = g["n"]
        part = "neck" if g["parent"] == "neck" else "body"
        nm = f"seg{k}"
        rot = (0, 0, D(g["th"]))
        hF, wF, hR, wR = g["A"][2], g["A"][3], g["B"][2], g["B"][3]
        # the core: the smaller end's section, and where it is tucked into a neighbour the neighbour's section that far in as well
        tf = 0.6 + min(hF, hR) * math.sin(abs(bend[k])) if k > 0 else 0.0
        tr = 0.6 + min(hF, hR) * math.sin(abs(bend[k + 1])) if k < K - 1 else 0.0
        hs, ws_ = [hF, hR], [wF, wR]
        if k > 0:
            a0 = segs[k - 1]
            u = max(0.0, 1 - tf / a0["n"])
            hs.append(a0["A"][2] + (a0["B"][2] - a0["A"][2]) * u)
            ws_.append(a0["A"][3] + (a0["B"][3] - a0["A"][3]) * u)
        if k < K - 1:
            b0 = segs[k + 1]
            u = min(1.0, tr / b0["n"])
            hs.append(b0["A"][2] + (b0["B"][2] - b0["A"][2]) * u)
            ws_.append(b0["A"][3] + (b0["B"][3] - b0["A"][3]) * u)
        # (less, by what a tuck that runs on straight past a bend rises out of the neighbour on the bend's outside)
        hc = min(hs) - 0.15 - max(tf * math.sin(abs(bend[k])), tr * math.sin(abs(bend[k + 1])))
        wc = min(ws_) - 0.15
        at_, ab_ = xs["top"] * wc, xs["bot"] * wc
        vt, vb = at_ * math.tan(math.radians(xs["rt"])), ab_ * math.tan(math.radians(xs["rb"]))
        x0, x1 = x - tf, x + n + tr
        add(E, nm, g["parent"], (x0, x1, y - hc + vb, y + hc - vt, -wc, wc), (x, y, 0.0), part=part, rot=rot)
        add(E, nm + "Top", nm, (x0, x1, y + hc - vt, y + hc, -(wc - at_), wc - at_), part=part)
        add(E, nm + "Bot", nm, (x0, x1, y - hc, y - hc + vb, -(wc - ab_), wc - ab_), part=part)
        eF0, eR0 = octagon(hF, wF, xs), octagon(hR, wR, xs)
        dl = max(abs(float(np.linalg.norm(a[1] - a[0]) - np.linalg.norm(b[1] - b[0]))) / 4 for a, b in zip(eF0, eR0))
        if dl > FAST and FAST_MODE == "four":
            # the core's corners cut by rolled slabs as in chain(), to show between the four planks of a fast span
            for tag, a_, v_, ang, sgn in (("T", at_, vt, xs["rt"], 1), ("B", ab_, vb, xs["rb"], -1)):
                tt = a_ * math.sin(math.radians(ang)) + 0.25
                L = math.hypot(a_, v_) + 0.04
                for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
                    my, mz = y + sgn * (hc - v_ / 2), side * (wc - a_ / 2)
                    ny, nz = sgn * math.cos(math.radians(ang)), side * math.sin(math.radians(ang))
                    cy, cz = my - ny * tt / 2, mz - nz * tt / 2
                    add(E, nm + tag + sfx, nm, (x0 + 0.02, x1 - 0.02, cy - tt / 2, cy + tt / 2, cz - L / 2, cz + L / 2), (x, cy, cz), part=part,
                        rot=(sgn * side * ang, 0, 0))
        # the planks: one per facet, from the front section's edge (at x) to the rear's (at x + n). A rectangle cannot follow a
        # trapezoid: at the narrow end it overshoots the corner, at the wide end it falls short, by a quarter of the edge's change, and
        # on the fast-tapering spans (the hip, the neck) that drew splinters and fins at the corners (f3-10). So a span is laid in m
        # planks a facet, each over an equal part of its length (the same flat facet, cut across; no crease between them), m so that
        # no plank is out by more than FIN
        eF, eR = octagon(hF, wF, xs), octagon(hR, wR, xs)
        dl = max(abs(float(np.linalg.norm(a[1] - a[0]) - np.linalg.norm(b[1] - b[0]))) / 4 for a, b in zip(eF, eR))
        m = max(1, math.ceil(dl / FIN - 1e-9))
        t_all = abs(hF - hR) + abs(wF - wR)
        for j in range(m):
            fa_, fb_ = j / m, (j + 1) / m
            h0, w0 = hF + (hR - hF) * fa_, wF + (wR - wF) * fa_
            h1, w1 = hF + (hR - hF) * fb_, wF + (wR - wF) * fb_
            xj, nj = x + n * fa_, n / m
            bF = bend[k] if j == 0 and k > 0 else 0.0
            bR = bend[k + 1] if j == m - 1 and k < K - 1 else 0.0
            for i, ((f0, f1), (r0, r1)) in enumerate(zip(octagon(h0, w0, xs), octagon(h1, w1, xs))):
                mf, mr = (f0 + f1) / 2, (r0 + r1) / 2
                ed = f1 - f0
                lf, lr = float(np.linalg.norm(ed)), float(np.linalg.norm(r1 - r0))
                if max(lf, lr) < 0.05:
                    continue
                fast = dl > FAST
                if fast and FAST_MODE == "four" and i in (1, 3, 5, 7):
                    continue       # the chamfers: the core's own chamfer slabs show at the corners
                ez = np.array([0.0, ed[0], ed[1]]) / lf                  # along the edge (x, y, z)
                ax = np.array([nj, mr[0] - mf[0], mr[1] - mf[1]])
                ax = ax - ez * float(ax @ ez)
                Lc = float(np.linalg.norm(ax))
                ux = ax / Lc                                              # along the plank
                oy = np.cross(ez, ux)                                     # the outer normal
                if float(oy @ np.array([0.0, mf[0], mf[1]])) < 0:
                    oy, ez = -oy, -ez
                # mitre on each joint's bisector: X = X1 - Y tan(bend / 2) at the rear, X0 + Y tan(bend / 2) at the front, for the
                # plank's outer centre line at height Y off the axis (the side planks' centre is near the axis, their ends nearly square);
                # its ends on the crease (a run-on stood out of a ridge as a pale line)
                s0 = mf[0] * math.tan(bF / 2) * Lc / nj
                s1 = Lc * (1 - mr[0] * math.tan(bR / 2) / nj)
                # its long edges pulled in by 0.05 a side, so neighbours along a corner do not meet in a lit edge or fight (f3-10)
                W = (lf + lr) / 2 - 0.1
                if fast and FAST_MODE == "min":
                    W = min(lf, lr) - 0.1
                # thick enough to reach the core: the section's change over the span plus the chamfer's depth plus the core's inset
                t = t_all + 0.6 + (xs["top"] * max(wF, wR) * math.sin(math.radians(xs["rt"])) if i in (1, 7) else
                                   xs["bot"] * max(wF, wR) * math.sin(math.radians(xs["rb"])) if i in (3, 5) else 0.0)
                t = min(t, 0.9 * min(hc, wc) + 0.6)
                o = np.array([xj, y + mf[0], mf[1]])                      # the plank's front outer centre, its origin
                r = euler_xyz(np.array([ux, oy, ez]).T)
                add(E, f"{nm}P{i}" + (f"s{j}" if m > 1 else ""), nm, (o[0] + s0, o[0] + s1, o[1] - t, o[1], o[2] - W / 2, o[2] + W / 2),
                    tuple(o), part=part, rot=r)
    return segs


def slab(E, name, parent, P0, P1, w, t, flat=True, part="flipper", over=0.0, faces=ALL, taper=None):
    """A slab from P0 to P1 (3D): `flat` lies in the plane through the run and the z axis turned (paddles on the ground), otherwise
    it stands upright (a fore flipper against the flank). w: width, t: thickness. Returns the frame's name."""
    P0, P1 = np.asarray(P0, float), np.asarray(P1, float)
    d = P1 - P0
    n = float(np.linalg.norm(d))
    dx, dy, dz = d / n
    # the game turns Rx Ry Rz (Rz first). A run mostly along the body: pitch (Rz) then yaw (Ry), the yaw kept under 90 degrees so an
    # upright slab stays upright. A run mostly up or down (a sea lion's arm): pitch then roll (Rx), so its width stays along the body.
    if abs(dx) >= abs(dy) or flat:
        c = math.copysign(math.hypot(dx, dz), dx if abs(dx) > 1e-6 else 1.0)
        rot = (0.0, D(math.atan2(-dz * (1 if c > 0 else -1), dx * (1 if c > 0 else -1))), D(math.atan2(dy, c)))
    else:
        sa = math.copysign(math.hypot(dy, dz), dy)
        rot = (D(math.atan2(dz / sa, dy / sa)), 0.0, D(math.atan2(sa, dx)))
    F = name + "F"
    x0, y0, z0 = P0
    add(E, F, parent, (x0, x0 + n, y0 - 0.25, y0 + 0.25, z0 - 0.25, z0 + 0.25), tuple(P0), faces=(), rot=rot)
    if flat:
        box = (x0 - over, x0 + n + over, y0 - t / 2, y0 + t / 2, z0 - w / 2, z0 + w / 2)
    else:
        box = (x0 - over, x0 + n + over, y0 - w / 2, y0 + w / 2, z0 - t / 2, z0 + t / 2)
    add(E, name, F, box, tuple(P0), part, faces)
    return F


# ---------------------------------------------------------------------------------------------------------------- the plans
# Sizes in voxels (16 a block); the entity's size scales them (make_pinniped_entity.py: real length / (MODEL_LEN / 16)).
# Node lists were drawn over the photos in reference/photos/graphics/pinnipeds/photos (pinnipeds-f3.md, "Proportions").


PLANS = {
    # harbor seal (and the elephant seal cow): lying, a fat spindle widest just before the middle, a slight banana (head and tail up)
    "seal": dict(kind="phocid", nodes=[(5.0, 4.1, 5.4, 2.7), (8.2, 4.2, 7.5, 3.8), (13.2, 4.15, 8.3, 4.35), (20.0, 3.6, 6.7, 3.5), (25.8, 3.3, 2.3, 1.2)],
                 head=dict(skull=(4.6, 4.6, 2.55), muzzle=(2.1, 2.5, 1.75, 6), tilt=-4, drop=0.2, eye=1.0, jaw=0.7),
                 fore=dict(at=(9.0, 2.5), arm=(2.0, 1.8, 0.5), paddle=(2.4, 1.7, 0.45), dirs=((1.0, -0.4, 0.5), (1.0, -0.12, 0.22))),
                 hind=dict(len=(1.8, 2.8), w=(1.5, 1.6), t=0.4, splay=7, up=8, lobe=16),
                 pivots=dict(head=0, neck=1, chest=2, belly=2, hip=3), spans=["neck", "chest", "belly", "hip"], xsec=dict(top=0.42, bot=0.36, rt=30, rb=40, ws=1.1, ds=0.94), cuts=[0, 1, 2, 2.5, 3, 3.5, 4]),
    # harbor seal pup: a bigger round head, plumper and shorter body, short flippers, big eyes
    "sealpup": dict(kind="phocid", nodes=[(5.6, 4.4, 6.2, 3.1), (8.8, 4.5, 8.3, 4.2), (13.4, 4.45, 8.9, 4.6), (19.8, 3.85, 7.0, 3.65), (25.2, 3.4, 2.3, 1.2)],
                    head=dict(skull=(5.3, 5.3, 2.95), muzzle=(1.8, 2.6, 1.95, 4), tilt=-6, drop=0.0, eye=1.0, jaw=0.6),
                    fore=dict(at=(9.4, 2.6), arm=(1.8, 1.8, 0.5), paddle=(2.0, 1.7, 0.45), dirs=((1.0, -0.4, 0.5), (1.0, -0.12, 0.22))),
                    hind=dict(len=(1.6, 2.4), w=(1.5, 1.5), t=0.4, splay=7, up=8, lobe=16),
                    pivots=dict(head=0, neck=1, chest=2, belly=2, hip=3), spans=["neck", "chest", "belly", "hip"], xsec=dict(top=0.42, bot=0.36, rt=30, rb=40, ws=1.1, ds=0.94), cuts=[0, 1, 2, 2.5, 3, 3.5, 4]),
    # elephant seal weaner: a fat round silver sausage, small head, big dark eyes
    "sealweaner": dict(kind="phocid", nodes=[(4.8, 4.4, 5.8, 3.0), (8.0, 4.7, 8.6, 4.5), (13.0, 4.8, 9.5, 5.15), (19.6, 4.2, 8.0, 4.3), (25.8, 3.35, 2.4, 1.25)],
                       head=dict(skull=(4.4, 4.6, 2.7), muzzle=(1.9, 2.6, 1.9, 4), tilt=-4, drop=0.2, eye=1.0, jaw=0.6),
                       fore=dict(at=(9.0, 2.8), arm=(1.8, 1.8, 0.5), paddle=(2.0, 1.7, 0.45), dirs=((1.0, -0.45, 0.5), (1.0, -0.12, 0.22))),
                       hind=dict(len=(1.6, 2.4), w=(1.5, 1.5), t=0.4, splay=7, up=6, lobe=16),
                       pivots=dict(head=0, neck=1, chest=2, belly=2, hip=3), spans=["neck", "chest", "belly", "hip"], xsec=dict(top=0.42, bot=0.36, rt=30, rb=40, ws=1.1, ds=0.94), cuts=[0, 1, 2, 2.5, 3, 3.5, 4]),
    # northern elephant seal bull, half reared (photo elephantseal-bull-side-1): the chest raised on the fore flippers, the huge neck
    # (the shield) carrying the head forward, the proboscis hanging over the mouth; the hind body long and low
    "sealmale": dict(kind="bull", nodes=[(5.4, 12.0, 6.6, 3.4), (7.4, 9.6, 8.9, 4.55), (11.0, 6.5, 10.5, 5.5), (16.4, 4.6, 9.2, 5.1), (21.4, 3.3, 6.4, 3.6), (26.0, 2.45, 2.2, 1.15)],
                     head=dict(skull=(4.8, 5.0, 2.9), muzzle=(1.4, 2.8, 2.0, 4), tilt=4, drop=-0.2, eye=1.0, jaw=0.7, trunk=(3.4, 2.4, 1.55, 3.0, 1.9, 1.25)),
                     fore=dict(at=(10.6, 3.4), arm=(2.6, 2.4, 0.7), paddle=(2.4, 2.2, 0.5), dirs=((-0.2, -0.75, 0.8), (-1.0, -0.1, 0.5))),
                     hind=dict(len=(1.8, 2.8), w=(1.7, 1.8), t=0.45, splay=12, up=6, lobe=16),
                     pivots=dict(head=0, neck=2, chest=3, belly=3, hip=4), spans=["neck", "neck", "chest", "belly", "hip"], xsec=dict(top=0.45, bot=0.36, rt=30, rb=40), cuts=[0, 1, 2, 3, 4, 4.5, 5]),
    # California sea lion cow, sitting up (californiasealion-cow-trueside-2): the chest raised on the fore flippers, a long slender
    # neck curving up, a small head carried level with a pointed muzzle
    "sealion": dict(kind="otariid", nodes=[(6.8, 15.0, 3.8, 1.85), (8.4, 11.7, 5.2, 2.55), (11.4, 7.9, 7.4, 3.6), (16.6, 4.9, 8.0, 3.9), (22.4, 3.4, 6.2, 3.05), (27.6, 2.45, 2.5, 1.25)],
                    head=dict(skull=(3.8, 3.5, 1.8), muzzle=(2.7, 2.1, 1.2, 10), tilt=-8, drop=0.0, eye=0.9, jaw=0.6, ears=True, round=0.8),
                    fore=dict(at=(12.2, 3.4), blade=(2.6, 0.9, 6.0, 2.4, 3.4, 0.45)),
                    hind=dict(len=(1.6, 3.4), w=(1.6, 2.2), t=0.4, forward=True),
                    pivots=dict(head=0, neck=2, chest=3, belly=3, hip=4), spans=["neck", "neck", "chest", "belly", "hip"], xsec=dict(top=0.5, bot=0.32, rt=30, rb=40), cuts=[0, 1, 2, 3, 4, 4.5, 5]),
    # California sea lion bull: a thicker neck and chest, the tall pale crest on the forehead (sagittal crest), a longer muzzle
    "sealionmale": dict(kind="otariid", nodes=[(6.6, 16.2, 5.6, 2.8), (8.4, 12.4, 7.6, 3.7), (11.8, 8.4, 9.2, 4.5), (17.2, 5.2, 8.9, 4.4), (22.8, 3.7, 6.6, 3.25), (28.0, 2.5, 2.7, 1.35)],
                        head=dict(skull=(4.2, 4.9, 2.1), muzzle=(3.0, 2.3, 1.35, 8), tilt=-6, drop=0.9, eye=0.9, jaw=0.6, ears=True, crest=True),
                        fore=dict(at=(12.6, 3.6), blade=(3.0, 1.0, 6.6, 2.8, 3.8, 0.5)),
                        hind=dict(len=(1.8, 3.6), w=(1.8, 2.4), t=0.4, forward=True),
                        pivots=dict(head=0, neck=2, chest=3, belly=3, hip=4), spans=["neck", "neck", "chest", "belly", "hip"], xsec=dict(top=0.5, bot=0.32, rt=30, rb=40), cuts=[0, 1, 2, 3, 4, 4.5, 5]),
    # Steller bull: a massive maned neck nearly as wide as the chest, a broad bear-like head with a short broad blunt muzzle
    "sealionstellermale": dict(kind="otariid", nodes=[(6.8, 15.6, 7.0, 3.6), (8.6, 12.0, 9.2, 4.6), (12.0, 8.3, 10.4, 5.1), (17.4, 5.2, 9.3, 4.65), (23.0, 3.7, 6.8, 3.35), (27.8, 2.5, 2.8, 1.4)],
                               head=dict(skull=(4.3, 4.4, 2.7), muzzle=(2.0, 2.7, 1.7, 6), tilt=-6, drop=1.0, eye=0.9, jaw=0.7, ears=True),
                               fore=dict(at=(12.8, 3.6), blade=(3.4, 1.1, 6.8, 3.0, 4.2, 0.5)),
                               hind=dict(len=(1.8, 3.6), w=(1.8, 2.4), t=0.4, forward=True),
                               pivots=dict(head=0, neck=2, chest=3, belly=3, hip=4), spans=["neck", "neck", "chest", "belly", "hip"], xsec=dict(top=0.58, bot=0.3, rt=30, rb=40), cuts=[0, 1, 2, 3, 4, 4.5, 5]),
    # sea lion pups: a bigger round head, short muzzle, a short thick neck, a plump body, short flippers
    "sealionpup": dict(kind="otariid", nodes=[(6.6, 13.2, 4.8, 2.4), (8.4, 10.2, 6.4, 3.2), (11.6, 7.2, 8.2, 4.05), (17.0, 4.8, 8.3, 4.15), (22.4, 3.4, 6.2, 3.1), (27.0, 2.45, 2.5, 1.25)],
                       head=dict(skull=(4.6, 4.4, 2.35), muzzle=(1.9, 2.2, 1.3, 8), tilt=-4, drop=0.0, eye=1.0, jaw=0.5, ears=True),
                       fore=dict(at=(12.2, 3.2), blade=(2.2, 0.8, 4.6, 2.2, 3.0, 0.45)),
                       hind=dict(len=(1.4, 2.8), w=(1.5, 2.0), t=0.4, forward=True),
                       pivots=dict(head=0, neck=2, chest=3, belly=3, hip=4), spans=["neck", "neck", "chest", "belly", "hip"], xsec=dict(top=0.5, bot=0.32, rt=30, rb=40), cuts=[0, 1, 2, 3, 4, 4.5, 5]),
}


def rig(kind):
    """(elements, length, spine, plan) of one shape."""
    P = PLANS[kind]
    sp = Spine(P["nodes"])
    E = []
    N = sp.N
    pv = P["pivots"]
    # the animated joints (faceless): belly the root, the chest and the hip on it, the neck on the chest, the head on the neck
    def piv(name, parent, j):
        x, y, d, w = N[j]
        add(E, name, parent, (x - 0.5, x + 0.5, y - d / 2, y + d / 2, -w, w), (x, y, 0.0), faces=())
    piv("belly", None, pv["belly"])
    piv("chest", "belly", pv["chest"])
    piv("neck", "chest", pv["neck"])
    piv("head", "neck", pv["head"])
    piv("hip", "belly", pv["hip"])
    assert len(P["spans"]) == len(N) - 1, kind
    if P["kind"] == "otariid":
        chain(E, sp, P)
    else:
        loft_chain(E, sp, P)
    head(E, sp, P, kind)
    flippers(E, sp, P, kind)
    return E, None, sp, P


def head(E, sp, P, kind):
    """A rounded skull in a frame tilted with the head: a core box, a wider cheek box, a crown on it, the front corners cut by 45-degree
    slabs and the long top edges by small ones (half a voxel: a soft edge, not a brow); a muzzle box and a chin under it. The eye is
    painted on the cheek box's side, just behind the front corner, round, dark, with a catchlight (paint_eye; f3-2: eye boxes read
    as goggles; f3-5: an eye on the corner slab under a big top cut read as a slot under a brow ledge)."""
    H = P["head"]
    x0, y0, d0, w0 = sp.N[0]
    Ls, Hs, Ws = H["skull"]
    Lm, Hm, Wm, droop = H["muzzle"]
    hx = x0 + 0.9             # the skull's back reaches 0.9 into the neck
    hy = y0 + H["drop"]
    add(E, "headF", "head", (hx - Ls, hx, hy - Hs / 2, hy + Hs / 2, -Ws, Ws), (hx, hy, 0.0), faces=(), rot=(0, 0, H["tilt"]))
    sx0 = hx - Ls
    B, T = hy - Hs / 2, hy + Hs / 2
    c = H.get("round", 1.0)   # how much the corners are cut
    t = c * 0.7072 + 0.25     # the corner slabs' thickness (inward, hidden): past the boxes' inner corner, or a slit shows (f3-5)
    Wm = min(Wm, Ws - c + 0.05)   # the muzzle no wider than the skull's front, so it does not hide the eye on the corner slab
    r2 = math.sqrt(2.0)
    ct = 0.5                  # the top edges' cut
    add(E, "skull", "headF", (sx0, hx, B, T, -(Ws - c), Ws - c), part="head")
    add(E, "cheeks", "headF", (sx0 + c, hx, B, T - ct, -Ws, Ws), part="head")
    add(E, "crown", "headF", (sx0 + c, hx, T - ct, T, -(Ws - ct), Ws - ct), part="head", faces=("north", "south", "west", "up"))
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        # the long top edge: the slab's top face on the line from (y T, z Ws - ct) to (y T - ct, z Ws), turned about x
        my, mz = T - ct / 2, (Ws - ct / 2) * side
        cy, cz = my - t / 2 / r2, mz - t / 2 / r2 * side
        L = ct * r2 + 0.04
        add(E, "brow" + sfx, "headF", (sx0 + c, hx, cy - t / 2, cy + t / 2, cz - L / 2, cz + L / 2), (sx0, cy, cz), part="head",
            faces=("north", "south", "west", "up"), rot=(45 * side, 0, 0))
        # the front corner: the slab's west face on the line from (x sx0, z Ws - c) to (x sx0 + c, z Ws), turned about y
        my, mz = T - c / 2, (Ws - c / 2) * side
        mx = sx0 + c / 2
        L = c * r2 + 0.04
        cx, cz = mx + t / 2 / r2, mz - t / 2 / r2 * side
        add(E, "cheek" + sfx, "headF", (cx - t / 2, cx + t / 2, B, T - ct, cz - L / 2, cz + L / 2), (cx, hy, cz), part="head",
            faces=("north", "south", "west", "up", "down"), rot=(0, 45 * side, 0))
    # the muzzle: from inside the skull's front, its top a little under the skull's, drooping; the chin under it
    my1 = hy + Hs / 2 - 0.5 - (Hs - Hm) * (0.62 if H.get("crest") else 0.35)
    my0 = my1 - Hm
    add(E, "muzzle", "headF", (sx0 - Lm, sx0 + 0.6, my0, my1, -Wm, Wm), (sx0 + 0.6, my1, 0.0), part="muzzle", rot=(0, 0, droop))   # + droops
    jw = H["jaw"]
    add(E, "jaw", "headF", (sx0 - Lm + 0.35, sx0 + 1.4, my0 - jw, my0 + 0.3, -(Wm - 0.35), Wm - 0.35), (sx0 + 1.4, my0 + 0.3, 0.0), part="chin")
    if H.get("ears"):    # sea lions: small furled ear flaps, thin planes laid back and out behind the eye, on the cut top edge
        for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
            b = (hx - 1.7, hx - 0.6, T - c - 0.8, T - c + 0.2, Ws - 0.3, Ws)
            add(E, "ear" + sfx, "headF", b if side == LEFT else mirror(b), (hx - 1.7, T - c - 0.3, Ws * side), part="ear", rot=(0, -28 * side, -14))
    # (the California bull's crest is the skull itself: taller, the muzzle set low on its front, so the forehead rises steeply from the
    # muzzle to the crown, and the top painted pale; a separate crest box sat on the head like a hat, gallery 2026-12-21)
    if H.get("trunk"):   # elephant bull: the proboscis from the brow forward and down over the muzzle, then hanging in front of the mouth
        l1, t1, w1, l2, t2, w2 = H["trunk"]
        a = np.array([sx0 + 1.2, hy + Hs / 2 - t1 / 2 - 0.1, 0.0])
        b = a + np.array([-math.cos(math.radians(38)), -math.sin(math.radians(38)), 0.0]) * l1
        cc = b + np.array([-math.cos(math.radians(78)), -math.sin(math.radians(78)), 0.0]) * l2
        slab(E, "trunk", "headF", a, b, 2 * w1, t1, flat=True, part="trunk", over=0.3)
        slab(E, "trunkTip", "headF", b + np.array([0.35, 0.3, 0.0]), cc, 2 * w2, t2, flat=True, part="trunk", over=0.2)


def euler_xyz(M):
    """The game's X, Y, Z angles (it turns an element X @ Y @ Z) of the rotation matrix M (make_whales_f3.py)."""
    b = math.asin(max(-1.0, min(1.0, M[0][2])))
    c = math.atan2(-M[0][1], M[0][0])
    a = math.atan2(-M[1][2], M[2][2])
    r = tuple(math.degrees(v) for v in (a, b, c))
    assert np.allclose(rotm(r), M, atol=1e-6)
    return r


def otariid_fore(E, sp, P):
    """A sea lion's fore flipper as it props the chest (f3-6: long thin straight posts with a paddle read as a body on stilts): the upper
    arm hidden in the chest, the forearm a broad thick blade leaving the chest's bottom and running down, forward and out to a wrist
    near the ground, its flat face turned forward and out so it reads as a blade from the front and three quarters too; then the
    flipper flat on the ground, forward and out, a leathery blade widening toward its tip (two pieces)."""
    F = P["fore"]
    x = F["at"][0]
    aw, at_, pl, pw0, pw1, pt = F["blade"]
    xs = [n[0] for n in sp.N]
    yc = float(np.interp(x, xs, [n[1] for n in sp.N]))
    dd = float(np.interp(x, xs, [n[2] for n in sp.N]))
    hw = float(np.interp(x, xs, [n[3] for n in sp.N]))
    bottom = yc - dd / 2
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        p0 = np.array([x + 0.3, bottom + 1.6, side * max(0.8, hw - 1.3)])     # the elbow, inside the chest
        d1 = np.array([-0.45, -1.0, 0.75 * side]); d1 /= np.linalg.norm(d1)
        wy = pt / 2 + 0.25                                                 # the wrist, just over the ground
        L = (p0[1] - wy) / -d1[1]
        p1 = p0 + d1 * L
        add(E, "fore" + sfx, "chest", (p0[0] - 0.5, p0[0] + 0.5, p0[1] - 0.5, p0[1] + 0.5, p0[2] - 0.5, p0[2] + 0.5), tuple(p0), faces=())
        nf = np.array([-0.45, 0.0, 0.9 * side]); nf /= np.linalg.norm(nf)   # the blade's flat face: out and a little forward
        zd = np.cross(nf, d1); zd /= np.linalg.norm(zd)
        yd = np.cross(zd, d1)
        r = euler_xyz(np.array([d1, yd, zd]).T)
        add(E, "foreArm" + sfx, "fore" + sfx, (p0[0], p0[0] + L + 0.35, p0[1] - at_ / 2, p0[1] + at_ / 2, p0[2] - aw / 2, p0[2] + aw / 2), tuple(p0),
            part="flipper", rot=r)
        add(E, "foreTip" + sfx, "fore" + sfx, (p1[0] - 0.5, p1[0] + 0.5, p1[1] - 0.5, p1[1] + 0.5, p1[2] - 0.5, p1[2] + 0.5), tuple(p1), faces=())
        d2 = np.array([-1.0, -0.02, 0.62 * side]); d2 /= np.linalg.norm(d2)
        q0 = p1 - d2 * 0.4
        q1 = p1 + d2 * pl * 0.5
        slab(E, "forePaddle" + sfx, "foreTip" + sfx, q0, q1 + d2 * 0.3, pw0, pt, flat=True, part="paddle")
        slab(E, "forePaddleTip" + sfx, "foreTip" + sfx, q1 - np.array([0, 0.03, 0]), p1 + d2 * pl - np.array([0, 0.03, 0]), pw1, pt * 0.85,
             flat=True, part="paddle")


def flippers(E, sp, P, kind):
    F = P["fore"]
    xr, yr = F["at"]
    # the shoulder sits low on the chest's side
    def body_hw(x):
        xs = [n[0] for n in sp.N]
        return float(np.interp(x, xs, [n[3] for n in sp.N]))
    zr = body_hw(xr) - (0.5 if P["kind"] != "phocid" else 0.3)
    oto = P["kind"] in ("otariid",) or P["kind"] == "bull"
    if P["kind"] == "otariid":
        otariid_fore(E, sp, P)
    else:
        (al, aw, at), (pl, pw, pt) = F["arm"], F["paddle"]
        d1, d2 = (np.array(v, float) / np.linalg.norm(v) for v in F["dirs"])
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        if P["kind"] == "otariid":
            break
        m = np.array([1, 1, side], float)
        p0 = np.array([xr, yr, zr * side])
        p1 = p0 + d1 * m * al
        p2 = p1 + d2 * m * pl
        add(E, "fore" + sfx, "chest", (p0[0] - 0.5, p0[0] + 0.5, p0[1] - 0.5, p0[1] + 0.5, p0[2] - 0.5, p0[2] + 0.5), tuple(p0), faces=())
        slab(E, "foreArm" + sfx, "fore" + sfx, p0, p1, aw, at, flat=False, part="flipper", over=0.3)
        add(E, "foreTip" + sfx, "fore" + sfx, (p1[0] - 0.5, p1[0] + 0.5, p1[1] - 0.5, p1[1] + 0.5, p1[2] - 0.5, p1[2] + 0.5), tuple(p1), faces=())
        slab(E, "forePaddle" + sfx, "foreTip" + sfx, p1, p2, pw, pt, flat=oto, part="paddle", over=0.2)
    Hd = P["hind"]
    xt, yt, dt, wt = sp.N[-1]
    (l1, l2), (w1, w2), t = Hd["len"], Hd["w"], Hd["t"]
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        if Hd.get("forward"):   # sea lions ashore: the hind flippers turned forward and out under the hips, flat on the ground
            xh, yh, dh, wh = sp.N[-2]
            p0 = np.array([xh + 0.4, 0.45, wh * 0.55 * side])
            d1 = np.array([-0.25, -0.04, 0.97 * side])
            d2 = np.array([-0.82, -0.02, 0.57 * side])
            d1, d2 = d1 / np.linalg.norm(d1), d2 / np.linalg.norm(d2)
            p1 = p0 + d1 * l1
            p2 = p1 + d2 * l2
            add(E, "hind" + sfx, "hip", (p0[0] - 0.4, p0[0] + 0.4, p0[1] - 0.4, p0[1] + 0.4, p0[2] - 0.4, p0[2] + 0.4), tuple(p0), faces=())
            slab(E, "hindBase" + sfx, "hind" + sfx, p0, p1, w1, t, flat=True, part="hindflipper", over=0.2)
            add(E, "hindTip" + sfx, "hind" + sfx, (p1[0] - 0.4, p1[0] + 0.4, p1[1] - 0.4, p1[1] + 0.4, p1[2] - 0.4, p1[2] + 0.4), tuple(p1), faces=())
            slab(E, "hindFan" + sfx, "hindTip" + sfx, p1, p2, w2, t * 0.8, flat=True, part="hindflipper", over=0.15)
            continue
        # seals: held together behind like a tail, each an upright fan of two lobes, a little apart and up
        p0 = np.array([xt - 0.6, yt, 0.36 * side])
        a, sp_ = math.radians(Hd["up"]), math.radians(Hd["splay"])
        d1 = np.array([math.cos(a) * math.cos(sp_), math.sin(a), math.cos(a) * math.sin(sp_) * side])
        p1 = p0 + d1 * l1
        add(E, "hind" + sfx, "hip", (p0[0] - 0.4, p0[0] + 0.4, p0[1] - 0.4, p0[1] + 0.4, p0[2] - 0.4, p0[2] + 0.4), tuple(p0), faces=())
        slab(E, "hindBase" + sfx, "hind" + sfx, p0, p1, w1, t, flat=False, part="hindflipper", over=0.2)
        add(E, "hindTip" + sfx, "hind" + sfx, (p1[0] - 0.4, p1[0] + 0.4, p1[1] - 0.4, p1[1] + 0.4, p1[2] - 0.4, p1[2] + 0.4), tuple(p1), faces=())
        for tag, lob in (("", 1), ("B", -1)):
            al = a + math.radians(Hd["lobe"]) * lob
            dl = np.array([math.cos(al) * math.cos(sp_), math.sin(al), math.cos(al) * math.sin(sp_) * side])
            q0 = p1 - d1 * 0.5 + np.array([0, 0.35 * lob, 0])
            slab(E, "hindFan" + tag + sfx, "hindTip" + sfx, q0, q0 + dl * l2, w2, t * 0.8, flat=False, part="hindflipper", over=0.0)


# ------------------------------------------------------------------------------------------------------------------ the skins

TEX = {
    # harbor seal: a dark grey back, silver flanks and a pale belly, all over dark round spots, denser and with pale rings on the back
    "harborseal-male": dict(dorsal="#46453f", flank="#8a877d", ventral="#cfcabc", muzzle="#5e5b54", flipper="#33322e", nose="#1a1917",
                            spots=(80, "#1f1e1c", "#b8b3a5"), pad="#b9b4a7"),
    "harborseal-female": dict(dorsal="#514d45", flank="#958f82", ventral="#d6d0c0", muzzle="#66625a", flipper="#3a3833", nose="#1c1a18",
                              spots=(70, "#24221f", "#c0baab"), pad="#c2bcad"),
    "harborseal-pup": dict(dorsal="#5f5e5a", flank="#a19e96", ventral="#dcd8cd", muzzle="#76736c", flipper="#45443f", nose="#1e1d1b",
                           spots=(55, "#2c2b28", "#c4c0b5"), pad="#cbc7bc"),
    # elephant seals: the bull grey-brown with a bare, pinkish, scarred chest shield and a darker wrinkled proboscis
    "elephantseal-male": dict(dorsal="#433d35", flank="#6c645a", ventral="#857c6e", muzzle="#5a5248", flipper="#302b26", nose="#221e1b",
                              shield="#b38a7c", scars="#e6d6c8", trunk="#3f3730"),
    "elephantseal-female": dict(dorsal="#4f463b", flank="#7b7062", ventral="#a39885", muzzle="#655b4f", flipper="#38322b", nose="#1f1c19", pad="#8d8372"),
    "elephantseal-pup": dict(dorsal="#5c5b57", flank="#99968d", ventral="#c3bfb3", muzzle="#6e6c67", flipper="#3f3e3a", nose="#1e1d1b", pad="#a7a39a"),
    # California sea lions: the bull dark chocolate with the pale tan crest; the cow golden tan, the back darker; the pup dark brown
    "californiasealion-male": dict(dorsal="#2a211a", flank="#3f3127", ventral="#56453a", muzzle="#3a2f27", flipper="#1c1612", nose="#120e0c",
                                   crest="#b99a72", scars="#8f7a66", pad="#6a5848"),
    "californiasealion-female": dict(dorsal="#6a4d30", flank="#9c7850", ventral="#c9a87c", muzzle="#7d6043", flipper="#3a2b1d", nose="#1a130e", pad="#bea078"),
    "californiasealion-pup": dict(dorsal="#2c2119", flank="#45362a", ventral="#6c5947", muzzle="#3c3026", flipper="#1d1611", nose="#110d0b", pad="#6f5d4b"),
    # Steller sea lions: the bull pale tawny with a darker rusty mane over the neck and chest, the belly dark; the cow buff, the pup dark brown
    "stellersealion-male": dict(dorsal="#c19a62", flank="#a9844f", ventral="#6a5038", muzzle="#93704a", flipper="#3a2c20", nose="#17110d", head="#86633d",
                                mane="#7e5a36", pad="#9b7a55"),   # (no pale scar speckle: f3-3)
    "stellersealion-female": dict(dorsal="#c8a673", flank="#b39060", ventral="#7a6246", muzzle="#b19065", flipper="#3f3124", nose="#18120e", pad="#b89870",
                                 head="#a8875c"),
    "stellersealion-pup": dict(dorsal="#3a2c20", flank="#4e3e2f", ventral="#6c5946", muzzle="#463728", flipper="#211912", nose="#120e0b", pad="#6c5a48"),
}
SHAPE_OF = mp.SHAPE_OF
DEFAULT_TEX = {"sealpup": "harborseal-pup", "sealweaner": "elephantseal-pup", "sealionpup": "californiasealion-pup", "seal": "harborseal-male",
               "sealmale": "elephantseal-male", "sealion": "californiasealion-female", "sealionmale": "californiasealion-male",
               "sealionstellermale": "stellersealion-male"}


def rotm(rot):
    ax, ay, az = (math.radians(v) for v in rot)
    rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    return rx @ ry @ rz


def world_normal(e, ab, n):
    v = np.asarray(n, float)
    el = e
    while el is not None:
        if any(el.rot):
            v = rotm(el.rot) @ v
        el = ab.get(el.parent)
    return v


def mixc(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def spot_field(name, sp, spec):
    """Spot centres on the body surface (3D), radii and which ones have a pale ring."""
    n, dk, rg = spec["spots"]
    rng = np.random.default_rng(sum(map(ord, name)) * 31 + 7)
    total = sp.s0[-1]
    pts, rad, ring = [], [], []
    tries = 0
    while len(pts) < n and tries < n * 40:
        tries += 1
        s = rng.uniform(0.4, total - 0.2)
        ang = rng.uniform(-math.pi * 0.62, math.pi * 0.62) if rng.random() < 0.72 else rng.uniform(-math.pi, math.pi)
        # the angle round the cross section from the back (0) to the belly (pi); denser on the back
        i = int(np.searchsorted(sp.s0, s, side="right") - 1)
        i = min(max(i, 0), len(sp.len) - 1)
        t = (s - sp.s0[i]) / sp.len[i]
        a, b = sp.N[i], sp.N[i + 1]
        cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        dep, hw = a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t
        nx, ny = -math.sin(sp.th[i]), math.cos(sp.th[i])
        v, lat = math.cos(ang), math.sin(ang)
        if v < -0.55 and rng.random() < 0.8:
            continue   # few on the belly
        p = np.array([cx + nx * v * dep / 2, cy + ny * v * dep / 2, lat * hw])
        # small and sparse (f3-3: blocks of 3 x 3 texels made the box grid stand out): dots of 1 to 2 texels, and on the back some
        # rings, a dark one-texel ring round a pale middle
        u_ = rng.random()
        isring = v > 0.1 and u_ < 0.3
        r = rng.uniform(0.8, 0.95) if isring else rng.uniform(0.28, 0.5)
        if any(np.linalg.norm(p - q_) < (r + r_) + 0.9 for q_, r_ in zip(pts, rad)):
            continue   # no two spots run together
        pts.append(p)
        rad.append(r)
        ring.append(isring)
    return np.array(pts), np.array(rad), np.array(ring), srgb(dk), srgb(rg)


END_K = 1.1


def paint(kind, name, E, W, H, sp, P):
    spec = TEX[name]
    col = {k: srgb(v) for k, v in spec.items() if isinstance(v, str)}
    rng = np.random.default_rng(sum(map(ord, name)) * 7919)
    img = np.zeros((H * PPV, W * PPV, 4), float)
    ab = {e.name: e for e in E}
    spots = spot_field(name, sp, spec) if "spots" in spec else None
    oto = P["kind"] == "otariid"
    total = sp.s0[-1]
    headE = ab["skull"]
    for e in E:
        faces = e.faces
        if re.fullmatch(r"seg\d+P\d(s\d+)?", e.name):
            # the outer face last: a box's faces share the texel on each fractional border of its net, and whichever face is painted
            # last owns it; with the plank's inner face last, its value ran along the outer face's edge as a line at every joint and
            # corner (f3-10's "thin light lines along the creases")
            faces = [f for f in faces if f != "up"] + [f for f in faces if f == "up"]
        for f in faces:
            u1, v1, u2, v2 = e.uv[f]
            # every texel the face's uv touches, not the rounded ones: the chain's boxes are not whole texels, and a face's edge sampled
            # an unpainted (alpha 0) texel, which the game draws see-through: the pale and dark slits of f3-5
            u1, u2, v1, v2 = min(u1, u2), max(u1, u2), min(v1, v2), max(v1, v2)
            px0, py0 = int(math.floor(u1 * PPV + 1e-6)), int(math.floor(v1 * PPV + 1e-6))
            px1, py1 = int(math.ceil(u2 * PPV - 1e-6)), int(math.ceil(v2 * PPV - 1e-6))
            wpx, hpx = px1 - px0, py1 - py0
            if wpx <= 0 or hpx <= 0:
                continue
            P0 = face_points(e, f, wpx, hpx)
            Pw = world_points(e, ab, P0)
            nw = world_normal(e, ab, NORMAL[f])
            plank = re.fullmatch(r"seg\d+P\d(s\d+)?", e.name) is not None
            if plank and f != "up":
                # a true seal's plank: its sides and ends (slivers at the corners and the joints) painted in the value of the plank's
                # own outer face, not lit by their own facing (f3-10: lighter, they read as cracks and splinters)
                nw = world_normal(e, ab, NORMAL["up"])
            part = e.part
            s, v, lat, dep, hw = sp.coords(Pw)
            u = s / total                                  # 0 at the head end, 1 at the tail
            # round the cross section: 1 on the back, 0.5 on the flank, 0 under the belly
            k = (np.arctan2(v, np.abs(lat) + 1e-3) / math.pi + 0.5)
            if part in ("head", "muzzle", "chin", "eye", "ear", "crest", "trunk"):
                # the head: by height in the head and the face's normal
                hy0, hy1 = headE.box[2], headE.box[3]
                hk = np.clip((P0[..., 1] - hy0) / (hy1 - hy0), 0, 1) if part in ("head", "crest") else np.full(P0.shape[:2], 0.35)
                k = np.clip(0.25 + 0.75 * hk * (0.6 + 0.4 * max(0.0, nw[1])), 0, 1)
                if nw[1] > 0.6:
                    k = np.maximum(k, 0.85)
                if nw[1] < -0.6:
                    k = np.minimum(k, 0.15)
            elif part in ("flipper", "paddle", "hindflipper"):
                k = np.full(P0.shape[:2], 0.5)
            dorsal, flank, ventral = col["dorsal"], col["flank"], col["ventral"]
            # a soft countershade down the flank: two wide blends, a little noise, quantised in sixths as hand pixelling (f3-3: the
            # narrow stepped blends read plate by plate)
            jag = (vnoise(Pw, (1.6, 1.6, 1.6), 3) - 0.5) * 0.10 + (rng.random(k.shape) - 0.5) * 0.04
            kk = k + jag
            c = mixc(ventral, flank, np.round(np.clip((kk - 0.16) / 0.26, 0, 1) * 6) / 6)
            c = mixc(c, dorsal, np.round(np.clip((kk - 0.46) / 0.32, 0, 1) * 6) / 6)
            if part in ("head", "crest"):
                c = mixc(c, col["muzzle"], 0.25)
                if "head" in col:     # (f3-2: the Steller's head came out a pale tan box over a darker neck: matched to the neck)
                    c = mixc(c, col["head"], 0.8)
            if part == "muzzle":
                c = c * 0.25 + col["muzzle"] * 0.75
                if "pad" in col:   # pale whisker pads on the muzzle's sides and lower front
                    low = np.clip((my_low(ab) - P0[..., 1]) / 1.2 + 0.6, 0, 1)
                    c = mixc(c, col["pad"], low * (0.55 if f in ("north", "south", "west") else 0.2))
            if part == "chin":
                c = mixc(col["muzzle"], col.get("pad", col["ventral"]), 0.45) * 0.92
            if part == "neck" and "mane" in col:   # the Steller's mane: rusty, darker toward the head and down the throat
                c = mixc(c, col["mane"], np.clip((0.36 - u) / 0.2, 0, 0.8) * np.clip(1.2 - kk * 0.6, 0.5, 1.0))
            if part in ("flipper", "paddle", "hindflipper"):
                base = col["flipper"]
                if part == "flipper" and oto:      # the sea lion's forearm: dark and leathery, a little fur (f3-7; was 0.55 furred)
                    c = mixc(base, flank, 0.3)
                elif part == "flipper":            # the seal's short fore flipper: furred, a little darker than the flank
                    c = mixc(base, flank, 0.6)
                else:
                    c = base * (1.0 + 0.18 * (f in ("up",)))
            if part == "ear":   # (a near-black ear right behind the eye read as a second eye: a shade under the head's colour)
                c = mixc(c, col["flipper"], 0.3)
            if part == "trunk":
                c = col["trunk"] * 1.0
                wr = (np.floor(Pw[..., 1] * 1.6 + Pw[..., 0] * 0.4) % 2 == 0)   # wrinkles across it
                c = c * np.where(wr, 0.82, 1.06)[..., None]
            if part == "crest":
                c = mixc(c, col["crest"], 0.85)
            if part == "head" and "crest" in col:   # the pale forehead fades down from the crest
                # a soft pale forehead: strongest on the front of the crown, fading back over the top and down the face
                fx = np.clip(1.0 - (P0[..., 0] - headE.box[0]) / 3.0, 0, 1)
                fy = np.clip((P0[..., 1] - (headE.box[3] - 2.6)) / 2.0, 0, 1)
                pa = np.clip(fx * fy * 1.3, 0, 0.7)
                pa = np.round(pa * 6) / 6
                c = mixc(c, col["crest"], pa)
            # the elephant bull's shield: the bare chest and neck front, pinkish grey, scarred and wrinkled
            if "shield" in col and part in ("neck", "body"):
                sh = np.clip(1.0 - np.abs(u - 0.15) / 0.14, 0, 1) * np.clip(1.3 - kk, 0, 1)
                sh = np.clip(sh * 1.6, 0, 1)
                c = mixc(c, col["shield"] * (0.9 + 0.2 * vnoise(Pw, (1.0, 1.0, 1.0), 5))[..., None], sh * 0.9)
                # creases: dark wavy folds across the neck, a texel wide
                fold = (np.floor(s * 1.5 + 0.9 * np.sin(Pw[..., 1] * 0.6 + Pw[..., 2] * 0.5)) % 3 == 0) & (sh > 0.2) & (vnoise(Pw, (0.6, 1.5, 0.6), 41) > 0.3)
                c[fold] = c[fold] * 0.72
                # scars: pale short streaks, slanting, from fights
                st1 = vnoise(Pw * np.array([1.0, 1.0, 1.0]) + Pw[..., [1, 0, 2]] * np.array([0.9, -0.9, 0.0]), (4.5, 0.7, 4.5), 9)
                scar = (st1 > 0.80) & (sh > 0.3)
                c[scar] = col["scars"] * (0.9 + 0.15 * rng.random((scar.sum(), 1)))
            # California bull: a few pale scars on the neck
            if "scars" in col and "shield" not in col and part == "neck" and f not in ("down",):
                scar = (vnoise(Pw, (4.0, 0.8, 4.0), 13) > 0.86)
                c[scar] = mixc(c[scar], col["scars"], 0.7)
            # spots: round dark blotches with ragged edges, some with a pale ring, none under the belly
            if spots is not None and part in ("body", "neck", "head"):
                cs, rad, ring, dk, rg = spots
                if len(cs):
                    # sampled 2 x 2 per texel: a texel half covered takes half the tone, so a spot's corners round off instead of
                    # leaving square blocks
                    P2 = world_points(e, ab, face_points(e, f, wpx * 2, hpx * 2))
                    dd = np.linalg.norm(P2[..., None, :] - cs[None, None, :, :], axis=-1)
                    wob = 0.7 + 0.6 * vnoise(P2, (2.6, 2.6, 2.6), 21)[..., None]
                    r = dd / (rad[None, None, :] * wob)
                    blot = ((r < 1.0) & ~ring[None, None, :]).any(-1) | ((r >= 0.5) & (r < 1.0) & ring[None, None, :]).any(-1)
                    halo = ((r < 0.5) & ring[None, None, :]).any(-1) & ~blot
                    cov = lambda m: np.round(m.reshape(hpx, 2, wpx, 2).mean((1, 3)) * 2) / 2
                    cb, ch = cov(blot), cov(halo)
                    c = mixc(c, np.broadcast_to(rg, c.shape), ch * 0.5)
                    c = mixc(c, np.broadcast_to(dk, c.shape), cb * 0.7)
            # fur: short strokes along the body (stretched noise in body coordinates), quantised as hand pixelling, plus a jitter
            Q = np.stack([s * 0.55, v * dep * 1.6, Pw[..., 2] * 1.6], -1)
            g1 = vnoise(Q, (1.0, 1.0, 1.0), 4)
            g = rng.random(k.shape)
            g = np.round((0.55 * g + 0.45 * np.roll(g, 1, axis=1) - 0.5) * 4) / 4
            amp = 0.05 if part in ("flipper", "paddle", "hindflipper", "eye", "trunk") else 0.075
            c = c * (1.0 + 0.16 * (g1 - 0.5) + amp * g)[..., None]
            # (on a dark coat a multiply leaves the fur flat, stylecheck's "flat": the strokes get an added step there as well)
            c = c + ((g * 16 + (g1 - 0.5) * 10) * np.clip(1 - c.mean(-1) / 110, 0, 1))[..., None]
            # baked light: the underside darker, the back a little lighter on the sea lions (wet sheen on the upper flank)
            if part not in ("eye",):
                c = c * (0.86 + 0.14 * np.clip(k + 0.15, 0, 1))[..., None]
                if f in ("north", "south", "east", "west") and part in ("body", "neck") and not plank:
                    band = np.clip(1 - np.abs(k - 0.7) / 0.12, 0, 1)
                    c = c * (1 + 0.06 * band * (g > 0))[..., None]
            if nw[1] < -0.7:
                c = c * 0.82
            # a box's end face (the ring round the smaller box tucked into it) is shaded darker by the game than the flank beside it
            # (east and west faces); at x0.85 it read as dark straps round the octagonal body offline (f3-5), so it is painted a little
            # lighter, END_K, and the ring reads as the same coat turning a corner (f3-1's light rims were knuckle boxes, gone)
            if plank:
                pass       # (the plank's sides and ends: the outer face's value, set above)
            elif e.name.startswith("seg") and f in ("east", "west"):
                if P["kind"] == "otariid":
                    # the sea lions' end rings face up and forward on the pitched neck and chest and were lit as a pale band (f3-7);
                    # made darker, they read as dark straps. So each ring texel is painted as the coat beside it, scaled by the light
                    # the flank there gets over the light the ring gets, both from how much they face the sky (the sun's bearing
                    # turns with the animal, its height does not): the ring then shows about the flank's own tone
                    side_up = v / np.sqrt(v * v + lat * lat + 1e-6)
                    comp = np.clip((0.7 + 0.3 * side_up) / (0.7 + 0.3 * float(nw[1])), 0.75, 1.05)
                    c = c * comp[..., None]
                else:
                    c = c * END_K
            # the face: nose, nostrils, eye, whisker dots
            if part == "muzzle":
                c = face_marks(c, P0, f, e, col, kind)
            if part == "eye":
                c = np.broadcast_to(srgb("#0d0b0a"), c.shape).copy()
                if f in ("north", "south") and c.shape[0] >= 2 and c.shape[1] >= 2:
                    c[0, 0] = srgb("#5a5550")   # one dull wet glint, top front
            if e.name == "cheeks" and f in ("north", "south"):
                c = paint_eye(c, P0, e, 1.0 if kind in ("sealion", "sealionmale", "sealionstellermale") else 1.5)
            c = np.clip(c, 0, 255)
            img[py0:py1, px0:px1, :3] = c
            img[py0:py1, px0:px1, 3] = 255
    out = np.clip(np.rint(img), 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def my_low(ab):
    m = ab["muzzle"].box
    return (m[2] + m[3]) / 2


def face_marks(c, P0, f, e, col, kind):
    """The muzzle: two small nostril marks on its top at the front, a thin darker mouth line, whisker pits on the pads.
    (f3-1, f3-2: a dark nose band or nostril blocks across the front read as an open box mouth)"""
    x0, x1, y0, y1, z0, z1 = e.box
    hwm = (z1 - z0) / 2
    az = np.abs(P0[..., 2])
    if f == "west":
        mouth = (P0[..., 1] < y0 + 0.5) & (az < hwm * 0.6)
        c[mouth] = c[mouth] * 0.82
    if f in ("north", "south"):
        row = np.floor((P0[..., 1] - y0) * 2).astype(int)
        colx = np.floor((P0[..., 0] - x0) * 2).astype(int)
        pits = (row >= 1) & (row <= 3) & ((row + colx) % 3 == 0) & (P0[..., 0] < x0 + 1.6)
        c[pits] = c[pits] * 0.78
        mouth = (P0[..., 1] < y0 + 0.5) & (P0[..., 0] < x0 + 1.2)
        c[mouth] = c[mouth] * 0.82
    if f == "up":
        # the nose: a slightly darker pad at the front edge, two nostril marks one texel each, set apart
        front = P0[..., 0] < x0 + 0.5
        pad = front & (az < hwm * 0.55)
        c[pad] = mixc(c[pad], col["nose"], 0.3)
        nost = front & (az > hwm * 0.18) & (az < hwm * 0.18 + 0.5)
        c[nost] = mixc(c[nost], col["nose"], 0.75)
    return c


def paint_eye(c, P0, e, es):
    """The eye on the cheek box's side, just behind the front corner, a texel under its top: es x es (3 x 3 texels on the seals and
    the pups, 2 x 2 on the adult sea lions), dark brown-black with one black pupil texel and one catchlight texel at its upper front,
    a soft one-texel darker ring round it. Round and on the surface: no box, no slot (f3-5)."""
    x0, x1, y0, y1, z0, z1 = e.box
    u, v = P0[..., 0] - x0, y1 - P0[..., 1]          # from the box's front and from its top
    ex0, ey0 = 0.5, 0.5
    core = (u > ex0) & (u < ex0 + es) & (v > ey0) & (v < ey0 + es)
    ring = (u > ex0 - 0.5) & (u < ex0 + es + 0.5) & (v > ey0 - 0.5) & (v < ey0 + es + 0.5) & ~core
    # the ring's corners left out, so it reads round
    cu = (u < ex0) | (u > ex0 + es)
    cv = (v < ey0) | (v > ey0 + es)
    ring &= ~(cu & cv)
    # the eye and its ring kept just above stepcheck's floor (0.35 of the head's ground) on a pale coat; only the pupil is black
    ground = float(c[~core & ~ring].mean()) if (~core & ~ring).any() else 100.0
    base = srgb("#2b1f19")
    base = base * max(1.0, 0.38 * ground / float(base.mean()))
    dk = srgb("#1c1612")
    dk = dk * max(1.0, 0.38 * ground / float(dk.mean()))
    c[ring] = mixc(c[ring], dk, 0.4)
    c[core] = base
    idx = np.argwhere(core)
    if len(idx):
        rows, cols = idx[:, 0], idx[:, 1]
        # the pupil: the middle texel (3 x 3) or the lower back one (2 x 2); the catchlight: the top texel nearest the nose
        pr, pc = int(np.round(rows.mean() + (0.25 if es < 1.5 else 0))), None
        mid_u = u[core].mean()
        back = idx[np.argmin(np.abs(u[core] - (mid_u + (0.25 if es < 1.5 else 0.0))) + np.abs(rows - pr) * 0.01)]
        c[back[0], back[1]] = srgb("#0b0807")
        top = idx[rows == rows.min()]
        fr = top[np.argmin(u[top[:, 0], top[:, 1]])]
        c[fr[0], fr[1]] = srgb("#c9cdcc")
    return c


# ---------------------------------------------------------------------------------------------------------------- animations

def mk(kind):
    """{code: (frames, loop, fn(t) -> {element: {rx, ry, rz, ox, oy, oz, sx, sy, sz}})}. Rest poses: a seal lying, a sea lion sitting
    up, the elephant bull half reared; each animation is relative to that."""
    plan = PLANS[kind]["kind"]
    oto, bull = plan == "otariid", plan == "bull"
    A = {}
    out = lambda side, deg: -side * deg
    st = lambda s: dict(sx=1 + 0.5 * s, sy=1 + s, sz=1 + 0.5 * s)
    Sn = lambda x: math.sin(2 * math.pi * x)

    def idle(t):
        return {"chest": dict(rz=0.0, **st(0.025 * Sn(t))), "belly": st(0.02 * Sn(t - 0.08)),
                "neck": dict(rz=-1.5 * Sn(t), ry=6 * Sn(t)), "head": dict(rz=1.5 * Sn(2 * t), ry=18 * Sn(t) * (0.6 + 0.4 * Sn(t))),
                "jaw": dict(rz=0.0), "hindTipL": dict(ry=out(LEFT, 4 * Sn(t))), "hindTipR": dict(ry=out(RIGHT, 4 * Sn(t + 0.3)))}
    A["idle"] = (90, True, idle)

    # lying down (the sea lions and the bull lower the chest; the seals lay the head down), an occasional look round
    low = (22, 24, -40) if oto else (18, 6, -16) if bull else (0, 10, 4)

    def rest(t):
        up = bump(t, 0.40, 0.48, 0.66, 0.76)
        look = bump(t, 0.50, 0.56, 0.62, 0.72) * Sn(t * 3)
        return {"chest": dict(rz=low[0] - 6 * up, **st(0.02 * Sn(2 * t))), "belly": st(0.02 * Sn(2 * t - 0.1)),
                "neck": dict(rz=low[1] - 18 * up, ry=10 * look), "head": dict(rz=low[2] - 8 * up, ry=24 * look),
                "foreL": dict(rz=-30 if oto else 0), "foreR": dict(rz=-30 if oto else 0),
                "hindL": dict(ry=out(LEFT, 6)), "hindR": dict(ry=out(RIGHT, 6))}
    A["rest"] = (120, True, rest)

    def sleep(t):
        return {"chest": dict(rz=low[0], **st(0.03 * Sn(2 * t))), "belly": st(0.026 * Sn(2 * t - 0.1)),
                "neck": dict(rz=low[1] + 8 + 1.2 * Sn(2 * t)), "head": dict(rz=low[2] + 8, ry=-8),
                "foreL": dict(rz=-30 if oto else 0), "foreR": dict(rz=-30 if oto else 0),
                "hindL": dict(ry=out(LEFT, 8)), "hindR": dict(ry=out(RIGHT, 8))}
    A["sleep"] = (120, True, sleep)

    def stand(t):   # alert: the chest a little higher, the head up and turning
        if oto or bull:
            return {"chest": dict(rz=-6, **st(0.02 * Sn(t))), "neck": dict(rz=-6, ry=10 * Sn(t)), "head": dict(rz=4, ry=24 * Sn(t) * (0.5 + 0.5 * Sn(t)))}
        return {"chest": dict(rz=-12, **st(0.02 * Sn(t))), "neck": dict(rz=-8, ry=8 * Sn(t)), "head": dict(rz=10, ry=22 * Sn(t) * (0.5 + 0.5 * Sn(t))),
                "foreL": dict(rz=-10), "foreR": dict(rz=-10)}
    A["stand"] = (60, True, stand)

    def locomote(a):
        def fn(t):
            if oto:   # on four flippers: the fore flippers swing, the hips follow
                return {"belly": dict(oy=0.3 * a * Sn(2 * t + 0.1), ry=3 * a * Sn(t)), "chest": dict(rz=4 * a * Sn(2 * t), ry=-5 * a * Sn(t)),
                        "neck": dict(rz=-3 * a * Sn(2 * t + 0.2), ry=6 * a * Sn(t + 0.25)), "head": dict(rz=2 * a * Sn(2 * t + 0.3)),
                        "hip": dict(ry=7 * a * Sn(t), rz=3 * a * Sn(2 * t)),
                        "foreL": dict(rz=24 * a * Sn(t)), "foreR": dict(rz=24 * a * Sn(t + 0.5)),
                        "foreTipL": dict(rz=-10 * a * max(0, Sn(t))), "foreTipR": dict(rz=-10 * a * max(0, Sn(t + 0.5))),
                        "hindL": dict(ry=out(LEFT, 12 * a * Sn(t + 0.5))), "hindR": dict(ry=out(RIGHT, 12 * a * Sn(t)))}
            reach = 0.5 + 0.5 * Sn(t)   # seals and the bull: hump along on the belly
            base = 14 if bull else 0
            return {"belly": dict(oy=0.5 * a * max(0, Sn(t - 0.25)), rz=-4 * a * Sn(t - 0.25)),
                    "chest": dict(rz=base - 10 * a * reach, ry=-4 * a * Sn(2 * t)), "neck": dict(rz=8 * a * reach, ry=5 * a * Sn(2 * t + 0.25)),
                    "head": dict(rz=2 * a * reach, ry=-6 * a * Sn(2 * t)), "hip": dict(rz=5 * a * Sn(t - 0.25), ry=4 * a * Sn(2 * t)),
                    "foreL": dict(ry=out(LEFT, 30 * a * max(0, Sn(t)))), "foreR": dict(ry=out(RIGHT, 30 * a * max(0, Sn(t)))),
                    "hindL": dict(ry=out(LEFT, 6 * a * Sn(t - 0.25))), "hindR": dict(ry=out(RIGHT, 6 * a * Sn(t - 0.25)))}
        return fn
    A["walk"] = (32, True, locomote(0.8))
    A["run"] = (20, True, locomote(1.5))

    flat = (24, 30, -50) if oto else (22, 8, -22) if bull else (0, 0, 0)

    def swimmer(amp):
        def fn(t):
            d = {"belly": dict(oy=0.3 * amp * Sn(t), rz=2.5 * amp * Sn(t - 0.2)),
                 "chest": dict(rz=flat[0] - 3 * amp * Sn(t - 0.1), ry=-5 * amp * Sn(t - 0.12)),
                 "neck": dict(rz=flat[1], ry=-4 * amp * Sn(t - 0.05)), "head": dict(rz=flat[2], ry=6 * amp * Sn(t - 0.12)),
                 "hip": dict(ry=10 * amp * Sn(t - 0.3), rz=-3 * amp * Sn(t - 0.3)), "jaw": dict(rz=0.5)}
            for side, n in ((LEFT, "L"), (RIGHT, "R")):
                if oto:    # rowing with the long fore flippers; the hind flippers trail behind as a rudder
                    k = Sn(t)
                    d["fore" + n] = dict(rz=-60 + 40 * k, rx=-side * 10 * math.cos(2 * math.pi * t))
                    d["foreTip" + n] = dict(rz=8 * k)
                    d["hind" + n] = dict(ry=out(side, -125 + 6 * amp * Sn(t - 0.5)))
                    d["hindTip" + n] = dict(ry=out(side, -30))
                else:      # seals: sculling with the hind flippers
                    d["fore" + n] = dict(rz=-8 + 4 * Sn(t + (0 if side == LEFT else 0.5)))
                    d["hind" + n] = dict(ry=out(side, 16 * amp * Sn(t - 0.45)))
                    d["hindTip" + n] = dict(ry=out(side, 12 * amp * Sn(t - 0.6)))
            return d
        return fn
    A["swim"] = (36, True, swimmer(1.0))
    A["swimfast"] = (20, True, swimmer(1.7))

    def bark(t):
        up = bump(t, 0.05, 0.22, 0.85, 1.0)
        op = max(bump(t, 0.22, 0.30, 0.40, 0.48), bump(t, 0.55, 0.62, 0.72, 0.80))
        if bull:   # rears higher, the head thrown back, the nose swinging
            return {"chest": dict(rz=-16 * up), "neck": dict(rz=-14 * up - 6 * op), "head": dict(rz=-18 * up - 4 * op), "jaw": dict(rz=2 + 30 * op)}
        if oto:
            return {"chest": dict(rz=-4 * up), "neck": dict(rz=-8 * up - 8 * op), "head": dict(rz=-26 * up - 4 * op), "jaw": dict(rz=2 + 34 * op)}
        return {"chest": dict(rz=-14 * up), "neck": dict(rz=-8 * up - 6 * op), "head": dict(rz=-20 * up - 4 * op), "jaw": dict(rz=2 + 30 * op),
                "foreL": dict(rz=-10 * up), "foreR": dict(rz=-10 * up)}
    A["bark"] = (36, False, bark)

    def hurt(t):
        k = math.sin(math.pi * t)
        return {"belly": dict(rz=-4 * k, ry=4 * Sn(t * 1.5)), "chest": dict(rz=-8 * k, ry=-7 * k), "neck": dict(rz=-6 * k), "head": dict(rz=-18 * k, ry=14 * k),
                "jaw": dict(rz=20 * k), "hip": dict(ry=9 * k), "foreL": dict(rz=-20 * k), "foreR": dict(rz=-20 * k)}
    A["hurt"] = (14, False, hurt)

    def die(t):
        k = smooth(t / 0.7)
        s = smooth(t)
        return {"belly": dict(rx=-82 * k, oy=-0.2 * k), "chest": dict(rz=(low[0] if (oto or bull) else 0) * s), "neck": dict(rz=(low[1] + 8) * s, ry=14 * s),
                "head": dict(rz=10 * s, ry=-12 * s), "jaw": dict(rz=14 * s), "foreL": dict(rz=-30 * s), "foreR": dict(rz=20 * s),
                "hindL": dict(ry=out(LEFT, 10 * s)), "hindR": dict(ry=out(RIGHT, -4 * s)), "hip": dict(rx=-6 * s)}
    A["die"] = (30, False, die)
    return A


NAMES = {"idle": "Idle", "rest": "Rest", "sleep": "Sleep", "stand": "Stand", "walk": "Walk", "run": "Run", "swim": "Swim",
         "swimfast": "Swim fast", "bark": "Bark", "hurt": "Hurt", "die": "Die"}


def animations_json(kind, E):
    present = {e.name for e in E}
    out = []
    for code, (frames, loop, fn) in mk(kind).items():
        kf = keyframes(frames, loop, fn, present)
        for k in kf:
            for nm in k["elements"]:
                pass
        out.append({"name": NAMES[code], "code": code, "quantityframes": frames,
                    "onActivityStopped": "PlayTillEnd" if code in ("die", "hurt", "bark") else "EaseOut",
                    "onAnimationEnd": "Repeat" if loop else "Hold", "keyframes": kf})
    return out


# ---------------------------------------------------------------------------------------------------------------- build

KINDS = ("seal", "sealmale", "sealpup", "sealweaner", "sealion", "sealionmale", "sealionstellermale", "sealionpup")


def centre_length(E):
    """The span the shape is centred by: its whole length (nose to the hind flippers) in the rest pose."""
    ab = {e.name: e for e in E}
    xs = []
    for e in E:
        if not e.faces:
            continue
        b = e.box
        corners = np.array([[x, y, z] for x in b[:2] for y in b[2:4] for z in b[4:]])
        xs.extend(world_points(e, ab, corners)[:, 0])
    return min(xs), max(xs)


def build(out_dir=None, only=None):
    sdir = Path(out_dir) / "shapes" if out_dir else mp.SHAPES_DIR
    tdir = Path(out_dir) / "textures" if out_dir else mp.TEX_DIR
    sdir.mkdir(parents=True, exist_ok=True)
    tdir.mkdir(parents=True, exist_ok=True)
    built, shapes = {}, {}
    for kind in KINDS:
        if only and kind not in only:
            continue
        E, length, sp, P = rig(kind)
        x0, x1 = centre_length(E)
        # shift so the nose is at x 0 (to_shape centres the span 0..length on the block)
        for e in E:
            e.box[0] -= x0
            e.box[1] -= x0
            e.origin = (e.origin[0] - x0, e.origin[1], e.origin[2])
        sp.N = [(n[0] - x0, n[1], n[2], n[3]) for n in sp.N]
        W, H = pack(E, width=128)
        anims = animations_json(kind, E)
        shapes[kind] = to_shape(E, x1 - x0, W, H, f"{mp.TEX_PREFIX}/{DEFAULT_TEX[kind]}", anims)
        built[kind] = (E, x1 - x0, W, H, sp, P)
    texs = {}
    for name in TEX:
        kind = SHAPE_OF[name]
        if kind not in built:
            continue
        E, length, W, H, sp, P = built[kind]
        texs[name] = paint(kind, name, E, W, H, sp, P)
    # everything is computed first and written in one go, so the shared tree never holds half a model
    for kind, sh in shapes.items():
        (sdir / f"{kind}.json").write_text(json.dumps(sh, indent=1) + "\n", encoding="utf-8")
    for name, im in texs.items():
        im.save(tdir / f"{name}.png", optimize=True)
    return built


def validate(built):
    errs = []
    for kind, (E, length, W, H, sp, P) in built.items():
        names = [e.name for e in E]
        if len(set(names)) != len(names):
            errs.append(f"{kind}: duplicate element names")
        for need in ("belly", "chest", "neck", "head", "hip", "jaw", "foreL", "foreR", "foreTipL", "foreTipR", "hindL", "hindR", "hindTipL", "hindTipR"):
            if need not in names:
                errs.append(f"{kind}: no element {need}")
        vis = sum(1 for e in E if e.faces)
        print(f"{kind}: {len(E)} elements ({vis} with faces), atlas {W}x{H} voxels = {W * PPV}x{H * PPV} px, length {length:.1f}")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    b = build(a.out, a.only)
    errs = validate(b)
    for e in errs:
        print("ERROR", e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
