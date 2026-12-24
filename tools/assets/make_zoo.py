"""Writes the catalogue of the test zoo (/rw zoo, realworldassets/src/Zoo): realworldassets/assets/realworldassets/config/zoo.json.

    tools/.venv/Scripts/python.exe tools/assets/make_zoo.py

The zoo is a row of compact habitat plots that show every asset of ours (both mods) in a natural setting, so style deficiencies
show when walking through. This script decides what stands in which plot, from the mods' own data:

  trees     the species of the roster (worldgen/rw-trees of both mods), placed by the vegetation class table (config/vegetation-classes.json:
            each habitat is a set of classes; a species is shown where its summed class weight is highest, then wherever it is the
            top of the list), sizes as TreeRoster names them (`/rwtree lineup`: young mature old, snag; "sapling" is the planted sapling block)
  plants    the class table's understory weights through the block patches (worldgen/rw-blockpatches, rw-surfacepatches of both mods)
            and the block patches, to the concrete blocks they place
  vanilla   the plants of vanilla's own worldgen block patches (survival/worldgen/blockpatches) that still run in a Real World world
            (not the ones src/Worldgen/UnderstoryPass.cs drops), in every plot whose reference climate they accept
  blocks    ground, rock and road blocks of the base mod and the content, tree wood products (the "woodyard"), in rows
  animals   Wildlife.cs's habitat rows and the entity spawn conditions (cougar, horse, burro, marmot, pika, pinnipeds)
  birds     config/birds/<bird>.json "habitat" (temperature, rain, forest, water, elevation, latitude) against each plot's reference climate

Every block and entity of ours must be placed or excluded with a reason; otherwise the script prints what is left over and exits 1.
The schema is in the /rw zoo builder's notes (field names as the builder reads them); optional additions of this script are
documented at the end of this docstring.

Additions to the schema (all optional): habitat "clim" (the plot's reference climate: temp C, rain, forest, elev m, lat; the
builder reads it), habitat "kind" ("natural" or "yard": a plot of single-block rows with no living content),
plants[].nearWater (the plant needs the plot's water next to it), plants[].variantOf (informational), trees[].standIn (true when the
species has no assets of ours: the base mod's vanilla stand-in roster entry, so "sapling" is absent), excluded[].code may hold `*`
wildcards (one pattern for the same variant of many species), and "stats" (counts, informational).
"""
import fnmatch
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import integration as I  # noqa: E402  (loads validate: MODS, our_assets, block_exists)
from vsjson import load  # noqa: E402
from mods import BASE, CONTENT, REPO  # noqa: E402

OUT = CONTENT / "config" / "zoo.json"
BIRD_CONF = CONTENT / "config" / "birds"
OWN_DOMAINS = {d for d, _ in I.MODS}
CONTENT_DOM, BASE_DOM = "realworldassets", "realworld"

# ------------------------------------------------------------------------------------------------ habitats
# code: (name, ref lat/lon, climate for the bird fit {temp C, rain 0..1, forest 0..1, elev m, lat}, water kind, vegetation classes,
#        ground (top, under, patches), animals' habitat, extra blocks)
H = {}


def habitat(code, name, lat, lon, temp, rain, forest, elev, water, classes, top, under, patches=(), water_shape=None):
    H[code] = dict(code=code, name=name, lat=lat, lon=lon, clim=dict(temp=temp, rain=rain, forest=forest, elev=elev, lat=lat),
                   water=water, classes=classes, top=top, under=under, patches=list(patches), water_shape=water_shape)


habitat("coast", "Coastal dunes, beach and estuary", 44.42, -124.08, 11, 0.8, 0.25, 10, "salt",
        ["coastal_dune", "tidal_marsh"], "game:sand-sandstone", "game:sand-sandstone",
        [{"block": "realworld:wetsand-limestone", "share": 0.15}], ("strip", 6))
habitat("rainforest", "Temperate rainforest (Hoh, outer coast)", 47.86, -123.93, 10, 1.0, 0.9, 150, "none",
        ["olympic_rainforest", "hypermaritime_cedar_hemlock", "coast_spruce_hemlock", "coast_spruce_hemlock_old",
         "coast_young_alder_spruce", "wooded_swamp"], "game:forestfloor-7", "game:soil-high-none")
habitat("westconifer", "Westside Douglas-fir and western hemlock forest", 44.1, -122.3, 10, 0.8, 0.85, 450, "none",
        ["westside_df_hemlock", "westside_df_hemlock_old", "westside_young_df_alder", "westside_hardwood_conifer",
         "westside_young_wet_alder", "silver_fir_hemlock", "silver_fir_hemlock_old", "silver_fir_young", "westside_montane_shrub"],
        "game:forestfloor-6", "game:soil-medium-none")
habitat("oakwood", "Mixed oak savanna and woodland (Willamette valley, Klamath, California foothills)", 44.6, -123.1, 12, 0.5, 0.3, 120,
        "none", ["valley_oak_ash_fir", "westside_dry_df_madrone", "westside_young_dry", "klamath_oak_woodland",
                 "klamath_mixed_evergreen", "klamath_young", "ca_oak_savanna", "ca_annual_grassland", "ca_valley_oak_savanna",
                 "ca_live_oak_woodland"], "game:soil-medium-sparse", "game:soil-medium-none")
habitat("chaparral", "Chaparral, coastal sage scrub and closed-cone forest", 34.2, -118.1, 17, 0.25, 0.3, 400, "none",
        ["chaparral", "coastal_scrub", "ca_closed_cone"], "game:soil-low-none", "game:soil-low-none",
        [{"block": "game:soil-low-verysparse", "share": 0.3}, {"block": "game:gravel-granite", "share": 0.1}])
habitat("redwood", "Redwood and coast forest", 41.3, -124.0, 12, 0.9, 0.9, 100, "none",
        ["coastal_redwood"], "game:forestfloor-7", "game:soil-high-none")
habitat("sierra", "Sierra Nevada mixed conifer and giant sequoia grove", 36.57, -118.75, 7, 0.5, 0.7, 2000, "none",
        ["ca_sierra_mixed_conifer", "ca_giant_sequoia_grove", "red_fir_forest", "ca_jeffrey_pine"],
        "game:forestfloor-4", "game:soil-medium-none")
habitat("eastpine", "Eastside pine and dry mixed conifer forest (ponderosa, lodgepole, larch)", 44.1, -121.3, 8, 0.3, 0.6, 1000, "none",
        ["east_ponderosa", "east_dry_mixed_conifer", "east_moist_mixed_conifer", "lodgepole_forest", "klamath_mixed_conifer",
         "klamath_open_pine", "ne_cedar_hemlock", "aspen_stand", "east_cascade_mesic_mixed"], "game:soil-low-none", "game:soil-low-none",
        [{"block": "game:soil-low-verysparse", "share": 0.25}, {"block": "realworldassets:pumice", "share": 0.12}])
habitat("steppe", "Juniper and sagebrush steppe", 43.6, -120.5, 9, 0.15, 0.1, 1400, "none",
        ["juniper_woodland", "sagebrush_steppe", "cheatgrass_steppe", "bunchgrass_steppe", "scabland_steppe", "mountain_shrub",
         "deciduous_foothill_shrub", "ca_pinyon_juniper", "eastside_riparian", "palouse_steppe", "eastside_riparian_wa"], "game:soil-low-none", "game:soil-low-none",
        [{"block": "game:soil-low-verysparse", "share": 0.3}, {"block": "game:gravel-granite", "share": 0.08}])
habitat("desert", "Mojave and Colorado desert (Joshua tree, cholla garden)", 34.0, -116.0, 22, 0.06, 0.05, 900, "none",
        ["desert_scrub", "desert_upland_scrub", "desert_sparse", "ca_joshua_tree_woodland", "ca_cholla_garden"],
        "game:sand-granite", "game:gravel-granite", [{"block": "game:gravel-granite", "share": 0.2}])
habitat("oasis", "Palm oasis and desert riparian bosque", 33.82, -116.39, 23, 0.05, 0.2, 100, "fresh",
        ["ca_fan_palm_oasis", "ca_desert_riparian_bosque"], "game:sand-granite", "game:soil-low-none", (), ("pond", 6))
habitat("playa", "Playa and salt flats (Badwater)", 36.23, -116.77, 26, 0.02, 0.0, -80, "none",
        ["playa", "ca_salt_desert_scrub", "salt_desert_scrub"], "realworldassets:playa", "realworldassets:playa",
        [{"block": "realworldassets:saltcrust", "share": 0.4}])
habitat("subalpine", "Subalpine parkland and alpine meadow", 45.37, -121.7, 1, 0.6, 0.35, 1900, "none",
        ["subalpine_parkland", "alpine_meadow", "mountain_hemlock_fir", "subalpine_spruce_fir", "alpine_heath_meadow",
         "east_subalpine_parkland", "limber_bristlecone_woodland", "sierra_subalpine"], "game:soil-low-sparse", "game:gravel-granite")
habitat("wetland", "Wetland, marsh and riparian forest (camas, wapato, cattail, beaver, waterfowl)", 44.8, -123.05, 11, 0.6, 0.3, 60,
        "fresh", ["wet_meadow", "westside_bottomland", "westside_montane_riparian", "ca_valley_riparian"],
        "game:soil-high-none", "game:soil-high-none", [{"block": "game:muddygravel", "share": 0.3}], ("pond", 8))
habitat("disturbed", "Feral and disturbed ground (invasives that persist: broom, ivy, eucalyptus, pampas grass)", 37.77, -122.4, 14, 0.4, 0.2, 50,
        "none", ["disturbed_thicket", "ca_ruderal_forest", "ca_feral_urban", "puget_lowland_invaded"], "game:soil-medium-normal", "game:soil-medium-none")

# short names for the signs (a front sign shows 4 lines of 14 characters; make_zoo fails on a name that does not fit)
SIGN_NAMES = {"coast": "Dunes and estuary", "rainforest": "Temperate rainforest", "westconifer": "Douglas-fir and hemlock forest",
              "oakwood": "Oak savanna", "chaparral": "Chaparral", "redwood": "Redwood forest", "sierra": "Sierra mixed conifer",
              "eastpine": "Eastside pine forest", "steppe": "Sagebrush steppe", "desert": "Mojave desert", "oasis": "Palm oasis",
              "playa": "Playa and salt flats", "subalpine": "Subalpine parkland", "wetland": "Wetland and marsh",
              "disturbed": "Feral ground"}

# vanilla animals that really live in each habitat (decision 10: mixed in, their signs carry "Vintage Story"); a male and a
# female each, in their own enclosure
def _pair(code): return [f"game:{code}-adult-male", f"game:{code}-adult-female"]
VANILLA_ANIMALS = {"rainforest": _pair("bear-black"), "redwood": _pair("deer-elk"), "westconifer": _pair("raccoon-common"),
                   "oakwood": _pair("deer-whitetail") + _pair("fox-red"), "chaparral": _pair("hare-jackblack"),
                   "eastpine": _pair("deer-elk") + _pair("wolf-eurasian"), "steppe": _pair("sheep-bighorn"),
                   "playa": _pair("hare-jackblack"), "sierra": _pair("bear-black"), "subalpine": _pair("goat-mountain")}

# animals of optional animal mods (docs/GAMEPLAY.md "Animal mods"; realworldassets/src/ModFauna.cs): the zoo stands them in
# their habitat only when the mod is installed (ZooCatalogue.Load). Fauna of the Stone Age: Caninae's coyote replaced ours
# (2026-12-14); Felinae with our bobcat patch (lynxrufus); the Critters Pack's grey squirrel as the western gray squirrel.
# No source line on their signs (only vanilla's carry one).
def _family(dom, prefix, suffix): return [f"{dom}:{prefix}-{age}-{sex}-{suffix}" for age in ("adult", "baby") for sex in ("female", "male")]
MOD_ANIMALS = {"oakwood": _family("caninae", "caninae-canina", "canis-latrans")
                          + ["thecritterpack:squirrel-male-black", "thecritterpack:squirrel-female-black"],
               "chaparral": _family("felinae", "felinae", "lynxrufus")}

# the zones (docs/zoo/DESIGN.md section 1), in loop order: the forecourt first, then the main loop clockwise from the plaza
# (west leg south, south leg east, east leg north), the core (inside the loop) last. trail: the side trails' surface.
# border: the bank between the zone and its neighbours, on the zone's side (DESIGN.md section 17): height, steep (rock), top, core
# (more than one: layers), rock (blocks that stand on it), young trees and low plants that grow on it, cover (the share of cells planted)
_A = "realworldassets:"
BORDERS = {
    "nwforests": {"height": 4, "top": "game:forestfloor-6", "core": ["game:soil-medium-none"], "rock": "game:cobblestone-basalt", "cover": 0.72, "treeGap": 5,
                  "trees": ["redcedar", "westernhemlock", "douglasfir", "vinemaple"],
                  "plants": [_A + "fern-swordfern", _A + "fruitingbush-wild-salal", _A + "shrub-rhododendron", _A + "fern-swordfern", _A + "fruitingbush-wild-evergreenhuckleberry", _A + "shrub-snowberry", "game:fern-deerfern"]},
    "coast": {"height": 4, "top": "game:sand-sandstone", "core": ["game:sand-sandstone"], "cover": 0.5, "treeGap": 7,
              "trees": ["shorepine", "shorepine", "sitkaspruce"],
              "plants": ["game:tallgrass-tall-free", _A + "shrub-coyotebrush", _A + "fruitingbush-wild-salal", "game:tallgrass-medium-free", _A + "fruitingbush-wild-evergreenhuckleberry"]},
    "california": {"height": 4, "top": "game:soil-low-sparse", "core": ["game:soil-low-none"], "rock": "game:rock-sandstone", "cover": 0.65, "treeGap": 7,
                   "trees": ["liveoak", "madrone", "blueoak"],
                   "plants": [_A + "shrub-manzanita", _A + "shrub-ceanothus", _A + "shrub-coyotebrush", _A + "shrub-chamise", _A + "fruitingbush-wild-toyon", _A + "shrub-casagebrush"]},
    "deserts": {"height": 5, "steep": True, "top": "game:rock-sandstone", "core": ["game:rock-sandstone", "game:rock-sandstone", "game:rock-claystone", "game:rock-sandstone", "game:rock-conglomerate"], "cover": 0.16, "treeGap": 12,
                "trees": ["joshuatree", "pinyon"],
                "plants": [_A + "shrub-creosote", _A + "shrub-brittlebush", _A + "shrub-blackbrush", _A + "shrub-bursage"]},
    "greatbasin": {"height": 4, "top": "game:soil-low-verysparse", "core": ["game:soil-low-none"], "rock": "game:rock-basalt", "cover": 0.6, "treeGap": 7,
                   "trees": ["westernjuniper"],
                   "plants": [_A + "shrub-sagebrush", _A + "shrub-sagebrush", _A + "shrub-rabbitbrush", _A + "shrub-bitterbrush", "game:tallgrass-medium-free"]},
    "sierra": {"height": 5, "steep": True, "top": "game:rock-granite", "core": ["game:rock-granite"], "rock": "game:rock-granite", "cover": 0.3, "treeGap": 6,
               "trees": ["jeffreypine", "whitefir", "lodgepolepine"],
               "plants": [_A + "shrub-manzanita", _A + "shrub-ceanothus", _A + "fern-brackenfern", _A + "fruitingbush-wild-mountainhuckleberry"]},
}
ZONES = [
    {"code": "reclaimed", "name": "Reclaimed Lands", "kind": "forecourt", "habitats": ["disturbed"], "trail": "game:stonepath-free"},
    {"code": "nwforests", "name": "Northwest Forests", "kind": "loop", "habitats": ["rainforest", "westconifer", "wetland"], "trail": "game:stonepath-free"},
    {"code": "coast", "name": "Pacific Coast", "kind": "loop", "habitats": ["coast"], "trail": "realworld:roadsurface-gravel"},
    {"code": "california", "name": "California", "kind": "loop", "habitats": ["oakwood", "chaparral", "redwood"], "trail": "realworld:roadsurface-gravel"},
    {"code": "deserts", "name": "Deserts", "kind": "loop", "habitats": ["desert", "oasis"], "trail": "realworld:roadsurface-gravel"},
    {"code": "greatbasin", "name": "Great Basin & Eastside", "kind": "loop", "habitats": ["playa", "steppe", "eastpine"], "trail": "realworld:roadsurface-gravel"},
    {"code": "sierra", "name": "Sierra & High Country", "kind": "core", "habitats": ["sierra", "subalpine"], "trail": "game:stonepath-free"},
]
# birds placed by hand: a plot's reference point stands for a wider region than its climate says (the oak savanna's point is
# in the Willamette Valley, its plot shows the California foothills too, the California-endemic magpie's home)
BIRD_HABITAT = {"yellowbilledmagpie": "oakwood", "whitetailedptarmigan": "subalpine"}  # the ptarmigan lives above the tree line, higher than any plot
for _z in ZONES:
    if _z["code"] in BORDERS:
        _z["border"] = BORDERS[_z["code"]]
FORECOURT_HABS = {hc for z in ZONES if z["kind"] == "forecourt" for hc in z["habitats"]}


def wrap(text, width=14):
    """The builder's line wrap (ZooBuilder.Wrap): greedy, words never split."""
    lines, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = ""
        cur = (cur + " " + w) if cur else w
    if cur:
        lines.append(cur)
    return lines


def sign_fits(text, lines=4, width=14):
    ls = wrap(text, width)
    return len(ls) <= lines and all(len(x) <= width for x in ls)


# the single-block yards (no living content): kind "yard"
YARDS = {
    "geology": ("Rock, sand, gravel, soil and volcanic ground (slab yard)", "game:rock-granite", "game:rock-granite"),
    "roads": ("Roads, rails and paths", "game:soil-medium-none", "game:soil-medium-none"),
    "woodyard": ("Woodyard: every species' wood products", "game:soil-medium-none", "game:soil-medium-none"),
}

# animals' habitats (the data: Wildlife.cs rows -- horse steppe edge 4..14 C rain 0.10..0.45; burro hot dry 12..28 C rain<=0.25 to -150 m;
# marmot and pika above 1300/1500 m; entity files: cougar forest or shrubs 0.3+ at -2..24 C; pinnipeds beaches)
ANIMAL_HABITAT = {"cougar": "westconifer", "horse": "steppe", "burro": "desert", "marmot": "subalpine",
                  "pika": "subalpine", "pinniped": "coast",
                  # the fauna push (docs/reviews/graphics/*-r1.md, "Zoo zones", 2026-12-14); a key is a family or a code prefix
                  # (the longest match wins): the subspecies of one family can live in different habitats. The forecourt's
                  # disturbed ground has no enclosures, so the opossum takes its alternative, the wetland.
                  "cottontail-brush": "chaparral", "cottontail-desert": "desert", "cottontail-mountain": "steppe",
                  "snowshoehare": "sierra",
                  "fisher": "westconifer", "marten": "subalpine", "wolverine": "subalpine",
                  "groundsquirrel": "oakwood", "beaver": "wetland", "mountainbeaver": "rainforest",
                  "skunk-striped": "oakwood", "skunk-spotted": "chaparral", "opossum": "wetland",
                  "rattlesnake-northernpacific": "oakwood", "rattlesnake-southernpacific": "chaparral",
                  "rattlesnake-greatbasin": "steppe", "rattlesnake-mojave": "desert", "rattlesnake-sidewinder": "desert",
                  "fencelizard": "oakwood", "hornedlizard-coast": "chaparral", "hornedlizard-desert": "desert",
                  "deserttortoise": "desert", "pondturtle": "wetland", "pronghorn": "steppe",
                  "riverotter": "wetland", "seaotter": "coast",
                  # fauna round 2 (2026-12-21)
                  "badger": "steppe", "ringtail": "chaparral", "douglassquirrel": "westconifer",
                  "desertiguana": "desert", "chuckwalla": "desert", "alligatorlizard": "oakwood",
                  "flyingsquirrel": "westconifer", "porcupine": "westconifer", "kangaroorat": "desert", "rosyboa": "desert",
                  "gophersnake": "chaparral", "gartersnake": "wetland", "kingsnake-california": "chaparral", "kingsnake-mountain": "westconifer"}
# too big for any enclosure (whales-r1.md: 13-15 m of deep salt water); excluded with that reason
ANIMAL_TOO_BIG = ("graywhale", "humpback", "orca", "dallsporpoise", "bottlenosedolphin")


def animal_habitat(path, fam):
    """The habitat of one of our animals: the longest ANIMAL_HABITAT key that is its family or a prefix of its code."""
    keys = [k for k in ANIMAL_HABITAT if k == fam or path == k or path.startswith(k + "-")]
    return ANIMAL_HABITAT[max(keys, key=len)] if keys else None
ANIMAL_SKIP = ("tamedhorse", "semitamedhorse", "tamedburro", "semitamedburro")  # excluded: the tamed states of horse and burro

# big trees: a sapling, young and mature only (the plot would be a forest otherwise)
BIG = {"redwood", "giantsequoia", "sitkaspruce", "douglasfir", "grandfir", "westernhemlock", "redcedar", "alaskacedar", "noblefir",
       "sugarpine", "whitefir", "redfir", "ponderosapine", "jeffreypine", "pacificsilverfir", "engelmannspruce", "portorfordcedar",
       "incensecedar", "westernlarch", "cottonwood", "eucalyptus", "bigleafmaple", "sycamore"}
MAX_TREE_SPECIES = 5  # per plot by weight; the rest are placed once, where they weigh most
MAX_PLANTS = 14       # understory plants per plot by weight; the rest are placed once, where they weigh most

# plants that need a plot's water next to them
NEARWATER = {"tule", "sedge", "rush", "knotweed", "reedcanarygrass", "arundo", "wildgrape", "wapato"}
# blocks no patch places: placed by hand where they belong (wildlife-habitat knowledge of the data above)
HAND_PLANTS = {"realworldassets:flower-wapato": "wetland", "realworldassets:flower-camas": "wetland",
               "realworldassets:flower-skunkcabbage": "rainforest"}

# ------------------------------------------------------------------------------------------------ the data


def concrete_blocks():
    """{domain:code: (blocktype file, domain, family code)} of every block of both mods."""
    out = {}
    for kind, dom, f, o, vs in I.our_assets():
        if kind != "block":
            continue
        for c, _ in (vs or [(o["code"], {})]):
            out[f"{dom}:{c}"] = (f, dom, o["code"])
    return out


def concrete_entities():
    out = {}
    for kind, dom, f, o, vs in I.our_assets():
        if kind != "entity":
            continue
        for c, _ in (vs or [(o["code"], {})]):
            out[f"{dom}:{c}"] = (f, dom, o["code"])
    return out


def roster():
    """{species: {sizes: [names], ours: bool}} from both mods' rw-trees (the content's own entry wins)."""
    r = {}
    for dom, A in I.MODS:
        for f in sorted((A / "worldgen" / "rw-trees").glob("*.json")):
            o = load(f)
            sp = o["species"]
            ours = dom == CONTENT_DOM
            if sp in r and r[sp]["ours"] and not ours:
                continue
            r[sp] = {"sizes": list(o["sizes"]), "ours": ours}
    # ours = the species has blocks of ours
    for sp in r:
        r[sp]["ours"] = (CONTENT / "blocktypes" / "tree" / sp).is_dir()
    return r


def patches():
    """{plant id: [block codes]} from every block and surface patch of both mods."""
    out = defaultdict(list)
    for dom, A in I.MODS:
        for sub in ("rw-blockpatches", "rw-surfacepatches"):
            d = A / "worldgen" / sub
            if not d.exists():
                continue
            for f in sorted(d.glob("*.json")):
                for p in load(f):
                    key = p.get("plant")
                    if key is None:  # a surface patch without a plant id: keyed by its first code
                        key = "~" + p["blockCodes"][0]
                    for c in p["blockCodes"]:
                        if c not in out[key]:
                            out[key].append(c)
    return out


# ------------------------------------------------------------------------------------------------ vanilla plants

MAX_VANILLA = 16      # vanilla plants added per plot (the best climate fits); one that fits only elsewhere is still placed once
UNDERSTORY_CS = REPO / "src" / "Worldgen" / "UnderstoryPass.cs"
# the first block codes of the plants (the other patch files place stones, shells, coral, sticks, lore content, termite mounds,
# glowworms and bees; the zoo shows plants only)
PLANT_PREFIX = ("flower-", "tallgrass-", "tallplant-", "tallfern", "fern-", "fruitingbush-", "mushroom-", "crop-", "waterlily",
                "aquatic-", "aquaticplant-", "seaweed-", "barrelcactus", "saguarocactus", "silvertorchcactus")
# a range-boxed vanilla patch (VanillaOnlyIn in the C#) is shown only in the plot named here: the zoo design puts the saguaro in the
# desert plot, whose reference point is outside the saguaro's real box (the Colorado River), so the box cannot be tested
VANILLA_ONLY_PLOT = {"saguarocactus": "desert"}
# the world-height model for minY/maxY: vanilla's BlockPatch measures height from the sea (0) to the top of the world (1), below
# the sea negative (its default MinY is -0.3; edelweiss 0.65..1, mugwort up to 0.1). A Real World world is 1:1 and sized for
# Oregon's 4,500 m (RealWorldSystem: sea level 110, top = sea + elevMax + 128 rounded up to whole chunks = 4768), so a plot at
# elev m stands at elev / (4768 - 110)
SEA_BLOCKS, WORLD_BLOCKS = 110, 4768
NEAR = dict(temp=2.0, rain=0.05, forest=0.1)   # how far outside a patch's limits a plot may be and still take the plant if no plot fits


def vanilla_dropped():
    """(prefixes dropped, prefixes of range-boxed patches) parsed from UnderstoryPass.cs, so the zoo follows the arrays the worldgen uses."""
    src = UNDERSTORY_CS.read_text(encoding="utf-8")
    drop = []
    for name in ("ReplacedVanilla", "AbsentVanilla"):
        m = re.search(name + r"\s*=\s*\{(.*?)\};", src, re.S)
        if not m:
            raise SystemExit(f"{UNDERSTORY_CS}: array {name} not found")
        drop += re.findall(r'"([^"]+)"', m.group(1))
    m = re.search(r"VanillaOnlyIn\s*=\s*\{(.*?)\};", src, re.S)
    only = re.findall(r'\(\s*"([^"]+)"', m.group(1)) if m else []
    return drop, only


def vanilla_patches():
    """Every patch of vanilla's block patch files (the file stem under "_file")."""
    out = []
    for d in I.GAME_DIRS:
        folder = d / "worldgen" / "blockpatches"
        for f in sorted(folder.glob("*.json")) if folder.exists() else []:
            for p in load(f):
                if p.get("blockCodes"):
                    out.append(dict(p, _file=f.stem))
    return out


def resolve_vanilla(code, unresolved):
    """The concrete vanilla block paths of a patch code (wildcards and {placeholders} resolved against vanilla's blocktypes)."""
    path = code.split(":")[-1]
    # (every variant code of every vanilla blocktype: I.block_exists looks under the first word of the code only, which misses
    # blocktypes that share it, such as aquatic-seagrass under "aquatic")
    pat = re.sub(r"\{\w+\}", "*", path)
    found = sorted({c for _, vs in I.vanilla_blocks().values() for c, _ in vs if I.wildcard_match(pat, c)})
    if not found:
        unresolved.append(code)
    return found


def patch_fit(p, clim, water):
    """How a plot suits one patch: (overshoot, centrality), or None when the patch needs water the plot lacks. Overshoot is 0 inside
    every limit, else the largest miss as a fraction of the NEAR tolerance (more than 1 = too far); centrality (0..0.5, higher is
    nearer the middle of the limits) ranks the plants that fit."""
    pl = p.get("placement")
    if (pl == "UnderWater" and water != "fresh") or (pl == "UnderSeaWater" and water != "salt") or (pl == "NearWater" and water == "none"):
        return None
    rel_y = max(clim["elev"], 0) / (WORLD_BLOCKS - SEA_BLOCKS)
    # (limit name, plot value, BlockPatch's default min, default max, tolerance for a near miss)
    dims = [("Temp", clim["temp"], -30, 40, NEAR["temp"]), ("Rain", clim["rain"], 0, 1, NEAR["rain"]),
            ("Forest", clim["forest"], 0, 1, NEAR["forest"]), ("Y", rel_y, 0, 1, 0.0)]
    over, cent = 0.0, []
    for k, v, dlo, dhi, tol in dims:
        lo, hi = p.get("min" + k, dlo), p.get("max" + k, dhi)
        miss = max(lo - v, v - hi, 0)
        if miss > 0:
            over = max(over, miss / tol if tol else 9.0)
        elif p.get("min" + k) is not None or p.get("max" + k) is not None:
            cent.append(min(v - lo, hi - v) / max(hi - lo, 1e-9))
    return over, (sum(cent) / len(cent) if cent else 0.5)


def vanilla_candidates():
    """({block: {"fits": {plot: score}, "near": {plot: overshoot}, "p": patch}}, unresolved codes, dropped codes) for every vanilla
    plant block. A plant with several patches takes its best patch per plot."""
    drop, only = vanilla_dropped()
    unresolved, dropped, cand = [], set(), {}
    for p in vanilla_patches():
        first = p["blockCodes"][0].split(":")[-1]
        if not first.startswith(PLANT_PREFIX):
            continue
        if p.get("placement") in ("OnTrees", "Underground"):
            continue  # (shelf fungi grow on trunks, which the plant beds do not have)
        if any(first.startswith(x) for x in drop):
            dropped.update(p["blockCodes"])
            continue
        codes = []
        for c in p["blockCodes"]:
            codes += resolve_vanilla(c, unresolved)
        if p["_file"] == "crop":
            codes = codes[-1:]  # one block for a crop: its last (ripest) growth stage in the patch's list
        boxed = any(first.startswith(x) for x in only)
        for b in dict.fromkeys(codes):
            e = cand.setdefault("game:" + b, {"fits": {}, "near": {}, "p": p})
            for hc, h in H.items():
                if boxed and VANILLA_ONLY_PLOT.get(first.split("-")[0]) != hc:
                    continue
                r = patch_fit(p, h["clim"], h["water"])
                if r is None:
                    continue
                over, cent = r
                if over == 0:
                    e["fits"][hc] = max(e["fits"].get(hc, -1), cent)
                elif over <= 1:
                    e["near"][hc] = min(e["near"].get(hc, 9), over)
    return cand, unresolved, sorted(dropped)


def add_vanilla_plants(hab):
    """Add vanilla's plants to each plot's plant list (after ours) and print what went where; returns the set of vanilla blocks added."""
    cand, unresolved, dropped = vanilla_candidates()
    chosen = defaultdict(dict)            # plot -> {block: score}
    for b, e in cand.items():
        for hc, sc in e["fits"].items():
            chosen[hc][b] = sc - 0.01 * len(e["fits"])   # (a plant that fits fewer plots is preferred, to spread the mushrooms around)
    for hc in list(chosen):               # the cap: the best fits stay
        chosen[hc] = dict(sorted(chosen[hc].items(), key=lambda kv: (-kv[1], kv[0]))[:MAX_VANILLA])
    nowhere, extra = [], []
    for b, e in sorted(cand.items()):
        if any(b in c for c in chosen.values()):
            continue
        if e["fits"]:                      # fits somewhere but was cut everywhere: its best plot, over the cap
            hc = max(e["fits"], key=lambda k: e["fits"][k])
            sc = e["fits"][hc]
        elif e["near"]:                    # within a little of one plot's limits: the closest plot
            hc = min(e["near"], key=lambda k: e["near"][k])
            sc = 0.0
        else:
            nowhere.append(b)
            continue
        extra.append((b, hc))
        chosen[hc][b] = sc
    slots, plants = 0, set()
    for hc, h in hab.items():
        have = {e["block"] for e in h.get("plants", [])}
        for b, sc in sorted(chosen.get(hc, {}).items(), key=lambda kv: (-kv[1], kv[0])):
            if b in have:
                continue
            ent = {"block": b, "count": 2}
            pl = cand[b]["p"].get("placement")
            if pl in ("NearWater", "UnderWater", "UnderSeaWater") or "lily" in b or "tallplant" in b:
                ent["nearWater"] = True
            if b.startswith("game:crop-"):
                ent["onBlock"] = "game:soil-medium-none"   # a wild crop wants soil, whatever the plot's ground is
            h["plants"].append(ent)
            slots += 1
            plants.add(b)
    print(f"vanilla plants: {len(plants)} distinct, in {slots} habitat slots (cap {MAX_VANILLA} per plot; "
          f"placed once beyond the cap or by the near-miss rule: {', '.join(f'{b[5:]} -> {hc}' for b, hc in extra) or 'none'})")
    for hc in sorted(chosen):
        print(f"  {hc}: " + ", ".join(b[5:] for b in sorted(chosen[hc])))
    print("vanilla plants that grow in no zoo habitat: " + (", ".join(b[5:] for b in nowhere) or "none"))
    print("vanilla plants dropped by UnderstoryPass: " + ", ".join(sorted({c.split(':')[-1] for c in dropped})))
    if unresolved:
        print("vanilla codes that did not resolve to a block: " + ", ".join(sorted(set(unresolved))))
    return plants


# ------------------------------------------------------------------------------------------------ plants and trees per habitat


def expand_plant_block(code, blocks):
    """The concrete blocks one patch code stands for: every growth stage of a grass, the harvested look of a tall plant."""
    dom, _, path = code.partition(":")
    if dom == "game":
        return [code]
    m = re.match(r"(grass-[a-z]+)-(\w+)$", path)
    if m:
        return sorted(c for c in blocks if c.startswith(f"{dom}:{m.group(1)}-"))
    m = re.match(r"(tallplant-[a-z]+-land)-normal-free$", path)
    if m:
        return [code, f"{dom}:{m.group(1)}-harvested-free"]
    return [code]


def habitat_plants(veg, nearest, pat, blocks):
    """{habitat: {plant: weight}} from the classes' understory lists."""
    cls = {c["key"]: c for c in veg["classes"]}
    out = {}
    for hc, h in H.items():
        w = defaultdict(float)
        for k in h["classes"]:
            for p, x in cls[k]["understory"].items():
                w[p] += x
        # only plants with a patch of their own: a plant worldgen grows as its nearest (understoryNearest) is not a plant of ours
        res = {p: x for p, x in w.items() if p in pat}
        out[hc] = dict(res)
    return out


def habitat_trees(veg, ros):
    cls = {c["key"]: c for c in veg["classes"]}
    out = {}
    for hc, h in H.items():
        w = defaultdict(float)
        for k in h["classes"]:
            for sp, x in cls[k]["trees"].items():
                w[sp] += x
        out[hc] = {sp: x for sp, x in w.items() if sp in ros}
    return out


def tree_entry(sp, ros):
    sizes = [s for s in ros[sp]["sizes"] if s != "snag"]
    if ros[sp]["ours"]:
        sizes = ["sapling"] + sizes
    if sp in BIG:
        sizes = [s for s in sizes if s != "old"]
    e = {"species": sp, "sizes": sizes, "count": 1}
    if not ros[sp]["ours"]:
        e["standIn"] = True
    return e


# ------------------------------------------------------------------------------------------------ birds


def bird_fit(h, bird):
    """Distance of a plot's reference climate to a bird's preferred climate; None if the bird does not live there."""
    b = bird["habitat"]
    c = h["clim"]
    lo, hi = b["temp"]
    if not lo - 1 <= c["temp"] <= hi + 1:
        return None
    lo, hi = b["rain"]
    if not lo - 0.03 <= c["rain"] <= hi + 0.03:
        return None
    lo, hi = b["forest"]
    if not lo - 0.1 <= c["forest"] <= hi + 0.1:
        return None
    lo, hi = b["elevation"]
    if not lo <= c["elev"] <= hi + 5:
        return None  # 5 m of slack, as the bounds above have theirs: a beach bird's 8 m reaches the coast plot's 10 m dunes
    if "lat" in b and not b["lat"][0] <= c["lat"] <= b["lat"][1]:
        return None
    water = b.get("water", "none")
    if water == "required" and h["water"] == "none":
        return None
    if water == "required" and b["elevation"][1] <= 60 and h["water"] != "salt":
        return None  # a sea bird
    d = 0.0
    lo, hi = b.get("tempOpt", b["temp"])
    d += abs(c["temp"] - (lo + hi) / 2) / max(hi - lo, 4)
    d += abs(c["rain"] - sum(b["rain"]) / 2) / max(b["rain"][1] - b["rain"][0], 0.2)
    d += abs(c["forest"] - sum(b["forest"]) / 2) / max(b["forest"][1] - b["forest"][0], 0.2)
    if water == "near" and h["water"] == "none":
        d += 1.0
    if water == "required" and b["elevation"][1] > 60 and h["water"] == "salt":
        d += 0.7  # fresh water for herons, ducks and geese
    return d


# ------------------------------------------------------------------------------------------------ the build


def main():
    veg = load(BASE / "config" / "vegetation-classes.json")
    sp_cfg = load(BASE / "config" / "rw-species.json")
    nearest = sp_cfg.get("understoryNearest", {})
    blocks = concrete_blocks()
    ents = concrete_entities()
    ros = roster()
    pat = patches()
    problems = []
    placed = set()  # block and entity codes placed
    hab = {c: {"code": c, "name": h["name"], "kind": "natural", "size": [28, 28], "ref": {"lat": h["lat"], "lon": h["lon"]},
               "clim": dict(h["clim"]), "ground": {"top": h["top"], "under": h["under"], **({"patches": h["patches"]} if h["patches"] else {})},
               "trees": [], "snags": [], "plants": [], "blocks": [], "animals": [], "birds": []} for c, h in H.items()}
    for c, h in H.items():
        if h["water"] != "none":
            hab[c]["water"] = {"kind": h["water"], "shape": h["water_shape"][0], "size": h["water_shape"][1]}

    # ---- trees
    ht = habitat_trees(veg, ros)
    species_placed = {}
    for hc in H:
        ranked = sorted(ht[hc].items(), key=lambda kv: -kv[1])
        for sp, w in ranked[:MAX_TREE_SPECIES]:
            hab[hc]["trees"].append(tree_entry(sp, ros))
            species_placed.setdefault(sp, hc)
    for sp in sorted(ros):
        if sp in species_placed:
            continue
        best = max(H, key=lambda hc: ht[hc].get(sp, 0))
        if ht[best].get(sp, 0) == 0:
            problems.append(f"tree species {sp} is in no habitat's vegetation classes")
            continue
        hab[best]["trees"].append(tree_entry(sp, ros))
        species_placed[sp] = best
    # the steppe reads as open sagebrush ground: only the arid trees (juniper, pinyon) grow to full size, the others (pine, aspen,
    # willow, birch of the riparian strips) stay saplings and young trees
    for t in hab["steppe"]["trees"]:
        if t["species"] not in ("westernjuniper", "pinyon"):
            t["sizes"] = [z for z in t["sizes"] if z in ("sapling", "young")] or t["sizes"][:1]
    # coverage: every species shows every size somewhere; a size the trimming (or the per-plot cut) left in no plot goes to the
    # plot where the species weighs most (else the wetland, the riparian plot), and the gaps are listed
    for sp in sorted(ros):
        want = tree_entry(sp, ros)["sizes"]
        have = {z for hc in H for t in hab[hc]["trees"] if t["species"] == sp for z in t["sizes"]}
        gap = [z for z in want if z not in have]
        if not gap:
            continue
        cands = [hc for hc in H if hc != "steppe" and ht[hc].get(sp, 0) > 0]
        best = max(cands, key=lambda hc: ht[hc][sp]) if cands else "wetland"
        e = tree_entry(sp, ros)
        e["sizes"] = gap
        hab[best]["trees"].append(e)
        print(f"coverage: {sp} sizes {gap} were in no plot; added to {best}")
    for hc in H:
        for t in hab[hc]["trees"]:
            if hc == "steppe" and t["species"] not in ("westernjuniper", "pinyon"):
                continue
            if "snag" in ros[t["species"]]["sizes"]:
                hab[hc]["snags"].append({"species": t["species"], "count": 1})

    # ---- plants
    hp = habitat_plants(veg, nearest, pat, blocks)
    plant_habitat = {}
    for hc in H:
        ranked = sorted(hp[hc].items(), key=lambda kv: -kv[1])
        for plant, w in ranked[:MAX_PLANTS]:
            plant_habitat.setdefault(plant, []).append((hc, w))
    # a plant that made no plot's cut: its best habitat
    for plant in sorted(pat):
        if plant in plant_habitat or plant.startswith("~"):
            continue
        best = max(H, key=lambda hc: hp[hc].get(plant, 0))
        if hp[best].get(plant, 0) > 0:
            plant_habitat[plant] = [(best, hp[best][plant])]
    plant_blocks = {}
    for plant, hws in plant_habitat.items():
        for hc, w in hws:
            n = 6 if w >= 0.1 else 4 if w >= 0.04 else 2
            for code in pat[plant]:
                for b in expand_plant_block(code, blocks):
                    existing = {e["block"] for e in hab[hc]["plants"]}
                    if b in existing:
                        continue
                    if b.split(":")[0] != "game" and b not in blocks:
                        problems.append(f"patch block {b} (plant {plant}) does not exist")
                        continue
                    if b.startswith("game:") and not I.block_exists(b, "game"):
                        problems.append(f"vanilla block {b} (plant {plant}) does not exist")
                        continue
                    e = {"block": b, "count": n}
                    if plant in NEARWATER:
                        e["nearWater"] = True
                    hab[hc]["plants"].append(e)
                    placed.add(b)
    # surface patches keyed by their first code (wapato and camas) and blocks no patch reaches
    for code, hc in HAND_PLANTS.items():
        if not any(e["block"] == code for e in hab[hc]["plants"]):
            e = {"block": code, "count": 4}
            if code.endswith("wapato"):
                e["nearWater"] = True
            hab[hc]["plants"].append(e)
        placed.add(code)
    # plants of the habitat plots only listed once per block per plot; a wetland plant needs the plot's water
    for hc in H:
        if H[hc]["water"] == "none":
            for e in hab[hc]["plants"]:
                e.pop("nearWater", None)

    # vanilla's own plants, after ours (the cap and the climate fit are in add_vanilla_plants)
    vanilla_placed = add_vanilla_plants(hab)

    # ---- blocks that are not plants: ground and rock samples per habitat, then the yards
    ground_blocks = {
        "coast": ["realworld:wetsand-limestone", "realworld:wetsandslab-limestone", "realworld:sandslab-sandstone"],
        "playa": ["realworldassets:playa", "realworldassets:saltcrust"],
        "eastpine": ["realworldassets:pumice"],
        "rainforest": ["realworld:forestfloorslab-7", "realworld:forestfloorslab-6"],
        "westconifer": ["realworld:forestfloorslab-5"],
        "redwood": ["realworld:forestfloorslab-4"],
        "sierra": ["realworld:forestfloorslab-3"],
        "oakwood": ["realworld:soilslab-medium-normal"],
        "wetland": ["realworld:soilslab-high-normal", "realworld:muddygravelslab"],
        "desert": ["realworld:sandslab-granite", "realworld:gravelslab-granite"],
        "subalpine": ["realworld:gravelslab-granite"],
    }
    for hc, lst in ground_blocks.items():
        for b in lst:
            if b not in blocks:
                problems.append(f"{b} (ground block of {hc}) does not exist")
            else:
                hab[hc]["blocks"].append(b)
                placed.add(b)

    # yards
    yard = {k: {"code": k, "name": v[0], "kind": "yard", "size": [28, 28], "ref": {"lat": 44.05, "lon": -121.3},
                "ground": {"top": v[1], "under": v[2]}, "blocks": []} for k, v in YARDS.items()}
    for code in sorted(blocks):
        f, dom, fam = blocks[code]
        path = code.split(":")[1]
        # the pack's own copies of Real World's blocks (blocktypes/zoo, for ordinary worlds) are the same blocks: the catalogue
        # names the Real World code and the zoo translates it where Real World is not installed
        if dom == CONTENT_DOM and f"realworld:{path}" in blocks:
            placed.add(code)
            continue
        if fam in ("rockslab", "gravelslab", "sandslab", "soilslab", "forestfloorslab", "muddygravelslab", "packeddirtslab",
                   "drypackeddirtslab", "wetsandslab", "wetsand", "cinder", "pumice"):
            yard["geology"]["blocks"].append(code)
        elif fam in ("roadsurface", "roadslab", "rail", "stonepathfullslab"):
            yard["roads"]["blocks"].append(code)
    # (slabs and ground blocks already in a habitat plot stay in the yard too: the yard is the full sample)
    for k in ("geology", "roads"):
        placed.update(yard[k]["blocks"])

    # wood products
    species_dirs = sorted(p.name for p in (CONTENT / "blocktypes" / "tree").iterdir() if p.is_dir())
    WOOD = {"planks": "ud", "plankslab": "north-free", "plankstairs": "up-north-free", "woodenfence": "ns-free",
            "woodenfencegate": "n-closed-left-free", "debarkedlog": "ud", "log": "placed-ud", "leaves": "placed",
            "leavesbranchy": "placed", "supportbeam": None, "logresin": "*", "wildbeehive": None, "logsection": "*"}
    for sp in species_dirs:
        for code in sorted(blocks):
            f, dom, fam = blocks[code]
            if dom != CONTENT_DOM or f.parent.name != sp or f.parent.parent.name != "tree":
                continue
            if fam not in WOOD:
                continue
            rest = code.split(":")[1][len(fam):].replace(f"-{sp}", "", 1).lstrip("-") if f"-{sp}" in code else None
            want = WOOD[fam]
            if want is None or want == "*" or rest == want:
                yard["woodyard"]["blocks"].append(code)
                placed.add(code)

    # trees cover their grown blocks: the grown log and leaves and the sapling are what the tree is
    for sp in species_placed:
        if not ros[sp]["ours"]:
            continue
        for code, (f, dom, fam) in blocks.items():
            if dom != CONTENT_DOM or f.parent.name != sp or f.parent.parent.name != "tree":
                continue
            rest = code.split(":")[1]
            # a block of the species folder that is no wood product (e.g. the Joshua tree's bark and skirt) is part of the grown tree
            other = fam not in WOOD and fam not in ("sapling", "woodenfencesnow")
            if (fam == "log" and "-grown-" in rest) or (fam in ("leaves", "leavesbranchy") and "-grown" in rest) or \
               (fam == "sapling" and rest.endswith("-free")) or other:
                placed.add(code)

    # ---- animals
    fauna = defaultdict(list)
    for code in sorted(ents):
        f, dom, fam = ents[code]
        if "/bird/" in f.as_posix() or fam in ANIMAL_SKIP or fam in ANIMAL_TOO_BIG:
            continue
        hc = animal_habitat(code.split(":")[1], fam)
        if hc is None:
            problems.append(f"animal {code}: no habitat for {fam}")
            continue
        fauna[hc].append(code)
        placed.add(code)
    for hc, lst in fauna.items():
        for code in lst:
            hab[hc]["animals"].append({"entity": code, "count": 1})

    # ---- birds
    placed_birds = {}
    bird_hab = defaultdict(list)
    cfgs = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(BIRD_CONF.glob("*.json"))}
    options = {}
    for stem, cfg in cfgs.items():
        fits = sorted((d, hc) for d, hc in ((bird_fit(h, cfg), hc) for hc, h in H.items()) if d is not None)
        if not fits and stem not in BIRD_HABITAT:
            problems.append(f"bird {stem}: fits no habitat (check its habitat block)")
            continue
        # the forecourt's habitats have no aviary in the site build (it lies outside the wall): a bird goes there only when
        # it fits nowhere else
        inside = [t for t in fits if t[1] not in FORECOURT_HABS]
        options[stem] = inside or fits
        if stem in BIRD_HABITAT:
            options[stem] = [(0.0, BIRD_HABITAT[stem])]
    load_ = defaultdict(int)  # birds per plot: an aviary holds about six species; the fewest-option birds choose first
    for stem in sorted(options, key=lambda s: (len(options[s]), s)):
        # the best fit, unless a plot with a fit within 0.6 of it holds fewer species by two or more
        best = min(options[stem], key=lambda t: t[0] + 0.35 * load_[t[1]])
        hc = best[1]
        load_[hc] += 1
        placed_birds[stem] = hc
        codes = sorted(c for c, (fp, dm, fam) in ents.items() if fp.stem == stem and "/bird/" in fp.as_posix())
        single = len(codes) == 1
        for c in codes:
            hab[hc]["birds"].append({"entity": c, "count": 2 if single else 1})
            placed.add(c)
        bird_hab[hc].append(stem)

    # ---- sizes: trees spaced 12 blocks (18 with a big species), a plot at least 28 square
    for hc, h in hab.items():
        n = sum(len(t["sizes"]) * t["count"] for t in h["trees"]) + len(h["snags"])
        if n:
            sp_ = 16 if any(t["species"] in BIG for t in h["trees"]) else 10
            side = -(-int(n ** 0.5 + 0.999) * sp_) + 8
            side = max(28, side if True else 28)
            h["size"] = [side, side]
        w = h.get("water")
        if w:
            h["size"] = [h["size"][0], h["size"][1] + (w["size"] + 4 if w["shape"] == "strip" else 0)]
    for k, y in yard.items():
        n = len(y["blocks"])
        cols = 24
        y["size"] = [cols * 2 + 4, -(-n // cols) * 3 + 6]  # rows of single blocks two apart in x, three apart in z (sign row)

    # ---- the grid and the output
    habitats = [hab[c] for c in H] + [yard[k] for k in YARDS]
    for h in habitats:
        for key in ("trees", "snags", "plants", "animals", "birds"):
            if key in h and not h[key]:
                del h[key]
        if not h.get("blocks") and "blocks" in h:
            del h["blocks"]

    # ---- exclusions: everything not placed
    excluded = {}  # pattern -> reason

    def reason(code, f, dom, fam):
        path = code.split(":")[1]
        if fam in ("riverwater", "rapidriverwater"):
            return "liquid levels and flow directions: placed by the river pass, a flowing block cannot be set standing"
        if "/entities/" in f.as_posix():
            if fam in ANIMAL_SKIP:
                return "tamed state of the wild horse or burro (same model, set by taming)"
            if fam in ANIMAL_TOO_BIG:
                return "a whale: needs 13-15 m of deep salt water, no enclosure holds it (docs/reviews/graphics/whales-r1.md)"
            return None
        if path.startswith(("zoolabel-", "zoopanel-", "zoopaint-")):
            return "the zoo's own signs and carvings: placed by the build"
        if path.endswith("-snow") or "-snow-" in path or fam == "woodenfencesnow":
            return "snow-covered state of the -free block (set by the game when snow falls on it)"
        if f.parent.parent.name == "tree":
            if fam in ("planks", "log", "debarkedlog") and re.search(r"-(ns|we)$", path):
                return "orientation variant of the vertical block"
            if fam in ("plankslab", "plankstairs", "woodenfence", "woodenfencegate"):
                return "orientation or connection variant of the sample (same texture)"
            if fam in ("leaves", "leavesbranchy"):
                return "leaf density or decay state (grown1..7) of the leaves the tree shows"
            if fam == "log":
                return "orientation variant of the log"
        if fam == "tallplant" and path.endswith("-free"):
            return None
        return None

    pending = defaultdict(list)
    for code in sorted(set(blocks) | set(ents)):
        if code in placed:
            continue
        meta = blocks.get(code) or ents[code]
        f, dom, fam = meta
        r = reason(code, f, dom, fam)
        if r is None:
            problems.append(f"neither placed nor excluded: {code}")
            continue
        sp = f.parent.name if f.parent.parent.name == "tree" else None
        pattern = code
        if sp:
            pattern = re.sub(rf"-{sp}(?=-|$)", "-*", code, count=1)
        else:
            pattern = re.sub(r"-\d+$", "-*", re.sub(r"-(n|ne|e|se|s|sw|w|nw)-\d+$", "-*", code)) if fam in ("riverwater", "rapidriverwater") else code
        pending[(pattern, r)].append(code)
    for (pattern, r), codes in sorted(pending.items()):
        excluded[pattern] = (r, len(codes))
    # tree species without assets of ours that are not placed would be listed here; they are all placed above

    out_ex = [{"code": p, "why": r} for p, (r, n) in sorted(excluded.items())]
    # an excluded pattern that also matches a placed code is a bug
    for p, (r, n) in excluded.items():
        for c in placed:
            if fnmatch.fnmatchcase(c, p):
                problems.append(f"excluded pattern {p} also matches placed {c}")
                break

    # ---- zones and sign names; every sign text must fit its sign (a list of every one that does not)
    zone_of = {hc: z["code"] for z in ZONES for hc in z["habitats"]}
    for hc in H:
        if hc not in zone_of:
            problems.append(f"habitat {hc} is in no zone (ZONES)")
    for h in habitats:
        if h["code"] in zone_of:
            h["zone"] = zone_of[h["code"]]
        h["signName"] = SIGN_NAMES.get(h["code"], h["name"])
        if h["code"] in VANILLA_ANIMALS:
            h["vanillaContext"] = VANILLA_ANIMALS[h["code"]]
        if h["code"] in MOD_ANIMALS:
            h["modAnimals"] = [{"entity": e, "count": 1} for e in MOD_ANIMALS[h["code"]]]
        if h.get("kind") != "yard" and not sign_fits(h["signName"]):
            problems.append(f"sign text does not fit 4 x 14: habitat {h['code']} \"{h['signName']}\"")
    for z in ZONES:
        if not sign_fits(z["name"]):
            problems.append(f"sign text does not fit 4 x 14: zone {z['code']} \"{z['name']}\"")
    doc = {"version": 2, "gap": 5, "columns": 4, "zones": ZONES, "habitats": habitats, "excluded": out_ex}
    # ---- the coverage table
    all_trees = len(ros)
    rows = []
    for h in habitats:
        rows.append((h["code"], sum(len(t["sizes"]) for t in h.get("trees", [])), len(h.get("plants", [])), len(h.get("blocks", [])),
                     len(h.get("animals", [])), len(h.get("birds", []))))
    print(f"{'habitat':12} {'trees':>6} {'plants':>7} {'blocks':>7} {'animals':>8} {'birds':>6}")
    for r in rows:
        print(f"{r[0]:12} {r[1]:6} {r[2]:7} {r[3]:7} {r[4]:8} {r[5]:6}")
    total = [sum(r[i] for r in rows) for i in range(1, 6)]
    print(f"{'total':12} {total[0]:6} {total[1]:7} {total[2]:7} {total[3]:8} {total[4]:6}")
    n_ours = len(set(blocks) | set(ents))
    n_ex = sum(n for _, n in excluded.values())
    n_placed = len(placed)
    print(f"\nours: {n_ours} blocks and entities | placed or shown by a tree: {n_placed} | excluded: {n_ex} (in {len(out_ex)} entries)"
          f" | tree species {len(species_placed)}/{all_trees} (stand-ins {sum(1 for s in ros.values() if not s['ours'])})")
    # coverage per asset type: every block and entity of ours is placed in a plot, shown by a tree, or excluded with a reason (a code
    # that is none of these is a problem and fails the run below)
    def kind(code):
        path = code.split(":")[-1]
        if code in ents:
            return "birds" if "/bird/" in str(ents[code][0]).replace("\\", "/") else "mammals and other entities"
        if path.startswith(("shrub-", "fruitingbush-")): return "shrubs"
        if path.startswith(("wildflower-", "heather-", "beargrass", "pickleweed")): return "forbs"
        if path.startswith("grass-"): return "grasses"
        if path.startswith(("soil", "sand", "gravel", "rock", "playa", "saltcrust", "pumice", "wetsand", "forestfloor", "muddygravel")): return "ground blocks"
        return "other blocks"
    tally = defaultdict(lambda: [0, 0, 0])
    for code in set(blocks) | set(ents):
        k = kind(code)
        tally[k][0] += 1
        if code in placed: tally[k][1] += 1
        elif any(fnmatch.fnmatchcase(code, p) for p in excluded): tally[k][2] += 1
    for k, (n, p, x) in sorted(tally.items()):
        print(f"coverage {k:28} {n:5} of ours: {p:5} placed, {x:5} excluded, {n - p - x} missing")
    all_plants = {e["block"] for h in habitats for e in h.get("plants", [])}
    print(f"plants in the zoo: {len(all_plants)} distinct blocks ({len(all_plants - vanilla_placed)} ours, {len(vanilla_placed)} vanilla)")
    n_bird_sp = len(placed_birds)
    print(f"birds: {n_bird_sp} species, {sum(len(v) for v in bird_hab.values())} placed")
    doc["stats"] = {"ours": n_ours, "placed": n_placed, "excluded": n_ex, "treeSpecies": len(species_placed)}

    if problems:
        print("\nFAILED:")
        for p in problems[:80]:
            print("  " + p)
        if len(problems) > 80:
            print(f"  ... and {len(problems) - 80} more")
        return 1
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
