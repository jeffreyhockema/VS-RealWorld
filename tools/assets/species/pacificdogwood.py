"""Pacific dogwood textures and leaf shapes (docs/vegetation/species/pacificdogwood.md). Run through make_tree.py:

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py pacificdogwood
    tools/.venv/Scripts/python.exe tools/assets/species/pacificdogwood.py --shapes     # the shapes and bracts only

A small understory tree whose white flower bracts must read white in April and May, although every leaf colour map in
the game tints toward green. How: the leaf block carries its colour maps on the shape's elements (spec
"leavesMapsInShape"), and the shape adds a few planes of a white flower texture (bracts.png) that have a season map but
NO climate map. The shader starts an element's tint at white and mixes in the season map by seasonWeight
(shaderincludes/colormap.fsh), so with no climate map a white key in the season map gives pure white in any climate.
The bract map (tools/assets/colormaps/dogwoodbract.json) is white from early April to late May, leaf green in summer
(the planes then read as more leaves), red in October (the berry clusters) and brown in winter; the leaves have their
own map (dogwood.json): fresh green, red-pink in autumn. Both are flagged deciduous, so Real World's mild-winter shader
patch leaves them alone.

- Wood: the shared wood style (_woodstyle.py SPECIES["pacificdogwood"]): thin grey-brown bark in small square scales.
- Leaves: the shared leaf style (_leafstyle.py SPECIES["pacificdogwood"]): oval leaves with curved veins.
- Leaf block shapes (shapes/block/tree/pacificdogwood/): crown.json is vanilla's leaves/normal (two crossed planes) with
  the species' maps on them, plus five bract planes (four tilted 40 degrees outward round the block, reaching past
  its leaf planes, one level on top); crown-lod0.json is vanilla's near-range leaves/normal-lod0 (drawn in addition near the player) with the maps.
- Bracts: bracts.png, 32 x 32: eight or nine flowers of 4-6 broad bracts round a yellow-green head, shaded in the
  pixels of vanilla's pear blossom (a cool, faintly blue-grey white, as the photos' shaded bracts #bccfd8).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import _woodstyle  # noqa: E402
from texlib import lum, save, vanilla  # noqa: E402
from mods import CONTENT  # noqa: E402
from vsjson import load  # noqa: E402

SID = "pacificdogwood"
SHAPES = CONTENT / "shapes" / "block" / "tree" / SID
T = f"realworldassets:block/tree/{SID}/"
CLIMATE = "climatePlantTint"
SEASON = "realworldSeasonalDogwood"
BRACT_SEASON = "realworldSeasonalDogwoodBract"
sys.path.append(str(Path(__file__).resolve().parents[2]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
VS_SHAPES = vs_root() / "assets/survival/shapes/block/plant/leaves"


# ---------------------------------------------------------------- the bract texture

def _ramp():
    """Six colours from vanilla's pear blossom, darkest to brightest (luminance quantiles of its opaque pixels)."""
    a = vanilla("block/plant/fruittree/pear/largeblossom")
    m = a[..., 3] > 128
    px = a[m][:, :3]
    L = px.mean(1)
    order = np.argsort(L)
    px = px[order]
    out = []
    for q in (0.04, 0.2, 0.4, 0.6, 0.8, 0.96):
        i = int(q * (len(px) - 1))
        lo, hi = max(0, i - 6), min(len(px), i + 7)
        out.append(px[lo:hi].mean(0))
    return np.array(out)


def bracts(path, seed=11, size=32):
    rng = np.random.default_rng(seed)
    ramp = _ramp()
    head = [_woodstyle.hexc(c) for c in ("#6e6a30", "#9a9444", "#b8b25e")]
    img = np.zeros((size, size, 4), np.float32)
    # flower centres, spread over the tile with a margin, none too close
    pts = []
    tries = 0
    while len(pts) < 9 and tries < 4000:
        tries += 1
        R = rng.uniform(4.0, 5.2)
        x, y = rng.uniform(R + 0.5, size - R - 1.5), rng.uniform(R + 0.5, size - R - 1.5)
        if all(math.hypot(x - px, y - py) > R + pr - 1.6 for px, py, pr in pts):
            pts.append((x, y, R))
    for (cx, cy, R) in pts:
        n = int(rng.choice([4, 5, 6, 6]))
        ph = rng.uniform(0, 2 * math.pi)
        for y in range(int(cy - R - 1), int(cy + R + 2)):
            for x in range(int(cx - R - 1), int(cx + R + 2)):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                r = math.hypot(dx, dy)
                th = math.atan2(dy, dx) - ph
                c = abs(math.cos(n / 2 * th))                  # 1 on a bract's midline, 0 between bracts
                edge = R * (0.52 + 0.48 * c ** 0.6)
                if r > edge:
                    continue
                if r < 1.25:                                   # the button of tiny true flowers
                    v = 2 if (dx + dy) < 0 else 1
                    v = v if rng.random() > 0.25 else v - 1
                    img[y, x, :3] = head[v]
                    img[y, x, 3] = 255
                    continue
                # vanilla's two-tone: lit toward the upper left, a darker rim on the lower right, a crease between bracts
                t = 3.6 - 1.2 * (dx + dy) / (2 * R)
                if r > edge - 1.0 and (dx + dy) > 0:
                    t -= 1.6
                if c < 0.35 and r > 1.8:
                    t -= 1.3
                if r < 2.2:
                    t -= 0.6                                   # shade round the head
                t += rng.normal(0, 0.45)
                k = int(np.clip(round(t), 0, 5))
                img[y, x, :3] = ramp[k]
                img[y, x, 3] = 255
    save(img, path)
    return img


# ---------------------------------------------------------------- shapes

def _r(x):
    return round(float(x), 3)


def _origin(name, o, children, **rot):
    e = {"name": name, "from": [0.0, 0.0, 0.0], "to": [0.0, 0.0, 0.0], "rotationOrigin": o, "faces": {}}
    e.update(rot)
    e["children"] = children
    return e


def bract_plane(name, az, tilt, y, out, half):
    """A level plane of the bract texture `half` px either side of a point `out` px from the block's centre toward
    azimuth az at height y, tilted `tilt` degrees about its centre so it faces up and outward."""
    cz = 8 + out
    p = {"name": name, "from": [_r(8 - half), _r(y), _r(cz - half)], "to": [_r(8 + half), _r(y), _r(cz + half)],
         "shade": False, "gradientShade": True, "rotationOrigin": [8.0, _r(y), _r(cz)], "rotationX": _r(tilt),
         "seasonColorMap": BRACT_SEASON,
         "faces": {"up": {"texture": "#bracts", "uv": [0.0, 0.0, 32.0, 32.0]}}}
    return _origin(f"{name}az", [8.0, 8.0, 8.0], [p], rotationY=_r(az))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent="\t", ensure_ascii=False)
        f.write("\n")


def _with_maps(elements):
    out = []
    for e in elements:
        e = dict(e)
        e["climateColorMap"] = CLIMATE
        e["seasonColorMap"] = SEASON
        out.append(e)
    return out


def shapes():
    rng = np.random.default_rng(5)
    base = {
        "editor": {"allAngles": True, "singleTexture": False},
        "textureWidth": 32, "textureHeight": 32,
        "textureSizes": {"largeleaves": [32, 32], "smallleaves": [16, 16], "branch": [16, 16], "bracts": [32, 32]},
        "textures": {"largeleaves": T + "leaves-large", "smallleaves": T + "leaves-small1", "branch": T + "branch",
                     "bracts": T + "bracts"},
    }
    normal = load(VS_SHAPES / "normal.json")
    els = _with_maps(normal["elements"])
    # the bracts: three planes tilted outward round the block (so they show from the side) and one level on top
    for i, (az, y) in enumerate(((20, 10.5), (110, 7.5), (200, 12.0), (290, 9.0))):
        els.append(bract_plane(f"Bracts{i + 1}", az + rng.uniform(-12, 12), -40 + rng.uniform(-6, 6), y, 6.5, 11.0))
    els.append(bract_plane("Bracts5", rng.uniform(0, 360), -8.0, 15.0, 0.0, 11.0))
    write_json(SHAPES / "crown.json", dict(base, elements=els))
    lod0 = load(VS_SHAPES / "normal-lod0.json")
    write_json(SHAPES / "crown-lod0.json", dict(base, elements=_with_maps(lod0["elements"])))


def make(out):
    """Writes the species' wood textures and the bract texture into the folder out, and its leaf shapes (make_tree.py
    adds the leaf textures)."""
    out = Path(out)
    _woodstyle.write(out, SID)
    bracts(out / "bracts.png")
    shapes()


if __name__ == "__main__":
    if "--shapes" in sys.argv:
        bracts(CONTENT / "textures" / "block" / "tree" / SID / "bracts.png")
        shapes()
    else:
        make(CONTENT / "textures" / "block" / "tree" / SID)
