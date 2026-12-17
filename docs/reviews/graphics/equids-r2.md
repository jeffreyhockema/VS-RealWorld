# Graphics push: equids, round 2 (the horse, deep pass)

Owner: qa-horse (fauna push, docs/reviews/graphics/FAUNA-2026-12-14.md). Round 1 (equids-r1.md) closed the family at 4.5 on
equids-12/14. This round holds our horse to a higher bar: the best horse in Vintage Story that still reads as vanilla art.
Our horse is the only horse the mod spawns. Since 2026-12-15 (the user's decision) no other horse mod is accommodated:
Equus and the other horse mods appear here only as visual benchmarks (compare only, never copy). The burro is in scope
only to keep it intact.

Reference material (untracked, under reference/):

- Photos: reference/photos/graphics/horse/photos/ holds 23 Commons photos of feral and mustang-type horses (Steens, Kiger,
  Riddle, eastern Oregon and Nevada herds; BLM public domain, plus CC BY / BY-SA). They cover side, walk, trot, canter,
  gallop, grazing, front, 3/4 front, 3/4 rear, heads, a foal, a ridden mustang, and the coats bay, black, chestnut, dun,
  grey, palomino, buckskin and roan. File, title, page, author and licence for each are in sources.txt. Round 1's
  side-on set is in ../../mammals/horse-ref/.
- Other horse mods: reference/mods/ (equusferus 1.0.6, equus 1.4.0, feverstonehorses 2.4.2, equusdestrier 1.1.5, plus
  genelib 3.2.1 and jaunt 3.4.0), with ModDB screenshots in reference/photos/graphics/horse/mods/ (30 pictures plus
  contact-mods.jpg) and sources.txt. These are for comparison only. Nothing from them is copied into our shapes,
  textures or animations.
- Offline renders: reference/photos/graphics/horse/r2/ (entityrender.py at each mod's entity size, 150 px per block).
  off-compare-adults.png shows side, 3/4, front and rear. off-gaits.png shows walk, trot and eat frames, and
  off-eat-elk-vs-ours.png isolates the eat pose. grid-*.png are side views with a measuring grid.

## Ratio table: real vs ours vs the other mods

Ratios are fractions of the withers' height (WH). Real values are measured on photos 01 (Steens stallion), 02 (Kiger
mare), 07 (black) and round 1's four side-on photos (median). Ours is the bay stallion. The mods are measured on the
offline side views (grid-*.png, 300 px per block in the grid's numbers). Values marked "about" are read by eye to within
about 0.02-0.03.

| Measure | Real | Ours (bay stallion) | Equus 2.0 (equusferus) | Equus legacy | Feverstone quarter | Equus destrier |
|---|---|---|---|---|---|---|
| Withers height, blocks (= m) | 1.37-1.55 (BLM mustang, Kiger) | 1.75 (mare 1.66) | 1.75 | 1.75 | 1.75 | 1.88 |
| Chest depth | 0.47-0.49 | 0.48 | 0.48 | 0.41 | 0.41 | 0.48 |
| Leg (elbow to ground) | 0.51-0.53 | 0.52 | 0.52 | 0.59 | 0.59 | 0.52 |
| Body length (shoulder point to buttock) | 1.0-1.08 | 1.01 | 1.04 | 1.03 | 1.28 | 1.04 |
| Barrel width (front view) | about 0.35-0.40 | **0.31** | 0.36 | 0.36 | 0.41 | 0.34 |
| Head length (poll to muzzle) | 0.41-0.45 | 0.39-0.41 | 0.46 | 0.39 | 0.40 | 0.42 |
| Head depth at the cheek | about 0.22 (photo 16) | **about 0.16** | about 0.24 | about 0.20 | about 0.17 | about 0.25 |
| Neck top line (withers to poll) | 0.57 | 0.60 | 0.64 | about 0.6 | 0.56 | about 0.6 |
| Neck angle above level, standing | about 30° (10-39°) | 35-37° | about 18° | about 25° | about 24° | about 25° |
| Neck depth at base / chest depth | 0.6-0.8 (photo 07: 0.8) | 0.76 | about 0.9 | about 0.8 | about 0.75 | about 0.9 |
| Forearm width (side) | about 0.09 | **about 0.06** | about 0.12 | about 0.10 | about 0.09 | about 0.12 |
| Hoof height | about 0.06-0.07 | 0.06 | about 0.10 | about 0.06 | about 0.06 | about 0.10 |
| Tail length (dock to tip) | about 0.83 (to the fetlocks) | **about 0.55 (to the hocks)** | about 0.63 | about 0.67 | about 0.60 | about 0.62 |
| Tail width (side) | about 0.13 | **0.06-0.08** | about 0.21 | about 0.12 | about 0.10 | about 0.20 |
| Mane | thick, 0.08-0.12 deep, falls to one side; forelock | **a thin crest strip, about 0.04, no fall** | thick upright crest (Przewalski-type), about 0.07 | upright strip in spiky blocks | layered, falls to one side (many boxes) | thick, falls to one side |
| Faced boxes | (vanilla elk 54) | 54 | 92 | 50 | 284 | 86 |

Foal (photo 02, a few months old): chest 0.43, leg 0.57, head 0.39, and its WH is about 0.83 of the mare's. Round 1's
foal shape follows this.

What the table says:

- Our skeleton (chest, leg, body, neck top) is on the photos, within 0.03, and better than Feverstone's and legacy
  Equus's. We do not need to redo the conformation from round 1.
- Ours falls short in mass and hair: the narrowest barrel (0.31 against 0.35-0.40), the shallowest head (0.16 against
  0.22), thin forearms and cannons (0.06), the shortest and thinnest tail (half the real length, under half the width),
  and a mane that is only a strip. Together these are why ours reads as a deer or llama beside the mods and the photos.
- The neck rises more steeply than any mod's, and steeper than a relaxed mustang's (photo 07 is almost level).
- Size: everyone, ours included, stands 1.75 m, about 15-25 % above a real mustang. Vanilla does the same for big animals
  (the elk female stands 1.66 m). A 1.55-1.6 m horse at size 1.0 would be truer to life; see the open questions.

## Mod comparison (offline at the same scale and light; in game below)

| | Ours | Equus 2.0 / destrier (Shintharo12) | Equus legacy | Feverstone (Ahrondus) |
|---|---|---|---|---|
| Silhouette | Correct ratios, but thin everywhere: a narrow barrel, a thin neck, pencil legs. From the side it reads deer or llama. | Stocky Przewalski or Iberian type, deep everywhere. Reads "horse" at once, if a heavy one. | Equus 2.0's ancestor: boxier, with long legs and a shallow chest. | Long and slim, with a long barrel (1.28). Reads as a thoroughbred, but long in the back. |
| Head | Small, with a boxy wedge. It angles down 40° and is shallow at the jaw, so the muzzle reads like a deer's. | Large and deep, with a dark muzzle box, a big jowl and a dished face. The strongest "horse" cue in all the mods. | A square head with a black muzzle box. | Fine and tapered, the best-shaped head, but it needs many boxes. |
| Neck set | Steep (35-37°) and thin. The base is deep (round 1), but the crest is thin. | Low (about 18°) and very deep. Crest and mane form one mass. | Moderate. | Long and arched. |
| Legs and hooves | Thin, with small hooves. The pasterns are right. | Thick forearms and gaskins, big dark hooves. Clearly horse, if oversized. | Thick, with dark stockings. | Fine, with hocks and fetlocks modelled. |
| Mane and tail | A crest strip, and a thin tail to the hocks. The weakest part of ours. | A thick upright mane. The tail is a wide fan of 3-4 tapered boxes in staggered lengths. | A spiky upright mane and a long straight tail. | A many-box flowing mane, and a tail that hangs straight. |
| Coat painting | Vanilla-like grain with value shading, and dark points on the bays. Muddy and low-contrast at a distance (vd 12-17). | Flat colour with large, clear value planes (lighter belly and shoulder panels) and dark points. Reads clean at a distance. | Flat orange, little shading. | Very dark, with little value structure (the quarter in this skin). |
| Gaits | The elk's. The walk and trot prance, with high stiff heads, and the hind legs sweep far back. **Eat is broken: the head folds back on the neck and drives into the ground.** | Written for a horse. The walk has a nodding head, the trot is diagonal, and eat is a clean long neck to the grass. | Its own, plausible. | Its own; not checked frame by frame. |
| Riding | The vanilla elk's tack and seat (Rider on Midsection). Works and fits. | Its own tack set (jaunt for gaits). | jaunt | Its own saddle and tack. |
| Boxes | 54 (like the elk) | 92 / 86 | 50 | 284 |

Ideas to match in our own way (no copying: our own boxes, our own painting, our own keyframes):

1. **Tail**: a full tail to near the fetlocks, about 0.8 WH long and 0.12-0.15 wide. Use 3 tapered boxes in staggered
   lengths, with a darker core and lighter strand edges painted in. It should hang from a dock box set below the croup.
2. **Mane**: a mane deep enough to read (0.08-0.10). Falling to one side on the mare and the foal; the stallion's thicker
   and taller. Add a forelock box between the ears. 2-3 boxes along the neck, not dozens.
3. **Head**: deeper at the cheek (about 0.22) with a rounded jowl box and a distinct darker muzzle. Lift the nose to a
   45-50° face line, standing, instead of the current steep drop.
4. **Mass**: barrel width 0.36-0.38; forearm and gaskin 0.09-0.10; hooves a touch larger and darker, but nowhere near
   Equus's.
5. **Neck**: lower the standing neck to about 25-30° and thicken the crest, so that the mane, crest and neck read as one
   mass.
6. **Coat**: keep our vanilla grain (stylecheck holds it in the vanilla bands, which none of the mods attempt), but add
   two broad value planes, lighter on the shoulder and belly and darker on the back and points. This gives the clean
   read at a distance that Equus has.
7. **Animations**: our own horse keyframes for idle, walk (a 4-beat walk with a head nod), trot (diagonal pairs, a level
   head), canter and run, eat (a straight long neck to the ground), and turn. Above all, a working eat.

## Step 5: Equus coexistence (retired 2026-12-15)

**Superseded.** The user dropped Equus support on 2026-12-15. The coordinator removed the ModFauna rows and domains and
the Wildlife step-aside, so our horse always spawns and no horse mod is accommodated. equus-check.yaml is retired and
is not queued again. The gaps below are out of scope; the section is kept as history.

- Code read (Wildlife.cs OwnAnimals; AssetPackSystem NoOwnSpawnsOutsideRealWorld; ModFauna):
  - Without any horse mod, our horse spawns in Real World worlds only. Vanilla worlds get no spawns from us.
  - When the mod `equusferus` (Equus: Wild Horses 2.0) is loaded, horse-* gets Runtime Chance 0, MaxQuantity 0 and
    Worldgen tries 0, and equusferus wildhorse-* is let into our feral horse's range.
- In game: the coordinator's run 20261214-224830-17547-equus-check passed (exit 0, 32 steps, no exceptions). Equus's
  wild horse was let in.
- **Gaps (coordinator's: C#):**
  1. The legacy mod `equus` ([Legacy] Equus: Wild Horses 1.4.0, 174k downloads, more than 2.0's 58k) is not in
     ModFauna or OwnAnimals. With legacy Equus alone, our horse does not step aside and legacy Equus's horses are not
     ranged, so both spawn.
  2. `/rw wildlife` still lists our horse-* climate lines when Equus is installed, so it looks as if ours still spawns.
     This is cosmetic: chance and tries are not shown.
  3. Feverstone's Horses (111k downloads) and Equus: Medieval Horses (destrier) are breeds for tamed or medieval play,
     not West Coast ferals. They need no switch, but the coordinator may want to note that ours and theirs coexist.
  4. Whether the zoo shows Equus's horse in place of ours is zoo.json, the coordinator's.

## In game: run 20261214-231146-27990 (r2-game-1)

- Scenario: tools/clientrig/scenarios/fauna-equids-r2-mods.yaml, generated by tools/assets/fauna/make_equid_scenario.py.
  It uses the plate pattern on open plots, July 11:00, and a dusk block at 19:30.
- The run: exit 0, 703 steps, 24 minutes, lane 1.
- Shots: reference/photos/graphics/horse/r2-game-1/20261214-231146-27990-fauna-equids-r2-mods/. Crops are in grade/
  (gradesheet). The review sheets are sheet-r2-A.png (elk, the bay stallion in four views, dusk), sheet-r2-B.png (grey,
  black, chestnut, palomino) and sheet-r2-C.png (tamed dun, dun, foal).
- shotcheck: 13 PASS, 17 FAIL.
  - **None of the other mods' horses spawned** (15 FAILs, "no change from the plate"). The rig copies only mod folders
    that hold a modinfo.json, and the mods dir had the zips, so only realworld and realworldassets were loaded. The
    `/entity spawnat` of an unknown code replies "ok", so nothing flagged it.
  - The dun side and the foal walked out of frame between the spawn and the AI removal (2 FAILs).
  - The "front" pose of the bay passed shotcheck, but the horse had turned side-on, so it is not a front view.
- Retry queued: **20261215-002712-1142-fauna-equids-r2-mods**, output reference/photos/graphics/horse/r2-game-2.
  - The mods are unpacked as folders this time.
  - The spawn and the AI removal go in one cmdseq step, 100 ms apart.
  - The foal camera is at 7 blocks.
  - The shots are our bay (four views), the dun, the foal, all mod horses, and dusk for both.

### Grades: ours in game (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx), weakest first

| Asset | Grades | Mean |
|---|---|---|
| Foal (bay) | 2.5 / 3.5 / 3 / 4 / 2 / 2.5 / 2.5 / 3 | 2.9 |
| Adult horse, every coat (bay stallion shown) | 3 / 4 / 3 / 4 / 3 / 3 / 2.5 / 3.5 | 3.25 |
| Tamed and semi-tamed | as the adult | 3.25 |
| Dusk (19:30) | the bay reads as one dark brown mass, with no hard faults; 19:30 is a little too dark (qa-burro: use 18:30) | - |

Round 1's 4.5 came from far side shots. The closer, steeper plate cameras show the same faults qa-burro found on the
burro.

Evidence, weakest line first:

- **Animation 2.5.** The elk's walk and trot read as a deer: a high stiff head, prancing legs, and hind legs swept far
  back (off-gaits.png). **Eat is broken**: the head folds back onto the neck and drives into the ground
  (off-eat-elk-vs-ours.png). The elk's keyframes add to our changed rest rotations (neck_rot, the wedge head's -40 tilt).
  The elk's own eat is fine. In game every shot is frozen mid-stride or at idle.
- **Craft 3.** From the plate cameras (25-30° above):
  - The barrel is a flat-topped shoebox with hard corners (sheet A 34front and front; sheet B grey 34front and black
    34front).
  - The shoulder and haunch slabs show as thin plates at the barrel's edge (grey side, palomino 34front).
  - The head is stacked slabs: the face plate, the wedge and the jaw step (grey 34front). The chestnut's blaze is a
    white plate on the face front.
  - The tail is a thin strip and the mane a crest line. The legs are pencil-thin for the body.
- **Silhouette 3.** From the side at a distance it is a horse, but a thin-necked, narrow one. From any raised angle it
  reads as a llama or deer: a box body, a thin tube neck and a small box head. The elk beside it (sheet A) looks more
  solid and more like an animal.
- **Detail 3.** The coats are right (bay points, dun stripe and dark legs, the palomino's flaxen mane, the black's dark
  points), but the hair that carries a horse's identity is missing: a full tail and a mane that falls. The **dun's
  dorsal stripe** reads as a black strap the full length of the back (sheet C dun side and rear), as qa-burro found on
  the burro.
- **Value 3.** The top faces are flat and light, the sides large flat fields, and there is little form shading (no
  shoulder or hip modelling at the plate distance). Below the belly line the coat goes dark to the hooves, which reads
  well.
- **In context 3.5.** It sits in the sand plot without a palette clash. Beside the vanilla elk it looks thinner and more
  box-like.
- **Palette 4.** stylecheck has one number outside the bands (black-baby flat 0.49). The chestnut's saturation (0.60) is
  the highest; the in-game red stays plausible.
- **Pixel 4.** Two texels per voxel like the elk, a hand-pixelled grain and no photo noise.
- **Foal.** The 3/4 front reads as a dog or deer pup, like the burro foals. Long thin bent legs, a small head and a box
  body. It has none of a foal's identity: the big head, a short brush mane and tail, and a fluffy coat.

### Grades: the other mods (offline and ModDB screenshots; in game pending run 1142)

| Mod | Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx (by our rubric) | Note |
|---|---|---|
| Equus 2.0 (equusferus) | 4.5 / 4 / 4 / 3.5 / 4 / 4 / 4.5 / 4 | The best horse read in VS today. Stocky, with flat colour fields; its own gaits and eat. |
| Equus: Medieval Horses | 4.5 / 4 / 4 / 3.5 / 4 / 4 / 4.5 / 4 | The same family, heavier. |
| Feverstone's Horses | 3.5 / 3.5 / 2.5 / 3.5 / 4 / 3 / n.g. / 3.5 | A fine head and a flowing mane, but long in the back, very dark, and 284 boxes (5x vanilla's). |
| Equus legacy | 3.5 / 3 / 3 / 3.5 / 3 / 3.5 / 4 / 3.5 | Boxy, with an orange flat coat and a spiky mane. |

The bar to beat is Equus 2.0. A dedicated rig with our proportions (truer to a mustang than Equus's draft-pony build),
our vanilla-grain coats, a full tail and mane and horse keyframes can beat it on Silhouette, Palette and Detail, and match
it on Animation.

## Fix plan: a dedicated horse rig (proposal)

Round 1 spent 14 batches pulling the elk toward a horse. The skeleton ratios are now right, but the patch stack fights the
elk rig at every step. rigid_trunk, damp_sway, cap_fold, tuck, hide_slabs, seal and the re-based neck each undo one way
the elk's keyframes break on a horse-shaped body. The remaining faults are the kind patches cannot reach:

- The elk's gaits are a deer's, and the eat pose is broken: the keyframes add to rest rotations they were never written
  for.
- The mass is missing (barrel, head depth, forearms) because every elk box we widen changes where its children and its
  keyframes land.

**Proposal: our own horse shape and our own keyframes**, built in world space by a generator (make_equid_rig.py), with
the elk's element names kept where the game or the tack needs them.

- **Prototype (scratch, offline, 52 faced boxes against the elk's 54).** reference/photos/graphics/horse/r2/
  proto-dedicated-v1-compare.png shows ours today, the prototype and Equus 2.0 in four views, all painted by our own
  coat painter, unchanged.
  - The prototype has a barrel width of 0.37 WH and a deeper head with a jowl.
  - The tail falls to 0.75 WH, the mane has a crest strip and a fall, and there is a forelock.
  - The thigh and stifle show below the flank, and the forearm and gaskin have real width.
  - proto-dedicated-v1-gaits.png shows a first procedural 4-beat walk and diagonal trot on it. The joints have their
    pivots at the elbow, knee, fetlock, stifle and hock, so the legs fold where a horse's do.
- **What must keep working:**
  - The entity codes and every form: wild, foal, semi-tamed, tamed.
  - Taming, mounting and the Rider and Rider2 seats on Midsection.
  - The gaits (walk, trot, canter, sprint/run, swim, jump, walkback).
  - Foals growing up.
- **Tack (a constraint the prototype found):** vanilla's elk tack hangs by stepParentName on Chest, Hump, Midsection, Rear
  and Head. Its boxes are offset from those elements' `from` corners, and the storage elements (LeftFrontStorage,
  PotParentL/R, CrockParentL/R, PillionParent, BedrollParent, LANTERNPARENT) also have to exist.
  - tackfit-elk-ours-proto.png draws the saddle, blanket, bridle and saddlebags on the elk, on ours today and on the
    prototype. Ours carries them about right. On the prototype the girth sinks into the wider barrel and the bridle
    floats off the head.
  - Design rule for the real rig: each tack host (Chest, Hump, Midsection, Rear, Head) is a faceless frame element. It is
    posed so that its `from` corner and its turn sit against our body's surface exactly as the elk's sit against the
    elk's. The visible boxes are its children, under their own names. The tack then lands on our surfaces whatever our
    proportions are. The storage elements and attachment points are placed the same way. The coat painter's landmarks
    move to the visible names (a small change in make_equid.py).
  - A tack-fit render (tackfit.py, offline) is part of every batch.
- **Animations, all ours:** idle (weight shift, tail swish, ear flicks), walk, walkback, trot, canter, run/gallop, jump,
  swim, turn-left/right, eat (a straight neck to the grass), sleep, sit (lying down), hurt, die, dead and the wounded
  set, and roar (head toss) for the sounds' trigger.
  - Every code the entity jsons and the rideable gaits reference gets a keyframed animation, Gallop and Stot included.
  - Rider animations stay vanilla's rideelk-*.
- **Burro: one parametric equid rig.** The rig is built as one generator with a horse parameter set and a burro parameter
  set (and a foal set for each), so both get every fix and only one base is maintained. qa-burro's round-2 list
  (burro-r2.md, adults 3.3, foals 3.0; relayed by the coordinator) maps onto the burro set:
  - Shape items, built in by the burro parameters:
    - the tail dock to the hock with a dark tuft;
    - cannons 1.35x thicker, with round hooves;
    - a neck that is shorter and deeper (head/neck 1.0), with the head carried 10° higher;
    - an upright mane strip;
    - ears 2 voxels wide;
    - a bevelled chest, a rounded croup, and a body 5-10 % shorter;
    - the muzzle as the head's own tapered tip, not a slab;
    - the barrel no longer a shoebox;
    - foals with a blunt square muzzle, a big head and thick legs.
  - Paint items: the belly pale on the lower 15 % only, as a smooth ramp; the stripe and cross 15-25 % darker and one
    texel wide; the coat colour down to the knee; the ears' cream inside, dark rim and black tip; brown at (78,62,52) and
    grey at (120,110,98); the shaggy foal coat.
  - The paint items do not depend on the rig. They go in with the horse's first fix batch on the current burro, so the
    burro improves before the rig lands.
- **Foal:** the same generator at foal proportions (photo 02: chest 0.43, leg 0.57, head 0.39, 0.83 of the mare's WH).
- **Order:**
  1. The rig, tack-fit and offline views.
  2. Idle, walk, trot and eat, then one rig run.
  3. Canter, run, jump, swim, turns, then one rig run.
  4. Lie-down, hurt, die and wounded; foal; semi-tamed and tamed checks; then one rig run.
  5. Coat polish (value planes), then one rig run.

**Patch alternative (if a new rig is not wanted).** Re-base the elk's eat keyframes onto our rest rotations, which fixes
the broken graze. Then widen the barrel and forearms, deepen the head, and build a full tail and a falling mane as new
boxes on the elk rig. This is cheaper. It leaves the elk's deer gaits, and every widening risks the joint and plate faults
round 1 fought.

## Open questions for the coordinator

1. Dedicated rig (recommended) or the patch alternative?
2. Size: ours stands 1.66 m (mare) to 1.77 m (stallion). Real mustangs stand 1.37-1.55 m, and the vanilla elk 1.66 m.
   Keep it as now, which also keeps the rider's height and the hitbox, or go down to about 1.55-1.6 m?
3. (Closed 2026-12-15: Equus support was dropped, so legacy Equus needs no handling; see step 5.)
4. The ridden pose cannot be shot by the rig (it cannot mount). Tack fit is checked offline, unless ShotBot can spawn a
   saddled tamed horse.
5. Rig (yours or whoever owns rig.py):
   - REALWORLD_RIG_MODS silently skips zips. Only folders with a modinfo.json are copied.
   - `/entity spawnat` of an unknown entity code replies "ok", so a missing mod shows up only as empty shots.
   - A check that the scenario's entity codes exist (or an `expect_mod:` step) would have caught run 27990.

## Method notes (checkpoint 1)

- **Worked:**
  - Offline side-by-side renders of ours, the mods and a photo at one scale, with a measuring grid. They gave the ratio
    table and the clearest picture of what is missing (mass, hair, gaits) in an hour, before any rig time.
  - Rendering the mods' gaits offline (entityrender --anim) found the broken eat pose, which no in-game still would show.
  - A scratch prototype of the dedicated rig (about 2 hours, offline). It turned the proposal into pictures, and it found
    the tack-fit constraint early (tackfit.py).
- **Wasted time:**
  - Commons downloads. Rate limits and silent empty query results cost about an hour. Next time: one gentle list query
    per term with a retry, then download from the list.
  - The mods run lost 24 rig minutes because the mods dir held zips. A 1-minute look at rig.py's prepare_mods would have
    caught it.
  - Waiting on the shared queue (about 50 minutes before the run started).
- **Would change:**
  - Check that every scenario's entity codes load before queueing (a dry check against the mods' assets).
  - Use cmdseq for every spawn and AI removal from the start.
  - Move the dusk block to 18:30.
  - Keep mods-comparison runs separate and small, so ours can be re-shot without re-shooting the mods.

## Batch 1: the dedicated rig, size, burro paint (commit 77b9ce08)

Coordinator verdict on checkpoint 1: the dedicated parametric rig is approved, with a rig run after each step. The size
goes down to about 1.55 m. The burro paint items are done on the current burro in this batch.

### What changed

- **Rig** (tools/assets/fauna/make_equid_rig.py; parameter set HORSE, the burro set comes after the horse is accepted):
  - Body: a rear block with a rounded croup, the barrel, a belly box 9.8 wide (barrel 0.36 WH, was 0.31), the chest, a
    withers ridge and a breast.
  - Neck in two tapering boxes with a two-part mane. A head joint at the poll carries the skull, cheek, nose and jaw (a
    tapered head, not one box), the forelock, ears and eyes.
  - Fore leg: a thin shoulder-blade slab, upper arm, forearm, knee, cannon, pastern and hoof, jointed at the elbow and
    knee.
  - Hind leg: thigh, gaskin, hock, cannon, pastern and hoof, jointed at the hip, stifle and hock. The tail is in three
    parts.
  - About 52 faced boxes; the vanilla elk has 54.
  - The coat painter is unchanged: its landmark names map onto the rig's (ROLE in make_equid.py).
- **Tack**:
  - Every vanilla elk tack parent (Rear, Midsection, Chest, Hump, Head, the storage, pot, crock, lantern and pillion
    parents) is a faceless frame on the rig. The elk's attachment points are copied in.
  - The trunk frames are moved so that the elk's back lands on our withers. The head frame is turned 38° and moved poll
    to poll.
  - Offline check (tackfit.py, reference/photos/graphics/horse/r2/b1/tackfit-final.png, with vanilla's elk in
    tackfit-elk-vanilla.png):
    - The saddle, blanket, straps and saddlebags sit on the back and haunches as they do on the elk.
    - The headstall sits on the head.
    - The reins rise behind the poll, because our neck is longer and higher than the elk's. This is a known blemish; the
      ridden shot will show how much it matters.
    - The square over the back is the blanket's MidTop element: the tool draws it on the vanilla elk too.
- **Animations** (make_equid_anim.py): every code the entity uses is written from gait tables, not taken from the elk:
  - walk: a lateral four-beat, stance 0.62;
  - trot: diagonal pairs;
  - canter and gallop, with body rock and head nod;
  - jump, stot, swim, turns;
  - eat: the head goes to the ground by FK search, with the muzzle 0.5 vox over the ground and 20 vox ahead;
  - lie, sleep and sit: folded legs, the tail laid behind;
  - die and dead: on the side, with the legs out and bent at the knee;
  - the wounded set.
  - Checked offline in side and 3/4 views (r2/b1 renders). In game, a frozen plate shows only the rest and idle pose; the
    gait checks in game come with the gait batch.
- **Size**:
  - Entity size 0.92 for the stallion and 0.88 for the mare, so the withers stand at 1.58 m and 1.51 m (about 1.55 m).
    It was 1.77 m and 1.66 m.
  - Hitbox height 1.76 → 1.55, eye height 2.06 → 1.88 (the wild, semi-tamed and tamed horse).
  - **Seat:**
    - The Rider attachment point is on the back at 26.2 vox, which puts the seat at 1.51 m on the stallion and 1.44 m
      on the mare. The vanilla elk's is 23.5 vox, 1.54/1.40 m at its sizes.
    - riderOffset stays at the elk's -0.55. The rider therefore sits as high as on an elk.
- **Burro paint** (burro-r2.md items 1, 2, 4 paint part, 6 and 7; the shape items 3, 4, 5, 8 and 9 wait for the burro's
  move to the rig):
  - The pale belly is only a thin lower hem (the lowest 20 %), ramped.
  - The stripe is 1 texel wide and 20-25 % darker, and is gone from the neck. The cross is shorter.
  - The legs keep the coat colour to the knee, then darken.
  - Ears have a cream inner face, a dark rim and a black tip.
  - Brown is (80,65,55), less red; grey is warmed to (120,110,98).
  - Foals get a light wavy grain.
- Dun horse: the stripe is lighter (104,80,54); it read as a black line.

### Rig ratios (bay stallion, rest pose, fractions of WH)

| Measure | Real | Before (r2-game-1) | Batch 1 |
|---|---|---|---|
| Withers height, m | 1.37-1.55 | 1.75 | 1.58 (mare 1.51) |
| Chest depth | 0.47-0.49 | 0.48 | 0.47 |
| Leg (elbow to ground) | 0.51-0.53 | 0.52 | 0.53 |
| Body length | 1.0-1.08 | 1.01 | 1.08 |
| Barrel width | about 0.35-0.40 | 0.31 | 0.36 |
| Head length (poll to muzzle) | 0.41-0.45 | 0.39-0.41 | 0.47 (a little long) |
| Neck top line (withers peak to poll) | 0.57 | 0.60 | about 0.6-0.65 (long side) |
| Neck angle, standing | about 30° | 35-37° | 32° |
| Face angle below level | about 45-60° | | 58° |

### Checks

- validate.py: no equid problems. Its 30 problems are all felinae lang keys (another agent's).
- assetcheck.py: every equid texture is referenced. Its two orphans are felinae's.
- Colour maps: 40 of 40; none added.
- stylecheck entity (horse, burro):
  - Every equid is inside vanilla's bands except black-baby (flat 0.49, band max 0.48). That foal texture is not
    changed this batch; the foals are a later batch.
  - vd: adults 13.5-17.5, foals 11.9-15.4, burros 6.6-11.4.

## Crash fix and run 20261215-022310-47541 (r2-b2: batches 1-3 and the mods, one run)

- **Crash (run 1142):**
  - Every animation of the rig shape had a key at frame == quantityframes. The client refuses that and crashed at the
    first spawn ("Invalid animation 'idle'").
  - Fixed in 3cc9144e. Loops now end one key short and wrap to frame 0, as vanilla's elk does. Played-once animations
    end at quantityframes - 1.
  - `anim()` asserts it.
  - Horse and burro, adult and foal shapes: 102 animations, 0 bad.
- **Run 47541:**
  - exit 0, 23 minutes, 79 shots, no crash.
  - shotcheck: 33 pass, 5 fail, 3 no plate (the tack shots).
- **The fails:**
  - **eq2-08 bay foal, both poses:** the foal lies dead in the side shot and is gone from the 3/4 frame.
  - **eq2-11 brown jenny side:** the jenny lies dead.
  - **Cause, likely:** spawn height. Each animal spawns 0.3 over the camera's feet, which hover 3.5 over the floor. The
    fall kills the low-health animals (foals, burros); the adult horses survive it.
  - **Fix for the next scenario:** spawn near the floor (cam_drop, or a spawn height option in open_plots), and re-aim the
    pitch.
  - **eq2-12 burro foal:** too small at 6 blocks (2.2 % of the frame); it needs a closer camera.
  - **eq2-20 Equus 2.0:**
    - front: no change from the plate;
    - side and rear: tiny and dim, almost see-through. It looks as if it was shot under the plot plate or in shadow
      (also the coordinator's read).
  - Several mod horses stand on different ground. Their next shots need the same plate, time and sky as ours.
- **Tack and mount: the rig neither attached tack nor mounted.**
  - The three `/giveitem` commands worked ("gave 1x Saddle, Bridle with snaffle bit, Saddlebags").
  - The aimed right-clicks attached nothing: the saddled shots show a bare horse.
  - The mount click left the player standing beside the horse.
  - Likely causes: a spawned tamed horse has no owner (the game has `mount-interact-requiresownership`), and/or the
    click did not land on an attachment-point selection box.
  - **Riding needs a test by the user.** Tack fit stays checked offline (r2-b2/tackfit-b4.png).
- **Compare sheet** (for the coordinator to grade): reference/photos/graphics/horse/r2-b2/compare-mods.png. Our bay
  stallion beside Equus 2.0, legacy Equus, the Feverstone quarter and the destrier, in side and 3/4 front, all cut with
  one window.
- Foal and burro shots are in sheet-foal-burro.png. The grade crops, with the previous run on the left, are in the run's
  grade/ folder.

### Grades, run 47541 (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx)

| Subject | Grades | Mean | Before (27990) |
|---|---|---|---|
| Our adults (bay, grey, black, chestnut, dun, palomino) | 3.5 / 4 / 3.5 / 4 / 3.5 / 3 / 3 / 3.5 | **3.5** | 3.25 |
| Our foal | not graded: dead in its shot (fall from the spawn height); the foal shape is unchanged | | 2.9 |
| Burro jack (grey) | 3 / 3.5 / 3.5 / 3.5 / 3 / 2.5 / 3 / 3.5 | 3.2 | |
| Tack | not seen in game (did not attach); offline fit good apart from the reins | | |

Notes on our adults:
- **Better:** legs with real joints and hoof points, a tapered head with eye and blaze, the barrel width.
- **Against:**
  - The neck reads short and the head low: compressed beside the mod horses.
  - The mane sits on the poll like a hat and stops short of the withers.
  - The shoulder slab shows seams, and the croup is a wider box sitting on the back with a ledge.
  - Anim is graded on the idle only; the gaits were checked offline.

The mods, provisional (light and ground differ, see above):

| Mod | Read | About |
|---|---|---|
| Equus legacy | good brushed mane, pale muzzle, convincing neck; blocky trunk | 3.5 |
| Feverstone quarter | long neck, head carried high, good proportions; flat greyscale shading | 3.5-4 |
| Equus 2.0 | too dim to grade fairly this run | - |
| Equus destrier | heavy, dark; its 3/4 shot lay down | 3 |

## Batch 4: neck, mane, caps (checklist item 10), slabs flush

From the run-47541 reads (ours and the coordinator's):

- **Neck:**
  - Raised to a crest line of about 46° at rest (it was 33°). Base box -42°, upper neck -30°.
  - The upper neck is a little longer (9.6 vox), so withers peak to poll is 0.61 WH. The poll stands at 39.4 vox (was
    36.4), and the head hangs from it.
  - The face stays 50° below level. Head length is still 0.44 WH.
  - Eye height 1.85 → 2.01.
  - Graze re-solved on the higher neck (neck 89, upper neck -5, head -45; muzzle 0.8 vox over the ground, ahead of the
    forehooves).
- **Mane:**
  - The crest strip now runs the whole neck, poll to withers, lying 1.4 vox proud.
  - The hair falls down the off (right) side over both neck boxes.
  - The forelock stays between the ears.
- **Caps (item 10):**
  - **Horse:** the rear, barrel and chest boxes now end at 24.9 vox. Top caps 2/3 as wide (inset 1/6 per side) carry the
    back to 26.3 vox.
  - The croup is now a cap sloping 10° into the tail root, no longer a wider box with a ledge.
  - The breast narrows toward the neck (1.6 narrower than the trunk).
  - **Burro:** `trunk_caps` in make_equid_shape.py does the same on the elk-built burro. Its Midsection and Chest tops
    drop by 14 % under Loin and Hump2 caps 23 % deep, inset 1/6 per side. The hump is narrowed to the cap.
  - The hitbox uses the caps' top, so it stays at 1.55. Seat and tack are unchanged: the back is still at 26.3.
- **Slabs:** the shoulder slab stands 0.1 vox proud of the chest (was 0.55) and the haunch 0.15 (was 0.7), so their
  edges no longer read as seams.
- **Offline checks:**
  - Idle, walk, trot, gallop, eat, sleep, dead and jump hold together (scratch renders).
  - The tack fit holds (r2-b2/tackfit-b4.png). The reins rise a little more with the higher head.
  - Stylecheck: 0 equid numbers outside vanilla's bands.
  - Animations: 102, 0 with a key at or past quantityframes.
- **Next run, not queued until the coordinator says so:**
  - every mod horse on the same plate, time and clear sky as ours;
  - spawns near the floor, so foals and burros survive;
  - the burro foal camera closer;
  - the tack try dropped (riding is a user test).

### Method notes (run 47541 and batch 4)

- **Worked:**
  - One combined run, ours and the mods, saved a queue slot.
  - The compare sheet cut with one fixed window made the scale and posture difference obvious at a glance.
  - Grading against the mods' horses showed what the ratio table missed: the neck is a matter of carriage (angle), not
    only length.
- **Wasted time:**
  - The crash: the shape went out without a check of the game's key-frame rule. It cost run 1142 and a queue slot.
  - The tack-and-mount tail: the rig cannot own a spawned horse, so it was always likely to fail. A one-line look for
    the ownership rule up front would have saved it.
  - Dead foals: the spawn height kills small animals. An earlier run's dead corpses should have flagged it.
- **Would change:**
  - Generator-side asserts for every engine rule I know of (key frames, faces, uv).
  - Spawn at floor height by default in my scenarios.
  - Check that each mod plot's light matches ours before reading the shots.

## Run 20261215-040258-4261 (r2-b3: batch 4 and the mods, one plot, clear sky)

- **Setup:**
  - Every subject on the same levelled plot, with `/weather set clearsky` and noon light.
  - The camera stands on the floor (cam_drop 2.5, eye 2.29), so each spawn is 0.3 over the floor.
  - A warm-up spawn of every code; the burro foal at 4.5 blocks; no tack tail.
- **Result:** exit 0, 25 minutes, 36 shots.
  - shotcheck: 35 pass, 1 fail. The fail is the Equus 2.0 foal, which walked to the frame edge.
  - The Equus 2.0 adult's side shot also caught it walking off left (the side shot passes, but the compare cut misses
    it). Its 3/4, front and rear shots are good.
- **No crash.** The log has no "Invalid animation" and no exception from us.
- **Foals and burros all alive.** The spawn-height fix worked.
- **Equus 2.0 "ghost" (run 47541):** not their bug.
  - Its client log has no texture or shader error. In 47541 the whole frame was greyed, the ground included, and the
    next shot was normal: a veil on that plot (fog or camera).
  - On the shared clear-sky plot it renders normally.
- **Remaining texture errors are theirs:** Feverstone's arabian (#null), some missing Feverstone and destrier textures.
- **Reins:** not changed. The vanilla bridle hangs whole from the Head frame. Fitting that frame to the bit and the reins'
  end pulls the headstall off the face, and vanilla's bridle shape is not ours to edit.
- **Files:**
  - Compare sheet: reference/photos/graphics/horse/r2-b3/compare-mods.png (one 800 x 628 window, the same for every
    subject).
  - Foal, burro, grey mare and rear: sheet-foal-burro.png.
  - Grade crops with run 47541 on the left: the run's grade/ folder.

### Grades, run 4261 (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx)

| Subject | Grades | Mean | 47541 |
|---|---|---|---|
| Our adults | 3.5 / 3.5 / 3.5 / 4 / 3.5 / 3.5 / 3 / 4 | **3.56** | 3.5 |
| Our foal (elk-calf rig, unchanged) | 2.5 / 3 / 3 / 3.5 / 2.5 / 2.5 / 2.5 / 3 | 2.8 | not graded |
| Burro jack | 3 / 3.5 / 3.5 / 3.5 / 3 / 3 / 3 / 3.5 | 3.25 | 3.2 |
| Burro foal | 2.5 / 3 / 3 / 3.5 / 2.5 / 2.5 / 2.5 / 3 | 2.8 | not graded |

- **Our adults:**
  - **Better:** the head is carried high on a neck that rises; the mane is a crest to the withers; the croup slopes; the
    shoulder seams are gone; the grey mare reads well.
  - **Against:**
    - The bay's lower barrel darkens to near black. The vertical shading ramp makes the body look heavy and boxy beside
      the mods, which shade the trunk evenly; bay points belong on the legs only.
    - The neck is thin at its base.
    - The belly runs straight: no tuck-up to the flank.
    - The trunk caps read only in 3/4.
- **The foals** still stand on the elk calf: a fawn's long thin legs and a deer head.
- **The burro jack** is still long and flat-sided; its caps barely show.

The mods, now on fair light:

| Mod | Read | About |
|---|---|---|
| Equus destrier | the best here: clean silhouette, thick neck base, crest mane, blaze, even shading | 4 |
| Equus 2.0 | soft, plausible head and body, plain coat | 3.5 |
| Equus legacy | good brushed mane and pale muzzle; thin legs, flat trunk | 3.5 |
| Feverstone quarter | long neck and good stride; flat greyscale shading, grey legs | 3.5 |

We are level with Equus 2.0, legacy Equus and Feverstone, and under the destrier. 4.5 needs a clear lead over all of
them.

### Proposed batch 5 (weakest first)

1. **Foal on the rig:** a foal parameter set (long legs but thick joints, short body, big head, short upright mane,
   brush tail). It is the weakest subject (2.8).
2. **Coat:** drop the dark vertical ramp on the trunk. Keep an even body colour with a soft belly shade; dark points
   only below the knees and hocks on the bay, black and dun.
3. **Neck base** deeper (toward 0.75 of the chest depth) with a slight crest arch. Belly line rising into the flank.
4. **Burro on the rig** (the burro parameter set), which also clears its shoebox and leg items.

## Photo overlay (method change) and the batch 5 plan

**Overlay:** reference/photos/graphics/horse/r2-b3/overlay-b4.png.
- Base: a standing conformation photo, Quarter Horse "REFON" (reference/photos/graphics/mammals/horse-ref/,
  CC BY 2.5), mirrored to face left.
- Scaled to our withers height and set on our withers point and ground line.
- Our silhouettes are drawn as outlines over it:
  - magenta: the rest pose, pure side, offline;
  - green: run 4261's side shot, from the plate diff.
- The tool is a scratch script, re-run after every change.

What the overlay shows (fractions of WH):

| Measure | Photo | Ours (batch 4) | Target |
|---|---|---|---|
| Poll height | 1.13 | about 1.5 (offline and in game alike) | 1.15-1.2 |
| Crest line, withers to poll | about 25-30° | 46° | 28° |
| Body length, chest to buttock | 1.06 | 1.17 (hind legs about 0.3 WH too far back) | 1.03-1.05 |
| Chest depth / leg | 0.48 / 0.52 | 0.47 / 0.53 | keep |
| Neck depth at the base | about 0.45 (withers to point of shoulder) | about 0.25, a column | 0.4-0.45, tapering to the throatlatch |
| Head, poll to muzzle | 0.33 (a short Quarter Horse head; mustang 0.40-0.42) | 0.44 | 0.38-0.40 |

- The high head is the main error. Batch 4's raise to 46° was a misread: the photo settles it at about 28°.
- **In game vs rest:** the in-game outline matches the rest pose (the idle moves the neck only ±1.5°). The upright look is
  the rest pose, plus about 15° of body yaw toward the camera in the side shot (the chest face shows).

**Batch 5 plan** (one batch, overlay first; nothing queued until approved):

1. **Neck and head:**
   - Crest about 28°, poll 1.15-1.2 WH.
   - The neck base deep (about 0.42 WH, withers to point of shoulder), tapering to the throatlatch.
   - Head about 12 % smaller (0.39 WH), the muzzle tapered by a texel, a brow and highlight over the eye.
   - Graze, lie and dead poses re-solved.
2. **Trunk:**
   - Body length 1.05 WH (rear about 3 vox shorter, the hind legs forward).
   - The belly tucked up into the flank.
   - One chest and shoulder mass: the shoulder slab removed, the breast merged into the chest, the point of the shoulder
     painted.
   - The caps stay.
3. **Mane:** one thin crest strip, with the fall painted down the off side of the neck. The side slabs that read as a
   mohawk from the rear are removed. The forelock stays.
4. **Tail:** two tapered segments with a slight fan, ending between the hock and the fetlock; narrow from the rear, not
   a plank.
5. **Coat:** no dark ramp on the trunk; dark points only below the knees and hocks.
6. **Foal on the rig:** its own parameter set, fitted on an overlay of photo 17 (Assateague foal).
7. **Burro on the rig:** its own parameter set; a burro photo overlay if time allows.
8. **Scenario:**
   - The side lens tightened so the horse fills about 60 % of the frame width (fov about 18 at 9.5 blocks: a long lens,
     little perspective).
   - The AI removed 60 ms after the spawn, against the yaw drift.
   - Overlays of the new in-game side shot after the run.

## Batch 5 (approved; implemented offline)

**Coordinator's notes on approval:**
- Lean toward the mustang: a Kiger mustang mare side photo is now a second overlay base
  (Sorraia_phenotype_in_the_Kiger_Mustang_mare_Ciente.jpg).
- The forearm and the gaskin get real mass.
- The side view is graded only from a true profile.

**Overlays:** reference/photos/graphics/horse/r2-b3/overlay-b5.png (untracked). The Quarter Horse is on top and the
mustang below, each scaled to our withers height. The magenta outline is our rest pose.

| Measure | Quarter Horse | Mustang | Batch 4 | Batch 5 |
|---|---|---|---|---|
| Poll height | 1.13 | 1.16 | about 1.5 | 1.15 |
| Crest (withers front to poll) | 25-30° | about 24° | 46° | about 25° (neck base 29°, upper neck 16°) |
| Body length | 1.06 | 1.06 | 1.11 (1.17 with the tail standing off) | 1.04 |
| Head, poll to muzzle | 0.33 | 0.38 | 0.44 | 0.38 |
| Forearm below the elbow | 0.15 | 0.16 | 0.10 | 0.15 |
| Gaskin | 0.15 | 0.16 | 0.12 | 0.15 |

**What changed:**
- **Shape** (make_equid_rig.py):
  - The neck:
    - A deep base box whose underside leaves the chest at the point of the shoulder.
    - A narrower upper box (4.3 wide, narrower than the skull, so the eyes are not buried in the neck) with a slight arch.
    - The neck turns at its root low in the chest, so the graze reaches the grass. The animations' joint is set apart
      from the posing pivot; the rest pose is the same.
  - The head:
    - 12 % smaller.
    - The muzzle a texel narrower than the face (Snout).
    - A brow ridge over the eye, and a highlight texel in the eye.
  - The chest and shoulders:
    - One chest and shoulder mass: the Breast box is gone and the Shoulder slabs are faceless pivots.
    - The point of the shoulder and the crease behind the shoulder are painted.
  - The trunk:
    - The rear is about 1 voxel shorter and the hind legs 1.6-2.2 voxels further forward.
    - The thigh is turned 8° so the stifle sits forward.
    - The belly tucks up into the flank.
  - The legs:
    - Forearm 4.2 deep tapering through 3.1 to the knee (2.8), and a fine cannon (1.8).
    - Gaskin 4.0, hock 2.6, cannon 2.0.
    - The forelegs are 0.7 further back.
  - The mane:
    - One crest strip.
    - The fall painted down the off side of the neck, ragged strand by strand.
    - The side slabs (the mohawk) are gone.
  - The tail:
    - The dock stays under the croup line.
    - Two locks 2.3 then 1.8 wide, hanging close behind the buttocks.
    - The lower lock fans back 4° and ends between the hock and the fetlock.
- **Coat** (make_equid.py):
  - The trunk is shaded evenly: 0.80-1.04 with a soft belly shade, against 0.56-1.04 before.
  - The legs are a step under the body.
  - Dark points only from just over the knee and hock (up 0.6 on the bay, black, grey and dun).
- **The foal on the rig:**
  - Its own parameters: WH 17.5 at size 0.92, about 1.0 m.
  - Legs 0.62, a short shallow body (0.95), a big head (0.45), a short neck, an upright brush mane and a short tail.
  - No tack.
  - Its graze stops about a voxel short of the grass.
- **The burro on the rig:**
  - Its own parameters: WH 25.6 at size 0.7.
  - A deep chest, finer legs and low flat withers.
  - A big head with 1.9x ears on a short neck carried low, an upright brush mane, and a thin tail with a dark switch.
  - The tack fits like the horse's (tackfit-b5.png).
  - The pale belly band is kept to the barrel; the haunch and forearm are pale only underneath.
- **The burro foal on the rig:** its own parameters, WH 16.
- **Animations:**
  - The graze is solved per species.
  - The lying and dead drops scale with the legs and trunk.
  - The horse's graze is now neck 97, upper neck -15, head -55.
- **Burro photo overlay: not done.** None of the 22 burro photos is a clean profile: the heads are turned, or the legs are in
  brush or at long range. Its proportions are set from donkey conformation instead.
- **Foal overlay: not done.** Photo 17 hides the hooves in grass and turns the head. The foal was fitted by eye.
- **Scenario** (make_equid_scenario.py):
  - Every side pose goes through a long lens: fov 34 becomes 21 and 30 becomes 18.4 (1.65 times the magnification,
    aiming at 60 % of the frame's width). The other poses keep their lens.
  - The spawn (yaw 0) and the AI removal run in one cmdseq 60 ms apart (was 100).
  - The foal gets side, 3/4 front and rear shots.
  - Sheets: sheet-b5.png (the four species, side and 3/4) and poses-b5.png (idle, eat, sleep, dead, walk and gallop for
    each).

## Run 29409 (batch 5): grades and the Jaunt exceptions

- **Run:** 20261215-060125-29409. Exit 0, 24 minutes.
- **Output:** reference/photos/graphics/horse/r2-b5/. The coordinator's grade crops (run 4261 on the left) are in the run's
  grade/ folder.
- **Coordinator's grades:**

  | Subject | Grade | Before |
  |---|---|---|
  | Bay stallion, side | about 3.75 | |
  | Bay stallion, 3/4 front | about 3.5 | |
  | Bay stallion, overall | about 3.6 | about 3.5 |
  | Foal | about 3.25 | |
  | Burro jack | about 3.5 | |

  - The burro's head wedge and long dark ears read well.
  - The long-lens true profile helps; it stays.
- **What the photo fit fixed:** the body length, the head size and the belly tuck. In the side view it reads as a horse,
  not a mule.
- **What still separates us from the destrier (3.75-4):**
  - The neck is stuck onto the chest with a step.
  - The back cap and the flank panel show as slabs, and the chest as planks in 3/4.
  - The forearm and the gaskin hang as trousers.
  - The tail is a thick block set low.
  - The poll sits barely above the withers.
  - The foal reads as a small adult.
- **The Jaunt exceptions:** 27 088 NullReference traces (54 k lines). All come from Jaunt's
  EntityBehaviorJauntStamina.OnGameTick (line 194), on the Equus horses and their corpses, and all at the plot.
  - The warm-up spawns of the same Equus codes carry no `rmbh`. They ticked for 4 s at the start point and logged none.
  - So removing `taskai` (the only behaviour the scenario removes; health is kept) is what Jaunt's stamina code trips
    over. It is a rig artefact, not a play bug.
  - The mod plots stay frozen with `taskai` only. A `stoptask` freeze could not hold a horse still for 0.75 s.
  - The log noise is accepted under the mods' known-exception note.
  - (2026-12-15: with Equus support dropped, the Jaunt exceptions are out of scope. The mod horses stay in
    fauna-equids-r2-mods only as visual benchmarks.)

## Batch 6 (the coordinator's run 29409 list)

1. **Neck base:**
   - The base box is nearly the chest's width (tw - 0.6) and deep: its underside leaves the chest front low and its
     crest runs into the withers.
   - A Throat box (46°) carries the underside from the chest front to the throatlatch in one slope.
   - A NeckMid box (6.0) steps the width down to the upper neck (4.3).
   - The base's front is shortened (nf 4.4), so its corner no longer stands out under the throat.
   - Offline check: reference/photos/graphics/horse/r2-b5/neck-b6.png and overlay-b6.png.
2. **Panels:**
   - The top caps are gone (Loin, Hump2, and the Croup's inset). The trunk boxes reach the back line, and the croup slopes at
     the full width.
   - The Haunch slab is a faceless pivot; the hip is painted.
   - The Belly is narrowed from 9.8 to 9.0, so it no longer stands out as a panel.
   - A flat-colour debug render (one colour per element) found the chest planks: the neck's narrower sides, the
     forearms and the Belly.
3. **Upper legs:**
   - The legs come in to z 2.6. The forearm (3.0 wide) and the thigh (3.2 wide) now sit inside the body's outline.
   - The forearm tapers 3.8 to 2.9 to the knee, and the thigh starts at the flank.
   - Their top faces are painted at 0.74.
4. **Tail:**
   - The root is at the croup's top, 0.4 under the top line.
   - A narrow dock (1.4 wide, 1.6 deep) widens into the hair (2.0, then 2.4).
   - The hair falls straight close behind the buttocks and ends at about the fetlock's height plus 1.
5. **Head carriage:** the neck base is now 33° and the upper neck 26°. The poll is 1.20 of WH, against 1.15 in batch 5.
6. **Foal:**
   - Refitted on the Kiger foal beside its dam in photo 02 (overlay-b6-foal.png; a 3/4 view, so its lengths read short).
   - WH 18.6 at size 0.92, about 1.07 m.
   - Legs 0.85 of the dam's (0.66 of its WH).
   - A short body (sx 0.5), a big head (hs 0.70), and the poll at 1.30 of WH on a short, steep neck.
7. **Grazes re-solved:**
   - Horse: neck 108, upper neck -30, head -65.
   - Foal: 112 / 0 / -75.
   - Burro: 96 / -30 / -55.
   - Burro foal: 100 / -25 / -55.
- **Checks:**
  - shapecheck: all four shapes pass.
  - stylecheck: 0 numbers outside the bands.
  - densitycheck equid: 0 findings.
  - assetcheck: 0 orphans.
  - validate: only the 30 felinae lang keys.

## Run 19278 (batch 6): grades and the batch 7 list

Run 20261215-072858-19278-fauna-equids-r2-all. The coordinator graded it in game:

| Form | Run 29409 | Run 19278 |
|---|---|---|
| Bay stallion, side | 3.75 | 3.65 |
| Bay stallion, 3/4 front | – | 3.6 |
| Bay foal | 3.25 | 3.5 |
| Burro jack | 3.5 | 3.5 |

shotcheck passed 35 of 37. burro-grey-foal-side and equusferus-foal-side failed, off-frame at the left edge.

**What worked:**
- The foal refit reads as a foal.
- The tail hangs from the croup.
- The legs sit inside the outline.

**What didn't:**
- The neck was a straight board, with a seam down the throat.
- The chest front was a flat slab proud of the shoulder line in the 3/4 view.
- The withers box read as a bump.
- The burro's belly read as a blanket hem, and its tail as a short slab.

**The main point (FAUNA methodology review 5).** Put our stallion beside the destrier crop: the destrier wins on painting.
See reference/photos/graphics/horse/r2-b6/stallion-vs-destrier-19278.png.
- Measured on the same plot, our bay's mid-barrel read (81, 44, 24) on screen and the destrier's (121, 65, 40).
- The destrier's body texels are (120-140, 66-79, 43-51), with a texel noise sd of 2-4.
- The destrier's back is lighter, its barrel darkens to the belly, and its legs fade to black over many texels.

**A rig finding.** Every one of our horses in runs 4261, 29409 and 19278 stands 25-30° turned toward the camera, in every view;
the destrier, the elk and the other mods do not. That is so although the spawn (yaw 0) and the AI removal are 60 ms apart in
one cmdseq. Our horses flee a player within 24 blocks (fleeentity, seekingRange 24), and the first AI tick turns them.
The equusferus foal ran out of its frame the same way.

## Batch 7 (implemented; queued as two runs)

**Method.** The shape changes went through the overlay first (review 5): a flat-colour render (flat-b7.png) and the
rest-pose outline laid on the two side photos (overlay-b7.png), and only then paint.

1. **Neck: one crest arc.**
   - Three boxes (Neck, NeckMid, Neck2), each turned 10° less than the one behind it: 30.8°, 20.8° and 10.8°. Their top edges
     meet, and a mane strip on each follows the arc.
   - All three are one width, 6.4. Narrowing by a texel a side at each joint showed the wider box's front face as a line down
     the neck in the 3/4 view (offline check), so the neck steps in from the chest at its root instead.
   - The throat is a separate box, 6.3 wide, whose underside is one straight line from the breast (half a voxel ahead of the
     chest) up under the jaw, at 53°.
   - The crest's mean angle and the boxes' length are solved so the poll lands on the photo's.
   - Measured on the Kiger mare (overlay-b6, mustang photo Sorraia_phenotype_in_the_Kiger_Mustang_mare_Ciente.jpg):
     - poll 0.487 WH ahead of the withers and 1.18 WH up; used 0.48 and 1.19;
     - crest a near-straight 20° from the withers to the poll (three spans measured: 22°, 20.5°, 20.5°); the 30/20/10 arc
       keeps that mean;
     - throat 46° from the throatlatch to the breast, then 63° into the chest front; ours is one line at 53°;
     - breast front at 0.21 WH ahead of the withers at 0.4 WH under it, about where our chest front now is.
   - The Quarter Horse (head held low by its handler) has a 14° crest, so it was not used for the angle.
   - Foal: poll 0.33 ahead and 1.29 up (batch 6's fit), arc 50/40/30. Burro: 0.42 and 1.10 (batch 6), arc 23/13/3, a
     thicker neck (6.8 wide, depth x1.12). Burro foal: 0.40 and 1.13, arc 27/17/7.
2. **Withers and chest.**
   - The withers box is gone. The chest's top stands a texel (0.4-0.5) over the barrel's, and the withers are painted: a soft
     light where the crest runs out, with the lowest mane strip running down onto them.
   - WH is now the chest's top: 26.8 for the horse, against 27.5 with the box.
   - The chest front came back from x -14.2 to -12.9, half a voxel ahead of the forearm (it was 1.8 ahead). The overlay puts
     the mare's breast there too.
   - The chest's front face is painted darker toward its sides and toward the forelegs.
3. **Paint the volume** (review 5; make_equid.coat_painter):
   - Trunk: one value ramp over the trunk's depth, x1.08 at the topline to x0.88 at the belly. It replaces batch 5's ramp,
     which held the top third flat. Foals get a softer x1.05 to x0.90.
   - Neck: one ramp in world space from the throat line (x0.88) to the crest (x1.06), over the three neck boxes and the
     throat alike. Run 19278's throat box was unshaded, which made its seam.
   - Rims, one texel wide:
     - a darker band (x0.88, then x0.95) behind the shoulder's back edge, from the withers to the elbow, with a lit texel band
       in front;
     - a darker band in front of the stifle line (hip to stifle);
     - a darker band along the buttock's rear outline.
   - Points: the dark fades up the leg over about six texels, from just under the knee and hock to the lower forearm and
     gaskin. It was a sock line at the knee. Coats without points darken 10 % toward the hoof.
   - Muzzle: a ramp along the face line, measured from the muzzle's tip, over about 4 voxels. The old gradient ran in x, which
     crossed the face diagonally on a head hung at 52°. The nostrils and lips are 12 % darker. The Snout box's flat 0.85 is
     gone.
   - The bay is a step lighter and warmer: (124, 71, 43), from (112, 66, 42). The grain is 0.05, from 0.06, except on dark
     coats (the black's flat number left the band at 0.05).
4. **Burro.**
   - The pale belly is a soft fade over the lower 40 % of the barrel. It never reaches full pale on the side; it is full pale
     only underneath. It was a 15 % band, the hem.
   - The muzzle's pale edge is soft and follows the face line.
   - The legs darken over 4 voxels, from 3.
   - The tail is a thin tail (1.2) hanging from the croup's top down to the hocks: 11.6 voxels, then a dark switch of 4.2. It
     was 7.7 plus 3.4.
5. **Grazes re-solved for the new necks:**
   - Horse: 100 / -25 / -55 (muzzle 0.4 over the grass, 14 ahead of the forehooves).
   - Foal: 116 / -20 / -75 (0.7).
   - Burro: 92 / -20 / -60 (0.6).
   - Burro foal: 100 / -25 / -65 (0.8).
   - Idle, eat, sleep, dead, walk and gallop are checked in poses-b7.png.
6. **Scenarios** (make_equid_scenario.py):
   - **The far freeze** (the lagomorphs' tested pattern), for true profiles and for the foals that left their frames. The
     animal is spawned and frozen with the camera 25 up over the pose, 26 blocks off, beyond the flee range. Then the camera
     comes back down.
   - Our horses' moving tasks are stopped by id, the AI is removed and the moving animations are stopped. The other mods'
     horses lose the AI only and keep their health (coordinator, run 29409).
   - At least 3 s after every camera drop before a shot. The time is set again at every pose, and the plot is levelled once
     with a 15 s wait for the light to settle.
   - The burro foal's side is at 6.0 (4.5 under the long lens left it at the frame's edge).
   - Split into two runs (coordinator: scenariocheck's estimate, 24 min at most):
     - fauna-equids-r2.yaml: every coat, the foal, the tamed dun and the burros, normal build, estimated 21 min.
     - fauna-equids-r2-mods.yaml: our bay stallion beside the other horse mods, and the dusk pair, with the mods dir,
       estimated 18 min.
     - fauna-equids-r2-all.yaml is left as batch 6 queued it; it is over the limit now.

**Images:**
- In reference/photos/graphics/horse/r2-b6/: overlay-b7.png, overlay-b7-foal.png, flat-b7.png, sheet-b7.png, horse-b7-close.png
  and poses-b7.png.
- sheet-b6-offline.png is batch 6, rendered offline the same way, for comparison.

**Checks:**
- shapecheck: all four shapes pass.
- stylecheck: 0 numbers outside the bands.
- densitycheck equid: 0 findings.
- assetcheck: 0 orphans.
- validate: OK.
- scenariocheck: 34 and 24 spawns, 0 unknown.

## Ride test (fauna-equids-ride.yaml): plan, to run after batch 7 is graded

The user asked us to test taming, tack, riding and leading on the rig instead of play-testing. The coordinator scheduled it as
its own scenario (under 24 min) in batch 8's run slot. What the game code says (VintagestoryLib CmdEntity, VSSurvivalMod
EntityBehaviorGrow, EntityBehaviorRideable, EntityBehaviorAttachable, EntityRideableSeat, EntityBehaviorOwnable, decompiled
for reading only), and what the scenario will do:

**Status (2026-12-15):** the coordinator approved the plan as written, with these conditions:
- The two setattr shortcuts must be named in the report.
- The test must also include one real grain-eating step and one real saddle break.
- The vanilla elk runs the same course for the speed comparison.
- The rig agent is adding the verbs lookatap, use with held keys, drop [n] and millisecond marks.

1. **Taming path.** Our path starts from a foal, as vanilla's elk does; a wild adult is never tamed (GAMEPLAY.md).
   - wild foal (horse-bay-baby-male) -> semitamedhorse-bay-male-adult: the grow behaviour checks every 3 s for hunger/saturation
     >= 12 (orPortionsEatenForGrowing). The foal eats loose items (seekfoodandeat, eatLooseItems), so it is fed real grain
     dropped in front of it, then topped up to 12 with `/entity cmd ... setattr float hunger/saturation 12` (the shortest
     honest route, noted in the report). It should become semitamed within 3 s.
   - semitamed -> tamed: once saddled, the horse is ridden for 4 s at a time; it throws the rider and takes one saddle break
     a day (saddleBreaksRequired 20 +-5, saddleBreakDayInterval 1). The counter is set to 1 with `setattr int
     remainingSaddleBreaksRequired 1` (noted), then one real mount: thrown after 4 s, converted to tamedhorse.
   - Shots at each stage, plus `/entity cmd ... attr` echoes in chat.
2. **Tack** (game:hoovedwearables-head-bridle2, middleback-saddle1). An attachment needs the crosshair on the slot's own
   selection box (HeadAP, MidAP: SelectionBoxIndex > 0) and Ctrl held during the right click. bridle2 sets the Press control
   scheme, so each tap of forward steps the gait up. Shots: side and 3/4, bridle on the head and saddle on the back.
3. **Riding.** Mount: a right click with an empty hand (an unowned horse can be mounted by anyone; a saddle is needed to
   ride, a bridle to turn).
   - Gaits by forward taps (Press scheme): walk, trot, canter, sprint, each held about 5 s over 30-40 blocks, with `mark`
     before and after for the speed.
   - Turns with walkleft/walkright.
   - Dismount with sneak.
   - Shots from the rider's view and from outside.
   - Vanilla's elk-tamed on the same course for the speeds.
4. **Leading.** A rope (ropetieable) on the tamed horse, the player walking 15 blocks, with marks for both.

### Ride test: the tack check and the scenario (after rig commit c32ecbea)

- **Coordinator's report:** `lookatap horse HeadAP` logged "no selection-boxes behaviour". Our entities were diffed against
  vanilla's elk-tamed and elk-semitamed (generated tamedhorse, tamedburro and semitamedhorse; the shapes' attachment points):
  - Client and server behaviour lists are the elk's, less antlergrowth: selectionboxes, ownable, rideableaccessories, gait,
    rideable, ropetieable, grow, pettable and entitystatetags are all there.
  - selectionboxes (12 boxes; the semitamed has HeadAP and MidAP only), rideableaccessories (12 wearable slots; the semitamed
    has bridle and saddle only), ownable and the rideable seat (Rider on MidAP, interactMountAnySeat, rideableGaitOrder
    idle -> trot -> sprint) match the elk. The only differences are our gait speeds, the burro's seat height and the
    handbook group.
  - The semitamed has saddleBreaksRequired 20 +- 5, saddleBreakDayInterval 1 and saddleBreakGait sprint (as the elk), with
    tamedEntityCode realworldassets:tamed<kind>-{type}-{gender}-{age}.
  - Both adult shapes carry every attachment point (HeadAP to TempGear3AP and Rider), and the holder elements are the elk's
    sizes (HeadStorage 4 x 6 x 6, MidStorage 9 x 4 x 8.5). The game sizes each selection box from its holder element.
  - The wild horse-* and burro-* have no tack behaviours, as vanilla's wild deer-elk. The likely cause of the log line:
    lookatap picks the nearest entity whose code path contains the text, and "horse" also matches a wild horse-*
    (or a foal). The scenario names the form (semitamedhorse, tamedhorse, tameddeer). Nothing in the assets was changed.
- **The scenario:** tools/clientrig/scenarios/fauna-equids-ride.yaml (make_equid_scenario.py ride). 30 shots, scenariocheck
  estimate 16 min.
  - A lane 21 x 147 levelled north to south in seven tiles, at one height.
  - The bay horse, then the grey burro:
    - The wild foal is spawned with the camera 25 up, beyond the flee range, 2.5 blocks north of 3 dropped spelt.
    - It gets 25 s to eat one real portion; `attr hunger/saturation` echoes the meal.
    - SHORTCUT 1: `setattr float hunger/saturation 12`. The semitamed form is checked with `attr remainingSaddleBreaksRequired`.
    - The semitamed's AI is removed for the tack and the break (lookatap needs it in reach).
    - Tack: bridle2 on HeadAP from a 3/4 front, saddle1 on MidAP from the flank, both with `use 300 sprint`; shots side and 3/4.
    - SHORTCUT 2: `setattr int remainingSaddleBreaksRequired 1`, then one real mount. The rider is thrown after 4 s and the
      horse becomes tamed<kind> (the attr echo should read 0); the tack carries over.
    - Riding: the tamed form (AI intact) goes back to the start facing south and is mounted with an empty hand.
    - Shots: the rider's view, then the overhead camera side and 3/4.
    - Press-scheme taps: idle -> trot (marks 4 s apart), -> sprint (3 s apart); back to trot; 2 s left and 2 s right turns;
      stop; dismount with sneak.
    - Leading: a rope, the player walks north 5 s, and lookat logs the distance before and after.
  - Vanilla's tamed elk (spawned tamed, AI removed for the tack) runs the same tack and course for the speeds.
  - Vanilla's rideable gait order has no walk or canter: a rider gets idle, trot and sprint (and walkback). The speeds
    measured are trot and sprint.

## Run 52288 (batch 7, mods comparison): grades and the batch 8 list

- **Coordinator's grades:** bay stallion side 3.65 and 3/4 front 3.6, unchanged; 15 of 17 frames passed. Beside the
  destrier and the Equus wild horse in the same light, ours loses on the body, not the head (the 3/4 head reads well).
- Run 52255 (ours, foal and burro) failed at client start, a single-instance hand-off with another project's client, and
  was requeued. The foal and burro grades follow from it.
- **Batch 8 (stallion items), measured against our photos:**
  1. The tail.
  2. The trunk panels.
  3. The belly line.
  4. The withers step.
  5. The poll crown.

## Batch 8 (stallion items): in the generators, written into the tree after ride run 23996 has built

The run 23996 reads the tree as it is, so nothing is regenerated until its build. The offline renders are untracked, in
reference/photos/graphics/horse/r2-b6/:
- b8-offline-step1.png and b8-offline-side-34.png: side and 3/4.
- overlay-b8.png: on the Kiger mare.

1. **Tail** (the horse's; the burro's thin tail with its switch is batch 7's and unchanged):
   - The root sits on the croup's top (X 13.0, 0.3 under the surface).
   - The dock arches out 15° from the vertical (`tail_arch`).
   - The hair falls close behind the buttocks, its front face 0.15 inside the hindquarters' rear face. It runs in two
     tapering boxes: 2.4 then 1.7 voxels fore and aft, 2.2 then 1.6 thick.
   - It ends at the hock. On the Kiger mare's side photo the point of the hock is at 0.37 of the rump height, and the
     root-to-hock length is about 0.5 of it.
   - The dock is painted 18 % darker toward its root.
2. **Trunk panels:**
   - The chest, the barrel and the hindquarters are one width (`tack_w`) and butt end to end: the barrel now runs X -6.0
     to 4.6, so no box stands proud of the next. The croup is 0.05 a side wider, so its overlap cannot flicker.
   - The belly is 8.8 wide, 0.1 a side proud (was 9.0).
   - The painted rims behind the shoulder and before the haunch, and on the buttock's rear outline, are soft over about
     4 texels (were 1-texel lines at 12 %).
   - The trunk's value ramp stays as batch 7's: one world-space gradient, +8 % at the top to -12 % at the belly.
3. **Belly line:** one Belly box from the girth (X -9.0) to the flank (X 7.6), sloped 5.6°. On the photo the girth depth
   is 0.45 of the withers height and the flank depth 0.38. Belly2, the flank box whose start stood half a voxel higher,
   is gone.
4. **Withers:**
   - The barrel's top is now 0.25 under the chest's top (was 0.5), a rise of half a texel.
   - The lowest mane strip ends 0.4 past the withers point (was 1.6). Its end stood as a step on the back.
5. **Poll:**
   - The forelock box is gone.
   - The forelock is painted on the forehead and on the poll between the ears, strand by strand: 3.6 voxels long on the
     horse and 2.2 on the burro, with ragged ends, narrowing as it falls. The ears stand alone.
- shapecheck on the scratch build: rc 0. Burro and foals rendered: unchanged apart from the forelock.

## Run 52255 (batch 7, ours): grades and batch 8 items 6-9

- **Coordinator's grades:** grey mare side 3.7 (was 3.6), bay foal 3/4 3.5 (unchanged), burro jack side 3.55 (was 3.5).
  The bay stallion's grade stands from run 52288. The grey mare's and the burro's necks now arch smoothly with the mane
  along them: the best neck so far.
- 15 of 22 frames passed. Empty, off-frame or tiny: the stallion's front, rear and side, the foal's rear and side, and
  the burro foal's side. The jenny's side was cut at the frame's edge.

### Batch 8, items 6-9 and the run fixes (in the generators; offline sheets in reference/photos/graphics/horse/r2-b6/b8-coats-*.png)

6. **Eyes.**
   - The cause was geometric, not paint: since batch 7 the upper neck (Neck2) has been as wide as the neck base (6.4)
     and wider than the head across the eyes (horse 4.84, burro 5.7). Its front end reached past the poll and buried
     both eyes on every adult and the burro foal; the bay's eye was gone too.
   - Neck2's front end is now pulled back (`neck2_cut`: horse and burro 1.6, burro foal 1.2, horse foal 0) until the eye
     box clears it (checked by corner test).
   - The neck's arc and widths are unchanged. b8-eye-neckcut.png compares before and after on the grey.
   - Paint: a dark-mid iris (58, 42, 32) under a darker lid line (16, 12, 10) a texel deep, the same on every coat; the
     highlight is gone.
   - The foals' eye is one texel (eye_size 0.5) in the dark-mid. The sheets show it on all six horse coats, both burro
     coats and the foals.
7. **Burro tail.**
   - A thin cord (1.1 thick) tapers into a narrower last segment (0.8) 3.6 voxels long. Its lower part darkens into the
     tuft colour: the switch is painted, not a square plate.
   - It ends one voxel over the hock. Burro photo 10 (side) puts the tail's end at about 0.41 of the rump height.
8. **Burro trunk.**
   - It shares the stallion's panel treatment: one width end to end, soft rims, the sloped underline.
   - For the hard top edge: the back now darkens by 8 % toward its edges, over the outer 1.6 voxels, so the top and the
     sides meet at closer values. This is on the horse too.
9. **Foal.**
   - It gets the tail and trunk changes through the shared rig: a short tail rooted on the croup, and the straight
     underline.
   - Its eye is one dark-mid texel.
- **Scenario (fauna-equids-r2.yaml, 32 shots, 16 poses, 19 min by the recalibrated estimate):**
  - Every animal is frozen far away: spawned and frozen from 25 up, straight over its mark (the plot centre), and
    teleported back onto the mark in the same cmdseq step.
  - The camera is reached from the mark by a relative teleport, so it stands on the same spot for the plate and the shot.
  - Animals are removed between poses instead of killed: a kill leaves the corpse on the mark.
  - Dropped from the run: the elk yardstick, the stallion's front, the chestnut, the dun's rear and the foal's rear.

### Batch 8: stepcheck (Methodology review 6) on the batch 8 build, before queueing

There are 15 findings and 4 warnings across the four equid shapes. The batch 8 build was written to a scratch asset root
and checked there.

**Trunk: not seen steps.**
- **Croup over BodyRear, top: 2.0 units.** The croup is the top line of the hindquarters. BodyRear's top lies under it
  and never shows, so no step is seen.
- **BodyChest over Belly, top.** The Belly box's top is hidden inside the barrel ({"up"} face removed). The chest stands
  0.25 over the barrel, which the batch 8 item 4 limit allows.
- **NeckMid over Throat, top (burro foal).** Both are turned neck joints (the crest arc and the throat line). The top
  measured is the throat's, which lies inside the neck.

**Head: real faults, not anatomy.** These are older than batch 8:
- **Muzzle plugs:** Nose 0.57-0.68 inset a side and Jaw 0.88-1.04, against a limit of 0.5.
- **Foals' Cheek boxes:** 0.2 inset, against the 0.25 limit.
- **Head chain:** 7 boxes with the brows.

Under the one-fault rule batch 8 stays the trunk and tail batch it was built as, and it is queued as built. The head is
the candidate for the next single-fault batch: the jaw and nose inside 1 texel a side, the cheeks and brows as paint.

### Walk and canter under saddle (user-approved 2026-12-15; horse only)

- **The change:** our horse's ridden gait order is now walkback, idle, walk, trot, canter, sprint (vanilla's elk has
  idle, trot, sprint). make_equid.py build_tamed, horse only. The rider's animation is rideelk-walk at the walk and
  rideelk-run at the canter. The burro keeps vanilla's order.
- **Controls:**
  - bridle2 (Press): each forward tap steps up one gait.
  - bridle1 (Hold): holding forward walks; the sprint key still jumps to the sprint.
- **Speeds:** the targets are real horses' speeds. The movespeeds are converted to blocks per second (1 block = 1 m)
  from ride run 23996's marks: the trot and sprint of ours and of vanilla's elk.

  | Gait | Real horse | Our movespeed (game) | Vanilla elk |
  |---|---|---|---|
  | walk | about 1.7 m/s | 0.020 | (not ridden) |
  | trot | about 3.5-4.5 m/s | 0.040 | 0.036 |
  | canter | about 5-7 m/s | 0.056 | (not ridden) |
  | sprint | (stays at vanilla's sprint unless far off) | 0.090 | 0.080 |

  - The walk : trot : canter ratios (0.5 : 1 : 1.4) are near the real 0.43 : 1 : 1.5.
  - The m/s column is filled from 23996's measured trot and sprint. The ladder run that follows batch 8 then measures
    every gait.
- **Ride test, second run:** fauna-equids-ride.yaml now climbs a ladder (make_equid_scenario.py LADDER): four forward
  taps up and three back down, with marks before and after a timed stretch at each step.
  - The horse goes walk, trot, canter, sprint, then back down canter, trot, walk.
  - The burro and the elk reach the sprint on the second tap.
  - The animation playing on the mount at each step needs a ShotBot verb (asked for: `anims <code-part>`; ANIMS in
    the generator).

## Ride run 23996: nothing was tamed or ridden (the steps passed on empty frames)

The run ended exit 0 with 515 steps passed, but no step checked that an animal was there. sheet.jpg shows empty sand in
every horse and burro frame from 1 to 6, and the player standing, not mounted, in every outside view. From chat.txt and
bot/log.txt:

| Step | Horse | Burro | Elk |
|---|---|---|---|
| Foal spawned | yes (`1x ...horse-bay-baby-male spawned.`), then gone from the frame | same | - |
| Real meal | failed: `No such path - hunger/saturation` after 25 s (never ate) | failed, same | - |
| Saddle-break shortcut | failed: `No such path - hunger` (no hunger tree to set) | failed, same | - |
| Semitamed | never existed: `No matching player/entity found`; orbit/lookatap `semitamedhorse: none within 64` | same | - |
| Tack | not reached (lookatap none within 64) | not reached | bridle on (`use done, holding nothing`), saddle on in the shots |
| Saddle break | not reached (the "mounted" and "thrown" marks were taken with nothing there) | not reached | - |
| Tamed | never existed | never existed | spawned tamed |
| Mount | not reached (`lookatap tamedhorse: none within 64`) | not reached | failed: `crosshair on nothing ... NOT on the slot's box`, the hand held a leftover bridle |
| Gaits | invalid: the marks track the creative player flying (1.6 blocks per tap, 21 blocks sideways in 2 s) | invalid, same | invalid: the player sat in the floor (y 109.99 under a floor top of 111) and never moved |
| Leading | not reached (`lookat tamedhorse: none within 64`) | not reached | - |

No speed could be measured, so the m/s column above stays empty until the next ride run.

Causes:
- **The foal left the frame and the grain.** It was spawned 23.7 blocks under the camera, at the edge of its 24-block flee
  range, with its AI on (it has to eat). As in the Rig notes, an empty frame is an animal that moved: it was still within 60
  blocks for the attr checks, but out of the 25-block view and away from the grain.
- **The elk was teleported into the floor.** `/tp e[...] ~ ~-2.3 ~` put the elk's selection box 2 blocks lower than at
  the tack (box centre 110.58 against 112.54). The orbit then put the player in the floor beside it.
- **Leftover tack.** The horse's and burro's unused bridles and saddles stayed in the hotbar, so the elk's "empty" mount
  hand held a bridle.
- **No assertions.** Every animal check was a `bot: cmd` plus `waitchat`, which passes whatever the answer is.

The fix (make_equid_scenario.py ride, regenerated; scenariocheck 19 min, 30 shots):
- **A pen.** Two-high granite walls round a 5 x 5 floor at the start spot. The grain is dropped straight down inside
  it, and the foal is spawned beside it. In the same cmdseq the camera goes up to WATCH = 34 blocks (past the flee range)
  and shoots through a fov 12 lens. The pen comes down once the semitamed is frozen, before the tack.
- **No animal is teleported.** Each subject is mounted where it stands, turned south with set-angle. The elk is spawned
  from the floor, 2 blocks south of the player.
- **kit():** `/player s[] clearinv`, then granite, sand, grain, bridle, saddle and rope in fixed slots for every subject;
  slot 6 stays empty for the mount.
- **The mount:** the tack's tested orbit (2.6 blocks, 90 degrees, 0.5 up) in place of 2.4/0.4.
- **Assertions:** every step on an animal is now a `cmd:` step, which the rig fails when the game refuses it ("No
  matching player/entity found", "No such path"). That covers:
  - the foal's position (locateg);
  - the real meal (attr hunger/saturation);
  - the shortcut setattr;
  - the semitamed and the tamed (attr remainingSaddleBreaksRequired);
  - the mounted state (`/entity cmd s[] attr mountedOn`) after every mount and at the top and bottom of the ladder;
  - the mount's position before and after the ride and the leading (locateg).

  Empty frames now fail the run.
- **The lane** is nine tiles (189 blocks) and the start is 5 blocks into the north tile: the ladder needs about 160 blocks.

## Ride run 19248 (pen, kit, assertions): 637 passed, 17 failed

The assertions did their job: every missing animal and unmounted rider failed its step.

| Step | Horse | Burro | Elk |
|---|---|---|---|
| Foal in the pen | worked: `locateg 24712, 111, 65410 : 1`, in frame | worked: `24712, 111, 65410 : 1`, in frame | - |
| Real meal | worked: `attr hunger/saturation` returned `Value is: 0` (the tree exists) | failed: `No such path - hunger/saturation` after 25 s | - |
| Shortcut setattr 12 | worked: `saturation float value set to 12` | failed: `No such path - hunger` | - |
| Semitamed | worked: `remainingSaddleBreaksRequired` `Value is: 24`, `locateg 24710, 111, 65412` | never existed | - |
| Pen taken down | **killed the semitamed**: WorldEdit's `/we delete` removes every entity in the selection | - | - |
| Tack, break, tamed | not reached (`orbit semitamedhorse: none within 64`; setattr `No matching player/entity found`) | not reached | bridle on (`use done, holding nothing`); **saddle not attached** (`use done, holding ...saddle1 x1`, none in the after-ride shot) |
| Mount | not reached (`attr mountedOn`: `No such path`) | not reached | worked: `Value is: ...TreeAttribute` at the mount, the top and the bottom of the ladder |
| Gaits | not reached | not reached | **failed:** all 22 marks at 24727.50 112.5 65418.53; with no saddle, CanRide ("nosaddle") stops all movement. The elk had also walked 12 blocks east, off the lane (`locateg 24712 -> 24724`), because the rmbh taskai in the spawn cmdseq did not hold |
| Leading | not reached (`locateg ... No entities found`) | not reached | - |

Tooling:
- `/player s[] clearinv` works ("Inventory cleared.").
- `attr mountedOn` works: "Value is: ...TreeAttribute" when mounted, "No such path" when not.
- setattr replies ("... float value set to 12").
- `locateg` answers "No entities found" without failing the step, so it is not an assertion. `attr health/currenthealth`
  is added for that.

Fixes, in the generator only (not queued):
- **The pen comes down block by block** (`qcmd /setblock game:air`): the top layer all round, and the south side's
  bottom as the way out.
- **The foal is spawned on the grain** and gets 30 s to eat (was 25 s, 1.5 blocks away).
- **The elk's rmbh taskai** is its own asserted step after the spawn.
- **Every presence check** is `alive()`: locateg, then `attr health/currenthealth`, which fails when the animal is
  missing.
- **The ladder:** 3 s at the walk and trot steps, 1.2 s settle.

The estimate is 20 min.

Open: the **saddle does not attach** to the elk (both runs; nothing reached our horses). The crosshair was on MidAP's box
(selectionBoxIndex 4, the "middleback" slot, category saddle) with Ctrl held, the same way the bridle went on. In the
decompiled EntityBehaviorAttachable.TryAttach, every check the bridle passes the saddle should pass too. Without a saddle
no mount moves (CanRide), so no gait speed can be measured until this is solved.

## Diagnosis run (fauna-equids-diag.yaml): the saddle and the foals' meal

**Saddle: the cause found in 19248's server-audit.log** (rig lane 1, not in the run's output folder):

```
17:45:36 [Audit] eXception386 attached to a tameddeer-elk-male-adult at 24712, 111, 65413, slot 0: 1x ... hoovedwearables-head-bridle2
17:45:41 [Audit] eXception386 mounts/embarks a tameddeer-elk-male-adult at 24712, 111, 65413.
```

At the saddle's `use 300 sprint` (17:45:41) the player mounted the elk instead of saddling it. MidAP is both the saddle
slot's box and the seat's box (the rideable seat's `selectionBox: "MidAP"`; ours and vanilla's elk alike).
EntityBehaviorAttachable and EntityBehaviorSeatable both decide on the server's `Controls.CtrlKey`. Without Ctrl, the
slot with a seat passes the click through and the seat mounts the player.

ShotBot's `use <ms> sprint` presses Ctrl and the mouse in the same frame, so the interact packet can reach the server
before the Ctrl state. The bridle's HeadAP has no seat, so a lost Ctrl there only means "no attach". In both runs the
bridle went on and the saddle did not, so the same-frame press may not be the whole story. The diagnosis tests it.

**Category check:** there is no mismatch.
- The item: `hoovedwearables-middleback-saddle1` has attachable category `saddle` and `isSaddle` true.
- Ours: tamedhorse and tamedburro have slot `middleback`, `forCategoryCodes: ["saddle"]`, AP MidAP, selection box list
  index 3 (selectionBoxIndex 4).
- Vanilla's elk-tamed: the same slot.

**Foal meal:** horse-baby.json and burro-baby.json differ only in size, health, drops, flee speed and range, hitbox and
weight. Their seek-food, grow and diet configs are identical. The hunger tree is created only when the seek-food task
finishes a meal (AiTaskSeekFoodAndEat: `WatchedAttributes["hunger"] = new TreeAttribute()` at the end of eating). That
task searches at most once every 15 s, and only on its execution chance, so one 25 s window can pass without a meal.
19248's burro foal had not eaten yet; nothing in its config stops it. The diagnosis logs both foals at 5, 30 and 60 s.

The run (make_equid_scenario.py diag; scenariocheck 13 min, 5 shots):
- **The foals:** horse and burro foals side by side on the grain in the pen, the camera at WATCH, `attr hunger` and
  `attr hunger/saturation` for both at 5, 30 and 60 s.
- **The saddle tries** on directly spawned tamed animals (AI off, `/player s[] clearinv`, saddle and bridle only). After
  each try the middleback slot (`attr wearablesInv/slots/3`) and the rider's `mountedOn` are logged, then sneak to get
  off if mounted:
  - horse: saddle first, plain, Shift, Ctrl, Ctrl, then the bridle;
  - burro: bridle first, then the saddle plain, Ctrl, Ctrl;
  - elk: saddle first, plain, Ctrl, Ctrl, then the bridle.
- **The first speeds:** our tamed horse is mounted and given one tap per gait (walk, trot, canter, sprint), each held 3 s
  after a 1.2 s settle, with marks and `anims` at each step.

### Diagnosis run 43038: results

466 passed, 0 failed. The server audit log, copied into the run folder, is the key evidence.

- **The saddle went on in none of the 9 tries.** That covers horse, burro and elk; plain, Shift and Ctrl twice each; before
  and after the bridle. Every try logged `mounts/embarks` and `wearablesInv/slots/3` stayed "No such path". **All 3
  bridles went on** (`attached to ..., slot 0: ... bridle2`; `slots/0` = "1x ... hoovedwearables-head-bridle2").
- **Cause: ShotBot timing.** The game does not refuse the saddle.
  - The client sends Ctrl as a key-change packet from SystemPlayerControl.OnGameTick (decompiled VintagestoryLib).
    `use <ms> sprint` presses Ctrl and the mouse in the same frame, so the first interact reaches the server with Ctrl up.
  - On MidAP, which is the seat's box too, EntityBehaviorSeatable.OnInteract then mounts the player.
  - On HeadAP (no seat) the first interact does nothing. The bridle then goes on during the 300 ms hold, when Ctrl is
    known.
  - A human presses Ctrl before clicking, so this is a rig artefact, not a game or asset fault.
  - **Fix (ShotBot, rig agent):** `use` must press its keys 2-3 ticks (about 150 ms) before the mouse button.
- **The ride:** mounted (`mounts/embarks` 18:29:41, mountedOn present at the top), but with no saddle CanRide stops all
  movement:
  - every mark stays at 24716.74 111.96 65421.25;
  - `anims tamedhorse: idle(1.0)` at every step.

  The anims verb works. No speeds yet.
- **The foals:** neither foal ate in 60 s. Both gave "No such path - hunger" and "hunger/saturation" at 5, 30 and 60 s.
  - So it is not a burro fault; 19248's horse meal was the exception.
  - The diets are vanilla's deer diet (foodCategories Grain, weighted tag grain 0.7). Seek-food, grow and diet are the
    same for both foals.
  - The 60 s frame shows both foals at the pen's south side and no grain in view. Where the grain lands, and whether
    the hovering player picks it back up, is the next thing to log.

### Diagnosis run 38618 (ShotBot 0ff71b79: keys 150 ms before the button)

506 passed, 0 failed. The server audit log is copied into the run folder.

- **Saddle: Ctrl now arrives first and the saddle attaches.** The audit logs `attached to ... slot 3:
  ...hoovedwearables-middleback-saddle1` on the horse, burro and elk. The plain and Shift tries still mount the seat, as
  they should.
  - **But each attach is followed in the same second by `removed from ... slot 3`.** `wearablesInv/slots/3` reads "No
    such path" again, and the hand still holds the saddle.
  - The 300 ms button hold interacts a second time with the now-empty hand and Ctrl down, and
    EntityBehaviorAttachable.TryRemoveAttachment takes the saddle back. The burro's bridle went the same way (attached and
    removed at 18:55:04).
  - Run 43038's bridles stayed on only because that run's first interact had no Ctrl.
  - **Fix:** tack clicks are held 80 ms (`use 80 sprint`), and the rope's too.
- **Our horse's bridle:** `lookatap tamedhorse HeadAP ... 1.9 blocks`, then `crosshair on nothing ... NOT on the slot's
  box`. The burro's and the elk's head boxes were hit. **Fix:** the bridle is aimed from 3.2 blocks.
- **The ride:** mounted, but no saddle (taken back) and no bridle. Every mark stays at 24712.95 111.96 65413.54 and every
  step reads `anims tamedhorse: idle(1.0)`. No speeds.
- **The foals: all three ate, ours and vanilla's alike.** At 5 s all three already had the hunger tree:
  - horse saturation 1, burro 0, calf 0;
  - at 60 s horse 1, burro 1, calf 0.
- **The grain** (game:item): 3 item entities at 24713, 111, 65411 right after the drop and at 30 s, and 2 at 60 s (one
  eaten).
- **Why the foals did not eat before:**
  - In 43038 and 19248 the player hovered 0.5 block over the grain for 300 ms after the drop and could pick it back up.
    In 43038 no grain was visible in the frame.
  - This run left in the spawn cmdseq right after the drop, and the grain stayed.
  - **Fix:** the ride scenario's drop is followed directly by the cmdseq, with no 300 ms wait.
  - Nothing is wrong in our foal configs.

### Diagnosis run 7412 (80 ms tack clicks)

- **The saddle stays on with an 80 ms Ctrl click.** Horse, 19:12:19: `use 80 ms, keys sprint (3), holding ...saddle1 x1,
  crosshair: ...tamedhorse box 4`, then `use done, holding nothing` and the audit's `attached to ... slot 3`.
- **The diagnosis itself took it off.** The next Ctrl try had an empty hand (`use 80 ms, keys sprint (3), holding nothing
  ... box 4`), which logged `removed from ... slot 3`.
- **The bridle went on all three animals.** Our horse's was aimed from 3.2 blocks: `HeadAP: crosshair on ... selectionBoxIndex
  1 OK`.
- **Two aims missed:**
  - the burro's MidAP tries: the crosshair was on box 6 at the click;
  - the elk's: the crosshair was on nothing.
- **The animals drifted.** Our horse moved 54 blocks during the tries (24712 -> 24658) with its AI off. The orbits push it.
- **The ride:** no saddle, so every mark stays at 24658.22 110.96 65462.84 and every step reads `anims tamedhorse:
  idle(1.0)`.
- **Fix:** a saddle is given back after every try, so the hand is never empty. A Ctrl click holding a saddle on a filled
  slot does nothing.

### Diagnosis run 37084 (the saddle given back after each try): the saddle works

526 passed, 0 failed.

- **The saddle went on and stayed on all three:** `attached to ... slot 3: ...saddle1` on our horse (19:29:41), the burro
  (19:32:33) and the elk (19:33:56), with no "removed from".
- **The bridle went on the burro and the elk but not our horse:** `lookatap tamedhorse HeadAP ... 2.5 blocks` then
  `crosshair on nothing`. The head box moves with the idle animation and the aim lags it.
- **The ride: saddle on, no bridle.** Each forward tap moved the horse 0.36-0.50 blocks, then it stopped:
  - z 65413.48, 65413.93, 65414.29, 65414.65, 65415.15;
  - `anims tamedhorse: idle(1.0)` at every sample.

  Without a bridle the control scheme is not bridle2's Press, so a tap is only a short hold. **So the horse rides
  once saddled.** The gait ladder needs the bridle.
- **The fix in tack() (the ride scenario and every caller):**
  - three bridle tries (40, 20 and 60 degrees from 3.2 blocks) and two saddle tries (90 and 75 degrees), each followed
    by giving the item back;
  - then `cmd:` assertions on `wearablesInv/slots/0` (bridle) and `/3` (saddle);
  - then the kit refilled so the mount hand (slot 6) is empty.
- **Trimmed to keep the ride under the time limit:** the 3/4 tack and outside shots and the after-ride shot are gone
  (locateg logs where the mount ended), and the meal wait is 20 s. scenariocheck: 20 min, 21 shots.

## Ride run 852 (tack with three tries and assertions): 789 passed, 32 failed

Nothing was tamed, tacked or ridden. The server audit log (copied into the run folder) has no "attached", "mounts" or
"dismounts" line at all.

| Step | Horse | Burro | Elk |
|---|---|---|---|
| Foal in the pen | worked: `locateg 24714, 111, 65413 : 1`, health 9 | worked: `24712, 111, 65412 : 1`, health 6 | - |
| Real meal (20 s) | **failed:** `No such path - hunger/saturation`; the grain lies untouched in ride-h-2 | worked: `Value is: 1` | - |
| Shortcut setattr 12 | failed: `No such path - hunger` (no meal, no tree) | worked: `saturation float value set to 12` | - |
| Semitamed | never existed | **never existed:** 8 s later the foal was still a foal with `Value is: 12` | - |
| Tack | not reached | not reached | **failed:** all five lookatap aims ended `crosshair on nothing`; `wearablesInv/slots/0` and `/3`: `No such path` |
| Saddle break, tamed | not reached | not reached | - |
| Mount | not reached | not reached | failed: `crosshair on nothing`, `attr mountedOn`: `No such path` |
| Gaits | not reached | not reached | not ridden. The unmounted player walked on the forward taps; the elk itself walked on with its AI off (`anims tameddeer-elk: walk(1.0)` at every sample, `locateg` 24712 -> 24718, 65413 -> 65424) |
| Leading | not reached | not reached | - |

The causes:
- **The burro foal grew no further because it stood against the pen wall.** EntityBehaviorGrow (decompiled) spawns the
  fed adult only if the adult's spawn collision box, at the foal's position, touches no block. Otherwise it retries every
  3 s. In ride-b-2 the foal stands against the east wall: the jack's box is 0.8 wide, against the foal's narrower one.
  Run 19248's horse foal grew because it happened to stand clear. The same holds in play: a fed foal in a tight stall
  grows when it steps clear, as vanilla's do.
- **The horse foal did not eat in 20 s.** The seek-food task looks every 15 s. In 38618 it had eaten within 5 s, here not
  in 20 s: it is chance.
- **The elk was never turned south before the tack.** orbit logged `facing (pos) 27 deg [pos 27 body -0 render 0]`. Every
  aim at its boxes missed. The diagnosis had turned it with set-angle at once and hit 6 of 6.
  - The mount aim also missed, after set-angle (`pos -0 body -0`). By then the elk had been walking for a minute.
  - lookatap re-aims at the box every frame, and the player's yaw turned 2-7 degrees a second with it. So the box was
    moving.
  - The AI's last walk keeps going once taskai is removed: the path traverser ticks inside taskai, so nothing stops it.
    That is open.

Fixes in the generator (not queued):
- **The meal wait is 30 s.**
- **The foal is put back on the pen's centre before the shortcut.** The player stands on the centre (3.5 then -2.5, as for
  the spawn), then `cmdseq /tp e[foal] ~ ~-0.4 ~ || /rw tp ... 34`, then the setattr.
- **The elk is turned south (set-angle yaw 0) right after rmbh taskai**, 1.5 s after the spawn, as in the diagnosis.
- **Trimmed for time:**
  - the semitamed side shots (the break-rider shot shows the semitamed, and attr asserts it);
  - the elk's tack shot, rider view and outside view.

  scenariocheck: 19.8 min, 16 shots.

## Gait diagnosis run 38905: our horse rides (690 passed, 0 failed)

The animals were directly spawned tamed horse, burro and elk. tack() made 3 bridle tries and 2 saddle tries, with the
slots asserted, then the animals were mounted (asserted) and ridden through the ladder (taps, 1.2 s settle, then about
3.9 s between the marks). Before each aim the animal was put back on its mark (settle).

**Tack and mount: everything went on.** The audit log shows `attached ... slot 0` (bridle), `slot 3` (saddle),
`mounts/embarks` and `dismounts` for all three.

| | Bridle | Saddle | Mount |
|---|---|---|---|
| Horse | try 1 (box 1) | try 1 | try 1 |
| Burro | try 3 (tries 1-2 on box 2, the neck) | try 1 | try 1 |
| Elk | try 1 | try 1 | try 1 |

**Speeds and anims.** The speeds come from the rider's marks while mounted, and the anims from `anims` at the start of
each stretch.

| Step | Horse | Burro | Elk |
|---|---|---|---|
| up1 | walk: **2.71 m/s**, walk(1.0) | trot: 3.94 m/s, trot(1.0) | trot: 3.94 m/s, trot(1.0) |
| up2 | trot: **5.43 m/s**, trot(1.0) | sprint: 8.43 m/s, run(1.0) | sprint: 9.95 m/s, run(1.0) |
| up3 | canter: **7.60 m/s**, canter(1.0) | sprint: 8.41 | sprint: 10.66 |
| up4 | sprint: **11.57 m/s**, run(1.0) | sprint: 8.01 | sprint: 9.34 |
| down1-3 | still sprinting: 8.8 / 11.2 / 11.3, run(1.0) | 6.0 / 8.1 / 6.9, run(1.0) | 0.1 (stuck on a hill) / 9.0 / 9.6, run(1.0) |

Notes on the table:
- At the trot, `anims` also lists `idle(1.0)` beside trot(1.0), for vanilla's elk too.
- On the horse, every gait plays its own animation.
- Ridden m/s is about 136 x movespeed (walk 0.020 → 2.71, trot 0.040 → 5.43, canter 0.056 → 7.60).
- Against real horses, the walk (1.7 m/s) and the trot (3.5-4.5 m/s) are fast and the canter is at the top of 5-7 m/s. A
  real-pace set would be walk 0.0125, trot 0.030, canter 0.046, with the sprint left at 0.090.

**The down taps never reached the game.** The ladder held `walkback`, which ShotBot mapped to key -1. The hotkey is
`walkbackward`. So the mounts stayed at the sprint, ran off the lane onto the hills (the horse dismounted at z 65852,
y 120), and slowing down is untested. Every earlier ride had the same bug.

Fixes in the generator:
- The down taps are `walkbackward`, with one stop tap.
- ShotBot's `freeze` (4b771e01) replaces `rmbh taskai`: on the spawned animals, on the semitamed, and on the tamed before
  the ride.
- The lane is 11 tiles: the ladder at real speeds covers about 220 blocks.
- The stretches are 2.5 s.

scenariocheck: diag 15.9 min, ride 20.0 min.

## Ride run 38942 (852 fixes): the burro's full path works (796 passed, 14 failed)

| Step | Horse | Burro | Elk |
|---|---|---|---|
| Foal in the pen | worked | worked: `24713, 111, 65411 : 1` | - |
| Real meal (30 s) | **failed:** `No such path - hunger/saturation`. No grain anywhere in ride-h-1 or ride-h-2 | worked: `Value is: 1` | - |
| Foal recentred, shortcut 12 | setattr failed (no tree) | worked: `saturation float value set to 12` | - |
| Semitamed | never existed (cascade: 14 failures, all horse) | **worked:** `remainingSaddleBreaksRequired 14`, health 16 | - |
| Tack | not reached | **worked:** audit `attached ... slot 0 bridle2` (21:05:20) and `slot 3 saddle1` (21:05:41); slots asserted | worked: bridle 21:09:28, saddle 21:09:49 |
| Saddle break | not reached | **worked:** `mounts` 21:06:24, `dismounts` 21:06:28 (thrown after 4 s) | - |
| Tamed | not reached | **worked:** tamedburro `remainingSaddleBreaksRequired 0` | (spawned tamed) |
| Ride | not reached | **worked:** `mounts` 21:07:03, `dismounts` 21:08:30 at z 65804 | worked: 21:10:21-21:11:34 |
| Lead | not reached | **worked:** the player walked 12.6 blocks north; the burro followed 11 (65804 → 65793) | - |

Speeds (the down taps still `walkback` here, the pre-61ccffb9 yaml):
- **Burro:** trot 3.85 m/s, trot(1.0); sprint 8.45 / 8.40 / 8.43, run(1.0).
- **Elk:** trot 4.89, trot(1.0); sprint 10.85 / 10.23 (7.66 on a hill), run(1.0).

**The horse's grain was gone by the first frame** (ride-h-1, 3 s after the drop): the player stood 0.5 above it for about a
second before the cmdseq. In 852 the grain lay there and the foal did not eat in 20 s. **Fix:** the grain is dropped from the
3.5 hover, out of reach, and the foal is spawned at ~-2.9 (the same floor). The grain's item entities are logged once.

## Gait diagnosis run 39520 (walkbackward, freeze): nothing tacked or ridden (691 passed, 15 failed)

The 15 failures are the slot assertions (`wearablesInv/slots/0` and `/3`: `No such path`) and `attr mountedOn`, for all
three animals. The audit log has no attached, mounts or dismounts line.
- **Every aim missed.** All 18 lookatap/use clicks (bridle, saddle and mount, on all three) logged `crosshair on nothing`.
- **The client selected nothing, although the animals stood where 38905's did.** The burro's box centres and distances
  are identical in both runs (HeadAP 24712.87 111.99 65414.55 at 2.9 / 2.7 / 3.1 blocks; MidAP 24712.86 112.10 65413.77
  at 2.9). In 38905 those aims hit boxes 2 and 1; here nothing.
- **There are no client or bot errors**, and the start-up chat is the same as 38905's.
- **freeze:**
  - `tamedhorse ... STILL MOVING (moved 0.36 blocks in 1 s)`; tack-side shot: the horse walking, untacked;
  - `tamedburro ... STOPPED`;
  - `tameddeer-elk ... STILL MOVING (0.91)`.

  All 14 stoptask lines answered "task stop executed", and taskai was removed. The burro stopped and was still missed,
  so freeze is not what broke the aims. It did not stop the horse or the elk either.
- **Not ridden:** the down ladder, the stop tap and the new walk (this build predates d1650e13) remain unmeasured. The
  unmounted player did not move on the taps (0 blocks per stretch).

No scenario change: nothing in the scenario explains a client that selects nothing at a box it hit before. Ride 39567
(built at 21:41:25, after d1650e13: the snapshot's tamedhorse walk is 0.023) will show whether it repeats.

## Ride run 39567: our horse's taming path works end to end (829 passed, 1 failed)

The selection fault of 39520 did not repeat: all 20 aims hit the slot's box (one elk HeadAP try landed on box 2).

| Step | Horse | Burro | Elk |
|---|---|---|---|
| Grain and meal | **worked:** grain on the floor (`24713, 111, 65411 : 2`), `hunger/saturation` `Value is: 1` | worked: `Value is: 1` | - |
| Semitamed | worked: 24 breaks | worked: 15 | - |
| Tack | worked: bridle 21:47:51, saddle 21:48:12 | worked: 21:53:35, 21:53:56 | worked: 21:57:51, 21:58:12 |
| Saddle break | worked: mounted 21:48:54, thrown 21:48:58 | worked: 21:54:40, thrown 21:54:44 (the run's one failure: step 567's `attr mountedOn` at 21:54:42 answered `No such path` while the rider was being carried off at speed, 2 s before the audit's dismount; cause unknown) | - |
| Tamed | worked: 0 breaks | worked | (spawned tamed) |
| Ride | mounted 21:49:38, dismounted 21:51:02 | mounted 21:55:28, dismounted 21:56:52 | 21:58:45-21:59:51 |
| Lead | **failed:** the horse moved 1 block while the player walked 7 | partly: 3 blocks while the player walked 5 | - |

**Speeds and anims.** Each gait steps up and back down on the taps, as the anims show. Only the first stretches moved
freely.
- **Horse:**
  - up1: walk **3.14 m/s** (0.023), walk(1.0);
  - up2: trot, 3.81, trot(1.0) (it dropped 3 blocks off the lane's edge);
  - up3: canter(1.0), up4: run(1.0), down1: canter(1.0), down2: trot(1.0), down3: walk(1.0), all stuck in place at 24728
    109.5.

  It had been mounted at x+9, where the break threw it, off the levelled lane. The stop tap: stop and stop2 are the same
  spot.
- **Burro:**
  - up1: trot 3.92, trot(1.0);
  - up2-4: run(1.0), stuck at x+34;
  - down1: trot(1.0), down2: idle(1.0), down3: walkback(1.0) at 1.09 m/s backwards.

  Three taps down from sprint reach walkback with idle, trot and sprint, so the stop tap left it backing at 1.1 m/s.
- **Elk:** the same anims, but it never moved: it was spawned 2 blocks south into the burro pen's remains (y 110).

**freeze:**
- semitamedhorse STOPPED, tamedhorse STOPPED, tamedburro STOPPED;
- semitamedburro STILL MOVING 0.18, tameddeer-elk STILL MOVING 0.16.

**Fixes:**
- The tamed is not frozen: its taskai holds followleadholder.
- The mounts start on the flat lane, 8 blocks south of the start spot (settle with RIDE_DZ 8 for the tamed horse and
  burro; the elk is spawned there).
- Trimmed for time:
  - the burro's ride views;
  - the lead walk to 4 s;
  - the meal wait to 27 s.

  ride 19.96 min.

## Gait diagnosis run 43746 (freeze 90f97744, walk 0.023): the full ladder (707 passed, 0 failed)

**Freeze and aims:**
- freeze: STOPPED (0.00) for the horse, the burro and the elk.
- No aim read "crosshair on nothing". So 39520's all-miss fits the old freeze letting the animals drift.

**Tack and mount (audit log):**
- Horse: bridle on try 1, saddle on try 1, mounted on try 1.
- Burro: bridle on try 3. Tries 1 and 2, from 40 and 20 degrees, hit box 2, the neck, which covers the head from the
  front quarter. Saddle on try 1.
- Elk: bridle on try 1, saddle on try 1.

**m/s and anims per step:**

| Step | Horse | Burro | Elk |
|---|---|---|---|
| up1 | walk **3.11**, walk(1.0) | trot 3.94, trot(1.0) | trot 4.89, trot(1.0) |
| up2 | trot **5.42**, trot(1.0) | sprint 8.42, run(1.0) | sprint 10.85, run(1.0) |
| up3 | canter **7.60**, canter(1.0) | sprint 8.42 | sprint 10.87 |
| up4 | sprint **12.21**, run(1.0) | sprint 8.40 | sprint 9.87 |
| down1 | canter 4.78 (climbing 5.5 blocks), canter(1.0) | trot 3.26 (climbing), trot(1.0) | trot 5.02, trot(1.0) |
| down2 | trot 5.59, trot(1.0) | idle 0.00, idle(1.0) | idle 0.00, idle(1.0) |
| down3 | walk **3.13**, walk(1.0) | walkback 1.10, walkback(1.0) | walkback 1.31, walkback(1.0) |

Notes:
- At the trot and canter, `anims` also lists idle(1.0).
- **Every gait comes back down on the taps.** The horse goes sprint, canter, trot, walk, at the same speeds as going up
  on the flat. The burro and the elk go sprint, trot, idle, walkback: they have idle, trot and sprint only.
- **The stop tap:**
  - The horse, at the walk, stops: stop and stop2 both at 24723.33 65724.94.
  - The burro and the elk are already in walkback after down3. The tap cannot go lower, and they keep backing at about
    1.1 and 1.4 m/s.

## Ride run 43956: the whole path works for our horse and our burro (835 passed, 0 failed)

| Step | Horse | Burro | Elk |
|---|---|---|---|
| Meal (27 s, grain from the hover) | worked: saturation 1 | worked: 1 | - |
| Semitamed (freeze STOPPED) | worked: 21 breaks | worked: 13 | - |
| Tack (audit) | bridle 03:50:10, saddle 03:50:30 | 03:56:09, 03:56:29 | 04:00:21, 04:00:42 |
| Saddle break | mounted 03:51:14, thrown 03:51:18 | 03:57:18, thrown 03:57:22 | - |
| Tamed | 0 breaks | 0 breaks | (spawned tamed; freeze STOPPED) |
| Ride (mounted 8 south on the lane) | 03:52:01-03:53:32 | 03:58:05-03:59:14 | 04:01:23-04:02:32 |
| Lead (not frozen) | **worked:** the horse followed 9 blocks (65728 → 65719) for the player's 10.7 | **worked:** 10 blocks for 11 | - |

No aim read "crosshair on nothing".

**Speeds and anims after taming.** They match diagnosis 43746 to within 0.1 m/s:
- **Horse:**
  - walk 3.13, walk(1.0); trot 5.42, trot(1.0); canter 7.62, canter(1.0); sprint 12.24, run(1.0);
  - down: canter 4.82 (uphill), trot 5.50, walk 3.01;
  - the stop tap stopped it.
- **Burro:**
  - trot 3.94; sprint 8.39-8.45;
  - down: trot 3.14 (uphill), idle 0, walkback 1.10.
- **Elk:**
  - trot 4.90; sprint 10.83-10.94 (8.76 uphill);
  - down: trot 4.96, idle 0, walkback 1.33.
