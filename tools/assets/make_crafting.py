"""Makes the recipes that let Real World's woods stand in for vanilla's (docs/GAMEPLAY.md, "Crafting").

    tools/.venv/Scripts/python.exe tools/assets/make_crafting.py

Vanilla's recipes name their wood ingredients with wildcards in the game domain (`log-placed-*-ud`), and a wildcard only matches
its own domain (WildcardUtil.Match), so none of our `realworldassets:log-placed-<id>-ud` logs, `realworldassets:supportbeam-<id>` beams
or log sections fit them. Per tree species (tools/assets/species/<id>.json) this writes, and make_tree.py does not:

    realworldassets/assets/realworldassets/recipes/barrel/tannin-weak.json,
    realworldassets/assets/realworldassets/recipes/barrel/tannin-strong.json
        vanilla's weak and strong tannin (1 log + 10 L water or weak tannin, sealed 24 h) for every species with
        "tannin": true: the woods Oregon really tanned with (tanoak above all, the oaks, western hemlock, red alder,
        Douglas-fir). Vanilla takes only oak and acacia logs.
    realworldassets/assets/realworldassets/recipes/grid/vanillawood/<same path as vanilla's>.json
        a copy of every vanilla grid recipe that takes a log, log section, debarked log or support beam of a vanilla wood by
        wildcard (doors, rafts and oars, pans, clubs, bow staves, rough-hewn fences, mechanical power parts, figureheads,
        log quads ...), with the wildcard in our domain, the woods of our species that match vanilla's own limits (a bow
        stave takes oak, maple or walnut, so our oaks and bigleaf maple), and every {wood} in the output set to the
        species' "productWood" (the vanilla wood its boards are), so the result is the vanilla block or item.
        Recipes whose output does not name the wood become one recipe for all species; the rest one per productWood.
    Specific single-wood recipes (birch log face mask, tree seed amulets) get one copy per matching species.

Recipes that make_tree.py already covers (planks, boards, firewood, debarking, beams, slabs, stairs, fences, gates) are left out.
Run it after changing a species spec's productWood, tannin or logSections.
"""
import copy
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VS = Path(os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory") / "assets" / "survival" / "recipes"
sys.path.insert(0, str(HERE))
from vsjson import load  # noqa: E402
from mods import CONTENT  # noqa: E402

OUT = CONTENT / "recipes"  # the content mod, Real World Asset Pack

# made by make_tree.py already
SKIP = {"debarkedlog.json", "plank.json", "planks.json", "firewood.json", "supportbeams.json", "woodenfence.json",
        "woodenfencegate.json"}
SKIP_DIRS = {"slabs", "stairs", "slabmode"}

# a tree seed or log that vanilla names for one wood, and our species that stand in for it
SEED_SUBS = {
    "pine": ["ponderosapine", "lodgepolepine", "sugarpine", "westernwhitepine", "shorepine"],
    "darkpine": ["douglasfir"],
    "larch": ["westernlarch"],
    "redwood": ["redwood"],
    "maple": ["bigleafmaple"],
    "oak": ["whiteoak", "blackoak"],
    "birch": ["aspen"],
    # the Cupressaceae stand in for vanilla's cypress (baldcypress, greenspirecypress, and arm.json's treeseed-*cypress)
    "baldcypress": ["redcedar", "incensecedar", "portorfordcedar", "westernjuniper"],
}
SPECIFIC_FILES = {"clothes/neck.json", "clothes/face.json", "clothes/arm.json"}


def species():
    out = {}
    for p in sorted((HERE / "species").glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        out[s["id"]] = s
    return out


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent="\t", ensure_ascii=False)
        f.write("\n")


# ---------------------------------------------------------------- tannin

def tannin(sp):
    woods = [i for i, s in sp.items() if s.get("tannin")]
    weak, strong = [], []
    for sid in woods:
        log = {"type": "block", "code": f"realworldassets:log-placed-{sid}-ud", "quantity": 1}
        weak.append({"code": "weaktannin", "sealHours": 24,
                     "ingredients": [log, {"type": "item", "code": "game:waterportion", "litres": 10}],
                     "output": {"type": "item", "code": "game:weaktanninportion", "litres": 10}})
        strong.append({"code": "strongtannin", "sealHours": 24,
                       "ingredients": [log, {"type": "item", "code": "game:weaktanninportion", "litres": 10}],
                       "output": {"type": "item", "code": "game:strongtanninportion", "litres": 10}})
    write(OUT / "barrel" / "tannin-weak.json", weak)
    write(OUT / "barrel" / "tannin-strong.json", strong)
    return woods


# ---------------------------------------------------------------- wood wildcards in vanilla's grid recipes

def tokens(variants):
    """The woods in an allowedVariants list ('oak', 'placed-oak-ud')."""
    out = set()
    for v in variants or []:
        v = re.sub(r"^placed-", "", v)
        v = re.sub(r"-(ud|ns|we)$", "", v)
        out.add(v)
    return out


def classify(code, ing, r):
    """(our code with @W@ where the wood is, the vanilla woods the recipe limits it to or None, the variable naming it) for a
    wood ingredient of vanilla's, or None."""
    allowed = ing.get("allowedVariants")
    name = ing.get("name")
    if code == "log-placed-*-ud":
        return "log-placed-@W@-ud", tokens(allowed) if allowed else None, name
    if code == "log-*" and allowed and all(a.startswith("placed-") for a in allowed):
        return "log-placed-@W@-ud", tokens(allowed), name
    if code.startswith("logsection-placed-*"):
        # section codes are logsection-placed-<wood>-<corner>-<rotation>, and every section drops as ne-ud. The corner must be
        # written out: the game takes all that a pattern's first * and what follows stand for as one variant, so a pattern with
        # two wildcards matches nothing once it has allowedVariants
        tmpl = "logsection-placed-@W@-ne-ud"
        return tmpl, tokens(allowed) if allowed else None, name
    if code == "debarkedlog-*-ud":
        return "debarkedlog-@W@-ud", None, name
    if code == "supportbeam-*" and allowed:  # the windmill sail
        return "supportbeam-@W@", tokens(allowed), name
    if code == "supportbeam-{wood}":
        rec = (r.get("allowedVariants") or {}).get("wood")
        return "supportbeam-@W@", set(rec) if rec else None, "wood"
    return None


def wood_recipes(sp):
    by_pw = {}
    for sid, s in sp.items():
        by_pw.setdefault(s.get("productWood", "pine"), []).append(sid)
    n_files = n_recipes = 0
    for f in sorted(VS.joinpath("grid").rglob("*.json")):
        rel = f.relative_to(VS / "grid").as_posix()
        if f.name in SKIP and f.parent == VS / "grid" or (f.relative_to(VS / "grid").parts[0] in SKIP_DIRS):
            continue
        try:
            recipes = load(f)
        except Exception as e:  # noqa: BLE001
            print("skip", rel, e)
            continue
        out = []
        for r in recipes if isinstance(recipes, list) else [recipes]:
            out += wood_clone(r, sp, by_pw)
            if rel in SPECIFIC_FILES:
                out += specific_clone(r, sp)
        if out:
            write(OUT / "grid" / "vanillawood" / rel, out)
            n_files += 1
            n_recipes += len(out)
    return n_files, n_recipes


def game_domain(o):
    """Unqualified codes in a mod's recipe mean the mod's own domain: give vanilla's the game: domain."""
    if isinstance(o, dict):
        c = o.get("code")
        if isinstance(c, str) and ":" not in c and not c.startswith("*"):
            o["code"] = "game:" + c
        for k, v in o.items():
            if k != "allowedVariants":
                game_domain(v)
    elif isinstance(o, list):
        for v in o:
            game_domain(v)
    return o


def wood_clone(r, sp, by_pw):
    ings = r.get("ingredients") or {}
    fam = {}
    for k, ing in ings.items():
        if ing.get("type") != "block" or not isinstance(ing.get("code"), str):
            continue
        c = classify(ing["code"], ing, r)
        if c:
            fam[k] = c
    if not fam:
        return []
    # species allowed by every wood ingredient
    allowed = set(sp)
    for k, (code, toks, _var) in fam.items():
        if "logsection" in code:
            allowed &= {i for i, s in sp.items() if s.get("logSections")}
        if toks is not None:
            allowed &= {i for i in sp if sp[i].get("productWood", "pine") in toks}
    if not allowed:
        return []
    bound = {v for (_c, _t, v) in fam.values() if v}
    bound.add("wood")
    text = json.dumps({k: v for k, v in r.items() if k not in ("ingredients", "allowedVariants")})
    text += json.dumps({k: v for k, v in ings.items() if k not in fam})
    uses_wood = any("{" + v + "}" in text for v in bound)
    groups = [(None, sorted(allowed))]
    if uses_wood:
        groups = [(pw, sorted(set(ids) & allowed)) for pw, ids in sorted(by_pw.items()) if set(ids) & allowed]
    out = []
    for pw, ids in groups:
        c = copy.deepcopy(r)
        for k, (code, _t, _v) in fam.items():
            ing = c["ingredients"][k]
            if "logsection" in code:
                sids = [i for i in ids if sp[i].get("logSections")]
            else:
                sids = ids
            if len(sids) == 1:  # one wood: name it, so the handbook shows the log itself
                ing["code"] = "realworldassets:" + code.replace("@W@", sids[0])
                ing.pop("allowedVariants", None)
            else:
                ing["code"] = "realworldassets:" + code.replace("@W@", "*")
                ing["allowedVariants"] = sids
            for key in ("name", "skipVariants"):
                ing.pop(key, None)
        if "allowedVariants" in c:
            c["allowedVariants"].pop("wood", None)
            if not c["allowedVariants"]:
                del c["allowedVariants"]
        if pw is not None:
            s = json.dumps(c)
            for v in bound:
                s = s.replace("{" + v + "}", pw)
            c = json.loads(s)
        out.append(game_domain(c))
    return out


def specific_clone(r, sp):
    """Recipes that name one vanilla wood's log or tree seed: a copy for each of our species that stands in for it."""
    ings = r.get("ingredients") or {}
    for k, ing in ings.items():
        code = ing.get("code")
        if not isinstance(code, str):
            continue
        woods = None
        if ing.get("type") == "item" and code == "treeseed-*" and ing.get("name") == "seed":
            # arm.json: one copy per vanilla seed it lists (lower-case "allowedvariants"), {seed} in the output the vanilla name
            out = []
            for van in ing.get("allowedvariants") or ing.get("allowedVariants") or []:
                for sid in SEED_SUBS.get(van, []):
                    if sid not in sp:
                        continue
                    c = copy.deepcopy(r)
                    for ik, iv in c["ingredients"].items():
                        if iv.get("code") == "*":  # unqualified, it would be read in our domain
                            iv["code"] = "game:*"
                    c["ingredients"][k] = {"type": "item", "code": f"realworldassets:treeseed-{sid}", "quantity": ing.get("quantity", 1)}
                    out.append(game_domain(json.loads(json.dumps(c).replace("{seed}", van))))
            return out
        if ing.get("type") == "item" and code == "treeseed-*cypress":
            code = "treeseed-baldcypress"
        if ing.get("type") == "item" and code.startswith("treeseed-") and code[9:] in SEED_SUBS:
            woods, kind = SEED_SUBS[code[9:]], "treeseed-"
        elif ing.get("type") == "block" and code == "log-placed-birch-ud":
            woods, kind = SEED_SUBS["birch"], "log-placed-"
        if woods:
            out = []
            for sid in woods:
                if sid not in sp:
                    continue
                c = copy.deepcopy(r)
                c["ingredients"][k]["code"] = f"realworldassets:{kind}{sid}" + ("-ud" if kind == "log-placed-" else "")
                out.append(game_domain(c))
            return out
    return []


def main():
    sp = species()
    woods = tannin(sp)
    print("tannin:", ", ".join(woods))
    nf, nr = wood_recipes(sp)
    print(f"{nr} recipes in {nf} files under realworldassets/assets/realworldassets/recipes/grid/vanillawood/")


if __name__ == "__main__":
    main()
