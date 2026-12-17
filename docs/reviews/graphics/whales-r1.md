# Graphics push: whales, round 1 (new-whales)

New: gray whale (adult, calf), humpback whale (adult, calf), orca (bull, cow, calf), for the open sea off Washington, Oregon
and California. Brief: FAUNA-2026-12-14.md; workflow and rubric: WORKFLOW.md.

## What was built

| Form | Length | Shape / skin | Elements (faced) | Skin px |
|---|---|---|---|---|
| graywhale-adult | 13.5 m | shapes/textures `entity/animal/whale/graywhale-adult` | 99 (92) | 768x784 |
| graywhale-calf | 4.8 m | `.../graywhale-calf` | 83 (76) | 320x320 |
| humpback-adult | 14.0 m | `.../humpback-adult` | 101 (94) | 896x880 |
| humpback-calf | 4.5 m | `.../humpback-calf` | 84 (77) | 320x368 |
| orca-male | 7.5 m, 1.8 m straight dorsal fin | `.../orca-male` | 85 (78) | 512x496 |
| orca-female | 6.2 m, 0.9 m falcate fin | `.../orca-female` | 85 (78) | 384x432 |
| orca-calf | 2.5 m | `.../orca-calf` | 66 (59) | 256x176 |

All at true size: 1 block = 1 m, size 1, 2 texels a voxel like vanilla's animals (stylecheck `dens` 1.00 on all seven).

- Generators (all `tools/.venv/Scripts/python.exe`):
  - `tools/assets/fauna/make_whales.py`: shapes, animations, skins.
  - `make_whales_entity.py`: entities/mammal/{graywhale,humpback,orca}.json, itemtypes/creature/creature-whales.json (creative
    inventory), lang/parts/whales.json (then `tools/assets/merge_lang.py`; en.json left for the coordinator to commit).
  - `make_whales_sounds.py`: sounds/creature/whale/ and realworldassets/CREDITS-WHALE-SOUNDS.md.
  - `make_whales_sheet.py`: offline sheets.
  - `make_whales_scenario.py`: tools/clientrig/scenarios/fauna-whales.yaml.
- Model. Each body is a spindle of sections along the profile's control points. Per section there is a belly box, and the middle
  and back tiers are split into left and right halves. Every box is pitched to its own line of the side profile and the halves
  are yawed to the width, so the outline is smooth from the side and from above (one box per tier stair-stepped in the top view).
  Fins and flukes come from a planform: per tier a front box laid along the leading edge and a rear box along the trailing edge,
  the tiers halving toward the tip, then a cap. The edges are straight lines, not steps. That gives the orca bull's tall
  triangle, the cow's falcate fin, the humpback's small fin on its hump, and swept flukes with a notch. Gray whale: hump plus
  eight dorsal knuckles. Humpback: three rows of head tubercles and 4.3 m flippers in three segments. Hierarchy: root > front >
  head and root > rear > stock1 > stock2 > fluke. These are faceless pivots, so the stroke runs as a wave down the body.
- Skins are painted in 3D (every texel knows its rest-pose point), so patterns cross the box seams.
  - Gray whale: slate grey, with pale flecks and spots in clusters, faint rings, barnacle crusts with a few orange lice on the
    head and back, and short pale scratches.
  - Humpback: black-grey, with the white pleated throat and belly, white flippers below and along the edges, white fluke
    undersides with dark blotches, and grey rake scars.
  - Orca: eye patch rising to the rear, white chin, throat, belly and flank lobe, a grey saddle, white fluke undersides. The calf's
    white is orange-tinted, as in a young calf.
  - All seven are inside vanilla's entity bands (stylecheck entity: vd 13.9-16.9).
- Animations:
  - All forms: idle, swim, swimfast, hurt, die (rolls belly up).
  - `blow`: the head lifts and the spout rises out of the blowholes. Gray whale: two columns in a V, seen from the front. The
    others: one bushy column. The spout boxes are hidden inside the head at rest and stretched up, with alpha-noised mist
    texels, so no particles or code are needed.
  - `dive`: the back arches and the flukes rise.
  - `breach` (humpback, orca): nose-first up and twisting, then back down on the side. The model rises; the entity stays in
    the water.
  - `spyhop` (gray whale, orca) and `pecslap` (humpback flipper slap).
- Sounds:
  - `blow1..3` are synthesized (shaped noise; own work). Each species plays them at its own pitch: gray 0.92, humpback 0.85,
    orca 1.25. They are tied to frame 10 of `blow` through animationSounds, range 64.
  - Humpback `call1..3` ("moo") and orca `call1..5` (pulsed calls) are cut from US National Park Service Glacier Bay
    hydrophone recordings. These are public domain; the Commons pages are credited in CREDITS-WHALE-SOUNDS.md.
  - Breach, flipper slap and dive use vanilla's `game:environment/largesplash*` and `mediumsplash`.
  - Hurt and death use a pitched blow.
- Drops (harvestable, vanilla items only): game:redmeat-raw, game:fat and game:bone, no hide. The carcass block is
  game:carcass-large (calves: medium). The amounts are kept modest on purpose, for game balance (coordinator, round 2): a
  whale is a big haul, not tonnes.

  | Form | Red meat | Fat | Bone |
  |---|---|---|---|
  | Gray whale adult | 40 | 24 | 16 |
  | Gray whale calf | 10 | 6 | 4 |
  | Humpback adult | 45 | 24 | 18 |
  | Humpback calf | 10 | 6 | 4 |
  | Orca bull | 18 | 8 | 8 |
  | Orca cow | 14 | 6 | 6 |
  | Orca calf | 4 | 2 | 2 |
- Behaviour:
  - Passive toward the player: the flee task (fleeondamage) is the only reaction. They never attack the player or each other.
  - Orca predation (round 2, approved): adult orcas strike seals and sea lions (meleeattack, 16 damage, `attack`
    animation) and now and then chase one within 28 blocks (seekentity, cooldown 1-4 min). The prey list is `pinniped-*`:
    AI codes match `e.Code.Path` without the domain, and qa-pinnipeds' entity is `pinniped` with variants
    `pinniped-<harborseal|californiasealion|stellersealion|elephantseal>-<male|female|pup>`. Calves don't hunt.
  - The pinnipeds' side, fleeing from orcas in the water, is `orca-*` in their own `fleeswim` task, which the pinnipeds
    agent owns.
  - Round 2 put it in a patch, `patches/whales-orca-prey.json`, keyed on `/server/behaviors/9/aitasks/2`. It broke on
    every load once the pinnipeds moved their taskai, so it is withdrawn. Rule: cross-species codes go in the owning
    entity, never in an index-addressed patch.
  - Untested in game: whether seekentity's pathing works for an Underwater entity. If it doesn't, the strike still works at
    close range.
  - Calves stay close to the mother (gray and humpback: the adult; orca: the cow). Orca bulls stay within 24 blocks of a cow.

## Engine findings (VS 1.22, decompiled)

- **Size.** I found no limit on entity or shape size. Fourteen-metre shapes with about 100 elements load and animate like any
  other, at 85-101 elements against vanilla's bear at 124. Skins up to 896x880 px go into the entity atlas. To check in the rig
  log: no atlas overflow warning.
- **Collision and hitbox.**
  - EntityType has separate `collisionBoxSize` and `selectionBoxSize` (`hitboxSize` sets both), each a square footprint plus a
    height. The collision box is the body's cross section (gray 2.4 x 2.3, humpback 2.8 x 2.6, orca bull 1.5 x 1.6). The square
    footprint means the head and tail are not solid: the whale can poke its snout into a slope. That is harmless in 8+ m of water.
  - Spawning tests the collision box (grown 0.1) for room, so whales spawn only where the water is wide enough.
- **Frustum culling.** SystemRenderEntities culls an entity with a sphere of radius max(3, selection x, selection y) around its
  position. So the selection box is about half the body length wide: gray 6.8, humpback 7.0, orca bull 3.8. Without that, a
  14 m whale would pop in and out at the screen edge. Shadows use a fixed radius of 3. Entities render within the view distance.
- **Surfacing.**
  - `habitat: "Underwater"` turns gravity off while the entity is Swimming. Swimming means the block at
    pos.Y + 0.66 x selection height is liquid.
  - So a whale's back can only rise about a third of its body height out of the water. Any higher, it is not swimming, gravity
    takes it and it sinks back. That is the right look for a cruising whale.
  - The surface height is steered by the wander task's `preferredLightLevel`: saltwater takes one light level a block, so 22
    keeps a whale a couple of blocks under. Targets are weighted 1/(|dy|+1) and walked in a straight line (no A* in water).
  - A second, rarer wander with light level 9 gives a deep feeding dive now and then.
  - The blow, dive, breach, spyhop and flipper slap are short idle tasks that play the model animation (the whale holds still
    for 3-4 s).
  - Avoided: `fishmovefast` and `fishoutofwater` (registered only by EntityFish's static constructor) and `breathe` (it would
    drown a whale).
- **Blow particles.** Entity JSON has no particle-emitter behaviour, so the spout is geometry (above). A real particle blow
  needs C# (see below).
- **Spawning far offshore in deep salt water.**
  - The runtime spawner with `tryOnlySurface` spawns on the sea floor (the worldgen terrain height map) + 1. The block there
    must be in `insideBlockCodes` (`game:saltwater-still-7`) and the collision box must fit.
  - The climate `minY`/`maxY` is the floor height as a fraction of sea level. With Real World's deep-sea compression (1:1 to
    40 m, then 40 + R(1 - exp(-(d - 40)/R)), R = sea - 44 = 66) the floor depths come out as:

    | Species | Floor depth | minY - maxY |
    |---|---|---|
    | Gray whale | 8-60 m | 0.480-0.927 |
    | Humpback | 30-400 m | 0.039-0.727 |
    | Orca | 15-400 m | 0.039-0.864 |

    These assume sea level 110; the C# should recompute them for the world's own sea level.
  - `habitatSize` (Underwater/Sea only) requires the same water N, E, S and W at that many blocks: gray 6, orca 8, humpback 10.
    It keeps spawns off narrow inlets and harbour edges, a rough distance-from-shore proxy.
  - JSON spawning has no month condition, and the entity JSON alone cannot box latitudes. Both are listed below for the
    coordinator.
  - The pinniped entity (Wildlife.cs `Pinnipeds()`, MaxY capped at 8 m) and vanilla's saltwater fish (minY 0.8, maxY 1.0,
    `saltwater-still-7`) were the models.
- **Spawn groups and runtime only.**
  - Whales spawn at runtime only (worldgen tries 0): they migrate, and the despawn behaviour removes them when no player is
    within 64 blocks for 10 min.
  - Gray whale and humpback: the adult spawns at 1-2. The calf has a third of the chance and always comes with an adult as
    companion.
  - Orca: the cow spawns in groups of 1-5 with a bull and a calf as companions (a pod).
  - maxQuantity per player: gray 3, humpback 3, orca 6.

## For the coordinator

### Sea spawn rules (latitude boxes S, N, W, E; months)

- Depth (sea floor), habitatSize and minY/maxY as above; everything is in `game:saltwater-still-7`.
- **Gray whale**
  - Migration, whole coast nearshore (floor 8-60 m), Dec-May: southbound Dec-Feb, northbound with calves Mar-May (calves only
    Mar-May).
    - Box(32.5, 34.6, -121.0, -117.1) and Box(34.6, 49.0, -126.0, -122.0). These two boxes keep the Salton Sea out; they take in
      SF Bay and Puget Sound, where grays do turn up.
  - Spring feeders in northern Puget Sound (Whidbey/Saratoga Passage), Mar-May: Box(47.9, 48.4, -122.7, -122.3), double
    chance.
  - Summer residents (Pacific Coast Feeding Group), Jun-Nov, adults only, low chance (about a quarter):
    Box(41.5, 48.5, -124.9, -123.8).
- **Humpback** (floor 30-400 m)
  - May-Nov, whole coast: Box(32.5, 49.0, -126.0, -117.1) minus the Salton Sea (or the two gray-whale boxes). Peak Jul-Oct
    off central CA (Monterey Bay, about 36.5-37.0) and the Gulf of the Farallones.
  - Strait of Juan de Fuca and Salish Sea, Jun-Nov: Box(47.9, 48.8, -124.8, -122.3).
  - Dec-Apr: none (they winter off Mexico and Central America).
  - Calves are with their mothers Jun-Oct.
- **Orca** (floor 15-400 m), year-round
  - Southern Residents (fish eaters): Salish Sea, May-Oct, Box(47.0, 49.0, -125.0, -122.2). In winter they range the outer
    coast from WA to Monterey: Box(36.5, 48.5, -126.0, -123.8), Nov-Apr, lower chance.
  - Bigg's (transient) and offshore orcas: the whole coast, any month, low chance: the two whole-coast boxes.
- Southern-limit note: everything south of 32.5 N is outside the world.

### C# needs

1. **Months and latitude boxes** for the three species, as rows like ModFauna's Box/Row (Wildlife.cs Own table). The
   coordinator alone edits C#.
2. **Depth from the world's sea level**: recompute minY/maxY from the floor depths above with Real World's compression (the
   JSON numbers assume sea level 110).
3. Optional, for later rounds:
   - A whale task, `AiTaskWhaleSurface`: rise to the surface, blow 2-5 times at 10-30 s intervals, then a terminal dive of a
     few minutes, nose then flukes. Today the light-level wander plus timed idle blows give the look, but a whale can blow
     while 3 blocks down.
   - A blow particle burst (a white mist column that drifts downwind) at the blowholes on the `blow` frame, in place of or
     beside the spout boxes.
   - Orca predation on pinnipeds: done in JSON in round 2 (see Behaviour); no C# needed unless seekentity fails underwater.

### Zoo

None. A whale needs 13-15 m of deep salt water and does not fit any enclosure. The coastal zone could later get a gray whale
skeleton (a static display block or model at 1:1) or a viewing platform sign about the migration. I have not built either.

## Offline sheets

- `reference/photos/graphics/whales/r1/` (`_contact.png` plus one triptych per asset).
- Each whale is shown beside vanilla's brown bear and Atlantic sturgeon at the same px/block, plus a real photo
  (reference/photos/graphics/whales/photos/: iNaturalist CC BY/CC0, sources.txt there).
- Extra rows show the moments at their peak: gray whale blow (side and front: the V) and spyhop, humpback dive, breach and
  flipper slap, orca breach and blow.

## In-game run

Four runs so far, all from `tools/clientrig/scenarios/fauna-whales.yaml`. The outputs are in `reference/photos/graphics/whales/`.

| Run | Out dir | shotcheck | What changed after it |
|---|---|---|---|
| 1 | r1-game | 5/13 | rain-dark sea, whales too deep and too small: clear weather, closer cameras |
| 2 | r1-game-2 | 4/13 | /rw tp floors heights, and whales spawned above the swim line fell and sank: whole-block heights, swim point 0.45 under the surface |
| 3 | r1-game-3 | 5/13 | fog on the first shots, and a submerged whale makes too small a plate diff: beach plots for the plates, sea shots kept as context |
| 4 (20261215-044401-20587) | r1-game-4 | 10 pass, 1 fail, 13 no plate | see below |

Grading crops for run 4 are in `r1-game-4/grade/` (with run 3 on the left).

What run 4 showed:

- **p08 orca male 3/4 front**: it touches the bottom edge of the frame.
- **p10 orca female**: she lay on her back. On sand a whale takes damage and plays its die animation.
- **Purple-red strip along the humpback's back** in s04, also in runs 2 and 3, and the orca's dark-red fin in run 2.
  - The UV packer leaves only half a voxel (1 px) between the nets and from the texture border. Several body faces start at v = 0.5, and at mip levels the atlas neighbour bleeds in.
  - The same thin gutter explains the pale seam lines along the tier joins on every whale.
- **Humpback pectorals read short**: about a sixth of the body instead of a third. The droop (30 degrees) and sweep (36 degrees) fold them under the body.
- **Humpback dorsal**: reads as a small box, not a hump with a stubby fin on it.
- **Orca saddle**: hard and too bright where it shows (p09), and invisible at sea.
- **Female orca dorsal**: too tall, with a tip box that sticks out instead of curving back.
- **Sea shots**: s01 is pale and murky, and s07 (orca male side) is an empty frame.

### Round 2 batch (approved plan, after run 20587)

- **The purple strip.** Measured in s04, the strip is RGB 52,57,64. It is the slate-grey back of a humpback whose back
  breaks the surface, lit by the sky above the green-tinted water: not a UV fault.
  - A flat-colour-per-face debug render (`r2/debug-faces-humpback.png`) shows no stray face on the back.
  - The packer fix went in anyway:
    - every net now sits at least 1 voxel (3 px) from the texture border, with a 2 px gutter between nets;
    - `check_border` fails the build if a face comes within 2 px of the border;
    - every empty texel up to 6 px from a face takes its nearest face colour with grain, fully opaque.
  - Run 4's pale dotted seams, sand-coloured where the sky or sand showed through, were the alpha test cutting
    half-transparent edge texels at the mip levels.
  - The humpback back colours are now a little less blue (#35383b, #3e4043).
- **Flank ledges.** The middle tier's exposed top is painted at 0.8 value, so the sun no longer draws pale lines along
  dark whales.
- **Humpback.**
  - Flippers droop 14 degrees and sweep 22 (was 30 and 36), so the 4.3 m flipper (0.31 of the body) shows its length from
    above and from the side.
  - Six pale tubercle knobs on each flipper's leading edge.
  - Head tubercles: 15 on the rostrum, a touch lighter than the head with pale crowns, plus 5 along each side of the lower
    jaw.
  - The hump and the small fin are one ridge of upright boxes (a long gentle rise, a stubby fin, a steep back).
  - Softer, larger belly patches.
- **Orca.**
  - The saddle is wider and lower in contrast (#6f7377, was #8c9094), runs a third of the way down the flanks with a soft
    dithered edge, and starts right behind the fin.
  - The cow's dorsal is 0.75 m (the bull's stays 1.8 m) and falcate.
  - The falcate fins (cow, calf) are a chain of upright boxes along the curve, a one-voxel staircase on both edges. Round
    1's two-box planform forked near the tip.
  - New `attack` animation for the hunt.
- **Rig.**
  - Plates:
    - each pose goes back to its plot centre with the same /rw tp that built the plot, then steps to the camera spot with
      a relative /tp, so the camera height over the floor is the same on every plot. Run 4's p08 camera hung 4 m over a
      plot dug below a dune, so the orca bull fell 4 m, died on its back and filled the bottom of the frame;
    - the subjects lose `health` with `taskai`, rig only;
    - settle is 500 ms, and the orca bull's plate distance is 11 (was 9.5).
  - Sea:
    - the camera is 2 blocks over the water, the whales 20 blocks away (calves 7-8, orcas 9-10);
    - a 5 s warm-up at sea before s01;
    - health is removed there too, and each shot waits 2 s.

### Run 20261215-062429-39522 (round 2) and the round 3 batch

- **Run 39522:** shotcheck 11 pass, 0 fail, 13 no plate. Crops are in `r2-game/20261215-062429-39522-fauna-whales/grade/`.
- **Coordinator grades:**

  | Form | Grade | Change |
  |---|---|---|
  | Orca bull | 3.9 | up from 3.75 |
  | Humpback | 3.5 | up from 3 |
  | Gray whale | 3.4 | flat |
  | Calves | 3.4 | |

- **Round 3 batch:**
  - **Fins.**
    - Straight fin (bull): edge boxes no wider than the chord, a smaller overshoot, and the tip cap as wide as the chord,
      so there's no pillar at the top.
    - Falcate fins (cow, calf), new `le_fin`: per tier one box on the leading edge and one on the trailing edge, each as
      wide as the tier's narrowest chord, plus an upright core between them, then a swept-back tip box. The leading edge is
      a few straight runs, not round 2's one-voxel stair.
  - **Edges.** `dmix` is now crisp for every species: each texel is the ground or the patch colour, plus one mid texel on
    the boundary. The ordered dither read as a checkerboard band.
  - **Humpback.**
    - The knob boxes are gone. Tubercles are painted bumps, a pale 1-2 texel crown with a dark texel behind it: three rows
      on the rostrum and two staggered rows on each side of the lower jaw.
    - The flipper droop is now 8 degrees, so on the beach the 4.3 m flipper lies about level instead of sinking into the
      sand.
  - **Gray whale repaint** (methodology review 3: no gain over two runs, so a rethink, not a tweak):
    - a clean slate ground;
    - fewer, larger crisp pale blotches, 3-6 texels, densest on the head and front back;
    - a few big soft scar patches;
    - barnacle clusters with orange lice on the head and front back only;
    - a few long pale scratches.
    - The salt-and-pepper flecks and rings are gone.
  - **Ledges.** The exposed tier tops are painted at 0.74 (middle tier) and 0.86 (shoulder tier).
  - **Shared-fault pass (review 4).**
    - Cube heads: the whale heads are part of the body spindle, so not applicable.
    - Ears: none.
    - Slabs: the humpback knob boxes were removed. The face-tint debug render stands.
    - Colour clipping: paint() clips after rounding.
- **Checks:** densitycheck whale finds nothing (32 texels per block); stylecheck: all 7 ok; shapecheck and scenariocheck
  are clean.

### Run 20261215-073527-22021 (round 3) and the round 4 batch

- **Coordinator grades for run 22021:** orca bull 3.9, humpback 3.55, gray whale 3.6 (up from 3.4 after the repaint),
  calves not re-graded.
  - Plates: all good.
  - Sea shots: most missed the whale (s04 was empty, s10 showed a fin tip).
- **Round 4 batch:**
  - **Gray whale knuckles.** One voxel high, the footprint shrinking from 3 to 2 voxels toward the flukes, on the rear
    third only (round 3's were 2.2 voxels high: "castle battlements"). Lit crown, sides and underside at 0.85. The dorsal
    hump is halved to 0.09 m.
  - **Humpback flipper repaint** in flipper coordinates (along the flipper and across its chord): mostly white, with dark
    zones at the base, a band along the trailing edge of the inner half and one blotch on the outer half. Crisp edges,
    pale knobs, a few barnacles near the tip, white below except the base.
  - **Orca fins.**
    - The bull's fin uses `le_fin` too, so both edges are straight runs.
    - The tip tier is the last 2 voxels, one voxel wide and thick.
    - A tier is split wherever its edges move further than its narrowest width: that closed the see-through sliver the
      flat-colour box render found under the bull's tip.
    - Each leading-edge box starts at its tier's foot. A rear box that leans back ends where its top-front corner meets
      the tier's top: the cow's fin had shown teeth there in the box render.
  - **Paint the volume (review 5).** A `volume()` gradient on the body: darker toward the back's midline, lighter low on
    the flanks and belly.

    | Species | Back midline | Flanks and belly |
    |---|---|---|
    | Orca | -16% | +14% |
    | Humpback | -13% | +8% |
    | Gray whale | -7% | +5% |

    The gray whale's big pale zones fade in over a few texels instead of a hem. The orca's top-face sheen is cut to 0.12.
  - **Sea shots.**
    - Each whale spawns, freezes and settles for 3 s, is logged with `/entity locateg`, then ShotBot `orbit` places the
      camera on the frozen whale where it actually is: 90 for the side, 40 for the three-quarter front.
    - The camera's feet are 1 block over the surface, and the shot waits 3 s after the move.
    - Distances: adults 26-27, orcas 11-13, calves 9.
    - The plate camera drops now wait 3 s too.
- **Checks:** densitycheck 0 findings; stylecheck all 7 ok; shapecheck and scenariocheck clean.
- **Sheets:** `reference/photos/graphics/whales/r4/`.

### Run 20261215-084913-49602 (round 4) and the round 5 batch

- **Coordinator grades for run 49602 (against 22021):**

  | Form | Grade |
  |---|---|
  | Orca | 3.95 (from 3.9) |
  | Orca calf | 3.7 |
  | Gray whale | 3.65 (from 3.6) |
  | Humpback | 3.6 (from 3.55) |

  - All 11 plates pass.
  - Sea: the camera ended under water in s01 (gray side), s10 (orca female 3/4) and s12 (pod); the humpback sea side
    framed the whale tiny on the horizon. The run took 28 min.
- **Round 5 batch:**
  - **Gray whale knuckles.**
    - Each stands one texel (half a voxel) over the back and is sunk one texel into it.
    - Top face ×1.12. On the sides, the top texel row is ×1.08 (light) and the bottom row ×0.76 (dark), so the light
      and dark texels carry the shape, not the box.
    - Fewer and smaller:

      | Form | Before | Now |
      |---|---|---|
      | Adult | 8 knuckles, 3-2 voxels | 6 knuckles, 2-1.5 voxels long and wide (spacing about 0.5 m from the hump at 9.05 m to 11.55 m) |
      | Calf | 5 knuckles | 4 knuckles, 1.5-1 voxels |

    - Source for the count: the literature gives 6-12 knuckles on the dorsal ridge of the tail stock (Jones and Swartz,
      *Encyclopedia of Marine Mammals*). Our reference photos don't resolve single knuckles. The low end of the range
      reads as a soft row, not a crenellation.
  - **Humpback tail stock.**
    - Re-measured from a side silhouette: Wikimedia Commons "Humpback whale size.svg" (Chris huh, CC BY-SA 3.0),
      rendered to 1920 px and measured column by column on the outline. Snout to notch is 1835 px; the deepest point is
      353 px, at 0.45 L.
    - Measured depth as a fraction of the deepest: 0.63 at 0.75 L, 0.32 at 0.90 L, and 0.24 (0.56 m) at the fluke
      insertion (0.93 L). The belly line stays nearly level to the flukes; the back falls to it.
    - The model now has 0.60 at 0.75 L, 0.27 at 0.89 L, and a last point at 13.1 m (0.94 L, 0.45 m) over the fluke root
      that closes onto the flukes.
    - Before: 0.44 at 0.75 L and 0.17 at 0.89 L (the "long thin rod"). The half-width is unchanged, so the stock is still
      laterally flat (keeled).
  - **Painted volume, gray whale and humpback.** One gradient over the whole body, from the height fraction in the
    body's own profile: ×1.08 on the back to ×0.88 on the belly (`grade()`). It replaces round 4's midline darkening, so
    every box of one cross-section takes the same value at the same height. The orca keeps its round 4 volume.
  - **Sea shots.**
    - After the orbit, the camera's feet go to the absolute height y 111 (sea level is 110, so the eye is about 2.6 over
      the water), then `lookat` re-aims at the whale, then 3 s wait.
    - Every whale of a pose is logged with `locateg`.
    - The pod: the orca cow spawns at the pod's centre (bull at z -5, calf at z +5), so framing her frames the pod.
    - The humpback is at 18 blocks (was 27).
    - The sea set is cut to three poses: humpback broadside, orca pod, gray cow with calf at 26 blocks (the gray adult's
      sea view). The solo calves and the second views are dropped; the calves and the orca cow are on their plates and
      in the groups.
  - **Run time.**
    - The scenariocheck estimate is 11.9 min (was 18).
    - Each plot's kill and its WorldEdit lines go out as cmdseqs, and the floor layers alternate their order so each
      plot needs one hotbar slot change.
    - `fov` is sent only where it changes, and the camera's relative step waits 0.3 s.
    - The redundant second `/rw tp` to the plot centre is gone (the camera is still there).
    - The 3 s wait after every camera drop stays.
- **Checks:** densitycheck 0 findings; stylecheck all 7 ok; shapecheck, assetcheck, validate and scenariocheck clean.
- **Sheets:** `reference/photos/graphics/whales/r5/`.

## Self-scores (1-5), weakest first

Lines: Sil(houette), Pal(ette), Val(ue), Pix(el style), Det(ail), Craft (model), Anim(ation), Ctx (in context).

These are graded on the run 4 crops against vanilla's brown bear and sturgeon in the same crop. The coordinator's in-game grades are in brackets.

| Species | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Overall |
|---|---|---|---|---|---|---|---|---|---|
| Humpback | 3 | 3 | 3 | 2.5 | 2.5 | 2.5 | 3 (offline only) | 2.5 | **2.75** (coordinator about 3) |
| Gray whale | 3.5 | 3.5 | 3 | 3 | 3.5 | 3 | 3 (offline only) | 3 | **3.25** (coordinator about 3.5) |
| Orca | 4 | 3.5 | 3.5 | 3 | 3 | 3.5 | 3 (offline only) | 3.5 | **3.5** (coordinator about 3.75) |

What holds them down:

- **All three**:
  - pale seam lines at the tier joins (gutter bleed);
  - stepped fin tips.
- **Humpback**:
  - the purple strip;
  - short flippers;
  - the box hump;
  - noisy belly mottling.
- **Orca**:
  - a hard saddle;
  - the female's tall fin.

The batch plan for round 2 went to the coordinator. No run is queued until it is approved.

## Open questions

- Answered in round 2: orca predation yes (JSON, seals and sea lions only); meat and fat stay modest; the blow, dive and
  breach are judged offline; the month and latitude rules go on the coordinator's C# list once the species reach about 4.5.
- `/entity` has no command to start an animation, so the rig run shows whales in their idle pose at the surface. The blow, dive
  and breach are judged from the offline sheets only.
