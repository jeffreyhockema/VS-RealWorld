"""Whale entity types: entities/mammal/graywhale.json, humpback.json and orca.json, and the lang part lang/parts/whales.json.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales_entity.py
    tools/.venv/Scripts/python.exe tools/merge_lang.py        # then merge the lang part into en.json (the coordinator commits en.json)

Engine notes (VS 1.22, decompiled; details in docs/reviews/graphics/whales-r1.md):
  * habitat "Underwater": no gravity while swimming, the wander task picks targets in liquid weighted 1/(|dy|+1) and by
    preferredLightLevel (saltwater takes one light level a block, so 22 keeps a whale a couple of metres under the surface).
  * collisionBoxSize is the body's cross section (the footprint is square, so it is the width, not the length); the selection
    box is half the body length wide, because the renderer culls an entity by a sphere of radius max(3, selection x, y):
    a long model with a small box pops in and out at the screen edge.
  * Swimming = the block at pos.Y + 0.66 * selection height is liquid, so a whale's back can only break the surface by about a
    third of its height; above that it is not swimming, gravity takes it and it sinks back. The blow, breach, spyhop and the
    fluke-up dive are model animations; the entity stays in the water.
  * No breathe behaviour (it would drown them), no fishoutofwater or fishmovefast tasks (registered only by EntityFish).
  * Runtime spawning only (whales migrate; the despawn behaviour clears them when no one is near). Depth comes from climate
    minY/maxY on the sea floor (tryOnlySurface spawns on the floor), the distance from shore from habitatSize (liquid that
    many blocks away north, east, south and west). Months and latitude boxes need the coordinator's C# (whales-r1.md).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mods import CONTENT, CONTENT_DOMAIN  # noqa: E402

D = CONTENT_DOMAIN
ENT_DIR = CONTENT / "entities" / "mammal"
LANG = CONTENT / "lang" / "parts" / "whales.json"
ITEM = CONTENT / "itemtypes" / "creature" / "creature-whales.json"
SEA = 110.0   # sea level the minY/maxY numbers assume (relative y = y / sea level)


def rel_y(depth_m):
    """Relative y of a sea floor depth_m metres down: the world keeps the first 40 m 1:1 and compresses deeper water
    (blocks = 40 + R (1 - exp(-(d - 40) / R)), R = sea level - 44)."""
    R = SEA - 44
    b = depth_m if depth_m <= 40 else 40 + R * (1 - 2.718281828 ** (-(depth_m - 40) / R))
    return round(max(0.0, (SEA - b) / SEA), 3)


# Orca prey: seals and sea lions, porpoises and dolphin calves (never the player, never the other whales; make_dolphins_entity.py
# has the porpoises and dolphins flee). AI entity codes match e.Code.Path without
# the domain, so this is qa-pinnipeds' entity `pinniped` (variants pinniped-<species>-<form>: harbor seal, California and
# Steller sea lions, elephant seal). The pinnipeds' side, fleeing from orcas in the water, lives in their own entity
# (fleeswim lists "orca-*"): cross-species codes go in the owning entity, never in an index-addressed patch.
PREY = ["pinniped-*", "dallsporpoise-*", "bottlenosedolphin-calf"]

# per form: length, weight, collision (x, y), selection (x, y), eye, health, meat, fat, bone, speeds, anim speeds
FORMS = {
    "graywhale": {
        "states": ["adult", "calf"],
        "adult": dict(L=13.5, weight=30000, coll=(2.4, 2.3), sel=(6.8, 2.4), eye=1.0, hp=120, meat=40, fat=24, bone=16,
                      speed=0.012, fast=0.03, anim=0.55),
        "calf": dict(L=4.8, weight=1500, coll=(1.0, 0.9), sel=(2.4, 0.95), eye=0.4, hp=30, meat=10, fat=6, bone=4,
                     speed=0.013, fast=0.032, anim=0.85),
        "name": "Gray Whale", "forms": {"adult": "Gray Whale", "calf": "Gray Whale (Calf)"},
        "blowpitch": 0.92, "calls": None,
        "extra": ["spyhop"],
        # nearshore: floor 8-60 m deep, close to the coast
        "depth": (8, 60), "habitat": 6, "chance": 0.0016, "group": (1.5, 1.0), "max": 3,
    },
    "humpback": {
        "states": ["adult", "calf"],
        "adult": dict(L=14.0, weight=32000, coll=(2.8, 2.6), sel=(7.0, 2.7), eye=1.1, hp=140, meat=45, fat=24, bone=18,
                      speed=0.012, fast=0.032, anim=0.55),
        "calf": dict(L=4.5, weight=1500, coll=(1.0, 0.9), sel=(2.3, 0.95), eye=0.4, hp=30, meat=10, fat=6, bone=4,
                     speed=0.013, fast=0.034, anim=0.85),
        "name": "Humpback Whale", "forms": {"adult": "Humpback Whale", "calf": "Humpback Whale (Calf)"},
        "blowpitch": 0.85, "calls": "humpback",
        "extra": ["breach", "pecslap"],
        "depth": (30, 400), "habitat": 10, "chance": 0.0012, "group": (1.5, 1.0), "max": 3,
    },
    "orca": {
        "states": ["male", "female", "calf"],
        "male": dict(L=7.5, weight=5500, coll=(1.5, 1.6), sel=(3.8, 1.7), eye=0.6, hp=80, meat=18, fat=8, bone=8,
                     speed=0.016, fast=0.042, anim=0.8),
        "female": dict(L=6.2, weight=3500, coll=(1.3, 1.3), sel=(3.1, 1.4), eye=0.5, hp=64, meat=14, fat=6, bone=6,
                       speed=0.016, fast=0.042, anim=0.85),
        "calf": dict(L=2.5, weight=250, coll=(0.6, 0.55), sel=(1.3, 0.6), eye=0.25, hp=20, meat=4, fat=2, bone=2,
                     speed=0.017, fast=0.044, anim=1.1),
        "name": "Orca", "forms": {"male": "Orca (Bull)", "female": "Orca (Cow)", "calf": "Orca (Calf)"},
        "blowpitch": 1.25, "calls": "orca",
        "extra": ["breach", "spyhop", "attack"],
        "prey": PREY,
        "depth": (15, 400), "habitat": 8, "chance": 0.0010, "group": (3.0, 2.0), "max": 6,
    },
}
SHAPE = {"graywhale-adult": "graywhale-adult", "graywhale-calf": "graywhale-calf", "humpback-adult": "humpback-adult",
         "humpback-calf": "humpback-calf", "orca-male": "orca-male", "orca-female": "orca-female", "orca-calf": "orca-calf"}

SPLASH = f"game:environment/largesplash*"



def anim_entry(code, sp, speed):
    """Client animation metadata, with the sounds the model's moments make: the blow, splashes."""
    blowp = FORMS[sp]["blowpitch"]
    e = {"code": code, "animation": code}
    if code == "idle":
        e.update(blendMode="AddAverage", easeOutSpeed=2, animationSpeed=0.6, triggeredBy={"defaultAnim": True})
    elif code in ("swim", "swimfast"):
        e.update(supressDefaultAnimation=True, blendMode="Average", easeInSpeed=1.5, easeOutSpeed=1.5,
                 animationSpeed=round(speed * (1.0 if code == "swim" else 1.15), 2))
    elif code == "hurt":
        e.update(animationSpeed=1.2, weight=10, blendMode="AddAverage")
    elif code == "die":
        e.update(animationSpeed=0.5, weight=10, blendMode="Average", triggeredBy={"onControls": ["dead"]})
    else:
        e.update(supressDefaultAnimation=True, blendMode="Average", easeInSpeed=2, easeOutSpeed=2, weight=2, animationSpeed=1.0)
    if code == "blow":
        e["animationSounds"] = [{"frame": 10, "range": 64, "location": f"{D}:creature/whale/blow*",
                                 "pitch": {"avg": blowp, "var": 0.08}, "volume": {"avg": 1.0, "var": 0.1}}]
    if code == "breach":
        e["animationSounds"] = [{"frame": 6, "range": 48, "location": SPLASH, "pitch": {"avg": 0.7, "var": 0.1}},
                                {"frame": 70 if sp != "orca" else 72, "range": 96, "location": SPLASH, "pitch": {"avg": 0.55, "var": 0.05},
                                 "volume": {"avg": 1.4, "var": 0}}]
    if code == "pecslap":
        e["animationSounds"] = [{"frame": f, "range": 64, "location": SPLASH, "pitch": {"avg": 0.8, "var": 0.1}} for f in (25, 45, 65)]
    if code == "dive":
        e["animationSounds"] = [{"frame": 70, "range": 32, "location": "game:environment/mediumsplash", "pitch": {"avg": 0.7, "var": 0.1}}]
    return e


def by_type(sp, key, fn):
    return {f"{sp}-{st}": fn(FORMS[sp][st]) for st in FORMS[sp]["states"]}


def entity(sp):
    F = FORMS[sp]
    codes = [f"{sp}-{st}" for st in F["states"]]
    anims = ["idle", "swim", "swimfast", "blow", "dive"] + F["extra"] + ["hurt", "die"]
    first = F["states"][0]
    speed_anim = F[first]["anim"]
    cfg = {
        "code": sp,
        "class": "EntityAgent",
        "tags": ["animal", "huntable"],
        "habitat": "Underwater",
        "variantgroups": [{"code": "form", "states": F["states"]}],
        "weightByType": by_type(sp, "weight", lambda f: f["weight"]),
        "collisionBoxSizeByType": by_type(sp, "coll", lambda f: {"x": f["coll"][0], "y": f["coll"][1]}),
        "selectionBoxSizeByType": by_type(sp, "sel", lambda f: {"x": f["sel"][0], "y": f["sel"][1]}),
        "deadCollisionBoxSizeByType": by_type(sp, "coll", lambda f: {"x": f["coll"][0], "y": round(f["coll"][1] * 0.8, 2)}),
        "deadSelectionBoxSizeByType": by_type(sp, "sel", lambda f: {"x": f["sel"][0], "y": round(f["sel"][1] * 0.8, 2)}),
        "eyeHeightByType": by_type(sp, "eye", lambda f: f["eye"]),
        "knockbackResistance": 1.0,
        "drops": [],
        "attributes": {
            "handbook": {"groupcode": f"creaturegroup-whale-{sp}"},
            "killedByInfoText": "deadcreature-killed",
            "trappable": {"small": {"trapChance": 0, "trapDestroyChance": 1}, "large": {"trapChance": 0, "trapDestroyChance": 1}},
        },
        "client": {
            "renderer": "Shape",
            "shapeByType": {c: {"base": f"{D}:entity/animal/whale/{SHAPE[c]}"} for c in codes},
            "texturesByType": {c: {"skin": {"base": f"{D}:entity/animal/whale/{SHAPE[c]}"}} for c in codes},
            "size": 1.0,
            "behaviors": [
                {"code": "repulseagents"},
                {"code": "controlledphysics", "stepHeight": 0},
                {"code": "interpolateposition"},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                {"code": "harvestable"},
                {"code": "despawn", "minPlayerDistance": 64, "minSeconds": 600},
            ],
            "animationsByType": {c: [anim_entry(a, sp, F[c.split("-")[1]]["anim"]) for a in anims] for c in codes},
        },
        "server": {
            "attributes": {"pathfinder": {"minTurnAnglePerSec": 20, "maxTurnAnglePerSec": 45}},
            "behaviors": [
                {"code": "repulseagents"},
                {"code": "controlledphysics", "stepHeight": 0},
                {"code": "despawn", "minPlayerDistance": 64, "minSeconds": 600},
                {"code": "health", "maxhealthByType": by_type(sp, "hp", lambda f: f["hp"])},
                {"code": "deaddecay", "hoursToDecay": 72, "decayedBlockByType": {f"{sp}-calf": "game:carcass-medium", "*": "game:carcass-large"}},
                {"code": "floatupwhenstuck", "onlyWhenDead": True},
                {"code": "harvestable", "duration": 6, "drops": [
                    {"type": "item", "code": "game:redmeat-raw", "quantityByType": by_type(sp, "meat", lambda f: {"avg": f["meat"], "var": round(f["meat"] * 0.15, 1)})},
                    {"type": "item", "code": "game:fat", "quantityByType": by_type(sp, "fat", lambda f: {"avg": f["fat"], "var": round(f["fat"] * 0.2, 1)})},
                    {"type": "item", "code": "game:bone", "quantityByType": by_type(sp, "bone", lambda f: {"avg": f["bone"], "var": round(f["bone"] * 0.2, 1)})},
                ]},
                {"code": "emotionstates", "states": [
                    {"code": "fleeondamage", "duration": 30, "chance": 1, "slot": 2, "priority": 5, "accumType": "max"},
                    {"code": "alarmherdondamage", "chance": 1, "slot": 1, "priority": 1, "accumType": "max"},
                ]},
                {"code": "taskai", "aitasks": aitasks(sp)},
            ],
            "spawnconditionsByType": spawns(sp),
        },
        "soundsByType": {c: sounds(sp, c) for c in codes},
        "idleSoundChance": 0.02 if F["calls"] else 0.0,
    }
    return cfg


def sounds(sp, code):
    F = FORMS[sp]
    calf = code.endswith("calf")
    s = {"hurt": {"path": f"{D}:creature/whale/blow*", "pitch": {"avg": F["blowpitch"] * (1.3 if calf else 1.1), "var": 0.1}, "range": 32},
         "death": {"path": f"{D}:creature/whale/blow*", "pitch": {"avg": F["blowpitch"] * (1.1 if calf else 0.8), "var": 0.05}, "range": 48}}
    if F["calls"]:
        s["idle"] = {"path": f"{D}:creature/whale/{F['calls']}/call*", "range": 32, "volume": {"avg": 0.6, "var": 0.1},
                     "pitch": {"avg": 1.15 if calf else 1.0, "var": 0.08}}
    return s


def aitasks(sp):
    F = FORMS[sp]
    sts = F["states"]
    mv = lambda key: {f"{sp}-{st}": F[st][key] for st in sts}
    T = [
        {"code": "fleeentity", "id": "flee", "priority": 2.0, "entityCodes": ["player"], "whenInEmotionState": "fleeondamage",
         "seekingRange": 40, "fleeDurationMs": 20000, "fleeingDistance": 60, "animation": "swimfast", "animationSpeed": 1.0,
         "movespeedByType": mv("fast")},
    ]
    if "calf" in sts:
        mother = f"{D}:{sp}-female" if sp == "orca" else f"{D}:{sp}-adult"
        T.append({"code": "stayclosetoentity", "priority": 1.5, "entityCode": mother, "maxDistance": 8, "searchRange": 48,
                  "movespeed": F["calf"]["speed"] * 1.3, "animation": "swim", "animationSpeed": 1.0,
                  "enabledByType": {f"{sp}-calf": True, "*": False}})
    if F.get("prey"):
        # hunting: adults strike seals and sea lions near them and now and then go after one within 28 blocks
        hunt = {f"{sp}-calf": False, "*": True}
        T.append({"code": "meleeattack", "priority": 2.1, "entityCodes": F["prey"], "damage": 16, "damageTier": 3,
                  "damageType": "PiercingAttack", "slot": 1, "mincooldown": 1500, "maxcooldown": 3000, "attackDurationMs": 1000,
                  "damagePlayerAtMs": 500, "animation": "attack", "animationSpeed": 1.0, "enabledByType": hunt})
        T.append({"code": "seekentity", "priority": 1.55, "entityCodes": F["prey"], "seekingRange": 28,
                  "movespeedByType": mv("fast"), "mincooldown": 60000, "maxcooldown": 240000, "animation": "swimfast",
                  "animationSpeed": 1.0, "enabledByType": hunt})
    if sp == "orca":
        T.append({"code": "stayclosetoentity", "priority": 1.45, "entityCode": f"{D}:orca-female", "maxDistance": 24, "searchRange": 64,
                  "movespeed": F["male"]["speed"], "animation": "swim", "animationSpeed": 1.0,
                  "enabledByType": {"orca-male": True, "*": False}})
    # the moments: short idle tasks that hold the whale still while the model plays them
    T += [
        {"code": "idle", "id": "blow", "priority": 1.3, "priorityForCancel": 1.9, "minduration": 3000, "maxduration": 3000,
         "mincooldown": 12000 if sp == "orca" else 20000, "maxcooldown": 40000 if sp == "orca" else 60000,
         "animation": "blow", "animationSpeed": 1.0},
        {"code": "idle", "id": "dive", "priority": 1.28, "priorityForCancel": 1.9, "minduration": 3700, "maxduration": 3700,
         "mincooldown": 90000, "maxcooldown": 300000, "animation": "dive", "animationSpeed": 1.0},
    ]
    if "breach" in F["extra"]:
        T.append({"code": "idle", "id": "breach", "priority": 1.32, "priorityForCancel": 1.9, "minduration": 3300, "maxduration": 3300,
                  "mincooldown": 180000, "maxcooldown": 900000, "animation": "breach", "animationSpeed": 1.0})
    if "spyhop" in F["extra"]:
        T.append({"code": "idle", "id": "spyhop", "priority": 1.31, "priorityForCancel": 1.9, "minduration": 4000, "maxduration": 4000,
                  "mincooldown": 180000, "maxcooldown": 900000, "animation": "spyhop", "animationSpeed": 1.0})
    if "pecslap" in F["extra"]:
        T.append({"code": "idle", "id": "pecslap", "priority": 1.31, "priorityForCancel": 1.9, "minduration": 3400, "maxduration": 3400,
                  "mincooldown": 240000, "maxcooldown": 900000, "animation": "pecslap", "animationSpeed": 1.0})
    T += [
        # a deep dive now and then (feeding), then back up near the surface: two wander tasks with different light levels
        {"code": "wander", "id": "wanderdeep", "priority": 1.1, "priorityForCancel": 1.35, "executionChance": 0.004,
         "movespeedByType": mv("speed"), "animation": "swim", "animationSpeed": 1.0, "wanderRangeMin": 12, "wanderRangeMax": 40,
         "preferredLightLevel": 9},
        {"code": "wander", "id": "wandersurface", "priority": 1.0, "priorityForCancel": 1.35, "executionChance": 0.08,
         "movespeedByType": mv("speed"), "animation": "swim", "animationSpeed": 1.0, "wanderRangeMin": 16, "wanderRangeMax": 64,
         "preferredLightLevel": 22},
        {"code": "idle", "priority": 0.8, "priorityForCancel": 1.35, "minduration": 4000, "maxduration": 15000,
         "mincooldown": 10000, "maxcooldown": 40000, "animation": "idle", "animationSpeed": 1.0},
    ]
    return T


def spawns(sp):
    F = FORMS[sp]
    d0, d1 = F["depth"]
    out = {}
    lead = "female" if sp == "orca" else "adult"
    for st in F["states"]:
        code = f"{sp}-{st}"
        rt = {"group": "passive", "MinDistanceToPlayer": 48, "tryOnlySurface": True, "habitatSize": F["habitat"],
              "insideBlockCodes": ["game:saltwater-still-7"], "maxQuantity": F["max"],
              "maxQuantityByGroup": {"code": f"{D}:{sp}-*", "maxQuantity": F["max"] + 2}}
        if st == lead:
            rt.update(chance=F["chance"], groupSize={"avg": F["group"][0], "var": F["group"][1]})
            if sp == "orca":
                rt["companions"] = [f"{D}:orca-male", f"{D}:orca-calf"]
        elif st == "calf" and sp != "orca":
            rt.update(chance=round(F["chance"] / 3, 6), groupSize={"avg": 1, "var": 0}, companions=[f"{D}:{sp}-adult"])
        else:
            rt.update(chance=0, groupSize={"avg": 1, "var": 0})
        out[code] = {
            "worldgen": {"triesPerChunk": {"avg": 0, "var": 0}},
            "runtime": rt,
            "climate": {"minTemp": -10, "maxTemp": 40, "minY": rel_y(d1), "maxY": rel_y(d0)},
        }
    return out


ABOUT = {
    "graywhale": "Passes close along the whole coast, south in early winter and north in spring with its calf.",
    "humpback": "Feeds off the coast from spring to autumn. Throws itself clear of the water and sings.",
    "orca": "The hunter of the coast, in black and white. Travels in families after salmon and seals.",
}


def lang():
    L = {}
    for sp, F in FORMS.items():
        L[f"creaturegroup-whale-{sp}"] = F["name"]
        L[f"game:creaturegroup-whale-{sp}"] = F["name"]
        for st, name in F["forms"].items():
            L[f"item-creature-{sp}-{st}"] = name
            L[f"itemdesc-creature-{sp}-*"] = ABOUT[sp]
    return L


def creature_item():
    """The creative-inventory creature item (ItemCreature spawns the entity named by the rest of its code)."""
    codes = [(sp, st) for sp, F in FORMS.items() for st in F["states"]]
    allowed = [f"creature-{sp}-{st}" for sp, st in codes]
    gui, tp, ground = {}, {}, {}
    for sp, st in codes:
        c = f"creature-{sp}-{st}"
        s = round(min(2.7, 2.4 / FORMS[sp][st]["L"]), 3)
        gui[c] = {"rotate": True, "translation": {"x": 0, "y": 3, "z": 0}, "rotation": {"x": -7, "y": -37, "z": -180},
                  "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": s}
        tp[c] = {"translation": {"x": -0.5, "y": -0.1, "z": -0.4}, "rotation": {"x": 180, "y": -16, "z": -158},
                 "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": round(s * 0.4, 3)}
        ground[c] = {"translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0},
                     "origin": {"x": 0.5, "y": 0, "z": 0.5}, "scale": s}
    return {
        "code": "creature", "class": "ItemCreature", "maxstacksize": 64,
        "variantgroups": [{"code": "group", "states": list(FORMS)}, {"code": "form", "states": ["adult", "male", "female", "calf"]}],
        "allowedVariants": allowed,
        "shapeByType": {f"creature-{sp}-{st}": {"base": f"{D}:entity/animal/whale/{sp}-{st}"} for sp, st in codes},
        "texturesByType": {f"creature-{sp}-{st}": {"skin": {"base": f"{D}:entity/animal/whale/{sp}-{st}"}} for sp, st in codes},
        "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
        "materialDensity": 600, "heldTpIdleAnimation": "holdbothhands",
        "guiTransformByType": gui, "tpHandTransformByType": tp, "groundTransformByType": ground,
    }


def main():
    ENT_DIR.mkdir(parents=True, exist_ok=True)
    for sp in FORMS:
        p = ENT_DIR / f"{sp}.json"
        p.write_text(json.dumps(entity(sp), indent=2) + "\n", encoding="utf-8")
        print("wrote", p.relative_to(CONTENT))
    LANG.write_text(json.dumps(lang(), indent=2) + "\n", encoding="utf-8")
    ITEM.write_text(json.dumps(creature_item(), indent=2) + "\n", encoding="utf-8")
    print("wrote", ITEM.relative_to(CONTENT))
    print("wrote", LANG.relative_to(CONTENT))
    for sp, F in FORMS.items():
        print(f"  {sp}: floor {F['depth'][0]}-{F['depth'][1]} m -> minY {rel_y(F['depth'][1])} maxY {rel_y(F['depth'][0])}")


if __name__ == "__main__":
    main()
