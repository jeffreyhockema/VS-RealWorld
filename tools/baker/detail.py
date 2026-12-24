"""Lidar detail (<cell>.rwd, docs/FORMAT.md "Detail"): where lidar shows what the 10 m DEM rounds away (sea cliffs, canyon
walls, crater rims, rock formations), a height offset on a 1/9 arc-second grid (about 1 m) that the mod adds to the 10 m
elevation.

    python tools/baker/detail.py CELLS --sources SOURCES.json [--select BLOCKS.json] [--box S W N E ...]

SOURCES.json lists the lidar DEM tiles on disk, best first:
[{"dataset": name, "path": file, "citation": text, "licence": text, "zScale": 0.3048}, ...]
(a GeoTIFF in any projected or geographic CRS, heights in metres NAVD88 unless "zScale", optional, gives the metres per
unit of the tile's heights, 0.3048 for feet; tools/baker/source_lidar.py fetches the tiles and sets it).
Where two datasets overlap, the first one listed wins sample by sample. --select (detail_need.py's blocks.json) and
--box limit the detail to the chosen 0.01 degree blocks and boxes; without either, everywhere the tiles cover.
Partial redo, every other tile byte for byte: --changed-from DIR (the windows whose ground or water differ from a copy
taken before lakes.py fix) and --windows-of TILES.json (the windows that tiles fetched later, e.g. by source_lidar.py
--fill-gaps, meet; SOURCES.json must list them too, after the tiles already used, so these win only where the others
have no heights).

How:
- The grid: global, DETAIL_SPD = 97,200 samples per degree (9 per 10 m sample each way, nested in it: detail sample
  (I, J) is centred at lat 90 - (I + 0.5)/97200, lon -180 + (J + 0.5)/97200). Cells are 1 degree, tiles 540 samples
  (about 620 x 440 m), so a cell has 180 x 180 tiles and only those with detail are stored.
- Work goes by windows of 10 x 10 tiles (1/18 degree), with a margin for the fade. Each window's lidar is resampled
  from every tile that meets it (average from finer than the grid, bilinear otherwise), first dataset first.
- The 10 m height under each sample is the mod's own (TerrainModel.ElevationAt: CellStore.Sample, Catmull-Rom over
  the elev layer's stored values, bilinear where any of the 16 is nodata), so the offset is exact in the game.
- Water: lidar DEMs show water as a flat surface at the flight's water level. Where the lidar is below SEA_LINE_M and
  the 10 m ground is lower still, the 10 m ground stays (the sea floor), so the lidar's water never raises the sea bed;
  lidar land below the sea line (a shelf the 10 m DEM had as a rock) still lowers the ground into the sea.
- The fade: the offset is weighted by a smoothstep of the distance to the nearest sample without detail (no lidar,
  outside the selection, outside the coverage), 0 there and 1 from FEATHER_M in, so the ground never steps at the
  lidar's edge.
- Stored: int16, SCALE metres per unit (0.1 m, about the lidar's own vertical accuracy and a fifth of the game's half
  block; +-3276 m), 0 where there is nothing to add; a tile that is all 0 is not stored. Each tile is stored as second
  differences ("delta2": rwc.delta2_encode, along the rows then down the columns, in 16-bit wrapping arithmetic, so it
  decodes exactly whatever the values): neighbouring offsets are close, and the differences compress to about 0.5 MB a
  square kilometre of lidar, against 0.83 MB for 0.05 m steps stored plain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import time
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rwc  # noqa: E402

VERSION = "2.0"                # 2.0: 0.1 m steps, delta2-encoded tiles (1.0: 0.05 m, plain)
EXT = ".rwd"
SPD = rwc.SPD_CELL             # the .rwc grid: 10,800 per degree
SUB = 9                        # detail samples per 10 m sample, each way
DETAIL_SPD = SPD * SUB         # 97,200 per degree
TILE = 540
TPS = DETAIL_SPD // TILE       # 180 tiles per cell side
WIN_TILES = 10                 # a work window is 10 x 10 tiles
WIN = WIN_TILES * TILE         # 5,400 samples, 1/18 degree
SCALE = 0.1                    # metres per stored unit
NODATA = -32768
FEATHER_M = 20.0               # the fade from the 10 m ground to the lidar
MARGIN = 40                    # samples around a window: more than FEATHER_M at the finest spacing (0.8 m east-west)
SEA_LINE_M = 1.35              # NAVD88: the sea's surface in new worlds (1.6 m) less the quarter metre TerrainModel.Halves
                               # rounds to sea; lidar water at the flight's tide lies below it
BLOCK_DEG = 0.01               # detail_need.py's analysis blocks
M_PER_DEG = 111320.0
_INDEX = struct.Struct("<QI")
DEFAULT_WORKERS = max(1, min(10, (os.cpu_count() or 2) - 4))   # each window holds about 2 GB


# ------------------------------------------------------------------ the 10 m ground, as the mod samples it

class Elev:
    """The elev layer's stored values (float, NaN for nodata) in a window of 10 m samples, from as many cells as it spans."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.cells: dict[str, rwc.Cell | None] = {}

    def cell(self, cr: int, cc: int):
        lat0, lon0 = 89 - cr, cc - 180
        name = f"{'n' if lat0 >= 0 else 's'}{abs(lat0):02d}{'e' if lon0 >= 0 else 'w'}{abs(lon0):03d}"
        if name not in self.cells:
            p = self.folder / f"{name}.rwc"
            self.cells[name] = rwc.Cell(p) if p.exists() else None
        return self.cells[name]

    def window(self, I0: int, J0: int, h: int, w: int, layer: str = "elev") -> np.ndarray:
        out = np.full((h, w), np.nan, np.float64)
        I1, J1 = I0 + h, J0 + w
        for cr in range(I0 // SPD, (I1 - 1) // SPD + 1):
            for cc in range(J0 // SPD, (J1 - 1) // SPD + 1):
                c = self.cell(cr, cc)
                if c is None or layer not in c.layers:
                    continue
                meta, _ = c.layers[layer]
                ts = c.ts
                a0, a1 = max(I0, cr * SPD), min(I1, (cr + 1) * SPD)
                b0, b1 = max(J0, cc * SPD), min(J1, (cc + 1) * SPD)
                for tr in range((a0 - cr * SPD) // ts, (a1 - 1 - cr * SPD) // ts + 1):
                    for tc in range((b0 - cc * SPD) // ts, (b1 - 1 - cc * SPD) // ts + 1):
                        t = c.tile_raw(tr, tc, layer)
                        ti0, tj0 = cr * SPD + tr * ts, cc * SPD + tc * ts
                        r0, r1 = max(a0, ti0), min(a1, ti0 + ts)
                        s0, s1 = max(b0, tj0), min(b1, tj0 + ts)
                        v = t[r0 - ti0:r1 - ti0, s0 - tj0:s1 - tj0].astype(np.float64)
                        v[t[r0 - ti0:r1 - ti0, s0 - tj0:s1 - tj0] == meta["nodata"]] = np.nan
                        out[r0 - I0:r1 - I0, s0 - J0:s1 - J0] = v * meta["scale"] + meta["offset"]
        return out

    def close(self):
        for c in self.cells.values():
            if c is not None:
                c.close()


def _catmull(p0, p1, p2, p3, t):
    return p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)))


def ground10(elev: Elev, dI0: int, dJ0: int, h: int, w: int, strip: int = 256) -> np.ndarray:
    """The mod's 10 m ground (CellStore.Sample) at every detail sample of a window (float32): Catmull-Rom over the 4 x 4
    stored values around it, bilinear over the inner four present ones where any of the 16 is nodata, NaN where those
    weigh under half. Computed in strips of rows, to keep the 16 neighbour arrays small."""
    u = (dI0 + np.arange(h) + 0.5) / SUB - 0.5          # 10 m sample row coordinate (global)
    v = (dJ0 + np.arange(w) + 0.5) / SUB - 0.5
    i0 = np.floor(u).astype(np.int64)
    j0 = np.floor(v).astype(np.int64)
    I0, J0 = int(i0.min()) - 1, int(j0.min()) - 1
    g = elev.window(I0, J0, int(i0.max()) - I0 + 3, int(j0.max()) - J0 + 3)
    out = np.empty((h, w), np.float32)
    for r0 in range(0, h, strip):
        r1 = min(h, r0 + strip)
        out[r0:r1] = _ground_strip(g, i0[r0:r1] - I0, j0 - J0, u[r0:r1] - i0[r0:r1], v - j0)
    return out


def _ground_strip(g, ri, cj, fu, fv):
    h, w = len(ri), len(cj)
    out = np.empty((h, w))
    rows = []
    for a in range(4):
        sub = g[ri - 1 + a]                               # (h, gw)
        rows.append([sub[:, cj - 1 + b] for b in range(4)])   # each (h, w)
    fv2 = fv[None, :]
    fu2 = fu[:, None]
    bic = _catmull(*[_catmull(rows[a][0], rows[a][1], rows[a][2], rows[a][3], fv2) for a in range(4)], fu2)
    allv = np.ones((h, w), bool)
    for a in range(4):
        for b in range(4):
            allv &= ~np.isnan(rows[a][b])
    out[allv] = bic[allv]
    if not allv.all():
        s = np.zeros((h, w))
        ws = np.zeros((h, w))
        for a, wa in ((1, 1 - fu2), (2, fu2)):
            for b, wb in ((1, 1 - fv2), (2, fv2)):
                val = rows[a][b]
                ok = ~np.isnan(val)
                wt = np.where(ok, wa * wb, 0.0)
                s += np.where(ok, val, 0.0) * wt
                ws += wt
        bil = np.where(ws >= 0.5, s / np.maximum(ws, 1e-9), np.nan)
        out[~allv] = bil[~allv]
    return out


def water10(elev: Elev, dI0: int, dJ0: int, h: int, w: int) -> np.ndarray:
    """Whether the mod has a lake or wide river (wsurf) at every detail sample of a window: CellStore.Sample's bilinear
    over the four wsurf samples around it gives a value where the present ones weigh at least half."""
    u = (dI0 + np.arange(h) + 0.5) / SUB - 0.5
    v = (dJ0 + np.arange(w) + 0.5) / SUB - 0.5
    i0 = np.floor(u).astype(np.int64)
    j0 = np.floor(v).astype(np.int64)
    fu, fv = (u - i0)[:, None], (v - j0)[None, :]
    I0, J0 = int(i0.min()), int(j0.min())
    p = ~np.isnan(elev.window(I0, J0, int(i0.max()) - I0 + 2, int(j0.max()) - J0 + 2, "wsurf"))
    ri, cj = i0 - I0, j0 - J0
    wt = (p[ri][:, cj] * (1 - fu) * (1 - fv) + p[ri][:, cj + 1] * (1 - fu) * fv
          + p[ri + 1][:, cj] * fu * (1 - fv) + p[ri + 1][:, cj + 1] * fu * fv)
    return wt >= 0.5


# ------------------------------------------------------------------ lidar

class Source:
    def __init__(self, rank: int, item: dict):
        import rasterio
        from rasterio.warp import transform_bounds
        self.rank, self.dataset, self.path = rank, item["dataset"], item["path"]
        self.citation = item.get("citation", item["dataset"])
        self.licence = item.get("licence", "Public domain (US Government work)")
        self.zscale = float(item.get("zScale", 1.0))     # metres per height unit (feet tiles: 0.3048)
        with rasterio.open(self.path) as r:
            self.crs, self.res = r.crs, abs(r.res[0])
            if r.crs.is_geographic:
                self.res *= M_PER_DEG
            # a compound CRS (UTM + NAVD88) reprojects by its horizontal part; the heights stay NAVD88
            self.west, self.south, self.east, self.north = transform_bounds(r.crs, "EPSG:6318", *r.bounds, densify_pts=21)


def lidar_window(sources: list[Source], lat_n: float, lon_w: float, h: int, w: int) -> tuple[np.ndarray, list]:
    """The lidar on a window of the detail grid whose north-west sample corner is (lat_n, lon_w): first dataset first."""
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import reproject, Resampling, transform_bounds
    from rasterio.windows import Window, from_bounds
    d = 1.0 / DETAIL_SPD
    lat_s, lon_e = lat_n - h * d, lon_w + w * d
    out = np.full((h, w), np.nan, np.float32)
    used = []
    for s in sorted(sources, key=lambda s: s.rank):
        if s.east <= lon_w or s.west >= lon_e or s.north <= lat_s or s.south >= lat_n:
            continue
        tmp = np.full((h, w), np.nan, np.float32)
        with rasterio.open(s.path) as r:
            nd = r.nodata
            # read only the part of the tile under the window (a 10 km 3DEP tile is 300 MB), with a few pixels to spare
            sb = transform_bounds("EPSG:6318", r.crs, lon_w, lat_s, lon_e, lat_n, densify_pts=21)
            win = from_bounds(*sb, transform=r.transform).round_offsets().round_lengths()
            col0, row0 = max(int(win.col_off) - 4, 0), max(int(win.row_off) - 4, 0)
            col1 = min(int(win.col_off + win.width) + 4, r.width)
            row1 = min(int(win.row_off + win.height) + 4, r.height)
            if col1 <= col0 or row1 <= row0:
                continue
            rw = Window(col0, row0, col1 - col0, row1 - row0)
            src = r.read(1, window=rw)
            reproject(src, tmp, src_transform=r.window_transform(rw), src_crs=r.crs, src_nodata=nd,
                      dst_transform=from_origin(lon_w, lat_n, d, d), dst_crs="EPSG:6318", dst_nodata=np.nan,
                      resampling=Resampling.average if s.res < 0.75 else Resampling.bilinear)
        tmp[tmp < -900] = np.nan                            # float nodata some tiles carry instead of their declared one
        if s.zscale != 1.0:
            tmp *= np.float32(s.zscale)                     # feet tiles to metres, before the range check
        tmp[(tmp < -500) | (tmp > 9000)] = np.nan
        fill = np.isnan(out) & ~np.isnan(tmp)
        if fill.any():
            out[fill] = tmp[fill]
            used.append(s)
    return out, used


# ------------------------------------------------------------------ selection

class Selection:
    """The 0.01 degree blocks and boxes the detail may cover (everything, when neither is given)."""

    def __init__(self, blocks: set | None, boxes: list):
        self.blocks, self.boxes = blocks, boxes

    @property
    def everything(self):
        return self.blocks is None and not self.boxes

    def mask(self, lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
        if self.everything:
            return np.ones((len(lats), len(lons)), bool)
        m = np.zeros((len(lats), len(lons)), bool)
        if self.blocks:
            bi = np.floor(lats / BLOCK_DEG).astype(np.int64)
            bj = np.floor(lons / BLOCK_DEG).astype(np.int64)
            for a in np.unique(bi):
                rows = bi == a
                cols = np.array([(int(a), int(b)) in self.blocks for b in bj])
                if cols.any():
                    m[np.ix_(rows, cols)] = True
        for s, wb, n, e in self.boxes:
            m[np.ix_((lats >= s) & (lats <= n), (lons >= wb) & (lons <= e))] = True
        return m

    def meets(self, s, w, n, e) -> bool:
        if self.everything:
            return True
        for bs, bw, bn, be in self.boxes:
            if bw < e and be > w and bs < n and bn > s:
                return True
        if self.blocks:
            for a in range(math.floor(s / BLOCK_DEG), math.floor(n / BLOCK_DEG) + 1):
                for b in range(math.floor(w / BLOCK_DEG), math.floor(e / BLOCK_DEG) + 1):
                    if (a, b) in self.blocks:
                        return True
        return False


def load_blocks(path: Path) -> set:
    """detail_need.py's blocks.json: a list of blocks with their south-west corner (lat, lon), or {"blocks": [...]}."""
    data = json.loads(Path(path).read_text())
    items = data["blocks"] if isinstance(data, dict) else data
    out = set()
    for b in items:
        lat = b.get("lat", b.get("south", b.get("lat0")))
        lon = b.get("lon", b.get("west", b.get("lon0")))
        out.add((math.floor(lat / BLOCK_DEG + 1e-6), math.floor(lon / BLOCK_DEG + 1e-6)))
    return out


# ------------------------------------------------------------------ one window

def bake_window(elev: Elev, sources: list[Source], sel: Selection, dI0: int, dJ0: int, stats: dict):
    """The stored offsets (int16) of one window's WIN x WIN samples whose north-west sample is global (dI0, dJ0), or
    None when it has no detail."""
    from scipy import ndimage
    h = w = WIN + 2 * MARGIN
    I0, J0 = dI0 - MARGIN, dJ0 - MARGIN
    lat_n = 90.0 - I0 / DETAIL_SPD
    lon_w = -180.0 + J0 / DETAIL_SPD
    lidar, used = lidar_window(sources, lat_n, lon_w, h, w)
    if not used:
        return None, []
    lats = 90.0 - (I0 + np.arange(h) + 0.5) / DETAIL_SPD
    lons = -180.0 + (J0 + np.arange(w) + 0.5) / DETAIL_SPD
    valid = ~np.isnan(lidar) & sel.mask(lats, lons)
    if not valid[MARGIN:-MARGIN, MARGIN:-MARGIN].any():
        return None, []
    g10 = ground10(elev, I0, J0, h, w)
    valid &= ~np.isnan(g10)
    lid = lidar
    # the lidar's water is its surface: the sea's never raises the 10 m sea floor, and under a lake or wide river
    # (wsurf) the baked bed stays, so the water keeps its depth (Crater Lake's surveyed floor, lakebed.py, included)
    water = valid & (((lid < SEA_LINE_M) & (g10 < lid)) | water10(elev, I0, J0, h, w))
    lid[water] = np.minimum(lid[water], g10[water])
    coslat = math.cos(math.radians(lats[h // 2]))
    dist = ndimage.distance_transform_edt(valid, sampling=(M_PER_DEG / DETAIL_SPD, M_PER_DEG / DETAIL_SPD * coslat))
    t = np.clip(dist / FEATHER_M, 0.0, 1.0)
    wgt = t * t * (3 - 2 * t)
    dz = np.where(valid, (lid - g10) * wgt, 0.0)[MARGIN:-MARGIN, MARGIN:-MARGIN]
    q = np.clip(np.round(dz / SCALE), -32767, 32767).astype(np.int16)
    stats["samples"] = stats.get("samples", 0) + int(valid[MARGIN:-MARGIN, MARGIN:-MARGIN].sum())
    stats["halfBlock"] = stats.get("halfBlock", 0) + int((np.abs(dz) >= 0.25).sum())
    stats["block"] = stats.get("block", 0) + int((np.abs(dz) >= 1.0).sum())
    stats["water"] = stats.get("water", 0) + int(water[MARGIN:-MARGIN, MARGIN:-MARGIN].sum())
    return (q if q.any() else None), used


# ------------------------------------------------------------------ files

def cell_name(lat0: int, lon0: int) -> str:
    return f"{'n' if lat0 >= 0 else 's'}{abs(lat0):02d}{'e' if lon0 >= 0 else 'w'}{abs(lon0):03d}"


def write_rwd(path: Path, header: dict, blobs: dict, replace=None) -> int:
    """A sparse .rwd: the .rwc layout (magic RWC1, header, tile index, zlib tiles) with one int16 layer `dz`; `blobs`
    maps (tr, tc) to a tile's zlib bytes, every other tile is empty."""
    hdr = json.dumps(header, separators=(",", ":")).encode("utf-8")
    data_pos = 8 + len(hdr) + _INDEX.size * TPS * TPS
    pos = data_pos
    index = bytearray()
    order = []
    for tr in range(TPS):
        for tc in range(TPS):
            b = blobs.get((tr, tc))
            if b is None:
                index += _INDEX.pack(0, 0)
            else:
                index += _INDEX.pack(pos, len(b))
                order.append(b)
                pos += len(b)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(rwc.MAGIC)
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        f.write(index)
        for b in order:
            f.write(b)
    (replace or (lambda a, b: a.replace(b)))(tmp, path)
    return pos


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_W: dict = {}


def _worker_init(folder, sources, sel):
    _W.update(elev=Elev(folder), sources=sources, sel=sel)


def _window_job(job):
    """One window in a worker: its cell, its non-empty tiles as zlib blobs by (tr, tc), the datasets it used and its
    stats."""
    name, lat0, lon0, dI0, dJ0 = job
    st: dict = {}
    q, used = bake_window(_W["elev"], _W["sources"], _W["sel"], dI0, dJ0, st)
    tiles = {}
    if q is not None:
        ci0 = (89 - lat0) * DETAIL_SPD
        cj0 = (lon0 + 180) * DETAIL_SPD
        for a in range(WIN_TILES):
            for b in range(WIN_TILES):
                t = q[a * TILE:(a + 1) * TILE, b * TILE:(b + 1) * TILE]
                if t.any():
                    tr = (dI0 - ci0) // TILE + a
                    tc = (dJ0 - cj0) // TILE + b
                    tiles[(tr, tc)] = zlib.compress(rwc.delta2_encode(t).astype("<i2").tobytes(), 9)
    return name, tiles, [(s.dataset, s.citation, s.licence) for s in used] if tiles else [], st


def bake(folder: Path, sources: list[Source], sel: Selection, baked: str, baker_version: str = "0.8.0", log=print,
         only: set | None = None, replace=None, names: set | None = None, workers: int | None = None) -> dict:
    """Write <cell>.rwd for every cell of the bake (or those in `only`) that the lidar and the selection meet, and
    remove stale ones. Returns the coverage.json entry.
    `replace(src, dst)` moves a staged file into place and `replace(None, dst)` deletes one (default: directly); `names`
    is the bake's cells when coverage.json in the folder is not the new bake's yet. `workers` processes bake windows
    side by side (default: DEFAULT_WORKERS; each takes about 2 GB)."""
    folder = Path(folder)
    workers = max(1, workers or DEFAULT_WORKERS)
    if names is None:
        cov = json.loads((folder / "coverage.json").read_text())
        names = {e["name"] for e in cov["cells"]}
    t0 = time.time()
    per_cell: dict[str, dict] = {}
    cites: dict[str, set] = {}
    stats: dict = {}
    datasets: dict[str, dict] = {}
    try:
        # the windows any lidar tile meets, by cell
        wins: dict[tuple, set] = {}
        for s in sources:
            I_a = math.floor((90.0 - s.north) * DETAIL_SPD) // WIN
            I_b = math.floor((90.0 - s.south) * DETAIL_SPD) // WIN
            J_a = math.floor((s.west + 180.0) * DETAIL_SPD) // WIN
            J_b = math.floor((s.east + 180.0) * DETAIL_SPD) // WIN
            for wi in range(I_a, I_b + 1):
                for wj in range(J_a, J_b + 1):
                    wins.setdefault((wi, wj), set())
        todo = []
        for wi, wj in sorted(wins):
            dI0, dJ0 = wi * WIN, wj * WIN
            lat0 = 89 - dI0 // DETAIL_SPD
            lon0 = dJ0 // DETAIL_SPD - 180
            name = cell_name(lat0, lon0)
            if name not in names or (only is not None and name not in only):
                continue
            n = 90.0 - dI0 / DETAIL_SPD
            w = -180.0 + dJ0 / DETAIL_SPD
            if sel.meets(n - WIN / DETAIL_SPD, w, n, w + WIN / DETAIL_SPD):
                todo.append((name, lat0, lon0, dI0, dJ0))
        log(f"  detail: {len(todo)} window(s) of 1/18 degree to do, from {len(sources)} lidar tile(s), "
            f"{workers} worker(s)")

        def take(res):
            name, tiles, used, st = res
            for key, v in st.items():
                stats[key] = stats.get(key, 0) + v
            if not tiles:
                return
            per_cell.setdefault(name, {}).update(tiles)
            cites.setdefault(name, set()).update(c for _, c, _ in used)
            for d, c, lic in used:
                datasets.setdefault(d, {"name": d, "citation": c, "licence": lic})

        if workers <= 1:
            _worker_init(folder, sources, sel)
            results = map(_window_job, todo)
        else:
            import multiprocessing as mp
            pool = mp.get_context("spawn").Pool(workers, _worker_init, (folder, sources, sel), maxtasksperchild=50)
            results = pool.imap_unordered(_window_job, todo)
        try:
            for k, res in enumerate(results):
                take(res)
                if (k + 1) % 20 == 0 or k + 1 == len(todo):
                    el = time.time() - t0
                    log(f"  detail: {k + 1}/{len(todo)} windows, {el:.0f} s, about {el / (k + 1) * (len(todo) - k - 1) / 60:.0f} min left")
        finally:
            if workers > 1:
                pool.terminate()
                pool.join()
    finally:
        if _W:
            _W["elev"].close()
            _W.clear()
    entries = []
    for name in sorted(per_cell):
        lat0 = int(name[1:3]) * (1 if name[0] == "n" else -1)
        lon0 = int(name[4:7]) * (-1 if name[3] == "w" else 1)
        header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": DETAIL_SPD, "tileSize": TILE,
                  "tilesPerSide": TPS,
                  "layers": [{"name": "dz", "type": "int16", "scale": SCALE, "offset": 0, "nodata": NODATA,
                              "encoding": "delta2", "units": "m", "datum": "NAVD88",
                              "meaning": "metres to add to the elev layer as CellStore.Sample samples it"}],
                  "sources": sorted(cites[name]), "baked": baked, "bakerVersion": baker_version,
                  "detailVersion": VERSION, "seaLineM": SEA_LINE_M, "featherM": FEATHER_M}
        path = folder / f"{name}{EXT}"
        size = write_rwd(path, header, per_cell[name], replace)
        entries.append({"name": name, "bytes": size, "sha256": sha256_file(path), "tiles": len(per_cell[name])})
        log(f"  detail {name}: {len(per_cell[name])} tile(s), {size / 1e6:.1f} MB")
    keep = {e["name"] for e in entries}
    for old in folder.glob(f"*{EXT}"):
        if old.stem not in keep and (only is None or old.stem in only):
            (replace or (lambda a, b: b.unlink()))(None, old)
    n = max(stats.get("samples", 0), 1)
    log(f"  detail: {len(entries)} cell(s); lidar on {stats.get('samples', 0) * (M_PER_DEG / DETAIL_SPD) ** 2 * 0.72 / 1e6:.1f} km2, "
        f"{stats.get('halfBlock', 0) / n:.0%} of it moved half a block or more, {stats.get('block', 0) / n:.0%} a block or more; "
        f"{time.time() - t0:.0f} s")
    return {"cells": entries, "samplesPerDegree": DETAIL_SPD, "detailVersion": VERSION,
            "sources": sorted({c for v in cites.values() for c in v}),
            "datasets": [datasets[k] for k in sorted(datasets)]}


def changed_windows(folder: Path, old: Path) -> dict:
    """{cell: [(dI0, dJ0) of its windows]} where elev or wsurf differ from the same cell in `old` (within the few samples the
    10 m ground of a detail sample reads), for the cells both folders have and this one has detail for."""
    out = {}
    n = SPD * WIN // DETAIL_SPD
    for p in sorted(old.glob("*.rwc")):
        if not (folder / f"{p.stem}{EXT}").exists() or not (folder / p.name).exists():
            continue
        with rwc.Cell(folder / p.name) as a, rwc.Cell(p) as b:
            d = (a.read_all_raw("elev") != b.read_all_raw("elev")) | (a.read_all_raw("wsurf") != b.read_all_raw("wsurf"))
            lat0, lon0 = a.lat0, a.lon0
        r, c = np.nonzero(d)
        wins = set()
        for dr in (-4, 4):
            for dc in (-4, 4):
                wins |= set(zip(((r + dr).clip(0, SPD - 1) // n).tolist(), ((c + dc).clip(0, SPD - 1) // n).tolist()))
        if wins:
            out[p.stem] = [((89 - lat0) * DETAIL_SPD + a * WIN, (lon0 + 180) * DETAIL_SPD + b * WIN) for a, b in sorted(wins)]
    return out


def tile_windows(folder: Path, tiles: list[Source]) -> tuple[dict, int]:
    """({cell: [(dI0, dJ0) of its windows]} that the given lidar tiles meet, in the cells that have a .rwd, and the number
    of windows they meet in cells without one (left alone: a cell without detail is baked whole, not window by window)."""
    out: dict[str, set] = {}
    skipped = set()
    for s in tiles:
        for wi in range(math.floor((90.0 - s.north) * DETAIL_SPD) // WIN, math.floor((90.0 - s.south) * DETAIL_SPD) // WIN + 1):
            for wj in range(math.floor((s.west + 180.0) * DETAIL_SPD) // WIN, math.floor((s.east + 180.0) * DETAIL_SPD) // WIN + 1):
                dI0, dJ0 = wi * WIN, wj * WIN
                name = cell_name(89 - dI0 // DETAIL_SPD, dJ0 // DETAIL_SPD - 180)
                if (folder / f"{name}{EXT}").exists():
                    out.setdefault(name, set()).add((dI0, dJ0))
                elif (folder / f"{name}.rwc").exists():
                    skipped.add((dI0, dJ0))
    return {k: sorted(v) for k, v in sorted(out.items())}, len(skipped)


def rebake_changed(folder: Path, old: Path, sources: list[Source], sel: Selection, workers: int, log=print) -> int:
    """Bake again only the windows whose ground or water changed since `old` was a copy of the folder (lakes.py fix), in the
    .rwd files that exist, and update their coverage.json entries. Every other tile stays byte for byte."""
    return rebake_windows(folder, changed_windows(folder, old), sources, sel, workers, log)


def rebake_windows(folder: Path, windows: dict, sources: list[Source], sel: Selection, workers: int, log=print) -> int:
    """Bake again only the given windows ({cell: [(dI0, dJ0)]}) in the .rwd files that exist, and update their coverage.json
    entries (and the entry's sources and datasets, for a dataset new to the folder). Every other tile stays byte for byte."""
    cov_path = folder / "coverage.json"
    cov = json.loads(cov_path.read_text())
    entries = {e["name"]: e for e in cov["detail"]["cells"]}
    known = {d["name"]: d for d in cov["detail"].get("datasets", [])}
    done = 0
    for name, wins in windows.items():
        path = folder / f"{name}{EXT}"
        lat0, lon0 = int(name[1:3]) * (1 if name[0] == "n" else -1), int(name[4:7]) * (-1 if name[3] == "w" else 1)
        jobs = []
        for dI0, dJ0 in wins:
            n, w = 90.0 - dI0 / DETAIL_SPD, -180.0 + dJ0 / DETAIL_SPD
            if sel.meets(n - WIN / DETAIL_SPD, w, n, w + WIN / DETAIL_SPD):
                jobs.append((name, lat0, lon0, dI0, dJ0))
        if not jobs:
            continue
        with rwc.Cell(path) as c:
            header, blobs = c.header, {}
            for t, (off, ln) in enumerate(c.layers["dz"][1]):
                if ln:
                    c._f.seek(off)
                    blobs[divmod(t, TPS)] = c._f.read(ln)
        before = dict(blobs)
        if workers > 1 and len(jobs) > 1:
            import multiprocessing as mp
            with mp.get_context("spawn").Pool(min(workers, len(jobs)), _worker_init, (folder, sources, sel)) as pool:
                results = pool.map(_window_job, jobs, chunksize=1)
        else:
            _worker_init(folder, sources, sel)
            try:
                results = [_window_job(j) for j in jobs]
            finally:
                _W["elev"].close()
                _W.clear()
        for (_, _, _, dI0, dJ0), (_, tiles, used, _) in zip(jobs, results):
            r0, c0 = (dI0 - (89 - lat0) * DETAIL_SPD) // TILE, (dJ0 - (lon0 + 180) * DETAIL_SPD) // TILE
            for a in range(WIN_TILES):
                for b in range(WIN_TILES):
                    blobs.pop((r0 + a, c0 + b), None)
            blobs.update(tiles)
            header["sources"] = sorted(set(header["sources"]) | {c for _, c, _ in used})
            for d, c, lic in used:
                if d not in known:
                    known[d] = {"name": d, "citation": c, "licence": lic}
                    cov["detail"]["datasets"] = [known[k] for k in sorted(known)]
                    cov["detail"]["sources"] = sorted(set(cov["detail"].get("sources", [])) | {c})
        ch = sum(before.get(k) != blobs.get(k) for k in set(before) | set(blobs))
        log(f"  detail {name}: {len(jobs)} window(s) again, {ch} of {len(blobs)} tile(s) changed")
        if ch:
            size = write_rwd(path, header, blobs)
            entries[name].update(bytes=size, sha256=sha256_file(path), tiles=len(blobs))
            done += 1
            tmp = cov_path.with_name("coverage.json.new")
            tmp.write_text(json.dumps(cov, indent=2))
            tmp.replace(cov_path)
    log(f"detail: {done} cell(s) rewritten")
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--sources", type=Path, required=True, help="JSON list of lidar tiles, best dataset first")
    ap.add_argument("--select", type=Path, help="detail_need.py's blocks.json: only these 0.01 degree blocks")
    ap.add_argument("--box", type=float, nargs=4, action="append", default=[], metavar=("S", "W", "N", "E"),
                    help="also this box (degrees); repeatable")
    ap.add_argument("--only", nargs="*", help="only these cells (others' .rwd files are kept)")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS,
                    help=f"windows baked side by side (default {DEFAULT_WORKERS}; about 2 GB each)")
    ap.add_argument("--changed-from", type=Path, metavar="DIR", help="bake again only where elev or wsurf differ from the .rwc "
                    "files in DIR, a copy of this folder from before lakes.py fix")
    ap.add_argument("--windows-of", type=Path, metavar="TILES.json", help="bake again only the windows these lidar tiles "
                    "(a SOURCES.json list, e.g. tiles fetched later to fill gaps) meet, in the .rwd files that exist")
    args = ap.parse_args(argv)
    items = json.loads(args.sources.read_text())
    sources = [Source(k, it) for k, it in enumerate(items)]
    sel = Selection(load_blocks(args.select) if args.select else None, [tuple(b) for b in args.box])
    baked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if args.changed_from:
        rebake_changed(args.cells, args.changed_from, sources, sel, args.workers, log=lambda m: print(m, flush=True))
        return
    if args.windows_of:
        new = [Source(k, it) for k, it in enumerate(json.loads(args.windows_of.read_text()))]
        wins, skipped = tile_windows(args.cells, new)
        print(f"detail: {sum(len(v) for v in wins.values())} window(s) in {len(wins)} cell(s) meet the {len(new)} tile(s); "
              f"{skipped} more in cells without detail, left alone", flush=True)
        rebake_windows(args.cells, wins, sources, sel, args.workers, log=lambda m: print(m, flush=True))
        return
    only = set(args.only) if args.only is not None else None
    entry = bake(args.cells, sources, sel, baked, only=only, workers=args.workers, log=lambda m: print(m, flush=True))
    cov_path = args.cells / "coverage.json"
    cov = json.loads(cov_path.read_text())
    old = cov.get("detail")
    if only is not None and old:
        # the cells not redone keep their entries, sources and datasets
        entry["cells"] = sorted([e for e in old["cells"] if e["name"] not in only] + entry["cells"], key=lambda e: e["name"])
        entry["sources"] = sorted(set(old.get("sources", [])) | set(entry["sources"]))
        ds = {d["name"]: d for d in old.get("datasets", [])}
        ds.update({d["name"]: d for d in entry["datasets"]})
        entry["datasets"] = [ds[k] for k in sorted(ds)]
    if entry["cells"]:
        cov["detail"] = entry
    else:
        cov.pop("detail", None)
    tmp = cov_path.with_name("coverage.json.new")
    tmp.write_text(json.dumps(cov, indent=2))
    tmp.replace(cov_path)
    print(f"detail: {len(entry['cells'])} cell(s) written to {args.cells}")


if __name__ == "__main__":
    main()
