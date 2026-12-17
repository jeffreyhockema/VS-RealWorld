"""PRISM 30-year climate normals (1991-2020): download whole-CONUS grids, clip them to Oregon, read them.

PRISM Group, Oregon State University, https://prism.oregonstate.edu. The terms of use (prism.oregonstate.edu/terms)
let the data be freely reproduced and distributed; any description of its use must state, clearly and prominently, the
group's name, its URL and the date the data was accessed (CITATION below, with the access date that bake.py records).

Only whole-CONUS normals files are ever requested, from the group's public file server
(https://data.prism.oregonstate.edu/normals/us/...): nothing about any location is sent. Each zip holds one grid
(a Cloud Optimized GeoTIFF, NAD83 geographic). It is clipped once to the State of Oregon's bounding box into a small
float32 GeoTIFF beside it in the cache folder (`prism/`), and the zip is then deleted. The baker reads the clips.
Downloaded files are untrusted data: they are only opened as rasters.

    800 m (30"): annual mean temperature and annual precipitation      about 36 + 60 MB of zips
    4 km (2.5'): the 12 monthly mean, minimum and maximum temperatures and precipitations
                                                                        about 2.4-3.0 MB each, 48 zips

The 800 m grids give the annual values; the 4 km monthly ones give the shape of the year (the coldest and warmest
months, the course of the year between them, the summer's share of the rain and the day-night range), which varies
smoothly enough for 4 km.
"""
from __future__ import annotations

import zipfile
import json
from pathlib import Path

import numpy as np

import source_3dep
import region

BASE = "https://data.prism.oregonstate.edu/normals/us/"
SOURCE_NAME = "PRISM Group, Oregon State University, https://prism.oregonstate.edu"
DATASET = "PRISM 1991-2020 30-year normals (800 m annual, 4 km monthly)"
# The terms ask for the name, the URL and the date of access; bake.py adds the date.
CITATION = "PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed {date}"
MONTHS = [f"{m:02d}" for m in range(1, 13)]


def _url(var: str, res: str, period: str) -> str:
    code = {"800m": "30s", "4km": "25m"}[res]
    return f"{BASE}{res}/{var}/monthly/prism_{var}_us_{code}_2020{period}_avg_30y.zip"


def grids() -> list[tuple[str, str, str]]:
    """(variable, resolution, period) of every grid the climate step reads; period '' is the annual normal."""
    out = [("tmean", "800m", ""), ("ppt", "800m", "")]
    for var in ("tmean", "ppt", "tmin", "tmax"):
        out += [(var, "4km", m) for m in MONTHS]
    return out


def cache_subdir(cache_dir: Path) -> Path:
    d = Path(cache_dir) / "prism"
    d.mkdir(parents=True, exist_ok=True)
    return d


def clip_path(cache_dir: Path, var: str, res: str, period: str) -> Path:
    return cache_subdir(cache_dir) / f"{var}-{res}-{period or 'annual'}-{region.tag()}.tif"


def _verify_zip(path: Path) -> None:
    with zipfile.ZipFile(path) as z:
        if not any(n.lower().endswith(".tif") for n in z.namelist()):
            raise ValueError("no .tif in the zip")


def _download(var: str, res: str, period: str, cache_dir: Path, log=print) -> Path:
    url = _url(var, res, period)
    # head_item retries and, if the server is down but the zip is cached with its description, works offline
    tile = source_3dep.head_item(url, Path(url).stem, cache_dir, "prism", log=log)
    return source_3dep.download(tile, cache_dir, log=log, subdir="prism", verify=_verify_zip)


def _clip(zip_path: Path, out_path: Path, log=print) -> None:
    """The zip's CONUS grid clipped to the Oregon box (in its own CRS, which is geographic), as float32 with NaN for
    no data, LZW-compressed."""
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    with zipfile.ZipFile(zip_path) as z:
        tifs = [n for n in z.namelist() if n.lower().endswith(".tif")]
        tif = max(tifs, key=lambda n: z.getinfo(n).file_size)
    src = f"/vsizip/{zip_path.as_posix()}/{tif}"
    with rasterio.open(src) as ds:
        b = transform_bounds("EPSG:4326", ds.crs, *region.box(), densify_pts=21)
        win = from_bounds(*b, transform=ds.transform).round_offsets().round_lengths()
        a = ds.read(1, window=win, boundless=True, fill_value=ds.nodata if ds.nodata is not None else -9999).astype(np.float32)
        if ds.nodata is not None:
            a[a == np.float32(ds.nodata)] = np.nan
        a[a <= -9000] = np.nan
        profile = dict(driver="GTiff", width=win.width, height=win.height, count=1, dtype="float32", crs=ds.crs,
                       transform=ds.window_transform(win), nodata=float("nan"), compress="lzw")
    tmp = out_path.with_suffix(".tmp.tif")
    with rasterio.open(tmp, "w", **profile) as out:
        out.write(a, 1)
    tmp.replace(out_path)
    log(f"  {out_path.name}: {win.width} x {win.height} samples from {tif}")


def prepare(cache_dir: Path, log=print) -> dict[tuple[str, str, str], Path]:
    """Make sure every Oregon clip exists, downloading and clipping the zips that are missing, then deleting them.
    Returns {(var, res, period): clip path}."""
    out = {}
    stamp = cache_subdir(cache_dir) / ("box.json" if region.tag() == "oregon" else f"box-{region.tag()}.json")
    want = {"box": list(region.box())}
    try:
        have = json.loads(stamp.read_text()) if stamp.exists() else None
    except ValueError:
        have = None
    if have != want:
        # clips cut with another box (or before the box was recorded) are cut again
        for key in grids():
            clip_path(cache_dir, *key).unlink(missing_ok=True)
        stamp.write_text(json.dumps(want))
    for key in grids():
        clip = clip_path(cache_dir, *key)
        if not clip.exists():
            zp = _download(*key, cache_dir, log=log)
            _clip(zp, clip, log=log)
            zp.unlink()
            _note_access(cache_dir)
        out[key] = clip
    return out


def _note_access(cache_dir: Path) -> None:
    import datetime as dt
    import json
    p = cache_subdir(cache_dir) / "accessed.json"
    p.write_text(json.dumps({"date": dt.date.today().isoformat()}))


def accessed_date(cache_dir: Path) -> str:
    """The date the cached grids were downloaded (ISO), for the citation: accessed.json, else the clips' oldest date."""
    import datetime as dt
    import json
    p = cache_subdir(cache_dir) / "accessed.json"
    if p.exists():
        return json.loads(p.read_text())["date"]
    clips = [clip_path(cache_dir, *k) for k in grids()]
    times = [c.stat().st_mtime for c in clips if c.exists()]
    return dt.date.fromtimestamp(min(times)).isoformat() if times else dt.date.today().isoformat()


def citation(cache_dir: Path) -> str:
    import datetime as dt
    d = dt.date.fromisoformat(accessed_date(cache_dir))
    return CITATION.format(date=f"{d.day} {d.strftime('%b')} {d.year}")


class Grid:
    """One clipped grid, sampled bilinearly at any latitudes and longitudes (NaN where a neighbour has no data)."""

    def __init__(self, path: Path):
        import rasterio
        with rasterio.open(path) as ds:
            self.a = ds.read(1).astype(np.float64)
            t = ds.transform
        self.x0, self.dx, self.y0, self.dy = t.c, t.a, t.f, t.e   # pixel edges: x0 west, y0 north; dy < 0

    def sample(self, lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
        fx = (lons - self.x0) / self.dx - 0.5
        fy = (lats - self.y0) / self.dy - 0.5
        h, w = self.a.shape
        x0 = np.clip(np.floor(fx).astype(int), 0, w - 2)
        y0 = np.clip(np.floor(fy).astype(int), 0, h - 2)
        tx = np.clip(fx - x0, 0, 1)
        ty = np.clip(fy - y0, 0, 1)
        a = self.a
        v00, v01 = a[y0, x0], a[y0, x0 + 1]
        v10, v11 = a[y0 + 1, x0], a[y0 + 1, x0 + 1]
        # where a neighbour has no data, take the mean of those that have (keeps values right up to the coast)
        vs = np.stack([v00, v01, v10, v11])
        ws = np.stack([(1 - tx) * (1 - ty), tx * (1 - ty), (1 - tx) * ty, tx * ty])
        ok = ~np.isnan(vs)
        wsum = (ws * ok).sum(axis=0)
        val = (np.where(ok, vs, 0) * ws).sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(wsum > 1e-9, val / np.maximum(wsum, 1e-12), np.nan)
