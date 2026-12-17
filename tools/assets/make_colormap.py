"""Makes a custom season colour map from a few keyframe colours (docs/VEGETATION.md, "Custom colour maps").

    tools/.venv/Scripts/python.exe tools/assets/make_colormap.py whiteoakautumn

Reads tools/assets/colormaps/<name>.json and writes

    realworldassets/assets/realworldassets/textures/environment/seasons/<name>.png   128 x 16, as vanilla's seasonal maps
    realworldassets/assets/realworldassets/patches/colormap-<name>.json              adds the map to game:config/colormaps.json

make_tree.py runs this for a species whose spec has "seasonMap": "<name>" (and then uses the map's code as the species'
seasonTint unless the spec names its own). Nothing else is touched, so maps can be made in parallel.

The spec (relaxed JSON):

    {
        "code": "realworldSeasonalWhiteoakAutumn",     // the name blocks use in seasonColorMap (must start "realworld")
        "keys": {                                      // colour at a time of year; linear in RGB, wrapping round the year
            "jan": "#5f4a2c",                          // a month name = the middle of that month; or a number 0..1
            "oct": ["#7A7A2A", "#8D623A"],             // a pair: row 0 is the first colour, row 15 the second
            ...
        },
        "rowJitter": 0.05,                             // optional: per-row brightness variation (default 0.04)
        "rowShift": 0.012                              // optional: per-row shift along the year (default 0.01)
    }

How the game reads a season map (client shader colormap.vsh; see docs): x is the year (seasonRel, 0 at the start of the
calendar year, plus a little per-block noise of +-0.05), y is one of 16 rows picked by 3D noise per block, the same for
every month. The colour that tints the grey leaf texture is mix(climate map, season map, seasonWeight); in west-side
Oregon seasonWeight is about 0.92, so the keys are close to the leaf tint itself.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vsjson import load  # noqa: E402
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402

W, H = 128, 16
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
# the content mod's (Real World Asset Pack): the colour maps belong to its trees; the map codes keep their "realworld" prefix
TEX_DIR = CONTENT / "textures" / "environment" / "seasons"
PATCH_DIR = CONTENT / "patches"
TEX_BASE = CONTENT_DOMAIN + ":environment/seasons/"


def spec_path(name):
    return HERE / "colormaps" / f"{name}.json"


def hexrgb(s):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", s.strip())
    if not m:
        raise SystemExit(f"bad colour {s!r} (want #rrggbb)")
    v = int(m.group(1), 16)
    return np.array([(v >> 16) & 255, (v >> 8) & 255, v & 255], np.float32) / 255.0


def key_pos(k):
    if k.lower() in MONTHS:
        return (MONTHS.index(k.lower()) + 0.5) / 12
    try:
        v = float(k)
    except ValueError:
        raise SystemExit(f"bad key {k!r}: a month name (jan..dec) or a number 0..1")
    if not 0 <= v <= 1:
        raise SystemExit(f"bad key {k!r}: number outside 0..1")
    return v


def parse_keys(spec):
    keys = []
    for k, v in spec["keys"].items():
        pair = v if isinstance(v, list) else [v, v]
        if len(pair) != 2:
            raise SystemExit(f"key {k}: a colour or a pair of colours")
        keys.append((key_pos(k), hexrgb(pair[0]), hexrgb(pair[1])))
    if len(keys) < 2:
        raise SystemExit("need at least two keys")
    keys.sort(key=lambda t: t[0])
    return keys


def colour_at(keys, x, row):
    """Colour at year position x (wrapped) for a row 0..15."""
    t = row / (H - 1)
    pts = [(p, a * (1 - t) + b * t) for p, a, b in keys]
    pts = [(pts[-1][0] - 1, pts[-1][1])] + pts + [(pts[0][0] + 1, pts[0][1])]
    x = x % 1.0
    for (p0, c0), (p1, c1) in zip(pts, pts[1:]):
        if p0 <= x <= p1:
            f = (x - p0) / (p1 - p0) if p1 > p0 else 0.0
            return c0 * (1 - f) + c1 * f
    return pts[0][1]


def render(spec):
    keys = parse_keys(spec)
    jit, shift = float(spec.get("rowJitter", 0.04)), float(spec.get("rowShift", 0.01))
    rng = np.random.default_rng(zlib_crc(spec["code"]))
    rj = rng.uniform(-1, 1, H)
    rs = rng.uniform(-1, 1, H)
    img = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            c = colour_at(keys, (x + 0.5) / W + rs[y] * shift, y) * (1 + rj[y] * jit)
            img[y, x, :3] = np.clip(np.rint(c * 255), 0, 255)
            img[y, x, 3] = 255
    return img


def zlib_crc(s):
    import zlib
    return zlib.crc32(s.encode())


def make(name):
    p = spec_path(name)
    if not p.exists():
        raise SystemExit(f"no colour map spec {p}")
    spec = load(p)
    code = spec.get("code", "")
    if not code.startswith("realworld") or not re.fullmatch(r"[A-Za-z0-9]+", code):
        raise SystemExit(f"{p}: code must be alphanumeric and start with 'realworld' (not to clash with vanilla's)")
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    PATCH_DIR.mkdir(parents=True, exist_ok=True)
    Image.fromarray(render(spec), "RGBA").save(TEX_DIR / f"{name}.png", optimize=True)
    value = {"code": code, "texture": {"base": TEX_BASE + name}, "loadIntoBlockTextureAtlas": True}
    # deciduous foliage keeps its winter tint in a mild winter (RealClimate.AssetsLoaded); evergreen maps fade to green
    if spec.get("deciduous"):
        value["realworldDeciduous"] = True
    patch = [{
        "op": "add",
        "path": "/-",
        "value": value,
        "file": "game:config/colormaps.json",
    }]
    with open(PATCH_DIR / f"colormap-{name}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(patch, f, indent="\t")
        f.write("\n")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    a = ap.parse_args()
    code = make(a.name)
    print(f"{a.name}: season map {code} written (textures/environment/seasons/{a.name}.png, patches/colormap-{a.name}.json)")


if __name__ == "__main__":
    main()
