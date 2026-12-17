"""Download a state bake's sources ahead of the bake (whole fixed files only, as bake.py does).

    python tools/baker/prefetch.py --state Oregon --buffer-km 15 --cache D:/RealWorld/baker-cache

Prints the HU4 basins and 3DEP cells it picked, for bake.py's --hu4.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import source_3dep  # noqa: E402
from grid import cells_in_bounds  # noqa: E402


def pick_hu4(cov) -> list[str]:
    import shapely
    import source_nhd
    table = json.loads(source_nhd.HU4_TABLE.read_text(encoding="utf-8"))
    hits = []
    for huc4, b in table["basins"].items():
        for poly in b["polygons"]:
            if shapely.Polygon(poly[0], poly[1:]).intersects(cov.geom):
                hits.append(huc4)
                break
    return sorted(hits)


def source_cells(cov, pad_m: float):
    s, w, n, e = cov.bounds()
    return [(la, lo) for la, lo in cells_in_bounds(s - 0.05, w - 0.07, n + 0.05, e + 0.07)
            if cov.touches_box(la, lo, la + 1, lo + 1, pad_m)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", required=True)
    ap.add_argument("--buffer-km", type=float, default=15.0)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--nwi-states", default="OR")
    ap.add_argument("--skip-3dep", action="store_true")
    a = ap.parse_args()
    import source_census
    from coverage_area import PolygonCoverage
    cov = PolygonCoverage(source_census.state_geometry(a.state, a.cache), a.buffer_km * 1000, a.state)
    hu4 = pick_hu4(cov)
    print("HU4:", ",".join(hu4), flush=True)
    cells = source_cells(cov, 3000.0)
    print(f"3DEP cells: {len(cells)}", flush=True)
    import source_nhd
    got = []
    for h in hu4:
        try:
            source_nhd.get_gdb(h, a.cache)
            got.append(h)
        except Exception as e:  # noqa: BLE001
            print(f"HU4 {h}: {e}", flush=True)
    print("HU4 available:", ",".join(got), flush=True)
    if a.nwi_states.lower() != "none":
        import source_nwi
        for st in a.nwi_states.split(","):
            try:
                source_nwi.get_gdb(st, a.cache)
            except Exception as e:  # noqa: BLE001
                print(f"NWI {st}: {e}", flush=True)
    if not a.skip_3dep:
        tiles = source_3dep.resolve_tiles(cells, cache_dir=a.cache)
        for _k, t in sorted(tiles.items()):
            source_3dep.download(t, a.cache)
    print("prefetch done", flush=True)


if __name__ == "__main__":
    main()
