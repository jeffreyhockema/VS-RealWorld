"""Sea floor: NOAA NCEI U.S. Coastal Relief Model (CRM), Volumes 8 (Northwest Pacific) and 7 (Central Pacific),
2025 updates, 1 arc-second, and the Southern California 1 arc-second model (the 1" Vol. 6 area, 2018).

Public domain (US Government work, NOAA National Centers for Environmental Information). Whole-coast netCDF files,
downloaded as plain files from NCEI's THREDDS file server: no query, nothing about any place is sent. Volume 8 covers
44 to 49 N (Oregon's coast north of about Florence, and Washington), Volume 7 the coast south of it (southern Oregon
and California). They are kept in the cache folder under `crm/` and merged once onto one 1" grid over the Oregon
coast's box (`CRM_BOX`: Oregon plus 15 km's latitudes, from 124.85 W to 121.75 W; Volume 8 wins where they overlap) as a
GeoTIFF beside them; the baker reads that. Downloaded files are untrusted data: they are only opened as rasters.

    crm_vol8_2025.nc   about 1.4 GB   (44-49 N, 127-121.75 W)
    crm_vol7_2025.nc   about 0.8 GB   (37-44 N, 127-120.75 W)
    crm_socal_1as_vers2.nc   about 2.2 GB   (31-37 N, 123-116 W; NCEI has no 2025 or CUDEM Vol. 6: its Vol. 6 is
                       3 arc-second, this is the 1 arc-second Southern California model, version 2, 2018; it ranks
                       after the 2025 volumes, which it only meets at 37 N)

The 2025 updates are built from NCEI's Continuously Updated DEMs (CUDEM, 1/9 and 1/3 arc-second topobathy) near the
shore, and coarser surveys further out, so they already have the bays, the surf zone and the shelf in one grid.
Heights are metres above EGM2008 (about mean sea level); the baker's elevations are NAVD88, so the offset between
them is measured on land in each bake (`navd88_offset`; +0.99 m around the test area).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import source_3dep

BASE = "https://www.ngdc.noaa.gov/thredds/fileServer/crm/cudem/"
BASE_OLD = "https://www.ngdc.noaa.gov/thredds/fileServer/crm/"
# in priority order. "extent" is (W, S, E, N), the outer pixel edges (from NCEI's THREDDS ISO metadata). "base": always
# part of a clip's identity (the Oregon and Washington clips were cut with these two), the others only when the box
# reaches them.
VOLUMES = [
    {"id": "crm8", "file": "crm_vol8_2025.nc", "base": True, "extent": (-127.0, 44.0, -121.75, 49.0),
     "label": "Vol. 8, Northwest Pacific (whole coast, about 1.4 GB)"},
    {"id": "crm7", "file": "crm_vol7_2025.nc", "base": True, "extent": (-127.0, 37.0, -120.75, 44.0),
     "label": "Vol. 7, Central Pacific (whole coast, about 0.8 GB)"},
    {"id": "crmsocal", "file": "crm_socal_1as_vers2.nc", "url": BASE_OLD, "var": None, "extent": (-123.0, 31.0, -116.0, 37.0),
     "label": "Southern California 1 arc-second, version 2 (whole coast, about 2.2 GB)"},
]
# (W, S, E, N): Oregon's latitudes (source_landfire.OREGON_BOX), from offshore to well inland of the coast. Whole
# arc-seconds, so the merged grid lines up with the CRM's own. Nothing smaller is ever requested or clipped.
CRM_BOX = (-124.85, 41.8, -121.75, 46.5)   # Oregon's; a bake uses crm_box()
SOURCE_NAME = ("NOAA NCEI U.S. Coastal Relief Model Vols. 8 and 7 (2025, 1 arc-second, EGM2008; public domain)")
SOURCE_NAME_SOCAL = ("NOAA NCEI U.S. Coastal Relief Model Vols. 8 and 7 (2025) and Southern California (v2, 2018), "
                     "1 arc-second, EGM2008; public domain")
SUBDIR = "crm"
import region  # noqa: E402


def crm_box() -> tuple[float, float, float, float]:
    """(W, S, E, N) of the merged model: the region's box, its east edge cut back to the farthest east any volume
    reaches at the box's latitudes (nothing is sea beyond it). Oregon keeps the box its clips were always cut to; the
    north, south and west edges are left as they are (the merge leaves what no volume covers empty)."""
    if region.tag() == "oregon":
        return CRM_BOX
    w, s, e, n = region.box()
    reach = [v["extent"][2] for v in VOLUMES
             if v["extent"][1] < n and v["extent"][3] > s and v["extent"][0] < e and v["extent"][2] > w]
    return (w, s, min(e, max(reach)) if reach else e, n)


def volumes_for(box) -> list[dict]:
    """The volumes a clip over `box` is made from: the two base volumes, and any other the box reaches."""
    w, s, e, n = box
    return [v for v in VOLUMES if v.get("base") or (v["extent"][1] < n and v["extent"][3] > s
                                                    and v["extent"][0] < e and v["extent"][2] > w)]


def source_name() -> str:
    """The credit line for the volumes the current region's clip is made from."""
    return SOURCE_NAME_SOCAL if any(v["id"] == "crmsocal" for v in volumes_for(crm_box())) else SOURCE_NAME


def _url(vol: dict) -> str:
    return vol.get("url", BASE) + vol["file"]


def _verify_nc(path: Path) -> None:
    import rasterio
    from rasterio.windows import Window
    with rasterio.open(_gdal_name(path)) as ds:
        if ds.count < 1 or ds.width < 3600 or ds.height < 3600:
            raise ValueError(f"unexpected raster shape {ds.width}x{ds.height}x{ds.count}")
        ds.read(1, window=Window(ds.width // 2, ds.height // 2, 16, 16))
        ds.read(1, window=Window(ds.width - 16, ds.height - 16, 16, 16))


def _gdal_name(path: Path) -> str:
    # the elevation variable of the netCDF ("z" in the 2025 files; the Southern California file is one plain band)
    var = next((v.get("var", "z") for v in VOLUMES if v["file"] == path.name), "z")
    return path.as_posix() if var is None else f'NETCDF:"{path.as_posix()}":{var}'


def clip_path(cache_dir: Path) -> Path:
    return Path(cache_dir) / SUBDIR / f"crm-{region.tag()}.tif"


def _stamp_path(cache_dir: Path) -> Path:
    return clip_path(cache_dir).with_suffix(".json")


def _size_by_range(url: str) -> int:
    """The file's length from a `Range: bytes=0-0` GET's Content-Range, or 0 if the server does not say."""
    import requests
    for _ in range(3):
        try:
            with requests.get(url, headers={**source_3dep.UA, "Range": "bytes=0-0"}, stream=True, timeout=60) as r:
                cr = r.headers.get("Content-Range", "")
                if r.status_code == 206 and "/" in cr and cr.rsplit("/", 1)[1].isdigit():
                    return int(cr.rsplit("/", 1)[1])
                return 0
        except requests.RequestException:
            continue
    return 0


def download(vol: dict, cache_dir: Path, log=print) -> Path:
    url = _url(vol)
    tile = source_3dep.head_item(url, vol["id"], cache_dir, SUBDIR, log=log)
    # NCEI's file server sends neither a length nor an ETag to HEAD: the file's date stands in for its version, and
    # the length comes from a one-byte ranged GET (Content-Range), so a download cut short is never taken as whole
    if not tile.get("etag"):
        tile["etag"] = tile.get("lastModified", "")
    if not tile.get("size"):
        tile["size"] = _size_by_range(url)
    log(f"  {vol['id']}: Coastal Relief Model {vol['label']}; nothing about any place is sent")
    return source_3dep.download(tile, Path(cache_dir), log=log, subdir=SUBDIR, verify=_verify_nc,
                                extra_space=800 << 20)


def prepare(cache_dir: Path, log=print) -> Path:
    """The merged CRM over CRM_BOX (downloading the volumes and merging them first if needed)."""
    clip = clip_path(cache_dir)
    sp = _stamp_path(cache_dir)
    def want_now():
        # the volumes' identity too: NCEI re-issues files, and a merge of the old ones must not stay in use
        vols = volumes_for(crm_box())
        return {"box": list(crm_box()), "volumes": [v["file"] for v in vols],
                "sources": [source_3dep.source_identity(cache_dir, SUBDIR, _url(v)) for v in vols]}
    want = want_now()
    if clip.exists() and sp.exists():
        try:
            have = json.loads(sp.read_text())
            if have == want:
                return clip
        except ValueError:
            pass
    ncs = [download(v, cache_dir, log=log) for v in volumes_for(crm_box())]
    _merge(ncs, clip, log=log)
    want = want_now()                            # downloading may have written new descriptions
    sp.write_text(json.dumps(want))
    return clip


def _grid(ds) -> tuple[float, float, float, float]:
    """(west, north, x step, y step) of a CRM volume's grid: the outer pixel edges. The file's own GeoTransform is not
    trusted: Volume 7's 2025 file carries Volume 8's (north edge 49 N where its rows start at 44 N), so the corner comes
    from the lat/lon variables' actual_range when they are there. Those are edges, not sample centres, because the
    files are pixel-registered (node_offset = 1; the lat variable runs 44.000139 ... 48.999861 for {44,49})."""
    t = ds.tags()
    try:
        lat = [float(v) for v in t["lat#actual_range"].strip("{}").split(",")]
        lon = [float(v) for v in t["lon#actual_range"].strip("{}").split(",")]
        return min(lon), max(lat), (max(lon) - min(lon)) / ds.width, (max(lat) - min(lat)) / ds.height
    except (KeyError, ValueError):
        tr = ds.transform
        return tr.c, tr.f, tr.a, -tr.e


def _merge(ncs: list[Path], out_path: Path, log=print) -> None:
    """The volumes on one 1" grid over CRM_BOX, the first volume with a value winning, written as a tiled GeoTIFF.
    The CRM's 2025 files are pixel-registered (node_offset = 1): pixel edges on whole arc-seconds, sample centres at
    half arc-seconds (lat 44.000139 ...), and the lat/lon actual_range values are the outer edges ({44,49}), which
    `_grid` takes as the corner. This grid's pixel edges are on whole arc-seconds too (from_origin on CRM_BOX), so
    each sample is copied, not resampled, with no half-pixel shift (checked on the cached Vol. 7 and Vol. 8 files).
    The Southern California file is the exception: its samples sit on whole arc-seconds, so its pixel edges are half an
    arc-second off this grid; it is copied to the nearest pixel (up to 15 m of shift) rather than resampled."""
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.windows import Window

    w, s, e, n = crm_box()
    res = 1 / 3600
    width, height = round((e - w) / res), round((n - s) / res)
    profile = {"driver": "GTiff", "width": width, "height": height, "count": 1, "dtype": "float32",
               "crs": "EPSG:4326", "transform": from_origin(w, n, res, res), "nodata": np.nan, "compress": "deflate",
               "predictor": 3, "tiled": True, "blockxsize": 512, "blockysize": 512, "BIGTIFF": "IF_SAFER"}
    log(f"  crm: merging {len(ncs)} volume(s) onto {width} x {height} samples (the region's box)")
    tmp = out_path.with_suffix(".tmp.tif")
    srcs = []
    for p in ncs:
        ds = rasterio.open(_gdal_name(p))
        gw, gn, gx, gy = _grid(ds)
        if abs(gx - res) > 1e-9 or abs(gy - res) > 1e-9:
            raise ValueError(f"{p.name}: grid step {gx}, {gy} is not 1 arc-second")
        # the out grid's (0, 0) sample in this volume's rows and columns
        srcs.append((ds, round((gn - n) / res), round((w - gw) / res), ds.nodata))
    try:
        with rasterio.open(tmp, "w", **profile) as out:
            step = 1800
            for r0 in range(0, height, step):
                h = min(step, height - r0)
                blk = np.full((h, width), np.nan, dtype=np.float32)
                for ds, ro, co, nod in srcs:
                    sr0, sr1 = max(r0 + ro, 0), min(r0 + h + ro, ds.height)
                    sc0, sc1 = max(co, 0), min(width + co, ds.width)
                    if sr0 >= sr1 or sc0 >= sc1:
                        continue
                    part = ds.read(1, window=Window(sc0, sr0, sc1 - sc0, sr1 - sr0), out_dtype="float32")
                    if nod is not None:
                        part[part == nod] = np.nan
                    part[(part < -12000) | (part > 9000)] = np.nan
                    sub = blk[sr0 - ro - r0:sr1 - ro - r0, sc0 - co:sc1 - co]
                    fill = np.isnan(sub)
                    sub[fill] = part[fill]
                out.write(blk, 1, window=Window(0, r0, width, h))
    finally:
        for ds, *_ in srcs:
            ds.close()
    tmp.replace(out_path)
    log(f"  crm: wrote {out_path.name}: {out_path.stat().st_size / 1e6:.0f} MB")


def sample(clip: Path, lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
    """The CRM (EGM2008 m) at every (lat, lon) of a regular grid given by its row latitudes and column longitudes,
    bilinear between the CRM's 1" samples. NaN outside the clip or where it has no value."""
    import rasterio
    from rasterio.windows import Window

    with rasterio.open(clip) as ds:
        t = ds.transform
        # fractional source column / row of every target sample centre (source values are at pixel centres)
        cf = (lons - t.c) / t.a - 0.5
        rf = (lats - t.f) / t.e - 0.5
        c0 = int(max(0, np.floor(cf.min()) - 1)); c1 = int(min(ds.width, np.ceil(cf.max()) + 2))
        r0 = int(max(0, np.floor(rf.min()) - 1)); r1 = int(min(ds.height, np.ceil(rf.max()) + 2))
        if c0 >= c1 or r0 >= r1:
            return np.full((len(lats), len(lons)), np.nan, dtype=np.float32)
        src = ds.read(1, window=Window(c0, r0, c1 - c0, r1 - r0), out_dtype="float32")
    cf = cf - c0
    rf = rf - r0
    ci = np.clip(np.floor(cf).astype(np.int64), 0, src.shape[1] - 2)
    ri = np.clip(np.floor(rf).astype(np.int64), 0, src.shape[0] - 2)
    fx = np.clip(cf - ci, 0, 1).astype(np.float32)
    fy = np.clip(rf - ri, 0, 1).astype(np.float32)
    out = np.empty((len(lats), len(lons)), dtype=np.float32)
    step = 1024
    for a in range(0, len(lats), step):
        b = min(len(lats), a + step)
        r = ri[a:b, None]
        y = fy[a:b, None]
        v00 = src[r, ci[None, :]]
        v01 = src[r, ci[None, :] + 1]
        v10 = src[r + 1, ci[None, :]]
        v11 = src[r + 1, ci[None, :] + 1]
        top = v00 + (v01 - v00) * fx[None, :]
        bot = v10 + (v11 - v10) * fx[None, :]
        out[a:b] = top + (bot - top) * y
    out[:, (cf < -0.5) | (cf > src.shape[1] - 0.5)] = np.nan
    out[(rf < -0.5) | (rf > src.shape[0] - 0.5), :] = np.nan
    return out


DEFAULT_OFFSET = 0.0   # replaced by the measured value below when a bake has too little land to measure it


def sample_into(clip: Path, lats: np.ndarray, lons: np.ndarray, out: np.ndarray, band: int = 4096) -> None:
    """out[:] = sample(clip, lats, lons), computed in bands of `band` rows (out may be a memmap), the same values."""
    for r0 in range(0, len(lats), band):
        r1 = min(len(lats), r0 + band)
        out[r0:r1] = sample(clip, lats[r0:r1], lons)


def navd88_offset(dem: np.ndarray, crm: np.ndarray, step: int = 4, band: int = 8192) -> tuple[float, int]:
    """NAVD88 minus EGM2008 (m) over the bake: the median of 3DEP (NAVD88) minus the CRM on low, open land
    (3DEP 2 to 60 m) where the two agree within 5 m (the CRM's land is the same lidar, resampled), every `step`th
    sample. Returns (offset, samples used); with fewer than 2,000 samples, (DEFAULT_OFFSET, n). Reads in bands of
    rows (a multiple of `step`), so the arrays may be memmaps; the median is exact."""
    band = max(step, band - band % step)
    parts = []
    for r0 in range(0, dem.shape[0], band):
        d = dem[r0:r0 + band:step, ::step]
        c = crm[r0:r0 + band:step, ::step]
        ok = np.isfinite(d) & np.isfinite(c) & (d > 2) & (d < 60)
        diff = (d[ok] - c[ok])               # float32, as the float64 values below are exactly these
        parts.append(diff[np.abs(diff) < 5])
    diff = np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)
    n = int(len(diff))
    if n < 2000:
        return DEFAULT_OFFSET, n
    k = n // 2
    if n % 2:
        return float(np.partition(diff, k)[k]), n
    p = np.partition(diff, [k - 1, k])
    return float((p[k - 1].astype(np.float64) + p[k].astype(np.float64)) / 2), n


if __name__ == "__main__":
    import argparse
    import sys

    ap = argparse.ArgumentParser(description="download and clip the Coastal Relief Model (Vol. 8)")
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--show", nargs=2, type=float, metavar=("LAT", "LON"), action="append", default=[])
    a = ap.parse_args()
    cache = a.cache or source_3dep.default_cache_dir()
    clip = prepare(cache)
    print(clip)
    for lat, lon in a.show:
        print(lat, lon, float(sample(clip, np.array([lat]), np.array([lon]))[0, 0]))
    sys.exit(0)
