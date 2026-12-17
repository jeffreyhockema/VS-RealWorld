# Graphics push: mammals, round 1

Family: cougar, coyote, hoary marmot, pika, horse (6 coats) and burro (2 coats), adults and foals, and the pinnipeds (harbor seal,
California sea lion, Steller sea lion, northern elephant seal; male, female, pup). Workflow and rubric: WORKFLOW.md.

## Sheets

- Generator: `tools/assets/fauna/mammals_sheet.py --round 1 --sub before|after` (renders through tools/assets/entityrender.py,
  triptychs through sheet.py). Every asset beside its nearest vanilla animal at the same pixels per block and light, plus a real
  photo (reference/photos/graphics/mammals/photos/, Wikimedia Commons, sources.txt there).
- Before: reference/photos/graphics/mammals/r1/before/ (`_contact.png` plus one sheet per asset)
- After batch 1: reference/photos/graphics/mammals/r1/after/
- Nearest vanilla: wolf (cougar, coyote), fox (coyote, pups), hare and raccoon (marmot, pika), elk female and calf (horse,
  burro: vanilla 1.22 has no horse; our equids are re-proportioned elk rigs), brown bear (pinnipeds: vanilla has no marine mammal).
- Renderer caveat: entityrender.py ignores face uv rotation and draws one-sided planes, so the elk-derived adult equids (mane
  planes, tack elements) look garbled offline, vanilla's elk too. Judge adult equids from the in-game shots
  (reference/photos/wa-ca/fauna-equids-4).
- In-game state before this round: reference/photos/wa-ca/fauna-canids-cats-6, fauna-pinnipeds-7, fauna-equids-4,
  fauna-smallrodents-3.

## Self-scores (1-5), weakest first

Lines: Sil(houette), Pal(ette), Val(ue), Pix(el style), Det(ail), Craft (model), Anim(ation), Ctx (in context).

| Asset | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | vd before > after | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| Sea lions (CA m/f/pup, Steller m/f/pup) | 2 | 3 | 2 | 3 | 2 | 2 | 3 | 2 | 7.6-16.9 (unchanged) | Three stacked bricks with plank flippers; no chest/neck mass, the male's crest sat on the head like a hat (now a low ridge); flat speckle, no face or flipper structure. |
| Elephant seal bull | 2.5 | 3 | 2 | 3 | 2 | 2 | 3 | 2 | 6.1 | Long and low reads, but the back stepped in square blocks (now sloped); the trunk is three hanging boxes. |
| Harbor seal, elephant seal cow and pups | 2.5 | 3.5 | 2.5 | 3 | 2.5 | 2 | 3 | 2.5 | 10.5-16.9 | Torpedo reads at range; head is a box on a box, eye read as a white goggle square (glint now dull); pups are near-flat dark fills (vd 16.9). |
| Foals (6 horse coats, 2 burro) | 3 | 3 | 2 > 3 | 2 > 3 | 2.5 | 3.5 | 4 | 3 | 18.1-26.4 > 12.9-18.5 | Was one flat orange/grey fill (flat 0.6-0.7, outside vanilla's 0.48); now dorsal shade, pale belly and muzzle, darker lower legs, stepped fur grain. Still elk-calf proportions (short neck, deer head). |
| Cougar adult | 3 | 3.5 | 3 | 3 | 3 | 3 | 3.5 | 3.5 | 19.6 | Long tail and low body read; head and neck are blocky (known from pass 4), texture density below the band (dens 0.88). |
| Hoary marmot (adult, pup), yellow-bellied | 3.5 | 3 | 2.5 | 3 | 3 | 3 | 3.5 | 3 | 16.3-19.1 | Black/white/brown fields too hard and blocky against vanilla's grainy hare; grizzled silver of the hoary marmot not there. |
| Horse adults (6 coats) | 3.5 | 3.5 | 3 | 3 > 3.5 | 3 | 3.5 | 4 | 3.5 | 14.7-20.0 > 12.9-17.9 | Vanilla elk rig re-proportioned, reads as a horse in game; coats were gradient-flat (ncol 0.01), now light fur grain; black coat lifted (was crushed to p98 55). |
| Burro adults (grey, brown) | 3.5 | 3.5 | 3 | 3.5 | 3.5 | 3.5 | 4 | 3.5 | 11.8-12.8 > 9.2-12.4 | Pale muzzle, belly, dorsal stripe and shoulder cross present. |
| Cougar kitten | 3 | 3.5 | 3 | 3.5 | 3 | 3 | 3.5 | 3.5 | 12.5 | Spotted kitten coat; inherits the adult's blocky head. |
| Pika (adult, baby) | 3.5 | 3.5 | 3 | 3.5 | 3 | 3.5 | 3.5 | 3.5 | 10.9-11.4 | Round body and ears read; a little flat (std 16-22). |
| Coyote (adult, pup) | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 4 | 3.5 | 12.8-13.6 | Wolf rig recoloured; grizzled back, rufous legs, pale throat; nearest to done. |

## Batch 1 (offline, this round)

1. Foals (make_equid.py `baby_texture`): form shading (darker back, pale belly and muzzle, darker lower legs per coat, tail in
   the mane colour) and `fur_grain` (stepped light/dark texels in short strands, vanilla's hand-painted look). vd 23-26 > 13-18.
2. Horse and burro adults: the same grain, lighter (amp 0.05); black coat stops lifted so it has a sheen instead of a crushed fill.
3. Pinnipeds (make_pinniped.py): `slope_back` tilts the middle and hip boxes toward the tail (no square steps on the back);
   the sea lion male's crest is a low ridge along the crown, not a box on top; the eye glint is a dull grey texel, not white.

Not yet in game. No rig run queued this round (batch 2 first, then one run of fauna-pinnipeds plus fauna-equids).

## Batch 2 (offline; coordinator's order: pinnipeds, cougar, marmot, foals)

Sheets: reference/photos/graphics/mammals/r1/batch2/ (our animals in the idle pose; vanilla's at rest).

1. Pinniped skins (make_pinniped.py `paint`): stepped grain in short strands in place of the gaussian per-texel jitter (plus an
   added step on dark coats, which a pure multiply left flat), a wet-sheen band high on the flanks, smoother flippers with a paler
   edge, faint whisker pits (the dark dots read as blotches). Pups and the California bull get a pale belly and lighter flank
   under the dark back, so their form reads (California pup std 9 > 22, elephant seal pup 8 > 21, Steller pup 9 > 21).
2. Sea lion posture, still the simple plan (no new torso boxes): the idle sits up (chest -22), the fore flipper is a short arm
   straight down to the sand plus a long paddle lying flat and pointing back (arm 4 voxels, paddle 5.2, was 5 + 4.6 that plunged
   into the ground); stand, walk and bark use the same planted arm and flat paddle.
3. Seals: eyes 1.5 voxels (3 texels; phocids have huge dark eyes).
4. Cougar (cougar_shape.py): the wolf's neck ruff and big fur cheeks shrunk away (they made the head read as a block), the neck
   slimmer, the muzzle deeper and broader, the head carried more level (rz 30 > 22). Texture density not yet touched.
5. Hoary marmot (make_smallrodent.py): grizzled silver mantle over neck and shoulders, brownish rump, grey-brown cap (was near
   black) with a dark bridge down the top of the muzzle above the white band, stepped light-tipped grizzle; feet a touch lighter.
   Yellow-bellied marmot and pika are byte-identical.
6. Foals (make_equid_shape.py): longer, deeper muzzle and a longer upper neck on the calf rig (horse and burro).
7. fauna-pinnipeds scenario: the sand close shots at fov 40 (pups fill the frame), back to 70 for the wolf yardstick.

## In game, batch 1 + 2 (fauna-pinnipeds)

Shots: reference/photos/graphics/mammals/r1-game-pinnipeds/20261213-004837-27804-fauna-pinnipeds/ (sheet.jpg; 162 steps passed).

- Sea lions now sit up on planted fore flippers in the idle (arm down, paddle flat): the California bull, cow and the Steller bull
  read as sea lions at a glance (sand-californiasealion-pup.png shows four of them), the pups as small dark sea lions. Heads still
  read a little dog-like (muzzle box with a black nose end).
- Phocids from behind (sand-harborseal-pup.png): the sloped middle and hip boxes show as terraces, three box tops at different
  heights; the slope helps the side view only. Next: tuck the hip under the middle box (overlap, not a step) and narrow it.
- Skins: stepped grain reads as vanilla-like fur noise; the dorsal-to-ventral gradient and the sheen band are too weak to see at
  game distance. Next: stronger value split (back 25-30 % darker than belly), sheen as a few clearly lighter texels.
- Framing: every animal is spawned on one spot, so at fov 40 the close shots are crowded and lookat often frames a neighbour
  (the Steller cow shot is a close-up of a flipper and the elephant seal cow beside it). Next: spawn each species a few blocks
  apart, then lookat.

Self-scores after this run (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx): sea lions 3 / 3 / 2.5 / 3 / 2.5 / 2.5 / 3.5 / 3;
phocids 2.5 / 3.5 / 2.5 / 3 / 2.5 / 2 / 3 / 2.5 (unchanged on craft); the rest as offline above until their runs.

## Batch 3 (offline; coordinator's verdict on 27804: model the way vanilla does)

Vanilla counted first: fox 19 elements, hare 18, wolf 69, bear 124 (bear: body > shoulders > neck > head, abdomen > tail and legs,
the extra boxes are fur tufts and shaping boxes overlapping the main ones). Sheets: reference/photos/graphics/mammals/r1/pin-b3/
(_closeup-idle.png: side, three-quarter, front of six forms in the idle; _closeup-anims.png: walk, swim, rest, die).

1. make_pinniped.py rig() rebuilt (commit 5a78c5a): 32-36 elements (27-31 with faces, 5 pivots), 14 animated, no caterpillar.
   Per torso section one main box plus overlapping children: a flank bulge (0.45 wider, lower), a narrower back cap, a breast
   box rounding the chest front; a rump box sunk into the middle and bridging down to a narrow hip, a tail base; one long back
   box tilted toward the tail over middle, rump and hip, so the back slopes instead of stepping (the old slope_back tilt, which
   terraced, is gone). No two overlapping boxes share a face plane (offsets of 0.1 or more).
   Heads: skull + brow + cheeks (the widest) + snout + nose pad + jaw + eyes; sea lions add ear stubs; the bulls a mane collar
   over the neck base (Steller golden, California dark) and the California crest; the elephant bull keeps the drooping
   three-box proboscis and the chest shield, long and low.
2. Postures: phocid fore flippers lie flat on the flanks angled back, hind flippers trail together. Sea lions in the idle: chest
   up, the neck upright (net about 45 degrees), the head level on top, hind flippers turned forward under the body.
3. Paint: flippers darker (85 % flipper colour, x0.9), the sheen band as fewer, brighter texels (+24 % on positive grain only),
   harbor seal spots denser and larger over the whole body (150 / 135 / 80), pale scar streaks on sea lion bull necks and manes.
   Back vs belly: harbor 50 %, California 34-50 %, elephant 25 % darker; the Steller keeps its real colouring (tan back, darker
   belly and flippers), not inverted to a dark back.
4. fauna-pinnipeds: each species spawned on its own spot (11 blocks apart along the beach), the camera 7 blocks east, no kills
   between (corpses would lie in the next shots); queued once as 20261213-021610-46329.

stylecheck entity: 0 numbers outside vanilla's bands on every skin; validate.py OK.

## In game, equids (fauna-equids, run 43895)

Shots: reference/photos/graphics/mammals/r1-game-equids/20261213-020153-43895-fauna-equids/ (sheet.jpg; 119 steps passed,
`/entity remove e[range=40]` works: "Executed commands on 4/4 entities").

- Framing failed: the free animals wandered 20-40 blocks off before their shots, so most frames show a speck or empty sand and
  several foal shots show no foal. Fixed for every fauna run: portrait pens (tools/assets/fauna/fauna_pens.py): a low oak-fence
  ring per animal built with /setblock, the camera 5-8 blocks south of it looking north with the sun behind. fauna-pinnipeds
  (requeued as 20261213-033526-60500, replacing 46329) and fauna-equids (ready, to queue after the pinniped run) use them.
- Usable close-ups: equids-02-horse-dun (the grey mare near the camera, the black and palomino behind) and
  equids-05-foal-chestnut (lying down).
  - Grey mare: reads as a horse at a glance (long head, upright neck, tall legs), but the body reads as panels: the shoulder,
    barrel and rump boxes show their edges as light seams; the legs are thin and dark. Next: blend the box edges in paint
    (darken the box ends where they meet), thicken the forearm and gaskin.
  - Foal chestnut, lying: the folded long legs, big head and tall ears read as a foal; the dark hooves read. The coat is too
    orange next to vanilla's earth tones and nearly flat at this distance (the back and belly hardly differ); the mane is a flat
    plate. Done offline: chestnut stops desaturated (152,80,38 -> 138,84,50 at mid; the mane 96,54,32); stylecheck 0 outside
    bands. Scores (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx): 3.5 / 3 / 2.5 / 3 / 2.5 / 3 / 3.5 / 3.

## In game, pinniped remodel (fauna-pinnipeds, run 60500; 46329 also ran, the free-roaming version)

Shots: reference/photos/graphics/mammals/r1-game-pinnipeds-2/20261213-033526-60500-fauna-pinnipeds/ (505 steps passed).

- The pens failed as a method: vanilla's oak fence is solid pickets and hid every animal from eye height, and the row ran west into
  the channel and the sea (pens 7-13 underwater). Fixed: clear quartz glass walls two blocks high, the pens in a column running
  south along the beach from 44.3699 (clear of the channel and the flee spot), the camera east looking west at the sea.
- Visible: pen-stellersealion-male (the bull sitting up in the idle: upright neck, level head and snout, reads as a sea lion; the
  flank and cap boxes read as flat plates) and flee-sealion (the California bull walking reads like a bison, a high hump over the
  shoulders with the head low in front; the cow, long and low with the head up, reads right).
- Done offline (commit 3520724): flank and cap offsets 0.45 -> 0.3 so they round the body rather than plate it; the sea lion
  bulls deeper by the square root of their scale, not the full factor. Requeued as 20261213-053335-12292
  (r1-game-pinnipeds-3).

## In game, glass pens (fauna-pinnipeds, run 13874: timed out at 25 min, all pen shots captured in r1-game-pinnipeds-3/bot/)

- 576 glass /setblock steps (about 1.3 s each) and two 60 s chunk waits within 128 used the time. The quartz glass is frosted:
  seen through two layers the harbor seals are grey ghosts. The camera at 3.5 m up was right (Steller pen).
- Coordinator verdict, Steller bull about 2.5: still stair-stepped plates, a heap of planks with a horse-like head.
- Batch 4 (commit 45e5a8f): rebuilt from few large blocks: a deep chest, a belly block and a hip block, each overlapping and tilted
  tail-down (4-11 degrees about the front-bottom edge) so the body tapers, a tail base, the neck, a small rounded head (skull,
  cheeks, short muzzle, nose pad, jaw, eyes, small ears on sea lions), fore flippers angled down, hind flippers fanned behind
  (rest yaw 14-16 degrees out). 20-24 faced boxes (25-29 with the pivots). The flank, cap, breast, rump and back-slope slabs are
  gone. Sea lion bulls sit higher in the idle. Sheets beside the vanilla bear and wolf: reference/photos/graphics/mammals/r1/pin-b4/.
- Pens: a one-block oak-fence ring (collision 1.5; pinnipeds and equids step 1.125, so one block of glass would not hold them),
  placed from a hover 3.5 m up, so the ring stays below the camera's sightline (6.5-10 blocks off, 3.5 m up). 288 setblocks,
  vd and chunk waits at 64. Queued as 20261213-073455-27426 (r1-game-pinnipeds-4).

Pen shots of 60500, every one graded: harbor male, female and pup hidden behind the pickets or empty (the female in the pool);
California female outside her pen at the water's edge (sitting up, reads as a sea lion); California male half behind the
fence; California pup out of frame; Steller male sitting up (graded above), female and pup fence only; elephant female and pup
swimming underwater (long grey seal shapes, a fair silhouette); elephant male a close-up of a fur block (camera inside it);
wolf yardstick underwater.

## In game, few-block rebuild (fauna-pinnipeds, run 27426, 16 min, 505 steps passed; r1-game-pinnipeds-4)

Coordinator grades: Steller bull about 4 (reads as a sea lion: chest propped on the fore flippers, a tapering body, fanned hind
flippers; the head a boxy dog/bear head, the cream too light and flat); harbor seal 4 (a spotted grey sausage; rounder, a domed
head, no neck); elephant bull about 3.5 (the proboscis reads, the body boxy; floating in the air in its pen shot).
Mine, every pen shot: four animals landed outside their pens (harbor male, California male and female, Steller female: /entity
spawn scatters around the player); the fence pens otherwise hold and show the animals over the rail from the raised camera; the
pups read small at 6.5 blocks; the wolf yardstick pair was shot from straight above (camera over them).
The floating bull: /entity spawn put it at the hovering player's position, 3 m up and inside the player's hitbox (the player was
pushed from y 115.00 to 114.47 in the bot log), so floatupwhenstuck kept it up. Fixed with /entity spawnat <type> 1 ~ ~-3 ~ 0
(on the ground at the pen centre, radius 0).

Batch 5 (commit ddb434e), checked beside the vanilla bear and wolf (reference/photos/graphics/mammals/r1/pin-b5/):
- Sea lions: a small sleek head (a short skull, a pointed two-step muzzle tipped up in the idle, tiny ear flaps); the bulls' mane
  carried up the neck into the head.
- Steller skins tawny golden-brown (male back #9c7848, belly #5c4630, flippers #3a2b1c, a lighter mane #b48e58); the female to
  match.
- Phocids plump and neckless: the middle the widest, the collar nearly as big as the chest, a domed earless crown.
- Elephant bull: a heavy slug (deeper and wider than the cow, a thicker neck shield) propping its forequarters up in the idle.
Queued as 20261213-092328-37590 (r1-game-pinnipeds-5). Equids' pen re-shoot to follow as its own run (the pinniped run alone is
about 16 min).

## In game, batch 5 (fauna-pinnipeds, run 37590, 16 min; r1-game-pinnipeds-5)

- The build did carry batch 5 (the deployed stellersealion-male.png is byte-identical to the tree). In the noon sun the Steller's
  top faces render cream (sampled 198,164,116) while its flanks stay tawny (112,82,43): the camera looks down, so the tops
  dominate. Batch 6: top faces painted at x0.9 (was x1.06, vanilla's baked light), the Steller back darker (#8a6a40).
- Every pen shot: harbor bull, cow and pup inside their pens (grey sausages, the spots visible); California bull inside, sitting
  up; California cow and pup at the rail; Steller bull half over the rail and the cow on a fence corner; elephant bull pressed
  into its r 4 ring with its head up the fence (the body tilted); elephant cow inside, long and grey; elephant pup at the rail;
  the wolf yardstick on the fence. Large animals in r 2-4 rings touch the rails and get lifted over (stepHeight 1.125,
  floatupwhenstuck).
- Batch 6 (commits c64b4de, 1762bcc): sea lion heads without the cheek box and a smaller crest; phocids lie level in the idle
  (the bull rears only in the bark); pens per species a bull pen and a cow-with-pup pen at r 4 (the elephant bull's r 6), the
  pair spawned 3 blocks apart, the wolf in the harbor bull's pen; 272 setblocks. Queued as 20261213-110106-47160
  (r1-game-pinnipeds-6).

## In game, batch 6 (fauna-pinnipeds, run 47160, 15 min; r1-game-pinnipeds-6)

Exit 1 came only from the equid shapes in the shared working tree (textureWidth written as 96.0; the equids agent fixed it in
95ffbff0); no pinniped errors. Coordinator's verdict, from native crops: the big pens work but the animals fill under 15% of the frame
(the harbor seal is about 180 px long; the Steller bull sits behind the near rail). Every species about 3, no better than batch 5.
- California bull: the head sunk into a huge cube chest (a toad, a box). Wanted: the head raised on a visible neck, a sagittal crest,
  a narrow pointed muzzle, ear nubs, long angled fore paddles, the chest narrower, a taper to the hind flippers.
- Steller bull: a boxy head with a cube snout reads as a bear. Wanted: a small head on a massive maned neck and shoulders, a short
  broad blunt muzzle; keep the tan.
- Harbor seal: a grey sausage of hard-seamed boxes, a tone jump between the body boxes, square dot spots. Wanted: paint that runs
  across the seams, irregular 1-2 px rings and blotches, a round head with a short dog-like muzzle and no neck, short fore
  flippers tight to the body, a fat spindle to hind flippers held together.

## Batch 7 (offline; f969081b)

- Cause of the tone jump: side faces were countershaded by the absolute height (y / 8.2), so the 6-unit hip box never reached the
  dorsal colour that the chest beside it had. The torso is now shaded by the height within the body's smoothed top and belly
  profile along x, so the bands run across the seams.
- Spots: noise-warped outlines; about half are 3 px rings round a ground-colour centre, the rest 1-2 px blotches; a faint pale
  halo on the back.
- Harbor seal (`seal`): the chest as deep as the middle and tipped 7 deg toward a narrower collar (a spindle, fattest mid-body); a
  round head (skull, dome, full cheeks) and a short muzzle below a stop; fore flippers set into the flank low down and swept back;
  hind flippers held together (ry -4, was -14).
- California bull (`sealionmale`): the mane dropped; the neck narrower than the chest and longer (4.4 per segment); a tall crest
  (1.2 high) on the forehead; a two-step pointed muzzle; ear nubs standing out; the chest 9.0 deep by 8.0 wide (was 10.2 by 9.1);
  the fore paddle 6.4 long and 3.2 broad on a short stout arm.
- Steller bull: its own shape, `sealionstellermale` (the entity's shapeByType changes for that form only): the chest 10 deep, a
  neck 8 wide under a deep mane, a head 3.6 long with a short broad muzzle (3.2 wide, 2 deep) and the nose pad across it.
- Framing: a ShotBot `orbit` verb places the camera at a distance and an angle round the animal's facing (taken as (sin yaw,
  cos yaw), as the bird code does). Each pen now adds a broadside and a three-quarter front of every adult and one shot of each pup,
  at fov 38 from 5 blocks (the elephant bull 7.5), the camera's feet 1.8 above the animal's so the sightline clears the rail.
  The surf and haul-out sections are left out to keep the run under 15 min.
- Offline: sheets in r1/pin-b7 beside the bear, the wolf and the reference photos; stylecheck 0 outside the bands on every changed
  skin; validate OK. Queued as 20261213-123431-59236-fauna-pinnipeds (out r1-game-pinnipeds-7).

## In game, batch 7 (fauna-pinnipeds, run 59236; r1-game-pinnipeds-7)

- The orbit framing failed. The bot log shows each orbit aimed from the old spot (9-14 blocks off) and logging "arrive: met" only
  afterwards: ShotBot's WaitFor does not block, so the aim ran before the teleport landed. Every animal also logged "facing -0
  deg": BodyYaw reads 0 on the client for creatures.
- Coordinator: the California bull now reads as a sea lion (head raised on a neck, flippers planted, tapering body), about 4 from
  this distance. The Steller bull is 2.5, worse: a pig or bear head (a big cube, a black nose plate) and the mane slabs a stack of
  boards. Harbor seal: the coat runs across the seams and the spots read better; the head is not visible enough to grade.
- Own read: in the misframed close shots the harbor seals read as spotted grey spindles; the spots are irregular, no square dots.

## Batch 8 (a769b737, 2cb14ba5)

- ShotBot orbit: sends the /tp, then aims in the WaitFor's on-arrival callback, re-reading the animal's position then; facing from
  Pos.Yaw; the log line gives the distance at the aim.
- Steller bull rebuilt from the California bull's plan: chest 10 deep and 9.2 wide, a 7.4-wide neck tapering (0.7) into a small
  head, a short broad muzzle (2.6 wide, narrower than the 3.8 head), a 2x1 px nose at the tip, no mane boxes or crest (the mane
  is in the paint). Stylecheck 0 outside the bands.
- Canids and rodents pens carry orbit close shots too.
- Queued as 20261213-135649-64388-fauna-pinnipeds (out r1-game-pinnipeds-8); canids-cats follows once it lands.

## In game, batch 8 (fauna-pinnipeds, run 2675; r1-game-pinnipeds-8)

- Coordinator: the Steller bull is now a sea lion (a big tan mass, a small head held up), about 4, but it reared on the rail in the
  side shot. Harbor seal 3.5: from the 3/4 shots a flat-topped rectangular slab with spots. Framing about 45 deg down: profiles
  read as top views.
- Own read: California bull side about 4 (a sea lion at a glance, flippers planted); harbor cow side 3.5 (a slab, small head);
  Steller bull clipped in both close shots; the elephant bull's "side" came out nose-on.
- Orbit calibration (an elk and a wolf corpse from 0/90/180/270): 0 a front view, 90 broadside, 180 rear, 270 the other
  broadside, skewed about 40 deg (the death roll); so the (sin, cos) of Pos.Yaw holds. BodyYaw reads 0 on the client and the
  renderer had no `bodyYaw` field on its concrete type. On live animals Pos.Yaw moved 120-160 deg between two orbits 5 s apart
  (all four species), so live misses come from turning and the drawn body lagging.

## Batch 9 (727bdfe4, 56361576)

- Harbor seal: the back arched. The collar is 6.7, the chest rises to the high point (8.4) at x 15, about 40% back, tipped 8 deg
  front-down, and the middle and hips fall at 7 and 12 deg. No top plane runs the whole length.
- Steller bull: idle chest lift -25 (was -31), in an r 5 pen.
- Close shots: the camera's feet at the animal's (eye about 1.6 up, as low as the player goes), inside the pen, 2.5-6.5 blocks
  off by size: about 15-20 deg down, no rail in between. The same in the canids and rodents scenarios.
- ShotBot orbit waits 0.8 s after the arrival and places the camera again if the yaw moved over 15 deg (3 tries). It logs the
  renderer's yaw-like members once a run, and the `render` source searches the base classes.
- Queued: fauna-canids-cats 20261213-154539-9148 (out r1-game-canids-1), with a harbor seal and Steller bull check pen appended.

## Cougar, coyote and rodents (offline, while the pinniped run waited)

- Coyote (43b1981): legs a muted tawny-buff (were fox-orange); the tall ears leaned back against the 30 deg nose-down head (they
  poked forward like a horn in the side view).
- Cougar (ccd2753): the tail hangs from the rump and hooks up at the tip (it was carried out level).
- Marmot and pika adults (fc92ce6): off the hare's stance. The rump is levelled (-15 / -20 deg, was -29), the hare's long hind
  feet are cut to 0.55 / 0.45 and the front feet to 0.7, and the marmot belly is broader. Re-grounded to the hare's lowest point.
- Pen scenarios (3788014, e748ee3): fauna-canids-cats (176 setblocks, camera west of the pens for the 18:40 sun) and
  fauna-smallrodents (136 setblocks, close shots at fov 10-15). Each is queued after the pinniped run, one at a time.

## In game, canids-cats pens (run 9148, 11 min, 431 passed; r1-game-canids-1), coordinator verdict

Cougar adult 2.5 (disjointed lower legs and paws, forelegs at impossible angles, over a metre at the shoulder, draped over the
one-high rail), kitten 4; coyote male and female 3.75 (coat too uniformly dark grey-brown; offset torso/shoulder seams), pup about 4;
Steller bull 3.75 (a long narrow horse/camel muzzle on a neck tapering toward the head); harbor seal check: no image. The
low orbit camera works (well-framed profiles of the coyote female, wolf and Steller).

Harbor seal diagnosis: it spawned (chat "1x... spawned") and orbit found it at 3.6 blocks, but at that pen /rw tp hovered the
player at 114.00 over ground about 1 m higher than the canid pens (ground 3.1 m against 1.8-2.4 m), only about 2 blocks up, so
`spawnat ~-3` put the seal inside the sand (one flipper showed as a dark sliver; the rails also sat a block deep). The shape is
fine on the ground line offline in every animation.

Also found: regenerating the cougar shapes alone (ccd2753, the tail hang) overwrote the densified adult uv (72x108) with the
wolf's 72x72 while the skin stayed 144x216, so in game the cougar's legs, paws and head carried the wrong texels: part of the
"disjointed" look.

## Batch 10 (747a76bc, 30a3c63e)

- Cougar: leg lengthening taken back to near the wolf's (ArmMid +0.6, LegLow +0.8, the rest 0; it was +1.4 to +2.2, which broke
  the joints in the walk); size 0.8 male / 0.72 female (shoulder about 0.84 / 0.76 blocks against the wolf's 1.05; hitbox 1.0 x 0.8,
  eye 0.72); shapes and skins regenerated together (densified nets back, 72x104); its two pens two fences high (pens() option
  "tall"). Kitten: faint dark rings every third texel row along the tail.
- Coyote: coat lighter and warmer (tawny-buff body gradient), a darker grizzled saddle on the top faces of the rear, midsection,
  chest, neck and tail root, rusty muzzle sides; cream belly and pale throat kept. The torso/shoulder seam offset is not addressed
  (it is the wolf's box layout). Close shots from 4 blocks (the male's were cut off at 3.5).
- Steller bull: neck stays massive to the head (nk 4.2, taper 0.96: wider than the head), head small (half-width 2.1), muzzle
  short, broad and blunt (1.7 long, half-width 1.75), ears tiny.
- Pinniped shapes carry the "Center" attachment point on the root (the FloatUpWhenStuck warning).
- All pen animals spawn at `~-2` (pens() spawn_dy; default -3 keeps other scenarios byte-identical): they drop 1.5 blocks over
  normal ground and land on the surface where the hover is only 2 up.
- Queued: fauna-canids-cats with the harbor/Steller check (r1-game-canids-2).

## In game, batch 10 (fauna-canids-cats + pinniped check, run 14304, 12 min, 495 passed; r1-game-canids-2)

- Harbor seal: fixed, visible on the sand at `~-2` (close-check-harborseal-male-side/-34front). Self 3.5: a spotted grey slab, the
  head end and the hind flippers still boxy; the side shot came from the rail (the seal lay beside it), the 34front caught the rear
  (it turned).
- Steller bull: self 4. The neck is massive and wider than the head, the head is small with a short, broad, blunt muzzle and tiny
  ears (no horse/camel muzzle now); the muzzle is still a stepped box and the head-to-neck step is abrupt. The 34front reads as a
  sea lion bull.
- Coyote: self 4 from the female 34front: lighter grey-buff, rusty legs, a darker grizzled saddle, a pale face; still more grey
  than tawny. The coyotes were outside their pens this run (the beach at the canid pens is cut into terraces and pits by earlier
  runs; the new rings sat on a rim), so the male's shots are distant or cut off and the female's side shot missed her.
- Cougar adults and kitten: cannot be graded. In the r 4 rings they kept to the rail, so the orbit camera landed outside the
  two-high fence and every close shot is fence; the pen shots show only a head over the rail. The offline render (cougar beside
  the wolf, same scale) shows the shorter legs joined up and the body lower than the wolf.

Next for canids: fresh ground for the pens (a new latitude), cougar rings r 6 (two high), and an orbit option that keeps the
camera inside a given radius of the pen centre, so an animal at the rail is shot from inside.

## Batch 11 (00655b5b) and in game (run 18650, 14 min; r1-game-canids-3), coordinator verdict

Batch 11: ShotBot pen verb builds a walled pen in one step (granite course, oak fence on it, old rings set to air) and remembers it;
orbit inside a pen teleports the animal to the centre and keeps the camera inside the walls; coyote coat warm tawny-buff with a
grey-black saddle, rufous ears, black tail tip; Steller chest, muzzle and flippers darker.

Verdict: the walled pens work (cougars gradable at last) but recentring failed (`type=*path` matched only game-domain animals:
the wolf and fox moved, ours did not; orbit also locked onto old runs' corpses). Cougar 3.25 (shoulder and haunch slabs as
flaps, legs a stack of loose boxes, a short dark stub tail, an X glitch on the muzzle, head too big); coyote 4 (saddle a hard
dark slab); Steller 3.5 (went chocolate; torso steps); harbor seal ungradable (framing).

## Batch 12 (37b10d9f)

- ShotBot orbit in a pen: `rmbh taskai` (AI removed: the animal stays and keeps its heading), `/tp` by full code to the centre,
  `stopanim walk/run`, then the camera round its facing; dead entities skipped. Canid pens r 6 (neighbours share a wall),
  cameras 4-4.5 blocks off.
- Cougar: limbs, paws, shoulder and haunch slabs back near the wolf's widths (slabs thinned about their middle); head 15%
  smaller, cheek tufts and throat ruff nearly gone; tail 1.95x long and thicker, a low J with the dark tip on the last segment;
  face rebuilt (pale muzzle and chin, dark whisker-pad marks, leather on the nose front only, tawny ears with dark backs).
- Coyote: saddle grey-brown, dithered 3 texels into the flanks.
- Steller: body #b8935a again, belly, muzzle and flippers a step darker; middle and hip blocks each about a voxel smaller.
- Queued: run 22434 (r1-game-canids-4).

## In game, batch 12 (run 22434, 16 min; r1-game-canids-4), coordinator verdict, and batch 13 (04577b0b)

Freeze plus recentre works (rmbh taskai, /tp by full code): every close subject framed. Cougar 3.75 (pale plate on the chest
side, a step at the hock, the tail lying along the ground), coyote 4.25 (the tail only a black block under the belly; boxy
muzzle), harbor seal 4.25 (three box tiers; fore flipper a dark square flat on the side), Steller 3 (a "tent": it was teleported
at its own height into a centre a block higher and sat half in the floor).

Batch 13: recentre from 1.1 blocks up and a 1.2 s wait; cougar cream throat on the front and underside only, shoulder and
haunch slabs at half thickness, wolf leg lengths, a tapered tail in an arc clear of the ground turning up at the dark tip; coyote
tail angled about 40 degrees down and back, muzzle and jaw narrower; harbor seal hip and tail base larger (each tier about a voxel
below the last), fore flippers from the lower chest swept back, the body colour a step darker. Queued: run 26121
(r1-game-canids-5).

## In game, batch 13 (run 26121, 16 min; r1-game-canids-5), coordinator verdict, and batch 14 (d6c81a2a)

Framing regressed: the coyote male side shot against the wall from above (the recentre selector also matched a corpse), the
cougar female 3/4 only tail and a hind leg, the Steller 3/4 a close-up of its rear (pulled in by the r 6 pen), the canids frozen
mid-sniff. Cougar 3.5 (tail thick and plank-like with a big flat dark tip box; a thin plate out at the front legs; paws flat
plates), coyote holds at 4.25 (tail not visible; head down), Steller 3.75 (pose right; neck and head one ramp slab, body three
boxes with steps, four loose hind flipper slabs), harbor seal 4.25 (dark seams between the segments; spots all one stamp).

Found on the way: the offline renderers (entityrender.py and make_pinniped_preview.py) had their depth test inverted, so the
farthest face won and hidden faces showed through (the seal's seam bands, the coyote tail, faces inside other boxes). Fixed;
offline renders before d6c81a2a can show geometry that the game hides.

Batch 14: ShotBot recentres only live animals (alive=true), stops every animation but idle before the freeze, aims 0.3 block ahead
of the body centre; the Steller in an r 7 pen. Cougar tail rebuilt as a chain (the wolf's brush segments each start partway
along the one before; scaled and bent they splayed into a fork with the tip out at the side): five segments each starting at its
parent's end, square sections 2.0 to 1.5 voxels, small increasing bends into a J about 1.6 voxels above the paws, a 3-voxel dark
tip; compact paws; the shoulder slab and upper arm inside the chest side. Steller: a short thick neck narrowing into a smaller
head with a tapered snout; torso heights and tilts chosen (by a search over the block corners) so each block's end sits within
0.2 voxel of the next one's top; one paddle per hind flipper, fanned back. Harbor seal: the same corner fit for its three blocks;
spots 1-3 texels, stretched, in loose clusters, broken rings; torso end faces painted as the back. Queued: run 30960
(r1-game-canids-6).

## In game, batch 14 (run 30960, 16 min; r1-game-canids-6), coordinator verdict, and batch 15

Cougar 4.25 (head up, a slim J tail with a dark tip; light seam lines where the body boxes meet, a long straight box, the head a
little small; the male's shots against the wall: the recentre moved another cougar, the world keeps the live animals of earlier
runs), coyote 4.25 (tail shows, head up; the shoulder plate juts, the head small and fox-like), Steller 4.25 (neck, head, torso
and flippers read; a plate on the neck where the narrower upper neck met the lower, the head a stack at brow and snout), harbor
seal 4.25 (spots right; box tiers with step lines, a layered muzzle).

Batch 15: chest, middle and rear one width on the cougar and coyote (the middle 0.03 inside where it overlaps: coplanar faces
z-fight); the cougar chest 0.4 deeper below, the back from the middle on 0.3 above the withers, the head 10 % larger with the
muzzle half a voxel out; the coyote's shoulder and haunch slabs thin and inside the body side, the skull 1 voxel wider (eyes,
ears, cheeks out with it), the muzzle 1 voxel longer. Steller: the upper neck the lower's section, the head one block plus a
snout block. Harbor seal: chest and middle one width, the hip a little narrower, the head one block with a short snout and the
jaw flush under it. New scenario fauna-mammals-open.yaml (fauna_pens.py mammals-open, open_plots with the camera 1.5 up): only
the four open species, side and three-quarter, plus the wolf, each with its plate for shotcheck.

## In game, batch 15 (runs 39785 and 53760; r1-game-mammals-open-1, -2), coordinator verdict, and batch 16

Run 39785: 8 of 9 shotcheck FAIL. A /rw tp height is measured from the real terrain, not the levelled floor, so the camera at
1.5 stood on the floor and the spawn at 1 - 1.5 put the animals inside it. Fix (011fea84): open_plots `cam_drop`, the pose's tp
at the 3.5 hover, then 2.5 down by a relative /tp, the animal spawned 0.3 over the camera's feet (test run 48131 passed). Run
50694 died at client start (another family's colour map); rerun as 53760: 8 of 9 pass. Cougar side failed (the cat at the
bottom edge, 1.9 %): the camera was right, but a step costs about 0.5 s and the cougar reached the camera's feet between the
spawn step and the AI removal step.

Verdict on 53760: coyote 4.25 (the ears too big and too rust, they read as horns), cougar 4.25 (the coat chocolate; the head
1 voxel narrow at the cheeks), Steller 4.25 (the snout still a box with a step at the brow), harbor seal 4.0 (spots read as
"+" stamps; two seals in the three-quarter shot, the side pose's corpse; the snout a separate block).

Batch 16: coyote ears 10 % smaller in height and 25 % in width than before (scale 0.9 x 1.0 for 1.2 x 1.35), painted tawny grey,
the rim darker, the inside paler, a faint rust at the base only. Cougar coat greyer and a step lighter (the pale muzzle and chest
kept), the head 1 voxel wider (eyes, ears and cheeks out with it). Steller and harbor seal: the head tapers to the snout in two
steps (an extra `muzzle1` box between skull and snout, each section a step down), the colour blended across the joint. Harbor
spots: irregular blotches (each spot a random off-centre lobe, a random stretch, no 4-way marks), a few broken rings. Rig: a
ShotBot `cmdseq <ms> /a || /b` verb (spawn and AI removal 0.15 s apart in one step); open_plots `freeze_seq` uses it, and the
equids' `purge` now runs with cam_drop (before the drop, while the camera is still at the 3.5 hover); the equids' output is
unchanged.

## Roster: every mammal of the asset pack (2026-12-13)

Grade = the lowest rubric line (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx) from the latest in-game shots of this push.
Shot paths are under reference/photos/ (untracked). "Never graded in game" = no usable in-game shot in this push (older
pre-push shots under wa-ca/ are listed for reference).

| Mammal (forms) | Lowest line, latest in game | Latest in-game shots |
|---|---|---|
| Horse, adult (bay, black, chestnut, dun, grey, palomino; stallion / mare) | Craft 2.5 (body boxes read as panels with light seams; thin dark legs); only the grey mare usable | graphics/mammals/r1-game-equids/20261213-020153-43895-fauna-equids/equids-02-horse-dun.png |
| Horse foal (6 coats) | Val 2.5 (chestnut, lying: flat coat, plate mane); the other five never graded in game (framing failed in 43895) | .../43895-fauna-equids/equids-05-foal-chestnut.png |
| Feral burro, adult (grey, brown) | never graded in game (43895 shots too far to judge) | (43895 equids-03-burro-*.png, specks) |
| Burro foal (grey, brown) | never graded in game | (43895 equids-05-foal-burro-*.png, empty) |
| Semi-tamed / tamed horse and burro | never graded in game | (43895 equids-06-tamed-*.png, far) |
| Cougar adult (male, female) | never graded in game in this push (head/neck reshaped, texture densified in batch 2); pre-push: head and neck blocky | wa-ca/fauna-canids-cats-6/ |
| Cougar kitten | never graded in game in this push | wa-ca/fauna-canids-cats-6/ |
| Coyote adult (male, female) | never graded in game in this push (no push changes yet) | wa-ca/fauna-canids-cats-6/ |
| Coyote pup | never graded in game in this push | wa-ca/fauna-canids-cats-6/ |
| Hoary marmot (male, female) and pup | never graded in game in this push (mantle and mask repainted in batch 2) | wa-ca/fauna-smallrodents-3/ |
| Yellow-bellied marmot (male, female) and pup | never graded in game in this push | wa-ca/fauna-smallrodents-3/ |
| American pika (male, female) and pup | never graded in game in this push | wa-ca/fauna-smallrodents-3/ |
| Steller sea lion bull | Pal 3 (tops cream in the noon sun; fixed in batch 6, run 47160 pending); coordinator overall about 4 | graphics/mammals/r1-game-pinnipeds-5/20261213-092328-37590-fauna-pinnipeds/pen-stellersealion-male.png |
| Steller sea lion cow, pup | Craft 3 (cow lifted onto the rail, pup at the rail: judged from partial views) | .../37590-fauna-pinnipeds/pen-stellersealion-female.png, pen-stellersealion-pup.png |
| California sea lion bull, cow, pup | Det 3 (head still boxy before batch 6; bull sitting up reads) | .../37590-fauna-pinnipeds/pen-californiasealion-*.png |
| Harbor seal bull, cow, pup | Craft 3.5 (coordinator 4 overall: a spotted grey sausage; rounder head and body done in batch 5) | .../37590-fauna-pinnipeds/pen-harborseal-*.png |
| Northern elephant seal bull | Craft 3 (coordinator about 3.5: proboscis reads, body boxy, pressed into its pen) | .../37590-fauna-pinnipeds/pen-elephantseal-male.png |
| Northern elephant seal cow, pup | Craft 3 (long grey seal, boxy; the pup at the rail) | .../37590-fauna-pinnipeds/pen-elephantseal-female.png, pen-elephantseal-pup.png |

Vanilla 1.22 has no horse; the yardsticks are the elk and elk calf (equids), wolf and fox (canids, cougar), hare (rodents),
bear and wolf (pinnipeds).

## Plan, worst-first (pen scenarios, each run under about 15 min, one request queued at a time)

1. fauna-pinnipeds run 47160 (batch 6): grade every pen shot, then pinniped polish only where a line sits below 3.5.
2. fauna-equids (adults): elk yardstick, the six horse coats and the two burros, one r 4 pen each (about 290 setblocks);
   offline first: blend the panel seams of the adult horse (darken the box ends where they meet), thicker forearm and gaskin.
3. fauna-canids-cats (pens): cougar male, female and kitten, coyote male, female and pup, wolf and fox yardsticks; the first in-game
   look at the batch 2 cougar head/neck and texture density.
4. fauna-equids-foals (new, pens): elk calf yardstick, six foals, two burro foals, tamed horse and burro.
5. fauna-smallrodents (pens, small rings): hoary and yellow-bellied marmots with pups, pika with pup, hare yardstick.
Each verdict feeds a fix batch for that family before its next run; icons, corpses and drops follow once every live form
grades 3.5 or better.

## Next (after the in-game check)

- Pinnipeds within the simple plan that passed in game (pinnipeds-6/7: 2-3 big flush boxes; never again thin slices or a heap of
  overlapping boxes): a heavier chest and neck on the sea lion bulls by pose and box size, the Steller bull's mane in paint, a
  better phocid head (rounder skull, the muzzle a whisker pad); judge the repaint and the upright pose in the shots first.
- Cougar: texture density back into vanilla's band (the stretched wolf uvs), judge the head in game.
- Foals: judge in game; then the equid adults (fauna-equids) after the pinniped run lands.

## In game, batch 16 (run 4885, 9 min; r1-game-mammals-open-3)

Run 62083 spawned nothing: the lane's mods snapshot (a fresh copy of bin/Debug/Mods) held a stale shotbot that looked newer than
the build, so `cmdseq` was unknown; fixed in f78524d6 (deploy on any difference). Smoke run 4873: 3 of 3 pass, the purge took the
side pose's corpse (`1 Entities removed`), one seal in the three-quarter frame. Run 4885 (the cougar male added): 9 of 11 pass;
the two fails (cougar male and Steller three-quarter) are plates that hold a forest frame, not this scene; their shots are
clean. Every three-quarter purge removed 1 entity, and no frame shows a second animal.

Verdict on 4885: Steller bull 4.5, accepted (the two-step taper, small head on the massive neck, buff). Coyote 4.25 (ears fixed;
the muzzle a pale grey bar with a dark gap under it, the tail only a black box at the rump, a pale slab on the upper foreleg),
cougar 4.25 (the colour overshot to mouse-grey taupe; measured 119 93 66 on the back, 109 91 69 on the flanks), harbor seal 4.25
(spots good; the face a box with a mailbox slot and a large eye slot). The two "framing" fails were plates that held another
lane's forest frame; their shots were clean.

Batch 17 (92b34670): coyote brush about 0.4 of the body, 30 to 40 degrees down, grizzled grey-buff with the last 15 % black (it
hung at about 58 degrees behind the hind leg in the body's tawny); the muzzle top the forehead's colour, pale only on the lip
line, jaw and throat, the jaw moved up 0.6 against the muzzle and opened less; the upper foreleg in the lower leg's colour.
Cougar: a warmer, lighter tawny ramp, the back darkening eased (0.86 0.83 0.82 for 0.70 0.66 0.62), the flanks 1.06 for 0.94.
Seal shape (harbor seal, elephant seal cow and pup): no nose-pad box; two nostrils in a V on the snout's top front, a thin mouth
line, pale whisker pads on the snout's sides and front corners, a 1 voxel round eye, the head steps' forward faces a mid-tone.
Offline previews: entityrender's --win is in blocks; a --win in pixels (1200x700) asked for 48000 px panels and grew past 30 GB
before it was stopped. entityrender now refuses windows over 40 blocks or 40 MP a view.

Run 10077 (r1-game-mammals-open-4): 7 of 10 pass. Verdict: cougar 4.5, accepted (warm tawny, pale muzzle and chest, black tail
tip); the Steller three-quarter framed, done. Coyote 4.25 (the muzzle fixed; the new tail stuck straight back at rump height as a
round bottle-brush), harbor seal 4.25 (the two nostril bars read as eyebrows or a pig snout; the eye still a slot). The three
fails were again another lane's frames (plates, and one shot, of a forest). Cause: every client on the machine saves screenshots
to the one GamePaths.Screenshots folder and the bot took the newest file there, so with two lanes a frame went to the wrong run.
ShotBot now holds the folder under a lock file (shotbot.lock, deleted on close) from the key press until the file is moved, and
takes only a file written after the key press.

Batch 18: coyote tail tapered (root 1.8, then 2.5, 3.0, 2.5, the black tip 1.5 thick), hanging from the rump 43 degrees below
level at the root to about 57 at the tip, behind the hind legs. Seal-shape face: the nostrils a V (two diagonal marks a texel
wide, two tall, meeting one row down at the top front of the snout); the eye 2 x 2 dark texels with one lighter catch-light.

Run 18029 (r1-game-mammals-open-5, 5 min): 4 of 4 pass, no swapped frames (every shot took the screenshot folder lock), the purge
took the side pose's body before each three-quarter pose. The coyote's tail hangs behind the hind legs, tapered, the black tip
small; the harbor seal's nostrils read as a V over the mouth line, the eye a dark patch with its catch-light.
