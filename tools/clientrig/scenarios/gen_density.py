"""Generates tools/clientrig/scenarios/density-*.yaml (the animal density measurement, docs/reviews/graphics/density/MEASURED.md).
    python tools/clientrig/scenarios/gen_density.py
Each site: pregenerate a 1 km2 disc (/rwprogen 18: 18-chunk radius, columns kept loaded), count every loaded entity
(/entity count; area = the disc), count within 128 blocks (the runtime spawner's reach), climate at the centre and 4 points
400 m out, optionally wait for the runtime refill (counts every 2.5 min), then an east-west transect of 11 stops 100 m apart
at ground level with /entity count e[range=48] at each (the player stands on the ground: creative without flying, dropped from y 230)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))

def head(rw):
    return ["- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 192", "- bot: cmd /time set 10:00"]

def site(name, rw, tp0, tp_step, refill, settle=3000, stopwait=None):
    """tp0(k) -> the tp bot line for a point k*100 m east of the centre; tp_step for the corners (dx, dz in m)"""
    L = [f"- note: SITE {name}", "- bot: " + tp0(0), "- bot: ready 64", f"- bot: wait {settle}"]
    L += ["- cmd: /wgen pos climate", "- note: CLIMATE centre above"]
    L += ["- cmd: /rwprogen 18 2000", "- {expect_log: '[rwprog] generated', timeout: 780}", f"- bot: wait {settle + 3000}"]
    L += ["- note: COUNT worldgen all loaded", "- cmd: /entity count", "- note: COUNT worldgen within 128", "- cmd: /entity count e[range=128]"]
    if rw:
        L += ["- cmd: /rw wildlife"]
    for dx, dz in [(400, 0), (-400, 0), (0, 400), (0, -400)]:
        L += [f"- note: CLIMATE corner {dx} {dz}", "- bot: " + tp_step(dx, dz), "- bot: wait 2500", "- cmd: /wgen pos climate"]
    L += ["- bot: " + tp0(0), f"- bot: wait {settle}", "- bot: mark centre"]
    if refill:
        for i in (1, 2):
            L += ["- sleep: 150000", f"- note: COUNT refill {i * 2.5} min within 128", "- cmd: /entity count e[range=128]"]
        L += ["- note: COUNT refill 5 min all loaded", "- cmd: /entity count"]
    L += [f"- note: TRANSECT {name}"]
    for k in range(-5, 6):
        L += [f"- note: STOP {k}", "- bot: " + tp0(k), f"- bot: wait {stopwait or settle + 3500}", "- bot: mark stop", "- cmd: /entity count e[range=48]"]
    return L

def write(fname, comment, L):
    with open(os.path.join(HERE, fname), "w", newline="\n") as f:
        f.write("# " + comment + "\n" + "\n".join(L) + "\n")

# Real World sites (lat/lon; 100 m east is 0.00126 degrees of longitude here)
def rw_site(name, lat, lon, refill):
    tp0 = lambda k: f"cmd /rw tp {lat} {lon + k * 0.00126:.5f} 6"
    tp_step = lambda dx, dz: f"cmd /rw tp {lat + dz / 111320:.5f} {lon + dx * 0.00126 / 100:.5f} 6"
    return site(name, True, tp0, tp_step, refill, stopwait=20000)  # 20 s a stop: the gamebird pass ticks every 3-6 s

write("density-rw-alsea.yaml", "Density measurement, Real World world: Alsea valley wet forest, with the runtime refill.",
      head(True) + rw_site("rw-alsea", 44.4170, -123.8600, True))
write("density-rw-willamette.yaml", "Density measurement, Real World world: Willamette Valley floor.",
      head(True) + rw_site("rw-willamette", 44.5650, -123.2300, False))

def van_site(name, cx, cz, refill):
    tp0 = lambda k: f"tp {cx + k * 100} 230 {cz}"
    tp_step = lambda dx, dz: f"tp {cx + dx} 230 {cz + dz}"
    return site(name, False, tp0, tp_step, refill, 6500)

write("density-vanilla-wet.yaml", "Density measurement, vanilla world (REALWORLD_RIG_PLAYSTYLE=surviveandbuild, realworld mod only): temperate wet forest, with the runtime refill.",
      head(False) + van_site("van-wetforest", 504000, 516000, True))
write("density-vanilla-open.yaml", "Density measurement, vanilla world (REALWORLD_RIG_PLAYSTYLE=surviveandbuild, realworld mod only): temperate open land.",
      head(False) + van_site("van-open", 516000, 516000, False))

# ---- second round (2026-12-16): an east-side dry site and a subalpine site, no refill wait ----
# Real World world over those places: queue with "realworldCenter: '43.7, -121.4', realworldRadiusKm: '100'" (default data folder: the
# rig reads the player's own data through its copy rules; if /rw tp refuses "outside this world" or cells are missing, the three-state
# sweep world "realworldCenter: '41.0,-121.5', realworldRadiusKm: '1000'" + a data folder as in birds-*-check.yaml is the fallback).
write("density-rw-eastdry.yaml", "Density measurement, Real World world: Fort Rock basin, sagebrush and juniper steppe, eastern Oregon (about 1300 m).",
      head(True) + rw_site("rw-eastdry", 43.3700, -121.0500, False))
write("density-rw-alpine.yaml", "Density measurement, Real World world: Todd Lake, Cascades crest near Mount Bachelor, Oregon (about 1900 m, subalpine).",
      head(True) + rw_site("rw-alpine", 44.0270, -121.6930, False))
# vanilla sites for the same two: coordinates set after density-vanilla-scan2.yaml (5-point site means), see MEASURED.md
import sys as _sys
VAN2 = {"vanilla-dry": None, "vanilla-alpine": None}
if os.path.exists(os.path.join(HERE, "density-vanilla-sites.txt")):
    for line in open(os.path.join(HERE, "density-vanilla-sites.txt")):
        n, x, z = line.split()
        write(f"density-{n}.yaml", f"Density measurement, vanilla world (REALWORLD_RIG_PLAYSTYLE=surviveandbuild, realworld mod only): {n} site.",
              head(False) + van_site("van-" + n.split("-")[1], int(x), int(z), False))
