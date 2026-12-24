# Fauna rework round 3: snowshoe hare and the three cottontails (lagomorphs)

Brief: FAUNA-REWORK-2026-12-21.md, section "lagomorphs". The animals: snowshoe hare (summer and winter coats), desert,
mountain and brush cottontail, adults and young. All were below 4.5. The black-tailed jackrabbit is vanilla's
(hare-jackblack) and is not touched.

Codes, variants, texture keys, drops, spawn rows, AI, sounds and animation codes are unchanged. The entity, item, patch and
lang outputs of the generator are byte-identical to before.

Files (all `tools/assets/fauna/`):

- make_lagomorphs_rig.py (new): the bodies, built with the tree squirrel's rig kit (`Rig`, two-bone legs, `plant`). One
  design table for the adult desert cottontail. The other species and the young override it. The 12 animations are vanilla
  hare's codes, in vanilla's order.
- make_lagomorphs_paint.py (new): the skins, painted per face with vanilla's grain and fur strokes, agouti ticks and
  stepped counter-shading.
- make_lagomorphs.py: now builds every shape and PNG first and then writes them all, so the shared tree always builds. It
  keeps `attributes.biorealm` in the entity files (a plain rebuild used to drop what tools/assets/biorealms.py writes).
  Entity sizes are pinned as released: brush 0.407, desert 0.445, mountain 0.435, snowshoe 0.599.
- make_lagomorphs_shape.py: removed (the old flush-box body). make_lagomorphs_lib.py is unchanged, because
  make_skunkopossum.py imports VANILLA from it.
- make_lagomorphs_sheet.py: one stale line fixed (it read the old module's length). The sheet is otherwise as before and was
  not re-run.
- make_lagomorphs_f3_scenario.py (new) writes tools/clientrig/scenarios/fauna3-lagomorphs.yaml. It has 9 side shots: the
  vanilla hare, 5 adults and 3 young. It also has 3 three-quarter fronts: desert, brush and summer snowshoe.

## What vanilla's hare does, and what was taken

| Vanilla hare (european-male) | Here |
|---|---|
| 15 boxes. The body is tilted -5°. The abdomen box is tilted a further -29°, which makes the haunch peak over the hips. | The trunk is chest, hips and a rump tilted -40°. The haunch is the tilted rump itself, not an added block. The back line is flat and the peak is over the hips. Photo overlay: brush rabbit, side view. |
| The thigh is a 2x3x1.5 slab, about 0.4 proud, tilted with the rump. The long hind foot is set at -60°. | The thigh is a 1.4-thick slab on the rump's side, with a lit rim and a crease. The hind feet are long and flat on the ground. The snowshoe's feet are larger and pale: 6.0 long against 4.5 for the cottontails. |
| The ears are 0.5 thick and 3.5 long, set at rx 50 / rz -50. | The ears are 0.5 thick, angled back and out, with a pink inner face. Length: desert 4.0, snowshoe 3.6, mountain 3.4, brush 2.8. |
| A pale olive coat with a soft mottle. | Per-species coats, below. |

No vanilla pixel or box is copied.

### How the species tell apart

| Species | Marks |
|---|---|
| Desert cottontail | Pale sandy coat. A rusty nape patch and rusty legs. The longest ears. |
| Mountain cottontail | Paler belly and buff flanks. Black ear tips. Hips 0.8 wider. |
| Brush rabbit | Warm, speckled grey-brown. Compact and round. The shortest ears, a small tail and shorter feet. |
| Snowshoe, summer | Rusty brown. Black-tipped ears. Big pale hind feet. |
| Snowshoe, winter | White, with black ear tips. The same shape, painted from the same table. |

The young are their own build, not a scaled adult. Each is a round ball with a large head. The kits' ears are 1.5 thick and
2.2 to 3.0 long. The young show a 1-texel forehead star, and their eye has no pale ring.

## Checks (2026-12-21, before run 1)

- shapecheck: exit 0.
- densitycheck lagomorph: 0 findings.
- stepcheck cottontail snowshoe: 0 findings. The young eye was too dark against the head; it is now raised to 0.4 of the
  head's light.
- assetcheck: 0 orphans.
- Colour maps: none added.
- validate.py: 1 problem, not ours (hoe-slab lang key).
- stylecheck entity: all 10 lagomorph skins are "ok". vd 10.7-16.9, p98 at most 248, so there is no pure white.
- scenariocheck fauna3-lagomorphs.yaml: 21 spawns, 0 unknown, estimated 12 min (the generator's own sum is 11.6).
- `git diff --stat` after the rebuild shows only my 8 shapes, my 10 textures and the generator.
- Offline comparison with vanilla's hare, idle, side and three-quarter views:
  reference/photos/graphics/lagomorphs/f3-offline/cmp-idle.png (untracked).

## Known weak points (offline)

- The thigh slab stands out from the leg in walk frame 8 and run frames 4 and 8, when the leg is fully extended.
- The fore-limb IK reaches 1.2 in walk and 1.25-1.33 in run. It reaches 1.53 in death, which is accepted as a limp paw.
- Young faces: the eye is a dark brown 2x2 on a brown head. It passes stepcheck but is quieter than the adults' ringed eye.
- In the three-quarter view, the adult chest and hips read as two boxes with a visible step at the waist.

## Self-grade (offline, which runs about 0.1 high)

| Line | Grade | Evidence |
|---|---|---|
| Silhouette and proportion | 4.4 | An egg-shaped body with the peak over the hips. The ears and feet are per species (cmp-idle.png). |
| Vanilla style | 4.4 | The same box count range and grain as vanilla's hare. stylecheck is ok on all 10 skins. |
| Species tell-apart | 4.5 | Each species has its own mark (rusty nape, buff flanks, speckle, rusty coat, white coat); see the table above. |
| Face | 4.3 | Adults: a 2x2 eye on the skull's corner with a pale ring. Young: plain eye, quieter. |
| Young | 4.2 | Round body and big head, but the face is weak. |
| Animation | 4.2 | All 12 codes play. The thigh slab sticks out in walk and run. |

## Run log

- f3-1 (run 20261221-141558-4080): desert 4.1, brush 4.1, snowshoe summer 4.0, winter 4.2, desert kit and brush kit 4.0,
  leveret 4.0. The mountain cottontail was not seen: its side frame was empty sand, although the female was spawned, frozen and
  located on her mark. Largest fault, on every animal: the trunk is a cube, with a flat top, vertical sides and a square rear corner,
  and the haunch slab sits on a vertical wall. Notes for later rounds: the desert's rusty nape is a big flat orange square, and the
  summer snowshoe is too orange (real summer coats are a duller grey-brown).
- Fix for f3-2, the trunk only (cmp-idle-2.png and film-desert-2.png in f3-offline/):
  - The hips are tilted tail-down at -20° (they were -12°). Size 6.4 x 5.6 x 5.6, against 5.0 x 7.0 x 5.8 before: longer and
    lower. Their front top corner is now the peak of one arch.
  - The rump is a second, steeper piece at -58° (it was -40°), 3.0 x 4.8. It rounds the back down into the tail, so the rear corner
    is now a curve.
  - The chest is tilted nose-down at +20° (it was +4°) and sits lower. It is narrower than the hips from above: 4.2 against 5.6,
    which is 3.5 against 5.0 after scaling.
  - The thigh slab is now tilted with the rump, as on vanilla's hare, and its hip is higher and further out so the slab stands proud.
  - The young got the same changes: hips -18°, rump -56°, chest +16° and 3.6 wide.
  - The tails moved onto the rump's new rear face.
  - The animations are unchanged, because they are written relative to the rest leans. The fore-limb stretch is as before (1.23-1.34
    in walk and run, 1.53 in death); there are no hind over-reaches.
  - The mountain shot now uses the male, the same shape and skin.
  - Checks after the change: shapecheck exit 0; densitycheck, stepcheck and assetcheck clean; stylecheck ok on all 10 skins;
    validate shows only the hoe-slab line; scenariocheck 21 spawns, 12 min.
- f3-2 (run 20261221-143422-7805): the arch worked; they now read as the same kind of animal as the vanilla hare. Grades: desert
  4.3, mountain 4.3, brush 4.25, winter 4.35, summer 4.15, desert kit 4.15, brush kit 4.1, leveret 4.1. Largest fault: colour, on two
  animals. The summer snowshoe is a saturated orange-rust all over. The desert's nape is a flat orange square, and the same orange
  stands out at the chest. Next after this: the young's faces (a brown eye patch on a brown head; the forehead star reads as a pasted
  square).
- Fix for f3-3, colour only:
  - Summer snowshoe and leveret (one coat): a dull grizzled grey-brown. Back (110, 96, 80), paler flanks (140, 128, 110), grey-buff
    ticks (184, 176, 158) on 36 % of the hair tips (it was 20 %). The legs and ears are grey-brown. The white belly, pale feet and
    black ear tips are kept. stylecheck saturation 0.19, sat98 0.35 (it was 0.41 and 0.58).
  - Desert cottontail: the nape is now a soft rust-buff wash, (184, 142, 102) against (190, 120, 66) before. It lies on the chest's
    front top behind the ears, fades over about 3 texels, and its edge is broken by single texels left out or added. The flat square
    and the solid rust top are gone. The head's back and the neck carry only a weak tint. The legs are (178, 146, 112), still warmer
    than the body but duller. sat98 0.37 (it was 0.65).
  - The mountain cottontail and the brush rabbit use the same nape code, so their faint napes are also a broken wash now. Their
    colours are unchanged.
  - Checks: stylecheck ok on all 10 skins; stepcheck, densitycheck and assetcheck clean; shapecheck exit 0; validate shows only the
    hoe-slab line. Only the textures changed; the shapes are byte-identical.
- f3-3 (run 20261221-145841-9553): the colour fix worked. Grades: desert 4.35, mountain 4.3, brush 4.3, summer 4.25, winter
  4.35, desert kit 4.1, brush kit 4.1, leveret 4.1. The one fault: the young's faces. The eye was a flat red-brown square with no
  pupil and no highlight, and the face was a set of colour blocks: a pale bar above the eye and a white chin bar. Left for round 5:
  the busy blotch noise on the adults' big rump box.
- Fix for f3-4, the young's faces only (offline: f3-offline/young-faces-4.png, cmp-idle-4.png):
  - The adult eye treatment, scaled for a baby. The eye box stays 2x2 (stepcheck judges only the box: one black pixel, the rest at
    least 0.35 of the head). It holds a black pupil, a dim grey catchlight in front of it and a dark iris below.
  - A dark rim (0.36 of the head) is painted round the box on the head, its corners left out. This makes a round dark eye about
    4x4 texels, larger for the head than the adults' eye, as a baby's is.
  - Outside the rim lies the pale ring. Its corners and outer edge are half-tones, so the edge has two shades.
  - The eye moved to (1.15, 1.15) on the head (design units), so the rim and the ring fit on the head's side.
  - The forehead star is one pale texel with a half-tone round it, on the top face only. The bar on the face's front is gone.
  - The head side's bottom band is now low and white mixed half and half, with a dithered edge. The hard white chin bar is gone.
  - Adults are untouched (their PNGs and shapes are byte-identical). No crown step was added.
  - Checks: stepcheck 0 findings (3 dark pixels in each young eye box); shapecheck exit 0; densitycheck and assetcheck clean;
    stylecheck ok on all 10 skins; validate shows only the hoe-slab line.
- f3-4 (run 20261221-152500-11609): the young faces no longer read as a sticker. Desert kit, brush kit and leveret are 4.2 each
  (4.1 before); the adults are unchanged at 4.25-4.35. Tweak asked for: the dark rim round the young eye was too heavy (it read as
  goggles), and the iris read grey-blue. The one fault: the blotch noise on the rump and back of every animal, scattered
  high-contrast light and dark flecks that read as a spotted coat beside the smooth hare.
- Fix for f3-5, textures only (shapes, codes and animations unchanged; offline: f3-offline/cmp-idle-5.png):
  - The fur is now fine ticking. Each tick's contrast is about half what it was (dark ticks 0.24 toward dusk, was 0.5; light ticks
    0.28 toward the tick colour, was 0.6), and there are about 1.6 times as many.
  - Vanilla's grain is at 0.3/0.12 (was 0.55/0.3) and the fur strokes at 0.93/1.06 (were 0.84/1.12).
  - Every texel has a small jitter of 3 %, as vanilla's do. This keeps `flat` inside the band now that the coat is calmer.
  - The trunk's sides carry a smooth fall of light, x0.93 at the spine to x1.04 at the belly, over the stepped countershading.
  - The summer coat's ticks are a little less light (170, 162, 146) and fewer (0.30). The desert nape wash and legs are kept. The
    winter coat stays nearly white.
  - stylecheck `loc` against the vanilla hare: european-male1 is 158 (the european skins run 124-195).
    - Ours now: brush 159, desert 167, mountain 179, winter 126, summer 187. They were 192, 195, 207, 142 and 233.
    - The summer coat stays the highest, from its grey ticks on brown.
    - All 10 skins are inside every band.
  - Young eye:
    - The dark rim is now only the upper lid and one texel at the front corner. The rest of the first ring is the pale ring, and
      the second ring is a faint half-tone.
    - The iris is a dark brown, (1.0, 0.74, 0.56) toned to 0.39 of the coat's flank. stepcheck sets the floor, so it can go no
      darker: 0.35 of the head, and on the white winter leveret that is a mid-dark brown.
    - The pupil and catchlight are kept.
  - Checks: stepcheck 0 findings; shapecheck exit 0; densitycheck and assetcheck clean; validate shows only the hoe-slab line.
- f3-5 (run 20261221-155347-14035): the fine ticking reads as hare fur. Adults: desert 4.35, mountain 4.3, brush 4.35, summer
  4.3, winter 4.35. Young: desert kit 4.2, brush kit 4.2, leveret 4.25. The one fault: the young eyes. Each read as a blue-grey
  sclera ring round a brown lower half, like a human eye.
- Fix for f3-6, the young eyes only (offline: f3-offline/young-faces-6.png):
  - The young eye is now built like the adult's: a near-black neutral iris filling the 2x2 box, a black pupil, and one dim
    catch-light texel at the upper front (1.7 times the iris, not a pale or blue one).
  - On the head there is only a thin dark lid line above the eye. The pale ring, the front corner and the half-tones are gone.
  - The iris is as dark as stepcheck allows (no eye-box pixel under 0.35 of the head, apart from one black pupil pixel): 0.32 of
    the coat's lightest flank tone, 0.37 on the white winter coat.
  - Checks: stepcheck 0 findings; shapecheck exit 0; densitycheck and assetcheck clean; stylecheck ok on all 10 skins; validate
    shows only the hoe-slab line. Only the 5 young PNGs changed.
- f3-6 (run 20261221-163027-16415): the young eyes landed, and the dark-not-black iris reads fine in game light (stepcheck stays
  as it is). Desert kit 4.3, brush kit 4.25, leveret 4.3; the adults are unchanged from f3-5. The one fault: the haunch on every
  animal was a thin flat plate laid on the flank with a pale lit edge, like a plank glued on a box.
- Fix for f3-7, the haunch only (offline: f3-offline/cmp-idle-7.png, film-desert-7.png):
  - The thigh is now a thick mass: 2.0 units deep (it was 1.0), plus a 0.5 roll, 2.5 in all against the body's half-width of
    2.0-2.75.
  - It is sunk into the hips: the thigh's outer face stands 0.25 proud and the roll 0.75. Only the outer curve shows.
  - The roll is a new child box, LHindThighRoll / RHindThighRoll. It is stepped 0.5 in from the thigh's top and rear edges, so those
    edges are a rolled, stepped bevel. Its hidden inner face is left out.
  - The young get the same depth on a smaller body, so their haunch is proportionally fuller. Their thigh is also taller: 3.6
    (it was 3.2).
  - Joint names, pivots and animation codes are unchanged; only the hip's distance from the midline moved.
  - Paint: the thigh and roll carry the flank's own coat and fall of light. There is no lit front rim, no pale top edge and no
    crease. The faces a moving leg turns out are painted in the flank's tones too.
  - Filmstrips (run, sit, walk): no poke-through at rest or in sit.
    - In the run's kick-back frame the thigh stands below the body as a block in coat colour.
    - In the snowshoe's run frame 4 the thigh's top edges lift out of the flank as two thin shaded lines.
  - Scenario: the mountain kit and winter leveret were added (side shots). The summer snowshoe's three-quarter shot was dropped to
    stay at 12 minutes.
  - Checks: shapecheck exit 0; stepcheck, densitycheck and assetcheck clean; stylecheck ok on all 10 skins; validate shows only
    the hoe-slab line.
- f3-7 (run 20261221-170426-18584): the haunch is fuller and blends better, but a lit top edge still shows on the desert and winter
  adults. Adults: desert 4.35, mountain 4.35, brush 4.4, summer 4.35, winter 4.35. Young: desert kit 4.3, brush kit 4.3, leveret 4.3,
  mountain kit 4.25, winter leveret 4.25 (its eye reads as a dark iris in a pale grey ring on the white head). Two rounds moved the
  adults only about 0.05, so the approach changed. The one fault: the trunk is big sharp-cornered cubes.
- Fix for f3-8, the trunk only, as the rolled-slab octagon of the whales, seals, pronghorn and horses (rig `OCT`, `_rolled`):
  - Hips, Rump and Chest stay as the joints: the same place, pivot and children, but no faces of their own.
  - Under each joint box sit:
    - a core, cut down by the chamfers;
    - a narrower top and a narrower underside;
    - roof and bilge slabs rolled about the long axis along the four long edges. Each is a*sin(angle)+0.25 thick (at least
      0.6), with its outer face on the cut, its thickness inward, and the faces under it kept.
  - End rolls about the cross axis:
    - the hips' top-rear edge;
    - the rump's top front and top rear, so the back curves down into the tail;
    - the chest's top front and its bottom front, the breast between the forelegs.
  - The top cut is held to 1.5 texels so stepcheck passes. Every generated box is grown to whole texels, into the body, so the
    density stays 1.00 and every texel a face's UV touches is painted.
  - The desert adult has 55 elements and 12 animations.
  - Paint:
    - The roof rolls carry the back-to-flank tone and the bilge rolls the lower flank's, so there is no white line along the
      bilge.
    - The core's sides start at the flank colour, without a back band of their own.
    - The chest's bottom-front roll is the pale breast.
  - The thigh's top face is a shade under the flank (x0.8), so there is no lit top edge.
  - Filmstrips (run 0/4/8/12, sit 10/20, walk 8, lie; brush kit run, sit and sleep): no poke-through. The thigh still swings
    below the body in the kick-back frame.
  - Checks: shapecheck exit 0; stepcheck, densitycheck and assetcheck clean; stylecheck ok on all 10 skins (loc 107-175,
    nearer the hare's 158); validate shows only the hoe-slab line.
- f3-8 (run 20261221-173113-20727): the octagon trunk works. Adults: desert 4.4, mountain 4.35, brush 4.4, summer 4.35, winter
  4.35. Young: desert kit 4.3, brush kit 4.3, leveret 4.3, mountain kit 4.3. The one fault is at the slab corners. Where a long
  roof or bilge roll meets a rolled end cap, the ends cross and leave small triangular tips standing out of the outline. This is
  worst on the winter, desert and mountain adults and on the kits.
- Fix for f3-9, the slab corners only (rig `_rolled`):
  - Every slab now has exact lengths and widths. Only its depth grows to whole texels, and it grows inward:
    - a long roll stops where an end cap begins;
    - a cap is exactly as wide as the top;
    - the top and under boxes no longer grow along their cuts.
  - The core's depth is exact. A core grown downward stood out of the bilge rolls by up to 0.36.
  - The hips' bilge rolls no longer run 0.1 past the rear under the rump.
  - Shortening the rolls left an open hole at each hip, where a long roll and a cap meet. The true corner is two right
    triangles, one in each roll's plane, meeting on the hip line. Each triangle is now filled by two steps lying in that plane
    (`HIP = 2`, boxes `...SlabS<i>...` and `...Slab<F|K><i>...`). Every step's outer corner sits on or under the hip line, so
    two-thirds of the hole is closed and nothing rises out of the outline. A single chamfer plate was tried first and rejected:
    it closed only half the hole and read as a diamond sitting in it.
  - Envelope test: the 8 corners of every trunk box were tested against the union of the hips, rump and chest octagons, on
    all eight shapes. Before the fix, cores were proud by up to 0.36 and roll runs by up to 0.3. After it, nothing is proud by
    more than 0.02.
  - The desert adult now has 95 elements (55 in f3-8), 40 of them hip steps. Joints, pivots and animation codes are unchanged.
  - Offline renders were checked at side, 3/4 front, 3/4 rear and top, with filmstrips of run 0/4/8/12, sit, lie, walk and dig
    for the winter adult and the desert kit. They show no tips and no poke-through. The renderer's light is fixed, so the
    front-left light was not checked. At large zoom the hips show as fine stepped edges.
  - Checks: shapecheck exit 0; stepcheck, densitycheck and assetcheck clean; stylecheck ok on all 10 skins (dens 0.99-1.00);
    validate shows only the hoe-slab line.
- f3-9 (run 20261221-180356-23621): the shards at the rump and chest are gone on the adults. Adults: desert 4.4, mountain 4.35,
  brush 4.4, summer 4.4, winter 4.4. Kits and leverets 4.3. The trimmed slabs stay. The corner steps show as a small sawtooth at
  the kits' rump top-rear; that is a nit and is left for later. The one fault, on all 8 shapes: the hind thigh is a big flat
  square board laid over the flank at an angle. Its front and top edges carry a lit rim and a hard shadow line, so it reads as a
  panel bolted on. It is worst on the kits and the winter leveret.
- Fix for f3-10, the haunch only, by the equids' method (rig `_haunch`, `HAUNCH`; paint `hind1`):
  - The old thigh roll is gone. A plate on the thigh now carries the haunch: `<L|R>HindThighPlate`, a child of the thigh, so it
    swings with it.
    - Its outer face is tilted. The front and top corners lie 0.15 under the trunk's surface; the rear corner stands at most
      0.4 out.
    - Both depths are measured from the flank's width. Over the belly's roll and the narrower rump the plate may hang out
      0.25 more.
    - The face is sampled on a 9 x 9 grid wherever the body is behind it. The front and top edges stay under the skin all
      along, and no point rises more than 0.4 out.
  - The plate's four edges are rolled at 45 degrees by planks 0.5 wide (`...PlateRear/Front/Foot/Top`). The corners are left
    to the body.
  - The thigh box sits under the plate, its outer face under the rolls' feet. It is thinned to half at most and moved inward
    on its pivot for the rest. The pivot, joint, rotation and keyframes are unchanged. Its children (the shin chain) keep
    their places in the world.
  - Paint:
    - The plate and its rolls take the trunk's own value at each texel's height on the hips' flank: the core's side colour,
      then its lower colour from 0.55 down, with the same fall-off. There is no rim and no edge line.
    - Below the belly they take the leg's tone.
    - Faces turned to the sky are held 15 % down, so the rolls where the haunch hangs below the body show no lit rim.
  - The desert adult has 103 elements and 12 animations.
  - Offline renders: side, 3/4 front and 3/4 rear for the desert kit, winter leveret, mountain adult and brush adult, plus
    the desert and winter adults. From the side the board is gone and the haunch blends into the flank.
    - At large zoom, where the haunch hangs below the rump, the rolls and the left-open corners read as small facets.
    - In run 8 the swung-forward thigh still shows as a mass on the flank. In walk 6 and run 12 the kicked-back thigh shows
      as a faceted chunk below the body.
    - No poke-through above the back was seen in the run, sit, lie, walk or dig strips (winter leveret side view, desert
      adult 3/4 view).
  - Checks: shapecheck exit 0; stepcheck, densitycheck and assetcheck clean; stylecheck ok on all 10 skins (dens
    0.98-1.00); validate shows only the hoe-slab line.
- f3-10: queued 2026-12-21.
- Paused 2026-12-21 after f3-10 (run 20261221-183243-26287 graded: desert and winter 4.45, kits 4.35), on the user's call; the f3-11 head work was discarded uncommitted. Open fault: the kits' and leverets' heads are hard-edged cubes (round the top, top-front and top-rear edges deeply, the lower and muzzle edges lightly); next after it, the winter leveret's grey eye ring and the kits' rump-corner sawtooth.

## Integration

No change to entities, spawn rows, lang, config, biorealms.json or C#.
