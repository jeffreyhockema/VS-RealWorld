"""Writes tools/clientrig/scenarios/style-understory.yaml: our understory plants in a row, each beside its closest vanilla plant
(vanilla on the left), group shots from eye height 4-5 m back, a close-up per pair, and forest-floor views.
Run: tools/.venv/Scripts/python.exe tools/assets/understory/make_stylescenario.py"""
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
G = "game:"
R = "realworldassets:"
pairs = {
    "ferns": [(G + "tallfern", R + "fern-swordfern"), (G + "fern-eaglefern", R + "fern-brackenfern")],
    "berries": [(G + "fruitingbush-wild-blueberry-free", R + "fruitingbush-wild-salal"),
                (G + "fruitingbush-wild-blueberry-free", R + "fruitingbush-wild-huckleberry"),
                (G + "fruitingbush-wild-raspberry-free", R + "fruitingbush-wild-salmonberry")],
    "berries2": [(G + "fruitingbush-wild-raspberry-free", R + "fruitingbush-wild-thimbleberry"),
                 (G + "fruitingbush-wild-blueberry-free", R + "fruitingbush-wild-oregongrape")],
    "grass": [(G + "tallgrass-medium-free", R + "grass-bunchgrass-medium"), (G + "tallgrass-short-free", R + "grass-cheatgrass-short"),
              (G + "flower-bluebell-free", R + "flower-camas"), (G + "flower-lilyofthevalley-free", R + "flower-trillium")],
}
# Pass 2: the stage is built in the air (the player flies 40 m above the ground, nothing natural can be near the camera), with a
# soil cell under every plant. Close-ups from 3 blocks, group shots from 5, one wide frame, a lineup of our shrubs.
L = ["# Style pass: our understory plants beside vanilla's (made by tools/assets/understory/make_stylescenario.py).",
     "- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 64", "- bot: cmd /time setmonth jul", "- bot: cmd /time set 11:00",
     "- bot: cmd /weather setprecip 0", "- bot: cmd /rw tp 44.3815 -123.5955 40", "- bot: ready 64", "- bot: wait 3000"]
placed = []
SH = ["sagebrush", "bitterbrush", "rabbitbrush", "manzanita", "rhododendron", "oceanspray", "snowberry", "scotchbroom", "ceanothus", "devilsclub"]


def put(code, x, z):
    L.append(f"- bot: cmd /setblock game:soil-medium-normal ~{x} ~-1 ~{z}")
    L.append(f"- bot: cmd /setblock {code} ~{x} ~ ~{z}")
    placed.append((x, z))


def clear():
    for x, z in placed:
        L.append(f"- bot: cmd /setblock game:air ~{x} ~ ~{z}")
    placed.clear()


for name, prs in pairs.items():
    x = -len(prs) * 2 + 0.5
    for v, o in prs:
        put(v, int(x), -5); put(o, int(x) + 1, -5)
        x += 4
    L += ["- bot: wait 1000", "- bot: look 0 -4", f"- shot: g-{name}"]
    clear()
for name, prs in pairs.items():
    for v, o in prs:
        short = o.split(":")[1]
        put(v, -1, -3); put(o, 1, -3)
        L += ["- bot: wait 800", "- bot: look 0 -4", f"- shot: c-{short}"]
        clear()
# one wide frame: every pair in a row, 9 blocks out
x = -8
for prs in pairs.values():
    for v, o in prs:
        put(v, x, -9); put(o, x + 1, -9)
        x += 3
L += ["- bot: wait 1000", "- bot: look 0 -2", "- shot: w-all"]
clear()
# the four ferns side by side (vanilla tallfern, our sword fern, vanilla eagle fern, our bracken), 4 blocks out
for k, code in enumerate((G + "tallfern", R + "fern-swordfern", G + "fern-eaglefern", R + "fern-brackenfern")):
    put(code, -3 + k * 2, -4)
L += ["- bot: wait 1000", "- bot: look 0 -4", "- shot: g-fern4"]
clear()
# our shrubs in two rows, to see which reads as big flat leaf plates (the forest-floor frames showed some)
for k, n in enumerate(SH):
    put(R + "shrub-" + n, -5 + (k % 5) * 2, -4 if k < 5 else -8)
L += ["- bot: wait 1000", "- bot: look 0 -4", "- shot: s-shrubs"]
clear()
L += ["# natural forest floor, eye height, not inside the plants (three spots)"]
for i, (la, lo) in enumerate(((44.4165, -123.8265),)):
    L += [f"- bot: cmd /rw tp {la} {lo} 1", "- bot: ready 64", "- bot: wait 2500", "- bot: look 60 -8", f"- shot: f-floor-{i}a", "- bot: look 200 -8", f"- shot: f-floor-{i}b"]
with open(os.path.join(ROOT, "tools", "clientrig", "scenarios", "style-understory.yaml"), "w", newline="") as f:
    f.write(chr(10).join(L) + chr(10))
