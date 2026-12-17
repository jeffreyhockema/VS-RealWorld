"""Inland basins below sea level that the sea does not reach (docs/FORMAT.md "Basins"): <cell>.rwn beside its cells.

    python tools/baker/basins.py CELLS [--cache DIR] [--pool 6] [--ramp-m 1500] [--no-land-test]

The mod floods ground below the sea's surface with salt water at sea level. That is right for the diked tidal lowlands of
Oregon and Washington (the world is about 100 years after people, and failed levees let the tide back in) but not for
Death Valley (Badwater, -86 m) or the Salton Sea basin (the Imperial and Coachella valleys, down to about -70 m): those
lie below sea level and the sea never reached them. The rule this step implements:

    ground below sea level floods only where it joins the open sea through ground or water no higher than +5 m
    (the baker's tidal rule, water.py TIDAL_SURF_MAX); everything else below sea level stays as it is.

This step finds the ground that does NOT join it and marks it. A mark means "no sea fill here": dry ground stays dry at
its real height, and a lake (wsurf) keeps its own surface. A folder without the marks (any older bake) floods as before.

Method (all of it on the folder's own cells; nothing is read from another bake)
1. Each cell's elev (and wsurf, where there is water: a place's height is the higher of the two) is min-pooled over
   POOL x POOL samples (6 x 6: 1,800 per degree, about 60 m), nodata marked. Min-pooling can only join places, never
   separate them, so a narrow ridge (under about 60 m) is missed and the place keeps flooding: the error is always the
   old behaviour. Pooling is what lets a whole state (a few hundred million blocks) be labelled in one pass, across
   cell borders, in a few GB.
2. Passable blocks are those at most SEA_MAX_M (+5 m) high. Blocks outside the coverage (nodata) are the open sea where
   Natural Earth / the Census say it is water, and are the seeds; 8-connected passable blocks that touch a seed are
   connected to the sea.
3. The bake's edge ramp is not real ground. Within ramp-m of the coverage's edge the baker slopes land down to the open
   sea depth, so an inland edge (the Mexican border, Nevada, Idaho) would be a continuous strip of "low ground" joining
   every low place along the border to the Pacific. Land (US states and Canada/Mexico, Natural Earth) within the ramp
   distance of the edge is therefore neither passable nor a seed, and never marked: it floods as it did. Water within
   the ramp (the sea off the coast) stays passable. --no-land-test turns this off (every edge is open sea).
4. Blocks that are below sea level (<= BELOW_M, a margin over the world's sea datum), passable and not connected are
   marked, and the mark grows by one block over ground that is not connected sea (a column's ground is interpolated
   between samples). Marks go to <cell>.rwn at 3,600 per degree (RWV1, value 1); cells without any get no file.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import rwc  # noqa: E402
from grid import parse_cell_name  # noqa: E402
from vegetation import sha256_file, write_rwv  # noqa: E402

VERSION = "1.0"
SEA_MAX_M = 5.0          # water.py TIDAL_SURF_MAX: ground or water higher than this is above the tide
BELOW_M = 2.0            # marks cover ground up to here: over the sea datum (1.6 m) + a quarter metre, so no margin is lost
RAMP_M = 1500.0          # bake.py --ramp-m default
POOL = 6
OUT_SPD = 3600           # the mark files' grid (the .rwv layout: tiles of 360)
OUT_TILE = 360
EARTH_RADIUS_M = 6371008.8
NODATA_Q = -32768
SENTINEL = 32767         # nodata while pooling (never the minimum of anything real)
MIN_REPORT_BLOCKS = 12   # a basin of at least this many pooled blocks (about 0.05 km2 at 60 m) is listed
VALUES = "1: ground below sea level that the open sea does not reach (no sea fill; its lakes keep their own surface); 0: not marked"


# ------------------------------------------------------------------ reading

def _quarter(raw: np.ndarray, layer: dict) -> np.ndarray:
    """A layer's stored values as int16 quarter metres (the elev and wsurf layers are stored so; anything else is converted)."""
    if layer.get("scale") == 0.25 and layer.get("offset", 0) == 0:
        return raw
    v = raw.astype(np.float64) * layer["scale"] + layer.get("offset", 0)
    out = np.clip(np.round(v * 4), -32767, 32766).astype(np.int16)
    out[raw == layer["nodata"]] = NODATA_Q
    return out


def pool_cell(path: Path, pool: int, below_q: int):
    """One cell, pooled: (blocks' minimum height in quarter metres, nodata flags, samples <= below_q, samples <= 0 m)."""
    with rwc.Cell(path) as c:
        spd = c.spd
        if spd % pool:
            raise SystemExit(f"{path.name}: {spd} samples per degree is not a multiple of --pool {pool}")
        n = spd // pool
        elev = c.read_all_raw("elev")
        nod = elev == c.layers["elev"][0]["nodata"]
        elev = _quarter(elev, c.layers["elev"][0])
        eff = elev
        if "wsurf" in c.layers:
            w = c.read_all_raw("wsurf")
            wmeta = c.layers["wsurf"][0]
            has = w != wmeta["nodata"]
            if has.any():
                w = _quarter(w, wmeta)
                eff = np.where(has & (w > elev), w, elev)
            del w, has
    valid = ~nod
    cnt_b = (valid & (eff <= below_q)).reshape(n, pool, n, pool).sum(axis=(1, 3), dtype=np.uint8)
    cnt_0 = (valid & (eff <= 0)).reshape(n, pool, n, pool).sum(axis=(1, 3), dtype=np.uint8)
    e = np.where(nod, np.int16(SENTINEL), eff)
    blk = e.reshape(n, pool, n, pool).min(axis=(1, 3))
    nod_blk = nod.reshape(n, pool, n, pool).any(axis=(1, 3))
    blk[nod_blk] = SENTINEL
    return blk, nod_blk, cnt_b, cnt_0, spd


class Mosaic:
    """The folder's cells pooled onto one grid, with a cell's width of nodata all round (so the open sea past the
    outermost cells is nodata too)."""

    def __init__(self, names, n: int):
        cells = [parse_cell_name(x) for x in names]
        self.n = n
        self.lat_max = max(c[0] for c in cells) + 1          # north edge of the top cell
        self.lon_min = min(c[1] for c in cells)
        self.rows = (max(c[0] for c in cells) - min(c[0] for c in cells) + 3) * n
        self.cols = (max(c[1] for c in cells) - min(c[1] for c in cells) + 3) * n
        self.top = self.lat_max + 1                           # one cell of padding
        self.left = self.lon_min - 1
        self.eff = np.full((self.rows, self.cols), SENTINEL, dtype=np.int16)
        self.nod = np.ones((self.rows, self.cols), dtype=bool)
        self.cnt_b = np.zeros((self.rows, self.cols), dtype=np.uint8)
        self.cnt_0 = np.zeros((self.rows, self.cols), dtype=np.uint8)
        self.cells = cells

    def slot(self, lat0: int, lon0: int):
        r0 = (self.top - (lat0 + 1)) * self.n
        c0 = (lon0 - self.left) * self.n
        return slice(r0, r0 + self.n), slice(c0, c0 + self.n)

    def latlon(self, r: float, c: float):
        """Latitude and longitude of the centre of block row r, column c (fractions allowed)."""
        return self.top - (r + 0.5) / self.n, self.left + (c + 0.5) / self.n


def land_mask(mos: Mosaic, geom) -> np.ndarray:
    """Whether each block's centre is on land (the geometry: lon/lat polygons), cell by cell."""
    import rasterio.features
    import shapely
    from affine import Affine
    n = mos.n
    out = np.zeros((mos.rows, mos.cols), dtype=bool)
    # the outlines are far finer than a block (a few metres against about 60): simplify them once, or every cell clips
    # the whole of Canada and Mexico
    box = shapely.box(mos.left, mos.top - mos.rows // n, mos.left + mos.cols // n, mos.top)
    geom = shapely.simplify(shapely.clip_by_rect(geom, *box.bounds), 0.2 / n)
    for ri in range(mos.rows // n):
        for ci in range(mos.cols // n):
            lat1 = mos.top - ri
            lon0 = mos.left + ci
            g = shapely.clip_by_rect(geom, lon0, lat1 - 1, lon0 + 1, lat1)
            if g.is_empty:
                continue
            t = Affine(1 / n, 0, lon0, 0, -1 / n, lat1)
            out[ri * n:(ri + 1) * n, ci * n:(ci + 1) * n] = rasterio.features.rasterize(
                [(g, 1)], out_shape=(n, n), transform=t, fill=0, dtype="uint8").astype(bool)
    return out


# ------------------------------------------------------------------ the rule

def connected_to_sea(eff, nod, land, dy, dx, ramp_m, sea_max_q, log=print):
    """The rule's core on pooled arrays (quarter metres; nodata flags; land flags or None). Returns
    (passable, connected, ramp_land): passable blocks (high enough to carry the sea, outside the ramp's land), those joined
    to the open sea, and land inside the edge ramp (neither passable nor ever marked)."""
    from scipy import ndimage
    if land is None:
        ramp_land = np.zeros(eff.shape, dtype=bool)
        seed = nod.copy()
        passable = nod | (eff <= sea_max_q)
    else:
        near = ndimage.distance_transform_edt(~nod, sampling=(dy, dx)) <= ramp_m
        ramp_land = near & land & ~nod
        del near
        seed = nod & ~land
        passable = (~nod & (eff <= sea_max_q) & ~ramp_land) | seed
    lab, count = ndimage.label(passable, structure=np.ones((3, 3), dtype=bool))
    hit = np.unique(lab[seed])
    hit = hit[hit > 0]
    lut = np.zeros(count + 1, dtype=bool)
    lut[hit] = True
    connected = lut[lab]
    del lab
    log(f"  {count} passable region(s), {len(hit)} joined to the open sea")
    return passable, connected, ramp_land


def basin_marks(eff, nod, passable, connected, ramp_land, below_q):
    """(disconnected below-sea blocks, the marks: those grown by one block over anything that is not connected sea or ramp)."""
    from scipy import ndimage
    below = ~nod & (eff <= below_q)
    dis = passable & ~connected & below
    if not dis.any():
        return dis, dis
    grown = ndimage.binary_dilation(dis, structure=np.ones((3, 3), dtype=bool))
    marks = grown & ~(below & (connected | ramp_land)) & ~nod
    return dis, marks


def describe_basins(mos: Mosaic, dis, eff, cnt_0, dy, dx0, top=40):
    """The disconnected basins as {lat, lon, blocks, km2, minM, below0Samples}, the largest first."""
    from scipy import ndimage
    lab, count = ndimage.label(dis, structure=np.ones((3, 3), dtype=bool))
    if count == 0:
        return [], 0, 0
    sizes = np.bincount(lab.ravel(), minlength=count + 1)[1:]
    order = np.argsort(sizes)[::-1]
    keep = [int(i) + 1 for i in order[:top] if sizes[i] >= MIN_REPORT_BLOCKS]
    out = []
    if keep:
        mins = ndimage.minimum(eff, lab, keep)
        sums = ndimage.sum(cnt_0, lab, keep)
        coms = ndimage.center_of_mass(dis, lab, keep)
        for k, mn, s, com in zip(keep, mins, sums, coms):
            lat, lon = mos.latlon(com[0], com[1])
            km2 = float(sizes[k - 1]) * dy * dx0 * math.cos(math.radians(lat)) / 1e6
            out.append({"lat": round(lat, 4), "lon": round(lon, 4), "blocks": int(sizes[k - 1]), "km2": round(km2, 2),
                        "minM": round(float(mn) / 4, 2), "below0Samples": int(s)})
    return out, count, int((sizes >= MIN_REPORT_BLOCKS).sum())


# ------------------------------------------------------------------ the step

def run(folder: Path, cache: Path | None, pool: int = POOL, ramp_m: float = RAMP_M, land_test: bool = True,
        sea_max_m: float = SEA_MAX_M, below_m: float = BELOW_M, workers: int = 3, geom=None, log=print) -> dict:
    t0 = time.time()
    cov_path = folder / "coverage.json"
    cj = json.loads(cov_path.read_text())
    names = sorted(c["name"] for c in cj["cells"] if (folder / f"{c['name']}.rwc").exists())
    if not names:
        raise SystemExit(f"{folder}: no .rwc cells")
    below_q, sea_q = int(round(below_m * 4)), int(round(sea_max_m * 4))
    with rwc.Cell(folder / f"{names[0]}.rwc") as c0:
        spd = c0.spd
    n = spd // pool
    if OUT_SPD % n:
        raise SystemExit(f"--pool {pool} gives {n} blocks per degree, which does not divide {OUT_SPD}")
    mos = Mosaic(names, n)
    log(f"basins: {len(names)} cell(s), mosaic {mos.rows} x {mos.cols} blocks of {pool} samples")

    def load(name):
        lat0, lon0 = parse_cell_name(name)
        return name, lat0, lon0, pool_cell(folder / f"{name}.rwc", pool, below_q)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for name, lat0, lon0, (blk, nod, cb, c0_, cspd) in ex.map(load, names):
            if cspd != spd:
                raise SystemExit(f"{name}: {cspd} samples per degree, not {spd} as the others")
            rs, cs = mos.slot(lat0, lon0)
            mos.eff[rs, cs] = blk
            mos.nod[rs, cs] = nod
            mos.cnt_b[rs, cs] = cb
            mos.cnt_0[rs, cs] = c0_
    log(f"  read in {time.time() - t0:.0f} s")
    mid_lat = (mos.top - mos.rows / n / 2)
    dy = math.pi / 180 * EARTH_RADIUS_M / n
    dx = dy * math.cos(math.radians(mid_lat))
    land = None
    if land_test:
        if geom is None:
            geom = land_geometry(cache)
        land = land_mask(mos, geom)
        log(f"  land mask {time.time() - t0:.0f} s")
    passable, connected, ramp_land = connected_to_sea(mos.eff, mos.nod, land, dy, dx, ramp_m + 2 * dy, sea_q, log=log)
    del land
    dis, marks = basin_marks(mos.eff, mos.nod, passable, connected, ramp_land, below_q)
    del passable
    log(f"  {time.time() - t0:.0f} s")

    below = ~mos.nod & (mos.eff <= below_q)
    cb, c0 = mos.cnt_b, mos.cnt_0
    tot = lambda m, cnt: int(cnt[m].sum(dtype=np.int64))      # noqa: E731
    stats = {
        "belowSamples": tot(below, cb), "below0Samples": tot(~mos.nod, c0),
        "markedSamples": tot(dis, cb), "marked0Samples": tot(dis, c0),
        "floodSamples": tot(below & connected, cb), "flood0Samples": tot(connected & ~mos.nod, c0),
        "rampSamples": tot(below & ramp_land, cb), "ramp0Samples": tot(ramp_land, c0),
        "markedBlocks": int(dis.sum()),
    }
    # (belowSamples: samples at or under BELOW_M; below0Samples: at or under 0 m; the rest as their names say)
    listing, nbasins, nbig = describe_basins(mos, dis, mos.eff, c0, dy, dy)
    stats["basins"] = nbasins
    stats["basinsListed"] = len(listing)
    del connected, ramp_land, dis, below

    # the marks, per cell, on the 3,600 per degree grid
    rep = OUT_SPD // n
    baked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    files = []
    for name in names:
        lat0, lon0 = parse_cell_name(name)
        rs, cs = mos.slot(lat0, lon0)
        m = marks[rs, cs]
        p = folder / f"{name}.rwn"
        if not m.any():
            if p.exists():
                p.unlink()
            continue
        arr = np.repeat(np.repeat(m.astype(np.uint8), rep, axis=0), rep, axis=1)
        header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": OUT_SPD, "tileSize": OUT_TILE,
                  "tilesPerSide": OUT_SPD // OUT_TILE, "nodata": 0, "values": VALUES, "basinsVersion": VERSION,
                  "poolSamples": pool, "seaMaxM": sea_max_m, "belowM": below_m, "baked": baked,
                  "sources": ["derived from this bake's own elev and wsurf layers"]}
        size = write_rwv(p, header, arr, tile=OUT_TILE)
        files.append({"name": name, "bytes": size, "sha256": sha256_file(p), "samples": int(arr.sum(dtype=np.int64))})
    for p in folder.glob("*.rwn"):
        if p.stem not in {f["name"] for f in files}:
            p.unlink()
    cj = json.loads(cov_path.read_text())
    cj["basins"] = {"cells": files, "samplesPerDegree": OUT_SPD, "values": VALUES, "basinsVersion": VERSION,
                    "seaMaxM": sea_max_m, "belowM": below_m, "poolSamples": pool, "rampM": ramp_m,
                    "landTest": bool(land_test), "stats": stats, "largest": listing}
    tmp = cov_path.with_name("coverage.json.new")
    tmp.write_text(json.dumps(cj, indent=1))
    tmp.replace(cov_path)
    log(f"basins: {len(files)} file(s), {stats['markedSamples']} of {stats['belowSamples']} samples at or under "
        f"{below_m:g} m marked dry ({stats['floodSamples']} flood, {stats['rampSamples']} in the edge ramp), "
        f"{nbasins} basin(s), {time.time() - t0:.0f} s")
    return {"files": files, "stats": stats, "largest": listing}


def land_geometry(cache: Path | None):
    """US states plus Canada and Mexico: lon/lat polygons of the land around the coverage."""
    import shapely
    import source_3dep
    import source_census
    cache = cache or source_3dep.default_cache_dir()
    us = shapely.union_all([g for _n, g in source_census.all_states(cache)])
    return shapely.union_all([us, source_census.foreign_land(cache)])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--pool", type=int, default=POOL, help=f"samples pooled per block side (default {POOL}; 3 for a small bake)")
    ap.add_argument("--ramp-m", type=float, default=RAMP_M, help="the bake's edge ramp (bake.py --ramp-m; default 1500)")
    ap.add_argument("--no-land-test", action="store_true",
                    help="every coverage edge is open sea (without it, land inside the ramp does not carry the sea)")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args(argv)
    if not 1 <= args.pool <= 15:
        # the per-block counts are uint8: pool*pool samples must stay under 256
        ap.error("--pool must be 1 to 15")
    run(args.cells, args.cache, pool=args.pool, ramp_m=args.ramp_m, land_test=not args.no_land_test, workers=args.workers)


if __name__ == "__main__":
    main()
