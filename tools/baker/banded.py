"""Connected components in row bands, for arrays too big to label whole (a state's sea at 10,800 samples per degree).

`keep_components` returns exactly what `_keep_labels(ndimage.label(mask), n, seeds)` returns (ndimage's default
4-connectivity): the samples of `mask` that lie in a component containing a seed. It labels one band of rows at a time,
joins the labels across band edges with a union-find (scipy's connected_components on the label graph), then labels
each band again and writes the kept samples. Memory is a few bands plus a few integers per component.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

BAND_ROWS = 2048


def _get(src, r0, r1):
    """Rows r0..r1 of a mask: an array (memmap too) or a function (r0, r1) -> bool array."""
    return np.asarray(src(r0, r1) if callable(src) else src[r0:r1], dtype=bool)


def keep_components(mask, seeds, out, H: int, W: int, band: int = BAND_ROWS, structure=None) -> None:
    """out[:] = mask samples whose 4-connected component of `mask` holds a sample of `seeds`.
    mask, seeds: (H, W) bool arrays or functions (r0, r1) -> bool rows; out: (H, W) bool array (not mask or seeds).
    structure: as ndimage.label's; None is 4-connectivity, np.ones((3, 3)) is 8-connectivity (then labels also join
    diagonally across band edges)."""
    band = max(1, int(band))
    eight = structure is not None
    if eight:
        assert np.asarray(structure).shape == (3, 3) and np.asarray(structure).all(), "only the full 3x3 structure"
    offsets = []
    off = 0
    prev_last = None
    seed_ids = []
    keys = []
    for r0 in range(0, H, band):
        r1 = min(H, r0 + band)
        lab, n = ndimage.label(_get(mask, r0, r1), structure=structure)
        sd = _get(seeds, r0, r1)
        ids = np.unique(lab[sd])
        seed_ids.append(ids[ids > 0].astype(np.int64) + off)
        first = lab[0].astype(np.int64)
        first[first > 0] += off
        if prev_last is not None:
            both = (prev_last > 0) & (first > 0)
            if both.any():
                keys.append(np.unique((prev_last[both] << 32) | first[both]))
            if eight:   # diagonal neighbours across the band edge
                for sh in (1, -1):
                    a, b = (prev_last[:-1], first[1:]) if sh == 1 else (prev_last[1:], first[:-1])
                    both = (a > 0) & (b > 0)
                    if both.any():
                        keys.append(np.unique((a[both] << 32) | b[both]))
        last = lab[-1].astype(np.int64)
        last[last > 0] += off
        prev_last = last
        offsets.append((off, n))
        off += n
        del lab, sd
    N = off
    if keys:
        k = np.unique(np.concatenate(keys))
        a, b = (k >> 32).astype(np.int64), (k & 0xFFFFFFFF).astype(np.int64)
        g = coo_matrix((np.ones(len(a), dtype=np.int8), (a, b)), shape=(N + 1, N + 1))
        _, comp = connected_components(g, directed=False)
    else:
        comp = np.arange(N + 1)
    seed_all = np.concatenate(seed_ids) if seed_ids else np.zeros(0, dtype=np.int64)
    lut = np.isin(comp, np.unique(comp[seed_all])) if len(seed_all) else np.zeros(N + 1, dtype=bool)
    lut[0] = False
    for (off, n), r0 in zip(offsets, range(0, H, band)):
        r1 = min(H, r0 + band)
        lab, _ = ndimage.label(_get(mask, r0, r1), structure=structure)
        local = np.zeros(n + 1, dtype=bool)
        local[1:] = lut[off + 1:off + n + 1]
        out[r0:r1] = local[lab]
        del lab
