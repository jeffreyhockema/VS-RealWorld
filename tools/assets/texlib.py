"""Texture helpers for Real World's tree and plant textures (docs/VEGETATION.md, "Adding a tree").

Every texture is made by a script from vanilla textures, so the results are repeatable: load a vanilla texture, take its
light and shade, re-pattern it with tileable noise, then colour it with a gradient (a few colour stops picked to sit in
vanilla's palette). All patterns tile, because blocks sit side by side.

    from texlib import *
    base = vanilla("block/wood/bark/redwood")       # float RGBA array, 0..255
    l = lum(base)                                   # light and shade, 0..1
    n = noise(32, 32, cells=(6, 2), seed=3)         # tileable value noise, 0..1
    img = gradient(0.6 * n + 0.4 * l, STOPS)        # colour it
    save(img, out / "bark.png")
"""
import math
import os

import numpy as np
from PIL import Image

VANILLA = os.environ.get("VS_ASSETS") or os.path.join(os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory", "assets", "survival")


# ---------------------------------------------------------------- files

def vanilla(path):
    """A vanilla texture as a float RGBA array (0..255). path is under textures/, without .png: "block/wood/bark/pine"."""
    p = os.path.join(VANILLA, "textures", *path.split("/")) + ".png"
    return np.asarray(Image.open(p).convert("RGBA"), dtype=np.float64)


def save(a, path):
    """Saves a float RGBA (or RGB) array as an 8-bit PNG, making the folder."""
    a = np.clip(np.rint(a), 0, 255).astype(np.uint8)
    if a.shape[2] == 3:
        a = np.concatenate([a, np.full(a.shape[:2] + (1,), 255, np.uint8)], axis=2)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    Image.fromarray(a, "RGBA").save(path, optimize=True)


# ---------------------------------------------------------------- tone

def lum(a):
    """Perceived lightness 0..1 of an RGBA/RGB array."""
    return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0


def normalize(x, lo=0.0, hi=1.0):
    """Stretches x to lo..hi."""
    mn, mx = float(x.min()), float(x.max())
    if mx - mn < 1e-9:
        return np.full_like(x, (lo + hi) / 2)
    return lo + (x - mn) / (mx - mn) * (hi - lo)




def gradient(t, stops, alpha=None):
    """Colours t (0..1) with colour stops [(pos, (r, g, b)), ...] sorted by pos. Returns RGBA."""
    t = np.clip(t, 0, 1)
    pos = np.array([s[0] for s in stops], dtype=np.float64)
    cols = np.array([s[1] for s in stops], dtype=np.float64)
    out = np.empty(t.shape + (4,))
    for c in range(3):
        out[..., c] = np.interp(t, pos, cols[:, c])
    out[..., 3] = 255 if alpha is None else alpha
    return out


def recolour(src, stops, contrast=1.0, gamma=1.0):
    """Recolours a vanilla texture: its lightness (stretched, optionally sharpened) through new colour stops. Keeps alpha."""
    l = normalize(lum(src))
    if contrast != 1.0:
        l = np.clip(0.5 + (l - 0.5) * contrast, 0, 1)
    if gamma != 1.0:
        l = l ** gamma
    return gradient(l, stops, alpha=src[..., 3])


def grey(src, mean=None, contrast=1.0):
    """A greyscale copy (leaf textures are grey: the game tints them by climate and season). Keeps alpha.
    mean: the wanted mean grey (0..255) of the opaque pixels."""
    l = lum(src) * 255.0
    m = src[..., 3] > 0
    cur = l[m].mean() if m.any() else 128
    l = cur + (l - cur) * contrast
    if mean is not None:
        l = l + (mean - cur)
    out = src.copy()
    out[..., 0] = out[..., 1] = out[..., 2] = np.clip(l, 0, 255)
    return out


# ---------------------------------------------------------------- tileable patterns

def noise(w, h, cells=(4, 4), seed=0, smooth=True):
    """Tileable value noise 0..1: a random lattice of cells[0] x cells[1] points, wrapped, smoothly interpolated."""
    rng = np.random.default_rng(seed)
    cx, cy = cells
    lat = rng.random((cy, cx))
    xs = np.arange(w) * cx / w
    ys = np.arange(h) * cy / h
    x0 = np.floor(xs).astype(int); fx = xs - x0
    y0 = np.floor(ys).astype(int); fy = ys - y0
    if smooth:
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % cx; y1 = (y0 + 1) % cy
    a = lat[np.ix_(y0, x0)]; b = lat[np.ix_(y0, x1)]
    c = lat[np.ix_(y1, x0)]; d = lat[np.ix_(y1, x1)]
    FX = fx[None, :]; FY = fy[:, None]
    return (a * (1 - FX) + b * FX) * (1 - FY) + (c * (1 - FX) + d * FX) * FY


def fbm(w, h, cells=(4, 4), octaves=3, seed=0, falloff=0.5):
    """Tileable fractal noise 0..1 (octaves of noise, each twice as fine)."""
    total = np.zeros((h, w)); amp = 1.0; norm = 0.0
    cx, cy = cells
    for o in range(octaves):
        total += amp * noise(w, h, (cx * 2 ** o, cy * 2 ** o), seed + 101 * o)
        norm += amp; amp *= falloff
    return total / norm


def warp_x(field, shift):
    """Shifts each row of field sideways by shift[y, x] pixels (wrapping), with linear interpolation."""
    h, w = field.shape
    xs = (np.arange(w)[None, :] + shift) % w
    x0 = np.floor(xs).astype(int); f = xs - x0
    x1 = (x0 + 1) % w
    rows = np.arange(h)[:, None]
    return field[rows, x0] * (1 - f) + field[rows, x1] * f


def cells(w, h, n, seed=0, stretch=(1.0, 1.0), jitter=1.0):
    """Tileable cellular (Worley) noise: n random points, wrapped. Returns (f1, f2, idx): the distance to the nearest
    and second-nearest point and the nearest point's index. stretch scales distances along x and y: (1, 0.25) makes
    cells four times taller than wide, which is how furrowed bark breaks into long plates; f2 - f1 is small along the
    borders (the furrows) and large inside (the plate tops)."""
    rng = np.random.default_rng(seed)
    g = int(math.ceil(math.sqrt(n)))
    pts = []
    for k in range(n):  # jittered grid, so the plates are evenly sized
        i, j = k % g, k // g
        pts.append(((i + 0.5 + (rng.random() - 0.5) * jitter) * w / g, ((j + 0.5 + (rng.random() - 0.5) * jitter) * h / math.ceil(n / g))))
    pts = np.array(pts)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    d = []
    for (px, py) in pts:
        dx = np.abs(xx - px); dx = np.minimum(dx, w - dx)
        dy = np.abs(yy - py); dy = np.minimum(dy, h - dy)
        d.append(np.hypot(dx * stretch[0], dy * stretch[1]))
    d = np.stack(d)
    order = np.argsort(d, axis=0)
    f1 = np.take_along_axis(d, order[0:1], 0)[0]
    f2 = np.take_along_axis(d, order[1:2], 0)[0]
    return f1, f2, order[0]


def blur(a, passes=1):
    """A small wrapping box blur (3x3), for softening a pattern into vanilla's clustered pixel look."""
    for _ in range(passes):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5.0
    return a


def rot90(a, k=1):
    """Rotates a texture a quarter turn (k times, counter-clockwise)."""
    return np.rot90(a, k, axes=(0, 1)).copy()


def speckle(w, h, density, seed=0):
    """A 0/1 mask of single random pixels."""
    return (np.random.default_rng(seed).random((h, w)) < density).astype(np.float64)


# ---------------------------------------------------------------- shapes drawn into textures





def despeckle(img_a, img_l=None, passes=1):
    """Removes isolated pixels from a cut-out leaf texture: any covered pixel with no covered 4-neighbour (wrapping) is
    made see-through. Returns the new alpha (and lightness, unchanged apart from cleared pixels, if given). Isolated
    single pixels read as a dithered checkerboard at in-game scale; vanilla's leaf textures have none."""
    a = (img_a > 0).astype(np.float64)
    for _ in range(passes):
        n = np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)
        a = np.where((a > 0) & (n == 0), 0.0, a)
    out_a = np.where(a > 0, img_a, 0)
    if img_l is None:
        return out_a
    return out_a, np.where(a > 0, img_l, 0)
