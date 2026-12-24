"""Whales, fauna rework round 3 (2026-12-21): orca (bull, cow, calf), gray whale and humpback whale (adult, calf) rebuilt the way
the round-2 dolphins were built (docs/reviews/graphics/dolphins-f2.md, whales-f3.md). Same files, entity codes, texture keys and
animation codes as before; shapes, skins and keyframes are new.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales_f3.py [orca graywhale ...]   # shapes/entity/animal/whale/*.json and skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales.py                           # the same (it calls this file)

What changed against rounds 1-5 (make_whales.py's rings of 85-100 thin tier boxes):
  * Few, large, tilted boxes: the body is four or five sections between the nodes of a measured side profile; per section a
    full-width middle (a left and a right half turned to the taper seen from above), a narrower back slab on the back line and a
    narrower belly slab on the belly line, so the outline comes from the angles. The head is three or four wedges. (make_dolphins.py)
  * Fins as vanilla's fish have them: an alpha-cut plane with the whole outline, with slabs inside it, thick at the root.
  * Side profiles measured column by column from Wikimedia Commons size drawings by Chris huh, CC BY-SA 3.0: "Orca size.svg",
    "Gray whale size.svg", "Humpback whale size.svg" (reference/photos/graphics/whales/photos/size/, untracked).
  * Identity drawn bigger than life: the orca's clean white chin under a straight mouth line, eye patch, saddle and deep keeled
    tail stock; the gray whale's taper behind the hump, knuckles and dense pale marbling with barnacle crusts; the humpback's
    knobbed rostrum and jaw (real boxes), pleated throat and long scalloped white flippers.

make_whales.py and make_dolphins.py are imported, not changed in what they write (the dolphins' outputs stay byte for byte).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, label

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_whales as W  # noqa: E402
import make_dolphins as D  # noqa: E402
from make_whales import El, LEFT, RIGHT, bump, mirror, smooth, srgb, vnoise, fbm  # noqa: E402
from make_dolphins import slab, halves, q, strokes, put, interp, coords  # noqa: E402

M, PPV = W.M, W.PPV
ALL = W.FACES
SIDES = ("north", "south")
S_ = W.S_
SPLIT = 2      # spans a trunk section (but the stock) is cut into, on a spline through the nodes (round 12)
BILGE_IN = 0.0  # how far a bilge plank reaches in past the belly's edge (round 12; was 0.75, which hung below the belly)
BILGE_TOL = 0.18  # the most a bilge plank's inner edge may leave the belly line (round 12)

# ---------------------------------------------------------------------------------------------------------------- species
# Fractions of the length L (snout to fluke notch). nodes: (x, belly y, back y, half width). head: (name, edge, front, rear,
# thickness, width), widths full (a tuple: a wedge of two halves). As make_dolphins.py.

# round 12: the orcas keep the neck one span, so the eye patch lies on one face
ORCA_SPLIT = (1, 2, 2, 2)
ORCA_NODES = [(0.17, 0.036, 0.224, 0.090), (0.36, 0.003, 0.246, 0.104), (0.53, 0.006, 0.240, 0.096), (0.70, 0.040, 0.214, 0.066),
              (0.84, 0.070, 0.196, 0.034), (0.925, 0.098, 0.160, 0.013)]
ORCA_HEAD = [
    ("skull", "top", (0.050, 0.186), (0.172, 0.2245), 0.130, 0.124),
    ("brow", "top", (-0.004, 0.128), (0.054, 0.1910), 0.046, 0.106),
    ("cheek", "mid", (0.070, 0.122), (0.175, 0.125), 0.100, (0.120, 0.18)),
    ("jaw", "bot", (-0.002, 0.104), (0.200, 0.022), 0.062, (0.070, 0.122)),
]
ORCA_MOUTH = [(-0.004, 0.1175), (0.050, 0.1150), (0.098, 0.1125)]

ORCA_CALF_NODES = [(0.20, 0.034, 0.236, 0.100), (0.37, 0.004, 0.262, 0.116), (0.55, 0.008, 0.248, 0.106), (0.71, 0.044, 0.222, 0.070),
                   (0.845, 0.074, 0.200, 0.036), (0.925, 0.100, 0.164, 0.015)]
ORCA_CALF_HEAD = [
    ("skull", "top", (0.056, 0.192), (0.205, 0.236), 0.140, 0.150),
    ("brow", "top", (-0.004, 0.128), (0.062, 0.1975), 0.056, 0.124),
    ("cheek", "mid", (0.075, 0.124), (0.205, 0.130), 0.110, (0.136, 0.2)),
    ("jaw", "bot", (-0.002, 0.104), (0.230, 0.022), 0.070, (0.084, 0.140)),
]

# round 4 (f3-3: "a long flat-topped wedge, a hard crease down the flank, the head a blunt block"): rebuilt on the orca's trunk with the
# humpback's roof for a back without a shoulder crease; a gray whale's proportions: the head a sixth of the length, narrow, its top
# arching down from the blowholes; the body deepest just behind the flippers, the back a long low arch, a low hump at 0.62 and the
# knuckles behind it; a long thick tail stock
GRAY_NODES = [(0.17, 0.014, 0.150, 0.058), (0.36, 0.000, 0.200, 0.088), (0.53, 0.010, 0.192, 0.082), (0.68, 0.040, 0.176, 0.060),
              (0.82, 0.058, 0.154, 0.032), (0.945, 0.066, 0.124, 0.010)]
GRAY_HEAD = [   # narrow from above, its top arched down to a pointed rostrum; the upper jaw over the deeper lower jaw
    ("skull", "top", (0.068, 0.1110), (0.172, 0.1500), 0.072, 0.076),
    ("brow", "top", (-0.003, 0.0560), (0.072, 0.1130), 0.030, 0.040),
    ("cheek", "mid", (0.040, 0.056), (0.175, 0.066), 0.074, (0.044, 0.11)),
    ("jaw", "bot", (-0.002, 0.030), (0.185, 0.006), 0.042, (0.040, 0.100)),
]
GRAY_MOUTH = [(-0.003, 0.050), (0.055, 0.066), (0.135, 0.078), (0.185, 0.066), (0.205, 0.054)]   # arched, down to the corner behind

GRAY_CALF_NODES = [(0.19, 0.014, 0.162, 0.066), (0.37, 0.000, 0.212, 0.096), (0.54, 0.012, 0.202, 0.088), (0.69, 0.042, 0.184, 0.064),
                   (0.825, 0.060, 0.160, 0.034), (0.945, 0.068, 0.130, 0.011)]
GRAY_CALF_HEAD = [
    ("skull", "top", (0.072, 0.1180), (0.192, 0.1620), 0.082, 0.092),
    ("brow", "top", (-0.003, 0.0620), (0.078, 0.1200), 0.036, 0.052),
    ("cheek", "mid", (0.040, 0.060), (0.195, 0.070), 0.084, (0.056, 0.13)),
    ("jaw", "bot", (-0.002, 0.034), (0.205, 0.006), 0.048, (0.052, 0.116)),
]
GRAY_CALF_MOUTH = [(-0.003, 0.056), (0.060, 0.072), (0.150, 0.084), (0.205, 0.070), (0.226, 0.058)]

# round 2 (run 3179: "a huge faceted wedge, a big flat sloping top from the head up to a high ridge behind the middle"): the back a low
# even arch, highest at 0.60 just in front of the small fin, falling ever faster to the flukes; the rostrum long and flat on top
HUMP_NODES = [(0.20, 0.036, 0.150, 0.086), (0.40, 0.004, 0.192, 0.106), (0.60, 0.012, 0.188, 0.094), (0.76, 0.046, 0.171, 0.056),
              (0.875, 0.062, 0.138, 0.027), (0.955, 0.068, 0.100, 0.010)]
HUMP_HEAD = [   # a long flat wedge: broad flat rostrum, the deep lower jaw reaching out under it
    ("skull", "top", (0.060, 0.1320), (0.202, 0.1500), 0.050, 0.150),
    ("brow", "top", (-0.003, 0.1010), (0.065, 0.1355), 0.034, 0.112),
    ("cheek", "mid", (0.025, 0.102), (0.205, 0.100), 0.060, (0.110, 0.17)),
    ("jaw", "bot", (-0.002, 0.0890), (0.215, 0.032), 0.058, (0.112, 0.172)),
]
HUMP_MOUTH = [(-0.003, 0.1100), (0.080, 0.1170), (0.165, 0.1180), (0.200, 0.1050), (0.214, 0.0880)]

HUMP_CALF_NODES = [(0.22, 0.034, 0.160, 0.094), (0.41, 0.004, 0.202, 0.114), (0.60, 0.012, 0.196, 0.102), (0.76, 0.046, 0.178, 0.060),
                   (0.875, 0.062, 0.142, 0.029), (0.955, 0.068, 0.104, 0.011)]
HUMP_CALF_HEAD = [
    ("skull", "top", (0.064, 0.1360), (0.222, 0.1600), 0.058, 0.164),
    ("brow", "top", (-0.003, 0.1010), (0.069, 0.1395), 0.040, 0.124),
    ("cheek", "mid", (0.025, 0.104), (0.225, 0.103), 0.068, (0.124, 0.19)),
    ("jaw", "bot", (-0.002, 0.0890), (0.235, 0.030), 0.064, (0.124, 0.188)),
]
HUMP_CALF_MOUTH = [(-0.003, 0.1110), (0.088, 0.1190), (0.180, 0.1200), (0.218, 0.1060), (0.233, 0.0890)]

SPECIES = {
    "orca-male": dict(sp="orca", split=ORCA_SPLIT, L=7.5, nodes=ORCA_NODES, head=ORCA_HEAD, eye=(0.116, 0.128), mouth=ORCA_MOUTH,
                      dorsal=dict(x=0.405, base=0.150, h=0.225, tip=1.04, kind="triangle", thick=(2.5, 0.8), root_in=3.0),
                      flipper=dict(x=0.215, y=0.052, h=0.150, chord=0.098, sweep=24, droop=38, kind="paddle", thick=(2.0, 1.0)),
                      fluke=dict(x=0.895, h=0.142, chord=0.108, tip=1.12, notch=0.86, thick=1.6), blow=0.165, mist=2.2),
    "orca-female": dict(sp="orca", split=ORCA_SPLIT, L=6.2, nodes=[(x, yb, yt - (0.004 if x > 0.5 else 0), hw * 0.98) for x, yb, yt, hw in ORCA_NODES],
                        head=ORCA_HEAD, eye=(0.116, 0.128), mouth=ORCA_MOUTH,
                        dorsal=dict(x=0.420, base=0.125, h=0.130, tip=0.92, kind="falcate", thick=(2.0, 0.7), root_in=2.5),
                        flipper=dict(x=0.215, y=0.052, h=0.128, chord=0.084, sweep=26, droop=38, kind="paddle", thick=(1.8, 1.0)),
                        fluke=dict(x=0.895, h=0.132, chord=0.104, tip=1.12, notch=0.86, thick=1.4), blow=0.165, mist=1.8),
    "orca-calf": dict(sp="orcacalf", split=ORCA_SPLIT, L=2.5, nodes=ORCA_CALF_NODES, head=ORCA_CALF_HEAD, eye=(0.140, 0.134),
                      mouth=[(-0.004, 0.1185), (0.060, 0.1160), (0.112, 0.1130)],
                      dorsal=dict(x=0.420, base=0.135, h=0.105, tip=0.95, kind="falcate", thick=(1.0, 0.5), root_in=1.6),
                      flipper=dict(x=0.235, y=0.056, h=0.140, chord=0.092, sweep=26, droop=38, kind="paddle", thick=(1.0, 0.5)),
                      fluke=dict(x=0.895, h=0.140, chord=0.110, tip=1.10, notch=0.84, thick=0.8), blow=0.180, mist=1.0),
    "graywhale-adult": dict(sp="gray", L=13.5, nodes=GRAY_NODES, head=GRAY_HEAD, eye=(0.215, 0.078), mouth=GRAY_MOUTH, roof=32, bilge=42,
                            dorsal=dict(x=0.610, base=0.060, hump=0.010, nofin=True),
                            knuckles=dict(x0=0.705, x1=0.905, n=8, len=4.0, w=3.5),
                            flipper=dict(x=0.290, y=0.050, h=0.135, chord=0.060, sweep=38, droop=40, kind="taper", thick=(2.5, 1.0)),
                            fluke=dict(x=0.915, h=0.128, chord=0.096, tip=1.05, notch=0.84, thick=2.0), blow=0.150, mist=3.8, vblow=True),
    "graywhale-calf": dict(sp="graycalf", L=4.8, nodes=GRAY_CALF_NODES, head=GRAY_CALF_HEAD, eye=(0.238, 0.086), mouth=GRAY_CALF_MOUTH, roof=32, bilge=42,
                           dorsal=dict(x=0.620, base=0.060, hump=0.016, nofin=True),
                           knuckles=dict(x0=0.715, x1=0.905, n=6, len=2.5, w=2.0, out=1.0),
                           flipper=dict(x=0.300, y=0.054, h=0.140, chord=0.064, sweep=38, droop=40, kind="taper", thick=(1.5, 0.5)),
                           fluke=dict(x=0.915, h=0.130, chord=0.098, tip=1.05, notch=0.84, thick=1.0), blow=0.168, mist=1.6, vblow=True),
    "humpback-adult": dict(sp="hump", L=14.0, nodes=HUMP_NODES, head=HUMP_HEAD, eye=(0.222, 0.086), mouth=HUMP_MOUTH, bilge=40,
                           dorsal=dict(x=0.635, base=0.060, h=0.032, tip=1.05, kind="falcate", thick=(3.0, 1.0), root_in=3.0, hump=0.012), roof=30,
                           flipper=dict(x=0.300, y=0.078, h=0.310, chord=0.070, sweep=30, droop=12, kind="long", thick=(3.0, 1.0)),
                           fluke=dict(x=0.915, h=0.165, chord=0.100, tip=1.08, notch=0.86, thick=2.2), blow=0.205, mist=3.4,
                           tubercles=dict(top=17, jaw=4)),
    "humpback-calf": dict(sp="humpcalf", L=4.5, nodes=HUMP_CALF_NODES, head=HUMP_CALF_HEAD, eye=(0.240, 0.089), mouth=HUMP_CALF_MOUTH, bilge=40,
                          dorsal=dict(x=0.635, base=0.060, h=0.028, tip=1.05, kind="falcate", thick=(1.5, 0.5), root_in=1.5, hump=0.010), roof=30,
                          flipper=dict(x=0.320, y=0.080, h=0.300, chord=0.074, sweep=30, droop=12, kind="long", thick=(1.5, 0.5)),
                          fluke=dict(x=0.915, h=0.165, chord=0.104, tip=1.08, notch=0.86, thick=1.0), blow=0.222, mist=1.4,
                          tubercles=dict(top=12, jaw=3)),
}
PIVOT_V = {"root": 0.5, "front": 0.82, "head": 0.75, "rear": 0.22, "stock1": 0.28, "stock2": 0.30, "fluke": 0.5}


def sections(S):
    """Names and pivots of the trunk sections, and the pivot tree, for four or five sections."""
    ns = len(S["nodes"]) - 1
    if ns == 4:
        return ("neck", "chest", "loin", "stock"), ("front", "root", "rear", "stock2"), \
            {"root": None, "front": "root", "head": "front", "rear": "root", "stock2": "rear", "fluke": "stock2"}
    return ("neck", "chest", "loin", "tail", "stock"), ("front", "root", "rear", "stock1", "stock2"), \
        {"root": None, "front": "root", "head": "front", "rear": "root", "stock1": "rear", "stock2": "stock1", "fluke": "stock2"}


def pivot_x(S, name):
    n = [p[0] for p in S["nodes"]]
    ns = len(n) - 1
    return {"head": n[0], "front": n[1], "root": (n[1] + n[2]) / 2, "rear": n[2], "stock1": n[3] if ns == 5 else None,
            "stock2": n[ns - 1], "fluke": n[ns]}[name]


def section_of(S, x):
    """The pivot of the trunk section over x (fraction of L)."""
    names, pivs, _ = sections(S)
    n = [p[0] for p in S["nodes"]]
    for i in range(len(n) - 1):
        if x < n[i + 1]:
            return pivs[max(0, i)] if x >= n[0] else "head"
    return pivs[-1]


# ---------------------------------------------------------------------------------------------------------------- geometry

def body(E, S):
    """make_dolphins.body for four or five sections (the dolphins' caps on the back and belly widths only on the neck)."""
    L = S["L"] * M
    No = [(x * L, yb * L, yt * L, hw * L) for x, yb, yt, hw in S["nodes"]]
    names, pivs, _ = sections(S)
    nsec = len(No) - 1
    # round 12 (f3-11: "a flat vertical flank, its chines dead straight: a barge hull"): every section but the stock is cut into
    # SPLIT spans whose ends lie on a natural cubic spline through the section nodes, so depth and width swell to the widest just
    # behind the flippers and taper on both sides, and the chines bend in profile and in plan. A span keeps its section's pivot.
    spl = [CubicSpline([n[0] for n in No], [n[k] for n in No], bc_type="natural") for k in (1, 2, 3)]
    N, secs, subs = [No[0]], [], []
    for si in range(nsec):
        sp_ = S.get("split", SPLIT)
        m = (sp_[si] if isinstance(sp_, tuple) else sp_) if si < nsec - 1 else 1
        for j in range(m):
            x1 = No[si][0] + (No[si + 1][0] - No[si][0]) * (j + 1) / m
            N.append(No[si + 1] if j == m - 1 else (x1,) + tuple(float(f(x1)) for f in spl))
            secs.append(si)
            subs.append(j)
    ns = len(N) - 1
    neck_end = secs.index(1) if 1 in secs else 1     # the node where the neck section ends
    skull = next(w for n, _, _, _, _, w in S["head"] if n == "skull") * L
    ang = lambda i, k: math.atan2(N[i + 1][k] - N[i][k], N[i + 1][0] - N[i][0]) if 0 <= i < ns else None
    PROUD = 0.025
    most = 0.0 if "calf" in S["sp"] else 0.05

    def tuck(turned, lim):
        return min(lim, PROUD / max(1e-3, math.tan(abs(turned))))

    def over(i, k, h, sgn):
        out = []
        for j, s in ((i - 1, 1), (i + 1, -1)):
            if not 0 <= j < ns:
                out.append(0.0)
                continue
            d = (ang(i, k) - ang(j, k)) * s * sgn
            out.append(h * math.tan(d / 2) + 0.6 if d > 0 else tuck(d, most))
        return out

    wid = lambda i: math.atan2(N[i + 1][3] - N[i][3], N[i + 1][0] - N[i][0]) if 0 <= i < ns else None

    def side_over(i):
        return tuple(tuck(wid(i) - wid(j), most) if 0 <= j < ns else 0.1 for j in (i - 1, i + 1))

    for i in range(ns):
        (xa, ba, ta, wa), (xb, bb, tb, wb) = N[i], N[i + 1]
        da, db = ta - ba, tb - bb
        d, w = (da + db) / 2, (wa + wb)
        sec = secs[i]
        nm, pv = names[sec] + ("", "B", "C", "D")[subs[i]], pivs[sec]
        if sec == nsec - 1:    # the tail stock: deep and narrow, keeled above and below
            h = q(d * 0.60)
            sh = q(min(d * 0.80, db * 0.95)) if S.get("bilge") else q(min(d * 0.55, db * 0.85))    # (gray: a tall keeled stock)
            halves(E, nm, pv, (xa, (ta + ba) / 2), (xb, (tb + bb) / 2), sh, wa, max(0.6, wb), over=side_over(i), tier=1)
            kw = q(wb * 2 + 0.5)
            slab(E, nm + "Back", pv, "top", (xa, ta), (xb, tb), h, kw, over=over(i, 2, h, 1), tier=2)
            slab(E, nm + "Belly", pv, "bot", (xa, ba), (xb, bb), h, kw - 0.03, over=over(i, 1, h, -1), tier=0)
            continue
        hb = q(d * 0.46)
        roof, bil = S.get("roof"), S.get("bilge")
        # round 12: every long surface is laid on lines through the span nodes (a box keeps one height and width, so a box per span
        # whose size follows the span's mean steps at every joint: ring lines). The flank is two boxes, the upper on the upper chine
        # line, the lower on the lower one; the back and belly are halves turned in plan to their own widths at the nodes.
        if roof:     # the sides stop under the roof's eaves, so the back runs down into the flank with no ledge at the shoulder
            ra, rb = (wv / math.cos(math.radians(roof)) for wv in (wa, wb))
            drop = 0.05 if bil else 0.4
            ua, ub = ta - ra * math.sin(math.radians(roof)) - drop, tb - rb * math.sin(math.radians(roof)) - drop
            if bil:
                # round 5 (f3-4: "below the eave a tall flat wall with a long hard crease"): the eaves reach the flank exactly and the
                # flank runs from their corner to the bilge planks' corner
                tb_ = math.tan(math.radians(bil))
                la, lb = ba + 0.5 * wa * tb_, bb + 0.5 * wb * tb_
            else:
                la, lb = ba + da * 0.47 - 0.30 * da, bb + db * 0.47 - 0.30 * db
        else:
            fa = 0.67 if i == 0 else 0.60
            ua, ub = ba + da * (0.47 + fa / 2), bb + db * 0.77
            la, lb = ba + da * (0.47 - fa / 2), bb + db * 0.17
        hu = q(min(ua - la, ub - lb))
        halves(E, nm, pv, (xa, ua), (xb, ub), hu, wa, wb, over=side_over(i), tier=1, edge="top")
        halves(E, nm + "Low", pv, (xa, la), (xb, lb), hu, wa - 0.03, wb - 0.03, over=side_over(i), tier=1, edge="bot")
        if 2 * hu < max(ua - la, ub - lb) + 0.5:     # a strongly tapering span (the humpback's neck): one more between
            assert 3 * hu >= max(ua - la, ub - lb) + 1.0, (S["sp"], nm)
            halves(E, nm + "Mid", pv, (xa, (ua + la) / 2), (xb, (ub + lb) / 2), hu, wa - 0.015, wb - 0.015, over=side_over(i), tier=1)
        k = i     # node index of the span's front; the neck's node widths are capped (the dolphins: no ledge beside the skull)
        neck = lambda kk: kk <= neck_end
        if roof:     # the back as a low roof: a left and a right half rolled down from the spine, so the top is not one flat plane
            back_roof(E, nm, pv, (xa, ta), (xb, tb), hb, ra - (0.0 if bil else 0.3), rb - (0.0 if bil else 0.3), roof, over(i, 2, hb, 1))
        else:
            bh = [min(0.7 * N[kk][3], skull / 2) if neck(kk) else 0.7 * N[kk][3] for kk in (k, k + 1)]
            halves(E, nm + "Back", pv, (xa, ta), (xb, tb), hb, bh[0] - 0.01 * i, bh[1] - 0.01 * i, faces=[f for f in ALL if f != "down"],
                   over=over(i, 2, hb, 1), tier=2, edge="top")
        if bil:      # an octagon from the front: a flat belly half as wide as the body, and a plank rolled up along each lower edge
            bilge(E, nm, pv, (xa, ba), (xb, bb), hb, wa, wb, bil, over(i, 1, hb, -1))
            lh = [0.5 * N[kk][3] for kk in (k, k + 1)]
        else:
            lh = [min(0.64 * N[kk][3], 0.32 * (No[0][3] + No[1][3])) if neck(kk) else 0.64 * N[kk][3] for kk in (k, k + 1)]
        halves(E, nm + "Belly", pv, (xa, ba), (xb, bb), hb, lh[0] - 0.01 * i, lh[1] - 0.01 * i, faces=[f for f in ALL if f != "up"],
               over=over(i, 1, hb, -1), tier=0, edge="bot")
    for i in range(1, nsec):
        x, b, t, w = No[i]
        for sfx, y0, y1, hw in (("Side", max(b + 0.47 * (t - b) - 0.21 * (t - b), b + 0.5 * w * math.tan(math.radians(S.get("bilge") or 0)) + 0.5), min(b + 0.47 * (t - b) + 0.21 * (t - b), t - w * math.tan(math.radians(S.get("roof") or 0)) - 1.0), w - 0.25),
                                ("Spine", b + 0.25, t - 0.25 - (0.30 * w * math.tan(math.radians(S["roof"])) if S.get("roof") else 0.0),
                                 (w * 0.30 if S.get("roof") else min(w * 0.64, max(skull / 2, w * 0.5))) - 0.2)):
            E.append(El(f"plug{names[i].title()}{sfx}", pivs[i - 1], (x - 0.5, x + 0.5, y0, y1, -hw, hw), (x, (y0 + y1) / 2, 0.0), "body"))
            E[-1].tier = 1 if sfx == "Side" else 0


def bilge(E, nm, piv, a, b, h, wa, wb, roll, over):
    """The lower long edges: on each side a plank whose lower inner edge runs along the belly line at half the body's half width,
    rolled `roll` degrees up from there about its own long axis (then pitched to the belly line) and turned in that plane to the taper,
    so its outer edge meets the flank at the body's width at both nodes.
    Round 12: turned in its rolled plane, a plank's inner edge leaves the belly line, below it at the narrow end and above it at the
    wide one, by a quarter of the width change times tan(roll); on a tapering span that hung a stair under the side view. So a span's
    plank is cut into as many pieces, end to end on the same lines, as keep that within BILGE_TOL."""
    amp = 0.25 * abs(wb - wa) * math.tan(math.radians(roll))
    P = max(1, math.ceil(amp / BILGE_TOL))
    for p in range(P):
        f0, f1 = p / P, (p + 1) / P
        lerp = lambda u, v, f: u + (v - u) * f
        pa, pb = (lerp(a[0], b[0], f0), lerp(a[1], b[1], f0)), (lerp(a[0], b[0], f1), lerp(a[1], b[1], f1))
        _plank(E, nm + ("" if P == 1 else "ABCDEFGH"[p]), piv, pa, pb, h, lerp(wa, wb, f0), lerp(wa, wb, f1), roll,
               (over[0] if p == 0 else 0.0, over[1] if p == P - 1 else 0.0))


def _plank(E, nm, piv, a, b, h, wa, wb, roll, over):
    th = math.atan2(b[1] - a[1], b[0] - a[0])
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    xm, ym = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    za, zb = 0.5 * wa, 0.5 * wb
    zm = (za + zb) / 2
    r0, r1 = (wa - za) / math.cos(math.radians(roll)), (wb - zb) / math.cos(math.radians(roll))
    phi = math.atan2(r1 - r0, n)
    ln = n / math.cos(phi)
    rm = (r0 + r1) / 2 * math.cos(phi)
    turn = rm * math.tan(phi)
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        dr = 0.03 if side == RIGHT else 0.0
        box = (xm - ln / 2 - over[0] + turn, xm + ln / 2 + over[1] + turn, ym + dr, ym + h - dr, zm - BILGE_IN, zm + rm)
        if side == RIGHT:
            box = mirror(box)
        faces = [f for f in ALL if f not in ("up", "north" if side == LEFT else "south")]
        M = W.rot_m(0, 0, math.degrees(th)) @ W.rot_m(-roll * side, 0, 0) @ W.rot_m(0, -math.degrees(phi) * side, 0)
        e = El(nm + "Bilge" + sfx, piv, box, (xm, ym, zm * side), "body", faces, rot=euler_xyz(M))
        e.tier = 0
        E.append(e)


def euler_xyz(M):
    """The game's X, Y, Z angles (it turns an element X @ Y @ Z, so the Z pitch is applied first and the X roll last, about the model's
    own x axis) of the rotation matrix M."""
    b = math.asin(max(-1.0, min(1.0, M[0][2])))
    c = math.atan2(-M[0][1], M[0][0])
    a = math.atan2(-M[1][2], M[2][2])
    r = tuple(round(math.degrees(v), 3) for v in (a, b, c))
    assert np.allclose(W.rot_m(*r), M, atol=1e-3)
    return r


def back_roof(E, nm, piv, a, b, h, ra, rb, roll, over):
    """The back as a roof that keeps the back line's slope: each side is a plank rolled `roll` degrees down from the spine about its own
    long axis (then pitched to the back line), so the eaves come down onto the flank. A tapering section's roof is two planks in one
    rolled plane: a straight inner one along the spine, and an outer one turned in that plane to the taper (its outer edge reaches ra at
    a and rb at b, measured in the plane) and a hair lower, so the inner covers it where they overlap. A turned plank never reaches over
    the spine (it would stand up above the other side), so a steep taper is cut into shorter steps."""
    th = math.atan2(b[1] - a[1], b[0] - a[0])
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    k = 1
    while k < 4 and any(max(r0, r1) > 2 * min(r0, r1) - 2.5
                        for r0, r1 in ((ra + (rb - ra) * j / k, ra + (rb - ra) * (j + 1) / k) for j in range(k))):
        k += 1
    for j in range(k):
        f0, f1 = j / k, (j + 1) / k
        r0, r1 = ra + (rb - ra) * f0, ra + (rb - ra) * f1
        nj = n / k
        xm, ym = a[0] + (b[0] - a[0]) * (f0 + f1) / 2, a[1] + (b[1] - a[1]) * (f0 + f1) / 2
        ov = (over[0] if j == 0 else 0.5, over[1] if j == k - 1 else 0.5)
        rmin, rmax = min(r0, r1), max(r0, r1)
        ri = rmin - 1.0
        phi = math.atan2(r1 - r0, nj)
        ln = nj / math.cos(phi)
        rm = (r0 + r1) / 2 * math.cos(phi)
        turn = rm * math.tan(phi)
        wd = rmax - ri + 1.0
        tag = str(j) if k > 1 else ""
        for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
            dr = 0.03 if side == RIGHT else 0.0
            faces = [f for f in ALL if f not in ("down", "north" if side == LEFT else "south")]
            inner = (xm - nj / 2 - ov[0], xm + nj / 2 + ov[1], ym - h + dr, ym - dr, -0.75, ri)
            outer = (xm - ln / 2 - ov[0] + turn, xm + ln / 2 + ov[1] + turn, ym - h + 0.5 + dr, ym - 0.08 - dr, rm - wd, rm)
            for part, box, yaw in (("", inner, 0.0), ("Eave", outer, -math.degrees(phi))):
                if side == RIGHT:
                    box = mirror(box)
                M = W.rot_m(0, 0, math.degrees(th)) @ W.rot_m(roll * side, 0, 0) @ W.rot_m(0, yaw * side, 0)
                e = El(nm + "Back" + part + sfx + tag, piv, box, (xm, ym, 0.0), "body", faces, rot=euler_xyz(M))
                e.tier = 2
                E.append(e)


def fin(E, S, prefix, parent, root, axis, side, H, le, te, phi, thick, rot=(0.0, 0.0, 0.0), root_in=0.8, part="fin", bands=3, rear=None):
    """make_dolphins.fin with a sampling grid as large as the fin (a whale's flipper is 70 voxels long)."""
    rx, ry, rz = root
    E.append(El(prefix, parent, (rx - 0.5, rx + 0.5, ry - 0.5, ry + 0.5, rz - 0.5, rz + 0.5), root, "pivot", (), rot=rot))
    cp, sp = math.cos(phi), math.sin(phi)

    def inside(s, c):
        sc = np.clip(s, 0.0, H)
        return (s >= -root_in) & (s <= H - 0.75 * np.clip(c - le(sc / H), 0, None) * (s > 0.7 * H)) & (c >= le(sc / H)) & (c <= te(sc / H))

    def part_of(which):
        def f(s, c):
            sn = np.clip(s, 0.0, H) / H
            t = np.clip((sn - 0.62) / 0.12, 0, 1)
            if rear == 0.0:
                mid = le(sn) + (te(sn) - le(sn)) * 0.45
                return inside(s, c) & (c <= np.minimum(mid + 0.8, te(sn) - 0.75) if which == "F" else c >= mid)
            mid = le(sn) + (te(sn) - le(sn)) * (0.5 + 0.6 * t)
            return inside(s, c) & (c <= mid + 0.8 if which == "F" else c >= mid)
        return f

    S.setdefault("_fins", {})[prefix] = dict(inside=inside, F=part_of("F"), R=part_of("R"), H=H, le=le, te=te, root=root, axis=axis, side=side)
    st = 0.25
    ss = np.linspace(0, 1, 41)
    reach = H + root_in + float(np.max(np.abs(te(ss)))) + float(np.max(np.abs(le(ss)))) + 4
    g = np.arange(-reach, reach, st) + st / 2
    a, b = np.meshgrid(g, g, indexing="ij")
    m = inside(a * cp - b * sp, a * sp + b * cp)
    ia, ib = np.where(m)
    lo = lambda v: math.floor(v * 2) / 2
    hi = lambda v: math.ceil(v * 2) / 2
    a0, a1, b0, b1 = lo(a[ia, 0].min()), hi(a[ia, 0].max()), lo(b[0, ib].min()), hi(b[0, ib].max())

    def add(name, a0, a1, b0, b1, t, faces, pt, ang=phi, dc=0.0):
        ox = rx + dc
        if axis == "y":
            box = (ox + b0, ox + b1, ry + a0, ry + a1, rz - t / 2, rz + t / 2)
            r = (0, 0, -math.degrees(ang))
        else:
            box = (ox + b0, ox + b1, ry - t / 2, ry + t / 2, rz + a0, rz + a1)
            r = (0, math.degrees(ang) * side, 0)
            if side < 0:
                box = (ox + b0, ox + b1, ry - t / 2, ry + t / 2, rz - a1, rz - a0)
        E.append(El(name, prefix, box, (ox, ry, rz), pt, faces, rot=r))

    flat = ("north", "south") if axis == "y" else ("up", "down")
    planes = [("Rim", inside, phi, 0.0, 0.01)] if rear is None else [("RimF", part_of("F"), phi, 0.0, 0.03), ("RimR", part_of("R"), rear, float(te(0.0)), 0.01)]
    for nm, ins, ang, dc, t in planes:
        ca, sa = math.cos(ang), math.sin(ang)
        pm = ins(a * ca - b * sa, a * sa + b * ca + dc)
        pa, pb = np.where(pm)
        add(prefix + nm, lo(a[pa, 0].min()) - 0.5, hi(a[pa, 0].max()) + 0.5, lo(b[0, pb].min()) - 0.5, hi(b[0, pb].max()) + 0.5, t, flat, part + "plane", ang, dc)
    amax = a1 - 0.5
    cuts = np.linspace(max(a0, -root_in), amax, bands + 1)
    cuts = [round(c * 2) / 2 for c in cuts]
    for k in range(bands):
        c0, c1 = cuts[k], cuts[k + 1]
        if c1 - c0 < 0.5:
            continue
        sel = (a[:, 0] > c0) & (a[:, 0] < c1)
        ok = m[sel].all(axis=0)
        run = b[0, ok]
        if len(run) == 0:
            continue
        r0, r1 = math.ceil((run.min() - st / 2) * 2 - 0.01) / 2, math.floor((run.max() + st / 2) * 2 + 0.01) / 2
        if r1 - r0 >= 1.5:
            r1 -= 1.0 if rear == 0.0 and k else 0.5
        if r1 - r0 < 0.5:
            continue
        t = thick[0] + (thick[1] - thick[0]) * k / max(1, bands - 1)
        add(f"{prefix}{k}", c0, c1, r0, r1, t, ALL, part)


def fins(E, S):
    L = S["L"] * M
    P = S["_prof"]
    d = S.get("dorsal")
    if d:
        x0, base, H = d["x"] * L, d["base"] * L, d.get("h", 0.0) * L
        yb = float(min(P.at(x0 + base * 0.1)[1], P.at(x0 + base * 0.95)[1]))
        piv = section_of(S, d["x"] + d["base"] / 2)
        if d.get("hump"):   # the humpback's: a low swell under a small fin, rising gently in front, short and steep behind
            hh = d["hump"] * L
            xa, xm, xb = x0 - 0.05 * L, x0 + base * 0.45, x0 + base * 1.25
            ya, ym_, yb2 = (float(P.at(v)[1]) for v in (xa, xm, xb))
            w = q(float(P.at(xm)[2]) * 0.9)
            if S.get("roof"):   # on a roofed back the swell is a steeper little roof whose eaves come down onto the back's
                rr = q(float(P.at(xm)[2]) * 0.5)
                r2 = math.degrees(math.atan(math.tan(math.radians(S["roof"])) + hh / (rr * math.cos(math.radians(S["roof"])))))
                back_roof(E, "humpFront", piv, (xa, ya - 0.2), (xm, ym_ + hh), q(hh + 3.0), rr, rr, r2, (0.0, 0.0))
                back_roof(E, "humpRear", piv, (xm, ym_ + hh), (xb, yb2 - 0.2), q(hh + 3.0) - 0.06, rr, rr, r2, (0.0, 0.0))
            else:
                slab(E, "humpFront", piv, "top", (xa, ya - 0.2), (xm, ym_ + hh), q(hh + 3.0), w, tier=2)
                slab(E, "humpRear", piv, "top", (xm, ym_ + hh), (xb, yb2 - 0.2), q(hh + 3.0), w - 0.06, tier=2)
            yb = ym_ + hh - 0.4
    if d and not d.get("nofin"):     # (the gray whale has only the hump)
        tip = d["tip"]
        if d["kind"] == "falcate":
            le = lambda s: base * tip * s
            te = lambda s: np.maximum(base * (1.0 - 0.52 * s + (tip + 0.14 - 0.48) * s ** 2.3), le(s) + 1.1)
            phi = math.atan2(base * tip, H)
        else:      # the orca bull's: a tall triangle, the leading edge straight, the trailing edge nearly upright, a little hollow
            le = lambda s: base * tip * 0.92 * s
            te = lambda s: np.maximum(base * (1.0 - 0.36 * s + (tip * 0.92 - 0.64) * s ** 2.0), le(s) + 1.1)
            phi = math.atan2(base * tip * 0.92, H)
        fin(E, S, "dorsal", piv, (x0, yb, 0.0), "y", 1, H, le, te, phi, d["thick"], root_in=d.get("root_in", 1.6), part="dorsal", rear=0.0)
    p = S["flipper"]
    px, py, ph, pc = p["x"] * L, p["y"] * L, p["h"] * L, p["chord"] * L
    hw = float(P.at(px)[2]) * 0.74
    sw = math.radians(p["sweep"])
    if p["kind"] == "paddle":      # the orca's: broad and rounded, the tip blunt
        ple = lambda s: ph * math.tan(sw) * s + 0.42 * pc * np.clip(s, 0, 1) ** 5
        pte = lambda s: ph * math.tan(sw) * s + pc * (1.0 + 0.12 * s - 0.58 * np.clip(s, 0, 1) ** 4)
    elif p["kind"] == "long":      # the humpback's: a third of the body, the leading edge in knobs, tapering to a point
        nk = 9 if "calf" not in S["sp"] else 7
        ple = lambda s: ph * math.tan(sw) * s ** 1.05 - 0.22 * pc * np.abs(np.sin(math.pi * nk * np.clip(s, 0.08, 1))) * (s > 0.08)
        pte = lambda s: ph * math.tan(sw) * s ** 1.05 + pc * (1.15 - 0.55 * s - 0.35 * np.clip(s, 0, 1) ** 3)
    else:                          # the gray whale's: a short pointed paddle
        ple = lambda s: ph * math.tan(sw) * s ** 1.15
        pte = lambda s: ple(s) + pc * (1.18 - 0.30 * s - 0.62 * np.clip(s, 0, 1) ** 3.0)
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        fin(E, S, "pec" + sfx, "front", (px, py, hw * side), "z", side, ph, ple, pte, sw, p["thick"], rot=(p["droop"] * side, 0, 0), root_in=1.5,
            part="pec", bands=3 if p["kind"] == "long" else 2)
    f = S["fluke"]
    fx, fh, fc = f["x"] * L, f["h"] * L, f["chord"] * L
    b, t, w = P.at(min(fx, S["nodes"][-1][0] * L))
    fy = float(b + t) / 2
    fle = lambda s: fc * f["tip"] * s ** 1.12
    fte = lambda s: fc * (f["notch"] + (1.0 - f["notch"]) * np.minimum(1, s / 0.22) + (f["tip"] + 0.10 - 1.0) * s ** 1.5 + 0.16 * np.sin(math.pi * np.clip(s, 0, 1)))
    phi = math.atan2(fc * f["tip"], fh)
    E.append(El("flukeRoot", "fluke", (fx - 0.5, fx + q(fc * 0.55), fy - q(f["thick"], 1.0) / 2 - 0.02, fy + q(f["thick"], 1.0) / 2 + 0.02,
                                       -q(fh * 0.18) + 0.03, q(fh * 0.18) - 0.03), part="flukeroot"))
    S["_fluke"] = dict(x=fx, chord=fc)
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        fin(E, S, "fluke" + sfx, "fluke", (fx, fy, 0.0), "z", side, fh, fle, fte, phi, (f["thick"], 0.5), root_in=0.0, part="fluke", bands=2,
            rear=math.atan2(float(fte(0.95) - fte(0.2)), 0.75 * fh))


def inside_any(els, p):
    for e in els:
        R = W.rot_m(*e.rot)
        o = np.array(e.origin)
        l = R.T @ (p - o) + o
        b = e.box
        if b[0] - 1e-6 <= l[0] <= b[1] + 1e-6 and b[2] - 1e-6 <= l[1] <= b[3] + 1e-6 and b[4] - 1e-6 <= l[2] <= b[5] + 1e-6:
            return True
    return False


def top_y(els, x, z, y0, y1, step=0.05):
    y = y1
    while y > y0:
        if inside_any(els, np.array([x, y, z])):
            return y
        y -= step
    return None


def side_z(els, x, y, z1, step=0.05):
    z = z1
    while z > 0:
        if inside_any(els, np.array([x, y, z])):
            return z
        z -= step
    return None


def knuckles(E, S):
    """The gray whale's dorsal ridge (round 11, f3-10: "identical, evenly spaced square blocks, a comb"): a low, irregular row of bumps
    that barely break the back's line. The first is the biggest, wide and low with a rounded top step; the rest shrink and flatten
    toward the flukes, the gaps between them uneven by a texel or two."""
    k = S.get("knuckles")
    if not k:
        return
    L = S["L"] * M
    body_els = [e for e in E if e.part == "body" and e.faces]
    P = S["_prof"]
    rng = np.random.default_rng(sum(map(ord, S["sp"])) * 7717)
    step = (k["x1"] - k["x0"]) * L / (k["n"] - 1)
    jit = 1.0 if "calf" not in S["sp"] else 0.5
    for i in range(k["n"]):
        f = i / (k["n"] - 1)
        x = (k["x0"] + (k["x1"] - k["x0"]) * f) * L
        if 0 < i < k["n"] - 1:
            x += float(rng.choice((-jit, -jit / 2, jit / 2, jit))) * (1.0 if step > 3 * jit else 0.5)
        yt = float(P.at(x)[1])
        y = top_y(body_els, x, 0.0, yt - 6, yt + 3)
        ya, yb2 = top_y(body_els, x - 1.5, 0.0, yt - 6, yt + 3), top_y(body_els, x + 1.5, 0.0, yt - 6, yt + 3)
        big = 1.7 if i == 0 else 1.0
        ln = q(k["len"] * (1 - 0.45 * f) * big * (0.85 + 0.3 * rng.random()))
        kw = q(k["w"] * (1 - 0.40 * f) * (1.35 if i == 0 else 1.0))
        out = 0.5      # half the old height: one texel proud of the back
        rz = math.degrees(math.atan2(yb2 - ya, 3.0))
        E.append(El(f"knuckle{i}", section_of(S, x / L), (x - ln / 2, x + ln / 2, y - 1.0, y + out, -kw / 2, kw / 2), (x, y, 0.0), "knuckle",
                    [fc for fc in ALL if fc != "down"], rot=(0, 0, rz)))
        if i == 0 and "calf" not in S["sp"]:    # the hump-knuckle rolled: a narrower, shorter step on its top
            E.append(El("knuckleTop", section_of(S, x / L), (x - q(ln * 0.3), x + q(ln * 0.3), y, y + 1.0, -q(kw * 0.3), q(kw * 0.3)),
                        (x, y, 0.0), "knuckle", [fc for fc in ALL if fc != "down"], rot=(0, 0, rz)))


def tubercles(E, S):
    """The humpback's knobs, real boxes: (round 7, f3-6: "a straight evenly spaced row of square black texels along the jaw, portholes on
    a hull") scattered irregularly over the top of the rostrum and the tip of the lower jaw, of uneven size and spacing."""
    t = S.get("tubercles")
    if not t:
        return
    L = S["L"] * M
    head_els = [e for e in E if e.parent == "head" and e.faces and e.part == "body"]
    P = S["_prof"]
    calf = "calf" in S["sp"]
    rng = np.random.default_rng(sum(map(ord, S["sp"])) * 104729)
    sizes = (1.5, 2.0, 2.5) if not calf else (1.0, 1.5)
    gap = 3.6 if not calf else 1.9
    placed = []

    def free(x, y, z, s):
        return all(math.dist((x, y, z), p) >= gap + (s + q_) / 2 - 1.5 for *p, q_ in placed)
    i, tries = 0, 0
    while i < t["top"] and tries < 4000:
        tries += 1
        u = 0.012 + 0.153 * rng.random() ** 1.3        # a few more toward the tip
        x = u * L
        yb, yt, hw = (float(v) for v in P.at(x))
        z = (rng.random() * 2 - 1) * hw * 0.58
        s = float(rng.choice(sizes))
        y = top_y(head_els, x, z, yb, yt + 3)
        if y is None or not free(x, y, z, s):
            continue
        ya, yb2 = top_y(head_els, x - 1.0, z, yb, yt + 3), top_y(head_els, x + 1.0, z, yb, yt + 3)
        rz = math.degrees(math.atan2((yb2 or y) - (ya or y), 2.0))
        out = 1.0 if (not calf and s > 1.5) else 0.5
        E.append(El(f"tubercle{i}", "head", (x - s / 2, x + s / 2, y - s * 0.5, y + out, z - s / 2, z + s / 2), (x, y, z), "knob",
                    [fc for fc in ALL if fc != "down"], rot=(0, 0, rz)))
        placed.append((x, y, z, s))
        i += 1
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        j, tries = 0, 0
        while j < t["jaw"] and tries < 4000:
            tries += 1
            u = 0.008 + 0.085 * rng.random() ** 1.2
            x = u * L
            yb, yt, hw = (float(v) for v in P.at(x))
            mo = float(np.interp(u, *np.array(S["mouth"]).T)) * L
            y = yb + (mo - yb) * (0.22 + 0.50 * rng.random())
            s = float(rng.choice(sizes))
            z = side_z(head_els, x, y, hw + 4)
            if z is None or not free(x, y, z * side, s):
                continue
            out = 1.0 if (not calf and s > 1.5) else 0.5
            box = (x - s / 2, x + s / 2, y - s / 2, y + s / 2, z - s * 0.5, z + out)
            if side < 0:
                box = mirror(box)
            E.append(El(f"jawknob{j}{sfx}", "head", box, None, "knob", [fc for fc in ALL if fc != ("north" if side > 0 else "south")]))
            placed.append((x, y, z * side, s))
            j += 1


def spout(E, S):
    """The blow: two crossed planes with a plume cut in their texture, hidden in the chest at rest; `blow` lifts them out over the
    blowholes and stretches them up (make_dolphins.spout; the gray whale's heart-shaped V is painted on the plane seen from the front)."""
    L = S["L"] * M
    x = 0.36 * L
    b, t, w = (float(v) for v in S["_prof"].at(x))
    h, wx, wz = q((t - b) * 0.66), q((t - b) * 0.55), q(w * 1.2 if S.get("vblow") else w * 0.7)
    bot = b + 0.18 * (t - b)
    E.append(El("mist0", "front", (x - wx / 2, x + wx / 2, bot, bot + h, -0.005, 0.005), (x, bot, 0), "mist", ("north", "south")))
    E.append(El("mist1", "front", (x - 0.005, x + 0.005, bot, bot + h, -wz / 2, wz / 2), (x, bot, 0), "mist", ("east", "west")))
    bx = S["blow"] * L
    S["_mist"] = dict(x=x, bot=bot, h=h, half={"mist0": wx / 2, "mist1": wz / 2}, dx=bx - x, top=float(S["_prof"].at(bx)[1]),
                      stretch=max(1.2, S["mist"] * M / h))


def rig(kind):
    S = dict(SPECIES[kind])
    L = S["L"] * M
    P = S["_prof"] = D.Prof(S)
    _, _, parent = sections(S)
    E = []
    for name, par in parent.items():
        f = pivot_x(S, name)
        b, t, _ = P.at(f * L)
        y = float(b + (t - b) * PIVOT_V[name])
        E.append(El(name, par, (f * L - 0.5, f * L + 0.5, y - 0.5, y + 0.5, -0.5, 0.5), part="pivot", faces=()))
    body(E, S)
    D.head(E, S)
    fins(E, S)
    knuckles(E, S)
    tubercles(E, S)
    spout(E, S)
    return E, S


# ---------------------------------------------------------------------------------------------------------------- animation

def anims(kind, S, E):
    """The whales' moments with their old codes and lengths (the entity files tie sounds to frames), on the new pivots."""
    sp = S["sp"]
    orca = sp.startswith("orca")
    calf = "calf" in kind
    L = S["L"] * M
    A = {}
    tail = 1.15 if orca else 1.0

    def stroke(t, amp, lag=0.11):
        return {"rear": {"rz": 1.6 * amp * S_(t)}, "stock1": {"rz": 3.5 * amp * S_(t - lag)}, "stock2": {"rz": 6.0 * amp * S_(t - 2 * lag)},
                "fluke": {"rz": 11.0 * amp * S_(t - 3 * lag)}, "front": {"rz": -1.0 * amp * S_(t + lag)}, "head": {"rz": -0.8 * amp * S_(t + 2 * lag)}}

    def pec(t, droop, roll=0.0):
        return {"pecL": {"rx": droop + roll * S_(t)}, "pecR": {"rx": -droop - roll * S_(t)}}

    def merge(*ds):
        out = {}
        for d in ds:
            for k, v in d.items():
                out.setdefault(k, {}).update(v)
        return out

    hide = lambda: {f"mist{k}": {"ox": 0.0, "oy": 0.0, "sx": 1, "sy": 1, "sz": 1} for k in (0, 1)}
    A["idle"] = (120, True, lambda t: merge(stroke(t, 0.35 * tail, 0.1), pec(t, 0, 3.0), {"root": {"oy": 0.8 * S_(t), "rz": 0.6 * S_(t + 0.25)}}))
    A["swim"] = (60 if not calf else 44, True, lambda t: merge(stroke(t, 1.0 * tail), pec(t, -4.0, 2.0), {"root": {"oy": 1.0 * S_(t + 0.25)}}))
    A["swimfast"] = (34 if not calf else 26, True, lambda t: merge(stroke(t, 1.6 * tail), pec(t, -12.0, 2.0), {"root": {"oy": 1.5 * S_(t + 0.25)}}))
    m = S["_mist"]

    def blow(t):
        """Surface and breathe: the head lifts, the plume rises fast out of the blowholes, hangs, thins and the head goes down."""
        lift = bump(t, 0.0, 0.15, 0.5, 0.8)
        d = merge(stroke(t * 1.5, 0.3), {"root": {"rz": -2.5 * lift, "oy": 0.02 * L * lift}})
        k = bump(t, 0.09, 0.22, 0.50, 0.78)
        sy = 1 + (m["stretch"] - 1) * k
        sx = 1 + 0.25 * k
        for n in (0, 1):      # an offset is scaled with its box in the game, so it is divided by the stretch here
            d[f"mist{n}"] = {"ox": k * m["dx"] / sx, "oy": k * (m["top"] - 1.0 - m["bot"]) / sy, "sx": sx, "sy": sy, "sz": 1 + 0.4 * k}
        return d
    A["blow"] = (90, False, blow)

    def dive(t):
        a = bump(t, 0.0, 0.35, 0.62, 1.0)
        arch = 1.0 if not orca else 0.6
        return merge(hide(), {"root": {"rz": 18 * a * arch, "oy": -0.08 * L * a}, "front": {"rz": 6 * a * arch}, "rear": {"rz": 6 * a * arch},
                              "stock1": {"rz": 8 * a * arch}, "stock2": {"rz": 12 * a * arch}, "fluke": {"rz": 16 * a * arch - 8 * bump(t, 0.3, 0.45, 0.5, 0.7)}},
                     pec(t, 10 * a))
    A["dive"] = (110, False, dive)

    def breach(t):
        up = bump(t, 0.05, 0.38, 0.40, 0.78)
        pitch = -62 * bump(t, 0.0, 0.32, 0.38, 0.62) + 18 * bump(t, 0.55, 0.70, 0.78, 0.95)
        roll = 70 * bump(t, 0.25, 0.55, 0.7, 1.0)
        rise = (0.55 if not orca else 0.6) * L * up
        return merge(hide(), stroke(t * 3, 1.4 * (1 - smooth((t - 0.3) / 0.2))), {"root": {"rz": pitch, "rx": roll, "oy": rise}}, pec(t, -40 * up, 6.0))
    if sp.startswith("hump") or orca:
        A["breach"] = (96 if not calf else 70, False, breach)

    def spyhop(t):
        a = bump(t, 0.0, 0.3, 0.75, 1.0)
        return merge(hide(), {"root": {"rz": -70 * a, "oy": 0.32 * L * a, "ry": 25 * S_(t) * a}, "stock2": {"rz": 6 * a},
                              "fluke": {"rz": 4 * a * S_(t * 2)}}, pec(t, -20 * a))
    if sp.startswith("gray") or orca:
        A["spyhop"] = (120, False, spyhop)

    def pecslap(t):
        a = bump(t, 0.0, 0.2, 0.8, 1.0)
        s = math.sin(W.TAU * t * 3)
        return merge(hide(), {"root": {"rx": -80 * a}, "pecL": {"rx": -70 * a + 30 * a * s}, "pecR": {"rx": -10 * a}})
    if sp.startswith("hump"):
        A["pecslap"] = (100, False, pecslap)

    def attack(t):
        a = bump(t, 0.0, 0.25, 0.55, 1.0)
        snap = bump(t, 0.3, 0.45, 0.55, 0.8)
        return merge(stroke(t * 2, 1.8 * a), {"root": {"rx": 25 * a, "oy": 0.6 * a}, "head": {"rz": 10 * snap}, "front": {"rz": 5 * snap}}, pec(t, -10 * a))
    if orca:
        A["attack"] = (30, False, attack)
    A["hurt"] = (16, False, lambda t: merge(stroke(t, 2.0 * bump(t, 0, 0.2, 0.4, 1.0)), {"root": {"rx": 8 * bump(t, 0, 0.25, 0.4, 1.0)}}))
    A["die"] = (40, False, lambda t: merge(hide(), {"root": {"rx": 175 * smooth(t), "oy": 0}, "fluke": {"rz": -6 * smooth(t)},
                                                    "pecL": {"rx": -30 * smooth(t)}, "pecR": {"rx": 30 * smooth(t)}}))
    return A


def animations_json(kind, S, E):
    present = {e.name for e in E}
    out = []
    for code, (frames, loop, fn) in anims(kind, S, E).items():
        out.append({"name": W.NAMES[code], "code": code, "quantityframes": frames,
                    "onActivityStopped": "PlayTillEnd" if code in ("die", "hurt", "blow", "dive", "breach", "spyhop", "pecslap") else "EaseOut",
                    "onAnimationEnd": "Repeat" if loop else ("Hold" if code == "die" else "EaseOut"),
                    "keyframes": W.keyframes(frames, loop, fn, present)})
    return out


# ---------------------------------------------------------------------------------------------------------------- skins

PAL = {
    "orca": dict(top="#3a3f47", side="#202327", low="#17191c", white="#e2e0d8", shade="#bfc0bb", saddle="#62676c", saddle2="#41454a",
                 dark="#0d0e10", lid="#4a5058", fin="#24272b"),
    "orcacalf": dict(top="#3e434b", side="#2a2d32", low="#222428", white="#dcc2a0", shade="#c2a988", saddle="#4d5157", saddle2="#3f4348",
                     dark="#0b0c0d", lid="#555b63", fin="#2c2f34"),
    "gray": dict(back="#43484e", side="#4f545a", low="#5d6166", pale="#7d8287", pale2="#6b7075", barn="#bdb8aa", lice="#9a6b44",
                 dark="#202326", line="#383c40", fin="#50555b"),
    "graycalf": dict(back="#43474c", side="#4d5156", low="#595d61", pale="#7a7e83", pale2="#6a6e73", barn="#b0ac9f", lice="#94683f",
                     dark="#1b1d20", line="#303337", fin="#464a4f"),
    "hump": dict(top="#454a52", side="#2c2f34", low="#3a3e43", white="#d3d3cd", ridge="#b4b6b2", groove="#3a3e43", barn="#d8d3c3",
                 knob="#454a50", dark="#0f1012", line="#16181a", lid="#4c5157", fin="#2d3034"),
    "humpcalf": dict(top="#535860", side="#3d4146", low="#474b50", white="#cfcfca", ridge="#b2b4b0", groove="#464a50", barn="#cbc6b7",
                     knob="#555a61", dark="#121315", line="#1d1f22", lid="#5c6168", fin="#3c4045"),
}


def mouth_y(S, x):
    L = S["L"] * M
    m = np.array(S["mouth"]) * L
    return np.interp(x, m[:, 0], m[:, 1])


def eye_marks(P, n, e, S, col, c, ring=True):
    """The eye: one or two dark texels on the cheek's side with a lighter lid over and behind them."""
    L = S["L"] * M
    calf = "calf" in S["sp"]
    if not e.name.startswith("cheek"):
        return col
    side = np.abs(n[2]) > 0.5
    ex, ey = S["eye"][0] * L, S["eye"][1] * L
    ax, ay = P[..., 0] - ex, P[..., 1] - ey
    w2 = 0.27 if calf else 0.52
    if ring:
        col = put(col, c["lid"], side & (np.abs(ax - 0.25) < w2 + 0.5) & (np.abs(ay - 0.25) < 0.77) & ~((np.abs(ax) < w2) & (np.abs(ay) < 0.27)))
    col = put(col, c["dark"], side & (np.abs(ax) < w2) & (np.abs(ay) < 0.27))
    return col


def blowholes(P, n, S, col, c):
    L = S["L"] * M
    bx = S["blow"] * L
    top = n[1] > 0.5
    if S["sp"] == "graycalf":     # (round 8) a pale-rimmed pair, two texels long, so they read on the calf's small head
        for sgn in (1, -1):
            dx, dz = P[..., 0] - bx, P[..., 2] - sgn * 0.6
            col = put(col, c["pale"] * 1.12, top & (np.abs(dx) < 0.8) & (np.abs(dz) < 1.1))
        for sgn in (1, -1):
            dx, dz = P[..., 0] - bx, P[..., 2] - sgn * 0.6
            col = put(col, c["dark"] * 1.3, top & (np.abs(dx) < 0.27) & (np.abs(dz) < 0.75))
        return col
    for sgn in (1, -1):
        dx, dz = P[..., 0] - bx, P[..., 2] - sgn * 0.6
        col = put(col, c["dark"] * 1.3, top & (np.abs(dx - 0.6 * np.abs(dz) * 0) < 0.27 + 0.0) & (np.abs(dz) < (0.75 if "calf" not in S["sp"] else 0.4)))
    return col


def paint_orca(P, n, e, S, face):
    c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
    calf = "calf" in S["sp"]
    L = S["L"] * M
    u, v, zs = coords(P, S)
    g = strokes(P, 11)
    g2 = strokes(P, 12, (1.0, 0.5, 0.5))
    t = np.clip((v - 0.35) / 0.6, 0, 1)
    col = c["low"] * (1 - np.clip(v / 0.4, 0, 1))[..., None] + c["side"] * np.clip(v / 0.4, 0, 1)[..., None]
    col = col * (1 - 0.55 * t[..., None]) + c["top"] * 0.55 * t[..., None]
    col = col * ((0.92 + 0.16 * g) if calf else (0.86 + 0.28 * g))[..., None]
    hl = (not calf) & (np.abs(v - 0.80 - 0.05 * np.sin(u * 9)) < 0.05) & (g2 > 0.45) & (u > 0.10) & (u < 0.80)
    col = put(col, col * 1.35 + 6, hl)
    x, y = P[..., 0], P[..., 1]
    under = n[1] < -0.5
    # the white (round 9, f3-8: "edges a coarse staircase with 1-2 texel jags, the cream flat"): every edge is one smooth curve, so
    # each step of it is a single texel. The chin and throat: white below the mouth line, then behind the mouth's corner a smooth
    # fall to the narrow belly band at the flippers; the flank lobe one sweep up from the belly with a smooth leading curve, high
    # behind the fin, running out to a point toward the tail
    mv = (mouth_y(S, x) - S["_prof"].at(x)[0]) / np.maximum(S["_prof"].at(x)[1] - S["_prof"].at(x)[0], 1e-3)
    um = S["mouth"][-1][0]
    mv_end = float((mouth_y(S, um * L) - S["_prof"].at(um * L)[0]) / max(float(S["_prof"].at(um * L)[1] - S["_prof"].at(um * L)[0]), 1e-3))
    band = 0.035
    fall = W.smooth_arr(u, um, 0.315)
    throat = np.where(u < um, mv, mv_end + (band - mv_end) * fall)
    lobe = 0.47 * W.smooth_arr(u, 0.505, 0.625) * (1 - W.smooth_arr(u, 0.665, 0.805)) ** 1.15
    top = np.where(u < 0.40, throat, np.where(u < 0.815, np.maximum(band, band + lobe), -0.2))
    wz = interp(u, [(0.0, 1.2), (0.29, 0.95), (0.33, 0.32), (0.50, 0.32), (0.56, 0.75), (0.76, 0.6), (0.82, 0.0)])
    white = np.where(under, (np.abs(zs) < wz) & (u < 0.81), v < top)
    if e.parent == "head" and e.name.startswith("jaw"):    # the whole lower jaw below the line is white, the line crisp
        white = white | (y < mouth_y(S, x) - 0.02) & (n[1] < 0.5)
    # a slight lift toward the middle of each patch, so the white (the calf's peach cream) is not flat
    inner = np.where(under, np.clip((wz - np.abs(zs)) / 0.5, 0, 1), np.clip((top - v) / 0.18, 0, 1))
    wt = c["white"] * (0.93 + 0.05 * g + 0.07 * inner)[..., None]
    if not calf:
        wt = put(wt, c["shade"] * (0.95 + 0.1 * g)[..., None], (v < 0.10) & (g2 > 0.55) & ~under)
    col = np.where(white[..., None], wt, col)
    # the eye patch: a smooth elongated teardrop over and behind the eye, rounded in front, tapering to a point toward the tail and
    # rising a little along its length
    ln, hh = (0.13, 0.022) if not calf else (0.13, 0.034)
    fx, fy = (S["eye"][0] + 0.012) * L, (S["eye"][1] + 0.022) * L
    rise = 0.30
    if calf:     # (round 10, f3-9: cut in two where the cheek meets the neck) the calf's lies wholly on the neck's flank, just behind
        # the seam, and rises less so its top stays on that one face
        fx, fy, rise = (S["nodes"][0][0] + 0.008) * L, (S["eye"][1] + 0.014) * L, 0.15
        ln, hh = 0.15, 0.042
    ang = math.atan2(rise, 1.0)
    ax, ay = math.cos(ang), math.sin(ang)
    sa = ((x - fx) * ax + (y - fy) * ay) / (ln * L)
    dd = (-(x - fx) * ay + (y - fy) * ax) / (hh * L)
    hs = np.where(sa < 0.28, np.sqrt(np.clip(1 - ((sa - 0.28) / 0.28) ** 2, 0, 1)), np.clip(1 - (sa - 0.28) / 0.72, 0, 1) ** (1.2 if not calf else 0.85))
    patch = (sa >= 0) & (sa <= 1) & (np.abs(dd) < hs) & (np.abs(n[2]) > 0.3)
    lift = np.clip(1 - np.abs(dd) / np.maximum(hs, 1e-3), 0, 1)
    col = put(col, c["white"] * (0.93 + 0.05 * g + 0.07 * lift)[..., None], patch)
    # the saddle: grey over the back behind the fin, a darker rim inside a pale one
    d = S.get("dorsal")
    if d:
        cu, ru = d["x"] + d["base"] * 1.10, d["base"] * (0.62 if not calf else 0.55)
        r = np.hypot((u - cu - 0.03 * zs * zs) / ru, np.clip(1.0 - v, 0, None) / 0.24) + 0.10 * (g2 - 0.5)
        col = put(col, c["saddle2"] * (0.95 + 0.1 * g)[..., None], (r < 1.0) & ~white)
        col = put(col, c["saddle"] * (0.95 + 0.1 * g)[..., None], (r < 0.80) & ~white)
    if e.parent == "head":
        col = eye_marks(P, n, e, S, col, c)
    col = blowholes(P, n, S, col, c)
    return col


def paint_gray(P, n, e, S, face):
    c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
    calf = "calf" in S["sp"]
    L = S["L"] * M
    u, v, zs = coords(P, S)
    g = strokes(P, 21)
    g2 = strokes(P, 22, (1.0, 0.5, 0.5))
    col = c["low"] * (1 - np.clip(v / 0.5, 0, 1))[..., None] + c["side"] * np.clip(v / 0.5, 0, 1)[..., None]
    tt = np.clip((v - 0.5) / 0.5, 0, 1)
    col = col * (1 - tt[..., None]) + c["back"] * tt[..., None]
    col = col * (0.90 + 0.20 * g)[..., None]
    # mottling (round 3, after f3-2: one-texel flecks, ring scars and scattered lice read as digital static from a normal distance):
    # pale blotches several texels across with soft broken edges, gathered in large clouds on the head, back and flanks, with clean
    # slate between the clouds; a lighter core in the biggest blotches. No single flecks, no rings. The calf is darker and smoother.
    sc = (S["L"] / 13.5) ** 0.5
    cloud = fbm(P, 1 / (14.0 * sc), 31 if not calf else 33)
    wgt = np.clip(1.15 - 0.6 * u, 0.6, 1.0) * np.clip(0.35 + v, 0.45, 1.0)
    inside = np.clip((cloud - 0.47) * 5.0, 0, 1) * wgt
    blot = fbm(P, 1 / (3.2 * sc), 37, oct=2)
    edge = (strokes(P, 41, (1.0, 1.0, 1.0)) - 0.5) * 0.07       # breaks the blotch edges by a texel here and there
    thr = (0.69 if calf else 0.66) - 0.16 * inside
    b = blot + edge
    m1 = (b > thr) & (inside > 0.05)
    m2 = (b > thr + (0.10 if calf else 0.07)) & (inside > 0.25)
    pale = c["pale"] * (0.93 + 0.12 * g)[..., None]
    pale2 = c["pale2"] * (0.94 + 0.12 * g)[..., None]
    col = put(col, col * 0.75 + pale2 * 0.25, (b > thr - 0.035) & (inside > 0.05))     # a soft fringe a texel or so round each blotch
    col = put(col, col * 0.30 + pale2 * 0.70, m1)
    col = put(col, col * 0.35 + pale * 0.65, m2)
    if calf:     # (round 8, f3-7: "a plain uniform dark slab") a few soft single flecks inside the clouds as well
        col = put(col, col * 0.45 + pale2 * 0.55, (strokes(P, 46, (1.0, 1.0, 1.0)) > 0.975) & (inside > 0.15))
    # barnacle clusters (round 4): only on the head and the body in front of the flippers, small pale dots with a rust dot here and
    # there, gathered in a few clusters
    if not calf:
        fx = S["flipper"]["x"]
        zone = np.where(e.parent == "head", (v > 0.35).astype(float), ((u < fx) & (v > 0.45)).astype(float))
        clus = fbm(P, 1 / 4.0, 43, oct=2) * zone
        dots = strokes(P, 45, (1.0, 1.0, 1.0))
        col = put(col, c["barn"] * (0.90 + 0.12 * g)[..., None], (clus > 0.63) & (dots > 0.72))
        col = put(col, c["lice"] * (0.92 + 0.12 * g)[..., None], (clus > 0.63) & (dots < 0.06))
    x, y = P[..., 0], P[..., 1]
    side = np.abs(n[2]) > 0.5
    if e.parent == "head":
        # the mouth: an arched dark line, the upper jaw over it a shade lighter; two or three throat grooves under the chin
        col = put(col, c["line"], side & (x < S["mouth"][-1][0] * L) & (np.abs(y - mouth_y(S, x)) < 0.30))
        col = eye_marks(P, n, e, S, col, dict(c, lid=c["pale2"]))
    if e.parent == "head" or e.name.startswith("neck"):
        under = n[1] < -0.5
        for zz in (-0.28, 0.0, 0.28):
            gr = under & (np.abs(zs - zz) < 0.07 + 0.0 * zz) & (u > 0.06) & (u < (0.22 if zz else 0.24))
            col = put(col, c["line"], gr)
    col = blowholes(P, n, S, col, c)
    return col


def paint_hump(P, n, e, S, face):
    c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
    calf = "calf" in S["sp"]
    L = S["L"] * M
    u, v, zs = coords(P, S)
    g = strokes(P, 61)
    g2 = strokes(P, 62, (1.0, 0.5, 0.5))
    t = np.clip((v - 0.35) / 0.6, 0, 1)
    col = c["low"] * (1 - np.clip(v / 0.4, 0, 1))[..., None] + c["side"] * np.clip(v / 0.4, 0, 1)[..., None]
    col = col * (1 - 0.6 * t[..., None]) + c["top"] * 0.6 * t[..., None]
    col = col * (0.88 + 0.24 * g)[..., None]
    x, y = P[..., 0], P[..., 1]
    under = n[1] < -0.85     # (the bilge planks, rolled 40 degrees, are painted as flank)
    side = np.abs(n[2]) > 0.5
    # the pleated throat: pale ridges and dark grooves along the body, from the chin to the navel; on the flanks they rise up to
    # the mouth line at the front and fall to the belly at half the length
    mv = (mouth_y(S, x) - S["_prof"].at(x)[0]) / np.maximum(S["_prof"].at(x)[1] - S["_prof"].at(x)[0], 1e-3)
    ptop = interp(u, [(0.0, 0.40), (0.15, 0.42), (0.215, 0.40), (0.27, 0.32), (0.34, 0.22), (0.42, 0.12), (0.50, 0.03), (0.53, -0.2)])
    ptop = np.where(u < 0.215, np.minimum(mv - 0.16, 0.9), ptop)
    ptop = np.where(u < 0.035, -1.0, ptop)
    period = 1.5 if not calf else 1.0
    ridge_side = np.mod(y, period) < period * 0.55
    ridge_dn = np.mod(P[..., 2] + 50 * period, period) < period * 0.55
    pz = interp(u, [(0.0, 1.3), (0.45, 1.3), (0.52, 0.5), (0.56, 0.0)])
    pl = np.where(under, (np.abs(zs) < pz) & (u < 0.56), (v < ptop) & ~(n[1] > 0.5))
    # (round 6, f3-5: "a barcode of near-white and near-black one-texel stripes"): a soft grey-white throat, mottled and patchy, with
    # fine grooves only about three value steps darker, every other one left out; its edge fades into the flank in two mottled shades
    gp = period * 2
    groove = np.where(under, np.mod(P[..., 2] + 50 * gp, gp) < period * 0.5, np.mod(y, gp) < period * 0.5)
    mott = fbm(P, 1 / 3.0, 63, oct=2)
    base = c["ridge"] * (0.90 + 0.08 * g)[..., None] * (0.90 + 0.18 * mott)[..., None]
    base = np.where((fbm(P, 1 / 5.0, 64) > 0.62)[..., None], base * 0.82 + col * 0.18, base)       # grey patches in the white
    rc = np.where(groove[..., None], base * 0.84, base)
    band = np.where(under, (np.abs(zs) >= pz) & (np.abs(zs) < pz + 0.30) & (u < 0.60), (v >= ptop) & (v < ptop + 0.08) & ~(n[1] > 0.5))
    band = band & (ptop > -0.5)
    mix = np.where((fbm(P, 1 / 2.5, 65, oct=2) > 0.5)[..., None], col * 0.5 + base * 0.5, col * 0.78 + base * 0.22)
    col = np.where(pl[..., None], rc, np.where(band[..., None], mix, col))
    # the belly behind the pleats: blotched grey-white
    bm = under & (u > 0.50) & (u < 0.80) & (fbm(P, 1 / 5.0, 77) > 0.50)
    col = put(col, c["ridge"] * (0.9 + 0.15 * g)[..., None], bm)
    # grey scratches on the back and flanks
    st = vnoise(P * np.array([0.22, 1.0, 1.0]), 1 / 0.8, 51)
    col = put(col, col * 1.6 + 12, (st > 0.92) & (vnoise(P, 1 / 12, 53) > 0.55) & (v > 0.35) & ~pl)
    if e.parent == "head":
        # the mouth line: long, arched over the jaw, down behind to the corner under the eye
        col = put(col, c["line"], side & (x < S["mouth"][-1][0] * L) & (np.abs(y - mouth_y(S, x)) < 0.30))
        # pale crowns of knobs painted between the boxes (the rostrum's sides and the chin): small white barnacle clumps
        if not calf:
            bc = (fbm(P, 1 / 2.5, 72, oct=2) > 0.68) & (strokes(P, 71, (1.0, 1.0, 1.0)) > 0.35) & (u < 0.06)    # a few clumps on the chin tip
            col = put(col, (c["barn"] * 0.75 + col * 0.25) * (0.9 + 0.15 * g)[..., None], bc)
        col = eye_marks(P, n, e, S, col, c)
    col = blowholes(P, n, S, col, c)
    return col


def paint_knob(P, n, e, S, face):
    c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
    g = strokes(P, 81, (0.5, 0.5, 0.5))
    if S["sp"].startswith("hump"):
        # (round 7) the skin where the knob stands, as if the knob's every face faced the way the skin does there, a shade lighter on
        # its crown and darker at its base and underside
        jaw = e.name.startswith("jaw")
        nk = np.array([0.0, 0.0, 1.0 if e.box[5] > 0 else -1.0]) if jaw else np.array([0.0, 1.0, 0.0])
        col = paint_hump(P, nk, e, S, "north" if jaw else "up")
        out = (face in SIDES and jaw and face != ("north" if e.box[5] > 0 else "south")) if jaw else face == "up"
        crown = (face == ("south" if e.box[5] > 0 else "north")) if jaw else face == "up"
        if crown:
            col = col * 1.13 + 4
            k = int("".join(ch for ch in e.name if ch.isdigit()) or 0)
            ctr = P.mean(axis=(0, 1))
            mid = np.max(np.abs(P - ctr), axis=-1) < 0.55
            if k % 4 == 0 and "calf" not in S["sp"] and not jaw:      # a muted barnacle on a few
                col = put(col, (c["barn"] * 0.45 + col * 0.55) * (0.95 + 0.08 * g)[..., None], mid)
        elif face == "down":
            col = col * 0.72
        else:          # the sides: the lowest texel row darker, the base where the knob meets the skin
            col = col.copy()
            col[-1:] = col[-1:] * 0.74
            col[:-1] = col[:-1] * 1.04
        return col
    # the gray whale's knuckles: the back's colour, lit crown, a light top texel row and a dark bottom row on the sides
    col = paint_gray(P, n, e, S, face)
    return col


def paint_fin(P, n, e, S, face, sc):
    s, r, dc = sc
    c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
    sp = S["sp"]
    g = strokes(P, 31, (1.0, 0.5, 0.5))
    g2 = strokes(P, 32, (0.5, 0.5, 0.5))
    under = n[1] < -0.3
    kind = e.part.replace("plane", "")
    if sp.startswith("orca"):
        col = c["fin"] * (0.88 + 0.26 * g)[..., None]
        if kind == "fluke" and under.all():      # the white undersides of the flukes, inside a black rim
            col = put(col, c["white"] * (0.95 + 0.08 * g)[..., None], (r < 0.62 - 0.2 * s) & (s < 0.86))
        if kind == "dorsal":     # a little sheen up the leading edge
            col = put(col, c["top"] * (0.95 + 0.1 * g)[..., None], (r < 0.12) & (s > 0.05))
        return col
    if sp.startswith("gray"):
        col = c["fin"] * (0.90 + 0.20 * g)[..., None]
        # soft pale blotches as on the body (single flecks read as static), fewer on the calf
        b = fbm(P, 1 / 2.6, 39, oct=2) + (g2 - 0.5) * 0.07
        thr = 0.66 if "calf" in sp else 0.62
        col = put(col, col * 0.30 + c["pale2"] * 0.70, b > thr)
        col = put(col, col * 0.35 + c["pale"] * 0.65, (b > thr + 0.07) & ("calf" not in sp))
        col = put(col, c["line"], (r > 0.88) & (s > 0.1))
        return col
    # humpback: flippers white with a dark base, a dark band on the trailing edge of the inner half and a blotch outside; flukes
    # dark above, white below with a black serrated trailing edge and blotches
    calf = "calf" in sp
    wt = c["white"] * (0.94 + 0.10 * g)[..., None]
    dk = c["fin"] * (0.90 + 0.18 * g)[..., None]
    if kind == "pec":
        # (round 6, f3-5: "a hard white panel with black blotches"): white, the upper side with soft grey dapples in two shades, the
        # trailing edge darker in a two-shade blend, the root dark into the body
        nz = fbm(P, 1 / 4.0, 71) - 0.5
        sh1, sh2 = wt * 0.60 + dk * 0.40, wt * 0.30 + dk * 0.70
        col = wt
        if not under.all():
            dap = fbm(P, 1 / 3.0, 73, oct=2)
            col = put(col, sh1, dap > (0.58 if not calf else 0.62))
            col = put(col, sh2, (dap > (0.68 if not calf else 0.72)) & (s < 0.7))
            col = put(col, sh1, (r > 0.74 + 0.12 * nz) & (r <= 0.86 + 0.1 * nz))
            col = put(col, sh2, r > 0.86 + 0.1 * nz)
        else:
            col = put(col, wt * 0.82 + dk * 0.18, r > 0.86 + 0.1 * nz)
        col = put(col, sh1, s < 0.12 + 0.06 * nz)
        col = put(col, sh2, s < 0.06 + 0.04 * nz)
        return col
    if kind == "fluke":
        if under.all():
            bl = fbm(P, 1 / 6.0, 81) > (0.62 if not calf else 0.55)
            col = np.where(bl[..., None], dk, wt)
            col = put(col, dk, r > 0.84 - 0.06 * np.sin(s * 40) ** 2)
            return col
        return dk
    return dk * 1.05


def paint_mist(P, e, S):
    m = S["_mist"]
    v = np.clip((P[..., 1] - m["bot"]) / m["h"], 0, 1)
    a = (P[..., 0] - m["x"] if e.name == "mist0" else P[..., 2]) / m["half"][e.name]
    g = strokes(P, 41, (0.5, 0.5, 0.5))
    if S.get("vblow") and e.name == "mist1":     # the gray whale's heart-shaped blow: two columns leaning apart, seen from in front
        cen = 0.18 + 0.55 * v ** 1.2
        wide = 0.10 + 0.42 * np.sin(np.clip(v * 1.15, 0, 1) * math.pi / 2) ** 1.6
        rim = np.minimum(np.abs(a - cen), np.abs(a + cen)) / wide
    else:
        wide = 0.22 + 0.75 * np.sin(np.clip(v * 1.15, 0, 1) * math.pi / 2) ** 1.6
        rim = np.abs(a) / wide
    on = (rim < 1) & (g > 0.10 + 0.55 * np.clip(rim - 0.45, 0, 1) + 0.45 * np.clip(v - 0.72, 0, 1) / 0.28)
    col = np.array([214.0, 220.0, 224.0]) * (0.90 + 0.14 * strokes(P, 42, (0.5, 0.5, 0.5)))[..., None]
    return col, on


PAINTERS = {"orca": paint_orca, "orcacalf": paint_orca, "gray": paint_gray, "graycalf": paint_gray, "hump": paint_hump, "humpcalf": paint_hump}
LEDGE = {1: 0.76}


def paint(kind, E, S, Wd, H):
    rng = np.random.default_rng(sum(map(ord, kind)) * 7919)
    img = np.zeros((H * PPV, Wd * PPV, 4), float)
    assigned = np.zeros(img.shape[:2], bool)
    T = W.world_frames(E)
    local = lambda name: (lambda e: (W.rot_m(*e.rot), np.array(e.origin) - W.rot_m(*e.rot) @ np.array(e.origin)))({x.name: x for x in E}[name])
    fn = PAINTERS[S["sp"]]
    for e in E:
        for f in e.faces:
            P, n, (x0, y0, w, h) = W.face_texels(e, f, T)
            alpha = np.full((h, w), 255.0)
            if e.part == "mist":
                col, a = paint_mist(P, e, S)
                alpha = a * 255.0
            elif e.parent in S["_fins"]:
                P2, _, _ = W.face_texels(e, f, local)
                ins, sc = D.fin_coords(P2, e, S)
                col = paint_fin(P, n, e, S, f, sc)
                if e.part.endswith("plane"):
                    lab, nl = label(ins)
                    if nl > 1:      # one piece: a stray texel cut off at a small fin's tip floated over it
                        sizes = np.bincount(lab.ravel())
                        sizes[0] = 0
                        ins = lab == int(np.argmax(sizes))
                    alpha = ins * 255.0
            elif e.part == "flukeroot":
                g = strokes(P, 31, (1.0, 0.5, 0.5))
                col = srgb(PAL[S["sp"]]["fin"]) * (0.90 + 0.2 * g)[..., None]
            elif e.part == "knob":
                col = paint_knob(P, n, e, S, f)
            elif e.part == "knuckle":
                # (round 11) the body's mottled grey, as if each face faced up like the back under it: a shade lighter on top, the
                # lowest side row a shade darker, and a pale barnacle scar on one or two
                col = paint_gray(P, np.array([0.0, 1.0, 0.0]), e, S, "up")
                col = col * (1.05 if f == "up" else 1.0)
                if f in SIDES or f in ("east", "west"):
                    col = col.copy()
                    col[-1:] = col[-1:] * 0.88
                kn = e.name[len("knuckle"):]
                if f == "up" and kn in (("2", "5") if "calf" not in S["sp"] else ("3",)):
                    ctr = P.mean(axis=(0, 1))
                    col = put(col, srgb(PAL[S["sp"]]["pale"]) * 1.08, np.max(np.abs(P - ctr) * np.array([0.7, 1.0, 1.0]), axis=-1) < 0.6)
            else:
                col = fn(P, n, e, S, f)
                if f in ("east", "west") and (e.parent != "head" or f == "east"):
                    col = col * (1.28 - 0.0009 * col.mean(-1, keepdims=True))      # the hairline of an end face at a joint: as light as the flank beside it
                if (e.tier == 1 or e.name.startswith("cheek")) and f in SIDES:
                    col = col * (1 + 0.5 * abs(n[0]))      # a flank turned to the taper is lit darker than the one beside it (dolphins run 13280)
                if e.tier in LEDGE and f == "up":
                    col = col * LEDGE[e.tier]
            if e.part != "mist":
                col = col * (1 + rng.normal(0, 0.03, (h, w)))[..., None] + rng.normal(0, 1.6, (h, w))[..., None]
            img[y0:y0 + h, x0:x0 + w, :3] = np.clip(col, 0, 255)
            img[y0:y0 + h, x0:x0 + w, 3] = alpha
            assigned[y0:y0 + h, x0:x0 + w] = True
    dist, (iy, ix) = distance_transform_edt(~assigned, return_indices=True)
    out = img[iy, ix]
    gut = ~assigned
    out[..., :3][gut] = out[..., :3][gut] * (1 + rng.normal(0, 0.028, gut.sum()))[:, None] + rng.normal(0, 1.6, gut.sum())[:, None]
    out[..., 3][gut & (dist > W.FILL_PX)] = 0
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------------------------------------------------------- build

def build(only=None):
    """Every shape and skin is made in memory first and written only when all of them are done (the shared tree always builds)."""
    W.SHAPES_DIR.mkdir(parents=True, exist_ok=True)
    W.TEX_DIR.mkdir(parents=True, exist_ok=True)
    done = []
    for kind in SPECIES:
        if only and not any(o in kind for o in only):
            continue
        E, S = rig(kind)
        Wd, H = W.best_pack(E)
        for e in E:
            e.uv = {f: [round(v * PPV) / PPV for v in uv] for f, uv in e.uv.items()}
        W.check_border(E, Wd, H, kind)
        an = animations_json(kind, S, E)
        shape = W.to_shape(E, S["L"] * M, Wd, H, f"{W.TEX_PREFIX}/{kind}", an)
        done.append((kind, json.dumps(shape, indent=1), paint(kind, E, S, Wd, H)))
        print(f"{kind}: {sum(1 for e in E if e.faces)} boxes with faces of {len(E)} elements, skin {Wd * PPV}x{H * PPV}, {len(an)} animations")
    for kind, js, img in done:
        (W.SHAPES_DIR / f"{kind}.json").write_text(js, encoding="utf-8")
        img.save(W.TEX_DIR / f"{kind}.png")


if __name__ == "__main__":
    build(set(sys.argv[1:]) or None)
