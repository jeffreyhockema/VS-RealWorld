"""Wet sand for the intertidal beach (realworld:wetsand-*, docs/FORMAT.md "Surface"): vanilla's sand texture, pixel for
pixel, darker and a little greyer, as sand looks where the tide has just gone out.

    tools/.venv/Scripts/python.exe tools/assets/make_wetsand.py            # writes assets/realworld/textures/block/stone/wetsand/
    tools/.venv/Scripts/python.exe tools/assets/make_wetsand.py --sheet OUT.png   # also a dry / wet comparison sheet

Only the rocks whose sand the mod puts on beaches (SurfacePass.SandCode): limestone.
"""
import argparse
import colorsys
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texlib import vanilla, save  # noqa: E402

ROCKS = ["limestone"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "realworld", "textures", "block",
                   "stone", "wetsand")
# Oregon's wet beach in Sentinel-2 (the 2021 WorldCover composite, 44-45 N: WorldCover water on DEM land 1 to 2.5 m
# high within 150 m of the sea, against bare sand 3 to 12 m high): 0.68 of the dry sand's brightness, and less red
# (red : green : blue 1.22 : 1.23 : 1 against 1.37 : 1.25 : 1), so a little less saturated. The
# hue stays vanilla's: part of that neutral cast is the water itself in the composite, and greener read as algae.
VALUE = 0.70
SATURATION = 1.3    # darkened sand reads olive; wet sand stays a warm tan
CONTRAST = 1.4      # absolute grain kept near vanilla's (value scaling alone halves it)
HUE_SHIFT = -0.018   # a touch toward orange: wet sand is warmer than the dry sand it darkens


def wet(a):
    rgb = a[..., :3] / 255.0
    out = np.empty_like(rgb)
    for idx in np.ndindex(rgb.shape[:2]):
        h, s, v = colorsys.rgb_to_hsv(*rgb[idx])
        out[idx] = colorsys.hsv_to_rgb((h + HUE_SHIFT) % 1.0, min(1.0, s * SATURATION), v * VALUE)
    res = a.copy()
    o = out * 255.0
    mu = o.reshape(-1, 3).mean(0)
    res[..., :3] = np.clip(mu + (o - mu) * CONTRAST, 0, 255)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet")
    args = ap.parse_args()
    tiles = []
    for rock in ROCKS:
        dry = vanilla(f"block/stone/sand/{rock}")
        w = wet(dry)
        save(w, os.path.join(OUT, f"{rock}.png"))
        tiles.append((dry, w))
        print(f"wetsand {rock}: mean {dry[..., :3].mean(axis=(0, 1)).round(1)} -> {w[..., :3].mean(axis=(0, 1)).round(1)}")
    if args.sheet:
        rows = []
        for dry, w in tiles:
            row = np.concatenate([np.tile(dry, (3, 3, 1)), np.tile(w, (3, 3, 1))], axis=1)
            rows.append(row)
        img = np.concatenate(rows, axis=0)
        img = np.kron(img, np.ones((4, 4, 1)))
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(args.sheet)


if __name__ == "__main__":
    main()
