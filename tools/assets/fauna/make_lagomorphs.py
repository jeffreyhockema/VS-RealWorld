"""Makes the West Coast's rabbits and the snowshoe hare (docs/reviews/graphics/FAUNA-2026-12-14.md, lagomorphs-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_lagomorphs.py      (then tools/assets/merge_lang.py)

Vanilla's black-tailed jackrabbit (hare-jackblack) already covers the jackrabbits. Here:
    cottontail-{brush,desert,mountain}   brush rabbit (Sylvilagus bachmani), desert cottontail (S. audubonii), mountain cottontail
                                         (S. nuttallii): one entity, the species as its type
    snowshoehare-{summer,winter}         snowshoe hare (Lepus americanus): brown summer and white winter coats as variants. Vanilla has
                                         no seasonal coat (its arctic hare and fox are separate types): the swap by season needs code
                                         (lagomorphs-r1.md, "For the coordinator"); until then only the summer coat spawns.

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/lagomorph/{cottontail-<kind>,snowshoehare}-{adult,baby}.json   our own rig built the way vanilla
                                         builds its hare (make_lagomorphs_rig.py, fauna rework 3): tilted masses, the haunch from
                                         the hips and the thigh slab, wedge face, thin ears; vanilla's twelve animation codes
    textures/entity/animal/lagomorph/<code>-{adult,baby}.png   make_lagomorphs_paint.py: grizzled coat, the species' marks
    entities/animal/{cottontail,snowshoehare}-{adult,baby}.json   vanilla's hare-adult / hare-baby: AI, behaviours, sounds; our
                                         sizes, health, vanilla drops, spawn rows (placeholder heights: Wildlife.Own sets real metres)
    itemtypes/creature/creature-{cottontail,snowshoehare}.json   creative spawner items
    patches/lagomorph-prey.json          vanilla's foxes, wolves and bears hunt them wherever they hunt hares ("hare-*")
    lang/parts/lagomorphs.json

Real sizes (1 block = 1 m), nose to tail: brush rabbit 0.32 m, desert cottontail 0.38, mountain cottontail 0.37, snowshoe hare 0.46.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from make_lagomorphs_lib import (DOMAIN, WC, VANILLA, vanilla_entity, dump, game_paths, find_behavior, tasks,  # noqa: E402
                                    write_creature_item, update_lang)
import make_lagomorphs_paint as PA  # noqa: E402
import make_lagomorphs_rig as RG  # noqa: E402
from make_treesquirrel_lib import dump as dump_shape  # noqa: E402
from foes import foes  # noqa: E402
from PIL import Image  # noqa: E402

D = DOMAIN
SHAPE_DIR = WC / "shapes" / "entity" / "animal" / "lagomorph"
TEX_DIR = WC / "textures" / "entity" / "animal" / "lagomorph"
REF = f"{D}:entity/animal/lagomorph"

KINDS = ["brush", "desert", "mountain"]
COATS = ["summer", "winter"]
NAMES = {"brush": "Brush rabbit", "desert": "Desert cottontail", "mountain": "Mountain cottontail"}
# real nose-to-tail length in metres (brush rabbit 0.32 m, desert cottontail 0.38, mountain cottontail 0.37, snowshoe hare 0.46)
LENGTH = {"brush": 0.32, "desert": 0.38, "mountain": 0.37, "snowshoe": 0.46}
# the entities' client sizes, as released (0.910 to 0.930): worlds keep their animals' sizes and hitboxes. The rebuilt shapes are
# drawn to LENGTH at these sizes (make_lagomorphs_rig.K)
SIZE = {"brush": 0.407, "desert": 0.445, "mountain": 0.435, "snowshoe": 0.599}
PREDATORS = ["player", "wolf-*", "fox-*", "hyena-*", "bear-*", "coyote-*", "cougar-*", "felinae-*", "caninae-*"]


def size_of(kind):
    return SIZE[kind]


def shape_name(kind):
    return "snowshoehare" if kind in ("snowshoe", "summer", "winter") else f"cottontail-{kind}"


def tex_name(kind, age):
    return (f"snowshoehare-{kind}" if kind in COATS else f"cottontail-{kind}") + f"-{age}"


def build_assets(shape_dir=SHAPE_DIR, tex_dir=TEX_DIR):
    """Shapes (one per species and age, the snowshoe's two coats on one) and skins, all written in one go."""
    out = []
    for kind in KINDS + ["snowshoe"]:
        for age in ("adult", "baby"):
            P = RG.table(kind, age)
            m = RG.rabbit(P)
            m.pack()
            first = "summer" if kind == "snowshoe" else kind
            neck, hips = (m.by[n].size for n in ("Neck", "Hips"))
            sh = m.shape(RG.anims(m, P), f"{REF}/{tex_name(first, age)}",
                         attach={"Neck": {"rope": (round(neck[0] / 2, 2), round(neck[1] / 2, 2), round(neck[2] / 2, 2))},
                                 "Hips": {"Center": tuple(round(v / 2, 2) for v in hips)}})
            out.append((dump_shape, sh, shape_dir / f"{shape_name(kind)}-{age}.json"))
            for coat in (COATS if kind == "snowshoe" else [kind]):
                img = m.paint(PA.paint(PA.Brush(coat, age, m)))
                out.append(("png", img, tex_dir / f"{tex_name(coat, age)}.png"))
    for how, obj, path in out:
        if how == "png":
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(obj.astype(np.uint8), "RGBA").save(path)
        else:
            how(obj, path)


# ---------------------------------------------------------------- entities

def base_entity(name):
    """Vanilla's hare entity, sound paths in the game domain, without its spawn rows or its rope-leading."""
    e = game_paths(vanilla_entity(name))
    e["server"].pop("spawnconditionsByType", None)
    for side in ("client", "server"):
        e[side]["behaviors"] = [b for b in e[side]["behaviors"] if b["code"] != "ropetieable"]
    ts = tasks(e)
    ts[:] = [t for t in ts if t["code"] != "followleadholder"]
    return e


def common(e, code, group, age):
    e["code"] = code
    e["tags"] = ["animal", "huntable", age, "habitat-land"]
    e["variantgroups"] = [{"code": group, "states": KINDS if code == "cottontail" else COATS},
                          {"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    grp = "creaturegroup-" + code
    e["attributes"]["handbook"] = {"groupcode": grp, "trappableGroupCode": f"{grp}-{{age}}"}
    ts = tasks(e)
    for t in ts:
        if t["code"] == "fleeentity":
            t["entityCodes"] = foes(code, age, PREDATORS)
        if t["code"] == "idle" and "stopOnNearbyEntityCodes" in t:
            t["stopOnNearbyEntityCodes"] = foes(code, age, PREDATORS)
        if t["code"] == "stayclosetoentity":
            t["entityCode"] = f"{code}-{{{group}}}-adult-male"
    pitch = (1.2, 0.2) if code == "cottontail" else (1.05, 0.2)
    e["sounds"] = {"hurt": "game:creature/hare-hurt", "death": "game:creature/hare-hurt",
                   "idle": {"path": "game:creature/hare-idle", "pitch": {"avg": pitch[0], "var": pitch[1]}}}
    e["idleSoundChance"] = 0.03
    return e


def climate(kind):
    """Flat climate fields (as the marmot's); heights are placeholders: Wildlife.Own sets real metres (lagomorphs-r1.md)."""
    return {
        "brush": {"minTemp": 8, "maxTemp": 20, "minRain": 0.3, "maxRain": 1.0, "maxForest": 0.7, "minForestOrShrubs": 0.2},
        "desert": {"minTemp": 12, "maxTemp": 28, "minRain": 0.0, "maxRain": 0.5, "maxForest": 0.3},
        "mountain": {"minTemp": -6, "maxTemp": 16, "minRain": 0.05, "maxRain": 0.55, "maxForest": 0.5},
        "summer": {"minTemp": -14, "maxTemp": 10, "minRain": 0.3, "maxRain": 1.0, "minForest": 0.4},
    }[kind] | {"minY": 0.99, "maxY": 99}


def spawn(code, group, kind):
    comp = [f"{D}:{code}-{{{group}}}-adult-female", f"{D}:{code}-{{{group}}}-baby-male", f"{D}:{code}-{{{group}}}-baby-female"]
    block = ["game:air", "game:tallgrass-*", "game:snowlayer-1"]
    gs = {"dist": "verynarrowgaussian", "avg": 1, "var": 3}
    clim = climate(kind)
    wg = {"TriesPerChunk": {"avg": 0.12, "var": 0}, "tryOnlySurface": True, "groupSize": gs, "insideBlockCodes": block,
          "companions": comp, **clim}
    rt = {"group": "neutral", "chance": 0.005, "maxQuantity": 3, "maxQuantityByGroup": {"code": f"{D}:{code}-*", "maxQuantity": 9},
          "MinDistanceToPlayer": 16, "tryOnlySurface": True, "maxLightLevel": 6, "lightLevelType": "onlyBlockLight",
          "groupSize": gs, "insideBlockCodes": block, "companions": comp, **clim}
    return {"worldgen": wg, "runtime": rt}


def by_type(code, group, fn):
    states = KINDS if code == "cottontail" else COATS
    return {f"*-{s}-*": fn(s) for s in states}


def adult(code):
    group = "type" if code == "cottontail" else "coat"
    e = common(base_entity("hare-adult"), code, group, "adult")
    kinds = KINDS if code == "cottontail" else ["snowshoe"]
    sizes = {k: size_of(k) for k in kinds}
    shp = "snowshoe" if code == "snowshoehare" else None
    e["weight"] = 1.0 if code == "cottontail" else 1.5
    hb = lambda k: {"x": round(0.75 * sizes[k], 2), "y": round(0.5 * sizes[k] + 0.02, 2)}
    if code == "cottontail":
        e["hitboxSizeByType"] = by_type(code, group, hb)
        e["deadHitboxSizeByType"] = by_type(code, group, lambda k: {"x": round(0.7 * sizes[k], 2), "y": round(0.3 * sizes[k], 2)})
        e["eyeHeightByType"] = by_type(code, group, lambda k: round(0.6 * sizes[k], 2))
        e.pop("hitboxSize", None)
        e.pop("eyeHeight", None)
    else:
        e["hitboxSize"] = hb("snowshoe")
        e["deadHitboxSize"] = {"x": round(0.7 * sizes["snowshoe"], 2), "y": round(0.3 * sizes["snowshoe"], 2)}
        e["eyeHeight"] = round(0.6 * sizes["snowshoe"], 2)
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.55, "trapDestroyChance": 0.01}}
    c = e["client"]
    if code == "cottontail":
        c["shapeByType"] = by_type(code, group, lambda k: {"base": f"{REF}/cottontail-{k}-adult"})
        c["textures"] = {"skin": {"base": f"{REF}/cottontail-{{type}}-adult"}}
        c["sizeByType"] = by_type(code, group, lambda k: sizes[k])
    else:
        c["shapeByType"] = {"*": {"base": f"{REF}/snowshoehare-adult"}}
        c["textures"] = {"skin": {"base": f"{REF}/snowshoehare-{{coat}}-adult"}}
        c["size"] = sizes[shp]
    hp = 2 if code == "cottontail" else 3
    find_behavior(e, "server", "health").update({"currenthealth": hp, "maxhealth": hp})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-tiny"
    meat = 1 if code == "cottontail" else 1.5
    find_behavior(e, "server", "harvestable")["drops"] = [
        {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": meat, "var": 0}},
        {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 0.4 if code == "cottontail" else 0.5, "var": 0}}]
    m = find_behavior(e, "server", "multiply")
    m["spawnEntityCodes"] = [{"code": f"{D}:{code}-{{{group}}}-baby-male"}, {"code": f"{D}:{code}-{{{group}}}-baby-female"}]
    m["requiresNearbyEntityCode"] = f"{D}:{code}-{{{group}}}-adult-male"
    m["spawnQuantityMin"], m["spawnQuantityMax"] = (2, 5) if code == "cottontail" else (1, 4)
    m["growthCapEntityCodes"] = [f"{D}:{code}-{{{group}}}-{k}" for k in ("adult-male", "adult-female", "baby-male", "baby-female")]
    m["growthCapQuantity"] = 10
    if code == "cottontail":
        rows = {f"*-{k}-adult-male": spawn(code, group, k) for k in KINDS}
    else:
        # the winter coat does not spawn by itself: vanilla has no season in spawn conditions (see the module docstring)
        rows = {"*-summer-adult-male": spawn(code, group, "summer")}
    e["server"]["spawnconditionsByType"] = {**rows, "*": None}
    return e


def baby(code):
    group = "type" if code == "cottontail" else "coat"
    e = common(base_entity("hare-baby"), code, group, "baby")
    kinds = KINDS if code == "cottontail" else ["snowshoe"]
    sizes = {k: size_of(k) for k in kinds}
    e["weight"] = 0.15 if code == "cottontail" else 0.25
    hb = lambda k: {"x": round(0.4 * sizes[k] + 0.02, 2), "y": round(0.3 * sizes[k] + 0.02, 2)}
    c = e["client"]
    c.pop("shape", None)
    c.pop("texture", None)
    if code == "cottontail":
        e["hitboxSizeByType"] = by_type(code, group, hb)
        e["eyeHeightByType"] = by_type(code, group, lambda k: round(0.4 * sizes[k], 2))
        e.pop("hitboxSize", None)
        e.pop("eyeHeight", None)
        c["shapeByType"] = by_type(code, group, lambda k: {"base": f"{REF}/cottontail-{k}-baby"})
        c["textures"] = {"skin": {"base": f"{REF}/cottontail-{{type}}-baby"}}
        c["sizeByType"] = by_type(code, group, lambda k: sizes[k])
    else:
        e["hitboxSize"] = hb("snowshoe")
        e["eyeHeight"] = round(0.4 * sizes["snowshoe"], 2)
        c["shape"] = {"base": f"{REF}/snowshoehare-baby"}
        c["textures"] = {"skin": {"base": f"{REF}/snowshoehare-{{coat}}-baby"}}
        c["size"] = sizes["snowshoe"]
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.6, "trapDestroyChance": 0.0}}
    find_behavior(e, "server", "health").update({"currenthealth": 1, "maxhealth": 1})
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-tiny"
    find_behavior(e, "server", "harvestable")["drops"] = [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 0.3, "var": 0.2}}]
    find_behavior(e, "server", "grow").update({"adultEntityCodes": [f"{D}:{code}-{{{group}}}-adult-{{gender}}"]})
    e["server"].pop("spawnconditionsByType", None)
    e["server"].pop("spawnconditions", None)
    return e


def items():
    for code, states in (("cottontail", KINDS), ("snowshoehare", COATS)):
        codes, shape_by, tex_by = [], {}, {}
        for st in states:
            for age in ("adult", "baby"):
                for g in ("male", "female"):
                    c = f"{code}-{st}-{age}-{g}"
                    codes.append(c)
                    shp = f"cottontail-{st}" if code == "cottontail" else "snowshoehare"
                    shape_by[f"creature-{c}"] = {"base": f"{REF}/{shp}-{age}"}
                    tex_by[f"creature-{c}"] = f"{REF}/{tex_name(st, age)}"
        gui = {f"creature-{code}-*": {"rotate": True, "translation": {"x": 1, "y": 0, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                      "origin": {"x": 0.5, "y": 0.2, "z": 0.5}, "scale": 3.4 if code == "cottontail" else 2.8}}
        hand = {f"creature-{code}-*": {"translation": {"x": -1.3, "y": -0.8, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156},
                                       "scale": 1.4 if code == "cottontail" else 1.1}}
        write_creature_item(code, codes, shape_by, tex_by, gui, hand)


def prey_patch():
    """Vanilla's predators name hares as prey by wildcard ("hare-*", matched on the code's path without a domain, as the equids'
    patch): add ours beside it in every such list (make_equid.prey_patch's pattern)."""
    import vsjson
    out = []
    for fname in ("fox-adult", "fox-baby", "wolf-adult", "bear-adult"):
        data = vsjson.load(str(VANILLA / "entities" / "animal" / "mammal" / (fname + ".json")))

        def scan(o, path):
            if isinstance(o, list):
                if "hare-*" in o and all(isinstance(x, str) for x in o):
                    for add in ("cottontail-*", "snowshoehare-*"):
                        out.append({"file": f"game:entities/animal/mammal/{fname}.json", "op": "add", "path": path + "/-", "value": add, "side": "Server"})
                for i, x in enumerate(o):
                    scan(x, f"{path}/{i}")
            elif isinstance(o, dict):
                for k, v in o.items():
                    scan(v, f"{path}/{k}")
        scan(data, "")
    return out


def lang():
    k = {}
    for code, states in (("cottontail", KINDS), ("snowshoehare", COATS)):
        for st in states:
            nm = NAMES[st] if code == "cottontail" else f"Snowshoe hare ({st} coat)"
            young = (nm + " kit") if code == "cottontail" else f"Snowshoe hare leveret ({st} coat)"
            for age, an in (("adult", nm), ("baby", young)):
                for g in ("male", "female"):
                    c = f"{code}-{st}-{age}-{g}"
                    if code == "cottontail":
                        k[f"item-creature-{c}"] = f"{an} ({g})"
                        k[f"item-dead-creature-{c}"] = f"Dead {an[0].lower() + an[1:]} ({g})"
                    else:
                        base = "Snowshoe hare" if age == "adult" else "Snowshoe hare leveret"
                        k[f"item-creature-{c}"] = f"{base} ({g}, {st} coat)"
                        k[f"item-dead-creature-{c}"] = f"Dead {base[0].lower() + base[1:]} ({g}, {st} coat)"
                    k[f"deathmsg-{c.replace('-', '')}-1"] = "Player {0} was kicked by a " + ("rabbit." if code == "cottontail" else "hare.")
        k[f"itemdesc-creature-{code}-*"] = ("A small brown rabbit with a white tail, at the edge of every thicket. Runs in zigzags for cover." if code == "cottontail" else
                                                 "A hare of the mountain forest with great furry feet. Brown in summer, white in winter where the snow is deep.")
        gname, gl = ("Cottontail", "cottontail") if code == "cottontail" else ("Snowshoe hare", "snowshoe hare")
        young = "kit" if code == "cottontail" else "leveret"
        for key, val in ((f"creaturegroup-{code}", gname), (f"creaturegroup-{code}-adult", "Adult " + gl),
                         (f"creaturegroup-{code}-baby", f"{gname} {young}")):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{code}-*"] = "a " + gl
    update_lang(k, part="lagomorphs")


def keep_realm(e, path):
    """The realms Biomes reads (attributes.biorealm, written into the entity files from tools/assets/biorealms.json after this script):
    kept as they are, first in attributes, so rebuilding the art leaves the entity files unchanged."""
    import json
    if path.exists():
        realm = json.loads(path.read_text(encoding="utf-8")).get("attributes", {}).get("biorealm")
        if realm is not None:
            e["attributes"] = {"biorealm": realm, **{k: v for k, v in e["attributes"].items() if k != "biorealm"}}
    return e


if __name__ == "__main__":
    build_assets()
    for code in ("cottontail", "snowshoehare"):
        for age, fn in (("adult", adult), ("baby", baby)):
            path = WC / "entities/animal" / f"{code}-{age}.json"
            dump(keep_realm(fn(code), path), path)
    items()
    dump(prey_patch(), WC / "patches" / "lagomorph-prey.json")
    lang()
    print("sizes:", {k: size_of(k) for k in LENGTH})
    print("lagomorphs done; run tools/assets/merge_lang.py")
