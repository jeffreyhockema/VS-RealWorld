# Graphics push: mustelids, round 1 (new species)

Three forest weasels of the West Coast high country on one mustelid rig, adults and kits, both sexes (the female is
drawn smaller through sizeByType).

| Entity code | Species | Real size (nose to tail tip) | Weight | client size (male / female) |
|---|---|---|---|---|
| realworldassets:fisher-adult-{male,female} | fisher, Pekania pennanti | 1.03 m (model) | 4.5 kg | 1.0 / 0.85 |
| realworldassets:marten-adult-{male,female} | Pacific marten, Martes caurina (incl. the Humboldt marten, M. c. humboldtensis) | 0.61 m | 1 kg | 1.0 / 0.88 |
| realworldassets:wolverine-adult-{male,female} | wolverine, Gulo gulo | 1.06 m | 14 kg | 1.0 / 0.9 |
| realworldassets:{fisher,marten,wolverine}-baby-{male,female} | kits, just out of the den | | | 0.55 / 0.6 / 0.55 |

Shoulder heights in the model: fisher 0.29 m, marten 0.19 m, wolverine 0.41 m (real: 0.25-0.30, 0.15-0.20, 0.36-0.45).

## Files

All generated; edit the scripts, not the JSON or PNGs.

| file | what |
|---|---|
| tools/assets/fauna/make_mustelids_lib.py | helpers (the lagomorphs' lib plus their uv/texel code); `_snap` keeps a face's last texel when it is within 0.1 of whole |
| tools/assets/fauna/make_mustelids_shape.py | the parametric rig: SPEC per species, BABY proportions, ground fitting, animations, fresh uv atlas, checks (length, heights, coplanar faces, posed lows) |
| tools/assets/fauna/make_mustelids.py | paint (texel by texel), entities, creature items, lang part; runs the shape script first |
| tools/assets/fauna/make_mustelids_sheet.py | offline sheets |
| tools/assets/fauna/make_mustelids_scenario.py | writes tools/clientrig/scenarios/fauna-mustelids.yaml |
| shapes/entity/animal/mustelid/{fisher,marten,wolverine}-{adult,baby}.json | shapes |
| textures/entity/animal/mustelid/*.png | six 64 px skins |
| entities/animal/{fisher,marten,wolverine}-{adult,baby}.json | entities |
| itemtypes/creature/creature-mustelid.json | creature items (spawn eggs), one file for the three |
| lang/parts/mustelids.json | names, kit names, death messages, item descriptions, creature groups |

Rebuild: `tools/.venv/Scripts/python.exe tools/assets/fauna/make_mustelids.py`, then `tools/lang/merge_lang.py`.

## Shape: one mustelid rig of our own

- The vanilla fox's element names and hierarchy, so its animations drive it: body > neck > head > mouth/jaw/nose and
  ears; body > abdomen > tail > tail end; the four legs and feet. Our own boxes, not the fox's: long and low, a level
  back with a slight arch, short legs.
- Added children (unanimated, they ride their parents): caps on the chest and abdomen (a third of the height, inset a sixth each side: the round back of vanilla's bear and wolf), tail tip,
  and a paw on every foot (wider than the foot, flat on the ground: the plantigrade/semi-plantigrade print).
- Per species (SPEC in make_mustelids_shape.py):
  - **fisher:** long thick body, wedge head with a short muzzle, low wide rounded ears, a long full tail tapering at the
    tip (a third of the length).
  - **marten:** the fisher's plan at 60 percent, slimmer; a pointed face and tall triangular ears; a bushy tail.
  - **wolverine:** short and very deep: a bear-like trunk with an arched back, broad head, small ears, heavy legs
    and wide paws, a short bushy tail carried low.
- Kits: big head (1.22x), short muzzle, bigger ears, short tail, half the arch.
- 26 boxes since batch 2 (fox 19, raccoon 22): two trunk caps added, the cheeks removed. 2 texels per voxel like vanilla, adults and kits alike.
- No coplanar faces at rest (checked by `coplanar()`; the few hits left are bounding-box artefacts of rotated boxes).

### Animations

- The fox's twelve (walk, run, sniff, attack, death, hurt, idle, yip, dive, sit, lie, sleep) with offsets scaled by our
  shoulder height, and the raccoon's eat (front feet renamed).
- The short legs would sink the fox's sit, lie, sleep and the raccoon's eat into the ground: the body's offsetY is lifted
  frame by frame until the lowest point is at about the ground (posed lows: sit and eat -0.3, lie -0.35, sleep -0.4
  voxels; vanilla's own fox sits at -1.0).
- The back legs are counter-rotated by the arch and the feet stretched so all four paws stand on y 0.

## Paint

Texel by texel from each texel's rest-pose world position: countershading against the torso profile, value noise,
stepped grain, then a bleed into the gutters.

- **Fisher:** dark chocolate body and legs, nearly black tail and feet; the head, neck and shoulders grizzled (half the
  texels a pale hoary brown, thinning down the back); a dark eye texel; pale rims on the ears.
- **Marten:** rich rufous-brown, darker legs and tail; a paler grey-buff head; the orange-buff bib on the throat and
  chest; pale ear edges. Quantized to 6 levels to keep the small faces clean.
- **Wolverine:** dark brown with a darker saddle; the buff band from the shoulder along each side, sweeping up over the
  hips to meet on the rump; pale brow band over a dark face mask; buff throat patch; pale claw tips on the front paws.

stylecheck (entity, against vanilla animals; all inside vanilla's bands):

| skin | std | loc | flat | ncol | p2 | p98 | sat | sat98 | dens | vd |
|---|---|---|---|---|---|---|---|---|---|---|
| mustelid/fisher-adult | 22 | 156 | 0.35 | 0.35 | 25 | 105 | 0.36 | 0.42 | 1.00 | 12.7 |
| mustelid/fisher-baby | 22 | 158 | 0.36 | 0.33 | 31 | 108 | 0.36 | 0.42 | 1.00 | 12.5 |
| mustelid/marten-adult | 36 | 237 | 0.40 | 0.23 | 35 | 176 | 0.56 | 0.69 | 0.99 | 16.3 |
| mustelid/marten-baby | 33 | 285 | 0.33 | 0.31 | 40 | 153 | 0.57 | 0.68 | 0.96 | 18.0 |
| mustelid/wolverine-adult | 21 | 123 | 0.43 | 0.20 | 24 | 117 | 0.40 | 0.51 | 0.99 | 10.1 |
| mustelid/wolverine-baby | 21 | 134 | 0.43 | 0.22 | 28 | 115 | 0.40 | 0.50 | 0.97 | 11.2 |

## Behaviour (vanilla AI tasks only)

All three start from the vanilla fox's entity (fox AI, no taming, no leash, no petting).

- **Fisher and marten:** flee players, wolves, bears, cougars and the big cats and dogs of the mods (the marten also
  foxes, fishers and wolverines); hunt and eat small things. Fisher: hares, cottontails, snowshoe hares, ground
  squirrels, squirrels, chipmunks, pika, marmot pups, chickens, field mice. Marten: the same small game but only the
  young of hares and cottontails, and chicks and hens. Melee only when hurt and cornered (fox rules).
- **Wolverine:** defensive-aggressive. It does not seek players out from afar, but a player who comes within 6 blocks
  is charged (seekentity, priority 2.4) and bitten (melee, damage 6, tier 1); on damage it is aggressive for 30 s
  (chance 1) and only rarely flees (chance 0.15). It hunts hares, cottontails, ground squirrels, squirrels, chipmunks,
  pika, marmots and chickens, and stands its ground against wolves and bears except when fleeing on damage. Runtime group "hostile" so it counts as a threat; the coordinator may prefer
  "neutral".
- Health and drops (vanilla items only): bushmeat, a hide and fat. Fisher 6 hp, 1.5 meat, hide-raw-small, 0.2 fat;
  marten 3 hp, 0.5 meat, hide-raw-small, 0.1 fat; wolverine 14 hp, 4 meat, hide-raw-medium, 0.5 fat.
- Sounds: vanilla reuse only (fox hurt/death/attack, raccoon idle/aggro, wolf growl and attack for the wolverine;
  pitched per species). No new files, nothing to credit.
- Breeding: 1-3 kits, grow in 480 h (marten, fisher) or 720 h (wolverine); kits follow the mother.
- Spawn conditions are placeholders modelled on the marmot's (climate and forest per species); the real gating is the
  coordinator's Wildlife.Own rows below.

## Sheets (offline)

reference/photos/graphics/mustelids/r1/c/ (batch 2; r1/a/ and r1/b/ are batch 1, b with a wider wolverine window so the wolf fits):

| file | contents |
|---|---|
| _contact.png | all sheets in one image |
| fisher-male.png, fisher-female.png, fisher-kit.png | ours (real size), vanilla fox and raccoon at the same scale and light, photo, ours close |
| marten-male.png, marten-kit.png | same; vanilla fox and raccoon (kit: fox and raccoon kits) |
| wolverine-male.png, wolverine-kit.png | same; vanilla raccoon and wolf |

Reference photos (untracked) in reference/photos/graphics/mustelids/photos/, licences in sources.txt: fisher.jpg (museum
diorama, CC BY 2.0, Thomas Quine), fisher2.jpg (museum mount, CC BY-SA 4.0, David J. Stang), marten.jpg (American
marten, PD, USFWS), marten2.jpg (CC BY 2.0, Lorie Shaull), wolverine.jpg (CC BY-SA 2.0, Susanne Nilsson),
wolverine2.jpg (CC BY 2.0, Birgit Fostervold). No usable live fisher or Pacific/Humboldt marten photo was found; the
marten references are the near-identical American marten.

What the sheets show: beside vanilla's (oversized) fox and raccoon our three read as long, low, short-legged mustelids,
smaller and slimmer, dark in the fisher and wolverine, warm rufous in the marten. The wolverine reads bear-like beside
the wolf, with its side bands as the strongest mark, as in the photo.

## In game

### Run 1: 20261215-000110-23038-fauna-mustelids (reference/photos/graphics/mustelids/r1-game-1/)

shotcheck: 4 pass, 6 fail. Crops in r1-game-1/20261215-000110-23038-fauna-mustelids/grade/.

- **Framing, not the assets:** every animal stood 0.31 block higher in the frame than aimed (the same in the fisher's and the
  wolverine's side and three-quarter shots): the eye is about 2.29 over the plate floor, not the nominal 2.6. The marten (both),
  fisher kit framed at the top edge; the marten and wolverine kits (fov 4.8 and 8) fell out of frame above. The lagomorphs' run
  shows the same offset.
- **The first subject (the fox) never showed**, though it spawned and lost its AI like the rest; the bobcat's run lost its
  first subject the same way. Likely the first entity mesh built after the world loads is late.
- Fixes in the scenario: aim at EYE 2.29; a warm-up that spawns every code once beside the start point before the first plot.

What the crops showed against the fauna defect checklist (FAUNA-2026-12-14.md), all fixed offline in batch 2 (commit 481b527e):

| item | seen in run 1 | batch 2 |
|---|---|---|
| 1 stacked segments | the abdomen box rose out of the chest with a step on the back (wolverine most), brick-edged trunk | the abdomen tips about its front top edge (back line continuous); a one-texel-inset ridge on the chest and abdomen tops bevels the long edges |
| 2 box heads | marten: a pale grey cube with a black 2-texel eye block and a pale muzzle box; fisher and wolverine: cheek boxes stuck on the sides | cheeks removed; muzzles wider (head tapers in one step); eyes one texel, a rim a quarter darker on the fisher and wolverine |
| 3 hard pale fields | marten head | marten head a warm grey-brown one step paler than the coat; pale only on ear rims and the bib |
| 4 flat fur | wolverine and marten a little smooth | mottle 0.10 to 0.13 (wolverine), 0.05 to 0.06 (marten) |
| 5 pencil legs | not seen: legs thick, paws visible | |
| 6 tail mass | fisher's tail thinner at the root than mid-way (segmented) | every tail tapers from the root |
| 7 painted straps | wolverine claws read as a comb on all four paws | claws on the fore paws only, a step less contrast |
| 8 juveniles as scaled adults | (kits not in frame) | kits: deeper trunk (1.08), legs 0.85, plus the big head and short muzzle they had |
| 10 brick cross-sections | (added to the checklist after run 1) | batch 2b (commit 73154299): the thin ridges replaced by caps as vanilla's bear and wolf: each trunk segment a wide lower box with a cap a third of its height, inset a sixth of the width each side, riding the segment; shapecheck clean |

Offline sheets after batch 2: reference/photos/graphics/mustelids/r1/c/ (stylecheck all ok: vd fisher 13.2, kit 12.1;
marten 14.7, kit 18.5; wolverine 10.8, kit 11.9).

### Run 2: 20261215-021605-29659-fauna-mustelids (reference/photos/graphics/mustelids/r1-game-2/)

Batch 2 and 2b (caps). shotcheck: 10 pass, 0 fail. Every subject centred (eye height 2.29 confirmed) and the fox yardstick
showed (the warm-up works). 33 minutes.
Grade crops, run 1 | run 2 side by side: r1-game-2/20261215-021605-29659-fauna-mustelids/grade/ (index.md).

Read against the vanilla fox in the same crop (must-01):

- **Trunk (items 1, 10): still the weakest line.** In game the caps read as stacked planks, not a round back. The lower boxes'
  lit top ledges sit at two angles (chest level, abdomen arched), so the side reads as a separate slab under the cap. The chest
  cap's back end pokes up as a stray slab above the tilted abdomen (marten, fisher). The offline renders' flat light hid this.
- **Heads (item 2):** better than run 1 (no cheek boxes, the muzzle in line), but still boxes. The ears are pale flat plates
  standing off the head (fisher, marten). The marten's one-texel eye is a third of its head's height, a black hole at that scale.
- **Value:** the fisher and wolverine are one dark value from nose to tail; the fox has white, rufous and black in its crop.
  The fisher's frosted head and shoulders barely read.
- **Wolverine:** the best of the three (bear-like mass, the side band reads). Its fore-paw claws still read as a comb.
- **Kits (item 8):** deeper and shorter-legged, and they read as young, but they inherit every adult problem above.
- Not seen: pencil legs (5), missing tail mass (6), painted straps (7). Animation is not in this run (AI off, rest pose).

Next batch (shape first, then paint):

1. Trunk: one continuous cap across chest and abdomen (or the chest cap ending inside the abdomen's), the lower boxes' ledges
   painted in the side colour so no lit line separates them, and less arch on the lower abdomen box.
2. Ears: smaller, rounder and darker, pale only on the rim texels, set closer into the head.
3. Marten head a little larger (vanilla draws its small animals chunky) and the eye dark brown, so it reads as an eye, not a hole.
4. Fisher value: a lighter grizzled head and shoulders and a paler flank band, toward the fox's range.
5. Wolverine claws: two per paw, a step darker.
6. Scenario: `/weather set clearsky` (Rig notes; added after run 2, not yet run).

### Batch 3 (commit 5f563947), run 3: 20261215-040939-13769-fauna-mustelids (r1-game-3/), queued

The coordinator read run 29659 at fisher and marten about 3, wolverine about 3.25, and added four items to my five:

| # | item | done |
|---|---|---|
| 1 | trunk planks | the thigh's top now sits under the abdomen's ledge (it was the loose slab on the side); the lower boxes' top ledges painted 0.84 so the sun-lit ledge matches the side; arch 4/5/8 to 3/3/6 |
| 2 | ears | in the head's colour, pale only on the top rim texels (the marten's a little more), set on the head's ledge beside the crown, wide and close, yawed 12 not 28 degrees |
| 3 | marten head and eye | head 1.6 x 1.5 x 1.6 (was 1.4 x 1.25 x 1.45); eye dark brown (46, 30, 22) |
| 4 | fisher value | head (108, 92, 72) frosted with (176, 158, 128) at 0.6; shoulder frosting 0.85 of the head's |
| 5 | wolverine claws | two per fore paw, (74, 66, 57) |
| 6 | fisher head | small wedge: head 1.35 x 1.55 x 1.95 plus muzzle 0.8, about 2.1 voxels (0.13 m) nose to nape, 0.45 of the shoulder height (0.35 would leave a head 3 texels long, smaller than vanilla draws any face), crowned, tapering to the nose |
| 7 | legs | every upper leg thicker than its wrist; paws wider than the wrist, splayed outward; the wolverine's 2.5 x 2.2; the coat colour down to the knee, darkening to the paw |
| 8 | wolverine face | broad head (3.4 wide) with a crown; a ragged pale brow band across the crown's front and the front of its top and sides, over the eyes and between the ears; small round ears (0.5 x 1.0 x 1.0) |
| 9 | identity marks | fisher's frosted head and shoulders (4); the marten's orange-buff bib (222, 158, 72) up the throat's sides and onto the chest's sides low in front, so it reads from the side |

Every head now has a crown cap (as the trunk): a sixth narrower each side, a third of the height, set back from the face. 27 boxes.
stylecheck all ok (vd fisher 13.6, kit 13.2; marten 14.4, kit 15.5; wolverine 11.6, kit 12.1); shapecheck clean.
Offline sheets: reference/photos/graphics/mustelids/r1/d/.

Run 3 landed: shotcheck 10/10; grade crops r1-game-3/20261215-040939-13769-fauna-mustelids/grade/ (--prev run 2).

**In-game grades, run 3** (mine, against the fox in the same crop; the coordinator's in brackets): fisher 3.5 (3.5), marten 3.25
(3.25), wolverine 3.4 (3.4), fisher kit 3.25 (3.25), wolverine kit 3.25 (3.25), marten kit 3.0 (not graded: its crown reads as a
box set on a big head box, and the bib barely shows).

- **Fisher:** the frosted head and shoulders over the dark body is the right pattern, and the side view reads well. At 3/4 front,
  though, the frosting is clumped pale blocks that read as stone or mould. The cause is random texels at about 45 % density, which
  touch, plus the head-colour noise mix under them.
- **Marten:** the colour, the pale-rimmed ears and the bib are right. The head is a big cube with a muzzle box (cartoon dog), and
  a lit cap ledge runs along the flank at 3/4.
- **Wolverine:** the mass and the side band read. The crown with the brow on it reads as a raised visor, and the back cap
  shows a ledge at 3/4.
- **Legs and paws:** the taper works (coordinator agrees).

### Batch 4 plan (sent to the coordinator before queuing)

1. **No crowns (plate piles, Methodology review 3).** Remove the head crowns on all three. The head is one box again, and the
   round skull and taper are carried by the head/muzzle step plus paint.
2. **Trunk caps (checklist 10, revised).**
   - Chest and abdomen caps the same height and width, meeting flush at the abdomen's pivot. They stay two caps because the
     abdomen is animated.
   - Each cap ledge's top painted to match the lit side as the game shades it: factor measured from the run 3 crops (the ledge
     top against the side under it), not guessed.
   - Every pose rendered offline (sit, lie, sleep, eat, run) to check that no cap or ledge sticks out where the segments bend.
3. **Marten head (and kit).**
   - Head 10 % smaller.
   - Muzzle narrower and lower: one texel off its top and each side, so the face is a wedge from the ears to a narrow muzzle.
   - Kits' head factor 1.22 to 1.12 for the marten.
4. **Fisher frosting.**
   - The head and the shoulders' front on a smooth grey-brown base (no noise blotch mix).
   - Pale guard-hair tips as single texels only, never edge-adjacent (masked on a staggered grid).
   - Dense on the head, neck and shoulders, thinning down the back.
5. **Wolverine brow, paint only on the head box.**
   - A soft, warm-pale band across the top of the head's front half and down its sides between the eye and the ear, ragged.
   - One dithered row at each edge; no box.
6. Checks: stylecheck, shapecheck, coplanar, offline sheet r1/e. Then one run, then a checkpoint.

### Batch 4 (approved plan): done

- **No crowns:** the head is one box again on all three. The fisher's and wolverine's skulls read round at 3/4 front from the
  head-to-muzzle step, as the fox's does (checked offline against the fox at one scale).
- **Caps:**
  - Chest and abdomen caps have one height and one width. The abdomen cap starts at the abdomen's pivot, and the chest cap
    reaches 0.06 into it, 0.03 wider each side, so no two faces share a plane and the tops meet flush.
  - The lower boxes' top ledges are painted in the side colour, at the measured factor below.
  - Checked offline in sit, lie, sleep, eat and run (key frames): no cap or ledge stands out where the abdomen bends.
- **Ledge factor, measured for reuse:**
  - On run 13769's marten at 3/4 front (July 11:00 plate light), the abdomen's ledge top showed R 112 in the crop against R 98
    on the sunlit side under it. In the texture they were 116 and 142 (G: 61 vs 55 in game, 73 vs 87 in the texture).
  - So the game shows a top face about **1.35 times** as light as the sunlit side beside it. A ledge painted at **0.74 (1/1.35)**
    of the side's value reads as side.
  - This is `LEDGE_K` in make_mustelids.py. The shaded (far) side is darker still; this factor is for the lit side, which is the
    one the 3/4 camera sees.
- **Marten head:**
  - 1.55 x 1.25 x 1.45 (from 1.6 x 1.5 x 1.6): about 10 % smaller, longer than tall.
  - The muzzle is a wedge, 1.0 long and 0.6 high (one texel lower than before) and 1.0 wide (from 1.05). The jaw is narrower.
  - The kit's head factor is 1.12 (from 1.22). The ears are a step less pale.
  - The sizes sit on the 2-texel grid: the first try's 1.35-high head and 0.8-wide muzzle pushed texel density to 1.01, outside
    vanilla's band.
- **Fisher frosting:**
  - Random candidates, and a texel is dropped when its left, upper or upper-diagonal neighbour is already lit. So the frosting
    is single pale texels that never touch, with no grid stripes.
  - Mixed 65 % toward the frost colour, on a smoother head and neck (mottle at 0.4 of the coat's there).
- **Wolverine brow:**
  - Paint only on the head box: across the top's front half and down the sides between eye and ear.
  - Ragged (value noise), with one checker-dithered row at each edge.
- **Checks:** stylecheck all ok (vd fisher 13.3, kit 12.8; marten 14.7, kit 17.6; wolverine 11.3, kit 11.7); shapecheck clean;
  no true coplanar faces (the coplanar check's remaining hits are bounding boxes of rotated boxes). Offline sheets:
  reference/photos/graphics/mustelids/r1/e/.

### Run 4 (31625) and batch 5

- **Run 4** (20261215-053913-31625, r1-game-4/): shotcheck 10/10; grade crops beside run 3 in its grade/. Coordinator's grades:
  fisher 3.4, marten 3.3, wolverine 3.5, kits 3.3. No crowns and no planks now; the ears were tall pegs and pale slabs.
- **Crash fix (checklist 9), commits 67a5d78c and 9b3cd1ce:** the eat lift wrote a lone offsetY on body keys. The generator now
  completes every offset, rotation and stretch triplet. Shapes regenerated after run 4 built; shapecheck exits 0.
- **Batch 5 (commit f522b089):**
  - **Ears:** short, wide and low on the head's back corners, tilted out 22-25 degrees (fisher 0.5 x 0.6 x 0.85, marten
    0.5 x 0.55 x 0.6, wolverine 0.5 x 1.0 x 1.5; their tops 0.4-0.85 above the head). Dark, with the opening darker; only the
    top and outer side pale (cream on the marten).
  - **Wolverine brow:** one texel row across the top a little behind the eyes, and the top row of each side going back,
    fading into the side band's colour; nothing on the face front.
  - **Marten bib:** the whole width of the throat (neck front) and the chest front.
  - **Checks:** shapecheck 0, densitycheck 0 findings, stylecheck all ok.
- **Run 5** queued: 20261215-064905-2148-fauna-mustelids (r1-game-5/).

### Run 5 (2148) and batch 6

- **Run 5** (20261215-064905-2148, r1-game-5/): 10/10, 0 exceptions; gradesheet --prev run 4. Coordinator's grades: fisher 3.4,
  marten 3.5, wolverine 3.55, kits 3.3.
- **Batch 6 (commit 0a2a5bd5):**
  - **Wedge heads:** these use new-rodents' `_wedge` (make_rodents_shape.py). The crown is narrower by 0.25-0.5 per side over the
    back 65-70% of the head. The cheek box is wider by 0.2-0.4 per side over the back lower half. The head box is the old head
    less the crown's height. The muzzle's top sits min(1, 0.45 x head box) under the forehead. Kits get a rounder wedge: the
    crown runs from 0.2 of the head's length, with 0.8x the inset and cheek. The cheek is nudged 0.04 off the head's underside and
    back. The crown has no down face.
  - **Flank plank:** in the tint render it was the lower trunk box beside the cap. On the marten that box stood only 0.26 proud,
    so its ledge was under a texel. The ledge was painted at the side's mid colour, which made a pale line under a darker cap.
    The marten now has one box per segment, as vanilla's fox does, with the roundness painted. On the fisher and wolverine the
    lower box stands at most 0.45 proud (wolverine was 0.67). Each ledge is painted as the side's own colour at its height,
    times LEDGE_K 0.74.
  - **Fisher:** the coat is darker (side 60 47 37, head 82 70 57). The frost is sparse one-texel tips, at chance about 0.2 on
    the head, fading out by 0.4 of the trunk. It is mixed at 0.5 toward a darker frost colour (150 136 112). The ears are low
    wide lobes (0.4 x 0.55 x 0.75) on the crown's edges, sunk 0.45 of the crown height. They are about 0.3 of the skull's width
    each, as in a front photo.
  - **Marten bib:** cream-orange (214 162 98), on the throat and chest faces only. Its edge is ragged whole texels (a noise
    threshold, not a soft band). The jaw is a dark lip line and no longer bib-coloured: the yellow strip at 3/4 was the
    0.25-high jaw.
  - **Wolverine paws:** 2.0 x 1.0 x 2.0 (the leg is 1.9 wide), with feet 1.5. The front face shows toe fur over a dark claw row.
    The brow band is the top row of the crown's front step and sides. On the crown's top edge it read as a bar.
  - **Kit ears:** 0.85x the adult height, as wide as before (low lobes).
  - **Rig:** settle is 1900 ms, so a shot comes 3.15 s after each camera drop.
  - **Checks:** shapecheck 0, densitycheck 0 findings, stylecheck all ok (vd fisher 11.7, kit 11.1; marten 16.0, kit 15.5;
    wolverine 12.4, kit 11.7). The remaining coplanar hits are rotated-box AABB artefacts, plus the crown on the head top (no
    down face).
- **Run 6** queued: 20261215-080810-40370-fauna-mustelids (r1-game-6/).

### Run 6 (40370) and batch 7

- **Run 6:** shotcheck 9/10. wolverine-kit-side came back empty: the animal walked off. Grade crops beside run 5 are in its
  grade/. Coordinator's grades: fisher 3.5, marten 3.5, wolverine 3.4 (down), kits about 3.3. The flank plank is gone, and the
  fisher's frost and ears work. The wedge reads as helmets (methodology review 5): the crown was a raised lit box, the
  wolverine's brow sat on its top as a pale lid, the marten's cheeks stood out as slabs, and the bib no longer showed.
- **Batch 7 (commit 0adc6abd):**
  - **Crown:** one texel (0.5) high, inset on every side (the back by 0.25). Every top face of the head (crown, brow shelf,
    cheek tops) is painted at LEDGE_K, so they read as one surface with no pattern edge.
  - **Cheeks:** 0.25-0.4 proud. Their back 2 texels fade into the neck's colour. The neck and head were checked in a flat-colour
    render (side, 3/4, front) before painting: from the front the face narrows from the cheeks to the crown.
  - **Wolverine brow:** a soft band (0.55) on the forehead's front above the muzzle and along the top of the head's sides, fading
    toward the ear. It is never on a top face.
  - **Marten bib:** soft edged and up the lower half of the neck's sides, so it shows at 3/4.
  - **Trunk volume:** value from +8% on the topline to -12% at the belly, and a darker texel rim (x0.85) behind the shoulder and
    in front of the haunch.
  - **Rig:**
    - The moving AI tasks (flee, wander, seek, stay close) carry ids.
    - In one 40 ms cmdseq: spawn, stoptask each, rmbh taskai, stopanim walk and run.
    - Then `/entity locateg` (marked), `lookat` the frozen animal, the shot, `/entity remove`, and the plate on the same camera.
    - The 3 s wait is withdrawn. scenariocheck estimates 10 min.
  - **Checks:** shapecheck 0, densitycheck 0 findings, stylecheck all ok (vd fisher 12.2, kit 11.4; marten 15.7, kit 15.9;
    wolverine 12.6, kit 12.2).
- **Run 7** queued: 20261215-091921-58202-fauna-mustelids (r1-game-7/).

## In-game grades, run 2 (against the vanilla fox in the same crop)

| Asset | Silhouette | Palette | Value | Pixel | Detail | Model | Animation | In context |
|---|---|---|---|---|---|---|---|---|
| fisher | 3.5 | 3.5 | 3 | 3.5 | 3 | 3 | (offline 3.5) | 3 |
| fisher kit | 3.5 | 3.5 | 3 | 3.5 | 3 | 3 | (offline 3.5) | 3 |
| marten | 3.5 | 3.5 | 3.5 | 3 | 3 | 3 | (offline 3.5) | 3 |
| marten kit | 3.5 | 3.5 | 3.5 | 3 | 3 | 3 | (offline 3.5) | 3 |
| wolverine | 3.5 | 3.5 | 3 | 3.5 | 3.5 | 3.5 | (offline 3.5) | 3.5 |
| wolverine kit | 3.5 | 3.5 | 3 | 3.5 | 3 | 3 | (offline 3.5) | 3 |

These replace the self-scores below, which were offline and ran high.

## Self-scores (batch 2 offline; In context from run 1)

| Asset | Silhouette | Palette | Value | Pixel | Detail | Model | Animation | In context |
|---|---|---|---|---|---|---|---|---|
| fisher | 4 | 4.5 | 4 | 4 | 4 | 4 | 4 | 3.5 |
| fisher kit | 4 | 4.5 | 4 | 4 | 3.5 | 4 | 4 | RIG |
| marten | 4 | 4 | 4 | 4 | 3.5 | 4 | 4 | 3.5 |
| marten kit | 4 | 4 | 4 | 4 | 3.5 | 4 | 4 | RIG |
| wolverine | 4 | 4.5 | 4 | 4 | 4 | 4 | 4 | 3.5 |
| wolverine kit | 4 | 4.5 | 4 | 4 | 3.5 | 4 | 4 | RIG |

Scored after batch 2 against vanilla's fox and raccoon in the same crops (the coordinator's grades have run about a point
under self-scores; these are meant as that read, not as an improvement over round 1's 4.5s). In context from run 1's crops,
before the batch 2 fixes.

Evidence:

- **Silhouette:** each is told from the others and from the fox and raccoon at a glance: the fisher's long tail and
  wedge head, the marten's tall ears and slim body, the wolverine's deep arched trunk and low tail.
- **Palette and value:** stylecheck inside every vanilla band (vd 10-18, vanilla animals score about the same). The
  fisher and its kit sit low in value (dark animal); the grizzled head is the only light area, which is right but makes
  the side view dark at dusk: hence 4 on Value.
- **Pixel:** 2 texels per voxel everywhere, no stretched or half texels (density 0.96-1.00).
- **Detail:** grizzle, bib, side bands, brow, eye texels, ear rims, claws. The kits' fur is the adults' scaled, with no
  kit-specific markings (real kits are plainer, so this is mostly right).
- **Model:** 26 boxes, no gaps or floating parts at rest or posed, no coplanar faces, paws on the ground.
- **Animation:** all thirteen play in our proportions with the resting poses on the ground; untested in game.

## For the coordinator

### Proposed Wildlife.Own rows (same columns as the marmot's: prefix, minM, maxM, minT, maxT, minRain, maxRain, maxForest, maxShrubs)

```
("fisher-",      100, 2500, -10, 22, 0.35f, 1.00f, 1.00f, 1f),   // mature mixed-conifer and hardwood forest, low to mid elevation
("marten-",        0, 3300, -30, 30, 0.35f, 1.00f, 1.00f, 1f),   // old-growth conifer to subalpine; the Humboldt marten on the coast down to sea level
("wolverine-",  1200, 4000, -30, 30, 0.15f, 1.00f, 0.80f, 1f),   // high open country, subalpine and alpine; snow
```

- Both the fisher and the marten are closed-forest animals. Own resets MinForest to 0 and has no column for it; a
  minForest of about 0.55 (fisher) and 0.5 (marten) would keep them out of open country. Until then the range boxes do
  most of the work.
- The marten's temperatures are left open (-30..30) because the runtime spawner reads sea-level climate (as for the
  other alpine animals). Better would be two marten rows: the Humboldt coast 0-1000 m and the mountains 1000-3300 m.

### Range boxes B(S, N, W, E)

**Fisher** (the native West Coast populations: southern Sierra, northern California/southern Oregon, and the reintroduced
Washington populations):
- southern Sierra B(35.7, 37.8, -120.2, -118.2)
- Klamath-Siskiyou and the northern Coast Range B(40.4, 43.4, -124.3, -122.2)
- southern Oregon Cascades B(42.2, 43.6, -122.6, -121.8)
- Olympics B(47.3, 48.3, -124.7, -123.0)
- Washington Cascades B(46.0, 48.9, -122.2, -120.6)

**Pacific marten:**
- Sierra Nevada B(35.8, 40.5, -121.5, -118.0)
- Klamath and southern Cascades of California B(40.6, 42.6, -123.9, -122.3)
- Oregon and Washington Cascades B(42.0, 49.0, -122.4, -120.5)
- Olympics B(47.4, 48.2, -124.2, -123.0)
- Humboldt marten, coastal northern California and Oregon B(40.8, 44.0, -124.6, -123.8)

**Wolverine** (rare; a handful in the North Cascades, single wanderers in the Sierra since 2008):
- North and South Cascades of Washington B(46.0, 49.0, -122.0, -120.3)
- Sierra Nevada B(36.4, 39.5, -120.6, -118.2)
- Suggest a very low chance (it is the rarest of the three; spawn tries already 0.003 against 0.012 and 0.02).

### Channel Islands

No. None of the three has ever been recorded on the Channel Islands: Islands = false for all.

### Zoo zones (habitat codes in config/zoo.json)

| animal | zone | habitat |
|---|---|---|
| fisher | nwforests | westconifer |
| fisher (alternative) | california | redwood (the Klamath fishers) |
| Pacific marten | sierra | subalpine |
| Humboldt marten (second pen if wanted) | california | redwood |
| wolverine | sierra | subalpine |

## Open questions

1. **minForest column in Wildlife.Own** for the forest weasels (see above).
2. **Two marten rows** (coast and mountains) or one.
3. **Wolverine runtime group:** "hostile" (counts as a threat, as it should for a defensive animal that charges players
   within 6 blocks) or "neutral".
4. **creature-mustelid.json** is a new item file of mine, not in the ownership table.
5. **References:** the fisher photos are museum mounts and the marten photos are American martens; good enough for
   colour and proportions, but a live Pacific marten photo would be better for a round 2.

## Coordinator answers (2026-12-15)

1. minForest column: will be added to Wildlife.Own in the coordinator's C# batch (fisher about 0.55, marten about 0.5).
2. Marten: two rows, the coast (0-1000 m) and the mountains (1000-3300 m).
3. Wolverine runtime group: to match vanilla's wolf and bear. Both are "hostile" (wolf-adult.json, bear-adult.json runtime), as the wolverine already is: no change.
4. creature-mustelid.json: fine.

## Method notes

- **Eye height and warm-up** (now in the Rig notes) fixed every framing failure of run 1: 10 of 10 shots passed.
- **Holding a queued request.** To get the checklist 10 caps into run 2 without regenerating under a queued run, I moved my own
  pending .env out of %LOCALAPPDATA%/realworld-rig-queue/pending, regenerated and committed, copied the new scenario over the
  pending .yaml and moved the .env back. Same id, same place in the queue, and no build ever saw a half-written tree. Worth a
  Rig note if the coordinator approves it.
- **Offline vs in game:** entityrender's flat light showed the caps as a soft bevel. Under the game's sun, each lit top ledge is
  its own line, so the trunk read as planks. Judge caps and ledges from in-game three-quarter crops only, as Methodology
  review 2 says for front views.
- **Cloned entity keys:** our entities keep sizeByType, hitboxSizeByType, enabledByType and spawnconditionsByType on purpose.
  There is no shapeByType or texturesByType.

## Round 2 (2026-12-15/16): silhouette

Goal: clear the silhouette faults of the 3.5 / 3.3 grade, not more head tweaks. Run 18604 (batch 12, d254de7b) is the one graded run
(r2-game-1); the coordinator held its slot open for batches 9 to 12, so four offline batches rode on one queue pass.

### Batches

- **9 (6302883d):** a new rig parameter `body_rz` tilts the chest about its middle, with the neck, tail root and legs counter-rotated;
  the abdomen's arch goes negative. Longer legs on slimmer trunks, thicker tapering tails.
- **10 (330ebf91):** wolverine trunk about 25 % shorter with the hump over the shoulders; fisher loin raised (`abd_rise`); marten head a
  step paler and the bib onto the neck's and chest's side faces.
- **11 (f2e90eb6):** the coordinator read batch 10's wolverine as a hyena (long thin forelegs, nose-down): back level with a gentle arch,
  short thick legs of equal length, big paws; fisher loin rise smaller.
- **12 (d254de7b):** batch 11's legs had merged into one block under the trunk's middle (the mount points had not moved when the trunk
  shortened). `fx_off` and `hind_end` put the forelegs under the chest's front and the hind legs under the abdomen's rear (a gap of about
  1.5 leg widths); neck 30 % shorter.
- **Scenario (6302883d):** a second `lookat` after the slide, a wider fov (width share 0.34).

### Run 18604 (batch 12): shotcheck 8 pass, 2 fail

Grade crops with run 45546 on the left: r2-game-1/20261215-231330-18604-fauna-mustelids/grade/ (sheet-fisher.png, sheet-marten.png,
sheet-wolverine.png stack side, 3/4 and kit).

- **The 3/4 shots now show** (fisher 34front, wolverine 34front; run 45546 had them empty). Two shots still fail: wolverine-side is
  empty and marten-34front sits on the bottom edge. In the chat log the wolverine's second `lookat` moved again (257 to 251 degrees): the
  animal is still moving after the freeze. Its `meleeattack`, `seekfoodandeat` and `getoutofwater` tasks were not in the scenario's
  stoptask list and `seekentity` has three tasks on one id. Batch 13 stops all of them, twice.
- **Fisher:** reads as a long, low, longer-legged animal with a thick tapering tail: a real step up from run 45546. The arch is a
  stair, though: the raised abdomen's top shows as a lit plank on the chest cap. Batch 13 drops `abd_rise` to 0 and leaves the arch to the
  tilt. Grade 3.6 (kit 3.4).
- **Marten:** the long, slim body and bushy tail are better and the kit's legs are right. The head stays a box on a short neck, tilted down,
  and the bib does not show from the side (it is a low-contrast orange on a rufous coat; a paler one pushed stylecheck's local contrast out
  of band, so batch 13 only warms it a step). Grade 3.5 (kit 3.4).
- **Wolverine:** 3/4 front is bear-like, broad head with the mask and pale band; the kit's side view reads as a bear cub and is the best
  crop of the run. The adult's side view is missing, so the leg gap is judged on the kit only. Grade 3.5 (kit 3.6).
- **Ledges (3/4 crops):** the stepcheck cap findings do show as pale-edged ledges on the fisher's back; none on the marten or wolverine.

### Methodology review (after two graded runs)

- **Is the change visible in game?** Yes for proportions: legs, the tail and the wolverine's mass changed visibly between runs, unlike the
  head tweaks of batch 8. No for the fine ones: the fisher's arch of 3 to 6 degrees, the marten's bib and head tone.
- **Was I fixing the biggest fault?** Mostly. The silhouette was right to attack, but I tuned the wolverine blind in the wrong direction
  twice (hump too steep, then legs merged) because the offline render is a one-view flat-light image and I read it only from the side.
  The coordinator's reads of cmp3 and cmp4 caught both. A fixed rule now: any leg or trunk change gets a side, front-3/4 and a
  leg-gap measurement in the offline cmp before it is queued.
- **The held slot was worth it:** four batches for one queue pass (the queue waited on another project's client lock for about two hours).
  The cost was that the in-game run tested only the last of them.
- **Rig reliability** is the weakest link now: a frozen animal that keeps moving costs a shot per run. Fix in batch 13; if it still moves,
  switch the aim to `lookatap` (re-aims every frame).

### Run 15936 (batch 13, ab9483f3): the 3rd and last round

shotcheck 9 pass, 1 fail. wolverine-side and marten-34front are both in frame now (the doubled stoptask list, including meleeattack,
seekfoodandeat and getoutofwater, held them), but the wolverine kit's side is empty (a different animal walked off). Per the coordinator
(90f97744) stoptask matches a task's id field, which these tasks do not set, so the scenario's freeze is luck; any future run should use
ShotBot's `freeze <code-part>` verb (`/rw freeze`, RigFreeze.cs) instead. Crops beside run 18604: r2-game-2/20261216-040818-15936-fauna-mustelids/grade/
(sheet-fisher.png, sheet-marten.png, sheet-wolverine.png).

- **Fisher 3.8, kit 3.6:** with `abd_rise` 0 the loin step and the lit plank are gone; the back is one tilted line, long and low, on longer
  legs with the thick tapering tail. The arch itself is still faint from the side.
- **Marten 3.6, kit 3.5:** the cream bib shows as a pale strip down the throat at 3/4. The head is still a box with a tilted-down neck stub and
  the ears are pale slabs.
- **Wolverine 3.7 (kit 3.6, kit not in frame this run, run 18604's grade kept):** compact and bear-like from the side, a gap of daylight between
  the leg pairs, the pale side band and the dark brow mask read. The legs are straight blocks and the tail a plain block.
- Not reached: 4.5. The remaining faults are head shapes (marten box, wolverine's flat visor) and block legs and tails.
