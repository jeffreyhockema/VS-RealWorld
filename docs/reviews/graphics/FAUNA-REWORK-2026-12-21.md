# Fauna rework, 2026-12-21: the 36 released animals still below 4.5

The user asked, after seeing the 25 new animals of round 2 at 4.5, to rework the older animals that never reached it. The list and the
current look of each are in the gallery made that morning: reference/photos/graphics/gallery-2026-12-21/ (img/ holds the in-game crops
it shows, web/index.html the page). Goal: every one of them, adult and young, at **4.5**, graded the same way as round 2.

Worktree `D:/RealWorld/wt-fauna`, branch `fauna-2` (shared by all agents). Never touch the main checkout.

## Read first

1. FAUNA-2026-12-21.md: the brief of round 2. Its sections "What changes this time: build the way vanilla builds", "Grading" and
   "Rules", and its closing methodology review, all hold here, except where this file says otherwise.
2. WORKFLOW.md and FAUNA-2026-12-14.md ("Fauna defect checklist", the methodology reviews, "Rig notes").
3. FAUNA-REVISIT.md, the row of each of your species, and your family's last round docs (`<family>-r1.md`, `-r2.md`...).
4. A round-2 doc that worked, for the method in practice: badger-f2.md, snakes-f2.md or flyingsquirrel-f2.md.

## What is different from round 2: these animals are released

- **Worlds made with 0.910 to 0.930 must keep loading unchanged.** Keep every entity code, variant and texture key, item code, drop, spawn
  row, AI task, sound and animation code that the entity file or C# uses. Change shapes, textures and the keyframes of animations.
  If an animation code must go or be renamed, say so in your round doc and ask the coordinator; do not do it yourself.
- **Your family's generator may now change your own species' outputs**, and only those. Animals that share a generator or library and
  are not on your list (coyote and bobcat share code with the cougar, for example) must come out byte for byte the same: check with
  `git diff --stat` after every rebuild.
- **Rebuild, do not patch.** These models stalled at 3.4 to 4.0 through six or more rounds of tweaks. Round 2 got its first rounds to
  4.2-4.4 by building the vanilla way from the start. Expect to rebuild the body, and often the head, from scratch with tilted masses,
  slab limbs and strong contrast, then keep what already works (most coat patterns and the identity marks in the gallery's notes).
- **Young** are graded too; build them as their own proportions (bigger head, shorter legs and muzzle), not a scaled adult.

## Agents and their animals

The "why" and "needs" lines are the gallery's. Grades are the last in-game ones. Each agent owns the generators and files of its
families (`tools/assets/fauna/make_<family>*.py`, the outputs they write, `lang/parts/<family>.json`, one scenario
`tools/clientrig/scenarios/fauna3-<agent>.yaml`, one round doc `docs/reviews/graphics/<agent>-f3.md`).

### cats-pronghorn: cougar, pronghorn (families cougar, pronghorn)

- **Cougar** 4.0, kitten 3.6. Short, deep, straight-sided trunk, post-like legs; the real cat is long and low, small head on a thick neck.
  Needs: trunk about a third longer, chest hanging lower than the belly, shaped thighs. Shares make_coyote_cougar_lib.py with the coyote.
- **Pronghorn** buck 3.8, doe 3.7, fawn 3.55. Coat right; body a plain box, chest a flat plate standing in front of the neck. Needs: chest
  sloping into the neck, a narrow waist, thinner legs.

### equids: feral horse, burro (family equid)

- **Feral horse** 3.6-3.7, foal 3.5. One deep rectangle, post legs, neck low so the head hangs in front of the chest. Needs: neck rising
  from the withers, shaped shoulder and rump, legs tapering to knee and hock.
- **Burro** 3.6. The same box, little contrast: the pale muzzle, eye ring and belly hardly show.
- Both are tamed and ridden. Keep the rider's seat, the attachment points tack and saddles use, the riding animations (walk, trot,
  canter, gallop) and the colour variants working. Test mounting and riding in the game (the rig can) before calling it done.

### whales: orca, gray whale, humpback (family whales)

- **Orca** 3.95, calf 3.7. Ragged lower jaw, tail end a thin stick from the side.
- **Gray whale** 3.7. One long even cylinder; sparse blotches where the real skin is densely marbled with pale scars and barnacles.
- **Humpback** 3.65. The knobbly head and the pleated throat barely show. Needs knobs on the snout, clear throat grooves, longer flippers.
- The dolphin and porpoise of round 2 (dolphins-f2.md) reached 4.5: read how.

### pinnipeds: harbor seal, Steller sea lion, California sea lion, northern elephant seal (family pinniped)

- **Harbor seal** 3.55, pup 3.4. Head a stack of stepped boxes, spots like broken letters. Needs: one skull and one muzzle box, round spots,
  a spindle tapering at both ends.
- **Steller sea lion** bull 3.45, cow 3.3. Head a staircase of slabs, trunk a crate.
- **California sea lion** 3.4 both. Neck and head stacked blocks with gaps; the bull's forehead bump sits on top like a hat.
- **Northern elephant seal** bull 3.35, pup 3.35. The drooping nose is missing; a grey box. Needs the nose, a rearing pose, a scarred chest.

### weasels: sea otter, river otter, fisher, Pacific marten, wolverine (families otters, mustelids)

- **Sea otter** floating 3.75, ashore 3.4, pup 3.4. A wide black bar reads as an open mouth. Needs a small nose pad on pale whiskered
  cheeks, paws on the chest.
- **River otter** 3.5. Four even boxes on tiny legs with big square feet. Needs a taper into a thick tail, a flat wide head, longer legs.
- **Fisher** 3.6-3.8, kit 3.5. Good outline, coat so evenly dark the shape disappears, feet flat bricks. Needs a grizzled grey head and shoulders.
- **Pacific marten**. Long box muzzle, so it reads as a dog. Needs a short pointed wedge face, round ears, a cream bib seen from the side.
- **Wolverine**. Brow a visor over a hidden face; the front legs merge into one block. Needs an open face, separate legs, shaggy coat, bushy tail.
- The badger and ringtail of round 2 (badger-f2.md) are the nearest successes.

### rodents: hoary marmot, yellow-bellied marmot, pika, California ground squirrel, beaver, mountain beaver (families smallrodents, rodents)

- **Hoary marmot** 3.75. An even box on short legs, a pale muzzle like a mask. Needs a heavy pear widest at the hips, back sloping up to the head.
- **Yellow-bellied marmot** 3.6. Same body; the yellow is a painted stripe, not fur.
- **American pika** 3.4. Should be a round ball with round ears; ours is a cube with a cube head. The rig's crop missed it: use a closer camera.
- **California ground squirrel** 3.5. Brick with a pig snout, tail a short flat box. Needs a slim pointed head, curved back, long feathered
  tail, pale shoulder flecks. The Douglas squirrel of round 2 (treesquirrel-f2.md) reached 4.5.
- **American beaver** 3.5. Flat back; a real one is hunched, highest over the hips, head low. Teeth look like an orange tag.
- **Mountain beaver** 3.45. A stepped crate; should be a plump, blunt-headed ball of fur.

### lagomorphs: snowshoe hare, desert cottontail, brush rabbit, mountain cottontail (family lagomorphs)

- All 3.55-3.6. The haunch is an upright block stuck on the side; the hare's big hind feet do not show; the desert cottontail's tail is
  as big as its head; the brush rabbit is far too dark and flat (real: warm speckled grey-brown, compact and round); the mountain
  cottontail cannot be told from the desert one (paler belly, buff flanks). Vanilla's hare is the yardstick (about 4.3 in our light):
  beat it.

### skunks: Virginia opossum, striped skunk, western spotted skunk (family skunkopossum)

- **Opossum** 3.6. Snout a tube with a pink cap. Needs a long white wedge face, shaggy ragged coat.
- **Striped skunk** 3.6. Posture right; tail two square boxes. Needs a huge soft plume, widest in the middle, from ragged fur planes.
- **Spotted skunk** 3.6. Mostly black with a few marks; the real coat is a maze of broken white stripes, about half white.

### reptiles: western rattlesnake, western fence lizard, horned lizard, desert tortoise, western pond turtle (families squamates, turtles)

- **Western rattlesnake** 3.85, hatchling 3.6. The coil is an even ring with a hole; pattern random pixels. Needs a tight stacked spiral with
  the head on top, dark blotches with pale edges down the back. The five snakes of round 2 (snakes-f2.md) reached 4.5 with rolled
  slabs crossed at each bend: reuse that construction.
- **Western fence lizard** 3.6. Checkerboard on a box. Needs rows of small chevrons, bent legs with elbows and long toes, wedge head.
  The three lizards of round 2 (lizards-f2.md) reached 4.5.
- **Horned lizard** 3.55. The crown of horns barely shows; head a plain box. Needs taller pale horns, a spine fringe round a flatter, rounder body.
- **Desert tortoise** 3.65, hatchling 3.45. Shell a stepped pyramid. Needs a smooth high dome from tilted slabs, ringed plates, thick elephant legs.
- **Western pond turtle** 3.45. Head a long flat block, shell a patchy slab. Needs a short rounded head with a pale throat, a low smooth dome,
  fine dark lines on the shell.

## Rig

Same queue as round 2: `export REALWORLD_RIG_QUEUE="$LOCALAPPDATA/realworld-rig-queue-fauna"`, then from `/d/RealWorld/wt-fauna`
`bash tools/clientrig/queue.sh add tools/clientrig/scenarios/fauna3-<agent>.yaml "reference/photos/graphics/<family>/f3-<n>" <agent>`.
One queued run per agent at a time, under 12 minutes, only the weakest and newest shots, one vanilla yardstick of the nearest size in
every run (wolf, fox, hare, raccoon, hen, or for the whales and seals the round-2 dolphin, which is at 4.5). Use ShotBot `freeze` with
the teleport-back for every shot; FAUNA-REVISIT.md lists the scenarios whose animals drifted out of frame. Do not wait for a run:
queue it and end your turn with the run id; the coordinator resumes you with the grade.

## Results

| animal | before | after | rounds | note |
|---|---|---|---|---|
| cougar / kitten | 4.0 / 3.6 | 4.3 side, 4.25 3/4 / 4.25 | 11 | kitten coat tan, small spots; open: kitten boot legs, flank seam, adult 3/4 flank ridge |
| pronghorn buck / doe / fawn | 3.8 / 3.7 / 3.55 | 4.3 / 4.3 / 4.2 | 11 | fawn head wedge (f3-11), eyes now a bit large |
| feral horse stallion / mare / foal | 3.6-3.7 / 3.6-3.7 / 3.5 | 4.4 / 4.4 / 4.35 | 9 | plates sunk, legs tapered; ride test passed f3-6; open: box head, dot eye |
| burro / foal | 3.6 / - | 4.4 / 4.3 | 9 | as horse |
| orca bull / calf | 3.95 / 3.7 | 4.4 / 4.3 | 12 | spline-span swell f3-12; open: saddle patch |
| gray whale / calf | 3.7 / - | 4.35 / 4.3 | 12 | rebuilt on orca build f3-4; low irregular knuckles f3-11 |
| humpback / calf | 3.65 / - | 4.35 / 4.25 | 12 | |
| harbor seal / pup | 3.55 / 3.4 | 4.3 / 4.3 | 11 | lofted octagon trunk; border-texel paint order fix f3-11; open: spots |
| California sea lion bull / cow / pup | 3.4 / 3.4 / - | 4.3 / 4.3 / 4.2 | 11 | f3-8 13-box chain regressed, reverted f3-9 |
| Steller sea lion bull / cow | 3.45 / 3.3 | 4.2 / 4.2 | 11 | |
| elephant seal bull / pup | 3.35 / 3.35 | 4.2 / 4.25 | 11 | open: rust-looking shield, proboscis box; pup too like harbor pup |
| sea otter / pup | 3.4 / 3.4 | 4.35 / 4.25 | 10 | rebuilt f3-3; open: eyes vanish from 3/4 (f3-10), head lid |
| river otter / pup | 3.5 / - | 4.2 / 4.15 | 10 | |
| fisher / kit | 3.6-3.8 / 3.5 | 4.3 / 4.2 | 10 | |
| Pacific marten / kit | - | 4.3 / 4.25 | 10 | |
| wolverine / kit | - | 4.35 / 4.2 | 10 | face f3-w1 |
| hoary marmot / pup | 3.75 / - | 4.2 / 4.15 | 9 | coat ticking f3-6 |
| yellow-bellied marmot | 3.6 | 4.2 | 9 | |
| American pika / pup | 3.4 / - | 4.15 / 4.0 | 9 | egg body f3-8, small face f3-9; open: back panel, edge-on ear |
| California ground squirrel / pup | 3.5 / - | 4.15 / 4.1 | 9 | |
| American beaver / kit | 3.5 / - | 4.1 / 4.05 | 9 | |
| mountain beaver / kit | 3.45 / - | 4.0 / 4.0 | 9 | |
| desert / brush / mountain cottontail | 3.55-3.6 | 4.45 / 4.4 / 4.35 | 10 | sunk haunch f3-10 |
| snowshoe hare summer / winter | 3.55-3.6 | 4.4 / 4.45 | 10 | |
| cottontail kits, leverets | - | 4.35 | 10 | open: cube heads, winter leveret eye ring |
| striped skunk / female / kit | 3.6 | 4.4 / 4.4 / 4.35 | 10 | rump arch f3-10; open: tail hose; loc margin 3 |
| spotted skunk / kit | 3.6 | 4.3 / 4.25 | 10 | stylecheck flat 0.49/0.52 out of band: fix before merge |
| opossum / joey | 3.6 | 4.3 / 4.3 | 10 | |
| western rattlesnake / sidewinder / hatchling | 3.85 / - / 3.6 | 4.2 / 4.2 / 4.1 | 10 | open: flee-slide decision |
| western fence lizard male / female | 3.6 | 4.3 / 4.3 | 10 | chevrons f3-8, wedge head f3-9 |
| horned lizard coast / desert | 3.55 | 4.15 | 10 | spike crown f3-10, a little cluttered |
| desert tortoise / hatchling | 3.65 / 3.45 | 4.25 / 4.15 | 10 | |
| western pond turtle | 3.45 | 4.1 | 10 | |

Paused 2026-12-21 evening by the user with no animal at 4.5 (closest: desert cottontail and winter snowshoe 4.45). Model size grew:
the 73 changed shapes went from 13,647 to 29,622 faces (2.2x); horse and burro about 1,000 faces against vanilla's largest, the brown
bear, at 516; the hares 590 against vanilla's hare 104. Measure the cost and cull hidden faces before release.

## Hidden faces switched off (2026-12-21 evening)

`tools/assets/fauna/cullfaces.py` turns off (`"enabled": false`, as vanilla does) every face whose outside lies inside a closed, opaque
element on the same joint: 2,485 of 37,961 faces of the mammal, reptile, equid and pinniped shapes (7%; hares and rabbits 18%, horses
and burros 10%, whales none). Offline renders before and after, five views and rest plus walk/idle/run/swim/sit/lie/sleep/eat poses:
no change except single-pixel seam rows where a hidden face's edge used to show. Generators write every face on: run
`cullfaces.py <shape dir>` after any generator, and `cullfaces.py --check <dirs>` before a release (exit 1 if a shape is uncut).

## Frame cost of the animals, and a fix shelved (2026-12-21 night)

Clean herd test (`reference/photos/graphics/fps2`, frame cap off, extra ms per frame over an empty scene; released -> fauna-2):
100 cottontails 1.2 -> 2.7 (vanilla hare 1.1), 40 rattlesnakes 0.6 -> 1.4, 30 burros 1.0 -> 1.5, 30 horses 1.1 -> 1.45, 40 seals
0.6 -> 1.0, 10 humpbacks 0.2 -> 0.45. Culling hidden faces changed nothing measurable. Every herd fits ~7 us per animal plus ~0.19 us
per shape element: the game's ClientAnimator works out every element's matrix every frame for every animal in view, moving or not.

Researched and shelved by the user: a Harmony patch that stops the animator at the last element that matters (joints, head/neck,
attachment points), with children reordered so those come first. Predicted: cottontails 100 -> ~1.1 ms, horses 30 -> ~0.5, humpbacks
10 -> ~0.1, no visual change. Shelved because in play the wildlife around the player costs ~0.2-0.6 ms against 3.5-5 ms for our dense
forest (`fps-forest-2`, `fps-forest-vanilla-2`), and the patch reaches into engine internals (rechecked every game update) and the
code other performance mods (OptiTime, Komet, Synergy) patch. Revisit if many of our animals on screen at once (the zoo, herds)
shows a real cost. The cheap alternative: fewer elements on the hares (103 now).
