"""Real World data release: one archive per 1° cell plus a manifest, from a bake folder. No network, no upload.

    python tools/release/package_data.py CELLS DIST [--data-version V] [--description TEXT]
    python tools/release/package_data.py CELLS --check [--fix-coverage]

CELLS is a bake folder (the baker's output: coverage.json, <cell>.rwc, .rwv, .rwk, and the feature files, whole-bake
or per cell). DIST gets, for each 1° cell that has any file:

    <cell>.zip          all of that cell's files (the per-cell feature files are cut from whole-bake files on the fly,
                        in a temporary folder: CELLS is never changed), plus the licence notices its files need
    manifest.json       format and data version, the dataset's coverage fields, the datasets' licences and citations,
                        and per cell: name, bounds, archive size and SHA-256, layers, and each file's size and SHA-256
    LICENSE-roads.txt, LICENSE-buildings.txt, CREDITS-climate.txt, CREDITS-surface.txt, README.txt
                        the notices docs/DATA-LICENSES.md asks a published data package to carry

--check writes no release files (DIST is not needed): it reads every file of the bake and verifies it against
coverage.json (present, size, SHA-256; one bakeId and bake time per kind; files on disk that coverage.json does not
list) and prints per-layer and per-state totals. Exit status 1 when anything is wrong. --fix-coverage (with --check)
recomputes the size and SHA-256 of the entries whose file exists but no longer matches, and rewrites coverage.json
(first copying it to coverage.json.pre-fix-<UTC time>); it never touches a cell file, and never adds or removes entries.

Upload DIST's files as the assets of one GitHub release of the VS-RealWorld-Data repository; the mod's DataBaseUrl is
that release's download address (docs/PLAN.md "Data distribution"; the schema is in docs/FORMAT.md "Data release").
Archives are repeatable: the same files give byte-identical zips (fixed times and order).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "baker"))

import cellsplit  # noqa: E402
from grid import parse_cell_name  # noqa: E402

MANIFEST_VERSION = 1
# per extension: the coverage.json key (the manifest's "layer"), and whether the zip deflates it (the cells' tiles are
# zlib already; the feature files are raw coordinates and shrink by about half)
LAYERS = {
    ".rwc": ("cells", False),
    ".rwv": ("vegetation", False),
    ".rwk": ("climate", False),
    ".rws": ("surface", False),
    ".rwd": ("detail", False),
    ".rwg": ("geology", False),
    ".rwo": ("soil", False),
    ".rwf": ("fire", False),
    ".rwa": ("ownership", False),
    ".rwn": ("basins", False),
    ".rwl": ("waterLines", True),
    ".rwp": ("waterPoints", True),
    ".rwr": ("roads", True),
    ".rwb": ("buildings", True),
}
# vegetation overlays (tools/baker/vegetation-overlays.json): credited in a release whose .rwv cells hold one of the
# classes they paint (every .rwv header lists all classes and sources, so the headers cannot tell; the Joshua tree
# reaches Nevada, Arizona and Utah, a bake's buffer can reach a grove)
VEG_OVERLAYS = [
    ({"ca_giant_sequoia_grove"},
     ("National Park Service and USDA Forest Service, Pacific Southwest Region: Giant Sequoia Groves 2024 (NPS DataStore reference 2310715)",
      ["vegetation"], "Public domain (US Government work)", "Credit requested: National Park Service and USDA Forest Service, Pacific Southwest Region")),
    ({"ca_joshua_tree_woodland", "ca_fan_palm_oasis"},
     ("Little, E.L., Jr., Atlas of United States Trees (USGS digitized range maps: Yucca brevifolia, Washingtonia filifera)",
      ["vegetation"], "Public domain (US Government work)", "Credit requested: Little, E.L., Jr., Atlas of United States Trees, U.S. Geological Survey")),
]


def rwv_class_names(paths) -> set[str]:
    """The names of the vegetation classes that occur in these .rwv files (their tiles decompressed, the header's table)."""
    import zlib
    found = set()
    for p in paths:
        data = Path(p).read_bytes()
        if data[:4] != b"RWV1":
            continue
        (hl,) = struct.unpack_from("<I", data, 4)
        header = json.loads(data[8:8 + hl].decode("utf-8"))
        n, base, codes = header["tilesPerSide"], 8 + hl, set()
        for i in range(n * n):
            off, ln = struct.unpack_from("<QI", data, base + 12 * i)
            if ln:
                codes.update(zlib.decompress(data[off:off + ln]))
        found |= {header["classes"][str(c)] for c in codes if str(c) in header["classes"]}
    return found
ZIP_TIME = (1980, 1, 1, 0, 0, 0)
# the sea floor south of 37 N (California bakes only; coverage.json bathymetry.source names it)
SOCAL_CRM = ("NOAA NCEI U.S. Coastal Relief Model, Southern California version 2 (1 arc-second)", ["cells"],
             "Public domain (US Government work)",
             "National Geophysical Data Center, 2012, U.S. Coastal Relief Model - Southern California vers. 2, NOAA, "
             "https://doi.org/10.7289/V5V985ZM")
# the sources (docs/DATA-LICENSES.md): name, what it gives, licence, what a copy must say
DATASETS = [
    ("USGS 3DEP 1/3 arc-second DEM", ["cells"], "Public domain (US Government work)", "Credit requested: U.S. Geological Survey, 3D Elevation Program"),
    ("NOAA NCEI U.S. Coastal Relief Model, Vols. 8 and 7 (2025)", ["cells"], "Public domain (US Government work)",
     "NOAA National Centers for Environmental Information, U.S. Coastal Relief Model, https://doi.org/10.7289/V5H12ZXJ"),
    ("USGS NHDPlus High Resolution", ["cells", "waterLines", "waterPoints"], "Public domain (US Government work)", "Credit requested: U.S. Geological Survey"),
    ("USFWS National Wetlands Inventory", ["cells", "waterLines"], "Public domain (US Government work)", "Credit requested: U.S. Fish and Wildlife Service"),
    ("LANDFIRE (EVT LF2025, BpS LF2020, EVH LF2025)", ["vegetation"], "Public domain (US Government work)", "Credit requested: LANDFIRE, U.S. Geological Survey and USDA Forest Service"),
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def rwc_header(path: Path) -> dict:
    """A cell's header JSON ({} when it cannot be read: the bake time and baker version are then left out)."""
    try:
        with open(path, "rb") as f:
            head = f.read(8)
            if head[:4] != b"RWC1":
                return {}
            (n,) = struct.unpack("<I", head[4:8])
            return json.loads(f.read(n).decode("utf-8"))
    except (OSError, ValueError, struct.error):
        return {}


def feature_header(path: Path) -> dict:
    with open(path, "rb") as f:
        head = f.read(8)
        (n,) = struct.unpack("<I", head[4:8])
        return json.loads(f.read(n).decode("utf-8"))


def check_one_bake(src: Path, cov: dict, by_cell: dict, feature_dir: dict) -> list[str]:
    """Reasons the files do not belong to one bake: a kind whose files carry different bakeId or baked values, and a
    file whose size or SHA-256 differs from coverage.json (what a re-bake of a few cells leaves behind until
    coverage.json is rewritten). Files cut from a whole-bake file (in a temporary folder) match it by construction."""
    from cellsplit import KINDS
    problems = []
    by_ext = {}
    for paths in by_cell.values():
        for p in paths:
            by_ext.setdefault(p.suffix.lower(), []).append(p)
    for ext, paths in sorted(by_ext.items()):
        ids, times = {}, {}
        for p in paths:
            h = rwc_header(p) if ext == ".rwc" else (feature_header(p) if ext in {k.ext for k in KINDS.values()} else {})
            if h.get("bakeId") is not None:
                ids.setdefault(h["bakeId"], []).append(p.name)
            if h.get("baked") is not None:
                times.setdefault(h["baked"], []).append(p.name)
        for what, seen in (("bakeId", ids), ("baked", times)):
            if len(seen) > 1:
                problems.append(f"{ext} files carry {len(seen)} different {what} values: "
                                + "; ".join(f"{k} ({len(v)} file(s), e.g. {v[0]})" for k, v in sorted(seen.items())))
    listed = {}
    for c in cov.get("cells", []):
        listed[f"{c['name']}.rwc"] = c
    for k, ext in (("vegetation", ".rwv"), ("climate", ".rwk"), ("surface", ".rws"), ("detail", ".rwd"), ("geology", ".rwg"),
                   ("soil", ".rwo"), ("fire", ".rwf"), ("ownership", ".rwa"), ("basins", ".rwn")):
        for c in cov.get(k, {}).get("cells", []):
            listed[f"{c['name']}{ext}"] = c
    for k, kind in KINDS.items():
        for c in cov.get(k, {}).get("cells", []):
            listed[f"{c['name']}{kind.ext}"] = c
    for paths in by_cell.values():
        for p in paths:
            e = listed.get(p.name) if p.parent == src else None
            if e is None or "sha256" not in e:
                continue
            data = p.read_bytes()
            if len(data) != e.get("bytes", len(data)) or sha256_bytes(data) != e["sha256"]:
                problems.append(f"{p.name}: size or SHA-256 differs from coverage.json")
    return problems


CHECK_LAYERS = (("cells", ".rwc"), ("vegetation", ".rwv"), ("climate", ".rwk"), ("surface", ".rws"), ("detail", ".rwd"),
                ("geology", ".rwg"), ("soil", ".rwo"), ("fire", ".rwf"), ("ownership", ".rwa"), ("basins", ".rwn"),
                ("waterLines", ".rwl"), ("waterPoints", ".rwp"), ("roads", ".rwr"), ("buildings", ".rwb"))


def check_bake(src: Path, fix: bool = False, say=print) -> int:
    """Verify a bake folder against its coverage.json without writing release files. Returns the number of problems."""
    covp = src / "coverage.json"
    cov = json.loads(covp.read_text(encoding="utf-8"))
    problems, fixed = [], 0
    totals = {}          # layer -> [files, bytes]
    ids = {}             # ext -> {bakeId: n}
    bakes = {}           # ext -> {baked: n}
    listed = set()
    for layer, ext in CHECK_LAYERS:
        entries = cov.get("cells", []) if layer == "cells" else (cov.get(layer) or {}).get("cells", [])
        t = totals.setdefault(layer, [0, 0])
        for e in entries:
            fname = f"{e['name']}{ext}"
            listed.add(fname)
            p = src / fname
            if not p.exists():
                problems.append(f"{fname}: listed in coverage.json ({layer}) but missing")
                continue
            size = p.stat().st_size
            sha = hashlib.sha256()
            with open(p, "rb") as f:
                for b in iter(lambda: f.read(1 << 22), b""):
                    sha.update(b)
            sha = sha.hexdigest()
            t[0] += 1
            t[1] += size
            if "sha256" not in e:
                problems.append(f"{fname}: coverage.json has no sha256 for it")
            elif size != e.get("bytes") or sha != e["sha256"]:
                what = []
                if size != e.get("bytes"):
                    what.append(f"bytes {e.get('bytes')} -> {size}")
                if sha != e["sha256"]:
                    what.append("sha256 differs")
                if fix:
                    e["bytes"], e["sha256"] = size, sha
                    fixed += 1
                    problems.append(f"{fname}: {', '.join(what)} (fixed in coverage.json)")
                else:
                    problems.append(f"{fname}: {', '.join(what)}")
            h = rwc_header(p) if ext == ".rwc" else {}
            if ext in (".rwl", ".rwp", ".rwr", ".rwb"):
                try:
                    h = feature_header(p)
                except (OSError, ValueError, struct.error):
                    h = {}
            if h.get("bakeId") is not None:
                ids.setdefault(ext, {}).setdefault(h["bakeId"], []).append(fname)
            if h.get("baked") is not None:
                bakes.setdefault(ext, {}).setdefault(h["baked"], []).append(fname)
    for what, table in (("bakeId", ids), ("baked", bakes)):
        for ext, seen in sorted(table.items()):
            if len(seen) > 1:
                problems.append(f"{ext} files carry {len(seen)} different {what} values: "
                                + "; ".join(f"{k} ({len(v)} file(s), e.g. {v[0]})" for k, v in sorted(seen.items(), key=lambda kv: -len(kv[1]))))
    extras = sorted(p.name for p in src.iterdir() if p.suffix.lower() in {e for _, e in CHECK_LAYERS}
                    and cellsplit._CELL_RE.match(p.stem) and p.name not in listed)
    for n in extras:
        problems.append(f"{n}: on disk but not listed in coverage.json")
    if fixed:
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        shutil.copy2(covp, src / f"coverage.json.pre-fix-{stamp}")
        tmp = src / "coverage.json.tmp"
        tmp.write_text(json.dumps(cov, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
        os.replace(tmp, covp)
    region = (cov.get("region") or {}).get("id", "(no region)")
    say(f"{src}  region {region}  baked: " + ", ".join(f"{e[1:]} {len(s)} stamp(s)" for e, s in sorted(bakes.items())))
    say(f"{'layer':12} {'files':>6} {'MB':>10}")
    for layer, (n, b) in totals.items():
        if n:
            say(f"{layer:12} {n:6d} {b / 1e6:10.1f}")
    say(f"{'total':12} {sum(n for n, _ in totals.values()):6d} {sum(b for _, b in totals.values()) / 1e6:10.1f}  "
        f"({len(cov.get('cells', []))} cells in coverage.json)")
    for m in problems:
        say("  PROBLEM " + m)
    say(f"{len(problems)} problem(s)" + (f", {fixed} coverage entr{'y' if fixed == 1 else 'ies'} recomputed" if fixed else ""))
    return len(problems) - fixed


def notices(cov: dict, headers: dict) -> dict[str, str]:
    """The licence and credit files: name -> text."""
    out = {}
    method = ("How they were made (ODbL 4.6): the Real World baker (tools/baker in the Real World mod's source repository: "
              "{script} and cellsplit.py) builds them again from the extract named above.")
    for key, fname, what, script in (("roads", "LICENSE-roads.txt", "roads and railways (<cell>.rwr)", "roads.py"),
                                     ("buildings", "LICENSE-buildings.txt", "building footprints (<cell>.rwb)", "buildings.py")):
        h = headers.get(key)
        if not h:
            continue
        attr = h.get("attribution") or "© OpenStreetMap contributors"
        out[fname] = "\n".join([
            f"Real World map data: {what}",
            "",
            "These files are a database derived from OpenStreetMap"
            + (" and Microsoft US Building Footprints" if "Microsoft" in attr else "")
            + ". They are made available under the Open Database License (ODbL) 1.0:",
            "    https://opendatacommons.org/licenses/odbl/1-0/",
            "Any rights in individual contents of the database are licensed under the Database Contents License 1.0:",
            "    https://opendatacommons.org/licenses/dbcl/1-0/",
            "",
            f"Attribution: {attr}, ODbL 1.0 (https://www.openstreetmap.org/copyright).",
            "",
            "Sources: " + "; ".join(h.get("sources", [])),
            method.format(script=script),
            "They are kept apart from the other Real World data files, which are not under the ODbL.",
            "",
        ])
    cite = (cov.get("climate") or {}).get("citation")
    if cite:
        out["CREDITS-climate.txt"] = "\n".join([
            "Real World map data: climate (<cell>.rwk)",
            "",
            "PRISM 1991-2020 30-year normals (800 m annual mean temperature and precipitation, 4 km monthly).",
            cite,
            "",
            "PRISM's terms of use (https://prism.oregonstate.edu/terms): the data may be freely reproduced and distributed;",
            "the PRISM Group keeps its ownership; it is provided as is. Any description of its use must name the PRISM Group,",
            "its address and the date the data was accessed, as above.",
            "",
        ])
    surf = cov.get("surface") or {}
    if surf.get("attribution"):
        out["CREDITS-surface.txt"] = "\n".join([
            "Real World map data: coastal surface, beach sand and bare rock (<cell>.rws)",
            "",
            "Derived from ESA WorldCover 10 m 2021 v200 and the bake's own elevation (tools/baker/surface.py).",
            surf["attribution"],
            "",
            "The WorldCover product is licensed under Creative Commons Attribution 4.0 International",
            "(https://creativecommons.org/licenses/by/4.0/). Changes: the land-cover classes were resampled to the cells'",
            "1/10800 degree grid and combined with slope, roughness and distance to the sea into sand and rock classes.",
            "",
        ])
    return out


def readme(manifest: dict, note_files: list[str]) -> str:
    lines = [f"Real World map data, release {manifest['dataVersion']}"
             + (f" (region {manifest['region']['name']}, {manifest['region']['id']})" if "region" in manifest else ""), "",
             manifest.get("description", ""), "",
             "One archive per 1-degree cell (named by its south-west corner: n44w124 is 44-45 N, 124-123 W). The Real World",
             "mod downloads the cells a world needs on its first start and checks them against manifest.json; to install by",
             "hand, unpack the archives into VintagestoryData/ModData/realworld/cells/" + (manifest["region"]["id"] + "/" if "region" in manifest else "") + " (the mod writes coverage.json itself",
             "when it downloads; a hand install also needs the manifest's coverage fields, so prefer letting the mod do it).",
             "", "Sources and licences:"]
    for d in manifest["datasets"]:
        lines.append(f"- {d['name']} ({', '.join(d['layers'])}): {d['licence']}. {d['notice']}")
    lines += ["", "Licence notices in this release: " + ", ".join(note_files), ""]
    return "\n".join(lines)


def zip_cell(path: Path, files: list[tuple[str, bytes, bool]], level: int) -> None:
    tmp = path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w") as z:
        for name, data, deflate in files:
            zi = zipfile.ZipInfo(name, date_time=ZIP_TIME)
            zi.external_attr = 0o644 << 16
            zi.create_system = 0
            if deflate:
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, data, compresslevel=level)
            else:
                zi.compress_type = zipfile.ZIP_STORED
                z.writestr(zi, data)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cells", type=Path, help="the bake folder (read only)")
    ap.add_argument("dist", type=Path, nargs="?", help="the release folder to write (not needed with --check)")
    ap.add_argument("--check", action="store_true", help="verify the bake against its coverage.json and print totals; write no release files")
    ap.add_argument("--fix-coverage", action="store_true", help="with --check: recompute size and SHA-256 of entries whose file changed (coverage.json is backed up first)")
    ap.add_argument("--data-version", default=None, help="the release's data version (default: <region id>-<date of the bake>, or bake-<date> without a region)")
    ap.add_argument("--description", default=None, help="default: coverage.json's description")
    ap.add_argument("--level", type=int, default=9, help="deflate level for the feature files, default 9")
    ap.add_argument("--allow-mixed", action="store_true",
                    help="package anyway when the files are of different bakes or differ from coverage.json")
    ap.add_argument("--cells-only", default=None, metavar="N44W124,N44W123",
                    help="package only these 1-degree cells (a test release; the manifest then lists just them)")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    say = (lambda *x: None) if a.quiet else print
    if a.check:
        sys.exit(1 if check_bake(a.cells, a.fix_coverage) else 0)
    if a.dist is None:
        ap.error("DIST is required unless --check is given")
    src = a.cells
    cov = json.loads((src / "coverage.json").read_text())
    only = {c.strip().lower() for c in a.cells_only.split(",") if c.strip()} if a.cells_only else None
    region = cov.get("region")
    a.dist.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="rw-package-") as tmp:
        tmp = Path(tmp)
        # the feature files per cell: the folder's own cell files, or cut from its whole-bake files into tmp
        feature_dir = {}
        bake = {}
        for kind in cellsplit.KINDS.values():
            if cellsplit.cell_files(src, kind):
                feature_dir[kind.ext] = src
            elif (src / kind.whole).exists():
                cellsplit.split_kind(src / kind.whole, tmp, kind, log=lambda m: None)
                feature_dir[kind.ext] = tmp
                say(f"  {kind.whole}: cut into {len(cellsplit.cell_files(tmp, kind))} cell file(s)")
        by_cell: dict[str, list[Path]] = {}
        for ext in (".rwc", ".rwv", ".rwk", ".rws", ".rwd", ".rwg", ".rwo", ".rwf", ".rwa", ".rwn"):
            for p in sorted(src.glob("*" + ext)):
                if cellsplit._CELL_RE.match(p.stem) and (only is None or p.stem.lower() in only):
                    by_cell.setdefault(p.stem.lower(), []).append(p)
        headers = {}
        for kind in cellsplit.KINDS.values():
            d = feature_dir.get(kind.ext)
            if d is None:
                continue
            for p in cellsplit.cell_files(d, kind):
                if only is not None and p.stem.lower() not in only:
                    continue
                by_cell.setdefault(p.stem.lower(), []).append(p)
                h = feature_header(p)
                headers.setdefault(kind.key, h)
                bake[kind.key] = {"format": h["format"], "count": h["total"], "bakeId": h["bakeId"]}
        if not by_cell:
            sys.exit(f"no cell files in {src}")
        problems = check_one_bake(src, cov, by_cell, feature_dir)
        if problems:
            for m in problems:
                print("  " + m, file=sys.stderr)
            if not a.allow_mixed:
                sys.exit("the files are not one bake (see above); bake again or pass --allow-mixed")
        notes = notices(cov, headers)
        rwc_cells = {c["name"]: c for c in cov.get("cells", [])}
        baked = None
        for p in sorted(src.glob("*.rwc")):
            h = rwc_header(p)
            baked = baked or h.get("baked")
            bake.setdefault("bakerVersion", h.get("bakerVersion"))
        stamp = (baked or dt.datetime.now(dt.timezone.utc).isoformat())[:10]
        version = a.data_version or ((region["id"] if region else "bake") + "-" + stamp)

        cells = []
        total = 0
        say(f"{'cell':8} {'layers':54} {'files MB':>9} {'zip MB':>8}")
        for name in sorted(by_cell):
            lat0, lon0 = parse_cell_name(name)
            files, entries, layers, raw = [], [], [], 0
            for p in sorted(by_cell[name], key=lambda p: list(LAYERS).index(p.suffix.lower())):
                layer, deflate = LAYERS[p.suffix.lower()]
                data = p.read_bytes()
                e = {"name": f"{name}{p.suffix.lower()}", "layer": layer, "bytes": len(data), "sha256": sha256_bytes(data)}
                if layer in ("waterLines", "waterPoints", "roads", "buildings"):
                    e["count"] = feature_header(p)["count"]
                files.append((e["name"], data, deflate))
                entries.append(e)
                layers.append(layer)
                raw += len(data)
            for fname, needs in (("LICENSE-roads.txt", "roads"), ("LICENSE-buildings.txt", "buildings"), ("CREDITS-climate.txt", "climate"),
                                ("CREDITS-surface.txt", "surface")):
                if needs in layers and fname in notes:
                    data = notes[fname].encode("utf-8")
                    files.append((fname, data, True))
                    entries.append({"name": fname, "layer": "notice", "bytes": len(data), "sha256": sha256_bytes(data)})
            zpath = a.dist / f"{name}.zip"
            zip_cell(zpath, files, a.level)
            zdata = zpath.read_bytes()
            cell = {"name": name, "file": zpath.name,
                    "bounds": {"south": lat0, "west": lon0, "north": lat0 + 1, "east": lon0 + 1},
                    "bytes": len(zdata), "sha256": sha256_bytes(zdata), "rawBytes": raw, "layers": layers, "files": entries}
            if name in rwc_cells:
                cell["elevMin"], cell["elevMax"] = rwc_cells[name]["elevMin"], rwc_cells[name]["elevMax"]
            cells.append(cell)
            total += len(zdata)
            say(f"{name:8} {', '.join(layers):54} {raw / 1e6:9.1f} {len(zdata) / 1e6:8.1f}")
        say(f"{len(cells)} cell archive(s), {total / 1e6:.1f} MB")

        coverage = {k: cov[k] for k in ("region", "bounds", "elevMin", "elevMax", "openSeaDepthM", "bathymetry", "lakeBathymetry") if k in cov}
        for key, info in bake.items():
            if key == "bakerVersion":
                continue
            coverage[key] = dict(info, **{k: v for k, v in headers[key].items() if k in ("licence", "attribution")})
        if "vegetation" in cov:
            coverage["vegetation"] = {k: v for k, v in cov["vegetation"].items() if k != "cells"}
        if "climate" in cov:
            coverage["climate"] = {k: v for k, v in cov["climate"].items() if k != "cells"}
        if "surface" in cov:
            coverage["surface"] = {k: v for k, v in cov["surface"].items() if k != "cells"}
        for key in ("detail", "geology", "soil", "fire", "ownership", "basins"):
            if key in cov:
                coverage[key] = {k: v for k, v in cov[key].items() if k != "cells"}
        datasets = [{"name": n, "layers": l, "licence": lic, "notice": note} for n, l, lic, note in DATASETS]
        if "Southern California" in str((cov.get("bathymetry") or {}).get("source", "")):
            # a bake south of 37 N also reads the Southern California CRM (tools/baker/source_crm.py, crm_socal_1as_vers2.nc)
            datasets.append({"name": SOCAL_CRM[0], "layers": SOCAL_CRM[1], "licence": SOCAL_CRM[2], "notice": SOCAL_CRM[3]})
        veg_classes = rwv_class_names(p for paths in by_cell.values() for p in paths if p.suffix.lower() == ".rwv")
        for classes, (n, l, lic, note) in VEG_OVERLAYS:
            if classes & veg_classes:
                datasets.append({"name": n, "layers": l, "licence": lic, "notice": note})
        if "climate" in cov:
            datasets.append({"name": "PRISM 1991-2020 30-year normals", "layers": ["climate"],
                             "licence": "PRISM terms of use (https://prism.oregonstate.edu/terms): freely reproduced and distributed, with a citation",
                             "notice": cov["climate"].get("citation", ""), "file": "CREDITS-climate.txt"})
        if "surface" in cov:
            datasets.append({"name": "ESA WorldCover 10 m 2021 v200", "layers": ["surface"], "licence": "CC-BY-4.0",
                             "notice": cov["surface"].get("attribution", ""), "file": "CREDITS-surface.txt"})
        for key, what in (("geology", "geology"), ("soil", "soil"), ("fire", "fire")):
            c = cov.get(key) or {}
            if c.get("attribution") or c.get("sources"):
                srcs = c.get("source") or "; ".join(x if isinstance(x, str) else x.get("name", "") for x in c.get("sources", []))
                datasets.append({"name": f"{what} ({srcs})" if srcs else what, "layers": [key], "licence": c.get("licence", ""),
                                 "notice": c.get("attribution", "")})
        for lake in cov.get("lakeBathymetry", []):
            datasets.append({"name": f"{lake['name']} bathymetry", "layers": ["cells"], "licence": lake["licence"], "notice": lake["citation"]})
        for d in (cov.get("detail") or {}).get("datasets", []):
            datasets.append({"name": d["name"], "layers": ["detail"], "licence": d["licence"], "notice": d["citation"]})
        for key, fname in (("roads", "LICENSE-roads.txt"), ("buildings", "LICENSE-buildings.txt")):
            if key in headers:
                datasets.append({"name": "OpenStreetMap" + (" and Microsoft US Building Footprints" if "Microsoft" in headers[key].get("attribution", "") else ""),
                                 "layers": [key], "licence": "ODbL-1.0", "notice": headers[key].get("attribution", ""), "file": fname})
        manifest = {
            "manifest": MANIFEST_VERSION,
            "format": cellsplit.CELL_FORMAT,
            "dataVersion": version,
            "description": a.description or cov.get("description", ""),
            "bakerVersion": bake.get("bakerVersion"),
            "baked": baked,
            "created": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "coverage": coverage,
            "datasets": datasets,
            "notices": sorted(notes),
            "cells": cells,
        }
        if region:
            manifest["region"] = {k: region[k] for k in ("id", "name", "state", "bufferKm") if k in region}
        for fname, text in notes.items():
            (a.dist / fname).write_text(text, encoding="utf-8", newline="\n")
        (a.dist / "README.txt").write_text(readme(manifest, sorted(notes)), encoding="utf-8", newline="\n")
        tmpm = a.dist / "manifest.json.tmp"
        tmpm.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
        os.replace(tmpm, a.dist / "manifest.json")
        keep = {c["file"] for c in cells}
        # a test release (--cells-only) leaves the other archives alone: DIST may hold a full release's
        for old in a.dist.glob("*.zip") if only is None else ():
            if old.name not in keep:
                say(f"  removing {old.name} (not in this release)")
                old.unlink()
        say(f"wrote {a.dist / 'manifest.json'}: data version {version}")


if __name__ == "__main__":
    main()
