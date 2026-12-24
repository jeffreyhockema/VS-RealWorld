"""Offline test of snap.py on a synthetic bake folder: one cell of 10 m ground that is a plain slope, with lidar detail
(a sinuous creek in a 3 x 3 tile block of the .rwd) that only the detail shows.

    python tools/baker/test_snap.py

Checks: a line 12 to 20 m off the creek lands on it (within 3 m); a line over ground with no channel is removed; a
stretch with no channel (60 m) splits a line, the piece after it with the next free feature id, and a short one (15 m) is
bridged; a line that leaves the detail keeps its vertices outside it exactly; lines outside the detail, and cell files
with none of the changed lines, are byte-identical; two lines that meet end at one and the same place; the surface never
rises downstream and is not above the new ground; coverage.json and the files agree; a second run changes nothing
unless forced. No network.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cellsplit  # noqa: E402
import detail  # noqa: E402
import rwc  # noqa: E402
import snap  # noqa: E402

KIND = cellsplit.KINDS["waterLines"]
LAT0, LON0 = 40, -120
# centre of the 3 x 3 detail tiles (local tile rows and columns 89 to 91 of the cell)
LAT_C = LAT0 + 1 - (89 * 540 + 810) / detail.DETAIL_SPD
LON_C = LON0 + (89 * 540 + 810) / detail.DETAIL_SPD
KY = 111_195.0
KX = KY * math.cos(math.radians(LAT_C))
GAPS = [(-100.0, -40.0), (200.0, 215.0)]       # x ranges with no creek in the detail: 60 m (splits), 15 m (bridged)


def creek_y(x):
    return -12.0 + 4.0 * np.sin(np.asarray(x) / 50.0)


def in_gap(x):
    return any(a <= x <= b for a, b in GAPS)


def ll(x, y):
    return LAT_C + y / KY, LON_C + x / KX


def xy(lat, lon):
    return (np.asarray(lon) - LON_C) * KX, (np.asarray(lat) - LAT_C) * KY


def write_rwc(d: Path, dip=None):
    ts, tps = 540, 20
    hdr = {"format": 1, "lat0": LAT0, "lon0": LON0, "samplesPerDegree": 10800, "tileSize": ts, "tilesPerSide": tps,
           "layers": [{"name": "elev", "type": "int16", "scale": 0.25, "offset": 0, "nodata": -32768, "units": "m"}]}
    blobs = {("elev", tr, tc): None for tr in range(tps) for tc in range(tps)}
    for tr in (9, 10):
        for tc in (9, 10):
            i = tr * ts + np.arange(ts)
            j = tc * ts + np.arange(ts)
            lat = LAT0 + 1 - (i + 0.5) / 10800
            lon = LON0 + (j + 0.5) / 10800
            x = (lon - LON_C) * KX
            z = 100.0 + 0.01 * x
            if dip:
                z = np.where((x > dip[0]) & (x < dip[1]), z - 3.0, z)
            t = np.round(np.tile(z, (ts, 1)) * 4).astype(np.int16)
            blobs[("elev", tr, tc)] = zlib.compress(np.ascontiguousarray(t, dtype="<i2").tobytes(), 3)
    rwc.write_cell(d / "n40w120.rwc", hdr, {"elev": None}, precompressed=blobs)


def write_rwd(d: Path):
    ts = 540
    hdr = {"format": 1, "lat0": LAT0, "lon0": LON0, "samplesPerDegree": detail.DETAIL_SPD, "tileSize": ts,
           "tilesPerSide": detail.TPS, "detailVersion": detail.VERSION,
           "layers": [{"name": "dz", "type": "int16", "scale": 0.1, "offset": 0, "nodata": -32768, "units": "m",
                       "encoding": "delta2"}]}
    blobs = {}
    for tr in (89, 90, 91):
        for tc in (89, 90, 91):
            i = tr * ts + np.arange(ts)
            j = tc * ts + np.arange(ts)
            lat = LAT0 + 1 - (i + 0.5) / detail.DETAIL_SPD
            lon = LON0 + (j + 0.5) / detail.DETAIL_SPD
            X, Y = np.meshgrid((lon - LON_C) * KX, (lat - LAT_C) * KY)
            trench = -0.8 * np.exp(-(((Y - creek_y(X)) / 3.0) ** 2))
            for a, b in GAPS:
                trench[(X >= a) & (X <= b)] = 0.0
            ii, jj = np.meshgrid(i, j, indexing="ij")
            noise = 0.1 * ((ii + jj) % 2)                # the lidar is never exactly the 10 m ground
            q = np.round((trench + noise) / 0.1).astype(np.int16)
            blobs[(tr, tc)] = zlib.compress(np.ascontiguousarray(rwc.delta2_encode(q), dtype="<i2").tobytes(), 3)
    detail.write_rwd(d / "n40w120.rwd", hdr, blobs)


def line(points, width=2.0, flags=0, s0=None):
    """A record from (x, y) points (metres from the detail's centre), surface falling along the line."""
    la, lo = zip(*[ll(x, y) for x, y in points])
    xs = np.array([p[0] for p in points])
    surf = (100.5 + 0.01 * xs if s0 is None else s0 + 0.01 * (xs - xs[0])).astype(np.float32)
    surf = np.minimum.accumulate(surf)
    return snap.build_record(width, 1.0, flags, np.array(la), np.array(lo), surf)


def densified(x0, x1, y, step=25.0):
    n = max(2, int(math.ceil(abs(x1 - x0) / step)) + 1)
    return [(float(x), y) for x in np.linspace(x0, x1, n)]


def write_rwl(path: Path, cell: str, items, total):
    la0, lo0 = int(cell[1:3]), -int(cell[4:7])
    hdr = {"format": 2, "cell": cell, "lat0": la0, "lon0": lo0, "count": len(items), "total": total, "bakeId": "abc",
           "records": cellsplit.RECORDS, "lakeMarks": False}
    return cellsplit._write_cell_file(path, KIND, hdr, items)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    return cond


def build(d: Path):
    write_rwc(d)
    write_rwd(d)
    pre = densified(450, -450, 4.0)                         # A: 12 to 20 m north of the creek, 60 m gap, 15 m gap
    lines = {
        1: line(pre),
        2: line(densified(300, -300, -250.0)),             # B: no channel anywhere near
        3: line(densified(900, 300, 4.0), s0=100.9),       # D: leaves the detail on the east (x about 706)
        4: line(densified(150, 100, 4.0)),                 # H1 and H2 meet at (100, 4)
        5: line(densified(100, 60, 4.0), s0=100.0 + 0.01 * 100 + 0.5),
        6: line(densified(-2000, -2300, 0.0)),             # C: no detail near (the 10 m ground has nothing either)
    }
    # E (outside the cell n40w120 altogether) and G (crosses into the cell north of it): cell file n41w120
    la0 = 41.4
    e = snap.build_record(2.0, 1.0, 0, np.array([la0, la0 + 0.001]), np.array([-119.5, -119.501]),
                          np.array([50.0, 49.0], np.float32))
    g = snap.build_record(2.0, 1.0, 0, np.array([40.9995, 41.0005]), np.array([-119.9, -119.9]),
                          np.array([50.0, 49.0], np.float32))
    items0 = sorted(lines.items()) + [(8, g)]
    write_rwl(d / "n40w120.rwl", "n40w120", items0, 9)
    write_rwl(d / "n41w120.rwl", "n41w120", [(7, e), (8, g)], 9)
    ents = [{"name": n, "bytes": (d / f"{n}.rwl").stat().st_size, "sha256": sha(d / f"{n}.rwl"), "count": c}
            for n, c in (("n40w120", 7), ("n41w120", 2))]
    (d / "coverage.json").write_text(json.dumps({"format": 1, "cells": [{"name": "n40w120"}],
                                                  "waterLines": {"format": 2, "count": 8, "bakeId": "abc", "cells": ents}}))
    return lines, e, g


def records(d: Path, cell: str):
    return dict(snap.read_cell_file(d / f"{cell}.rwl")[1])


def beyond_the_lidar():
    """A line that starts far outside the lidar and is snapped at its end: a point added between two of its vertices, in a
    dip of the 10 m ground, has its water in the dip, not on the straight line between the vertices."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        build(d)
        write_rwc(d, dip=(1975.5, 1999.5))
        far = line(densified(3000, 300, 4.0), s0=129.5)
        write_rwl(d / "n40w120.rwl", "n40w120", [(1, far)], 9)
        snap.run(d, log=lambda m: None)
        v = snap.parse_record(records(d, "n40w120")[1])[4]
        gr = snap.Ground(d)
        try:
            x, _ = xy(v["lat"], v["lon"])
            sel = (x > 1978) & (x < 1997)
            none = np.isnan(gr.sample(v["lat"], v["lon"])[0][sel]).all()
            over = v["surface"][sel] - gr.stored10(v["lat"][sel], v["lon"][sel])
        finally:
            gr.close()
        return check(sel.any() and none and over.max() <= 0.125, f"beyond the lidar the water lies in a dip between two vertices "
                     f"({int(sel.sum())} added point(s), at most {over.max():.2f} m over the ground)")


def main():
    ok = beyond_the_lidar()
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        lines, e, g = build(d)
        before_n41 = sha(d / "n41w120.rwl")
        pre = d / "_pre"
        pre.mkdir()
        for q in d.glob("*.rwl"):
            (pre / q.name).write_bytes(q.read_bytes())
        st = snap.run(d, log=lambda m: None, report=d / "_report.json")
        recs = records(d, "n40w120")
        all41 = records(d, "n41w120")
        # --- A: on the creek, split at the 60 m gap, bridged over the 15 m one
        A = [snap.parse_record(r) for i, r in recs.items() if i == 1]
        ok &= check(len(A) == 1, "line A keeps its id")
        n, w, dd, fl, v = A[0]
        x, y = xy(v["lat"], v["lon"])
        inner = np.array([abs(xx) < 400 and not (-115 <= xx <= -25) and not (190 <= xx <= 225) for xx in x])
        err = np.abs(y - creek_y(x))[inner]
        ok &= check(len(err) > 5 and err.max() <= 3.0, f"line A lands on the creek: max {err.max():.2f} m over {len(err)} vertices"
                    f" (before: {np.abs(4.0 - creek_y(x)[inner]).min():.1f} to {np.abs(4.0 - creek_y(x)[inner]).max():.1f} m off)")
        ids = sorted(recs)
        new_ids = [i for i in ids if i >= 9]
        ok &= check(len(new_ids) == 1, f"the 60 m gap split line A: one new record, id {new_ids}")
        a1x, _ = xy(v["lat"], v["lon"])
        a2 = snap.parse_record(recs[new_ids[0]])[4]
        a2x, a2y = xy(a2["lat"], a2["lon"])
        ok &= check(a1x.min() > -45 and a2x.max() < -95, f"the pieces end at the gap: {a1x.min():.0f} m and {a2x.max():.0f} m")
        ok &= check(np.any((a1x > 195) & (a1x < 220)) and (np.abs(np.diff(a1x)) < 30.5).all(),
                    "the 15 m gap is bridged (no break, no step over 30 m)")
        # --- surfaces: never rising, not above the new ground
        grd = snap.Ground(d)
        for nm, vv in (("A1", v), ("A2", a2)):
            s = vv["surface"].astype(np.float64)
            ok &= check((np.diff(s) <= 1e-6).all(), f"{nm}: the surface never rises downstream")
            gg, _, _ = grd.sample(vv["lat"], vv["lon"])
            xx, _ = xy(vv["lat"], vv["lon"])
            sel = (np.abs(xx) < 400) & np.array([not in_gap(a) for a in xx])
            ok &= check((s[sel] <= gg[sel] + 0.2).all(), f"{nm}: the surface is not above the new ground (max over {(s[sel] - gg[sel]).max():.2f} m)")
        grd.close()
        # --- B: gone
        ok &= check(2 not in recs, "line B (no channel near it) is removed")
        # --- D: snapped inside, exact outside
        Dv = snap.parse_record(recs[3])[4]
        dx_, dy_ = xy(Dv["lat"], Dv["lon"])
        o = snap.parse_record(lines[3])[4]
        ox, _ = xy(o["lat"], o["lon"])
        outside = o[ox > 720]
        ok &= check(len(outside) >= 1 and all(np.any((Dv["lat"] == a["lat"]) & (Dv["lon"] == a["lon"])) for a in outside),
                    f"line D keeps its {len(outside)} vertices outside the detail exactly")
        mid = (dx_ > 330) & (dx_ < 640)
        ok &= check(mid.any() and np.abs(dy_ - creek_y(dx_))[mid].max() <= 3.0, "line D is on the creek inside the detail")
        # --- H1 and H2 meet at one place
        h1, h2 = snap.parse_record(recs[4])[4], snap.parse_record(recs[5])[4]
        ok &= check(h1[-1]["lat"] == h2[0]["lat"] and h1[-1]["lon"] == h2[0]["lon"],
                    "lines that met still meet (their shared end is one place)")
        hx, hy = xy(h1[-1]["lat"], h1[-1]["lon"])
        ok &= check(abs(float(hy) - float(creek_y(hx))) <= 4.0, f"the shared end is on the creek ({abs(float(hy) - float(creek_y(hx))):.1f} m off)")
        # --- untouched
        ok &= check(recs[6] == lines[6], "line C (no detail near) is byte-identical")
        ok &= check(sha(d / "n41w120.rwl") == before_n41, "a cell file with none of the changed lines is byte-identical")
        ok &= check(all41[7] == e and all41[8] == g and recs[8] == g, "lines E and G are byte-identical in every cell file")
        # --- coverage.json and the files
        cov = json.loads((d / "coverage.json").read_text())
        wl = cov["waterLines"]
        good = all((d / f"{c['name']}.rwl").stat().st_size == c["bytes"] and sha(d / f"{c['name']}.rwl") == c["sha256"] for c in wl["cells"])
        ok &= check(good, "coverage.json's waterLines cells list each file's size and hash")
        ok &= check(wl["count"] == len(set(recs) | set(all41)) and {c["name"]: c["count"] for c in wl["cells"]}["n40w120"] == len(recs),
                    f"the counts agree (whole {wl['count']}, n40w120 {len(recs)})")
        h, _ = snap.read_cell_file(d / "n40w120.rwl")
        ok &= check(h["count"] == len(recs) and h["bakeId"] == "abc" and h["streamSnap"] == snap.VERSION, f"the header: {h}")
        ok &= check("streamSnap" in cov and st["piecesAdded"] == 1 and st["linesRemoved"] == 1,
                    f"the stats: {({k: st[k] for k in ('linesTouchedByLidar', 'linesRemoved', 'piecesAdded', 'junctionsJoined')})}")
        # --- the roughness guard: a track that zigzags (a ditch beside a road, terrace edges) leaves the line as it was
        gr = snap.Ground(d)
        try:
            ctl = snap.plan_line(1, lines[1], gr)
            ok &= check(ctl is not None and (ctl.state == 1).any(), "roughness: the control line does snap")
            real = snap.candidates

            def zigzag(prof, width):
                P, M = prof.shape
                cost = np.full((P, M), np.inf)
                h = (M - 1) // 2
                for k in range(P):
                    cost[k, h + (3 if k % 2 else -3)] = 0.0
                return cost, np.ones((P, M))

            snap.candidates = zigzag
            try:
                zz = snap.plan_line(1, lines[1], gr)
            finally:
                snap.candidates = real
            ok &= check(zz is None or not ((zz.state == 1).any() or (zz.state == 2).any()),
                        "roughness: a zigzag track keeps the line's own vertices (nothing snapped, nothing dropped)")
        finally:
            gr.close()
        # --- a re-snap from the pre-snap files (with the detail unchanged) gives the folder the first snap made, from the
        # snapped lines (the extra piece of the split line is removed, not kept)
        first = {q.name: q.read_bytes() for q in d.glob("*.rwl")}
        snap.run(d, log=lambda m: None, clean_from=pre, prev_report=d / "_report.json", only={"n40w120"})
        ok &= check(all((d / n).read_bytes() == first[n] for n in first), "a re-snap from the pre-snap lines gives the first snap's files")
        cv = json.loads((d / "coverage.json").read_text())
        ok &= check(len(cv.get("streamSnapRedo", [])) == 1 and bool(cv["streamSnap"].get("snapVersion")), "coverage.json: streamSnapRedo added, streamSnap kept")
        # --- a second run changes nothing
        snapshot = {p.name: p.read_bytes() for p in d.glob("*.rwl")}
        snap.run(d, log=lambda m: None)
        ok &= check(all(p.read_bytes() == snapshot[p.name] for p in d.glob("*.rwl")), "a second run leaves the folder as it is")
    # --- the guards on profiles (rows: one point; columns -PROFILE_HALF..PROFILE_HALF metres)
    xs = np.arange(-snap.PROFILE_HALF, snap.PROFILE_HALF + 1, dtype=float)

    def has_channel(h):
        cost, _ = snap.candidates(h[None, :], 2.0)
        return bool(np.isfinite(cost[0]).any())

    vee = 5.0 + np.minimum(np.abs(xs - 6.0) * 0.4, 3.0)                       # a creek 6 m off the line, banks both sides
    ok &= check(has_channel(vee), "guard: a creek with banks both sides is a channel")
    pond = np.where(np.abs(xs - 4.0) < 21.0, 5.0, 5.0 + np.minimum(np.abs(np.abs(xs - 4.0) - 21.0) * 0.5, 2.0))
    ok &= check(not has_channel(pond), "guard: a level stretch 40 m wide (a pond) is no channel")
    ok &= check(not has_channel(vee - 4.5), "guard: ground under 1.5 m (the sea shelf) is no channel")
    print("all passed" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
