# Squamates, round 1 (new-squamates agent, 2026-12-15)

The West Coast's missing snake and lizards for the Asset Pack (brief: FAUNA-2026-12-14.md). Vanilla has no reptiles. The
yardsticks are vanilla's European hare (a ground animal of the snake's footprint), its kit (the fence lizard's scale) and the
grub (the horned lizard's scale). Hieronymus's reptiles brings only amphibians and the banded gecko here: none of its species
is duplicated, and none of its files (or any other mod's) was opened.

| Species | Entity codes | Real size used | Client size |
|---|---|---|---|
| Western rattlesnake (*Crotalus oreganus*), three skins: Northern Pacific (*C. o. oreganus*), Southern Pacific (*helleri*), Great Basin (*lutosus*) | realworldassets:rattlesnake-{northernpacific,southernpacific,greatbasin}-{adult,baby}-{male,female} | 0.95 / 1.02 / 1.08 m total length; neonate about 28 cm | 0.95 / 1.02 / 1.08; baby 0.29 |
| Mojave rattlesnake (*C. scutulatus*), same entity (cheap: a skin) | rattlesnake-mojave-* | 0.92 m | 0.92 |
| Sidewinder (*C. cerastes*), same entity, own shape (horned brows) | rattlesnake-sidewinder-* | 0.62 m | 0.62; baby 0.2 |
| Western fence lizard (*Sceloporus occidentalis*) | fencelizard-{adult,baby}-{male,female} | 20 cm snout to tail tip (8.5 cm body) | 0.93; baby 0.37 |
| Coast horned lizard (*Phrynosoma blainvillii*) | hornedlizard-coast-{adult,baby}-{male,female} | 11 cm | 0.88 |
| Desert horned lizard (*P. platyrhinos*) | hornedlizard-desert-* | 9 cm | 0.74 |

All codes carry a gender variant (both sexes look alike except the fence lizard), because Wildlife.Report lists only
`-adult-male` codes of our own animals.

## Files

- Generators (run in this order, then tools/assets/merge_lang.py):
  - tools/assets/fauna/make_squamates.py: the main script. It writes the shapes, skins, entities, creature item and lang part.
  - Its helpers:
    - make_squamates_lib.py: box model, uv packing, forward kinematics, animation keys.
    - make_squamates_shapes.py: rigs and animations.
    - make_squamates_paint.py: skins painted in model space.
  - tools/assets/fauna/make_squamates_sheet.py: offline sheets.
  - tools/assets/fauna/make_squamates_scenario.py: the rig scenario.
- Shapes: realworldassets/assets/realworldassets/shapes/entity/animal/reptile/{rattlesnake, rattlesnake-horned, fencelizard,
  hornedlizard-coast, hornedlizard-desert}.json, plus a `-baby` shape of each.
  - The juveniles have their own proportions: the head a third bigger, the neonate's button rattle, the horned hatchling's
    stub horns.
  - They use the adult's uv, so they share the adult skins.
- Textures: textures/entity/animal/reptile/
  - rattlesnake-{northernpacific, southernpacific, greatbasin, mojave, sidewinder}.png (64 px)
  - fencelizard-{male,female}.png (32 px)
  - hornedlizard-coast.png (64 px), hornedlizard-desert.png (32 px)
- Entities: entities/reptile/{rattlesnake,fencelizard,hornedlizard}-{adult,baby}.json
- Creature items: itemtypes/creature/creature-squamates.json
- Lang: lang/parts/squamates.json (120 keys). en.json is merged by merge_lang.py and not committed by me.
- Sounds: sounds/creature/rattlesnake/rattle{1,2,3}.ogg, credited in realworldassets/CREDITS-SQUAMATE-SOUNDS.md.
  - Source: the US Fish and Wildlife Service rattle recording on Commons, public domain.
  - No open-licensed hiss was found, so the lizards are silent, as vanilla's small creatures are.
- Rig scenario: tools/clientrig/scenarios/fauna-squamates.yaml. It has 13 open 16-block plots on the flat beach south of
  Waldport, from 44.3712:
  - the hare yardstick
  - the five snake skins
  - a snake neonate
  - the fence lizard (male, female, hatchling)
  - both horned lizards
  - a horned hatchling

## Build

### Rattlesnake

- **Rig.** A chain of 15 boxes (neck, b1..b12, t1, t2), rooted at mid-body (b6) so the coil turns about its centre.
  - Widths taper from 0.46 at the neck to 0.86 at mid-body and down to 0.29 at the tail. The body is slightly flattened
    (height 0.8 × width).
  - A two-box rattle.
  - The head is three steps wide (jowls 0.84, crown 0.66, snout 0.5) so it reads as the pit viper's triangle from above.
  - A hinged lower jaw and a tongue hidden in the snout.
  - The sidewinder adds two raised supraocular horns.
  - Every body box carries a narrow raised strip along its back (a bevel, defect checklist 1), so the cross-section reads
    round. The strip is painted as the section's own back.
- **Posing.** Each pose is given as an absolute yaw and pitch per segment. The joint rotations are solved from these
  (child = parent^T × absolute) and decomposed to VS's X·Y·Z euler order. Each pose is settled so the lowest point touches
  the ground.
- **Animations:**
  - idle: a flat coil with the tail spiralling inside and the rattle raised. The front third climbs onto the coil and the
    head rests on it, facing forward. Breathing and two tongue flicks; this is the default animation.
  - sleep: a tighter coil with the head down.
  - walk and run: lateral undulation, a travelling wave with an amplitude that grows from the head to mid-body.
  - rattle: the neck raised in a defensive S over the coil, the rattle buzzing.
  - attack: from the S, the front third straightens forward in about 0.2 s and the jaw drops 38°.
  - hurt.
  - die: a loose S, mid-body rolled belly-up, jaw open.
- **Skins.** Every face texel is mapped to its rest-pose point and unrolled to (x along the body, d around it), so blotches
  run across box seams.
  - Northern Pacific: dark brown rounded blotches with pale rims on olive-grey-brown, with ground between them. In the r1
    game shots the rounded diamonds became crosses on so few texels, so they are now rounded blocks. Lateral blotches, a banded
    tail, a dark band from the eye to the jaw corner with pale borders, a cream belly.
  - Southern Pacific: darker and richer, with the black tail tip.
  - Great Basin: pale buff ground with narrower, widely spaced blotches.
  - Mojave: greenish ground with diamonds, the tail's wide white rings and narrow black rings.
  - Sidewinder: sandy, with small faint blotches.
  - All skins have stepped quarter-level grain and a few dark flecks, with colours snapped to a step of 3, so the colour
    count sits in vanilla's band.
- **AI** (old task AI only, no C#):
  - Strike: a meleeattack with priority 2 that turns to face the target and plays attack. It hits for 2.5 (neonate 0.75)
    of damageType Poison, tier 0, at 0.9 blocks, against the player, wolves, foxes, hyenas, bears and raccoons, with the
    rattle sound.
  - Rattle warning: a second meleeattack at priority 1.6 with damage 0 and damageType Heal, so it does nothing and plays no
    hurt animation.
    - Range 2.6 blocks, attackDurationMs 1900.
    - Targets: the same animals plus sheep, goats, deer, pigs, horses and burros.
    - Its only effect is that the snake turns to face the threat, raises the S and buzzes, looping while the threat
      stays near.
  - When hurt it flees (1.9 priority, at 0.026).
  - It sleeps at night, basks (idle) by day, wanders slowly (0.005) only in 10-45 °C, and looks around.
- **Poison.** Vanilla has no lingering venom effect that JSON can attach. "Poison" damage is plain damage that armour does
  not reduce; that is all it does.
  - Real venom would need code: a timed effect that deals damage over time, plus nausea and slowed walking.
  - What the code side would need, for the coordinator: on a strike from `rattlesnake-*`, add a timed debuff of about
    0.25 HP every 3 s for 60 s (neonate the same; neonates are not less venomous). It would show as a status icon and be
    cured by honey or a poultice.
- **Drops**: game:bushmeat-raw 0.6 (harvestable). The dead body decays to game:carcass-tiny. Hurt and death sounds are the
  rattle.

### Fence lizard

- **Rig.** Body, head, snout, a three-box tail, and four legs (upper, lower, foot plate), splayed.
- **Animations:**
  - idle
  - walk and run: diagonal gait with body and tail sway. Run is walk at 2.4× with fast flee speed.
  - pushup: the display, two bobs in 1.5 s.
  - bask: flattened, legs out.
  - hurt
  - die
- **Skins.**
  - Grey-brown with paired dark-brown (not black) chevrons either side of a plain midline row with pale trailing edges, banded legs, and the yellow-orange backs of the
    hind thighs.
  - The male has the blue belly patches edged black (visible from the side and in the push-up), blue-green dorsal flecks
    and blue throat patches.
  - The female is plainer, with no blue.
  - Hatchlings use the female skin.
- **AI.**
  - Flees players, predators and big animals at 4.5 blocks, fast (0.055).
  - Push-up display as a frequent idle.
  - Basks at night (still) and by day.
  - Wanders at 0.012.
  - No drops.

### Horned lizards

- **Rig.**
  - A flat, round body (1.0 wide) with a fringe of lateral scales: a double row on the coast species.
  - A short, broad head with the crown of horns: two occipital horns, two temporal horns on each side, splayed.
  - A two-box tail and four splayed legs.
  - The fringe faces cut every other texel to alpha 0, so they read as spikes, not a plank.
- **Animations**: idle, walk/run, bask (pressed flat), hurt, die.
- **Skins.**
  - Coast: grey-brown with dark neck patches and paired dark dorsal blotches with pale rear rims, pale tubercle dots and a
    spotted belly.
  - Desert: pale sandy buff with fainter blotches.
  - Horns graded pale toward the tip.
- **AI.** Flees late (2 blocks) and slowly (0.03): real horned lizards freeze and rely on camouflage. Basks; wanders at 0.007;
  no drops.

### Spawn conditions in the entity files

These are placeholders until the coordinator's Wildlife rows replace the climate and heights.

- **Worldgen:** surface only, single animals, 5-30 °C, rain up to 0.8, forest up to 0.6.
- **Runtime:**
  - group neutral, chance 0.0004, at most 2 per chunk, at least 18 blocks from the player
  - daytime only: lightLevelType TimeOfDaySunLight, minLightLevel 11
  - `climateValueMode: NowValues`, so the temperature test uses today's weather, not the annual mean. The animals come out
    in warm weather (snakes from 14 °C, fence lizard from 13, horned lizards from 16, up to 42) and stay out of cold
    months and nights.

## Texel density (why stylecheck flags dens)

stylecheck's entity kind compares texels per model unit with vanilla's mammals (about 1, that is 16 texels per block in the
world). Ours are 6 (snakes) and 8 (lizards) per unit, every other stat sits in vanilla's band ("OFF 1": dens only), and vd
is 20.5-24.3 for that reason alone.

| Texture | std | ncol | flat | vd |
|---|---|---|---|---|
| rattlesnake-northernpacific | 35 | 0.05 | 0.26 | 21.7 |
| rattlesnake-southernpacific | 37 | 0.07 | 0.32 | 22.5 |
| rattlesnake-greatbasin | 32 | 0.07 | 0.25 | 24.3 |
| rattlesnake-mojave | 36 | 0.07 | 0.27 | 22.5 |
| rattlesnake-sidewinder | 30 | 0.07 | 0.29 | 22.8 |
| fencelizard-male | 28 | 0.15 | 0.22 | 20.5 |
| fencelizard-female | 34 | 0.12 | 0.25 | 21.6 |
| hornedlizard-coast | 38 | 0.13 | 0.26 | 22.7 |
| hornedlizard-desert | 30 | 0.13 | 0.24 | 23.8 |

At vanilla's mammal density, a 5 cm snake body is less than one texel wide and a 9 cm horned lizard is about one texel
long. Vanilla breaks the mammal density for its own small creatures in the same way: the butterfly is 2 texels per unit at
size 0.4, which is 80 texels per block in the world.

Ours in the world:

| Animal | Texels per block |
|---|---|
| Snakes | about 100 |
| Fence lizard | about 138 |
| Coast horned lizard | about 145 |
| Desert horned lizard | about 173 |
| Turtles (for comparison; same idea, booked differently) | about 76 |

The turtles read "dens 1.00 ok" because they are modelled large, with a 2× texture and a small client size. The same could
be done here without changing a pixel in game:

- model at 3× (snake) or 4× (lizards)
- halve the declared texture size
- divide the client size by 3 or 4

stylecheck would then read dens 1.0 and vd about 10. I did not do it, because it changes only the number, not the look; it
is an open question for the coordinator.

## Sheets (offline)

The sheets are in reference/photos/graphics/squamates/r1/offline/:

- `_contact.png`
- `rattlesnake-{northernpacific, southernpacific, greatbasin, mojave, sidewinder}.png`
- `fencelizard-{male,female}.png`
- `hornedlizard-{coast,desert}.png`

Each sheet has these panels:

1. ours at idle (top and three-quarter), at the same pixels per block as the yardstick
2. the yardstick (hare, hare kit or grub) at that scale
3. a reference photo
4. ours close (fitted)
5. ours walking (side)
6. a second photo

Animation strips, one frame per animation:

- `anims-rattlesnake.png`: idle, rattle, attack, walk ×2, sleep, die
- `anims-fencelizard.png`: idle, walk, pushup, bask, die
- `anims-hornedlizard-coast.png`: idle, walk, bask, die

The photos and sources.txt are in reference/photos/graphics/squamates/photos/: 16 photos, CC0/PD/CC BY/BY-SA, untracked.

## In game

### Run 1 (reference): 20261215-001224-3322

- Output: reference/photos/graphics/squamates/r1/game/; crops in grade/ (17 crops).
- shotcheck: 6 pass, 11 fail.
  - Pass: all five adult snakes, from the side and three-quarter views.
  - Fail:
    - The NP side shot: the snake was caught mid-wander and left the frame on the left.
    - The neonate: too small, 2.6 %.
    - The hare: it bolted before its AI came off.
    - The fence lizards: they fled the camera, which was inside their 4.5-block flee range, and left the narrow frame.
    - The horned lizards: not in frame at all.
  - The plots from the 7th on (south of 44.368) stood on the bluff, 6 to 37 blocks up and in shade. The 24-block plots
    ran 264 blocks south, off the flat beach.
- No asset errors in the client log.
  - Only vanilla's "missing attachment point Center ... FloatUpWhenStuck" warning, which the opossum and other mammals give
    too. Adding a Center attachment point is a cheap follow-up.
- What the crops showed:
  - The coil, blotches, rattle and triangular head all read at a close, steep camera.
  - The coil read as a ring of boxes.
  - The blotches read as crosses.
  - The head was a plain block with a dark 1×2 eye-and-stripe.

### Fixes after run 1 (defect checklist pass, commit 8d3ac3dc)

1. The bevel strips on the snake's back (checklist 1).
2. The blotches as rounded blocks with ground between them (checklist 7).
3. Juvenile shapes (checklist 8).
4. Dark-brown, not black, fence lizard marks (checklist 7).
5. A new scenario:
   - 16-block plots from 44.3712, the flat stretch other fauna runs use.
   - Fence lizards shot from 4.6 blocks out (5 from the eye, past their flee range) with fov 3.5.
   - The snakes closer.
   - A horned hatchling plot.

Items 2-6 of the checklist do not apply or were checked and left:

- Heads: tapered in steps, 1-texel eyes.
- Pale fields: only the belly and the blotch rims.
- Fur: n/a.
- Legs: about a quarter of the body width, as in photos.
- Tails: at real length.

### Run 2 (check): 20261215-021223-19885

Out dir reference/photos/graphics/squamates/r1/game2/; crops in game2/grade/ (`gradesheet.py --prev .../r1/game`).
shotcheck: **6 pass, 12 fail** of 18.

- Passed: Northern Pacific (side, three-quarter), Southern Pacific, Great Basin, sidewinder (side, three-quarter). The stacked
  coil shows, but every snake sits low and right of the frame centre.
- Failed: the hare yardstick (the first subject after the warm-up, gone again), the Mojave and the neonate (lens too narrow for
  the offset), and **every lizard**: bare sand in all nine lizard frames.
- Cause, from chat.txt and the shapes: each lizard spawned and lost its AI ("Ok, behavior removed"). But the lizard models
  were built from x 0 (head tip) and never centred, so each body drew about 0.4 block in front of its entity origin. At
  fov 3.5-4.5 the frame is about 0.5 block wide, so the camera, aimed at the origin, saw only sand. The snakes are centred
  (`_settle`), so only their smaller pointing offset shows. The run's yaml was the r1 one, with the eye at 2.1; it has been
  2.29 since f6800731.
- Fixes for round 2:
  - The lizard shapes are written with their middle on x 8 (`shift_x`, `make_squamates_lib.to_shape`). This also puts the
    hitbox over the animal in play.
  - Every lens is widened, so the frame is at least 0.8 block wide at the subject: snakes fov 14 at 2.2, fence lizards
    6.5 at 4.6 (still beyond the 4.5 flee range), horned lizards 11 at 2.5, hatchlings 9-16.
  - The hare goes to the end of the scenario.

In-game grades (run 19885 showed the round 1 defect-pass snake, before both round 2 coils; lizards unseen). Read from the
game2 grade crops next to run 1's, in sun on flat sand this time:

| Line | Snakes in run 19885 | What the crops show |
|---|---|---|
| Silhouette | 3.0 | a flat ring of boxes with the head in the middle: the reason for the stacked coil and then round 2b |
| Palette fit | 4.0 | earthy, sits well on sand, the Great Basin pale and the sidewinder sandy as meant |
| Value/contrast | 3.5 | the rounded blotches no longer read as crosses, but they jumble on the boxes' bevels |
| Pixel style | 3.0 | finer than vanilla's hare beside it |
| Detail/identity | 3.0 | rattle and head not readable at this distance |
| Model craft | 3.0 | box corners and gaps at the turns (the coordinator's items 1-2) |
| In context | 3.5 | grounded shadow, right size next to the hare from run 1 |

## Round 2b (the coordinator's coil and lizard list, 2026-12-15)

Rattlesnake:
1. **Thinner body, longer chain.** There are 23 body boxes (was 15), each 0.96 long, overlapping its neighbours by 0.29
   (30 %). Widths are 0.24 (neck) to 0.38, tapering to the rattle. The coil is about 3.0 wide, so the body is 1/8 of it
   (was 1/4).
2. **One tube.** Each box takes its yaw and pitch from the tangent of a drawn path (`_coil_path`). The tail tip sits near
   the middle and curls out onto a ground ring (about one turn, r 1.1). The front third climbs inward onto the ring and the
   tail's turn and lies on them (the stacked loop). The neck rises toward the middle, and the head turns back out (70°),
   held level above the top loop. Alternate boxes differ by 0.012 in width and bottom, so the overlaps have no coplanar
   faces.
3. **Pattern.** The bevel strips are gone. Each body box has one dark blotch centred on it: its top plus the top flank row.
   A one-texel pale edge runs round each blotch, and the edges meet as thin pale crossbands. Lateral spots sit low on the
   flank, between the blotches. The tail rings start at the tail boxes. Density is 5 per unit (80/block), not 4. At 4
   texels a blotch, its pale edge and the ground do not fit on a 0.67-unit box.
4. **Head.** The rear head is 0.56 wide (2.3× the neck), the crown and snout narrower. It is painted at 2× (dk), so it
   carries:
   - a pale lip line;
   - the dark postocular stripe from the eye to the jaw corner, with a pale line above it;
   - a 1×1 dark eye with a gold-brown iris rim, inside the stripe.
5. **Rattle.** Four keratin segments, each a little smaller, painted at 3×. They are pale grey-brown, each with a dark rear
   line, raised on the tail tip next to the neck. The neonate's is a single button.

Fence lizard (item 6):
- 1×1 eye with a rim (the head painted at 2.5×);
- tail in four steps to a 1-texel point;
- legs splayed: the upper leg out to the elbow or knee, a short lower leg, and the foot turned out (front 28°, rear 48°);
- a fuller mid-body box;
- the body held lower.

Horned lizards (item 7):
- **Body.** A stepped pancake made of three boxes: the widest and lowest, a middle one, and the narrowest and highest as the
  dome. It is painted at 1.4×.
- **Pattern.**
  - two pairs of dark blotches either side of the spine, each with a pale rear edge;
  - dark neck patches;
  - a pale spine stripe;
  - pale spines only on the flanks: no random dots on the back, which were what read as letters.
- **Crown.** The occipital horns tilt 30° up and back from the head's rear edge, and the temporal horns fan either side
  of them, so the crown reads as a crest.

Sheets: reference/photos/graphics/squamates/r2/offline/ (`_contact.png`, one sheet per animal with ours | the vanilla
yardstick at the same px/block, and the anims-*.png strips).

### Run 3 (round 2b): 20261215-034102-16397

Out dir reference/photos/graphics/squamates/r2/game/; crops in game/grade/ (`gradesheet.py --prev .../r1/game2`).
shotcheck: **3 pass, 15 fail** of 18.

- **Framing.** Every subject is now centred: the lizards' x shift worked. But most frames are under shotcheck's 3 %,
  because round 2's 0.8-block frames were too wide.
- **Failures with a different cause:**
  - The fence lizard male's side frame is empty (a shy animal frozen too late).
  - The Mojave crawled out of frame (also frozen too late).
- **Coordinator's in-game grades** (crops cut by differencing against the plates):

  | Subject | Grade | Read |
  |---|---|---|
  | Rattlesnake coils (N. Pacific, Great Basin, sidewinder) | about 3.25 (were about 3) | a coherent ring with the head resting on top; head shape and eye rims read |
  | Fence lizard male, three-quarter | about 3.5, the best | blue patch, head and tail taper read; legs still straight |
  | Horned lizards | about 3.25 | flat body, horns and fringe read; the back pattern is a white crosshair |
  | Hatchlings | fine | at their size |

  The snakes still show the hole, the banding and the long rattle (all addressed in 2c).

## Round 2c (the coordinator's notes on the r2 sheet and on run 16397)

1. **Coil about 1/7, the middle filled.** The tail's last turn is tucked inside the ground ring (r 0.46-0.64 against the
   ring's 1.1). The top loop lies over both. The neck runs on over the top loop (the third layer) before it rises, so the
   hole is now a small gap. Fully filling a 1/7 mound would take the whole length for the ground layer (L/w about 42):
   the area of a disc 7 widths across is about 38 w².
2. **Density.** 5 per unit, heads at 2×: kept, as accepted.
3. **Blotches dorsal.**
   - Each is a dark saddle on the top face only, with ground before and behind it, so from above it is a chain of separate
     blotches.
   - Its pale edge is the top row of the flank, just under it.
   - The flanks are otherwise ground, with a separate smaller lateral spot low on each side between the blotches.
   - The belly sides are plain.
   - The top face is 2 texels (0.38 × 5), so from above the saddle cannot be narrower than the back. From the side and the
     three-quarter view it reads as dorsal.
4. **Rattle.** Three segments, tapering (height 0.24, 0.20, 0.16), tilted about 50° up from the coil (t2 +12, the base
   +30). They are one pale keratin colour, and the stripes are the dark joint lines.
5. **Fence lizard limbs.** The idle pose bends them: the upper arm out and back with the forearm turned forward, the
   thigh out and forward with the shin turned back. Each foot is painted at 4×, and every other texel column of its outer
   part is cut out, so the toes splay (the horned lizards' feet too).
6. **Horned lizard back** (run 3). The pattern is now three pairs of wavy dark blotches either side of the spine, each
   edged pale behind only, so no pale bar crosses the back. The vertebral line is one step lighter than ground. The body
   is painted at 2×, so each blotch and its edge get whole texels.
7. **Coil rim seams** (run 3). The boxes' end faces, seen as slivers on the outside of each turn, are painted a step
   lighter than the flank, so the side light no longer turns them into hard dark seams. Caps (checklist 10) are not used
   on the snake: at 5 per unit a cap inset 1/6 on a 0.38 body is under one texel per ledge.
8. **Scenario** (run 3), following the brief's tested pattern (4ae77a47, new-lagomorphs):
   - the time is reset before every pose;
   - each animal is spawned and frozen with the camera 25 up, then the camera returns to the same spot;
   - a warm-up spawns every code once;
   - the eye is 2.23;
   - the lenses are narrowed so each frame is about 2.5-3× its animal's length: snakes fov 8 at 2.2, sidewinder 6, the
     neonate 4 at 1.6, fence lizards 5.5 at 3.0, horned lizards 5-5.5 at 2.5, and their hatchlings 4 and 3.

Round 2c is in the tree since run 16397 landed. Sheet: reference/photos/graphics/squamates/r3/offline/.

## Run 4 (round 2c): 20261215-051301-24683, and round 3

Out dir reference/photos/graphics/squamates/r3/game/. The run's exit=1 was a naturally spawned cougar's canter exception
(fixed in 4e2c71cc); the squamate shapes threw nothing.

Coordinator's grades:

| Subject | Grade | What reads |
|---|---|---|
| Northern Pacific coil | about 3.5 | a real mound, head raised on the top tier, rattle upright in the middle |
| Fence lizard male | about 3.5 | blue belly and toes |
| Horned lizards | about 3.6 | the paired blotches |
| Hatchlings | about 3.4 | side crops only |

The narrower lenses helped.

Round 3 (the coordinator's list after run 4):
1. **Snake segments.**
   - The end faces keep the colour of the side they continue; lightened in 2c, they read as pale caps across the coil.
   - Overlap is 35 % (SEG_L 1.0, OV 0.35), with 24 body boxes so the length stays.
   - Blotches: a 2-texel dark brown blotch on the top, with a 1-texel outline round it, a step paler than ground: fore and
     aft on the top, and along its sides as the top flank row. Olive-tan ground lies between blotches (Northern and
     Southern Pacific grounds made more olive). The body boxes are painted at 1.6× (8 per unit), so blotch, outline and
     ground fit each 0.65-unit box.
2. **Girth.** The neck is 70 % of the body (0.27 against 0.38). The last third tapers to 60 % at the rattle.
3. **Fence lizard.**
   - Five pairs of dark wavy chevrons from shoulders to hips, each bending back toward the flank with a pale trailing edge,
     either side of a plain midline. The body is painted at 2×.
   - The ground is a warmer grey-brown.
   - The blue is on the belly sides only (no flecks on the back).
   - The snout is one voxel narrower and lower.
4. **Horned lizards.**
   - The body is about 28 % flatter and 6 % wider; the head and horns are lowered with it.
   - The painted fringe plank is replaced by a row of 5 (desert) or 6 (coast) tiny pale scale boxes per side at the belly
     edge, each turned 45° so it points out.
   - The vertebral line is broken into dashes, and the blotches' pale rear edges are shorter and softer, so no white cross
     shows from above.
5. **Ledges.** The up faces of the horned lizard's lower, wider steps outside the dome are painted at 0.74 of the side
   value (LEDGE_K).

The scenario is unchanged from run 4. The sheet is in reference/photos/graphics/squamates/r4/offline/.

## Round 4: one grid per animal (checklist 11), generators in e06f8c51

Run 35455 (round 3 assets) was still queued when this was written, so round 4 sits in the generators only. It goes into the tree
after 35455 has built and been graded.

1. **One density per shape, vanilla's 2x PNG convention.** No box is painted at another scale. The table gives PNG pixels per
   shape unit and texels per block (16 × density ÷ size).

   | Shape | Density | Texels per block |
   |---|---|---|
   | rattlesnake | 8 | 119-139 (sizes 0.92-1.08) |
   | rattlesnake-horned (sidewinder) | 6 | 155 (size 0.62) |
   | fencelizard | 7 | 120 |
   | hornedlizard-coast | 7 | 127 |
   | hornedlizard-desert | 7 | 151 |
   | rattlesnake-baby and rattlesnake-horned-baby | 4 | 221; 320 for the sidewinder neonate at 0.2 |
   | fencelizard-baby | 7 | 301 |
   | hornedlizard babies | 4 | 255 and 303 |

   - The sidewinder has its own shape (rattlesnake-horned) at 6, so it needs no exception.
   - Juveniles are packed and painted on their own skins: the textures with the "-baby" suffix.
   - **densitycheck caveat.** densitycheck skips faces under 2 uv on either side. At 2x, most of the snake's and fence lizard's
     faces are that thin, so it reports no median for those shapes. Measured with a 1-uv threshold, the only faces outside
     0.6-1.25x are 1-2 px faces rounded up (about 1.26-1.31x).
   - It also pairs every shape of an entity with every size in sizeByType, so some of its pairings are false:
     - rattlesnake with the sidewinder's 0.62;
     - adult shapes with the young sizes.
2. **Patterns designed for the grid.**
   - **Fence lizard: chevrons as one-texel diagonal stairs.** On each mark the back's outer texel row is dark, and the flank's
     top row is dark one texel further back. Each dark texel has a pale texel behind it, then a ground texel. That is three
     pairs (shoulder, mid-body, tail base), with the middle row of the back plain. A 2-texel period offset by one per row is a
     checkerboard, so the period is 3.
   - **Horned lizards.** On the dome's top (10 × 5 texels) each blotch is one dark texel either side of the spine with one pale
     texel behind it. There are three pairs on the adult and two on the 6 × 3 hatchling. The neck patches sit on the outer
     texels, and the spine is a step lighter every third texel.
   - **Snake.** Where a segment is at least 4.6 texels long, the blotch is a 2-texel core with a 1-texel outline. Below that
     (the sidewinder and the neonates), the blotch is one dark texel with the outline only on the flank under it. The tail
     rings, the rattle joints, the head's rows (crown colour, eye row, lip) and the postocular stair are all on whole texels.
3. **Ledges at LEDGE_K.** These are up-face texels beside a taller box of the same part, in a strip at most about a texel
   wide: the horned lizard's two ring steps, and the snout steps on the snake and the fence lizard. Each is painted in the
   colour of the side just under it × 0.74.
4. **Fence mid-body cap dropped.** At 7 per unit it stood under half a texel proud and only added ledges, so the body is now
   one box, 7 × 3 × 2 texels.
5. **Feet.** At 7 per unit a foot is 2 texels long, too short to cut toes, so only a foot face 3 or more texels long is cut.

The offline sheet is in reference/photos/graphics/squamates/r5/offline-pre/, rendered from scratch art (the
make_squamates.py --art-to option).

### Run 5 (round 3 assets): 20261215-064021-35455

shotcheck: 12 pass, 6 fail. Four frames were empty: the N. Pacific side, the coast horned lizard (3/4 front and side) and the
desert horned lizard's 3/4 front. These are the post-teleport render dropout, not the assets. The sidewinder's 3/4 front
touched the frame edge, and the horned hatchling filled exactly 3.0 % of the frame.

| Subject | Coordinator's grade | Read |
|---|---|---|
| N. Pacific rattlesnake | about 3.3, a regression | One flat open ring; the blotches read as even crossbands (a kingsnake) |
| Fence lizard | about 3.5 | The chevrons read as a checkerboard |
| Desert horned lizard | about 3.6 | Flatter and wider; the fringe points read |
| Coast horned lizard | not graded | Empty frames |

### Round 4 additions after run 5

1. **The coil is a mound again.** The path is built as legs of (turns, end radius, tier), tail first:
   - a ground spiral from the tail tip (r 0.3) out to the outer ring, 1.5 turns;
   - a climb onto the ring's inner half, then a whole second tier lying on it;
   - a climb to the third level, where the neck lies and the head rests on top, turned back out.

   t1 and t2 are pitched +12 and +26, and rattle1 is at rz 34, so the rattle stands up from the middle, clear of the tier.
2. **Saddle blotches.** The adult core is 4 texels long on the backbone, 2 beside it and none at the top's outer edge. A 1-texel
   outline (mix 0.4, down from 0.6, which read as a checker) runs round it on the top only. The flanks stay ground under the
   blotch, so ground shows between the blotches from the side. The sidewinder and the neonates get one dark texel on the top's
   middle rows.
3. **Sidewinder density 5.8.** At 6, densitycheck measured 161 per block because thin faces round up; 5.8 gives about 150.
4. **Scenario.**
   - A 3 s wait after each camera drop before the shot, against the dropout.
   - The sidewinder lens is widened from fov 6 to 7.5, since the mound is taller.
   - The horned hatchling's lens is narrowed from fov 3 to 2.6.

**Checks on the tree.**

| Check | Result |
|---|---|
| densitycheck reptile | 0 findings |
| shapecheck | clean |
| stylecheck entity | every skin in vanilla's bands except "dens" (texels per shape unit) |
| validate | no reptile findings; its 30 problems are another agent's lynxrufus lang keys |
| assetcheck | 0 orphans |

The stylecheck "dens" value is the expected result for small animals at 1:1 scale. The per-block cap in densitycheck is the
binding rule, and every shape meets it.

The offline sheet is in reference/photos/graphics/squamates/r5/offline/.

### Run 6 (round 4): 20261215-075906-29808

shotcheck: 15/18 shots passed, with 0 exceptions. The Great Basin side and the sidewinder's 3/4 front were empty. The fence
hatchling's side filled exactly 3.0 % of the frame.

| Form | Run 5 | Run 6 (coordinator's grade) |
|---|---|---|
| N. Pacific rattlesnake | 3.3 | **3.8** |
| Fence lizard | 3.5 | 3.5 |
| Desert horned lizard | 3.6 | 3.6 |
| Hatchlings | — | about 3.4 |

- **What worked:** the coil mound is the gain: stacked turns, the head on top and the rattle up.
- **What did not:**
  - The snake's blotch outlines and the ground noise make a mosaic at distance.
  - The fence lizard's head is a long flat box, and its eye is a black hole.
  - Both lizards' backs still read as checkers.

## Round 5 (the coordinator's list after run 29808; methodology review 5 read first)

1. **Rattlesnake.**
   - The pale outline is now on the blotch's rear (tail-side) edge only.
   - The ground noise is about halved: grain 0.06 to 0.035, fleck 0.05 to 0.025. A grain of 0.03 put the Southern Pacific's
     "flat" at the band edge (0.48).
   - The cores are a step darker (×0.9).
   - Neonate eyes are one dark-mid texel (0.55 of the ground) with no rim (review 5, young eyes).
2. **Fence lizard.**
   - **Head wedge, measured.** From fencelizard-male-dorsal.jpg (photo px):

     | Measure | Photo | Ratio |
     |---|---|---|
     | Head length | 220 | — |
     | Snout to shoulder | 360 | head 0.6 of it |
     | Head depth at the rear | 130 | 0.59 of the head's length |

     The model's head was 0.57 long, about twice that. It is now:
     - a head box 0.27 long, 0.21 deep and ±0.125 wide;
     - a snout 0.16 long, one voxel lower than the head's top and half a voxel in each side.

     The overlay (flat side silhouette over the photo, fitted on the snout tip and hip) is in
     reference/photos/graphics/squamates/r6/overlay-fencelizard.png. The head's length and taper now match the photo.
   - **Eye.** One dark-mid texel (0.55 of the head's colour), with a darker brow texel above it on the head's top. No black,
     no 2x2.
   - **Density.** 7 to 8.5 per unit (146 per block), so the back is 8 rows × 4 texels.
   - **Chevrons.** Each is a V across the spine:
     - the arms are dark on the outer rows;
     - the apex is one row behind, on the two middle rows;
     - a pale texel sits behind each dark, then a ground row;
     - the stair runs on down the flank's top row.

     There are three on the body and five fading bands down the tail.
   - **Blue.** The male's blue belly patch just shows on the lower flank's bottom row (blue mixed 30 % toward ground).
   - **Volume.** The back is +6 % and the flank fades to −12 % toward the belly (review 5).
3. **Horned lizards.**
   - **Dome pattern.** The midline is continuous pale. Either side of it is a wavy blotch: dark two texels wide on one row and
     the inner texel on the next, with a pale rear edge behind it, then ground. That gives three pairs from neck to hips on the
     adult and two on the hatchling.
   - **Flank and fringe.** The widest step's sides are the fringe colour, a lighter edge row along the flank. Tubercles are
     halved to 5 %.
   - **Horns.** Paler than the body (0.96-1.06 of the horn colour).
   - **Eyes.** One dark-mid eye texel on every form, since all of them are under half a block.
4. **Rig.**
   - The 3 s wait is withdrawn: 0.6 s after the drop, as before.
   - The freeze follows FAUNA brief b27ff506 and run 24794. In 40 ms cmdseq steps: stoptask on wander, fleeentity,
     meleeattack and getoutofwater (our tasks have no ids), then `rmbh taskai`, then stopanim on walk and run.
   - `/entity locateg` marks after the freeze and again before each shot, so a failed frame shows where the animal went.
   - The fence hatchling lens is narrowed from fov 4 to 3.3 (3.0 % to an expected 4.4 %).
5. **Checks.**

   | Check | Result |
   |---|---|
   | densitycheck reptile | 0 findings |
   | shapecheck | clean |
   | scenariocheck | 31 spawns, estimate 16 min |
   | stylecheck | every skin is off on "dens" only |
   | validate | clean |
   | assetcheck | 0 orphans |

The offline sheet is in reference/photos/graphics/squamates/r6/offline-pre/.

### Run 7 (round 5): 20261215-091906-58111

Coordinator's grades: rattlesnakes 3.85 (up from 3.8), fence lizard 3.6 (from 3.5), horned lizards 3.6 (flat), hatchlings
about 3.4.
- **What worked:**
  - The saddle chain reads as an ordered row of blotches. The Great Basin side view is the best snake frame yet.
  - The fence lizard's V chevrons and its blue flank flash both read.
- **Empty frames:** 6 of 18. These are every horned lizard frame except the coast 3/4, the fence female's side and the
  N. Pacific side. The shy lizards bolted before the freeze held.

## Round 6 (the coordinator's list after run 58111)

1. **Rattlesnake head.** Measured on the top view of the head in rattlesnake-southernpacific.jpg (photo px):

   | Measure | Photo px |
   |---|---|
   | Jaw width | 120 |
   | Neck just behind it | 72 |
   | Head length | 150 |
   | Mid-body width | 115 |

   That gives jaw / neck 1.7, head length / jaw 1.25, and a jaw about the body's width. The round 5 head was 1.12 long (a
   three-box stack, about 2.4 × its width). It is now:
   - one head box, 0.46 wide (1.7 × the 0.27 neck) and 0.46 long;
   - a snout step 1 texel long, inset 1 texel each side and under a texel lower;
   - 0.58 long in all.

   The triangle is painted:
   - the eye sits on the top row, one texel behind the snout;
   - behind it, the dark postocular stripe steps down to the jaw corner, with a pale texel over its lower step;
   - the pale lip line runs along the bottom row in front of the stripe;
   - the top's front outer texels are in the side colour at LEDGE_K, so the lit top narrows toward the snout.

   On a 1-row side (the sidewinder and the neonates), the stripe is only at the jaw corner. The sidewinder's horns now sit over
   the eyes. Its density is lowered from 5.8 to 5.4, because the new head faces round up to a measured 168 per block; it now
   passes.
2. **Horned lizard horns.** Measured on hornedlizard-coast-top.jpg (photo px): head 150, occipital pair 75 pointing straight
   back, temporals 85 back and out. Horn / head is therefore:
   - coast: occipital 0.5 and temporal 0.57;
   - desert: stubs at 0.3 and 0.35;
   - round 5 was 0.65.

   The horns now point back, lifted 6-10° (they were pitched 28-30° up). They are horn-tan, not white: the base is the head
   colour, fading to a tan tip.
3. **Fence lizard feet.**
   - 30 % narrower: 0.126 front and 0.14 rear wide, from 0.18 and 0.2.
   - A little thicker (0.045), so they read as feet, not plates.
   - The toes are paint: the palm by the leg, a darker claw row at the toe end, and darker gaps across a wider foot. No more
     cut-outs.
4. **Rig.** The far freeze (spawned and frozen with the camera 25 up) now also puts the frozen animal back on its mark from the
   camera, qa-smallrodents' trick: `/tp e[type=...,range=40,alive=true] ~-dx ~-23.7 ~-dz`. It runs once in the freeze cmdseq and
   once more 400 ms later. The camera stays fixed for the plate. scenariocheck estimates 19 min.
5. **Checks.**

   | Check | Result |
   |---|---|
   | densitycheck reptile | 0 findings |
   | shapecheck | clean |
   | scenariocheck | 31 spawns, 19 min |
   | stylecheck | only "dens" off on every skin |
   | validate | clean |
   | assetcheck | 0 orphans |

The offline sheet is in reference/photos/graphics/squamates/r7/offline-pre/.

## Self-scores (WORKFLOW.md rubric)

These are scored against vanilla's hare, kit and grub in the same crops, minus the known optimism. They are offline only
(round 2b is not yet seen in game).

| Line | Snakes | Fence lizard | Horned lizards | Evidence |
|---|---|---|---|---|
| Silhouette | 3.5 | 3.5 | 3.5 | ring plus stacked loop and raised head read as a coil, but the centre stays open; lizards splayed, horned flat |
| Palette fit | 4.0 | 4.0 | 4.0 | stylecheck in band but dens |
| Value/contrast | 3.5 | 3.5 | 3.5 | blotch chain reads as dark saddles with pale crossbands, a little banded |
| Pixel style | 3.0 | 3.0 | 3.0 | still above vanilla's density (5 and 6 per unit, heads 2×) |
| Detail/identity | 4.0 | 3.5 | 3.5 | stripe, eye and rattle on the snake; eye, blue belly; crest and paired blotches |
| Model craft | 3.5 | 3.5 | 3.0 | one overlapping tube; horned lizard's fringe still reads as planks at the side |
| Animation | 3.5 | 3.5 | 3.0 | strips re-rendered for the new chain; not yet checked in game |
| In context | 3.5 | n/a | n/a | lizards never seen in game yet |

Not at 4.5 on any line yet.

## For the coordinator: proposed Wildlife.Own rows

Same columns as `Own`: (prefix, minM, maxM, minT, maxT, minRain, maxRain, maxForest, maxShrubs).

- Temperatures are annual means in °C, as the worldgen spawner reads them.
- Rain is vanilla's 0-1.
- Heights are real metres.

```csharp
("rattlesnake-northernpacific-",   0, 2500,  6, 18, 0.08f, 0.70f, 0.55f, 1f),
("rattlesnake-southernpacific-",   0, 2700, 13, 22, 0.05f, 0.50f, 0.45f, 1f),
("rattlesnake-greatbasin-",      600, 3000,  3, 14, 0.00f, 0.40f, 0.35f, 1f),
("rattlesnake-mojave-",          300, 2500, 14, 24, 0.00f, 0.20f, 0.15f, 1f),
("rattlesnake-sidewinder-",      -80, 1830, 16, 26, 0.00f, 0.15f, 0.10f, 1f),
("fencelizard-",                   0, 3000,  5, 19, 0.05f, 0.80f, 0.60f, 1f),
("hornedlizard-coast-",           10, 2400, 12, 20, 0.05f, 0.50f, 0.35f, 0.8f),
("hornedlizard-desert-",         -60, 2000,  8, 26, 0.00f, 0.25f, 0.10f, 0.8f),
```

### Runtime temperatures must stay separate

`OwnAnimals` writes the same minT/maxT into Worldgen and Runtime. Our runtime conditions use `climateValueMode: NowValues`
(today's temperature), so an annual-mean row would let snakes spawn on a 7 °C March day.

Please leave the runtime temperatures from the entity files alone for the `rattlesnake-`, `fencelizard-` and
`hornedlizard-` prefixes, or add a second pair of columns:

| Prefix | Runtime activity, today's °C |
|---|---|
| rattlesnake | 14-42 (real: surface-active from about 15 °C, preferred body temperature 28-32 °C) |
| fencelizard | 13-42 (field body temperature about 35 °C) |
| hornedlizard | 16-42 |

The light condition (TimeOfDaySunLight ≥ 11) gives the daytime basking and must also be kept.

## Range boxes (S, N, W, E), for ModFauna-style box support

The Own table has no boxes; Row in ModFauna has them. Please add box support for these prefixes, or the climate rows alone
will put Northern Pacific skins in SoCal and so on. The subspecies of the one entity split cleanly by box.

| Prefix | Boxes [S, N, W, E] |
|---|---|
| rattlesnake-northernpacific- | WA east of the Cascades [45.6, 48.9, -121.5, -117.5]; Columbia Gorge [45.6, 45.8, -122.0, -121.0]; OR west and SW (Willamette foothills, Umpqua, Rogue, Klamath) [42.0, 45.2, -123.5, -121.8]; OR northeast [44.0, 46.0, -121.7, -116.9]; N and central CA [35.3, 42.0, -124.1, -120.0]; Sierra foothills [35.5, 41.5, -121.5, -118.8] |
| rattlesnake-southernpacific- | [32.53, 35.4, -120.7, -116.0]; Antelope Valley edge [34.5, 35.2, -119.5, -117.0]; SW Imperial County [32.6, 33.0, -116.2, -115.5] |
| rattlesnake-greatbasin- | SE Oregon [42.0, 44.6, -120.3, -117.0]; NE California [40.2, 42.0, -121.5, -120.0]; Mono basin [37.6, 38.3, -119.4, -118.8]. Not in Washington. |
| rattlesnake-mojave- | [34.0, 37.0, -118.7, -114.5] |
| rattlesnake-sidewinder- | Mojave [34.0, 36.8, -118.5, -114.6]; Colorado Desert [32.6, 34.2, -116.5, -114.4] |
| fencelizard- | WA east and Columbia [45.6, 48.3, -122.0, -117.0]; Puget Sound shores and islands [47.0, 48.6, -123.0, -122.2]; Oregon [42.0, 46.2, -124.2, -117.0]; California west of the deserts [32.53, 42.0, -124.4, -117.2]; NE California Great Basin edge [36.0, 42.0, -120.5, -117.0]. Excludes the low Mojave and Colorado deserts (their climate rows keep it out). |
| hornedlizard-coast- | S California [32.53, 35.2, -120.8, -116.3]; central coast and Bay Area [35.2, 38.2, -122.7, -120.0]; Sierra foothills and Central Valley edge [36.0, 40.8, -122.3, -119.5] |
| hornedlizard-desert- | Mojave and Great Basin California [34.0, 38.5, -118.6, -114.6]; SE Oregon [42.0, 43.9, -120.5, -117.0]; NE California [40.8, 42.0, -121.0, -120.0] (unverified). Not in Washington, where the short-horned lizard *P. douglasii* lives instead. |

## Channel Islands

- **Fence lizards.**
  - The northern Channel Islands (San Miguel, Santa Rosa, Santa Cruz) have the island fence lizard. It was formerly
    *S. occidentalis becki* and has been split as *S. becki* (2023/2025), but looks the same in game terms. Allow
    `fencelizard-` there via the ModFauna.ChannelIslands boxes; the Islands flag would be true for those three islands only.
  - Not on Anacapa, Santa Barbara, San Nicolas, Santa Catalina or San Clemente as this species.
- **Southern Pacific rattlesnake.** On Santa Catalina Island (museum records) and on no other island with certainty
  (Santa Cruz is uncertain). Allow `rattlesnake-southernpacific-` on Catalina only.
- **The rest.** No horned lizard and no other rattlesnake is on the islands.

## Zoo zones (config/zoo.json codes)

| Animal | Zone | Habitat |
|---|---|---|
| Northern Pacific rattlesnake | california | oakwood, also chaparral |
| Southern Pacific rattlesnake | california | chaparral |
| Great Basin rattlesnake | greatbasin | steppe |
| Mojave rattlesnake | deserts | desert |
| Sidewinder | deserts | desert |
| Western fence lizard | california | oakwood |
| Coast horned lizard | california | chaparral |
| Desert horned lizard | deserts | desert |

These want a low pen with a rock to bask on: they are 10-20 cm long.

## Open questions

The coordinator answered on 2026-12-15:
- fence lizard on San Miguel, Santa Rosa and Santa Cruz: yes;
- Southern Pacific rattlesnake on Catalina only: yes;
- add the Center attachment point: done;
- no venom C#: keep the plain Poison strike;
- the user tests the rattle warning in play;
- the Own rows will not overwrite the entity runtime rules;
- range boxes come in the coordinator's C# batch;
- re-book texel density toward vanilla for real.

Still open:
1. **Body/coil ratio vs. real proportions.** At 1/8 of the coil's width, a 1 m snake is 2.4 cm thick (L/w about 42). Real
   rattlesnakes run about 30, and close their coil's middle by stacking 2-3 layers, which needs a thicker body. Keep 1/8,
   or go back toward 1/6 with a filled middle?
2. **Density.** The snake is at 5 per unit, not 4, to fit one blotch with a pale edge per body box; the heads at 2×.
