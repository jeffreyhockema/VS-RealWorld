"""Building uses (FORMAT.md "Building uses"): which of the baked footprints are petrol stations, supermarkets, schools and
so on, as one small ODbL file per state that ships in the mod (assets/realworld/config/uses/<state>.rwu).

    python tools/baker/uses.py oregon --cells D:/RealWorld/oregon --cache D:/RealWorld/baker-cache

It reads the cached OpenStreetMap extract (nothing is downloaded) and the bake's own .rwb files, and writes, for each
footprint whose use is known, one point inside the footprint and its kinds. The cell data is not touched: the mod asks
which points lie inside a footprint, so the file also fits another bake of the same buildings.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

# The kinds, by bit: the order is part of the file format (add new ones at the end). For each, OSM key -> values.
KINDS = {
    "fuel": {"amenity": "fuel"},
    "supermarket": {"shop": "supermarket wholesale", "building": "supermarket"},
    "convenience": {"shop": "convenience"},
    "pharmacy": {"amenity": "pharmacy", "shop": "chemist", "healthcare": "pharmacy"},
    "hardware": {"shop": "hardware doityourself trade building_materials agrarian"},
    "gunshop": {"shop": "weapons guns gun firearms"},
    "outdoor": {"shop": "outdoor sports fishing hunting"},
    "carrepair": {"shop": "car_repair tyres car_parts motorcycle_repair truck_repair"},
    "garage": {"building": "garage garages carport"},
    "police": {"amenity": "police", "building": "police"},
    "firestation": {"amenity": "fire_station", "building": "fire_station"},
    "hospital": {"amenity": "hospital clinic", "building": "hospital clinic", "healthcare": "hospital clinic"},
    "school": {"amenity": "school college university kindergarten", "building": "school college university kindergarten"},
    "library": {"amenity": "library", "building": "library"},
    "church": {"amenity": "place_of_worship", "building": "church chapel cathedral mosque synagogue temple religious"},
    "military": {"military": "base naval_base airfield barracks office depot ammunition armory armoury bunker yes",
                 "building": "military barracks bunker", "landuse": "military"},
}
NAMES = list(KINDS)
BIT = {k: 1 << i for i, k in enumerate(NAMES)}
KEYS = ["building", "amenity", "shop", "healthcare", "military", "landuse"]
LOOKUP = {}
for _k, _tags in KINDS.items():
    for _key, _vals in _tags.items():
        for _v in _vals.split():
            LOOKUP[_key, _v] = LOOKUP.get((_key, _v), 0) | BIT[_k]

HOMES = (0, 1)          # baked classes house, apartments: never take a use from the grounds they stand on or a point beside them
FARM = 4                # garages and sheds: not from a point beside them
OTHER, SMALL_M2 = 6, 400   # no use tag: up to this size the mod takes it for a home, and on a military base it is mostly housing
NEAR_M = 10.0           # a point outside every footprint gives its use to the nearest one within this distance
NEAR_FUEL_M = 30.0      # petrol stations are often mapped at the pumps, whose roof is no footprint
UNITS = 100_000         # a point's place in its cell: 1/100,000 degree, about 1.1 m
M_PER_DEG = 111_195.0
CELL = re.compile(r"^n(\d\d)w(\d\d\d)\.rwb$")


def bits_of(tags) -> int:
    b = 0
    for key, value in tags:
        for v in (value or "").lower().split(";"):
            b |= LOOKUP.get((key, v.strip()), 0)
    return b


def _osmconf(folder: Path, name: str) -> Path:
    """GDAL's osmconf.ini with our keys as fields; one file per reader, as several may run at once."""
    import pyogrio
    text = (Path(pyogrio.__file__).parent / "gdal_data" / "osmconf.ini").read_text(encoding="utf-8")
    out, section = [], None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1]
        if section in ("points", "multipolygons") and s.startswith("attributes="):
            line = "attributes=" + ",".join(["name", "type"] + KEYS if section == "multipolygons" else ["name"] + KEYS)
        out.append(line)
    path = folder / "osm" / f"realworld-uses-{name}.ini"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path


def read_layer(pbf: Path, cache: Path, layer: str):
    """What names a kind on one layer of the extract: kinds, is building, geometry (WKB)."""
    os.environ["OSM_CONFIG_FILE"] = str(_osmconf(cache, f"{pbf.name.split('-')[0]}-{layer}"))
    os.environ.setdefault("OSM_MAX_TMPFILE_SIZE", "2000")
    import pyogrio.raw
    where = " OR ".join("%s IS NOT NULL" % k for k in KEYS if k not in ("building", "landuse"))
    values = ",".join("'%s'" % v for (k, v) in LOOKUP if k == "building")
    where += f" OR building IN ({values}) OR building LIKE '%;%' OR landuse = 'military'"
    meta, _f, geom, data = pyogrio.raw.read(str(pbf), layer=layer, columns=KEYS, where=where)
    cols = dict(zip(meta["fields"], data))
    kinds, isb, wkb = [], [], []
    for i in range(len(geom)):
        b = bits_of((k, cols[k][i]) for k in KEYS) if geom[i] is not None else 0
        if b:
            kinds.append(b); wkb.append(bytes(geom[i]))
            isb.append(layer == "multipolygons" and (cols["building"][i] or "no") not in ("no", "roof"))
    return kinds, isb, wkb


def read_features(pbf: Path, cache: Path, log=print):
    """Everything in the extract that names a kind: (kinds, is building, WKB) arrays. The two layers are read side by side."""
    t0 = time.time()
    with ProcessPoolExecutor(2) as pool:
        parts = [j.result() for j in [pool.submit(read_layer, pbf, cache, layer) for layer in ("points", "multipolygons")]]
    kinds, isb, wkb = (sum((p[k] for p in parts), []) for k in range(3))
    log(f"  {len(parts[0][0])} points and {len(parts[1][0])} outlines with a use, read in {time.time() - t0:.0f} s")
    return np.array(kinds, dtype=np.uint32), np.array(isb, dtype=bool), np.array(wkb, dtype=object)


def read_rwb(path: Path):
    """A cell file's footprints: classes, first vertices (lon, lat) and outlines (lon/lat polygons)."""
    import shapely
    raw = path.read_bytes()
    assert raw[:4] == b"RWB1"
    at = 8 + struct.unpack_from("<I", raw, 4)[0]
    cls, counts, blocks = [], [], []
    view = memoryview(raw)
    rec = struct.Struct("<IIIBBHf")
    while at < len(raw):
        _id, length, n, c, _lv, _fl, _h = rec.unpack_from(raw, at)
        if n >= 3:
            cls.append(c); counts.append(n); blocks.append(view[at + 20:at + 20 + 16 * n])
        at += 8 + length
    if not cls:
        return np.zeros(0, np.uint8), np.zeros((0, 2)), np.zeros(0, object)
    v = np.frombuffer(b"".join(blocks), dtype="<f8").reshape(-1, 2)[:, ::-1]
    counts = np.array(counts)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    # rings closed by repeating each one's first vertex
    ring = np.repeat(np.arange(len(counts)), counts + 1)
    order = np.arange(len(ring)) - ring
    order[np.cumsum(counts + 1) - 1] = starts
    polys = shapely.polygons(shapely.linearrings(v[order], indices=ring))
    return np.array(cls, np.uint8), v[starts], polys


def match_cell(path: str, kinds, isb, wkb):
    """The points of one cell: lat units, lon units, kinds, and how many features found a footprint (by kind)."""
    import shapely
    lat0, lon0 = (int(x) for x in CELL.match(Path(path).name).groups())
    lon0 = -lon0
    cls, _first, polys = read_rwb(Path(path))
    used = np.zeros(len(polys), dtype=np.uint32)
    geoms = shapely.from_wkb(wkb)
    bad = ~shapely.is_valid(geoms)
    geoms[bad] = shapely.make_valid(geoms[bad])
    hit = np.zeros(len(geoms), dtype=bool)
    if len(polys) == 0 or len(geoms) == 0:
        return lat0, lon0, [], hit
    # metres east and north, so that distances are true
    kx = math.cos(math.radians(lat0 + 0.5)) * M_PER_DEG
    flat = lambda g: shapely.transform(g, lambda c: np.column_stack([(c[:, 0] - lon0) * kx, (c[:, 1] - lat0) * M_PER_DEG]))
    fp = flat(polys)
    fp[~shapely.is_valid(fp)] = shapely.make_valid(fp[~shapely.is_valid(fp)])
    inner = shapely.point_on_surface(fp)
    feats = flat(geoms)
    area = shapely.area(fp)
    point = shapely.get_type_id(feats) == 0
    tree, itree = shapely.STRtree(fp), shapely.STRtree(inner)
    home = np.isin(cls, HOMES)

    # building outlines and grounds: every footprint whose inner point they cover (a building's own, simplified, among them)
    areas = np.flatnonzero(~point)
    fi, pi = itree.query(feats[areas], predicate="intersects")
    fi = areas[fi]
    ok = isb[fi] | ~home[pi] & ~((cls[pi] == OTHER) & (area[pi] <= SMALL_M2) & (kinds[fi] == BIT["military"]))
    np.bitwise_or.at(used, pi[ok], kinds[fi[ok]])
    hit[fi[ok]] = True

    # points: the smallest footprint they lie in
    points = np.flatnonzero(point)
    fi, pi = tree.query(feats[points], predicate="intersects")
    fi = points[fi]
    order = np.lexsort((area[pi], fi))
    fi, pi = fi[order], pi[order]
    first = np.ones(len(fi), dtype=bool); first[1:] = fi[1:] != fi[:-1]
    np.bitwise_or.at(used, pi[first], kinds[fi[first]])
    hit[fi[first]] = True

    # points beside a footprint, and petrol stations' grounds without one: the nearest that is no home and no shed
    left = np.flatnonzero(~hit & (point | (kinds & BIT["fuel"] != 0)))
    fuel = kinds[left] & BIT["fuel"] != 0
    reach = np.where(fuel, NEAR_FUEL_M, NEAR_M)
    if len(left):
        fi, pi = tree.query(feats[left], predicate="dwithin", distance=reach)
        ok = ~home[pi] & (cls[pi] != FARM) & (area[pi] >= 25)
        fi, pi = fi[ok], pi[ok]
        d = shapely.distance(feats[left[fi]], fp[pi])
        order = np.lexsort((d, fi))
        fi, pi = fi[order], pi[order]
        first = np.ones(len(fi), dtype=bool); first[1:] = fi[1:] != fi[:-1]
        np.bitwise_or.at(used, pi[first], kinds[left[fi[first]]])
        hit[left[fi[first]]] = True

    # one point well inside each, on the file's grid; kept by the cell it lies in
    out = {}
    for k in np.flatnonzero(used):
        for tries in (inner[k], None):
            p = tries if tries is not None else shapely.maximum_inscribed_circle(fp[k], tolerance=0.2).coords[0]
            x, y = (p.x, p.y) if tries is not None else p
            u, v = math.floor(y / M_PER_DEG * UNITS), math.floor(x / kx * UNITS)
            snapped = shapely.Point((v + 0.5) / UNITS * kx, (u + 0.5) / UNITS * M_PER_DEG)
            if shapely.contains_properly(fp[k], snapped):
                break
        if 0 <= u < UNITS and 0 <= v < UNITS:
            out[u, v] = out.get((u, v), 0) | int(used[k])
    return lat0, lon0, [(u, v, k) for (u, v), k in sorted(out.items())], hit


def varint(out: bytearray, n: int):
    while n >= 128:
        out.append(n & 127 | 128); n >>= 7
    out.append(n)


def write(path: Path, cells, header: dict) -> int:
    """RWU1, header length, JSON header, then one zlib stream: per cell int8 lat, int16 lon, uint32 count and, in order of
    latitude, the latitudes (varint steps), the longitudes (3 bytes) and the kinds (varints)."""
    body = bytearray()
    for lat0, lon0, pts in cells:
        body += struct.pack("<bhI", lat0, lon0, len(pts))
        last = 0
        for u, _v, _k in pts:
            varint(body, u - last); last = u
        for _u, v, _k in pts:
            body += struct.pack("<I", v)[:3]
        for _u, _v, k in pts:
            varint(body, k)
    hdr = json.dumps(header, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"RWU1" + struct.pack("<I", len(hdr)) + hdr + zlib.compress(bytes(body), 9))
    return path.stat().st_size


def bake(state: str, cells: Path, cache: Path, out: Path, workers: int, log=print):
    import shapely
    t0 = time.time()
    pbf = cache / "osm" / f"{state}-latest.osm.pbf"
    info = sorted((cache / "osm").glob(f"{state}-*.osm.pbf.json"))[-1].name.split(".")[0]
    store = cache / "osm" / f"{info}-uses.npz"
    if store.exists() and store.stat().st_mtime > max(pbf.stat().st_mtime, Path(__file__).stat().st_mtime):
        z = np.load(store, allow_pickle=False)
        kinds, isb, blob, ends = z["kinds"], z["isb"], z["blob"].tobytes(), z["ends"]
        wkb = np.array([blob[a:b] for a, b in zip(np.concatenate([[0], ends[:-1]]), ends)], dtype=object)
    else:
        kinds, isb, wkb = read_features(pbf, cache, log)
        np.savez(store, kinds=kinds, isb=isb, blob=np.frombuffer(b"".join(wkb), np.uint8), ends=np.cumsum([len(w) for w in wkb]))
    log(f"  features by kind: " + ", ".join(f"{n} {int(np.sum(kinds & b != 0))}" for n, b in BIT.items()))
    box = shapely.bounds(shapely.from_wkb(wkb))
    files = sorted(p for p in cells.iterdir() if CELL.match(p.name))
    done, hit = [], np.zeros(len(kinds), dtype=bool)
    with ProcessPoolExecutor(workers) as pool:
        jobs = []
        for p in sorted(files, key=lambda p: -p.stat().st_size):
            la, lo = (int(x) for x in CELL.match(p.name).groups()); lo = -lo
            m = 0.002
            near = np.flatnonzero((box[:, 0] <= lo + 1 + m) & (box[:, 2] >= lo - m) & (box[:, 1] <= la + 1 + m) & (box[:, 3] >= la - m))
            jobs.append((near, pool.submit(match_cell, str(p), kinds[near], isb[near], wkb[near])))
        for near, job in jobs:
            la, lo, pts, h = job.result()
            hit[near] |= h
            if pts:
                done.append((la, lo, pts))
    done.sort(key=lambda c: c[:2])
    allk = np.array([k for c in done for _u, _v, k in c[2]], dtype=np.uint32)
    counts = {n: int(np.sum(allk & b != 0)) for n, b in BIT.items()}
    found = {n: f"{int(np.sum(hit & (kinds & b != 0)))}/{int(np.sum(kinds & b != 0))}" for n, b in BIT.items()}
    header = {"format": 1, "state": state, "source": f"OpenStreetMap, Geofabrik extract {info}", "licence": "ODbL-1.0",
              "attribution": "© OpenStreetMap contributors", "baked": time.strftime("%Y-%m-%d"), "units": UNITS,
              "kinds": NAMES, "count": len(allk), "counts": counts}
    size = write(out / f"{state}.rwu", done, header)
    log(f"  features that found a building: {found}")
    log(f"  {state}: {len(allk)} buildings, {size:,} bytes, {time.time() - t0:.0f} s: {counts}")


def main():
    root = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("state", help="the state's file name: oregon, washington, california, nevada, new-mexico")
    ap.add_argument("--cells", type=Path, required=True, help="the bake folder with the .rwb files")
    ap.add_argument("--cache", type=Path, default=Path(__file__).parent / "cache")
    ap.add_argument("--out", type=Path, default=root / "assets/realworld/config/uses")
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    bake(a.state, a.cells, a.cache, a.out, a.workers)


if __name__ == "__main__":
    main()
