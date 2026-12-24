"""Real World baker v0: USGS 3DEP 1/3" elevation -> .rwc data cells.

    python tools/baker/bake.py --center 44.38139 -123.59639 --radius-km 40

See README.md for the steps.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import math
import os
import pickle
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import banded  # noqa: E402
import rwc  # noqa: E402
import source_3dep  # noqa: E402
from coverage_area import EARTH_RADIUS_M, CircleCoverage, Coverage  # noqa: E402
from grid import (NODATA, SCALE, SPD, TILE, TILES_PER_SIDE, cell_name,  # noqa: E402
                  cell_origin, cells_in_bounds, col_lon, lat_to_I, lon_to_J, row_lat)

BAKER_VERSION = "0.8.0"
SAMPLE_M = math.pi / 180 * EARTH_RADIUS_M / SPD   # north-south sample spacing, ~10.29 m
SHELF_MAX = 80.0
# The open sea beyond the coverage: the mod makes it this deep (coverage.json "openSeaDepthM"; decided 2026-12-05:
# the region edge continues as deep ocean), and the edge ramp brings land down and the sea floor up or down to it.
OPEN_SEA_DEPTH = 80.0
EDGE_FLOOR = -OPEN_SEA_DEPTH
SEA_SURFACE = 1.0      # m NAVD88: the mod's sea surface (FORMAT.md "Sea level"); water.SEA_SURFACE
# 3DEP's lidar over the surf zone and bay mouths is water surface (hydro-flattened, about 0 to 2 m), not ground.
# Samples that low, joined to the open sea and within this reach of it, take the bathymetry where it is clearly lower.
STRIP_MAX = 2.0
STRIP_REACH_M = 1500.0
SHORE_MIN_DEPTH = 0.5  # m below the sea surface at the shoreline; the floor then falls at least 1 m per 100 m
SHORE_CLAMP_M = 100.0  # ... for this far from the shore (so the sea is at least 1.5 m deep beyond it)
MARGIN_M = 1000.0   # extra source data read around the coverage box

_T0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - _T0:7.1f}s] {msg}", flush=True)


def default_out_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "VintagestoryData" / "ModData" / "realworld" / "cells"


# ----------------------------------------------------------------- the mosaic

class Mosaic:
    """A float32 elevation array on the global grid: global rows I0..I0+H-1,
    columns J0..J0+W-1. NaN = no data."""

    def __init__(self, I0, J0, H, W, allocate=True):
        self.I0, self.J0, self.H, self.W = I0, J0, H, W
        # allocate=False: the caller sets `e` itself (a memmap, or a view of another mosaic's), so a whole state's
        # grid is never held in memory
        self.e = np.full((H, W), np.nan, dtype=np.float32) if allocate else None

    def lats(self):
        return row_lat(np.arange(self.I0, self.I0 + self.H, dtype=np.float64))

    def lons(self):
        return col_lon(np.arange(self.J0, self.J0 + self.W, dtype=np.float64))


# A bake larger than this many samples keeps its big arrays on disk (--work) and runs its coastal steps (ocean, sea
# floor, surf strip) only on the mosaic's west part, up to the Coastal Relief Model's east edge.
BIG_SAMPLES = int(os.environ.get("REALWORLD_BAKER_BIG_SAMPLES", 1_500_000_000))   # the variable is for tests
COMPAT = os.environ.get("REALWORLD_BAKER_COMPAT") == "1"   # see water.COMPAT


class Work:
    """Where the bake's big arrays live: in memory for a small bake, or in files under --work (numpy memmaps) for a
    large one, so a whole state (billions of samples, about 18 GB per float32 layer) fits in tens of GB of memory.
    The raster steps work on blocks of rows or tiles, so they never need a whole layer in memory at once."""

    def __init__(self, folder: Path | None):
        self.folder = folder
        self.paths = []
        if folder is not None:
            folder.mkdir(parents=True, exist_ok=True)

    def array(self, name, shape, dtype, fill=None):
        if self.folder is None:
            a = np.zeros(shape, dtype=dtype)
        else:
            path = self.folder / f"{name}.dat"
            if path.exists():
                path.unlink()
            a = np.memmap(path, dtype=dtype, mode="w+", shape=shape)
            self.paths.append(path)
        if fill is not None and not (isinstance(fill, (int, float)) and fill == 0 and not math.isnan(fill)):
            for r0, r1 in bands(shape[0], 2048):
                a[r0:r1] = fill
        return a

    def open(self, name, shape, dtype):
        """An array a stopped bake left in --work (see the after-sea checkpoint), opened as it is."""
        path = self.folder / f"{name}.dat"
        a = np.memmap(path, dtype=dtype, mode="r+", shape=shape)
        self.paths.append(path)
        return a

    @staticmethod
    def close(*arrays):
        """Closes the arrays' maps (on Windows a mapped file cannot be deleted)."""
        for a in arrays:
            mm = getattr(a, "_mmap", None)
            if mm is not None:
                try:
                    mm.close()
                except (BufferError, ValueError):
                    pass

    def cleanup(self, *arrays):
        self.close(*arrays)
        for p in self.paths:
            try:
                p.unlink()
            except OSError:
                pass


def bands(n: int, step: int):
    for r0 in range(0, n, step):
        yield r0, min(n, r0 + step)


def blocks(H: int, W: int, step: int):
    for r0 in range(0, H, step):
        for c0 in range(0, W, step):
            yield r0, min(H, r0 + step), c0, min(W, c0 + step)


def in_memory(a):
    """A RAM copy of a disk-backed array; the array itself otherwise."""
    return np.array(a) if isinstance(a, np.memmap) else a


def mosaic_for(bounds, margin_m, allocate=True) -> Mosaic:
    south, west, north, east = bounds
    mlat = math.degrees(margin_m / EARTH_RADIUS_M)
    mlon = mlat / math.cos(math.radians(max(abs(south), abs(north))))
    Ia, Ib = lat_to_I(north + mlat), lat_to_I(south - mlat)
    Ja, Jb = lon_to_J(west - mlon), lon_to_J(east + mlon)
    return Mosaic(Ia, Ja, Ib - Ia + 1, Jb - Ja + 1, allocate)


def load_source_cell(m: Mosaic, lat0: int, lon0: int, path: Path) -> str:
    """Copy the part of one 1x1 degree source tile that belongs to this cell
    (its core, without the overlap) into the mosaic. Returns the method used."""
    import rasterio
    from rasterio.windows import Window

    cI0, cJ0 = cell_origin(lat0, lon0)
    # Intersection of the cell's core with the mosaic, in global indices.
    Ia, Ib = max(cI0, m.I0), min(cI0 + SPD, m.I0 + m.H)
    Ja, Jb = max(cJ0, m.J0), min(cJ0 + SPD, m.J0 + m.W)
    if Ia >= Ib or Ja >= Jb:
        return "none"
    dst = m.e[Ia - m.I0:Ib - m.I0, Ja - m.J0:Jb - m.J0]
    with rasterio.open(path) as ds:
        t = ds.transform
        nod = ds.nodata
        # Source pixel (r, c) is an area pixel whose centre is
        # (t.c + (c + 0.5) * t.a, t.f + (r + 0.5) * t.e). Find the source
        # column/row whose centre is our sample centre.
        c_f = (col_lon(Ja) - t.c) / t.a - 0.5
        r_f = (row_lat(Ia) - t.f) / t.e - 0.5
        aligned = (abs(t.a * SPD - 1) < 1e-6 and abs(-t.e * SPD - 1) < 1e-6
                   and t.b == 0 and t.d == 0
                   and abs(c_f - round(c_f)) < 1e-3 and abs(r_f - round(r_f)) < 1e-3)
        if aligned:
            c0, r0 = int(round(c_f)), int(round(r_f))
            if c0 < 0 or r0 < 0 or c0 + (Jb - Ja) > ds.width or r0 + (Ib - Ia) > ds.height:
                raise ValueError(f"{path.name}: does not cover cell {cell_name(lat0, lon0)}")
            a = ds.read(1, window=Window(c0, r0, Jb - Ja, Ib - Ia), out_dtype="float32")
            method = f"exact copy (source offset col {c0}, row {r0})"
        else:
            # General case: bilinear warp onto our grid.
            from affine import Affine
            from rasterio.warp import Resampling, reproject
            a = np.full((Ib - Ia, Jb - Ja), np.nan, dtype=np.float32)
            dst_t = Affine(1 / SPD, 0, -180 + Ja / SPD, 0, -1 / SPD, 90 - Ia / SPD)
            reproject(rasterio.band(ds, 1), a, src_nodata=nod, dst_nodata=np.nan,
                      dst_transform=dst_t, dst_crs=ds.crs, resampling=Resampling.bilinear)
            method = "bilinear warp"
    if nod is not None:
        a[a == nod] = np.nan
    a[a < -1e5] = np.nan
    dst[...] = a
    return method


# ----------------------------------------------------------------- the steps

def _zeros(name, shape, dtype):
    return np.zeros(shape, dtype=dtype)


def classify_ocean(e: np.ndarray, out: np.ndarray | None = None, band: int = banded.BAND_ROWS):
    """Open sea = samples that are nodata or <= 0 m and 4-connected to such
    samples on the mosaic's west edge. Labels in bands of rows, so `e` and `out` may be memmaps (`out`: where the
    sea mask goes; a new array by default)."""
    H, W = e.shape
    ocean = np.zeros((H, W), dtype=bool) if out is None else out

    def cand(r0, r1):
        return ~(e[r0:r1] > 0)  # NaN or <= 0

    def west(r0, r1):
        s = np.zeros((r1 - r0, W), dtype=bool)
        s[:, 0] = cand(r0, r1)[:, 0]
        return s

    banded.keep_components(cand, west, ocean, H, W, band)
    inland_le0 = inland_nan = 0
    for r0, r1 in bands(H, band):
        oc = ocean[r0:r1]
        eb = np.asarray(e[r0:r1])
        nan = np.isnan(eb)
        inland_le0 += int(np.count_nonzero(~(eb > 0) & ~oc & ~nan))
        inland_nan += int(np.count_nonzero(nan & ~oc))
    return ocean, inland_le0, inland_nan


def _sampling(m: Mosaic, r0: int | None = None, r1: int | None = None):
    """(north-south, east-west) sample spacing in metres; east-west at the mid latitude of rows r0..r1 of the mosaic
    (all of it by default)."""
    r0 = 0 if r0 is None or COMPAT else r0
    r1 = m.H if r1 is None or COMPAT else r1
    lat_mid = math.radians(float(row_lat(m.I0 + (r0 + r1) / 2)))
    return SAMPLE_M, SAMPLE_M * math.cos(lat_mid)


def _keep_labels(lab, n, seeds):
    """Boolean array: samples whose label is one of the labels at `seeds` (a mask), label 0 excluded."""
    keep = np.unique(lab[seeds])
    lut = np.zeros(n + 1, dtype=bool)
    lut[keep[keep > 0]] = True
    return lut[lab]


def merge_surf_strip(m: Mosaic, ocean: np.ndarray, crm: np.ndarray, block: int = 4096, alloc=_zeros,
                     band: int = banded.BAND_ROWS) -> int:
    """Where 3DEP has the sea's surface instead of its floor: the hydro-flattened surf zone and bay mouths, a strip
    of samples at 0 to STRIP_MAX m between the shore and 3DEP's 0 m (no data) sea. Samples that low, joined to the
    open sea through such samples and within STRIP_REACH_M of it, take the bathymetry where it is below both them
    and the sea surface by more than 0.25 m (real beaches and low fields, where the two agree, keep 3DEP), and join
    the open sea (`ocean` is updated in place). `m.e`, `ocean` and `crm` may be memmaps (`alloc(name, shape, dtype)` makes the two scratch masks, zeroed). Returns the number of samples changed."""
    H, W = m.H, m.W

    def low(r0, r1):
        e = np.asarray(m.e[r0:r1])
        return (e > 0) & (e <= STRIP_MAX)

    joined = alloc("strip_joined", (H, W), bool)
    banded.keep_components(lambda r0, r1: low(r0, r1) | ocean[r0:r1], lambda r0, r1: ocean[r0:r1], joined, H, W, band)
    anyj = False
    for r0, r1 in bands(H, band):
        joined[r0:r1] &= low(r0, r1)
        anyj = anyj or bool(joined[r0:r1].any())
    if not anyj:
        return 0
    take = alloc("strip_take", (H, W), bool)
    for r0, r1, c0, c1 in blocks(H, W, block):
        if not joined[r0:r1, c0:c1].any():
            continue
        sy, sx = _sampling(m, r0, r1)
        pr, pc = int(STRIP_REACH_M / sy) + 2, int(STRIP_REACH_M / sx) + 2
        R0, R1, C0, C1 = max(r0 - pr, 0), min(r1 + pr, H), max(c0 - pc, 0), min(c1 + pc, W)
        oc = np.asarray(ocean[R0:R1, C0:C1])
        if not oc.any():
            continue
        core = (slice(r0 - R0, r1 - R0), slice(c0 - C0, c1 - C0))
        near = ndimage.distance_transform_edt(~oc, sampling=(sy, sx))[core] <= STRIP_REACH_M
        e, c = np.asarray(m.e[r0:r1, c0:c1]), np.asarray(crm[r0:r1, c0:c1])
        take[r0:r1, c0:c1] = joined[r0:r1, c0:c1] & near & np.isfinite(c) & (c < np.minimum(e, SEA_SURFACE) - 0.25)
    n_take = 0
    for r0, r1 in bands(H, band):
        t = np.asarray(take[r0:r1])
        n_take += int(t.sum())
        if t.any():
            ev = m.e[r0:r1]
            ev[t] = np.asarray(crm[r0:r1])[t]
    # the samples changed (now below the sea surface) that touch the open sea, directly or through each other, join it
    banded.keep_components(lambda r0, r1: take[r0:r1] | ocean[r0:r1], lambda r0, r1: ocean[r0:r1], joined, H, W, band)
    for r0, r1 in bands(H, band):
        ocean[r0:r1] |= take[r0:r1] & joined[r0:r1]
    return n_take


def apply_sea_floor(m: Mosaic, ocean: np.ndarray, crm: np.ndarray | None, block: int = 4096) -> dict:
    """The open sea's floor: the bathymetry (NAVD88) where it has a value, else the synthetic shelf
    min(80, 1 + 0.02 min(d,500) + 0.004 max(0, d-500)) below 0 m. Either way it is at least SHORE_MIN_DEPTH below the
    sea surface at the shore and deepens by at least 1 m per 100 m from it for the first SHORE_CLAMP_M (d = distance
    to the nearest land), so the sea is wet up to the real shoreline and coarse bathymetry near the shore meets the
    beach without a lip. Further out the bathymetry is used as it is. Works in blocks padded by the distance where
    the shelf stops deepening (beyond it, a distance known only to be larger gives the same floor)."""
    stats = {"samples": 0}
    if not ocean.any():
        return stats
    reach = (SHELF_MAX - 1 - 0.02 * 500) / 0.004 + 500 + 100      # where the shelf reaches SHELF_MAX, plus a little
    deepest = math.inf
    nreal = 0
    for r0, r1, c0, c1 in blocks(m.H, m.W, block):
        oc_core = ocean[r0:r1, c0:c1]
        if not oc_core.any():
            continue
        sy, sx = _sampling(m, r0, r1)
        pr, pc = int(reach / sy) + 2, int(reach / sx) + 2
        R0, R1, C0, C1 = max(r0 - pr, 0), min(r1 + pr, m.H), max(c0 - pc, 0), min(c1 + pc, m.W)
        oc = ocean[R0:R1, C0:C1]
        core = (slice(r0 - R0, r1 - R0), slice(c0 - C0, c1 - C0))
        if oc.all():
            d = np.full(oc_core.shape, np.inf)
        else:
            d = ndimage.distance_transform_edt(oc, sampling=(sy, sx))[core]
        d = d[oc_core].astype(np.float32)
        shelf = -np.minimum(SHELF_MAX, 1 + 0.02 * np.minimum(d, 500) + 0.004 * np.maximum(0, d - 500))
        if crm is not None:
            b = crm[r0:r1, c0:c1][oc_core]
            real = np.isfinite(b)
            floor = np.where(real, b, shelf)
            nreal += int(real.sum())
        else:
            floor = shelf
        floor = np.minimum(floor, SEA_SURFACE - SHORE_MIN_DEPTH - 0.01 * np.minimum(d, SHORE_CLAMP_M))
        e = m.e[r0:r1, c0:c1]
        e[oc_core] = floor
        stats["samples"] += int(oc_core.sum())
        deepest = min(deepest, float(floor.min()))
    if crm is not None:
        stats["bathymetry"] = nreal
    stats["deepest"] = round(deepest, 1)
    return stats


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def edge_masks(m: Mosaic, cov: Coverage, ramp_m: float, work: "Work"):
    """(distance to edge, inside mask, ramp-zone mask), computed in bands of rows."""
    d = work.array("dedge", (m.H, m.W), np.float32)
    inside = work.array("inside", (m.H, m.W), bool)
    ramp_zone = work.array("ramp", (m.H, m.W), bool)
    for r0, r1 in bands(m.H, 1024):
        db = cov.edge_distance_block(m.I0 + r0, m.J0, r1 - r0, m.W, ramp_m)
        d[r0:r1] = db
        inside[r0:r1] = db >= 0
        ramp_zone[r0:r1] = (db >= 0) & (db < ramp_m)
    return d, inside, ramp_zone


def apply_ramp(m: Mosaic, d, ramp_zone, ramp_m: float) -> None:
    """Blend toward EDGE_FLOOR (the open sea's floor) near the coverage edge: land down to it, and the sea floor up
    or down to it, so the edge meets the mod's open sea with neither a wall above the water nor a step under it."""
    if ramp_m <= 0:
        return
    for r0, r1 in bands(m.H, 1024):
        rz = ramp_zone[r0:r1]
        if not rz.any():
            continue
        e = np.array(m.e[r0:r1])
        near = rz & ~np.isnan(e)
        t = smoothstep((ramp_m - d[r0:r1][near]) / ramp_m)
        e[near] = e[near] + (EDGE_FLOOR - e[near]) * t
        m.e[r0:r1] = e


def cell_layer(a, inside, m: Mosaic, lat0: int, lon0: int) -> np.ndarray:
    """One cell's stored int16 values of a float layer of the mosaic; NaN or outside the coverage -> nodata."""
    cI0, cJ0 = cell_origin(lat0, lon0)
    out = np.full((SPD, SPD), NODATA, dtype=np.int16)
    Ia, Ib = max(cI0, m.I0), min(cI0 + SPD, m.I0 + m.H)
    Ja, Jb = max(cJ0, m.J0), min(cJ0 + SPD, m.J0 + m.W)
    for ra, rb in bands(Ib - Ia, 2048) if Ia < Ib and Ja < Jb else ():
        sl = (slice(Ia - m.I0 + ra, Ia - m.I0 + rb), slice(Ja - m.J0, Jb - m.J0))
        blk = np.rint(a[sl] / SCALE)
        np.clip(blk, -32767, 32767, out=blk)
        blk[~inside[sl] | np.isnan(blk)] = NODATA
        out[Ia - cI0 + ra:Ia - cI0 + rb, Ja - cJ0:Jb - cJ0] = blk.astype(np.int16)
    return out


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


# ----------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--center", nargs=2, type=float, metavar=("LAT", "LON"),
                    help="centre of a circular coverage (with --radius-km)")
    ap.add_argument("--radius-km", type=float, help="radius of a circular coverage")
    ap.add_argument("--state", default=None,
                    help="bake a US state (name or postal code) plus --buffer-km instead of a circle; the border comes "
                         "from the Census Bureau's whole-US state file")
    ap.add_argument("--buffer-km", type=float, default=15.0, help="buffer around --state, default 15 km")
    ap.add_argument("--work", type=Path, default=None,
                    help="folder for the big working arrays (memory-mapped files, ~100 GB for a whole state); "
                         "needed when the bake is too large to hold in memory. It also keeps checkpoints: a bake that "
                         "stops (a reboot) and is run again with the same options resumes after its last finished "
                         "stage (sea; coverage masks; streams, roads and buildings; cells; then each later step)")
    ap.add_argument("--block", type=int, default=4096, help="block size (samples) for the block-wise raster steps")
    ap.add_argument("--ramp-m", type=float, default=1500.0,
                    help="edge ramp width inside the coverage (m), default 1500")
    ap.add_argument("--out", type=Path, default=None, help=f"output folder (default {default_out_dir()})")
    ap.add_argument("--cache", type=Path, default=None,
                    help=f"download cache (default {source_3dep.default_cache_dir()})")
    ap.add_argument("--description", default=None)
    ap.add_argument("--zlib-level", type=int, default=6)
    ap.add_argument("--no-check", action="store_true", help="skip re-reading the written cells")
    ap.add_argument("--no-water", action="store_true", help="skip the water step")
    ap.add_argument("--no-bathymetry", action="store_true",
                    help="skip the real sea floor (NOAA Coastal Relief Model) and use the synthetic shelf")
    ap.add_argument("--no-sea", action="store_true",
                    help="no sea in this bake: no sea mask, no sea floor, no bathymetry download (automatic for a --state "
                         "without a coast)")
    ap.add_argument("--no-derived", action="store_true",
                    help="skip derived streams (small creeks from the DEM, confirmed by NWI)")
    ap.add_argument("--derived-ha", type=float, default=4.0,
                    help="drainage area (ha) where a derived channel starts, default 4")
    ap.add_argument("--sure-ha", type=float, default=20.0,
                    help="drainage area (ha) above which a derived channel needs no NWI confirmation, default 20")
    ap.add_argument("--nwi-states", default=None,
                    help="comma-separated states whose National Wetlands Inventory is read; default: with --state, "
                         "every state the coverage touches, else OR; 'none' to skip NWI ponds and confirmation")
    ap.add_argument("--no-roads", action="store_true",
                    help="skip roads and railways (OpenStreetMap, written to their own ODbL file roads.rwr)")
    ap.add_argument("--no-buildings", action="store_true",
                    help="skip building footprints (OpenStreetMap, written to their own ODbL file buildings.rwb)")
    ap.add_argument("--no-ms-buildings", action="store_true",
                    help="do not fill the gaps in OSM's buildings from Microsoft US Building Footprints (ODbL)")
    ap.add_argument("--ms-state", default=None,
                    help="the state file of Microsoft US Building Footprints to read; default the --state, else Oregon")
    ap.add_argument("--no-vegetation", action="store_true",
                    help="skip the vegetation classes (LANDFIRE EVT x BpS, written to <cell>.rwv)")
    ap.add_argument("--vegetation-only", action="store_true",
                    help="bake only the vegetation classes into an existing output folder (backs up coverage.json "
                         "as coverage.json.bak first) and leave everything else as it is")
    ap.add_argument("--no-surface", action="store_true",
                    help="skip the coastal surface (beach sand and bare rock from ESA WorldCover, written to <cell>.rws); "
                         "tools/baker/surface.py CELLS bakes it into an existing folder")
    ap.add_argument("--no-geology", action="store_true",
                    help="skip the real rock (USGS SGMC, <cell>.rwg; geology.py CELLS bakes it into an existing folder)")
    ap.add_argument("--no-soil", action="store_true",
                    help="skip the soil texture and fertility (USDA STATSGO2, <cell>.rwo; soil.py)")
    ap.add_argument("--no-fire", action="store_true",
                    help="skip the fire mosaic (LANDFIRE disturbance and fire regimes, <cell>.rwf; fire.py)")
    ap.add_argument("--no-basins", action="store_true",
                    help="skip the basin marks (dry ground below sea level that the sea does not reach, <cell>.rwn; basins.py)")
    ap.add_argument("--no-snap", action="store_true",
                    help="skip the stream snap (water lines moved onto the channel the lidar detail shows, and dropped "
                         "where it shows none; snap.py CELLS does it for an existing folder)")
    ap.add_argument("--no-lakebed", action="store_true",
                    help="skip the surveyed lake beds (Crater Lake; lakebed.py, lake-bathymetry.json)")
    ap.add_argument("--no-detail", action="store_true",
                    help="skip the lidar detail (<cell>.rwd; detail.py), which is also skipped when --detail-sources "
                         "is missing")
    ap.add_argument("--detail-sources", type=Path, default=None,
                    help="source_lidar.py's sources.json (default <cache>/lidar/sources.json; sources-<state>.json for a "
                         "state other than Oregon)")
    ap.add_argument("--detail-select", type=Path, default=None,
                    help="detail_need.py's blocks.json (default <cache>/detail-need[-<state>]/blocks.json; without it, "
                         "detail wherever the lidar is)")
    ap.add_argument("--no-climate", action="store_true",
                    help="skip the climate (PRISM 1991-2020 normals, written to <cell>.rwk)")
    ap.add_argument("--climate-only", action="store_true",
                    help="bake only the climate into an existing output folder (backs up coverage.json as "
                         "coverage.json.bak first) and leave everything else as it is")
    ap.add_argument("--osm-region", default=None,
                    help="Geofabrik extract for roads and buildings; default the --state's "
                         "(north-america/us/<state>), else north-america/us/oregon")
    ap.add_argument("--osm-refresh", action="store_true",
                    help="download the OSM extract again even if the cached one is recent")
    ap.add_argument("--hu4", default=None,
                    help="comma-separated NHDPlus HR HU4 basins (default: picked from hu4-oregon.json)")
    ap.add_argument("--whole-lines", action="store_true",
                    help="write the water lines and points, roads and buildings as one file each for the whole bake "
                         "(format 1, as before baker 0.5) instead of one file per 1-degree cell (format 2)")
    ap.add_argument("--lock-wait", type=float, default=900,
                    help="seconds to wait for a cell file that another program "
                         "(e.g. a running game server) holds open, default 900")
    args = ap.parse_args(argv)
    if args.state is None:
        if args.center is None or args.radius_km is None:
            ap.error("give --center and --radius-km, or --state")
        if not 0 < args.radius_km <= 2000:
            ap.error("--radius-km must be between 0 and 2000")
        if not -90 <= args.center[0] <= 90 or not -180 <= args.center[1] <= 180:
            ap.error("--center is LAT LON in degrees (latitude -90..90, longitude -180..180)")
    elif not 0 <= args.buffer_km <= 200:
        ap.error("--buffer-km must be between 0 and 200")
    if args.ramp_m < 0:
        ap.error("--ramp-m cannot be negative")
    if not 0 <= args.zlib_level <= 9:
        ap.error("--zlib-level is 0 to 9")

    out_dir = args.out or default_out_dir()
    cache = args.cache or source_3dep.default_cache_dir()
    import region
    if args.state:
        import shapely
        import source_census
        from coverage_area import PolygonCoverage
        args.state = region.state_name(args.state)
        args.no_sea = args.no_sea or not region.has_sea(args.state)
        # the buffer stops a little past the Canadian and Mexican borders (the US data ends there)
        us_land = shapely.union_all([g for _n, g in source_census.all_states(cache, log=log)])
        cov = PolygonCoverage(source_census.state_geometry(args.state, cache, log=log), args.buffer_km * 1000,
                              args.state, foreign=source_census.foreign_land(cache, log=log), us_land=us_land)
        description = args.description or cov.description
        if args.nwi_states is None:
            args.nwi_states = ",".join(region.nwi_states(cov.geom, cache, log=log))
        args.ms_state = args.ms_state or region.ms_state(args.state)
        args.osm_region = args.osm_region or region.osm_region(args.state)
    else:
        cov = CircleCoverage(args.center[0], args.center[1], args.radius_km * 1000)
        description = args.description or (
            f"{args.radius_km:g} km around {args.center[0]:.5f}, {args.center[1]:.5f}")
    args.no_bathymetry = args.no_bathymetry or args.no_sea
    bounds = cov.bounds()
    args.nwi_states = args.nwi_states or "OR"
    args.ms_state = args.ms_state or "Oregon"
    args.osm_region = args.osm_region or "north-america/us/oregon"
    region.set_region(args.state, bounds)
    log(f"coverage: {cov.description}; bounds S {bounds[0]:.4f} W {bounds[1]:.4f} "
        f"N {bounds[2]:.4f} E {bounds[3]:.4f}; region '{region.tag()}' (clips cut to {region.box()}); "
        f"NWI {args.nwi_states}, OSM {args.osm_region}, Microsoft {args.ms_state}")

    if args.vegetation_only:
        return vegetation_only(args, out_dir, cache, bounds)
    if args.climate_only:
        return climate_only(args, out_dir, cache, bounds)

    m = mosaic_for(bounds, MARGIN_M, allocate=False)
    big = m.H * m.W > BIG_SAMPLES
    if big and args.work is None:
        ap.error(f"this bake is {m.H * m.W / 1e9:.1f} billion samples: give --work DIR (a folder with ~100 GB free) "
                 "for its working arrays")
    work = Work(args.work)
    src_box = (row_lat(m.I0 + m.H - 1), col_lon(m.J0), row_lat(m.I0), col_lon(m.J0 + m.W - 1))
    log(f"working grid: {m.H} x {m.W} samples ({m.H * m.W / 1e6:.0f} M)" + (f", arrays in {args.work}" if args.work else ""))
    # A bake with --work that stops (a reboot, say) resumes from its last checkpoint there (bake-state.json), when it
    # is run again with the same options:
    #   "sea":      the mosaic, the sea mask and the sea floor are done (elev, ocean, crm .dat);
    #   "masks":    also the coverage masks (dedge, inside, ramp, lines_ok, land_ok .dat);
    #   "features": also the coverage masks, and the streams, roads and buildings (written to --work/features); the
    #               mosaic as it was before the edge ramp is kept as elev.snap, since the ramp and the water areas
    #               change it;
    #   "cells":    the cells are written (staged as .new in --out), and only the steps that read them are left; each
    #               of those is listed in "done" when it has finished.
    opts = {k: str(v) for k, v in sorted(vars(args).items())}
    state = {"grid": [m.I0, m.J0, m.H, m.W], "bathymetry": not args.no_bathymetry, "options": opts,
             "stage": "start", "done": []}
    state_path = args.work / "bake-state.json" if args.work is not None else None
    feat_dir = args.work / "features" if args.work is not None else Path(tempfile_dir())
    if state_path is not None:
        legacy = args.work / "after-sea.json"
        if legacy.exists():
            if not state_path.exists():
                st = json.loads(legacy.read_text())
                st.update(stage="sea", options=opts, done=[])
                state_path.write_text(json.dumps(st))
            legacy.unlink()
        if state_path.exists():
            st = json.loads(state_path.read_text())
            if (st.get("grid") == state["grid"] and st.get("bathymetry") == state["bathymetry"]
                    and st.get("options") == opts):
                state = st
                log(f"resuming after the '{st['stage']}' checkpoint in {args.work} ({st['written']})"
                    + (f"; done since: {', '.join(st['done'])}" if st.get("done") else ""))
            else:
                log(f"the checkpoint in {args.work} is for another bake (grid or options differ): starting from the top")
                discard_state(args.work)
    stage = state["stage"]

    def save_state(new_stage=None, **kw):
        if new_stage:
            state["stage"] = new_stage
        state.update(kw)
        state["written"] = dt.datetime.now().isoformat(timespec="seconds")
        if state_path is not None:
            tmp_ = state_path.with_suffix(".tmp")
            tmp_.write_text(json.dumps(state, default=_json_default))
            os.replace(tmp_, state_path)

    def done(step_name):
        return step_name in state["done"]

    def mark(step_name, **kw):
        state["done"].append(step_name)
        save_state(**kw)
        if stop_test(step_name):
            raise SystemExit(3)

    def stop_test(at):
        return os.environ.get("REALWORLD_BAKER_STOP_AFTER") == at   # for tests of the resume

    if stage == "features":
        log("  restoring the mosaic as it was before the edge ramp (elev.snap)")
        shutil.copyfile(args.work / "elev.snap", args.work / "elev.dat")
    if stage in ("sea", "masks", "features"):
        m.e = work.open("elev", (m.H, m.W), np.float32)
    elif stage == "cells":
        m.e = None
    else:
        m.e = work.array("elev", (m.H, m.W), np.float32, np.nan)

    # 1. Find and download source tiles (those the coverage, grown by 3 km, touches).
    src_cells = [c for c in cells_in_bounds(*src_box) if cov.touches_box(c[0], c[1], c[0] + 1, c[1] + 1, 3000.0)]
    tiles = source_3dep.resolve_tiles(src_cells, src_box, log=log, cache_dir=cache)
    paths = {}
    for key, tile in sorted(tiles.items()):
        paths[key] = source_3dep.download(tile, cache, log=log)
    t_dl = time.time()

    if stage == "start":
        # 2. Mosaic onto the FORMAT.md grid.
        for key, p in sorted(paths.items()):
            how = load_source_cell(m, key[0], key[1], p)
            log(f"  {cell_name(*key)} <- {p.name}: {how}")
        log("mosaic done")

        # 3. Ocean: 3DEP's own land edge, the surf strip, and the sea floor from the Coastal Relief Model. A big bake does
        # this on its west part only (to the model's east edge; the sea cannot be further east). The west part is a view
        # of the mosaic's columns, and its sea mask and bathymetry live on disk (--work), so none of it is held in memory:
        # the steps work in bands or blocks of rows.
        import source_crm
        Jc = m.W if not big or args.no_sea else max(1, min(m.W, lon_to_J(source_crm.crm_box()[2]) - m.J0 + 1))
        mw = Mosaic(m.I0, m.J0, m.H, Jc, allocate=False)
        mw.e = m.e[:, :Jc]
        ocean = work.array("ocean", (m.H, m.W), bool)
        ocean_w = ocean[:, :Jc]
        crm = None
        bathy = None
        if not args.no_bathymetry:
            clip = source_crm.prepare(cache, log=log)
            crm = work.array("crm", (m.H, Jc), np.float32)
            source_crm.sample_into(clip, mw.lats(), mw.lons(), crm)
            off, n_off = source_crm.navd88_offset(mw.e, crm)
            for r0, r1 in bands(m.H, 2048):
                crm[r0:r1] += np.float32(off)
            bathy = {"source": source_crm.source_name(), "navd88MinusEgm2008": round(off, 3), "offsetSamples": n_off}
            if n_off < 2000:
                # the offset shifts every sea-floor depth, so a silent 0 would put the sea floor ~1 m off with no trace
                bathy["offsetMeasured"] = False
                log(f"WARNING: only {n_off} land samples (< 2000) to measure NAVD88 - EGM2008, so it falls back to "
                    f"{source_crm.DEFAULT_OFFSET:+.2f} m; sea-floor depths in this bake may be about 1 m off "
                    f"(+0.99 m is typical on the Pacific coast)")
            log(f"bathymetry: Coastal Relief Model sampled; NAVD88 - EGM2008 = {off:+.2f} m (median of {n_off} land samples)")
        if args.no_sea:
            # low ground and missing tiles on the west edge are land here (the sea mask stays empty)
            inland_le0 = inland_nan = 0
            for r0, r1 in bands(m.H, 2048):
                eb = np.asarray(m.e[r0:r1])
                inland_le0 += int(np.count_nonzero(eb <= 0))
                inland_nan += int(np.count_nonzero(np.isnan(eb)))
            log(f"no sea in this bake; {inland_le0} samples <= 0 m left as they are; {inland_nan} nodata")
        else:
            _, inland_le0, inland_nan = classify_ocean(mw.e, ocean_w)
            log(f"ocean: {int(ocean_w.sum())} samples connected to the west edge; "
                f"{inland_le0} inland samples <= 0 m left as they are; {inland_nan} inland nodata (west part)")
        if crm is not None:
            n_strip = merge_surf_strip(mw, ocean_w, crm, block=args.block, alloc=work.array)
            bathy["surfStripSamples"] = n_strip
            log(f"surf strip: {n_strip} samples of 3DEP sea surface replaced by the sea floor; ocean now {int(ocean_w.sum())}")
        filled = fill_voids_inland(mw.e, ocean_w, block=args.block)
        if Jc < m.W:
            filled += fill_voids_inland(m.e[:, Jc:], None, block=args.block)
        sea_stats = apply_sea_floor(mw, ocean_w, crm, block=args.block)
        if bathy is not None:
            bathy.update(sea_stats)
        log(f"sea floor: {sea_stats}")
        crm_cols = Jc
        del mw, ocean_w
        for a_ in (m.e, ocean, crm):
            if a_ is not None and hasattr(a_, "flush"):
                a_.flush()
        save_state("sea", Jc=Jc, bathy=bathy, inlandLe0=inland_le0, filled=filled)
        log("checkpoint: after the sea step")
        if stop_test("sea"):
            return 3
    else:
        Jc = crm_cols = state["Jc"]
        bathy = state["bathy"]
        inland_le0, filled = state["inlandLe0"], state["filled"]
        ocean = crm = None
        if stage != "cells":
            ocean = work.open("ocean", (m.H, m.W), bool)
            crm = work.open("crm", (m.H, Jc), np.float32) if state["bathymetry"] else None

    q_ws = None
    wsurf = None
    d_edge = inside = ramp_zone = lines_ok = land_ok = None
    rwl_entry = roads_entry = bld_entry = rwp_entry = None
    polys = wp_pts = None
    hu4s = []
    if stage in ("start", "sea", "masks"):
        # 4. Coverage edge, and water lines (from the DEM before the edge ramp).
        if stage == "masks":
            d_edge = work.open("dedge", (m.H, m.W), np.float32)
            inside = work.open("inside", (m.H, m.W), bool)
            ramp_zone = work.open("ramp", (m.H, m.W), bool)
            lines_ok = work.open("lines_ok", (m.H, m.W), bool)
            land_ok = work.open("land_ok", (m.H, m.W), bool)
        else:
            d_edge, inside, ramp_zone = edge_masks(m, cov, args.ramp_m, work)
            lines_ok = work.array("lines_ok", (m.H, m.W), bool)      # inside, not in the ramp
            land_ok = work.array("land_ok", (m.H, m.W), bool)        # ... and not open sea
            for r0, r1 in bands(m.H, 2048):
                lo = inside[r0:r1] & ~ramp_zone[r0:r1]
                lines_ok[r0:r1] = lo
                land_ok[r0:r1] = lo & ~ocean[r0:r1]
            log("coverage masks done")
            if state_path is not None:
                for a_ in (d_edge, inside, ramp_zone, lines_ok, land_ok):
                    if hasattr(a_, "flush"):
                        a_.flush()
                save_state("masks")
                log("checkpoint: after the coverage masks")
                if stop_test("masks"):
                    return 3
        baked = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        q_ws = None
        wsurf = None
        line_recs = None
        wstats = {}
        if not args.no_water:
            import water
            t_w = time.time()
            hu4s = args.hu4.split(",") if args.hu4 else None
            lines, polys, hu4s = water.load_nhd(bounds, cache, log=log, hu4s=hu4s, area=getattr(cov, "geom", None))
            log(f"  NHD read in {time.time() - t_w:.0f} s")
            # Lines stop at the sea and at the edge ramp (the ramp is not real ground).
            line_recs, wstats["lines"] = water.build_lines(lines, m, lines_ok, ocean, log=log)
            line_recs, wstats["lines"]["lakePaths"] = water.mark_lake_paths(line_recs, polys, log=log)
            del lines
            log(f"  lines: {wstats['lines']}")
            nwi = None
            if args.nwi_states.lower() != "none":
                import source_nwi
                nwi = source_nwi.load(bounds, cache, states=args.nwi_states.split(","), log=log)
                water.add_ponds(polys, nwi["ponds"])
            if not args.no_derived:
                import derived
                t_d = time.time()
                drecs, wstats["derived"] = derived.build(
                    m, lines_ok, ocean, line_recs, nwi["riverine"] if nwi else [], SAMPLE_M,
                    min_ha=args.derived_ha, sure_ha=args.sure_ha, log=log,
                    owner=work.array("owner", (m.H, m.W), bool), cache_dir=cache)
                line_recs += drecs
                water.FILTERS += " " + derived.FILTERS.format(tile=derived.TILE, margin=derived.MARGIN,
                                                              min_ha=args.derived_ha, sure_ha=args.sure_ha,
                                                              dry_ref=derived.DRY_REF_MM, dry_max=derived.DRY_MAX_FACTOR,
                                                              sparse_factor=derived.SPARSE_AREA_FACTOR,
                                                              sparse_per_km=derived.SPARSE_NWI_PER_KM)
                log(f"  derived streams in {time.time() - t_d:.0f} s")
            import water_points
            plat, plon, pkind, pst = water_points.load(hu4s, cache, bounds, log=log)
            wp_pts, wp_stats = water_points.build(plat, plon, pkind, m, land_ok, line_recs, log=log)
            wp_stats.update(pst)
            wstats["points"] = wp_stats
            log(f"  water points (before areas): {wp_stats}")
        road_recs = None
        bld_recs = None
        pbf = osm_date = None
        if not (args.no_roads and args.no_buildings):
            import source_osm
            pbf, osm_date = source_osm.get_pbf(args.osm_region, cache, refresh=args.osm_refresh, log=log)
        if not args.no_roads:
            import roads
            t_r = time.time()
            ocols, ogeoms = source_osm.read_lines(pbf, bounds, cache, log=log)
            road_recs, rstats = roads.build(ocols, ogeoms, m, land_ok, log=log)
            del ocols, ogeoms
            wstats["roads"] = rstats
            log(f"  roads in {time.time() - t_r:.0f} s")
        if not args.no_buildings:
            import buildings
            t_b = time.time()
            bcols, bgeoms = source_osm.read_buildings(pbf, bounds, cache, log=log)
            ms_source = None
            if not args.no_ms_buildings:
                import source_msbuildings
                msz = source_msbuildings.get_zip(args.ms_state, cache, log=log)
                bcols, bgeoms = buildings.merge_ms(bcols, bgeoms, source_msbuildings.read(msz, bounds, log=log),
                                                   source_msbuildings.osm_points(pbf, bounds, cache, log=log), log=log)
                ms_source = f"{source_msbuildings.SOURCE_NAME}: {args.ms_state}, where OSM has no building"
            bld_recs, bstats = buildings.build(bcols, bgeoms, m, land_ok, log=log)
            del bcols, bgeoms
            wstats["buildings"] = bstats
            log(f"  buildings in {time.time() - t_b:.0f} s")
        # the features go to --work/features now (the cells step copies them into --out), and the records go: the
        # steps below need only the files, the water areas and the water points
        feat_dir.mkdir(parents=True, exist_ok=True)
        if line_recs is not None:
            import source_nhd
            rwl_src = [f"{source_nhd.SOURCE_NAME}: HU4 {', '.join(hu4s)}"]
            if not args.no_derived:
                rwl_src.append("Derived from the baked DEM (flag 4)"
                               + ("" if args.nwi_states.lower() == "none" else
                                  f", confirmed by {source_nwi.SOURCE_NAME}: {args.nwi_states}"))
            rwl_bytes = water.write_rwl(feat_dir / "water-lines.rwl", line_recs, rwl_src, baked)
            rwl_entry = {"name": "water-lines.rwl", "bytes": rwl_bytes, "sha256": sha256_file(feat_dir / "water-lines.rwl")}
            log(f"  wrote water-lines.rwl: {len(line_recs)} lines, {rwl_bytes / 1e6:.1f} MB")
        if road_recs is not None:
            rwr_bytes = roads.write_rwr(feat_dir / "roads.rwr", road_recs,
                                        [f"{source_osm.SOURCE_NAME}: {args.osm_region} extract of {osm_date}"],
                                        baked, source_osm.LICENCE, source_osm.ATTRIBUTION)
            roads_entry = {"name": "roads.rwr", "bytes": rwr_bytes, "sha256": sha256_file(feat_dir / "roads.rwr"),
                           "licence": source_osm.LICENCE, "attribution": source_osm.ATTRIBUTION}
            log(f"  wrote roads.rwr: {len(road_recs)} ways, {rwr_bytes / 1e6:.1f} MB (ODbL 1.0)")
        if bld_recs is not None:
            bld_sources = ([f"{source_osm.SOURCE_NAME}: {args.osm_region} extract of {osm_date}"]
                           + ([ms_source] if ms_source else []))
            bld_attr = buildings.attribution(bool(ms_source))
            rwb_bytes = buildings.write_rwb(feat_dir / "buildings.rwb", bld_recs, bld_sources, baked,
                                            source_osm.LICENCE, bld_attr)
            bld_entry = {"name": "buildings.rwb", "bytes": rwb_bytes, "sha256": sha256_file(feat_dir / "buildings.rwb"),
                         "licence": source_osm.LICENCE, "attribution": bld_attr}
            log(f"  wrote buildings.rwb: {len(bld_recs)} buildings, {rwb_bytes / 1e6:.1f} MB (ODbL 1.0)")
        line_recs = road_recs = bld_recs = nwi = None
        import gc
        gc.collect()
        if state_path is not None:
            with open(feat_dir / "water.pkl", "wb") as f_:
                pickle.dump({"polys": polys, "wp_pts": wp_pts}, f_, protocol=pickle.HIGHEST_PROTOCOL)
            for a_ in (m.e, d_edge, inside, ramp_zone):
                if hasattr(a_, "flush"):
                    a_.flush()
            log("  keeping the mosaic as it is before the edge ramp (elev.snap)")
            shutil.copyfile(args.work / "elev.dat", args.work / "elev.snap")
            save_state("features", baked=baked, wstats=wstats, hu4s=hu4s, rwl=rwl_entry, roads=roads_entry,
                       buildings=bld_entry)
            log("checkpoint: after the streams, roads and buildings")
            if stop_test("features"):
                return 3
    elif stage == "features":
        if not args.no_water:
            import water
            import water_points
        d_edge = work.open("dedge", (m.H, m.W), np.float32)
        inside = work.open("inside", (m.H, m.W), bool)
        ramp_zone = work.open("ramp", (m.H, m.W), bool)
        with open(feat_dir / "water.pkl", "rb") as f_:
            w_ = pickle.load(f_)
        polys, wp_pts = w_["polys"], w_["wp_pts"]
        del w_
    if stage in ("features", "cells"):
        baked, wstats, hu4s = state["baked"], state["wstats"], state["hu4s"]
        rwl_entry, roads_entry, bld_entry = state["rwl"], state["roads"], state["buildings"]
        t_w = time.time()

    # 5. and 6.: the edge ramp, the water areas and the cells (from the top, or from the features checkpoint)
    if stage != "cells":
        apply_ramp(m, d_edge, ramp_zone, args.ramp_m)
        log("edge ramp applied")

        # 5. Water areas.
        if not args.no_water:
            # "Sea" for areas: the open sea, plus ramp-lowered land below sea level.
            sea = work.array("sea", (m.H, m.W), bool)
            for r0, r1 in bands(m.H, 2048):
                sea[r0:r1] = ocean[r0:r1] | (ramp_zone[r0:r1] & (m.e[r0:r1] < water.SEA_SURFACE))
            wsurf = work.array("wsurf", (m.H, m.W), np.float32, np.nan)
            wstats["areas"] = water.build_areas(polys, m, inside, sea, ramp_zone, SAMPLE_M, log=log, crm=crm,
                                                crm_cols=crm_cols, ocean=ocean, wsurf=wsurf, work=work, block=args.block)
            log(f"  areas: {wstats['areas']}")
            work.close(sea)   # its file goes with the others at the end
            del sea
            wstats["points"]["fromWsurf"] = water_points.apply_wsurf(wp_pts, wsurf)
            wstats["points"]["waterfalls"] = int((wp_pts["kind"] == 0).sum())
            wstats["points"]["rapids"] = int((wp_pts["kind"] == 1).sum())
            q_ws = True
            del polys
            wstats["seconds"] = round(time.time() - t_w, 1)
            log(f"water step done in {wstats['seconds']} s")

        # 6. Cells.
        out_dir.mkdir(parents=True, exist_ok=True)
        clean_staging(out_dir)
        sources = [source_3dep.SOURCE_NAME, "3DEP tiles: " + ", ".join(
            f"{Path(t['url']).name} ({t['kind']}, {t['lastModified']})" for _, t in sorted(tiles.items())),
            ("No sea in this area" if args.no_sea else
             "Ocean floor: synthetic shelf (Real World baker), no bathymetry" if bathy is None else
             f"Sea floor and tidal beds: {bathy['source']}, raised by {bathy['navd88MinusEgm2008']:+.2f} m to NAVD88")]
        if q_ws is not None:
            import source_nhd
            sources.append(f"{source_nhd.SOURCE_NAME}: HU4 {', '.join(hu4s)} (wsurf layer, lowered beds)")
            if args.nwi_states.lower() != "none":
                import source_nwi
                sources.append(f"{source_nwi.SOURCE_NAME}: {args.nwi_states} (ponds in wsurf)")
        entries = []
        gmin, gmax = math.inf, -math.inf
        for lat0, lon0 in cells_in_bounds(*bounds):
            arr = cell_layer(m.e, inside, m, lat0, lon0)
            layers = {"elev": arr}
            if q_ws is not None:
                layers["wsurf"] = cell_layer(wsurf, inside, m, lat0, lon0)
            valid = arr != NODATA
            if not valid.any():
                continue
            name = cell_name(lat0, lon0)
            emin = float(arr[valid].min()) * SCALE
            emax = float(arr[valid].max()) * SCALE
            header = {
                "format": 1,
                "lat0": lat0, "lon0": lon0,
                "samplesPerDegree": SPD, "tileSize": TILE, "tilesPerSide": TILES_PER_SIDE,
                "layers": [{"name": k, "type": "int16", "scale": SCALE, "offset": 0,
                            "nodata": NODATA, "units": "m", "datum": "NAVD88"} for k in layers],
                "sources": sources,
                "baked": baked,
                "bakerVersion": BAKER_VERSION,
            }
            # Stage as <name>.rwc.new; all cells are swapped in together below.
            path = out_dir / f"{name}.rwc.new"
            size = write_cell_threaded(path, header, layers, args.zlib_level)
            sha = sha256_file(path)
            nws = int((layers["wsurf"] != NODATA).sum()) if "wsurf" in layers else 0
            log(f"  wrote {name}.rwc: {size / 1e6:.1f} MB, elev {emin:g} .. {emax:g} m, "
                f"{nws} wsurf samples")
            if not args.no_check:
                check_cell(path, layers)
                log(f"    re-read OK: all {SPD * SPD} samples of {len(layers)} layer(s) match")
            entries.append({"name": name, "bytes": size, "sha256": sha, "elevMin": emin, "elevMax": emax})
            gmin, gmax = min(gmin, emin), max(gmax, emax)
            del arr, layers
        # the features written before the ramp, staged in --out with the cells
        for e_ in (rwl_entry, roads_entry, bld_entry):
            if e_:
                shutil.copyfile(feat_dir / e_["name"], out_dir / f"{e_['name']}.new")
        rwp_entry = None
        if wp_pts is not None:
            import source_nhd
            import water_points
            rwp_new = out_dir / "water-points.rwp.new"
            rwp_bytes = water_points.write_rwp(
                rwp_new, wp_pts, [f"{source_nhd.SOURCE_NAME}: HU4 {', '.join(hu4s)} (NHDPoint, NHDLine, NHDArea; "
                                  "FType 487 waterfall, 431 rapids)"], baked)
            rwp_entry = {"name": "water-points.rwp", "bytes": rwp_bytes, "sha256": sha256_file(rwp_new)}
            log(f"  wrote water-points.rwp: {len(wp_pts['lat'])} points, {rwp_bytes / 1e3:.1f} KB")
        wp_pts = polys = None
        save_state("cells", entries=entries, gmin=gmin, gmax=gmax, rwp=rwp_entry, wstats=wstats, baked=baked,
                   hu4s=hu4s, rwl=rwl_entry, roads=roads_entry, buildings=bld_entry)
        log("checkpoint: the cells are written")
        if stop_test("cells"):
            return 3
    else:
        entries, gmin, gmax, rwp_entry = state["entries"], state["gmin"], state["gmax"], state["rwp"]

    veg_entry = state.get("veg")
    if not args.no_vegetation and not done("vegetation"):
        import vegetation
        veg_entry = vegetation.bake_cells(bounds, cache, out_dir, baked, log=log, baker_version=BAKER_VERSION,
                                          only={e["name"] for e in entries})
        log("  vegetation classes written (staged as .rwv.new)")
        mark("vegetation", veg=veg_entry)

    if not done("swap"):
        # Swap the new cells in, then remove stale cells from an earlier, larger bake.
        names = {e["name"] for e in entries}
        for name in sorted(names):
            replace_when_free(out_dir / f"{name}.rwc.new", out_dir / f"{name}.rwc", args.lock_wait)
        for old in out_dir.glob("*.rwc"):
            if old.stem not in names:
                log(f"  removing stale {old.name}")
                replace_when_free(None, old, args.lock_wait)
        if roads_entry:
            replace_when_free(out_dir / "roads.rwr.new", out_dir / "roads.rwr", args.lock_wait)
        elif (out_dir / "roads.rwr").exists():
            replace_when_free(None, out_dir / "roads.rwr", args.lock_wait)
        if bld_entry:
            replace_when_free(out_dir / "buildings.rwb.new", out_dir / "buildings.rwb", args.lock_wait)
        elif (out_dir / "buildings.rwb").exists():
            replace_when_free(None, out_dir / "buildings.rwb", args.lock_wait)
        if veg_entry:
            for e in veg_entry["cells"]:
                replace_when_free(out_dir / f"{e['name']}.rwv.new", out_dir / f"{e['name']}.rwv", args.lock_wait)
            keep = {e["name"] for e in veg_entry["cells"]}
            for old in out_dir.glob("*.rwv"):
                if old.stem not in keep:
                    replace_when_free(None, old, args.lock_wait)
        mark("swap")
    # the climate reads the new cells' elevation, so it comes after they are in place
    clim_entry = state.get("climate")
    if not args.no_climate and not done("climate"):
        import climate
        clim_entry = climate.bake_cells(bounds, cache, out_dir, baked, log=log, baker_version=BAKER_VERSION,
                                        only={e["name"] for e in entries},
                                        replace=replace_when_free, lock_wait=args.lock_wait)
        keep = {e["name"] for e in clim_entry["cells"]}
        for old in out_dir.glob("*.rwk"):
            if old.stem not in keep:
                replace_when_free(None, old, args.lock_wait)
        mark("climate", climate=clim_entry)
    # surveyed lake beds change the cells' elev layer: after the climate (whose reference elevation is the ground the
    # weather sits on, a lake's surface, not its floor 600 m down) and before what must see the floor (the detail
    # offsets, the surface)
    lake_records = state.get("lakeRecords", [])
    gmin = state.get("gminLake", gmin)
    if not args.no_lakebed and not done("lakebed"):
        import lakebed
        lake_records, lake_min = lakebed.bake(out_dir, cache, {e["name"]: e for e in entries},
                                              log=log, replace=lambda s_, d_: replace_when_free(s_, d_, args.lock_wait))
        if lake_min is not None:
            gmin = min(gmin, lake_min)
        mark("lakebed", lakeRecords=lake_records, gminLake=gmin)
    # lidar detail: offsets against the final elev (after the lake beds), read by the surface step
    detail_entry = state.get("detail")
    # each state's lidar selection (source_lidar.py --state, detail_need.py --state); Oregon's keep their old names
    dtag = "" if region.tag() == "oregon" else "-" + region.tag()
    detail_sources = args.detail_sources or cache / "lidar" / f"sources{dtag}.json"
    if not args.no_detail and not done("detail"):
        if not detail_sources.exists():
            log(f"  detail: skipped, {detail_sources} not found. To get it, run tools/baker/lidar_index.py --state S "
                f"(not for Oregon), tools/baker/detail_need.py --state S, then tools/baker/source_lidar.py --state S "
                f"--fetch --prune, and bake again (or run detail.py on this folder)")
        else:
            import detail
            sel_path = args.detail_select or cache / f"detail-need{dtag}" / "blocks.json"
            sel = detail.Selection(detail.load_blocks(sel_path) if sel_path.exists() else None, [])
            if not sel_path.exists():
                log(f"  detail: {sel_path} not found; detail wherever the lidar is")
            srcs = [detail.Source(k, it) for k, it in enumerate(json.loads(detail_sources.read_text()))]
            detail_entry = detail.bake(out_dir, srcs, sel, baked, baker_version=BAKER_VERSION, log=log,
                                       replace=lambda s_, d_: replace_when_free(s_, d_, args.lock_wait),
                                       names={e["name"] for e in entries},
                                       workers=min(detail.DEFAULT_WORKERS, 5))     # 8+ workers ran out of memory on Washington
            if not detail_entry["cells"]:
                detail_entry = None
        mark("detail", detail=detail_entry)
    if detail_entry is None:
        # a detail file holds offsets against the elev it was baked with: the re-baked cells' old ones would be wrong
        stale = [e["name"] for e in entries if (out_dir / f"{e['name']}.rwd").exists()]
        for name in stale:
            replace_when_free(None, out_dir / f"{name}.rwd", args.lock_wait)
        if stale:
            log(f"  detail: removed {len(stale)} .rwd file(s) of re-baked cells (their offsets were against the old elevation)")
    # the coastal surface reads the new cells too (their sea and their slopes)
    surf_entry = state.get("surface")
    if not args.no_surface and not done("surface"):
        import surface
        surf_entry = surface.bake_cells(out_dir, cache, baked, log=log, baker_version=BAKER_VERSION,
                                        replace=replace_when_free, lock_wait=args.lock_wait,
                                        cell_entries=entries, bounds=bounds)
        mark("surface", surface=surf_entry)
    split = state.get("split", {})
    if not done("split"):
        if rwl_entry:
            if (out_dir / "water-lines.rwl.new").exists():   # gone when a resumed bake swapped it in (and split it) already
                replace_when_free(out_dir / "water-lines.rwl.new", out_dir / "water-lines.rwl", args.lock_wait)
        elif (out_dir / "water-lines.rwl").exists():
            replace_when_free(None, out_dir / "water-lines.rwl", args.lock_wait)
        if rwp_entry:
            if (out_dir / "water-points.rwp.new").exists():   # gone when a resumed bake swapped it in (and split it) already
                replace_when_free(out_dir / "water-points.rwp.new", out_dir / "water-points.rwp", args.lock_wait)
        elif (out_dir / "water-points.rwp").exists():
            replace_when_free(None, out_dir / "water-points.rwp", args.lock_wait)

        # one file per 1° cell for each kind of feature (FORMAT.md "Per-cell feature files"), cut from the whole files just
        # swapped in, which then go; --whole-lines keeps the whole files and removes cell files of an earlier bake (the mod
        # reads the cell files whenever there are any)
        import cellsplit
        if args.whole_lines:
            for kind in cellsplit.KINDS.values():
                for old in cellsplit.cell_files(out_dir, kind):
                    log(f"  removing {old.name} (--whole-lines)")
                    replace_when_free(None, old, args.lock_wait)
        else:
            # a kind the bake has but whose whole file is gone was split by the run this one resumes: keep its cell files
            have = {k for k, e_ in (("waterLines", rwl_entry), ("waterPoints", rwp_entry), ("roads", roads_entry),
                                    ("buildings", bld_entry)) if e_}
            split = cellsplit.split_folder(out_dir, out_dir, baker_version=BAKER_VERSION, stale_without_whole=True, log=log,
                                           keep_cells_of=have,
                                           replace=lambda src, dst: replace_when_free(src, dst, args.lock_wait))
        mark("split", split=split)
    cov_json = {
        "format": 1,
        "description": description,
        "cells": entries,
        "bounds": {"south": round(bounds[0], 6), "west": round(bounds[1], 6),
                   "north": round(bounds[2], 6), "east": round(bounds[3], 6)},
        "elevMin": gmin, "elevMax": gmax,
    }
    if args.state:
        # the region this bake is for (FORMAT.md "Regions"): ownership.py adds its samples' owner files
        cov_json["region"] = {"id": "us-" + region.POSTAL[args.state].lower(), "name": args.state, "state": args.state,
                              "bufferKm": args.buffer_km}
    cov_json["openSeaDepthM"] = OPEN_SEA_DEPTH
    if bathy is not None:
        cov_json["bathymetry"] = bathy
    if rwl_entry:
        cov_json["waterLines"] = split.get("waterLines", rwl_entry)
    if rwp_entry:
        cov_json["waterPoints"] = split.get("waterPoints", rwp_entry)
    if roads_entry:
        cov_json["roads"] = split.get("roads", roads_entry)
    if bld_entry:
        cov_json["buildings"] = split.get("buildings", bld_entry)
    if veg_entry:
        cov_json["vegetation"] = veg_entry
    if clim_entry:
        cov_json["climate"] = clim_entry
    if lake_records:
        cov_json["lakeBathymetry"] = lake_records
    if detail_entry:
        cov_json["detail"] = detail_entry
    elif detail_entry is None:
        kept = kept_entry(out_dir, "detail", ".rwd")
        if kept:
            cov_json["detail"] = kept
    if surf_entry:
        cov_json["surface"] = surf_entry
    elif args.no_surface:
        kept = kept_entry(out_dir, "surface", ".rws")
        if kept:
            cov_json["surface"] = kept
    # (its own statement: as an elif of the climate test above it never ran when the climate step was on)
    if args.no_vegetation and not veg_entry:
        kept = kept_vegetation(out_dir)
        if kept:
            cov_json["vegetation"] = kept
            log(f"  --no-vegetation: kept the {len(kept['cells'])} vegetation file(s) already in the folder")
    # the rock, soil and fire steps run on the finished folder below (they read coverage.json); a skipped one keeps the
    # files already there
    for key, ext in (("geology", ".rwg"), ("soil", ".rwo"), ("fire", ".rwf"), ("basins", ".rwn")):
        kept = kept_entry(out_dir, key, ext)
        if kept:
            cov_json[key] = kept
    if not done("coverage"):
        tmp = out_dir / "coverage.json.new"
        tmp.write_text(json.dumps(cov_json, indent=2, default=_json_default))
        replace_when_free(tmp, out_dir / "coverage.json", args.lock_wait)
        log(f"wrote coverage.json: {len(entries)} cell(s), elev {gmin:g} .. {gmax:g} m")
        mark("coverage")
    # real rock, soil and the fire mosaic (FORMAT.md "Geology", "Soil", "Fire"): each adds its files and its
    # coverage.json entry to the folder
    for flag, mod_name, extra in (("no_geology", "geology", []), ("no_soil", "soil", []), ("no_fire", "fire", []),
                                  ("no_basins", "basins", []), ("no_snap", "snap", [])):
        if getattr(args, flag) or done(mod_name):
            continue
        t_step = time.time()
        step = __import__(mod_name)
        step.main([str(out_dir), "--cache", str(cache)] + extra)
        log(f"{mod_name} step done in {time.time() - t_step:.0f} s")
        mark(mod_name)

    info = {
        "center": args.center, "radiusKm": args.radius_km, "state": args.state,
        "bufferKm": args.buffer_km if args.state else None, "rampM": args.ramp_m,
        "out": str(out_dir), "cache": str(cache), "baked": baked,
        "sources": {cell_name(*k): str(p) for k, p in paths.items()},
        "water": wstats,
        "stats": {"inlandLe0": inland_le0, "inlandNodataFilled": filled,
                  "seconds": round(time.time() - _T0, 1),
                  "secondsAfterDownload": round(time.time() - t_dl, 1)},
    }
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "last-bake.json").write_text(json.dumps(info, indent=2))
    work.cleanup(m.e, wsurf, d_edge, inside, ramp_zone, ocean, lines_ok, land_ok, crm)
    if args.work is not None:
        discard_state(args.work)
    else:
        shutil.rmtree(feat_dir, ignore_errors=True)
    log(f"done in {time.time() - _T0:.0f} s ({time.time() - t_dl:.0f} s after downloads)")


def tempfile_dir() -> str:
    import tempfile
    return tempfile.mkdtemp(prefix="realworld-features-")


def _json_default(o):
    if hasattr(o, "item"):
        return o.item()
    if hasattr(o, "tolist"):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(f"{type(o).__name__} is not JSON serialisable")


def discard_state(work_dir: Path) -> None:
    """Removes a bake's checkpoint from --work: the state file, the features and the kept mosaic, and the working
    arrays (*.dat)."""
    for p in [work_dir / "bake-state.json", work_dir / "after-sea.json", work_dir / "elev.snap"] + list(work_dir.glob("*.dat")):
        try:
            p.unlink()
        except FileNotFoundError:
            pass
    shutil.rmtree(work_dir / "features", ignore_errors=True)


def clean_staging(out_dir: Path) -> None:
    """Remove *.new and *.tmp files that an interrupted bake left behind (they are never read)."""
    for pat in ("*.new", "*.tmp"):
        for p in out_dir.glob(pat):
            try:
                p.unlink()
                log(f"  removed leftover {p.name} from an interrupted bake")
            except OSError:
                pass


def remove_unlisted(out_dir: Path, ext: str, entry: dict, lock_wait: float) -> None:
    """Remove `ext` files (.rwv, .rwk) that the new coverage.json entry does not list: left by an earlier, larger bake,
    the mod would still load them (it reads every such file in the folder) and verify.py would flag them."""
    keep = {e["name"] for e in entry.get("cells", [])}
    for old in sorted(out_dir.glob(f"*{ext}")):
        if old.stem not in keep:
            log(f"  removing stale {old.name} (not in this bake)")
            replace_when_free(None, old, lock_wait)


def kept_vegetation(out_dir: Path):
    """The coverage.json 'vegetation' entry of the bake already in the folder, limited to files that are still there
    with the recorded size (used when --no-vegetation leaves the .rwv files alone), or None."""
    return kept_entry(out_dir, "vegetation", ".rwv")


def kept_entry(out_dir: Path, key: str, ext: str):
    """A per-cell coverage.json entry ('vegetation', 'surface') of the bake already in the folder, limited to files that
    are still there with the recorded size, or None."""
    try:
        old = json.loads((out_dir / "coverage.json").read_text()).get(key)
    except (OSError, ValueError):
        return None
    if not old:
        return None
    cells = [e for e in old.get("cells", [])
             if (out_dir / f"{e['name']}{ext}").exists() and (out_dir / f"{e['name']}{ext}").stat().st_size == e["bytes"]]
    return dict(old, cells=cells) if cells else None


def vegetation_only(args, out_dir: Path, cache: Path, bounds) -> None:
    """--vegetation-only: write the .rwv files and the coverage.json entry, nothing else."""
    import shutil

    import vegetation
    cov_path = out_dir / "coverage.json"
    if not cov_path.exists():
        raise SystemExit(f"{cov_path} not found: bake the cells first (or drop --vegetation-only)")
    baked = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in out_dir.glob("*.rwv.new"):
        p.unlink(missing_ok=True)
    bak = cov_path.with_name("coverage.json.bak")
    if not bak.exists():
        shutil.copy2(cov_path, bak)
        log(f"  backed up {cov_path.name} as {bak.name}")
    # only the cells the bake has, as the full bake does (no files for the bounds' corners outside the coverage)
    have = {e["name"] for e in json.loads(cov_path.read_text()).get("cells", [])} or None
    entry = vegetation.bake_cells(bounds, cache, out_dir, baked, log=log, baker_version=BAKER_VERSION,
                                  replace=replace_when_free, lock_wait=args.lock_wait, only=have)
    cov = json.loads(cov_path.read_text())
    cov["vegetation"] = entry
    tmp = out_dir / "coverage.json.new"
    tmp.write_text(json.dumps(cov, indent=2))
    replace_when_free(tmp, cov_path, args.lock_wait)
    remove_unlisted(out_dir, ".rwv", entry, args.lock_wait)
    log(f"vegetation: {len(entry['cells'])} cell(s) written to {out_dir}")


def climate_only(args, out_dir: Path, cache: Path, bounds) -> None:
    """--climate-only: write the .rwk files and the coverage.json entry, nothing else."""
    import shutil

    import climate
    cov_path = out_dir / "coverage.json"
    if not cov_path.exists():
        raise SystemExit(f"{cov_path} not found: bake the cells first (or drop --climate-only)")
    baked = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    bak = cov_path.with_name("coverage.json.bak")
    if not bak.exists():
        shutil.copy2(cov_path, bak)
        log(f"  backed up {cov_path.name} as {bak.name}")
    # only the cells the bake has (as the full bake does): none for the corners of the bounds outside the coverage
    have = {e["name"] for e in json.loads(cov_path.read_text()).get("cells", [])} or None
    entry = climate.bake_cells(bounds, cache, out_dir, baked, log=log, baker_version=BAKER_VERSION,
                               replace=replace_when_free, lock_wait=args.lock_wait, only=have)
    cov = json.loads(cov_path.read_text())
    cov["climate"] = entry
    tmp = out_dir / "coverage.json.new"
    tmp.write_text(json.dumps(cov, indent=2))
    replace_when_free(tmp, cov_path, args.lock_wait)
    remove_unlisted(out_dir, ".rwk", entry, args.lock_wait)
    log(f"climate: {len(entry['cells'])} cell(s) written to {out_dir}; {entry['citation']}")


def fill_voids_inland(e, ocean, block: int = 4096) -> int:
    """Inland nodata (NaN, not open sea) takes its nearest sample's value (open sea counting as 0 m), found in a
    padded block that grows until every hole in it has a neighbour. `ocean` None: no open sea in `e`."""
    H, W = e.shape
    n = 0
    for r0, r1, c0, c1 in blocks(H, W, block):
        holes = np.isnan(e[r0:r1, c0:c1])
        if ocean is not None:
            holes &= ~ocean[r0:r1, c0:c1]
        if not holes.any():
            continue
        pad = 256
        while True:
            R0, R1, C0, C1 = max(r0 - pad, 0), min(r1 + pad, H), max(c0 - pad, 0), min(c1 + pad, W)
            tmp = np.array(e[R0:R1, C0:C1])
            if ocean is not None:
                tmp[ocean[R0:R1, C0:C1]] = 0.0
            nan = np.isnan(tmp)
            whole = R0 == 0 and C0 == 0 and R1 == H and C1 == W
            if (~nan).any() or whole:
                break
            pad *= 4
        if nan.all():
            continue
        idx = ndimage.distance_transform_edt(nan, return_distances=False, return_indices=True)
        core = (slice(r0 - R0, r1 - R0), slice(c0 - C0, c1 - C0))
        blk = np.array(e[r0:r1, c0:c1])
        blk[holes] = tmp[idx[0][core][holes], idx[1][core][holes]]
        e[r0:r1, c0:c1] = blk
        n += int(holes.sum())
    if n:
        log(f"filled {n} inland nodata samples from their nearest neighbours")
    return n


def replace_when_free(src: Path | None, dst: Path, wait_s: float) -> None:
    """os.replace (or delete, if src is None), retrying while Windows reports
    the target as in use."""
    if src is not None and not src.exists() and dst.exists():
        return   # moved already, by a bake that stopped part way through its swaps
    t0 = time.time()
    warned = False
    while True:
        try:
            if src is None:
                dst.unlink()
            else:
                os.replace(src, dst)
            return
        except PermissionError:
            if time.time() - t0 > wait_s:
                raise SystemExit(f"{dst} is still in use after {wait_s:.0f} s; close the "
                                 f"program using it and bake again ({src} is left in place)")
            if not warned:
                log(f"  {dst.name} is in use by another program (a running game server?); "
                    f"waiting up to {wait_s:.0f} s")
                warned = True
            time.sleep(2)


def write_cell_threaded(path, header, layers: dict, level):
    """rwc.write_cell with tiles compressed in parallel (zlib releases the GIL)."""
    import zlib
    ts, tps = TILE, TILES_PER_SIDE
    keys = [(name, tr, tc) for name in layers for tr in range(tps) for tc in range(tps)]

    def comp(k):
        name, tr, tc = k
        t = layers[name][tr * ts:(tr + 1) * ts, tc * ts:(tc + 1) * ts]
        if np.all(t == NODATA):
            return None
        return zlib.compress(np.ascontiguousarray(t, dtype="<i2").tobytes(), level)

    with cf.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
        blobs = dict(zip(keys, ex.map(comp, keys)))
    return rwc.write_cell(path, header, layers, precompressed=blobs)


def check_cell(path: Path, layers: dict) -> None:
    with rwc.Cell(path) as c:
        for name, arr in layers.items():
            back = c.read_all_raw(name)
            if not np.array_equal(back, arr):
                bad = np.argwhere(back != arr)
                raise SystemExit(f"{path.name} {name}: {len(bad)} samples differ after re-read, "
                                 f"first at {bad[0]}")


if __name__ == "__main__":
    main()
