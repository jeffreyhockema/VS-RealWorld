"""Writes tools/clientrig/scenarios/fauna2-snakes.yaml: gopher snake, garter snake, both kingsnakes, rosy boa (fauna round 2).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_snakes_scenario.py

The plate pattern of make_lizards_scenario.py on one levelled sand plot: per camera pose every subject's empty plate first, then each
animal spawned and frozen from 25 up and put back on its mark. Round 3 (snakes f2-3) is short, POSES holds what it asks for: the desert
iguana's last look, and the gopher snake's slither from above, held on the spot as the kangaroo rat's hop is
(fauna2-kangaroorat.yaml): it is spawned beside a frozen wolf, its AI is taken off 0.8 s later in the same burst of commands, while it
flees, and `run` goes on playing. The five snakes' poses are in ALL and SHOW for a run that wants them again (round 2: d5e4cb07).
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_lizards_scenario import A, CLEAR, D, FROZEN, G, LAT0, LON0, R, UP, camera, down  # noqa: E402
from make_lizards_scenario import IGUANA  # noqa: E402
from make_squamates_scenario import AWAY, DLON, EYE, HEAD, LAT, warmup  # noqa: E402

OUT = HERE.parents[2] / "tools" / "clientrig" / "scenarios" / "fauna2-snakes.yaml"
GOPHER, GARTER, BOA = (f"{R}{s}-adult-male" for s in ("gophersnake", "gartersnake", "rosyboa"))
CALIF, MOUNT = (f"{R}kingsnake-{s}-adult-male" for s in ("california", "mountain"))
WOLF = "game:wolf-eurasian-adult-male"
ALL = [("02-gopher", GOPHER, 9.5, None), ("03-garter", GARTER, 6, None), ("04-california", CALIF, 7.5, None),
       ("05-mountain", MOUNT, 6, None), ("06-boa", BOA, 5.5, None)]
SHOW = ("07-gopher-defend", GOPHER, 7.5, "defend")
IGU = ("11-iguana", IGUANA, 6.5, None)          # the desert iguana (lizards-f2.md) rides along
# pose: name, camera east and south of the animal, heading, pitch, drop from the hover, subjects (name, code, vertical field of view, task)
POSES = [("side", D, 0, 270, down(D, EYE), UP, [IGU]),
         ("34front", A, A, 315, down(D, EYE), UP, [IGU])]
TOP = (0.5, 0, 270, down(0.5, EYE + UP), 0)


def sel(code):
    return f"e[type={code},range=40,alive=true]"


def spawn(code, dx, dz, task):
    at = f"~{-dx:g} ~{-FROZEN:g} ~{-dz:g}"
    hold = f"/entity cmd {sel(code)} starttask {task} || /entity cmd {sel(code)} rmbh taskai" if task else f"/rw freeze {code} 96"
    return f"/entity spawnat {code} 1 {at} 0 || {hold} || /tp {sel(code)} {at}"


def shoot(name, cam, fov, animals):
    """animals: (code, offset east, offset south, task) from the middle of the plot; cam as in POSES."""
    dx, dz = cam[0], cam[1]
    L = ["- bot: cmd /entity remove e[range=60]", f"- bot: fov {fov:g}",
         f"- bot: cmd /rw tp {LAT0 - dz * LAT:.6f} {LON0 + dx * DLON:.6f} {AWAY}", "- sleep: 300",
         "- bot: cmdseq 40 " + " || ".join(spawn(c, dx - x, dz - z, t) for c, x, z, t in animals), "- sleep: 500"]
    L += [f"- bot: cmd /tp {sel(c)} ~{x - dx:g} ~{-FROZEN:g} ~{z - dz:g}" for c, x, z, _ in animals]
    L += camera(*cam)
    L += [f"- bot: cmd /entity locateg e[type={c},range=40]" for c, *_ in animals]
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
        for n, _, fov, _ in subjects:
            L += [f"- bot: fov {fov:g}", "- sleep: 200", f"- shot: snakes-{n}-{pose}-plate"]
        for n, code, fov, task in subjects:
            L += shoot(f"snakes-{n}-{pose}", cam, fov, [(code, 0, 0, task)])
            if task:
                L.append("- bot: anims " + code.split(":")[1].split("-")[0])
    # the slither from above. Shots come about 4 s apart, whatever the sleeps say; the two unequal sleeps keep them off the cycle's 0.6 s,
    # and the pictures' file times tell how far the wave went between them
    dx, dz = TOP[0], TOP[1]
    at = f"~{-dx:g} ~{-FROZEN:g} ~{-dz:g}"
    burst = " || ".join([f"/entity spawnat {WOLF} 1 ~{-dx:g} ~{-FROZEN:g} ~-3 0", f"/rw freeze {WOLF} 96", f"/entity spawnat {GOPHER} 1 {at} 0"]
                        + ["/weather setprecip -1"] * 3
                        + [f"/entity cmd {sel(GOPHER)} rmbh taskai", f"/rw freeze {GOPHER} 96", f"/entity remove e[type={WOLF},range=60]",
                           f"/tp {sel(GOPHER)} {at}"])
    L += ["# the slither: a gopher snake flees, its AI goes, the run stays", "- bot: cmd /time set 11:00", "- bot: cmd /entity remove e[range=60]",
          "- bot: fov 9.5"] + camera(*TOP)
    L += ["- shot: snakes-10-slither-plate", f"- bot: cmd /rw tp {LAT0 - dz * LAT:.6f} {LON0 + dx * DLON:.6f} {AWAY}", "- sleep: 300",
          "- bot: cmdseq 200 " + burst, "- sleep: 900", f"- bot: cmd /tp {sel(GOPHER)} {at}"] + camera(*TOP)
    L += [f"- bot: cmd /entity locateg e[type={GOPHER},range=40]", "- bot: anims gophersnake", "- shot: snakes-10-slither", "- sleep: 170",
          "- shot: snakes-10-slither-b", "- sleep: 230", "- shot: snakes-10-slither-c", "- bot: anims gophersnake"]
    head = HEAD[HEAD.index("- bot: closeguis"):]
    intro = ("# Fauna round 2, snakes, run 3: the desert iguana and the gopher snake's slither (docs/reviews/graphics/snakes-f2.md).\n"
             "# GENERATED by tools/assets/fauna/make_snakes_scenario.py (edit that). One sand plot on the beach south of Waldport, default Real World\n"
             "# world; per camera pose all plates first, then each animal spawned and held from 25 up and put back on its mark. Heading 270 looks\n"
             "# west; the animals face south. After the run: shotcheck.py and gradesheet.py.\n")
    return intro + head + "\n".join(CLEAR + warmup([GOPHER, IGUANA, WOLF]) + L) + "\n"


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    print("wrote", OUT)
