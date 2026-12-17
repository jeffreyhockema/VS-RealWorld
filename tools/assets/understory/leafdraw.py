"""Pixel-art leaf sprites for the understory textures: 64x64 canvases of many small leaves, drawn without antialiasing so they
sit beside vanilla's (4-6 px leaves, 4-5 grey tones, a darker rim and a light top).  Grey leaves (tone is the mean grey; the
game tints them) or baked to a colour by the caller."""
import math
import numpy as np
from PIL import Image, ImageDraw


def _xf(pts, cx, cy, ang, sc=1.0):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + sc * (x * c - y * s), cy + sc * (x * s + y * c)) for x, y in pts]


def ovate(length, width, teeth=0.0, n=16, pointed=0.5):
    """Leaf outline pointing along -y (tip at -length), base at 0."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        along = (1 - math.cos(t)) / 2
        w = width / 2 * math.sin(t) * (1 - pointed * along * along * 0.6) * (1.0 + 0.25 * (1 - along))
        r = 1.0 - teeth * (i % 2)
        pts.append((w * r, -along * length))
    return pts


def maple(radius, lobes=5, depth=0.55, spread=270):
    """Palmate leaf, petiole at (0, 0), heart-shaped notch at the base."""
    pts = [(0, 0)]
    steps = 8 * (lobes - 1)
    for i in range(steps + 1):
        u = i / steps
        a = math.radians(-spread / 2 + spread * u - 90)
        w = 0.5 + 0.5 * math.cos(2 * math.pi * u * (lobes - 1))
        r = radius * (depth + (1 - depth) * w ** 0.8)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def wedge(length, width, lobes=3):
    """Wedge-shaped leaf, narrow at the base (0, 0), a toothed tip at -length (sagebrush, bitterbrush)."""
    pts = [(0, 0), (-width * 0.25, -length * 0.45), (-width / 2, -length * 0.9)]
    for k in range(lobes):
        x = -width / 2 + width * (k + 0.5) / lobes
        pts += [(x - width / lobes * 0.25, -length * 0.9), (x, -length), (x + width / lobes * 0.25, -length * 0.9)]
    pts += [(width / 2, -length * 0.9), (width * 0.25, -length * 0.45)]
    return pts


def jitter(a, seed, amp=11, speck=0.22, speck_amp=24):
    """Hand-painted pixel noise like vanilla's plant textures: every opaque pixel gets its own value (+-amp) and a share get a
    bigger light or dark step, so a leaf is not a flat fill (vanilla leaves have 100-450 distinct colours, ours had 10-20)."""
    rng = np.random.default_rng(seed + 991)
    o = a.copy()
    m = o[..., 3] > 40
    n = rng.integers(-amp, amp + 1, size=m.shape).astype(float)
    big = rng.random(m.shape) < speck
    n[big] += rng.choice([-speck_amp, speck_amp], size=int(big.sum()))
    for c in range(3):
        o[..., c] = np.where(m, np.clip(o[..., c] + n + rng.integers(-2, 3, size=m.shape), 20, 235), o[..., c])
    return o


# wild grape leaves (round 2 batch 10): # rim/shade, x blade, M vein (darker), h highlight, | petiole
# batch 11 (rig6: the 6-7 px leaves still read as small ovals): 9-11 px leaves, three pointed lobes with open sinuses
GRAPE = [
    [".....#.....", "#...#x#...#", "##..xhx..##", "#x#.xMx.#x#", ".xx#xMx#xx.", ".xxMxMxMxx.", "..xxMMMxx..", ".#xxxMxxx#.",
     "..#xx.xx#..", ".....|....."],
    ["....#......", ".#.#xh#..#.", "#x.xxMx.#x.", "#xhxxMxxxx#", ".xxMxMxMxx.", ".#xxMMMxx#.", "..#xxMxx#..", "...#x.x#...",
     ".....|....."],
    ["....#....", "#..#x#..#", "#x.xhx.x#", ".xxxMxxx.", ".xMxMxMx.", "..xMMMx..", ".#xx.xx#.", "....|...."],
]


def draw_leaves(kind, seed, tone=140, count=None, scale=1.0, size=64, calm=1.0, top=12, bot=None):
    """top: the highest leaf centre (px from the tile top). Vanilla's blueberry keeps its leaves below ~24, so the bush
    has no lone leaves standing out above it."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cap = int(tone * 1.4)

    def blade(pts, base=None):
        """A leaf: one of 4-5 tones, a darker rim and a light pixel near the tip."""
        v = int(np.clip((base or tone) + int(calm * rng.choice([-34, -17, 0, 14, 28])), 35, cap))
        rim = int(np.clip(v * 0.80, 25, 255))   # soft rim: vanilla's leaves have no dark outline
        d.polygon(pts, fill=(v, v, v, 255), outline=(rim, rim, rim, 255))
        return v

    def vein(a, b, v, delta=-35):
        w = int(np.clip(v + delta, 25, 255))
        d.line([a, b], fill=(w, w, w, 255))

    n = count or {"holly": 7, "trifoliate": 10, "maple5": 9, "maple7": 5, "round": 40, "ellipse": 16, "toothed": 28,
                  "small": 44, "broad": 34, "wedge": 38, "thread": 36, "broom": 16, "sagetuft": 60, "grape": 14}[kind]
    for i in range(n):
        cx, cy = rng.uniform(9, size - 9), rng.uniform(top, size - 6 if bot is None else bot)   # bot (round 2): the lowest leaf centre, to hold leaves at the top of a bush   # pass 4: not at the tile edge (lone leaves floated off the bush)
        ang = rng.uniform(0, 2 * math.pi)
        s = scale * rng.uniform(0.85, 1.15)
        if kind == "holly":          # pinnate compound leaf, spiny leaflets (Oregon grape)
            rach = 12 * s
            for k in range(3):
                t = (k + 1) / 4
                for side in (-1, 1):
                    a = ang + side * math.radians(62)
                    ox = cx + math.cos(ang - math.pi / 2) * rach * t
                    oy = cy + math.sin(ang - math.pi / 2) * rach * t
                    blade(_xf(ovate(5.2 * s, 3.2 * s, teeth=0.3, n=12, pointed=0.9), ox, oy, a))
            end = (cx + math.cos(ang - math.pi / 2) * rach, cy + math.sin(ang - math.pi / 2) * rach)
            blade(_xf(ovate(6 * s, 3.6 * s, teeth=0.3, n=12, pointed=0.9), end[0], end[1], ang))
            d.line([(cx, cy), end], fill=(int(tone * 0.55),) * 3 + (255,))
        elif kind == "trifoliate":   # three toothed leaflets (salmonberry)
            for da in (-40, 0, 40):
                a = ang + math.radians(da)
                lp = ovate(6.5 * s * (1.2 if da == 0 else 0.95), 3.8 * s, teeth=0.2, n=12, pointed=0.8)
                ox, oy = cx + math.cos(ang - math.pi / 2), cy + math.sin(ang - math.pi / 2)
                v = blade(_xf(lp, ox, oy, a))
                vein((ox, oy), (ox + math.cos(a - math.pi / 2) * 5 * s, oy + math.sin(a - math.pi / 2) * 5 * s), v)
        elif kind in ("maple5", "maple7"):   # thimbleberry / devil's club
            lobes = 5 if kind == "maple5" else 7
            R = (6.5 if kind == "maple5" else 9.5) * s
            v = blade(_xf(maple(R, lobes, 0.62 if kind == "maple5" else 0.7), cx, cy, ang))
            for k in range(lobes):
                a = ang + math.radians(-135 + 270 * k / (lobes - 1) - 90)
                vein((cx, cy), (cx + R * 0.7 * math.cos(a), cy + R * 0.7 * math.sin(a)), v, -40)
                if kind == "maple7":   # spines on the veins
                    d.point([(cx + R * 0.45 * math.cos(a), cy + R * 0.45 * math.sin(a))], fill=(min(cap, 235),) * 3 + (255,))
        elif kind == "round":        # manzanita: round to ovate, glossy, smooth margin
            v = blade(_xf(ovate(5.4 * s, 4.4 * s, n=14, pointed=0.1), cx, cy, ang))
            hx, hy = _xf([(-1.0, -3.0)], cx, cy, ang)[0]
            d.point([(hx, hy)], fill=(min(v + 40, cap),) * 3 + (255,))
        elif kind == "ellipse":      # rhododendron / ceanothus: larger oval, glossy
            v = blade(_xf(ovate(10 * s, 5 * s, n=16, pointed=0.5), cx, cy, ang))
            vein((cx, cy), _xf([(0, -8.5)], cx, cy, ang)[0], v, -40)
            hx, hy = _xf([(-1.2, -6)], cx, cy, ang)[0]
            d.point([(hx, hy)], fill=(min(v + 40, cap),) * 3 + (255,))
        elif kind == "toothed":      # oceanspray / salal: ovate, toothed
            v = blade(_xf(ovate(6.5 * s, 3.8 * s, teeth=0.18, n=16, pointed=0.6), cx, cy, ang))
            vein((cx, cy), _xf([(0, -5.5)], cx, cy, ang)[0], v, -35)
        elif kind == "broad":        # salal: broad, leathery egg-shaped leaves with a pointed tip, fine teeth
            v = blade(_xf(ovate(7.6 * s, 5.0 * s, teeth=0.1, n=18, pointed=0.7), cx, cy, ang))
            vein((cx, cy), _xf([(0, -6.2)], cx, cy, ang)[0], v, -30)
            hx, hy = _xf([(-1.2, -4.5)], cx, cy, ang)[0]
            d.point([(hx, hy)], fill=(min(v + 30, cap),) * 3 + (255,))
        elif kind == "small":        # snowberry: small round-oval, entire
            blade(_xf(ovate(4.0 * s, 3.2 * s, n=12, pointed=0.1), cx, cy, ang))
        elif kind == "sagetuft":     # round 2 (big sagebrush): a tuft of 6-9 tiny three-tipped leaves, 2-3 px each, massed
            for _ in range(int(rng.integers(6, 10))):
                lx, ly = int(round(cx + rng.normal(0, 2.6 * s))), int(round(cy + rng.normal(0, 2.2 * s)))
                v = int(np.clip(tone + int(calm * rng.choice([-30, -14, 0, 12, 24])), 35, cap))
                d.point([(lx, ly), (lx, ly - 1)], fill=(v, v, v, 255))
                tip = min(cap, v + 18)
                d.point([(lx - 1, ly - 2), (lx, ly - 2), (lx + 1, ly - 2)][:3 if rng.random() < 0.7 else 2], fill=(tip, tip, tip, 255))
                if rng.random() < 0.3:
                    dk = int(v * 0.7)
                    d.point([(lx + 1, ly)], fill=(dk, dk, dk, 255))
        elif kind == "grape":        # round 2 batch 10 (wild grape): a hand-set 6-7 px palmate leaf, lobed, notched at the petiole
            sprite = GRAPE[int(rng.integers(len(GRAPE)))]
            v = int(np.clip(tone + int(calm * rng.choice([-30, -14, 0, 12, 24])), 35, cap))
            flip, turn = rng.random() < 0.5, int(rng.integers(0, 4)) if rng.random() < 0.45 else 0
            g = np.array([list(r) for r in sprite])
            g = np.rot90(g[:, ::-1] if flip else g, turn)
            h, w = g.shape
            x0, y0 = int(cx) - w // 2, int(cy) - h // 2
            for r in range(h):
                for q in range(w):
                    ch = g[r, q]
                    if ch == ".":
                        continue
                    val = {"#": v * 0.8, "x": v, "M": v * 0.72, "h": min(cap, v + 26), "|": v * 0.6}[ch]
                    d.point([(x0 + q, y0 + r)], fill=(int(val),) * 3 + (255,))
            if rng.random() < 0.3:    # a tendril: a 1 px curl off the leaf
                tx, ty = x0 + (w if rng.random() < 0.5 else -1), y0 + int(rng.integers(0, h))
                dx = 1 if tx > x0 else -1
                for k, (ax, ay) in enumerate(((dx, 0), (dx, -1), (dx, 0), (0, -1), (-dx, -1), (-dx, 0), (0, 1))[:int(rng.integers(4, 8))]):
                    tx, ty = tx + ax, ty + ay
                    d.point([(tx, ty)], fill=(int(v * 0.68),) * 3 + (255,))
        elif kind == "wedge":        # sagebrush (larger), bitterbrush (scale < 1): three-lobed tip
            blade(_xf(wedge(6.0 * s, 3.6 * s), cx, cy, ang))
        elif kind == "thread":       # rabbitbrush: erect felted stems with threadlike leaves
            x0, y0 = cx, size - 1 - rng.uniform(0, 4)
            a = rng.uniform(-0.35, 0.35)
            ln = rng.uniform(14, 26) * s
            for t in range(int(ln)):
                x, y = x0 + a * t, y0 - t
                v = int(np.clip(tone + rng.choice([-20, 0, 15, 30]), 40, cap))
                d.point([(int(round(x)), int(round(y)))], fill=(v, v, v, 255))
                if t > 4 and t % 3 == 0:
                    for side in (-1, 1):
                        for u in range(1, 4):
                            d.point([(int(round(x + side * u)), int(round(y - u // 2)))], fill=(int(tone * 0.9),) * 3 + (255,))
        elif kind == "broom":        # Scotch broom: slim angled green stems with a few tiny three-part leaves
            x0, y0 = cx, size - 1 - rng.uniform(0, 5)
            a = rng.uniform(-0.45, 0.45)
            ln = rng.uniform(16, 30) * s
            for t in range(int(ln)):
                x, y = x0 + a * t, y0 - t
                d.point([(int(round(x)), int(round(y)))], fill=(tone, tone, tone, 255))
                d.point([(int(round(x)) + 1, int(round(y)))], fill=(int(tone * 0.75),) * 3 + (255,))
                if t > 5 and t % 5 == 0:
                    for dx, dy in ((-2, -1), (2, -1), (0, -2)):
                        d.point([(int(round(x)) + dx, int(round(y)) + dy)], fill=(min(cap, tone + 25),) * 3 + (255,))
    return jitter(np.asarray(im, dtype=float), seed, amp=int(11 * max(calm, 0.6)), speck=0.22 * calm, speck_amp=int(24 * max(calm, 0.6)))
