"""Microsoft US Building Footprints (ODbL 1.0, © Microsoft): machine-traced outlines from aerial imagery, one GeoJSON
file per state, downloaded whole (no per-place queries), cached, and read with GDAL. They fill the gaps where
OpenStreetMap has no building (buildings.py merge_ms: an OSM building always wins where the two overlap).

Data: https://github.com/microsoft/USBuildingFootprints (the per-state links in its README)
Licence: Open Data Commons Open Database License (ODbL) 1.0. Anything built from it is a Derivative Database under
the ODbL: it stays in buildings.rwb with the OSM footprints (docs/DATA-LICENSES.md).
"""
from __future__ import annotations

import os
import time
import zipfile
from pathlib import Path

import numpy as np

import source_3dep

URL = "https://minedbuildings.z5.web.core.windows.net/legacy/usbuildings-v2/{state}.geojson.zip"
SOURCE_NAME = "Microsoft US Building Footprints (© Microsoft, ODbL 1.0)"
LICENCE = "ODbL-1.0"
ATTRIBUTION = "© Microsoft (US Building Footprints)"


def _verify_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as z:
        if not any(n.lower().endswith(".geojson") for n in z.namelist()):
            raise ValueError("no .geojson in the zip")


def get_zip(state: str, cache_dir: Path, log=print) -> Path:
    """The state's footprint file (e.g. state='Oregon'), from the cache when it is there and still the same on the
    server (or the server cannot be reached), else downloaded whole."""
    url = URL.format(state=state)
    item = source_3dep.head_item(url, f"MS footprints {state}", cache_dir, "msbuildings", log=log)
    return source_3dep.download(item, cache_dir, log=log, subdir="msbuildings", verify=_verify_zip)


def read(zip_path: Path, bounds, log=print):
    """Footprint polygons (shapely, lon/lat) whose box meets bounds (south, west, north, east)."""
    import pyogrio.raw
    import shapely
    with zipfile.ZipFile(zip_path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".geojson"))
    south, west, north, east = bounds
    t0 = time.time()
    _meta, _f, geom, _data = pyogrio.raw.read(f"/vsizip/{Path(zip_path).as_posix()}/{name}", bbox=(west, south, east, north),
                                             columns=[])
    g = shapely.from_wkb(geom)
    log(f"  MS footprints: {len(g)} polygons in the box, read in {time.time() - t0:.0f} s")
    return g


def osm_points(pbf: Path, bounds, cache_dir: Path, log=print):
    """OSM points that say what a building is: (lon, lat, amenity, shop, office, name) arrays. GDAL keeps those keys in
    other_tags on the points layer, so they are read from there."""
    import re
    import pyogrio.raw
    import shapely
    import source_osm
    os.environ["OSM_CONFIG_FILE"] = str(source_osm._osmconf(cache_dir))
    south, west, north, east = bounds
    meta, _f, geom, data = pyogrio.raw.read(str(pbf), layer="points", bbox=(west, south, east, north),
                                            where="other_tags LIKE '%amenity%' OR other_tags LIKE '%shop%' "
                                                  "OR other_tags LIKE '%office%'")
    cols = dict(zip(meta["fields"], data))
    g = shapely.from_wkb(geom)
    tag = {k: re.compile(r'"%s"=>"([^"]*)"' % k) for k in ("amenity", "shop", "office")}
    out = {"lon": [], "lat": [], "amenity": [], "shop": [], "office": [], "name": []}
    for k in range(len(g)):
        ot = cols["other_tags"][k] or ""
        vals = {key: (m.group(1) if (m := rx.search(ot)) else "") for key, rx in tag.items()}
        if not any(vals.values()):
            continue
        out["lon"].append(g[k].x); out["lat"].append(g[k].y)
        for key in ("amenity", "shop", "office"):
            out[key].append(vals[key])
        out["name"].append(cols.get("name", [""] * len(g))[k] or "")
    log(f"  OSM points with amenity/shop/office: {len(out['lon'])}")
    return {k: (np.array(v) if k in ("lon", "lat") else v) for k, v in out.items()}
