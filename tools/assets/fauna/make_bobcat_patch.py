"""Writes the bobcat patch for Fauna of the Stone Age: Felinae (docs/GAMEPLAY.md, "Animal mods").

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_bobcat_patch.py <felinae mod folder>

Felinae has no bobcat. Its Eurasian and Iberian lynxes are the Canada lynx's shape with their own skins, so the bobcat is one
more type of the same kind: "lynxrufus". This reads the installed Felinae (the folder with modinfo.json, unpacked) and writes

    realworldassets/assets/realworldassets/patches/felinae-bobcat.json   JSON patches, each with dependsOn felinae
    realworldassets/assets/realworldassets/lang/parts/felinae-bobcat.json names, as felinae: keys (run merge_lang.py after)

Nothing of Felinae is copied: the patches add "lynxrufus" beside "lynxcanadensis" wherever the files name the Canada lynx
(variant states, recipe variants, every ByType key, the bobcat's value a copy of the lynx's), a little smaller and lighter.
A ByType map is replaced whole (first match wins, so the bobcat's key goes right after the lynx's, ahead of any "*"); lists
get "add" ops. Shape maps send the bobcat to the Canada lynx's shapes; the skin is ours, painted by make_bobcat.py into
realworldassets/assets/felinae/textures/entity/animal/mammal/felinae/lynxrufus-{adult,baby}.png, the path Felinae's
"{type}"/"{species}" texture paths already lead to. Felinae updates: run this again on the new version.
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from vsjson import loads  # noqa: E402

REPO = HERE.parent.parent.parent
OUT_PATCH = REPO / "realworldassets/assets/realworldassets/patches/felinae-bobcat.json"
OUT_LANG = REPO / "realworldassets/assets/realworldassets/lang/parts/felinae-bobcat.json"

SRC, NEW = "lynxcanadensis", "lynxrufus"
SHAPE_SRC = "lynxpardinus"   # its shape keys already point at the Canada lynx's shapes
# bobcat against Canada lynx: 6-13 kg against 8-14, shorter legs, no snowshoe feet. r2 (run 46027, every side shot from 5.2 blocks):
# at 0.92 the bobcat stood lower than vanilla's red fox (208 px against 220); a bobcat (45-58 cm at the shoulder) stands over a red
# fox (35-50 cm) and about level with a Canada lynx, so the model scale is the lynx's less 2 %; it stays lighter (weight 0.8)
SCALE = {"sizebytype": 0.98, "hitboxsizebytype": 0.98, "deadhitboxsizebytype": 0.98, "eyeheightbytype": 0.97, "weightbytype": 0.8}

# r2 (docs/reviews/graphics/bobcat-r2.md): the lynx shape's big snowshoe paws. The shape is Felinae's (shared with the lynxes),
# so the patch only tells the game which of its elements to draw for the bobcat (CompositeShape selectiveElements, honoured by
# EntityShapeRenderer; ignoreElements matches top-level elements only): everything but the four toe boxes on each foot, so the
# paw is the narrower, lower "Toes"/"Fingers" pad (adult 2.0 wide for 2.8, 1.2 high for 1.55). A path ending in a name with no
# "/*" draws that element without its children.
_HIND = "Body/Abdomen/Hip/{s} Upper Leg/{s} Lower Leg/{s} Foot/{s} Toes"
_FORE = "Body/{s} Shoulder/{s} Upper Arm/{s} Lower Arm/{s} Hand"
SELECTIVE = ["Body/Abdomen/Hip/Tail 1/*", "Body/Neck/*"] + [p for s in ("Right", "Left") for p in (
    _HIND.format(s=s), _FORE.format(s=s) + f"/{s} Fingers", _FORE.format(s=s) + f"/{s} Thumb/*")]

# r2 (coordinator): the bobcat's main prey, our own lagomorphs and the ground squirrel, by code path (the AI tasks match entityCodes
# on the path). Felinae's hunting tasks are shared by all its cats and pick prey by tag ("huntable"), with "placeholder" codes;
# these codes are added to the adult's seek task and its two hunting attacks, so Felinae's lynxes take them too (the snowshoe hare
# is the Canada lynx's main prey). The tasks are found by content, not index, so a Felinae update that reorders them still works.
PREY = ["cottontail-*", "snowshoehare-*", "groundsquirrel-*", "douglassquirrel-*"]

FILES = ["entities/animal/mammal/felinae-adult.json", "entities/animal/mammal/felinae-baby.json", "itemtypes/animals.json",
         "itemtypes/resource/headmount.json", "itemtypes/resource/pelt.json", "itemtypes/resource/taxidermy.json",
         "recipes/grid/hide.json", "recipes/grid/hide-salted.json", "recipes/grid/oiledhide.json"]


def esc(k):
    return str(k).replace("~", "~0").replace("/", "~1")


def scaled(v, f):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(v * f, 4)
    if isinstance(v, dict):
        return {k: scaled(x, f) if k in ("x", "y", "z") else x for k, x in v.items()}
    return v


def is_shape_map(name):
    return name.lower().startswith("shape") and name.lower().endswith("bytype")


def transform(node, name=""):
    """The node with the bobcat added everywhere below it."""
    if isinstance(node, dict):
        out = {}
        keys = list(node.keys())
        src = SRC
        if is_shape_map(name) and any(SHAPE_SRC in k for k in keys):
            src = SHAPE_SRC
        generic_shape = is_shape_map(name) and not any(SRC in k or SHAPE_SRC in k for k in keys)
        for k in keys:
            v = transform(node[k], k)
            if generic_shape and "{species}" in json.dumps(v):
                # pelts, mounts: one shape folder per species; the bobcat uses the lynx's ("*-baby-*" -> "*-baby-*-lynxrufus")
                # the species is the last variant: "*-baby-*" -> "*-baby-lynxrufus" (r1 wrote "*-baby-*-lynxrufus", which no code
                # matches: the game warned "Did not find required shape .../lynxrufus/headmount-baby.json" for the kitten's pelt and mount)
                rk = "*-" + NEW if k == "*" else k[:-1] + NEW if k.endswith("-*") else k + "-" + NEW
                out[rk] = json.loads(json.dumps(v).replace("{species}", SRC))
            out[k] = v
            if src in k:
                # shape keys: the Iberian lynx's value as it is (the Canada lynx's shape); the rest: the Canada lynx's, renamed
                nv = copy.deepcopy(v) if src == SHAPE_SRC else json.loads(json.dumps(v).replace(SRC, NEW))
                if src == SHAPE_SRC and isinstance(nv, dict) and "entity/animal/mammal/felinae/lynxcanadensis-" in nv.get("base", ""):
                    nv["selectiveElements"] = SELECTIVE   # the live animal's shape (adult and kitten), not pelts or mounts
                f = SCALE.get(name.lower())
                out[k.replace(src, NEW)] = scaled(nv, f) if f else nv
        return out
    if isinstance(node, list):
        out = [transform(x, name) for x in node]
        for x in node:
            if isinstance(x, str) and SRC in x and x.replace(SRC, NEW) not in out:
                out.append(x.replace(SRC, NEW))
        return out
    return node


def touches(node, name=""):
    """Whether this node itself names the lynx (a key here, or a string element here)."""
    if isinstance(node, dict):
        return any(SRC in k for k in node) or (is_shape_map(name) and (any(SHAPE_SRC in k for k in node)
                                                                         or "{species}" in json.dumps(node)))
    if isinstance(node, list):
        return any(isinstance(x, str) and SRC in x for x in node)
    return False


def ops_for(node, ptr, name, file):
    if touches(node, name):
        if isinstance(node, list):
            for x in transform(node, name)[len(node):]:
                yield {"file": file, "op": "add", "path": ptr + "/-", "value": x}
            for i, x in enumerate(node):   # nested lists or maps inside the list
                if not isinstance(x, str):
                    yield from ops_for(x, f"{ptr}/{i}", name, file)
        else:
            yield {"file": file, "op": "replace", "path": ptr, "value": transform(node, name)}
        return
    if isinstance(node, dict):
        for k, v in node.items():
            yield from ops_for(v, f"{ptr}/{esc(k)}", k, file)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from ops_for(v, f"{ptr}/{i}", name, file)


def prey_ops(doc, file):
    """add ops putting PREY into the entityCodes of the adult's prey seek task (a seekentity with no allOf/anyOf tag rule) and of its
    hunting attacks (meleeattack with entityTags allOf huntable)."""
    out = []
    for bi, b in enumerate(doc.get("server", {}).get("behaviors", [])):
        if b.get("code") != "taskai":
            continue
        for ti, t in enumerate(b.get("aitasks", [])):
            tags = t.get("entityTags") or {}
            prey_seek = t.get("code") == "seekentity" and not tags.get("allOf") and not tags.get("anyOf")
            dmg = max([v for k, v in (t.get("damageByType") or {}).items() if SRC in k] or [t.get("damage", 0)])
            hunt = t.get("code") == "meleeattack" and "huntable" in json.dumps(tags.get("allOf", [])) and dmg >= 1   # not the 0.4 swipe
            if not (prey_seek or hunt) or not isinstance(t.get("entityCodes"), list):
                continue
            for c in PREY:
                if c not in t["entityCodes"]:
                    out.append({"file": file, "op": "add", "path": f"/server/behaviors/{bi}/aitasks/{ti}/entityCodes/-", "value": c})
    return out


def lang(felinae):
    en = loads((felinae / "assets/felinae/lang/en.json").read_text(encoding="utf-8-sig"))
    out = {}
    for k, v in en.items():
        if SHAPE_SRC not in k:
            continue
        nk = k.replace(SHAPE_SRC, NEW)
        if not nk.startswith(("game:", "felinae:")):
            nk = "felinae:" + nk
        nv = v.strip().replace("a Iberian Lynx", "a bobcat").replace("Iberian Lynx", "Bobcat")
        out[nk] = nv
    return out


def main():
    felinae = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if felinae is None or not (felinae / "modinfo.json").exists():
        sys.exit("usage: make_bobcat_patch.py <unpacked Felinae folder, the one with modinfo.json>")
    info = loads((felinae / "modinfo.json").read_text(encoding="utf-8-sig"))
    ops = []
    for rel in FILES:
        p = felinae / "assets/felinae" / rel
        if not p.exists():
            print(f"missing in this Felinae: {rel}")
            continue
        doc = loads(p.read_text(encoding="utf-8-sig"))
        ops += list(ops_for(doc, "", "", "felinae:" + rel))
        if rel.endswith("felinae-adult.json"):
            ops += prey_ops(doc, "felinae:" + rel)
    for o in ops:
        o["dependsOn"] = [{"modid": "felinae"}]
    head = {"_comment": f"Generated by tools/assets/fauna/make_bobcat_patch.py from Felinae {info.get('version')}: the bobcat (lynxrufus)."}
    OUT_PATCH.write_text(json.dumps(ops, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    names = lang(felinae)
    OUT_LANG.write_text(json.dumps(names, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(ops)} patch ops from Felinae {info.get('version')} -> {OUT_PATCH.relative_to(REPO)}; {len(names)} names -> {OUT_LANG.relative_to(REPO)}")
    print(head["_comment"])


if __name__ == "__main__":
    main()
