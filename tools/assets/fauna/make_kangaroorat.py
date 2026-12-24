"""Makes the desert kangaroo rat (Dipodomys deserti) for the Real World Asset Pack (fauna round 2, 2026-12-21,
docs/reviews/graphics/kangaroorat-f2.md): adult male and female, and young.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_kangaroorat.py [--art-to DIR]      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes/entity/animal/rodent/kangaroorat-{adult,baby}.json
    textures/entity/animal/rodent/kangaroorat-{adult-male,adult-female,baby}.png
    entities/animal/kangaroorat-{adult,baby}.json
    itemtypes/creature/creature-kangaroorat.json     the creative spawner items
    lang/parts/kangaroorat.json

Shape and animations: make_kangaroorat_shape.py; skins: make_kangaroorat_paint.py; entity, items and lang through make_treesquirrel.py's
writers with this file's table and AI. Texel grid: 2 PNG pixels a shape unit, 32 / size texels per block: 160 the adult, 200 the young.
"""
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import make_kangaroorat_paint as PA  # noqa: E402
import make_kangaroorat_shape as SH  # noqa: E402
import make_treesquirrel as MT  # noqa: E402
from make_treesquirrel_lib import dump  # noqa: E402
from foes import foes  # noqa: E402

SP = "kangaroorat"
SHP, TEX = MT.SHP, MT.TEX
TABLE = {SP: dict(
    name="desert kangaroo rat", young="young desert kangaroo rat",
    # client size: the adult 15 cm from nose to rump as it stands, the tail 20 cm (real: body 13-16 cm, tail 18-21 cm)
    size=dict(adult=0.2, baby=0.16), hitbox=dict(adult=(0.2, 0.15), baby=(0.15, 0.11)), eye=dict(adult=0.11, baby=0.08),
    weight=dict(adult=0.11, baby=0.04), hp=dict(adult=2, baby=1), gui=4.2,
    # 0.1 kg: half the pika's meat, no hide worth taking
    meat=dict(adult=(0.25, 0.25), baby=(0, 0)), hide=dict(adult=0, baby=0),
    climate=dict(minTemp=10, maxTemp=32, minRain=0, maxRain=0.28, minForest=0, maxForest=0.15),
    desc="It lives on dry seeds and never needs to drink. By day it sleeps in a plugged burrow; at dusk it bounds over the dunes on its long "
         "hind feet, steering with its tail, and drums on the sand to warn off snakes.")}
FOES = foes("kangaroorat", None, MT.FOES)
DAY = [{"fromHour": 7, "toHour": 17.5}]


def build_art():
    for age, P in (("adult", SH.RAT), ("baby", SH.PUP)):
        m = SH.rat(P)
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
        a("walk", 1.7, **quick), a("run", 2.0, **quick), a("sleep", 0.5, **slow), a("eat", 1.6, **slow), a("wash", 1.5, **slow),
        a("sniff", 1.3, **slow), a("dig", 1.6, **slow), a("drum", 2.0, **{**slow, "easeInSpeed": 8})]


def tasks(sp, age, old):
    adult = age == "adult"
    keep = {t["code"]: copy.deepcopy(t) for t in old if t["code"] in ("getoutofwater", "seekfoodandeat", "wander", "lookaround")}
    sleep = copy.deepcopy(next(t for t in old if t.get("animation") == "Sleep"))
    # a night animal: it sleeps the day away, and wakes when something comes near
    sleep.update(animation="sleep", stopOnNearbyEntityCodes=FOES, stopRange=4, duringDayTimeFrames=DAY)
    keep["getoutofwater"].update(movespeed=0.02, animation="run", animationSpeed=1.6)
    keep["seekfoodandeat"].update(movespeed=0.02, animation="walk", animationSpeed=1.8, eatAnimation="eat", eatTime=3)
    keep["wander"].update(movespeed=0.02, animation="walk", animationSpeed=1.8, maxDistanceToSpawn=30)
    keep["wander"].pop("preferredLightLevel", None)
    idle = lambda anim, prio, dur, cool, **kw: {"code": "idle", "id": anim, "priority": prio, "priorityForCancel": 1.35, "minduration": dur[0],
                                                "maxduration": dur[1], "mincooldown": cool[0], "maxcooldown": cool[1], "animation": anim, **kw}
    # it lets one come close (5 blocks), then leaves in bounds far too quick to follow
    t = [{"code": "fleeentity", "entityCodes": FOES, "priority": 2, "movespeed": 0.075 if adult else 0.05, "seekingRange": 5, "fleeingDistance": 16,
          "instafleeOnDamageChance": 1, "animation": "run", "animationSpeed": 2.2}]
    if not adult:
        t.append({"code": "stayclosetoentity", "priority": 1.42, "entityCode": f"{sp}-adult-female", "movespeed": 0.03, "animationSpeed": 1.8,
                  "maxDistance": 3, "searchRange": 20, "animation": "run"})
    return t + [keep["getoutofwater"], sleep,
                idle("drum", 1.3, (1500, 3500), (15000, 60000)),
                keep["seekfoodandeat"],
                idle("wash", 1.2, (3000, 7000), (10000, 40000)),
                idle("sniff", 1.2, (2500, 2500), (6000, 20000)),
                idle("dig", 1.15, (2500, 5000), (12000, 40000)),
                idle("eat", 1.15, (4000, 9000), (8000, 40000)),
                {**idle("idle", 1.1, (1000, 4000), (2000, 20000)), "priorityForCancel": 1.2},
                keep["wander"], keep["lookaround"]]


def entity(age):
    e = MT.entity(SP, age, TABLE, client_anims(), tasks)
    e["sounds"].pop("idle", None)                                          # it has no voice worth hearing: it drums
    e["idleSoundChance"] = 0
    for b in e["server"]["behaviors"]:
        if b["code"] == "harvestable" and age == "baby":
            b["drops"] = []
        elif b["code"] == "multiply":
            b.update(spawnQuantityMin=2, spawnQuantityMax=4)
    sc = e["server"].get("spawnconditionsByType")
    if sc:
        # lives alone; the runtime spawner brings it out from dusk to dawn, with the skunk's and opossum's light rule
        for part in ("worldgen", "runtime"):
            sc["*-adult-male"][part]["groupSize"] = {"dist": "verynarrowgaussian", "avg": 1, "var": 0.5}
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
    print("kangaroo rat done; run tools/assets/merge_lang.py")
