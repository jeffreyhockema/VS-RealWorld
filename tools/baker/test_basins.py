"""Offline test of basins.py on a synthetic bake folder (one small cell, 1,080 samples per degree).

    python tools/baker/test_basins.py

Checks the rule: ground below sea level floods only where it joins the open sea through ground or water no higher than
+5 m. A basin behind a high ridge stays dry (marked), a basin behind a +3 m levee floods (not marked), a lake below sea
level in a closed basin is marked (so the mod keeps its surface), a low strip at an inland edge ramp is not marked and
does not carry the sea to the basins behind it, and the numbers in coverage.json and the .rwn files agree. No network.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import basins  # noqa: E402
import rwc  # noqa: E402
from vegetation import read_rwv, sha256_file  # noqa: E402

SPD, TS, LAT0, LON0 = 1080, 108, 40, -120
Q = 4  # quarter metres


def synth():
    """The cell: elev and wsurf in quarter metres, and the land polygon (everything east of the ocean strip)."""
    e = np.full((SPD, SPD), 50 * Q, dtype=np.int16)           # 50 m upland
    w = np.full((SPD, SPD), -32768, dtype=np.int16)
    e[:, :60] = -32768                                         # nodata: the ocean past the coverage (west)
    e[:, 60:200] = -10 * Q                                     # sea floor, joined to it
    e[100:200, 200:300] = 1 * Q                                # A: a lowland on the coast (floods)
    e[580:720, 200:400] = 3 * Q                                # C: +3 m levee and plain, to the sea...
    e[620:680, 250:350] = -5 * Q                               # ... around a basin at -5 m (floods)
    e[400:500, 500:600] = -50 * Q                              # B: a basin in a ridge's lee (stays dry)
    e[250:350, 700:800] = -50 * Q                              # D: a closed basin ...
    w[270:330, 720:780] = -45 * Q                              # ... holding a lake at -45 m
    e[:, 1040:] = -32768                                       # nodata: past the coverage's inland edge (east)
    e[:, 1000:1040] = -20 * Q                                  # the edge ramp, lowered over land
    e[300:400, 960:1000] = -3 * Q                              # F: low ground beside the ramp (not the sea)
    e[800:900, 800:860] = -30 * Q                              # E: a dry basin elsewhere
    return e, w


def write_folder(d: Path, e, w):
    hdr = {"format": 1, "lat0": LAT0, "lon0": LON0, "samplesPerDegree": SPD, "tileSize": TS, "tilesPerSide": SPD // TS,
           "layers": [{"name": "elev", "type": "int16", "scale": 0.25, "offset": 0, "nodata": -32768, "units": "m"},
                      {"name": "wsurf", "type": "int16", "scale": 0.25, "offset": 0, "nodata": -32768, "units": "m"}]}
    rwc.write_cell(d / "n40w120.rwc", hdr, {"elev": e, "wsurf": w})
    (d / "coverage.json").write_text(json.dumps({"format": 1, "cells": [{"name": "n40w120"}]}))


def marked(d: Path, r0, r1, c0, c1) -> float:
    """The share of a block of the cell's samples (at the cell grid) that the .rwn marks."""
    hdr, arr = read_rwv(d / "n40w120.rwn")
    f = 3600 // SPD * 1.0                                      # not a whole number: sample the mark at the centres
    rows = ((np.arange(r0, r1) + 0.5) * 3600 / SPD).astype(int)
    cols = ((np.arange(c0, c1) + 0.5) * 3600 / SPD).astype(int)
    return float(arr[np.ix_(rows, cols)].mean())


def run(land: bool):
    import shapely
    e, w = synth()
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        write_folder(d, e, w)
        # land: the whole cell east of the coast (col 200) (and a margin past the east edge, so the ramp is land)
        geom = shapely.box(LON0 + 200 / SPD, LAT0 - 1, LON0 + 3, LAT0 + 2)
        out = basins.run(d, None, pool=6, ramp_m=4300, land_test=land, geom=geom, log=lambda m: None)
        cj = json.loads((d / "coverage.json").read_text())
        res = {k: marked(d, *v) if (d / "n40w120.rwn").exists() else 0.0 for k, v in {
            "A coast lowland": (110, 190, 210, 290), "C levee basin": (630, 670, 260, 340),
            "B ridge basin": (410, 490, 510, 590), "D lake basin": (260, 340, 710, 790),
            "F beside ramp": (310, 390, 962, 970), "ramp land": (310, 390, 1005, 1035),
            "E dry basin": (810, 890, 810, 850), "upland": (10, 90, 400, 480)}.items()}
        # the file is a valid RWV1 with the entry's size and hash
        ent = cj["basins"]["cells"][0]
        assert ent["bytes"] == (d / "n40w120.rwn").stat().st_size and ent["sha256"] == sha256_file(d / "n40w120.rwn")
        return res, cj["basins"], out


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    return cond


def main():
    ok = True
    res, entry, _ = run(land=True)
    for k, v in res.items():
        print(f"   {k}: {v:.2f}")
    ok &= check(res["B ridge basin"] > 0.95, "a basin in a ridge's lee is marked dry")
    ok &= check(res["E dry basin"] > 0.95, "another closed basin is marked dry")
    ok &= check(res["D lake basin"] > 0.95, "a closed basin with a lake below sea level is marked (the lake keeps its surface)")
    ok &= check(res["C levee basin"] == 0.0, "a basin behind a +3 m levee, joined to the sea, floods (not marked)")
    ok &= check(res["A coast lowland"] == 0.0, "a coastal lowland floods (not marked)")
    ok &= check(res["upland"] == 0.0, "upland is not marked")
    ok &= check(res["F beside ramp"] > 0.9, "low ground beside the inland edge ramp is not the sea: marked")
    ok &= check(res["ramp land"] == 0.0, "the edge ramp's own land is never marked (it floods as it did)")
    st = entry["stats"]
    ok &= check(st["markedSamples"] > 0 and st["floodSamples"] > 0 and st["rampSamples"] > 0, f"stats are filled: {st}")
    big = {round(b["minM"]) for b in entry["largest"]}
    ok &= check({-50, -45} <= big or -50 in big, f"the largest basins are listed with their lowest point: {entry['largest']}")
    # without the land test every edge is open sea: the strip beside the ramp joins it, and so floods
    res2, _, _ = run(land=False)
    ok &= check(res2["F beside ramp"] == 0.0 and res2["B ridge basin"] > 0.95,
                "--no-land-test: the strip beside the ramp joins the edge's sea (floods); the ridge basin is still dry")
    print("all passed" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
