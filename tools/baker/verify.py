"""Check baked cells: integrity, agreement with the source DEM, known places,
and a hillshade picture.

    python tools/baker/verify.py [--cells DIR] [--png PATH] [--step 8] [--points 2000]

Uses tools/baker/out/last-bake.json (written by bake.py) for the coverage and
the source tile paths.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cellsplit  # noqa: E402
import rwc  # noqa: E402
from coverage_area import CircleCoverage  # noqa: E402
from grid import NODATA, SCALE, SPD, cell_origin, lat_to_I, lon_to_J, parse_cell_name, row_lat  # noqa: E402

KNOWN = [
    ("Marys Peak summit", 44.5045, -123.5526, "about 1249 m"),
    ("Alsea (town)", 44.381, -123.596, "valley floor, roughly 90 m"),
    ("Waldport", 44.4268, -124.0690, "near sea level"),
    ("Offshore", 44.40, -124.20, "negative"),
    # Washington (printed only where the bake has the cell)
    ("Mount Rainier", 46.8529, -121.7604, "about 4392 m"),
    ("Mount St. Helens rim", 46.1914, -122.1956, "about 2549 m (summit)"),
    ("Mount Baker", 48.7768, -121.8145, "about 3286 m"),
    ("Spokane", 47.6588, -117.4260, "about 560 m"),
    ("Puget Sound, mid", 47.6000, -122.4300, "negative (Sound floor)"),
    ("San Francisco Bay", 37.8500, -122.3800, "negative (open sea: the bay floor)"),
    ("Monterey Bay", 36.8000, -121.9500, "negative (open sea: the bay floor)"),
    # California
    ("Mount Whitney", 36.5785, -118.2920, "about 4421 m"),
    ("Mount Shasta", 41.4092, -122.1949, "about 4322 m"),
    ("Lassen Peak", 40.4882, -121.5052, "about 3187 m"),
    ("Half Dome", 37.7459, -119.5332, "about 2693 m"),
    ("Badwater Basin", 36.2297, -116.8267, "about -86 m (lowest point in North America)"),
    # Nevada
    ("Wheeler Peak", 38.9858, -114.3139, "about 3982 m"),
    ("Boundary Peak", 37.8462, -118.3513, "about 4007 m"),
    ("Las Vegas (Strip)", 36.1147, -115.1728, "about 625 m"),
    ("Reno", 39.5296, -119.8138, "about 1373 m"),
    ("Colorado River below Laughlin", 35.0500, -114.6300, "about 145-150 m (lowest ground in Nevada)"),
]


def check_files(folder: Path, cov: dict) -> bool:
    ok = True
    for c in cov["cells"]:
        p = folder / f"{c['name']}.rwc"
        data = p.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        good = len(data) == c["bytes"] and sha == c["sha256"]
        with rwc.Cell(p) as cell:
            raw = cell.read_all_raw()
        v = raw[raw != NODATA]
        mm = (float(v.min()) * SCALE, float(v.max()) * SCALE)
        good &= mm == (c["elevMin"], c["elevMax"])
        print(f"  {p.name}: {len(data):,} bytes, sha256 {'OK' if good else 'MISMATCH'}, "
              f"{v.size / raw.size:.1%} covered, elev {mm[0]:g} .. {mm[1]:g} m")
        ok &= good
    return ok


def check_extra_files(folder: Path, cov: dict) -> bool:
    """Size and SHA-256 of the files coverage.json lists besides the cells: water lines and points, roads,
    buildings, the vegetation cells and the climate cells. A listed file that is missing is a failure; so is a size or
    hash that differs."""
    ok = True
    items = []
    for k in ("waterLines", "waterPoints", "roads", "buildings"):
        if k not in cov:
            continue
        if "cells" in cov[k]:
            # per-cell files (baker 0.5): <cell><ext>
            ext = cellsplit.KINDS[k].ext
            items += [(k, {**c, "name": f"{c['name']}{ext}"}) for c in cov[k]["cells"]]
        else:
            items.append((k, cov[k]))
    items += [("vegetation", {**c, "name": f"{c['name']}.rwv"}) for c in cov.get("vegetation", {}).get("cells", [])]
    items += [("climate", {**c, "name": f"{c['name']}.rwk"}) for c in cov.get("climate", {}).get("cells", [])]
    items += [("surface", {**c, "name": f"{c['name']}.rws"}) for c in cov.get("surface", {}).get("cells", [])]
    for key, e in items:
        p = folder / e["name"]
        if not p.exists():
            print(f"  {key}: {e['name']} is listed in coverage.json but missing")
            ok = False
            continue
        data = p.read_bytes()
        good = len(data) == e["bytes"] and hashlib.sha256(data).hexdigest() == e["sha256"]
        if not good:
            print(f"  {key}: {e['name']} size/sha256 MISMATCH with coverage.json")
        ok &= good
    unlisted = sorted(p.name for p in folder.glob("*.rwv") if p.stem not in
                      {c["name"] for c in cov.get("vegetation", {}).get("cells", [])})
    unlisted += sorted(p.name for p in folder.glob("*.rwk") if p.stem not in
                       {c["name"] for c in cov.get("climate", {}).get("cells", [])})
    unlisted += sorted(p.name for p in folder.glob("*.rws") if p.stem not in
                       {c["name"] for c in cov.get("surface", {}).get("cells", [])})
    unlisted += sorted(p.name for p in folder.glob("*.rwc") if p.stem not in {c["name"] for c in cov["cells"]})
    if unlisted:
        print(f"  files in the folder that coverage.json does not list: {', '.join(unlisted)}")
    print(f"  {len(items)} other file(s) listed in coverage.json: {'OK' if ok else 'PROBLEMS'}")
    return ok


def check_against_source(store: rwc.CellStore, info: dict, n: int) -> bool:
    """Random points well inside the coverage on land: the stored value must be
    the source pixel at the same lat/lon (located by the source's own
    geotransform), rounded to 0.25 m."""
    import rasterio
    if info.get("state"):
        import ownership
        # the same coverage as the bake: the buffer stops a little past the Canadian and Mexican borders
        _st, cov = ownership.coverage_for(info["state"], info["bufferKm"], Path(info["cache"]))
    else:
        cov = CircleCoverage(info["center"][0], info["center"][1], info["radiusKm"] * 1000)
    s, w, nn, e = cov.bounds()
    rng = random.Random(1)
    srcs = {k: rasterio.open(p) for k, p in info["sources"].items()}
    checked = mism = ocean = 0
    worst = 0.0
    try:
        while checked < n:
            lat, lon = rng.uniform(s, nn), rng.uniform(w, e)
            # Snap to a sample centre so nearest-sample lookup is unambiguous.
            I, J = lat_to_I(lat), lon_to_J(lon)
            lat, lon = 90 - (I + 0.5) / SPD, -180 + (J + 0.5) / SPD
            d_edge = cov.point_distance(lat, lon)
            if d_edge < info["rampM"] + 50:
                continue
            key = f"{'n' if math.floor(lat) >= 0 else 's'}{abs(math.floor(lat)):02d}" \
                  f"{'e' if math.floor(lon) >= 0 else 'w'}{abs(math.floor(lon)):03d}"
            ds = srcs.get(key)
            if ds is None:
                continue   # no 3DEP tile there (open sea)
            r, c = ds.index(lon, lat)
            src = float(ds.read(1, window=((r, r + 1), (c, c + 1)))[0, 0])
            got = store.sample(lat, lon, bilinear=False)
            if got is None:
                continue   # no stored sample (outside every cell)
            cell = store.cell_for(lat, lon)
            if "wsurf" in cell.layers and cell.value_at(*cell.index_of(lat, lon), "wsurf") is not None:
                ocean += 1  # water area: bed lowered on purpose
                continue
            if src <= 0 or (src <= 2.0 and got < src - 0.2):
                ocean += 1  # sea (the sea floor), inland <= 0, or 3DEP's surf strip (the sea floor below it)
                continue
            checked += 1
            err = abs(got - src)
            worst = max(worst, err)
            if err > SCALE / 2 + 1e-6:
                mism += 1
                if mism <= 5:
                    print(f"    mismatch at {lat:.6f}, {lon:.6f}: stored {got}, source {src}")
    finally:
        for d in srcs.values():
            d.close()
    print(f"  {checked} random land points vs source: {mism} mismatches, "
          f"max |diff| {worst:.3f} m (quantisation allows 0.125); {ocean} sea/water points skipped")
    return mism == 0


def known_places(store: rwc.CellStore) -> None:
    for name, lat, lon, expect in KNOWN:
        if store.cell_for(lat, lon) is None:
            continue
        v = store.sample(lat, lon, bilinear=True)
        txt = "nodata" if v is None else f"{v:8.2f} m"
        print(f"  {name:18s} {lat:9.5f} {lon:10.5f}  {txt}   (expected {expect})")


def render(folder: Path, cov: dict, step: int, png: Path, water_png: Path | None = None,
           lines=None) -> None:
    from PIL import Image, ImageDraw
    b = cov["bounds"]
    Ia, Ib = lat_to_I(b["north"]), lat_to_I(b["south"])
    Ja, Jb = lon_to_J(b["west"]), lon_to_J(b["east"])
    Ia -= Ia % step
    Ja -= Ja % step
    H, W = (Ib - Ia) // step + 1, (Jb - Ja) // step + 1
    img = np.full((H, W), NODATA, dtype=np.int16)
    ws = np.full((H, W), NODATA, dtype=np.int16)
    for c in cov["cells"]:
        lat0, lon0 = parse_cell_name(c["name"])
        cI0, cJ0 = cell_origin(lat0, lon0)
        with rwc.Cell(folder / f"{c['name']}.rwc") as cell:
            layers = [("elev", img)] + ([("wsurf", ws)] if "wsurf" in cell.layers else [])
            for lname, target in layers:
                raw = cell.read_all_raw(lname)
                i0 = (-(cI0 - Ia)) % step  # first local row on the step grid
                j0 = (-(cJ0 - Ja)) % step
                # Water: take any wsurf sample in the step x step block, so thin
                # rivers still show.
                if lname == "wsurf":
                    blk = (raw != NODATA)
                    hit = ndimage_maxpool(blk, step, i0, j0)
                    sub = np.where(hit, 1, NODATA).astype(np.int16)
                else:
                    sub = raw[i0::step, j0::step]
                gi = (cI0 + i0 - Ia) // step
                gj = (cJ0 + j0 - Ja) // step
                a0, b0 = max(gi, 0), max(gj, 0)
                a1, b1 = min(gi + sub.shape[0], H), min(gj + sub.shape[1], W)
                if a0 < a1 and b0 < b1:
                    target[a0:a1, b0:b1] = sub[a0 - gi:a1 - gi, b0 - gj:b1 - gj]
    nod = img == NODATA
    e = img.astype(np.float32) * SCALE
    e[nod] = 0
    lat_mid = math.radians((b["north"] + b["south"]) / 2)
    dy = step * 10.2924
    dx = dy * math.cos(lat_mid)
    g_south, g_east = np.gradient(e, dy, dx)   # rows run south
    dzde, dzdn = g_east, -g_south
    # Hillshade: surface normal . sun vector, sun from the north-west at 45 degrees.
    az, alt = math.radians(315), math.radians(45)
    sun = (math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt))
    norm = np.sqrt(dzde ** 2 + dzdn ** 2 + 1)
    hs = np.clip((-dzde * sun[0] - dzdn * sun[1] + sun[2]) / norm, 0, 1)
    # Land colours by height, multiplied by the shade.
    stops = np.array([0, 50, 200, 500, 900, 1300], dtype=np.float32)
    cols = np.array([[120, 170, 100], [140, 180, 105], [170, 175, 115],
                     [160, 140, 100], [150, 125, 110], [245, 245, 245]], dtype=np.float32)
    land = np.stack([np.interp(e, stops, cols[:, k]) for k in range(3)], -1)
    rgb = land * (0.35 + 0.75 * hs[..., None])
    sea = e < 0
    depth = np.clip(-e / 80, 0, 1)[..., None]
    sea_rgb = np.array([110, 170, 230]) * (1 - depth) + np.array([20, 50, 120]) * depth
    sea_rgb = sea_rgb * (0.85 + 0.15 * hs[..., None])
    rgb = np.where(sea[..., None], sea_rgb, rgb)
    rgb[nod] = (10, 20, 45)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    # Squeeze east-west so a pixel is square on the ground.
    xs = math.cos(lat_mid)
    im = im.resize((max(1, round(W * xs)), H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for name, lat, lon, _ in KNOWN:
        if not (b["south"] <= lat <= b["north"] and b["west"] <= lon <= b["east"]):
            continue
        y = (lat_to_I(lat) - Ia) / step
        x = (lon_to_J(lon) - Ja) / step * xs
        d.line((x - 6, y, x + 6, y), fill=(230, 30, 30), width=2)
        d.line((x, y - 6, x, y + 6), fill=(230, 30, 30), width=2)
        d.text((x + 8, y - 6), name, fill=(255, 255, 255))
    png.parent.mkdir(parents=True, exist_ok=True)
    im.save(png)
    print(f"  wrote {png} ({im.width} x {H} px, every {step}th sample, east-west scaled by cos(lat))")
    if water_png is None:
        return
    rgb2 = rgb.copy()
    rgb2[(ws != NODATA) & ~nod] = (0, 230, 230)
    wim = Image.fromarray(np.clip(rgb2, 0, 255).astype(np.uint8))
    wim = wim.resize((max(1, round(W * xs)), H), Image.NEAREST)
    d = ImageDraw.Draw(wim)
    for r in lines or []:
        if r["flags"] & 2:
            continue  # artificial paths: the area raster shows these
        v = r["v"]
        y = ((90.0 - v["lat"]) * SPD - Ia) / step
        x = ((v["lon"] + 180.0) * SPD - Ja) / step * xs
        col = (40, 90, 255) if not r["flags"] & 1 else (120, 150, 255)
        wpx = 1 if r["width"] < 10 else 2
        d.line(list(zip(x.tolist(), y.tolist())), fill=col, width=wpx)
    wim.save(water_png)
    print(f"  wrote {water_png}")


def ndimage_maxpool(mask, step, i0, j0):
    """True where any sample of the step x step block starting at (i0, j0) is set."""
    m = mask[i0:, j0:]
    h, w = m.shape[0] // step * step, m.shape[1] // step * step
    out = np.zeros(((m.shape[0] + step - 1) // step, (m.shape[1] + step - 1) // step), bool)
    out[:h // step, :w // step] = m[:h, :w].reshape(h // step, step, w // step, step).any(axis=(1, 3))
    return out


WATER_PLACES = [
    ("Alsea Bay", 44.4325, -124.0710, "about 1 m, salt"),
    ("Yaquina Bay", 44.6160, -124.0425, "about 1 m, salt"),
    ("Siuslaw estuary", 43.9738, -124.0941, "about 1 m, salt"),
    ("Fern Ridge Lake", 44.1150, -123.2950, "about 113 m (pool varies)"),
    ("Willamette, Corvallis", 44.5650, -123.2560, "about 62-65 m"),
    ("Lake Washington", 47.6200, -122.2600, "about 6 m (Ballard Locks pool)"),
    ("Lake Chelan", 47.9000, -120.2000, "about 335 m"),
    ("Columbia, Vancouver", 45.6100, -122.6700, "a few m"),
    ("Willapa Bay", 46.5500, -123.9700, "about 1 m, salt"),
    # California
    ("Salton Sea", 33.3000, -115.8300, "about -71 m (surface varies)"),
    ("Lake Tahoe", 39.0968, -120.0324, "about 1897 m"),
    ("Mono Lake", 38.0100, -119.0200, "about 1945 m"),
    ("Clear Lake", 39.0600, -122.8300, "about 404 m"),
    # Nevada
    ("Pyramid Lake", 40.0500, -119.5600, "about 1155-1160 m (surface varies)"),
    ("Walker Lake", 38.7000, -118.7200, "about 1190-1200 m (surface varies)"),
    ("Lake Mead", 36.1000, -114.7600, "about 320-370 m (pool varies)"),
    ("Lake Mohave", 35.4500, -114.6300, "about 195-197 m"),
]


def check_water(folder: Path, cov: dict, info: dict) -> tuple[bool, list]:
    ok = True
    p = folder / "water-lines.rwl"
    kind = cellsplit.KINDS["waterLines"]
    if p.exists():
        wl = cov.get("waterLines")
        data = p.read_bytes()
        if wl and "sha256" in wl and (len(data) != wl["bytes"] or hashlib.sha256(data).hexdigest() != wl["sha256"]):
            print("  water-lines.rwl: size/sha256 MISMATCH with coverage.json")
            ok = False
        _, recs = rwc.read_lines(p)
        size = len(data)
    elif cellsplit.cell_files(folder, kind):
        # per-cell files (checked against coverage.json in check_extra_files): every line once, as the mod reads them
        _, merged = cellsplit.read_cells(folder, kind)
        recs = []
        for _, rec in merged:
            n, w, d, flags = struct.unpack_from("<IffI", rec, 0)
            recs.append({"width": w, "depth": d, "flags": flags,
                         "v": np.frombuffer(rec, dtype=rwc.LINE_VERTEX, count=n, offset=16)})
        size = sum(f.stat().st_size for f in cellsplit.cell_files(folder, kind))
        print(f"  water lines from {len(cellsplit.cell_files(folder, kind))} cell file(s)")
    else:
        print("  no water-lines.rwl or per-cell .rwl files")
        return True, []
    store = rwc.CellStore(folder)
    nv = km = 0.0
    bad = {"n<2": 0, "width<1": 0, "depth<1": 0, "flags": 0, "rises": 0, "spacing>30m": 0,
           "outsideCoverage": 0}
    above_ground = clamp_above = 0
    suspects = []     # spot vertices above the 10 m ground: judged below against the lidar ground where there is any
    uphill = checked_dir = 0
    by_flag = {"perennial": 0, "intermittent": 0, "artificial": 0, "derived": 0}
    n_lake_path = 0
    for r in recs:
        v = r["v"]
        n = len(v)
        nv += n
        fl = r["flags"]
        by_flag["derived" if fl & 4 else "artificial" if fl & 2 else "intermittent" if fl & 1 else "perennial"] += 1
        n_lake_path += bool(fl & 8)
        bad["n<2"] += n < 2
        bad["width<1"] += r["width"] < 1
        bad["depth<1"] += r["depth"] < 1
        # FORMAT.md: bits 0-3 are defined (intermittent, artificial, derived, lake path); the rest must be 0.
        # A lake path (bit 3) is an artificial path (bit 1); a derived line (bit 2) is neither intermittent nor artificial.
        bad["flags"] += bool(fl & ~0xF) or bool(fl & 8 and not fl & 2) or bool(fl & 4 and fl & 3)
        bad["rises"] += bool(np.any(np.diff(v["surface"]) > 1e-6))
        kx = math.cos(math.radians(float(v["lat"].mean())))
        seg = np.hypot(np.diff(v["lon"]) * kx, np.diff(v["lat"])) * 111_195.0
        km += seg.sum() / 1000
        bad["spacing>30m"] += bool(np.any(seg > 30.5))
        # Spot checks on the first, middle and last vertex.
        for k in (0, n // 2, n - 1):
            lat, lon, s = float(v["lat"][k]), float(v["lon"][k]), float(v["surface"][k])
            cell = store.cell_for(lat, lon)
            g = None if cell is None else cell.value_at(*cell.index_of(lat, lon))
            if g is None:
                bad["outsideCoverage"] += 1
                continue
            in_area = "wsurf" in cell.layers and cell.value_at(*cell.index_of(lat, lon), "wsurf") is not None
            if s > g + 0.125 + 1e-6 and not in_area:
                if abs(s - 1.0) < 1e-6:
                    clamp_above += 1
                else:
                    suspects.append((lat, lon, s))
        if not r["flags"] & 6:   # derived lines follow the DEM's steepest descent, so direction is only checked on NHD lines
            a, b = store.sample(float(v["lat"][0]), float(v["lon"][0]), bilinear=False), \
                store.sample(float(v["lat"][-1]), float(v["lon"][-1]), bilinear=False)
            if a is not None and b is not None:
                checked_dir += 1
                uphill += b > a + 5
    store.close()
    # The 10 m ground is not the ground the mod builds on where a .rwd covers the place (the stream-snap step puts
    # surfaces on the lidar ground, which can stand above the 10 m one): there a vertex is above the ground only if it is
    # above the lidar ground too (snap.Ground: the 10 m ground plus the detail offset, as the mod samples it).
    cleared = 0
    if suspects:
        import snap
        gr = snap.Ground(folder)
        try:
            arr = np.array(suspects)
            blk = (np.floor((90.0 - arr[:, 0]) * snap.DS / snap.BLOCK) * 1_000_003 + np.floor((arr[:, 1] + 180.0) * snap.DS / snap.BLOCK))
            order = np.argsort(blk, kind="stable")
            arr = arr[order]
            lg = np.empty(len(arr))
            for a in range(0, len(arr), 5000):
                lg[a:a + 5000] = gr.sample(arr[a:a + 5000, 0], arr[a:a + 5000, 1])[0]
        finally:
            gr.close()
        covered = np.isfinite(lg)
        fine = covered & (arr[:, 2] <= lg + 0.125 + 1e-6)
        cleared = int(fine.sum())
        above_ground = len(arr) - cleared
        for lat, lon, sv, lgv in [(*a[:3], l) for a, l in zip(arr[~fine][:12], lg[~fine][:12])]:
            print(f"      above both grounds: {lat:.6f},{lon:.6f} surface {sv:.2f} lidar ground {lgv:.2f}")
    ok &= all(x == 0 for x in bad.values()) and above_ground == 0
    print(f"  water lines: {size:,} bytes, {len(recs)} lines "
          f"(perennial {by_flag['perennial']}, intermittent {by_flag['intermittent']}, "
          f"artificial {by_flag['artificial']} of which {n_lake_path} through lakes, derived {by_flag['derived']}), "
          f"{int(nv):,} vertices, {km:,.0f} km")
    print(f"    format checks: {bad}")
    print(f"    spot vertices above the ground outside areas: {above_ground} ({cleared} more are above the 10 m ground but not the lidar ground); "
          f"at the 1.0 m sea floor above lower ground: {clamp_above}")
    print(f"    flow direction: {uphill} of {checked_dir} non-artificial lines end >5 m above "
          f"their start in the baked elev")
    a = info.get("water", {}).get("areas", {})
    if a:
        print(f"  areas: {a.get('polygons')} polygons, {a.get('samples'):,} wsurf samples "
              f"(lakes {a.get('lakeSamples'):,}, rivers/estuaries {a.get('riverEstuarySamples'):,}, "
              f"tidal {a.get('tidalSamples'):,}); by FType {a.get('byType')}")
    return ok, recs


def water_places(store: rwc.CellStore) -> None:
    for name, lat, lon, expect in WATER_PLACES:
        cell = store.cell_for(lat, lon)
        if cell is None:
            continue
        if "wsurf" not in cell.layers:
            print(f"  {name:22s} no wsurf layer")
            continue
        i0, j0 = cell.index_of(lat, lon)
        best = None
        for rr in range(0, 31):  # search up to ~300 m for the nearest water sample
            for di in range(-rr, rr + 1):
                for dj in (-rr, rr) if abs(di) != rr else range(-rr, rr + 1):
                    i, j = i0 + di, j0 + dj
                    if 0 <= i < cell.spd and 0 <= j < cell.spd:
                        w = cell.value_at(i, j, "wsurf")
                        if w is not None:
                            best = (w, cell.value_at(i, j), rr)
                            break
                if best:
                    break
            if best:
                break
        if best is None:
            print(f"  {name:22s} {lat:.4f} {lon:.4f}: no water within 300 m   (expected {expect})")
        else:
            w, bed, rr = best
            print(f"  {name:22s} {lat:.4f} {lon:.4f}: surface {w:7.2f} m, bed {bed:7.2f} m"
                  f"{'' if rr == 0 else f' ({rr * 10} m away)'}{', salt' if w <= 1.5 else ''}"
                  f"   (expected {expect})")


HANG_DEEP_M = 14.0      # the baker's beds are at most 10 m deep (water.build_areas), so deeper water stands over ground that is no bed
# Reservoirs the DEM shows drawn down: the ground under the full pool is the real exposed bed, so a deep spot there is
# water, not water in the air. (south, west, north, east, why)
DEEP_OK = [
    (44.05, -120.80, 44.16, -120.60, "Prineville Reservoir: full pool about 986 m over a bed the 3DEP survey saw drawn down to about 972 m"),
]


def check_hanging(folder: Path, cov: dict) -> bool:
    """No lake or river area stands far above its bed (lakes.py), but for lakes with a surveyed bed and tidal water."""
    from concurrent.futures import ThreadPoolExecutor
    import lakebed
    import water
    surveyed = [lk["bbox"] for lk in json.loads(lakebed.TABLE.read_text())["lakes"]]

    def one(name):
        n, worst = 0, (0.0, None)
        with rwc.Cell(folder / f"{name}.rwc") as c:
            if "wsurf" not in c.layers:
                return name, 0, worst
            (me, _), (mw, wi) = c.layers["elev"], c.layers["wsurf"]
            for t in range(c.tps * c.tps):
                if not wi[t][1]:
                    continue
                tr, tc = divmod(t, c.tps)
                w = c.tile_raw(tr, tc, "wsurf")
                ws = w * np.float32(mw["scale"]) + mw["offset"]
                d = np.where((w != mw["nodata"]) & (ws > water.TIDAL_SURF_MAX), ws - (c.tile_raw(tr, tc, "elev") * np.float32(me["scale"]) + me["offset"]), 0)
                if d.max() <= HANG_DEEP_M:
                    continue
                i, j = np.nonzero(d > HANG_DEEP_M)
                la, lo = c.lat0 + 1 - (tr * c.ts + i + 0.5) / c.spd, c.lon0 + (tc * c.ts + j + 0.5) / c.spd
                out = np.ones(len(i), bool)
                for s, wst, nn, e in surveyed + [b[:4] for b in DEEP_OK]:
                    out &= ~((la > s) & (la < nn) & (lo > wst) & (lo < e))
                if out.any():
                    n += int(out.sum())
                    v = d[i, j] * out
                    k = int(v.argmax())
                    worst = max(worst, (float(v[k]), (round(float(la[k]), 5), round(float(lo[k]), 5))))
        return name, n, worst
    with ThreadPoolExecutor(4) as ex:
        res = [r for r in ex.map(one, [c["name"] for c in cov["cells"]]) if r[1]]
    if not res:
        print(f"    lakes: no water stands more than {HANG_DEEP_M:g} m over its bed")
        return True
    name, _, (d, at) = max(res, key=lambda r: r[2][0])
    print(f"    lakes: WATER IN THE AIR: {sum(r[1] for r in res)} samples in {len(res)} cell(s) stand more than {HANG_DEEP_M:g} m over the "
          f"ground, up to {d:.0f} m at {at} ({name}); `lakes.py fix` puts a finished bake right")
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=Path, default=None)
    ap.add_argument("--png", type=Path, default=HERE / "out" / "test-area-hillshade.png")
    ap.add_argument("--water-png", type=Path, default=HERE / "out" / "test-area-water.png")
    ap.add_argument("--step", type=int, default=0, help="render every Nth sample (default 8, or 32 past 12 cells)")
    ap.add_argument("--info", type=Path, default=None, help="the bake's last-bake.json (default out/last-bake.json)")
    ap.add_argument("--points", type=int, default=2000)
    args = ap.parse_args()
    info = json.loads(((args.info) or (HERE / "out" / "last-bake.json")).read_text())
    folder = args.cells or Path(info["out"])
    cov = json.loads((folder / "coverage.json").read_text())
    print(f"{folder}: {cov['description']}, elev {cov['elevMin']:g} .. {cov['elevMax']:g} m")
    ok = True
    print("(a) files:")
    ok &= check_files(folder, cov)
    ok &= check_extra_files(folder, cov)
    store = rwc.CellStore(folder)
    print("(a) against the source DEM:")
    ok &= check_against_source(store, info, args.points)
    print("(b) known places (bilinear):")
    known_places(store)
    print("(b) water places (nearest wsurf sample):")
    water_places(store)
    store.close()
    print("(a) water:")
    wok, recs = check_water(folder, cov, info)
    ok &= wok
    ok &= check_hanging(folder, cov)
    print("(c) hillshade:")
    step = args.step or (32 if len(cov.get("cells", [])) > 12 else 8)
    render(folder, cov, step, args.png, args.water_png, recs)
    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
