"""National Wetlands Inventory (US Fish & Wildlife Service, public domain): the
state geodatabases, downloaded whole (no per-place queries), cached and read
for an area.

Data: https://documentst.ecosphere.fws.gov/wetlands/data/State-Downloads/<ST>_geodatabase_wetlands.zip

Used for two things the stream map (NHD) lacks:
- ponds and small lakes with standing water most of the year (water areas);
- riverine polygons, which confirm small creeks the DEM shows but NHD does not
  map (derived streams).

The zips are untrusted data: extracted with path checks, read only through
GDAL's OpenFileGDB driver.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import source_3dep
import source_nhd

URL = "https://documentst.ecosphere.fws.gov/wetlands/data/State-Downloads/{st}_geodatabase_wetlands.zip"
SOURCE_NAME = "USFWS National Wetlands Inventory (public domain)"
# Cowardin water regimes with standing water most of the year: semipermanently,
# intermittently exposed, permanently and artificially flooded.
WET_REGIMES = set("FGHK")
POND_TYPES = ("Freshwater Pond", "Lake")
# system, class (UB unconsolidated bottom, AB aquatic bed, ...), regime letter
_CODE = re.compile(r"^(L[12]|P|R[1-5])([A-Z]{2})\d*([A-Z])?")


def get_gdb(state: str, cache_dir: Path, log=print) -> Path:
    url = URL.format(st=state.upper())
    item = source_3dep.head_item(url, f"NWI {state.upper()}", cache_dir, "nwi", log=log, allow_redirects=False)
    zpath = source_3dep.download(item, cache_dir, log=log, subdir="nwi", verify=source_nhd._verify_zip)
    return source_nhd.extract_once(zpath, item, log=log)


def regime(code: str) -> str:
    m = _CODE.match(code or "")
    return (m.group(3) or "") if m else ""


def load(bounds, cache_dir: Path, states=("OR",), log=print):
    """Ponds (lon/lat polygons, attribute codes) and riverine polygons in the box."""
    import pyogrio
    import pyogrio.raw
    import shapely
    from pyproj import Transformer
    south, west, north, east = bounds
    ponds, pond_codes, riverine = [], [], []
    for st in states:
        gdb = get_gdb(st, cache_dir, log=log)
        layer = f"{st.upper()}_Wetlands"
        crs = pyogrio.read_info(str(gdb), layer=layer)["crs"]
        to_lyr = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
        to_ll = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
        xs, ys = to_lyr.transform([west, east, west, east, (west + east) / 2, (west + east) / 2],
                                  [south, south, north, north, south, north])
        bbox = (min(xs), min(ys), max(xs), max(ys))
        meta, _f, geom, data = pyogrio.raw.read(
            str(gdb), layer=layer, columns=["ATTRIBUTE", "WETLAND_TYPE"], bbox=bbox,
            where="WETLAND_TYPE IN ('Freshwater Pond','Lake','Riverine')")
        cols = dict(zip(meta["fields"], data))
        g = shapely.from_wkb(geom)
        g = shapely.transform(g, lambda xy: np.column_stack(to_ll.transform(xy[:, 0], xy[:, 1])))
        g = shapely.force_2d(g)
        for code, typ, poly in zip(cols["ATTRIBUTE"], cols["WETLAND_TYPE"], g):
            if typ == "Riverine":
                riverine.append(poly)
            elif typ in POND_TYPES and regime(code) in WET_REGIMES:
                ponds.append(poly)
                pond_codes.append(code)
        log(f"  NWI {st}: {len(cols['ATTRIBUTE'])} pond/lake/riverine polygons in the box; "
            f"{len(ponds)} with standing water, {len(riverine)} riverine")
    return {"ponds": np.array(ponds, dtype=object), "pondCodes": np.array(pond_codes, dtype=object),
            "riverine": np.array(riverine, dtype=object)}
