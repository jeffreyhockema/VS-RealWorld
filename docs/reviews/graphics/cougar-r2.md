# Graphics push: cougar, round 2 (quality pass)

Agent qa-cougar, fauna push of 2026-12-14 (docs/reviews/graphics/FAUNA-2026-12-14.md). Subject: our cougar, adult male and
female (size 0.8 / 0.72) and kitten. Felinae has no cougar, so ours is the only one players get. Round 1 history: mammals-r1.md
batches 10-18 (accepted at 4.5 in run 10077 on a side and a three-quarter shot only).

Generators: tools/assets/fauna/make_cougar.py (skins, entities, scenario), cougar_shape.py (shapes),
make_coyote_cougar_lib.py (shared helpers, now with the 3D painter). Scenario: tools/clientrig/scenarios/fauna-cougar.yaml
(`make_cougar.py scenario`; the shot template's plate pattern on open plots: wolf yardstick side and three-quarter, male side,
three-quarter, front, rear and walking, female side and three-quarter, kitten side and three-quarter, then at 18:45 the wolf
and the male side by side and the male three-quarter).

## Reference photos

18 Wikimedia Commons photos in reference/photos/graphics/cougar/photos/ (untracked; sources.txt has URL, author and licence for
each): side-on walking (3), side crouched in snow, side stalking (2), standing side-on (NPS P-13), three-quarter front (3),
front (3), rear three-quarter (2), kitten front walking, kitten face, kitten sitting.

## Real against ours: proportions

Method as equids-r1.md: pixel coordinates read off a 50 px grid on side-on photos, every length a fraction of the withers'
height (WH, withers to the ground under the forefoot). No clean standing broadside photo is openly licensed, so the three
photos are walking cats; a walking cat carries its shoulders lower (WH reads short, so body and chest read long), so the
literature figures are listed too (shoulder 0.6-0.9 m, head and body 1.0-1.96 m, tail 0.6-0.95 m, about 0.6 of head and body).
Ours: tools rest pose, measured on the shape's boxes (Chest top = withers, paws = ground).

| Ratio (of WH) | Rail walk (Memphis) | Zoo walk | ODFW walk | Literature | Ours before (HEAD) | Ours batch 1 |
|---|---|---|---|---|---|---|
| Chest depth (withers to brisket) | 0.48 | 0.55 | 0.51 | about 0.5 | 0.53 | 0.53 |
| Leg (brisket to ground) | 0.50 | 0.42 (crouched) | n/a | about 0.5 | 0.47 | 0.47 |
| Body (point of shoulder to buttock) | 1.45 | 1.72 | 1.64 | about 1.35 (head and body 1.86 less head and neck) | 1.37 | 1.37 |
| Head and body (nose to buttock) | n/a | 2.0 | 1.95 | 1.86 | 1.81 | 1.94 |
| Head (nose to back of skull) | 0.42 (turned to camera) | 0.35 | 0.30 (angled away) | 0.33-0.36 | 0.40 (snout drooping 50 degrees) | 0.40 (level, muzzle included) |
| Hip height | 0.92 (stance shoulder high) | 1.09 | 1.05 | slightly over 1 | 1.02 | 1.04 |
| Tail (along the chain) | n/a | hidden | curled | 1.1-1.3 | 1.43 | 1.23 |
| Forearm, front to back | 0.18 | 0.17 | 0.18 | | 0.15 | 0.18 |
| Forepaw length | 0.20 | 0.19 | | | 0.13 | 0.17 |
| Thigh depth at the stifle | 0.38 | 0.36 | | | 0.27 | 0.34 |

Reading: the trunk proportions (chest, leg, body length, hips) were already right; what read wrong was the head (a wolf head with
the muzzle hanging 50 degrees down and no neck showing), thin wolf legs with small paws, and a tail 15 % long.

## Baseline grade (before this round)

Evidence: the offline sheet (reference/photos/graphics/cougar/r2/sheet-adult-b1.png, sheet-adult-fr-b1.png,
sheet-kitten-b1.png, column "before (HEAD)"; vanilla wolf and wolf pup at the same scale) and the last in-game shots of the
adult (run 10077: graphics/mammals/r1-game-mammals-open-4/.../grade/mammals-03-cougar-*.png). The fresh baseline run
(fauna-cougar, request 20261214-231500-30750, out reference/photos/graphics/cougar/r2-game-1) was queued behind four other
requests; see "In game" below.

Adult, weakest first:

| Line | Score | Evidence |
|---|---|---|
| Detail and identity | 3 | Front: a flat box face with a big dark nose block, no white muzzle or black whisker marks readable, ears two tiny bumps; a pale chip (the wolf's throat ruff) floats under the throat. |
| Value and contrast | 3 | The luminance recolour carries the wolf's blotches as soft patches; no clear dorsal to belly structure, flat mid-tone flanks. |
| Silhouette | 3.5 | Long low trunk right, but a small block head hung nose-down from the chest with no neck, thin stick legs and small paws; reads as a generic quadruped more than a cat. |
| Pixel style | 3.5 | Densified nets show a patchwork of stretched and fresh texels; soft gradients (stylecheck: dens 1.04, just outside vanilla's band). |
| Model craft | 3.5 | The floating throat chip, the upper arms sticking 0.5 out of the breast as wedges, 90/270 uv rotations on most faces (the game turns them the other way from the offline renderer). |
| Palette fit | 4 | Warm tawny in game after batch 17, inside the band; a little grey at noon. |
| Animation | 4 | The wolf's set: walk and run read; no stalk (prey seeking plays Canter/Run); the head and jaw follow fine. |
| In context | 4 | Accepted in game at noon (run 10077); never shot at dusk, from the front or rear, or walking. |

In game (run 30750, the committed cougar; reference/photos/graphics/cougar/r2-game-1/20261214-231500-30750-fauna-cougar, crops in
r2/game1-crops.png): shotcheck 10 pass, 3 fail. The scenario failed, not the cougar: both wolf yardstick shots are empty (plot 1
was levelled once, right after the first tp, and the wolf never came into frame), the dusk lineup cut the male at the right
edge (he set off north before the AI removal), and `/entity cmd .. starttask wander` made the game's WaypointsTraverser throw
752 times (the task starts without ShouldExecute, so its target is null). The shots confirm the grades above: a long plain
tan box with a small square head and a dark "moustache" muzzle from the front, thin legs, a stick tail with a black end; the
kitten's big square blotches and black-rimmed ears. At dusk beside the wolf the cougar stands as long and as tall at the hips
and walks well. The scenario was fixed for the batch 1 run (make_cougar.py scenario): plot 1 levelled once as a warm-up, the
dusk shots on fresh plots, the lineup 10 out at fov 38, and the walk at dusk (outside the 8-18 sleep hours) with the AI left
on, two shots 1.6 s apart.

Kitten, weakest first: Silhouette 2.5 (the wolf pup's long muzzle and tall pointed black ears: a hyena pup), Detail 2.5 (a dozen
big square blotches, black ears, no face marks), Value 3, Pixel 3, Palette 3.5, Craft 3.5, In context 3.5 (only pre-push pen
shots), Animation 4.

## Batch 1 (offline)

Shape (cougar_shape.py):
- A cat's head (`_cat_head`): the skull a 4.5 x 4.5 x 5.4 box carried near level (4 degrees, was 22) on a thicker neck that
  now stands 1.6 out of the chest, a little down from the withers; a short broad muzzle 1.7 out in front (2.1 high, 3.1 wide)
  with the nose leather on its front top, whisker pads at its lower front corners, a short chin flush under it (mouth closed;
  the attack animations still open it), teeth shrunk inside; big eyes (each half 0.45 high, 1.1 wide, round pupil across both
  halves, as the wolf's two-part eye that the sleep and snarl animations slide); rounded upright ears 1.9 wide with a rounded
  top box. The wolf's lip sides, cheek fur, throat ruff and inner-ear plates are hidden inside bigger boxes (names kept for the
  animations).
- Limbs (`_cat_limbs`): thickness only, about each segment's middle (bones and joints stay the wolf's): forearm 3.0 front to
  back, lower foreleg 2.3, forepaw 2.8 x 2.5, gaskin 2.9, hind cannon 1.85, hind paw 2.7 x 2.4, thigh slab 25 % deeper; the
  upper arm and shoulder slab moved back inside the breast (`_move_world`, a model-frame move turned into the parent's frame).
- Hips 0.4 over the withers (1.04 WH); tail 15 % shorter (1.23 WH), sections 2.0 to 1.6.
- Kitten: a round head (2.6 x 3.1 x 3.4) with a short muzzle, a nose pad, a small chin, rounded ears 1.55 wide, big two-part
  eyes, a quarter thicker paws, a thick tail hanging from the rump and curling at the end.

Skins (make_cougar.py, `paint_adult`, `paint_kitten`): painted in 3D instead of recolouring the wolf's skin. Every face gets
its own net at 2 texels a voxel with no uv rotation (relayout), and every texel is coloured from where it sits on the animal
(a copy of the qa-horse session's equid_paint idea, in make_coyote_cougar_lib.py): the dorsal tawny, the flanks lightening
downward and the cream underside run on across box edges; per-texel stepped grain in short strands (interior flat pairs 15 %,
vanilla wolf 13-14 %; loc 11, wolf 10). Adult marks: a darker spine line, cream breast and throat, white chin, a white
muzzle with a black whisker patch over each pad and a dark band behind it, pink-brown nose leather, pale brows and rims round
amber eyes, dark lines beside the nose bridge, black ear backs and tops with pale insides, the black tail tip on the last
segment and a third. Kitten: buff-grey with rows of dark blotches in world space (they run over box edges, none on the belly or
chin), a ringed tail with a black tip, white muzzle with black whisker marks, black ear backs, blue-grey eyes. No uv rotation
anywhere, so the game and entityrender agree (the bobcat's 90/270 trap cannot happen).

Self-scores after batch 1 (offline only; the in-game run is pending):

| Line | Adult | Kitten | Evidence |
|---|---|---|---|
| Silhouette | 4.25 | 3.75 | Adult: neck shows, level cat head, heavy forearms and paws, deeper thigh, J tail. Kitten: round head and ears; side view still a little long in the head-neck. |
| Palette fit | 4.25 | 4 | Warm tawny / buff-grey, sat 0.38, inside the band; to confirm under noon and dusk light. |
| Value and contrast | 4 | 4 | Clear dorsal to belly ramp across boxes; face marks read; kitten spots strong but not black. |
| Pixel style | 4.25 | 4 | Uniform 2 texels a voxel, stepped grain; no stretched nets. |
| Detail and identity | 4.25 | 4 | Muzzle, whisker patches, nose, brows, ear backs, tail tip; kitten spots, rings, blue eyes. |
| Model craft | 4.25 | 4 | No floating chips or wedges; no uv rotations; joints unchanged. |
| Animation | 4 | 4 | Wolf set unchanged and checked offline (walk, run, attack, lie, sleep, sniff, idle frames); no stalk yet. |
| In context | (pending) | (pending) | |

Sheets: reference/photos/graphics/cougar/r2/sheet-adult-b1.png, sheet-adult-fr-b1.png, sheet-kitten-b1.png (before | batch 1 |
vanilla at the same scale | photos).

### Batch 1 in game (run 58034)

reference/photos/graphics/cougar/r2-game-2/20261215-004141-58034-fauna-cougar; grade crops beside the baseline (LEFT run
30750, RIGHT run 58034) in its grade/ folder (gradesheet --prev). shotcheck 12 pass, 2 fail; no exceptions in the log (the
warm-up plot brought the wolf yardstick back, both dusk shots framed). The two fails are the walk: the male, AI on at 8 blocks,
ran straight away from the camera and was out of frame within 2.5 s (his fleeentity task flees players within 16). Fixed for
the next run: the walk camera 18 out with a long lens on a plot levelled 20 round. Also from the coordinator: the eye over the
floor is 2.29 after the camera drop (the aim used 2.6), and a throwaway animal is spawned before the first plot.

Read at full resolution against the run's own wolf (graded conservatively; batch 2 was already written for most of these):
- Male three-quarter: a cat now (level head, rimmed amber eyes, nose leather, white muzzle and chin, black ear backs), but the
  head is a box with a white chin block under it, a dark line across the back where the chest and middle tops stepped, and a
  pale stripe down the chest front edge (the breast cream ran the full width).
- Male side: one long back, thick legs, J tail with the black tip; a darker vertical seam where chest and middle meet.
- Kitten three-quarter: round head and rounded ears, but the eyes big flat blue squares and the inner ears near white.
- Dusk lineup: the male about the wolf's length, lower; warm against the wolf's grey; reads well.

| Line | Adult | Kitten | Evidence |
|---|---|---|---|
| Silhouette | 3.75 | 3.5 | Cat head and legs read; box head and the back step from three-quarter. |
| Palette fit | 4 | 3.75 | Warm tawny at noon and dusk beside the grey wolf. |
| Value and contrast | 3.75 | 3.5 | Clear ramp; pale breast edge too hard; kitten spots dark. |
| Pixel style | 3.75 | 3.5 | Even 2 px texels, grain; flatter than the wolf's patchy coat. |
| Detail and identity | 3.75 | 3.5 | Face marks, ear backs, tail tip; kitten square blue eyes. |
| Model craft | 3.5 | 3.5 | Back step line, chest-middle seam, chin block. |
| Animation | 3.5 | 3.75 | Stands and idles well; the in-game walk shot failed (ran out of frame); offline frames fine; no stalk. |
| In context | 4 | 3.5 | Day and dusk, beside the wolf; the kitten small in frame. |

## Batch 2 (offline: the fauna defect checklist)

The coordinator's checklist (FAUNA-2026-12-14.md, "Fauna defect checklist"), view by view on batch 1 against the vanilla wolf
and wolf pup at the same scale (r2/close-34-b2.png, sheet-*-b2.png):

| # | Item | Batch 1 | Batch 2 |
|---|---|---|---|
| 1 | Stacked segments | back steps of 0.32 (chest to middle) and 0.35 (middle to rear) read as three boxes from the three-quarter view | chest, middle and rear tops one level (the rear's tilt still slopes the croup); tops lowered 0.5 under two ridge strips (BackRidge over chest and middle, RumpRidge on the croup), 0.9 in from each side: one back line, a rounded cross-section |
| 2 | Box head, square eyes | skull box with the muzzle box on its front, 5.4 to 3.1 wide in one step; eyes without a rim | the face tapers in two steps: a cheek box 4.2 wide under the eyes and a nose bridge between them (Cheekbase, Nosebridge, children of Head); a dark one-texel rim over and outside each eye, the pale brow above it; the kitten's eyes a dark lid line and outer corner, darker blue-grey |
| 3 | Hard pale fields | the breast cream across the whole chest front, neutral whites | breast cream only down the middle (fades out to the sides), warmer off-whites (ramp 228,210,180 and 240,230,212), every tone quantized to 14 steps with a 2x2 ordered dither (one checkered row between steps); the inner leg faces less pale |
| 4 | Flat fur | one soft mottle (0.05) and texel grain | mottle in two sizes (0.12 at 3 units, 0.07 at 1.2) and a per-texel colour wobble (stylecheck ncol 0.15 to 0.39; vanilla's hand-painted skins vary every texel) |
| 5 | Pencil legs | fixed in batch 1 (forearm 3.0, paws 2.8 x 2.5) | unchanged |
| 6 | Tail mass | 2.0 to 1.6 thick, 1.23 of the withers | unchanged (real tail about a fifth of the trunk depth; ours a quarter) |
| 7 | Painted straps | spine line 0.30 against 0.36 flanks, tear lines are real marks | unchanged |
| 8 | Scaled-down juvenile | kitten head 2.6 x 3.1 x 3.4 on a 4-unit body, legs 0.83 of the body depth, abdomen a step thinner | head 3.0 x 3.5 x 3.9, legs 0.6 shorter (feet up into the legs, body lowered), abdomen as deep and wide as the chest and 0.4 shorter; spots smaller and softer (0.2 darker, not near-black), breast pale only in the middle |

Animations re-checked offline with the new boxes (walk, run, sleep, attack-withwindup): the ridges and face boxes follow
their parents. Stylecheck numbers (scratch build): adult std 40, loc 12.1, flat 0.31, ncol 0.39, sat 0.40; kitten loc 15.8
(batch 1 18.6, above vanilla's band after density).

Self-scores after batch 2, scored against the vanilla wolf in the same crop (the coordinator's grades have run about a point
under self-scores, so these are meant as the conservative read):

| Line | Adult | Kitten | Evidence |
|---|---|---|---|
| Silhouette | 4 | 3.75 | Adult: one back line with a rounded top, cat head on a neck, heavy forelegs; still a long rectangular trunk from the three-quarter view. Kitten: big round head, short legs, round body; the side head still points down. |
| Palette fit | 4 | 4 | Warm tawny and warm off-whites; beside the wolf's grey-brown it is a lighter, warmer animal, as the photos. |
| Value and contrast | 4 | 3.75 | Back to belly ramp with stepped, dithered edges; two-size mottle; the face marks. Kitten spots now mid-dark. |
| Pixel style | 4 | 3.75 | 2 texels a voxel, stepped tones and dither rows, per-texel colour; the wolf's patchiness is still bolder. |
| Detail and identity | 4 | 3.75 | Tapered face, rimmed eyes, nose leather, whisker pads, black ear backs and tail tip. Kitten spots, ringed tail. |
| Model craft | 4 | 3.75 | No uv rotation, no floating chips; the new boxes have no coplanar faces with their neighbours. |
| Animation | 4 | 4 | Wolf set, checked offline; no stalk animation. |
| In context | (pending) | (pending) | |

Coordinator's grade of batch 1 in game (run 58034): adult about 3.4 (Silhouette 3.25, Value 3.5, Palette 3.75, Pixel 3.5,
Detail 3.25, Craft 3.25, Context 3.75; Animation not graded), kitten about 3.1. My in-game self-scores ran about 0.3 high.

### Batch 2 in game (run 51080)

reference/photos/graphics/cougar/r2-game-3/20261215-022419-51080-fauna-cougar; grade crops beside batch 1 (LEFT run 58034,
RIGHT run 51080) in its grade/ folder. shotcheck 12 pass, 2 fail, no exceptions: the wolf yardstick's three-quarter touches
the left edge (the wolf stood off its mark; the side pose is fine), and the second walk shot came 1.6 s after the first, by
when he had walked out of frame (now 0.7 s). The first walk shot works: from 18 blocks out he walks on his own, legs and tail
in the wolf's walk, which reads as a cat's.
- The mid-body seam is gone (the chest's back face no longer stands proud of the middle).
- Side: one back line with the ridge strip; still a level shelf ending in a small ledge at the croup.
- Three-quarter: the tapered face and rimmed eyes read; the ridge shows as a raised strip; the chin and muzzle still one
  bright white block, the nose leather large; the body still wide.
- Kitten: lid lines over the blue eyes work; the ear insides big and near white.

Graded against the wolf in the same crops, with the coordinator's discount applied:

| Line | Adult | Kitten |
|---|---|---|
| Silhouette | 3.5 | 3.25 |
| Palette fit | 3.75 | 3.5 |
| Value and contrast | 3.75 | 3.5 |
| Pixel style | 3.75 | 3.5 |
| Detail and identity | 3.5 | 3.25 |
| Model craft | 3.5 | 3.25 |
| Animation | 3.75 | 3.5 |
| In context | 3.75 | 3.25 |

## Batch 3 (the coordinator's list after run 58034)

Generators a5115a3d, outputs 9d74b687 (written after run 51080's build had copied the tree). Sheet: r2/close-b3.png (batch
2 | batch 3 | vanilla wolf and pup, same scale).
1. Body cross-section: 4.8 wide (was 5.8), about 0.6 of the chest's depth; shoulders and haunches 0.5 in on each side, so
   the forelegs stand closer under the chest; the head 5.0 wide (was 5.4), the cheek box 3.9.
2. Top line: three ridge strips: ChestRidge over the shoulder blades (0.3 over the back, sloping 2.5 degrees down behind),
   MidRidge rising 2 degrees over the loin to the hips (the rear box 0.35 higher again), RumpRidge down the croup. The faces
   inside a neighbour removed (the chest's back face, both ends of the middle): the seam.
3. Face: chin 1.6 wide and shorter, warm off-white (ramp 0.86, was 0.98); muzzle front pale only on the lips, tawny above,
   with the dark whisker-base patches either side and the whisker pads' upper halves dark; nose leather 0.5 x 1.0 (1 x 2
   texels), pinkish brown 150,98,88; eyes 0.95 x 0.8 (were 1.1 x 0.9), amber-brown 158,116,56, rims redrawn; the fangs smaller
   (they showed under the shorter chin).
4. Ears: 0.25 lower, set 0.2 wider and tilted out 16 degrees; back dark with a greyer middle, dark rim on top, tawny sides,
   paler warm inside (not white).
5. Forelegs: forearm 3.4 x 2.6 tapering to a 2.1 lower leg, forepaw 3.1 x 2.8 (hind 2.5 x 2.15). No pastern angle yet: the
   wolf's walk keys would bend it further.
6. Run and canter tail: the wolf's tail keys at a quarter of their swing on a base that brings the tail out low and long, the
   tip curling up (offline frames run 0, 9, 19, canter 14).
7. Kitten: muzzle 0.45 out (was 0.7) and 2.2 wide, a flatter, broader face; ear insides a smaller warm patch (0.64, was 0.8 on
   most of the face).

Self-scores (offline, discounted): adult 3.75 to 4, kitten 3.5 to 3.75; in game pending.

### Method notes

- The plate shots work: every pose shot against its own empty plate gives shotcheck a subject box and gradesheet a matched
  crop beside the last run's, and the coordinator's full-size read of those crops is the grade that counts.
- Offline renders run about 0.3 to 0.5 above the in-game read, mostly on value and craft: the game's side-face shading
  flattens the ramp, and small geometry (a 0.03 proud face, a fang) shows in game that the offline renderer hides.
  Scoring against the vanilla wolf in the same crop helps more than comparing with my own last batch.
- Rig hazards found in this round, all fixed in the cougar's own scenario generator: a forced `starttask` throws in the
  game's pathfinder; a predator's flee task (from players, even in creative) empties a walk shot at 8 blocks; the first plot
  needs a warm-up; the eye is 2.29 over the floor after the camera drop.
- Writing into the tree only after the queued run's "Build succeeded" and its snapshot (the vs-client lock wait comes after
  the snapshot in rig-locked.sh) kept every run testing the batch it was queued for.

### Batch 3 in game (run 4591)

reference/photos/graphics/cougar/r2-game-4/20261215-040309-4591-fauna-cougar (grade crops beside run 51080). shotcheck 12
pass, 2 fail, no exceptions: in the dusk lineup the male, spawned after the wolf, fled from it before his AI was removed
(he goes first now); the second walk shot again came after he had walked out (the walk shots now 1.6 and 2.2 s after the
spawn). The first walk shot shows him walking side-on, tail low.

Coordinator's grade: adult about 3.75 (the side view about 4: long, low and narrow, small head, long low tail with a dark tip;
the face works at three-quarter: amber eyes, dark muzzle marks, white chin, pale brows; the narrow chest from the front),
kitten about 3.5 (spots, blue eyes, ringed tail and face read). My read agrees: adult 3.75, kitten 3.5. Holding the adult
back: the back caps read as a plank with a lit ledge each side and a notch where the shoulder cap meets the loin cap; the
shoulder tall and boxy at three-quarter; the forelegs straight columns. The kitten's head one big cube.

## Batch 4 (plan, built offline; r2/offline-b4.png)

1. Back caps (defect checklist 10): every cap 0.5 high and one texel (0.5) in from each side; the shoulder cap level, so the
   loin cap starts flush with it and rises 2 degrees to the hips, the croup cap slopes down; the trunk's top texel beside each
   cap painted in the flank's colour a step darker (the top light), so no lit ledge. If it still reads as a plank in game:
   drop the caps and carry the top line in paint.
2. Shoulder: the shoulder cap starts one texel behind the chest's front, and that front texel is painted as a ledge: the
   front-top corner reads cut.
3. Forelegs: forearm 3.4 x 2.7 to a 2.0 x 2.0 wrist; the forepaw one texel wider than the wrist (2.5) and 2.9 long.
4. Kitten: the head box one texel lower under a cap one texel in from the front and the sides: the top corners read cut.
5. Scenario: the lineup spawns the male first; the walk shots 1.6 and 2.2 s after the spawn.

### Batch 4 in game (run 52439)

reference/photos/graphics/cougar/r2-game-5/20261215-052213-52439-fauna-cougar (grade crops beside run 4591; my assembly of
the new crops: r2-game-5/.../b4-look.png). shotcheck 12 pass, 2 fail, no exceptions in the log (the run built before the
triplet fix; its log shows none): the dusk lineup is whole now (male first), but both walk shots are small, he walked away
from the camera this time. The walk depends on where his wander task sends him; the 51080 and 4591 runs caught him side-on.

Read (my grade, discounted): adult about 3.85, kitten about 3.6.
- Side: a long narrow back with a smooth top line, level over the shoulders, rising over the loin to the hips, the croup
  sloping to the tail; the shoulder's front-top corner reads cut. About 4.
- Three-quarter and rear: the caps are narrower and the ledges dark, but the cap still shows as a raised strip, its ends a
  step at the rump from behind. Next: drop the caps and carry the top line in paint, as agreed.
- Forelegs: the taper to the wrist and the wider paws show, but only slightly.
- Kitten: the capped head reads rounder at the top; face, blue eyes, spots and ringed tail as before.

Also in this round: every animation key element now sets whole offset/rotation/stretch triplets (`_full_triplets` in
cougar_shape.py). The run-tail rewrite of batch 3 had set rotationZ alone beside offsets in the canter's Tail1, and the
game threw "Nullable object must have a value" every tick (seen in pinniped run 55093). shapecheck exits 0 on the regenerated
shapes (commits 9d98dace, 4e2c71cc).

## Batch 5 (coordinator's list after run 52439; built offline: r2/offline-b5.png, r2/offline-b5-top.png, r2/sheet-*-b5.png)

1. Top line in paint, no caps: the cap strips are gone (`_topline` replaces `_ridges`). The chest and the middle are one
   level top (15.85) and the rear 0.35 higher with its croup tilt. The rear gets a front face, which closes the step over
   the middle. It is painted in the back's colour, with the flank's colour below where only its 0.03 edges show. The
   dorsal band is about 15 % darker than the back (tone 0.24 on 0.33), 2.6 wide at the withers and 1.6 at the tail root.
   At 0.22 the dither's steps fell on the steep dark end of the ramp and read as a checkered strap. Each trunk side's top
   texel row is darker (0.28). The shoulder and haunch tops are steps and take their side's colour times LEDGE_K (0.74).
   Offline three-quarter check: no step where the chest meets the middle. Where the middle meets the rear, the 0.35 front
   face shows as a dark line, not a lit ledge. The rear's top still reads a little apart from the back in the
   three-quarter view (the approved 0.35 rise).
2. Forearm: 3.6 at the elbow to a 1.9 x 1.9 wrist (was 3.4 to 2.0).
3. Kitten ears: a fifth smaller, 0.92 high and 1.25 wide on the same outer edges, leaning out 24 degrees (was 14).
   - Painting: a dark rim on the top and the edges only, and a pale tan inside (0.76, the top row 0.64) that shows from the front.
   - The back is the coat's buff-grey with a dark top texel.
   - Offline, 0.56/0.64 inside read as the coat, so they were raised.
4. Adult muzzle:
   - The nose leather is 2 x 1 texels in dusty rose (128,82,78), its top face a shade darker.
   - A dark one-texel philtrum runs from under it to the lip line. To give it a middle texel, the muzzle is now 3.4 wide
     (7 texels, was 3.1).
   - The muzzle box starts 0.5 further forward (its back stays) and the cheek box sits 0.25 further back, so the
     three-quarter view shows a snout stepping out of the face.
5. Walk: three shots about 1.6, 3.1 and 4.6 s after the spawn (walk, walk2, walk3). If all three miss, the offline frames
   and the side-on walk shots of runs 51080 and 4591 stand as evidence.

shapecheck exits 0 on the regenerated shapes.

### Batch 5 in game (run 53638)

Coordinator's grade: adult about 3.85, kitten about 3.6 (crops in r2-game-6/.../grade/, beside 52439). shotcheck 13 pass,
2 fail, no exceptions.
- **Gained:** the 3/4 front lost the strip and the painted dorsal band works. The face reads more cat-like (dusty-rose
  nose, philtrum, forward muzzle). The smaller, paler kitten ears fixed the "horns".
- **Lost:** the side view lost a little. The 0.35 rear rise is a hard step, the rear's front face a riser in the top line.
- **Walk:** one of the three shots caught him. walk (1.6 s) shows him walking, three-quarter front and nearly side-on.
  walk2 and walk3 are empty: he had left the frame.

## Batch 6 (coordinator's list after run 53638; offline: r2/offline-b6-*.png)

1. **Top line, no step.** The rear keeps its croup tilt. The middle tilts up about 1.9 degrees about its top front edge,
   which sits inside the chest. Its top meets the chest's flush at the chest's back (16.95). It rises to the rear's front
   top corner (17.25 against 17.27), and the middle is cut back to end at that corner.
   - The chest turns back by the same angle about the same edge, so it, the neck and the head stay where they were
     (measured: the chest's top corners unchanged).
   - The line now runs level withers, rising loin, a crease at the hips, then the croup down to the tail. The side view is
     continuous. The 3/4 shows no riser, only a sub-pixel joint line.
   - **Why the middle tilts, not the rear:** you asked for the rise by tipping the rear nose-down. I tilted the middle
     instead. Tipping the rear would also tip the hind legs and the tail root (both hang from it) and flatten the croup.
     It would leave a square rump end about 0.6 higher than the hips. The middle's tilt gives batch 4's line (the one that
     graded about 4 from the side) with no box on the back.
2. **Head wedge** (review 4, after new-rodents' `_wedge`):
   - **Crown:** the skull box is one texel lower under a crown one texel in from each side, starting 1.0 behind the face.
   - **Cheek ruff:** one texel wider than the skull each side, over the back lower half, under the eyes. Its front is
     painted pale, its sides paler below, its top a step at LEDGE_K.
   - **Profile:** the nose bridge now reaches the forehead. From the side the face steps crown, forehead, bridge, muzzle.
     From the front it narrows from the cheeks to the crown and to the muzzle (3.4 wide, the skull 5.0, cheeks 6.0).
   - **Paint:** the face marks keep their heights (painter scale 4.0/4.5). The skull's visible top (front strip and side
     ledges) is at LEDGE_K.
   - **Kitten:** the same cheek ruff (its crown is the batch 4 cap).
3. **Walk:** as in batch 5. If none of the three is side-on in this run, the in-game walk is given up and the offline
   strips stand.
4. **Checks and rig note:**
   - Every plate and shot now waits 3 s after its camera drop (rig note 076df416). It was 0.6 s, applied in my generator
     because fauna_pens.py is shared.
   - densitycheck cougar: 0 findings. stylecheck: both skins in vanilla's bands (vd 17.3 / 16.2).
   - shapecheck exits 0. scenariocheck: 15 spawns, 0 unknown.

### Batch 6 in game (run 29941)

Coordinator's grade: adult side 4.0 (up from about 3.85), adult 3/4 front 3.9, kitten 3.6. No exceptions. shotcheck 13/15:
walk2 and walk3 empty again.
- **Accepted:** the middle-tilt top line over the rear tilt. It is one continuous line: level withers, rising loin, croup
  down to the tail.
- **Not working:** the cheek ruff reads as an ear-muff slab with a hard edge, worse on the kitten (two muffs beside a cube
  head). The trunk side is one flat tan with a hard white belly line, with no volume painted.

## Batch 7 (coordinator's list after run 29941, methodology review 5; offline: r2/offline-b7-*.png)

1. **Cheek ruff.** The adult's stays one texel (0.5) proud. The head's sides and the ruff now take one colour by height in
   the model, so the step has no colour edge of its own; its top is that colour at LEDGE_K (review 5: a step reads as a
   slope). The kitten's ruff box is gone. Its cheeks are painted pale and unspotted, faded up the head's sides, with pale
   outer corners on the face.
2. **Volume** (review 5):
   - **Trunk:** one tawny on the flank, its value +8 % at the top line to -12 % low on the flank. The belly cream fades in
     over 3 texels (1.5 voxels).
   - **Rims:** darker one-texel rims (x0.86) behind the shoulder blade and in front of the stifle.
   - **Legs:** a shade darker toward the paws (x0.88 at the paw).
   - **Top row:** each trunk side's dark top row is softer (0.32 from 0.28) under the lighter back.
3. **Forelegs:** the forearm 3.6 x 2.9 (was 2.7 wide) to a 1.7 x 1.75 pastern (was 1.9 x 1.9). The paws are unchanged.
4. **Stalk** (offline strip r2/offline-b7-stalk.png: walk frame 0, then stalk frames 0, 22, 45, 67 and a three-quarter).
   - **Animation:** `_stalk` builds it from the walk. It is slowed to 1.6x its length, the swing scaled to 0.8, and a crouch
     added to every key:
     - the body 2.6 voxels lower, the head carried low and level (neck +4, head -4 degrees), the tail lower (-6);
     - the legs folded: upper arm +38 and forearm -48, thigh +34 and gaskin -40.
     - The leg angles come from a grid search that keeps each paw's height and place through the cycle as in the walk.
     - Measured: paws within 0.6 of the walk's heights, the back 2.6 lower, the head's top about 2 under the back, as at rest.
   - **AI:**
     - Prey seen within 22 blocks is now crept up on in the stalk (movespeed 0.006).
     - Within 7 blocks a rush takes over: the old seek, at priority 1.505 over the stalk's 1.5, running and leaping.
     - The player rule is unchanged (only within 6).
   - **Rig, first version (withdrawn):** an idle task `stalkpose` (the stalk animation, priority 1.7, chance 0, long
     initial cooldown) to freeze the male in the stalk. Coordinator: it would ship in the entity above fleeing, and if
     chance 0 or the cooldown key were wrong, wild cougars would freeze into a creeping loop. I couldn't show it safe
     before the run, so it is gone: run 58345 was withdrawn from the queue before it started and requeued without it.
   - **Rig, as run: the stalk check** (dusk plot cougar-09).
     - The setup: two cougars (a male and a female) with their AI on and no commands. A frozen elk cow stands 15 blocks
       north of them. The camera is 31 blocks east (no player within 30) through a 30-degree lens.
     - Every 5 s for 60 s the run logs both cougars' positions (`/entity locateg`, marked stalkcheck-NNs in chat.txt) and
       takes a shot.
     - They should wander, stalk the elk crouched and rush it within 7. The shots are also the in-game stalk evidence.
5. **Rig** (settled rig note, b27ff506):
   - Ours freeze with stoptask on every moving task, then `rmbh taskai`, then stopanim, in one 40 ms cmdseq. The vanilla
     wolf gets the AI removal only.
   - The 3 s wait is withdrawn.
   - The in-game walk shots are dropped; the offline strips stand.
   - scenariocheck estimates 13 min, 17 spawns.

Checks: shapecheck 0, densitycheck 0 findings, stylecheck in band (vd 17.1 / 16.2), scenariocheck 0 unknown.

### Batch 7 in game (run 60231)

The run timed out (exit 124, 36 min) during the dusk stalk check, but the plates and the first stalk frames came through.
- **Grades (coordinator):** male side 4.0, 3/4 3.9, kitten 3.6, unchanged.
- **Stalk AI check: passes.** By the 15 s frame the cougar had reached the frozen elk 15 blocks off and the elk was down,
  so the hunt and the kill work.
- **Off frame:** the female's side and three-quarter.

## Batch 8: one fault, the trunk's tuck-up (methodology review 6; overlays r2/overlay-b8-*.png)

**The fault (coordinator, the first thing a player notices):** the trunk is one long straight box, flat on top and on the
belly. A cougar has a deep chest that tucks up sharply to a narrow waist and flank, with the hips slightly higher than the
shoulders.

**Measured on side-walking-zoo.jpg** (shankar s., CC BY 2.0, Wikimedia Commons), in withers heights (WH), ground to withers
205 px:

| Measure | Photo | Before (run 60231) | Batch 8 |
| --- | --- | --- | --- |
| Chest depth, withers to the underside behind the elbow | 0.59 | 0.54 | 0.57 |
| Chest underside over the ground | 0.41 | 0.46 | 0.43 |
| Waist underside over the ground (just in front of the stifle) | 0.60 | about 0.55, flat from the middle | 0.57 |
| Flank depth at the waist | 0.47 | 0.50 | 0.47 |
| Flank depth / chest depth | 0.80 | 0.92 | 0.83 |
| Hips over the withers | 0.10 (0.0 in side-walking-odfw.jpg, ODFW, CC BY-SA 2.0) | 0.02 | 0.055 |

Our WH is 17.05 voxels (ground -0.1, withers 16.95).

**The overlay** (flat side render over the photo, scaled by WH, breast and ground aligned): our trunk is shorter than the
photo's (body length 1.35 WH against about 1.95). That is noted for a later batch, not this one.

**The build** (`_tuckup` in cougar_shape.py, before `_topline`):
- **Rear:** 0.63 higher (hips and croup), with the tail root on it. Its other children (the hind legs, the body in front)
  stay in place.
- **Chest:** one texel deeper (underside 7.3).
- **Middle:** deeper at the front, so its underside meets the chest's 0.73 below it (1.46 texels).
- **Rear underside:** a little deeper, so it meets the middle's end 0.73 above it.
- **Tilt:** `_topline` then tilts the middle up to the higher hips (about 5.6 degrees, was 1.9). The top line rises from
  the withers to the hips, and the middle's underside rises with it toward the waist.
- **The underline:** a deep chest, a step under 1.5 texels, the middle rising, the waist where the middle ends (just in
  front of the stifle), then the rear's underside falling into the thigh.
- **No new boxes.** stepcheck finds nothing on the trunk.

**Paint:** the belly cream now follows each trunk box's own underside, so it runs up the tuck. It fades over 3 texels,
with a soft darker fold (x0.92) over it on the middle and the rear. The value gradient of batch 7 stays.

**The stalk:** re-measured on the new trunk. The paws hold their heights; the legs are unchanged.

**Rig** (coordinator, run time and framing):
- **Far freeze for every single-animal pose** (FAUNA review 6):
  1. After the plate, the camera goes 25 up over the plot's centre, beyond the 16-block flee range.
  2. The animal is spawned under it and frozen in one 40 ms cmdseq: stoptask, rmbh taskai, stopanim; the wolf gets the AI
     removal only.
  3. It is teleported back onto the mark from the camera (`/tp e[...] ~ ~-24.4 ~`, after qa-smallrodents).
  4. The camera returns to its pose.
- **Lineup:** keeps its own pattern (male first).
- **Dusk 3/4 (cougar-07):** dropped.
- **Stalk check:** 30 s, frames at 5, 15 and 30 s.
- **Run time:** scenariocheck estimates 13 min, 16 spawns, 0 unknown.

**Checks:**
- shapecheck 0, densitycheck 0, stylecheck in band (vd 17.1 / 16.2), validate OK, assetcheck 0 orphans.
- stepcheck: nothing on the trunk. The head's findings (the muzzle plug, jowls, nose bridge, cheek ruff, a 16-box head
  chain counting the hidden wolf cheek boxes) predate this batch. They're left for a head batch, as the coordinator set
  batch 8 to the tuck-up alone.
- The kitten's eye passes now that stepcheck is calibrated to vanilla (coordinator: one black pixel, as vanilla's young).
