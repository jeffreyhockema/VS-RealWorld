"""The pinniped rig scenarios, round 2 (docs/reviews/graphics/pinnipeds-r2.md): by default three runs under the rig's time limit,
tools/clientrig/scenarios/fauna-pinnipeds-plates-a.yaml, -plates-b.yaml (the open plots) and -water.yaml (the float check, then dusk);
--trial writes fauna-pinnipeds-trial.yaml, --only/--no-dusk/--no-water/--out one custom file (fauna-pinnipeds.yaml).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_pinniped_scenario.py [--only harborseal,stellersealion] [--no-dusk] [--no-water]

The shot template's plate pattern (tools/clientrig/scenarios/_fauna-shot-template.yaml), adapted from fauna_pens.open_plots (copied,
not edited: that file is shared): one open plot per species on the beach south of Waldport, levelled once (granite under a sand
top, cleared 6 up); on it the bull, the cow and the pup in turn. Per camera pose: every entity within 60 killed, the camera put at
a fixed offset from the plot centre at the 3.5 hover, the air over the centre WorldEdit-deleted (takes the dead with it), the
camera dropped 2.5 (eye about 2.6 over the floor), a fixed look, the plate (empty), the animal spawned 0.3 over the camera's feet at
the centre and its AI removed 0.15 s later in one ShotBot cmdseq step, the shot 0.9 s after.

Poses: side (camera due east looking west: spawned animals face south), three-quarter front (south-east looking north-west), front
(due south looking north). Then dusk (18:45) side shots of the adults on the same plots, then side shots in the tidal channel
beside the beach (44.3711, the haul-out spot of the older pinniped runs: shallow water), camera hovering without the drop.
After the run: tools/clientrig/shotcheck.py <out>, then tools/clientrig/gradesheet.py <out> [--prev <older out>].
"""
import argparse
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / "tools" / "clientrig" / "scenarios" / "fauna-pinnipeds.yaml"
TRIAL_OUT = REPO / "tools" / "clientrig" / "scenarios" / "fauna-pinnipeds-trial.yaml"
LAT_PER_BLOCK = 1 / 111000.0
R = "realworldassets:pinniped-"
# run 40444: the plot at 44.3706 (the mammals-open plot) came out as a pit under higher sand with the camera about two blocks too
# high (every harbor seal shot and the bear at the bottom edge or hidden); the plots now start one step south of it
LAT0, LON0, STEP, FLAT = 44.3706 - 24 / 111000.0, -124.0925, 24, 10
# EYE: the real eye height over the plate floor (new-mustelids, commit 481b527e: 2.29, not 2.6; subjects sat 0.31 high in frame)
CAM_H, DROP, EYE = 3.5, 2.5, 2.29
# the brief's shy-animal freeze (4ae77a47, make_lagomorphs_scenario.plots): spawned and frozen with the camera AWAY up, then the
# camera set back with the same /rw tp and drop (run 55093: all three pups' 34front shots empty or moved despite the 150 ms freeze)
AWAY = 25
# r2-7 (brief ddac0f71: the 3 s wait after a drop is not needed): about 0.6 s again
DROP_WAIT = 600
PLATES_OUT = REPO / "tools" / "clientrig" / "scenarios" / "fauna-pinnipeds-plates-{}.yaml"
WATER_OUT = REPO / "tools" / "clientrig" / "scenarios" / "fauna-pinnipeds-water.yaml"

# species: [(form, d, fov, mid)]: camera distance in blocks, fov, the height of the animal's middle (pitch aim)
SUBJECTS = {
    "harborseal": [("male", 4.5, 26, 0.3), ("female", 4.2, 26, 0.28), ("pup", 3.4, 22, 0.18)],
    # (run 40444: the California pup had scooted to the frame's left edge before its AI came off: the pups a little further off)
    "californiasealion": [("male", 5.5, 30, 0.6), ("female", 4.6, 28, 0.45), ("pup", 3.6, 24, 0.25)],
    "stellersealion": [("male", 6.5, 30, 0.7), ("female", 5.8, 30, 0.6), ("pup", 3.8, 24, 0.3)],
    "elephantseal": [("male", 9.0, 32, 0.5), ("female", 7.0, 30, 0.4), ("pup", 3.6, 24, 0.2)],
}
BEAR = ("bear-yardstick", "game:bear-brown-adult-male", 7.5, 32, 0.8)   # vanilla scale and light yardstick (side only)
# afloat: the tidal channel at 44.3711 is dry sand in the rig world (runs 40444, 5097: the "water" shots showed the animals lying
# on sand; new-otters run 65402): a pool 11 x 11 and 2 deep dug in its own levelled plot after the species' plots, filled with
# still water (WorldEdit fill from hotbar slot 2, /setblock over the middle as a backstop)
POOL_R, WATER_BLOCK = 5, "game:water-still-7"
# r2-5: the pool 3 deep over a sand floor (light, as the otters' deep pool), the float check's shots at +3 s and +7 s
POOL_Y, FLOAT_SHOTS = (-6, -5, -4), (3, 7)
# (run 50479: at 5.0 and 5.5 the harbor seal's and the cow's camera stood in the pool (radius 5) and shot from under water: 6.5
# and 7.0 now, the lens a step narrower)
WATER_SUBJECTS = [("harborseal", "male", 6.5, 24), ("californiasealion", "female", 7.0, 26), ("stellersealion", "male", 7.0, 32),
                  ("elephantseal", "female", 8.0, 32)]


def dlon(lat):
    return 1 / (111320.0 * math.cos(math.radians(lat)))


def poses(d, mid, which=("side", "34front", "front")):
    p = round(-math.degrees(math.atan2(EYE - mid, d)), 1)
    a = round(d / math.sqrt(2), 2)
    f = round(d * 0.85, 2)
    allp = {"side": (d, 0, 270, p), "34front": (a, a, 315, p),
            "front": (0, f, 0, round(-math.degrees(math.atan2(EYE - mid, f)), 1))}
    return [(k, *allp[k]) for k in which]


# the proven freeze (otters r7, lagomorphs batch 8; coordinator after run 21673's p21-front, the cow found under the camera:
# removing the AI does not stop a walk already started): stoptask on every moving task (by id; the unnamed ones by code), then
# `rmbh taskai`, then stopanim on the moving animations, in 40 ms cmdseq steps
# r2-7 (brief ddac0f71: a cmdseq step takes about 270 ms in game): the tasks by id, the two without an id by code, no more
# (the old "wander" and "fleeentity" codes were the id'd tasks again); the wait after the spawn covers every step
MOVING_TASKS = ("fleeland", "fleeswim", "tosea", "haulout", "wanderswim", "wanderland", "stayclosetoentity", "seekentity")
STEP_MS = 270
MOVING_ANIMS = ("walk", "run", "swim", "swimfast")
# (on land the swimming tasks and animations never run: the land freeze skips them, four steps fewer)
LAND_TASKS = tuple(t for t in MOVING_TASKS if t not in ("fleeswim", "wanderswim"))
LAND_ANIMS = ("walk", "run")


def freeze(sel, tasks=LAND_TASKS, anims=LAND_ANIMS):
    return "".join(f" || {sel} stoptask {t}" for t in tasks) + f" || {sel} rmbh taskai" + "".join(
        f" || {sel} stopanim {a}" for a in anims)


def pose_steps(lat, lon, shot, code, dx, dz, heading, pitch, purge=4, drop=True, spawn_dy=0.3, settle=False, time="11:00"):
    # the time set again before every pose (lagomorphs run 22095: "resuming game calendar" undoes /time stop mid-run)
    # the subjects removed (no corpse) BEFORE the kill: kill leaves corpses (run 40444: floating in the channel shots; run 55093:
    # lying in the pool, which the purge over the water does not reach), and `/entity remove` takes the living only
    # (`/entity cmd ... remove` is no subcommand, run 5097)
    L = [f"- bot: cmd /time set {time}", "- bot: cmd /time stop",
         "- bot: cmd /entity remove e[type=*pinniped*,range=60]", "- bot: cmd /entity remove e[type=*bear*,range=60]"]
    if settle:   # the pool: every pinniped code removed one by one too (the coordinator, after run 55093: corpses in the pool)
        L += [f"- bot: cmd /entity remove e[type={R}{sp}-{form},range=60]" for sp in SUBJECTS for form, *_ in SUBJECTS[sp]]
    L += ["- sleep: 300", "- bot: cmd /entity cmd e[range=60] kill"]
    ctp = f"- bot: cmd /rw tp {lat - dz * LAT_PER_BLOCK:.6f} {lon + dx * dlon(lat):.6f}"
    L += ["- sleep: 300",
         f"- bot: cmd /rw tp {lat - dz * LAT_PER_BLOCK:.6f} {lon + dx * dlon(lat):.6f} {CAM_H:g}", "- sleep: 1000"]
    if purge:
        L += [f"- bot: cmd /we select ~{-dx - purge:g} ~-3 ~{-dz - purge:g} ~{-dx + purge:g} ~0 ~{-dz + purge:g}",
              "- bot: cmd /we delete", "- bot: cmd /we clear", "- sleep: 300"]
    if drop:   # (r2-6 waited 3 s after every drop; the brief, ddac0f71: about 0.6 s is enough)
        L += [f"- bot: cmd /tp ~ ~{-DROP:g} ~", f"- sleep: {DROP_WAIT}"]
    if settle:   # the float check: the same plate under both shot names (shotcheck pairs each shot with its own plate)
        L += [f"- bot: look {heading:g} {pitch:g}", "- sleep: 500"] + [f"- shot: {shot.format(t=t)}-plate" for t in FLOAT_SHOTS]
    else:
        L += [f"- bot: look {heading:g} {pitch:g}", "- sleep: 500", f"- shot: {shot}-plate"]
    if settle:   # afloat: dropped into the pool, frozen at once (run 35521: with 1.5 s of AI they swam to the pool's edge, out
        #          of frame or far off), then left 1.5 s to sink or float; the pinnipeds sink to the floor until floatatsurface
        # r2-5 float check (floatatsurface, otters run 52257's proof): spawned just over the pool floor with its AI off at once,
        # shot at +3 s and +7 s: pass = at the surface in both, riding low, the same height
        L += [f"- bot: cmdseq 150 /entity spawnat {code} 1 ~{-dx:g} ~{spawn_dy:g} ~{-dz:g} 0"
              f" || /entity cmd e[type={code},range=20,alive=true] rmbh taskai"]
        t0 = 0
        for t in FLOAT_SHOTS:
            L += [f"- sleep: {(t - t0) * 1000}", f"- shot: {shot.format(t=t)}"]
            t0 = t
        return L
    # the floor top sits 3 under the 3.5 hover's feet, so AWAY - 0.5 under the AWAY hover; the animal spawns 0.8 over it
    L += [ctp + f" {AWAY}", "- sleep: 200", f"- bot: cmdseq 40 /entity spawnat {code} 1 ~{-dx:g} ~{-(AWAY - 0.5) + 0.8:g} ~{-dz:g} 0"
          + freeze(f"/entity cmd e[type={code},range=40,alive=true]"),
          f"- sleep: {300 + STEP_MS * (2 + len(LAND_TASKS) + len(LAND_ANIMS))}", ctp + f" {CAM_H:g}", "- sleep: 1000"]
    if drop:
        L += [f"- bot: cmd /tp ~ ~{-DROP:g} ~", f"- sleep: {DROP_WAIT}"]
    L += [f"- bot: look {heading:g} {pitch:g}", "- sleep: 500", f"- shot: {shot}"]
    return L


# r2-7 (coordinator on run 50626: two empty frames and three off-frame or tiny; brief: aim with locateg or orbit after the far
# freeze; make_lagomorphs_scenario.plots' proven pattern): the far freeze over the plot centre, the position into chat.txt, then
# ShotBot's orbit puts the camera d blocks from the frozen animal at the pose's angle round from its nose (90 side, 45 the
# three-quarter front, 0 front), its feet ORBIT_H over the animal's (the eye at EYE over the floor, as before), and aims on it;
# the shot, the animal removed (no corpse) and the plate from the same camera
ORBIT_ANG = {"side": 90, "34front": 45, "front": 0}
ORBIT_H = round(EYE - 1.62, 2)


def land_steps(lat, lon, shot, code, d, pose, time="11:00", purge=4):
    ctp = f"- bot: cmd /rw tp {lat:.6f} {lon:.6f}"
    sel = f"e[type={code},range=40,alive=true]"
    path = code.split(":")[1]
    return [f"- bot: cmd /time set {time}", "- bot: cmd /time stop",
            "- bot: cmd /entity remove e[type=*pinniped*,range=60]", "- bot: cmd /entity remove e[type=*bear*,range=60]",
            "- sleep: 300", "- bot: cmd /entity cmd e[range=60] kill", "- sleep: 600",
            ctp + f" {CAM_H:g}", "- sleep: 800",
            f"- bot: cmd /we select ~{-purge} ~-3 ~{-purge} ~{purge} ~0 ~{purge}", "- bot: cmd /we delete", "- bot: cmd /we clear",
            "- sleep: 300", ctp + f" {AWAY}", "- sleep: 200",
            f"- bot: cmdseq 40 /entity spawnat {code} 1 ~0 ~{-(AWAY - 0.5) + 0.8:g} ~0 0" + freeze(f"/entity cmd {sel}"),
            "- sleep: 1500", f"- bot: cmd /entity locateg e[type={code},range=40]",
            f"- bot: orbit {path} {d:g} {ORBIT_ANG[pose]} {ORBIT_H:g}", "- sleep: 600", f"- shot: {shot}",
            f"- bot: cmd /entity remove {sel}", "- sleep: 700", f"- shot: {shot}-plate"]


def level(lat, lon, fov):
    g = FLAT
    return [f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} {CAM_H:g}", "- sleep: 1000",
            "- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-6 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
            "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
            f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~6 ~{g}", "- bot: cmd /we delete", "- bot: cmd /we clear",
            f"- bot: fov {fov}"]


def build(only=None, dusk=True, water=True, forms_only=None, bear=True, plates=True):
    L = [
        "# GENERATED by tools/assets/fauna/make_pinniped_scenario.py (edit that, not this file). Pinnipeds round 2: every form of",
        "# the harbor seal, California and Steller sea lions and northern elephant seal on open beach plots south of Waldport (side,",
        "# three-quarter front, front), the vanilla brown bear for scale, dusk side shots, then side shots afloat in a dug pool.",
        "# Plate pattern (_fauna-shot-template.yaml). After the run: shotcheck.py, gradesheet.py. Default Real World world.",
        "- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 64",
        "- bot: cmd /time setmonth jul", "- bot: cmd /time set 11:00", "- bot: cmd /time stop", "- bot: cmd /weather acp 0", "- bot: cmd /weather set clearsky",
        "- expect_no_startup_issues:",
        '  known: vanilla logs "RebuildLandClaimPartitions, but RegionSize is 0" at every client start, in every scenario',
        "- expect_no_log: Exception", "- expect_no_log: Missing mapping for texture", "- expect_no_log: could not be read",
        "- expect_no_log: Could not find shape", "- expect_no_log: No texture", "- expect_no_log: not found (defined in Shape",
        "# the floor blocks WorldEdit fills from: granite in hotbar slot 0, sand in slot 1",
        "- cmd: /giveblock game:rock-granite 1", "- cmd: /giveblock game:sand-sandstone 1",
        f"- cmd: /giveblock {WATER_BLOCK} 1",
        # the start at 3.5 (hovering): run 5097 started at 2, whose ClearArrival later dropped the hovering player onto plot 1's ground
        # (feet 114 > 110.5) before its levelling, so plot 1 was dug four blocks too deep
        f"- cmd: /rw tp {LAT0} {LON0} 3.5", "- bot: ready 64", "- sleep: 3000",
        # a throwaway spawn first (481b527e: the first subject of a run often never shows; run 40444 lost the bear)
        f"- bot: cmd /entity spawnat {R}harborseal-female 1 ~4 ~1 ~4 0", "- sleep: 1500",
    ]
    plots = {}
    species = [s for s in SUBJECTS if not only or s in only]
    P_, D_, W_ = [], [], []
    for i, sp in enumerate(species):
        lat = LAT0 - i * STEP * LAT_PER_BLOCK
        plots[sp] = lat
        forms = SUBJECTS[sp]
        # (the water-only file needs no species plots; the dusk-only file shoots every species on the first plot)
        if plates or (dusk and i == 0):
            L += [f"# ---- plot {i + 1}: {sp}"] + level(lat, LON0, forms[0][2])
        if not plates:
            continue
        n = list(SUBJECTS).index(sp)   # shot names as in the full run (gradesheet --prev pairs them by name)
        if i == 0 and bear:   # the vanilla yardstick on the first plot
            name, code, d, fov, mid = BEAR
            L += [f"- bot: fov {fov}"]
            L += land_steps(lat, LON0, f"p00-{name}-side", code, d, "side")
        for j, (form, d, fov, mid) in enumerate(forms):
            if forms_only and f"{sp}-{form}" not in forms_only:
                continue
            L += [f"# {sp} {form}", f"- bot: fov {fov}"]
            which = ("side", "34front") if form == "pup" else ("side", "34front", "front")
            for k in which:
                L += land_steps(lat, LON0, f"p{n + 1}{j}-{sp}-{form}-{k}", f"{R}{sp}-{form}", d, k)
    if dusk:
        D_ += ["# ---- dusk: the adults' side shots again on the same plots", "- bot: cmd /time set 18:45", "- sleep: 1500"]
        for i, sp in enumerate(species):
            for j, (form, d, fov, mid) in enumerate(SUBJECTS[sp][:2]):
                # (run 21673: d20 and d31 at the frame's left edge, the subject drifting after the freeze: a lens 6 deg wider)
                D_ += [f"- bot: fov {fov + 6}"]
                D_ += land_steps(plots[sp] if plates else plots[species[0]], LON0, f"d{i + 1}{j}-{sp}-{form}-dusk-side",
                                 f"{R}{sp}-{form}", d, "side", time="18:45")
        D_ += ["- bot: cmd /time set 11:00", "- sleep: 1500"]
    if water:
        # the camera hovers 3.5 over the channel (no drop: no levelled floor here), the animal spawned 2 under it and falls in
        lat, lon, r = LAT0 - len(SUBJECTS) * STEP * LAT_PER_BLOCK, LON0, POOL_R
        W_ += ["# ---- afloat: a pool on its own plot, side shots"] + level(lat, LON0, 30)
        if bear and not plates:   # r2-7: the yardstick on the pool's plot before the pool is dug (the plates files are full)
            name, code, d, fov, mid = BEAR
            W_ += [f"- bot: fov {fov}"]
            W_ += land_steps(lat, LON0, f"p00-{name}-side", code, d, "side")
            W_ += ["- bot: fov 30"]
        lo, hi = POOL_Y[0], POOL_Y[-1]
        W_ += [f"- bot: cmd /we select ~{-r} ~{lo - 1} ~{-r} ~{r} ~{lo - 1} ~{r}", "- bot: slot 1", "- bot: cmd /we fill",
              f"- bot: cmd /we select ~{-r} ~{lo} ~{-r} ~{r} ~{hi} ~{r}", "- bot: cmd /we delete",
              "- bot: slot 2", "- bot: cmd /we fill", "- bot: cmd /we clear", "- bot: slot 0"]
        W_ += [f"- bot: cmd /setblock {WATER_BLOCK} ~{x} ~{y} ~{z}" for y in POOL_Y for x in (-1, 0, 1) for z in (-1, 0, 1)]
        W_ += ["- sleep: 1500"]
        for i, (sp, form, d, fov) in enumerate(WATER_SUBJECTS):
            if only and sp not in only:
                continue
            # aimed at the surface (0.125 under the floor top); spawned 0.2 over the pool floor (the camera's feet 0.5 over the
            # floor top after the drop, the pool floor 3 under that)
            p = round(-math.degrees(math.atan2(EYE + 0.125, d)), 1)
            W_ += [f"- bot: fov {fov}"]
            W_ += pose_steps(lat, lon, f"w{i + 1}-{sp}-{form}-float{{t}}s-side", f"{R}{sp}-{form}", d, 0, 270, p, purge=4, settle=True,
                            spawn_dy=POOL_Y[0] + 0.2 + DROP)
    # r2-6 (run 21673 hit the rig's 28 min limit at step 1226): two runs; the water one shoots the float check first, then dusk
    L += (P_ + D_ + W_) if plates else (W_ + D_)
    L += ["- cmd: /entity count", "- expect_no_log: Exception"]
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--no-dusk", action="store_true")
    ap.add_argument("--no-water", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--trial", action="store_true", help="r2-4 trial: the California cow and the elephant bull only, side, 34front"
                    " and front, no bear, dusk or pool (fauna-pinnipeds-trial.yaml)")
    a = ap.parse_args()
    if a.trial:
        L = build({"californiasealion", "elephantseal"}, False, False, {"californiasealion-female", "elephantseal-male"}, bear=False)
        a.out = a.out or str(TRIAL_OUT)
    elif a.only or a.no_dusk or a.no_water or a.out:
        L = build(set(a.only.split(",")) if a.only else None, not a.no_dusk, not a.no_water)
    else:   # r2-6: the default, two runs (run 21673 hit the rig's 28 min limit): the plates, and the water (float check) + dusk
        # (scenariocheck estimated the plates alone at 30 min: two plates runs, the bear with the seals and California sea lions)
        # r2-7 (rig c32ecbea recalibrated scenariocheck, which now prints rig time; the coordinator: keep each file under 20 min):
        # plates-a the bear, the harbor seals and the California sea lions (16.0), plates-b the Steller sea lions and the
        # elephant seals (15.4), water the float check then dusk (15.2)
        pl = lambda k: PLATES_OUT.parent / PLATES_OUT.name.format(k)
        runs = ((pl("a"), build({"harborseal", "californiasealion"}, dusk=False, water=False)),
                (pl("b"), build({"stellersealion", "elephantseal"}, dusk=False, water=False, bear=False)),
                (WATER_OUT, build(bear=False, plates=False)))
        for out, L in runs:
            out.write_text("\n".join(L) + "\n", encoding="utf-8")
            print(f"wrote {out}: {sum(1 for x in L if x.startswith('- shot:') and not x.endswith('-plate'))} shots")
        return
    a.out = a.out or str(OUT)
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {a.out}: {sum(1 for x in L if x.startswith('- shot:') and not x.endswith('-plate'))} shots")


if __name__ == "__main__":
    main()
