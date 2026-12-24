"""Whales of the open sea off Washington, Oregon and California: gray whale, humpback whale and orca. Shapes, animations and
skins at true size (1 block = 1 m, 16 voxels a metre, 2 texels a voxel like vanilla's animals: 32 px a block at size 1).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales.py            # writes shapes/entity/animal/whale/*.json and the skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales_entity.py     # entity JSONs, lang part, sounds config
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales_sheet.py      # offline sheets (ours | vanilla | photo)

Forms (one shape and one skin each; calves have their own proportions, so their texel density stays vanilla's):
    graywhale-adult 13.5 m, graywhale-calf 4.8 m, humpback-adult 14.0 m, humpback-calf 4.5 m,
    orca-male 7.5 m (1.8 m straight dorsal fin), orca-female 6.2 m (0.9 m falcate fin), orca-calf 2.5 m.

Shape space as vanilla's animals: the animal faces -X, +Y is up, left is +Z, the model is centred on x = 8, z = 8 and its
belly line sits on y = 0. The body is a spindle of sections along x, each three boxes (a narrower belly tier, the full-width
middle, a narrower back tier) so the cross section is round; every tier box is tilted to follow its own line of the side
profile (no terraces: the pinnipeds' lesson, mammals-r1.md). Hidden faces (a tier's face inside the next tier, section ends
inside the neighbouring section) are left out.

Hierarchy (faceless pivots, unrotated at rest, so the swim can bend the body):
    root (centre of mass) > front > head; root > rear > stock1 > stock2 > fluke.
Pectoral fins hang from `front`, dorsal fin, hump and knuckles from the pivot over them, the flukes from `fluke`. The blow
(spout) boxes sit inside the head at rest and rise out of the blowholes in the `blow` animation (stretched upward), so the
spout needs no particles and no code.

Skins are painted in 3D: every texel knows its rest-pose point on the model, so mottling, patches and lines run across the
box seams (pinnipeds batch 7). The colours are the species' own, in vanilla's muted bands (stylecheck.py entity).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402

SHAPES_DIR = CONTENT / "shapes" / "entity" / "animal" / "whale"
TEX_DIR = CONTENT / "textures" / "entity" / "animal" / "whale"
TEX_PREFIX = f"{CONTENT_DOMAIN}:entity/animal/whale"
M = 16.0          # voxels a metre (a block)
PPV = 2           # texels a voxel, as vanilla's animals
MARGIN = 1.0      # voxels between the nets and the texture border
LEDGE = {2: 0.74, 3: 0.86}   # value of the exposed tier tops: the flank ledge (middle tier) and the shoulder ledge
FILL_PX = 6       # paint(): the gutter fill reaches this far from the faces
BORDER_PX = 2     # check_border: no face within this many texels of the border
TAU = 2 * math.pi
FACES = ("north", "east", "south", "west", "up", "down")
FACE_DEF = {
    "north": [(1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)], "south": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    "east": [(1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)], "west": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    "up": [(0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)], "down": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
}  # BL, BR, TR, TL seen from outside; uv [u1,v1,u2,v2]: BL=(u1,v2) BR=(u2,v2) TR=(u2,v1) TL=(u1,v1)
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
LEFT, RIGHT = 1, -1


# ---------------------------------------------------------------------------------------------------------------- species

# side profile control points in metres: (x from the snout tip, belly line y, back line y, half width)
GRAY_PTS = [(0.00, 0.80, 1.02, 0.20), (0.35, 0.56, 1.22, 0.38), (0.9, 0.32, 1.46, 0.58), (1.6, 0.15, 1.70, 0.78),
            (2.5, 0.04, 1.98, 0.96), (3.6, 0.00, 2.22, 1.08), (5.0, 0.00, 2.38, 1.16), (6.6, 0.06, 2.38, 1.13),
            (8.0, 0.22, 2.28, 0.98), (9.2, 0.48, 2.12, 0.76), (10.4, 0.78, 1.95, 0.50), (11.3, 0.98, 1.80, 0.33),
            (12.1, 1.12, 1.66, 0.21)]
HUMP_PTS = [(0.00, 0.84, 1.12, 0.40), (0.5, 0.52, 1.34, 0.68), (1.3, 0.24, 1.62, 0.95), (2.3, 0.08, 1.92, 1.18),
            (3.5, 0.00, 2.24, 1.36), (5.0, 0.00, 2.62, 1.46), (6.6, 0.10, 2.70, 1.40), (8.1, 0.36, 2.58, 1.18),
            (9.3, 0.60, 2.50, 0.88), (10.5, 0.78, 2.40, 0.58), (11.6, 0.86, 2.06, 0.36), (12.5, 0.90, 1.62, 0.22),
            (13.1, 0.95, 1.40, 0.15)]
# round 5 (run 49602: "the tail stock reads as a long thin rod"): the stock re-measured from a side silhouette (Wikimedia
# Commons "Humpback whale size.svg", Chris huh, CC BY-SA 3.0; snout to notch 1835 px, deepest 353 px at 0.45 L): depth
# 0.63 of the deepest at 0.75 L and 0.32 at 0.90 L, the belly line nearly level back to the flukes and the back falling to
# it; the stock stays deep and only the last metre reads thin (0.56 at the fluke insertion, 0.93 L). Here: 0.60 at 0.75 L,
# 0.27 at 0.89 L, 0.17 at 0.94 L over the fluke root; the half-width stays
# narrow (laterally flat, keeled).
ORCA_PTS = [(0.00, 0.54, 0.90, 0.22), (0.3, 0.30, 1.12, 0.43), (0.8, 0.10, 1.36, 0.60), (1.5, 0.00, 1.56, 0.70),
            (2.4, 0.00, 1.70, 0.75), (3.4, 0.04, 1.70, 0.72), (4.4, 0.16, 1.60, 0.61), (5.2, 0.34, 1.48, 0.45),
            (5.9, 0.56, 1.37, 0.29), (6.5, 0.72, 1.25, 0.18), (6.9, 0.80, 1.17, 0.13)]


def scaled(pts, sx, sy, sw=None):
    sw = sy if sw is None else sw
    return [(x * sx, yb * sy, yt * sy, hw * sw) for x, yb, yt, hw in pts]


def calf_pts(pts, s, chub=1.1, head=1.12):
    """A calf's profile: the adult's scaled, a little deeper and wider (chubby), the head a little longer."""
    L = pts[-1][0]
    out = []
    for x, yb, yt, hw in pts:
        f = x / L
        x2 = (f + (head - 1) * f * (1 - f) * 0.9) * L  # stretch the front half
        out.append((x2 * s, yb * s * chub, yt * s * chub, hw * s * chub))
    return out


SPECIES = {
    "graywhale-adult": dict(sp="gray", L=13.5, pts=GRAY_PTS, secs=None,
                            fluke=dict(x0=11.95, chord=1.25, span=3.4, thick=0.15, sweep=0.55, pieces=4),
                            pec=dict(x=3.0, y=0.55, len=1.75, chord=(0.66, 0.36), thick=0.14, droop=34, sweep=42, segs=2),
                            hump=dict(x0=8.0, x1=8.9, h=0.09, w=0.42), knuckles=dict(x0=9.05, x1=11.55, n=6, len=(2.0, 1.5), wv=(2.0, 1.5)),
                            eye=2.35, blow=dict(x=2.25, kind="V", height=3.6), head_back=0.68),
    "graywhale-calf": dict(sp="graycalf", L=4.8, pts=calf_pts(GRAY_PTS, 4.8 / 13.5), secs=[0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
                           fluke=dict(x0=11.95 * 4.8 / 13.5, chord=0.48, span=1.25, thick=0.08, sweep=0.2, pieces=3),
                           pec=dict(x=3.0 * 4.8 / 13.5 * 1.05, y=0.24, len=0.68, chord=(0.27, 0.15), thick=0.07, droop=34, sweep=40, segs=2),
                           hump=dict(x0=8.0 * 0.355, x1=8.9 * 0.355, h=0.05, w=0.16), knuckles=dict(x0=9.05 * 0.355, x1=11.55 * 0.355, n=4, len=(1.5, 1.0), wv=(1.5, 1.0)),
                           eye=2.35 * 0.355 * 1.06, blow=dict(x=2.25 * 0.355 * 1.06, kind="V", height=1.6), head_back=0.68),
    "humpback-adult": dict(sp="hump", L=14.0, pts=HUMP_PTS, secs=None,
                           fluke=dict(x0=12.3, chord=1.45, span=4.6, thick=0.16, sweep=0.75, pieces=4, tip=0.98, belly=0.2),
                           pec=dict(x=3.4, y=0.78, len=4.3, chord=(0.95, 0.42), thick=0.2, droop=8, sweep=22, segs=3, knobs=(2, 2, 2), knob=0.2),
                           dorsal=dict(x0=8.0, base=2.0, h=0.62, tiers=9, shape="ridge", thick=(0.8, 0.18)),
                           tubercles=True, eye=3.0, blow=dict(x=3.0, kind="bush", height=3.4),
                           head_back=0.84),
    "humpback-calf": dict(sp="humpcalf", L=4.5, pts=calf_pts(HUMP_PTS, 4.5 / 14.0), secs=[0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
                          fluke=dict(x0=12.3 * 4.5 / 14 * 1.0, chord=0.5, span=1.5, thick=0.08, sweep=0.25, pieces=3, tip=0.98, belly=0.2),
                          pec=dict(x=3.4 * 0.321 * 1.06, y=0.27, len=1.45, chord=(0.33, 0.15), thick=0.08, droop=8, sweep=22, segs=3, knobs=(1, 1, 1), knob=0.09),
                          dorsal=dict(x0=8.0 * 0.321, base=0.66, h=0.19, tiers=4, shape="ridge", thick=(0.28, 0.08)),
                          eye=3.0 * 0.321 * 1.06, blow=dict(x=3.0 * 0.321 * 1.06, kind="bush", height=1.4), head_back=0.84),
    "orca-male": dict(sp="orca", L=7.5, pts=ORCA_PTS, secs=None,
                      fluke=dict(x0=6.7, chord=0.72, span=2.1, thick=0.11, sweep=0.38, pieces=3, tip=1.3),
                      pec=dict(x=1.45, y=0.32, len=1.25, chord=(0.78, 0.56), thick=0.12, droop=36, sweep=30, segs=2, paddle=True),
                      dorsal=dict(x0=2.7, base=1.0, h=1.8, tiers=4, fr=(0.0, 0.45, 0.75, None, 1.0), shape="straight", thick=(0.15, 0.05)),
                      eye=0.95, blow=dict(x=1.25, kind="bush", height=2.0), head_back=0.66),
    "orca-female": dict(sp="orca", L=6.2, pts=scaled(ORCA_PTS, 6.2 / 7.5, 6.2 / 7.5 * 0.96), secs=None,
                        fluke=dict(x0=6.7 * 6.2 / 7.5, chord=0.6, span=1.7, thick=0.1, sweep=0.32, pieces=3, tip=1.3),
                        pec=dict(x=1.45 * 0.827, y=0.27, len=0.85, chord=(0.55, 0.38), thick=0.1, droop=36, sweep=32, segs=2, paddle=True),
                        dorsal=dict(x0=2.7 * 0.827, base=0.8, h=0.75, tiers=5, fr=(0.0, 0.3, 0.52, 0.7, 0.85, 1.0), shape="falcate", thick=(0.13, 0.05)),
                        eye=0.95 * 0.827, blow=dict(x=1.25 * 0.827, kind="bush", height=1.7), head_back=0.66),
    "orca-calf": dict(sp="orcacalf", L=2.5, pts=calf_pts(ORCA_PTS, 2.5 / 7.5, chub=1.12, head=1.1), secs=[0, 1, 2, 3, 4, 5, 6, 7, 8, 10],
                      fluke=dict(x0=6.7 / 3 * 1.0, chord=0.26, span=0.75, thick=0.06, sweep=0.12, pieces=2, tip=1.3),
                      pec=dict(x=1.45 / 3 * 1.06, y=0.12, len=0.4, chord=(0.27, 0.19), thick=0.05, droop=36, sweep=32, segs=1, paddle=True),
                      dorsal=dict(x0=2.7 / 3 * 1.04, base=0.32, h=0.3, tiers=2, fr=(0.0, 0.55, 1.0), shape="falcate", thick=(0.06, 0.03)),
                      eye=0.95 / 3 * 1.06, blow=dict(x=1.25 / 3 * 1.06, kind="bush", height=0.9), head_back=0.66),
}
# segment boundaries of the pivots (fraction of the body length): head | front | root | rear | stock1 | stock2 | fluke
PIVOTS = [("head", 0.0, 0.22), ("front", 0.22, 0.36), ("root", 0.36, 0.56), ("rear", 0.56, 0.68), ("stock1", 0.68, 0.78),
          ("stock2", 0.78, 0.875), ("fluke", 0.875, 1.01)]
PARENT = {"root": None, "front": "root", "head": "front", "rear": "root", "stock1": "rear", "stock2": "stock1", "fluke": "stock2"}


# ---------------------------------------------------------------------------------------------------------------- geometry

class El:
    """One cuboid. `box` (x0 x1 y0 y1 z0 z1) and `origin` are absolute rest-pose voxels as if every parent were unrotated (pivots
    are unrotated at rest, so this is the true rest pose for everything but the children of a rotated fin root)."""

    def __init__(self, name, parent, box, origin=None, part="body", faces=FACES, rot=(0.0, 0.0, 0.0)):
        self.name, self.parent, self.part = name, parent, part
        self.box = [float(v) for v in box]
        for a, b in ((0, 1), (2, 3), (4, 5)):
            assert self.box[b] > self.box[a], (name, box)
        self.origin = tuple(float(v) for v in origin) if origin else ((box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2)
        self.faces = tuple(faces)
        self.rot = tuple(float(v) for v in rot)
        self.uv = {}
        self.tier = None

    @property
    def size(self):
        b = self.box
        return (b[1] - b[0], b[3] - b[2], b[5] - b[4])


class Profile:
    def __init__(self, pts):
        self.p = np.array([(x * M, yb * M, yt * M, hw * M) for x, yb, yt, hw in pts], float)

    def at(self, x):
        x = np.asarray(x, float)
        return (np.interp(x, self.p[:, 0], self.p[:, 1]), np.interp(x, self.p[:, 0], self.p[:, 2]), np.interp(x, self.p[:, 0], self.p[:, 3]))


# (bottom, top as fractions of the depth, half-width factor, split in left and right halves). Five tiers so the cross section
# reads round: a narrow keel, the lower flank bevel, the full-width middle, the shoulder bevel and the narrow back; each
# bevel is a narrow strip, so no tier stands out of the next as a ledge (the fauna defect checklist, item 1).
TIERS = ((0.0, 0.16, 0.56, False), (0.1, 0.36, 0.86, False), (0.28, 0.76, 1.0, True), (0.68, 0.92, 0.85, True),
         (0.86, 1.0, 0.56, True))
TOP = len(TIERS) - 1


def pivot_of(x, L):
    f = x / L
    for name, a, b in PIVOTS:
        if a <= f < b:
            return name
    return "fluke"


def body(E, S, prof, L):
    """The spindle: sections between the profile's control points. Per section the five TIERS: the keel and the lower bevel one
    box each, the middle, the shoulder bevel and the back each split in a left and a right half; every box is pitched to follow its own line of the side profile, and the halves are also
    yawed to follow the width, so the outline is smooth from the side and from above (one box per tier stair-steps from
    above). The halves overlap across the middle; the right back half sits 0.06 lower so the overlapping tops never z-fight."""
    xs = [p[0] * M for p in S["pts"]]
    if S.get("secs"):
        xs = [xs[i] for i in S["secs"]]
    head_end = 0.24 * L
    rows = []  # per section, per tier: (front end bottom/top y, back end bottom/top y, front half width, back half width)
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        yba, yta, hwa = (float(v) for v in prof.at(xa))
        ybb, ytb, hwb = (float(v) for v in prof.at(xb))
        row = []
        for k, (f0, f1, wf, _) in enumerate(TIERS):
            if k > 2 and (xa + xb) / 2 < head_end:  # the head's top is broad and flat
                wf = min(1.0, wf * S.get("head_back", 0.64) / 0.64)
            ha, hb = yta - yba, ytb - ybb
            row.append((yba + f0 * ha, yba + f1 * ha, ybb + f0 * hb, ybb + f1 * hb, wf * hwa, wf * hwb))
        rows.append((xa, xb, row))
    n = len(rows)
    for i, (xa, xb, row) in enumerate(rows):
        piv = pivot_of((xa + xb) / 2, L)
        for k, (a0, a1, b0, b1, wa, wb) in enumerate(row):
            ca, cb = (a0 + a1) / 2, (b0 + b1) / 2
            th = ((a1 - a0) + (b1 - b0)) / 2
            theta = math.atan2(cb - ca, xb - xa)
            dth = 0.0
            for j in (i - 1, i + 1):
                if 0 <= j < n:
                    xa2, xb2, r2 = rows[j]
                    c2a, c2b = (r2[k][0] + r2[k][1]) / 2, (r2[k][2] + r2[k][3]) / 2
                    dth = max(dth, abs(math.atan2(c2b - c2a, xb2 - xa2) - theta))
            dph = 0.0
            for j in (i - 1, i + 1):
                if 0 <= j < n and k > 0:
                    xa2, xb2, r2 = rows[j]
                    dph = max(dph, abs(math.atan2(r2[k][5] - r2[k][4], xb2 - xa2) - math.atan2(row[k][5] - row[k][4], xb - xa)))
            ext = 0.35 + 0.5 * th * math.tan(min(dth, 0.6)) + max(row[k][4], row[k][5]) * math.tan(min(dph, 0.6))
            xm, cm = (xa + xb) / 2, (ca + cb) / 2
            ext_a = ext if i > 0 else 0.0
            ext_b = ext if i < n - 1 else 0.0
            wm = (wa + wb) / 2
            faces = set(FACES)
            # a tier's top is hidden when the tier above is at least as wide, its bottom when the tier below is
            if k < TOP and TIERS[k + 1][2] >= TIERS[k][2]:
                faces.discard("up")
            if k > 0 and TIERS[k - 1][2] >= TIERS[k][2]:
                faces.discard("down")
            for j, face, mine in ((i - 1, "west", (a0, a1, wa)), (i + 1, "east", (b0, b1, wb))):
                if 0 <= j < n:
                    o = rows[j][2][k]
                    other = (o[2], o[3], o[5]) if j < i else (o[0], o[1], o[4])
                    if not (mine[0] < other[0] - 0.6 or mine[1] > other[1] + 0.6 or mine[2] > other[2] + 0.6):
                        faces.discard(face)
            fl = [f for f in FACES if f in faces]
            tag = "abcde"[k]
            if not TIERS[k][3]:
                length = (xb - xa) / math.cos(theta)
                box = (xm - length / 2 - ext_a, xm + length / 2 + ext_b, cm - th / 2, cm + th / 2, -wm, wm)
                E.append(El(f"b{i:02d}{tag}", piv, box, (xm, cm, 0.0), "body", fl, rot=(0, 0, math.degrees(theta))))
                E[-1].tier = k
                continue
            phi = math.atan2(wb - wa, xb - xa)          # the outer edge's angle seen from above (+: widening toward the tail)
            length = (xb - xa) / (math.cos(theta) * math.cos(phi))
            wo = wm / math.cos(phi)                     # the outer edge passes through the mean half width
            dz = abs(math.sin(phi)) * length / 2 + 0.6  # the inner edge crosses the middle by enough that the yaw opens no gap
            for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
                drop = 0.06 if (k == TOP and side == RIGHT) else 0.0
                box = (xm - length / 2 - ext_a, xm + length / 2 + ext_b, cm - th / 2, cm + th / 2 - drop, -dz, wo)
                ff = [f for f in fl if f != "north"]    # the inner face (z0 side before mirroring) is inside the other half
                if side == RIGHT:
                    box = mirror(box)
                    ff = [f for f in fl if f != "south"]
                E.append(El(f"b{i:02d}{tag}{sfx}", piv, box, (xm, cm, 0.0), "body", ff,
                            rot=(0, -math.degrees(phi) * side, math.degrees(theta))))
                E[-1].tier = k


def mirror(box):
    return (box[0], box[1], box[2], box[3], -box[5], -box[4])


def pectorals(E, S, L):
    p = S["pec"]
    prof = S["_prof"]
    x = p["x"] * M
    yb, yt, hw = prof.at(x)
    y = p["y"] * M
    zr = float(np.interp(y, [yb, (yb + yt) / 2], [hw * 0.55, hw])) * 0.92
    length, (c0, c1), t, segs = p["len"] * M, (p["chord"][0] * M, p["chord"][1] * M), p["thick"] * M, p["segs"]
    S["_pec"] = dict(x=x, zr=zr, len=length, c0=c0, c1=c1, sweep=math.radians(p["sweep"]), droop=math.radians(p["droop"]))
    for side in (LEFT, RIGHT):
        sfx = "L" if side > 0 else "R"
        parent = "front"
        z = zr
        for k in range(segs):
            fa, fb = k / segs, (k + 1) / segs
            ca = c0 + (c1 - c0) * (fa + fb) / 2
            if p.get("paddle"):  # orca: a broad rounded paddle, widest a third of the way out
                ca = (c0 * (1 - 0.25 * fb)) if k == 0 else c1
            za, zb = zr + length * fa - (0.4 if k else 0.0), zr + length * fb
            tt = t * (1 - 0.35 * (fa + fb) / 2)
            # the leading edge stays straight (front), the chord narrows toward the tip
            box = (x - c0 * 0.35, x - c0 * 0.35 + ca, y - tt / 2, y + tt / 2, za, zb)
            org = (x, y, za)
            name = f"pec{k}{sfx}"
            if k == 0:
                rot = (p["droop"] * side, p["sweep"] * side, 0.0)
            else:
                rot = (6.0 * side, (8.0 if S["sp"].startswith("hump") else 4.0) * side, 0.0)
            if side < 0:
                box, org = mirror(box), (org[0], org[1], -org[2])
            E.append(El(name, parent, box, org, "pec", rot=rot))
            nk = p.get("knobs", (0,) * segs)[k]
            ks = p.get("knob", 0.0) * M
            for j in range(nk):   # the humpback's scalloped leading edge: tubercles standing out in front of it
                zc = za + (zb - za) * (j + 0.5) / nk + (0.3 if k else 0.0)
                kb = (x - c0 * 0.35 - ks * 0.45, x - c0 * 0.35 + ks * 0.6, y - tt * 0.55, y + tt * 0.55, zc - ks / 2, zc + ks / 2)
                if side < 0:
                    kb = mirror(kb)
                E.append(El(f"pk{k}{j}{sfx}", name, kb, None, "pecknob"))
            parent = name


def dorsal(E, S, L):
    prof = S["_prof"]
    if "hump" in S:
        h = S["hump"]
        x0, x1 = h["x0"] * M, h["x1"] * M
        yt = float(np.mean(prof.at(np.linspace(x0, x1, 5))[1]))
        E.append(El("hump", pivot_of((x0 + x1) / 2, L), (x0, x1, yt - 1.2, yt + h["h"] * M, -h["w"] * M / 2, h["w"] * M / 2), part="dorsal",
                    rot=(0, 0, -2.0)))
        if "top" in h:   # the humpback's hump: a broad low swell, then a narrower step under the small fin
            t = h["top"]
            ya = yt + h["h"] * M
            E.append(El("hump2", pivot_of((t["x0"] + t["x1"]) * M / 2, L), (t["x0"] * M, t["x1"] * M, ya - 1.0, ya + t["h"] * M,
                        -t["w"] * M / 2, t["w"] * M / 2), part="dorsal", rot=(0, 0, -2.0)))
    if "knuckles" in S:
        k = S["knuckles"]
        n = k["n"]
        for i in range(n):
            xc = (k["x0"] + (k["x1"] - k["x0"]) * i / (n - 1)) * M
            # round 5 (run 49602: still "castle battlements"): one texel (half a voxel) above the back and one sunk in it, so
            # the side shows a light top texel over a dark bottom texel; 6 on the adult, 4 on the calf, evenly spaced from
            # the hump to the flukes (the literature gives 6-12 knuckles on the dorsal ridge of the tail stock: Jones and
            # Swartz 2009, Encyclopedia of Marine Mammals; the reference photos don't resolve them; low end of the range so
            # they read as a soft row, not a crenellation)
            hh = 0.5
            f = i / (n - 1)
            ln = k["len"][0] + (k["len"][1] - k["len"][0]) * f
            kw = k["wv"][0] + (k["wv"][1] - k["wv"][0]) * f
            yt = float(prof.at(xc)[1])
            slope = (float(prof.at(xc + 4)[1]) - float(prof.at(xc - 4)[1])) / 8
            E.append(El(f"knuckle{i}", pivot_of(xc, L), (xc - ln / 2, xc + ln / 2, yt - 0.5, yt + hh, -kw / 2, kw / 2),
                        part="dorsal", rot=(0, 0, math.degrees(math.atan(slope)))))
    if "dorsal" in S:
        dorsal_fin(E, S, L)


def planform(E, prefix, piv, x0, y0, H, le, te, thick, plane="y", side=LEFT, part="fin"):
    """A flat fin from a planform: leading edge le(h) and trailing edge te(h) (x offsets from x0 at distance h out from the
    root, 0..H). Per tier a front box laid along the leading edge and a rear box along the trailing edge (each turned to its
    edge, so both edges are straight lines, not steps), the tiers halving in width toward the tip, and a small cap along the
    centre line. plane "y": the fin stands up from y0 (dorsal fin); plane "z": it reaches out sideways at height y0 (a fluke
    lobe; side picks left or right)."""
    fr = [0.0, 0.5, 0.75, 0.9, 1.0] if H >= 12 else [0.0, 0.6, 1.0]
    n = len(fr) - 1
    out = []
    for k in range(n):
        h0, h1 = fr[k] * H, fr[k + 1] * H
        tt = thick * (1 - 0.55 * fr[k])
        lo = 0.8 if k == 0 else 0.4
        pieces = []
        if k == n - 1:  # the cap, along the centre line up to the tip
            xa = x0 + (le(h0) + te(h0)) / 2
            g = math.atan2((le(H) + te(H)) / 2 - (le(h0) + te(h0)) / 2, h1 - h0)
            w = max(1.0, (te(h0) - le(h0)) * math.cos(g))   # as wide as the chord, no wider (run 39522: a pillar tip)
            pieces.append(("c", xa - w / 2, xa + w / 2, h1 - h0, g, xa, tt / 2))
        else:
            w0, w1 = te(h0) - le(h0), te(h1) - le(h1)
            c = max(w1, w0 / 2 + 0.4)
            a = math.atan2(le(h1) - le(h0), h1 - h0)
            ox = x0 + le(h0)
            pieces.append(("f", ox, ox + c * math.cos(a), h1 - h0, a, ox, tt / 2))
            b = math.atan2(te(h1) - te(h0), h1 - h0)
            ox = x0 + te(h0)
            pieces.append(("r", ox - c * math.cos(b), ox, h1 - h0, b, ox, tt * 0.48))
        for tag, bx0, bx1, dh, ang, ox, ht in pieces:
            ln = dh / math.cos(ang) + (0.15 if tag != "c" else 0.0)
            name = f"{prefix}{k}{tag}"
            if plane == "y":
                box = (bx0, bx1, y0 + h0 - lo, y0 + h0 + ln, -ht, ht)
                E.append(El(name, piv, box, (ox, y0 + h0, 0.0), part, rot=(0, 0, -math.degrees(ang))))
            else:
                box = (bx0, bx1, y0 - ht, y0 + ht, h0 - lo, h0 + ln)
                org = (ox, y0, h0)
                if side < 0:
                    box, org = mirror(box), (org[0], org[1], -org[2])
                E.append(El(name, piv, box, org, part, rot=(0, math.degrees(ang) * side, 0)))
            out.append(name)
    return out


def flukes(E, S, L):
    """The flukes: a root block across the end of the tail stock and a lobe a side from the planform: the leading edge swept
    back to a pointed tip behind the notch, the trailing edge from the notch out to the tip, a little convex."""
    f = S["fluke"]
    x0, chord, span, t = f["x0"] * M, f["chord"] * M, f["span"] * M / 2, f["thick"] * M
    prof = S["_prof"]
    yb, yt, hw = (float(v) for v in prof.at(x0))
    yc = (yb + yt) / 2
    root_w = max(hw * 1.15, span * 0.12)
    E.append(El("flukeRoot", "fluke", (x0 - 1.0, x0 + chord * 0.5, yc - t / 2, yc + t / 2, -root_w, root_w), part="fluke"))
    tipx = chord * f.get("tip", 1.1)
    notch = chord * 0.84
    le = lambda h: tipx * (h / span) ** 1.15
    te = lambda h: notch + (tipx - notch) * (h / span) + chord * f.get("belly", 0.28) * math.sin(math.pi * h / span) * (1 - h / span) ** 0.3
    for side in (LEFT, RIGHT):
        planform(E, "fluke" + ("L" if side > 0 else "R"), "fluke", x0, yc, span, le, te, t, plane="z", side=side, part="fluke")


FIN_SHAPES = {   # leading and trailing edge x (fractions of the base chord) at height fraction s
    "straight": (lambda s: 0.70 * s, lambda s: 1.0 - 0.30 * s),
    "falcate": (lambda s: 1.12 * s ** 1.35, lambda s: 1.0 - 0.62 * s + 0.74 * s * s),
    "hump": (lambda s: 0.80 * s ** 0.9, lambda s: 1.0 - 0.16 * s ** 1.4),
    # the humpback's hump and small fin as one ridge: a long gentle rise in front, the stubby fin on its rear, a steep back
    "ridge": (lambda s: 0.84 * s ** 0.5, lambda s: 1.0 - 0.06 * s ** 2),
}
CHAIN = {"falcate", "ridge"}   # built as a chain of boxes along the centre line (chain_fin), not as front and rear edge boxes


def chain_fin(E, prefix, piv, x0, y0, H, le, te, thick, n, part="dorsal"):
    """A fin standing up from y0 as `n` boxes stacked along its centre line, each as wide as the chord at its middle and
    leaning with the centre line (a curved fin stays one piece: round 1's female fin split into a fork near the tip, the front
    and rear edge boxes of the two-box planform diverging where the edges curve). thick: (base, tip) full thickness."""
    fr = [1 - (1 - k / n) ** 1.25 for k in range(n + 1)]   # finer tiers toward the tip, where the curve is tightest
    fr = [round(f * H) / H if H >= n else f for f in fr]      # whole voxels where the fin is tall enough
    t0, t1 = thick
    for k in range(n):
        h0, h1 = fr[k] * H, fr[k + 1] * H
        if h1 - h0 < 0.5:
            continue
        hm = (h0 + h1) / 2
        # upright boxes, each from the leading to the trailing edge at its middle height: a clean one-voxel staircase on both
        # edges (leaning boxes poked their corners out of both edges like a saw)
        xa, xb = le(hm), te(hm)
        if xb - xa < 1.2:
            xa, xb = (xa + xb) / 2 - 0.6, (xa + xb) / 2 + 0.6
        ht = max(0.5, (t0 + (t1 - t0) * hm / H) / 2)
        lo = 0.8 if k == 0 else 0.0
        box = (x0 + xa, x0 + xb, y0 + h0 - lo, y0 + h1, -ht, ht)
        E.append(El(f"{prefix}{k}", piv, box, None, part))


def le_fin(E, prefix, piv, x0, y0, H, le, te, thick, fr, part="dorsal"):
    """A curved (falcate) fin in a few big pieces: per tier one box laid along the leading edge (its front face on the edge,
    so the leading edge is a few straight runs, not a stair) and as wide as the chord at the tier's middle; the last tier is
    the swept-back tip. Round 2's one-voxel upright staircase read as a coarse stair in game (run 39522)."""
    t0, t1 = thick
    # split any tier (but the tip) whose edges move further than its narrowest chord: there the edge boxes and the core leave
    # a gap at the tier's foot (run 22021's bull fin: a see-through sliver under the tip)
    def ok(f0, f1):
        a0, a1 = f0 * H, f1 * H
        w = max(1.2, min(te(a0) - le(a0), te(a1) - le(a1)))
        return max(abs(le(a1) - le(a0)), abs(te(a1) - te(a0))) <= w * 0.95 or a1 - a0 < 1.0
    body = list(fr[:-1])
    i = 0
    while i < len(body) - 1:
        if not ok(body[i], body[i + 1]):
            body.insert(i + 1, (body[i] + body[i + 1]) / 2)
            continue
        i += 1
    fr = body + [fr[-1]]
    n = len(fr) - 1
    for k in range(n):
        h0, h1 = fr[k] * H, fr[k + 1] * H
        hm = (h0 + h1) / 2
        ht = max(0.5, (t0 + (t1 - t0) * hm / H) / 2) if k < n - 1 else 0.5
        lo = 0.8 if k == 0 else 0.6
        cmin = min(te(h0) - le(h0), te(h1) - le(h1), te(hm) - le(hm))
        # front box on the leading edge; below the tip also a rear box on the trailing edge. Each is as wide as the tier's
        # narrowest chord, so neither passes the other edge (the round 1 fork) and together they fill the tier.
        edges = [("f", le, 1)] + ([("r", te, -1)] if k < n - 1 else [])
        xa, xb = max(le(h0), le(h1)), min(te(h0), te(h1))
        if k < n - 1 and xb - xa > 0.3:   # an upright core between the edge boxes, inside both edges over the whole tier
            E.append(El(f"{prefix}{k}m", piv, (x0 + xa, x0 + xb, y0 + h0 - lo, y0 + h1, -ht * 0.9, ht * 0.9), None, part))
        for tag, ed, sgn in edges:
            a = math.atan2(ed(h1) - ed(h0), h1 - h0)
            w = max(1.2 if k < n - 1 else 1.0, (cmin if k < n - 1 else te(hm) - le(hm)) * math.cos(a))
            ln = (h1 - h0) / math.cos(a)
            if sgn < 0 and a > 0:   # a rear box leaning back lifts its top-front corner by w sin(a), out past a steeper leading
                ln -= w * math.tan(a)   # edge (the teeth on the cow's fin): end it so that corner stays at the tier's top
            ox = x0 + ed(h0)
            bx = (ox, ox + w) if sgn > 0 else (ox - w, ox)
            # the leading-edge box starts right at its tier's foot (a box reaching below the joint along its own, steeper axis
            # poked its foot corner out ahead of the edge: the saw on the cow's fin); the core and the rear box overlap down
            le_lo = (0.8 if k == 0 else 0.1) if sgn > 0 else lo
            E.append(El(f"{prefix}{k}{tag}", piv, (bx[0], bx[1], y0 + h0 - le_lo, y0 + h0 + ln, -ht, ht), (ox, y0 + h0, 0.0), part,
                        rot=(0, 0, -math.degrees(a))))


def dorsal_fin(E, S, L):
    d = S["dorsal"]
    prof = S["_prof"]
    x0, base, H = d["x0"] * M, d["base"] * M, d["h"] * M
    hh = (S["hump"]["h"] + S["hump"].get("top", {}).get("h", 0.0)) if "hump" in S else 0.0
    ybase = float(np.min(prof.at(np.linspace(x0, x0 + base, 6))[1])) - 0.8 + hh * M * 0.75
    le_f, te_f = FIN_SHAPES[d["shape"]]
    if "fr" in d:
        th = d["thick"]
        # the tip tier is the last 2 voxels (run 22021: the bull's fin ended in a column nub)
        fr = [f for f in d["fr"][:-2] if f is not None and f < 1 - 2.5 / H] + [1 - 2.0 / H, 1.0]
        le_fin(E, "dorsal", pivot_of(x0 + base / 2, L), x0, ybase, H, lambda y: base * le_f(min(1.0, max(0.0, y / H))),
               lambda y: base * te_f(min(1.0, max(0.0, y / H))), (th[0] * M, th[1] * M), fr)
        return
    if d["shape"] in CHAIN:
        th = d["thick"]
        chain_fin(E, "dorsal", pivot_of(x0 + base / 2, L), x0, ybase, H, lambda y: base * le_f(min(1.0, max(0.0, y / H))),
                  lambda y: base * te_f(min(1.0, max(0.0, y / H))), (th[0] * M, th[1] * M), d["tiers"])
        return
    planform(E, "dorsal", pivot_of(x0 + base / 2, L), x0, ybase, H, lambda y: base * le_f(min(1.0, max(0.0, y / H))),
             lambda y: base * te_f(min(1.0, max(0.0, y / H))), d.get("thick", 0.12) * M)


def knobs(E, S, L):
    if "knobs" not in S:
        return
    k = S["knobs"]
    prof = S["_prof"]
    sz = k["size"] * M
    i = 0
    for r in range(k["rows"]):
        zf = (r - (k["rows"] - 1) / 2) * 0.42
        for j in range(k["n"]):
            xc = (k["x0"] + (k["x1"] - k["x0"]) * (j + 0.5 * (r % 2)) / k["n"]) * M
            yb, yt, hw = prof.at(xc)
            zc = zf * hw * S.get("head_back", 0.64)
            yc = float(yt) - (abs(zf) * 0.5) * sz
            E.append(El(f"knob{i}", "head", (xc - sz / 2, xc + sz / 2, yc - sz * 0.6, yc + sz * 0.55, zc - sz / 2, zc + sz / 2), part="knob"))
            i += 1
    j = S.get("jawknobs")
    if j:   # the row along each side of the lower jaw
        sz = j["size"] * M
        for side in (LEFT, RIGHT):
            for q in range(j["n"]):
                xc = (j["x0"] + (j["x1"] - j["x0"]) * q / (j["n"] - 1)) * M
                yb, yt, hw = (float(v) for v in prof.at(xc))
                yc = yb + 0.3 * (yt - yb)
                zc = hw * 0.86 * side
                E.append(El(f"jknob{q}{'L' if side > 0 else 'R'}", "head", (xc - sz / 2, xc + sz / 2, yc - sz / 2, yc + sz / 2,
                            zc - sz * 0.4, zc + sz * 0.4), part="knob"))


def spout(E, S, L):
    """The blow, hidden inside the head at rest: per column a narrow jet and a puff, raised and stretched by `blow`."""
    b = S["blow"]
    prof = S["_prof"]
    x = b["x"] * M
    yb, yt, hw = prof.at(x)
    yt = float(yt)
    w = max(1.2, 0.022 * S["L"] * M)
    cols = [(-1, -0.22 * hw), (1, 0.22 * hw)] if b["kind"] == "V" else [(0, 0.0)]
    for i, (side, z) in enumerate(cols):
        r = (side * 14.0, 0, 0)
        top = yt - 1.6
        bot = max(float(yb) + 2, top - max(4.0, 0.22 * (yt - yb)))
        E.append(El(f"spoutJet{i}", "head", (x - w, x + w, bot, top, z - w, z + w), (x, bot, z), "spout", rot=r))
        E.append(El(f"spoutPuff{i}", "head", (x - w * 1.6, x + w * 1.6, bot, top, z - w * 1.6, z + w * 1.6), (x, bot, z), "puff", rot=r))
    S["_spout"] = dict(bot=bot, top=top, yt=yt, height=b["height"] * M, x=x, zs=[z for _, z in cols], w=w)


def rig(kind):
    S = dict(SPECIES[kind])
    L = S["L"] * M
    prof = Profile(S["pts"])
    S["_prof"] = prof
    E = []
    yb, yt, _ = prof.at(0.42 * L)
    cy = float(yb + yt) / 2
    for name, a, b in PIVOTS:
        xo = (a if name not in ("head", "front") else b) * L
        if name == "root":
            xo = 0.42 * L
        yb2, yt2, _ = prof.at(min(xo, 0.9 * L))
        E.append(El(name, PARENT[name], (xo - 0.5, xo + 0.5, float(yb2 + yt2) / 2 - 0.5, float(yb2 + yt2) / 2 + 0.5, -0.5, 0.5), part="pivot", faces=()))
    body(E, S, prof, L)
    flukes(E, S, L)
    pectorals(E, S, L)
    dorsal(E, S, L)
    knobs(E, S, L)
    spout(E, S, L)
    # pivots in order: a parent must exist before its child in to_shape's walk (it only needs the name)
    return E, S


# ---------------------------------------------------------------------------------------------------------------- atlas

def pack(E, width):
    """Box UV nets (2(w+d) by d+h voxels) packed in rows, tallest first; faces left out get no space of their own but the net
    keeps its layout (simple, and the gaps are small)."""
    items = []
    for e in E:
        if not e.faces:
            continue
        w, h, d = e.size
        items.append((d + h, 2 * (w + d), e))
    items.sort(key=lambda t: (-t[0], -t[1]))
    # MARGIN voxels clear of the texture border (the atlas neighbour bleeds in at the mip levels: the humpback's back faces
    # sat half a voxel under the top edge in round 1) and a voxel of gutter between nets; paint() fills every texel outside
    # the nets with its nearest net colour, opaque, so neither the mip levels nor the alpha test ever see an empty texel
    x = y = MARGIN
    rowh = 0.0
    for nh, nw, e in items:
        nw, nh = math.ceil(nw + 1), math.ceil(nh + 1)
        if x + nw > width - MARGIN:
            x, y, rowh = MARGIN, y + rowh, 0.0
        w, h, d = e.size
        u0, v0 = x + 0.5, y + 0.5
        e.uv = {
            "up": [u0 + d, v0, u0 + d + w, v0 + d], "down": [u0 + d + w, v0, u0 + d + 2 * w, v0 + d],
            "west": [u0, v0 + d, u0 + d, v0 + d + h], "north": [u0 + d, v0 + d, u0 + d + w, v0 + d + h],
            "east": [u0 + d + w, v0 + d, u0 + 2 * d + w, v0 + d + h], "south": [u0 + 2 * d + w, v0 + d, u0 + 2 * d + 2 * w, v0 + d + h],
        }
        x += nw
        rowh = max(rowh, nh)
    H = int(math.ceil((y + rowh + MARGIN) / 8.0) * 8)
    return int(width), H


def check_border(E, W, H, kind):
    """Every face's UV rectangle at least BORDER_PX texels clear of the texture border (fails the build otherwise)."""
    m = BORDER_PX / PPV
    bad = [(e.name, f, uv) for e in E for f, uv in e.uv.items() if f in e.faces and
           (min(uv[0], uv[2]) < m or min(uv[1], uv[3]) < m or max(uv[0], uv[2]) > W - m or max(uv[1], uv[3]) > H - m)]
    assert not bad, f"{kind}: {len(bad)} faces within {BORDER_PX} px of the texture border, e.g. {bad[:3]}"


def best_pack(E):
    best = None
    for w in (128, 160, 192, 224, 256, 288, 320, 384, 448, 512):
        if any(2 * (e.size[0] + e.size[2]) + 2 + 2 * MARGIN > w for e in E if e.faces):
            continue
        W, H = pack(E, w)
        score = max(W, H) * 1.0 + 0.0001 * W * H
        if best is None or score < best[0]:
            best = (score, w)
    W, H = pack(E, best[1])
    return W, H


def to_shape(E, L, W, H, texture, animations):
    dx = 8 - L / 2
    ab = {e.name: e for e in E}
    off = lambda v: (v[0] + dx, v[1], v[2] + 8)
    kids = {}
    for e in E:
        kids.setdefault(e.parent, []).append(e)

    def r(v):
        return [round(c, 4) for c in v]

    def node(e):
        o = off(e.origin)
        pf = (0, 0, 0) if e.parent is None else off((ab[e.parent].box[0], ab[e.parent].box[2], ab[e.parent].box[4]))
        fr = off((e.box[0], e.box[2], e.box[4]))
        to = off((e.box[1], e.box[3], e.box[5]))
        el = {"name": e.name, "from": r([fr[i] - pf[i] for i in range(3)]), "to": r([to[i] - pf[i] for i in range(3)]),
              "rotationOrigin": r([o[i] - pf[i] for i in range(3)])}
        if any(abs(c) > 1e-6 for c in e.rot):
            el["rotationX"], el["rotationY"], el["rotationZ"] = [round(c, 3) for c in e.rot]
        el["faces"] = {f: {"texture": "#skin", "uv": [round(c, 3) for c in e.uv[f]]} for f in e.faces}
        if e.parent is None:  # FloatUpWhenStuck looks for a "Center" attachment point
            el["attachmentpoints"] = [{"code": "Center", "posX": 0.5, "posY": 0.5, "posZ": 0.5, "rotationX": 0, "rotationY": 0, "rotationZ": 0}]
        if kids.get(e.name):
            el["children"] = [node(c) for c in kids[e.name]]
        return el

    return {"editor": {"allAngles": True, "entityTextureMode": True}, "textureWidth": W, "textureHeight": H,
            "textureSizes": {"skin": [W, H]}, "textures": {"skin": texture},
            "elements": [node(e) for e in kids[None]], "animations": animations}


# ---------------------------------------------------------------------------------------------------------------- animation

def S_(x):
    return math.sin(TAU * x)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def bump(t, a, b, c, d):
    if t <= a or t >= d:
        return 0.0
    if t < b:
        return smooth((t - a) / (b - a))
    if t <= c:
        return 1.0
    return 1 - smooth((t - c) / (d - c))


def anims(kind, S, E):
    """{code: (frames, loop, fn(t) -> {element: {rx, ry, rz, ox, oy, oz, sx, sy, sz}})}. Whales beat the flukes up and down:
    the tail pivots pitch (rotation about z) with a lag down the body, the flippers steer and roll a little."""
    sp = S["sp"]
    orca = sp.startswith("orca")
    calf = "calf" in kind
    L = S["L"] * M
    A = {}
    tailamp = 1.0 if not orca else 1.15

    def stroke(t, amp, lag=0.12):
        return {"rear": {"rz": 1.2 * amp * S_(t)}, "stock1": {"rz": 3.0 * amp * S_(t - lag)},
                "stock2": {"rz": 5.0 * amp * S_(t - 2 * lag)}, "fluke": {"rz": 9.0 * amp * S_(t - 3 * lag)},
                "front": {"rz": -0.8 * amp * S_(t + lag)}, "head": {"rz": -0.6 * amp * S_(t + 2 * lag)}}

    def pec(t, droop, roll=0.0):
        return {"pec0L": {"rx": droop + roll * S_(t)}, "pec0R": {"rx": -droop - roll * S_(t)}}

    def merge(*ds):
        out = {}
        for d in ds:
            for k, v in d.items():
                out.setdefault(k, {}).update(v)
        return out

    def hide_spout():
        return {f"spout{n}{i}": {"oy": 0.0, "sx": 1, "sy": 1, "sz": 1} for n in ("Jet", "Puff") for i in (0, 1)}

    A["idle"] = (120, True, lambda t: merge(stroke(t, 0.35 * tailamp, 0.1), pec(t, 0, 3.0), {"root": {"oy": 1.0 * S_(t), "rz": 0.6 * S_(t + 0.25)}}))
    A["swim"] = (60 if not calf else 44, True, lambda t: merge(stroke(t, 1.0 * tailamp), pec(t, -4.0, 2.0), {"root": {"oy": 1.2 * S_(t + 0.25)}}))
    A["swimfast"] = (34 if not calf else 26, True, lambda t: merge(stroke(t, 1.6 * tailamp), pec(t, -12.0, 2.0), {"root": {"oy": 1.8 * S_(t + 0.25)}}))

    sp_ = S["_spout"]

    def blow(t):
        """Surface and breathe: the head lifts, the blowholes open, the spout rises fast, hangs and drifts, the head goes down."""
        lift = bump(t, 0.0, 0.15, 0.5, 0.8)
        d = merge(stroke(t * 1.5, 0.3), {"root": {"rz": -2.5 * lift, "oy": 2.0 * lift}})
        g = bump(t, 0.10, 0.22, 0.42, 0.70)   # jet
        h = bump(t, 0.12, 0.30, 0.55, 0.85)   # puff
        span_rest = sp_["top"] - sp_["bot"]
        for i in (0, 1):
            # jet: base at the blowhole (top of the head), stretched upward to the blow height
            if g > 0:
                sy = max(1.0, g * sp_["height"] * 0.75 / span_rest)
                oy = (sp_["yt"] - 0.5 - sp_["bot"]) / sy + 0.0
                d[f"spoutJet{i}"] = {"oy": oy, "sx": 1.0 + 0.6 * g, "sy": sy, "sz": 1.0 + 0.6 * g}
            else:
                d[f"spoutJet{i}"] = {"oy": 0.0, "sx": 1, "sy": 1, "sz": 1}
            if h > 0:
                sy = max(1.0, h * sp_["height"] * 0.42 / span_rest)
                top_frac = 0.55 + 0.35 * h   # the puff rides on the upper part of the jet and drifts higher as it fades
                base = sp_["yt"] + sp_["height"] * top_frac * h * 0.75 - h * sp_["height"] * 0.2
                oy = (base - sp_["bot"]) / sy
                d[f"spoutPuff{i}"] = {"oy": oy, "sx": 1.0 + 1.6 * h, "sy": sy, "sz": 1.0 + 1.6 * h}
            else:
                d[f"spoutPuff{i}"] = {"oy": 0.0, "sx": 1, "sy": 1, "sz": 1}
        return d
    A["blow"] = (90, False, blow)

    def dive(t):
        """A sounding dive: the back arches, the head goes under, the flukes rise clear (gray and humpback show the flukes)."""
        a = bump(t, 0.0, 0.35, 0.62, 1.0)
        arch = 1.0 if not orca else 0.5
        return merge(hide_spout(), {"root": {"rz": 18 * a * arch, "oy": -0.08 * L * a}, "front": {"rz": 8 * a * arch},
                                    "rear": {"rz": 6 * a * arch}, "stock1": {"rz": 10 * a * arch}, "stock2": {"rz": 14 * a * arch},
                                    "fluke": {"rz": 18 * a * arch - 8 * bump(t, 0.3, 0.45, 0.5, 0.7)}}, pec(t, 10 * a))
    A["dive"] = (110, False, dive)

    def breach(t):
        """Breach (humpback, orca): up out of the water nose first, twisting, and back down on the side; the model rises, the
        entity does not move."""
        up = bump(t, 0.05, 0.38, 0.40, 0.78)
        pitch = -62 * bump(t, 0.0, 0.32, 0.38, 0.62) + 18 * bump(t, 0.55, 0.70, 0.78, 0.95)
        roll = 70 * bump(t, 0.25, 0.55, 0.7, 1.0)
        rise = (0.55 if not orca else 0.6) * L * up
        return merge(hide_spout(), stroke(t * 3, 1.4 * (1 - smooth((t - 0.3) / 0.2))),
                     {"root": {"rz": pitch, "rx": roll, "oy": rise}}, pec(t, -40 * up, 6.0))
    if sp.startswith("hump") or orca:
        A["breach"] = (96 if not calf else 70, False, breach)

    def spyhop(t):
        """Spyhop (gray whale, orca): the head straight up out of the water, a slow look round, back down."""
        a = bump(t, 0.0, 0.3, 0.75, 1.0)
        return merge(hide_spout(), {"root": {"rz": -70 * a, "oy": 0.32 * L * a, "ry": 25 * S_(t) * a}, "stock1": {"rz": 6 * a},
                                    "fluke": {"rz": 4 * a * S_(t * 2)}}, pec(t, -20 * a))
    if sp.startswith("gray") or orca:
        A["spyhop"] = (120, False, spyhop)

    def pecslap(t):
        """Flipper slap (humpback): rolled on the side, one long flipper up and down on the water."""
        a = bump(t, 0.0, 0.2, 0.8, 1.0)
        s = math.sin(TAU * t * 3)
        return merge(hide_spout(), {"root": {"rx": -80 * a}, "pec0L": {"rx": -70 * a + 30 * a * s}, "pec0R": {"rx": -10 * a}})
    if sp.startswith("hump"):
        A["pecslap"] = (100, False, pecslap)

    def attack(t):
        """Orca strike on a seal or sea lion: a hard tail stroke drives a lunge, the head snaps down and up, a half roll."""
        a = bump(t, 0.0, 0.25, 0.55, 1.0)
        snap = bump(t, 0.3, 0.45, 0.55, 0.8)
        return merge(stroke(t * 2, 1.8 * a), {"root": {"rx": 25 * a, "oy": 0.6 * a}, "head": {"rz": 10 * snap},
                                             "front": {"rz": 5 * snap}}, pec(t, -10 * a))
    if orca:
        A["attack"] = (30, False, attack)

    A["hurt"] = (16, False, lambda t: merge(stroke(t, 2.0 * bump(t, 0, 0.2, 0.4, 1.0)), {"root": {"rx": 8 * bump(t, 0, 0.25, 0.4, 1.0)}}))
    A["die"] = (40, False, lambda t: merge(hide_spout(), {"root": {"rx": 175 * smooth(t), "oy": 0}, "fluke": {"rz": -6 * smooth(t)},
                                                          "pec0L": {"rx": -30 * smooth(t)}, "pec0R": {"rx": 30 * smooth(t)}}))
    return A


def keyframes(frames, loop, fn, present):
    k = max(8, min(frames // 3, 16)) if loop else max(6, min(frames // 4, 24))
    out, seen = [], set()
    for i in range(k):
        t = i / k if loop else i / (k - 1)
        f = int(round(i * frames / k)) if loop else int(round(i * (frames - 1) / (k - 1)))
        if f in seen:
            continue
        seen.add(f)
        els = {}
        for name, p in fn(t).items():
            if name not in present:
                continue
            if name == "root" and any(c in p for c in ("ox", "oy", "oz")):
                # an offset is applied inside the element's rotation (T(origin) R S T(from - origin + offset)): turn the wanted
                # world offset into the root's rotated frame, so a breach rises straight up however the body is pitched
                R = rot_m(p.get("rx", 0.0), p.get("ry", 0.0), p.get("rz", 0.0))
                loc = R.T @ np.array([p.get("ox", 0.0), p.get("oy", 0.0), p.get("oz", 0.0)])
                p = dict(p, ox=float(loc[0]), oy=float(loc[1]), oz=float(loc[2]))
            e = {"rotationX": round(p.get("rx", 0.0), 2), "rotationY": round(p.get("ry", 0.0), 2), "rotationZ": round(p.get("rz", 0.0), 2)}
            if any(c in p for c in ("ox", "oy", "oz")):
                e["offsetX"], e["offsetY"], e["offsetZ"] = round(p.get("ox", 0.0), 3), round(p.get("oy", 0.0), 3), round(p.get("oz", 0.0), 3)
            if any(c in p for c in ("sx", "sy", "sz")):
                e["stretchX"], e["stretchY"], e["stretchZ"] = round(p.get("sx", 1.0), 4), round(p.get("sy", 1.0), 4), round(p.get("sz", 1.0), 4)
            els[name] = e
        out.append({"frame": f, "elements": els})
    return out


NAMES = {"idle": "Idle", "swim": "Swim", "swimfast": "Swim fast", "blow": "Blow", "dive": "Dive", "breach": "Breach",
         "spyhop": "Spyhop", "pecslap": "Flipper slap", "attack": "Attack", "hurt": "Hurt", "die": "Die"}


def animations_json(kind, S, E):
    present = {e.name for e in E}
    out = []
    for code, (frames, loop, fn) in anims(kind, S, E).items():
        out.append({"name": NAMES[code], "code": code, "quantityframes": frames,
                    "onActivityStopped": "PlayTillEnd" if code in ("die", "hurt", "blow", "dive", "breach", "spyhop", "pecslap") else "EaseOut",
                    "onAnimationEnd": "Repeat" if loop else ("Hold" if code == "die" else "EaseOut"),
                    "keyframes": keyframes(frames, loop, fn, present)})
    return out


# ---------------------------------------------------------------------------------------------------------------- textures

def srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def vnoise(P, freq, seed):
    q = P * np.asarray(freq, float)
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)

    def h(ix, iy, iz):
        n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        n ^= n >> 16
        return (n & 0xFFFF) / 65535.0

    c = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                c = c + w * h(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
    return c


def fbm(P, f, seed, oct=3):
    s, a, tot = 0, 1.0, 0
    for o in range(oct):
        s = s + a * vnoise(P, f * (2 ** o), seed + o * 31)
        tot += a
        a *= 0.5
    return s / tot


def rot_m(rx, ry, rz):
    def X(d):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

    def Y(d):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

    def Z(d):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return X(rx) @ Y(ry) @ Z(rz)


def world_frames(E):
    """Rest-pose transform of each element (the game's: T(origin) R T(from - origin), child in the parent's frame), in absolute
    model voxels: (R 3x3, t 3) mapping a point of the element's own box (absolute coords as built) to the world."""
    ab = {e.name: e for e in E}
    memo = {}

    def T(name):
        if name in memo:
            return memo[name]
        e = ab[name]
        R = rot_m(*e.rot)
        o = np.array(e.origin)
        # local: p -> o + R (p - o), then the parent's transform (parent offsets are in the same absolute frame since parents
        # are built as if unrotated)
        if e.parent is None:
            res = (R, o - R @ o)
        else:
            Rp, tp = T(e.parent)
            res = (Rp @ R, Rp @ (o - R @ o) + tp)
        memo[name] = res
        return res
    return T


def face_texels(e, face, T):
    """World points (h, w, 3) and the normal of the texel centres of one face, and its pixel rectangle in the PNG."""
    u1, v1, u2, v2 = e.uv[face]
    x0, x1 = int(round(u1 * PPV)), int(round(u2 * PPV))
    y0, y1 = int(round(v1 * PPV)), int(round(v2 * PPV))
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    c = FACE_DEF[face]
    org = np.array([e.box[0], e.box[2], e.box[4]])
    size = np.array(e.size)
    BL, BR, TR, TL = [org + np.array(p) * size for p in c]
    s = (np.arange(w) + 0.5) / w
    t = (np.arange(h) + 0.5) / h
    S2, T2 = np.meshgrid(s, t)
    P = TL[None, None, :] + (TR - TL)[None, None, :] * S2[..., None] + (BL - TL)[None, None, :] * T2[..., None]
    R, tt = T(e.name)
    Pw = P @ R.T + tt
    n = R @ np.array(NORMAL[face], float)
    return Pw, n, (x0, y0, w, h)


def bayer(h, w):
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16.0 + 1 / 32.0
    return np.tile(b, (h // 4 + 1, w // 4 + 1))[:h, :w]


def dmix(a, b, m, dither=None):
    """Mix colour a -> b by mask m (0..1) with a crisp edge: each texel is a or b, and only the texels on the a side that touch
    a b texel get the one mid tone (run 39522: the old ordered dither read as a checkerboard band; pronghorn's rule is one
    dark, one light, at most one mid texel)."""
    hard = np.clip(m, 0, 1) > 0.5
    nb = np.zeros_like(hard)
    nb[1:] |= hard[:-1]
    nb[:-1] |= hard[1:]
    nb[:, 1:] |= hard[:, :-1]
    nb[:, :-1] |= hard[:, 1:]
    k = np.where(hard, 1.0, np.where(nb, 0.5, 0.0))
    return a * (1 - k[..., None]) + b * k[..., None]


PAL = {
    "gray": dict(back="#4b4f55", side="#565a60", belly="#606368", pale="#a5a8a8", barn="#c6c5bc", lice="#978065", scar="#8f9395", dark="#2a2c30"),
    "graycalf": dict(back="#46494d", side="#505458", belly="#5d6164", pale="#7c8083", barn="#b8b4aa", lice="#8f7656", scar="#73777a", dark="#2a2c2f"),
    "hump": dict(back="#35383b", side="#3e4043", belly="#55585b", white="#c4c5c1", groove="#585c61", barn="#cfcbc0", dark="#1c1e21"),
    "humpcalf": dict(back="#43464a", side="#4c4f53", belly="#5f6265", white="#b9bbb8", groove="#6a6e73", barn="#c2beb3", dark="#2a2d31"),
    "orca": dict(black="#1f2124", sheen="#33373c", white="#dcdbd4", saddle="#6f7377", dark="#141518"),
    "orcacalf": dict(black="#26282b", sheen="#383c41", white="#d6b896", saddle="#6e7175", dark="#17181a"),
}


def body_coords(P, S):
    prof = S["_prof"]
    L = S["L"] * M
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    yb, yt, hw = prof.at(np.clip(x, 0, prof.p[-1, 0]))
    v = np.clip((y - yb) / np.maximum(yt - yb, 1e-3), -0.2, 1.3)
    u = x / L
    zs = z / np.maximum(hw, 1e-3)
    return u, v, zs, yb, yt, hw


def paint_gray(P, n, part, S, rng, pal):
    u, v, zs, yb, yt, hw = body_coords(P, S)
    L = S["L"] * M
    calf = S["sp"] == "graycalf"
    c = {k: srgb(x) for k, x in pal.items()}
    base = c["belly"][None, None] * (1 - smooth_arr(v, 0.1, 0.9)[..., None]) + c["back"][None, None] * smooth_arr(v, 0.1, 0.9)[..., None]
    base = base * 0.5 + c["side"][None, None] * 0.5
    seed = 7 if not calf else 9
    sc = 16.0 / M * (S["L"] / 13.5) ** 0.3  # pattern scale: about the same in metres on adult and calf, a little smaller on the calf
    big = fbm(P, 1 / (22 * sc * M / 16), seed)
    mid = fbm(P, 1 / (7 * sc * M / 16), seed + 5)
    fine = vnoise(P, 1 / 2.2, seed + 9)
    val = 1 + 0.16 * (big - 0.5) + 0.10 * (mid - 0.5) + 0.06 * (fine - 0.5)
    col = base * val[..., None]
    d = bayer(*u.shape)
    pale = c["pale"][None, None] * (0.92 + 0.16 * mid[..., None])
    # round 3 (run 39522: "an even salt-and-pepper speckle, like camouflage noise"): a clean slate ground with fewer, larger
    # pale blotches (3-6 texels) and soft scar patches, crisp edged; barnacle clusters with orange whale lice on the head
    # and the front of the back only. Weight: heaviest on the head and the front half of the back, sparse low on the flanks.
    wgt = np.clip(1.2 - 1.2 * u, 0.3, 1.0) * np.clip(0.2 + v, 0.25, 1.0)
    # big soft scar patches (whole-face scale), a few per side
    col = col * grade(v)[..., None]
    pm = fbm(P, 1 / (12 * sc), seed + 21) * (0.6 + 0.4 * wgt)
    # the big pale zones fade out softly over a few texels (review 5: soft fades between colour zones)
    patch = smooth_arr(pm, 0.56 if not calf else 0.64, 0.66 if not calf else 0.74)
    col = col * (1 - 0.9 * patch[..., None]) + (col * 0.6 + pale * 0.4) * 0.9 * patch[..., None]
    # blotches: cells of 4 voxels, one pale blob in the denser ones
    bl = vnoise(P, 1 / 3.6, seed + 31)
    blot = bl > (0.86 - 0.12 * wgt + (0.04 if calf else 0.0))
    col = np.where(blot[..., None], col * 0.35 + pale * 0.65, col)
    if not calf:
        # barnacle clusters (Cryptolepas): a few tight off-white crusts with orange lice (Cyamus) round their edges
        zone = np.clip(1.0 - 2.4 * np.clip(u - 0.2, 0, 1), 0, 1) * (v > 0.45)
        cm = fbm(P, 1 / (10 * sc), seed + 43) * zone
        cl = vnoise(P, 1 / 1.4, seed + 41)
        inc = cm > 0.5
        barn = inc & (cl > 0.6)
        rim = inc & (cl > 0.5) & ~barn
        col = np.where(barn[..., None], c["barn"][None, None] * (0.88 + 0.2 * fine[..., None]), col)
        lice = rim & (vnoise(P, 1 / 0.9, seed + 47) > 0.6)
        col = np.where(lice[..., None], c["lice"][None, None], col)
    # a few long pale scratches along the body
    st = vnoise(P * np.array([0.12, 1.0, 1.0]), 1 / 1.0, seed + 51)
    scar = (st > 0.93) & (vnoise(P, 1 / 16, seed + 53) > 0.6)
    col = np.where(scar[..., None], c["scar"][None, None], col)
    col = face_marks(P, n, part, S, col, c, u, v, zs, yb, yt)
    return col


def volume(v, zs, top, belly):
    """Paint the volume (methodology review 5): darker toward the back's midline (by `top`), lighter low on the flanks and the
    belly (by `belly`), so the paint carries the roundness and the box edges don't have to."""
    mid_line = smooth_arr(v, 0.62, 1.0) * (1 - np.clip(np.abs(zs), 0, 1) ** 2)
    low = 1 - smooth_arr(v, 0.1, 0.5)
    return 1 - top * mid_line + belly * low


def grade(v, top=0.08, belly=0.12):
    """Round 5 (run 49602): the volume as one gradient over the whole body, +8 % on the back to -12 % on the belly, from the
    height fraction in the body's own profile (so every box of one cross-section gets the same value at the same height and
    no box carries its own gradient)."""
    t = np.clip(v, 0.0, 1.0)
    return 1 - belly + (top + belly) * t


def smooth_arr(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def face_marks(P, n, part, S, col, c, u, v, zs, yb, yt):
    """Mouth line, eye, blowholes and the throat creases, common to the three species (each with its own colours)."""
    L = S["L"] * M
    x = P[..., 0]
    dark = c.get("dark")
    side = np.abs(n[2]) > 0.5
    eye_x = S["eye"] * M
    if part == "body":
        # mouth line: from the snout tip back and a little up to the corner of the mouth under the eye
        mx = np.clip(x / max(eye_x, 1), 0, 1.4)
        ym = yb + (yt - yb) * (0.40 + 0.08 * mx - 0.10 * mx * mx) if not S["sp"].startswith("orca") else yb + (yt - yb) * (0.36 + 0.05 * mx)
        mline = (x < eye_x * 1.02) & (np.abs(P[..., 1] - ym) < 0.55) & side
        col = np.where(mline[..., None], dark[None, None] * 1.0, col)
        # eye: a small dark eye just above and behind the corner of the mouth
        ey = float(S["_prof"].at(eye_x)[0] + 0.42 * (S["_prof"].at(eye_x)[1] - S["_prof"].at(eye_x)[0]))
        r = max(0.8, 0.07 * M * (S["L"] / 13.5) ** 0.5) if not S["sp"].startswith("orca") else max(0.8, 0.05 * M * (S["L"] / 7.5) ** 0.5)
        de = np.hypot(x - eye_x * 1.04, P[..., 1] - ey)
        col = np.where(((de < r) & side)[..., None], c["dark"][None, None] * 0.8, col)
        hl = (np.abs(x - eye_x * 1.04 + r * 0.3) < 0.5) & (np.abs(P[..., 1] - ey - r * 0.3) < 0.5) & side
        col = np.where(hl[..., None], col * 0 + np.array([150, 150, 150.0]), col)
        # blowholes on top, two slits in a V
        bx = S["blow"]["x"] * M
        top = n[1] > 0.5
        for sgn in (1, -1):
            ang = 0.35 * sgn
            dx_, dz_ = x - bx, P[..., 2] - sgn * 0.9
            along = dx_ * math.cos(ang) + dz_ * math.sin(ang)
            across = -dx_ * math.sin(ang) + dz_ * math.cos(ang)
            sl = top & (np.abs(across) < 0.45) & (np.abs(along) < max(1.5, 0.09 * M * S["L"] / 13.5))
            col = np.where(sl[..., None], dark[None, None], col)
    return col


def paint_hump(P, n, part, S, rng, pal):
    u, v, zs, yb, yt, hw = body_coords(P, S)
    calf = S["sp"] == "humpcalf"
    c = {k: srgb(x) for k, x in pal.items()}
    seed = 13
    base = c["belly"][None, None] * (1 - smooth_arr(v, 0.0, 0.6)[..., None]) + c["back"][None, None] * smooth_arr(v, 0.0, 0.6)[..., None]
    mid = fbm(P, 1 / 8.0, seed + 3)
    fine = vnoise(P, 1 / 2.2, seed + 9)
    col = base * (1 + 0.16 * (mid - 0.5) + 0.08 * (fine - 0.5))[..., None]
    col = col * grade(v)[..., None]
    # grey scratches and old scars on the flanks and back (killer whale rake marks, barnacle sites): short pale streaks
    st = vnoise(P * np.array([0.22, 1.0, 1.0]), 1 / 0.8, seed + 51)
    scr = (st > 0.9) & (vnoise(P, 1 / 12, seed + 53) > 0.5) & (v > 0.3)
    col = np.where(scr[..., None], col * 1.45 + 10, col)
    d = bayer(*u.shape)
    L = S["L"] * M
    if part in ("body", "knob"):
        # throat and belly pleats: pale ventral grooves from the chin to the navel, dark creases between them
        under = smooth_arr(0.42 - v, 0.0, 0.18) * smooth_arr(0.52 - u, 0.0, 0.08)
        pleat = (np.sin(P[..., 2] * TAU / (0.18 * M * (S["L"] / 14) ** 0.5)) > 0.25)
        wpat = fbm(P, 1 / 15.0, seed + 17)
        whiteness = under * np.clip(0.45 + 1.6 * (wpat - 0.45), 0, 1)
        col = dmix(col, c["white"][None, None] * (0.94 + 0.1 * fine[..., None]), whiteness, d)
        col = np.where((pleat & (under > 0.2))[..., None], col * 0.72 + c["groove"][None, None] * 0.28, col)
        # white flank smudges behind the flippers, some individuals
        fl = smooth_arr(0.3 - np.abs(v - 0.25), 0, 0.1) * bump_arr(u, 0.28, 0.33, 0.45, 0.55) * (fbm(P, 1 / 9, seed + 23) > 0.66)
        col = dmix(col, c["white"][None, None] * 0.85, fl, d)
        # tubercles (round 3: the knob boxes hardly read in game): painted bumps, a pale 1-2 texel crown with a dark texel
        # behind it, in rows: three along the top of the rostrum and two along each side of the lower jaw
        sp_ = 0.4 * M * (S["L"] / 14) ** 0.6
        x = P[..., 0]
        xr = np.round(x / sp_) * sp_
        dx = x - xr
        head = (x > 0.2 * M * S["L"] / 14) & (u < 0.19)
        top = n[1] > 0.5
        zrow = np.clip(np.round(zs * 2) / 2, -0.5, 0.5)
        dz = (zs - zrow) * hw
        jaw = np.abs(n[2]) > 0.5
        vrow = np.where(v < 0.24, 0.17, 0.3)
        dy = P[..., 1] - (yb + vrow * (yt - yb))
        xo = x + (sp_ / 2) * (vrow > 0.2)          # the two jaw rows staggered
        dxj = xo - np.round(xo / sp_) * sp_
        on_top = head & top & (np.abs(dz) < 0.55)
        on_jaw = head & jaw & (v < 0.38) & (np.abs(dy) < 0.55)
        crown = (on_top & (np.abs(dx) < 0.55)) | (on_jaw & (np.abs(dxj) < 0.55))
        shade = (on_top & (np.abs(dx - 0.9) < 0.4)) | (on_jaw & (np.abs(dxj - 0.9) < 0.4))
        col = np.where(shade[..., None], c["dark"][None, None] * 1.1, col)
        col = np.where(crown[..., None], c["barn"][None, None] * 0.9, col)
        # barnacles: chin and throat, white clumps
        if not calf:
            bc = (vnoise(P, 1 / 2.6, seed + 41) > 0.76) & (fbm(P, 1 / 12, seed + 43) > 0.55) & ((u < 0.12) | ((v < 0.15) & (u < 0.3)))
            col = np.where(bc[..., None], c["barn"][None, None] * (0.9 + 0.15 * fine[..., None]), col)
    if part == "knob":
        # tubercles: a touch lighter than the head round them, most with a pale (barnacled) crown
        col = c["back"][None, None] * (1.2 + 0.15 * (n[1] > 0.5)) * (0.95 + 0.1 * fine[..., None])
        ctr = P.mean(axis=(0, 1))
        tip = (n[1] > 0.3) & (np.linalg.norm(P - ctr, axis=-1) < 0.8) & (vnoise(ctr[None, None], 1 / 1.6, seed + 61) > 0.4)
        col = np.where(tip[..., None], c["barn"][None, None] * 0.8, col)
    if part == "pecknob":
        col = c["white"][None, None] * (0.9 + 0.1 * fine[..., None])
        col = np.where((vnoise(P, 1 / 1.2, seed + 63) > 0.75)[..., None], c["back"][None, None] * 1.4, col)
    if part == "pec":
        # round 4 (run 22021: "a black-and-white checkerboard plank"): the NE Pacific flipper is mostly white, with a few large
        # dark zones: the base, a band along the trailing edge of the inner half, one blotch on the outer half; white below
        # but for the base; pale knobs on the leading edge (pecknob). Flipper coordinates: s along it (0 root, 1 tip), q across
        # the chord (0 leading edge, 1 trailing edge).
        g = S["_pec"]
        dz = np.abs(P[..., 2]) - g["zr"]
        sa = np.clip(dz / (g["len"] * math.cos(g["sweep"]) * math.cos(g["droop"])), 0, 1)
        lex = g["x"] - 0.35 * g["c0"] + np.clip(dz, 0, None) * math.tan(g["sweep"])
        q = (P[..., 0] - lex) / (g["c0"] + (g["c1"] - g["c0"]) * sa)
        under = n[1] < -0.3
        wt = c["white"][None, None] * (0.95 + 0.08 * fine[..., None])
        dk = c["back"][None, None] * (1 + 0.1 * (mid - 0.5))[..., None]
        nz = fbm(P, 1 / 6.0, seed + 71) - 0.5
        base_z = sa < (0.2 + 0.12 * nz) if not calf else sa < (0.26 + 0.12 * nz)
        band = (q > 0.58 + 0.2 * nz) & (sa < 0.58 + 0.1 * nz)
        blot = np.hypot((sa - 0.68) / 0.08, (q - 0.5) / 0.28) < 1 + 0.6 * nz
        dark = np.where(under, sa < 0.1 + 0.06 * nz, base_z | band | blot)
        col = dmix(wt, dk, dark.astype(float))
        if not calf:   # a few barnacle crusts near the tip
            bc = (vnoise(P, 1 / 2.0, seed + 73) > 0.86) & (sa > 0.75)
            col = np.where(bc[..., None], c["barn"][None, None], col)
    if part == "fluke":
        # top dark, underside white with a dark serrated trailing edge and dark blotches (each animal's own pattern)
        under = n[1] < -0.5
        wt = c["white"][None, None] * (0.95 + 0.1 * fine[..., None])
        bl = fbm(P, 1 / 7.0, seed + 81) > (0.6 if not calf else 0.5)
        uc = np.where(bl[..., None], c["back"][None, None] * 1.2, wt)
        col = np.where(under[..., None], uc, col)
        rimc = (n[0] > 0.5) | (np.abs(n[2]) > 0.5)
        col = np.where(rimc[..., None], c["back"][None, None], col)
    if part in ("fin", "dorsal"):
        col = c["back"][None, None] * (1 + 0.12 * (mid - 0.5))[..., None]
    return face_marks(P, n, part, S, col, c, u, v, zs, yb, yt) if part == "body" else col


def bump_arr(x, a, b, c_, d):
    return smooth_arr(x, a, b) * (1 - smooth_arr(x, c_, d))


def paint_orca(P, n, part, S, rng, pal):
    u, v, zs, yb, yt, hw = body_coords(P, S)
    c = {k: srgb(x) for k, x in pal.items()}
    seed = 29
    fine = vnoise(P, 1 / 2.0, seed + 9)
    mid = fbm(P, 1 / 7.0, seed + 3)
    col = c["black"][None, None] * (1 + 0.14 * (mid - 0.5) + 0.10 * (fine - 0.5))[..., None]
    if part == "body":
        col = col * volume(v, zs, 0.16, 0.14)[..., None]
    # a faint sheen on the top faces (wet skin)
    col = np.where((n[1] > 0.6)[..., None], col * 0.88 + c["sheen"][None, None] * 0.12, col)
    d = bayer(*u.shape)
    wt = c["white"][None, None] * (0.96 + 0.08 * fine[..., None])
    if part == "body":
        side = np.abs(n[2]) > 0.3
        # eye patch: an oval above and behind the eye, its rear end higher
        ex = S["eye"] * M / (S["L"] * M)
        cu, cv = ex + 0.065, 0.66
        du, dv = (u - cu) / 0.062, (v - cv - (u - cu) * 1.1) / 0.085
        patch = 1 - smooth_arr(np.hypot(du, dv), 0.85, 1.05)
        patch = patch * side
        # chin and throat, narrowing back between the flippers; the belly stripe; the flank lobe behind the dorsal fin
        throat = smooth_arr(0.30 - v, 0.0, 0.05) * bump_arr(u, 0.0, 0.03, 0.24, 0.32)
        belly = smooth_arr(0.12 - v - 0.15 * np.abs(zs) * (u < 0.55), 0.0, 0.04) * bump_arr(u, 0.2, 0.26, 0.6, 0.66)
        lobe_top = 0.18 + 0.38 * bump_arr(u, 0.50, 0.60, 0.64, 0.76)
        lobe = smooth_arr(lobe_top - v, 0.0, 0.04) * bump_arr(u, 0.48, 0.54, 0.70, 0.80)
        w = np.clip(patch + throat + belly + lobe, 0, 1)
        col = dmix(col, wt, w, d)
        # saddle: grey behind the dorsal fin over the back
        dx0 = S["dorsal"]["x0"] * M / (S["L"] * M)
        db = S["dorsal"]["base"] * M / (S["L"] * M)
        # the saddle: a soft-edged grey oval over the back just behind the fin, its edge broken by noise (no dither field)
        # round 2: wider, further down the flanks and lower in contrast (round 1 was a hard pale panel on the back's top
        # faces only, invisible at sea); the edge a soft one-texel dither, the front edge right behind the fin
        cu, ru = dx0 + db * 1.15, db * 0.8
        r = np.hypot((u - cu - 0.04 * zs * zs) / ru, np.clip(1.0 - v, 0, None) / 0.3)
        sad = 1 - smooth_arr(r + 0.3 * (mid - 0.5) + 0.1 * (fine - 0.5), 0.85, 1.05)
        col = dmix(col, c["saddle"][None, None] * (0.95 + 0.1 * fine[..., None]), sad, d)
        col = face_marks(P, n, part, S, col, c, u, v, zs, yb, yt)
    if part == "fluke":
        under = n[1] < -0.5
        rim = fbm(P, 1 / 6.0, seed + 41)
        x0 = S["fluke"]["x0"] * M
        inner = (P[..., 0] - x0) < S["fluke"]["chord"] * M * (0.55 + 0.3 * rim)
        col = np.where((under & inner)[..., None], wt, col)
    return col


def paint_spout(P, n, part, S, rng, pal):
    """Mist: white, alpha cut by noise, denser at the base of the jet."""
    sp = S["_spout"]
    h = np.clip((P[..., 1] - sp["bot"]) / max(1.0, sp["top"] - sp["bot"]), 0, 1)
    nz = vnoise(P * np.array([1, 0.6, 1]), 1 / 0.9, 97) * 0.6 + vnoise(P, 1 / 0.45, 98) * 0.4
    # distance from the column's axis (0 at the middle, 1 at a box edge): the corners thin out, so the blow reads round
    zc = min(sp["zs"], key=lambda z: 0) if len(sp["zs"]) == 1 else np.where(P[..., 2] > 0, max(sp["zs"]), min(sp["zs"]))
    hw = sp["w"] * (1.6 if part == "puff" else 1.0)
    r = np.maximum(np.abs(P[..., 0] - sp["x"]), np.abs(P[..., 2] - zc)) / hw
    r = np.hypot(np.abs(P[..., 0] - sp["x"]) / hw, np.abs(P[..., 2] - zc) / hw) / 1.2
    a = nz > (0.22 + 0.3 * h + 0.45 * np.clip(r - 0.35, 0, None) if part == "spout" else 0.3 + 0.55 * np.clip(r - 0.3, 0, None) + 0.15 * h)
    col = np.array([222, 226, 228.0])[None, None] * (0.9 + 0.12 * nz[..., None])
    return col, a


PAINTERS = {"gray": paint_gray, "graycalf": paint_gray, "hump": paint_hump, "humpcalf": paint_hump, "orca": paint_orca, "orcacalf": paint_orca}


def paint(kind, E, S, W, H):
    rng = np.random.default_rng(sum(map(ord, kind)) * 7919)
    img = np.zeros((H * PPV, W * PPV, 4), float)
    assigned = np.zeros((H * PPV, W * PPV), bool)
    T = world_frames(E)
    pal = PAL[S["sp"]]
    fn = PAINTERS[S["sp"]]
    for e in E:
        if not e.faces:
            continue
        for f in e.faces:
            Pw, nrm, (x0, y0, w, h) = face_texels(e, f, T)
            if e.part in ("spout", "puff"):
                col, a = paint_spout(Pw, nrm, e.part, S, rng, pal)
                alpha = a.astype(float) * 255
            else:
                col = fn(Pw, nrm, e.part, S, rng, pal)
                if e.name.startswith("knuckle"):   # a low hump: lit crown; on the sides a light top texel, a dark bottom one
                    if f == "up":
                        col = col * 1.12
                    elif f != "down":
                        col = col.copy()
                        col[:1] = col[:1] * 1.08
                        col[1:] = col[1:] * 0.76
                if e.tier in LEDGE and f == "up":   # exposed tier tops: thin bands the sun lights hard on a dark whale
                    col = col * LEDGE[e.tier]       # (run 39522: pale lengthwise lines), toned to the side's value
                # vanilla's hand-painted grain: almost every texel its own value
                col = col * (1 + rng.normal(0, 0.028, (h, w)))[..., None] + rng.normal(0, 2.2, (h, w))[..., None]
                alpha = np.full((h, w), 255.0)
            img[y0:y0 + h, x0:x0 + w, :3] = col
            img[y0:y0 + h, x0:x0 + w, 3] = alpha
            assigned[y0:y0 + h, x0:x0 + w] = True
    # every texel outside the faces (gutters, the slots of left-out faces, the margin) takes its nearest face texel's colour
    # and alpha: body nets are surrounded by their own opaque colour, so the mip levels never average in an empty or a
    # see-through texel (round 1's pale dotted seams were the alpha test cutting such edges); spout texels keep their alpha
    dist, (iy, ix) = distance_transform_edt(~assigned, return_indices=True)
    out = img[iy, ix]
    gut = ~assigned
    # the same per-texel grain as the faces (a smeared edge colour would be a flat fill), and empty again beyond FILL_PX,
    # which no mip level a face is still seen at ever reaches
    out[..., :3][gut] = out[..., :3][gut] * (1 + rng.normal(0, 0.028, gut.sum()))[:, None] + rng.normal(0, 2.2, gut.sum())[:, None]
    out[..., 3][gut & (dist > FILL_PX)] = 0
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------------------------------------------------------- build

def build(only=None):
    SHAPES_DIR.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    for kind in SPECIES:
        if only and kind not in only:
            continue
        E, S = rig(kind)
        W, H = best_pack(E)
        check_border(E, W, H, kind)
        anim = animations_json(kind, S, E)
        shape = to_shape(E, S["L"] * M, W, H, f"{TEX_PREFIX}/{kind}", anim)
        (SHAPES_DIR / f"{kind}.json").write_text(json.dumps(shape, indent=1), encoding="utf-8")
        img = paint(kind, E, S, W, H)
        img.save(TEX_DIR / f"{kind}.png")
        nf = sum(1 for e in E if e.faces)
        out[kind] = dict(elements=len(E), faced=nf, tex=(W * PPV, H * PPV), L=S["L"])
        print(f"{kind}: {len(E)} elements ({nf} with faces), skin {W * PPV}x{H * PPV}, {len(anim)} animations")
    return out


if __name__ == "__main__":
    # Since the rework of 2026-12-21 (whales-f3.md) the whales are built by make_whales_f3.py; this file stays as the library the
    # dolphins and make_whales_f3.py import (its build() makes the old round-5 models).
    import make_whales_f3
    make_whales_f3.build(set(sys.argv[1:]) or None)
