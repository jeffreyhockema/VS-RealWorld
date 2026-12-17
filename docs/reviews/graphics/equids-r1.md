# Graphics push: equids, round 1

Family: feral horse (bay, black, chestnut, dun, grey, palomino; stallion / mare), horse foals (6 coats), feral burro (grey,
brown) and burro foals, semi-tamed and tamed horse and burro. The yardstick is vanilla's elk and elk calf (vanilla 1.22 has no
horse). Workflow and rubric: WORKFLOW.md. Earlier equid notes: mammals-r1.md (run 43895: Craft 2.5, light panel seams, thin
dark legs; foal Val 2.5).

## Batch 1 (offline; commits 5dddfd7, 9c2e1db, 8957cfa, fix 95ffbff)

- Coats painted on the shape in 3D (tools/assets/fauna/equid_paint.py). Each texel knows its rest-pose world position, its
  position inside its box and its face normal. So countershading, muscle highlights, points, dorsal stripe, the burro's shoulder
  cross, dapples, socks and the star or blaze all continue across box edges. There is a fresh uv atlas (2 texels per voxel, the
  elk's density) with bled gutters.
  It replaces the elk skin recoloured by luminance, which carried the elk's dark box ends, dark neck and pale patches into
  every coat.
- Model (make_equid_shape.py), still the elk's rig and names, so every elk animation and rider gait drives it:
  - stouter legs: forearm x1.35, gaskin x1.3, cannons x1.25;
  - shoulder and haunch slabs pulled in 0.45 and 0.75 voxels;
  - the Midsection as wide as the chest and rump;
  - a belly box;
  - the mane lies on the crest and falls to the off side (crest box plus drape), with a forelock;
  - a long tail from the croup: dock, hair and tip, still the elk's animated Tail element;
  - rebuilt ears (the burro's three-box elk ear came apart into loose sticks when it was lengthened).
- Foals:
  - one hoof block under each pastern;
  - a deeper, shorter muzzle;
  - a brush mane;
  - a pale belly and pale inner legs;
  - the grey foal is born dark;
  - size 1.3 (burro foal 0.85; burro adults 0.7 / 0.66, so a jack stands about 1 m at the withers).
- stylecheck entity: 0 numbers outside vanilla's bands on the adult skins after the grain fix (the grain is added against a
  floor value, so dark coats get texel steps). The foals are slightly over on flat and dens.
- Fix 95ffbff: relayout wrote textureWidth "96.0". The game refuses that ("not a valid integer"), so every equid was invisible
  in zoo run 44875. The value is now an integer, and validate.py checks every shape's texture sizes and face rotations.
- Offline sheets: reference/photos/graphics/mammals/r1/equids-b1/ (ours | elk | photo).

## In game, batch 1 (fauna-equids, run 52627, 11 min, 399 steps passed)

Shots: reference/photos/graphics/mammals/r1-game-equids-2/20261213-113004-52627-fauna-equids/ (sheet.jpg). Every shot was
opened at full resolution, then cropped and enlarged.

- The light panel seams are gone: the barrel, shoulder and rump read as one coat (bay close shot). The remaining thin light
  lines are the sunlit tops of the shoulder and haunch slabs, the same as on the vanilla elk in equids-01.
- The rump box's top still sits as a ledge above the back. The elk has the same ledge.
- The legs read as legs, no longer as dark sticks.
- Value is still flat at game distance. The belly gradient hardly shows, and in the noon sun the top faces of the light coats
  (dun, palomino, grey) wash out to cream or white. Vanilla's elk keeps a strong dark-to-light structure: dark legs and neck,
  a darker lower body.
- The mane reads as a slab (crest plus drape): a dark plank on the dun from behind, a white board on the palomino. The tail is
  also a flat slab.
- Framing: the r4 pens hold the animals, but most of them stand against the far rail facing away from the east camera. The dun
  reared at the rail. The grey burro got out over a corner (burro-grey-close). The chestnut and black horses are seen only from
  behind.

Grades (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx):

| Equid | Grades | Evidence |
|---|---|---|
| Horse bay | 3.5 / 4 / 3 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 | One coat, black points and tail; flat body value; rump ledge; jaw gap at the fence |
| Horse black | 3.5 / 3.5 / 2.5 / 3 / 3 / 3.5 / 3 / 3.5 | Seen from behind only; near-flat dark |
| Horse chestnut | partial: Sil 3.5, Det 3.5 | From behind at 11 blocks; sock and tail read |
| Horse grey | 3.5 / 3.5 / 3 / 3.5 / 3 / 3.5 / 3.5 / 3.5 | Dapples read; tops wash to white; the light mane hides the crest; dusk shot (faces camera) reads well |
| Horse dun | 3 / 3.5 / 3 / 3.5 / 4 / 3 / 3 / 3.5 | Dorsal stripe and points read; mane a dark plank; rearing at the rail |
| Horse palomino | 4 / 4 / 3 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 | Flaxen mane and tail, white sock; mane and tail are slabs |
| Burro brown | 4 / 4 / 3.5 / 3.5 / 4 / 3.5 / 3.5 / 3.5 | Pale belly and muzzle, cross, dorsal stripe, long ears: reads as a burro |
| Burro grey | partial: Sil 3.5 | Behind the fence, then out of the pen (close shot) |
| Foals, tamed forms | not yet in game | fauna-equids-foals queued as 20261213-125134-60314 (west-side second shot per pen) |

## Next (batch 2)

1. Value: a stronger countershade (darker lower third, as on the vanilla elk); top faces painted darker (x0.88, slab tops
   x0.82), so the noon sun no longer washes out the backs of light coats.
2. Mane: a thinner crest and a shorter drape with strand values, so it reads as hair rather than a plank; the tail narrower
   and tapered.
3. Black coat: more sheen and a lighter brown cast on the barrel, so it has form.
4. Framing in fauna-equids: a second shot of every pen from the west (as in the foals scenario); the burro ring r4 to r3.5,
   or a fence corner the burro cannot step.

## Batch 2 (commit 9a8ba556, offline; in game next)

These changes cover the batch 2 list above and the coordinator's notes on run 52627 ("the bay reads as a box on sticks").
All of it is done in the generators (make_equid_shape.py, make_equid.py, equid_paint.py, fauna_pens.py equids()).

- Silhouette:
  - Neck: deep at the base (grown toward the throat; the crest stays put), set 1 voxel higher on the chest, and arched
    (Neck / Neck2 / Head rotZ 50 / -28 / -16). The head is now carried at about 45 degrees instead of level.
  - Barrel: a wider Belly box runs from just behind the elbow to the flank. Under it a narrower Belly2 sits at the girth,
    so the underline steps down behind the elbow and rises toward the stifle. The belly is now at about 0.43 of the withers
    height.
  - Rump: the elk's tilted Rear box is cut down 2.6 voxels and a Croup box slopes 12 degrees over it to the tail head. The
    haunch slabs are trimmed under it, the tail leaves from the croup's end, and RearStorage (pillion, bedroll) is lowered
    with it.
  - Legs: they taper, with forearm and gaskin at x1.4 and cannon and pastern at x1.05 / 1.0. The burro is x1.3 above
    the knee.
  - Hooves: the elk toe box sat at about 45 degrees and read as a slipper. Each hoof is now one upright block (1.95 wide,
    1.6 tall) whose front wall slopes back 10 degrees, with a coronet band on top. The animal now stands on its hooves, not
    on its pasterns.
- Mane and tail:
  - The horse mane is a narrow crest strip plus three drape strands per neck box down the off side, offset in depth and
    length with gaps between them.
  - The burro's upright brush is three tufts with gaps.
  - The forelock is narrower.
  - The tail is a narrower main hank with a thin tip and two thin side strands, splayed 6 degrees.
  - The painter now matches hair by name prefix (Mane*, Forelock, Tail*).
- Value:
  - The countershade is stronger: 0.56 to 1.04 by height in the body, and a further 10 % darker below a third of it.
  - Top faces are painted down: x0.88 on the torso and croup, x0.82 on the shoulder, haunch and upper-arm slabs.
  - The black coat is warmer (60, 47, 40) with sheen 0.30.
- Atlas: face sizes are rounded slightly down. Thin hair faces had pushed the density to 1.01, past vanilla's band; it is
  now 0.98 for adults and 0.95-0.96 for foals.
- stylecheck entity:
  - Every adult is inside vanilla's bands. vd: bay 17.4, black 15.8, chestnut 14.4, grey 13.4, palomino 14.5, dun 12.9,
    burros 10.0.
  - The horse foals are 0.49-0.51 on flat (band 0.48). Changing the foal grain does not move this; the cause is the stepped
    grain.
- Framing (fauna-equids.yaml):
  - Each pen gets a broadside and a three-quarter front from 5 blocks (ShotBot orbit, fov 38, the camera's feet 1.8 above
    the animal's). The burros are shot from 4.2 blocks at a height of 1.5; the elk gets a broadside only.
  - Burro pens are r 3.
  - The dusk shots use orbit.
  - The two hand-placed close shots are gone.
  - The run has 272 setblocks and 28 shots.
- The foals run 60314 builds the working tree when it starts, so it carries these assets. Its tamed horse and tamed burro
  pens show the new adult shapes. The adult scenario is queued after 60314 has been graded.

### Batch 2b (commit a056060c): the coordinator's notes on the offline bay

- Mane:
  - The crest strip lies flush on the neck: 0.5 voxel proud and 0.9 wide.
  - The drape strands lie flat on the off side of the neck and are swung about the crest toward the ground: 4 on the
    neck, 2 short ones at the poll. Before, the poll strands stood up behind the ears like boards.
  - In the head-down eat pose nothing sticks out sideways or upward.
  - The forelock lies flat on the forehead.
- Slabs: the shoulder and haunch slabs are pulled in, so their outer faces sit within 0.2-0.3 voxel of the barrel. Their
  tops are bevelled 4 degrees inward. The leg children are carried back, so the hooves do not move (checked numerically).
- Legs: the cannons are now x1.15 (burro x1.12) and the pasterns x1.05.
- Head: the face is 10 % shorter and the head is lifted (rotZ -9). The eye sits about 3.5 voxels above the back line.
- Queued as 20261213-131923-62048 (fauna-equids, output in r1-game-equids-3), after the foals run 60314.

## Run 60314 (fauna-equids-foals; built 14:00, so the tamed forms carry batch 2b)

Shots are in reference/photos/graphics/mammals/r1-game-equids-foals/20261213-125134-60314-fauna-equids-foals/. Every PNG was
graded at full resolution.

Framing:
- The pen and west cameras sit 7-8 blocks off and 3.5 m up. Most foals had fled from the hovering camera to the far rail:
  they reared with their forefeet on the rail (grey, dun, palomino) or faced away (bay, grey burro west). The foals are small
  in the frame, so Pixel and Detail are mostly partial grades.
- The brown burro foal pen is unclear. A brown animal lies outside the ring next to another fallen one, so the foal is not
  graded.
- The tamed burro was lying down in both shots.

Grades (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx):

| Equid | Grades | Evidence |
|---|---|---|
| Foal chestnut | 3.5 / 3.5 / 3 / 3.5 / 3.5 / 3 / 3.5 / 3.5 | Walking three-quarter: blaze, sock, long foal legs read; the chest/barrel box seam shows |
| Foal black | 3.5 / 3 / 2.5 / 3 / 3 / 3 / 3 / 3.5 | Broadside (west): near-flat dark, the body reads as two boxes |
| Foal bay | 3 / 3.5 / 3 / 3 / 3 / 3 / 3 / 3 | Rear and three-quarter rear at the rail, dark points read |
| Foal dun | partial: Sil 3, Pal 3.5 | Reared on the rail; pale dun with dark points |
| Foal palomino | partial: Sil 3, Pal 3.5 | Reared on the rail; pale face |
| Foal grey | partial: Sil 3, Pal 3 | Reared on the rail; mid grey (born dark) |
| Burro foal grey | 3.5 / 3.5 / 3 / 3 / 3 / 3 / 3.5 / 3.5 | Centre of the pen: long ears, pale muzzle; legs long and thin (deer-like) |
| Burro foal brown | not graded | Out of the ring or lying; unclear |
| Tamed horse (dun, 2b shape) | 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 | Arched neck, mane strands and dorsal stripe read, croup slopes into the tail, legs taper; light seams at the chest/barrel/croup joins; faces away |
| Tamed burro | partial: Sil 3, Craft 3 | Lying down; boxy in the rest pose |

Next:
- fauna-equids-foals now gets orbit close shots like the adult scenario. Foals are shot from 3.5 blocks (burro foals 3.2), at
  fov 38 with the camera's feet 1.4 above theirs, as a broadside and a three-quarter front. The tamed burro pen is r 3. The
  hand-placed west shots are gone. The run has 272 setblocks and 32 shots.
- The foal coats need the adult value work: darker tops, a stronger lower third, sheen on the black. The burro foal's legs
  are too long and thin.
- The light seams at the trunk box joins (tamed horse) still need a fix, on the adults too.

### After 60314: light strips and foal trunks (commits 380cfb76 and 6ebb1d3b, before run 62048 started)

- Light lines along the back:
  - Cause: geometry plus lighting. Where a lower or outer box is wider than the box meeting it, a strip of its top face shows,
    and VS lights up-faces brightest.
  - The croup now overhangs the Rear's sides by 0.15.
  - The shoulder and haunch slabs and the upper arm now sit just inside the chest and croup sides. On the horse their outer
    faces are 12.19 / 12.28 / 12.20 against the chest at 12.24 and the croup at 12.39.
  - The top faces that still show as slivers (slabs, upper arm, the Rear under the croup) are painted at the side value
    (x0.62).
  - Checked in an offline render lit from above.
- Foal trunks: the calf's barrel was a narrower, lower box between the chest and the rump, a pinched waist. It now grows to
  their width and height and drops 0.45 deeper at the belly.
- Horse foals are still 0.50-0.52 on flat (band 0.48).

### Run 62048 (adults, built with 380cfb76 and 6ebb1d3b): in-game grades

Shots: `reference/photos/graphics/mammals/r1-game-equids-3/20261213-131923-62048-fauna-equids/` (untracked). Exit 0, 12 min,
436 steps passed. Every PNG opened at full resolution.

Framing:
- The orbit angles did not land as asked. The elk "side" (90) came out as a rear view and the bay "34front" (40) as a rear
  three-quarter; the chestnut, black, grey and dun came out roughly front three-quarter. The animals also move and graze
  between placement and the shot. The bay "side" is behind the rail.
- The pen shots are useful only for scale and context: most animals are at the far rail facing away.

Grades (Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx):

| Equid | Grades | Evidence |
|---|---|---|
| Horse bay | 4 / 4 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 | Rear three-quarter: smooth horse outline, warm bay with dark points, tapering legs, hoof blocks, croup slope; small light edges at the withers step and the haunch |
| Horse black | 3.5 / 3 / 3 / 3.5 / 3 / 3 / 3.5 / 3.5 | Reads dark brown, not black, and flat; the shoulder slab fronts read as diagonal plates across the chest; wide flat neck front; grazing shows the crest as two parallel stripes |
| Horse chestnut | 4 / 4 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 | Front three-quarter: long face, blaze, sock; boxy neck; the mane is on the off side and hidden |
| Horse grey | 3.5 / 4 / 3.5 / 3.5 / 3.5 / 3 / 3.5 / 3.5 | Dapples and dark legs read; slab plates at the shoulder and neck base; thin light hairlines on the barrel and haunch (clearest at dusk) |
| Horse dun | 3.5 / 4 / 3.5 / 3.5 / 3.5 / 3 / 3.5 / 3.5 | Dorsal stripe reads; from above, the off-centre crest and the dorsal stripe make two dark bars up the neck |
| Horse palomino | 3.5 / 3.5 / 3 / 3.5 / 3 / 3 / 3.5 / 3.5 | Broadside: pale flat sides; wedge fins where the upper legs and slab corners poke out of the barrel; the flaxen crest is a white bar |
| Burro grey | 4 / 4 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 | Shoulder cross, pale muzzle and belly, long dark-tipped ears read; a light edge along the belly line |
| Burro brown | 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 / 3.5 | Mostly rear views at the rail: the cross and pale muzzle read |
| Dusk (grey, dun) | outlines hold | The light hairlines show more at dusk than at noon |

Next fixes, in order:
1. The crest: centre it on the neck top and widen it so it covers the dorsal stripe; no second strip beside it. Darken the
   flaxen crest's top face.
2. The wedge fins and plates: keep the upper leg tops and slab corners inside the barrel; soften the slab fronts.
3. The neck front: break up the wide flat face.
4. The black coat: closer to black, with more sheen contrast.
5. The light hairlines: find the elements whose faces show as hairlines and fix them in the generator.

### Batch 3 (cfe0de17): the run 62048 fixes, offline

- Crest: centred on the neck top and 2.0 wide (about a third of the neck); the horse's dorsal stripe is no longer painted on
  the neck, so the dun shows one dark line, not two. A light (flaxen) crest's lit top is painted x0.8.
- Fins and hairlines:
  - The upper arm, forearm, gaskin and taper are trimmed on their outer side to 0.15 inside the trunk.
  - The barrel steps 0.12 inside the chest and rump. Before this it lay 0.02 off them, close enough to z-fight.
- Plates:
  - The shoulder and haunch slabs are faceless bones now: the legs still hang from them.
  - The elk's walk and graze swing them up to 22 degrees, which cut their corners out of the trunk.
  - A Breast box fills the chest forward to just behind the upper arms' front.
  - The walk, trot and hurt roll and yaw of the trunk boxes are damped to 0.35 of the elk's; their pitch is unchanged.
- Neck: narrower side to side (z 1.06 and 0.98, was 1.22 and 1.12), so it no longer reads as a wide flat board from the front.
- Black coat: body (46, 39, 37), sheen 0.40; (60, 47, 40) read as dark brown.
- Foal grain: a wider step spread. All 16 skins are now inside vanilla's bands; the foals' flat is 0.44-0.48.
- The offline three-quarter view shows box steps on the trunk, but the vanilla elk renders the same way there, so they are not
  a regression.
- Next run: adults, after ShotBot's orbit yaw fix.

### Runs 9333 and 15093 (coordinator verdicts)

- 9333 provisional grades: chestnut 3.75, dun 4, grey 3.75, palomino 3.5, bay 3.5, black 3.5, burro brown 3.5.
  - Pens: pits and rims, fence posts in the close shots.
  - Model: a wide wedge at the neck root, a box flap at the withers, topline steps and seams.
  - Coats: the palomino mane should be cream-white, the dun stripe stronger.
  - Batch 4 (535f9d83) answered with WorldEdit flat pens, a narrower neck, a lower breast and a gentler topline.
- 15093 (exit 1) provisional grades: dun 4, bay 3.75, grey 3.75, black 3.75, burro brown 3.75.
  - Rig, nothing was built:
    - /giveitem refuses block codes.
    - WorldEdit's mfill and mdelete belong to its tool mode ("No such function mfill").
    - The selection markers showed in the shots.
    - The site stood beside the vanilla village and tower (about 44.3701).
    - The close cameras cut heads and tails.
  - Model:
    - A vertical seam down the barrel.
    - The upper-arm box proud on the dun and bay.
    - The neck an upright slab head-on.
    - The bay's hind legs seemed to bend forward in the walk.
    - The burro's pale belly band ended in a hard line.

### Batch 5 (6139198a): the run 15093 fixes

- Pens (walled_flat_pens in fauna_pens.py), per pen:
  - The floor block is given with /giveblock first, so it lands in slot 0.
  - The floor: /we select and /we fill over two layers, the pen plus one block round it. /we delete clears the three layers
    above, then /we clear removes the markers.
  - ShotBot `pen 4 game:rock-granite oak` builds the ring, as in canids: a granite course on the floor with the fence on it,
    2 high, inner 7 x 7, no rim.
  - `pen 9` then re-registers the same centre, so each orbit still teleports the animal back to the centre. The camera stands
    outside the wall, 7 blocks off with its feet 2.6 up, looking about 24 degrees down over the rail. That is past the ring's
    corners (6.4).
  - Fov 26 for horses and the elk, 22 for burros.
  - The pens are 12 blocks apart from 44.3688, 120+ blocks south of the village.
  - Fence and rock codes were checked against the vanilla blocktypes (fence-free: type ns/ew/es/...; rock and sand from
    block/rock).
- Barrel seam:
  - The barrel sits 0.06 inside the chest's and rump's sides; flush, they z-fight. So a 0.06 strip of the chest's back face
    and of the rump's and croup's front faces was exposed, and it lit as a line.
  - Those end faces lie inside the barrel and are now off. The chest top comes down to the barrel's (it stood 0.43 above it).
- Upper arms: trimmed to 0.3 voxel ahead of the chest front (they reached 1.45 ahead). The breast box is no longer needed.
- Neck: the upper neck leans 30 degrees from vertical (was 21). The throat is 37 % of the chest width (was 40 %). The head is
  turned back the same amount, so it hangs as before.
- Hind legs:
  - Measured per frame: the horse's walk is the elk's, unchanged, and the hock points backward in every frame.
  - What read as a forward bend was the fetlock. In the swing the elk folds the hind pastern up to 27 degrees behind the
    cannon, flipping the hoof back.
  - Capped at 8 degrees in walk and trot.
- Burro belly: a per-texel dither, strongest mid-transition, and a smooth value lift. Before, the lift switched on at the
  midpoint, which made the hard line.
- Queued: adults run 20197 (r1-game-equids-6).

### Run 20197 (adults, batch 5; coordinator verdict)

- Rig: the pens, recentring and framing all work. Every horse and burro is gradable. The rig stays as it is.
- Grades: every horse coat and the grey burro 3.75, burro brown 4. The horses read as boxy goats or llamas.
- The verdict's notes:
  - A belly slab hangs under the barrel.
  - A raised plate at the withers.
  - The legs short for the barrel depth (about 0.87).
  - The upper-arm box still proud of the chest face.
  - The mane in floating strips.
  - The tail a short flat plate.
  - The jaw and cheek boxes stacked.
  - The burro's belly band edge still hard, and its ears should be 20 % longer.

### Batch 6: the run 20197 fixes

- Barrel: the Belly and Belly2 slabs are gone. The chest and barrel bottoms are level, one barrel box.
  - Horse: 0.6 deeper.
  - Burro: 1.0 deeper, which keeps its compact build.
  - Without the slab, the burro's pale band fades up the barrel side itself, dithered, so the geometric step that made the
    hard line is gone.
- Withers: the Hump boxes have no faces on the horse.
- Topline: the croup is raised so its front top meets the barrel top, and the barrel ends there. No split line or step on the
  back.
- Legs: the cannon and lower forearm are 10 % longer. With the deeper single barrel, elbow to ground is about 1.15 x withers
  to elbow. The elk is 1.19.
- Shoulder: the upper arm is trimmed 0.1 voxel inside the chest front.
- Mane:
  - One slab 0.8 voxel (1.6 px) proud of the crest, from the withers to the poll, with no drape strands.
  - The upper half runs straight from the lower slab's end to the poll. The neck's upper box sits 2 voxels forward of the
    lower box's crest at the bend, so a slab square to it read as an offset second bar.
  - The forelock is unchanged.
- Tail: two full segments (1.9 x 2.0 voxels) in the mane colour, curving out a little. It hangs from the dock to just below
  the hock, about y 9.9 against the hock's 12.2. The thin side strands are gone.
- Head: the muzzle and jaw boxes are re-centred and given one width, 0.66 of the head's, each child 0.06 a side narrower.
  The head reads as one wedge.
- Burro ears: 5.0 long (were 4.2), tip 1.2.
- Queued: adults run 24052 (r1-game-equids-7).

### Run 24052 (adults, batch 6; coordinator verdict)

- Kept: the leg length, no belly slab, the long dark hanging tail, the dun's dorsal stripe and dark points, the grey's dark
  legs.
- Horses: 4 (up from 3.75). Burros: ungradable.
  - Burro brown: its side shot showed it at the frame's top-left, on the pen wall.
  - Burro grey: its three-quarter front was hidden behind the fence palings.
- Remaining, in the verdict's priority order:
  1. The neck a thin plank tilted forward.
  2. A raised plate along the back, with a seam line.
  3. The barrel a plain rectangle.
  4. The head small for the body and high on the neck tip.

### Batch 7: the run 24052 fixes

- Neck:
  - The base is now 6.0 voxels wide (70 % of the chest) and 8.8 deep (70 % of the trunk's depth). It was 4.75 wide and
    8.1 deep.
  - The throat end is 4.6 wide, about the head's width. It was 3.2.
  - The mane stays on the top edge; its slabs re-centre on the wider boxes.
- Back: the step came from two sources, both fixed.
  - The elk's idle lifts the barrel 0.2 and drops the chest 0.2. Its gaits also pitch the two against each other, up to 7
    degrees in walk. Together they dropped the chest's top 0.34 to 0.6 below the barrel's, so the barrel stood up as a plate.
    - Fix (rigid_trunk): in every standing and moving animation the chest and barrel are now held still against the rump.
    - Their pitch is passed on to the neck and the shoulders, so the head and hoof paths stay the same.
    - Lying, sitting, dying, hurt and wounded poses keep the elk's motion.
  - The croup was matched to the barrel's highest corner. The trunk tilts a degree nose-up, so the croup's front stood 0.11
    above the barrel's back end, and the sky showed through that strip as a line. It is now matched to the barrel's back top
    corner.
- Barrel (flush_barrel):
  - The chest and barrel no longer overlap. The barrel starts where the chest ends, at the same width, so the back is one
    flush top.
  - The chest is 0.5 deeper behind the forelegs (the girth). The barrel's underline tucks up 0.5 toward the flank. The
    underline therefore steps once, about 2 px, at the girth.
  - The rump (rump): the back 42 % of the croup is a second box hinged on the croup's top edge, falling 16 degrees further.
    The rump top rounds over into the tail root in two facets.
    - That box sleeves the croup's end, 0.06 wider, so no end-face strip shows.
    - The tail head sits at its end.
- Head:
  - 15 % longer: the head box is y 1.33 (was 1.16) and the nose 1.45 (was 1.3). The head is also 10 % wider.
  - Wedge: the jaw is 0.9 of the head's width and the muzzle 0.62, so it runs from wide cheeks to a narrow muzzle.
  - The ears are 1 px taller (3.0).
- Burro: the same rigid trunk, flush barrel (girth 0.4, tuck 0.4) and rump (14 degrees).
- Rig (walled_flat_pens, flat=10):
  - The cause: in both burro pens the beach rose around the pen. The floor became a pit with the outer ground above the fence
    base, and the orbit camera (7 off, 2.6 up) stood inside that ground.
  - The floor is now filled, and everything above it cleared up to 6 over the player, out to 10 blocks.
  - The player is put back over the centre before the walls go up.
  - Every entity within 9 blocks is killed before the spawn.
  - The pens are now 18 blocks apart, so a clearing never reaches the pen before it. The dusk shots go to the new grey and dun
    centres.
  - The burro orbit cameras stand 3.6 up (eye about 5.2, 33 degrees down), well over the rail.
- Queued: adults run 27986 (r1-game-equids-8).

### Run 27986 (adults, batch 7; coordinator verdict)

- Progress: the back is one flush top with no seam plate, and the rump rounds into the tail. The brown burro's side shot is
  centred and reads as a donkey.
- Grades: bay horse 4, brown burro 4.25.
- Framing still unreliable:
  - The dun reared onto the pen wall in its side shot.
  - The grey burro's head was in the fence. The beach rises 6 blocks at its pen (player y 121 against 115). The second
    /rw tp over the levelled floor stood about 3 higher than the first, so the walls went up relative to a different height
    than the floor, and the pen was a pit.
- Model, remaining:
  - Horse neck still a slanted plank.
  - Horse face a stack of offset slabs, like a halter.
  - Horse body still a box from the front.
  - Burro head on the body with almost no neck.

### Batch 8: the run 27986 fixes

- Horse head (wedge_head): one tapered wedge in the head's own frame, every box square to it, their front faces in one line.
  - The head box: cheek and forehead.
  - The muzzle under it: 0.7 of the head's depth and 0.68 of its width, 4.2 long.
  - Its tip: a little narrower again.
  - The elk's Jaw, Jaw2 and Snout keep their names but have no faces. The nostrils and mouth stay paint.
  - The head is turned 40 degrees nose-forward about the poll. The ears are turned back by as much, so they keep their carriage.
- Horse neck: a column instead of a square slab.
  - Less deep, 7.2 (was 8.8), and longer, y 1.36.
  - More upright: 44 degrees forward of vertical (was 50); the upper neck 14 degrees back.
  - The upper neck 5.4 wide (was 4.6), so the two boxes no longer step at the join.
- Horse body (flush_barrel):
  - Girth 0.7 deeper and flank tucked up 0.7 (were 0.5).
  - The barrel 0.3 wider a side than the chest and rump (sprung ribs), so from the front it is no longer one box.
- Burro neck: longer (y 1.3), thicker (x 1.2, z 1.2), rising about 30 degrees from level (rotation 60), so the head is carried
  forward at about back height. The ears are unchanged.
- Rig (walled_flat_pens fresh=True, the canids' timing):
  - No second tp, so the walls and the floor are relative to the same height.
  - After the walls, "pen off": no recentring teleport.
  - /entity cmd e[range=60] kill, then the animal spawned at the centre.
  - 1.5 s to land, then its AI is removed where it stands (rmbh taskai) and the close shots are taken at once. The pen
    overview comes last.
  - The row starts at 44.3692 (44 blocks further north), so all nine pens sit on the flat stretch.
  - Dusk spawns the grey and the dun fresh the same way.
- Queued: adults run 31603 (r1-game-equids-9).

### Run 31603 (adults, batch 8; coordinator verdict)

- Grades: bay horse 4.0, grey horse 4.0, brown burro 4.25. The thicker neck, the single wedge head and the burro's short thick
  neck all landed.
- Grey burro ungradable: its head was through the fence rail again.
- Grey horse 34front: on the wall plinth again.
- The cause, found after the run: every pen was a pit. The all-sand floor is a falling block, and over lower ground it fell in.
- Model, remaining:
  - Horse ears read as a mule's.
  - The barrel still flat-bottomed.
  - A step where the neck meets the shoulder.

### Batch 9: the run 31603 fixes

- Horse ears: about a third of the burro's (1.6 + 0.6 tip), small and pointed, tipped a little forward.
- Barrel (flush_barrel loin):
  - The barrel's back half is a separate loin box, flush on top, its underline 1.0 higher.
  - The loin is 0.5 (one texel) narrower a side.
  - The underline now steps three times: girth (chest 0.8 deeper), belly (0.4 up), loin (1.0 up).
  - No rib spring, so chest and barrel match at their joint.
  - The barrel's back face and the rump's and croup's front faces show beside the narrower loin as real steps, so they are
    switched on.
- Neck base (neck_base): a short collar at the neck's root, 0.92 of the chest's width, sunk a voxel into the chest. The neck
  flares into the shoulders.
- Rig: a new scenario, fauna-equids-open.yaml (fauna_pens.py open_plots / equids_open), on the shot template's pattern.
  - Only the open subjects: bay and grey horses, grey burro, plus the elk.
  - Each on an open plot with no walls, 10 blocks round, 24 blocks apart from 44.3692.
  - Floor: granite under a sand top, so it can't fall.
  - Per pose: kill within 60, a fixed camera (/rw tp offset, `look` heading and pitch), the plate, then spawn at the centre.
    The AI is removed 0.4 s later and the shot taken 1.1 s after that.
  - Poses: side from due east, three-quarter from the south-east.

## Run 38676 (equids-10, open plots)

- Framing works: no walls or fences in any shot. shotcheck: 5 PASS, 2 FAIL.
  - horse-bay-side touched the left and bottom edges. The horse was frozen 0.4 s after its spawn, had already set off, and
    kept walking for the 1.1 s before the shot.
  - burro-grey-34front too small (2.6 %).
- Grades: burro accepted at 4.5 (both coats; no more burro shots). Horses (bay, grey) 4.0: the small ears landed.
- Horse, remaining:
  - Neck: the neck_base collar flared out from both sides of the neck like fins.
  - Head: from the front a square slab almost as wide as the chest.

### Batch 10: the run 38676 fixes (horse only)

- Neck: the collar is gone. One tapered neck: 6.8 wide at the shoulder (81 % of the chest), 5.0 at the throat.
- Mane: a thin strip on the crest, 1.4 wide and 0.7 proud, lying 0.5 toward the off side. No side plates.
- Head: 2.7 wide (57 % of run 38676's), deeper (5.2) and shorter, with the muzzle 2.2 and the tip 1.2.
  - A new Cheek box at the head's top and back, 0.8 wider than the face and standing 0.6 behind the jaw line, is the widest
    point. It is painted as the head.
  - The bridge (muzzle) is 0.9 of the face's width; the nostrils (tip) 0.4 wider than the bridge, with their top face on.
  - Side view: about 1.45 times as long as deep, counting the jowl.
- Barrel and legs unchanged.
- Rig: the burro is out of fauna-equids-open.yaml. The horses are shot from 8.0 instead of 7.0. open_plots gained
  freeze_ms / settle_ms (defaults unchanged); the equids use 0.15 s to the AI removal and 0.75 s to the shot.

## Run 47882 (equids-11)

- shotcheck: 5 of 5 PASS. Horse 4.25, up from 4.0: the narrower, longer head and the tapered neck work, and the grey side reads
  as a horse.
- Remaining:
  - Neck: the lower box was wider and deeper than the upper (6.8 on 4.0 wide, 7.5 on 5.6 deep), and the upper sat 2.3 below
    its crest. That made a diagonal ledge from throat to crest; in the 34front the lower box flared like the old fins.
  - Body: the rump box 0.06 a side wider than the barrel, the croup and its rounding 0.06 and 0.12 wider again, and the loin
    0.5 a side narrower. Those showed as steps at the back line and on the flank.
  - Grey: its pale mane was invisible on the grey coat.
  - Staging: the side pose's horse lay dead beside the three-quarter pose's spawn. The kill leaves a corpse.

### Batch 11: the run 47882 fixes

- Neck (match_neck): one straight box at 44 degrees. Neck2 has the lower box's cross-section (6.5 deep, 5.4 wide, 65 % of the
  chest), in line with it and 0.03 inside it, with rotation 0. A bend between equal boxes pokes corners out at the crest and
  the throat. The head turns 14 degrees further so it hangs as before.
- Body (flush_trunk): the rump is 0.03 a side wider than the barrel; the croup is 0.03 inside the rump, and its rounding 0.03
  inside the croup. The loin is 0.03 inside the barrel (was 0.5). The underline steps stay.
- Grey: mane (116, 114, 110) and tail (108, 106, 102), a step darker than the coat.
- Rig: open_plots gained purge (default off). After the kill, `/entity cmd e[range=60,alive=false] remove` clears the dead;
  the equids use it.

## Run 53583 (equids-12)

- shotcheck: 5 of 5 PASS. The straight neck has no ledge, the trunk sides are flush, and the grey's mane shows darker.
- The dead horse was still beside both 34front spawns. This build has no `/entity cmd ... remove` (the reply listed the
  subcommands: stopanim, starttask, stoptask, setattr, attr, setgen, rmbh, setlact, move, kill, birth).
- Fix: purge is now a radius. After the pose's tp, `/we select` the air over the plot centre (floor top + 1 to the camera,
  4 blocks round) and `/we delete`, which removes the entities in it (its reply counts "Entities removed").

## Closed (2026-12-13)

- Final grades:
  - Burro (grey and brown, one model): 4.5, accepted on run 38676 (equids-10).
  - Horse (all six coats, one model): 4.5, accepted on run 53583 (equids-12).
- Accepted runs:
  - equids-10: reference/photos/graphics/mammals/r1-game-equids-10
  - equids-12: reference/photos/graphics/mammals/r1-game-equids-12
- The family is closed. No further changes to the horse or burro models or textures.
- Staging, for the record: in equids-12 the side pose's dead horse still lay in the 34front frames (grey and bay).
  - `/entity cmd e[range=60] kill` leaves a corpse, and this build has no `/entity cmd ... remove`.
  - fauna_pens.py open_plots now has a purge radius, which the equids use. After each pose's tp it WorldEdit-deletes the air
    over the plot centre, taking any corpse with it.
  - It was committed (ed52fb86) but never run: equids-13 was withdrawn from the queue when the family closed. Anyone reusing
    the equids-open scenario should check it on the first run.

## Reopened: Conformation (user review of run 53583)

The user found the accepted horse "super weird". The coordinator's measurements on equids-12 bay-side:
- The neck too long, thin and upright (llama-like).
- The head small.
- The chest about 60 % of the withers' height deep, with short legs.
- The chest front a flat vertical face.
- The tail hard to see.

### Real ratios

Four side-on photos from Wikimedia Commons. They are saved in reference/photos/graphics/mammals/horse-ref/, which is
untracked:
- Red roan Quarter Horse (cropped), CC BY-SA 4.0, Betty Wills.
- Quarter Horse Buckskin (cropped), CC BY-SA 3.0, Tierpfotografien.
- Quarter Horse (REFON)-cleaned, CC BY 2.5.
- Sorraia phenotype in the Kiger Mustang mare Ciente, public domain.
- Kiger Mustang (CC BY 2.0) is kept as a head-only reference.

Method: pixel coordinates read off a 50 px grid. Every length is a fraction of the withers' height (WH, from the withers to
the ground under the forefoot):
- Chest: the withers to the girth just behind the elbow.
- Leg: the elbow (girth) to the ground.
- Body: the point of the shoulder to the point of the buttock.
- Head: the poll to the muzzle tip.
- Neck top: the withers to the poll.
- Neck angle: of the neck's centre line (mid-base to mid-throatlatch) above level.

| Photo | Chest | Leg | Body | Head | Neck top | Head / neck | Neck angle |
|---|---|---|---|---|---|---|---|
| Red roan QH | 0.48 | 0.52 | 1.07 | 0.40 | 0.61 | 0.65 | about 10° (head low) |
| Buckskin QH | 0.50 | 0.50 | 1.24 (lens) | 0.41 (head turned) | 0.60 | 0.68 | 39° |
| Palomino QH (REFON) | 0.46 | 0.54 | 1.08 | 0.30 (head turned) | 0.53 | n/a | 26° |
| Kiger mustang Ciente | 0.46 | 0.54 | 1.08 | 0.42 | 0.54 | 0.77 | 29° |
| **Real (median)** | **0.47** | **0.53** | **1.08** | **0.41** | **0.57** | **0.70** | **about 30° (10-39)** |

### Ours, before and after

Measured the same way on entityrender's orthographic side view of the bay, at idle. The coordinator's 60 % chest in the
shot counts the brown, wide top of the forearm as body.

| Ratio | Before (equids-12) | Real | Batch 12 | Off real by |
|---|---|---|---|---|
| Chest depth (to girth) | 0.49 (box), 0.62 to the visible elbow | 0.47 | 0.48 | 2 % |
| Leg (elbow to ground) | 0.38 visible | 0.53 | 0.52 | 2 % |
| Knee height | 0.38 | about 0.27 | 0.28 | under 5 % |
| Body length | 0.85 | 1.08 | 1.09 | 1 % |
| Head length | 0.34 | 0.41 | 0.41 | 0 % |
| Neck top line | 0.60 | 0.57 | 0.60 | 5 % |
| Head / neck top | 0.57 | 0.70 | 0.68 | 3 % |
| Neck angle | 49° | about 30° (coordinator: 40-50) | 35° | between the two |

### Batch 12: the conformation fixes

There is no vanilla horse to match, so the elk (our base) stays the style yardstick.

Horse:
- Legs (knees): the knee 3.0 lower (the forearm 3.0 longer, the cannon 3.0 shorter). The hock 2.5 lower and a little back:
  the gaskin is 2.9 longer along its slope, the hind cannon 2.5 shorter, and the hind hoof sits under the point of the
  buttock. The forearm is thinner (1.25).
- Body: the barrel is 4.5 longer, forward (lengthen_barrel). The girth drop is 0.4, was 0.8.
- Chest (chest_slope): the chest front 2.0 back, and a Brisket box 6 deep, tilted 15° top-forward about its lower front edge.
  The point of the shoulder stands forward under the neck, and the chest slopes back to the forearm.
- Neck: 55° from vertical (about 35° above level, was about 49°), Neck2 12 % shorter. The head is turned to hang as before.
- Head: about 20 % larger (5.6 deep, 6.0 long, 3.1 wide), the muzzle 3.6 long, the cheek 0.9 wider than the face and 0.8
  behind the jaw.
- Tail: the dock tilted 46°, was 32°, so the hair hangs clear of the buttock and hocks.

Burro: it had the same chest and legs (chest 0.60, legs 0.40 of WH), but its neck is short (0.46) and its head already
large (0.41).
- The forearm is 2.2 longer and the gaskin 2.6 longer, with the cannons kept, so the legs are longer.
- The belly drop is 0.3, was 1.0.
- The head is about 8 % longer.
- Now the chest is 0.51 and the legs 0.49.

Rig: equids-open shoots the grey burro again (from 5.5).

## Run 7193 (equids-13)

- shotcheck: 3 PASS, 4 FAIL.
  - Elk side, bay 34front, burro 34front: the animal walked a block or two before its AI came off (the run took 8 minutes
    with both rig lanes busy, against 5 before), and was cut at the frame's edge.
  - Grey side: the shot is not this world at all (a plank deck among posts, the zoo build in the other lane). Its plate is
    right, so this looks like a rig capture from the other lane's client; it is reported to the coordinator.
  - The purge works: the bay 34front pose's delete reported "1 Entities removed" (the side pose's corpse).
- Coordinator grade: horse 4.25 (up; it reads as a horse in the 3/4 front shot); the burro side is fine.
- Left for 4.5:
  - The neck still joins the body as a thin tube at the top front corner.
  - A plate stands out at the neck's base (the Brisket's top).
  - The chest front is still flat.
  - The muzzle's underside has an odd bevel.

### Batch 13

- Neck root (neck_root): a wedge on the lower neck's throat side, as wide as the neck less 0.03 a side, 3.2 deep at the foot.
  - It narrows to nothing at 0.6 of the neck's length and runs 0.5 into the chest.
  - The neck is now deepest at its base (about 0.76 of the chest's depth, across the neck).
  - Its underline meets the chest 0.38 of the way down.
- Brisket: 0.5 narrower a side than the chest (a step), its top at 0.62 of the chest's height (was 0.78), tilted 10° (was 15°).
  Its top no longer stands out at the neck's base.
- Head: the muzzle and its tip one depth (0.72 of the head's), so the jaw line is straight. The jowl stands 1.1 behind it
  (was 0.8).
- Rig: every camera about 20 % further off (elk 9.0, horses 9.5, burro 6.8 at fov 34).

| Ratio (of WH) | Real (median of 4) | Batch 12 | Batch 13 |
|---|---|---|---|
| Chest depth | 0.47 | 0.48 | 0.48 |
| Leg (elbow to ground) | 0.53 | 0.52 | 0.52 |
| Body length | 1.08 | 1.09 | 1.07 |
| Head length | 0.41 | 0.41 | 0.41 |
| Neck top line | 0.57 | 0.60 | 0.60 |
| Head / neck top | 0.70 | 0.68 | 0.68 |
| Neck angle above level | about 30° (10-39) | 35° | 37° |
| Neck depth at base / chest depth | 0.6-0.7 (coordinator) | about 0.5 | about 0.76 |

## Run 14240 (equids-14)

- shotcheck: 7 of 7 PASS. Every subject is whole and in frame at the new camera distances.
- The purge took the side pose's corpse out before every 34front spawn ("1 Entities removed" each time).
- The run exited 1, but not for anything in the shots. Rig lane 2 marked every `shot:` step "FAIL 0 KB", yet all 14 PNGs are
  written (0.8 to 1.6 MB each). This looks like a lane-2 harness check that runs before the file is flushed.
- My read: the horse's neck is now deepest at its base and flows into the breast. The 3/4 front shots read as a horse, and
  there is no plate at the neck's base. The Brisket and NeckRoot show as a slightly lighter front panel in the grey 3/4.
  The burro is unchanged from equids-13 and reads fine.

## Run 14240 verdict and batch 14 (run 20331, equids-15)

- Coordinator on equids-14: horse 4.5, ACCEPTED. The neck is deep at the base and arched, the head in proportion, the chest
  bevelled, and the legs longer than the chest is deep. Optional: the barrel read 10-15 % long for the withers' height.
- Batch 14: the barrel 3.0 longer than the elk's instead of 4.5. Body length (point of the shoulder to the point of the
  buttock) is now 1.01 of WH, was 1.07. Nothing else changed.
- Run 20331: 5 PASS, 2 FAIL, both staging rather than the model.
  - The bay side walked to the left edge before its AI came off.
  - The burro's 34front spawn faced the camera end-on (2.4 % of the frame).
  - The grey side, standing square side-on, shows the shorter barrel: body about equal to the withers' height. No
    regressions in the other shots.

| Ratio (of WH) | Real (median of 4) | Batch 13 (accepted, equids-14) | Batch 14 |
|---|---|---|---|
| Chest depth | 0.47 | 0.48 | 0.48 |
| Leg (elbow to ground) | 0.53 | 0.52 | 0.52 |
| Body length | 1.08 (coordinator: about 1.0) | 1.07 | 1.01 |
| Head length | 0.41 | 0.41 | 0.41 |
| Neck top line | 0.57 | 0.60 | 0.60 |
| Head / neck top | 0.70 | 0.68 | 0.68 |
| Neck angle above level | about 30° | 37° | 37° |
| Neck depth at base / chest depth | 0.6-0.7 | about 0.76 | about 0.76 |
