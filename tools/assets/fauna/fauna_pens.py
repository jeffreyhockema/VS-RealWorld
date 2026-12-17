"""Portrait pens for the fauna rig scenarios (tools/clientrig/scenarios/fauna-*.yaml): free-roaming spawns wander off before the
close shot, so each animal gets its own pen (a one-block oak-fence ring built with /setblock around the player) in a row running
south along the beach, and the camera hovers 3.5 m up east of its pen looking west, the sea behind the animal.

    tools/.venv/Scripts/python.exe tools/assets/fauna/fauna_pens.py pinnipeds   # prints the YAML of the pen section

Paste the output into the scenario (between the "# ---- pens" markers). One pen = tp to its centre (the player falls to the ground),
the ring on the ground below the hovering player, the animal(s) spawned at the centre, then tp to the camera spot and lookat.
"""
import sys

LAT_PER_BLOCK = 1 / 111000.0


def lon_per_block(lat):
    import math
    return 1 / (111320.0 * math.cos(math.radians(lat)))


def ring(r, y=-3, wood="oak", wall=None, verb="cmd"):
    """setblock lines for a square oak-fence ring of half size r (inner 2r-1 blocks), one block high, at y relative to the feet.
    The player places it hovering 3 blocks up (tp 3.5: flying, no arrival shuffle), so y = -3 is the first air layer on the ground.
    Fence, not glass: its collision is 1.5 blocks (pinnipeds and equids step 1.125, over one block of glass), and one block high it
    stays below the sightline of a camera hovering 3.5 m up 6.5-10 blocks off (run 13874's two-high quartz glass was frosted and
    hid the seals; run 60500's camera stood low behind a fence)."""
    # wall: a solid block (e.g. game:rock-granite) at y with the fence on it, 2 high and unclimbable (the cougar in canids run 9148
    # lay over a one-high rail; 14304's two-high fence hid the cats from the cameras). verb qcmd: ShotBot's fast chat line
    out = []
    f = f"game:woodenfence-{wood}-{{}}-free"
    for x in range(-r, r + 1):
        for z in range(-r, r + 1):
            if abs(x) != r and abs(z) != r:
                continue
            n, s_, w, e = z == -r, z == r, x == -r, x == r   # which edge (north is -z)
            if n and w: t = "es"
            elif n and e: t = "sw"
            elif s_ and w: t = "ne"
            elif s_ and e: t = "nw"
            elif n or s_: t = "ew"
            else: t = "ns"
            if wall:
                out.append(f"- bot: {verb} /setblock {wall} ~{x} ~{y} ~{z}")
                out.append(f"- bot: {verb} /setblock {f.format(t)} ~{x} ~{y + 1} ~{z}")
            else:
                out.append(f"- bot: {verb} /setblock {f.format(t)} ~{x} ~{y} ~{z}")
    return out



def pens(lat0, lon, step_blocks, animals, fov=40, spawn_dy=-3, wall=None, inside=False, clear=()):
    """animals = [(shot name, [entity codes], lookat text, ring half size, camera distance east of the pen centre in blocks
    [, extra shots [, options]])]; options {"tall": True} builds the ring two fences high (a cougar climbed a one-high rail in
    canids run 9148). spawn_dy: the spawn height against the hovering player's feet; -3 is just above the ground when /rw tp
    hovers 3.5 up, but over higher ground it hovered 2 up (the harbor seal in run 9148 spawned inside the sand at -3), so the
    mammals scenarios spawn at -2 and let the animal drop. wall: a solid block under the fence, the pen built by ShotBot's pen
    verb (which also remembers it); clear: half sizes of old rings to set to air first; inside (implied by wall): every orbit
    close shot teleports the animal back to the centre and keeps the camera inside the walls (canids run 14304: shots through
    the fence).
    The pens run south from lat0 (along the beach, away from the channel north of it), the camera east of each looking west (the
    sea behind the animal, the late-morning sun behind the camera's left shoulder)."""
    dlon = lon_per_block(lat0)
    L = [f"- bot: fov {fov}"]
    for i, (shot, ents, look, r, cam, *more) in enumerate(animals):
        lat = lat0 - i * step_blocks * LAT_PER_BLOCK
        clon = lon + cam * dlon
        L.append(f"# pen {i + 1}: {shot}")
        L.append(f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5")
        L.append("- sleep: 1000")
        opts = more[1] if len(more) > 1 else {}
        if wall:   # ShotBot builds the walled pen in one step (one rig step per setblock line costs about half a second)
            L.append(f"- bot: pen {r} {wall} oak {','.join(str(c) for c in clear) or '0'}")
        else:
            L += ring(r)
        if opts.get("tall"):
            L += ring(r, y=-2)
        for k, e in enumerate(ents):
            # on the ground, radius 0: /entity spawn scatters around the player (in 27426 four animals landed outside their pens)
            # and spawned 3 m up inside the hovering player's hitbox (the elephant bull stuck in the air). Two animals in a pen
            # stand 3 blocks apart north-south (overlapping hitboxes push one up and over the rail)
            dz = (k - (len(ents) - 1) / 2) * 3
            L.append(f"- bot: cmd /entity spawnat {e} 1 ~ ~{spawn_dy:g} ~{dz:g} 0")
        if inside and not wall:
            L.append(f"- bot: pen {r}")
        L.append("- sleep: 1000")
        L.append(f"- bot: cmd /rw tp {lat:.6f} {clon:.6f} 3.5")  # hovering 3.5 m up: over the wall top, pitched slightly down
        L.append("- sleep: 1500")
        L.append(f"- bot: lookat {look}")
        L.append(f"- shot: {shot}")
        zoomed = False
        for x in (more[0] if more else []):   # more shots from the same camera spot (a pup beside its mother)
            if x[0] == "orbit":                # ("orbit", text, dist, angle, height, shot, fov): a close shot placed round the
                _, text, dist, ang, h, shot2, f2 = x   # animal's facing (ShotBot orbit: 90 broadside, 40 a three-quarter front)
                L.append(f"- bot: fov {f2}")
                zoomed = True
                L.append(f"- bot: orbit {text} {dist:g} {ang:g} {h:g}")
                L.append(f"- shot: {shot2}")
                continue
            look2, shot2 = x[:2]
            if len(x) > 2:                     # (look, shot, fov): a close shot of a small animal from the same spot
                L.append(f"- bot: fov {x[2]}")
                zoomed = True
            L.append(f"- bot: lookat {look2}")
            L.append(f"- shot: {shot2}")
        if zoomed:
            L.append(f"- bot: fov {fov}")
    return L


# walled_flat_pens: the floor block WorldEdit fills from, given first so it lands in hotbar slot 0 (a block: /giveitem refuses
# block codes, run 15093)
FLOOR_ITEMS = ["- cmd: /giveblock game:sand-sandstone 1"]


def walled_flat_pens(lat0, lon, step_blocks, animals, fov=40, spawn_dy=-2, flat=0, clear_up=6, kill=0, fresh=False):
    """pens() with ShotBot's walled ring (granite course, oak fence on it, as canids) on a flat sand floor. Run 15093: WorldEdit's
    m-verbs belong to its tool mode ("No such function mfill") and /giveitem refuses blocks, so nothing was built; the beach under
    the pens has one-block terrace steps. Per pen, round the hovering player (feet 3.5 up, the ground's top block at -4):
      - /we fill (the held block, slot 0) the two layers -5..-4, the pen and a block round it: a flat sand floor (a terrace one
        lower still carries it; fill also clears entities, so it runs before the spawn);
      - /we delete the three layers above it (-3..-1, below the player's own block), then /we clear the selection (its corner
        markers showed in 15093's shots);
      - ShotBot pen r: the granite course at -3, the fence at -2 (2 high, flush on the floor, no rim);
      - then "pen 9" re-registers the same centre larger: every orbit still teleports the animal back to the centre, but the camera
        may stand outside the walls, high enough to look over the top rail (about 20-25 degrees down).
    Same animal tuples as pens(); step_blocks must exceed 2 r + 3.
    Run 24052 (both burro pens): where the beach rose round the pen the floor became a pit, the outer ground a terrace or more
    above the fence base, and the orbit camera (7 blocks off, 2.6 up) stood inside that ground; the burros showed off-frame or
    behind palings. With flat > 0 the floor is filled and everything above it cleared (clear_up blocks over the player) out to
    `flat` blocks, so the camera always stands in open air over a level floor; the player is put back over the centre before the
    walls go up (the walls and the spawn are relative to the player), and with kill > 0 every entity within `kill` blocks is
    removed before the spawn (strays, or the animal of an earlier try). step_blocks must then exceed flat + r + 1.
    Run 27986: the dun reared onto the wall and the grey burro's head was in the fence after ShotBot's recentring teleport, and the
    grey burro's pen (the beach 6 higher there) was a pit again: the second /rw tp, over the levelled floor, stood 3 higher than
    the first, so the walls went up relative to a different height than the floor. With fresh=True (the canids' timing): no second
    tp; after the walls "pen off" (no recentring teleport), every entity within `kill` killed, the animal spawned at the centre,
    1.5 s to land, its AI removed where it stands (rmbh taskai), and the close shots taken at once; the pen overview last."""
    dlon = lon_per_block(lat0)
    L = [f"- bot: fov {fov}"]
    for i, (shot, ents, look, r, cam, *more) in enumerate(animals):
        assert step_blocks > 2 * r + 3, (shot, r, step_blocks)
        assert not flat or step_blocks > flat + r + 1, (shot, flat, step_blocks)
        lat = lat0 - i * step_blocks * LAT_PER_BLOCK
        clon = lon + cam * dlon
        g = max(r + 1, flat)
        up = clear_up if flat else -1
        L.append(f"# pen {i + 1}: {shot}")
        L += [f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5", "- sleep: 1000", "- bot: slot 0",
              f"- bot: cmd /we select ~{-g} ~-5 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
              f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~{up} ~{g}", "- bot: cmd /we delete",
              "- bot: cmd /we clear"]
        if flat and not fresh:
            L += [f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5", "- sleep: 800"]
        L += [f"- bot: pen {r} game:rock-granite oak",
              "- bot: pen off" if fresh else "- bot: pen 9"]
        if kill:
            L += [f"- bot: cmd /entity cmd e[range={kill}] kill", "- sleep: 500"]
        for k, e in enumerate(ents):
            dz = (k - (len(ents) - 1) / 2) * 3
            L.append(f"- bot: cmd /entity spawnat {e} 1 ~ ~{spawn_dy:g} ~{dz:g} 0")
        if fresh:
            L.append("- sleep: 1500")
            for e in ents:
                L.append(f"- bot: cmd /entity cmd e[type={e},range=12,alive=true] rmbh taskai")
            L.append("- sleep: 300")
            L += _close_shots(more[0] if more else [], fov)
            L.append(f"- bot: cmd /rw tp {lat:.6f} {clon:.6f} 3.5")
            L.append("- sleep: 1500")
            L.append(f"- bot: lookat {look}")
            L.append(f"- shot: {shot}")
            continue
        L.append("- sleep: 1000")
        L.append(f"- bot: cmd /rw tp {lat:.6f} {clon:.6f} 3.5")
        L.append("- sleep: 1500")
        L.append(f"- bot: lookat {look}")
        L.append(f"- shot: {shot}")
        zoomed = False
        for x in (more[0] if more else []):
            if x[0] == "orbit":
                _, text, dist, ang, h, shot2, f2 = x
                L.append(f"- bot: fov {f2}")
                zoomed = True
                L.append(f"- bot: orbit {text} {dist:g} {ang:g} {h:g}")
                L.append(f"- shot: {shot2}")
                continue
            look2, shot2 = x[:2]
            L.append(f"- bot: lookat {look2}")
            L.append(f"- shot: {shot2}")
        if zoomed:
            L.append(f"- bot: fov {fov}")
    return L


def _close_shots(items, fov):
    L, zoomed = [], False
    for x in items:
        if x[0] == "orbit":
            _, text, dist, ang, h, shot2, f2 = x
            L += [f"- bot: fov {f2}", f"- bot: orbit {text} {dist:g} {ang:g} {h:g}", f"- shot: {shot2}"]
            zoomed = True
    if zoomed:
        L.append(f"- bot: fov {fov}")
    return L


def open_plots(lat0, lon, step_blocks, subjects, flat=10, clear_up=6, cam_h=3.5, freeze_ms=400, settle_ms=1100, cam_drop=0.0, purge=False, freeze_seq=False):
    """The shot template's pattern (tools/clientrig/scenarios/_fauna-shot-template.yaml) on open plots: no walls (run 31603: two
    of seven subjects still ended on a pen wall or in the fence). Per subject a plot `flat` blocks round is levelled (granite
    under a sand top: a sand-only floor over lower ground fell into it and left pits) and cleared to clear_up over the player,
    from one /rw tp over its centre. Then per camera pose: every entity within 60 killed, the camera put at (dx east, dz south)
    of the centre at the same height, a fixed `look heading pitch`, the plate shot (empty), the animal spawned at the centre
    (relative to the camera), its AI removed 0.4 s later, and the shot 1.1 s after that, before it can wander.
    subjects: (name, code, fov, [(suffix, dx, dz, heading, pitch), ...]). cam_h: the camera's hover over the floor (eye about
    1.6 higher; the spawn height follows it). freeze_ms, settle_ms: the waits before the AI removal and before the shot (run
    1.6 higher; the spawn height follows it). freeze_ms, settle_ms: the waits before the AI removal and before the shot (run
    38676: a horse frozen 0.4 s after its spawn had already set off and kept walking for the 1.1 s after, out of frame).
    cam_drop: after the pose's /rw tp at cam_h, the camera goes down this far by a
    relative /tp (mammals run 39785: a /rw tp at 1.5 measures from the real terrain, not the levelled floor, so the player stood
    on the floor and the spawn at 1 - cam_h put the animals inside it); the animal then spawns 0.3 over the camera's feet and
    drops to the floor, wherever the floor is. purge: blocks; after the pose's tp, the air over the plot centre within `purge`
    (floor top + 1 to the camera's height) is WorldEdit-deleted, which takes the entities in it, the dead with them (equids run
    47882: the side pose's horse lay dead beside the three-quarter pose's spawn; this build has no `/entity cmd ... remove`).
    With cam_drop the purge runs first, while the camera is still at cam_h (the box assumes the floor 4 under the camera).
    freeze_seq: the spawn and the AI removal go in one ShotBot `cmdseq` step, freeze_ms apart (mammals run 53760: a separate
    step costs about 0.5 s, and the cougar reached the camera's feet before the removal)."""
    dlon = lon_per_block(lat0)
    L = []
    for i, (name, code, fov, poses) in enumerate(subjects):
        assert step_blocks > 2 * flat, (name, step_blocks)
        lat = lat0 - i * step_blocks * LAT_PER_BLOCK
        g = flat
        L += [f"# plot {i + 1}: {name} ({code})",
              f"- bot: cmd /rw tp {lat:.6f} {lon:.6f} 3.5", "- sleep: 1000",
              "- bot: slot 0", f"- bot: cmd /we select ~{-g} ~-6 ~{-g} ~{g} ~-5 ~{g}", "- bot: cmd /we fill",
              "- bot: slot 1", f"- bot: cmd /we select ~{-g} ~-4 ~{-g} ~{g} ~-4 ~{g}", "- bot: cmd /we fill",
              f"- bot: cmd /we select ~{-g} ~-3 ~{-g} ~{g} ~{clear_up} ~{g}", "- bot: cmd /we delete",
              "- bot: cmd /we clear", f"- bot: fov {fov}"]
        for suffix, dx, dz, heading, pitch in poses:
            shot = f"{name}-{suffix}"
            L += ["- bot: cmd /entity cmd e[range=60] kill", "- sleep: 600",
                  f"- bot: cmd /rw tp {lat - dz * LAT_PER_BLOCK:.6f} {lon + dx * dlon:.6f} {cam_h:g}", "- sleep: 1000",
                  *([f"- bot: cmd /we select ~{-dx - purge:g} ~-3 ~{-dz - purge:g} ~{-dx + purge:g} ~0 ~{-dz + purge:g}",
                     "- bot: cmd /we delete", "- bot: cmd /we clear", "- sleep: 300"] if purge else []),
                  *([f"- bot: cmd /tp ~ ~{-cam_drop:g} ~", "- sleep: 600"] if cam_drop else []),
                  f"- bot: look {heading:g} {pitch:g}", "- sleep: 500",
                  f"- shot: {shot}-plate",
                  *([f"- bot: cmdseq {freeze_ms} /entity spawnat {code} 1 ~{-dx:g} ~0.3 ~{-dz:g} 0"
                     f" || /entity cmd e[type={code},range=20,alive=true] rmbh taskai"] if freeze_seq else
                    [f"- bot: cmd /entity spawnat {code} 1 ~{-dx:g} ~{0.3 if cam_drop else 1.0 - cam_h:g} ~{-dz:g} 0", f"- sleep: {freeze_ms}",
                     f"- bot: cmd /entity cmd e[type={code},range=20,alive=true] rmbh taskai"]), f"- sleep: {settle_ms}",
                  f"- shot: {shot}"]
    return L


def equids_open():
    """Run 31603 verdict: only the open subjects (the bay and grey horses, the grey burro) plus the vanilla elk for scale, each on
    its own open plot (open_plots), 18 blocks apart from 44.3692 south (the flat stretch: the player stood at y 115 at every pen
    of run 31603). Camera 3.5 up (eye about 5.1 over the floor); the side pose due east looking west, the three-quarter pose
    south-east looking north-west; pitch aimed at the animal's middle."""
    import math
    R = "realworldassets:"

    def poses(d, mid, both=True):
        p = round(-math.degrees(math.atan2(5.1 - mid, d)), 1)
        a = d / math.sqrt(2)
        out = [("side", d, 0, 270, p)]
        if both:
            out.append(("34front", round(a, 2), round(a, 2), 315, p))
        return out
    # run 38676 verdict: the burro accepted (no more burro shots); the horses a block further off (the bay walked to the frame
    # edge), frozen 0.15 s after the spawn and shot 0.75 s after that
    # run 7193: under load (both rig lanes busy) the elk, a horse and the burro walked a block or two before the AI came off and
    # were cut at the frame's edge: every camera about 20 % further off, so a step toward it still fits
    S = [("equids-01-elk-yardstick", "game:deer-elk-adult-female", 34, poses(9.0, 1.2, both=False)),
         ("equids-02-horse-bay", f"{R}horse-bay-adult-male", 34, poses(9.5, 1.0)),
         ("equids-02-horse-grey", f"{R}horse-grey-adult-female", 34, poses(9.5, 1.0)),
         # user review of run 53583: the burro's legs and head reworked with the horse's, so it is shot again (5.5: run 38676's
         # three-quarter shot from 6.0 was 2.6 % of the frame)
         ("equids-03-burro-grey", f"{R}burro-grey-adult-male", 34, poses(6.8, 0.8))]
    return open_plots(44.3692, -124.0925, 24, S, freeze_ms=150, settle_ms=750, purge=4)


def mammals_open(only=None):
    """Mammals run 30960 verdict: only the open subjects (cougar female, Steller bull, harbor seal bull; the coyote was removed) plus the
    vanilla wolf for scale, each on its own open plot (open_plots, the shot template's plate pattern), 24 blocks apart from 44.3706
    south (the canids pens' ground). The camera goes to the equids' 3.5 hover, then 2.5 down by a relative /tp (eye about 2.6 over
    the floor: 3.5 gave 40 degree top views at these distances), a side pose due east looking west and a three-quarter pose
    south-east looking north-west, pitched at the animal's middle; a narrow fov by size. only: a list of (name, suffixes) for a
    cheap test run."""
    import math
    R = "realworldassets:"

    def poses(d, mid, both=True):
        p = round(-math.degrees(math.atan2(2.6 - mid, d)), 1)
        a = d / math.sqrt(2)
        out = [("side", d, 0, 270, p)]
        if both:
            out.append(("34front", round(a, 2), round(a, 2), 315, p))
        return out
    S = [("mammals-01-wolf-yardstick", "game:wolf-eurasian-adult-male", 30, poses(5.0, 0.5, both=False)),
         ("mammals-03-cougar-female", f"{R}cougar-adult-female", 32, poses(5.0, 0.45)),
         ("mammals-03-cougar-male", f"{R}cougar-adult-male", 32, poses(5.5, 0.5)),   # (run 53760 verdict: both sexes)
         ("mammals-04-stellersealion-male", f"{R}pinniped-stellersealion-male", 30, poses(6.5, 0.5)),
         ("mammals-05-harborseal-male", f"{R}pinniped-harborseal-male", 26, poses(4.5, 0.3))]
    if only:
        keep = dict(only)
        S = [(n, c, f, [p for p in ps if p[0] in keep[n]]) for n, c, f, ps in S if n in keep]
    return open_plots(44.3706, -124.0925, 24, S, cam_drop=2.5, freeze_ms=150, settle_ms=900, purge=4, freeze_seq=True)   # (the equids' 38676 timing)


# the shots still open (run 18029 verdict: the coyote accepted too; the harbor seal only)
MAMMALS_OPEN_NOW = [("mammals-05-harborseal-male", ("side", "34front"))]


def pinnipeds():
    """Per species a pen for the bull (the elephant bull's r 6: 4.6 blocks long, it pressed into an r 4 ring and climbed it) and
    one for the cow with her pup, r 4 (inner 7: in r 2-3 pens the wide hitboxes touched the rails and the animals got lifted over);
    the wolf yardstick shares the harbor bull's pen."""
    A = []
    for sp in ("harborseal", "californiasealion", "stellersealion", "elephantseal"):
        big = sp == "elephantseal"
        ents = [f"realworldassets:pinniped-{sp}-male"] + (["game:wolf-eurasian-adult-male"] if sp == "harborseal" else [])
        wolf = [("wolf-eurasian", "pen-wolf-yardstick")] if sp == "harborseal" else []
        # close shots (run 47160: in the big pens the animals filled under 15% of the frame): broadside and a three-quarter front
        # of every adult and one of each pup at fov 38. Run 2675: from 1.8 up and 5 blocks out the views were about 45 deg down and
        # read as top views, so the camera now stands with its feet at the animal's (eye about 1.6 up) inside the pen, 2.5-6.5
        # blocks off by size: 15-20 deg down, no rail in between
        def close(code, name, d, h=0.1, angles=((90, "side"), (40, "34front"))):
            return [("orbit", code, d, a, h, f"close-{name}-{v}", 38) for a, v in angles]
        DM = {"harborseal": (3.2, 3.0), "californiasealion": (4.0, 3.5), "stellersealion": (4.6, 4.0), "elephantseal": (6.5, 4.5)}[sp]
        mc = close(f"pinniped-{sp}-male", f"{sp}-male", DM[0])
        if sp == "harborseal":
            mc += close("wolf-eurasian", "wolf-yardstick", 3.5, angles=((90, "side"),))
        rm = 6 if big else 5 if sp == "stellersealion" else 4   # the Steller bull r 5: in r 4 it reared up on the rail (2675)
        A.append((f"pen-{sp}-male", ents, f"pinniped-{sp}-male", rm, 13 if big else 11 if rm == 5 else 9.5, wolf + mc))
        A.append((f"pen-{sp}-female", [f"realworldassets:pinniped-{sp}-female", f"realworldassets:pinniped-{sp}-pup"],
                  f"pinniped-{sp}-female", 4, 9.5, [(f"pinniped-{sp}-pup", f"pen-{sp}-pup")]
                  + close(f"pinniped-{sp}-female", f"{sp}-female", DM[1])
                  + close(f"pinniped-{sp}-pup", f"{sp}-pup", 2.5, 0.1, ((60, "34front"),))))
    return pens(44.3699, -124.0925, 14, A)  # south of the flee spot (44.3705) and the channel, so the later sections run clear


EQ3 = ((90, "side"), (40, "34front"), (270, "offside"))    # the off side carries the mane's drape


def _orbits(code, name, fov, d=7.0, h=2.6, angles=EQ3):
    # run 24052: the burro's back is under the 2-high rail's sightline from 2.6 up; burros and burro foals use h=3.6 (BURRO_H)
    """Close shots placed round the animal's facing (ShotBot orbit): broadside, three-quarter front and the off side. Run 15093
    verdict: from inside the pen the camera stood too close (heads and tails cut) or behind posts, so it now stands outside the
    r 4 walls, 7 blocks from the animal at the centre (past the ring's corners, 6.4) with its feet 2.6 up: the eye about 4.2 over
    the floor, 24 degrees down, the sightline to the hooves clears the 2-high rail; a narrow fov (horse 26, burro 22) fills the
    frame with the whole animal (calibration run 2675: 90 = broadside)."""
    return [("orbit", code, d, a, h, f"{name}-{v}", fov) for a, v in angles]


def equids():
    """Adults: the elk yardstick, the six horse coats, the two burros, each in a walled r 4 pen (inner 7 x 7) on a flat sand floor
    (walled_flat_pens), 18 blocks apart from 44.3688 south (EQ_STEP): run 15093's pens stood beside the vanilla village and its tower
    (about 44.3701), these start 120 blocks south of it. The pen camera hovers 3.5 m up 9 blocks east looking west; every coat
    also gets close shots by ShotBot orbit from outside the wall, looking over it (_orbits: broadside, three-quarter front, and
    the off side for the bay, grey and dun); the elk yardstick a broadside."""
    R = "realworldassets:"
    A = [("equids-01-elk-yardstick", ["game:deer-elk-adult-female"], "deer-elk-adult", 4, 9,
          _orbits("deer-elk-adult", "equids-01-elk-yardstick", 26, angles=((90, "side"),)))]
    for c, sex in (("bay", "male"), ("black", "female"), ("chestnut", "female"), ("grey", "female"), ("dun", "male"), ("palomino", "female")):
        A.append((f"equids-02-horse-{c}", [f"{R}horse-{c}-adult-{sex}"], f"horse-{c}-adult", 4, 9,
                  _orbits(f"horse-{c}-adult", f"equids-02-horse-{c}", 26, angles=EQ3 if c in ("bay", "grey", "dun") else EQ3[:2])))
    for c, sex in (("grey", "male"), ("brown", "female")):
        A.append((f"equids-03-burro-{c}", [f"{R}burro-{c}-adult-{sex}"], f"burro-{c}-adult", 4, 9,
                  _orbits(f"burro-{c}-adult", f"equids-03-burro-{c}", 22, h=BURRO_H, angles=EQ3[:2])))    # the brush stands on the midline
    return walled_flat_pens(EQ_LAT0, -124.0925, EQ_STEP, A, **EQ_FLAT)


EQ_LAT0 = 44.3692   # 90+ blocks south of the vanilla village by the 15093 site; run 27986: the beach rises 6 blocks past 44.3678, so
                    # the row starts 44 blocks further north and ends at 44.3679
# run 24052: the floor levelled and cleared 10 blocks round each pen (the orbit camera stands 7 off), pens 18 apart so a pen's
# clearing never reaches the one before it (the dusk shots revisit the grey and the dun); strays killed within 9 before a spawn
EQ_STEP = 18
EQ_FLAT = dict(flat=10, clear_up=6, kill=60, fresh=True)   # run 27986: kill 60 before each subject (the canids' pattern)
BURRO_H = 3.6                                   # the orbit camera's feet over a burro: the eye about 5.2 up, 33 degrees down


def equids_foals():
    """Foals and the tamed forms, as equids(): the elk calf yardstick, six horse foals and two burro foals, the tamed horse and
    burro, each in a walled r 4 pen on a flat floor, the close cameras outside the wall looking over it."""
    R = "realworldassets:"
    A = [("equids-04-elk-calf-yardstick", ["game:deer-elk-baby-female"], "deer-elk-baby", 4, 9,
          _orbits("deer-elk-baby", "equids-04-elk-calf-yardstick", 22, angles=((90, "side"),)))]
    for c, sex in (("bay", "female"), ("dun", "male"), ("black", "female"), ("palomino", "male"), ("chestnut", "male"), ("grey", "female")):
        A.append((f"equids-04-foal-{c}", [f"{R}horse-{c}-baby-{sex}"], f"horse-{c}-baby", 4, 9,
                  _orbits(f"horse-{c}-baby", f"equids-04-foal-{c}", 22, angles=EQ3[:2])))    # the foal's short mane stands up
    for c, sex in (("grey", "male"), ("brown", "female")):
        A.append((f"equids-05-foal-burro-{c}", [f"{R}burro-{c}-baby-{sex}"], f"burro-{c}-baby", 4, 9,
                  _orbits(f"burro-{c}-baby", f"equids-05-foal-burro-{c}", 20, h=BURRO_H, angles=EQ3[:2])))
    A.append(("equids-06-tamed-horse", [f"{R}tamedhorse-dun-female-adult"], "tamedhorse-dun", 4, 9,
              _orbits("tamedhorse-dun", "equids-06-tamed-horse", 26)))
    A.append(("equids-06-tamed-burro", [f"{R}tamedburro-grey-male-adult"], "tamedburro-grey", 4, 9,
              _orbits("tamedburro-grey", "equids-06-tamed-burro", 22, h=BURRO_H, angles=EQ3[:2])))
    return walled_flat_pens(EQ_LAT0, -124.0925, EQ_STEP, A, **EQ_FLAT)


def _close(code, name, d, h=0.1, angles=((90, "side"), (40, "34front")), fov=38):
    """Orbit close shots of one animal (ShotBot orbit): broadside and a three-quarter front by default, the camera's feet at the
    animal's (eye about 1.6 up: pinniped run 2675 showed 1.8 up reads as a top view)."""
    return [("orbit", code, d, a, h, f"close-{name}-{v}", fov) for a, v in angles]


WALL = "game:rock-granite"   # the solid course under the pen fence (canids and the pinniped check)


def canids():
    """The cougar beside the vanilla wolf and fox (fauna-canids-cats.yaml; our coyote was removed 2026-12-14, Fauna of the Stone
    Age's Caninae brings it). Shot at 18:40 (the cougar sleeps 8-18, lying
    flat), so the sun is low in the west: the camera hovers WEST of each pen looking east (negative distance), the animal lit from
    the front, not backlit against the sea. r 3 for one canid, r 4 for two animals or a cougar (about 2 blocks long). Each adult
    also gets a broadside and a three-quarter front from 4.5 blocks, each young one shot (the pen shots alone leave the animal
    small: pinniped run 47160)."""
    R = "realworldassets:"
    # run 14304 verdict: every pen a solid granite course with the fence on it (2 high, the cougar cannot climb it), r 6 (18650:
    # cameras 4-5 blocks from the animal; neighbouring pens 12 apart share a wall), the
    # old rings of earlier runs cleared, and every close camera inside the pen with the animal teleported back to the centre
    one = ((90, "side"),)
    pup = ((60, "34front"),)
    A = [("canids-01-wolf-fox-yardstick", ["game:wolf-eurasian-adult-male", "game:fox-red-adult-male"], "wolf-eurasian-adult", 6,
          -10.5, [("fox-red-adult", "canids-01-fox-yardstick")] + _close("wolf-eurasian-adult", "wolf-yardstick", 4.5, angles=one)
          + _close("fox-red-adult", "fox-yardstick", 4.0, angles=one)),
         ("canids-04-cougar-male", [f"{R}cougar-adult-male"], "cougar-adult-male", 6, -10.5, _close("cougar-adult-male", "cougar-male", 4.5)),
         ("canids-05-cougar-female", [f"{R}cougar-adult-female", f"{R}cougar-baby-male"], "cougar-adult-female", 6, -10.5,
          [("cougar-baby", "canids-05-cougar-kitten")] + _close("cougar-adult-female", "cougar-female", 4.5)
          + _close("cougar-baby", "cougar-kitten", 3.0, angles=pup)),
         ("canids-06-wolf-pup-yardstick", ["game:wolf-eurasian-baby-male"], "wolf-eurasian-baby", 6, -10.5,
          _close("wolf-eurasian-baby", "wolf-pup-yardstick", 2.5, angles=pup))]
    return pens(44.3706, -124.0925, 12, A, spawn_dy=-2, wall=WALL, inside=True, clear=(3, 4, 5))


def pinniped_check():
    """The harbor bull and the Steller bull riding on the canids-cats run (fauna-canids-cats.yaml "pinniped check"): r 4 and r 5
    pens south of the canid pens, the camera west, the low orbit close shots."""
    R = "realworldassets:"
    A = [("check-harborseal-male", [f"{R}pinniped-harborseal-male"], "pinniped-harborseal-male", 6, -10.5,
          _close("pinniped-harborseal-male", "check-harborseal-male", 4.0)),
         ("check-stellersealion-male", [f"{R}pinniped-stellersealion-male"], "pinniped-stellersealion-male", 7, -12,
          _close("pinniped-stellersealion-male", "check-stellersealion-male", 4.5))]
    return pens(44.3690, -124.0925, 14, A, spawn_dy=-2, wall=WALL, inside=True, clear=(4, 5, 6))   # Steller r 7 (26121: its 3/4 pulled in)


def rodents():
    """Marmots and pikas beside the vanilla hare (fauna-smallrodents.yaml): r 2 pens for one animal, r 3 for a pair; each pen shot
    at fov 30, then orbit close shots (broadside and three-quarter front of each adult, one of each young) from 2.2-2.6 blocks,
    the camera's feet at the animal's (the eye about 1.6 up is as low as the player goes), a narrow fov for the small ones
    (pikas 18-20). 11:00, camera east looking west."""
    R = "realworldassets:"
    pup = ((60, "34front"),)
    A = [("rodents-01-hare-yardstick", ["game:hare-european-adult-male"], "hare-european-adult", 2, 5.5,
          _close("hare-european-adult", "hare-yardstick", 2.4, angles=((90, "side"),), fov=28))]
    for i, k in enumerate(("hoary", "yellowbellied")):
        n = 2 + 2 * i
        A.append((f"rodents-0{n}-marmot-{k}", [f"{R}marmot-{k}-adult-male", f"{R}marmot-{k}-adult-female"],
                  f"marmot-{k}-adult-male", 3, 6.5,
                  _close(f"marmot-{k}-adult-male", f"marmot-{k}-male", 2.6, fov=28) + _close(f"marmot-{k}-adult-female", f"marmot-{k}-female", 2.6, fov=28)))
        A.append((f"rodents-0{n + 1}-marmot-{k}-pup", [f"{R}marmot-{k}-baby-female"], f"marmot-{k}-baby", 2, 5.5,
                  _close(f"marmot-{k}-baby", f"marmot-{k}-pup", 2.2, angles=pup, fov=24)))
    A.append(("rodents-06-pika", [f"{R}pika-adult-male", f"{R}pika-adult-female"], "pika-adult-male", 3, 6,
              _close("pika-adult-male", "pika-male", 2.6, fov=20) + _close("pika-adult-female", "pika-female", 2.6, fov=20)))
    A.append(("rodents-07-pika-pup", [f"{R}pika-baby-male"], "pika-baby", 2, 5.5, _close("pika-baby", "pika-pup", 2.4, angles=pup, fov=18)))
    return pens(44.3699, -124.0925, 10, A, fov=30, spawn_dy=-2)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "pinnipeds"
    print("\n".join({"pinnipeds": pinnipeds, "equids": equids, "equids-foals": equids_foals, "canids": canids, "rodents": rodents,
            "pinniped-check": pinniped_check, "equids-open": equids_open, "mammals-open": lambda: mammals_open(MAMMALS_OPEN_NOW),
            "mammals-open-test": lambda: mammals_open([("mammals-03-cougar-female", ("side",)), ("mammals-05-harborseal-male", ("side", "34front"))])}[which]()))
