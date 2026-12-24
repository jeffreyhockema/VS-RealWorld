"""Entities, creature items and names of the California ground squirrel, the American beaver and the mountain beaver
(make_rodents.py runs this after the shapes and skins).

Built on vanilla's hare entity (behaviours, emotion states, multiply and grow, the hare's diet) with each animal's own AI list:
    groundsquirrel   the hare's AI, diurnal (asleep 20:00-06:00, in its burrow), an "alert" idle (bolt upright, a chirp: the hare's
                     squeak pitched high), digs and eats with the hare's dig animations; flees predators fast
    beaver           the raccoon's rig and gait; spawns in fresh water (lakes, Real World rivers; not rapids or the sea) and stays
                     by it (wander leashed to the spawn spot: 10 blocks ashore, 24 afloat); swims (its own animation), flees a
                     threat and slaps the water as it goes (the vanilla splash sound); bites back when hurt (aggressiveondamage
                     0.4), mostly crepuscular (naps 10:00-15:00); no dam or lodge building (rodents-r1.md, proposals)
    mountainbeaver   the raccoon's rig; solitary, slow, in wet forest; naps by day, flees, bites back now and then
Drops are vanilla items only (red meat, small or medium raw hide, fat); sounds are vanilla's (hare, raccoon, water splash).
"""
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_rodents_shape import SIZE  # noqa: E402
from make_coyote_cougar_lib import WC, DOMAIN, vanilla_entity, game_paths, find_behavior, dump, write_creature_item  # noqa: E402
from foes import foes  # noqa: E402

D = DOMAIN
PREDATORS = ["player", "wolf-*", "fox-*", "hyena-*", "bear-*", "coyote-*", "cougar-*", "lynx-*", "bobcat-*"]
# per kind: real weight kg, hitbox (x, y), eye height, size (adult, young), health (adult, young)
REAL = {
    "groundsquirrel": dict(kg=(0.55, 0.12), hit=((0.3, 0.24), (0.2, 0.16)), eye=(0.14, 0.1), hp=(2.5, 1.0)),
    "beaver": dict(kg=(20, 3), hit=((0.75, 0.48), (0.45, 0.3)), eye=(0.34, 0.22), hp=(12, 4)),
    "mountainbeaver": dict(kg=(1.0, 0.25), hit=((0.42, 0.26), (0.28, 0.18)), eye=(0.17, 0.12), hp=(3, 1.2)),
}
NAMES = {"groundsquirrel": ("California ground squirrel", "California ground squirrel pup"),
         "beaver": ("American beaver", "American beaver kit"),
         "mountainbeaver": ("Mountain beaver", "Mountain beaver kit")}
FRESH_WATER = ["game:water-still-7", "realworld:riverwater-*"]


def shape_ref(kind, age):
    return f"{D}:entity/animal/rodent/{kind}-{age}"


def anim(code, **kw):
    a = {"code": code, "animation": code}
    a.update(kw)
    return a


def client_anims(kind):
    a = [anim("hurt", animationSpeed=2.2, weight=10, blendMode="AddAverage"),
         anim("die", animation="death", animationSpeed=1.25, weight=10, blendMode="Average", triggeredBy={"onControls": ["dead"]}),
         anim("idle", blendMode="AddAverage", easeOutSpeed=4, triggeredBy={"defaultAnim": True}),
         anim("sleep", easeInSpeed=4, easeOutSpeed=4, blendMode="Average"),
         anim("sit", easeInSpeed=4, easeOutSpeed=4, blendMode="Average")]
    if kind == "groundsquirrel":
        a += [anim("dig", animationSpeed=1), anim("longdig", animationSpeed=1),
              anim("alert", easeInSpeed=6, easeOutSpeed=5, blendMode="Average", weight=1.2)]
    else:
        a += [anim("walk", weight=5), anim("eat", easeInSpeed=3, easeOutSpeed=3), anim("gather", easeInSpeed=3, easeOutSpeed=3)]
    if kind == "beaver":
        a += [anim("swim", supressDefaultAnimation=True, blendMode="Average", easeOutSpeed=6),
              # afloat and idle (the otters' pattern): the low paddling pose, not the standing idle, while it holds at the surface
              anim("swimidle", supressDefaultAnimation=True, blendMode="Average", easeInSpeed=3, easeOutSpeed=3, weight=1.3,
                   triggeredBy={"onControls": ["idle", "swim"], "matchExact": True})]
    return a


def idle(priority, anim_code, dmin, dmax, cmin, cmax, cancel=1.35, **kw):
    t = {"code": "idle", "priority": priority, "priorityForCancel": cancel, "minduration": dmin, "maxduration": dmax,
         "mincooldown": cmin, "maxcooldown": cmax, "animation": anim_code}
    t.update(kw)
    return t


def ai(kind, age):
    young = age == "baby"
    near = foes(kind, age, PREDATORS) if kind == "groundsquirrel" else PREDATORS
    stay = ({"code": "stayclosetoentity", "priority": 1.42, "entityCode": f"{kind}-adult-female", "movespeed": 0.02 if kind != "beaver" else 0.012,
             "animationSpeed": 2.5, "maxDistance": 3, "searchRange": 20, "animation": "Run" if kind == "groundsquirrel" else "Walk"} if young else
            {"code": "stayclosetoentity", "enabledByType": {"*-adult-female": True, "*": False}, "priority": 1.4,
             "entityCode": f"{kind}-adult-male", "movespeed": 0.02 if kind != "beaver" else 0.012, "animationSpeed": 2.5,
             "maxDistance": 6, "searchRange": 25, "animation": "Run" if kind == "groundsquirrel" else "Walk"})
    sleepers = [{"fromHour": 20, "toHour": 24}, {"fromHour": 0, "toHour": 6}] if kind == "groundsquirrel" else [{"fromHour": 10, "toHour": 15}]
    sleep = idle(1.38, "Sleep", 200000, 800000, 10000, 30000, cancel=1.38, whenNotInEmotionState="aggressiveondamage",
                 duringDayTimeFrames=sleepers, stopOnNearbyEntityCodes=near, stopRange=8, stopOnHurt=True)
    if kind == "groundsquirrel":
        flee_speed = 0.05 if not young else 0.04
        return [
            {"code": "fleeentity", "entityCodes": near, "priority": 2, "movespeed": flee_speed, "seekingRange": 14,
             "instafleeOnDamageChance": 1, "animation": "Run", "animationSpeed": 2.2},
            stay,
            {"code": "getoutofwater", "priority": 1.4, "movespeed": 0.015, "animation": "Walk", "animationSpeed": 2.2},
            sleep,
            # the sentinel: bolt upright, look round, a sharp chirp
            idle(1.3, "alert", 2500, 7000, 8000, 30000, sound="game:creature/hare-idle", soundRange=24,
                 stopOnNearbyEntityCodes=["player"], stopRange=4, id="alert"),
            {"code": "seekfoodandeat", "movespeed": 0.012, "priority": 1.25, "eatTime": 2.3, "eatLooseItems": True,
             "animationSpeed": 1.4, "animation": "Walk", "eatAnimation": "longdig", "mincooldownHours": 1, "maxcooldownHours": 4},
            idle(1.2, "Sniff", 2500, 2500, 6000, 20000, animationSpeed=1.25),
            idle(1.1, "Dig", 2500, 2500, 8000, 25000),
            idle(1.1, "longDig", 2500, 2500, 15000, 50000),
            idle(1.1, "Idle", 1000, 3000, 2000, 30000, cancel=1.2),
            {"code": "wander", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": 0.012, "animation": "Walk",
             "animationSpeed": 1.3, "preferredLightLevel": 20, "maxDistanceToSpawn": 40},
            idle(0.9, "Sit", 5000, 30000, 2000, 120000, cancel=1.28, id="sit"),
            {"code": "lookaround", "priority": 0.5},
        ]
    if kind == "beaver":
        t = []
        if not young:
            t += [
                {"code": "meleeattack", "entityCodes": ["player"], "priority": 3, "damage": 3, "damageTier": 1, "slot": 1,
                 "mincooldown": 1500, "maxcooldown": 1500, "attackDurationMs": 800, "damagePlayerAtMs": 450, "animation": "Attack",
                 "animationSpeed": 2.0, "whenInEmotionState": "aggressiveondamage"},
                {"code": "seekentity", "entityCodes": ["player"], "priority": 2.5, "movespeed": 0.025, "seekingRange": 10,
                 "animation": "Run", "animationSpeed": 1.6, "sound": "game:creature/raccoon/aggro", "whenInEmotionState": "aggressiveondamage"},
            ]
        t += [
            # afloat: away fast, and the tail slap that warns the colony (the vanilla splash)
            {"code": "fleeentity", "id": "fleeswim", "entityCodes": PREDATORS, "priority": 2.05, "movespeed": 0.04, "seekingRange": 14,
             "whenSwimming": True, "fleeDurationMs": 8000, "fleeingDistance": 20, "animation": "swim", "animationSpeed": 1.8,
             "sound": "game:environment/mediumsplash", "soundRange": 32},
            {"code": "fleeentity", "id": "fleeland", "entityCodes": PREDATORS, "priority": 2, "movespeed": 0.03, "seekingRange": 12,
             "fleeDurationMs": 6000, "fleeingDistance": 14, "animation": "Run", "animationSpeed": 1.6, "whenNotInEmotionState": "aggressiveondamage"},
            stay,
            dict(sleep, whenSwimming=False),
            {"code": "seekfoodandeat", "movespeed": 0.01, "priority": 1.25, "eatTime": 3, "eatLooseItems": True, "animationSpeed": 1.4,
             "animation": "Walk", "eatAnimation": "gather", "eatAnimationLooseItems": "eat", "mincooldownHours": 2, "maxcooldownHours": 6},
            # sitting up on the tail to gnaw a stick, sniffing, grooming
            idle(1.22, "eat", 4000, 9000, 12000, 50000, whenSwimming=False),
            idle(1.2, "Sniff", 2500, 2500, 6000, 20000, animationSpeed=1.1, whenSwimming=False),
            idle(1.15, "Sit", 6000, 25000, 15000, 90000, cancel=1.28, whenSwimming=False, id="sit"),
            {"code": "wander", "id": "wanderswim", "priority": 1.05, "priorityForCancel": 1.35, "whenSwimming": True, "movespeed": 0.012,
             "animation": "swim", "animationSpeed": 1.0, "maxDistanceToSpawn": 24, "wanderRangeMin": 3, "wanderRangeMax": 12},
            {"code": "wander", "id": "wanderland", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": 0.008, "animation": "Walk",
             "animationSpeed": 1.6, "maxDistanceToSpawn": 10, "wanderRangeMin": 2, "wanderRangeMax": 6},
            {"code": "lookaround", "priority": 0.5},
        ]
        return t
    # mountain beaver
    t = []
    if not young:
        t += [{"code": "meleeattack", "entityCodes": ["player"], "priority": 3, "damage": 1.5, "damageTier": 0, "slot": 1,
               "mincooldown": 1500, "maxcooldown": 1500, "attackDurationMs": 800, "damagePlayerAtMs": 450, "animation": "Attack",
               "animationSpeed": 2.2, "whenInEmotionState": "aggressiveondamage"},
              {"code": "seekentity", "entityCodes": ["player"], "priority": 2.5, "movespeed": 0.022, "seekingRange": 6,
               "animation": "Run", "animationSpeed": 1.8, "sound": "game:creature/raccoon/aggro", "whenInEmotionState": "aggressiveondamage"}]
    t += [
        {"code": "fleeentity", "entityCodes": PREDATORS, "priority": 2, "movespeed": 0.03, "seekingRange": 10, "fleeDurationMs": 6000,
         "fleeingDistance": 12, "animation": "Run", "animationSpeed": 2.0, "whenNotInEmotionState": "aggressiveondamage"},
        stay,
        {"code": "getoutofwater", "priority": 1.4, "movespeed": 0.015, "animation": "Walk", "animationSpeed": 2.2},
        sleep,
        {"code": "seekfoodandeat", "movespeed": 0.009, "priority": 1.25, "eatTime": 3, "eatLooseItems": True, "animationSpeed": 1.6,
         "animation": "Walk", "eatAnimation": "gather", "eatAnimationLooseItems": "eat", "mincooldownHours": 1, "maxcooldownHours": 4},
        idle(1.22, "eat", 3000, 7000, 12000, 50000),
        idle(1.2, "Sniff", 2500, 2500, 6000, 20000, animationSpeed=1.2),
        {"code": "wander", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": 0.008, "animation": "Walk", "animationSpeed": 1.8,
         "preferredLightLevel": 12, "maxDistanceToSpawn": 20},
        idle(0.9, "Sit", 5000, 20000, 4000, 120000, cancel=1.28, id="sit"),
        {"code": "lookaround", "priority": 0.5},
    ]
    return t


def spawn(kind):
    """Only the adult male carries spawn conditions (the group's leader; the female and young come as companions). Heights and
    climate here are placeholders: Wildlife.Own (the coordinator's) sets them in real metres (rodents-r1.md)."""
    comp = [f"{D}:{kind}-adult-female", f"{D}:{kind}-baby-male", f"{D}:{kind}-baby-female"]
    if kind == "groundsquirrel":
        tries, chance, cap, grp = 0.08, 0.0006, 6, (3, 2)
        clim = {"minTemp": 2, "maxTemp": 24, "minRain": 0.08, "maxRain": 0.75, "maxForest": 0.45, "minY": 0.95, "maxY": 99}
        inside = ["game:air", "game:tallgrass-*", "game:snowlayer-1"]
    elif kind == "beaver":
        tries, chance, cap, grp = 0.05, 0.0004, 4, (2, 1)
        clim = {"minTemp": -12, "maxTemp": 24, "minRain": 0.12, "maxRain": 1, "maxForest": 1, "minY": 0.8, "maxY": 99}
        # spawned in fresh water (as vanilla's fish: the riverbed or lake bed, then it floats up): a beaver lives where water is
        inside = FRESH_WATER
    else:
        tries, chance, cap, grp = 0.05, 0.0004, 3, (1.5, 0.5)
        comp = [f"{D}:{kind}-adult-female"]
        clim = {"minTemp": 0, "maxTemp": 17, "minRain": 0.45, "maxRain": 1, "minForest": 0.3, "maxForest": 1, "minY": 0.95, "maxY": 99}
        inside = ["game:air", "game:tallgrass-*", "game:snowlayer-1"]
    wg = {"TriesPerChunk": {"avg": tries, "var": 0}, "tryOnlySurface": True,
          "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]}, "insideBlockCodes": inside, "companions": comp, **clim}
    rt = {"group": "neutral", "chance": chance, "maxQuantity": cap, "maxQuantityByGroup": {"code": f"{D}:{kind}-*", "maxQuantity": cap * 3},
          "MinDistanceToPlayer": 20, "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]},
          "insideBlockCodes": inside, "companions": comp, **clim}
    return {"worldgen": wg, "runtime": rt}


def base(age):
    e = game_paths(vanilla_entity("hare-" + age))
    e["server"].pop("spawnconditionsByType", None)
    e["server"].pop("spawnconditions", None)
    return e


def entity(kind, age):
    young = age == "baby"
    r = REAL[kind]
    i = 1 if young else 0
    e = base(age)
    e["code"] = kind
    e["tags"] = ["animal", "huntable", age, "habitat-land"] if kind != "beaver" else ["animal", "huntable", age, "habitat-land", "habitat-water"]
    e["variantgroups"] = [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    e["weight"] = r["kg"][i]
    e["hitboxSize"] = {"x": r["hit"][i][0], "y": r["hit"][i][1]}
    e["deadHitboxSize"] = {"x": r["hit"][i][0], "y": round(r["hit"][i][1] * 0.6, 2)}
    e["eyeHeight"] = r["eye"][i]
    if kind == "beaver":
        e["swimmingEyeHeight"] = round(r["eye"][i] * 0.55, 2)
        e["knockbackResistance"] = 0.3 if not young else 0.1
    grp = "creaturegroup-" + kind
    a = e["attributes"]
    a["handbook"] = {"groupcode": grp, "trappableGroupCode": f"{grp}-{{age}}"}
    if kind == "beaver" and not young:
        a["trappable"] = {"small": {"trapChance": 0.0, "trapDestroyChance": 0.6}, "large": {"trapChance": 0.5, "trapDestroyChance": 0.02}}
    else:
        a["trappable"] = {"small": {"trapChance": 0.55 if not young else 0.7, "trapDestroyChance": 0.01}}
    # diet: the hare's (greens, crops); beavers too eat bark and water plants, which vanilla has no food tag for
    c = e["client"]
    for key in ("shape", "shapeByType", "texture", "textureByType", "textures", "texturesByType"):
        c.pop(key, None)  # the hare's per-gender shapeByType would win over "shape"
    c["shape"] = {"base": shape_ref(kind, age)}
    c["textures"] = {"skin": {"base": shape_ref(kind, age)}}
    c["size"] = SIZE[kind][i]
    c.pop("sizeGrowthFactor", None)
    c["animations"] = client_anims(kind)
    for side in ("client", "server"):
        e[side]["behaviors"] = [b for b in e[side]["behaviors"] if b["code"] not in ("ropetieable",)]
    if kind == "beaver":
        # held at the surface (realworldassets.floatatsurface, proven on the sea otter in run 52257: vanilla lets a still
        # animal sink). depth: how far the position rides under the surface. It must keep the point 0.66 up the hitbox in
        # the water block, or the game stops calling it swimming and gravity takes it: adult hitbox 0.48 (0.317 up, less the
        # water's empty top eighth = 0.192 minimum), kit 0.3 (0.073). With SWIM_LIFT 0.6 voxels in the swim poses the adult's
        # eye rides about 0.05 over the water, the top of its back 0.19; the kit's 0.05 and 0.14.
        sb = e["server"]["behaviors"]
        at = next(j for j, b in enumerate(sb) if b["code"] == "controlledphysics") + 1
        sb.insert(at, {"code": "realworldassets.floatatsurface", "depth": 0.09 if young else 0.21})
    find_behavior(e, "server", "health").update({"currenthealth": r["hp"][i], "maxhealth": r["hp"][i]})
    big = kind == "beaver" and not young
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-medium" if big else ("game:carcass-small" if kind == "beaver" else "game:carcass-tiny")
    drops = {
        "groundsquirrel": [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 0.8, "var": 0.3}},
                           {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 0.25, "var": 0}}],
        "beaver": [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 5, "var": 1}},
                   {"type": "item", "code": "game:hide-raw-medium", "quantity": {"avg": 1, "var": 0}},
                   {"type": "item", "code": "game:fat", "quantity": {"avg": 1.5, "var": 0.5}}],
        "mountainbeaver": [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": 1.2, "var": 0.3}},
                           {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": 0.6, "var": 0}}],
    }[kind]
    if young:
        drops = [{"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": {"groundsquirrel": 0.2, "beaver": 1.5, "mountainbeaver": 0.3}[kind], "var": 0.1}}]
    find_behavior(e, "server", "harvestable")["drops"] = drops
    # emotion states: all flee when hurt; the beavers may turn and bite instead
    try:
        emo = find_behavior(e, "server", "emotionstates")
    except KeyError:
        emo = {"code": "emotionstates", "states": [{"code": "fleeondamage", "duration": 10, "chance": 1, "slot": 0, "priority": 1, "accumType": "max"}]}
        bh = e["server"]["behaviors"]
        bh.insert(next(i for i, x in enumerate(bh) if x["code"] == "taskai"), emo)
    emo["states"] = [s for s in emo["states"] if s["code"] != "aggressiveondamage"]
    if kind != "groundsquirrel" and not young:
        emo["states"].insert(0, {"code": "aggressiveondamage", "duration": 6, "chance": 0.4 if kind == "beaver" else 0.25, "slot": 0,
                                 "priority": 2, "accumType": "noaccum"})
    ta = find_behavior(e, "server", "taskai")
    ta["aitasks"] = ai(kind, age)
    if young:
        find_behavior(e, "server", "grow").update({"hoursToGrow": {"groundsquirrel": 480, "beaver": 1440, "mountainbeaver": 600}[kind],
                                                   "adultEntityCodes": [f"{D}:{kind}-adult-{{gender}}"]})
    else:
        m = find_behavior(e, "server", "multiply")
        m["spawnEntityCodes"] = [{"code": f"{D}:{kind}-baby-male"}, {"code": f"{D}:{kind}-baby-female"}]
        m["requiresNearbyEntityCode"] = f"{D}:{kind}-adult-male"
        m["requiresNearbyEntityRange"] = 12
        m["spawnQuantityMin"], m["spawnQuantityMax"] = {"groundsquirrel": (3, 6), "beaver": (2, 4), "mountainbeaver": (2, 3)}[kind]
        m["pregnancyDays"] = {"groundsquirrel": 10, "beaver": 18, "mountainbeaver": 12}[kind]
        m["multiplyCooldownDaysMin"], m["multiplyCooldownDaysMax"] = {"groundsquirrel": (20, 40), "beaver": (60, 100), "mountainbeaver": (60, 100)}[kind]
        m["growthCapEntityCodes"] = [f"{D}:{kind}-{k}" for k in ("adult-male", "adult-female", "baby-male", "baby-female")]
        m["growthCapQuantity"] = {"groundsquirrel": 12, "beaver": 6, "mountainbeaver": 4}[kind]
        e["server"]["spawnconditionsByType"] = {"*-adult-male": spawn(kind), "*": None}
    if young:
        e["server"].pop("spawnconditionsByType", None)
    snd = {
        "groundsquirrel": {"hurt": "game:creature/hare-hurt", "death": "game:creature/hare-hurt",
                           "idle": {"path": "game:creature/hare-idle", "pitch": {"avg": 1.9, "var": 0.15}}},
        "beaver": {"hurt": "game:creature/raccoon/hurt", "death": "game:creature/raccoon/death",
                   "idle": {"path": "game:creature/raccoon/idle", "pitch": {"avg": 0.7, "var": 0.1}}},
        "mountainbeaver": {"hurt": "game:creature/raccoon/hurt", "death": "game:creature/raccoon/death",
                           "idle": {"path": "game:creature/raccoon/idle", "pitch": {"avg": 1.3, "var": 0.15}}},
    }[kind]
    if young:
        snd = copy.deepcopy(snd)
        if kind != "groundsquirrel":
            snd = {"hurt": "game:creature/raccoon/pup-hurt", "death": "game:creature/raccoon/pup-death",
                   "idle": {"path": "game:creature/raccoon/pup-idle", "pitch": {"avg": 0.9 if kind == "beaver" else 1.2, "var": 0.1}}}
    e["sounds"] = snd
    e["idleSoundChance"] = {"groundsquirrel": 0.03, "beaver": 0.006, "mountainbeaver": 0.008}[kind]
    return e


def items():
    for kind in ("groundsquirrel", "beaver", "mountainbeaver"):
        states, shape_by, tex_by = [], {}, {}
        for age in ("adult", "baby"):
            for g in ("male", "female"):
                code = f"{kind}-{age}-{g}"
                states.append(code)
                shape_by[f"creature-{code}"] = {"base": shape_ref(kind, age)}
                tex_by[f"creature-{code}"] = shape_ref(kind, age)
        size = {"groundsquirrel": 4.0, "beaver": 1.6, "mountainbeaver": 3.6}[kind]
        gui = {f"creature-{kind}-*": {"rotate": True, "translation": {"x": 1, "y": 0, "z": 0}, "rotation": {"x": 4, "y": -59, "z": -180},
                                      "origin": {"x": 0.5, "y": 0.2, "z": 0.5}, "scale": size}}
        hand = {f"creature-{kind}-*": {"translation": {"x": -1.3, "y": -0.8, "z": -0.7}, "rotation": {"x": -180, "y": 0, "z": -156},
                                       "scale": round(size * 0.4, 2)}}
        write_creature_item(kind, states, shape_by, tex_by, gui, hand)


def lang():
    k = {}
    for kind, (adult, young) in NAMES.items():
        for age, nm in (("adult", adult), ("baby", young)):
            for g in ("male", "female"):
                code = f"{kind}-{age}-{g}"
                k[f"item-creature-{code}"] = f"{nm} ({g})"
                k[f"item-dead-creature-{code}"] = f"Dead {nm[0].lower() + nm[1:]} ({g})"
                k[f"deathmsg-{code.replace('-', '')}-1"] = "Player {0} was bitten by " + ("a beaver." if kind == "beaver" else
                                                                                           "a mountain beaver." if kind == "mountainbeaver" else "a ground squirrel.")
        k[f"itemdesc-creature-{kind}-*"] = {
            "groundsquirrel": "Sits bolt upright at its burrow mouth and chirps at anything that moves.",
            "beaver": "A big, slow rodent of rivers and ponds. Slaps the water with its tail when alarmed.",
            "mountainbeaver": "Not a beaver at all: a stocky, nearly tailless burrower of the wet coastal forests, older than any other living rodent family.",
        }[kind]
        for key, val in ((f"creaturegroup-{kind}", adult), (f"creaturegroup-{kind}-adult", adult), (f"creaturegroup-{kind}-baby", young)):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{kind}-*"] = {"groundsquirrel": "a ground squirrel", "beaver": "a beaver", "mountainbeaver": "a mountain beaver"}[kind]
    p = WC / "lang" / "parts" / "rodents.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    import json
    p.write_text(json.dumps(k, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_all():
    for kind in ("groundsquirrel", "beaver", "mountainbeaver"):
        for age in ("adult", "baby"):
            dump(entity(kind, age), WC / "entities" / "animal" / f"{kind}-{age}.json")
    items()
    lang()
    print("rodents: entities, items and lang/parts/rodents.json written; run tools/assets/merge_lang.py")


if __name__ == "__main__":
    write_all()
