# Fauna rework round 3: marmots, pika, ground squirrel, beaver, mountain beaver (rodents)

Brief: FAUNA-REWORK-2026-12-21.md, section "rodents". The animals: hoary and yellow-bellied marmot, American pika (family
smallrodents), California ground squirrel, American beaver and mountain beaver (family rodents), adults and young. All
were below 4.5 (FAUNA-REVISIT.md: hoary 3.75, yellow-bellied 3.6, pika 3.4, ground squirrel 3.5, beaver 3.5, mountain
beaver 3.45).

Codes, variants, texture keys, drops, spawn rows, AI, sounds and animation codes are unchanged. Only the 11 shapes and 12
skins under `shapes|textures/entity/animal/rodent/` of these six species change; the other rodents in that folder (Douglas
squirrel, flying squirrel, kangaroo rat) and every entity, item, lang and patch file are untouched. Every shape keeps its
animation code list exactly (checked against HEAD), the body's `Center` point and the neck's `rope` point.

Files (all `tools/assets/fauna/`):

- make_rodents_f3.py (new): the bodies, on the badger family's rig (make_badger_lib.py), as the porcupine of round 2.
  Each animal is one table: tilted boxes given by centre, size and lean; legs as hip, knee and ankle points (thigh slab,
  shin, foot); the tail as a chain; fur as ragged fringe planes (flank skirts, chest bib, marmot cheeks, the ground
  squirrel's feathered tail). Both marmot adults share one rig and one atlas, so the yellow-bellied skin also fits the
  hoary shape the creature item uses. `make_rodents_f3.py [names] [--to DIR]` writes shapes and skins only.
- make_rodents_f3_anim.py (new): every released animation code, on make_badger_anim.py's poser (walk and run from gait
  tables; idle, sniff, eat, gather, dig, longdig, sit/alert upright on the haunches, lie, sleep curled, attack, hurt,
  death; the beaver's swim and swimidle).
- make_rodents_f3_paint.py (new): the skins, painted per texel on the atlas: vanilla's value structure (light back, dark
  belly line, slab legs with a light front rim and dark rear rim), one-texel strokes, colour steps.
- make_rodents_f3_sheet.py (new): offline sheets (views, yard beside vanilla's raccoon, filmstrips, flat parts).
- make_rodents_f3_scenario.py (new): writes tools/clientrig/scenarios/fauna3-rodents.yaml.
- make_smallrodent.py, make_rodents.py: their shape and skin writers now call make_rodents_f3 (the old builders stay,
  renamed `*_old`, for reference). Their entity writers are untouched, but note: a full run of either old generator
  still drops the `biorealm` attribute that tools/assets/biomes_tags.py adds to the entity files (found in this round,
  not fixed here: entity files are not mine to change). Run make_rodents_f3.py instead.

## What vanilla does, and what was taken

| Vanilla | Here |
|---|---|
| Raccoon: about 25 boxes, the body +15°, the abdomen -20°, so the back rises to the hips. | Every trunk is chest, belly and a rump tilted -34° to -42°: the hips are the highest, widest mass (marmots, beaver), the rump rounds off under the tail. |
| Hare: neck -29°, head +47°, a muzzle a step (≤1 texel) inside the skull. | Head = skull + muzzle + nose + jaw; muzzle steps at most 1 texel a side (stepcheck; beaver and mountain beaver muzzles widened for it). |
| Raccoon and wolf: cheek fur as zero-thickness planes at ±30° yaw. | Marmot cheeks the same way; flank skirts and a chest bib as ragged planes. |
| Slab limbs, wider at the top, light front rim, dark rear rim. | The same (paint `legs()`), shins and feet dark. |
| Quiet coats: large calm fields, few strong marks. | First pass was too busy beside the raccoon (yard sheet); strokes cut to two thirds. |

No vanilla pixel or box is copied.

### Proportions (from the photos in reference/photos/graphics/{smallrodents,rodents}/photos)

| Animal | Photo | Model (units at size 1) |
|---|---|---|
| Hoary marmot | hoarymarmot-side-1: a loaf 1.8 long to 1 high, head top level with the back, head 0.45 of the height | 17.2 nose to rump, 8.3 high; head top 8.25 against back 8.3 |
| Pika | pika-side-1: an egg 1.6 to 1, head half the length, ears round discs 0.24 of the height at the back of the skull | 9.2 to 5.6; head 3.8 of 9.2; ears 2.0 discs (4x4 texels, corners cut), turned 35° to show from side and front |
| Ground squirrel | groundsquirrel: slim, head round and big, pale eye-ring, tail as long as the body | tail 4 segments with feathered planes; head enlarged to 3.4x3.0 |
| Beaver | beaver-profile: hunched, peak over the hips, blunt big head held at shoulder height | head 4.2x4.2x5.4 raised 0.65; orange incisors visible under the nose; paddle 6.4x5.0 |
| Mountain beaver | mountainbeaver: plump ball 1.7 to 1, head as wide as the body, tiny eyes and ears | shortened by 0.9, raised 0.6; head 5.8 wide against body 7.2 |

### Marks

| Animal | Marks |
|---|---|
| Hoary marmot | Grizzled grey; a silver mantle over the shoulders only; a brown cast on the rear; dark brown tail; black cap, white band before the eyes, grey bridge, white lips and chin, small dark-grey nose (the released one had a white mask and a black hole of a nose). |
| Yellow-bellied marmot | Tawny grizzle; yellow-orange flanks, belly and throat; dark brown face with a white bar between the eyes; buff muzzle. |
| Pika | Grey-brown back, buff face and front flanks, pale belly; round ears dark inside with pale rims. |
| Ground squirrel | Warm grey-brown, dappled; silver shoulders; pale eye-ring; feathered tail edged pale. |
| Beaver | Chestnut brown, paler under; black scaly paddle; webbed dark hind feet; orange teeth. |
| Mountain beaver | Dark brown with a rufous cast; one pale texel under the ear; pink feet and a dark pink nose. |

Young: their own tables (bigger heads, shorter bodies), eyes one dark-mid texel (stepcheck clean).

## Checks (2026-12-21, before run 1)

- validate.py: 1 problem, not ours (`hoe-slab` lang key).
- shapecheck (rodent folder): exit 0.
- densitycheck marmot pika groundsquirrel beaver mountainbeaver: 0 findings.
- stepcheck: 0 findings (fixed on the way: beaver and mountain beaver muzzle plugs, beaver kit's eye among dark strokes).
- assetcheck: 0 orphans.
- stylecheck entity: all 12 skins "ok" (vd 11.1-18.8, p98 at most 221).
- scenariocheck fauna3-rodents.yaml: 25 spawns, 0 unknown; estimated 12 min.
- Colour maps: none added. `git diff --stat`: only the 23 shape/skin files above among assets.
- Animation poser warnings left: paws miss their marks by 0.2-0.4 in walk, 0.6-0.8 in run, up to 1.3 in the marmot's
  upright sit (filmstrip looks right; not tuned yet). `lie` hardly lowers the body (filmstrip).

## Self-grade before run 1 (offline sheets only; offline grades run about 0.1 high)

| Line | Grade | Evidence |
|---|---|---|
| Silhouette | 4.0 | Pear trunks with the hip peak; marmot head now up at back height; pika a ball with round ears; mountain beaver shortened. Still boxy beside vanilla's raccoon. |
| Palette fit | 4.1 | Muted, inside vanilla's range (stylecheck ok); hoary still a little cold and pale on top. |
| Value and contrast | 4.0 | Light back, dark belly line, dark legs; faces read; strokes calmed. |
| Pixel style | 4.1 | 2 texels a unit, stepped colours, one-texel strokes. |
| Detail and identity | 4.1 | Each species' marks above; beaver teeth now visible; pika ears read from side and front. |
| Model craft | 4.0 | Muzzle steps ≤1 texel; fur planes ragged; the earlier spiky corner shingles removed. |
| Animation | 3.9 | All codes present; paw misses noted; lie weak. |
| In context | not seen | Run 1. |

Per animal (whole): hoary 4.0, yellow-bellied 4.1, pika 4.0, ground squirrel 4.1, beaver 3.9, mountain beaver 3.9.

## Run 1

Scenario tools/clientrig/scenarios/fauna3-rodents.yaml: side of vanilla's hare, all six adults and all five young (the
marmot pup in its hoary coat), three-quarter front of the pika; output reference/photos/graphics/rodents/f3-1.
Offline sheets: reference/photos/graphics/rodents/f3-offline (untracked).

### Run 1 result (20261221-143312-7674, coordinator's grades)

Ground squirrel 4.15, pup 4.05; beaver 3.95, kit 3.95; hoary 3.8, yellow-bellied 3.8, marmot pup 3.75; pika 3.8, pup 3.7;
mountain beaver 3.75, kit 3.7. Largest fault (marmots, pika, beavers, mountain beaver): the trunk is built of big cubes, the
middle mass a flat-topped box with vertical sides; the pika a cube with a cube face, the mountain beaver two cubes. Noted for
later, not this round: the hoary's black cap and white band read as a badger or raccoon mask.

## Round 2: rounded trunks (the one fault)

- `mass()`: every trunk mass of these four kinds (ROUND table) is its box lowered by the sum of its steps, with two or three
  narrower boxes stacked on it (each rising 0.75, 1.5 texels, the most stepcheck allows; inset 0.7 to 0.9 a side more than
  the one below). The cross-section is a stepped dome, narrowest at the spine, widest at the belly line. The ends are inset
  only at the chest's front and the rump's tail, so the back runs from neck to rump without battlements (a first try inset
  every end and read as a row of bumps). The young get the same at 0.8.
- The skull gets a crown (one step of 1 texel, inset 0.6 to 0.75 a side) so the head is not a cube.
- Pika: one ball. The belly box is the body (6.4 x 5.4 x 5.8, three steps, ends inset 0.7), the chest and rump are small
  boxes inside its front and rear; the neck lowered under it.
- Marmot chest narrowed 7.0 to 6.6 (the hips the widest). Mountain beaver and pika necks lowered (stepcheck: they stood
  proud of the lowered chest).
- The ground squirrel is unchanged (its files are not in this commit).
- Checks: stepcheck 0 findings and 0 warnings (no one-texel lids: every trunk step rises 1.5 texels); shapecheck 0;
  densitycheck 0; assetcheck 0 orphans; stylecheck all ok; validate.py the one old `hoe-slab` problem.

Self-grade before run 2 (offline): beaver 4.1, mountain beaver 4.0, pika 3.95, hoary 3.9, yellow-bellied 3.95, young
about 0.05 under their adults. The marmot still reads boxier at the front (chest and neck) than at the rear.

### Run 2 result (20261221-150859-10269)

Hoary 3.85, yellow-bellied 3.9, marmot pup 3.8; pika 3.8, pup 3.75; beaver 4.0, kit 4.0; mountain beaver 3.85, kit 3.75;
ground squirrel 4.15 and pup 4.05 unchanged. The cube read is gone; the stepped domes read as stacked boards (a terraced
cake): every step a lighter lip over a darker band, the steps' ends in line, three steps too even.

## Round 3: no boards (the one fault)

- Two steps, not three, the top about 60 % of the base's width; each step's ends inset on their own (`mass()` steps of
  rise, inset, front end, back end), staggered so no edge runs on in one line: on the loins the top step starts 0.9 back
  and stops 0.6 short, the rump's top step starts 0.5 back; the chest has one step, so the shoulders sit a step lower.
  Every step rises 1.5 texels (stepcheck: no one-texel lids).
- The coat is one field over the animal (`coat_field`): every texel takes its stroke from where it lies at rest on the
  texel grid (z mirrored), strokes down the flanks and along the back, so a riser carries what the flank at that height
  and length carries. No lighter lip on step tops (trunk_value's +0.06 on up faces dropped for these kinds; the hoary's
  darker top dropped). The ground squirrel keeps its per-face brushwork: its files rebuild byte-identical.
- Pika: shorter ball (5.8 long, 5.6 high), the head low and forward in front of it with the chest tucked under the head;
  ears 2.0 discs with the corners cut, a soft grey-brown inside (no black) and a pale rim, turned 22°; eyes one dark
  texel on each face of the skull's corner in a ring of darker buff (the young's dark-mid, no ring), not the 2x2 bar; the
  pale belly band narrowed to a fringe.
- Checks: stepcheck 0 findings, 0 warnings; shapecheck 0; densitycheck 0; stylecheck all ok; element trees 5 deep, at
  most 37 elements.

Self-grade before run 3 (offline): beaver 4.1, kit 4.05, mountain beaver 3.95, marmots 3.95, pika 3.9. The marmot's
front (chest and neck) is still the boxiest part.

### Run 3 result (20261221-153644-12664)

Hoary 3.9, yellow-bellied 3.95, marmot pup 3.85; pika 3.85, pup 3.8; beaver 4.05, kit 4.05; mountain beaver 3.95, kit 3.85.
The board stripes are gone, but a box with a smaller box on it still reads as a rectangle with a rectangle on top; the
pika a crate with ears. About +0.1 over two rounds: the coordinator switched the approach.

## Round 4: rolled-slab octagons (new approach)

The gray whale's and the seals' way (make_whales_f3.py `bilge()`, make_pinniped3.py round 5). `mass()` builds each chest,
loins and rump, and each skull, as an octagon in section:
- the named box (body, abdomen, rump, head: the animation's element names) is the middle, full width, its height cut by
  the top and bottom chamfers; a box on top narrower by the top cut a side, one under it narrower by the bottom cut;
- the four long edges covered by slabs rolled about the long axis: top edges cut half of the half-width at 38°, bottom
  edges 0.3 of it at 30° (the skulls 0.4 and 0.2); each slab's outer face on the cut, a·sin(angle) + 0.25 thick (no
  empty wedge behind it), 0.1 past the cut into the boxes beside, and run 0.12 on into the next mass where two meet (not
  at a free end);
- the chest's top front edge and the rump's top rear edge cut by a slab rolled 35° about the cross axis (the side outline
  rounds off at both ends); the top box and top slabs stop where that cut begins;
- every face kept, also those under the slabs. The badger atlas gives every face whole texels and pads its edges with
  the edge colour, so no UV edge samples an empty texel (the seals' slits).
- The stacked step boxes of rounds 2 and 3 are gone. Paint: the coat field of round 3, so the slabs take the coat at
  their place and read as shading.
- Pika: one body (the belly box) cut on all four long edges and at the top front and top rear (38°); chest and rump
  small inside it; the head a smaller octagon, its top front edge cut too, low and forward; ears and eyes as in round 3.
- Beaver and mountain beaver: the same as the marmots, the mountain beaver's loins and rump cut deeper (0.55) for a low
  round lump.
- Hoary marmot: the black cap stops at the skull's rolled edge, the side below grizzled grey (the pup's black band there
  read to stepcheck as a second eye). The mask itself is not touched this round.
- Ground squirrel unchanged.

stepcheck after round 4: "X top stands proud of X on its top" on the cut masses is by design (the rolled slabs cover those
corners; stepcheck does not see rolled slabs, as in the pinnipeds' round 5), and the head chains of 9 to 10 boxes are
warnings (the skull's octagon is 7 of them).
- Checks: shapecheck 0; densitycheck 0; stylecheck all 10 ok; assetcheck 0 orphans; stepcheck: only the by-design "top
  proud" findings and head-chain warnings (the marmot pup's eye fixed: a lighter dark-mid texel, the skull side below the
  cap a paler grey). Trees 5 deep, 38 to 57 elements.

Self-grade before run 4 (offline): beaver 4.15, mountain beaver 4.05, marmots 4.0, pika 4.0; young about 0.05 under.

## Run 4 (20261221-161518-15461), coordinator's grades

Hoary 3.95, yellow-bellied 4.0, marmot pup 3.9, pika 3.9, pika pup 3.85, ground squirrel 4.15, pup 4.1, beaver 4.1, kit 4.05,
mountain beaver 4.0, kit 3.85 (its shot too close and soft: a camera fault). The octagons helped the beavers and the pika a little.
Largest fault: the marmot head (hoary, yellow-bellied, pup) read as a badger's: long, low, flat-topped, hard black and white bars
wrapped round it. Later in line: the pika's ears (pale tile, dark square: a second face), the yellow-bellied belly fringe dripping
like teeth, the marmot tail shards.

## Round 5: the marmot head

- Build: short, broad and blunt. Skull 3.8 long, 4.6 deep, 5.6 wide (was 4.4 x 4.0 x 5.8; pup 3.4 x 4.2 x 4.8, was 3.8 x 3.8 x 4.8),
  an octagon cut deeper (top 0.5, bottom 0.3 of the half-width) and its top front edge cut at 40 degrees, so the forehead rounds down
  into the muzzle. Muzzle short and square, a third of the head's length (1.9 x 2.2 x 3.6, 1.65 out from the skull; pup 1.5 x 1.8 x
  2.9, 1.2 out), set low on the face, the nose pad on its top front, the chin under it. Ears small and round (1.1, pup 0.9), set low
  and wide on the skull's rolled edge. Eyes high on the side, just under the rolled edge. Joint names, pivots, attachment points and
  animation codes unchanged; one new element, "head slab F".
- Paint: one tone field over the skull, cheeks, ears and muzzle (by place on the skull, one ramp per animal), so marks fade over two
  or three texels and no band wraps round the head. No pure black (the darkest is the ramp's second step).
  - Hoary: grizzled grey, pale cheeks; a dark grey-black cap from the crown down between the eyes, fading into grey behind and down
    the sides; a soft white band across the face just over the muzzle; the muzzle white on the lips and chin, light grey on the bridge.
  - Yellow-bellied: brown face, the crown darker, buff cheeks; a pale buff blaze between the eyes with soft edges; the muzzle pale
    buff, the bridge tawny.
  - Pup: the same, the cap softer (a dark patch on its small skull read to stepcheck as an eye); the yellow-bellied pup's eye one
    dark-mid texel (66, 54, 45).
- Camera: the mountain beaver kit's field of view 4.8 -> 7 (it filled the frame and went soft).
- Checks: stepcheck: no eye findings; only the by-design "top proud" findings of round 4 and the head-chain warnings (now 11:
  the forehead slab). shapecheck 0; densitycheck 0 for rodents; stylecheck marmots in vanilla's bands (vd 17); assetcheck 0
  orphans; scenariocheck 12 min. Pika, ground squirrel, beaver and mountain beaver rebuild byte-identical.

Self-grade before run 5 (offline): hoary 4.1, yellow-bellied 4.1, pup 4.0. The muzzle still reads a little as a block from the
three-quarter front; the hoary's white band is narrow.

## Run 5 (20261221-170525-18714), coordinator's grades

Hoary 4.1, yellow-bellied 4.1, marmot pup 4.05 (the badger look gone); mountain beaver kit 4.0 (sharp now); the rest unchanged.
Largest fault: the marmot coat paint: big random light and dark blotches, 2 to 4 texels, read as camouflage, not fur; the
yellow-bellied's yellow belly hanging as a dripping fringe of teeth. Next in line: the pika's ears, then the marmot tail shards.

## Round 6: the marmot coat

- Paint as the lagomorphs' (make_lagomorphs_paint.py), in `marmot_coat()`: smooth tones from where each texel lies at rest (spine
  to belly, front to rump), then single-texel hair tips, dark (a quarter toward the dusk colour, on a checker so two never touch)
  or light (toward the tip colour), each texel its own faint shade (3%), the fur's strokes a whisper (3.5%). The old 3-texel
  strokes are gone from the coat (they are still on the head, graded fine in run 5). The grain is not mirrored across the spine
  (mirrored, it drew symmetrical glyphs on the back).
  - Hoary: dark grizzled grey on the spine to a paler flank; the frosted silver-white mantle over the neck, shoulders and upper back
    (more light tips there, fewer dark); grizzled grey-black behind; warming to brown on the rump and the tail, the tail tip dark.
  - Yellow-bellied: grizzled brown back; buff-yellow on the lower flanks and belly, blended into the flank over two or three
    texels, less of it at the rump; the throat yellow; fewer tips on the yellow.
  - Pup: the parent's pattern, the back-to-flank contrast and the tips at 0.65.
  - The shoulder and thigh slabs in the same coat (they were a flat brushed box on the flank), a light front rim, a dark rear one.
- The fringes: the flank fringe and the chest fringe pulled up to end near the belly line (adult 1.6 -> 1.2 and 1.4 -> 0.9 long,
  pup 1.5 -> 1.1), their free edge ragged by at most one texel, painted as the flank at their place and a little shaded.
- Checks: stepcheck only the by-design "top proud" findings and head-chain warnings; shapecheck 0; densitycheck 0 for rodents;
  stylecheck marmots vd 14 to 15 (was 17); assetcheck 0 orphans. Pika, ground squirrel, beavers rebuild byte-identical.

Self-grade before run 6 (offline): hoary 4.25, yellow-bellied 4.2, pup 4.15.

## Run 6 (20261221-173254-20853), coordinator's grades

Hoary 4.2, yellow-bellied 4.2, marmot pup 4.15 (the coat kept as it is). Largest fault now: the pika (3.9, pup 3.85), its ears a
pale tile with a dark square in the middle, reading from the side as a second face. Later: the thin slivers at the marmot tail tip.

## Round 7: the pika's ears

- Small round ears, paint only (the shapes unchanged): the inner face (forward) warm buff, a little lighter than the head, in a
  one-texel darker grey-brown rim; the back grey-brown in the same rim; the plate's edges the rim colour (they were pale: a thin
  pale bar from the side). The corner texel cut away on every face, the edges' ends too, so the 4 x 4 texel plate is round from
  every side. Adult and pup the same.
- Checks: stepcheck only the by-design "top proud" findings and head-chain warnings; shapecheck 0; densitycheck 0 for rodents;
  stylecheck pika vd 13.4 to 13.7; assetcheck 0 orphans. Marmots, ground squirrel and beavers rebuild byte-identical.

Self-grade before run 7 (offline): pika 4.1, pika pup 4.05.

## Run 7 (20261221-175842-22995), coordinator's grades

Pika 4.0, pika pup 3.9 (the ears no longer a second face; the rim and warm inside kept). Defect: the far ear read as a loop with a
see-through hole (the cut corners, and the back face's lighter middle against the sand). Largest fault: the pika's body, a hard cube
with a gabled grey lid, painted brown in front and grey behind with a straight seam: a two-tone crate with a roof.

## Round 8: the pika's body (and the ear defect)

- Ears: no transparency at all. The round outline is two crossed plates (the ear half as wide, "L ear cross" across it half as tall
  and a little thinner), so the 4 x 4 texel disc has its corners missing and every texel is opaque. The inner face warm buff in the
  one-texel darker rim; the back the darker grey-brown all over (no lighter middle).
- Body: an egg, 6.4 long, 5.2 high, 6.0 wide (was a 5.8 x 5.6 x 5.8 cube), the octagon cut deep (roof 0.7 of the half-width at 45
  degrees, bilge 0.5 at 40), its top front and top rear rolled at 45 degrees and, new in `mass()`, the bottom front and bottom rear
  too ("abdomen slab FB", "KB"), so the side outline is an octagon. The chest tucked inside the egg. The head and its ears 0.5 back
  into the ball's front roll (no ledge between the head's lid and the body's).
- Paint: one coat (`pika_coat()`, the marmots' f3-6 way): grey-brown on the back, warmer on the flanks, paler low and under, in
  smooth tones by height, single-texel hair tips, every texel its own faint shade; the head in the same coat by its own height. No
  front/back split, no lid in another colour.
- Checks: stepcheck only the by-design "top proud" finding and head-chain warnings; shapecheck 0; densitycheck 0 for rodents;
  stylecheck pika vd 12.1 to 12.7 (was 13.4 to 13.7); assetcheck 0 orphans; the marmots, ground squirrel and beavers rebuild
  byte-identical (mass() unchanged without the new bottom cuts).
- Codes, attachment points, animation codes kept; four new elements (two slabs, two ear plates).

Self-grade before run 8 (offline): pika 4.15, pika pup 4.05.

## Run 8 (20261221-182840-25804), coordinator's grades

Pika 4.1, pika pup 4.0 (the one coat and the solid ears kept). Largest fault: the pika's face. From the 3/4 front the muzzle was a
box with a big black nose on its flat front: a pig's snout. Next: the raised panel on the upper back (a saddle behind the ears in
side view) and the far ear edge-on as a tall thin post.

## Round 9: the pika's face

- The muzzle is now a small pad on the lower front of the skull, in the head's own lean (`_face_on_skull()`): 0.75 deep, a quarter
  unit (half a texel) proud of the face, 1.5 high and 2.5 wide (3 x 5 texels, whole texels so the nose and lip sit on its grid),
  its middle 0.45 (pup 0.5) below the skull's middle. The cheeks and the skull's rolls run round it; nothing projects past the
  face but the pad and the nose.
- The nose a 2 x 1 texel stud (pup 1 x 1) at the pad's top, 0.1 past it, dark brown (68, 50, 43; its top 92, 70, 60), not black.
- Paint: the pad's front pale buff; its sides and top the head's coat at their height; a one-texel dark-brown split lip under the
  nose (pup lighter); the chin pale buff. Eyes unchanged.
- Element names, attachment points and animation codes kept; the mouth and nose pivots moved with them.
- stepcheck: a new "mouth stands proud of 'head under' on its top" (3.2 texels). It is the same blind spot as the "top proud" ones:
  the head leans 16 degrees from the neck, more than stepcheck's 12, so it is not taken as the pad's host and only the skull's
  narrow under box is; the pad lies a quarter unit proud of the skull's front face, under its crown.
- Checks: shapecheck 0; densitycheck 0 for rodents; stylecheck pika vd 12.0 to 12.7; assetcheck 0 orphans; the marmots, ground
  squirrel and beavers rebuild byte-identical.

Self-grade before run 9 (offline): pika 4.2, pika pup 4.1.

Rework paused here (2026-12-21, user call) after run 9 was queued; open fault: the raised rectangular panel on the pika's upper back (a saddle behind the ears in side view) and the far ear edge-on as a tall thin post; later the marmot tail-tip slivers.
