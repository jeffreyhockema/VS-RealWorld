# New rodents, round 1 (new-rodents agent, 2026-12-14)

Three new West Coast rodents for the Asset Pack (brief: FAUNA-2026-12-14.md). The Critters Pack's chipmunks and tree squirrels
are not duplicated: these are a ground squirrel and two beavers. The nearest vanilla yardsticks are the hare, whose rig
drives the ground squirrel, and the raccoon, whose rig drives both beavers. No other mod's shapes or textures were opened.

| Species | Entity codes | Real size used | Client size (adult / young) |
|---|---|---|---|
| California ground squirrel (*Otospermophilus beecheyi*) | realworldassets:groundsquirrel-{adult,baby}-{male,female} | 45 cm with the tail (head and body 26 cm, tail 19), 0.5 kg; pup about 2/3 | 0.45 / 0.30 |
| American beaver (*Castor canadensis*) | realworldassets:beaver-{adult,baby}-{male,female} | head and body 85 cm plus a 30 cm paddle, 20 kg; kit 3 kg | 0.9 / 0.6 |
| Mountain beaver (*Aplodontia rufa*) | realworldassets:mountainbeaver-{adult,baby}-{male,female} | 35 cm, a 2 cm stub of tail, 1 kg; kit 0.25 kg | 0.52 / 0.34 |

## Natural history (what the build follows)

- **California ground squirrel.** Mottled grey-brown back, flecked buff and dark (the flecks are the identity). It has a
  silvery-white mantle on the neck and shoulders, with a dark wedge between the two pale bands. A pale eye ring, a buff belly
  and a bushy grizzled tail edged pale. It lives in burrow colonies in grassland, oak savanna, pasture, road cuts and
  coastal bluffs, often in loose groups. It stands bolt upright to watch for danger and chirps an alarm. It ranges from sea
  level to about 2500 m in the Sierra. Native from Baja California through California and western Oregon to south-central
  Washington, where it is still spreading north. The Catalina Island subspecies (*O. b. nesioticus*) is the only one on the
  Channel Islands.
- **American beaver.** The largest North American rodent. A rich dark brown, glossy on the back and paler underneath. It
  has small ears and eyes, orange-enamelled incisors, and a hunched back with the hips the highest point on land. Its hind
  feet are big and webbed and its tail is a flat, scaly black paddle. It swims low, with only the head and the top of the
  back showing, and slaps its tail as an alarm. It sleeps by day in a lodge or bank den and works at dusk and night. It is
  found in streams, rivers, ponds and marshes from the coast to the subalpine. It was nearly trapped out, but 100 years
  without people it would be everywhere with fresh water.
- **Mountain beaver.** Not a beaver: it is the last living aplodontid, a primitive burrowing rodent. Stocky and tube-shaped,
  dark brown with a rufous cast and fine grizzle. It has a blunt head, tiny eyes, small rounded ears, a white spot below each
  ear, pink-grey feet and a tail stub barely visible. It lives in damp forest and thicket with a moist understory (sword
  fern, salmonberry, salal), down to the coast, in British Columbia, Washington, Oregon and northern California. Isolated
  populations live in the Sierra Nevada and at Point Reyes and Point Arena. It is solitary, mostly underground and active
  year round.

## Files

- Generators (re-run in this order):
  1. tools/assets/fauna/make_rodents.py: the default run writes everything; `--preview` makes scratch renders; `--sheet
     [--round N --sub X]` makes the offline sheets; `--scenario` writes the rig scenario.
  2. make_rodents_shape.py: shapes and animations.
  3. make_rodents_entity.py: entities, creature items and the lang part.
  4. make_rodents_lib.py: shape, animation and painting helpers. The 3D painter is copied from equid_paint.py; no shared
     helper was edited.
  5. Then tools/assets/merge_lang.py.
- Shapes: realworldassets/assets/realworldassets/shapes/entity/animal/rodent/{groundsquirrel,beaver,mountainbeaver}-{adult,baby}.json
  - Ground squirrel: 21 elements, from vanilla's hare (plus a tail end and two bevel ridges).
  - Beavers: 22 elements (beaver) and 20 (mountain beaver), from vanilla's raccoon (cheeks and item slot dropped, bevel ridges added).
  - Element names are kept, so vanilla's animations drive them.
- Textures: textures/entity/animal/rodent/*.png, 2 texels per voxel like the hare and raccoon. Sizes: 80x64 (squirrel), 80x80
  (beaver), 64x80 and 80x64 (mountain beaver).
- Entities: entities/animal/{groundsquirrel,beaver,mountainbeaver}-{adult,baby}.json
- Creature items: itemtypes/creature/creature-{groundsquirrel,beaver,mountainbeaver}.json
- Lang: lang/parts/rodents.json, merged into en.json. I did not commit en.json.
- Rig scenario: tools/clientrig/scenarios/fauna-rodents.yaml
  - 8 open plots on the Waldport beach strip, with the small-rodent pit camera (eye at 0.75).
  - The hare and the raccoon are yardsticks.
  - Each adult male and each young animal is shot side, 3/4 front and front.
  - Squirrel alert and beaver sit are started with `starttask`.
  - Dusk side shots of the three adults. 44 shots in all.

## Build

- **Ground squirrel** (hare rig):
  - The body is long and low and the head is level. The tail is bushy, in two boxes: a root and an added "tail end", carried
    low and curved.
  - The legs are short and every foot is planted on the ground.
  - Vanilla hare animations are damped for a squirrel: leg swing ×0.75, tail ×0.35, offsets ×0.7.
  - New **alert** animation: bolt upright on the haunches. The body rises about 74°, the head is level and the forepaws are
    tucked; the pose is grounded every frame. AI plays it as an idle with the hare's idle call.
- **American beaver** (raccoon rig, cheeks and item-in-mouth dropped):
  - The back is highest over the hips, with chest and rump flush and narrow bevel ridges on top, and the head is low and blunt.
  - Orange incisors are a "teeth" child of the mouth. The ears are tiny.
  - The hind legs are big, with long flat webbed feet. The tail is a horizontal paddle: a root box plus a wide flat
    "tail end".
  - New **swim** animation: the body is level and low, the forepaws tucked, the hind feet kicking alternately and the paddle
    sculling.
- **Mountain beaver** (raccoon rig): a stocky, short-legged, tube-shaped body. The head is blunt and nearly level, the tail
  a stub, and the "tail end" is dropped.
- **Young** (all three): the head is larger and the legs and tail shorter. The entity's size makes them about 2/3 of the
  adult.
- **Skins** are painted in 3D: each texel is coloured from its rest position, with countershading and an up-light, then
  given a per-texel jitter so they are not flat fills.
  - Ground squirrel:
    - mottled grey-brown back with buff and dark flecks
    - silvery mantle on the neck and shoulders, with a dark wedge between the bands on the nape
    - pale eye ring with a catch-light
    - buff belly
    - grizzled tail, rimmed pale, with scattered texels (an earlier banded tail read as a raccoon's)
  - Beaver:
    - dark glossy back, warmer flanks, paler grey-brown belly
    - small eye, dark nose
    - orange incisors with a dark centre gap
    - dark webbed hind feet
    - scaly black paddle with a diamond lattice
  - Mountain beaver:
    - dark brown with a rufous cast and fine grizzle
    - 1-texel-tall eye
    - white 2x1 spot below the ear
    - pink nose and feet
- **AI** (adapted from the hare, the raccoon and our pinnipeds' water tasks):
  - Ground squirrel:
    - flees predators and players quickly, stays close to its group and gets out of water
    - sleeps 20-06 h
    - idles: alert (id "alert"), sit (id "sit"), sniff, dig and longdig; seeks food with longdig
    - wanders within 40 blocks of its spawn
  - Beaver:
    - sleeps 10-15 h on land and is out at dusk and night
    - when it is in water, flees by swimming (the swim animation) with game:environment/mediumsplash as the tail slap
    - flees on land too; wanders in water (24 blocks) and on land (10 blocks), leashed to its spawn
    - eats with the raccoon's gather and eat animations
    - fights back when hurt (40%)
  - Mountain beaver: flees; a weak bite when hurt (25%); sits (id "sit") and forages.
- **Drops** (vanilla items only):
  - Ground squirrel: 0.8 raw red meat, 0.25 small raw hide.
  - Beaver: 5 raw red meat, 1 medium raw hide, 1.5 fat.
  - Mountain beaver: 1.2 raw red meat, 0.6 small raw hide.
  - Young: meat only.
  - Dead bodies decay to game:carcass-medium (adult beaver), carcass-small (beaver kit) or carcass-tiny (the rest).
  - Babies grow up; adults multiply.
- **Sounds:** vanilla reuse only.
  - Ground squirrel: the hare's idle and hurt calls at pitch 1.9, a squeaky chirp.
  - Beaver: the raccoon's calls at pitch 0.7.
  - Mountain beaver: the raccoon's calls at pitch 1.3.
  - Kits: the raccoon pup calls.
  - No new recordings were needed, so no credits file was changed.
- **Spawn conditions**, in the entity JSON, on the adult male only, with companions. These are placeholders until the
  coordinator's Own rows are in.

  | Species | Group | Where | Temp (°C) | Rain | Forest |
  |---|---|---|---|---|---|
  | Ground squirrel | 3 ±2 | | 2..24 | 0.08..0.75 | at most 0.45 |
  | Beaver | | inside fresh water only (game:water-still-7, realworld:riverwater-*), like vanilla's freshwater fish; floats up and walks out | -12..24 | from 0.12 | |
  | Mountain beaver | 1.5 | | 0..17 | from 0.45 | from 0.3 |

## Fauna defect checklist pass (batch 3, before rig run 2)

Every view (side, 3/4, front, top, rear, plus alert, swim, walk and sit) was checked against the 8 checklist items in
FAUNA-2026-12-14.md, beside vanilla's hare and raccoon fitted to the same frame. The before and after renders are in
reference/photos/graphics/rodents/r1/b3/close/: `before-*.png`, `*.png` (after) and `anims-*.png`.

| # | Item | Found | Fixed |
|---|---|---|---|
| 1 | Stacked segments | Steps in the back line between neck, chest and rump on all three. The beaver's hump cap stood a voxel proud, like a slab. | Chest, rump and neck tops flush along the back line; the rump's extra depth hangs below as the belly. Narrow bevel ridges (0.35-0.45 tall, inset about 0.5) replace the hump cap. |
| 2 | Box heads, square eyes | Cube heads with a small muzzle box hanging low. The squirrel's 2x2 black eye had a pale square ring. | Head to muzzle to nose taper, the muzzle in line, flush with the chin and 2/3 to 3/4 of the head's width. Eyes are small almonds: a black core with dark corner texels (squirrel 1x2, beavers 1x1). |
| 3 | Hard pale fields | The squirrel's mantle and flecks were camo-like blotches, the tail rim two pale stripes, the haunches pale bands from behind. The mountain beaver's ear spot was a hard white 2x1 bar. | Mantle as dithered silvery tips at 0.18-0.4 mix. Flecks at 0.36, darks at 0.32. Tail rim only the outer texel row, at 0.5. Haunches in the flank coat. Ear spot is one white texel with two stepped neighbours. |
| 4 | Flat fur | Not flat. The squirrel was over-busy instead (loc 196). | Now loc 179, still inside the band; the beavers keep vanilla-like mottle. |
| 5 | Pencil legs, post feet | Beaver and mountain beaver forelegs about 1.1-1.4 voxels, the paws read as separate colour blocks. | Forelegs 1.55-1.8 wide, the coat colour to the wrist, feet darker (beaver) or pale pink-grey (mountain beaver) with pale front claws. |
| 6 | Tail mass | The squirrel's tail floated off the rump. The beaver's tail base was thin, reading as a stick. | Squirrel brush rooted in the rump, 2.7 wide, 4.6 long brush. Beaver tail base broad and furred (3.2 wide), paddle 1.0 thick and 3.8 wide. |
| 7 | Painted straps | The squirrel's mantle lines read as pale straps from above. | Dithered, see 3. The dark nape wedge is softened to 0.45. |
| 8 | Juveniles as scaled adults | Pups and kits were the adult with a bigger head. `_plant` re-lengthened their shortened legs. | Own proportions: rump 0.8 as long (rounder body), muzzle 0.6, legs 0.72-0.75 (the body sits lower), head 1.15. |

## Sheets (offline)

Current sheets are in reference/photos/graphics/rodents/r1/b3/. Older states are kept: b1 (first look) and b2 (before the
checklist pass).

The folder holds `_contact.png`, plus one sheet per asset:
- groundsquirrel.png, groundsquirrel-alert.png, groundsquirrel-pup.png
- beaver.png, beaver-swim.png, beaver-kit.png
- mountainbeaver.png, mountainbeaver-kit.png

Each sheet has four panels:
1. ours at real size, at the same pixels per block as vanilla
2. the nearest vanilla animal: hare or hare baby, raccoon or raccoon baby
3. a reference photo
4. ours close up, side and 3/4

Close-ups of every view beside the yardstick, fitted to the frame, are in b3/close/.

Reference photos and sources.txt are in reference/photos/graphics/rodents/photos/ (untracked):

| Photo | Author | Licence |
|---|---|---|
| groundsquirrel.jpg | Dllu | CC BY-SA 4.0 |
| groundsquirrel-2.jpg (upright) | Brocken Inaglory | CC BY-SA 3.0 |
| beaver.jpg | Ryan Hodnett | CC BY-SA 4.0 |
| beaver-2.jpg (swimming) | Charles J. Sharp | CC BY-SA 4.0 |
| mountainbeaver.jpg | Huck | CC0 |

**stylecheck entity (b3):** all six skins are "ok", inside every vanilla band. vd (0 = vanilla):

| Skin | vd |
|---|---|
| beaver-adult | 17.5 |
| beaver-baby | 17.0 |
| mountainbeaver-baby | 14.5 |
| mountainbeaver-adult | 14.2 |
| groundsquirrel-adult | 14.0 |
| groundsquirrel-baby | 13.7 |

For comparison, the lagomorph agent's hares score vd 11-15.

**assetcheck.py:** all six textures are referenced and OK; colour maps are untouched.

**validate.py:** no problems in the rodent files. The 30 it reports are other agents' felinae lang keys.

## In game

**Run 1** (20261214-234147-21934, reference/photos/graphics/rodents/r1-game-1): shotcheck **0 of 22 pass**. Two bugs, both
fixed in commit 6d58b656:
- The adult entities kept vanilla's hare `shapeByType` (per gender). It wins over `shape`, so the game looked for
  european-male.json under our domain and the rodents were invisible ("Entity will be invisible!" in the server log).
- The camera was dropped to -4.3 in its pit instead of the template's -3.8, which put the spawn point (1.1 over the feet)
  inside the floor block. Even the hare yardstick was missing.

Run 2 was queued and then withdrawn before it started, to make the checklist pass first.

**Run 2** (20261215-021346-22711, built from batch 3): output reference/photos/graphics/rodents/r1-game-2. Grade crops, with
run 1 on the left: r1-game-2/grade/ (index.md). **Shotcheck: 19 of 22 pass.** Every subject now shows, including the first.

The 3 failures:
- groundsquirrel-front: the squirrel moved toward the camera in the 150 ms before its AI came off, leaving only its tail at
  the bottom edge (the flee-range rig note).
- mountainbeaver-kit-34front and mountainbeaver-kit-side: the kit sits low in the frame (box centres at 81-82%).

Across all shots the subjects sat about 0.17 lower than aimed: shot centres were 60-72% instead of 50%. The pit camera's
real eye is about 0.92 over the floor, not 0.75.

**In-game grades, run 2** (batch 3, my read of the full-resolution crops against the hare and raccoon yardsticks in the same
crops):

| Asset | Silhouette | Palette | Value | Pixel | Detail | Model | Animation | In context | Mean |
|---|---|---|---|---|---|---|---|---|---|
| groundsquirrel-pup | 3 | 3 | 2.5 | 3 | 2.5 | 3 | 3 | 3 | 2.9 |
| mountainbeaver-kit | 3 | 3 | 3 | 3 | 2.5 | 3 | 3 | 3 | 2.9 |
| groundsquirrel-adult | 3 | 3 | 2.5 | 3 | 3 | 3 | 3.5 | 3 | 3.0 |
| mountainbeaver-adult | 3 | 3.5 | 3 | 3 | 3 | 3 | 3 | 3 | 3.1 |
| beaver-kit | 3.5 | 3.5 | 3 | 3 | 2.5 | 3 | 3 | 3 | 3.1 |
| beaver-adult | 3.5 | 3.5 | 3 | 3 | 3 | 3 | 3.5 | 3.5 | 3.3 |

What the crops show:
- **Beaver:**
  - It reads as a beaver from 20 blocks: the paddle shows in the side view, and the hump and blunt head are clear. The sit
    pose works.
  - Against the raccoon in the same crop it is still blocky: the bevel strips on the back read as planks.
  - The orange incisor is a big tab hanging below the chin, and the nose a wide black band across the front of the muzzle.
- **Ground squirrel:**
  - The game's light makes the coat greyer and the flecks much harsher than offline, a camo look where the hare's mottle is
    soft.
  - The head has a big flat front face with a dark nose square.
  - The alert pose reads well, upright with the tail behind.
- **Mountain beaver:** an honest tube with a readable ear spot. The pink nose is a hard square on the muzzle box, and the
  three stacked torso boxes show.
- **Young:** the pup and kits are smaller and rounder but carry the same problems. The squirrel pup's eye is too big for its
  face.

**Batches 4 and 5** (in the tree, not yet seen in game):
- **Batch 4** (acd51b9b): checklist item 10. The torsos are now a wider lower box under a narrower cap (inset 1/6 per
  side), replacing the bevel strips. The beaver is a rounded loaf. Start tp hovers at 3.5.
- **Batch 5** (51c3cfcc), from the run 2 read:
  - Beaver incisors just show under the lip.
  - Small nose pads on all three, with no dark or pink squares.
  - The squirrel coat is warmer, and its flecks are softer (0.28 and 0.25 mix).
  - Scenario: eye 0.92, AI off 60 ms after spawn, warm-up spawn (5f7d2c2d).
- Offline renders: reference/photos/graphics/rodents/r1/b4/ and b5/.
- shapecheck (item 9) is clean on all six shapes.

**Run 3** (20261215-034615-30139, batches 4-5): output reference/photos/graphics/rodents/r1-game-3. Grade crops, with run 2
on the left: r1-game-3/grade/. **Shotcheck: 19 of 22 pass.**

The 3 failures:
- groundsquirrel-pup-side and beaver-kit-side: empty frames (the shy young moved).
- beaver-kit-34front: touches the bottom edge.

**In-game grades, run 3** (mine, against the yardsticks in the same crops; they agree with the coordinator's read):

| Asset | Grade | Run 2 | Gained | Notes |
|---|---|---|---|---|
| groundsquirrel-adult | 3.4 | 3.0 | +0.4 | The shawl and mottle read; the alert pose is a good silhouette. The eye is a bare dot on a square head, and the head is blocky at 3/4. |
| mountainbeaver-adult | 3.4 | 3.1 | +0.3 | Reads as a big blunt vole; the ear spot is right. Mild flank ledges. |
| beaver-adult | 3.25 | 3.3 | -0.05 | Colour, paddle, incisors and nose are right. A plate pile: the thigh and shoulder slabs and two caps at different angles read as boards at 3/4 and front, worst in the sit pose. |
| mountainbeaver-kit | 3.25 | 2.9 | +0.35 | |
| groundsquirrel-pup | no frame | 2.9 | | |
| beaver-kit | no frame | 3.1 | | |

The beaver gained under 0.25 across two graded runs on the re-proportioned raccoon rig. Per Methodology review 3, that is the
point to propose a dedicated shape: see "Batch 7 plan".

The beaver side shot also caught a pile of corpses from earlier plots on the horizon. The plots `kill` animals and purge only
the centre.

**Batch 6** (7a23163d, in the tree, not yet seen in game):
- Ground squirrel: the silvery shawl, a darker mantle line, sparse buff flecks, and a rounded tapering tail.
- Beaver: dark-brown webbed foot plates.
- Scenario: the pool plot for the swim.

Sounds: a search found no public-domain or CC0 California ground squirrel call or beaver tail slap. Commons, Freesound CC0, the
NPS Yellowstone library, USFWS, the Western Soundscape Archive and the Acoustic Atlas were checked; every candidate was NC/ND,
"all rights reserved" or unverifiable. Sounds stay vanilla.

### Batch 7 plan (sent to the coordinator before queuing)

1. **Beaver: a dedicated shape** instead of the raccoon rig, with its own animations: walk, run (bound), idle, sniff, sit,
   sleep, eat, gather, swim, hurt, death, attack.
   - Torso: one loaf box from shoulders to hips, with one cap inset 1/6 per side and its ledge top painted in the side colour.
     The hips are a second animated segment only where sit and swim need it, with its own flush cap of the same height and
     width.
   - Haunches and shoulders inside the body outline: only the forearms, hands and big webbed hind feet show below it.
   - The head tapers head, muzzle, nose. The tail root and paddle are kept.
   - About 14 boxes (the raccoon has 22).
2. **Ground squirrel** (hare rig, gained 0.4): consolidate and fix the face.
   - A one-texel pale ring all round the eye.
   - The head's top front corner cut one texel: a crown box the head's width, stopping short of the front, so the muzzle
     slopes.
   - The haunch and shoulder boxes pulled inside the torso outline.
   - Back cap and rump cap the same height and width, meeting flush, with their ledge tops painted in the side colour.
3. **Mountain beaver** (gained 0.3): the same consolidation, with haunches inside the outline and flush caps painted in the
   side colour.
4. **Young:** the same consolidation, through `_babyfy`.
5. **Scenario:**
   - The shy-animal freeze for every subject: spawn and remove the AI with the camera 25 up, then the same `/rw tp` and drop.
   - `/entity remove` instead of `kill`, and a whole-plot WorldEdit purge for corpses.
   - The pool plot kept.
   - Kits aimed from their measured frame positions.
   - `/weather set clearsky`.
6. **One run** after the batch. The beaver part depends on approval of the dedicated shape. Without it, the fallback is the
   same consolidation as 2-3 on the raccoon rig.

**Batch 7** (approved with the dedicated beaver; built, checked offline, queued as run 4 together with batch 6):
- Beaver: the dedicated 15-box shape (`beaver()` in make_rodents_shape.py). Chest and hips each carry a cap (W 5.0, inset W/6),
  meeting flush at the joint, which is also the hips' pivot (the top of the caps). Its own animations for every code the
  entity and AI call: walk 40, run 24, idle 60, sniff 60, sit 30, sleep 30, eat 40, gather 50, swim 32, hurt 20, death 30,
  attack 30 (shapecheck clean).
  - Sit: the first try (chest −52, hips +44) opened a 2-voxel gap at the belly, because the hips hinge at the top. Now the whole
    loaf tips back onto the rump (chest −40, hips +6), with the head levelled, hind feet flat and the paddle along the ground.
  - Swim: the haunch stays in the outline (−8 ± 10); the webbed feet kick (−28 ± 26).
  - Paint: a smaller, browner nose pad on the muzzle front, and dark hands at the foot of the forelegs.
  - Offline, the caps meet flush in idle, walk, run, sit, swim, eat, sleep and death.
- Ground squirrel:
  - Body and abdomen widened to 3.9 and 4.1.
  - Caps made the same width (2.7) and height (0.9), meeting flush.
  - Haunches and forelegs inside the outline.
  - The head top lowered half a voxel, with a crown box stopping one texel short of the front (the cut corner).
  - Eye moved up (0.56), with a pale ring all round it.
- Mountain beaver: the same consolidation (widths 3.9 and 4.1, caps 2.7 by 1.0 meeting flush, legs inside the outline).
- Young: `_babyfy` shortened the legs but put() kept the feet where they were, so the young's feet floated about 0.8 under
  their legs (the batch 6 pup and kits too). The feet now ride with the leg.
- Every torso up face (the ledge top) is painted in the side colour.
- Scenario:
  - Every non-idle pose uses the freeze: after the plate, the same `/rw tp`, then `/tp ~ ~25 ~`. The animal is spawned at
    `~0 ~-27.7 ~0` and its AI removed in one 60 ms cmdseq, then the same tp and drop back to the pit.
  - The alert and sit poses still spawn with the camera in its pit, because their idle task needs the AI.
  - `/entity remove` instead of `kill` (with the centre purge as before), and `/weather set clearsky`.
  - The beaver kit's three-quarter view was moved out to 3.2 at fov 22.
  - 46 shots.
- Offline sheets: reference/photos/graphics/rodents/r1/b7/.
- Checks:
  - shapecheck clean.
  - stylecheck: 0 numbers outside the bands; vd beaver 18.3/18.4, mountain beaver 14.4/14.5, ground squirrel 13.3/13.3.
  - assetcheck OK.
  - validate shows no rodent problems.
- Left for later: the mountain beaver's sleep is still the raccoon's curl (a pile of boxes). It is not in the scenario.

**Run 4** (20261215-052722-1183, batches 6-7):
- Coordinator's grades:
  - beaver about 3.6 (from 3.25)
  - ground squirrel about 3.5
  - mountain beaver about 3.4 (barely changed)
  - young about 3.3
- Better: the dedicated beaver reads as one body mass, with a good paddle, incisors that read and a low swimmer's stance. The
  squirrel's eye ring reads.
- Faults, common to all three:
  - Heads are cubes, not wedges.
  - The beaver's nose pad reads as a slit.
  - Flat slabs with lit edges show on the flanks.
- Mountain beaver: too dark, too long, with a visible neck.
- Ground squirrel: the flank mottle is noisier than the hare's.
- Swim: inconclusive. In the 2.5 s with its AI on, the beaver swam out of the 5 x 5 pool onto the sand, so the shot shows it
  dry. It neither sank nor wallowed while in view.

**Batch 8** (from the run 4 grades):
- Wedge heads (`_wedge` in make_rodents_shape.py, built from the head's final size, so after `_babyfy`):
  - On every head, a crown narrower by about a third of a voxel per side over the back two-thirds.
  - A cheek box 0.4 wider per side over the back lower half.
  - The muzzle about a voxel below the forehead and narrower by about half a voxel per side, so the face tapers to the nose
    from above and from the front.
  - Beaver and mountain beaver ears are small boxes straddling the crown's side edges.
  - Heads were narrowed (squirrel 2.6, beaver 3.2, mountain beaver 3.0).
- Beaver nose: the slit is dropped. The nose leather is a 2-texel dark pad on the top row of the muzzle front.
- Slabs:
  - The squirrel's neck was a 3.0-wide box standing 0.7 above the chest. It is now the back cap's width with its top flush,
    so it continues the cap.
  - The squirrel's and mountain beaver's rumps now have exactly the chest's width (they were 0.1 proud per side, a lit front
    edge).
  - Haunches sit 0.1 inside the outline.
  - Up faces of body, abdomen, legs and cheeks are painted at the side colour times LEDGE_K 0.74 (one wrapper in
    `shape_and_skin`).
- Mountain beaver:
  - Chest 3.3 and rump 3.4 long (from 4.2 and 4.2); the rump deeper than the chest; legs shorter, so it sits lower.
  - The neck is inside the chest. The head is sunk half a voxel into the shoulders, its top below the back line.
  - Tiny ears; the white spot under the ear kept.
  - Coat one value step lighter, about +16 on every channel.
  - Young's muzzle 0.85 (0.65 hid it in the bigger head).
- Ground squirrel: flank flecks and darks a quarter softer (the back unchanged); haunch flecks 0.5 to 0.38.
- Young: a shortened muzzle now carries its nose, jaw and teeth back with it. They floated ahead of it, the same fault as the
  feet in batch 7.
- Pool: 7 x 7. The beaver swims 0.7 s before its AI comes off.
- Offline sheets: reference/photos/graphics/rodents/r1/b8/ (heads.png: 3/4, front and side of the adults and young).
- Checks:
  - shapecheck clean; densitycheck rodent: 0 findings.
  - stylecheck: 0 numbers outside the bands; vd beaver 18.0/18.5, mountain beaver 13.8/15.2, ground squirrel 13.4/13.4.
  - assetcheck OK; validate shows no rodent lines.

**Batch 9: floatatsurface on the beaver** (adopted after run 20889 built; the otters proved it in run 52257, a sea otter
spawned 1.5 under the surface with its AI off rising within 3 s and holding):
- `realworldassets.floatatsurface` goes on the adult and the kit, right after controlledphysics (make_rodents_entity.py).
- Depth is adult 0.21 and kit 0.09. The otters' rule sets the floor: the point 0.66 up the hitbox must stay in the water
  block or the game stops calling the animal swimming.
  - Adult hitbox 0.48: 0.317 up, less the water's empty top eighth, gives a 0.192 minimum.
  - Kit hitbox 0.3: 0.073 minimum.
- SWIM_LIFT, 0.6 voxels of body offset in the swim poses, lifts the model. Measured on the posed boxes:
  - adult: eye about 0.05 over the water, top of the back 0.19;
  - kit: 0.05 and 0.14.
- A new `swimidle` animation (a slow, gentle paddle in the same low pose) is triggered by the Idle + Swim controls (the
  otters' pattern), so a still beaver afloat does not stand in its land idle.
- Scenario, the float test in the 7 x 7 pool (plot 9, renamed rodents-09-beaver-float):
  - Adult, then kit. Each is spawned on the pool's floor with its AI off in the same cmdseq, so it cannot swim away.
  - Shots at +3 s and +7 s. Pass: at the surface in both, eyes and back clear, the same height.
  - 50 shots.
- Checks: shapecheck clean; densitycheck rodent 0 findings.

**Run 5** (20261215-065628-20889, batch 8):
- Coordinator's grades:
  - beaver 3.6 (flat)
  - kit 3.5
  - ground squirrel 3.5 (flat)
  - mountain beaver 3.5 (from 3.4)
- shotcheck 20/23:
  - the squirrel's 3/4 view and the pup's side view were empty frames (the render dropout after the camera drop);
  - the swim shot held the beaver at 1% of the frame, off-centre.
- The wedge reads from the front on the squirrel and the mountain beaver.
- Faults:
  - The beaver's crown reads as a helmet.
  - Its back cap reads as a raised plank.
  - The squirrel's ears are upright pegs.
  - The mountain beaver's head is as tall as its body.

**Batch 9, continued** (with the float above, one run):
- Crowns:
  - One texel high, starting behind the eyes (crown_x0 0.48 beaver, 0.52 squirrel, 0.45 mountain beaver).
  - The head's and the crown's up faces are both painted at LEDGE_K, so the top reads as one tapering surface. Checked with
    a flat-colour render (reference/photos/graphics/rodents/r1/b9/flat.png).
- Beaver caps:
  - Half a voxel proud (was one).
  - The chest and hips are half a voxel taller instead, so the top line and the hips' pivot are unchanged.
  - Ledges at LEDGE_K as before. The caps meet flush in sit, swimidle and walk.
- Ground squirrel ears: low, rounded and wider than tall (0.83 long, 0.5 high, 0.3 thick), on the crown's edges, 0.3 over
  the crown.
- Mountain beaver:
  - The head is about 0.75 of the body's height with its crown (2.4 + 0.4 against 3.8), shorter (2.6) and narrower (2.6).
  - Its top is at the chest's top, under the back cap, so it is sunk into the shoulders.
  - The snout is blunt: a 0.9 muzzle (was 1.3).
  - Tiny round ear flaps; the pale ear-spot is kept.
- Rig:
  - A 3 s wait after every camera drop before a shot (the brief's provisional rule).
  - The float shots are framed at fov 20 (adult) and 13 (kit), looking at the water's surface, centred on the spawn.
- Checks:
  - shapecheck clean; densitycheck rodent 0 findings; scenariocheck 25 spawns, 0 unknown.
  - stylecheck: 0 numbers outside the bands.
  - validate shows no rodent lines.

**Ear measurement (California ground squirrel, for batch 10).** The brief wants ear sizes measured from a photo. Batch 9's
ears were estimated. The measurements are pixel counts on gridded crops of the two reference photos
(reference/photos/graphics/rodents/photos/).
- Front view, groundsquirrel-2.jpg (facing the camera, grass in the mouth):

  | Measure | Pixels | Ratio |
  |---|---|---|
  | Head width at the eyes | about 105 (x 402-507) | |
  | Ear width (left ear x 412-433, right x 480-497) | about 20 | 0.19 of the head's width |
  | Ear height over the crown line (y 230 to tips at 200-203) | about 30 | 0.29 of the head's width |

  The head is tipped down a little here, which makes the ears look taller.
- Profile, groundsquirrel.jpg (on a rock):

  | Measure | Pixels | Ratio |
  |---|---|---|
  | Head height, crown (y 128) to chin (y 220) | about 92 | |
  | Near ear, front to back (x 400-428) | about 28 | 0.30 of the head's height |
  | Near ear, height over the crown (tip y 108, crown about y 130) | about 22 | 0.24 of the head's height |

  In profile the ear is a low rounded flap, a little longer than tall.
- Applied (generator change, regenerated after run 43920 builds): the adult head is 2.6 wide at the eyes and 2.8 tall with
  its crown, so the ears are:
  - 0.5 thick (0.19 × 2.6);
  - 0.84 long (0.30 × 2.8);
  - 0.7 over the crown (0.24 × 2.8);
  - on the crown's edges, behind the eyes.

  Batch 9's ears were 0.3 thick and only 0.3 over the crown, too thin and too low for the photo.

### Run 6 (43920, batch 9): grades

- Coordinator's grades: beaver 3.7, ground squirrel 3.55, mountain beaver 3.6.
- shotcheck 22/22 on the land shots, with no empty frames.
- The float test was inconclusive. The /rw tp over the dug pool lands lower than over sand, so the camera, placed relative
  to it, was under the water.
- Next limits: the beaver's flat brown sides (no volume), and the squirrel's dappled back, which read as noise.

### Batch 10 (after run 43920)

- **Float shot, aimed on the animal.**
  - Freeze the beaver at the pool's surface, wait 3 s for floatatsurface to settle, then aim with ShotBot
    `orbit beaver 5.5 90 0.6`. The camera is broadside 5.5 blocks off, eye 0.6 above the beaver's feet, aimed at it.
  - Shots at +3 s and +7 s, then plates with the beaver removed.
  - `/entity locateg e[type=…,range=40]` is logged after every shot, so the beaver's y tells float or sink even if a
    frame misses.
- **Freeze per the brief (b27ff506):** `cmdseq 40 spawnat || stoptask` (wander, fleeentity, seekentity,
  stayclosetoentity, seekfoodandeat, getoutofwater, meleeattack) `|| rmbh taskai || stopanim` (walk, run, swim). The 3 s
  post-drop wait is gone; the camera settles 600 ms. Each shot is followed by a locateg line.
- **Volume paint (methodology review 5), all three species.** This is a wrapper over each painter.
  - The torso (body, abdomen, caps) is multiplied by 0.88 + 0.20·h, with h from belly (0) to back (1) over the whole
    torso. That gives +8% at the topline and −12% at the belly line.
  - Rims: 1 texel at ×0.86 on the body's and abdomen's sides, just behind the foreleg (the shoulder) and just in front of
    the hind leg (the haunch), for h 0.2-0.8.
  - Up faces stay at LEDGE_K on top of this.
- **Ground squirrel pattern.**
  - Ground: grey-brown, back (106,92,76), flank (132,118,98), belly (178,160,130).
  - Fine pale flecks (198,186,162): single texels, density 0.24 on the back, fading to none by mid-flank
    (smoothstep of h 0.5-0.95). Mixed 0.55 (young 0.35). No dark specks.
  - The mantle: a pale (204,198,184) band on each side from the nape to just behind the shoulder, sloping down toward the
    back (centre h 0.82 → 0.64). Mixed 0.7 (young 0.45).
  - The darker wedge between the mantles: the top (h over 0.9) mixed 0.25 toward (88,72,58).
  - Fur grain and blots cut to 0.05 so the flecks carry the pattern.
- **Young eyes:** one texel at 0.55 of the head's ground colour, with no rim and no black, on all three young.
- **Measured squirrel ears applied** (see "Ear measurement"): 0.5 thick, 0.82 long, 1.0 tall, set 0.2 into the crown,
  so about 0.7 shows over it.
- **Scenario trimmed:** the dusk views are dropped. scenariocheck estimates 22 min (22 spawns, 46 shots).
- Offline check: reference/photos/graphics/rodents/r1/b10/heads.png (3/4, front and side, adult and young).
- Queued as run 7: 20261215-095005-7168 (commit 5d67165d), shots to reference/photos/graphics/rodents/r1-game-7.
- Checks: shapecheck exit 0; densitycheck rodent 0 findings; scenariocheck 22 spawns, 0 unknown, 22 min; stylecheck 0
  numbers outside the bands.

**Method notes:**
- The pit camera's eye is about 0.92, not 0.75. Small-rodent scenarios copied from make_smallrodent.py probably sit low too.
- Offline renders understate texture contrast. The game's directional light and shadows sharpen 1-texel flecks and darken
  greys, so paint mottle about 20-30% softer than looks right offline.
- A copied vanilla entity can carry `shapeByType`, which silently beats `shape`; my entity writer now drops every
  `*ByType` client key.
- Shy small animals need their AI off fast (60 ms) or they move before the shot.

### Run 7 (7168, batch 10): coordinator's verdict

- 13 of 23 frames passed. These were empty: ground squirrel side, pup side, beaver 3/4, beaver kit 3/4, mountain beaver kit
  3/4, and both float-kit shots. The beaver float 7 s shot was off-centre.
- Grades:

  | Animal | Grade | Note |
  |---|---|---|
  | Ground squirrel | 3.5 | The measured ears and the mantle are an improvement. The alert pose's neck crook still looks odd. |
  | Pup | about 3.4 | |
  | Beaver | 3.5 | Unchanged |
  | Beaver kit | about 3.4 | |
  | Mountain beaver | 3.45 | Unchanged |
  | Mountain beaver kit | about 3.35 | |

- Visual refinement was then paused by the user: the species ship as they are. The two items below were not done.

## Revisit later

### 1. Empty frames (a rig bug: run 7168 had under 90% frames)

**Diagnosis from run 7168's chat log.** Each locateg was compared with the camera's position at the shot:
- The animals that went missing had moved before the AI was gone:
  - squirrel side: 20 blocks east and 9 down, off the plot onto the beach;
  - pup side: 15 off;
  - beaver 3/4: 13 off;
  - beaver kit 3/4: 8 off;
  - mountain beaver kit 3/4: 9 off.
  
  The freeze's cmdseq takes about 0.4 s (11 steps at 40 ms), so a startled animal is already moving when its AI is removed.
- The float kit drifted about 1 block a second south-west in the pool after its freeze (z 65537 → 65543 → 65547), and orbit
  followed it.
- The adult drifted 2 blocks in 8 s, which put the 7 s shot off-centre. The animal was frozen from the camera hovering 3.5
  over the pool, inside flee range.

**Fix (the brief's far freeze plus teleport-back, as qa-smallrodents and skunkopossum do it):**
- Land plots: end the freeze's cmdseq with `/tp e[type=...,range=40,alive=true] ~ ~-27.7 ~`. In this scenario's geometry
  the camera is 25 over the centre's `/rw tp ... 3.5` and the mark is 27.7 under it, the same as the spawn.
- Float plots:
  - freeze far too: the camera at the centre plus 25, spawn at `~0 ~-28.5 ~0`, the cmdseq, then tp back to `~ ~-28.5 ~`;
  - only then bring the camera to the centre and orbit.
- The coordinator wants the estimated rig time under 20 min; batch 10's scenario estimates 22. Trim it, for example drop the
  float plates or the beaver sit.

### 2. The beaver's profile (coordinator's single fault after run 7168)

**The fault.** The back is a flat-topped brick from shoulder to tail. A real North American beaver is hunched: the back is
highest over the hips and drops steeply to the tail, with the head carried low. The fix should turn the existing chest and
hip joint, not add boxes. Leave the kit alone unless the same chain changes it.

**Photo:** reference/photos/graphics/rodents/photos/beaver-profile.jpg (Commons "Beaver (48876669903).jpg", GrandTetonNPS,
public domain). It is a side view in shallow water, facing right; the waterline hides the belly and feet.

**Photo topline, measured.** h is the height above the waterline over the nose-to-rump length (553 px); u is 0 at the rump's
rear and 1 at the nose.

| u | 0 | 0.11 | 0.20 | 0.29 | 0.38 | 0.47 | 0.56 | 0.65 | 0.74 | 0.83 | 0.92 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| h | 0.28 | 0.46 | 0.52 | 0.54 | 0.54 | 0.51 | 0.48 | 0.43 | 0.37 | 0.31 | 0.23 |

- The peak is at u 0.29, over the hips.
- From the peak to the rear the back drops 0.26 L, and the rump stays full until about u 0.1.
- From the peak forward it drops 0.11 L by the shoulder (u 0.65) and 0.24 L by the crown (u 0.83).

**Batch 10's model (topline drop below its peak):**
- The model peaks at u 0.4 (the joint).
- It drops only 0.05 L to the rear and 0.03 L to u 0.7, so it is flat.

**Trial (discarded uncommitted; the numbers to start from):**
- The base angles are parametrised: body (chest) B, hips A, head H. The legs and the paddle are counter-rotated so they keep
  their world angles.
- Every held pose (sit, sleep, death, swim, swimidle) gets the base-angle differences added to its keyframes, so those
  poses stay as they were.
- A sweep against the photo topline (shape only, relative to the peak) liked chest +14 to +16, hips net −28 to −36, head
  −4 to −8.
- Above about −30 net, the hips box reads as a turned cube: a diamond rump, its lower rear corner the lowest point, so
  the legs stretch and a gap opens under the belly.
- **Chest +14, hips net −28 (A = −42), head −6**, with the hips' belly raised 0.8 (`put`, children kept), looked the most
  like a beaver. Its topline drops (model / photo):
  - rear 0.18 / 0.26;
  - u 0.11: 0.12 / 0.08;
  - shoulder 0.07 / 0.11;
  - crown 0.22 / 0.24.
  
  The rear is still a straight slope where the photo's rump is round.
- Still to do:
  - check that the belly gap is closed;
  - keep SWIM_LIFT's world height when ground() shifts the root;
  - make photo overlays before and after;
  - run stepcheck, shapecheck and scenariocheck.
- Scratch tools are in the session scratchpad (new-rodents/: overlay.py, sweep.py, opts.py). They may be gone, but the method
  is above.

## Self-scores (weakest first; scored against the vanilla yardstick in the same crop, not against round 1)

| Asset | Silhouette | Palette | Value | Pixel | Detail | Model | Animation | In context |
|---|---|---|---|---|---|---|---|---|
| groundsquirrel-pup | 3.5 | 4 | 3.5 | 3.5 | 3 | 3.5 | 3.5 | see rig |
| mountainbeaver-kit | 3.5 | 4 | 3.5 | 4 | 3 | 3.5 | 3.5 | see rig |
| mountainbeaver-adult | 3.5 | 4 | 3.5 | 4 | 3.5 | 3.5 | 3.5 | see rig |
| groundsquirrel-adult | 4 | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 4 | see rig |
| beaver-kit | 4 | 4 | 3.5 | 4 | 3.5 | 3.5 | 3.5 | see rig |
| beaver-adult | 4 | 4 | 3.5 | 4 | 4 | 3.5 | 3.5 | see rig |

These are about a point under round 1's numbers. The coordinator notes that self-scores have run about 1 high, and this
time the comparison is against vanilla in the same crop. None reaches 4.5 yet.

Evidence:

- **Silhouette.**
  - The beaver reads as a beaver from any angle: back highest over the hips, low blunt head, paddle tail. From the pure side
    the paddle is a thin line, which is true of a flat tail.
  - The ground squirrel is long and low with a rooted bushy tail, and the alert pose is upright.
  - The mountain beaver is still a brick-like tube from the 3/4 view. It is the weakest silhouette: a tube is right for the
    animal, but vanilla would round it more.
  - Against the hare, our heads are still blockier. The hare's long tapering muzzle hides its box better than a rodent's
    short one can.
- **Palette fit.** All six skins are inside vanilla's bands. The beaver's saturation (0.45) is its vd driver and is true to
  life. The squirrel's grey-brown sits near the hare's.
- **Value and contrast.**
  - Form comes from the up-light and countershading.
  - The beaver and mountain beaver are dark overall and read flatter than the raccoon, whose mask and socks carry its
    value range.
  - The squirrel's mottle is still busier than the hare's.
- **Pixel style.** 2 texels per voxel, unrotated UV, no stretch, bled gutters; flat 0.38-0.42 against vanilla's 0.06-0.48.
  Fleck clusters on the squirrel are still 2-3 texels in places, where the hare's mottle is softer.
- **Detail and identity.**
  - Squirrel: mantle, nape wedge, flecks, eye ring and grizzled tail.
  - Beaver: orange incisors, paddle lattice, webbed feet.
  - Mountain beaver: ear spot, tiny eye, pale clawed feet.
  - On the young these hardly show at their size.
- **Model craft.**
  - 20-22 elements (vanilla: hare 18, raccoon 22), vanilla pivots kept. Feet are planted; no gaps offline.
  - The bevel ridges are a first try. Up close they can read as planks; they are worth checking in game.
- **Animation.** Vanilla's hare and raccoon sets plus the squirrel's alert and the beaver's swim, checked offline after the
  reshape. The swim is still unseen in game (no water plot).
- **In context.** See the rig run below.

## For the coordinator

Proposed Wildlife.Own rows. Heights are in real metres; temperatures and rain are as the runtime spawner reads them:

```
("groundsquirrel-",    0, 2500,  2, 22, 0.10f, 0.75f, 0.45f, 1f),  // grassland, oak savanna, pasture, bluffs, road cuts; colonies
("beaver-",          -10, 2900, -12, 24, 0.12f, 1.00f, 1.00f, 1f),  // streams, rivers, ponds, marshes; spawns inside fresh water
("mountainbeaver-",    0, 2900,  0, 17, 0.45f, 1.00f, 1.00f, 1f),  // damp forest and thicket, fern and salmonberry understory
```

The mountain beaver wants **minForest about 0.3**. The Own tuple has no minForest (OwnAnimals sets MinForest = 0). If a
column is added, give it 0.3; until then the entity JSON's own minForest 0.3 stays in place.

Range boxes (S, N, W, E):

- **groundsquirrel:**
  - B(32.5, 42.0, -124.5, -117.0): California west of the deserts. The Mojave and Colorado deserts are shut by the rain
    floor.
  - B(42.0, 45.7, -124.5, -120.5): western and central Oregon, including the Klamath and Rogue valleys and the Willamette
    Valley.
  - B(45.5, 46.9, -122.5, -119.0): south-central Washington, along the Columbia.
  - Leave it out of the Olympic Peninsula and Puget Sound. Its northward spread stops about there.
- **beaver:** none. It lives everywhere with fresh water; spawning inside water does the placing.
- **mountainbeaver:**
  - B(40.0, 49.1, -124.8, -121.2): the coast and Cascades from northern California into Washington.
  - B(38.0, 41.0, -124.5, -122.4): the north coast of California, including Point Arena and Point Reyes.
  - B(36.0, 40.5, -121.3, -118.2): the Sierra Nevada population.
  - Not east of the Cascades crest, and not in the Great Basin.

Channel Islands:

- groundsquirrel: **yes, Catalina only** (*O. b. nesioticus*): B(33.30, 33.50, -118.62, -118.28). No other island.
- beaver: no.
- mountainbeaver: no.

Zoo zones (config/zoo.json):

- groundsquirrel: **california**, oakwood habitat (or reclaimed/disturbed: it loves road cuts). A pen of dirt and grass
  with a rock or two to stand on.
- beaver: **nwforests**, wetland habitat. The pen needs still water at least 2 deep with a bank.
- mountainbeaver: **nwforests**, rainforest or westconifer habitat, with ferns and a damp understory.

## Open questions

1. **Dam and lodge building (proposal only, not built).** A beaver task could fell young deciduous trees near water (willow,
   alder, cottonwood) and leave stick piles. Over time it would pile log/stick blocks across a 1-wide stream to back it up,
   and raise a lodge mound of sticks and mud in its pond. It needs C# (a new AI task plus block placement in water), so
   it is the coordinator's call. A cheap first step would be worldgen-time "beaver ponds" and lodge mounds on small streams
   in the base mod, which the beaver spawn then finds.
2. **Sounds.** Vanilla reuse only. A CC0 or CC BY California ground squirrel alarm chirp, and a real beaver tail slap, would
   lift identity. I did not look for one this round.
3. **Swim in game.** The rig plots are beach sand with no water, so neither the swim animation nor the water AI (fleeswim,
   wanderswim) has been seen in game. A round 2 shot in a pool, like the turtles' 5x3 pool plot, would check it.
4. **minForest** for the mountain beaver; see above.
5. **Alarm-call AI.** In life one squirrel's alert sets off the colony. Vanilla's idle with a sound only plays for the one
   animal; a group alert would need C#.
6. The creature items' held and ground transforms are untested in game.
