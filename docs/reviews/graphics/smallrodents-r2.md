# Graphics push: small rodents (marmots, pika), round 2

Agent qa-smallrodents, fauna push 2026-12-14 (FAUNA-2026-12-14.md). Subjects: hoary marmot (Marmota caligata), yellow-bellied
marmot (M. flaviventris), American pika (Ochotona princeps), adults and young. Round 1: mammals-r1.md ("Hoary marmot", "Pika" rows,
batch 2 item 5, the fc92ce6 stance fix). Workflow and rubric: WORKFLOW.md.

Files (all generated): tools/assets/fauna/make_smallrodent.py (entities, skins, sheets `--sheet <sub> [--wc <dir>]`, scenario
`--scenario`), tools/assets/fauna/smallrodent_shape.py (shapes), tools/clientrig/scenarios/fauna-smallrodents.yaml.

## Reference photos

reference/photos/graphics/smallrodents/photos/ (untracked; sources.txt: Commons URL, author, licence per file): 14 hoary marmot
(three of them the Olympic marmot, Hurricane Ridge; Mt Rainier, Whistler, Banff), 11 yellow-bellied marmot, 11 pika. Side, front,
three-quarter, sitting upright, juveniles (no confirmed pika juvenile; pika-three-3 is a possible young one).

## Proportions: real vs ours (1 block = 1 m; ours at the entity's client size)

| | Real (literature + photos) | Ours, round 1 (hare rig, size 1.25 / 0.42) | Ours, batch 1 |
|---|---|---|---|
| Hoary marmot, total length | 0.70-0.80 (head-body 0.45-0.57, tail 0.17-0.25) | 1.24 (tail 0.42) | 0.84 (tail 0.25) |
| Hoary marmot, back height on all fours | about 0.25-0.30; belly 0.05 off the ground | 0.48 (0.59 with ears) | 0.39 (0.40 with ears) |
| Hoary marmot, head length | 0.25-0.3 of head-body, short blunt muzzle | 0.35 (a hare's long head) | 0.19 |
| Hoary marmot, ears | small, round, low, mostly in the fur | 0.12 high, splayed | 0.06, round |
| Hoary marmot, body length : back height | about 2 : 1 (walk-1, side-1), domed back | 2.6 : 1, flat (weasel-like) | 2.2 : 1, domed rump |
| Yellow-bellied marmot, total length | 0.47-0.70 (tail 0.13-0.22) | as hoary (same size) | 0.78 (size 0.78 by type) |
| Marmot pup at emergence | about 0.3-0.4 | 0.60 | 0.40 (hoary), 0.37 (yellow-bellied) |
| Pika, total length | 0.16-0.22, no visible tail | 0.30 | 0.23 (batch 2: 0.21, on the raccoon kit) |
| Pika, ears | large, round, upright, pale rim, about 0.4 of head height | 0.04, edge-on stubs (invisible) | 0.06 high, round-cornered discs |
| Pika, shape | egg, head about 0.35-0.4 of the body, no neck | a small hare: long body, long muzzle | rounder, head set on the body |
| Hare (vanilla yardstick) | European hare 0.5-0.7 + tail | 0.76 | 0.76 |

## Baseline (current state at the start of round 2)

- Offline sheet: reference/photos/graphics/smallrodents/r2/before/ (`_contact.png`; per animal: rows side, three-quarter, front;
  columns ours idle, ours sitting, vanilla hare (and raccoon) at the same pixels per block, photo).
- In game: run 20261214-232032-40189 (reference/photos/graphics/smallrodents/r2-game-1), the new plate scenario on the
  committed state (e1a7be06). shotcheck 0 PASS / 30 FAIL, every shot "no change from the plate": the camera's relative /tp
  was ~-4.3 from the centre reference, 0.3 under the pit bottom (inside the granite), so the spawn 1.1 over its feet put each
  animal inside the sand top (chat shows every spawn succeeded). Fixed in 45217f76 (feet ~-3.8, spawns 0.3 over the floor).
  Not re-run for the baseline: the queue is long and the baseline's in-game look is round 1's fauna-smallrodents-3, which the
  baseline scores below use.
- stylecheck entity (vd): hoary adult 17.0, hoary pup 15.7, yellow-bellied adult 15.5, yellow-bellied pup 18.1, pika adult 5.0,
  pika pup 11.4; marmot density 0.91 (below vanilla's 0.92 band), hoary pup loc 337 (over the band: noisy).

### Self-scores, baseline (offline; In context from round 1's in-game shots, fauna-smallrodents-3), weakest first

| Asset | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| Pika adult | 2.5 | 3.5 | 3 | 3 | 2 | 3 | 3 | 3 | A small hare: long two-box body, the hare's long muzzle and white nose box; the ears (the pika's mark) are 0.04 edge-on stubs, invisible from the side. |
| Hoary marmot adult | 2.5 | 3 | 2.5 | 3 | 2.5 | 3 | 3 | 3 | 1.24 m long and flat (real 0.75), long hare head, a straight 0.42 brick tail, legs mid-stride: reads as a ferret or badger. Round 1 holds: the silver neck box, brown rump box, black head box and white muzzle box meet at box seams; no grizzle, the silver is a pale flat panel. |
| Yellow-bellied marmot adult | 2.5 | 3 | 2.5 | 3 | 2.5 | 3 | 3 | 3 | Same rig; brown with a white muzzle box; the yellow only on the down faces; no pale bar between the eyes. |
| Marmot pups (both) | 2.5 | 3 | 2.5 | 2.5 | 2.5 | 3 | 3 | 3 | Hare kit proportions, 0.6 m (twice a pup at emergence), the adult's hard fields at 1 px per voxel (hoary pup loc 337, noisy). |
| Pika pup | 2.5 | 3.5 | 3 | 3 | 2 | 3 | 3 | 3 | Hare kit with stub ears; flat (std 16). |

Animation (all): the hare's set (hop walk, crouched sit) on non-hopping animals: 3.

## Batch 1 (offline)

Sheets: reference/photos/graphics/smallrodents/r2/batch1/ (`_contact.png`, same layout as before/).

1. Marmots rebuilt on vanilla's raccoon (smallrodent_shape.py `marmot_adult`, `marmot_baby`, helper `_raccoon`): a low plantigrade
   body, a two-part bushy tail, and the raccoon's sit, which is the marmot's upright sentinel pose on the haunches. Re-proportioned:
   a short deep chest and a taller wider rump (the domed back's high point), a short thick neck carrying the head up at the back's
   line, a round high-browed head with a short blunt muzzle, small round ears, short stout legs planted straight, a bushy tail a
   third of the body held low. The raccoon's cheek-ruff planes lose their faces (elements kept for the animations); the hare's
   `dig` and `longdig` (the entity's idle tasks) are copies of the raccoon's `eat` and `gather`. 22 elements (raccoon's), was 18.
2. Sizes by type (entity sizeByType): hoary 0.85 (0.84 m), yellow-bellied 0.78; pups 0.6 / 0.56; pika 0.34, pika pup 0.36.
   Hitboxes and eye heights fitted (marmot 0.6 x 0.4, was 0.72 x 0.45; pika 0.26 x 0.2, was 0.34 x 0.24; pups likewise).
3. Skins painted on the model (make_smallrodent.py `marmot_painter`, `pika_painter`, through equid_paint.paint on a fresh uv
   atlas, 2 texels per voxel, no face rotations, so the game's 90/270 uv turn cannot bite): every texel knows its place on the
   animal, so the colour fields run across box seams and meet over a dithered blend 1-3 voxels wide instead of at box edges.
   - Hoary: grizzled grey back, the pale silver mantle over neck and shoulders fading back into a darker rear and rusty
     haunches, grey-buff belly, dark cap and face, pale grey muzzle and cheeks, a pale bar between the eyes, near-black feet,
     rusty-brown tail darkening to the tip.
   - Yellow-bellied: grizzled brown back, buff neck patches, yellow-orange belly and chest (shows in the sit), rusty haunches,
     dark brown face with the pale bar between the eyes, grey-white muzzle.
   - Grizzle: light-tipped (x1.15) and dark (x0.82) guard-hair texels over vanilla's stepped strand grain, softer on muzzle and feet.
   - Eyes: one voxel, dark, with a dull catch-light texel.
4. Pika (still on the hare, which is a lagomorph like the pika): big round ears standing up from the back of the crown, turned
   38 degrees out (2.2 x 2.3 voxels, dark with a pale rim, the top corners transparent so they read round), a shorter rounder body,
   a bigger head set on it (neck 0.55), a short muzzle, the nose tucked in; warm tawny head and shoulders into a greyer back and
   rump, buff belly, pale feet, no tail.
5. stylecheck entity, batch 1 (run on the scratch output): every number inside vanilla's bands for all five marmot and pika
   adult skins (baseline: 5 outside); vd hoary adult 17.0 > 13.9, hoary pup 15.7 > 16.5, yellow-bellied adult 15.5 > 14.8,
   yellow-bellied pup 18.1 > 16.8, pika 5.0 > 12.8, pika pup 11.4 > 12.7 (flat 0.49, just over the band). Highlights brought down
   toward vanilla's median (hoary p98 207 > 189; vanilla median 155); the grizzle steps softened (x1.10 / x0.87). The higher
   flat (0.36-0.49 vs vanilla's median 0.17) is mostly the atlas's bled 2-texel gutters (pairs of equal texels between faces),
   which the game never shows; the pika's vd rose because its old skin was vanilla's own hare texture recoloured.
6. Scenario (e1a7be06): the shot template's plate pattern on open plots; the camera stands in a one-block pit so these small
   animals are seen nearly level (eye about 0.7 over the floor); side, three-quarter front, front and sitting (the `sit` idle task
   started by `/entity cmd .. starttask sit`, its new id) for the adults; side and three-quarter for the pups; dusk side and
   three-quarter for the adults; the vanilla hare for scale.

### Self-scores, batch 1 (offline only), weakest first

| Asset | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| Pika pup | 3 | 3.5 | 3.5 | 3.5 | 3 | 3 | 3 | ? | Round ears now there; tiny (0.13 m), detail below what reads at range. |
| Pika adult | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3 | 3 | ? | Round egg with round pale-rimmed ears and a warm head; the head still a box with a small muzzle chip from the front; the hare's hop animations. |
| Marmot pups | 3.5 | 3.5 | 3.5 | 3.5 | 3 | 3.5 | 3.5 | ? | Stout raccoon kit, upright sit; the face a little busy at this size. |
| Yellow-bellied marmot | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | ? | Heavy low rodent, yellow chest in the sit; the head front a flat box face. |
| Hoary marmot | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | ? | Domed low body, silver front into a dark rusty rear with soft dithered edges, grizzled; upright sentinel sit. The rump still reads as one big box in the three-quarter view. |

In context: not graded until the in-game run.

## Batch 2 (offline; weakest first: the pika, then the pups, then the marmot heads)

Sheet: reference/photos/graphics/smallrodents/r2/batch2/ (`_contact.png`, same layout as batch 1).

1. Pika rebuilt on vanilla's raccoon kit (`_pika_on_kit` in smallrodent_shape.py; the hare-built one stays as `_pika_hare_adult`
   / `_pika_hare_baby`). The hare's long hind legs, crouch and hop read as a small rabbit at any proportions; the kit is a
   compact short-legged body to start from. Body and rump the same height (an egg, no hare hump), a big round head set straight
   in front of the shoulders on a short collar of a neck, a short rounded muzzle with the nose leather on its tip and the chin
   under it, no tail (the raccoon's folded to a stub inside the rump), legs and feet shortened into the fur. The ears are round
   discs flat to the side and turned to open forward and out (ry 40), so the side view shows the round back of the ear and the
   front view the dark inside with the pale rim; the rim now runs over the top and the upper sides only (it striped the
   narrow ears before), the ear colour a warm dark brown.
2. Pika sizes from the new shape (0.45 long at size 1): adult 0.46 (0.21 m long, 0.13 m high; real 0.16-0.22), pup 0.3
   (0.14 m). Hitbox 0.22 x 0.15, eye height 0.11.
3. Marmot pups: the head carried up over the shoulders (the neck raised 0.9 and turned up 34 degrees, the head levelled), a
   shorter, higher, wider rump (an egg, not the long low kit), the chin tucked under the muzzle.
4. Adult marmots: the neck raised 0.9 so the head sits over the shoulders (from the front it had sunk into them, a face
   flush with the chest).
5. The raccoon neck's two end faces added (vanilla leaves them off, buried in chest and head): with the head carried higher the
   open rear end of the neck showed its inside as pale shards over the shoulders.
6. stylecheck entity, batch 2 (scratch output): every number inside vanilla's bands. vd: hoary 13.8, hoary pup 16.0,
   yellow-bellied 14.6, yellow-bellied pup 15.5, pika 14.0, pika pup 13.8 (flat 0.40, was 0.49 over the band).
7. Checks: validate.py no marmot/pika findings; assetcheck all rodent textures OK.

### Self-scores, batch 2 (offline only), weakest first

| Asset | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| Pika pup | 3.5 | 3.5 | 3.5 | 3.5 | 3 | 3.5 | 3.5 | ? | The adult's shape at 0.14 m with a slightly bigger head and ears; detail is below what reads at that size. |
| Pika adult | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | ? | A round brown egg with round dark ears rimmed pale, no rabbit left in it; the face from the front is still a flat box with a nose chip; the raccoon's sit is more upright than a pika's hunch. |
| Marmot pups | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | ? | Head up over a round body; reads as a small marmot, not a weasel. |
| Yellow-bellied marmot | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | ? | Head over the shoulders; yellow chest in the sit. |
| Hoary marmot | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | ? | Head over the shoulders, neck closed; the rump still one big box from three-quarter. |

In context: not graded until the in-game run.

## Batch 3 (offline): the fauna defect checklist (FAUNA-2026-12-14.md, "Methodology review 1")

Every view of the six animals checked against the eight items, against the vanilla raccoon and hare in the same crop.
Sheet: reference/photos/graphics/smallrodents/r2/batch3/.

| # | Item | Finding | Done |
|---|---|---|---|
| 1 | Stacked segments | Marmot chest and rump read as two square boxes with a step on the back; pika and pup rumps square in section | A bevel strip (`_ridge`) along the top of the rump (all four shapes) and the marmot's shoulders, the box top lowered under it so the profile keeps its height |
| 2 | Box heads | 2 x 2 black eyes; the marmot muzzle a small pale box hanging off a cube head; the pika's a chip | Eyes a one-texel-wide, two-high dark core with the texel before and after it darkened (rim). Muzzles widened and deepened so the head steps down to them (marmot 2.3 wide on a 3.5 head, was 1.9; pup 1.6 on 2.5, was 1.1; pika 1.8 on 2.9, was 1.3), the nose on the upper front. The marmot muzzle's upper sides now cheek-grizzle, pale only towards the lips and round the nose |
| 3 | Hard pale fields | Hoary mantle, face bar and belly already blended with jittered smoothsteps (one dithered row or more); the muzzle box was the hard pale field | Muzzle, as in 2 |
| 4 | Flat fur | stylecheck flat 0.33-0.43 against the raccoon's 0.17 | Measured on the painted texels only (before the 2-texel gutter bleed): marmot 0.14, pika 0.15, i.e. vanilla's density; the rest is the bled gutters, which the game never shows. No change |
| 5 | Pencil legs, post feet | Marmot legs 1.9-2.6 thick, dark feet (real: the hoary's black feet); pika legs in the fur | None needed |
| 6 | Tail mass | Marmot tail a third of the body, bushy two-part; the pika has no visible tail | None needed |
| 7 | Painted straps | None on these animals | - |
| 8 | Juveniles as scaled adults | Marmot pups on the raccoon kit (big head, short legs) with the head up since batch 2; the pika pup was the adult at k 1.08 | Pika pup head and ears at k 1.15 on the same body |

stylecheck entity, batch 3: every number in band; vd hoary 14.4, hoary pup 16.3, yellow-bellied 14.6, yellow-bellied pup 15.5,
pika 13.3, pika pup 14.0. validate.py: no marmot or pika findings; assetcheck: rodent textures OK (its non-OK rodent lines are
the beaver, ground squirrel and mountain beaver, new-rodents' files).

### Self-scores, batch 3 (offline, against the vanilla raccoon and hare in the same crop), weakest first

These are a point lower than batch 2's on purpose: the coordinator's in-game grades have run about a point under self-scores.

| Asset | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| Pika pup | 3 | 3 | 3 | 3 | 2.5 | 3 | 3 | ? | Round head and ears read; at 0.14 m everything under the ears is a brown lump. |
| Pika adult | 3 | 3 | 3 | 3 | 3 | 3 | 3 | ? | A round brown animal with round rimmed ears; next to the raccoon its head is still a plain box from the front, the sit too upright for a pika. |
| Marmot pups | 3 | 3 | 3 | 3 | 3 | 3 | 3 | ? | Head up on a round body; the face's dark cap and pale band busy at this size. |
| Yellow-bellied marmot | 3.5 | 3 | 3 | 3 | 3 | 3 | 3 | ? | Reads as a heavy low rodent; less finished than the raccoon's face and tail. |
| Hoary marmot | 3.5 | 3 | 3 | 3 | 3 | 3 | 3 | ? | Silver front into rusty rear reads; the muzzle a broad step now, the eye small; rump still a large box with a strip on it. |

In context: not graded until the in-game run.

## Batch 4 (offline): checklist items 9 and 10, own painter, Rig notes (FAUNA brief commit 146c6624)

Sheet: reference/photos/graphics/smallrodents/r2/batch4/. Written to the tree after run 20261215-020954-16434 (batches 1-3)
had logged "Build succeeded", so that run shows batch 3 and the next run shows batch 4.

1. Item 10, brick cross-sections: batch 3's thin bevel strips (which the brief now says made tilted segments worse) replaced by
   vanilla's bear and wolf build (`_cap`): the rump and chest boxes of every marmot and pika come down by a quarter of their
   height and a cap inset a sixth of the width on each side rides the same segment, so the trunk reads as a loaf from the
   front and three-quarter views. The chest already narrows to the neck (marmot neck 3.5 wide on a 4.6 chest, rump 6.1).
   A marmot is a wide, flat-backed animal, wider than deep, so no width:depth change.
2. Item 9: tools/clientrig/shapecheck.py clean on all four shapes (the raccoon's animations, unchanged).
3. equid_paint copied to tools/assets/fauna/smallrodent_paint.py (with make_pinniped's FACE_DEF copied in), so qa-horse's and
   qa-pinnipeds' changes no longer move these skins; nothing of mine imports either file now.
4. Scenario, Rig notes: the start tp hovers at 3.5 (was 2, which can fire ClearArrival after the plot-1 levelling), and a
   throwaway warm-up animal is spawned on plot 1 before its first pose (the first spawn of a run often never shows). The plate
   camera keeps the pit pattern (camera feet 0.2 over the pit bottom, spawns 0.3 over the floor; fixed in 45217f76).
5. stylecheck entity: every number in band; vd hoary 14.2, hoary pup 16.2, yellow-bellied 13.3, yellow-bellied pup 14.6,
   pika 13.8, pika pup 14.0.

Self-scores stay at batch 3's (offline cannot judge the front views the caps are for; the in-game crops decide).

## In game: run 20261215-020954-16434 (batches 1-3)

Output reference/photos/graphics/smallrodents/r2-game-2/20261215-020954-16434-fauna-smallrodents/; crops in grade/ (gradesheet
--prev against the empty baseline run 40189). shotcheck 24 PASS / 6 FAIL: too small (yellow-bellied pup 34front 2.7%, pika
dusk 34front 3.0%, pika pup 34front 2.5% and dusk side 2.2%), off-centre (yellow-bellied dusk side: the animal at the left
edge), missing (pika dusk side: 19:40 too dark to find a brown pika on the sand). Every subject sat low in the frame. The spawn
yaw is random, so the "front" shots are mostly profiles.

Graded against the vanilla hare in the same run and crop (the hare reads 4.5: shaped head, bevelled body, clear eye):

| Asset | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Evidence (grade/ crop) |
|---|---|---|---|---|---|---|---|---|---|
| Pika pup | 2.5 | 3 | 3 | 3 | 2 | 2 | 3 | 2.5 | rodents-07-pika-pup-side: a brown brick with a box head; the ears thin plates; the eye a black slit. |
| Pika adult | 2.5 | 3 | 3 | 3 | 2 | 2 | 3 | 2.5 | rodents-06-pika-34front, -front: square head with a pale square muzzle patch, ears read as horns or plates, not round; the 1x2 eye reads as a slit; brick torso with the strip on top. |
| Marmot pups | 2.5 | 3 | 3 | 3 | 2.5 | 2.5 | 3 | 3 | rodents-05-...-pup-34front: cube head, white square muzzle with a dark nose square; brick body. |
| Yellow-bellied marmot | 2.5 | 3 | 3 | 3 | 2.5 | 2.5 | 3 | 3 | rodents-04-...-34front, -sit: yellow chest and haunch read; cube head, pale muzzle box, brick torso with steps. |
| Hoary marmot | 2.5 | 3 | 3 | 3 | 2.5 | 2.5 | 3 | 3 | rodents-02-...-34front, -side: silver front into rusty rear reads, but as a grey sheep-like brick; cube head with a pale muzzle box. |

Against the baseline (round 1: marmots' weakest 2.5, pika 2), the weakest lines have not moved: the paint improved, the shapes
did not. Batch 4 (caps) is not in this run.

## Dedicated shapes (after run 16434; the raccoon and kit rigs had stalled)

`smallrodent_shape.py`: `_marmot_spec` / `_pika_spec` set every box in absolute rest-pose coordinates (nose to -x, feet on y 0,
centred on z 8, no rest rotation but the tail and ears) and `_build` writes them into vanilla's raccoon (marmot) and raccoon-kit
(marmot pup, pika) skeletons by element name, so the raccoon's animations still drive them; new boxes ride a named element as
children (chest cap, breast, rump cap, rump round, crown, pika ear top and foot plates). The public functions keep their names
and signatures (`marmot_adult`, `marmot_baby`, `pika_adult`, `pika_baby`); the earlier builds stay as `_marmot_raccoon_*`,
`_pika_kit_*`, `_pika_hare_*`, `_marmot_hare_adult`, with `_base`, `_ears`, `_rodent_legs`, `_low`, `_cap` for new-rodents.

Ratios as multiples of the shoulder height H (ground to the top of the chest), photos hoarymarmot-walk-1 (side) and -front-1,
pika-side-1 and -front-1, measured on a 10 % grid:

| | Hoary marmot, photo | Marmot, ours | Marmot pup, ours | Pika, photo | Pika, ours |
|---|---|---|---|---|---|
| Body length (chest front to rump, no head or tail) | 1.35-1.9 (bunched in walk-1; 2.1 from head-body 0.5 m at H 0.18) | 1.8 | 1.65 | 1.1 | 1.2 |
| Body depth (back to belly) | 0.65 | 0.72 chest, 0.8 rump | 0.72 | 0.8 (an egg) | 0.85 |
| Body width | about 1 (front-1, fur fluffed) | 0.87 chest, 1.0 rump | 0.85, 0.98 | 0.9-1.0 | 0.98 |
| Head length (with muzzle) | 0.5 | 0.64 | 0.70 (bigger head) | 0.4 | 0.7 (merged into the front) |
| Head width : height | about 1.7 with the cheeks | 1.7 with the cheeks | 1.6 | 1.8 | 1.2 |
| Ear | 0.1, round, low | 0.13 | 0.16 | 0.21 diameter, round | 0.46 (twice the photo, on purpose: the ear is the pika's mark at 0.2 m) |
| Leg (ground to belly) | 0.4 | 0.28 (planted, short) | 0.28 | in the fur | in the fur |
| Tail | 1.0, bushy, low | 1.1, droops | 0.8 | none visible | none |

Sizes from the new shapes: hoary 0.56 (0.78 m nose to tail tip), yellow-bellied 0.49 (0.68 m), pups 0.39 / 0.36 (0.38 / 0.35 m),
pika 0.3 (about 0.19 m), pika pup 0.22 (0.13 m). Hitboxes 0.5 x 0.3 (marmot), 0.3 x 0.2 (pup), 0.22 x 0.15 (pika), 0.14 x 0.1.

Paint changes with the shapes: eyes a 2 x 2 dark core with one catch-light texel and a darkened one-texel rim (marmot and pika);
the marmot muzzle a warm off-white (hoary 200,192,176; yellow-bellied 198,188,166) only on its lower half and round the nose,
the edge to the grizzled upper muzzle ragged by a texel or two; nose leather 0.9 units wide (2 texels). Pika ears: dark plates
with a pale rim down the sides of the middle plate and a pale top plate.

The raccoon's sit (body tipped up, forepaws off the ground) reads as the marmot's upright alarm pose on the new shape (sheet
column "ours sitting"), so no new pose was written. Scenario: spawn and AI removal in one `cmdseq 100` step (the animal keeps its
spawn facing, south), the front camera due south.

Offline sheet: reference/photos/graphics/smallrodents/r2/dedicated1/ (ours idle, ours sitting, the vanilla hare and raccoon at the
same px/block, a photo). shapecheck clean; stylecheck every number in band (vd hoary 14.9, hoary pup 16.9, yellow-bellied 15.3,
yellow-bellied pup 18.3, pika 13.7, pika pup 13.6).

## In game: run 20261215-032331-33845 (dedicated shapes)

Output reference/photos/graphics/smallrodents/r2-game-3/20261215-032331-33845-fauna-smallrodents/, grade/ (gradesheet --prev
16434). shotcheck 25 PASS / 5 FAIL: hare side missing (first real spawn of the run, after the warm-up), yellow-bellied
three-quarter too small (2.8 %) day and dusk, two dusk sides missing (too dark). Facing fix confirmed: the front shots face the
camera. The sit is upright enough (the 15 degree worry didn't show).

Coordinator's grades (my read agrees within a quarter): hoary 3.6, yellow-bellied 3.5, pups 3.25-3.5, pika 3.25 (were 2.5 / 2).
My weakest lines: hoary and yellow-bellied Craft 3.25 (helmet crown, stepped back), Detail 3.25 (plank tail); pika Silhouette
3.25 (box corners), Detail 3 (small eye, pale nose), Craft 3 (hood in the sit).

## Batch 5 (offline; the coordinator's five fixes after run 33845)

1. Marmot helmet: the crown box is gone; the dark crown and eye patch are paint on the one head box, the pale band across the
   face below the eyes; the cheek pads are painted the face's side colour (no dark ledge round the head).
2. Marmot tail: round in section, 2.1 x 2.1 at the root (pup 1.6) tapering in three boxes (tail, tail end, a new tail tip at
   0.55) to a darker tip, held low (rz -18) with a slight upward curve (+10, +8); darker colours (hoary 100,78,60 to 56,46,40;
   yellow-bellied 116,82,56 to 70,52,40).
3. Marmot back: rump top level with the chest, the two caps the same height and width and flush, the rump cap ending 1.3 short of
   the back edge. (One long cap on the chest was tried first: in the sit the abdomen bends away and the cap stood out as a
   plank over the back; so one cap per segment.)
4. Pika: the top front and rear corners cut back a texel (body starts 0.5 behind a lower breast slab; rump ends in a lower
   slab), the head seated 0.6 lower into the front, ears at 1.5x life (0.32 of the shoulder height; the pale rim and pale top
   plate kept), the cheek boxes faceless (with the crown box they framed the face as a hood in the sit), the crown box gone.
5. Pika face: eye core three texels wide and two high, a catch-light and a darkened rim; the nose tip dark (52,40,36).

Scenario: dusk dropped (DUSK = False; too dark to grade); the yellow-bellied lens 26 to 23; the run's first shot waits 2.5 s after
its spawn (the hare yardstick was missing). 40 shots.

Checks: shapecheck clean; validate no marmot or pika findings; stylecheck every number in band (vd hoary 14.9, hoary pup 16.8,
yellow-bellied 15.4, yellow-bellied pup 18.2, pika 12.2, pika pup 11.7). Sheet reference/photos/graphics/smallrodents/r2/dedicated2/.

## In game: run 20261215-050407-61930 (batch 5)

Output reference/photos/graphics/smallrodents/r2-game-4/20261215-050407-61930-fauna-smallrodents/, grade/ (gradesheet --prev
33845). shotcheck 17 PASS / 3 FAIL: hoary side and pika side missing (chat: both spawned and lost their AI; each is the first
spawn of a new shape in the run, which the client shows late), pika pup three-quarter off-centre at the frame edge. The hare,
which waited 2.5 s this time, passed. Fix (scenario only, committed with this note): every plot's first pose waits 2.5 s.

My read (the coordinator grades): hoary 3.6-3.75 (back one line now, tail tapers, the mask paint still a dark visor band across
the face front); yellow-bellied 3.6; pups 3.5; pika 3.25: the eye is now too big (the three-texel core with its darkened rim
reads as a black goggle in the side and sit shots), and from the front the ear plates show their edges, like horns.

Coordinator's grades (run 61930): hoary about 3.75 (helmet gone, sit excellent, tail better but flat from the side at the root);
yellow-bellied about 3.6 (face right; at three-quarter front the top cap reads as a lid with a lit ledge each side); pika about
3.4 (ears and face read; the back shows stacked tiers: breast slab, body, rump slab). Stray scenery: large tan objects on the
yellow-bellied plots' horizon (lane 1's world, likely another run's leftovers such as whale corpses); not ours, no effect on grades.

## Batch 6 (offline, not yet queued)

- Ledges painted as side (the brief's ledge colour, 074f80a7): every up-face texel outside a box's caps' footprint, and the whole
  top of the corner slabs (breast, rump round), at LEDGE_K 0.74 (`_ledge` in make_smallrodent.py; caps found as the box's
  children named "... cap", in its own frame).
- Pika back one line: body and abdomen the same height, chest and rump caps the same height and width meeting flush (they were
  0.3 apart over trunks 0.3 apart, the tiers at three-quarter front); breast and rump slabs a half-unit under the back.
- Marmot tail: a cap along the root's top (child of "tail", a sixth in each side), so the root is round in section from the side.
- Scenario: the brief's freeze (4ae77a47): spawn and AI off with the camera at `/rw tp ... 25` over the centre (spawn ~-24.4:
  /rw tp adds the integer height, so 25 is 22 over the plate's 3.5), the camera brought back the plate's way; `/time set 11:00`
  and `/time stop` before every pose.
- Checks: shapecheck clean (with d295a38e's triplet rule), scenariocheck 21 spawns 0 unknown, validate no marmot/pika findings,
  stylecheck vd hoary 14.8, hoary pup 16.7, yb 15.6, yb pup 18.7, pika 13.5, pika pup 12.7. Sheet r2/dedicated3/.
- Pika eye (coordinator): a 2 x 2 dark core with one catch-light texel, its one-texel socket at 0.88 (was a three-wide core in a
  0.7 ring: a goggle). stylecheck vd pika 13.4, pup 12.7.
- First spawn of each plot waits 4 s (empty first-side frames in 61930).
- Watch: in the sit the chest cap's darkened ledges face backwards and read a touch more as a separate strip offline.

## In game: run 20261215-062535-45512 (batch 6)

Coordinator's grades: hoary about 3.75 (flat), yellow-bellied about 3.6 (flat; the sit a sack with a small head), pika about 3.5
(+0.1; the eye no longer a goggle), pups about 3.5. The 4 s first-spawn wait worked. Under 0.25 over two runs, so per methodology
review 4 (727dccaa) batch 7 is the shared-fault pass.

## Batch 7 (shared faults)

- Wedge heads on all six (new-rodents' `_wedge` idea, built in the absolute spec): the skull box stops CROWN_H (0.45) under the
  crown's top; a "crown" child narrower by 0.3 a side over the back 0.7 of the head; the cheek boxes 0.4 wider a side over the
  back-lower half (0.55 of the height); the marmot muzzle's top a voxel under the forehead (the pika's already 1.2 under). The
  crown counts as a cap for the ledge paint. Pika cheeks have faces again (they start half the head back: no hood).
- Marmot ears from the front photos (hoarymarmot-front-1, ybmarmot-front-1): a quarter of the crown-to-chin height (0.7 adult and
  pup, was 0.9 / 0.85), the top level with the crown, straddling the crown's side edge. Pika ears moved to straddle the crown edge.
- Pika back: caps dropped, body and abdomen one top (0.4 higher to keep the outline), the top's two outer rows a side and the
  egg's front and back end rows painted at LEDGE_K.
- Yellow-bellied: its own shape (marmot-yellowbellied-adult.json, shapeByType "*-yellowbellied-*" first): head 1.1x, and in the
  sit the chest 8 degrees forward with head and rump compensated (the upright photos lean forward over the forepaws).
- Checks: shapecheck clean, densitycheck rodent 0 findings, stylecheck vd hoary 14.5, hoary pup 16.1, yb 15.9, yb pup 17.5,
  pika 12.9, pika pup 12.2.

## In game: run 20261215-074353-24590 (batch 7)

Coordinator's grades: hoary 3.7 (the side view now visible, showing slabs), yellow-bellied 3.6, pika 3.4 (worse: the crown a
helmet, ears upright pegs with pale caps, the body a cube), pups 3.5. shotcheck 18/20 (pika-front and pika-pup-34front empty).
Worked: the marmot wedge from the front, the marmot ears low on the head sides.

## Batch 8 (methodology review 5)

Measured ratios (review 5: the photo and number beside the value used):

| What | Photo | Photo ratio | Ours before | Used |
|---|---|---|---|---|
| Marmot head length / nose-to-rump | hoarymarmot-side-1.jpg: 122 of 372 px | 0.33 (hunched) | 0.27 | head 1.2x: 0.31 |
| Pika ear height / head height | pika-front-1.jpg: 63 of 145 px; pika-side-1.jpg: 40 of 80 | 0.43, 0.50 | ~0.54 (edge-on) | 0.50 (EAR_K) |
| Pika ear width / height | pika-front-1.jpg: 55 / 63 | 0.87 | 1.6 | 1.14 (4 texels: 1 rim + 2 dark + 1 rim, the grid's minimum) |

- Overlay: hoary side render (flat silhouette) on hoarymarmot-side-1.jpg (flipped), scaled to the same nose-to-rump length:
  with head 1.2x the head length and height match the photo; the photo's animal is hunched, so its back stands higher than our
  walking pose (not changed).
- Marmots: caps one texel (0.5) proud, was 0.86; haunches folded inside the rump (were 0.25 proud); the trunk painted as volume
  (`_volume`): sides ramp -12% at the belly to +8% at the back, every trunk top at LEDGE_K x 1.08 with a lighter three-texel
  midline, undersides 0.9. Crown tops painted at LEDGE_K. Head 1.2x on hoary and yellow-bellied (pups unchanged).
- Pika: crown a texel high, inset on every side (sides 0.5, back 0.5, front 0.3 of the head); one inset tier on the trunk (per
  segment, flush, 0.5 high, 0.6 in a side, inset front and back), the same volume paint; ears discs as wide as tall turned
  58 degrees forward, a one-texel pale rim on the disc faces only, the dark inner, the edges in ear fur (no pale cap).
- Scenario: the stoptask freeze (lagomorphs' list: wander, fleeentity, stayclosetoentity, seekfoodandeat, getoutofwater, then
  rmbh taskai or the sit, then stopanim walk/run/sniff/dig/longdig; cmdseq 40, camera 25 up) and 3 s after every camera drop.
  scenariocheck estimate 17 min.
- Checks: shapecheck clean, densitycheck rodent 0, stylecheck vd hoary 14.8, hoary pup 15.9, yb 15.4, yb pup 16.8, pika 12.3,
  pika pup 12.2.

## In game: run 20261215-090241-51159 (batch 8)

Coordinator's grades: hoary 3.75 (lower crown, painted trunk volume: the flank reads round), yellow-bellied 3.6, pika 3.4, pups
3.45. shotcheck 16/20 (hare side, hoary front, pika three-quarter and side empty); 30 queue minutes.

## Batch 9

| What | Photo | Photo ratio | Ours before | Used |
|---|---|---|---|---|
| Pika sitting hip / chest width | pika-other-2.jpg (sitting, three-quarter): hip 295 px, chest 280 | 1.05 | 5.8 / 5.2 (1.12) | 5.8 / 5.6 (1.04) |

- Marmot pups: the eye one texel at 0.55 of the face ground, no black, no rim or catch-light (review 5); the mask a soft dark
  brown (the cap mixed 0.45 toward (118, 98, 80)).
- Pika sit: chest 0.2 narrower than the rump (was 0.6), so the upright chest meets the haunch with no ledge; the top's outer
  texel each side at 0.92 (rule 5 rims) on body and rump.
- All trunks: a 1-texel darker rim (0.9) behind the shoulder and before the haunch on the flanks. The yellow-bellied belly fades
  into the flank over about three texels (smoothstep 0.42-0.05 of the trunk height, was 0.32-0.08).
- Marmot adults (hoary and yellow-bellied share the build): the muzzle a texel under the forehead (was a voxel), a texel in at
  each side (was 0.8), 1.0 long before the 1.2 head scale (was 1.3); the eye up to 0.78 of the skull box over it.
- Scenario: the far freeze on every animal (as before) now ends by teleporting the frozen animal back onto the spot (`/tp
  e[type=...] ~ ~-24.4 ~` from the camera 25 up); the camera stays fixed (`look`) so the plate lines up, rather than orbit or
  lookat (WORKFLOW step 2). Drop wait back to 0.6 s (Rig notes, run 24794). Estimated rig time 19 min.
- Checks: shapecheck clean, densitycheck rodent 0, stylecheck vd hoary 15.0, hoary pup 15.8, yb 15.7, yb pup 17.0, pika 12.3,
  pika pup 12.2.

## Notes

- The session scratchpad is shared by every fauna agent (another agent's beaver and ground-squirrel files appeared in a scratch
  folder of mine); my scratch work is under scratchpad/qa-smallrodents/.
