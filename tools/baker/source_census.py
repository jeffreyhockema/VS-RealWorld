"""US state borders for a state-shaped coverage (bake.py --state).

Data: the Census Bureau's cartographic boundary file of all US states at 1:500,000
(https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip, about 3 MB, public domain). One whole-US
file is downloaded once into the cache; the state is picked from it locally, so no query names a place.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import source_3dep

URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip"
SOURCE_NAME = "US Census Bureau, Cartographic Boundary File cb_2024_us_state_500k (public domain)"


def _verify_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as z:
        if not any(n.lower().endswith(".shp") for n in z.namelist()):
            raise ValueError("no .shp in the zip")


def get_zip(cache_dir: Path, log=print) -> Path:
    item = source_3dep.head_item(URL, "Census state borders", cache_dir, "census", log=log)
    return source_3dep.download(item, cache_dir, log=log, subdir="census", verify=_verify_zip)


def state_geometry(name: str, cache_dir: Path, log=print):
    """The state's outline (shapely, lon/lat NAD83, which is WGS84 to well under a metre for this use)."""
    import shapely
    z = get_zip(cache_dir, log=log)
    with zipfile.ZipFile(z) as zf:
        shp = next(n for n in zf.namelist() if n.lower().endswith(".shp"))
    import pyogrio.raw
    _meta, _fid, geom, fields = pyogrio.raw.read(f"/vsizip/{Path(z).as_posix()}/{shp}", columns=["NAME", "STUSPS"])
    names, codes = fields
    for g, n, c in zip(geom, names, codes):
        if name.lower() in (str(n).lower(), str(c).lower()):
            return shapely.make_valid(shapely.from_wkb(g))
    raise SystemExit(f"--state {name}: not a US state name or postal code")



def all_states(cache_dir: Path, log=print) -> list[tuple[str, object]]:
    """(Census name, outline) of every state and territory in the file."""
    import shapely
    z = get_zip(cache_dir, log=log)
    with zipfile.ZipFile(z) as zf:
        shp = next(n for n in zf.namelist() if n.lower().endswith(".shp"))
    import pyogrio.raw
    _meta, _fid, geom, fields = pyogrio.raw.read(f"/vsizip/{Path(z).as_posix()}/{shp}", columns=["NAME"])
    return [(str(n), shapely.make_valid(shapely.from_wkb(g))) for g, n in zip(geom, fields[0])]


# ------------------------------------------------------------------ foreign land (the Canadian and Mexican borders)

# Natural Earth 1:10m Admin 0 countries (public domain, https://www.naturalearthdata.com; about 5 MB): only to find the
# land of Canada and Mexico that a state's buffer would reach into. One whole-world file, downloaded once.
NE_URL = "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip"
NE_SOURCE_NAME = "Natural Earth 1:10m Admin 0 countries (public domain)"
FOREIGN = ("CAN", "MEX")


def foreign_land(cache_dir: Path, log=print):
    """The land of the United States' neighbours (Canada and Mexico) as one lon/lat geometry."""
    import shapely
    item = source_3dep.head_item(NE_URL, "Natural Earth countries", cache_dir, "census", log=log)
    z = source_3dep.download(item, cache_dir, log=log, subdir="census", verify=_verify_zip)
    with zipfile.ZipFile(z) as zf:
        shp = next(n for n in zf.namelist() if n.lower().endswith(".shp"))
    import pyogrio.raw
    _meta, _fid, geom, fields = pyogrio.raw.read(f"/vsizip/{Path(z).as_posix()}/{shp}", columns=["ADM0_A3"])
    parts = [shapely.from_wkb(g) for g, a in zip(geom, fields[0]) if str(a) in FOREIGN]
    return shapely.make_valid(shapely.union_all(parts))


# ------------------------------------------------------------------ the states a bake folder's coverage touches

def folder_states(folder: Path, cache_dir: Path, log=print) -> list[str]:
    """Postal codes of every state a bake folder's coverage touches (geology.py and soil.py read their per-state data
    for these). The coverage is rebuilt as the bake builds it: the region's state outline plus its bufferKm (coverage.json
    "region"); a folder without that falls back to its bounds box. Same method as region.nwi_states."""
    import json
    import numpy as np
    import shapely
    from pyproj import Transformer
    import region
    cov = json.loads((Path(folder) / "coverage.json").read_text())
    reg = cov.get("region") or {}
    geom = None
    if reg.get("state") and reg.get("bufferKm") is not None:
        geom = state_geometry(reg["state"], cache_dir, log=log)
        to_m = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
        to_ll = Transformer.from_crs("EPSG:5070", "EPSG:4326", always_xy=True)
        gm = shapely.transform(geom, lambda a: np.column_stack(to_m.transform(a[:, 0], a[:, 1])))
        gm = gm.buffer(float(reg["bufferKm"]) * 1000.0)
        geom = shapely.transform(gm, lambda a: np.column_stack(to_ll.transform(a[:, 0], a[:, 1])))
    if geom is None:
        b = cov["bounds"]
        geom = shapely.box(b["west"], b["south"], b["east"], b["north"])
    return region.nwi_states(geom, cache_dir, log=log)
