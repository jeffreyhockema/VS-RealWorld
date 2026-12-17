"""Build tools/baker/hu4-conus.json: every USGS Watershed Boundary Dataset HU4 basin of regions 01 to 18 (the lower 48),
generalised to about 0.005 degrees and rounded to 0.001 degree, for source_nhd.find_hu4 (which then picks a bake's NHDPlus
HR basins with no network call).

    python tools/baker/hu4_table.py [--out tools/baker/hu4-conus.json]

The queries name whole WBD regions (huc4 LIKE 'NN%'), never a place, so nothing about any bake's area is sent.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

URL = "https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/2/query"
REGIONS = [f"{r:02d}" for r in range(1, 19)]
UA = {"User-Agent": "realworld-baker/0.1"}


def fetch_region(reg: str, log=print) -> list[dict]:
    import requests
    feats, offset = [], 0
    while True:
        params = {"where": f"huc4 LIKE '{reg}%'", "outFields": "huc4,name", "returnGeometry": "true", "outSR": "4326",
                  "maxAllowableOffset": "0.005", "geometryPrecision": "3", "f": "geojson",
                  "resultOffset": str(offset), "resultRecordCount": "50"}
        for attempt in range(5):
            try:
                r = requests.get(URL, params=params, headers=UA, timeout=180)
                r.raise_for_status()
                page = r.json()
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 4:
                    raise
                log(f"  region {reg}: {e}; retrying")
                time.sleep(5 * (attempt + 1))
        got = page.get("features", [])
        feats += got
        if not got or not page.get("exceededTransferLimit") and not page.get("properties", {}).get("exceededTransferLimit"):
            if len(got) < 50:
                break
        offset += len(got)
    return feats


def polygons(geom: dict) -> list:
    """GeoJSON Polygon / MultiPolygon -> [[exterior, hole, ...], ...] with coordinates rounded to 0.001 degree."""
    rnd = lambda ring: [[round(x, 3), round(y, 3)] for x, y in ring]
    if geom["type"] == "Polygon":
        return [[rnd(r) for r in geom["coordinates"]]]
    if geom["type"] == "MultiPolygon":
        return [[rnd(r) for r in p] for p in geom["coordinates"]]
    return []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "hu4-conus.json")
    args = ap.parse_args(argv)
    basins = {}
    for reg in REGIONS:
        feats = fetch_region(reg)
        for f in feats:
            p = f.get("properties") or {}
            huc4 = str(p.get("huc4") or "")
            if len(huc4) != 4 or not f.get("geometry"):
                continue
            entry = basins.setdefault(huc4, {"name": p.get("name"), "polygons": []})
            entry["polygons"] += polygons(f["geometry"])
        print(f"region {reg}: {len(feats)} feature(s), {sum(1 for k in basins if k.startswith(reg))} basin(s)", flush=True)
    out = {
        "description": "USGS Watershed Boundary Dataset HU4 basins of regions 01 to 18 (the lower 48), generalised to about "
                       "0.005 degrees (500 m) and rounded to 0.001 degree. Used by tools/baker/source_nhd.py to pick the "
                       "NHDPlus HR basins that touch a bake, with no network call. Basin edges are good to about 500 m, so a "
                       "bake whose edge lies within that of a basin boundary may list or miss that neighbour: pass --hu4 to "
                       "override. Built by tools/baker/hu4_table.py.",
        "source": URL.rsplit("/query", 1)[0] + " (WBD HU4, public domain), queries where huc4 LIKE 'NN%' for NN = 01..18",
        "fetched": time.strftime("%Y-%m-%d"),
        "basins": dict(sorted(basins.items())),
    }
    args.out.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {args.out}: {len(basins)} basin(s), {args.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
