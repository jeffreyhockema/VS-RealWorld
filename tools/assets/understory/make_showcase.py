"""Writes tools/clientrig/scenarios/understory-showcase.yaml: group shots (every plant in frame) and one close-up per plant.
Run: tools/.venv/Scripts/python.exe tools/assets/understory/make_showcase.py"""
import os
ONLY = os.environ.get("SHOWCASE_ONLY", "")     # a name prefix: only the groups starting with it (e.g. wa-), for a short run
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
groups = [
    ("berries", ["fruitingbush-wild-" + t for t in ("salal", "huckleberry", "evergreenhuckleberry", "salmonberry", "thimbleberry", "blackberry", "oregongrape")]),
    ("shrubs-a", ["shrub-" + t for t in ("sagebrush", "bitterbrush", "rabbitbrush", "manzanita", "rhododendron")]),
    ("shrubs-b", ["shrub-" + t for t in ("oceanspray", "snowberry", "scotchbroom", "ceanothus", "devilsclub")]),
    ("ground", ["fern-swordfern", "fern-brackenfern", "grass-bunchgrass-short", "grass-bunchgrass-medium", "grass-bunchgrass-tall",
                "grass-cheatgrass-short", "oxalis", "flower-trillium", "flower-camas", "beargrass"]),
    ("marsh", ["tallplant-tule-land-normal-free", "tallplant-sedge-land-normal-free", "tallplant-rush-land-normal-free", "pickleweed",
               "grass-beachgrass-short", "grass-beachgrass-medium", "grass-beachgrass-tall", "flower-skunkcabbage"]),
    # California (2026-12-12)
    ("ca-shrubs-a", ["shrub-" + t for t in ("sagebrush", "creosote", "bursage", "chamise", "buckwheat")]),
    ("ca-shrubs-b", ["shrub-" + t for t in ("brittlebush", "blackbrush", "coyotebrush", "casagebrush", "sage")]),
    ("ca-grass", ["grass-wildoats-short", "grass-wildoats-medium", "grass-wildoats-tall", "grass-cheatgrass-short", "grass-bunchgrass-medium"]),
    ("wildflowers", ["wildflower-" + t for t in ("balsamroot", "lupine", "paintbrush", "fireweed")]),
    # Washington (2026-12-12), with vanilla's plants to compare against ("game:" codes are used as written)
    ("wa-shrubs", ["fruitingbush-wild-mountainhuckleberry", "fruitingbush-wild-huckleberry", "shrub-sitkaalder", "shrub-oceanspray"]),
    ("wa-flowers", ["wildflower-avalanchelily", "wildflower-westernanemone", "wildflower-partridgefoot", "heather-pink", "heather-white",
                    "game:flower-edelweiss-free", "game:flower-lilyofthevalley-free"]),
    ("wa-floor", ["fern-ladyfern", "fern-swordfern", "game:fern-deerfern", "groundcover-clubmoss", "groundcover-moss", "oxalis"]),
    # P2 (2026-12-12), vanilla's flowers and bushes beside
    ("p2-wa-forbs", ["wildflower-shootingstar", "wildflower-lomatium", "wildflower-phlox", "wildflower-balsamroot", "game:flower-cowparsley-free", "game:flower-forgetmenot-free"]),
    ("p2-wa-shrubs", ["fruitingbush-wild-serviceberry", "shrub-wildrose", "shrub-ninebark", "shrub-stiffsage", "shrub-sagebrush", "shrub-snowberry"]),
    ("p2-wa-weeds", ["englishivy", "oxalis", "knotweed", "game:bamboo-grown-green-segment3", "grass-reedcanary-medium", "grass-reedcanary-tall", "game:tallgrass-tall-free"]),
    ("p2-ca-flowers", ["wildflower-goldfields", "wildflower-owlsclover", "wildflower-sandverbena", "wildflower-desertlily", "wildflower-desertmarigold", "wildflower-starthistle", "wildflower-mustard", "game:flower-goldenpoppy-free"]),
    ("p2-ca-shrubs", ["fruitingbush-wild-toyon", "fruitingbush-wild-elderberry", "fruitingbush-wild-wildgrape", "shrub-saltbush", "fruitingbush-wild-huckleberry"]),
    ("p2-ca-desert", ["desertplant-pricklypear", "desertplant-ocotillo", "desertplant-mojaveyucca", "desertplant-agave", "cholla", "game:barrelcactus"]),
    # graphics push (2026-12-13, docs/reviews/graphics/shrubs-r1.md): SHOWCASE_ONLY=gfx- SHOWCASE_OUT=tools/clientrig/scenarios/shrubs-gfx.yaml
    ("gfx-berries", ["game:fruitingbush-wild-blueberry-free", "fruitingbush-wild-salal", "fruitingbush-wild-huckleberry", "fruitingbush-wild-oregongrape",
                     "game:fruitingbush-wild-raspberry-free", "fruitingbush-wild-salmonberry", "fruitingbush-wild-thimbleberry"]),
    ("gfx-heather", ["game:flower-heather-free", "heather-pink", "heather-white", "heather-pink", "heather-white"]),
    ("gfx-cholla", ["game:silvertorchcactus", "cholla", "cholla", "cholla", "game:barrelcactus-normal"]),
    ("gfx-desert", ["game:barrelcactus-normal", "desertplant-pricklypear", "desertplant-agave", "game:silvertorchcactus", "desertplant-mojaveyucca", "desertplant-ocotillo"]),
    ("gfx-desertscrub", ["game:fruitingbush-wild-blueberry-free", "shrub-creosote", "shrub-bursage", "shrub-blackbrush", "shrub-brittlebush"]),
    ("gfx-shrubs", ["game:fruitingbush-wild-blackberry-free", "shrub-rhododendron", "shrub-scotchbroom", "shrub-devilsclub", "shrub-sagebrush", "shrub-creosote"]),
    # graphics push round 2 (2026-12-13): every family asset in its home biome beside vanilla. SHOWCASE_ONLY=pnw- (Oregon Coast Range
    # world), gb- (Great Basin / Modoc world), chap- (California chaparral world); see docs/reviews/graphics/shrubs-r1.md, "Round 2"
    ("pnw-berries", ["game:fruitingbush-wild-blueberry-free", "fruitingbush-wild-salal", "fruitingbush-wild-evergreenhuckleberry", "fruitingbush-wild-huckleberry",
                     "fruitingbush-wild-mountainhuckleberry", "fruitingbush-wild-oregongrape"]),
    ("pnw-brambles", ["game:fruitingbush-wild-raspberry-free", "fruitingbush-wild-salmonberry", "fruitingbush-wild-thimbleberry", "fruitingbush-wild-blackberry",
                      "fruitingbush-wild-elderberry", "fruitingbush-wild-serviceberry"]),
    ("pnw-shrubs", ["game:fruitingbush-wild-blackberry-free", "shrub-rhododendron", "shrub-oceanspray", "shrub-snowberry", "shrub-devilsclub",
                    "shrub-sitkaalder", "shrub-scotchbroom"]),
    ("pnw-floor", ["game:fern-deerfern", "fern-swordfern", "fern-brackenfern", "fern-ladyfern", "englishivy", "knotweed", "heather-pink", "heather-white"]),
    ("pnw-grass", ["game:tallgrass-tall-free", "grass-bunchgrass-tall", "grass-beachgrass-tall", "grass-reedcanary-tall", "grass-reedcanary-medium",
                   "grass-bunchgrass-short"]),
    ("gb-steppe", ["game:fruitingbush-wild-blueberry-free", "shrub-sagebrush", "shrub-bitterbrush", "shrub-rabbitbrush", "shrub-saltbush", "shrub-wildrose",
                   "shrub-ninebark"]),
    ("gb-grass", ["game:tallgrass-tall-free", "grass-bunchgrass-tall", "grass-bunchgrass-medium", "grass-cheatgrass-tall", "grass-cheatgrass-medium",
                  "grass-cheatgrass-short", "grass-bunchgrass-eaten"]),
    ("gb-pnwfix", ["game:fruitingbush-wild-blueberry-free", "englishivy", "shrub-oceanspray", "shrub-snowberry", "shrub-scotchbroom"]),   # r2 batch 3 confirm
    ("chap-shrubs", ["game:fruitingbush-wild-blueberry-free", "shrub-manzanita", "shrub-ceanothus", "shrub-chamise", "fruitingbush-wild-toyon",
                     "shrub-coyotebrush", "shrub-casagebrush"]),
    ("chap-sage", ["game:fruitingbush-wild-raspberry-free", "shrub-sage", "shrub-stiffsage", "shrub-buckwheat", "fruitingbush-wild-wildgrape"]),
    ("chap-pnwfix", ["game:fruitingbush-wild-raspberry-free", "fruitingbush-wild-salal", "fruitingbush-wild-oregongrape", "fruitingbush-wild-evergreenhuckleberry", "fruitingbush-wild-thimbleberry", "fruitingbush-wild-salmonberry", "shrub-devilsclub"]),   # r2 batches 4-5 confirm: heights low to high
    ("chap-pnwfix2", ["game:fruitingbush-wild-blueberry-free", "fruitingbush-wild-mountainhuckleberry", "fruitingbush-wild-elderberry", "fruitingbush-wild-serviceberry", "shrub-oceanspray"]),
    ("chap-gbfix", ["game:fruitingbush-wild-blueberry-free", "shrub-bitterbrush", "shrub-rabbitbrush", "shrub-saltbush", "shrub-ninebark", "shrub-scotchbroom"]),   # r2 batch 6 confirm
    ("chap-gbfix2", ["game:fruitingbush-wild-blueberry-free", "shrub-sagebrush", "englishivy"]),   # r2 batch 7 confirm (coordinator: sagebrush a step darker, ivy leaf shapes)
    ("r2c-chap", ["game:fruitingbush-wild-blueberry-free", "shrub-ceanothus", "shrub-coyotebrush", "shrub-sage", "shrub-stiffsage", "fruitingbush-wild-wildgrape"]),   # r2 batch 8 confirm
    ("r2c-steppe", ["game:tallgrass-tall-free", "shrub-rabbitbrush", "shrub-saltbush", "grass-pampasgrass-tall", "grass-cheatgrass-short", "grass-cheatgrass-veryshort"]),
    ("r2c-sage", ["game:fruitingbush-wild-blueberry-free", "shrub-sagebrush", "shrub-sagebrush", "shrub-sagebrush", "shrub-rabbitbrush"]),   # r2 batch 9 confirm: big sagebrush massed
    ("r2d-scrub", ["game:fruitingbush-wild-blueberry-free", "shrub-rabbitbrush", "shrub-saltbush", "shrub-stiffsage", "shrub-sage"]),   # r2 batch 10 confirm: the massed scrub
    ("r2d-chap", ["game:fruitingbush-wild-blueberry-free", "shrub-coyotebrush", "shrub-ceanothus", "fruitingbush-wild-wildgrape"]),
    ("r2d-grass", ["game:tallgrass-tall-free", "grass-pampasgrass-tall", "grass-pampasgrass-medium", "grass-cheatgrass-short", "grass-cheatgrass-veryshort"]),
    ("r2d-sage", ["game:fruitingbush-wild-blueberry-free", "shrub-sagebrush", "shrub-sagebrush", "shrub-sagebrush", "shrub-saltbush"]),
    ("r2d-broom", ["game:fruitingbush-wild-blueberry-free", "shrub-scotchbroom", "shrub-ceanothus"]),   # batch 13: a close shot of Scotch broom for its grade
    # r2 batch 16 (coordinator rig11): only the open assets plus one vanilla reference. SHOWCASE_ONLY=r2e-
    ("r2e-sage", ["game:fruitingbush-wild-blueberry-free", "shrub-sagebrush", "shrub-sagebrush", "shrub-sagebrush", "shrub-sage"]),
    ("r2e-grass", ["grass-pampasgrass-tall", "grass-pampasgrass-medium", "grass-cheatgrass-short", "grass-cheatgrass-veryshort"]),
    # r2 batch 17 (coordinator rig12): pampas and cheatgrass only, beside vanilla tall grass. SHOWCASE_ONLY=r2f-
    ("r2f-grass", ["game:tallgrass-short-free", "grass-pampasgrass-tall", "grass-pampasgrass-medium", "grass-cheatgrass-short", "grass-cheatgrass-veryshort"]),
    ("chap-grass", ["game:tallgrass-tall-free", "grass-wildoats-tall", "grass-wildoats-medium", "grass-pampasgrass-tall", "grass-arundo-tall"]),
    ("p2-ca-grass", ["grass-pampasgrass-medium", "grass-pampasgrass-tall", "grass-arundo-medium", "grass-arundo-tall", "grass-wildoats-tall", "game:tallgrass-tall-free"]),
]
if ONLY:
    groups = [g for g in groups if g[0].startswith(ONLY)]
L = ["# Understory plants: group shots and a close-up of each (made by tools/assets/understory/make_showcase.py).",
     *([f"# REALWORLD_RIG_WORLD=\"{os.environ['SHOWCASE_WORLD']}\""] if os.environ.get("SHOWCASE_WORLD") else []),
     "- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 64", "- bot: cmd /time setmonth jul", "- bot: cmd /time set 11:00",
     "- bot: cmd /weather setprecip 0",
     ]
# SHOWCASE_CLEAR=1 (round 2 batch 10): clear sky pinned at the start and again before every close-up (a rig5 close-up was in fog)
CLEAR = ["- bot: cmd /weather acp 0", "- bot: cmd /weather set clearsky"] if os.environ.get("SHOWCASE_CLEAR") else []
L += CLEAR
# Optional real places first (SHOWCASE_PLACES="lat lon;lat lon", e.g. the desert world for gfx-desert): 3 m and 10 m, three headings each.
# The rig's world must cover them (REALWORLD_RIG_WORLD centre/radius); SHOWCASE_TP moves the stage too (default: the Oregon Coast Range).
for i, ll in enumerate([p.split() for p in os.environ.get("SHOWCASE_PLACES", "").split(";") if p.strip()]):
    L += [f"- cmd: /rw column {ll[0]} {ll[1]}", f"- bot: cmd /rw tp {ll[0]} {ll[1]} 3", "- bot: ready 64", "- bot: wait 2500"]
    for h in (0, 120, 240):
        L += [f"- bot: look {h} -10", f"- shot: place{i}-low-{h}"]
    L += [f"- bot: cmd /rw tp {ll[0]} {ll[1]} 10", "- bot: wait 2000"]
    for h in (0, 120, 240):
        L += [f"- bot: look {h} -32", f"- shot: place{i}-high-{h}"]
_tp = os.environ.get("SHOWCASE_TP", "44.3815 -123.5955")
L += ([f"- cmd: /rw column {_tp}"] if os.environ.get("SHOWCASE_TP") else []) + [f"- bot: cmd /rw tp {_tp} 3", "- bot: ready 64", "- bot: wait 3000"]


# clear the stage first: the world's own plants beside it (a sword fern by 2026-12-12) hid the close-ups
for x in range(-4, 5):
    for z in range(-5, 0):
        for y in (0, 1):
            L.append(f"- bot: cmd /setblock game:air ~{x} ~{y} ~{z}")


FLOOR = ["game:soil-medium-normal"]


def put(code, x, z):
    L.append(f"- bot: cmd /setblock {FLOOR[0]} ~{x} ~-1 ~{z}")
    L.append(f"- bot: cmd /setblock {code if ':' in code else 'realworldassets:' + code} ~{x} ~ ~{z}")


def clear(x, z):
    L.append(f"- bot: cmd /setblock game:air ~{x} ~ ~{z}")


def floor_for(name):
    """Desert rows stand on sand (the whole row, so the shot reads as desert ground), the rest on medium soil."""
    return "game:sand-sandstone" if ("desert" in name or "cholla" in name) else "game:soil-medium-normal"


for name, row in groups:
    Z = -4
    xs = [round((i - (len(row) - 1) / 2) * 1.3) for i in range(len(row))]
    FLOOR[0] = floor_for(name)
    L.append("- bot: cmd /time set 11:00")
    if FLOOR[0] != "game:soil-medium-normal":
        for x in range(-4, 5):
            for z in (Z - 1, Z, Z + 1):
                L.append(f"- bot: cmd /setblock {FLOOR[0]} ~{x} ~-1 ~{z}")
    for code, x in zip(row, xs):
        put(code, x, Z)
    L += ["- bot: wait 800", "- bot: look 0 -20", f"- shot: g-{name}"]
    for x in xs:
        clear(x, Z)
SHOT = set()
for name, row in groups:
    FLOOR[0] = floor_for(name)
    L.append("- bot: cmd /time set 11:00")     # a long run drifts into dusk: every group's close-ups at late morning
    if FLOOR[0] != "game:soil-medium-normal":     # re-lay the stage floor: soil rows of the other groups showed behind desert close-ups
        for x in range(-4, 5):
            for z in range(-5, -1):
                L.append(f"- bot: cmd /setblock {FLOOR[0]} ~{x} ~-1 ~{z}")
    for code in row:
        if code in SHOT:     # batch 16: one close-up per plant (a repeated plant in a group row was shot again under the same name)
            continue
        SHOT.add(code)
        short = code.replace("game:", "v-").replace("-free", "").replace("fruitingbush-wild-", "").replace("shrub-", "").replace("fern-", "").replace("grass-", "").replace("flower-", "").replace("tallplant-", "").replace("-land-normal-free", "").replace("wildflower-", "")
        put(code, 0, -3)
        L += CLEAR[1:] + ["- bot: wait 600", "- bot: look 0 -22", f"- shot: c-{short}"]
        clear(0, -3)
text = chr(10).join(L) + chr(10)
with open(os.environ.get("SHOWCASE_OUT") or os.path.join(ROOT, "tools", "clientrig", "scenarios", "understory-showcase.yaml"), "w", newline="") as f:
    f.write(text)
