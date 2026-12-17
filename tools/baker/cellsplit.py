"""Per-cell feature files: the water lines, water points, roads and buildings of a bake, one file per 1° cell.

    python tools/baker/cellsplit.py split [DIR] [--out OUT] [--keep-whole]
    python tools/baker/cellsplit.py check [DIR]

The whole-bake files (water-lines.rwl, water-points.rwp, roads.rwr, buildings.rwb; format 1) are cut into
<cell>.rwl, <cell>.rwp, <cell>.rwr and <cell>.rwb (format 2, docs/FORMAT.md "Per-cell feature files"). Nothing is
clipped: a feature goes, whole, into every cell its bounding box touches, and carries its feature id (its place in the
whole file). The mod reads any set of these files merged by id, each feature once, so a world gets exactly the sequence
of features the whole file gives it, as long as the cells under its map are installed. No network.

`split` works in place by default (DIR, default the baker's output folder): it writes the cell files, points
coverage.json at them (keeping the first coverage.json.bak) and removes the whole files unless --keep-whole. With --out
it writes the cell files and an updated coverage.json into OUT and leaves DIR as it is. `check` reads the cell files
of DIR back and compares them with the whole files when those are there.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from grid import cell_name  # noqa: E402

CELL_FORMAT = 2
RECORDS = "uint32 feature id (its place in the whole bake's file), uint32 length, then the format 1 record"
_CELL_RE = re.compile(r"^[ns]\d{2}[ew]\d{3}$", re.I)
_IDLEN = struct.Struct("<II")


@dataclass(frozen=True)
class Kind:
    key: str          # coverage.json key
    whole: str        # the whole bake's file
    ext: str          # the per-cell files' extension
    magic: bytes
    head: int         # bytes before the vertices (the vertex count is the first uint32); 0 for fixed records
    vsize: int        # bytes per vertex (lat and lon float64 first)
    fixed: int = 0    # size of a fixed record (points), lat at byte 4, lon at byte 12


KINDS = {
    "waterLines": Kind("waterLines", "water-lines.rwl", ".rwl", b"RWL1", 16, 20),
    "waterPoints": Kind("waterPoints", "water-points.rwp", ".rwp", b"RWP1", 0, 0, fixed=24),
    "roads": Kind("roads", "roads.rwr", ".rwr", b"RWR1", 12, 20),
    "buildings": Kind("buildings", "buildings.rwb", ".rwb", b"RWB1", 12, 16),
}


def _replace(src: Path | None, dst: Path) -> None:
    """os.replace, or delete dst when src is None (bake.py passes its own, which waits for a file a game holds open)."""
    if src is None:
        dst.unlink()
    else:
        os.replace(src, dst)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _header(data: bytes, magic: bytes, path) -> tuple[dict, int]:
    if data[:4] != magic:
        raise ValueError(f"{path}: not an {magic.decode()} file")
    (hlen,) = struct.unpack_from("<I", data, 4)
    return json.loads(data[8:8 + hlen].decode("utf-8")), 8 + hlen


def read_whole(path: Path, kind: Kind):
    """A whole-bake file: (header, records as bytes, boxes as an (N, 4) array of lat min, lat max, lon min, lon max)."""
    data = Path(path).read_bytes()
    header, pos = _header(data, kind.magic, path)
    if header.get("format", 1) != 1:
        raise ValueError(f"{path}: format {header.get('format')}, not a whole-bake file (format 1)")
    recs, boxes = [], []
    if kind.fixed:
        n = (len(data) - pos) // kind.fixed
        a = np.frombuffer(data, dtype=np.dtype({"names": ["lat", "lon"], "formats": ["<f8", "<f8"],
                                                "offsets": [4, 12], "itemsize": kind.fixed}), count=n, offset=pos)
        for i in range(n):
            recs.append(data[pos + i * kind.fixed: pos + (i + 1) * kind.fixed])
        boxes = np.stack([a["lat"], a["lat"], a["lon"], a["lon"]], axis=1) if n else np.zeros((0, 4))
        if pos + n * kind.fixed != len(data):
            raise ValueError(f"{path}: {len(data) - pos - n * kind.fixed} trailing bytes")
        return header, recs, boxes
    vt = np.dtype({"names": ["lat", "lon"], "formats": ["<f8", "<f8"], "offsets": [0, 8], "itemsize": kind.vsize})
    out = []
    while pos < len(data):
        (n,) = struct.unpack_from("<I", data, pos)
        end = pos + kind.head + n * kind.vsize
        if end > len(data):
            raise ValueError(f"{path}: record {len(recs)} runs past the end of the file")
        v = np.frombuffer(data, dtype=vt, count=n, offset=pos + kind.head)
        recs.append(data[pos:end])
        out.append((v["lat"].min(), v["lat"].max(), v["lon"].min(), v["lon"].max()) if n else (np.nan,) * 4)
        pos = end
    if "count" in header and header["count"] != len(recs):
        raise ValueError(f"{path}: header says {header['count']} records, the file has {len(recs)}")
    return header, recs, np.array(out, dtype=np.float64).reshape(-1, 4)


def cells_of_box(box) -> list[tuple[int, int]]:
    """Every 1° cell (lat0, lon0) a bounding box touches."""
    s, n, w, e = box
    if not np.isfinite(box).all():
        return []
    return [(la, lo) for la in range(math.floor(s), math.floor(n) + 1) for lo in range(math.floor(w), math.floor(e) + 1)]


def _write_cell_file(path: Path, kind: Kind, header: dict, items) -> int:
    hdr = json.dumps(header, separators=(",", ":")).encode("utf-8")
    with open(path, "wb") as f:
        f.write(kind.magic)
        f.write(struct.pack("<I", len(hdr)))
        f.write(hdr)
        for fid, rec in items:
            f.write(_IDLEN.pack(fid, len(rec)))
            f.write(rec)
        return f.tell()


def cell_files(folder: Path, kind: Kind) -> list[Path]:
    """The per-cell files of a kind in a folder, by name."""
    return sorted((p for p in Path(folder).glob("*" + kind.ext) if _CELL_RE.match(p.stem) and p.suffix.lower() == kind.ext),
                  key=lambda p: p.name.lower())


def split_kind(src: Path, out_dir: Path, kind: Kind, baker_version: str | None = None, replace=_replace, log=print) -> dict:
    """Cuts one whole-bake file into per-cell files in out_dir (staged as .new, then swapped in) and removes that kind's
    cell files left from an earlier bake. Returns its coverage.json entry."""
    header, recs, boxes = read_whole(src, kind)
    bake_id = sha256_file(src)[:16]
    by_cell: dict[tuple[int, int], list[int]] = {}
    for i, box in enumerate(boxes):
        for c in cells_of_box(box):
            by_cell.setdefault(c, []).append(i)
    extra = {}
    if kind.key == "waterLines":
        # whether the bake marks lake paths (flag bit 3) at all: the mod reads level paths differently without it, and a
        # cell may hold none of them
        extra["lakeMarks"] = any(struct.unpack_from("<I", r, 12)[0] & 8 for r in recs)
    entries = []
    staged = []
    for (lat0, lon0) in sorted(by_cell, key=lambda c: cell_name(*c)):
        ids = by_cell[(lat0, lon0)]
        name = cell_name(lat0, lon0)
        h = dict(header)
        h.update({"format": CELL_FORMAT, "cell": name, "lat0": lat0, "lon0": lon0, "count": len(ids), "total": len(recs),
                  "bakeId": bake_id, "records": RECORDS, **extra})
        if baker_version:
            h["bakerVersion"] = baker_version
        tmp = out_dir / f"{name}{kind.ext}.new"
        size = _write_cell_file(tmp, kind, h, ((i, recs[i]) for i in ids))
        staged.append((tmp, out_dir / f"{name}{kind.ext}"))
        entries.append({"name": name, "bytes": size, "sha256": sha256_file(tmp), "count": len(ids)})
    for tmp, dst in staged:
        replace(tmp, dst)
    keep = {e["name"] for e in entries}
    for old in cell_files(out_dir, kind):
        if old.stem not in keep:
            log(f"  removing stale {old.name}")
            replace(None, old)
    copies = sum(e["count"] for e in entries)
    log(f"  {src.name}: {len(recs)} records into {len(entries)} cell file(s) ({copies - len(recs)} extra copies across cell edges)")
    entry = {"format": CELL_FORMAT, "count": len(recs), "bakeId": bake_id, "cells": entries}
    for k in ("licence", "attribution"):
        if k in header:
            entry[k] = header[k]
    return entry


def split_folder(folder: Path, out_dir: Path | None = None, keep_whole: bool = False, baker_version: str | None = None,
                 replace=None, stale_without_whole: bool = False, log=print,
                 keep_cells_of: set | None = None) -> dict:
    """Splits every whole-bake feature file in a folder. Returns {coverage key: entry} for the kinds split. Kinds with no
    whole file keep their cell files, unless stale_without_whole (a fresh bake that left the kind out); kinds named in
    keep_cells_of (a resumed bake whose earlier run split them and removed the whole file) always keep them."""
    folder = Path(folder)
    out_dir = Path(out_dir or folder)
    out_dir.mkdir(parents=True, exist_ok=True)
    rep = replace or _replace
    result = {}
    for kind in KINDS.values():
        src = folder / kind.whole
        if not src.exists():
            if stale_without_whole and kind.key not in (keep_cells_of or ()):
                for old in cell_files(out_dir, kind):
                    log(f"  removing stale {old.name}")
                    rep(None, old)
            continue
        result[kind.key] = split_kind(src, out_dir, kind, baker_version, rep, log)
        if out_dir == folder and not keep_whole:
            rep(None, src)
    return result


def read_cells(folder: Path, kind: Kind, cells: set[str] | None = None):
    """The per-cell files of a kind (all, or those of the named cells) merged as the mod merges them: by feature id, each
    feature once. Returns (headers, [(id, record bytes)]). Raises if one feature differs between two files."""
    headers, merged = [], {}
    for p in cell_files(folder, kind):
        if cells is not None and p.stem.lower() not in cells:
            continue
        data = p.read_bytes()
        h, pos = _header(data, kind.magic, p)
        if h.get("format") != CELL_FORMAT:
            raise ValueError(f"{p}: format {h.get('format')}, not a cell file")
        headers.append(h)
        last = -1
        while pos < len(data):
            fid, n = _IDLEN.unpack_from(data, pos)
            rec = data[pos + 8:pos + 8 + n]
            if len(rec) != n:
                raise ValueError(f"{p}: record {fid} runs past the end of the file")
            if fid <= last:
                raise ValueError(f"{p}: feature ids out of order")
            last = fid
            if fid in merged and merged[fid] != rec:
                raise ValueError(f"{p}: feature {fid} differs from another cell's copy")
            merged[fid] = rec
            pos += 8 + n
    return headers, sorted(merged.items())


def update_coverage(folder: Path, out_dir: Path, entries: dict, log=print) -> None:
    """Points coverage.json (DIR's, written to OUT) at the cell files; the first coverage.json.bak is kept in place."""
    src = Path(folder) / "coverage.json"
    if not src.exists():
        log("  no coverage.json to update")
        return
    cov = json.loads(src.read_text())
    cov.update(entries)
    dst = Path(out_dir) / "coverage.json"
    if dst == src and not (Path(folder) / "coverage.json.bak").exists():
        shutil.copyfile(src, Path(folder) / "coverage.json.bak")
    tmp = dst.with_suffix(".json.new")
    tmp.write_text(json.dumps(cov, indent=2))
    os.replace(tmp, dst)
    log(f"  wrote {dst}")


def default_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "VintagestoryData" / "ModData" / "realworld" / "cells"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("split", help="cut the whole-bake feature files into per-cell files")
    sp.add_argument("dir", nargs="?", type=Path, default=None, help=f"bake folder (default {default_dir()})")
    sp.add_argument("--out", type=Path, default=None, help="write the cell files and coverage.json here instead")
    sp.add_argument("--keep-whole", action="store_true", help="in place: keep the whole files (the mod reads the cell files)")
    cp = sub.add_parser("check", help="read the cell files back and compare them with the whole files")
    cp.add_argument("dir", nargs="?", type=Path, default=None)
    a = ap.parse_args(argv)
    folder = a.dir or default_dir()
    if a.cmd == "split":
        out = a.out or folder
        entries = split_folder(folder, out, keep_whole=a.keep_whole)
        if not entries:
            print("no whole-bake feature files to split (already split?)")
            return
        update_coverage(folder, out, entries)
        return
    ok = True
    for kind in KINDS.values():
        files = cell_files(folder, kind)
        if not files:
            continue
        _, merged = read_cells(folder, kind)
        msg = f"{kind.key}: {len(files)} cell file(s), {len(merged)} features"
        if (folder / kind.whole).exists():
            _, recs, _ = read_whole(folder / kind.whole, kind)
            same = [r for _, r in merged] == recs and [i for i, _ in merged] == list(range(len(recs)))
            msg += f"; the whole file has {len(recs)}: {'identical' if same else 'DIFFERENT'}"
            ok &= same
        print(msg)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
