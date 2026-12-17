"""Test of banded.keep_components against ndimage.label + _keep_labels on many random masks.

    python tools/baker/test_banded.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import banded  # noqa: E402


def keep_labels(lab, n, seeds):
    keep = np.unique(lab[seeds])
    lut = np.zeros(n + 1, dtype=bool)
    lut[keep[keep > 0]] = True
    return lut[lab]


def snake(H, W, rng):
    """A mask with long snaking components (vertical runs joined alternately at top and bottom)."""
    m = np.zeros((H, W), bool)
    for c in range(0, W, 2):
        m[:, c] = True
        if c + 1 < W:
            m[(H - 1 if (c // 2) % 2 == 0 else 0), c + 1] = True
    m &= rng.random((H, W)) < 0.97
    return m


def main():
    rng = np.random.default_rng(12345)
    n = 0
    for H, W in [(1, 1), (1, 9), (7, 1), (13, 11), (40, 33), (97, 64), (200, 150)]:
        for dens in (0.1, 0.4, 0.55, 0.6, 0.75, 0.95, 1.0):
            for kind in ("rand", "snake", "west", "oneside"):
                if kind == "snake":
                    mask = snake(H, W, rng)
                else:
                    mask = rng.random((H, W)) < dens
                if kind == "west":
                    seeds = np.zeros((H, W), bool)
                    seeds[:, 0] = True
                elif kind == "oneside":
                    seeds = np.zeros((H, W), bool)
                    seeds[H - 1:, :] = rng.random((1, W)) < 0.2     # seeds only on the last row
                else:
                    seeds = rng.random((H, W)) < 0.02
                for structure in (None, np.ones((3, 3))):
                    lab, k = ndimage.label(mask, structure=structure)
                    want = keep_labels(lab, k, seeds & mask if kind == "west" else seeds)
                    for band in (1, 2, 3, 5, 8, 50, H, H + 5):
                        got = np.zeros((H, W), bool)
                        banded.keep_components(mask, seeds, got, H, W, band, structure)
                        assert np.array_equal(got, want), (H, W, dens, kind, band, structure)
                        # as functions, as in the bake
                        got2 = np.ones((H, W), bool)
                        banded.keep_components(lambda a, b: mask[a:b], lambda a, b: seeds[a:b], got2, H, W, band,
                                               structure)
                        assert np.array_equal(got2, want), (H, W, dens, kind, band, "fn")
                        n += 2
    print(f"{n} banded-component comparisons identical to ndimage.label (4- and 8-connectivity)")


if __name__ == "__main__":
    main()
