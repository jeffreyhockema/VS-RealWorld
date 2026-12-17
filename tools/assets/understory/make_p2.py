"""
P2 understory plants for Washington and California (docs/CONTENT-WA-CA.md, 2026-12-12), textures only; run after make_textures.py:
  tools/.venv/Scripts/python.exe tools/assets/understory/make_p2.py
Wildflower tiles (vanilla herb sprites recoloured, as make_textures.WILD), shrubs and fruiting bushes (make_textures.make_shrub /
make_fruiting), tall grasses (vanilla tall grass blades baked), flower pots for the wildflowers. The blocktypes are written by
make_blocktypes.py (the P2 tables there must match the ones here).
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_textures as mt
from make_textures import load, save, bake, hexrgb, TEX, VT

# id: (vanilla herb sprite, flower ramp dark..light, leaf colour)
WILD = {
    "shootingstar": ("herb/petal/foxglove", ("#7a2a66", "#e684c0"), "#6f9448"),
    "lomatium":     ("herb/petal/yarrow", ("#8a8420", "#e8e27c"), "#7a9a58"),
    "phlox":        ("herb/petal/thyme", ("#b08aa6", "#f8eef2"), "#5f8a46"),
    "goldfields":   ("herb/petal/marigold", ("#c08c0c", "#ffe05a"), "#6f9448"),
    "owlsclover":   ("herb/petal/lavender", ("#661a62", "#c85cb4"), "#6a8a48"),
    "sandverbena":  ("herb/petal/chicory", ("#9a1a62", "#f070b4"), "#6a8a48"),
    "desertlily":   ("herb/petal/chamomile", ("#c4bc9c", "#fffff0"), "#7a9a58"),
    "starthistle":  ("herb/petal/arnica", ("#9a8410", "#f0d830"), "#8a9a70"),
    "mustard":      ("herb/petal/coltsfoot", ("#a89410", "#f4e040"), "#7a9a48"),
    "desertmarigold": ("herb/petal/arnica", ("#b08a10", "#ffd820"), "#8a9a78"),
}

SHRUBS = {
    "stiffsage":   dict(california=True, mode="bake", color="#566248", hi=1.2, calm=0.6, top=34, leaf=("wedge", 140, 0.6, 80), mass=dict(box=(31.5, 50.0, 22.0, 14.0), cover=0.55, tips=1.2, steps=(0.56, 0.78, 1.0), seam=1.5, bloomclip=False, stemclip=True, stembase=0.2), stem=("#3c3228", "#7a6a58"), bloom="#b0a070", style="edgewand", keep=0.12, bloomsites="leaves"),   # round 2: denser, calmer, a step darker (a sparse pale spray in game)   # batch 10: solid mass, dark core, lit tips (rig5 3.5: confetti)
    "wildrose":    dict(california=True, mode="bake", color="#4c7a3a", hi=1.25, leaf=("toothed", 140, 0.62, 44), stem=("#6a2a22", "#aa5640"), spines=True, bloom="#d98098", style="dot", keep=0.07),
    "ninebark":    dict(california=True, mode="bake", color="#587a3a", hi=1.25, leaf=("maple5", 140, 0.5, 26), stem=("#6a5444", "#b09478"), bloom="#e2dccc", style="truss", keep=0.06),   # round 2: domed florets (three 3x3 blocks read as white blotches)
    "saltbush":    dict(california=True, mode="bake", color="#585a46", hi=1.3, calm=0.7, top=32, leaf=("wedge", 140, 0.55, 80), mass=dict(box=[(31.5, 50.0, 30.5, 13.0), (31.5, 41.0, 16.0, 10.0), (16.0, 42.0, 11.0, 8.0), (44.0, 41.0, 12.0, 8.0), (30.0, 34.0, 8.0, 5.0)], stemclip=True, stembase=0.2, cover=0.62, ragged=0.2, tips=1.3, steps=(0.56, 0.78, 1.0), seam=1.5), stem=("#6a6454", "#bcb6a0"), bloom="#c88e78", style="tip2x2", keep=0.15, bloomsites="leaves"),   # batch 13 (rig8 4: a small pale ball, bracts unread): 20% wider, a step darker, 2x2 pinkish-tan bract clusters on 15% of the outer tips   # batch 12 (rig7 3.75, a cotton ball): a scruffy mound wider than tall with an uneven top, 10% darker, silver tips, pinkish-tan fruit bracts on the top-edge tips   # round 2: denser clumped leaves (read as a sparse pale speckle)   # batch 10: a thick rounded grey mound (rig5 3.5: a particle burst)   # batch 14 (rig9 4.25: a pancake): a central lift so it is a low dome, stems clipped to the foliage, on cards1
}
FRUITING = {
    "serviceberry": dict(anchor=True, top=22, base="blueberry", leaf=("round", 140, 0.62, 44), stem=("#6a5a48", "#aa9880"),
                         flowering="#dcd6c8", unripe="#b05a6a", ripe="#4a2a5a", thin=0.8),
    "toyon":        dict(anchor=True, base="blueberry", bakecolor="#3a5c2a", hi=1.2, leaf=("toothed", 140, 0.62, 46), stem=("#4a3228", "#8a6a50"),
                         flowering="#dcd6c8", unripe="#d8a040", ripe="#d02a1e"),
    "elderberry":   dict(anchor=True, top=22, base="blueberry", leaf=("toothed", 140, 0.7, 36), stem=("#7a6a4a", "#c0b090"),
                         flowering="#dcd8c0", unripe="#6a3a5a", ripe="#2e3260", thin=0.9),
    "wildgrape":    dict(anchor=True, base="blueberry", top=14, leaf=("grape", 132, 1.0, 12), counter=(1.04, 0.95, 1.12), stem=("#5a4030", "#9a7a5a"),   # batch 10: lobed palmate grape leaves, tendrils, a looser sprawl (rig5 3.75: small generic ovals)
                         flowering="#d8e8b0", unripe="#6a8a3a", ripe="#3a1a4a", thin=0.8),
}

# grass type: (vanilla blade set per height, baked colour, head colour or None, plume)
GRASSES = {
    "reedcanary": {"short": "medium", "medium": "tall", "tall": "verytall", "color": "#6f8a52", "head": "#9a8a68"},
    "pampasgrass": {"short": "medium", "medium": "tall", "tall": "verytall", "color": "#60704a", "tip": "#80805e", "head": "#8f8976", "core": True, "plume": True, "plumelayer": True, "fountain": True},   # batch 17 (rig12 measured render: leaves (82,92,58) from texture (70,82,54), plumes about (200,184,150) from (133,122,96); no colour map applies to pampas anywhere, blocktype, shape or C#): set to the coordinator's render targets, leaves (100,112,72), plumes (215,205,180)   # batch 16 (coordinator rig11: wants dark olive/grey-green blades and cream plumes a step below white; rig11 measured blades (118,129,76), plumes (201,184,151)): blades and tips darker and greyer, plumes 10% darker again   # batch 15 (rig10 measured: plumes rendered (220,201,166), blades (108,123,80), so the texture is live and untinted; plumes 10% darker again, blades warmer toward yellow-olive so they don't read mint against the yellow ground)   # batch 14 (rig9: plumes near-white, blades pale mint): the JSON planes render about x1.22 (plumes) and x1.45 (blades) brighter than the texture, so the textures sit that much darker for a render of plume #c8b898 (shadow #a89878, highlight #ddd0b4) and blades #7e9264   # batch 10: blades only; the plumes are their own planes (plume.png, shapes/block/plant/grass/pampas.json)
    "arundo": {"short": "tall", "medium": "verytall", "tall": "verytall", "color": "#7f9a5a", "head": "#bcae84", "plume": True},
}


def make_wild():
    for name, (sprite, ramp_cols, leaf) in WILD.items():
        d, f = sprite.split("/", 1)
        pet, stem = mt.herb_tiles(f"{VT}/{d}/{f}.png", ramp_cols, leaf)
        for side, fn in (("a", lambda x: x), ("b", lambda x: x[:, ::-1])):
            save(mt.leafdraw.jitter(fn(pet), 3, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/{name}/petal-{side}.png")
            save(fn(stem), f"{TEX}/herb/{name}/stem-{side}.png")


def make_grass():
    rng = np.random.default_rng(91)
    for name, c in GRASSES.items():
        for h in ("short", "medium", "tall", "eaten"):
            for side in ("north", "south"):
                v = "eaten" if h == "eaten" else c[h]
                a = load(f"{VT}/tallgrass/free/{v}-{side}.png")[:, ::-1].copy()
                a = np.roll(a, {"short": 5, "medium": 11, "tall": 17, "eaten": 8}[h], axis=1)
                o = bake(a, c["color"], hi=1.25)
                if h != "eaten" and c.get("head"):
                    rows = np.where(a[..., 3].max(axis=1) > 40)[0]
                    top, bot = rows.min(), rows.max()
                    head = o.copy()
                    for x in range(48):
                        cr = np.where(a[:, x, 3] > 40)[0]
                        if len(cr) and cr.min() <= top + 3 and rng.random() < 0.8:
                            y0 = cr.min()
                            col = hexrgb(c["head"])
                            n = 7 if c.get("plume") else 4
                            for k in range(n):       # a plume or panicle standing above the blade tip
                                yy = y0 - (k if c.get("plume") else 0) + (0 if c.get("plume") else k // 2)
                                for dx in ((0, 1) if c.get("plume") and k < 5 else (0,)):
                                    xx = x + dx
                                    if 0 <= yy < 48 and 0 <= xx < 48 and head[yy, xx, 3] < 40:
                                        head[yy, xx] = [*(col * (0.88 + 0.12 * (k % 2))), 255]
                    if not c.get("plumelayer"):     # (the heads are still drawn, so the random sequence for arundo is unchanged)
                        o = head
                save(o, f"{TEX}/grass/{name}/{h}-{side}.png")
        if c.get("fountain"):     # batch 11 (rig6: dark teal, straight): drawn arching blades, lighter grey-green
            for h in ("short", "medium", "tall"):
                for side in ("north", "south"):
                    save(draw_fountain(c["color"], 3100 + len(h) * 7 + (1 if side == "south" else 0), h, tip=c.get("tip", "#b4b08a")), f"{TEX}/grass/{name}/{h}-{side}.png")
        if c.get("plumelayer"):
            save(draw_plumes(c["head"], 2610, core=c.get("core", False)), f"{TEX}/grass/{name}/plume.png")


def grape_extras():
    """Wild grape (round 2 batch 12, coordinator: read it as a vine, not a bush): on the stem tiles (not climate tinted), two or
    three 3x4 dark purple-blue grape clusters with a highlight, hanging under the leaves at the outer edge (batch 13; batch 14:
    4-6 clusters 5x6), and a few
    1 px tendrils curling out past the leaf outline."""
    ob = f"{TEX}/berrybush/wildgrape"
    for pi, p in enumerate(mt.PARTS):
        rng = np.random.default_rng(880 + pi)
        leaf = load(f"{ob}/leaves/leaves{p}.png")
        stem = load(f"{ob}/stem/stem{p}.png")
        m = leaf[..., 3] > 40
        ys, xs = np.nonzero(m)
        if not len(ys):
            continue

        def put(y, x, c):
            if 0 <= y < 64 and 0 <= x < 64:
                stem[y, x] = [*np.clip(c, 0, 255), 255]
        rim0 = m & ~np.roll(m, -1, 0)      # leaf pixels with air below
        cy_, cx_ = np.nonzero(rim0)
        sel = [(y, x) for y, x in zip(cy_, cx_) if 24 <= y <= 52 and abs(x - 31.5) > 6 and 4 <= x <= 59]
        placed = []
        want = int(rng.integers(4, 7))
        # batch 14 (coordinator rig9: the 3x4 clusters read as 1 px blue dots): 4-6 solid hanging clusters, 5 px wide and 6 deep,
        # deep purple-blue #3a3a6a with #5a5a9a highlights on the upper-left of the berries and a darker underside
        for _ in range(200):
            if not sel or len(placed) >= want:
                break
            y0, x0 = sel[int(rng.integers(len(sel)))]
            if any(abs(x0 - px) < 8 and abs(y0 - py) < 8 for py, px in placed):
                continue
            placed.append((y0, x0))
            put(y0 + 1, x0, hexrgb("#5a4a30"))      # its stalk
            flip = rng.random() < 0.5
            for r, row in enumerate(("xxxxx", "xxxxx", ".xxxx", ".xxx.", "..xx.", "..x..")):
                for q, ch in enumerate(row[::-1] if flip else row):
                    if ch == "x":
                        col = hexrgb("#5a5a9a") if (r + 2 * q) % 4 == 0 else hexrgb("#2a2a50") if r >= 3 and (r + q) % 2 else hexrgb("#3a3a6a")
                        put(y0 + 2 + r, x0 - 2 + q, col)
        rim = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        ry, rx = np.nonzero(rim)
        for _ in range(int(rng.integers(2, 4))):      # tendrils off the outline: out 3-5 px, then a curl
            k = int(rng.integers(len(ry)))
            y, x = int(ry[k]), int(rx[k])
            dx = 1 if x >= 32 else -1
            dy = -1 if y < 40 else 0
            path = [(dx, dy), (dx, 0), (dx, dy), (dx, 0), (0, -1), (-dx, -1), (-dx, 0), (0, 1)][:int(rng.integers(5, 9))]
            for ax, ay in path:
                x, y = x + ax, y + ay
                put(y, x, hexrgb("#7a8a4a") * (0.9 + 0.2 * rng.random()))
        save(stem, f"{ob}/stem/stem{p}.png")


def cheat_tufts():
    """Cheatgrass short/very short (round 2 batch 17, coordinator rig12: the thin cards read as a few dead pale sticks). Painted in
    vanilla's own grass idiom: each tile holds three 16 px columns (u 0 / 5.33 / 10.67, one per card of make_blocktypes.py
    tuft_shape), each a slice of vanilla's tall grass (mediumshort for short, short for very short; north and south slices
    differ) so the blade density and rhythm are vanilla's. The grey is recoloured by height: green-tan in the lower half, straw
    above with a purple-red cast toward the top, and drooping one-sided panicle sprays (a stalk arching over to one side, spikelets
    hanging from its outer edge) on the blade tips of the top 35-40%. Baked colour; the JSON planes render about x1.3 brighter
    (rig12 measured texture (111,88,63) -> render (142,117,81)), so the texture sits that much darker. Run after make_textures'
    make_grasses (it replaces those tiles)."""
    lo1, lo2 = hexrgb("#5a5c38"), hexrgb("#6e6a42")
    straw, purple = hexrgb("#8a7650"), hexrgb("#734a44")
    sp1, sp2 = hexrgb("#7c584c"), hexrgb("#8c7652")
    for h, src in (("short", "mediumshort"), ("veryshort", "short")):
        for side in ("north", "south"):
            v = load(f"{VT}/tallgrass/free/{src}-{side}.png")
            o = np.zeros((48, 48, 4))
            rng = np.random.default_rng(7130 + len(h) * 5 + (1 if side == "south" else 0))
            for col, x_src in enumerate((2, 17, 30)):      # three 16 px slices of vanilla's tile
                sl = v[:, x_src:x_src + 16].copy()
                m = sl[..., 3] > 40
                rows = np.nonzero(m.any(1))[0]
                if not len(rows):
                    continue
                top, bot = int(rows.min()), 47
                lum = sl[..., :3].mean(2) / 145.0
                for y in range(top, bot + 1):
                    t = (bot - y) / max(bot - top, 1)          # 0 at the ground, 1 at the tallest tip
                    if t < 0.5:
                        c = lo1 * (1 - t / 0.5) + lo2 * (t / 0.5)
                    else:
                        f = (t - 0.5) / 0.5
                        c = lo2 * (1 - min(1, f * 2)) + straw * min(1, f * 2)
                        c = c * (1 - 0.25 * f) + purple * (0.25 * f)
                    for x in range(16):
                        if m[y, x]:
                            o[y, col * 16 + x] = [*np.clip(c * (0.82 + 0.3 * (lum[y, x] - 0.85)) * rng.uniform(0.94, 1.05), 0, 255), 255]
                # drooping one-sided panicle sprays on the tips in the top 40%
                lim = top + int(0.4 * (bot - top + 1))
                d = 1 if rng.random() < 0.5 else -1          # the tuft's sprays mostly hang to one side, as cheatgrass's do
                for x in range(16):
                    ys = np.nonzero(m[:, x])[0]
                    if not len(ys) or ys.min() > lim or rng.random() > 0.75:
                        continue
                    y0 = int(ys.min())
                    dd = d if rng.random() < 0.8 else -d
                    path = [(dd, 0), (dd, 1), (dd, 1), (0, 1), (dd, 1)][:int(rng.integers(3, 6))]
                    px, py = x, y0
                    for k, (ax, ay) in enumerate(path):
                        px, py = px + ax, py + ay
                        for qx, qy, cc in ((px, py, sp2 if k % 2 else sp1), (px + dd, py + 1, sp1)):      # the stalk and a spikelet hanging off its outer side
                            if 0 <= qx < 16 and 0 <= qy < 48 and (qx == px or rng.random() < 0.7):
                                o[qy, col * 16 + qx] = [*np.clip(cc * rng.uniform(0.9, 1.06), 0, 255), 255]
            save(o, f"{TEX}/grass/cheatgrass/{h}-{side}.png")


def draw_fountain(color, seed, height, tip="#b4b08a"):
    """Pampas blades (round 2 batch 11): 48x48, 40-50 arching blades from a dense base at the bottom centre, each leaving at an
    angle and bending outward and down like a fountain (vanilla's straight tall-grass blades read as a brush), 2 px at the base,
    1 px above, darker inside, pale grey-green tips."""
    rng = np.random.default_rng(seed)
    o = np.zeros((48, 48, 4))
    base = hexrgb(color)
    L = {"short": 20, "medium": 30, "tall": 40}[height]
    for i in range(int(rng.integers(40, 51))):
        a = rng.uniform(-1.0, 1.0)
        a = np.sign(a) * abs(a) ** 0.8
        k = np.sign(a) * rng.uniform(0.02, 0.05) if abs(a) > 0.12 else rng.uniform(-0.01, 0.01)
        ln = L * rng.uniform(0.6, 1.05)
        x, y = 23.5 + rng.uniform(-4, 4), 47.0
        v = rng.uniform(0.82, 1.08)
        for t in range(int(ln)):
            ang = a + k * t
            x += np.sin(ang)
            y -= np.cos(ang)
            xi, yi = int(round(x)), int(round(y))
            f = t / ln
            col = base * v * (0.72 + 0.4 * f) if f < 0.88 else hexrgb(tip) * v
            for dx in ((0, 1) if t < ln * 0.25 else (0,)):
                if 0 <= yi < 48 and 0 <= xi + dx < 48:
                    o[yi, xi + dx] = [*np.clip(col * (0.85 if dx else 1.0), 0, 255), 255]
    return o


def draw_plumes(color, seed, core=False):
    """Pampas plumes (round 2 batch 10, bigger in batch 11): 32x80, three or four bare straw stalks from the ground, each under a
    big feathery cream plume (a ragged teardrop 7-9 px wide, 24-30 px tall, leaning a little, a shaded side and loose 1 px
    wisps), at staggered heights in the top half."""
    rng = np.random.default_rng(seed)
    o = np.zeros((80, 32, 4))
    col, stalk = hexrgb(color), hexrgb("#a49c70")

    def put(y, x, c):
        if 0 <= y < 80 and 0 <= x < 32:
            o[y, x] = [*np.clip(c, 0, 255), 255]
    xs = [6, 15, 24, 11][:int(rng.integers(3, 5))]
    tops = rng.permutation([1, 8, 15, 22])
    for x0, top in zip(xs, tops):
        x0 += int(rng.integers(-1, 2))
        top = int(top + rng.integers(-1, 2))
        ln = int(rng.integers(24, 31))
        lean = rng.uniform(-0.1, 0.1)
        for y in range(top + ln - 2, 80):      # the stalk
            put(y, int(round(x0 + lean * (y - 79) * 0.2)), stalk * (0.85 + 0.15 * ((y // 3) % 2)))
        for r in range(ln):                   # the plume: tapering to a point at the top, widest low, feathery
            t = r / ln
            w = 0.2 + 3.5 * (t / 0.55) ** 1.4 if t < 0.55 else 3.7 - 1.6 * ((t - 0.55) / 0.45) ** 2    # batch 13: a pointed tip
            cx = x0 + lean * (r - ln)
            for dx in range(-5, 6):
                if abs(dx) > w + 0.5:
                    continue
                if abs(dx) > w - 1 and rng.random() < 0.45:      # a ragged, feathery edge
                    continue
                streak = (dx + r // 6) % 3 == 0 and abs(dx) < w - 0.3      # 1 px darker streaks along the length
                pink = rng.random() < 0.18
                if core and dx == 0 and 0.08 < t < 0.92:      # batch 14: a darker core down the plume
                    f = 0.8
                elif core:      # batch 14 (rig9): highlight #ddd0b4 / base #c8b898 / shadow #a89878 in render (x1.10 / x1 / x0.84)
                    f = 0.84 if streak else (1.10 if dx < 0 else 1.0)
                else:
                    f = 0.74 if streak else (1.04 if dx < 0 else 0.92)
                c = col * f * (0.96 + 0.08 * rng.random())
                if pink:
                    c = c * np.array([1.02, 0.95, 0.9])
                put(top + r, int(round(cx + dx)), c)
            if rng.random() < 0.35:            # a loose wisp
                put(top + r, int(round(cx + (w + 1.5) * (1 if rng.random() < 0.5 else -1))), col * 0.86)
    return o


# ---------------------------------------------------------------- desert plants drawn as sprites on vanilla's cross shape
def _ell(c, cx, cy, rx, ry, cols, rng, spines=True):
    """A flattened pad: filled ellipse, darker rim, pale areoles with a short spine."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1.0:
                k = 0 if d > 0.72 else (1 if (x + y) % 7 else 2)
                c.put(x, y, cols[k])
    if spines:
        for _ in range(int(rx * ry / 3.2)):
            a = rng.uniform(0, 6.28); r = rng.uniform(0.15, 0.85)
            x, y = cx + np.cos(a) * rx * r, cy + np.sin(a) * ry * r
            c.put(x, y, "#e8dcae")


def draw_pricklypear(seed):
    rng = np.random.default_rng(seed)
    c = mt.Canvas(48, 48)
    cols = ["#3f6a52", "#5a8a6c", "#6e9c7a"]
    _ell(c, 24, 38, 8.5, 9.5, cols, rng)
    _ell(c, 15, 22, 6.5, 8, cols, rng)
    _ell(c, 33, 24, 6.5, 8, cols, rng)
    _ell(c, 22, 11, 5.5, 6.5, cols, rng)
    for x, y in ((9, 15), (21, 5), (27, 8), (39, 17), (31, 15)):      # tunas: red-purple fruit on the pad edges
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            c.put(x + dx, y + dy, "#a8325a" if dx + dy < 2 else "#c8486e")
    return c.a


def draw_ocotillo(seed):
    rng = np.random.default_rng(seed)
    c = mt.Canvas(48, 48)
    n = 9
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)
        top_x = 24 + t * 17 + rng.uniform(-2, 2)
        top_y = 47 - (38 - abs(t) * 12 + rng.uniform(-3, 3))
        mid_x = 24 + t * 8
        for k in range(48):
            u = k / 47
            x = (1 - u) ** 2 * (24 + t * 2) + 2 * u * (1 - u) * mid_x + u * u * top_x
            y = 47 + (top_y - 47) * u
            col = "#8a8466" if k % 5 else "#6e6a4e"
            c.put(x, y, col)
            if u > 0.18 and k % 4 == 0:        # small green leaves along the cane
                c.put(x + (1 if i % 2 else -1), y, "#6a9a3c")
        for dx, dy in ((0, 0), (0, 1), (-1, 0), (1, 0), (0, -1)):     # the red flower cluster at the tip
            c.put(top_x + dx, top_y + dy, "#d4301e")
        c.put(top_x, top_y - 2, "#e8582e")
    return c.a


def draw_rosette(seed, agave):
    """Mojave yucca (slender spiky blades on a short trunk) or agave (broad, fleshy, blue-grey blades with a dark tip spine)."""
    rng = np.random.default_rng(seed)
    c = mt.Canvas(48, 48)
    cx, cy = 24, 33 if not agave else 38
    if not agave:
        for y in range(cy, 48):
            for x in (23, 24, 25):
                c.put(x, y, "#6a5a3c" if (x + y) % 3 else "#8a7a52")
    cols = ["#5f7a52", "#7c9a62", "#a2b684"] if not agave else ["#5a7a76", "#7c9c94", "#a8c0b2"]
    nb = 21 if not agave else 13
    for i in range(nb):
        a = np.pi * (-0.42 + 0.84 * i / (nb - 1)) + rng.uniform(-0.05, 0.05)       # off vertical
        ln = (30 if not agave else 27) * rng.uniform(0.8, 1.0) * (1 - 0.35 * abs(a) / 1.45)
        wd = 1 if not agave else 4
        for k in range(int(ln * 2)):
            u = k / (ln * 2)
            x, y = cx + np.sin(a) * ln * u, cy - np.cos(a) * ln * u
            w = wd * (1 - u * 0.9) if agave else 1.0
            for s in range(-int(w), int(w) + 1):
                c.put(x + s * np.cos(a), y + s * np.sin(a), cols[0 if s < 0 else (2 if s > 0 else 1)])
        tip = (cx + np.sin(a) * ln, cy - np.cos(a) * ln)
        c.put(tip[0], tip[1], "#4a3a28" if agave else "#8a7a42")
    if agave:      # a few teeth are too small to show: a pale centre spike
        for y in range(cy - 6, cy + 1):
            c.put(cx, y, "#b8c8b0")
    return c.a


def make_desert():
    """Retired 2026-12-13: the desert plants are box models now (make_desert3d.py); the sprites below are kept for reference."""
    return




def draw_ivy_carpet(seed=700, top_layer=False):
    """English ivy as a ground carpet: glossy dark 3 to 5 lobed leaves, pale veins. Round 2 (2026-12-13): drawn on 48 px and the
    middle 32 px kept, so the leaves cover the whole tile (draw_leaves keeps its leaf centres 9 px off the edge: on 32 px that was a
    14 px blob, and on the vanilla upright 3-face shape the ivy stood up as a dark ball), inside a ragged round edge that trails
    1-2 px tendrils. The top layer's tile (top_layer) adds a few lighter lobed leaves with a pale midrib and vein pixels, so the
    leaf shapes read at a few blocks (the coordinator: a uniform dark blob)."""
    a = mt.leafdraw.draw_leaves("maple5", seed, tone=105, scale=0.55, count=52, size=48, top=6)[8:40, 8:40].copy()
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:32, 0:32]
    ang = np.arctan2(yy - 15.5, xx - 15.5)
    rad = 13.5 + 1.8 * np.sin(3 * ang + rng.uniform(0, 6.3)) + 1.2 * np.sin(5 * ang + rng.uniform(0, 6.3))   # a ragged round patch
    a[np.hypot(yy - 15.5, xx - 15.5) > rad, 3] = 0
    if top_layer:
        # 5 lighter ivy leaves (a 7x7 three-lobed sprite: darker rim, light blade, pale midrib and side veins), some flipped
        sprite = ["...#...", "..#x#..", "##xMx##", "#xxMxx#", "#xMMMx#", ".##x##.", "...#..."]
        for k in range(5):
            cy, cx = int(rng.integers(5, 21)), int(rng.integers(5, 21))
            v = float(rng.integers(140, 156))
            rows = sprite[::-1] if rng.random() < 0.5 else sprite
            tr = rng.random() < 0.5
            for r in range(7):
                for c in range(7):
                    ch = rows[c][r] if tr else rows[r][c]
                    if ch == ".":
                        continue
                    t = {"#": 0.66, "x": 1.0, "M": 1.28}[ch]
                    a[cy + r, cx + c] = [min(255, v * t)] * 3 + [255]
    # tendrils: 6 one-pixel runs of 1-2 px out from the edge, dark stems
    edge = [(int(y), int(x)) for y, x in zip(*np.nonzero(a[..., 3] > 0)) if 1 < y < 30 and 1 < x < 30 and
            (a[y - 1, x, 3] == 0 or a[y + 1, x, 3] == 0 or a[y, x - 1, 3] == 0 or a[y, x + 1, 3] == 0)]
    for k in rng.choice(len(edge), size=min(6, len(edge)), replace=False):
        y, x = edge[k]
        dy, dx = int(np.sign(y - 15.5)), int(np.sign(x - 15.5))
        for t in range(1, int(rng.integers(2, 4))):
            yy2, xx2 = y + dy * t, x + (dx * t if rng.random() < 0.5 else 0)
            if 0 <= yy2 < 32 and 0 <= xx2 < 32:
                a[yy2, xx2] = [70, 70, 70, 255]
    return a


def ivy_shape(path):
    """A low mat: four leaf layers lying almost flat 0.2 to 2.6 units above the ground, each turned and shifted, tilted 6-14 degrees,
    so from the side the carpet has a ragged 2-3 px edge and from above it covers the block. One up face each (OpaqueNoCull draws
    both sides), shade off, the baked tile (no climate tint), a little wind on the raised corners."""
    import json, math, random
    rng = random.Random(41)
    els = []
    for k, (y, tex) in enumerate(((0.2, "#all"), (1.0, "#all2"), (1.8, "#all"), (2.6, "#all2"))):
        w = 17.0 if k < 2 else 13.0
        dx, dz = rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5)
        el = {"name": f"Mat{k}", "from": [8 - w / 2 + dx, y, 8 - w / 2 + dz], "to": [8 + w / 2 + dx, y, 8 + w / 2 + dz], "shade": False,
              "rotationOrigin": [8.0, y, 8.0], "rotationY": float(rng.choice([0, 22.5, 45, 67.5]) + k * 90 % 360),
              "faces": {"up": {"texture": tex, "uv": [0.0, 0.0, 16.0, 16.0], "windMode": [1, 1, 1, 1], "windData": [1, 1, 1, 1]}}}
        if k:
            el["rotationX"] = round(rng.choice([-1, 1]) * rng.uniform(6, 14), 1)
        els.append(el)
    data = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {},
            "textures": {}, "elements": els}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent="\t")


def make_ivy():
    for i, seed in ((1, 700), (2, 703)):
        a = draw_ivy_carpet(seed, top_layer=(i == 2))
        save(bake(a, "#2f5a2c", ref=105.0, hi=1.3 if i == 1 else 1.75), f"{TEX}/herb/englishivy{'' if i == 1 else '2'}.png")   # the top layer's light leaves and midribs need the headroom
    ivy_shape(os.path.join(mt.SHP, "englishivy.json"))


def make_knotweed():
    leaf64 = mt.leafdraw.draw_leaves("round", 710, tone=140, scale=1.5, count=18, size=64, calm=0.8)
    save(bake(leaf64, "#82ac46", ref=140.0, hi=1.3), f"{TEX}/knotweed/leaves-large.png")
    leaf32 = mt.leafdraw.draw_leaves("round", 711, tone=140, scale=0.8, count=10, size=32, calm=0.8)
    save(bake(leaf32, "#8ab44c", ref=140.0, hi=1.3), f"{TEX}/knotweed/leaves-small.png")
    st = load(f"{VT}/bamboo/stem-green.png")
    out = bake(st, "#7e9a52", hi=1.1)
    rng = np.random.default_rng(715)
    ys, xs = np.nonzero(out[..., 3] > 40)
    for y, x in zip(ys, xs):          # purple-red speckles and node rings (Fallopia stems are mottled)
        if rng.random() < 0.16 or y % 8 == 0:
            out[y, x, :3] = hexrgb("#8a3a3a") if y % 8 else hexrgb("#6a5a3a")
    save(out, f"{TEX}/knotweed/stem.png")


def main():
    make_wild()
    for n, c in SHRUBS.items():
        mt.make_shrub(n, c)
    for n, c in FRUITING.items():
        mt.make_fruiting(n, c)
        for h in mt.HEALTH:       # fewer blossoms: vanilla's flowering stage is a light scatter, not a sheet
            for p in mt.PARTS:
                f = f"{TEX}/berrybush/{n}/berries/{h}/flowering{p}.png"
                save(mt.thin(load(f), 0.55, 700 + len(n) + len(p)), f)
    grape_extras()
    make_grass()
    cheat_tufts()
    make_desert()
    make_ivy()
    make_knotweed()
    for n in WILD:
        mt.pot_wild(n)
    print("p2 done")


if __name__ == "__main__":
    main()
