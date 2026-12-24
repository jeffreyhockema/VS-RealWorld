"""Makes the northern flying squirrel (Glaucomys sabrinus) for the Real World Asset Pack (fauna round 2, 2026-12-21,
docs/reviews/graphics/flyingsquirrel-f2.md): adult male and female, and young.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_flyingsquirrel.py [--art-to DIR]      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/rodent/flyingsquirrel-{adult,baby}.json
    textures/entity/animal/rodent/flyingsquirrel-{adult-male,adult-female,baby}.png
    entities/animal/flyingsquirrel-{adult,baby}.json
    itemtypes/creature/creature-flyingsquirrel.json     the creative spawner items
    lang/parts/flyingsquirrel.json

Shape and animations: make_flyingsquirrel_shape.py; skins: make_flyingsquirrel_paint.py; entity, items and lang through make_treesquirrel.py's
writers with this file's table and AI. Texel grid: 2 PNG pixels a shape unit, 32 / size texels per block: 145 the adult, 188 the young.

The glide needs no code of ours: the game sets the "Fall" activity on any creature that drops faster than 3 blocks a second and starts the
client animation that names it; the "physics" attributes (read by the game's own gravity, drag and air modules) let it sink at about
6.5 blocks a second while it keeps its forward way, and fallDamageMultiplier 0 switches the landing's damage off.
"""
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import make_flyingsquirrel_paint as PA  # noqa: E402
import make_flyingsquirrel_shape as SH  # noqa: E402
import make_treesquirrel as MT  # noqa: E402
from make_treesquirrel_lib import dump  # noqa: E402
from foes import foes  # noqa: E402

SP = "flyingsquirrel"
SHP, TEX = MT.SHP, MT.TEX
TABLE = {SP: dict(
    name="northern flying squirrel", young="young northern flying squirrel",
    # client size: the adult 17 cm from nose to rump, the tail 14 cm (real: body 15-19 cm, tail 11-15 cm)
    size=dict(adult=0.22, baby=0.17), hitbox=dict(adult=(0.22, 0.13), baby=(0.16, 0.1)), eye=dict(adult=0.09, baby=0.07),
    weight=dict(adult=0.14, baby=0.05), hp=dict(adult=2, baby=1), gui=4.2,
    # 0.14 kg: like the pika's meat, no hide worth taking
    meat=dict(adult=(0.35, 0.25), baby=(0, 0)), hide=dict(adult=0, baby=0),
    climate=dict(minTemp=-4, maxTemp=14, minRain=0.4, maxRain=1, minForest=0.45, maxForest=1),
    desc="A soft, big-eyed squirrel of the old forest that few people ever see. It comes out after dark, digs for truffles, and sails from "
         "tree to tree on the skin between its legs.")}
FOES = foes("flyingsquirrel", None, MT.FOES)
# Sink about 6.5 blocks a second, reached within a second, and about 1.6 forward for each down at full flight. The client measures the fall
# from the positions it gets, at half the true speed when two arrive in one step, and "Fall" needs 3 blocks a second: at 5.1 (runs f2-1 and
# f2-2) it dropped out for a second at a time and the skin folded in mid-air; from 6 on even the halved speed passes.
PHYSICS = {"gravityFactor": 0.4, "airDragFallingFactor": 2.4, "airMovingStrength": 0.078}


def build_art():
    for age, P in (("adult", SH.FLYER), ("baby", SH.PUP)):
        m = SH.flyer(P)
        m.pack()
        dump(m.shape(SH.anims(m, P), MT.REF + MT.skin_name(SP, age, "male"), attach={"Hips": {"Center": tuple(v / 2 for v in P["hips"]["size"])}}),
             SHP / f"{SP}-{age}.json")
        for i, sex in enumerate(MT.SEXES if age == "adult" else ("male",)):
            img = m.paint(PA.paint(PA.Brush(sex if age == "adult" else "baby", seed=i, young=age == "baby")))
            Image.fromarray(img.astype(np.uint8), "RGBA").save(TEX / f"{MT.skin_name(SP, age, sex)}.png")


def client_anims():
    a = lambda code, speed=1.0, **kw: {"code": code, "animation": code, "animationSpeed": speed, "blendMode": "Average", **kw}
    slow = dict(easeInSpeed=4, easeOutSpeed=4, supressDefaultAnimation=True)
    quick = dict(easeInSpeed=9, easeOutSpeed=7, supressDefaultAnimation=True)
    return [c for c in MT.client_anims() if c["code"] in ("hurt", "die", "idle")] + [
        # the game's "Fall" blinks on and off as positions arrive (run f2-1), so the glide fades out slowly and outweighs the idle meanwhile; about a second after landing it is gone
        a("glide", 1.6, easeInSpeed=10, easeOutSpeed=3, supressDefaultAnimation=True, weight=20, triggeredBy={"onControls": ["Fall"]}),
        a("walk", 1.8, **quick), a("run", 2.2, **quick), a("sleep", 0.5, **slow), a("eat", 1.4, **slow), a("flatten", 0.8, **quick),
        a("sniff", 1.3, **slow), a("dig", 1.8, **slow)]


def tasks(sp, age, old):
    adult = age == "adult"
    keep = {t["code"]: copy.deepcopy(t) for t in old if t["code"] in ("getoutofwater", "seekfoodandeat", "wander", "lookaround")}
    sleep = copy.deepcopy(next(t for t in old if t.get("animation") == "Sleep"))
    # a night animal: it sleeps the day away, and wakes when something comes near
    sleep.update(animation="sleep", stopOnNearbyEntityCodes=FOES, stopRange=6, duringDayTimeFrames=[{"fromHour": 7, "toHour": 17.5}])
    keep["getoutofwater"].update(movespeed=0.02, animation="run", animationSpeed=1.8)
    keep["seekfoodandeat"].update(movespeed=0.016, animation="walk", animationSpeed=1.9, eatAnimation="eat", eatTime=3)
    keep["wander"].update(movespeed=0.016, animation="walk", animationSpeed=1.9, maxDistanceToSpawn=30)
    keep["wander"].pop("preferredLightLevel", None)
    idle = lambda anim, prio, dur, cool, **kw: {"code": "idle", "id": anim, "priority": prio, "priorityForCancel": 1.35, "minduration": dur[0],
                                                "maxduration": dur[1], "mincooldown": cool[0], "maxcooldown": cool[1], "animation": anim, **kw}
    t = [{"code": "fleeentity", "entityCodes": FOES, "priority": 2, "movespeed": 0.055 if adult else 0.04, "seekingRange": 9, "fleeingDistance": 30,
          "instafleeOnDamageChance": 1, "animation": "run", "animationSpeed": 2.4}]
    if not adult:
        t.append({"code": "stayclosetoentity", "priority": 1.42, "entityCode": f"{sp}-adult-female", "movespeed": 0.03, "animationSpeed": 2,
                  "maxDistance": 3, "searchRange": 20, "animation": "run"})
    return t + [keep["getoutofwater"], sleep,
                idle("flatten", 1.3, (2500, 6000), (25000, 90000), stopOnNearbyEntityCodes=["player"], stopRange=3),
                keep["seekfoodandeat"],
                idle("sniff", 1.2, (2500, 2500), (6000, 20000)),
                idle("dig", 1.15, (2500, 4500), (12000, 40000)),
                idle("eat", 1.15, (5000, 14000), (8000, 40000)),
                {**idle("idle", 1.1, (1000, 4000), (2000, 20000)), "priorityForCancel": 1.2},
                keep["wander"], keep["lookaround"]]


def entity(age):
    e = MT.entity(SP, age, TABLE, client_anims(), tasks)
    e["sounds"].pop("idle", None)                                          # a faint chirp too high to matter; silent
    e["idleSoundChance"] = 0
    e["fallDamageMultiplier"] = 0
    e["attributes"]["physics"] = dict(PHYSICS)
    for b in e["server"]["behaviors"]:
        if b["code"] == "harvestable" and age == "baby":
            b["drops"] = []
        elif b["code"] == "multiply":
            b.update(spawnQuantityMin=2, spawnQuantityMax=4)
    sc = e["server"].get("spawnconditionsByType")
    if sc:
        # the runtime spawner brings it out from dusk to dawn, with the skunk's and opossum's light rule
        sc["*-adult-male"]["runtime"].update(maxLightLevel=7, lightLevelType="TimeOfDaySunLight")
    return e


if __name__ == "__main__":
    if "--art-to" in sys.argv:
        SHP = TEX = Path(sys.argv[sys.argv.index("--art-to") + 1])
        SHP.mkdir(parents=True, exist_ok=True)
        build_art()
        print("art written to", SHP)
        sys.exit(0)
    build_art()
    for age_ in MT.AGES:
        dump(entity(age_), MT.WC / "entities" / "animal" / f"{SP}-{age_}.json")
    MT.write_items(TABLE)
    MT.lang(TABLE, SP)
    print("flying squirrel done; run tools/assets/merge_lang.py")
