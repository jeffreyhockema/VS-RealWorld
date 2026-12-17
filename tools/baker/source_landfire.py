"""LANDFIRE Existing Vegetation Type (EVT) and Biophysical Settings (BpS): download, clip, attribute tables.

Public domain (USGS / USFS LANDFIRE, https://landfire.gov). Whole-CONUS full-extent downloads from
landfire.gov/data-downloads (no account, nothing about any location is sent), kept in the cache folder under
`landfire/`, then clipped once to the State of Oregon's bounding box into small GeoTIFFs beside them. The baker reads
the clips. Downloaded files are untrusted data: they are only opened as rasters and tables.

    LF2025_EVT_CONUS.zip   about 3.9 GB   (existing vegetation as of 2025, LANDFIRE 2.5.0)
    LF2020_BPS_CONUS.zip   about 2.0 GB   (biophysical settings, LF 2020 / 2.2.0; the newest BpS for the lower 48)
    LF2025_EVH_CONUS.zip   about 5.9 GB   (existing vegetation height, 2.5.0; marks tall mapped forest)

Both are in EPSG:5070 (NAD83 / CONUS Albers) at 30 m; the clip keeps that grid. The attribute tables
(VALUE -> EVT_NAME, EVT_PHYS, EVT_GP_N, ...; VALUE -> BPS_NAME, GROUPVEG, ...) come from the zips' .csv or .dbf.
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

import requests

import source_3dep

BASE = "https://landfire.gov/data-downloads/"
PRODUCTS = {
    "evt": {"url": BASE + "CONUS_LF2025/LF2025_EVT_CONUS.zip", "label": "LF2025 EVT (LANDFIRE 2.5.0)"},
    "bps": {"url": BASE + "CONUS_LF2020/LF2020_BPS_CONUS.zip", "label": "LF2020 BpS (LANDFIRE 2.2.0)"},
    # existing vegetation height: marks tall (old) forest; used only to choose the "old" class variants
    "evh": {"url": BASE + "CONUS_LF2025/LF2025_EVH_CONUS.zip", "label": "LF2025 EVH (LANDFIRE 2.5.0)"},
}
# What the baker always needs; EVH is fetched only when the stand-structure step asks for it (a 5.9 GB zip).
BASE_KEYS = ("evt", "bps")
# The clips are cut to the bake region's box (region.py: Oregon's is (-124.85, 41.8, -116.2, 46.5)) and named by its tag.
# Nothing smaller than a whole CONUS zip is ever requested.
import region  # noqa: E402
OREGON_BOX = region.OREGON_BOX
SOURCE_NAME = "LANDFIRE (USGS / USFS, public domain)"
# 2: a box reaching past the CONUS raster's edge is filled with nodata there (version 1 shifted the clip: California's).
CLIP_VERSION = 2


def cache_subdir(cache_dir: Path) -> Path:
    d = Path(cache_dir) / "landfire"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _verify_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as z:
        if not any(n.lower().endswith(".tif") for n in z.namelist()):
            raise ValueError("no .tif in the zip")


def download(key: str, cache_dir: Path, log=print) -> Path:
    """Download (or reuse) one full-extent zip; resumes partial downloads. Room for the zip and for the Oregon clip
    (a few hundred MB) is checked first, so a full disk stops the bake before hours of download."""
    url = PRODUCTS[key]["url"]
    tile = source_3dep.head_item(url, key, cache_dir, "landfire", log=log, allow_redirects=False)
    log(f"  {key}: {PRODUCTS[key]['label']}, {tile['size'] / 1e9:.1f} GB zip (whole CONUS; nothing about any place is sent)")
    return source_3dep.download(tile, cache_dir, log=log, subdir="landfire", verify=_verify_zip,
                                extra_space=600 << 20)


def clip_path(cache_dir: Path, key: str) -> Path:
    return cache_subdir(cache_dir) / f"{key}-{region.tag()}.tif"


def _clip_stamp_path(cache_dir: Path, key: str) -> Path:
    return cache_subdir(cache_dir) / f"{key}-{region.tag()}.json"


def clip_is_current(cache_dir: Path, key: str) -> bool:
    """True if the cached clip exists and was cut with the current OREGON_BOX. A clip with no stamp (made before
    stamps existed) is accepted, and stamped, because the box has not changed since."""
    clip = clip_path(cache_dir, key)
    if not clip.exists():
        return False
    sp = _clip_stamp_path(cache_dir, key)
    ident = source_3dep.source_identity(cache_dir, "landfire", PRODUCTS[key]["url"])
    if not sp.exists():
        sp.write_text(json.dumps({"box": region.box(), "source": ident}))
        return True
    try:
        have = json.loads(sp.read_text())
        if tuple(have.get("box", ())) != tuple(region.box()):
            return False
        if have.get("clip", 1) < CLIP_VERSION and _window_leaves_source(cache_dir, key):
            # cut before CLIP_VERSION 2 from a box reaching past the CONUS raster's edge: those clips were shifted
            return False
        # a stamp from before the source was recorded is accepted and completed; a recorded one must match
        if "source" not in have:
            sp.write_text(json.dumps({"box": region.box(), "source": ident, "clip": CLIP_VERSION}))
            return True
        if have["source"] != ident:
            return False
        if have.get("clip", 1) < CLIP_VERSION:
            sp.write_text(json.dumps({"box": region.box(), "source": ident, "clip": CLIP_VERSION}))
        return True
    except ValueError:
        return False


def _source_tif(zip_path: Path) -> str:
    """The /vsizip/ path of the zip's main raster (the biggest .tif: a zip may also hold small overview or mask files)."""
    with zipfile.ZipFile(zip_path) as z:
        tif = max((n for n in z.namelist() if n.lower().endswith(".tif")), key=lambda n: z.getinfo(n).file_size)
    return f"/vsizip/{zip_path.as_posix()}/{tif}"


def _clip_window(ds):
    """The region box's window in the CONUS raster (its own CRS). It may reach past the raster's edges (California's
    box runs west of the CONUS grid's left edge in Albers)."""
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds
    b = transform_bounds("EPSG:4326", ds.crs, *region.box(), densify_pts=21)
    return from_bounds(*b, transform=ds.transform).round_offsets().round_lengths()


def _window_leaves_source(cache_dir: Path, key: str) -> bool:
    """True if the region box's window reaches past the CONUS raster (or the zip is not there to tell)."""
    import rasterio
    zp = cache_subdir(cache_dir) / Path(PRODUCTS[key]["url"]).name
    if not zp.exists():
        return True
    with rasterio.open(_source_tif(zp)) as ds:
        w = _clip_window(ds)
        return w.col_off < 0 or w.row_off < 0 or w.col_off + w.width > ds.width or w.row_off + w.height > ds.height


def clip_oregon(zip_path: Path, out_path: Path, log=print) -> None:
    """Clip the zip's CONUS GeoTIFF to the region's box (in its own CRS), written LZW-compressed. The zip's raster is read
    in place through GDAL's /vsizip/, window by window. Where the box reaches past the CONUS raster (the Pacific west of
    California, for one) the clip is nodata: a window read is cropped to the raster, so each strip reads only the part
    inside it and puts it at its own place (before CLIP_VERSION 2 a box past the left edge shifted the whole clip)."""
    import numpy as np
    import rasterio
    from rasterio.windows import Window

    src = _source_tif(zip_path)
    with rasterio.open(src) as ds:
        win = _clip_window(ds)
        profile = ds.profile.copy()
        profile.update(driver="GTiff", width=win.width, height=win.height,
                       transform=ds.window_transform(win), compress="lzw", tiled=True,
                       blockxsize=512, blockysize=512, BIGTIFF="IF_SAFER")
        profile.pop("photometric", None)
        nod = ds.nodata if ds.nodata is not None else 0
        log(f"  clipping {src.rsplit('/', 1)[-1]} to {win.width} x {win.height} samples (dtype {ds.dtypes[0]}, nodata {ds.nodata})")
        # the part of the window inside the raster, in window columns
        c0 = max(0, -win.col_off)
        c1 = min(win.width, ds.width - win.col_off)
        tmp = out_path.with_suffix(".tmp.tif")
        with rasterio.open(tmp, "w", **profile) as out:
            step = 2048
            for r0 in range(0, win.height, step):
                h = min(step, win.height - r0)
                strip = np.full((h, win.width), nod, dtype=ds.dtypes[0])
                sr0 = win.row_off + r0                       # source rows of this strip
                a0, a1 = max(0, -sr0), min(h, ds.height - sr0)
                if c1 > c0 and a1 > a0:
                    strip[a0:a1, c0:c1] = ds.read(1, window=Window(win.col_off + c0, sr0 + a0, c1 - c0, a1 - a0))
                out.write(strip, 1, window=Window(0, r0, win.width, h))
    tmp.replace(out_path)
    key = out_path.name.split("-")[0]
    ident = source_3dep.source_identity(out_path.parent.parent, "landfire", PRODUCTS[key]["url"])
    _clip_stamp_path(out_path.parent.parent, key).write_text(json.dumps({"box": region.box(), "source": ident, "clip": CLIP_VERSION}))
    log(f"  wrote {out_path.name}: {out_path.stat().st_size / 1e6:.0f} MB")


def read_table(zip_path: Path) -> list[dict]:
    """The attribute table inside a zip: a .csv, else the raster's .vat.dbf. Rows are dicts with upper-case keys."""
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        csvs = [n for n in names if n.lower().endswith(".csv")]
        if csvs:
            n = max(csvs, key=lambda n: z.getinfo(n).file_size)
            text = z.read(n).decode("utf-8-sig", errors="replace")
            return [{k.strip().upper(): (v or "").strip() for k, v in row.items()}
                    for row in csv.DictReader(io.StringIO(text))]
        dbfs = [n for n in names if n.lower().endswith(".dbf")]
        if not dbfs:
            raise ValueError(f"{zip_path.name}: no attribute table found in {names}")
        import pyogrio
        n = max(dbfs, key=lambda n: z.getinfo(n).file_size)
        df = pyogrio.read_dataframe(f"/vsizip/{zip_path.as_posix()}/{n}")
        return [{str(k).upper(): ("" if v is None else str(v)) for k, v in row.items()}
                for row in df.to_dict("records")]


def cached_table(cache_dir: Path, key: str, zip_path: Path | None = None) -> list[dict]:
    """The attribute table, kept as json next to the clip so the zips need not be opened again."""
    p = cache_subdir(cache_dir) / f"{key}-table.json"
    if p.exists():
        return json.loads(p.read_text())
    rows = read_table(zip_path)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows))
    tmp.replace(p)
    return rows


def prepare(cache_dir: Path, log=print, keys=BASE_KEYS) -> dict[str, Path]:
    """Make sure the Oregon clips and tables exist (downloading the zips if not). Returns {key: clip path}."""
    out = {}
    for key in keys:
        clip = clip_path(cache_dir, key)
        tab = cache_subdir(cache_dir) / f"{key}-table.json"
        current = clip_is_current(cache_dir, key)
        if current and tab.exists():
            out[key] = clip
            continue
        if clip.exists() and not current:
            log(f"  {key}: the cached clip was cut for another area; clipping again")
            clip.unlink()
        zp = download(key, cache_dir, log=log)
        if not tab.exists():
            cached_table(cache_dir, key, zp)
            log(f"  {key}: attribute table kept")
        if not clip.exists():
            clip_oregon(zp, clip, log=log)
        out[key] = clip
    return out
