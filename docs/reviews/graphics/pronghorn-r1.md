# Graphics push: pronghorn, round 1

New species (fauna push, docs/reviews/graphics/FAUNA-2026-12-14.md; agent new-pronghorn). Pronghorn, *Antilocapra americana*:
buck, doe and fawn. Workflow and rubric: WORKFLOW.md. Yardsticks: vanilla's Thomson's gazelle (rig, gait, size) and
white-tailed deer.

## What was built (commit 77acaf65)

- Generators (tools/assets/fauna/, run in this order):
  - make_pronghorn.py: shapes plus skins.
  - make_pronghorn_shape.py: the geometry.
  - make_pronghorn_entity.py: entities, creature items and the lang part; then run tools/assets/merge_lang.py.
  - make_pronghorn_sheet.py: offline sheets.
  - make_pronghorn_scenario.py: writes the rig scenario.

  Shared helpers are imported unchanged: entityrender, make_pinniped (FACE_DEF), fauna_pens.open_plots, sheet.py, vsjson,
  texlib. The 3D painter is copied and adapted from equid_paint.py into make_pronghorn.py.
- Assets (realworldassets):
  - shapes/entity/animal/pronghorn/{adult-male,adult-female,baby}.json
  - textures/entity/animal/pronghorn/{adult-male,adult-female,baby}.png
  - entities/animal/pronghorn-adult.json (male, female) and pronghorn-baby.json (male, female)
  - itemtypes/creature/creature-pronghorn.json: the creature items, so the animal can be spawned from the creative inventory
    (validate I5). This file is not in the ownership table; it follows the other new species' creature-<name>.json.
  - lang/parts/pronghorn.json (en.json merged, not committed)
  - tools/clientrig/scenarios/fauna-pronghorn.yaml

### Model: vanilla's gazelle rig, re-proportioned

The rig is derived from game:entity/animal/mammal/hooved/gazelle/thomson/thomson-male and thomson-baby. Every gazelle
animation drives it: walk, run, idle, sit, sleep, eat, hurt, die and swim. Its element names and pivots are kept. Boxes are
resized with their children held in place.

| Ratio (of withers' height, WH) | Real buck (CMR photo) | Vanilla gazelle | Ours (buck) |
|---|---|---|---|
| Chest depth | 0.48 | 0.43 | 0.49 |
| Leg (elbow to ground) | 0.52 | 0.57 | 0.51 |
| Body (chest front to rump) | about 0.95 | 0.96 | 1.01 |
| Head length | about 0.35 | 0.49 | about 0.40 |

- Trunk:
  - The chest is 8.6 deep and 6.8 wide; the gazelle's is 7.4 by 6.0.
  - The barrel is 6.4 wide and 0.6 longer behind. The hind legs moved back 0.45 with it.
  - The shoulder slabs stand 0.2 proud of the chest; the gazelle's stood 0.9 out. The hind thigh slabs stand 0.36 proud.
- Neck: 4.0 wide at the shoulder and 3.4 at the throat; the gazelle's is 3.0 and 2.6. The upper neck is 0.8 longer and the
  neck is 5 degrees more upright, so the head is carried high.
- Head:
  - The cranium is 4.0 wide and 4.4 deep, the muzzle deeper.
  - The muzzle is 1.0 shorter: the gazelle's long face read 40 % too long.
  - The ears are 0.4 longer.
- Buck's horns, black, on each side:
  - a blade (1.3 front to back, 0.8 thick) standing over the eye;
  - a prong out of its front at mid height, pointing forward and up;
  - the upper horn leaning back;
  - the tip hooked back and inward.

  They rise 3.75 voxels above the crown, about 27 cm at the buck's size.
- Doe: two short nubs, 0.5 by 1.3.
- Tail: short.
- Rump flare:
  - Two white rosette plates are hidden just inside the rump.
  - The Run keyframes push them 0.42 out and stretch them by 1.22 and 1.3, so the white rump spreads when the herd flees.
  - Stretch keyframes run in game already: the pinnipeds use them.
- Sizes (client.size; 1 block = 1 m):

  | Form | Size | Withers | Nose to rump |
  |---|---|---|---|
  | Buck | 0.88 | 0.97 m | 1.29 m |
  | Doe | 0.82 | 0.90 m | 1.2 m |
  | Fawn | 0.75 | 0.54 m | |

  Real: withers 0.85-1.0 m, head and body 1.3-1.5 m.
- Box count: buck 52 elements (48 with faces), doe 46, fawn 33. The gazelle has 46 and 33.

### Skins: painted on the shape in 3D

- Fresh uv atlas at the gazelle's density: 2 texels a voxel, 64 x 64 units (128 px); the fawn is 48 x 40. No face rotation,
  so the game's 90/270 uv turn cannot bite (commit 3b1b3928).
- Markings, each texel coloured from its rest-pose position:
  - tan (cinnamon) back, upper sides, neck and outer legs;
  - a white belly rising into a flank patch behind the shoulder, about half way up the barrel;
  - a tan band down the thigh;
  - the white rump patch round the tail, with a tan dorsal line on the back face;
  - white inner legs and the backs of the haunch and forearm;
  - two white throat bands, the upper one running into the white cheeks, and a narrow white bib;
  - a short dark mane on the nape;
  - large eyes high on the head: 3 x 2 near-black texels, a lash line and one catch-light;
  - black hooves.
- Buck: a black stripe down the forehead and the bridge of the nose, and a 3 x 3 black cheek patch under the ear. Doe: a tan
  face. Fawn: grey-buff, with a paler belly, throat band and rump.
- stylecheck entity: 0 numbers outside vanilla's bands.

  | Form | vd | flat | dens |
  |---|---|---|---|
  | Buck | 14.8 | 0.40 | 0.98 |
  | Doe | 13.8 | 0.37 | 0.98 |
  | Fawn | 13.0 | 0.36 | 0.96 |

  The equid adults are vd 10-17. The first paint was 0.52-0.54 on flat (band 0.48), from the bled gutters copied flat; the
  gutters now carry the coat's texel play.

### Behaviour, drops, sounds

- AI (taskai):
  - A buck leads; the does stay close to him, the fawns to their mother.
  - When one is hurt the herd is alarmed together (alarmherdondamage).
  - They flee players, wolves, bears, hyenas, foxes and cougars, at movespeed 0.1 from 40 blocks. Vanilla's deer flee at
    0.08 and the gazelle at 0.065; the fawn flees at 0.085.
  - The day is mostly grazing (the Eat idle), broken by look-round idles, with sit and sleep at midday and at night.
  - No charge attack: a hurt buck flees too.
- Drops (vanilla items only):
  - Adult: game:redmeat-raw 11 ± 3, game:hide-raw-medium 1.5, game:fat 0.8. It decays to game:carcass-medium.
  - Fawn: game:redmeat-raw 2.5 and game:hide-raw-small 1.2.
  - The fawn grows into pronghorn-adult-{gender} in 336 h.
- Sounds: all vanilla, no new recordings (no credits needed).
  - Alarm snort when fleeing, and the rare idle: game:creature/hooved/generic/sniff*.
  - Hurt and death: game:creature/hooved/small/callsmall*.
  - Fawn: game:creature/hooved/small/fawn/fawn*.
- Spawn conditions, modelled on the feral horse:
  - Worldgen: 0.004 tries a chunk for the buck, groups of 6 ± 4, with the does and fawns as companions.
  - Runtime: chance 0.0004, at most 12 pronghorn loaded.
  - Inside air, tall grass, flowers or a thin snow layer.
  - The climate and heights in the file are placeholders: temperature 0-22, rain at most 0.5, forest at most 0.15, y 1.0-1.6.
    Wildlife.Own replaces them by the prefix "pronghorn-" (proposed row below).

## For the coordinator

- Proposed Wildlife.Own row (real metres and °C; the columns of Own):

  `("pronghorn-",   250, 2800,   3, 17, 0.00f, 0.40f, 0.15f, 1f),`

  - Heights: 250 m for the Columbia Basin herds in central Washington and the Carrizo Plain (about 600 m); 2800 m for the
    summer range on Steens and Hart Mountain. The Modoc Plateau and Lassen are 1200-1800 m.
  - Temperature (annual mean): 3 °C for high sagebrush; 17 °C for the Carrizo Plain (about 15-16).
  - Rain at most 0.40, a little drier than the horse's 0.45: sagebrush steppe and dry grass.
  - Forest at most 0.15 (open country); shrubs open (sagebrush is shrub).
- Range boxes (S, N, W, E; degrees, west negative), if the coordinator gives the pronghorn a range like ModFauna's rows:
  - NE California and SE Oregon: Modoc, Lassen, Surprise Valley, Hart Mountain, Steens, Alvord, Warner Valley, Owyhee, and
    the high desert north to the Blue Mountains' southern edge (northern Nevada's edge included): `B(40.3, 44.8, -121.6, -116.5)`
  - Central Washington, the Yakama lands, the Yakima Training Center and the Columbia Basin reintroductions:
    `B(46.0, 47.3, -121.0, -119.3)`
  - Carrizo Plain (reintroduced): `B(34.9, 35.5, -120.1, -119.4)`
  - Mono Basin and Bodie Hills (small herds), optional: `B(37.6, 38.6, -119.4, -118.3)`
- Zoo zone: greatbasin (Great Basin & Eastside), habitat steppe. Suggested exhibit: a buck, two does and a fawn.
- Not mine to change: our cougar's attack and seek lists (qa-cougar's file) target `deer-*` and `gazelle-*`, not
  `pronghorn-*`. A one-line addition there would let cougars hunt pronghorn.

## Sheets (offline, untracked)

- reference/photos/graphics/pronghorn/r1/b1/
  - pronghorn-buck.png, pronghorn-doe.png, pronghorn-fawn.png, _contact.png: ours | vanilla 1 Thomson's gazelle, 2
    white-tailed deer, at the same px per block and light | photo. Each panel shows side, three-quarter, rear and front.
  - anims.png: the buck in walk, run (two frames, flare out), eat and sit, side and rear; the gazelle's run below.
  - heads.png: head close-ups of buck, doe and fawn.
- Photos: reference/photos/graphics/pronghorn/photos/, sources.txt. Wikimedia Commons; USFWS, BLM and NPS works, CC BY 2.0
  and PD.

## Self-scores, offline (1-5; Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx), weakest first

| Form | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| Fawn | 3.5 | 4 | 3.5 | 4 | 3.5 | 4 | 4 | 3.5 | The gazelle calf's rig with long ears, grey-buff; markings faint, as on a real fawn, so it reads mostly as a generic fawn |
| Doe | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | Flank and rump patches, throat bands and white cheeks read; nubs small; the shoulder slab still shows as a step in three-quarter |
| Buck | 4 | 4 | 4 | 4 | 4.5 | 4 | 4 | 4 | Black pronged horns, mask, cheek patch, throat bands, flank and rump patches: reads as a pronghorn in the side view; the trunk is a long box like the gazelle's |

- Pal is 4 because the cinnamon sits warmer and more saturated than the gazelle's pale tan (sat 0.35, inside the band). The
  photo wins on colour family.
- Anim is 4 because the motion is vanilla's own gazelle. The flare shows in the offline run frames and is still to be seen in
  game.
- Ctx is not yet seen in game.

## In game (run 20261214-233419-63062-fauna-pronghorn, built from 77acaf65)

- Shots: reference/photos/graphics/pronghorn/r1-game-1/20261214-233419-63062-fauna-pronghorn/
  - grade/ crops and grade/index.md
  - sheet.jpg
- shotcheck: 8 pass, 0 fail, 0 no plate (of 8). Frame fill:
  - gazelle 14.1 %
  - buck: side 11.8 %, three-quarter front 5.8 %, rear three-quarter 13.2 %
  - doe: side 10.3 %, three-quarter front 5.0 %
  - fawn: side 8.0 %, three-quarter front 3.5 %

  The animals had turned before the AI froze. The buck "side" reads as a front three-quarter and the "rear34" as a near
  side, so the rump patch is seen from the side and behind the flank, not square from behind.
- What reads:
  - Beside the gazelle, the buck is clearly a different animal, a pronghorn:
    - black pronged horns, black forehead stripe and muzzle;
    - white cheeks and throat band;
    - the cinnamon back over the white flank patch;
    - the white rump wrapping the tail.
  - Height is right: the buck's withers sit level with the gazelle's, and his trunk is deeper. The doe's nubs show.
- What does not reach 4.5 yet (next round):
  1. **Pixel style, value.** The coat is too smooth beside the gazelle's strong texel mottling:
     - the tan reads as flat orange;
     - the white reads as flat light grey.

     Fix: raise the grain and texel play about 2-3x on the tan, and add darker flecks along the back line and dorsal edge.
  2. **Seams.** A visible step where Body meets abdomen, on the back and the flank (buck and fawn). Fix: level the two top
     faces (Body to y 17.36, or abdomen up), and carry the flank boundary across the seam.
  3. **Palette.** The tan is more saturated than the gazelle and the sand; the photo's cinnamon is a little browner. Fix:
     sat down about 10 %, toward (184,124,78).
  4. **Fawn too grey and dark.** In game it reads as grey-brown, like a deer calf. The real fawn is pale grey-buff with a
     white belly. Fix: lift the value about 15 %, warm it, and make the belly and rump whiter.
  5. **Muzzle front (buck).** The black muzzle box reads heavy head-on. Fix: dark top and front only, with a lighter lip line.
  6. **Scenario.** Freeze sooner, or spawn facing the camera's side, so the true side and rear views are caught. Hold the
     rear shot for the rump patch.

## Self-scores after the game run (1-5; Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx)

| Form | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx |
|---|---|---|---|---|---|---|---|---|
| Buck | 4 | 3.5 | 3.5 | 3.5 | 4.5 | 3.5 | 4 | 4 |
| Doe | 4 | 3.5 | 3.5 | 3.5 | 4 | 3.5 | 4 | 4 |
| Fawn | 3.5 | 3 | 3 | 3.5 | 3 | 3.5 | 4 | 3.5 |

The game shows the smooth coat and the body seam more than the offline renders did. Offline Pix and Val were 4, and are
3.5 here. Craft drops to 3.5 because of the seam. Not at 4.5 yet; items 1-4 above are a round-2 job.

# Round 2 (coordinator verdict on run 63062: buck about 3.5, doe 3.5, fawn 3)

## Changes (commit 72712461), shot in run 20261215-013215-37752-fauna-pronghorn

- **Rump plates (a).** In run 63062 the buck was frozen mid-Run. Run's flare stretched the plates up, so they stood 0.3 over
  the croup as a white box. Now:
  - the plates sit lower, at 0.32-0.83 of the barrel's height, under the back line;
  - Run only pushes them 0.3 out behind and spreads them 1.15 across;
  - at rest they are hidden, and the rump disc is painted on the haunch;
  - the white wrap over the croup's top is gone.
- **Horns (b).** Each horn is now four boxes, each one texel (0.5) thick:
  - a base blade 1.0 deep standing over the eye, leaning 6 degrees back and 6 out;
  - a forward prong a third of the way up, 1.0 long, pointing forward and up;
  - an upper horn leaning back and slightly in;
  - a tip hooked back 50 degrees and in 18.

  They rise about 4.3 voxels over the crown, set 1.25 voxels either side of the midline. Head-on they read as a lyre, and
  side-on the prong and the hook show.
- **Seams (fix 2).** The barrel's top is now flush with the chest's at the join, and its sides sit 0.06 inside the chest's,
  for both the adults and the fawn.
- **White fields (c).** Every border is now sharp and stepped, with one dither row (a checker within a quarter voxel of the
  line). The lines are measured in voxels on the rest pose:
  - the flank line rises behind the elbow, holds at about half the barrel's height with a gentle wave, and drops in front of
    the thigh;
  - the rump is a round disc round the tail, carried on the thigh slabs;
  - the two throat bands keep a tan gap between them;
  - the bib is dropped (it left a one-texel tan row head-on), and the neck's front runs white into the chest.

  The white is now cream (234,220,200), against the gazelle's (237,219,204).
- **Palette (fix 3).** The tan is browner: (188,132,84), saturation 0.55 (r1 was (192,128,74), 0.61).
- **Grain (e).**
  - A soft mottle a texel or two across (±11 %) plus per-texel steps (±7.5 % on the tan; less on the white and the dark parts).
  - About 12 % of tan texels get a darker fleck.
  - The palette is stepped by 2 per channel, giving 0.12 colours a texel against the gazelle's 0.12.
  - There is a darker dorsal line.
- **Muzzle (fix 5).** The buck's muzzle sides are tan with a dark band along the top and a white lip line. The front is dark
  over a pale lip.
- **Fawn (d).** Lighter and even grey-tan, with the adult pattern at 0.38 strength and no pale patches on the legs.
- **Flee list.** I decompiled VSEssentials: `AiTaskBaseTargetable.IsTargetEntity` matches `e.Code.Path`, exact or StartsWith.
  `realworldassets:cougar-*` could never match, so it is dropped. `cougar-*` stays and `coyote-*` is added.
- **Scenario (fix 6).**
  - The AI is now removed 0.1 s after spawn instead of 0.15 s (qa-horse's timing).
  - A square rear shot of the buck is added.

stylecheck entity (vd; 0 = vanilla, run against all vanilla skins):

| Skin | r1 | r2 | Vanilla yardstick |
|---|---|---|---|
| Buck | 14.8 | 15.1 | Gazelle male 13.4 |
| Doe | 13.8 | 14.0 | Gazelle female 14.0 |
| Fawn | 13.0 | 12.9 | Gazelle baby 12.7 |

- r2's loc and flat now match the gazelle's (loc 211 and 204; flat 0.25 and 0.23).
- The remaining gap is std (58 against 37). That gap is the pronghorn's real black-and-white contrast.

## In game, run 37752 (shotcheck 9 pass of 9; gradesheet --prev against 63062)

- Shots: reference/photos/graphics/pronghorn/r2-game-1/20261215-013215-37752-fauna-pronghorn/
- grade/ crops (r1 | r2 side by side): reference/photos/graphics/pronghorn/r2-game-1/20261215-013215-37752-fauna-pronghorn/grade/

Read against the gazelle in the same crops.

What r2 fixed:
- The croup's white box is gone.
- The horns read as pronghorn horns head-on and in three-quarter: upright, prong forward, tips hooked.
- The coat has the gazelle's mottle density.
- The markings have stepped edges.

What is still off:
- **Buck orientation.** The buck still turns about 40 degrees before the AI comes off, in both runs.
  - Its "side" frame is a three-quarter front, and its "rear" frame is a rear three-quarter.
  - The doe and the gazelle come out near true side. The doe is frozen mid-step: animation goes on after the AI is removed.
- **Brick trunk.** Head-on and in three-quarter the trunk is still a box (6.8 wide by 8.2 deep), and the chest's down-facing
  front reads as a grey slab.
- **Fawn colour.** The fawn reads grey-brown in game, much duller than offline.
- **Throat bands.** On the doe the two bands merge into one white throat.

Self-scores, scored against the gazelle in the same crop:

| Form | Sil | Pal | Val | Pix | Det | Craft | Anim | Ctx |
|---|---|---|---|---|---|---|---|---|
| Buck | 4 | 4 | 3.5 | 4 | 4 | 3.5 | 4 | 3.5 |
| Doe | 4 | 4 | 3.5 | 4 | 3.5 | 3.5 | 4 | 3.5 |
| Fawn | 3.5 | 3 | 3 | 3.5 | 3 | 3.5 | 4 | 3 |

These may run high, per Methodology review 1. Only the coordinator's grades count.

# Round 3 (fauna defect checklist and checklist item 10; commit 0dbc9ddd, queued as run 20261215-025454-6654-fauna-pronghorn)

Checklist pass, every view:
1. **Stacked segments and item 10, brick cross-sections.**
   - The trunk is now narrow and deep: 5.4 wide by 8.2 deep, 0.66 (r2 was 0.83).
   - Chest and barrel are each a lower box under a top cap inset 0.9 a side (about 1/6), 2.0 high, riding the same segment;
     the cap tops are the back line.
   - Tops are flush at the join. The rump cap sits 0.06 inside the chest cap, so no faces are coplanar.
   - A narrower chest front and chest cap lead to the neck.
   - The legs move in with the trunk (the slabs stay 0.2 proud).
   - The fawn gets the same: 3.8 wide by 4.4 deep, a cap inset 0.6 a side.
   - The round-2 bevel strips were replaced by caps (Methodology review 2).
2. **Box heads.**
   - Eyes are 2 x 2 texels of dark brown with one catch-light and a soft rim (0.3 toward the dark), not r2's 3 x 2 black
     block.
   - The muzzle stays in line with the head; it is pale only on the lip.
3. **Hard pale fields:** done in round 2 (stepped edge, one dither row, cream white).
4. **Flat fur:** done in round 2. vd is 15.4 / 14.1 / 12.4, against the gazelle's 13.4 / 14.0 / 12.7.
5. **Pencil legs:** these are the gazelle's legs, which already fit the pronghorn's slim legs. Hooves are black, and the coat
   colour runs to the knee.
6. **Missing hair mass.** The nape mane is now a shape: two thin boxes on the upper and lower neck, 0.6 proud and 0.8 wide,
   coloured 15-25 % darker than the coat.
7. **Painted straps.** The dorsal line is one texel wide, 18 % darker, and fades out at the withers and the rump.
8. **Juveniles.** The fawn is on vanilla's gazelle calf rig (its own proportions: big head, long ears, short trunk).

- shapecheck: clean (no key at the frame count).
- validate: nothing for the pronghorn.
- assetcheck: 0 pronghorn orphans; the 2 orphans are the bobcat's.
- Scenario (commits d009630e, 0dbc9ddd):
  - aims at the measured eye height, 2.29;
  - warms every shape up beside the start point before the first plot;
  - starts with a hover tp at 3.5 (Rig notes: ClearArrival).

Next batch: generator only, commit f0c941d8. It is not in the mod yet, because run 6654 was queued before it.
- The fawn is warmer and lighter: tan (214,174,124).
- The lower throat band is narrower, so the tan gap between the two bands reads.

## Method notes

- **Orientation.** Freezing 0.1 s after spawn didn't stop the buck turning. The gazelle and the doe came out near true side;
  only the buck turned, in both runs. Next try: spawn the buck first on its plot, or aim the side camera at the measured yaw,
  only if run 6654 shows the same.
- **Stretch keyframes.** Stretch in a Run keyframe shows in game, but an animal frozen mid-run keeps the flare. Anything that
  moves with an animation has to look right at rest and at full extent.
- **Paint versus shape.** The paint and grain closed fastest; vd moved to the gazelle's in one batch with a stepped palette.
  The trunk's cross-section only changed when it got its own boxes (r3). Shape first, as Methodology review 2 says.
- **Offline versus game colour.** Offline renders overstate warm light tans: the fawn's (202,170,132) looked buff offline and
  grey-brown in game. Judge colour from the in-game crop.
- **Rig discipline.**
  - Generator changes are committed separately while a run is queued.
  - `make_pronghorn.py --scratch DIR` previews outside the mod.
  - The tree was regenerated only after the run's log showed "Build succeeded".

## In game, run 20261215-025454-6654-fauna-pronghorn (r3)

Coordinator's r2 grades: doe 3.6, buck 3.5, fawn 3.

- shotcheck: 8 pass, 1 fail of 9. gradesheet `--prev` against 37752.
- grade/ crops (r2 | r3): reference/photos/graphics/pronghorn/r3-game-1/20261215-025454-6654-fauna-pronghorn/grade/
- **The failed shot: pronghorn-04-fawn-34front.** The frame is empty sand with the fawn's shadow at the left edge. chat.txt
  shows the fawn spawned and its AI was removed, so it was placed off the aim, not missing (it was in frame in r2). The
  r4 run shoots it again.
- **What r3 fixed:**
  - The buck's side shot is a true side view for the first time. The warm-up and the measured eye height together stopped
    the turn.
  - The narrower capped trunk reads slimmer, and the back line reads rounded from the side.
  - The mane shows as a shape.
- **Still off:**
  - A faint vertical seam on the flank where the chest meets the barrel.
  - Head-on, the lowest chest is a white field in shade, a grey slab.
  - The fawn still renders grey-brown. In game its body comes out at about 0.48 of its texture's value, against the doe's
    0.64, so the offline buff turns dull.

## Round 4 (coordinator's r4 list; commit 60c96091 then regenerated in 9dc23598; run 20261215-042855-54955-fauna-pronghorn)

1. **Ragged edges.** Every marking line now wanders 0-2 texels along its length, from world value noise in whole-texel steps.
   The texels on the line itself are in or out at random: a broken dither row, not a checker. This fixes r2/r3's zipper look.
2. **Chest head-on.** A debug render (one colour per element and face) showed the white slab head-on was the neck's front
   face, not the chest's. In r2 I had run the lower throat band down into the chest there. Now the neck's front has a
   5-texel tan collar under the lower band, and the chest's white is a rounded shield, lower at the sides.
3. **Fawn.**
   - The tan is warmer and lifted: (224,186,136), from r2's (202,170,132).
   - Its "white" is a pale tan (232,214,182) with a fuller belly (0.95) and throat (0.75).
   - The back is a step darker, so it isn't one value.
   - The lower throat band is narrower (0.25-0.45 of the neck), so the tan gap between the two bands reads.

- stylecheck vd: 15.5 / 14.2 / 13.9 (gazelle 13.4 / 14.0 / 12.7).
- shapecheck clean.

## Method notes (rounds 3-4)

- **Debug renders find what a coat rule can't.** Painting each element and face a flat colour showed the head-on "chest" slab
  was the neck's front face. I had fixed the wrong box twice before looking.
- **Measure in-game value, don't eyeball it.** Sampling the game crop against the texture gave the fawn 0.48 and the doe 0.64.
  That number decided how far to lift the fawn; another "warmer" guess wouldn't have.
- **The scenario fixes paid off at once.** With the eye height and warm-up from the Rig notes, the buck came out true side
  on the first try after two runs at three-quarter.
- **Queue discipline:**
  - Generator-only commits while a run is queued; `--scratch` previews.
  - Regenerate only once the run's log shows "Build succeeded" or the run has landed.
  - A rig run took 9-16 minutes plus about 1.5 h of queue wait.

## In game, run 20261215-042855-54955-fauna-pronghorn (r4)

- shotcheck: 8 pass, 1 fail of 9. gradesheet `--prev` against 6654.
- grade/ crops (r3 | r4): reference/photos/graphics/pronghorn/r4-game-1/20261215-042855-54955-fauna-pronghorn/grade/
- **The failed shot: pronghorn-02-buck-rear (1.8 % of the frame).** The buck stands about 12 blocks off, facing away.
  chat.txt shows the spawn and "behavior removed" in the same step as the other poses. The fawn's 34front, which failed
  in 6654, passed this time. These one-pose misses look random, and the rear three-quarter shot still covers the rump.
- **What r4 fixed:**
  - The marking edges are ragged; the zipper look is gone.
  - Head-on, the white chest slab is gone: the neck's front has a tan collar, and there is a small white shield.
  - The two throat bands read separately on the buck.
- **Still off:**
  - The buck's side shot is a three-quarter front again (true side in 6654). The turn is intermittent even with the
    spawn and AI removal in one cmdseq 100 ms apart.
  - A faint vertical seam remains on the flank at the chest-barrel join.
- **The fawn's grey is mostly the plot, not the texture.**
  - Its in-game body value rose with the texture (92 to 102), as expected.
  - But the sand on plot 4 measures 0.70 of plots 1-2 in all three runs (median 139-146 against 201). Plot 3 is 0.92-0.97.
  - Against its own sand the fawn sits about where the doe does.
  - A green texel on the fawn's hind thigh is the game's entity atlas bleeding in at a face packed 1 px from the
    texture's border.

## Round 4b (commit 6c9f6ba7, run 20261215-054234-41144-fauna-pronghorn)

- Every atlas face now sits at least 2 px clear of the texture's border. The buck's texture is 144 x 128 with it.
  stylecheck vd: 15.5 / 14.5 / 14.4.
- The scenario shoots two subjects per pass on the first two plots, re-levelled for the second pass:
  - plot 1: gazelle, then doe;
  - plot 2: buck, then fawn.

## Method notes (round 4)

- **Measure the plate, not just the animal.** Sampling the empty plates' sand per plot showed one plot in dim light,
  repeatably. That explained three rounds of "grey fawn" that colour changes could not fix.
- **Read chat.txt before changing a scenario.** It ruled out a missing spawn or a failed AI removal on both failed shots.

## In game, run 20261215-054523-50763-fauna-pronghorn (r4b; withdrawn 41144 requeued with the far freeze)

- Shotcheck: 8 of 9. buck-rear34 had no buck in frame. He was spawned and frozen at the far point, but never purged after, so he most likely spawned into the floor. The far freeze itself worked: every other shot has the subject square to the camera.
- Coordinator grades: buck about 3.4, doe 3.4, fawn 3.0. Open items:
  - teal and green specks on the fawn;
  - coat edges read as mange rather than crisp and graphic;
  - shoulder slab standing proud of the body;
  - neck too upright.

## Round 5 (commit 227c0a9c, run 20261215-065724-22835-fauna-pronghorn)

- **The specks were a quantizer bug, not atlas bleed.** Rounding to QSTEP 2 could give 256, which wrapped to 0 in uint8, so near-white texels came out cyan or teal. The fix:
  - clip to 0-255 after quantizing;
  - keep bleeding until every texel is opaque (0 transparent);
  - keep the 2 px border margin.

  There are now 0 greenish texels on all three atlases.
- **Crisp edges.** Every pattern boundary (flank line, rump disc, both throat bars, chest shield, cheek patch) is tan or white, with at most one mid texel (0.5) where |d| < 0.25. There is no ragged noise on the line.
- **Shoulder sunk.** The front thighs moved SHOULDER_SINK 0.35 further into the body, so about 1 voxel shows. Thigh tops are painted at LEDGE_K 0.74, and Body and abdomen tops are painted at LEDGE_K.
- **Neck forward.** The neck is tilted NECK_FWD 17 degrees forward, with the head counter-rotated. The head now sits about 2.6 forward and 1.6 lower.
- **Rig.** The far-freeze spawn is 2.0 up (it was 0.8), so the frozen subject can't start inside the floor.
- **Checks:**
  - shapecheck exit 0;
  - densitycheck pronghorn: 0 findings;
  - stylecheck vd: male 15.3, female 14.8, baby 16.3 (gazelle 13.4 / 14.0 / 12.7), 0 numbers outside the bands;
  - no UV within 1 px of the atlas border;
  - scenariocheck: 13 spawns, 0 unknown.

## In game, run 20261215-065724-22835-fauna-pronghorn (r5)

Shotcheck passed with 0 exceptions. Coordinator grades: buck 3.75 (up from 3.4), doe 3.7 (up from 3.4), fawn 3.5 (up from 3.0). The crisp markings, the forward neck and the clip fix (no more cyan specks) worked. Items still open:
- the cube head reads as a llama;
- the throat is one white blob;
- the shoulder still reads as a block;
- the buck's cheek patch reads as a second eye;
- the fawn is a uniform box.

## Round 6 (commit 8bc0921a, run 20261215-081952-45692-fauna-pronghorn)

- **Wedge head** (`_wedge`, after new-rodents), measured in head coordinates.
  - The skull is 3.4 wide (was 4.0) with its top 0.8 lower.
  - A crown 2.2 wide sits over the back three quarters, between the horn bases.
  - Eye bulges stand 0.4 out, high on the skull, so the head is 4.2 across the eyes.
  - The muzzle is 2.2 wide (was 2.6) and 0.8 lower, so its top is a voxel under the forehead. The nose is 1.4 wide and the jaw 1.8.
  - The horn bases reach down into the skull and sit 0.7 further back. Offline, the base's foot covered an eye in the bulge's top rows. The eye is now in the two rows under a dark lash row.
  - The fawn gets the same wedge (its head box lies rotated in the calf rig: x points down, y points back). Its muzzle is 0.4 shorter and lower, its eye is 3 x 2, and its ears are bigger.
- **Throat.** Measured along the throat in pronghorn-male.jpg, from the jaw down:
  - tan collar under the jaw;
  - upper white bar, sa 0.58-0.72;
  - tan band, 0.44-0.58;
  - lower chevron at the neck's base, 0.28-0.44.

  Both bars rise 0.1 toward the nape and stop short of the mane. The head's white cheek now ends at 0.58 of its length, so the jaw angle is tan.
- **Buck cheek patch.** Moved to the jaw angle: 2 x 3 texels at 0.68 of the head's length and 0.26 of its height, behind the white cheek.
- **Shoulder.**
  - A flat-colour debug render showed the "block" was r3's narrower chest-front box, 0.6 in from the chest's sides. It is merged back into the chest, which runs to the front again.
  - The front thigh slab's top is 1.0 lower, under the chest's top.
  - The shoulder is painted on the chest side: a little lighter, with a one-texel darker trailing edge.
  - The lower neck is 4.6 wide at its base, so no strip of the chest's front face shows beside it.
- **Bug: neck off-centre since r2.** The neck was set to 1.4..5.4 after the chest was narrowed, so the neck and head sat 0.7 to the left. They are now centred. neck2 is 3.2 wide, 0.1 per side inside the 3.4 skull; at equal widths the sides z-fought.
- **Fawn.**
  - Warmer coat: tan (214,164,110), cream (238,226,204), pattern at 0.8 (was 0.38).
  - The rump patch and flank line now run onto the thigh slabs.
  - Bug fixed: r1-r5 read the fawn neck's y axis as its length, so the throat bands ran lengthwise and stayed hidden. The neck is one box along x.
- **Rig.** 3 s wait after every camera drop (Rig notes, provisional).
- **Checks:**
  - shapecheck exit 0;
  - densitycheck: 0 findings;
  - scenariocheck: 13 spawns, 0 unknown;
  - stylecheck vd: male 15.7, female 15.5, fawn 17.9, 0 outside bands;
  - 0 greenish and 0 transparent texels, 0 UVs within 1 px of an atlas border.

## In game, run 20261215-081952-45692-fauna-pronghorn (r6)

Coordinator grades: buck 3.8 (up from 3.75), doe 3.7 (same), fawn 3.45 (down from 3.5).
- Gains: the buck's two throat bands read, the painted trunk volume shows, and the fawn is warmer with a pale muzzle that reads.
- Open: the crown reads as a cap or helmet, the fawn's black 3 x 2 eye reads as a toy, and the white plate behind the haunch (rear three-quarter) reads as a separate slab. The doe needs her own throat bands.
- The run's steps took 7.7 min.

## Round 7 (commit fafbff0f, run 20261215-100501-18137-fauna-pronghorn)

- **Crown (brief rule 1).** One texel high (0.5; r6 was 0.8 and flush at the back) and inset on every side: 0.6 at the sides, 0.5 at the back, starting 1.2 behind the face. Its top is at LEDGE_K. The doe's nubs reach down into it.
- **Fawn eye (brief rule 4).** One dark-mid texel at 0.55 of the head colour, with no black and no catch-light. The 8 texels round it are one step darker (0.88), and the brow over the bulge is barely darker.
- **"Rump plate".** At rest the flare plates sit inside the rump. The plate in the crop was the white tail, which stood 0.93 past the rump's back face. It now sits 0.7 further in, so its end is 0.23 past the face (under half a texel).
- **Doe throat bands.** Measured on pronghorn-female-fawn.jpg at 5x, along the doe's throat from the jaw (y 228) to the brisket (y 275):
  - upper bar 0.08-0.36;
  - tan 0.36-0.57;
  - lower bar 0.57-0.85, running into the chest's white.

  They map onto the neck as sa = 0.75 (1 - t), giving an upper bar at sa 0.48-0.69 and a lower bar at 0.12-0.32. They are painted at 0.85.
- **Checks:**
  - shapecheck exit 0;
  - densitycheck: 0 findings;
  - scenariocheck: 13 spawns, 0 unknown, estimated 11 min;
  - stylecheck vd: male 15.6, female 15.1, fawn 17.6, 0 outside bands;
  - atlas: 0 greenish, 0 transparent, 0 UVs near the border.
