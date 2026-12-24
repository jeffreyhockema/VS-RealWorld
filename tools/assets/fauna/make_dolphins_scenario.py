"""Writes tools/clientrig/scenarios/fauna2-dolphins.yaml.

1. Plates on levelled sand south of Waldport, Oregon (the whales' scenario and its plate fixes, imported): vanilla's wolf as the yardstick,
   then the bulls side on and three-quarter front and the calves side on (a cow is the bull a tenth
   smaller; 12 minutes allow no more), each on its own plot with an empty plate. Out of the water they lie on their
   bellies; these shots are for shape and paint.
2. At sea about 4 km off Waldport, each shot on its own patch with its own empty plate from the same fixed camera, low over the water: each
   species right after it was put in just under the surface (a held animal drifts off and sinks); a living bull of each told to breathe; the bottlenose's leap at three delays (it is in the
   air for half a second, and a screenshot's delay varies). `/rw tp` at 3 m or less over the ground now puts a player who aims at water on
   the nearest land (run 8414 shot the beach that way), so these go in at 4 m; `/rw column` then has to show salt water at the surface.
   Spawn, order and screenshot go to ShotBot in one step (lines in one text), or the moment is over before the shutter.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_dolphins_scenario.py

It also writes fauna2-dolphins-calves.yaml: the wolf and the two calves, side on and three-quarter front, no sea.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_whales_scenario as WS  # noqa: E402
from fauna_pens import open_plots  # noqa: E402
from make_dolphins_entity import FORMS  # noqa: E402

OUT = HERE.parents[1] / "clientrig" / "scenarios" / "fauna2-dolphins.yaml"
D = WS.D
DP, BD = "dallsporpoise", "bottlenosedolphin"
WOLF = "game:wolf-eurasian-adult-male"
SEA_TOP = 109        # the topmost block of water (the surface is y 110)
SINK = 0.05          # the swim point (0.66 of the selection height) this far under water: the back dry, the animal still swimming
# (name, code, fov, plate distance, aim height, views)
PLATES = [("wolf", WOLF, 40, 4.6, 0.5, ("side",))]
for sp, st, fov, dist, views in ((DP, "male", 40, 4.4, ("side", "34front")), (DP, "calf", 30, 3.0, ("side",)), (BD, "male", 40, 5.4, ("side", "34front")),
                                 (BD, "calf", 30, 3.6, ("side",))):
    PLATES.append((f"{sp}-{st}", f"{D}:{sp}-{st}", fov, dist, FORMS[sp][st]["coll"][1] * 0.6, views))
# the short run for the calves alone
CALVES = PLATES[:1] + [p[:5] + (("side", "34front"),) for p in PLATES if p[0].endswith("-calf")]


def plates(rows=PLATES):
    subjects = []
    for name, code, fov, d, aim, views in rows:
        pitch = -round(math.degrees(math.atan2(WS.EYE - aim, d)), 1)
        for v in views:
            dx, dz, heading = (d, 0, 270) if v == "side" else (round(d * 0.7071, 2), round(d * 0.7071, 2), 315)
            subjects.append((f"p{len(subjects) + 1:02d}-{name}", code, fov, [(v, dx, dz, heading, pitch)]))
    L = open_plots(WS.BEACH_LAT, WS.BEACH_LON, 24, subjects, flat=9, clear_up=8, cam_drop=2.5, freeze_ms=150, settle_ms=500, freeze_seq=True)
    return WS.compact_plates(WS.fix_plates(L))


def sea(n, name, code, d, order=None, wait=0, eye=2.1, aim=-1.0, back=0.7):
    """One shot at sea: tp, prove the water, camera `eye` over it looking at a point `aim` over it `d` blocks west, plate, spawn, shot."""
    lon = WS.LON0 - WS.STEP * n
    sel = f"/entity cmd e[type={D}:{code},range=40,alive=true]"
    feet = 110 + eye - 1.62
    form = FORMS[code.split("-")[0]][code.split("-")[1]]
    # under orders: at the height it swims at. Without: its back `back` m deep
    down = feet - (SEA_TOP + 1 - (SINK + 0.66 * form["sel"][1] if order else back + form["coll"][1]))
    spawn = f"/entity spawnat {D}:{code} 1 ~{-d:g} ~{-down:.2f} ~0 0"
    shot = f"s{n:02d}-{name}"
    L = [f"# sea {n}: {name}", f"- bot: cmd /rw tp {WS.LAT:.6f} {lon:.6f} 4", "- sleep: 2500",
         f"- cmd: /rw column {WS.LAT:.6f} {lon:.6f}", f"- expect_chat: {SEA_TOP}:air+saltwater-still-7",
         "- bot: cmd /entity cmd e[range=60] kill", f"- bot: cmd /tp ~ ={feet:g} ~", f"- bot: look 270 {-math.degrees(math.atan2(eye - aim, d)):.1f}", "- sleep: 1500",
         f"- shot: {shot}-plate"]
    if order is None:      # two shutters: an animal that has just been put in may not be drawn yet at the first
        L += [f"- shot: {shot}-late-plate", f"- bot: {spawn.replace('/entity', 'cmd /entity', 1)}", "", f"    wait {wait}", "", f"    shot {shot}", "", "    wait 500", "", f"    shot {shot}-late", "- sleep: 3000"]
    else:      # a plain YAML text over several lines: a blank line in it is a line break, so ShotBot gets three commands at once
        L += [f"- bot: cmdseq 700 {spawn} || {sel} rmbh health || {sel} starttask {order}", "", f"    wait {wait}", "", f"    shot {shot}", "- sleep: 4500"]      # no expect_shot: rig.py knows only `shot:` steps (it copies a bot shot to the run folder by itself)
    return L + [f"- bot: anims {code}"]


def main():
    head = [ln for ln in WS.header() if not ln.startswith("#")]
    L = ["# GENERATED by tools/assets/fauna/make_dolphins_scenario.py (edit that, not this file). Dall's porpoise and bottlenose dolphin, round 3:",
         "# the wolf as yardstick and the forms on beach plots, then each species at the surface, breathing, and the bottlenose's leap at sea, every",
         "# shot with its plate. After the run: shotcheck.py, gradesheet.py. Default Real World world."] + head
    L += ["- cmd: /giveblock game:rock-granite 1", "- cmd: /giveblock game:sand-sandstone 1",
          f"- bot: cmd /rw tp {WS.BEACH_LAT} {WS.BEACH_LON} 3.5", "- bot: ready 96", "- sleep: 1500",
          "# warm-up: the first animal of a run often never shows (Rig notes)",
          f"- bot: cmd /entity spawnat {D}:{DP}-calf 1 ~3 ~-2 ~0 0", "- sleep: 1500", "- bot: cmd /entity cmd e[range=60] kill", "- sleep: 600"]
    calves = [ln for ln in L if not ln.startswith("# the wolf as") and not ln.startswith("# shot with")] + plates(CALVES)
    calves[0] = calves[0].split(" Dall's")[0] + " The wolf and both dolphin calves on beach plots, side and three-quarter front, each with its plate."
    out = OUT.with_name("fauna2-dolphins-calves.yaml")
    out.write_text("\n".join(calves) + "\n", encoding="utf-8")
    print("wrote", out, sum(1 for x in calves if x.startswith("- shot:")), "shots")
    L += plates()
    L += ["# ---- at sea", "- bot: fov 34", "- bot: cmd /time set 12:00", "- sleep: 1500"]
    for n, args in enumerate((
            (f"{DP}-surface", f"{DP}-male", 8.6, None, 400), (f"{BD}-surface", f"{BD}-male", 9.6, None, 400), (f"{DP}-breath", f"{DP}-male", 8.6, "blow", 0),
            (f"{BD}-breath", f"{BD}-male", 9.6, "blow", 0),
            (f"{BD}-leap-a", f"{BD}-male", 12.5, "breach", 50, 2.8, -0.3), (f"{BD}-leap-b", f"{BD}-male", 12.5, "breach", 250, 2.8, -0.3),
            (f"{BD}-leap-c", f"{BD}-male", 12.5, "breach", 450, 2.8, -0.3)), 1):
        L += sea(n, *args)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", OUT, sum(1 for x in L if x.startswith(("- shot:", "    shot "))), "shots")


if __name__ == "__main__":
    main()
