"""Reader and writer for Real World data cells (.rwc, format 1; docs/FORMAT.md).

Layout (little-endian):
    b"RWC1" | uint32 header length | header JSON (UTF-8)
    | tile index: per layer, tilesPerSide^2 x (uint64 offset, uint32 length), packed
    | zlib tile data
"""
from __future__ import annotations

import json
import math
import struct
import zlib
from pathlib import Path

import numpy as np

MAGIC = b"RWC1"
_INDEX_ENTRY = struct.Struct("<QI")  # 12 bytes, no padding


# --------------------------------------------------------------------- writer

def write_cell(path: Path, header: dict, layers: dict[str, np.ndarray],
               level: int = 6, precompressed: dict | None = None) -> int:
    """Write one cell. `layers` maps layer name -> (spd, spd) array already in
    the layer's stored type. `precompressed` may hold {(layer name, tr, tc): zlib
    bytes, or None for an empty tile}. Returns the file size."""
    ts = header["tileSize"]
    tps = header["tilesPerSide"]
    hdr = json.dumps(header, separators=(",", ":")).encode("utf-8")
    index_pos = 8 + len(hdr)
    data_pos = index_pos + _INDEX_ENTRY.size * tps * tps * len(header["layers"])
    blobs = []
    entries = []
    pos = data_pos
    for layer in header["layers"]:
        arr = layers[layer["name"]]
        dtype = np.dtype(layer["type"]).newbyteorder("<")
        nodata = layer["nodata"]
        for tr in range(tps):
            for tc in range(tps):
                if precompressed is not None:
                    blob = precompressed[(layer["name"], tr, tc)]
                else:
                    t = arr[tr * ts:(tr + 1) * ts, tc * ts:(tc + 1) * ts]
                    blob = None if np.all(t == nodata) else zlib.compress(
                        np.ascontiguousarray(t, dtype=dtype).tobytes(), level)
                if blob is None:
                    entries.append((0, 0))
                    continue
                entries.append((pos, len(blob)))
                blobs.append(blob)
                pos += len(blob)
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        for off, ln in entries:
            f.write(_INDEX_ENTRY.pack(off, ln))
        assert f.tell() == data_pos
        for b in blobs:
            f.write(b)
    tmp.replace(path)
    return pos


# --------------------------------------------------------------------- tile encodings

def delta2_encode(t: np.ndarray) -> np.ndarray:
    """A tile's "delta2" encoding (FORMAT.md "Tile encodings"): differences along each row (the first value kept), then
    down each column (the first row kept), in 16-bit wrapping arithmetic."""
    a = t.astype(np.int64)
    a = np.diff(a, axis=1, prepend=0)
    a = np.diff(a, axis=0, prepend=0)
    return (((a + 32768) % 65536) - 32768).astype(np.int16)


def delta2_decode(t: np.ndarray) -> np.ndarray:
    """The inverse of delta2_encode: sums down each column, then along each row, wrapping at 16 bits."""
    a = np.cumsum(t.astype(np.int64), axis=0)
    a = np.cumsum(a, axis=1)
    return (((a + 32768) % 65536) - 32768).astype(np.int16)


# --------------------------------------------------------------------- reader

class Cell:
    """A cell file opened for reading. Tiles are read lazily and cached."""

    def __init__(self, path):
        self.path = Path(path)
        self._f = open(self.path, "rb")
        try:
            self._read_header(path)
        except BaseException:
            self._f.close()                  # a damaged file must not stay locked (Windows)
            raise

    def _read_header(self, path):
        if self._f.read(4) != MAGIC:
            raise ValueError(f"{path}: not an RWC1 file")
        (hlen,) = struct.unpack("<I", self._f.read(4))
        self.header = json.loads(self._f.read(hlen).decode("utf-8"))
        h = self.header
        if h.get("format") != 1:
            raise ValueError(f"{path}: unsupported format {h.get('format')}")
        self.lat0, self.lon0 = h["lat0"], h["lon0"]
        self.spd, self.ts, self.tps = h["samplesPerDegree"], h["tileSize"], h["tilesPerSide"]
        n = self.tps * self.tps
        raw = self._f.read(_INDEX_ENTRY.size * n * len(h["layers"]))
        self.layers = {}
        for k, layer in enumerate(h["layers"]):
            ents = [_INDEX_ENTRY.unpack_from(raw, (k * n + t) * _INDEX_ENTRY.size)
                    for t in range(n)]
            self.layers[layer["name"]] = (layer, ents)
        self._cache: dict = {}

    def close(self):
        self._f.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def tile_raw(self, tr: int, tc: int, layer: str = "elev") -> np.ndarray:
        """Stored values of one tile, (tileSize, tileSize)."""
        key = (layer, tr, tc)
        if key in self._cache:
            return self._cache[key]
        meta, ents = self.layers[layer]
        off, ln = ents[tr * self.tps + tc]
        dtype = np.dtype(meta["type"]).newbyteorder("<")
        if ln == 0:
            t = np.full((self.ts, self.ts), meta["nodata"], dtype=dtype)
        else:
            self._f.seek(off)
            t = np.frombuffer(zlib.decompress(self._f.read(ln)), dtype=dtype)
            t = t.reshape(self.ts, self.ts)
            if meta.get("encoding") == "delta2":
                t = delta2_decode(t)
        if len(self._cache) > 64:
            self._cache.clear()
        self._cache[key] = t
        return t

    def read_all_raw(self, layer: str = "elev") -> np.ndarray:
        meta, _ = self.layers[layer]
        out = np.empty((self.spd, self.spd), dtype=np.dtype(meta["type"]))
        for tr in range(self.tps):
            for tc in range(self.tps):
                out[tr * self.ts:(tr + 1) * self.ts,
                    tc * self.ts:(tc + 1) * self.ts] = self.tile_raw(tr, tc, layer)
        return out

    def raw_at(self, i: int, j: int, layer: str = "elev"):
        return self.tile_raw(i // self.ts, j // self.ts, layer)[i % self.ts, j % self.ts]

    def value_at(self, i: int, j: int, layer: str = "elev"):
        """Real value of sample (i, j) in this cell, or None if nodata."""
        meta, _ = self.layers[layer]
        v = int(self.raw_at(i, j, layer))
        if v == meta["nodata"]:
            return None
        return v * meta["scale"] + meta["offset"]

    def index_of(self, lat: float, lon: float) -> tuple[int, int]:
        # by the global index (FORMAT.md: I = floor((90 - lat) * spd)), as the mod reads it: an exact whole-degree
        # latitude is row 0 of the cell to its south, and no float rounding can put a point between two cells
        i = math.floor((90.0 - lat) * self.spd) - (89 - self.lat0) * self.spd
        j = math.floor((lon + 180.0) * self.spd) - (self.lon0 + 180) * self.spd
        if not (0 <= i < self.spd and 0 <= j < self.spd):
            raise ValueError(f"{lat}, {lon} is outside cell {self.path.name}")
        return i, j

    def sample(self, lat: float, lon: float, layer: str = "elev", bilinear: bool = True):
        """Value at lat/lon: the nearest sample, or bilinear between the four
        surrounding sample centres (only within this cell). None if nodata."""
        if not bilinear:
            return self.value_at(*self.index_of(lat, lon), layer)
        y = (self.lat0 + 1 - lat) * self.spd - 0.5
        x = (lon - self.lon0) * self.spd - 0.5
        i0, j0 = math.floor(y), math.floor(x)
        fy, fx = y - i0, x - j0
        i0 = min(max(i0, 0), self.spd - 2)
        j0 = min(max(j0, 0), self.spd - 2)
        fy, fx = min(max(fy, 0.0), 1.0), min(max(fx, 0.0), 1.0)
        v = [[self.value_at(i0 + a, j0 + b, layer) for b in (0, 1)] for a in (0, 1)]
        if any(x is None for r in v for x in r):
            return self.value_at(*self.index_of(lat, lon), layer)
        top = v[0][0] * (1 - fx) + v[0][1] * fx
        bot = v[1][0] * (1 - fx) + v[1][1] * fx
        return top * (1 - fy) + bot * fy


SPD_CELL = 10800   # samples per degree of the .rwc cells (FORMAT.md)


class CellStore:
    """All cells in a folder; sample anywhere by lat/lon."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self._open: dict[str, Cell | None] = {}

    def cell_for(self, lat: float, lon: float):
        # the cell holding the sample at the global index (FORMAT.md "Cells tile without overlap"), not floor(lat):
        # 45.0 exactly is row 0 of n44, as in the mod's reader
        lat0 = 89 - math.floor((90.0 - lat) * SPD_CELL) // SPD_CELL
        lon0 = math.floor((lon + 180.0) * SPD_CELL) // SPD_CELL - 180
        ns, ew = ("n" if lat0 >= 0 else "s"), ("e" if lon0 >= 0 else "w")
        name = f"{ns}{abs(lat0):02d}{ew}{abs(lon0):03d}"
        if name not in self._open:
            p = self.folder / f"{name}.rwc"
            self._open[name] = Cell(p) if p.exists() else None
        return self._open[name]

    def sample(self, lat, lon, layer="elev", bilinear=True):
        c = self.cell_for(lat, lon)
        return None if c is None else c.sample(lat, lon, layer, bilinear)

    def close(self):
        for c in self._open.values():
            if c is not None:
                c.close()


# ------------------------------------------------------------ water lines

_LINE_HEAD = struct.Struct("<IffI")          # n, width, depth, flags (16 bytes)
LINE_VERTEX = np.dtype([("lat", "<f8"), ("lon", "<f8"), ("surface", "<f4")])  # 20 bytes


def read_lines(path):
    """Read water-lines.rwl. Returns (header dict, list of records); each record
    is a dict with width, depth, flags and a structured vertex array."""
    data = Path(path).read_bytes()
    if data[:4] != b"RWL1":
        raise ValueError(f"{path}: not an RWL1 file")
    (hlen,) = struct.unpack_from("<I", data, 4)
    header = json.loads(data[8:8 + hlen].decode("utf-8"))
    pos = 8 + hlen
    recs = []
    for _ in range(header["count"]):
        n, w, d, flags = _LINE_HEAD.unpack_from(data, pos)
        pos += _LINE_HEAD.size
        v = np.frombuffer(data, dtype=LINE_VERTEX, count=n, offset=pos)
        pos += n * LINE_VERTEX.itemsize
        recs.append({"width": w, "depth": d, "flags": flags, "v": v})
    if pos != len(data):
        raise ValueError(f"{path}: {len(data) - pos} trailing bytes")
    return header, recs
