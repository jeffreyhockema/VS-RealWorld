"""
Our own alpine heathers, replacing a vanilla stand-in (the cholla, the other one, moved to make_desert3d.py) (graphics push 2026-12-13, docs/reviews/graphics/shrubs-r1.md):

- heather: pink mountain-heather (Phyllodoce empetriformis) and white mountain-heather (Cassiope mertensiana) on vanilla heather's
  own shape (flower/1patch-3faces-24x24, 48 px tiles: petal tile untinted, stem tile tinted by the climate). Low mats of needle-leaved
  upright stems; Phyllodoce with clusters of rosy-pink urn bells at the tips, Cassiope with braided cord stems of scale leaves and
  single nodding white bells on red stalks. Block realworldassets:heather-{pink,white}.

Run:  tools/.venv/Scripts/python.exe tools/assets/understory/make_cholla_heather.py
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mods import CONTENT  # noqa: E402
from texlib import save  # noqa: E402

TEX = os.path.join(CONTENT, "textures", "block", "plant")
SHP = os.path.join(CONTENT, "shapes", "block", "plant")
BT = os.path.join(CONTENT, "blocktypes", "plant")


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


# ----------------------------------------------------------------------------------------------------------------- heather
def heather_tiles(kind, seed):
    """-> (petal tile, stem tile), 48x48 each, like vanilla's heather1: the petal tile holds the coloured parts (bells, red
    stalks) and the stems in a baked dark green, the stem tile holds the leafy stems in grey for the climate tint."""
    rng = np.random.default_rng(seed)
    petal = np.zeros((48, 48, 4), float)
    stem = np.zeros((48, 48, 4), float)

    def put(img, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < 48 and 0 <= y < 48:
            img[y, x, :3] = c
            img[y, x, 3] = 255

    # baked greens like vanilla's heather (its stem tile is empty; every pixel is in the petal tile, mean about 82,69,67)
    greys = [hexc(c) for c in (("#24381c", "#2e4824", "#3c5a2c", "#4c6c36") if kind == "pink" else ("#2a4020", "#3a5a2c", "#4a6a34", "#5e7e44"))]
    stem = petal  # one tile: the stems are drawn into the petal tile
    nstems = 15 if kind == "pink" else 14
    tips = []
    for i in range(nstems):
        x0 = rng.uniform(3, 45)
        h = rng.uniform(16, 30) * (1 - 0.45 * abs(x0 - 24) / 24)        # a low mound, highest in the middle
        lean = (x0 - 24) / 24 * rng.uniform(2, 6) + rng.uniform(-1.5, 1.5)
        steps = int(h)
        for k in range(steps):
            u = k / max(1, steps - 1)
            x = x0 + lean * u * u
            y = 47 - k
            if kind == "pink":
                # needle leaves: short spreading dashes all along the stem, lighter toward the top
                put(stem, x, y, greys[1 if u < 0.5 else 2])
                if k % 2 == 0 and u > 0.05:
                    s = 1 if (k // 2 + i) % 2 else -1
                    put(stem, x + s, y - (0 if u < 0.6 else 1), greys[2 if u < 0.6 else 3])
                    if rng.random() < 0.35:
                        put(stem, x + 2 * s, y - 1, greys[3])
            else:
                # braided cord: a 2 px stem of overlapping scale leaves, alternating light and dark pixels
                put(stem, x, y, greys[3 if (k + i) % 2 else 1])
                if (k + i) % 3 == 0 and u > 0.1:     # the scale leaves stick out a pixel, alternating sides
                    put(stem, x + (1 if (k // 3) % 2 else -1), y, greys[2])
        tips.append((x0 + lean, 47 - steps, x0, h))
    # flowers at the tips
    for (tx, ty, x0, h) in tips:
        if kind == "pink":
            if rng.random() < 0.15:
                continue
            # a cluster of 2-4 rosy urn bells hanging on short red pedicels just below and around the tip
            for b in range(rng.integers(2, 5)):
                bx = tx + rng.uniform(-2.5, 2.5)
                by = ty + rng.uniform(-1, 2)
                put(petal, bx, by - 1, hexc("#8a4060"))                 # pedicel
                cols = [hexc("#b04a74"), hexc("#c86890"), hexc("#dc8eac")]
                put(petal, bx, by, cols[0]); put(petal, bx + 1, by, cols[1])
                put(petal, bx, by + 1, cols[1]); put(petal, bx + 1, by + 1, cols[2] if rng.random() < 0.6 else cols[1])
        else:
            if rng.random() < 0.2:
                continue
            # one or two single nodding white bells on red stalks curving out from the stem near the tip
            for b in range(rng.integers(1, 3)):
                s = 1 if rng.random() < 0.5 else -1
                bx, by = tx + s * rng.uniform(1.5, 3), ty + rng.uniform(1, 4)
                put(petal, tx + s, by - 2, hexc("#86382e")); put(petal, bx, by - 1, hexc("#86382e"))   # red stalk
                put(petal, bx, by, hexc("#a2463a"))                                                     # red sepals
                put(petal, bx, by + 1, hexc("#e8e4d4")); put(petal, bx + 1, by + 1, hexc("#f6f3ea"))
                put(petal, bx, by + 2, hexc("#d4d0c0")); put(petal, bx + 1, by + 2, hexc("#ecead8"))
    # per-pixel value jitter on the stems, like vanilla's (no flat runs)
    m = petal[..., 3] > 0
    petal[..., :3][m] = np.clip(petal[..., :3][m] * rng.uniform(0.93, 1.07, (m.sum(), 1)), 0, 255)
    return petal, None


def heather_block():
    return {
        "code": "heather",
        "class": "BlockPlant",
        "behaviors": [{"name": "DropNotSnowCovered"}],
        "variantgroups": [{"code": "type", "states": ["pink", "white"]}],
        "attributes": {"butterflyFeed": True, "beeFeed": True, "reinforcable": True, "sitHeight": 0.4375, "overrideRandomDrawOffset": 3,
                       "drawnHeight": 28, "allowOverlays": False},
        "creativeinventory": {"general": ["*"], "flora": ["*"]},
        "renderpass": "OpaqueNoCull",
        "drawtype": "JSON",
        "shape": {"base": "game:block/plant/flower/1patch-3faces-24x24"},
        "lod2shape": {"base": "game:block/plant/flower/1patch-cross-24x24"},
        "textures": {
            "north1": {"base": "block/plant/heather/{type}-petal1"}, "south1": {"base": "block/plant/heather/{type}-petal2"},
            "northTinted1": {"base": "game:block/transparent"}, "southTinted1": {"base": "game:block/transparent"},
        },
        "randomDrawOffset": True,
        "randomizeRotations": True,
        "randomizeAxes": "xz",
        "vertexFlags": {"windMode": "NormalWind", "windData": 1},
        "blockmaterial": "Plant",
        "sideopaque": {"all": False},
        "sidesolid": {"all": False},
        "replaceable": 3000,
        "lightAbsorption": 0,
        "resistance": 0.5,
        "collisionbox": None,
        "selectionbox": {"x1": 0.0625, "y1": 0, "z1": 0.125, "x2": 0.875, "y2": 0.3125, "z2": 0.9375},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant"},
        "rainPermeable": True,
        "materialDensity": 200,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 5},
        "frostable": True,
    }


def write_json(path, d, comment):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("// " + comment + "\n" + json.dumps(d, indent="\t") + "\n")


def main():
    for kind, seeds in (("pink", (101, 102)), ("white", (201, 202))):
        for k, s in enumerate(seeds, 1):
            p, st = heather_tiles(kind, s)
            save(p, os.path.join(TEX, "heather", f"{kind}-petal{k}.png"))
    write_json(os.path.join(BT, "heather.json"), heather_block(),
               "Pink and white mountain-heather (Phyllodoce, Cassiope; make_cholla_heather.py) on vanilla heather's shape: replaces vanilla's European heather stand-in")
    print("done")


if __name__ == "__main__":
    main()
