"""Pinniped entity, creature items and names (docs/GAMEPLAY.md, "Wildlife"; shapes and skins: make_pinniped.py).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped_entity.py

Writes (Real World Asset Pack, asset domain realworldassets):
    entities/mammal/pinniped.json          one entity, code pinniped-<species>-<form>: species harborseal, californiasealion,
                                           stellersealion, elephantseal; form male, female, pup (12 entity types)
    itemtypes/creature/creature-pinniped.json  the 12 creature items in their own file (code "creature", our own variants,
                                           as vanilla splits its creature items; the birds' creature.json is not touched)
    lang/parts/pinnipeds.json              names (then run tools/assets/merge_lang.py)

Behaviour design (all vanilla behaviours and AI tasks; see docs/GAMEPLAY.md for what C# would add):
  * a land mammal (EntityAgent, controlledphysics) that floats and swims on its own physics like every vanilla land animal;
    aiCreatureType LandCreature, so its tasks walk on land, and the tasks marked whenSwimming run while it floats (the fish's way)
  * wander with maxDistanceToSpawn: the leash that keeps a seal within ~14 blocks of where it spawned on land (~28 in the water)
  * idle tasks "rest", "sleep", "stand" and "bark" (long rests, stopped by a player within 8 blocks or by damage)
  * fleeentity from players, wolves, bears: running ashore, swimfast afloat (whenSwimming)
  * stayclosetoentity: pups to their mother, cows to the bull, so a group stays a haul-out
  * pups grow into adults (grow behaviour), males of the big species fight back (aggressiveondamage + meleeattack)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402
import make_pinniped as mp  # noqa: E402

DOM = CONTENT_DOMAIN
SPECIES = ["harborseal", "californiasealion", "stellersealion", "elephantseal"]
FORMS = ["male", "female", "pup"]
NAMES = {"harborseal": "Harbor Seal", "californiasealion": "California Sea Lion", "stellersealion": "Steller Sea Lion", "elephantseal": "Northern Elephant Seal"}
FORM_NAMES = {"male": "Bull" , "female": "Cow", "pup": "Pup"}
# shape and model length (voxels) of each form
SHAPE = {(s, f): mp.SHAPE_OF[f"{s}-{f}"] for s in SPECIES for f in FORMS}   # r2: the pups on their own shapes (make_pinniped.py)
# (the nominal lengths the sizes were set from; the pup shapes keep their parents' so the pups' sizes stay as graded)
MODEL_LEN = {"seal": 28.6, "sealmale": 28.6, "sealpup": 28.6, "sealweaner": 28.6, "sealion": 32.0, "sealionmale": 32.0,
             "sealionstellermale": 32.0, "sealionpup": 32.0}
# real nose to tail length in metres; hitbox width and height in blocks; health; weight kg
REAL = {
    ("harborseal", "male"): (1.6, 0.9, 0.5, 14, 90), ("harborseal", "female"): (1.4, 0.8, 0.45, 12, 70), ("harborseal", "pup"): (0.85, 0.5, 0.3, 5, 12),
    ("californiasealion", "male"): (2.2, 1.2, 1.15, 22, 300), ("californiasealion", "female"): (1.7, 0.9, 0.8, 14, 90), ("californiasealion", "pup"): (0.8, 0.5, 0.4, 6, 12),
    ("stellersealion", "male"): (3.0, 1.6, 1.3, 40, 700), ("stellersealion", "female"): (2.4, 1.3, 1.1, 24, 270), ("stellersealion", "pup"): (1.0, 0.6, 0.5, 8, 20),
    ("elephantseal", "male"): (4.0, 2.3, 1.25, 60, 2000), ("elephantseal", "female"): (2.8, 1.5, 0.9, 32, 600), ("elephantseal", "pup"): (1.25, 0.7, 0.4, 10, 40),
}
# r2: collision heights about 0.85 of the posed idle height, widths about half the length (vanilla's bear: 1.3 x 1.2 for a bear
# about 2.4 long and 1.4 high); selection boxes as vanilla's bear does it, the whole posed body: (width, height) from the idle pose
# (make_pinniped.py shapes at these sizes: the sea lions sit up, the splayed paddles widen them)
SELECT = {
    ("harborseal", "male"): (1.0, 0.55), ("harborseal", "female"): (0.9, 0.5), ("harborseal", "pup"): (0.55, 0.3),
    ("californiasealion", "male"): (1.3, 1.35), ("californiasealion", "female"): (1.0, 0.9), ("californiasealion", "pup"): (0.5, 0.45),
    ("stellersealion", "male"): (1.7, 1.55), ("stellersealion", "female"): (1.4, 1.3), ("stellersealion", "pup"): (0.6, 0.55),
    ("elephantseal", "male"): (2.6, 1.5), ("elephantseal", "female"): (1.8, 0.95), ("elephantseal", "pup"): (0.8, 0.45),
}
# floatatsurface depth (blocks the feet ride under the surface): as low as the game lets it, just above the swim threshold (the
# game calls it swimming only while floor(Y + 0.66 x the selection box height) is liquid: depth > 0.66 h - 0.125 under a 7/8
# full surface block, otters-r1.md), plus 0.05; never under 0.17. The seals then show the head and a strip of back (the
# harbor seal 0.16 of its 0.41, the elephant bull 0.31 of 1.23); the sea lions' selection boxes are their sitting height, so
# their lying bodies ride just under with the head at the surface
FLOAT_DEPTH = {k: round(max(0.17, 0.66 * h - 0.125 + 0.05), 2) for k, (w, h) in SELECT.items()}
# harvest: red meat, hide size and count, fat (blubber)
LOOT = {
    ("harborseal", "male"): (9, "medium", 1.5, 2), ("harborseal", "female"): (7, "medium", 1.0, 2), ("harborseal", "pup"): (3, "small", 1.0, 1),
    ("californiasealion", "male"): (14, "large", 1.5, 3), ("californiasealion", "female"): (8, "medium", 1.5, 2), ("californiasealion", "pup"): (3, "small", 1.0, 1),
    ("stellersealion", "male"): (22, "huge", 1.5, 6), ("stellersealion", "female"): (14, "large", 1.5, 4), ("stellersealion", "pup"): (4, "small", 1.0, 1),
    ("elephantseal", "male"): (30, "huge", 2.5, 10), ("elephantseal", "female"): (18, "large", 2.0, 6), ("elephantseal", "pup"): (5, "small", 1.0, 2),
}
# spawn: real mean temperature range, worldgen tries a chunk of the cow (the group's leader), group size
SPAWN = {"harborseal": (5, 21, 0.03, (3, 3)), "californiasealion": (10, 21, 0.02, (6, 5)), "stellersealion": (5, 13.5, 0.012, (5, 4)), "elephantseal": (10, 20, 0.005, (3, 2))}
MIN_Y, MAX_Y = 0.98, 1.035
# item transforms (scale by species adult, pups bigger)
GUI = {"harborseal": 1.5, "californiasealion": 1.1, "stellersealion": 0.8, "elephantseal": 0.5}


def jt(o):
    return json.dumps(o, indent=2, ensure_ascii=False) + "\n"


def by_form(fn):
    """{ "pinniped-<species>-<form>": fn(species, form) } for the *ByType properties."""
    return {f"pinniped-{s}-{f}": fn(s, f) for s in SPECIES for f in FORMS}


def size_of(s, f):
    return round(REAL[(s, f)][0] / (MODEL_LEN[SHAPE[(s, f)]] / 16), 3)


def anim(code, animation=None, **kw):
    d = {"code": code, "animation": animation or code}
    d.update(kw)
    return d


def flee_speed(s, f, water):
    base = {"harborseal": 0.02, "californiasealion": 0.03, "stellersealion": 0.026, "elephantseal": 0.014}[s]
    return round(base * (1.6 if water else 1.0) * (1.2 if f == "pup" else 1.0), 4)


def entity():
    codes = lambda: [f"pinniped-{s}-{f}" for s in SPECIES for f in FORMS]
    texture_by = {c: {"skin": {"base": f"{DOM}:entity/pinniped/{c[len('pinniped-'):]}"}} for c in codes()}
    shape_by = {c: {"base": f"{DOM}:entity/pinniped/{SHAPE[(s, f)]}"} for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}
    size_by = by_form(size_of)
    sounds_hurt = {"harborseal": "game:creature/pig/hurt", "californiasealion": "game:creature/bear/hurt", "stellersealion": "game:creature/bear/hurt", "elephantseal": "game:creature/bear/hurt"}
    idle_snd = {"harborseal": ("game:creature/pig/idle", 0.8), "californiasealion": ("game:creature/bear/growl*", 1.35),
                "stellersealion": ("game:creature/bear/growl*", 0.85), "elephantseal": ("game:creature/bear/growl*", 0.55)}
    sounds = {}
    for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS]):
        pitch = 1.5 if f == "pup" else 1.0
        sounds[c] = {"hurt": "game:creature/sheep/lamb-hurt*" if f == "pup" else sounds_hurt[s], "death": "game:creature/sheep/lamb-hurt*" if f == "pup" else sounds_hurt[s],
                     "idle": {"path": idle_snd[s][0], "pitch": {"avg": round(idle_snd[s][1] * pitch, 2), "var": 0.2}}}
    big = lambda s, f: f == "male" and s != "harborseal"
    drops = []
    # tasks
    P = lambda k: {c: k(s, f) for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}
    fleecodes = ["player", "wolf-*", "bear-*", "hyena-*"]
    walk_speed = P(lambda s, f: {"harborseal": 0.006, "californiasealion": 0.010, "stellersealion": 0.009, "elephantseal": 0.006}[s] * (1.3 if f == "pup" else 1))
    swim_speed = P(lambda s, f: {"harborseal": 0.012, "californiasealion": 0.016, "stellersealion": 0.014, "elephantseal": 0.011}[s])
    tasks = [
        {"code": "meleeattack", "priority": 2, "entityCodes": ["player"], "damageTier": 1,
         "damageByType": {"pinniped-californiasealion-male": 4, "pinniped-stellersealion-male": 7, "pinniped-elephantseal-male": 9, "*": 0},
         "enabledByType": {"pinniped-californiasealion-male": True, "pinniped-stellersealion-male": True, "pinniped-elephantseal-male": True, "*": False},
         "damageType": "PiercingAttack", "minDist": 1.6, "minVerDist": 1.2, "slot": 1, "mincooldown": 1500, "maxcooldown": 1500,
         "attackDurationMs": 700, "damagePlayerAtMs": 400, "animation": "bark", "animationSpeed": 1.4, "sound": "game:creature/bear/attack",
         "whenInEmotionState": "aggressiveondamage"},
        {"code": "fleeentity", "id": "fleeland", "priority": 1.9, "entityCodes": fleecodes, "seekingRange": 8, "seekingRangeByType": {"pinniped-elephantseal-*": 4, "pinniped-stellersealion-*": 6},
         "fleeDurationMs": 8000, "fleeingDistance": 18, "animation": "run", "animationSpeed": 1.6,
         "movespeedByType": {c: flee_speed(s, f, False) for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])},
         "whenNotInEmotionState": "aggressiveondamage"},
        # (orcas: in the entity itself, not by index patch: whales-orca-prey.json's /server/behaviors/9/... broke when r2-5 added
        # floatatsurface ahead of taskai)
        {"code": "fleeentity", "id": "fleeswim", "priority": 1.95, "entityCodes": fleecodes + ["orca-*"], "seekingRange": 14, "whenSwimming": True,
         "fleeDurationMs": 10000, "fleeingDistance": 30, "animation": "swimfast", "animationSpeed": 1.5,
         "movespeedByType": {c: flee_speed(s, f, True) for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}},
        # vanilla fleeentity runs straight away from the threat; this (realworldassets/src/PinnipedTasks.cs) runs to the sea instead, and brings a stray
        # back to the water. Without water in reach it does nothing and fleeland above takes over.
        {"code": "pinnipedtosea", "id": "tosea", "priority": 1.92, "seekingRange": 8, "seekingRangeByType": {"pinniped-elephantseal-*": 4, "pinniped-stellersealion-*": 6},
         "waterRange": 28, "maxDistanceFromWater": 12, "mincooldown": 1000, "maxcooldown": 3000, "animation": "run", "animationSpeed": 1.6,
         "movespeedByType": {c: flee_speed(s, f, False) for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])},
         "strayMovespeedByType": {c: walk_speed[c] * 1.5 for c in codes()},
         "whenNotInEmotionState": "aggressiveondamage"},
        # afloat with nobody about: swim to the nearest beach or rock and haul out
        {"code": "pinnipedhaulout", "id": "haulout", "priority": 1.5, "priorityForCancel": 1.5, "shoreRange": 12, "quietRange": 24, "executionChance": 0.05,
         "mincooldown": 20000, "maxcooldown": 90000, "animation": "swim", "animationSpeed": 1.0,
         "movespeedByType": {c: round(swim_speed[c] * 0.9, 4) for c in codes()}},
        {"code": "seekentity", "priority": 1.6, "entityCodes": ["player"], "seekingRange": 16, "animation": "run", "animationSpeed": 1.5,
         "movespeedByType": {c: flee_speed(s, f, False) for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])},
         "enabledByType": {"pinniped-californiasealion-male": True, "pinniped-stellersealion-male": True, "pinniped-elephantseal-male": True, "*": False},
         "whenInEmotionState": "aggressiveondamage"},
        {"code": "stayclosetoentity", "priority": 1.45, "entityCode": f"{DOM}:pinniped-{{species}}-female", "maxDistance": 4, "searchRange": 24,
         "movespeed": 0.01, "animation": "walk", "animationSpeed": 1.2,
         "enabledByType": {"*-pup": True, "*": False}},
        {"code": "stayclosetoentity", "priority": 1.4, "entityCode": f"{DOM}:pinniped-{{species}}-male", "maxDistance": 10, "searchRange": 32,
         "movespeed": 0.008, "animation": "walk", "animationSpeed": 1.0,
         "enabledByType": {"*-female": True, "*": False}},
        {"code": "idle", "priority": 1.3, "priorityForCancel": 1.35, "minduration": 40000, "maxduration": 200000, "mincooldown": 15000, "maxcooldown": 90000,
         "animation": "rest", "animationSpeed": 0.5, "whenSwimming": False, "stopOnNearbyEntityCodes": ["player"], "stopRange": 8, "stopOnHurt": True, "whenNotInEmotionState": "aggressiveondamage"},
        {"code": "idle", "priority": 1.32, "priorityForCancel": 1.35, "minduration": 120000, "maxduration": 400000, "mincooldown": 30000, "maxcooldown": 120000,
         "animation": "sleep", "animationSpeed": 0.4, "whenSwimming": False, "duringDayTimeFrames": [{"fromHour": 11, "toHour": 17}, {"fromHour": 0, "toHour": 4}],
         "stopOnNearbyEntityCodes": ["player"], "stopRange": 10, "stopOnHurt": True},
        {"code": "idle", "priority": 1.2, "priorityForCancel": 1.35, "minduration": 4000, "maxduration": 9000, "mincooldown": 8000, "maxcooldown": 40000,
         "animation": "stand", "animationSpeed": 0.6, "whenSwimming": False, "whenNotInEmotionState": "aggressiveondamage"},
        {"code": "idle", "priority": 1.1, "priorityForCancel": 1.35, "minduration": 1200, "maxduration": 1200, "mincooldown": 20000, "maxcooldown": 90000,
         "animation": "bark", "animationSpeed": 1.0, "whenSwimming": False, "whenNotInEmotionState": "aggressiveondamage"},
        {"code": "wander", "id": "wanderswim", "priority": 1.0, "priorityForCancel": 1.35, "whenSwimming": True, "animation": "swim", "animationSpeed": 1.0,
         "movespeedByType": {c: round(v, 4) for c, v in swim_speed.items()}, "maxDistanceToSpawn": 28, "wanderRangeMin": 4, "wanderRangeMax": 14},
        {"code": "wander", "id": "wanderland", "priority": 1.0, "priorityForCancel": 1.35, "animation": "walk", "animationSpeed": 1.0,
         "movespeedByType": {c: round(v, 4) for c, v in walk_speed.items()}, "executionChance": 0.02, "maxDistanceToSpawn": 14, "wanderRangeMin": 2, "wanderRangeMax": 6},
        {"code": "lookaround", "priority": 0.5},
    ]
    harvest = {"code": "harvestable", "drops": [
        {"type": "item", "code": "game:redmeat-raw", "quantityByType": {c: {"avg": LOOT[(s, f)][0], "var": round(LOOT[(s, f)][0] * 0.15, 1)} for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}},
        {"type": "item", "codeByType": {c: f"game:hide-raw-{LOOT[(s, f)][1]}" for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])},
         "quantityByType": {c: {"avg": LOOT[(s, f)][2], "var": 0} for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}},
        {"type": "item", "code": "game:fat", "quantityByType": {c: {"avg": LOOT[(s, f)][3], "var": 1} for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}},
    ]}
    spawnbytype = {}
    for s, (tmin, tmax, tries, (gavg, gvar)) in SPAWN.items():
        inside = ["game:air", "game:saltwater-still-7"] + (["realworld:riverwater-*"] if s == "harborseal" else [])
        comp = [f"{DOM}:pinniped-{s}-male", f"{DOM}:pinniped-{s}-pup", f"{DOM}:pinniped-{s}-pup"]
        wg = {"triesPerChunkByType": {"*-female": {"avg": tries, "var": 0}, "*": {"avg": 0, "var": 0}}, "tryOnlySurface": True,
              "groupSize": {"avg": gavg, "var": gvar}, "insideBlockCodes": inside, "companions": comp}
        rt = {"group": "passive", "MinDistanceToPlayer": 24, "tryOnlySurface": True, "chanceByType": {"*-female": round(tries / 40, 5), "*": 0},
              "maxQuantity": 6, "maxQuantityByGroup": {"code": "realworldassets:pinniped-*", "maxQuantity": 24}, "groupSize": {"avg": gavg, "var": gvar},
              "insideBlockCodes": inside, "companions": comp}
        spawnbytype[f"pinniped-{s}-*"] = {"worldgen": wg, "runtime": rt, "climate": {"minTemp": tmin, "maxTemp": tmax, "minY": MIN_Y, "maxY": MAX_Y}}
    e = {
        "code": "pinniped", "class": "EntityAgent", "tags": ["animal", "huntable", "habitat-land"],
        "variantgroups": [{"code": "species", "states": SPECIES}, {"code": "form", "states": FORMS}],
        "weightByType": {f"pinniped-{s}-{f}": REAL[(s, f)][4] for s in SPECIES for f in FORMS},
        "hitboxSizeByType": by_form(lambda s, f: {"x": REAL[(s, f)][1], "y": REAL[(s, f)][2]}),
        "selectionBoxSizeByType": by_form(lambda s, f: {"x": SELECT[(s, f)][0], "y": SELECT[(s, f)][1]}),
        "deadHitboxSizeByType": by_form(lambda s, f: {"x": REAL[(s, f)][1], "y": round(REAL[(s, f)][2] * 0.6, 2)}),
        "eyeHeightByType": by_form(lambda s, f: round(REAL[(s, f)][2] * 0.85, 2)),
        "swimmingEyeHeightByType": by_form(lambda s, f: round(REAL[(s, f)][2] * 0.6, 2)),
        "knockbackResistanceByType": by_form(lambda s, f: 0.9 if (s, f) == ("elephantseal", "male") else (0.6 if f != "pup" else 0.1)),
        "drops": [],
        "attributes": {
            "handbook": {"groupcode": "creaturegroup-pinniped-{species}"},
            "killedByInfoText": "deadcreature-eaten-large",
            "trappable": {"small": {"trapChance": 0, "trapDestroyChance": 0.9}, "large": {"trapChance": 0, "trapDestroyChance": 0.5}},
        },
        "client": {
            "renderer": "Shape", "shapeByType": shape_by, "texturesByType": texture_by, "sizeByType": size_by,
            "behaviors": [{"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251}, {"code": "floatupwhenstuck", "onlyWhenDead": True},
                          {"code": "interpolateposition"}, {"code": "harvestable"},
                          {"code": "despawn", "minPlayerDistance": 16, "belowLightLevel": 8, "minSeconds": 300, "afterDays": 21}],
            "animations": [
                anim("hurt", animationSpeed=1.4, weight=10, blendMode="AddAverage"),
                anim("die", animationSpeed=1.0, weight=10, blendMode="Average", triggeredBy={"onControls": ["dead"]}),
                anim("idle", blendMode="AddAverage", easeOutSpeed=4, animationSpeed=0.8, triggeredBy={"defaultAnim": True}),
                anim("rest", easeInSpeed=3, easeOutSpeed=3, weight=1.2, blendMode="Average"),
                anim("sleep", easeInSpeed=3, easeOutSpeed=3, weight=1.25, blendMode="Average"),
                anim("stand", easeInSpeed=3, easeOutSpeed=3, weight=1.1, blendMode="Average"),
                anim("bark", easeInSpeed=6, easeOutSpeed=5, weight=1.3, blendMode="Average"),
                anim("walk", supressDefaultAnimation=True, blendMode="AddAverage", easeOutSpeed=6),
                anim("run", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
                anim("swim", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
                anim("swimfast", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
            ],
        },
        "server": {
            "attributes": {"pathfinder": {"minTurnAnglePerSec": 120, "maxTurnAnglePerSec": 300}},
            "behaviors": [
                {"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251},
                # r2-5 (otters-r1.md, proven in otters run 52257): held at the surface when swimming and still, riding low
                {"code": "realworldassets.floatatsurface", "depthByType": {c: FLOAT_DEPTH[(s, f)] for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}},
                {"code": "despawn", "minPlayerDistance": 16, "belowLightLevel": 8, "minSeconds": 300, "afterDays": 21},
                {"code": "health", "maxhealthByType": {c: REAL[(s, f)][3] for c, (s, f) in zip(codes(), [(s, f) for s in SPECIES for f in FORMS])}},
                # a corpse lasts 4 days and rots into a carcass block
                {"code": "deaddecay", "hoursToDecay": 96, "decayedBlockByType": {"*-harborseal-*": "game:carcass-small", "*-pup": "game:carcass-small", "*": "game:carcass-large"}},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                harvest,
                {"code": "grow", "hoursToGrow": 720, "enabledByType": {"*-pup": True, "*": False},
                 "adultEntityCodes": [f"{DOM}:pinniped-{{species}}-male", f"{DOM}:pinniped-{{species}}-female"]},
                {"code": "emotionstates", "states": [
                    {"code": "fleeondamage", "duration": 20, "chance": 1, "slot": 2, "priority": 5, "accumType": "max"},
                    {"code": "aggressiveondamage", "duration": 30, "chanceByType": {"pinniped-californiasealion-male": 1, "pinniped-stellersealion-male": 1, "pinniped-elephantseal-male": 1, "*": 0},
                     "slot": 2, "priority": 6, "accumType": "noaccum"},
                    {"code": "alarmherdondamage", "chance": 1, "slot": 1, "priority": 1, "accumType": "max"}]},
                {"code": "taskai", "aiCreatureType": "LandCreature", "aitasks": tasks},
                {"code": "entitystatetags"},
            ],
            "spawnconditionsByType": spawnbytype,
        },
        "soundsByType": sounds,
        "idleSoundChance": 0.04,
    }
    return e


def creature_item():
    """The 12 creature items in their own file, code "creature" with our own variants, as vanilla splits its creature items
    (creature-mammal-hooved.json and the rest). Item code creature-pinniped-{species}-{form} picks up entity pinniped-{species}-{form}."""
    shapes, texs, gui, tp, ground = {}, {}, {}, {}, {}
    for s in SPECIES:
        for f in FORMS:
            code = f"creature-pinniped-{s}-{f}"
            shapes[code] = {"base": f"{DOM}:entity/pinniped/{SHAPE[(s, f)]}"}
            texs[code] = {"skin": {"base": f"{DOM}:entity/pinniped/{s}-{f}"}}
    for s in SPECIES:
        sc = GUI[s]
        # the pup entry first: the first matching ByType key wins
        for key, scale in ((f"creature-pinniped-{s}-pup", sc * 1.8), (f"creature-pinniped-{s}-*", sc)):
            gui[key] = {"rotate": True, "translation": {"x": 0, "y": 3, "z": 0}, "rotation": {"x": -7, "y": -37, "z": -180}, "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": round(scale, 2)}
            tp[key] = {"translation": {"x": -0.5, "y": -0.1, "z": -0.4}, "rotation": {"x": 180, "y": -16, "z": -158}, "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": round(scale * 0.4, 2)}
            ground[key] = {"translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0}, "origin": {"x": 0.5, "y": 0, "z": 0.5}, "scale": round(scale, 2)}
    return {
        "code": "creature",
        "class": "ItemCreature",
        "maxstacksize": 64,
        "variantgroups": [
            {"code": "group", "states": ["pinniped"]},
            {"code": "species", "states": list(SPECIES)},
            {"code": "form", "states": list(FORMS)},
        ],
        "shapeByType": shapes,
        "texturesByType": texs,
        "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
        "materialDensity": 600,
        "heldTpIdleAnimation": "holdbothhands",
        "guiTransformByType": gui,
        "tpHandTransformByType": tp,
        "groundTransformByType": ground,
    }


def lang():
    d = {}
    for s in SPECIES:
        d[f"creaturegroup-pinniped-{s}"] = NAMES[s]
        d[f"game:creaturegroup-pinniped-{s}"] = NAMES[s]
        for f in FORMS:
            d[f"item-creature-pinniped-{s}-{f}"] = f"{NAMES[s]} ({FORM_NAMES[f]})"
    return d


def main():
    ent = CONTENT / "entities" / "mammal"
    ent.mkdir(parents=True, exist_ok=True)
    (ent / "pinniped.json").write_text(jt(entity()), encoding="utf-8")
    (CONTENT / "itemtypes" / "creature" / "creature-pinniped.json").write_text(jt(creature_item()), encoding="utf-8")
    (CONTENT / "patches" / "pinnipeds-creature.json").unlink(missing_ok=True)
    (CONTENT / "lang" / "parts" / "pinnipeds.json").write_text(jt(lang()), encoding="utf-8")
    print("wrote entities/mammal/pinniped.json, itemtypes/creature/creature-pinniped.json, lang/parts/pinnipeds.json")


if __name__ == "__main__":
    main()
