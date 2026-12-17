"""NHDPlus HR (USGS, public domain): find, download, cache and read the HU4
geodatabases that cover an area.

Data: https://prd-tnm.s3.amazonaws.com/StagedProducts/Hydrography/NHDPlusHR/VPU/Current/GDB/
      NHDPLUS_H_<hu4>_HU4_GDB.zip
HU4 lookup: tools/baker/hu4-oregon.json (WBD basins, shipped; no network call).

The zips are untrusted data: they are extracted (with path checks) into the
cache folder and only read through GDAL's OpenFileGDB driver.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import requests

import source_3dep

GDB_URL = ("https://prd-tnm.s3.amazonaws.com/StagedProducts/Hydrography/NHDPlusHR/"
           "VPU/Current/GDB/NHDPLUS_H_{hu4}_HU4_GDB.zip")
SOURCE_NAME = "USGS NHDPlus High Resolution (public domain)"


# the whole lower 48 (hu4_table.py); the older table of regions 16-18 only if it is missing
HU4_TABLE = Path(__file__).resolve().parent / "hu4-conus.json"
if not HU4_TABLE.exists():
    HU4_TABLE = HU4_TABLE.with_name("hu4-oregon.json")


def find_hu4(bounds, cache_dir: Path, log=print, area=None) -> list[str]:
    """The NHDPlus HR HU4 basins whose boundary touches the box, chosen locally from tools/baker/hu4-oregon.json
    (WBD basins of regions 16 to 18, fetched once with a query that names no place). No network call is made, so
    nothing about the bake's area leaves the machine. `cache_dir` is unused (kept for the callers)."""
    import shapely
    south, west, north, east = bounds
    table = json.loads(HU4_TABLE.read_text(encoding="utf-8"))
    box = shapely.box(west, south, east, north)
    if area is not None:
        # the coverage itself (a state's outline and buffer), grown 0.01 degree for the table's 500 m generalisation:
        # a box around a big state also takes in basins that never reach it
        box = shapely.make_valid(area).buffer(0.01).intersection(box)
    hits = []
    for huc4, b in table["basins"].items():
        for poly in b["polygons"]:
            if shapely.Polygon(poly[0], poly[1:]).intersects(box):
                hits.append(huc4)
                break
    if not hits:
        raise RuntimeError("no HU4 basin in the table touches the area; pass --hu4")
    return sorted(hits)


def _verify_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as z:
        if not any(".gdb/" in n for n in z.namelist()):
            raise ValueError("no .gdb folder in zip")


def _safe_extract(zpath: Path, dest: Path) -> None:
    dest = dest.resolve()
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if dest != target and dest not in target.parents:
                raise ValueError(f"unsafe path in zip: {info.filename}")
        z.extractall(dest)


def extract_once(zpath: Path, item: dict, log=print) -> Path:
    """Extract a downloaded geodatabase zip next to it (once per version of the zip, marked by its ETag) and return
    the .gdb folder. A new version of the zip replaces the old extraction completely, so no tables of the old
    version are left behind; an interrupted extraction (no marker) is started again from scratch."""
    import shutil
    xdir = zpath.parent / zpath.stem
    marker = xdir / ".extracted"
    stamp = item.get("etag") or str(zpath.stat().st_size)
    if not marker.exists() or marker.read_text() != stamp:
        log(f"  extracting {zpath.name}")
        with zipfile.ZipFile(zpath) as z:
            need = sum(i.file_size for i in z.infolist())
        source_3dep._check_space(zpath.parent, need, f"extracting {zpath.name}")
        if xdir.exists():
            shutil.rmtree(xdir)
        _safe_extract(zpath, xdir)
        marker.write_text(stamp)
    gdbs = list(xdir.glob("*.gdb"))
    if len(gdbs) != 1:
        raise RuntimeError(f"expected one .gdb in {xdir}, found {gdbs}")
    return gdbs[0]


GDB_LIST = ("https://prd-tnm.s3.amazonaws.com/?list-type=2&prefix=StagedProducts/Hydrography/NHDPlusHR/VPU/Current/GDB/"
            "NHDPLUS_H_{hu4}_HU4_")


def dated_gdb_url(hu4: str) -> str | None:
    """Some regions (15, 16, ...) publish their basins under dated names (NHDPLUS_H_1503_HU4_20220901_GDB.zip): the
    newest such file in the bucket's listing for this basin, or None."""
    import re
    r = requests.get(GDB_LIST.format(hu4=hu4), timeout=60)
    r.raise_for_status()
    keys = sorted(k for k in re.findall(r"<Key>([^<]+)</Key>", r.text)
                  if re.search(rf"NHDPLUS_H_{hu4}_HU4_\d{{8}}_GDB\.zip$", k))
    return "https://prd-tnm.s3.amazonaws.com/" + keys[-1] if keys else None


def get_gdb(hu4: str, cache_dir: Path, log=print) -> Path:
    url = GDB_URL.format(hu4=hu4)
    try:
        item = source_3dep.head_item(url, f"NHDPlus HR {hu4}", cache_dir, "nhdplushr", log=log, allow_redirects=False)
    except requests.HTTPError:
        dated = dated_gdb_url(hu4)
        if dated is None:
            raise
        log(f"  NHDPlus HR {hu4}: published as {dated.rsplit('/', 1)[1]}")
        item = source_3dep.head_item(dated, f"NHDPlus HR {hu4}", cache_dir, "nhdplushr", log=log, allow_redirects=False)
    zpath = source_3dep.download(item, cache_dir, log=log, subdir="nhdplushr", verify=_verify_zip)
    return extract_once(zpath, item, log=log)


def read_layer(gdb: Path, layer: str, columns, bbox=None, where=None):
    """Return (dict of column -> numpy array, list of shapely geometries or None)."""
    import pyogrio
    import pyogrio.raw
    import shapely
    if columns is not None:
        # field names are as the basin's file spells them: NHDPlusID in most, nhdplusid in the dated ones
        have = {f.lower(): f for f in pyogrio.read_info(str(gdb), layer=layer)["fields"]}
        columns = [have.get(c.lower(), c) for c in columns]
    meta, _fids, geom, data = pyogrio.raw.read(
        str(gdb), layer=layer, columns=columns, bbox=bbox, where=where,
        read_geometry=geom_wanted(layer))
    cols = {name: arr for name, arr in zip(meta["fields"], data)}
    geoms = shapely.from_wkb(geom) if geom is not None else None
    return cols, geoms


def geom_wanted(layer: str) -> bool:
    return not layer.lower().startswith(("nhdplusflowlinevaa", "nhdpluseromma"))


def list_layers(gdb: Path):
    import pyogrio
    return pyogrio.list_layers(str(gdb))


def as_lower(cols: dict) -> dict:
    return {k.lower(): v for k, v in cols.items()}


def lookup(keys: np.ndarray, table_keys: np.ndarray, table_vals: np.ndarray, missing=np.nan):
    """Vectorised join: values from table for each key (missing if absent)."""
    order = np.argsort(table_keys)
    tk = table_keys[order]
    tv = table_vals[order]
    pos = np.searchsorted(tk, keys)
    pos = np.clip(pos, 0, len(tk) - 1)
    hit = tk[pos] == keys
    out = np.full(len(keys), missing, dtype=np.float64)
    out[hit] = tv[pos[hit]]
    return out
