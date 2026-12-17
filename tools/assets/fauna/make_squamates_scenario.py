"""Writes tools/clientrig/scenarios/fauna-squamates.yaml: the shot template's plate pattern (_fauna-shot-template.yaml) on open
plots (fauna_pens.open_plots, as fauna-mammals-open.yaml and fauna-turtles.yaml), one plot per subject on the beach south of
Waldport, close cameras with narrow fields of view (the animals are 7 cm to 1.1 m long; ShotBot's fov is vertical).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_squamates_scenario.py [--only name,name]

Camera: the 3.5 hover, then 2.5 down (eye about 2.1 over the levelled floor); the side pose due east of the animal looking
west, the three-quarter pose south-east looking north-west, pitched at the animal. With the AI removed the entity plays its
default animation (idle: the snake's coil, the lizards' resting crouch); walk, rattle, strike, push-up and bask are judged on the
offline strips (make_squamates_sheet.py), since the rig has no command to play an animation.
"""
import argparse
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

REPO = HERE.parents[2]
OUT = REPO / "tools" / "clientrig" / "scenarios" / "fauna-squamates.yaml"
R = "realworldassets:"
EYE = 2.23   # the eye over the plate floor after the 3.5 hover and the 2.5 drop (new-lagomorphs measured 2.23; the brief
             # says 2.2-2.3; run 16397 framed every snake a little above the centre at 2.29)
AWAY = 25    # the camera's hover while the animal is spawned and frozen (the brief's tested freeze, 4ae77a47)
LAT = 1 / 111000.0
DLON = 1 / (111320.0 * math.cos(math.radians(44.3712)))


def poses(d, mid, both=True):
    p = round(-math.degrees(math.atan2(EYE - mid, d)), 1)
    a = d / math.sqrt(2)
    out = [("side", d, 0, 270, p)]
    if both:
        out.append(("34front", round(a, 2), round(a, 2), 315, p))
    return out


# run 20261215-001224-3322 (r1 reference): plots 7 and on, south of 44.368, stood on the bluff (6 to 37 blocks up, in shade)
# and the small lizards were lost; the fence lizard fled the camera inside 3.3 blocks (its flee range is 4.5) and left the
# narrow frame before its AI came off. Now: 16-block plots from 44.3712 (the flat beach other fauna runs use), the fence
# lizards' camera 4.6 out (5 blocks from the eye: past their flee range) with a narrower lens, the snakes closer.
# round 2c lenses. Run 16397: every subject centred (the lizards' x shift worked) but most under shotcheck's 3 % (the 0.8-block
# frames of round 2 were too wide), the fence lizard male's side frame empty and the Mojave crawling out of frame (frozen too
# late). Now the brief's freeze (spawned and frozen with the camera 25 up, beyond any flee range), so the lizards can be shot
# closer; each frame about 2.5-3x its animal's length across.
SUBJECTS = [
    ("squamates-02-rattlesnake-northernpacific", f"{R}rattlesnake-northernpacific-adult-male", 8, poses(2.2, 0.03)),
    ("squamates-03-rattlesnake-southernpacific", f"{R}rattlesnake-southernpacific-adult-male", 8, poses(2.2, 0.03, both=False)),
    ("squamates-04-rattlesnake-greatbasin", f"{R}rattlesnake-greatbasin-adult-female", 8, poses(2.2, 0.03, both=False)),
    ("squamates-05-rattlesnake-mojave", f"{R}rattlesnake-mojave-adult-male", 8, poses(2.2, 0.03, both=False)),
    ("squamates-06-rattlesnake-sidewinder", f"{R}rattlesnake-sidewinder-adult-male", 7.5, poses(2.2, 0.02)),
    ("squamates-07-rattlesnake-hatchling", f"{R}rattlesnake-northernpacific-baby-male", 4, poses(1.6, 0.01, both=False)),
    ("squamates-08-fencelizard-male", f"{R}fencelizard-adult-male", 5.5, poses(3.0, 0.015)),
    ("squamates-09-fencelizard-female", f"{R}fencelizard-adult-female", 5.5, poses(3.0, 0.015, both=False)),
    ("squamates-10-fencelizard-hatchling", f"{R}fencelizard-baby-male", 3.3, poses(2.0, 0.006, both=False)),
    ("squamates-11-hornedlizard-coast", f"{R}hornedlizard-coast-adult-male", 5.5, poses(2.5, 0.012)),
    ("squamates-12-hornedlizard-desert", f"{R}hornedlizard-desert-adult-female", 5, poses(2.5, 0.012)),
    ("squamates-13-hornedlizard-hatchling", f"{R}hornedlizard-coast-baby-male", 2.6, poses(1.6, 0.005, both=False)),
    ("squamates-14-hare-yardstick", "game:hare-european-adult-male", 18, poses(4.0, 0.2, both=False)),
]


def warmup(codes):
    """Each animal spawned once beside the start so its mesh is built before the first plot, then killed (the Rig notes' first
    subject; new-lagomorphs' pattern)."""
    out = ["# warm-up: each animal spawned once so its mesh is built before the first plot"]
    for i, c in enumerate(dict.fromkeys(codes)):
        out.append(f"- bot: cmd /entity spawnat {c} 1 ~{3 + i} ~1 ~3 0")
    out += ["- sleep: 4000", "- bot: cmd /entity cmd e[range=40] kill", "- sleep: 1000"]
    return out


# The freeze (FAUNA brief b27ff506, settled by run 24794: the empty frames were animals that walked off before the freeze took):
# each moving task stopped by code (ours carry no ids), then the AI removed, then the walk and run animations stopped, in 40 ms
# cmdseq steps; the animal's server position marked into chat.txt after the freeze and again before the shot, so a failed frame
# shows whether it moved. The 3 s post-drop wait of round 4 is withdrawn (back to 0.6 s).
TASKS = ("wander", "fleeentity", "meleeattack", "getoutofwater")
MOVING = ("walk", "run")
FREEZE_MS = 40


def freeze(code):
    e = f"/entity cmd e[type={code},range=40,alive=true]"
    return " || ".join([f"{e} stoptask {t}" for t in TASKS] + [f"{e} rmbh taskai"] + [f"{e} stopanim {a}" for a in MOVING])


def back(code, dx, dz):
    """/tp of the frozen animal back onto its spawn mark, sent from the camera at the AWAY hover (relative to the camera, as
    qa-smallrodents' `/tp e[type=...] ~ ~-24.4 ~`), so the plate still lines up."""
    return f"/tp e[type={code},range=40,alive=true] ~{-dx:g} ~{-(AWAY - 0.5) + 0.8:g} ~{-dz:g}"


def locate(code, tag):
    return [f"- bot: mark {tag}", f"- bot: cmd /entity locateg e[type={code},range=40]"]


def plots(subjects, lat0=44.3712, lon=-124.0925, step=16, flat=7, purge=4):
    """fauna_pens.open_plots' plate pattern with the brief's two fixes (4ae77a47, new-lagomorphs' tested pattern): the time set
    again before every pose (a mid-run reconnect undoes /time stop), and the animal spawned and its AI removed with the camera 25
    up, then the camera set back on the same spot with the same /rw tp and drop as for the plate. The floor top sits 3 under the
    3.5 hover's feet, so at the AWAY hover it is AWAY - 0.5 under them; the animal spawns 0.8 over it."""
    L = []
    for i, (name, code, fov, ps) in enumerate(subjects):
        lat = lat0 - i * step * LAT
        g = flat
        L += [f"# plot {i + 1}: {name} ({code})",
              f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5", "- sleep: 1000",
              "- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-6 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
              "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
              f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~6 ~{g}", "- bot: cmd /we delete",
              "- bot: cmd /we clear", f"- bot: fov {fov:g}"]
        for suffix, dx, dz, heading, pitch in ps:
            shot = f"{name}-{suffix}"
            ctp = f"- bot: cmd /rw tp {lat - dz * LAT:.6f} {lon + dx * DLON:.6f}"
            L += ["- bot: cmd /time set 11:00", "- bot: cmd /time stop",
                  "- bot: cmd /entity cmd e[range=60] kill", "- sleep: 600",
                  ctp + " 3.5", "- sleep: 1000",
                  f"- bot: cmd /we select ~{-dx - purge:g} ~-3 ~{-dz - purge:g} ~{-dx + purge:g} ~0 ~{-dz + purge:g}",
                  "- bot: cmd /we delete", "- bot: cmd /we clear", "- sleep: 300",
                  "- bot: cmd /tp ~ ~-2.5 ~", "- sleep: 600",
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 500", f"- shot: {shot}-plate",
                  ctp + f" {AWAY}", "- sleep: 200",
                  f"- bot: cmdseq {FREEZE_MS} /entity spawnat {code} 1 ~{-dx:g} ~{-(AWAY - 0.5) + 0.8:g} ~{-dz:g} 0"
                  f" || {freeze(code)} || {back(code, dx, dz)}",
                  # round 6 (run 58111: 6 of 18 frames empty, the shy lizards bolted before the freeze held): the frozen animal
                  # put back on its mark from the camera once more after the freeze has settled; the camera does not move
                  "- sleep: 400", f"- bot: cmd {back(code, dx, dz)}",
                  *locate(code, shot + "-frozen"),
                  "- sleep: 1200", ctp + " 3.5", "- sleep: 1000", "- bot: cmd /tp ~ ~-2.5 ~", "- sleep: 600",
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 700", *locate(code, shot + "-shot"), f"- shot: {shot}"]
    return L

HEAD = """# Squamates (new species, docs/reviews/graphics/squamates-r1.md): western rattlesnake (Northern Pacific, Southern Pacific, Great
# Basin skins, plus Mojave rattlesnake and sidewinder), western fence lizard (male, female), coast and desert horned lizards,
# hatchlings and neonate, the vanilla hare for scale. Generated by tools/assets/fauna/make_squamates_scenario.py (edit that).
# The shot template's plate pattern (_fauna-shot-template.yaml) on open plots: per camera pose the time reset, every entity
# within 60 killed and the air round the centre deleted, the camera fixed, the plate (empty); the animal spawned at the centre
# and its AI removed with the camera 25 up, then the camera back on the same spot for the shot (the brief's freeze, 4ae77a47). After the run:
# tools/clientrig/shotcheck.py and gradesheet.py (docs/reviews/graphics/WORKFLOW.md). Default Real World world, the beach south
# of Waldport.
- bot: closeguis
- bot: cmd /gm creative
- bot: hud off
- bot: vd 64
- bot: cmd /time setmonth jul
- bot: cmd /time set 11:00
- bot: cmd /time stop
- bot: cmd /weather acp 0
- expect_no_startup_issues:
  known: vanilla logs "RebuildLandClaimPartitions, but RegionSize is 0" at every client start, in every scenario
- expect_no_log: Exception
- expect_no_log: Missing mapping for texture
- expect_no_log: could not be read
- expect_no_log: Could not find shape
- expect_no_log: No texture
# the floor blocks WorldEdit fills from: granite in hotbar slot 0, sand in slot 1 (blocks: /giveitem refuses them)
- cmd: /giveblock game:rock-granite 1
- cmd: /giveblock game:sand-sandstone 1
- cmd: /rw tp 44.3712 -124.0925 3.5
- bot: ready 64
- sleep: 2000
"""


def build(only=None):
    S = [s for s in SUBJECTS if not only or s[0] in only]
    return HEAD + "\n" + "\n".join(warmup([x[1] for x in S]) + plots(S)) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    OUT.write_text(build(set(a.only.split(",")) if a.only else None), encoding="utf-8")
    print("wrote", OUT)
