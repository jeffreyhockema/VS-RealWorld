# Whales, fauna rework round 3 (2026-12-21): orca, gray whale, humpback

Agent `whales`. Brief: FAUNA-REWORK-2026-12-21.md. Before: orca 3.95 (calf 3.7), gray whale 3.7, humpback 3.65 (whales-r1.md, run 49602
and the gallery of 2026-12-21). Goal 4.5 for every form, adult and calf.

Generators: `tools/assets/fauna/make_whales_f3.py` (shapes, skins, keyframes; `make_whales.py` now calls it when run, and stays the library
the dolphins import), `make_whales_f3_sheet.py` (offline sheets), `make_whales_f3_scenario.py` (`tools/clientrig/scenarios/fauna3-whales.yaml`).
Unchanged: entity files, entity codes, variants, texture keys, drops, spawn rows, AI, sounds, animation codes and their frame counts
(the blow sound is tied to frame 10). The dolphins' shapes and skins are byte for byte the same (make_dolphins.py re-run, no diff).
Offline sheets: `reference/photos/graphics/whales/f3-offline/` (untracked).

## Round 1: rebuilt the dolphin way

Rounds 1-5 were rings of 85-100 thin tier boxes, tuned six times. This round throws the bodies away and builds them as the round-2 dolphins
(dolphins-f2.md) were built:

- **Measured side profiles.** Column by column from Wikimedia Commons size drawings by Chris huh, CC BY-SA 3.0: "Orca size.svg",
  "Gray whale size.svg" (converted by King of Hearts), "Humpback whale size.svg" (converted by Kurzon); saved as PNG in
  `reference/photos/graphics/whales/photos/size/`. Depth as a fraction of the length: orca 0.25 at 0.40-0.50, 0.13 at 0.90 (deep tail stock);
  gray whale 0.20 at 0.50, highest at the hump (0.70), 0.165 at 0.75, 0.094 at 0.90 (the taper behind the hump); humpback 0.206 at 0.45-0.60,
  0.15 at 0.90, the head a long flat wedge (0.056 deep at 0.05).
- **Few, large, tilted boxes.** Five trunk sections (neck, chest, loin, tail, stock) between six nodes; per section a full-width middle as a
  left and a right half turned to the taper, a narrower back slab on the back line and a narrower belly slab on the belly line, plus
  joint plugs; the stock keeled above and below. The head is three wedges (skull, brow, cheeks) over a lower-jaw wedge. 46-81 boxes with
  faces (round 5: 59-94). The last section now tapers into the fluke root, so the stock no longer ends as a stick or a cut box.
- **Fins as vanilla's fish:** an alpha-cut plane with the whole outline and slabs inside it, thick at the root (make_dolphins.fin, with a
  sampling grid as big as a 4.3 m flipper). Stray texels cut off at a small fin's tip are dropped (the calf's dorsal showed one).
- **Identity, drawn big:**
  - Orca: straight mouth line with the whole lower jaw white below it, crisp; white throat narrowing between the flippers, a narrow belly
    band, the flank lobe high behind the fin; eye patch an oval rising to the rear; a small dark-grey saddle; broad paddle flippers; bull's fin a
    tall triangle (0.225 L, base 0.15 L), cow's and calf's falcate. Calf: orange-tinted white, bigger head.
  - Gray whale: narrow head from above (node 0 half-width 0.056 L), arched mouth line, 2-3 throat grooves, knuckles as low boxes along
    the stock (7, one voxel proud, shrinking to the tail); marbling in clouds of pale flecks and 2x2 blots with clean slate between them,
    pale grey scar patches inside the densest clouds, sparse ring scars, cream barnacle crusts with a few orange lice on the rostrum and
    the front of the back.
  - Humpback: tubercles as real boxes (2 voxels, 1 out) in three rows on the rostrum and a row along each side of the lower jaw, every
    other one with a pale barnacle on its crown; pleated throat as pale ridges and dark grooves (1.5 voxel period) from the chin to the
    navel; flippers 0.31 L, white with dark base and trailing band, the leading edge scalloped in the alpha outline; small fin on a hump.
- **Moments** kept with their codes: blow (crossed mist planes, the gray whale's V painted on the front plane), dive, breach, spyhop,
  pecslap, attack, hurt, die, on the new pivots (root, front, head, rear, stock1, stock2, fluke, pecL/pecR).

### Checks (round 1)

- shapecheck: clean (exit 0). densitycheck: 0 findings. assetcheck: whale textures referenced, colour maps 40 of 40 (none added).
- stylecheck entity: all seven inside vanilla's bands (vd 11.6-17.8). The gray whale adult's loc was 389 at first (salt-and-pepper);
  fewer single-texel flecks and solid crusts brought it to 285 (limit 288).
- stepcheck: findings of the same kinds as the dolphins', by design: the right half "proud" of the left (one tapering middle in two boxes), the
  back slab over the middle (the rounded cross section), joint plugs, the head wedge halves. New kinds: the humpback's tubercles and jaw
  knobs read as "muzzle plugs" (they are knobs), and the humpback calf's head chain counts the knobs. The "eye" finding on graywhale-adult
  pairs the adult's shape with the calf's skin (the entity's texture map) and finds the mouth line (darkest 0.54, not black).
- validate: one problem, not ours (lang key `hoe-slab`).
- scenariocheck: 14 spawns known, estimate 10 min.

### Scenario `fauna3-whales.yaml` (queued as run 20261221-140958-3179, output reference/photos/graphics/whales/f3-1)

Plates on the beach south of Waldport (make_whales_scenario's plots, freeze and teleport-back fixes): the round-2 bottlenose bull (yardstick),
orca bull side and 3/4 front, orca calf side, gray whale side and 3/4 front, gray calf side, humpback side and 3/4 front, humpback calf
side. At sea one shot: an orca pod put in fresh with backs 0.35 m under water and shot 0.5 s and 1.1 s later from a camera 2.1 m over the
water (`/rw tp` at 4 m, `/rw column` proves salt water, then `/tp` to an absolute height), as the dolphins' sea shots that reached 4.5. Not
frozen: a held whale sinks and drifts (dolphins-f2.md, round 3). The orca cow is graded through the pod and the calf plate.

### Self-grade, offline only (renders beside the bottlenose bull at the same px a block)

Offline grades ran about 0.1 high in round 2.

| Form | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Overall |
|---|---|---|---|---|---|---|---|---|---|
| Orca bull | 4.4 | 4.4 | 4.3 | 4.3 | 4.4 | 4.3 | 4.0 (offline) | ? | **4.3** |
| Orca calf | 4.3 | 4.3 | 4.2 | 4.2 | 4.2 | 4.2 | 4.0 | ? | **4.2** |
| Gray whale | 4.3 | 4.3 | 4.1 | 4.1 | 4.3 | 4.2 | 4.0 | ? | **4.2** |
| Humpback | 4.2 | 4.2 | 4.0 | 4.2 | 4.3 | 4.2 | 4.0 | ? | **4.15** |

Evidence and doubts: the orca's chin, eye patch and lobe read at a glance and its stock is deep; the saddle still reads as a pale panel from
above in the offline light. The gray whale's taper and hump now show, its marbling is near the photo's but the ring scars may read as small
square "o"s. The humpback's body is a flat dark mass from the side with visible panel edges between the tapering halves; its flippers
lie at the sand line on a plate, so their length shows only from above. Not checked: anything in the game's light, joints from the game's
angles, the moments in game.

## Round 2: the humpback's back as a low arched roof (run f3-1 graded)

Queued as run 20261221-143356-7761, output reference/photos/graphics/whales/f3-2.

Coordinator's grades for f3-1 (run 20261221-140958-3179, 199/199 steps): orca bull 4.3 (saddle a flat pale rectangle, trunk even and
blunt), orca calf 4.2 (eye patch a thin streak), gray whale adult not seen (p05 camera at the sky, p06 the whale tiny and far), gray calf 4.0
(skin reads as camouflage confetti), humpback adult 3.9 (faceted stealth-wedge body: a flat sloping top up to a high rear ridge, panel edges
showing; knobs read as noise), humpback calf 4.0 (same faceting), sea pod two tiny fins far away. One fault this round: the humpback's body.

- **Profile.** The back is a low arch highest at 0.60 L (the hump in front of the fin), no longer a high rear ridge: node tops 0.150 / 0.186 /
  0.194 / 0.171 / 0.138 / 0.100 L (adult) at 0.20 / 0.40 / 0.60 / 0.76 / 0.875 / 0.955; the skull wedge lowered to meet it (rear point
  0.150 L); the fin moved to 0.635 L on the hump.
- **The back is a roof, not a flat slab.** Each section's back is two planks per side rolled 30 degrees down from the spine about their own
  long axis, then pitched to the back line (the game turns X @ Y @ Z, so the roll is applied last about the model's x and flattened a
  pitched box's slope by cos 30: each section's rear end stood 1-3 voxels proud of the next. `euler_xyz` now composes Z(pitch) @ X(roll) @
  Y(yaw) and gives the game's angles). The inner plank runs straight along the spine; the outer "eave" plank is turned in the rolled plane
  to the taper so its edge comes down onto the flank at the body's width at both nodes. A turned plank never crosses the spine (it would
  stand up over the other side), so the steep tail taper is cut into two steps. The sides now stop under the eaves: no ledge at the shoulder.
  The neck roof is no longer capped at the skull's width (that left a ledge).
- **The hump** is a steeper little roof (about 40 degrees) whose eaves meet the back's, so the swell rises out of the back instead of a
  flat box standing on it.
- **Paint:** the broken highlight strokes high on the flank are gone (on the eaves they drew a seam along the whole body).
- Boxes with faces: adult 103 (was 85), calf 111 (was 81).

Gray whale adult camera: the bot log of f3-1 shows `look 270 -4.1` held until the rig re-applied the weather inside the shot step (after a
teleport), then the view turned by itself to 173 / 45 and 258 / 89; in p06 it turned 315 -> 1 after the spawn. The scenario now sets the
weather itself right after each plot's teleports (so nothing is re-applied inside a shot) and sends the plot's `look` again 0.3 s before every
shot, the subject's after the spawn. The sea pod is closer: camera 13 m (was 22), bull 2 m behind and 4 m beside, calf 3.5 m, backs 0.15 m
under water.

### Checks (round 2)

shapecheck exit 0; densitycheck 0 findings; stylecheck entity: humpback adult loc 204, vd 17.7, calf loc 186, vd 15.7, 0 numbers outside
vanilla's bands; assetcheck: textures referenced, 0 orphans; validate: the one lang problem not ours (`hoe-slab`); scenariocheck: 14
spawns known, 10 min. stepcheck: same kinds as round 1 (halves, plugs, tubercles, head chain); the spine plugs now stand over the lowered
sides by design, under the roof. Offline: side, three-quarter (both sides), top, rear and a swim frame of the calf; the roof is continuous
from neck to stock and the joints between sections no longer show steps from above. Only the humpback's files changed (git diff --stat).

### Self-grade, offline (round 2, humpback only)

| Form | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Overall |
|---|---|---|---|---|---|---|---|---|---|
| Humpback adult | 4.4 | 4.2 | 4.1 | 4.2 | 4.2 | 4.3 | 4.0 | ? | **4.2** |
| Humpback calf | 4.3 | 4.2 | 4.1 | 4.2 | 4.1 | 4.3 | 4.0 | ? | **4.2** |

Doubts: the flanks are still upright boxes, so the side view shows vertical seams where the sections meet; the calf's grey scratch streaks
read as light dashes along the roof; the knobs unchanged. Not checked: the game's light on the rolled planes, the moments in game.

## Round 3: the gray whale's skin (run f3-2 graded)

Queued as run 20261221-145709-9454, output reference/photos/graphics/whales/f3-3.

Coordinator's grades for f3-2 (run 20261221-143356-7761): humpback adult 4.15 (was 3.9; the arch, fin on its hump and long flippers read),
calf 4.1; orca bull 4.3, calf 4.2, pod at sea 4.3; gray whale adult 3.9 (seen at last: the camera fix and the closer pod worked), calf
4.0. Largest fault: the gray whale's skin, adult and calf, reads as digital static: thousands of single pale texels evenly everywhere,
small square "o" rings, an even scatter of orange dots. Fix only that; keep the shape.

- **Gone:** the one-texel flecks (three layers), the ring scars, the long scratches, the lice scattered round wide crust rims.
- **Blotches:** pale patches several texels across (a 3.2-voxel fbm over a threshold), their edges broken a texel here and there and
  ringed by a soft one-texel fringe a quarter pale; a lighter core in the larger ones. They only appear inside large clouds (14-voxel
  noise, heavier forward and on the back), so clean slate lies between the clouds.
- **Crusts:** pale-cream clumps only on the head (above 0.40 of the depth, so the rostrum and upper jaw) and the front of the back
  (fading out by 0.55 L), with a darker cream rim and orange lice on about one rim texel in ten.
- **Fins and flukes:** the same soft blotches in place of single flecks.
- **Calf:** darker and smoother: a higher threshold, no light cores, no crusts.
- stylecheck: adult loc 152 (was 285), std 32, vd 11.6; calf loc 111, std 22, vd 11.4; 0 numbers outside vanilla's bands. Shapes
  unchanged (only the two gray whale skins changed); shapecheck 0, densitycheck 0, stepcheck the round-1 kinds, assetcheck 0 orphans,
  validate only `hoe-slab`, scenariocheck 14 spawns known.

Self-grade, offline: gray whale adult 4.2 (Pal 4.2, Val 4.1, Pix 4.2, Det 4.2; the blotches read as a gray whale's mottling from the side
and above, the head's crusts are still busy beside the blotches), calf 4.2 (dark, few soft patches). Not checked: the game's light.

## Round 4: the gray whale rebuilt on the orca's trunk (run f3-3 graded)

Queued as run 20261221-151928-11112, output reference/photos/graphics/whales/f3-4.

Coordinator's grades for f3-3 (run 20261221-145709-9454, against the dolphin's 4.5 in the same run): orca 4.3, calf 4.2, pod 4.3; humpback
4.15, calf 4.1; gray whale 3.95, calf 4.0. The gray whale went 3.7, 3.9, 3.95: under 0.25 over two rounds, so no more skin retouching.
What read wrong: a long flat-topped wedge from the side with a hard horizontal crease down the flank (a box with a bevel), a blunt block
of a head, and clouds still reading as camouflage (pale on dark at high contrast, bright white specks on the head). One change: rebuild
the gray whale's body, adult and calf, on the orca's trunk with gray whale proportions, and paint it on that build.

- **Trunk:** the orca's build (five sections between six nodes, halves turned to the taper, belly slab, joint plugs, the stock keeled),
  with the humpback's roof (rolled 22 degrees, eaves onto the flank) for the back, so no shoulder crease runs down the flank.
- **Proportions:** head 0.17 L (was 0.19), narrower (skull 0.076 L, brow 0.040 L), its top arching down from the blowholes (now at 0.150 L)
  to a pointed rostrum, a thinner snout end (brow 0.030, jaw 0.042 L thick). The back is a long low arch, deepest just behind the flippers
  (0.196 L at 0.36; flippers at 0.29), no longer rising to a high point at 0.68. A low hump at 0.61 (a small roof like the humpback's, no
  fin; `dorsal.nofin`) and 8 knuckles (calf 6) from 0.705 to 0.905. A long thick stock: depth 0.096 L at 0.82, 0.048 L at the fluke root.
- **Skin:** slate base unchanged; blotches now only two to three value steps paler than the flank (pale2 #6b7075, pale #7d8287 on a
  #4f545a side; calf #63676c / #6e7277), soft edges as before. Barnacles only on the head and the body in front of the flippers: small
  pale dots (#bdb8aa) in a few clusters, a rust dot (#9a6b44) here and there. No white.
- Codes, texture keys, animation codes and frame counts unchanged; keyframes come from the same pivots (root, front, head, rear, stock1,
  stock2, fluke, pecL/pecR), recomputed with the new nodes; nesting depth 7 (cap 28). Orca and humpback rebuilt byte for byte the same.
- Checks: stylecheck adult std 23, loc 114, vd 10.8; calf std 20, loc 99, vd 13.8; 0 numbers outside vanilla's bands. shapecheck 0,
  densitycheck 0, stepcheck the round-1 kinds, assetcheck 0 orphans, validate only `hoe-slab`, scenariocheck 14 spawns, 10 min.

Self-grade, offline: gray whale adult 4.2 (Sil 4.3: the arch, the knuckle row and the long stock read; Pal/Val 4.2: low-contrast
mottling; Craft 4.2: the cross section is a roofed box, the belly steps in below), calf 4.2. Doubts: the flank below the eaves is still
upright with a lower step to the belly slab; the patches may still read as camouflage at 2-3 steps. Not checked: the game's light.

## Round 5: rounded lower flank, gray whale and humpback (run f3-4 graded)

Queued as run 20261221-154641-13414, output reference/photos/graphics/whales/f3-5.

Coordinator's grades for f3-4 (run 20261221-151928-11112): gray whale 4.15 (was 3.95), calf 4.15 (was 4.0); orca 4.3, calf 4.2, humpback
4.15, calf 4.1 unchanged. One fault: the gray whale's flank. Below the eave a tall flat vertical wall with a long hard horizontal crease
from behind the head to the stock, the belly a separate narrower slab with a step; a prism with a roof. The stock looked like a long thin
plank toward the fluke. Optional in the same run: the humpback's long body ridge and noisy white head knobs.

- **Bilge planks** (`bilge()`, `S["bilge"]`): along each lower long edge a plank whose lower inner edge runs on the belly line at half the
  body's half width, rolled up 42 degrees (gray; humpback 40) about its own long axis, then pitched to the belly line and turned in that
  plane to the taper, so its outer edge meets the flank at the body's width at both nodes. The belly slab is half the body's width. From
  the front the cross section is now an octagon: belly, bilges, flanks, roof.
- **The crease:** the roof's eaves now reach the flank exactly, and the flank is two boxes, one with its top edge on the eave line and one
  with its bottom edge on the bilge line (a third between them on a strongly tapering section: the humpback's neck), so neither edge
  of the flank leaves a lip or a dark slit. The gray whale's roof is rolled 32 degrees (was 22), so the eave is lower and the upright
  flank shorter.
- **Paint:** each texel is painted from the coat field at its own place in the model (as all along), so the bevels read as shading. On
  the humpback the bilges (normal 0.77 down) are painted as flank, not as belly.
- **Gray stock:** deeper at the end (0.108 L at 0.82, 0.066 L at the fluke root; was 0.102 / 0.048), its middle 0.8 of its depth (was
  0.55), keeled above and below as before: tall and narrow.
- **Humpback (optional item):** the same bilges and two-box flank (the long ridge along the flank was the same eave crease); the head
  knobs' crowns only 12% lighter (was 25%), a muted barnacle on every third adult knob (was every other, near white), none on the calf;
  the scattered white specks on the chin replaced by a few muted clumps on its tip.
- Boxes with faces: gray adult 95, calf 101; humpback adult 121, calf 129. Orca rebuilt byte for byte the same.
- Checks: stylecheck gray adult std 21, loc 111, vd 11.7; gray calf std 18, loc 100; humpback adult loc 195, calf 188; 0 numbers outside
  vanilla's bands. shapecheck 0, densitycheck 0, stepcheck the round-1 kinds (68 over the four shapes, was 70), assetcheck 0 orphans,
  validate only `hoe-slab`, scenariocheck 14 spawns, 10 min.

Self-grade, offline: gray whale 4.3 (Sil 4.4, Craft 4.3: an octagon from the front, no lip or slit along the flank, a tall stock), calf
4.3; humpback 4.25 (the flank ridge gone, quieter knobs), calf 4.2. Doubts: the bilges are in shade from the side camera and may read
as a dark band; the section joints still show as vertical seams on the flank. Not checked: the game's light.

## Round 6: the humpback's throat pleats and flippers (run f3-5 graded)

Queued as run 20261221-161202-15285, output reference/photos/graphics/whales/f3-6.

Coordinator's grades for f3-5 (run 20261221-154641-13414): gray whale 4.25 (was 4.15), calf 4.2; humpback 4.2 (was 4.15), calf 4.15;
orca 4.3, calf 4.2. The bilges worked: the gray whale reads round, no flank crease, no belly step. The orca calf's side shot was blocked by a
sand block standing on the plot (the plate shows it before the spawn: sand fell in from above the cleared volume). One fault: the
humpback's throat and flipper. The pleats were a barcode of near-white and near-black one-texel stripes; the flipper a hard white panel
with black blotches; the loudest things on the model.

- **Throat:** a soft grey-white base (#b4b6b2; calf #b2b4b0, a shade paler than before), mottled (a 3-voxel fbm, +-9%) with grey patches
  where the flank shows through; the grooves only about three value steps darker (x 0.84) and every other one left out (period 3
  voxels on the adult, 2 on the calf). No white or black lines. Its edge fades into the flank in a band of two mottled shades (half and a
  fifth of the throat colour), on the flanks over 0.08 of the depth and under the belly over 0.3 of the half width.
- **Flippers:** white; the upper side with soft grey dapples in two shades (60/40 and 30/70 of white and the fin's dark), the trailing edge
  darker in a two-shade blend, the root dark into the body; the underside white with only a light grey trailing edge. No black blocks,
  no white-on-black barnacle dots. The calf's dapples are fewer.
- Shape unchanged (only the two humpback skins). stylecheck: adult loc 116 (was 195), std 49, vd 15.0; calf loc 133, std 40, vd 12.8; 0
  outside vanilla's bands. shapecheck 0, densitycheck 0, stepcheck the earlier kinds, assetcheck 0 orphans, validate only `hoe-slab`.
- **Scenario:** every plot now clears 24 blocks over the player (was 8), so sand from a dune above can no longer fall onto the plot.

Self-grade, offline: humpback 4.3 (Pal/Val 4.3: the throat a soft pale field with fine lines, the flipper white with grey dapples, the
dark body now the loudest mass), calf 4.25. Doubts: at 0.84 the grooves may be too faint to read from the plate distance; the flipper's
trailing edge darkening is weak from above. Not checked: the game's light.

## Round 7: the humpback's tubercles (run f3-6 graded)

Queued as run 20261221-163838-17086, output reference/photos/graphics/whales/f3-7.

Coordinator's grades for f3-6 (run 20261221-161202-15285): humpback 4.25, calf 4.2 (the softer pleats and dappled flippers landed);
gray 4.25, calf 4.2; orca 4.3, calf 4.2; the sand-block fix worked. One fault: the tubercles. On the side of the head a straight, evenly
spaced row of square black texels along the jaw line (portholes on a hull); the rostrum's rows even too.

- **Placement:** scattered with a seeded random draw instead of rows: 17 on the top of the rostrum (calf 12), a few more toward the tip,
  across 0.58 of the half width; 4 a side on the tip of the lower jaw (calf 3), between 0.22 and 0.72 of the way from its bottom to the
  mouth line, within the first 0.09 L. Sizes uneven (adult 1.5, 2 or 2.5 voxels, standing 0.5 or 1 out; calf 1 or 1.5, 0.5 out), a
  minimum spacing so none touch. Names unchanged in kind (`tubercleN`, `jawknobNL/R`; no keyframe names them).
- **Paint:** each knob is painted from the skin where it stands (as if all its faces faced the way the skin does there: the dark top on
  the rostrum, the pale throat on the jaw), its crown a shade lighter (x 1.13), its lowest side row and underside darker (x 0.74 / 0.72):
  a raised bump, not a hole. A muted barnacle on every fourth adult rostrum knob. No black.
- **Unpainted texels at UV edges** (the pinnipeds' finding): checked every face of all seven whale shapes, including the rolled roof,
  eave and bilge planks: every texel a face's UV touches is opaque (the gutter fill reaches 6 px from each face), 0 faces with a
  transparent texel.
- Nothing else changed. stylecheck: adult loc 117, vd 15.0; calf loc 135, vd 12.7; 0 outside vanilla's bands. shapecheck 0, densitycheck 0,
  stepcheck the earlier kinds (42), assetcheck 0 orphans, validate only `hoe-slab`, scenariocheck 14 spawns.

Self-grade, offline: humpback 4.35 (Det 4.4: knobs read as scattered bumps on the rostrum, the jaw's are quiet), calf 4.3. Doubts: the jaw
knobs may now be too quiet to read at all on the pale throat; the rostrum knobs make the head's top edge ragged from the side. Not checked:
the game's light.

## Round 8: the gray whale calf's surface (run f3-7 graded)

Queued as run 20261221-170654-18891, output reference/photos/graphics/whales/f3-8.

Coordinator's grades for f3-7 (run 20261221-163838-17086): humpback 4.3, calf 4.25 (the knobs read as scattered bumps); gray 4.25, gray
calf 4.2, orca 4.3, orca calf 4.2. One fault: the gray whale calf, a plain uniform dark slab with no surface detail.

- **Mottling:** the adult's, toned down: blotches from a lower threshold (0.69, was 0.74, adult 0.66), lighter cores on the largest, and a
  few soft single flecks inside the clouds; patch colours #6a6e73 / #7a7e83 on a #4d5156 flank (were #63676c / #6e7277). No barnacles,
  no lice.
- **Hump and knuckles:** the hump 0.016 L high (was 0.008 L, under a voxel), 6 knuckles 2.5 voxels long, 2 wide, standing 1 voxel out
  (were 2 x 2, 0.5 out).
- **Blowholes:** a pale-rimmed pair, each dark slit two texels long inside a pale rim (calf only).
- Shape, joints and animation codes unchanged; only the calf's shape (hump, knuckles) and skin changed. stylecheck: loc 109, std 20, vd 12.4,
  inside vanilla's bands; every texel a face's UV touches is opaque; shapecheck 0, densitycheck 0, stepcheck the earlier kinds,
  assetcheck 0 orphans, validate only `hoe-slab`.

Self-grade, offline: gray whale calf 4.3 (Det 4.3: mottling, knuckle row and hump read; the blowholes show from above). Doubt: the
blowhole pair reads as two bars across the head from straight above. Not checked: the game's light.

## Round 9: the orca's patch edges (run f3-8 graded)

Queued as run 20261221-172622-20411, output reference/photos/graphics/whales/f3-9.

Coordinator's grades for f3-8 (run 20261221-170654-18891): gray calf 4.25 (was 4.2), gray 4.25, humpback 4.3/4.25, orca 4.3/4.2. One
fault: the orca calf's white and cream patches (eye patch, flank lobe, chin): coarse staircases with 1-2 texel jags along every curve, the
cream flat. Check the adults by the same rule.

- **Every edge one smooth curve** (orca bull, cow and calf; the painter is shared). The throat: white below the mouth line, then from the
  mouth's corner a smoothstep fall to the narrow belly band at 0.315 L (was a polyline of nine knots with a ramp under the eye). The
  flank lobe: band + 0.47 x a smoothstep rise from 0.505 to 0.625 L times a smoothstep fall from 0.665 to 0.805 L (was a polyline).
  The eye patch: a teardrop in the side plane (rounded front a quarter of its length, tapering to a point toward the tail, its axis
  rising 0.3 along it), 0.13 x 0.044 L on the adults, 0.17 x 0.068 L on the calf (was an ellipse in fractions of the body depth, which
  bent with the profile). Crisp edges, no fringe; each step is the texel grid's own.
- **Value lift:** the white and the calf's peach cream lighten up to 7% toward the middle of each patch; the adults' grey speckle low on
  the flank stays, the calf's is gone.
- Shapes unchanged; only the three orca skins changed. stylecheck: bull loc 140, cow 149, calf 169 (std 66-77), inside vanilla's bands;
  every texel a face's UV touches is opaque; shapecheck 0, densitycheck 0, stepcheck the earlier kinds, assetcheck 0 orphans, validate
  only `hoe-slab`.

Self-grade, offline: orca bull 4.35 (the teardrop and the lobe read clean), calf 4.3. Doubt: the calf's eye patch spans the cheek and
the neck and shows a one-texel offset where the two faces meet. Not checked: the game's light.

## Round 10: the orca calf's eye patch in one piece (run f3-9 graded)

Queued as run 20261221-174900-22220, output reference/photos/graphics/whales/f3-10.

Coordinator's grades for f3-9 (run 20261221-172622-20411): orca bull 4.35 (was 4.3; clean curves, the teardrop reads right), calf 4.25
(was 4.2); humpback 4.3/4.25, gray 4.25/4.25. One fault: the calf's eye patch was cut in two where the cheek meets the neck (a dark bar
through it, the halves offset).

- The calf's teardrop now lies wholly on the neck's flank, from 0.008 L behind the seam: 0.15 L long, 0.084 L tall, its axis rising
  0.15 (was 0.30) so its top (0.190 L) stays under the top of the neck's side box (0.193-0.197 L), and its tail fuller (taper exponent
  0.85) so it still reads as a teardrop at 5-6 texels tall. Nothing of it reaches the cheek, the seam or another face, so there is no
  bar and no offset. The adults' patches are unchanged.
- Only the calf's skin changed. stylecheck inside vanilla's bands; every texel a face's UV touches is opaque; shapecheck 0, assetcheck
  0 orphans, validate only `hoe-slab`.

Self-grade, offline: orca calf 4.3. Doubt: the patch starts about 2.5 voxels behind the eye, a little further back than on a real calf.
Not checked: the game's light.

## Round 11: the gray whale's knuckles (run f3-10 graded)

Queued as run 20261221-181051-24077, output reference/photos/graphics/whales/f3-11.

Coordinator's grades for f3-10: orca calf 4.3 (was 4.25; the eye patch one warm-cream patch, keep it); gray calf 4.25, humpback calf
4.25 unchanged. One fault: the gray whale's dorsal knuckles, adult and calf, a row of identical, evenly spaced square blocks (a comb).

- **Shape:** every knuckle stands half a voxel (one texel) proud of the back, half the old height. The first, behind the low hump at
  0.61 L, is the biggest: 1.7x as long and 1.35x as wide, with a narrower, shorter step on its top on the adult (a rolled crown, 1 voxel
  in all). The rest shrink toward the flukes (length to 0.55x, width to 0.6x, each length varied +-15%), and the gaps vary by half a
  voxel to a voxel (a texel or two; calf half that), seeded. Adult 8 + the crown step, calf 6.
- **Paint:** the body's mottled grey as on the back under them (painted as if facing up), a shade lighter on top (x 1.05), the lowest side
  row a shade darker (x 0.88; was a light top row and a x 0.72 dark base); a pale barnacle scar on the top of knuckles 2 and 5 (calf: 3).
- Only the two gray whale shapes and skins changed. stylecheck adult loc 111, calf 109, inside vanilla's bands; every texel a face's UV
  touches is opaque; shapecheck 0, densitycheck 0, stepcheck the earlier kinds, assetcheck 0 orphans, validate only `hoe-slab`.

Self-grade, offline: gray whale 4.3, calf 4.3 (the back line now reads as a low uneven ridge, not a comb). Doubt: on the calf the
knuckles may now be too low to read at all from the plate distance. Not checked: the game's light.

## Round 12: a swelling flank, not a barge hull (run f3-11 graded)

Queued as run 20261221-184103-27769, output reference/photos/graphics/whales/f3-12.

Coordinator's grades for f3-11: gray whale 4.3, gray calf 4.3. One fault, all three species: between the roof and the bilge the flank
is one flat vertical plane and its two chine lines run dead straight for most of the length (a barge hull). A whale is deepest and
widest just behind the flippers and tapers on, in depth and width, to the tail stock and to the head, so the chines bend.

- **Spans:** every trunk section but the stock is cut into two spans whose end octagons lie on a natural cubic spline through the
  section nodes (the orcas keep the neck one span, so the eye patch stays on one face). A span keeps its section's pivot, so the
  animations are unchanged.
- **Swell:** gray adult and calf nodes reworked to be deepest and widest at 0.36-0.37 L and to taper steadily behind (to the stock)
  and in front (to the head); the humpback's deepest point moved from 0.60 to 0.40 L, beside its widest. The orca already had it.
- **Every long surface on lines through the nodes:** a box has one height and one width, so a box per span sized from the span's mean
  steps at each joint. The flank is now two boxes on every species (the orca too), the upper laid on the upper chine line, the lower
  on the lower chine line (a third between where a span tapers hard); the orca's back and belly and every belly are left and right
  halves turned in plan to their own widths at the nodes. A bilge plank turned in its rolled plane leaves the belly line at its ends
  (that hung a stair of up to 1.2 voxels under the side view, at every span joint, f3-11 included), so a tapering span's plank is
  cut into as many pieces, end to end on the same lines, as keep that within 0.18, and no longer reaches 0.75 in past the belly's edge.
- **Joints measured, not guessed:** a cross-section along the trunk every 0.1 voxel (the support of every trunk box, 24 directions)
  changes by at most 0.14 voxel over 0.4 voxel on the orcas and 0.31 on the baleen whales, natural taper included (f3-11: 1.26 at
  the belly); the bilge now hangs at most 0.12 below the belly (was 1.22).
- Paint, knuckles, the orca eye patch, entity codes, textures keys, animations unchanged. Boxes: orca 65 to 89, gray 136 to 182,
  humpback 155 to 209 (calves alike); densitycheck 0.
- Checks: shapecheck 0, densitycheck 0, stylecheck 0 outside vanilla's bands, every UV-touched texel opaque, assetcheck 0 orphans,
  validate only `hoe-slab`, scenariocheck 14 spawns 0 unknown. stepcheck 141 findings (was 82), all of the old kind (mirrored halves
  "proud" of each other), plus 6 lid warnings where the upper flank box overlaps the lower by only a texel.

Self-grade, offline: gray whale 4.4, gray calf 4.35, humpback 4.35, orca 4.35 (side view: the eave and bilge lines bow and the bottom
is one clean curve; 3/4: the flank narrows toward the stock). Doubt: the bow is gentle, not dramatic. Not checked: the game's light,
seams between the two flank boxes under it.

## Integration (coordinator)

Nothing. No entity, lang, spawn or C# change is needed.
