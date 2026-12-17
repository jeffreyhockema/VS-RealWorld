"""Measure plumage colours from a reference photo.

Give a box in FRACTIONS of the image (x0 y0 x1 y1, 0..1, origin top-left) around one body region
(e.g. the breast); prints the median colour and the dominant colours (k-means) as hex, most common first.
Optional --crop writes the crop to tools/refs/out/ so you can check you boxed the right region.

Usage: python -I tools/refs/palette.py <image> <x0> <y0> <x1> <y1> [--k 4] [--crop name]
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image


def kmeans(px, k, iters=12):
    rng = np.random.default_rng(1)
    c = px[rng.choice(len(px), size=min(k, len(px)), replace=False)].astype(float)
    for _ in range(iters):
        d = ((px[:, None, :] - c[None, :, :]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(len(c)):
            m = px[lab == j]
            if len(m):
                c[j] = m.mean(0)
    counts = np.bincount(lab, minlength=len(c))
    order = counts.argsort()[::-1]
    return [(c[j], counts[j] / len(px)) for j in order]


def hx(c):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("box", type=float, nargs=4)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--crop")
    a = ap.parse_args()
    im = Image.open(a.image).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = a.box
    cr = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    if a.crop:
        out = os.path.join(os.path.dirname(__file__), "out", a.crop + ".png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        cr.save(out)
        print("crop:", out)
    small = cr.copy()
    small.thumbnail((96, 96))
    px = np.asarray(small).reshape(-1, 3).astype(float)
    print("median", hx(np.median(px, 0)))
    for c, f in kmeans(px, a.k):
        print(f"  {hx(c)}  {f * 100:4.0f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
