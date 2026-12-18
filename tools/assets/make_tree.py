"""Makes one tree species' generated files from its spec (docs/VEGETATION.md, "Adding a tree").

    tools/.venv/Scripts/python.exe tools/assets/make_tree.py douglasfir [--no-textures]

Reads tools/assets/species/<id>.json (the spec) and tools/assets/species/<id>.py (its texture recipe), then writes:

    realworldassets/assets/realworldassets/textures/block/tree/<id>/*.png          textures (from the species' make(out)), and
                                                             treetrunk-debarked.png (derived from treetrunk.png)
    realworldassets/assets/realworldassets/shapes/block/tree/<id>/*.json            vanilla's branchy-leaves and sapling shapes with the
                                                             species' climate and season colour maps
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/log.json            realworldassets:log-{grown,placed}-<id>-{ud,ns,we}
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/logsection.json     realworldassets:logsection-{grown,placed}-<id>-{ne,se,sw,nw}-{ud,ns,we}
                                                             (only with "logSections": true, for 2 x 2 trunks)
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/logresin.json       realworldassets:logresin-{resin,resinharvested}-<id>-ud (only with "resin": true;
                                                             vanilla's resin pine log: harvest resin with a click, it refills in a week.
                                                             The species' treegen files get otherLogBlockCode/otherLogChance 0.01 as vanilla's fir)
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/wildbeehive.json    realworldassets:wildbeehive-inlog-<id> (wild hive in a log, placed by src/Climate/BeehiveGuard.cs)
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/debarkedlog.json    realworldassets:debarkedlog-<id>-{ud,ns,we}
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/leaves.json         realworldassets:leaves-{grown,grown1..7,placed}-<id>
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/leavesbranchy.json  realworldassets:leavesbranchy-{...}-<id>
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/sapling.json        realworldassets:sapling-<id>-{free,snow}
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/planks.json         realworldassets:planks-<id>-{ns,we,ud}
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/plankslab.json      realworldassets:plankslab-<id>-{rot}-{free,snow}
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/plankstairs.json    realworldassets:plankstairs-<id>-{up,down}-{n,e,s,w}-{free,snow}
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/woodenfence.json    realworldassets:woodenfence-<id>-{type}-free
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/woodenfencegate.json realworldassets:woodenfencegate-<id>-...
    realworldassets/assets/realworldassets/blocktypes/tree/<id>/supportbeam.json    realworldassets:supportbeam-<id>
    realworldassets/assets/realworldassets/itemtypes/tree/<id>/treeseed.json        realworldassets:treeseed-<id> (the leaves drop it; plant it)
    realworldassets/assets/realworldassets/worldgen/treegen/<id>-sapling.json       the tree a sapling grows into: <id>-young shrunk
    realworldassets/assets/realworldassets/recipes/grid/tree/<id>.json              boards, firewood, planks, debarking, beams, slabs, ...
    realworldassets/assets/realworldassets/lang/parts/tree-<id>.json                names (then run merge_lang.py)

It touches nothing outside these paths, so species can be made in parallel. Hand-written per species (not made here):
the spec and texture recipe, the tree generators (realworldassets/assets/realworldassets/worldgen/treegen/<id>-<size>.json), the roster entry
(realworldassets/assets/realworldassets/worldgen/rw-trees/<id>.json) and the reference sheet (docs/vegetation/species/<id>.md).
With "seasonMap": "<name>" in the spec the species gets a custom season colour map: tools/assets/make_colormap.py writes
textures/environment/seasons/<name>.png and patches/colormap-<name>.json from tools/assets/colormaps/<name>.json, and the
map's code is the species' seasonTint (see docs/VEGETATION.md, "Custom colour maps").
Vanilla's blocktypes, shapes and seed transforms are read from the game (VINTAGE_STORY, or the old name VS_ROOT; default G:\\Games\\Vintagestory).
"""
import argparse
import copy
import fnmatch
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VS = Path(os.environ.get("VINTAGE_STORY") or os.environ.get("VS_ROOT") or r"G:\Games\Vintagestory") / "assets" / "survival"
sys.path.insert(0, str(HERE))
from vsjson import load  # noqa: E402
from mods import CONTENT  # noqa: E402

ASSETS = CONTENT  # the content mod, Real World Asset Pack (realworldassets/assets/realworldassets)

# every species must make these textures (block/tree/<id>/<name>.png)
TEXTURES = ["bark", "bark-h", "bark2", "bark2-h", "treetrunk", "debarked", "planks1", "planks2", "planks3", "planks4",
            "branch", "leaves-large", "leaves-small1", "leaves-small2"]
# and these with "logSections": true (64 x 64, as vanilla's redwood-2x2)
TEXTURES_2X2 = ["bark-2x2", "bark2-2x2", "treetrunk-2x2", "debarked-2x2"]

KIND_DEFAULTS = {
    "conifer": {
        "seasonTint": "seasonalNeedles",
        "climateTint": "climatePlantTint",
        "branchyShape": "game:block/plant/leaves/branchy-pine",
        "branchyShapeLod0": "game:block/plant/leaves/branchy-pine-lod0",
        "saplingShape": "game:block/plant/sapling/plaintree/pine",
        "seedShape": "pine",
        # tree seeds per leaf block: vanilla's per-block rates scaled down, because our trees have 5-10 times
        # vanilla's leaf blocks, so a felled tree gives about as many seeds as a vanilla one
        "seedDrop": {"leaves": 0.01, "branchy": 0.025},
        "fellingSpread": 3,
    },
    "broadleaf": {
        "seasonTint": "seasonalFoliage",
        "climateTint": "climatePlantTint",
        "branchyShape": "game:block/plant/leaves/branchy",
        "branchyShapeLod0": "game:block/plant/leaves/branchy-lod0",
        "saplingShape": "game:block/plant/sapling/plaintree/oak",
        "seedShape": "oak",
        "seedDrop": {"leaves": 0.02, "branchy": 0.05},
        "fellingSpread": 4,
    },
}
# without a saplingShape / seedShape in the spec, the productWood's vanilla sapling and seed fit best
SAPLING_BY_WOOD = {w: f"game:block/plant/sapling/plaintree/{w}" for w in
                   ("birch", "maple", "walnut", "larch", "redwood", "oak", "pine", "acacia", "baldcypress")}
SEED_BY_WOOD = {w: w for w in ("pine", "larch", "redwood", "birch", "maple", "oak", "walnut", "baldcypress", "acacia")}
# species whose seed looks like neither their kind's nor their productWood's (a spec's seedShape still wins)
SEED_BY_SPECIES = {"oregonash": "maple", "westernjuniper": "baldcypress", "pacificyew": "baldcypress",
                   "portorfordcedar": "baldcypress", "myrtle": "walnut"}
SPEC_DEFAULTS = {
    "productWood": "pine",       # the vanilla wood its logs saw into (boards usable in every vanilla recipe)
    "burnDuration": 72,          # seconds a log burns (vanilla: pine 60, birch 78, oak 98)
    "materialDensity": 600,      # kg/m3 of the dry wood
    "saplingMatureDays": {"avg": 21, "var": 4},
    "saplingTreeGen": None,      # default realworldassets:<id>-sapling (made here from <id>-young), else <id>-young
    "saplingHeight": None,       # m at the sapling's average size; default half the young tree, 6-14 m
    "resin": False,              # resinous conifer: also make logresin (resin log) and put it in its tree generators
    "resinChance": 0.01,        # vanilla fir: otherLogChance 0.01
    "logSections": False,        # make 2 x 2 trunk quarter blocks (logsection), for generators with segments
    "mossyBark": False,          # a third bark alternate on the logs, moss-covered (_woodstyle.py's "mossy"; bigleaf maple)
}
LEAF_LEVELS = ["grown", "grown1", "grown2", "grown3", "grown4", "grown5", "grown6", "grown7", "placed"]
SOUNDS_WOOD = {"place": "game:block/planks", "walk": "game:walk/wood", "hit": "game:block/planks", "break": "game:block/planks",
               "byTool": {"Axe": {"hit": "game:block/chop", "break": "game:block/planks"}}}
SOUNDS_PLANKS = {"hit": "game:block/planks", "break": "game:block/planks", "place": "game:block/planks", "walk": "game:walk/wood"}
SOUNDS_PLANT = {"break": "game:block/plant", "place": "game:block/plant", "hit": "game:block/plant", "walk": "game:walk/grass",
                "inside": "game:walk/inside/leafy/bushrustle*"}
HAND = {"heldTpIdleAnimation": "holdbothhandslarge", "heldRightReadyAnimation": "heldblockready",
        "heldTpUseAnimation": "twohandplaceblock",
        "tpHandTransform": {"translation": {"x": -1.23, "y": -0.91, "z": -0.8}, "rotation": {"x": -2, "y": 25, "z": -78},
                            "scale": 0.4}}
SAPLING_SIZE = 0.85  # BlockEntitySapling grows its tree at a size of 0.6-1.1


def vanilla_exists(kind, loc):
    path = loc.split(":", 1)[1] if ":" in loc else loc
    return (VS / kind / (path + ".json")).exists()


def load_spec(sid):
    p = HERE / "species" / f"{sid}.json"
    with open(p, encoding="utf-8") as f:
        spec = json.load(f)
    if spec.get("id") != sid:
        raise SystemExit(f"{p}: id must be {sid!r}")
    kind = spec.get("kind")
    if kind not in KIND_DEFAULTS:
        raise SystemExit(f"{p}: kind must be one of {sorted(KIND_DEFAULTS)}")
    out = dict(SPEC_DEFAULTS)
    out.update(KIND_DEFAULTS[kind])
    pw = spec.get("productWood", out["productWood"])
    if pw in SAPLING_BY_WOOD and vanilla_exists("shapes", SAPLING_BY_WOOD[pw]):
        out["saplingShape"] = SAPLING_BY_WOOD[pw]
    out["seedShape"] = SEED_BY_SPECIES.get(sid) or SEED_BY_WOOD.get(pw) or out["seedShape"]
    if "saplingDrop" in spec and "seedDrop" not in spec:  # the old name: leaves now drop seeds, as vanilla's do
        spec = dict(spec, seedDrop=spec["saplingDrop"])
    out.update(spec)
    out["saplingTreeGenGiven"] = bool(spec.get("saplingTreeGen"))
    if spec.get("seasonMap"):  # a custom season colour map (tools/assets/colormaps/<name>.json) is the species' season tint
        import make_colormap
        cm = make_colormap.spec_path(spec["seasonMap"])
        if not cm.exists():
            raise SystemExit(f"{p}: seasonMap {spec['seasonMap']!r}: no {cm}")
        if "seasonTint" not in spec:
            out["seasonTint"] = load(cm)["code"]
    return out


def tex(sid, name):
    return {"base": f"realworldassets:block/tree/{sid}/{name}"}


def game(loc):
    """A vanilla asset path with its domain (shapes and textures without one would be looked up in ours)."""
    return loc if ":" in loc else "game:" + loc


def vanilla_bt(rel):
    """A vanilla block type to clone. Its sounds name paths without a domain, which in our domain would resolve to
    realworldassets:sounds/... that do not exist (silent blocks): they get game: here, at any depth (byTool)."""
    bt = load(VS / "blocktypes" / rel)
    if "sounds" in bt:
        bt["sounds"] = _game_sounds(bt["sounds"])
    return bt


def _game_sounds(v):
    if isinstance(v, str):
        return game(v)
    if isinstance(v, dict):
        return {k: _game_sounds(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_game_sounds(x) for x in v]
    return v


def burn(s):
    return {"burnTemperature": 800, "burnDuration": s["burnDuration"]}


# ---------------------------------------------------------------- shapes with the species' colour maps

def species_shape(s, base, name):
    """Copies a vanilla shape to shapes/block/tree/<id>/<name>.json with the species' colour maps on every element that
    has one. Vanilla bakes maps into its branchy-leaves and sapling shapes (seasonalFoliage, seasonalNeedles, ...), and
    an element's own map overrides the block's, so without this a red alder's branchy leaves would turn broadleaf
    autumn red. Elements without a map (the twigs) stay untinted. Returns the copy's location."""
    sh = load(VS / "shapes" / (base.split(":", 1)[-1] + ".json"))

    def walk(els):
        for e in els or []:
            if e.get("climateColorMap") or e.get("seasonColorMap"):
                e["climateColorMap"] = s["climateTint"]
                e["seasonColorMap"] = s["seasonTint"]
            walk(e.get("children"))
    walk(sh.get("elements"))
    # the shape's own textures are vanilla's: keep them resolvable from our domain
    sh["textures"] = {k: game(v) for k, v in (sh.get("textures") or {}).items()}
    write_json(ASSETS / "shapes" / "block" / "tree" / s["id"] / f"{name}.json", sh)
    return f"realworldassets:block/tree/{s['id']}/{name}"


def own_shape(loc):
    """Whether a shape location is one of ours (used as written, not copied from vanilla with the species' maps)."""
    return isinstance(loc, str) and loc.startswith("realworldassets:")


def species_textures_for(s, shape_base):
    """Our textures for a vanilla shape's texture codes, by what the vanilla texture is (bark, log end, leaves)."""
    sh = load(VS / "shapes" / (shape_base.split(":", 1)[-1] + ".json"))
    sid, out = s["id"], {}
    for code, path in (sh.get("textures") or {}).items():
        if "/leaves/" in path:
            out[code] = tex(sid, "leaves-large")
        elif "treetrunk" in path:
            out[code] = tex(sid, "treetrunk")
        elif "/bark/" in path:
            out[code] = tex(sid, "bark-h" if path.endswith("-h") else "bark")
        else:
            out[code] = {"base": game(path)}
    return out


# ---------------------------------------------------------------- blocktypes

def log_block(s):
    sid = s["id"]

    def t(n, **k):  # bark faces get the second bark as a random texture alternate, so tall trunks don't repeat
        v = dict(tex(sid, n), **k)
        if n in ("bark", "bark-h"):
            v["alternates"] = [dict(tex(sid, n.replace("bark", "bark2")), **k)]
            if s.get("mossyBark"):  # `mossyBark` (optional spec key): a third, moss-covered bark (_woodstyle.py's "mossy")
                v["alternates"].append(dict(tex(sid, n.replace("bark", "bark3")), **k))
        return v
    return {
        "code": "log",
        "class": "BlockLog",
        "behaviorsByType": {
            "*-grown-*": [{"name": "PushEventOnBlockBroken", "properties": {"eventName": "testForDecay"}},
                          {"name": "MyceliumHost"}, {"name": "RopeTieable"}],
            "*": [{"name": "Pillar"}, {"name": "MyceliumHost"},
                  {"name": "WrenchOrientable", "properties": {"baseCode": "realworldassets:log-placed-{wood}"}}],
        },
        "variantgroups": [
            {"code": "type", "states": ["grown", "placed"]},
            {"code": "wood", "states": [sid]},
            {"code": "rotation", "states": ["ud", "ns", "we"]},
        ],
        "creativeinventory": {"general": ["log-placed-*-ud"], "flora": ["log-placed-*-ud"],
                              "construction": ["log-placed-*-ud"]},
        "shape": {"base": "game:block/basic/cube"},
        "drawtype": "cube",
        "blockmaterial": "Wood",
        "requiredMiningTier": 1,
        "attributes": {
            "handbook": {"groupBy": ["log-*-{wood}-*"]},
            "treeFellingGroupCodeByType": {"log-grown-*": "{wood}"},
            "treeFellingGroupSpreadIndex": s["fellingSpread"],
            "preventsDecayByType": {"log-grown-*": True},
        },
        "texturesByType": {
            "*-ud": {"all": t("bark"), "up": t("treetrunk"), "down": t("treetrunk"),
                     **{f"inside-{f}": t("debarked", rotation=90) for f in ("north", "east", "south", "west")}},
            "*-ns": {"all": t("bark-h"), "up": t("bark"), "down": t("bark"),
                     "inside-up": t("debarked", rotation=90), "inside-down": t("debarked", rotation=90),
                     "inside-west": t("debarked"), "inside-east": t("debarked"),
                     "north": t("treetrunk"), "south": t("treetrunk")},
            "*-we": {"all": t("bark-h"), "up": t("bark-h"),
                     **{f"inside-{f}": t("debarked") for f in ("up", "down", "north", "south")},
                     "west": t("treetrunk"), "east": t("treetrunk")},
        },
        "replaceable": 500,
        "resistance": 4.5,
        "sounds": SOUNDS_WOOD,
        "drops": [{"type": "block", "code": "realworldassets:log-placed-{wood}-ud", "quantity": {"avg": 1}}],
        "combustibleProps": burn(s),
        "maxStackSize": 16,
        "materialDensity": s["materialDensity"],
        **HAND,
    }


# ---------------------------------------------------------------- resin logs (vanilla: blocktypes/wood/woodtyped/log-withresin.json)

RESIN_CHANCE = 0.01  # vanilla's otherLogChance for fir, scots pine, mountain pine and bristlecone pine


def resin_shapes():
    """vanilla's four resin log shapes, copied to our domain with their textures kept resolvable (shared by all species)."""
    for n in ("withresin1", "withresin2", "noresin1", "noresin2"):
        sh = load(VS / "shapes" / "block" / "wood" / "log" / f"{n}.json")
        sh["textures"] = {k: game(v) for k, v in (sh.get("textures") or {}).items()}
        write_json(ASSETS / "shapes" / "block" / "tree" / "logresin" / f"{n}.json", sh)


def logresin_block(s):
    """realworldassets:logresin-{resin,resinharvested}-<id>-ud: vanilla's log-resin-pine, with the species' bark. Harvest (click)
    gives game:resin and leaves a resinharvested log, which turns back after 168 hours; breaking either drops the placed log."""
    sid = s["id"]
    shapes = {}
    for typ, names in (("logresin-resinharvested-*", "noresin"), ("*", "withresin")):
        base = f"realworldassets:block/tree/logresin/{names}"
        alts = [{"base": f"{base}1", "rotateY": r} for r in (90, 180, 270)] + \
               [{"base": f"{base}2", "rotateY": r} for r in (0, 90, 180, 270)]
        shapes[typ] = {"base": f"{base}1", "alternates": alts}
    return {
        "code": "logresin",
        "class": "BlockLog",
        "entityClassByType": {"logresin-resinharvested-*": "Transient"},
        "behaviorsByType": {
            "logresin-resinharvested-*": [{"name": "PushEventOnBlockBroken", "properties": {"eventName": "testForDecay"}}],
            "*": [{"name": "PushEventOnBlockBroken", "properties": {"eventName": "testForDecay"}},
                  {"name": "Harvestable", "properties": {
                      "harvestTime": 1,
                      "harvestedStack": {"type": "item", "code": "game:resin", "quantity": {"avg": 1}},
                      "harvestedBlockCode": "realworldassets:logresin-resinharvested-{wood}-ud"}}],
        },
        "attributesByType": {
            "logresin-resinharvested-*": {
                "transientProps": {"convertFrom": "realworldassets:logresin-resinharvested-{wood}-ud",
                                   "convertTo": "realworldassets:logresin-resin-{wood}-ud", "inGameHours": "168"},
                "preventsDecay": True, "treeFellingGroupCode": "{wood}",
                "treeFellingGroupSpreadIndex": s["fellingSpread"]},
            "*": {"preventsDecay": True, "forageStatAffected": True, "treeFellingGroupCode": "{wood}",
                  "treeFellingGroupSpreadIndex": s["fellingSpread"]},
        },
        "variantgroups": [
            {"code": "type", "states": ["resin", "resinharvested"]},
            {"code": "wood", "states": [sid]},
            {"code": "rotation", "states": ["ud"]},
        ],
        "creativeinventory": {"general": ["*"], "flora": ["*"], "construction": ["*"]},
        "drawtype": "json",
        "blockmaterial": "Wood",
        "requiredMiningTier": 1,
        "shapeByType": shapes,
        "textures": {
            "bark": tex(sid, "bark"),
            "trunk": tex(sid, "treetrunk"),
            "resinbark1": dict(tex(sid, "bark"), overlays=["game:block/wood/bark/resin1"]),
            "resinbark2": dict(tex(sid, "bark"), overlays=["game:block/wood/bark/resin2"]),
        },
        "replaceable": 500,
        "resistance": 4.5,
        "sounds": SOUNDS_WOOD,
        "drops": [{"type": "block", "code": "realworldassets:log-placed-{wood}-ud", "quantity": {"avg": 1}}],
        "combustibleProps": burn(s),
        "maxStackSize": 16,
        "materialDensity": s["materialDensity"],
        "guiTransform": {"rotation": {"x": -22.6, "y": 135, "z": 0}},
        **HAND,
    }


def resin_treegens(s):
    """Adds otherLogBlockCode / otherLogChance (vanilla fir's: 1 log in 100 is a resin log) to the species' young, mature and
    old generators (text edit, so their hand-made layout stays). Idempotent. The sapling generator is made from young."""
    sid = s["id"]
    import re
    for size in ("young", "mature", "old"):
        p = ASSETS / "worldgen" / "treegen" / f"{sid}-{size}.json"
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8")
        if "otherLogBlockCode" in t:
            continue
        pat = f'logBlockCode: "realworldassets:log-grown-{sid}-ud",'
        if pat not in t:
            raise SystemExit(f"{p}: no {pat}")
        t = t.replace(pat, f'{pat} otherLogBlockCode: "realworldassets:logresin-resin-{sid}-ud", otherLogChance: {s["resinChance"]},', 1)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(t)


def hive_shape():
    """vanilla's in-log wild beehive shape, copied to our domain (its 'wild' texture stays vanilla's); shared by all species."""
    sh = load(VS / "shapes" / "block" / "beehive" / "wild-inlog.json")
    sh["textures"] = {k: game(v) for k, v in (sh.get("textures") or {}).items()}
    write_json(ASSETS / "shapes" / "block" / "tree" / "wildbeehive" / "wild-inlog.json", sh)


def wildbeehive_block(s):
    """realworldassets:wildbeehive-inlog-<id>: vanilla's wildbeehive-inlog in the species' bark. Vanilla's worldgen
    (BlockBeehive) hollows out an upright log and looks for game:wildbeehive-inlog-<wood>, which exists only for vanilla's
    woods; src/Climate/BeehiveGuard.cs places this block instead when the log is one of ours."""
    sid = s["id"]
    vb = vanilla_bt("wax/wildbeehive-inlog.json")
    bt = {k: v for k, v in vb.items() if k not in ("variantgroups", "textures", "shape", "drops", "attributes", "creativeinventory")}
    bt["code"] = "wildbeehive"
    # a path without a domain would resolve in ours (realworldassets:sounds/...), and there is no such sound
    bt["sounds"] = {k: (v if ":" in v else "game:" + v) if isinstance(v, str) else v for k, v in vb.get("sounds", {}).items()}
    bt["variantgroups"] = [{"code": "type", "states": ["inlog"]}, {"code": "wood", "states": [sid]}]
    bt["attributes"] = {"treeFellingGroupCode": "{wood}", "treeFellingGroupSpreadIndex": s["fellingSpread"],
                        "handbook": {"groupBy": ["wildbeehive-inlog-*"]}}
    bt["textures"] = {"bark": tex(sid, "bark"), "trunk": tex(sid, "treetrunk")}
    bt["shape"] = {"base": "realworldassets:block/tree/wildbeehive/wild-inlog"}
    bt["creativeinventory"] = {"general": ["*"], "flora": ["*"], "decorative": ["*"]}
    bt["drops"] = [{"type": "item", "code": "game:honeycomb", "quantity": {"avg": 3}}]
    return bt


def debarkedlog_block(s):
    """Vanilla's debarked log (axe + hammer + log in the grid), in the species' wood."""
    sid = s["id"]
    t = lambda n, **k: dict(tex(sid, n), **k)  # noqa: E731
    return {
        "code": "debarkedlog",
        "class": "BlockLog",
        "behaviors": [{"name": "Pillar"},
                      {"name": "WrenchOrientable", "properties": {"baseCode": "realworldassets:debarkedlog-{wood}"}}],
        "variantgroups": [
            {"code": "wood", "states": [sid]},
            {"code": "rotation", "states": ["ud", "ns", "we"]},
        ],
        "creativeinventory": {"general": ["*-ud"], "flora": ["*-ud"], "construction": ["*-ud"]},
        "shape": {"base": "game:block/basic/cube"},
        "drawtype": "cube",
        "blockmaterial": "Wood",
        "requiredMiningTier": 1,
        "attributes": {"handbook": {"groupBy": ["debarkedlog-{wood}-*"]}},
        "texturesByType": {
            "*-ud": {"all": t("debarked", rotation=90), "up": t("treetrunk-debarked"), "down": t("treetrunk-debarked")},
            "*-ns": {"all": t("debarked", rotation=90), "east": t("debarked"), "west": t("debarked"),
                     "north": t("treetrunk-debarked"), "south": t("treetrunk-debarked")},
            "*-we": {"all": t("debarked"), "west": t("treetrunk-debarked"), "east": t("treetrunk-debarked")},
        },
        "replaceable": 500,
        "resistance": 4.5,
        "sounds": SOUNDS_WOOD,
        "drops": [{"type": "block", "code": "realworldassets:debarkedlog-{wood}-ud", "quantity": {"avg": 1}}],
        "combustibleProps": burn(s),
        "maxStackSize": 16,
        "materialDensity": s["materialDensity"],
        **HAND,
    }


def logsection_block(s):
    """Vanilla's quarter-log blocks of a 2 x 2 trunk (only redwood has them in vanilla): trunk segments of generators."""
    sid = s["id"]
    bt = vanilla_bt("wood/woodtyped/log-section.json")
    bt["variantgroups"] = [
        {"code": "type", "states": ["grown", "placed"]},
        {"code": "wood", "states": [sid]},
        {"code": "segment", "states": ["ne", "se", "sw", "nw"]},
        {"code": "rotation", "states": ["ud", "ns", "we"]},
    ]
    bt["shapeByType"] = {k: dict(v, base=game(v["base"])) for k, v in bt["shapeByType"].items()}
    alt = lambda n: dict(tex(sid, n), alternates=[tex(sid, n.replace("bark", "bark2"))]  # noqa: E731
                         + ([tex(sid, n.replace("bark", "bark3"))] if s.get("mossyBark") else []))
    bt["textures"] = {
        "bark": alt("bark-2x2"), "wood": tex(sid, "treetrunk-2x2"), "inside": tex(sid, "debarked-2x2"),
        "north": tex(sid, "treetrunk"), "up": tex(sid, "treetrunk"),
        **{f: alt("bark") for f in ("down", "east", "south", "west")},
        **{f"inside-{f}": tex(sid, "debarked") for f in ("north", "east", "south", "west")},
    }
    bt["attributes"]["treeFellingGroupSpreadIndex"] = s["fellingSpread"]
    bt["drops"] = [{"type": "block", "code": "realworldassets:logsection-placed-{wood}-ne-ud", "quantity": {"avg": 1}}]
    bt.pop("combustiblePropsByType", None)
    bt["combustibleProps"] = burn(s)
    bt["materialDensity"] = s["materialDensity"]
    return bt


def leaves_block(s, branchy):
    sid = s["id"]
    code = "leavesbranchy" if branchy else "leaves"
    rot = {"rotateY": 10, "alternates": [{"rotateY": a} for a in (61, 113, 164, 216, 267, 319)]}
    textures = {
        "largeleaves": tex(sid, "leaves-large"),
        "smallleaves": {"base": f"realworldassets:block/tree/{sid}/leaves-small*"},
        "branch": tex(sid, "branch"),
    }
    drop = s["seedDrop"]["branchy" if branchy else "leaves"]
    b = {
        "code": code,
        "class": "BlockLeaves",
        "behaviorsByType": {
            "*-grown*-*": [{"name": "PushEventOnBlockBroken", "properties": {"eventName": "testForDecay"}},
                           {"name": "RainDrip"}],
            "*": [{"name": "RainDrip"}],
        },
        "attributes": {
            "handbook": {"groupBy": [f"{code}-*"]},
            "treeFellingGroupCodeByType": {
                **{f"*-grown-*": "0{wood}"},
                **{f"*-grown{i}-*": f"{i}{{wood}}" for i in range(1, 8)},
            },
            "treeFellingGroupSpreadIndex": 1 if branchy else 0,
            "canDecayByType": {"*-grown*-*": True},
            "allowOverlays": False,
        },
        "variantgroups": [
            {"code": "type", "states": LEAF_LEVELS},
            {"code": "wood", "states": [sid]},
        ],
        "creativeinventory": {"general": [f"{code}-placed-*"], "flora": [f"{code}-placed-*"]},
        "renderpass": "OpaqueNoCull",
        "faceCullMode": "CollapseMaterial",
        "blockmaterial": "Leaves",
        "vertexFlags": {"zOffset": 4, "windMode": "Leaves"},
        "textures": textures,
        "sideopaque": {"all": False},
        "sideao": {"all": True},
        "emitSideAo": {"all": False},
        "snowCoverage": True,
        "lightAbsorption": 1,
        # vanilla 1.22's leaves drop tree seeds (planted, they sprout into a sapling) and sticks, not saplings
        "drops": [
            {"type": "item", "code": "realworldassets:treeseed-{wood}", "quantity": {"avg": drop, "var": 0}},
            # `branchyDrop` (optional spec key): what the branchy leaves give in a stick's place (the fan palm's dead fronds: thatch)
            {"type": "item", "code": s.get("branchyDrop", "game:stick") if branchy else "game:stick",
             "quantity": {"avg": 1 if branchy else 0.02, "var": 0}},
        ] + ([{"type": "item", "code": "realworldassets:acorn-raw",
               "quantity": {"avg": s["acornDrop"]["branchy" if branchy else "leaves"], "var": 0}}] if s.get("acornDrop") else [])
          # `fruitDrop` (optional spec key): {"code": item code, "leaves": avg, "branchy": avg}, e.g. the fan palm's dates
          + ([{"type": "item", "code": s["fruitDrop"]["code"],
               "quantity": {"avg": s["fruitDrop"].get("branchy" if branchy else "leaves", 0), "var": 0}}]
             if s.get("fruitDrop") and s["fruitDrop"].get("branchy" if branchy else "leaves") else []),
        "sounds": SOUNDS_PLANT,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 10},
        "materialDensity": 300,
        **HAND,
        "frostable": True,
    }
    if branchy:
        # the colour maps live on the shape's leaf elements (as in vanilla's branchy shapes), so the twigs stay brown;
        # our copies carry the species' maps (species_shape)
        if own_shape(s["branchyShape"]):
            # a shape of ours (the fan palm's skirt of dead fronds): used as it is, its own colour maps (or none) and
            # textures for codes the block does not set; `branchyShapeLod0` defaults to the same shape, false for none
            # (a lod0 shape is drawn IN ADDITION to the shape near the player, as vanilla's leaves/normal-lod0 adds a cube
            # and two more crosses, so the same shape again only doubles it)
            shape = s["branchyShape"]
            lod0 = (s["branchyShapeLod0"] if own_shape(s["branchyShapeLod0"])
                    else None if s.get("branchyShapeLod0") is False else shape)
        else:
            shape = species_shape(s, s["branchyShape"], "branchy")
            lod0 = species_shape(s, s["branchyShapeLod0"], "branchy-lod0")
        b["shape"] = dict(base=shape, **rot)
        if lod0:
            b["lod0Shape"] = dict(base=lod0, **rot)
        b["shapeInventory"] = {"base": lod0 or shape}
        b["attributes"]["fenceConnect"] = {"north": False, "east": False, "west": False, "south": False}
        b["attributes"]["asphyxiating"] = False
        b["attributes"]["liquidBarrierOnSides"] = [0.0] * 6
        b["replaceable"] = 3000
        b["resistance"] = 0.9
    else:
        # `leavesShape` (optional spec key): another shape for the leaf block, e.g. the yucca rosette
        # (realworldassets/assets/realworldassets/shapes/block/tree/yucca/rosette.json); it reads #largeleaves / #smallleaves
        # `leavesShapeLod0` (optional): the near-range shape, drawn in addition to the shape near the player; default the
        # leavesShape, false for none (the fan palm: its crown again would only double it). The Pacific dogwood: vanilla's
        # normal-lod0 with the species' maps on its elements
        lshape = s.get("leavesShape", "game:block/plant/leaves/normal")
        lod0shape = s.get("leavesShapeLod0", s.get("leavesShape", "game:block/plant/leaves/normal-lod0"))
        b["shape"] = dict(base=lshape, **rot)
        if lod0shape:
            b["lod0Shape"] = dict(base=lod0shape, **rot)
        b["shapeInventory"] = {"base": lod0shape or lshape}
        if not s.get("leavesMapsInShape"):
            # (`leavesMapsInShape`: the shape's elements carry the maps themselves, so some of them, the fan palm's dead
            # fronds, can stay untinted; a block-level map would tint every element without its own)
            b["climateColorMap"] = s["climateTint"]
            b["seasonColorMap"] = s["seasonTint"]
        b["sidesolid"] = {"all": False}
        b["replaceable"] = 4000
        b["resistance"] = 0.5
        b["collisionbox"] = None
        b["guiTransform"] = {"scale": 0.8}
    return b


def sapling_block(s, treegen):
    sid = s["id"]
    vbase = s["saplingShape"]
    if own_shape(vbase):
        # a sapling shape of ours (the fan palm's seedling fans): as it is, with the species' leaf and bark textures
        shape = vbase
        textures = {"largeleaves": tex(sid, "leaves-large"), "bark": tex(sid, "bark"), "branch": tex(sid, "branch")}
    else:
        shape = species_shape(s, vbase, "sapling")
        textures = species_textures_for(s, vbase)
    textures["fertlow"] = {"base": "game:block/soil/fertlow"}  # the dirt mound of a planted seed
    attributes = {
        "treeGen": treegen,
        "handbook": {"groupBy": ["sapling-*"]},
        "reinforcable": True,
        "sproutDays": {"avg": 3, "var": 1},
        "matureDays": s["saplingMatureDays"],
    }
    potted = vbase.split(":")[-1].replace("/plaintree/", "/plaintree/potted/") + "-large"
    if not own_shape(vbase) and vanilla_exists("shapes", potted):
        attributes["plantContainable"] = {"largeContainer": {
            "shape": {"base": species_shape(s, potted, "sapling-potted")},
            "textures": species_textures_for(s, potted)}}
    return {
        "code": "sapling",
        "class": "BlockSapling",
        "entityclass": "Sapling",
        "variantgroups": [
            {"code": "wood", "states": [sid]},
            {"code": "cover", "states": ["free", "snow"]},
        ],
        "shape": {"base": shape},
        "textures": textures,
        "attributes": attributes,
        "creativeinventory": {"general": ["*-free"], "flora": ["*-free"]},
        "renderpass": "OpaqueNoCull",
        "drawtypeByType": {"*-free": "JSON", "*-snow": "JSONAndSnowLayer"},
        "randomDrawOffset": True,
        "randomizeRotations": True,
        "drops": [{"type": "block", "code": "realworldassets:sapling-{wood}-free", "quantity": {"avg": 1, "var": 0}}],
        "blockmaterial": "Plant",
        "sideopaqueByType": {"*-snow": {"all": False, "down": True}, "*": {"all": False}},
        "sidesolid": {"all": False},
        "replaceable": 5200,
        "lightAbsorption": 0,
        "resistance": 1,
        "collisionbox": None,
        "selectionbox": {"x1": 0.3, "y1": 0, "z1": 0.2, "x2": 0.7, "y2": 0.5, "z2": 0.7},
        "sounds": {"place": "game:block/plant", "break": "game:block/plant", "hit": "game:block/plant"},
        "rainPermeable": True,
        "materialDensity": 200,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 10},
        "guiTransform": {"rotation": {"x": -22, "y": -44, "z": 0}, "origin": {"x": 0.5, "y": 0.28, "z": 0.5},
                         "scale": 2.6},
        "tpHandTransform": {"translation": {"x": -1.3, "y": -1, "z": -1}, "rotation": {"x": 2, "y": -12, "z": -105},
                            "scale": 0.5},
        "groundTransform": {"translation": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": -45, "z": 0},
                            "origin": {"x": 0.5, "y": 0, "z": 0.5}, "scale": 3},
        "frostable": True,
    }


def planks_block(s):
    sid = s["id"]
    p = {"base": f"realworldassets:block/tree/{sid}/planks*"}
    return {
        "code": "planks",
        "behaviors": [{"name": "Pillar", "properties": {"rotationVariantCode": "orientation"}},
                      {"name": "WrenchOrientable", "properties": {"baseCode": "realworldassets:planks-{wood}"}}],
        "variantgroups": [
            {"code": "wood", "states": [sid]},
            {"code": "orientation", "states": ["ns", "we", "ud"]},
        ],
        "creativeinventory": {"general": ["*-ud"], "construction": ["*-ud"]},
        "shape": {"base": "game:block/basic/cube"},
        "blockmaterial": "Wood",
        "drawtype": "cube",
        "texturesByType": {
            "*-ud": {"all": dict(p, rotation=90)},
            "*-we": {"all": dict(p, rotation=0)},
            "*-ns": {"all": dict(p), "verticals": dict(p, rotation=90)},
        },
        "resistance": 3.5,
        "sounds": SOUNDS_PLANKS,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 20},
        "maxStackSize": 32,
        "materialDensity": s["materialDensity"],
        **HAND,
        "drops": [{"type": "block", "code": "realworldassets:planks-{wood}-ud"}],
    }


def plankslab_block(s):
    """Vanilla's plank slab (all six orientations, snow cover) in the species' planks."""
    sid = s["id"]
    bt = vanilla_bt("wood/woodtyped/plankslab.json")
    bt["variantgroups"][0] = {"code": "wood", "states": [sid]}
    bt["behaviors"][1]["properties"]["baseCode"] = "realworldassets:plankslab-{wood}-*-{cover}"
    bt["shapeByType"] = {k: dict(v, base=game(v["base"])) for k, v in bt["shapeByType"].items()}
    bt["textures"] = {"sides": {"base": f"realworldassets:block/tree/{sid}/planks*"}}
    bt["attributes"]["handbook"] = {"groupBy": ["plankslab-{wood}-*"]}
    bt["drops"] = [{"type": "block", "code": "realworldassets:plankslab-{wood}-down-free"}]
    bt["materialDensity"] = s["materialDensity"]
    return bt


def plankstairs_block(s):
    """Vanilla's plank stairs in the species' planks (its orientation groups written out: worldproperties are vanilla's)."""
    sid = s["id"]
    bt = vanilla_bt("wood/woodtyped/plankstairs.json")
    bt["variantgroups"] = [
        {"code": "wood", "states": [sid]},
        {"code": "verticalorientation", "states": ["up", "down"]},
        {"code": "horizontalorientation", "states": ["north", "east", "south", "west"]},
        {"code": "cover", "states": ["free", "snow"]},
    ]
    bt["behaviors"][0]["properties"]["baseCode"] = "realworldassets:plankstairs-{wood}-*-{cover}"
    bt["shapeByType"] = {k: dict(v, base=game(v["base"])) for k, v in bt["shapeByType"].items()}
    bt.pop("texturesByType", None)
    bt["textures"] = {"all": {"base": f"realworldassets:block/tree/{sid}/planks*"}}
    bt["attributes"]["handbook"] = {"groupBy": ["plankstairs-{wood}-*"]}
    bt["drops"] = [{"type": "block", "code": "realworldassets:plankstairs-{wood}-up-north-free"}]
    bt["materialDensity"] = s["materialDensity"]
    return bt


def fence_textures(sid):
    return {"horizontal": dict(tex(sid, "debarked"), overlays=["game:block/slightlydarker"]),
            "vertical": dict(tex(sid, "debarked"), rotation=90)}


def fence_block(s, cover="free"):
    """Vanilla's wooden fence (its posts and rails are debarked wood) in the species' wood; cover "snow" is vanilla's
    fence-snow.json (the fence with snow settled on it: no creative entry, and no rope-post attachment)."""
    sid = s["id"]
    bt = vanilla_bt(f"wood/woodtyped/fence-{cover}.json")
    bt["variantgroups"][0] = {"code": "wood", "states": [sid]}
    bt["shapebytype"] = {k: dict(v, base=game(v["base"])) for k, v in bt["shapebytype"].items()}
    bt["drawtypeByType"] = {k: v for k, v in bt["drawtypeByType"].items() if k.endswith("-" + cover)}  # (vanilla's lists both)
    bt["textures"] = fence_textures(sid)
    bt["attributes"]["handbook"] = {"groupBy": ["woodenfence-{wood}-*"]}
    if "attachableToEntity" in bt["attributes"]:
        bt["attributes"]["attachableToEntity"]["attachedShape"]["base"] = game(
            bt["attributes"]["attachableToEntity"]["attachedShape"]["base"])
    bt["materialDensity"] = s["materialDensity"]
    return bt


def fencegate_block(s):
    sid = s["id"]
    bt = vanilla_bt("wood/woodtyped/fencegate.json")
    bt["variantgroups"][0] = {"code": "wood", "states": [sid]}
    bt["shapebytype"] = {k: dict(v, base=game(v["base"])) for k, v in bt["shapebytype"].items()}
    bt["textures"] = fence_textures(sid)
    bt["attributes"]["handbook"] = {"groupBy": ["woodenfencegate-{wood}-*"]}
    bt["materialDensity"] = s["materialDensity"]
    return bt


def supportbeam_block(s):
    """Vanilla's support beam (sawn from a debarked log; holds up unstable rock), in the species' debarked wood."""
    sid = s["id"]
    bt = vanilla_bt("wood/woodtyped/suppportbeam.json")
    bt["variantgroups"] = [{"code": "wood", "states": [sid]}]
    bt["entityBehaviorsByType"] = {"*": [{"name": "SupportBeam"}]}
    bt["shape"] = {"base": game(bt["shape"]["base"])}
    bt["textures"] = {"wood": tex(sid, "debarked")}
    bt["materialDensity"] = s["materialDensity"]
    return bt


def treeseed_item(s):
    """The species' tree seed, vanilla's ItemTreeSeed: shift + right click on soil plants realworldassets:sapling-<id>-free
    as a seed, which sprouts into a sapling in a day or two, then grows into the species' sapling tree."""
    sid, seed = s["id"], s["seedShape"]
    v = load(VS / "itemtypes" / "resource" / "treeseed.json")
    # seedShape "realworldassets:item/..." is a seed shape of ours (sugar pine's long cone, juniper's berries); seedLike names
    # the vanilla seed whose hand, ground and gui transforms it takes
    own = ":" in seed
    probe = f"treeseed-{s.get('seedLike', 'pine') if own else seed}"

    def by_type(key):
        for pat, val in (v.get(key) or {}).items():
            if fnmatch.fnmatchcase(probe, pat):
                return val
        return None
    if own:
        shape = seed
        sh = load(ASSETS / "shapes" / (seed.split(":", 1)[1] + ".json"))
    else:
        shape = f"game:item/resource/seeds/{seed}"
        sh = load(VS / "shapes" / "item" / "resource" / "seeds" / f"{seed}.json")
    item = {
        "code": "treeseed",
        "class": "ItemTreeSeed",
        "maxstacksize": 64,
        "attributes": dict(copy.deepcopy(v["attributes"]), handbook={"groupBy": ["treeseed-*"]},
                           **(by_type("attributesByType") or {})),
        "variantgroups": [{"code": "type", "states": [sid]}],
        "shape": {"base": shape},
        "textures": {k: {"base": game(p)} for k, p in (sh.get("textures") or {}).items()},
        "creativeinventory": {"general": ["*"], "items": ["*"]},
        "materialDensity": by_type("materialDensityByType") or 200,
        "combustibleProps": {"burnTemperature": 600, "burnDuration": 1},
    }
    # `seedSatiety` (optional spec key): a nut people ate, food as vanilla's walnut seed is (pine nuts, chinquapins)
    if s.get("seedSatiety"):
        item["nutritionProps"] = {"satiety": s["seedSatiety"], "foodcategory": "Protein"}
        item["transitionableProps"] = [{"type": "Perish", "freshHours": {"avg": 2160}, "transitionHours": {"avg": 336},
                                        "transitionedStack": {"type": "item", "code": "game:rot"}, "transitionRatio": 0.25}]
    for key, out in (("guiTransformByType", "guiTransform"), ("groundTransformByType", "groundTransform"),
                     ("tpHandTransformByType", "tpHandTransform")):
        t = by_type(key)
        if t:
            item[out] = t
    return item


# ---------------------------------------------------------------- the sapling's tree

def shrink(cfg, k):
    """The generator with every trunk's and branch's width loss times k: the same tree, k times shorter, with branches
    k times shorter, but the same widths, so it keeps its share of logs, branchy leaves and leaves (scaling its
    sizeMultiplier instead would thin it into a bare pole with a tuft)."""
    c = copy.deepcopy(cfg)
    for part in ("trunks", "branches"):
        lst = next((v for kk, v in c.items() if kk.lower() == part), None) or []
        for d in lst:
            for kk in list(d):
                if kk.lower() == "widthloss":
                    d[kk] = round(float(d[kk]) * k, 5)
                elif kk.lower() == "randomwidthloss" and isinstance(d[kk], dict):
                    d[kk] = {a: (round(float(b) * k, 5) if a.lower() in ("avg", "var") else b) for a, b in d[kk].items()}
    return c


def sapling_generator(s):
    """Writes worldgen/treegen/<id>-sapling.json: the species' young generator shrunk (shrink) so the tree a sapling
    grows into (BlockEntitySapling: size 0.6-1.1) is a young tree of saplingHeight m, not a 50-year one.
    Returns its code, or None if the species has no young generator."""
    sid = s["id"]
    young = ASSETS / "worldgen" / "treegen" / f"{sid}-young.json"
    if not young.exists():
        return None
    import treepreview as tp
    raw = young.read_bytes()
    cfg = load(young)

    def height(c, size):
        hs = []
        for seed in (1, 2, 3):
            blocks, _ = tp.grow(c, size, seed=seed)
            hs.append(max(b[1] for b in blocks) + 1 if blocks else 0)
        return sum(hs) / len(hs)

    h1, h85 = height(cfg, 1.0), height(cfg, SAPLING_SIZE)
    target = s.get("saplingHeight") or min(14.0, max(6.0, 0.5 * h1))
    k = 1.0
    if h85 > target:
        lo, hi = 1.0, 12.0
        for _ in range(14):
            mid = (lo + hi) / 2
            if height(shrink(cfg, mid), SAPLING_SIZE) > target:
                lo = mid
            else:
                hi = mid
        k = round((lo + hi) / 2, 3)
    out = shrink(cfg, k)
    got = height(out, SAPLING_SIZE)
    young_sha = hashlib.sha1(raw.replace(b"\r\n", b"\n")).hexdigest()[:12]   # (line endings left out: a checkout may add CRs)
    head = (f"// Generated by tools/assets/make_tree.py from {sid}-young.json (sha1 {young_sha}): "
            f"the tree a planted\n// {sid} sapling grows into (BlockEntitySapling grows it at size 0.6-1.1). The young "
            f"form with every width loss times {k:g},\n// about {got:.0f} m at size {SAPLING_SIZE} instead of "
            f"{h85:.0f} m. Do not edit: change {sid}-young.json and run make_tree.py {sid} --no-textures.\n")
    path = ASSETS / "worldgen" / "treegen" / f"{sid}-sapling.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(head)
        json.dump(out, f, indent="\t", ensure_ascii=False)
        f.write("\n")
    print(f"{sid}: sapling tree {got:.0f} m at size {SAPLING_SIZE} (young {h85:.0f} m)")
    return f"realworldassets:{sid}-sapling"


# ---------------------------------------------------------------- recipes and names

def recipes(s):
    sid, pw = s["id"], s["productWood"]
    saw = {"type": "item", "tags": ["tool-saw"], "isTool": True}
    axe = {"type": "item", "tags": ["tool-axe"], "isTool": True}
    hammer = {"type": "item", "tags": ["tool-hammer"], "isTool": True}
    stick = {"type": "item", "code": "game:stick"}
    log = {"type": "block", "code": f"realworldassets:log-placed-{sid}-ud"}
    planks = {"type": "block", "code": f"realworldassets:planks-{sid}-*"}
    boards = lambda n: {"type": "item", "code": f"game:plank-{pw}", "quantity": n}  # noqa: E731
    block = lambda code, n: {"type": "block", "code": f"realworldassets:{code}", "quantity": n}  # noqa: E731
    r = [
        # a log saws into vanilla boards of the nearest vanilla wood, so it works in every vanilla recipe
        {"ingredientPattern": "SL", "ingredients": {"S": saw, "L": log}, "width": 2, "height": 1, "shapeless": True,
         "recipeGroup": 1, "output": boards(12)},
        {"ingredientPattern": "A\tL", "ingredients": {"A": axe, "L": log}, "width": 1, "height": 2,
         "output": {"type": "item", "code": "game:firewood", "quantity": 4}},
        # two logs and a saw make the species' own planks (a log is 12 boards, a planks block 4). Not shapeless: the game would
        # take the boards' recipe, a saw and one log, for it; a recipe with a shape is looked for first
        {"ingredientPattern": "SLL", "ingredients": {"S": saw, "L": log}, "width": 3, "height": 1,
         "output": block(f"planks-{sid}-ud", 6)},
        # and the planks saw back into vanilla boards
        {"ingredientPattern": "SP", "ingredients": {"S": saw, "P": planks}, "width": 2, "height": 1, "shapeless": True,
         "output": boards(4)},
        # debarking, as vanilla's: axe, hammer and a log; a debarked log saws into 3 support beams
        {"ingredientPattern": "AHL", "ingredients": {"A": axe, "H": hammer, "L": log}, "width": 3, "height": 1,
         "shapeless": True, "output": block(f"debarkedlog-{sid}-ud", 1)},
        {"ingredientPattern": "HL", "ingredients": {"H": saw, "L": {"type": "block", "code": f"realworldassets:debarkedlog-{sid}-ud"}},
         "width": 2, "height": 1, "shapeless": True, "output": block(f"supportbeam-{sid}", 3)},
        # slabs and stairs from the species' planks, board for board as vanilla's (slab 2 boards, stairs 3, planks 4)
        {"ingredientPattern": "PP", "ingredients": {"P": planks}, "width": 2, "height": 1,
         "output": block(f"plankslab-{sid}-down-free", 4)},
        {"ingredientPattern": "P_\tPP", "ingredients": {"P": planks}, "width": 2, "height": 2,
         "output": block(f"plankstairs-{sid}-up-north-free", 4)},
        {"ingredientPattern": "SL", "ingredients": {"S": saw, "L": {"type": "block", "code": f"realworldassets:plankslab-{sid}-down-free"}},
         "width": 2, "height": 1, "shapeless": True, "output": boards(2)},
        {"ingredientPattern": "SL", "ingredients": {"S": saw, "L": {"type": "block", "code": f"realworldassets:plankstairs-{sid}-up-north-free"}},
         "width": 2, "height": 1, "shapeless": True, "output": boards(3)},
        # (vanilla's slab placement-mode recipe: the OmniRotatable behaviour cycles the mode)
        {"ingredientPattern": "L", "ingredients": {"L": {"type": "block", "code": f"realworldassets:plankslab-{sid}-down-free"}},
         "width": 1, "height": 1, "output": block(f"plankslab-{sid}-down-free", 1)},
        # fence: vanilla's 4 boards and 2 sticks make 8; gate: vanilla's 2 boards and 4 sticks make 1, so 2 planks (8 boards) make 4
        {"ingredientPattern": "SPS", "ingredients": {"S": stick, "P": planks}, "width": 3, "height": 1,
         "output": block(f"woodenfence-{sid}-ew-free", 8)},
        {"ingredientPattern": "SPS\tSPS", "ingredients": {"S": stick, "P": planks}, "width": 3, "height": 2,
         "output": block(f"woodenfencegate-{sid}-n-closed-left-free", 4)},
        # bridges to vanilla's wood, for what takes game: wood by name (docs/ASSET-INTEGRATION.md): the sailing ship's first stage
        # (game:log-placed-*) and the water wheel and ship's beams (game:supportbeam-<wood>); our log is vanilla's log of its
        # productWood, and our beam its beam, one for one (a debarked log still saws into 3 of our own beams)
        {"ingredientPattern": "L", "ingredients": {"L": {"type": "block", "code": f"realworldassets:log-*-{sid}-*"}},
         "width": 1, "height": 1, "output": {"type": "block", "code": f"game:log-placed-{pw}-ud", "quantity": 1}},
        {"ingredientPattern": "B", "ingredients": {"B": {"type": "block", "code": f"realworldassets:supportbeam-{sid}"}},
         "width": 1, "height": 1, "output": {"type": "block", "code": f"game:supportbeam-{pw}", "quantity": 1}},
    ]
    if s["logSections"]:
        sec = {"type": "block", "code": f"realworldassets:logsection-placed-{sid}-ne-ud"}
        r += [
            {"ingredientPattern": "SL", "ingredients": {"S": saw, "L": sec}, "width": 2, "height": 1, "shapeless": True,
             "recipeGroup": 1, "output": boards(12)},
            {"ingredientPattern": "A\tL", "ingredients": {"A": axe, "L": sec}, "width": 1, "height": 2,
             "output": {"type": "item", "code": "game:firewood", "quantity": 4}},
            {"ingredientPattern": "L", "ingredients": {"L": {"type": "block", "code": f"realworldassets:logsection-placed-{sid}-*"}},
             "width": 1, "height": 1, "output": {"type": "block", "code": f"game:log-placed-{pw}-ud", "quantity": 1}},
        ]
    return r


def lang(s):
    sid, name = s["id"], s["name"]
    names = {
        f"block-log-*-{sid}-*": f"{name} log",
        f"block-debarkedlog-{sid}-*": f"Debarked log ({name})",
        f"block-leaves-*-{sid}": f"{name} leaves",
        f"block-leavesbranchy-*-{sid}": f"{name} branchy leaves",
        f"block-sapling-{sid}-*": f"{name} sapling",
        f"block-planks-{sid}-*": f"{name} planks",
        f"block-plankslab-{sid}-*": f"{name} slab",
        f"block-plankstairs-{sid}-*": f"{name} stairs",
        f"block-woodenfence-{sid}-*": f"Wooden fence ({name})",
        f"block-woodenfencegate-{sid}-*": f"Wooden fence gate ({name})",
        f"block-supportbeam-{sid}": f"{name} support beam",
        f"block-wildbeehive-inlog-{sid}": f"Wild beehive in {name.lower() if not name[1:2].islower() else name} tree",
        f"item-treeseed-{sid}": f"{name} seed",
        # BlockEntitySapling names a planted seed with this key in the game domain
        f"game:treeseed-planted-{sid}": f"Planted seed ({name})",
        f"treegen-species-{sid}": name,
    }
    if s["resin"]:
        names[f"block-logresin-resin-{sid}-*"] = f"Leaking {name} log with resin"
        names[f"block-logresin-resinharvested-{sid}-*"] = f"Leaking {name} log"
    if s["logSections"]:
        names[f"block-logsection-*-{sid}-*"] = f"{name} log section"
    # `about` (spec key): a sentence or two for the handbook, on the log, the sapling and the seed
    if s.get("about"):
        for key in (f"blockdesc-log-*-{sid}-*", f"blockdesc-sapling-{sid}-*", f"itemdesc-treeseed-{sid}"):
            names[key] = s["about"]
    names.update(s.get("lang", {}))
    return names


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent="\t", ensure_ascii=False)
        f.write("\n")


# ---------------------------------------------------------------- textures

def leafstyle(out, sid):
    """The leaf textures of every species come from species/_leafstyle.py (vanilla's leaf style), whatever the recipe wrote."""
    spec = importlib.util.spec_from_file_location("_leafstyle", HERE / "species" / "_leafstyle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.write(out, sid)


def make_textures(s, out):
    sid = s["id"]
    p = HERE / "species" / f"{sid}.py"
    spec = importlib.util.spec_from_file_location(f"species_{sid}", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out.mkdir(parents=True, exist_ok=True)
    mod.make(out)
    leafstyle(out, sid)
    need = TEXTURES + (TEXTURES_2X2 if s["logSections"] else [])
    if s.get("mossyBark"):
        need += ["bark3", "bark3-h"] + (["bark3-2x2"] if s["logSections"] else [])
    missing = [n for n in need if not (out / f"{n}.png").exists()]
    if missing:
        raise SystemExit(f"{p}: make() did not write {', '.join(missing)}")


def derive_debarked_end(out):
    """treetrunk-debarked.png, the end of a debarked log: the log end with its bark taken off. Our log ends are a disc
    of rings with bark in the corners; past radius R0 every pixel takes the ring pixel mirrored inward, so the rings run
    out to the edges as on vanilla's debarked ends. Kept if the recipe wrote it (newer than treetrunk.png)."""
    import numpy as np
    from PIL import Image
    src, dst = out / "treetrunk.png", out / "treetrunk-debarked.png"
    if not src.exists() or (dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime):
        return
    a = np.asarray(Image.open(src).convert("RGBA"))
    n = a.shape[0]
    c = (n - 1) / 2.0
    r0 = n * 11.5 / 32  # inside the pale sapwood band, which a debarked end (as vanilla's) does not show
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    dx, dy = xx - c, yy - c
    r = np.hypot(dx, dy)
    rr = np.where(r > r0, np.maximum(2 * r0 - r, 1.0), r)
    k = np.where(r > 0, rr / np.maximum(r, 1e-9), 1.0)
    sx = np.clip(np.rint(c + dx * k), 0, n - 1).astype(int)
    sy = np.clip(np.rint(c + dy * k), 0, n - 1).astype(int)
    b = a[sy, sx].copy()
    b[..., 3] = 255
    Image.fromarray(b, "RGBA").save(dst, optimize=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("species", help="species id (docs/VEGETATION.md, 'Species ids')")
    ap.add_argument("--no-textures", action="store_true",
                    help="do not run the species' texture recipe (derived textures are still made from its outputs)")
    a = ap.parse_args()
    sid = a.species
    s = load_spec(sid)
    tdir = ASSETS / "textures" / "block" / "tree" / sid
    if not a.no_textures:
        make_textures(s, tdir)
    derive_debarked_end(tdir)
    if s.get("seasonMap"):
        import make_colormap
        make_colormap.make(s["seasonMap"])
    if s["resin"]:
        resin_treegens(s)
    treegen = s["saplingTreeGen"] if s["saplingTreeGenGiven"] else (sapling_generator(s) or f"realworldassets:{sid}-young")
    bt = ASSETS / "blocktypes" / "tree" / sid
    write_json(bt / "log.json", log_block(s))
    write_json(bt / "debarkedlog.json", debarkedlog_block(s))
    hive_shape()
    write_json(bt / "wildbeehive.json", wildbeehive_block(s))
    if s["resin"]:
        resin_shapes()
        write_json(bt / "logresin.json", logresin_block(s))
    elif (bt / "logresin.json").exists():
        (bt / "logresin.json").unlink()
    write_json(bt / "leaves.json", leaves_block(s, False))
    write_json(bt / "leavesbranchy.json", leaves_block(s, True))
    write_json(bt / "sapling.json", sapling_block(s, treegen))
    write_json(bt / "planks.json", planks_block(s))
    write_json(bt / "plankslab.json", plankslab_block(s))
    write_json(bt / "plankstairs.json", plankstairs_block(s))
    write_json(bt / "woodenfence.json", fence_block(s))
    write_json(bt / "woodenfencesnow.json", fence_block(s, "snow"))
    write_json(bt / "woodenfencegate.json", fencegate_block(s))
    write_json(bt / "supportbeam.json", supportbeam_block(s))
    if s["logSections"]:
        write_json(bt / "logsection.json", logsection_block(s))
    elif (bt / "logsection.json").exists():
        (bt / "logsection.json").unlink()
    write_json(ASSETS / "itemtypes" / "tree" / sid / "treeseed.json", treeseed_item(s))
    write_json(ASSETS / "recipes" / "grid" / "tree" / f"{sid}.json", recipes(s))
    write_json(ASSETS / "lang" / "parts" / f"tree-{sid}.json", lang(s))
    print(f"{sid}: blocktypes, seed, sapling tree, recipes, lang part" + ("" if a.no_textures else " and textures")
          + " written. Next: tools/assets/merge_lang.py, tools/assets/validate.py")


if __name__ == "__main__":
    main()
