"""Dall's porpoise and common bottlenose dolphin: entities/mammal/dallsporpoise.json and bottlenosedolphin.json, the creative item
itemtypes/creature/creature-dolphins.json and the lang part lang/parts/dolphins.json.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_dolphins_entity.py
    tools/.venv/Scripts/python.exe tools/merge_lang.py        # then merge the lang part into en.json (the coordinator commits en.json)

The orca's entity (make_whales_entity.py, whose engine notes hold here too) scaled for a small fast animal in groups: the same underwater
wander at two light levels, the same moments as short idle tasks, flight only when hurt. Different: about 1.3 times the orca's speed and three
times its turning, a breath every few seconds, larger groups that keep together, and no hunting of the player's animals. Both
flee from orcas (the prey's side of a hunt lives in the prey's entity; the orca's own prey list is the whales').
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402
from make_whales_entity import rel_y  # noqa: E402

D = CONTENT_DOMAIN
ENT_DIR = CONTENT / "entities" / "mammal"
LANG = CONTENT / "lang" / "parts" / "dolphins.json"
ITEM = CONTENT / "itemtypes" / "creature" / "creature-dolphins.json"
STATES = ["male", "female", "calf"]
FPS = 30.0

FORMS = {
    "dallsporpoise": {
        # stocky: the box is the trunk's cross section; the selection box half the length wide (the renderer's culling sphere)
        "male": dict(L=2.2, weight=170, coll=(0.55, 0.55), sel=(1.1, 0.6), eye=0.28, hp=22, meat=6, fat=3, bone=3, speed=0.021, fast=0.055, anim=1.25),
        "female": dict(L=1.95, weight=130, coll=(0.5, 0.48), sel=(1.0, 0.55), eye=0.25, hp=18, meat=5, fat=3, bone=2, speed=0.021, fast=0.055, anim=1.3),
        "calf": dict(L=1.0, weight=20, coll=(0.3, 0.26), sel=(0.6, 0.35), eye=0.13, hp=8, meat=1.5, fat=1, bone=1, speed=0.022, fast=0.056, anim=1.6),
        "name": "Dall's Porpoise", "forms": {"male": "Dall's Porpoise (Bull)", "female": "Dall's Porpoise (Cow)", "calf": "Dall's Porpoise (Calf)"},
        "about": "Small, stout and the fastest swimmer on the coast. A fan of spray gives it away before the black and white shows.",
        "blowpitch": 1.9, "extra": [], "frames": {"blow": 44, "dive": 60},
        "depth": (25, 500), "habitat": 8, "chance": 0.0016, "group": (3.0, 2.0), "max": 8, "bull": 16,
    },
    "bottlenosedolphin": {
        "male": dict(L=3.0, weight=260, coll=(0.55, 0.55), sel=(1.5, 0.6), eye=0.30, hp=28, meat=8, fat=4, bone=4, speed=0.019, fast=0.05, anim=1.05),
        "female": dict(L=2.75, weight=210, coll=(0.5, 0.5), sel=(1.4, 0.55), eye=0.28, hp=24, meat=7, fat=3, bone=3, speed=0.019, fast=0.05, anim=1.1),
        "calf": dict(L=1.3, weight=30, coll=(0.32, 0.28), sel=(0.7, 0.35), eye=0.15, hp=10, meat=2, fat=1, bone=1, speed=0.020, fast=0.051, anim=1.45),
        "name": "Bottlenose Dolphin", "forms": {"male": "Bottlenose Dolphin (Bull)", "female": "Bottlenose Dolphin (Cow)", "calf": "Bottlenose Dolphin (Calf)"},
        "about": "Hunts in groups just behind the surf of the warm southern coast, and leaps clear of the water for no reason anyone knows.",
        "blowpitch": 1.65, "extra": ["breach", "spyhop"], "frames": {"blow": 44, "dive": 60, "breach": 54, "spyhop": 90},
        "depth": (5, 60), "habitat": 5, "chance": 0.0016, "group": (4.0, 2.0), "max": 10, "bull": 20,
    },
}
SPLASH, SMALL = "game:environment/largesplash*", "game:environment/mediumsplash"
ORCAS = ["orca-male", "orca-female"]


def anim_entry(code, sp, speed):
    p = FORMS[sp]["blowpitch"]
    e = {"code": code, "animation": code}
    if code == "idle":
        e.update(blendMode="AddAverage", easeOutSpeed=2, animationSpeed=0.8, triggeredBy={"defaultAnim": True})
    elif code in ("swim", "swimfast"):
        e.update(supressDefaultAnimation=True, blendMode="Average", easeInSpeed=2.5, easeOutSpeed=2.5, animationSpeed=round(speed * (1.0 if code == "swim" else 1.15), 2))
    elif code == "hurt":
        e.update(animationSpeed=1.2, weight=10, blendMode="AddAverage")
    elif code == "die":
        e.update(animationSpeed=0.6, weight=10, blendMode="Average", triggeredBy={"onControls": ["dead"]})
    else:
        e.update(supressDefaultAnimation=True, blendMode="Average", easeInSpeed=4, easeOutSpeed=4, weight=2, animationSpeed=1.0)
    if code == "blow":
        e["animationSounds"] = [{"frame": 7, "range": 32, "location": f"{D}:creature/whale/blow*", "pitch": {"avg": p, "var": 0.1}, "volume": {"avg": 0.45, "var": 0.1}}]
    if code == "breach":
        e["animationSounds"] = [{"frame": 5, "range": 32, "location": SMALL, "pitch": {"avg": 1.0, "var": 0.1}},
                                {"frame": 44, "range": 48, "location": SPLASH, "pitch": {"avg": 0.95, "var": 0.08}, "volume": {"avg": 0.8, "var": 0.1}}]
    if code == "dive":
        e["animationSounds"] = [{"frame": 40, "range": 24, "location": SMALL, "pitch": {"avg": 1.05, "var": 0.1}, "volume": {"avg": 0.6, "var": 0.1}}]
    return e


def by_type(sp, key, fn=None):
    return {f"{sp}-{st}": (fn(FORMS[sp][st]) if fn else FORMS[sp][st][key]) for st in STATES}


def moment(code, sp, prio, cool):
    ms = int(FORMS[sp]["frames"][code] / FPS * 1000) - 60      # the task ends as the animation does
    return {"code": "idle", "id": code, "priority": prio, "priorityForCancel": 1.9, "minduration": ms, "maxduration": ms,
            "mincooldown": cool[0], "maxcooldown": cool[1], "animation": code, "animationSpeed": 1.0}


def aitasks(sp):
    F = FORMS[sp]
    speed, fast = by_type(sp, "speed"), by_type(sp, "fast")
    swim = {"animation": "swim", "animationSpeed": 1.0}
    flee = {"animation": "swimfast", "animationSpeed": 1.0, "movespeedByType": fast}
    T = [
        {"code": "fleeentity", "id": "flee", "priority": 2.0, "entityCodes": ["player"], "whenInEmotionState": "fleeondamage",
         "seekingRange": 40, "fleeDurationMs": 15000, "fleeingDistance": 60, **flee},
        {"code": "fleeentity", "id": "fleeorca", "priority": 1.95, "entityCodes": ORCAS, "seekingRange": 24, "fleeDurationMs": 10000, "fleeingDistance": 44, **flee},
        {"code": "stayclosetoentity", "priority": 1.5, "entityCode": f"{sp}-female", "maxDistance": 4, "searchRange": 48,
         "movespeed": round(F["calf"]["speed"] * 1.4, 4), **swim, "enabledByType": {f"{sp}-calf": True, "*": False}},
        {"code": "stayclosetoentity", "priority": 1.45, "entityCode": f"{sp}-female", "maxDistance": F["bull"], "searchRange": 64,
         "movespeed": round(F["male"]["speed"] * 1.3, 4), **swim, "enabledByType": {f"{sp}-male": True, "*": False}},
        # a small animal breathes every few seconds while it is near the surface
        moment("blow", sp, 1.3, (6000, 18000)),
        moment("dive", sp, 1.28, (60000, 200000)),
    ]
    if "breach" in F["extra"]:
        T.append(moment("breach", sp, 1.32, (60000, 300000)))
    if "spyhop" in F["extra"]:
        T.append(moment("spyhop", sp, 1.31, (150000, 700000)))
    T += [
        {"code": "wander", "id": "wanderdeep", "priority": 1.1, "priorityForCancel": 1.35, "executionChance": 0.004, "movespeedByType": speed, **swim,
         "wanderRangeMin": 10, "wanderRangeMax": 28, "preferredLightLevel": 12},
        {"code": "wander", "id": "wandersurface", "priority": 1.0, "priorityForCancel": 1.35, "executionChance": 0.15, "movespeedByType": speed, **swim,
         "wanderRangeMin": 14, "wanderRangeMax": 48, "preferredLightLevel": 22},
        {"code": "idle", "priority": 0.8, "priorityForCancel": 1.35, "minduration": 1500, "maxduration": 5000, "mincooldown": 12000, "maxcooldown": 40000,
         "animation": "idle", "animationSpeed": 1.0},
    ]
    return T


def spawns(sp):
    F = FORMS[sp]
    d0, d1 = F["depth"]
    out = {}
    for st in STATES:
        rt = {"group": "passive", "MinDistanceToPlayer": 40, "tryOnlySurface": True, "habitatSize": F["habitat"], "insideBlockCodes": ["game:saltwater-still-7"],
              "maxQuantity": F["max"], "maxQuantityByGroup": {"code": f"{D}:{sp}-*", "maxQuantity": F["max"] + 2}}
        if st == "female":
            rt.update(chance=F["chance"], groupSize={"avg": F["group"][0], "var": F["group"][1]}, companions=[f"{D}:{sp}-male", f"{D}:{sp}-calf"])
        else:
            rt.update(chance=0, groupSize={"avg": 1, "var": 0})
        out[f"{sp}-{st}"] = {"worldgen": {"triesPerChunk": {"avg": 0, "var": 0}}, "runtime": rt,
                             "climate": {"minTemp": -10 if sp == "dallsporpoise" else 8, "maxTemp": 40, "minY": rel_y(d1), "maxY": rel_y(d0)}}
    return out


def drop(sp, item, key, var):
    return {"type": "item", "code": f"game:{item}", "quantityByType": by_type(sp, key, lambda f: {"avg": f[key], "var": round(f[key] * var, 1)})}


def entity(sp):
    F = FORMS[sp]
    codes = [f"{sp}-{st}" for st in STATES]
    anims = ["idle", "swim", "swimfast", "blow", "dive"] + F["extra"] + ["hurt", "die"]
    box = lambda key, k: by_type(sp, key, lambda f: {"x": f[key][0], "y": round(f[key][1] * k, 2)})
    path = f"{D}:entity/animal/dolphin/"
    blow = lambda st, a, c: {"path": f"{D}:creature/whale/blow*", "pitch": {"avg": round(F["blowpitch"] * (c if st == "calf" else a), 2), "var": 0.1}, "range": 24, "volume": {"avg": 0.6, "var": 0.1}}
    return {
        "code": sp,
        "class": "EntityAgent",
        "tags": ["animal", "huntable"],
        "habitat": "Underwater",
        "variantgroups": [{"code": "form", "states": STATES}],
        "weightByType": by_type(sp, "weight"),
        "collisionBoxSizeByType": box("coll", 1), "selectionBoxSizeByType": box("sel", 1),
        "deadCollisionBoxSizeByType": box("coll", 0.8), "deadSelectionBoxSizeByType": box("sel", 0.8),
        "eyeHeightByType": by_type(sp, "eye"),
        "knockbackResistance": 0.5,
        "drops": [],
        "attributes": {
            "handbook": {"groupcode": f"creaturegroup-dolphin-{sp}"},
            "killedByInfoText": "deadcreature-killed",
            "trappable": {"small": {"trapChance": 0, "trapDestroyChance": 1}, "large": {"trapChance": 0, "trapDestroyChance": 1}},
        },
        "client": {
            "renderer": "Shape",
            "shapeByType": {c: {"base": path + c} for c in codes},
            "texturesByType": {c: {"skin": {"base": path + c}} for c in codes},
            "size": 1.0,
            "behaviors": [
                {"code": "repulseagents"},
                {"code": "controlledphysics", "stepHeight": 0},
                {"code": "interpolateposition"},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                {"code": "harvestable"},
                {"code": "despawn", "minPlayerDistance": 64, "minSeconds": 600},
            ],
            "animationsByType": {f"{sp}-{st}": [anim_entry(a, sp, F[st]["anim"]) for a in anims] for st in STATES},
        },
        "server": {
            "attributes": {"pathfinder": {"minTurnAnglePerSec": 60, "maxTurnAnglePerSec": 140}},
            "behaviors": [
                {"code": "repulseagents"},
                {"code": "controlledphysics", "stepHeight": 0},
                {"code": "despawn", "minPlayerDistance": 64, "minSeconds": 600},
                {"code": "health", "maxhealthByType": by_type(sp, "hp")},
                {"code": "deaddecay", "hoursToDecay": 48, "decayedBlockByType": {f"{sp}-calf": "game:carcass-small", "*": "game:carcass-medium"}},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                {"code": "harvestable", "duration": 4, "drops": [drop(sp, "redmeat-raw", "meat", 0.15), drop(sp, "fat", "fat", 0.2), drop(sp, "bone", "bone", 0.2)]},
                {"code": "emotionstates", "states": [
                    {"code": "fleeondamage", "duration": 30, "chance": 1, "slot": 2, "priority": 5, "accumType": "max"},
                    {"code": "alarmherdondamage", "chance": 1, "slot": 1, "priority": 1, "accumType": "max"},
                ]},
                {"code": "taskai", "aitasks": aitasks(sp)},
            ],
            "spawnconditionsByType": spawns(sp),
        },
        "soundsByType": {f"{sp}-{st}": {"hurt": blow(st, 1.15, 1.35), "death": blow(st, 0.85, 1.1)} for st in STATES},
        "idleSoundChance": 0.0,
    }


def lang():
    L = {}
    for sp, F in FORMS.items():
        L[f"creaturegroup-dolphin-{sp}"] = L[f"game:creaturegroup-dolphin-{sp}"] = F["name"]
        L[f"itemdesc-creature-{sp}-*"] = F["about"]
        for st in STATES:
            L[f"item-creature-{sp}-{st}"] = F["forms"][st]
    return L


def creature_item():
    """The creative-inventory item (ItemCreature spawns the entity named by the rest of its code)."""
    all_ = [(sp, st) for sp in FORMS for st in STATES]
    code = lambda sp, st: f"creature-{sp}-{st}"
    v = lambda x, y, z: {"x": x, "y": y, "z": z}
    scale = {code(sp, st): round(min(2.0, 2.4 / FORMS[sp][st]["L"]), 3) for sp, st in all_}
    path = f"{D}:entity/animal/dolphin/"
    return {
        "code": "creature", "class": "ItemCreature", "maxstacksize": 64,
        "variantgroups": [{"code": "group", "states": list(FORMS)}, {"code": "form", "states": STATES}],
        "shapeByType": {code(*c): {"base": path + "-".join(c)} for c in all_},
        "texturesByType": {code(*c): {"skin": {"base": path + "-".join(c)}} for c in all_},
        "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
        "materialDensity": 600, "heldTpIdleAnimation": "holdbothhands",
        "guiTransformByType": {c: {"rotate": True, "translation": v(0, 3, 0), "rotation": v(-7, -37, -180), "origin": v(0.5, 0.1, 0.5), "scale": s} for c, s in scale.items()},
        "tpHandTransformByType": {c: {"translation": v(-0.5, -0.1, -0.4), "rotation": v(180, -16, -158), "origin": v(0.5, 0.1, 0.5), "scale": round(s * 0.4, 3)} for c, s in scale.items()},
        "groundTransformByType": {c: {"translation": v(0, 0, 0), "rotation": v(0, 0, 0), "origin": v(0.5, 0, 0.5), "scale": s} for c, s in scale.items()},
    }


def main():
    for p, data in [(ENT_DIR / f"{sp}.json", entity(sp)) for sp in FORMS] + [(LANG, lang()), (ITEM, creature_item())]:
        p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print("wrote", p.relative_to(CONTENT))
    for sp, F in FORMS.items():
        print(f"  {sp}: floor {F['depth'][0]}-{F['depth'][1]} m -> minY {rel_y(F['depth'][1])} maxY {rel_y(F['depth'][0])}")


if __name__ == "__main__":
    main()
