"""Fire mosaic: where forest burned lately and how it would burn in the 100 years the world lies ahead, one uint8 class per
1/3600 degree (30 m) in <cell>.rwf, in the .rwv layout (docs/FORMAT.md "Vegetation").

    python -I tools/baker/fire.py CELLS --cache D:/RealWorld/baker-cache [--only CELL ...] [--workers N] [--prepare-only]

CELLS is a bake folder (coverage.json and the .rwc cells; a cell with a .rwv or .rwc gets a file). The files and the
coverage.json "fire" entry are written into it. Nothing is read from or written to any other bake folder.

Classes (the world is about 100 years after today, so a fire of the last 40 years is 100 to 140 years old there, mature
forest but never old growth; fires "of the future" are simulated, see below):

    0  none                    no burn, or not forest (no data, water, shrub and grass country, non-forest BpS)
    1  regrowth_young          stand-replacing fire 0-30 years before the world's time: dense young regrowth, snags
    2  regrowth_mid            stand-replacing fire 30-100 years before: young-to-mid stand, smaller trees
    3  real_burn               a real wildfire of 1984-2025 (high severity, or moderate): mature stand, no old growth
    4  open_frequent          frequent-fire forest (ponderosa, dry mixed conifer, oak): open, park-like, grassy
    5  mixed_patch             mixed-severity patch: a patchwork of gaps and thinned stands

Method.
1. Real burns, two sources folded into one latest-year-per-severity raster on the BpS grid (cache/fire/dist-<region>.tif):
   a. LANDFIRE Annual Disturbance (Dist) 1999-2025, one whole CONUS zip per year (landfire.gov, no account). Its fire
      pixels carry MTBS burn severity (USGS / USFS Monitoring Trends in Burn Severity), RAVG or BARC where MTBS has none.
      Only wildfire (Fire, Wildfire, Wildland Fire, Wildland Fire Use) counts: prescribed burns are people's, and there are
      none in the world.
   b. MTBS annual thematic burn severity mosaics 1984-1998 (the years Dist lacks), one whole CONUS zip per year from the
      USGS ScienceBase data release (public domain; classes 1 unburned-low, 2 low, 3 moderate, 4 high, 5 increased
      greenness, 6 non-processing mask), and the MTBS burned area boundaries (one whole file): mosaic samples inside a
      "Prescribed Fire" perimeter of the same year (and in no other perimeter) are dropped. Resampled to the BpS grid
      (nearest) when it is on another one.
   High severity (Dist high and high-medium, MTBS class 4) makes class 3 wherever it is; moderate severity (Dist medium,
   MTBS class 3) makes class 3 only on forest BpS. A 1984-1998 fire is 127-141 years old in the world: mature, like the rest.
2. Natural regime: LANDFIRE BpS (LF2020) attributes FRI_REPLAC, FRI_MIXED, FRI_SURFAC (mean fire return interval per
   severity, years) and PRC_* (share of fires). For a BpS forest sample the chance that stand-replacing fire burned it in the
   last T = 100 years is 1 - exp(-T / FRI_REPLAC); likewise mixed severity. A smooth, seeded value-noise field (one per
   patch scale, in global sample coordinates, so cell edges match and the same input always gives the same output) is
   turned into a uniform number per sample; a sample burned if that number is below the chance. The patch scale grows with
   the interval (rare fires are big patches: 4.5 km lattice for >= 200 years, 2.4 km for 80-200, 1.2 km shorter), each with
   a second octave for ragged edges. Years since the fire come from a second field through the truncated exponential
   (class 1 under 30 years, class 2 older). Frequent-fire forest (surface fire FRI <= 35 years and at least half of the
   fires) is class 4 except where a stand-replacing patch is younger than 50 years (older ones are thinned open again).
   BpS of the valley prairies and oak savannas (HUMAN_FIRE_BPS) get no simulated fire: their short intervals came from
   people's burning.
3. Priority: real burn (3) > simulated regrowth (1, 2) > mixed (5) > open (4) (a real burn is certain; a simulated one over it
   would be a second fire, and would hide the real map).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import source_3dep  # noqa: E402
import source_landfire  # noqa: E402
from grid import cell_name  # noqa: E402
from vegetation import write_rwv, read_rwv, sha256_file  # noqa: E402

SPD = 3600
TILE = 360
EXT = ".rwf"
VERSION = "1.1"
SEED = 20261208
T_YEARS = 100.0                 # the world lies about this long after the data
NONE, REGROW_YOUNG, REGROW_MID, REAL_BURN, OPEN_FREQUENT, MIXED_PATCH = 0, 1, 2, 3, 4, 5
CLASSES = {REGROW_YOUNG: "regrowth_young", REGROW_MID: "regrowth_mid", REAL_BURN: "real_burn",
           OPEN_FREQUENT: "open_frequent", MIXED_PATCH: "mixed_patch"}
FOREST_GROUPS = {"conifer", "hardwood", "conifer-hardwood"}
FIRE_TYPES = {"fire", "wildfire", "wildland fire", "wildland fire use"}
# BpS whose short fire interval came from people's burning (Kalapuya and other Native burning kept the Willamette, Umpqua and
# Rogue valleys' prairie and oak savanna open); the world has no human burning, and the vegetation classes already let that land
# fill in with forest (docs/VEGETATION.md), so no fire regime is applied there.
HUMAN_FIRE_BPS = ("willamette valley", "north pacific oak woodland")
SURFACE_FRI_MAX = 35.0          # frequent-fire forest: surface fire at least this often...
SURFACE_SHARE_MIN = 50.0        # ...and at least this share of its fires (PRC_SURFAC)
OPEN_AGE_MAX = 50.0             # a stand-replacing patch of frequent-fire forest older than this is open again

DIST_BASE = "https://landfire.gov/data-downloads/CONUS_Disturbance/"
# year -> LANDFIRE version prefix of the zip that holds that year's disturbance (found by the files' names on landfire.gov)
DIST_VERSION = {1999: 2001, 2000: 2001, 2001: 2001, 2002: 2001, 2003: 2001, 2004: 2001, 2005: 2001, 2006: 2001, 2007: 2001,
                2008: 2008, 2009: 2010, 2010: 2010, 2011: 2012, 2012: 2012, 2013: 2014, 2014: 2014, 2015: 2016, 2016: 2016,
                2017: 2020, 2018: 2020, 2019: 2020, 2020: 2020, 2021: 2022, 2022: 2022, 2023: 2023, 2024: 2024, 2025: 2025}
# MTBS annual thematic burn severity mosaics 1984-1998 (public domain; USGS ScienceBase data release, DOI 10.5066/P9NETC0T):
# year -> ScienceBase item id. Each item holds mtbs_CONUS_<year>.zip (one whole GeoTIFF, about 4 MB) beside AK / HI / PR ones.
MTBS_YEARS = tuple(range(1984, 1999))
MTBS_ITEMS = {1984: "5e9228f982ce172707f02d58", 1985: "5e9228ea82ce172707f02d56", 1986: "5e9228dd82ce172707f02d54",
              1987: "5e9228d282ce172707f02d52", 1988: "5e9228c782ce172707f02d50", 1989: "5e9228bc82ce172707f02d4e",
              1990: "5e9228ac82ce172707f02d4c", 1991: "5e9228a082ce172707f02d4a", 1992: "5e9226b882ce172707f02d45",
              1993: "5e92288382ce172707f02d47", 1994: "5e9222a882ce172707f02d3f", 1995: "5e921c9482ce172707f02d39",
              1996: "5e921c8982ce172707f02d37", 1997: "5e921c7d82ce172707f02d35", 1998: "5e921c6e82ce172707f02d33"}
SCIENCEBASE_ITEM = "https://www.sciencebase.gov/catalog/item/{id}?format=json"
# MTBS burned area boundaries (ver. 12.0, DOI 10.5066/P9IED7RZ): the whole shapefile zip, for each fire's type.
MTBS_PERIMS_ITEM = "5e7229b8e4b01d509268afba"
MTBS_PERIMS_FILE = "mtbs_perims_DD.zip"
MTBS_PRESCRIBED = "prescribed fire"
MTBS_HIGH, MTBS_MODERATE = 4, 3                  # thematic classes (1 unburned-low, 2 low, 5 greener, 6 not processed: no burn)
SOURCES = [
    "LANDFIRE Annual Disturbance 1999-2025 (USGS / USFS, public domain; fire pixels carry MTBS burn severity, USGS and USFS "
    "Monitoring Trends in Burn Severity; RAVG and BARC where MTBS has none)",
    "MTBS thematic burn severity mosaics 1984-1998 and burned area boundaries (USGS / USFS Monitoring Trends in Burn "
    "Severity, public domain, https://doi.org/10.5066/P9NETC0T and https://doi.org/10.5066/P9IED7RZ; prescribed fires left out)",
    "LANDFIRE BpS LF2020 fire regime attributes (FRI_REPLAC, FRI_MIXED, FRI_SURFAC, PRC_*; USGS / USFS, public domain)",
]
ATTRIBUTION = ("Burn data: MTBS (Monitoring Trends in Burn Severity) 1984-1998 and LANDFIRE annual disturbance 1999-2025 "
               "(MTBS severity), USGS and USFS, public domain. Fire regimes: LANDFIRE "
               "Biophysical Settings, USGS and USFS, public domain. Simulated burns are this mod's own, seeded noise.")


# ------------------------------------------------------------------ the real burns

def _dist_url(year: int) -> str:
    v = DIST_VERSION[year]
    return f"{DIST_BASE}LF{v}_Dist{year % 100:02d}_CONUS.zip"


def _verify_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as z:
        if not any(n.lower().endswith(".tif") for n in z.namelist()):
            raise ValueError("no .tif in the zip")


def _sciencebase_file(item_id: str, name: str, key: str, cache_dir: Path, log=print) -> dict:
    """The download description of one file of a ScienceBase item (found from the item's catalog entry: its id is fixed, the
    file's address is not; nothing about any place is sent). When the server cannot be reached and the file is cached with
    its description, that description is used."""
    import requests
    try:
        r = requests.get(SCIENCEBASE_ITEM.format(id=item_id), headers=source_3dep.UA, timeout=60)
        r.raise_for_status()
        for f in r.json().get("files", []):
            if f.get("name") == name:
                return {"id": key, "name": name, "url": f["url"], "kind": "current", "size": int(f.get("size", 0)),
                        "lastModified": "", "etag": f.get("checksum", {}).get("value", "") if isinstance(f.get("checksum"), dict) else ""}
        raise ValueError(f"ScienceBase item {item_id} has no file {name}")
    except requests.RequestException as e:
        meta = Path(cache_dir) / "fire" / (name + ".json")
        if (Path(cache_dir) / "fire" / name).exists() and meta.exists():
            log(f"  {key}: ScienceBase not reachable ({e}); using the cached copy")
            return json.loads(meta.read_text())
        raise


def mtbs_zip(year: int, cache_dir: Path, log=print) -> Path:
    """The MTBS CONUS thematic burn severity mosaic zip of `year` (cached whole file, .json sidecar, atomic write)."""
    tile = _sciencebase_file(MTBS_ITEMS[year], f"mtbs_CONUS_{year}.zip", f"mtbs{year}", cache_dir, log)
    return source_3dep.download(tile, cache_dir, log=log, subdir="fire", verify=_verify_zip)


def perims_zip(cache_dir: Path, log=print) -> Path:
    """The MTBS burned area boundaries zip (one whole file, 374 MB; each fire's type and ignition date)."""
    tile = _sciencebase_file(MTBS_PERIMS_ITEM, MTBS_PERIMS_FILE, "mtbs-perims", cache_dir, log)
    return source_3dep.download(tile, cache_dir, log=log, subdir="fire", verify=_verify_perims)


def _verify_perims(path: Path) -> None:
    with zipfile.ZipFile(path) as z:
        if not any(n.lower().endswith(".shp") for n in z.namelist()):
            raise ValueError("no .shp in the zip")


def fire_dir(cache_dir: Path) -> Path:
    d = Path(cache_dir) / "fire"
    d.mkdir(parents=True, exist_ok=True)
    return d


def dist_path(cache_dir: Path) -> Path:
    import region
    return fire_dir(cache_dir) / f"dist-{region.tag()}.tif"


def _severity_lut(zip_path: Path) -> np.ndarray:
    """LUT[value] -> 0 nothing, 2 moderate wildfire, 3 high wildfire, for one year's raster values."""
    with zipfile.ZipFile(zip_path) as z:
        n = [n for n in z.namelist() if n.lower().endswith(".csv") and "csv_data" in n.lower()]
        if not n:
            n = [n for n in z.namelist() if n.lower().endswith(".csv")]
        text = z.read(max(n, key=lambda x: z.getinfo(x).file_size)).decode("utf-8-sig", errors="replace")
    lut = np.zeros(4096, dtype=np.uint8)
    for r in csv.DictReader(io.StringIO(text)):
        r = {k.strip().upper(): (v or "").strip() for k, v in r.items()}
        try:
            v = int(r["VALUE"])
        except (KeyError, ValueError):
            continue
        if not 0 <= v < 4096 or r.get("DIST_TYPE", "").lower() not in FIRE_TYPES:
            continue
        sev = r.get("SEVERITY", "").lower()
        if sev in ("high", "high-medium"):
            lut[v] = 3
        elif sev in ("medium", "medium-high", "medium-low"):
            lut[v] = 2
    return lut


def _burn_year(ds, shape, r0, c0, lut, hi, mo, y, band: int = 4096, drop=None):
    """Sets hi / mo (the clip's layers, in place) to year y where the severity is high / moderate, reading the year's
    raster `ds` (its first sample is at clip row r0, column c0 of the clip's frame, may be negative) in bands of rows.
    `drop(b0, b1)`, if given, returns a bool array (rows b0..b1 of the clip) of the samples to leave out.
    Returns the two sample counts."""
    from rasterio.windows import Window
    n_hi = n_mo = 0
    cs, ce = max(c0, 0), min(c0 + shape[1], ds.width)
    for b0 in range(0, shape[0], band):
        b1 = min(shape[0], b0 + band)
        a = np.zeros((b1 - b0, shape[1]), dtype=np.int32)
        rs, re = max(r0 + b0, 0), min(r0 + b1, ds.height)
        if re > rs and ce > cs:
            a[rs - r0 - b0:re - r0 - b0, cs - c0:ce - c0] = ds.read(1, window=Window(cs, rs, ce - cs, re - rs))
        sev = lut[np.clip(a, 0, 4095)]
        sev[a < 0] = 0
        if drop is not None:
            sev[drop(b0, b1)] = 0
        hi[b0:b1][sev == 3] = y
        mo[b0:b1][sev == 2] = y
        n_hi += int((sev == 3).sum())
        n_mo += int((sev == 2).sum())
    return n_hi, n_mo


def mtbs_lut() -> np.ndarray:
    """LUT[class] for the MTBS thematic mosaic: 3 (high) for class 4, 2 (moderate) for class 3, nothing else (1 unburned to
    low, 2 low, 5 increased greenness, 6 non-processing mask and 0 background are no burn)."""
    lut = np.zeros(4096, dtype=np.uint8)
    lut[MTBS_HIGH] = 3
    lut[MTBS_MODERATE] = 2
    return lut


def _same_projection(a, b) -> bool:
    """True when two CRS are the same Albers projection on the same ellipsoid (the MTBS mosaics say ESRI:102039, LANDFIRE's
    clips say NAD83 / Conus Albers: one projection, two names)."""
    from pyproj import CRS
    keys = ("proj", "lat_0", "lon_0", "lat_1", "lat_2", "x_0", "y_0", "ellps")
    da, db = CRS.from_user_input(a.to_wkt()).to_dict(), CRS.from_user_input(b.to_wkt()).to_dict()
    return all(da.get(k) == db.get(k) or (isinstance(da.get(k), float) and isinstance(db.get(k), float)
                                          and abs(da[k] - db[k]) < 1e-9) for k in keys)


def mtbs_prescribed(cache_dir: Path, crs, years, log=print):
    """{year: (prescribed, other)}: the MTBS burned area boundaries of 1984-1998 inside the region's box, as shapely polygons in
    `crs`, split into the "Prescribed Fire" ones and all the others (wildfire, wildland fire use, unknown), by ignition year."""
    import pyogrio
    import shapely
    from pyproj import Transformer
    from shapely.ops import transform
    import region
    zp = perims_zip(cache_dir, log=log)
    meta, _, geom, fields = pyogrio.raw.read(f"/vsizip/{zp.as_posix()}", columns=["Incid_Type", "Ig_Date"], bbox=region.box())
    cols = dict(zip(meta["fields"], fields))
    tr = Transformer.from_crs("EPSG:4269", crs, always_xy=True).transform
    out = {y: ([], []) for y in years}
    for g, t, d in zip(geom, cols["Incid_Type"], cols["Ig_Date"]):
        y = int(str(d)[:4]) if str(d) not in ("NaT", "") else 0
        if y in out and g is not None:
            out[y][0 if str(t).strip().lower() == MTBS_PRESCRIBED else 1].append(shapely.transform(shapely.from_wkb(g), lambda a: np.column_stack(tr(a[:, 0], a[:, 1]))))
    return out


def _prescribed_drop(presc, other, bt, width):
    """A `drop(b0, b1)` for _burn_year: the samples in a prescribed perimeter and in no other perimeter."""
    from affine import Affine
    from rasterio.features import rasterize
    if not presc:
        return None

    def drop(b0, b1):
        t = Affine(bt.a, 0, bt.c, 0, bt.e, bt.f + b0 * bt.e)
        h = b1 - b0
        top, bot = bt.f + b0 * bt.e, bt.f + b1 * bt.e
        sel = [g for g in presc if g.bounds[3] >= bot and g.bounds[1] <= top]
        if not sel:
            return np.zeros((h, width), dtype=bool)
        p = rasterize(sel, out_shape=(h, width), transform=t, fill=0, default_value=1, dtype="uint8").astype(bool)
        o = [g for g in other if g.bounds[3] >= bot and g.bounds[1] <= top]
        if o and p.any():
            p &= ~rasterize(o, out_shape=(h, width), transform=t, fill=0, default_value=1, dtype="uint8").astype(bool)
        return p
    return drop


def prepare(cache_dir: Path, log=print, years=None, mtbs_years=None) -> Path:
    """Download (whole zips, nothing about any place is sent) the yearly disturbance files (1999-2025) and the MTBS mosaics
    (1984-1998) and fold them into cache/fire/dist-<region>.tif: two uint16 bands on the BpS clip's grid, the latest year of
    high-severity and of moderate wildfire (0 = none). Reused when it is current."""
    import rasterio
    from rasterio.windows import Window
    years = sorted(years or DIST_VERSION)
    mtbs_years = sorted(MTBS_YEARS if mtbs_years is None else mtbs_years)
    out = dist_path(cache_dir)
    stamp = out.with_suffix(".json")
    want = {"years": years, "mtbs": mtbs_years, "version": VERSION}
    if out.exists() and stamp.exists() and json.loads(stamp.read_text()) == want:
        return out
    bps_path = source_landfire.clip_path(cache_dir, "bps")
    with rasterio.open(bps_path) as b:
        bt, shape, crs = b.transform, b.shape, b.crs
    hi = np.zeros(shape, dtype=np.uint16)
    mo = np.zeros(shape, dtype=np.uint16)
    # MTBS 1984-1998 first (Dist's years come later and win where both have a fire: the latest year is kept)
    if mtbs_years:
        perims = mtbs_prescribed(cache_dir, crs, mtbs_years, log=log)
    for y in mtbs_years:
        zp = mtbs_zip(y, cache_dir, log=log)
        with zipfile.ZipFile(zp) as z:
            tif = [n for n in z.namelist() if n.lower().endswith(".tif")][0]
        with rasterio.open(f"/vsizip/{zp.as_posix()}/{tif}") as ds:
            if not _same_projection(ds.crs, crs) or abs(ds.transform.a - bt.a) > 1e-6 or abs(ds.transform.e - bt.e) > 1e-6:
                raise ValueError(f"{zp.name}: not the BpS projection and 30 m grid")
            c0 = round((bt.c - ds.transform.c) / bt.a)
            r0 = round((bt.f - ds.transform.f) / bt.e)
            if abs(c0 * bt.a + ds.transform.c - bt.c) > 1e-3 or abs(r0 * bt.e + ds.transform.f - bt.f) > 1e-3:
                raise ValueError(f"{zp.name}: grid offset is not a whole number of samples")
            presc, other = perims[y]
            n_hi, n_mo = _burn_year(ds, shape, r0, c0, mtbs_lut(), hi, mo, y, drop=_prescribed_drop(presc, other, bt, shape[1]))
        log(f"  MTBS {y}: high {n_hi * 0.0009:.0f} km2, moderate {n_mo * 0.0009:.0f} km2 "
            f"({len(presc)} prescribed-fire perimeters left out)")
    for y in years:
        url = _dist_url(y)
        tile = source_3dep.head_item(url, f"dist{y}", cache_dir, "fire", log=log, allow_redirects=False)
        zp = source_3dep.download(tile, cache_dir, log=log, subdir="fire", verify=_verify_zip)
        lut = _severity_lut(zp)
        with zipfile.ZipFile(zp) as z:
            tifs = [n for n in z.namelist() if n.lower().endswith(".tif")]
            tif = max(tifs, key=lambda n: z.getinfo(n).file_size)
        with rasterio.open(f"/vsizip/{zp.as_posix()}/{tif}") as ds:
            if ds.crs != crs or abs(ds.transform.a - bt.a) > 1e-6:
                raise ValueError(f"{zp.name}: not on the BpS grid")
            c0 = round((bt.c - ds.transform.c) / bt.a)
            r0 = round((bt.f - ds.transform.f) / bt.e)
            if abs(c0 * bt.a + ds.transform.c - bt.c) > 1e-3 or abs(r0 * bt.e + ds.transform.f - bt.f) > 1e-3:
                raise ValueError(f"{zp.name}: grid offset is not a whole number of samples")
            # A year's file may end short of the clip (2015 stops south of the 49th parallel's buffer): read the
            # overlap and leave the rest as no fire. In bands of rows, so the clip (a state's, over a billion
            # samples) never has to fit in memory more than the two result layers.
            n_hi, n_mo = _burn_year(ds, shape, r0, c0, lut, hi, mo, y)
        log(f"  {y}: high {n_hi * 0.0009:.0f} km2, moderate {n_mo * 0.0009:.0f} km2 (wildfire)")
    tmp = out.with_suffix(".tmp.tif")
    with rasterio.open(tmp, "w", driver="GTiff", width=shape[1], height=shape[0], count=2, dtype="uint16", crs=crs,
                       transform=bt, compress="lzw", tiled=True, blockxsize=512, blockysize=512, BIGTIFF="IF_SAFER") as o:
        o.write(hi, 1)
        o.write(mo, 2)
    tmp.replace(out)
    stamp.write_text(json.dumps(want))
    return out


# ------------------------------------------------------------------ the regime tables

def regime_tables(cache_dir: Path):
    """Arrays indexed by BpS value (0..N): forest flag, FRI replace / mixed / surface (years, 0 = none), PRC surface."""
    rows = {int(r["VALUE"]): r for r in source_landfire.cached_table(cache_dir, "bps")}
    n = max(rows) + 1
    forest = np.zeros(n, dtype=bool)
    fr, fm, fs = (np.zeros(n, dtype=np.float32) for _ in range(3))
    ps = np.zeros(n, dtype=np.float32)

    def num(v):
        try:
            x = float(v)
        except (TypeError, ValueError):
            return 0.0
        return x if x > 0 else 0.0

    for v, r in rows.items():
        if v < 0:
            continue
        forest[v] = (r.get("GROUPVEG", "").strip().lower() in FOREST_GROUPS
                     and not r.get("BPS_NAME", "").strip().lower().startswith(HUMAN_FIRE_BPS))
        fr[v], fm[v], fs[v], ps[v] = num(r.get("FRI_REPLAC")), num(r.get("FRI_MIXED")), num(r.get("FRI_SURFAC")), num(r.get("PRC_SURFAC"))
    return forest, fr, fm, fs, ps


# ------------------------------------------------------------------ seeded noise

_M = np.uint64(0xFFFFFFFFFFFFFFFF)


def _hash01(gi: np.ndarray, gj: np.ndarray, seed: int) -> np.ndarray:
    """A uniform number in [0, 1) per lattice point (splitmix64-style mix), the same everywhere for the same seed."""
    with np.errstate(over="ignore"):
        x = (gi.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) ^ (gj.astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F))
        x = x ^ (np.uint64(seed) * np.uint64(0x165667B19E3779F9))
        x ^= x >> np.uint64(30)
        x *= np.uint64(0xBF58476D1CE4E5B9)
        x ^= x >> np.uint64(27)
        x *= np.uint64(0x94D049BB133111EB)
        x ^= x >> np.uint64(31)
    return (x >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def _value_noise(I: np.ndarray, J: np.ndarray, spacing: int, seed: int) -> np.ndarray:
    """Smooth value noise on global sample indices I (rows) and J (columns); lattice every `spacing` samples."""
    fi, fj = I / spacing, J / spacing
    i0, j0 = np.floor(fi).astype(np.int64), np.floor(fj).astype(np.int64)
    wi, wj = fi - i0, fj - j0
    wi, wj = wi * wi * (3 - 2 * wi), wj * wj * (3 - 2 * wj)          # smoothstep
    ui = np.arange(i0.min(), i0.max() + 2)
    uj = np.arange(j0.min(), j0.max() + 2)
    lat = _hash01(ui[:, None], uj[None, :], seed).astype(np.float32)
    a, b = i0 - ui[0], j0 - uj[0]
    wi = wi.astype(np.float32)[:, None]
    wj = wj.astype(np.float32)[None, :]
    top = lat[a][:, b] * (1 - wj) + lat[a][:, b + 1] * wj
    bot = lat[a + 1][:, b] * (1 - wj) + lat[a + 1][:, b + 1] * wj
    return top * (1 - wi) + bot * wi


_QUANT = None


def _quantiles():
    """Quantile table of the two-octave field (value-noise shape does not depend on the spacing), for turning it uniform."""
    global _QUANT
    if _QUANT is None:
        n = np.arange(4096, dtype=np.int64)
        f = _field_raw(n, n, 64, 7919)
        _QUANT = np.quantile(f, np.linspace(0, 1, 2049)).astype(np.float32)
    return _QUANT


def _field_raw(I, J, spacing, seed):
    return 0.7 * _value_noise(I, J, spacing, seed) + 0.3 * _value_noise(I, J, max(spacing // 3, 2), seed + 1)


def field(I, J, spacing, seed) -> np.ndarray:
    """A smooth field of uniform numbers in [0, 1] (patches about `spacing` samples across)."""
    q = _quantiles()
    return np.interp(_field_raw(I, J, spacing, seed), q, np.linspace(0, 1, q.size)).astype(np.float32)


# ------------------------------------------------------------------ one cell

def classify(bps: np.ndarray, hi: np.ndarray, mo: np.ndarray, I0: int, J0: int, tabs) -> np.ndarray:
    forest, fr_t, fm_t, fs_t, ps_t = tabs
    n = bps.shape[0]
    valid = (bps >= 0) & (bps < forest.size)
    b = np.where(valid, bps, 0)
    is_forest = forest[b] & valid
    fr, fm, fs, ps = fr_t[b], fm_t[b], fs_t[b], ps_t[b]
    I = np.arange(I0, I0 + n, dtype=np.int64)
    J = np.arange(J0, J0 + n, dtype=np.int64)
    with np.errstate(divide="ignore", invalid="ignore"):
        lam_r = np.where(fr > 0, 1.0 / fr, 0.0).astype(np.float32)
        lam_m = np.where(fm > 0, 1.0 / fm, 0.0).astype(np.float32)
    p_r = (1 - np.exp(-T_YEARS * lam_r)).astype(np.float32)
    p_m = (1 - np.exp(-T_YEARS * lam_m)).astype(np.float32)
    frequent = (fs > 0) & (fs <= SURFACE_FRI_MAX) & (ps >= SURFACE_SHARE_MIN)

    # stand-replacing patches: scale by the interval, rare ones big
    u_r = np.empty((n, n), dtype=np.float32)
    big, mid = fr >= 200, (fr >= 80) & (fr < 200)
    for sel, sp, sd in ((big, 150, 11), (mid, 80, 12), (~(big | mid), 40, 13)):
        if sel.any():
            u_r = np.where(sel, field(I, J, sp, SEED + sd), u_r)
    v_age = field(I, J, 120, SEED + 21)
    burned_r = (u_r < p_r) & (fr > 0) & is_forest
    with np.errstate(divide="ignore", invalid="ignore"):
        age = -np.log1p(-v_age * p_r) / np.where(lam_r > 0, lam_r, 1.0)     # years since the fire, 0..T
    young = burned_r & (age < 30)
    mid_age = burned_r & (age >= 30)
    # frequent-fire forest thins an older stand-replacing patch open again
    mid_age &= ~(frequent & (age >= OPEN_AGE_MAX))
    young &= ~(frequent & (age >= OPEN_AGE_MAX))
    burned_r = young | mid_age

    u_m = field(I, J, 50, SEED + 31)
    mixed = (u_m < p_m) & (fm > 0) & is_forest & ~frequent
    u_s = field(I, J, 60, SEED + 41)
    openf = frequent & is_forest & (u_s < 0.9)

    out = np.zeros((n, n), dtype=np.uint8)
    out[openf] = OPEN_FREQUENT
    out[mixed] = MIXED_PATCH
    real = (hi > 0) | ((mo > 0) & is_forest)
    out[mid_age] = REGROW_MID
    out[young] = REGROW_YOUNG
    out[real] = REAL_BURN
    return out


class _Sampler:
    """The BpS clip and the dist raster (same grid): pixel values at a cell's 1/3600 degree sample centres."""

    def __init__(self, cache_dir: Path):
        import rasterio
        from pyproj import Transformer
        self.bps = rasterio.open(source_landfire.clip_path(cache_dir, "bps"))
        self.dist = rasterio.open(dist_path(cache_dir))
        self.t = self.bps.transform
        self.to_albers = Transformer.from_crs("EPSG:4326", self.bps.crs, always_xy=True)

    def close(self):
        self.bps.close()
        self.dist.close()

    def sample_cell(self, lat0: int, lon0: int):
        from rasterio.windows import Window
        idx = (np.arange(SPD) + 0.5) / SPD
        lats, lons = lat0 + 1 - idx, lon0 + idx
        H, W = self.bps.shape
        bps = np.full((SPD, SPD), -1, dtype=np.int16)
        hi = np.zeros((SPD, SPD), dtype=np.uint16)
        mo = np.zeros((SPD, SPD), dtype=np.uint16)
        for r0 in range(0, SPD, 400):
            la = lats[r0:r0 + 400]
            LON, LAT = np.meshgrid(lons, la)
            x, y = self.to_albers.transform(LON, LAT)
            col = np.floor((x - self.t.c) / self.t.a).astype(np.int64)
            row = np.floor((y - self.t.f) / self.t.e).astype(np.int64)
            ok = (col >= 0) & (col < W) & (row >= 0) & (row < H)
            if not ok.any():
                continue
            c0, c1 = int(col[ok].min()), int(col[ok].max()) + 1
            q0, q1 = int(row[ok].min()), int(row[ok].max()) + 1
            win = Window(c0, q0, c1 - c0, q1 - q0)
            ba = self.bps.read(1, window=win)
            da = self.dist.read(window=win)
            rc, rr = np.where(ok, col - c0, 0), np.where(ok, row - q0, 0)
            sl = slice(r0, r0 + len(la))
            b = ba[rr, rc]
            bps[sl] = np.where(ok & (b != 32767), b, -1)
            hi[sl] = np.where(ok, da[0][rr, rc], 0)
            mo[sl] = np.where(ok, da[1][rr, rc], 0)
        return bps, hi, mo


def _work(args):
    cache_dir, out_dir, name, lat0, lon0, baked = args
    t0 = time.time()
    tabs = regime_tables(Path(cache_dir))
    s = _Sampler(Path(cache_dir))
    try:
        bps, hi, mo = s.sample_cell(lat0, lon0)
    finally:
        s.close()
    I0 = int(math.floor((90 - (lat0 + 1)) * SPD))
    J0 = int(math.floor((lon0 + 180) * SPD))
    arr = classify(bps, hi, mo, I0, J0, tabs)
    path = Path(out_dir) / f"{name}{EXT}"
    if not arr.any():
        if path.exists():
            path.unlink()
        return name, None, {}, time.time() - t0
    header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": SPD, "tileSize": TILE, "tilesPerSide": SPD // TILE,
              "nodata": 0, "classes": {str(k): v for k, v in CLASSES.items()}, "sources": SOURCES, "attribution": ATTRIBUTION,
              "fireVersion": VERSION, "method": f"seeded value noise, seed {SEED}, horizon {T_YEARS:g} years; see tools/baker/fire.py",
              "baked": baked}
    new = path.with_name(path.name + ".new")
    size = write_rwv(new, header, np.ascontiguousarray(arr), tile=TILE)
    _, back = read_rwv(new)
    if not np.array_equal(back, arr):
        raise SystemExit(f"{name}{EXT}: samples differ after re-read")
    new.replace(path)
    counts = np.bincount(arr.ravel(), minlength=6)
    return name, {"name": name, "bytes": size, "sha256": sha256_file(path)}, {int(k): int(counts[k]) for k in range(6)}, time.time() - t0


def bake_cells(folder: Path, cache_dir: Path, baked: str, only=None, workers: int = 8, log=print):
    cov = json.loads((folder / "coverage.json").read_text())
    names = [c["name"] for c in cov["cells"]]
    jobs = []
    for nm in names:
        if only is not None and nm not in only:
            continue
        lat0 = int(nm[1:3]) * (1 if nm[0] == "n" else -1)
        lon0 = int(nm[4:7]) * (-1 if nm[3] == "w" else 1)
        jobs.append((str(cache_dir), str(folder), nm, lat0, lon0, baked))
    entries, totals = [], np.zeros(6, dtype=np.int64)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for name, entry, counts, dt in ex.map(_work, jobs):
            if entry is None:
                log(f"  fire {name}: nothing")
                continue
            entries.append(entry)
            for k, v in counts.items():
                totals[k] += v
            tot = sum(counts.values())
            log(f"  fire {name}: " + ", ".join(f"{CLASSES.get(k, 'none')} {v / tot * 100:.1f}%" for k, v in counts.items() if v)
                + f" ({entry['bytes'] / 1e6:.2f} MB, {dt:.0f} s)")
    entries.sort(key=lambda e: e["name"])
    return {"cells": entries, "samplesPerDegree": SPD, "classes": {str(k): v for k, v in CLASSES.items()},
            "sources": SOURCES, "attribution": ATTRIBUTION, "fireVersion": VERSION}, totals


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--cache", type=Path, default=None, help="source cache (default: the baker's)")
    ap.add_argument("--only", nargs="*", help="only these cells (the others' .rwf files and entries are kept)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--prepare-only", action="store_true", help="only download and fold the disturbance files")
    args = ap.parse_args(argv)
    cache = args.cache or source_3dep.default_cache_dir()
    import region
    region.use_folder(args.cells)
    t0 = time.time()
    p = prepare(cache, log=lambda m: print(m, flush=True))
    print(f"disturbance raster: {p} ({time.time() - t0:.0f} s)", flush=True)
    if args.prepare_only:
        return
    baked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    only = set(args.only) if args.only is not None else None
    entry, totals = bake_cells(args.cells, cache, baked, only=only, workers=args.workers, log=lambda m: print(m, flush=True))
    cov_path = args.cells / "coverage.json"
    cov = json.loads(cov_path.read_text())
    if only is not None and cov.get("fire"):
        kept = [e for e in cov["fire"]["cells"] if e["name"] not in only]
        entry["cells"] = sorted(kept + entry["cells"], key=lambda e: e["name"])
    cov["fire"] = entry
    tmp = cov_path.with_name("coverage.json.new")
    tmp.write_text(json.dumps(cov, indent=2))
    tmp.replace(cov_path)
    tot = int(totals.sum())
    print("shares of the samples written: " + ", ".join(f"{CLASSES.get(k, 'none')} {totals[k] / tot * 100:.1f}%" for k in range(6)))
    print(f"fire: {len(entry['cells'])} cell(s) written to {args.cells} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
