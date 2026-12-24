"""
Desert plants as box models in vanilla's cactus idiom (graphics push r1, 2026-12-13, docs/reviews/graphics/shrubs-r1.md):
a body of boxes with 32 px textures at vanilla's texel density (textureWidth 16 = 2 px a unit), and thin crossed "spine" planes a
little larger than the body carrying sparse pale spine pixels, so the outline is fuzzy like vanilla's barrel cactus.

- prickly pear (Opuntia): flattened oval pads (each three stacked thin boxes, narrow-wide-narrow) joined at angles, pale areoles,
  magenta flowers and red-purple fruit on the top edges
- Mojave yucca (Yucca schidigera): a stout trunk under a shaggy skirt of dead leaves, topped by a dense rosette of stiff dagger
  leaves; 1.5-2.2 blocks; one or two heads
- agave (Agave deserti): a low rosette of thick, tapering blue-grey leaves (three boxes each), dark teeth and tip spine
- ocotillo (Fouquieria splendens): a fan of 10-14 thin grey whips 2-2.6 blocks tall, each two segments of crossed planes with small
  leaves along them and a red flower spike at the tip
- cholla (Cylindropuntia bigelovii / echinocarpa): a short branched shrub of elongated cylindrical joints (each 2.5-3x longer than
  thick) stacked at angles, every joint inside crossed spine planes (fuzzy silver-gold outline), dark dead joints at the base

Writes textures/block/plant/desert/<type>.png, shapes/block/plant/desert/<type><n>.json, blocktypes/plant/desertplant.json and
blocktypes/plant/cholla.json.  Run:  tools/.venv/Scripts/python.exe tools/assets/understory/make_desert3d.py
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mods import CONTENT  # noqa: E402
from texlib import save  # noqa: E402

TEX = os.path.join(CONTENT, "textures", "block", "plant", "desert")
SHP = os.path.join(CONTENT, "shapes", "block", "plant", "desert")
BT = os.path.join(CONTENT, "blocktypes", "plant")


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


class Tex:
    """A texture of W x H px; regions are given in units (2 px a unit)."""

    def __init__(self, w=32, h=32, seed=0):
        self.a = np.zeros((h, w, 4), float)
        self.rng = np.random.default_rng(seed)

    def put(self, x, y, c, alpha=255):
        x, y = int(x), int(y)
        if 0 <= y < self.a.shape[0] and 0 <= x < self.a.shape[1]:
            self.a[y, x, :3] = c
            self.a[y, x, 3] = alpha

    def fill(self, x0, y0, x1, y1, fn):
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = fn(x - x0, y - y0)
                if c is not None:
                    self.put(x, y, c)

    def jitter(self, amp=0.07):
        m = self.a[..., 3] > 0
        self.a[..., :3][m] = np.clip(self.a[..., :3][m] * self.rng.uniform(1 - amp, 1 + amp, (int(m.sum()), 1)), 0, 255)


# ------------------------------------------------------------------------------------------------------------ elements
def r2(v):
    return [round(float(x), 2) for x in v]


def box(name, frm, to, tex, uv, origin=None, rot=(0, 0, 0), children=None, faces=None, top_uv=None):
    """uv(face, w, h) -> [u1, v1, u2, v2]; faces limits which faces are drawn."""
    w, h, d = (to[i] - frm[i] for i in range(3))
    fs = {}
    for f, fw, fh in (("north", w, h), ("south", w, h), ("east", d, h), ("west", d, h), ("up", w, d), ("down", w, d)):
        if faces and f not in faces:
            continue
        if fw <= 1e-6 or fh <= 1e-6:
            continue
        u = (top_uv(f, fw, fh) if top_uv and f in ("up", "down") else uv(f, fw, fh))
        fs[f] = {"texture": "#" + tex, "uv": r2(u)}
    e = {"name": name, "from": r2(frm), "to": r2(to), "rotationOrigin": r2(origin if origin is not None else frm), "faces": fs}
    for k, v in zip(("rotationX", "rotationY", "rotationZ"), rot):
        if abs(v) > 1e-3:
            e[k] = round(float(v), 1)
    if children:
        e["children"] = children
    return e


def plane(name, cx, y0, cz, width, height, yaw, tex, uv, origin=None, rot=(0, 0, 0)):
    """A zero-thickness plane centred on (cx, cz), facing -z, turned by yaw about its own axis."""
    frm = [cx - width / 2, y0, cz]
    to = [cx + width / 2, y0 + height, cz]
    # one face, like vanilla's cactus spike planes: the block's OpaqueNoCull pass draws it from both sides (two coincident faces
    # z-fight and show the mirrored sprite through each other's gaps)
    fs = {"north": {"texture": "#" + tex, "uv": r2(uv)}}
    e = {"name": name, "from": r2(frm), "to": r2(to), "shade": False, "rotationOrigin": r2(origin if origin is not None else [cx, y0, cz]), "faces": fs}
    rx, ry, rz = rot
    ry = ry + yaw
    for k, v in zip(("rotationX", "rotationY", "rotationZ"), (rx, ry, rz)):
        if abs(v) > 1e-3:
            e[k] = round(float(v), 1)
    return e


def shape(textures, elements):
    return {"textureWidth": 16, "textureHeight": 16, "textures": textures, "elements": elements}


def shape_tall(textures, elements, th=32):
    return {"textureWidth": 16, "textureHeight": th, "textures": textures, "elements": elements}


def count(els):
    return sum(1 + count(e.get("children", [])) for e in els)


def write_json(path, d, comment, inside=False):
    """inside: the comment goes after the first brace. A file that starts with one cannot be patched (the game's JSON patcher takes the comment
    for the root), and patches/wildcraft-drops.json patches desertplant.json."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        text = json.dumps(d, indent="\t") + "\n"
        f.write("{\n\t// " + comment + text[1:] if inside else "// " + comment + "\n" + text)


def turned(el, yaw, at):
    """Wrap an element in an anchor turned by yaw about the vertical through 'at' (the element's own rotationX then leans it
    toward that yaw: VS applies an element's X rotation after its Y rotation, so both on one element lean every leaf the same way).
    The element's coordinates must be relative to 'at'."""
    return {"name": el["name"] + "-turn", "from": r2(at), "to": r2(at), "rotationOrigin": r2(at), "rotationY": round(yaw % 360, 1),
            "faces": {}, "children": [el]}


def tilt(el, rng, lo, hi, yaw=None):
    """Tilt an element lo..hi degrees off vertical toward yaw (deg)."""
    a = rng.uniform(lo, hi)
    y = rng.uniform(0, 360) if yaw is None else yaw
    el["rotationX"] = round(a * math.cos(math.radians(y)), 1)
    el["rotationZ"] = round(-a * math.sin(math.radians(y)), 1)
    return el


# ---------------------------------------------------------------------------------------------------------------- cholla
def cholla_texture(seed=5):
    """u 0..8 (16 px): live joint skin, olive-green under silver-gold spines; u 8..16, v 0..8: spine sprite (alpha), pale;
    u 8..16, v 8..16: dead joint skin, dark grey-brown with grey spines."""
    t = Tex(32, 32, seed)
    rng = t.rng
    body = [hexc(c) for c in ("#56603a", "#68744a", "#7a8656")]
    spine = [hexc(c) for c in ("#c0b890", "#d4ccaa", "#e4dcc0", "#aca688")]   # silver-gold
    dead = [hexc(c) for c in ("#4a443a", "#5a5246", "#6c6252")]     # r1 batch 7: a step lighter (the near-black trunk read as a hole)
    dspine = [hexc(c) for c in ("#8a8474", "#a09a88")]

    def live(x, y):
        rib = (x + (y // 3) % 2) % 3 == 0          # tubercle rows
        c = body[2 if rib else rng.integers(0, 2)]
        if rng.random() < 0.38:
            c = spine[rng.integers(0, 4)]
        if y % 10 == 9:                              # faint joint constriction
            c = c * 0.8
        return c
    t.fill(0, 0, 16, 32, live)

    def spr(x, y):                                   # sparse spines: denser toward the sprite's left and right edges
        edge = min(x, 15 - x)
        p = 0.42 if edge < 3 else 0.16
        return spine[rng.integers(0, 4)] if rng.random() < p else None
    t.fill(16, 0, 32, 16, spr)

    def dd(x, y):
        c = dead[rng.integers(0, 3)]
        return dspine[rng.integers(0, 2)] if rng.random() < 0.3 else c
    t.fill(16, 16, 32, 32, dd)
    t.jitter(0.05)
    return t.a


def cholla_shape(seed):
    """A dark trunk of 1-2 dead joints, then 4-6 arms of 2-3 live joints, each joint 1.9-2.2 thick and 5.5-7 long, stacked at
    15-40 degrees; every live joint inside two crossed spine planes; two dead joints off the lower trunk. 1.2-1.5 blocks tall."""
    rng = np.random.default_rng(seed)
    n = [0]
    T = "cholla"

    def skin(dead):
        u0 = 8.0 if dead else 0.0
        v0 = 8.0 if dead else 0.0

        def uv(f, w, h):
            uu = u0 + rng.uniform(0, max(0, 8 - min(w, 8)))
            vv = v0 + rng.uniform(0, max(0, (8 if dead else 16) - min(h, 8 if dead else 16)))
            return [uu, vv, uu + min(w, 8), vv + min(h, 8 if dead else 16)]
        return uv

    def joint(depth, L, t, dead=False, yaw=None):
        n[0] += 1
        kids = []
        if depth > 0:
            k = rng.integers(1, 3)
            for i in range(k):
                kids.append(joint(depth - 1, L * rng.uniform(0.85, 1.0), t * rng.uniform(0.92, 1.0)))
        # child joints start at this joint's top centre (child coordinates are relative to this joint's 'from')
        for c in kids:
            ct = c["to"][0] - c["from"][0]
            cl = c["to"][1] - c["from"][1]
            c["from"] = r2([t / 2 - ct / 2, L - 0.5, t / 2 - ct / 2])
            c["to"] = r2([t / 2 + ct / 2, L - 0.5 + cl, t / 2 + ct / 2])
            c["rotationOrigin"] = r2([t / 2, L - 0.5, t / 2])
        if not dead:   # the spine fuzz: two crossed planes through the joint's axis, 1 unit wider than it on each side
            w = t + 2.0
            for yaw2 in (45, 135):
                kids.append(plane(f"spines{n[0]}-{yaw2}", t / 2, -0.4, t / 2, w, L + 0.8, yaw2, T, [8, 0, 8 + min(w, 8), min(L + 0.8, 8)]))
        e = box(f"joint{n[0]}", [0, 0, 0], [t, L, t], T, skin(dead), origin=[t / 2, 0, t / 2], children=kids)
        tilt(e, rng, 15, 40, yaw)
        return e

    # graphics push r1 (coordinator): a short dark woody trunk going up into the joints (teddy-bear cholla: dark lower trunk
    # with dead joints, bright upper joints), 1.2-1.5 blocks; the two fallen joints on the ground read as logs and are gone
    trunk_L = rng.uniform(8.0, 10.0)
    tt = 2.6
    arms = []
    na = int(rng.integers(5, 8))
    y0 = rng.uniform(0, 360)
    for k in range(na):
        a = joint(int(rng.integers(1, 3)), rng.uniform(5.5, 7.0), rng.uniform(1.9, 2.2), yaw=y0 + k * 360 / na + rng.uniform(-25, 25))
        tilt(a, rng, 15, 45, y0 + k * 360 / na)
        oy = trunk_L - 0.6 - (k % 3) * rng.uniform(0.6, 1.4)
        ct = a["to"][0] - a["from"][0]
        cl = a["to"][1] - a["from"][1]
        a["from"] = r2([tt / 2 - ct / 2, oy, tt / 2 - ct / 2])
        a["to"] = r2([tt / 2 + ct / 2, oy + cl, tt / 2 + ct / 2])
        a["rotationOrigin"] = r2([tt / 2, oy, tt / 2])
        arms.append(a)
    # one or two short dead joints hanging off the lower trunk (they stay on the plant for years, dark and drooping)
    for k in range(2):
        d = joint(0, rng.uniform(4.5, 5.5), 2.0, dead=True)
        tilt(d, rng, 50, 70, y0 + 90 + k * 180)
        oy = rng.uniform(2.0, trunk_L - 4.0)
        dl = d["to"][1] - d["from"][1]          # its length, read before 'from' moves (a bug made these joints near zero long)
        d["from"] = r2([tt / 2 - 1.0, oy, tt / 2 - 1.0])
        d["to"] = r2([tt / 2 + 1.0, oy + dl, tt / 2 + 1.0])
        d["rotationOrigin"] = r2([tt / 2, oy, tt / 2])
        arms.append(d)
    upper = box("trunkup", [0, trunk_L / 2, 0], [tt, trunk_L, tt], T, skin(True), origin=[tt / 2, trunk_L / 2, tt / 2])
    trunk = box("trunk", [8 - tt / 2, 0, 8 - tt / 2], [8 + tt / 2, trunk_L / 2, 8 + tt / 2], T, skin(True), origin=[8, 0, 8],
                children=[upper] + arms)     # pixel pass: two boxes, each within the 8-unit dead-skin tile (one was stretched 1.25x)
    trunk["rotationY"] = round(rng.uniform(0, 90), 1)
    fallen = []
    return shape({T: "realworldassets:block/plant/desert/cholla"}, [trunk] + fallen)


# ---------------------------------------------------------------------------------------------------------- prickly pear
def pricklypear_texture(seed=11):
    """u 0..8: pad face, light blue-green with sparse pale areoles and a slightly darker rim; u 8..16 v 0..4: pad edge (as light
    as the face, so a thin pad never reads as a dark slab); u 8..12 v 4..8: fruit (magenta-red); u 12..16 v 4..8: flower (yellow,
    an orange heart); u 8..16 v 8..16: spine sprite.
    Graphics push r1 (coordinator): pads were dark cubes; now thin ovals in vanilla-saturation blue-green."""
    t = Tex(32, 32, seed)
    rng = t.rng
    pad = [hexc(c) for c in ("#62885a", "#709866", "#7ea672", "#90b282")]   # r1 batch 7: lighter and warmer, toward yellow-green (dark teal in game)
    are = hexc("#dcd6b0")

    def face(x, y):
        c = pad[1 + (rng.random() < 0.5)]
        if (x + 2 * (y // 5)) % 7 == 3 and y % 5 == 2:     # sparse areoles on a staggered grid
            return are
        if rng.random() < 0.1:
            c = pad[3]
        if rng.random() < 0.06:
            c = pad[0]
        return c
    t.fill(0, 0, 16, 32, face)
    t.fill(16, 0, 32, 8, lambda x, y: pad[1] if rng.random() < 0.6 else pad[0 if rng.random() < 0.3 else 2])
    t.fill(16, 8, 24, 16, lambda x, y: [hexc("#8a2450"), hexc("#a8305e"), hexc("#c24474")][min(2, (x + y) % 3)])
    t.fill(24, 8, 32, 16, lambda x, y: hexc("#d88a2a") if (x in (3, 4) and y in (3, 4)) else [hexc("#d8b830"), hexc("#e8cc48"), hexc("#f0da6a")][(x * 3 + y) % 3])

    def spr(x, y):
        return [hexc("#d8d0aa"), hexc("#c4bc94")][rng.integers(0, 2)] if (rng.random() < 0.12 and (x + y) % 2 == 0) else None
    t.fill(16, 16, 32, 32, spr)
    t.jitter(0.05)
    return t.a


def pricklypear_shape(seed):
    """A clump wider than tall (about 1-1.3 blocks): 4-6 base pads leaning out of the centre, 1-2 levels of pads on their rims,
    each pad a thin flat oval (five stacked boxes 0.75 thick: 2 px at the texture's density), a few fruit and yellow flowers
    on the top rims."""
    rng = np.random.default_rng(seed)
    T = "pear"
    n = [0]
    TH = 0.75

    def face_uv(f, w, h):
        if f in ("north", "south"):
            uu = rng.uniform(0, max(0, 8 - min(w, 8)))
            vv = rng.uniform(0, max(0, 16 - min(h, 16)))
            return [uu, vv, uu + min(w, 8), vv + min(h, 16)]
        return [8, 0, 8 + min(max(w, 0.5), 8), min(max(h, 0.5), 4)]

    def pad(W, H, depth, cum=0.0):
        """An anchor at the pad's bottom centre (children are relative to it); the oval is five stacked slices."""
        n[0] += 1
        prof = (0.42, 0.8, 1.0, 0.86, 0.5)
        hs = (0.14, 0.2, 0.26, 0.24, 0.16)
        kids = []
        y = 0.0
        for i, (pw, ph) in enumerate(zip(prof, hs)):
            w = W * pw
            kids.append(box(f"pad{n[0]}{'abcde'[i]}", [-w / 2, y, -TH / 2], [w / 2, y + H * ph, TH / 2], T, face_uv))
            y += H * ph
        # fruit and flowers sit on the upper rim (the outline of slices d and e)
        for k in range(int(rng.integers(0, 2)) + (1 if depth == 0 and rng.random() < 0.4 else 0)):    # fruit mostly on the outer pads
            side = rng.uniform(-1, 1)
            x = side * W * (0.22 if abs(side) < 0.5 else 0.36)
            yy = H - 0.3 if abs(side) < 0.5 else H * 0.84 - 0.3
            u0 = 12 if rng.random() < 0.45 else 8      # pixel pass: uv the size of each face (texels were 0.8x / 1.2x)
            kids.append(box(f"fruit{n[0]}-{k}", [x - 0.5, yy, -0.5], [x + 0.5, yy + 1.3, 0.5], T,
                            lambda f, w, h, u0=u0: [u0, 4, u0 + w, 4 + h]))
        if depth > 0:
            # r1 batch 10 (coordinator: a narrow V): child pads chained off the side rims, leaning well outward, some turned square
            # to the pad (rotationY near 90) so a clump shows pad faces from every side and spreads wider than tall
            side = 1
            for k in range(int(rng.integers(1, 3))):
                mag = rng.uniform(35, 58)
                if k == 0:     # the side whose lean keeps the chain's summed lean within 70 degrees (one-way chains curled into rings)
                    sides = [sd for sd in (1, -1) if abs(cum - sd * mag) <= 70] or [1 if cum > 0 else -1]
                    side = sides[int(rng.integers(0, len(sides)))]
                else:
                    side = -side
                x = side * rng.uniform(0.18, 0.34) * W
                yy = H * rng.uniform(0.62, 0.86)
                c = pad(W * rng.uniform(0.75, 0.92), H * rng.uniform(0.75, 0.92), depth - 1, cum - side * mag)
                c["from"] = c["to"] = c["rotationOrigin"] = r2([x, yy, 0])
                c["rotationY"] = round(rng.choice([rng.uniform(-30, 30), rng.uniform(70, 110) * side]), 1)
                c["rotationZ"] = round(-side * mag, 1)        # lean away from the middle
                kids.append(c)
        return {"name": f"anchor{n[0]}", "from": [0, 0, 0], "to": [0, 0, 0], "rotationOrigin": [0, 0, 0], "faces": {}, "children": kids}

    els = []
    nb = int(rng.integers(3, 5))
    y0 = rng.uniform(0, 360)
    for k in range(nb):
        W, H = rng.uniform(6.0, 7.5), rng.uniform(7.0, 8.5)   # r1 batch 6: bigger, standing up more (0.8 block in game)
        p = pad(W, H, 3 if k == 0 else 2)
        a = y0 + k * 360 / nb + rng.uniform(-20, 20)
        r = rng.uniform(1.0, 3.0)
        p["from"] = p["to"] = p["rotationOrigin"] = r2([0, 0, r])
        p["rotationX"] = round(rng.uniform(14, 34), 1)          # base pads lean out; the chained pads make the width          # leaning well out from the clump's centre: wider than tall
        p["rotationY"] = round(rng.uniform(-35, 35), 1)
        p["rotationZ"] = round(rng.uniform(-20, 20), 1)
        els.append(turned(p, 90 - a, [8, 0, 8]))
    return shape({T: "realworldassets:block/plant/desert/pricklypear"}, els)


# ---------------------------------------------------------------------------------------------------------------- agave
def agave_texture(seed=14):
    """u 0..8: leaf face, blue-grey, lighter toward the middle, a darker base; u 8..10: leaf margin with dark teeth;
    u 10..12 v 0..4: dark tip spine; u 8..16 v 8..16: leaf underside (greener)."""
    t = Tex(32, 32, seed)
    rng = t.rng
    leaf = [hexc(c) for c in ("#5c7672", "#6e8a84", "#82a096", "#98b4a8")]

    def face(x, y):
        k = 1 + (rng.random() < 0.45) + (y < 12 and rng.random() < 0.3)
        if 5 <= x <= 10 and rng.random() < 0.6:
            k = min(3, k + 1)
        elif (x < 2 or x > 13) and rng.random() < 0.6:     # r1 batch 8: darker margins, lighter middle (more value contrast)
            k = max(0, k - 1)
        if y > 26:
            k = 0
        if y < 2 and 4 <= x <= 11:      # the dark terminal spine where a tip segment maps v 0
            return hexc("#3a2c20")
        return leaf[k]
    t.fill(0, 0, 16, 32, face)

    def margin(x, y):
        if y % 4 == 0:
            return hexc("#3a2e22")
        return leaf[1] if x == 0 else leaf[2]
    t.fill(16, 0, 20, 32, margin)
    t.fill(20, 0, 24, 8, lambda x, y: [hexc("#2e241c"), hexc("#4a3a2a")][(x + y) % 2])
    t.fill(16, 16, 32, 32, lambda x, y: [hexc("#5a7462"), hexc("#688270"), hexc("#7a9480")][rng.integers(0, 3)])
    t.jitter(0.05)
    return t.a


def agave_shape(seed):
    rng = np.random.default_rng(seed)
    T = "agave"
    n = [0]

    def face_uv(f, w, h):
        if f in ("up", "north"):
            uu = rng.uniform(0, max(0, 8 - min(w, 8)))
            return [uu, 2, uu + min(w, 8), 2 + min(h, 14)]
        if f in ("east", "west"):
            return [8, 0, 8 + min(w, 2), min(h, 16)]
        return [8, 8, 8 + min(w, 8), 8 + min(h, 8)]

    def leaf(L, W):
        """A leaf along +y, flat (1.2 thick in z): three boxes tapering, the last with the dark tip; returns the base box."""
        n[0] += 1
        segs = [(W, L * 0.4), (W * 0.7, L * 0.35), (W * 0.38, L * 0.25)]
        prev = None
        root = None
        y = 0.0
        th = [1.6, 1.1, 0.7]     # r1 batch 8: thicker leaf bases
        for i, (w, l) in enumerate(segs):
            # each segment relative to the previous one's 'from'
            if prev is None:
                frm, to, org = [-w / 2, 0, -th[i] / 2], [w / 2, l, th[i] / 2], [0, 0, 0]
            else:
                pw = segs[i - 1][0]
                frm = [pw / 2 - w / 2, segs[i - 1][1], th[i - 1] / 2 - th[i] / 2]
                to = [pw / 2 + w / 2, segs[i - 1][1] + l, th[i - 1] / 2 + th[i] / 2]
                org = [pw / 2, segs[i - 1][1], th[i - 1] / 2]
            uvf = face_uv if i < 2 else (lambda f, w2, h2: [0, 0, min(w2, 8), min(h2, 8)] if f in ("up", "north", "south") else face_uv(f, w2, h2))
            e = box(f"leaf{n[0]}-{i}", frm, to, T, uvf, origin=org)
            if i > 0:
                e["rotationX"] = round(rng.uniform(4, 10), 1)     # the leaf curves a little outward
            if prev is None:
                root = e
            else:
                prev["children"] = [e]
            prev = e
        return root

    els = []
    nl = int(rng.integers(14, 19))
    for k in range(nl):
        ring = k / nl
        L = rng.uniform(12.5, 15.5) * (0.75 if k % 3 == 0 else 1.0)     # graphics push r1: bigger (was 7.5-10 x 2.2-2.8; batch 10 a step more)
        W = rng.uniform(2.8, 3.4)
        e = leaf(L, W)
        yaw = k * 137.5 + rng.uniform(-8, 8)                      # golden angle, like a real rosette
        out = rng.uniform(45, 70) if k % 2 else rng.uniform(12, 32)   # graphics push r1: the inner leaves stand up more (was 18-40)
        # at the centre, leaning outward (rotationX tips +y toward +z) inside an anchor turned to its yaw
        e["from"] = r2([-W / 2, 0, -0.8])
        e["to"] = r2([W / 2, L * 0.4, 0.8])
        e["rotationOrigin"] = [0, 0, 0]
        e["rotationX"] = round(out, 1)
        els.append(turned(e, yaw, [8, 0.3, 8]))
    return shape({T: "realworldassets:block/plant/desert/agave"}, els)


# ---------------------------------------------------------------------------------------------------------- Mojave yucca
def yucca_texture(seed=13):
    """u 0..8: trunk under dead leaves, grey-brown fibrous; u 8..16 v 0..8: dead leaf skirt sprite (alpha, hanging straw
    strokes); u 8..12 v 8..16: live leaf, yellow-green with a lighter edge; u 12..14 v 8..12: leaf tip, brown."""
    t = Tex(32, 32, seed)
    rng = t.rng
    trunk = [hexc(c) for c in ("#4a3e30", "#5e4e3a", "#74624a", "#8a7658")]
    t.fill(0, 0, 16, 32, lambda x, y: trunk[min(3, (1 if (x + y // 2) % 3 else 2) + (rng.random() < 0.2) - (rng.random() < 0.2))])
    skirt = [hexc(c) for c in ("#7a6a4c", "#8e7c5a", "#a4916c", "#6a5a40")]
    cols = {}

    def sk(x, y):
        if x not in cols:
            cols[x] = (rng.random() < 0.75, rng.integers(10, 17))
        on, ln = cols[x]
        return skirt[rng.integers(0, 4)] if (on and y < ln) else None
    t.fill(16, 0, 32, 16, sk)
    live = [hexc(c) for c in ("#6c6c32", "#7a7a3c", "#888846", "#767e58")]   # r1 batch 12: a touch more yellow-olive (rendered darker green in game)
    tip = [hexc("#969460"), hexc("#a4a06a")]

    def lv(x, y):        # v 8..16 of the leaf runs tip (top) to base; the top 5 px are the lighter, yellower tip
        if y < 5:
            return tip[rng.integers(0, 2)] if y < 3 or rng.random() < 0.5 else live[2]
        return live[3] if x in (0, 7) and rng.random() < 0.4 else live[rng.integers(0, 3)]
    t.fill(16, 16, 24, 32, lv)
    t.fill(24, 16, 28, 24, lambda x, y: [hexc("#6a5a3a"), hexc("#806a44")][(x + y) % 2])
    t.jitter(0.05)
    return t.a


def yucca_shape(seed):
    rng = np.random.default_rng(seed)
    T = "yucca"
    n = [0]

    def trunk_uv(f, w, h):
        uu = rng.uniform(0, max(0, 8 - min(w, 8)))
        vv = rng.uniform(0, max(0, 16 - min(h, 16)))
        return [uu, vv, uu + min(w, 8), vv + min(h, 16)]

    def leaf_uv(f, w, h):
        if f in ("up", "down"):
            return [12, 8, 12 + min(w, 2), 8 + min(h, 2)]
        return [8, 8, 8 + min(w, 4), 8 + min(h, 8)]

    def head(cx, base_y, cz, height, nmul=1.0):
        """A trunk segment from base_y, the skirt planes around its upper part, the leaf rosette on top."""
        n[0] += 1
        tw = rng.uniform(2.4, 3.0)
        kids = []
        # skirt: four crossed planes hanging from the top, a little wider than the trunk
        # r1 batch 10: overlapping tiers every 5.5 units from the crown to the ground, so the skirt is continuous (a gap showed in game)
        tiers = []
        y0 = height - 9.5
        while y0 > -1.5:
            tiers.append((max(0.0, y0), 9 if y0 > 0 else 9 + y0))
            y0 -= 5.5
        for yaw in (0, 45, 90, 135):
            for j, (y0, hh) in enumerate(tiers):
                ww = tw + 4.4 - min(j, 3) * 0.6
                kids.append(plane(f"skirt{n[0]}-{yaw}-{j}", tw / 2, y0, tw / 2, ww, hh, yaw + j * 22, T, [8, 0, 8 + min(ww, 8), min(hh, 8)]))
        # rosette: stiff dagger leaves from the trunk top, upright in the middle, spreading lower down
        # r1 batch 10 (coordinator): 2-3x the leaves, narrow (1-1.2 px) stiff daggers tapering to a lighter point, mostly up and out
        nl = int(rng.integers(95, 116) * nmul)     # two-headed plants: 0.6 a head (element budget)
        for k in range(nl):
            inner = k < nl // 5             # short, near-upright inner leaves fill the middle
            L = rng.uniform(4.5, 6.0) if inner else rng.uniform(7.0, 8.5)
            w = 0.55
            # a dagger: a base box and a narrower tip box (child, relative to the base's 'from') that carries the light tip pixels;
            # pixel pass: base at most 5.5 and tip at most 3 long, their tiles' sizes (longer leaves stretched the texels)
            lb = L - min(3.0, L * 0.4)
            tipb = box(f"leaf{n[0]}-{k}t", [w / 2 - 0.16, lb, w / 2 - 0.16], [w / 2 + 0.16, L, w / 2 + 0.16], T,
                       lambda f, ww, hh: [8 + 1, 8, 8 + 1 + min(ww, 1), 8 + min(hh, 3)])
            el = box(f"leaf{n[0]}-{k}", [-w / 2, 0, -w / 2], [w / 2, lb, w / 2], T,
                     lambda f, ww, hh: [8 + 2, 10.5, 8 + 2 + min(ww, 2), 10.5 + min(hh, 5.5)], origin=[0, 0, 0], children=[tipb])
            low = k >= nl * 9 // 10         # only a tenth point down and out (the head is a rosette, not a pom-pom)
            el["rotationX"] = round(rng.uniform(0, 18) if inner else (rng.uniform(18, 48) if k < nl * 6 // 10 else (rng.uniform(48, 78) if not low else rng.uniform(85, 110))), 1)
            kids.append(turned(el, k * 137.5, [tw / 2, height - (2.2 if low else 1.0), tw / 2]))
        # pixel pass: the trunk in boxes at most 16 tall, the trunk tile's height (one box stretched its texels up to 1.9x)
        nseg = int(math.ceil(height / 16.0))
        segs = [box(f"trunk{n[0]}s{i}", [0, height * i / nseg, 0], [tw, height * (i + 1) / nseg, tw], T, trunk_uv,
                    origin=[tw / 2, height * i / nseg, tw / 2]) for i in range(1, nseg)]
        t = box(f"trunk{n[0]}", [cx - tw / 2, base_y, cz - tw / 2], [cx + tw / 2, base_y + height / nseg, cz + tw / 2], T, trunk_uv,
                origin=[cx, base_y, cz], children=segs + kids)
        return t

    els = []
    if rng.random() < 0.55:
        h = rng.uniform(22, 30)
        e = head(8, 0, 8, h)
        tilt(e, rng, 2, 8)
        els.append(e)
    else:
        for k in range(2):
            h = rng.uniform(20, 27) * (1.0 if k == 0 else 0.8)
            e = head(8 + (k * 2 - 1) * 1.4, 0, 8 + rng.uniform(-1, 1), h, 0.6)
            tilt(e, rng, 8, 18, 90 if k else 270)
            els.append(e)
    return shape({T: "realworldassets:block/plant/desert/mojaveyucca"}, els)


# -------------------------------------------------------------------------------------------------------------- ocotillo
def ocotillo_texture(seed=12):
    """32 x 64 (textureHeight 32 units): u 0..3 (6 px): lower whip, grey cane with small green leaves on both sides; u 3..6: upper
    whip, thinner, leaves, the red flower spike in its top 6 units."""
    t = Tex(32, 64, seed)
    rng = t.rng
    cane = [hexc(c) for c in ("#948e76", "#a8a48a", "#bab69c")]
    leaf = [hexc(c) for c in ("#5e8a36", "#6e9a3e", "#82ac4a")]
    red = [hexc(c) for c in ("#b8261a", "#d4381e", "#e85a2a")]
    for x0, upper in ((0, False), (6, True)):
        for y in range(64):
            cx = x0 + 3 - (1 if (upper and y < 20) else 0)
            for dx in ((0,) if upper else (0, 1)):
                t.put(cx - 1 + dx + (0 if upper else 0), y, cane[rng.integers(0, 3)])
            if y % 6 == 0 and (not upper or y > 7):
                s = -1 if (y // 3) % 2 else 1
                t.put(cx + (s if s > 0 else -2), y, leaf[rng.integers(0, 3)])
                if rng.random() < 0.25:
                    t.put(cx + (2 * s if s > 0 else -3), y - 1, leaf[2])
            if upper and y < 5:      # flower spike: a short, sparse red panicle at the cane top
                for dx in (-1, 1):
                    if rng.random() < 0.45 - 0.08 * y:
                        t.put(cx - 1 + dx, y, red[rng.integers(0, 3)])
    t.jitter(0.05)
    return t.a


def ocotillo_shape(seed):
    rng = np.random.default_rng(seed)
    T = "ocotillo"
    els = []
    nw = int(rng.integers(10, 15))
    for k in range(nw):
        yaw = rng.uniform(0, 360)
        lean = rng.uniform(8, 30)
        L1 = rng.uniform(16, 18)
        L2 = rng.uniform(14, 18)
        # lower segment: two crossed planes 3 units wide on the base; upper segment its child, leaning a little more
        lower_kids = []
        for p, yy in enumerate((0, 90)):
            lower_kids.append(plane(f"w{k}u{p}", 1.5, L1 - 0.3, 1.5, 3, L2, yy, T, [3, 0, 6, L2]))
        uv1 = [0, 32 - L1 if L1 < 32 else 0, 3, 32]
        lw = []
        for p, yy in enumerate((0, 90)):
            lw.append(plane(f"w{k}l{p}", 1.5, 0, 1.5, 3, L1, yy, T, [0, 0, 3, L1]))
        root = {"name": f"whip{k}", "from": [6.5, 0, 6.5], "to": [9.5, 0.01, 9.5], "rotationOrigin": [8, 0, 8], "faces": {},
                "children": lw + lower_kids}
        root["from"] = r2([8 - 1.5 + rng.uniform(-1.5, 1.5), 0, 8 - 1.5 + rng.uniform(-1.5, 1.5)])
        root["to"] = r2([root["from"][0] + 3, 0.01, root["from"][2] + 3])
        root["rotationOrigin"] = r2([root["from"][0] + 1.5, 0, root["from"][2] + 1.5])
        root["rotationX"] = round(lean * math.cos(math.radians(yaw)), 1)
        root["rotationZ"] = round(-lean * math.sin(math.radians(yaw)), 1)
        els.append(root)
    # a woody base crown
    els.append(box("crown", [6.5, 0, 6.5], [9.5, 1.5, 9.5], T, lambda f, w, h: [0, 40, 3, 40 + min(h, 3)]))
    return shape_tall({T: "realworldassets:block/plant/desert/ocotillo"}, els)


# ------------------------------------------------------------------------------------------------------------ blocktypes
def desertplant_block():
    types = ["pricklypear", "ocotillo", "mojaveyucca", "agave"]
    tex = {"pricklypear": "pear", "ocotillo": "ocotillo", "mojaveyucca": "yucca", "agave": "agave"}
    return {
        "code": "desertplant",
        "class": "BlockPlant",
        "variantgroups": [{"code": "type", "states": types}],
        "attributes": {"butterflyFeed": False, "beeFeed": False, "allowOverlays": False, "reinforcable": True, "overrideRandomDrawOffset": 2},
        "creativeinventory": {"general": ["*"], "flora": ["*"]},
        "renderpass": "OpaqueNoCull",
        "drawtype": "JSON",
        "shapeByType": {f"desertplant-{t}": {"base": f"block/plant/desert/{t}1",
                                             "alternates": [{"base": f"block/plant/desert/{t}{i}"} for i in (2, 3)]} for t in types},
        "texturesByType": {f"desertplant-{t}": {tex[t]: {"base": f"block/plant/desert/{t}"}} for t in types},
        "randomDrawOffset": True,
        "randomizeRotations": True,
        "vertexFlagsByType": {"desertplant-ocotillo": {"windMode": "NormalWind", "windData": 1}},
        "blockmaterial": "Plant",
        "sideopaque": {"all": False},
        "sidesolid": {"all": False},
        "replaceable": 900,
        "lightAbsorption": 0,
        "resistance": 0.5,
        "collisionbox": None,
        "selectionboxByType": {
            "desertplant-ocotillo": {"x1": 0.25, "y1": 0, "z1": 0.25, "x2": 0.75, "y2": 1, "z2": 0.75},
            "desertplant-mojaveyucca": {"x1": 0.25, "y1": 0, "z1": 0.25, "x2": 0.75, "y2": 1, "z2": 0.75},
            "*": {"x1": 0.1, "y1": 0, "z1": 0.1, "x2": 0.9, "y2": 0.6, "z2": 0.9}
        },
        "guiTransform": {"rotation": {"x": -25, "y": 45, "z": 0}, "origin": {"x": 0.5, "y": 0.6, "z": 0.5}, "scale": 0.8},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant"},
        "rainPermeable": True,
        # the pear gives its fruit, the ocotillo its canes, and the two fibre plants come up whole (three make a rope)
        "dropsByType": {
            "desertplant-pricklypear": [{"type": "item", "code": "pricklypear", "quantity": {"avg": 1.5, "var": 0.5}},
                                        {"type": "item", "code": "game:plantdebris-leafy", "quantity": {"avg": 1}}],
            "desertplant-ocotillo": [{"type": "item", "code": "game:stick", "quantity": {"avg": 2, "var": 1}}],
            "desertplant-mojaveyucca": [{"type": "block", "code": "desertplant-mojaveyucca"}],
            "desertplant-agave": [{"type": "block", "code": "desertplant-agave"}]},
        "materialDensity": 200,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 5},
        "frostable": True,
    }


def cholla_block():
    return {
        "code": "cholla",
        "class": "BlockPlantDamageOnTouch",
        "behaviors": [{"name": "Unstable"}],
        "attributes": {
            "sprintIntoDamage": 1, "fallIntoDamageMul": 2,
            "immuneCreatures": ["locust-bronze", "locust-corrupt", "drifter-normal", "drifter-deep", "drifter-tainted", "drifter-nightmare",
                                "drifter-corrupt", "drifter-doubleheaded"],
        },
        "shape": {"base": "block/plant/desert/cholla1", "alternates": [{"base": "block/plant/desert/cholla2"}, {"base": "block/plant/desert/cholla3"}]},
        "textures": {"cholla": {"base": "block/plant/desert/cholla"}},
        "drawtype": "JSON",
        "renderpass": "OpaqueNoCull",
        "randomizeRotations": True,
        "creativeinventory": {"general": ["*"], "flora": ["*"]},
        "blockmaterial": "Glass",
        "replaceable": 900,
        "lightAbsorption": 0,
        "resistance": 0.25,
        "sideopaque": {"all": False},
        "sidesolid": {"all": False},
        "collisionbox": None,
        "selectionbox": {"x1": 0.0625, "y1": 0, "z1": 0.0625, "x2": 0.9375, "y2": 1, "z2": 0.9375},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant"},
        "drops": [],
    }


MAKERS = {
    "cholla": (cholla_texture, cholla_shape, (31, 47, 58)),
    "pricklypear": (pricklypear_texture, pricklypear_shape, (61, 62, 63)),
    "agave": (agave_texture, agave_shape, (71, 72, 73)),
    "mojaveyucca": (yucca_texture, yucca_shape, (81, 84, 83)),
    "ocotillo": (ocotillo_texture, ocotillo_shape, (91, 92, 93)),
}


def main():
    only = sys.argv[1:]
    for name, (tf, sf, seeds) in MAKERS.items():
        if only and name not in only:
            continue
        save(tf(), os.path.join(TEX, f"{name}.png"))
        for i, s in enumerate(seeds, 1):
            sh = sf(s)
            write_json(os.path.join(SHP, f"{name}{i}.json"), sh, "made by tools/assets/understory/make_desert3d.py")
            print(f"{name}{i}: {count(sh['elements'])} elements")
    write_json(os.path.join(BT, "desertplant.json"), desertplant_block(),
               "Desert plants as box models in vanilla's cactus idiom (make_desert3d.py): prickly pear, ocotillo, Mojave yucca, agave", inside=True)
    write_json(os.path.join(BT, "cholla.json"), cholla_block(),
               "Teddy-bear and silver cholla (make_desert3d.py): our box model, replaces vanilla's silver torch cactus stand-in")


if __name__ == "__main__":
    main()
