"""Makes the West Coast's squamates for the Real World Asset Pack (fauna push 2026-12-14, docs/reviews/graphics/squamates-r1.md):
the western rattlesnake (Crotalus oreganus: Northern Pacific, Southern Pacific and Great Basin skins, plus the Mojave rattlesnake
and the sidewinder), the western fence lizard (Sceloporus occidentalis, male and female) and the coast and desert horned
lizards (Phrynosoma blainvillii, P. platyrhinos). Vanilla has no reptile, and Hieronymus's reptile collection brings only
amphibians and banded geckos here, so these are our own rigs (make_squamates_shapes.py) and skins (make_squamates_paint.py).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_squamates.py      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/reptile/{rattlesnake,rattlesnake-horned,fencelizard,hornedlizard-coast,hornedlizard-desert}.json
    textures/entity/animal/reptile/rattlesnake-<type>.png, fencelizard-{male,female}.png, hornedlizard-{coast,desert}.png
    entities/reptile/{rattlesnake,fencelizard,hornedlizard}-{adult,baby}.json
    itemtypes/creature/creature-squamates.json     the creative spawner items
    lang/parts/squamates.json

Texel density: vanilla's mammals carry about 32 texels per block, its smallest creatures more (the butterfly 64). A 5 cm wide
rattlesnake at 32 per block would be one or two texels across the back, too few for the blotch chain that makes it a
rattlesnake, so the snake is painted at 96 per block and the 20 cm lizards at 128 (their skins are 32-64 px, like vanilla's
butterfly and grub skins).

Spawn: Real World worlds only. The heights, temperatures and rain are placeholders here: Wildlife.Own (the coordinator's C#)
sets them in metres and degrees, as for our horses and marmots; the proposed rows are in the round doc. Runtime spawns are by
day only (TimeOfDaySunLight) and read the current temperature (climateValueMode NowValues), so reptiles come out when it is
warm; the worldgen rows read the year's climate.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from make_squamates_lib import dump  # noqa: E402
import make_squamates_shapes as SH  # noqa: E402
import make_squamates_paint as PA  # noqa: E402
from foes import foes  # noqa: E402

D = "realworldassets"
WC = HERE.parents[2] / "realworldassets" / "assets" / D
SHP = WC / "shapes" / "entity" / "animal" / "reptile"
TEX = WC / "textures" / "entity" / "animal" / "reptile"
REF = f"{D}:entity/animal/reptile/"

SNAKE_TYPES = ["northernpacific", "southernpacific", "greatbasin", "mojave", "sidewinder"]
SNAKE_NAMES = {"northernpacific": "Northern Pacific rattlesnake", "southernpacific": "Southern Pacific rattlesnake",
               "greatbasin": "Great Basin rattlesnake", "mojave": "Mojave rattlesnake", "sidewinder": "Sidewinder"}
# client size: the shape is 0.95 m long at size 1 (typical adults: Northern Pacific 0.6-1.0 m, Southern Pacific 0.75-1.1,
# Great Basin 0.9-1.2, Mojave 0.6-1.0, sidewinder 0.45-0.8); neonates about 0.27 m (sidewinder 0.18)
# fauna rework 2026-12-21 (reptiles-f3.md): the shapes are now made by make_squamates_f3.py at the round-2 scale, 2 PNG pixels a unit, and
# these are the client sizes that go with them (its RS.TYPE_SIZE, FENCE_SIZE, HORNED_SIZE and their young)
SNAKE_SIZE = {"northernpacific": 0.21, "southernpacific": 0.225, "greatbasin": 0.24, "mojave": 0.205, "sidewinder": 0.2}
SNAKE_BABY = {"*-sidewinder-*": 0.1, "*": 0.1}
HORNED_TYPES = ["coast", "desert"]
HORNED_NAMES = {"coast": "Coast horned lizard", "desert": "Desert horned lizard"}
HORNED_SIZE = {"coast": 0.2, "desert": 0.2}
HORNED_BABY = {"coast": 0.1, "desert": 0.1}
FENCE_SIZE, FENCE_BABY = 0.2, 0.1
PREDATORS = ["player", "wolf-*", "fox-*", "hyena-*", "bear-*", "raccoon-*"]
BIG = PREDATORS + ["sheep-*", "goat-*", "deer-*", "pig-*", "horse-*", "burro-*"]
RATTLE = f"{D}:creature/rattlesnake/rattle*"


# ------------------------------------------------------------------------------------------------ shapes and skins

# PNG pixels per model unit, one per shape (FAUNA-2026-12-14.md checklist 11, densitycheck.py): texels per block =
# 16 x DENS / client size, at most 160 for adults (vanilla's finest, the butterfly) and 320 for the young. Vanilla's mammals sit
# at 32. The young have their own skins on their own grid (the adult's would be 440-860 per block at their size).
DENS = {"rattlesnake": 8,            # sizes 0.92-1.08: 119-139 per block
        "rattlesnake-horned": 5.4,   # the sidewinder, size 0.62: 139 nominal (thin faces round up: 6 measured 161, 5.8 168 with the round 6 head)
        "fencelizard": 8.5,          # 0.93: 146 (round 5: 8 x 4 texels on the back for 3 V chevrons)
        "hornedlizard-coast": 7,     # 0.88: 127
        "hornedlizard-desert": 7,    # 0.74: 151
        "rattlesnake-baby": 4,       # 0.29: 221 (and 0.2: 320)
        "rattlesnake-horned-baby": 4,
        "fencelizard-baby": 7,       # 0.372: 301
        "hornedlizard-coast-baby": 4,    # 0.264: 242
        "hornedlizard-desert-baby": 4}   # 0.222: 288


def models():
    """{shape name: (Model, anims)}; packing is deterministic, so a skin painted on its model fits the shape written from it.
    Juveniles (SH.juvenile: their own proportions) are packed and painted on their own, at their own density."""
    builders = {"rattlesnake": (SH.snake, False), "rattlesnake-horned": (SH.snake, True), "fencelizard": (SH.fencelizard,),
                "hornedlizard-coast": (SH.hornedlizard, "coast"), "hornedlizard-desert": (SH.hornedlizard, "desert")}
    out = {}
    for name, (fn, *args) in builders.items():
        for nm, (m, anims) in ((name, fn(*args)), (name + "-baby", SH.juvenile(fn, *args))):
            m.dens = DENS[nm]
            m.pack()
            out[nm] = (m, anims)
    return out


def save_png(a, path):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8), "RGBA").save(path)


def build_art():
    """Shapes and skins: since the fauna rework of 2026-12-21 make_squamates_f3.py's (the old builders below are kept for reference)."""
    import make_squamates_f3 as F3
    F3.build_art(SHP, TEX)


def build_art_r1():
    ms = models()
    skins = {}
    for sfx in ("", "-baby"):
        for t in SNAKE_TYPES:
            name = ("rattlesnake-horned" if t == "sidewinder" else "rattlesnake") + sfx
            skins[f"rattlesnake-{t}{sfx}"] = (name, PA.snake_skin(ms[name][0], t))
        for sex in (("male", "female") if not sfx else ("female",)):      # hatchlings have no blue yet
            skins[f"fencelizard-{sex}{sfx}"] = ("fencelizard" + sfx, PA.fencelizard_skin(ms["fencelizard" + sfx][0], sex))
        for k in HORNED_TYPES:
            skins[f"hornedlizard-{k}{sfx}"] = (f"hornedlizard-{k}{sfx}", PA.hornedlizard_skin(ms[f"hornedlizard-{k}{sfx}"][0], k))
    default = {"rattlesnake": "rattlesnake-northernpacific", "rattlesnake-horned": "rattlesnake-sidewinder",
               "fencelizard": "fencelizard-male", "hornedlizard-coast": "hornedlizard-coast", "hornedlizard-desert": "hornedlizard-desert",
               "rattlesnake-baby": "rattlesnake-northernpacific-baby", "rattlesnake-horned-baby": "rattlesnake-sidewinder-baby",
               "fencelizard-baby": "fencelizard-female-baby", "hornedlizard-coast-baby": "hornedlizard-coast-baby",
               "hornedlizard-desert-baby": "hornedlizard-desert-baby"}
    for name, (m, anims) in ms.items():
        dump(m.to_shape(anims, REF + default[name]), SHP / f"{name}.json")
    for tex, (_, img) in skins.items():
        save_png(img, TEX / f"{tex}.png")
    return ms


# ------------------------------------------------------------------------------------------------ entities

def anim(code, animation=None, speed=1.0, weight=None, blend="Average", **kw):
    a = {"code": code, "animation": animation or code, "animationSpeed": speed, "blendMode": blend}
    if weight:
        a["weight"] = weight
    a.update(kw)
    return a


def spawn(tries, chance, cap, grp, cap_code, min_t=14, max_t=42):
    """Placeholder climate (Wildlife.Own sets heights, temperatures and rain); runtime by day and by the current temperature.
    No light cap in the worldgen row: worldgen reads the light before the chunk is lit, and a cap of 8 kept every reptile off open ground."""
    wg = {"TriesPerChunk": {"avg": tries, "var": 0}, "tryOnlySurface": True,
          "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]},
          "insideBlockCodes": ["game:air", "game:tallgrass-*", "game:snowlayer-1"],
          "minTemp": 5, "maxTemp": 30, "minRain": 0, "maxRain": 0.8, "maxForest": 0.6, "minY": 0.98, "maxY": 99}
    rt = {"group": "neutral", "chance": chance, "maxQuantity": cap,
          "maxQuantityByGroup": {"code": f"{D}:{cap_code}-*", "maxQuantity": cap * 2}, "MinDistanceToPlayer": 18,
          "tryOnlySurface": True, "groupSize": {"dist": "verynarrowgaussian", "avg": grp[0], "var": grp[1]},
          "minLightLevel": 11, "lightLevelType": "TimeOfDaySunLight", "climateValueMode": "NowValues",
          "insideBlockCodes": ["game:air", "game:tallgrass-*"],
          "minTemp": min_t, "maxTemp": max_t, "minRain": 0, "maxRain": 0.8, "maxForest": 0.6, "minY": 0.98, "maxY": 99}
    return {"worldgen": wg, "runtime": rt}


def base_entity(code, tags, vgroups, hitbox, dead_hitbox, eye, weight):
    return {"code": code, "class": "EntityAgent", "tags": tags, "weight": weight, "variantgroups": vgroups,
            "hitboxSize": hitbox, "deadHitboxSize": dead_hitbox, "eyeHeight": eye, "knockbackResistance": 0.3,
            "attributes": {"handbook": {"groupcode": f"creaturegroup-{code}"}}, "drops": []}


def client(shape_by, tex, size_by, anims, harvest):
    beh = [{"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251},
           {"code": "floatupwhenstuck", "onlyWhenDead": True}, {"code": "interpolateposition"}]
    if harvest:
        beh.append({"code": "harvestable"})
    beh.append({"code": "despawn", "minPlayerDistance": 8, "belowLightLevel": 6, "minSeconds": 300})
    return {"renderer": "Shape", "shapeByType": shape_by, "texturesByType": tex, "sizeByType": size_by, "behaviors": beh,
            "animations": anims}


def server(hp, tasks, harvest=None, extra=()):
    beh = [{"code": "repulseagents"}, {"code": "controlledphysics", "stepHeight": 1.1251},
           {"code": "despawn", "minPlayerDistance": 8, "belowLightLevel": 6, "minSeconds": 300},
           {"code": "health", "currenthealth": hp, "maxhealth": hp}]
    if harvest is not None:
        beh += [{"code": "deaddecay", "hoursToDecay": 48, "decayedBlock": "game:carcass-tiny"},
                {"code": "harvestable", "drops": harvest}]
    beh += [{"code": "floatupwhenstuck", "onlyWhenDead": True}, {"code": "breathe"},
            {"code": "emotionstates", "states": [{"code": "fleeondamage", "duration": 10, "chance": 1, "slot": 0, "priority": 1,
                                                    "accumType": "max"}]},
            *extra,
            {"code": "taskai", "aiCreatureType": "LandCreature", "aitasks": tasks},
            {"code": "entitystatetags"}]
    return {"behaviors": beh}


def night_sleep(anim_code, near, prio=1.35):
    return {"code": "idle", "priority": prio, "priorityForCancel": prio + 0.03, "minduration": 200000, "maxduration": 600000,
            "mincooldown": 10000, "maxcooldown": 30000, "animation": anim_code,
            "duringDayTimeFrames": [{"fromHour": 20, "toHour": 24}, {"fromHour": 0, "toHour": 6}],
            "stopOnNearbyEntityCodes": near, "stopRange": 3, "stopOnHurt": True}


def rattlesnake(age):
    adult = age == "adult"
    e = base_entity("rattlesnake", ["animal", "huntable", age, "habitat-land"],
                    [{"code": "type", "states": SNAKE_TYPES}, {"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}],
                    {"x": 0.55, "y": 0.18} if adult else {"x": 0.25, "y": 0.08},
                    {"x": 0.7, "y": 0.1} if adult else {"x": 0.3, "y": 0.05}, 0.12 if adult else 0.05, 0.8 if adult else 0.03)
    e["attributes"]["handbook"]["trappableGroupCode"] = "creaturegroup-rattlesnake-{age}"
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.4, "trapDestroyChance": 0.0}}
    sfx = "" if adult else "-baby"      # juveniles have their own proportions (make_squamates_shapes.juvenile)
    shape_by = {"*-sidewinder-*": {"base": REF + "rattlesnake-horned" + sfx}, "*": {"base": REF + "rattlesnake" + sfx}}
    tex = {"*": {"skin": {"base": REF + "rattlesnake-{type}" + sfx}}}
    size_by = {f"*-{t}-*": SNAKE_SIZE[t] for t in SNAKE_TYPES} if adult else SNAKE_BABY
    anims = [anim("hurt", speed=2, weight=10, blend="AddAverage"),
             anim("die", weight=10, triggeredBy={"onControls": ["dead"]}),
             anim("idle", blend="Average", easeOutSpeed=4, triggeredBy={"defaultAnim": True}),
             anim("sleep", easeInSpeed=3, easeOutSpeed=3),
             anim("walk", easeInSpeed=4, easeOutSpeed=4, supressDefaultAnimation=True),
             anim("run", "walk", speed=2.4, easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True),
             anim("rattle", easeInSpeed=4, easeOutSpeed=2, supressDefaultAnimation=True),
             anim("attack", speed=1.4, weight=10, easeInSpeed=10, easeOutSpeed=4, supressDefaultAnimation=True)]
    e["client"] = client(shape_by, tex, size_by, anims, harvest=True)
    near = PREDATORS
    tasks = [
        # the strike: only what comes within reach (no seeking), poison damage that armour does not stop; small bites by
        # neonates. Vanilla has no lingering venom without code (round doc, "For the coordinator")
        {"code": "meleeattack", "priority": 2.0, "entityCodes": PREDATORS + ["hare-*"], "damage": 2.5 if adult else 0.75,
         "damageTier": 0, "damageType": "Poison", "minDist": 0.9 if adult else 0.5, "minVerDist": 0.8, "slot": 1,
         "attackDurationMs": 800, "damagePlayerAtMs": 260, "mincooldown": 1500, "maxcooldown": 2600,
         "animation": "attack", "animationSpeed": 1.4, "sound": RATTLE, "soundRange": 14},
        {"code": "fleeentity", "priority": 1.9, "entityCodes": PREDATORS, "movespeed": 0.026, "seekingRange": 12,
         "fleeDurationMs": 5000, "animation": "run", "animationSpeed": 2.4, "whenInEmotionState": "fleeondamage"},
        # the warning: whatever comes within about 2.5 blocks is faced and rattled at (a zero-damage "attack" of type Heal:
        # vanilla's melee task turns to the target and plays its animation and sound; the Heal does nothing to the target)
        {"code": "meleeattack", "priority": 1.6, "entityCodes": BIG, "damage": 0, "damageType": "Heal", "knockbackStrength": 0,
         "minDist": 2.6 if adult else 1.4, "minVerDist": 1.5, "attackAngleRangeDeg": 35, "attackDurationMs": 1900,
         "damagePlayerAtMs": 1850, "mincooldown": 0, "maxcooldown": 150, "animation": "rattle", "sound": RATTLE,
         "soundRange": 16},
        {"code": "getoutofwater", "priority": 1.4, "movespeed": 0.012, "animation": "walk", "animationSpeed": 1.6},
        night_sleep("sleep", near),
        # basking or waiting in ambush, coiled, most of the day
        {"code": "idle", "priority": 1.2, "priorityForCancel": 1.35, "minduration": 30000, "maxduration": 150000,
         "mincooldown": 4000, "maxcooldown": 25000, "animation": "idle", "stopOnNearbyEntityCodes": near, "stopRange": 2.5,
         "stopOnHurt": True},
        {"code": "wander", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": 0.005, "animation": "walk",
         "animationSpeed": 1.0, "temperatureRange": [10, 45]},
        {"code": "lookaround", "priority": 0.5},
    ]
    harvest = [{"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": 0.6 if adult else 0.1, "var": 0.2 if adult else 0}}]
    grow = []
    if not adult:
        grow = [{"code": "grow", "hoursToGrow": 2400, "adultEntityCodes": [f"{D}:rattlesnake-{{type}}-adult-{{gender}}"]}]
    e["server"] = server(1.5 if not adult else 5, tasks, harvest, grow)
    e["sounds"] = {"hurt": RATTLE, "death": RATTLE}
    if adult:
        e["server"]["spawnconditionsByType"] = {f"*-{t}-*": spawn(0.02, 0.0004, 2, (1, 0), f"rattlesnake-{t}") for t in SNAKE_TYPES}
    return e


def lizard_anims(pushup):
    a = [anim("hurt", speed=2, weight=10, blend="AddAverage"),
         anim("die", weight=10, triggeredBy={"onControls": ["dead"]}),
         anim("idle", blend="AddAverage", easeOutSpeed=4, triggeredBy={"defaultAnim": True}),
         anim("walk", speed=1.4, easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True),
         anim("run", "walk", speed=3.6, easeInSpeed=8, easeOutSpeed=8, supressDefaultAnimation=True),
         anim("bask", easeInSpeed=3, easeOutSpeed=3, supressDefaultAnimation=True)]
    if pushup:
        a.append(anim("pushup", speed=1.2, easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True))
    return a


def lizard_tasks(flee_range, flee_speed, wander, pushup):
    near = foes("lizard", None, PREDATORS)
    t = [{"code": "fleeentity", "priority": 2.0, "entityCodes": near + ["rattlesnake-*"], "movespeed": flee_speed,
          "seekingRange": flee_range, "fleeingDistance": flee_range + 6, "fleeDurationMs": 3000, "instafleeOnDamageChance": 1,
          "animation": "run", "animationSpeed": 3.6},
         {"code": "getoutofwater", "priority": 1.4, "movespeed": 0.015, "animation": "walk", "animationSpeed": 2},
         night_sleep("bask", near)]
    if pushup:  # the fence lizard's territorial push-ups, by day
        t.append({"code": "idle", "priority": 1.3, "priorityForCancel": 1.35, "minduration": 1600, "maxduration": 1600,
                  "mincooldown": 8000, "maxcooldown": 40000, "animation": "pushup",
                  "duringDayTimeFrames": [{"fromHour": 8, "toHour": 18}]})
    t += [
        # basking on a warm rock, morning and late afternoon (and on any cool day)
        {"code": "idle", "priority": 1.2, "priorityForCancel": 1.35, "minduration": 20000, "maxduration": 90000,
         "mincooldown": 5000, "maxcooldown": 20000, "animation": "bask", "stopOnNearbyEntityCodes": near, "stopRange": flee_range + 1,
         "stopOnHurt": True, "duringDayTimeFrames": [{"fromHour": 7, "toHour": 11}, {"fromHour": 15, "toHour": 19}]},
        {"code": "idle", "priority": 1.1, "priorityForCancel": 1.35, "minduration": 1500, "maxduration": 5000,
         "mincooldown": 3000, "maxcooldown": 15000, "animation": "idle"},
        {"code": "wander", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": wander, "animation": "walk",
         "animationSpeed": 1.4, "temperatureRange": [12, 45]},
        {"code": "lookaround", "priority": 0.5}]
    return t


def fencelizard(age):
    adult = age == "adult"
    e = base_entity("fencelizard", ["animal", "huntable", age, "habitat-land"],
                    [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}],
                    {"x": 0.24, "y": 0.08} if adult else {"x": 0.12, "y": 0.04},
                    {"x": 0.24, "y": 0.06} if adult else {"x": 0.12, "y": 0.03}, 0.04 if adult else 0.02, 0.015 if adult else 0.002)
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.3, "trapDestroyChance": 0.0}}
    tex = {"*-male": {"skin": {"base": REF + "fencelizard-male"}}, "*": {"skin": {"base": REF + "fencelizard-female"}}} if adult else \
        {"*": {"skin": {"base": REF + "fencelizard-female-baby"}}}    # hatchlings have no blue yet
    size = FENCE_SIZE if adult else FENCE_BABY
    e["client"] = client({"*": {"base": REF + "fencelizard" + ("" if adult else "-baby")}}, tex, {"*": size}, lizard_anims(True), harvest=False)
    grow = [] if adult else [{"code": "grow", "hoursToGrow": 1800, "adultEntityCodes": [f"{D}:fencelizard-adult-{{gender}}"]}]
    e["server"] = server(1 if adult else 0.5, lizard_tasks(4.5, 0.055, 0.012, True), extra=grow)
    if adult:
        e["server"]["spawnconditionsByType"] = {"*": spawn(0.06, 0.001, 4, (1, 1), "fencelizard", min_t=13)}
    return e


def hornedlizard(age):
    adult = age == "adult"
    e = base_entity("hornedlizard", ["animal", "huntable", age, "habitat-land"],
                    [{"code": "type", "states": HORNED_TYPES}, {"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}],
                    {"x": 0.16, "y": 0.06} if adult else {"x": 0.08, "y": 0.03},
                    {"x": 0.16, "y": 0.05} if adult else {"x": 0.08, "y": 0.03}, 0.03 if adult else 0.015, 0.025 if adult else 0.002)
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.6, "trapDestroyChance": 0.0}}
    shape_by = {f"*-{k}-*": {"base": REF + f"hornedlizard-{k}" + ("" if adult else "-baby")} for k in HORNED_TYPES}
    tex = {"*": {"skin": {"base": REF + "hornedlizard-{type}" + ("" if adult else "-baby")}}}
    size_by = {f"*-{k}-*": (HORNED_SIZE if adult else HORNED_BABY)[k] for k in HORNED_TYPES}
    e["client"] = client(shape_by, tex, size_by, lizard_anims(False), harvest=False)
    grow = [] if adult else [{"code": "grow", "hoursToGrow": 2400, "adultEntityCodes": [f"{D}:hornedlizard-{{type}}-adult-{{gender}}"]}]
    # a horned lizard trusts its camouflage: it freezes until you are almost on it, then scuttles a short way
    e["server"] = server(1 if adult else 0.5, lizard_tasks(2.0, 0.03, 0.007, False), extra=grow)
    if adult:
        e["server"]["spawnconditionsByType"] = {f"*-{k}-*": spawn(0.02, 0.0005, 2, (1, 0), f"hornedlizard-{k}", min_t=16) for k in HORNED_TYPES}
    return e


def write_entities():
    ent = WC / "entities" / "reptile"
    for age in ("adult", "baby"):
        dump(rattlesnake(age), ent / f"rattlesnake-{age}.json")
        dump(fencelizard(age), ent / f"fencelizard-{age}.json")
        dump(hornedlizard(age), ent / f"hornedlizard-{age}.json")


# ------------------------------------------------------------------------------------------------ items, lang

SFX = {"adult": "", "baby": "-baby"}


def codes():
    out = []
    for t in SNAKE_TYPES:
        for age in ("adult", "baby"):
            for g in ("male", "female"):
                out.append((f"rattlesnake-{t}-{age}-{g}", ("rattlesnake-horned" if t == "sidewinder" else "rattlesnake") + SFX[age], f"rattlesnake-{t}" + SFX[age]))
    for age in ("adult", "baby"):
        for g in ("male", "female"):
            out.append((f"fencelizard-{age}-{g}", "fencelizard" + SFX[age], "fencelizard-male" if (age, g) == ("adult", "male") else "fencelizard-female" + SFX[age]))
    for k in HORNED_TYPES:
        for age in ("adult", "baby"):
            for g in ("male", "female"):
                out.append((f"hornedlizard-{k}-{age}-{g}", f"hornedlizard-{k}" + SFX[age], f"hornedlizard-{k}" + SFX[age]))
    return out


def write_items():
    cs = codes()
    gui = {"creature-rattlesnake-*": {"rotate": True, "translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 20, "y": -45, "z": 180},
                                      "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": 0.35},
           "creature-fencelizard-*": {"rotate": True, "translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 20, "y": -45, "z": 180},
                                      "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": 1.5},
           "creature-hornedlizard-*": {"rotate": True, "translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 20, "y": -45, "z": 180},
                                       "origin": {"x": 0.5, "y": 0.1, "z": 0.5}, "scale": 2.0}}
    hand = {"creature-rattlesnake-*": {"translation": {"x": -0.8, "y": -0.6, "z": -0.5}, "rotation": {"x": 0, "y": 90, "z": -20}, "scale": 0.18},
            "creature-*": {"translation": {"x": -1.0, "y": -0.7, "z": -0.6}, "rotation": {"x": -180, "y": 0, "z": -156}, "scale": 0.6}}
    item = {"code": "creature", "class": "ItemCreature", "maxstacksize": 64,
            "variantgroups": [{"code": "type", "states": [c for c, _, _ in cs]}],
            "shapeByType": {f"creature-{c}": {"base": REF + s} for c, s, _ in cs},
            "texturesByType": {f"creature-{c}": {"skin": {"base": REF + t}} for c, _, t in cs},
            "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
            "materialDensity": 600,
            "heldTpIdleAnimation": "holdbothhands",
            "guiTransformByType": gui, "tpHandTransformByType": hand}
    dump(item, WC / "itemtypes" / "creature" / "creature-squamates.json")


def lang():
    k = {}
    descs = {"rattlesnake": "Coils in the sun and buzzes its rattle when you come too close. Give it room: the strike is quick and venomous.",
             "fencelizard": "The blue-bellied lizard of every sunny rock, log and fence, bobbing push-ups at rivals.",
             "hornedlizard": "A flat, spiny lizard the colour of the sand it sits on; it trusts its camouflage and its crown of horns."}
    for code, _, _ in codes():
        kind = code.split("-")[0]
        parts = code.split("-")
        age, g = parts[-2], parts[-1]
        if kind == "rattlesnake":
            nm = SNAKE_NAMES[parts[1]]
            nm = nm + (" neonate" if age == "baby" else "")
            death = "Player {0} was bitten by a rattlesnake."
        elif kind == "fencelizard":
            nm = "Western fence lizard" + (" hatchling" if age == "baby" else "")
            death = "Player {0} was bitten by a fence lizard."
        else:
            nm = HORNED_NAMES[parts[1]] + (" hatchling" if age == "baby" else "")
            death = "Player {0} was squirted by a horned lizard."
        k[f"item-creature-{code}"] = f"{nm} ({g})"
        k[f"item-dead-creature-{code}"] = f"Dead {nm[0].lower() + nm[1:]} ({g})"
        k[f"deathmsg-{code.replace('-', '')}-1"] = death
    for kind, gname, young in (("rattlesnake", "Western rattlesnake", "neonate"), ("fencelizard", "Western fence lizard", "hatchling"),
                               ("hornedlizard", "Horned lizard", "hatchling")):
        k[f"itemdesc-creature-{kind}-*"] = descs[kind]
        for key, val in ((f"creaturegroup-{kind}", gname), (f"creaturegroup-{kind}-adult", gname),
                         (f"creaturegroup-{kind}-baby", f"{gname} {young}")):
            k[key] = val
            k["game:" + key] = val
        k[f"prefixandcreature-{kind}-*"] = "a " + gname.lower()
    p = WC / "lang" / "parts" / "squamates.json"
    p.write_text(json.dumps(k, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--art-to" in sys.argv:
        # shapes and skins only, into a scratch folder (render them with entityrender.py by path): for trying changes while a
        # rig run of ours is queued and the tree must not change
        out = Path(sys.argv[sys.argv.index("--art-to") + 1])
        SHP = out / "shapes"
        TEX = out / "textures"
        build_art()
        print("art written to", out)
        sys.exit(0)
    build_art()
    write_entities()
    write_items()
    lang()
    print("squamates done; run tools/assets/merge_lang.py")
