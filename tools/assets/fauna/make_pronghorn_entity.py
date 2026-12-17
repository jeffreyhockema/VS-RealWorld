"""Pronghorn entity types and lang: realworldassets:pronghorn-adult-{male,female} and pronghorn-baby-{male,female}.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pronghorn_entity.py
    tools/.venv/Scripts/python.exe tools/assets/merge_lang.py

Writes entities/animal/pronghorn-adult.json, pronghorn-baby.json, itemtypes/creature/creature-pronghorn.json (the creature items:
spawn from the creative inventory) and lang/parts/pronghorn.json (realworldassets).

- Built on vanilla's gazelle (the rig's animations) and deer (herd AI): a buck leads, does stay close to him, fawns to their
  mother; the herd is alarmed together when one is hurt (alarmherdondamage).
- The fastest runner of the continent: flees at movespeed 0.1 (vanilla deer 0.08, gazelle 0.065) and from 40 blocks
  (its big eyes see danger early); the Run animation spreads the white rump flare.
- Bucks do not charge people (unlike vanilla's stags); a hurt buck flees like the rest.
- Size: buck 0.88 (withers about 0.95 m, body 1.35 m with the head), doe 0.82 (0.89 m), fawn 0.75 (0.54 m).
- Drops: vanilla items only (red meat, medium hide, fat); fawns: a little meat and a small hide.
- Sounds: vanilla only. The alarm snort (hooved/generic/sniff), small-deer calls for hurt and death, the fawn's bleat.
- Spawning: herds of 4-10 on open dry grass and sagebrush (no forest), modelled on the feral horse's entry. Height, climate and
  rain here are placeholders: in a Real World world Wildlife.Own sets real elevations and climate by prefix "pronghorn-"
  (row proposed in docs/reviews/graphics/pronghorn-r1.md for the coordinator).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
A = REPO / "realworldassets" / "assets" / "realworldassets"
R = "realworldassets:"
# AI task entityCodes match the code's path only (AiTaskBaseTargetable.IsTargetEntity: e.Code.Path, exact or StartsWith;
# VSEssentials decompiled 2026-12-15): "cougar-*" is our cougar, a domain prefix never matches (dropped in round 2)
PREDATORS = ["player", "wolf-*", "bear-*", "hyena-*", "fox-*", "cougar-*", "coyote-*"]

ANIMS = [
    {"code": "hurt", "animation": "hurt", "animationSpeed": 2.2, "weight": 10, "blendMode": "AddAverage"},
    {"code": "die", "animation": "die", "animationSpeed": 1.25, "weight": 10, "blendMode": "Average", "triggeredBy": {"onControls": ["dead"]}},
    {"code": "idle", "animation": "idle", "blendMode": "AddAverage", "easeOutSpeed": 4, "triggeredBy": {"defaultAnim": True}},
    {"code": "sleep", "animation": "sleep", "easeInSpeed": 4, "easeOutSpeed": 4, "blendMode": "Average"},
    {"code": "sit", "animation": "sit", "easeInSpeed": 4, "easeOutSpeed": 4, "blendMode": "Average"},
    {"code": "eat", "animation": "eat", "easeInSpeed": 4, "easeOutSpeed": 4, "blendMode": "Average"},
    {"code": "walk", "animation": "walk", "supressDefaultAnimation": True, "blendMode": "Average"},
    {"code": "run", "animation": "run", "supressDefaultAnimation": True, "blendMode": "Average"},
    {"code": "swim", "animation": "swim", "supressDefaultAnimation": True, "blendMode": "Average"},
]
INSIDE = ["game:air", "game:tallgrass-*", "game:snowlayer-1", "game:flower-*"]
# placeholders (Wildlife.Own replaces them in a Real World world): cool dry open country
CLIMATE = {"minTemp": 0, "maxTemp": 22, "minRain": 0.0, "maxRain": 0.5, "maxForest": 0.15, "minY": 1.0, "maxY": 1.6}


def client(shape_by, tex_by, size_by):
    return {
        "renderer": "Shape",
        "shapeByType": shape_by,
        "textureByType": tex_by,
        "sizeByType": size_by,
        "behaviors": [
            {"code": "repulseagents"},
            {"code": "controlledphysics", "stepHeight": 1.1251},
            {"code": "floatupwhenstuck", "onlyWhenDead": True},
            {"code": "interpolateposition"},
            {"code": "harvestable"},
            {"code": "despawn", "minPlayerDistance": 8, "belowLightLevel": 8, "minSeconds": 300},
            {"code": "ropetieable", "minGeneration": 2},
        ],
        "animations": ANIMS,
    }


def tasks(baby):
    flee_speed = 0.085 if baby else 0.1
    T = [
        {"code": "fleeentity", "animation": "Run", "entityCodes": PREDATORS, "priority": 1.5, "movespeed": flee_speed,
         "seekingRange": 40, "animationSpeed": 2.4, "instafleeOnDamageChance": 1, "sound": "game:creature/hooved/generic/sniff*"},
        {"code": "followleadholder", "minGeneration": 2, "priority": 1.45, "animation": "Walk", "animationSpeed": 1.2, "movespeed": 0.012 if baby else 0.006},
    ]
    if baby:
        T.append({"code": "stayclosetoentity", "animation": "Run", "priority": 1.43, "entityCode": R + "pronghorn-adult-female",
                  "movespeed": 0.05, "animationSpeed": 2.5, "maxDistance": 5, "searchRange": 25})
    else:
        T.append({"code": "stayclosetoentity", "animation": "Run", "enabledByType": {"*-female": True, "*": False}, "priority": 1.4,
                  "entityCode": R + "pronghorn-adult-male", "movespeed": 0.04, "animationSpeed": 1.6, "maxDistance": 10, "searchRange": 30})
    T += [
        {"code": "getoutofwater", "priority": 1.42, "movespeed": 0.03, "animation": "Swim", "animationSpeed": 1},
        {"code": "seekfoodandeat", "movespeed": 0.006, "priority": 1.35, "eatSound": "game:creature/animal-eat-small", "eatTime": 1.5,
         "eatLooseItems": True, "animationSpeed": 1.4, "animation": "Walk", "eatAnimation": "Eat", "mincooldownHours": 1, "maxcooldownHours": 4},
        # grazing: most of a pronghorn's day; heads come up often (the idle) to look round
        {"code": "idle", "priority": 1.3, "priorityForCancel": 1.0, "minduration": 2600, "maxduration": 12000, "mincooldown": 5000,
         "maxcooldown": 18000, "animation": "Eat", "animationSpeed": 1, "whenNotInEmotionState": "fleeondamage",
         "stopOnNearbyEntityCodes": PREDATORS, "stopRange": 14},
        {"code": "idle", "priority": 1.2, "priorityForCancel": 1.35, "minduration": 2500, "maxduration": 5000, "mincooldown": 6000,
         "maxcooldown": 20000, "animation": "Idle", "animationSpeed": 1.25, "sound": None if baby else "game:creature/hooved/generic/sniff*",
         "soundChance": 0.15},
        {"code": "wander", "priority": 1.0, "movespeed": 0.007, "animationSpeed": 1.1, "animation": "Walk", "preferredLightLevel": 20,
         "priorityForCancel": 1.37},
        {"code": "idle", "priority": 1.31, "priorityForCancel": 1.35, "minduration": 5000, "maxduration": 30000, "mincooldown": 2000,
         "maxcooldown": 120000, "animation": "Sit", "supressDefaultAnimation": True, "whenNotInEmotionState": "fleeondamage",
         "stopOnNearbyEntityCodes": PREDATORS, "stopRange": 20, "duringDayTimeFrames": [{"fromHour": 12, "toHour": 15}, {"fromHour": 22, "toHour": 4}]},
        {"code": "idle", "priority": 1.32, "priorityForCancel": 1.35, "minduration": 5000, "maxduration": 30000, "mincooldown": 2000,
         "maxcooldown": 120000, "animation": "Sleep", "duringDayTimeFrames": [{"fromHour": 23, "toHour": 4}],
         "whenNotInEmotionState": "fleeondamage", "stopOnNearbyEntityCodes": PREDATORS, "stopRange": 20},
        {"code": "lookaround", "priority": 0.5},
    ]
    for t in T:
        if t.get("sound", 1) is None:
            t.pop("sound"); t.pop("soundChance", None)
    return T


EMOTIONS = {"code": "emotionstates", "states": [
    {"code": "fleeondamage", "duration": 60, "chance": 0.9, "slot": 0, "priority": 5, "accumType": "max", "whenHealthRelBelow": 0.5},
    {"code": "fleeondamage", "duration": 30, "chance": 1, "slot": 0, "priority": 1, "accumType": "max"},
    {"code": "alarmherdondamage", "chance": 1, "slot": 1, "priority": 1, "accumType": "max"},
]}


def spawn(adult):
    comp = [R + "pronghorn-adult-female", R + "pronghorn-baby-male", R + "pronghorn-baby-female"]
    wg = {"triesPerChunkByType": {"pronghorn-adult-male": {"avg": 0.004, "var": 0}, "*": {"avg": 0, "var": 0}},
          "tryOnlySurface": True, "minLightLevel": 10, "groupSize": {"dist": "verynarrowgaussian", "avg": 6, "var": 4},
          "insideBlockCodes": INSIDE, **CLIMATE, "companions": comp}
    rt = {"group": "neutral", "MinDistanceToPlayer": 30, "tryOnlySurface": True,
          "chanceByType": {"pronghorn-adult-male": 0.0004, "*": 0}, "minLightLevel": 10,
          "groupSize": {"dist": "verynarrowgaussian", "avg": 4, "var": 3}, "maxQuantity": 2,
          "maxQuantityByGroup": {"code": R + "pronghorn-*", "maxQuantity": 12},
          "insideBlockCodes": INSIDE, **CLIMATE, "companions": comp}
    return {"worldgen": wg, "runtime": rt}


def adult():
    return {
        "code": "pronghorn",
        "class": "EntityAgent",
        "tags": ["animal", "huntable", "adult", "habitat-land"],
        "weightByType": {"*-male": 55, "*": 47},
        "variantgroups": [{"code": "age", "states": ["adult"]}, {"code": "gender", "states": ["male", "female"]}],
        "hitboxSizeByType": {"*-male": {"x": 1.1, "y": 1.2}, "*": {"x": 1.0, "y": 1.1}},
        "deadHitboxSize": {"x": 1.1, "y": 0.55},
        "eyeHeightByType": {"*-male": 1.25, "*": 1.15},
        "fallDamageMultiplier": 0.5,
        "drops": [],
        "attributes": {
            "harshWinterSpawnRate": 0,
            "killedByInfoText": "deadcreature-killed",
            "trappable": {"small": {"trapChance": 0.0, "trapDestroyChance": 0.5}, "large": {"trapChance": 0.0, "trapDestroyChance": 0}},
            "creatureDiet": {"foodCategories": ["Vegetable", "Grain"],
                             "weightedFoodTags": [{"weight": 0.5, "code": "nibbleCrop"}, {"weight": 0.2, "code": "grass"},
                                                  {"weight": 0.9, "code": "fruitmash"}, {"weight": 1, "code": "tastyvegetable"}],
                             "skipFoodTags": ["rice", "parsnip"]},
            "handbook": {"groupcode": "creaturegroup-pronghorn", "trappableGroupCode": "creaturegroup-pronghorn-{age}"},
        },
        "client": client({"*-male": {"base": R + "entity/animal/pronghorn/adult-male"}, "*": {"base": R + "entity/animal/pronghorn/adult-female"}},
                         {"*-male": {"base": R + "entity/animal/pronghorn/adult-male"}, "*": {"base": R + "entity/animal/pronghorn/adult-female"}},
                         {"*-male": 0.88, "*": 0.82}),
        "server": {
            "attributes": {"pathfinder": {"minTurnAnglePerSec": 120, "maxTurnAnglePerSec": 240}, "handbook": {"groupcode": "creaturegroup-pronghorn"}},
            "behaviors": [
                {"code": "repulseagents"},
                {"code": "controlledphysics", "stepHeight": 1.1251},
                {"code": "despawn", "minPlayerDistance": 8, "belowLightLevel": 8, "minSeconds": 300},
                {"code": "health", "currenthealthByType": {"*-male": 20, "*": 18}, "maxhealthByType": {"*-male": 20, "*": 18}},
                {"code": "deaddecay", "hoursToDecay": 96, "decayedBlock": "game:carcass-medium"},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                {"code": "harvestable", "drops": [
                    {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 11, "var": 3}},
                    {"type": "item", "code": "game:hide-raw-medium", "quantity": {"avg": 1.5, "var": 0.3}},
                    {"type": "item", "code": "game:fat", "quantity": {"avg": 0.8, "var": 0.3}}]},
                {"code": "breathe"},
                EMOTIONS,
                {"code": "taskai", "aiCreatureType": "LandCreature", "aitasks": tasks(False)},
                {"code": "ropetieable", "minGeneration": 2},
                {"code": "pettable", "minGeneration": 1},
                {"code": "entitystatetags"},
            ],
            "spawnconditions": spawn(True),
        },
        "sounds": {"hurt": "game:creature/hooved/small/callsmall*", "death": "game:creature/hooved/small/callsmall*",
                   "idle": {"path": "game:creature/hooved/generic/sniff*", "pitch": {"avg": 1.1, "var": 0.15}}},
        "idleSoundChance": 0.01,
    }


def baby():
    return {
        "code": "pronghorn",
        "class": "EntityAgent",
        "tags": ["animal", "huntable", "habitat-land"],
        "weight": 6,
        "variantgroups": [{"code": "age", "states": ["baby"]}, {"code": "gender", "states": ["male", "female"]}],
        "hitboxSize": {"x": 0.6, "y": 0.65},
        "deadHitboxSize": {"x": 0.6, "y": 0.3},
        "eyeHeight": 0.6,
        "drops": [],
        "attributes": {
            "trappable": {"small": {"trapChance": 0.0, "trapDestroyChance": 0.3}, "large": {"trapChance": 0.5, "trapDestroyChance": 0}},
            "creatureDiet": {"foodCategories": ["Vegetable", "Grain"],
                             "weightedFoodTags": [{"weight": 0.5, "code": "nibbleCrop"}, {"weight": 0.2, "code": "grass"},
                                                  {"weight": 0.9, "code": "fruitmash"}, {"weight": 1, "code": "tastyvegetable"}],
                             "skipFoodTags": ["rice", "parsnip"]},
            "handbook": {"groupcode": "creaturegroup-pronghorn", "trappableGroupCode": "creaturegroup-pronghorn-{age}"},
        },
        "client": client({"*": {"base": R + "entity/animal/pronghorn/baby"}}, {"*": {"base": R + "entity/animal/pronghorn/baby"}}, {"*": 0.75}),
        "server": {
            "attributes": {"pathfinder": {"minTurnAnglePerSec": 120, "maxTurnAnglePerSec": 240}, "handbook": {"groupcode": "creaturegroup-pronghorn"}},
            "behaviors": [
                {"code": "repulseagents"},
                {"code": "controlledphysics", "stepHeight": 1.1251},
                {"code": "despawn", "minPlayerDistance": 8, "belowLightLevel": 8, "minSeconds": 300},
                {"code": "health", "currenthealth": 6, "maxhealth": 6},
                {"code": "deaddecay", "hoursToDecay": 96, "decayedBlock": "game:carcass-small"},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                {"code": "harvestable", "drops": [
                    {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 2.5, "var": 1}},
                    {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 1.2, "var": 0}}]},
                {"code": "breathe"},
                {"code": "grow", "hoursToGrow": 336, "adultEntityCodes": [R + "pronghorn-adult-{gender}"]},
                EMOTIONS,
                {"code": "taskai", "aiCreatureType": "LandCreature", "aitasks": tasks(True)},
                {"code": "ropetieable", "minGeneration": 2},
                {"code": "pettable", "minGeneration": 1},
                {"code": "entitystatetags"},
            ],
        },
        "sounds": {"hurt": "game:creature/hooved/small/fawn/fawn*", "death": "game:creature/hooved/small/fawn/fawn*",
                   "idle": {"path": "game:creature/hooved/small/fawn/fawn*", "pitch": {"avg": 1.15, "var": 0.15}}},
        "idleSoundChance": 0.02,
    }


LANG = {
    "creaturegroup-pronghorn": "Pronghorn",
    "game:creaturegroup-pronghorn": "Pronghorn",
    "creaturegroup-pronghorn-adult": "Adult pronghorn",
    "game:creaturegroup-pronghorn-adult": "Adult pronghorn",
    "creaturegroup-pronghorn-baby": "Pronghorn fawn",
    "game:creaturegroup-pronghorn-baby": "Pronghorn fawn",
    "item-creature-pronghorn-adult-male": "Pronghorn (buck)",
    "item-dead-creature-pronghorn-adult-male": "Dead pronghorn (buck)",
    "item-creature-pronghorn-adult-female": "Pronghorn (doe)",
    "item-dead-creature-pronghorn-adult-female": "Dead pronghorn (doe)",
    "item-creature-pronghorn-baby-male": "Pronghorn fawn (male)",
    "item-dead-creature-pronghorn-baby-male": "Dead pronghorn fawn (male)",
    "item-creature-pronghorn-baby-female": "Pronghorn fawn (female)",
    "item-dead-creature-pronghorn-baby-female": "Dead pronghorn fawn (female)",
    "itemdesc-creature-pronghorn-*": "The fastest runner of the open sage and grass east of the mountains. A white rump flashes as the herd flees.",
    "prefixandcreature-pronghorn-*": "a pronghorn",
}


def creature_item():
    forms = ["pronghorn-adult-male", "pronghorn-adult-female", "pronghorn-baby-male", "pronghorn-baby-female"]
    sh = {"creature-pronghorn-baby-*": "baby", "creature-pronghorn-adult-male": "adult-male", "creature-pronghorn-adult-female": "adult-female"}
    return {
        "code": "creature", "class": "ItemCreature", "maxstacksize": 64,
        "variantgroups": [{"code": "type", "states": forms}],
        "shapeByType": {k: {"base": R + "entity/animal/pronghorn/" + v} for k, v in sh.items()},
        "texturesByType": {k: {"skin": {"base": R + "entity/animal/pronghorn/" + v}} for k, v in sh.items()},
        "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
        "materialDensity": 600,
        "heldTpIdleAnimationByType": {"*-baby-male": "holdbothhands", "*-baby-female": "holdbothhands", "*": "holdunderarm"},
        "guiTransformByType": {
            "creature-pronghorn-baby-*": {"rotate": True, "translation": {"x": 3, "y": 0, "z": 0}, "rotation": {"x": -12, "y": -48, "z": -180},
                                          "origin": {"x": 0.5, "y": 0.4, "z": 0.5}, "scale": 1.7},
            "creature-pronghorn-adult-*": {"rotate": True, "translation": {"x": 1, "y": 1, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                           "origin": {"x": 0.55, "y": 0.8, "z": 0.5}, "scale": 0.72}},
        "tpHandTransformByType": {"creature-pronghorn-adult-*": {"translation": {"x": -1, "y": -0.6, "z": -0.7},
                                                                 "rotation": {"x": -180, "y": 0, "z": -156}, "scale": 0.36}},
    }


def main():
    it = A / "itemtypes" / "creature" / "creature-pronghorn.json"
    it.write_text(json.dumps(creature_item(), indent=2) + "\n", encoding="utf-8")
    print("wrote", it)
    ent = A / "entities" / "animal"
    for name, d in (("pronghorn-adult.json", adult()), ("pronghorn-baby.json", baby())):
        (ent / name).write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
        print("wrote", ent / name)
    p = A / "lang" / "parts" / "pronghorn.json"
    p.write_text(json.dumps(LANG, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", p)


if __name__ == "__main__":
    main()
