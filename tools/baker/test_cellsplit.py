"""Offline tests for the per-cell feature files (cellsplit.py) and the data release packaging (tools/release).

    python tools/baker/test_cellsplit.py [--live DIR]

Synthetic files cover features across cell edges (and corners), points on a cell's edge, south and east cells and an
empty file. --live (default: the baker's output folder, when it holds whole-bake files) also splits a real bake into a
temporary folder, never touching DIR, and checks that the cell files merged give exactly the whole file's records, and
that any set of cells holds every feature with a vertex in one of them, in the whole file's order. No network.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "release"))

import cellsplit  # noqa: E402
from grid import cell_name  # noqa: E402

K = cellsplit.KINDS


def _write(path: Path, kind: cellsplit.Kind, header: dict, recs: list[bytes]) -> None:
    hdr = json.dumps(header).encode()
    with open(path, "wb") as f:
        f.write(kind.magic + struct.pack("<I", len(hdr)) + hdr + b"".join(recs))


def _line(pts, width=2.0, depth=1.0, flags=0) -> bytes:
    return struct.pack("<IffI", len(pts), width, depth, flags) + b"".join(struct.pack("<ddf", la, lo, 5.0) for la, lo in pts)


def _road(pts, cls=3) -> bytes:
    return struct.pack("<IBBHf", len(pts), cls, 0, 0, 6.0) + b"".join(struct.pack("<ddf", la, lo, 5.0) for la, lo in pts)


def _building(pts) -> bytes:
    return struct.pack("<IBBHf", len(pts), 0, 1, 0, 0.0) + b"".join(struct.pack("<dd", la, lo) for la, lo in pts)


def _point(la, lo, kind=0) -> bytes:
    return struct.pack("<BBHddf", kind, 0, 0, la, lo, 3.0)


def synthetic(folder: Path) -> dict[str, list[bytes]]:
    rng = random.Random(7)
    lines = [_line([(44.5, -123.5), (44.6, -123.4)]),
             _line([(44.99, -123.01), (45.01, -122.99)], flags=10),            # across a corner: four cells
             _line([(43.2, -124.9), (44.8, -124.1), (44.9, -123.2)]),           # three cells along, a fourth in its box
             _line([(-0.5, 0.5), (0.5, -0.5)])]                                  # south and east cells
    lines += [_line([(44 + rng.random(), -124 + rng.random()) for _ in range(rng.randint(2, 6))]) for _ in range(200)]
    roads = [_road([(45.0, -123.5), (44.999, -123.5)]), _road([(44.2, -123.000001), (44.2, -122.999999)], cls=10)]
    roads += [_road([(43 + 2 * rng.random(), -125 + 2 * rng.random()) for _ in range(3)]) for _ in range(100)]
    blds = [_building([(44.0, -123.0), (44.0001, -123.0), (44.0001, -122.9999)]),
            _building([(44.5, -123.5), (44.5001, -123.5), (44.5001, -123.4999), (44.5, -123.4999)])]
    pts = [_point(45.0, -123.0), _point(44.9999999, -123.0000001, 1), _point(44.5, -123.5)]
    _write(folder / "water-lines.rwl", K["waterLines"], {"format": 1, "count": len(lines), "sources": ["test"]}, lines)
    _write(folder / "roads.rwr", K["roads"], {"format": 1, "count": len(roads), "licence": "ODbL-1.0", "attribution": "test"}, roads)
    _write(folder / "buildings.rwb", K["buildings"], {"format": 1, "count": len(blds)}, blds)
    _write(folder / "water-points.rwp", K["waterPoints"], {"format": 1, "count": len(pts), "kinds": ["waterfall", "rapids"]}, pts)
    return {"waterLines": lines, "roads": roads, "buildings": blds, "waterPoints": pts}


def vertex_cells(kind: cellsplit.Kind, rec: bytes) -> set[str]:
    """The cells a record's vertices lie in."""
    if kind.fixed:
        la, lo = struct.unpack_from("<dd", rec, 4)
        return {cell_name(math.floor(la), math.floor(lo))}
    (n,) = struct.unpack_from("<I", rec, 0)
    out = set()
    for i in range(n):
        la, lo = struct.unpack_from("<dd", rec, kind.head + i * kind.vsize)
        out.add(cell_name(math.floor(la), math.floor(lo)))
    return out


def check_folder(src: Path, out: Path, subsets: int = 20) -> list[str]:
    """Splits src's whole files into out and checks the cell files. Returns the kinds checked."""
    entries = cellsplit.split_folder(src, out, log=lambda m: None)
    assert (src / "water-lines.rwl").exists() or "waterLines" not in entries, "the source folder must not change"
    for key, entry in entries.items():
        kind = K[key]
        header, recs, boxes = cellsplit.read_whole(src / kind.whole, kind)
        files = cellsplit.cell_files(out, kind)
        assert {f.stem for f in files} == {c["name"] for c in entry["cells"]}, key
        for c in entry["cells"]:
            assert (out / f"{c['name']}{kind.ext}").stat().st_size == c["bytes"], key
        # 1. all cells together: exactly the whole file, in its order
        headers, merged = cellsplit.read_cells(out, kind)
        assert [i for i, _ in merged] == list(range(len(recs))), f"{key}: ids are not 0..N-1"
        assert [r for _, r in merged] == recs, f"{key}: records differ from the whole file"
        for h in headers:
            assert h["format"] == 2 and h["total"] == len(recs) and h["bakeId"] == entry["bakeId"], key
            for k, v in header.items():
                if k not in ("format", "count"):
                    assert h[k] == v, f"{key}: header field {k} not carried"
        # 2. each feature is in every cell its box touches, and only there
        where: dict[int, set[str]] = {}
        for f in files:
            _, m = cellsplit.read_cells(out, kind, {f.stem.lower()})
            for i, _ in m:
                where.setdefault(i, set()).add(f.stem.lower())
        for i, box in enumerate(boxes):
            want = {cell_name(*c) for c in cellsplit.cells_of_box(box)}
            assert where.get(i, set()) == want, f"{key}: feature {i} in {where.get(i)}, its box touches {want}"
        # 3. any set of cells holds every feature with a vertex in one of them (all a world inside them reads), in order
        names = [f.stem.lower() for f in files]
        rng = random.Random(len(recs))
        sets = [{n} for n in names] + [set(rng.sample(names, rng.randint(1, len(names)))) for _ in range(subsets)]
        for cells in sets:
            _, m = cellsplit.read_cells(out, kind, cells)
            ids = [i for i, _ in m]
            assert ids == sorted(ids), key
            have = set(ids)
            for i, r in enumerate(recs):
                if vertex_cells(kind, r) & cells:
                    assert i in have, f"{key}: feature {i} has a vertex in {cells} but is not in their files"
            for i, r in m:
                assert r == recs[i], key
        if key == "waterLines":
            marks = any(struct.unpack_from("<I", r, 12)[0] & 8 for r in recs)
            assert all(h["lakeMarks"] == marks for h in headers), "lakeMarks"
    return sorted(entries)


def test_synthetic():
    with tempfile.TemporaryDirectory() as t:
        src, out = Path(t) / "src", Path(t) / "out"
        src.mkdir()
        synthetic(src)
        kinds = check_folder(src, out)
        assert kinds == ["buildings", "roads", "waterLines", "waterPoints"], kinds
        names = {f.name for f in out.iterdir()}
        # the corner line is in all four cells around 45 N 123 W; the point on the corner only in n45w123
        for n in ("n44w124.rwl", "n44w123.rwl", "n45w124.rwl", "n45w123.rwl", "s01e000.rwl", "n00w001.rwl"):
            assert n in names, n
        _, m = cellsplit.read_cells(out, K["waterPoints"], {"n45w123"})
        assert [i for i, _ in m] == [0], m
        # a second split into the same folder replaces the files and removes cells no longer used
        lines = [_line([(44.5, -123.5), (44.6, -123.4)])]
        _write(src / "water-lines.rwl", K["waterLines"], {"format": 1, "count": 1}, lines)
        cellsplit.split_folder(src, out, log=lambda m: None)
        assert [f.stem for f in cellsplit.cell_files(out, K["waterLines"])] == ["n44w124"]
        # in place: the whole files go, coverage.json points at the cell files
        (src / "coverage.json").write_text(json.dumps({"format": 1, "cells": [], "waterLines": {"name": "water-lines.rwl"}}))
        e = cellsplit.split_folder(src, src, log=lambda m: None)
        cellsplit.update_coverage(src, src, e, log=lambda m: None)
        assert not (src / "water-lines.rwl").exists() and (src / "coverage.json.bak").exists()
        cov = json.loads((src / "coverage.json").read_text())
        assert cov["waterLines"]["cells"][0]["name"] == "n44w124" and cov["roads"]["licence"] == "ODbL-1.0"
        # nothing left to split: the cell files stay
        assert cellsplit.split_folder(src, src, log=lambda m: None) == {}
        assert cellsplit.cell_files(src, K["roads"])
        # a resumed bake (the whole files already split and removed): cell files of the kinds the bake has are kept,
        # those of a kind it left out go
        cellsplit.split_folder(src, src, stale_without_whole=True, log=lambda m: None,
                               keep_cells_of={"waterLines", "waterPoints", "roads"})
        assert cellsplit.cell_files(src, K["roads"]) and cellsplit.cell_files(src, K["waterLines"])
        assert not cellsplit.cell_files(src, K["buildings"])
    print("synthetic: ok")


def test_package(live: Path | None):
    """package_data.py on synthetic cells (and the live bake when given): archives, manifest and checksums."""
    import hashlib
    import zipfile
    import package_data
    with tempfile.TemporaryDirectory() as t:
        src, dist = Path(t) / "src", Path(t) / "dist"
        src.mkdir()
        synthetic(src)
        (src / "n44w124.rwc").write_bytes(b"RWC1" + bytes(100))
        (src / "n44w124.rwk").write_bytes(b"RWK1" + bytes(10))
        (src / "coverage.json").write_text(json.dumps({
            "format": 1, "description": "test", "cells": [{"name": "n44w124", "bytes": 104, "sha256": "x", "elevMin": -1, "elevMax": 9}],
            "bounds": {"south": 44, "west": -124, "north": 45, "east": -123}, "elevMin": -1, "elevMax": 9, "openSeaDepthM": 80,
            "roads": {"licence": "ODbL-1.0", "attribution": "© OpenStreetMap contributors"},
            "buildings": {"licence": "ODbL-1.0", "attribution": "© OpenStreetMap contributors"},
            "climate": {"cells": [], "samplesPerDegree": 120, "citation": "PRISM Group, test"}}))
        package_data.main([str(src), str(dist), "--data-version", "test-1", "--quiet"])
        m = json.loads((dist / "manifest.json").read_text())
        assert m["manifest"] == 1 and m["format"] == 2 and m["dataVersion"] == "test-1"
        assert m["coverage"]["elevMax"] == 9
        for c in m["cells"]:
            z = dist / c["file"]
            assert z.stat().st_size == c["bytes"] and hashlib.sha256(z.read_bytes()).hexdigest() == c["sha256"]
            with zipfile.ZipFile(z) as zf:
                assert sorted(zf.namelist()) == sorted(f["name"] for f in c["files"])
                for f in c["files"]:
                    data = zf.read(f["name"])
                    assert len(data) == f["bytes"] and hashlib.sha256(data).hexdigest() == f["sha256"]
                if any(f["layer"] == "roads" for f in c["files"]):
                    assert "LICENSE-roads.txt" in zf.namelist()
        n = {c["name"]: c for c in m["cells"]}["n44w124"]
        assert {f["layer"] for f in n["files"]} >= {"cells", "climate", "waterLines", "roads"}
        assert n["elevMax"] == 9 and n["bounds"] == {"south": 44, "west": -124, "north": 45, "east": -123}
        for f in ("LICENSE-roads.txt", "LICENSE-buildings.txt", "CREDITS-climate.txt", "README.txt"):
            assert (dist / f).exists(), f
        # packaging the same folder again gives the same archives (fixed times in the zips)
        first = {c["name"]: c["sha256"] for c in m["cells"]}
        package_data.main([str(src), str(dist), "--data-version", "test-1", "--quiet"])
        again = json.loads((dist / "manifest.json").read_text())
        assert {c["name"]: c["sha256"] for c in again["cells"]} == first, "packaging is not repeatable"
        assert (src / "water-lines.rwl").exists() and not cellsplit.cell_files(src, K["waterLines"]), "the source changed"
    print("package (synthetic): ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", type=Path, default=None, help="a real bake folder with whole-bake files (read only)")
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args()
    test_synthetic()
    test_package(None)
    live = a.live or cellsplit.default_dir()
    if a.no_live or not (live / "water-lines.rwl").exists():
        print("live: skipped (--no-live)" if a.no_live else f"live: skipped (no whole-bake files in {live})")
        return
    with tempfile.TemporaryDirectory() as t:
        kinds = check_folder(live, Path(t), subsets=8)
    print(f"live ({live}): ok for {', '.join(kinds)}")


if __name__ == "__main__":
    main()
