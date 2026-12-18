"""Otter entities, creature items and names (shapes and skins: make_otters.py; review: docs/reviews/graphics/otters-r1.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_otters_entity.py      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    entities/animal/riverotter-adult.json   riverotter-adult-{male,female}
    entities/animal/riverotter-pup.json     riverotter-pup-{male,female}   (grows into the adult of its sex)
    entities/animal/seaotter-adult.json     seaotter-adult-{male,female}
    entities/animal/seaotter-pup.json       seaotter-pup-{male,female}
    itemtypes/creature/creature-otter.json  the creative spawner items (own file, code "creature", variants of our own)
    lang/parts/otters.json                  names

Behaviour (vanilla behaviours and AI tasks, plus the Asset Pack's two pinniped tasks, which are generic: realworldassets/src/
PinnipedTasks.cs, registered as "pinnipedtosea" and "pinnipedhaulout"):
  * river otter: a land animal (habitat Land, aiCreatureType LandCreature) that swims on vanilla's physics while it moves (a still
    Land animal sinks: PModuleGravity, so its afloat tasks are all moving ones); lopes on land, swims with the head up, runs for
    the water from a threat and walks back to it when it strays (pinnipedtosea), hauls out on a bank when nobody is near
    (pinnipedhaulout), rears up to look about (stand), rests and sleeps ashore; bites back when hurt.
  * sea otter: habitat Sea (no gravity afloat; its wander only picks water) held at the surface by the Asset Pack's
    realworldassets.floatatsurface (server behaviour; vanilla gives a still Sea animal no lift), so it floats on
    its back (idle task "floatback" afloat, and the Idle+Swim controls trigger the same pose), moves on its back (swimback) and
    flees belly-down (swimfast); hauls out rarely, and goes back to the sea after a while (pinnipedtosea, a low chance).
  * pups stay by their mother and grow up in 30 days; no multiply (as the pinnipeds: the spawner keeps the numbers).
Drops are vanilla items only: bushmeat, a hide, fat.

Spawn: Real World worlds only (AssetPackSystem drops our domain's conditions elsewhere). The heights here are placeholders: the
coordinator sets real elevations and range boxes in Wildlife.cs / ModFauna.cs (proposed rows in otters-r1.md).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_coyote_cougar_lib import WC, dump, update_lang, write_creature_item  # noqa: E402

D = "realworldassets"
SPECIES = ("riverotter", "seaotter")
NAMES = {"riverotter": "North American river otter", "seaotter": "Sea otter"}
SHORT = {"riverotter": "river otter", "seaotter": "sea otter"}
# shape per form, model length (voxels, make_otters.py), real nose-to-tail length (m)
MODEL_LEN = {"riverotter-adult": 19.40, "riverotter-pup": 18.14, "seaotter-adult": 21.40, "seaotter-pup": 20.35}
REAL = {"riverotter-adult-male": 1.12, "riverotter-adult-female": 1.04, "riverotter-pup": 0.6,
        "seaotter-adult-male": 1.38, "seaotter-adult-female": 1.22, "seaotter-pup": 0.62}
SIZE = {}
for k, m in REAL.items():
    sh = "-".join(k.split("-")[:2])
    SIZE[k] = round(m / (MODEL_LEN[sh] / 16), 3)
PREDATORS = ["player", "wolf-*", "bear-*", "cougar-*", "hyena-*"]


def anim(code, animation=None, **kw):
    d = {"code": code, "animation": animation or code}
    d.update(kw)
    return d


def client_anims(sp):
    a = [anim("hurt", animationSpeed=1.6, weight=10, blendMode="AddAverage"),
         anim("die", animationSpeed=1.0, weight=10, blendMode="Average", triggeredBy={"onControls": ["dead"]}),
         anim("idle", blendMode="AddAverage", easeOutSpeed=4, triggeredBy={"defaultAnim": True}),
         anim("walk", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
         anim("run", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
         anim("swim", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
         anim("swimfast", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
         anim("stand", easeInSpeed=3, easeOutSpeed=3, weight=1.2, blendMode="Average"),
         anim("rest", easeInSpeed=3, easeOutSpeed=3, weight=1.2, blendMode="Average"),
         anim("sleep", easeInSpeed=3, easeOutSpeed=3, weight=1.25, blendMode="Average"),
         anim("sniff", easeInSpeed=4, easeOutSpeed=4, weight=1.1, blendMode="Average"),
         anim("attack", animationSpeed=1.6, weight=10, blendMode="Average")]
    # afloat and still: the Idle + Swim controls (EntityAgent sets the Swim activity whenever it is Swimming) play the floating pose
    afloat = {"onControls": ["idle", "swim"], "matchExact": True}
    if sp == "seaotter":
        a += [anim("floatback", supressDefaultAnimation=True, blendMode="Average", easeInSpeed=2, easeOutSpeed=3, weight=1.3, triggeredBy=afloat),
              anim("swimback", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=4)]
    else:
        a += [anim("swimidle", supressDefaultAnimation=True, blendMode="Average", easeInSpeed=3, easeOutSpeed=3, weight=1.3, triggeredBy=afloat)]
    return a


def spawn(sp):
    """Placeholder conditions (heights and range boxes come from Wildlife.cs; see otters-r1.md)."""
    if sp == "riverotter":
        # freshwater, rivers and the outer coast's salt water: they spawn in the water and swim ashore (pinnipedhaulout)
        cells = ["game:water-still-7", "realworld:riverwater-*", "game:saltwater-still-7"]
        clim = {"minTemp": -2, "maxTemp": 19, "minRain": 0.3, "maxRain": 1.0, "minY": 0.98, "maxY": 1.6}
        wg = {"TriesPerChunk": {"avg": 0.03, "var": 0}, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": 2, "var": 1},
              "insideBlockCodes": cells, "companions": [f"{D}:riverotter-adult-male", f"{D}:riverotter-pup-male", f"{D}:riverotter-pup-female"], **clim}
        rt = {"group": "neutral", "chance": 0.0004, "maxQuantity": 3, "maxQuantityByGroup": {"code": f"{D}:riverotter-*", "maxQuantity": 6},
              "MinDistanceToPlayer": 24, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": 2, "var": 1},
              "insideBlockCodes": cells, "companions": [f"{D}:riverotter-adult-male", f"{D}:riverotter-pup-male"], **clim}
        return {"worldgen": wg, "runtime": rt}
    # sea otter: the pinnipeds' way (the surface over the sea or a beach at the sea's edge), rafts of a few
    cells = ["game:air", "game:saltwater-still-7"]
    clim = {"minTemp": 7, "maxTemp": 17, "minY": 0.98, "maxY": 1.02}
    wg = {"TriesPerChunk": {"avg": 0.02, "var": 0}, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": 3, "var": 2},
          "insideBlockCodes": cells, "companions": [f"{D}:seaotter-adult-male", f"{D}:seaotter-pup-male", f"{D}:seaotter-pup-female"], **clim}
    rt = {"group": "neutral", "chance": 0.0004, "maxQuantity": 6, "maxQuantityByGroup": {"code": f"{D}:seaotter-*", "maxQuantity": 12},
          "MinDistanceToPlayer": 24, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": 3, "var": 2},
          "insideBlockCodes": cells, "companions": [f"{D}:seaotter-adult-male", f"{D}:seaotter-pup-female"], **clim}
    return {"worldgen": wg, "runtime": rt}


def tasks(sp, age):
    pup = age == "pup"
    sea = sp == "seaotter"
    land = 0.03 if not sea else 0.022           # flee speed ashore (blocks a tick at speed 1)
    water = 0.042 if not sea else 0.04
    if pup:
        land, water = land * 0.85, water * 0.8
    T = []
    if not pup:
        T.append({"code": "meleeattack", "priority": 2, "entityCodes": ["player"], "damage": 2.5 if not sea else 2, "damageTier": 0,
                  "damageType": "PiercingAttack", "slot": 1, "mincooldown": 1200, "maxcooldown": 1600, "attackDurationMs": 700,
                  "damagePlayerAtMs": 350, "animation": "attack", "animationSpeed": 1.4, "sound": "game:creature/raccoon/aggro",
                  "whenInEmotionState": "aggressiveondamage"})
        T.append({"code": "seekentity", "priority": 1.6, "entityCodes": ["player"], "seekingRange": 10, "movespeed": land,
                  "animation": "run", "animationSpeed": 1.4, "whenInEmotionState": "aggressiveondamage"})
    T.append({"code": "fleeentity", "id": "fleeswim", "priority": 1.95, "entityCodes": PREDATORS, "seekingRange": 14, "whenSwimming": True,
              "fleeDurationMs": 9000, "fleeingDistance": 24, "movespeed": water, "animation": "swimfast", "animationSpeed": 1.4,
              "whenNotInEmotionState": "aggressiveondamage"})
    # a threat ashore: to the water if it is near (pinnipedtosea), else away (fleeentity); a stray far from water walks back
    T.append({"code": "pinnipedtosea", "id": "tosea", "priority": 1.92, "seekingRange": 12 if not sea else 10, "waterRange": 24,
              "maxDistanceFromWater": 14 if not sea else 0, "executionChance": 0.25 if not sea else 0.002,
              "mincooldown": 1000, "maxcooldown": 3000, "movespeed": land, "strayMovespeed": round(land * 0.4, 4),
              "animation": "run", "animationSpeed": 1.5, "whenNotInEmotionState": "aggressiveondamage"})
    T.append({"code": "fleeentity", "id": "fleeland", "priority": 1.9, "entityCodes": PREDATORS, "seekingRange": 12, "fleeDurationMs": 7000,
              "fleeingDistance": 18, "movespeed": land, "animation": "run", "animationSpeed": 1.5, "whenNotInEmotionState": "aggressiveondamage"})
    # afloat with nobody near: swim to the nearest bank and haul out (the river otter often, the sea otter seldom)
    T.append({"code": "pinnipedhaulout", "id": "haulout", "priority": 1.5, "priorityForCancel": 1.5, "shoreRange": 12, "quietRange": 20,
              "executionChance": 0.04 if not sea else 0.003, "mincooldown": 30000 if not sea else 180000, "maxcooldown": 120000 if not sea else 900000,
              "movespeed": 0.014 if not sea else 0.01, "animation": "swim", "animationSpeed": 1.0})
    if pup:
        T.append({"code": "stayclosetoentity", "id": "staynear", "priority": 1.45, "entityCode": f"{D}:{sp}-adult-female", "maxDistance": 3 if not sea else 2,
                  "searchRange": 24, "movespeed": 0.016, "animation": "swim" if sea else "walk", "animationSpeed": 1.2})
    if sea:
        # the signature: lying on its back at the surface, long spells
        T.append({"code": "idle", "id": "floatback", "priority": 1.3, "priorityForCancel": 1.35, "whenSwimming": True, "executionChance": 0.4,
                  "minduration": 20000, "maxduration": 120000, "mincooldown": 2000, "maxcooldown": 15000, "animation": "floatback",
                  "animationSpeed": 1.0, "stopOnHurt": True})
    T.append({"code": "idle", "id": "rest", "priority": 1.3, "priorityForCancel": 1.35, "whenSwimming": False, "minduration": 20000,
              "maxduration": 90000, "mincooldown": 20000, "maxcooldown": 90000, "animation": "rest", "animationSpeed": 0.6,
              "stopOnNearbyEntityCodes": ["player"], "stopRange": 8, "stopOnHurt": True})
    T.append({"code": "idle", "id": "sleep", "priority": 1.32, "priorityForCancel": 1.35, "whenSwimming": False, "minduration": 60000,
              "maxduration": 240000, "mincooldown": 30000, "maxcooldown": 120000, "animation": "sleep", "animationSpeed": 0.5,
              "duringDayTimeFrames": [{"fromHour": 11, "toHour": 16}, {"fromHour": 1, "toHour": 4}],
              "stopOnNearbyEntityCodes": ["player"], "stopRange": 10, "stopOnHurt": True})
    T.append({"code": "idle", "id": "stand", "priority": 1.25, "priorityForCancel": 1.35, "whenSwimming": False, "minduration": 3000,
              "maxduration": 7000, "mincooldown": 9000, "maxcooldown": 40000, "animation": "stand", "animationSpeed": 0.7,
              "whenNotInEmotionState": "aggressiveondamage"})
    T.append({"code": "idle", "id": "sniff", "priority": 1.2, "priorityForCancel": 1.35, "whenSwimming": False, "minduration": 2000,
              "maxduration": 2000, "mincooldown": 8000, "maxcooldown": 30000, "animation": "sniff", "animationSpeed": 1.0})
    T.append({"code": "wander", "id": "wanderswim", "priority": 1.0, "priorityForCancel": 1.35, "whenSwimming": True,
              "animation": "swimback" if sea else "swim", "animationSpeed": 1.0, "movespeed": 0.008 if sea else 0.014,
              "maxDistanceToSpawn": 40, "wanderRangeMin": 3, "wanderRangeMax": 12})
    if not sea:
        T.append({"code": "wander", "id": "wanderland", "priority": 1.0, "priorityForCancel": 1.35, "whenSwimming": False, "animation": "walk",
                  "animationSpeed": 1.1, "movespeed": 0.011, "executionChance": 0.05, "maxDistanceToSpawn": 24, "wanderRangeMin": 3, "wanderRangeMax": 10})
    T.append({"code": "lookaround", "priority": 0.5})
    return T


def drops(sp, age):
    pup = age == "pup"
    if sp == "riverotter":
        return [{"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": 1 if pup else 2.5, "var": 0.5}},
                {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 1, "var": 0}},
                {"type": "item", "code": "game:fat", "quantity": {"avg": 0.2 if pup else 0.4, "var": 0}}]
    return [{"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": 1.2 if pup else 4, "var": 1 if not pup else 0.4}},
            {"type": "item", "code": "game:hide-raw-small" if pup else "game:hide-raw-medium", "quantity": {"avg": 1, "var": 0}},
            {"type": "item", "code": "game:fat", "quantity": {"avg": 0.3 if pup else 1, "var": 0}}]


def entity(sp, age):
    pup = age == "pup"
    sea = sp == "seaotter"
    shape = f"{sp}-{'pup' if pup else 'adult'}"
    code = lambda g: f"{sp}-{age}-{g}"
    if pup:
        size = {"*": SIZE[f"{sp}-pup"]}
    else:
        size = {f"{sp}-adult-male": SIZE[f"{sp}-adult-male"], f"{sp}-adult-female": SIZE[f"{sp}-adult-female"]}
    if sea and not pup:
        tex = {f"{sp}-adult-male": {"skin": {"base": f"{D}:entity/animal/otter/seaotter-male"}},
               f"{sp}-adult-female": {"skin": {"base": f"{D}:entity/animal/otter/seaotter-female"}}}
    else:
        tex = {"*": {"skin": {"base": f"{D}:entity/animal/otter/{sp}-{'pup' if pup else 'adult'}"}}}
    hb = {("riverotter", False): (0.6, 0.32), ("riverotter", True): (0.34, 0.2), ("seaotter", False): (0.75, 0.42), ("seaotter", True): (0.36, 0.22)}[(sp, pup)]
    hp = {("riverotter", False): 8, ("riverotter", True): 3, ("seaotter", False): 10, ("seaotter", True): 3}[(sp, pup)]
    weight = {("riverotter", False): 9, ("riverotter", True): 3, ("seaotter", False): 28, ("seaotter", True): 5}[(sp, pup)]
    snd = "pup-" if pup else ""
    pitch = {("riverotter", False): 1.35, ("riverotter", True): 1.4, ("seaotter", False): 1.1, ("seaotter", True): 1.25}[(sp, pup)]
    e = {
        "code": sp,
        "class": "EntityAgent",
        "tags": ["animal", "huntable", "adult" if not pup else "baby", "habitat-land" if not sea else "habitat-sea"],
        "habitat": "Land" if not sea else "Sea",
        "weight": weight,
        "variantgroups": [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}],
        "hitboxSize": {"x": hb[0], "y": hb[1]},
        "deadHitboxSize": {"x": hb[0], "y": round(hb[1] * 0.6, 3)},
        "eyeHeight": round(hb[1] * 0.75, 3),
        "swimmingEyeHeight": round(hb[1] * 0.6, 3),
        "knockbackResistance": 0.2 if not pup else 0.05,
        "drops": [],
        "attributes": {
            "handbook": {"groupcode": f"creaturegroup-{sp}", "trappableGroupCode": f"creaturegroup-{sp}-{{age}}"},
            "trappable": {"small": {"trapChance": 0.35 if not pup else 0.6, "trapDestroyChance": 0.2},
                          "large": {"trapChance": 0.0, "trapDestroyChance": 0.0}},
            "killedByInfoText": "deadcreature-killed",
        },
        "client": {
            "renderer": "Shape",
            "shape": {"base": f"{D}:entity/animal/otter/{shape}"},
            "texturesByType": tex,
            "sizeByType": size,
            "behaviors": [{"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251},
                          {"code": "floatupwhenstuck", "onlyWhenDead": True}, {"code": "interpolateposition"}, {"code": "harvestable"},
                          {"code": "despawn", "minPlayerDistance": 16, "belowLightLevel": 8, "minSeconds": 300, "afterDays": 21}],
            "animations": client_anims(sp),
        },
        "server": {
            "attributes": {"pathfinder": {"minTurnAnglePerSec": 160, "maxTurnAnglePerSec": 360}},
            "behaviors": [
                {"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251},
                {"code": "despawn", "minPlayerDistance": 16, "belowLightLevel": 8, "minSeconds": 300, "afterDays": 21},
                {"code": "health", "currenthealth": hp, "maxhealth": hp},
                {"code": "deaddecay", "hoursToDecay": 96, "decayedBlock": "game:carcass-tiny" if pup else "game:carcass-small"},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                {"code": "harvestable", "drops": drops(sp, age)},
            ],
        },
        "sounds": {"hurt": f"game:creature/raccoon/{snd}hurt", "death": f"game:creature/raccoon/{snd}death",
                   "idle": {"path": f"game:creature/raccoon/{snd}idle", "pitch": {"avg": pitch, "var": 0.15}}},
        "idleSoundChance": 0.02,
    }
    sb = e["server"]["behaviors"]
    if sea:
        # held at the surface (e549ffb8; vanilla lets a still Sea-habitat animal sink, run 25314). depth: how far the position
        # rides under the surface. It must keep the point 0.66 up the hitbox inside the water block or the game stops calling
        # the animal swimming and gravity takes it: adult hitbox 0.42 (0.277 up, less the water's empty top eighth = 0.152
        # minimum), pup 0.22 (0.02). Run 49981 at 0.28 floated too low; the rest of the lift is FLOAT_LIFT in make_otters.py
        sb.insert(2, {"code": "realworldassets.floatatsurface", "depth": 0.05 if pup else 0.17})
    if pup:
        sb.append({"code": "grow", "hoursToGrow": 720, "adultEntityCodes": [f"{D}:{sp}-adult-{{gender}}"]})
    sb.append({"code": "emotionstates", "states": [
        {"code": "fleeondamage", "duration": 15, "chance": 1, "slot": 2, "priority": 5, "accumType": "max"},
        {"code": "aggressiveondamage", "duration": 12, "chance": 0 if pup else (0.6 if not sea else 0.3), "slot": 2, "priority": 6, "accumType": "noaccum"},
        {"code": "alarmherdondamage", "chance": 1, "slot": 1, "priority": 1, "accumType": "max"}]})
    sb.append({"code": "taskai", "aiCreatureType": "LandCreature", "aitasks": tasks(sp, age)})
    sb.append({"code": "entitystatetags"})
    if not pup:
        e["server"]["spawnconditionsByType"] = {f"{sp}-adult-female": spawn(sp)}
    return e


def items():
    states, shapes, texs = [], {}, {}
    for sp in SPECIES:
        for age in ("adult", "pup"):
            for g in ("male", "female"):
                c = f"{sp}-{age}-{g}"
                states.append(c)
                shapes[f"creature-{c}"] = {"base": f"{D}:entity/animal/otter/{sp}-{'pup' if age == 'pup' else 'adult'}"}
                skin = f"seaotter-{g}" if sp == "seaotter" and age == "adult" else f"{sp}-{age}"
                texs[f"creature-{c}"] = f"{D}:entity/animal/otter/{skin}"
    gui, hand = {}, {}
    for sp in SPECIES:
        for age, k in (("pup", 3.6), ("adult", 1.9)):
            gui[f"creature-{sp}-{age}-*"] = {"rotate": True, "translation": {"x": 1, "y": 0, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                             "origin": {"x": 0.5, "y": 0.15, "z": 0.5}, "scale": k}
            hand[f"creature-{sp}-{age}-*"] = {"translation": {"x": -1.3, "y": -0.8, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156},
                                              "scale": round(k * 0.38, 2)}
    write_creature_item("otter", states, shapes, texs, gui, hand)
    # the helper's held pose keys are for "baby" codes; ours are pups
    p = WC / "itemtypes" / "creature" / "creature-otter.json"
    item = json.loads(p.read_text(encoding="utf-8"))
    item["heldTpIdleAnimationByType"] = {"*-pup-*": "holdbothhands", "*": "holdunderarm"}
    dump(item, p)


def lang():
    k = {}
    for sp in SPECIES:
        nm = NAMES[sp]
        for age in ("adult", "pup"):
            for g in ("male", "female"):
                c = f"{sp}-{age}-{g}"
                an = nm if age == "adult" else nm + " pup"
                k[f"item-creature-{c}"] = f"{an} ({g})"
                k[f"item-dead-creature-{c}"] = f"Dead {an[0].lower() + an[1:]} ({g})"
                k[f"deathmsg-{c.replace('-', '')}-1"] = "Player {0} was bitten by a " + SHORT[sp] + "."
        k[f"itemdesc-creature-{sp}-*"] = ("Long, sleek and playful, in rivers, lakes and quiet bays. It hunts fish and slides down muddy banks." if sp == "riverotter" else
                                                 "Floats on its back among the kelp and cracks shells on its chest. Back along the whole coast, now that nobody hunts it for its fur.")
        for key, val in ((f"creaturegroup-{sp}", nm), (f"creaturegroup-{sp}-adult", "Adult " + SHORT[sp]),
                         (f"creaturegroup-{sp}-pup", nm + " pup")):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{sp}-*"] = "a " + SHORT[sp]
    update_lang(k, part="otters")


if __name__ == "__main__":
    for sp in SPECIES:
        for age in ("adult", "pup"):
            dump(entity(sp, age), WC / "entities" / "animal" / f"{sp}-{age}.json")
    items()
    lang()
    print("sizes", SIZE)
    print("otters done; run tools/assets/merge_lang.py")
