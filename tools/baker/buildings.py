"""Buildings step (FORMAT.md "Buildings (format 1, trial)"): OpenStreetMap
building footprints -> buildings.rwb, a separate ODbL file (docs/DATA-LICENSES.md).

Each footprint is one polygon exterior ring (lon/lat) with a class, a level
count and a height where tagged. The mod uses them for optional ruins.
"""
from __future__ import annotations

import json
import math
import re
import struct
from pathlib import Path

import numpy as np

from grid import SPD

CLASSES = ["house", "apartments", "commercial", "industrial", "farm", "civic", "other"]
FLAG_LEVELS, FLAG_HEIGHT, FLAG_RUINS, FLAG_MS = 1, 2, 4, 8
_GROUPS = {
    0: "house detached residential semidetached_house bungalow cabin terrace static_caravan hut",
    1: "apartments dormitory hotel",
    2: "commercial retail office supermarket kiosk",
    3: "industrial warehouse manufacture hangar service",
    4: "barn farm farm_auxiliary shed garage garages greenhouse stable cowshed carport sty silo",
    5: "school church chapel public hospital civic government fire_station university college "
       "train_station kindergarten",
}
BUILDING_CLASS = {v: k for k, vs in _GROUPS.items() for v in vs.split()}
# Most footprints are building=yes; the use is often on the same polygon as amenity=, shop= or office=. A generic footprint
# takes its class from those (a school or church tagged building=yes + amenity=school stands as a public building's shell).
_AMENITY_GROUPS = {
    5: "school college university kindergarten place_of_worship townhall fire_station police library hospital clinic "
       "community_centre courthouse post_office public_building social_facility arts_centre theatre prison "
       "ranger_station events_venue",
    2: "restaurant fast_food cafe bank fuel pub bar pharmacy car_wash marketplace cinema ice_cream nightclub "
       "veterinary dentist doctors car_rental boat_rental",
}
AMENITY_CLASS = {v: k for k, vs in _AMENITY_GROUPS.items() for v in vs.split()}
GENERIC = {"yes", "building", "1"}
SKIP = {"no", "roof", "construction", "proposed"}
MIN_AREA_M2 = 12.0
TOL_M = 0.3
M_PER_DEG = 111_195.0
FILTERS = ("OSM building= (any value) polygons, closed ways and multipolygon relations; left out: building=no, roof, "
           "construction, proposed. Class by building= value (house, apartments, commercial, industrial, farm, civic; "
           "anything else, including yes, is other; a generic building=yes takes civic or commercial from amenity=, "
           "and commercial from shop= or office=, on the same polygon). Each polygon's outer ring only; footprints under 12 square "
           "metres dropped; rings simplified to 0.3 m. Kept where the centroid is in the usable area. Ruins flag: "
           "ruins=yes or abandoned=yes/building. Levels from building:levels, height from height= (feet converted). "
           "Gaps filled from Microsoft US Building Footprints where no OSM building overlaps the outline (flag 8); such a "
           "footprint takes amenity=, shop= or office= from an OSM point inside it or within 6 m, else counts as building=yes.")
MS_POINT_M = 6.0


def _levels(v):
    try:
        x = float(str(v).split(";")[0].strip().replace(",", "."))
    except (TypeError, ValueError):
        return 0
    return int(min(60, max(0, round(x)))) if math.isfinite(x) else 0


def _height(v):
    if v is None:
        return 0.0
    s = str(v).strip().lower()
    m = re.match(r"^(\d+(?:[.,]\d+)?)\s*(m|meters?|metres?|ft|feet|')?", s)
    if not m:
        return 0.0
    x = float(m.group(1).replace(",", "."))
    if m.group(2) in ("ft", "feet", "'"):
        x *= 0.3048
    return float(x) if 0 < x < 1000 else 0.0


def classify(tags: dict):
    """(class, levels, height, flags) or None to leave the building out."""
    b = (tags.get("building") or "").strip().lower()
    if not b or b in SKIP:
        return None
    flags = 0
    lv = _levels(tags.get("building_levels", tags.get("building:levels")))
    if lv:
        flags |= FLAG_LEVELS
    h = _height(tags.get("height"))
    if h:
        flags |= FLAG_HEIGHT
    if (tags.get("ruins") or "").lower() in ("yes", "true") or (tags.get("abandoned") or "").lower() in ("yes", "building"):
        flags |= FLAG_RUINS
    cls = BUILDING_CLASS.get(b, 6)
    if b in GENERIC:
        amenity = (tags.get("amenity") or "").strip().lower()
        if amenity in AMENITY_CLASS:
            cls = AMENITY_CLASS[amenity]
        elif (tags.get("shop") or "").strip() or (tags.get("office") or "").strip():
            cls = 2
    return cls, lv, h, flags


def build(cols, geoms, m, usable, log=print):
    """Building records: (cls, levels, flags, height, lat, lon). usable: grid mask where buildings may be."""
    import shapely
    H, W = m.H, m.W
    names = list(cols)
    stats = {"polygons": len(geoms), "records": 0, "skippedClass": 0, "tooSmall": 0, "outside": 0,
             "degenerate": 0, "vertices": 0, "ruins": 0, "byClass": {}}
    recs = []
    for k in range(len(geoms)):
        g = geoms[k]
        if g is None or g.is_empty:
            continue
        c = classify({n: cols[n][k] for n in names})
        if c is None:
            stats["skippedClass"] += 1
            continue
        cls, lv, h, flags = c
        if "source" in cols and cols["source"][k] == "ms":
            flags |= FLAG_MS
        parts = list(g.geoms) if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]
        for p in parts:
            if p.geom_type != "Polygon" or p.is_empty:
                continue
            ring = shapely.get_coordinates(p.exterior)
            lat0 = float(ring[:, 1].mean())
            kx = math.cos(math.radians(lat0)) * M_PER_DEG
            xy = np.column_stack([ring[:, 0] * kx, ring[:, 1] * M_PER_DEG])
            q = shapely.Polygon(xy)
            if not q.is_valid:
                q = shapely.make_valid(q)
                if q.geom_type != "Polygon":
                    stats["degenerate"] += 1
                    continue
            if q.area < MIN_AREA_M2:
                stats["tooSmall"] += 1
                continue
            cen = q.centroid
            lon_c, lat_c = cen.x / kx, cen.y / M_PER_DEG
            I = int(round((90.0 - lat_c) * SPD - m.I0 - 0.5))
            J = int(round((lon_c + 180.0) * SPD - m.J0 - 0.5))
            if not (0 <= I < H and 0 <= J < W and usable[I, J]):
                stats["outside"] += 1
                continue
            s = q.simplify(TOL_M, preserve_topology=True)
            if s.geom_type != "Polygon" or s.is_empty:
                s = q
            pts = shapely.get_coordinates(s.exterior)[:-1]
            if len(pts) < 3:
                stats["degenerate"] += 1
                continue
            lon, lat = pts[:, 0] / kx, pts[:, 1] / M_PER_DEG
            recs.append((cls, lv, flags, h, lat.copy(), lon.copy()))
            stats["records"] += 1
            stats["vertices"] += len(lat)
            stats["ruins"] += bool(flags & FLAG_RUINS)
            stats["byClass"][CLASSES[cls]] = stats["byClass"].get(CLASSES[cls], 0) + 1
    stats["fromMicrosoft"] = sum(1 for r in recs if r[2] & FLAG_MS)
    log(f"  buildings: {stats}")
    return recs, stats


def merge_ms(cols, geoms, ms_geoms, points, log=print):
    """OSM building columns and polygons with the Microsoft footprints added where OSM has no building: an MS outline that
    touches or overlaps any OSM building polygon is left out (OSM wins). A kept outline is building=yes, with amenity=,
    shop= or office= from the first OSM point inside it or within MS_POINT_M (GNIS schools, churches and post offices are
    amenity points), so classify() gives it a class as it would an OSM building; otherwise its class comes from its size.
    Adds a "source" column ("osm" or "ms")."""
    import shapely
    n0 = len(geoms)
    names = list(cols)
    osm = np.array([g if g is not None and not g.is_empty else shapely.Point() for g in geoms], dtype=object)
    ms = np.array([g for g in ms_geoms if g is not None and not g.is_empty], dtype=object)
    stats = {"ms": len(ms), "overlapOsm": 0, "kept": 0, "classedByPoint": 0}
    if len(ms) == 0:
        cols = dict(cols); cols["source"] = np.array(["osm"] * n0, dtype=object)
        log(f"  Microsoft footprints: {stats}")
        return cols, geoms
    tree = shapely.STRtree(osm)
    hit = tree.query(ms, predicate="intersects")
    overlap = np.zeros(len(ms), dtype=bool)
    overlap[hit[0]] = True
    keep = ms[~overlap]
    stats["overlapOsm"] = int(overlap.sum())
    stats["kept"] = len(keep)
    tags = {"amenity": [""] * len(keep), "shop": [""] * len(keep), "office": [""] * len(keep)}
    if points is not None and len(points["lon"]) and len(keep):
        pts = shapely.points(points["lon"], points["lat"])
        lat0 = float(np.mean(points["lat"]))
        # a distance in degrees that is at least MS_POINT_M in every direction at this latitude
        deg = MS_POINT_M / (M_PER_DEG * np.cos(np.radians(lat0)))
        ptree = shapely.STRtree(pts)
        pairs = ptree.query(keep, predicate="dwithin", distance=deg)
        best = {}
        for gi, pi in zip(pairs[0], pairs[1]):
            a = (points["amenity"][pi] or "").lower()
            rank = 0 if a in AMENITY_CLASS else 1 if (points["shop"][pi] or points["office"][pi]) else 2
            if rank < 2 and (gi not in best or rank < best[gi][0]):
                best[gi] = (rank, pi)
        for gi, (_r, pi) in best.items():
            for key in tags:
                tags[key][gi] = points[key][pi] or ""
        stats["classedByPoint"] = len(best)
    out = {}
    for name in names:
        col = list(cols[name])
        if name == "building":
            col += ["yes"] * len(keep)
        elif name in tags:
            col += tags[name]
        else:
            col += [None] * len(keep)
        out[name] = np.array(col, dtype=object)
    for key in tags:
        if key not in out:
            out[key] = np.array([None] * n0 + tags[key], dtype=object)
    out["source"] = np.array(["osm"] * n0 + ["ms"] * len(keep), dtype=object)
    log(f"  Microsoft footprints: {stats}")
    return out, list(geoms) + list(keep)


def attribution(with_ms: bool) -> str:
    """The attribution line for buildings.rwb: OSM, and Microsoft when its footprints filled gaps."""
    return "© OpenStreetMap contributors" + ("; © Microsoft (US Building Footprints)" if with_ms else "")


def write_rwb(path: Path, recs, sources, baked, licence, attribution) -> int:
    hdr = json.dumps({"format": 1, "count": len(recs), "sources": sources, "licence": licence,
                      "attribution": attribution, "baked": baked, "classes": CLASSES,
                      "flags": {"levels": FLAG_LEVELS, "height": FLAG_HEIGHT, "ruins": FLAG_RUINS, "microsoft": FLAG_MS},
                      "filters": FILTERS}, separators=(",", ":")).encode("utf-8")
    vt = np.dtype([("lat", "<f8"), ("lon", "<f8")])
    with open(path, "wb") as f:
        f.write(b"RWB1")
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        for cls, lv, flags, h, lat, lon in recs:
            f.write(struct.pack("<IBBHf", len(lat), cls, lv, flags, h))
            v = np.empty(len(lat), dtype=vt)
            v["lat"], v["lon"] = lat, lon
            f.write(v.tobytes())
        return f.tell()
