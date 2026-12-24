"""Makes the feral horse and the feral burro of Real World Asset Pack (docs/GAMEPLAY.md, "Wildlife").

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_equid.py [--preview DIR] [--only shapes|textures|entities|items|lang]

Both are built from vanilla's elk, the one vanilla animal that is wild, tameable and rideable, so the taming and riding are
vanilla's own machinery (nothing in C#):

    wild foal (horse-<coat>-baby-*)  --fed 12 portions (grain, fruit mash, vegetables)-->  semitamedhorse-<coat>-<gender>-adult
    semitamed adult  --bridle (head) and saddle (back); ridden at the sprint gait on enough different days-->  tamedhorse-...
    tamed adult: the owner's; comes when called, rope-tieable, carries the vanilla tack (saddle, bridle, saddlebags, blanket,
    bedroll, lantern, weapons, pots), exactly like vanilla's tamed elk.

Everything is derived at generation time from vanilla's files (the elk's shapes, deer-adult, deer-baby, elk-tamed, elk-semitamed,
the creature item), so it keeps vanilla's behaviour, animations, speeds and sounds, with only the species' numbers changed:

    shapes/entity/equid/<kind>/{adult,baby}.json   elk's shape re-proportioned (make_equid_shape.py); same element names, so
                                                   every elk animation (and the rider's) drives it
    textures/entity/equid/<kind>/<coat>-{adult,baby}.png   elk's texture recoloured by luminance, hair and markings painted
    entities/equid/<kind>-{adult,baby}.json, semitamed<kind>.json, tamed<kind>.json
    itemtypes/creature/creature-equid.json         the creative spawner items, every coat and form (code creature, like vanilla's creature-mammal-hooved.json)
    patches/equid-prey.json                        wolves and bears hunt them (vanilla names its prey by wildcard in `game`)
    lang/parts/equids.json                         names (then tools/assets/merge_lang.py)

Real recordings of whinnies and brays come later; the sounds are the elk's and the deer's, `game:` prefixed.
"""
import argparse
import copy
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import make_equid_shape as S  # noqa: E402
import equid_paint as EP  # noqa: E402
import entityrender as er  # noqa: E402
from mods import CONTENT  # noqa: E402
from texlib import save  # noqa: E402
from vsjson import load  # noqa: E402

DOMAIN = "realworldassets"
VANILLA = Path(S.VANILLA)
ENT = VANILLA / "entities" / "animal" / "mammal" / "hooved"
TEXDIR = VANILLA / "textures" / "entity" / "animal" / "mammal" / "hooved" / "deer"

# ----------------------------------------------------------------------------- the species

HORSE_COATS = ["bay", "chestnut", "black", "grey", "dun", "palomino"]
BURRO_COATS = ["grey", "brown"]
COATS = {"horse": HORSE_COATS, "burro": BURRO_COATS}

SPECIES = {
    "horse": dict(
        weight=450, foal_weight=60, health=28, foal_health=9, carcass="game:carcass-large",
        meat=(18, 4), hide_large=2.0, hide_medium=0.0, fat=(2, 0.5), foal_meat=(4, 1), foal_hide_small=1.3,
        size=(0.92, 0.88), foal_size=0.92,     # batch 5: the foal on the rig at the adult's voxel scale (about 1.0 m)         # equids-r2: about 1.55 m at the withers (1.58 stallion, 1.51 mare)
        flee=0.09, flee_range=24, foal_flee=0.07,
        dmg=(10, 7), seat=-0.55, breaks=(20, 5),
        gaits=dict(walk=0.023, trot=0.04, canter=0.056, sprint=0.09, jump=0.085, walkback=0.011, swimforth=0.016),
        herd=(7, 3), maxgroup=14,
        # relative frequency of the coats among mustangs: bays, sorrels and duns
        weights=dict(bay=1.0, chestnut=0.7, dun=0.6, black=0.2, grey=0.2, palomino=0.1),
        climate=dict(minTemp=4, maxTemp=14, minRain=0.1, maxRain=0.45, minForest=0, maxForest=0.3, minShrubs=0, maxShrubs=1,
                     minForestOrShrubs=0, minY=0.9, maxY=2.7),
        bell="game:creature/animal/mammal/hooved/deer/elk-bugle*",
    ),
    "burro": dict(
        weight=200, foal_weight=30, health=16, foal_health=6, carcass="game:carcass-medium",
        meat=(11, 3), hide_large=1.0, hide_medium=1.0, fat=(1.5, 0.3), foal_meat=(2, 1), foal_hide_small=1.0,
        size=(0.7, 0.66), foal_size=0.7,
        flee=0.065, flee_range=20, foal_flee=0.05,
        dmg=(7, 5), seat=-0.2, breaks=(12, 4),
        gaits=dict(walk=0.0145, trot=0.029, canter=0.04, sprint=0.062, jump=0.06, walkback=0.008, swimforth=0.012),
        herd=(5, 3), maxgroup=10,
        weights=dict(grey=1.0, brown=0.5),
        climate=dict(minTemp=12, maxTemp=28, minRain=0.0, maxRain=0.25, minForest=0, maxForest=0.15, minShrubs=0, maxShrubs=1,
                     minForestOrShrubs=0, minY=0.85, maxY=2.4),
        bell="game:creature/hooved/generic/call*",
    ),
}
NAME = {"horse": "horse", "burro": "burro"}


# ----------------------------------------------------------------------------- colours

# Every coat is painted on the shape in 3D (equid_paint.py): colours and gradients follow the texel's place on the animal, so they
# run on across box edges (the elk's luminance map carried its dark neck, pale rump and dark box ends into every coat, and the
# body read as panels in game, run 43895). Per coat:
#   body        the coat colour (vanilla's earth band: value 40-200, moderate saturation)
#   points      lower legs (bay, dun, black), with `up` how far above the knee/hock they reach (1 = to the joint)
#   mane, tail  hair colours (tail defaults to the mane)
#   muzzle      the soft skin of the muzzle
#   pale        burro: muzzle, eye ring, belly and inner legs
#   stripe      dorsal stripe (dun, burro); cross: the burro's shoulder stripe; barring: faint leg bars (primitive marks)
#   dapple      dappled grey; face: star or blaze; socks: white lower legs ("L Fore", "R Hind" ...)
#   foal        the foal's coat when it differs (a grey is born dark and greys out with age)
WHITE = (222, 218, 206)
COAT = {
    "horse": {
        # (batch 7: the bay a step lighter and warmer, from (112, 66, 42): in run 19278 its side read near (81, 44, 24) on screen,
        # well under the destrier's (121, 65, 40) on the same plot, and the dark coat hid the painted volume)
        "bay": dict(body=(134, 77, 46), points=(38, 29, 25), up=0.6, mane=(32, 25, 22), muzzle=(46, 36, 32), hoof=(52, 44, 40), face="star"),
        "chestnut": dict(body=(132, 80, 50), mane=(98, 54, 32), muzzle=(80, 58, 46), hoof=(78, 64, 52), face="blaze", socks=["R Hind"]),
        "black": dict(body=(46, 39, 37), points=(28, 25, 24), up=0.6, sheen=0.40, mane=(22, 20, 20), muzzle=(40, 34, 31), hoof=(38, 34, 33)),   # black, a little warm; (60, 47, 40) read as dark brown in run 62048
        # run 47882: a pale mane and tail vanished on the grey coat; now a step darker than it, as on a dapple grey
        "grey": dict(body=(168, 166, 160), points=(112, 110, 106), up=0.6, dapple=True, mane=(116, 114, 110), tail=(108, 106, 102),
                     muzzle=(82, 78, 76), hoof=(72, 66, 60), foal=dict(body=(96, 86, 80), points=(66, 60, 58), mane=(74, 68, 64), tail=(74, 68, 64), dapple=False)),
        "dun": dict(body=(178, 146, 98), points=(46, 37, 30), up=0.6, mane=(42, 34, 28), stripe=(104, 80, 54), barring=0.16, muzzle=(58, 46, 40),
                    hoof=(56, 48, 42), head_k=0.9),
        "palomino": dict(body=(192, 156, 98), mane=(240, 232, 208), muzzle=(108, 92, 82), hoof=(98, 86, 74), face="star", socks=["L Fore"]),
    },
    "burro": {
        # burro-r2 (qa-burro): the grey a step warmer; the brown a dark Mojave brown, not the horse's red (saturation about 0.25);
        # the stripe and cross 15-25 % darker than the coat, not near-black straps
        "grey": dict(body=(120, 110, 98), pale=(206, 196, 178), mane=(48, 41, 37), tail=(110, 100, 89), tuft=(40, 34, 31), muzzle=(206, 196, 178),
                     hoof=(46, 41, 38), stripe=(94, 85, 75), cross=True, barring=0.08, ear_tip=(30, 26, 24), ear_in=(214, 204, 184)),
        "brown": dict(body=(80, 65, 55), pale=(184, 170, 152), mane=(36, 28, 24), tail=(76, 62, 52), tuft=(28, 22, 19), muzzle=(184, 170, 152),
                      hoof=(42, 36, 32), stripe=(62, 50, 42), cross=True, barring=0.07, ear_tip=(24, 19, 17), ear_in=(196, 182, 162)),
    },
}

HAIR = ("Mane", "Forelock", "Tail")        # name prefixes: the crest strips, drape strands and tufts, the dock, hair and strands
MUZZLE = ("Nose", "Snout", "MouthUp", "Jaw", "Jaw2")


# the dedicated rig's visible boxes standing in for the elk's names (make_equid_rig.ROLE: the elk's names there are the
# faceless tack frames)
ROLE = {"BodyRear": "Rear", "Barrel": "Midsection", "BodyChest": "Chest", "Skull": "Head"}


def extents(shape):
    """World-space (min, max) corners of every element in the rest pose, faceless ones too (the hidden slabs are landmarks).
    On the dedicated rig the visible boxes take their roles' names (Chest, Head ...) over the tack frames'."""
    from make_equid_preview import boxes
    ext = {n: (c.min(0), c.max(0)) for n, c, e in boxes(shape)}
    for vis, role in ROLE.items():
        if vis in ext:
            ext[role] = ext[vis]
    return ext


def _union(ext, names):
    got = [ext[n] for n in names if n in ext]
    return np.min([g[0] for g in got], 0), np.max([g[1] for g in got], 0)


def _mix(a, b, t):
    t = np.asarray(t, float)[..., None]
    return a * (1 - t) + np.asarray(b, float) * t


PPU_HAIR = 2


def landmarks(kind, shape, foal=False):
    """The rig's landmarks for the coat painter, with the eye centres (world, the shape's (8, 0, 8) origin) added."""
    import make_equid_rig as RIG
    land = RIG.horse_body(RIG.Rig(), RIG.SPECIES[kind + ("-foal" if foal else "")])
    ext = extents(shape)
    land["eyes"] = [tuple((ext[s + " Eye"][0] + ext[s + " Eye"][1]) / 2) for s in ("L", "R") if s + " Eye" in ext]
    return land


def paint_skin(kind, coat, shape, foal=False):
    """The coat painted per face the vanilla way (make_equid_coat.py, fauna rework 2026-12-21)."""
    import make_equid_coat as MC
    pw, ph = int(round(shape["textureWidth"] * S.PPU)), int(round(shape["textureHeight"] * S.PPU))
    img = EP.paint(shape, S.PPU, (pw, ph), MC.painter(kind, coat, COAT[kind][coat], shape, landmarks(kind, shape, foal), foal))
    img = EP.bleed(img, 2)
    img[..., 3] = np.where(img[..., 3] == 1, 0, img[..., 3])       # the cut strand ends of the mane's fall and the tail
    return img


# ----------------------------------------------------------------------------- json helpers

def jwrite(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False); f.write("\n")


def deep_merge(a, b):
    """Vanilla's inheritFrom: objects merge key by key, anything else (arrays too) is replaced."""
    out = copy.deepcopy(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict): out[k] = deep_merge(out[k], v)
        else: out[k] = copy.deepcopy(v)
    return out


def rename_key(k, kind):
    if k.startswith("deer-elk-"):
        r = "%s-*-%s" % (kind, k[len("deer-elk-"):])
        return r.replace("-*-*", "-*")
    return k


def resolve(obj, kind):
    """Picks the elk's value out of every `...ByType` object (the other deer, goats and so on are dropped) and renames keys
    like deer-elk-adult-male to horse-*-adult-male; keys on gender or age (*-male, *-adult) stay as they are."""
    if isinstance(obj, list): return [resolve(x, kind) for x in obj]
    if not isinstance(obj, dict): return obj
    out = {}
    for k, v in obj.items():
        if k.endswith("ByType") and isinstance(v, dict):
            keep = {}
            for kk, vv in v.items():
                if kk.startswith("deer-") and not kk.startswith("deer-elk-"): continue
                if kk.startswith("tameddeer-") or kk.startswith("semitameddeer-"): continue
                keep[rename_key(kk, kind)] = resolve(vv, kind)
            # the elk's own entries first, so they win over a trailing "*"
            if keep: out[k] = keep
        else:
            out[k] = resolve(v, kind)
    return out


def fix_strings(obj, kind):
    """The codes of the neighbours (mother, stallion, grown form, tamed form) in our domain; `game:` on vanilla sound paths."""
    if isinstance(obj, list): return [fix_strings(x, kind) for x in obj]
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(v, str) and (k in ("sound", "eatSound", "hurt", "death") or k.endswith("SoundByType")) and ":" not in v and "/" in v:
                v = "game:" + v
            out[k] = fix_strings(v, kind)
            if k.endswith("ByType") and k.lower().endswith("soundbytype") and isinstance(v, dict):
                out[k] = {kk: ("game:" + vv if isinstance(vv, str) and ":" not in vv and "/" in vv else vv) for kk, vv in v.items()}
        return out
    if isinstance(obj, str):
        s = obj
        s = s.replace("semitameddeer-", "%s:semitamed%s-" % (DOMAIN, kind)).replace("tameddeer-", "%s:tamed%s-" % (DOMAIN, kind))
        s = s.replace("deer-{type}-", "%s:%s-{type}-" % (DOMAIN, kind))
        s = s.replace("%s:%s:" % (DOMAIN, DOMAIN), DOMAIN + ":")
        return s
    return obj


def prune_baby(obj):
    """Tamed elk are adults only: the keys written for the calf (*-baby) can never match."""
    if isinstance(obj, list): return [prune_baby(x) for x in obj]
    if not isinstance(obj, dict): return obj
    out = {}
    for k, v in obj.items():
        if k.endswith("ByType") and isinstance(v, dict):
            v = {kk: vv for kk, vv in v.items() if "-baby" not in kk}
            if not v: continue
        out[k] = prune_baby(v)
    return out


def strip_behaviors(beh, drop=("antlergrowth",)):
    return [b for b in beh if b.get("code") not in drop]


def drops(kind, baby, tamed=False):
    sp = SPECIES[kind]
    if baby:
        meat, small = sp["foal_meat"], sp["foal_hide_small"]
        return [
            {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": meat[0], "var": meat[1]}},
            {"type": "item", "code": "game:hide-raw-small", "quantity": {"avg": small, "var": 0}},
        ]
    d = [
        {"type": "item", "code": "game:redmeat-raw", "quantity": {"avg": sp["meat"][0], "var": sp["meat"][1]}},
        {"type": "item", "code": "game:hide-raw-large", "quantity": {"avg": sp["hide_large"], "var": 0}},
    ]
    if sp["hide_medium"]:
        d.append({"type": "item", "code": "game:hide-raw-medium", "quantity": {"avg": sp["hide_medium"], "var": 0}})
    d.append({"type": "item", "code": "game:fat", "quantity": {"avg": sp["fat"][0], "var": sp["fat"][1]}})
    return d


_ADULT = {}


def adult_shape(kind):
    """The adult shape on the dedicated rig (make_equid_rig.py: the horse from round 2, the burro from batch 5). Built once
    per run."""
    if kind not in _ADULT:
        import make_equid_rig as RIG
        _ADULT[kind] = RIG.adult(kind)
    return copy.deepcopy(_ADULT[kind])


def baby_shape(kind):
    """The foal on the rig (batch 5: the elk calf's long thin legs and deer head read as a fawn)."""
    import make_equid_rig as RIG
    return RIG.baby(kind)


def stats(kind):
    """Back and head heights of the adult shape, in blocks at entity size 1."""
    from make_equid_preview import boxes
    sh = adult_shape(kind)
    b = {n: c for n, c, e in boxes(sh)}
    for vis, role in ROLE.items():
        if vis in b:
            b[role] = b[vis]
    back = max(b[n][:, 1].max() for n in ("Chest", "Midsection", "Loin", "Hump2", "BodyChest Top", "Barrel Top", "Loin Top")
               if n in b)   # the top caps (item 10; f3 run 6: the rolled back's caps) are the back
    head = max(b["Head"][:, 1].max(), b["L Ear"][:, 1].max())
    eye = max(b["R Eye"][:, 1].max(), b["L Eye"][:, 1].max())
    width = max(np.ptp(b["Chest"][:, 2]), np.ptp(b["Rear"][:, 2]))
    return dict(back=back / 16, head=head / 16, eye=eye / 16, width=width / 16, length=(b["Rear"][:, 0].max() - b["Nose"][:, 0].min()) / 16)


def lower_step(o):
    """Vanilla's elk climbs 3 blocks (stepHeight 3.1251); a horse or burro steps up one block, not up a ruin's wall."""
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k == "stepHeight" and isinstance(v, (int, float)): o[k] = 1.1251
            elif k == "stepHeightByType" and isinstance(v, dict): o[k] = {kk: (1.1251 if isinstance(vv, (int, float)) else vv) for kk, vv in v.items()}
            else: lower_step(v)
    elif isinstance(o, list):
        for v in o: lower_step(v)
    return o


def build_wild(kind, baby):
    sp = SPECIES[kind]
    src = load(str(ENT / ("deer-baby.json" if baby else "deer-adult.json")))
    ent = fix_strings(resolve(src, kind), kind)
    st = stats(kind)
    size_m, size_f = sp["size"]
    ent["code"] = kind
    coats = COATS[kind]
    age = "baby" if baby else "adult"
    ent["variantgroups"] = [{"code": "type", "states": coats}, {"code": "age", "states": [age]}, {"code": "gender", "states": ["male", "female"]}]
    for k in ("weightByType", "hitBoxSizeByType", "deadhitBoxSizeByType", "eyeHeightByType", "weight", "hitboxSize", "deadHitboxSize", "eyeHeight"):
        ent.pop(k, None)
    hbx = round(0.55 + 0.45 * size_f * (st["length"] / 2.2), 2) if not baby else None
    if baby:
        ent["weight"] = sp["foal_weight"]
        ent["hitboxSize"] = {"x": 0.8 if kind == "horse" else 0.6, "y": 1.05 if kind == "horse" else 0.7}
        ent["deadHitboxSize"] = {"x": ent["hitboxSize"]["x"], "y": 0.3}
        ent["eyeHeight"] = 0.85 if kind == "horse" else 0.58
    else:
        ent["weight"] = sp["weight"]
        ent["hitboxSize"] = {"x": 1.2 if kind == "horse" else 0.8, "y": round(st["back"] * size_f + 0.1, 2)}
        ent["deadHitboxSize"] = {"x": ent["hitboxSize"]["x"], "y": 0.5 if kind == "horse" else 0.4}
        ent["eyeHeight"] = round(st["eye"] * size_f, 2)
    ent["tags"] = ["animal", "huntable", "habitat-land"] + ([] if baby else ["adult"])
    att = ent["attributes"]
    att.pop("trappableByType", None); att.pop("trappable", None)
    att.pop("harshWinterSpawnRate", None) if False else None
    att["handbook"] = {"groupcode": "creaturegroup-%s" % kind}
    # client
    cl = ent["client"]
    cl["shape"] = {"base": "%s:entity/equid/%s/%s" % (DOMAIN, kind, age)}
    cl.pop("shapeByType", None)
    cl.pop("textureByType", None); cl.pop("texture", None)
    cl["texture"] = {"base": "%s:entity/equid/%s/{type}-%s" % (DOMAIN, kind, age)}
    if baby:
        cl["size"] = sp["foal_size"]
    else:
        cl.pop("size", None)
        cl["sizeByType"] = {"*-adult-male": size_m, "*-adult-female": size_f}
    cl["behaviors"] = strip_behaviors(cl["behaviors"])
    # server
    sv = ent["server"]
    sv["behaviors"] = strip_behaviors(sv["behaviors"])
    for b in sv["behaviors"]:
        c = b.get("code")
        if c == "health":
            hp = sp["foal_health"] if baby else sp["health"]
            for k in ("currenthealthByType", "maxhealthByType"): b.pop(k, None)
            b["currenthealth"] = hp; b["maxhealth"] = hp
        elif c == "deaddecay":
            b.pop("decayedBlockByType", None); b.pop("decayedBlock", None)
            b["hoursToDecay"] = 96
            b["decayedBlock"] = "game:carcass-small" if baby else sp["carcass"]
        elif c == "harvestable":
            b["drops"] = drops(kind, baby)
        elif c == "grow":
            hours = b.get("hoursToGrow", 672)
            b["fedAdultEntityCodesByType"] = {"*-male": ["%s:semitamed%s-{type}-male-adult" % (DOMAIN, kind)], "*-female": ["%s:semitamed%s-{type}-female-adult" % (DOMAIN, kind)]}
            b["adultEntityCodesByType"] = {"*-male": ["%s:%s-{type}-adult-male" % (DOMAIN, kind)], "*-female": ["%s:%s-{type}-adult-female" % (DOMAIN, kind)]}
        elif c == "taskai":
            tune_tasks(b["aitasks"], kind, baby, tamed=False)
    if not baby:
        for k in ("spawnconditions", "spawnconditionsByType"):
            sv.pop(k, None)
        sv["spawnconditions"] = spawn(kind)
        sv["spawnconditionsByType"] = {"*": {"climate": dict(sp["climate"])}}
    ent.pop("soundsByType", None)
    if baby:
        ent["sounds"] = {k: v for k, v in ent.get("sounds", {}).items() if k in ("hurt", "death")}
    else:
        ent["sounds"] = {"hurt": "game:creature/animal/mammal/hooved/deer/elk-hurt*", "death": "game:creature/animal/mammal/hooved/deer/elk-death*"}
    return lower_step(ent)


def spawn(kind):
    sp = SPECIES[kind]
    companions = ["%s:%s-{type}-adult-female" % (DOMAIN, kind), "%s:%s-{type}-baby-male" % (DOMAIN, kind), "%s:%s-{type}-baby-female" % (DOMAIN, kind)]
    w = sp["weights"]
    wg = 0.0032 if kind == "horse" else 0.0028
    rt = 0.0006 if kind == "horse" else 0.0005
    tot = sum(w.values())
    tries = {"%s-%s-adult-male" % (kind, c): round(wg * w[c] / tot, 6) for c in COATS[kind]}
    tries["*"] = {"avg": 0, "var": 0}
    chance = {"%s-%s-adult-male" % (kind, c): round(rt * w[c] / tot, 7) for c in COATS[kind]}
    chance["*"] = 0
    herd = {"avg": sp["herd"][0], "var": sp["herd"][1]}
    blocks = ["game:air", "game:tallgrass-*", "game:snowlayer-1", "game:flower-*"]
    return {
        "worldgen": {
            "triesPerChunkByType": {k: ({"avg": v, "var": 0} if not isinstance(v, dict) else v) for k, v in tries.items()},
            "tryOnlySurface": True, "groupSize": herd, "insideBlockCodes": blocks, "companions": companions,
        },
        "runtime": {
            "group": "neutral", "MinDistanceToPlayer": 30, "tryOnlySurface": True, "chanceByType": chance, "minLightLevel": 10,
            "groupSize": herd, "maxQuantity": 2, "maxQuantityByGroup": {"code": "realworldassets:%s-*" % kind, "maxQuantity": sp["maxgroup"]},
            "insideBlockCodes": blocks, "companions": companions,
        },
    }


def tune_tasks(tasks, kind, baby, tamed):
    sp = SPECIES[kind]
    for t in tasks:
        c = t.get("code")
        if c == "fleeentity":
            t.pop("movespeedByType", None)
            t["movespeed"] = sp["foal_flee"] if baby else sp["flee"]
            if not tamed:
                t["seekingRange"] = sp["flee_range"]
        elif c == "meleeattack":
            t.pop("damageByType", None)
            t["damageByType"] = ({"*-male-*": sp["dmg"][0], "*-female-*": sp["dmg"][1]} if tamed else {"*-male": sp["dmg"][0], "*-female": sp["dmg"][1]})
        elif c == "idle" and t.get("animation") == "Sleep":
            # horses doze on their feet and lie down only briefly: short, rare, at night and the heat of noon
            t["minduration"], t["maxduration"] = 20000, 60000
            t["mincooldown"], t["maxcooldown"] = 240000, 900000
            t["duringDayTimeFrames"] = [{"fromHour": 22, "toHour": 24}, {"fromHour": 0, "toHour": 4}]
        elif c == "idle" and t.get("animation") == "Roar":
            t.pop("soundByType", None); t["sound"] = sp["bell"]
            t.pop("mindurationByType", None); t.pop("maxdurationByType", None)
            t["minduration"] = 2800; t["maxduration"] = 2950
            t.pop("soundRangeByType", None); t["soundRange"] = 100 if kind == "horse" else 70
        if kind == "burro":
            for k in ("movespeed",):
                if c in ("wander", "seekfoodandeat") and isinstance(t.get(k), (int, float)): t[k] = round(t[k] * 0.9, 5)


def build_tamed(kind, semi):
    sp = SPECIES[kind]
    st = stats(kind)
    size_m, size_f = sp["size"]
    tamed = load(str(ENT / "elk-tamed.json"))
    ent = tamed
    if semi:
        s = load(str(ENT / "elk-semitamed.json"))
        s.pop("inheritFrom", None)
        ent = deep_merge(tamed, s)
        ent["code"] = "semitameddeer"
    ent = fix_strings(resolve(ent, kind), kind)
    ent = prune_baby(ent)
    ent["code"] = ("semitamed%s" if semi else "tamed%s") % kind
    ent["variantgroups"] = [{"code": "type", "states": COATS[kind]}, {"code": "gender", "states": ["male", "female"]}, {"code": "age", "states": ["adult"]}]
    ent["tags"] = ["animal", "huntable", "habitat-land", "semitamed" if semi else "tamed"]
    ent["weight"] = sp["weight"]
    for k in ("hitBoxSizeByType", "deadhitBoxSizeByType", "eyeHeightByType"):
        ent.pop(k, None)
    ent["hitboxSize"] = {"x": 1.2 if kind == "horse" else 0.8, "y": round(st["back"] * size_f + 0.1, 2)}
    ent["deadHitboxSize"] = {"x": ent["hitboxSize"]["x"], "y": 0.5 if kind == "horse" else 0.4}
    ent["eyeHeight"] = round(st["eye"] * size_f, 2)
    ent["attributes"]["handbook"] = {"groupcode": "creaturegroup-%s" % kind}
    ent["handbook"] = {"exclude": True}
    cl = ent["client"]
    cl.pop("shapeByType", None); cl.pop("texturesByType", None)
    cl["shape"] = {"base": "%s:entity/equid/%s/adult" % (DOMAIN, kind)}
    cl["textures"] = {"skin": {"base": "%s:entity/equid/%s/{type}-adult" % (DOMAIN, kind)}}
    cl["sizeByType"] = {"*-male-adult": size_m, "*-female-adult": size_f}
    cl["behaviors"] = strip_behaviors(cl["behaviors"])
    sv = ent["server"]
    sv["behaviors"] = strip_behaviors(sv["behaviors"])
    bc = ent["behaviorConfigs"]
    bc.pop("antlergrowth", None)
    # the numbers
    hp = sp["health"]
    bc["health"] = {"currenthealth": hp, "maxhealth": hp}
    bc["deaddecay"] = {"hoursToDecay": 96, "decayedBlock": sp["carcass"]}
    bc["harvestable"] = {"drops": drops(kind, False)}
    for g in bc["gait"]["gaits"]:
        if g["code"] in sp["gaits"]: g["movespeed"] = sp["gaits"][g["code"]]
    rd = bc["rideable"]
    rd["seats"][0]["riderOffset"] = {"x": 0, "y": sp["seat"], "z": 0}
    if kind == "horse":
        # the horse under saddle walks and canters too (user-approved 2026-12-15; equids-r2.md "Ride test"): vanilla's elk
        # order is idle -> trot -> sprint. With bridle2 (Press) each forward tap steps walk -> trot -> canter -> sprint; with
        # bridle1 (Hold) holding forward walks and the sprint key still jumps to the sprint. The burro keeps the elk's order.
        rd["rideableGaitOrder"]["Land"] = ["walkback", "idle", "walk", "trot", "canter", "sprint"]
        rd["controls"]["walk"] = copy.deepcopy(rd["controls"]["trot"])        # the rider's rideelk-walk
        rd["controls"]["canter"] = copy.deepcopy(rd["controls"]["sprint"])    # the rider's rideelk-run
    if semi:
        rd["saddleBreaksRequired"] = {"avg": sp["breaks"][0], "var": sp["breaks"][1]}
        rd["tamedEntityCode"] = "%s:tamed%s-{type}-{gender}-{age}" % (DOMAIN, kind)
    tune_tasks(bc["taskai"]["aitasks"], kind, False, tamed=True) if "taskai" in bc else None
    ent["server"]["attributes"] = ent.get("server", {}).get("attributes", {})
    ent.pop("soundsByType", None)
    ent["sounds"] = {"hurt": "game:creature/animal/mammal/hooved/deer/elk-hurt*", "death": "game:creature/animal/mammal/hooved/deer/elk-death*"}
    return lower_step(ent)


# ----------------------------------------------------------------------------- items, lang, patches

def forms(kind):
    """Every entity code, with its creature-item code and its English name."""
    out = []
    G = {"horse": {"male": "stallion", "female": "mare"}, "burro": {"male": "jack", "female": "jenny"}}[kind]
    B = {"horse": {"male": "colt", "female": "filly"}, "burro": {"male": "jack foal", "female": "jenny foal"}}[kind]
    for c in COATS[kind]:
        cn = c.capitalize() if kind == "horse" else c.capitalize()
        for g in ("male", "female"):
            if kind == "horse":
                out.append(("%s-%s-adult-%s" % (kind, c, g), "%s mustang (%s)" % (cn, G[g]), "Dead %s mustang (%s)" % (c, G[g])))
                out.append(("%s-%s-baby-%s" % (kind, c, g), "%s mustang foal (%s)" % (cn, B[g]), "Dead %s mustang foal (%s)" % (c, B[g])))
                out.append(("semitamed%s-%s-%s-adult" % (kind, c, g), "Partially tamed %s horse (%s)" % (c, G[g]), "Dead partially tamed %s horse (%s)" % (c, G[g])))
                out.append(("tamed%s-%s-%s-adult" % (kind, c, g), "Tamed %s horse (%s)" % (c, G[g]), "Dead tamed %s horse (%s)" % (c, G[g])))
            else:
                out.append(("%s-%s-adult-%s" % (kind, c, g), "%s feral burro (%s)" % (cn, G[g]), "Dead %s feral burro (%s)" % (c, G[g])))
                out.append(("%s-%s-baby-%s" % (kind, c, g), "%s feral burro foal (%s)" % (cn, B[g]), "Dead %s feral burro foal (%s)" % (c, B[g])))
                out.append(("semitamed%s-%s-%s-adult" % (kind, c, g), "Partially tamed %s burro (%s)" % (c, G[g]), "Dead partially tamed %s burro (%s)" % (c, G[g])))
                out.append(("tamed%s-%s-%s-adult" % (kind, c, g), "Tamed %s burro (%s)" % (c, G[g]), "Dead tamed %s burro (%s)" % (c, G[g])))
    return out


def creature_item():
    van = load(str(VANILLA / "itemtypes" / "creature" / "creature-mammal-hooved.json"))
    states, shapes, textures = [], {}, {}
    for kind in ("horse", "burro"):
        for code, _, _ in forms(kind):
            states.append(code)
            baby = "-baby-" in code
            shapes["creature-" + code] = {"base": "%s:entity/equid/%s/%s" % (DOMAIN, kind, "baby" if baby else "adult")}
            coat = code.split("-")[1]
            textures["creature-" + code] = {("hide" if baby else "skin"): {"base": "%s:entity/equid/%s/%s-%s" % (DOMAIN, kind, coat, "baby" if baby else "adult")}}
    gui_adult = copy.deepcopy(van["guiTransformByType"]["creature-deer-elk-*"])
    gui_baby = copy.deepcopy(van["guiTransformByType"]["creature-deer-*-baby-male"])
    tp = copy.deepcopy(van["tpHandTransformByType"]["creature-deer-*"])
    ground = copy.deepcopy(van["groundTransformByType"]["creature-deer-*"])
    burro_gui = copy.deepcopy(gui_adult); burro_gui["scale"] = round(gui_adult["scale"] * 1.55, 2)
    burro_baby = copy.deepcopy(gui_baby); burro_baby["scale"] = round(gui_baby["scale"] * 1.4, 2)
    gui = {"creature-burro-*-baby-*": burro_baby, "creature-burro-*": burro_gui, "creature-semitamedburro-*": burro_gui, "creature-tamedburro-*": burro_gui,
           "creature-horse-*-baby-*": gui_baby, "creature-*": gui_adult}
    tpt = {"creature-*": tp}
    item = {
        "code": "creature", "class": "ItemCreature", "maxstacksize": 64,
        "variantgroups": [{"code": "type", "states": states}],
        "shapeByType": shapes, "texturesByType": textures,
        "creativeinventory": {"general": ["*"], "items": ["*"], "creatures": ["*"]},
        "materialDensity": 600,
        "heldTpIdleAnimationByType": {"*-baby-male": "holdbothhands", "*-baby-female": "holdbothhands", "*": "holdunderarm"},
        "guiTransformByType": gui, "tpHandTransformByType": tpt, "groundTransformByType": {"creature-*": ground},
    }
    return item


def prey_patch():
    """Vanilla's wolves and bears name their prey by wildcard in `game`; add ours (JSON patches into the vanilla files)."""
    out = []
    for fname in ("wolf-adult", "bear-adult"):
        data = load(str(VANILLA / "entities" / "animal" / "mammal" / (fname + ".json")))

        def scan(o, path):
            if isinstance(o, list):
                if "deer-*" in o and all(isinstance(x, str) for x in o):
                    for add in ("horse-*", "burro-*"):  # AI tasks match the code's path, without a domain
                        out.append({"file": "game:entities/animal/mammal/%s.json" % fname, "op": "add", "path": path + "/-", "value": add, "side": "Server"})
                for i, x in enumerate(o): scan(x, "%s/%d" % (path, i))
            elif isinstance(o, dict):
                for k, v in o.items(): scan(v, "%s/%s" % (path, k))
        scan(data, "")
    return out


def lang():
    d = {"creaturegroup-horse": "Horse", "game:creaturegroup-horse": "Horse", "creaturegroup-burro": "Burro", "game:creaturegroup-burro": "Burro",
         "deathmsg-horse-*": "Player {0} was kicked to death by a feral horse.", "deathmsg-burro-*": "Player {0} was kicked to death by a feral burro.",
         "deathmsg-semitamedhorse-*": "Player {0} was kicked to death by a horse.", "deathmsg-tamedhorse-*": "Player {0} was kicked to death by a horse.",
         "deathmsg-semitamedburro-*": "Player {0} was kicked to death by a burro.", "deathmsg-tamedburro-*": "Player {0} was kicked to death by a burro."}
    for kind in ("horse", "burro"):
        for code, name, dead in forms(kind):
            d["item-creature-" + code] = name
            d["item-dead-creature-" + code] = dead
    return d


# ----------------------------------------------------------------------------- main

def write_shapes():
    for kind in ("horse", "burro"):
        jwrite(CONTENT / "shapes" / "entity" / "equid" / kind / "adult.json", adult_shape(kind))
        jwrite(CONTENT / "shapes" / "entity" / "equid" / kind / "baby.json", baby_shape(kind))


def write_textures():
    for kind in ("horse", "burro"):
        sa, sb = adult_shape(kind), baby_shape(kind)
        for coat in COATS[kind]:
            save(paint_skin(kind, coat, sa), CONTENT / "textures" / "entity" / "equid" / kind / ("%s-adult.png" % coat))
            save(paint_skin(kind, coat, sb, foal=True), CONTENT / "textures" / "entity" / "equid" / kind / ("%s-baby.png" % coat))


def keep_biorealm(path, ent):
    """tools/assets/biorealms.py writes `attributes.biorealm` into the entity files after us (first key of `attributes`):
    carry it over, so a rebuild does not drop it (fauna rework 2026-12-21)."""
    path = Path(path)
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        br = (old.get("attributes") or {}).get("biorealm")
        if br is not None and isinstance(ent.get("attributes"), dict):
            ent["attributes"] = {"biorealm": br, **{k: v for k, v in ent["attributes"].items() if k != "biorealm"}}
    return ent


def write_entities():
    for kind in ("horse", "burro"):
        d = CONTENT / "entities" / "equid"
        jwrite(d / ("%s-adult.json" % kind), keep_biorealm(d / ("%s-adult.json" % kind), build_wild(kind, False)))
        jwrite(d / ("%s-baby.json" % kind), keep_biorealm(d / ("%s-baby.json" % kind), build_wild(kind, True)))
        jwrite(d / ("semitamed%s.json" % kind), build_tamed(kind, True))
        jwrite(d / ("tamed%s.json" % kind), build_tamed(kind, False))


def write_items():
    jwrite(CONTENT / "itemtypes" / "creature" / "creature-equid.json", creature_item())
    old = CONTENT / "patches" / "equid-creature.json"
    if old.exists(): old.unlink()
    jwrite(CONTENT / "patches" / "equid-prey.json", prey_patch())


def write_lang():
    jwrite(CONTENT / "lang" / "parts" / "equids.json", lang())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["shapes", "textures", "entities", "items", "lang"])
    a = ap.parse_args()
    steps = {"shapes": write_shapes, "textures": write_textures, "entities": write_entities, "items": write_items, "lang": write_lang}
    for k, f in steps.items():
        if a.only in (None, k):
            f(); print("wrote", k)


if __name__ == "__main__":
    main()
