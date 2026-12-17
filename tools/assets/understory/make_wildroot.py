"""Wild roots (camas bulb, wapato tuber) item textures and the wapato plant tiles for Real World.

Items recolour vanilla's own textures by luminance (the pixel pattern stays vanilla's):
  camas   = onion shape, texture block/plant/crop/onion/bulb (32x32); raw = brown-black papery skin, cooked = dark caramel
  wapato  = potato shapes, texture item/food/vegetable/potato (16x16) and block/food/meal/group16-potato (32x32);
            raw = pale cream with a faint blue-violet tinge, cooked = golden brown
The wapato plant (block flower-wapato, on vanilla's lilyofthevalley shape scaled 1.4) gets drawn tiles: tinted grey leaf and stalk
planes, baked white petals with yellow centres, like camas's in make_textures.py.

Run (repeatable, overwrites):  tools/.venv/Scripts/python.exe tools/assets/understory/make_wildroot.py
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leafdraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mods import CONTENT  # noqa: E402

VANILLA = os.environ.get("VS_SURVIVAL") or os.path.join(
    os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory", "assets", "survival")
OUT = os.path.join(CONTENT, "textures")  # the content mod, Real World Asset Pack
VT = os.path.join(VANILLA, "textures")


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def load(rel):
    return np.asarray(Image.open(os.path.join(VT, *rel.split("/")) + ".png").convert("RGBA"), dtype=float)


def save(a, rel):
    p = os.path.join(OUT, *rel.split("/")) + ".png"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8), "RGBA").save(p)


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def ramp(a, stops):
    """Luminance (normalised 3rd..97th percentile over opaque pixels) onto colour stops [(t, '#rrggbb'), ...]."""
    o = a.copy()
    l = lum(a)
    m = a[..., 3] > 40
    lo, hi = np.percentile(l[m], 3), np.percentile(l[m], 97)
    t = np.clip((l - lo) / max(hi - lo, 1), 0, 1)
    ts = [s[0] for s in stops]
    cols = np.array([hexrgb(s[1]) for s in stops])
    for c in range(3):
        o[..., c] = np.interp(t, ts, cols[:, c])
    return o


# colour stops (dark -> light)
CAMAS_RAW = [(0, "#17110d"), (0.45, "#3e2c1c"), (0.8, "#6b4e32"), (1, "#c9b48c")]
CAMAS_COOKED = [(0, "#2a1608"), (0.5, "#5e3612"), (1, "#a8702c")]
WAPATO_RAW = [(0, "#8d8aa0"), (0.5, "#d6d0d0"), (1, "#f2eddc")]
WAPATO_COOKED = [(0, "#6a3e12"), (0.5, "#b87a2c"), (1, "#e2b256")]


def items():
    d = "item/food/wildroot"
    bulb = load("block/plant/crop/onion/bulb")
    save(ramp(bulb, CAMAS_RAW), f"{d}/camas-raw")
    save(ramp(bulb, CAMAS_COOKED), f"{d}/camas-cooked")
    for n in ("e2", "s2"):    # the onion shape's green sprouts: roasted dark for the cooked bulb
        a = load(f"block/plant/crop/onion/{n}")
        save(ramp(a, [(0, "#1c1208"), (1, "#5a3a1a")]), f"{d}/camas-cooked-{n}")
    for kind, stops in (("raw", WAPATO_RAW), ("cooked", WAPATO_COOKED)):
        save(ramp(load("item/food/vegetable/potato"), stops), f"{d}/wapato-{kind}")
        save(ramp(load("block/food/meal/group16-potato"), stops), f"{d}/wapato-{kind}-meal")


# ---- wapato plant (32x32 tiles, 32 px = 1 block before the shape's 1.4 scale)

def arrowhead(d, cx, base, h, fill, vein, mirror=1):
    """Sagittate leaf: tip up, two lobes pointing down beside the stalk joint (cx, base)."""
    w = h * 0.42
    pts = [(cx, base - h), (cx + 0.55 * w, base - 0.62 * h), (cx + 0.5 * w, base - 0.3 * h), (cx + 1.0 * w, base + 0.12 * h),
           (cx + 0.25 * w, base + 0.0 * h), (cx, base - 0.12 * h)]
    pts += [(2 * cx - x, y) for x, y in reversed(pts[1:-1])]
    d.polygon([(int(round(x)), int(round(y))) for x, y in pts], fill=fill)
    d.line([(cx, base - h + 2), (cx, base - 1)], fill=vein)


def draw_leaves(seed):
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx, top, h in ((10, 9, 13), (22, 6, 15), (16, 14, 11)):
        base = top + h
        d.line([(cx, 31), (cx, base)], fill=(112, 112, 112, 255))
        d.line([(cx + 1, 31), (cx + 1, base + 6)], fill=(104, 104, 104, 255))
        arrowhead(d, cx, base, h, (150, 150, 150, 255), (190, 190, 190, 255))
    return leafdraw.jitter(np.asarray(im, dtype=float), seed, amp=7, speck=0.14, speck_amp=16)


def draw_stalk(seed, height):
    """The flower stalk: a 2 px grey line with a slight lean and two side whorl branches near the top."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top = 31 - height
    lean = rng.uniform(-0.07, 0.07)
    for y in range(31, top - 1, -1):
        x = 16 + int(round(lean * (31 - y)))
        d.point([(x, y), (x + 1, y)], fill=(122, 122, 122, 255))
    return leafdraw.jitter(np.asarray(im, dtype=float), seed, amp=7, speck=0.1, speck_amp=14), top, lean


def draw_flowers(seed, top, lean, whorls):
    """White three-petalled flowers (5 px: three round petals and a yellow centre) in whorls up the stalk, buds at the tip."""
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white, shade, ctr, bud = (244, 244, 238, 255), (214, 216, 210, 255), (236, 196, 60, 255), (190, 206, 150, 255)
    for k in range(whorls):
        y = top + 3 + k * 4
        sx = 16 + int(round(lean * (31 - y)))
        side = -1 if k % 2 == 0 else 1
        x = sx + side * 4
        d.line([(sx + (1 if side > 0 else 0), y + 1), (x, y)], fill=(106, 150, 74, 255))
        for dx, dy in ((-2, 0), (-1, 0), (1, 0), (2, 0), (-1, -1), (1, -1), (0, -2), (0, -1), (-1, 1), (1, 1), (0, 1)):
            d.point([(x + dx, y + dy)], fill=shade if dy > 0 else white)
        d.point([(x, y)], fill=ctr)
    tx = 16 + int(round(lean * (31 - top)))
    d.point([(tx, top), (tx + 1, top), (tx, top + 1), (tx + 1, top + 1)], fill=bud)
    return leafdraw.jitter(np.asarray(im, dtype=float), seed + 1, amp=5, speck=0.1, speck_amp=10)


def plant():
    d = "block/plant/flower"
    save(draw_leaves(41), f"{d}/stem/wapatoleaves1")
    for i, (h, w) in enumerate(((26, 5), (23, 5), (27, 6)), 1):
        stem, top, lean = draw_stalk(50 + i, h)
        save(stem, f"{d}/stem/wapato{i}")
        save(draw_flowers(50 + i, top, lean, w), f"{d}/petal/wapato{i}")


if __name__ == "__main__":
    items()
    plant()
    print("wrote wildroot item textures and wapato plant tiles under", OUT)
