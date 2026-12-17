"""Offline tests for the vegetation crosswalk (vegetation.py, crosswalk-bps.csv, crosswalk-evt.csv) and the LANDFIRE clip
window (source_landfire.py).

    python tools/baker/test_vegetation.py

- Every desert and alpine EVT of LANDFIRE's table, on every BpS row of the crosswalk, gets a class with few or no trees:
  never pine or conifer forest (the Mojave once got ponderosa pine).
- A BpS name the crosswalk does not know falls to its GROUPVEG catch-all instead of the nearest mapped BpS.
- A clip box reaching past the source raster's left edge (California's) keeps every sample at its own place.
Needs the cached attribute tables (evt-table.json, bps-table.json) for the first two; skipped without them. No network.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import vegetation  # noqa: E402

DESERT_EVT = re.compile(r"Creosotebush|Paloverde|Sonoran .*Desert Scrub|Mojave Mid-Elevation|Blackbrush|Warm Desert (Wash|Ruderal)|"
                        r"Playa|Desert Pavement|(?<!Sub)(?<!sub)Alpine (Bedrock|Dwarf|Fell|Turf|Dry Tundra)", re.I)
MAX_TREES = 10   # treeDensity: desert_upland_scrub's few small trees (4) and alpine_meadow's krummholz (8) pass


def tables():
    cache = Path(os.environ.get("REALWORLD_BAKER_CACHE", "D:/RealWorld/baker-cache")) / "landfire"
    if not (cache / "evt-table.json").exists():
        return None, None
    evt = json.loads((cache / "evt-table.json").read_text())
    bps = json.loads((cache / "bps-table.json").read_text())
    return evt, bps


def test_desert_never_forest(xw, evt):
    dens = {c["id"]: c["treeDensity"] for c in xw.classes}
    bad = []
    for r in evt:
        if not DESERT_EVT.search(r["EVT_NAME"]):
            continue
        for bi in range(-1, len(xw.bps_rows)):
            cid, _ = xw.classify(r["EVT_NAME"], r["EVT_PHYS"], bi)
            if dens.get(cid, 0) > MAX_TREES:
                bad.append((r["EVT_NAME"], xw.bps_rows[bi]["bps_name_re"] if bi >= 0 else "-", xw.name_of[cid]))
    assert not bad, f"desert or alpine EVT given a forest class: {bad[:5]}"
    print(f"ok  desert and alpine EVT never forest ({sum(1 for r in evt if DESERT_EVT.search(r['EVT_NAME']))} EVT x "
          f"{len(xw.bps_rows) + 1} BpS rows)")


def test_bps_fallbacks(xw, bps):
    # every California and warm-desert BpS name has a row of its own kind
    named = {"Sonora-Mojave Creosotebush-White Bursage Desert Scrub": "desert_scrub",
             "Mojave Mid-Elevation Mixed Desert Scrub": "desert_upland_scrub",
             "Mediterranean California Alpine Fell-Field": "alpine_meadow",
             "California Central Valley and Southern Coastal Grassland": "ca_annual_grassland",
             "Southern California Coastal Scrub": "coastal_scrub",
             "California Lower Montane Blue Oak-Foothill Pine Woodland and Savanna": "ca_oak_savanna"}
    for name, key in named.items():
        i = xw.bps_row_of({"BPS_NAME": name})
        assert i >= 0 and xw.bps_rows[i]["mature"] == key, (name, i >= 0 and xw.bps_rows[i]["mature"])
    # an unknown name falls to its GROUPVEG row; one with no group stays unknown (filled from the nearest BpS)
    assert xw.bps_rows[xw.bps_row_of({"BPS_NAME": "Imaginary Upland Grassland", "GROUPVEG": "Grassland"})]["group"] == "grassland"
    assert xw.bps_rows[xw.bps_row_of({"BPS_NAME": "Imaginary Pine Forest", "GROUPVEG": "Conifer"})]["group"] == "forest"
    assert xw.bps_row_of({"BPS_NAME": "Imaginary", "GROUPVEG": ""}) == -1
    assert xw.group(xw.bps_row_of({"BPS_NAME": "Fill-NoData", "GROUPVEG": "Fill-NoData"})) == "none"
    if bps:
        unknown = sorted({r["BPS_NAME"] for r in bps if xw.bps_row_of(r) < 0})
        groups = {r["GROUPVEG"] for r in bps if xw.bps_row_of(r) < 0}
        assert groups <= {"Fill-NoData", "Fill-Not Mapped", "Missing", "NA", "Open Water", "Barren-Rock/Sand/Clay",
                          "Perennial Ice/Snow", ""}, (groups, unknown[:5])
    print("ok  BpS names: California rows and GROUPVEG catch-alls")


def test_clip_window_past_edge():
    import rasterio
    from rasterio.transform import from_origin
    import region
    import source_landfire
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # a 200 x 100 "CONUS" raster in EPSG:5070 whose value is its column number
        src = td / "src.tif"
        a = np.tile(np.arange(200, dtype=np.int16), (100, 1))
        with rasterio.open(src, "w", driver="GTiff", width=200, height=100, count=1, dtype="int16", nodata=32767,
                           crs="EPSG:5070", transform=from_origin(-2000000, 2000000, 30, 30)) as ds:
            ds.write(a, 1)
        orig = source_landfire._source_tif, source_landfire._clip_window, source_landfire.source_3dep.source_identity
        try:
            from rasterio.windows import Window
            source_landfire._source_tif = lambda zp: str(src)
            source_landfire._clip_window = lambda ds: Window(-30, 10, 100, 50)   # 30 columns west of the left edge
            source_landfire.source_3dep.source_identity = lambda *a, **k: {"test": 1}
            out = td / "landfire" / "evt-test.tif"
            out.parent.mkdir()
            source_landfire.clip_oregon(td / "x.zip", out, log=lambda m: None)
            with rasterio.open(out) as c:
                b = c.read(1)
                assert c.transform.c == -2000000 - 30 * 30
            assert (b[:, :30] == 32767).all(), "west of the raster is nodata"
            assert (b[:, 30:] == np.arange(70)).all(), "every sample keeps its own column"
        finally:
            source_landfire._source_tif, source_landfire._clip_window, source_landfire.source_3dep.source_identity = orig
    print("ok  clip past the raster's left edge keeps samples in place")


def test_sparse_desert(xw):
    # desert pavement, badland and dune carry scattered shrubs; rock, lava and playa stay bare (Joshua Tree, 2026-12-11)
    cases = {"North American Warm Desert Pavement": "desert_sparse",
             "North American Warm Desert Badland": "desert_sparse",
             "North American Warm Desert Active and Stabilized Dune": "desert_sparse",
             "North American Warm Desert Bedrock Cliff and Outcrop": "barren",
             "North American Warm Desert Volcanic Rockland": "barren",
             "North American Warm Desert Playa": "playa",
             "Inter-Mountain Basins Active and Stabilized Dune": "barren"}
    for name, key in cases.items():
        for bi in range(-1, len(xw.bps_rows)):
            cid, _ = xw.classify(name, "Sparsely Vegetated", bi)
            assert xw.name_of[cid] == key, (name, bi, xw.name_of[cid])
    print("ok  sparse warm desert: pavement, badland and dune scrub; rock bare, playa its own class")


def test_washington_p2(xw):
    # W4, W9, W11, W12 (2026-12-14): Washington's cells get the new classes, Oregon's cells keep theirs
    cases = [  # (EVT name, EVT_PHYS, BpS name, Washington cell, its class, Oregon cell, Oregon's class)
        ("East Cascades Mesic Montane Mixed-Conifer Forest and Woodland", "Conifer",
         "East Cascades Mesic Montane Mixed-Conifer Forest and Woodland", (47, -121), "east_cascade_mesic_mixed",
         (44, -122), "east_moist_mixed_conifer"),
        ("Columbia Basin Palouse Prairie", "Grassland", "Columbia Basin Palouse Prairie", (46, -118), "palouse_steppe",
         (45, -118), "bunchgrass_steppe"),
        ("Columbia Plateau Steppe and Grassland", "Grassland", "Columbia Plateau Steppe and Grassland", (47, -118),
         "palouse_steppe", (45, -120), "bunchgrass_steppe"),
        ("Northern Rocky Mountain Lower Montane Riparian Woodland", "Riparian",
         "Northern Rocky Mountain Lower Montane Riparian Woodland and Shrubland", (47, -120), "eastside_riparian_wa",
         (44, -119), "eastside_riparian"),
        ("Developed-High Intensity", "Developed-High Intensity", "North Pacific Maritime Mesic-Wet Douglas-fir-Western Hemlock Forest",
         (47, -123), "puget_lowland_invaded", (45, -123), None),
    ]
    for evt_name, phys, bps_name, wa, wa_key, orc, or_key in cases:
        cid, _ = xw.classify(evt_name, phys, xw.bps_row_index(bps_name, wa), wa)
        assert xw.name_of[cid] == wa_key, (evt_name, wa, xw.name_of[cid])
        cid, _ = xw.classify(evt_name, phys, xw.bps_row_index(bps_name, orc), orc)
        assert xw.name_of[cid] != wa_key and (or_key is None or xw.name_of[cid] == or_key), (evt_name, orc, xw.name_of[cid])
    # Columbia Plateau grassland west of the Palouse stays bunchgrass steppe in Washington
    cid, _ = xw.classify("Columbia Plateau Steppe and Grassland", "Grassland",
                         xw.bps_row_index("Columbia Plateau Steppe and Grassland", (46, -120)), (46, -120))
    assert xw.name_of[cid] == "bunchgrass_steppe", xw.name_of[cid]
    print("ok  Washington P2 classes inside their boxes, Oregon unchanged")


def main():
    xw = vegetation.Crosswalk()
    evt, bps = tables()
    if evt is None:
        print("skip: no cached LANDFIRE tables (set REALWORLD_BAKER_CACHE)")
    else:
        test_desert_never_forest(xw, evt)
    test_bps_fallbacks(xw, bps)
    test_sparse_desert(xw)
    test_washington_p2(xw)
    test_clip_window_past_edge()
    print("all OK")


if __name__ == "__main__":
    main()
