"""Writes the equids round-2 rig scenarios (docs/reviews/graphics/equids-r2.md), on the shot template's plate pattern
(fauna_pens.open_plots: open levelled plots, a fixed camera per pose, a plate, a fresh spawn, the AI removed, the shot).

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_equid_scenario.py [mods|ours|all]

  mods  tools/clientrig/scenarios/fauna-equids-r2-mods.yaml: our bay stallion (four views), the dun and the foal beside
        other Vintage Story horse mods under the same cameras and light (Equus: Wild Horses 2.0 and its legacy version,
        Feverstone's Horses, Equus: Medieval Horses). Compare only: their assets are never copied. Needs a Mods dir holding
        our build plus those mods and genelib and jaunt as unpacked folders (the rig copies only folders with a modinfo.json;
        run 27990 had the zips and spawned nothing), queued with REALWORLD_RIG_MODS=<dir>.
  ours  tools/clientrig/scenarios/fauna-equids-r2.yaml: ours only (the fix batches), normal build.
  all   tools/clientrig/scenarios/fauna-equids-r2-all.yaml: both in one run (queued with the mods dir, as mods). From batch 7
        over the rig's 24 min: queue "ours" and "mods" instead.
  ride  tools/clientrig/scenarios/fauna-equids-ride.yaml: the ride test (taming, tack, riding, leading; vanilla's tamed elk
        on the same course), normal build. Needs ShotBot's lookatap, use with held keys, drop and ms marks (c32ecbea).

Poses (dx east, dz south of the plot centre; the animal spawns facing south): side from the east, three-quarter front from the
south-east, front from the south, rear from the north. Camera 3.5 over the floor, pitched at the animal's middle.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fauna_pens as FP  # noqa: E402

R = "realworldassets:"
OUT = os.path.join(HERE, "..", "..", "clientrig", "scenarios")


# the eye over the plot floor after cam_drop 2.5 (Rig notes, FAUNA-2026-12-14.md: new-mustelids measured 2.29). Run 47541 shot
# from a 3.5 hover with the spawn 0.3 over the camera's feet: the foals and a jenny died of the fall (dead in their shots)
EYE = 2.29
CAM_DROP = 2.5


def poses(d, mid, which=("side", "34front")):
    p = round(-math.degrees(math.atan2(EYE - mid, d)), 1)
    a = round(d / math.sqrt(2), 2)
    table = {"side": ("side", d, 0, 270, p), "34front": ("34front", a, a, 315, p), "front": ("front", 0, d, 0, p),
             "rear": ("rear", 0, -d, 180, p), "34rear": ("34rear", a, -a, 225, p)}
    return [table[w] for w in which]


ALL4 = ("side", "34front", "front", "rear")


def ours_subjects(full=True):
    # batch 8 (the recalibrated estimate, under 20 min): 16 poses. The elk yardstick, the stallion's front, the chestnut, the
    # dun's rear and the foal's rear are out; every coat whose eye was in question (grey, black, palomino) stays in
    S = [("eq2-01-elk", "game:deer-elk-adult-female", 34, poses(9.0, 1.2, ("side",))),
         ("eq2-02-bay-stallion", f"{R}horse-bay-adult-male", 34, poses(9.5, 1.0, ("side", "34front", "rear"))),
         ("eq2-03-grey-mare", f"{R}horse-grey-adult-female", 34, poses(9.5, 1.0)),
         ("eq2-04-black-stallion", f"{R}horse-black-adult-male", 34, poses(9.5, 1.0, ("side",))),
         ("eq2-06-dun-stallion", f"{R}horse-dun-adult-male", 34, poses(9.5, 1.0, ("side",))),
         ("eq2-07-palomino-mare", f"{R}horse-palomino-adult-female", 34, poses(9.5, 1.0, ("34front",))),
         ("eq2-08-bay-foal", f"{R}horse-bay-baby-female", 30, poses(7.0, 0.6, ("side", "34front"))),
         ("eq2-09-tamed-dun", f"{R}tamedhorse-dun-male-adult", 34, poses(9.5, 1.0, ("side",)))]
    return S if full else S[1:]


# the burro (on the rig from batch 5)
BURROS = [("eq2-10-burro-grey-jack", f"{R}burro-grey-adult-male", 34, poses(7.5, 0.8, ("side", "34front"))),
          ("eq2-11-burro-brown-jenny", f"{R}burro-brown-adult-female", 34, poses(7.5, 0.8, ("side", "rear"))),
          # (6.0 at fov 30 framed it at 2.2 %; 4.5 under the long lens of batch 5 left it at the frame's edge in run 19278, so
    # 6.0 again: the long lens makes it about 6 %)
    ("eq2-12-burro-grey-foal", f"{R}burro-grey-baby-female", 30, poses(6.0, 0.45, ("side",)))]

# (run 47541 tried tack by hand and a mount: nothing attached and the player stayed on foot. The game code says why: the
# right click must land on the slot's own selection box with Ctrl held. The ride test, "ride" below, does it with ShotBot's
# lookatap and `use 300 sprint`; an unowned horse can be mounted by anyone.)


MODS = [("eq2-20-equusferus", "equusferus:wildhorse-adult-male-ferus", 34, poses(9.5, 1.0, ALL4)),
        ("eq2-21-equusferus-foal", "equusferus:wildhorse-baby-female-ferus", 30, poses(7.0, 0.6, ("side",))),
        ("eq2-22-equus-legacy", "equus:wildwildhorse-adult-male-ferus", 34, poses(9.5, 1.0)),
        ("eq2-23-feverstone-quarter", "feverstonehorses:horse-wild-male-quarter", 34, poses(10.0, 1.0)),
        ("eq2-24-feverstone-shire", "feverstonehorses:horse-wild-female-shire", 34, poses(10.5, 1.1, ("side",))),   # its arabian is tamed-only (skipVariants)
        ("eq2-25-destrier", "equusdestrier:horse-adult-male-destrier", 34, poses(10.5, 1.1))]

HEAD = """- bot: closeguis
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
{exc}- expect_no_log: Missing mapping for texture
{texknown}- expect_no_log: Invalid animation
- expect_no_log: Could not find shape
# the floor blocks WorldEdit fills from: granite in hotbar slot 0, sand in slot 1 (blocks: /giveitem refuses them)
- cmd: /giveblock game:rock-granite 1
- cmd: /giveblock game:sand-sandstone 1
- cmd: /rw tp 44.3696 -124.0925 3.5
- bot: ready 64
- sleep: 2000"""

LAT0, LON, STEP = 44.3692, -124.0925, 22


# Feverstone logs "Missing mapping for texture code #null ... creature-horse-wild-male-arabian" (their bug, run 1142)
FEVER_TEX = "  known: Feverstone's arabian logs a missing texture mapping (#null), their bug; ours are checked in the ours-only scenario\n"


def warmup(codes):
    """Rig notes: the first animal spawned in a run often never shows; each shape's mesh is built once before the plots."""
    out = ["# warm-up: each animal spawned once beside the start point, then killed"]
    for i, c in enumerate(dict.fromkeys(codes)):
        out.append(f"- bot: cmd /entity spawnat {c} 1 ~{3 + 2 * (i % 6)} ~1 ~{3 + 3 * (i // 6)} 0")
    return out + ["- sleep: 4000", "- bot: cmd /entity remove e[range=40]", "- sleep: 1000"]


# batch 5: the side pose through a long lens, so the animal fills about 60 % of the frame's width (run 4261: 36 % at fov
# 34) with little perspective, for the photo overlay; the other poses keep their lens
def side_fov(fov):
    return round(2 * math.degrees(math.atan(math.tan(math.radians(fov / 2)) / 1.65)), 1)


# batch 7: the far freeze (the lagomorphs' tested pattern, FAUNA Rig notes "Flee range"). Runs 4261, 29409 and 19278 all
# caught our horses turned 25-30 degrees toward the camera although spawn and AI removal were 60 ms apart in one cmdseq: our
# horses flee a player within 24 blocks and the first AI tick turns them. So the animal is spawned and frozen with the camera
# AWAY blocks up over the pose (26 blocks off: beyond the flee range), then the camera comes back down. Ours: the moving tasks
# stopped by id, the AI removed and the moving animations stopped; the other mods' horses: the AI removed only, health kept
# (coordinator, run 29409: Jaunt's stamina behaviour throws every tick without the AI, a rig artefact).
AWAY = 25
TASKS = ("wander", "fleeentity", "seekentity", "stayclosetoentity", "followleadholder", "getoutofwater", "lookaround")
MOVING = ("walk", "trot", "run", "gallop", "eat")


def freeze(code):
    """(f3 run 2: the bay stallion's and the bay foal's side frames empty again, the burro foal at the frame's edge, although
    the animal answered alive and in range before each shot. stoptask matched nothing and rmbh left the walk controls set, so
    the animal walked off its mark (docs/reviews/graphics/WORKFLOW.md, "Freezing an animal"). /rw freeze (Asset Pack,
    RigFreeze.cs) stops the active tasks, zeroes the path traverser, removes the AI and holds the spawn heading, the cats
    agent's fix in make_cougar_pronghorn_scenario.py.)"""
    return f"/rw freeze {code} 96"


def plots(subjects, flat=10, purge=4):
    """Every subject on the SAME plot (run 47541: the mod horses' plots further south stood on other ground and in a veil
    that greyed whole frames), levelled once and left 15 s for the light to settle (lagomorphs run 65086). Per pose: the time
    set again, the camera to the pose at the 3.5 hover, the air over the spot purged (the last pose's animal with it), the
    camera dropped to the floor, the plate, then the far freeze (above) and the camera back on the same spot, at least 3 s
    after the drop before the shot (FAUNA review 5, Rig notes: empty frames). The side pose through a long lens (side_fov)."""
    g = flat
    L = ["# the plot levelled once, then a 15 s wait for the light to settle",
         f"- bot: cmd /rw tp {LAT0:.6f} {LON:.6f} 3.5", "- sleep: 1000",
         "- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-6 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
         "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
         f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~6 ~{g}", "- bot: cmd /we delete", "- bot: cmd /we clear", "- sleep: 15000"]
    ctr = f"- bot: cmd /rw tp {LAT0:.6f} {LON:.6f}"
    drop = -(AWAY - 0.5) + 0.8
    for name, code, fov, ps in subjects:
        L += [f"# {name} ({code})"]
        sel = f"e[type={code},range=40,alive=true]"
        for suffix, dx, dz, heading, pitch in ps:
            shot = f"{name}-{suffix}"
            # batch 8 (run 52255: 7 of 22 frames empty, off-frame or tiny): the animal's mark is the plot centre and the
            # camera's spot is reached from it by a relative teleport (qa-smallrodents' pattern), so the camera stands on the
            # same spot for the plate and the shot. The far freeze is made from AWAY straight over the mark, and the frozen
            # animal is teleported back onto its mark in the same step, wherever its first AI tick took it
            cam = f"- bot: cmd /tp ~{dx:g} ~{-CAM_DROP:g} ~{dz:g}"
            L += [f"- bot: fov {side_fov(fov) if suffix == 'side' else fov:g}", "- bot: cmd /time set 11:00", "- bot: cmd /time stop",
                  # (removed, not killed: a kill leaves the corpse lying on the mark under the next animal)
                  "- bot: cmd /entity remove e[range=60]", "- sleep: 600", ctr + " 3.5", "- sleep: 1000",
                  f"- bot: cmd /we select ~{-purge:g} ~-3 ~{-purge:g} ~{purge:g} ~0 ~{purge:g}",
                  "- bot: cmd /we delete", "- bot: cmd /we clear", "- sleep: 300", cam, "- sleep: 600",
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 2600", f"- shot: {shot}-plate",
                  ctr + f" {AWAY}", "- sleep: 200",
                  f"- bot: cmdseq 40 /entity spawnat {code} 1 ~0 ~{drop:g} ~0 0 || " + freeze(code) + f" || /tp {sel} ~ ~{drop:g} ~",
                  # (f3 run 1: the bay stallion's and the bay foal's side frames empty, the foal far off at the top of its
                  # frame: the animal still slid after the teleport. A second teleport back onto the mark, still from AWAY)
                  "- sleep: 1200", f"- bot: cmdseq 40 /tp {sel} ~ ~{drop:g} ~ || " + freeze(code), "- sleep: 400",
                  ctr + " 3.5", "- sleep: 1000", cam, "- sleep: 600",
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 3000",
                  # an echo just before the shot: chat answers "behavior removed" if the animal is alive and in range
                  f"- bot: cmd /entity cmd {sel} rmbh taskai", "- sleep: 200",
                  f"- shot: {shot}"]
    return L


def build(subjects, dusk, comment, exc, tail=(), texknown=""):
    L = [comment, HEAD.format(exc=exc, texknown=texknown)]
    L += warmup([s[1] for s in subjects + list(dusk)])
    # one cmdseq step for the spawn and the AI removal (run 27990: the dun and the foal walked out of frame between two steps)
    L += plots(subjects)
    if dusk:
        L += ["# dusk: the same side pose at 19:30 (low warm sun), on the same plot", "- bot: cmd /time set 19:30", "- sleep: 1500"]
        L += [x for x in plots(dusk) if "/time set 11:00" not in x]
    L += list(tail)
    L += ["- cmd: /entity count"]
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- the ride test (equids-r2.md "Ride test")

# A lane 21 wide and 189 long (nine 21 x 21 tiles, north to south) levelled at one height; every subject starts near its
# north end facing south and is ridden south (run 23996's ladder needs about 160 blocks: the lane grew from seven tiles).
RIDE_DZ = 8       # the ride scenario mounts 8 blocks south of the start spot (the pen ring is 3 round it)
LANE_TILES = (-84, -63, -42, -21, 0, 21, 42, 63, 84, 105, 126)   # 38905: the ladder with real speeds runs ~220 blocks
START = -79            # dz of the start spot (blocks south of the lane centre), 5 blocks into the north tile
# hotbar after kit(): 0 granite, 1 sand (the WorldEdit fills), 2 grain, 3 bridle, 4 saddle, 5 rope, 6 empty (the mount hand)
HOT = {"grain": 2, "bridle": 3, "saddle": 4, "rope": 5, "empty": 6}
# run 23996: the foal, spawned 24 blocks under the camera, was gone from every frame and never ate. Now it is spawned inside a
# pen on the floor and watched from WATCH up, well past the 24-block flee range, so it can neither leave the frame nor the
# grain. The pen: 2-high granite walls round a 5 x 5 floor at the start spot, taken away before the tack.
WATCH = 34
PEN = ("~-3 ~-3 ~-3 ~3 ~-2 ~3", "~-2 ~-3 ~-2 ~2 ~-2 ~2")     # from the 3.5 hover: the ring (filled), its inside (deleted)


def pen_down():
    """The pen's walls set to air block by block. Not /we delete: WorldEdit's delete (and fill) removes every entity inside
    the selection, and run 19248's took the semitamed horse with the walls."""
    # the top layer all round and the south side's bottom (the ride's way out); the one-high rest is below every camera
    ring = [(x, z) for x in range(-3, 4) for z in range(-3, 4) if abs(x) == 3 or abs(z) == 3]
    return [f"- bot: qcmd /setblock game:air ~{x} ~-2 ~{z}" for x, z in ring] + \
        [f"- bot: qcmd /setblock game:air ~{x} ~-3 ~3" for x in range(-3, 4)] + ["- sleep: 500"]


def alive(sel):
    """An assertion that the animal exists: its health tree (locateg answers "No entities found" without failing the step)."""
    return [f"- cmd: /entity locateg {sel}", f"- cmd: /entity cmd {sel} attr health/currenthealth"]


def lane(tiles=LANE_TILES):
    from fauna_pens import LAT_PER_BLOCK as LAT
    g = 10
    L = [f"# the lane: {len(tiles)} tiles levelled from the north one's height (relative teleports keep one floor level)",
         f"- bot: cmd /rw tp {LAT0 - tiles[0] * LAT:.6f} {LON:.6f} 3.5", "- sleep: 1000"]
    for i, dz in enumerate(tiles):
        if i:
            L += [f"- bot: cmd /tp ~ ~ ~{dz - tiles[i - 1]}", "- sleep: 800"]
        L += ["- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-6 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
              "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
              f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~6 ~{g}", "- bot: cmd /we delete", "- bot: cmd /we clear"]
    return L + ["- sleep: 10000"]


def start_tp(h):
    from fauna_pens import LAT_PER_BLOCK as LAT
    return f"- bot: cmd /rw tp {LAT0 - START * LAT:.6f} {LON:.6f} {h:g}"


def kit():
    """Run 23996: the horse's and burro's unused bridles and saddles stayed in the hotbar, so the elk's "empty" mount hand held a
    bridle. The inventory is cleared and refilled in a fixed order for every subject (HOT)."""
    return ["- cmd: /player s[] clearinv", "- bot: cmd /giveblock game:rock-granite 1", "- bot: cmd /giveblock game:sand-sandstone 1",
            "- bot: cmd /giveitem game:grain-spelt 4", "- bot: cmd /giveitem game:hoovedwearables-head-bridle2 1",
            "- bot: cmd /giveitem game:hoovedwearables-middleback-saddle1 1", "- bot: cmd /giveitem game:rope 1", "- sleep: 500"]


def tack(part, tag, sel, shot=True, settle=()):
    """bridle2 on HeadAP and the saddle on MidAP: the crosshair on the slot's own selection box and Ctrl held.
    - Diagnosis 38618 (ShotBot 0ff71b79, keys 150 ms before the button): a 300 ms hold attached the saddle and took it straight
      back off (the held button interacts again with an empty hand), so the button is held 80 ms.
    - Diagnosis 37084: the saddle went on all three and stayed; our horse's head box was missed from 3.2 blocks at 40 degrees
      (the aim lags the head's idle motion). So three tries for the bridle and two for the saddle, from different angles, the item given back after each
      (a Ctrl click holding the item on a filled slot does nothing; an empty hand would take it off), then the kit refilled
      so slot 6 is empty again for the mount. The filled slots are asserted (wearablesInv/slots/0 bridle, /3 saddle)."""
    L = [f"# tack on {part}: the bridle from the front quarter, the saddle from the flank (the head box blocks MidAP from the front)"]
    for ap, slot, item, angles, dist, h in (("HeadAP", HOT["bridle"], "game:hoovedwearables-head-bridle2", (40, 20, 60), 3.2, 0.3),
                                            ("MidAP", HOT["saddle"], "game:hoovedwearables-middleback-saddle1", (90, 75), 2.6, 0.5)):
        for ang in angles:
            L += list(settle) + [f"- bot: slot {slot}", f"- bot: orbit {part} {dist} {ang} {h}", "- sleep: 600", f"- bot: lookatap {part} {ap}",
                  "- sleep: 300", "- bot: use 80 sprint", "- sleep: 500", f"- bot: cmd /giveitem {item} 1"]
    L += ["- sleep: 500", f"- cmd: /entity cmd {sel} attr wearablesInv/slots/0", f"- cmd: /entity cmd {sel} attr wearablesInv/slots/3"]
    L += kit()
    # (the 3/4 front tack shot dropped for time: the slot assertions above prove the tack)
    # (the elk's tack shot dropped for time in the 852 fix: vanilla's tack needs no picture)
    return L + (["- bot: fov 34", f"- bot: orbit {part} 7 90 1.0", "- sleep: 1500", f"- shot: {tag}-tack-side"] if shot else [])


def mount(part, tag):
    """From the flank at 2.6 blocks (the tack's tested orbit; run 23996's 2.4/0.4 put the eye 0.9 from the saddle box and the
    crosshair on nothing), empty hand. The player's mountedOn attribute must exist afterwards: an unmounted rider fails the run."""
    return [f"- bot: slot {HOT['empty']}", f"- bot: orbit {part} 2.6 90 0.5", "- sleep: 600",
            f"- bot: lookatap {part} MidAP", "- sleep: 400", "- bot: use 200", "- sleep: 1000", f"- bot: mark {tag}-mounted",
            "- cmd: /entity cmd s[] attr mountedOn"]


# the gait ladder (2026-12-15: walk and canter approved for our horse): four forward taps up and three back down, a timed
# stretch with marks before and after at each step. Under bridle2 every tap steps one gait: the horse goes walk, trot, canter,
# sprint and back canter, trot, walk; the burro and the elk (vanilla's idle, trot, sprint) reach the sprint on the second
# tap, so their later taps hold it, and come back down sprint, trot, idle. ANIMS (a ShotBot verb asked for) logs the
# animations playing on the mount at each step. The rider must still be mounted at the top and the bottom of the ladder.
LADDER = (("up1", 2500), ("up2", 2500), ("up3", 2500), ("up4", 2500), ("down1", 2500), ("down2", 2500), ("down3", 2500))
ANIMS = "anims"     # ShotBot 735351e8: "anims <part>: <code>(<easing>) ...   [<entity code>, <dist> blocks]"


def ladder(tag, part):
    L = []
    for step, ms in LADDER:
        # the hotkey is "walkbackward" (38905: "walkback" mapped to key -1, so no down tap reached the game and the mounts
        # stayed at the sprint)
        key = "walkforward" if step.startswith("up") else "walkbackward"
        L += [f"- bot: hold 150 {key}", "- sleep: 1200", f"- bot: mark {tag}-{step}-a"]
        if ANIMS:
            L += [f"- bot: {ANIMS} {part}"]
        L += [f"- sleep: {ms}", f"- bot: mark {tag}-{step}-b"]
        if step in ("up4", "down3"):
            L += ["- cmd: /entity cmd s[] attr mountedOn"]
    return L


def ride(code, part, tag, views=True, settle=()):
    """Mounted where it stands (run 23996: a relative /tp of the animal sank the elk into the floor; no animal is teleported
    now), turned south; the rider's view and two outside views (overhead camera); the gait ladder with ms marks; turns;
    stop; dismount. Its position is logged before and after (locateg)."""
    sel = f"e[type={code},range=160]"
    return [f"# riding {code}"] + alive(sel) + [ f"- cmd: /entity set-angle {sel} yaw 0", "- sleep: 800"] + list(settle) + \
        mount(part, tag) + ([
        "- bot: fov 70", "- bot: look 180 -12", "- sleep: 1000", f"- shot: {tag}-rider-view",
        "- bot: hotkey cyclecamera", "- bot: hotkey cyclecamera", "- bot: fov 34",
        "- bot: camyaw 270 -6", "- sleep: 1200", f"- shot: {tag}-outside-side",
        # (f3 run 4, the coordinator: the rider seated from 3/4 too; both quarters, as the camera's yaw against the mount's
        # heading has not been pinned)
        "- bot: camyaw 225 -10", "- sleep: 1000", f"- shot: {tag}-outside-34a",
        "- bot: camyaw 315 -10", "- sleep: 1000", f"- shot: {tag}-outside-34b",
        # (f3 ride run 13471: the burro "not shown" under its rider: in the close overhead camera the burro, a hand lower than
        # the horse, sits below the frame; only an ear tip showed at its lower edge.) A wide shot looking down on the mount
        # from the side, and the mount's and the player's positions while mounted
        "- bot: fov 60", "- bot: camyaw 270 -40", "- sleep: 1000", f"- shot: {tag}-outside-down",
        f"- bot: cmd /entity locateg {sel}", "- bot: cmd /entity locateg e[type=player,range=20]",
        "- bot: hotkey cyclecamera", "- sleep: 500"] if views else []) + ["- bot: fov 70", "- bot: look 180 0",
        f"- bot: mark {tag}-idle"] + ladder(tag, part) + [
        # turns at the gait the ladder ends on (walk for the horse, idle for the elk's order), then stop
        f"- bot: mark {tag}-turnL-a", "- bot: hold 2000 walkleft", f"- bot: mark {tag}-turnL-b", "- bot: hold 2000 walkright",
        f"- bot: mark {tag}-turnR-b", "- bot: hold 150 walkbackward", "- sleep: 1500",   # one tap: walk -> idle (a second would reach walkback)
        f"- bot: mark {tag}-stop", "- sleep: 1000", f"- bot: mark {tag}-stop2",
        "- bot: hold 400 sneak", "- sleep: 1000", f"- bot: mark {tag}-dismounted", f"- cmd: /entity locateg {sel}"
        ]   # (the after-ride shot dropped for time: locateg logs where the mount ended)


def tame_and_ride(kind, coat, tag):
    """Every step that needs the animal is a `cmd:` on it (the rig fails a refused command: "No matching player/entity found",
    "No such path"), so a missing foal, a meal not eaten, a conversion or a mount that did not happen fails the run instead of
    passing it with empty frames (run 23996)."""
    foal, semi, tamed = f"{R}{kind}-{coat}-baby-male", f"{R}semitamed{kind}-{coat}-male-adult", f"{R}tamed{kind}-{coat}-male-adult"
    fs, ss, ts = (f"e[type={c},range=60]" for c in (foal, semi, tamed))
    sp, tp_ = f"semitamed{kind}", f"tamed{kind}"
    L = [f"# ===== {kind}: taming from a wild foal", "- bot: cmd /entity remove e[range=160]", "- sleep: 800"] + kit() + [
        start_tp(3.5), "- sleep: 1000",
        "# the pen at the start spot",
        "- bot: slot 0", f"- bot: cmd /we select {PEN[0]}", "- bot: cmd /we fill", f"- bot: cmd /we select {PEN[1]}",
        "- bot: cmd /we delete", "- bot: cmd /we clear",
        # real food: the grain dropped straight down inside the pen; the foal spawned on it (19248: 1.5 off, the burro foal did not eat in 25 s; now 20 s; 38618: all three foals ate within 5 s once the grain stayed), and the camera up to WATCH
        # in the same cmdseq (54 ms) so the foal is not left fleeing a player at its side
        # 38942: the horse's grain was gone by the first frame (the player stood 0.5 above it for about a second before the
        # cmdseq and can pick it back up), so the grain is dropped from the 3.5 hover, out of reach, and the foal spawned on
        # the floor below (the same height as before: -2.5 - 0.4); the grain's item entities are logged once
        f"- bot: slot {HOT['grain']}", "- bot: look 180 -88", "- bot: drop 3",
        f"- bot: cmdseq 40 /entity spawnat {foal} 1 ~ ~{-CAM_DROP - 0.4:g} ~ 0 || {start_tp(WATCH).split('cmd ', 1)[1]}",
        "- sleep: 1500", "- bot: cmd /entity locateg e[type=game:item,range=60]", "- bot: waitchat 3000"] + alive(fs) + [
        "- bot: fov 12", "- bot: look 180 -88", "- sleep: 1500", f"- shot: {tag}-1-wild-foal",
        # 852: the horse foal had not eaten after 20 s (the seek-food task looks every 15 s); 27 s (39567: both ate within 30 s with the grain from the hover)
        "- sleep: 27000",
        # the real meal: hunger/saturation exists only once it has eaten (the seek-food task creates the tree)
        f"- cmd: /entity cmd {fs} attr hunger/saturation", f"- shot: {tag}-2-foal-fed",
        # the foal back onto the pen's centre: EntityBehaviorGrow does not spawn the adult while the adult's collision box
        # at the foal's spot touches a block, and retries every 3 s (852: the burro foal stood against the east wall, 12
        # portions and still a foal 8 s later). Relative to the player standing on the centre, as the spawn was
        start_tp(3.5), "- sleep: 1000", f"- bot: cmd /tp ~ ~{-CAM_DROP:g} ~", "- sleep: 600",
        f"- bot: cmdseq 40 /tp {fs} ~ ~-0.4 ~ || {start_tp(WATCH).split('cmd ', 1)[1]}", "- sleep: 300",
        # SHORTCUT (named in the report): the rest of the 12 portions set directly; the grow behaviour checks every 3 s
        f"- cmd: /entity cmd {fs} setattr float hunger/saturation 12", "- sleep: 4500",
        f"- cmd: /entity cmd {ss} attr remainingSaddleBreaksRequired",
        # lookatap and orbit match by code substring: no foal may be left beside the semitamed (the grow behaviour replaces
        # it; "No matching" here is the expected answer)
        f"- bot: cmd /entity cmd {fs} attr hunger/saturation", "- bot: waitchat 3000", f"- bot: cmd /entity remove {fs}",
        # held still for the tack and the break (ShotBot: lookatap needs the animal to stay in reach), facing south
        # ShotBot freeze (4b771e01): the movement tasks stopped, then taskai removed (rmbh alone leaves a walk running)
        f"- bot: freeze {sp}", f"- bot: cmd /entity set-angle {ss} yaw 0",
    ] + alive(ss) + [
        "# the camera back down and the pen taken away",
        start_tp(3.5), "- sleep: 1000"] + pen_down()
    # (the semitamed side shot dropped for time in the 852 fix: the break-rider shot shows the semitamed, and attr asserts it)
    L += tack(sp, tag + "-4", ss)
    L += [f"# one real saddle break: SHORTCUT (named in the report) the remaining breaks set to 1, then one real mount; thrown after 4 s",
          f"- cmd: /entity cmd {ss} setattr int remainingSaddleBreaksRequired 1"]
    L += mount(sp, tag + "-5-break") + ["- bot: fov 70", "- sleep: 1200", f"- shot: {tag}-5-break-rider", "- sleep: 3500",
                                        f"- bot: mark {tag}-5-break-thrown",
                                        f"- cmd: /entity cmd e[type={tamed},range=120] attr remainingSaddleBreaksRequired",
                                        "- bot: fov 34", f"- bot: orbit {tp_} 7 90 1.0", "- sleep: 1500", f"- shot: {tag}-6-tamed-side"]
    # "tamedhorse" is a substring of "semitamedhorse": none may be left (the break replaces it; "No matching" is expected)
    L += [f"- bot: cmd /entity cmd e[type={semi},range=160] attr remainingSaddleBreaksRequired", "- bot: waitchat 3000",
          f"- bot: cmd /entity remove e[type={semi},range=160]"]
    # 39567: no freeze on the tamed (its taskai holds followleadholder: the frozen horse was not led, 1 block for the player's 7);
    # it is put on the flat lane 8 blocks south of the start spot, clear of the pen's remains, before the mount (39567: the
    # break left the horse at x+9 and the burro at x+34, off the levelled lane, and both stuck against the natural ground)
    # (the burro's rider and outside views dropped for time in the 39567 fix; the horse keeps them)
    L += ride(tamed, tp_, tag + "-7", views=(kind == "horse"), settle=settle(f"e[type={tamed},range=120]", RIDE_DZ))
    L += [f"# leading: a rope tied on the tamed {kind}, the player walks north about 15 blocks; lookat logs the distance before and after",
          f"- bot: slot {HOT['rope']}", f"- bot: orbit {tp_} 2.6 90 0.5", "- sleep: 600", f"- bot: lookat {tp_}", "- bot: use 80",
          "- sleep: 800", "- bot: look 0 0", f"- bot: mark {tag}-8-lead-a", f"- cmd: /entity locateg {ts}",
          "- bot: hold 4000 walkforward", "- sleep: 1000",
          f"- bot: mark {tag}-8-lead-b", f"- cmd: /entity locateg {ts}", f"- bot: lookat {tp_}", "- sleep: 500",
          "- bot: look 180 -15", "- sleep: 800", f"- shot: {tag}-8-leading"]
    return L


def ride_elk():
    code = "game:tameddeer-elk-male-adult"
    sel = f"e[type={code},range=20]"
    return ["# ===== vanilla's tamed elk on the same course (the speed yardstick; spawned tamed: no taming here)",
            "- bot: cmd /entity remove e[range=160]", "- sleep: 800"] + kit() + [
        start_tp(3.5), "- sleep: 1000", f"- bot: cmd /tp ~ ~{-CAM_DROP:g} ~", "- sleep: 600",
        # 39567: spawned 2 south it stood in the burro pen's remains (y 110) and never moved; now RIDE_DZ south, on the flat lane
        f"- bot: cmd /entity spawnat {code} 1 ~ ~-0.4 ~{RIDE_DZ} 0",
        # turned south at once, as in the diagnosis (37084: every box hit); 852 left it at pos yaw 27 / body yaw 0 and every
        # lookatap at it ended "crosshair on nothing"
        "- sleep: 1500", "- bot: freeze tameddeer-elk", f"- cmd: /entity set-angle {sel} yaw 0"] + alive(sel) + \
        tack("tameddeer-elk", "ride-e-4", sel, shot=False) + \
        ride(code, "tameddeer-elk", "ride-e-7", views=False, settle=settle(sel, RIDE_DZ))


def build_ride():
    L = ["# Equids ride test (docs/reviews/graphics/equids-r2.md \"Ride test\"): our bay stallion and grey jack from a wild foal\n"
         "# through taming (one real meal, one real saddle break; two named setattr shortcuts), tack (bridle2, saddle1), riding\n"
         "# (marks with ms clocks for the speeds) and leading; vanilla's tamed elk on the same course. Generated by\n"
         "# tools/assets/fauna/make_equid_scenario.py ride.",
         HEAD.format(exc="- expect_no_log: Exception\n", texknown="")]
    # the warm-up removes (no corpses: lookatap, unlike orbit, does not skip dead entities, and a semitamed corpse there
    # would draw the aim)
    L += [x for x in warmup([f"{R}horse-bay-baby-male", f"{R}semitamedhorse-bay-male-adult", f"{R}tamedhorse-bay-male-adult",
                 f"{R}burro-grey-baby-male", f"{R}semitamedburro-grey-male-adult", f"{R}tamedburro-grey-male-adult",
                 "game:tameddeer-elk-male-adult"])]
    L += lane()
    L += tame_and_ride("horse", "bay", "ride-h")
    L += tame_and_ride("burro", "grey", "ride-b")
    L += ride_elk()
    L += ["- cmd: /entity count"]
    return "\n".join(L) + "\n"



# ----------------------------------------------------------------------------- the gait diagnosis (equids-r2.md)
# The tack and the foal meal are solved (37084: the saddle stays on; 38618: the foals eat once the grain stays), so this run
# answers "does our horse ride, and at what speeds" without the taming chain: directly spawned tamed horse, burro and elk,
# bridle and saddle by tack() (asserted), mounted (asserted), the full ladder with marks and anims. Before each aim the
# animal is put back on its mark (settle): with taskai removed an animal keeps its last walk (852's elk, 7412's horse).
DIAG_TILES = LANE_TILES     # the full ladder needs the ride's lane (about 160 blocks south of START)


def settle(sel, dz=2):
    """The coordinator's workaround for an animal that keeps walking once taskai is removed (the path traverser ticks inside
    taskai, so its last walk is never stopped): the player onto the start spot, then the animal put back 2 blocks south of it
    (the spawn's own offset) and turned south, right before an aim."""
    return ["# settle: the animal back on its mark, facing south", start_tp(3.5), "- sleep: 800", f"- bot: cmd /tp ~ ~{-CAM_DROP:g} ~",
            "- sleep: 500", f"- bot: cmdseq 40 /tp {sel} ~ ~-0.4 ~{dz} || /entity set-angle {sel} yaw 0", "- sleep: 700"]


def diag_mount(code, part, tag, views):
    """A directly spawned tamed animal: bridle and saddle by tack() (slots asserted), then the full ladder by ride()."""
    sel = f"e[type={code},range=20]"
    return [f"# ===== {code}: tack and the full gait ladder", "- bot: cmd /entity remove e[range=160]", "- sleep: 800"] + kit() + [
        start_tp(3.5), "- sleep: 1000", f"- bot: cmd /tp ~ ~{-CAM_DROP:g} ~", "- sleep: 600",
        f"- bot: cmd /entity spawnat {code} 1 ~ ~-0.4 ~2 0", "- sleep: 1500", f"- bot: freeze {part}",
        f"- cmd: /entity set-angle {sel} yaw 0"] + alive(sel) + tack(part, tag + "-4", sel, shot=views, settle=settle(sel)) + \
        ride(code, part, tag + "-7", views=views, settle=settle(sel))


def build_diag():
    L = ["# Equids gait diagnosis (docs/reviews/graphics/equids-r2.md): does our horse ride, and at what speeds. Directly spawned\n"
         "# tamed horse, burro and vanilla's elk, each with bridle2 and saddle1 put on by tack() (3 bridle and 2 saddle tries,\n"
         "# slots asserted), mounted (asserted), then the full gait ladder: four forward taps and three back, ~3 s each, with ms\n"
         "# marks and anims. Before each aim the animal is put back on its mark (settle). Taming is the ride scenario's job.\n"
         "# Generated by tools/assets/fauna/make_equid_scenario.py diag.",
         HEAD.format(exc="- expect_no_log: Exception\n", texknown="")]
    L += warmup([f"{R}tamedhorse-bay-male-adult", f"{R}tamedburro-grey-male-adult", "game:tameddeer-elk-male-adult"])
    L += lane(DIAG_TILES)
    L += diag_mount(f"{R}tamedhorse-bay-male-adult", "tamedhorse", "diag-h", views=True)
    L += diag_mount(f"{R}tamedburro-grey-male-adult", "tamedburro", "diag-b", views=False)
    L += diag_mount("game:tameddeer-elk-male-adult", "tameddeer-elk", "diag-e", views=False)
    L += ["- cmd: /entity count"]
    return "\n".join(L) + "\n"


def build_ride3():
    """Fauna rework f3 (equids-f3.md): the ride check after the body changed (back height, hitbox). Tamed horse and burro spawned
    directly, bridle2 and saddle1 put on (slots asserted), the saddle from the side, mounted (asserted), the rider's view, the
    rider from the side and both 3/4 quarters, the gait ladder (walk, trot, canter, gallop and back) with marks and anims,
    turns, stop and dismount."""
    L = ["# Equids ride check, fauna rework f3 (docs/reviews/graphics/equids-f3.md): tamed horse and burro, tack, mount, the rider's\n"
         "# view and outside views, walk/trot/canter/gallop and back, dismount. Generated by tools/assets/fauna/make_equid_scenario.py ride3.",
         HEAD.format(exc="- expect_no_log: Exception\n", texknown="")]
    L += warmup([f"{R}tamedhorse-bay-male-adult", f"{R}tamedburro-grey-male-adult"])
    L += lane(DIAG_TILES)
    L += diag_mount(f"{R}tamedhorse-bay-male-adult", "tamedhorse", "ride3-h", views=True)
    L += diag_mount(f"{R}tamedburro-grey-male-adult", "tamedburro", "ride3-b", views=True)
    L += ["- cmd: /entity count"]
    return "\n".join(L) + "\n"


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "mods"
    if which in ("ride", "diag", "ride3"):
        path = os.path.join(OUT, f"fauna-equids-{which}.yaml" if which != "ride3" else "fauna3-equids-ride.yaml")
        text = {"ride": build_ride, "diag": build_diag, "ride3": build_ride3}[which]()
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote", os.path.normpath(path), text.count("- shot:"), "shots")
        repo = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
        import subprocess
        sys.exit(subprocess.run([sys.executable, os.path.join(repo, "tools", "clientrig", "scenariocheck.py"), path]).returncode)
    # batch 7 (coordinator: scenariocheck's run-time estimate, 24 min at most a run): two runs, queued together. "ours" (every
    # coat, the foal, the tamed horse, the burros; a normal build) and "mods" (our bay stallion beside the other horse mods,
    # and the dusk pair; the mods dir)
    if which == "mods":
        dusk = [("eq2-30-bay-stallion-dusk", f"{R}horse-bay-adult-male", 34, poses(9.5, 1.0, ("side", "34front"))),
                ("eq2-31-equusferus-dusk", "equusferus:wildhorse-adult-male-ferus", 34, poses(9.5, 1.0, ("side",)))]
        mine = [("eq2-02-bay-stallion", f"{R}horse-bay-adult-male", 34, poses(9.5, 1.0))]
        text = build(mine + MODS, dusk,
                     "# Equids round 2 (docs/reviews/graphics/equids-r2.md): our bay stallion beside the other horse mods (compare\n"
                     "# only), same cameras and light, and the dusk pair. Generated by tools/assets/fauna/make_equid_scenario.py mods.\n"
                     "# Queue with REALWORLD_RIG_MODS=<dir with our build + equusferus, equus, feverstonehorses, equusdestrier, genelib, jaunt>.",
                     "- expect_no_log: Exception\n  known: other mods may log their own exceptions; ours are checked in the ours-only scenario\n",
                     texknown=FEVER_TEX)
        path = os.path.join(OUT, "fauna-equids-r2-mods.yaml")
    elif which == "f3":
        # fauna rework (equids-f3.md): the rebuilt body. The wolf yardstick, then the weakest crops of the gallery and the
        # young, each side and three-quarter front where it was graded
        subjects = [("eq3-01-wolf", "game:wolf-eurasian-adult-male", 34, poses(7.0, 0.5, ("side",))),
                    ("eq3-02-bay-stallion", f"{R}horse-bay-adult-male", 34, poses(9.5, 1.0, ("side", "34front"))),
                    ("eq3-03-grey-mare", f"{R}horse-grey-adult-female", 34, poses(9.5, 1.0, ("side",))),
                    ("eq3-05-bay-foal", f"{R}horse-bay-baby-female", 30, poses(7.0, 0.6, ("side", "34front"))),
                    ("eq3-06-burro-grey-jack", f"{R}burro-grey-adult-male", 34, poses(7.5, 0.8, ("side", "34front"))),
                    ("eq3-08-burro-grey-foal", f"{R}burro-grey-baby-female", 30, poses(6.0, 0.45, ("side",)))]
        text = build(subjects, [],
                     "# Equids, fauna rework round 3 (docs/reviews/graphics/equids-f3.md): the rebuilt horse and burro beside the\n"
                     "# vanilla wolf. Generated by tools/assets/fauna/make_equid_scenario.py f3.",
                     "- expect_no_log: Exception\n")
        path = os.path.join(OUT, "fauna3-equids.yaml")
    elif which == "all":
        # one run for both: the fix batch (every coat, foal, tamed, burros) and the other mods under the same cameras
        dusk = [("eq2-30-bay-stallion-dusk", f"{R}horse-bay-adult-male", 34, poses(9.5, 1.0, ("side", "34front"))),
                ("eq2-31-equusferus-dusk", "equusferus:wildhorse-adult-male-ferus", 34, poses(9.5, 1.0, ("side",)))]
        subjects = ours_subjects() + BURROS + MODS
        text = build(subjects, dusk,
                     "# Equids round 2 (docs/reviews/graphics/equids-r2.md): the fix batch (our horse in every coat, foal, tamed,\n"
                     "# the burros) and the other horse mods (compare only) in one run, on one plot, same cameras and light.\n"
                     "# Generated by tools/assets/fauna/make_equid_scenario.py all. Queue with REALWORLD_RIG_MODS=<dir with our build\n"
                     "# + equusferus, equus, feverstonehorses, equusdestrier, genelib, jaunt> (unpacked folders).",
                     "- expect_no_log: Exception\n  known: other mods may log their own exceptions; ours are checked in the ours-only scenario\n",
                     texknown=FEVER_TEX)   # (no tack tail: the rig cannot own a spawned horse; riding is a user test)
        path = os.path.join(OUT, "fauna-equids-r2-all.yaml")
    else:
        subjects = ours_subjects(full=False) + BURROS
        text = build(subjects, [],
                     "# Equids round 2 (docs/reviews/graphics/equids-r2.md): our horse only (fix batches). Generated by\n"
                     "# tools/assets/fauna/make_equid_scenario.py ours.",
                     "- expect_no_log: Exception\n")
        path = os.path.join(OUT, "fauna-equids-r2.yaml")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", os.path.normpath(path), text.count("- shot:"), "shots")
    # every spawned code must exist (tools/clientrig/scenariocheck.py; the other mods resolve from reference/mods)
    import subprocess
    repo = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
    rc = subprocess.run([sys.executable, os.path.join(repo, "tools", "clientrig", "scenariocheck.py"), path, "--mods",
                         os.path.join(repo, "reference", "mods")]).returncode
    if rc:
        sys.exit("scenariocheck failed: fix the codes before queueing")


if __name__ == "__main__":
    main()
