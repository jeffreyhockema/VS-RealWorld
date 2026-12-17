"""Test that fire._burn_year (banded) equals the whole-clip version it replaced.   python tools/baker/test_fire_bands.py"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fire


class DS:
    def __init__(self, arr):
        self.arr, self.height, self.width = arr, arr.shape[0], arr.shape[1]

    def read(self, n, window):
        return self.arr[window.row_off:window.row_off + window.height, window.col_off:window.col_off + window.width]


def old(ds, shape, r0, c0, lut, hi, mo, y):
    from rasterio.windows import Window
    a = np.zeros(shape, dtype=np.int32)
    rs, cs = max(r0, 0), max(c0, 0)
    re, ce = min(r0 + shape[0], ds.height), min(c0 + shape[1], ds.width)
    if re > rs and ce > cs:
        a[rs - r0:re - r0, cs - c0:ce - c0] = ds.read(1, window=Window(cs, rs, ce - cs, re - rs))
    sev = lut[np.clip(a, 0, 4095)]
    sev[a < 0] = 0
    hi[sev == 3] = y
    mo[sev == 2] = y
    return int((sev == 3).sum()), int((sev == 2).sum())


rng = np.random.default_rng(3)
n = 0
for t in range(300):
    shape = (int(rng.integers(1, 40)), int(rng.integers(1, 40)))
    ds = DS(rng.integers(-2, 4200, size=(int(rng.integers(1, 60)), int(rng.integers(1, 60)))).astype(np.int32))
    r0, c0 = int(rng.integers(-30, 40)), int(rng.integers(-30, 40))
    lut = rng.integers(0, 4, size=4096).astype(np.uint8)
    hi0 = rng.integers(0, 3, size=shape).astype(np.uint16); mo0 = rng.integers(0, 3, size=shape).astype(np.uint16)
    h1, m1, h2, m2 = hi0.copy(), mo0.copy(), hi0.copy(), mo0.copy()
    c1 = old(ds, shape, r0, c0, lut, h1, m1, 2001)
    for band in (1, 3, 7, 4096):
        h2[:], m2[:] = hi0, mo0
        c2 = fire._burn_year(ds, shape, r0, c0, lut, h2, m2, 2001, band)
        assert c1 == c2 and np.array_equal(h1, h2) and np.array_equal(m1, m2), (t, band)
        n += 1
print(n, "banded burn-year comparisons identical")

# --- MTBS 1984-1998 mosaics: class LUT and the prescribed-fire drop
lut = fire.mtbs_lut()
assert [int(lut[k]) for k in range(7)] == [0, 0, 0, 2, 3, 0, 0], lut[:7]          # only moderate (3) and high (4) burn
arr = np.array([[0, 1, 2, 3, 4, 5, 6, 4]], dtype=np.uint8)
h, m = np.zeros((1, 8), np.uint16), np.zeros((1, 8), np.uint16)
assert fire._burn_year(DS(arr), (1, 8), 0, 0, lut, h, m, 1987) == (2, 1)
assert h.tolist() == [[0, 0, 0, 0, 1987, 0, 0, 1987]] and m.tolist() == [[0, 0, 0, 1987, 0, 0, 0, 0]]
# drop(): samples inside the mask are left out, in bands too
h[:], m[:] = 0, 0
drop = lambda b0, b1: np.array([[False, False, False, True, True, False, False, False]])[b0:b1]
assert fire._burn_year(DS(arr), (1, 8), 0, 0, lut, h, m, 1987, drop=drop) == (1, 0)
assert h.tolist() == [[0, 0, 0, 0, 0, 0, 0, 1987]] and not m.any()
# prescribed perimeter: dropped where no other perimeter covers it
from affine import Affine
from shapely.geometry import box
bt = Affine(30, 0, 0, 0, -30, 0)                   # 10 x 10 samples, 30 m
presc = [box(0, -300, 150, 0)]                       # columns 0-4
other = [box(60, -300, 90, 0)]                       # column 2 (a wildfire on top of the prescribed one)
d = fire._prescribed_drop(presc, other, bt, 10)
full = d(0, 10)
assert full.shape == (10, 10) and full[:, [0, 1, 3, 4]].all() and not full[:, 2].any() and not full[:, 5:].any()
assert np.array_equal(np.vstack([d(0, 4), d(4, 10)]), full)             # banded the same
assert fire._prescribed_drop([], other, bt, 10) is None
assert fire._same_projection(*[__import__("rasterio").crs.CRS.from_string(s) for s in ("ESRI:102039", "EPSG:5070")])
print("MTBS lut / prescribed drop / projection checks ok")
