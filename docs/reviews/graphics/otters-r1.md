# Otters, round 1 (new-otters, 2026-12-14)

Two new animals for the fauna push (FAUNA-2026-12-14.md): the **North American river otter** (*Lontra canadensis*) and the
**sea otter** (*Enhydra lutris*), each adult (male, female) and pup. Rubric and steps: WORKFLOW.md.

## Files

| What | Where |
|---|---|
| shapes, skins, animations | `tools/assets/fauna/make_otters.py` → `shapes/entity/animal/otter/{riverotter,seaotter}-{adult,pup}.json`, `textures/entity/animal/otter/{riverotter-adult,riverotter-pup,seaotter-male,seaotter-female,seaotter-pup}.png` |
| entities, creature items, names | `tools/assets/fauna/make_otters_entity.py` → `entities/animal/{riverotter,seaotter}-{adult,pup}.json`, `itemtypes/creature/creature-otter.json`, `lang/parts/otters.json` (merge_lang.py run; en.json left for the coordinator to commit) |
| offline sheet | `tools/assets/fauna/make_otters_sheet.py sheet --round 1` → `reference/photos/graphics/otters/r1/` (`_contact.png`, one triptych per form, `*-floatback.png`); `poses` → every animation per form |
| rig scenario | `tools/assets/fauna/make_otters_scenario.py` → `tools/clientrig/scenarios/fauna-otters.yaml` |
| reference photos | `reference/photos/graphics/otters/photos/` + `sources.txt` (Commons, open licences; untracked) |

## What they are

* **River otter**: 1.12 m (male) / 1.04 m (female) nose to tail tip, pup 0.6 m. Long low tube (chest, body, hip boxes
  stepping up to the hip), flat broad head, small round ears, short legs with webbed paddle feet, a thick tail in three
  segments tapering to a point (about 40 % of the length). Sleek dark brown (#3f2e22 back to #6f5844 belly) with the pale
  grey-buff throat and lips, a lighter wet sheen along the upper flank, dark feet, tail darkening to its tip.
* **Sea otter**: 1.38 m (male) / 1.22 m (female), pup 0.62 m. Heavier barrel body, short flattened tail (two segments,
  about 25 %), big splayed hind flippers, small forepaws; dark brown body, the frosted pale head of older animals (males
  paler and further back than females), sparse pale guard-hair tips. The pup is the buff "natal fur" colour.
* Size per form: `SIZE` in make_otters_entity.py (real length / model length): river otter 0.924 / 0.858, pup 0.529; sea
  otter 1.032 / 0.912, pup 0.487. 64 px wide textures at 2 px per voxel like the vanilla raccoon; 19-20 boxes each.

## Behaviour (all JSON: vanilla tasks plus the Asset Pack's generic pinniped tasks)

* River otter: habitat Land, like the pinnipeds (vanilla floats a Land animal only while it moves): lope on land (walk,
  run), head-up dog-paddle when swimming (swim, swimfast), `swimidle` when afloat and still (Idle + Swim controls),
  periscope stand on its hind legs, rest, sleep curled, sniff. Flees to water from players and predators
  (`pinnipedtosea`, seekingRange 12, walks back when more than 14 blocks from water), flees on land otherwise, hauls out
  on a bank when nobody is near (`pinnipedhaulout`, chance 0.04), bites back when hurt (aggressiveondamage 0.6, 2.5 dmg).
* Sea otter: habitat **Sea** (no gravity while swimming, wander picks water only): the signature **floating on its back**
  (`floatback`: an idle task afloat for 20-120 s plus the Idle + Swim control trigger, so any still sea otter at the
  surface lies on its back, forepaws on its chest, head raised, hind flippers up), moves slowly on its back
  (`swimback`), flees belly-down (`swimfast`). Hauls out rarely (chance 0.003, cooldown 3-15 min) and goes back to sea
  (`pinnipedtosea` with maxDistanceFromWater 0 and chance 0.002).
* Pups follow their mother (`stayclosetoentity` on `*-adult-female`), grow up in 30 days; no breeding (the spawner keeps
  the numbers, like the pinnipeds).
* Drops: `game:bushmeat-raw`, `game:hide-raw-small` (sea otter adult: `-medium`), `game:fat`. Decays to `game:carcass-small`
  (pups `-tiny`). Sounds: vanilla raccoon idle/hurt/death and pup sounds, pitched up (river otter 1.35) or less (sea otter
  1.1); no new sound files, so no credits.

## Offline checks

* validate.py and assetcheck.py: no otter issues (the creature item's held pose keys are set for `-pup-` codes).
* stylecheck.py entity: all five skins `ok` (river otter flat 0.44 after raising the fur grain; first pass was 0.48 OFF).
* Sheet `reference/photos/graphics/otters/r1/_contact.png`: beside the vanilla raccoon and fox at the same px/block the
  otters read lower and longer, with the same flat-lit box style, stepped fur grain and value range; the river otter's
  bib and the sea otter's frosted head carry identity at a distance. Floatback renders read belly-up with the head raised.

## Rig run

Queued `20261214-233511-65402-fauna-otters` → `reference/photos/graphics/otters/r1-game/`. Shots: raccoon yardstick;
river otter male side and three-quarter, pup three-quarter; sea otter male side and three-quarter, female side, pup
three-quarter (ashore, open plots); then in the tidal channel south of Waldport: sea otter male, female and pup floating,
river otter swimming.

**Run 1 (`20261214-233511-65402`, `reference/photos/graphics/otters/r1-game/20261214-233511-65402-fauna-otters/`,
grade crops in its `grade/`)**: 271 steps passed, no asset errors in the log. shotcheck 7 PASS, 5 FAIL:
* PASS: raccoon yardstick, river otter male side, river otter pup 34front, sea otter male side and 34front, sea otter female
  side, sea otter pup 34front (5-14 % of the frame).
* FAIL: river otter male 34front (spawned and frozen per the chat log, but not in frame: no cause found, retried);
  all four water shots: the tidal channel at 44.3711 -124.0925 is dry sand in the rig world, so the animals spawned into
  the sand.
* In-game look: proportions and silhouettes read right beside the raccoon; the sea otter's frosted head and the river
  otter's bib read too pale in game light, and the skins read smoother than the raccoon's. Fixed after the run: frost
  `#a69a86` at 0.72, bib `#988870`, stronger stepped fur grain (stylecheck flat 0.34-0.42, still all ok).

**Run 2 (`20261215-012815-25314`, `reference/photos/graphics/otters/r1-game-2/20261215-012815-25314-fauna-otters/`, grade
crops with run 1 on the left in its `grade/`)**: 351 steps passed. shotcheck 7 PASS, 6 FAIL. The r1 shapes with the
toned-down pale parts and stronger grain (the r2 batch was not in the tree yet).
* The river otter's first spawn failed again (the side shot this time; run 1 lost the three-quarter): the first spawn of an
  otter code in a run does not show. Run 3 spawns every code once as a warm-up.
* **Afloat: a Sea-habitat animal sinks.** The pool worked (WorldEdit fill with the water held placed all 98 blocks), but the
  sea otter lay on its back on the pool's floor, 2 blocks down. Vanilla gives no lift: PModuleGravity stops for habitat Sea
  once the animal is Swimming, but PModuleInLiquid only rises on controls.Jump or a fly vector (set only while a path is
  being walked), so the animal keeps whatever depth its fall carried it to. A natural spawn will do the same (and the
  pinnipeds, as mammals-r1 saw). This needs C#: see the open questions. Run 3 shoots the floating look in a shallow pool
  (water-still-2 over the floor), so the pose can be judged meanwhile.
* The river otter, AI on, swam out of frame (0 %); run 3 takes the AI off.
* Framing: the water poses were aimed at the floor with eye 2.6; run 3 aims with the measured 2.29.

**Run 3 (`20261215-025158-61394`, `reference/photos/graphics/otters/r2-game/20261215-025158-61394-fauna-otters/`, grade
crops beside run 2 in its `grade/`)**: 356 steps passed; shotcheck 12 PASS, 1 FAIL (the floating pup's three-quarter
camera, at 2.8, stood inside the 5 x 5 pool and dropped into it; moved to 3.4). The warm-up worked: every first otter
spawn showed. The r2 batch (per-segment caps, crown, small eyes, toed paws):
* Sea otter: rounder from the front, the frost now fades across the neck, the eye no longer a hole; but the per-segment
  caps read as separate planks along the back, the crown reads as a slab on the head, and the nose is still a heavy T.
  In-game grade (beside the raccoon): **3.25**.
* River otter: longer, lower, the back nearer one line, paws read; but each cap shows its own ledge line (caterpillar
  again in three-quarter light). **3.5**.
* Floating look (shallow pool): the sea otter lies on its back with the belly just awash and the forepaws on the chest,
  head up, the hind flippers raised: the signature pose reads. The river otter in the water plays swimidle (3.4 % of the
  frame, small).

**Run 4 (`20261215-042648-49981`, out `reference/photos/graphics/otters/r3-game/`)**: checklist 10's update (one continuous
back cap per back line, reaching 0.8 into the segments, ledges painted in the side colour a shade darker),
`realworldassets.floatatsurface` on the sea otter (depth 0.28 adult, 0.12 pup; 68315d3c) and the deep-pool proof shot
(2 deep, AI 3 s then off, shot, the same camera 4 s later).

**Run 4 result** (`reference/photos/graphics/otters/r3-game/20261215-042648-49981-fauna-otters/`, crops beside run 3 in
`grade/`): 414 of 415 steps (the one failure a locked screenshot file in the rig); shotcheck 12 PASS, 2 FAIL, 1 no plate.
* **floatatsurface is stable but rides too low** (coordinator's read, agreed). In `otters-15-seaotter-male-deep-side`
  and `-later-side` (2 deep, AI off, 4 s apart) the sea otter keeps the same height and position: no sinking, no drift,
  only the floatback bob. But the body sits mostly under the surface (belly line under water, not awash), and since the
  otter landed at the surface the shot does not prove the behaviour lifts it. The FAIL on that shot is the floor shadow
  reaching the frame's bottom.
* Fix (5ea714b7): depth 0.17 adult, 0.05 pup. The adult cannot go lower: the game calls it swimming only while
  `floor(Y + SelectionBox.Y1 + 0.66*Y2)` is a liquid block, i.e. depth > 0.277 - 0.125 = 0.152 for the 0.42 hitbox
  (pup 0.145 - 0.125 = 0.02); under that the otter leaves "swimming", floatatsurface stops and gravity takes it. The
  rest of the rise is visual: FLOAT_LIFT (model offset in floatback/swimback) 1.5 voxels adult, 0.6 pup (was 0.6/0.4).
* Continuous caps: the sea otter's back now reads as one rounded back, the river otter's as one line (a single cap ledge
  instead of a ledge per segment). Grades: sea otter ashore 3.25, floating 3.5, river otter 3.5.
* Scenario faults fixed for run 5: a pup killed in the shallow pool lay on (the purge clears only the air) and was shot as
  the river otter; the floating pup drifted off-centre with 1.5 s of AI.

**Run 5 plan** (r4 batch bad17b73: rounded sea otter crown, eyes set forward 2x2 with catch-light, diamond nose pad,
pale whisker pads, land hunch, mitt forepaws, webbed hind flippers with toes, river swimidle at fov 17; plus 5ea714b7):
* Floor-spawn float test: `otters-15-seaotter-male-deep` spawns on the deep pool's floor (2 deep) with AI off at once,
  shots at +3 s and +7 s. Pass = the otter at the surface in both, belly just awash, same height.
* The sea otters' floating looks (male side/34front, female side, pup 34front) move to the deep pool; the river otter
  stays in the shallow pool. Every otter code is removed before each water pose.

**Run 5 result** (`reference/photos/graphics/otters/r4-game/20261215-054614-52257-fauna-otters/`, crops beside run 4
in `grade/`): 455 of 455 steps; shotcheck 10 PASS, 4 FAIL, 1 no plate. The 4 FAILs are the four deep-pool float looks
(11 x2, 12, 13): each box runs to the frame's bottom because the otter's shadow on the pool floor counts as subject.
No leftover otters in any water frame.
* **Floor-spawn test passes: it rose and held.** The otter was spawned 0.5 above the deep pool's floor (1.5 under the
  surface) with its AI off at once; at +3 s it lies at the surface, and +7 s is the same frame (no drift, no sinking).
  That matches maxRise 0.025/tick: about 1.2 blocks in about 2.4 s.
* **The look with the lift:** chest, forepaws, head and raised hind flippers clear the surface; only a thin tinted strip
  under the back and hips shows below the waterline (run 4: the whole lower body under). Female (12) and pup (13) read the
  same. Floating 3.75.
* Ashore: the hunch works (the back arches from a low head to a high hip, no longer a brick), 3.25. Faults in game: the
  2x2 eye with its wrap onto the front face reads as one dark hole, the catch-light is lost; the diamond nose reads as a
  cross head-on; the head droops too far nose-down; the continuous back cap reads as a darker plank laid on the back.
* River otter: unchanged ashore, 3.5; the swim frame (fov 17) now shows the real river otter (run 4 shot a dead pup):
  head and ears above the water, the body under it, reads well.
* r6 (built, run queued): sea otter eye one texel wide and two tall on the side, the upper texel a dull catch-light, no
  wrap; the nose a flat bar (4 texels on the front's top row and the top's front row); idle neck rz 10 to 5; caps split at
  the joints (checklist 10: a cap must not span two animated elements; each segment its own cap at the group's height and
  width, cut at the child's pivot, flush, inner ends unfaced), for the river otter too; ledge tops at the side colour x
  LEDGE_K 0.74; the deep pool's floor in vanilla muddy gravel so the floater's shadow stays out of shotcheck's subject box.
  densitycheck otter: 0 findings; stylecheck 0 outside the bands; shapecheck --scenario 0.

**Run 6 (43750), coordinator's grades:** floating 3.75, ashore 3.3, river otter 3.5. The float holds, the 1x2 eye and the
dark pool floor work. The split caps were worse (two or three planks with steps), the river otter's vertical nose bar read as a
slot, the sea otter's head as a long pale tube. Empty frames: river pup 34front and river swim; the pup float at 1.6 %.

**r7 (built and queued, run id in the handback):**
* Trunk: one box per segment, no caps or belly strips (vanilla's fox); the neck's top strip gone too. The roundness is
  painted (brief, methodology review 5): sides from +8 % at the back to -12 % at the belly, the top +4-10 % with the midline
  lightest, the belly face -14 %; the head at half that. Ledges are only painted where a crown sits (LEDGE_K).
* Flat-colour side render over `photos/seaotter-side.jpg` (Commons, Gregory Smith, CC BY-SA 2.0; trunk length matched, rump
  to chest front): the model's trunk stood about 20 % too deep for its length, so the sea otter's segment tops came down
  0.5 (chest 4.7, body 4.8, hip 4.3; neck top 4.45). The photo's belly is hidden by the ice, so this is a lower bound.
* Sea otter head, measured (not estimated):
  - `photos/seaotter-profile.jpg` (Commons, "California Sea Otter - Enhydra lutris nereis, Elkhorn Slough", CC BY 2.0):
    length (nose tip to the back of the skull, along the head's axis) / height (crown to throat) = 193 / 135 px = 1.43;
    the eye at 0.51 of the length from the nose, the ear at 0.91.
  - `photos/seaotter.jpg` (front): width across the cheeks / height = 240 / 190 px = 1.26; nose pad / head width = 0.25.
  - So length / width = 1.43 / 1.26 = 1.13. Model: nose to skull back 4.1, width 3.9, height 3.05: L/W 1.05, L/H 1.34.
  - Muzzle 0.95 long (1.35 before, -30 %), 0.6 ahead of the face; head hw 1.95 over a neck of 1.6 (widest at the
    cheeks); crown one texel high, inset 0.5 on every side; ears moved back to 0.9 of the length; the eye at 0.4-0.5.
  - The frost now fades out over 2 voxels behind the head instead of running down the neck to the chest.
* River otter head: crown one texel high, inset 0.5 on every side; muzzle 1 voxel under the forehead, 4 texels wide; the
  nose pad 2 texels on the front's top row and 2 on the top's front row (a trapezoid in the 3/4 view), pale whisker pads
  either side and under it, the chin's front a dark lip line.
* Rig: every land freeze and the water freezes stop the walking tasks by id (`stoptask`: fleeswim, tosea, fleeland,
  haulout, wanderswim, wanderland, and staynear on the pups, new id), then `rmbh taskai`, then `stopanim` walk/run/sniff, in
  40 ms cmdseq steps; 3 s after every camera drop; the pup float at fov 14 (about 4.7 % expected); the deep shot aimed where
  the otter floats (mid 0.0, as the floating looks).
* Checks: shapecheck --scenario 0, densitycheck 0, stylecheck 0 outside the bands, assetcheck OK.

**Run 7 (49791), coordinator's grades:** sea otter floating 3.75, ashore 3.4 (3.3), river otter 3.45 (3.5), sea otter pup
3.3. The one-box trunk painted round ended the stacked plates. Faults: the river otter's head telescoped (head, muzzle, nose:
a platypus); its legs thin posts on plates; the sea pup's black nose bar read as a gaping mouth; the sea otter's pale head a
can with a hard ring at the neck and a flat face. Rig: the river otter still moved after the stoptask freeze (eleven steps
took 3 s, and "player" is among its predators, so it fled the camera at 3.4); river side off-frame, river pup 0.7 %, river
swim empty, the male float 34front under the size floor.

**r8 (built and queued, run id in the handback):**
* River otter, measured from `photos/riverotter-side.jpg` (Commons, "Wet Otter Walking (17777935590)", CC BY-SA 2.0; a true
  profile) and `photos/riverotter.jpg` (front):
  - head length (nose tip to the skull's back behind the ear) 227 px; muzzle (stop to nose tip) 70 px: muzzle / head length
    0.31; the eye at 92 / 227 = 0.41 of the length, the ear at 0.87; head depth at the ear 165 px (length / depth 1.38).
  - width: riverotter.jpg's cheek-to-cheek width is 3.6 nose-pad widths; the profile's nose pad, scaled by the front
    photo's pad aspect (1.6), is about 61 px wide, so the head is about 220 px wide: length / width about 1.0 (an estimate
    through the nose pad; the photos have no top view).
  - belly clearance: about 30 px under a trunk 315 px deep at the forelegs (0.1; on a slope, so up to about 0.2).
  - Model: head one box, 3.6 nose to skull back by 3.0 wide (hw 1.5 over a neck of 1.3; L/W 1.2), no crown; muzzle 1.25
    long (0.35 of the length) and 2.0 wide, one texel narrower a side, a voxel under the forehead; jaw 0.1 narrower than the
    muzzle a side; the eye at 0.42; ears at 0.8-0.94.
  - Legs: everything above them 0.45 lower, so the belly is 0.95-1.1 over the ground (was 1.4-1.55; 0.36 of the trunk's
    depth); the visible leg about 0.6 (was 1.0, about -40 %, between the coordinator's -25 % and the photo); legs 1.6-1.7 by
    1.34-1.54 (were 0.9-1.2 by 0.84-1.04); paws barely wider than the legs (no plates).
* Sea otter head: the front half-voxel is a separate face box one texel lower and one texel in at the sides (the face's edge
  rounds instead of a flat disc); the frost fades over 3 texels centred on the head's back face (was a ring).
* Pups (brief rule 4): eyes one dark-mid texel (0.55 of the ground), no black; the sea pup's nose a dark-mid pad 2 texels
  over the muzzle's top corner and a 1-texel mouth line, no black bar.
* Rig: the Rig notes' far freeze on every pose, land and water: camera 25 up over the same spot, spawn and freeze there
  (stoptask on the tasks that move it where it stands: wanderland, fleeland, tosea on land; wanderswim, fleeswim, haulout
  in water; staynear on pups; then rmbh taskai and stopanim), camera back with the same tp and drop. Water animals
  frozen at once too (floatback and swimidle come from the swim controls). Drop wait back to 0.6 s. Time: the raccoon
  yardstick, the female ashore and the retired floor-spawn test dropped (scenariocheck estimate 11 min against 13 for run
  49791's 25 min). Male float at fov 22.
* Checks: shapecheck --scenario 0, densitycheck 0, stylecheck 0 outside the bands, assetcheck OK.

**Adopting floatatsurface (for the pinniped, beaver and other swimming agents).** Add
`{"code": "realworldassets.floatatsurface", "depth": D}` to the entity's **server** behaviours, after `controlledphysics`
(the otters: `repulseagents`, `controlledphysics`, then `floatatsurface`, before `despawn` and `health`); optional `maxRise` (default 0.025 blocks
a tick) sets how fast it rises. It eases the body toward `surface - depth` and only acts while the animal is alive, swimming
and not jumping or flying (`FlyVector.Y == 0`), so it never fights the AI's dives. Choose `depth` just above the swim
threshold, or the animal leaves "swimming", the behaviour switches off and gravity takes it: the game calls an entity
swimming while the block at `floor(Y + SelectionBox.Y1 + 0.66 * SelectionBox.Y2)` is liquid, so you need
`depth > Y1 + 0.66 * Y2 - 0.125` (the 0.125 is the top water block's 7/8 surface): 0.152 for the adult sea otter's 0.42
hitbox (depth 0.17), 0.02 for the pup's 0.22 (depth 0.05). That leaves the body lower than it looks right, so raise the
model, not the physics: a constant offset on the root in the floating animations (`FLOAT_LIFT` in make_otters.py: 1.5 voxels
adult, 0.6 pup, applied in floatback and swimback) lifts the chest, forepaws and head clear while the hitbox stays wet.
Prove it as run 52257 did: spawn the animal on the floor of a 2-deep still-water pool with its AI removed at once, and shoot
at +3 s and +7 s from one camera; it should be at the surface in both, at the same height.

### Method notes

Shape before paint; every change checked offline first (OTTERS_OUT scratch builds, entityrender) and only written into
the tree when no run of mine was building. Each rig finding went straight into the scenario generator rather than the
yaml: the warm-up spawn (the first spawn of a code doesn't show), eye height 2.29, a 3.5 start hover, a pool on its own
plot instead of mapped water, cameras outside the pool. The pool runs showed that a Sea-habitat animal has no lift in
vanilla, which became the floatatsurface behaviour; a staged shallow pool let the floating look be judged meanwhile. My
offline self-scores ran about 1 point over the in-game read: judge from in-game three-quarter crops only.

## Self-scores (r1, offline; superseded by the in-game grades above)

| Line | River otter | Sea otter | Evidence |
|---|---|---|---|
| Silhouette | 4.5 | 4.5 | Low long tube, tapering thick tail, flat head (river); barrel body, short paddle tail, big hind flippers, round frosted head (sea); both read as otters, not ferrets or seals, at sheet scale |
| Palette fit | 4.5 | 4.5 | Muted browns inside vanilla's mammal bands (stylecheck ok, sat 0.31-0.39); no saturated hues |
| Value/contrast | 4.5 | 4.5 | p2 34-52, p98 119-159: dark animals like the vanilla bear/raccoon shadow side; the pale throat (river) and head (sea) are the one strong value break, as in life |
| Pixel style | 4.5 | 4.5 | 2 px per voxel, stepped grain, gutters bled, no gradients across seams (3D-painted over the body so countershading runs across box joins) |
| Detail/identity | 4.5 | 4.5 | Bib, whisker pads, nose pad, wet sheen, darker tail tip (river); frost by age and sex, grizzle, buff pup (sea) |
| Model craft | 4.5 | 4.0 | 19-20 boxes, pivots at joints, no z-fighting (child faces hidden at joins); the sea otter's body is still a little brick-like from the side |
| Animation | 4.5 | 4.5 | Lope with spine flex, tail undulation, periscope stand, curled sleep; floatback with grooming forepaws and breathing; swimback; all verified offline per frame (poses sheet) |
| In context | 4.0 | 3.5 | Ashore (run 1) both read as otters at the raccoon's scale; the pale parts were too bright and the grain too soft (fixed, not yet seen in game). Afloat has not been seen yet: run 2 has the pool shots, and the float height (FLOAT_LIFT 0.6 / 0.4 in make_otters.py) is the main unknown |

## For the coordinator

### Spawn rows (Wildlife.cs)

River otter, an `Own` row (heights in metres, prefix matches the adult-female spawn conditions in riverotter-adult.json):

    ("riverotter-",   -5, 2000,  -2, 19, 0.30f, 1.00f, 1.00f, 1f),

Rivers, lakes, marshes, estuaries and the outer coast from sea level to about 2000 m (Sierra lakes); rain at least 0.3
keeps it out of the desert basins; no forest or shrub limit (riparian woodland). The entity file spawns it only *in*
water cells (`game:water-still-7`, `realworld:riverwater-*`, `game:saltwater-still-7`, surface tries), so it appears on
rivers and ponds and hauls out itself.

Sea otter: not an Own row (heights would let it climb). It wants the pinnipeds' treatment: the `Pinnipeds()` pass only
matches paths starting `pinniped-`; please extend it to `seaotter-` (MaxY = RelativeY(8 m), bottom stays at the sea's
surface; the file's band is 0.98 to 1.02, cells `game:air` + `game:saltwater-still-7`, surface tries, temp 7 to 17).
Note its spawn conditions allow `game:air` like the pinnipeds (a beach at the water's edge); since its habitat is Sea it
heads back to the water from there.

### Range boxes (S, N, W, E)

Own rows have no lat/lon range check today (ModFauna's Box/InRange applies to mod animals only). Both otters need one:

* Sea otter, California (Half Moon Bay to Point Conception, the southern sea otter's range): `B(34.40, 37.55, -122.60, -120.40)`
* Sea otter, Washington outer coast (Olympic Peninsula, Destruction Island to Neah Bay / Cape Flattery):
  `B(47.30, 48.42, -124.80, -124.20)`
* Sea otter: Oregon has no resident population (a few strays); leave it out. Channel Islands: San Nicolas Island has a
  small translocated colony (since 1987, about 100 animals): `B(33.20, 33.30, -119.60, -119.40)` from the ChannelIslands
  list. Your call whether to include it.
* River otter: all of WA and OR and northern California including the Sierra, the Delta and the coast; not the desert
  or the Great Basin (the rain floor does that), absent from the Channel Islands, rare south of the Transverse Ranges.
  A simple box: `B(35.0, 49.0, -124.8, -116.5)` (south limit around Morro Bay / the southern Sierra).

### Zoo (config/zoo.json)

* River otter → `wetland` habitat (zone `nwforests`, the fresh pond, size 8).
* Sea otter → `coast` habitat (zone `coast`, the Sea Lion Cove with its salt strip, size 6), beside the pinnipeds. With
  habitat Sea it needs the salt water to stay in; on the strip it will mostly float on its back, which is the point.
* Both carry the pinniped tasks, so the zoo's `rwzoo` attribute (pinnipedhaulout ignoring visitors) works for them as for
  the seals.

### Open questions

0. **Sea otters (and the pinnipeds) sink in deep water** (run 25314). They need an Asset Pack entity behaviour that holds a
   swimming animal at the surface, e.g. `realworldassets.floatatsurface` {depth}: server side, while Swimming and alive and
   not moving under a path, find the liquid's surface over the animal (the first non-liquid block up, plus the top block's
   LiquidLevel / 8) and add motion.Y toward surface - depth (clamped about 0.02 a tick, damped), the reverse of
   PModuleInLiquid's clamp for Underwater animals. With it the sea otter's floatback would ride at the surface; FLOAT_LIFT
   then sets how high the belly shows. I can't write C#; I'll add the behaviour to the otter JSONs once it exists.

1. A range check for own animals (or a way for the Own/Pinnipeds rules to take boxes): otherwise sea otters spawn
   anywhere on the cold coast within temp 7 to 17, including Oregon.
2. en.json: merge_lang.py added the otter keys; it is yours to commit.
3. Sea otter float height: FLOAT_LIFT in make_otters.py sets how high the on-its-back model rides; the rig run will tell
   whether it sits in or on the water.
