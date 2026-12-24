"""Writes realworldassets/assets/realworldassets/patches/cooking-roots.json: our wild roots and roasted acorns as ingredients of vanilla's
cooking recipes. Vanilla lists its ingredients by code in every slot's validStacks (and a wildcard only matches its own domain), so
each slot that takes carrots takes camas and wapato too (raw, as vanilla's raw vegetables), and each that takes peanuts takes roasted
acorns (a nut). Run after a change to vanilla's recipes:  python tools/assets/make_cooking_patches.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vsjson  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[1]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
SURVIVAL = vs_root() / "assets/survival"
OUT = HERE.parent.parent / "realworldassets/assets/realworldassets/patches/cooking-roots.json"
ROOTS = ["realworldassets:wildroot-camas-raw", "realworldassets:wildroot-wapato-raw"]
NUTS = ["realworldassets:acorn-roasted"]
RECIPES = ["vegetablestew", "meatystew", "soup", "porridge"]

patches = []
for r in RECIPES:
    rec = vsjson.load(SURVIVAL / "recipes/cooking" / f"{r}.json")
    for i, ing in enumerate(rec.get("ingredients", [])):
        stacks = ing.get("validStacks") or []
        for key, codes in (("vegetable-carrot", ROOTS), ("legume-peanut", NUTS)):
            near = next((s for s in stacks if s.get("code") == key), None)
            if near is None:
                continue
            for c in codes:
                v = dict(near)
                v["code"] = c
                patches.append({"file": f"game:recipes/cooking/{r}.json", "op": "add", "path": f"/ingredients/{i}/validStacks/-", "value": v, "side": "Universal"})
OUT.write_text(json.dumps(patches, indent=1) + "\n", encoding="utf8")
print(len(patches), "patches ->", OUT)
