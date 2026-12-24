"""Entities, creature items and names of the North American porcupine (vanilla AI tasks only), on the frame of our badger entity; the tasks are
written here. Run after make_porcupine.py, then tools/assets/merge_lang.py for a local en.json.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_porcupine_entity.py

What it does when something comes close: within 3 blocks it turns away and waddles off with its quills up (`bristlewalk`, a slow fleeentity);
within 1.2 it strikes with the tail (`attack`), animals and players alike; hurt, it trots off a little faster. It never follows or hunts.
"""
import copy
import json

from make_mustelids_lib import WC, dump, find_behavior, tasks, update_lang, write_creature_item

ENT = WC / "entities" / "animal"
D = "realworldassets:"
WHO = "porcupine"
PREDATORS = ["wolf-*", "bear-*", "hyena-*", "cougar-*", "caninae-*", "felinae-*", "coyote-*", "wolverine-*", "fisher-*", "badger-*", "lynx-*", "bobcat-*"]
FOES = ["player"] + PREDATORS
CLIMATE = dict(minTemp=-8, maxTemp=17, minRain=0.12, maxRain=1, minForest=0.1, maxForest=1)


def idle(anim, prio, ms, cool, stop, cancel=1.35, **more):
    return {"code": "idle", "id": anim.lower(), "priority": prio, "priorityForCancel": cancel, "minduration": ms[0], "maxduration": ms[1], "mincooldown": cool[0], "maxcooldown": cool[1],
            "animation": anim, "stopOnNearbyEntityCodes": stop, "stopRange": 4, "stopOnHurt": True, **more}


def ai(baby):
    flee = {"code": "fleeentity", "entityCodes": FOES, "fleeDurationMs": 5000}
    t = []
    if not baby:
        # damage at the moment the tail lands (frame 16 of 42 at 30 a second, a little faster than drawn)
        t.append({"code": "meleeattack", "id": "tailstrike", "entityCodes": FOES, "priority": 3, "damage": 2.5, "damageTier": 1, "damageType": "PiercingAttack", "slot": 1,
                  "minDist": 1.2, "minVerDist": 1, "attackRange": 2, "mincooldown": 2500, "maxcooldown": 4000, "attackDurationMs": 1150, "damagePlayerAtMs": 450, "knockbackStrength": 0.4,
                  "animation": "Attack", "animationSpeed": 1.2, "sound": "game:creature/raccoon/aggro"})
    t += [{**flee, "id": "trotoff", "priority": 2.2, "movespeed": 0.016 if not baby else 0.02, "seekingRange": 8, "fleeingDistance": 12, "animation": "Run", "animationSpeed": 1.3, "whenInEmotionState": "fleeondamage"},
          {**flee, "id": "bristleoff", "priority": 2, "movespeed": 0.007, "seekingRange": 3, "fleeingDistance": 5, "animation": "Bristlewalk", "animationSpeed": 1.3},
          {"code": "getoutofwater", "id": "getoutofwater", "priority": 1.4, "movespeed": 0.012, "animation": "Walk", "animationSpeed": 2},
          idle("Sleep", 1.38, (200000, 800000), (10000, 30000), FOES, 1.38, duringDayTimeFrames=[{"fromHour": 8, "toHour": 17}])]
    if baby:
        t.append({"code": "stayclosetoentity", "id": "staywithmother", "priority": 1.3, "entityCode": f"{WHO}-adult-female", "movespeed": 0.011, "animationSpeed": 1.6, "maxDistance": 5,
                  "searchRange": 20, "animation": "Walk"})
    t += [{"code": "seekfoodandeat", "id": "seekfoodandeat", "priority": 1.25, "movespeed": 0.006, "eatTime": 3, "eatLooseItems": True, "animation": "Walk", "animationSpeed": 1.2, "eatAnimation": "eat",
           "eatAnimationLooseItems": "eat", "mincooldownHours": 2, "maxcooldownHours": 8},
          idle("Eat", 1.22, (5000, 14000), (12000, 50000), FOES),
          idle("Sniff", 1.2, (2400, 2400), (8000, 30000), FOES),
          idle("Sit", 1.1, (9000, 26000), (15000, 80000), FOES, 1.28),
          {"code": "wander", "id": "wander", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": 0.005, "animation": "Walk", "maxDistanceToSpawn": 24, "preferredLightLevel": 10},
          {"code": "lookaround", "id": "lookaround", "priority": 0.5}]
    if not baby:                        # quills up on the spot, without a cause it can see: rare; also what /entity cmd starttask defend plays
        t.append(idle("Defend", 0.8, (3000, 5000), (240000, 600000), [], 1.35))
    return t


def entity(baby):
    age = "baby" if baby else "adult"
    e = json.loads((ENT / f"badger-{age}.json").read_text(encoding="utf-8").replace("badger", WHO))
    e["tags"] = [t for t in e["tags"] if t != "predator"]
    e["weight"] = 1.5 if baby else 9
    x, y = (0.32, 0.26) if baby else (0.62, 0.48)
    e.pop("hitboxSize", None), e.pop("hitboxSizeByType", None)
    if baby:
        e["hitboxSize"] = {"x": x, "y": y}
    else:
        e["hitboxSizeByType"] = {"*-female": {"x": 0.57, "y": 0.44}, "*": {"x": x, "y": y}}
    e["deadHitboxSize"] = {"x": x, "y": round(y * 0.6, 2)}
    e["eyeHeight"] = round(y * 0.55, 2)
    a = e["attributes"]
    a["biorealm"] = ["pacific nearctic", "atlantic nearctic"]
    a["creatureDiet"] = {"foodCategories": ["Vegetable", "Fruit"], "weightedFoodTags": [{"weight": 0.5, "code": "nibbleCrop"}, {"weight": 1, "code": "tastyvegetable"}, {"weight": 1, "code": "fruit"}, {"weight": 0.2, "code": "cassava"}]}
    c = e["client"]
    c["sizeByType"] = {"*-female": round((0.4 if baby else 0.75) * 0.92, 3), "*": 0.4 if baby else 0.75}
    L = [q for q in c["animations"] if q["code"] not in ("dig", "lie")]
    for code in ("defend", "bristlewalk"):
        L.append({"code": code, "animation": code, "easeInSpeed": 6, "easeOutSpeed": 4, "blendMode": "Average"})
    c["animations"] = L
    h = find_behavior(e, "server", "health")
    h["currenthealth"] = h["maxhealth"] = 3 if baby else 9
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = "game:carcass-tiny" if baby else "game:carcass-small"
    item = lambda code, avg, var: {"type": "item", "code": code, "quantity": {"avg": avg, "var": var}}  # noqa: E731
    find_behavior(e, "server", "harvestable")["drops"] = [item("game:bushmeat-raw", 0.4, 0.15)] if baby else [
        item("game:bushmeat-raw", 1.75, 0.25), item("game:hide-raw-small", 0.5, 0.5), item("game:fat", 0.5, 0)]
    find_behavior(e, "server", "emotionstates")["states"] = [{"code": "fleeondamage", "duration": 12, "chance": 1, "slot": 0, "priority": 1, "accumType": "max"},
                                                             {"code": "saturated", "duration": 1200, "chance": 1, "slot": 0, "priority": 1, "accumType": "sum"}]
    tasks(e)[:] = ai(baby)
    if baby:
        find_behavior(e, "server", "grow")["hoursToGrow"] = 720
    else:
        m = find_behavior(e, "server", "multiply")
        m.update(spawnQuantityMin=1, spawnQuantityMax=1)                                # one young at a time
        for g, q in e["server"]["spawnconditionsByType"]["*-adult-male"].items():
            q.update(CLIMATE)
            q["companions"] = [f"{D}{WHO}-adult-female", f"{D}{WHO}-baby-male", f"{D}{WHO}-baby-female"]
            if g == "runtime":
                q["group"] = "neutral"
    e["sounds"] = {"hurt": "game:creature/raccoon/hurt", "death": "game:creature/raccoon/death", "idle": {"path": "game:creature/raccoon/idle", "pitch": {"avg": 0.85, "var": 0.1}}}
    return e


def main():
    lang, states, shapes, tex, gui, hand = {}, [], {}, {}, {}, {}
    item = json.loads((WC / "itemtypes/creature/creature-badger.json").read_text(encoding="utf-8"))
    for baby in (False, True):
        age = "baby" if baby else "adult"
        dump(entity(baby), ENT / f"{WHO}-{age}.json")
        for sex in ("male", "female"):
            st, code = f"{WHO}-{age}-{sex}", f"creature-{WHO}-{age}-{sex}"
            states.append(st)
            shapes[code], tex[code] = {"base": f"{D}entity/animal/{WHO}/{age}"}, f"{D}entity/animal/{WHO}/{age}"
            old = f"creature-badger-{age}-{sex}"
            gui[code], hand[code] = copy.deepcopy(item["guiTransformByType"][old]), copy.deepcopy(item["tpHandTransformByType"][old])
            gui[code]["scale"] = 3.2 if baby else 2.1
            young = " porcupette" if baby else " porcupine"
            lang[f"item-{code}"] = f"North American{young} ({sex})"
            lang[f"item-dead-{code}"] = f"Dead North American{young} ({sex})"
            lang[f"deathmsg-{WHO}{age}{sex}-1"] = "Player {0} came too close to a porcupine's tail."
    lang[f"itemdesc-creature-{WHO}-*"] = "A slow, near-sighted forest animal that lives on bark, buds and grass. It does not run: it turns its back, raises its quills and strikes with the tail."
    for p in ("", "game:"):
        lang[f"{p}creaturegroup-{WHO}"] = "North American porcupine"
        lang[f"{p}creaturegroup-{WHO}-adult"] = "Adult North American porcupine"
        lang[f"{p}creaturegroup-{WHO}-baby"] = "North American porcupette"
    lang[f"prefixandcreature-{WHO}-*"] = "a North American porcupine"
    write_creature_item(WHO, states, shapes, tex, gui, hand)
    update_lang(lang, WHO)


if __name__ == "__main__":
    main()
