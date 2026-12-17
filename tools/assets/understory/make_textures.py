"""
Understory plant textures and shapes for Real World, derived from Vintage Story's own (docs/VEGETATION.md, "Understory").

Vanilla plant textures are mostly greyscale (mean about #8c8c8c): the game tints them by the climate (climatePlantTint) and the
season, so a leaf texture only needs its tone changed. Berries and flowers are coloured: they are recoloured here by luminance,
so vanilla's pixel pattern is kept. Where no vanilla pattern fits (most leaves, oxalis, trillium, beargrass, bunchgrass) the
texture is drawn (leafdraw.py).

Run (repeatable, overwrites):  tools/.venv/Scripts/python.exe tools/assets/understory/make_textures.py
Reads vanilla from the game (VS_ROOT or VINTAGE_STORY, default G:/Games/Vintagestory; VS_SURVIVAL names the survival assets
folder directly), writes realworldassets/assets/realworldassets/ (Real World Asset Pack).
"""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leafdraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mods import CONTENT  # noqa: E402

VANILLA = os.environ.get("VS_SURVIVAL") or os.path.join(
    os.environ.get("VS_ROOT") or os.environ.get("VINTAGE_STORY") or r"G:\Games\Vintagestory", "assets", "survival")
OUT = str(CONTENT)  # the content mod, Real World Asset Pack
TEX = os.path.join(OUT, "textures", "block", "plant")
SHP = os.path.join(OUT, "shapes", "block", "plant")
VT = os.path.join(VANILLA, "textures", "block", "plant")
VS = os.path.join(VANILLA, "shapes", "block", "plant")


LIFT = 1.0    # pass 1 lifted baked leaves by 1.22, which turned them minty beside vanilla's olive blueberry (pass 2 review)
# graphics push r1 (2026-12-13, docs/reviews/graphics/shrubs-r1.md): drawn bush leaves at 0.7 of their size and 1.25 times as many,
# so a tile covers about 0.6 as much (0.18-0.19 against vanilla blueberry's 0.08) and the sprites are vanilla's few-pixel leaves
LEAF_SIZE, LEAF_COUNT = 0.7, 1.25


def _leaf_args(leaf):
    kind, tone, sc = leaf[:3]
    n = leaf[3] if len(leaf) > 3 else None
    if not n:   # the thread and broom strokes (default counts) stay as they are
        return kind, tone, sc, None
    return kind, tone, sc * LEAF_SIZE, int(round(n * LEAF_COUNT))


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=float)


def save(arr, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(path)


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def gain(a, g, contrast=1.0):
    """Greyscale (climate-tinted) texture: darker or lighter, optionally more contrast."""
    o = a.copy()
    o[..., :3] = ((o[..., :3] - 128.0) * contrast + 128.0) * g
    return o


def bake(a, color, ref=None, hi=1.25, lo=0.45):
    """Replace the colour by `color`, keeping the shading: luminance relative to the opaque pixels' mean, highlights capped
    so a baked leaf never blows out to white."""
    o = a.copy()
    l = lum(a)
    m = a[..., 3] > 40
    ref = ref or (l[m].mean() if m.any() else 128.0)
    f = np.clip(l / ref, lo, hi)[..., None]
    o[..., :3] = (hexrgb(color) if isinstance(color, str) else color) * f
    # a little hue jitter per pixel (vanilla's hand-painted pixels are never one flat colour)
    rng = np.random.default_rng(int(l.sum()) % 99991)
    o[..., :3] *= 1 + rng.uniform(-0.035, 0.035, size=o.shape[:2] + (3,))
    return o


def ramp(a, dark, light):
    """Map luminance (normalised over the opaque pixels) onto a dark..light colour ramp."""
    o = a.copy()
    l = lum(a)
    m = a[..., 3] > 40
    lo, hi = (np.percentile(l[m], 3), np.percentile(l[m], 97)) if m.any() else (0, 255)
    t = np.clip((l - lo) / max(hi - lo, 1), 0, 1)[..., None]
    o[..., :3] = hexrgb(dark) * (1 - t) + hexrgb(light) * t
    return o


def _lighter(col, k):
    return col + (255 - col) * k


def blooms(src, color, seed, keep=0.6, style="dot"):
    """Flower or fruit marks in `color`, placed where vanilla's berry texture has dots (so the pattern matches), only a share of
    them. Styles: dot (2x2 like vanilla's berries), plume (a drooping cream teardrop), truss (a 5x4 ball), panicle (5x5 mixed
    cream), cluster (three 3x3 white berries), pea (3x3 pea flower), head (3x3 gold head), urn (hanging pink urns), wand (a thin
    tan stalk), orange (2x2 with an orange centre), cone (one conical red cluster, a few per tile)."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(src)
    H, W = out.shape[:2]
    col = hexrgb(color)

    def put(y, x, c):
        if 0 <= y < H and 0 <= x < W:
            out[y, x] = [*np.clip(c, 0, 255), 255]

    ys, xs = np.nonzero(src[..., 3] > 40)
    sites = list(zip(ys, xs))
    if style == "cone":
        sites.sort()
        taken = []
        for y, x in sites:
            if len(taken) >= 2 or any(abs(x - tx) < 14 for _, tx in taken) or y < 4:
                continue
            taken.append((y, x))
            for r, w in enumerate((1, 2, 2, 3, 3, 2, 1)):     # graphics push r1: smaller (was up to 6 x 9 px, then 4 x 8: blocky in game)
                for k in range(w):
                    if 0 < r < 6 and rng.random() < 0.18:    # gaps between the berries
                        continue
                    dark = rng.random() < 0.3
                    put(y + r, x - w // 2 + k, hexrgb("#8e1414") if dark else col * (1.12 if (r + k) % 3 == 0 else 1.0))
        return out
    if style in ("tipclump", "edgewand", "tip2x2"):     # round 2 batch 10 (rabbitbrush): flowers only at the top edge of the mass (a leaf pixel with air above)
        a = src[..., 3] > 40
        rows = np.nonzero(a.any(axis=1))[0]
        lim = rows.min() + 0.4 * (rows.max() - rows.min()) if len(rows) else 0
        sites = [(y, x) for y, x in sites if y > 0 and not a[y - 1, x] and y <= lim]
    for y, x in sites:
        if rng.random() > keep:
            continue
        if style == "tip2x2":     # batch 13 (saltbush fruit bracts): a 2x2 cluster on the tip, a light and a shaded pixel
            for dy, dx, f in ((-1, 0, 1.12), (-1, 1, 1.0), (0, 0, 0.96), (0, 1, 0.78)):
                put(y + dy, x + dx, col * f)
            continue
        if style == "edgewand":   # batch 11 (stiff sagebrush): a stiff 5-8 px flower spike standing up from the top of the cushion
            for r in range(1, int(rng.integers(5, 9))):
                put(y - r, x, col * (1.08 if r % 2 else 0.84) if r > 2 else hexrgb("#6a6450"))
            continue
        if style == "tipclump":   # an irregular 2-4 px clump of tiny heads, a lighter top pixel, a shaded one under it
            for dy, dx in [(0, 0)] + [((-1, 0), (0, 1), (0, -1), (-1, 1), (1, 0), (-1, -1))[j] for j in rng.permutation(6)[:int(rng.integers(1, 4))]]:
                put(y + dy, x + dx, _lighter(col, 0.3) if dy < 0 else (col * 0.8 if dy > 0 else col * (0.92 + 0.16 * rng.random())))
            continue
        if style == "plume":      # a small cluster of short drooping cream sprays at the branch tip (not one long white stick)
            tones = [col, col * 0.84, col * 0.7]
            for ox, oy, n in ((0, 0, 6), (-3, 1, 4), (3, 2, 4)):
                for r, w in enumerate((3, 4, 4, 3, 2, 1)[:n]):
                    for k in range(w):
                        put(y + oy + r, x + ox - w // 2 + k, tones[int(rng.integers(0, 3)) if rng.random() < 0.5 else 0])
        elif style == "truss":    # graphics push r1: a 5x5 ball of florets with gaps (was a solid 7x7 plate)
            for r, w in enumerate((3, 5, 5, 3, 1)):
                for k in range(w):
                    if 0 < r < 4 and rng.random() < 0.2:
                        continue
                    c = _lighter(col, 0.4) if r == 0 else (col * 0.8 if r >= 3 else col * (1.0 if (r + k) % 2 else 0.9))
                    put(y + r, x - w // 2 + k, c)
        elif style == "panicle":
            tones = [col, _lighter(col, 0.5), col * 0.84]
            for r, w in enumerate((2, 4, 5, 5, 3)):
                for k in range(w):
                    put(y + r, x - w // 2 + k, tones[int(rng.integers(0, 3))])
        elif style == "cluster":
            for dy, dx in ((0, 0), (1, 3), (3, 1)):
                for r in range(3):
                    for k in range(3):
                        if (r, k) in ((0, 0), (0, 2)) and rng.random() < 0.5:
                            continue
                        put(y + dy + r, x + dx + k, col * 0.78 if r == 2 else (col if (r, k) != (0, 0) else _lighter(col, 0.0)))
        elif style == "berries2":     # round 2 (snowberry): two or three 2x2 berries with gaps, a light and a shaded pixel each
            for dy, dx in ((0, 0), (1, 3), (3, 1))[:2 + int(rng.random() < 0.5)]:
                for r in range(2):
                    for k in range(2):
                        put(y + dy + r, x + dx + k, _lighter(col, 0.5) if (r, k) == (0, 0) else (col * 0.72 if (r, k) == (1, 1) else col))
        elif style == "spray":        # round 2 (ocean spray): a drooping panicle, 1 px florets either side of a hanging stalk, with gaps
            tones = [col, col * 0.86, _lighter(col, 0.4), col * 0.74]
            ln = int(rng.integers(5, 8))
            for r in range(ln):
                sx = x + (r * 2) // ln         # the panicle bends outward as it hangs
                put(y + r, sx, tones[int(rng.integers(0, 4))])
                for side in (-1, 1):
                    if rng.random() < (0.75 if r < ln - 2 else 0.35):
                        put(y + r, sx + side, tones[int(rng.integers(0, 4))])
                    if r % 2 == 1 and r < ln - 2 and rng.random() < 0.4:
                        put(y + r, sx + 2 * side, tones[int(rng.integers(0, 4))])
        elif style == "pea":      # graphics push r1: a 2x2 pea flower with a darker keel pixel (was a 3x3 block)
            for r in range(2):
                for k in range(2):
                    put(y + r, x + k, col * 0.78 if (r == 1 and k == 1) else col * (1.06 if r == 0 else 1.0))
        elif style == "stalkhead":    # brittlebush: a 2x2 head on a bare 1 px stalk 4-6 px above the leaf site (heads held over the dome)
            sl = int(rng.integers(4, 7))
            for r in range(1, sl + 1):
                put(y - r, x, hexrgb("#8a8670") * (0.92 + 0.08 * (r % 2)))
            for dy, dx in ((0, -1), (0, 0), (0, 1), (1, -1), (1, 0), (1, 1), (2, 0)):     # r1 batch 12: a 3x3 daisy head (was 2x2)
                put(y - sl - 1 - dy, x + dx, hexrgb("#c07a1c") if (dy, dx) == (1, 0) else (_lighter(col, 0.2) if dy == 2 else col))
        elif style == "head":
            for r in range(3):
                for k in range(3):
                    put(y + r, x + k, _lighter(col, 0.35) if (r, k) == (0, 1) else col)
        elif style == "urn":
            top, bot = col, _lighter(col, 0.55)
            for dy, dx in ((0, 0), (1, 2), (1, -2), (3, 0)):
                put(y + dy, x + dx, top)
                put(y + dy, x + dx + 1, top)
                put(y + dy + 1, x + dx, bot)
                put(y + dy + 1, x + dx + 1, bot)
                put(y + dy + 2, x + dx, bot * 0.95)
        elif style == "wand":
            for r in range(rng.integers(6, 9)):
                put(y - r, x, col * (0.9 + 0.1 * (r % 2)))
        elif style == "catkin":    # a drooping 1x5 olive-brown catkin
            for r in range(5):
                put(y + r, x, col * (1.0 if r % 2 else 0.88))
        elif style == "orange":
            for dy, dx, f in ((0, 0, 1.0), (0, 1, 1.05), (1, 0, 1.0), (1, 1, 0.8)):
                put(y + dy, x + dx, col * f)
            put(y, x, hexrgb("#e8a840"))
        else:
            for dy, dx, f in ((0, 0, 1.2), (0, 1, 1.0), (1, 0, 1.0), (1, 1, 0.8)):
                put(y + dy, x + dx, col * f)
    return out


def fatten(a):
    """Grow every opaque pixel one px right and down (2x2 berries become 3x3), keeping the source colour."""
    o = a.copy()
    h, w = a.shape[:2]
    for dy, dx in ((0, 1), (1, 0), (1, 1)):
        sh = np.zeros_like(a)
        sh[dy:, dx:] = a[:h - dy, :w - dx]
        m = (o[..., 3] < 40) & (sh[..., 3] > 40)
        o[m] = sh[m]
    return o


def thin(a, keep, seed):
    """Keep only a share of the 4x4 cells of a sprite (fewer berries)."""
    rng = np.random.default_rng(seed)
    o = a.copy()
    for y in range(0, a.shape[0], 4):
        for x in range(0, a.shape[1], 4):
            if rng.random() > keep:
                o[y:y + 4, x:x + 4, 3] = 0
    return o


def _smooth_noise(rng, cells=8, size=64):
    """Low-frequency noise in -1..1 (a coarse grid, bilinear up to size): a ragged but not speckled edge."""
    g = rng.uniform(-1, 1, size=(cells + 1, cells + 1))
    t = np.linspace(0, cells, size)
    i = np.minimum(t.astype(int), cells - 1)
    f = t - i
    a = g[i][:, i] * (1 - f)[None, :] + g[i][:, i + 1] * f[None, :]
    b = g[i + 1][:, i] * (1 - f)[None, :] + g[i + 1][:, i + 1] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def mass_body(seed, box, ragged=0.12, size=64):
    """A ragged ellipse (cx, cy, rx, ry) over the tile: the shrub mass. Returns (inside mask, normalised radius 0..1+).
    box may be a list of ellipses (batch 12: a main mound with 2-3 bumps, not a sphere): their union."""
    yy, xx = np.mgrid[0:size, 0:size]
    boxes = box if isinstance(box, list) else [box]
    e = np.min([np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) for cx, cy, rx, ry in boxes], axis=0)
    inside = e <= 1.0 + ragged * _smooth_noise(np.random.default_rng(seed), 8, size)
    return inside, e


def massify(leaf, seed, tone, box, cover=0.6, calm=1.0, clip=True, ragged=0.12, steps=(0.62, 0.8, 1.0), tips=1.28,
            blob=(1.0, 2.6), minbit=6, seam=0.0):
    """Round 2 batch 10 (coordinator, rig5: the desert scrub read as pixel confetti, small isolated leaf bits in one flat pale
    value). Vanilla's bush leaves read as a solid plant by clustered shapes with a dark core and lit edges. On a grey leaf tile
    (before bake): clip it to a ragged ellipse (box = cx, cy, rx, ry in tile px), fill the ellipse with 3-6 px leaf clumps until
    `cover` of it is opaque, drop the leftover lone pixels, then shade it in three value steps, darker toward the centre and
    the bottom of the mass, with the pale pixels left on the upper and outer edge (tips). cover=0 only shades.
    seam (batch 11, rig6: a vertical line down every bush where all the crossed planes' centre columns meet): within this many px
    of the tile's centre column most pixels are dropped and the rest darkened, so the shared axis reads as shadow."""
    rng = np.random.default_rng(seed + 4049)
    o = leaf.copy()
    H, W = o.shape[:2]
    inside, e = mass_body(seed, box, ragged, H)
    if clip:
        o[~inside, 3] = 0
    cap = int(tone * 1.4)
    tries = 0
    while cover > 0 and (o[..., 3] > 40)[inside].mean() < cover and tries < 4000:
        tries += 1
        ys, xs = np.nonzero(inside)
        k = int(rng.integers(len(ys)))
        cy, cx = ys[k], xs[k]
        r = rng.uniform(*blob)
        v = int(np.clip(tone + int(calm * rng.choice([-26, -12, 0, 10, 20])), 35, cap))
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                y, x = cy + dy, cx + dx
                if 0 <= y < H and 0 <= x < W and dx * dx + dy * dy <= r * r and rng.random() > 0.18 and (inside[y, x] or not clip):
                    vv = int(np.clip(v + rng.integers(-6, 7) + (14 if dy < 0 and rng.random() < 0.3 else 0), 30, cap))
                    o[y, x] = [vv, vv, vv, 255]
    from scipy import ndimage
    m = o[..., 3] > 40
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if n:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        small = np.isin(lab, 1 + np.nonzero(sizes < minbit)[0])
        o[small, 3] = 0     # lone pixels and specks (the confetti), and loose bits off the edge
    m = o[..., 3] > 40
    boxes = box if isinstance(box, list) else [box]
    top, bottom = min(b[1] - b[3] for b in boxes), max(b[1] + b[3] for b in boxes)
    yy = np.mgrid[0:H, 0:W][0]
    yf = np.clip((yy - top) / (bottom - top), 0, 1)    # 0 at the top of the mass, 1 at its bottom
    light = 0.55 * np.clip(e, 0, 1) + 0.45 * (1 - yf) + rng.uniform(-0.07, 0.07, size=(H, W))
    f = np.where(light < 0.4, steps[0], np.where(light < 0.62, steps[1], steps[2]))
    above = np.roll(m, 1, 0)
    above[0] = False
    side = np.roll(m, 1, 1) & np.roll(m, -1, 1)
    edge = m & (~above | ~side) & (light > 0.5)
    f = np.where(edge, f * tips, f)
    o[..., :3] = np.where(m[..., None], o[..., :3] * f[..., None], o[..., :3])
    if seam:
        xx = np.mgrid[0:H, 0:W][1]
        near = (np.abs(xx - (W - 1) / 2.0) < seam) & (e < 0.8)    # batch 12: not at the rim (it cut a notch in the top)
        drop = near & (rng.random((H, W)) < 0.5)
        o[drop, 3] = 0
        o[near & ~drop, :3] *= 0.7
    return o, inside


# ---------------------------------------------------------------- berry bushes (fruiting, harvestable)
PARTS = [f"{k}{i}" for k in ("center", "inside") for i in (1, 2, 3)]
STAGES = ("flowering", "unripe", "ripe")
HEALTH = ("bountiful", "healthy", "struggling")

# base: vanilla bush whose stems/berry pattern is used; leaf: (drawn kind, mean grey, scale) or gain/contrast on vanilla's
# leaves (the climate tints the grey); stem: stem colour ramp; flowering/unripe/ripe: berry colours
FRUITING = {
    "salal":        dict(anchor=True, top=34, base="blueberry", bakecolor="#4a621c", hi=1.15, leaf=("broad", 140, 0.62, 40), stem=("#4a3022", "#8a6a4a"),
                         flowering="#f6e8e8", unripe="#a86a7a", ripe="#3a2a5a", fat=True),
    "huckleberry":  dict(base="blueberry", gain=1.0, contrast=1.0, stem=("#4a7a2a", "#8ab84a"),
                         flowering="#e59aa2", unripe="#e0b040", ripe="#e03040", thin=0.5),
    # evergreen huckleberry (Vaccinium ovatum): small, thick, glossy dark leaves (baked, so it stays green in winter), reddish twigs,
    # pink-white bells, red then blue-black berries
    "evergreenhuckleberry": dict(anchor=True, top=24, base="blueberry", bakecolor="#4c6a24", hi=1.2, leaf=("toothed", 140, 0.62, 56), stem=("#5a2a20", "#a05a44"),
                         flowering="#f0d4d8", unripe="#b8404e", ripe="#2c2656", thin=0.6),
    "salmonberry":  dict(anchor=True, top=22, base="raspberry", gain=1.0, contrast=1.0, leaf=("trifoliate", 150, 0.48, 48), stem=("#6a4a22", "#b88a4a"),
                         flowering="#c4327c", unripe="#d8c46e", ripe="#f2882c"),
    "thimbleberry": dict(anchor=True, top=22, base="raspberry", gain=1.0, contrast=1.0, leaf=("maple5", 160, 0.55, 26), stem=("#6a5440", "#b8a284"),
                         flowering="#f7f3ea", unripe="#d8a090", ripe="#d4202e"),
    "blackberry":   dict(base="blackberry", gain=0.9, contrast=1.0, stem=("#241418", "#5a3030"),
                         flowering="#f6eaf0", unripe="#b83a3a", ripe="#2a1a3a", fat=True),
    "oregongrape":  dict(anchor=True, top=34, base="blueberry", bakecolor="#42601b", hi=1.2, leaf=("holly", 140, 0.42, 26), stem=("#3a2e1e", "#7a6644"),
                         flowering="#eccb2c", unripe="#6a8458", ripe="#4a6aa0", fat=True),
    # Washington (2026-12-12): thinleaf huckleberry (Vaccinium membranaceum): deciduous, thin finely toothed leaves, purple-black berries
    "mountainhuckleberry": dict(anchor=True, top=22, base="blueberry", leaf=("toothed", 140, 0.6, 50), stem=("#5a6a30", "#9aa860"),
                         flowering="#ead2c8", unripe="#a04a58", ripe="#34204c", thin=0.7),
}


def anchor_marks(o, body):
    """Clear berry/flower pixels that have no leaf or stem pixel within 1 px (8-neighbourhood)."""
    near = body.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(body, dy, 0), dx, 1)
    o = o.copy()
    o[~near, 3] = 0
    return o


def make_fruiting(name, c):
    vb = os.path.join(VT, "berrybush", c["base"])
    ob = os.path.join(TEX, "berrybush", name)
    body = {}
    for pi, p in enumerate(PARTS):
        if "leaf" in c:
            kind, tone, sc, n = _leaf_args(c["leaf"])
            leaf = leafdraw.draw_leaves(kind, 100 + pi * 7 + len(name), tone=tone, scale=sc, count=n, top=c.get("top", 12))
        else:
            leaf = gain(load(f"{vb}/leaves/leaves{p}.png"), c["gain"], c["contrast"])
        if "bakecolor" in c:
            leaf = bake(leaf, hexrgb(c["bakecolor"]) * LIFT, ref=float(c["leaf"][1]), hi=c.get("hi", 1.25))
        if c.get("counter"):     # round 2 batch 12 (wild grape): a faint counter-tint, so the climate tint lands about 10% less saturated
            leaf[..., :3] = np.clip(leaf[..., :3] * np.array(c["counter"]), 0, 255)
        save(leaf, f"{ob}/leaves/leaves{p}.png")
        stem = ramp(load(f"{vb}/stem/stem{p}.png"), *c["stem"])
        save(stem, f"{ob}/stem/stem{p}.png")
        body[p] = (leaf[..., 3] > 40) | (stem[..., 3] > 40)
    for h in HEALTH:
        for s in STAGES:
            for p in PARTS:
                src = load(f"{vb}/berries/{h}/{s}{p}.png")
                o = bake(src, c[s], hi=1.4)
                if c.get("fat") and False:     # pass 3: ripe berries stay at vanilla's 2x2 too
                    o = fatten(o)
                if c.get("thin") and s != "flowering":
                    o = thin(o, c["thin"], 900 + len(name) + len(p) + len(s))
                if c.get("anchor"):     # round 2: drop marks with no leaf or stem within 1 px (they hung in the air beside drawn leaves)
                    o = anchor_marks(o, body[p])
                save(o, f"{ob}/berries/{h}/{s}{p}.png")


# ---------------------------------------------------------------- non-fruiting shrubs
# mode "tint": the leaf stays grey and takes the climate colour; mode "bake": a fixed colour (silvery, evergreen...)
# leaf: (drawn kind, mean grey, scale); bloom: colour, or (center, inside) colours; style: dot or plume
SHRUBS = {
    "sagebrush":   dict(mode="bake", color="#4c5249", hi=1.1, calm=0.8, top=14, bot=49, mass=dict(box=[(31.5, 35.0, 22.0, 14.0), (19.0, 31.0, 9.0, 8.0), (44.0, 30.0, 9.0, 8.0), (31.5, 22.0, 9.0, 6.0)], cover=0.6, ragged=0.16, blob=(0.8, 1.8), tips=1.2, steps=(0.56, 0.78, 1.0), seam=2.5, stemclip=True, stembase=0.25, trunks=True), leaf=("sagetuft", 110, 1.0, 70), stem=("#3e3a34", "#7c766a"), bloom="#a88e5e", style="wand", keep=0.05),   # round 2 (coordinator): tiny three-tipped leaves massed into a dense mound (was big oak-like clumps), held above a visible gnarled grey-brown woody base; on the doubled dense1 shape   # batch 14 (rig9: a row merged into one flat-topped hedge; a dark streak under it): a smaller round crown with three bumps so the top dips at the block borders, stems clipped to the foliage, on cards1 with per-alternate scale 0.82-1.1   # batch 16 (rig11: a chalk-white hedge wall to the soil): a step darker, the crown lifted to row 49 over thin twisted grey-brown trunks in the bottom quarter (sky and ground between them), sizes 0.6-1.1
    "bitterbrush": dict(mode="bake", color="#66784e", hi=1.05, calm=0.7, top=20, leaf=("wedge", 140, 0.8, 70), stem=("#2e2218", "#6a5240"), bloom="#e2c858", style="dot", keep=0.16),   # round 2: darker green, small pale-yellow flowers (read washed-out and pale in the steppe run)
    "rabbitbrush": dict(mode="bake", color="#536244", hi=1.2, calm=0.7, leaf=("thread", 140, 1.0), mass=dict(box=(31.5, 30.0, 20.0, 22.0), cover=0.5, clip=False, tips=1.2, steps=(0.56, 0.78, 1.0), seam=2.5),  stem=("#8a866a", "#b8b49a"), bloom="#c89a1c", style="tipclump", keep=0.14, bloomsites="leaves"),   # round 2 batch 10 (rig5 3.5: confetti, pasted-on square heads): a solid rounded mass, dark core, lit tips; irregular 2-4 px flower clumps at the top edge only   # round 2: grey-green not white, fewer deeper-gold heads
    "manzanita":   dict(mode="bake", color="#557a52", hi=1.3, leaf=("round", 140, 0.8, 50), stem=("#6a2418", "#b4553a"), fatstem=True, bloom="#a2522e", style="dot", keep=0.14),   # round 2: summer fruit (rusty "little apples") instead of the spring urns (read as a pink-white band), greyer green leaves
    "rhododendron": dict(mode="bake", color="#2f5a2e", leaf=("ellipse", 108, 0.55, 30), stem=("#2e2218", "#6a5240"), bloom="#e88eb7", style="truss", keep=0.16),
    "oceanspray":  dict(mode="bake", color="#4f7a4a", calm=0.8, top=22, leaf=("toothed", 140, 0.72, 44), stem=("#4a3022", "#8a6a50"), bloom=("#ebe2c0", "#cfc49a"), style="spray", keep=0.32),   # round 2: drooping 3 px panicles (the plume teardrops read as flat cream blotches in game)
    "snowberry":   dict(mode="bake", color="#41652f", leaf=("small", 140, 0.9, 52), stem=("#5a4a30", "#a08c62"), bloom="#e6e6dc", style="berries2", keep=0.2),   # round 2: 2x2 berries with gaps (three 3x3 berries read as white paper scraps in game)
    "scotchbroom": dict(mode="bake", color="#4e7034", leaf=("broom", 140, 2.4, 28), stem=("#2a4a22", "#5a8a46"), bloom="#e6b81a", style="pea", keep=0.05, bloomjit=True, bloomsites="leaves"),   # round 2: long dense switches (to 50 px), pea flowers along them
    "ceanothus":   dict(california=True, mode="bake", color="#37603a", leaf=("ellipse", 125, 0.6, 22), mass=dict(box=[(31.5, 42.0, 21.0, 18.0), (20.0, 31.0, 10.0, 10.0), (43.0, 29.0, 10.0, 11.0), (32.0, 22.0, 8.0, 7.0)], cover=0.45, seam=1.5), stem=("#3a261a", "#7a5a40"), bloom="#a4b8e0", style="tipclump", keep=0.2, bloomsites="leaves"),   # batch 12 (coordinator): bumps, not a sphere; small pale-blue flower clusters on the top edge (the signature; a late bloom, May-June in the cooler ranges); blueberry's short branched stems (california=True: raspberry's long canes stood out on the scrub shape)   # round 2: no flowers in July (spring bloomer; the white flecks read as noise in the chaparral run)   # batch 10: clipped to the mass (a stray low leaf off the side), mid-mass filled
    "devilsclub":  dict(mode="tint", top=14, bot=30, leaf=("maple7", 128, 0.8, 7), stem=("#8a7a58", "#c0b080"), spines=True, bloom="#a82a22", style="cone"),
    # Washington (2026-12-12): Sitka alder, a tall grey-barked thicket shrub with toothed bright leaves and hanging catkins
    "sitkaalder":  dict(mode="tint", calm=0.8, leaf=("toothed", 140, 0.78, 42), stem=("#5a5048", "#a09484"), bloom="#a8924e", style="catkin", keep=0.1),
    # California (2026-12-12): desert, chaparral and coastal-scrub shrubs. "base" picks vanilla's stem pattern.
    "creosote":    dict(california=True, mode="bake", color="#4e5a2a", hi=1.0, calm=0.5, leaf=("small", 62, 0.55, 44), stem=("#5a5650", "#a8a296"), fatstem=True, bloom="#d8bc34", style="dot", keep=0.14, bloomjit=True),   # r1 batch 8: open and airy, grey stems that show, small dark olive leaves, fewer flowers (read as yellow-olive blobs in game)
    "bursage":     dict(california=True, mode="bake", color="#8c9279", hi=1.0, calm=0.4, leaf=("wedge", 240, 0.62, 48), stem=("#6a6454", "#bcb6a0"), bloom=None),   # r1 batch 10: small dense clumps at vanilla density, a compact mound   # r1 batch 8: clumped leaf shapes like vanilla's bush leaves (was per-pixel noise)
    "chamise":     dict(california=True, mode="bake", color="#3e5a30", hi=1.3, leaf=("thread", 140, 1.5, 56), stem=("#4a3228", "#8a6a58"), bloom="#b89a6c", style="spray", keep=0.1),   # round 2: a taller dense needle shrub with small cured tan panicles (was a flat mat under big cream blobs)
    "buckwheat":   dict(california=True, mode="bake", color="#6c7c56", hi=1.15, leaf=("thread", 140, 0.6, 40), stem=("#5a4a3a", "#9a8a72"), bloom=("#dcd0c4", "#8e5c40"), style="head", keep=0.22, bloomjit=True),
    "brittlebush": dict(california=True, mode="bake", color="#8d9a80", hi=1.05, calm=0.5, leaf=("toothed", 170, 0.52, 40), stem=("#7a7662", "#b4ae94"), bloom="#d0aa2c", style="stalkhead", keep=0.22, bloomjit=True),   # r1 batch 10: smaller leaves at vanilla density; small heads on bare stalks over the dome (were flat 3x3 squares in the foliage)
    "blackbrush":  dict(california=True, mode="bake", color="#565e4a", hi=0.95, calm=0.4, leaf=("small", 90, 0.62, 60), stem=("#26221e", "#5a544a"), fatstem=True, spines=True, bloom=None),   # r1 batch 11: no specks at all (rig5: still read as pale specks at Lost Horse)   # r1 batch 9: the grey-green mass at Lost Horse; sparse small dark leaves on a dark, intricately branched frame, almost no specks
    # (2026-12-12 review) coyote brush and sage: large pale leaves stood out above the bush. Smaller, denser leaves kept below
    # vanilla blueberry's line (top), calmer tones, less highlight
    "coyotebrush": dict(california=True, mode="bake", color="#404a28", hi=1.2, calm=0.6, top=16, leaf=("small", 140, 0.6, 70), mass=dict(box=[(31.5, 42.0, 24.0, 20.0), (19.0, 30.0, 11.0, 10.0), (43.0, 27.0, 12.0, 11.0), (30.0, 22.0, 8.0, 7.0)], cover=0.62, blob=(0.8, 2.0), tips=1.2, seam=1.5), stem=("#4a3a28", "#8a7a58"), bloom=None),   # round 2: plain green in summer (fall bloomer; the plumes read as white blotches)   # batch 10 (rig5 3.5: too bright, sparse, floating edge leaves): a dense dark olive mound of tiny leaves
    "casagebrush": dict(california=True, mode="bake", color="#7c9578", hi=1.1, calm=0.6, leaf=("thread", 140, 1.0, 40), stem=("#4a3a2a", "#8a7658"), bloom="#b8a870", style="wand", keep=0.1),
    "sage":        dict(california=True, mode="bake", color="#6e7c66", hi=1.2, calm=0.5, top=30, leaf=("ellipse", 140, 0.45, 56), mass=dict(box=(31.5, 48.0, 23.0, 16.0), cover=0.58, ragged=0.06, minbit=14, tips=1.2, steps=(0.56, 0.78, 1.0), seam=1.5, bloomclip=False, bloomnear=3, stemclip=True, stembase=0.2), stem=("#6a604c", "#b0a68a"), bloom="#a898c0", style="edgewand", keep=0.14, bloomsites="leaves"),   # batch 13 (rig8 4: all spikes, a star at the centre): a dense lower mass of silver-grey leaves with the lavender spikes rising out of its top, on scrub1   # round 2: denser calmer leaves, fewer wands (read as a noisy grey spray)   # batch 10: core shade   # batch 16 (rig11 4.25: a stray arm left, loose bits lower right): a closed dome, narrower box, calmer edge, bits under 14 px dropped, spikes kept within 3 px of the leaves
}


def make_shrub(name, c):
    base = "blueberry" if c.get("california") or name in ("sagebrush", "bitterbrush", "rabbitbrush", "manzanita", "snowberry", "scotchbroom") else "raspberry"
    vb = os.path.join(VT, "berrybush", base)
    ob = os.path.join(TEX, "shrub", name)
    for pi, p in enumerate(PARTS):
        kind, tone, sc, n = _leaf_args(c["leaf"])
        leaf = leafdraw.draw_leaves(kind, 300 + pi * 5 + len(name), tone=tone, scale=sc, count=n, calm=c.get("calm", 1.0), top=c.get("top", 12), bot=c.get("bot"))
        if c.get("mass"):     # round 2 batch 10: a solid mass with a dark core and lit edges (the scrub read as confetti); massify()
            mc = c["mass"]
            leaf, body = massify(leaf, 61 + pi * 13 + len(name), tone, mc["box"], cover=mc.get("cover", 0.6), calm=c.get("calm", 1.0),
                                 clip=mc.get("clip", True), ragged=mc.get("ragged", 0.12), blob=mc.get("blob", (1.0, 2.6)),
                                 minbit=mc.get("minbit", 6), seam=mc.get("seam", 0.0), tips=mc.get("tips", 1.28),
                                 steps=mc.get("steps", (0.62, 0.8, 1.0)))
        if c.get("dome"):     # round 2 (big sagebrush): a ragged rounded mound, leaves cut outside a dome over the woody base
            rs = np.random.default_rng(31 + pi)
            yy, xx = np.mgrid[0:64, 0:64]
            inside = ((xx - 31.5) / 27.0) ** 2 + ((yy - 52.0) / 30.0) ** 2 <= 1.0 + rs.uniform(-0.06, 0.06, size=(64, 64))
            leaf[~inside, 3] = 0
        if c["mode"] == "bake":
            leaf = bake(leaf, hexrgb(c["color"]) * LIFT, ref=float(tone), hi=c.get("hi", 1.25))
        save(leaf, f"{ob}/leaves{p}.png")
        stem = ramp(load(f"{vb}/stem/stem{p}.png"), *c["stem"])
        if c.get("fatstem"):
            stem = fatten(stem)
        if c.get("mass") and c["mass"].get("stemclip"):     # batch 14 (coordinator rig9): no stem or trunk pixel below or beside the foliage (a dark streak hung under the bush)
            from scipy import ndimage
            near = ndimage.binary_dilation(leaf[..., 3] > 40, iterations=2)
            if c["mass"].get("stembase"):     # batch 15 (coordinator rig10): twigs only in the bottom fraction of the tile, no stem higher up
                cut = int(64 * (1 - c["mass"]["stembase"]))
                stem[:cut, :, 3] = 0
                if c["mass"].get("trunks"):     # batch 16: the base keeps its stems as bare trunks under a lifted crown
                    near[cut:] = True
            stem[~near, 3] = 0
        if c.get("spines"):
            rs = np.random.default_rng(77 + pi)
            ys, xs = np.nonzero(stem[..., 3] > 40)
            for y, x in zip(ys, xs):
                if rs.random() < 0.14:
                    stem[y, x, :3] = hexrgb("#4a3a2a")
        save(stem, f"{ob}/stem{p}.png")
        src = load(f"{vb}/berries/healthy/ripe{p}.png")
        if c.get("bloomsites") == "leaves":     # round 2: flowers along the drawn switches (Scotch broom), not at vanilla's berry dots
            src = leaf.copy()
        if c["bloom"]:
            col = c["bloom"] if isinstance(c["bloom"], str) else c["bloom"][0 if p.startswith("center") else 1]
            bl = blooms(src, col, 500 + pi + len(name), keep=c.get("keep", 0.6), style=c.get("style", "dot"))
            if c.get("bloomjit"):
                bl = leafdraw.jitter(bl, 40 + pi, amp=9, speck=0.15, speck_amp=16)
            if c.get("dome") or (c.get("mass") and c["mass"].get("clip", True) and c["mass"].get("bloomclip", True)):     # no wand floating outside the mound
                bl[leaf[..., 3] <= 40, 3] = 0
            if c.get("mass") and c["mass"].get("bloomnear"):     # batch 16 (rig11, sage: a stray arm): no flower pixel more than n px from the leaf mass
                from scipy import ndimage
                bl[~ndimage.binary_dilation(leaf[..., 3] > 40, iterations=c["mass"]["bloomnear"]), 3] = 0
            save(bl, f"{ob}/bloom{p}.png")
        else:
            src[..., 3] = 0
            save(src, f"{ob}/bloom{p}.png")


# ---------------------------------------------------------------- ferns
def draw_swordfern(i):
    """Sword fern from vanilla's own tall fern (pass 2: the drawn vase was twice as wide as vanilla's, with filled leaflets and
    no gaps). Vanilla's 48x96 tile has the open gaps and the pinnae rhythm of the style; it is mirrored (tiles 2 and 4) so the four
    tiles differ from vanilla's, and slightly darker (sword fern is a deep, dark green). Grey; the climate tints it."""
    a = load(f"{VT}/fern/tallfern/fern{i}.png")
    a = a[:, ::-1] if i in (2, 3) else a
    a = a.copy()
    a[..., :3] *= 0.84     # sword fern is a dark, glossy green
    return a


def make_bracken(name):
    """Bracken from vanilla's eagle fern (pass 2: the drawn stalk-and-triangle read as a small tree). The block uses vanilla's eaglefern
    shape unchanged; its two tiles are vanilla's pixels mirrored (so the fronds lean the other way) and warmed toward bracken's
    yellower green (the climate tint multiplies a grey, so a little less blue does it)."""
    a = load(f"{VT}/fern/eaglefern/{name}.png")[:, ::-1].copy()
    a[..., :3] *= np.array([1.10, 1.05, 0.78])
    return a


def make_ferns():
    # sword fern: vanilla's tall fern pixels, mirrored and shifted, 48x96 (the climate tints the grey)
    for i in range(1, 5):
        save(draw_swordfern(i), f"{TEX}/fern/swordfern/fern{i}.png")
    # bracken: vanilla's eagle fern tiles, mirrored and warmed (the block uses vanilla's eaglefern shape)
    for n in ("tall", "center1"):
        save(make_bracken(n), f"{TEX}/fern/brackenfern/{n}.png")


def plane_shape(path, w, h, angles, wind=True, tex=None, sizes=None, tilt=0.0, wind_h=3, tint=True):
    """A fern shape: crossed planes of w x h units, rotated about the block centre, both faces textured #all. wind_h is the
    windData of the top vertices (how far the wind swings them: vanilla's low flowers use 1)."""
    els = []
    for k, ang in enumerate(angles):
        tx = f"#{tex[k]}" if tex else "#all"
        pw, ph = (w * sizes[k], h * sizes[k]) if sizes else (w, h)
        face = lambda side, wm, wd: {"texture": tx, "uv": [0.0, 0.0, 16.0, 16.0], "windMode": wm, "windData": wd}
        for t, rx in enumerate((tilt, -tilt) if tilt else (0.0,)):
            e = {"name": f"Plane{k}{'ab'[t]}", "from": [8 - pw / 2, 0.0, 7.5], "to": [8 + pw / 2, ph, 8.5], "shade": False,
                 **({"climateColorMap": "climatePlantTint", "seasonColorMap": SEASON_FOR_SHAPE.get(os.path.basename(path), "seasonalFoliage")} if tint else {}),
                 "renderPass": 1, "rotationOrigin": [8.0, 0.0, 8.0], "rotationY": float(ang),
                 "faces": {"north": face("n", [0, 1, 1, 0], [0, wind_h, wind_h, 0]), "south": face("s", [0, 0, 1, 1], [0, 0, wind_h, wind_h])}}
            if rx:
                e["rotationX"] = float(rx)
            els.append(e)
    data = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {},
            "textures": {}, "elements": els}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent="\t")


SEASON_FOR_SHAPE = {"swordfern.json": "seasonalFoliage", "bracken.json": "seasonalEaglefern", "pickleweed.json": "seasonalCranberry"}


def make_fern_shapes():
    # sword fern (pass 3/4): a vase of 4 crossed planes, each in two halves leaning 25 degrees outward front and back (16 fronds), each with its own vanilla-derived tile, the inner ones shorter
    # pickleweed: three crossed planes of the jointed mat, leaning a little (the tile is 48 px: 16 x 14 units)
    plane_shape(f"{SHP}/pickleweed.json", 16.0, 14.0, (0, 60, 120), tilt=0.0, wind_h=1)   # windData 3 laid the low mat flat in wind
    plane_shape(f"{SHP}/fern/swordfern.json", 22.6, 48.0, (0, 45, 90, 135), tex=("t1", "t2", "t3", "t4"), sizes=(1.0, 0.82, 0.92, 0.74), tilt=25.0)


# ---------------------------------------------------------------- grasses


def make_grasses():
    # bunchgrass: vanilla's tall-grass blades (grey, tinted by the climate and season like vanilla grass), re-patterned: mirrored
    # and shifted so the tuft differs from vanilla's, a little darker and denser near the base (a tussock, not a lawn)
    for h in ("short", "medium", "tall"):
        for side in ("north", "south"):
            a = load(f"{VT}/tallgrass/free/{h}-{side}.png")
            a = a[:, ::-1]
            a = np.roll(a, {"short": 9, "medium": 13, "tall": 7}[h], axis=1).copy()
            rows = np.where(a[..., 3].max(axis=1) > 40)[0]
            top, bot = rows.min(), rows.max()
            t = np.clip((np.arange(a.shape[0]) - top) / max(bot - top, 1), 0, 1)[:, None]
            a[..., :3] *= (1.0 - 0.18 * t)[..., None]
            save(a, f"{TEX}/grass/bunchgrass/{h}-{side}.png")
    # cheatgrass goes green, then purple, then brown (FEIS, OSU): baked colours, olive-green blades under purple-brown heads
    rng_c = np.random.default_rng(5)
    for h in ("veryshort", "short"):
        for side in ("north", "south"):
            a = load(f"{VT}/tallgrass/free/{h}-{side}.png")
            b = np.roll(np.roll(a[:, ::-1], 7, axis=1), 3, axis=0)      # round 2 batch 10: a denser tuft (vanilla's blades and a mirrored, shifted copy); batch 12: the copy 3 px lower (height variation)
            b[:3] = 0
            fill = (a[..., 3] <= 40) & (b[..., 3] > 40)
            a = a.copy()
            a[fill] = b[fill]
            rng_t = np.random.default_rng(17 + len(h) + (1 if side == "south" else 0))
            for x in range(a.shape[1]):      # batch 13: staggered heights, a share of the blades cut 2-7 px shorter
                col_rows = np.where(a[:, x, 3] > 40)[0]
                if len(col_rows) > 8 and rng_t.random() < 0.4:
                    a[col_rows.min():col_rows.min() + int(rng_t.integers(2, 8)), x, 3] = 0
            o = bake(a, "#98904a")
            rows = np.where(a[..., 3].max(axis=1) > 40)[0]
            top, bot = rows.min(), rows.max()
            for y in range(top, bot + 1):
                t = (y - top) / max(bot - top, 1)          # 0 at the seed heads, 1 at the base
                if t < 0.45:
                    col = hexrgb("#7a5058") * (1 - t / 0.45 * 0.4) + hexrgb("#8a7040") * (t / 0.45 * 0.4)
                    o[y, :, :3] = bake(a[y:y + 1], col, ref=lum(a)[a[..., 3] > 40].mean())[0, :, :3]
            head = o.copy()
            for x in range(o.shape[1]):     # drooping panicles: a 2 px tail bends over to one side at the top of a blade
                col_rows = np.where(a[:, x, 3] > 40)[0]
                if len(col_rows) and col_rows.min() <= top + 9 and x + 1 < o.shape[1] and rng_c.random() < 0.7:    # batch 12: drooping tips on the lower blades too
                    y = col_rows.min()
                    for k, dy in ((1, 0), (1, 1)):
                        head[min(y + dy, 47), x + k, :3] = o[y, x, :3] * 0.95
                        head[min(y + dy, 47), x + k, 3] = 255
            save(head, f"{TEX}/grass/cheatgrass/{h}-{side}.png")


# California (2026-12-12)
def make_wildoats():
    """Wild oats, ripgut and red brome: tall annual grasses of the Central Valley and foothills, green in winter and spring and cured
    gold from May. Vanilla's tall grass blades (grey, so the climate and the seasonal grass map green them and cure them gold),
    mirrored and shifted, the top third lightened and each tip drooping to one side into a loose, nodding panicle (a lighter grey,
    so the heads read paler than the leaves in both the green and the cured season)."""
    rng = np.random.default_rng(31)
    src = {"short": "medium", "medium": "tall", "tall": "verytall"}
    for h, v in src.items():
        for side in ("north", "south"):
            a = load(f"{VT}/tallgrass/free/{v}-{side}.png")[:, ::-1].copy()
            a = np.roll(a, {"short": 4, "medium": 9, "tall": 15}[h], axis=1)
            rows = np.where(a[..., 3].max(axis=1) > 40)[0]
            top, bot = rows.min(), rows.max()
            o = a.copy()
            for y in range(top, bot + 1):
                t = (y - top) / max(bot - top, 1)
                if t < 0.32:
                    k = 1.0 + 0.4 * (1 - t / 0.32)
                    o[y, :, :3] = np.clip(a[y, :, :3] * k + 14 * (1 - t / 0.32), 0, 255)
            head = o.copy()
            for x in range(o.shape[1]):
                col_rows = np.where(a[:, x, 3] > 40)[0]
                if len(col_rows) and col_rows.min() <= top + 3 and rng.random() < 0.85:
                    y0 = col_rows.min()
                    d = 1 if rng.random() < 0.5 else -1
                    for k, (dy, dx) in enumerate(((0, d), (1, d), (1, 2 * d), (2, 2 * d), (3, 2 * d), (4, 2 * d))):
                        yy, xx = y0 + dy, x + dx
                        if 0 <= yy < 48 and 0 <= xx < 48 and head[yy, xx, 3] < 40:
                            head[yy, xx] = [*(np.array([205, 205, 205]) - 12 * (k % 2)), 255]
            save(head, f"{TEX}/grass/wildoats/{h}-{side}.png")


# ---------------------------------------------------------------- flowers and herbs
def draw_trillium():
    """Western trillium, seen from the side on a 32x32 tile: a whorl of three broad ovate leaves (grey, tinted by the climate)
    under one large white three-petalled flower. Returns (leaves, flower-white, flower-aged)."""
    leaves = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(leaves)
    tones = [(150, 150, 150), (178, 178, 178), (128, 128, 128)]
    d.line([(16, 31), (16, 13)], fill=(110, 110, 110, 255))

    def leaf(cx, cy, rx, ry, rot, v):
        pts = []
        for i in range(28):
            t = 2 * np.pi * i / 28
            x, y = rx * np.cos(t) * (1 + 0.18 * np.sin(t) ** 0 * np.cos(t)), ry * np.sin(t)   # ovate: broader at the base
            pts.append((cx + x * np.cos(rot) - y * np.sin(rot), cy + x * np.sin(rot) + y * np.cos(rot)))
        d.polygon(pts, fill=(v, v, v, 255), outline=(int(v * 0.6),) * 3 + (255,))
        d.line([(cx - rx * 0.8 * np.cos(rot), cy - rx * 0.8 * np.sin(rot)), (cx + rx * 0.8 * np.cos(rot), cy + rx * 0.8 * np.sin(rot))],
               fill=(int(v * 0.7),) * 3 + (255,))
    leaf(8, 21, 8, 4.6, -0.35, 128)    # back left
    leaf(24, 21, 8, 4.6, 0.35, 150)    # back right
    leaf(16, 26, 9, 4.8, 0.0, 176)     # front
    flowers = []
    for petal, edge in (((246, 244, 238), (232, 232, 226)), ((242, 214, 226), (226, 176, 204))):
        f = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        g = ImageDraw.Draw(f)
        # three white petals (two side, one front) over three thin green sepals
        for (px, py, rx, ry) in ((13, 11, 3.2, 1.8), (19, 11, 3.2, 1.8), (16, 9, 1.8, 2.6)):
            pts = [(px + rx * np.cos(t), py + ry * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 20, endpoint=False)]
            g.polygon(pts, fill=petal + (255,), outline=edge + (255,))
        g.point([(16, 11)], fill=(234, 214, 120, 255))
        for (sx, sy) in ((13, 13), (19, 13), (16, 13)):
            g.line([(16, 17), (sx, sy)], fill=(96, 138, 70, 255))
        flowers.append(np.asarray(f, dtype=float))
    j = lambda a: leafdraw.jitter(a, 5, amp=7, speck=0.10, speck_amp=14)
    return j(np.asarray(leaves, dtype=float)), j(flowers[0]), j(flowers[1])


def draw_camas(seed, nflowers, height):
    """Camas on a 32x32 tile (32 px = 1 block): a 2 px stem (grey, tinted green by the game) leaning slightly and a raceme of
    5x5 px star flowers (blue-violet, a lighter upper-left arm, yellow centre) alternating left and right, opening from the
    bottom up, with dark buds at the tip. The shape is scaled 1.3, so a 26 px stem stands 1.1 blocks. Returns (stem, petals)."""
    rng = np.random.default_rng(seed)
    stem = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    pet = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    ds, dp = ImageDraw.Draw(stem), ImageDraw.Draw(pet)
    top = 31 - height
    lean = rng.uniform(-0.08, 0.08)
    for y in range(31, top - 1, -1):
        x = 16 + int(round(lean * (31 - y)))
        ds.point([(x, y), (x + 1, y)], fill=(120, 120, 120, 255))
    blue, light, ctr, bud = (90, 95, 208, 255), (122, 128, 224, 255), (240, 214, 90, 255), (58, 63, 150, 255)
    ys = [top + 4 + int(k * (height * 0.6) / max(nflowers - 1, 1)) for k in range(nflowers)]
    for k, y in enumerate(ys):
        side = -1 if k % 2 == 0 else 1
        sx = 16 + int(round(lean * (31 - y)))
        x = sx + side * 4
        dp.line([(sx + (1 if side > 0 else 0), y + 1), (x, y)], fill=(106, 138, 58, 255))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0), (0, -2), (0, 2)):
            dp.point([(x + dx, y + dy)], fill=light if (dx, dy) in ((-1, 0), (0, -1), (-2, 0), (0, -2)) else blue)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            dp.point([(x + dx, y + dy)], fill=blue)
        dp.point([(x, y)], fill=ctr)
    tx = 16 + int(round(lean * (31 - top)))
    for dy in (0, 1, 2):
        dp.point([(tx, top + dy), (tx + 1, top + dy)], fill=bud)
    dp.point([(tx, top - 1)], fill=bud)
    return (leafdraw.jitter(np.asarray(stem, dtype=float), seed, amp=7, speck=0.1, speck_amp=14),
            leafdraw.jitter(np.asarray(pet, dtype=float), seed + 1, amp=8, speck=0.12, speck_amp=16))


def make_flowers():
    leaves, white, aged = draw_trillium()
    save(leaves, f"{TEX}/flower/trillium-leaves.png")
    save(white, f"{TEX}/flower/trillium-white.png")
    save(aged, f"{TEX}/flower/trillium-aged.png")
    # common camas: a tall raceme of violet-blue star flowers. The shape's stem planes are climate-tinted, the flower planes are
    # not, so the stem (grey) and the flowers (baked colour) are drawn into separate tiles with the same geometry.
    for i in (1, 2, 3):
        stem, petals = draw_camas(30 + i, {1: 7, 2: 6, 3: 8}[i], {1: 26, 2: 23, 3: 27}[i])
        save(stem, f"{TEX}/flower/stem/camas{i}.png")
        save(petals, f"{TEX}/flower/petal/camas{i}.png")
    save(load(f"{VT}/flower/stem/bluebellleaves1.png"), f"{TEX}/flower/stem/camasleaves1.png")


def draw_oxalis():
    """Redwood sorrel: clover-like leaves of three heart-shaped (notched) leaflets on upright stalks, soft green in three tones
    (#b2d098 / #7fa860 / #4a7a3a, darker rim), and a few single white-lilac five-petal flowers with a yellow centre on thin
    stalks above the leaves. Baked colours (leaves and flowers share one tile, since the tinted layer turned the leaves
    yellow). 32x32."""
    rng = np.random.default_rng(7)
    leaves = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    flowers = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d, f = ImageDraw.Draw(leaves), ImageDraw.Draw(flowers)
    tones = [(120, 176, 86), (90, 150, 58), (58, 110, 40)]
    rim = (36, 76, 28, 255)

    def heart(x, y, v):
        # 5 wide, 4 tall, notched at the top, point at the bottom; light upper-left, darker rim and underside
        rows = ["XX.XX", "XXXXX", ".XXX.", "..X.."]
        for r, row in enumerate(rows):
            for k, ch in enumerate(row):
                if ch != "X":
                    continue
                t = 1
                if r == 1 and k in (0, 4) or r == 3:
                    t = 2
                elif r <= 1 and k <= 1 or (r == 0 and k == 3 and v == 0):
                    t = 0
                if v == 2 and t < 2:
                    t += 1
                d.point([(x - 2 + k, y - 1 + r)], fill=tones[t] + (255,))

    for (cx, cy) in ((7, 28), (23, 28), (15, 21), (27, 19), (6, 17)):
        d.line([(cx, 31), (cx, cy)], fill=(60, 96, 44, 255))
        heart(cx - 3, cy - 1, int(rng.integers(0, 2)))
        heart(cx + 3, cy - 1, int(rng.integers(0, 3)))
        heart(cx, cy - 4, int(rng.integers(0, 2)))
    for (cx, cy) in ((8, 6), (22, 5), (15, 10)):
        f.line([(cx, cy + 3), (cx, 17)], fill=(110, 150, 70, 255))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            f.point([(cx + dx, cy + dy)], fill=(232, 220, 232, 255))
        f.point([(cx - 1, cy - 1)], fill=(250, 246, 250, 255))
        f.point([(cx, cy)], fill=(236, 196, 60, 255))
    return (leafdraw.jitter(np.asarray(leaves, dtype=float), 8, amp=8, speck=0.12, speck_amp=16),
            leafdraw.jitter(np.asarray(flowers, dtype=float), 9, amp=6, speck=0.08, speck_amp=12))


def draw_beargrass():
    """Beargrass: a dense tussock of thin, dark, wiry blades (1 px, 25-30 of them, arching) with one thin stalk topped by a
    round, fuzzy cream-white flower globe (about 8 px across). Baked colours. 32 wide, 64 tall."""
    rng = np.random.default_rng(11)
    im = Image.new("RGBA", (32, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cols = [(79, 122, 48, 255), (96, 140, 60, 255), (66, 106, 42, 255), (112, 152, 72, 255)]
    for i in range(46):
        x0 = 16 + rng.uniform(-4, 4)
        ang = rng.uniform(-1.3, 1.3)
        length = int(rng.integers(20, 38))
        c = cols[i % 4]
        for t in range(length):
            x = x0 + ang * t * 0.45 + 0.016 * ang * t * t
            y = 63 - t
            if 0 <= int(round(x)) < 32:
                d.point([(int(round(x)), y)], fill=(94, 112, 72, 255) if t > length - 2 else c)
    for y in range(63, 14, -1):
        d.point([(16, y)], fill=(106, 122, 72, 255))
    cx, cy = 16.0, 10.0
    for y in range(0, 20):
        for x in range(6, 27):
            r = np.hypot(x - cx, (y - cy) * 1.0)
            if r <= 5.0:
                shade = (x - cx) + (y - cy)
                col = (244, 240, 220, 255) if shade < 1.5 else (216, 212, 168, 255)
                if rng.random() < 0.15:
                    col = (252, 250, 238, 255)
                d.point([(x, y)], fill=col)
            elif r <= 6.2 and rng.random() < 0.4:
                d.point([(x, y)], fill=(236, 232, 196, 255))
    return leafdraw.jitter(np.asarray(im, dtype=float), 12, amp=8, speck=0.12, speck_amp=16)


def make_drawn():
    leaves, flowers = draw_oxalis()
    both = Image.alpha_composite(Image.fromarray(leaves.astype("uint8"), "RGBA"), Image.fromarray(flowers.astype("uint8"), "RGBA"))
    save(np.asarray(both, dtype=float), f"{TEX}/herb/oxalis-flowers.png")
    save(np.zeros((32, 32, 4)), f"{TEX}/herb/oxalis-leaves.png")
    save(draw_beargrass(), f"{TEX}/herb/beargrass.png")


# ---------------------------------------------------------------- marsh and dune plants
def mirror(a, roll=0):
    return np.roll(a[:, ::-1], roll, axis=1).copy()


def make_marsh():
    """Tule, sedge and rush stand on vanilla's reed shapes (BlockReeds), so their textures are vanilla's grey reed pixels, mirrored
    and shifted, and the game tints them. Tule is vanilla's tule pattern mirrored; rush is the same pattern darker (a stiffer, darker
    clump on the shorter shape); sedge is vanilla's brown sedge fountain, baked a dark glossy green."""
    for n in [f"dense{i}" for i in range(1, 5)] + [f"sparse{i}" for i in range(1, 5)] + [f"tuft-dense{i}" for i in range(1, 5)] + \
             [f"tuft-sparse{i}" for i in range(1, 5)] + [f"dense-harvested{i}" for i in range(1, 5)] + [f"sparse-harvested{i}" for i in range(1, 5)]:
        a = load(f"{VT}/reeds/tule/{n}.png")
        save(mirror(a, 0 if "tuft" in n else 3), f"{TEX}/reeds/tule/{n}.png")
        if "tuft" not in n:
            r = mirror(a, 7 if "dense" in n else 5)
            r[..., :3] *= 0.9                       # rush: a slightly darker, stiffer clump (the shape is shorter); 0.8 read as a dark blur in game
            save(r, f"{TEX}/reeds/rush/{n}.png")
    for n in ("brownsedge", "brownsedge-harvested"):
        a = mirror(load(f"{VT}/reeds/{n}.png"), 1)
        save(bake(a, "#4d7a30", hi=1.35), f"{TEX}/reeds/sedge{n[10:]}.png")


def make_beachgrass():
    """European beachgrass: stiff, erect, blue-green blades with pale straw tips on a dune. Vanilla's tall grass blades, mirrored and
    baked (no tint: the dune is sand, the climate tint would turn it lush green), the top third paler like a seed spike."""
    src = {"short": "mediumshort", "medium": "medium", "tall": "tall"}
    for h, v in src.items():
        for side in ("north", "south"):
            a = load(f"{VT}/tallgrass/free/{v}-{side}.png")[:, ::-1].copy()
            a = np.roll(a, {"short": 5, "medium": 11, "tall": 3}[h], axis=1)
            o = bake(a, "#4f6c36", hi=1.12)       # first run: #7d9262 hi 1.25 rendered near white in game
            rows = np.where(a[..., 3].max(axis=1) > 40)[0]
            top, bot = rows.min(), rows.max()
            for y in range(top, bot + 1):
                t = (y - top) / max(bot - top, 1)
                if t < 0.3:
                    k = 1 - t / 0.3
                    m = a[y, :, 3] > 40
                    o[y, m, :3] = o[y, m, :3] * (1 - 0.3 * k) + hexrgb("#a89c5c") * 0.3 * k
            save(o, f"{TEX}/grass/beachgrass/{h}-{side}.png")


def make_pickleweed():
    """Pickleweed (Salicornia): jointed, fleshy upright stems in a low mat. Vanilla's horsetail (also jointed, upright) in grey, two
    copies side by side, so the climate and the seasonal map (the cranberry map: green to red in autumn) colour it."""
    out = np.zeros((48, 48, 4))
    for i, name in enumerate(("horsetail1", "horsetail2", "horsetail3")):
        a = load(f"{VT}/flower/petal/{name}.png")
        a = np.roll(a[:, ::-1], 5 * i, axis=1) if i == 1 else a
        l = lum(a)
        m = a[..., 3] > 40
        t = np.clip((l - l[m].min()) / max(l[m].max() - l[m].min(), 1), 0, 1)
        g = a.copy()
        g[..., :3] = (105 + 105 * t)[..., None]      # grey, mean about 160 (70 + 120t read as a dark flat patch in game): the tint decides the hue
        put = (g[..., 3] > 40) & (out[..., 3] < 40)
        out[put] = g[put]
    save(out, f"{TEX}/herb/pickleweed.png")


# ---------------------------------------------------------------- wildflowers
def _hsv(a):
    r, g, b = a[..., 0] / 255, a[..., 1] / 255, a[..., 2] / 255
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    d = np.where(mx == mn, 1e-6, mx - mn)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, np.where(mx == 0, 0, (mx - mn) / np.where(mx == 0, 1, mx)), mx


def herb_tiles(src, flower_ramp, leaf, crop=8):
    """Splits one of vanilla's herb sprites (48x48, drawn to be seen from the side) into a flower tile (recoloured by luminance onto
    `flower_ramp`) and a leaf tile (the green and teal pixels: `leaf` is None for a grey tinted tile, or a colour to bake it into
    the flower tile). Returns (petal, stem) cropped to 32x48 as vanilla's lupine tiles."""
    a = load(src)
    h, s, v = _hsv(a)
    opaque = a[..., 3] > 40
    leafmask = opaque & (h > 70) & (h < 200) & (s > 0.18)
    flower = a.copy()
    flower[..., 3] = np.where(opaque & ~leafmask, a[..., 3], 0)
    flower = ramp(flower, *flower_ramp)
    stem = np.zeros_like(a)
    if leaf is None:        # grey, tinted by the game
        l = lum(a)
        stem[leafmask] = a[leafmask]
        stem[..., :3] = np.where(leafmask[..., None], np.clip(l[..., None] * 0.9 + 25, 0, 255), 0)
    else:
        baked = bake(a, leaf, hi=1.35)
        flower[leafmask] = baked[leafmask]
    return flower[:, crop:crop + 32], stem[:, crop:crop + 32]


WILD = {
    # id: (vanilla herb sprite, flower ramp dark..light, leaf colour or None for tinted)
    "balsamroot": ("herb/petal/arnica", ("#b07a0c", "#ffdc40"), "#6f9448"),
    "fireweed": ("herb/petal/foxglove", ("#7e1058", "#ec6ab8"), None),
    "paintbrush": ("herb/petal/lavender", ("#8a1210", "#f4583c"), "#3c6426"),
}


def make_wildflowers():
    for name, (sprite, ramp_cols, leaf) in WILD.items():
        pet, stem = herb_tiles(f"{VT}/{sprite.split('/', 1)[0]}/{sprite.split('/', 1)[1]}.png", ramp_cols, leaf)
        for side, f in (("a", lambda x: x), ("b", lambda x: x[:, ::-1])):
            save(leafdraw.jitter(f(pet), 3, amp=4, speck=0.05, speck_amp=8), f"{TEX}/herb/{name}/petal-{side}.png")
            save(f(stem), f"{TEX}/herb/{name}/stem-{side}.png")
    # lupine: vanilla's lupine spikes (blue and purple) toward the blue-violet of Oregon's lupines (bigleaf, Lupinus polyphyllus)
    for i in range(1, 6):
        for side in ("a", "b"):
            kind = "blue" if i <= 3 else "purple"
            a = load(f"{VT}/flower/petal/lupine/{kind}{i}-{side}.png")
            save(ramp(a, "#1c1c6e", "#6a62c8") if kind == "blue" else ramp(a, "#30206a", "#8a62c0"), f"{TEX}/herb/lupine/petal{i}-{side}.png")


def draw_skunkcabbage():
    """Western skunk cabbage on a 32x32 tile: a rosette of huge, glossy, oblong leaves arching up from one point (grey, tinted by the
    climate) around a hooded yellow spathe (baked). Returns (leaves, spathe)."""
    rng = np.random.default_rng(21)
    leaves = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(leaves)
    for ang, ln, wd, v in ((-72, 15, 6.0, 92), (68, 16, 6.2, 96), (-44, 21, 7.2, 108), (40, 22, 7.4, 104), (-14, 27, 8.4, 122), (16, 25, 8.0, 134)):
        pts = leafdraw._xf(leafdraw.ovate(ln, wd, n=24, pointed=0.62), 16, 31, np.radians(ang))
        d.polygon(pts, fill=(v, v, v, 255), outline=(int(v * 0.66),) * 3 + (255,))
        tip = leafdraw._xf([(0, -ln * 0.9)], 16, 31, np.radians(ang))[0]
        d.line([(16, 31), tip], fill=(int(v * 0.7),) * 3 + (255,))
        for f in (0.35, 0.6):    # side veins
            b0 = leafdraw._xf([(0, -ln * f)], 16, 31, np.radians(ang))[0]
            for sd in (-1, 1):
                e = leafdraw._xf([(sd * wd * 0.5, -ln * (f + 0.14))], 16, 31, np.radians(ang))[0]
                d.line([b0, e], fill=(int(v * 0.8),) * 3 + (255,))
    sp = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    g = ImageDraw.Draw(sp)
    rows = ((11, 2), (12, 4), (13, 6), (14, 7), (15, 8), (16, 8), (17, 8), (18, 8), (19, 8), (20, 7), (21, 7), (22, 6), (23, 5), (24, 4))
    for y, w in rows:
        for k in range(w):
            x = 16 - w // 2 + k
            c = (226, 204, 70) if k < w - 2 else (190, 164, 40)
            if y <= 13:
                c = (236, 220, 110)
            g.point([(x, y)], fill=c + (255,))
    g.line([(16, 25), (16, 29)], fill=(176, 188, 84, 255))
    j = lambda a, sd: leafdraw.jitter(a, sd, amp=6, speck=0.1, speck_amp=14)
    return j(np.asarray(leaves, dtype=float), 22), j(np.asarray(sp, dtype=float), 23)


def make_skunkcabbage():
    leaves, spathe = draw_skunkcabbage()
    save(leaves, f"{TEX}/flower/skunkcabbage-leaves.png")
    save(spathe, f"{TEX}/flower/skunkcabbage-spathe.png")


# ---------------------------------------------------------------- shapes
# only the kinds the blocktypes use (make_blocktypes.py); vanilla maps such as seasonalDarkerNeedles, seasonalOak or
# seasonalBlueberry can be added back here as new kinds if a plant needs them
MAPS = {"tint": "seasonalBirch"}


def make_shapes():
    """Bush shapes: vanilla's berry bush shapes (small, medium, large) with the colour maps left out (baked colours) or
    changed: deciduous plants turn like birch (tint)."""
    os.makedirs(f"{SHP}/shrub", exist_ok=True)
    for size, files in (("small", ("berrybush-small1", "berrybush-small2")),
                        ("medium", ("berrybush-medium1", "berrybush-medium2")),
                        ("large", ("berrybush-large",))):
        for k, fn in enumerate(files, 1):
            src = open(f"{VS}/berrybush/{fn}.json", encoding="utf-8").read()
            for kind in ("baked", *MAPS):
                s = src
                if kind == "baked":
                    s = re.sub(r'\s*"climateColorMap":\s*"[A-Za-z]+",?', "", s)
                    s = re.sub(r'\s*"seasonColorMap":\s*"[A-Za-z]+",?', "", s)
                else:
                    s = re.sub(r'"seasonColorMap":\s*"[A-Za-z]+"', '"seasonColorMap": "%s"' % MAPS[kind], s)
                # the shape's own default textures stay vanilla's (the block's own mapping replaces them)
                s = s.replace('"block/plant/berrybush/', '"game:block/plant/berrybush/')
                path = f"{SHP}/shrub/{size}{k}-{kind}.json"
                open(path, "w", encoding="utf-8", newline="").write(s)
                try:
                    json.loads(re.sub(r",(\s*[}\]])", r"\1", s))
                except Exception as e:
                    print("shape does not parse:", path, e)


# ---------------------------------------------------------------- Washington (2026-12-12): lilies, anemone, partridgefoot, lady fern, clubmoss, moss
class Canvas:
    """A tiny pixel canvas: put() ignores points outside the tile; colours are hex strings."""
    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4))
        self.w, self.h = w, h

    def put(self, x, y, col, k=1.0):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            c = hexrgb(col) if isinstance(col, str) else np.asarray(col, dtype=float)
            self.a[y, x] = [*np.clip(c * k, 0, 255), 255]

    def line(self, x0, y0, x1, y1, col, k=1.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / max(n, 1)
            self.put(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, col, k)

    def sprite(self, x, y, rows, pal):
        """rows: strings, '.' is empty; pal: char -> colour. (x, y) is the top-left."""
        for r, row in enumerate(rows):
            for k, ch in enumerate(row):
                if ch in pal:
                    self.put(x + k, y + r, pal[ch])

    def leaf(self, bx, by, ang, ln, wd, cols):
        """A lanceolate leaf from (bx, by) rising at `ang` radians off vertical: filled ellipse-ish blade, a pale midrib."""
        ca, sa = np.sin(ang), -np.cos(ang)
        for i in range(int(ln * 3)):
            t = i / (ln * 3)
            w = wd * np.sin(np.pi * t ** 0.8) / 2
            cx, cy = bx + ca * ln * t, by + sa * ln * t
            for s in np.linspace(-w, w, max(int(w * 4), 2)):
                shade = 0 if s < -w * 0.35 else (2 if s > w * 0.35 else 1)
                self.put(cx - sa * s, cy + ca * s, cols[shade])
            self.put(cx, cy, cols[3])


def _jit(c, seed, amp=5):
    return leafdraw.jitter(c.a, seed, amp=amp, speck=0.08, speck_amp=10)


LILY_GREEN = ["#477e2e", "#5a9a3c", "#6fb04a", "#8cc462"]


def draw_lily(white, seed):
    """Avalanche lily (white) or glacier lily (yellow): two broad glossy basal leaves, thin stems that hook over at the top, each
    carrying one nodding six-tepal flower whose tips curl back up. 32x48 baked tile, the plant on the bottom 30 rows."""
    c = Canvas(32, 48)
    for ang, ln in ((-0.95, 13), (0.9, 12), (-0.45, 10)):
        c.leaf(16 + (-1 if ang < 0 else 1), 47, ang, ln, 5.5, LILY_GREEN)
    pet = {"W": "#f6f2e4", "w": "#d9d4bc", "Y": "#e8c030", "a": "#b8602c", "S": "#7a9c4c"} if white else \
          {"W": "#f6d424", "w": "#d4a412", "Y": "#a85c18", "a": "#7a3a14", "S": "#7a9c4c"}
    flower = [".SS.....", "..WWW..", ".WWWWW.", ".wWWWw.", "Ww.Y.wW", "W..a..W"]
    flower = ["...S...", "..WWW..", ".WWWWW.", ".wWWWw.", "Ww.Y.wW", "W..a..W"]
    for (x, top, h) in ((12, 14, 33), (20, 21, 26)) if white else ((14, 12, 35), (21, 20, 27)):
        for y in range(top + 1, 47):
            c.put(x + (0 if y > top + 6 else 0), y, "#7a9c4c", 0.9 if y % 2 else 1.0)
        c.put(x + 1, top + 1, "#7a9c4c")
        c.sprite(x - 3, top, flower, pet)
    return _jit(c, seed)


def draw_anemone(seed, flowers):
    """Western pasqueflower: finely cut basal leaves in a feathery tuft, tall hairy stems; one plane holds white cup flowers with a
    blue-grey back and a yellow centre over a fringe of cut bracts, the other the shaggy mop-top seed heads. 32x48 baked tile."""
    rng = np.random.default_rng(seed)
    c = Canvas(32, 48)
    g = ["#3f7a38", "#5c9a46", "#7cb45c"]
    for i in range(16):                       # finely divided basal leaves: thin fronds with side hairs
        ang = rng.uniform(-1.1, 1.1)
        ln = rng.uniform(7, 12)
        x0, y0 = 16 + rng.uniform(-2, 2), 47
        for t in range(int(ln)):
            x, y = x0 + np.sin(ang) * t, y0 - np.cos(ang) * t
            c.put(x, y, g[1] if t % 3 else g[0])
            if t > 2 and t % 2 == 0:
                for s in (-1, 1):
                    c.put(x + s, y, g[2] if rng.random() < 0.6 else g[1])
    if flowers:
        for x, top in ((11, 14), (21, 22)):
            for y in range(top + 5, 41):
                c.put(x + (1 if y < top + 9 else 0) * 0, y, "#8aa066", 0.95)
            for dx in (-3, -2, 2, 3):          # the ruff of cut bracts under the flower
                c.put(x + dx, top + 8, "#6a9a52")
            c.put(x - 1, top + 7, "#6a9a52"); c.put(x + 1, top + 7, "#6a9a52")
            c.sprite(x - 4, top, [".YYYYY..", "WYYYYYW.", "WWYYYWW.", "WWWWWWW.", ".wWWWw..", "..vvv..."][:6],
                     {"W": "#f6f4ea", "w": "#d4d8dc", "Y": "#e8c840", "v": "#8a8cb4"})
    else:
        for x, top in ((10, 13), (21, 9), (15, 22)):
            for y in range(top + 8, 41):
                c.put(x, y, "#9aa478", 0.95)
            pal = ["#efe8d0", "#d4c9a2", "#b8a982", "#f6f2e2", "#a89c78"]
            for yy in range(-5, 5):
                for xx in range(-5, 5):
                    r = np.hypot(xx + 0.5, (yy + 0.5) * 1.1)
                    if r < 4.6 and rng.random() < 0.95 - 0.1 * r / 4.6:
                        c.put(x + xx, top + yy + 5, pal[int(rng.integers(0, 5))] if yy > -3 else pal[int(rng.integers(0, 4))])
            for k in range(14):                # the long, silky styles trail beyond the ball
                sx = x + int(rng.integers(-5, 5)); sy = top + 9 + int(rng.integers(-2, 3))
                for t in range(int(rng.integers(2, 5))):
                    c.put(sx + (1 if rng.random() < 0.3 else 0), sy + t, pal[int(rng.integers(1, 5))], 0.95)
    return _jit(c, seed + 3, amp=4)


def draw_partridgefoot(seed, flowers):
    """Partridgefoot (Luetkea): a dense low mat of finely divided, three-lobed leaves with creamy-white flower spikes standing a
    hand above it. 32x48 baked tile; flowers=False gives the mat alone (the second plane)."""
    rng = np.random.default_rng(seed)
    c = Canvas(32, 48)
    gs = ["#2f5f34", "#417a3c", "#5a9648", "#7cb25a"]
    for i in range(46):                       # leaf tufts: little fans of three to five forked fingers
        x0 = 16 + rng.uniform(-11, 11)
        h = rng.uniform(4, 8) * (1.0 - abs(x0 - 16) / 28)
        for k in range(int(rng.integers(3, 6))):
            ang = (k - 2) * 0.42 + rng.uniform(-0.12, 0.12)
            for t in range(int(h)):
                c.put(x0 + np.sin(ang) * t, 47 - np.cos(ang) * t - (t > h - 2) * 0, gs[min(3, 1 + (t > h * 0.55) + int(rng.random() < 0.15))] if t else gs[0])
    if flowers:
        for x, h in ((9, 17), (15, 24), (22, 19), (26, 14)):
            for y in range(47 - h, 44):
                c.put(x + (0 if y > 47 - h + 2 else 0), y, "#6a9a4a", 0.95)
            for r in range(9):                    # the raceme: paired cream flowers, then buds
                y = 47 - h + r
                for s in ((-1, 1) if r < 8 else (0,)):
                    c.put(x + s, y, "#f2ecd0" if (r + s) % 2 == 0 else "#e0d8b4")
                if r % 3 == 1:
                    c.put(x, y, "#d9c25a")
            c.put(x, 47 - h - 1, "#c9d09a")
    return _jit(c, seed + 5, amp=4)


def draw_clubmoss(seed):
    """Running clubmoss: creeping stems that send up tiny erect 'pine trees' (a 1 px stem with short needle branches that
    shorten toward the tip), and now and then a forked yellow-tan stalk carrying two cones. 48x28 baked tile (17 x 10 units).
    (2026-12-12 review: the 48x20 tile with 11 pale shoots read as a faint star) now 17 darker, denser shoots, three tones."""
    rng = np.random.default_rng(seed)
    H = 28
    c = Canvas(48, H)
    gs = ["#2c5220", "#3a6626", "#4a782c", "#5e8c36"]
    for x in range(0, 48):                    # the creeping stem along the ground
        c.put(x, H - 1, "#3e4e24", 0.9)
    xs = sorted(rng.uniform(2, 46, size=17))
    for x0 in xs:
        h = int(rng.integers(10, 19))
        x0 = int(round(x0))
        for y in range(h):
            yy = H - 2 - y
            c.put(x0, yy, gs[0])
            L = max(1, int(round(3.0 * (1 - y / h) + 0.7)))
            if y >= 1:
                for sd in (-1, 1):
                    for k in range(1, L + 1):
                        c.put(x0 + sd * k, yy + (1 if k == L and L > 1 else 0), gs[min(3, 1 + (y % 3 == 0) + (k == L))])
        c.put(x0, H - 2 - h, gs[3])
    for x0 in (8, 27, 40):                    # fertile stalks with a pair of cones
        h = int(rng.integers(20, 23))
        for y in range(h):
            c.put(x0, H - 2 - y, "#7a9446", 0.9)
        c.line(x0, H - 2 - h + 3, x0 - 2, H - 2 - h, "#7a9446")
        c.line(x0, H - 2 - h + 3, x0 + 2, H - 2 - h, "#7a9446")
        for cx in (x0 - 2, x0 + 2):
            for k in range(1, 5):
                c.put(cx, H - 2 - h - k + 1, "#c4b450" if k % 2 else "#a8983c")
    return _jit(c, seed + 7, amp=5)


def ragged_edge(a, seed, width=3.0):
    """Clear the moss tile near its border with a noisy falloff, so a lone moss block ends in ragged clumps, not a square."""
    rng = np.random.default_rng(seed)
    o = a.copy()
    n = o.shape[0]
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.minimum(np.minimum(xx, n - 1 - xx), np.minimum(yy, n - 1 - yy)).astype(float)
    keep = d + rng.uniform(-1.6, 1.6, size=d.shape) >= width * rng.uniform(0.4, 1.0, size=d.shape)
    o[..., 3] = np.where(keep, o[..., 3], 0)
    return o


def draw_moss(seed, cover, light):
    """A moss carpet seen from above on 32x32 (tiles in both directions): fuzzy emerald clumps with lighter tips and darker
    hollows; `cover` is the share of the tile that is moss (the rest is clear, so the ground shows)."""
    rng = np.random.default_rng(seed)
    n = np.zeros((32, 32))
    for sc, wgt in ((4, 1.0), (8, 0.7), (16, 0.5)):          # wrap-around value noise, so the tile repeats
        g = rng.random((32 // sc + 1, 32 // sc + 1))
        g[-1, :] = g[0, :]
        g[:, -1] = g[:, 0]
        yy, xx = np.mgrid[0:32, 0:32] / sc
        y0, x0 = yy.astype(int), xx.astype(int)
        fy, fx = yy - y0, xx - x0
        v = (g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx) * fy
        n += v * wgt
    n /= n.max()
    a = np.zeros((32, 32, 4))
    pal = [hexrgb(h) for h in ("#2e4220", "#3e5628", "#4f6a30", "#62803a", "#789446")]  # vanilla-muted (2026-12-12 review: was emerald)
    cut = np.quantile(n, 1 - cover)
    for y in range(32):
        for x in range(32):
            if n[y, x] >= cut:
                k = (n[y, x] - cut) / max(1 - cut, 1e-6)
                i = int(np.clip(k * (len(pal) - 1) + rng.uniform(-0.9, 0.9) + light, 0, len(pal) - 1))
                a[y, x] = [*pal[i], 255]
    return a


def moss_fringe(seed):
    """A fine fuzzy fringe for the low crossed planes of the moss block: 48x8, tufts of tiny sprigs along the bottom."""
    rng = np.random.default_rng(seed)
    c = Canvas(48, 8)
    pal = ["#3e5628", "#4f6a30", "#62803a", "#789446"]
    for x in range(48):
        h = int(rng.integers(2, 6))
        for y in range(h):
            c.put(x, 7 - y, pal[min(3, int(y / h * 3) + int(rng.random() < 0.3))])
    return _jit(c, seed, amp=5)


def washington_shapes():
    """The moss block: a thin carpet over the whole block (ragged edges, so a patch of moss blocks joins up and a lone one ends
    in clumps), a lumpier second layer and a few small tufts. Clubmoss: crossed planes over a sparse moss mat."""
    # (2026-12-12 review 2: the 2-unit mat with four full-width fringe planes read as a small green cake on the grass) now lies flat
    face = lambda tex, uv: {"texture": tex, "uv": uv}
    els = [{"name": "carpet", "from": [0.0, 0.0, 0.0], "to": [16.0, 0.4, 16.0], "shade": False,
            "faces": {"up": face("#carpet", [0.0, 0.0, 16.0, 16.0])}},
           {"name": "lumps", "from": [1.0, 0.4, 1.0], "to": [15.0, 1.1, 15.0], "shade": False,
            "faces": {"up": face("#patch", [0.0, 0.0, 16.0, 16.0])}}]
    for k, (x, z, ang) in enumerate(((4.5, 4.0, 20), (11.0, 6.5, 70), (6.0, 11.5, 130), (12.0, 12.0, 160))):
        for t, extra in enumerate((0, 90)):
            els.append({"name": f"tuft{k}{'ab'[t]}", "from": [x - 2.5, 0.4, z - 0.5], "to": [x + 2.5, 2.4, z + 0.5], "shade": False,
                        "renderPass": 1, "rotationOrigin": [x, 0.0, z], "rotationY": float(ang + extra),
                        "faces": {"north": {"texture": "#fringe", "uv": [k * 4.0, 0.0, k * 4.0 + 5.0, 16.0]},
                                  "south": {"texture": "#fringe", "uv": [k * 4.0, 0.0, k * 4.0 + 5.0, 16.0]}}})
    data = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {},
            "textures": {}, "elements": els}
    path = f"{SHP}/moss.json"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent="\t")
    path = f"{SHP}/clubmoss.json"
    plane_shape(path, 17.0, 10.0, (0, 30, 60, 90, 120, 150), sizes=(1.0, 0.8, 0.92, 0.72, 0.96, 0.78), wind_h=1, tint=False)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["elements"].insert(0, {"name": "mat", "from": [0.5, 0.0, 0.5], "to": [15.5, 0.3, 15.5], "shade": False,
                                "faces": {"up": face("#patch", [0.0, 0.0, 16.0, 16.0])}})
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent="\t")
    plane_shape(f"{SHP}/fern/ladyfern.json", 24.0, 32.0, (0, 45, 90, 135), tex=("t1", "t2", "t3", "t4"), sizes=(1.0, 0.84, 0.94, 0.72), tilt=22.0)


def make_washington():
    """Washington's P1 understory plants (docs/vegetation/species/<id>.md): the lilies, anemone and partridgefoot tiles for the
    wildflower block, lady fern tiles from vanilla's deer and cinnamon ferns, clubmoss and moss."""
    for name, fa, fb in (("avalanchelily", draw_lily(True, 41), draw_lily(False, 42)),
                         ("westernanemone", draw_anemone(51, True), draw_anemone(52, False)),
                         ("partridgefoot", draw_partridgefoot(61, True), draw_partridgefoot(62, False))):
        save(fa, f"{TEX}/herb/{name}/petal-a.png")
        save(fb, f"{TEX}/herb/{name}/petal-b.png")
        for side in "ab":
            save(np.zeros((48, 32, 4)), f"{TEX}/herb/{name}/stem-{side}.png")
    # lady fern: four of vanilla's pinnate fronds (deer fern x3, cinnamon fern), mirrored and a little lighter than the sword fern's
    for i, src in enumerate(("deerfern/tall1", "deerfern/tall2", "deerfern/tall3", "cinnamonfern/tall"), 1):
        a = load(f"{VT}/fern/{src}.png")[:, ::-1 if i % 2 else 1].copy()
        a[..., :3] *= 1.12
        save(a, f"{TEX}/fern/ladyfern/fern{i}.png")
    save(draw_clubmoss(71), f"{TEX}/herb/clubmoss.png")
    save(ragged_edge(draw_moss(81, 0.9, 0.0), 84, 3.0), f"{TEX}/herb/moss-carpet.png")
    save(ragged_edge(draw_moss(82, 0.55, 0.5), 85, 2.0), f"{TEX}/herb/moss-patch.png")
    save(moss_fringe(83), f"{TEX}/herb/moss-fringe.png")
    washington_shapes()


# ---------------------------------------------------------------- flower pots and planters
# plantContainable: vanilla's flowerpot and planter shapes show a 32x32 side view of the whole plant on two crossed planes
# (textures block/plant/potted/<type>, see vanilla's flower.json). Ours are made from the plants' own tiles (baked green where
# the tile is grey and tinted by the climate) or drawn in the same style: stems from the bottom edge, 16 to 28 px tall.
POT = f"{TEX}/potted"
POT_GREENS = ["#3f7a2a", "#4f8e36", "#62a042", "#78b454"]


def _spr(a):
    """Crop to the opaque pixels."""
    m = a[..., 3] > 40
    if not m.any():
        return None
    ys, xs = np.where(m)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _fit(a, w, h):
    """Scale to fit in w x h keeping the aspect: nearest when it grows, area-averaged and re-thresholded (crisp pixels) when it shrinks."""
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    k = min(w / im.width, h / im.height)
    nw, nh = max(1, round(im.width * k)), max(1, round(im.height * k))
    if k >= 1:
        im = im.resize((nw, nh), Image.NEAREST)
    else:
        im = im.resize((nw, nh), Image.LANCZOS)
    o = np.asarray(im, dtype=float).copy()
    o[..., 3] = np.where(o[..., 3] > 110, 255, 0)
    return o


def _stamp(canvas, spr, cx, bottom=31):
    """Alpha-composite `spr` (array) onto the PIL canvas, centred on x=cx with its lowest row at y=bottom (clipped to the tile)."""
    if spr is None:
        return
    layer = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    layer.paste(Image.fromarray(np.clip(spr, 0, 255).astype(np.uint8), "RGBA"), (int(cx - spr.shape[1] // 2), int(bottom - spr.shape[0] + 1)))
    canvas.alpha_composite(layer)


def _blades(canvas, cx, n, h, seed, spread=9, greens=POT_GREENS):
    """Grass-like leaves curving out from the base at x=cx, bottom row 31."""
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(canvas)
    for i in range(n):
        side = (i / max(n - 1, 1)) * 2 - 1
        top_x = cx + side * spread + rng.uniform(-1.5, 1.5)
        top_y = 31 - h * rng.uniform(0.7, 1.0) * (1 - 0.35 * abs(side))
        mid = (cx + side * spread * 0.35, (31 + top_y) / 2)
        col = hexrgb(greens[int(rng.integers(len(greens)))]).astype(int)
        pts = [(cx, 31), mid, (top_x, top_y)]
        d.line(pts, fill=tuple(col) + (255,), width=1)




def _pot_save(name, canvas):
    a = np.asarray(canvas, dtype=float).copy()
    a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
    save(leafdraw.jitter(a, sum(map(ord, name)), amp=3, speck=0.04, speck_amp=7), f"{POT}/{name}.png")


def _canvas():
    return Image.new("RGBA", (32, 32), (0, 0, 0, 0))


def pot_trillium():
    c = _canvas()
    d = ImageDraw.Draw(c)
    for cx, top, sc in ((11, 9, 1.0), (21, 14, 0.8)):
        g = (88, 142, 58, 255)
        gd = (58, 108, 40, 255)
        d.line([(cx, 31), (cx, top + 6)], fill=gd)
        y = top + 7
        for sx in (-1, 1):       # the whorl of three bracts, two seen edge-on and one toward the viewer
            d.polygon([(cx, y), (cx + sx * 4, y - 3), (cx + sx * 9 * sc, y - 1), (cx + sx * 6, y + 3)], fill=g, outline=gd)
        d.polygon([(cx, y + 1), (cx - 3, y + 5), (cx, y + 8), (cx + 3, y + 5)], fill=(104, 160, 68, 255), outline=gd)
        # the flower: three white petals above the bracts, a yellow centre, the pink of an aged flower at the edge of the lower one
        d.polygon([(cx, top - 1), (cx - 4, top + 2), (cx - 4, top + 5), (cx, top + 7), (cx + 4, top + 5), (cx + 4, top + 2)], fill=(246, 244, 238, 255), outline=(206, 206, 196, 255))
        d.line([(cx, top + 1), (cx, top + 6)], fill=(222, 222, 212, 255))
        d.point([(cx, top + 3)], fill=(232, 204, 70, 255))
        if cx > 16:
            d.point([(cx - 3, top + 4), (cx + 3, top + 4)], fill=(232, 168, 188, 255))
    _blades(c, 16, 5, 7, 31, spread=11)
    _pot_save("trillium", c)


def pot_camas():
    c = _canvas()
    _blades(c, 15, 9, 15, 32, spread=11)
    for i, (cx, h) in enumerate(((11, 27), (20, 23), (16, 30))):
        pet = _spr(load(f"{TEX}/flower/petal/camas{i + 1}.png"))
        _stamp(c, _fit(pet, 12, h), cx, 24 if i < 2 else 25)
        ImageDraw.Draw(c).line([(cx, 24), (cx, 28)], fill=(78, 130, 52, 255))
    _blades(c, 16, 7, 12, 33, spread=7)
    _pot_save("camas", c)


def pot_wapato():
    c = _canvas()
    d = ImageDraw.Draw(c)
    g, gd = (88, 146, 60, 255), (52, 104, 38, 255)
    for cx, top in ((9, 20), (23, 22)):      # arrowheads on long stalks
        d.line([(cx, 31), (cx, top + 2)], fill=gd)
        d.polygon([(cx, top - 7), (cx + 3, top - 2), (cx + 6, top + 3), (cx + 1, top + 1), (cx, top + 4),
                   (cx - 1, top + 1), (cx - 6, top + 3), (cx - 3, top - 2)], fill=g, outline=gd)
        d.line([(cx, top - 6), (cx, top + 2)], fill=(122, 176, 84, 255))
    pet = _spr(load(f"{TEX}/flower/petal/wapato1.png"))
    _stamp(c, _fit(pet, 14, 26), 16, 28)
    d.line([(16, 28), (16, 31)], fill=gd)
    _pot_save("wapato", c)


def pot_skunkcabbage():
    lv = bake(load(f"{TEX}/flower/skunkcabbage-leaves.png"), "#4c8a36", hi=1.35)
    sp = load(f"{TEX}/flower/skunkcabbage-spathe.png")
    both = np.zeros_like(lv)
    both[...] = lv
    m = sp[..., 3] > 40
    both[m] = sp[m]
    c = _canvas()
    _stamp(c, _fit(_spr(both), 30, 24), 16, 31)
    _pot_save("skunkcabbage", c)


def pot_oxalis():
    lv = bake(load(f"{TEX}/herb/oxalis-leaves.png"), "#4f9440", hi=1.3)
    fl = load(f"{TEX}/herb/oxalis-flowers.png")
    both = lv.copy()
    m = fl[..., 3] > 40
    both[m] = fl[m]
    c = _canvas()
    s = _spr(both)
    _stamp(c, _fit(s, 28, 18), 16, 31)
    _pot_save("oxalis", c)


def pot_wild(name):
    """A wildflower of the herb tiles: the flower tile (coloured, 32x48) over its leaf tile (baked green when grey)."""
    h = f"{TEX}/herb/{name}"
    c = _canvas()
    if name == "lupine":
        _blades(c, 16, 7, 9, 41, spread=10)
        for cx, i, ht in ((10, 1, 22), (21, 4, 26), (16, 3, 30)):
            _stamp(c, _fit(_spr(load(f"{h}/petal{i}-a.png")), 10, ht), cx, 26 if ht < 30 else 27)
            ImageDraw.Draw(c).line([(cx, 26), (cx, 29)], fill=(70, 120, 48, 255))
        _blades(c, 16, 6, 10, 42, spread=8)
        _pot_save(name, c)
        return
    pet = load(f"{h}/petal-a.png")
    st = load(f"{h}/stem-a.png")
    if st[..., 3].max() > 40:
        st = bake(st, "#4f8e36", hi=1.4)
        m = pet[..., 3] > 40
        both = st.copy()
        both[m] = pet[m]
    else:
        both = pet
    s = _spr(both)
    _stamp(c, _fit(s, 26, 28), 16, 31)
    _pot_save(name, c)


def pot_fern(name, src, color):
    a = bake(load(f"{TEX}/fern/{src}.png"), color, hi=1.45, lo=0.5)
    c = _canvas()
    _stamp(c, _fit(_spr(a), 32, 30), 16, 31)
    _pot_save(name, c)


def make_potted():
    pot_trillium()
    pot_camas()
    pot_wapato()
    pot_skunkcabbage()
    pot_oxalis()
    for n in ("balsamroot", "lupine", "paintbrush", "fireweed", "avalanchelily", "westernanemone", "partridgefoot"):
        pot_wild(n)
    pot_fern("swordfern", "swordfern/fern1", "#3f7a2e")
    pot_fern("ladyfern", "ladyfern/fern1", "#6aa84a")
    pot_fern("brackenfern", "brackenfern/tall", "#7f9a3c")


def main():
    for n, c in FRUITING.items():
        make_fruiting(n, c)
    for n, c in SHRUBS.items():
        make_shrub(n, c)
    make_ferns()
    make_grasses()
    make_wildoats()
    make_flowers()
    make_drawn()
    make_marsh()
    make_beachgrass()
    make_pickleweed()
    make_wildflowers()
    make_washington()
    make_skunkcabbage()
    make_shapes()
    make_fern_shapes()
    make_potted()
    print("done")


if __name__ == "__main__":
    main()
