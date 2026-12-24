"""Makes five harmless snakes for the Real World Asset Pack (fauna round 2, 2026-12-21, docs/reviews/graphics/snakes-f2.md): gopher snake
(Pituophis catenifer), common garter snake (Thamnophis sirtalis, the red-spotted coast form), California kingsnake (Lampropeltis
californiae), California mountain kingsnake (L. zonata / multifasciata) and desert rosy boa (Lichanura orcutti).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_snakes.py [--art-to DIR] [--sound]      (then tools/assets/merge_lang.py)

Writes, in realworldassets/assets/realworldassets/:
    shapes and textures entity/animal/reptile/{gophersnake,gartersnake,kingsnake-california,kingsnake-mountain,rosyboa}[-baby]
    entities/reptile/{gophersnake,gartersnake,kingsnake,rosyboa}-{adult,baby}.json
    itemtypes/creature/creature-snakes.json, lang/parts/snakes.json
    --sound: sounds/creature/gophersnake/hiss{1,2}.ogg, filtered noise made here (needs ffmpeg), nobody's recording

One model with other numbers: make_snakes_shapes.py; skins: make_snakes_paint.py; toolkit: make_lizards_lib.py. Behaviors and tasks are
the squamates' (make_squamates.py, imported, not changed). Texel grid: 2 PNG pixels a unit; 128 texels a block for the gopher snake, 160
for the others, 320 for the hatchlings.
"""
import json
import subprocess
import sys
import tempfile
import wave as wavefile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from make_lizards_lib import dump  # noqa: E402
from make_mustelids_lib import young  # noqa: E402
from foes import foes  # noqa: E402
import make_snakes_paint as PA  # noqa: E402
import make_snakes_shapes as SH  # noqa: E402
import make_squamates as SQ  # noqa: E402

D = "realworldassets"
WC = HERE.parents[2] / "realworldassets" / "assets" / D
SHP = WC / "shapes" / "entity" / "animal" / "reptile"
TEX = WC / "textures" / "entity" / "animal" / "reptile"
REF = f"{D}:entity/animal/reptile/"
AGES = ("adult", "baby")
HISS = f"{D}:creature/gophersnake/hiss*"
MICE = ["fieldmus*", "chipmunk-*", "kangaroorat-*", "groundsquirrel-baby-*", *young("cottontail"), "pika-baby-*"]
LIZARDS = ["fencelizard-*", "alligatorlizard-*"]

# flee: (range in blocks, movespeed); wander: movespeed; temp: the air temperatures in which it is about; prey: entity code paths
SPECIES = {
    "gophersnake": dict(name="Gopher snake", hp=4, weight=0.6, flee=(4, 0.018), wander=0.005, hitbox=(0.55, 0.12), temp=(12, 38), grow=9600,
                        prey=MICE, desc="Big, blotched and harmless. Cornered, it flattens its head, hisses and shakes its tail in dry leaves, and many a rattlesnake was only this."),
    "gartersnake": dict(name="Common garter snake", hp=2, weight=0.15, flee=(5, 0.02), wander=0.006, hitbox=(0.35, 0.08), temp=(8, 34), grow=4800,
                        prey=[], desc="Three pale stripes down a dark back, red flecks between them. Quick through wet grass, never far from water."),
    "kingsnake-california": dict(name="California kingsnake", hp=3, weight=0.35, flee=(3.5, 0.015), wander=0.005, hitbox=(0.48, 0.1), temp=(12, 38), grow=7200,
                                 prey=["gophersnake-baby-*", "gartersnake-*", *LIZARDS, "fieldmus*"], kills=["rattlesnake-*"],
                                 desc="Banded dark and cream from neck to tail. It eats other snakes, rattlesnakes among them, and their venom does it no harm."),
    "kingsnake-mountain": dict(name="California mountain kingsnake", hp=2, weight=0.18, flee=(3, 0.010), wander=0.004, hitbox=(0.4, 0.08), temp=(10, 32), grow=7200,
                               prey=["gartersnake-baby-*", *LIZARDS], desc="Rings of red, black and white, with a black snout. Bright as a coral snake and quite harmless, under the logs of mountain woods."),
    "rosyboa": dict(name="Desert rosy boa", hp=3, weight=0.3, flee=(3, 0.006), wander=0.003, hitbox=(0.35, 0.1), temp=(15, 38), grow=9600,
                    prey=[], desc="A small, stout, gentle boa with three rust-brown stripes. Too slow to flee, it hides its head in a ball of coils."),
}
BPS = 90.0      # blocks a second per unit of movespeed (docs/reviews/graphics/equids-r2.md, ride run 23996: 0.020 is 1.7 m/s)
_RIG = {}


def rig(sp, age):
    if (sp, age) not in _RIG:
        m = SH.build(sp, age == "baby")
        m.pack()
        _RIG[sp, age] = m
    return _RIG[sp, age]


def art_name(sp, age):
    return sp + ("-baby" if age == "baby" else "")


def build_art():
    for sp in SPECIES:
        for age in AGES:
            m = rig(sp, age)
            root = m.by[m.nodes[m.root]]
            n = art_name(sp, age)
            dump(m.shape(SH.anims(m), REF + n, attach={"Center": tuple(float(v) for v in root.size / 2)}), SHP / f"{n}.json")
            TEX.mkdir(parents=True, exist_ok=True)
            Image.fromarray(m.paint(lambda F: PA.PAINT[sp](F, m)).astype(np.uint8), "RGBA").save(TEX / f"{n}.png")


def speed(sp, age, gait, movespeed):
    """The animation speed at which the body runs along its own curve and does not slide over the ground."""
    m = rig(sp, age)
    return round(movespeed * BPS / (SH.travel(m, gait) * m.c["size"] / 16) * SH.GAIT[gait][2] / 30, 2)


# ------------------------------------------------------------------------------------------------ entities

def entity(code, age):
    """One entity file: a species, or both kingsnakes (a type each)."""
    kinds = [s for s in SPECIES if s.split("-")[0] == code]
    c = SPECIES[kinds[0]]
    typed = len(kinds) > 1
    adult = age == "adult"
    k = 1 if adult else 0.4
    groups = ([{"code": "type", "states": [s.split("-")[1] for s in kinds]}] if typed else []) + \
        [{"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    hx, hy = c["hitbox"]
    e = SQ.base_entity(code, ["animal", "huntable", age, "habitat-land"], groups, {"x": round(hx * k, 3), "y": round(hy * k, 3)},
                       {"x": round(hx * k, 3), "y": round(hy * k * 0.7, 3)}, round(hy * k * 0.7, 3), round(c["weight"] * (1 if adult else 0.06), 4))
    e["attributes"]["trappable"] = {"small": {"trapChance": 0.4, "trapDestroyChance": 0.0}}
    by = {s: f"*-{s.split('-')[1]}-*" if typed else "*" for s in kinds}
    A = SQ.anim
    slow = dict(easeInSpeed=3, easeOutSpeed=3, supressDefaultAnimation=True)
    anims = [A("hurt", speed=2, weight=10, blend="AddAverage"), A("die", speed=1.2, weight=10, triggeredBy={"onControls": ["dead"]}),
             A("idle", easeOutSpeed=4, triggeredBy={"defaultAnim": True}),
             A("walk", easeInSpeed=4, easeOutSpeed=4, supressDefaultAnimation=True), A("run", easeInSpeed=6, easeOutSpeed=6, supressDefaultAnimation=True),
             A("bask", **slow)]
    if adult and c["prey"]:
        anims.append(A("attack", weight=10, easeInSpeed=8, easeOutSpeed=4, supressDefaultAnimation=True))
    if code == "gophersnake":
        anims.append(A("defend", easeInSpeed=5, easeOutSpeed=3, supressDefaultAnimation=True))
    e["client"] = SQ.client({by[s]: {"base": REF + art_name(s, age)} for s in kinds}, {by[s]: {"skin": {"base": REF + art_name(s, age)}} for s in kinds},
                            {by[s]: rig(s, age).c["size"] for s in kinds}, anims, harvest=True)
    grow = [] if adult else [{"code": "grow", "hoursToGrow": c["grow"], "adultEntityCodes": [f"{D}:{code}-{'{type}-' if typed else ''}adult-{{gender}}"]}]
    harvest = [{"type": "item", "code": "game:bushmeat-raw", "quantity": {"avg": round(c["weight"] * (0.8 if adult else 0.1), 2), "var": 0.1 if adult else 0}}]
    e["server"] = SQ.server(c["hp"] if adult else 0.5, tasks(kinds, age), harvest, grow)
    if typed:                                             # the kingsnakes differ in pace, warmth and prey: the taskai a type each
        beh = e["server"]["behaviors"]
        i = next(i for i, b in enumerate(beh) if b["code"] == "taskai")
        beh[i].pop("aitasks")
        beh[i]["aitasksByType"] = {by[s]: tasks([s], age) for s in kinds}
        hp = next(b for b in beh if b["code"] == "health")
        for key in ("currenthealth", "maxhealth"):
            hp.pop(key)
            hp[key + "ByType"] = {by[s]: SPECIES[s]["hp"] if adult else 0.5 for s in kinds}
    if adult:
        e["server"]["spawnconditionsByType"] = {by[s]: SQ.spawn(0.03, 0.0006, 2, (1, 0), s, min_t=SPECIES[s]["temp"][0], max_t=SPECIES[s]["temp"][1]) for s in kinds}
    return e


def at(old):
    """The key that follows attributesByType in an entity file."""
    keys = list(old)
    return keys[keys.index("attributesByType") + 1]


def tasks(kinds, age):
    sp = kinds[0]
    c, adult = SPECIES[sp], age == "adult"
    k = 1 if adult else 0.5
    near = foes(sp.split("-")[0], age, SQ.PREDATORS)
    flee, wander = c["flee"][1] * k, c["wander"] * k
    sp_run, sp_walk = speed(sp, age, "run", flee), speed(sp, age, "walk", wander)
    t = []
    if sp == "gophersnake":
        # the bluff, before it flees: a "melee attack" without damage (type Heal), the rattlesnake's warning: the task turns to the
        # intruder and plays its animation and sound, and nothing else happens
        t.append({"code": "meleeattack", "id": "bluff", "priority": 2.1, "entityCodes": SQ.BIG, "damage": 0, "damageType": "Heal", "knockbackStrength": 0,
                  "minDist": 1.8 if adult else 1.0, "minVerDist": 1.5, "attackAngleRangeDeg": 35, "attackDurationMs": 2400, "damagePlayerAtMs": 2350,
                  "mincooldown": 9000, "maxcooldown": 16000, "animation": "defend", "sound": HISS, "soundRange": 14})
        # hurt and not yet away: the same display (also the way the rig photographs it: starttask defend)
        t.append({"code": "idle", "id": "defend", "priority": 1.95, "priorityForCancel": 1.97, "whenInEmotionState": "fleeondamage", "minduration": 2400,
                  "maxduration": 2400, "mincooldown": 9000, "maxcooldown": 16000, "animation": "defend", "sound": HISS, "soundRange": 14})
    t += [{"code": "fleeentity", "priority": 2.0, "entityCodes": near, "movespeed": flee, "seekingRange": c["flee"][0],
           "fleeingDistance": c["flee"][0] + 6, "fleeDurationMs": 4000, "instafleeOnDamageChance": 1, "animation": "run", "animationSpeed": sp_run},
          {"code": "getoutofwater", "priority": 1.4, "movespeed": wander * 2, "animation": "walk", "animationSpeed": sp_walk * 2}]
    if c["prey"] and adult:
        # the predators' own pair of tasks; now and then only, since a snake that has eaten rests for days
        if "kills" in c:                                  # a rattlesnake (5 health) dies in one hold: it would strike back for 2.5
            t.append({"code": "meleeattack", "priority": 1.65, "entityCodes": c["kills"], "damage": 5, "retaliateAttacks": False, "slot": 1, "mincooldown": 2500, "maxcooldown": 4000,
                      "minDist": 0.6, "minVerDist": 0.6, "attackDurationMs": 600, "damagePlayerAtMs": 250, "animation": "attack", "animationSpeed": 1.0})
        t += [{"code": "meleeattack", "priority": 1.6, "entityCodes": c["prey"], "damage": 1.5, "slot": 1, "mincooldown": 2500, "maxcooldown": 4000,
               "minDist": 0.6, "minVerDist": 0.6, "attackDurationMs": 600, "damagePlayerAtMs": 250, "animation": "attack", "animationSpeed": 1.0},
              {"code": "seekentity", "priority": 1.5, "entityCodes": c["prey"] + c.get("kills", []), "movespeed": flee * 0.8, "seekingRange": 6, "maxFollowTime": 10,
               "mincooldownHours": 6, "maxcooldownHours": 30, "animation": "run", "animationSpeed": round(sp_run * 0.8, 2)}]
    t.append(SQ.night_sleep("bask", near))
    t += [{"code": "idle", "priority": 1.2, "priorityForCancel": 1.35, "minduration": 20000, "maxduration": 90000, "mincooldown": 8000,
           "maxcooldown": 40000, "animation": "bask", "stopOnNearbyEntityCodes": near, "stopRange": c["flee"][0] + 1, "stopOnHurt": True,
           "duringDayTimeFrames": [{"fromHour": 7, "toHour": 11}, {"fromHour": 15, "toHour": 19}]},
          {"code": "idle", "priority": 1.1, "priorityForCancel": 1.35, "minduration": 4000, "maxduration": 20000, "mincooldown": 3000,
           "maxcooldown": 20000, "animation": "idle"},
          {"code": "wander", "priority": 1.0, "priorityForCancel": 1.35, "movespeed": wander, "animation": "walk", "animationSpeed": sp_walk,
           "temperatureRange": [c["temp"][0] - 3, 45]},
          {"code": "lookaround", "priority": 0.5}]
    return t


# ------------------------------------------------------------------------------------------------ items, lang, sound

def codes():
    return [(sp, age, g) for sp in SPECIES for age in AGES for g in ("male", "female")]


def write_items():
    cs = codes()
    code = lambda sp, age, g: f"creature-{sp}-{age}-{g}"
    gui = lambda scale: {"rotate": True, "translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 35, "y": -45, "z": 180},
                         "origin": {"x": 0.5, "y": 0.05, "z": 0.5}, "scale": scale}
    item = {"code": "creature", "class": "ItemCreature", "maxstacksize": 64,
            "variantgroups": [{"code": "type", "states": [f"{sp}-{age}-{g}" for sp, age, g in cs]}],
            "shapeByType": {code(*c): {"base": REF + art_name(c[0], c[1])} for c in cs},
            "texturesByType": {code(*c): {"skin": {"base": REF + art_name(c[0], c[1])}} for c in cs},
            "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
            "materialDensity": 600, "heldTpIdleAnimation": "holdbothhands",
            "guiTransformByType": {"creature-gophersnake-*": gui(0.48), "creature-*": gui(0.6)},
            "tpHandTransformByType": {"creature-*": {"translation": {"x": -0.8, "y": -0.6, "z": -0.5}, "rotation": {"x": 0, "y": 90, "z": -20}, "scale": 0.25}}}
    dump(item, WC / "itemtypes" / "creature" / "creature-snakes.json")


def lang():
    k = {}
    for sp, age, g in codes():
        nm = SPECIES[sp]["name"] + (" hatchling" if age == "baby" else "")
        low = nm if nm.startswith("California") else nm[0].lower() + nm[1:]
        k[f"item-creature-{sp}-{age}-{g}"] = f"{nm} ({g})"
        k[f"item-dead-creature-{sp}-{age}-{g}"] = f"Dead {low} ({g})"
        k[f"deathmsg-{sp.replace('-', '')}{age}{g}-1"] = f"Player {{0}} was bitten by a {low}."
    for sp, c in SPECIES.items():
        nm = c["name"]
        k[f"itemdesc-creature-{sp}-*"] = c["desc"]
        k[f"prefixandcreature-{sp}-*"] = "a " + (nm if nm.startswith("California") else nm[0].lower() + nm[1:])
    for code, nm in [(sp, c["name"]) for sp, c in SPECIES.items() if "-" not in sp] + [("kingsnake", "Kingsnake")]:
        for key, val in ((f"creaturegroup-{code}", nm), (f"creaturegroup-{code}-adult", nm), (f"creaturegroup-{code}-baby", nm + " hatchling")):
            k[key] = val
            k["game:" + key] = val
    p = WC / "lang" / "parts" / "snakes.json"
    p.write_text(json.dumps(k, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sounds():
    """The hiss: noise shaped to a band about 2 to 7 kHz that swells, wavers and dies away, over the dry rustle of the shaken tail."""
    rate = 44100
    for i, (secs, seed, low) in enumerate(((2.2, 5, 1900), (1.7, 11, 2300))):
        r = np.random.default_rng(seed)
        n = int(secs * rate)
        t = np.arange(n) / rate
        fr = np.fft.rfftfreq(n, 1 / rate)
        band = lambda a, b: np.fft.irfft(np.fft.rfft(r.standard_normal(n)) * np.exp(-((np.log(np.maximum(fr, 1)) - np.log(a)) / b) ** 2), n)
        hiss = band(low * 1.9, 0.62)
        hiss /= np.abs(hiss).max()
        env = np.minimum(1, t / 0.22) * np.minimum(1, (secs - t) / (secs * 0.45)) ** 1.4 * (1 + 0.18 * np.sin(2 * np.pi * 5.3 * t + seed))
        dry = band(4200, 0.35)
        dry /= np.abs(dry).max()
        ticks = np.clip(np.sin(2 * np.pi * 27 * t), 0, 1) ** 6 * np.minimum(1, t / 0.4) * np.minimum(1, (secs - t) / 0.4)
        x = 0.75 * hiss * env + 0.3 * dry * ticks
        x = (x / np.abs(x).max() * 0.6 * 32767).astype("<i2")
        out = WC / "sounds" / "creature" / "gophersnake" / f"hiss{i + 1}.ogg"
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "h.wav"
            with wavefile.open(str(p), "wb") as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
                w.writeframes(x.tobytes())
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-fflags", "+bitexact", "-i", str(p), "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "4",
                            "-fflags", "+bitexact", "-flags:a", "+bitexact", str(out)], check=True)


if __name__ == "__main__":
    if "--art-to" in sys.argv:                            # shapes and skins into a scratch folder, while a rig run of ours is queued
        out = Path(sys.argv[sys.argv.index("--art-to") + 1])
        SHP, TEX = out / "shapes", out / "textures"
        build_art()
        print("art written to", out)
        sys.exit(0)
    if "--sound" in sys.argv:
        sounds()
    build_art()
    for code in ("gophersnake", "gartersnake", "kingsnake", "rosyboa"):
        for age in AGES:
            out = WC / "entities" / "reptile" / f"{code}-{age}.json"
            e = entity(code, age)
            if out.exists():                              # the realms, which another script writes, stay
                old = json.loads(out.read_text(encoding="utf-8"))
                e["attributes"] = {**{k: v for k, v in old["attributes"].items() if k.startswith("biorealm")}, **e["attributes"]}
                if "attributesByType" in old:
                    e = {k: v for key in e for k, v in ([("attributesByType", old["attributesByType"])] if key == at(old) else []) + [(key, e[key])]}
            dump(e, out)
    write_items()
    lang()
    for sp in SPECIES:
        print(sp, {a: (speed(sp, a, "walk", SPECIES[sp]["wander"] * (1 if a == "adult" else .5)), speed(sp, a, "run", SPECIES[sp]["flee"][1] * (1 if a == "adult" else .5))) for a in AGES})
    print("snakes done; run tools/assets/merge_lang.py")
