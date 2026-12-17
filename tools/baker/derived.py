"""Derived streams: small creeks the DEM shows but the stream map (NHD) lacks.

The DEM is routed (priority flood, then D8 steepest descent) in tiles with an
overlap, and every cell draining at least `min_area` is a channel. Channels are
traced from their heads downstream until they reach an NHD line, a valley-floor
flat, another traced channel, or the edge of the usable area. A channel is kept
from the first point that the National Wetlands Inventory confirms (a riverine
polygon close by) or that drains at least `sure_area`; above that it is left
out, so a gully nobody mapped as a stream stays dry.

NWI's riverine mapping is uneven: some mapping projects drew every small channel, others almost none (north of 45 N in
eastern Oregon it has about a tenth of the polygons per stream kilometre that it has south of the line). Where a
quarter-degree square has fewer than `SPARSE_NWI_PER_KM` riverine polygons per kilometre of NHD line, a missing
confirmation says nothing, so there a channel is kept from `SPARSE_AREA_FACTOR` times the usual unconfirmed area.

The tiles overlap by `MARGIN` samples, so the area is exact for any channel
whose catchment reaches less than that past its tile, which covers all the
small ones this is for (larger ones are in NHD).
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from grid import SPD

try:
    from numba import njit
except ImportError:  # pragma: no cover
    njit = None
    print("WARNING: numba is not installed: derived streams will take hours instead of minutes "
          "(pip install -r tools/baker/requirements.txt), or bake with --no-derived", flush=True)

TILE = 2048
MARGIN = 256
FLAT_SLOPE = 0.02          # valley floors: smoothed ground slope under 2 %
NHD_BUFFER = 2             # samples (~15-20 m) around NHD lines: reaching it joins the network
NHD_NEAR = 6               # samples (~45-60 m): no NWI confirmation this close to an NHD line
NWI_BUFFER = 3             # samples (~22-30 m): NWI polygons sit off the DEM's channel by that much
VERTEX_STEP = 2            # keep every 2nd cell along a channel (~15-20 m apart)
FILTERS = ("Derived streams (flag 4): D8 on the priority-flooded baked DEM in {tile}+{margin} tiles; "
           "channels drain >= {min_ha} ha, traced from their heads to an NHD line, a valley floor "
           "(smoothed slope < 2 %), another channel or the coverage edge; kept from the first point "
           "within ~25 m of an NWI riverine polygon (more than ~50 m from an NHD line) or draining >= {sure_ha} ha "
           "(times {dry_ref:g} mm over the PRISM annual precipitation, up to {dry_max:g}x, on drier ground; times "
           "{sparse_factor:g} in quarter-degree squares where NWI maps fewer than {sparse_per_km:g} riverine polygons per NHD km). "
           "Surface: running minimum of the DEM along the channel.")

NB = np.array([(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)], dtype=np.int64)


def _jit(f):
    return njit(cache=True)(f) if njit else f


@_jit
def _route(z, outlet, dist):
    """Priority flood + D8 on one tile. z float64 with NaN = outside, outlet = cells water leaves by.
    Returns (dir int8: 0..7 or -1, acc float64 in cells, order of cells from low to high)."""
    H, W = z.shape
    n = H * W
    filled = z.copy()
    closed = np.zeros(n, dtype=np.bool_)
    heap_k = np.empty(n, dtype=np.float64)
    heap_v = np.empty(n, dtype=np.int64)
    size = 0
    order = np.empty(n, dtype=np.int64)
    no = 0
    for r in range(H):
        for c in range(W):
            i = r * W + c
            if np.isnan(z[r, c]):
                closed[i] = True
                continue
            edge = r == 0 or c == 0 or r == H - 1 or c == W - 1 or outlet[r, c]
            if not edge:
                for k in range(8):
                    rr = r + NB_R[k]
                    cc = c + NB_C[k]
                    if np.isnan(z[rr, cc]):
                        edge = True
                        break
            if edge:
                closed[i] = True
                # push
                j = size
                size += 1
                heap_k[j] = filled[r, c]
                heap_v[j] = i
                while j > 0:
                    p = (j - 1) // 2
                    if heap_k[p] <= heap_k[j]:
                        break
                    heap_k[p], heap_k[j] = heap_k[j], heap_k[p]
                    heap_v[p], heap_v[j] = heap_v[j], heap_v[p]
                    j = p
    while size > 0:
        e = heap_k[0]
        i = heap_v[0]
        size -= 1
        heap_k[0] = heap_k[size]
        heap_v[0] = heap_v[size]
        j = 0
        while True:
            a = 2 * j + 1
            if a >= size:
                break
            b = a + 1
            m = a if (b >= size or heap_k[a] <= heap_k[b]) else b
            if heap_k[j] <= heap_k[m]:
                break
            heap_k[m], heap_k[j] = heap_k[j], heap_k[m]
            heap_v[m], heap_v[j] = heap_v[j], heap_v[m]
            j = m
        order[no] = i
        no += 1
        r = i // W
        c = i % W
        for k in range(8):
            rr = r + NB_R[k]
            cc = c + NB_C[k]
            if rr < 0 or cc < 0 or rr >= H or cc >= W:
                continue
            q = rr * W + cc
            if closed[q]:
                continue
            closed[q] = True
            if filled[rr, cc] <= e:
                filled[rr, cc] = e + 1e-5
            j = size
            size += 1
            heap_k[j] = filled[rr, cc]
            heap_v[j] = q
            while j > 0:
                p = (j - 1) // 2
                if heap_k[p] <= heap_k[j]:
                    break
                heap_k[p], heap_k[j] = heap_k[j], heap_k[p]
                heap_v[p], heap_v[j] = heap_v[j], heap_v[p]
                j = p
    dirs = np.full((H, W), -1, dtype=np.int8)
    for t in range(no):
        i = order[t]
        r = i // W
        c = i % W
        if outlet[r, c]:
            continue
        best = 0.0
        for k in range(8):
            rr = r + NB_R[k]
            cc = c + NB_C[k]
            if rr < 0 or cc < 0 or rr >= H or cc >= W or np.isnan(filled[rr, cc]):
                continue
            s = (filled[r, c] - filled[rr, cc]) / dist[k]
            if s > best:
                best = s
                dirs[r, c] = k
    acc = np.ones((H, W), dtype=np.float64)
    for t in range(no - 1, -1, -1):
        i = order[t]
        r = i // W
        c = i % W
        k = dirs[r, c]
        if k >= 0:
            acc[r + NB_R[k], c + NB_C[k]] += acc[r, c]
    return dirs, acc


NB_R = NB[:, 0].copy()
NB_C = NB[:, 1].copy()


import os
COMPAT = os.environ.get("REALWORLD_BAKER_COMPAT") == "1"   # see water.COMPAT
DRY_REF_MM = 1200.0         # annual precipitation (PRISM) at and above which `sure_ha` is used as given
DRY_MAX_FACTOR = 8.0        # drier ground needs up to this many times `sure_ha` before a channel needs no NWI
# NWI's own coverage. Over the Oregon bake the median square has 1.7 riverine polygons per NHD km; the squares under 0.35
# (63 of 524, mostly north of 45 N east of the Cascades and parts of the western Cascades) kept 0.3 derived km per NHD km
# where dense squares of the same dryness kept 0.8 to 1.0. A channel network's length grows about as the inverse square
# root of its threshold area, so a third of the area makes up most of that gap (check `squares` in the bake log).
SPARSE_SQUARES_PER_DEG = 4
SPARSE_NWI_PER_KM = 0.35
SPARSE_MIN_NHD_KM = 20.0    # squares with less NHD than this (sea, the coverage edge) are judged as dense
SPARSE_AREA_FACTOR = 0.3


def sparse_squares(line_recs, riverine, log=print):
    """The set of (row, col) quarter-degree squares (row = floor(lat * 4), col = floor(lon * 4)) where NWI maps fewer than
    SPARSE_NWI_PER_KM riverine polygons per km of NHD line."""
    import shapely
    Q = SPARSE_SQUARES_PER_DEG
    km, cnt = {}, {}
    for r in line_recs:
        la, lo = np.asarray(r[3], dtype=np.float64), np.asarray(r[4], dtype=np.float64)
        if len(la) < 2:
            continue
        d = np.hypot(np.diff(la), np.diff(lo) * np.cos(np.radians(la[:-1]))) * 111.195
        keys = np.floor(la[:-1] * Q).astype(np.int64) * 100000 + np.floor(lo[:-1] * Q).astype(np.int64)
        u, inv = np.unique(keys, return_inverse=True)
        for k, v in zip(u.tolist(), np.bincount(inv, weights=d).tolist()):
            km[k] = km.get(k, 0.0) + v
    if len(riverine):
        c = shapely.centroid(np.asarray(riverine, dtype=object))
        keys = np.floor(shapely.get_y(c) * Q).astype(np.int64) * 100000 + np.floor(shapely.get_x(c) * Q).astype(np.int64)
        u, n = np.unique(keys, return_counts=True)
        cnt = dict(zip(u.tolist(), n.tolist()))
    out = set()
    for k, v in km.items():
        if v >= SPARSE_MIN_NHD_KM and cnt.get(k, 0) < SPARSE_NWI_PER_KM * v:
            r, c = divmod(k + 50000, 100000)
            out.add((int(r), int(c - 50000)))
    log(f"  derived streams: {len(out)} of {sum(1 for v in km.values() if v >= SPARSE_MIN_NHD_KM)} quarter-degree squares "
        f"with sparse NWI riverine mapping (< {SPARSE_NWI_PER_KM} per NHD km)")
    return out


def _precip_sampler(cache_dir):
    """Annual precipitation (mm, PRISM 800 m normal) at a lat/lon, or None when the clip is not there."""
    if cache_dir is None:
        return None
    try:
        import rasterio
        import source_prism
        path = source_prism.clip_path(cache_dir, "ppt", "800m", "")
        if not path.exists():
            source_prism.prepare(cache_dir)
        # read whole and closed again (an open handle locks the clip on Windows)
        with rasterio.open(path) as ds:
            band = ds.read(1).astype(np.float64)
            nod = ds.nodata
            transform = ds.transform
    except Exception as e:  # noqa: BLE001
        print(f"  derived creeks: no PRISM precipitation ({e}); creeks get no dry-climate adjustment", flush=True)
        return None
    from rasterio.transform import rowcol

    def at(lat, lon):
        r, c = rowcol(transform, lon, lat)
        if not (0 <= r < band.shape[0] and 0 <= c < band.shape[1]):
            return None
        v = band[r, c]
        return float(v) if np.isfinite(v) and v > 0 and (nod is None or v != nod) else None
    return at


def build(m, inside_lines, ocean, line_recs, riverine, sample_m, min_ha=4.0, sure_ha=20.0, log=print, owner=None,
          cache_dir=None):
    """Derived line records (same layout as water.build_lines) and stats. The NHD and NWI masks are made per tile
    (with a few samples of padding for their buffers), so nothing but `owner` spans the whole grid; `owner` may be a
    work array (memmap). `cache_dir`: where the PRISM clips are, to need a larger area before a channel is kept
    without NWI on dry ground."""
    import rasterio.features
    import shapely
    from affine import Affine
    H, W = m.H, m.W
    PADM = max(NHD_NEAR, NHD_BUFFER, NWI_BUFFER) + 2

    # NHD line vertices on the grid, sorted by tile, for the per-tile masks
    if line_recs:
        vI = np.concatenate([np.floor((90.0 - r[3]) * SPD).astype(np.int64) for r in line_recs]) - m.I0
        vJ = np.concatenate([np.floor((r[4] + 180.0) * SPD).astype(np.int64) for r in line_recs]) - m.J0
        ok = (vI >= 0) & (vI < H) & (vJ >= 0) & (vJ < W)
        vI, vJ = vI[ok], vJ[ok]
    else:
        vI = vJ = np.zeros(0, dtype=np.int64)
    ntc = (W + TILE - 1) // TILE
    vt = (vI // TILE) * ntc + vJ // TILE
    so = np.argsort(vt, kind="stable")
    vI, vJ, vt = vI[so], vJ[so], vt[so]
    del so
    # NWI riverine polygons and their boxes on the grid
    riv = np.asarray(riverine, dtype=object) if len(riverine) else np.zeros(0, dtype=object)
    if len(riv):
        rb = shapely.bounds(riv)
        rr0 = np.floor((90.0 - rb[:, 3]) * SPD) - m.I0
        rr1 = np.floor((90.0 - rb[:, 1]) * SPD) - m.I0 + 1
        rc0 = np.floor((rb[:, 0] + 180.0) * SPD) - m.J0
        rc1 = np.floor((rb[:, 2] + 180.0) * SPD) - m.J0 + 1

    def masks(R0, R1, C0, C1):
        """(nhd, nwi) for rows R0..R1, columns C0..C1, as the whole-grid masks would be there."""
        wr0, wr1, wc0, wc1 = R0 - PADM, R1 + PADM, C0 - PADM, C1 + PADM
        sh = (wr1 - wr0, wc1 - wc0)
        nh = np.zeros(sh, dtype=bool)
        tr0, tr1 = max(wr0, 0) // TILE, (min(wr1, H) - 1) // TILE
        tc0, tc1 = max(wc0, 0) // TILE, (min(wc1, W) - 1) // TILE
        for tr in range(tr0, tr1 + 1):
            a = np.searchsorted(vt, tr * ntc + tc0)
            b = np.searchsorted(vt, tr * ntc + tc1, side="right")
            I, J = vI[a:b], vJ[a:b]
            k = (I >= wr0) & (I < wr1) & (J >= wc0) & (J < wc1)
            nh[I[k] - wr0, J[k] - wc0] = True
        near = ndimage.binary_dilation(nh, iterations=NHD_NEAR)
        nhd = ndimage.binary_dilation(nh, iterations=NHD_BUFFER)
        nwi = np.zeros(sh, dtype=bool)
        if len(riv):
            sel = np.nonzero((rr0 <= wr1) & (rr1 >= wr0) & (rc0 <= wc1) & (rc1 >= wc0))[0]
            if len(sel):
                t = Affine(1 / SPD, 0, -180 + (m.J0 + wc0) / SPD, 0, -1 / SPD, 90 - (m.I0 + wr0) / SPD)
                nwi = rasterio.features.rasterize(((riv[k], 1) for k in sel), out_shape=sh, transform=t, fill=0,
                                                  dtype="uint8", all_touched=True).astype(bool)
                nwi = ndimage.binary_dilation(nwi, iterations=NWI_BUFFER)
                # NWI maps the NHD streams too: its polygons around them would confirm the last few metres of every
                # gully that reaches one, so confirmation only counts away from NHD lines
                nwi &= ~near
        core = (slice(PADM, PADM + R1 - R0), slice(PADM, PADM + C1 - C0))
        return nhd[core], nwi[core]

    precip = _precip_sampler(cache_dir)
    sparse = set() if COMPAT else sparse_squares(line_recs, riverine, log=log)
    Q = SPARSE_SQUARES_PER_DEG
    recs = []
    stats = {"channelsTraced": 0, "kept": 0, "keptConfirmed": 0, "keptLarge": 0, "keptSparse": 0, "dropped": 0, "km": 0.0,
             "vertices": 0, "sparseSquares": len(sparse)}
    # derived and NHD km per square kind, to check that sparse squares come out like dense ones
    sq_km = {"sparse": 0.0, "dense": 0.0}
    if owner is None:
        owner = np.zeros((H, W), dtype=bool)   # cells already part of a traced channel
    for r0 in range(0, H, TILE):
        for c0 in range(0, W, TILE):
            R0, C0 = max(r0 - MARGIN, 0), max(c0 - MARGIN, 0)
            R1, C1 = min(r0 + TILE + MARGIN, H), min(c0 + TILE + MARGIN, W)
            core = (slice(r0 - R0, min(r0 + TILE, H) - R0), slice(c0 - C0, min(c0 + TILE, W) - C0))
            z = m.e[R0:R1, C0:C1].astype(np.float64)
            oc = ocean[R0:R1, C0:C1]
            usable = inside_lines[R0:R1, C0:C1] & ~oc
            if not usable[core].any():
                continue
            # spacing at this tile's latitude; on dry ground a channel needs a larger area to be kept without NWI
            lat_t = 90 - (m.I0 + ((R0 + R1) / 2 if not COMPAT else H / 2)) / SPD
            dy, dx = sample_m, sample_m * math.cos(math.radians(lat_t))
            dist = np.array([math.hypot(a * dy, b * dx) for a, b in NB], dtype=np.float64)
            cell_area = dx * dy
            ppt = precip(lat_t, -180 + (m.J0 + (C0 + C1) / 2) / SPD) if precip else None
            dry = 1.0 if not ppt or COMPAT else float(np.clip(DRY_REF_MM / ppt, 1.0, DRY_MAX_FACTOR))
            min_cells, sure_cells = min_ha * 1e4 / cell_area, sure_ha * dry * 1e4 / cell_area
            z = np.where(oc, np.nan, z)
            dirs, acc = _route(z, np.zeros(z.shape, dtype=np.bool_), dist)
            sm = ndimage.uniform_filter(np.nan_to_num(z, nan=0.0), size=5)
            gy, gx = np.gradient(sm, dy, dx)
            flat = np.hypot(gx, gy) < FLAT_SLOPE
            chan = (acc >= min_cells) & usable & ~flat
            nh, nw = masks(R0, R1, C0, C1)
            ow = np.array(owner[R0:R1, C0:C1])
            # upstream channel neighbours: count per cell
            hr, hc = core[0].start, core[1].start
            er, ec = core[0].stop, core[1].stop
            has_up = np.zeros(z.shape, dtype=bool)
            for k, (a, b) in enumerate(NB):
                src = chan & (dirs == k)
                ys, xs = np.nonzero(src)
                ty, tx = ys + a, xs + b
                ok = (ty >= 0) & (ty < z.shape[0]) & (tx >= 0) & (tx < z.shape[1])
                has_up[ty[ok], tx[ok]] = True
            incore = np.zeros(z.shape, dtype=bool)
            incore[core] = True
            # starts: channel heads in the core; and channel cells entering the core from the margin
            starts = chan & incore & ~nh & ~has_up
            entry = np.zeros(z.shape, dtype=bool)
            for k, (a, b) in enumerate(NB):
                src = chan & ~incore & (dirs == k)
                ys, xs = np.nonzero(src)
                ty, tx = ys + a, xs + b
                ok = (ty >= 0) & (ty < z.shape[0]) & (tx >= 0) & (tx < z.shape[1])
                ty, tx = ty[ok], tx[ok]
                inn = incore[ty, tx] & chan[ty, tx]
                entry[ty[inn], tx[inn]] = True
            starts |= entry & ~nh
            sy_, sx_ = np.nonzero(starts)
            # heads first by area (small first), so longer channels own the shared cells downstream
            for y, x in sorted(zip(sy_, sx_), key=lambda p: acc[p]):
                if ow[y, x]:
                    continue
                path = [(y, x)]
                ow[y, x] = True
                while True:
                    k = dirs[y, x]
                    if k < 0:
                        break
                    ny, nx = y + NB[k, 0], x + NB[k, 1]
                    if not (0 <= ny < z.shape[0] and 0 <= nx < z.shape[1]) or not usable[ny, nx]:
                        break
                    path.append((ny, nx))
                    if nh[ny, nx] or ow[ny, nx] or not incore[ny, nx] or flat[ny, nx]:
                        break
                    ow[ny, nx] = True
                    y, x = ny, nx
                stats["channelsTraced"] += 1
                if len(path) < 3:
                    continue
                P = np.array(path)
                a = acc[P[:, 0], P[:, 1]]
                conf = nw[P[:, 0], P[:, 1]]
                hl = 90.0 - (m.I0 + R0 + P[0, 0] + 0.5) / SPD
                ho = -180.0 + (m.J0 + C0 + P[0, 1] + 0.5) / SPD
                in_sparse = (math.floor(hl * Q), math.floor(ho * Q)) in sparse
                ok = conf | (a >= (sure_cells * SPARSE_AREA_FACTOR if in_sparse else sure_cells))
                first = int(np.argmax(ok)) if ok.any() else -1
                if first < 0 or len(P) - first < 3:
                    stats["dropped"] += 1
                    continue
                P, a, conf = P[first:], a[first:], conf[first:]
                keep = np.arange(0, len(P), VERTEX_STEP)
                if keep[-1] != len(P) - 1:
                    keep = np.append(keep, len(P) - 1)
                P = P[keep]
                gI, gJ = P[:, 0] + R0, P[:, 1] + C0
                lat = 90.0 - (m.I0 + gI + 0.5) / SPD
                lon = -180.0 + (m.J0 + gJ + 0.5) / SPD
                ground = m.e[gI, gJ].astype(np.float64)
                surf = np.maximum(np.minimum.accumulate(ground), 1.0).astype(np.float32)
                area_ha = float(a[-1]) * cell_area / 1e4
                width = float(np.clip(0.8 + 0.3 * math.sqrt(area_ha), 1.0, 3.0))
                depth = 1.0   # FORMAT.md: depth >= 1 (the mod clamps to 1 anyway)
                recs.append((width, depth, 4, lat, lon, surf))
                stats["kept"] += 1
                stats["keptConfirmed"] += int(conf[0])
                stats["keptLarge"] += int(not conf[0])
                stats["keptSparse"] += int(in_sparse and not conf[0] and a[0] < sure_cells)
                stats["vertices"] += len(P)
                kx = math.cos(math.radians(float(lat.mean())))
                ckm = float(np.sum(np.hypot(np.diff(lon) * kx, np.diff(lat)))) * 111.195
                stats["km"] += ckm
                sq_km["sparse" if in_sparse else "dense"] += ckm
            owner[R0:R1, C0:C1] = ow
    stats["km"] = round(stats["km"], 1)
    stats["kmBySquares"] = {k: round(v, 1) for k, v in sq_km.items()}
    log(f"  derived streams: {stats}")
    return recs, stats
