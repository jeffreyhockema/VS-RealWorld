"""Dall's porpoise and common bottlenose dolphin (fauna round 2): shapes, animations and skins at true size (1 block = 1 m,
16 voxels a metre, 2 texels a voxel like vanilla's animals).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_dolphins.py            # shapes/entity/animal/dolphin/*.json and the skins
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_dolphins_entity.py     # entity JSONs, creature item, lang part
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_dolphins_sheet.py      # offline sheets
    tools/.venv/Scripts/python.exe tools/assets/fauna/make_dolphins_scenario.py   # the rig scenario

Borrowed from make_whales.py by import (that file and its outputs are not touched): the box class, the net packer, the shape
writer, the keyframe writer, the noise and the texel-to-world mapping. What is different here, and why:

  * Few, large, tilted boxes (vanilla's fish: head, chest, midsection, rear), not the whales' rings of many slices. A body is four
    sections between the nodes of the measured side profile. A trunk section is a full-width middle, a narrower back laid on
    the back line and a narrower belly laid on the belly line, so the outline is made by the angles; the head is a few wedges.
  * Fins as vanilla's fish have them: a flat plane whose outline is cut in the texture (alpha), turned to lie along its leading edge,
    with one to three thin slabs inside it, thinner toward the tip, so a fin is thick at its root and leading edge and a
    single texel at its rim.
  * Side profiles are measured, not estimated: Wikimedia Commons "Dall's porpoise size.svg" (Chris huh, CC BY-SA 3.0) and
    "Bottlenose dolphin size.svg" (Kurzon, CC BY-SA 3.0), column by column (docs/reviews/graphics/dolphins-f2.md).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_whales as W  # noqa: E402
from make_whales import El, LEFT, RIGHT, bump, mirror, smooth, srgb, vnoise  # noqa: E402

M, PPV = W.M, W.PPV
SHAPES_DIR = W.CONTENT / "shapes" / "entity" / "animal" / "dolphin"
TEX_DIR = W.CONTENT / "textures" / "entity" / "animal" / "dolphin"
TEX_PREFIX = f"{W.CONTENT_DOMAIN}:entity/animal/dolphin"
SIDES = ("north", "south")
ALL = W.FACES

# ---------------------------------------------------------------------------------------------------------------- species
# Everything is a fraction of the length L (metres). nodes: (x from the snout, belly y, back y, half width), measured.
# head: (name, edge the line lies on, front point, rear point, thickness, width). Fins: outlines in fin coordinates, s from
# the root outward (0..1 of `h`), c along the body from the root's leading edge.

DALL_NODES = [(0.165, 0.030, 0.224, 0.085), (0.335, 0.004, 0.252, 0.108), (0.53, 0.000, 0.234, 0.102), (0.73, 0.010, 0.174, 0.060),
              (0.885, 0.026, 0.088, 0.020)]
DALL_HEAD = [
    ("skull", "top", (0.050, 0.184), (0.172, 0.2275), 0.130, 0.116),
    ("brow", "top", (-0.004, 0.130), (0.054, 0.1890), 0.045, 0.100),
    ("cheek", "mid", (0.075, 0.128), (0.175, 0.127), 0.100, (0.112, 0.177)),
    ("jaw", "bot", (-0.002, 0.100), (0.200, 0.020), 0.060, (0.062, 0.112)),
]
BND_NODES = [(0.165, 0.046, 0.174, 0.072), (0.345, 0.002, 0.189, 0.092), (0.56, 0.010, 0.170, 0.084), (0.74, 0.056, 0.146, 0.046),
             (0.89, 0.112, 0.147, 0.017)]
BND_HEAD = [
    ("skull", "top", (0.084, 0.1585), (0.172, 0.1765), 0.085, 0.095),
    ("melon", "top", (0.048, 0.120), (0.087, 0.1625), 0.055, 0.094),
    ("cheek", "mid", (0.090, 0.104), (0.175, 0.106), 0.074, (0.099, 0.1495)),
    ("throat", "bot", (0.062, 0.071), (0.200, 0.036), 0.050, (0.050, 0.098)),
    # one tapering slab a jaw; the lower one paler, shorter, narrower and up inside the upper one, whose lower edge is the mouth line
    ("beak", "top", (-0.012, 0.1085), (0.085, 0.1155), 0.0208, (0.034, 0.056)),
    ("chin", "bot", (-0.004, 0.0745), (0.092, 0.0670), 0.0312, (0.028, 0.050)),
]
# the bottlenose's mouth line: under the edge of the upper jaw, on over the cheek to below the eye, where it turns up
BND_GAPE = [(-0.012, 0.0855), (0.085, 0.0895), (0.104, 0.0895), (0.112, 0.0960)]

SPECIES = {
    "dallsporpoise-male": dict(sp="dall", L=2.2, nodes=DALL_NODES, head=DALL_HEAD, eye=(0.099, 0.128), mouth=((0.0, 0.106), (0.075, 0.108)),
                               dorsal=dict(x=0.350, base=0.168, h=0.112, tip=0.74, kind="triangle"),
                               flipper=dict(x=0.205, y=0.050, h=0.125, chord=0.062, sweep=38, droop=42),
                               fluke=dict(x=0.882, h=0.135, chord=0.112, tip=0.70, notch=0.90, thick=0.9), blow=0.115),
    "dallsporpoise-female": dict(sp="dall", L=1.95, nodes=[(x, yb * 1.0 + (0.004 if 0.6 < x < 0.8 else 0), yt - (0.004 if 0.6 < x < 0.8 else 0), hw * 0.98)
                                                          for x, yb, yt, hw in DALL_NODES], head=DALL_HEAD, eye=(0.099, 0.128), mouth=((0.0, 0.106), (0.075, 0.108)),
                                 dorsal=dict(x=0.362, base=0.158, h=0.100, tip=0.78, kind="triangle"),
                                 flipper=dict(x=0.205, y=0.050, h=0.125, chord=0.062, sweep=38, droop=42),
                                 fluke=dict(x=0.885, h=0.130, chord=0.108, tip=0.78, notch=0.86, thick=0.9), blow=0.115),
    "dallsporpoise-calf": dict(sp="dallcalf", L=1.0,
                               nodes=[(0.20, 0.028, 0.232, 0.100), (0.36, 0.004, 0.262, 0.118), (0.55, 0.004, 0.240, 0.106), (0.74, 0.024, 0.176, 0.066), (0.90, 0.056, 0.116, 0.031)],
                               head=[("skull", "top", (0.058, 0.189), (0.210, 0.236), 0.140, 0.156), ("brow", "top", (0.000, 0.126), (0.062, 0.1945), 0.060, 0.125),
                                     ("cheek", "mid", (0.075, 0.130), (0.215, 0.134), 0.120, (0.130, 0.206)), ("jaw", "bot", (0.004, 0.100), (0.240, 0.020), 0.090, 0.140)],
                               eye=(0.158, 0.130), mouth=((0.0, 0.110), (0.09, 0.112)),
                               dorsal=dict(x=0.375, base=0.165, h=0.085, tip=0.78, kind="triangle"),
                               flipper=dict(x=0.235, y=0.055, h=0.140, chord=0.075, sweep=38, droop=42),
                               fluke=dict(x=0.885, h=0.140, chord=0.115, tip=0.80, notch=0.80, thick=0.6), blow=0.135),
    "bottlenosedolphin-male": dict(sp="bnd", L=3.0, nodes=BND_NODES, head=BND_HEAD, eye=(0.118, 0.107), gape=BND_GAPE, mouth=((-0.012, 0.0925), (0.088, 0.097)),
                                   dorsal=dict(x=0.378, base=0.155, h=0.110, tip=0.98, kind="falcate"),
                                   flipper=dict(x=0.205, y=0.040, h=0.150, chord=0.064, sweep=40, droop=40),
                                   fluke=dict(x=0.885, h=0.130, chord=0.092, tip=1.10, notch=0.80, thick=0.9), blow=0.140, scars=True),
    "bottlenosedolphin-female": dict(sp="bnd", L=2.75, nodes=[(x, yb, yt, hw * 0.97) for x, yb, yt, hw in BND_NODES], head=BND_HEAD, eye=(0.118, 0.107), gape=BND_GAPE,
                                     mouth=((-0.012, 0.0925), (0.088, 0.097)),
                                     dorsal=dict(x=0.392, base=0.140, h=0.096, tip=1.02, kind="falcate"),
                                     flipper=dict(x=0.205, y=0.040, h=0.148, chord=0.062, sweep=40, droop=40),
                                     fluke=dict(x=0.885, h=0.126, chord=0.090, tip=1.10, notch=0.80, thick=0.9), blow=0.140),
    "bottlenosedolphin-calf": dict(sp="bndcalf", L=1.3,
                                   nodes=[(0.20, 0.036, 0.196, 0.088), (0.37, 0.004, 0.206, 0.104), (0.57, 0.012, 0.188, 0.092), (0.75, 0.056, 0.158, 0.056), (0.90, 0.104, 0.156, 0.026)],
                                   head=[("skull", "top", (0.090, 0.1765), (0.210, 0.199), 0.100, 0.120), ("melon", "top", (0.046, 0.130), (0.094, 0.1810), 0.065, 0.120),
                                         ("cheek", "mid", (0.098, 0.114), (0.215, 0.116), 0.095, (0.122, 0.181)), ("throat", "bot", (0.060, 0.076), (0.240, 0.026), 0.070, 0.120),
                                         ("beak", "top", (-0.012, 0.120), (0.085, 0.131), 0.024, (0.046, 0.074)), ("chin", "bot", (-0.004, 0.0715), (0.092, 0.068), 0.048, (0.038, 0.066))],
                                   eye=(0.143, 0.135), gape=[(-0.012, 0.1075), (0.092, 0.104), (0.098, 0.110), (0.126, 0.110)], mouth=((-0.012, 0.100), (0.095, 0.104)),
                                   dorsal=dict(x=0.385, base=0.165, h=0.095, tip=0.90, kind="falcate"),
                                   flipper=dict(x=0.240, y=0.044, h=0.150, chord=0.070, sweep=40, droop=40),
                                   fluke=dict(x=0.885, h=0.140, chord=0.105, tip=1.05, notch=0.80, thick=0.6), blow=0.165),
}
PIVOTS = {"root": 0.42, "front": 0.335, "head": 0.185, "rear": 0.53, "stock": 0.73, "fluke": 0.89}
# how high in the body each joint turns: the head and neck mostly bend down, so near the back; the tail mostly up, so near the belly (the
# side away from the joint is where the boxes gape)
PIVOT_V = {"root": 0.5, "front": 0.82, "head": 0.75, "rear": 0.22, "stock": 0.30, "fluke": 0.5}
PARENT = {"root": None, "front": "root", "head": "front", "rear": "root", "stock": "rear", "fluke": "stock"}


def q(v, lo=0.5):
    """A box size in whole texels (half voxels)."""
    return max(lo, round(v * 2) / 2)


# ---------------------------------------------------------------------------------------------------------------- geometry

class Prof:
    def __init__(self, S):
        L = S["L"] * M
        # the snout end from the head's own lines, so the paint knows the whole outline
        h = {r[0]: r for r in S["head"]}
        top = [p for n in ("beaktip", "beak", "melon", "brow", "skull") if n in h for p in h[n][2:4]]
        bot = [p for n in ("chintip", "chin", "throat", "jaw") if n in h for p in h[n][2:4]]
        x0 = S["nodes"][0][0]
        self.top = np.array([p for p in top if p[0] < x0] + [(n[0], n[2]) for n in S["nodes"]]) * L
        self.bot = np.array([p for p in bot if p[0] < x0] + [(n[0], n[1]) for n in S["nodes"]]) * L
        self.wid = np.array([(0.0, S["nodes"][0][3] * 0.4)] + [(n[0], n[3]) for n in S["nodes"]]) * L
        for a in (self.top, self.bot):
            a[:] = a[np.argsort(a[:, 0], kind="stable")]

    def at(self, x):
        x = np.asarray(x, float)
        return (np.interp(x, self.bot[:, 0], self.bot[:, 1]), np.interp(x, self.top[:, 0], self.top[:, 1]), np.interp(x, self.wid[:, 0], self.wid[:, 1]))


def slab(E, name, piv, edge, a, b, h, w, faces=ALL, over=(0.0, 0.0), tier=None, part="body"):
    """One tilted box whose `edge` (top, mid, bot) lies on the line a-b in the side view."""
    th = math.atan2(b[1] - a[1], b[0] - a[0])
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    xm, ym = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    y0 = {"top": ym - h, "mid": ym - h / 2, "bot": ym}[edge]
    e = El(name, piv, (xm - n / 2 - over[0], xm + n / 2 + over[1], y0, y0 + h, -w / 2, w / 2), (xm, ym, 0.0), part, faces, rot=(0, 0, math.degrees(th)))
    e.tier = tier
    E.append(e)
    return e


def halves(E, name, piv, a, b, h, wa, wb, faces=ALL, over=(0.0, 0.0), tier=None, reach=None, edge="mid"):
    """The full-width middle of a tapering section: a left and a right half, each turned to the taper seen from above. The right one is
    a hair lower and shorter, so the tops and bottoms never lie in one plane where the halves cross."""
    th = math.atan2(b[1] - a[1], b[0] - a[0])
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    phi = math.atan2(wb - wa, n)
    ln = n / math.cos(phi)
    # turned about its middle, the box is shifted along itself so that its outer edge runs exactly from node to node: the next section starts
    # flush there. (Run 8414: approximate shifts left every section 0.3 to 0.5 proud at its rear end, and the end faces read as black slits.)
    xm, ym, wm = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (wa + wb) / 2 * math.cos(phi)
    turn = wm * math.tan(phi)
    over = (over[0] - turn, over[1] + turn)
    # a half reaches a little over the middle line, but never so far at the narrow end that its inner corner comes out on the other side
    dz = min(abs(math.sin(phi)) * ln / 2 + 0.4, (0.1 if reach == "rear" else 0.4) * min(wa, wb) - abs(math.sin(phi)) * ln / 2)
    dz = max(1.0, math.ceil((wm + dz) * 2 - 0.01) / 2) - wm      # as wide as whole texels, rounded up so the halves always meet
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        y0 = {"top": ym - h, "mid": ym - h / 2, "bot": ym}[edge]
        dr = 0.03 if side == RIGHT else 0.0
        box = (xm - ln / 2 - over[0], xm + ln / 2 + over[1], y0 + dr, y0 + h - dr, -dz, wm)
        ff = [f for f in faces if f != ("north" if side == LEFT else "south")]
        if side == RIGHT:
            box = mirror(box)
        e = El(name + sfx, piv, box, (xm, ym, 0.0), "body", ff, rot=(0, -math.degrees(phi) * side, math.degrees(th)))
        e.tier = tier
        E.append(e)


def body(E, S):
    L = S["L"] * M
    N = [(x * L, yb * L, yt * L, hw * L) for x, yb, yt, hw in S["nodes"]]
    names = ("neck", "chest", "loin", "stock")
    pivs = ("front", "root", "rear", "stock")
    ns = len(N) - 1
    skull = next(w for n, _, _, _, _, w in S["head"] if n == "skull") * L
    ang = lambda i, k: math.atan2(N[i + 1][k] - N[i][k], N[i + 1][0] - N[i][0]) if 0 <= i < ns else None

    PROUD = 0.025
    # Dall's adults have hidden tongues at their joints. On the paler bottlenose and on the calves (their texels are large against the body) even
    # tongues 0.025 proud showed as upright strips of half texels, so there the sections just meet, and plugs inside fill the joint when it bends.
    plugs = S["sp"] != "dall"
    most = (0.0 if "calf" in S["sp"] else 0.05) if plugs else min(0.9, L / 50)

    def tuck(turned, lim):
        """How far a box may run on inside its neighbour: where the outline is convex its line leaves the body, by no more than PROUD."""
        return min(lim, PROUD / max(1e-3, math.tan(abs(turned))))

    def over(i, k, h, sgn):
        """How far each end reaches on into the neighbour (sgn 1 for the back line, -1 for the belly line): as deep as the wedge at a
        concave joint, and a hidden tongue at a convex one, so that nothing opens when the joint bends."""
        out = []
        for j, s in ((i - 1, 1), (i + 1, -1)):
            if not 0 <= j < ns:
                out.append(0.0)
                continue
            d = (ang(i, k) - ang(j, k)) * s * sgn   # > 0: concave, the boxes gape on the inside
            out.append(h * math.tan(d / 2) + 0.6 if d > 0 else tuck(d, most))
        return out

    wid = lambda i: math.atan2(N[i + 1][3] - N[i][3], N[i + 1][0] - N[i][0]) if 0 <= i < ns else None

    def side_over(i):
        return tuple(tuck(wid(i) - wid(j), most) if 0 <= j < ns else 0.1 for j in (i - 1, i + 1))

    for i in range(ns):
        (xa, ba, ta, wa), (xb, bb, tb, wb) = N[i], N[i + 1]
        da, db = ta - ba, tb - bb
        d, w = (da + db) / 2, (wa + wb)
        nm, pv = names[i], pivs[i]
        if i == ns - 1:    # the tail stock: deep and narrow, a wedge of two boxes, the lower one a texel wider
            h = q(d * 0.60)
            if S["sp"] == "dallcalf":      # so short that its middle dropped to half the height of the loin's: taller, and ending where the tail gets thinner
                f = 0.65
                halves(E, nm, pv, (xa, (ta + ba) / 2), (xa + (xb - xa) * f, (ta + ba) / 2 * (1 - f) + (tb + bb) / 2 * f), 1.5, wa, wa + (wb - wa) * f, over=side_over(i), tier=1)
            else:
                halves(E, nm, pv, (xa, (ta + ba) / 2), (xb, (tb + bb) / 2), q(min(d * 0.55, db * 0.85)), wa, max(0.6, wb), over=side_over(i), tier=1)
            kw = q(wb * 2 + 0.5)
            slab(E, nm + "Back", pv, "top", (xa, ta), (xb, tb), h, kw, over=over(i, 2, h, 1), tier=2)
            slab(E, nm + "Belly", pv, "bot", (xa, ba), (xb, bb), h, kw - 0.03, over=over(i, 1, h, -1), tier=0)
            continue
        # the middle: its line runs between the back and the belly line, a little below the middle (the body is widest there)
        fa, fb = 0.47, 0.47
        hm = q(da * (0.72 if S["sp"].startswith("bnd") else 0.67)) if i == 0 else q(d * 0.60)      # the neck's middle as tall as the cheeks it takes over from
        ma, mb = ba + da * fa, bb + db * fb
        halves(E, nm, pv, (xa, ma), (xb, mb), hm, wa, wb, over=side_over(i), tier=1)
        hb = q(d * 0.46)
        slab(E, nm + "Back", pv, "top", (xa, ta), (xb, tb), hb, min(q(w * 0.70), q(skull)) - 0.02 * i, faces=[f for f in ALL if f != "down"], over=over(i, 2, hb, 1), tier=2)
        slab(E, nm + "Belly", pv, "bot", (xa, ba), (xb, bb), hb, min(q(w * 0.64), q((N[0][3] + N[1][3]) * 0.64)) - 0.02 * i, faces=[f for f in ALL if f != "up"], over=over(i, 1, hb, -1), tier=0)
    if plugs:
        for i in range(1, ns):
            x, b, t, w = N[i]
            for sfx, y0, y1, hw in (("Side", b + 0.47 * (t - b) - 0.21 * (t - b), b + 0.47 * (t - b) + 0.21 * (t - b), w - 0.25),
                                    ("Spine", b + 0.25, t - 0.25, min(w * 0.64, skull / 2) - 0.2)):
                E.append(El(f"plug{names[i].title()}{sfx}", pivs[i - 1], (x - 0.5, x + 0.5, y0, y1, -hw, hw), (x, (y0 + y1) / 2, 0.0), "body"))
                E[-1].tier = 1 if sfx == "Side" else 0


def head(E, S):
    L = S["L"] * M
    x0, yb0, yt0, _ = S["nodes"][0]
    for k, (name, edge, a, b, h, w) in enumerate(S["head"]):
        if name == "cheek":     # it runs into the neck: nearly the same height there, on the same line
            h, b = (yt0 - yb0) * (0.72 if S["sp"].startswith("bnd") else 0.67), (x0, yb0 + 0.47 * (yt0 - yb0))
            w = (w[0], 2 * S["nodes"][0][3])      # the same cross section as the neck where they meet
        if name == "skull":
            b = (x0 + 0.004, yt0 - 0.0002 + 0.004 * (S["nodes"][1][2] - yt0) / (S["nodes"][1][0] - x0))      # on into the neck's back, on its line
        if isinstance(w, tuple):    # the cheeks: a wedge, two halves turned to the taper of the face
            halves(E, name, "head", (a[0] * L, a[1] * L), (b[0] * L, b[1] * L), q(h * L, 0.5 if name == "beak" else 1.0), w[0] * L / 2, w[1] * L / 2, tier=3, reach=None if name in ("beak", "chin") else "rear", edge=edge)
            continue
        slab(E, name, "head", edge, (a[0] * L, a[1] * L), (b[0] * L, b[1] * L), q(h * L), q(w * L, 1.0) - 0.02 * k, faces=[f for f in ALL if f != "down"] if edge == "top" and not name.startswith("beak") else ALL, tier=3)


def fin(E, S, prefix, parent, root, axis, side, H, le, te, phi, thick, rot=(0.0, 0.0, 0.0), root_in=0.8, part="fin", bands=3, rear=None):
    """One fin: a faceless pivot `prefix` at `root` with `rot` (droop), then in the fin's own plane (s outward along `axis`, c back
    along x) everything turned by phi so that it lies along the leading edge: an alpha-cut plane with the whole outline, and
    slabs that fit inside it, `thick` = (root, tip) thickness. `rear`: the angle of the trailing edge; the outline is then two planes,
    the front one on the leading edge's angle and the rear one on the trailing edge's, so neither edge is a zigzag."""
    rx, ry, rz = root
    E.append(El(prefix, parent, (rx - 0.5, rx + 0.5, ry - 0.5, ry + 0.5, rz - 0.5, rz + 0.5), root, "pivot", (), rot=rot))
    cp, sp = math.cos(phi), math.sin(phi)

    def inside(s, c):
        sc = np.clip(s, 0.0, H)
        # the tip comes to a point on the leading edge: the outer rim falls away behind it
        return (s >= -root_in) & (s <= H - 0.75 * np.clip(c - le(sc / H), 0, None) * (s > 0.7 * H)) & (c >= le(sc / H)) & (c <= te(sc / H))

    def part_of(which):
        def f(s, c):
            sn = np.clip(s, 0.0, H) / H
            t = np.clip((sn - 0.62) / 0.12, 0, 1)      # the tip belongs to the front plane alone
            if rear == 0.0:      # an upright rear plane carries the whole trailing edge, tip too; the front one ends inside it
                mid = le(sn) + (te(sn) - le(sn)) * 0.45
                return inside(s, c) & (c <= np.minimum(mid + 0.8, te(sn) - 0.75) if which == "F" else c >= mid)
            mid = le(sn) + (te(sn) - le(sn)) * (0.5 + 0.6 * t)
            return inside(s, c) & (c <= mid + 0.8 if which == "F" else c >= mid)
        return f

    S.setdefault("_fins", {})[prefix] = dict(inside=inside, F=part_of("F"), R=part_of("R"), H=H, le=le, te=te, root=root, axis=axis, side=side)
    st = 0.25
    a, b = np.meshgrid(np.arange(-14, 26, st) + st / 2, np.arange(-14, 26, st) + st / 2, indexing="ij")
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
        # a clear texel all round, so the cut edge never sits on the edge of the face
        add(prefix + nm, lo(a[pa, 0].min()) - 0.5, hi(a[pa, 0].max()) + 0.5, lo(b[0, pb].min()) - 0.5, hi(b[0, pb].max()) + 0.5, t, flat, part + "plane", ang, dc)
    # slabs: `bands` slices outward, each the widest run of c that is inside the outline over the whole slice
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
            r1 -= 1.0 if rear == 0.0 and k else 0.5    # the last texel of the trailing edge is the rim plane alone
        if r1 - r0 < 0.5:
            continue
        t = thick[0] + (thick[1] - thick[0]) * k / max(1, bands - 1)
        add(f"{prefix}{k}", c0, c1, r0, r1, t, ALL, part)


def fins(E, S):
    L = S["L"] * M
    P = S["_prof"]
    d = S["dorsal"]
    x0, base, H = d["x"] * L, d["base"] * L, d["h"] * L
    yb = float(min(P.at(x0 + base * 0.1)[1], P.at(x0 + base * 0.95)[1]))
    tip = d["tip"]
    if d["kind"] == "falcate":   # swept back, the tip behind the base, the trailing edge hollow
        le = lambda s: base * tip * s
        te = lambda s: np.maximum(base * (1.0 - 0.52 * s + (tip + 0.14 - 0.48) * s ** 2.3), le(s) + 1.1)
        phi = math.atan2(base * tip, H)
    else:                        # Dall's: a small upright triangle, its tip a little hooked
        le = lambda s: base * tip * 0.92 * s
        te = lambda s: np.maximum(base * (1.0 - 0.36 * s + (tip * 0.92 - 0.64) * s ** 2.0), le(s) + 1.1)
        phi = math.atan2(base * tip * 0.92, H)
    fin(E, S, "dorsal", "root", (x0, yb, 0.0), "y", 1, H, le, te, phi, (1.0, 0.5), root_in=1.6, part="dorsal",
        rear=0.0)      # the trailing edge in upright texels: a clean stair of a few steps
    p = S["flipper"]
    px, py, ph, pc = p["x"] * L, p["y"] * L, p["h"] * L, p["chord"] * L
    hw = float(P.at(px)[2]) * 0.74
    sw = math.radians(p["sweep"])
    ple = lambda s: ph * math.tan(sw) * s ** 1.15
    pte = lambda s: ple(s) + pc * (1.18 - 0.30 * s - 0.62 * np.clip(s, 0, 1) ** 3.0)
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        fin(E, S, "pec" + sfx, "front", (px, py, hw * side), "z", side, ph, ple, pte, sw, (0.75, 0.5), rot=(p["droop"] * side, 0, 0), root_in=1.0, part="pec", bands=2)
    f = S["fluke"]
    fx, fh, fc = f["x"] * L, f["h"] * L, f["chord"] * L
    b, t, w = P.at(min(fx, S["nodes"][-1][0] * L))
    fy = float(b + t) / 2
    fle = lambda s: fc * f["tip"] * s ** 1.12
    fte = lambda s: fc * (f["notch"] + (1.0 - f["notch"]) * np.minimum(1, s / 0.22) + (f["tip"] + 0.10 - 1.0) * s ** 1.5 + 0.16 * np.sin(math.pi * np.clip(s, 0, 1)))
    phi = math.atan2(fc * f["tip"], fh)
    E.append(El("flukeRoot", "fluke", (fx - 0.5, fx + q(fc * 0.55), fy - q(f["thick"], 1.0) / 2 - 0.02, fy + q(f["thick"], 1.0) / 2 + 0.02, -q(fh * 0.18) + 0.03, q(fh * 0.18) - 0.03), part="flukeroot"))
    S["_fluke"] = dict(x=fx, chord=fc)
    for side, sfx in ((LEFT, "L"), (RIGHT, "R")):
        fin(E, S, "fluke" + sfx, "fluke", (fx, fy, 0.0), "z", side, fh, fle, fte, phi, (f["thick"], 0.5), root_in=0.0, part="fluke", bands=2,
            rear=math.atan2(float(fte(0.95) - fte(0.2)), 0.75 * fh))


def spout(E, S):
    """The breath (for Dall's porpoise the fan of spray it throws up): two crossed planes with a plume cut in their texture, hidden inside
    the chest at rest; `blow` lifts them out over the blowhole and spreads them. No particles, no code (as the whales' spout)."""
    L = S["L"] * M
    x = 0.33 * L
    b, t, w = (float(v) for v in S["_prof"].at(x))
    h, wx, wz = q((t - b) * 0.68), q((t - b) * 0.70), q(w * 0.52)
    bot = b + 0.16 * (t - b)
    E.append(El("mist0", "front", (x - wx / 2, x + wx / 2, bot, bot + h, -0.005, 0.005), (x, bot, 0), "mist", ("north", "south")))
    E.append(El("mist1", "front", (x - 0.005, x + 0.005, bot, bot + h, -wz / 2, wz / 2), (x, bot, 0), "mist", ("east", "west")))
    bx = S["blow"] * L
    S["_mist"] = dict(x=x, bot=bot, h=h, half={"mist0": wx / 2, "mist1": wz / 2}, dx=bx - x, top=float(S["_prof"].at(bx)[1]))


def paint_mist(P, e, S):
    m = S["_mist"]
    v = np.clip((P[..., 1] - m["bot"]) / m["h"], 0, 1)
    a = (P[..., 0] - m["x"] if e.name == "mist0" else P[..., 2]) / m["half"][e.name]
    g = strokes(P, 41, (0.5, 0.5, 0.5))
    # a stalk that opens into a bushy head, thinner and more broken toward its rim
    wide = 0.22 + 0.75 * np.sin(np.clip(v * 1.15, 0, 1) * math.pi / 2) ** 1.6
    rim = np.abs(a) / wide
    on = (rim < 1) & (g > 0.10 + 0.55 * np.clip(rim - 0.45, 0, 1) + 0.45 * np.clip(v - 0.72, 0, 1) / 0.28)
    col = np.array([206.0, 214.0, 218.0]) * (0.90 + 0.18 * strokes(P, 42, (0.5, 0.5, 0.5)))[..., None]
    return col, on


def rig(kind):
    S = dict(SPECIES[kind])
    L = S["L"] * M
    P = S["_prof"] = Prof(S)
    E = []
    for name, f in PIVOTS.items():
        b, t, _ = P.at(f * L)
        y = float(b + (t - b) * PIVOT_V[name])
        E.append(El(name, PARENT[name], (f * L - 0.5, f * L + 0.5, y - 0.5, y + 0.5, -0.5, 0.5), part="pivot", faces=()))
    body(E, S)
    head(E, S)
    fins(E, S)
    spout(E, S)
    return E, S


# ---------------------------------------------------------------------------------------------------------------- animation

def anims(kind, S, E):
    """As the whales': the flukes beat up and down (rotation about z), the wave running down the pivots. Small animals beat faster."""
    dall = S["sp"].startswith("dall")
    calf = "calf" in kind
    L = S["L"] * M
    A = {}
    S_ = W.S_

    def stroke(t, amp, lag=0.11):
        return {"rear": {"rz": 2.2 * amp * S_(t)}, "stock": {"rz": 7.0 * amp * S_(t - lag)}, "fluke": {"rz": 13.0 * amp * S_(t - 2.2 * lag)},
                "front": {"rz": -1.4 * amp * S_(t + lag)}, "head": {"rz": -1.2 * amp * S_(t + 2 * lag)}}

    def pec(t, droop, roll=0.0):
        return {"pecL": {"rx": droop + roll * S_(t)}, "pecR": {"rx": -droop - roll * S_(t)}}

    def merge(*ds):
        out = {}
        for d in ds:
            for k, v in d.items():
                out.setdefault(k, {}).update(v)
        return out

    hide = lambda: {f"mist{k}": {"ox": 0.0, "oy": 0.0, "sx": 1, "sy": 1, "sz": 1} for k in (0, 1)}
    A["idle"] = (80, True, lambda t: merge(stroke(t, 0.35), pec(t, 0, 4.0), {"root": {"oy": 0.5 * S_(t), "rz": 1.0 * S_(t + 0.25)}}))
    A["swim"] = (32 if not calf else 26, True, lambda t: merge(stroke(t, 1.0), pec(t, -5.0, 3.0), {"root": {"oy": 0.7 * S_(t + 0.25)}}))
    A["swimfast"] = (18 if not calf else 15, True, lambda t: merge(stroke(t, 1.5), pec(t, -18.0, 2.0), {"root": {"oy": 1.0 * S_(t + 0.25)}}))
    sp = S["_mist"]

    def blow(t):
        """The surfacing roll: up nose first, the breath, the back and the fin over in an arc, and under. Dall's rolls faster and flatter
        and throws a low fan of spray (its "rooster tail"), the bottlenose blows a short bushy puff."""
        up = bump(t, 0.0, 0.32, 0.45, 0.95)
        pitch = -20 * bump(t, 0.0, 0.18, 0.25, 0.48) + 20 * bump(t, 0.42, 0.66, 0.74, 1.0)
        d = merge(stroke(t * 2, 0.7), {"root": {"rz": pitch * (0.8 if dall else 1.0), "oy": 0.10 * L * up}, "front": {"rz": 5 * bump(t, 0.4, 0.6, 0.7, 0.95)},
                                       "stock": {"rz": 8 * bump(t, 0.45, 0.65, 0.75, 1.0)}}, pec(t, -8 * up))
        k = bump(t, 0.16, 0.30, 0.42, 0.64)
        high, wide = (1.15, 1.0) if dall else (1.8, 1.1)
        sx, sy = 1 + (wide - 1) * k, 1 + (high - 1) * k
        for n in (0, 1):      # an offset is scaled with its box in the game, so it is divided by the stretch here
            d[f"mist{n}"] = {"ox": k * sp["dx"] / sx, "oy": k * (sp["top"] - 0.8 - sp["bot"]) / sy, "sx": sx, "sy": sy, "sz": 1 + 0.9 * k}
        return d
    A["blow"] = (44 if not calf else 36, False, blow)

    def dive(t):
        a = bump(t, 0.0, 0.35, 0.6, 1.0)
        return merge(hide(), {"root": {"rz": 26 * a, "oy": -0.10 * L * a}, "front": {"rz": 6 * a}, "rear": {"rz": 6 * a}, "stock": {"rz": 10 * a},
                              "fluke": {"rz": 14 * a}}, pec(t, 10 * a))
    A["dive"] = (60, False, dive)

    def leap(t):
        """The bottlenose's leap: it gathers itself under water behind its place, flies over it in an arc, enters head first and glides back."""
        u = min(1.0, max(0.0, (t - 0.22) / 0.46))
        arc = 4 * u * (1 - u)
        back = smooth(t / 0.22)
        x = L * (0.7 * back - 1.4 * u) if t < 0.68 else L * -0.7 * (1 - smooth((t - 0.68) / 0.32))
        y = -0.35 * L * bump(t, 0.0, 0.18, 0.22, 0.34) + 1.05 * L * arc - 0.35 * L * bump(t, 0.60, 0.70, 0.74, 1.0)
        pitch = (-48 + 96 * smooth(u)) * bump(t, 0.10, 0.26, 0.66, 0.86)
        return merge(hide(), stroke(t * 4, 1.3 * (1 - bump(t, 0.2, 0.3, 0.6, 0.7))),
                     {"root": {"rz": pitch, "ox": x, "oy": y}, "front": {"rz": 9 * arc}, "head": {"rz": 9 * arc}, "rear": {"rz": -8 * arc},
                      "stock": {"rz": -12 * arc}, "fluke": {"rz": -14 * arc}}, pec(t, -25 * arc))
    if not dall:
        A["breach"] = (54 if not calf else 44, False, leap)

    def spyhop(t):
        a = bump(t, 0.0, 0.3, 0.75, 1.0)
        return merge(hide(), {"root": {"rz": -72 * a, "oy": 0.30 * L * a, "ry": 25 * S_(t) * a}, "stock": {"rz": 6 * a + 5 * a * S_(t * 4)}, "fluke": {"rz": 8 * a * S_(t * 4 - 0.15)}}, pec(t, -20 * a, 8))
    if not dall:
        A["spyhop"] = (90, False, spyhop)
    A["hurt"] = (12, False, lambda t: merge(stroke(t, 1.8 * bump(t, 0, 0.2, 0.4, 1.0)), {"root": {"rx": 10 * bump(t, 0, 0.25, 0.4, 1.0)}}))
    A["die"] = (30, False, lambda t: merge(hide(), {"root": {"rx": 172 * smooth(t), "oy": 0}, "fluke": {"rz": -8 * smooth(t)}, "pecL": {"rx": -25 * smooth(t)}, "pecR": {"rx": 25 * smooth(t)}}))
    return A


NAMES = dict(W.NAMES, breach="Leap")


def animations_json(kind, S, E):
    present = {e.name for e in E}
    out = []
    for code, (frames, loop, fn) in anims(kind, S, E).items():
        out.append({"name": NAMES[code], "code": code, "quantityframes": frames,
                    "onActivityStopped": "EaseOut" if loop else "PlayTillEnd",
                    "onAnimationEnd": "Repeat" if loop else ("Hold" if code == "die" else "EaseOut"),
                    "keyframes": W.keyframes(frames, loop, fn, present)})
    return out


# ---------------------------------------------------------------------------------------------------------------- skins

PAL = {
    "dall": dict(top="#383d45", side="#23262a", low="#1a1c1f", white="#dad9d2", shade="#b9bab6", edge="#83878a", frost="#c3c6c4", dark="#0f1012", glint="#8d959c"),
    "dallcalf": dict(top="#4d525a", side="#383c42", low="#2f3237", white="#cdccc6", shade="#aeb0ad", edge="#74787b", frost="#6a6f74", dark="#0b0c0d", glint="#7f868c"),
    "bnd": dict(cape="#474e57", capelo="#59616a", side="#7b838a", flank="#949a9d", belly="#c9c5bd", chin="#d4cfc6", dark="#23262b", line="#4b5159", scar="#a3a9ac", fin="#454c55"),
    "bndcalf": dict(cape="#5c646d", capelo="#6b737b", side="#8a9196", flank="#a0a5a6", belly="#ccc6bd", chin="#d2ccc2", dark="#17191c", line="#4a5158", scar="#b9bcbb", fin="#59616a"),
}


def strokes(P, seed, a=(1.6, 0.5, 0.5)):
    """Vanilla's 1-texel grain, drawn out along the body: cells 3 texels long and 1 high, 0..1."""
    i = np.floor(P / np.asarray(a) + np.array([0.0, 0.0, 0.0])).astype(np.int64)
    # stagger the rows so the strokes don't line up in columns
    ix = np.floor(P[..., 0] / a[0] + 0.37 * (i[..., 1] % 3) + 0.31 * (i[..., 2] % 3)).astype(np.int64)
    n = (ix * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return (n & 0xFFFF) / 65535.0


def put(col, c, m):
    return np.where(m[..., None], c, col)


def coords(P, S):
    L = S["L"] * M
    yb, yt, hw = S["_prof"].at(P[..., 0])
    v = np.clip((P[..., 1] - yb) / np.maximum(yt - yb, 1e-3), -0.1, 1.1)
    return P[..., 0] / L, v, P[..., 2] / np.maximum(hw, 0.5)


def interp(u, pts):
    return np.interp(u, [p[0] for p in pts], [p[1] for p in pts])


def head_marks(P, n, S, col, c, cheek=True, beakless=True):
    """Mouth line, eye and blowhole, each one texel wide."""
    L = S["L"] * M
    x, y = P[..., 0], P[..., 1]
    side = np.abs(n[2]) > 0.5
    front = n[0] < -0.5
    (x0, y0), (x1, y1) = S["mouth"]
    x0, y0, x1, y1 = x0 * L, y0 * L, x1 * L, y1 * L
    t = np.clip((x - x0) / (x1 - x0), 0, 1)
    ym = y0 + (y1 - y0) * t + 0.35 * np.clip(t - 0.75, 0, 1) * 4 * (0.6 if S["sp"].startswith("bnd") else 0.0)   # the smile: the corner turns up
    if not S["sp"].startswith("bnd"):   # on the bottlenose the gape between beak and chin is the mouth line
        col = put(col, c["low"] * 0.72, side & (x < x1) & (np.abs(y - ym) < 0.26))
    elif "gape" in S:
        gx, gy = np.array(S["gape"]).T * L
        if beakless:
            col = put(col, c["line"], side & (x < gx[-1] + 0.25) & (np.abs(y - np.interp(x, gx, gy)) < 0.27))
    else:
        col = put(col, c["line"], side & (x < x1) & (np.abs(y - ym) < 0.27))
    ex, ey = S["eye"][0] * L, S["eye"][1] * L
    side = side & cheek
    # the texel (a pair of them on the adults) nearest the eye
    d = np.maximum(np.abs(x - ex) / (0.48 if "calf" not in S["sp"] else 0.27), np.abs(y - ey) / 0.27)
    col = put(col, c["dark"], side & (d < 1))
    bx = S["blow"] * L
    col = put(col, c["dark"], (n[1] > 0.5) & (np.abs(x - bx) < 0.3) & (np.abs(P[..., 2]) < (0.6 if "calf" not in S["sp"] else 0.4)))
    return col


def paint_dall(P, n, e, S, face):
    c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
    calf = "calf" in S["sp"]
    u, v, zs = coords(P, S)
    g = strokes(P, 11)
    g2 = strokes(P, 12, (1.0, 0.5, 0.5))
    # the black: bluish and lighter on the back where the sky shines on wet skin, near black low down
    t = np.clip((v - 0.35) / 0.6, 0, 1)
    col = c["low"] * (1 - np.clip(v / 0.4, 0, 1))[..., None] + c["side"] * np.clip(v / 0.4, 0, 1)[..., None]
    col = col * (1 - 0.55 * t[..., None]) + c["top"] * 0.55 * t[..., None]
    col = col * ((0.94 + 0.12 * g) if calf else (0.86 + 0.28 * g))[..., None]
    # wet highlights: broken one-texel strokes high on the flank
    hl = (not calf) & (np.abs(v - 0.80 - 0.05 * np.sin(u * 9)) < 0.05) & (g2 > 0.45) & (u > 0.10) & (u < 0.80)
    col = put(col, col * 1.35 + 6, hl)
    # the flank patch: a blunt round front just behind the flippers, highest there, running out to a point on the tail stock;
    # the whole belly between
    top = interp(u, [(0.347, -0.2), (0.350, 0.08), (0.357, 0.21), (0.370, 0.34), (0.388, 0.43), (0.415, 0.50), (0.45, 0.52), (0.50, 0.475), (0.56, 0.39), (0.62, 0.30), (0.69, 0.19), (0.745, 0.07), (0.765, -0.2)])
    if calf:      # the same shape in whole texels of a body eight rows high: one row, two, three behind the flipper, then down again to a point
        top = interp(u, [(0.345, -0.2), (0.358, 0.24), (0.385, 0.32), (0.400, 0.42), (0.430, 0.53), (0.470, 0.57), (0.530, 0.54), (0.560, 0.46), (0.615, 0.42), (0.640, 0.31), (0.690, 0.22), (0.715, 0.04), (0.725, -0.2)])
    # and its front edge is round below as well as above: the belly's white starts further back than the flank's
    w = (v < top) & (u > 0.347 + 0.045 * np.clip((0.24 - v) / 0.24, 0, 1) ** 1.6)
    near = top - v
    wt = c["white"] * (0.95 + 0.09 * g)[..., None]
    wt = put(wt, c["shade"] * (0.95 + 0.1 * g)[..., None], (v < 0.12) & (g2 > 0.35) | (v < 0.03))
    col = np.where(w[..., None], wt, col)
    if calf:      # its rim a shade greyer than the rest
        col = put(col, (c["white"] * 0.35 + c["shade"] * 0.65) * (0.97 + 0.06 * g)[..., None], w & (near < 0.10))
    # a few flecks of the other colour along the seam, as on the animal (1 texel, sparse)
    if not calf:
        col = put(col, c["edge"], w & (near < 0.055) & (g2 > 0.80))
    if e.parent == "head":
        col = head_marks(P, n, S, col, c, e.name.startswith("cheek"))
        ex, ey = S["eye"][0] * S["L"] * M, S["eye"][1] * S["L"] * M
        # the eye shows on black only by what is round it: a dim lid over and behind it, one glint at its lower front corner
        ax, ay = P[..., 0] - ex, P[..., 1] - ey
        on = e.name.startswith("cheek") & (np.abs(n[2]) > 0.5)
        w2 = 0.27 if calf else 0.52
        if calf:      # one black texel in a ring a little lighter than the skin
            ring = c["side"] * 0.35 + c["top"] * 0.75
            col = put(col, ring, on & (np.abs(ax) + np.abs(ay) < 0.80) & (np.maximum(np.abs(ax), np.abs(ay)) > 0.27))
            return col
        col = put(col, c["top"] * 1.12, on & (np.abs(ax - 0.25) < w2 + 0.25) & (np.abs(ay - 0.5) < 0.27))
        col = put(col, c["glint"] * 0.95, on & (np.abs(ax + w2 - 0.02) < 0.27) & (np.abs(ay + 0.5) < 0.27))
    return col


def paint_bnd(P, n, e, S, face):
    c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
    calf = "calf" in S["sp"]
    u, v, zs = coords(P, S)
    if e.tier in (1, 3) and face == "up" and not e.name.startswith(("beak", "chin", "throat")):
        v = v + 0.22    # the ledge over the middle box: the shade of the back above
    g = strokes(P, 21)
    g2 = strokes(P, 22, (1.0, 0.5, 0.5))
    wob = 0.05 * (vnoise(P, 1 / 5.0, 5) - 0.5)
    # countershading in four steps with uneven one-texel borders: dark cape, slate flank, a paler lower flank, off-white belly
    vc = interp(u, [(0.05, 0.78), (0.14, 0.76), (0.25, 0.72), (0.40, 0.58), (0.52, 0.52), (0.62, 0.62), (0.75, 0.55), (0.9, 0.35)]) + wob
    vl = interp(u, [(0.05, 0.44), (0.14, 0.44), (0.22, 0.44), (0.35, 0.36), (0.55, 0.34), (0.70, 0.30), (0.82, 0.12), (0.9, -0.1)]) + wob
    vb = interp(u, [(0.05, 0.30), (0.12, 0.30), (0.20, 0.26), (0.35, 0.18), (0.55, 0.16), (0.68, 0.12), (0.76, 0.0), (0.8, -0.2)]) + wob * 0.6
    j = 0.05 * (g2 - 0.5)
    col = np.where((v + j > vc + 0.10)[..., None], c["cape"], np.where((v + j > vc)[..., None], c["capelo"], np.where((v + j > vl)[..., None], c["side"], np.where((v + j > vb)[..., None], c["flank"], c["belly"]))))
    if calf:      # so few rows of texels that each step shows as blocks: the same bands with soft edges, tone sliding into tone over a row
        soft = 0.075
        w = lambda e0: np.clip((v + j - e0 + soft) / (2 * soft), 0, 1)[..., None]
        col = c["belly"] * (1 - w(vb)) + c["flank"] * w(vb)
        for e0, k in ((vl, "side"), (vc, "capelo"), (vc + 0.12, "cape")):
            col = col * (1 - w(e0)) + c[k] * w(e0)
    elif e.parent != "head":      # half soft: the steps between the bands don't jump from section to section
        soft = 0.045
        w = lambda e0: np.clip((v + j - e0 + soft) / (2 * soft), 0, 1)[..., None]
        s2 = c["belly"] * (1 - w(vb)) + c["flank"] * w(vb)
        s2 = s2 * (1 - w(vl)) + c["side"] * w(vl)
        s2 = s2 * (1 - w(vc)) + c["capelo"] * w(vc)
        col = np.where((v < vc)[..., None], s2, col)
    col = col * ((0.95 + 0.10 * g) if calf else (0.92 + 0.16 * g))[..., None]
    # the pale blaze that runs up toward the dorsal fin from behind the shoulder
    blaze = np.clip(1 - np.abs(v - (0.40 + 0.9 * (u - 0.36))) / 0.07, 0, 1) * np.clip((u - 0.30) / 0.08, 0, 1) * np.clip((0.54 - u) / 0.08, 0, 1) * (0.35 + 0.4 * g2) * (0.5 if calf else 1)
    col = col * (1 - blaze[..., None]) + c["flank"] * blaze[..., None]
    if e.parent == "head":
        x, y = P[..., 0], P[..., 1]
        L = S["L"] * M
        side = np.abs(n[2]) > 0.5
        ex, ey = S["eye"][0] * L, S["eye"][1] * L
        if e.name.startswith("chin"):
            col = c["chin"] * (0.94 + 0.1 * g)[..., None]
            col = put(col, c["side"] * (0.95 + 0.1 * g)[..., None], (n[1] > 0.5) | (y > S["mouth"][0][1] * L - 0.15))
        elif e.name.startswith("beak"):
            col = c["capelo"] * (0.94 + 0.12 * g)[..., None]
            col = put(col, c["side"] * (0.95 + 0.1 * g)[..., None], side)
        if "gape" in S and e.name == "melon":      # its side is turned 45 degrees: bands and lines would come out as a chequer there
            col = np.where(side[..., None], c["capelo"] * 0.55 + c["side"] * 0.45, c["capelo"] * 0.6 + c["cape"] * 0.4) * (0.95 + 0.1 * g)[..., None]
        if e.name == "skull" and face == "west":      # its top hairline shows over the melon
            col = c["cape"] * (0.95 + 0.1 * g)[..., None]
        # the bridle: a dark line from the eye forward to the crease of the beak (the adults have the mouth line there)
        br = ("gape" not in S) & side & (not e.name.startswith("chin")) & (x > 0.045 * L) & (x < ex) & (np.abs(y - (ey + (x - ex) * -0.10)) < 0.27)
        col = put(col, c["line"], br)
        col = put(col, c["flank"] * 1.05, ("gape" not in S) & (e.name.startswith("cheek")) & side & (np.abs(x - ex) < (0.27 if calf else 0.52)) & (np.abs(y - ey + 0.5) < 0.27))   # the pale lower lid
        if "gape" in S and e.name.startswith("cheek"):      # no pale fleck in the eye's row: it reads as the white of an eye
            col = put(col, c["side"] * (0.97 + 0.06 * g)[..., None], side & (np.abs(x - ex) < (0.8 if calf else 1.6)) & (np.abs(y - ey) < 0.4))
        col = head_marks(P, n, S, col, c, e.name.startswith("cheek"), not e.name.startswith("beak"))
    if S.get("scars"):   # an old bull's rake marks: a few single thin scratches
        for (u0, v0, du, dv) in ((0.46, 0.62, 0.07, -0.10), (0.475, 0.50, 0.06, -0.09), (0.62, 0.46, 0.06, 0.12)):
            t = (u - u0) / du
            col = put(col, col * 0.45 + c["scar"] * 0.55, (t > 0) & (t < 1) & (np.abs(v - v0 - dv * t) < 0.024) & (np.abs(n[2]) > 0.5) & (e.tier == 1))
    return col


def paint_fin(P, n, e, S, face, sc):
    """Fins in their own coordinates: s 0 root .. 1 tip, r 0 leading .. 1 trailing edge."""
    s, r, dc = sc
    pal = PAL[S["sp"]]
    c = {k: srgb(v) for k, v in pal.items()}
    dall = S["sp"].startswith("dall")
    calf = "calf" in S["sp"]
    g = strokes(P, 31, (1.0, 0.5, 0.5))
    up = n[1] > 0.3
    under = n[1] < -0.3
    kind = e.part.replace("plane", "")
    if dall:
        col = (c["side"] * 0.7 + c["top"] * 0.3) * (0.88 + 0.26 * g)[..., None]
        if not calf:
            frost = c["frost"] * (0.92 + 0.12 * g)[..., None]
            if kind == "dorsal":      # the white-grey tip runs down the trailing edge; the leading edge stays black
                m = (r > 0.90 - 0.75 * np.clip(s - 0.18, 0, 1)) & (s > 0.20)
                col = put(col, frost, m)
                rim = (r > 0.78 - 0.75 * np.clip(s - 0.18, 0, 1)) & (s > 0.16) & ~m
                col = put(col, c["edge"] * (0.95 + 0.1 * g)[..., None], rim)
            elif kind == "fluke":     # the broad white trailing margin, widest at the tips
                m = r > 0.66 - 0.16 * s
                col = put(col, c["white"] * (0.94 + 0.09 * g)[..., None], m)
            elif kind == "pec":
                col = put(col, c["edge"], (s > 0.80) & (r > 0.6))
    else:
        base = c["fin"]
        col = base * (0.90 + 0.20 * g)[..., None]
        if kind in ("pec", "fluke") and under.all():
            col = (c["side"] if kind == "pec" else c["capelo"]) * (0.92 + 0.14 * g)[..., None]
        col = put(col, base * 0.86, (r > 0.86) & (s > 0.1))          # a darker trailing rim, a lighter leading edge
        col = put(col, c["capelo"] * (0.95 + 0.12 * g)[..., None], (r < 0.14) & (s > 0.05))
    return col


def fin_coords(P, e, S):
    f = S["_fins"][e.parent]
    rx, ry, rz = f["root"]
    s = (P[..., 1] - ry) if f["axis"] == "y" else (P[..., 2] - rz) * f["side"]
    c = P[..., 0] - rx
    sn = np.clip(s / f["H"], 0, 1)
    le, te = f["le"](sn), f["te"](sn)
    return f["F" if e.name.endswith("RimF") else "R" if e.name.endswith("RimR") else "inside"](s, c), (sn, np.clip((c - le) / np.maximum(te - le, 0.3), 0, 1.2), c)


# Exposed ledges are toned to the side below them: the game lights a top face about 1.35x a sunlit side (Rig notes)
LEDGE = {1: 0.76}


def paint(kind, E, S, Wd, H):
    rng = np.random.default_rng(sum(map(ord, kind)) * 7919)
    img = np.zeros((H * PPV, Wd * PPV, 4), float)
    assigned = np.zeros(img.shape[:2], bool)
    T = W.world_frames(E)
    local = lambda name: (lambda e: (W.rot_m(*e.rot), np.array(e.origin) - W.rot_m(*e.rot) @ np.array(e.origin)))({x.name: x for x in E}[name])
    dall = S["sp"].startswith("dall")
    fn = paint_dall if dall else paint_bnd
    for e in E:
        for f in e.faces:
            P, n, (x0, y0, w, h) = W.face_texels(e, f, T)
            alpha = np.full((h, w), 255.0)
            if e.part == "mist":
                col, a = paint_mist(P, e, S)
                alpha = a * 255.0
            elif e.parent in S["_fins"]:
                P2, _, _ = W.face_texels(e, f, local)
                ins, sc = fin_coords(P2, e, S)
                col = paint_fin(P, n, e, S, f, sc)
                if e.part.endswith("plane"):
                    alpha = ins * 255.0
            elif e.part == "flukeroot":
                g = strokes(P, 31, (1.0, 0.5, 0.5))
                c = {k: srgb(v) for k, v in PAL[S["sp"]].items()}
                col = ((c["side"] * 0.7 + c["top"] * 0.3) if dall else c["fin"]) * (0.90 + 0.2 * g)[..., None]
            else:
                col = fn(P, n, e, S, f)
                if f in ("east", "west") and (e.parent != "head" or f == "east"):
                    col = col * (1.28 - 0.0009 * col.mean(-1, keepdims=True))      # the hairline of an end face at a joint: as light as the flank beside it
                if S["sp"] != "dall" and (e.tier == 1 or "gape" in S and e.name.startswith("cheek")) and f in SIDES:
                    col = col * (1 + 0.5 * abs(n[0]))      # a flank turned to the taper is lit darker than the one beside it (run 13280): even it out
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

def best_pack(E):
    best = None
    for w in (32, 40, 48, 56, 64, 80, 96, 112, 128):
        if any(2 * (e.size[0] + e.size[2]) + 2 + 2 * W.MARGIN > w for e in E if e.faces):
            continue
        Wd, H = W.pack(E, w)
        score = max(Wd, H) + 0.0001 * Wd * H
        if best is None or score < best[0]:
            best = (score, w)
    return W.pack(E, best[1])


def build(only=None):
    SHAPES_DIR.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    for kind in SPECIES:
        if only and not any(o in kind for o in only):
            continue
        E, S = rig(kind)
        Wd, H = best_pack(E)
        for e in E:     # every face on whole texels (a face ending inside a texel shows a sliver of its neighbour in the skin)
            e.uv = {f: [round(v * PPV) / PPV for v in uv] for f, uv in e.uv.items()}
        W.check_border(E, Wd, H, kind)
        an = animations_json(kind, S, E)
        shape = W.to_shape(E, S["L"] * M, Wd, H, f"{TEX_PREFIX}/{kind}", an)
        (SHAPES_DIR / f"{kind}.json").write_text(json.dumps(shape, indent=1), encoding="utf-8")
        paint(kind, E, S, Wd, H).save(TEX_DIR / f"{kind}.png")
        print(f"{kind}: {sum(1 for e in E if e.faces)} boxes with faces of {len(E)} elements, skin {Wd * PPV}x{H * PPV}, {len(an)} animations")


if __name__ == "__main__":
    build(set(sys.argv[1:]) or None)
