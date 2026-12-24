"""The surface of each lake, pond and reservoir, and the parts of its outline that cannot be water.

The outlines (NHD waterbodies, NWI ponds) do not always fit the ground: a reservoir drawn twice with two shores, an outline
over the dam itself or down its face, a pond mapped on a steep slope. A lake's surface is the median of the 10 m DEM over its
WHOLE outline, whatever other water is burned over it (the slivers one outline of a reservoir leaves beside the other lie on
its banks, and their own median stood up to 80 m above the lake). Where the ground inside the outline is lower than that
surface, and runs on lower out of the outline, the water would hang in the air: that part is no water. Where it is higher,
it is the bank: a reservoir's outline is its full pool, the DEM has the day's level (Lake Mead stood 43 m down), and digging
the bare shore between them down to the water made a cliff around the lake.

    python tools/baker/lakes.py stats DIR            # how the outlines of a bake's area fit the ground
    python tools/baker/lakes.py fix DIR [--dry-run]  # put right the lakes of a finished bake (.rwc, coverage.json)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pickle
import re
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

SPD = 10800
HANG_M = 5.0        # ground this far below the surface that runs on out of the outline: the water would hang there
DROP_SHARE = 0.3    # an outline with more than this share of hanging water is no lake on this ground
BANK_M = 5.0        # ground this far above the surface is the bank (the outline overshoots it), not the lake's bed
FLAT_M, FLAT_SHARE = 0.3, 0.4   # a lake with this share of its samples level is one the DEM was flattened for: its shore shows,
FLAT_BANK_M = 1.0   # ... so the bank starts here
STEP_M = 40.0       # a level part less than this off can be the same lake surveyed on another day (`_same_lake`); of those above
STEP_UP_M, STEP_SHARE = 3.0, 0.05   # ... only one with this share of the lake, and further up than this only in a flat lake
STEP_REACH = 12     # ... and the two meet within this many samples, with no ground between that stands above both
SCRAP_N = 100       # a piece of water smaller than this, or a narrow strip, beside water that would hang is left out with it
STEP_N = 500        # level ground (a survey's flat water) of this many samples in one piece is water at its own height
POOL_STEP_M = 0.5   # a pool that is not level itself (a river between two dams) goes down in steps of this
DEEP_M = 14.0       # water this far over the ground: the DEM shows no lake at the outline's median (`fit`)
LOW_Q = 0.02        # ... so its level is the lowest ground in the outline (this quantile of it): the pool the survey saw
PAD = 2


def _reaches(part, ge, gv, h, s):
    """Whether a level part at `h` meets the lake's level `s` within STEP_REACH samples, with no dam, dike or land between."""
    way = gv & (ge <= max(h, s) + 0.5)
    return bool((ndimage.binary_dilation(part, np.ones((3, 3)), iterations=STEP_REACH, mask=way) & (np.abs(ge - s) <= FLAT_M)).any())


def _pools(e, mask, v, s, flat):
    """The level parts of an outline at another height than `s`: (the samples of those that are the same lake, surveyed on another
    day; [(height, slices, samples)] of the others, the pools of a dammed or stepped river). A lower part is the same lake when it
    meets it, or, more than HANG_M down, when the low ground round it stays inside the outline (below a dam it runs on out)."""
    same, pools = np.zeros_like(v), []
    if int(v.sum()) < STEP_N:
        return same, pools
    level = v & (np.abs(e - s) > FLAT_M) & (ndimage.maximum_filter(e, 3) - ndimage.minimum_filter(e, 3) < 0.02)
    if int(level.sum()) < STEP_N:
        return same, pools
    lab, k = ndimage.label(level, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    found = ndimage.find_objects(lab)
    big = [i for i in range(1, k + 1) if size[i] >= STEP_N]
    # a smaller level part at the height of a large one is an arm of that pool, cut off by a bridge or a spit
    at = np.zeros(k + 1, np.float32)
    at[lab[level]] = e[level]
    del level
    hs = np.unique(at[big]) if big else np.zeros(0, np.float32)
    small = [i for i in range(1, k + 1) if size[i] < STEP_N and np.abs(hs - at[i]).min(initial=1) <= 0.1]
    n, runs, lakes = int(v.sum()), None, []       # lakes: the heights of the large ones that are the same lake
    for i in big + small:
        sl = found[i - 1]
        g = tuple(slice(max(x.start - STEP_REACH - 2, 0), min(x.stop + STEP_REACH + 2, d)) for x, d in zip(sl, v.shape))
        part, ge = lab[g] == i, e[g]
        h = float(np.median(ge[part]))
        lo, hi = float(ge[part].min()), float(ge[part].max())
        part = ndimage.binary_dilation(part, np.ones((3, 3)), iterations=2) & v[g] & (ge >= lo - 0.1) & (ge <= hi + 0.1)
        d, it = h - s, abs(h - s) <= FLAT_BANK_M
        if size[i] < STEP_N:
            it = it or bool(lakes) and min(abs(x - h) for x in lakes) <= 0.1
        elif not it:
            if d >= -HANG_M:
                it = (d < 0 or size[i] >= STEP_SHARE * n and (d <= STEP_UP_M or flat and d <= STEP_M)) and _reaches(part, ge, v[g], h, s)
            elif d >= -STEP_M:
                if runs is None:
                    runs, q = ndimage.label(np.isfinite(e) & (e < s - HANG_M), np.ones((3, 3)))
                    leaves = np.zeros(q + 1, bool)
                    leaves[np.unique(runs[~mask])] = True
                it = not leaves[runs[g][lab[g] == i][0]]
        if it:
            lakes += [h] if size[i] >= STEP_N else []
            same[g] |= ndimage.binary_dilation(part, np.ones((3, 3)), iterations=2) & v[g] & (ge <= max(hi, s) + FLAT_BANK_M)
        elif hi - lo <= 2 * POOL_STEP_M:
            pools.append((h, g, part))
        else:       # a river that runs down in small steps: each stretch at its own height
            band = np.floor((ge - lo) / POOL_STEP_M)
            for b in np.unique(band[part]):
                pools.append((float(np.median(ge[part & (band == b)])), g, part & (band == b)))
    return same, pools


def fit(e: np.ndarray, mask: np.ndarray, valid: np.ndarray | None = None, low_pool: bool = False):
    """The lake of an outline: `e` the ground (m) of a window with at least a sample of margin, `mask` the outline's samples,
    `valid` those that can be water (default all). Returns (surface, the samples that are its water, stats, its pools at other
    heights as [(surface, slices of the window, samples in them)]); the surface is nan and there are no samples when the outline is no lake.
    A reservoir surveyed nearly empty (its outline over a sloping canyon floor, no level water at the median) would have its
    water stand more than DEEP_M over that floor: its level is then the lowest ground in the outline, the pool the survey saw
    (a flood-control basin, a reservoir in a drought year), and the rest of the outline is its bare shore."""
    v = mask & np.isfinite(e)
    if valid is not None:
        v &= valid
    n = int(v.sum())
    st = {"n": n, "hang": 0, "bank": 0, "pool": 0}
    if n == 0:
        return math.nan, v, st, []
    s = float(np.quantile(e[v], LOW_Q)) if low_pool else float(np.median(e[v]))
    flat = float((np.abs(e[v] - s) <= FLAT_M).mean()) >= FLAT_SHARE
    same, parts = _pools(e, mask, v, s, flat)
    pools, pool = [], np.zeros_like(v)
    for h, g, part in parts:
        part = part & ~pool[g] & ~same[g]
        pool[g] |= part
        if part.any():
            pools.append((h, g, part))
    st["pool"] = int(pool.sum())
    low = np.isfinite(e) & (e < s - HANG_M) & ~same
    keep = v & ~pool
    if (low & v).any():
        lab, k = ndimage.label(low, np.ones((3, 3)))
        out = np.zeros(k + 1, bool)
        out[np.unique(lab[low & (~mask | pool)])] = True      # it runs on out of the outline, or down to a lower pool
        out[0] = False
        hang = out[lab] & keep
        st["hang"] = int(hang.sum())
        keep &= ~hang
        if st["hang"]:      # scraps left on a dam's face where its slope passes the surface: they hang there too
            lab, k = ndimage.label(keep, np.ones((3, 3)))
            size = np.bincount(lab.ravel(), minlength=k + 1)
            scrap = np.zeros(k + 1, bool)
            scrap[np.unique(lab[ndimage.binary_dilation(hang, np.ones((3, 3))) & keep])] = True
            wide = np.zeros(k + 1, bool)
            wide[np.unique(lab[ndimage.binary_erosion(keep, np.ones((5, 5)))])] = True      # not a strip along the face
            scrap &= (size < SCRAP_N) | ~wide
            scrap[0] = False
            hang = scrap[lab]
            st["hang"] += int(hang.sum())
            keep &= ~hang
    bank = keep & ~same & (e > s + (FLAT_BANK_M if flat else BANK_M))
    st["bank"] = int(bank.sum())
    if st["hang"] > DROP_SHARE * (n - st["pool"]):
        return math.nan, np.zeros_like(v), st, pools
    water = keep & ~bank
    if not low_pool and not flat and water.any() and float((s - e[water]).max()) > DEEP_M:
        return fit(e, mask, valid, low_pool=True)
    return s, water, st, pools


class Dem:
    """The 10 m source tiles (cache/3dep13) by global sample index (FORMAT.md): the ground as the bake read it. `home`
    (n, w), a tile named by its north-west corner, is kept in memory; of the others only the part asked for is read."""

    def __init__(self, folder: Path, home: tuple | None = None):
        self.folder, self.home, self.tile = Path(folder), home, None
        if home:
            self.tile = self._read(*home, (90 - home[0]) * SPD, (180 - home[1]) * SPD, SPD, SPD)

    def _read(self, n, w, I0, J0, h, wd):
        import bake
        p = self.folder / f"USGS_13_n{n:02d}w{w:03d}.tif"
        if not p.exists():
            return None
        m = bake.Mosaic(I0, J0, h, wd, True)
        bake.load_source_cell(m, n - 1, -w, p)
        return np.asarray(m.e)

    def window(self, I0: int, J0: int, h: int, w: int) -> np.ndarray:
        out = np.full((h, w), np.nan, np.float32)
        for ci in range(I0 // SPD, (I0 + h - 1) // SPD + 1):
            for cj in range(J0 // SPD, (J0 + w - 1) // SPD + 1):
                r0, r1 = max(I0, ci * SPD), min(I0 + h, (ci + 1) * SPD)
                c0, c1 = max(J0, cj * SPD), min(J0 + w, (cj + 1) * SPD)
                if (90 - ci, 180 - cj) == self.home:
                    a = None if self.tile is None else self.tile[r0 - ci * SPD:r1 - ci * SPD, c0 - cj * SPD:c1 - cj * SPD]
                else:
                    a = self._read(90 - ci, 180 - cj, r0, c0, r1 - r0, c1 - c0)
                if a is not None:
                    out[r0 - I0:r1 - I0, c0 - J0:c1 - J0] = a
        return out


def window_of(geom, pad: int = PAD):
    """(I0, J0, h, w) of an outline's box in global sample indices, with a margin; None when it is empty."""
    import shapely
    b = shapely.bounds(geom)
    if not np.isfinite(b).all():
        return None
    I0, I1 = math.floor((90 - b[3]) * SPD) - pad, math.floor((90 - b[1]) * SPD) + 1 + pad
    J0, J1 = math.floor((b[0] + 180) * SPD) - pad, math.floor((b[2] + 180) * SPD) + 1 + pad
    return I0, J0, I1 - I0, J1 - J0


def burn(geom, win) -> np.ndarray:
    import rasterio.features
    from affine import Affine
    I0, J0, h, w = win
    t = Affine(1 / SPD, 0, -180 + J0 / SPD, 0, -1 / SPD, 90 - I0 / SPD)
    return rasterio.features.rasterize([(geom, 1)], out_shape=(h, w), transform=t, fill=0, dtype="uint8", all_touched=False) > 0


# ------------------------------------------------------------------ a finished bake

def outlines(folder: Path, cache: Path, log=print) -> dict:
    """The water areas a bake read (water.load_nhd's and source_nwi's, in the order it burned them), kept beside the cache."""
    import shapely
    import rwc
    import source_nhd
    import source_nwi
    import water
    cov = json.loads((folder / "coverage.json").read_text())
    with rwc.Cell(folder / (cov["cells"][0]["name"] + ".rwc")) as c:
        src = c.header.get("sources", [])
    hu4s = next(re.findall(r"\b\d{4}\b", s.split("HU4", 1)[1]) for s in src if "HU4" in s)
    nwi = next((re.search(r":\s*([A-Z]{2}(?:,[A-Z]{2})*)\s*\(ponds", s) for s in src if "ponds in wsurf" in s), None)
    b = cov["bounds"]
    bounds = (b["south"], b["west"], b["north"], b["east"])
    tag = hashlib.sha1(repr((bounds, hu4s, nwi and nwi.group(1))).encode()).hexdigest()[:12]
    pkl = cache / "lakes" / f"outlines-{tag}.pkl"
    if pkl.exists():
        with open(pkl, "rb") as f:
            return pickle.load(f)
    polys = {"id": [], "ftype": [], "geom": []}
    bbox = (bounds[1], bounds[0], bounds[3], bounds[2])
    for h in hu4s:
        g = source_nhd.get_gdb(h, cache, log=log)
        for layer, types in (("NHDWaterbody", water.LAKE_FTYPES + water.ESTUARY_FTYPES), ("NHDArea", water.RIVER_FTYPES)):
            pc, pg = source_nhd.read_layer(g, layer, ["NHDPlusID", "FType"], bbox=bbox, where=f"FType IN ({','.join(map(str, types))})")
            pc = source_nhd.as_lower(pc)
            polys["id"].append(pc["nhdplusid"].astype(np.float64))
            polys["ftype"].append(pc["ftype"].astype(np.int64))
            polys["geom"].append(shapely.force_2d(pg))
    polys = {k: np.concatenate(v) for k, v in polys.items()}
    _, first = np.unique(polys["id"], return_index=True)
    polys = {k: v[np.sort(first)] for k, v in polys.items()}
    log(f"  {len(polys['id'])} NHD water areas of {len(hu4s)} basins")
    if nwi:
        water.add_ponds(polys, source_nwi.load(bounds, cache, states=nwi.group(1).split(","), log=log)["ponds"])
    pkl.parent.mkdir(parents=True, exist_ok=True)
    with open(pkl, "wb") as f:
        pickle.dump(polys, f, protocol=pickle.HIGHEST_PROTOCOL)
    return polys


def _fit_many(job):
    """(index, surface, n, hang, bank, p5, median, p95, pool) of the lakes of one source cell."""
    cache, (la, lo), items = job
    dem = Dem(Path(cache) / "3dep13", home=(la + 1, -lo) if len(items) > 60 else None)
    out = []
    for k, geom in items:
        win = window_of(geom)
        if win is None:
            continue
        m = burn(geom, win)
        if not m.any():
            continue
        e = dem.window(*win)
        s, _, st, _ = fit(e, m)
        v = e[m & np.isfinite(e)]
        if len(v):
            out.append((k, s, st["n"], st["hang"], st["bank"], float(np.percentile(v, 5)), float(np.median(v)), float(np.percentile(v, 95)), st["pool"]))
    return out


def fit_all(polys: dict, cache: Path, workers: int, log=lambda m: print(m, flush=True)) -> np.ndarray:
    """Every lake's fit (rows of `_fit_many`), worked out cell by cell on the source DEM."""
    from multiprocessing import Pool
    import shapely
    import water
    lakes = np.nonzero(np.isin(polys["ftype"], water.LAKE_FTYPES))[0]
    jobs: dict = {}
    b = shapely.bounds(polys["geom"][lakes])
    for k, (x0, y0, x1, y1) in zip(lakes.tolist(), b.tolist()):
        if math.isfinite(x0):
            jobs.setdefault((math.floor((y0 + y1) / 2), math.floor((x0 + x1) / 2)), []).append((k, polys["geom"][k]))
    rows, done = [], 0
    t0 = time.time()
    with Pool(workers) as pool:
        for r in pool.imap_unordered(_fit_many, [(str(cache), c, v) for c, v in sorted(jobs.items(), key=lambda x: -len(x[1]))]):
            rows += r
            done += 1
            if done % 10 == 0:
                log(f"  {done}/{len(jobs)} cells fitted, {time.time() - t0:.0f} s")
    log(f"  {len(rows)} lakes fitted in {time.time() - t0:.0f} s")
    return np.array(sorted(rows), dtype=np.float64)


def burn_order(ftype: np.ndarray) -> np.ndarray:
    """The outlines in the order they are burned (water.build_areas): NWI ponds, rivers, estuaries, NHD lakes; later wins."""
    import water
    return np.concatenate([np.nonzero(ftype == water.NWI_POND)[0], np.nonzero(np.isin(ftype, water.RIVER_FTYPES))[0],
                           np.nonzero(np.isin(ftype, water.ESTUARY_FTYPES))[0],
                           np.nonzero(np.isin(ftype, water.LAKE_FTYPES) & (ftype != water.NWI_POND))[0]])


def fix_cell(job) -> dict | None:
    """One finished cell: its lakes' surfaces and beds as `fit` has them. Only samples that are water in the cell change: to
    another surface, or to the ground of the source DEM. Tidal water and lakes with a surveyed bed (lakebed.py) are left."""
    path, cache, geoms, ftype, fits, dry, skip = job
    import rasterio.features
    import bake
    import rwc
    import water
    from affine import Affine
    path = Path(path)
    P = 48
    with rwc.Cell(path) as c:
        header = json.loads(json.dumps(c.header))
        lat0, lon0 = c.lat0, c.lon0
        el, ws = c.read_all_raw("elev"), c.read_all_raw("wsurf")
    I0, J0, N = (89 - lat0) * SPD - P, (lon0 + 180) * SPD - P, SPD + 2 * P
    t = Affine(1 / SPD, 0, -180 + J0 / SPD, 0, -1 / SPD, 90 - I0 / SPD)
    core = (slice(P, P + SPD), slice(P, P + SPD))
    nid = len(geoms) + 1
    surf, lake = np.full(nid, np.nan, np.float32), np.zeros(nid, bool)
    for k, f in enumerate(fits):
        lake[k + 1] = f is not None
        if f is not None:
            surf[k + 1] = f[0]

    def ids_of(ks):
        if not ks:
            return np.zeros((N, N), np.int32)
        return rasterio.features.rasterize(((geoms[k], k + 1) for k in ks), out_shape=(N, N), transform=t, fill=0, dtype="int32", all_touched=False)
    old = ids_of(range(len(geoms)))
    oc = old[core]
    wet = ws != bake.NODATA
    old_ws = ws * np.float32(bake.SCALE)
    fresh = wet & (old_ws > water.TIDAL_SURF_MAX) & lake[oc]
    # the lakes that change: another surface, or a part of the outline that is no water (or none of it)
    was = np.full(nid, np.nan)
    u, first = np.unique(oc[fresh], return_index=True)
    was[u] = old_ws[fresh][first]
    ch = np.zeros(nid, bool)
    for k in u:
        s, hang, bank, pool = fits[k - 1]
        ch[k] = not (skip[k - 1]) and (not math.isfinite(s) or hang or bank or pool or abs(s - was[k]) > 0.3)
    # water far over the ground the cell holds: past the 10 m survey (the filler ground the bake laid where it has no data, as
    # across the Canadian border) or a small scrap of it (on a dam's face), it hangs in the air; it goes dry, the ground stays
    surveyed = np.zeros(nid, bool)
    surveyed[1:] = skip
    deep = wet & (old_ws > water.TIDAL_SURF_MAX) & ~surveyed[oc] & (old_ws - el.astype(np.float32) * np.float32(bake.SCALE) > DEEP_M)
    if not ch.any() and not deep.any():
        return None
    dem = Dem(Path(cache) / "3dep13")
    raw = dem.window(I0, J0, N, N)
    lab, k = ndimage.label(deep, np.ones((3, 3)))
    size = np.bincount(lab.ravel(), minlength=k + 1)
    small = size < SCRAP_N
    small[0] = False
    deep &= ~np.isfinite(raw[core]) | (small[lab] & fresh)
    if not ch.any() and not deep.any():
        return None
    gone = {k for k in range(len(geoms)) if lake[k + 1] and not math.isfinite(surf[k + 1])}
    new = ids_of([k for k in range(len(geoms)) if k not in gone]) if gone else old.copy()
    for k in np.nonzero(ch)[0]:
        s, hang, bank, pool = fits[k - 1]
        if math.isfinite(s) and (hang or bank) or pool:
            win = window_of(geoms[k - 1])
            inside = win[0] >= I0 and win[1] >= J0 and win[0] + win[2] <= I0 + N and win[1] + win[3] <= J0 + N
            e = raw[win[0] - I0:win[0] - I0 + win[2], win[1] - J0:win[1] - J0 + win[3]] if inside else dem.window(*win)
            _, keep, _, pools = fit(e, burn(geoms[k - 1], win))
            r0, r1 = max(win[0], I0), min(win[0] + win[2], I0 + N)
            c0, c1 = max(win[1], J0), min(win[1] + win[3], J0 + N)
            if r0 < r1 and c0 < c1:
                sub = new[r0 - I0:r1 - I0, c0 - J0:c1 - J0]
                cut = (slice(r0 - win[0], r1 - win[0]), slice(c0 - win[1], c1 - win[1]))
                sub[(sub == k) & ~keep[cut]] = 0
                for h, (gr, gc), part in pools:
                    a0, a1, b0, b1 = (max(win[0] + gr.start, I0), min(win[0] + gr.stop, I0 + N), max(win[1] + gc.start, J0),
                                      min(win[1] + gc.stop, J0 + N))
                    if a0 >= a1 or b0 >= b1:
                        continue
                    sub = new[a0 - I0:a1 - I0, b0 - J0:b1 - J0]
                    here = (sub == 0) & part[a0 - win[0] - gr.start:a1 - win[0] - gr.start, b0 - win[1] - gc.start:b1 - win[1] - gc.start]
                    if here.any():
                        surf, lake = np.append(surf, np.float32(h)), np.append(lake, True)
                        sub[here] = len(surf) - 1
    target = fresh & ch[oc]
    nc = new[core]
    nws = np.where(lake[nc], surf[nc], np.float32(np.nan))
    riv = target & (nc > 0) & ~lake[nc]
    if riv.any():      # a river the lost outline covered: its surface as water.build_areas works it out
        r = (new > 0) & ~lake[new]
        mn = ndimage.minimum_filter(np.where(r, raw, np.float32(1e4)), size=21)
        w = ndimage.uniform_filter(r.astype(np.float32), size=41)
        v = ndimage.uniform_filter(np.where(r, mn, 0).astype(np.float32), size=41)
        nws[riv] = np.minimum((v / np.maximum(w, 1e-6))[core], raw[core])[riv]
    m_lat = 111320.0 / SPD
    m_lon = m_lat * math.cos(math.radians(lat0 + 0.5))
    depth = np.empty((SPD, SPD), np.float32)
    for r0 in range(0, SPD, 1080):      # exact to the 180 m where the depth stops growing, within the margin
        d = ndimage.distance_transform_edt(new[r0:r0 + 1080 + 2 * P] > 0, sampling=(m_lat, m_lon))[P:P + 1080, P:P + SPD]
        depth[r0:r0 + 1080] = np.minimum(10.0, 1 + 0.05 * np.maximum(d - m_lon, 0))
    rc = raw[core]
    ne = np.where(np.isfinite(nws), np.minimum(rc, nws - depth), rc)
    target &= np.isfinite(rc)
    el2, ws2 = el.copy(), ws.copy()
    el2[target] = np.clip(np.rint(ne[target] / bake.SCALE), -32767, 32767).astype(np.int16)
    nq = np.where(np.isfinite(nws), np.rint(np.nan_to_num(nws) / bake.SCALE), bake.NODATA)
    ws2[target] = nq[target].astype(np.int16)
    ws2[deep] = bake.NODATA
    dws = (target | deep) & (ws2 != ws)
    st = {"cell": path.stem, "lakes": int(ch.sum()), "hanging": int(deep.sum()), "dry": int((dws & (ws2 == bake.NODATA)).sum()), "level": int((dws & (ws2 != bake.NODATA)).sum()),
          "bed": int((target & (el2 != el) & ~dws).sum())}
    lv = dws & (ws2 != bake.NODATA)
    st["most"] = float(np.abs(ws2[lv].astype(np.int32) - ws[lv]).max()) * bake.SCALE if lv.any() else 0.0
    if dry or not ((ws2 != ws).any() or (el2 != el).any()):
        return st
    header["lakesVersion"] = 1
    layers = {"elev": el2, "wsurf": ws2}
    tmp = path.with_name(path.name + ".new")
    st["bytes"] = bake.write_cell_threaded(tmp, header, layers, 6)
    bake.check_cell(tmp, layers)
    ok = el2 != bake.NODATA
    st.update(sha256=bake.sha256_file(tmp), elevMin=float(el2[ok].min()) * bake.SCALE, elevMax=float(el2[ok].max()) * bake.SCALE)
    return st


def fix(folder: Path, cache: Path, polys: dict, rows: np.ndarray, workers: int, dry: bool, only=None, log=print) -> None:
    from multiprocessing import Pool
    import shapely
    import bake
    import lakebed
    import rwc
    cov_path = folder / "coverage.json"
    cov = json.loads(cov_path.read_text())
    order = burn_order(polys["ftype"])
    geoms, ftype = polys["geom"][order], polys["ftype"][order]
    by = {int(r[0]): (r[1], int(r[3]), int(r[4]), int(r[8])) for r in rows}
    fits = [by.get(int(k)) for k in order]
    b = shapely.bounds(geoms)
    skip = np.zeros(len(geoms), bool)
    for lk in json.loads(lakebed.TABLE.read_text())["lakes"]:
        s, w, n, e = lk["bbox"]
        skip |= (b[:, 0] < e) & (b[:, 2] > w) & (b[:, 1] < n) & (b[:, 3] > s)
    jobs = []
    for ent in cov["cells"]:
        if only and ent["name"] not in only:
            continue
        with rwc.Cell(folder / f"{ent['name']}.rwc") as c:
            la, lo = c.lat0, c.lon0
        g = 0.01
        sel = np.nonzero((b[:, 0] < lo + 1 + g) & (b[:, 2] > lo - g) & (b[:, 1] < la + 1 + g) & (b[:, 3] > la - g))[0]
        jobs.append((str(folder / f"{ent['name']}.rwc"), str(cache), [geoms[k] for k in sel], ftype[sel], [fits[k] for k in sel], dry, skip[sel]))
    entries = {e["name"]: e for e in cov["cells"]}
    tot: dict = {}
    # a worker leaves its cell as <cell>.rwc.new; here it takes the old one's place, and its entry in coverage.json with it
    with Pool(workers) as pool:
        for st in pool.imap_unordered(fix_cell, sorted(jobs, key=lambda j: -len(j[2]))):
            if st is None:
                continue
            log("  " + ", ".join(f"{k} {v}" for k, v in st.items() if k != "sha256"))
            for k in ("dry", "level", "bed"):
                tot[k] = tot.get(k, 0) + st[k]
            if "sha256" in st:
                entries[st["cell"]].update({k: st[k] for k in ("bytes", "sha256", "elevMin", "elevMax")})
                cov["elevMin"], cov["elevMax"] = min(e["elevMin"] for e in cov["cells"]), max(e["elevMax"] for e in cov["cells"])
                tmp = cov_path.with_name("coverage.json.new")
                tmp.write_text(json.dumps(cov, indent=2))
                path = folder / f"{st['cell']}.rwc"
                bake.replace_when_free(path.with_name(path.name + ".new"), path, 60)
                tmp.replace(cov_path)
    log(f"lakes: {tot} samples{' (dry run)' if dry else ''}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("stats", "fix"))
    ap.add_argument("cells", type=Path)
    ap.add_argument("--cache", type=Path, default=Path("D:/RealWorld/baker-cache"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", nargs="*", help="only these cells")
    a = ap.parse_args(argv)
    polys = outlines(a.cells, a.cache)
    saved = a.cache / "lakes" / f"fit-{a.cells.name}.npy"
    if a.what == "stats" or not saved.exists():
        np.save(saved, fit_all(polys, a.cache, a.workers))
    if a.what == "fix":
        fix(a.cells, a.cache, polys, np.load(saved), a.workers, a.dry_run, a.only)


if __name__ == "__main__":
    main()
