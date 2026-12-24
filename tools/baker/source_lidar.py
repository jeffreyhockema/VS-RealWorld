"""Lidar tiles for detail.py: from detail_need.py's block selection to downloaded DEM tiles and a SOURCES.json.

    python -I tools/baker/source_lidar.py                      # dry run: the plan, no DEM tile is fetched
    python -I tools/baker/source_lidar.py --fetch              # + download the chosen tiles, write sources.json
    python -I tools/baker/source_lidar.py --fetch --prune      # + drop tiles that add nothing over the 10 m DEM
    python -I tools/baker/source_lidar.py --prune              # (tiles already on disk) prune and rewrite sources.json
    python -I tools/baker/source_lidar.py --fill-gaps --fetch  # + where a downloaded tile has no heights (a project's
                                                               # edge inside its square), tiles of other sets
    python -I tools/baker/source_lidar.py --state Washington   # any other state: its catalog (lidar_index.py), its blocks
                                                               # (detail_need.py --state), its plan/sources/prune files

State. The defaults are Oregon's and give exactly the files they always did. `--state NAME` (a state name or postal code)
switches to that state: its catalog (<index>/catalog-<tag>.json, built by lidar_index.py; tag = lower-case name with
dashes), <dataset>/<tag>_tiles.txt instead of oregon_tiles.txt, the state's own outline for "inside" (Census), the
shoreline / coarse / never-use dataset lists (and the owners whose licence is not clearly public, by title) of tools/baker/detail-states.json (the Oregon lists below are the built-in
defaults), and, next to the shared tile folder, plan-<tag>.json, sources-<tag>.json and prune-stats-<tag>.json (blocks:
<cache>/detail-need-<tag>/blocks.json). Tiles are named <dataset>/<file> in one folder for every state, so a tile two
states share is fetched once.

(-I because the tiles are untrusted data: they are only ever opened as rasters, never executed.)

Where the data comes from (D:/RealWorld/baker-cache/lidar-index/, built by an earlier stage; see its README.md):
- catalog.json: 133 datasets (97 NOAA Digital Coast buckets, 35 USGS 3DEP 1 m projects, DOGAMI) with year, CRS, vertical
  text, licence text, and per NOAA dataset an oregon_tiles.txt (every Oregon tile's URL and lon/lat bounding box).
- 3DEP 1 m tiles are the 10 km UTM tiles of a project's TIFF/ folder on prd-tnm S3. The tile list is the listing of that
  one prefix (a whole-folder listing); a tile's extent comes from its name, xNNyNNN = the tile's north-west corner in
  units of 10 km (x easting, y northing; verified on a tile header), the UTM zone from the name (USGS_1M_<zone>_...) or,
  for the older USGS_one_meter_ names, from the project's bounding box.
- Sizes are the listing's (NOAA bucket prefix listing per dataset, 3DEP TIFF/ prefix), cached in <cache>/listings/.
Nothing is ever sent to a service but whole-prefix listings and whole-file GETs of fixed tile URLs: no bbox, point or
area query (the project's privacy rule). A .part file is restarted, not resumed with a Range request.

Which tiles (the priority; a tile covers a point when the point lies in its bounding box, 3DEP in its exact UTM square;
with --fill-gaps, a tile already downloaded covers only the points where it has heights, since a project that ends
inside a tile's square leaves the rest of it empty, and the next set's tiles are planned there):
 1. Shoreline: for blocks flagged coast, West_Coast_El_Nino_DEM_2016_6260 (0.5 m, 2016, NAVD88 m) first, then the other
    coastal topobathy sets (USACE_OR_DEM_2020, USACE_OR_Topobathy_DEM_2014, USACE_OR_Coos_Topobathy_DEM_2014). They are
    used for coast blocks only and win there over the inland sets.
 2. Everything else, newest collection first (3DEP project year from its name: 2019_A19 -> 2019, D22 -> 2022; NOAA the
    latest collection_year), then 3DEP before NOAA (1 m native, one consistent geoid, GEOID18), then the finer set. This
    yields 3DEP 1 m east of the Cascades and where it is newest, the NOAA OLC sets (3 ft, 2005-2018) in the west. The
    sets that are coarse (USACE_OR_WA_DEM_2010, OLC_Eastern_OR) go last, as gap fillers.
 3. Never: the border datasets (CA_*, California_*, USACE_CA_*, USACE_WA_*, WA_*, ID_*, NV_*, OLC_Yakima_*: 1 to 5 Oregon
    tiles or less than 0.5 % of the state), the *Interp* and *Voids* products (void-filled or interpolated, not the
    measured bare earth), SLR_viewer and NCEI_ninth (3 m, not lidar-native), CA_KlamathRiver_TopoBathy, the catalog's
    DOGAMI entry (a click-per-tile viewer, no bulk URLs).
 4. Cost: walking the datasets in that order, a tile is taken when it covers selected points no earlier tile covers, and
    the new area is worth the bytes: new km2 >= max(MIN_NEW_KM2, MIN_KM2_PER_GB x its GB). A tile with a landmark block
    in its new points is always taken. A block already covered in full by a better set therefore fetches nothing more;
    a gap is filled by whichever set covers it next. Skipped sliver tiles are reported ("covered by a tile, not taken").
 SOURCES.json lists the taken tiles in that order (dataset rank, then tile name): detail.py lets the first win sample by
 sample, so the newest/finest set wins where tiles overlap.

Units. detail.py needs metres. Each tile gets a zScale (SOURCES.json field, applied by detail.py to the heights) from, in
order: the vertical part of a compound CRS, the horizontal linear unit of a projected CRS (State Plane / Oregon Lambert in
feet: EPSG:6557, 2994, 2992 ... heights are then feet too), the catalog's vertical text ("US Survey feet" 0.3048006096,
"feet" 0.3048). --prune then checks against the 10 m DEM: a tile whose median difference exceeds 1 m is reported, and
if rescaling by 0.3048 / 0.3048006096 / 1 brings the median under 1 m the zScale is corrected and the tile
is kept for its units, not judged as gain. A large offset that no scale explains (a datum mistake) is reported as a
suspect and the tile is dropped from SOURCES.json.

Gain pruning (--prune): per tile, heights at a decimated subsample of its pixels (<= 1500 per side) that lie in selected
blocks, against the 10 m DEM (D:/RealWorld/baker-cache/3dep13/USGS_13_nXXwYYY.tif, NAVD88 m) bilinearly sampled at the
same points. A tile is dropped if under 3 % of its valid selected samples differ by 0.5 m or more, unless it is
a shoreline-tier tile or covers a landmark block. Stats go to <cache>/prune-stats.json.

Licence strings: "Public domain (US Government work)" for USGS and NOAA; OLC/DOGAMI sets "Public domain (US Government;
credit requested: DOGAMI / Oregon Lidar Consortium)"; USACE sets credit JALBTCX.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import requests

CACHE = Path("D:/RealWorld/baker-cache")
INDEX = CACHE / "lidar-index"
LIDAR = CACHE / "lidar"
DEM10 = CACHE / "3dep13"
BLOCKS = CACHE / "detail-need" / "blocks.json"
STATES_JSON = Path(__file__).with_name("detail-states.json")
UA = {"User-Agent": "realworld-baker/0.1"}
NOAA_BUCKET = "https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com"
TNM_BUCKET = "https://prd-tnm.s3.amazonaws.com"

BLOCK_DEG = 0.01
M_PER_DEG = 111320.0
NS = 5                         # coverage sample points per block side (25 per block, ~200 m apart)
MIN_NEW_KM2 = 0.2              # a tile must add at least this
MIN_KM2_PER_GB = 4.0           # ... and this much per GB of its size
GAIN_M = 0.5                   # prune: a sample "differs" from the 10 m DEM by this much
GAIN_FRAC = 0.03               # ... and a tile is kept when more than this share does
SUSPECT_MEDIAN_M = 5.0          # a tile this far off the 10 m DEM (median, land only) is a unit or datum error: a tile's
                                # ground can really differ by a few metres (dunes that moved, a beach cut back, a bluff
                                # that slid), but not by this much over the whole tile
DATASET_SUSPECT_M = 1.0         # a dataset whose tiles' median offset is this far off, taken together, is a datum error
DATASET_OTHER = 0.25            # ... unless tiles with this share of its samples are off the other way (by half of that or more): the
                                # 10 m DEM itself is old and rough there (parts of Nevada), and good lidar sits a metre or two above it in
                                # one tile and below it in the next
FT = 0.3048
USFT = 1200.0 / 3937.0

SHORE_FIRST = "West_Coast_El_Nino_DEM_2016_6260"
SHORE_SETS = [SHORE_FIRST, "USACE_OR_DEM_2020_10117", "USACE_OR_Topobathy_DEM_2014_6282",
              "USACE_OR_Coos_Topobathy_DEM_2014_8498"]
COARSE = {"USACE_OR_WA_DEM_2010_9443", "OLC_Eastern_OR_8877"}
NEVER_PREFIX = ("CA_", "California_", "USACE_CA_", "USACE_WA_", "WA_", "ID_", "NV_", "OLC_Yakima_", "SLR_", "NCEI_",
                "DOGAMI_")
NEVER_NAME = ("Interp", "Voids")
NEVER_EXACT = {"CA_KlamathRiver_TopoBathy_2018_D18", "Pole_Creek_8ppsm_LiDAR"}   # the last: 230 km2, in no wanted area
NEVER_TITLE = None             # regex on a NOAA dataset's InPort title: owners whose licence is not clearly public (a state)
ALLOW = set()                  # datasets that the NEVER_PREFIX of a state would drop but that are its own
OWN_PREFIXES = ("OLC_", "OR_", "USACE_")   # NOAA datasets of the state itself (the others need >= 5 tiles in it)
CREDITS = [{"prefixes": ("OLC_", "OR_", "ODF_"), "who": "DOGAMI / Oregon Lidar Consortium",
            "licence": "Public domain (US Government; credit requested: DOGAMI / Oregon Lidar Consortium)"}]
STATE = "Oregon"
TAG = "oregon"


def use_state(state: str) -> None:
    """Switch the module to a state: its tag, dataset lists and credits. Oregon keeps the built-in lists."""
    global STATE, TAG, SHORE_SETS, COARSE, NEVER_PREFIX, NEVER_EXACT, NEVER_TITLE, ALLOW, OWN_PREFIXES, CREDITS
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import region
    STATE = region.state_name(state)
    TAG = region.slug(STATE)
    if TAG == "oregon":
        return
    cfg = json.loads(STATES_JSON.read_text(encoding="utf-8")).get(TAG)
    if cfg is None:
        raise SystemExit(f"{STATE}: no entry in {STATES_JSON.name} (shoreline sets, datasets never used, credits)")
    SHORE_SETS = list(cfg["shore"])
    COARSE = set(cfg.get("coarse", []))
    NEVER_PREFIX = tuple(cfg.get("neverPrefix", []))
    NEVER_EXACT = set(cfg.get("neverExact", []))
    NEVER_TITLE = re.compile(cfg["neverTitle"]) if cfg.get("neverTitle") else None
    ALLOW = set(cfg.get("allow", []))
    OWN_PREFIXES = tuple(cfg.get("ownPrefixes", []))
    CREDITS = [{**c, "prefixes": tuple(c.get("prefixes", ()))} for c in cfg.get("credits", [])]


def catalog_path() -> Path:
    return INDEX / ("catalog.json" if TAG == "oregon" else f"catalog-{TAG}.json")


def state_file(name: str) -> str:
    """Oregon's file names as they were; <stem>-<tag><ext> for the other states."""
    if TAG == "oregon":
        return name
    stem, _, ext = name.rpartition(".")
    return f"{stem}-{TAG}.{ext}"


# ------------------------------------------------------------------ the selection

def state_mask(lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Points inside the state's Census outline (cb_2024_us_state_500k.zip in the baker cache); all True without it."""
    z = CACHE / "census" / "cb_2024_us_state_500k.zip"
    if not z.exists():
        return np.ones(lon.shape, bool)
    import shapely
    import zipfile
    import pyogrio.raw
    with zipfile.ZipFile(z) as zf:
        shp = next(n for n in zf.namelist() if n.lower().endswith(".shp"))
    _m, _f, geom, (names,) = pyogrio.raw.read(f"/vsizip/{z.as_posix()}/{shp}", columns=["NAME"])
    og = next(shapely.from_wkb(g) for g, n in zip(geom, names) if str(n) == STATE)
    return shapely.contains_xy(shapely.make_valid(og), lon.ravel(), lat.ravel()).reshape(lon.shape)


class Selection:
    """The selected 0.01 degree blocks, each with NS x NS sample points (coverage is counted on those)."""

    def __init__(self, path: Path, box=None):
        data = json.loads(Path(path).read_text())
        items = data["blocks"] if isinstance(data, dict) else data
        seen = {}
        for b in items:
            # the same keys detail.py's load_blocks reads: bi/bj when present, else the corner (lat0/lon0), else lat/lon
            if "bi" in b and "bj" in b:
                bi, bj = int(b["bi"]), int(b["bj"])
            else:
                lat = b.get("lat0", b.get("south", b.get("lat")))
                lon = b.get("lon0", b.get("west", b.get("lon")))
                bi, bj = math.floor(lat / BLOCK_DEG + 1e-6), math.floor(lon / BLOCK_DEG + 1e-6)
            if box is not None:
                s, w, n, e = box
                if not (bi * BLOCK_DEG < n and (bi + 1) * BLOCK_DEG > s and bj * BLOCK_DEG < e and (bj + 1) * BLOCK_DEG > w):
                    continue
            r = seen.setdefault((bi, bj), {"coast": False, "landmark": False})
            r["coast"] |= bool(b.get("coast"))
            r["landmark"] |= bool(b.get("landmark"))
        self.keys = sorted(seen)
        self.index = {k: i for i, k in enumerate(self.keys)}
        self.n = len(self.keys)
        self.coast = np.array([seen[k]["coast"] for k in self.keys], bool)
        self.landmark = np.array([seen[k]["landmark"] for k in self.keys], bool)
        bi = np.array([k[0] for k in self.keys], np.float64)
        bj = np.array([k[1] for k in self.keys], np.float64)
        off = (np.arange(NS) + 0.5) / NS * BLOCK_DEG
        self.lat = (bi[:, None, None] * BLOCK_DEG + off[None, :, None]) + np.zeros((1, 1, NS))
        self.lon = (bj[:, None, None] * BLOCK_DEG + off[None, None, :]) + np.zeros((1, NS, 1))
        self.lat = self.lat.reshape(self.n, NS * NS)
        self.lon = self.lon.reshape(self.n, NS * NS)
        coslat = np.cos(np.radians(self.lat[:, 0]))
        self.pt_km2 = (BLOCK_DEG * M_PER_DEG / 1000) ** 2 * coslat / (NS * NS)      # per point, per block
        # only points inside the state count (the selection's box also holds the neighbouring states' blocks)
        self.inside = state_mask(self.lon, self.lat)
        self.w = self.pt_km2[:, None] * self.inside                                 # km2 each point stands for
        self.bbox = (self.lon.min(), self.lat.min(), self.lon.max(), self.lat.max()) if self.n else (0, 0, 0, 0)
        self._utm: dict[int, tuple] = {}

    def utm(self, zone: int):
        """Easting and northing of every sample point in UTM zone `zone` (NAD83(2011))."""
        if zone not in self._utm:
            from pyproj import Transformer
            t = Transformer.from_crs("EPSG:6318", utm_crs(zone), always_xy=True)
            E, N = t.transform(self.lon.ravel(), self.lat.ravel())
            self._utm[zone] = (E.reshape(self.lon.shape), N.reshape(self.lon.shape))
        return self._utm[zone]

    def blocks_in(self, west, south, east, north) -> np.ndarray:
        out = []
        for a in range(math.floor(south / BLOCK_DEG), math.floor(north / BLOCK_DEG) + 1):
            for b in range(math.floor(west / BLOCK_DEG), math.floor(east / BLOCK_DEG) + 1):
                i = self.index.get((a, b))
                if i is not None:
                    out.append(i)
        return np.array(out, np.int64)

    def km2(self, idx, mask) -> float:
        return float((mask * self.w[idx]).sum())


# ------------------------------------------------------------------ datasets and their tiles

def s3_list(bucket: str, prefix: str, cache_file: Path, log=print) -> list[tuple[str, int]]:
    """(key, size) of every object under a prefix: whole-prefix listing pages, cached."""
    if cache_file.exists():
        return [tuple(x) for x in json.loads(cache_file.read_text())]
    out, token = [], None
    while True:
        params = {"list-type": "2", "prefix": prefix}
        if token:
            params["continuation-token"] = token
        for k in range(4):
            try:
                r = requests.get(bucket + "/", params=params, headers=UA, timeout=60)
                if r.status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(2 * (k + 1))
        else:
            raise RuntimeError(f"listing {bucket}/{prefix} failed")
        root = ET.fromstring(r.content)
        ns = {"s": root.tag.split("}")[0][1:]}
        for c in root.findall("s:Contents", ns):
            out.append((c.find("s:Key", ns).text, int(c.find("s:Size", ns).text)))
        if root.findtext("s:IsTruncated", namespaces=ns) == "true":
            token = root.findtext("s:NextContinuationToken", namespaces=ns)
        else:
            break
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(out))
    return out


UTM_ZONES = [10, 11, 12, 13]   # the West: the Pacific states to the Rockies (zone 13 ends at 102 W)


def utm_crs(zone: int) -> str:
    """NAD83(2011) / UTM zone `zone`N."""
    return f"EPSG:{6329 + zone}"


class Dataset:
    def __init__(self, e: dict):
        self.e = e
        self.name = e["name"]
        self.kind = "3dep" if e["source"] == "usgs" else "noaa"
        self.shore = self.name in SHORE_SETS
        self.year = self._year()
        self.rank = None
        self.tiles: list[dict] | None = None

    def _year(self) -> int:
        if self.kind == "noaa":
            ys = [int(y) for y in (self.e.get("collection_year") or []) if str(y).isdigit()]
            return max(ys) if ys else 0
        m = re.search(r"(20\d\d)", self.name)
        if m:
            return int(m.group(1))
        m = re.search(r"[A-D](\d\d)$", self.name)
        return 2000 + int(m.group(1)) if m else int(str(self.e.get("fesm_pub_date", "0000"))[:4])

    @property
    def priority(self) -> tuple:
        """Sort key: shoreline sets first (in SHORE_SETS order), then newest, 3DEP before NOAA, coarse sets last."""
        if self.shore:
            return (0, SHORE_SETS.index(self.name), 0, 0)
        return (2 if self.name in COARSE else 1, -self.year, 0 if self.kind == "3dep" else 1, self.name)

    def bbox(self):
        b = self.e.get(f"{TAG}_bbox_lonlat") or self.e.get("project_bbox_lonlat")
        return b

    # --- tiles
    def load_tiles(self, listings: Path, log=print) -> list[dict]:
        if self.tiles is not None:
            return self.tiles
        if self.kind == "noaa":
            self.tiles = self._noaa_tiles(listings, log)
        else:
            self.tiles = self._tdep_tiles(listings, log)
        return self.tiles

    def _noaa_tiles(self, listings, log):
        rows = []
        for line in (INDEX / self.name / f"{TAG}_tiles.txt").read_text().splitlines():
            if not line or line.startswith("#"):
                continue
            url, *bb = line.replace("\t", " ").split()
            rows.append((url, [float(x) for x in bb]))
        sizes = dict(s3_list(NOAA_BUCKET, f"dem/{self.name}/", listings / f"{self.name}.json", log))
        avg = (self.e.get(f"{TAG}_tile_bytes") or 0) / max(len(rows), 1)
        tiles = []
        for url, bb in rows:
            key = url[len(NOAA_BUCKET) + 1:]
            tiles.append({"dataset": self.name, "url": url, "file": Path(url).name, "bbox": bb,
                          "size": sizes.get(key, int(avg)), "sizeKnown": key in sizes})
        return tiles

    def _tdep_tiles(self, listings, log):
        from pyproj import Transformer
        purl = self.e["project_url"]
        prefix = purl[len(TNM_BUCKET) + 1:] + "/TIFF/"
        listing = s3_list(TNM_BUCKET, prefix, listings / f"{self.name}.json", log)
        pb = self.e["project_bbox_lonlat"]
        tiles = []
        tr = {z: Transformer.from_crs(utm_crs(z), "EPSG:6318", always_xy=True) for z in UTM_ZONES}
        for key, size in listing:
            fn = key.rsplit("/", 1)[-1]
            m = re.match(r"USGS_(?:1M_(\d\d)|one_meter)_x(\d+)y(\d+)_.*\.tif$", fn)
            if not m:
                continue
            x, y = int(m.group(2)) * 10000, int(m.group(3)) * 10000       # north-west corner, metres
            zones = [int(m.group(1))] if m.group(1) else UTM_ZONES
            best = None
            for z in zones:
                xs = [x, x + 10000, x, x + 10000]
                ys = [y, y, y - 10000, y - 10000]
                lon, lat = tr[z].transform(xs, ys)
                bb = [min(lon), min(lat), max(lon), max(lat)]
                if m.group(1) or (bb[0] < pb[2] + 0.1 and bb[2] > pb[0] - 0.1 and bb[1] < pb[3] + 0.1 and bb[3] > pb[1] - 0.1):
                    best = (z, bb)
                    break
            if best is None:
                continue
            tiles.append({"dataset": self.name, "url": f"{TNM_BUCKET}/{key}", "file": fn, "bbox": best[1], "size": size,
                          "sizeKnown": True, "zone": best[0], "x0": x, "y0": y})
        return tiles


def load_datasets() -> list[Dataset]:
    cat = json.loads(catalog_path().read_text())
    out, seen = [], set()
    for e in cat:
        n = e["name"]
        if n in NEVER_EXACT or (n.startswith(NEVER_PREFIX) and n not in ALLOW) or any(w in n for w in NEVER_NAME):
            continue
        if NEVER_TITLE and e["source"] == "noaa" and NEVER_TITLE.search(e.get("inport_title") or "") and n not in ALLOW:
            continue
        key = e.get("project_url") or n
        if key in seen:
            continue
        seen.add(key)
        if e["source"] == "noaa" and not (INDEX / n / f"{TAG}_tiles.txt").exists():
            continue
        if e["source"] == "usgs" and not (e.get(f"{TAG}_km2_covered") or 0) > 0:
            continue
        if e["source"] == "noaa" and e.get(f"tile_count_{TAG}", 0) < 5 and not n.startswith(OWN_PREFIXES):
            continue
        out.append(Dataset(e))
    out.sort(key=lambda d: d.priority)
    for k, d in enumerate(out):
        d.rank = k
    return out


# ------------------------------------------------------------------ the plan

def tile_mask(sel: Selection, t: dict):
    """(block indices, mask of the sample points inside the tile) for the blocks the tile's box meets."""
    w, s, e, n = t["bbox"]
    idx = sel.blocks_in(w, s, e, n)
    if not len(idx):
        return idx, np.zeros((0, NS * NS), bool)
    if "zone" in t:
        E, N = sel.utm(t["zone"])
        E, N = E[idx], N[idx]
        m = (E >= t["x0"]) & (E < t["x0"] + 10000) & (N > t["y0"] - 10000) & (N <= t["y0"])
    else:
        lo, la = sel.lon[idx], sel.lat[idx]
        m = (lo >= w) & (lo <= e) & (la >= s) & (la <= n)
    return idx, m


def tile_valid_at(path: Path, lon: np.ndarray, lat: np.ndarray, max_side: int = 1500) -> np.ndarray:
    """Whether the tile has a height at each point (nearest pixel of a read decimated to <= max_side per side): a
    project's edge can leave much of a tile's square empty."""
    import rasterio
    from pyproj import CRS, Transformer
    with rasterio.open(path) as r:
        step = max(1, math.ceil(max(r.height, r.width) / max_side))
        h, w = math.ceil(r.height / step), math.ceil(r.width / step)
        a = r.read(1, out_shape=(h, w), resampling=rasterio.enums.Resampling.nearest)
        nd = r.nodata
        inv = ~r.transform
        wkt = r.crs.to_wkt()
    ok = np.isfinite(a) & (a > -900)
    if nd is not None and not np.isnan(nd):
        ok &= a != nd
    c = CRS.from_wkt(wkt)
    if c.is_compound:
        c = [s for s in c.sub_crs_list if not s.is_vertical][0]
    x, y = Transformer.from_crs("EPSG:6318", c, always_xy=True).transform(np.asarray(lon, float), np.asarray(lat, float))
    col, row = inv * (np.asarray(x), np.asarray(y))
    i = np.floor(np.asarray(row) / step).astype(np.int64)
    j = np.floor(np.asarray(col) / step).astype(np.int64)
    inside = (i >= 0) & (i < h) & (j >= 0) & (j < w)
    out = np.zeros(len(i), bool)
    out[inside] = ok[i[inside], j[inside]]
    return out


def data_mask(sel: Selection, t: dict, idx: np.ndarray, m: np.ndarray, root: Path | None) -> np.ndarray:
    """m narrowed to the points where the tile, once downloaded, really has heights (unchanged for a tile not on disk,
    whose whole square is assumed covered until it is)."""
    if root is None or not have_tile(t, root) or not m.any():
        return m
    pts = np.nonzero(m)
    out = np.zeros_like(m)
    out[pts] = tile_valid_at(dest_of(t, root), sel.lon[idx][pts], sel.lat[idx][pts])
    return out


def make_plan(sel: Selection, datasets: list[Dataset], listings: Path, log=print, min_km2_per_gb=MIN_KM2_PER_GB,
              root: Path | None = None) -> dict:
    """The tiles to take. With root (--fill-gaps), a tile already downloaded there covers only the points where it has
    heights, so a later set fills where a project's edge left the square empty."""
    covered = np.zeros((sel.n, NS * NS), bool)
    anytile = np.zeros_like(covered)
    taken: list[dict] = []
    per_ds: dict[str, dict] = {}
    sbb = sel.bbox
    for ds in datasets:
        b = ds.bbox()
        if b and not (b[0] < sbb[2] and b[2] > sbb[0] and b[1] < sbb[3] and b[3] > sbb[1]):
            continue
        # is any selected block in the dataset's box at all (the box is coarse: a project spans a state's width)?
        if b and not len(sel.blocks_in(*b)):
            continue
        tiles = ds.load_tiles(listings, log)
        cand = []
        for t in tiles:
            idx, m = tile_mask(sel, t)
            if not len(idx) or not m.any():
                continue
            if ds.shore:
                m = m & sel.coast[idx][:, None]
                if not m.any():
                    continue
            cand.append((t, idx, m))
        if not cand:
            continue
        st = per_ds.setdefault(ds.name, {"tiles": 0, "bytes": 0, "newKm2": 0.0, "skipped": 0, "candidates": len(cand)})
        for t, idx, m in sorted(cand, key=lambda c: c[0]["file"]):
            if not ds.shore:
                anytile[idx] |= m
            new = m & ~covered[idx]
            if root is not None and new.any():
                new = data_mask(sel, t, idx, new, root)
            km2 = sel.km2(idx, new)
            if km2 <= 0:
                continue
            lm = bool((new & sel.landmark[idx][:, None]).any())
            gb = t["size"] / 1e9
            if not lm and km2 < max(MIN_NEW_KM2, min_km2_per_gb * gb):
                st["skipped"] += 1
                continue
            covered[idx] |= new
            nb = idx[new.any(axis=1)]
            taken.append({**t, "rank": ds.rank, "newKm2": round(km2, 3),
                          "keep": bool(ds.shore or lm), "landmark": lm,
                          "blocks": [list(sel.keys[i]) for i in nb]})
            st["tiles"] += 1
            st["bytes"] += t["size"]
            st["newKm2"] += km2
        log(f"  {ds.name}: {st['tiles']} tile(s) of {len(cand)}, {st['bytes'] / 1e9:.2f} GB, {st['newKm2']:.0f} km2 new")
    return {"covered": covered, "anytile": anytile, "tiles": taken, "perDataset": per_ds}


def report(sel: Selection, plan: dict, datasets: list[Dataset], out=print):
    w = sel.w
    tot = float(w.sum())
    cov = plan["covered"]
    skipped = plan["anytile"] & ~cov
    cs = float(w[cov].sum())
    sk = float(w[skipped].sum())
    out(f"\nselection: {sel.n} blocks, {tot:.0f} km2 inside {STATE} (+{float((sel.pt_km2[:, None] * ~sel.inside).sum()):.0f} km2 "
        f"in neighbouring states, ignored) ({int(sel.coast.sum())} coast blocks, {int(sel.landmark.sum())} landmark blocks)")
    out(f"covered by the chosen tiles: {cs:.0f} km2 ({cs / tot:.1%}); covered by a tile not taken (sliver, cost): "
        f"{sk:.0f} km2; no tile at all: {tot - cs - sk:.0f} km2")
    if sel.landmark.any():
        lw = w[sel.landmark]
        lc = cov[sel.landmark]
        out(f"landmark blocks: {lw.sum():.1f} km2, covered {lw[lc].sum():.1f} km2, not covered {lw[~lc].sum():.1f} km2")
    else:
        out("landmark blocks: none in the selection")
    if sel.coast.any():
        cw, cc = w[sel.coast], cov[sel.coast]
        out(f"coast blocks: {cw.sum():.0f} km2, covered {cw[cc].sum():.0f} km2")
    out(f"\n{'dataset':45s} {'year':>5s} {'tiles':>6s} {'GB':>8s} {'new km2':>9s} {'skipped':>8s}")
    byname = {d.name: d for d in datasets}
    gb = 0.0
    for name, st in sorted(plan["perDataset"].items(), key=lambda kv: byname[kv[0]].rank):
        if not st["tiles"]:
            continue
        gb += st["bytes"] / 1e9
        out(f"{name:45s} {byname[name].year:5d} {st['tiles']:6d} {st['bytes'] / 1e9:8.2f} {st['newKm2']:9.0f} {st['skipped']:8d}")
    out(f"{'TOTAL':45s} {'':5s} {len(plan['tiles']):6d} {gb:8.2f}")
    unk = sum(1 for t in plan["tiles"] if not t["sizeKnown"])
    if unk:
        out(f"({unk} tile(s) without a listed size, estimated from the catalog average)")


# ------------------------------------------------------------------ fetch

def dest_of(t: dict, root: Path = LIDAR) -> Path:
    return root / t["dataset"] / t["file"]


def have_tile(t: dict, root: Path) -> bool:
    """Whether the tile is downloaded: of its listed size, or (size only estimated) there at all; a download only
    becomes the tile once whole (.part, then a rename)."""
    dest = dest_of(t, root)
    return dest.exists() and (not t.get("sizeKnown", True) or dest.stat().st_size == t["size"])


def fetch_one(t: dict, root: Path):
    dest = dest_of(t, root)
    if have_tile(t, root):
        return "have", 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    last = None
    for k in range(4):
        try:
            with requests.get(t["url"], headers=UA, stream=True, timeout=(30, 120)) as r:
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}")
                n = 0
                with open(part, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        n += len(chunk)
            if t.get("sizeKnown", True) and n != t["size"]:
                raise RuntimeError(f"size {n} != {t['size']}")
            os.replace(part, dest)
            return "got", n
        except (requests.RequestException, RuntimeError, OSError) as e:
            last = e
            time.sleep(3 * (k + 1))
    raise RuntimeError(f"{t['url']}: {last}")


def fetch(tiles: list[dict], root: Path, workers: int, log=print):
    need = [t for t in tiles if not have_tile(t, root)]
    gb = sum(t["size"] for t in need)
    root.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(root).free
    log(f"fetch: {len(need)} of {len(tiles)} tile(s) to download, {gb / 1e9:.2f} GB, {free / 1e9:.0f} GB free")
    if gb * 1.05 > free:
        raise SystemExit("not enough disk space")
    done, failed, t0, got = 0, [], time.time(), 0
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fetch_one, t, root): t for t in need}
        for f in as_completed(futs):
            t = futs[f]
            try:
                _, n = f.result()
                got += n
            except Exception as e:  # noqa: BLE001
                failed.append((t["file"], str(e)))
                log(f"  FAILED {t['file']}: {e}")
            done += 1
            if done % 5 == 0 or done == len(need):
                log(f"  {done}/{len(need)} tiles, {got / 1e6:.0f} MB, {got / 1e6 / max(time.time() - t0, 1e-3):.1f} MB/s")
    if failed:
        raise SystemExit(f"{len(failed)} download(s) failed; run again to retry")


# ------------------------------------------------------------------ units

def detect_zscale(path: Path, cat: dict) -> tuple[float, str]:
    """(metres per stored height unit, why) from the tile's CRS, then the catalog's vertical text."""
    import rasterio
    from pyproj import CRS
    with rasterio.open(path) as r:
        wkt = r.crs.to_wkt() if r.crs else None
    text = (cat.get("vertical_text") or "") + " " + str(cat.get("vertical_datum") or "")
    if wkt:
        c = CRS.from_wkt(wkt)
        if c.is_compound:
            v = [s for s in c.sub_crs_list if s.is_vertical]
            if v:
                f = v[0].axis_info[0].unit_conversion_factor
                return (USFT if abs(f - USFT) < 1e-6 else FT if abs(f - FT) < 1e-6 else float(f)), "vertical CRS unit"
        if c.is_projected:
            f = c.axis_info[0].unit_conversion_factor
            if abs(f - 1.0) > 1e-6:
                return (USFT if abs(f - USFT) < 1e-6 else FT if abs(f - FT) < 1e-6 else float(f)), "horizontal CRS unit (feet)"
    low = text.lower()
    if re.search(r"survey f", low):
        return USFT, "catalog vertical text (US survey feet)"
    if re.search(r"\b(feet|foot|ft)\b", low) and not re.search(r"meters? (\(|and)", low):
        return FT, "catalog vertical text (feet)"
    return 1.0, "metres"


# ------------------------------------------------------------------ sources.json

def licence_citation(ds: Dataset) -> tuple[str, str]:
    n, y = ds.name, ds.year or ""
    if ds.kind == "3dep":
        return (f"USGS 3D Elevation Program 1 m DEM, {n} ({y})", "Public domain (US Government work)")
    if n.startswith("USACE_") or n.startswith("West_Coast_El_Nino"):
        who = "USGS" if n.startswith("West_Coast") else "USACE JALBTCX (NCMP)"
        return (f"{who}: {n} lidar DEM ({y}), via NOAA Digital Coast",
                "Public domain (US Government work; acknowledgement of JALBTCX requested)" if who.startswith("USACE")
                else "Public domain (US Government work)")
    title = ds.e.get("inport_title") or ""
    for c in CREDITS:
        if "title" in c:
            # a credit given by the owner named in the NOAA InPort title ("2018 WA DNR Lidar DEM: Green River Watershed, WA")
            m = re.search(c["title"], title)
            if not m:
                continue
            owner = m.group(0)
            project = re.sub(r"^[0-9 -]+", "", title.split(":", 1)[-1] if ":" in title else n).strip()
            yrs = "-".join(str(v) for v in (ds.e.get("collection_year") or [y])) or str(y)
            return (c["template"].format(project=project, year=yrs, agency=c.get("agencies", {}).get(owner, owner), name=n),
                    c["licence"])
        elif n.startswith(c["prefixes"]):
            return (f"{c['who']}: {n} lidar DEM ({y}), via NOAA Digital Coast", c["licence"])
    return (f"{n} lidar DEM ({y}), via NOAA Digital Coast", "Public domain (US Government work)")


def write_sources(tiles: list[dict], datasets: dict[str, Dataset], root: Path, path: Path, stats: dict, log=print):
    out, dropped = [], 0
    for t in sorted(tiles, key=lambda t: (t["rank"], t["file"])):
        p = dest_of(t, root)
        if not p.exists():
            continue
        st = stats.get(t["file"] + "|" + t["dataset"], {})
        if st.get("drop"):
            dropped += 1
            continue
        ds = datasets[t["dataset"]]
        z = st.get("zScale")
        if z is None:
            z, _ = detect_zscale(p, ds.e)
        cit, lic = licence_citation(ds)
        item = {"dataset": ds.name, "path": str(p).replace("\\", "/"), "citation": cit, "licence": lic}
        if abs(z - 1.0) > 1e-9:
            item["zScale"] = round(z, 10)
        out.append(item)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    log(f"sources: {len(out)} tile(s) written to {path}" + (f" ({dropped} pruned)" if dropped else ""))


# ------------------------------------------------------------------ prune

class Dem10:
    """Bilinear heights of the 10 m 3DEP tiles (named by their north-west corner, NAVD88 m)."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.have = {}

    def sample(self, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
        import rasterio
        from scipy import ndimage
        out = np.full(lon.shape, np.nan)
        n = np.ceil(lat).astype(int)
        w = np.ceil(-lon).astype(int)
        for key in set(zip(n.tolist(), w.tolist())):
            sel = (n == key[0]) & (w == key[1])
            p = self.folder / f"USGS_13_n{key[0]:02d}w{key[1]:03d}.tif"
            if not p.exists():
                continue
            with rasterio.open(p) as r:
                rows, cols = rasterio.transform.rowcol(r.transform, lon[sel], lat[sel], op=lambda v: v)
                rows, cols = np.asarray(rows, float) - 0.5, np.asarray(cols, float) - 0.5
                r0, r1 = int(max(rows.min() - 2, 0)), int(min(rows.max() + 3, r.height))
                c0, c1 = int(max(cols.min() - 2, 0)), int(min(cols.max() + 3, r.width))
                if r1 <= r0 or c1 <= c0:
                    continue
                a = r.read(1, window=((r0, r1), (c0, c1))).astype(np.float64)
                if r.nodata is not None:
                    a[a == r.nodata] = np.nan
                a[(a < -500) | (a > 9000)] = np.nan
            v = ndimage.map_coordinates(a, [rows - r0, cols - c0], order=1, mode="nearest", cval=np.nan)
            # map_coordinates with nan neighbours gives nan: that is the nodata wanted
            out[sel] = v
        return out


def tile_samples(path: Path, selkeys: set, max_side: int = 1500):
    """(lon, lat, raw heights) of a decimated subsample of the tile's valid pixels inside selected blocks."""
    import rasterio
    from pyproj import CRS, Transformer
    with rasterio.open(path) as r:
        step = max(1, math.ceil(max(r.height, r.width) / max_side))
        h, w = math.ceil(r.height / step), math.ceil(r.width / step)
        a = r.read(1, out_shape=(h, w), resampling=rasterio.enums.Resampling.nearest).astype(np.float64)
        nd = r.nodata
        tr = r.transform
        wkt = r.crs.to_wkt()
    c = CRS.from_wkt(wkt)
    if c.is_compound:
        c = [s for s in c.sub_crs_list if not s.is_vertical][0]
    ii, jj = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
    x = tr.c + (jj + 0.5) * step * tr.a + (ii + 0.5) * step * tr.b
    y = tr.f + (jj + 0.5) * step * tr.d + (ii + 0.5) * step * tr.e
    ok = np.isfinite(a)
    if nd is not None and not np.isnan(nd):
        ok &= a != nd
    ok &= a > -900
    x, y, a = x[ok], y[ok], a[ok]
    lon, lat = Transformer.from_crs(c, "EPSG:6318", always_xy=True).transform(x, y)
    lon, lat = np.asarray(lon), np.asarray(lat)
    bi = np.floor(lat / BLOCK_DEG + 1e-9).astype(np.int64)
    bj = np.floor(lon / BLOCK_DEG + 1e-9).astype(np.int64)
    code = bi * 1_000_000 + bj
    ks = np.array(sorted(i * 1_000_000 + j for i, j in selkeys), np.int64)
    m = np.isin(code, ks)
    return lon[m], lat[m], a[m]


def prune_tile(t: dict, ds: Dataset, root: Path, selkeys: set, dem: Dem10) -> dict:
    p = dest_of(t, root)
    z0, why = detect_zscale(p, ds.e)
    lon, lat, raw = tile_samples(p, selkeys)
    ref = dem.sample(lon, lat) if len(lon) else np.array([])
    st = {"zScale": z0, "unitsFrom": why, "samples": int(len(lon))}
    # land only: over the sea the lidar is the water's surface and the 10 m DEM the sea floor (detail.py keeps the
    # floor there), so sea samples would read as a datum offset
    good = np.isfinite(ref) & (ref > 1.35)
    if len(raw):
        good &= raw * z0 > 1.35
    st["demSamples"] = int(good.sum())
    if good.sum() < 50:
        st.update(drop=not t.get("keep"), reason="too few samples against the 10 m DEM" if len(lon) else "no valid samples in the selection")
        return st

    def diff(z):
        d = raw[good] * z - ref[good]
        return d, float(np.median(d))
    d, med = diff(z0)
    if abs(med) > SUSPECT_MEDIAN_M:
        st["suspectMedianM"] = round(med, 2)
        fixed = None
        # a unit only explains an offset on ground high enough for the scale to matter (on a beach a few metres high,
        # feet and metres give nearly the same median, and a datum error would pass for a unit)
        alts = (FT, USFT, 1.0) if float(np.median(np.abs(ref[good]))) > 20.0 else ()
        for z in alts:
            if abs(z - z0) < 1e-9:
                continue
            d2, m2 = diff(z)
            if abs(m2) <= SUSPECT_MEDIAN_M:
                fixed = (z, d2, m2)
                break
        if fixed:
            st.update(zScale=fixed[0], unitsFixed=True, medianM=round(fixed[2], 3))
            d, med = fixed[1], fixed[2]
        else:
            st.update(drop=True, reason=f"median {med:+.2f} m from the 10 m DEM that no unit explains (datum?)",
                      medianM=round(med, 3), suspect=True)
            return st
    st["medianM"] = round(med, 3)
    st["gain"] = round(float((np.abs(d) >= GAIN_M).mean()), 4)
    st["p95M"] = round(float(np.percentile(np.abs(d), 95)), 2)
    if st["gain"] < GAIN_FRAC and not t.get("keep"):
        st.update(drop=True, reason=f"only {st['gain']:.1%} of samples differ by {GAIN_M} m or more")
    return st


def dataset_offset(ms: list) -> tuple[float, bool]:
    """A dataset's offset from the 10 m DEM (its tiles' [(median, samples)], the samples' median), and whether it is a datum error."""
    v = np.array([m for m, _ in ms])
    w = np.array([n for _, n in ms], float)
    order = np.argsort(v)
    cum = np.cumsum(w[order])
    wmed = float(v[order][np.searchsorted(cum, cum[-1] / 2)])
    other = w[v * np.sign(wmed) <= -DATASET_SUSPECT_M / 2].sum() / w.sum()
    return wmed, bool(abs(wmed) > DATASET_SUSPECT_M and other < DATASET_OTHER)


def prune(tiles, datasets, root, selkeys, stats_path: Path, workers=3, log=print) -> dict:
    stats = json.loads(stats_path.read_text()) if stats_path.exists() else {}
    dem = Dem10(DEM10)
    todo = [t for t in tiles if dest_of(t, root).exists()]
    log(f"prune: {len(todo)} tile(s) against the 10 m DEM")

    def work(t):
        return t, prune_tile(t, datasets[t["dataset"]], root, selkeys, dem)
    with ThreadPoolExecutor(workers) as ex:
        for k, (t, st) in enumerate(ex.map(work, todo)):
            stats[t["file"] + "|" + t["dataset"]] = st
            flag = "DROP " if st.get("drop") else "keep "
            log(f"  {flag}{t['dataset']}/{t['file']}: n={st['samples']} median {st.get('medianM', float('nan')):+.2f} m "
                f"gain {st.get('gain', float('nan')):.1%} z={st['zScale']:.4f} ({st['unitsFrom']})"
                + (f" UNITS FIXED from {st['suspectMedianM']:+.1f} m median" if st.get("unitsFixed") else "")
                + (f" [{st['reason']}]" if st.get("reason") else ""))
    # a datum error shows across a whole dataset: the median of its tiles' medians, weighted by their samples
    by_ds: dict = {}
    for t in todo:
        st = stats[t["file"] + "|" + t["dataset"]]
        if "medianM" in st and st.get("demSamples", 0) >= 50:
            by_ds.setdefault(t["dataset"], []).append((st["medianM"], st["demSamples"]))
    for name, ms in sorted(by_ds.items()):
        wmed, error = dataset_offset(ms)
        if error:
            log(f"  DATASET {name}: its tiles sit {wmed:+.2f} m off the 10 m DEM (median of {len(ms)} tiles): dropped as a datum error")
            for t in todo:
                if t["dataset"] == name:
                    stats[t["file"] + "|" + name].update(drop=True, reason=f"dataset {wmed:+.2f} m off (datum?)", suspect=True)
    stats_path.write_text(json.dumps(stats, indent=1))
    kept = [t for t in todo if not stats[t["file"] + "|" + t["dataset"]].get("drop")]
    b_all = sum(t["size"] for t in todo)
    b_keep = sum(t["size"] for t in kept)
    log(f"prune: kept {len(kept)} of {len(todo)} tile(s); dropped {len(todo) - len(kept)} ({(b_all - b_keep) / 1e9:.2f} of "
        f"{b_all / 1e9:.2f} GB). suspects (|median| > {SUSPECT_MEDIAN_M} m): "
        f"{sum(1 for t in todo if 'suspectMedianM' in stats[t['file'] + '|' + t['dataset']])}")
    return stats


# ------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", default="Oregon", help="the state (a name or postal code); Oregon's files keep their names")
    ap.add_argument("--blocks", type=Path, help="detail_need.py's blocks.json (default <cache>/detail-need[-<tag>]/blocks.json)")
    ap.add_argument("--cache", type=Path, default=LIDAR, help="where tiles, listings and stats live")
    ap.add_argument("--sources", type=Path, help="SOURCES.json to write (default <cache>/sources.json)")
    ap.add_argument("--plan", type=Path, help="plan.json to write/read (default <cache>/plan.json)")
    ap.add_argument("--box", type=float, nargs=4, metavar=("S", "W", "N", "E"), help="only blocks meeting this box")
    ap.add_argument("--dataset", action="append", help="only this dataset (repeatable; for tests)")
    ap.add_argument("--fetch", action="store_true", help="download the chosen tiles and write SOURCES.json")
    ap.add_argument("--prune", action="store_true", help="drop tiles that add under 3 %% over the 10 m DEM")
    ap.add_argument("--fill-gaps", action="store_true", help="count a downloaded tile only where it has heights, and plan (with --fetch: download, again until none is missing) tiles of other sets for the rest")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--min-km2-per-gb", type=float, default=MIN_KM2_PER_GB)
    args = ap.parse_args(argv)
    use_state(args.state)
    cache = args.cache
    plan_path = args.plan or cache / state_file("plan.json")
    src_path = args.sources or cache / state_file("sources.json")
    blocks = args.blocks or (BLOCKS if TAG == "oregon" else CACHE / f"detail-need-{TAG}" / "blocks.json")
    sel = Selection(blocks, tuple(args.box) if args.box else None)
    datasets = load_datasets()
    if args.dataset:
        datasets = [d for d in datasets if d.name in set(args.dataset)]
    byname = {d.name: d for d in datasets}
    selkeys = set(sel.keys)
    if args.prune and not args.fetch and plan_path.exists():
        tiles = json.loads(plan_path.read_text())["tiles"]
    else:
        for round_ in range(1, 6 if args.fill_gaps and args.fetch else 2):
            plan = make_plan(sel, datasets, cache / "listings", min_km2_per_gb=args.min_km2_per_gb,
                             root=cache if args.fill_gaps else None)
            report(sel, plan, datasets)
            tiles = plan["tiles"]
            plan_path.parent.mkdir(parents=True, exist_ok=True)
            plan_path.write_text(json.dumps({"made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tiles": tiles}))
            missing = sum(1 for t in tiles if not have_tile(t, cache))
            print(f"plan: {len(tiles)} tile(s) in {plan_path}, {missing} not downloaded")
            if not (args.fill_gaps and args.fetch) or not missing:
                break
            # the new tiles' own empty parts are only known once they are here: download, then plan again
            fetch(tiles, cache, args.workers)
    if args.fetch:
        fetch(tiles, cache, args.workers)
    elif not args.prune:
        print("dry run: no tile downloaded (--fetch to download)")
        return
    stats = {}
    if args.prune:
        stats = prune(tiles, byname, cache, selkeys, plan_path.with_name(state_file("prune-stats.json")))
    write_sources(tiles, byname, cache, src_path, stats)


if __name__ == "__main__":
    main()
