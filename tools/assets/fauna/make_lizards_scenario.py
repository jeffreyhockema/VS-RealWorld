"""Writes tools/clientrig/scenarios/fauna2-lizards.yaml: desert iguana, southern alligator lizard, chuckwalla (fauna round 2).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_lizards_scenario.py

The plate pattern, camera height and lead-in of make_squamates_scenario.py, on ONE levelled sand plot. To keep the run short the shots are
grouped by camera pose: at each pose first every subject's empty plate (only the field of view changes), then each subject in turn:
spawned and frozen with the camera 25 up (/rw freeze, which the squamate runs did not have yet), put back on its mark by /tp, the camera
set down on the same spot, the shot. Then a group with vanilla's hare, and last an iguana with its AI in a walled pen under the camera,
where it runs from the camera (its run on the hind legs). Every shot has a plate; the pen's is also what makes the rig send the weather
again before the animal is there (in f2-1 that took 7 seconds and the loose iguanas were gone).
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_squamates_scenario import AWAY, DLON, EYE, HEAD, LAT, warmup  # noqa: E402

OUT = HERE.parents[2] / "tools" / "clientrig" / "scenarios" / "fauna2-lizards.yaml"
R = "realworldassets:"
LAT0, LON0, G = 44.3712, -124.0925, 7
D = 3.2          # how far the camera stands off, level; the eye is EYE over the floor, so it looks down 35 degrees, as a player does
UP = 2.5         # the drop from the 3.5 hover; the top view skips it
FROZEN = AWAY - 0.5 - 0.3    # from the camera at the AWAY hover down to 0.3 over the floor

IGUANA, ALLIGATOR = f"{R}desertiguana-adult-male", f"{R}alligatorlizard-adult-male"
MALE = f"{R}chuckwalla-adult-male"
BABY, IBABY, HARE = f"{R}chuckwalla-baby-male", f"{R}desertiguana-baby-male", "game:hare-european-adult-male"
# the female chuckwalla (good in f2-1, the male's shape) is not shot again

CLEAR = ["- bot: cmd /weather set clearsky", "- bot: cmd /weather setev noevent", "- bot: cmd /weather setprecip -1"]


def down(d, eye, mid=0.03):
    return round(-math.degrees(math.atan2(eye - mid, d)), 1)


A = round(D / math.sqrt(2), 2)
# pose: name, camera east and south of the animal, heading, pitch, drop from the hover, subjects (name, code, vertical field of view)
POSES = [
    ("side", D, 0, 270, down(D, EYE), UP, [("02-iguana", IGUANA, 6.5), ("03-alligatorlizard", ALLIGATOR, 6.5)]),
    ("34front", A, A, 315, down(D, EYE), UP, [("02-iguana", IGUANA, 6.5), ("03-alligatorlizard", ALLIGATOR, 6.5),
                                              ("04-chuckwalla-male", MALE, 7), ("05-iguana-hatchling", IBABY, 3.5),
                                              ("06-chuckwalla-hatchling", BABY, 3.5)]),
    ("top", 0.5, 0, 270, down(0.5, EYE + UP), 0, [("02-iguana", IGUANA, 6.5), ("03-alligatorlizard", ALLIGATOR, 6.5),
                                                   ("04-chuckwalla-male", MALE, 7)]),
]


def spawn(code, dx, dz):
    at = f"~{-dx:g} ~{-FROZEN:g} ~{-dz:g}"
    return f"/entity spawnat {code} 1 {at} 0 || /rw freeze {code} 96 || /tp e[type={code},range=40,alive=true] {at}"


def camera(dx, dz, heading, pitch, drop):
    out = [f"- bot: cmd /rw tp {LAT0 - dz * LAT:.6f} {LON0 + dx * DLON:.6f} 3.5", "- sleep: 800"]
    if drop:
        out += [f"- bot: cmd /tp ~ ~-{drop:g} ~", "- sleep: 400"]
    return out + [f"- bot: look {heading:g} {pitch:g}", "- sleep: 400"]


def shoot(name, cam, fov, animals):
    """animals: (code, offset east, offset south) from the middle of the plot; cam as in POSES."""
    dx, dz = cam[0], cam[1]
    L = ["- bot: cmd /entity remove e[range=60]", f"- bot: fov {fov:g}",
         f"- bot: cmd /rw tp {LAT0 - dz * LAT:.6f} {LON0 + dx * DLON:.6f} {AWAY}", "- sleep: 300",
         "- bot: cmdseq 40 " + " || ".join(spawn(c, dx - x, dz - z) for c, x, z in animals), "- sleep: 500"]
    L += [f"- bot: cmd /tp e[type={c},range=40,alive=true] ~{x - dx:g} ~{-FROZEN:g} ~{z - dz:g}" for c, x, z in animals]
    L += camera(*cam)
    for c, _, _ in animals:
        L.append(f"- bot: cmd /entity locateg e[type={c},range=40]")
    return L + [f"- shot: {name}"]


def build():
    L = [f"- bot: cmd /rw tp {LAT0} {LON0} 3.5", "- sleep: 1000", "- bot: slot 0",
         f"- bot: cmd /we select ~{-G} ~-6 ~{-G} ~{G} ~-5 ~{G}", "- bot: cmd /we fill", "- bot: slot 1",
         f"- bot: cmd /we select ~{-G} ~-4 ~{-G} ~{G} ~-4 ~{G}", "- bot: cmd /we fill",
         f"- bot: cmd /we select ~{-G} ~-3 ~{-G} ~{G} ~6 ~{G}", "- bot: cmd /we delete", "- bot: cmd /we clear"]
    for pose, dx, dz, heading, pitch, drop, subjects in POSES:
        cam = (dx, dz, heading, pitch, drop)
        L += [f"# pose {pose}: the plates, then each animal", "- bot: cmd /time set 11:00", "- bot: cmd /time stop",
              "- bot: cmd /entity remove e[range=60]"] + camera(*cam)
        for n, _, fov in subjects:
            L += [f"- bot: fov {fov:g}", "- sleep: 200", f"- shot: lizards-{n}-{pose}-plate"]
        for n, code, fov in subjects:
            L += shoot(f"lizards-{n}-{pose}", cam, fov, [(code, 0, 0)])
    # the group, all to one scale, the hare behind them
    cam = (A, A, 315, down(D, EYE, 0.1), UP)
    L += ["# the group to one scale", "- bot: cmd /entity remove e[range=60]", "- bot: fov 26"] + camera(*cam)
    L += ["- shot: lizards-07-group-plate"]
    L += shoot("lizards-07-group", cam, 26, [(HARE, -0.6, -0.4), (IGUANA, 0.25, -0.35), (ALLIGATOR, -0.3, 0.3), (MALE, 0.5, 0.35)])
    # an iguana with its AI in a pen 2 by 2 blocks and 2 high under the camera (it steps up 1 block, so not less), away from the plot's middle
    L += ["# the run: an iguana in a pen flees the camera above it", "- bot: cmd /time set 11:00", "- bot: cmd /entity remove e[range=60]",
          f"- bot: cmd /rw tp {LAT0} {LON0} 3.5", "- sleep: 800", "- bot: slot 1", "- bot: cmd /we select ~-2 ~-3 ~-2 ~1 ~-2 ~1", "- bot: cmd /we fill",
          "- bot: cmd /we select ~-1 ~-3 ~-1 ~0 ~-2 ~0", "- bot: cmd /we delete", "- bot: cmd /we clear", "- bot: fov 24", "- bot: look 270 -80",
          "- sleep: 400", "- shot: lizards-08-run-plate",
          f"- bot: cmd /entity spawnat {IGUANA} 1 ~-0.9 ~-2.9 ~-0.6 0", "- sleep: 500", "- bot: anims desertiguana", "- shot: lizards-08-run",
          "- bot: anims desertiguana", f"- bot: cmd /entity locateg e[type={IGUANA},range=40]"]
    codes = [HARE, IGUANA, ALLIGATOR, MALE, BABY, IBABY]
    head = HEAD[HEAD.index("- bot: closeguis"):]
    intro = ("# Fauna round 2, lizards: desert iguana, southern alligator lizard, chuckwalla beside vanilla's hare (docs/reviews/graphics/lizards-f2.md).\n"
             "# GENERATED by tools/assets/fauna/make_lizards_scenario.py (edit that). One sand plot on the beach south of Waldport, default Real World\n"
             "# world; per camera pose all plates first, then each animal spawned and frozen from 25 up and put back on its mark. Heading 270 looks\n"
             "# west; the animals face south. After the run: shotcheck.py and gradesheet.py.\n")
    return intro + head + "\n".join(CLEAR + warmup(codes) + L) + "\n"


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    print("wrote", OUT)
