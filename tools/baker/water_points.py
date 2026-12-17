"""Water points (FORMAT.md "Points: water-points.rwp"): mapped waterfalls and rapids.

NHDPlus HR (public domain) FType 487 = Waterfall, 431 = Rapids, read from the same
cached HU4 geodatabases as the water step: NHDPoint (waterfalls only in Oregon),
NHDLine (both) and NHDArea (rapids). Lines give a point every ~10 m, areas their
centroid plus an interior grid every ~20 m.
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np

import source_nhd
from grid import SPD

KINDS = ["waterfall", "rapids"]
FTYPE_KIND = {487: 0, 431: 1}
LINE_STEP_M = 10.0
AREA_STEP_M = 20.0
SNAP_M = 40.0             # a water line vertex this close gives the surface
DEDUP_M = 15.0
M_PER_DEG = 111_195.0


def _kx(lat):
    return math.cos(math.radians(lat))


def _line_points(g, step):
    """Points every ~step m along a (multi)line, including both ends."""
    import shapely
    out = []
    for p in shapely.get_parts(g):
        if p is None or p.is_empty:
            continue
        kx = _kx(p.centroid.y)
        # metres: scale x by cos(lat) first, so diagonal lines are not shortened by the factor
        length = shapely.length(shapely.transform(p, lambda c: c * [kx, 1.0])) * M_PER_DEG
        n = max(1, int(math.ceil(length / step)))
        for f in np.linspace(0, 1, n + 1):
            q = p.interpolate(f, normalized=True)
            out.append((q.y, q.x))
    return out


def _area_points(g, step):
    import shapely
    out = []
    for p in shapely.get_parts(g):
        if p is None or p.is_empty:
            continue
        c = p.representative_point() if not p.contains(p.centroid) else p.centroid
        out.append((c.y, c.x))
        x0, y0, x1, y1 = p.bounds
        dy = step / M_PER_DEG
        dx = step / (M_PER_DEG * _kx((y0 + y1) / 2))
        if (x1 - x0) < dx and (y1 - y0) < dy:
            continue
        xs, ys = np.meshgrid(np.arange(x0 + dx / 2, x1, dx), np.arange(y0 + dy / 2, y1, dy))
        pts = shapely.points(xs.ravel(), ys.ravel())
        for q in pts[shapely.contains(p, pts)]:
            out.append((q.y, q.x))
    return out


def load(hu4s, cache_dir: Path, bounds, log=print):
    """Returns (lat, lon, kind) arrays and a stats dict. Reads only cached GDBs."""
    south, west, north, east = bounds
    bbox = (west, south, east, north)
    lat, lon, kind = [], [], []
    stats = {"nhdPoint": 0, "nhdLine": 0, "nhdArea": 0}
    for h in hu4s:
        g = source_nhd.get_gdb(h, cache_dir, log=log)
        for layer, key in (("NHDPoint", "nhdPoint"), ("NHDLine", "nhdLine"), ("NHDArea", "nhdArea")):
            c, geoms = source_nhd.read_layer(g, layer, ["FType"], bbox=bbox, where="FType IN (487,431)")
            c = source_nhd.as_lower(c)
            ft = c["ftype"].astype(np.int64)
            for ftp, geom in zip(ft, geoms):
                if geom is None or geom.is_empty:
                    continue
                import shapely
                geom = shapely.force_2d(geom)
                if layer == "NHDPoint":
                    pts = [(p.y, p.x) for p in shapely.get_parts(geom)]
                elif layer == "NHDLine":
                    pts = _line_points(geom, LINE_STEP_M)
                else:
                    pts = _area_points(geom, AREA_STEP_M)
                stats[key] += 1
                for la, lo in pts:
                    lat.append(la); lon.append(lo); kind.append(FTYPE_KIND[int(ftp)])
    return np.array(lat), np.array(lon), np.array(kind, dtype=np.uint8), stats


def _dedup(lat, lon, kind):
    """Drop points of the same kind within DEDUP_M of an earlier one (grid hash)."""
    if not len(lat):
        return np.zeros(0, dtype=bool)
    kx = _kx(float(lat.mean()))
    x = lon * kx * M_PER_DEG
    y = lat * M_PER_DEG
    keep = np.ones(len(lat), dtype=bool)
    from scipy.spatial import cKDTree
    t = cKDTree(np.c_[x, y])
    for i, nb in enumerate(t.query_ball_point(np.c_[x, y], DEDUP_M)):
        if not keep[i]:
            continue
        for j in nb:
            if j > i and kind[j] == kind[i]:
                keep[j] = False
    return keep


def build(lat, lon, kind, m, usable, line_recs, log=print):
    """Clip to `usable`, give each point a surface. Returns (arrays dict, stats).
    Surface: nearest water-line vertex within SNAP_M, else the DEM (patched later
    from wsurf by apply_wsurf)."""
    from scipy.spatial import cKDTree
    stats = {"candidates": int(len(lat))}
    keep = _dedup(lat, lon, kind)
    lat, lon, kind = lat[keep], lon[keep], kind[keep]
    stats["afterDedup"] = int(len(lat))
    I = np.floor((90.0 - lat) * SPD).astype(np.int64) - m.I0
    J = np.floor((lon + 180.0) * SPD).astype(np.int64) - m.J0
    inm = (I >= 0) & (I < m.H) & (J >= 0) & (J < m.W)
    ok = inm.copy()
    ok[inm] = usable[I[inm], J[inm]]
    lat, lon, kind, I, J = lat[ok], lon[ok], kind[ok], I[ok], J[ok]
    dem = m.e[I, J].astype(np.float64)
    ok = np.isfinite(dem)
    lat, lon, kind, I, J, dem = lat[ok], lon[ok], kind[ok], I[ok], J[ok], dem[ok]
    surf = dem.copy()
    how = np.zeros(len(lat), dtype=np.uint8)   # 0 DEM, 1 water line, 2 wsurf
    kx = _kx(float(lat.mean())) if len(lat) else 1.0
    if len(lat) and line_recs:
        vl = np.concatenate([r[3] for r in line_recs])
        vo = np.concatenate([r[4] for r in line_recs])
        vs = np.concatenate([r[5] for r in line_recs]).astype(np.float64)
        t = cKDTree(np.c_[vo * kx * M_PER_DEG, vl * M_PER_DEG])
        d, k = t.query(np.c_[lon * kx * M_PER_DEG, lat * M_PER_DEG], distance_upper_bound=SNAP_M)
        hit = np.isfinite(d)
        surf[hit] = vs[k[hit]]
        how[hit] = 1
    stats["clipped"] = int(len(lat))
    stats["fromLine"] = int((how == 1).sum())
    return {"lat": lat, "lon": lon, "kind": kind, "surf": surf, "how": how, "I": I, "J": J}, stats


def apply_wsurf(pts, wsurf):
    """Points not snapped to a line take the water area surface under them if any."""
    if not len(pts["lat"]):
        return 0
    w = wsurf[pts["I"], pts["J"]].astype(np.float64)
    sel = (pts["how"] == 0) & np.isfinite(w)
    pts["surf"][sel] = w[sel]
    pts["how"][sel] = 2
    return int(sel.sum())


def write_rwp(path: Path, pts, sources, baked) -> int:
    n = len(pts["lat"])
    hdr = json.dumps({"format": 1, "count": n, "sources": sources, "baked": baked,
                      "kinds": KINDS}, separators=(",", ":")).encode("utf-8")
    rec = np.dtype([("kind", "u1"), ("r0", "u1"), ("r1", "<u2"),
                    ("lat", "<f8"), ("lon", "<f8"), ("surface", "<f4")])  # 24 bytes, packed
    a = np.zeros(n, dtype=rec)
    a["kind"], a["lat"], a["lon"], a["surface"] = pts["kind"], pts["lat"], pts["lon"], pts["surf"]
    with open(path, "wb") as f:
        f.write(b"RWP1")
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        f.write(a.tobytes())
        return f.tell()
