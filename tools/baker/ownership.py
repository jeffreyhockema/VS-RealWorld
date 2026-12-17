"""Which samples a bake's region owns (docs/FORMAT.md "Regions"): <cell>.rwa beside its cells.

    python tools/baker/ownership.py CELLS [--cache DIR] [--state NAME] [--buffer-km 15]

Two regions' bakes overlap along their shared border (each runs its buffer into the other's state, and slopes its edge
down to the sea there). Separately published, both can sit in one game's data; the mod then takes each place from the
region that owns it. Ownership is a function of the state outlines alone (the Census file every bake reads), so the
regions agree on it without seeing each other's data:

    255        inside the region's own state
    1 to 254   in the region's buffer: 1 + (metres from the coverage's edge) / 100, capped at 254 (a place both
               regions only buffer goes to the one whose edge is further away: nearly always the nearer state)
    0          outside the coverage

One RWV1 file (uint8, 3,600 samples per degree, the layout of `.rwv`) per baked cell that is not owned throughout; cells
inside the state throughout get no file and are listed in coverage.json's "ownership" entry as `allOwned`. The folder's
coverage.json gets "region" (if it has none: the Oregon bake before baker 0.9) and "ownership".
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import region  # noqa: E402
import source_3dep  # noqa: E402
from grid import parse_cell_name  # noqa: E402
from vegetation import sha256_file, write_rwv  # noqa: E402

SPD_A = 3600
TILE_A = 360
VERSION = "1.0"
EARTH_RADIUS_M = 6371008.8
VALUES = ("255 inside the region's own state; 1-254 in its buffer, 1 + metres from the coverage's edge / 100 "
          "(capped at 254); 0 outside the coverage")


def coverage_for(state: str, buffer_km: float, cache: Path):
    import shapely
    import source_census
    from coverage_area import PolygonCoverage
    us_land = shapely.union_all([g for _n, g in source_census.all_states(cache)])
    st = source_census.state_geometry(state, cache)
    cov = PolygonCoverage(st, buffer_km * 1000, state, foreign=source_census.foreign_land(cache), us_land=us_land)
    return st, cov


def cell_values(lat0: int, lon0: int, state_geom, cov_geom, need_m: float) -> np.ndarray:
    """The ownership values of one cell (3600 x 3600, row 0 north)."""
    import rasterio.features
    from affine import Affine
    from scipy import ndimage
    dy = math.pi / 180 * EARTH_RADIUS_M / SPD_A
    dx = dy * math.cos(math.radians(lat0 + 0.5))
    pr, pc = int(math.ceil(need_m / dy)) + 2, int(math.ceil(need_m / dx)) + 2
    H, W = SPD_A + 2 * pr, SPD_A + 2 * pc
    t = Affine(1 / SPD_A, 0, lon0 - pc / SPD_A, 0, -1 / SPD_A, lat0 + 1 + pr / SPD_A)
    inside = rasterio.features.rasterize([(cov_geom, 1)], out_shape=(H, W), transform=t, fill=0, dtype="uint8").astype(bool)
    core = (slice(pr, pr + SPD_A), slice(pc, pc + SPD_A))
    tc = Affine(1 / SPD_A, 0, lon0, 0, -1 / SPD_A, lat0 + 1)
    own = rasterio.features.rasterize([(state_geom, 1)], out_shape=(SPD_A, SPD_A), transform=tc, fill=0,
                                      dtype="uint8").astype(bool)
    ic = inside[core]
    out = np.zeros((SPD_A, SPD_A), dtype=np.uint8)
    if ic.any():
        if inside.all():
            d = np.full((SPD_A, SPD_A), need_m, dtype=np.float32)
        else:
            d = ndimage.distance_transform_edt(inside, sampling=(dy, dx))[core]
        out[ic] = np.clip(1 + d[ic] / 100.0, 1, 254).astype(np.uint8)
    out[own & ic] = 255
    out[own & ~ic] = 255          # a sliver the buffer's outline missed (rasterizing differs by a sample)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--state", default=None, help="the state the bake is for (default: coverage.json's region)")
    ap.add_argument("--buffer-km", type=float, default=None, help="its buffer (default: coverage.json's, else 15)")
    args = ap.parse_args(argv)
    cache = args.cache or source_3dep.default_cache_dir()
    cov_path = args.cells / "coverage.json"
    cj = json.loads(cov_path.read_text())
    reg = cj.get("region") or {}
    state = args.state or reg.get("state")
    if not state:
        raise SystemExit("coverage.json has no region: give --state")
    state = region.state_name(state)
    buffer_km = args.buffer_km if args.buffer_km is not None else float(reg.get("bufferKm", 15))
    t0 = time.time()
    st, cov = coverage_for(state, buffer_km, cache)
    need = buffer_km * 1000 + 2000
    baked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    rid = reg.get("id") or "us-" + region.POSTAL[state].lower()
    files, all_owned = [], []
    names = sorted(c["name"] for c in cj["cells"])
    for name in names:
        lat0, lon0 = parse_cell_name(name)
        v = cell_values(lat0, lon0, st, cov.geom, need)
        p = args.cells / f"{name}.rwa"
        if (v == 255).all():
            all_owned.append(name)
            if p.exists():
                p.unlink()
            print(f"  {name}: owned throughout", flush=True)
            continue
        header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": SPD_A, "tileSize": TILE_A,
                  "tilesPerSide": SPD_A // TILE_A, "nodata": 0, "region": rid, "values": VALUES,
                  "ownershipVersion": VERSION, "sources": ["US Census Bureau cb_2024_us_state_500k (public domain)",
                                                           "Natural Earth 1:10m Admin 0 countries (public domain)"],
                  "baked": baked}
        size = write_rwv(p, header, v, tile=TILE_A)
        files.append({"name": name, "bytes": size, "sha256": sha256_file(p)})
        print(f"  {name}: {(v == 255).mean() * 100:.1f}% owned, {(v == 0).mean() * 100:.1f}% outside, "
              f"{size / 1e3:.0f} kB", flush=True)
    for p in args.cells.glob("*.rwa"):
        if p.stem not in {f["name"] for f in files}:
            p.unlink()
    cj = json.loads(cov_path.read_text())
    cj["region"] = {"id": rid, "name": reg.get("name", state), "state": state, "bufferKm": buffer_km}
    cj["ownership"] = {"cells": files, "allOwned": all_owned, "samplesPerDegree": SPD_A, "values": VALUES,
                       "ownershipVersion": VERSION}
    tmp = cov_path.with_name("coverage.json.new")
    tmp.write_text(json.dumps(cj, indent=1))
    tmp.replace(cov_path)
    print(f"ownership: {len(files)} file(s), {len(all_owned)} cell(s) owned throughout, {time.time() - t0:.0f} s",
          flush=True)


if __name__ == "__main__":
    main()
