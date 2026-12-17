"""Forbs graphics push r1: hand-drawn 32x48 tiles with each species' real silhouette, replacing the recoloured vanilla herb
sprites for balsamroot, desert marigold, star-thistle, mustard, goldfields, desert lily and phlox, and adding palmate basal
leaves to the lupine spikes. Run after make_textures.py and make_p2.py (it overwrites those tiles):
  tools/.venv/Scripts/python.exe tools/assets/understory/make_forbs.py
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_textures as mt
from make_textures import Canvas, TEX, VT, save, load, hexrgb, ramp
import leafdraw
from PIL import Image

W, H = 32, 48


def disc(c, x, y, r, col, k=1.0):
    for dy in range(-int(r) - 1, int(r) + 2):
        for dx in range(-int(r) - 1, int(r) + 2):
            if dx * dx + dy * dy <= r * r + 0.3:
                c.put(x + dx, y + dy, col, k)


def ray_head(c, x, y, r, ray, center, rng, n=None):
    """Sunflower-type head seen from the side: a ring of rays round a darker centre."""
    n = n or int(6 + r * 3)
    for i in range(n):
        a = 2 * np.pi * i / n
        for rr in np.arange(r * 0.5, r + 0.5, 0.5):
            c.put(x + np.cos(a) * rr, y + np.sin(a) * rr * 0.8, ray, rng.uniform(0.9, 1.08))
    disc(c, x, y, max(r * 0.45, 1), center)


def stalk(c, x0, y0, x1, y1, cols):
    n = int(max(abs(x1 - x0), abs(y1 - y0)))
    for i in range(n + 1):
        t = i / max(n, 1)
        c.put(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, cols[i % len(cols)])


def blade(c, bx, by, ang, ln, wd, cols, shape="lance"):
    """A leaf of length ln rising from (bx, by) at ang off vertical; shape lance, arrow (broad base, pointed tip) or strap (wavy)."""
    ca, sa = np.sin(ang), -np.cos(ang)
    for i in range(int(ln * 3)):
        t = i / (ln * 3)
        if shape == "arrow":
            w = wd * (1 - t) ** 0.9 * (0.55 + 0.45 * np.sin(min(t * 3.2, np.pi / 2)))
        elif shape == "strap":
            w = wd * (1 - t ** 3)
        else:
            w = wd * np.sin(np.pi * t ** 0.8)
        wob = np.sin(t * 7) * 1.6 if shape == "strap" else 0.0
        cx, cy = bx + ca * ln * t - sa * wob, by + sa * ln * t + ca * wob
        w /= 2
        for s in np.linspace(-w, w, max(int(w * 4), 2)):
            c.put(cx - sa * s, cy + ca * s, cols[0 if s < -w * 0.3 else (2 if s > w * 0.3 else 1)])
        if shape != "strap" or i % 2:
            c.put(cx, cy, cols[3])


def dim(a, leaf=0.68, flower=0.8):
    """Untinted tiles render about 1.4x brighter in game than in the file (graphics r1 in-game check: leaves read white or mint
    beside vanilla's tinted ones), so baked greens and silvers are darkened here, and saturated flower colours a little."""
    o = a.copy()
    h, s, v = mt._hsv(a)
    m = a[..., 3] > 40
    isleaf = m & (h > 40) & (h < 190) & (s < 0.75) & (v < 0.93) & ~((s > 0.45) & (h < 75)) & ~((v > 0.78) & (h < 75))
    isflow = m & ~isleaf & (s > 0.4)
    o[..., :3] = np.where(isleaf[..., None], a[..., :3] * leaf, np.where(isflow[..., None], a[..., :3] * flower, a[..., :3]))
    return o


def finish(c, seed, amp=4):
    a = c.a if hasattr(c, "a") else c
    return leafdraw.jitter(dim(a), seed, amp=amp, speck=0.05, speck_amp=8)


def split_leaf(a):
    """Pure-grey opaque pixels are foliage: they go to the stem tile (grey, tinted by the climate and season like vanilla's leaf
    and stem tiles); everything coloured stays on the baked flower tile."""
    m = (a[..., 3] > 0) & (a[..., 0] == a[..., 1]) & (a[..., 1] == a[..., 2])
    leaf = np.where(m[..., None], a, 0.0)
    flower = np.where(m[..., None], 0.0, a)
    return flower, leaf


SILVER = ("balsamroot", "desertmarigold", "starthistle")


def silver_fuzz(fl, lf, seed):
    """Woolly silver foliage: a third of the lighter leaf pixels become baked pale grey-green fuzz on the (untinted) flower tile, so the
    tinted green is veiled in grey and the plant reads grey-green, not plain green."""
    rng = np.random.default_rng(seed + 300)
    m = lf[..., 3] > 0
    lightish = m & (lf[..., 0] >= np.median(lf[..., 0][m]))
    pick = lightish & (rng.random(m.shape) < 0.42)
    fuzz = np.array([172.0, 178.0, 152.0]) * 0.8
    fl = fl.copy(); lf = lf.copy()
    fl[pick] = np.append(fuzz * rng.uniform(0.9, 1.1, size=(int(pick.sum()), 1)), 255.0) if False else 0
    for y, x in zip(*np.nonzero(pick)):
        fl[y, x] = [*(fuzz * rng.uniform(0.9, 1.1)), 255.0]
        lf[y, x] = 0
    return fl, lf


def both(name, fn):
    for side, seed in (("a", 1), ("b", 2)):
        fl, lf = split_leaf(fn(seed).a)
        if name in SILVER:
            fl, lf = silver_fuzz(fl, lf, seed)
        save(leafdraw.jitter(dim(fl), seed * 7 + len(name), amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/{name}/petal-{side}.png")
        save(leafdraw.jitter(lf, seed * 5 + len(name), amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/{name}/stem-{side}.png")


def balsamroot(seed):
    """Big silvery-green arrowhead basal leaves, a few large sunflower heads on bare stalks."""
    rng = np.random.default_rng(seed)
    c = Canvas(W, H)
    cols = [(150,150,150), (162,162,162), (174,174,174), (192,192,192)]
    for i, ang in enumerate((-1.05, -0.6, -0.25, 0.2, 0.62, 1.05)):
        blade(c, 16 + ang * 2, 47, ang + rng.uniform(-0.08, 0.08), 15 + 4 * (1 - abs(ang) / 1.1), 8, cols, "arrow")
    xs = [(10, 19), (21, 14), (26 if seed == 1 else 5, 24)][: 3]
    for x, top in xs:
        stalk(c, 16 + (x - 16) * 0.3, 40, x, top + 3, [(150,150,150), (166,166,166)])
        ray_head(c, x, top, 2.7 if top < 20 else 2.3, "#f4bc14", "#6a3e0c", rng, 12)
        c.put(x, top, "#7a4a10")
    return c


def desertmarigold(seed):
    """Woolly grey-white mound with many long-stalked many-rayed heads."""
    rng = np.random.default_rng(seed + 10)
    c = Canvas(W, H)
    for _ in range(150):
        x, y = rng.normal(16, 6.5), 47 - abs(rng.normal(0, 4.2))
        if abs(x - 16) < 13:
            c.put(x, y, rng.choice([(165,165,165), (182,182,182), (200,200,200), (150,150,150)]))
    for i in range(8):
        x = 4 + i * 3.4 + rng.uniform(-0.6, 0.6)
        top = int(rng.integers(12, 30))
        stalk(c, 16 + (x - 16) * 0.5, 42, x, top + 2, [(172,172,172)])
        ray_head(c, x, top, 1.8, "#fcd21c", "#b07a10", rng, 9)
    return c


def starthistle(seed):
    """Spiny grey-green branching stems, small yellow heads ringed by pale spines."""
    rng = np.random.default_rng(seed + 20)
    c = Canvas(W, H)
    st = [(150,150,150), (168,168,168), (186,186,186)]
    for b in range(3):
        x0 = 16 + (b - 1) * 3
        tx = x0 + rng.uniform(-8, 8)
        stalk(c, x0, 47, tx, 14, st)
        for fk in range(3):
            fy = 40 - fk * 8 - b
            fx = x0 + (tx - x0) * (47 - fy) / 33
            d = rng.choice([-1, 1])
            stalk(c, fx, fy, fx + d * rng.integers(4, 8), fy - rng.integers(5, 9), st)
            ex, ey = fx + d * 5, fy - 7
            blade(c, fx, fy, d * 1.1, 6, 2.6, [(150,150,150), (168,168,168), (186,186,186), (205,205,205)])
    for x, y in ((16, 14), (24, 18), (8, 20), (13, 26), (21, 24), (28, 30), (5, 30)):
        x += rng.integers(-2, 3)
        for dx, dy in ((-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)):
            c.put(x + dx, y + dy, "#e8b818" if (dx + dy) % 3 else "#d49c10")     # a small round head
        for sx, sy in ((0, -3), (2, -2), (3, 0), (2, 2), (0, 3), (-2, 2), (-3, 0), (-2, -2)):    # pale spines radiating
            c.put(x + sx, y + sy, "#c8c088")
            pass
    return c


def mustard(seed):
    """Tall thin branched stems with small four-petal clusters high up."""
    rng = np.random.default_rng(seed + 30)
    c = Canvas(W, H)
    for i in range(4):
        blade(c, 16 + rng.uniform(-3, 3), 47, rng.uniform(-1.2, 1.2), 7, 3, [(105,105,105), (128,128,128), (152,152,152), (178,178,178)])
    st = [(132,132,132), (156,156,156)]
    for b in range(2):
        x0 = 15 + b * 3
        tx = x0 + (-3 if b == 0 else 4) * (1 if seed == 1 else -1)
        stalk(c, x0, 47, tx, 5 + 3 * b, st)
        for k in range(4):
            y = 12 + 3 * b + k * 6
            x = x0 + (tx - x0) * (47 - y) / (42 - 3 * b)
            d = 1 if k % 2 else -1
            stalk(c, x, y + 3, x + d * 5, y - 2, st)
            for ex, ey in ((x + d * 5, y - 2), (x + d * 3, y)):
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    c.put(ex + dx, ey + dy, "#f6e226" if (dx, dy) != (0, 0) else "#fff08a")
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            c.put(tx + dx, 5 + 3 * b + dy, "#f6e226" if (dx, dy) != (0, 0) else "#fff08a")
    return c


def goldfields(seed):
    """Low carpet of tiny heads over thin leaves."""
    rng = np.random.default_rng(seed + 40)
    c = Canvas(W, H)
    for i in range(48):
        x = rng.uniform(0, 32)
        stalk(c, x, 47, x + rng.uniform(-2, 2), 47 - rng.integers(4, 9), [(110,110,110), (136,136,136)])
    for _ in range(55):
        x, y = rng.uniform(2, 30), 47 - abs(rng.normal(0, 4.2)) - 2
        disc(c, x, y, 1.0, rng.choice(["#f4c814", "#e8b410", "#ffd83a"]))
        c.put(x, y, "#c88a0c")
    return c


def desertlily(seed):
    """Wavy blue-green strap leaves from the base and a stalk of large white funnel lilies."""
    rng = np.random.default_rng(seed + 50)
    c = Canvas(W, H)
    for i, ang in enumerate(np.linspace(-0.9, 0.9, 6)):
        blade(c, 16 + ang * 2, 47, ang + rng.uniform(-0.1, 0.1), rng.uniform(12, 17), 2.4,
              ["#4a7a6c", "#62968a", "#7eae9e", "#a2c8b8"], "strap")
    top = 7 if seed == 1 else 10
    stalk(c, 16, 38, 16, top, [(128,128,128), (152,152,152)])
    for k in range(5):
        y = top + 1 + k * 5
        d = 1 if (k + seed) % 2 else -1
        x = 16 + d * 4
        stalk(c, 16, y + 2, x, y, [(128,128,128)])
        # a 3/4-view funnel: six tepals round a yellow throat, a pale tube trailing back to the stalk
        pal = {"w": "#fffff4", "t": "#dcdcc4", "y": "#f2dc7a", "v": "#e2e2c8"}
        rows = [".www.", "wwyww", ".wvw."]
        c.sprite(x + d * 2 - 2, y - 1, rows, pal)
    return c


def phlox(seed):
    """A calm low cushion with a few bigger pale five-petal flowers."""
    rng = np.random.default_rng(seed + 60)
    c = Canvas(W, H)
    for _ in range(700):
        x = rng.normal(16, 7.5)
        y = 47 - abs(rng.normal(0, 5.0)) * (1 - abs(x - 16) / 22)
        if abs(x - 16) < 14:
            c.put(x, y, rng.choice([(100,100,100), (126,126,126), (150,150,150), (86,86,86)]))
    placed = []
    for _ in range(400):                      # distinct five-petal 3x3 flowers with leaf gaps between them
        fx, fy = int(rng.uniform(2, 29)), int(47 - abs(rng.normal(0, 4.5)) - 3)
        if len(placed) >= 30 or any(abs(fx - px) < 4 and abs(fy - py) < 4 for px, py in placed):
            continue
        placed.append((fx, fy))
        col = rng.choice(["#d890b0", "#e8a8c4", "#f0c0d4", "#c87aa0"])
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            c.put(fx + dx, fy + dy, col)
        c.put(fx, fy, "#e8c050")
    return c


def lupine_spikes():
    """Lupine spikes on vanilla's silhouettes (mask only): dense stacked whorls of pea flowers, two rows each, alternating blue and
    violet with lighter wings, tapering to a pale tip; and our own thin grey stalk (stem tile, tinted) from each spike down to the leaves,
    replacing vanilla's streaky stem tile."""
    from scipy import ndimage
    blue = ["#2c2c9a", "#4040b8", "#5a58d0", "#3a36a8"]
    purp = ["#4a2a8a", "#6a44b0", "#8a62c8", "#5a3a9c"]
    for i in range(1, 6):
        pal = blue if i <= 3 else purp
        for side in ("a", "b"):
            src = load(f"{VT}/flower/petal/lupine/{'blue' if i <= 3 else 'purple'}{i}-{side}.png")
            m = src[..., 3] > 40
            lab, n = ndimage.label(m, structure=np.ones((3, 3)))
            rng = np.random.default_rng(i * 17 + (side == "b"))
            c = Canvas(W, H)
            st = Canvas(W, H)
            for k in range(1, n + 1):
                ys, xs = np.nonzero(lab == k)
                top, bot = ys.min(), ys.max()
                cx = int(round(xs[ys == bot].mean()))
                for y in range(bot + 1, 44):
                    st.put(cx, y, (126, 126, 126))
                for y, x in zip(ys, xs):
                    t = (y - top) / max(bot - top, 1)               # 0 at the tip
                    whorl = ((y - top) // 2) % 2
                    idx = (x + whorl * 2 + (y - top) // 4) % 4
                    col = pal[idx]
                    if t < 0.16:
                        col = "#c8c8f4" if t < 0.07 else "#a8a4e4"     # pale tip: unopened buds
                    elif idx == 0 and rng.random() < 0.6:
                        col = "#d6d4fa" if i <= 3 else "#e6d4f4"       # light wing of a flower
                    c.put(x, y, col)
            save(leafdraw.jitter(c.a, i * 3, amp=5, speck=0.06, speck_amp=10), f"{TEX}/herb/lupine/petal{i}-{side}.png")
            save(leafdraw.jitter(st.a, i * 3 + 1, amp=3, speck=0.02, speck_amp=6), f"{TEX}/herb/lupine/stem{i}-{side}.png")


def lupine_leaves():
    """Palmate basal leaves (7-9 narrow leaflets radiating from a point) under each of vanilla's lupine spikes, in lupine green."""
    cols = ["#3e6a2e", "#527f3a", "#6a9a4a", "#88b462"]
    for i in range(1, 6):
        for side in ("a", "b"):
            p = f"{TEX}/herb/lupine/petal{i}-{side}.png"
            a = load(p)
            c = Canvas(W, H)
            rng = np.random.default_rng(i * 3 + (side == "b"))
            n = 2 if i in (2, 5) else 3
            for k in range(n):
                cx = 16 + (k - (n - 1) / 2) * 10 + rng.integers(-1, 2)
                top = 41 + rng.integers(-1, 2)
                stalk(c, cx, 47, cx, top, ["#4e7a36", "#5c8a40"])
                for j in range(7):       # a palmate leaf: seven narrow leaflets radiating from the petiole tip
                    ang = np.pi * (-0.5 + j / 6.0) * 0.95
                    blade(c, cx, top, ang, 4.5 + 2 * np.cos(ang), 2.0, cols)
            # leaves and stalk: grey, on the tinted stem tile (greened by the climate like vanilla's leaves)
            sp = f"{TEX}/herb/lupine/stem{i}-{side}.png"
            st = load(sp)
            g = np.clip(mt.lum(c.a) * 1.15 + 12, 0, 255)
            lm = (c.a[..., 3] > 40) & ~(st[..., 3] > 0)
            st[lm] = np.stack([g, g, g, c.a[..., 3]], -1)[lm]
            save(leafdraw.jitter(st, i + 40, amp=4, speck=0.05, speck_amp=8), sp)


# ---------------------------------------------------------------- batch 2
def fireweed_tiles(seed):
    """Fireweed: a tall raceme of magenta four-petal flowers opening from the bottom (buds and a pale tip above), and a grey
    (climate-tinted) stalk with willow-like lanceolate leaves up it."""
    rng = np.random.default_rng(seed + 70)
    pet = Canvas(W, H)
    for k, y in enumerate(range(6, 34, 2)):
        x = 16 + (1 if k % 2 else 0)
        if k < 3:           # buds: dark pink points, the tip is paler
            pet.put(x, y, "#c0408c"); pet.put(x, y + 1, "#a02a78")
            continue
        for dx, dy, col in ((0, 0, "#f6a0d2"), (-1, 0, "#d6509c"), (1, 0, "#e868b4"), (0, -1, "#e868b4"), (0, 1, "#b8347e"),
                            (-2, 0, "#c0408c"), (2, 0, "#d6509c")):
            pet.put(x + dx, y + dy, col)
    st = Canvas(W, H)
    for y in range(47, 6, -1):
        st.put(16, y, (140, 140, 140)); st.put(17, y, (116, 116, 116))
    for k, y in enumerate(range(44, 28, -4)):
        d = 1 if (k + seed) % 2 else -1
        blade(st, 16, y, d * 1.0, 9 - k, 3.0, [(104,) * 3, (136,) * 3, (166,) * 3, (196,) * 3])
    for k, y in enumerate(range(45, 34, -5)):       # a rosette of leaves at the foot
        blade(st, 16, 47, (-1.2, 1.2, -0.8, 0.8)[k % 4], 10, 3.2, [(104,) * 3, (136,) * 3, (166,) * 3, (196,) * 3])
    return pet, st


def make_fireweed():
    for side, seed in (("a", 1), ("b", 2)):
        pet, st = fireweed_tiles(seed)
        save(leafdraw.jitter(pet.a, seed, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/fireweed/petal-{side}.png")
        save(leafdraw.jitter(st.a, seed + 3, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/fireweed/stem-{side}.png")


def wapato_leaves():
    """Wapato / arrowleaf: true arrowheads, a pointed tip and two long backward lobes either side of the stalk (grey, tinted)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx, top, h, w in ((6, 14, 12, 7), (26, 15, 11, 7), (11, 9, 14, 8), (22, 7, 15, 8), (16, 12, 14, 9)):
        base = top + h
        d.line([(cx, 31), (cx, base)], fill=(112,) * 3 + (255,))
        pts = [(cx, top), (cx + 0.55 * w, base - 0.6 * h), (cx + 0.5 * w, base - 0.22 * h), (cx + 1.15 * w, base + 0.3 * h),
               (cx + 0.2 * w, base + 0.05 * h), (cx, base - 0.08 * h)]
        pts += [(2 * cx - x, y) for x, y in reversed(pts[1:-1])]
        P = [(int(round(x)), int(round(y))) for x, y in pts]
        d.polygon(P, fill=(150,) * 3 + (255,))
        left = [(x, y) for x, y in P if x < cx] + [(cx, top), (cx, base)]
        d.polygon(left, fill=(128,) * 3 + (255,))
        d.line([(cx, top + 2), (cx, base)], fill=(196,) * 3 + (255,))
    save(leafdraw.jitter(np.asarray(im, dtype=float), 41, amp=7, speck=0.14, speck_amp=16), f"{TEX}/flower/stem/wapatoleaves1.png")


def anemone_tiles(flowers, seed):
    """Western anemone: finely cut basal fronds (grey, tinted) and a few thin stalks, either with white cup flowers (a yellow centre,
    pale blue-grey back) or with the feathery seed heads: a pale grey-pink tuft with trailing styles."""
    rng = np.random.default_rng(seed + 80)
    c = Canvas(W, H)
    G = [(96, 96, 96), (128, 128, 128), (158, 158, 158)]
    for i in range(12):                          # fronds: thin strokes with side hairs
        ang = rng.uniform(-1.1, 1.1)
        ln = rng.uniform(6, 11)
        for t in range(int(ln)):
            x, y = 16 + np.sin(ang) * t, 47 - np.cos(ang) * t
            c.put(x, y, G[1 if t % 3 else 0])
            if t > 2 and t % 2 == 0:
                for sd in (-1, 1):
                    c.put(x + sd, y, G[2])
    for x, top in ((10, 14), (21, 21), (15, 27)) if flowers else ((10, 13), (21, 9), (15, 22)):
        stalk(c, 16 + (x - 16) * 0.3, 40, x, top + 4, [(140, 140, 140)])
        if flowers:
            for dx, dy in ((0, 0), (-1, 0), (1, 0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (-1, 2), (0, 2), (1, 2)):
                c.put(x + dx, top + dy, "#f6f4ea" if dy < 2 else "#d4d8e0")
            c.put(x, top - 1, "#f0d040"); c.put(x - 1, top - 1, "#e8c840"); c.put(x + 1, top - 1, "#e8c840")
        else:
            for dx, dy in ((-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1)):
                c.put(x + dx, top + dy, rng.choice(["#d8c4c0", "#c8b4b4", "#e6d8d2"]))
            for k in range(5):
                c.put(x + rng.integers(-2, 3), top + 2 + rng.integers(0, 3), "#b8a8a6")
    return c


def anemone():
    for side, fl, seed in (("a", True, 1), ("b", False, 2)):
        flower, leaf = split_leaf(anemone_tiles(fl, seed).a)
        save(leafdraw.jitter(dim(flower), seed + 11, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/westernanemone/petal-{side}.png")
        save(leafdraw.jitter(leaf, seed + 12, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/westernanemone/stem-{side}.png")


def lomatium_tiles(seed):
    """Lomatium (desert parsley): finely divided grey basal leaves and a few thin stalks, each ending in a small flat-topped umbel of
    yellow dots on short rays."""
    rng = np.random.default_rng(seed + 90)
    c = Canvas(W, H)
    G = [(100, 100, 100), (130, 130, 130), (160, 160, 160)]
    for i in range(14):
        ang = rng.uniform(-1.2, 1.2)
        ln = rng.uniform(6, 12)
        for t in range(int(ln)):
            x, y = 16 + np.sin(ang) * t, 47 - np.cos(ang) * t
            c.put(x, y, G[1 if t % 3 else 0])
            if t > 1 and t % 2 == 0:
                for sd in (-1, 1):
                    c.put(x + sd, y, G[2])
    for x, top in ((9, 17), (17, 11), (24, 20), (13, 27)):
        stalk(c, 16 + (x - 16) * 0.4, 40, x, top + 2, [(140, 140, 140)])
        for dx in (-3, -2, -1, 0, 1, 2, 3):
            c.put(x + dx, top + (1 if abs(dx) > 1 else 0), "#e4c828" if dx % 2 else "#f0dc48")
        for dx in (-2, 0, 2):
            c.put(x + dx, top - 1, "#f0dc48")
        c.put(x - 3, top + 2, (140, 140, 140)); c.put(x + 3, top + 2, (140, 140, 140))
    return c


def lomatium():
    for side, seed in (("a", 1), ("b", 2)):
        flower, leaf = split_leaf(lomatium_tiles(seed).a)
        save(leafdraw.jitter(dim(flower), seed + 21, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/lomatium/petal-{side}.png")
        save(leafdraw.jitter(leaf, seed + 22, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/lomatium/stem-{side}.png")


def tint_split_wild():
    """Paintbrush, shooting star, lomatium, sand verbena, owl's clover: the same vanilla herb sprites as make_textures / make_p2 but
    with the leaf pixels on a grey tinted stem tile instead of baked into the flower tile."""
    import make_p2
    for name, (sprite, ramp_cols, leaf) in list(mt.WILD.items()) + list(make_p2.WILD.items()):
        if name not in ("paintbrush", "shootingstar", "sandverbena", "owlsclover"):
            continue
        d, f = sprite.split("/", 1)
        pet, stem = mt.herb_tiles(f"{VT}/{d}/{f}.png", ramp_cols, None)
        if name == "lomatium":        # cream plates in game: a deeper yellow
            pet = dim(pet, flower=0.68)
        for side, fn in (("a", lambda x: x), ("b", lambda x: x[:, ::-1])):
            save(leafdraw.jitter(fn(pet), 3, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/{name}/petal-{side}.png")
            save(fn(stem), f"{TEX}/herb/{name}/stem-{side}.png")


def partridgefoot():
    """Partridgefoot: the finely cut three-lobed leaf mat from make_textures becomes a grey tinted stem tile; the baked petal tile holds
    only soft feathery cream plumes on thin stalks (the stalks are grey too, so the tint greens them)."""
    for side, fl, seed in (("a", True, 61), ("b", False, 62)):
        mat = mt.draw_partridgefoot(seed, False)
        m = mat[..., 3] > 40
        grey = np.clip(mt.lum(mat) * 1.35 + 10, 0, 255)
        stem = np.zeros_like(mat)
        stem[m] = np.stack([grey, grey, grey, mat[..., 3]], -1)[m]
        c = Canvas(W, H)
        if fl:
            rng = np.random.default_rng(seed + 5)
            prof = [1, 2, 3, 3, 3, 3, 2, 2, 1]
            shades = ["#fff8dc", "#f6eec8", "#fffbe8", "#ebe2b6"]
            sc_ = Canvas(W, H)
            for x, h in ((9, 19), (15, 26), (22, 21), (26, 16)):
                for y in range(47 - h + 8, 44):
                    sc_.put(x, y, (130, 130, 130))
                for r, wd in enumerate(prof):
                    for dx in range(-(wd // 2), wd // 2 + 1):
                        c.put(x + dx, 47 - h + r, rng.choice(shades))
                    if r in (2, 3, 4, 5, 6) and rng.random() < 0.7:
                        c.put(x + rng.choice([-2, 2]), 47 - h + r, "#cfc18a")
            keep = sc_.a[..., 3] > 0
            stem[keep & ~m] = sc_.a[keep & ~m]
        save(dim(c.a), f"{TEX}/herb/partridgefoot/petal-{side}.png")
        save(stem, f"{TEX}/herb/partridgefoot/stem-{side}.png")


def wapato_flowers():
    """Wapato: only two or three whorls of white three-petal flowers per stalk, on thin stalks standing above the arrowhead leaves."""
    import make_wildroot as mw
    for i, (h, w) in enumerate(((27, 3), (25, 2), (28, 3)), 1):
        stem, top, lean = mw.draw_stalk(50 + i, h)
        save(stem, f"{TEX}/flower/stem/wapato{i}.png")
        save(mw.draw_flowers(50 + i, top, lean, w), f"{TEX}/flower/petal/wapato{i}.png")


def oxalis_beargrass():
    """Oxalis: leaves move from the baked tile to the grey tinted leaf tile (the shape tints that face), white-lilac flowers stay baked.
    Beargrass: baked blades dimmed like the other untinted foliage."""
    leaves, flowers = mt.draw_oxalis()
    both = np.asarray(Image.alpha_composite(Image.fromarray(leaves.astype("uint8"), "RGBA"),
                                            Image.fromarray(flowers.astype("uint8"), "RGBA")), dtype=float)
    h, sat, v = mt._hsv(both)
    m = (both[..., 3] > 40) & (h > 70) & (h < 190) & (sat > 0.1)
    grey = np.clip(mt.lum(both) * 0.95, 0, 255)
    leaf = np.zeros_like(both)
    leaf[m] = np.stack([grey, grey, grey, both[..., 3]], -1)[m]
    fl = both.copy(); fl[m] = 0
    save(fl, f"{TEX}/herb/oxalis-flowers.png")
    save(leaf, f"{TEX}/herb/oxalis-leaves.png")
    save(dim(mt.draw_beargrass(), leaf=0.9), f"{TEX}/herb/beargrass.png")
    for side, white, seed in (("a", True, 41), ("b", False, 42)):     # avalanche lily: pale baked leaves dimmed
        save(dim(mt.draw_lily(white, seed), leaf=0.72), f"{TEX}/herb/avalanchelily/petal-{side}.png")


# ---------------------------------------------------------------- groundcover, marsh and woodland (batch 4)
PW_TIPS = []      # (column, row) of the stem tips in the pickleweed tile, for the untinted red tip cubes


def pickleweed():
    """Pickleweed (Salicornia) tile, 48x48 grey like vanilla's horsetail tile (stems 3 px wide drawn in the bottom half of a plane that is
    24 units wide): upright jointed stems, each node a lighter band over a dark joint line, short side branches at the upper nodes."""
    rng = np.random.default_rng(300)
    c = Canvas(48, 48)
    PW_TIPS.clear()
    def stem(x, h, w=2):
        y = 47
        k = 0
        while y > 47 - h:
            for dx in range(w):
                base = 200 if dx == 0 else 226 if dx == w - 1 else 214
                c.put(x + dx, y, (140,) * 3)                           # the dark joint line
                for dy in (1, 2):
                    c.put(x + dx, y - dy, (base,) * 3)
                c.put(x + dx, y - 3, (min(base + 24, 250),) * 3)         # the lighter node band
            if k >= 2 and y - 6 > 47 - h and k % 2 == (x // 5) % 2:               # a short side branch pair at alternate upper nodes
                for s_ in (-1, 1):
                    bx = x + (w if s_ > 0 else -1)
                    for t in range(2):
                        c.put(bx + s_ * t, y - 3 - t, (206,) * 3)
            y -= 4
            k += 1
        PW_TIPS.append((x, w, y + 4 - 3))
    xs = [4, 13, 21, 30, 39]
    hs = [14, 20, 12, 17, 15]
    for x0, h in zip(xs, hs):
        stem(x0 + int(rng.integers(0, 3)), h + int(rng.integers(-1, 2)))
    return c.a


def make_pickleweed():
    a = leafdraw.jitter(pickleweed(), 301, amp=3, speck=0.0)
    # baked untinted glaucous grey-green (the tint map multiplied grey into a saturated green); the top three pixels of every stem reddened
    g = a[..., 0]
    t = np.clip((g - 120.0) / 104.0, 0, 1)[..., None]
    dark, light = np.array([56.0, 92.0, 44.0]), np.array([112.0, 160.0, 72.0])
    rgb = dark + t * (light - dark)
    op = a[..., 3] > 40
    red = np.zeros(op.shape)
    for x, w, ytop in PW_TIPS:
        red[ytop:ytop + 3, x:x + w] = 0.6
    red = (red * op)[..., None]
    rgb = rgb * (1 - red) + np.array([118.0, 70.0, 66.0]) * red
    a = a.copy()
    a[..., :3] = np.where(op[..., None], rgb, a[..., :3])
    save(a, f"{TEX}/herb/pickleweed.png")
    import json
    path = f"{SHP_}/pickleweed.json"
    d = json.load(open(path, encoding="utf-8"))
    H = 10.0
    kids = []
    for i, yaw in enumerate((-22.5, 45.0, -67.5)):            # vanilla's three crossed planes through the block centre (1patch-3faces-24x24)
        kids.append({"name": f"pw{i}", "from": [8.0, 0.0, 8.0], "to": [8.0, 0.0, 8.0], "rotationOrigin": [8.0, 0.0, 8.0], "rotationY": float(yaw),
                     "faces": {}, "children": [{"name": f"pwp{i}", "from": [-12.0, 0.0, 0.0], "to": [12.0, H, 0.0], "shade": False,
                                                "rotationOrigin": [0.0, 0.0, 0.0], "renderPass": 1,
                                                "faces": {"north": {"texture": "#all", "uv": [0.0, 24.0 - H, 24.0, 24.0]},
                                                          "south": {"texture": "#all", "uv": [0.0, 24.0 - H, 24.0, 24.0]}}}]})
    d["elements"] = kids
    d["textureWidth"] = 24
    d["textureHeight"] = 24
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent="\t")



SHP_ = mt.SHP


def trillium_leaves():
    """Western trillium: three broad ovate leaves in a whorl, each a tilted ellipse (about 60% of the old size), cupped: light on the
    upper face, dark rim and underside. Grey, tinted. 32x32; the white flower tile sits above on its pedicel."""
    c = Canvas(32, 32)
    for cx, cy, rot, rx, ry in ((9.5, 25.0, -0.5, 6.0, 3.4), (22.5, 25.0, 0.5, 6.0, 3.4), (16, 22.5, 0.0, 6.4, 3.8)):
        for y in range(18, 32):
            for x in range(32):
                dx, dy = x - cx, y - cy
                u = dx * np.cos(rot) + dy * np.sin(rot)
                v = -dx * np.sin(rot) + dy * np.cos(rot)
                r = (u / rx) ** 2 + (v / ry) ** 2
                if r <= 1.0:
                    val = 98 if r > 0.72 or v > ry * 0.45 else (158 if v < -ry * 0.25 else 132)
                    c.put(x, y, (val,) * 3)
        c.put(cx, cy - 1, (178,) * 3); c.put(cx + np.sin(rot) * 3, cy - 1, (170,) * 3)
    return leafdraw.jitter(c.a, 311, amp=6, speck=0.1, speck_amp=12)


def skunk_tiles():
    """Western skunk cabbage: the largest forb leaves, big glossy paddle leaves with a pale midrib (grey, tinted) rising from a rosette,
    and a butter-yellow hooded spathe (cupped hood, dark opening, curled tip) low in the centre (baked)."""
    rng = np.random.default_rng(320)
    SS = 4
    N = 32 * SS
    img = np.zeros((N, N), dtype=float)
    ok = np.zeros((N, N), dtype=bool)
    yy, xx = np.mgrid[0:N, 0:N]
    X, Y = (xx + 0.5) / SS, (yy + 0.5) / SS
    # broad smooth paddles (ovate, widest below the middle) on a pale midrib, painted back to front
    for ang, ln, wd, bx in ((-1.05, 15, 14, 10), (1.05, 15, 14, 22), (-0.5, 21, 16, 13), (0.5, 21, 16, 19), (0.0, 25, 15, 16)):
        dx, dy = X - bx, 31.5 - Y
        along = (dx * np.sin(ang) + dy * np.cos(ang))
        across = (dx * np.cos(ang) - dy * np.sin(ang) * 0.3 * 0 ) - 0.0
        across = dx * np.cos(ang) - (dy / 1.0) * np.sin(ang)
        u = along / ln
        halfw = wd * 0.5 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5
        inside = (u > 0) & (u < 1) & (np.abs(across) < halfw)
        v = np.where(np.abs(across) > halfw * 0.85, 60, np.where(across < 0, 84, 78)).astype(float)
        v = v * (0.75 + 0.4 * np.clip(u, 0, 1))
        vein = (((along + np.abs(across) * 1.3) % 4.5) < 0.7) & (np.abs(across) > 0.8) & (np.abs(across) < halfw * 0.8) & (u > 0.15)
        v = np.where(vein, v + 16, v)                      # a darker base, lighter toward the tip
        v = np.where(np.abs(across) < 0.8, 190, v)                      # the pale midrib
           # 1 px glossy highlight beside the midrib
        img = np.where(inside, v, img)
        ok |= inside
    g = img.reshape(32, SS, 32, SS)
    cov = ok.reshape(32, SS, 32, SS).mean(axis=(1, 3))
    val = np.where(cov > 0, g.sum(axis=(1, 3)) / np.maximum(ok.reshape(32, SS, 32, SS).sum(axis=(1, 3)), 1), 0)
    leaves = np.zeros((32, 32, 4))
    m = cov > 0.5
    leaves[..., :3] = np.where(m[..., None], val[..., None], 0)
    leaves[..., 3] = np.where(m, 255, 0)
    leaves = leafdraw.jitter(leaves, 321, amp=3, speck=0.0)
    sp = Canvas(32, 32)
    hood = ["......yy....", ".....yYYy...", "....yYYYYy..", "...yYYYYYYy.", "..yYYYYYYYyy", "..yYYYhhYYYy", ".yYYYhGGhYYy",
            ".yYYYhGgGhYy", ".yYYYhGGhYYy", ".yYYYYhhYYYy", ".yyYYYYYYYyy", "..yyYYYYYyy.", "...yyyyyyy.."]
    sp.sprite(10, 14, hood, {"y": "#d8aa10", "Y": "#f0cc2a", "h": "#6a5a14", "G": "#b4c040", "g": "#8a9a30"})
    return leaves, leafdraw.jitter(dim(sp.a, flower=0.9), 322, amp=3, speck=0.0)


def skunk_leaf():
    """One broad paddle leaf filling the 32x32 tile (grey, tinted): ovate, a pale midrib and a few side veins, a darker base."""
    SS = 4
    N = 32 * SS
    yy, xx = np.mgrid[0:N, 0:N]
    X, Y = (xx + 0.5) / SS, (yy + 0.5) / SS
    along, across = 31.5 - Y, X - 16.0
    u = along / 31.0
    uu = np.clip(u, 0, 1) ** 0.85
    half = 13.0 * np.clip(1 - (2 * uu - 1) ** 2, 0, 1) ** 0.5
    inside = (u > 0) & (u < 1) & (np.abs(across) < half)
    from scipy import ndimage
    rngv = np.random.default_rng(324)
    field = ndimage.gaussian_filter(rngv.normal(0, 1, (32, 32)), 0.9)           # pixel-cluster noise, two to three px blobs
    field = field / (np.abs(field).max() + 1e-9)
    fl = np.kron(field, np.ones((SS, SS)))
    base = np.where(fl > 0.25, 2, np.where(fl < -0.25, 0, 1))
    tone = np.where(np.abs(across) > half * 0.8, 0, np.where(u < 0.25, np.minimum(base, 1), base))           # darker edge and base
    pal = np.array([104.0, 128.0, 150.0])
    v = pal[tone]
    vein = (((along + np.abs(across) * 1.1) % 6.0) < 0.8) & (np.abs(across) > 1.0) & (np.abs(across) < half * 0.75) & (u > 0.12)
    v = np.where(vein, v + 22, v)
    v = np.where(np.abs(across) < 0.7, 198, v)
    keyv, kr, kg, kb = [96, 128, 150, 198], [40, 62, 80, 150], [74, 106, 136, 190], [30, 44, 58, 110]
    cov = inside.reshape(32, SS, 32, SS).mean(axis=(1, 3))
    v3 = np.stack([np.interp(v, keyv, kr), np.interp(v, keyv, kg), np.interp(v, keyv, kb)], axis=-1)
    n_in = np.maximum(inside.reshape(32, SS, 32, SS).sum(axis=(1, 3)), 1)
    val = np.where(inside[..., None], v3, 0).reshape(32, SS, 32, SS, 3).sum(axis=(1, 3)) / n_in[..., None]
    a = np.zeros((32, 32, 4))
    m = cov > 0.5
    a[..., :3] = np.where(m[..., None], val, 0)
    a[..., 3] = np.where(m, 255, 0)
    return leafdraw.jitter(a, 323, amp=3, speck=0.0)


def make_skunk_shape():
    """Western skunk cabbage block shape: five paddle leaves leaning out about 40 degrees from the base all round, a hooded spathe standing in
    front (two crossed planes)."""
    import json
    groups, kids_spathe = [], []
    for i in range(5):
        groups.append({"name": f"leafgroup{i}", "from": [8.0, 0.0, 8.0], "to": [8.0, 0.0, 8.0], "rotationOrigin": [8.0, 0.0, 8.0], "rotationY": i * 72.0 + 20.0,
                       "children": [{"name": f"leaf{i}", "from": [-9.0, 0.0, 0.0], "to": [9.0, 26.0, 0.0], "rotationOrigin": [0.0, 0.0, 0.0],
                                     "rotationX": 42.0, "shade": False,
                                     "faces": {"north": {"texture": "#northTinted1", "uv": [0.0, 0.0, 24.0, 24.0]},
                                               "south": {"texture": "#northTinted1", "uv": [0.0, 0.0, 24.0, 24.0]}}}]})
    for i, ry in enumerate((-28.0, 28.0)):       # an upright hooded scoop: two narrow planes meeting in a V, open on one side
        kids_spathe.append({"name": f"spathe{i}", "from": [-4.5, 0.5, 2.0], "to": [4.5, 19.0, 2.0], "rotationOrigin": [0.0, 0.0, 0.0],
                            "rotationY": ry, "shade": False,
                            "faces": {"north": {"texture": "#north1", "uv": [7.0, 10.0, 17.0, 21.0]},
                                      "south": {"texture": "#north1", "uv": [7.0, 10.0, 17.0, 21.0]}}})
    shape = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 24, "textureHeight": 24, "textureSizes": {},
             "textures": {}, "elements": [
                 {"name": "origin", "from": [0.0, 0.0, 0.0], "to": [0.0, 0.0, 0.0], "rotationOrigin": [8.0, 0.0, 8.0], "children": groups + [
                     {"name": "spathe", "from": [8.0, 0.0, 8.0], "to": [8.0, 0.0, 8.0], "rotationOrigin": [8.0, 0.0, 8.0], "children": kids_spathe}]}]}
    with open(f"{SHP_}/skunkcabbage.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(shape, f, indent="\t")


def make_trillium_skunk():
    save(trillium_leaves(), f"{TEX}/flower/trillium-leaves.png")
    lv, sp = skunk_tiles()
    save(sp, f"{TEX}/flower/skunkcabbage-spathe.png")
    save(skunk_leaf(), f"{TEX}/flower/skunkcabbage-leaf1.png")
    make_skunk_shape()


def moss_clubmoss():
    """Moss hugs the ground: a thin mottled top-face carpet and six low lumpy cushions (1-3 units high, all faces textured), no standing
    planes. Clubmoss: creeping stems on a thin mat and short upright bottlebrush shoots (scale leaves, some with a pale strobilus tip)
    on small crossed planes. Textures: moss-carpet/patch (32x32, redrawn mottled) and clubmoss (48x16)."""
    import json
    rng = np.random.default_rng(330)
    # mottled moss textures
    for name, base_cols in (("moss-carpet", ["#2f4a22", "#3e5c2a", "#4f6e32", "#5f7e3c"]), ("moss-patch", ["#3a5628", "#4c6a30", "#5e7e3a", "#72904a"])):
        from scipy import ndimage
        field = ndimage.gaussian_filter(rng.normal(0, 1, (32, 32)), 1.3, mode='wrap')
        field = field / (np.abs(field).max() + 1e-9)
        c = Canvas(32, 32)
        cols = base_cols
        for y in range(32):
            for x in range(32):
                n = field[y, x] + rng.uniform(-0.25, 0.25)
                c.put(x, y, cols[int(np.clip((n + 1.0) / 2.0 * 4, 0, 3))])
        for _ in range(26):
            c.put(rng.integers(0, 32), rng.integers(0, 32), "#9ab25c")
        a = dim(c.a, leaf=0.62)
        # an irregular, lumpy outline: 2-4 px bumps and transparent margins, so the cushion does not fill the face edge to edge
        yy, xx = np.mgrid[0:32, 0:32]
        d = np.minimum(np.minimum(xx, 31 - xx), np.minimum(yy, 31 - yy)).astype(float)
        ph = rng.uniform(0, 6.28, 4)
        lump = (np.sin(xx * 0.55 + ph[0]) + np.sin(yy * 0.6 + ph[1]) + np.sin((xx + yy) * 0.4 + ph[2]) + np.sin((xx - yy) * 0.5 + ph[3])) * 0.5
        keep = (np.minimum(d, 7) / 7.0 * 2.2 + lump * 0.45 + rng.uniform(-0.2, 0.2, (32, 32))) > 1.35
        keep |= d >= 8                      # the middle stays solid
        a[..., 3] = 255
        save(a, f"{TEX}/herb/{name}.png")
    face = lambda tex, uv: {"texture": tex, "uv": uv}
    els = []
    for k in range(22):                      # a low cushion of overlapping tufts, 2-4 px tall, with dark gaps between them
        x, z = rng.uniform(1.5, 9.0), rng.uniform(1.5, 9.0)
        w, d, h = rng.uniform(3.0, 5.0), rng.uniform(3.0, 5.0), rng.uniform(1.4, 2.8)
        u0, v0 = rng.uniform(0, 8), rng.uniform(0, 8)
        els.append({"name": f"lump{k}", "from": [x, 0.0, z], "to": [x + w, h, z + d], "shade": True,
                    "faces": {f: face("#patch" if k % 2 else "#carpet", [u0, v0, u0 + (8.0 if f == "up" else 3.0), v0 + (8.0 if f == "up" else 3.0)]) for f in ("north", "south", "east", "west", "up")}})
    # short upright tufts of moss strands (crossed planes, 2-4 px tall) standing on and between the lumps
    ft = Canvas(16, 16)
    for xb in range(1, 15, 2):
        hh = int(rng.integers(8, 15))
        for y in range(15, 15 - hh, -1):
            xx = xb + (1 if (y % 5 == 0) else 0)
            ft.put(xx, y, ("#2f5a24", "#3e6e2c", "#4f8434")[int(rng.integers(0, 3))])
            if y < 15 - hh // 2 and rng.random() < 0.6:
                ft.put(xx + int(rng.choice([-1, 1])), y, "#5f9440")
    save(dim(ft.a, leaf=0.62), f"{TEX}/herb/moss-fringe.png")
    for k in range(64):
        x, z = rng.uniform(1.0, 13.0), rng.uniform(1.0, 13.0)
        y0 = float(rng.uniform(0.6, 2.0))
        wd, ht = float(rng.uniform(3.0, 4.2)), float(rng.uniform(2.4, 3.8))
        els.append({"name": f"tuftA{k}", "from": [x, y0, z], "to": [x + wd, y0 + ht, z + 0.05], "shade": False,
                    "faces": {f: face("#fringe", [0.0, 0.0, 16.0, 16.0]) for f in ("north", "south")}})
        els.append({"name": f"tuftB{k}", "from": [x + wd / 2 - 0.025, y0, z - wd / 2 + 0.025], "to": [x + wd / 2 + 0.025, y0 + ht, z + wd / 2 + 0.025], "shade": False,
                    "faces": {f: face("#fringe", [0.0, 0.0, 16.0, 16.0]) for f in ("east", "west")}})
    data = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {},
            "textures": {}, "elements": els}
    with open(f"{SHP_}/moss.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent="\t")
    # clubmoss: 16x16, columns 0-11 an upright branching shoot like a mini fir sapling (central stem, tapering side branchlets, a pale club on
    # top), columns 12-15 a creeping runner
    c = Canvas(16, 16)
    for y in range(3, 16):
        c.put(5, y, "#3a5a28"); c.put(6, y, "#3a5a28")
        w = int(round((y - 3) / 12.0 * 4)) + 1
        base = y >= 13
        if y % 2 == 1:
            for k in range(1, w + 1):
                col = ("#3c5e28" if base else ("#5f8a3c", "#6a9644", "#547c34")[int(rng.integers(0, 3))])
                c.put(5 - k, y, col); c.put(6 + k, y, col)
                if k == w:
                    c.put(5 - k, y - 1, col); c.put(6 + k, y - 1, col)
    for y in range(0, 4):
        for x in (5, 6):
            c.put(x, y, "#d0c890" if y % 2 == 0 else "#b0a468")
        if y in (1, 2):
            c.put(4, y, "#c0b680"); c.put(7, y, "#c0b680")
    for y in range(16):
        for x in range(12, 16):
            c.put(x, y, "#4a5a30" if y % 2 else "#3a4a26")
    save(leafdraw.jitter(dim(c.a, leaf=0.82), 331, amp=3, speck=0.0), f"{TEX}/herb/clubmoss.png")
    els = []
    for k in range(3):                       # creeping runners, partly hidden by the shoots
        x, z = rng.uniform(0.5, 4), 3.0 + k * 4.5 + rng.uniform(-0.8, 0.8)
        els.append({"name": f"runner{k}", "from": [x, 0.0, z], "to": [x + rng.uniform(9, 11), 0.5, z + 0.5], "shade": False,
                    "faces": {f: face("#all", [12.0, 0.0, 16.0, 8.0]) for f in ("north", "south", "east", "west", "up")}})
    for k in range(20):                       # upright shoot planes, 0.25-0.33 block tall, along the runners
        x, z = rng.uniform(1.0, 11.0), 3.0 + (k % 3) * 4.5 + rng.uniform(-1.0, 1.0)
        ht = float(rng.uniform(4.5, 5.8))
        wd = ht * 0.8
        els.append({"name": f"shootA{k}", "from": [x, 0.0, z], "to": [x + wd, ht, z + 0.05], "shade": False,
                    "faces": {f: face("#all", [0.0, 0.0, 12.0, 16.0]) for f in ("north", "south")}})
        els.append({"name": f"shootB{k}", "from": [x + wd / 2 - 0.025, 0.0, z - wd / 2 + 0.025], "to": [x + wd / 2 + 0.025, ht, z + wd / 2 + 0.025], "shade": False,
                    "faces": {f: face("#all", [0.0, 0.0, 12.0, 16.0]) for f in ("east", "west")}})
    data = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {},
            "textures": {}, "elements": els}
    with open(f"{SHP_}/clubmoss.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent="\t")


def pot_custom(T):
    """Pots drawn for the species whose field tile does not shrink into a pot: desert lily (white trumpets), desert marigold (round
    discs on woolly grey-green), goldfields (a low dense dome of tiny daisies), star-thistle (round spiny heads), oxalis (a mound of
    shamrock leaflets), wapato (tall arrowheads and a separate flower stalk)."""
    from PIL import ImageDraw
    rg = lambda n: np.random.default_rng(sum(map(ord, n)))
    C = lambda: Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    def put(c, x, y, col):
        if 0 <= x < 32 and 0 <= y < 32:
            c.putpixel((int(x), int(y)), col)
    def hx(h, a=255):
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (a,)
    # desert lily: blue-grey wavy leaves, three stalks of small white trumpets seen from the side
    c = C()
    T._blades(c, 16, 13, 14, 11, spread=12, greens=["#5f7f78", "#6f8f86", "#7fa095"])
    for sx, top in ((10, 9), (16, 4), (22, 10)):
        for y in range(top + 2, 31):
            put(c, sx, y, hx("#5f8a5a"))
        for dy, fl in ((0, True), (7, top < 8)):
            y0 = top + dy
            if not fl:
                continue
            for x in range(sx - 2, sx + 2):
                put(c, x, y0, hx("#ffffff"))
            for x in range(sx - 1, sx + 2):
                put(c, x, y0 + 1, hx("#f2f2e8"))
            for x in (sx, sx + 1):
                put(c, x, y0 + 2, hx("#d8e0c0"))
    T._pot_save("desertlily", c)
    # desert marigold: felty grey-green leaves, round yellow discs on thin stalks
    c = C()
    T._blades(c, 16, 15, 13, 21, spread=12, greens=["#8fa088", "#9cae94", "#7a8c72"])
    for sx, top in ((8, 11), (13, 6), (19, 4), (24, 10), (16, 13)):
        for y in range(top + 3, 29):
            put(c, sx, y, hx("#7a9a62"))
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if abs(dx) + abs(dy) <= 3:
                    put(c, sx + dx, top + dy, hx("#f0c030"))
        put(c, sx, top, hx("#c88a20"))
    T._pot_save("desertmarigold", c)
    # goldfields: a small upright tuft of thin linear leaves on thin reddish stems, many small golden daisies (2x2, darker centre)
    c = C()
    r = rg("goldfields")
    for sx in range(5, 28, 2):
        top = int(r.uniform(12, 20))
        lean = r.uniform(-0.08, 0.08)
        x = float(sx)
        for y in range(30, top, -1):
            put(c, int(x), y, hx("#9a6a48" if y > 29 else "#5f9a42"))
            x += lean * 0.5
        for dy in (6, 10, 14):                       # thin opposite leaves
            if 30 - dy > top:
                put(c, int(x) - 1, 30 - dy, hx("#4f8a38")); put(c, int(x) + 1, 30 - dy, hx("#4f8a38"))
        fx, fy = int(x), top - 1
        for dx in (0, 1):
            for dy in (0, 1):
                put(c, fx + dx, fy + dy, hx("#E8B820"))
        put(c, fx, fy, hx("#c89a18"))
    for _ in range(26):                               # more daisies through the tuft
        x, y = int(r.uniform(4, 28)), int(r.uniform(16, 26))
        for dx in (0, 1):
            for dy in (0, 1):
                put(c, x + dx, y + dy, hx("#E8B820"))
        put(c, x, y, hx("#c89a18"))
    T._pot_save("goldfields", c)
    # star-thistle: grey-green stems and blades; round saturated yellow heads with straw-tan spines radiating from below the flower
    c = C()
    T._blades(c, 16, 13, 13, 31, spread=11, greens=["#7f9072", "#8a9a7a", "#6c7e62"])
    for sx, top in ((9, 13), (16, 6), (23, 12), (13, 18), (20, 17)):
        for y in range(top + 3, 29):
            put(c, sx, y, hx("#7f9072"))
        for dx, dy in ((0, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):          # a small globular yellow head
            put(c, sx + dx, top + dy, hx("#f0c820"))
        put(c, sx, top - 1, hx("#f6d838")); put(c, sx + 1, top - 1, hx("#f0c820"))     # the yellow tuft on top
        for ddx, ddy in ((-1, 0), (1, 0), (-1, 1), (1, 1), (0, 1)):   # a few thin short tan spines beyond the outline
            for k in (2, 3):
                if (ddx, ddy) == (0, 1) and k == 2:
                    continue
                put(c, sx + ddx * k, top + 1 + ddy * k - (1 if ddy == 0 else 0), hx("#c8b48a"))
    T._pot_save("starthistle", c)
    # oxalis: distinct trifoliate leaves (three heart-shaped leaflets per stalk, pale midline) held flat on short stalks at 2-3 heights,
    # a few white cups with a faint violet vein just above
    c = C()
    r = rg("oxalis")
    greens = ["#3f8a38", "#4f9a42", "#5faa4c"]
    heart = ["x.x", "xxx", ".x."]
    def leaf(cx, cy, g):
        for ox, oy in ((-3, 0), (3, 0), (0, -3)):
            for ry, row in enumerate(heart):
                for rx, ch in enumerate(row):
                    if ch == "x":
                        put(c, cx + ox + rx - 1, cy + oy + ry - 1, hx(g))
            put(c, cx + ox, cy + oy, hx("#8acb70"))
    def leaf2(cx, cy, g, kind):
        if kind == 0:
            offs = ((-3, 0), (3, 0), (0, -3))             # seen from above, a trefoil
        elif kind == 1:
            offs = ((-4, 0), (0, -1), (4, 0))             # tilted: a wide flat row
        else:
            offs = ((-2, -2), (2, -2), (0, 1))            # nodding the other way
        for ox, oy in offs:
            for ry, row in enumerate(heart):
                for rx, ch in enumerate(row):
                    if ch == "x":
                        put(c, cx + ox + rx - 1, cy + oy + ry - 1, hx(g))
            put(c, cx + ox, cy + oy, hx("#244c1e"))
    # redwood sorrel: a low level canopy of shamrocks (three heart leaflets each, a dark centre) on short stalks, the flowers just above
    stand = []
    for row, (yy, xs) in enumerate(((29, (6, 14, 22, 28)), (26, (10, 18, 25)), (23, (14, 21)))):
        for x in xs:
            stand.append((x + int(r.integers(-1, 2)), yy + int(r.integers(-1, 2))))
    for sx, cy in stand:                                  # stalks
        for y in range(cy + 1, 31):
            put(c, 16 + int(round((sx - 16) * (31 - y) / max(31 - cy, 1) * 0.5)), y, hx("#2e5a24"))
    for sx, cy in sorted(stand, key=lambda t: t[1]):
        g = greens[int(r.integers(0, 3))]
        for ox, oy in ((-2, 0), (2, 0), (0, -2)):
            for ry, row in enumerate(heart):
                for rx, ch in enumerate(row):
                    if ch == "x":
                        put(c, sx + ox + rx - 1, cy + oy + ry - 1 + (1 if oy == 0 else 0), hx(g))
        put(c, sx, cy, hx("#244c1e"))
        put(c, sx, cy - 1, hx("#244c1e"))
    for sx, top in ((8, 19), (15, 17), (22, 19), (27, 21), (4, 22)):
        for y in range(top + 2, 24):
            put(c, sx, y, hx("#4f7e3c"))
        for x in range(sx - 1, sx + 2):
            put(c, x, top, hx("#ffffff"))
        put(c, sx - 1, top + 1, hx("#f4e6ee")); put(c, sx + 1, top + 1, hx("#f4e6ee")); put(c, sx, top + 1, hx("#f0d0e0"))
    T._pot_save("oxalis-planter", c)
    # pot: a card of shamrocks seen from above (the card lies tilted just over the rim) and a card of short thin flower stalks
    lc = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rr = rg("oxalispotcard")
    lg = [hx("#2f6a2c"), hx("#3a7a34"), hx("#468a3c")]
    def shamrock(cx, cy):
        for ox, oy in ((-2, 1), (2, 1), (0, -2)):
            col = lg[int(rr.integers(0, 3))]
            for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1)):
                if (dx, dy) in ((-1, -1), (1, -1)) and oy < 0:
                    continue
                lc.putpixel((cx + ox + dx, cy + oy + dy), col)
            lc.putpixel((cx + ox, cy + oy), hx("#1c4018"))               # the dark midline of each leaflet
        lc.putpixel((cx, cy + 1), hx("#1c4018"))
    shamrock(5, 5); shamrock(10, 10)
    lc.save(f"{T.POT}/oxalis.png")
    fc = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for sx, top in ((3, 9), (8, 8), (12, 10)):
        for y in range(top + 2, 16):
            fc.putpixel((sx, y), hx("#3f7a38"))
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            fc.putpixel((sx + dx, top + dy), hx("#ffffff"))
        fc.putpixel((sx, top + 1), hx("#f0cfe0"))
    fc.save(f"{T.POT}/oxalis-flower.png")
    # wapato: tall upright arrowhead leaves on long stalks, a separate flower stalk with a few white three-petal flowers
    c = C()
    for sx, top, w in ((7, 11, 4), (12, 5, 5), (21, 7, 5), (26, 13, 4)):
        for y in range(top + 6, 31):
            put(c, sx, y, hx("#4f8a3a"))
        for dy in range(0, 10):                       # an arrowhead: pointed tip, barbs flaring at the base
            half = 1 + dy * 0.35 if dy < 6 else max(0, w - (dy - 6) * 1.4)
            for dx in range(-int(half), int(half) + 1):
                put(c, sx + dx, top + dy, hx("#4f9a42" if dx <= 0 else "#3f8a38"))
        for dy in range(1, 8):
            put(c, sx, top + dy, hx("#7ab05a"))
    for y in range(8, 31):
        put(c, 17, y, hx("#6a9a4a"))
    for fy in (3, 8, 13):
        for dx, dy in ((0, 0), (-1, 1), (1, 1), (0, 1), (-2, 2), (2, 2), (-1, 2), (1, 2)):
            put(c, 17 + dx, fy + dy, hx("#ffffff" if dy < 2 else "#f2f2e8"))
        put(c, 17, fy + 1, hx("#e8d870"))
    T._pot_save("wapato", c)
    # skunk cabbage: three or four paddles radiating outward with a pale midrib, the bright hooded spathe standing in front, half a leaf tall
    c = C()
    for cx, top, w in ((3, 12, 4), (29, 12, 4), (8, 4, 5), (24, 4, 5), (16, 1, 5)):
        for y in range(top, 31):
            u = (y - top) / (31.0 - top)
            half = w * np.sin(np.pi * min(1.0, 0.2 + u * 0.8)) ** 0.6
            mx = 16 + (cx - 16) * (31 - y) / (31.0 - top)         # the paddle leans out from the base toward its tip
            for x in range(int(mx - half), int(mx + half) + 1):
                put(c, x, y, hx("#3f6a2c" if abs(x - mx) > half * 0.7 else ("#4f7e34" if x < mx else "#477530")))
            put(c, int(mx), y, hx("#8aaa66"))
    for y in range(14, 31):                           # the spathe: a cupped hood with a pointed forward tip, the dark spadix showing
        u = (y - 14) / 16.0
        half = 5.0 * np.sin(np.pi * min(1.0, 0.15 + u * 0.85)) ** 0.7
        for x in range(int(16 - half), int(16 + half) + 1):
            put(c, x, y, hx("#E8C030" if abs(x - 16) > 1 or y < 20 or y > 25 else "#5a6a24"))
    put(c, 17, 13, hx("#E8C030")); put(c, 18, 12, hx("#d8b020"))
    T._pot_save("skunkcabbage", c)
    # phlox: a tight cushion about a block wide, many small upturned leaf cards in two greens, five-petal flowers sitting on it
    c = C(); r = rg("phloxpot")
    shade = [hx("#2f5526"), hx("#3f6a2c"), hx("#4f7e34"), hx("#5e8e3c")]
    for y in range(31, 19, -1):
        half = 11.0 * np.sqrt(max(0.0, 1 - ((y - 31) / 11.5) ** 2))
        for x in range(int(16 - half), int(16 + half) + 1):
            put(c, x, y, shade[0])
    for _t in range(120):
        px = float(r.uniform(5, 27)); py = float(r.uniform(20, 31))
        if abs(px - 16) > 11.0 * np.sqrt(max(0.0, 1 - ((py - 31) / 11.5) ** 2)):
            continue
        ax, ay = (px - 16) * 0.5, -3.0                       # leaves point up and a little outward
        nrm = float(np.hypot(ax, ay))
        col = shade[int(r.integers(1, 4))] if py < 27 else shade[int(r.integers(0, 3))]
        for k in range(3):
            put(c, px + ax / nrm * k, py + ay / nrm * k, col)
        put(c, px + ax / nrm * 1.5 + 1, py + ay / nrm * 1.5, col)
    petal = hx("#e88cb4"); petal2 = hx("#f4b4cc"); eye = hx("#7a2850")
    for fx, fy in ((10, 22), (16, 20), (22, 22), (13, 26), (19, 26), (7, 27), (25, 27)):
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            put(c, fx + dx, fy + dy, petal2 if dy < 0 else petal)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            if (fx + fy + dx) % 2:
                put(c, fx + dx, fy + dy, petal)
        put(c, fx, fy, eye)
    T._pot_save("phlox", c)


def oxalis_pot_shape():
    """Pot contents for redwood sorrel: six shamrock cards tilted toward the horizontal forming a low canopy just over the rim, three thin flower
    stalks a little above them (the vanilla contents shape is two tall crossed planes, which makes sprigs)."""
    import json
    r = np.random.default_rng(77)
    els = []
    # the vanilla pot is 6 units wide (x 5..11) and 7 tall, the soil about 5.5: cards 4.5 units wide just over the soil, a little above the rim
    spots = [(6.6, 6.6), (9.4, 6.8), (8.0, 8.0), (6.6, 9.4), (9.4, 9.4)]
    for i, (x, z) in enumerate(spots):
        y = 6.6 + float(r.uniform(0.0, 1.3))
        els.append({"name": f"Card{i}", "from": [x - 2.3, y, z - 2.3], "to": [x + 2.3, y + 0.05, z + 2.3], "shade": False, "renderPass": 2,
                    "rotationOrigin": [x, y, z], "rotationY": float(r.uniform(0, 180)), "rotationX": float(r.choice([-20.0, -12.0, 12.0, 20.0])),
                    "faces": {"up": {"texture": "#north", "uv": [0.0, 0.0, 16.0, 16.0]}, "down": {"texture": "#north", "uv": [0.0, 0.0, 16.0, 16.0]}}})
    for i, (x, z, yaw) in enumerate(((7.4, 7.6, 20.0), (8.8, 8.6, 110.0), (8.0, 7.0, 65.0))):
        els.append({"name": f"Stalks{i}", "from": [x - 3.0, 7.0, z], "to": [x + 3.0, 10.0, z], "shade": False, "renderPass": 2,
                    "rotationOrigin": [x, 7.0, z], "rotationY": float(yaw),
                    "faces": {"north": {"texture": "#south", "uv": [0.0, 8.0, 16.0, 16.0]}, "south": {"texture": "#south", "uv": [0.0, 8.0, 16.0, 16.0]}}})
    d = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {}, "textures": {},
         "elements": els}
    with open(f"{SHP_}/oxalis-pot.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent="\t")


def repot():
    """Potted tiles are baked from the plants' own tiles at generation time and untinted, so they are rebuilt from the current tiles
    and darkened like the other baked forb tiles (they rendered pale and mint beside vanilla's potted flowers)."""
    import make_textures as T
    T.pot_trillium(); T.pot_camas(); T.pot_wapato(); T.pot_oxalis()    # skunk cabbage and oxalis are drawn in pot_custom
    names = ["trillium", "camas", "wapato", "skunkcabbage", "oxalis"]
    PRE = {}
    for n in ("balsamroot", "lupine", "paintbrush", "fireweed", "avalanchelily", "westernanemone", "partridgefoot",
              "desertlily", "desertmarigold", "goldfields", "lomatium", "mustard", "owlsclover", "phlox", "sandverbena",
              "shootingstar", "starthistle"):
        T.pot_wild(n); names.append(n)
    # the vanilla pot holds a dense fan of stems at several heights, so every pot under 4.5 is built from three overlapping copies of the
    # plant (the two side ones smaller and set back, the centre one full), the flowers spread through the fan
    pot_custom(T)
    fan = {"avalanchelily": (20, 26), "lomatium": (20, 26), "trillium": (20, 26), "westernanemone": (20, 28),
           "owlsclover": (16, 24), "mustard": (16, 28)}
    for n in names:
        p = f"{T.POT}/{n}.png"
        a = np.array(Image.open(p).convert("RGBA")).astype(float)
        if n in fan:
            w, h = fan[n]
            sp = T._spr(a)
            c = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
            for cx, k in ((9, 0.78), (23, 0.78), (16, 1.0)):
                T._stamp(c, T._fit(sp, max(int(w * k), 4), max(int(h * k), 4)), cx, 31)
            a = np.array(c).astype(float)
        Image.fromarray(np.clip(dim(a, leaf=0.62 if n == 'skunkcabbage' else 0.78, flower=0.9), 0, 255).astype(np.uint8), "RGBA").save(p)


def main():
    for n, fn in (("balsamroot", balsamroot), ("desertmarigold", desertmarigold), ("starthistle", starthistle),
                  ("mustard", mustard), ("goldfields", goldfields), ("desertlily", desertlily), ("phlox", phlox)):
        both(n, fn)
    import make_textures
    make_textures.make_wildflowers.__doc__  # lupine spikes are regenerated from vanilla first, then leaves are added
    lupine_spikes()
    lupine_leaves()
    make_fireweed()
    wapato_leaves()
    anemone()
    tint_split_wild()
    lomatium()
    partridgefoot()
    wapato_flowers()
    oxalis_beargrass()
    make_pickleweed()
    make_trillium_skunk()
    moss_clubmoss()
    oxalis_pot_shape()
    repot()
    print("forbs done")


if __name__ == "__main__":
    main()
