"""Vegetation classes: LANDFIRE EVT x BpS -> one uint8 class per 1/3600 degree, written as .rwv files (docs/FORMAT.md).

    python tools/baker/vegetation.py expand      # write vegetation-crosswalk-oregon.csv (every EVT x BpS pair in Oregon)
    python tools/baker/vegetation.py stats       # area of each class over Oregon
    python tools/baker/vegetation.py stats --old # the same with old-growth variants split out by EVH tree height

The rules live in crosswalk-bps.csv (what would grow: BpS name -> group and classes) and crosswalk-evt.csv (what grows now:
EVT name -> a class, or a column of the BpS row), and the classes themselves in
assets/realworld/config/vegetation-classes.json. See docs/VEGETATION.md "Classes". bake.py calls bake_cells().
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import region  # noqa: E402
import source_landfire  # noqa: E402
from grid import cell_name, cells_in_bounds  # noqa: E402

SPD_V = 3600          # samples per degree: 1 arc-second, about 30 m, LANDFIRE's own spacing
TILE_V = 360          # tile size in samples: 10 x 10 tiles per cell
TPS_V = SPD_V // TILE_V
MAGIC = b"RWV1"
CLASSES_JSON = HERE.parent.parent / "assets" / "realworld" / "config" / "vegetation-classes.json"
BPS_CSV = HERE / "crosswalk-bps.csv"
EVT_CSV = HERE / "crosswalk-evt.csv"
EXPANDED_CSV = HERE / "vegetation-crosswalk-oregon.csv"
OVERLAYS_JSON = HERE / "vegetation-overlays.json"
VERSION = "1.2"
# BpS groups that say nothing about what grows: the baker fills them from the nearest sample that does.
UNKNOWN_GROUPS = {"none", "water", "ice", "sparse"}
# crosswalk-bps.csv rows whose pattern starts with this match LANDFIRE's GROUPVEG, for BpS names no other row matches
GROUPVEG_ROW = "^GROUPVEG="
# Existing forest that LANDFIRE maps at least this tall (EVH, metres) is "mapped old forest" and gets the class's old-growth
# variant (a class with oldVariantOf). EVH saturates near 40 m (Oregon forest classes: median 17-24 m, 99th percentile
# 30-40 m, nothing mapped above about 40 m), so this keeps roughly the tallest 3-6% of westside forest. Tall young
# plantations on the best sites can reach it, which a height map cannot tell apart from old growth (docs/vegetation/reviews/veg-rebalance-r1.md).
OLD_HEIGHT_M = 36.0


# ------------------------------------------------------------------ the rules

def _read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def _box(r: dict):
    """A row's optional cell box (lat_min, lat_max, lon_min, lon_max; any may be empty), or None when it has none."""
    vals = [r.get(k) for k in ("lat_min", "lat_max", "lon_min", "lon_max")]
    if not any(v not in (None, "") for v in vals):
        return None
    return tuple(float(v) if v not in (None, "") else None for v in vals)


def _in_box(box, cell) -> bool:
    """Whether a whole 1 degree cell (lat0, lon0) lies inside a row's box. A row with a box never applies without a cell
    (the audit tools, which see pairs, not places)."""
    if box is None:
        return True
    if cell is None:
        return False
    lat0, lon0 = cell
    a, b, c, d = box
    return ((a is None or lat0 >= a) and (b is None or lat0 + 1 <= b)
            and (c is None or lon0 >= c) and (d is None or lon0 + 1 <= d))


class Crosswalk:
    """The classes, the BpS rows and the EVT rules; classifies one (EVT row, BpS row) pair."""

    def __init__(self, classes_path=CLASSES_JSON, bps_csv=BPS_CSV, evt_csv=EVT_CSV):
        data = json.loads(Path(classes_path).read_text(encoding="utf-8"))
        self.classes = data["classes"]
        self.id_of = {c["key"]: c["id"] for c in self.classes}
        self.id_of["none"] = 0
        self.name_of = {c["id"]: c["key"] for c in self.classes}
        # old-growth variants: a class with "oldVariantOf": "<key>" is used in place of <key> where EVH says tall old forest
        self.old_variant = {self.id_of[c["oldVariantOf"]]: c["id"] for c in self.classes if c.get("oldVariantOf")}
        self.bps_rows = [dict(r, _re=re.compile(r["bps_name_re"], re.I), _box=_box(r)) for r in _read_csv(bps_csv)]
        for r in self.bps_rows:
            for col in ("mature", "young", "disturbed"):
                if r[col] and r[col] not in self.id_of:
                    raise ValueError(f"{bps_csv.name}: unknown class '{r[col]}' in row {r['bps_name_re']}")
        self.evt_rules = []
        for r in _read_csv(evt_csv):
            tok = r["class"]
            if tok not in ("@mature", "@young", "@disturbed") and tok not in self.id_of:
                raise ValueError(f"{evt_csv.name}: unknown class '{tok}' in row {r['evt_name_re']!r}")
            self.evt_rules.append((re.compile(r["evt_name_re"], re.I), re.compile(r["evt_phys_re"], re.I),
                                   re.compile(r["bps_group_re"], re.I), tok, r["note"], _box(r)))

    def bps_row_index(self, bps_name: str, cell=None) -> int:
        """Index of the first BpS row matching a BPS_NAME (in the 1 degree cell (lat0, lon0), for rows with a box), or -1.
        The GROUPVEG catch-all rows are not searched."""
        for i, r in enumerate(self.bps_rows):
            if not r["bps_name_re"].startswith(GROUPVEG_ROW) and r["_re"].search(bps_name) and _in_box(r["_box"], cell):
                return i
        return -1

    def bps_row_of(self, bps_tab_row: dict, cell=None) -> int:
        """The BpS row for a row of LANDFIRE's BpS table: by its BPS_NAME, else by its GROUPVEG (the crosswalk's
        '^GROUPVEG=...' catch-alls), so a BpS no name row knows gets a class of its own kind instead of being filled
        from the nearest mapped BpS (which once put ponderosa pine on desert BpS). -1 if neither matches."""
        i = self.bps_row_index(bps_tab_row.get("BPS_NAME", ""), cell)
        if i >= 0:
            return i
        key = GROUPVEG_ROW.lstrip("^") + bps_tab_row.get("GROUPVEG", "").strip()
        for i, r in enumerate(self.bps_rows):
            if r["bps_name_re"].startswith(GROUPVEG_ROW) and r["_re"].search(key):
                return i
        return -1

    def group(self, bps_idx: int) -> str:
        return self.bps_rows[bps_idx]["group"] if bps_idx >= 0 else "none"

    def classify(self, evt_name: str, evt_phys: str, bps_idx: int, cell=None):
        """(class id, index of the rule used). `cell` (lat0, lon0) is the 1 degree cell, for the rules with a box."""
        group = self.group(bps_idx)
        for i, (en, ep, bg, tok, _, box) in enumerate(self.evt_rules):
            if not (en.search(evt_name) and ep.search(evt_phys) and bg.search(group) and _in_box(box, cell)):
                continue
            if tok.startswith("@"):
                key = self.bps_rows[bps_idx][tok[1:]] if bps_idx >= 0 else ""
                return self.id_of.get(key, 0), i
            return self.id_of[tok], i
        return 0, -1


def load_tables(cache_dir: Path):
    evt = {int(r["VALUE"]): r for r in source_landfire.cached_table(cache_dir, "evt")}
    bps = {int(r["VALUE"]): r for r in source_landfire.cached_table(cache_dir, "bps")}
    return evt, bps


# ------------------------------------------------------------------ sampling the rasters

class Rasters:
    """The Oregon clips of EVT and BpS (same grid, EPSG:5070, 30 m) and the lat/lon -> pixel transform."""

    def __init__(self, cache_dir: Path, evh: bool = True):
        import rasterio
        from pyproj import Transformer
        keys = source_landfire.BASE_KEYS + (("evh",) if evh else ())
        paths = source_landfire.prepare(cache_dir, log=lambda m: print(m, flush=True), keys=keys)
        self.evt = rasterio.open(paths["evt"])
        self.bps = rasterio.open(paths["bps"])
        self.evh = rasterio.open(paths["evh"]) if evh else None
        for other in (self.bps, self.evh):
            if other is not None and (not self.evt.transform.almost_equals(other.transform) or self.evt.shape != other.shape):
                raise ValueError("EVT, BpS and EVH clips are not on the same grid")
        self.t = self.evt.transform
        self.to_albers = Transformer.from_crs("EPSG:4326", self.evt.crs, always_xy=True)

    def close(self):
        for ds in (self.evt, self.bps, self.evh):
            if ds is not None:
                ds.close()

    def sample_cell(self, lat0: int, lon0: int):
        """(EVT values, BpS values, EVH values or None), each (3600, 3600) int16 at the cell's 1/3600 degree sample centres;
        32767 = nodata."""
        import rasterio
        from rasterio.windows import Window
        idx = (np.arange(SPD_V) + 0.5) / SPD_V
        lats = lat0 + 1 - idx
        lons = lon0 + idx
        nod = np.int16(32767)
        evt = np.full((SPD_V, SPD_V), nod, dtype=np.int16)
        bps = np.full((SPD_V, SPD_V), nod, dtype=np.int16)
        evh = np.full((SPD_V, SPD_V), nod, dtype=np.int16) if self.evh is not None else None
        H, W = self.evt.shape
        # per block of rows: project, find the pixels, read their bounding window once
        step = 400
        for r0 in range(0, SPD_V, step):
            la = lats[r0:r0 + step]
            LON, LAT = np.meshgrid(lons, la)
            x, y = self.to_albers.transform(LON, LAT)
            col = np.floor((x - self.t.c) / self.t.a).astype(np.int64)
            row = np.floor((y - self.t.f) / self.t.e).astype(np.int64)
            ok = (col >= 0) & (col < W) & (row >= 0) & (row < H)
            if not ok.any():
                continue
            c0, c1 = int(col[ok].min()), int(col[ok].max()) + 1
            rr0, rr1 = int(row[ok].min()), int(row[ok].max()) + 1
            win = Window(c0, rr0, c1 - c0, rr1 - rr0)
            ea = self.evt.read(1, window=win)
            ba = self.bps.read(1, window=win)
            rc = np.where(ok, col - c0, 0)
            rrw = np.where(ok, row - rr0, 0)
            e = np.where(ok, ea[rrw, rc], nod)
            b = np.where(ok, ba[rrw, rc], nod)
            evt[r0:r0 + len(la)] = e
            bps[r0:r0 + len(la)] = b
            if evh is not None:
                ha = self.evh.read(1, window=win)
                evh[r0:r0 + len(la)] = np.where(ok, ha[rrw, rc], nod)
        return evt, bps, evh


def classify_cell(xw: Crosswalk, evt_tab, bps_tab, evt: np.ndarray, bps: np.ndarray, pairs: dict | None = None,
                  evh: np.ndarray | None = None, evh_tab: dict | None = None, cell=None, overlays=None):
    """The uint8 class array of a cell from its EVT and BpS samples. `pairs`, if given, collects
    {(EVT value, BpS name): count}. With `evh` (existing vegetation height) and its table, existing forest whose
    mapped tree height is at least OLD_HEIGHT_M becomes the class's old-growth variant (see old_height_lut). `cell`
    (lat0, lon0) lets the rules with a box apply; `overlays` (Overlays) then re-class the samples inside their outlines."""
    off = 10000   # values run from -9999 up to a few thousand; 32767 is nodata
    # BpS value -> BpS row index (-1: unknown)
    bps_lut = np.full(20000, -1, dtype=np.int16)
    for v, r in bps_tab.items():
        if -off <= v < 20000 - off:
            bps_lut[v + off] = xw.bps_row_of(r, cell)
    bv = np.clip(bps.astype(np.int32), -off, 20000 - off - 1)
    bidx = bps_lut[bv + off]
    bidx[bps == 32767] = -1
    known_group = np.array([xw.group(i) not in UNKNOWN_GROUPS for i in range(len(xw.bps_rows))] + [False])
    # fill unknown BpS (water, nodata, barren, ice) from the nearest known one, but only where EVT has data
    unknown = ~known_group[bidx]          # bidx -1 reads the last entry (False)
    evt_ok = evt != 32767
    need = unknown & evt_ok
    if need.any() and (~unknown).any():
        from scipy import ndimage
        near = ndimage.distance_transform_edt(unknown, return_distances=False, return_indices=True)
        bidx = np.where(need, bidx[near[0], near[1]], bidx)
    # classify each distinct (EVT value, BpS row): the row (+1, so -1 is 0) packed below the EVT value, with room for
    # 65,535 rows (crosswalk-bps.csv has about 50); more would alias two rows silently, so that stops the bake instead
    kmul = 65536
    if len(xw.bps_rows) + 1 >= kmul:
        raise SystemExit(f"crosswalk-bps.csv has {len(xw.bps_rows)} rows; the vegetation key packs at most {kmul - 2}")
    key = (evt.astype(np.int64) + off) * kmul + (bidx.astype(np.int64) + 1)
    uk, inv = np.unique(key, return_inverse=True)
    cls = np.zeros(len(uk), dtype=np.uint8)
    for n, k in enumerate(uk):
        ev = int(k // kmul) - off
        bi = int(k % kmul) - 1
        if ev == 32767 or ev not in evt_tab:
            continue
        r = evt_tab[ev]
        cls[n] = xw.classify(r["EVT_NAME"], r["EVT_PHYS"], bi, cell)[0]
    out = cls[inv.reshape(evt.shape)]
    if evh is not None and evh_tab is not None and xw.old_variant:
        out = apply_old_variants(xw, out, evt, evh, evh_tab, evt_tab)
    if overlays is not None and cell is not None:
        out = overlays.apply(out, *cell)
    if pairs is not None:
        counts = np.bincount(inv.ravel(), minlength=len(uk))
        for n, k in enumerate(uk):
            ev = int(k // kmul) - off
            bi = int(k % kmul) - 1
            nm = xw.bps_rows[bi]["bps_name_re"] if bi >= 0 else ""
            pairs[(ev, bi)] = pairs.get((ev, bi), 0) + int(counts[n])
    return out


def tree_height_m(evh_tab: dict) -> dict:
    """{EVH value: tree height in metres} for the tree classes of the EVH table ('Tree Height = 35 meters', or a
    range 'Tree Height >= 50 meters' read as its lower bound); other classes are left out."""
    out = {}
    for v, r in evt_rows(evh_tab):
        name = r.get("CLASSNAMES") or r.get("EVH_NAME") or r.get("NAME") or ""
        m = re.search(r"Tree Height\D*?(\d+(?:\.\d+)?)", name, re.I)
        if m and name.lower().startswith("tree"):
            out[v] = float(m.group(1))
    return out


def evt_rows(tab: dict):
    return ((int(v), r) for v, r in tab.items())


def apply_old_variants(xw: Crosswalk, cls: np.ndarray, evt: np.ndarray, evh: np.ndarray, evh_tab: dict, evt_tab: dict):
    """Where an existing-forest sample (EVT is a tree type) stands at least OLD_HEIGHT_M tall in EVH, a class that has
    an old-growth variant gets it. Grass, shrub and agriculture never do: only forest that stands today can be old."""
    heights = tree_height_m(evh_tab)
    lut = np.zeros(20000, dtype=bool)
    for v, h in heights.items():
        if h >= OLD_HEIGHT_M and 0 <= v + 10000 < 20000:
            lut[v + 10000] = True
    tall = lut[np.clip(evh.astype(np.int32), -9999, 9999) + 10000] & (evh != 32767)
    # EVT physiognomy must be tree (the EVH tree height only means something for existing forest)
    tree_evt = np.zeros(20000, dtype=bool)
    for v, r in evt_tab.items():
        if r.get("EVT_PHYS", "").lower().startswith(("conifer", "hardwood", "tree")) and 0 <= v + 10000 < 20000:
            tree_evt[v + 10000] = True
    forest = tree_evt[np.clip(evt.astype(np.int32), -9999, 9999) + 10000] & (evt != 32767)
    sel = tall & forest
    out = cls.copy()
    for base, var in xw.old_variant.items():
        out[sel & (cls == base)] = var
    return out


# ------------------------------------------------------------------ overlays

class Overlays:
    """Outlines that re-class the samples inside them (vegetation-overlays.json): the giant sequoia groves, the Joshua tree's
    range, the fan palm oases. Each entry: name, file (under the cache folder; GeoJSON or a shapefile, lon/lat), to (a class
    key), and either from (the class keys it replaces) or except (the class keys it leaves alone: everything else is
    replaced), plus source and licence for the credits. Applied after the old-growth variants, in the file's order."""

    def __init__(self, cache_dir: Path, xw: Crosswalk, path: Path = OVERLAYS_JSON, log=print):
        import pyogrio.raw
        import shapely
        self.items = []
        if not path.exists():
            return
        for o in json.loads(path.read_text(encoding="utf-8")):
            f = Path(cache_dir) / o["file"]
            if not f.exists():
                log(f"  overlay {o['name']}: {f} not found; left out (tools/baker/README.md, 'Overlays', says where it comes from)")
                continue
            _meta, _fid, geom, _fields = pyogrio.raw.read(str(f))
            shapes = [shapely.make_valid(shapely.from_wkb(g)) for g in geom if g is not None]
            to = xw.id_of[o["to"]]
            if "from" in o:
                sel = np.zeros(256, dtype=bool)
                for k in o["from"]:
                    sel[xw.id_of[k]] = True
            else:
                sel = np.ones(256, dtype=bool)
                for k in o.get("except", []) + ["none"]:
                    sel[xw.id_of[k]] = False
            self.items.append({"name": o["name"], "shapes": shapes, "bounds": [s.bounds for s in shapes], "to": to,
                               "sel": sel, "source": o.get("source", "")})
            log(f"  overlay {o['name']}: {len(shapes)} outlines -> {o['to']}")

    def sources(self) -> list[str]:
        return [f"{it['name']}: {it['source']}" for it in self.items]

    def apply(self, cls: np.ndarray, lat0: int, lon0: int) -> np.ndarray:
        from affine import Affine
        from rasterio.features import rasterize
        out = cls
        for it in self.items:
            near = [s for s, (x0, y0, x1, y1) in zip(it["shapes"], it["bounds"])
                    if x1 >= lon0 and x0 <= lon0 + 1 and y1 >= lat0 and y0 <= lat0 + 1]
            if not near:
                continue
            t = Affine(1.0 / SPD_V, 0, lon0, 0, -1.0 / SPD_V, lat0 + 1)
            inside = rasterize([(s, 1) for s in near], out_shape=cls.shape, transform=t, fill=0, dtype="uint8").astype(bool)
            hit = inside & it["sel"][out]
            if hit.any():
                if out is cls:
                    out = cls.copy()
                out[hit] = it["to"]
        return out


# ------------------------------------------------------------------ the .rwv file

def write_rwv(path: Path, header: dict, arr: np.ndarray, level: int = 6, tile: int = TILE_V) -> int:
    """Write one cell's uint8 array (3600 x 3600 classes here; the surface step writes 10800 x 10800 in tiles of 540).
    Layout in docs/FORMAT.md. Returns the file size."""
    tps = arr.shape[0] // tile
    hdr = json.dumps(header, separators=(",", ":")).encode("utf-8")
    index_pos = 8 + len(hdr)
    data_pos = index_pos + 12 * tps * tps
    entries, blobs, pos = [], [], data_pos
    for tr in range(tps):
        for tc in range(tps):
            t = arr[tr * tile:(tr + 1) * tile, tc * tile:(tc + 1) * tile]
            if not t.any():
                entries.append((0, 0))
                continue
            b = zlib.compress(np.ascontiguousarray(t).tobytes(), level)
            entries.append((pos, len(b)))
            blobs.append(b)
            pos += len(b)
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        for off, ln in entries:
            f.write(struct.pack("<QI", off, ln))
        for b in blobs:
            f.write(b)
    tmp.replace(path)
    return pos


def read_rwv(path: Path):
    """(header, uint8 array) of an .rwv file (or another file in its layout, such as an .rws)."""
    data = Path(path).read_bytes()
    if data[:4] != MAGIC:
        raise ValueError(f"{path}: not an RWV1 file")
    (hl,) = struct.unpack_from("<I", data, 4)
    header = json.loads(data[8:8 + hl].decode("utf-8"))
    n = header["tilesPerSide"]
    ts = header["tileSize"]
    base = 8 + hl
    out = np.zeros((n * ts, n * ts), dtype=np.uint8)
    for i in range(n * n):
        off, ln = struct.unpack_from("<QI", data, base + 12 * i)
        if ln:
            tr, tc = divmod(i, n)
            out[tr * ts:(tr + 1) * ts, tc * ts:(tc + 1) * ts] = np.frombuffer(
                zlib.decompress(data[off:off + ln]), dtype=np.uint8).reshape(ts, ts)
    return header, out


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ the bake step

def bake_cells(bounds, cache_dir: Path, out_dir: Path, baked: str, log=print, replace=None, baker_version="0.3.0", only=None,
               lock_wait: float = 900):
    """Write one .rwv per 1 degree cell the bounds touch (staged as .rwv.new, then swapped in with
    `replace(src, dst, wait)` if given). Returns (coverage.json entry, list of final paths written)."""
    xw = Crosswalk()
    evt_tab, bps_tab = load_tables(cache_dir)
    overlays = Overlays(cache_dir, xw, log=log)
    use_evh = bool(xw.old_variant)
    ras = Rasters(cache_dir, evh=use_evh)
    evh_tab = {int(r["VALUE"]): r for r in source_landfire.cached_table(cache_dir, "evh")} if use_evh else None
    sources = [f"{source_landfire.SOURCE_NAME}: {source_landfire.PRODUCTS['evt']['label']} x {source_landfire.PRODUCTS['bps']['label']}"
               + (f" x {source_landfire.PRODUCTS['evh']['label']} (old growth where tree height >= {OLD_HEIGHT_M:g} m)" if use_evh else ""),
               f"crosswalk rules: crosswalk-evt.csv, crosswalk-bps.csv; classes: vegetation-classes.json (vegetation.py {VERSION})"]
    sources += overlays.sources()
    classes = {str(c["id"]): c["key"] for c in xw.classes}
    entries = []
    try:
        for lat0, lon0 in cells_in_bounds(*bounds):
            name = cell_name(lat0, lon0)
            if only is not None and name not in only:
                continue   # no elevation cell here (outside the coverage): no vegetation file either
            evt, bps, evh = ras.sample_cell(lat0, lon0)
            if (evt == 32767).all():
                log(f"  {name}: no LANDFIRE data, no vegetation file")
                continue
            arr = classify_cell(xw, evt_tab, bps_tab, evt, bps, evh=evh, evh_tab=evh_tab, cell=(lat0, lon0), overlays=overlays)
            del evt, bps, evh
            header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": SPD_V, "tileSize": TILE_V,
                      "tilesPerSide": TPS_V, "nodata": 0, "classes": classes, "sources": sources,
                      "baked": baked, "bakerVersion": baker_version}
            new = out_dir / f"{name}.rwv.new"
            size = write_rwv(new, header, arr)
            h2, back = read_rwv(new)
            if not np.array_equal(back, arr):
                raise SystemExit(f"{name}.rwv: samples differ after re-read")
            counts = np.bincount(arr.ravel(), minlength=256)
            top = ", ".join(f"{xw.name_of.get(i, i)} {counts[i] / arr.size * 100:.0f}%"
                            for i in np.argsort(counts)[::-1][:4] if counts[i])
            log(f"  wrote {name}.rwv: {size / 1e6:.2f} MB, re-read OK; top classes: {top}")
            entries.append({"name": name, "bytes": size, "sha256": sha256_file(new)})
            if replace:
                replace(new, out_dir / f"{name}.rwv", lock_wait)
    finally:
        ras.close()               # the LANDFIRE clips must not stay locked (Windows)
    return {"cells": entries, "classes": len(xw.classes), "samplesPerDegree": SPD_V}


# ------------------------------------------------------------------ audit tools

def _scan_pairs(cache_dir: Path):
    """{(EVT value, BpS value): samples} over all of Oregon, kept in the cache."""
    p = source_landfire.cache_subdir(cache_dir) / f"pairs-{region.tag()}.json"
    clips = [source_landfire.clip_path(cache_dir, k) for k in source_landfire.BASE_KEYS]
    # the scan is only valid for the clips it was made from: a newer clip (another box or release) means scan again
    if p.exists() and all(not c.exists() or c.stat().st_mtime <= p.stat().st_mtime for c in clips):
        return {(e, b): n for e, b, n in json.loads(p.read_text())}
    import rasterio
    paths = source_landfire.prepare(cache_dir)
    cnt = {}
    with rasterio.open(paths["evt"]) as e, rasterio.open(paths["bps"]) as b:
        for r in range(0, e.height, 1024):
            w = rasterio.windows.Window(0, r, e.width, min(1024, e.height - r))
            k = (e.read(1, window=w).astype(np.int64) + 40000) * 100000 + (b.read(1, window=w).astype(np.int64) + 40000)
            u, n = np.unique(k, return_counts=True)
            for x, y in zip(u.tolist(), n.tolist()):
                cnt[x] = cnt.get(x, 0) + y
    rows = [((k // 100000) - 40000, (k % 100000) - 40000, n) for k, n in cnt.items()]
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows))
    tmp.replace(p)
    return {(e, b): n for e, b, n in rows}


def expand(cache_dir: Path):
    """Write vegetation-crosswalk-oregon.csv: every EVT x BpS pair that occurs in Oregon with its class, the rule
    used and its area. The BpS fill (water, nodata and the like take the nearest mapped BpS) is not applied here, so
    pairs with an unknown BpS show the class without it."""
    xw = Crosswalk()
    evt_tab, bps_tab = load_tables(cache_dir)
    pairs = _scan_pairs(cache_dir)
    rows = {}
    for (ev, bv), n in pairs.items():
        if ev not in evt_tab or ev == 32767:
            continue
        er = evt_tab[ev]
        br = bps_tab.get(bv)
        bname = br["BPS_NAME"] if br else ""
        bi = xw.bps_row_of(br) if br else -1
        cid, rule = xw.classify(er["EVT_NAME"], er["EVT_PHYS"], bi)
        k = (ev, bname)
        if k in rows:
            rows[k][5] += n * 0.0009
        else:
            rows[k] = [ev, er["EVT_NAME"], bname, xw.group(bi), xw.name_of.get(cid, "none"), n * 0.0009, rule + 2]
    with open(EXPANDED_CSV, "w", newline="", encoding="utf-8") as f:
        f.write("# Every LANDFIRE EVT x BpS pair in Oregon and the class it gets (generated by `vegetation.py expand`; do not edit).\n")
        f.write("# evt_rule is the line number in crosswalk-evt.csv of the rule used; km2 is the area in Oregon.\n")
        w = csv.writer(f)
        w.writerow(["evt_value", "evt_name", "bps_name", "bps_group", "class", "km2", "evt_rule"])
        for r in sorted(rows.values(), key=lambda r: (r[0], -r[5])):
            w.writerow([r[0], r[1], r[2], r[3], r[4], f"{r[5]:.2f}", r[6]])
    print(f"wrote {EXPANDED_CSV.name}: {len(rows)} pairs")


def _scan_tall(cache_dir: Path):
    """{(EVT value, BpS value): samples of existing forest mapped at least OLD_HEIGHT_M tall (EVH)} over Oregon, cached.
    Needs the EVH clip (source_landfire.prepare(keys=('evh',)))."""
    p = source_landfire.cache_subdir(cache_dir) / f"pairs-tall-{region.tag()}.json"
    clips = [source_landfire.clip_path(cache_dir, k) for k in ("evt", "bps", "evh")]
    if p.exists():
        d = json.loads(p.read_text())
        if d.get("height") == OLD_HEIGHT_M and all(c.stat().st_mtime <= p.stat().st_mtime for c in clips if c.exists()):
            return {(e, b): n for e, b, n in d["rows"]}
    import rasterio
    paths = source_landfire.prepare(cache_dir, keys=("evt", "bps", "evh"))
    evh_tab = {int(r["VALUE"]): r for r in source_landfire.cached_table(cache_dir, "evh")}
    evt_tab, _ = load_tables(cache_dir)
    heights = tree_height_m(evh_tab)
    tall_vals = np.array([v for v, h in heights.items() if h >= OLD_HEIGHT_M], dtype=np.int64)
    cnt = {}
    with rasterio.open(paths["evt"]) as e, rasterio.open(paths["bps"]) as b, rasterio.open(paths["evh"]) as h:
        for r in range(0, e.height, 1024):
            w = rasterio.windows.Window(0, r, e.width, min(1024, e.height - r))
            hh = h.read(1, window=w).astype(np.int64)
            sel = np.isin(hh, tall_vals)
            if not sel.any():
                continue
            k = (e.read(1, window=w).astype(np.int64)[sel] + 40000) * 100000 + (b.read(1, window=w).astype(np.int64)[sel] + 40000)
            u, n = np.unique(k, return_counts=True)
            for x, y in zip(u.tolist(), n.tolist()):
                cnt[x] = cnt.get(x, 0) + y
    rows = [((k // 100000) - 40000, (k % 100000) - 40000, n) for k, n in cnt.items()]
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"height": OLD_HEIGHT_M, "rows": rows}))
    tmp.replace(p)
    return {(e, b): n for e, b, n in rows}


def stats(cache_dir: Path, old: bool = False):
    """Area of each class over Oregon, before the BpS fill. With old=True, existing forest mapped tall (EVH) is moved to
    its class's old-growth variant, as the bake does (needs the EVH clip)."""
    xw = Crosswalk()
    evt_tab, bps_tab = load_tables(cache_dir)
    area = {}
    tall = _scan_tall(cache_dir) if old and xw.old_variant else {}
    for (ev, bv), n in _scan_pairs(cache_dir).items():
        if ev == 32767 or ev not in evt_tab:
            continue
        er = evt_tab[ev]
        br = bps_tab.get(bv)
        bi = xw.bps_row_of(br) if br else -1
        cid, _ = xw.classify(er["EVT_NAME"], er["EVT_PHYS"], bi)
        nt = tall.get((ev, bv), 0)
        if nt and cid in xw.old_variant and er["EVT_PHYS"].lower().startswith(("conifer", "hardwood", "tree")):
            var = xw.old_variant[cid]
            area[var] = area.get(var, 0) + nt * 0.0009
            n -= nt
        area[cid] = area.get(cid, 0) + n * 0.0009
    tot = sum(area.values())
    for cid, a in sorted(area.items(), key=lambda kv: -kv[1]):
        print(f"{cid:3d} {xw.name_of.get(cid, 'none'):28s} {a:9.0f} km2 {a / tot * 100:5.1f} %")


if __name__ == "__main__":
    import source_3dep
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    cache = source_3dep.default_cache_dir()
    if cmd == "expand":
        expand(cache)
    elif cmd == "stats":
        stats(cache, old="--old" in sys.argv)
    else:
        print(__doc__)
