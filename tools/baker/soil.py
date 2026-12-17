"""Soil: texture and fertility of the ground, from the USDA NRCS U.S. General Soil Map (STATSGO2), a public-domain
US Government work. One uint8 per 1/3600 degree sample (1 arc-second, about 30 m) in <cell>.rwo, in the .rwv layout
(docs/FORMAT.md "Vegetation" and "Soil").

    python -I tools/baker/soil.py CELLS --cache D:/RealWorld/baker-cache [--only CELL ...] [--jobs N]

CELLS is a bake folder (coverage.json and the cells); the .rwo files and the coverage.json "soil" entry go into it.
Not yet part of bake.py (run it after the cells are in place).

Data: the published state files wss_gsmsoil_<ST>_[2016-10-13].zip (shapefile of map unit polygons plus the tabular
database), downloaded whole once into <cache>/soil/raw (Oregon and the four neighbouring states, for the 15 km around
Oregon the bake covers). Nothing is ever asked of a web service about a place. The zips are untrusted data: they are
only read (zipfile, csv, shapefile), never run.

Value: fertility (1 very low, 2 low, 3 medium, 4 high) + 4 * texture, with texture 0 loam (the normal soil of the map
unit's surface horizon), 1 sand, 2 gravel (gravelly, cobbly or stony), 3 clay, 4 peat (or muck), 5 rock (outcrop,
lava, rubble, badland, or a very shallow soil: lithic bedrock within SHALLOW_CM). 0 is no data (water, built-up land
without a soil, outside the survey). So 1..24: v = fertility + 4 * texture, fertility = ((v - 1) % 4) + 1,
texture = (v - 1) // 4.

How: each map unit (a polygon) holds components (soil series) with a percentage (comppct_r). Each component gets a
texture and a fertility from its horizons (sand, silt, clay and coarse-fragment percentages, organic matter, pH, cation
exchange capacity of the top 25 cm) and the depth to bedrock (corestrictions), drainage and non-irrigated land
capability class (nirrcapcl, USDA's own 1 to 8 rating of how well a soil farms). Within a polygon the components are
spread over the ground by smooth noise (about 100 to 250 m patches), a component taking the share of its percentage, so
a mountain unit with 10 % rock outcrop has patches of rock, not a salt-and-pepper of 30 m samples.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import math
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from vegetation import write_rwv, sha256_file  # noqa: E402

SPD = 3600
TILE = 360
EXT = ".rwo"
VERSION = "1.0"
STATES = ["OR", "WA", "ID", "NV", "CA"]      # the default without a folder; a bake uses source_census.folder_states
URL = "https://websoilsurvey.sc.egov.usda.gov/DSD/Download/Cache/STATSGO2/wss_gsmsoil_{st}_[2016-10-13].zip"
SOURCE_NAME = "USDA NRCS U.S. General Soil Map (STATSGO2), 2016 release, public domain"
ATTRIBUTION = "Soil data: USDA Natural Resources Conservation Service, U.S. General Soil Map (STATSGO2); public domain."

SCORES = None            # tuning hook: a list collects (mukey, score, texture, percent) of every component

LOAM, SAND, GRAVEL, CLAY, PEAT, ROCK = range(6)
TEXTURES = ["loam", "sand", "gravel", "clay", "peat", "rock"]
FERTILITIES = ["verylow", "low", "medium", "high"]
CLASSES = {str(f + 4 * t): f"{TEXTURES[t]}-{FERTILITIES[f - 1]}" for t in range(6) for f in range(1, 5)}

SHALLOW_CM = 30          # lithic bedrock this close to the surface: rock (a thin skin of soil on stone)
TOP_CM = 25              # the surface horizons: the top 25 cm
COARSE_PCT = 40          # more than this share of rock fragments (over 2 mm) in the surface: gravel/stony
CLAY_PCT = 40            # clay class (clay, silty clay, sandy clay)
ORGANIC_OM = 20.0        # a horizon with this much organic matter is organic (peat, muck, litter)
PEAT_CM = 40             # organic from the surface down this far: peat
# fertility score cut-offs (see fertility_score): tuned so Oregon's shares stay near vanilla's (docs/GAMEPLAY.md)
CUT_LOW, CUT_MEDIUM, CUT_HIGH = 0.8, 2.3, 4.8

COARSE_WORDS = ("gravelly", "cobbly", "stony", "bouldery", "channery", "flaggy", "shaly", "very gravelly", "extremely",
                "rubbly", "rubble", "skeletal")
ROCK_NAMES = ("rock outcrop", "lava", "badland", "terrace escarpment", "rockland", "rock land")
GRAVEL_NAMES = ("rubble", "riverwash")
SAND_NAMES = ("dune land",)
SKIP_NAMES = ("water", "urban", "pits", "dump", "gravel pit", "borrow", "udorthents")


# ------------------------------------------------------------------------------------------ the tables

def _fl(s: str):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


class Tables:
    """The tabular files of the state zips, read as data with the csv module (columns from mstabcol.txt)."""

    FILES = {"comp.txt": "component", "chorizon.txt": "chorizon", "chtexgrp.txt": "chtexturegrp",
             "chtextur.txt": "chtexture", "crstrcts.txt": "corestrictions", "mapunit.txt": "mapunit"}

    def __init__(self, zips: list[Path]):
        self.comp: list[dict] = []
        self.hor: dict[str, list[dict]] = {}
        self.res: dict[str, list[dict]] = {}
        self.mu: dict[str, str] = {}
        chtg: dict[str, str] = {}                 # chtgkey -> chkey for the representative texture groups
        chkey_tex: dict[str, list[str]] = {}
        tex_of_group: dict[str, list[str]] = {}
        for z in zips:
            with zipfile.ZipFile(z) as zf:
                names = {Path(n).name: n for n in zf.namelist() if "/tabular/" in n}
                cols: dict[str, dict[str, int]] = {}
                for r in csv.reader(io.TextIOWrapper(zf.open(names["mstabcol.txt"]), encoding="utf-8-sig"), delimiter="|"):
                    cols.setdefault(r[0], {})[r[2]] = int(r[1]) - 1
                for fn, tab in self.FILES.items():
                    c = cols[tab]
                    for r in csv.reader(io.TextIOWrapper(zf.open(names[fn]), encoding="utf-8-sig"), delimiter="|"):
                        d = {k: r[i] for k, i in c.items() if i < len(r)}
                        if tab == "component":
                            self.comp.append(d)
                        elif tab == "chorizon":
                            self.hor.setdefault(d["cokey"], []).append(d)
                        elif tab == "corestrictions":
                            self.res.setdefault(d["cokey"], []).append(d)
                        elif tab == "chtexturegrp":
                            if d["rvindicator"].strip().lower() == "yes":
                                chtg[d["chtgkey"]] = d["chkey"]
                                chkey_tex.setdefault(d["chkey"], []).append(d["texture"])
                        elif tab == "chtexture":
                            tex_of_group.setdefault(d["chtgkey"], []).append(d["texcl"])
        self.texture = chkey_tex            # chkey -> ["CBV-SL", ...]
        self.texcl = {chtg[g]: v for g, v in tex_of_group.items() if g in chtg}   # chkey -> ["Sandy loam", ...]


def derive(c: dict, tb: Tables):
    """(texture, fertility 1..4, percent) of one component, or None where it is no ground (water, built-up land)."""
    name = c["compname"].strip().lower()
    pct = _fl(c["comppct_r"])
    if not pct or pct <= 0:
        return None
    if any(name == w or name.startswith(w) for w in SKIP_NAMES):
        return None
    if any(w in name for w in ROCK_NAMES):
        return ROCK, 1, pct
    if any(w in name for w in GRAVEL_NAMES):
        return GRAVEL, 1, pct
    if any(w in name for w in SAND_NAMES):
        return SAND, 1, pct
    hors = sorted(tb.hor.get(c["cokey"], []), key=lambda h: _fl(h["hzdept_r"]) or 0.0)
    depth_bed = None
    for r in tb.res.get(c["cokey"], []):
        if r["reskind"] in ("Lithic bedrock", "Paralithic bedrock", "Densic material"):
            d = _fl(r["resdept_r"])
            if d is not None and (depth_bed is None or d < depth_bed):
                depth_bed = d
    max_bottom = max([_fl(h["hzdepb_r"]) or 0.0 for h in hors] or [0.0])
    if depth_bed is None and hors and max_bottom < 50:
        depth_bed = max_bottom
    # organic cover: horizons organic from the surface down
    org_cm = 0.0
    mineral = []
    for h in hors:
        t, b = _fl(h["hzdept_r"]) or 0.0, _fl(h["hzdepb_r"])
        om = _fl(h["om_r"])
        organic = (om is not None and om >= ORGANIC_OM) or h["hzname"].strip().upper().startswith("O")
        if organic and t <= org_cm + 1 and b is not None:
            org_cm = max(org_cm, b)
        elif not organic:
            mineral.append(h)
    hist = c["taxorder"] == "Histosols"
    if hist or org_cm >= PEAT_CM:
        return PEAT, 3, pct
    # mineral surface: horizons within TOP_CM below the organic cover, weighted by thickness
    w_sum = 0.0
    acc = {"om": 0.0, "sand": 0.0, "silt": 0.0, "clay": 0.0, "ph": 0.0, "cec": 0.0, "pass10": 0.0}
    cnt = {k: 0.0 for k in acc}
    words = ""
    texcls = ""
    for h in mineral:
        t, b = _fl(h["hzdept_r"]) or 0.0, _fl(h["hzdepb_r"])
        if b is None or t >= org_cm + TOP_CM:
            continue
        w = max(1.0, min(b, org_cm + TOP_CM) - max(t, org_cm))
        for key, col in (("om", "om_r"), ("sand", "sandtotal_r"), ("silt", "silttotal_r"), ("clay", "claytotal_r"),
                         ("ph", "ph1to1h2o_r"), ("cec", "cec7_r"), ("pass10", "sieveno10_r")):
            v = _fl(h[col])
            if v is not None:
                acc[key] += v * w
                cnt[key] += w
        if not words:
            words = " ".join(tb.texture.get(h["chkey"], [])).lower()
            texcls = " ".join(tb.texcl.get(h["chkey"], [])).lower()
        w_sum += w
    m = {k: (acc[k] / cnt[k] if cnt[k] else None) for k in acc}
    sand, silt, clay = m["sand"], m["silt"], m["clay"]
    coarse = 100.0 - m["pass10"] if m["pass10"] is not None else None
    # texture
    tex = LOAM
    modifier = any(wd in words for wd in COARSE_WORDS)
    if depth_bed is not None and depth_bed < SHALLOW_CM:
        tex = ROCK
    elif (coarse is not None and coarse >= COARSE_PCT) or (modifier and (coarse is None or coarse >= 25)):
        tex = GRAVEL
    elif sand is not None and silt is not None and clay is not None and silt + 2 * clay < 30 and sand >= 70:
        tex = SAND
    elif clay is not None and clay >= CLAY_PCT:
        tex = CLAY
    elif sand is None and texcls.strip() in ("sand", "coarse sand", "fine sand", "loamy sand", "loamy coarse sand", "loamy fine sand"):
        tex = SAND
    elif clay is None and texcls.strip() in ("clay", "silty clay", "sandy clay"):
        tex = CLAY
    if SCORES is not None:
        SCORES.append((c['mukey'], fertility_score(c, m, tex, depth_bed), tex, pct))
    return tex, fertility(c, m, tex, depth_bed), pct


def fertility(c: dict, m: dict, tex: int, depth_bed) -> int:
    return fertility_class(fertility_score(c, m, tex, depth_bed))


def fertility_class(s: float) -> int:
    return 4 if s >= CUT_HIGH else 3 if s >= CUT_MEDIUM else 2 if s >= CUT_LOW else 1


def fertility_score(c: dict, m: dict, tex: int, depth_bed) -> float:
    s = 0.0
    cap = _fl(c["nirrcapcl"])
    s += {1: 3.0, 2: 2.6, 3: 2.0, 4: 1.4, 5: 1.0, 6: 0.5, 7: 0.0, 8: -0.5}.get(int(cap), 0.4) if cap else 0.4
    om = m["om"]
    if om is not None:
        s += 0.0 if om < 1 else 0.5 if om < 2 else 1.0 if om < 3.5 else 1.5
    cec = m["cec"]
    if cec is not None:
        s += 1.0 if cec >= 20 else 0.5 if cec >= 10 else 0.0
    ph = m["ph"]
    if ph is not None:
        s += 0.5 if 5.5 <= ph <= 7.8 else -0.3 if ph < 5.0 else -0.5 if ph > 8.4 else 0.0
    if depth_bed is None:
        s += 1.0
    else:
        s += 1.0 if depth_bed >= 100 else 0.5 if depth_bed >= 50 else -0.5 if depth_bed >= 25 else -1.0
    dr = c["drainagecl"].lower()
    if dr.startswith("excessively"):
        s -= 0.5
    elif dr.startswith("very poorly"):
        s -= 0.3
    if c["taxorder"] == "Aridisols":
        s -= 0.5
    s += {SAND: -1.0, GRAVEL: -0.4, ROCK: -1.5}.get(tex, 0.0)
    return s


class Palette:
    """Per map unit key: its components' codes and cumulative shares (rows = polygons, K columns, padded)."""

    def __init__(self, tb: Tables):
        by_mu: dict[str, list[tuple[int, int]]] = {}
        all_pct: dict[str, float] = {}
        for c in tb.comp:
            pc = _fl(c["comppct_r"]) or 0.0
            all_pct[c["mukey"]] = all_pct.get(c["mukey"], 0.0) + pc
            r = derive(c, tb)
            if r is None:
                continue
            tex, fert, pct = r
            by_mu.setdefault(c["mukey"], []).append((tex * 4 + fert, pct))
        self.keys = sorted(by_mu)
        self.index = {k: i + 1 for i, k in enumerate(self.keys)}
        K = max((len(v) for v in by_mu.values()), default=1)
        self.code = np.zeros((len(self.keys) + 1, K), dtype=np.uint8)
        self.cum = np.ones((len(self.keys) + 1, K), dtype=np.float32)
        for k, comps in by_mu.items():
            i = self.index[k]
            tot = all_pct[k]
            comps.sort(key=lambda t: -t[1])
            acc = 0.0
            for j, (code, p) in enumerate(comps):
                acc += p / tot
                self.code[i, j] = code
                self.cum[i, j] = min(acc, 1.0)
            # the share of skipped components (water, built-up land) is no data: slots past the last are 0 and the
            # samples beyond the last cumulative share fall in the first of them
            if len(comps) < K:
                self.cum[i, len(comps):] = 1.0
                self.code[i, len(comps):] = 0
            else:
                self.cum[i, K - 1] = 1.0 if acc >= 0.999 else self.cum[i, K - 1]


# ------------------------------------------------------------------------------------------ noise

def _hash(ix: np.ndarray, iz: np.ndarray, salt: int) -> np.ndarray:
    h = ix.astype(np.uint32) * np.uint32(0x8DA6B343) ^ iz.astype(np.uint32) * np.uint32(0xD8163841) ^ np.uint32(salt * 0xCB1AB31F & 0xFFFFFFFF)
    h ^= h >> np.uint32(15)
    h *= np.uint32(0x2C1B3C6D)
    h ^= h >> np.uint32(12)
    h *= np.uint32(0x297A2D39)
    h ^= h >> np.uint32(15)
    return h.astype(np.float32) / np.float32(4294967295.0)


def value_noise(I: np.ndarray, J: np.ndarray, lattice: int, salt: int) -> np.ndarray:
    """Smooth value noise in [0, 1] at global sample rows I (column vector) and columns J (row vector)."""
    ii = np.floor_divide(I, lattice)
    jj = np.floor_divide(J, lattice)
    fi = ((I - ii * lattice) / lattice).astype(np.float32)
    fj = ((J - jj * lattice) / lattice).astype(np.float32)
    fi = fi * fi * (3 - 2 * fi)
    fj = fj * fj * (3 - 2 * fj)
    a = _hash(ii, jj, salt)
    b = _hash(ii, jj + 1, salt)
    c = _hash(ii + 1, jj, salt)
    d = _hash(ii + 1, jj + 1, salt)
    top = a + (b - a) * fj
    bot = c + (d - c) * fj
    return top + (bot - top) * fi


def patch_noise(I0: int, J0: int, n: int) -> np.ndarray:
    I = (I0 + np.arange(n, dtype=np.int64))[:, None]
    J = (J0 + np.arange(n, dtype=np.int64))[None, :]
    return 0.65 * value_noise(I, J, 7, 0x71) + 0.35 * value_noise(I, J, 3, 0x72)


_QUANT = None


def uniform_patches(I0: int, J0: int, n: int) -> np.ndarray:
    """patch_noise mapped to a uniform [0, 1) by its own distribution (measured once on a large patch), so a component of
    p percent gets about p percent of the ground."""
    global _QUANT
    if _QUANT is None:
        s = np.sort(patch_noise(1_000_000, 2_000_000, 2400).ravel())
        _QUANT = s[np.linspace(0, len(s) - 1, 4097).astype(np.int64)]
    v = patch_noise(I0, J0, n)
    u = np.interp(v, _QUANT, np.linspace(0, 1, len(_QUANT))).astype(np.float32)
    return np.minimum(u, np.float32(0.999999))


# ------------------------------------------------------------------------------------------ the cells

_G: dict = {}


def _init(zip_paths, state_dir):
    try:
        _init2(zip_paths, state_dir)
    except BaseException:
        import traceback
        traceback.print_exc()
        sys.stderr.flush()
        raise


def _init2(zip_paths, state_dir):
    from shapely import STRtree, from_wkb
    import pyogrio.raw as pr
    tb = Tables([Path(z) for z in zip_paths])
    pal = Palette(tb)
    geoms, idx = [], []
    for z in zip_paths:
        with zipfile.ZipFile(z) as zf:
            base = [n for n in zf.namelist() if n.endswith("/spatial/" + _shp_stem(zf) + ".shp")][0][:-4]
            files = {ext: zf.read(base + ext) for ext in (".shp", ".shx", ".dbf")}
        tmp = Path(state_dir) / f"{Path(z).stem}.{os.getpid()}.spatial"
        tmp.mkdir(parents=True, exist_ok=True)
        for ext, data in files.items():
            (tmp / ("s" + ext)).write_bytes(data)
        meta, fids, wkb, fields = pr.read(str(tmp / "s.shp"), columns=["MUKEY"])
        names = [str(f).lower() for f in meta["fields"]]
        mk = fields[names.index("mukey")]
        for g, k in zip(wkb, mk):
            geoms.append(from_wkb(g))
            idx.append(pal.index.get(str(k).strip(), 0))
    _G.update(pal=pal, geoms=np.array(geoms, dtype=object), idx=np.array(idx, dtype=np.int32), tree=STRtree(geoms))


def _shp_stem(zf):
    for n in zf.namelist():
        if n.endswith(".shp") and "/spatial/" in n:
            return Path(n).stem
    raise KeyError("no shapefile")


def make_cell(name: str, lat0: int, lon0: int) -> np.ndarray:
    from rasterio import features
    from rasterio.transform import from_origin
    from shapely import box
    pal: Palette = _G["pal"]
    hits = _G["tree"].query(box(lon0, lat0, lon0 + 1, lat0 + 1))
    out = np.zeros((SPD, SPD), dtype=np.uint8)
    if len(hits) == 0:
        return out
    shapes = [(_G["geoms"][h], int(_G["idx"][h])) for h in hits if _G["idx"][h] > 0]
    if not shapes:
        return out
    poly = features.rasterize(shapes, out_shape=(SPD, SPD), transform=from_origin(lon0, lat0 + 1, 1 / SPD, 1 / SPD),
                              fill=0, dtype="int32")
    I0 = int(round((90 - (lat0 + 1)) * SPD))
    J0 = int(round((lon0 + 180) * SPD))
    u = uniform_patches(I0, J0, SPD)
    K = pal.code.shape[1]
    code = pal.code[poly, K - 1]
    for k in range(K - 2, -1, -1):
        code = np.where(u < pal.cum[poly, k], pal.code[poly, k], code)
    code[poly == 0] = 0
    return code.astype(np.uint8)


def _run_cell(args):
    name, lat0, lon0, folder, baked = args
    t0 = time.time()
    arr = make_cell(name, lat0, lon0)
    if not arr.any():
        return name, None, np.zeros(25, dtype=np.int64), time.time() - t0
    counts = np.bincount(arr.ravel(), minlength=25).astype(np.int64)
    header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": SPD, "tileSize": TILE,
              "tilesPerSide": SPD // TILE, "nodata": 0, "classes": CLASSES,
              "sources": [SOURCE_NAME], "attribution": ATTRIBUTION, "baked": baked, "bakerVersion": "soil",
              "soilVersion": VERSION}
    path = Path(folder) / f"{name}{EXT}"
    new = path.with_name(path.name + ".new")
    size = write_rwv(new, header, np.ascontiguousarray(arr), tile=TILE)
    new.replace(path)
    return name, {"name": name, "bytes": size, "sha256": sha256_file(path)}, counts, time.time() - t0


def download(cache: Path, log=print, states=None) -> list[Path]:
    import requests
    raw = cache / "soil" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    out = []
    for st in (states or STATES):
        p = raw / f"wss_gsmsoil_{st}.zip"
        if not p.exists() or p.stat().st_size < 1_000_000:
            url = URL.format(st=st)
            log(f"  soil: downloading {url}")
            r = requests.get(url, timeout=600)
            r.raise_for_status()
            if r.content[:2] != b"PK":
                raise RuntimeError(f"{url}: not a zip file")
            tmp = p.with_name(p.name + ".part")
            tmp.write_bytes(r.content)
            tmp.replace(p)
        out.append(p)
    return out


def cell_latlon(name: str):
    return int(name[1:3]) * (1 if name[0] == "n" else -1), int(name[4:7]) * (-1 if name[3] == "w" else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--cache", type=Path, required=True, help="source cache, e.g. D:/RealWorld/baker-cache (soil/ below it)")
    ap.add_argument("--only", nargs="*", help="only these cells (the others' .rwo files and entries are kept)")
    ap.add_argument("--jobs", type=int, default=8)
    args = ap.parse_args(argv)
    t0 = time.time()
    cov_path = args.cells / "coverage.json"
    cov = json.loads(cov_path.read_text())
    names = sorted(e["name"] for e in cov["cells"] if not args.only or e["name"] in args.only)
    import source_census
    states = source_census.folder_states(args.cells, args.cache)
    print(f"soil: STATSGO2 states {','.join(states)}", flush=True)
    zips = download(args.cache, states=states)
    state_dir = args.cache / "soil" / "work"
    baked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    jobs = [(n, *cell_latlon(n), str(args.cells), baked) for n in names]
    entries, total = [], np.zeros(25, dtype=np.int64)
    with ProcessPoolExecutor(max_workers=max(1, args.jobs), initializer=_init,
                             initargs=([str(z) for z in zips], str(state_dir))) as ex:
        for name, entry, counts, dt in ex.map(_run_cell, jobs):
            if entry is None:
                p = args.cells / f"{name}{EXT}"
                if p.exists():
                    p.unlink()
                print(f"  soil {name}: no data ({dt:.0f} s)", flush=True)
                continue
            entries.append(entry)
            total += counts
            print(f"  soil {name}: {entry['bytes'] / 1e6:.2f} MB ({dt:.0f} s)", flush=True)
    only = set(args.only) if args.only else None
    if only is not None and cov.get("soil"):
        kept = [e for e in cov["soil"]["cells"] if e["name"] not in only]
        entries = sorted(kept + entries, key=lambda e: e["name"])
    cov["soil"] = {"cells": entries, "samplesPerDegree": SPD, "classes": CLASSES, "source": SOURCE_NAME,
                   "licence": "public domain", "attribution": ATTRIBUTION}
    tmp = cov_path.with_name("coverage.json.new")
    tmp.write_text(json.dumps(cov, indent=2))
    tmp.replace(cov_path)
    land = total[1:].sum()
    if land:
        fert = {FERTILITIES[f - 1]: sum(int(total[f + 4 * t]) for t in range(6)) / land * 100 for f in range(1, 5)}
        tex = {TEXTURES[t]: sum(int(total[f + 4 * t]) for f in range(1, 5)) / land * 100 for t in range(6)}
        print("fertility shares (%):", {k: round(float(v), 1) for k, v in fert.items()})
        print("texture shares (%):", {k: round(float(v), 1) for k, v in tex.items()})
    print(f"soil: {len(entries)} cell(s), {sum(e['bytes'] for e in entries) / 1e6:.1f} MB, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
