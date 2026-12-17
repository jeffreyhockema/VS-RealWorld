"""Coverage shapes: which part of the world a bake covers.

A coverage answers three questions on the global 1/3" grid:
  * its lat/lon bounding box (to pick source tiles and 1-degree cells),
  * for a block of samples, the signed distance (m) to its edge: positive
    inside, negative outside (used for the nodata mask and the edge ramp),
  * a short description for coverage.json.

Two shapes exist: a circle, and a polygon (a US state plus a buffer, bake.py
--state), whose edge distance comes from the rasterised polygon and a distance
transform over a block of samples padded by more than the distance needed.
"""
from __future__ import annotations

import math

import numpy as np

EARTH_RADIUS_M = 6_371_008.8  # mean Earth radius (IUGG)


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres (numpy-broadcastable, degrees in)."""
    p1 = np.radians(lat1)
    p2 = np.radians(lat2)
    dp = p2 - p1
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


class Coverage:
    description: str

    def bounds(self) -> tuple[float, float, float, float]:
        """(south, west, north, east) in degrees."""
        raise NotImplementedError

    def edge_distance(self, lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
        """Signed distance in metres to the coverage edge for a grid given by a
        1-D array of row latitudes and a 1-D array of column longitudes.
        Returns float32 array (len(lats), len(lons)); > 0 inside."""
        raise NotImplementedError

    def edge_distance_block(self, I0: int, J0: int, H: int, W: int, need_m: float) -> np.ndarray:
        """edge_distance for the block of global grid rows I0..I0+H-1 and columns J0..J0+W-1. Distances are exact up
        to at least `need_m` from the edge; further ones may be clipped to a smaller magnitude (same sign)."""
        from grid import col_lon, row_lat
        return self.edge_distance(row_lat(np.arange(I0, I0 + H, dtype=np.float64)),
                                  col_lon(np.arange(J0, J0 + W, dtype=np.float64)))

    def touches_box(self, south, west, north, east, pad_m: float = 0.0) -> bool:
        """Whether the coverage, grown by pad_m, meets the box (used to skip source tiles)."""
        return True

    def point_distance(self, lat: float, lon: float) -> float:
        """Signed distance (m) from one point to the edge; > 0 inside."""
        return float(self.edge_distance(np.array([lat]), np.array([lon]))[0, 0])


class CircleCoverage(Coverage):
    def __init__(self, lat: float, lon: float, radius_m: float):
        self.lat = float(lat)
        self.lon = float(lon)
        self.radius_m = float(radius_m)
        self.description = (
            f"Circle: {self.radius_m / 1000:g} km around {self.lat:.5f}, {self.lon:.5f}"
        )

    def bounds(self):
        dlat = math.degrees(self.radius_m / EARTH_RADIUS_M)
        # Widest longitude extent of a small circle (exact for a sphere).
        s = math.sin(self.radius_m / EARTH_RADIUS_M) / math.cos(math.radians(self.lat))
        dlon = 180.0 if s >= 1 else math.degrees(math.asin(s))
        return (self.lat - dlat, self.lon - dlon, self.lat + dlat, self.lon + dlon)

    def edge_distance(self, lats, lons):
        out = np.empty((len(lats), len(lons)), dtype=np.float32)
        lons = np.asarray(lons, dtype=np.float64)
        for r, la in enumerate(lats):
            out[r] = self.radius_m - haversine_m(self.lat, self.lon, la, lons)
        return out


class PolygonCoverage(Coverage):
    """A lon/lat polygon (for example a US state) grown by a buffer in metres. Distances are measured in an Albers
    equal-area projection of the lower 48 (EPSG:5070) for the buffer, and on the sample grid (north-south spacing
    exact, east-west at the block's mid latitude) for the edge distance."""

    def __init__(self, geom, buffer_m: float, name: str, foreign=None, us_land=None, foreign_keep_m: float = 2500.0):
        """`foreign` (lon/lat land of Canada and Mexico) and `us_land` (the US states' outlines): the buffer stops in
        foreign land `foreign_keep_m` past the US border, enough for the edge ramp to slope down there and not on US
        land (docs/PLAN.md: the international border is a coverage edge; accuracy across it does not matter)."""
        import shapely
        from pyproj import Transformer
        self.name = name
        self.buffer_m = float(buffer_m)
        fwd = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
        inv = Transformer.from_crs("EPSG:5070", "EPSG:4326", always_xy=True)
        to_m = lambda gg: shapely.transform(gg, lambda xy: np.column_stack(fwd.transform(xy[:, 0], xy[:, 1])))
        g = to_m(geom)
        g = g.buffer(self.buffer_m, quad_segs=16)
        self.foreign_cut = False
        if foreign is not None and us_land is not None:
            w, s, e, n = shapely.transform(g, lambda xy: np.column_stack(inv.transform(xy[:, 0], xy[:, 1]))).bounds
            win = shapely.box(w - 0.5, s - 0.5, e + 0.5, n + 0.5)
            f = shapely.intersection(foreign, win)
            if not f.is_empty:
                f = to_m(shapely.make_valid(f))
                keep = to_m(shapely.make_valid(shapely.intersection(us_land, win))).buffer(foreign_keep_m, quad_segs=8)
                cut = shapely.difference(f, keep)
                if not cut.is_empty and g.intersects(cut):
                    g = shapely.make_valid(shapely.difference(g, cut))
                    self.foreign_cut = True
        # densify so the projected-back outline keeps the buffer's curves (lines in EPSG:5070 are not lines in lon/lat)
        g = shapely.segmentize(g, 500.0)
        self.geom_m = g
        self.geom = shapely.make_valid(shapely.transform(g, lambda xy: np.column_stack(inv.transform(xy[:, 0], xy[:, 1]))))
        shapely.prepare(self.geom)
        self._fwd = fwd
        self.description = f"{name} plus {self.buffer_m / 1000:g} km" + (" (to the US border)" if self.foreign_cut else "")

    def bounds(self):
        w, s, e, n = self.geom.bounds
        return (s, w, n, e)

    def touches_box(self, south, west, north, east, pad_m: float = 0.0):
        import shapely
        box = shapely.box(west, south, east, north)
        if pad_m <= 0:
            return bool(self.geom.intersects(box))
        bm = shapely.transform(shapely.segmentize(box, 0.05),
                               lambda xy: np.column_stack(self._fwd.transform(xy[:, 0], xy[:, 1])))
        return bool(self.geom_m.distance(bm) <= pad_m)

    def point_distance(self, lat, lon):
        import shapely
        x, y = self._fwd.transform(lon, lat)
        p = shapely.Point(x, y)
        d = float(self.geom_m.boundary.distance(p))
        return d if self.geom_m.contains(p) else -d

    def edge_distance(self, lats, lons):
        from grid import SPD
        lats = np.asarray(lats, dtype=np.float64)
        lons = np.asarray(lons, dtype=np.float64)
        I0 = int(round((90.0 - lats[0]) * SPD - 0.5))
        J0 = int(round((lons[0] + 180.0) * SPD - 0.5))
        return self.edge_distance_block(I0, J0, len(lats), len(lons), 5000.0)

    def edge_distance_block(self, I0, J0, H, W, need_m):
        import rasterio.features
        from affine import Affine
        from scipy import ndimage
        from grid import SPD
        dy = math.pi / 180 * EARTH_RADIUS_M / SPD
        lat_mid = 90.0 - (I0 + H / 2) / SPD
        dx = dy * math.cos(math.radians(lat_mid))
        pr = int(math.ceil(need_m / dy)) + 4
        pc = int(math.ceil(need_m / dx)) + 4
        Ia, Ja = I0 - pr, J0 - pc
        Hp, Wp = H + 2 * pr, W + 2 * pc
        t = Affine(1 / SPD, 0, -180 + Ja / SPD, 0, -1 / SPD, 90 - Ia / SPD)
        inside = rasterio.features.rasterize([(self.geom, 1)], out_shape=(Hp, Wp), transform=t, fill=0,
                                             dtype="uint8", all_touched=False).astype(bool)
        core = (slice(pr, pr + H), slice(pc, pc + W))
        far = float(need_m) + 4 * max(dx, dy)
        if inside.all():
            return np.full((H, W), far, dtype=np.float32)
        if not inside.any():
            return np.full((H, W), -far, dtype=np.float32)
        # distance from an inside sample to the nearest outside one, less half a sample (the edge lies between them),
        # and the same from outside; both exact within the padding
        din = ndimage.distance_transform_edt(inside, sampling=(dy, dx))[core]
        dout = ndimage.distance_transform_edt(~inside, sampling=(dy, dx))[core]
        half = 0.5 * min(dx, dy)
        ic = inside[core]
        d = np.where(ic, np.maximum(din - half, 0.0), -np.maximum(dout - half, 1e-3))
        return np.clip(d, -far, far).astype(np.float32)
