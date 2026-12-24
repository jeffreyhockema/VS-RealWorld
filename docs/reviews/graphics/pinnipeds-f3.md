# Pinnipeds, fauna rework 2026-12-21 (agent pinnipeds)

Harbor seal (adult, pup), Steller sea lion (bull, cow, pup), California sea lion (bull, cow, pup), northern elephant seal (bull, cow,
pup). Brief: FAUNA-REWORK-2026-12-21.md. Before: harbor seal 3.55 / pup 3.4, Steller 3.45 / 3.3, California 3.4 / 3.4, elephant bull 3.35 /
pup 3.35 (pinnipeds-r2.md, FAUNA-REVISIT.md).

## Files

- `tools/assets/fauna/make_pinniped3.py` (new): the eight shapes, their animations and the twelve skins, rebuilt. `--out DIR` writes
  to a scratch folder for trials. `make_pinniped.py` keeps its helpers (equids, badger, lagomorphs, mustelids and others import
  FACE_DEF, NORMAL, PPV, TEX_DIR...; its old `rig()` and `paint()` are left in place, unused), and its `__main__` now runs
  make_pinniped3, so running either writes the rework.
- `make_pinniped_sheet3.py` (new): offline sheets, each skin in the idle at its in-game size from the side, three quarters and the
  front, beside the round-2 bottlenose dolphin and vanilla's brown bear at the same pixels per block.
- `make_pinniped_scenario3.py` (new) writes `tools/clientrig/scenarios/fauna3-pinnipeds.yaml`.
- Unchanged: the entity (`make_pinniped_entity.py`, `pinniped.json`): codes, variants, texture keys, sizes, drops, spawns, AI, sounds.
  Shape file names, skin names, animation codes and the animated element names (belly chest neck head hip jaw foreL/R foreTipL/R
  hindL/R hindTipL/R) are the released ones.

## How vanilla builds it, and what was taken

Vanilla has no seal. Nearest: the brown bear (head and neck), the wolf, and for a smooth spindle the round-2 dolphin (4.5).

- **Bear head**: one head box 8.5 x 7.6 x 7.2, a mouth box 3.5 x 2 x 4.8 tilted 14 degrees with a nose bridge on it tilted 16, a
  small nose box, cheeks as slabs turned out 15 degrees, ears turned 22.5. Neck one big box tilted -15, head +11. Taken: **one
  skull box and one muzzle box**, the muzzle tilted down from the skull, a chin under it; no stacks of tiers.
- **Bear and wolf bodies**: few large boxes, each at its own small angle; the outline comes from the angles.
- **Dolphin** (dolphins-f2.md): each section a full-width middle split into a left and a right half turned to the taper seen from
  above, a narrower back slab on the back line and a narrower belly slab on the belly line. Taken for every pinniped body.

## Construction

- **Spine**: nodes (x, y, depth, half width) from the back of the head to the tail, in the pose the animal is seen in most: a seal
  lying in a slight banana, a sea lion sitting up on its fore flippers with the neck curving up, the elephant bull half reared on
  his fore flippers (elephantseal-bull-side-1). Each span is one frame turned along it holding the dolphin's four boxes; where the
  spine bends by more than 3 degrees a knuckle of the same three tiers, turned half way, closes the wedge on the outside of the bend.
  Sea lions and the bull are built sitting or reared, so the idle needs no big joint turns (the old idle turned a lying body up by
  28 degrees, which opened the joints).
- **Heads**: skull + muzzle (+ chin, + eyes). The eye is a 2 x 2 texel box on the skull's front corner, a hair proud, so it shows from
  the side, the front and three quarters, with a pale ring painted round it (round 2, methodology 4). Sea lions: ear flaps as thin
  slabs turned back and out. **California bull's crest**: no separate box (it read as a hat): the skull is taller and the muzzle set low on
  its front, so the forehead rises steeply; the crown's front is painted pale tan, fading back and down in steps. **Elephant bull's
  proboscis**: two slabs, from the brow forward and down at 38 degrees, then hanging at 78 degrees in front of the mouth to below the chin,
  darker than the face with wrinkle bands.
- **Flippers**: slabs along measured 3D directions. Seals: a short upright plate on the flank angled back and out; the hind flippers held
  together behind, each a fan of two lobes (one up, one down 16 degrees). Sea lions: a broad arm down and a little forward from the
  chest, the paddle flat on the ground pointing forward and out; the hind flippers turned forward and out under the hips. The game turns
  Rx Ry Rz (Rz first): a run along the body is pitched then yawed, a run mostly down (a sea lion's arm) pitched then rolled, so its width
  stays along the body (yawed, it turned edge-on and read as a post).
- 52 to 65 boxes with faces a shape (vanilla's bear has about 100, mostly teeth and claws); 14 animated joints.

## Skins

Painted from 3D: each texel's position on the body (along the spine, round the cross section) sets its tone, so the countershade,
the spots and the strokes run across every seam. Countershade in two narrow blends broken by noise (a hand-drawn edge, not an airbrush);
fur strokes stretched along the body, quantised; dark coats get an added step as well (stylecheck "flat"). Harbor seal spots: round
blotches in three sizes (2, 3 to 4, and 4 to 5 texels), sampled 2 x 2 a texel and quantised to half tones so corners round off; no two
spots closer than their radii (no letters); pale rings only round large spots on the back. Elephant bull: a pink-grey bare shield over
the neck and chest with dark wavy creases and pale slanting scar streaks. Steller bull: the neck rusty, darker toward the head.
California bull: dark chocolate, a few pale neck scars, pale forehead.

## Sizes

The entity's sizes are unchanged (set from MODEL_LEN). The rebuilt shapes are a little shorter than the old ones: in game the harbor
seal is about 1.7 m (was about 1.85), the elephant bull about 4.3 m (was 4.4), the sea lions sit about as before.

## Checks (round 1)

- shapecheck: clean. densitycheck pinniped: 0. assetcheck: 0 orphans. scenariocheck: 0 unknown, about 12 minutes.
- stylecheck entity pinniped: 0 numbers outside vanilla's bands (vd 6.5 to 18).
- stepcheck: 67 findings, all three kinds the dolphin has by design: a middle half "proud" of the other half (one rounded section in two
  turned boxes), the back slab over the middle (the round cross section), and the muzzle and chin as a "muzzle plug" (the bear's mouth box
  is one too).
- validate: one problem, `lang: key hoe-slab`, not ours.
- `git diff --stat`: only the eight pinniped shapes, the twelve skins and make_pinniped.py of ours changed.

## Offline self-grade (round 1; offline runs about 0.1 high)

Sheets: reference/photos/graphics/pinnipeds/f3-offline-1/ (untracked). Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx.

| form | grade | weakest |
|---|---|---|
| harbor seal | 4.3 / 4.3 / 4.2 / 4.0 / 4.1 / 4.1 / 4.0 / - , about 4.15 | spots still squarish blocks up close; the skull a plain box |
| harbor pup | about 4.05 | reads as a smaller adult with a bigger head |
| elephant bull | 4.2 / 4.2 / 4.2 / 4.0 / 4.2 / 3.9 / 4.0 / -, about 4.1 | the head a big box; fore flippers still post-like from the side |
| elephant cow, pup | about 4.05 | plain coats |
| California bull | about 4.0 | pale forehead may still read as a lid on top |
| California cow, pup | about 4.1 / 4.0 | the arm reads as a front leg in three quarters |
| Steller bull | about 4.0 | the mane hardly shows; neck thick enough now |
| Steller cow, pup | about 4.05 / 4.0 | |

Not checked: anything in game (light, seams, the eye at distance), the swim and walk in game, water floating, dusk.

## Rig

Run 1: `fauna3-pinnipeds.yaml` (dolphin cow side as yardstick; harbor seal 3/4; harbor pup 3/4; California bull side; California cow
side; Steller bull side and 3/4; elephant bull side and 3/4; elephant pup 3/4). Output reference/photos/graphics/pinnipeds/f3-1.
Each subject frozen with /rw freeze and teleported back on its mark, its own camera distance and lens.

## Round 2 (after run 20261221-141111-3549)

Grades from the coordinator, in game: harbor seal 3/4 4.0, harbor pup 3.9 (mouth reads as a black slot), California bull side 4.0,
California cow 4.0, Steller bull 3.8 (pale tan head, a box face from the front), elephant bull 4.0 side / 3.9 3/4, elephant pup 3.9.
Largest fault, common to all: the trunk reads as a row of separate armoured segments, like a pill bug, with edges, steps and light
rim lines at each joint.

Fix (only this one):
- Fewer, longer spans: true seals have one neck span and three for the trunk (chest, belly, hip); sea lions and the elephant bull
  have two neck spans and three for the trunk. The knuckle boxes at each joint are gone.
- Mitres: where the spine bends, each tier's outer edge (the middle halves, the back slab, the belly slab) is carried on until it
  meets the next span's same edge. The overlap comes from the bend angle (the line intersection, convex side only, capped at 2.5),
  and the plan taper adds W·tan(|Δφ|/2), as the snakes of round 2 did. At the neck, chest and hip joints every tier keeps at least
  0.6 of tongue so nothing opens when the animation bends them.
- No lighter rim: the trunk's end faces are painted 0.8 of the side colour, not lighter, and the small ledges where one middle half
  stands proud of the next are 0.74, so the coat runs on across a joint.
- Element counts fell: seal 31 faced boxes, sea lions 35, elephant bull 37.

Checks on the tree: shapecheck pinniped 0; stepcheck 56 findings, all the by-design kinds (middle halves proud of each other,
back and belly slabs over the middle, the muzzle plug); densitycheck 0; stylecheck entity pinniped 0 numbers outside vanilla's
bands; assetcheck 0 orphans; scenariocheck 20 spawns, 0 unknown, estimated 12 min; `git diff --stat` only our files.

Offline, in game-like light (California bull, harbor seal, elephant bull, zoomed 3/4 and side): the plates and rims are gone;
the body reads as one tapering roll. Left: small pokes (about 0.27 voxel) on the inside of the bend at the throat, and in the rest
and swim poses a small step at the chest/belly joint on the sea lions.

Not fixed this round (one fault per round): the pup's mouth slot; the Steller bull's pale head and box face; the Steller neck
scars reading as pale spots; a small pale ring halo on the harbor seal's back.

Run 2: `fauna3-pinnipeds.yaml` with the Steller cow (3/4) and the California pup (3/4) added; the Steller and elephant bulls keep
only their side views to stay inside 12 minutes. Output reference/photos/graphics/pinnipeds/f3-2.

## Round 3 (after run 20261221-142740-6591)

Grades from the coordinator, in game: California bull 4.15, cow 4.15, pup 4.0; harbor seal 4.05 (two long ridges along the back
still read as plates); harbor pup 3.95; Steller bull 3.9 (the side still shows plates); Steller cow 3.9; elephant bull 4.1;
elephant pup 3.95. The trunk fix held on the sea lions. Largest fault now: the heads and faces. The eyes were black boxes standing
out on the skull's corners like goggles; a wide black slot across the muzzle front read as an open box mouth; the Steller's head
was a pale tan box over a darker neck and read as a monkey face from the front.

Fix (only the heads):
- A rounded skull: a core box, a wider and lower cheek box, the two long top edges and the two front corners cut by 45-degree slabs
  (browL/R, cheekL/R). Six boxes for the skull instead of one; stepcheck's "skull proud of cheeks" steps are the notches the slabs
  cover.
- The eyes are painted flush on the front corner slabs, high on them: 3 texels across the slab (about 2 as seen from the side or the
  front, since the slab is turned 45 degrees) by 2 tall, a soft darker rim above and below, one dull glint. The eye boxes are gone.
- The muzzle is no wider than the skull's front (Ws - c + 0.05), so it no longer hides the eye's inner edge; the harbor seal's is
  a little narrower, the California cow's narrower and more pointed (corner cut 0.8 on her smaller head).
- No dark band or nostril blocks on the muzzle front: only a thin darker mouth line low on it (x0.82); the nose is a faintly darker
  pad on the muzzle's top front edge with two one-texel nostril marks set apart.
- Steller: the head painted to match the neck (bull #86633d, cow #a8875c), the muzzle a shade lighter, the whisker pads toned down;
  the bull's skull broader (half width 2.7) and the muzzle shorter (2.0), for a broad, blunt, bear-like head.
- Ear flaps a shade under the head's colour (a near-black ear right behind the eye read as a second eye).

Checks on the tree: shapecheck pinniped 0; stepcheck 62 findings, the by-design kinds plus the covered skull/cheek notches and
"head chain 8 boxes" warnings (limit 6); its painted-eye heuristic flags dark spots on the skull's sides of other skins (seal spots),
not eyes; densitycheck 0; stylecheck entity pinniped all ok; assetcheck 0 orphans; scenariocheck 20 spawns, 12 min.

Offline crops (three quarters, front, side) of the harbor seal, harbor pup, elephant bull, Steller bull and cow and the California
bull and cow: the eyes read as dark, set-in eyes from all three views; no mouth slot; the Steller head is the neck's colour.

Not fixed this round: the Steller's side plates and the harbor seal's back ridges (the coordinator: later).

Run 3: `fauna3-pinnipeds.yaml`, the Steller bull now from three quarters in front instead of the side. Output
reference/photos/graphics/pinnipeds/f3-3.

## Round 4 (after run 20261221-144620-8617)

Grades from the coordinator, against the dolphin (4.5) in the same run: harbor seal 4.1, pup 4.0; California bull 4.2, cow 4.2,
pup 4.05; Steller bull 4.0, cow 4.0; elephant bull 4.15, pup 4.0. Two rounds moved under 0.25, so the approach to the trunk
changes. The Steller's tan head is right; the eyes still read as black slots under a brow ledge (not this round).
The one fault: the trunk is a crate of flush slabs whose edges show (Steller stair-step side plates with gaps, flat box lids with
seams on the harbor seal and elephant pup, 3 x 3 spot blocks that make the slab grid stand out).

Fix (the trunk build, all four species, adults and young):
- The middle halves, back slabs and belly slabs, and the mitres between them, are gone. The trunk and neck are a chain of six boxes,
  each one box all round (`seg0`..`seg5`), cut at the pivots: seals neck, chest, belly in two, hip in two; sea lions and the
  elephant bull neck in two, chest, belly, hip in two. Each box takes the spine's depth and width at its middle.
- A spindle: the fattest box is the root (mid-body on the seals, the shoulders on the sea lions); every box away from it is at
  least a texel a side smaller than its neighbour (a half-texel step read as a seam line offline) and tucked into it: it reaches
  0.6 + half depth x sin(bend) into the bigger one, whose face over it is dropped; the bigger box runs on past the joint by its half
  depth x tan(bend / 2), so no wedge opens on the outside of a bend.
- Each box hangs from the pivot of its stretch (neck, chest, belly, hip), so the keyframes are untouched; no nesting is added
  (each box a direct child of its pivot).
- Skin: a soft countershade down the flank (two wide blends in sixths, less noise) instead of the narrow stepped blends; the
  ledge and plate darkening are gone, only a box's end ring is a step darker (x0.85).
- Harbor seals: spots small and sparse (80 / 70 / 55 instead of 170 / 150 / 110), dots of 1 to 2 texels and on the back some
  rings, a dark one-texel ring round a pale middle.
- Steller bull: no pale scar speckle.

Note: the round-2 dolphin generator (make_dolphins.py) is itself built from middle-plus-back-and-belly sections, the build this
round replaces; the nested chain follows the coordinator's description and vanilla's wolf and bear.

Checks on the tree: shapecheck pinniped 0; stepcheck 17 findings, none on the trunk (56 before), all on the head (the covered
skull/cheek notches, the muzzle plug, the 8-box head warning) plus the painted-eye heuristic on other skins' skull spots; densitycheck
0; stylecheck 0 numbers outside vanilla's bands; assetcheck 0 orphans. Element counts: seals 24 with faces (34), sea lions 24 (38).

Offline (idle, rest, swim): sea lions and the elephant bull read as one stepped spindle; the seals as a telescoped spindle with
one-texel steps and a flat top; no gaps in the rest and swim poses.

Not fixed: the eyes under the brow ledge (next fault in line); the phocids' square cross section.

Run 4: `fauna3-pinnipeds.yaml`, the same shots as f3-3. Output reference/photos/graphics/pinnipeds/f3-4.

## Round 5 (after run 20261221-151032-10392)

Grades from the coordinator, against the dolphin (4.5): California bull 4.2, cow 4.25 (up), pup 4.0; Steller bull 3.9 (down: the
chest one huge square block, from three quarters in front a box with a head on top), cow 4.0; elephant bull 4.15, pup 3.9 (down);
harbor seal 4.0 (down), pup 3.95. The seams and lids are gone; the phocids read as stacked crates: a square section and one-texel
steps reading as boxes sliding in boxes. The one fault: the cross section.

Fix (after the gray whale's rolled roof, make_whales_f3.py):
- Every trunk and neck box is now an octagon: a middle box the full width (`seg<k>`, still the child of its pivot), a narrower box on
  top (`seg<k>Top`) and one under it (`seg<k>Bot`), and the four long edges cut by slabs rolled about the long axis, 30 degrees at
  the top and 40 at the bottom (`seg<k>TL/TR/BL/BR`), their outer faces on the cut so the box corners are gone. Only the faces on
  the octagon's surface are kept. Boxes under a texel a side (the tail tips) stay plain.
- The cut per plan (`xsec`): seals top 0.42 / bottom 0.36 of the half width and the section 1.1 x wider, 0.94 x as deep (wider
  than tall); elephant bull 0.45 / 0.36; California sea lions 0.50 / 0.32; the Steller bull 0.58 / 0.30, a barrel narrower at the
  top than at the bottom.
- The slabs are painted from the same coat field as their box (the skin comes from the spine's coordinates), so a cut reads as
  shading. Their ends sit 0.02 behind the boxes' so the end faces do not fight.
- The end rings between boxes are painted x1.1 (END_K) instead of x0.85: at x0.85 they read as dark straps round the octagons
  offline, and the game shades east and west faces darker than the flank anyway.
- The spindle taper, the tuck and the run-on at bends are unchanged; nesting is one level deeper (the top, bottom and slab pieces
  are children of the middle box).

Checks on the tree: shapecheck pinniped 0; stepcheck 32 findings: the top boxes "proud of" the middle box (the cut slabs cover
those corners; stepcheck does not see rolled slabs), three 1-texel "lid" warnings on the smallest tail boxes, and the head findings
as before; densitycheck 0; stylecheck 0 numbers outside vanilla's bands; assetcheck 0 orphans. Faced boxes: seals 60, sea lions 60.

Offline (idle, rest, swim): octagons from the front on every form, the Steller chest a barrel; no gaps in rest or swim.

Not this round: the harbor seal's spots (almost invisible now; to go back up to about 120 / 100 / 80 later); the eyes under the brow.

Run 5: `fauna3-pinnipeds.yaml`, the same shots. Output reference/photos/graphics/pinnipeds/f3-5.

## Round 6 (after run 20261221-153322-12525)

Grades from the coordinator, against the dolphin: harbor seal 4.15 (4.0), pup 4.1 (3.95), elephant pup 4.1 (3.9), Steller bull
4.05 (3.9), cow 4.05 (4.0), California bull 4.2, cow 4.25, pup 4.1 (4.0), elephant bull 4.15. The octagons worked.

Cleanup asked first: seam slits (a dark line along the elephant pup's back and a slit at its top-front corner, a black slit across
the harbor seal's top at the first joint, pale light-leak slits between the sea lions' neck boxes).
- The cause was in the skin, not the geometry: the chain's boxes are not whole texels, and paint() filled only the rounded texel
  rectangle of each face, so a face's uv edge sampled an unpainted texel, alpha 0, which the game draws see-through (pale where
  the sky shows, dark where a dark face shows behind). 1909 faces in the f3-5 files touched such texels; now 0 (every texel a
  face's uv touches is painted). Found by rendering one box alone: its end faces' world corners met exactly, yet sky showed.
- Geometry tightened as well: the rolled slabs are as thick as the cut needs (a sin(angle) + 0.25; at 0.6 a wedge was left empty
  behind the bigger cuts) and run 0.02 past the cut with their long edges drawn (run 0.1 past with open edges, they stood out as
  hollow frames); the faces under the slabs and the tucked ends are kept, so a hairline shows coat, not sky; the bigger box no
  longer runs on past a bend (with every end face drawn there is no wedge to close, and the run-on stood out as a lip on the
  sea lions' throats); the smaller box still reaches 0.6 + half depth x sin(bend) into the bigger.

The one fault: the eyes (a black slot under a brow ledge; a hollow on the seals and pups).
- The brow ledge is gone: the skull's top edges are cut by half a voxel only (a crown box on the cheek box, small 45-degree slabs),
  the front corners as before.
- The eye is painted on the cheek box's side just behind the front corner, a texel under its top: 3 x 3 texels on the seals, the
  elephant seals and the pups, 2 x 2 on the adult sea lions; dark brown-black (#2b1f19, lifted to just above stepcheck's floor of
  0.35 of the head's tone on a pale coat), one black pupil texel, one catchlight texel (#c9cdcc) at its upper front, a soft
  one-texel darker ring with its corners left out so it reads round. No eye box, no slot.

Checks on the tree: shapecheck pinniped 0; stepcheck 26 findings: the octagons' top boxes "proud" of the middle (covered by the
rolled slabs), small tail-box lid warnings, the head's covered notches and 8-box warning, and two painted-eye findings that pair a
shape with another species' skin (the elephant bull's shape with the harbor pup's skin, the harbor pup's with the Steller bull's);
densitycheck 0; stylecheck 0 numbers outside vanilla's bands; assetcheck 0 orphans.

Offline (idle three quarters from above, side, front; rest; swim): no slits or frames on the throats or backs; the eyes read as
round, dark and glossy on the seals and pups and as smaller dark eyes on the sea lions; no gaps in rest or swim.

Run 6: `fauna3-pinnipeds.yaml`, the same shots. Output reference/photos/graphics/pinnipeds/f3-6.

## Round 7 (after run 20261221-161056-15196)

Grades: harbor seal 4.2, pup 4.2; California bull 4.2, cow 4.25, pup 4.15; Steller bull 4.1, cow 4.1; elephant bull 4.15, pup 4.15.
The painted eyes and the slit fix landed. The one fault: the otariid fore flippers (California bull, cow, pup; Steller bull, cow)
stood as long, thin, straight stick legs with a flat paddle at the foot, the Stellers a body on stilts.

Fix (sea lion shapes only, `otariid_fore`):
- The upper arm is hidden: the elbow pivot (`foreL/R`) sits 1.6 inside the chest's bottom and 1.3 in from its side.
- The forearm (`foreArmL/R`) is a broad thick blade (width 2.2 pup, 2.6 cow, 3.0 California bull, 3.4 Steller bull; 0.8 to 1.1
  thick) running down, forward and out (direction -0.45, -1, 0.75) to the wrist (`foreTipL/R`) just over the ground, so only about
  half the old limb shows; its flat face is turned out and a little forward (oriented from a matrix, euler_xyz as in
  make_whales_f3.py), so it reads as a blade from the side and three quarters and as a splayed triangle from the front.
- The flipper is a longer blade flat on the ground, forward and out, widening toward its tip in two pieces (`forePaddle`,
  `forePaddleTip`): 4.6 / 6.0 / 6.6 / 6.8 long, 2.2-2.8 wide at the wrist to 3.0-4.2 at the tip.
- Colour: the forearm dark leathery brown (the flipper colour with 0.3 of the flank, was 0.55 furred); the blade the flipper
  colour.
- Keyframes unchanged (joint names and codes as before). The lowest flipper point per animation is higher than before in every pose
  but die (rest -1.7 voxel against -2.7, swim -2.3 against -2.8, idle -0.4 against -1.3; die -7.8 against -6.0, below ground on a
  corpse rolled on its side).

Checks: shapecheck pinniped 0; stepcheck 26 (as round 6, nothing on the flippers); densitycheck 0; stylecheck 0 numbers outside
vanilla's bands; assetcheck 0 orphans; `git diff --stat`: only the four sea lion shapes and six sea lion skins (the phocids are
unchanged).

Next in line (coordinator): harbor spots larger (about 120 / 100 / 80), the Steller's stacked-segment look, the elephant bull's
box-shaped trunk.

Run 7: `fauna3-pinnipeds.yaml`, the same shots. Output reference/photos/graphics/pinnipeds/f3-7.

## Round 8 (after run 20261221-164106-17278)

Grades: California bull 4.3, cow 4.3, pup 4.2; Steller bull 4.2, cow 4.2; harbor 4.2 / 4.2 and elephant 4.15 / 4.15 unchanged.
The flippers landed. The one fault: the sea lions' neck, chest and body read as separate octagon drums stacked end to end (worst on
the Steller bull), each junction a pale lit rim and a step in the outline, a stack of rings.

Fix (the four sea lion shapes and six sea lion skins only; the phocids and the elephant bull keep their chain):
- More, shorter boxes: the sea lions' chain is cut a quarter span either side of every inner node (`OTA_CUTS`, thirteen boxes, was
  six), so each bend is a short chord box splitting it in two (bends at a junction about 7-12 degrees, were 15-25), with extra cuts
  where the taper is steep (the neck's front, belly and hip to the tail).
- Matched radii: a box may be at most half a voxel smaller a side than its bigger neighbour (`step=(0.5, 0.25)` with a cap of 1.0 /
  0.5 on depth / width), so the outline steps by at most half a voxel at every junction. The smaller box's end still sits inside
  the bigger one (the same tuck as before); the Steller bull's mane-neck keeps its thickness and now swells into the chest over
  five boxes instead of two.
- Paint across the junction: each exposed end-ring texel is painted as the coat beside it (same countershade position), scaled by
  the light the flank there gets over the light the ring gets, both from how much they face the sky (the sun's bearing turns with
  the animal, its height does not): `(0.7 + 0.3 * flank_up) / (0.7 + 0.3 * ring_up)`, clipped 0.75 to 1.05. No pale band on the
  up-facing neck rings and no dark end texels; offline they show as hairlines (the offline light is fixed from behind).
- Joint names, pivots and keyframes unchanged (every box hangs from its span's pivot as before). Element count 134 (112 with
  faces), was 85; nesting under the cap.

Motion: idle, walk (8, 24), run 5, swim (9, 27), swimfast 10, bark 18 and rest 60 rendered for the Steller bull: no gap opens at
any junction (no sky through the body).

Checks: shapecheck pinniped 0; stepcheck 29 findings (26 in round 7): the sea lions' are the four head muzzle plugs (unchanged), a
cross-skin eye pairing (heuristic) and one new: `seg9Top` on the California cow stands 0.83 proud of `seg9` (limit 0.75), an
octagon lid; the phocids' lid findings are unchanged. densitycheck 0; stylecheck 0 numbers outside vanilla's bands; assetcheck 0
orphans; `git diff --stat`: only the four sea lion shapes, six sea lion skins and the generator.

Next in line (coordinator): harbor spots larger (about 120 / 100 / 80), then the elephant bull's box-shaped proboscis.

Run 8: `fauna3-pinnipeds.yaml`, the same shots. Output reference/photos/graphics/pinnipeds/f3-8.

## Round 9 (after run 20261221-172225-20095)

Grades: California bull 4.1, cow 4.1, pup 4.15; Steller bull 4.0, cow 4.0 (f3-7: 4.3 / 4.3 / 4.2 / 4.2 / 4.2). Round 8 went
backwards: thirteen boxes made twelve junctions, each a facet ring where the roll and bilge slabs' square ends meet, a grub.

Asked: back to the f3-7 chain (six boxes) with the f3-7 flippers, then at each of the five junctions let the bigger box's roll and
bilge (chamfer) slabs run on about a voxel past the junction as a sleeve over the smaller box, keeping the end-ring paint blend;
verify offline with the light from the front-left.

Done:
- Reverted: the four sea lion plans have `cuts=[0, 1, 2, 3, 4, 4.5, 5]` again, the size step is the f3-7 one (1.0 deep, 0.5 wide),
  `OTA_CUTS` and the half-voxel cap are gone. Every element of all eight pinniped shapes has the same from / to / origin / rotation /
  faces as commit 22e7a3b9 (f3-7), and the animations are identical (checked element by element).
- Kept: the end-ring paint blend of round 8 (each exposed ring texel the coat beside it, scaled by flank light over ring light from
  how much each faces the sky, clipped 0.75-1.05). That is the only change against f3-7.
- The sleeve was built and tried (`SLEEVE` in `chain()`, per roll and bilge slab, with a cap on the outside of a bend so it stands
  off by under a quarter voxel there) at 1.0 and 0.5 voxel, plus a variant sleeving the whole octagon, all rendered offline with
  the light from the front-left (renderer default light mirrored to (-0.45, 0.8, 0.5)). It is shipped OFF (`SLEEVE = 0.0`):
  - the sleeve is bigger than the box it covers by the size step (0.5 to 1 voxel a side), so its run-on stands off as a tab
    at each corner of the octagon; the ring is no longer one line but a zigzag (flat faces at the junction, chamfers a voxel on);
  - the sleeve's own ends are lit as pale triangles under the belly and along the back;
  - in the straight poses (rest, swim) the neck and chest line up, the bend cap does not apply, and the tabs read as armour
    plates on the CSL cow and the Steller bull (f3-1's fault). The static pose was mixed (smoother on the Steller's convex neck
    top, worse at the tail);
  - the whole-octagon sleeve just moves the ring a voxel along and puts a lip on the throat.
  Renders of the variants: scratch only (not kept).

So f3-9 in game is f3-7's geometry with the blended end rings: a test of whether the paint alone takes off the pale lit rim band
f3-7 was marked down for. What would take the rings off for good (proposal): smaller size steps at the five junctions (match the
octagons to within a quarter voxel a side, the taper carried by the boxes' own lengths, not the joints), then a sleeve would sit
flush; or round the chest and neck as one box with the taper painted.

Checks: shapecheck pinniped 0; stepcheck 27 (the sea lions': the four muzzle plugs as before; no lid finding on the sea lions);
densitycheck 0; stylecheck 0 numbers outside vanilla's bands; assetcheck 0 orphans; `git diff --stat`: only the four sea lion
shapes, six sea lion skins and the generator are mine (other agents' equid and whale files are in the tree, not touched).

Run 9: `fauna3-pinnipeds.yaml`, the same shots (05 the CSL cow side, 07 the Steller bull three quarters). Output
reference/photos/graphics/pinnipeds/f3-9.

## Round 10 (after the f3-9 run)

Grades: back at f3-7 (California 4.3 / 4.3 / 4.2, Steller 4.2 / 4.2, harbor 4.2 / 4.2, elephant 4.15 / 4.15); the end-ring paint
blend is kept. The one fault: the ring steps across the true seals' bodies, three or four hard rings from three quarters front on
the harbor seal, the harbor pup and the elephant pup, where one box's octagon is bigger or smaller than the next: stacked hoops.

Fix (`loft_chain()`, the true seals only: `seal` (harbor seal, and the elephant cow, which shares the shape), `sealpup`, `sealweaner`
(the elephant pup), `sealmale` (the elephant bull); the sea lions keep `chain()` and are byte-identical to f3-9):
- The same six spans and pivots, but each span a lofted octagon: its two ends are the body's own section at the cuts, so the two
  spans at a joint end in the same octagon (no size step at all, inside the quarter voxel asked), and the taper is in the slope of
  the span's faces, not in steps between boxes.
- Each of the eight faces is one plank (`seg<k>P<i>`) laid from the front section's edge to the rear's: its outer face on the facet
  (planar, as the two sections' edges are parallel), its width the mean of the two edges, oriented from a matrix (`euler_xyz`), and
  its ends mitred on the joint's bisector for the spine's bend, so the outer surfaces of neighbours meet on the crease.
- A core under the planks (`seg<k>`, `Top`, `Bot`: the smaller end's octagon less 0.15, and less what a straight tuck rises out of
  a bent neighbour), tucked into its neighbours as before, so a joint opened by the animation shows coat, not sky.
- The two end sections (at the head and the tail) are taken half a span in, as `chain()`'s end boxes were, so the neck is not
  thinner than before and the tail not a point; the middle is the profile itself (a little fuller than the mid-sampled boxes).
- Paint: the planks' sides and ends (slivers at the octagon's corners and at joints) get the same light-ratio blend as the sea
  lions' end rings, so they do not draw pale seams.
- Element count: 109 (harbor seal, pup, elephant pup), 113 (elephant bull); was 85 / 89. Joint names, pivots, animations
  unchanged.

Offline gate (asked before queueing), front-left light, f3-9 against f3-10 side by side: harbor seal and elephant pup three
quarters front, side and front; harbor pup and elephant bull too.
- The ring lines are gone as steps; the joints show as soft creases. The body is the same length; in the middle it is a little
  fuller, the ends as before. The elephant bull's neck now runs into the body without the pale-rimmed collar.
- New, smaller artifacts: where a face tapers fast (the tail span, the neck) the rectangular planks cannot follow the trapezoid
  exactly, a quarter to half a voxel fin or notch at the octagon's corners and short pale slivers near the tail in close-up; the
  body reads a little faceted (a low-poly spindle) in close-up.
- Motion (harbor seal and elephant bull: walk, swim, swimfast, rest, bark, die): no sky through any joint.

Checks: shapecheck pinniped 0; stepcheck 28 (27): the true seals' lid findings are now `seg<k>P0` "stands proud of seg<k>", the top
plank over its own hidden inset core (by design, a false lid); the muzzle plugs and eye heuristics as before; densitycheck 0;
stylecheck 0 numbers outside vanilla's bands; assetcheck 0 orphans. `git diff --stat`: the four true-seal shapes, the six true-seal
skins (the elephant cow's with them), the generator and the scenario.

Scenario: cut to the harbor seal, harbor pup, CSL cow (control), elephant bull and elephant pup (`make_pinniped_scenario3.py
harborseal csl-cow elephant`, about 8 min).

Run 10: output reference/photos/graphics/pinnipeds/f3-10.

## Round 11 (after the f3-10 run)

Grades: harbor seal 4.25, pup 4.25, elephant pup 4.2, bull 4.2; the loft kept. The one fault: slivers, a cluster of thin pale
splinters and fins at the octagon corners on the span before the hind flippers (and less on the neck span), and thin light lines
along several creases mid-body, reading as cracks at rig distance.

Found: most of the light lines were not geometry but texture bleed. A box's UV net puts its faces side by side at fractional
borders, and since f3-6 every face paints every texel its UV touches, so the texel on each border belongs to two faces and the
last one painted wins. On a plank the inner (down) face and the ends were painted after the outer face, and their value ran along
the outer face's edges: at every joint and corner, a line. (Seen by painting the plank faces in debug colours: the plank's
underside showed as bands across the back at every joint, where no underside can be seen.)

Fix (true seals only; the sea lions are byte-identical):
- Plank faces are painted with the outer face last, so it owns its border texels.
- The planks' sides and ends are painted in the value of the plank's own outer face (its normal, no sheen band, no light ratio),
  so a sliver that does show is the coat, not a lighter line.
- Each plank's long edges are pulled in by 0.05 a side (width the mean of its two edges less 0.1), so neighbours along a corner
  neither overlap nor fight.
- The lower chamfer planks are as thick as the upper ones (the extra depth went to the side planks by an index slip).

Tried and left off (both kept in the code, off):
- Fast spans (the hip, the neck) laid in several planks a facet along the length (`FIN`, f3-11 first build): the cuts across the
  facet showed as pale stripes all down the flank (stripes every half voxel on the hip), a grub; worse than f3-10.
- Fast spans with four wide planks (top, bottom, sides) and the core's own chamfers at the corners (`FAST_MODE = "four"`): the core
  is sized to the span's narrow end, so its chamfer sits recessed at the wide end, a pale bevel and a ledge at the hip (harbor
  seal, harbor pup) and on the elephant pup's neck, at 0.25 and at 0.35 as the threshold. The single tapered end box was not
  tried: a box cannot taper, and a plain one either brings the ring back at its joint or blunts the tail.

Offline gate (front-left light, three quarters front, f3-10 against f3-11, harbor seal, harbor pup, elephant pup, elephant bull):
the crease lines along the back and the joint lines down the flanks are gone; at the hip a few small dark fins stay at the upper
corners (the rectangle against the trapezoid, a quarter voxel), no longer pale. Length and girth unchanged (same sections).
Motion (harbor seal, elephant pup and bull: swim, rest, bark): no sky through a joint.

Checks: shapecheck pinniped 0; stepcheck 25 (28): the planks over their own hidden cores as before; densitycheck 0; stylecheck 0
numbers outside vanilla's bands; assetcheck 0 orphans. `git diff --stat`: the four true-seal shapes, six true-seal skins and the
generator (the scenario stays the reduced one of round 10).

Run 11: output reference/photos/graphics/pinnipeds/f3-11.

## Paused (2026-12-21)

The rework paused here on the user's call, after f3-11 (run 20261221-183849-27076); f3-12 was not finished or queued. Open fault: the elephant bull's chest shield reads as rusty sheet metal (pinkish red-brown, pale 1-texel squares, dark patches); next in line were the proboscis box, the harbor spots and a separate look for the elephant weaner.
