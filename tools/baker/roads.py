"""Roads and railways step (FORMAT.md "Roads (format 1, trial)"): OpenStreetMap
ways -> roads.rwr, a separate ODbL file (docs/DATA-LICENSES.md).

Each way gets a class, a surface (OSM surface=, then tracktype=, then a default
per class), a width (width= or lanes=, else per class) and a height per vertex:
the baked DEM along the way, smoothed (running median, then Gaussian) and held
to a maximum grade per class. Bridges and tunnels are kept with a flag and a
straight height between their two ends (the mod builds a deck, or bores
through the ground).
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np
from scipy import ndimage

from grid import SPD

CLASSES = ["motorway", "trunk", "primary", "secondary", "tertiary", "link", "residential",
           "unclassified", "service", "track", "rail"]
SURFACES = ["asphalt", "concrete", "paving", "gravel", "dirt", "grass", "ballast"]
FLAG_BRIDGE, FLAG_TUNNEL, FLAG_FORD, FLAG_UNREVIEWED, FLAG_PRIVATE, FLAG_APPROACH = 1, 2, 8, 16, 32, 64

HIGHWAY_CLASS = {
    "motorway": 0, "trunk": 1, "primary": 2, "secondary": 3, "tertiary": 4,
    "motorway_link": 5, "trunk_link": 5, "primary_link": 5, "secondary_link": 5, "tertiary_link": 5,
    "residential": 6, "living_street": 6, "unclassified": 7, "road": 7, "service": 8, "track": 9,
}
RAILWAYS = {"rail", "narrow_gauge", "light_rail", "preserved"}
WIDTH = {0: 12.0, 1: 11.0, 2: 11.0, 3: 9.0, 4: 8.0, 5: 6.0, 6: 7.0, 7: 6.0, 8: 4.0, 9: 4.0, 10: 4.0}
SERVICE_WIDTH = {"driveway": 3.0, "alley": 4.0, "parking_aisle": 6.0}
MAX_GRADE = {0: 0.06, 1: 0.08, 2: 0.08, 3: 0.10, 4: 0.10, 5: 0.08, 6: 0.14, 7: 0.14, 8: 0.16, 9: 0.20, 10: 0.03}
SURFACE_TAG = {
    "asphalt": 0, "paved": 0, "chipseal": 0, "concrete": 1, "concrete:plates": 1, "concrete:lanes": 1,
    "paving_stones": 2, "sett": 2, "cobblestone": 2, "unhewn_cobblestone": 2, "bricks": 2,
    "gravel": 3, "fine_gravel": 3, "compacted": 3, "pebblestone": 3, "unpaved": 3,
    "dirt": 4, "ground": 4, "earth": 4, "mud": 4, "sand": 4, "grass": 5, "grass_paver": 5,
}
TRACKTYPE = {"grade1": 3, "grade2": 3, "grade3": 3, "grade4": 4, "grade5": 4}
SPACING_M = 8.0
FILTERS = ("OSM highway motorway..tertiary (+links), residential, living_street, unclassified, road, service, "
           "track; railway rail, narrow_gauge, light_rail, preserved. Left out: area=yes. Bridges and tunnels: a straight height between their ends. Surface: "
           "surface=, then tracktype=, then per class (major and residential asphalt; unclassified, service "
           "outside towns and tracks gravel west of 121.8 W, dirt east of it). Height: baked DEM (before the "
           "edge ramp) along the way every <= 8 m, 5-vertex running median, Gaussian sigma 3 vertices, then "
           "held to a per-class maximum grade.")


def _num(s):
    try:
        return float(str(s).split(";")[0].strip().replace("m", "").strip())
    except (TypeError, ValueError):
        return None


def classify(tags: dict):
    """(class, surface, width, flags) or None to leave the way out."""
    hw, rw = tags.get("highway"), tags.get("railway")
    if tags.get("area") == "yes":
        return None
    flags = 0
    if tags.get("bridge") not in (None, "no"):
        flags |= FLAG_BRIDGE
    if tags.get("tunnel") not in (None, "no", "building_passage"):
        flags |= FLAG_TUNNEL
    if tags.get("ford") not in (None, "no"):
        flags |= FLAG_FORD
    if tags.get("tiger_reviewed", tags.get("tiger:reviewed")) == "no":   # GDAL names the field tiger_reviewed
        flags |= FLAG_UNREVIEWED
    if tags.get("access") in ("private", "no"):
        flags |= FLAG_PRIVATE
    if rw in RAILWAYS and hw is None:
        return 10, 6, WIDTH[10], flags
    if hw not in HIGHWAY_CLASS:
        return None
    cls = HIGHWAY_CLASS[hw]
    surf = SURFACE_TAG.get((tags.get("surface") or "").lower())
    if surf is None:
        surf = TRACKTYPE.get(tags.get("tracktype"))
    if surf is None:
        if cls <= 6:
            surf = 0
        elif cls == 9:
            surf = 3 if tags.get("_lon", -123.0) < -121.8 else 4
        else:
            surf = 3
    width = _num(tags.get("width"))
    if width is None or not 2 <= width <= 40:
        lanes = _num(tags.get("lanes"))
        if lanes and 1 <= lanes <= 10 and cls <= 7:
            width = lanes * 3.5 + (2.0 if cls <= 4 else 1.0)
        elif cls == 8:
            width = SERVICE_WIDTH.get(tags.get("service"), WIDTH[8])
        else:
            width = WIDTH[cls]
    return cls, surf, float(width), flags


def _densify(lon, lat):
    k = math.cos(math.radians(float(np.mean(lat))))
    seg = np.hypot(np.diff(lon) * k, np.diff(lat)) * 111_195.0
    n = np.maximum(1, np.ceil(seg / SPACING_M).astype(np.int64))
    t = np.concatenate([np.arange(m) / m for m in n])
    i = np.repeat(np.arange(len(seg)), n)
    return (np.append(lon[i] + (lon[i + 1] - lon[i]) * t, lon[-1]),
            np.append(lat[i] + (lat[i + 1] - lat[i]) * t, lat[-1]))


def _simplify(x, y, z, tol_xy=0.4, tol_z=0.25):
    """Indices to keep: Ramer-Douglas-Peucker in 3D (z scaled so tol_z counts like tol_xy)."""
    zs = z * (tol_xy / tol_z)
    keep = np.zeros(len(x), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(x) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        p0 = np.array([x[a], y[a], zs[a]])
        d = np.array([x[b], y[b], zs[b]]) - p0
        L = np.linalg.norm(d)
        pts = np.column_stack([x[a + 1:b], y[a + 1:b], zs[a + 1:b]]) - p0
        if L < 1e-9:
            dist = np.linalg.norm(pts, axis=1)
        else:
            dist = np.linalg.norm(np.cross(pts, d / L), axis=1)
        k = int(np.argmax(dist))
        if dist[k] > tol_xy:
            m = a + 1 + k
            keep[m] = True
            stack.append((a, m))
            stack.append((m, b))
    return np.nonzero(keep)[0]


def _key(lon, lat):
    return (int(round(float(lon) * 1e7)), int(round(float(lat) * 1e7)))


def _smooth(gz, lo, la, cls):
    z = ndimage.median_filter(gz, size=min(5, len(gz)), mode="nearest")
    z = ndimage.gaussian_filter1d(z, sigma=3, mode="nearest") if len(z) >= 4 else z
    kx = math.cos(math.radians(float(la.mean())))
    step = np.hypot(np.diff(lo) * kx, np.diff(la)) * 111_195.0
    g_max = MAX_GRADE[cls]
    for i in range(1, len(z)):
        lim = g_max * step[i - 1]
        z[i] = min(max(z[i], z[i - 1] - lim), z[i - 1] + lim)
    for i in range(len(z) - 2, -1, -1):
        lim = g_max * step[i]
        z[i] = min(max(z[i], z[i + 1] - lim), z[i + 1] + lim)
    return z


def _chains(items):
    """Bridges (or tunnels) that OSM splits into several ways, joined end to end: lists of (item index, reversed)."""
    ends = {}
    for i, it in enumerate(items):
        for e in (it["k0"], it["k1"]):
            ends.setdefault(e, []).append(i)
    seen, out = set(), []
    for i in range(len(items)):
        if i in seen:
            continue
        # walk back to a chain end, then forward
        cur, back_key = i, items[i]["k0"]
        for _ in range(len(items)):
            nxt = [j for j in ends.get(back_key, []) if j != cur and j not in seen]
            if len(ends.get(back_key, [])) != 2 or not nxt:
                break
            j = nxt[0]
            back_key = items[j]["k1"] if items[j]["k0"] == back_key else items[j]["k0"]
            cur = j
            if cur == i:
                break
        chain, key = [], back_key
        while cur is not None and cur not in seen:
            it = items[cur]
            rev = it["k0"] != key
            chain.append((cur, rev))
            seen.add(cur)
            key = it["k0"] if rev else it["k1"]
            nb = [j for j in ends.get(key, []) if j not in seen]
            cur = nb[0] if len(ends.get(key, [])) == 2 and nb else None
        out.append(chain)
    return out


def _raise_approaches(ways, raise_to, stats):
    """Build up the roads leading to the low end of a level bridge: an embankment rising at the road's maximum grade
    to the deck, carried on along joining roads as far as it reaches. Raised ways get FLAG_APPROACH (the mod lets
    them stand higher above the ground than ordinary roads)."""
    by_key = {}
    for w in ways:
        if w["flags"] & (FLAG_BRIDGE | FLAG_TUNNEL):
            continue
        by_key.setdefault(w["k0"], []).append(w)
        by_key.setdefault(w["k1"], []).append(w)
    queue = list(raise_to.items())
    raised = 0
    while queue:
        key, need = queue.pop()
        for w in by_key.get(key, []):
            kx = math.cos(math.radians(float(w["lat"].mean())))
            d = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(w["lon"]) * kx, np.diff(w["lat"])) * 111_195.0)])
            g = MAX_GRADE[w["cls"]]
            target = need - g * (d if w["k0"] == key else d[-1] - d)
            z = w["z"]
            if not np.any(target > z + 0.05):
                continue
            w["z"] = np.maximum(z, target)
            if not w["flags"] & FLAG_APPROACH:
                raised += 1
            w["flags"] |= FLAG_APPROACH
            other, at_other = (w["k1"], target[-1]) if w["k0"] == key else (w["k0"], target[0])
            if at_other > z[-1 if w["k0"] == key else 0] + 0.05 and at_other > raise_to.get(other, -1e9):
                raise_to[other] = at_other
                queue.append((other, at_other))
    stats["approachesRaised"] = raised


def _bilinear(a, fi, fj):
    """Bilinear sample of a 2-D array at fractional rows fi and columns fj (clamped to the array), reading only the
    four samples around each point, so `a` can be a disk-backed array. As ndimage.map_coordinates(order=1,
    mode="nearest") on float32."""
    H, W = a.shape
    fi = np.clip(fi, 0, H - 1)
    fj = np.clip(fj, 0, W - 1)
    i0 = np.floor(fi).astype(np.int64)
    j0 = np.floor(fj).astype(np.int64)
    i1 = np.minimum(i0 + 1, H - 1)
    j1 = np.minimum(j0 + 1, W - 1)
    di = fi - i0
    dj = fj - j0
    v00, v01 = a[i0, j0].astype(np.float64), a[i0, j1].astype(np.float64)
    v10, v11 = a[i1, j0].astype(np.float64), a[i1, j1].astype(np.float64)
    top = v00 + (v01 - v00) * dj
    bot = v10 + (v11 - v10) * dj
    return (top + (bot - top) * di).astype(np.float32).astype(np.float64)


def build(cols, geoms, m, usable, log=print):
    """Road records: (cls, surface, width, flags, lat, lon, z). usable: grid mask where roads may be.

    Bridges and tunnels get a straight height from one end of their chain (OSM often splits a bridge into several ways)
    to the other; at each end, the height of the road that joins there, or else the ground."""
    import shapely
    H, W = m.H, m.W
    names = list(cols)
    n = len(geoms)
    stats = {"ways": n, "kept": 0, "skippedClass": 0, "bridges": 0, "tunnels": 0, "records": 0, "vertices": 0,
             "km": 0.0, "byClass": {}, "bySurface": {}}
    recs = []
    joins = {}       # endpoint -> road height there (ordinary roads only)
    special = []     # bridges and tunnels, done after the roads they join
    ways = []
    for k in range(n):
        tags = {name: cols[name][k] for name in names}
        g = geoms[k]
        if g is None or g.is_empty:
            continue
        xy = shapely.get_coordinates(g)
        if len(xy) < 2:
            continue
        tags["_lon"] = float(xy[0, 0])
        c = classify(tags)
        if c is None:
            stats["skippedClass"] += 1
            continue
        cls, surf, width, flags = c
        lon, lat = _densify(xy[:, 0], xy[:, 1])
        fi = (90.0 - lat) * SPD - m.I0 - 0.5
        fj = (lon + 180.0) * SPD - m.J0 - 0.5
        I, J = np.round(fi).astype(np.int64), np.round(fj).astype(np.int64)
        inm = (I >= 0) & (I < H) & (J >= 0) & (J < W)
        ok = inm.copy()
        ok[inm] = usable[I[inm], J[inm]]
        if ok.sum() < 2:
            continue
        ground = _bilinear(m.e, fi, fj)  # (m.e may be a disk-backed array: read only the samples needed)
        stats["kept"] += 1
        w = {"cls": cls, "surf": surf, "width": width, "flags": flags, "lon": lon, "lat": lat, "ok": ok,
             "ground": ground, "k0": _key(lon[0], lat[0]), "k1": _key(lon[-1], lat[-1])}
        if flags & FLAG_TUNNEL:
            stats["tunnels"] += 1
            special.append(w)
        elif flags & FLAG_BRIDGE:
            stats["bridges"] += 1
            special.append(w)
        else:
            w["z"] = _smooth(ground.copy(), lon, lat, cls)
            joins.setdefault(w["k0"], w["z"][0])
            joins.setdefault(w["k1"], w["z"][-1])
            ways.append(w)
    raise_to = {}    # endpoint -> height a bridge's approach must reach there
    for kind in (FLAG_BRIDGE, FLAG_TUNNEL):
        items = [w for w in special if (w["flags"] & FLAG_TUNNEL) == (kind & FLAG_TUNNEL)]
        for chain in _chains(items):
            parts = []
            for idx, rev in chain:
                w = items[idx]
                lo, la = (w["lon"][::-1], w["lat"][::-1]) if rev else (w["lon"], w["lat"])
                kx = math.cos(math.radians(float(la.mean())))
                d = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(lo) * kx, np.diff(la)) * 111_195.0)])
                parts.append((w, rev, d))
            total = sum(p[2][-1] for p in parts)
            # mistagged: a whole logging road or a long driveway marked as a bridge. Real bridges in Oregon are under
            # 3 km (the Astoria-Megler bridge is the exception), service and track bridges under ~300 m
            if kind == FLAG_BRIDGE and (total > 3000 or (min(p[0]["cls"] for p in parts) >= 8 and total > 300)):
                for w, rev, d in parts:
                    w["flags"] &= ~FLAG_BRIDGE
                    w["z"] = _smooth(w["ground"].copy(), w["lon"], w["lat"], w["cls"])
                    ways.append(w)
                stats["bridgesDropped"] = stats.get("bridgesDropped", 0) + len(parts)
                continue
            first, last = parts[0], parts[-1]
            g0 = first[0]["ground"][-1] if first[1] else first[0]["ground"][0]
            g1 = last[0]["ground"][0] if last[1] else last[0]["ground"][-1]
            k0 = first[0]["k1"] if first[1] else first[0]["k0"]
            k1 = last[0]["k0"] if last[1] else last[0]["k1"]
            z0, z1 = joins.get(k0, g0), joins.get(k1, g1)
            if kind == FLAG_BRIDGE:
                # bridges are level, at the higher end's height; the road at the lower end is built up to meet it
                deck = max(z0, z1)
                for k, zk in ((k0, z0), (k1, z1)):
                    if k in joins and deck - zk > 0.25:
                        raise_to[k] = max(raise_to.get(k, -1e9), deck)
                z0 = z1 = deck
            off = 0.0
            for w, rev, d in parts:
                t = (off + d) / max(total, 1e-6)
                z = z0 + (z1 - z0) * t
                w["z"] = z[::-1].copy() if rev else z
                off += d[-1]
                ways.append(w)
    _raise_approaches(ways, raise_to, stats)
    for wi in range(len(ways)):
        w, ways[wi] = ways[wi], None     # each way's arrays go as soon as it is emitted
        cls, surf, width, flags = w["cls"], w["surf"], w["width"], w["flags"]
        lat, lon, ok, zall = w["lat"], w["lon"], w["ok"], w["z"]
        # runs inside the usable area
        e = 0
        while e < len(ok):
            if not ok[e]:
                e += 1
                continue
            s = e
            while e < len(ok) and ok[e]:
                e += 1
            if e - s < 2:
                continue
            la, lo, z = lat[s:e], lon[s:e], zall[s:e]
            kx = math.cos(math.radians(float(la.mean())))
            keep = _simplify(lo * kx * 111_195.0, la * 111_195.0, z)
            la, lo, z = la[keep], lo[keep], z[keep].astype(np.float32)
            recs.append((cls, surf, width, flags, la.copy(), lo.copy(), z))
            stats["records"] += 1
            stats["vertices"] += len(la)
            km = float(np.sum(np.hypot(np.diff(lo) * kx, np.diff(la)))) * 111.195
            stats["km"] += km
            stats["byClass"][CLASSES[cls]] = round(stats["byClass"].get(CLASSES[cls], 0) + km, 1)
            stats["bySurface"][SURFACES[surf]] = round(stats["bySurface"].get(SURFACES[surf], 0) + km, 1)
    stats["km"] = round(stats["km"], 1)
    log(f"  roads: {stats}")
    return recs, stats


def write_rwr(path: Path, recs, sources, baked, licence, attribution) -> int:
    hdr = json.dumps({"format": 1, "count": len(recs), "sources": sources, "licence": licence,
                      "attribution": attribution, "baked": baked, "classes": CLASSES, "surfaces": SURFACES,
                      "flags": {"bridge": FLAG_BRIDGE, "tunnel": FLAG_TUNNEL, "ford": FLAG_FORD,
                                "unreviewed": FLAG_UNREVIEWED, "private": FLAG_PRIVATE,
                                "approach": FLAG_APPROACH},
                      "filters": FILTERS}, separators=(",", ":")).encode("utf-8")
    vt = np.dtype([("lat", "<f8"), ("lon", "<f8"), ("z", "<f4")])
    with open(path, "wb") as f:
        f.write(b"RWR1")
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        for cls, surf, width, flags, lat, lon, z in recs:
            f.write(struct.pack("<IBBHf", len(lat), cls, surf, flags, width))
            v = np.empty(len(lat), dtype=vt)
            v["lat"], v["lon"], v["z"] = lat, lon, z
            f.write(v.tobytes())
        return f.tell()
