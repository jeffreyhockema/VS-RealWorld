"""
Writes the understory blocktypes whose JSON is long and regular: the harvestable berry bushes (fruitingbush.json, modelled on
vanilla's, with our textures) and the non-fruiting shrubs (shrub.json).  The other plant blocks are plain JSON files in
realworldassets/assets/realworldassets/blocktypes/plant/.

Run:  tools/.venv/Scripts/python.exe tools/assets/understory/make_blocktypes.py
"""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mods import CONTENT  # noqa: E402
OUT = os.path.join(CONTENT, "blocktypes", "plant")  # the content mod, Real World Asset Pack

# type -> (shape size, vanilla fruit item harvested, season colour map kind, scale of the vanilla shape)
# Scales (graphics push r1, 2026-12-13): at 1.5-1.95 the shape's texels were twice vanilla's, so leaves read as plates; now 1.0-1.4,
# keeping the size order (red huckleberry, salal and the brambles tallest).
# Round 2 (coordinator: the PNW row read as one even hedge): real height ranges. Salal and Oregon grape low (small shape under 1),
# salmonberry, elderberry, serviceberry (and ocean spray among the shrubs) on the two-tier tall shape, thimbleberry on the large one.
FRUITING = {
    "salal": ("small", "blueberry", "baked", 1.0),
    "huckleberry": ("medium", "blueberry", "tint", 1.4),
    "evergreenhuckleberry": ("medium", "blueberry", "baked", 1.1),
    "salmonberry": ("tall", "raspberry", "tint", 0.9),
    "thimbleberry": ("large", "raspberry", "tint", 1.1),
    "blackberry": ("large", "blackberry", "tint", 1.15),
    "oregongrape": ("small", "blueberry", "baked", 0.95),
    # Washington (2026-12-12)
    "mountainhuckleberry": ("medium", "blueberry", "tint", 1.05),
    # P2 (2026-12-12): serviceberry (Washington), toyon, elderberry and wild grape (California); make_p2.py
    "serviceberry": ("tall", "blueberry", "tint", 1.05), "toyon": ("medium", "redcurrant", "baked", 1.3),
    "elderberry": ("tall", "blackcurrant", "tint", 1.1), "wildgrape": ("medium", "blackcurrant", "tint", 1.2),
}
# vanilla's fruit -> Wildcraft: Fruits and Nuts' name of the bush, where they differ
WILDCRAFT = {"blackberry": "brambleberry"}
SHRUBS = {  # type -> (size, kind, walk speed, scale)
    "sagebrush": ("cards", "baked", 0.8, 1.1), "bitterbrush": ("small", "baked", 0.85, 1.2), "rabbitbrush": ("medium", "baked", 0.8, 1.0),
    "manzanita": ("medium", "baked", 0.7, 1.1), "rhododendron": ("large", "baked", 0.6, 1.15), "oceanspray": ("tall", "baked", 0.7, 1.05),
    "snowberry": ("medium", "baked", 0.8, 1.2), "scotchbroom": ("broom", "baked", 0.6, 0.8), "ceanothus": ("scrub", "baked", 0.6, 1.15),
    "devilsclub": ("large", "tint", 0.5, 1.05),
    # Washington (2026-12-12)
    "sitkaalder": ("large", "tint", 0.6, 1.0),
    # P2 (2026-12-12): make_p2.py
    "stiffsage": ("cards", "baked", 0.85, 0.85), "wildrose": ("medium", "baked", 0.6, 1.1), "ninebark": ("medium", "baked", 0.7, 1.2),
    "saltbush": ("cards", "baked", 0.85, 1.0),
    # California (2026-12-12)
    "creosote": ("medium", "baked", 0.75, 1.0), "bursage": ("small", "baked", 0.85, 0.6), "chamise": ("medium", "baked", 0.6, 1.2),
    "buckwheat": ("small", "baked", 0.85, 1.15), "brittlebush": ("small", "baked", 0.85, 0.95), "blackbrush": ("small", "baked", 0.7, 0.85),
    "coyotebrush": ("banded", "baked", 0.7, 1.1), "casagebrush": ("medium", "baked", 0.8, 1.1), "sage": ("cards", "baked", 0.8, 1.05),
}
# woody enough to give a stick as well: in the steppe and the desert there is hardly a tree to take one from
WOODY = ("sagebrush", "bitterbrush", "rabbitbrush", "manzanita", "rhododendron", "oceanspray", "scotchbroom", "ceanothus", "sitkaalder",
         "saltbush", "creosote", "chamise", "blackbrush", "coyotebrush")
ROT = [{"rotateY": r} for r in (10, 70, 130, 190, 250, 310)]
# batch 14 (coordinator rig9: a row of sagebrush merged into one flat-topped hedge): per-alternate scale factors, so neighbours differ
SCALE_VARY = {"sagebrush": (0.55, 0.77, 1.0, 0.62, 0.9, 0.7)}     # batch 16 (rig11: tops still lined up): about 0.6 / 0.85 / 1.1 block


def mapping():
    m = {}
    for kind, parts in (("leaves", ("center", "inside")), ("stem", ("center", "inside"))):
        for part in parts:
            for i in (1, 2, 3):
                others = [j for j in (1, 2, 3) if j != i]
                m[f"{kind}{part}{i}"] = {"base": f"realworldassets:block/plant/berrybush/{{type}}/{kind}/{kind}{part}{i}",
                                         "alternates": [{"base": f"realworldassets:block/plant/berrybush/{{type}}/{kind}/{kind}{part}{j}"} for j in others]}
    for part in ("center", "inside"):
        for i in (1, 2, 3):
            others = [j for j in (1, 2, 3) if j != i]
            b = "realworldassets:block/plant/berrybush/{type}/berries/{healthstate}/{berrystage}" + part
            m[f"flowerberry{part}{i}"] = {"base": b + str(i), "alternates": [{"base": b + str(j)} for j in others]}
    return m


def fruitingbush():
    vanilla = "game:block/plant/berrybush/"
    shape_by = {}
    for t, (size, fruit, kind, sc) in FRUITING.items():
        n = {"small": 2, "medium": 2, "large": 1, "broom": 1, "tall": 1, "dense": 1, "thick": 1, "scrub": 1, "banded": 1, "cards": 1}[size]
        vary = SCALE_VARY.get(t, (1.0,))
        alts = [{"base": f"block/plant/shrub/{size}{k}-{kind}", "rotateY": r["rotateY"], "scale": round(sc * vary[i % len(vary)], 3)}
                for k in range(1, n + 1) for i, r in enumerate(ROT)]
        shape_by[f"fruitingbush-wild-{t}"] = {"base": f"block/plant/shrub/{size}1-{kind}", "scale": sc,
                                              "selectiveElements": ["Stem/*", "Leaves/*"], "alternates": alts}
    harvested = {f"*-{t}": [{"type": "item", "code": f"game:fruit-{f}", "quantity": {"avg": 5.5}}] for t, (_, f, _, _) in FRUITING.items()}
    young = {"north1": {"base": f"{vanilla}young/blueberry-stem1"}, "south1": {"base": f"{vanilla}young/blueberry-stem2"},
             "northTinted1": {"base": f"{vanilla}young/blueberry-leaves1"}, "southTinted1": {"base": f"{vanilla}young/blueberry-leaves2"}}
    b = {
        "code": "fruitingbush",
        "class": "BlockRequireFertileGround",
        "behaviors": [{"name": "FruitingBush"}, {"name": "BlockEntityInteract"}, {"name": "Unstable"}],
        "entityClass": "WildFruitingBush",
        # RealWorldWildBush (src/Worldgen/WildBushes.cs) after FruitingBush: most worldgen bushes are barren (vanilla rate of fruit)
        # RealWorldWildCutting (realworldassets/src/WildCutting.cs) before it: the knife's cutting where another mod took vanilla's away
        "entityBehaviors": [{"name": "RealWorldWildCutting"}, {"name": "FruitingBush"}, {"name": "FruitingBushMesh"}, {"name": "RealWorldWildBush"}],
        "variantgroups": [{"code": "state", "states": ["wild"]}, {"code": "type", "states": list(FRUITING)}],
        "attributes": {
            "foodTags": ["sweetBerryBush"],
            "forageStatAffectedByType": {"*-wild-*": True},
            "textureVariantsByType": {"*": 3},
            "growthProperties": {
                "pauseGrowthBelowTemperature": 4, "pauseGrowthAboveTemperature": 30,
                "resetGrowthBelowTemperature": -3, "resetGrowthAboveTemperature": 38,
                "goDormantBelowTemperature": -5, "leaveDormantAboveTemperature": 15,
                "youngStageMonths": {"avg": 3, "var": 1}, "emptyStageMonths": {"avg": 1, "var": 0.1},
                "floweringStageMonths": {"avg": 0.5, "var": 0.1}, "ripeningStageMonths": {"avg": 1, "var": 0.1},
                "ripeStageMonths": {"avg": 1, "var": 0.1},
            },
            "harvestedStacksByType": harvested,
            # A knife takes a cutting (vanilla BEBehaviorFruitingBush): without this code it throws. The cutting grows the vanilla bush
            # of the fruit we already give, so wild bushes can be farmed. game: is required, else the domain is ours.
            "cuttingBlockCodeByType": {f"*-{t}": f"game:fruitingbushcutting-{f}-free" for t, (_, f, _, _) in FRUITING.items()},
            # what the knife gives where vanilla's cutting does not exist: Wildcraft: Fruits and Nuts turns it off and has its own
            "cuttingFallbackItemByType": {f"*-{t}": f"wildcraftfruit:clipping-{WILDCRAFT.get(f, f)}-green" for t, (_, f, _, _) in FRUITING.items()},
            "textureMapping": mapping(),
            "youngTextureMapping": young,
            "youngShape": {"base": "game:block/plant/flower/1patch-cross-16x16"},
            "reinforcable": True,
            "overrideRandomDrawOffset": 14,
            "allowOverlays": False,
        },
        "shapeByType": shape_by,
        "textures": {"particle": {"base": "block/plant/berrybush/{type}/leaves/leavescenter1"}},
        "drawtype": "JSON",
        # Every type needs both maps, the baked ones too: a young bush is vanilla's tinted 1patch-cross (youngShape), and
        # BEBehaviorFruitingBushMesh writes the block's resolved maps into every tinted face, so a block without them threw
        # (NullReferenceException in ensureMeshExists, line 175) and the young salal, evergreen huckleberry, Oregon grape and
        # toyon did not render. The grown baked shapes have no tinted faces, so the maps change nothing on them.
        "climateColorMapByType": {f"*-wild-{t}": "climatePlantTint" for t in FRUITING},
        "seasonColorMapByType": {f"*-wild-{t}": "seasonalBirch" if k != "baked" else "seasonalGrass" for t, (_, _, k, _) in FRUITING.items()},
        "walkspeedmultiplierByType": {"*-blackberry": 0.3, "*-evergreenhuckleberry": 0.6, "*-salmonberry": 0.5, "*-thimbleberry": 0.6, "*": 0.7},
        "particlesTextureCode": "particle",
        "creativeinventory": {"general": ["*"], "flora": ["*"]},
        "randomizeRotations": True,
        "renderpass": "OpaqueNoCull",
        "renderAlphaTest": 0.4,
        "blockmaterial": "Plant",
        "sideopaque": {"all": False},
        "sidesolid": {"all": False},
        "replaceable": 3000,
        "lightAbsorption": 0,
        "resistance": 0.5,
        "collisionbox": None,
        "selectionbox": {"x1": 0, "y1": 0, "z1": 0, "x2": 1, "y2": 1, "z2": 1},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant",
                   "inside": "game:walk/inside/leafy/bushrustle*"},
        "rainPermeable": False,
        "drops": [{"type": "item", "code": "game:plantdebris-leafy", "quantity": {"avg": 3}}],
        "materialDensity": 200,
        "frostable": True,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 10},
    }
    return b


def shrub():
    tex = {}
    for kind in ("leaves", "stem", "bloom"):
        for part in ("center", "inside"):
            for i in (1, 2, 3):
                code = {"leaves": "leaves", "stem": "stem", "bloom": "flowerberry"}[kind] + part + str(i)
                tex[code] = {"base": f"block/plant/shrub/{{type}}/{kind}{part}{i}"}
    tex["particle"] = {"base": "block/plant/shrub/{type}/leavescenter1"}
    shape_by = {}
    for t, (size, kind, _, sc) in SHRUBS.items():
        n = {"small": 2, "medium": 2, "large": 1, "broom": 1, "tall": 1, "dense": 1, "thick": 1, "scrub": 1, "banded": 1, "cards": 1}[size]
        vary = SCALE_VARY.get(t, (1.0,))     # batch 16: here, in shrub() (batch 14 put it in fruitingbush() by mistake, so sagebrush never varied)
        alts = [{"base": f"block/plant/shrub/{size}{k}-{kind}", "rotateY": r["rotateY"], "scale": round(sc * vary[i % len(vary)], 3)}
                for k in range(1, n + 1) for i, r in enumerate(ROT)]
        shape_by[f"shrub-{t}"] = {"base": f"block/plant/shrub/{size}1-{kind}", "scale": sc, "alternates": alts}
    return {
        "code": "shrub",
        "class": "BlockPlant",
        "variantgroups": [{"code": "type", "states": list(SHRUBS)}],
        "attributes": {"reinforcable": True, "overrideRandomDrawOffset": 14, "allowOverlays": False,
                       "butterflyFeed": False, "beeFeed": False},
        "shapeByType": shape_by,
        "textures": tex,
        "drawtype": "JSON",
        "climateColorMapByType": {f"shrub-{t}": "climatePlantTint" for t, (_, k, _, _) in SHRUBS.items() if k != "baked"},
        "particlesTextureCode": "particle",
        "creativeinventory": {"general": ["*"], "flora": ["*"]},
        "randomizeRotations": True,
        "renderpass": "OpaqueNoCull",
        "renderAlphaTest": 0.4,
        "blockmaterial": "Plant",
        "sideopaque": {"all": False},
        "sidesolid": {"all": False},
        "replaceable": 3000,
        "lightAbsorption": 0,
        "resistance": 0.5,
        "collisionbox": None,
        "selectionbox": {"x1": 0, "y1": 0, "z1": 0, "x2": 1, "y2": 1, "z2": 1},
        "walkspeedmultiplierByType": {f"shrub-{t}": w for t, (_, _, w, _) in SHRUBS.items()},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant",
                   "inside": "game:walk/inside/leafy/bushrustle*"},
        "rainPermeable": False,
        "dropsByType": {
            f"@shrub-({'|'.join(WOODY)})": [{"type": "item", "code": "game:plantdebris-leafy", "quantity": {"avg": 2}},
                                            {"type": "item", "code": "game:stick", "quantity": {"avg": 0.75, "var": 0.25}}],
            "*": [{"type": "item", "code": "game:plantdebris-leafy", "quantity": {"avg": 3}}]},
        "materialDensity": 200,
        "frostable": True,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 10},
    }


def wildcraft_patch():
    """Our plants' drops with Wildcraft: Fruits and Nuts, which turns off vanilla's leafy plant debris: a stick or two, as its own bushes
    give, dry grass from knotweed; the woody shrubs keep their stick and the prickly pear its fruit."""
    here = "realworldassets:blocktypes/plant/"
    woody = f"@shrub-({'|'.join(WOODY)})"
    stick = {"type": "item", "code": "game:stick", "quantity": {"avg": 1.2}}
    ops = [("fruitingbush", "replace", "/drops/0", stick), ("shrub", "remove", f"/dropsByType/{woody}/0", None), ("shrub", "replace", "/dropsByType/*/0", stick),
           ("desertplant", "remove", "/dropsByType/desertplant-pricklypear/1", None),
           ("knotweed", "replace", "/drops/0", {"type": "item", "code": "game:drygrass", "quantity": {"avg": 2}})]
    return [{"file": here + f + ".json", "op": op, "path": path, **({"value": v} if v else {}), "dependsOn": [{"modid": "wildcraftfruit"}], "side": "Server"}
            for f, op, path, v in ops]


def tallplant():
    """Tule, sedge and rush: BlockReeds like vanilla's tallplant (reedpapyrus.json), on vanilla's reed shapes with our textures. A
    patch with placement NearWater plants the land variant on the bed under up to maxWaterDepth blocks of water (BlockReeds
    .TryPlaceBlockForWorldGen), so tule stands in shallow water at the edges."""
    van = "game:block/plant/reedpapyrus/"
    tex = {}
    for kind in ("tule", "rush"):
        for state, suf in (("normal", ""), ("harvested", "-harvested")):
            t = {}
            for dens in ("dense", "sparse"):
                for i in range(1, 5):
                    t[f"leaves-{dens}{i}"] = {"base": f"block/plant/reeds/{kind}/{dens}{suf}{i}"}
                    if state == "normal":
                        t[f"tuft-{dens}{i}"] = {"base": f"block/plant/reeds/tule/tuft-{dens}{i}"}
            tex[f"tallplant-{kind}-land-{state}-*"] = t
    for state, suf in (("normal", ""), ("harvested", "-harvested")):
        s = {"base": f"block/plant/reeds/sedge{suf}"}
        tex[f"tallplant-sedge-land-{state}-*"] = {"leaves": s, "north": s, "south": s}   # north/south: the lod2 cross shape
    tule_alts = [{"base": van + n, **({"rotateY": 15} if "small" in n else {})} for n in (
        "tule-sparse", "tule-small-dense", "tule-small-sparse", "tule-tuft-dense", "tule-tuft-sparse", "tule-tuft-small-dense", "tule-tuft-small-sparse")]
    rush_alts = [{"base": van + n, **({"rotateY": 15} if "small" in n else {})} for n in (
        "tule-small-sparse", "tule-small-dense", "tule-tuft-small-dense", "tule-tuft-small-sparse")]
    transient = {t: {"convertFrom": "*-harvested-{cover}", "convertTo": f"tallplant-{t}-land-normal-{{cover}}", "inGameHours": h,
                     "resetBelowTemperature": r, "stopBelowTemperature": st}
                 for t, h, r, st in (("tule", "168", 0, 4), ("sedge", "132", -4, 2), ("rush", "132", -2, 3))}
    return {
        "code": "tallplant",
        "class": "BlockReeds",
        "entityClassByType": {"*-harvested-*": "Transient"},
        "attributes": {
            "climateColorMapForMap": "climatePlantTint", "seasonColorMapForMap": "seasonalFoliage",
            "transientPropsByType": {f"tallplant-{t}-*": v for t, v in transient.items()},
            "maxWaterDepthByType": {"tallplant-tule-*": 1, "*": 0},
            "allowOverlays": False,
        },
        "allowedVariants": ["*-land-*"],
        "variantgroups": [{"code": "type", "states": ["tule", "sedge", "rush"]}, {"code": "habitat", "states": ["land"]},
                          {"code": "state", "states": ["normal", "harvested"]}, {"code": "cover", "states": ["free", "snow"]}],
        "creativeinventory": {"general": ["*-land-normal-free"], "flora": ["*-land-normal-free"]},
        "shapeByType": {
            "tallplant-tule-land-normal-*": {"base": van + "tule-dense", "alternates": tule_alts},
            "tallplant-tule-land-harvested-*": {"base": van + "tule-sparse", "alternates": [{"base": van + "tule-dense", "rotateY": 15}]},
            "tallplant-rush-land-normal-*": {"base": van + "tule-small-dense", "rotateY": 15, "alternates": rush_alts},
            "tallplant-rush-land-harvested-*": {"base": van + "tule-small-sparse", "rotateY": 15},
            "tallplant-sedge-*": {"base": van + "sedge"},
        },
        "lod2shapeByType": {"tallplant-sedge-*": {"base": "game:block/basic/cross"}, "*": {"base": van + "tule-lod2"}},
        "drawtypeByType": {"*-snow": "JSONAndSnowLayer", "*": "JSON"},
        "renderpass": "OpaqueNoCull",
        "matterstate": "solid",
        "blockmaterial": "plant",
        "faceCullMode": "NeverCull",
        "randomDrawOffset": True,
        "randomizeRotations": True,
        "texturesByType": tex,
        "climateColorMapByType": {"tallplant-sedge-*": "climateDarkerPlantTint"},
        "seasonColorMapByType": {"tallplant-sedge-*": "seasonalGrass"},
        "sideopaqueByType": {"*-snow": {"all": False, "down": True}, "*": {"all": False}},
        "sidesolid": {"all": False},
        "emitsideao": {"all": False},
        "sideao": {"all": True},
        "replaceable": 3000,
        "lightAbsorption": 0,
        "resistance": 1,
        "collisionbox": None,
        "selectionboxByType": {"tallplant-sedge-*": {"x1": 0, "y1": 0, "z1": 0, "x2": 1, "y2": 0.8, "z2": 1},
                               "tallplant-rush-*": {"x1": 0, "y1": 0, "z1": 0, "x2": 1, "y2": 0.9, "z2": 1},
                               "*": {"x1": 0, "y1": 0, "z1": 0, "x2": 1, "y2": 1.125, "z2": 1}},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant"},
        "rainPermeableByType": {"*-land-*": True},
        "materialDensity": 200,
        "frostable": True,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 10},
        "dropsByType": {
            "tallplant-tule-land-normal-*": [{"type": "item", "code": "game:thatch"}],
            "tallplant-tule-land-harvested-*": [{"type": "item", "code": "game:tuleroot"}],
            "tallplant-*-land-normal-*": [{"type": "item", "code": "game:drygrass"}],
            "tallplant-*-land-harvested-*": [{"type": "item", "code": "game:drygrass", "quantity": {"avg": 0.5}}],
        },
        "guiTransformByType": {
            "tallplant-sedge-*": {"rotate": True, "rotation": {"x": 0, "y": 0, "z": 0}, "origin": {"x": 0.5, "y": 0.6, "z": 0.5}, "scale": 1.33},
            "*": {"rotate": True, "translation": {"x": 0, "y": -1.5, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0},
                  "origin": {"x": 0.5, "y": 1.2, "z": 0.5}, "scale": 0.65},
        },
    }


def wildflower():
    """Balsamroot, lupine, paintbrush and fireweed on vanilla's lupine shapes (one to five plants in a block), as vanilla's lupine
    and herb blocks do. Tiles are ours (make_textures.py): a baked flower tile and a grey, climate-tinted leaf tile."""
    scale = {"balsamroot": 1.35, "lupine": 1.2, "paintbrush": 1.3, "fireweed": 1.0,
             "avalanchelily": 0.8, "westernanemone": 0.95, "partridgefoot": 0.85,   # Washington (2026-12-12): the last three
             # P2 (2026-12-12): make_p2.py
             "shootingstar": 0.9, "lomatium": 1.0, "phlox": 1.1, "goldfields": 1.15, "owlsclover": 0.85, "sandverbena": 0.8,
             "desertlily": 1.0, "starthistle": 1.1, "mustard": 1.1, "desertmarigold": 0.95}
    names = ["one", "one", "two", "two", "three", "three", "four", "five"]
    shape_by = {}
    for t, sc in scale.items():
        alts = [{"base": f"game:block/plant/lupine/{n}-plant{'' if n == 'one' else 's'}", "scale": sc} for n in names]
        shape_by[f"wildflower-{t}"] = {"base": alts[0]["base"], "scale": sc, "alternates": alts}
    tex = {}
    for t in scale:
        d = {}
        for n in range(1, 6):
            for side in ("a", "b"):
                if t == "lupine":
                    d[f"plant{n}{side}"] = {"base": f"block/plant/herb/lupine/petal{n}-{side}"}
                    d[f"plant{n}{side}stem"] = {"base": f"block/plant/herb/lupine/stem{n}-{side}"}
                else:
                    d[f"plant{n}{side}"] = {"base": f"block/plant/herb/{t}/petal-{side}"}
                    d[f"plant{n}{side}stem"] = {"base": f"block/plant/herb/{t}/stem-{side}"}
        tex[f"wildflower-{t}"] = d
    return {
        "code": "wildflower",
        "class": "BlockPlant",
        "behaviors": [{"name": "DropNotSnowCovered"}],
        "variantgroups": [{"code": "type", "states": list(scale)}],
        "attributes": {"butterflyFeed": True, "beeFeed": True, "reinforcable": True, "allowOverlays": False,
                       "drawnHeight": 48,
                       # flower pots and planters: vanilla's pot shapes, a potted side view per type (make_textures.make_potted)
                       "plantContainable": {
                           "smallContainer": {"shape": {"base": "game:block/clay/flowerpot/contents"},
                                              "textures": {"north": {"base": "block/plant/potted/{type}"}, "south": {"base": "block/plant/potted/{type}"}}},
                           "largeContainer": {"shape": {"base": "game:block/clay/planter/contents"},
                                              "textures": {"north": {"base": "block/plant/potted/{type}"}, "south": {"base": "block/plant/potted/{type}"}}}}},
        "creativeinventory": {"general": ["*"], "flora": ["*"]},
        "renderpass": "OpaqueNoCull",
        "drawtype": "JSON",
        "shapeByType": shape_by,
        "randomDrawOffset": True,
        "randomizeRotations": True,
        "blockmaterial": "Plant",
        "texturesByType": tex,
        "sideopaque": {"all": False},
        "sidesolid": {"all": False},
        "replaceable": 3000,
        "lightAbsorption": 0,
        "resistance": 0.5,
        "collisionbox": None,
        "selectionbox": {"x1": 0.125, "y1": 0, "z1": 0.125, "x2": 0.875, "y2": 0.4, "z2": 0.875},
        "guiTransform": {"rotation": {"x": -22.6, "y": 8, "z": 0}, "origin": {"x": 0.5, "y": 0.36, "z": 0.5}, "scale": 1.7},
        "groundTransform": {"translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": -45, "z": 0},
                            "origin": {"x": 0.5, "y": 0, "z": 0.5}, "scale": 2.2},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant"},
        "rainPermeable": False,
        "materialDensity": 200,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 5},
        "frostable": True,
    }


def groundcover():
    """Washington (2026-12-12): clubmoss (crossed low planes over a moss mat, baked tiles) and a moss carpet (a flat layer and small tufts) of the
    rainforest floor. Like pickleweed: a BlockPlant, replaceable, no climate tint (the tiles are baked)."""
    return {
        "code": "groundcover",
        "class": "BlockPlant",
        "variantgroups": [{"code": "type", "states": ["clubmoss", "moss"]}],
        "attributes": {"butterflyFeed": False, "beeFeed": False, "allowOverlays": False, "drawnHeight": 14},
        "creativeinventory": {"general": ["*"], "flora": ["*"]},
        "renderpass": "OpaqueNoCull",
        "drawtype": "JSON",
        "shapeByType": {"groundcover-clubmoss": {"base": "block/plant/clubmoss"}, "groundcover-moss": {"base": "block/plant/moss"}},
        "texturesByType": {
            "groundcover-clubmoss": {"all": {"base": "block/plant/herb/clubmoss"}, "patch": {"base": "block/plant/herb/moss-patch"}},
            "groundcover-moss": {"carpet": {"base": "block/plant/herb/moss-carpet"}, "patch": {"base": "block/plant/herb/moss-patch"},
                                 "fringe": {"base": "block/plant/herb/moss-fringe"}},
        },
        "randomDrawOffsetByType": {"groundcover-moss": False, "*": True},
        "randomizeRotations": True,
        "blockmaterial": "Plant",
        "sideopaque": {"all": False},
        "sidesolid": {"all": False},
        "replaceable": 6000,
        "lightAbsorption": 0,
        "resistance": 0.5,
        "collisionbox": None,
        "selectionbox": {"x1": 0.05, "y1": 0, "z1": 0.05, "x2": 0.95, "y2": 0.2, "z2": 0.95},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant"},
        "rainPermeable": True,
        "materialDensity": 200,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 5},
        "frostable": True,
    }


def broom_shape():
    """Scotch broom (graphics push round 2, 2026-12-13): a vase of upright switch planes. Six yaws, two planes on each leaning
    10-20 degrees apart (front and back), so the green switches fan out from one base like a broom, with no flat tier (r1 derived
    it from large1-baked and its high tilted planes made a second fan on top). The layers and texture keys are vanilla's large
    berry bush ones (stem, leaves, flowerberry: the pea flowers), so the blocktype's texture map is unchanged. Single north faces,
    shade off (OpaqueNoCull draws both sides)."""
    import random, math
    rng = random.Random(1907)
    shp = os.path.join(CONTENT, "shapes", "block", "plant", "shrub")
    off = lambda: {"texture": "#null", "uv": [0.0, 0.0, 1.0, 1.0], "enabled": False}
    layers = []
    for lname, key in (("Berries", "flowerberry"), ("Leaves", "leaves"), ("Stem", "stem")):
        kids = []
        for k in range(6):
            yaw = k * 30 + rng.uniform(-12, 12)
            for t, sgn in enumerate((1, -1)):
                tex = f"#{key}{'center' if (k + t) % 2 == 0 else 'inside'}{1 + (k + 2 * t) % 3}"
                dx, dz = rng.uniform(-4.0, 4.0), rng.uniform(-4.0, 4.0)
                plane = {"name": f"{lname}{k}{'ab'[t]}", "from": [-16.0, 0.0, 0.0], "to": [16.0, 32.0, 0.0], "shade": False,
                         "rotationOrigin": [0.0, 0.0, 0.0], "rotationX": round(sgn * rng.uniform(10, 20), 1),
                         "faces": {"north": {"texture": tex, "uv": [0.0, 0.0, 32.0, 32.0], "windMode": [1, 1, 1, 1], "windData": [0, 1, 1, 0]},
                                   "east": off(), "south": off(), "west": off(), "up": off(), "down": off()}}
                at = [round(8 + dx, 2), 0.0, round(8 + dz, 2)]
                kids.append({"name": plane["name"] + "-turn", "from": at, "to": at, "rotationOrigin": at, "rotationY": round(yaw, 1),
                             "faces": {}, "children": [plane]})
        layers.append({"name": lname, "from": [0.0, 0.0, 0.0], "to": [0.0, 0.0, 0.0], "faces": {}, "children": kids})
    src = open(os.path.join(shp, "large1-baked.json"), encoding="utf-8").read()
    import re
    textures = json.loads(re.sub(r"^\s*//.*$", "", src, flags=re.M))["textures"]
    d = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 32, "textureHeight": 32, "textureSizes": {},
         "textures": textures, "elements": layers}
    with open(os.path.join(shp, "broom1-baked.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write("// made by tools/assets/understory/make_blocktypes.py (broom_shape): a vase of upright switch planes\n")
        json.dump(d, f, indent="\t")


def tall_shape(kind, src="large1", dst="tall1", rise=15.0, yaw=45.0):
    """Tall shrubs (round 2, 2026-12-13: elderberry, serviceberry, ocean spray, the brambles): large1 with a second tier of its own
    planes one block up, turned 45 degrees, so the bush stands 2-3 blocks at vanilla's texel size (scaling the shape up would
    enlarge the texels). The upper copies sit inside each layer (Berries, Leaves, Stem) under a turned anchor, so the layer paths
    ("Stem/*", "Leaves/*") and the fruiting-bush berry layer still select them."""
    import re, copy
    shp = os.path.join(CONTENT, "shapes", "block", "plant", "shrub")
    text = open(os.path.join(shp, f"{src}-{kind}.json"), encoding="utf-8").read()
    d = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))
    yaws = list(yaw) if isinstance(yaw, (tuple, list)) else [yaw]    # batch 10: several copies (thick1: three plane sets)
    for layer in d["elements"]:
        F = layer["from"]
        own = list(layer.get("children", []))
        for j, yw in enumerate(yaws):
            sfx = "" if j == 0 else str(j + 1)
            kids = []
            for c in own:
                c2 = copy.deepcopy(c)
                c2["name"] = c2["name"] + "Up" + sfx
                for k in ("from", "to", "rotationOrigin"):
                    if k in c2:
                        c2[k] = [round(F[0] + c2[k][0] - 8, 3), round(F[1] + c2[k][1], 3), round(F[2] + c2[k][2] - 8, 3)]
                kids.append(c2)
            at = [round(8 - F[0], 3), round(rise - F[1], 3), round(8 - F[2], 3)]
            layer.setdefault("children", []).append({"name": layer["name"] + "Upper" + sfx, "from": at, "to": at, "rotationOrigin": at,
                                                     "rotationY": yw, "faces": {}, "children": kids})
    with open(os.path.join(shp, f"{dst}-{kind}.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"// made by tools/assets/understory/make_blocktypes.py (tall_shape): {src} with a copy of its planes {rise} up, turned {yaw}\n")
        json.dump(d, f, indent="\t")


def pampas_shape():
    """Pampas grass (round 2 batch 10, rig5 3: one flat leaning sheet with stick-on plumes): a fountain clump of six blade planes
    (the grass's own north/south tiles) leaning 8-16 degrees outward from one base, and three upright plume planes (#plume:
    cream plumes on bare stalks) standing well above the blades. Single north faces, wind like vanilla's cross (base fixed)."""
    import random, math
    rng = random.Random(2610)
    shp = os.path.join(CONTENT, "shapes", "block", "plant", "grass")
    os.makedirs(shp, exist_ok=True)
    off = lambda: {"texture": "#null", "uv": [0.0, 0.0, 1.0, 1.0], "enabled": False}
    face = lambda tex: {"north": {"texture": tex, "uv": [0.0, 0.0, 16.0, 16.0], "windMode": [0, 2, 2, 0], "windData": [0, 1, 1, 0]},
                        "east": off(), "south": off(), "west": off(), "up": off(), "down": off()}
    els = []
    for k in range(6):
        yaw = k * 30 + rng.uniform(-10, 10)
        tilt = (1 if k % 2 else -1) * rng.uniform(8, 16)    # batch 11: the blades themselves arch (draw_fountain), so a smaller lean
        at = [round(8 + rng.uniform(-1.5, 1.5), 2), 0.0, round(8 + rng.uniform(-1.5, 1.5), 2)]
        plane = {"name": f"Blade{k}", "from": [-11.3, 0.0, 0.0], "to": [11.3, 22.6, 0.0], "shade": False, "rotationOrigin": [0.0, 0.0, 0.0],
                 "rotationX": round(tilt, 1), "faces": face("#north" if k % 2 == 0 else "#south")}
        els.append({"name": f"Blade{k}-turn", "from": at, "to": at, "rotationOrigin": at, "rotationY": round(yaw, 1), "faces": {}, "children": [plane]})
    for k in range(3):
        yaw = 15 + k * 60 + rng.uniform(-8, 8)
        at = [8.0, 0.0, 8.0]
        plane = {"name": f"Plume{k}", "from": [-8.0, 4.0, 0.0], "to": [8.0, 44.0, 0.0], "shade": False, "rotationOrigin": [0.0, 0.0, 0.0],
                 "rotationX": round((1 if k % 2 else -1) * rng.uniform(10, 20), 1), "faces": face("#plume")}    # batch 12: plumes lean outward 10-20
        els.append({"name": f"Plume{k}-turn", "from": at, "to": at, "rotationOrigin": at, "rotationY": round(yaw, 1), "faces": {}, "children": [plane]})
    d = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {},
         "textures": {}, "elements": els}
    with open(os.path.join(shp, "pampas.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write("// made by tools/assets/understory/make_blocktypes.py (pampas_shape): a fountain of blade planes, upright plume planes\n")
        json.dump(d, f, indent="\t")


def scrub_shape(kind, dst="scrub1", banded=False):
    """Round 2 batch 12 (coordinator rig7: the crossed-plane X still showed on saltbush, ceanothus, the sagebrush hedge, stiff
    sage): no 2-plane X and no +/-35 degree tilted planes (seen edge-on, those drew the diagonal X). Five near-upright planes at
    uneven yaws (0, 37, 71, 112, 149), each offset 1-3 units from the block centre so no two cross on one vertical line, plus
    three smaller inner quads that show the tile's core (uv 8-24 x 14-30, same texel size) to fill the middle. Layers and
    texture keys as vanilla's medium berry bush (Berries/Leaves/Stem; flowerberry, leaves, stem x center/inside x 1-3)."""
    import random, re
    rng = random.Random(4711 + len(kind))
    shp = os.path.join(CONTENT, "shapes", "block", "plant", "shrub")
    off = lambda: {"texture": "#null", "uv": [0.0, 0.0, 1.0, 1.0], "enabled": False}
    yaws = (0.0, 37.0, 71.0, 112.0, 149.0)
    offs = [(rng.uniform(1, 3) * rng.choice((-1, 1)), rng.uniform(1, 3) * rng.choice((-1, 1))) for _ in yaws]
    inner = [(20.0, 95.0, 160.0)[k] + rng.uniform(-6, 6) for k in range(3)]
    ioffs = [(rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5)) for _ in inner]
    if banded:      # batch 13: the inner quads 2-4 units off the axis too
        ioffs = [(rng.uniform(2, 4) * rng.choice((-1, 1)), rng.uniform(2, 4) * rng.choice((-1, 1))) for _ in inner]
    tilts = [rng.uniform(-9, 9) for _ in yaws]
    # batch 13 (coordinator rig8: one thin vertical line down each single bush, a full-height plane seen edge-on through the
    # axis): every big plane is cut into three stacked bands, each with its own yaw (+-14) and anchor (2-4 units apart), so an
    # edge-on view shows short broken dashes, not one line
    bands = [[(rng.uniform(-14, 14), rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), rng.uniform(-2.0, 2.0)) for _ in range(3)] for _ in yaws]
    layers = []
    for lname, key in (("Berries", "flowerberry"), ("Leaves", "leaves"), ("Stem", "stem")):
        kids = []
        for k, yaw in enumerate(yaws):
            tex = f"#{key}{'center' if k % 2 == 0 else 'inside'}{1 + k % 3}"
            # band edges on whole texel rows (rows 43 and 22 of 64), abutting: an overlap row or a split texel showed as loose dashes
            for j, (y0, y1) in enumerate(((0.0, 9.84375), (9.84375, 19.6875), (19.6875, 30.0)) if banded else ((0.0, 30.0),)):
                dyaw, ox, oz, sx = bands[k][j] if banded else (0.0, 0.0, 0.0, 0.0)
                v0, v1 = round(32 * (30 - y1) / 30, 3), round(32 * (30 - y0) / 30, 3)
                plane = {"name": f"{lname}{k}b{j}" if banded else f"{lname}{k}", "from": [round(-15.0 + sx, 2), y0, 0.0], "to": [round(15.0 + sx, 2), y1, 0.0], "shade": False,
                         "rotationOrigin": [0.0, 0.0, 0.0], "rotationX": round(tilts[k], 1),
                         "faces": {"north": {"texture": tex, "uv": [0.0, v0, 32.0, v1], "windMode": [1, 1, 1, 1]},
                                   "east": off(), "south": off(), "west": off(), "up": off(), "down": off()}}
                at = [round(8 + offs[k][0] + ox, 2), 0.0, round(8 + offs[k][1] + oz, 2)]
                kids.append({"name": plane["name"] + "-turn", "from": at, "to": at, "rotationOrigin": at, "rotationY": round(yaw + dyaw, 1),
                             "faces": {}, "children": [plane]})
        for k, yaw in enumerate(inner):
            tex = f"#{key}{'inside' if k % 2 == 0 else 'center'}{1 + (k + 1) % 3}"
            plane = {"name": f"{lname}In{k}", "from": [-7.5, 1.0, 0.0], "to": [7.5, 16.0, 0.0], "shade": False, "rotationOrigin": [0.0, 0.0, 0.0],
                     "faces": {"north": {"texture": tex, "uv": [8.0, 14.0, 24.0, 30.0], "windMode": [1, 1, 1, 1]},
                               "east": off(), "south": off(), "west": off(), "up": off(), "down": off()}}
            at = [round(8 + ioffs[k][0], 2), 0.0, round(8 + ioffs[k][1], 2)]
            kids.append({"name": plane["name"] + "-turn", "from": at, "to": at, "rotationOrigin": at, "rotationY": round(yaw, 1), "faces": {}, "children": [plane]})
        layers.append({"name": lname, "from": [0.0, 0.0, 0.0], "to": [0.0, 0.0, 0.0], "faces": {}, "children": kids})
    src = open(os.path.join(shp, f"medium1-{kind}.json"), encoding="utf-8").read()
    textures = json.loads(re.sub(r"^\s*//.*$", "", src, flags=re.M))["textures"]
    d = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 32, "textureHeight": 32, "textureSizes": {},
         "textures": textures, "elements": layers}
    with open(os.path.join(shp, f"{dst}-{kind}.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write("// made by tools/assets/understory/make_blocktypes.py (scrub_shape): five offset near-upright planes at uneven yaws, "
                + ("each in three stacked bands with their own yaw and anchor, " if banded else "") + "three inner core quads\n")
        json.dump(d, f, indent="\t")


LEAN_SIGN = 1     # rotationX sign that tips a card's top toward +z of its own frame (checked in the 8-yaw offline render)


def card_shape(kind):
    """Round 2 batch 14 (coordinator rig9: a thin vertical line still ran down each single bush; any quad that contains the
    block's vertical centre axis turns into a line from some view): six cards 70% of the bush height (three low showing the
    tile's lower 70%, three high showing its upper 70%) at yaws about 15/40/70/100/125/160, each pushed 2-4 units off the axis
    along its own normal (so no card contains the axis) and slid up to 2 units sideways; three inner core quads, also pushed
    off the axis along their normals. The silhouette is built from overlapping offset cards, as vanilla's larger bushes are."""
    import random, re
    rng = random.Random(9091 + len(kind))
    shp = os.path.join(CONTENT, "shapes", "block", "plant", "shrub")
    off = lambda: {"texture": "#null", "uv": [0.0, 0.0, 1.0, 1.0], "enabled": False}
    H = 30.0
    cards = []
    for k, yaw in enumerate((15.0, 40.0, 70.0, 100.0, 125.0, 160.0)):
        low = k % 2 == 0
        y0, y1 = (0.0, 21.0) if low else (9.0, 30.0)
        v0, v1 = round(32 * (H - y1) / H, 3), round(32 * (H - y0) / H, 3)
        dz = rng.uniform(2.5, 4) * rng.choice((-1, 1))
        # batch 15 (rig10: a card near edge-on still showed as one dense vertical band down the bush): every card leans its top
        # away from the axis by 10-15 degrees, so an edge-on card is a slanted stroke fanning out from the base (like vanilla's
        # twigs), never a vertical curtain
        cards.append((yaw + rng.uniform(-6, 6), y0, y1, v0, v1, dz, rng.uniform(-2, 2), LEAN_SIGN * (1 if dz > 0 else -1) * rng.uniform(10, 15)))
    inner = [((25.0, 85.0, 145.0)[k] + rng.uniform(-6, 6), rng.uniform(2, 3.5) * rng.choice((-1, 1)), rng.uniform(-1.5, 1.5)) for k in range(3)]
    layers = []
    for lname, key in (("Berries", "flowerberry"), ("Leaves", "leaves"), ("Stem", "stem")):
        kids = []
        for k, (yaw, y0, y1, v0, v1, dz, sx, tilt) in enumerate(cards):
            tex = f"#{key}{'center' if k % 2 == 0 else 'inside'}{1 + k % 3}"
            plane = {"name": f"{lname}C{k}", "from": [round(-15.0 + sx, 2), y0, round(dz, 2)], "to": [round(15.0 + sx, 2), y1, round(dz, 2)],
                     "shade": False, "rotationOrigin": [0.0, 0.0, round(dz, 2)], "rotationX": round(tilt, 1),
                     "faces": {"north": {"texture": tex, "uv": [0.0, v0, 32.0, v1], "windMode": [1, 1, 1, 1]},
                               "east": off(), "south": off(), "west": off(), "up": off(), "down": off()}}
            kids.append({"name": plane["name"] + "-turn", "from": [8.0, 0.0, 8.0], "to": [8.0, 0.0, 8.0], "rotationOrigin": [8.0, 0.0, 8.0],
                         "rotationY": round(yaw, 1), "faces": {}, "children": [plane]})
        for k, (yaw, dz, sx) in enumerate(inner):
            tex = f"#{key}{'inside' if k % 2 == 0 else 'center'}{1 + (k + 1) % 3}"
            plane = {"name": f"{lname}In{k}", "from": [round(-7.5 + sx, 2), 1.0, round(dz, 2)], "to": [round(7.5 + sx, 2), 16.0, round(dz, 2)],
                     "shade": False, "rotationOrigin": [0.0, 0.0, round(dz, 2)],
                     "faces": {"north": {"texture": tex, "uv": [8.0, 14.0, 24.0, 30.0], "windMode": [1, 1, 1, 1]},
                               "east": off(), "south": off(), "west": off(), "up": off(), "down": off()}}
            kids.append({"name": plane["name"] + "-turn", "from": [8.0, 0.0, 8.0], "to": [8.0, 0.0, 8.0], "rotationOrigin": [8.0, 0.0, 8.0],
                         "rotationY": round(yaw, 1), "faces": {}, "children": [plane]})
        layers.append({"name": lname, "from": [0.0, 0.0, 0.0], "to": [0.0, 0.0, 0.0], "faces": {}, "children": kids})
    src = open(os.path.join(shp, f"medium1-{kind}.json"), encoding="utf-8").read()
    textures = json.loads(re.sub(r"^\s*//.*$", "", src, flags=re.M))["textures"]
    d = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 32, "textureHeight": 32, "textureSizes": {},
         "textures": textures, "elements": layers}
    with open(os.path.join(shp, f"cards1-{kind}.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write("// made by tools/assets/understory/make_blocktypes.py (card_shape): six 70%-height cards and three core quads, each pushed 2-4 units off the axis along its normal\n")
        json.dump(d, f, indent="\t")


TUFT_LEAN = 1     # rotationX sign that tips a tuft card's top outward (local +z); checked in the 8-yaw offline render


def tuft_shape():
    """Cheatgrass short/very short (round 2, batches 14-16; the cross showed its centre edge line, then offset tufts read as flat
    cards): one tuft of six thin cards on a ring around the axis, leaning outward; none passes through the centre."""
    import random, math
    rng = random.Random(3307)
    shp = os.path.join(CONTENT, "shapes", "block", "plant", "grass")
    os.makedirs(shp, exist_ok=True)
    off = lambda: {"texture": "#null", "uv": [0.0, 0.0, 1.0, 1.0], "enabled": False}
    els = []
    # batch 16 (coordinator rig11: each tuft still read as two flat cards side by side): one tuft of six thin cards on a ring of
    # radius 3.5, 60 degrees apart, each 5.65 units wide (a 12 px column of the 48 px tile: u 0/4/8 of north and south, drawn for it
    # by make_p2.cheat_tufts) with its face toward the centre and its top leaning outward 15-25 degrees, so the blades fan out
    # batch 17 (rig12: thin sparse cards read as dead sticks): six wider cards, 7.53 units (a 16 px column, u 0/5.33/10.67, painted
    # as a dense vanilla-style tuft by make_p2.cheat_tufts), ring radius 3, leaning outward 10-16 degrees, overlapping into one tuft
    for k in range(6):
        phi = k * 60.0 + rng.uniform(-12, 12)
        a = math.radians(phi)
        at = [round(8 + 3.0 * math.cos(a), 2), 0.0, round(8 + 3.0 * math.sin(a), 2)]
        u0 = round(16.0 / 3 * (k // 2), 2)
        plane = {"name": f"Tuft{k}", "from": [-3.77, 0.0, 0.0], "to": [3.77, 22.6, 0.0], "shade": False, "rotationOrigin": [0.0, 0.0, 0.0],
                 "rotationX": round(TUFT_LEAN * rng.uniform(10, 16), 1),
                 "faces": {"north": {"texture": "#north" if k % 2 == 0 else "#south", "uv": [u0, 0.0, round(u0 + 16.0 / 3, 2), 16.0], "windMode": [0, 2, 2, 0], "windData": [0, 1, 1, 0]},
                           "east": off(), "south": off(), "west": off(), "up": off(), "down": off()}}
        els.append({"name": f"Tuft{k}-turn", "from": at, "to": at, "rotationOrigin": at,
                    "rotationY": round(90.0 - phi, 1), "faces": {}, "children": [plane]})     # local +z points out from the centre
    d = {"editor": {"allAngles": False, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16, "textureSizes": {},
         "textures": {}, "elements": els}
    with open(os.path.join(shp, "tufts.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write("// made by tools/assets/understory/make_blocktypes.py (tuft_shape): six cards on a ring of radius 3, leaning outward 10-16 degrees, none through the centre axis\n")
        json.dump(d, f, indent="\t")


broom_shape()
pampas_shape()
card_shape("baked")
card_shape("tint")
tuft_shape()
scrub_shape("baked")
scrub_shape("tint")
scrub_shape("baked", "banded1", banded=True)    # batch 13: scrub1 with every big plane in three stacked bands (ceanothus, accepted on scrub1, stays there)
scrub_shape("tint", "banded1", banded=True)
tall_shape("baked")
tall_shape("tint")
tall_shape("baked", "medium1", "dense1", 0.0, 45.0)    # round 2 (big sagebrush): medium1 doubled, turned 45, so its crossed planes do not read as an X
tall_shape("tint", "medium1", "dense1", 0.0, 45.0)
tall_shape("baked", "medium1", "thick1", 0.0, (30.0, 60.0))    # batch 10 (big sagebrush): three plane sets 30 apart (the dense1 X still showed through the dome)
tall_shape("tint", "medium1", "thick1", 0.0, (30.0, 60.0))
for name, data in (("fruitingbush", fruitingbush()), ("shrub", shrub()), ("tallplant", tallplant()), ("wildflower", wildflower()),
                   ("groundcover", groundcover())):
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent="\t")
with open(os.path.join(CONTENT, "patches", "wildcraft-drops.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(wildcraft_patch(), f, indent=" ")
print("done")
