"""Entities, creature items and names of the American badger and the ringtail, from our own wolverine and marten entities (vanilla AI
tasks only). Run after make_badger.py and make_badger_ringtail.py, then tools/assets/merge_lang.py for a local en.json.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_badger_entity.py
"""
import copy
import json

from make_mustelids_lib import WC, dump, find_behavior, tasks, update_lang, write_creature_item, young

ENT = WC / "entities" / "animal"
D = "realworldassets:"

BADGER_PREY = ["groundsquirrel-*", *young("marmot", "cottontail", "hare"), "douglassquirrel-*", "kangaroorat-*", "pika-*", "chipmunk-*", "fieldmus*",
               "rattlesnake-*", "gophersnake-*", "gartersnake-*", "alligatorlizard-*", "chicken-baby"]
RINGTAIL_PREY = ["fieldmus*", "chipmunk-*", "kangaroorat-*", "pika-*", "groundsquirrel-baby-*", "douglassquirrel-baby-*", *young("cottontail"),
                 "fencelizard-*", "alligatorlizard-*", "desertiguana-baby-*", "chicken-baby"]
BIG = ["wolf-*", "bear-*", "hyena-*", "cougar-*", "caninae-*", "felinae-*"]
OWN_THREATS = ["coyote-*", "wolverine-*", "fisher-*", "badger-*", "fox-*"]


def task(ent, code, n=0, **match):
    hits = [t for t in tasks(ent) if t["code"] == code and all(t.get(k) == v for k, v in match.items())]
    return hits[n]


def idle(anim, prio, ms, cool, stop, speed=1.0, **more):
    return {"code": "idle", "priority": prio, "priorityForCancel": 1.35, "minduration": ms[0], "maxduration": ms[1], "mincooldown": cool[0], "maxcooldown": cool[1],
            "animation": anim, "animationSpeed": speed, "stopOnNearbyEntityCodes": stop, "stopRange": 6, "stopOnHurt": True, "id": anim.lower(), **more}


def drops(ent, meat, hide, fat):
    out = [{"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": meat, "var": round(meat * 0.4, 2)}}]
    if hide:
        out.append({"type": "item", "code": f"game:hide-raw-{hide}", "quantity": {"avg": 1, "var": 0}})
    if fat:
        out.append({"type": "item", "code": "game:fat", "quantity": {"avg": fat, "var": 0}})
    find_behavior(ent, "server", "harvestable")["drops"] = out


def common(e, S, baby):
    who = S["code"]
    age = "baby" if baby else "adult"
    e = json.loads(json.dumps(e).replace(S["from"] + "-", who + "-").replace("mustelid/" + who, who + "/"))
    e = json.loads(json.dumps(e).replace(f"{who}/-{age}", f"{who}/{age}"))
    e["code"] = who
    e["weight"] = S["weight"][baby]
    size = S["hit"][baby]
    e.pop("hitboxSizeByType", None)
    if baby:
        e["hitboxSize"] = {"x": size[0], "y": size[1]}
    else:
        k = S["female"]
        e["hitboxSizeByType"] = {"*-female": {"x": round(size[0] * k, 2), "y": round(size[1] * k, 2)}, "*": {"x": size[0], "y": size[1]}}
    e["deadHitboxSize"] = {"x": size[0], "y": round(size[1] * 0.6, 2)}
    e["eyeHeight"] = round(size[1] * 0.75, 2)
    a = e["attributes"]
    a["biorealm"] = S["realm"]
    a["handbook"] = {"groupcode": f"creaturegroup-{who}", "trappableGroupCode": f"creaturegroup-{who}-{{age}}"}
    a["creatureDiet"] = {"weightedFoodTags": S["diet"]}
    c = e["client"]
    c["shape"] = {"base": f"{D}entity/animal/{who}/{age}"}
    c["textures"] = {"skin": {"base": f"{D}entity/animal/{who}/{age}"}}
    c["sizeByType"] = {"*-female": round(S["size"][baby] * S["female"], 3), "*": S["size"][baby]}
    hp = S["hp"][baby]
    h = find_behavior(e, "server", "health")
    h["currenthealth"] = h["maxhealth"] = hp
    find_behavior(e, "server", "deaddecay")["decayedBlock"] = S["carcass"][baby]
    drops(e, *S["drops"][baby])
    if baby:
        find_behavior(e, "server", "grow")["hoursToGrow"] = S["grow"]
    else:
        m = find_behavior(e, "server", "multiply")
        m["spawnQuantityMin"], m["spawnQuantityMax"] = S["litter"]
        for g in ("worldgen", "runtime"):
            q = e["server"]["spawnconditionsByType"]["*-adult-male"][g]
            q.update(S["climate"])
            if g == "runtime" and who == "badger":
                q["group"] = "neutral"                                                 # it only defends itself (the wolverine it comes from is hostile)
            # a loner: a mother with young now and then, never a pair standing about
            q["companions"] = [f"{D}{who}-adult-female", f"{D}{who}-baby-male", f"{D}{who}-baby-female"]
    e["sounds"] = S["sounds"]
    return e


def clean(e, prey, threats, S, baby):
    ts = tasks(e)
    keep = []
    for t in ts:
        a = str(t.get("animation", "")).lower()
        if a in ("dive", "yip"):
            continue
        if t["code"] == "stayclosetoentity" and not baby:
            continue                                                                    # both live alone
        if t["code"] in ("meleeattack", "seekentity") and t["entityCodes"] != ["player"]:
            t["entityCodes"] = prey
        if t["code"] == "fleeentity":
            t["entityCodes"] = threats
        if a == "sleep":
            t["duringDayTimeFrames"] = S["asleep"]
        if t["code"] == "idle":
            t["id"] = a                                                                 # so /entity cmd starttask can call it
        if "stopOnNearbyEntityCodes" in t:
            t["stopOnNearbyEntityCodes"] = ["player"] + BIG if t["code"] != "wander" else ["player"]
        if t["code"] == "seekfoodandeat":
            t["eatItemCategories"] = S["eats"]
        keep.append(t)
    ts[:] = keep


BADGER = dict(
    code="badger", **{"from": "wolverine"}, weight=(9, 1.5), hit=((0.62, 0.36), (0.3, 0.2)), female=0.9, size=(0.7, 0.4), hp=(10, 3),
    realm=["pacific nearctic", "atlantic nearctic"], diet=[{"weight": 1, "code": "meat"}, {"weight": 0.8, "code": "egg"}], eats=["protein"],
    carcass=("game:carcass-small", "game:carcass-tiny"), drops=((2.6, "medium", 0.6), (0.4, None, None)), grow=600, litter=(1, 3),
    climate=dict(minTemp=-6, maxTemp=26, minRain=0.05, maxRain=0.6, minForest=0, maxForest=0.35),
    asleep=[{"fromHour": 10, "toHour": 17}, {"fromHour": 2, "toHour": 5}],
    sounds={"hurt": "game:creature/wolf/growl", "death": "game:creature/raccoon/death", "idle": {"path": "game:creature/raccoon/idle", "pitch": {"avg": 0.7, "var": 0.08}}},
    name="American badger", art="an American badger", plain="badger", dead="Dead American badger",
    desc="A low, broad digger of grassland and sagebrush. It follows ground squirrels down their own burrows, lives alone and does not give way.")
RINGTAIL = dict(
    code="ringtail", **{"from": "marten"}, weight=(1.1, 0.25), hit=((0.4, 0.28), (0.22, 0.16)), female=0.93, size=(0.6, 0.36), hp=(3, 2),
    realm=["pacific nearctic", "pacific neotropic"], diet=[{"weight": 1, "code": "meat"}, {"weight": 1, "code": "fruit"}, {"weight": 0.8, "code": "egg"}, {"weight": 0.8, "code": "sweetBerryBush"}], eats=["protein", "fruit"],
    carcass=("game:carcass-tiny", "game:carcass-tiny"), drops=((0.5, "small", 0.05), (0.15, None, None)), grow=480, litter=(2, 4),
    climate=dict(minTemp=6, maxTemp=30, minRain=0.05, maxRain=0.75, minForest=0, maxForest=0.8),
    asleep=[{"fromHour": 6, "toHour": 19}],
    sounds={"hurt": "game:creature/raccoon/hurt", "death": "game:creature/raccoon/death", "idle": {"path": "game:creature/raccoon/idle", "pitch": {"avg": 1.4, "var": 0.12}}},
    name="Ringtail", art="a ringtail", plain="ringtail", dead="Dead ringtail",
    desc="A shy night hunter of canyons and rocky brush, related to the raccoon. The tail is longer than the rest of it.")


def src(name):
    return json.loads((ENT / f"{name}.json").read_text(encoding="utf-8"))


def badger(baby):
    e = common(src("wolverine-baby" if baby else "wolverine-adult"), BADGER, baby)
    clean(e, BADGER_PREY, ["player"] * baby + BIG + (["coyote-*"] if baby else []), BADGER, baby)
    ts = tasks(e)
    if not baby:
        task(e, "meleeattack", entityCodes=["player"])["damage"] = 5
        task(e, "seekentity", 1, entityCodes=["player"]).update(seekingRange=4, maxFollowTime=4)       # stands its ground: a short rush, no chase
        for t in ts:
            if t["code"] == "meleeattack" and t["entityCodes"] != ["player"]:
                t["damage"] = 4
            if t["code"] == "wander":
                t["movespeed"] = 0.005
        ts.append(idle("Dig", 1.25, (5000, 9000), (25000, 90000), ["player"] + BIG, whenNotInEmotionState="aggressiveondamage"))
    else:
        ts.append(idle("Dig", 1.15, (3000, 5000), (40000, 120000), ["player"] + BIG))
    return e


def ringtail(baby):
    e = common(src("marten-baby" if baby else "marten-adult"), RINGTAIL, baby)
    clean(e, RINGTAIL_PREY, ["player"] + BIG + OWN_THREATS, RINGTAIL, baby)
    ts = tasks(e)
    if not baby:
        task(e, "meleeattack", entityCodes=["player"])["damage"] = 2
    for t in ts:
        if t["code"] == "wander":
            t["preferredLightLevel"] = 6
        if t["code"] == "fleeentity" and not baby:
            t["seekingRange"] = 12
    ts.append(idle("Stand", 1.24, (4000, 7000), (20000, 80000), BIG))                                 # up on its hind legs to look about
    return e


def client_anims(e, extra):
    L = e["client"]["animations"]
    for code in extra:
        if not any(a["code"] == code for a in L):
            L.append({"code": code, "animation": code, "easeInSpeed": 4, "easeOutSpeed": 4, "blendMode": "Average"})


def main():
    lang, states, shapes, tex, gui, hand = {}, [], {}, {}, {}, {}
    G = {"badger": (2.1, 3.2), "ringtail": (1.9, 3.3)}
    wolv = json.loads((WC / "itemtypes/creature/creature-mustelid.json").read_text(encoding="utf-8"))
    for S, make, extra in ((BADGER, badger, ["dig"]), (RINGTAIL, ringtail, ["stand"])):
        who = S["code"]
        for baby in (False, True):
            age = "baby" if baby else "adult"
            e = make(baby)
            client_anims(e, extra)
            dump(e, ENT / f"{who}-{age}.json")
            for sex in ("male", "female"):
                st = f"{who}-{age}-{sex}"
                states.append(st)
                shapes["creature-" + st] = {"base": f"{D}entity/animal/{who}/{age}"}
                tex["creature-" + st] = f"{D}entity/animal/{who}/{age}"
                old = f"creature-{S['from']}-{age}-{sex}"
                g, t = (copy.deepcopy(next(v for k, v in wolv[w].items() if k in (old, f"creature-{S['from']}-{age}-*", f"creature-{S['from']}-*"))) for w in ("guiTransformByType", "tpHandTransformByType"))
                g["scale"] = G[who][baby]
                gui["creature-" + st], hand["creature-" + st] = g, t
                kit = " kit" if baby else ""
                lang[f"item-creature-{st}"] = f"{S['name']}{kit} ({sex})"
                lang[f"item-dead-creature-{st}"] = f"{S['dead']}{kit} ({sex})"
                lang[f"deathmsg-{who}{age}{sex}-1"] = f"Player {{0}} was {'mauled' if who == 'badger' else 'bitten'} by {S['art']}."
        lang[f"itemdesc-creature-{who}-*"] = S["desc"]
        for p in ("", "game:"):
            lang[f"{p}creaturegroup-{who}"] = S["name"]
            lang[f"{p}creaturegroup-{who}-adult"] = f"Adult {S['name'] if who == 'badger' else S['plain']}"
            lang[f"{p}creaturegroup-{who}-baby"] = f"{S['name']} kit"
        lang[f"prefixandcreature-{who}-*"] = S["art"]
    write_creature_item("badger", states, shapes, tex, gui, hand)
    update_lang(lang, "badger")


if __name__ == "__main__":
    main()
