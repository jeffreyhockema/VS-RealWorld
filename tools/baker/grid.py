"""The global sample grid from docs/FORMAT.md.

10,800 samples per degree. Global row I (0 at 90 N) and column J (0 at 180 W):
    sample centre lat = 90 - (I + 0.5) / 10800
    sample centre lon = -180 + (J + 0.5) / 10800
    I = floor((90 - lat) * 10800),  J = floor((lon + 180) * 10800)
A cell with south-west corner (lat0, lon0) holds rows I0 .. I0+10799 with
I0 = (89 - lat0) * 10800, and columns J0 .. J0+10799 with J0 = (lon0 + 180) * 10800.
"""
from __future__ import annotations

import math

SPD = 10800          # samples per degree
TILE = 540           # tile size in samples
TILES_PER_SIDE = SPD // TILE
NODATA = -32768
SCALE = 0.25


def cell_name(lat0: int, lon0: int) -> str:
    ns = "n" if lat0 >= 0 else "s"
    ew = "e" if lon0 >= 0 else "w"
    return f"{ns}{abs(lat0):02d}{ew}{abs(lon0):03d}"


def parse_cell_name(name: str) -> tuple[int, int]:
    name = name.lower()
    lat = int(name[1:3]) * (1 if name[0] == "n" else -1)
    lon = int(name[4:7]) * (1 if name[3] == "e" else -1)
    return lat, lon


def usgs_tile_id(lat0: int, lon0: int) -> str:
    """USGS names 1x1 degree tiles by the NORTH-west corner."""
    return cell_name(lat0 + 1, lon0)


def cell_origin(lat0: int, lon0: int) -> tuple[int, int]:
    """Global (I0, J0) of a cell's north-west sample."""
    return (89 - lat0) * SPD, (lon0 + 180) * SPD


def row_lat(I):
    return 90.0 - (I + 0.5) / SPD


def col_lon(J):
    return -180.0 + (J + 0.5) / SPD


def lat_to_I(lat: float) -> int:
    return int(math.floor((90.0 - lat) * SPD))


def lon_to_J(lon: float) -> int:
    return int(math.floor((lon + 180.0) * SPD))


def cells_in_bounds(south, west, north, east):
    """All (lat0, lon0) cells that intersect the box."""
    out = []
    for lat0 in range(math.floor(south), math.ceil(north)):
        for lon0 in range(math.floor(west), math.ceil(east)):
            out.append((lat0, lon0))
    return out
