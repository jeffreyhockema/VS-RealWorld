"""Where does the 10 m elevation model hide block-scale detail?  Stage 1 of the lidar "detail elevation" layer.

Lidar (about 1 m) for the whole state would be ~500 GB, so it is only worth fetching where the 10 m model (USGS 3DEP
1/3 arc-second) is visibly too smooth for a 1 m block world: sea cliffs, canyon walls, rims, crags, lava fields.  This
script scores the state on blocks of 0.01 deg x 0.01 deg (about 1.1 km x 0.8 km, 108 x 108 DEM samples) using only
data already on disk (nothing is downloaded, no web service is contacted) and writes a score map, the candidate blocks
and a review image.

Inputs
  * 3DEP tiles  <cache>/3dep13/USGS_13_nLLwOOO.tif  (named by NW corner, 10812 px per side, 6 px overlap, NAVD88 m)
  * coverage.json of the baked cells (the area to score: "<state> plus 15 km"), cell nLLwOOO = SW corner
  * <cells>/<cell>.rwv  vegetation classes, 3600 samples/deg (docs/FORMAT.md): keys `barren` (rock, lava, scree) and
    `ice` give the barren fraction
  * <cache>/osm/<state>-latest.osm.pbf (Geofabrik, as the bake fetched it) via GDAL's OSM driver (pyogrio), as source_osm.py does: natural=cliff lines
    (length) and points/areas natural=peak|volcano|arete|bare_rock|scree|rock|stone|cave_entrance and
    waterway=waterfall (count; areas counted once at their centroid)

Per block, from the 10 m samples that are land (see "coast"):
  steep    fraction of samples steeper than 35 deg.  Slope from central differences with true spacing: 1/10800 deg of
           latitude is 10.30 m, longitude is scaled by cos(lat).
  relief   95th percentile of (max - min) in each 3 x 3 window, metres: crags and scarps that survive at 10 m.
  curv     95th percentile of |Laplacian| (1/m, with true spacing): knife ridges and gully floors.
  barren   fraction of 1-arc-second vegetation samples that are barren or ice.
  cliffs_m metres of OSM cliff line in the block; `pts` counts the point/area features above.
  coast    1 where the block lies within 500 m of the open ocean (and is not all sea).  The sea is the 10 m samples
           that are nodata or <= 1.35 m (mean high water) and connect, west of a longitude (Oregon 123.9 W: estuaries
           count, the lower Columbia east of it does not; Washington 122.0 W: the Strait, Puget Sound and the San Juans
           count; California 117.0 W, but 122.15 W from 37.65 to 38.7 N: San Francisco Bay counts, the
           Delta's farmland below sea level does not, nor does the Salton Sea), to nodata or <= 0 m ground.
  Blocks with under 5 % land samples score 0 on the DEM metrics (a sea block has no terrain to improve).

need (0..1):  each metric is mapped to 0..1 by a linear ramp between an "ignore" and a "saturates" anchor (ANCHORS
below, picked from the statewide distribution: ignore = about the median of rolling forest/farmland, saturate = about
the 99th percentile of the state's blocks), then

    base = 0.30 steep + 0.25 relief + 0.15 curv + 0.15 barren + 0.15 osm        osm = max(cliffs_m ramp, 0.6 pts ramp)
    need = base                                         inland
    need = max(base, 0.55 + 0.45 max(steep, relief, osm))   on the coast, when any of steep/relief/osm is above 0.1

Steepness and relief carry most weight because that is what 10 m smoothing destroys; curvature adds knife ridges at
modest slope; barren land cover finds lava fields and scree where the slope is gentle but the surface is rough; OSM
is the weakest (patchy mapping) so it only adds.  The coast rule puts any sea cliff or steep shore above all but the
most extreme inland blocks, because the coast is where players look first.

Forest damping: `treed` is the fraction of vegetation samples in a tree-covered class (vegetation-classes.json
treeDensity >= 100, thicket excluded).  In the game those slopes are under trees, so lidar gullies gain little:
base is multiplied by (1 - 0.65 ramp(treed, 0.3, 0.9)).  Not damped: the coast rule, and blocks whose OSM cliff signal
is strong (cliffs ramp >= 0.5), so real cliffs in forest (the Columbia Gorge walls) stay.

Landmarks: tools/baker/detail-landmarks.json (Oregon) or the state's file named in detail-states.json (Washington:
detail-landmarks-washington.json); boxes from OSM extents, see each entry's `source`.  They are always selected,
whatever their score.  A block is selected when need >= --threshold (default 0.45) or a landmark box touches it.

Outputs  <out>/need.tif (EPSG:4269, 0.01 deg, bands: steep relief curv barren treed cliffs_m pts coast landmark need),
         <out>/blocks.json (the selected blocks only; lat/lon are the south-west corner, bi/bj the integer block
         indices floor(lat/0.01), floor(lon/0.01)), <out>/need-map.png (hillshade, tinted blocks, landmark boxes).
Per-cell metrics are cached in --work, so a rerun only redoes what changed (--force redoes all).

State: Oregon by default (every default below is then what it always was).  `--state Washington` takes the cells
from the bake folder given with --cells (D:/RealWorld/washington), writes <cache>/detail-need-washington/ and keeps its
scratch metrics in <out>/work; without --state it is read from the coverage.json "region" entry of --cells.

Run: tools/.venv/Scripts/python.exe tools/baker/detail_need.py
     tools/.venv/Scripts/python.exe tools/baker/detail_need.py --state Washington --cells D:/RealWorld/washington
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

BLOCK = 0.01                     # analysis block, degrees
DEM_SPD = 10800                  # 3DEP 1/3 arc-second samples per degree
B = 108                          # DEM samples per block side
VEG_SPD = 3600
VB = 36                          # vegetation samples per block side
M_PER_DEG = 111194.9
DY = M_PER_DEG / DEM_SPD         # metres per DEM sample, north-south
STEEP_DEG = 35.0
SEA_M = 1.35
OCEAN_WEST = -123.9
COAST_M = 500.0
MIN_LAND = 0.05
THRESHOLDS = [0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75]
BARREN_KEYS = ("barren", "ice")
OSM_POINT_NATURAL = ("peak", "volcano", "arete", "bare_rock", "scree", "rock", "stone", "cave_entrance")

# (ignore, saturate) per metric
ANCHORS = {"steep": (0.03, 0.50), "relief": (10.0, 28.0), "curv": (0.030, 0.100), "barren": (0.05, 0.60),
           "cliffs_m": (0.0, 600.0), "pts": (0.0, 3.0)}
WEIGHTS = {"steep": 0.30, "relief": 0.20, "curv": 0.10, "barren": 0.25, "osm": 0.15}
COAST_FLOOR, COAST_SPAN, COAST_MIN = 0.55, 0.45, 0.10
TREE_DAMP, TREE_LO, TREE_HI, CLIFF_KEEP = 0.65, 0.3, 0.9, 0.5
TREE_MIN_DENSITY = 100                 # vegetation-classes.json treeDensity (0-255) that counts as tree-covered
TREE_EXCLUDE = ("disturbed_thicket", "puget_lowland_invaded")  # shrub-dominated despite their density
VEG_CLASSES = Path(__file__).resolve().parents[2] / "assets" / "realworld" / "config" / "vegetation-classes.json"
LANDMARKS = Path(__file__).with_name("detail-landmarks.json")
STATES_JSON = Path(__file__).with_name("detail-states.json")

METRICS = ["steep", "relief", "curv", "barren", "treed", "cliffs_m", "pts", "coast"]
BANDS = METRICS + ["landmark", "need"]

LABELS = [("Portland", 45.52, -122.68), ("Crater Lake", 42.94, -122.11), ("Columbia Gorge", 45.70, -121.90),
          ("Steens Mtn", 42.65, -118.60), ("Smith Rock", 44.367, -121.137), ("Newberry", 43.72, -121.23),
          ("Hells Canyon", 45.20, -116.75), ("Heceta Head", 44.137, -124.128)]
SPOTS = [("Heceta Head", 44.137, -124.128), ("Crater Lake (lake)", 42.94, -122.11), ("Crater Lake N rim", 42.985, -122.11), ("Smith Rock", 44.367, -121.137),
         ("Multnomah Falls", 45.576, -122.116), ("Steens east face", 42.64, -118.58),
         ("Salem farmland", 44.95, -123.05),
         ("Newberry caldera", 43.72, -121.23), ("Columbia Gorge", 45.70, -121.90), ("Hells Canyon", 45.25, -116.70),
         ("Painted Hills", 44.66, -120.27), ("Abert Rim", 42.70, -120.25), ("Owyhee canyon", 43.45, -117.25)]


def state_config(state: str) -> dict:
    """{tag, name, oceanWest, landmarks, labels, spots, pbf} for a state; Oregon's are the module defaults."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))      # (python -I leaves the script's folder out)
    import region
    name = region.state_name(state)
    tag = region.slug(name)
    cfg = {"tag": tag, "name": name, "oceanWest": OCEAN_WEST, "landmarks": str(LANDMARKS), "labels": LABELS, "spots": SPOTS}
    if tag != "oregon":
        j = json.loads(STATES_JSON.read_text(encoding="utf-8"))[tag]
        cfg["oceanWest"] = j["oceanWest"]
        if j.get("oceanWestBands"):              # [[south, north, longitude], ...]: another limit in a band of latitude
            cfg["oceanWest"] = [j["oceanWest"], [list(b) for b in j["oceanWestBands"]]]
        cfg["landmarks"] = str(Path(__file__).with_name(j["landmarks"]))
        cfg["labels"] = [tuple(x) for x in j.get("labels", [])]
        cfg["spots"] = [tuple(x) for x in j.get("spots", [])]
    cfg["pbf"] = Path(region.osm_region(name)).name + "-latest.osm.pbf"
    return cfg


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def ramp(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0.0, 1.0)


# --------------------------------------------------------------------------------------------------- DEM metrics
def _block_pct(a, q):
    """a: (nbr, B, nbc, B) float32 with nan for excluded samples -> (nbr, nbc) percentile q (0 where nothing)."""
    nbr, _, nbc, _ = a.shape
    f = a.transpose(0, 2, 1, 3).reshape(nbr, nbc, B * B)
    out = np.zeros((nbr, nbc), np.float32)
    has_nan = np.isnan(f).any(axis=2)
    ok = ~has_nan
    if ok.any():
        out[ok] = np.percentile(f[ok], q, axis=1)
    for i, j in zip(*np.nonzero(has_nan)):
        v = f[i, j]
        v = v[~np.isnan(v)]
        if v.size >= B * B * MIN_LAND:
            out[i, j] = np.percentile(v, q)
    return out


def read_barren(cells_dir: Path, name: str):
    """Fraction barren/ice per block (100, 100), or None when there is no .rwv."""
    p = cells_dir / f"{name}.rwv"
    if not p.exists():
        return None
    with open(p, "rb") as f:
        raw = f.read()
    assert raw[:4] == b"RWV1"
    n = struct.unpack_from("<I", raw, 4)[0]
    h = json.loads(raw[8:8 + n])
    ids = [int(k) for k, v in h["classes"].items() if v in BARREN_KEYS]
    ts, tps = h["tileSize"], h["tilesPerSide"]
    idx = 8 + n
    grid = np.zeros((ts * tps, ts * tps), bool)
    for t in range(tps * tps):
        off, ln = struct.unpack_from("<QI", raw, idx + 12 * t)
        if ln == 0:
            continue
        tile = np.frombuffer(zlib.decompress(raw[off:off + ln]), np.uint8).reshape(ts, ts)
        tr, tc = divmod(t, tps)
        grid[tr * ts:(tr + 1) * ts, tc * ts:(tc + 1) * ts] = np.isin(tile, ids)
    return grid.reshape(100, VB, 100, VB).mean(axis=(1, 3)).astype(np.float32)


def tree_ids():
    """Class ids that are tree-covered: treeDensity >= TREE_MIN_DENSITY in vegetation-classes.json, minus TREE_EXCLUDE."""
    d = json.loads(VEG_CLASSES.read_text(encoding="utf-8"))
    return [c["id"] for c in d["classes"] if c.get("treeDensity", 0) >= TREE_MIN_DENSITY and c["key"] not in TREE_EXCLUDE]


def read_treed(cells_dir: Path, name: str, ids):
    p = cells_dir / f"{name}.rwv"
    if not p.exists():
        return np.zeros((100, 100), np.float32)
    raw = p.read_bytes()
    n = struct.unpack_from("<I", raw, 4)[0]
    h = json.loads(raw[8:8 + n])
    ts, tps = h["tileSize"], h["tilesPerSide"]
    grid = np.zeros((ts * tps, ts * tps), bool)
    for t in range(tps * tps):
        off, ln = struct.unpack_from("<QI", raw, 8 + n + 12 * t)
        if ln:
            tile = np.frombuffer(zlib.decompress(raw[off:off + ln]), np.uint8).reshape(ts, ts)
            tr, tc = divmod(t, tps)
            grid[tr * ts:(tr + 1) * ts, tc * ts:(tc + 1) * ts] = np.isin(tile, ids)
    return grid.reshape(100, VB, 100, VB).mean(axis=(1, 3)).astype(np.float32)


def cell_metrics(args):
    """One 1 deg cell: returns the path of its cached npz."""
    name, dem_dir, cells_dir, work, force, ocean_west = args
    out = Path(work) / f"{name}.npz"
    if out.exists() and not force:
        return str(out)
    import rasterio
    from rasterio.windows import Window
    from scipy import ndimage
    t0 = time.time()
    m = re.match(r"n(\d+)w(\d+)$", name)
    lat0, lon0 = int(m[1]), -int(m[2])
    tif = Path(dem_dir) / f"USGS_13_n{lat0 + 1}w{-lon0}.tif"
    with rasterio.open(tif) as ds:
        tr, nd = ds.transform, ds.nodata
        r0 = int(round((tr.f - (lat0 + 1)) / -tr.e))
        c0 = int(round(((lon0) - tr.c) / tr.a))
        # the cell's 10800 x 10800 samples, 3 px margin each way where the tile has it (it overlaps its neighbours)
        mr, mc = min(3, r0), min(3, c0)
        z = ds.read(1, window=Window(c0 - mc, r0 - mr, DEM_SPD + mc + 3, DEM_SPD + mr + 3)).astype(np.float32)
    if nd is not None:
        z[z == nd] = np.nan
    z[z < -500] = np.nan
    nodata = np.isnan(z)
    # sea: low or no-data ground west of OCEAN_WEST that connects to no-data or <= 0 m ground (a state can set another
    # limit for bands of latitude: California's bay is sea, the Delta's farmland below sea level east of it is not)
    lons = lon0 + (np.arange(z.shape[1]) - mc + 0.5) / DEM_SPD
    lats = lat0 + 1 - (np.arange(z.shape[0]) - mr + 0.5) / DEM_SPD
    west = np.full(z.shape[0], float(ocean_west[0] if isinstance(ocean_west, list) else ocean_west))
    for s, n, w in (ocean_west[1] if isinstance(ocean_west, list) else []):
        west[(lats >= s) & (lats < n)] = w
    low = (nodata | (z <= SEA_M)) & (lons[None, :] < west[:, None])
    ocean = np.zeros(z.shape, bool)
    if low.any():
        lab, n = ndimage.label(low)
        seeds = np.unique(lab[low & (nodata | (z <= 0))])
        seeds = seeds[seeds > 0]
        if seeds.size:
            ocean = np.isin(lab, seeds)
    zf = np.where(nodata, 0.0, z).astype(np.float32)     # nodata is sea (or a hole) level for the filters
    land = ~ocean & ~nodata                               # holes inland are excluded from the statistics
    H = DEM_SPD
    steep = np.zeros((100, 100), np.float32)
    relief = np.zeros_like(steep)
    curv = np.zeros_like(steep)
    landfrac = np.zeros_like(steep)
    oceanfrac = np.zeros_like(steep)
    tan35 = math.tan(math.radians(STEEP_DEG))
    SR = 10                                               # block rows per strip
    for s in range(0, 100, SR):
        a0, a1 = s * B, (s + SR) * B                      # strip rows in the cell
        p0, p1 = a0 - 2 + mr, a1 + 2 + mr                 # with a 2 px margin (the 3 px margin is read for this)
        p0c, p1c = max(p0, 0), min(p1, zf.shape[0])
        sub = zf[p0c:p1c]
        lat = lat0 + 1 - (np.arange(p0c - mr, p1c - mr) + 0.5) / DEM_SPD
        dx = (DY * np.cos(np.radians(lat))).astype(np.float32)[:, None]
        dzy = np.gradient(sub, DY, axis=0)
        dzx = np.gradient(sub, axis=1) / dx
        sl = np.hypot(dzx, dzy)
        lap = (np.roll(sub, 1, 1) + np.roll(sub, -1, 1) - 2 * sub) / dx ** 2 + \
              (np.roll(sub, 1, 0) + np.roll(sub, -1, 0) - 2 * sub) / DY ** 2
        rel = ndimage.maximum_filter(sub, size=3) - ndimage.minimum_filter(sub, size=3)
        k0 = a0 + mr - p0c
        sel = slice(k0, k0 + SR * B)
        cc = slice(mc, mc + H)
        use = land[a0 + mr:a1 + mr, cc]
        oc = ocean[a0 + mr:a1 + mr, cc]
        st = np.where(use, sl[sel, cc] > tan35, np.nan).astype(np.float32)
        rv = np.where(use, rel[sel, cc], np.nan).astype(np.float32)
        cv = np.where(use, np.abs(lap[sel, cc]), np.nan).astype(np.float32)
        shp = (SR, B, 100, B)
        lf = use.reshape(shp).mean(axis=(1, 3))
        landfrac[s:s + SR] = lf
        oceanfrac[s:s + SR] = oc.reshape(shp).mean(axis=(1, 3))
        # nanmean without warnings: (sum of valid)/(count of valid)
        stv = np.where(np.isnan(st), 0, st).reshape(shp).sum(axis=(1, 3)) / np.maximum(
            (~np.isnan(st)).reshape(shp).sum(axis=(1, 3)), 1)
        steep[s:s + SR] = stv
        relief[s:s + SR] = _block_pct(rv.reshape(shp), 95)
        curv[s:s + SR] = _block_pct(cv.reshape(shp), 95)
    thin = landfrac < MIN_LAND
    for a in (steep, relief, curv):
        a[thin] = 0
    # coast: within COAST_M of the sea, measured on a 6x reduced mask
    coast = np.zeros((100, 100), np.float32)
    if ocean.any():
        o = ocean[mr:mr + H, mc:mc + H]
        red = o.reshape(H // 6, 6, H // 6, 6).any(axis=(1, 3))
        dist = ndimage.distance_transform_edt(~red) * 6 * DY
        near = (dist <= COAST_M).reshape(100, B // 6, 100, B // 6).any(axis=(1, 3))
        coast = (near & (landfrac >= MIN_LAND)).astype(np.float32)
    barren = read_barren(Path(cells_dir), name)
    if barren is None:
        barren = np.zeros((100, 100), np.float32)
    np.savez_compressed(out, steep=steep, relief=relief, curv=curv, barren=barren, coast=coast, landfrac=landfrac,
                        oceanfrac=oceanfrac)
    return f"{out} ({time.time() - t0:.0f} s)"


# ----------------------------------------------------------------------------------------------------------- OSM
def osm_conf(work: Path) -> Path:
    import pyogrio
    text = (Path(pyogrio.__file__).parent / "gdal_data" / "osmconf.ini").read_text(encoding="utf-8")
    out, section = [], None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1]
        if section in ("points", "lines", "multipolygons") and s.startswith("attributes="):
            have = s[len("attributes="):].split(",")
            line = "attributes=" + ",".join(have + [t for t in ("natural", "waterway") if t not in have])
        out.append(line)
    p = work / "osmconf.ini"
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    return p


def osm_features(pbf: Path, work: Path):
    """(line_lengths grid pieces, points) as arrays: cliff segments (lon, lat, metres) and feature points (lon, lat)."""
    import pyogrio.raw
    import shapely
    os.environ["OSM_CONFIG_FILE"] = str(osm_conf(work))
    os.environ.setdefault("OSM_MAX_TMPFILE_SIZE", "2000")
    nat = ",".join(f"'{t}'" for t in OSM_POINT_NATURAL)
    segs, pts = [], []

    def add_lines(g):
        g = shapely.segmentize(g, 0.0001)
        co, idx = shapely.get_coordinates(g, return_index=True)
        same = idx[1:] == idx[:-1]
        a, b = co[:-1][same], co[1:][same]
        mid = (a + b) / 2
        dxm = (b[:, 0] - a[:, 0]) * M_PER_DEG * np.cos(np.radians(mid[:, 1]))
        dym = (b[:, 1] - a[:, 1]) * M_PER_DEG
        segs.append(np.column_stack([mid, np.hypot(dxm, dym)]))

    t0 = time.time()
    _m, _f, geom, data = pyogrio.raw.read(str(pbf), layer="lines", columns=["natural", "waterway"],
                                          where="natural = 'cliff' OR waterway = 'waterfall'")
    g = shapely.from_wkb(geom)
    cols = dict(zip(_m["fields"], data))
    cl = np.array([x == "cliff" for x in cols["natural"]])
    log(f"  OSM lines: {int(cl.sum())} cliff ways, {int((~cl).sum())} waterfall ways, {time.time() - t0:.0f} s")
    if cl.any():
        add_lines(g[cl])
    if (~cl).any():
        pts.append(shapely.get_coordinates(shapely.centroid(g[~cl])))
    t0 = time.time()
    _m, _f, geom, data = pyogrio.raw.read(str(pbf), layer="points", columns=["natural"],
                                          where=f"natural IN ({nat}) OR waterway = 'waterfall'")
    g = shapely.from_wkb(geom)
    pts.append(shapely.get_coordinates(g))
    log(f"  OSM points: {len(g)} features, {time.time() - t0:.0f} s")
    t0 = time.time()
    _m, _f, geom, data = pyogrio.raw.read(str(pbf), layer="multipolygons", columns=["natural"],
                                          where=f"natural IN ({nat}, 'cliff')")
    g = shapely.from_wkb(geom)
    cols = dict(zip(_m["fields"], data))
    cl = np.array([x == "cliff" for x in cols["natural"]])
    if cl.any():
        add_lines(shapely.boundary(g[cl]))
    if (~cl).any():
        pts.append(shapely.get_coordinates(shapely.centroid(g[~cl])))
    log(f"  OSM areas: {len(g)} features ({int(cl.sum())} cliff rings), {time.time() - t0:.0f} s")
    s = np.vstack(segs) if segs else np.zeros((0, 3))
    p = np.vstack(pts) if pts else np.zeros((0, 2))
    return s, p


# ------------------------------------------------------------------------------------------------- the lattice
class Lattice:
    def __init__(self, cells):
        lat0s = [c[0] for c in cells]
        lon0s = [c[1] for c in cells]
        self.lon_w, self.lat_n = min(lon0s), max(lat0s) + 1
        self.W = (max(lon0s) + 1 - self.lon_w) * 100
        self.H = (self.lat_n - min(lat0s)) * 100

    def rc(self, lon, lat):
        c = np.floor((np.asarray(lon) - self.lon_w) / BLOCK + 1e-9).astype(int)
        r = np.floor((self.lat_n - np.asarray(lat)) / BLOCK + 1e-9).astype(int)
        return r, c

    def center(self, r, c):
        return self.lon_w + (c + 0.5) * BLOCK, self.lat_n - (r + 0.5) * BLOCK


def combine(g):
    s = {k: ramp(g[k], *ANCHORS[k]) for k in ("steep", "relief", "curv", "barren")}
    s["osm"] = np.maximum(ramp(g["cliffs_m"], *ANCHORS["cliffs_m"]), 0.6 * ramp(g["pts"], *ANCHORS["pts"]))
    # bare ground only counts in full where the 10 m surface is also rough: lava, scree and crags, not playas and dunes
    s["barren"] = s["barren"] * np.maximum(0.3, ramp(g["relief"], 3.0, 15.0))
    base = sum(WEIGHTS[k] * s[k] for k in WEIGHTS)
    cliffy = ramp(g["cliffs_m"], *ANCHORS["cliffs_m"]) >= CLIFF_KEEP
    damp = 1 - TREE_DAMP * ramp(g["treed"], TREE_LO, TREE_HI)
    base = np.where(cliffy, base, base * damp)
    top = np.maximum.reduce([s["steep"], s["relief"], s["osm"]])
    coast = (g["coast"] > 0) & (top > COAST_MIN)
    need = np.where(coast, np.maximum(base, COAST_FLOOR + COAST_SPAN * top), base)
    return np.clip(need, 0, 1).astype(np.float32)


def load_landmarks(path):
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else []


def landmark_grid(lat, lms):
    """(H, W) array of the index+1 of the first landmark touching each block, 0 for none."""
    out = np.zeros((lat.H, lat.W), np.int16)
    for i, m in enumerate(lms):
        r0, c0 = lat.rc(m["west"], m["north"])
        r1, c1 = lat.rc(m["east"] - 1e-9, m["south"] + 1e-9)
        r0, c0, r1, c1 = max(r0, 0), max(c0, 0), min(r1, lat.H - 1), min(c1, lat.W - 1)
        if r1 < r0 or c1 < c0:
            continue
        sub = out[r0:r1 + 1, c0:c1 + 1]
        sub[sub == 0] = i + 1
    return out


# ---------------------------------------------------------------------------------------------------- the image
def render_map(args, lat, need, covered, thr, lms, lmk, labels=LABELS):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import Window
    from PIL import Image, ImageDraw, ImageFont
    PX, PY = 256, 184                                      # map pixels per degree (lon, lat): 0.72 = cos(44 deg)
    wdeg, hdeg = lat.W // 100, lat.H // 100
    Wp, Hp = wdeg * PX, hdeg * PY
    dem = np.full((Hp, Wp), np.nan, np.float32)
    for lat0, lon0 in covered:
        tif = Path(args.cache) / "3dep13" / f"USGS_13_n{lat0 + 1}w{-lon0}.tif"
        with rasterio.open(tif) as ds:
            tr = ds.transform
            r0 = int(round((tr.f - (lat0 + 1)) / -tr.e))
            c0 = int(round((lon0 - tr.c) / tr.a))
            # masked read: nodata must not be averaged into the coast pixels (it pulled the shore inland)
            z = ds.read(1, window=Window(c0, r0, DEM_SPD, DEM_SPD), out_shape=(PY, PX),
                        resampling=Resampling.average, masked=True).astype(np.float32).filled(np.nan)
        y0, x0 = (lat.lat_n - (lat0 + 1)) * PY, (lon0 - lat.lon_w) * PX
        dem[y0:y0 + PY, x0:x0 + PX] = z
    have = ~np.isnan(dem)
    zz = np.where(have, dem, 0.0)
    zz[zz < 0] = 0
    dxm, dym = 111195.0 / PX * 0.72, 111195.0 / PY
    gy, gx = np.gradient(zz * 3.0, dym, dxm)               # 3x vertical exaggeration at 300-400 m pixels
    az, alt = math.radians(315), math.radians(40)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(gy, -gx)
    hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    hs = np.clip(hs, 0, 1)
    g = (60 + 170 * hs).astype(np.uint8)
    img = np.stack([g, g, g], axis=2).astype(np.float32)
    sea = have & (dem <= 0.5)
    img[sea] = img[sea] * 0.5 + np.array([60, 90, 120], np.float32) * 0.5
    img[~have] = 255
    # tint the blocks: map pixel -> block
    xs = lat.lon_w + (np.arange(Wp) + 0.5) / PX
    ys = lat.lat_n - (np.arange(Hp) + 0.5) / PY
    rr = np.floor((lat.lat_n - ys) / BLOCK).astype(int)
    cc = np.floor((xs - lat.lon_w) / BLOCK).astype(int)
    nv = need[np.ix_(rr, cc)]
    nv = np.where(np.isnan(nv), 0, nv)
    from scipy import ndimage
    nv = ndimage.maximum_filter(nv, size=2)                # keep 1-block features visible at ~2 px
    sel = nv >= thr[0]
    t = np.clip((nv - thr[0]) / max(1e-6, 0.85 - thr[0]), 0, 1)
    col = np.stack([255 * np.ones_like(t), 230 - 200 * t, 40 + 20 * t], axis=2)    # yellow -> red
    a = (0.80 * sel)[..., None]
    img = img * (1 - a) + col * a
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.load_default(size=22)
    except TypeError:
        font = ImageFont.load_default()
    for nm, la, lo in labels:
        x, y = (lo - lat.lon_w) * PX, (lat.lat_n - la) * PY
        d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(0, 0, 0), width=3)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255))
        for ox in (-2, 0, 2):
            for oy in (-2, 0, 2):
                d.text((x + 9 + ox, y - 11 + oy), nm, fill=(255, 255, 255), font=font)
        d.text((x + 9, y - 11), nm, fill=(0, 0, 0), font=font)
    for m in lms:                                          # landmark boxes, cyan
        x0, x1 = (m["west"] - lat.lon_w) * PX, (m["east"] - lat.lon_w) * PX
        y0, y1 = (lat.lat_n - m["north"]) * PY, (lat.lat_n - m["south"]) * PY
        d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], outline=(0, 230, 255), width=2)
    # legend
    d.rectangle([10, Hp - 30 - 28 * len(thr), 34, Hp - 10 - 28 * len(thr)], outline=(0, 230, 255), width=2)
    d.text((42, Hp - 32 - 28 * len(thr)), "landmark box", fill=(0, 0, 0), font=font)
    for i, tt in enumerate(thr):
        tv = min(1, (tt - thr[0]) / max(1e-6, 0.85 - thr[0]))
        c = (255, int(230 - 200 * tv), int(40 + 20 * tv))
        d.rectangle([10, Hp - 30 - 28 * i, 34, Hp - 10 - 28 * i], fill=c, outline=(0, 0, 0))
        d.text((42, Hp - 32 - 28 * i), f"need >= {tt:.2f}", fill=(0, 0, 0), font=font)
    im.save(args.out / "need-map.png", optimize=True)
    log(f"map {Wp} x {Hp} written")


# ------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", default="D:/RealWorld/baker-cache", help="baker cache (3dep13/, osm/)")
    ap.add_argument("--cells", default="D:/RealWorld/rigdata/cells", help="folder with coverage.json and .rwv files")
    ap.add_argument("--state", help="the state of the bake in --cells (default: its coverage.json region, else Oregon)")
    ap.add_argument("--out", help="default <cache>/detail-need (Oregon) or <cache>/detail-need-<tag>")
    ap.add_argument("--work", help="scratch folder for per-cell metrics (default: the Oregon run's old folder, else <out>/work)")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--force", action="store_true", help="recompute cached per-cell metrics")
    ap.add_argument("--skip-osm", action="store_true")
    ap.add_argument("--only", help="comma list of cells to compute (testing)")
    ap.add_argument("--no-map", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.45, help="blocks with need >= this are selected")
    ap.add_argument("--landmarks", help="always-selected boxes (JSON list; default the state's file)")
    args = ap.parse_args()
    state = args.state
    if not state:
        try:
            state = (json.loads((Path(args.cells) / "coverage.json").read_text()).get("region") or {}).get("state")
        except OSError:
            state = None
    cfg = state_config(state or "Oregon")
    args.landmarks = args.landmarks or cfg["landmarks"]
    oregon = cfg["tag"] == "oregon"
    args.out = Path(args.out or (args.cache + "/detail-need" if oregon else f"{args.cache}/detail-need-{cfg['tag']}"))
    args.work = Path(args.work or (r"C:\Users\<user>\AppData\Local\Temp\claude\s\472650486249\scratchpad\detail-need"
                                   if oregon else args.out / "work"))
    args.out.mkdir(parents=True, exist_ok=True)
    args.work.mkdir(parents=True, exist_ok=True)

    cov = json.loads((Path(args.cells) / "coverage.json").read_text())
    names = [c["name"] for c in cov["cells"]]
    if args.only:
        names = [n for n in names if n in args.only.split(",")]
    covered = [(int(re.match(r"n(\d+)w(\d+)", n)[1]), -int(re.match(r"n(\d+)w(\d+)", n)[2])) for n in names]
    log(f"{len(names)} cells")
    jobs = [(n, args.cache + "/3dep13", args.cells, str(args.work), args.force, cfg["oceanWest"]) for n in names]
    with ProcessPoolExecutor(args.workers) as ex:
        for r in ex.map(cell_metrics, jobs):
            log("cell", r)

    lat = Lattice(covered)
    grid = {k: np.full((lat.H, lat.W), np.nan, np.float32)
            for k in ("steep", "relief", "curv", "barren", "coast", "landfrac")}
    for n, (la0, lo0) in zip(names, covered):
        z = np.load(args.work / f"{n}.npz")
        r0 = (lat.lat_n - (la0 + 1)) * 100
        c0 = (lo0 - lat.lon_w) * 100
        for k in grid:
            grid[k][r0:r0 + 100, c0:c0 + 100] = z[k]
    inside = ~np.isnan(grid["steep"])
    grid["treed"] = np.full((lat.H, lat.W), np.nan, np.float32)
    ids = tree_ids()
    log(f"tree classes (treeDensity >= {TREE_MIN_DENSITY}): {ids}")
    for n, (la0, lo0) in zip(names, covered):
        cf = args.work / f"{n}.treed.npy"
        if not cf.exists() or args.force:
            np.save(cf, read_treed(Path(args.cells), n, ids))
        r0 = (lat.lat_n - (la0 + 1)) * 100
        c0 = (lo0 - lat.lon_w) * 100
        grid["treed"][r0:r0 + 100, c0:c0 + 100] = np.load(cf)
    grid["cliffs_m"] = np.where(inside, 0, np.nan).astype(np.float32)
    grid["pts"] = grid["cliffs_m"].copy()

    osmf = args.work / "osm.npz"
    if not args.skip_osm:
        if not osmf.exists() or args.force:
            pbf = Path(args.cache) / "osm" / cfg["pbf"]
            log("reading OSM", pbf)
            s, p = osm_features(pbf, args.work)
            np.savez_compressed(osmf, segs=s, pts=p)
        o = np.load(osmf)
        s, p = o["segs"], o["pts"]
        if len(s):
            r, c = lat.rc(s[:, 0], s[:, 1])
            ok = (r >= 0) & (r < lat.H) & (c >= 0) & (c < lat.W)
            np.add.at(grid["cliffs_m"], (r[ok], c[ok]), s[ok, 2].astype(np.float32))
        if len(p):
            r, c = lat.rc(p[:, 0], p[:, 1])
            ok = (r >= 0) & (r < lat.H) & (c >= 0) & (c < lat.W)
            np.add.at(grid["pts"], (r[ok], c[ok]), 1.0)
        grid["cliffs_m"][~inside] = np.nan
        grid["pts"][~inside] = np.nan
        log(f"OSM: {len(s)} cliff segments, {len(p)} point features")

    g = {k: np.nan_to_num(v) for k, v in grid.items()}
    need = combine(g)
    need[~inside] = np.nan
    grid["need"] = need
    # report distributions
    v = inside
    log("metric percentiles over scored blocks (50, 90, 99):")
    for k in ("steep", "relief", "curv", "barren", "treed", "cliffs_m", "pts", "need"):
        log(f"  {k:9s}", np.round(np.percentile(grid[k][v], [50, 90, 99]), 3))
    area = (np.cos(np.radians(lat.lat_n - (np.arange(lat.H) + 0.5) * BLOCK))[:, None] * BLOCK * M_PER_DEG * BLOCK * M_PER_DEG / 1e6
            * np.ones((1, lat.W)))
    tot = area[v].sum()
    log(f"scored area {tot:,.0f} km2, {int(v.sum())} blocks, {int((grid['coast'][v] > 0).sum())} coast blocks")
    lms = load_landmarks(args.landmarks)
    lmg = landmark_grid(lat, lms)
    lmk = (lmg > 0) & v
    grid["landmark"] = np.where(v, lmk, np.nan).astype(np.float32)
    log(f"{len(lms)} landmark boxes touch {int(lmk.sum())} blocks, {area[lmk].sum():,.0f} km2")
    table = []
    for t in sorted(set(THRESHOLDS + [args.threshold])):
        sel = v & (need >= t)
        extra = lmk & ~sel
        table.append({"threshold": t, "blocks": int(sel.sum()), "km2": round(float(area[sel].sum()), 1),
                      "percent": round(float(100 * area[sel].sum() / tot), 2),
                      "landmark_extra_blocks": int(extra.sum()), "landmark_extra_km2": round(float(area[extra].sum()), 1)})
        log(f"  need >= {t:.2f}: {table[-1]['blocks']:6d} blocks {table[-1]['km2']:8.0f} km2 {table[-1]['percent']:5.2f} %"
            f"  (+{table[-1]['landmark_extra_km2']:.0f} km2 from landmarks)")

    import rasterio
    from rasterio.transform import from_origin
    tr = from_origin(lat.lon_w, lat.lat_n, BLOCK, BLOCK)
    with rasterio.open(args.out / "need.tif", "w", driver="GTiff", height=lat.H, width=lat.W, count=len(BANDS),
                       dtype="float32", crs="EPSG:4269", transform=tr, nodata=float("nan"), compress="deflate") as ds:
        for i, k in enumerate(BANDS, 1):
            ds.write(grid[k], i)
            ds.set_band_description(i, k)
    selected = v & ((need >= args.threshold) | lmk)
    rows, cols = np.nonzero(selected)
    order = np.argsort(-np.nan_to_num(need[rows, cols]))
    blocks = []
    bi0, bj0 = int(round(lat.lat_n * 100)), int(round(lat.lon_w * 100))
    for i in order:
        r, c = int(rows[i]), int(cols[i])
        bi, bj = bi0 - (r + 1), bj0 + c                    # exact integers: floor(lat / 0.01), floor(lon / 0.01)
        b = {"lat": round(bi / 100, 2), "lon": round(bj / 100, 2), "bi": bi, "bj": bj, "need": round(float(need[r, c]), 3),
             **{k: round(float(grid[k][r, c]), 3) for k in METRICS}}
        if lmg[r, c]:
            b["landmark"] = lms[lmg[r, c] - 1]["name"]
        blocks.append(b)
    (args.out / "blocks.json").write_text(json.dumps(
        {"block": BLOCK, "threshold": args.threshold, "note": "lat/lon are the south-west corner of each block",
         "weights": WEIGHTS, "anchors": ANCHORS, "thresholds": table, "blocks": blocks}, indent=1))
    log(f"{len(blocks)} selected blocks written ({int((v & (need >= args.threshold)).sum())} by score, "
        f"{int((lmk & ~(need >= args.threshold)).sum())} added by landmarks)")

    # spot checks
    allv = np.sort(need[v])[::-1]
    log("spot checks:")
    for nm, la, lo in cfg["spots"]:
        r, c = lat.rc(lo, la)
        r, c = int(r), int(c)
        nv = need[r, c]
        rk = int((allv > nv).sum()) + 1
        w = need[max(r - 3, 0):r + 4, max(c - 3, 0):c + 4]
        log(f"  {nm:18s} (best within 0.03 deg: {np.nanmax(w):.3f}) block ({lat.lat_n - (r + 1) * BLOCK:.2f},{lat.lon_w + c * BLOCK:.2f}) need {nv:.3f} rank {rk}/{allv.size} "
            f"({100 * rk / allv.size:.2f}%) " + " ".join(f"{k}={grid[k][r, c]:.3g}" for k in METRICS))
    if not args.no_map:
        render_map(args, lat, need, covered, [0.40, 0.50, 0.60, 0.70], lms, lmk, cfg["labels"])


if __name__ == "__main__":
    main()
