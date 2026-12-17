"""Writes tools/clientrig/scenarios/style-plants.yaml: the marsh, dune and wildflower plants of the Asset Pack, each beside its closest
vanilla plant (vanilla on the left), group shots, a close-up per pair, a wide frame and a lineup of the reeds. Like make_stylescenario.py
the stage is built in the air over the open pumice plain (nothing natural near the camera), a soil cell under every plant.
Run: tools/.venv/Scripts/python.exe tools/assets/understory/make_stylescenario_plants.py"""
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
G = "game:"
R = "realworldassets:"
pairs = {
    "reeds": [(G + "tallplant-tule-land-normal-free", R + "tallplant-tule-land-normal-free"),
              (G + "tallplant-tule-land-normal-free", R + "tallplant-rush-land-normal-free"),
              (G + "tallplant-brownsedge-land-normal-free", R + "tallplant-sedge-land-normal-free")],
    "beachgrass": [(G + "tallgrass-short-free", R + "grass-beachgrass-short"), (G + "tallgrass-medium-free", R + "grass-beachgrass-medium"),
                   (G + "tallgrass-tall-free", R + "grass-beachgrass-tall")],
    "low": [(G + "flower-horsetail-free", R + "pickleweed"), (G + "flower-lilyofthevalley-free", R + "flower-skunkcabbage"),
            (G + "fruitingbush-wild-blueberry-free", R + "fruitingbush-wild-evergreenhuckleberry")],
    "flowers": [(G + "flower-goldenpoppy-free", R + "wildflower-balsamroot"), (G + "flower-lupine-blue-free", R + "wildflower-lupine"),
                (G + "flower-orangemallow-free", R + "wildflower-paintbrush"), (G + "flower-catmint-free", R + "wildflower-fireweed")],
}
L = ["# Style pass: our marsh, dune and wildflower plants beside vanilla's (made by tools/assets/understory/make_stylescenario_plants.py).",
     "- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 64", "- bot: cmd /time setmonth jul", "- bot: cmd /time set 11:00",
     "- bot: cmd /weather setprecip 0", "- bot: cmd /rw tp 43.0360 -122.1270 40", "- bot: ready 64", "- bot: wait 3000"]
placed = []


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
x = -12
for prs in pairs.values():
    for v, o in prs:
        put(v, x, -10); put(o, x + 1, -10)
        x += 3
L += ["- bot: wait 1000", "- bot: look 0 -2", "- shot: w-all"]
clear()
for k, code in enumerate((G + "tallplant-tule-land-normal-free", R + "tallplant-tule-land-normal-free", R + "tallplant-rush-land-normal-free",
                          G + "tallplant-brownsedge-land-normal-free", R + "tallplant-sedge-land-normal-free")):
    put(code, -4 + k * 2, -5)
L += ["- bot: wait 1000", "- bot: look 0 -4", "- shot: g-reedline"]
clear()
with open(os.path.join(ROOT, "tools", "clientrig", "scenarios", "style-plants.yaml"), "w", newline="") as f:
    f.write(chr(10).join(L) + chr(10))
