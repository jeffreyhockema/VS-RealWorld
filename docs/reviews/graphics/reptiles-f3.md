# Fauna rework round 3: rattlesnake, fence lizard, horned lizards, desert tortoise, pond turtle (reptiles)

Brief: FAUNA-REWORK-2026-12-21.md, section "reptiles". The animals: western rattlesnake (adult and hatchling; the entity's
northern Pacific, southern Pacific, Great Basin, Mojave and sidewinder types share its shapes), western fence lizard, coast and
desert horned lizards (squamates family), desert tortoise and western pond turtle, adults and hatchlings (turtles family).
Round-2 snakes and lizards (gopher, garter, kingsnakes, rosy boa, desert iguana, alligator lizard, chuckwalla) are not changed:
`git status` after every rebuild shows none of their files.

Codes, variants, texture keys, drops, spawn rows, AI, sounds and animation codes are unchanged. What changes in the entity files
is only `client.sizeByType` (the new shapes are bigger in voxels, built at round 2's scale, so the client size shrinks to keep
the real length). The creative items' gui, hand and ground scales shrink by the same ratio.

## Files (all `tools/assets/fauna/` unless named)

- make_rattlesnake_f3.py (new): the rattlesnake on round 2's snake kit (make_snakes_shapes.Snake: segments cut where the curve
  bends, stepped cross-section, one texel grid from the snout). The resting pose is a tight stacked spiral built from the tail
  tip outward (`coil_path`): one flat loop, then the body climbs onto the loop and the neck rises in an S with the head on top,
  as the photos show. Rattle of 4 pale segments raised 22°. Head: skull, snout tilted down 7°, jaw, tongue, jowls flared ±16°
  (the triangular viper head), brow scales (sidewinder: horns). Skins per type: dark blotches with rounded corners, darker core,
  pale rim, flank blotches between, banded tail (Mojave: diamonds, white tail bands; sidewinder: faint). Animations (same codes):
  idle (breathing, head turn, tongue), sleep, walk (round 2's slither, frame count set so it does not slide at walk speed),
  rattle (raised S, buzzing tail), attack (strike, jaw open 40°), hurt, die (coil opens, rolls belly up).
- make_squamates_f3.py (new): fence and horned lizards on round 2's lizard kit (make_lizards_lib / make_lizards_shapes:
  tilted trunk slabs, chest and rump, two-bone legs with elbows and long toes, wedge head with snout and jaw). Fence lizard:
  rows of small dark chevrons with pale trails, male's blue belly patches edged dark and blue throat, orange thigh tops, banded
  tail. Horned lizard: flat round body, long pale occipital horns (coast 1.5, desert 1.0) and two temporal horns a side, a fringe
  of pale spikes along each flank (up-face planes, alpha-cut), paired dark blotches with pale rims, dark neck patches.
  Also writes the rattlesnake shapes and skins (it imports make_rattlesnake_f3) and the entities' client sizes.
- make_turtles_f3.py (new): both turtles. Shell built from tilted slabs (5 vertebral, costals and marginals each side, nuchal
  and pygal), so the dome is a smooth curve; scutes painted with growth rings (tortoise) or fine radiating lines (pond turtle);
  thick column legs with scaled forelegs and nails (tortoise), webbed paddles (pond turtle); pond turtle's dark-flecked crown and
  pale throat. Same animation codes (walk, run, idle, hide, sleep, eat, swim, swimfast, bask, hurt, die).
- make_squamates.py: build_art() now calls make_squamates_f3 (the r1 builder is kept as build_art_r1); sizes and item
  scales updated to match.
- make_turtles.py: `__main__` builds with make_turtles_f3 (`--r1` for the old one). make_turtles_entity.py: size_of from
  make_turtles_f3, item transforms scaled (ITEM_SHRINK).
- make_reptiles_f3_scenario.py (new) writes tools/clientrig/scenarios/fauna3-reptiles.yaml: round 2's snake shots (one sand
  plot, plates first, each animal frozen 25 up with /rw freeze and teleported back onto its mark). Side: vanilla European hare,
  rattlesnake, sidewinder, rattlesnake hatchling, fence lizard male, coast horned lizard, desert tortoise, its hatchling, pond
  turtle. Three-quarter front: rattlesnake, fence lizard, horned lizard, tortoise. scenariocheck estimate 11.7 min. Left out to
  stay under 12: gopher snake, female fence lizard, desert horned lizard, the coil from above (TOP_VIEW = True adds it).

Entity client sizes (old → new): rattlesnake NP 0.95 → 0.21, SP 1.02 → 0.225, GB 1.08 → 0.24, Mojave 0.92 → 0.205,
sidewinder 0.62 → 0.2, hatchlings 0.29/0.2 → 0.1; fence lizard 0.93 → 0.2, young 0.372 → 0.1; horned lizard 0.88/0.74 →
0.2, young 0.264/0.222 → 0.1; tortoise 0.4303/0.363 → 0.256/0.216, hatchling 0.128 → 0.1024; pond turtle 0.272/0.256 →
0.2176/0.2048, hatchling unchanged. Item gui scale: rattlesnake 1.5 → 0.35 (hand 0.8 → 0.18), fence lizard 6.0 → 1.5,
horned lizard 7.0 → 2.0 (hand 2.4 → 0.6); tortoise 2.3 → 1.37, its hatchling 2.6 → 2.08, pond turtle 2.3 → 1.84.

## Checks (before queueing f3-1)

- shapecheck (reptile shapes): clean. densitycheck (all five species): 0 findings (adults ≤ 160 texels a block, young ≤ 320).
- stepcheck rattlesnake: 5 findings, 2 warnings. Snout "stands proud of jaw" 2.1 texels: the snout lies on the jaw as the
  gopher snake's does (snakes-f2). Head chain 7 boxes (warning): skull, snout, jaw, tongue, two jowls, brow. The sidewinder
  hatchling's eye 0.34 (< 0.35) and "eye larger than one texel" (the dark stripe through the eye, 4x1); the sidewinder adult
  is flagged "black eye pixel" under the hatchling's texture name (the tool pairs them by shape). Lizards and turtles: clean.
- validate.py: 1 problem, not ours (lang key hoe-slab). assetcheck: colour maps 40 of 40, none added; textures referenced.
- stylecheck entity: local contrast high on the rattlesnakes (southern Pacific 453, its hatchling 519, sidewinder 293): the
  blotch-and-rim pattern; value spread (vd) 16.8 to 23.6 for snakes and lizards, round 2's gopher snake 21.0; turtles 10.6 to 11.1.

## Self-grade before f3-1 (offline renders only; not yet seen in game)

| Line | Rattlesnake | Fence lizard | Horned lizard | Desert tortoise | Pond turtle |
|---|---|---|---|---|---|
| Silhouette | 4: stacked coil, head on top, rattle up | 3.5: low lizard, bent legs, head still blocky | 3: horns read, body still boxy, fringe thin | 4: high dome, column legs | 3.5: low dome, head small |
| Palette fit | 4 | 4 | 4 | 4 | 3.5: dark, may read black in shade |
| Value and contrast | 3.5: blotches loud (stylecheck loc) | 3.5: chevrons faint at range | 3.5 | 4: ringed scutes | 3: flat dark shell |
| Pixel style | 4 | 3.5 | 3.5 | 4 | 3.5 |
| Detail and identity | 4: blotches, rattle, viper head | 3.5: blue belly only seen from low | 3.5 | 4: growth rings | 3.5: pale throat, fine lines |
| Model craft | 3.5: 137 boxes, the coil needs short segments (round 2's gopher snake has 74) | 4 | 3.5 | 3.5: hatchling shell reads as slats | 3.5: hatchling dark lump |
| Animation | 3.5: run slides (walk ×2.4 at flee speed) | 3: walk/run speeds not tuned | 3: same | 3.5 | 3.5 |
| In context | not seen | not seen | not seen | not seen | not seen |

Not checked: anything in game (f3-1 is the first look); dusk and seasons; the rattle, strike, swim and bask animations in game
(the rig cannot play an animation on a frozen animal); the female fence lizard, desert horned lizard, Mojave and the other
skins on a model in game; item icons in the gui.

## Integration (for the coordinator)

- No C#, lang, config or biorealms changes needed.
- The rattlesnake's flee uses walk ×2.4 (no "run" animation code), which slides at flee speed (about ×4.4 would match). Either
  a speed in the entity's animation map or a "run" code would fix it; both change animation data, so it is left to you.

## Runs

- f3-1 (first try): run 20261221-141930-4428 withdrawn by the coordinator before it ran. The rattlesnake shapes did not load:
  each coil segment was the child of the one before, 40 element levels deep (32 in the horned shape), and the game's JSON reader
  stops at about 30 ("The reader's MaxDepth of 64 has been exceeded", equids run 20261221-141008), so every rattlesnake was
  invisible and every run's `expect_no_log: Exception` failed. Fix (make_rattlesnake_f3.flatten / flat_shape): every 6th
  segment of a chain is hung on the segment 6 levels up, its rest turn and joint worked out in that ancestor's frame, and in
  every keyframe a turn and an offset that put it exactly where the chain put it. Checked numerically: every box corner of all
  four shapes, at rest and at every keyframe, within 0.0003 units of the chained shape. Where the game's straight-line blend
  between two keyframes would part the re-hung segments by more than 0.25 units half way (rattle, strike, death, the young's
  walk), the chained animation gets a keyframe there first (the same blend) and is re-hung again. Depth now 12 (adult), 11
  (horned and young). shapecheck clean; stepcheck as before.
- f3-1: run 20261221-142942-6946-fauna3-reptiles, output reference/photos/graphics/squamates/f3-1 (rattlesnake, sidewinder, hatchlings, fence lizard, coast horned lizard, tortoise, pond turtle,
  vanilla hare). Results: (pending).
- f3-1 graded by the coordinator: rattlesnake 4.2, sidewinder 4.2, hatchling 4.1, desert tortoise 4.1 (plates bordered like a
  woven crate), its hatchling 3.9 (slats), pond turtle 3.9, fence lizard 3.9, horned lizard 3.7. Largest fault: the lizard
  heads. The eye was a big black square low on the side at jaw level (it sat on the head's bottom texel row, under the
  pale lip row it overwrote); the horned lizard's crown hardly showed from the side or at 3/4; both heads read as boxes.
- f3-2 (fix of that one fault, make_squamates_f3.py):
  - Eyes (both lizards, adults and young; `eye()`): on the head's top texel row, under the brow, in the middle of the side;
    one dark-brown texel (36, 28, 22), not black, with a pale lid ring (the lids either side, the lower lid under it).
  - Fence lizard head: a wedge. Crown 1.5 x 1.0 x 2.0 tilted 14° nose-down from the neck; the snout narrower (1.5 wide against
    2.0) and longer (1.5), hung from the crown's top front edge and tilted a further 22° down; the jaw 2.0 long under both.
  - Horned lizard: occipital horns 2.0 long on the coast species (1.5 desert, 1.5 young; were 1.5 / 1.0 / 1.0), standing 42°
    up and 22° out behind the head, so they break the silhouette above the back from the side; temporal horns 75% and 60% of
    that, 30° and 20° up, fanned 44° and 70° out. Head: the snout (2.0 wide against the crown's 3.0) hangs from the crown's
    top front and tilts 26° down, the jaw is narrowed to 2.0: a short wide wedge.
  - Also: make_rattlesnake_f3._lerp keeps the keyframe's own element order (a set had made the rebuilt rattlesnake files
    reorder elements run to run; the content is the same).
  - Checks: shapecheck clean; densitycheck 0; stepcheck no lizard findings (rattlesnake findings as before).
  - Run 20261221-145222-9097-fauna3-reptiles, output reference/photos/graphics/squamates/f3-2. Results: (pending).
- f3-2 graded: rattlesnake 4.2, sidewinder 4.2, hatchling 4.1, fence lizard 4.0, horned lizard 3.85 (the pale back spikes read
  as scattered white shards: later), tortoise 4.1, its hatchling 3.9, pond turtle 3.9. The one fault for f3-3: the turtles'
  shells read as a wooden crate (square scute panels framed in near-black with a bevelled inner square, rim slats with dark
  gaps, a faceted box for a dome).
- f3-3 (make_turtles_f3.py, `Turtle.shell`, `shell_coords`, `shell_paint`): the shell rebuilt.
  - Dome: stacked layers on a continuous skirt, each inset from the one below (insets 0.5-1.5 units), the extents following an
    ellipse at each layer's middle height. Tortoise 4 layers of 1.5 over a 2.5 skirt (high dome); hatchling 1.0, 1.0, 0.5 over
    1.0, rounder; pond turtle 1.0, 1.0, 0.5 over 1.0 (low); its hatchling 0.5, 0.5 over 0.5. Each layer is two crossed boxes
    (long and narrow, short and wide; the short one's top 0.1 lower so no faces share a plane), so the plan is rounded. No
    per-scute boxes; 10 shell boxes for the adult tortoise (was 37 slabs). No down faces on the dome layers.
  - Scutes painted as texture across the layers: each texel's place on the dome is unrolled from the top (ledge plan radius plus
    the heights of the walls passed), so seams run on across box edges. Five vertebrals down the middle, four costals a side
    staggered against them, 24 marginals round the skirt. Seams one texel wide, the plate blended 42% toward a seam colour a
    few steps darker (not near-black); tortoise growth rings as soft shade (two faint rings, 22%) round a paler centre that
    grows with the distance from the seam; no bevel frames.
  - Colours: tortoise tan-brown (146, 118, 80) with pale centres (190, 162, 112); hatchling paler (168, 142, 98 / 208, 184,
    132); pond turtle olive-brown lighter than before (124, 114, 80, was 104, 98, 70) with sparse fine yellow flecks
    (206, 188, 110, about 5% of texels).
  - Element names the animations use (body, neck, head, jaw, arm/hand, leg/foot, tail) are unchanged; depth 2 for the shell.
  - Checks: shapecheck clean, densitycheck 0. stepcheck flags every layer as "stands proud" (2-3.5 texels) and the half-unit
    layers as lids: that is the stepped dome asked for; left as is.
  - Run 20261221-151835-11014-fauna3-reptiles, output reference/photos/graphics/squamates/f3-3. Results: (pending).
- f3-3 graded: tortoise 4.0 (was 4.1), its hatchling 3.95, pond turtle 3.95. The painted scutes and soft seams were right, the
  layered build was not: flat tops and vertical risers, a ziggurat of trays (tortoise) or stacked planks (pond turtle), the
  tortoise head sunk under the front lip. The one change for f3-4: f3-2's sloped faceted dome with f3-3's painting.
- f3-4 (make_turtles_f3.py `Turtle.shell`, `shell_coords`, `shell_paint`):
  - Faceted dome of rolled slabs: octagon outlines (sides and 45-degree corners) at four levels, the skirt's lower edge, the
    rim, the first ring's top, the second ring's top. One slab per edge between two levels, its outer face in the plane through
    the lower and upper edge, its thickness inward: no vertical risers. Tortoise: skirt 2.5 leaning out 12°, first ring 45° at
    the sides (38° at the ends), second ring 20° (17°), flat cap of two crossed boxes. Hatchling: 45° then 25°, rounder. Pond
    turtle: 22° then 10°, broad cap; its hatchling the same, small. 26 shell boxes, all children of body (depth 2).
  - The left and right slabs turned with x along the edge (their slope turn has Y at 90°, the angles' gimbal lock, and came out
    wrong); every turn asserted equal to the slab's frame.
  - Painting from the plan through each slab's own transform, so seams run on across slab edges; on steep faces the distances
    are stretched by 1 / the face's up component so seams stay one texel wide; skirt marginals by angle round the shell.
  - Colours as f3-3. The head and neck are as in f3-2 (unchanged in f3-3); the skirt no longer comes down over the neck.
  - Checks: shapecheck clean, densitycheck 0, stepcheck one heuristic finding (a pond turtle ring slab beside the cap box).
  - Run 20261221-154530-13335-fauna3-reptiles, output reference/photos/graphics/squamates/f3-4. Results: (pending).
- f3-4 graded (retry run 20261221-161908-15657; the first attempt failed at client start-up): tortoise 4.25, hatchling 4.15,
  pond turtle 4.05 (its side shot from too high: a flat plate), rattlesnake 4.2, sidewinder 4.2, hatchling 4.1, fence lizard
  4.0, horned lizard 3.9. The one fault for f3-5: the coast horned lizard's back, pale slabs standing diagonally out of it
  like shards (rubble).
- f3-5 (make_squamates_f3.py `hornedlizard`, `horned_paint`; all four horned lizards, one builder):
  - The shards removed: the alpha-cut fringe plates gone; the occipital horns lower and shorter (coast 1.5, desert 1.25,
    young 1.0; 28° up, 18° out; were 2.0 / 1.5 / 1.5 at 42°), the temporal horns short points fanned out to the sides of the
    skull (58° and 80° out, 14° and 8° up, half and 0.4 of the occipital), the horn colour tan-pale (218, 204, 174), not white.
  - Flat rounded oval: the back slabs no wider than the belly box (they overhung the flanks), and along each flank of chest,
    body and rump a slab rolled 48° down and out from the back slab's edge to near the ground, so the section is a low rounded
    oval, not a box. The fringe: a row of single-voxel points (0.5 cube) along each flank slab's lower edge, every 0.75 or so,
    pale tan with a darker underside.
  - Paint: the back's scales flush pale points (blend 0.5, not white, kept off the blotches and their rims); the paired
    dark-brown blotches with their pale rear edges as before; the flank slabs ground colour with small pale points, paler low.
  - Scenario: the pond turtle's side shot from a lower eye (about 1 block over the floor, pose `sidelow`), as asked; the
    rest unchanged. Estimate 11.9 min.
  - Checks: shapecheck clean, densitycheck 0, stepcheck no horned lizard findings.
  - Run 20261221-165331-17718-fauna3-reptiles, output reference/photos/graphics/squamates/f3-5. Results: (pending).
- f3-5 graded: coast horned lizard 4.05 (flat lizard now), pond turtle 4.1 (sidelow works); the rest unchanged. The one fault
  for f3-6: the lizard feet and limbs, large flat stars of long splayed toes on stick-thin limbs (paddles, spider legs).
- f3-6 (make_squamates_f3.py, the toe tables and the `LS.pair` calls; fence and horned lizards, adults and young):
  - Feet about half the spread: soles 0.5 long (were 1.0) and 1.0 / 0.75 / 0.5 wide (fence adult / fence young and horned
    adult / horned young; were 1.0); toes one texel wide and short (0.5, the fourth hind toe 1.0 the longest; the fence
    lizard's were up to 2.0), fanned at most 22-34° out (were up to 46-62°).
  - Upper arm and thigh thicker than the lower limb: fence and horned adults 1.0 x 1.0 (upper arms were 0.5), the young 1.0
    fore-aft x 0.5; forearms and shins 0.5. Horned lizard limbs stay short (1.0 / 1.25).
  - Walk and idle checked numerically: the planted feet stay at 0.31-0.41 units over the ground through the cycle (the kit's
    sole height), the swinging feet lift 0.25-0.4; nothing below the ground.
  - Checks: shapecheck clean, densitycheck 0, stepcheck no lizard findings.
  - Run 20261221-171912-19875-fauna3-reptiles, output reference/photos/graphics/squamates/f3-6. Results: (pending).
- f3-6 graded: feet landed; fence lizard 4.1, coast horned lizard 4.1; others unchanged. The one fault for f3-7: the fence
  lizard male's blue, one thin saturated navy bar along the lower side like a strap.
- f3-7 (make_squamates_f3.py `fence_paint`; the male's skin only, fencelizard-male.png; the female and hatchling had no blue
  and keep none):
  - The bar replaced by a patch: on the middle trunk segment only (behind the forelimb), 3 texels long and the belly side's
    2 texels high, medium cobalt (62, 102, 168, was navy 46, 84, 150) with a one-step lighter centre (86, 128, 192); its dark
    upper margin the back slab's lowest row over it, blended (that face is in shade, full black read as a hole); on the belly
    face the matching patch, the outer column blue and the next one in, its black inner edge.
  - Throat: a small blue patch each side (one texel on each side of the throat's underside and one low on each side of the
    neck), not the whole throat.
  - Run 20261221-173746-21240-fauna3-reptiles, output reference/photos/graphics/squamates/f3-7. Results: (pending).
- f3-7 graded: the blue patch landed (fence lizard male 4.15). The one fault for f3-8: the fence lizard's back and tail
  pattern, full-width dark bars across the back and strong tail bands (a ladder, not a fence lizard).
- f3-8 (make_squamates_f3.py `fence_paint`, the back slabs and tail; all three fence lizard skins, male, female, hatchling):
  - Back: no bars across. Each side of the plain spine row a row of small wavy chevrons, one every 3 texels, the two sides
    a texel out of step: a dark mark (blend 0.72) on the top's outer texel stepping one texel back and down onto the side's
    first row, a pale texel behind each (0.3). The spine row is left plain, so the rows never join.
  - A faint pale dorsolateral line: the side's first row where no chevron sits, blended 0.22 toward pale.
  - Scale ticking: single texels a little darker (0.25 toward dark, ~18%) or lighter (0.45 toward light, ~12%) over the
    ground colour. The male's teal flecks sparser (10%, blend 0.55) and kept off the chevrons; his cobalt patch unchanged.
    The female and hatchling get the same back, no cobalt.
  - Tail: bands at about a third of the old contrast (blend 0.23 toward dark, was dark at 0.7) and fading to none by the
    fifth segment; 1-texel ticks over it.
  - Every texel a face's UV touches is painted (checked per face against the PNG alpha: 0 faces with unpainted texels, all
    three skins).
  - Checks: shapecheck clean, densitycheck 0 (shapes unchanged; textures only). Only the three fence lizard PNGs changed.
  - Scenario for this round: `make_reptiles_f3_scenario.py --only hare,fencelizard` (a filtered run now also brings the
    female fence lizard and desert horned lizard into side and 34front): hare side, fence male and female side and 34front,
    about 8 min. The unfiltered generator still writes the full 11.9-minute run.
  - Run 20261221-180232-23414-fauna3-reptiles, output reference/photos/graphics/squamates/f3-8. Results: (pending).
- f3-8 graded: fence lizard male 4.25, female 4.2; chevrons and the quiet tail kept. The one fault for f3-9: the fence
  lizard's head, a stack of boxes with a flat slab snout and a lower jaw level with or past the upper (a duck bill); from
  3/4 front the chin a flat pale square with dark bars.
- f3-9 (make_squamates_f3.py `fencelizard` adult head and `fence_paint`; fencelizard.json, the three fence lizard skins):
  - A short blunt wedge stepping in from the crown (head, 2.0 wide, unchanged, the eye on it) to the snout (1.0 long, 1.5
    wide, 0.5 high) and a rounded tip (new element `nose`, 0.5 long, 1.0 wide). The snout hangs from the crown's top front
    edge and slopes down 18° from it (the rolled top front edge), the tip a further 14°.
  - The lower jaw now a child of the snout: 1.0 wide (inset 0.25 a side under the 1.5 upper), 1.0 long so it ends under
    the tip's back edge (the upper jaw 0.5 longer), its rear on the crown's underside line, rising 16° to the chin. Was 2.0
    long, reaching past the snout, under the crown with a step.
  - Animated elements (head, neck) unchanged; snout, nose and jaw carry no keyframes. Lowest head point per animation is
    the same or higher than before (idle 1.52, walk 1.59, bask 0.56 vs 0.02), so nothing new in the ground.
  - Chin and throat (jaw, head and neck undersides): pale ground with faint (0.2) single-texel dark dashes on a diagonal,
    no bars. Jaw sides ground paling to the chin, the lip row paler.
  - Male: blue on the throat's sides only, the head underside's outer columns at the rear and the neck sides' lowest row.
    The neck's underside is 2 texels wide, so its old edge columns made a bar across; no blue there now.
  - The hatchling's shape is unchanged; its skin changes only by the chin dashes (the shared paint).
  - Checks: shapecheck clean, densitycheck 0, stepcheck no fence lizard findings, UV coverage 0 unpainted faces.
  - Run 20261221-182311-25230-fauna3-reptiles, output reference/photos/graphics/squamates/f3-9. Results: (pending).
- f3-9 graded: fence lizard male 4.3, female 4.3; the head kept. Fence lizards parked (left for later: bulky angular
  shoulder and elbow plates on the front legs, a slightly cold grey ground). The one fault for f3-10: the horned lizards'
  identity features, occipital horns read as flat slabs, the lateral fringe a comb of identical teeth.
- f3-10 (make_squamates_f3.py `hornedlizard`, new helpers `spike` and `q4`, `horned_paint` horn and fringe; both kinds,
  adults and young; shapes and skins of all four horned lizards):
  - Crown: tapered spikes of stacked shrinking boxes (`spike`: each piece centred on the last's far face), rooted a quarter
    inside the skull's back. Centre pair longest (coast 1.5, desert 1.25, young 1.0): base 0.75 square, then 0.5, then a
    0.25 point; 10° out from straight back. Second pair 0.7 as long (0.5 base, 0.25 point), 30° out. Adults also a short
    temporal spike at each back corner, 55° out. All tilted up 18° in the head's frame, 15° in the world at rest (temporals
    11°). Six horns on adults, four on the young. Old horns crossed inward (yaw sign); fixed.
  - Fringe: per side 8 (coast), 7 (desert), 6 (young) spikes spread evenly along chest, body and rump flank edges,
    alternating large (0.5 base and a 0.75 point) at the edge and small (one 0.75 point, 0.25 thick) a quarter higher up
    the flank, so the row waves; each points out, about 8-10° down and 20° back.
  - Paint: horns darker at the root (a hornbase blend), buff in the middle, pale buff (236, 224, 192) at the point; the old
    paint had the tip end darker. Fringe: tan base, pale point, undersides darker.
  - Element names: hornO/hornT* replaced by horn{0,1,2}{L,R}[b,c]; fringe{seg}{side}{j}[b]. None carry keyframes.
  - Checks: shapecheck clean, densitycheck 0 (all four), stepcheck no horned lizard findings, UV coverage 0 unpainted.
    Spikes stay above the ground in idle, walk, run, hurt (0.69 adult) and bask (0.2); die rolls over as before.
  - Scenario: `make_reptiles_f3_scenario.py --only hare,hornedlizard,fencelizard-male`: hare side, fence male (control),
    coast and desert horned lizards side and 34front; about 9 min.
  - Run 20261221-183956-27231-fauna3-reptiles, output reference/photos/graphics/squamates/f3-10. Results: (pending).
