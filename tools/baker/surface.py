"""Coastal surface: open sand and bare rock on the sea coast, from ESA WorldCover and the baked DEM. One uint8 per
1/10800 degree sample (the cells' own grid) in <cell>.rws, in the .rwv layout (docs/FORMAT.md "Surface").

    python tools/baker/surface.py CELLS [--cache DIR]   # (re)write the .rws files of a bake folder and its coverage.json entry

bake.py runs it after the cells are in place. Without it the mod puts vanilla's soil everywhere, so beaches were grass
and forest and sea stacks grassy hills.

Values: 0 nothing (vanilla's soil), 1 SAND (open beach and dune sand: no trees or shrubs), 2 ROCK (bare rock: sea
cliffs, wave-cut rock, the sides of sea stacks), 3 ROCKTOP (the flat top of a sea stack: soil and grass, no trees or
shrubs), 4 AWASH (a speck of surf the DEM took for land: the mod puts the sea over it), 5 SHORE_SAND and 6 SHORE_ROCK
(sand and rock within TIDE_M of the sea and no higher than TIDE_TOP_M: the foreshore, where the mod puts wet sand,
barnacles and tide pools between the sea's surface and high water).

The rules (checked against Sentinel-2 imagery at Heceta Head, Yachats, Seal Rock and the dunes south of Heceta Head,
2026-12-07; docs/FORMAT.md "Surface"):

- Only within ZONE_M of the real sea. The sea is the baked sea (ground below the sea surface, or tidal water) where
  WorldCover sees water too, so the coverage's own edge ramp inland (sea in the game, land on the map) is not a coast,
  and not within EDGE_M of the coverage's outside (where the ramp meets a lake or river that WorldCover shows, it would
  pass for a coast; offshore the coverage ends 15 km out, far from any shore).
- Tidal rivers and narrow bays (the Columbia up to Portland, the Willamette, Yaquina Bay) are sea in the game but no
  coast: there only the shore strip counts. Bare ground further back, and sea stacks, count only near open water
  (sea at least OPEN_M from any land: the ocean and the wide Columbia mouth), or Portland's port lots and gravel
  yards would be dunes and the Columbia's islands sea stacks.
- WorldCover "bare / sparse vegetation" is sand, unless it is steeper than a dune stands (BARE_ROCK_SLOPE) or high
  (above SAND_TOP_M: a slide scar, not a dune), or rough (ROUGH_M of local relief) on the shore itself (wave-cut rock;
  dunes are as rough but stand back from the shore): then rock.
- The shore strip (within SHORE_M of the sea, up to SHORE_TOP_M high) that WorldCover calls water is the wet beach, or
  rock where it is rough: 3DEP has it as land, WorldCover as surf.
- Sea cliffs: within SHORE_M of the sea, steeper than CLIFF_SLOPE and not tree-covered: rock.
- Sea stacks: land cut off by the sea, up to ISLE_MAX_M2 and at least ISLE_MIN_TOP_M high, and rocks of that size
  standing ISLE_MIN_TOP_M above a STACK_BASE_M shelf with the sea near most of their foot: rock where steeper than
  ROCKTOP_SLOPE, ROCKTOP where flatter. Smaller land cut off by the sea near open water (up to ISLET_MAX_M2, any
  height) is rock within ISLET_ROCK_M of other rock.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import rwc  # noqa: E402
import source_worldcover as wcov  # noqa: E402
from grid import cell_name  # noqa: E402
from vegetation import write_rwv, sha256_file  # noqa: E402

SPD = 10800
TILE = 540
MARGIN = 900                # samples read around a cell (~6.5 km east-west): more than ZONE_M, so the open water of a coast
                            # just past a cell's edge is in its window
EXT = ".rws"
MAGIC_NOTE = "RWV1 layout (docs/FORMAT.md)"
NONE, SAND, ROCK, ROCKTOP, AWASH, SHORE_SAND, SHORE_ROCK = 0, 1, 2, 3, 4, 5, 6
CLASSES = {SAND: "sand", ROCK: "rock", ROCKTOP: "rocktop", AWASH: "awash", SHORE_SAND: "shoresand",
           SHORE_ROCK: "shorerock"}
VERSION = "1.5"

SEA_SURFACE_M = 1.6         # the mod's sea surface in new worlds, mid to high tide (FORMAT.md "Sea level")
SALT_MAX_M = 2.1            # a water area at or below this is tidal: the sea's surface + 0.5 m (FORMAT.md "Salt water")
ZONE_M = 5000.0             # coastal rules only this close to the sea (the Oregon Dunes reach ~4 km inland)
EDGE_M = 2500.0             # sea this close to the outside of the coverage is the edge ramp (1500 m), not a coast
OPEN_M = 1500.0             # sea this far from any land is open water (the ocean, the Columbia's mouth; not a river)
STACK_OPEN_M = 1000.0       # a sea stack is no further than this from open water (past OPEN_M)
SHORE_M = 300.0             # the shore strip and sea cliffs
SHORE_TOP_M = 6.0           # the wet beach is no higher than this
ROUGH_M = 0.9               # local relief (std over 5 x 5 samples) of wave-cut rock; beaches and dunes are smoother
BARE_ROCK_SLOPE = 40.0      # bare ground steeper than a dune's slip face (sand stands at ~33 degrees; 10 m samples)
SAND_TOP_M = 100.0          # bare ground above this is a scar or outcrop, not a dune
CLIFF_SLOPE = 40.0
ISLE_MAX_M2 = 200_000.0     # 20 ha: sea stacks and rocks, not islands with forests
ISLE_MIN_TOP_M = 4.0        # lower than this it is a sand bar or reef
ROCKTOP_SLOPE = 25.0
ISLET_MAX_M2 = 5_000.0      # land cut off by the sea up to this size, near open water and rock, is rock whatever its height
ISLET_ROCK_M = 150.0
TIDE_M = 150.0              # sand and rock this close to the sea and no higher than TIDE_TOP_M may be in reach of the
TIDE_TOP_M = 4.0            # tide (mean higher high water +2.3 m NAVD88, and the waves' run-up): the mod checks the height
WASH_TREE_TOP_M = 4.0       # in that reach, ground this low is washed even where WorldCover sees trees: its 10 m pixels
                            # at a forested headland's foot take in the lidar's low rock shelf, and no tree grows in the
                            # surf (mean higher high water +2.3 m)
TIDE_OPEN_M = 500.0         # other ground in that reach this close to open water is beach too (no grass where the
                            # surf washes; an estuary's salt marsh, further from open water, keeps its plants)
AWASH_MAX_SAMPLES = 4       # specks of surf: land cut off by the sea this small (a few 10 m samples), ...
AWASH_TOP_M = 3.0           # ...no higher than this, that WorldCover sees as water (lidar on breaking waves)
STACK_BASE_M = 8.0          # rocks joined to the shore by ground lower than this (the wave-cut shelf) are stacks too...
STACK_FOOT = 3              # ...when the sea is within this many samples (~25 m)...
STACK_SEA_FRAC = 0.5        # ...of at least this share of their outline


def _cell_bounds_index(lat0: int, lon0: int) -> tuple[int, int]:
    """Global row and column of a cell's first sample (FORMAT.md: I = floor((90 - lat) * spd))."""
    return (89 - lat0) * SPD, (lon0 + 180) * SPD


class Window:
    """Elevation and water surface (metres, NaN = nodata) of a cell plus MARGIN samples, read from the cells around it.
    Where the bake has lidar detail (<cell>.rwd, detail.py), the elevation is the 10 m ground plus the detail's mean
    over each 10 m sample, so the classes follow the ground the game builds (a lidar shelf the 10 m DEM had under the
    sea is foreshore, not grass)."""

    def __init__(self, folder: Path, cells: dict, lat0: int, lon0: int):
        n = SPD + 2 * MARGIN
        I0, J0 = _cell_bounds_index(lat0, lon0)
        self.I0, self.J0 = I0 - MARGIN, J0 - MARGIN
        self.el = np.full((n, n), np.nan, dtype=np.float32)
        self.ws = np.full((n, n), np.nan, dtype=np.float32)
        for dla in (1, 0, -1):
            for dlo in (-1, 0, 1):
                la, lo = lat0 + dla, lon0 + dlo
                name = cell_name(la, lo)
                if name not in cells:
                    p = folder / f"{name}.rwc"
                    cells[name] = rwc.Cell(p) if p.exists() else None
                c = cells[name]
                if c is not None:
                    self._copy(c, la, lo)
                    d = folder / f"{name}.rwd"
                    if d.exists():
                        self._add_detail(d, la, lo)

    def _add_detail(self, path, la, lo):
        n = self.el.shape[0]
        cI, cJ = _cell_bounds_index(la, lo)
        with rwc.Cell(path) as d:
            meta, ents = d.layers["dz"]
            sub = d.spd // SPD                       # detail samples per 10 m sample (9)
            per = d.ts // sub                        # 10 m samples per detail tile (60)
            for k, (off, ln) in enumerate(ents):
                if ln == 0:
                    continue
                tr, tc = divmod(k, d.tps)
                gr0, gc0 = cI + tr * per, cJ + tc * per
                r0, c0 = gr0 - self.I0, gc0 - self.J0
                if r0 + per <= 0 or c0 + per <= 0 or r0 >= n or c0 >= n:
                    continue
                t = d.tile_raw(tr, tc, "dz").astype(np.float32)
                t[t == meta["nodata"]] = 0
                m = t.reshape(per, sub, per, sub).mean(axis=(1, 3)) * meta["scale"]
                a0, b0 = max(r0, 0), max(c0, 0)
                a1, b1 = min(r0 + per, n), min(c0 + per, n)
                self.el[a0:a1, b0:b1] += m[a0 - r0:a1 - r0, b0 - c0:b1 - c0]

    def _copy(self, c, la, lo):
        n = self.el.shape[0]
        cI, cJ = _cell_bounds_index(la, lo)
        r0, r1 = max(self.I0, cI), min(self.I0 + n, cI + SPD)
        c0, c1 = max(self.J0, cJ), min(self.J0 + n, cJ + SPD)
        if r0 >= r1 or c0 >= c1:
            return
        ts = c.ts
        for layer, out in (("elev", self.el), ("wsurf", self.ws)):
            if layer not in c.layers:
                continue
            meta = c.layers[layer][0]
            for tr in range((r0 - cI) // ts, (r1 - 1 - cI) // ts + 1):
                for tc in range((c0 - cJ) // ts, (c1 - 1 - cJ) // ts + 1):
                    gr0, gc0 = cI + tr * ts, cJ + tc * ts
                    a0, a1 = max(r0, gr0), min(r1, gr0 + ts)
                    b0, b1 = max(c0, gc0), min(c1, gc0 + ts)
                    t = c.tile_raw(tr, tc, layer)[a0 - gr0:a1 - gr0, b0 - gc0:b1 - gc0]
                    v = t.astype(np.float32) * meta["scale"] + meta["offset"]
                    v[t == meta["nodata"]] = np.nan
                    out[a0 - self.I0:a1 - self.I0, b0 - self.J0:b1 - self.J0] = v


def classify(el: np.ndarray, ws: np.ndarray, wc: np.ndarray, lat_mid: float, stats: dict | None = None) -> np.ndarray:
    """The surface values of a window (see the module notes). el, ws: metres with NaN for nodata; wc: WorldCover classes."""
    out = np.zeros(el.shape, dtype=np.uint8)
    has_el, has_ws = np.isfinite(el), np.isfinite(ws)
    # the mod's sea: ground that rounds to below the sea's surface in half blocks (TerrainModel.Halves < 0); ground
    # up to a quarter metre under the surface is land flush with the water, and gets a class like any other land
    sea_game = (has_el & (el < SEA_SURFACE_M - 0.25) & ~has_ws) | (has_ws & (ws <= SALT_MAX_M))
    sea = sea_game & ((wc == wcov.WATER) | (wc == 0))
    if not sea.any():
        return out
    dy = 111_320.0 / SPD
    dx = dy * math.cos(math.radians(lat_mid))
    # not the coverage's edge ramp: where it runs into a lake or river that WorldCover shows (Goose Lake, the Snake),
    # it would pass for a coast. Distance to the outside of the coverage on a 10x coarser grid is close enough.
    if not has_el.all():
        k = 10
        coarse = ~has_el[::k, ::k]
        near = ndimage.distance_transform_edt(~coarse, sampling=(dy * k, dx * k)) <= EDGE_M
        near = np.repeat(np.repeat(near, k, axis=0), k, axis=1)[:el.shape[0], :el.shape[1]]
        sea &= ~near
        del near, coarse
        if not sea.any():
            return out
    land = has_el & ~sea_game & ~has_ws
    # distance to open water on a 10x coarser grid (a few tens of metres is close enough here)
    k = 10
    sea_c = sea[::k, ::k]
    open_c = ndimage.distance_transform_edt(sea_c, sampling=(dy * k, dx * k)) >= OPEN_M
    if open_c.any():
        dopen = ndimage.distance_transform_edt(~open_c, sampling=(dy * k, dx * k)).astype(np.float32)
        dopen = np.repeat(np.repeat(dopen, k, axis=0), k, axis=1)[:el.shape[0], :el.shape[1]] - OPEN_M
    else:
        dopen = np.full(el.shape, np.inf, dtype=np.float32)
    del sea_c, open_c
    dist = ndimage.distance_transform_edt(~sea, sampling=(dy, dx)).astype(np.float32)
    zone = land & (dist <= ZONE_M)
    if not zone.any():
        return out
    # work on the zone's box only (a few km wide along the coast), plus room for the filters
    rows = np.nonzero(zone.any(axis=1))[0]
    cols = np.nonzero(zone.any(axis=0))[0]
    pad = 8
    r0, r1 = max(rows[0] - pad, 0), min(rows[-1] + pad + 1, el.shape[0])
    c0, c1 = max(cols[0] - pad, 0), min(cols[-1] + pad + 1, el.shape[1])
    s = (slice(r0, r1), slice(c0, c1))
    e, z, d, w, ld, sg, do = el[s], zone[s], dist[s], wc[s], land[s], sea_game[s], dopen[s]
    e0 = np.where(np.isfinite(e), e, 0.0).astype(np.float64)
    # slope against the sea's surface, not its floor (a beach meeting the water is not a cliff), and roughness of the
    # land alone (the drop to the sea floor at the waterline is not rough rock)
    es = np.where(sg, SEA_SURFACE_M, e0)
    gy, gx = np.gradient(es, dy, dx)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    wt = (~sg).astype(np.float64)
    nw = np.maximum(ndimage.uniform_filter(wt, 5), 1e-9)
    mean = ndimage.uniform_filter(e0 * wt, 5) / nw
    rough = np.sqrt(np.maximum(ndimage.uniform_filter(e0 * e0 * wt, 5) / nw - mean * mean, 0.0))
    del gx, gy, mean, nw, wt, es

    # bare ground back from the shore is a dune only on an open coast (not a port's lot up a tidal river)
    bare = z & (w == wcov.BARE) & ((d <= SHORE_M) | (do <= ZONE_M))
    wet = z & (w == wcov.WATER) & (e0 <= SHORE_TOP_M) & (d <= SHORE_M)
    cliff = z & (d <= SHORE_M) & (slope >= CLIFF_SLOPE) & (w != wcov.TREE)
    # roughness only means rock on the shore itself: dunes are as rough (ripples, slip faces) but stand back from it
    shore = (d <= SHORE_M) & (e0 <= SHORE_TOP_M)
    rock = cliff | ((bare | wet) & shore & (rough >= ROUGH_M)) | (bare & ((slope >= BARE_ROCK_SLOPE) | (e0 > SAND_TOP_M)))
    sand = (bare | wet) & ~rock

    # sea stacks: land pieces surrounded by the sea (in the game's sense), near open water, that do not touch the box's
    # edge; and rocks standing on the wave-cut shelf (at 10 m the DEM joins Heceta Head's rocks to the headland by
    # ground a few metres high): what stands above STACK_BASE_M, small, with sea around most of its foot
    cut_off = ~sg & np.isfinite(e)
    isle = _stacks(cut_off, e0, do, dy, dx, stats)
    near_sea = ndimage.maximum_filter(sg, size=2 * STACK_FOOT + 1)
    isle |= _stacks(ld & (e0 > STACK_BASE_M), e0, do, dy, dx, stats, foot_sea=near_sea, tree=(w == wcov.TREE),
                    base=STACK_BASE_M, key="shelfStacks")
    isle &= ld
    # the little rocks around the stacks and off rocky shores, awash or a few metres high, are rock too; off a sandy
    # beach the same specks (surf on a bar) stay sand
    # specks of surf: around Heceta Head 264 of them, nearly all one sample, 2.0 to 2.2 m high, WorldCover water; the
    # real rocks there are the stacks. The mod puts the sea over them.
    lab, n = ndimage.label(cut_off)
    awash = np.zeros(e.shape, dtype=bool)
    if n:
        idx = np.arange(1, n + 1)
        size = np.bincount(lab.ravel(), minlength=n + 1)[1:]
        ok = (size <= AWASH_MAX_SAMPLES) & (ndimage.maximum(e0, lab, idx) <= AWASH_TOP_M)
        ok &= ndimage.mean(w == wcov.WATER, lab, idx) > 0.5
        keep = np.zeros(n + 1, dtype=bool)
        keep[1:] = ok
        awash = keep[lab] & ld
        if stats is not None:
            stats["awash"] = stats.get("awash", 0) + int(ok.sum())
    del lab
    islet = _stacks(cut_off & ~awash, e0, do, dy, dx, stats, base=-1e9, max_m2=ISLET_MAX_M2, key="islets") & ld & ~isle
    if islet.any():
        reach = 2 * int(round(ISLET_ROCK_M / dy)) + 1
        islet &= ndimage.maximum_filter((rock & ~islet) | isle, size=(reach, int(reach * dy / dx) | 1))
    sub = np.zeros(e.shape, dtype=np.uint8)
    sub[sand] = SAND
    sub[rock] = ROCK
    sub[isle] = np.where(slope[isle] >= ROCKTOP_SLOPE, ROCK, ROCKTOP)
    sub[islet] = ROCK
    # the foreshore: the mod makes the sand wet and gives the rock barnacles and tide pools where the block is between the
    # sea's surface and high water
    tide = (d <= TIDE_M) & (e0 <= TIDE_TOP_M)
    washed = (tide & z & (sub == NONE) & (do <= TIDE_OPEN_M) & (w != wcov.BUILT)
              & ((w != wcov.TREE) | (e0 <= WASH_TREE_TOP_M)))
    if stats is not None:
        stats["washed"] = stats.get("washed", 0) + int(washed.sum())
    # washed ground that is rough (a wave-cut rock shelf) is rock, the rest beach
    sub[washed] = np.where(rough[washed] >= ROUGH_M, SHORE_ROCK, SHORE_SAND)
    sub[tide & (sub == SAND)] = SHORE_SAND
    sub[tide & (sub == ROCK)] = SHORE_ROCK
    sub[awash] = AWASH
    out[s] = sub
    return out


def _stacks(mask, e0, do, dy, dx, stats, foot_sea=None, tree=None, base=0.0, max_m2=ISLE_MAX_M2, key="stacks"):
    """The pieces of `mask` that are sea stacks: up to `max_m2`, at least ISLE_MIN_TOP_M above `base`, near open
    water, not touching the box's edge; with `foot_sea`, also with sea near at least STACK_SEA_FRAC of their outline,
    and with `tree`, under half tree-covered. Counted in stats[key]."""
    lab, n = ndimage.label(mask)
    if not n:
        return np.zeros(mask.shape, dtype=bool)
    idx = np.arange(1, n + 1)
    size = np.bincount(lab.ravel(), minlength=n + 1)[1:]
    ok = (size * dy * dx <= max_m2)
    ok &= ndimage.maximum(e0, lab, idx) >= base + ISLE_MIN_TOP_M
    ok &= ndimage.minimum(do, lab, idx) <= STACK_OPEN_M
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    ok[edge[edge > 0] - 1] = False
    if foot_sea is not None and ok.any():
        rim = mask & ~ndimage.binary_erosion(mask)
        rl = np.where(rim, lab, 0)
        frac = ndimage.mean(foot_sea, rl, idx)
        ok &= np.nan_to_num(frac) >= STACK_SEA_FRAC
    if tree is not None and ok.any():
        ok &= ndimage.mean(tree, lab, idx) < 0.5
    if stats is not None:
        stats[key] = stats.get(key, 0) + int(ok.sum())
    keep = np.zeros(n + 1, dtype=bool)
    keep[1:] = ok
    return keep[lab]


def bake_cells(folder: Path, cache_dir: Path, baked: str, log=print, baker_version="0.7.0", only=None,
               replace=None, lock_wait: float = 900, cell_entries=None, bounds=None) -> dict:
    """Write <cell>.rws for every cell in `folder` (or those named in `only`) that has coast; remove .rws files of
    cells that have none. `cell_entries` (coverage.json "cells", with elevMin) and `bounds` (south, west, north, east)
    default to the folder's coverage.json (`bounds` is not used yet). Returns the coverage.json entry."""
    folder = Path(folder)
    if cell_entries is None or bounds is None:
        cov = json.loads((folder / "coverage.json").read_text())
        cell_entries = cell_entries if cell_entries is not None else cov["cells"]
        b = cov["bounds"]
        bounds = bounds or (b["south"], b["west"], b["north"], b["east"])
    elev_min = {e["name"]: e.get("elevMin", -1e9) for e in cell_entries}
    names = sorted(n for n in elev_min if only is None or n in only)
    cells: dict = {}
    entries, stats = [], {}
    t0 = time.time()
    sampler = None
    try:
        for name in names:
            # a cell with no ground below the sea surface has no sea, and its neighbours' sea is more than
            # ZONE_M away only if they have none either
            lat0 = int(name[1:3]) * (1 if name[0] == "n" else -1)
            lon0 = int(name[4:7]) * (-1 if name[3] == "w" else 1)
            near = [cell_name(lat0 + a, lon0 + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            if not any(elev_min.get(k, 1e9) < SEA_SURFACE_M for k in near):
                _remove(folder / f"{name}{EXT}", replace, lock_wait)
                continue
            win = Window(folder, cells, lat0, lon0)
            n = win.el.shape[0]
            lats = 90.0 - (win.I0 + np.arange(n) + 0.5) / SPD
            lons = -180.0 + (win.J0 + np.arange(n) + 0.5) / SPD
            if sampler is None:
                sampler = wcov.Sampler(cache_dir, log=log)
            wc = sampler.sample(lats, lons)
            out = classify(win.el, win.ws, wc, lat0 + 0.5, stats)
            del win, wc
            core = out[MARGIN:MARGIN + SPD, MARGIN:MARGIN + SPD]
            path = folder / f"{name}{EXT}"
            if not core.any():
                _remove(path, replace, lock_wait)
                continue
            counts = {CLASSES[k]: int((core == k).sum()) for k in CLASSES}
            header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": SPD, "tileSize": TILE,
                      "tilesPerSide": SPD // TILE, "nodata": 0, "classes": {str(k): v for k, v in CLASSES.items()},
                      "sources": [wcov.SOURCE_NAME, "the bake's own elevation (USGS 3DEP, NOAA CRM)"],
                      "attribution": wcov.ATTRIBUTION, "baked": baked, "bakerVersion": baker_version,
                      "surfaceVersion": VERSION}
            new = path.with_name(path.name + ".new")
            size = write_rwv(new, header, np.ascontiguousarray(core), tile=TILE)
            if replace:
                replace(new, path, lock_wait)
            else:
                new.replace(path)
            entries.append({"name": name, "bytes": size, "sha256": sha256_file(path)})
            log(f"  surface {name}: {counts} ({size / 1e6:.1f} MB, {time.time() - t0:.0f} s)")
    finally:
        if sampler is not None:
            sampler.close()
        for c in cells.values():
            if c is not None:
                c.close()
    keep = {e["name"] for e in entries}
    for old in folder.glob(f"*{EXT}"):
        if old.stem not in keep and (only is None or old.stem in only):
            _remove(old, replace, lock_wait)
    log(f"  surface: {len(entries)} coastal cell(s), {stats.get('stacks', 0)} sea stacks and {stats.get('shelfStacks', 0)} rocks on the shelf, {stats.get('islets', 0)} small rocks, {stats.get('awash', 0)} specks of surf, {stats.get('washed', 0)} samples of low ground in the surf made beach, {time.time() - t0:.0f} s")
    return {"cells": entries, "samplesPerDegree": SPD, "classes": {str(k): v for k, v in CLASSES.items()},
            "licence": "CC BY 4.0", "attribution": wcov.ATTRIBUTION}


def _remove(path: Path, replace, lock_wait):
    if not path.exists():
        return
    if replace:
        replace(None, path, lock_wait)
    else:
        path.unlink()


def main(argv=None):
    import source_3dep
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--cache", type=Path, default=None, help="source cache (default: the baker's)")
    ap.add_argument("--only", nargs="*", help="only these cells (the others' .rws files and entries are kept)")
    args = ap.parse_args(argv)
    cache = args.cache or source_3dep.default_cache_dir()
    baked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    only = set(args.only) if args.only is not None else None
    entry = bake_cells(args.cells, cache, baked, only=only)
    cov_path = args.cells / "coverage.json"
    cov = json.loads(cov_path.read_text())
    if only is not None and cov.get("surface"):
        kept = [e for e in cov["surface"]["cells"] if e["name"] not in only]
        entry["cells"] = sorted(kept + entry["cells"], key=lambda e: e["name"])
    cov["surface"] = entry
    tmp = cov_path.with_name("coverage.json.new")
    tmp.write_text(json.dumps(cov, indent=2))
    tmp.replace(cov_path)
    print(f"surface: {len(entry['cells'])} cell(s) written to {args.cells}")


if __name__ == "__main__":
    main()
