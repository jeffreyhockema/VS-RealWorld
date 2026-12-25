"""Logo images for the mod database (480x320, the size of its mod cards and link previews): one look for both mods, in the game's own title font.

    python tools/moddb/make_logos.py <out dir> [name ...]
    python tools/moddb/make_logos.py --icons [name] (both mods' modicon.png, 256x256, for the game's mod list)

The pictures are our own screenshots (reference/moddb-shots, not in git); the relief is drawn from the coverage map's grid
(review/moddb/map-grid.npy, made by make_map.py), seen from over the Pacific with north on the left. A new state: run make_map.py --redo first, add its label to `relief` and move `centre` if needed.
"""
import os, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / "reference/moddb-shots"
FONTS = Path(os.environ.get("VINTAGE_STORY", "G:/Games/Vintagestory")) / "assets/game/fonts"
S, W, H = 3, 480, 320
TEAL, GREEN = (143, 207, 192), (188, 215, 127)


def font(size, name="Almendra-Bold"):
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), round(size * S))


# stand-ins in git for screenshots that are only kept locally: the sea behind the map is the in-game half of the Haystack Rock pair
STAND_IN = {"logo/haystack.png": lambda: Image.open(ROOT / "docs/moddb/img/pair-haystack.jpg").convert("RGB").crop((641, 0, 1280, 400))}


def photo(path, cx, cy, width):
    """A 3:2 crop of a screenshot, centred at (cx, cy) and `width` wide, in fractions of the picture."""
    im = Image.open(SHOTS / path).convert("RGB") if (SHOTS / path).exists() else STAND_IN[path]()
    w = im.width * width; h = w * H / W
    x = min(max(cx * im.width - w / 2, 0), im.width - w); y = min(max(cy * im.height - h / 2, 0), im.height - h)
    return im.resize((W * S, H * S), Image.LANCZOS, box=(x, y, x + w, y + h))


def shade(im, top, bottom, color=(14, 24, 26)):
    """Darkens the bottom (from `top` to `bottom`, in fractions of the height) so the title reads."""
    g = Image.new("L", (1, H * S))
    for y in range(H * S):
        t = min(max((y / (H * S) - top) / (bottom - top), 0), 1); g.putpixel((0, y), round(225 * t * t * (3 - 2 * t)))
    return Image.composite(Image.new("RGB", im.size, color), im, g.resize(im.size))


def text(im, xy, s, size, fill, anchor="ms", track=0):
    f = font(size); glow = Image.new("L", im.size); d = ImageDraw.Draw(glow)
    total = sum(f.getlength(c) for c in s) + track * S * (len(s) - 1)
    x, y = xy[0] * S, xy[1] * S
    x -= {"m": total / 2, "l": 0, "r": total}[anchor[0]]
    at = []
    for c in s:
        at.append((x, c)); x += f.getlength(c) + track * S
    for px, c in at: d.text((px, y + 2 * S), c, font=f, fill=255, anchor="ls", stroke_width=2 * S)
    im.paste((8, 14, 16), (0, 0), glow.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda v: min(255, round(v * .95))))
    d = ImageDraw.Draw(im)
    for px, c in at: d.text((px, y), c, font=f, fill=fill, anchor="ls", stroke_width=round(.5 * S), stroke_fill=(20, 30, 32))


def frame(im, color, edge=5, line=2):
    d = ImageDraw.Draw(im); a, b = edge * S, line * S; d.rectangle([0, 0, im.width - 1, im.height - 1], outline=(20, 30, 32), width=a)
    d.rectangle([a, a, im.width - 1 - a, im.height - 1 - a], outline=color, width=b)


def relief(im, yaw=40, km=9, tilt=55, fit=(16, 14, 464, 210), zmax=16, seed=3, names=True, centre=(40.8, -120.6)):
    """The states as a blocky relief seen from over the Pacific (north on the left), drawn on im. It fills the box
    `fit` (in logo pixels); heights are exaggerated."""
    sys.path[:0] = [str(ROOT / "tools/moddb"), str(ROOT / "tools/baker")]
    import numpy as np, make_map, source_census
    g = np.load(make_map.GRID); P = make_map.P; K = np.cos(np.radians(41)); KM = 111.32
    m = Image.new("L", (g.shape[1], g.shape[0])); d = ImageDraw.Draw(m)
    for k, n in enumerate(make_map.STATES):
        geom = source_census.state_geometry(n, Path(make_map.DATA + "/baker-cache"), log=lambda *a: None)
        for p in getattr(geom, "geoms", [geom]):
            if p.area > .06: d.polygon([((a - make_map.W) * P, (make_map.N - b) * P) for a, b in p.exterior.coords], fill=k + 1)
    ids = np.array(m); land = ids > 0
    z = np.where(np.isnan(g), 0, np.clip(g, 0, None)) * land
    # screen axes on the ground: r (to the right) and f (away), for a camera looking along yaw
    a = np.radians(yaw); r = (np.cos(a), -np.sin(a)); f = (np.sin(a), np.cos(a))      # (east, north)
    la0, lo0 = centre; n = int(2300 / km); jj, ii = np.meshgrid(np.arange(n) - n / 2, np.arange(n) - n / 2)
    H = np.zeros((n, n)); T = np.zeros((n, n)); NO = np.zeros((n, n)); ID = np.zeros((n, n), int); M = np.zeros((n, n)); q = 4
    for du in (np.arange(q) + .5) / q - .5:
        for dv in (np.arange(q) + .5) / q - .5:
            u, v = (jj + du) * km, (ii + dv) * km
            e, no = u * r[0] + v * f[0], u * r[1] + v * f[1]
            y = ((make_map.N - (la0 + no / KM)) * P).astype(int); x = ((lo0 + e / (KM * K) - make_map.W) * P).astype(int)
            ok = (y >= 0) & (y < g.shape[0]) & (x >= 0) & (x < g.shape[1]); y, x = np.clip(y, 0, g.shape[0] - 1), np.clip(x, 0, g.shape[1] - 1)
            H += np.where(ok, z[y, x], 0); M += ok & land[y, x]; T = np.maximum(T, np.where(ok, z[y, x], 0)); NO = la0 + no / KM; ID = np.maximum(ID, np.where(ok, ids[y, x], 0))
    H = np.where(M > 0, H / np.maximum(M, 1), 0); H = H + np.clip(T - H - 500, 0, None) * .55; M = M >= q * q * .45
    cols = np.where(M.any(0))[0]; rows = np.where(M.any(1))[0]; st, ct = np.sin(np.radians(tilt)), np.cos(np.radians(tilt)); slab = 5 * S
    nc, nr = cols[-1] - cols[0] + 1, rows[-1] - rows[0] + 1; top = zmax * S * ct
    c = min((fit[2] - fit[0]) * S / nc, ((fit[3] - fit[1]) * S - slab - top) / (nr * st)); cx = (fit[0] + fit[2]) / 2
    step = c * .42; h = np.round(np.power(H / 3000, .85) * zmax * S / step) * step
    x0 = cx * S - (cols[0] + cols[-1] + 1) / 2 * c; y0 = fit[3] * S - slab + rows[0] * c * st
    stops = [(0, (92, 142, 66)), (250, (104, 150, 70)), (800, (132, 152, 82)), (1400, (168, 150, 98)), (2000, (164, 138, 108)), (2600, (196, 184, 170)), (2900, (250, 250, 250))]
    rng = np.random.default_rng(seed); col = np.stack([np.interp(H + np.where(H > 1300, np.clip(NO - 38, 0, None) * 75, 0), [s[0] for s in stops], [s[1][i] for s in stops]) for i in range(3)], -1)
    col = col * (1 + rng.uniform(-.06, .06, (n, n, 1)))
    left = np.pad(h, ((0, 0), (1, 0)))[:, :-1]; back = np.pad(h, ((0, 1), (0, 0)))[1:]
    light = np.clip(1.04 + (h - left) / (c * 4.5) - np.clip(back - h, 0, None) / (c * 9), .62, 1.3)[..., None]
    # surf and a soft shadow on the water
    foam = Image.new("L", im.size); fd = ImageDraw.Draw(foam)
    box = lambda i, j, up, dn: (x0 + j * c, y0 - (i + 1) * c * st - up, x0 + (j + 1) * c, y0 - i * c * st + dn)
    for i, j in zip(*np.where(M)): fd.rectangle(box(i, j, 0, slab), fill=255)
    for blur, color, k in ((22, (58, 160, 168), 1.5), (8, (104, 204, 200), 1.3)):      # the shallows
        im.paste(color, (0, 0), foam.filter(ImageFilter.GaussianBlur(blur * S)).point(lambda v: min(235, int(v * k * .55))))
    im.paste((236, 250, 246), (0, 0), foam.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(.6 * S)))
    lw, line = round(1.3 * S), (255, 250, 225); d = ImageDraw.Draw(im); t = lambda v: tuple(int(min(255, max(0, k))) for k in v)
    for i in range(n - 1, -1, -1):
        for j in np.where(M[i])[0]:
            X0, Y0, X1, Y1 = box(i, j, 0, 0); up = h[i, j] * ct + slab
            front = h[i - 1, j] * ct + slab if i and M[i - 1, j] else 0
            k = col[i, j] * light[i, j]
            if up > front or not front: d.rectangle([X0, Y1 - up, X1, Y1 - front], fill=t(k * (.66 if front else .58)))
            d.rectangle([X0, Y0 - up, X1, Y1 - up], fill=t(k))
            if j + 1 < n and M[i, j + 1] and ID[i, j + 1] != ID[i, j]: d.rectangle([X1 - lw, Y0 - up, X1, Y1 - up], fill=line)
            if i and M[i - 1, j] and ID[i - 1, j] != ID[i, j]: d.rectangle([X0, Y1 - up - lw, X1, Y1 - up], fill=line)
    if names:
        for s, la, lo in (("WA", 47.25, -119.6), ("OR", 43.75, -120.2), ("CA", 36.9, -120.3), ("NV", 39.4, -116.9), ("ID", 44.3, -114.7)):
            e, no = (lo - lo0) * KM * K, (la - la0) * KM; u, v = e * r[0] + no * r[1], e * f[0] + no * f[1]
            j, i = int(u / km + n / 2), int(v / km + n / 2)
            text(im, ((x0 + (j + .5) * c) / S, (y0 - i * c * st - slab - h[i, j] * ct) / S + 8), s, 25, (255, 255, 255))
    return im


def title(im, small, big, size, color):
    """The lettering both logos share: a small line in the mod's colour over the shared name."""
    text(im, (240, 236), small, 30, color, track=3); text(im, (240, 291), big, size, (255, 255, 255)); frame(im, color); return im


def realworld_relief(**kw):
    return title(shade(relief(Image.blend(photo("logo/haystack.png", .14, .82, .22), Image.new("RGB", (W * S, H * S), (30, 116, 132)), .62), **kw), .60, .90), "US - WEST", "Real World", 66, TEAL)


def flora(path, cx, cy, w):
    return title(shade(photo(path, cx, cy, w), .50, .86), "FLORA & FAUNA", "Real World", 66, GREEN)


def icon(draw, color):
    """A square icon for the game's own mod list: the logo's picture without the lettering, which is too small to read there."""
    global H
    keep, H = H, W
    try: im = draw()
    finally: H = keep
    frame(im, color, 14, 9); return im


def icon_map():
    sea = Image.blend(photo("logo/haystack.png", .14, .82, .16), Image.new("RGB", (W * S, H * S), (30, 116, 132)), .62)
    return relief(sea, yaw=22, tilt=68, km=14, fit=(36, 34, 444, 440), zmax=30, names=False, centre=(40.8, -118.0))


ICONS = {"modicon.png": (icon_map, TEAL), "realworldassets/modicon.png": (lambda: photo("candidates/elk-1.png", .326, .565, .165), GREEN)}

LOGOS = {
    "realworld-map": lambda: realworld_relief(yaw=50, tilt=57, km=8, fit=(14, 22, 466, 213), centre=(40.8, -118.0)),
    "flora-elk": lambda: flora("candidates/elk-1.png", .355, .63, .40),
}

if __name__ == "__main__":
    if sys.argv[1:2] == ["--icons"]:
        for n in sys.argv[2:] or ICONS:      # one icon by name when the other's screenshot is missing
            draw, color = ICONS[n]; icon(draw, color).resize((256, 256), Image.LANCZOS).save(ROOT / n, optimize=True); print(n)
        sys.exit()
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:] or LOGOS:
        LOGOS[n]().resize((W, H), Image.LANCZOS).save(out / f"{n}.png", optimize=True); print(out / f"{n}.png")
