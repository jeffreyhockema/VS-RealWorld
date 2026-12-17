"""Writes tools/clientrig/scenarios/fauna-pronghorn.yaml: the shot template's plate pattern on open plots
(_fauna-shot-template.yaml, fauna_pens.open_plots, imported unchanged): vanilla's Thomson's gazelle for scale (side), then the
buck (side, three-quarter front, rear three-quarter and rear for the rump patch), the doe and the fawn (side, three-quarter front).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pronghorn_scenario.py [--only buck,doe]

Camera as the mammals' open scenario: the 3.5 hover, then 2.5 down (eye about 2.6 over the floor), pitched at the animal's
middle; spawn (yaw 0, facing south) and AI removal 0.1 s apart in one ShotBot cmdseq step (qa-horse's timing; r1's 0.15 s
let the animals turn 45 degrees and start a run first, run 63062), the shot 0.9 s later; the dead purged before each pose.
The animal spawns facing south: side = camera due east looking west, 34front = south-east looking north-west, rear34 =
north-east looking south-west, rear = due north looking south (the rump patch square on).
"""
import argparse
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

REPO = HERE.parents[2]
OUT = REPO / "tools" / "clientrig" / "scenarios" / "fauna-pronghorn.yaml"
R = "realworldassets:"

HEADER = """# Pronghorn (tools/assets/fauna/make_pronghorn_scenario.py writes this file; docs/reviews/graphics/pronghorn-r1.md).
# The shot template's plate pattern (_fauna-shot-template.yaml) on open plots (fauna_pens.open_plots): per subject a plot 10
# blocks round levelled from one /rw tp over its centre and cleared to 6 over the player; per camera pose every entity within 60
# killed and the air round the centre WorldEdit-deleted (the dead with it), the camera at a fixed offset from the centre with a
# fixed look, the plate (empty), the animal spawned at the centre and its AI removed 0.15 s later in one ShotBot cmdseq step, the
# shot 0.9 s after. Vanilla's Thomson's gazelle for scale. After the run: tools/clientrig/shotcheck.py and gradesheet.py.
# Run in the default Real World world on the beach south of Waldport.
- bot: closeguis
- bot: cmd /gm creative
- bot: hud off
- bot: vd 64
- bot: cmd /time setmonth jul
- bot: cmd /time set 11:00
- bot: cmd /time stop
- bot: cmd /weather acp 0
- bot: cmd /weather set clearsky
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
- cmd: /rw tp 44.3696 -124.0925 3.5
- bot: ready 64
- sleep: 2000"""


# The eye over the plate's floor: nominally 2.6 (3.5 hover + 1.6 eye - 2.5 drop), measured about 2.29 (new-mustelids run 23038,
# commit 481b527e: every animal framed 0.31 block high)
EYE = 2.29


def warmup(codes):
    """The first animal spawned after the world loads often never shows in its shot (mustelids run 23038, bobcat 46610): each
    shape spawned once beside the start point, left 4 s, then killed, so its mesh is built before the first plot."""
    out = ["# warm-up: each animal spawned once so its mesh is built before the first plot"]
    for i, c in enumerate(codes):
        out.append(f"- bot: cmd /entity spawnat {c} 1 ~{3 + i} ~1 ~3 0")
    return out + ["- sleep: 4000", "- bot: cmd /entity cmd e[range=40] kill", "- sleep: 1000"]


LAT = 1 / 111000.0
DLON = 1 / (111320.0 * math.cos(math.radians(44.3692)))
AWAY = 45   # the camera's hover while the animal is spawned and frozen: beyond the pronghorn's flee range (seekingRange 40);
            # the Rig notes' 25 is for hares (14). Runs 37752 and 54955: the buck bolted or turned before a 0.1 s cmdseq froze him
DROP_WAIT = 3000   # ms after every camera drop before the look and the shot (Rig notes, provisional 2026-12-15: empty frames
                   # when the client had not re-rendered the entity after the tp back down; at least 3 s)
SPAWN_UP = 2.0   # the spawn over the floor at the far hover (lagomorphs 0.8): the camera falls a little before the spawn, and in
                 # run 50763 the rear34 buck (spawned, frozen) never showed nor was purged after: spawned into the floor


def plots(subjects, lat0=44.3692, lon=-124.0925, step=24, flat=10, purge=4, drop=2.5):
    """The plate pattern of fauna_pens.open_plots with the Rig notes' tested freeze (copied from new-lagomorphs'
    make_lagomorphs_scenario.plots, commit 4ae77a47): per pose the time set again (a mid-run reconnect undoes /time stop),
    every entity killed, the camera's /rw tp at 3.5, the purge, the drop, the plate; then the camera AWAY up over the same
    spot, the animal spawned on the floor and its AI removed in one cmdseq, and the camera back with the same /rw tp and drop
    for the shot. The floor top sits 3 under the 3.5 hover's feet, so AWAY - 0.5 under them at the far hover; the animal
    spawns 0.8 over it."""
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
                  f"- bot: cmd /tp ~ ~{-drop:g} ~", f"- sleep: {DROP_WAIT}",
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 500", f"- shot: {shot}-plate",
                  ctp + f" {AWAY}", "- sleep: 200",
                  f"- bot: cmdseq 150 /entity spawnat {code} 1 ~{-dx:g} ~{-(AWAY - 0.5) + SPAWN_UP:g} ~{-dz:g} 0"
                  f" || /entity cmd e[type={code},range=60,alive=true] rmbh taskai",
                  "- sleep: 1500", ctp + " 3.5", "- sleep: 1000", f"- bot: cmd /tp ~ ~{-drop:g} ~", f"- sleep: {DROP_WAIT}",
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 700", f"- shot: {shot}"]
    return L


def poses(d, mid, which=("side", "34front")):
    p = round(-math.degrees(math.atan2(EYE - mid, d)), 1)
    a = round(d / math.sqrt(2), 2)
    all_ = {"side": ("side", d, 0, 270, p), "34front": ("34front", a, a, 315, p), "rear34": ("rear34", a, -a, 225, p),
            "rear": ("rear", 0, -d, 180, p)}
    return [all_[w] for w in which]


SUBJECTS = [
    ("buck", ("pronghorn-01-gazelle-yardstick", "game:gazelle-thomson-adult-male", 30, poses(7.0, 0.7, ("side",)))),
    ("buck", ("pronghorn-02-buck", R + "pronghorn-adult-male", 30, poses(6.5, 0.65, ("side", "34front", "rear34", "rear")))),
    ("doe", ("pronghorn-03-doe", R + "pronghorn-adult-female", 30, poses(6.2, 0.6))),
    ("fawn", ("pronghorn-04-fawn", R + "pronghorn-baby-female", 26, poses(4.5, 0.35))),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma list of buck, doe, fawn (the gazelle goes with the buck)")
    a = ap.parse_args()
    keep = set(a.only.split(",")) if a.only else None
    S = [s for k, s in SUBJECTS if keep is None or k in keep]
    # Two subjects a pass on the first two plots, re-levelled for the second pass: plot 4 (and a little plot 3) lie in dimmer
    # light, the fawn's sand at 0.70 of plots 1-2 in runs 37752, 6654 and 54955 alike, which made the fawn read grey
    body = warmup([c for _, c, _, _ in S])
    for i in range(0, len(S), 2):
        body += plots(S[i:i + 2])
    OUT.write_text(HEADER + "\n" + "\n".join(body) + "\n- cmd: /entity count\n- expect_no_log: Exception\n", encoding="utf-8")
    print("wrote", OUT, len(body), "lines")


if __name__ == "__main__":
    main()
