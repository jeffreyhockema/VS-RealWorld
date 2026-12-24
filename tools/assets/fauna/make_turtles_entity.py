"""Turtle entities, creature items and names (shapes and skins: make_turtles.py; review: docs/reviews/graphics/turtles-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_turtles_entity.py      (then tools/assets/merge_lang.py)

Writes (Real World Asset Pack, asset domain realworldassets):
    entities/reptile/deserttortoise-{adult,baby}.json   code deserttortoise-{age}-{gender}
    entities/reptile/pondturtle-{adult,baby}.json       code pondturtle-{age}-{gender}
    itemtypes/creature/creature-turtles.json            the 8 creative spawner items in their own file
    lang/parts/turtles.json                             names

Behaviour (vanilla behaviours and AI tasks, plus the Asset Pack's two shore tasks from realworldassets/src/PinnipedTasks.cs, which
work for any animal and any water):
  desert tortoise  slow walk; withdraws into its shell when a player or predator comes within 4 blocks or it is hit (a fleeentity at
                   a crawl with the "hide" animation: it stays put, shut, and turns its back); asleep in its burrow at night (the
                   sleep pose, partly withdrawn); grazes (seekfoodandeat, vegetables, plus an idle "eat"); gets out of water.
  pond turtle      afloat it swims (wander whenSwimming); with nobody about it hauls out on the nearest shore (pinnipedhaulout) and
                   basks for minutes (idle "bask" in the day); approached ashore it scrambles into the water (pinnipedtosea; without
                   water in reach a plain fleeentity); afloat it swims off fast; within 2 blocks ashore it withdraws instead.
  Neither breeds (spawned like the pinnipeds); hatchlings grow into adults.
Sizes are real (carapace length): the entity's client size scales the shape (make_turtles.py's shell length in voxels) to it.
Spawn: the files carry placeholder climates; the real elevations, climate and the range boxes are the coordinator's Wildlife rows
(proposed in turtles-r1.md).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402
import make_turtles as mt  # noqa: E402

D = CONTENT_DOMAIN
SPECIES = ("deserttortoise", "pondturtle")
NAMES = {"deserttortoise": ("Mojave desert tortoise", "Desert tortoise hatchling"),
         "pondturtle": ("Western pond turtle", "Western pond turtle hatchling")}
# real carapace length (m) by form
REAL = {("deserttortoise", "adult", "male"): 0.32, ("deserttortoise", "adult", "female"): 0.27, ("deserttortoise", "baby", "*"): 0.048,
        ("pondturtle", "adult", "male"): 0.17, ("pondturtle", "adult", "female"): 0.16, ("pondturtle", "baby", "*"): 0.028}
WEIGHT = {("deserttortoise", "adult"): 4.0, ("deserttortoise", "baby"): 0.03, ("pondturtle", "adult"): 0.7, ("pondturtle", "baby"): 0.005}
HEALTH = {("deserttortoise", "adult"): 6, ("deserttortoise", "baby"): 1, ("pondturtle", "adult"): 3, ("pondturtle", "baby"): 0.5}
# hitbox (x = width and length, y = height), a little over the real animal so the small ones can be picked
HITBOX = {("deserttortoise", "adult"): (0.36, 0.18), ("deserttortoise", "baby"): (0.12, 0.07),
          ("pondturtle", "adult"): (0.22, 0.09), ("pondturtle", "baby"): (0.1, 0.05)}
PREDATORS = ["player", "wolf-*", "fox-*", "hyena-*", "bear-*", "coyote-*", "cougar-*", "raccoon-*"]


def shell_len(kind):
    E, _ = mt.rig(kind)
    k = mt.SCALE.get(kind, 1.0)   # hatchlings: the shape is the rig scaled to their coarser grid
    return mt.shell_length([mt.scaled(e, k) for e in E] if k != 1.0 else E)


def size_of(sp, age, g):
    """Since the fauna rework of 2026-12-21: make_turtles_f3.py's shells (shell_len above is the round-1 rig's)."""
    import make_turtles_f3
    return make_turtles_f3.size_of(sp, age, g)


def anim(code, **kw):
    d = {"code": code, "animation": code}
    d.update(kw)
    return d


def client(sp, age):
    sizes = {f"*-{g}": size_of(sp, age, g) for g in ("male", "female")}
    return {
        "renderer": "Shape",
        "shape": {"base": f"{D}:entity/animal/reptile/{sp}-{age}"},
        "textures": {"skin": {"base": f"{D}:entity/animal/reptile/{sp}-{age}"}},
        "sizeByType": sizes,
        "behaviors": [{"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251},
                      {"code": "floatupwhenstuck", "onlyWhenDead": True}, {"code": "interpolateposition"}, {"code": "harvestable"},
                      {"code": "despawn", "minPlayerDistance": 8, "belowLightLevel": 6, "minSeconds": 300}],
        "animations": [
            anim("hurt", animationSpeed=1.6, weight=10, blendMode="AddAverage"),
            anim("die", animationSpeed=1.0, weight=10, blendMode="Average", triggeredBy={"onControls": ["dead"]}),
            anim("idle", blendMode="AddAverage", easeOutSpeed=4, triggeredBy={"defaultAnim": True}),
            anim("walk", blendMode="Average", easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True),
            anim("run", blendMode="Average", easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True),
            anim("swim", blendMode="Average", easeInSpeed=4, easeOutSpeed=4, supressDefaultAnimation=True),
            anim("swimfast", blendMode="Average", easeInSpeed=4, easeOutSpeed=4, supressDefaultAnimation=True),
            anim("hide", blendMode="Average", easeInSpeed=8, easeOutSpeed=1.5, weight=2, supressDefaultAnimation=True),
            anim("sleep", blendMode="Average", easeInSpeed=2, easeOutSpeed=2, supressDefaultAnimation=True),
            anim("eat", blendMode="Average", easeInSpeed=4, easeOutSpeed=4),
            anim("bask", blendMode="Average", easeInSpeed=2, easeOutSpeed=3, supressDefaultAnimation=True),
        ],
    }


def tortoise_tasks(age):
    baby = age == "baby"
    walk = 0.0016 if baby else 0.0022
    return [
        # threatened: withdraw and hold still (a crawl so slow it stays put), turning the shell to the threat; also on any hit
        {"code": "fleeentity", "id": "withdraw", "entityCodes": PREDATORS, "priority": 2.0, "movespeed": 0.0004, "seekingRange": 4,
         "fleeingDistance": 12, "fleeDurationMs": 14000, "instafleeOnDamageChance": 1, "animation": "hide", "animationSpeed": 1.0},
        {"code": "getoutofwater", "priority": 1.5, "movespeed": 0.004, "animation": "swim", "animationSpeed": 0.8},
        # nights in the burrow (and the midsummer midday heat): the sleep pose, partly withdrawn
        {"code": "idle", "priority": 1.4, "priorityForCancel": 1.4, "minduration": 200000, "maxduration": 600000, "mincooldown": 10000,
         "maxcooldown": 40000, "animation": "sleep", "animationSpeed": 0.5,
         "duringDayTimeFrames": [{"fromHour": 20, "toHour": 24}, {"fromHour": 0, "toHour": 7}], "stopOnHurt": True},
        {"code": "seekfoodandeat", "movespeed": walk, "priority": 1.25, "eatTime": 4, "eatLooseItems": True, "animation": "walk",
         "animationSpeed": 0.7, "eatAnimation": "eat", "mincooldownHours": 2, "maxcooldownHours": 6},
        # grazing on low plants as it goes
        {"code": "idle", "priority": 1.2, "priorityForCancel": 1.35, "minduration": 4000, "maxduration": 9000, "mincooldown": 15000,
         "maxcooldown": 60000, "animation": "eat", "animationSpeed": 0.8},
        {"code": "idle", "priority": 1.1, "priorityForCancel": 1.35, "minduration": 3000, "maxduration": 12000, "mincooldown": 4000,
         "maxcooldown": 30000, "animation": "idle"},
        {"code": "wander", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": walk, "animation": "walk", "animationSpeed": 0.7,
         "wanderRangeMin": 3, "wanderRangeMax": 10, "preferredLightLevel": 18},
        {"code": "lookaround", "priority": 0.5},
    ]


def pond_tasks(age):
    baby = age == "baby"
    walk, run, swim = (0.0022, 0.01, 0.0045) if baby else (0.003, 0.013, 0.006)
    return [
        # cornered ashore (within 2 blocks): shut in the shell
        {"code": "fleeentity", "id": "withdraw", "entityCodes": PREDATORS, "priority": 2.0, "movespeed": 0.0004, "seekingRange": 2,
         "fleeingDistance": 8, "fleeDurationMs": 8000, "animation": "hide", "animationSpeed": 1.0, "whenSwimming": False},
        # afloat: swim off fast
        {"code": "fleeentity", "id": "fleeswim", "entityCodes": PREDATORS, "priority": 1.95, "movespeed": swim * 1.8, "seekingRange": 10,
         "fleeingDistance": 16, "fleeDurationMs": 8000, "instafleeOnDamageChance": 1, "animation": "swimfast", "animationSpeed": 1.2,
         "whenSwimming": True},
        # ashore: scramble to the nearest water and slide in (the Asset Pack's shore task: any liquid within waterRange)
        {"code": "pinnipedtosea", "id": "towater", "priority": 1.92, "seekingRange": 10, "waterRange": 20, "maxDistanceFromWater": 10,
         "movespeed": run, "strayMovespeed": walk * 1.5, "mincooldown": 1000, "maxcooldown": 3000, "animation": "run", "animationSpeed": 1.6},
        # no water in reach: run straight away
        {"code": "fleeentity", "id": "fleeland", "entityCodes": PREDATORS, "priority": 1.9, "movespeed": run, "seekingRange": 8,
         "fleeingDistance": 14, "fleeDurationMs": 6000, "instafleeOnDamageChance": 1, "animation": "run", "animationSpeed": 1.6,
         "whenSwimming": False},
        # afloat with nobody about: swim to the nearest bank, log or rock and haul out to bask
        {"code": "pinnipedhaulout", "id": "haulout", "priority": 1.5, "priorityForCancel": 1.5, "shoreRange": 12, "quietRange": 16,
         "executionChance": 0.04, "mincooldown": 20000, "maxcooldown": 90000, "movespeed": swim, "animation": "swim", "animationSpeed": 1.0},
        {"code": "idle", "priority": 1.35, "priorityForCancel": 1.4, "minduration": 200000, "maxduration": 500000, "mincooldown": 10000,
         "maxcooldown": 40000, "animation": "sleep", "animationSpeed": 0.5,
         "duringDayTimeFrames": [{"fromHour": 21, "toHour": 24}, {"fromHour": 0, "toHour": 6}], "stopOnHurt": True},
        # basking ashore through the day, long spells
        {"code": "idle", "priority": 1.3, "priorityForCancel": 1.35, "minduration": 60000, "maxduration": 300000, "mincooldown": 20000,
         "maxcooldown": 90000, "animation": "bask", "animationSpeed": 0.6, "whenSwimming": False,
         "duringDayTimeFrames": [{"fromHour": 8, "toHour": 18}], "stopOnNearbyEntityCodes": ["player"], "stopRange": 10, "stopOnHurt": True},
        {"code": "idle", "priority": 1.1, "priorityForCancel": 1.35, "minduration": 3000, "maxduration": 10000, "mincooldown": 5000,
         "maxcooldown": 30000, "animation": "idle", "whenSwimming": False},
        {"code": "wander", "id": "wanderswim", "priority": 1.0, "priorityForCancel": 1.35, "whenSwimming": True, "movespeed": swim,
         "animation": "swim", "animationSpeed": 0.9, "maxDistanceToSpawn": 20, "wanderRangeMin": 3, "wanderRangeMax": 10},
        {"code": "wander", "id": "wanderland", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": walk, "animation": "walk",
         "animationSpeed": 0.9, "executionChance": 0.03, "maxDistanceToSpawn": 12, "wanderRangeMin": 2, "wanderRangeMax": 5},
        {"code": "lookaround", "priority": 0.5},
    ]


def spawn(sp):
    """Placeholder climate (Wildlife rows set the real ones); solitary. Tortoises on open desert ground, pond turtles in the surface
    block of still and river water (they haul out from there)."""
    if sp == "deserttortoise":
        inside = ["game:air", "game:tallgrass-*"]
        clim = {"minTemp": 14, "maxTemp": 30, "minRain": 0.0, "maxRain": 0.3, "maxForest": 0.15, "minY": 0.98, "maxY": 1.5}
        tries, chance = 0.012, 0.00015
    else:
        inside = ["game:water-still-7", "realworld:riverwater-*"]
        clim = {"minTemp": 6, "maxTemp": 24, "minRain": 0.2, "maxRain": 1.0, "maxForest": 1.0, "minY": 0.98, "maxY": 1.3}
        tries, chance = 0.03, 0.0004
    grp = {"dist": "verynarrowgaussian", "avg": 1, "var": 0} if sp == "deserttortoise" else {"dist": "verynarrowgaussian", "avg": 2, "var": 1}
    wg = {"TriesPerChunk": {"avg": tries, "var": 0}, "tryOnlySurface": True, "groupSize": grp, "insideBlockCodes": inside, **clim}
    rt = {"group": "passive", "chance": chance, "maxQuantity": 3, "maxQuantityByGroup": {"code": f"{D}:{sp}-*", "maxQuantity": 6},
          "MinDistanceToPlayer": 24, "tryOnlySurface": True, "groupSize": grp, "insideBlockCodes": inside, **clim}
    return {"worldgen": wg, "runtime": rt}


def entity(sp, age):
    key = (sp, age)
    hx, hy = HITBOX[key]
    hp = HEALTH[key]
    baby = age == "baby"
    pond = sp == "pondturtle"
    drops = []
    if not baby:   # vanilla items only: a little meat and small bones (the shell is not an item in vanilla)
        drops = [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 0.4 if pond else 1.0, "var": 0.2}},
                 {"type": "item", "code": "game:bone-tiny", "quantity": {"avg": 1 if pond else 2, "var": 0}}]
    server_b = [
        {"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251},
        {"code": "despawn", "minPlayerDistance": 8, "belowLightLevel": 6, "minSeconds": 300},
        {"code": "health", "currenthealth": hp, "maxhealth": hp},
        {"code": "deaddecay", "hoursToDecay": 96, "decayedBlock": "game:carcass-tiny"},
        {"code": "floatupwhenstuck", "onlyWhenDead": True},
        {"code": "harvestable", "drops": drops},
    ]
    if baby:
        server_b.append({"code": "grow", "hoursToGrow": 1440 if not pond else 960, "adultEntityCodes": [f"{D}:{sp}-adult-{{gender}}"]})
    server_b += [
        {"code": "emotionstates", "states": [{"code": "fleeondamage", "duration": 12, "chance": 1, "slot": 0, "priority": 1, "accumType": "max"}]},
        {"code": "taskai", "aiCreatureType": "LandCreature", "aitasks": pond_tasks(age) if pond else tortoise_tasks(age)},
        {"code": "entitystatetags"},
    ]
    e = {
        "code": sp,
        "class": "EntityAgent",
        "tags": ["animal", "huntable", age, "habitat-land"] + (["habitat-water"] if pond else []),
        "weight": WEIGHT[key],
        "variantgroups": [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}],
        "hitboxSize": {"x": hx, "y": hy},
        "deadHitboxSize": {"x": hx, "y": round(hy * 0.8, 3)},
        "eyeHeight": round(hy * 0.6, 3),
        "swimmingEyeHeight": round(hy * 0.5, 3),
        "knockbackResistance": 0.6 if not pond else 0.2,
        "attributes": {
            "handbook": {"groupcode": f"creaturegroup-{sp}"},
            "trappable": {"small": {"trapChance": 0.5 if not baby else 0.7, "trapDestroyChance": 0.0}},
            "creatureDiet": {"foodCategories": ["Vegetable", "Fruit"] if not pond else ["Protein", "Vegetable"],
                             "weightedFoodTags": [{"weight": 1, "code": "tastyvegetable"}, {"weight": 0.5, "code": "nibbleCrop"}]},
        },
        "drops": [],
        "client": client(sp, age),
        "server": {"attributes": {"pathfinder": {"minTurnAnglePerSec": 60, "maxTurnAnglePerSec": 160}}, "behaviors": server_b},
        "sounds": {
            # a short hiss (air pushed out as the head comes in) for hurt and death, vanilla's sizzle, low and quiet; no idle call
            "hurt": {"path": "game:effect/extinguish*", "pitch": {"avg": 0.75 if not pond else 1.0, "var": 0.1}, "range": 10},
            "death": {"path": "game:effect/extinguish*", "pitch": {"avg": 0.6 if not pond else 0.85, "var": 0.05}, "range": 12},
        },
        "idleSoundChance": 0,
    }
    if not baby:
        e["server"]["spawnconditionsByType"] = {"*-adult-*": spawn(sp)}
    return e


# fauna rework 3 (reptiles-f3.md): the item transforms scaled by new client size / old client size, so the creative items keep their
# size in the gui, hand and on the ground (the r1 sizes: tortoise 0.4303, its hatchling 0.128, pond turtle 0.272, its hatchling 0.112)
ITEM_SHRINK = {("deserttortoise", "adult"): 0.256 / 0.4303, ("deserttortoise", "baby"): 0.1024 / 0.128,
               ("pondturtle", "adult"): 0.2176 / 0.272}


def creature_item():
    states, shapes, texs, gui, tp, ground = [], {}, {}, {}, {}, {}
    for sp in SPECIES:
        for age in ("adult", "baby"):
            for g in ("male", "female"):
                code = f"{sp}-{age}-{g}"
                states.append(code)
                shapes[f"creature-{code}"] = {"base": f"{D}:entity/animal/reptile/{sp}-{age}"}
                texs[f"creature-{code}"] = {"skin": {"base": f"{D}:entity/animal/reptile/{sp}-{age}"}}
    for sp in SPECIES:
        for age, sc in (("baby", 2.6), ("adult", 2.3)):   # the shapes are built about one block long: a little under the gui box
            r = ITEM_SHRINK.get((sp, age), 1.0)   # fauna rework 3: the rebuilt shapes are bigger in voxels
            sc = round(sc * r, 2)
            k = f"creature-{sp}-{age}-*"
            gui[k] = {"rotate": True, "translation": {"x": 0, "y": 2, "z": 0}, "rotation": {"x": -12, "y": -40, "z": -180},
                      "origin": {"x": 0.5, "y": 0.15, "z": 0.5}, "scale": sc}
            tp[k] = {"translation": {"x": -0.6, "y": -0.2, "z": -0.4}, "rotation": {"x": 180, "y": -16, "z": -158},
                     "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": round(0.5 * r, 2)}
            ground[k] = {"translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0}, "origin": {"x": 0.5, "y": 0, "z": 0.5},
                         "scale": round(1.8 * r, 2)}
    return {"code": "creature", "class": "ItemCreature", "maxstacksize": 64,
            "variantgroups": [{"code": "type", "states": states}],
            "shapeByType": shapes, "texturesByType": texs,
            "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
            "materialDensity": 600, "heldTpIdleAnimation": "holdunderarm",
            "guiTransformByType": gui, "tpHandTransformByType": tp, "groundTransformByType": ground}


def lang():
    k = {}
    for sp in SPECIES:
        an, bn = NAMES[sp]
        for age, nm in (("adult", an), ("baby", bn)):
            for g in ("male", "female"):
                code = f"{sp}-{age}-{g}"
                k[f"item-creature-{code}"] = f"{nm} ({g})"
                k[f"item-dead-creature-{code}"] = f"Dead {nm[0].lower() + nm[1:]} ({g})"
        grp = an
        for key, val in ((f"creaturegroup-{sp}", grp), (f"creaturegroup-{sp}-adult", grp), (f"creaturegroup-{sp}-baby", bn)):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{sp}-*"] = "a " + an[0].lower() + an[1:]
        k[f"itemdesc-creature-{sp}-*"] = ("A slow, long-lived tortoise of the Mojave and Colorado deserts. Shy: it shuts itself in its shell."
                                          if sp == "deserttortoise" else
                                          "A turtle of ponds, marshes and slow rivers. It basks on logs and banks and slides into the water when approached.")
    return k


def main():
    out = CONTENT / "entities" / "reptile"
    out.mkdir(parents=True, exist_ok=True)
    for sp in SPECIES:
        for age in ("adult", "baby"):
            (out / f"{sp}-{age}.json").write_text(json.dumps(entity(sp, age), indent=2) + "\n", encoding="utf-8")
    (CONTENT / "itemtypes" / "creature" / "creature-turtles.json").write_text(json.dumps(creature_item(), indent=2) + "\n", encoding="utf-8")
    (CONTENT / "lang" / "parts" / "turtles.json").write_text(json.dumps(lang(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for sp in SPECIES:
        for age in ("adult", "baby"):
            print(sp, age, {g: size_of(sp, age, g) for g in ("male", "female")})
    print("wrote entities/reptile/{deserttortoise,pondturtle}-{adult,baby}.json, itemtypes/creature/creature-turtles.json, "
          "lang/parts/turtles.json; run tools/assets/merge_lang.py")


if __name__ == "__main__":
    main()
