"""Writes tools/clientrig/scenarios/fauna3-weasels.yaml: the reworked fisher, marten, wolverine, river otter and sea otter beside
vanilla's fox (fauna rework 2026-12-21, docs/reviews/graphics/weasels-f3.md).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_mustelids_f3scenario.py

The badger's pattern (make_badger_scenario.py, copied): one levelled sand plot, shots grouped by camera pose, every subject's plate
first, each subject spawned under the camera hovering 25 up, held with /rw freeze, put back on its mark, the camera set down, the shot.
Then the sea otter afloat in make_otters_scenario.py's deep pool (5 x 5, 2 deep, still water), its AI off at once so the Idle +
Swim controls play floatback.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_squamates_scenario import AWAY, DLON, EYE, HEAD, LAT, locate, warmup  # noqa: E402
import make_otters_scenario as OS  # noqa: E402
from fauna_pens import LAT_PER_BLOCK  # noqa: E402

OUT = HERE.parents[2] / "tools" / "clientrig" / "scenarios" / "fauna3-weasels.yaml"
R = "realworldassets:"
LAT0, LON0, G = 44.3712, -124.0925, 8
D, UP = 4.6, 2.5
FROZEN = AWAY - 0.5 - 0.3
FOX = "game:fox-red-adult-male"
FI, FIK = f"{R}fisher-adult-male", f"{R}fisher-baby-male"
MA, MAK = f"{R}marten-adult-male", f"{R}marten-baby-male"
WO, WOK = f"{R}wolverine-adult-male", f"{R}wolverine-baby-male"
RO, ROP = f"{R}riverotter-adult-male", f"{R}riverotter-pup-female"
SO, SOP = f"{R}seaotter-adult-male", f"{R}seaotter-pup-female"
CLEAR = ["- bot: cmd /weather set clearsky", "- bot: cmd /weather setev noevent", "- bot: cmd /weather setprecip -1"]
A = round(D / math.sqrt(2), 2)
PITCH = round(-math.degrees(math.atan2(EYE - 0.17, D)), 1)

POSES = [
    ("side", D, 0, 270, [("01-fox", FOX, 16, None),
                         ("06-seaotter", SO, 16, None), ("11-seaotter-pup", SOP, 10, None)]),
    ("34front", A, A, 315, [("06-seaotter", SO, 16, None), ("11-seaotter-pup", SOP, 10, None)]),
]
WOLV = "--wolv" in sys.argv                    # f3-w1: a run of its own, fauna3-weasels-wolv.yaml: the wolverine and its kit beside the fox
if WOLV:
    POSES = [("side", D, 0, 270, [("01-fox", FOX, 16, None), ("04-wolverine", WO, 15, None)]),
             ("34front", A, A, 315, [("04-wolverine", WO, 14, None), ("09-wolverine-kit", WOK, 9, None)])]
FLOAT = "--float" in sys.argv
FLOAT_ONLY = "--float-only" in sys.argv          # a separate scenario, fauna3-weasels-float.yaml: only the sea otter afloat
WARM = [FOX, FI, FIK, MA, MAK, WO, WOK, RO, ROP, SO, SOP]


def tp(dx, dz, up):
    return f"- bot: cmd /rw tp {LAT0 - dz * LAT:.6f} {LON0 + dx * DLON:.6f} {up:g}"


def camera(dx, dz, heading):
    return [tp(dx, dz, 3.5), "- sleep: 1000", f"- bot: cmd /tp ~ ~-{UP:g} ~", "- sleep: 600", f"- bot: look {heading:g} {PITCH:g}", "- sleep: 500"]


def sel(code):
    return f"e[type={code},range=40,alive=true]"


def shoot(name, dx, dz, heading, code, fov, task):
    at = f"~{-dx:g} ~{-FROZEN:g} ~{-dz:g}"
    hold = f"/entity cmd {sel(code)} starttask {task} || /entity cmd {sel(code)} rmbh taskai" if task else f"/rw freeze {code} 96"
    return ["- bot: cmd /entity remove e[range=60]", f"- bot: fov {fov:g}", tp(dx, dz, AWAY), "- sleep: 300",
            f"- bot: cmdseq 40 /entity spawnat {code} 1 {at} 0 || {hold} || /tp {sel(code)} {at}", "- sleep: 700", f"- bot: cmd /tp {sel(code)} {at}",
            *camera(dx, dz, heading), f"- shot: {name}"]


def land():
    L = [tp(0, 0, 3.5), "- sleep: 1000", "- bot: slot 0", f"- bot: cmd /we select ~{-G} ~-6 ~{-G} ~{G} ~-5 ~{G}", "- bot: cmd /we fill", "- bot: slot 1",
         f"- bot: cmd /we select ~{-G} ~-4 ~{-G} ~{G} ~-4 ~{G}", "- bot: cmd /we fill",
         f"- bot: cmd /we select ~{-G} ~-3 ~{-G} ~{G} ~6 ~{G}", "- bot: cmd /we delete", "- bot: cmd /we clear"]
    for pose, dx, dz, heading, subjects in POSES:
        L += [f"# pose {pose}: the plates, then each animal", "- bot: cmd /time set 11:00", "- bot: cmd /time stop",
              "- bot: cmd /entity remove e[range=60]"] + camera(dx, dz, heading)
        for n, _, fov, _ in subjects:
            L += [f"- bot: fov {fov:g}", "- sleep: 200", f"- shot: weasels-{n}-{pose}-plate"]
        for n, code, fov, task in subjects:
            L += shoot(f"weasels-{n}-{pose}", dx, dz, heading, code, fov, task)
    return L


def afloat():
    """The sea otter male afloat in the deep pool, two plots south: side and three-quarter (make_otters_scenario's poses)."""
    lat = LAT0 - 2 * 24 * LAT_PER_BLOCK
    OS.WATER = [("weasels-12-seaotter-float", SO, 22, OS.poses(4.2, OS.FLOAT_MID, both=False), False)]
    return ["- bot: fov 40", *OS.pool(lat, LON0, 2, "game:water-still-7", 3, "deep-pool", dark_floor=True), *OS.shots(lat, LON0, OS.WATER)]


def build():
    intro = ("# Fauna rework 2026-12-21, weasels: fisher, Pacific marten, wolverine, river otter, sea otter (and young) beside vanilla's fox\n"
             "# (docs/reviews/graphics/weasels-f3.md). GENERATED by tools/assets/fauna/make_mustelids_f3scenario.py (edit that). One sand plot on the\n"
             "# beach south of Waldport, then the deep pool for the floating sea otter. Heading 270 looks west. After the run: shotcheck.py, gradesheet.py.\n")
    head = HEAD[HEAD.index("- bot: closeguis"):]
    head = head.replace("- cmd: /giveblock game:sand-sandstone 1\n",
                        "- cmd: /giveblock game:sand-sandstone 1\n- cmd: /giveblock game:water-still-2 1\n- cmd: /giveblock game:water-still-7 1\n"
                        "- cmd: /giveblock game:muddygravel 1\n")
    assert "water-still-7" in head
    # f3-1: the afloat plot left out for time (scenariocheck 14 min with it); afloat() is kept for a later run
    if FLOAT_ONLY:
        return intro + head + "\n".join(CLEAR + warmup(WARM) + afloat() + ["- expect_no_log: Exception"]) + "\n"
    return intro + head + "\n".join(CLEAR + warmup(WARM) + land() + (CLEAR + afloat() if FLOAT else []) + ["- expect_no_log: Exception"]) + "\n"


if __name__ == "__main__":
    if FLOAT_ONLY:
        OUT = OUT.with_name("fauna3-weasels-float.yaml")
    if WOLV:
        OUT = OUT.with_name("fauna3-weasels-wolv.yaml")
    OUT.write_text(build(), encoding="utf-8")
    print("wrote", OUT)
