"""Scenarios of the small rodents of fauna round 2, one sand plot each.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_treesquirrel_scenario.py [treesquirrel|treesquirrel-young|kangaroorat|flyingsquirrel]

Shots are grouped by camera pose: every subject's empty plate first (only the field of view changes), then each subject spawned and held
with the camera 25 up, put back on its mark, the camera set down on the same spot, the shot.
  * still: /rw freeze, the idle runs on (the hunched rest pose).
  * a task by its id (eat, wash): /entity cmd .. starttask <id>, then the AI taken off, which leaves the animation running.
  * FLEE: a frozen wolf to the north sets it running south; then the AI is taken off, which leaves the run animation on, and /rw freeze,
    which with no AI left only clears the controls: the body stands on its mark while the legs run. Three shots, at whatever frame it is.
  * fall: a long column let go high up before the glide shots. (Flying squirrel runs f2-1 to f2-4; f2-3 also had one
    driven off a platform by a wolf: 13 blocks down, 30 on. No scene has a `fall` now.)
  * run: one loose animal in a walled pen two blocks square under the camera; a frozen wolf outside keeps it running.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_squamates_scenario import AWAY, DLON, EYE, HEAD, LAT, locate, warmup  # noqa: E402

OUT = HERE.parents[2] / "tools" / "clientrig" / "scenarios"
R = "realworldassets:"
LAT0, LON0, G = 44.3712, -124.0925, 8
D, UP = 4.6, 2.5                 # the camera's level distance and its drop from the 3.5 hover: the eye EYE over the floor, 24 degrees down
FROZEN = AWAY - 0.5 - 0.3        # from the camera at the AWAY hover down to 0.3 over the floor
codes = lambda sp: tuple(f"{R}{sp}-{x}" for x in ("adult-male", "adult-female", "baby-male"))
MALE, FEMALE, YOUNG = codes("douglassquirrel")
K_MALE, K_FEMALE, K_YOUNG = codes("kangaroorat")
F_MALE, F_FEMALE, F_YOUNG = codes("flyingsquirrel")
HARE, WOLF = "game:hare-european-adult-male", "game:wolf-eurasian-adult-male"
CLEAR = ["- bot: cmd /weather set clearsky", "- bot: cmd /weather setev noevent", "- bot: cmd /weather setprecip -1"]
A = round(D / math.sqrt(2), 2)
PITCH = round(-math.degrees(math.atan2(EYE - 0.1, D)), 1)

# pose: name, camera east and south of the animal, heading; subjects (name, code, vertical field of view, task). The animals face south.
VIEW = {"side": (D, 0, 270), "34front": (A, A, 315), "front": (0, D, 0), "34rear": (A, -A, 225)}
SCENES = {
    "treesquirrel": dict(title="tree squirrels: the Douglas squirrel beside vanilla's hare", poses=[
        ("side", [("squirrel-01-hare", HARE, 13, None), ("squirrel-02-male", MALE, 5.4, None), ("squirrel-03-eating", MALE, 5.4, "eat"), ("squirrel-04-young", YOUNG, 4, None)]),
        ("34front", [("squirrel-01-hare", HARE, 13, None), ("squirrel-02-male", MALE, 5.4, None), ("squirrel-05-female", FEMALE, 5.4, None),
                     ("squirrel-03-eating", MALE, 5.4, "eat"), ("squirrel-04-young", YOUNG, 4, None)]),
        ("front", [("squirrel-02-male", MALE, 5.4, None)]),
        ("34rear", [("squirrel-02-male", MALE, 5.4, None)])]),
    "treesquirrel-young": dict(title="the young Douglas squirrel, round 2", doc="treesquirrel", poses=[
        ("side", [("squirrel-04-young", YOUNG, 4, None)]), ("34front", [("squirrel-04-young", YOUNG, 4, None)])]),
    "kangaroorat": dict(title="desert kangaroo rat, round 3: standing, and the bound held on the spot", poses=[
        ("side", [("krat-01-male", K_MALE, 5.4, None), ("krat-02-young", K_YOUNG, 4.2, None), ("krat-05-hop", K_MALE, 6.4, "FLEE"), ("krat-06-hop", K_MALE, 6.4, "FLEE")]),
        ("34front", [("krat-01-male", K_MALE, 5.4, None)])]),
    "flyingsquirrel": dict(title="northern flying squirrel, round 5: haunch and skin fold", poses=[
        ("side", [("flyer-01-male", F_MALE, 5.6, None), ("flyer-03-young", F_YOUNG, 4.2, None)]),
        ("34front", [("flyer-01-male", F_MALE, 5.6, None), ("flyer-03-young", F_YOUNG, 4.2, None)])]),
}


def tp(dx, dz, up):
    return f"- bot: cmd /rw tp {LAT0 - dz * LAT:.6f} {LON0 + dx * DLON:.6f} {up:g}"


def camera(dx, dz, heading):
    return [tp(dx, dz, 3.5), "- sleep: 1000", f"- bot: cmd /tp ~ ~-{UP:g} ~", "- sleep: 600", f"- bot: look {heading:g} {PITCH:g}", "- sleep: 500"]


def sel(code):
    return f"e[type={code},range=40,alive=true]"


def shoot(name, dx, dz, heading, code, fov, task):
    at = f"~{-dx:g} ~{-FROZEN:g} ~{-dz:g}"
    if task == "FLEE":
        fam_code = code.split(":")[1].split("-")[0]
        return ["- bot: cmd /entity remove e[range=60]", f"- bot: fov {fov:g}", tp(dx, dz, AWAY), "- sleep: 300",
                # it bolts at once and is done after two seconds (run f2-2 came too late: the task was over and it stood), so one burst does it all:
                # 0.8 s after the spawn (1.4 for the second animal) the AI goes, in full flight, and the run animation stays on; the weather lines
                # only take up time
                f"- bot: cmdseq 200 /entity spawnat {WOLF} 1 ~{-dx:g} ~{-FROZEN:g} ~{-dz - 3:g} 0 || /rw freeze {WOLF} 96 || /entity spawnat {code} 1 {at} 0"
                + " || /weather setprecip -1" * (6 if "-06-" in name else 3) + f" || /entity cmd {sel(code)} rmbh taskai || /rw freeze {code} 96 || /entity remove e[type={WOLF},range=60]"
                f" || /tp {sel(code)} {at}", "- sleep: 900",
                f"- bot: cmd /tp {sel(code)} {at}", *camera(dx, dz, heading), *locate(code, name), f"- bot: anims {fam_code}",
                f"- shot: {name}", "- sleep: 170", f"- shot: {name}-b", "- sleep: 230", f"- shot: {name}-c", f"- bot: anims {fam_code}"]
    hold = f"/entity cmd {sel(code)} starttask {task} || /entity cmd {sel(code)} rmbh taskai" if task else f"/rw freeze {code} 96"
    return ["- bot: cmd /entity remove e[range=60]", f"- bot: fov {fov:g}", tp(dx, dz, AWAY), "- sleep: 300",
            f"- bot: cmdseq 40 /entity spawnat {code} 1 {at} 0 || {hold} || /tp {sel(code)} {at}", "- sleep: 700", f"- bot: cmd /tp {sel(code)} {at}",
            *camera(dx, dz, heading), *locate(code, name), f"- bot: anims {code.split(':')[1].split('-')[0]}", f"- shot: {name}"]


def build(fam):
    c = SCENES[fam]
    L = [tp(0, 0, 3.5), "- sleep: 1000", "- bot: slot 0", f"- bot: cmd /we select ~{-G} ~-6 ~{-G} ~{G} ~-5 ~{G}", "- bot: cmd /we fill", "- bot: slot 1",
         f"- bot: cmd /we select ~{-G} ~-4 ~{-G} ~{G} ~-4 ~{G}", "- bot: cmd /we fill",
         f"- bot: cmd /we select ~{-G} ~-3 ~{-G} ~{G} ~6 ~{G}", "- bot: cmd /we delete", "- bot: cmd /we clear"]
    used = []
    for pose, subjects in c["poses"]:
        dx, dz, heading = VIEW[pose]
        L += [f"# pose {pose}: the plates, then each animal", "- bot: cmd /time set 11:00", "- bot: cmd /time stop",
              "- bot: cmd /entity remove e[range=60]"] + camera(dx, dz, heading)
        for n, _, fov, _ in subjects:
            L += [f"- bot: fov {fov:g}", "- sleep: 200", f"- shot: {n}-{pose}-plate"]
        for n, code, fov, task in subjects:
            L += shoot(f"{n}-{pose}", dx, dz, heading, code, fov, task)
            used += [WOLF, code] if task == "FLEE" else [code]
    if c.get("run"):
        name, code = c["run"]
        fam_code = code.split(":")[1].split("-")[0]
        # walls of sand (slot 1) round 2 x 2 blocks, 2 high (it steps up 1 block); the wolf stands outside, two blocks from the wall
        L += ["# the run: one animal loose in a pen under the camera, a frozen wolf outside", "- bot: cmd /time set 11:00",
              "- bot: cmd /entity remove e[range=60]", tp(0, 0, 3.5), "- sleep: 800", "- bot: slot 1", "- bot: cmd /we select ~-2 ~-3 ~-2 ~1 ~-2 ~1",
              "- bot: cmd /we fill", "- bot: cmd /we select ~-1 ~-3 ~-1 ~0 ~-2 ~0", "- bot: cmd /we delete", "- bot: cmd /we clear", "- bot: fov 24",
              "- bot: look 270 -80", "- sleep: 400", f"- shot: {name}-plate",
              f"- bot: cmdseq 40 /entity spawnat {WOLF} 1 ~3.5 ~-2.9 ~0 0 || /rw freeze {WOLF} 96 || /entity spawnat {code} 1 ~0 ~-2.9 ~0 90", "- sleep: 900",
              f"- bot: anims {fam_code}"]
        for x in "abc":
            L += [f"- shot: {name}-{x}", "- sleep: 170"]
        L += [f"- bot: anims {fam_code}", f"- bot: cmd /entity locateg {sel(code)}"]
        used += [WOLF, code]
    if c.get("fall"):
        name, code = c["fall"]
        fam_code = code.split(":")[1].split("-")[0]
        clear = "- bot: cmd /entity remove e[range=90]"
        # a shot is taken 10 to 17 seconds after its column is let go (the bot sets the weather first; runs f2-1 and f2-2 looked at empty sky):
        # at 6.5 blocks a second those 40 to 93 blocks up pass the camera from second 6 to 17, so close together that one is always in view
        dx = dz = 1.27                                                     # 1.8 blocks off, looking 45 degrees up: 2.5 to the animal
        L += ["# the glide from close below: a long column let go high over the camera", "- bot: cmd /time set 11:00", clear, tp(dx, dz, 20), "- sleep: 1200",
              "- bot: fov 42", "- bot: look 315 45", "- sleep: 300",
              "- bot: cmdseq 40 " + " || ".join(f"/entity spawnat {code} 1 ~{-dx:g} ~{40 + 1.2 * i:g} ~{-dz:g} 0" for i in range(45)), "- sleep: 300"]
        for x in "ab":
            L += [f"- shot: {name}-below-{x}", f"- bot: anims {fam_code}"]
        L += [clear]
        used += [code]
    intro = (f"# Fauna round 2, {c['title']} (docs/reviews/graphics/{c.get('doc', fam)}-f2.md).\n"
             f"# GENERATED by tools/assets/fauna/make_treesquirrel_scenario.py {fam} (edit that; it says how each shot works). One sand plot on the\n"
             "# beach south of Waldport, default Real World world. The animals face south. After the run: shotcheck.py, gradesheet.py.\n")
    return intro + HEAD[HEAD.index("- bot: closeguis"):] + "\n".join(CLEAR + warmup(used) + L) + "\n"


if __name__ == "__main__":
    for fam_ in sys.argv[1:] or ["treesquirrel"]:
        (OUT / f"fauna2-{fam_}.yaml").write_text(build(fam_), encoding="utf-8")
        print("wrote", OUT / f"fauna2-{fam_}.yaml")
