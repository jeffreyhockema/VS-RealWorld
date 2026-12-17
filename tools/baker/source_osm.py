"""OpenStreetMap (ODbL 1.0, © OpenStreetMap contributors): Geofabrik's state
extracts, downloaded whole (no per-place queries, no OSM servers), cached and
read with GDAL's OSM driver (bundled in pyogrio's wheels).

Data: https://download.geofabrik.de/<region>-latest.osm.pbf
The extract changes daily; a cached copy is reused for MAX_AGE_DAYS unless
--osm-refresh is given.

Anything built from this is a Derivative Database under the ODbL: keep it in
its own file and see docs/DATA-LICENSES.md.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np
import requests

import source_3dep

URL = "https://download.geofabrik.de/{region}-latest.osm.pbf"
SOURCE_NAME = "OpenStreetMap via Geofabrik (© OpenStreetMap contributors, ODbL 1.0)"
LICENCE = "ODbL-1.0"
ATTRIBUTION = "© OpenStreetMap contributors"
MAX_AGE_DAYS = 30
TAGS = ["name", "highway", "railway", "surface", "tracktype", "lanes", "width", "bridge", "tunnel",
        "layer", "service", "access", "usage", "ford", "area", "tiger:reviewed"]
BUILDING_TAGS = ["building", "building:levels", "height", "ruins", "abandoned", "start_date"]


def _verify_pbf(path: Path) -> None:
    with open(path, "rb") as f:
        head = f.read(16)
    if b"OSMHeader" not in head:
        raise ValueError("not an OSM PBF file")


def _http_date(value: str) -> str:
    """'Thu, 04 Dec 2026 21:05:00 GMT' -> '2026-12-04'; '' if it cannot be read."""
    from email.utils import parsedate_to_datetime
    try:
        return parsedate_to_datetime(value).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return ""


def _extract_date(path: Path) -> str:
    """The date of the Geofabrik extract: from the Last-Modified header kept beside the file, else the file's own date."""
    try:
        import json
        d = _http_date(json.loads(Path(str(path) + ".json").read_text()).get("lastModified", ""))
        if d:
            return d
    except (OSError, ValueError):
        pass
    return time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))


def get_pbf(region: str, cache_dir: Path, refresh=False, log=print) -> tuple[Path, str]:
    """The cached extract if it is under MAX_AGE_DAYS old (or --osm-refresh was not given and the server cannot be
    reached), else a fresh download. Returns (path, extract date YYYY-MM-DD)."""
    url = URL.format(region=region)
    tdir = cache_dir / "osm"
    tdir.mkdir(parents=True, exist_ok=True)
    path = tdir / Path(url).name
    if path.exists() and not refresh and time.time() - path.stat().st_mtime < MAX_AGE_DAYS * 86400:
        _verify_pbf(path)
        date = _extract_date(path)
        log(f"  OSM {region}: cached {path.stat().st_size / 1e6:.0f} MB, extract of {date}")
        return path, date
    try:
        item = source_3dep.head_item(url, f"OSM {region}", cache_dir, "osm", log=log)
    except Exception as e:  # noqa: BLE001
        if path.exists():
            _verify_pbf(path)
            log(f"  OSM {region}: cannot check for a newer extract ({e}); using the cached one")
            return path, _extract_date(path)
        raise
    got = source_3dep.download(item, cache_dir, log=log, subdir="osm", verify=_verify_pbf)
    if got != path:
        os.replace(got, path)
    # the file's date is now the download date, which restarts the MAX_AGE_DAYS clock
    os.utime(path, None)
    return path, _http_date(item["lastModified"]) or time.strftime("%Y-%m-%d")


def _osmconf(cache_dir: Path) -> Path:
    """GDAL's osmconf.ini with the tags we need reported as fields on lines."""
    import pyogrio
    src = Path(pyogrio.__file__).parent / "gdal_data" / "osmconf.ini"
    text = src.read_text(encoding="utf-8")
    out, section = [], None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1]
        if section == "lines" and s.startswith("attributes="):
            line = "attributes=" + ",".join(TAGS)
        if section == "multipolygons" and s.startswith("attributes="):
            have = s[len("attributes="):].split(",")
            line = "attributes=" + ",".join(have + [t for t in BUILDING_TAGS if t not in have])
        out.append(line)
    path = cache_dir / "osm" / "realworld-osmconf.ini"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path


def read_lines(pbf: Path, bounds, cache_dir: Path, log=print):
    """Roads and railways in the box: dict of tag -> array, and shapely line geometries (lon/lat)."""
    os.environ["OSM_CONFIG_FILE"] = str(_osmconf(cache_dir))
    os.environ.setdefault("OSM_MAX_TMPFILE_SIZE", "2000")
    import pyogrio.raw
    import shapely
    south, west, north, east = bounds
    t0 = time.time()
    meta, _f, geom, data = pyogrio.raw.read(
        str(pbf), layer="lines", columns=[t.replace(":", "_") for t in TAGS],   # GDAL turns ":" in a key into "_"
        bbox=(west, south, east, north),
        where="highway IS NOT NULL OR railway IS NOT NULL")
    cols = {k: v for k, v in zip(meta["fields"], data)}
    g = shapely.from_wkb(geom)
    log(f"  OSM lines: {len(g)} roads and railways in the box, read in {time.time() - t0:.0f} s")
    return cols, g


def read_buildings(pbf: Path, bounds, cache_dir: Path, log=print):
    """Building polygons in the box: dict of tag -> array, and shapely geometries (lon/lat)."""
    os.environ["OSM_CONFIG_FILE"] = str(_osmconf(cache_dir))
    os.environ.setdefault("OSM_MAX_TMPFILE_SIZE", "2000")
    import pyogrio.raw
    import shapely
    south, west, north, east = bounds
    t0 = time.time()
    meta, _f, geom, data = pyogrio.raw.read(
        str(pbf), layer="multipolygons", bbox=(west, south, east, north), where="building IS NOT NULL")
    cols = {k: v for k, v in zip(meta["fields"], data)}
    g = shapely.from_wkb(geom)
    log(f"  OSM buildings: {len(g)} building polygons in the box, read in {time.time() - t0:.0f} s")
    return cols, g
