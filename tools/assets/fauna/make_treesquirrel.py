"""Makes the Douglas squirrel (Tamiasciurus douglasii) for the Real World Asset Pack (fauna round 2, 2026-12-21,
docs/reviews/graphics/treesquirrel-f2.md): adult male and female, and young.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_treesquirrel.py [--art-to DIR]      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/rodent/douglassquirrel-{adult,baby}.json
    textures/entity/animal/rodent/douglassquirrel-{adult-male,adult-female,baby}.png
    entities/animal/douglassquirrel-{adult,baby}.json
    itemtypes/creature/creature-douglassquirrel.json     the creative spawner items
    lang/parts/treesquirrel.json

Shape and animations: make_treesquirrel_shape.py (one table of sizes per animal); skins: make_treesquirrel_paint.py (one table of coat
colours); rig toolkit: make_treesquirrel_lib.py. Another tree squirrel is a row in SPECIES, a size table and a coat. The entity starts
from the ground squirrel's (entities/animal/groundsquirrel-*.json, read and never written).

Texel grid: vanilla's own convention, 2 PNG pixels a shape unit; 32 / size texels per block: 114 for the adult (cap 160), 152 the young.
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import make_treesquirrel_paint as PA  # noqa: E402
import make_treesquirrel_shape as SH  # noqa: E402
from make_treesquirrel_lib import dump  # noqa: E402
from foes import foes as foes_of  # noqa: E402

D = "realworldassets"
WC = HERE.parents[2] / "realworldassets" / "assets" / D
SHP = WC / "shapes" / "entity" / "animal" / "rodent"
TEX = WC / "textures" / "entity" / "animal" / "rodent"
REF = f"{D}:entity/animal/rodent/"
AGES, SEXES = ("adult", "baby"), ("male", "female")

SPECIES = {
    "douglassquirrel": dict(
        name="Douglas squirrel", young="young Douglas squirrel", coat="douglas", adult=SH.DOUGLAS, baby=SH.KIT,
        # client size: the adult 18 cm from nose to rump as it sits, 22 cm to the top of its tail (real: body 16-20 cm, tail 10-16 cm)
        size=dict(adult=0.28, baby=0.21), hitbox=dict(adult=(0.24, 0.2), baby=(0.18, 0.14)), eye=dict(adult=0.13, baby=0.09),
        weight=dict(adult=0.22, baby=0.07), hp=dict(adult=2, baby=1),
        # drops by our precedents: pika 0.16 kg gives 0.5 meat and no hide, ground squirrel 0.55 kg gives 0.8 meat and 0.25 hide
        meat=dict(adult=(0.5, 0.3), baby=(0.15, 0.1)), hide=dict(adult=0.1, baby=0),
        climate=dict(minTemp=-4, maxTemp=16, minRain=0.35, maxRain=1, minForest=0.35, maxForest=1),
        desc="The chickaree: a small, loud squirrel of the conifer forest. It scolds everything that walks by, cuts green cones by the "
             "hundred and piles them up for the winter."),
}
FOES = ["player", "wolf-*", "fox-*", "hyena-*", "bear-*", "coyote-*", "cougar-*", "lynx-*", "bobcat-*", "felinae-*", "caninae-*", "marten-*", "fisher-*"]


def skin_name(sp, age, sex):
    return f"{sp}-baby" if age == "baby" else f"{sp}-adult-{sex}"


def build_art():
    for sp, c in SPECIES.items():
        for age in AGES:
            m = SH.squirrel(c[age])
            m.pack()
            size = c[age]["hips"]["size"]
            dump(m.shape(SH.anims(m, c[age], age == "baby"), REF + skin_name(sp, age, "male"), attach={"Hips": {"Center": tuple(v / 2 for v in size)}}),
                 SHP / f"{sp}-{age}.json")
            for i, sex in enumerate(SEXES if age == "adult" else ("male",)):
                coat = f"{c['coat']}-{sex if age == 'adult' else 'baby'}"
                img = m.paint(PA.paint(PA.Brush(coat, seed=i, eye=0 if age == "adult" else -1)))
                p = TEX / f"{skin_name(sp, age, sex)}.png"
                p.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(img.astype(np.uint8), "RGBA").save(p)


# ------------------------------------------------------------------------------------------------ entities

def client_anims():
    a = lambda code, speed=1.0, **kw: {"code": code, "animation": code, "animationSpeed": speed, "blendMode": "Average", **kw}
    slow = dict(easeInSpeed=4, easeOutSpeed=4, supressDefaultAnimation=True)
    quick = dict(easeInSpeed=9, easeOutSpeed=7, supressDefaultAnimation=True)
    return [{"code": "hurt", "animation": "hurt", "animationSpeed": 2.2, "weight": 10, "blendMode": "AddAverage"},
            {"code": "die", "animation": "death", "animationSpeed": 1.25, "weight": 10, "blendMode": "Average", "triggeredBy": {"onControls": ["dead"]}},
            {"code": "idle", "animation": "idle", "blendMode": "AddAverage", "easeOutSpeed": 4, "triggeredBy": {"defaultAnim": True}},
            a("walk", 1.8, **quick), a("run", 2.2, **quick), a("sleep", 0.5, **slow), a("eat", 1.4, **slow), a("alert", 1.2, **{**slow, "easeInSpeed": 8}),
            a("sniff", 1.3, **slow), a("dig", 1.8, **slow)]


def tasks(sp, age, old):
    adult = age == "adult"
    foes = foes_of(sp, age, FOES)
    keep = {t["code"]: copy.deepcopy(t) for t in old if t["code"] in ("getoutofwater", "seekfoodandeat", "wander", "lookaround")}
    night = copy.deepcopy(next(t for t in old if t.get("animation") == "Sleep"))
    night.update(animation="sleep", stopOnNearbyEntityCodes=foes)
    keep["getoutofwater"].update(movespeed=0.02, animation="run", animationSpeed=1.8)
    # it finds food on the ground, then sits up and eats it
    keep["seekfoodandeat"].update(movespeed=0.016, animation="walk", animationSpeed=1.9, eatAnimation="eat", eatTime=3)
    keep["wander"].update(movespeed=0.016, animation="walk", animationSpeed=1.9, maxDistanceToSpawn=30)
    keep["wander"].pop("preferredLightLevel", None)                        # a forest animal: the ground squirrel's 20 sent it to clearings
    idle = lambda anim, prio, dur, cool, **kw: {"code": "idle", "priority": prio, "priorityForCancel": 1.35, "minduration": dur[0], "maxduration": dur[1],
                                                "mincooldown": cool[0], "maxcooldown": cool[1], "animation": anim, **kw}
    t = [{"code": "fleeentity", "entityCodes": foes, "priority": 2, "movespeed": 0.06 if adult else 0.045, "seekingRange": 14, "fleeingDistance": 24,
          "instafleeOnDamageChance": 1, "animation": "run", "animationSpeed": 2.4}]
    if not adult:
        t.append({"code": "stayclosetoentity", "priority": 1.42, "entityCode": f"{sp}-adult-female", "movespeed": 0.03, "animationSpeed": 2,
                  "maxDistance": 3, "searchRange": 20, "animation": "run"})
    t += [keep["getoutofwater"], night,
          idle("alert", 1.3, (2500, 7000), (8000, 30000), sound="game:creature/hare-idle", soundRange=24, stopOnNearbyEntityCodes=["player"], stopRange=4, id="alert"),
          keep["seekfoodandeat"],
          idle("sniff", 1.2, (2500, 2500), (6000, 20000), id="sniff"),
          idle("dig", 1.1, (2500, 4000), (15000, 50000), id="dig"),
          idle("eat", 1.15, (5000, 16000), (6000, 30000), id="eat"),
          {**idle("idle", 1.1, (1000, 4000), (2000, 20000)), "priorityForCancel": 1.2},
          keep["wander"], keep["lookaround"]]
    return t


def entity(sp, age, table=None, anims=None, ai=None):
    """The entity file; another family gives its own species table, client animations and AI tasks (kangaroo rat, flying squirrel)."""
    c = (table or SPECIES)[sp]
    e = json.loads((WC / "entities" / "animal" / f"groundsquirrel-{age}.json").read_text(encoding="utf-8"))
    e = json.loads(json.dumps(e).replace("groundsquirrel", sp))
    hx, hy = c["hitbox"][age]
    e.update(weight=c["weight"][age], hitboxSize={"x": hx, "y": hy}, deadHitboxSize={"x": hx, "y": round(hy * 0.6, 3)}, eyeHeight=c["eye"][age])
    e["sounds"]["idle"]["pitch"]["avg"] = 2.2
    cl = e["client"]
    for k in [k for k in cl if k.endswith("ByType")]:
        del cl[k]
    cl.update(animations=anims or client_anims(), size=c["size"][age], shape={"base": f"{REF}{sp}-{age}"})
    if age == "adult":
        cl.pop("textures", None)
        cl["texturesByType"] = {f"*-{s}": {"skin": {"base": REF + skin_name(sp, age, s)}} for s in SEXES}
    else:
        cl["textures"] = {"skin": {"base": REF + skin_name(sp, age, "male")}}
    for b in e["server"]["behaviors"]:
        if b["code"] == "health":
            b["currenthealth"] = b["maxhealth"] = c["hp"][age]
        elif b["code"] == "harvestable":
            avg, var = c["meat"][age]
            b["drops"] = [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": avg, "var": var}}]
            if c["hide"][age]:
                b["drops"].append({"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": c["hide"][age], "var": 0}})
        elif b["code"] == "multiply":
            b.update(pregnancyDays=12, multiplyCooldownDaysMin=30, multiplyCooldownDaysMax=60, growthCapQuantity=6)
        elif b["code"] == "taskai":
            b["aitasks"] = (ai or tasks)(sp, age, b["aitasks"])
    sc = e["server"].get("spawnconditionsByType")
    if sc:
        for part, group in (("worldgen", dict(avg=1, var=1)), ("runtime", dict(avg=1, var=1))):
            s = sc["*-adult-male"][part]
            s["groupSize"] = {"dist": "verynarrowgaussian", **group}
            s.update(c["climate"])
            s["companions"] = [f"{D}:{sp}-adult-female"]
        sc["*-adult-male"]["runtime"].update(maxQuantity=4)
        sc["*-adult-male"]["runtime"]["maxQuantityByGroup"]["maxQuantity"] = 8
    return e


def write_items(table=None):
    for sp, c in (table or SPECIES).items():
        it = json.loads((WC / "itemtypes" / "creature" / "creature-groundsquirrel.json").read_text(encoding="utf-8"))
        it = json.loads(json.dumps(it).replace("groundsquirrel", sp))
        cs = [(age, s) for age in AGES for s in SEXES]
        for k in [k for k in it if k.startswith("textures")]:
            it[k] = {f"creature-{sp}-{a}-{s}": {"skin": {"base": REF + skin_name(sp, a, s)}} for a, s in cs}
        for v in it["guiTransformByType"].values():
            v["scale"] = c.get("gui", 3.4)
        dump(it, WC / "itemtypes" / "creature" / f"creature-{sp}.json")


def lang(table=None, part="treesquirrel"):
    k = {}
    for sp, c in (table or SPECIES).items():
        for age in AGES:
            nm = c["name"] if age == "adult" else c["young"]
            cap = nm[0].upper() + nm[1:]
            for s in SEXES:
                k[f"item-creature-{sp}-{age}-{s}"] = f"{cap} ({s})"
                k[f"item-dead-creature-{sp}-{age}-{s}"] = f"Dead {nm} ({s})"
                k[f"deathmsg-{sp}{age}{s}-1"] = f"Player {{0}} was bitten by a {nm}."
        k[f"itemdesc-creature-{sp}-*"] = c["desc"]
        for key, val in ((f"creaturegroup-{sp}", c["name"]), (f"creaturegroup-{sp}-adult", c["name"]), (f"creaturegroup-{sp}-baby", c["young"][0].upper() + c["young"][1:])):
            k[key] = k["game:" + key] = val
        k[f"prefixandcreature-{sp}-*"] = f"a {c['name']}"
    (WC / "lang" / "parts" / f"{part}.json").write_text(json.dumps(k, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--art-to" in sys.argv:                            # shapes and skins into a scratch folder, while a rig run of ours is queued
        SHP = TEX = Path(sys.argv[sys.argv.index("--art-to") + 1])
        build_art()
        print("art written to", SHP)
        sys.exit(0)
    build_art()
    for sp_ in SPECIES:
        for age_ in AGES:
            dump(entity(sp_, age_), WC / "entities" / "animal" / f"{sp_}-{age_}.json")
    write_items()
    lang()
    print("tree squirrels done; run tools/assets/merge_lang.py")
