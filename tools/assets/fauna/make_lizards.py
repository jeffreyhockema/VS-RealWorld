"""Makes the desert iguana (Dipsosaurus dorsalis), southern alligator lizard (Elgaria multicarinata) and common chuckwalla
(Sauromalus ater) for the Real World Asset Pack (fauna round 2, 2026-12-21, docs/reviews/graphics/lizards-f2.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_lizards.py [--art-to DIR]      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/reptile/{desertiguana,alligatorlizard,chuckwalla}[-baby].json
    textures/entity/animal/reptile/desertiguana[-baby].png, alligatorlizard[-baby].png, chuckwalla-{male,female,baby}.png
    entities/reptile/{desertiguana,alligatorlizard,chuckwalla}-{adult,baby}.json
    itemtypes/creature/creature-lizards.json     the creative spawner items
    lang/parts/lizards.json

Rigs: make_lizards_shapes.py; skins: make_lizards_paint.py; toolkit: make_lizards_lib.py. The entities take the fence lizard's
behaviors and tasks from make_squamates.py (imported, not changed).

Texel grid: vanilla's own convention, 2 PNG pixels a shape unit, one grid for the whole animal; 32 / size texels per block:
146-160 for adults (cap 160, vanilla's butterfly) and 290-320 for hatchlings (cap 320).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from make_lizards_lib import dump  # noqa: E402
import make_lizards_paint as PA  # noqa: E402
import make_lizards_shapes as SH  # noqa: E402
import make_squamates as SQ  # noqa: E402

D = "realworldassets"
WC = HERE.parents[2] / "realworldassets" / "assets" / D
SHP = WC / "shapes" / "entity" / "animal" / "reptile"
TEX = WC / "textures" / "entity" / "animal" / "reptile"
REF = f"{D}:entity/animal/reptile/"
AGES = ("adult", "baby")

# size: adult and hatchling client size. Lengths at that size, along the curve: desert iguana 40 cm (real 35-41, body 14-15), alligator
# lizard 44 cm (30-44), chuckwalla 41 cm (36-42, body 20); hatchlings 12, 10 and 12 cm.
SPECIES = {
    "desertiguana": dict(name="Desert iguana", size=(0.205, 0.1), sexes=False, hp=1, weight=0.07, flee=(5, 0.06), wander=0.012, bob=True,
                         hitbox=(0.3, 0.12), temp=(18, 48), grow=4800,
                         desc="Pale as the sand and out in the full heat of the day, when every other lizard hides. At a sprint it rises onto its hind legs."),
    "alligatorlizard": dict(name="Southern alligator lizard", size=(0.2, 0.1), sexes=False, hp=1, weight=0.04, flee=(3, 0.035), wander=0.007,
                            bob=False, hitbox=(0.32, 0.08), temp=(9, 34), grow=4800,
                            desc="Long, low and short-legged, it winds through leaf litter like a snake. It bites hard and leaves its tail behind."),
    "chuckwalla": dict(name="Common chuckwalla", size=(0.22, 0.105), sexes=True, hp=2, weight=0.2, flee=(5, 0.04), wander=0.007, bob=True,
                       hitbox=(0.34, 0.12), temp=(16, 44), grow=7200,
                       desc="A broad, baggy lizard of desert boulders. When frightened it wedges into a crack and swells up with air."),
}


def skin_name(sp, age, sex):
    if age == "baby":
        return sp + "-baby"
    return f"{sp}-{sex}" if SPECIES[sp]["sexes"] else sp


def shape_name(sp, age):
    return sp + ("-baby" if age == "baby" else "")


def build_art():
    for sp in SPECIES:
        for age in AGES:
            m = getattr(SH, sp)(baby=age == "baby")
            m.pack()
            root = m.boxes[0]
            ps = {n: b for n, b in m.by.items()}
            assert "head" in ps
            centre = {"Center": tuple(float(v) for v in root.size / 2)}
            default = skin_name(sp, age, "male")
            dump(m.shape(SH.anims(m, sp), REF + default, attach=centre), SHP / f"{shape_name(sp, age)}.json")
            for sex in ("male", "female"):
                img = m.paint(lambda F: getattr(PA, sp)(F, sex, age == "baby"))
                p = TEX / f"{skin_name(sp, age, sex)}.png"
                p.parent.mkdir(parents=True, exist_ok=True)
                if sex == "male" or skin_name(sp, age, sex) != default:
                    Image.fromarray(img.astype(np.uint8), "RGBA").save(p)


# ------------------------------------------------------------------------------------------------ entities

def anims(bob):
    A = SQ.anim
    a = [A("hurt", speed=2, weight=10, blend="AddAverage"),
         A("die", speed=1.5, weight=10, triggeredBy={"onControls": ["dead"]}),
         A("idle", blend="AddAverage", easeOutSpeed=4, triggeredBy={"defaultAnim": True}),
         A("walk", speed=1.4, easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True),
         A("run", speed=1.8, easeInSpeed=8, easeOutSpeed=8, supressDefaultAnimation=True),
         A("bask", easeInSpeed=3, easeOutSpeed=3, supressDefaultAnimation=True)]
    if bob:
        a.append(A("pushup", speed=1.0, easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True))
    return a


def entity(sp, age):
    c = SPECIES[sp]
    adult = age == "adult"
    k = 1 if adult else 0.4
    hx, hy = c["hitbox"]
    e = SQ.base_entity(sp, ["animal", "huntable", age, "habitat-land"], [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}],
                       {"x": round(hx * k, 3), "y": round(hy * k, 3)}, {"x": round(hx * k, 3), "y": round(hy * k * 0.7, 3)},
                       round(hy * k * 0.7, 3), round(c["weight"] * (1 if adult else 0.06), 4))
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.3, "trapDestroyChance": 0.0}}
    if adult and c["sexes"]:
        tex = {f"*-{g}": {"skin": {"base": REF + skin_name(sp, age, g)}} for g in ("male", "female")}
    else:
        tex = {"*": {"skin": {"base": REF + skin_name(sp, age, "male")}}}
    e["client"] = SQ.client({"*": {"base": REF + shape_name(sp, age)}}, tex, {"*": c["size"][0 if adult else 1]}, anims(c["bob"]), harvest=False)
    tasks = SQ.lizard_tasks(c["flee"][0], c["flee"][1] * (1 if adult else 0.7), c["wander"] * (1 if adult else 0.6), c["bob"] and adult)
    for t in tasks:
        if t.get("animation") == "run":
            t["animationSpeed"] = 1.8
        if t["code"] == "wander":
            t["temperatureRange"] = [c["temp"][0] - 3, 50]
    grow = [] if adult else [{"code": "grow", "hoursToGrow": c["grow"], "adultEntityCodes": [f"{D}:{sp}-adult-{{gender}}"]}]
    e["server"] = SQ.server(c["hp"] if adult else 0.5, tasks, extra=grow)
    if adult:
        e["server"]["spawnconditionsByType"] = {"*": SQ.spawn(0.04, 0.0008, 3, (1, 0), sp, min_t=c["temp"][0], max_t=c["temp"][1])}
    return e


def codes():
    return [(sp, age, g) for sp in SPECIES for age in AGES for g in ("male", "female")]


def write_items():
    cs = codes()
    code = lambda sp, age, g: f"creature-{sp}-{age}-{g}"
    gui = lambda scale: {"rotate": True, "translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 20, "y": -45, "z": 180},
                         "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": scale}
    item = {"code": "creature", "class": "ItemCreature", "maxstacksize": 64,
            "variantgroups": [{"code": "type", "states": [f"{sp}-{age}-{g}" for sp, age, g in cs]}],
            "shapeByType": {code(*c): {"base": REF + shape_name(c[0], c[1])} for c in cs},
            "texturesByType": {code(*c): {"skin": {"base": REF + skin_name(*c)}} for c in cs},
            "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
            "materialDensity": 600, "heldTpIdleAnimation": "holdbothhands",
            "guiTransformByType": {"creature-*-baby-*": gui(1.25), "creature-*": gui(0.8)},
            "tpHandTransformByType": {"creature-*": {"translation": {"x": -1.0, "y": -0.7, "z": -0.6}, "rotation": {"x": -180, "y": 0, "z": -156}, "scale": 0.4}}}
    dump(item, WC / "itemtypes" / "creature" / "creature-lizards.json")


def lang():
    k = {}
    for sp, age, g in codes():
        nm = SPECIES[sp]["name"] + (" hatchling" if age == "baby" else "")
        k[f"item-creature-{sp}-{age}-{g}"] = f"{nm} ({g})"
        k[f"item-dead-creature-{sp}-{age}-{g}"] = f"Dead {nm[0].lower() + nm[1:]} ({g})"
        k[f"deathmsg-{sp}{age}{g}-1"] = f"Player {{0}} was bitten by {'an' if nm[0] in 'AEIOU' else 'a'} {nm.lower()}."
    for sp, c in SPECIES.items():
        k[f"itemdesc-creature-{sp}-*"] = c["desc"]
        for key, val in ((f"creaturegroup-{sp}", c["name"]), (f"creaturegroup-{sp}-adult", c["name"]), (f"creaturegroup-{sp}-baby", c["name"] + " hatchling")):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{sp}-*"] = "a " + c["name"].lower()
    p = WC / "lang" / "parts" / "lizards.json"
    p.write_text(json.dumps(k, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--art-to" in sys.argv:                            # shapes and skins into a scratch folder, while a rig run of ours is queued
        out = Path(sys.argv[sys.argv.index("--art-to") + 1])
        SHP, TEX = out / "shapes", out / "textures"
        build_art()
        print("art written to", out)
        sys.exit(0)
    build_art()
    for sp in SPECIES:
        for age in AGES:
            dump(entity(sp, age), WC / "entities" / "reptile" / f"{sp}-{age}.json")
    write_items()
    lang()
    print("lizards done; run tools/assets/merge_lang.py")
