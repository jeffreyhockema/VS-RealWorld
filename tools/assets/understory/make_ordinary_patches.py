#!/usr/bin/env python3
"""Writes worldgen/rw-ordinarypatches/understory.json: the pack's plants in an ordinary (vanilla) world.

In a Real World world the vegetation classes choose the understory (worldgen/rw-blockpatches/understory.json, with its own
chances and quantities). In an ordinary world the plants are placed by vanilla's block patch generator on climate alone, beside
vanilla's own patches (worldgen/blockpatches/*.json), so each plant here keeps the block codes, climate, placement and offsets
of its Real World patch and gets a density like vanilla's comparable plants: the expected number of plants a 32 x 32 chunk gets
(chance x quantity) is about what vanilla's berry bushes (0.1 x 5), flowers (0.2 x 8 to 0.15 x 75) and ferns (3 x 5) get.

    python tools/assets/understory/make_ordinary_patches.py            rewrite the file
    python tools/assets/understory/make_ordinary_patches.py --report   also print our plants per chunk against vanilla's
                                                                       over a grid of climates (the file is not written)

The table below is what differs from the Real World patch: dens = (chance, quantity avg, quantity var); anything else in a row
replaces that field of the patch. Plants vanilla has itself (deerfern) are left out.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vsjson  # noqa: E402

ROOT = HERE.parents[2]
A = ROOT / "realworldassets" / "assets" / "realworldassets" / "worldgen"
SRC = A / "rw-blockpatches" / "understory.json"
OUT = A / "rw-ordinarypatches" / "understory.json"
sys.path.append(str(Path(__file__).resolve().parents[2]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
VANILLA = vs_root() / "assets/survival/worldgen/blockpatches"

# plant: (chance, avg, var, overrides)   (y is a fraction above the sea, (y - 110) / 146)
T = {
    # ---- ferns and the forest floor
    "swordfern": (2.5, 5, 3, {}),
    "brackenfern": (1, 6, 4, {}),
    "ladyfern": (1.5, 5, 3, {}),
    "oxalis": (1.2, 8, 6, {}),
    "trillium": (0.3, 4, 3, {}),
    "skunkcabbage": (0.4, 6, 4, {}),
    "clubmoss": (0.5, 8, 5, {}),
    "moss": (0.8, 10, 6, {}),
    "beargrass": (0.3, 6, 4, {"minY": 0.25}),
    # ---- berries and fruit shrubs
    "salal": (0.2, 6, 5, {}),
    "oregongrape": (0.12, 5, 4, {}),
    "salmonberry": (0.12, 5, 4, {}),
    "huckleberry": (0.1, 5, 4, {"maxY": 0.7}),
    "evergreenhuckleberry": (0.1, 5, 4, {}),
    "thimbleberry": (0.1, 5, 4, {}),
    "blackberry": (0.12, 6, 5, {"maxY": 0.62}),
    "mountainhuckleberry": (0.08, 5, 4, {"minY": 0.2}),
    "serviceberry": (0.08, 4, 3, {}),
    "toyon": (0.08, 4, 3, {}),
    "elderberry": (0.06, 3, 2, {}),
    "wildgrape": (0.05, 4, 3, {}),
    # ---- shrubs
    "devilsclub": (0.2, 3, 2, {}),
    "rhododendron": (0.2, 3, 2, {}),
    "oceanspray": (0.25, 3, 2, {}),
    "snowberry": (0.25, 4, 3, {}),
    "ninebark": (0.15, 3, 2, {}),
    "wildrose": (0.2, 4, 3, {}),
    "sitkaalder": (0.2, 3, 2, {}),
    "scotchbroom": (0.3, 5, 4, {"maxY": 0.62}),
    "ceanothus": (0.2, 3, 2, {}),
    "manzanita": (0.25, 4, 3, {}),
    "englishivy": (0.5, 12, 8, {}),
    # ---- steppe, chaparral and desert
    "sagebrush": (1, 8, 6, {}),
    "bitterbrush": (0.3, 5, 4, {}),
    "rabbitbrush": (0.3, 5, 4, {}),
    "stiffsage": (0.3, 6, 4, {}),
    "chamise": (0.6, 8, 6, {}),
    "buckwheat": (0.3, 5, 4, {}),
    "coyotebrush": (0.4, 6, 4, {}),
    "casagebrush": (0.3, 6, 4, {}),
    "sage": (0.25, 4, 3, {}),
    "creosote": (1, 6, 4, {}),
    "bursage": (0.6, 6, 4, {}),
    "brittlebush": (0.3, 4, 3, {}),
    "blackbrush": (0.25, 3, 2, {}),
    "saltbush": (0.5, 6, 4, {}),
    "pricklypear": (0.25, 3, 2, {}),
    "ocotillo": (0.15, 3, 2, {}),
    "mojaveyucca": (0.25, 3, 2, {}),
    "agave": (0.15, 2, 1, {}),
    "cholla": (0.5, 3, 2, {}),
    # ---- grasses
    "bunchgrass": (1.5, 15, 8, {}),
    "cheatgrass": (1, 10, 6, {}),
    "wildoats": (1.2, 14, 8, {}),
    "beachgrass": (1.5, 12, 8, {"minY": -0.05, "maxY": 0.04}),
    "pampasgrass": (0.25, 3, 2, {}),
    # ---- flowers
    "camas": (0.12, 9, 6, {}),
    "lupine": (0.15, 8, 6, {}),
    "paintbrush": (0.12, 5, 4, {}),
    "balsamroot": (0.12, 7, 5, {}),
    "fireweed": (0.15, 8, 6, {}),
    "heather": (0.3, 18, 10, {}),
    "avalanchelily": (0.12, 10, 6, {"minY": 0.3}),
    "westernanemone": (0.1, 8, 5, {"minY": 0.3}),
    "partridgefoot": (0.12, 12, 6, {"minY": 0.3}),
    "shootingstar": (0.12, 10, 6, {}),
    "lomatium": (0.12, 10, 6, {}),
    "phlox": (0.12, 10, 6, {}),
    "goldfields": (0.2, 14, 8, {}),
    "owlsclover": (0.15, 10, 6, {}),
    "californiapoppy": (0.15, 12, 8, {}),
    "mugwort": (0.1, 6, 4, {}),
    "sandverbena": (0.12, 10, 6, {"minY": -0.05, "maxY": 0.04}),
    "desertlily": (0.1, 3, 2, {}),
    "desertmarigold": (0.15, 8, 5, {}),
    "starthistle": (0.2, 10, 6, {}),
    "mustard": (0.2, 10, 6, {}),
    # ---- water edges
    "tule": (0.5, 30, 15, {}),
    "sedge": (0.5, 18, 8, {}),
    "rush": (0.4, 14, 6, {}),
    "wapato": (0.4, 6, 4, {}),
    "reedcanarygrass": (0.4, 16, 8, {}),
    "arundo": (0.3, 10, 6, {}),
    "knotweed": (0.3, 6, 4, {}),
    "pickleweed": (0.5, 14, 8, {"minY": -0.1, "maxY": 0.03}),
}
# the plants of the surface patches (wildfood.json) that the ordinary file also places
EXTRA = [
    {"plant": "wapato", "blockCodes": ["realworldassets:flower-wapato"], "minTemp": 0, "maxTemp": 28, "minRain": 0.3,
     "offsetX": {"avg": 0, "var": 4}, "offsetZ": {"avg": 0, "var": 4}, "placement": "NearWater", "maxHeightDifferential": 2},
]
# vanilla has these itself: not repeated
SKIP = {"deerfern"}

GROUPS = [
    ("forest floor", ["swordfern", "brackenfern", "ladyfern", "oxalis", "trillium", "skunkcabbage", "clubmoss", "moss", "beargrass"]),
    ("berries and fruit shrubs", ["salal", "oregongrape", "salmonberry", "huckleberry", "evergreenhuckleberry", "thimbleberry",
                                  "blackberry", "mountainhuckleberry", "serviceberry", "toyon", "elderberry", "wildgrape"]),
    ("shrubs", ["devilsclub", "rhododendron", "oceanspray", "snowberry", "ninebark", "wildrose", "sitkaalder", "scotchbroom",
                "ceanothus", "manzanita", "englishivy"]),
    ("steppe, chaparral and desert", ["sagebrush", "bitterbrush", "rabbitbrush", "stiffsage", "chamise", "buckwheat", "coyotebrush",
                                      "casagebrush", "sage", "creosote", "bursage", "brittlebush", "blackbrush", "saltbush",
                                      "pricklypear", "ocotillo", "mojaveyucca", "agave", "cholla"]),
    ("grasses", ["bunchgrass", "cheatgrass", "wildoats", "beachgrass", "pampasgrass"]),
    ("flowers", ["camas", "lupine", "paintbrush", "balsamroot", "fireweed", "heather", "avalanchelily", "westernanemone",
                 "partridgefoot", "shootingstar", "lomatium", "phlox", "goldfields", "owlsclover", "californiapoppy", "mugwort",
                 "sandverbena", "desertlily", "desertmarigold", "starthistle", "mustard"]),
    ("water edges", ["tule", "sedge", "rush", "wapato", "reedcanarygrass", "arundo", "knotweed", "pickleweed"]),
]
ORDER = ["plant", "blockCodes", "minTemp", "maxTemp", "minRain", "maxRain", "minForest", "maxForest", "minShrub", "minFertility",
         "maxFertility", "minY", "maxY", "quantity", "offsetX", "offsetZ", "maxHeightDifferential", "chance", "placement"]


def build():
    src = {p["plant"]: p for p in vsjson.load(SRC)}
    src.update({p["plant"]: p for p in EXTRA})
    out = {}
    for plant, (chance, avg, var, over) in T.items():
        p = dict(src[plant])
        p["quantity"] = {"avg": avg, "var": var}
        p["chance"] = chance
        p.update(over)
        out[plant] = p
    return out


def fmt(v):
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k}: {fmt(x)}" for k, x in v.items()) + " }"
    if isinstance(v, list):
        return "[" + ", ".join(fmt(x) for x in v) + "]"
    return json.dumps(v)


def text(patches):
    lines = ["[",
             "\t// The pack's understory plants in an ordinary (vanilla) world, in vanilla's block patch format: placed by the",
             "\t// climate alone, beside vanilla's own patches, at densities like vanilla's berry bushes, flowers, ferns and reeds",
             "\t// (tools/assets/understory/make_ordinary_patches.py writes this file; run it with --report for the comparison).",
             "\t// Temperature in degrees C, rain, forest and fertility 0..1, y a fraction of the height above the sea.",
             "\t// \"plant\" is the species id, as in worldgen/rw-blockpatches/understory.json."]
    seen = set(SKIP)
    first = True
    for title, plants in GROUPS:
        lines.append("")
        lines.append(f"\t// ---- {title}")
        for plant in plants:
            seen.add(plant)
            p = patches[plant]
            lines.append("\t{")
            keys = [k for k in ORDER if k in p] + [k for k in p if k not in ORDER]
            groups = [["plant"], ["blockCodes"], [k for k in keys if k.startswith(("min", "max")) and k != "maxHeightDifferential"],
                      ["quantity"], [k for k in keys if k.startswith("offset") or k == "maxHeightDifferential"], ["chance", "placement"]]
            rows = []
            for g in groups:
                g = [k for k in g if k in p]
                if g:
                    rows.append(", ".join(f"{k}: {fmt(p[k])}" for k in g))
            for i, r in enumerate(rows):
                lines.append("\t\t" + r + ("," if i < len(rows) - 1 else ""))
            lines.append("\t},")
    lines[-1] = "\t}"
    lines.append("]")
    missing = set(patches) - seen
    assert not missing, missing
    return "\n".join(lines) + "\n"


def expected(patch, temp, rain, forest, y_rel, fert):
    """Plants per chunk the patch gives at one spot (0 when its limits do not fit)."""
    if not (patch.get("minTemp", -30) <= temp <= patch.get("maxTemp", 40)):
        return 0.0
    if not (patch.get("minRain", 0) <= rain <= patch.get("maxRain", 1)):
        return 0.0
    if not (patch.get("minForest", 0) <= forest <= patch.get("maxForest", 1)):
        return 0.0
    if not (patch.get("minY", -0.3) <= y_rel <= patch.get("maxY", 1)):
        return 0.0
    if not (patch.get("minFertility", 0) <= fert <= patch.get("maxFertility", 1)):
        return 0.0
    q = patch.get("quantity") or {}
    return patch.get("chance", 0.05) * q.get("avg", 7)


def report(patches):
    van = []
    for f in sorted(VANILLA.glob("*.json")):
        if f.stem in ("aquatic", "aquatic-coral", "crop", "lorecontent", "stonesshells", "mushroom"):
            continue
        van += [p for p in vsjson.load(f) if not any(k in c for c in p["blockCodes"] for k in ("termite", "meteorite", "cactus", "croton", "rafflesia", "glowworm", "wildbeehive", "loosestick", "fruittree"))]
    ours = list(patches.values())
    print("plants per chunk, ours / vanilla's own (ferns, berries, flowers, grass and the other plants), at forest 0.1 / 0.7")
    print("temp  " + "".join(f"{r:>21}" for r in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9)) + "   (columns: rain; y 0.1 above the sea)")
    for t in range(-5, 31, 5):
        row = []
        for r in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):
            cell = []
            for forest in (0.1, 0.7):
                rain255 = r * 255
                temp_scaled = t
                desc = max(0, min(255, int((temp_scaled + 20) * 4.25)))
                fert_raw = min(255.0, rain255 / 2 + max(0.0, rain255 * desc / 512))
                fert = int(max(0.0, fert_raw - 0)) / 255
                o = sum(expected(p, t, r, forest, 0.1, fert) for p in ours)
                v = sum(expected(p, t, r, forest, 0.1, fert) for p in van)
                cell.append(f"{o:.0f}/{v:.0f}")
            row.append("  " + " ".join(f"{c:>9}" for c in cell))
        print(f"{t:>4}  " + "".join(row))


def main():
    patches = build()
    if "--report" in sys.argv:
        report(patches)
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text(patches), encoding="utf-8", newline="\n")
    print(f"{len(patches)} patches written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
