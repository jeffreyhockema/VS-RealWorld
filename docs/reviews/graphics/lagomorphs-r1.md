# Graphics push: lagomorphs, round 1 (new species)

Agent: new-lagomorphs (docs/reviews/graphics/FAUNA-2026-12-14.md). Workflow and rubric: WORKFLOW.md.

Built: the three cottontails as one entity, and the snowshoe hare. Vanilla's black-tailed jackrabbit (hare-jackblack, spawned
by Wildlife.Jackrabbit) already covers the jackrabbits.

| Entity code | Species | Real size (nose to tail) | client size |
|---|---|---|---|
| realworldassets:cottontail-brush-{adult,baby}-{male,female} | brush rabbit, Sylvilagus bachmani | 0.32 m, 0.5-0.9 kg | 0.415 |
| realworldassets:cottontail-desert-... | desert cottontail, S. audubonii | 0.38 m, 0.7-1.2 kg | 0.456 |
| realworldassets:cottontail-mountain-... | mountain (Nuttall's) cottontail, S. nuttallii | 0.37 m, 0.7-1.2 kg | 0.446 |
| realworldassets:snowshoehare-{summer,winter}-{adult,baby}-{male,female} | snowshoe hare, Lepus americanus | 0.46 m, 1.2-1.6 kg | 0.594 |

Vanilla's European hare is 0.76 m at size 1, so a cottontail stands about half its length, the snowshoe about 0.6 of it.

## Files

- Generators: tools/assets/fauna/make_lagomorphs.py (skins, entities, items, lang), make_lagomorphs_shape.py (shapes, uv, texel
  geometry), make_lagomorphs_lib.py (helpers copied from make_coyote_cougar_lib.py at e1d6d8cb, so qa-cougar's edits to that file
  cannot move ours), make_lagomorphs_sheet.py (sheets), make_lagomorphs_scenario.py (writes the scenario).
- Shapes: shapes/entity/animal/lagomorph/{cottontail-brush,cottontail-desert,cottontail-mountain,snowshoehare}-{adult,baby}.json
- Skins: textures/entity/animal/lagomorph/{cottontail-<kind>,snowshoehare-summer,snowshoehare-winter}-{adult,baby}.png
- Entities: entities/animal/{cottontail,snowshoehare}-{adult,baby}.json; spawner items itemtypes/creature/creature-{cottontail,
  snowshoehare}.json (own files, as the marmot's); patches/lagomorph-prey.json; lang/parts/lagomorphs.json (merged with merge_lang.py; en.json not committed).
- Scenario: tools/clientrig/scenarios/fauna-lagomorphs.yaml.

## Shape: vanilla's hare or our own

Compared both before building:
- **Vanilla's hare re-proportioned (chosen).** 15 boxes (the leveret 15 too): vanilla's own box budget for an animal this size.
  Its walk, run, sniff, dig, longdig, sit, lie, sleep, hurt, death and idle play unchanged (element names and hierarchy kept;
  keyframes are offsets from the rest pose, so a resized box keeps its motion). Every identity mark is a proportion of a box the
  hare already has: ear length, width and set; hind foot length and breadth; rump depth; tail size; muzzle length.
- **Our own rig.** Would need twelve new animations for no box the hare lacks, and would drift from vanilla's motion style
  (rubric: Animation) for no gain in silhouette.

Against FAUNA-2026-12-14.md "Methodology review 1" (new animals get dedicated shapes; vanilla rigs are references, not bases,
unless the animal is close to vanilla's, as the pronghorn on the gazelle): these four are that exception, and closer than the
pronghorn is to the gazelle. A cottontail and a snowshoe hare are leporids like vanilla's European hare, with the same skeleton,
gait (the hind-foot bound) and body plan; what tells them apart is the size, the ear length and set, the hind foot and the tail.
Every one of those is the length of a box the hare already has. The review's stall came from re-proportioning a rig toward a
different body plan (a long neck or a deep chest that the rig's boxes could not reach), which is not the case here. The changes
stay inside each box's own length and breadth, no box is added or removed, and no animation needed a keyframe change. If
grading in game shows the hare's head or body boxes as the limit (the box-head item), the dedicated shape would start there.

What changed from vanilla's European hare (make_lagomorphs_shape.SPEC):

| | ears (length x width) | ear set | hind foot (length x breadth) | legs | rump (depth) | tail (puff) |
|---|---|---|---|---|---|---|
| brush rabbit | 0.66 x 1.25 | upright, out 16, back 30, opened 28 | 0.72 x 1.1 | 0.85 | 1.10 | 1.1, out of the rump 0.2 back 0.4 up |
| desert cottontail | 0.88 x 1.2 | upright, out 14, back 24 | 0.80 x 1.1 | 0.9-0.95 | 1.06 | 1.6 x 1.5 x 1.55, 0.35 back 0.7 up |
| mountain cottontail | 0.76 x 1.25 | upright, out 14, back 26 | 0.78 x 1.1 | 0.9 | 1.08 | 1.6 x 1.5 x 1.55, 0.35 back 0.7 up |
| snowshoe hare | 0.80 x 1.15 | a hare's: out 30, back 38 | **1.22 x 1.55** | 1.0 | 1.05 | 1.0, 0.2 back 0.4 up |

Kits and leverets (defect checklist 8, not a scaled adult): built on vanilla's leveret, with the ears a further 0.78 (vanilla's
leveret carries the adult's long ears on a small head), the head 1.14 (so the muzzle reaches 0.3 voxel less past it; vanilla's
leveret muzzle is longer than its head), legs 0.86 and the body 1.08 deeper and wider (make_lagomorphs_shape.KIT).
Every limb is shortened from its top (the foot rides along), the model regrounded to the hare's lowest point.

Torsos (defect checklist 10, brick cross-sections; batch 3, e606ad0c): vanilla's hare body and abdomen are each one box as
wide as deep, which reads as a brick from the front and behind. Each is now a lower box 0.9 as wide, its top lowered by a
quarter of its height, plus a cap child (`body cap`, `abdomen cap`) along its length, inset 1/6 of the width each side, its top
where the box's top was. The back line in profile is unchanged, the front and rear views step in at the shoulders and haunches,
and the hare's animations drive the caps with their parents (make_lagomorphs_shape._cap). 17 boxes now, against vanilla's 15.

The uv is new: every face its own rectangle, **no uv rotation** (vanilla's hare has 51 rotated faces; the game turns 90/270 the
other way from entityrender, commit 3b1b3928), sized to the box at 2 texels a voxel (snapped down, density 0.95-0.99 like
vanilla's 0.92-1.00), shelf-packed (adult 64x48 px, kit 32x32).

## Paint

Every texel is coloured from where it sits on the animal in the rest pose (make_lagomorphs_shape.texels: the model point and
world normal of each texel; make_lagomorphs.paint):
- Countershading measured against the torso's smoothed top and bottom along its length (body, abdomen and neck together), so
  the back-to-belly bands run across the box seams (the pinnipeds' lesson, mammals-r1 batch 7). White only on the belly line and
  the underside; the limbs take the side colour.
- Grain (defect checklist 4, flat fur): stepped light and dark texels in short vertical strands (6 levels), 2-texel blobs (the
  darks in small clusters, as vanilla's hare paints them, not lone ticks on a smooth field), and soft agouti ticks (a darker
  guard-hair tip x0.88 or a light band +10 %, one texel); less on the face, feet and ears; kits plainer (grain x0.7, ticks x0.6:
  vanilla's leveret is a flat fill). The flat share of neighbouring texels is now 0.13-0.15, the hare's 0.15 (was 0.18-0.21).
- Pale fields (defect checklist 3): the belly line, the cheek and chin, and the nape wash change in a step with one row of
  alternating texels (make_lagomorphs._step), not a soft gradient; warm off-whites (desert belly 204 198 184). On kits, whose
  fields are a texel or two, the blend stays soft: a dither row there is noise.
- Foreleg (defect checklist 7, painted straps): the rust is strongest low on the leg and fades up to the side colour; a solid rust
  upper arm read as a box stuck on the flank. The nape is a wash (0.6 on top, 0.4 on the sides), not a strap.
- Marks: the rusty nape (desert and mountain strong, brush faint), cinnamon forelegs, white or buff feet, the pale eye ring, white
  chin and throat, a small pinkish nose pad, the inner ear paler with a coat rim, ear tips (mountain black, snowshoe black with a
  dark back rim, brush and desert a dark edge), and the tail by its world normal (it is tipped up 58 degrees): the cottontails'
  puff white wherever it does not face up, the brush rabbit's and the snowshoe's small tail dark above and behind.
- Palettes: hue and pattern from the photos, value pulled into vanilla's hare (european-male1 mean 146 141 113, arctic 186 180
  172, jackblack 68 57 49); winter whites at the arctic hare's level (no pure white).

stylecheck entity after batch 3 (734e96a1; 0 numbers outside vanilla's bands on all ten skins):

| skin | std | loc | flat | ncol | p2 | p98 | sat98 | dens | vd |
|---|---|---|---|---|---|---|---|---|---|
| brush adult / kit | 29 / 29 | 214 / 248 | 0.15 / 0.19 | 0.34 / 0.53 | 65 / 66 | 168 / 169 | 0.38 / 0.36 | 0.97 / 0.95 | 11.5 / 12.7 |
| desert adult / kit | 26 / 26 | 220 / 238 | 0.14 / 0.16 | 0.41 / 0.64 | 116 / 120 | 211 / 208 | 0.39 / 0.38 | 0.98 / 0.94 | 14.1 / 16.0 |
| mountain adult / kit | 33 / 31 | 249 / 287 | 0.13 / 0.16 | 0.37 / 0.57 | 102 / 103 | 211 / 205 | 0.39 / 0.39 | 0.97 / 0.94 | 16.1 / 16.5 |
| snowshoe summer adult / leveret | 34 / 34 | 233 / 283 | 0.15 / 0.21 | 0.37 / 0.53 | 75 / 75 | 192 / 188 | 0.54 / 0.54 | 0.99 / 0.96 | 14.3 / 16.1 |
| snowshoe winter adult / leveret | 18 / 14 | 137 / 112 | 0.19 / 0.26 | 0.16 / 0.28 | 163 / 165 | 209 / 206 | 0.14 / 0.14 | 0.99 / 0.96 | 11.2 / 18.9 |
| vanilla european-male1 / arctic-male1 | 31 / 19 | | 0.15 / 0.17 | 0.21 / 0.14 | 69 / 138 | 174 / 201 | 0.41 / 0.09 | | |

(The marmots are at vd 15-18, the pika 5-11.) vd rose 1-2 points in the checklist pass: flat now matches the hare, but ncol
(0.33-0.39) is above the hare's 0.21, which vd counts as distance. The mountain kit's loc (287) sits at the band's top (288): kits are painted plainer (grain x0.55, ticks x0.45) to stay inside
it now that they are no longer darkened.

## Seasonal coat: what vanilla does, and the code need

Vanilla has no seasonal coat. Its arctic hare (hare-arctic, textures hare/arctic-*.png) and arctic fox (fox-arctic) are separate
types with their own textures and spawn climates (arctic hare -70 to -8 C); no entity in vanilla 1.22 changes its texture by
season, and spawn conditions have no season field (only the butterflies' spawn mentions a season). So the snowshoe ships its two
coats as variants, snowshoehare-summer-* and snowshoehare-winter-*, with the same shape; **only the summer coat has spawn rows**.
The swap needs code (see "For the coordinator").

## Entities

- From vanilla's hare-adult / hare-baby (vanilla's AI: flee, stay close to the male, get out of water, sleep 10-18 and 1-4 as the
  hare (crepuscular), seek food, sniff, dig, longdig, idle, wander, sit, look around; repulse agents, physics, step 1.125, despawn,
  breathe, multiply, grow 168 h, harvestable, deaddecay to game:carcass-tiny). Rope-leading and follow-lead dropped (wild).
- Flee from player, wolf, fox, hyena, bear, our coyote and cougar, and the animal mods' felinae-* and caninae-* (bobcat, coyote,
  foxes).
- Prey: patches/lagomorph-prey.json (written by make_lagomorphs.prey_patch, make_equid's pattern) adds cottontail-* and
  snowshoehare-* beside "hare-*" in vanilla's fox (seek, attack), fox kit (seek), wolf and bear target lists (14 adds). Our
  cougar's and coyote's lists and the animal mods' predators are not mine and are untouched.
- Health 2 (cottontail), 3 (snowshoe, vanilla's hare); kits 1.
- Drops (vanilla items only): cottontail game:redmeat-raw 1, game:hide-raw-small 0.4; snowshoe redmeat 1.5, hide 0.5; young
  redmeat 0.3.
- Litters 2-5 (cottontail), 1-4 (snowshoe); growth cap 10 per type.
- Sizes, hitboxes and eye heights by type (sizeByType, hitboxSizeByType, eyeHeightByType: vanilla uses all three).
- Sounds: vanilla's hare (game:creature/hare-hurt, hare-idle), pitch 1.2 for the cottontails, 1.05 for the snowshoe. No new
  recordings, so no credits.
- Spawn rows (adult males lead, the female and young as companions), marmot-style flat climate fields; heights are placeholders
  (minY 0.99, maxY 99) for Wildlife.Own to set in metres. Until the coordinator adds the rows below, they spawn by climate alone.

## Sheets (offline)

- Generator: `tools/.venv/Scripts/python.exe tools/assets/fauna/make_lagomorphs_sheet.py --sub d` (with `LAGO_OUT=<dir>` the
  generator and the sheet work on a scratch copy of the tree, for offline work while a rig run of the tree is queued)
- **reference/photos/graphics/lagomorphs/r1/e/** (current: batch 3, torso caps and the brighter kits). r1/d is the defect
  checklist pass, r1/c (after run 2196's fixes; `_contact.png` plus one sheet per form: ours at real size | vanilla's hare at the same
  px/block (the jackrabbit beside the summer snowshoe, the arctic hare beside the winter) | photo | ours close). r1/a is the first
  pass (rest pose), r1/b the one run 2196 shot.
- Photos: reference/photos/graphics/lagomorphs/photos/ (Wikimedia Commons; sources.txt: CC BY 4.0, CC0, public domain, CC BY-SA 3.0).

## Fauna defect checklist (FAUNA-2026-12-14.md), every view

Checked on side, three-quarter, front and rear renders of every form (entityrender at 1300-2600 px/block, beside vanilla's
hare and leveret at the same views), before the next rig run:

| # | Item | Finding | Fix (46858273) |
|---|---|---|---|
| 1 | Stacked segments | Back line runs neck, body, abdomen without a step; the abdomen's top edge sits in line with the body's (vanilla's own joint). The countershading is measured across the boxes, so no band breaks at a seam. | none needed |
| 2 | Box heads, square eyes | The head is vanilla's hare head (box plus muzzle box), scaled 1.03-1.06. Adult eye 1x2 (catch-light over dark brown) with a pale ring: not a hole. The kit's eye was a black texel taking a third of the head's height. | kit eye dark brown (44 34 28) with a faint ring texel either side. The head box itself is unchanged (see Shape). |
| 3 | Hard pale fields | Belly, cheek and chin blended in a soft 2-3 texel gradient; the nape a strong orange band across the neck seen from behind. | stepped edge, one dither row, warm off-whites; the nape a wash |
| 4 | Flat fur | flat 0.18-0.21 against the hare's 0.15: smooth fields with lone dark ticks. | 6-level strands, 2-texel blobs, softer ticks: flat 0.13-0.15 |
| 5 | Pencil legs, post feet | Legs are vanilla's boxes (1.5 wide adult), shortened 0.85-0.95; hind feet as long as vanilla's or longer (the snowshoe 1.22 x 1.55). No pencils. | none needed |
| 6 | Tail mass | Fixed after run 2196: the puff 1.6 x 1.5 x 1.55 and out of the rump. | (41ed5898) |
| 7 | Painted straps | The cottontails' foreleg: the upper arm a solid rust box on the flank. | rust strongest low on the leg, fading up |
| 8 | Juveniles as scaled adults | Kits were vanilla's leveret with shorter ears: the muzzle longer than the head and an adult's legs. | head 1.14, legs 0.86, body 1.08 deeper; the coat plainer |

## Self-scores (1-5), offline, weakest first

Lines: Sil(houette), Pal(ette), Val(ue), Pix(el style), Det(ail), Craft (model), Anim(ation), Ctx (in context).

These replace the first pass's scores, which were about a point high (the coordinator's methodology review). Each is scored
against vanilla's hare in the same crop (r1/d and r1/e sheets, and run 22095's grade/ crops beside the hare yardstick for Ctx: ours | vanilla's hare at the same px/block), with vanilla's hare as about
4.5. They do not score progress from my own earlier state.

| Form | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| Snowshoe hare, winter | 3.5 | 3.5 | 3 | 3.5 | 3 | 3.5 | 4 | 3 | Beside the arctic hare offline it reads white, with black ear tips and a dark eye. In run 22095 it read mid-grey on a cloud-dulled plot, and the form depends on the face shading alone. |
| Kits and leverets | 3.5 | 3 | 2.5 | 3.5 | 3 | 3.5 | 4 | 2.5 | Compact and big-headed, which beats vanilla's leveret (a flat fill, long ears). But in run 22095 the brush kit and the leveret read as near-black lumps; batch 3 drops the 0.9 darkening. |
| Brush rabbit | 3.5 | 3.5 | 3 | 3.5 | 3.5 | 3.5 | 4 | 3 | Small, round and dusky, with short ears and a small dark tail. In game it is the darkest of all and its face detail closes up; the eye reads. |
| Mountain cottontail | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 4 | 3.5 | The black ear tips and the pale chin read from the three-quarter front. The coat goes grey on a dull plot, and it is hard to tell from the desert cottontail at range (as in life). |
| Desert cottontail | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 4 | 3.5 | The long upright ears, the pink inner ear and the eye read in game. The puff shows grey-white, not white, and the head and foreleg are as blocky as the hare's. |
| Snowshoe hare, summer | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 4 | 3.5 | Rusty brown, with a white chin and throat, black ear tips and pale long hind feet, all clear in the three-quarter front. Its saturation (sat98 0.54) is above the hare's (0.41). |

Animation: vanilla's twelve hare clips checked offline at walk, run, sit, sleep, longdig and death frames (no gaps, the long feet
stretch in the run). This scores a point below vanilla only because the shortened legs make the sit pose a little low. Craft: 15
boxes (17 with the torso caps), no uv rotation, density 0.94-0.99. Ctx from run 22095, before batch 3 (caps, brighter kits).

## In game

### Run 2196 (20261214-233616-2196-fauna-lagomorphs, 13 min, exit 0; reference/photos/graphics/lagomorphs/r1-game-1/)

- shotcheck: 0 of 13 pass. Every subject sat 3.3-3.5 degrees above the aim (box centres at 11-19 % of the frame height): the
  camera's eye is about 2.3 over the floor, not open_plots' assumed 2.6, and at the narrow fovs a rabbit needs that is the frame.
  The hare yardstick (fov 16), the brush rabbit's side (fov 8) and the kit (fov 5) were out of frame altogether; the leveret a
  sliver at the top. Nothing wrong with the spawns (chat: every spawn and freeze executed).
- What could be read (grade/ crops of the 34front and side shots): all read as rabbits, the summer snowshoe as a rusty-brown hare
  with black ear tips and big pale hind feet, the winter one white-grey with black tips; the desert's inner ear pink, the rusty
  nape and forelegs show. Two faults:
  - From the front the muzzle was a flat box with a 2x2 pinkish-brown pad on it: a pig's snout.
  - The cottontails' white puff did not show from the side: vanilla's tail sits mostly inside the abdomen.
- Fixes (41ed5898): the muzzle front pale like the whisker pads, the nose a slightly darker nostril row over a pale lip row; the
  puff 1.6 x 1.5 x 1.55 and moved 0.35 back and 0.7 up out of the rump (brush and snowshoe tails 0.2 back, 0.4 up). The sizes
  follow (nose to tail now counts the puff): 0.415, 0.456, 0.446, 0.594. Scenario: pitch for a 2.3 eye, each fov a step wider
  (hare 22, brush 10, cottontails 11, snowshoe 13, kit 7, leveret 8).

### Run 2 (20261215-021313-22095-fauna-lagomorphs, out reference/photos/graphics/lagomorphs/r1-game-2)

First queued as 20261215-013240-39275, then withdrawn from pending before any lane claimed it, so the checklist pass (46858273)
could go into the tree without writing under a queued run. Requeued; then, still unclaimed, its scenario was replaced in place
(same id and place in the queue) with the coordinator's rig fixes from new-mustelids (481b527e): the aim at the measured eye
height 2.29, and a warm-up that spawns every animal once beside the start point before the first plot (the first subject of a
run often did not show).

16 min, exit 0, lane 2. The build passed before batch 3 went into the tree.
- **shotcheck: 11 of 13 pass.** The hare yardstick and every subject are in frame and centred (the eye-height aim and the
  warm-up worked). Two shots failed only on size: the mountain cottontail's 34front (2.7 % of the frame) and the brush kit
  (2.9 %), both under the 3 % minimum. Fix: a fov step narrower each (10, 6.3).
- **grade/:** reference/photos/graphics/lagomorphs/r1-game-2/grade/ (13 crops, beside run 2196's: `--prev r1-game-1`).
- Read beside the hare yardstick in the same light: all read as rabbits and hares. The desert cottontail's long ears and pink
  inner ear show; the mountain's black ear tips and pale chin show; the summer snowshoe is the strongest (rusty, white chin,
  black tips, long pale feet). Faults:
  - **Patchy cloud.** The sand under the hare, desert and brush plots is bright, under the others dull brown, and the subjects
    dim with it (the winter coat went mid-grey). Not the texture: our winter skin averages 195 191 185, above the arctic hare's
    187 181 173. Fix: `/weather set clearsky` as the whales' scenario.
  - **Kits and leveret near-black**, partly the dull plots and partly the 0.9 darkening. Fix: not darkened (BABY_DARKEN 1.0).
  - The puffs read grey-white; the front views show the brick torso (fixed in batch 3 by the caps, not yet in game).

### Run 3 (20261215-033001-52200-fauna-lagomorphs, out reference/photos/graphics/lagomorphs/r1-game-3)

Batch 3 in game: torso caps (e606ad0c), brighter kits, clear sky, two fovs narrower (734e96a1), start tp at a 3.5 hover.
- **shotcheck: 9 of 13.** Empty frames: the brush rabbit's 34front, the kit and the leveret (each spawned and frozen, chat.txt),
  and the winter 34front touched the bottom edge. grade/: reference/photos/graphics/lagomorphs/r1-game-3/grade/
  (`--prev r1-game-2`).
- **Coordinator's grades:** cottontails and summer snowshoe about 3.25 (no gain on run 2), winter snowshoe about 2.75 (mid-grey,
  not white), kits ungraded. **Main fault:** the body reads as a pile of overlapping plates (shoulder plate, thigh plate, rump block,
  flank slabs, caps), armoured or folded paper at 3/4, not round and soft.
- **My grades, against the hare yardstick:** the same: 3.25 for the four adults' bodies (the heads, ear tips, eyes and muzzle
  pads read well from 3/4 front), the winter coat 2.75.
- **Why the winter coat read grey: the light, not the texture.** The plates' sand darkens plot by plot: 201, 194, 145, 127, 115,
  103, 92 in runs 22095 and 52200 alike, and new-turtles' runs the same (210 down to 42). server.log shows "A client reconnected,
  resuming game calendar" mid-run: the /time stop is undone, the day runs on, and plot 6 (the winter coat) is shot late. The
  texture is what the entity file names (textures.skin snowshoehare-{coat}-adult, no ByType override; the black ear tips show).
  **This affects every agent's open_plots runs.**
- **Why frames were empty:** the animal sees the camera at 5 blocks, inside the hare's flee range (14), and bolts in the 0.15 s
  before the AI removal. At fov 8-10 a few tenths of a block is out of frame. The offsets and the look were right.

### Batch 5 (b23f9441; approved, queued as run 4: 20261215-050521-65086-fauna-lagomorphs, out r1-game-4)

Shape (checklist 10, the plates):
- One rounded torso: the rump (abdomen) a lower box and one cap; the chest (body) small and plain (0.82 as wide, no cap).
- The shoulder (front leg) and haunch (back leg) boxes moved inside the torso outline (outer face 0.25 inside the side), so
  their edges no longer stand proud of the flank. The haunch is painted on the rump's side: an oval a step lighter, ringed by
  one darker texel row.
- The rump's ledge beside its cap is in the side colour, not the back's.
- Batch 4 (268b20c7, same commit's outputs):
  - desert ears 1.02, the longest;
  - puffs 1.8 x 1.7 x 1.7 and whiter (222 219 210);
  - the brush rabbit's tail white below its middle from the side;
  - forward-turned front paws;
  - the snowshoe's pale soles and hind-foot strip.

Paint:
- Winter coat near-white (sides 214, belly 220), the underside a step grey.
- Kits plainer (no haunch ring, duller puff, less pale feet).
- One-texel transparent gutters between faces of different elements in the atlas. No bleeding, and stylecheck's loc no longer
  counts packing seams as detail.
- Result: 0 numbers outside vanilla's bands on all ten skins.

Scenario (my own plot generator, fauna_pens untouched):
- `/time set 11:00` and `/time stop` before every pose.
- The animal spawned and its AI removed with the camera 25 up at the same spot (beyond flee range), then the camera set back on
  the spot by the same /rw tp and drop as the plate shot.
- A pit camera for the kit and the leveret (2.5 away, eye 0.95, new-turtles' pattern).
- The hover eye 2.23, from run 52200's framing (boxes centred at 44 % of the frame height with 2.29 aimed).

Sheets: reference/photos/graphics/lagomorphs/r1/f/.

### Run 4 (20261215-050521-65086-fauna-lagomorphs, out reference/photos/graphics/lagomorphs/r1-game-4)

Batch 5 in game. 16 min, exit 0.
- **shotcheck: 10 of 13.** The kit and the leveret are framed from the pit camera (9 and 12 % of the frame). Subjects sit at
  the frame's middle (eye 2.23 right).
- **Empty:** the hare yardstick, the brush rabbit's 34front and the mountain's 34front. Each was spawned with the camera 25 up
  and its AI removed (chat.txt); the camera came back to the plate shot's exact spot (the same y, 112.5). Each shot is
  pixel-identical to its plate, not even a shadow, so the animal was not drawn at all. Runs 22095 and 52200 had 0 and 3 such
  frames with the old spawn method, so this looks like a client entity-render dropout rather than a step that missed.
- **grade/:** reference/photos/graphics/lagomorphs/r1-game-4/grade/ (`--prev r1-game-3`).
- **Coordinator's grades:** cottontails 3.5 (from 3.25: the consolidated torso reads rounder, the painted haunch beats
  geometry), summer snowshoe 3.5, winter 3.25 (from 2.75: light grey and cool, not snow-white), kits and leveret 3.25. The
  remaining craft fault: the thigh box's outline against the rump shows as a flat panel on the side views.
- **My grades:** the same.
- **The light, again.** `/time set 11:00` and `/time stop` ran before every pose (15 times in chat), and the plates still
  darkened from plot 5 on: 209, 209, 209, 209, 162, 137, 118, 109. The calendar was not the whole cause. A darkening that
  grows with each plot levelled seconds before its shots fits the light of freshly WorldEdited ground lagging behind.
- **Measured:** the winter coat's brightest 15 % read 118 111 100 on a plot whose sand read 159 134 97. The desert's read
  187 163 128 on sand 236 205 160: about 0.8 of the sand, so roughly 0.75 of the texture value.

### Batch 6 (eb107e35; approved, queued as run 5: 20261215-062110-27447-fauna-lagomorphs, out r1-game-5)

- **Winter coat** about 242, a little warm (sides 242 239 232, belly 246 243 237), the underside x0.7. Black ear tips kept.
  stylecheck p98 251, p2 162: inside the bands.
- **Ledges** (FAUNA brief, 074f80a7): the rump's up face and any exposed limb top at 0.74 of the side value (LEDGE_K).
- **The thigh box** takes the rump's own coat where it lies over the rump's side, so its outline no longer shows, and it sits
  one texel deeper (0.75 inside the rump's side).
- **Scenario:**
  - Every plot is levelled first, then a 15 s wait, then the shots (for the light).
  - A 1.5 s settle before each shot (was 0.7).
  - The time reset, the far freeze and the pit camera stay.
- **Checks:** shapecheck (with d295a38e's triplet check) passes, stylecheck 0 numbers outside the bands.
- **Sheets:** reference/photos/graphics/lagomorphs/r1/g/.

### Run 5 (20261215-062110-27447-fauna-lagomorphs, out reference/photos/graphics/lagomorphs/r1-game-5)

Batch 6 in game, exit 0.
- **shotcheck: 11 of 13.** The brush rabbit's 34front was 3.0 % of the frame (at the threshold). The desert's side was empty.
  The `rmbh taskai` echo just before that shot answered "has no such behavior", so the animal existed with its AI removed, and
  the empty frame was a render dropout, not a missed spawn or a bolt.
- **The winter texture loaded:** the subject's mean rose from 88 to 97 on the same plot.
- **Plate sand by plot** (mean grey of the empty plate). This run and run 4 give the same values, so the dimming depends on
  the plot's position, not on time or levelling. Level-then-wait did not fix it either. The rig agent is looking into it.

  | Plot | Subject | Plate |
  |---|---|---|
  | 1 | hare yardstick | 209.8 |
  | 2 | brush rabbit | 209.8 |
  | 3 | desert cottontail | 201.5-209.8 |
  | 4 | mountain cottontail | 209.8 |
  | 5 | snowshoe, summer | 153.9 / 162.0 |
  | 6 | snowshoe, winter | 134.8 / 137.1 |
  | 7 | brush kit (pit) | 118.0 |
  | 8 | leveret (pit) | 109.1 |

  The coordinator reads 201-210, 154-162, 135, 111 and 103.
- **Coordinator's grades:**

  | Animal | Grade | Note |
  |---|---|---|
  | Cottontails | about 3.5 | – |
  | Summer snowshoe | about 3.5 | – |
  | Winter snowshoe | about 3.25 | its grey is mostly plot light (135) |
  | Kits and leveret | not graded | plots 7-8 too dark |

  Colour is judged on plots 1-4 only until the light is fixed.
- **Faults that light does not explain:**
  - pale lines along the flank bottoms and the leg tops (brush rabbit 34front, summer side);
  - the winter hare's haunch reads as a separate box with a step in the 34front;
  - heads (shared fault pass, methodology review 4).

### Batch 7 (after run 27447)

Flat-colour debug renders (each element one colour; up faces at 1.0, sides 0.75, down 0.5) found the boxes behind the faults:

- **The step at the haunch** was the rump's front face. The chest (body) had been narrowed to 0.82, so the rump's lower box
  stood 0.31 voxel proud of it on each side. Its forward-facing strip caught the light beside the chest.
  - Fix: the chest is now as wide as the rump's lower box, less a twentieth of a voxel each side so the faces do not
    z-fight. The flank runs on in one plane.
  - The rump's cap still carries the rounding over the back (checklist 10).
- **The pale flank bottoms** were not ledges. They were the belly colour painted on the lowest rows of the torso's side faces,
  which showed as a white line from the side.
  - Fix: on the torso's side faces the lowest rows go only a third of the way to the belly colour.
  - The white stays underneath and on the chest front, where a sitting rabbit shows it.
- **The pale leg tops** were the up faces of the long hind feet and the fore paws. They were painted pale (foot colour) and
  lit 1.35x.
  - Fix: every foot and paw top is now a ledge, the foot side's middle colour at LEDGE_K (0.74).
  - The snowshoe's pale hind-foot strip along the underside edge stays.
- **Wedge head** (FAUNA methodology review 4, shared fault 1). The head box is now the cheeks, full width, with a crown cap on
  top:
  - The crown is 22 % of the head's height and 1/6 of its width narrower each side (a texel), built with the same `_cap` as
    the rump.
  - The cheeks' top beside the crown is a ledge at LEDGE_K.
  - The muzzle's top comes down to the cheeks' top, so the muzzle sits a crown's height below the forehead and narrower than
    it. The nose comes down with it.
  - From the front the face now tapers from the cheeks to the crown and to the nose.
  - The eye sits high on the cheeks, just under the crown (fr 0.8, was 0.66 of a taller box).
  - The kits get the same wedge, sized from their own head.
- **Ears from photo ratios** (shared fault 2). I measured ear height against head height (crown to chin) in front-view
  photos:

  | Animal | Ear / head (photos) | Factor (photo × 0.875) | Ear before | Ear now |
  |---|---|---|---|---|
  | European hare (vanilla) | about 1.6 | 1.4 | – | – |
  | Desert cottontail | about 1.5 | about 1.3 | 1.39 | kept |
  | Mountain cottontail | about 1.2 | 1.05 | 1.02 | 1.05 |
  | Brush rabbit | about 1.1 | 0.96 | 0.87 | 0.96 |
  | Snowshoe hare | about 1.2 | 1.05 | 1.09 | 1.06 |

  - The factor is 0.875 because vanilla's European hare model has an ear 1.4 times its head height (3.5 / 2.5), while the
    animal's photo ratio is about 1.6.
  - The desert's ears stay at 1.39: they were lengthened on request after run 22095, and they are still the longest of the
    four.
- **Scenario:** the snowshoe hares are now on plots 1 and 2, the hare yardstick on 3 and the brush rabbit on 4. The desert,
  the mountain and the young come after.
  - Shot names keep their numbers, so `gradesheet --prev` still pairs them.
- **Checks:**

  | Check | Result |
  |---|---|
  | densitycheck lagomorph (checklist 11) | 0 findings |
  | shapecheck | passes |
  | stylecheck entity | 0 numbers outside the bands, vd 11.5-19.3 |
  | scenariocheck | 21 spawns, 0 unknown |
  | assetcheck | 0 orphans |
  | validate | no errors in our files |

- **Sheets:** reference/photos/graphics/lagomorphs/r1/h/.

### Run 6 (20261215-072816-18118-fauna-lagomorphs, out reference/photos/graphics/lagomorphs/r1-game-6)

Batch 7 in game. The snowshoes were on plots 1-2, and the light was even.

- **shotcheck: 12 of 13.** The desert's 34front was at exactly 3.0 % of the frame. The brush and mountain 34fronts were at 3.2 and
  3.1 %, so those three are now shot at a narrower field of view.
- **grade/:** reference/photos/graphics/lagomorphs/r1-game-6/grade/ (`--prev r1-game-5`).
- **Coordinator's grades:**

  | Animal | Grade | Change |
  |---|---|---|
  | Brush rabbit | 3.5 | – |
  | Desert cottontail | 3.4 | – |
  | Mountain cottontail | about 3.5 | – |
  | Snowshoe, summer | 3.6 | from 3.5 |
  | Snowshoe, winter | 3.5 | from 3.25 |
  | Kits and leveret | about 3.4 | – |

- **What worked:** the winter coat reads white with black ear tips, the ears are better proportioned, and the belly paint is fixed.
- **Faults:**
  - The hind leg reads as a separate grey plank: the haunch and foot boxes stand proud, with hard edges and lit tops.
  - The muzzle is a square box with a pale plate on its front.
  - The desert's side was caught mid-hop.
  - The desert's 34front is too small.

### Batch 8 (after run 18118; FAUNA methodology review 5)

**Overlay first** (review 5). I rendered the snowshoe and the brush rabbit flat-coloured from the side in the idle pose, and laid
each over its side photo at the same scale: nose to rump span, on the ground line, 50 %. The overlays are in
reference/photos/graphics/lagomorphs/r1/i/overlay-*.png.

- **Body, back line, rump and head size** fit the snowshoe photo within a few pixels. The brush photo holds its head and back
  higher (sitting alert, against the idle crouch): a pose difference, not a proportion.
- **The muzzle length fits.** Eye to nose is 51 px on the model against 55 on the photo. So the muzzle was not shortened.
- **The ears rose a voxel ahead of the photo's,** over the eye, on both animals. The ears' roots moved back by 0.35 of the head's
  length, to just in front of the head's back. The second overlay puts the snowshoe's ear on the photo's ear.

**Hind leg plank (fault 1).** The flat render showed the plank was the hind foot. The snowshoe's foot had been widened by 1.55
in thickness as well as in width, so it lay as a 1.55 x 1.55 slab along the rump's side.
- The foot keeps its length and breadth but is 0.9 of vanilla's thickness: a long low box.
- Its outer face is 0.1 voxel inside the rump's side, so nothing stands proud. The thigh was already 0.75 inside.
- Paint: above its lowest 0.6 voxel the foot takes the haunch's coat, so the flank runs down to the ground. Its top is that coat
  at LEDGE_K. The foot's own colour, and the snowshoe's pale sole strip, show only low and at the toes.

**Muzzle (fault 2) and the wedge, rebuilt to review 5's step rule:**
- **Crown:** one texel high (0.5 voxel), inset a texel on all four sides, front and back included. It was 22 % of the head's
  height and ran the head's full length, which review 5 says reads as a helmet.
- **Muzzle:** its top a texel under the cheeks' top, so a voxel under the forehead in two one-texel steps. It is 1.5 high and 2.5
  wide (5 texels, odd, so the nose and the lip have a middle texel).
- **Nose:** a voxel narrower than the muzzle (a texel in each side), a texel under its top, and standing a texel out of its front.
  The muzzle narrows to it from every view.
- **Jaw:** centred under the muzzle, its top tucked into it.
- **Paint:**
  - The split upper lip is a dark Y of one-texel lines on the nose's front: the arms in the top row's corners beside the nostril
    pad, the stem down the middle, pale whisker pad either side.
  - The pale chin and whisker pads are on the lower half only: on the muzzle's sides, on its front rim round the nose and on the
    nose's sides.
  - The muzzle's top (the bridge) is the forehead's fur, not the pale muzzle colour, which read as a plate from the front. The
    nose's top is that colour at LEDGE_K.
  - The pale cheek band under the eye is at 0.45 (was 0.8). It had run on from the whisker pad to the neck as one pale line in
    the side views.
- **The young** keep vanilla's leveret head with no crown (review 5: crowns on kits read as helmets). Their eye is now one
  dark-mid texel at 0.55 of the head ground, with no ring and no black (review 5).

**Measured photo ratios** (review 5: measure, don't estimate). Batch 7's "about" figures were estimates; these replace them.

Ears: the visible ear (root to tip) over the head's height (crown to chin), on the photos in
reference/photos/graphics/lagomorphs/photos/ (sources.txt):

| Animal | Photo | Pixels (ear / head) | Photo ratio | Model before | Model now | Ear factor |
|---|---|---|---|---|---|---|
| Snowshoe hare | snowshoehare-summer.jpg (side) | 83 / 88 | 0.95 | 0.73 | 0.95 | 0.78 to 0.959; ear tilt back 38 to 22 degrees (photo about 13) |
| Brush rabbit | brushrabbit.jpg (side, far ear) | 156 / 185 | 0.84 | 0.64 | 0.84 | 0.73 to 0.895 |
| Mountain cottontail | mountaincottontail.jpg (front) | 114 / 166 | 0.69 as seen, 0.80 corrected | 0.71 | 0.80 | 0.78 to 0.853 |
| Desert cottontail | desertcottontail.jpg (side, head down) | 145 / see note | 1.49 | 1.02 | 1.02 | kept at 1.02 |

- **Model ratios** use the same definition: the ear's length less its root's depth in the head, over the head's height to the
  jaw's bottom.
- **Mountain:** the front photo foreshortens ears tipped about 30 degrees back, so I corrected it by cos 30.
- **Desert:** the head is pitched down, so I went through eye-to-nose instead. Ear over eye-to-nose is 2.07 on the desert, 1.32
  on the snowshoe and 1.19 on the brush rabbit. The brush and snowshoe agree with their ear/head ratios (0.90 against 0.88), so
  that scales the desert to 1.49.
- **Why the desert stays at 1.02 (coordinator's decision, after run 47411 was queued):**
  - The photo's head is pitched down toward the ground, which foreshortens the skull. Eye-to-nose and crown-to-chin both read
    short, so any ear ratio taken over them comes out too high.
  - Published ear and skull lengths give about 1.07 times the snowshoe's ratio, which is the 1.02 the model has.
  - Taking the photo's 1.49 would make the ear 4.9 voxels, longer than vanilla's European hare's (3.5).
  - The 1.49 is a foreshortening artefact, not a measurement to follow.

Muzzle, from the overlay and the mountain cottontail's front photo:

| Measure | Photo | Model |
|---|---|---|
| Eye to nose / head height (snowshoe side) | 0.65 | fits the overlay (51 px against 55) |
| Muzzle top under the forehead / head height (snowshoe side) | 0.41 (35 / 85 px) | 0.39 (1.0 / 2.57) |
| Muzzle front height / head height (snowshoe side) | 0.53 (45 / 85 px) | 0.58 (1.5 / 2.57) |
| Whisker pads / cheek width (mountain front) | 0.44-0.5 (55-65 / 125 px) | the nose box: 0.49 (1.5 / 3.06) |
| Nose pad / whisker pads (mountain front) | 0.64 (35 / 55 px) | nose / muzzle box: 0.6 (1.5 / 2.5) |

**Scenario:**
- Each animal is frozen with the camera 25 up in one 40 ms cmdseq. Its walking tasks are stopped by id first (skunk-opossum's
  tested fix), then its AI is removed, then `stopanim` runs on walk, run, sniff, dig and longdig. In run 18118 the desert's side
  was caught mid-hop.
- Every shot, plate and animal, waits at least 3 s after the camera drop (review 5; Rig notes).
- The field of view is narrower for the 34fronts: brush 10 to 8, desert 11 to 9, mountain 10 to 8. That puts them at about 4.5-5 %
  of the frame, and the sides at 6.5-8.5 %.

**Checks:**

| Check | Result |
|---|---|
| densitycheck lagomorph | 0 findings |
| shapecheck | passes |
| scenariocheck | 21 spawns, 0 unknown |
| stylecheck entity | 0 numbers outside the bands, vd 11.6-20.0 |
| assetcheck | 0 orphans |
| validate | no errors in our files |

**Sheets:** reference/photos/graphics/lagomorphs/r1/i/ (with the two overlays).

### Run 7 (20261215-083904-47411-fauna-lagomorphs, out reference/photos/graphics/lagomorphs/r1-game-7)

Batch 8 in game. It took 31 min, over the 24 min limit.
- **shotcheck: 6 of 13.** Seven frames were empty: the yardstick, the brush 34front, the desert side, the mountain 34front, both
  snowshoe 34fronts and the winter side.
- **The freeze itself ran:** chat.txt has "task stop executed" 65 times, "animation stopped" 65 times and "behavior removed" 13
  times.
- **The pre-shot echo found each animal within 20 blocks, but not in frame.** By the brief's update b27ff506 (skunk-opossum run
  24794), empty frames are animals that moved before the freeze held, not render dropouts. That corrects my run 5 note.
- **grade/:** reference/photos/graphics/lagomorphs/r1-game-7/grade/ (`--prev r1-game-6`).
- **Coordinator's grades:**

  | Animal | Grade | Before |
  |---|---|---|
  | Brush rabbit | 3.55 | 3.5 |
  | Mountain cottontail | 3.55 | 3.5 |
  | Snowshoe, summer | 3.55 | 3.6 |
  | Desert cottontail | 3.45 | 3.4 |
  | Leveret | 3.4 | – |
  | Snowshoe, winter | not graded (both frames empty) | 3.5 |

- **What improved:** longer ears with pink inner faces on the brush and mountain cottontails, and the mountain cottontail's tail
  and rump.
- **Faults:** the leveret's eye, the desert's wide square muzzle with two dark nostril dots, the snowshoe's far ear as a thin
  stick, the cottontails' muzzle stepping out like a snout, and no painted volume.

### Batch 9 (after run 47411)

1. **Leveret eye.**
   - It was already one texel at 0.55 of the head colour (batch 8).
   - The leveret's head side is only 2 x 3 texels, so that one texel is half the head's width and read as a dark square.
   - It is now 0.7 of the head colour: still the one dark-mid texel, but no longer a hole.
   - A smaller eye would need a finer grid than the body's, which checklist 11 rules out.
2. **Desert muzzle** (all four animals share the head builder).
   - **Shape:** the muzzle box is 2.0 wide (was 2.5) and the nose 1.0 (was 1.5). Cheeks 3.0, muzzle 2.0 and nose 1.0 make a
     wedge in one-texel steps each side.
   - **Photo ratios** (mountaincottontail.jpg, front, 125 px cheeks):
     - whisker pads 55-65 px, 0.44-0.5 of the cheeks;
     - nose pad 35 px, 0.28 of the cheeks.
   - **Model ratios:** the muzzle box is 0.65 (the step between the pads and the cheeks) and the nose 0.33.
   - **Paint:** a soft Y on the 2-texel nose. The top row is one mid-dark texel each side (0.78 of the nose/muzzle mix, was 0.55),
     meeting at the middle, with a pale whisker pad below. An odd-width nose would also get a stem.
   - Flat-colour front, 3/4 and side views: reference/photos/graphics/lagomorphs/r1/j/flat-desert-head.png.
3. **The snowshoe's far ear.**
   - **Cause:** the ears' broad faces looked forward (28 degrees round) with a 30 degree outward splay, so from the raised game
     camera the near ear showed its face and the far ear its edge. It was not a UV fault: each ear face has its own unrotated
     rectangle.
   - **Fix:**
     - All ears are turned 40 degrees round (ear_ry), so both present about 1.2 voxels to the side and to the front.
     - The snowshoe's splay is 16 degrees, as the cottontails' (was 30).
     - Both ears are the same width (they always were: 1.15 on the snowshoe).
4. **The cottontails' muzzles stepping out like a snout.**
   - **Steps:** with the 2.0 muzzle the step from cheek to muzzle is now one texel and inset on the sides, as is the step on top
     (rule 1). The nose is a further texel in.
   - **Rounding paint:** on the muzzle's sides the front column is ×0.9, and on its top the two outer columns are ×0.92, so its
     edges turn away instead of standing square.
5. **Paint the volume** (review 5), on every species, adults and young:
   - **Gradient:** every non-top face of the torso (body, abdomen, neck and their caps) is multiplied by 0.88 + 0.20·h, with h
     from the belly line (0) to the back line (1) of the torso's profile. That is +8 % at the top and −12 % at the belly.
   - **Rims** (adults): one texel ×0.86 on the body's and the rump's sides, between 0.2 and 0.8 of the height:
     - just behind the shoulder (the foreleg's back edge);
     - just in front of the haunch (the painted haunch's front edge).
   - **Haunch:** its old one-texel ×0.91 ring is gone. The rim carries its front edge, and the lift inside the oval fades out over
     a texel instead of a hard hem.
   - **Ledge tops** stay at LEDGE_K.
- **Scenario** (brief b27ff506, in full):
  - Each animal is spawned and frozen in one 40 ms cmdseq: stoptask on wander, fleeentity, stayclosetoentity, seekfoodandeat and
    getoutofwater, then `rmbh taskai`, then stopanim on walk, run, sniff, dig and longdig.
  - Then `/entity locateg` logs its position, and ShotBot's `orbit` aims on it:
    - adults from 5 blocks, 90 degrees for the side and 45 for the 3/4 front, the eye 2.23 over its feet;
    - the leveret from 2.5 blocks, the eye 1.62 over its feet (orbit can't use the old pit).
  - The shot, then `/entity remove`, then the plate from the same camera.
  - The 3 s waits and the separate levelling pass with its 15 s wait are gone; each plot is levelled as it is reached.
  - The hare yardstick and the brush kit are cut (the leveret stands for the young).
  - scenariocheck estimates 10 min (17 spawns, 11 shots); run 47411 was estimated at 15 and took 31.
- **Checks:**

  | Check | Result |
  |---|---|
  | densitycheck lagomorph | 0 findings |
  | shapecheck | passes |
  | scenariocheck | 17 spawns, 0 unknown, 10 min |
  | stylecheck entity | 0 numbers outside the bands, vd 10.4-20.7 |
  | assetcheck | 0 orphans |
  | validate | no errors in our files |

- **Offline renders:** reference/photos/graphics/lagomorphs/r1/j/.

### Run 8 (20261215-102917-44546-fauna-lagomorphs, out reference/photos/graphics/lagomorphs/r1-game-8)

Batch 9 in game.
- **shotcheck: 9 of 11.** The empty or failed frames:
  - the mountain cottontail's 34front was empty;
  - the leveret's side was off-frame (orbit from the hover cannot frame a leveret).
- **The aim works:** the orbit and locateg aiming framed every adult that stayed on its mark.
- **grade/:** reference/photos/graphics/lagomorphs/r1-game-8/20261215-102917-44546-fauna-lagomorphs/grade/.
- **Coordinator's grades:**

  | Animal | Grade | Before |
  |---|---|---|
  | Desert cottontail | 3.6 | 3.45 |
  | Snowshoe, winter | 3.65 | – |
  | Snowshoe, summer | 3.6 | 3.55 |
  | Brush rabbit | 3.55 | 3.55 |
  | Mountain cottontail | 3.55 | 3.55 |

- **The one fault for batch 10** (methodology review 6: one fault per batch): the folded hind leg read as a large flat
  rectangular slab on the flank, a separate panel. It was clearest on the brush rabbit's side and the summer snowshoe's 3/4.

### Batch 10 (after run 44546; methodology review 6): the haunch

**Diagnosis** (flat-colour renders, one colour per element):
- **The slab was the rump box itself.** The abdomen is tilted -34 degrees, so its side is a diamond in side view. On the snowshoe
  its corners are (7.35, 3.0), (10.67, 0.76), (12.54, 3.54) and (9.22, 5.77) voxels. The lower corner reaches the ground at
  x 10.7, and its broad flat side was the "panel".
- **The thigh boxes were hidden inside it,** so nothing on the flank read as a haunch.
- **The painted haunch oval** (runs 52200-44546) sat on that flat face and could not round it.

**Photo measurements** (overlay of a flat side render on each photo, head turned to match):
- **snowshoehare-summer.jpg** (side, sitting):
  - body from nose (x 565) to rump (x 237), 328 px; back top y 318; ground y 497;
  - haunch x 240-380 and y 385-480;
  - so the haunch's front edge is 0.44 of the body length from the rear;
  - it runs from 0.10 to 0.63 of the height;
  - length to height is about 1.47.
- **brushrabbit.jpg** (side, faint outline): the haunch is about 0.49 of the body length long and 0.55 of the height tall.
- **How far it stands out:** I have no top-view photo. I used one texel (0.5 voxel), inside review 6's 1.5-texel limit.

**Shape** (make_lagomorphs_shape.py `_haunch`, all four species, adults and young):
- **A haunch box each side.** Each is a child of the rump, so it rides with it in every animation, but it is level (it does not
  take the rump's tilt).
- **Size:** the front edge is 0.44·L from the rear, and it spans 0.10-0.63 of the height (HAUNCH_L, HAUNCH_Y).
- **One texel proud:** the outer face is 0.5 voxel beyond the rump's side (HAUNCH_OUT).
- **Rounds into the rump at the back:** the back edge is one texel inside the rump's rear outline, at the haunch's middle height.
- **Reaches the midline:**
  - The first try was a 1.5-voxel plate. It left a hollow under the rump's lower front corner, and from the 3/4 view its front
    face stood as a loose panel (r1/k/b10-first-try-brush.png).
  - Each haunch now reaches the middle, so the two make one solid mass under the rump.
  - The inner face is never seen and is left out.
- **Unchanged:** the thigh boxes stay tucked inside and keep vanilla's leg animation. In the run, the haunch rides on the rump
  while the legs reach out behind (r1/k/b10-run.png).

**Paint** (make_lagomorphs.py): the haunch is shaded by paint, not by its edges.
- **Its sides take the flank's own coat at the same height:** the same h from the profile, the same countershading and the same
  0.88 + 0.20·h volume gradient. So its top and back carry on into the rump with no tonal edge.
  - Below the rump's belly line the profile's h is about 0, so h is floored at 0.3.
  - Without the floor, the lower half first greyed toward the belly colour and then (with no belly mix) turned into a dark
    rectangle.
- **On top of the coat:**
  - a soft light over the upper middle, up to +6 % (the round of the thigh);
  - a crease in front: the front column ×0.86 and the next column ×0.94;
  - a shade along its foot (the bottom row ×0.92).
- **The faces round the edge:**
  - the front face is the crease's shade, ×0.84 at the outside to ×0.74 at the midline (under the belly);
  - the top is a ledge (LEDGE_K) like the rump's;
  - the back face is the side coat ×0.92.
- **The rump's painted oval is gone.** The rump's rim in front of the haunch now follows the haunch box's front edge.

**Overlays** (review 6, before and after; reference/photos/graphics/lagomorphs/r1/k/):
- b10-overlay-snowshoe-before.png, b10-overlay-snowshoe-after.png, b10-overlay-brush-before.png and b10-overlay-brush-after.png.
- **After:**
  - The haunch's front edge lands on the photo's (snowshoe: x 395 against 380).
  - The haunch's top is a little under the photo's.
  - Its back stops about 65 px short of the photo's rump line. That strip is the rump's own lower rear, painted in the same
    coat, so the side reads as one mass.
  - Pushing the box further back would put its corner outside the tilted rump's outline. Rounding into the rump wins.
- **Textured closeups:** b10-closeups.png (desert, summer snowshoe, brush, mountain, brush kit; side and 3/4) and b10-run.png.

**Scenario** (the leveret's framing; coordinator: the far freeze plus teleport-back):
- **The leveret** has a fixed pit camera, 2.5 blocks due east of the mark:
  - a one-block pit dug in the floor under the camera;
  - the eye 0.95 over the floor, looking west;
  - pitched -19.2 degrees at its middle, 0.08 over the floor (its shape without the ears is 0.135 of a block tall).
- **Order:**
  1. The plate is shot first.
  2. The camera goes 25 up over the centre.
  3. One 40 ms cmdseq does the spawn, the freeze and `/tp e[...] ~ ~-24.4 ~` back onto the mark.
  4. locateg logs the position, the camera comes back down the same way, and the shot is taken.
- **The adults** keep the orbit aim. Their freeze also ends with the same tp back onto the mark (0.1 over the floor), for run
  44546's empty mountain 34front.
- **scenariocheck:** 17 spawns, 0 unknown, estimated 13 min.

**Checks:**

| Check | Result |
|---|---|
| stepcheck cottontail snowshoe | 0 findings, 0 warnings |
| densitycheck lagomorph | 0 findings |
| shapecheck | passes |
| scenariocheck | 17 spawns, 0 unknown, 13 min |
| stylecheck entity | all ten skins ok, vd 9.3-21.2 |
| assetcheck | 0 orphans |
| validate | OK |

**Run 9:** 20261215-141451-36063-fauna-lagomorphs (queued; commit 33f8baef). Output: reference/photos/graphics/lagomorphs/r1-game-9/.

## For the coordinator

### Proposed Wildlife.Own rows

Real metres and degrees C (the Own columns: prefix, minM, maxM, minT, maxT, minRain, maxRain, maxForest, maxShrubs):

```
("cottontail-brush-",     -10, 2000,   8, 20, 0.30f, 1.00f, 0.70f, 1f),
("cottontail-desert-",   -100, 2000,  12, 28, 0.00f, 0.50f, 0.30f, 1f),
("cottontail-mountain-",  300, 3400,  -6, 16, 0.05f, 0.55f, 0.50f, 1f),
("snowshoehare-",         600, 3300, -30, 30, 0.30f, 1.00f, 1.00f, 1f),
```

- Snowshoe: temperature open as the marmot's (the runtime spawner reads the sea-level climate, which would shut a mountain animal
  out), the height band and the boxes are the limit. It needs forest: the Own row has no minForest column (Own's Edit sets
  MinForest 0); the entity file asks minForest 0.4. Please add a minForest column, or a ModFauna-style row, so it stays in conifer
  forest (with minForest about 0.4).
- Brush rabbit: lives in dense brush; the entity file asks minForestOrShrubs 0.2, which Own's Edit resets to 0. Same request
  (a minForestOrShrubs column), or accept it a little wider.
- Only snowshoehare-summer has spawn rows (snowshoehare-winter is a skin waiting for the season code). The prefix "snowshoehare-"
  catches both.

### Range boxes (S, N, W, E; degrees, west negative)

- brush rabbit (from the Columbia south, west of the Cascade-Sierra crest, to Baja; not in Washington):
  B(42.0, 46.3, -124.7, -122.0) western Oregon; B(38.5, 42.0, -124.5, -121.0) northern California west of the crest;
  B(35.0, 38.5, -123.0, -119.6) central coast, Coast Ranges and the Sierra's west slope; B(32.5, 35.0, -121.0, -116.3) southern
  California west of the deserts.
- desert cottontail (California only on our map; none in Oregon or Washington): B(35.0, 40.6, -123.0, -118.5) the Central Valley
  and inner Coast Ranges; B(32.5, 35.0, -120.8, -114.1) southern California and the Mojave and Colorado deserts; B(35.0, 37.6,
  -118.5, -114.1) Owens Valley, Death Valley, the eastern Mojave.
- mountain cottontail (east of the Cascades and Sierra): B(42.0, 49.0, -121.6, -116.4) eastern Washington and Oregon; B(40.0,
  42.0, -122.0, -119.9) the Modoc Plateau and Lassen; B(35.8, 40.0, -119.8, -117.5) the Sierra's east side and the White
  Mountains.
- snowshoe hare: B(47.3, 48.3, -124.5, -122.8) the Olympics; B(45.6, 49.0, -122.2, -120.3) the Washington Cascades; B(47.5, 49.0,
  -120.3, -116.9) the Okanogan and Selkirks; B(44.3, 46.3, -119.6, -116.4) the Blue Mountains and Wallowas; B(42.0, 45.6, -122.6,
  -121.2) the Oregon Cascades; B(37.5, 41.0, -121.8, -119.3) the Sierra Nevada (L. a. tahoensis, Lassen to Yosemite).

### Channel Islands

No, for all four (no native rabbit or hare on the islands; the feral European rabbits of Santa Barbara Island are gone).

### Zoo zones (config/zoo.json habitat codes)

- brush rabbit: chaparral (zone california); also fits redwood and oakwood.
- desert cottontail: desert (zone deserts); also oakwood (the valley's).
- mountain cottontail: steppe (zone greatbasin); also eastpine.
- snowshoe hare, summer coat: sierra (zone sierra); also subalpine and westconifer.

### Seasonal coat code (C#; not done here)

The snowshoe moults twice a year (white from about November to April where snow lies; brown the rest). Western Washington's
lowland snowshoe (L. a. washingtonii) stays brown all winter, so the swap should follow the snow and cold at the animal, not the
date alone. Two ways:
1. **Swap the variant (simplest, no renderer work).** A server mod system that, every in-game day, for each loaded
   snowshoehare-summer-* / -winter-* entity checks its position's climate (temperature below about 0 C this month, or snow
   cover) and, when the coat is wrong, replaces it with the other coat's entity of the same age and gender at the same place
   (health, generation, gender and multiply state copied). Both coats exist as types, so spawn rows, names and the handbook
   already work. Spawn rows for the winter coat could then be dropped for good.
2. **One type, the texture by a watched attribute.** A behaviour sets WatchedAttributes "coat" and the client re-tesselates the
   shape with the summer or winter skin (EntityShapeRenderer texture override). More code; no entity replacement.

### Open questions

- The creature items (itemtypes/creature/creature-{cottontail,snowshoehare}.json) and patches/lagomorph-prey.json are not in the
  ownership table; they are new files of my species only (as the marmot's items and the equids' prey patch).
- The cougar now hunts them (coordinator). Their flee lists already carry "cougar-*" (and coyote-*, felinae-*, caninae-*) since
  the first batch, so nothing changed on our side. Should our coyote and the bobcat patch hunt them too? Those target lists
  belong to qa-cougar and qa-bobcat.
- The torso caps raise the box count to 17 (vanilla's hare 15). Fine by checklist 10, or keep the cap on the abdomen only?
