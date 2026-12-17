"""ESA WorldCover 2021 (v200): a 10 m land-cover map from Sentinel-1 and Sentinel-2, for the coastal surface step
(surface.py: open sand and bare rock on the coast).

Data: https://esa-worldcover.org, served as fixed 3 x 3 degree GeoTIFF tiles from the project's public S3 bucket
(https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N42W126_Map.tif, about
20 MB each). Whole tiles are downloaded once into the cache; nothing asks the server about a place. Licence: CC BY 4.0,
which asks for the attribution in ATTRIBUTION wherever the derived data goes (docs/DATA-LICENSES.md).

Classes: 10 tree cover, 20 shrubland, 30 grassland, 40 cropland, 50 built-up, 60 bare / sparse vegetation, 70 snow and
ice, 80 permanent water, 90 herbaceous wetland, 95 mangroves, 100 moss and lichen; 0 no data.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

import source_3dep

BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
SUBDIR = "worldcover"
SOURCE_NAME = "ESA WorldCover 10 m 2021 v200 (CC BY 4.0)"
ATTRIBUTION = ("© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by "
               "ESA WorldCover consortium. CC BY 4.0, https://esa-worldcover.org")
TREE, SHRUB, GRASS, CROP, BUILT, BARE, SNOW, WATER, WETLAND = 10, 20, 30, 40, 50, 60, 70, 80, 90


def tile_name(lat: float, lon: float) -> str:
    """The 3 x 3 degree tile holding a point, named by its south-west corner (N42W126 holds 42..45 N, 126..123 W)."""
    la = math.floor(lat / 3) * 3
    lo = math.floor(lon / 3) * 3
    return f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"


def tiles_for_box(south: float, west: float, north: float, east: float) -> list[str]:
    out = []
    la = math.floor(south / 3) * 3
    while la < north:
        lo = math.floor(west / 3) * 3
        while lo < east:
            out.append(tile_name(la + 1e-9, lo + 1e-9))
            lo += 3
        la += 3
    return out


def get_tile(name: str, cache_dir: Path, log=print) -> Path | None:
    """The cached tile, downloaded if needed; None where WorldCover has no tile (open sea)."""
    url = f"{BASE}ESA_WorldCover_10m_2021_v200_{name}_Map.tif"
    try:
        item = source_3dep.head_item(url, f"WorldCover {name}", cache_dir, SUBDIR, log=log)
    except Exception as e:  # noqa: BLE001
        if "not found" in str(e):
            return None
        raise
    return source_3dep.download(item, cache_dir, log=log, subdir=SUBDIR)


class Sampler:
    """WorldCover classes at the sample centres of a lat/lon grid (nearest pixel), from the cached tiles; a tile is
    downloaded the first time a grid reaches it."""

    def __init__(self, cache_dir: Path, log=print):
        self.cache_dir, self.log = cache_dir, log
        self.ds = {}

    def close(self):
        for d in self.ds.values():
            if d is not None:
                d.close()
        self.ds.clear()

    def _open(self, name):
        if name not in self.ds:
            import rasterio
            p = get_tile(name, self.cache_dir, log=self.log)
            self.ds[name] = rasterio.open(p) if p is not None else None
        return self.ds[name]

    def sample(self, lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
        """Classes (uint8, 0 = no data) on the grid lats (rows, north first) x lons (columns)."""
        from rasterio.windows import Window
        out = np.zeros((len(lats), len(lons)), dtype=np.uint8)
        for name in tiles_for_box(float(lats.min()), float(lons.min()), float(lats.max()), float(lons.max())):
            d = self._open(name)
            if d is None:
                continue
            t = d.transform
            b = d.bounds
            ri = np.nonzero((lats >= b.bottom) & (lats < b.top))[0]
            ci = np.nonzero((lons >= b.left) & (lons < b.right))[0]
            if not len(ri) or not len(ci):
                continue
            rows = np.floor((lats[ri] - t.f) / t.e).astype(np.int64)
            cols = np.floor((lons[ci] - t.c) / t.a).astype(np.int64)
            r0, c0 = int(rows.min()), int(cols.min())
            a = d.read(1, window=Window(c0, r0, int(cols.max()) - c0 + 1, int(rows.max()) - r0 + 1))
            out[np.ix_(ri, ci)] = a[np.ix_(rows - r0, cols - c0)]
        return out
