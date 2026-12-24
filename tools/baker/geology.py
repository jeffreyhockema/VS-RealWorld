"""Real surface rock: inside Oregon DOGAMI's Oregon Geologic Data Compilation (OGDC-7, Franczyk et al. 2020), everywhere
else (and wherever OGDC-7 has no polygon) the USGS State Geologic Map Compilation (SGMC, Horton et al. 2017, public
domain), rasterized to Vintage Story rock codes, one uint8 per 1/3600 degree sample, in <cell>.rwg (the .rwv layout, docs/FORMAT.md "Geology").

    python -I tools/baker/geology.py CELLS [--cache DIR] [--only CELL ...] [--jobs N]   # write the .rwg files + coverage.json entry
    python -I tools/baker/geology.py show LAT LON [--cells DIR] [--cache DIR]             # the rock (and unit) at a place
    python -I tools/baker/geology.py table [--source sgmc|ogdc] [--cache DIR] [--csv FILE]  # lithology -> rock table, Oregon's share
    python -I tools/baker/geology.py overview PNG CELLS [--step N]                        # downsampled picture with legend

Data: the whole published SGMC geodatabase (one national file, https://doi.org/10.5066/F7WH2N65) is downloaded once to
<cache>/geology/sgmc/ and opened only as data. DOGAMI's OGDC-7 (a statewide geodatabase, finer than SGMC: Smith Rock's tuff
is a unit of its own) is read from <cache>/geology/ogdc7/ogdc7.zip (extracted once to x/). OGDC-7 ships with no licence; the
user decided on 2026-12-15 that it may be used and its derived data redistributed with credit to DOGAMI (docs/DATA-LICENSES.md).
No service is ever asked about a place. Both sources are burned into one raster, SGMC first and OGDC-7 over it, so inside
Oregon OGDC-7 wins wherever it has a polygon (loose cover included: that sample is then filled from OGDC-7's nearest
bedrock) and SGMC remains outside Oregon and in any gap.

Rock: each map unit gets one VS rock from its lithology terms (SGMC: MAJOR1-3, MINOR1-5, unit name, `classify_unit`; OGDC-7:
ThematicLithology, ThematicRockType, ThematicTerraneGroup, MapUnitName, `classify_ogdc`), for example:
basalt, basaltic andesite, gabbro and metabasalt -> basalt; andesite, dacite, diorite -> andesite; rhyolite lava and
granitic rocks, gneiss -> granite; ash-flow tuff, pumice, diatomite -> chalk; sandstone, graywacke, arkose, Franciscan melange -> sandstone; siltstone and
shale -> shale; mudstone, claystone and tuffaceous sediments (John Day) -> claystone; ultramafics -> peridotite; and so on.
Unconsolidated cover (alluvium, dunes, glacial, landslide, loess...), water and ice are not bedrock: each such sample takes
the rock of the nearest bedrock sample (nearest-neighbour fill) and is stored as 100 + the rock's id, so the mod can tell
fill from mapped bedrock.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import pickle
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SPD = 3600
TILE = 360
VERSION = "1.2.1"   # 1.2.1 (2026-12-15): OGDC review: mafic vents, ophiolite and Klamath volcanic terranes basalt, plutons by name and age, diorite, tuffaceous units in volcanic groups. 1.2 (2026-12-15): Oregon from DOGAMI OGDC-7. 1.1 (2026-12-12): gneiss, arkose, Franciscan melange, dunite and other WA/CA terms
EXT = ".rwg"

SGMC_URL = ("https://www.sciencebase.gov/catalog/file/get/5888bf4fe4b05ccb964bab9d?f=__disk__24%2Ff6%2Fe1%2F"
            "24f6e139c181fd9fe43df2aaf7f50b1c5b3b6297")
SGMC_ZIP_BYTES = 435906062
OGDC_CITATION = ("Franczyk, J.J., Madin, I.P., Duda, C.J.M., and McClaughry, J.D., 2020, Oregon Geologic Data Compilation, "
                 "release 7 (OGDC-7): Oregon Department of Geology and Mineral Industries digital data, Portland, Oregon")
SOURCE = ("Oregon: " + OGDC_CITATION + ", https://www.oregongeology.org/. Elsewhere (and where OGDC-7 has no polygon): "
          "USGS State Geologic Map Compilation (SGMC) geodatabase of the conterminous United States, ver. 1.1, "
          "Horton, J.D., San Juan, C.A., and Stoeser, D.B., 2017, U.S. Geological Survey data release, "
          "https://doi.org/10.5066/F7WH2N65")
LICENCE = ("Oregon: Oregon Department of Geology and Mineral Industries OGDC-7, used and redistributed in derived form "
           "with credit to DOGAMI (no licence is published with it); elsewhere: public domain (U.S. Geological Survey)")
ATTRIBUTION = ("Geology: Oregon Department of Geology and Mineral Industries (DOGAMI), Oregon Geologic Data Compilation "
               "release 7 (OGDC-7; Franczyk, Madin, Duda and McClaughry 2020) in Oregon; U.S. Geological Survey, State "
               "Geologic Map Compilation (Horton et al. 2017, https://doi.org/10.5066/F7WH2N65) elsewhere; rasterized "
               "and classified to game rock by Real World; not endorsed by DOGAMI or the USGS.")
# SGMC is one national file; a bake reads the polygons of the states its coverage touches (source_census.folder_states).
# This is the set when no folder says otherwise (and the one the prepared-polygon files of the first bakes were made with).
STATES = ("OR", "WA", "ID", "NV", "CA")
MARGIN_DEG = 1.0            # polygons read around the bake's bounds
FILL_MARGIN = 360           # samples of window around a cell for the fine nearest-neighbour fill (0.1 degree)
COARSE_SPD = 720            # statewide coarse fill grid (about 150 m): fallback for samples far from any bedrock
FILL_OFFSET = 100

ROCKS = ["andesite", "basalt", "chalk", "chert", "claystone", "conglomerate", "granite", "limestone",
         "peridotite", "phyllite", "sandstone", "shale", "slate"]
ROCK_ID = {r: i + 1 for i, r in enumerate(ROCKS)}
CLASSES = {**{str(i + 1): r for i, r in enumerate(ROCKS)},
           **{str(FILL_OFFSET + i + 1): r for i, r in enumerate(ROCKS)}}
FILL_IDS = [FILL_OFFSET + i + 1 for i in range(len(ROCKS))]

# ------------------------------------------------------------------ lithology -> rock
# SGMC lithology terms (MAJOR/MINOR fields) -> VS rock. A unit scores each rock by its terms (MAJOR1 counts most) and
# takes the best; then the rules in classify_unit adjust tuff, John Day and similar.
TERM_ROCK = {
    "basalt": "basalt", "basaltic-andesite": "basalt", "hypabyssal-basalt": "basalt", "hypabyssal-basaltic-andesite": "basalt",
    "mafic-volcanic": "basalt", "spilite": "basalt", "metabasalt": "basalt", "greenstone": "basalt", "amphibolite": "basalt",
    "gabbro": "basalt", "norite": "basalt",
    "andesite": "andesite", "metaandesite": "andesite", "hypabyssal-andesite": "andesite", "dacite": "andesite",
    "hypabyssal-dacite": "andesite", "diorite": "andesite", "volcanic": "andesite",
    "rhyolite": "granite", "hypabyssal-rhyolite": "granite", "felsic-volcanic": "granite", "granite": "granite",
    "granitic": "granite", "granodiorite": "granite", "quartz-diorite": "granite", "tonalite": "granite",
    "syenite": "granite", "nepheline-syenite": "granite",
    "sandstone": "sandstone", "arenite": "sandstone", "graywacke": "sandstone", "clastic": "sandstone",
    "mixed-clastic": "sandstone", "sandstone-mudstone": "sandstone", "quartzite": "sandstone",
    "siltstone": "shale", "siltstone-mudstone": "shale", "shale": "shale", "fine-detrital": "shale",
    "mudstone": "claystone", "claystone": "claystone", "clay": "claystone",
    "conglomerate": "conglomerate", "conglomerate-sandstone": "conglomerate", "coarse-detrital": "conglomerate",
    "argillite": "slate", "metasedimentary": "slate", "slate": "slate", "metavolcanic": "slate",
    "phyllite": "phyllite", "pelitic-schist": "phyllite", "schist": "phyllite",
    "chert": "chert", "limestone": "limestone", "marble": "limestone",
    "peridotite": "peridotite", "serpentinite": "peridotite", "pyroxenite": "peridotite",
    "diatomite": "chalk",
    # California and Arizona terms (none of these changes a unit in OR, WA, ID or NV)
    "mica-schist": "phyllite", "amphibole-schist": "phyllite", "quartz-feldspar-schist": "phyllite",
    "basanite": "basalt", "foidite": "basalt",
    "plutonic": "granite", "quartz-monzonite": "granite", "monzonite": "granite", "monzogranite": "granite",
    "quartz-monzodiorite": "granite", "alkali-granite": "granite", "aplite": "granite", "pegmatite": "granite",
    "trondhjemite": "granite",
    # Washington and California terms (docs/research/wa-ca/ground.md; 2026-12-12): the North Cascades and Mojave gneiss,
    # the Franciscan melange (greywacke matrix), Chuckanut and Swauk arkose, the Twin Sisters dunite
    "gneiss": "granite", "orthogneiss": "granite", "felsic-gneiss": "granite", "biotite-gneiss": "granite",
    "paragneiss": "phyllite", "migmatite": "granite", "anorthosite": "granite",
    "arkose": "sandstone",   # melange: by name only ("Franciscan melange"), so the Klamath belt stays slate as in Oregon
    "dunite": "peridotite", "harzburgite": "peridotite",
    "hornfels": "slate", "latite": "andesite", "trachyte": "andesite", "trachyandesite": "andesite",
    "dolostone": "limestone", "dolomite": "limestone",
}
# terms that say nothing about the rock under them (loose cover) when they stand alone
NAME_STEMS = {"basalt": "basalt", "andesit": "andesite", "dacit": "andesite", "rhyolit": "granite", "granit": "granite",
              "granodiorit": "granite", "tonalit": "granite", "ultramafic": "peridotite", "serpentin": "peridotite",
              "peridotit": "peridotite", "limestone": "limestone", "chert": "chert", "gneiss": "granite",
              "melange": "sandstone", "dunite": "peridotite", "arkos": "sandstone"}
LOOSE_TERMS = {"sand", "gravel", "silt", "peat", "boulders", "evaporite", "water", "ice", ""}
LOOSE_GENLITH = ("Unconsolidated", "Water", "Ice")
TUFF_WORDS = ("tuff", "ash-flow", "ash flow", "ash ", "pumice", "pumicite", "tephra", "ignimbrite", "welded")
WEIGHTS = {"MAJOR1": 4.0, "MAJOR2": 2.0, "MAJOR3": 1.5, "MINOR1": 1.0, "MINOR2": 0.7, "MINOR3": 0.5, "MINOR4": 0.3,
           "MINOR5": 0.2}
# Terms and unit-name rules added for the states after the West Coast (2026-12-20, Nevada first). They are not used for the
# units of FIRST_STATES, so the published Oregon, Washington and California rock stays as it is.
FIRST_STATES = ("OR", "WA", "CA")
TERM_ROCK_LATER = {
    "carbonate": "limestone", "ultramafic": "peridotite", "dioritic": "andesite", "metadacite": "andesite",
    "metarhyolite": "granite", "quartz-latite": "andesite", "hypabyssal-quartz-latite": "andesite", "bentonite": "claystone",
    "metasandstone": "sandstone",
}
# a unit whose lithology fields say nothing: the first rock its name lists ("Shale, chert, quartzite, greenstone, and limestone")
NAME_FIRST = [("shale", "shale"), ("siltstone", "shale"), ("mudstone", "claystone"), ("claystone", "claystone"),
              ("chert", "chert"), ("quartzite", "sandstone"), ("sandstone", "sandstone"), ("graywacke", "sandstone"),
              ("conglomerate", "conglomerate"), ("phyllite", "phyllite"), ("schist", "phyllite"), ("limestone", "limestone"),
              ("dolomite", "limestone"), ("carbonate", "limestone"), ("marble", "limestone"), ("greenstone", "basalt"),
              ("felsic phaneritic", "granite"), ("metamorphic-igneous", "granite")]
FIELDS = ["UNIT_LINK", "ORIG_LABEL", "UNIT_NAME", "MAJOR1", "MAJOR2", "MAJOR3", "MINOR1", "MINOR2", "MINOR3", "MINOR4",
          "MINOR5", "GENERALIZED_LITH", "STATE"]


def classify_unit(u: dict) -> tuple[str | None, str]:
    """(rock code or None for loose cover/water/ice, reason) for one unit's attributes (field name -> str)."""
    gen = u.get("GENERALIZED_LITH") or ""
    name = (u.get("UNIT_NAME") or "").lower()
    label = (u.get("ORIG_LABEL") or "")
    terms = {k: (u.get(k) or "").strip().lower() for k in WEIGHTS}
    if gen.startswith(LOOSE_GENLITH):
        return None, gen
    later = (u.get("STATE") or "") not in FIRST_STATES + ("",)
    if later:
        ash_flow = any(w in name for w in TUFF_WORDS)
        if "tuffaceous sediment" in name and terms["MAJOR1"] in ("sedimentary", ""):
            return "claystone", "tuffaceous sediment -> claystone"
        if "silicic" in name and ash_flow and terms["MAJOR1"] in ("volcanic", "felsic-volcanic", ""):
            return "chalk", "tuff/ash -> chalk"
        if not any(terms.values()):
            at = [(name.find(word), rock) for word, rock in NAME_FIRST if word in name]
            if at:
                return min(at)[1], "first rock of the unit's name"
    score: dict[str, float] = {}
    for k, w in WEIGHTS.items():
        r = TERM_ROCK.get(terms[k]) or (TERM_ROCK_LATER.get(terms[k]) if later else None)
        if r:
            score[r] = score.get(r, 0.0) + w
    for stem, rock in NAME_STEMS.items():     # the unit's own name counts too ("Andesite" with basaltic andesite first)
        if stem in name:
            score[rock] = score.get(rock, 0.0) + 3.0
    if not score:
        return None, "no usable lithology"
    best = max(score, key=score.get)
    reason = "terms"
    felsic = terms["MAJOR1"] in ("rhyolite", "dacite", "felsic-volcanic", "hypabyssal-rhyolite")
    tuffy = any(w in name for w in TUFF_WORDS)
    quaternary = label[:1] == "Q"
    sedimentary_major = terms["MAJOR1"] in ("sandstone", "siltstone", "mudstone", "claystone", "clay",
                                            "sandstone-mudstone", "siltstone-mudstone", "mixed-clastic", "clastic")
    if quaternary and label[1:2] != "T" and best in ("sandstone", "shale", "claystone", "conglomerate"):
        return None, "Quaternary clastic cover (fan, terrace) is loose"
    if "john day" in name or "painted hills" in name:
        return "claystone", "John Day tuffaceous claystone"
    if felsic and tuffy and not quaternary:
        # silicic ash-flow tuff, welded tuff, pumicite: pale, fine-grained, no VS equivalent -> chalk
        return "chalk", "tuff/ash -> chalk"
    if felsic and not tuffy and any(w in name for w in ("lacustrine", "fluvial", "sedimentary")):
        return "claystone", "silicic-ash lake beds -> claystone"
    if "tuffaceous" in name and sedimentary_major and best in ("sandstone", "shale", "claystone"):
        # tuffaceous sediment (altered ash): clay-rich, pale
        return "claystone", "tuffaceous sediment -> claystone"
    if terms["MAJOR1"] in ("dacite", "andesite") and quaternary and tuffy:
        return "andesite", "Cascade dacite/pumice -> andesite"
    return best, reason


# ------------------------------------------------------------------ source: SGMC
def sgmc_dir(cache: Path) -> Path:
    return Path(cache) / "geology" / "sgmc"


def ensure_sgmc(cache: Path, log=print) -> Path:
    """The extracted .gdb folder; downloads the whole published national geodatabase (435 MB) once."""
    d = sgmc_dir(cache)
    found = list((d / "x").rglob("*.gdb")) if (d / "x").exists() else []
    if found:
        return found[0]
    import requests
    d.mkdir(parents=True, exist_ok=True)
    z = d / "USGS_SGMC_Geodatabase.zip"
    if not z.exists() or z.stat().st_size != SGMC_ZIP_BYTES:
        log(f"downloading SGMC geodatabase ({SGMC_ZIP_BYTES / 1e6:.0f} MB) from ScienceBase ...")
        with requests.get(SGMC_URL, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(z, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    # extract beside the final folder and rename it when complete: a stop part way must not leave a half-extracted .gdb
    # that the next run takes for the whole thing
    import shutil
    tmp = d / "x.partial"
    if tmp.exists():
        shutil.rmtree(tmp)
    with zipfile.ZipFile(z) as zf:
        zf.extractall(tmp)
    if (d / "x").exists():
        shutil.rmtree(d / "x")   # an earlier half-extracted folder (no .gdb found in it)
    tmp.replace(d / "x")
    return next((d / "x").rglob("*.gdb"))


def prepared_path(cache: Path, bounds, states=None) -> Path:
    import hashlib
    import inspect
    s, w, n, e = bounds
    h = hashlib.sha1((inspect.getsource(classify_unit) + repr(sorted(TERM_ROCK.items())) + repr(NAME_STEMS)
                      + repr(WEIGHTS) + repr(TERM_ROCK_LATER) + repr(NAME_FIRST)).encode()).hexdigest()[:8]
    st = tuple(states or STATES)
    sfx = "" if set(st) == set(STATES) else "-" + "".join(sorted(st))     # the default set keeps the old file names
    return sgmc_dir(cache) / f"bake-{s:.0f}_{w:.0f}_{n:.0f}_{e:.0f}{sfx}-{h}.pkl"


def load_polygons(cache: Path, bounds, log=print, states=None) -> dict:
    """Polygons of the bounds (+ margin) in lon/lat with the rock of each: {"geoms": [shapely], "rock": [code or ""],
    "unit": [(label, name, state)], "area": [km2 in the source's equal-area CRS]}. Cached as a pickle."""
    import shapely
    import pyogrio.raw as raw
    from pyproj import Transformer
    states = tuple(states or STATES)
    pk = prepared_path(cache, bounds, states)
    if pk.exists():
        with open(pk, "rb") as f:
            return pickle.load(f)
    gdb = ensure_sgmc(cache, log)
    t0 = time.time()
    where = "STATE IN (" + ",".join(f"'{s}'" for s in states) + ")"
    meta, _fids, geom, data = raw.read(str(gdb), layer="SGMC_Geology", where=where, read_geometry=True,
                                       columns=FIELDS + ["Shape_Area"])
    names = list(meta["fields"])
    col = {n: data[i] for i, n in enumerate(names)}
    g = shapely.from_wkb(geom)
    crs = meta["crs"]
    tr = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    s, w, n, e = bounds
    out = {"geoms": [], "rock": [], "unit": [], "area": [], "state": []}
    ok = np.array([x is not None for x in g])
    g = np.where(ok, g, shapely.Point(0, 0))
    g = shapely.transform(g, lambda a: np.column_stack(tr.transform(a[:, 0], a[:, 1])))
    bb = shapely.bounds(g)
    keep = (ok & (bb[:, 2] >= w - MARGIN_DEG) & (bb[:, 0] <= e + MARGIN_DEG)
            & (bb[:, 3] >= s - MARGIN_DEG) & (bb[:, 1] <= n + MARGIN_DEG))
    cache_cls: dict = {}
    for i in np.nonzero(keep)[0]:
        u = {k: (str(col[k][i]) if col[k][i] is not None else "") for k in FIELDS}
        key = tuple(u.values())
        if key not in cache_cls:
            cache_cls[key] = classify_unit(u)[0] or ""
        out["geoms"].append(g[i])
        out["rock"].append(cache_cls[key])
        out["unit"].append((u["ORIG_LABEL"], u["UNIT_NAME"], u["STATE"]))
        out["area"].append(float(col["Shape_Area"][i]) / 1e6)
        out["state"].append(u["STATE"])
    log(f"  SGMC: {len(out['geoms'])} polygons in range, prepared in {time.time() - t0:.0f} s")
    tmp = pk.with_name(pk.name + ".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(out, f, protocol=4)
    tmp.replace(pk)
    return out


# ------------------------------------------------------------------ OGDC-7 (DOGAMI): Oregon
# MapUnitPolys fields used: MapUnit (label), MapUnitName, ThematicRockType (16 values: "volcanic rocks", "sediments",
# "marine sedimentary rocks" ...), ThematicLithology (69 values: "basalt", "ashflow tuff", "turbidite" ...),
# ThematicTerraneGroup ("Columbia River Basalt Group", "John Day/Clarno Group" ...).
OGDC_FIELDS = ["MapUnit", "MapUnitName", "ThematicRockType", "ThematicLithology", "ThematicTerraneGroup"]
OGDC_SQFT_KM2 = 0.3048 ** 2 / 1e6      # SHAPE_Area is in square international feet (EPSG:2994, Oregon Lambert)
OGDC_LITH_ROCK = {
    # lava and mafic rocks
    "basalt": "basalt", "alkali basalt": "basalt", "basaltic andesite": "basalt", "basalt trachyandesite": "basalt",
    "pillow lavas": "basalt", "mafic composition lithologies": "basalt", "greenstone": "basalt", "amphibolite": "basalt",
    "gabbro": "basalt", "basanite": "basalt", "basaltic sandstone": "sandstone",
    # intermediate
    "andesite": "andesite", "dacite": "andesite", "rhyodacite": "andesite", "trachyandesite": "andesite",
    "trachydacite": "andesite", "intermediate composition lithologies": "andesite",
    # felsic
    "rhyolite": "granite", "felsic composition lithologies": "granite", "trachyrhyodacite": "granite",
    "vitrophyre": "granite", "nepheline syenite": "granite", "gneiss": "granite",
    # ash and tuff (SGMC's tuff -> chalk)
    "ashflow tuff": "chalk", "welded tuff": "chalk", "tuff": "chalk", "airfall deposits": "chalk", "pumice": "chalk",
    "ash": "chalk", "tufa": "chalk", "sinter deposit": "chalk", "palagonite tuff": "basalt",
    # sedimentary
    "turbidite": "sandstone", "sandstone": "sandstone", "deltaic sandstone": "sandstone", "shelf sandstone": "sandstone",
    "slope channel sandstone": "sandstone", "quartzite": "sandstone", "mixed grained sediments": "sandstone",
    "coarse grained sediments": "conglomerate", "conglomerate": "conglomerate", "breccia": "conglomerate",
    "mudflow breccia": "andesite", "brecciated rock": "andesite",
    "fine grained sediments": "shale", "siltstone": "shale",
    "slope mudstone": "claystone", "basin plain mudstone": "claystone", "mudstone": "claystone",
    "tuffaceous sedimentary rocks": "claystone",
    "limestone": "limestone", "marble": "limestone", "dolomite": "limestone", "chert": "chert",
    # metamorphic and ultramafic
    "serpentinite": "peridotite", "ultramafic composition lithologies": "peridotite", "ultramafic rocks": "peridotite",
    "schist": "phyllite", "blueschist": "phyllite", "hornfels": "slate", "lamprophyre": "andesite",
}
OGDC_LOOSE_NAMES = ("alluvi", "landslide", "colluvi", "dune", "glacial", "outwash", "terrace", "talus", "loess", "till",
                    "debris", "fan deposit", "beach", "tidal", "marsh", "swamp", "artificial", "sand sheet", "slackwater",
                    "flood deposit", "floodplain", "overbank", "rock-fall", "avalanche")
OGDC_NAME_STEMS = {"columbia river": "basalt", "basalt": "basalt", "andesit": "andesite", "dacit": "andesite", "rhyolit": "granite",
                   "granit": "granite", "granodiorit": "granite", "tonalit": "granite", "serpentin": "peridotite",
                   "ultramafic": "peridotite", "peridotit": "peridotite", "gabbro": "basalt", "diorit": "andesite"}
OGDC_GROUP_ROCK = {"Strawberry Volcanics": "basalt", "Columbia River Basalt Group": "basalt",
                   "Little Butte Volcanics": "andesite", "John Day/Clarno Group": "andesite",
                   # Klamath/Coast Range ophiolite and arc terranes: their volcanic units are metabasalt and greenstone
                   # (Rogue, Galice, Otter Point, Sexton Mtn., Coast Range Ophiolite volcanic rocks)
                   "Snow Camp Terrane": "basalt", "Western Klamath Terrane": "basalt", "Gold Beach Terrane": "basalt",
                   "Sexton Mtn. Terrane": "basalt"}
# vents, cones and mafic units named so: basalt and basaltic andesite, not the Cascade andesite default
OGDC_MAFIC_NAMES = ("mafic", "cinder", "scoria", "spatter")
# intrusive names: "gabbro" (and gabbro-diorite) is basalt, quartz diorite / granodiorite / tonalite is granite, plain diorite and
# andesite or dacite bodies are andesite
OGDC_GRANITIC_NAMES = ("granit", "granodiorit", "tonalit", "trondhjem", "monzo", "quartz diorit", "syenit", "alaskit")


def _intrusive_rock(name: str, label: str, lith: str, group: str, rt: str, base: str | None) -> str:
    """Rock of a pluton, dike or intrusive complex (name first, then composition, age and setting). base is the rock the
    lithology term gives (None when the unit has no usable term)."""
    if lith in ("ultramafic composition lithologies", "ultramafic rocks", "serpentinite") or any(
            w in name for w in ("dunite", "peridotit", "harzburgit", "pyroxenit", "ultramafic")):
        return "peridotite"
    if "ophiolite" in name and "crustal" not in name and "gabbro" not in name and "dike" not in name:
        return "peridotite"                                     # Josephine Ophiolite, undivided: mostly mantle peridotite
    if any(w in name for w in ("gabbro", "norite", "diabas", "crustal")):
        return "basalt"                                         # gabbro-diorite and "diorite and gabbro" are gabbro-dominated
    if any(w in name for w in OGDC_GRANITIC_NAMES):
        return "granite"
    if any(w in name for w in ("andesit", "dacit", "latite")) and "rhyol" not in name:
        return "andesite"
    if "diorit" in name:
        return "andesite"                                       # hornblende diorite, diorite: intermediate (no diorite in VS)
    if "basalt" in name or "mafic" in name:
        return "basalt"
    if base is not None and lith not in ("intermediate composition lithologies",):
        return base
    # intermediate or unknown: Jurassic-Cretaceous plutons (Klamath, Blue Mountains) and batholiths are granitoid; Tertiary
    # intrusions are the roots of the volcanic fields they sit in (andesite)
    old = label[:1] in ("K", "J") or label[:2] in ("TR", "PM", "PZ", "Pz")
    if rt == "batholith rocks" or old or "pluton" in name or "stock" in name or "batholith" in name:
        return "granite"
    return "andesite"


def classify_ogdc(u: dict) -> tuple[str | None, str]:
    """(rock code or None for loose cover/water/ice, reason) for one OGDC-7 map unit (field name -> str)."""
    lith = (u.get("ThematicLithology") or "").strip().lower()
    rt = (u.get("ThematicRockType") or "").strip().lower()
    name = (u.get("MapUnitName") or "").lower()
    label = (u.get("MapUnit") or "")
    group = (u.get("ThematicTerraneGroup") or "").strip()
    if lith == "ice":
        return None, "ice"
    quaternary = label[:1] == "Q" and label[1:2] != "T"
    if rt == "sediments" and not any(w in lith for w in ("tuff", "ash")):
        return None, "sediments: loose cover"
    if group == "Quaternary surficial deposits" and rt not in ("volcanic rocks", "vent and pyroclastic rocks",
                                                               "volcaniclastic rocks", "intrusive rocks"):
        return None, "Quaternary surficial deposit"
    if quaternary and (rt.endswith("sedimentary rocks") or rt == "no data"):
        return None, "Quaternary clastic cover is loose"
    if rt.endswith("sedimentary rocks") and any(w in name for w in OGDC_LOOSE_NAMES) and label[:2] != "QT":
        return None, "named loose cover"
    sedimentary = rt.endswith("sedimentary rocks") or rt in ("melange rocks",) and lith in ("turbidite", "mudstone")
    if ("john day" in name or "painted hills" in name) and (
            lith in ("mixed lithologies", "tuffaceous sedimentary rocks", "fine grained sediments", "mixed grained sediments")
            or (rt == "volcaniclastic rocks" and lith != "welded tuff")):     # welded tuff stays chalk; the rest is altered ash
        return "claystone", "John Day tuffaceous claystone"
    if lith in ("mixed lithologies", "volcanic rocks", "metamorphic rocks", "sedimentary rocks", "volcaniclastic rocks",
                "marine sedimentary rocks", "no data", ""):
        # no usable lithology term: read the unit name, then the rock type
        if any(w in name for w in ("tuffaceous sediment", "tuffaceous sedimentary", "lacustrine", "lake and stream")) \
                and rt != "volcanic rocks":
            return "claystone", "tuffaceous/lake sediment -> claystone"
        if rt in ("volcanic rocks", "vent and pyroclastic rocks", "marine volcanic rocks", "invasive extrusive rocks"):
            if any(w in name for w in ("tuffaceous sediment", "tuffs, tuffaceous")):
                return "claystone", "tuffaceous sediment in a volcanic unit -> claystone"
            if "conglomerate" in name:
                return "conglomerate", "volcanic conglomerate"
            if any(w in name for w in ("volcaniclastic", "volcanoclastic")) and not any(w in name for w in ("flow", "lava")):
                return "sandstone", "volcaniclastic name -> sandstone"
            for stem, rock in OGDC_NAME_STEMS.items():
                if stem in name:
                    return rock, "name stem"
            if any(w in name for w in OGDC_MAFIC_NAMES):
                return "basalt", "mafic vent or cinder -> basalt"
            if group in OGDC_GROUP_ROCK:
                return OGDC_GROUP_ROCK[group], "terrane group default"
            return "andesite", "mixed volcanic rocks -> andesite"
        if rt in ("volcaniclastic rocks", "volcaniclastic rock"):
            if any(w in name for w in ("tuff", "ash")):
                return "chalk", "tuff in name -> chalk"
            if any(w in name for w in ("andesit", "basalt", "dacit")) and "sandstone" not in name:
                for stem in ("basalt", "andesit", "dacit"):     # "Andesite flows, breccias, and sedimentary rocks"
                    if stem in name:
                        return OGDC_NAME_STEMS[stem], "lava named in a volcaniclastic unit"
            return "sandstone", "mixed volcaniclastic rocks -> sandstone"
        if rt.endswith("sedimentary rocks") or rt == "melange rocks":
            if "conglomerate" in name or "gravel" in name:
                return "conglomerate", "name"
            if "argillite" in name:
                return "slate", "argillite"
            return "sandstone", "mixed sedimentary rocks -> sandstone"
        if rt == "metamorphic rocks":
            return "slate", "mixed metamorphic rocks -> slate"
        if rt in ("intrusive rocks", "batholith rocks"):
            return _intrusive_rock(name, label, lith, group, rt, None), "mixed intrusive rocks, by name and age"
        return None, "no usable lithology"
    rock = OGDC_LITH_ROCK.get(lith)
    if rock is None:
        return None, "unknown lithology"
    if rt in ("intrusive rocks", "batholith rocks"):
        rock = _intrusive_rock(name, label, lith, group, rt, rock)
    elif rt in ("metamorphic rocks", "melange rocks") and "diorit" in name and not any(
            w in name for w in ("gabbro", "quartz", "granodiorit", "tonalit")):
        rock = "andesite"                                       # hornblende diorite and metadiorite (not metagabbro)
    if rock == "claystone" and lith == "tuffaceous sedimentary rocks" and rt == "volcaniclastic rocks":
        rock = "claystone"
    if lith == "fine grained sediments" and sedimentary:
        if any(w in name for w in ("mudstone", "claystone", "tuffaceous", "lacustrine", "lake", "shale")):
            rock = "claystone" if "shale" not in name or "tuff" in name else "shale"
        if "argillite" in name or "phyllite" in name:
            rock = "slate"
    if lith == "mixed grained sediments" and any(w in name for w in ("tuffaceous", "tuff ")):
        rock = "claystone"
    return rock, "terms"


def ogdc_dir(cache: Path) -> Path:
    return Path(cache) / "geology" / "ogdc7"


def ensure_ogdc(cache: Path, log=print) -> Path:
    """The extracted OGDC7.gdb folder (the zip is cached by hand at <cache>/geology/ogdc7/ogdc7.zip)."""
    d = ogdc_dir(cache)
    found = list((d / "x").rglob("*.gdb")) if (d / "x").exists() else []
    if found:
        return found[0]
    z = d / "ogdc7.zip"
    if not z.exists():
        raise FileNotFoundError(f"OGDC-7 zip not found at {z} (DOGAMI, https://www.oregongeology.org/pubs/dds/p-OGDC-7.htm)")
    import shutil
    tmp = d / "x.partial"
    if tmp.exists():
        shutil.rmtree(tmp)
    with zipfile.ZipFile(z) as zf:
        zf.extractall(tmp)
    if (d / "x").exists():
        shutil.rmtree(d / "x")
    tmp.replace(d / "x")
    return next((d / "x").rglob("*.gdb"))


def ogdc_prepared_path(cache: Path, bounds) -> Path:
    import hashlib
    import inspect
    s, w, n, e = bounds
    h = hashlib.sha1((inspect.getsource(classify_ogdc) + repr(sorted(OGDC_LITH_ROCK.items())) + repr(OGDC_LOOSE_NAMES)
                      + repr(OGDC_NAME_STEMS) + repr(sorted(OGDC_GROUP_ROCK.items()))).encode()).hexdigest()[:8]
    return ogdc_dir(cache) / f"bake-{s:.0f}_{w:.0f}_{n:.0f}_{e:.0f}-{h}.pkl"


def load_ogdc_polygons(cache: Path, bounds, log=print) -> dict | None:
    """OGDC-7 polygons inside the bounds (+ margin) in lon/lat with their rock (same shape as load_polygons), cached as a
    pickle; None when the bounds do not reach Oregon. The state mask is the data's own extent: OGDC-7 holds Oregon only."""
    s, w, n, e = bounds
    if n < 41.9 or s > 46.4 or e < -124.9 or w > -116.4:
        return None
    pk = ogdc_prepared_path(cache, bounds)
    if pk.exists():
        with open(pk, "rb") as f:
            return pickle.load(f)
    import shapely
    import pyogrio.raw as raw
    from pyproj import Transformer
    gdb = ensure_ogdc(cache, log)
    t0 = time.time()
    meta, _fids, geom, data = raw.read(str(gdb), layer="MapUnitPolys", read_geometry=True,
                                       columns=OGDC_FIELDS + ["SHAPE_Area"])
    col = {nm: data[i] for i, nm in enumerate(meta["fields"])}
    g = shapely.from_wkb(geom)
    tr = Transformer.from_crs(meta["crs"], "EPSG:4326", always_xy=True)
    ok = np.array([x is not None for x in g])
    g = np.where(ok, g, shapely.Point(0, 0))
    g = shapely.transform(g, lambda a: np.column_stack(tr.transform(a[:, 0], a[:, 1])))
    bb = shapely.bounds(g)
    keep = (ok & (bb[:, 2] >= w - MARGIN_DEG) & (bb[:, 0] <= e + MARGIN_DEG)
            & (bb[:, 3] >= s - MARGIN_DEG) & (bb[:, 1] <= n + MARGIN_DEG))
    out = {"geoms": [], "rock": [], "unit": [], "area": [], "state": []}
    cache_cls: dict = {}
    for i in np.nonzero(keep)[0]:
        u = {k: (str(col[k][i]) if col[k][i] is not None else "") for k in OGDC_FIELDS}
        key = tuple(u.values())
        if key not in cache_cls:
            cache_cls[key] = classify_ogdc(u)[0] or ""
        out["geoms"].append(g[i])
        out["rock"].append(cache_cls[key])
        out["unit"].append((u["MapUnit"], u["MapUnitName"], "OR"))
        out["area"].append(float(col["SHAPE_Area"][i]) * OGDC_SQFT_KM2)
        out["state"].append("OR")
    log(f"  OGDC-7: {len(out['geoms'])} polygons in range, prepared in {time.time() - t0:.0f} s")
    tmp = pk.with_name(pk.name + ".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(out, f, protocol=4)
    tmp.replace(pk)
    return out


# ------------------------------------------------------------------ raster
def _burn(geoms, vals, transform, shape):
    from rasterio.features import rasterize
    sh = [(g, int(v)) for g, v in zip(geoms, vals)]
    if not sh:
        return np.zeros(shape, dtype=np.uint8)
    return rasterize(sh, out_shape=shape, transform=transform, fill=0, dtype="uint8", all_touched=False)


def _nearest_fill(arr: np.ndarray, known: np.ndarray) -> np.ndarray:
    """arr with every sample not `known` taken from the nearest known one (id array of the same shape)."""
    from scipy import ndimage
    if known.all():
        return arr
    if not known.any():
        return arr
    idx = ndimage.distance_transform_edt(~known, return_distances=False, return_indices=True)
    return arr[idx[0], idx[1]]


_G: dict = {}


def merged_polygons(sgmc: dict, ogdc: dict | None) -> tuple[list, list]:
    """(geoms, rock codes) with the OGDC-7 polygons after the SGMC ones: burned in this order, OGDC wins where it has a polygon."""
    geoms, rock = list(sgmc["geoms"]), list(sgmc["rock"])
    if ogdc:
        geoms += ogdc["geoms"]
        rock += ogdc["rock"]
    return geoms, rock


def _init_worker(pk_path: str, coarse_path: str, coarse_meta, ogdc_pk: str | None = None):
    with open(pk_path, "rb") as f:
        d = pickle.load(f)
    og = None
    if ogdc_pk:
        with open(ogdc_pk, "rb") as f:
            og = pickle.load(f)
    import shapely
    geoms, rock = merged_polygons(d, og)
    _G["geoms"] = np.empty(len(geoms), dtype=object)
    _G["geoms"][:] = geoms
    _G["ids"] = np.array([ROCK_ID.get(r, 255) if r else 255 for r in rock], dtype=np.uint8)
    _G["tree"] = shapely.STRtree(_G["geoms"])
    _G["coarse"] = np.load(coarse_path, mmap_mode="r")
    _G["coarse_meta"] = coarse_meta


def _cell_raster(lat0: int, lon0: int) -> tuple[np.ndarray, dict]:
    """The cell's 3600 x 3600 array: rock ids 1..13, fill 101..113."""
    from rasterio.transform import from_origin
    import shapely
    m = FILL_MARGIN
    n = SPD + 2 * m
    north = lat0 + 1 + m / SPD
    west = lon0 - m / SPD
    tf = from_origin(west, north, 1.0 / SPD, 1.0 / SPD)
    box = shapely.box(west, north - n / SPD, west + n / SPD, north)
    hit = np.sort(_G["tree"].query(box))     # burn order = list order: SGMC first, OGDC-7 over it
    arr = _burn(_G["geoms"][hit], _G["ids"][hit], tf, (n, n))   # 0 = no polygon, 255 = loose cover/water/ice
    bedrock = (arr >= 1) & (arr <= len(ROCKS))
    filled = _nearest_fill(arr, bedrock) if bedrock.any() else arr
    ok = (filled >= 1) & (filled <= len(ROCKS))
    # samples whose nearest bedrock is outside the window: from the coarse statewide fill
    c = _G["coarse"]
    s, w, nn, e, cspd = _G["coarse_meta"]
    if not ok.all():
        rows = np.arange(n)
        lat = north - (rows + 0.5) / SPD
        lon = west + (np.arange(n) + 0.5) / SPD
        ci = np.clip(((nn - lat) * cspd).astype(int), 0, c.shape[0] - 1)
        cj = np.clip(((lon - w) * cspd).astype(int), 0, c.shape[1] - 1)
        cc = np.asarray(c[np.ix_(ci, cj)])
        filled = np.where(ok, filled, cc)
    core = filled[m:m + SPD, m:m + SPD]
    mapped = bedrock[m:m + SPD, m:m + SPD]
    core = np.where(mapped, core, core + FILL_OFFSET).astype(np.uint8)
    return np.ascontiguousarray(core), {"mappedShare": float(mapped.mean())}


def _cell_job(args):
    from vegetation import write_rwv, sha256_file
    folder, name, baked, polygons_source = args
    lat0, lon0 = parse_cell(name)
    t0 = time.time()
    core, stats = _cell_raster(lat0, lon0)
    counts = {CLASSES[str(k)]: int(c) for k, c in zip(*np.unique(core, return_counts=True)) if str(k) in CLASSES}
    header = {"format": 1, "lat0": lat0, "lon0": lon0, "samplesPerDegree": SPD, "tileSize": TILE,
              "tilesPerSide": SPD // TILE, "nodata": 0, "classes": CLASSES, "fillClasses": FILL_IDS,
              "fill": ("ids 101..113 are the rock of the nearest mapped bedrock where the map shows loose cover "
                       "(alluvium, dunes, glacial, landslide), water or ice; the id minus 100 is the rock's own id"),
              "sources": [SOURCE], "attribution": ATTRIBUTION, "baked": baked, "rockVersion": VERSION}
    path = Path(folder) / f"{name}{EXT}"
    new = path.with_name(path.name + ".new")
    size = write_rwv(new, header, core, tile=TILE)
    new.replace(path)
    return {"name": name, "bytes": size, "sha256": sha256_file(path)}, counts, stats["mappedShare"], time.time() - t0


def parse_cell(name: str) -> tuple[int, int]:
    from grid import parse_cell_name
    return parse_cell_name(name)


def build_coarse(d: dict, bounds, cache: Path, ogdc: dict | None = None) -> tuple[Path, tuple]:
    """Statewide nearest-bedrock fill at COARSE_SPD: the fallback far from any bedrock (the Willamette valley, the sea)."""
    from rasterio.transform import from_origin
    s, w, n, e = bounds
    s, w, n, e = s - 0.5, w - 0.5, n + 0.5, e + 0.5
    rows, cols = int(round((n - s) * COARSE_SPD)), int(round((e - w) * COARSE_SPD))
    tf = from_origin(w, n, 1.0 / COARSE_SPD, 1.0 / COARSE_SPD)
    geoms, rock = merged_polygons(d, ogdc)
    ids = [ROCK_ID.get(r, 255) if r else 255 for r in rock]
    arr = _burn(geoms, ids, tf, (rows, cols))
    known = (arr >= 1) & (arr <= len(ROCKS))
    filled = _nearest_fill(arr, known)
    filled = np.where(known, filled, filled + FILL_OFFSET).astype(np.uint8)
    # a coarse sample is "bedrock" in the fallback only for the nearest-neighbour source; the fill flag is set by the caller
    p = sgmc_dir(cache) / f"coarse-fill-{s:.2f}_{w:.2f}_{n:.2f}_{e:.2f}.npy"   # rebuilt each run; per area so two bakes never share it
    # the fallback is by definition fill: store plain rock ids (the fine pass adds the offset)
    np.save(p, np.where(known, arr, filled - FILL_OFFSET).astype(np.uint8))
    return p, (s, w, n, e, COARSE_SPD)


# ------------------------------------------------------------------ the bake step
def bake_cells(folder: Path, cache: Path, baked: str, log=print, only=None, jobs: int | None = None) -> dict:
    folder = Path(folder)
    cov = json.loads((folder / "coverage.json").read_text())
    b = cov["bounds"]
    bounds = (b["south"], b["west"], b["north"], b["east"])
    names = sorted(e["name"] for e in cov["cells"] if only is None or e["name"] in only)
    t0 = time.time()
    import source_census
    states = source_census.folder_states(folder, cache, log=log)
    log(f"  geology: SGMC states {','.join(states)}")
    d = load_polygons(cache, bounds, log, states)
    og = load_ogdc_polygons(cache, bounds, log) if "OR" in states else None
    log("  geology: OGDC-7 (Oregon) " + ("in range" if og else "not used"))
    log("  coarse fill ...")
    coarse, cmeta = build_coarse(d, bounds, cache, og)
    pk = prepared_path(cache, bounds, states)
    ogpk = str(ogdc_prepared_path(cache, bounds)) if og else None
    del d, og
    jobs = jobs or min(12, os.cpu_count() or 4)
    entries, total = [], {}
    work = [(str(folder), nme, baked, None) for nme in names]
    with ProcessPoolExecutor(max_workers=jobs, initializer=_init_worker, initargs=(str(pk), str(coarse), cmeta, ogpk)) as ex:
        for ent, counts, mapped, secs in ex.map(_cell_job, work):
            entries.append(ent)
            for k, v in counts.items():
                total[k] = total.get(k, 0) + v
            log(f"  geology {ent['name']}: {ent['bytes'] / 1e6:.2f} MB, {mapped * 100:.0f}% mapped bedrock, {secs:.0f} s "
                f"({time.time() - t0:.0f} s)")
    log(f"  geology: {len(entries)} cell(s), {time.time() - t0:.0f} s")
    return {"cells": entries, "samplesPerDegree": SPD, "classes": CLASSES, "fillClasses": FILL_IDS,
            "rockVersion": VERSION, "source": SOURCE, "licence": LICENCE, "attribution": ATTRIBUTION}


def cmd_bake(args):
    cache = args.cache
    baked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    only = set(args.only) if args.only else None
    entry = bake_cells(args.cells, cache, baked, only=only, jobs=args.jobs)
    cov_path = args.cells / "coverage.json"
    cov = json.loads(cov_path.read_text())
    if only is not None and cov.get("geology"):
        kept = [e for e in cov["geology"]["cells"] if e["name"] not in only]
        entry["cells"] = sorted(kept + entry["cells"], key=lambda e: e["name"])
    cov["geology"] = entry
    bak = cov_path.with_name("coverage.json.bak")
    if not bak.exists():
        bak.write_bytes(cov_path.read_bytes())
    tmp = cov_path.with_name("coverage.json.new")
    tmp.write_text(json.dumps(cov, indent=2))
    tmp.replace(cov_path)
    print(f"geology: {len(entry['cells'])} cell(s) written to {args.cells}")


# ------------------------------------------------------------------ show / table / overview
def cmd_show(args):
    from vegetation import read_rwv
    from grid import cell_name
    lat, lon = args.lat, args.lon
    lat0, lon0 = math.floor(lat), math.floor(lon)
    p = args.cells / f"{cell_name(lat0, lon0)}{EXT}"
    hdr, arr = read_rwv(p)
    i = min(SPD - 1, int((lat0 + 1 - lat) * SPD))
    j = min(SPD - 1, int((lon - lon0) * SPD))
    v = int(arr[i, j])
    code = hdr["classes"].get(str(v), "no data")
    print(f"{lat}, {lon}: class {v} = {code}" + (" (fill: rock under cover or water)" if v in hdr.get("fillClasses", []) else ""))
    ring = arr[max(0, i - 15):i + 16, max(0, j - 15):j + 16]
    vals, cnt = np.unique(ring, return_counts=True)
    print("  within ~450 m: " + ", ".join(f"{hdr['classes'].get(str(a), '?')}{'*' if a > FILL_OFFSET else ''} {c * 100 // ring.size}%"
                                          for a, c in sorted(zip(vals, cnt), key=lambda t: -t[1])))
    if args.cache:
        import shapely
        pt = shapely.Point(lon, lat)
        for src, folder in (("SGMC", sgmc_dir(args.cache)), ("OGDC-7", ogdc_dir(args.cache))):
            pks = sorted(folder.glob("bake-*.pkl"), key=lambda q: q.stat().st_mtime)[::-1]
            if pks:
                d = pickle.load(open(pks[0], "rb"))
                for g, u, r in zip(d["geoms"], d["unit"], d["rock"]):
                    if g.bounds[0] <= lon <= g.bounds[2] and g.bounds[1] <= lat <= g.bounds[3] and g.contains(pt):
                        print(f"  {src} unit: {u[0]} {u[1]} ({u[2]}) -> {r or 'loose cover / water (filled)'}")


def _unit_rows(d: dict):
    """(label, name, rock, lith terms, km2) per distinct Oregon unit, from the prepared polygons."""
    rows: dict = {}
    for u, r, a, st in zip(d["unit"], d["rock"], d["area"], d["state"]):
        if st != "OR":
            continue
        k = (u[0], u[1], r)
        rows[k] = rows.get(k, 0.0) + a
    return rows


def cmd_table_ogdc(args):
    import pyogrio.raw as raw
    gdb = ensure_ogdc(args.cache)
    meta, _f, _g, data = raw.read(str(gdb), layer="MapUnitPolys", read_geometry=False, columns=OGDC_FIELDS + ["SHAPE_Area"])
    col = {n: data[i] for i, n in enumerate(meta["fields"])}
    units: dict = {}
    for i in range(len(col["MapUnit"])):
        u = {k: (str(col[k][i]) if col[k][i] is not None else "") for k in OGDC_FIELDS}
        rock, why = classify_ogdc(u)
        e = units.setdefault(tuple(u.values()), [rock, why, 0.0, u])
        e[2] += float(col["SHAPE_Area"][i]) * OGDC_SQFT_KM2
    land = sum(e[2] for e in units.values())
    by_rock: dict = {}
    pairs: dict = {}
    for e in units.values():
        k = e[0] or "(cover: filled)"
        by_rock[k] = by_rock.get(k, 0.0) + e[2]
        pk = (e[3]["ThematicLithology"], e[3]["ThematicRockType"], k)
        pairs[pk] = pairs.get(pk, 0.0) + e[2]
    print(f"Oregon, OGDC-7 polygons: {land:,.0f} km2")
    for r, a in sorted(by_rock.items(), key=lambda t: -t[1]):
        print(f"  {r:<18}{a:>10,.0f} km2 {a / land * 100:5.1f} %")
    print("\nlithology (rock type) -> rock:")
    for (lith, rt, r), a in sorted(pairs.items(), key=lambda t: -t[1])[:60]:
        print(f"  {a / land * 100:5.2f} %  {lith:<36}{rt:<30}-> {r}")
    print("\nlargest units:")
    for key, e in sorted(units.items(), key=lambda t: -t[1][2])[:60]:
        u = e[3]
        print(f"  {e[2] / land * 100:5.2f} %  {u['MapUnit']:<8} {u['MapUnitName'][:44]:<44} [{u['ThematicLithology'][:22]}/{u['ThematicRockType'][:18]}] -> {e[0] or 'fill'} ({e[1]})")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["label", "unit", "lithology", "rocktype", "terrane_group", "rock", "km2", "note"])
            for key, e in sorted(units.items(), key=lambda t: -t[1][2]):
                u = e[3]
                w.writerow([u["MapUnit"], u["MapUnitName"], u["ThematicLithology"], u["ThematicRockType"],
                            u["ThematicTerraneGroup"], e[0] or "(fill)", round(e[2], 1), e[1]])
        print(f"wrote {args.csv}")


def cmd_table(args):
    if args.source == "ogdc":
        return cmd_table_ogdc(args)
    import pyogrio.raw as raw
    cache = args.cache
    gdb = ensure_sgmc(cache)
    meta, _f, _g, data = raw.read(str(gdb), layer="SGMC_Geology", where="STATE='OR'", read_geometry=False,
                                  columns=FIELDS + ["Shape_Area"])
    col = {n: data[i] for i, n in enumerate(meta["fields"])}
    units: dict = {}
    for i in range(len(col["STATE"])):
        u = {k: (str(col[k][i]) if col[k][i] is not None else "") for k in FIELDS}
        key = (u["UNIT_LINK"], u["ORIG_LABEL"], u["UNIT_NAME"], u["MAJOR1"], u["MAJOR2"], u["MAJOR3"], u["MINOR1"],
               u["GENERALIZED_LITH"])
        rock, why = classify_unit(u)
        if u["GENERALIZED_LITH"].startswith("Water"):
            rock, why = None, "water"
        e = units.setdefault(key, [rock, why, 0.0, u])
        e[2] += float(col["Shape_Area"][i]) / 1e6
    land = sum(e[2] for e in units.values() if not e[3]["GENERALIZED_LITH"].startswith("Water"))
    by_rock: dict = {}
    for e in units.values():
        if e[3]["GENERALIZED_LITH"].startswith("Water"):
            continue
        by_rock[e[0] or "(cover: filled)"] = by_rock.get(e[0] or "(cover: filled)", 0.0) + e[2]
    print(f"Oregon, SGMC polygons on land (water polygons excluded): {land:,.0f} km2")
    for r, a in sorted(by_rock.items(), key=lambda t: -t[1]):
        print(f"  {r:<18}{a:>10,.0f} km2 {a / land * 100:5.1f} %")
    print("\nlargest units:")
    for key, e in [t for t in sorted(units.items(), key=lambda t: -t[1][2]) if not t[1][3]["GENERALIZED_LITH"].startswith("Water")][:70]:
        u = e[3]
        lith = "/".join(x for x in (u["MAJOR1"], u["MAJOR2"], u["MAJOR3"]) if x)
        print(f"  {e[2] / land * 100:5.2f} %  {u['ORIG_LABEL']:<7} {u['UNIT_NAME'][:46]:<46} [{lith[:34]}] -> {e[0] or 'fill'}")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["label", "unit", "major1", "major2", "major3", "minor1", "generalized", "rock", "km2", "note"])
            for key, e in sorted(units.items(), key=lambda t: -t[1][2]):
                u = e[3]
                w.writerow([u["ORIG_LABEL"], u["UNIT_NAME"], u["MAJOR1"], u["MAJOR2"], u["MAJOR3"], u["MINOR1"],
                            u["GENERALIZED_LITH"], e[0] or "(fill)", round(e[2], 1), e[1]])
        print(f"wrote {args.csv}")


PALETTE = {"andesite": (122, 128, 140), "basalt": (45, 50, 60), "chalk": (236, 232, 205), "chert": (190, 90, 60),
           "claystone": (168, 112, 82), "conglomerate": (120, 100, 60), "granite": (226, 168, 176),
           "limestone": (120, 175, 205), "peridotite": (60, 140, 70), "phyllite": (150, 90, 170),
           "sandstone": (232, 196, 110), "shale": (80, 100, 140), "slate": (110, 70, 110)}


def cmd_overview(args):
    from PIL import Image, ImageDraw
    from vegetation import read_rwv
    cov = json.loads((args.cells / "coverage.json").read_text())
    b = cov["bounds"]
    step = args.step
    s0, w0 = math.floor(b["south"]), math.floor(b["west"])
    ny, nx = math.ceil(b["north"]) - s0, math.ceil(b["east"]) - w0
    cs = SPD // step
    img = np.full((ny * cs, nx * cs, 3), 255, dtype=np.uint8)
    lut = np.zeros((256, 3), dtype=np.uint8)
    for k, r in CLASSES.items():
        lut[int(k)] = PALETTE[r]
    for e in cov["geology"]["cells"]:
        lat0, lon0 = parse_cell(e["name"])
        hdr, arr = read_rwv(args.cells / f"{e['name']}{EXT}")
        sub = arr[step // 2::step, step // 2::step]
        rgb = lut[sub].astype(np.float32)
        fill = (sub > FILL_OFFSET)[..., None]
        rgb = np.where(fill, rgb * 0.6 + 255 * 0.4, rgb).astype(np.uint8)   # fill is washed out
        y = (s0 + ny - 1 - lat0) * cs
        x = (lon0 - w0) * cs
        img[y:y + cs, x:x + cs] = rgb
    im = Image.fromarray(img)
    legend_w = 190
    out = Image.new("RGB", (im.width + legend_w, max(im.height, 14 * 22 + 40)), (255, 255, 255))
    out.paste(im, (0, 0))
    dr = ImageDraw.Draw(out)
    y = 10
    dr.text((im.width + 10, y), "Surface rock", fill=(0, 0, 0))
    for r in ROCKS:
        y += 20
        dr.rectangle([im.width + 10, y, im.width + 28, y + 14], fill=PALETTE[r], outline=(0, 0, 0))
        dr.text((im.width + 36, y + 1), r, fill=(0, 0, 0))
    y += 28
    dr.text((im.width + 10, y), "Washed-out tint: fill", fill=(90, 90, 90))
    dr.text((im.width + 10, y + 14), "(rock under cover or sea)", fill=(90, 90, 90))
    Path(args.png).parent.mkdir(parents=True, exist_ok=True)
    out.save(args.png)
    print(f"wrote {args.png} ({out.width} x {out.height})")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    default_cache = Path("D:/RealWorld/baker-cache")
    if argv and argv[0] == "show":
        ap = argparse.ArgumentParser(prog="geology.py show")
        ap.add_argument("lat", type=float)
        ap.add_argument("lon", type=float)
        ap.add_argument("--cells", type=Path, default=Path("D:/RealWorld/rigdata/cells"))
        ap.add_argument("--cache", type=Path, default=None, help="also name the SGMC unit (needs a prior bake run)")
        return cmd_show(ap.parse_args(argv[1:]))
    if argv and argv[0] == "table":
        ap = argparse.ArgumentParser(prog="geology.py table")
        ap.add_argument("--cache", type=Path, default=default_cache)
        ap.add_argument("--csv", type=Path, default=None)
        ap.add_argument("--source", choices=("sgmc", "ogdc"), default="sgmc",
                        help="sgmc: the SGMC table (geology-lithology.csv); ogdc: DOGAMI OGDC-7 (geology-lithology-ogdc.csv)")
        return cmd_table(ap.parse_args(argv[1:]))
    if argv and argv[0] == "overview":
        ap = argparse.ArgumentParser(prog="geology.py overview")
        ap.add_argument("png")
        ap.add_argument("cells", type=Path)
        ap.add_argument("--step", type=int, default=36, help="sample every Nth sample (default 36: 100 per degree)")
        return cmd_overview(ap.parse_args(argv[1:]))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cells", type=Path, help="a bake folder (coverage.json and the .rwc cells)")
    ap.add_argument("--cache", type=Path, default=default_cache, help="source cache (default D:/RealWorld/baker-cache)")
    ap.add_argument("--only", nargs="*", help="only these cells (the others' .rwg files and entries are kept)")
    ap.add_argument("--jobs", type=int, default=None, help="worker processes (default min(12, cores))")
    cmd_bake(ap.parse_args(argv))


if __name__ == "__main__":
    main()
