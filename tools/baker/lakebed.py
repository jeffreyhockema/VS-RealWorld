"""Lake beds from published bathymetry: a post-bake step that replaces the baker's synthetic lake bed (at most 10 m
deep) with a surveyed one, in the `elev` layer of the .rwc cells (docs/FORMAT.md "Lake beds from bathymetry").

    python tools/baker/lakebed.py CELLS [--cache DIR] [--table tools/baker/lake-bathymetry.json] [--only crater-lake]

The lakes are listed in lake-bathymetry.json: name, the survey's grid (an ArcInfo GRID or any raster rasterio reads,
downloaded whole from the publisher when missing, never queried by bbox or point), the lake level the survey's
elevations were computed against, citation, licence and bbox. Crater Lake is USGS Digital Data Series 72 (Gardner and
Dartnell 2001, DOI 10.3133/ds72): a 2000 multibeam survey, 2 m, UTM 10N, 1289.1 to 1881.0 m for an assumed level of
1882.6 m (the datum is unnamed), so the lake is 593.5 m deep at most. Other lakes with a published grid go in the table.

Method, per cell under a lake's bbox:

1. The lake is the `wsurf` water in the bbox whose surface is within levelToleranceM of the median (the rim's ponds
   are not), in the connected pieces (8-neighbour) that hold surveyed samples.
2. The survey is resampled to the 10 m lat/lon grid by area averaging over each sample (GDAL `average`, from UTM).
   A sample counts as surveyed when at least half of its footprint has data.
3. Depth = the survey's assumed level - the surveyed elevation, so the datum does not matter. The new bed is the baked
   water surface at the sample less that depth, and never above the existing baked bed or above surface - 1 m.
4. Where the survey has no data (a multibeam boat misses the shallowest metres), the existing bed stays; within
   blendM (40 m) of such water the surveyed bed is eased in by a smoothstep from the existing bed, so there is no
   step. Where the survey runs to the shore, the bed follows it: the shore is a cliff there, as in life.
5. Only the 540 x 540 tiles that change are re-encoded; the file's other tiles keep their zlib bytes, so tiles away
   from the lake are byte-identical. Written to a .new file and moved into place; the cell's bytes and sha256
   (and elevMin) in coverage.json are updated, and `lakeBathymetry: [{name, citation, licence, cells}]` added.

Idempotent: the header gets `lakebedVersion: {"<lake id>": "<version>"}` and the citation joins `sources`. A cell
that already has a lake's id is skipped (the bed there is no longer the baker's synthetic one); a fresh bake drops
the field and starts over. The result is deterministic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import shutil
import tarfile
import time
import urllib.request
import zlib
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import rwc  # noqa: E402
from grid import cell_name  # noqa: E402

SPD = 10800
TILE = 540
SCALE = 0.25
NODATA = -32768
MIN_FRACTION = 0.5          # a sample is surveyed when this share of its footprint has data
MIN_DEPTH_M = 1.0           # the bed is never closer than this to the surface
M_PER_DEG = 111_320.0       # metres per degree of latitude (blend distances only)
TABLE = HERE / "lake-bathymetry.json"


# ------------------------------------------------------------------ the survey

def fetch_grid(lake: dict, cache: Path, log=print) -> Path:
    """The folder of the survey's grid in the cache; downloads and unpacks the whole published file when missing.
    The archive is untrusted data: unpacked into its own folder with the tar 'data' filter, nothing is run."""
    base = cache / lake["dir"]
    grid = base / lake["grid"]
    if (grid / "hdr.adf").exists() or (grid.is_file()):
        return grid
    base.mkdir(parents=True, exist_ok=True)
    arc = base / lake["archive"]
    if not arc.exists():
        log(f"  downloading {lake['url']}")
        tmp = arc.with_name(arc.name + ".part")
        req = urllib.request.Request(lake["url"], headers={"User-Agent": "realworld-baker"})
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        tmp.replace(arc)
    # into a fresh folder, moved into place only once whole: an interrupted unpack must not pass for a complete grid
    part = base / "x.part"
    if part.exists():
        shutil.rmtree(part)
    with tarfile.open(arc) as t:
        t.extractall(part, filter="data")
    if (base / "x").exists():
        shutil.rmtree(base / "x")
    part.replace(base / "x")
    return grid


def resample(lake: dict, grid: Path, west: float, north: float, rows: int, cols: int):
    """The survey's depths (m below its assumed level) and the share of each sample's footprint with data, on the
    window of the 10 m lat/lon grid whose north-west corner is (north, west). Area average from the survey's CRS."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import Affine
    from rasterio.warp import reproject
    dst_t = Affine(1 / SPD, 0, west, 0, -1 / SPD, north)
    with rasterio.open(grid) as d:
        src = d.read(1).astype(np.float32)
        nod = d.nodata
        valid = np.isfinite(src) if nod is None else (np.isfinite(src) & (src != np.float32(nod)))
        z = np.full((rows, cols), np.nan, np.float32)
        reproject(src, z, src_transform=d.transform, src_crs=d.crs, src_nodata=nod,
                  dst_transform=dst_t, dst_crs="EPSG:4326", dst_nodata=np.nan, resampling=Resampling.average)
        frac = np.zeros((rows, cols), np.float32)
        reproject(valid.astype(np.float32), frac, src_transform=d.transform, src_crs=d.crs,
                  dst_transform=dst_t, dst_crs="EPSG:4326", dst_nodata=0.0, init_dest_nodata=True,
                  resampling=Resampling.average)
    depth = np.float32(lake["assumedLevelM"]) - z
    ok = np.isfinite(depth) & (frac >= MIN_FRACTION)
    depth[~ok] = np.nan
    return np.maximum(depth, 0, where=ok, out=depth), frac


# ------------------------------------------------------------------ the bed

def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def new_bed(el, ws, depth, lake, lat_mid, stats):
    """The new elev window (stored int16) from the baked elev and wsurf windows (stored int16) and the survey's
    depths on the same grid (NaN where unsurveyed). Returns it, or None when the window holds none of the lake."""
    surveyed = np.isfinite(depth)
    water = ws != NODATA
    s = ws.astype(np.float64) * SCALE
    # the lake: water whose surface is near the surveyed water's median, in the pieces that hold surveyed samples
    on = water & surveyed
    if not on.any():
        return None
    level = float(np.median(s[on]))
    near = water & (np.abs(s - level) <= lake.get("levelToleranceM", 5.0))
    lab, n = ndimage.label(near, structure=np.ones((3, 3), bool))
    keep = np.unique(lab[near & surveyed])
    lake_m = np.isin(lab, keep[keep > 0]) & (el != NODATA)
    if not lake_m.any():
        return None
    # distance (m) to the nearest unsurveyed sample of the lake, for the blend
    dy = M_PER_DEG / SPD
    dx = dy * math.cos(math.radians(lat_mid))
    gap = lake_m & ~surveyed
    if gap.any():
        dist = ndimage.distance_transform_edt(~gap, sampling=(dy, dx))
        w = smoothstep(dist / lake.get("blendM", 40.0))
    else:
        w = np.ones(el.shape)
    e = el.astype(np.float64) * SCALE
    target = np.minimum(s - np.where(surveyed, depth, 0.0), s - MIN_DEPTH_M)
    use = lake_m & surveyed
    stats["surveyed"] = stats.get("surveyed", 0) + int(use.sum())
    stats["lake"] = stats.get("lake", 0) + int(lake_m.sum())
    stats["unsurveyed"] = stats.get("unsurveyed", 0) + int((lake_m & ~surveyed).sum())
    # never above the existing bed
    stats["heldByBaked"] = stats.get("heldByBaked", 0) + int((use & (target > e)).sum())
    target = np.minimum(target, e)
    bed = np.where(use, e + w * (target - e), e)
    bed = np.minimum(bed, np.where(lake_m, s - MIN_DEPTH_M, np.inf))
    bed = np.minimum(bed, e)
    out = el.copy()
    new = np.rint(bed / SCALE).astype(np.int32)
    ch = lake_m & (new < el)
    out[ch] = new[ch].astype(np.int16)
    stats["changed"] = stats.get("changed", 0) + int(ch.sum())
    if ch.any():
        stats["maxDepth"] = max(stats.get("maxDepth", 0.0), float((s - out.astype(np.float64) * SCALE)[ch].max()))
        stats["maxDepthSurvey"] = max(stats.get("maxDepthSurvey", 0.0), float(depth[use].max()))
    return out


# ------------------------------------------------------------------ cells

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def _replace(src: Path, dst: Path, tries: int = 20):
    for k in range(tries):
        try:
            src.replace(dst)
            return
        except PermissionError:
            if k == tries - 1:
                raise
            time.sleep(1.0)


def _cells_under(bbox):
    s, w, n, e = bbox
    out = []
    for la in range(math.floor(s), math.ceil(n)):
        for lo in range(math.floor(w), math.ceil(e)):
            out.append((la, lo))
    return out


def apply_cell(path: Path, lake: dict, grid: Path, log=print, replace=None):
    """Apply one lake to one cell. Returns (stats, new cell header) or None when nothing was done."""
    c = rwc.Cell(path)
    try:
        h = c.header
        done = h.get("lakebedVersion", {})
        if lake["id"] in done:
            log(f"  {path.name}: {lake['name']} already applied (version {done[lake['id']]}); skipped")
            return None
        lat0, lon0 = c.lat0, c.lon0
        s, w, n, e = lake["bbox"]
        i0 = max(0, math.floor((lat0 + 1 - n) * SPD))
        i1 = min(SPD, math.ceil((lat0 + 1 - s) * SPD))
        j0 = max(0, math.floor((w - lon0) * SPD))
        j1 = min(SPD, math.ceil((e - lon0) * SPD))
        if i1 <= i0 or j1 <= j0:
            return None
        tr0, tr1 = i0 // TILE, (i1 - 1) // TILE
        tc0, tc1 = j0 // TILE, (j1 - 1) // TILE
        rows, cols = (tr1 - tr0 + 1) * TILE, (tc1 - tc0 + 1) * TILE
        ro, co = tr0 * TILE, tc0 * TILE
        el = np.full((rows, cols), NODATA, np.int16)
        ws = np.full((rows, cols), NODATA, np.int16)
        for tr in range(tr0, tr1 + 1):
            for tc in range(tc0, tc1 + 1):
                el[(tr - tr0) * TILE:(tr - tr0 + 1) * TILE, (tc - tc0) * TILE:(tc - tc0 + 1) * TILE] = c.tile_raw(tr, tc, "elev")
                ws[(tr - tr0) * TILE:(tr - tr0 + 1) * TILE, (tc - tc0) * TILE:(tc - tc0 + 1) * TILE] = c.tile_raw(tr, tc, "wsurf")
        # only the bbox itself may change (the tile padding is other ground)
        box = np.zeros((rows, cols), bool)
        box[i0 - ro:i1 - ro, j0 - co:j1 - co] = True
        ws_in = np.where(box, ws, np.int16(NODATA))
        depth, _ = resample(lake, grid, lon0 + co / SPD, lat0 + 1 - ro / SPD, rows, cols)
        stats: dict = {}
        out = new_bed(el, ws_in, depth, lake, lat0 + 0.5, stats)
        if out is None or not stats.get("changed"):
            log(f"  {path.name}: no {lake['name']} water with survey here")
            return None
        # re-encode only the tiles that change; the others keep their zlib bytes
        pre = {}
        tiles = 0
        for layer, (meta, ents) in c.layers.items():
            for tr in range(c.tps):
                for tc in range(c.tps):
                    off, ln = ents[tr * c.tps + tc]
                    blob = None
                    if layer == "elev" and tr0 <= tr <= tr1 and tc0 <= tc <= tc1:
                        a, b = (tr - tr0) * TILE, (tc - tc0) * TILE
                        new_t = out[a:a + TILE, b:b + TILE]
                        if not np.array_equal(new_t, el[a:a + TILE, b:b + TILE]):
                            blob = zlib.compress(np.ascontiguousarray(new_t, dtype="<i2").tobytes(), 6)
                            tiles += 1
                            pre[(layer, tr, tc)] = blob
                            continue
                    if ln:
                        c._f.seek(off)
                        blob = c._f.read(ln)
                    pre[(layer, tr, tc)] = blob
        stats["tiles"] = tiles
        header = json.loads(json.dumps(h))
        header["lakebedVersion"] = {**done, lake["id"]: lake["version"]}
        note = f"Lake bed, {lake['name']}: {lake['citation']} ({lake['licence']})"
        if note not in header["sources"]:
            header["sources"].append(note)
        elev_min = float(out[out != NODATA].min()) * SCALE
        new = path.with_name(path.name + ".new")
        size = rwc.write_cell(new, header, {l["name"]: None for l in h["layers"]}, precompressed=pre)
    finally:
        c.close()
    (replace or _replace)(new, path)
    stats["bytes"] = size
    stats["elevMin"] = elev_min
    return stats


def bake(folder: Path, cache: Path, entries: dict, table: Path = TABLE, only=None, log=print, replace=None):
    """Apply the table's lakes to the cells of `folder` that `entries` (cell name -> its coverage.json entry) lists,
    updating each changed entry's bytes, sha256 and elevMin in place. `replace(src, dst)` moves a staged file into
    place (default: retry while a program holds it). Returns (the `lakeBathymetry` records of the lakes applied here,
    the lowest elevation of the cells changed or None)."""
    folder = Path(folder)
    lakes = json.loads(Path(table).read_text())["lakes"]
    records = []
    elev_min = None
    for lake in lakes:
        if only and lake["id"] not in only:
            continue
        names = [cell_name(la, lo) for la, lo in _cells_under(lake["bbox"])]
        names = [n for n in names if (folder / f"{n}.rwc").exists() and n in entries]
        if not names:
            log(f"lakebed: {lake['name']}: none of its cells are in {folder}")
            continue
        grid = None
        applied = []
        for name in names:
            path = folder / f"{name}.rwc"
            with rwc.Cell(path) as c0:
                if lake["id"] in c0.header.get("lakebedVersion", {}):
                    log(f"  {name}: {lake['name']} already applied; skipped")
                    applied.append(name)
                    continue
            if grid is None:
                grid = fetch_grid(lake, cache, log=log)
            t0 = time.time()
            st = apply_cell(path, lake, grid, log=log, replace=replace)
            if st is None:
                continue
            applied.append(name)
            ent = entries[name]
            ent["bytes"] = st["bytes"]
            ent["sha256"] = sha256_file(path)
            ent["elevMin"] = min(ent.get("elevMin", 1e9), st["elevMin"])
            elev_min = st["elevMin"] if elev_min is None else min(elev_min, st["elevMin"])
            log(f"  {name}: {lake['name']}: {st['changed']} samples lowered in {st['tiles']} tiles "
                f"({st['surveyed']} surveyed, {st['unsurveyed']} not, {st['heldByBaked']} held by the baked bed), "
                f"deepest {st['maxDepth']:.1f} m (survey {st['maxDepthSurvey']:.1f} m), {time.time() - t0:.0f} s")
        if applied:
            records.append({"name": lake["name"], "citation": lake["citation"], "licence": lake["licence"],
                            "cells": sorted(applied)})
    return records, elev_min


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--cache", type=Path, default=None, help="source cache (default: the baker's)")
    ap.add_argument("--table", type=Path, default=TABLE, help="the table of lakes (default: lake-bathymetry.json)")
    ap.add_argument("--only", nargs="*", help="only these lake ids")
    args = ap.parse_args(argv)
    if args.cache is None:
        import source_3dep
        args.cache = source_3dep.default_cache_dir()
    folder = args.cells
    cov_path = folder / "coverage.json"
    cov = json.loads(cov_path.read_text())
    entries = {e["name"]: e for e in cov["cells"]}
    records, elev_min = bake(folder, args.cache, entries, args.table, args.only)
    if elev_min is not None:
        cov["elevMin"] = min(cov.get("elevMin", 1e9), elev_min)
    if records:
        names = {r["name"] for r in records}
        others = [r for r in cov.get("lakeBathymetry", []) if r["name"] not in names]
        cov["lakeBathymetry"] = sorted(others + records, key=lambda r: r["name"])
        tmp = cov_path.with_name("coverage.json.new")
        tmp.write_text(json.dumps(cov, indent=2))
        _replace(tmp, cov_path)
    print("lakebed: done")


if __name__ == "__main__":
    main()
