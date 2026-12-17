"""Climate: PRISM 1991-2020 normals -> per-cell climate files (.rwk, docs/FORMAT.md "Climate").

    python tools/baker/climate.py show 44.56 -123.26     # the baked values at a point (reads the .rwk files)

bake.py calls bake_cells(). Each 1 degree cell gets 120 x 120 samples (30 arc-seconds, PRISM's 800 m spacing) of
physical values: annual mean temperature, the coldest and warmest month's mean, annual and summer precipitation, the
mean day-night range, and the elevation the temperatures refer to. The mod turns them into vanilla's climate units
(src/Climate/ClimateMap.cs). The header also carries the course of the year fitted over the bake's area (`seasons`):
the shape of the monthly temperatures between the coldest and warmest month, and of the day-night range.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import source_prism  # noqa: E402
from grid import SPD, cell_name, cells_in_bounds  # noqa: E402

SPD_K = 120                 # samples per degree: 30 arc-seconds, about 0.9 km north-south
BLOCK = SPD // SPD_K        # 90 elevation samples (10 m) per climate sample, each way
MAGIC = b"RWK1"
NODATA = -32768
VERSION = "1.1"             # 1.1: dtr layer, seasons in the header
# name, scale, units, meaning
LAYERS = [
    ("tmean", 0.01, "degC", "annual mean temperature (PRISM 800 m), at the elevation zref"),
    ("tcold", 0.01, "degC", "mean temperature of the coldest month (PRISM 4 km monthly anomaly on the 800 m annual mean), at zref"),
    ("twarm", 0.01, "degC", "mean temperature of the warmest month (as tcold), at zref"),
    ("ppt", 1.0, "mm", "annual precipitation (PRISM 800 m)"),
    ("pjja", 1.0, "mm", "June-August precipitation (annual ppt times the 4 km monthly June-August share)"),
    ("dtr", 0.01, "degC", "mean daily range, tmax - tmin, averaged over the 12 months (PRISM 4 km monthly)"),
    ("zref", 1.0, "m", "mean ground elevation over the sample (the cells' elev layer, sea as 0): where tmean, tcold and twarm apply"),
]


# ------------------------------------------------------------------ sampling

def _centres(lat0: int, lon0: int, rows: int, cols: int):
    """Sample-centre latitudes (rows, north first) and longitudes (cols, west first) of a block of cells whose north-west
    cell has south-west corner (lat0, lon0)."""
    lats = lat0 + 1 - (np.arange(rows) + 0.5) / SPD_K
    lons = lon0 + (np.arange(cols) + 0.5) / SPD_K
    return lats, lons


def _zref(out_dir: Path, lat0: int, lon0: int, log=print) -> np.ndarray:
    """Mean ground elevation (m, sea and no data as 0) over each climate sample of a cell, from its .rwc."""
    import rwc
    p = out_dir / f"{cell_name(lat0, lon0)}.rwc"
    if not p.exists():
        log(f"  {p.name} not found: the temperatures of this cell are taken as at sea level")
        return np.zeros((SPD_K, SPD_K))
    with rwc.Cell(p) as c:
        raw = c.read_all_raw("elev")
        lay = next(l for l in c.header["layers"] if l["name"] == "elev")
        e = raw.astype(np.float32) * lay.get("scale", 0.25) + lay.get("offset", 0)
        e[raw == lay.get("nodata", NODATA)] = 0
        # over a lake or river the climate is the water surface's, not the floor's (Crater Lake's surveyed floor is
        # 594 m down: lakebed.py), so the step gives the same result before or after the lake beds are burnt in
        if "wsurf" in c.layers:
            wraw = c.read_all_raw("wsurf")
            wl = next(l for l in c.header["layers"] if l["name"] == "wsurf")
            w = wraw.astype(np.float32) * wl.get("scale", 0.25) + wl.get("offset", 0)
            on = wraw != wl.get("nodata", NODATA)
            e[on] = np.maximum(e[on], w[on])
            del wraw, w, on
    np.maximum(e, 0, out=e)
    return e.reshape(SPD_K, BLOCK, SPD_K, BLOCK).mean(axis=(1, 3))


def _fill_nearest(a: np.ndarray) -> np.ndarray:
    """NaNs (the sea, outside PRISM) take the value of the nearest sample that has one."""
    from scipy import ndimage
    bad = np.isnan(a)
    if not bad.any():
        return a
    if bad.all():
        raise SystemExit("climate: no PRISM data anywhere in the bake's area (PRISM covers the lower 48 only; the clip "
                         "covers Oregon's bounding box)")
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    return a[idx[0], idx[1]]


HALF_REF = 10.0             # degC: the half range the season shape's per-degree term is taken from
SEASON_HARMONICS = 3        # the shape of the year: harmonics 1-3 (smooth; finer ones only fit the monthly noise)
DTR_HARMONICS = 2


def _harmonics(monthly: np.ndarray, k_max: int) -> list[list[float]]:
    """[[k, a, b], ...]: a smooth curve f(x) = sum a cos(2 pi k x / 12) + b sin(2 pi k x / 12), x in months since 1
    January, whose averages over the 12 months are the given monthly values' first k_max harmonics (each harmonic is
    divided by the damping that averaging over a month gives it)."""
    mid = np.arange(12) + 0.5
    out = []
    for k in range(1, k_max + 1):
        damp = math.sin(math.pi * k / 12) / (math.pi * k / 12)
        a = 2 / 12 * float((monthly * np.cos(2 * np.pi * k * mid / 12)).sum()) / damp
        b = 2 / 12 * float((monthly * np.sin(2 * np.pi * k * mid / 12)).sum()) / damp
        out.append([k, round(a, 6), round(b, 6)])
    return out


def seasons(tm: np.ndarray, tn: np.ndarray, tx: np.ndarray, inside: np.ndarray, log=print) -> dict:
    """The course of the year over the bake's area, from the 4 km monthly normals at the samples inside the bake's cells
    (12 x rows x cols each; NaN off the data).

    Temperature: a month's mean is tmean + h (S(m) + (h - HALF_REF) S'(m)), h half the warmest-to-coldest range, with S and
    S' fitted over every sample (least squares per month). Over Oregon that puts the coldest point near 1 January and the
    warmest in early August on the coast, late July inland; it fits PRISM's monthly normals to 0.5 C (RMSE), against 1.8 C
    for vanilla's symmetric curve (coldest mid-January, warmest mid-July). Day-night range: the median ratio of each
    month's range to the place's yearly mean (about 0.6 in December to 1.4 in August over Oregon)."""
    ok = inside & ~np.isnan(tm).any(axis=0) & ~np.isnan(tn).any(axis=0) & ~np.isnan(tx).any(axis=0)
    t = tm[:, ok]
    if t.shape[1] < 10:
        return {}
    mean = t.mean(axis=0)
    half = (t.max(axis=0) - t.min(axis=0)) / 2
    keep = half > 0.5
    t, mean, half = t[:, keep], mean[keep], half[keep]
    S = (t - mean) / half
    X = np.stack([np.ones_like(half), half - HALF_REF]).T
    coef = np.array([np.linalg.lstsq(X, S[m], rcond=None)[0] for m in range(12)])       # 12 x 2
    base, per = _harmonics(coef[:, 0], SEASON_HARMONICS), _harmonics(coef[:, 1], SEASON_HARMONICS)

    def curve(h, x):
        return sum(a * np.cos(2 * np.pi * k * x / 12) + b * np.sin(2 * np.pi * k * x / 12) for k, a, b in h)
    xs = np.arange(12)[:, None] + (np.arange(30)[None] + 0.5) / 30
    f0, f1 = curve(base, xs).mean(axis=1), curve(per, xs).mean(axis=1)
    err = mean[None] + half[None] * (f0[:, None] + f1[:, None] * (half - HALF_REF)[None]) - t
    rmse = float(np.sqrt((err ** 2).mean()))
    dtr = (tx - tn)[:, ok][:, keep]
    rel = np.median(dtr / dtr.mean(axis=0), axis=1)
    dtr_h = _harmonics(rel - rel.mean(), DTR_HARMONICS)
    xx = np.linspace(0, 12, 1201)
    c = curve(base, xx)
    log(f"  seasons: coldest at month {xx[c.argmin()]:.2f}, warmest at {xx[c.argmax()]:.2f} (h = {HALF_REF:g} C), "
        f"fit {rmse:.2f} C RMSE over {t.shape[1]} samples; day-night range x{rel.min():.2f}..x{rel.max():.2f}")
    return {"halfRefC": HALF_REF, "temperature": base, "temperaturePerHalfC": per, "fitRmseC": round(rmse, 3),
            "dayRange": dtr_h,
            "meaning": "month x since 1 January (0-12): T = tmean + h (f(x) + (h - halfRefC) g(x)), h = (twarm - tcold) / 2, "
                       "f and g sums of [k, a, b]: a cos(2 pi k x / 12) + b sin(2 pi k x / 12); day-night range = "
                       "dtr (1 + d(x)), d from dayRange"}


def compute(bounds, cache_dir: Path, out_dir: Path, log=print):
    """All layers over the block of cells the bounds touch: {name: (rows, cols) float array}, the cell list, and the
    block's north-west cell origin."""
    clips = source_prism.prepare(cache_dir, log=log)
    cells = cells_in_bounds(*bounds)
    lat_s = min(c[0] for c in cells)
    lat_n = max(c[0] for c in cells) + 1
    lon_w = min(c[1] for c in cells)
    lon_e = max(c[1] for c in cells) + 1
    rows, cols = (lat_n - lat_s) * SPD_K, (lon_e - lon_w) * SPD_K
    lats, lons = _centres(lat_n - 1, lon_w, rows, cols)
    LAT, LON = np.meshgrid(lats, lons, indexing="ij")

    def g(var, res, period=""):
        return source_prism.Grid(clips[(var, res, period)]).sample(LAT, LON)

    tmean = g("tmean", "800m")
    ppt = g("ppt", "800m")
    tm = np.stack([g("tmean", "4km", m) for m in source_prism.MONTHS])
    pm = np.stack([g("ppt", "4km", m) for m in source_prism.MONTHS])
    tn = np.stack([g("tmin", "4km", m) for m in source_prism.MONTHS])
    tx = np.stack([g("tmax", "4km", m) for m in source_prism.MONTHS])
    with np.errstate(invalid="ignore", divide="ignore"):
        t4 = tm.mean(axis=0)
        tcold = tmean + (tm.min(axis=0) - t4)
        twarm = tmean + (tm.max(axis=0) - t4)
        share = pm[5:8].sum(axis=0) / pm.sum(axis=0)
        dtr = (tx - tn).mean(axis=0)
    pjja = ppt * share
    inside = np.zeros((rows, cols), bool)
    for lat0, lon0 in cells:
        r0 = (lat_n - 1 - lat0) * SPD_K
        c0 = (lon0 - lon_w) * SPD_K
        inside[r0:r0 + SPD_K, c0:c0 + SPD_K] = True
    year = seasons(tm, tn, tx, inside, log=log)
    out = {"tmean": tmean, "tcold": tcold, "twarm": twarm, "ppt": ppt, "pjja": pjja, "dtr": dtr}
    for k in out:
        out[k] = _fill_nearest(out[k])
    z = np.zeros((rows, cols))
    for lat0, lon0 in cells:
        r0 = (lat_n - 1 - lat0) * SPD_K
        c0 = (lon0 - lon_w) * SPD_K
        z[r0:r0 + SPD_K, c0:c0 + SPD_K] = _zref(out_dir, lat0, lon0, log=log)
    out["zref"] = z
    return out, cells, (lat_n - 1, lon_w), year


# ------------------------------------------------------------------ the .rwk file

def write_rwk(path: Path, header: dict, layers: dict[str, np.ndarray], level: int = 9) -> int:
    """One cell's layers (each SPD_K x SPD_K int16, in header order). Layout in docs/FORMAT.md. Returns the size."""
    hdr = json.dumps(header, separators=(",", ":")).encode("utf-8")
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        for lay in header["layers"]:
            b = zlib.compress(np.ascontiguousarray(layers[lay["name"]], dtype="<i2").tobytes(), level)
            f.write(struct.pack("<I", len(b)))
            f.write(b)
    tmp.replace(path)
    return path.stat().st_size


def read_rwk(path: Path):
    """(header, {name: (SPD_K, SPD_K) float array of real values, NaN for no data})."""
    data = Path(path).read_bytes()
    if data[:4] != MAGIC:
        raise ValueError(f"{path}: not an RWK1 file")
    (hl,) = struct.unpack_from("<I", data, 4)
    header = json.loads(data[8:8 + hl].decode("utf-8"))
    pos = 8 + hl
    n = header["samplesPerDegree"]
    out = {}
    for lay in header["layers"]:
        (ln,) = struct.unpack_from("<I", data, pos)
        raw = np.frombuffer(zlib.decompress(data[pos + 4:pos + 4 + ln]), dtype="<i2").reshape(n, n)
        pos += 4 + ln
        v = raw.astype(np.float64) * lay["scale"] + lay.get("offset", 0)
        v[raw == lay["nodata"]] = np.nan
        out[lay["name"]] = v
    return header, out


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ the bake step

def bake_cells(bounds, cache_dir: Path, out_dir: Path, baked: str, log=print, replace=None, baker_version="0.3.0", only=None,
               lock_wait: float = 900):
    """Write one .rwk per 1 degree cell the bounds touch (staged as .rwk.new, then swapped in with
    `replace(src, dst, wait)` if given). Returns the coverage.json entry."""
    vals, cells, (lat_nw, lon_nw), year = compute(bounds, cache_dir, out_dir, log=log)
    cite = source_prism.citation(cache_dir)
    sources = [f"{source_prism.DATASET}: {cite}"]
    entries = []
    for lat0, lon0 in cells:
        name = cell_name(lat0, lon0)
        if only is not None and name not in only:
            continue   # no elevation cell here (outside the coverage): no climate file either
        r0 = (lat_nw - lat0) * SPD_K
        c0 = (lon0 - lon_nw) * SPD_K
        layers, meta = {}, []
        for lname, scale, units, meaning in LAYERS:
            v = vals[lname][r0:r0 + SPD_K, c0:c0 + SPD_K]
            q = np.round(v / scale)
            q = np.where(np.isnan(q), NODATA, np.clip(q, -32767, 32767)).astype(np.int16)
            layers[lname] = q
            meta.append({"name": lname, "type": "int16", "scale": scale, "offset": 0, "nodata": NODATA,
                         "units": units, "meaning": meaning})
        header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": SPD_K, "layers": meta,
                  "sources": sources, "citation": cite, "baked": baked, "bakerVersion": baker_version,
                  "climateVersion": VERSION}
        if year:
            header["seasons"] = year
        new = out_dir / f"{name}.rwk.new"
        size = write_rwk(new, header, layers)
        _, back = read_rwk(new)
        for lname, scale, *_ in LAYERS:
            if not np.array_equal(np.round(back[lname] / scale).astype(np.int16), layers[lname]):
                raise SystemExit(f"{name}.rwk: {lname} differs after re-read")
        t, p = back["tmean"], back["ppt"]
        log(f"  wrote {name}.rwk: {size / 1e3:.0f} kB; tmean {t.min():.1f}..{t.max():.1f} C, "
            f"ppt {p.min():.0f}..{p.max():.0f} mm")
        entries.append({"name": name, "bytes": size, "sha256": sha256_file(new)})
        if replace:
            replace(new, out_dir / f"{name}.rwk", lock_wait)
    entry = {"cells": entries, "samplesPerDegree": SPD_K, "source": source_prism.DATASET, "citation": cite,
             "climateVersion": VERSION}
    if year:
        entry["seasons"] = year
    return entry


# ------------------------------------------------------------------ a look at the result

def show(lat: float, lon: float, out_dir: Path) -> None:
    import math
    lat0, lon0 = math.floor(lat), math.floor(lon)
    h, v = read_rwk(out_dir / f"{cell_name(lat0, lon0)}.rwk")
    i = min(int((lat0 + 1 - lat) * SPD_K), SPD_K - 1)
    j = min(int((lon - lon0) * SPD_K), SPD_K - 1)
    print(f"{lat:.5f}, {lon:.5f} (sample {i},{j} of {cell_name(lat0, lon0)}):")
    for name, *_ in LAYERS:
        print(f"  {name:6s} {v[name][i, j]:8.2f}")
    t = v["tmean"][i, j] + 0.0065 * v["zref"][i, j]
    print(f"  at sea level: {t:.2f} C mean, half range {(v['twarm'][i, j] - v['tcold'][i, j]) / 2:.2f} C")
    print(f"  {h['citation']}")


if __name__ == "__main__":
    import argparse
    import os
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show")
    s.add_argument("lat", type=float)
    s.add_argument("lon", type=float)
    s.add_argument("--out", type=Path, default=Path(os.environ.get("APPDATA", str(Path.home())))
                   / "VintagestoryData" / "ModData" / "realworld" / "cells")
    a = ap.parse_args()
    if a.cmd == "show":
        show(a.lat, a.lon, a.out)
