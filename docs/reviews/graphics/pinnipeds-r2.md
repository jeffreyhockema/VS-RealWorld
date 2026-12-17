# Graphics push: pinnipeds, round 2 (fauna push 2026-12-14)

Agent qa-pinnipeds (docs/reviews/graphics/FAUNA-2026-12-14.md). Subjects: harbor seal, California sea lion, Steller sea lion,
northern elephant seal; male, female, pup each (realworldassets/assets/realworldassets/entities/mammal/pinniped.json). Round 1:
mammals-r1.md (the Steller bull accepted at 4.5 in run 4885, batch 18; the harbor seal's face at 4.5 in run 23965, batch 19). Rubric
and loop: WORKFLOW.md.

## Files (all ours)

- tools/assets/fauna/make_pinniped.py: the five shapes (seal, sealmale, sealion, sealionmale, sealionstellermale), their animations
  and the twelve skins. make_pinniped_entity.py (entity, creature items, lang part), make_pinniped_preview.py (offline previews).
- tools/assets/fauna/make_pinniped_sheet.py (new): the round-2 sheets, ours (side, three-quarter, front in the idle) | the vanilla
  brown bear at the same pixels per block | photos.
- tools/assets/fauna/make_pinniped_scenario.py (new): writes tools/clientrig/scenarios/fauna-pinnipeds.yaml (the plate pattern of
  _fauna-shot-template.yaml, adapted from fauna_pens.open_plots: one levelled open plot per species; bull, cow and pup in turn; side,
  three-quarter front and front; the vanilla brown bear for scale; dusk side shots of the adults; side shots afloat in the tidal
  channel at 44.3711, the haul-out spot of the older runs).
- Face uv rotation: the generator writes no face `rotation`, so the game's 90/270 turn (commit 3b1b3928) cannot flip our skins; the
  offline renders match the game there.

## Reference photos

reference/photos/graphics/pinnipeds/photos/ (44, untracked; sources.txt: Wikimedia Commons, public domain / CC BY / CC BY-SA):
harbor seal 10 (side on ice, rock and kelp; three-quarter and front on a beach and a log; cow with pup; two pups; swimming; head
up in water), California sea lion 12 (bull sitting up, three-quarter, lying; cows sitting up and lying; pups sitting; swimming;
head up), Steller sea lion 12 (bull side, sitting up, three-quarter, front; cows sitting with pups; group swimming), northern
elephant seal 11 (bull rearing side view, lying three-quarter, close head; cow nursing; young seals; weaned pups from above).
Gaps: no elephant seal in water, no clean Steller cow broadside or lone pup, no clean California bull sitting broadside.

## Proportions, real against ours

Real: published body lengths and the photos above (side views measured by eye). Ours: the idle pose (frame 0) of each shape, from the
shape boxes (L/H: posed length over posed height; head: posed head length with the muzzle (and proboscis) over the body's rest
length; fore: the fore flipper's arm plus paddle over the rest length). Real length = rest length x the entity's size.

| Form | Real | Ours before (r1 end) | Ours after batch r2-1 |
|---|---|---|---|
| Harbor seal | 1.5-1.9 m; lying belly-down L/H about 4; head about 0.17 L, no neck seen; fore flipper about 0.12 L, flat against the flank; humps on the belly | 1.79 m; L/H 3.3; head 0.21; fore 0.14 | unchanged (accepted 4.5) |
| California sea lion bull | 2.2-2.4 m; sitting up L/H about 2; head about 0.13 L with a tall crest; long thick neck; fore flipper about 0.25 L; chest upright on planted fore flippers | 2.65 m; L/H 1.68; head 0.22 (a long dog head, open jaw); neck thinner than the chest; fore 0.26 | 2.48 m; L/H 1.57; head 0.18; neck as wide as the chest's top; fore 0.28 |
| California sea lion cow (and pup, same shape) | 1.8 m; sitting up L/H about 2; head about 0.14 L, pointed muzzle; slender neck | 2.0 m; L/H 2.04; head 0.22 (a camel or dog head); thin ramp neck | 1.84 m; L/H 1.91; head 0.18; neck the upper neck's section |
| Steller sea lion bull | 2.8-3.3 m; sitting up L/H about 2; head about 0.11 L, short broad muzzle; massive maned neck | 3.17 m; L/H 1.86; head 0.17; fore 0.30 | unchanged shape (accepted 4.5); paddles splayed in the idle |
| Steller sea lion cow, pup | cow 2.3-2.9 m, pup about 1 m; as the California cow, blunter muzzle | the cow shape at size 1.2 / 0.5: 2.8 m / 1.2 m | 2.6 m / 1.1 m |
| Elephant seal bull | 4-5 m; lying L/H about 3.5-4 with the head up; head with the proboscis about 0.15 L; proboscis hangs from the brow over the mouth; enormous scarred neck shield; fore flipper about 0.12 L | 5.3 m; L/H 3.4; head 0.29 (three trunk boxes sticking forward like a beak); a separate shield box framing the neck | 4.6 m; L/H 3.05; head 0.23; one hanging proboscis; shield painted on the collar and chest |
| Elephant seal cow, pup | cow 2.5-3 m, plump, big dark eyes; pup black (born) to silver (weaned) | the harbor seal shape at 1.566 / 0.699 (2.8 m / 1.25 m), no spots | unchanged |

Sea lions against seals: in the idle the sea lions sit with the chest raised on the planted fore flippers (chest 24-31 degrees up,
neck upright, head level); the seals lie belly-down (chest 4 degrees), fore flippers flat at the flanks, hind flippers trailing
together; the seal walk humps the body (belly lift and arch), the sea lion walk swings the fore flippers.

## Sheets

- Before: reference/photos/graphics/pinnipeds/r2/before/ (`_contact.jpg` plus one sheet per form: ours side, three-quarter and
  front in the idle | the vanilla brown bear at the same pixels per block | two photos). `make_pinniped_sheet.py --sub before`.
- Batch r2-1 (offline): reference/photos/graphics/pinnipeds/r2/b1/ (built into a scratch folder first, `--from`, so the queued
  baseline run kept the round-1 assets).
- After batch r2-1 (from the tree, pups on their own shapes): reference/photos/graphics/pinnipeds/r2/after/.

## Offline self-scores before batch r2-1, weakest first

From the offline renders and round 1's last in-game verdicts (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx):

| Form | Scores | Evidence |
|---|---|---|
| Elephant seal bull | 2.5 / 3.5 / 3 / 3.5 / 2.5 / 2.5 / 3 / 3 | The proboscis three boxes sticking forward like a beak; a separate shield box framing the neck (a square in a square from the front); a big boxy head (0.29 of the length). |
| Sea lion cows and pups (California, Steller; one `sealion` shape) | 3 / 3.5 / 3 / 3.5 / 2.5 / 2.5 / 3.5 / 3 | The batch-7 plan: a camel or dog head at 0.22 of the length with a gap under the muzzle (an open beak), a thin ramp neck, the fore flipper a dark post with a plank paddle lying parallel to the body (invisible from the front), the torso three bricks. Pups were the cow scaled down. |
| California sea lion bull | 3.5 / 3.5 / 3 / 3.5 / 3 / 3 / 3.5 / 3.5 | Sits up and reads as a sea lion (round 1: about 4 from a distance), but a long dog head with the mouth open, a pale crest box, neck scars as rows of pale buttons. |
| Elephant seal cow, harbor seal pup, elephant seal pup | 3.5-4 | The harbor seal plan scaled; the pups were miniature adults (the elephant pup a black natal pup). |
| Harbor seal bull and cow, Steller bull | 4.5 (accepted in round 1) | |

## Batch r2-1 (offline; make_pinniped.py, make_pinniped_entity.py)

- Elephant seal bull (`sealmale`): the harbor seal's accepted torso plan (chest tipped to a high point, middle and hip falling
  away, ends meeting), deeper and front-heavy (9.5 / 9.4 / 8.0 voxels high, 5.4 wide); a deep collar, no shield box (the shield
  painted on collar and chest); a smaller seal head (0.23 of the length with the nose, was 0.29) with big eyes; one proboscis
  that hangs from the brow in front of the mouth to the chin, painted with wrinkle bands; the harbor seal's fore flippers; idle
  chest 5 degrees up; the bark rears high with the head thrown back (photo elephantseal-bull-side-1). 4.6 m (was 5.3).
- Sea lion cows (`sealion`): the Steller bull's accepted plan, slimmer: a thick neck with the upper neck the same section, a small
  head (0.18, was 0.22-0.24) tapering in two steps to a pointed muzzle, tiny ears, chest, middle and hip whose ends meet; the idle
  chest 30 degrees up (was 24). California cow 1.84 m, Steller cow 2.6 m (sizes unchanged).
- California bull (`sealionmale`): the same plan with the sagittal crest and a slightly longer, narrower muzzle; neck scars fewer
  and thinner.
- Every sea lion: the chin tucked under the muzzle in the throat tone (no mouth gap), the jaw closed at rest; the upper fore
  flipper furred like the body (a dark post read as a leg); the paddles splayed about 30 degrees out in the idle. The Steller bull
  takes the last two as well (coordinator: keep them unless they read worse in game beside its run-1 shot).
- Pups on their own shapes (coordinator): `sealionpup` (California and Steller pups: the cow's plan with a bigger rounder head, a
  short muzzle, big eyes, a shorter thicker neck, a plumper body, shorter paddles), `sealpup` (harbor seal pup: head 1.18x, eyes
  1.5x, plumper, shorter fore flippers), `sealweaner` (the elephant seal weaner: a fat sausage, head 0.92x, big eyes, the silver
  weaner coat in place of the black natal coat). Sizes unchanged.
- make_pinniped_entity.py: shapes per form from make_pinniped.SHAPE_OF; collision heights about 0.85 of the posed idle height
  (California bull 0.9 > 1.15, cow 0.7 > 0.8, Steller cow 1.0 > 1.1, elephant bull 2.1 x 1.1 > 2.3 x 1.25), new selection boxes
  the whole posed body as vanilla's bear does (bear: collision 1.3 x 1.2, selection 1.5 x 1.8).

## In game, baseline (run 40444, fauna-pinnipeds)

Round-1 assets (the queued run built the tree before batch r2-1 was written). Out:
reference/photos/graphics/pinnipeds/r2-game-1/20261214-232124-40444-fauna-pinnipeds/ (sheet.jpg, shotcheck.md, grade/).

- shotcheck 33 PASS / 12 FAIL. All of plot 1 failed (the bear and every harbor seal shot, both harbor dusk shots): the plot at
  44.3706 is a pit under higher sand and the camera stood about two blocks high, so the animals sat at the bottom edge or out of
  sight. Fix (scenario commit 059f9662): the plots start one step (24 blocks) south. p22 (California pup side) failed at the
  left edge: the pup moved before its AI was stripped; pup cameras moved further off (3.4 / 3.6 / 3.8 blocks).
- The four channel shots passed, but each kept the previous subjects' floating corpses in frame (`kill` leaves a corpse; the
  channel shots share one spot). Fix (commit 18ed3c2f): `/entity cmd e[type=*pinniped*,range=60] remove` after the kill.
- No valid harbor seal or bear shot in this run; the harbor seal keeps its round-1 verdict (4.5).

Scores in game (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx), weakest first:

| Form | Scores | Evidence (crop in grade/) |
|---|---|---|
| Sea lion cows (California, Steller) | 2.5 / 3.5 / 3 / 3.5 / 2.5 / 2.5 / 3.5 / 3 | p21-side, p31-side: a long thin goose neck and a beaked head with the mouth open; from the side the torso is three bricks with a plank flipper under it. p31-front: the head a box stuck on a thinner box. |
| Elephant seal bull | 2.5 / 3.5 / 3 / 3.5 / 2.5 / 2.5 / 3 / 3 | p40-side and -34front: the proboscis three boxes reaching forward and down like an anteater's snout; the shield box frames the neck (p40-front: a square in a square); a slab of plank flipper flat on the flank. |
| California sea lion bull | 3 / 3.5 / 3 / 3.5 / 3 / 3 / 3.5 / 3.5 | p20-side: sits up and reads as a sea lion from afar, but the dog head with the open jaw stacks on a narrow neck; p20-front: the chest a tall brick with posts for fore flippers. |
| Elephant seal cow | 3.5 / 3.5 / 3.5 / 3.5 / 3 / 3 / 3.5 / 3.5 | p41-side: the harbor seal plan reads as a big seal; a flat plank flipper stuck on the flank, no spotting. |
| Sea lion pups, harbor seal pup (not seen), elephant pup | 3.5 / 3.5 / 3.5 / 3.5 / 3 / 3 / 3.5 / 3.5 | p22-34front, p32-side: the cow in miniature, so the same goose head on a pup; p42: a black, scaled-down cow (born coat, not the weaner seen on the coast most of the year). |
| Steller sea lion bull | 4.5 / 4 / 4 / 4 / 4 / 4 / 4 / 4.5 (accepted) | p30-side: massive maned neck and chest, a small head; p30-front a broad block, the paddles parallel to the body (hidden from the front). |
| Dusk (d20-d41) | all read; the tan Steller and grey elephant seals carry best, the dark California bull goes to a silhouette (as real ones do). |
| Channel (w1-w4) | each floats level with the back out of the water; the sea lion cow holds her head up (photo californiasealion-swim). |

Round 1's "stacked bricks with plank flippers" was still there on the cows, the pups and the elephant bull: the three-brick torso
on the cows from the side, plank fore flippers parallel to the body on every sea lion, the plank flipper flat on the elephant
seals' flanks. Batch r2-1 targets these (above); run 2 grades it.

## In game, batch r2-1 (run 5097)

Out: reference/photos/graphics/pinnipeds/r2-game-2/20261215-010127-5097-fauna-pinnipeds/ (shotcheck.md, grade/ with --prev run
40444). Scored against the vanilla bear in the same crops (coordinator: self-scores ran about a point high), not against round 1.

- shotcheck 35 PASS / 10 FAIL: plot 1 again (the bear, every harbor seal shot, d11). Not the terrain this time: chat.txt shows the
  player tp'd to plot 1 at feet 114 and then dropped to 110.5 before the levelling, so the floor was built four blocks down. The
  scenario's start tp at 2 scheduled the mod's ClearArrival (src/Commands.cs, `above <= 3`), which fired after the plot-1 tp. Fix
  (feeb322c): the start tp hovers at 3.5. The same chat shows `/entity cmd e[...] remove` is no subcommand, so the corpses piled
  up; now `/entity remove <selector>` for pinnipeds and the bear.
- The channel shots (w1-w4) pass shotcheck but the channel is dry sand in the rig world (new-otters run 65402): the animals lie on
  sand. Not graded. Fix (1d22d7ad): an 11 x 11 pool, 2 deep, dug and filled with still water on its own plot.
- Scenario fixes from the coordinator (9489182c): aim at eye 2.29 over the plate floor, a throwaway spawn before plot 1. Run 5097
  predates them; its subjects sit a little high in frame, which the crops allow for.

| Form | Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx | Evidence (grade/, against run 40444) |
|---|---|---|
| Elephant seal bull | 3 / 3.5 / 3 / 3.5 / 2.5 / 2.5 / 3 / 3 | p40-side: the snout no longer an anteater's, the body a heavy seal; p40-34front and -front: the proboscis one tall flat slab over the face, a box on a box, the forequarters a flat square from the front (checklist 1, 2). Batch r2-2 splits the proboscis in two (bbfa35c0). |
| Elephant seal cow, weaner | 3 / 3.5 / 3.5 / 3.5 / 3 / 3 / 3 / 3.5 | p41-side, p42-side: reads as a seal and the weaner as a fat silver pup, but the back shows the three segments' seams and the heads are boxes with 2 x 2 dark eyes (big dark eyes are right for elephant seals; the catch-light texel stays). |
| California sea lion bull | 3.5 / 3.5 / 3 / 3.5 / 3 / 3 / 3.5 / 3.5 | p20-side: closed jaw, thick neck, small head: a sea lion; p20-front: the chest a tall brick between splayed paddles. |
| Sea lion cows (California, Steller) | 3.5 / 3.5 / 3.5 / 3.5 / 3 / 3 / 3.5 / 3.5 | p21-side, p31-side: the goose neck and open beak gone, a sea lion's sitting profile; p31-34front, -front: the head a box with square eyes from the front, the throat a paler band. Up from 2.5. |
| Sea lion pups | 3.5 / 3.5 / 3.5 / 3.5 / 3 / 3 / 3.5 / 3.5 | p22, p32: round heads, short muzzles, chunky: pups, not miniature cows. |
| Steller sea lion bull | 4 / 4 / 4 / 4 / 3.5 / 3.5 / 4 / 4.5 | p30 against run 40444 (coordinator's keep-or-revert): the 30 degree paddle splay shows the paddles from the front (they were hidden edge-on) and props the chest as the photos do; the closed jaw is tidier. Neither reads worse: both kept. Under these close cameras the front is still a broad block (checklist 1), so it scores under round 1's 4.5. |
| Harbor seal (all) | not graded | plot 1 failed again (above). |
| Dusk (d20-d41) | read | the tan Steller and grey elephant seals carry; the dark California bull goes to a silhouette, as real ones do. |

What is left of round 1's "stacked bricks with plank flippers": on the sea lions, none from the side (one continuous neck-chest-hip
line, furred upper fore flippers); from the front the chest is still one tall brick. On the elephant seals, the segment seams and
the flat square forequarters.

### Batch r2-2 (checklist pass, offline)

Checked every view against the fauna defect checklist (FAUNA-2026-12-14.md):
1. Stacked segments: tried two-step bevel strips along the phocid torso tops (scratch build). The tilted, overlapping segments then
   showed four or five pale ledge lines down the back from the side: more stacked, not less. Rejected, not committed.
2. Box heads: the elephant bull's proboscis split in two (broad off the brow, narrower over the mouth). The sea lion heads already
   taper in two steps (snout1, muzzle) with the chin tucked. Seal eyes stay 2 x 2 dark with a catch-light (large dark eyes are the
   seals' look; the sea lions' are 1-2 texels).
3. Hard pale fields: none hard-edged; the countershading is a smooth gradient (the cows' paler throat is real).
4. Flat fur: pinnipeds are sleek; the mottle stays (stylecheck bands as round 1).
5. Pencil legs: the sea lions' upper fore flipper is now furred to the wrist (r2-1), not a dark post.
6. Tail mass: no tails; the hind flippers are present in all views.
7. Painted straps: none.
8. Juveniles: done in r2-1 (sealpup, sealweaner, sealionpup).

Run 3 (20261215-024209-35521, out reference/photos/graphics/pinnipeds/r2-game-3) carries batch r2-2 and every scenario fix.

Coordinator's verdict on run 5097: the elephant seal bull 2.5 (from the three-quarter front a cube with the head sunk into it,
a regression from run 40444's head that stuck out), the California bull's front 3, the cow's side 3.25-3.5, the Steller bull 4.

## In game, batch r2-2 and the scenario fixes (run 35521)

Out: reference/photos/graphics/pinnipeds/r2-game-3/20261215-024209-35521-fauna-pinnipeds/ (grade/ with --prev run 5097).

- shotcheck 39 PASS / 6 FAIL. Plot 1 works now (hover start), and the bear and every harbor seal shot are valid for the first time.
  Fails: p12 (the harbor pup at the left edge, moved before the freeze); p21-front and p32-34front (spawned, AI stripped, missing
  from the shot: sporadic, both passed in run 5097); w1-w3 (the pool works, but the subjects swam to its edge during the 1.5 s
  settle and sank to the floor). The pool shots now freeze at once and aim at the pool floor. floatatsurface (FloatAtSurface.cs)
  waits for the coordinator's go.
- `/entity remove e[type=*pinniped*]` answers "No matching player/entity found" (it matches only living entities); the corpses
  go with the WorldEdit purge at each pose ("324 Blocks and 1 Entities removed"). Harmless; left in.
- Harbor seal, first valid in-game grades (p10, p11, p12, d10, d11): 3.5 / 3.5 / 3.5 / 3.5 / 3 / 3 / 3.5 / 3.5. A seal from
  every side, spots and countershading read at dusk; from the three-quarter front the head is a box on a box body (checklist 2,
  10), and the pup is the adult in small with a rounder head.
- Elephant seal bull (r2-2's two-part proboscis): unchanged at 2.5 from the three-quarter front (p40-34front, -front: the cube
  with the head sunk in). r2-3 rebuilds it.

## Batch r2-3 (coordinator's list; commits 5a9bddab, 71c450e1)

- Cross-sections the vanilla bear's way (`capped` in make_pinniped.py): every torso segment (chest, middle, hip; the elephant
  bull's collar too) a wider lower box and a cap a sixth in from each side over its top 0.3, riding the segment's own pivot and
  tilt (the cap reaches half a voxel down into its block: at 0.15 the offline side views showed a see-through slit). The ledges
  are painted in the side's colour and shade (checklist 10); the wet sheen band softer and wider (a narrow strong band at the
  ledge height read as a pale line).
- Elephant seal bull: the head two voxels forward, out in front of a wide, low collar tipped front-down (the shield lower at the
  front), the chest block starting behind the collar; head width 0.55 of the chest's; the proboscis in two (r2-2).
- Sea lions: the chest's front a narrower, lower breast block (0.78 of the chest's width), so the front tapers into the neck;
  the California bull's neck narrows in two steps (taper 0.8) to a head clearly narrower than the neck.
- Otariid fore flippers: the arm flattened and leaning out 22 degrees, the paddle in two (a broad base, a narrower tip), the flats
  lighter and the edges darker.
- Seals: the hips nearly the middle's width (0.05 in), so no strip of end face shows where they meet. Tried and dropped: removing
  the covered end faces (with the tilts the next segment does not cover them; slits). The segments already overlap 2.3-2.6 voxels.
- Offline sheets: reference/photos/graphics/pinnipeds/r2/b3/. shapecheck OK; animations (idle, rest, walk, run, swim, bark, die)
  checked in filmstrips, the caps follow their segments.

Run 4 (20261215-042858-55093, out reference/photos/graphics/pinnipeds/r2-game-4) carries r2-3.

## In game, batch r2-3 (run 55093)

Out: reference/photos/graphics/pinnipeds/r2-game-4/20261215-042858-55093-fauna-pinnipeds/ (grade/ with --prev run 35521).

- shotcheck 39 PASS / 6 FAIL, all subjects that moved or vanished before or after the freeze: d20, d21 (the California bull and
  cow at the left edge or gone at dusk), p20-front (the bull turned and lay a block from the camera), and the three pups'
  three-quarter fronts (p22, p32, p42: spawned and frozen per chat.txt, absent from the shot; p32-34front also in run 35521).
  Not the assets; the cause is open (the 150 ms freeze is not holding every time).
- Pool (w1-w4): framed now, every subject lying on the pool floor (no lift until floatatsurface), with the earlier subjects'
  corpses beside them (the WorldEdit purge only clears the air above the water).

Weakest first, against the vanilla bear and run 35521 in the same crops (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx):

| Form | Scores | Evidence |
|---|---|---|
| Steller sea lion cow (and the California cow) | 3 / 3.5 / 3.5 / 3.5 / 3 / 2.5 / 3.5 / 3.5 | p31-34front: worse than 35521. The caps on the tilted chest, middle and hip show as stacked slabs behind the neck, the breast block as a separate plate, and the fore flippers leaning out 22 degrees read as raised, dislocated arms. |
| Elephant seal bull | 3 / 3.5 / 3 / 3.5 / 2.5 / 2.5 / 3 / 3 | p40-34front: the head is out in front now (the silhouette gain), but the body behind it is a cluster of slabs: the collar's cap stands up behind the head, and every ledge on the tilted segments catches the light (checklist 10's "stacked planks"). |
| Elephant seal cow | 3 / 3.5 / 3.5 / 3.5 / 3 / 2.5 / 3 / 3.5 | p41-34front: the back no rounder than in 35521; the hip's lower box shows a ledge along the flank. |
| California sea lion bull | 3.5 / 3.5 / 3 / 3.5 / 3 / 3 / 3.5 / 3.5 | p20-34front: the neck steps down to a narrower head, which helps; the front shot failed (moved). |
| Harbor seal | 3.5 (as run 35521) | caps barely show at its size. |
| Steller sea lion bull | 4 (as before) | p30: the front a broad block still; the caps add little. |

Verdict on r2-3: the elephant bull's head out in front and the California bull's neck taper are gains. The per-segment caps are
not: on tilted segments they read as planks in game, as checklist 10 warns. The 22 degree fore flipper lean reads as raised arms.
Proposed r2-4: keep the head-forward bull and the neck taper; take the caps off the tilted middle and hip segments (keep one
on the chest only, the front-facing block, where it rounds the front view), drop the collar's cap, and bring the flipper lean
down to about 8 degrees with the tapered paddle kept.

## Batch r2-4 (trial)

Approved as a short trial: the California cow and the elephant bull only, side, three-quarter front and front
(tools/clientrig/scenarios/fauna-pinnipeds-trial.yaml, `make_pinniped_scenario.py --trial`; shot names as in the full run so
gradesheet --prev 55093 pairs them). If they read better, r2-4 goes to every form in the next full run.

- Caps: only the chest keeps one (the front-facing block). The middle, hip and collar caps are gone. Rounding is painted instead:
  side shading without ledges, and a top band on the middle and hip flanks darkened up to 14% where the cap was. Any remaining
  ledge (an up face of the capped chest) is painted at the brief's 0.74 of the side value.
- The breast block is merged back into the chest (it read as a separate plate).
- The otariid fore flippers lean out 8 degrees, not 22. The tapered paddle stays.
- Kept: the elephant bull's head out in front, and the California bull's neck taper.
- Sea lion cow posture, fitted to a photo overlay. The photo is californiasealion-cow-trueside-3.jpg (a hauled-out cow in pure
  profile, La Jolla), scaled to our offline side render, with rump and ground matched. The overlays are in
  reference/photos/graphics/pinnipeds/r2-overlay/:
  - cow-overlay-r2-3.png: the old idle lift (chest -30, neck +3, head +12). Height/length is 0.65 against the photo's 0.77. The
    neck slopes back, the head sits low, and the chest front leans back.
  - cow-overlay-variants.png: four lifts compared.
  - cow-overlay-r2-4.png: the chosen lift (chest -26, neck -24, head +32), height/length 0.73. Compared with a steeper chest
    (-40), the chest front comes forward and the neck stands nearly upright with the head on top.
  - Still short of the photo: our head sits about a head-length behind and below the real one, and the neck is thinner. That is
    the shape's neck length and head size, not the pose, so it is left for after the trial.
  - The lift is shared by every non-male sea lion (Steller cows and the pups).
- Rig (from the coordinator, after run 55093):
  - The brief's shy-animal freeze is used for every land pose: spawn and `rmbh taskai` with the camera 25 up, then the same
    `/rw tp` and drop back.
  - The time is set and stopped before every pose, and the weather set to clear sky.
  - Before each pool spawn, every pinniped code is removed by its own `/entity remove`.

### Queued, and the decisions while it waits

- Trial run 20261215-062137-27972-fauna-pinnipeds-trial, output reference/photos/graphics/pinnipeds/r2-game-5. After it:
  shotcheck, then gradesheet --prev 55093.
- Steller bull: he takes r2-4 with every other form, with no per-form exemption (coordinator).
  - Offline, comparing his r2-3 build (2b0fa0e7) with r2-4: his shape's pose and silhouette are unchanged, since his idle lift
    is his own.
  - What changes on him: no middle or hip cap, the painted top band, the flipper lean at 8 degrees, and the breast block merged.
    His three-quarter view reads a little cleaner.
  - His in-game check is the next full run. If his side or three-quarter view drops below 4 there, he is exempted then.
- The shared cow lift (-26, -24, 32) also moves the Steller cow and both sea lion pups. All three were checked offline against
  photos (stellersealion-cow-sitting-1, stellersealion-adult-side-1, californiasealion-pup-sitting-1). They show the chest up,
  the neck near upright and the head level on top, which matches. The pup's silhouette barely changes from r2-3.
- r2-5, the cow's neck and head, fitted to the same overlay. It is in the generator only (b247c88b) and approved.
  - Neck: length 3.6 to 4.8; half-height 2.6 to 2.9; half-width 2.7 to 3.0.
  - Head: about 1.25x (length 3.4 to 4.4, height 2.9 to 3.9), with the snout, muzzle and eyes moved forward and scaled with it.
  - The head now sits at the photo's position and size. The chest front is still a little behind the photo's bulge.
    Height/length is 0.81 against the photo's 0.77. Overlay: reference/photos/graphics/pinnipeds/r2-overlay/cow-overlay-r2-5-neck-head.png.
  - The Steller cow shares the shape at 1.2x. The bulls' shapes are byte-identical with r2-4.
  - The shapes regenerate only after run 27972 shows "Build succeeded". r2-5 goes into the next full run only if the trial
    reads better.
- floatatsurface: not adopted until the otters' run rules.
- floatatsurface confirmed (coordinator, from otters run 52257: a sea otter spawned 1.5 below the surface with its AI off rose
  within 3 s and held at +7 s).
  - Adopted in the next full run, not the trial: the server behaviour "realworldassets.floatatsurface" with "depth", placed
    after controlledphysics, as in entities/animal/seaotter-adult.json.
  - Depth per form, from its float line, never below 0.152 (the swim-threshold floor). It is set after reading the otters'
    adoption paragraph in docs/reviews/graphics/otters-r1.md.
  - The full run gains a deep-pool float check: each subject spawned near the pool floor with its AI off, with shots at +3 s
    and +7 s.
  - Not written into the tree until run 27972 has built.

## Trial run 27972 (r2-4: the California cow and the elephant bull)

Out: reference/photos/graphics/pinnipeds/r2-game-5/20261215-062137-27972-fauna-pinnipeds-trial/. The grade crops in grade/
sit beside run 55093. No exceptions.

shotcheck: 6 PASS, 0 FAIL. The shy freeze (camera 25 up) held every subject.

Coordinator's read:
- **California sea lion cow: about 3.4, up from 3. r2-4 reads better.**
  - The posture is right: chest up, neck near upright, head level on top. It reads as a sea lion, not a reclining dog.
  - The chest and neck form one tall column with a small head on it. r2-5 addresses that.
  - The fore flippers read as thin sticks.
- **Elephant seal bull: about 3, flat across two runs.**
  - The side view is a row of crates: each segment a different height, with a seam and step between them. The chest block
    stands above the back.
  - The three-quarter front shows outer slabs on the flanks.
  - Under methodology review 3's rule (under 0.25 gain over two runs), he gets a rebuild.

## Batch r2-5 (full run): r2-4 on every form, the cow's neck and head, the bull rebuilt, floatatsurface

- r2-4 rolls out to every form (it was already in the shapes of all forms). The Steller bull takes it too: if his side or
  three-quarter view drops below 4, he gets exempted.
- Sea lion cow and Steller cow, approved before the trial:
  - Neck 4.8 long (was 3.6), deeper and wider.
  - Head about 1.25x, fitted to the overlay (cow-overlay-r2-5-neck-head.png).
- Sea lion cows' and pups' fore flipper tips 1.5x wider (as broad as the blade's base). The bulls' flippers are unchanged.
- **Elephant bull rebuild (`elephant_bull()` in make_pinniped.py)**, side fitted to elephantseal-bull-trueside-2 (a bull lying
  flat, beglib, CC BY-SA 3.0), matched nose to flipper tip and on the ground line:
  - Overlays: reference/photos/graphics/pinnipeds/r2-overlay/bull-overlay-r2-4.png (before) and bull-overlay-r2-5.png (after).
  - Top line as a fraction of the length, at tenths from the nose:

    | Version | Top line |
    |---|---|
    | Photo | 0.14 0.17 0.19 0.23 0.24 0.235 0.22 0.18 0.14 0.07 |
    | r2-4 | 0.17 0.27 0.27 0.24 0.30 0.30 0.27 0.26 0.21 0.16 |
    | r2-5 | 0.09 0.18 0.21 0.23 0.24 0.23 0.20 0.17 0.12 0.08 |

  - Four long torso segments, all of the chest's section (half width 5.2, height 8.8): the shield falling to the head,
    the level chest at the high point, the middle and the hip falling to the tail. Each is tipped about the joint's top edge
    (shield 17 degrees nose-down, middle 16 and hip 32 tail-down), so they meet at the same height and width at every joint.
    The back line bends instead of stepping.
  - Each block ends where the next one's top leaves it. A corner past the joint stood up as a step in the first try.
  - The parts this puts under the belly line sit in the sand. The tail reaches a voxel into the hip, so no notch opens
    under the joint.
  - No caps and no flank boxes. The folds are painted on the shield and chest sides: one texel wide, 20% darker, wavy. The
    back and the shield's front are darkened toward the side edges for the rounding.
  - The head sits out in front and low (the chin on the sand, its top 1.3 under the shield's), about 0.58 of the chest's
    width. It is a wedge: a crown box narrower than the cheeks, then the snout and muzzle, each narrower and lower. The
    proboscis hangs over the mouth in two steps.
  - Every animation (idle, rest, stand, walk, run, swim, bark, die) was checked in offline filmstrips. When the bull rolls
    over in die, the sand-hidden part shows as a broad belly.
  - Offline three-quarter and front views: reference/photos/graphics/pinnipeds/r2-overlay/bull-r2-5-offline-three-front.png.
    The fit render also shows the parts under the sand. Seen from the front, the shield is still a broad square behind the
    head, softened only by paint.
- **floatatsurface** (server behaviours only, after controlledphysics, `depthByType`):
  - Depth is 0.66 x the selection box height - 0.125 + 0.05, never under 0.17. That is just above the swim threshold from
    otters-r1.md. Values: harbor seal 0.29/0.26/0.17, California sea lion 0.82/0.52/0.22, Steller sea lion 0.95/0.78/0.29,
    elephant seal 0.92/0.55/0.22.
  - The seals then show the head and a strip of back.
  - The sea lions' selection boxes are their sitting height, so they cannot ride higher. Their lying bodies sit just under
    the surface.
- **Scenario:**
  - The float check replaces the old pool shots. The pool is 3 deep over a sand floor, and each adult (harbor bull,
    California cow, Steller bull, elephant cow) is spawned 0.2 over the floor with its AI off at once. Shots at +3 s and
    +7 s, each with its own plate.
  - The subjects are removed before the kill, since kill leaves corpses and remove takes only the living.
  - Dusk poses set 18:45 before every pose (the per-pose time set had reset them to 11:00).
- **Shared-fault pass (methodology review 4):**
  - Heads: the bull got the crown wedge. The sea lion and seal heads already taper in two steps (head, snout, muzzle, each
    narrower and lower).
  - Ears: the sea lion ear nubs are 0.6 high on heads 2.9-3.9 high (0.15-0.2), as in the photos. Seals have none.
  - Slabs: no caps remain but the chest caps of the forms other than the bull.
- **Checks:**
  - shapecheck: clean.
  - densitycheck pinniped: 0 findings.
  - stylecheck entity pinniped: 0 numbers out of band, vd 9.3-15.0.
  - assetcheck: 0 orphans.
  - scenariocheck: 46 spawns, 0 unknown.
  - The sea lion bulls' and the Steller bull's shapes are byte-identical with r2-4.

## In game, batch r2-5 (run 21673)

The run hit the rig's 25-minute limit at step 1226 (exit 124), so the float check never ran. The queue copies a timed-out
run's console and bot logs straight into the out dir (queue-impl.sh), which is why there is no run-id folder:
reference/photos/graphics/pinnipeds/r2-game-6/ (bot/ holds the shots, grade/ is beside 55093).

shotcheck: 35/39. The fails:
- p21-front: the California cow at the bottom edge.
- p40-side: the elephant bull touching the left edge. His shape was centred as 33 long while it spans -2.0 to 33.4, so he
  sat 0.8 block nose-ward of his position.
- d20 and d31: dusk subjects at the left edge, drifting after the freeze.

Coordinator's grades:

| Form | Grade | Read |
|---|---|---|
| Elephant seal bull | 3.4 (up from 3) | The rebuild helps: one mass with a proboscis. The forequarters are still a flat-topped crate with a hard dark top edge in front of a sloped back. |
| Steller sea lion bull | 3.5 | The trunk boxes are slabs with hard seams. |
| Harbor seal | 3.4 | The head is a cube, the muzzle a square pale plate with a nose dot. |
| California sea lion cow | 3.2 (down from 3.4) | r2-5's neck became a vertical chimney with a small head on top. |

## Batch r2-6 (methodology review 5: overlay first, paint the volume, one-texel steps)

**California cow's neck.** Overlay first, on a flat-coloured side render against californiasealion-cow-trueside-2
(Rhododendrites, CC BY-SA 4.0, a cow sitting up). Overlays are in reference/photos/graphics/pinnipeds/r2-overlay/:
cow-overlay-r2-5-on-trueside-2.png (before), cow-overlay-r2-6-variants.png, cow-overlay-r2-6.png (chosen).

Measured on the photo, beside ours:

| Measure | Photo | Ours |
|---|---|---|
| Neck depth at the root / chest depth | 140/225 = 0.62 | 0.75 |
| Neck depth under the head / chest depth | 85/225 = 0.38 | 0.53 |
| Head, nose to the back of the skull / body length | 115/495 = 0.23 | 0.21 |

- The neck is three segments of 3.6, the upper two each narrower: 0.85 and 0.7 of the root's section, so each step is under
  a texel a side.
- The segments bend forward (rest -24, -6, -2; the idle lift chest -28, neck -24, head +32), so the back line slopes from
  the shoulders to the head as in the photo and the head is carried in front.
- The steps' end faces are painted at the ledge factor (0.74 of the side value).
- The chest runs 2.2 further forward, since the photo's breast bulges out under the throat.
- The head stays at r2-5's size, which matches the photo's.
- The photo's neck axis is only about 15 degrees off vertical (an alert cow). The forward lean comes from the taper and the
  bend. Steeper than this, the head dropped below the photo's (variant A).

**Elephant bull.**
- One tier on the chest for the hump: half a voxel above the back, inset 1.0 at the sides and 0.6 at the ends. Its top is
  painted as the back and the ledge beside it at the ledge factor.
- The dark top band on the sides is gone, replaced by the value gradient below.
- The crown step is cut to one texel.
- The shape is now centred on its true span (the framing fail).

**All heads.**
- A wedge: a crown tier one texel high, inset half a voxel on every side, so the cheeks are the widest.
- The seals' muzzle front loses the pale plate. Its pads are a shade paler, with darker whisker-pit dots. The nostrils are
  two mid-dark commas: one texel at the top edge each, with the tail curling back over the top. A lower texel in front made
  a face.

**Young eyes.** One texel (0.5 voxel) at 0.55 of the head ground, no black, on all three pup shapes (review 5).

**Trunks (paint the volume).**
- One vertical value gradient over the whole body height, about +8% at the back to -12% at the belly, on the torso, neck
  and shield. The backs are lightest along the spine with a soft fall-off to the flanks.
- 1-texel darker rims on the back edges of the shoulder and haunch.
- The otariid hips sit at most 0.45 inside the middle.
- The remaining chest caps step one texel (half a voxel), not 30% of the height.

**Scenario.**
- Three runs, since scenariocheck estimated the plates alone at 30 minutes:
  - plates-a: the bear, the harbor seals and the California sea lions (about 17 min);
  - plates-b: the Steller sea lions and the elephant seals (about 16 min);
  - water: the float check first, then dusk (about 16 min).
- A 3-second wait after every camera drop.
- The dusk lens 6 degrees wider.

**Checks.**
- shapecheck clean.
- densitycheck pinniped: 0 findings.
- stylecheck entity pinniped: 0 out of band.
- assetcheck: 0 orphans.
- scenariocheck: every file 0 unknown.

Rig, after the coordinator's answer:
- Queued: water 20261215-085711-50479 and plates-a 20261215-085715-50495, both before the freeze change below.
- The coordinator accepted the photo's 15-degree neck.
- The proven freeze now runs on every land pose, in 40 ms cmdseq steps (otters r7, lagomorphs batch 8), in this order:
  1. `stoptask` on each moving task: by id (fleeland, fleeswim, tosea, haulout, wanderswim, wanderland), and by code for the
     tasks without an id (stayclosetoentity, seekentity);
  2. `rmbh taskai`;
  3. `stopanim` on walk, run, swim and swimfast.
- plates-b is the first run with this freeze. plates-a gets it next batch.
- Fix for another agent (commit 253d1bf5): fleeswim now lists "orca-*" in pinniped.json directly. The whales agent's patch
  (whales-orca-prey.json) added it at the index `/server/behaviors/9/...`, and the floatatsurface behaviour added in r2-5
  moved taskai, so that patch failed.

## In game, plates-a r2-6 (run 50495)

Coordinator's grade (run 50495 against r2-game-6, run 21673): 17 of 17 frames pass.

| Animal | Grade | Before |
|---|---|---|
| Harbor seal male | 3.5 | 3.4 |
| Harbor seal pup | 3.4 | — |
| CA sea lion female | 3.3 | 3.2 |
| CA sea lion male | 3.4 | — |

What improved:
- Harbor seal: the torpedo taper to the head, the spotting, and the pup's small, soft eye.
- CA female: the head, with a narrow muzzle, a real eye and a proper head-to-neck angle.

What was still wrong:
- The CA cow's three neck segments read as an accordion, with a ledge at each joint.
- The CA bull's crest read as a tan box sitting on his head like a hat.
- The harbor seal showed a hard vertical edge between trunk segments in the side and 3/4 views. Its head read as a forehead
  box over a muzzle box.
- The harbor pup had the same trunk seams.

## In game, plates-b r2-6 (run 50626) and water (run 50479)

Coordinator's grade for plates-b (run 50626 against r2-game-6): 11 of 16 frames pass. The run took 42 queue minutes.

| Animal | Grade | Before |
|---|---|---|
| Steller male | 3.45 | 3.5 |
| Steller female | 3.3 | — |
| Elephant seal bull | 3.4 | 3.4 |
| Elephant seal pup | 3.35 | — |

Frames that failed:
- Empty: the Steller male's and the elephant bull's side.
- Off-frame or tiny: the Steller pup's 3/4, and the elephant cow's 3/4 and side (0.3% of the frame).

What was wrong:
- The Steller cow's neck is the same three-segment accordion as the California cow's (it is the same shape).
- The Steller bull's neck and mane read as one huge cube with a small face stuck on the front.
- The elephant bull has a flat plate along his back like a lid, and his proboscis is three stacked boxes.
- The weaner's front steps down in three tiers. Its small, soft eye is good.

Water (run 50479): 16 of 16 pass.
- The float check passes for all four species. The 3 s and 7 s boxes match within a few pixels: each animal is stable at the
  surface, head and shoulders out and the body under. The sea lions' float depths stay as they are.
- The harbor seal's and the cow's cameras (5.0 and 5.5 from the pool's centre, inside its radius of 5) shot from under the
  water.
- The dusk set reads fine. The cow's accordion neck shows plainly at dusk too.

## Batch r2-7 (plates-a, plates-b and water lists in one batch)

**Sea lion cows' neck** (California and Steller cows, one shape).
- Two segments, not three.
- The upper segment sits one texel (0.5 voxel) inside the lower on every side (2.5 of 3.0). It reaches 1.8 voxels down into
  the lower segment and bends 8 degrees at the joint, which is r2-6's two bends together.
- Both segments are 5.4 long, so the head stays where r2-6 had it.
- One ledge is left, at LEDGE_K.
- The neck's sides fade from the throat (-12%) to the nape (+8%), eased. The fade is measured on the root segment's section
  for both segments, so it runs on across the joint.

**California bull's crest.**
- The box is one texel high and inset on every side of the crown, with its top at LEDGE_K.
- It is painted like the head. The pale comes from a forehead fade centred on it: up to 75% of the crest colour, fading out
  over two to three voxels back, forward and down into the dark head.

**Steller bull's neck and mane** (measured on stellersealion-bull-side-1).
- In the photo, the neck under the head is about 1.45 times the head's length deep, and about 2.2 times at the shoulders.
  The head is about 0.73 of the neck's width. Ours was 0.46.
- The neck is now two overlapping segments, the upper one texel inside the lower on every side, so the mane tapers toward the
  head.
- The head is as long as before (5.2 with the muzzle) but 5.0 wide (was 3.7) and deeper. Its muzzle and snout step are
  scaled with it, each step at most about a texel.
- The head is set a voxel back into the upper neck, so the face comes out of the mane rather than sitting on it.
- The mane is painted darker toward the head (#8f6c45, up to 55%), fading into the body colour toward the chest.

**Elephant bull.**
- The r2-6 hump tier is removed, since it read as a lid. The back's rounding is all paint now.
- The proboscis is two boxes: the trunk, and its tip one texel narrower a side and standing 0.4 out. The muzzle box between
  the snout and the trunk is gone.

**Seal heads** (harbor seal, elephant cow, weaner).
- One head box (with its crown) and one muzzle step. The muzzle is one texel in on the top, sides and bottom, and stands 1.0
  out in front.
- The rounding is painted:
  - the muzzle colour fades back over the front of the skull;
  - the muzzle's front darkens toward its edges (up to 14%);
  - the skull's strip beside its crown is at LEDGE_K.
- An intermediate three-tier version was tried offline. Its front read as nested frames, and the coordinator then marked the
  weaner's three tiers down. It was dropped.

**All trunks: one gradient across the joints** (new-turtles' approach for its shells).
- The trunk blocks' profile, value gradient, spots and grain are now taken at each texel's rest-pose position with the
  block's tilt applied (`world_points`), not in the block's own untilted frame. Before, the same point on the flank came out
  at different heights in two blocks tilted apart, so the gradient and the spots jumped at every joint.
- The r2-6 one-texel dark rim on the back edge of the chest and hip drew a hard vertical line down the seals' flanks. It is
  gone on the seals. On the sea lions it is now a soft 8% fade over 1.5 voxels, mid-flank only.
- Harbor seal, elephant cow and weaner: a second collar tier half way between the collar's and the chest's widths. The front
  now tapers from the chest to the head in steps of about a texel a side. Before, the chest's front was a wall round the
  collar.

**Scenario** (Rig notes and rig c32ecbea).
- Every land pose follows the lagomorphs' proven pattern:
  - the far freeze over the plot centre (camera 25 up; the animal spawned and frozen there);
  - `/entity locateg`, then ShotBot's `orbit` puts the camera d blocks from the frozen animal, at 90, 45 or 0 degrees round
    from its nose, its feet 0.67 over the animal's, and aims on it;
  - the shot, then the animal removed and the plate shot from the same camera.
- No drop and no 3 s wait.
- On land the freeze skips the swimming tasks and animations.
- Water: the harbor seal's and the cow's cameras at 6.5 and 7.0, out of the pool, with a narrower lens.
- Three files, each under scenariocheck's recalibrated 20-minute limit:

| File | Contents | Estimate (min) |
|---|---|---|
| plates-a | bear, harbor seals, California sea lions | 16.0 |
| plates-b | Steller sea lions, elephant seals | 15.4 |
| water | the float check, then dusk | 15.2 |

**Checks.**
- shapecheck clean.
- densitycheck pinniped: 0 findings.
- stylecheck entity pinniped: 0 numbers outside vanilla's bands (vd 9.2-15.3).
- assetcheck: 0 orphans.
- scenariocheck: 0 unknown in every file.
