"""Water step (FORMAT.md "Water (format 1, trial)").

Lines: NHDPlus HR flowlines -> water-lines.rwl records with a water surface
per vertex (running minimum of the baked elevation, propagated down the
network, floored at sea level 1.0 m).

Areas: NHD waterbodies (lake/pond 390, reservoir 436, estuary 493) and
NHDArea stream/river (460) -> wsurf raster; elev under them is lowered to
the bed.
"""
from __future__ import annotations

import math
import struct
import time
import warnings
from pathlib import Path

import numpy as np
from scipy import ndimage

import banded
import source_nhd
from grid import SPD

CFS_TO_M3S = 0.028316846592
SEA_SURFACE = 1.0          # FORMAT.md "Sea level"
MAX_SPACING_M = 30.0
TIDAL_REACH = 60           # samples (~600 m) from the sea fill that still count as the sea
TIDAL_MIN_DEPTH = 0.5      # m: tidal water's depth at its shore, when the bake has bathymetry
TIDAL_MAX_GUESS = 3.0      # m: the deepest the guessed bed of tidal water gets (0.5 m + 2 cm a metre from shore)
LINE_FCODES = {46006: 0, 55800: 2, 46003: 1}   # fcode -> flags
ORDER_WIDTH = {1: 1.5, 2: 2.5, 3: 4.0, 4: 7.0, 5: 12.0}
ORDER_DEPTH = {1: 1.0, 2: 1.0, 3: 1.5, 4: 2.0, 5: 2.5}
LAKE_FTYPES = (390, 436, 9390)   # 9390: NWI pond or lake (source_nwi), not an NHD FType
NWI_POND = 9390
ESTUARY_FTYPES = (493,)
RIVER_FTYPES = (460,)
FILTERS = ("NHDPlus HR NHDFlowline: FCode 46006 (perennial), 55800 (artificial path, flag 2), "
           "46003 (intermittent, flag 1) only if StreamOrde >= 2. Width/depth from QAMA "
           "(cfs -> m3/s): w = clamp(3 sqrt(Q), 1.5, 60), d = clamp(0.4 Q^0.35, 1, 5); "
           "else from StreamOrde. Surface: running minimum of baked elev (before the edge "
           "ramp) downstream, carried across confluences, floored at 1.0 m. Clipped to the "
           "coverage minus the edge ramp, and cut where a line enters the sea.")

warnings.filterwarnings("ignore", message="Measured")


# ------------------------------------------------------------------ reading

def load_nhd(bounds, cache_dir: Path, log=print, hu4s=None, area=None):
    south, west, north, east = bounds
    hu4s = hu4s or source_nhd.find_hu4(bounds, cache_dir, log=log, area=area)
    log(f"NHDPlus HR basins: {', '.join(hu4s)}")
    gdbs = [source_nhd.get_gdb(h, cache_dir, log=log) for h in hu4s]
    bbox = (west, south, east, north)
    import shapely
    lines = {"id": [], "fcode": [], "flowdir": [], "geom": [], "order": [], "q": [],
             "hs": [], "from": [], "to": []}
    polys = {"id": [], "ftype": [], "geom": []}
    for g in gdbs:
        c, geoms = source_nhd.read_layer(g, "NHDFlowline", ["NHDPlusID", "FCode", "FlowDir"], bbox=bbox)
        c = source_nhd.as_lower(c)
        ids = c["nhdplusid"].astype(np.float64)
        vaa = source_nhd.as_lower(source_nhd.read_layer(
            g, "NHDPlusFlowlineVAA", ["NHDPlusID", "StreamOrde", "HydroSeq", "FromNode", "ToNode"])[0])
        erom = source_nhd.as_lower(source_nhd.read_layer(g, "NHDPlusEROMMA", ["NHDPlusID", "QAMA"])[0])
        vk = vaa["nhdplusid"].astype(np.float64)
        lines["id"].append(ids)
        lines["fcode"].append(c["fcode"].astype(np.int64))
        lines["flowdir"].append(c["flowdir"].astype(np.int64))
        lines["geom"].append(geoms)
        lines["order"].append(source_nhd.lookup(ids, vk, vaa["streamorde"].astype(np.float64)))
        lines["hs"].append(source_nhd.lookup(ids, vk, vaa["hydroseq"].astype(np.float64)))
        lines["from"].append(source_nhd.lookup(ids, vk, vaa["fromnode"].astype(np.float64)))
        lines["to"].append(source_nhd.lookup(ids, vk, vaa["tonode"].astype(np.float64)))
        lines["q"].append(source_nhd.lookup(ids, erom["nhdplusid"].astype(np.float64),
                                            erom["qama"].astype(np.float64)))
        for layer, types in (("NHDWaterbody", LAKE_FTYPES + ESTUARY_FTYPES), ("NHDArea", RIVER_FTYPES)):
            pc, pg = source_nhd.read_layer(g, layer, ["NHDPlusID", "FType"], bbox=bbox,
                                           where=f"FType IN ({','.join(map(str, types))})")
            pc = source_nhd.as_lower(pc)
            polys["id"].append(pc["nhdplusid"].astype(np.float64))
            polys["ftype"].append(pc["ftype"].astype(np.int64))
            polys["geom"].append(shapely.force_2d(pg))
    for d in (lines, polys):
        for k in d:
            d[k] = np.concatenate(d[k])
    # Neighbouring basins can share a few features.
    _, first = np.unique(lines["id"], return_index=True)
    for k in lines:
        lines[k] = lines[k][np.sort(first)]
    _, first = np.unique(polys["id"], return_index=True)
    for k in polys:
        polys[k] = polys[k][np.sort(first)]
    log(f"  {len(lines['id'])} flowlines, {len(polys['id'])} water polygons in the box")
    return lines, polys, hu4s


def add_ponds(polys, ponds):
    """NWI ponds as water areas (FType 9390): burned first, so NHD's own water wins where both are."""
    if not len(ponds):
        return
    n = len(ponds)
    polys["id"] = np.concatenate([polys["id"], -np.arange(1, n + 1, dtype=np.float64)])
    polys["ftype"] = np.concatenate([polys["ftype"], np.full(n, NWI_POND, dtype=np.int64)])
    polys["geom"] = np.concatenate([polys["geom"], np.asarray(ponds, dtype=object)])


# ------------------------------------------------------------------ lines

def _width_depth(q_cfs, order):
    if q_cfs is not None and np.isfinite(q_cfs) and q_cfs > 0:
        q = q_cfs * CFS_TO_M3S
        return (float(np.clip(3 * math.sqrt(q), 1.5, 60)),
                float(np.clip(0.4 * q ** 0.35, 1, 5)))
    o = int(order) if np.isfinite(order) and order >= 1 else 1
    return ORDER_WIDTH.get(o, 20.0), ORDER_DEPTH.get(o, 3.0)


def _densify(lon, lat):
    """Insert points so no step is longer than MAX_SPACING_M."""
    k = math.cos(math.radians(float(np.mean(lat))))
    dx = np.diff(lon) * k * 111_195.0
    dy = np.diff(lat) * 111_195.0
    seg = np.hypot(dx, dy)
    n = np.maximum(1, np.ceil(seg / (MAX_SPACING_M * 0.999)).astype(np.int64))
    if (n == 1).all():
        return lon, lat
    t = np.concatenate([np.arange(m) / m for m in n])
    i = np.repeat(np.arange(len(seg)), n)
    lon2 = np.append(lon[i] + (lon[i + 1] - lon[i]) * t, lon[-1])
    lat2 = np.append(lat[i] + (lat[i + 1] - lat[i]) * t, lat[-1])
    return lon2, lat2


def build_lines(lines, m, inside, sea, log=print):
    """Returns (records, stats). Each record: (width, depth, flags, lat, lon, surface)."""
    import shapely
    fc = lines["fcode"]
    order = lines["order"]
    keep = np.isin(fc, list(LINE_FCODES)) & ~((fc == 46003) & ~(order >= 2))
    idx = np.nonzero(keep)[0]
    # Upstream first: HydroSeq is larger upstream. Lines without one go last.
    hs = np.where(np.isfinite(lines["hs"][idx]), lines["hs"][idx], -np.inf)
    idx = idx[np.argsort(-hs, kind="stable")]
    stats = {"kept": len(idx), "dropped": int((~keep).sum()), "reversed": 0,
             "flowdirUnknown": 0, "uphillRaw": 0, "seaClampAboveGround": 0,
             "vertices": 0, "km": 0.0}
    node_surface: dict[float, float] = {}
    recs = []
    H, W = m.H, m.W
    for li in idx:
        parts = shapely.get_parts(lines["geom"][li])
        coords = [shapely.get_coordinates(p) for p in parts if p is not None and not p.is_empty]
        coords = [c for c in coords if len(c) >= 2]
        if not coords:
            continue
        xy = np.concatenate(coords)  # parts are in digitised order
        lon, lat = _densify(xy[:, 0], xy[:, 1])
        I = np.floor((90.0 - lat) * SPD).astype(np.int64) - m.I0
        J = np.floor((lon + 180.0) * SPD).astype(np.int64) - m.J0
        inm = (I >= 0) & (I < H) & (J >= 0) & (J < W)
        Ic, Jc = np.clip(I, 0, H - 1), np.clip(J, 0, W - 1)
        ground = np.where(inm, m.e[Ic, Jc], np.inf).astype(np.float64)
        n_from, n_to = lines["from"][li], lines["to"][li]
        if lines["flowdir"][li] != 1:
            stats["flowdirUnknown"] += 1
            if inm[0] and inm[-1] and ground[0] < ground[-1]:
                lon, lat, I, J, inm, Ic, Jc, ground = (a[::-1] for a in (lon, lat, I, J, inm, Ic, Jc, ground))
                stats["reversed"] += 1
                n_from, n_to = n_to, n_from      # the line now runs the other way: so do its nodes
        elif inm[0] and inm[-1] and ground[-1] > ground[0] + 5:
            stats["uphillRaw"] += 1
        cap = node_surface.get(n_from, np.inf)
        g = ground.copy()
        g[0] = min(g[0], cap)
        surf = np.minimum.accumulate(g)
        if np.isfinite(surf[-1]) and np.isfinite(n_to):
            t = n_to
            node_surface[t] = min(node_surface.get(t, np.inf), float(surf[-1]))
        surf = np.maximum(surf, SEA_SURFACE)
        okv = inm & inside[Ic, Jc]
        seav = inm & sea[Ic, Jc]
        # Keep runs that are inside the coverage and not in the sea; a run that
        # ends at the sea keeps its first sea vertex so it reaches the shore.
        good = okv & ~seav
        w, d = _width_depth(lines["q"][li], order[li])
        flags = LINE_FCODES[int(fc[li])]
        n = len(good)
        k = 0
        while k < n:
            if not good[k]:
                k += 1
                continue
            e = k
            while e < n and good[e]:
                e += 1
            end = e + 1 if (e < n and seav[e] and okv[e]) else e
            if end - k >= 2:
                s = surf[k:end].astype(np.float32)
                stats["seaClampAboveGround"] += int(np.sum(s > ground[k:end] + 1e-3))
                recs.append((w, d, flags, lat[k:end].copy(), lon[k:end].copy(), s))
                stats["vertices"] += end - k
            k = e
    for r in recs:
        la, lo = r[3], r[4]
        kx = math.cos(math.radians(float(la.mean())))
        stats["km"] += float(np.sum(np.hypot(np.diff(lo) * kx, np.diff(la)))) * 111.195
    stats["records"] = len(recs)
    return recs, stats


FLAG_LAKE_PATH = 8


def mark_lake_paths(recs, polys, log=print):
    """Flag bit 3 on artificial paths (flag bit 1) that run through a lake or reservoir (NHD FType 390, 436): their
    water stands still in the mod, where a path through a river area runs. A path counts as in a lake when the middle
    of its vertices is inside one. Returns (records, number marked)."""
    import shapely
    lakes = [g for g, f in zip(polys["geom"], polys["ftype"]) if int(f) in (390, 436) and g is not None]
    if not lakes:
        return recs, 0
    tree = shapely.STRtree(lakes)
    out, n = [], 0
    for w, d, flags, lat, lon, s in recs:
        if flags & 2:
            k = len(lat) // 2
            pt = shapely.Point(float(lon[k]), float(lat[k]))
            if len(tree.query(pt, predicate="intersects")) > 0:
                flags |= FLAG_LAKE_PATH
                n += 1
        out.append((w, d, flags, lat, lon, s))
    return out, n


def write_rwl(path: Path, recs, sources, baked) -> int:
    import json
    hdr = json.dumps({"format": 1, "count": len(recs), "sources": sources,
                      "baked": baked, "filters": FILTERS}, separators=(",", ":")).encode("utf-8")
    vt = np.dtype([("lat", "<f8"), ("lon", "<f8"), ("surface", "<f4")])  # 20 bytes, packed
    with open(path, "wb") as f:
        f.write(b"RWL1")
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        for w, d, flags, lat, lon, s in recs:
            f.write(struct.pack("<IffI", len(lat), w, d, flags))
            v = np.empty(len(lat), dtype=vt)
            v["lat"], v["lon"], v["surface"] = lat, lon, s
            f.write(v.tobytes())
        return f.tell()


# ------------------------------------------------------------------ areas

import os
# REALWORLD_BAKER_COMPAT=1: the rules of baker 0.5.0 where the block-wise rework changed them (tidal reach, the
# latitude of the east-west spacing), to compare a bake with one made before the rework
COMPAT = os.environ.get("REALWORLD_BAKER_COMPAT") == "1"
TIDAL_SURF_MAX = 5.0       # m: water whose surface is higher than this is above the tide, even if joined to the sea


def fit_lakes(geoms, kind, m, valid_at, log=print):
    """lakes.fit for every lake (kind 1) of `geoms` on the mosaic: (surface by id, k + 1; {k: (its window in the mosaic, packed
    bits of the samples that are no water)}; its pools at other heights [(window, packed bits, surface)], whose surfaces follow
    the outlines' in the first; stats, with the indices of the outlines to leave out under "gone")."""
    import lakes
    H, W = m.H, m.W
    lut = np.full(len(geoms) + 1, np.nan, dtype=np.float32)
    notwater, gone, pools = {}, [], []
    st = {"lakes": 0, "partly": 0, "bankSamples": 0, "hangingSamples": 0, "poolSamples": 0}
    t0 = time.time()
    for k in np.nonzero(kind[1:] == 1)[0].tolist():
        win = lakes.window_of(geoms[k])
        if win is None:
            continue
        r0, r1 = max(win[0] - m.I0, 0), min(win[0] - m.I0 + win[2], H)
        c0, c1 = max(win[1] - m.J0, 0), min(win[1] - m.J0 + win[3], W)
        if r0 >= r1 or c0 >= c1:
            continue
        mask = lakes.burn(geoms[k], (r0 + m.I0, c0 + m.J0, r1 - r0, c1 - c0))
        sl = (slice(r0, r1), slice(c0, c1))
        ok = valid_at(sl)
        if not (mask & ok).any():
            continue
        s, keep, f, parts = lakes.fit(np.array(m.e[sl]), mask, ok)
        st["poolSamples"] += f["pool"]
        for h, (gr, gc), part in parts:
            pools.append(((r0 + gr.start, c0 + gc.start) + part.shape, np.packbits(part), h))
        st["lakes"] += 1
        st["bankSamples"] += f["bank"]
        st["hangingSamples"] += f["hang"]
        if not math.isfinite(s):
            gone.append(k)
            continue
        lut[k + 1] = s
        if f["hang"] or f["bank"] or f["pool"]:
            st["partly"] += 1
            notwater[k] = ((r0, c0, r1 - r0, c1 - c0), np.packbits(mask & ok & ~keep))
    st["gone"] = gone
    st["leftOut"] = len(gone)
    st["pools"] = len(pools)
    lut = np.concatenate([lut, np.array([h for *_, h in pools], dtype=np.float32)])
    log(f"  lakes fitted to the ground: {st['lakes']} ({len(gone)} left out, {st['partly']} in part, {len(pools)} pools at other heights) in {time.time() - t0:.0f} s")
    return lut, notwater, pools, st


def build_areas(polys, m, inside, sea, ramp_zone, sample_m, log=print, crm=None, crm_cols=None, ocean=None,
                wsurf=None, work=None, block=4096, tidal_surf_max=TIDAL_SURF_MAX):
    """Rasterise water areas, compute their surface into `wsurf` (float32, NaN = none) and lower `m.e` to the bed.
    `crm`: the bathymetry (NAVD88, NaN = none) on the mosaic's first `crm_cols` columns, for the beds of tidal water.
    `ocean`: the open sea; water joined to it (through water below `tidal_surf_max` and the shore next to it) is tidal.
    Each lake is first fitted to the ground on its own (lakes.fit): its surface is the median over its whole outline,
    whatever other water is burned over it; an outline that does not fit is left out, and so are the parts of one that are
    bank or would hang in the air. Works in blocks: the areas' ids go to a work array, the river
    filters and the distance to the shore are exact within their padding, and the tidal test runs on the columns
    that can reach the sea. Returns stats."""
    import rasterio.features
    import shapely
    from affine import Affine
    H, W = m.H, m.W
    crm_cols = W if crm_cols is None else crm_cols
    if ocean is None or COMPAT:
        ocean = sea
    if COMPAT:
        tidal_surf_max = np.inf
    if wsurf is None:
        wsurf = np.full((H, W), np.nan, dtype=np.float32)
    ft = polys["ftype"]
    # Burn order: NWI ponds, rivers, estuaries, then NHD lakes (later wins).
    order = np.concatenate([np.nonzero(ft == NWI_POND)[0],
                            np.nonzero(np.isin(ft, RIVER_FTYPES))[0],
                            np.nonzero(np.isin(ft, ESTUARY_FTYPES))[0],
                            np.nonzero(np.isin(ft, LAKE_FTYPES) & (ft != NWI_POND))[0]])
    geoms = np.asarray(polys["geom"], dtype=object)[order]
    kind = np.zeros(len(order) + 1, dtype=np.int8)      # 1 lake, 2 river/estuary
    kind[1:] = np.where(np.isin(ft[order], LAKE_FTYPES), 1, 2)
    bb = shapely.bounds(geoms) if len(geoms) else np.zeros((0, 4))
    good = np.isfinite(bb).all(axis=1)
    gr0 = np.where(good, np.floor((90.0 - bb[:, 3]) * SPD) - m.I0, 1e18)
    gr1 = np.where(good, np.floor((90.0 - bb[:, 1]) * SPD) - m.I0 + 1, -1e18)
    gc0 = np.where(good, np.floor((bb[:, 0] + 180.0) * SPD) - m.J0, 1e18)
    gc1 = np.where(good, np.floor((bb[:, 2] + 180.0) * SPD) - m.J0 + 1, -1e18)

    def valid_at(sl):
        return np.asarray(inside[sl]) & ~np.asarray(sea[sl]) & ~np.asarray(ramp_zone[sl])

    lut, notwater, pools, fst = fit_lakes(geoms, kind, m, valid_at, log)
    kind = np.concatenate([kind, np.ones(len(pools), dtype=np.int8)])     # a lake's pools at other heights: ids after the outlines'
    lost = np.zeros(len(order), dtype=bool)
    lost[fst.pop("gone")] = True

    def raster(R0, R1, C0, C1):
        sel = np.nonzero((gr0 <= R1) & (gr1 >= R0) & (gc0 <= C1) & (gc1 >= C0) & ~lost)[0]
        if not len(sel) and not pools:
            return np.zeros((R1 - R0, C1 - C0), dtype=np.int32)
        t = Affine(1 / SPD, 0, -180 + (m.J0 + C0) / SPD, 0, -1 / SPD, 90 - (m.I0 + R0) / SPD)
        ids = rasterio.features.rasterize(((geoms[k], int(k + 1)) for k in sel), out_shape=(R1 - R0, C1 - C0),
                                          transform=t, fill=0, dtype="int32", all_touched=False) if len(sel) else np.zeros(
                                              (R1 - R0, C1 - C0), dtype=np.int32)
        for k in sel:
            if k in notwater:
                (I, J, h, w), bits = notwater[k]
                a0, a1, b0, b1 = max(I, R0), min(I + h, R1), max(J, C0), min(J + w, C1)
                if a0 < a1 and b0 < b1:
                    off = np.unpackbits(bits, count=h * w).reshape(h, w)[a0 - I:a1 - I, b0 - J:b1 - J] > 0
                    sub = ids[a0 - R0:a1 - R0, b0 - C0:b1 - C0]
                    sub[off & (sub == k + 1)] = 0
        for q, ((I, J, h, w), bits, _) in enumerate(pools):       # where no other water is
            a0, a1, b0, b1 = max(I, R0), min(I + h, R1), max(J, C0), min(J + w, C1)
            if a0 < a1 and b0 < b1:
                on = np.unpackbits(bits, count=h * w).reshape(h, w)[a0 - I:a1 - I, b0 - J:b1 - J] > 0
                sub = ids[a0 - R0:a1 - R0, b0 - C0:b1 - C0]
                sub[on & (sub == 0)] = len(order) + 1 + q
        return ids

    def padded(r0, r1, c0, c1, p):
        R0, R1, C0, C1 = max(r0 - p, 0), min(r1 + p, H), max(c0 - p, 0), min(c1 + p, W)
        return R0, R1, C0, C1, (slice(r0 - R0, r1 - R0), slice(c0 - C0, c1 - C0))

    ids_all = work.array("areaids", (H, W), np.int32) if work is not None else np.zeros((H, W), dtype=np.int32)
    stats = {"polygons": 0, "samples": 0, "fit": fst}
    seen = np.zeros(len(kind), dtype=bool)
    counts = np.zeros(len(kind), dtype=np.int64)
    nlake = nriv = 0
    # Pass 1: ids; river surfaces (masked 210 m minimum filter, then masked 410 m mean, never above the DEM; needs
    # 30 samples around). Nothing in m.e changes yet.
    P1 = 40
    for r0, r1, c0, c1 in _blocks(H, W, block):
        R0, R1, C0, C1, core = padded(r0, r1, c0, c1, P1)
        ids = raster(R0, R1, C0, C1)
        ids[~inside[R0:R1, C0:C1] | sea[R0:R1, C0:C1] | ramp_zone[R0:R1, C0:C1]] = 0
        ic = ids[core]
        if not ic.any():
            continue
        ids_all[r0:r1, c0:c1] = ic
        e = np.array(m.e[R0:R1, C0:C1])
        kd = kind[ids]
        area_c = ic > 0
        seen[np.unique(ic[area_c])] = True
        counts += np.bincount(ic[area_c], minlength=len(counts))
        stats["samples"] += int(area_c.sum())
        lk = kd[core] == 1
        nlake += int(lk.sum())
        riv = kd == 2
        if riv[core].any():
            x = np.where(riv, e, np.float32(1e4))
            mn = ndimage.minimum_filter(x, size=21)
            mn = np.where(riv, mn, 0).astype(np.float32)
            wsum = ndimage.uniform_filter(riv.astype(np.float32), size=41)
            vsum = ndimage.uniform_filter(mn, size=41)
            sm = (vsum / np.maximum(wsum, 1e-6))[core]
            rc = riv[core]
            ws = np.array(wsurf[r0:r1, c0:c1])
            ws[rc] = np.minimum(sm[rc], e[core][rc])
            wsurf[r0:r1, c0:c1] = ws
            nriv += int(rc.sum())
    stats["polygons"] = int(seen[1:].sum())
    if stats["samples"] == 0:
        return stats
    # Lakes: the surfaces lakes.fit found.
    for r0, r1, c0, c1 in _blocks(H, W, block):
        ic = np.array(ids_all[r0:r1, c0:c1])
        lk = kind[ic] == 1
        if lk.any():
            ws = np.array(wsurf[r0:r1, c0:c1])
            ws[lk] = lut[ic[lk]]
            wsurf[r0:r1, c0:c1] = ws
    # Tidal water: water joined to the sea has its surface at least at sea level. The DEM has a ~0.5-1.5 m
    # beach/surf strip up to ~500 m wide between the 0 m sea fill and the shore, so "joined" means within ~600 m of
    # the sea, or through low ground (<= 1.5 m, beaches and tidal flats) within ~2 km of it; and only through water
    # whose surface is at most tidal_surf_max (so a river joined to an estuary is tidal only up to where it rises).
    # Only the columns that can reach the sea (the bathymetry's, in a big bake) are looked at.
    Jt = crm_cols
    tidal_w = None
    if ocean[:, :Jt].any():
        # Everything is done in bands of rows (the three masks are recomputed from the layers where needed, the
        # filters read an overlap of their radius), so a state's sea does not have to fit in memory.
        alloc = work.array if work is not None else (lambda name, shape, dtype: np.zeros(shape, dtype=dtype))

        def sea_reach(r0, r1, size):
            rad = size // 2
            R0, R1 = max(r0 - rad, 0), min(r1 + rad, H)
            f = ndimage.maximum_filter(np.asarray(ocean[R0:R1, :Jt]).astype(np.uint8), size=size)
            return f[r0 - R0:r1 - R0].astype(bool)

        joinable = alloc("tidal_join", (H, Jt), bool)
        for r0, r1 in _bands(H, 2048):
            a = np.asarray(ids_all[r0:r1, :Jt]) > 0
            cand = a & (np.asarray(wsurf[r0:r1, :Jt]) <= tidal_surf_max)
            low = np.asarray(m.e[r0:r1, :Jt]) <= 1.5
            sea_b = sea_reach(r0, r1, 2 * TIDAL_REACH + 1)
            sea_b |= low & ~a & sea_reach(r0, r1, 401)      # only within ~2 km of the sea
            joinable[r0:r1] = cand | sea_b
        tidal_w = alloc("tidal", (H, Jt), bool)
        banded.keep_components(joinable, lambda r0, r1: ocean[r0:r1, :Jt], tidal_w, H, Jt, structure=np.ones((3, 3)))
        for r0, r1 in _bands(H, 2048):
            cand = (np.asarray(ids_all[r0:r1, :Jt]) > 0) & (np.asarray(wsurf[r0:r1, :Jt]) <= tidal_surf_max)
            tidal_w[r0:r1] &= cand
        del joinable
        for r0, r1 in _bands(H, 2048):
            t = tidal_w[r0:r1]
            if t.any():
                ws = np.array(wsurf[r0:r1, :Jt])
                ws[t] = np.maximum(ws[t], SEA_SURFACE)
                wsurf[r0:r1, :Jt] = ws
        stats["tidalSamples"] = int(tidal_w.sum())
    else:
        stats["tidalSamples"] = 0
    # Pass 2, the beds: depth grows from 1 m at the shore to min(10, 1 + 0.05 d), d the distance to the shore (exact
    # to 180 m, where the depth stops growing, within the padding). Tidal water, when the bake has bathymetry: a
    # gentler guess (Oregon's estuaries are mostly flats a metre or two deep), and the bathymetry where it is deeper
    # than that (its channels; much of the model inside the bays is only the lidar's water surface, about 1 m, so it
    # cannot be used alone).
    P2 = 48
    ntb = 0
    for r0, r1, c0, c1 in _blocks(H, W, block):
        R0, R1, C0, C1, core = padded(r0, r1, c0, c1, P2)
        mk = np.array(ids_all[r0:r1, c0:c1]) > 0
        if not mk.any():
            continue
        ap = np.array(ids_all[R0:R1, C0:C1]) > 0
        sx = sample_m * math.cos(math.radians(90 - (m.I0 + ((r0 + r1) / 2 if not COMPAT else H / 2)) / SPD))
        if ap.all():
            dist = np.full(mk.shape, 1e6, dtype=np.float32)
        else:
            dist = ndimage.distance_transform_edt(ap, sampling=(sample_m, sx))[core].astype(np.float32)
        dist = np.maximum(dist - min(sx, sample_m), 0)
        depth = np.minimum(10.0, 1 + 0.05 * dist)
        td = None
        if crm is not None and tidal_w is not None and c0 < Jt:
            td = np.zeros(mk.shape, dtype=bool)
            cc = min(c1, Jt)
            td[:, :cc - c0] = tidal_w[r0:r1, c0:cc]
            td &= mk
            depth[td] = np.minimum(TIDAL_MAX_GUESS, TIDAL_MIN_DEPTH + 0.02 * dist[td])
        es = np.array(m.e[r0:r1, c0:c1])
        surf = np.array(wsurf[r0:r1, c0:c1])
        es[mk] = np.minimum(es[mk], surf[mk] - depth[mk])
        if td is not None and td.any():
            cb = np.full(mk.shape, np.nan, dtype=np.float32)
            cc = min(c1, Jt)
            cb[:, :cc - c0] = crm[r0:r1, c0:cc]
            real = td & np.isfinite(cb) & (cb < es)
            es[real] = cb[real]
            ntb += int(real.sum())
        m.e[r0:r1, c0:c1] = es
    if crm is not None:
        stats["tidalBathymetrySamples"] = ntb
    # Per-type stats.
    stats["lakeSamples"] = nlake
    stats["riverEstuarySamples"] = nriv
    ft_o = ft[order]
    stats["byType"] = {int(k): int(counts[1:len(order) + 1][ft_o == k].sum()) for k in np.unique(ft)}
    return stats


def _bands(n, step):
    for r0 in range(0, n, step):
        yield r0, min(n, r0 + step)


def _blocks(H, W, step):
    for r0 in range(0, H, step):
        for c0 in range(0, W, step):
            yield r0, min(H, r0 + step), c0, min(W, c0 + step)
