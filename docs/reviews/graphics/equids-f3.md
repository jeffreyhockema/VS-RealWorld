# Fauna rework round 3: feral horse and burro (equids)

Brief: FAUNA-REWORK-2026-12-21.md, section "equids". Before: horse 3.6-3.7, foal 3.5, burro 3.6 (gallery 2026-12-21: one deep
rectangle on post legs, the neck low so the head hangs in front of the chest; the burro the same box with little contrast).
Codes, variants, texture keys, drops, spawn rows, AI, sounds and animation codes are unchanged.

Files (all `tools/assets/fauna/`):

- make_equid_body.py (new): the body, rebuilt the vanilla way; make_equid_rig.py now imports it (the old flush-box
  `horse_body` is gone). Rig parts may take `rx` (a sideways tilt, leaves only) for the ears and the slabs.
- make_equid_coat.py (new): the coat painter, rewritten; make_equid.py's old `coat_painter` is gone.
  make_equid.paint_skin calls the new one and keeps the cut strand ends of the mane's fall and the tail transparent.
- equid_paint.paint: a paint function may now return RGBA. The bobcat imports this module; its painter returns RGB and is
  unaffected.
- make_equid.write_entities: keeps the `attributes.biorealm` that tools/assets/biorealms.py writes into our entity files. A
  plain rebuild used to drop it.
- make_equid_sheet.py (new, offline sheets: views, coats, flat, anim, tack) and make_equid_tackfit.py (new: vanilla's elk tack
  hung on our shape, offline). Sheets go to reference/photos/graphics/horse/f3-offline/ (untracked).
- make_equid_scenario.py `f3` writes tools/clientrig/scenarios/fauna3-equids.yaml.

## What vanilla does (elk female, moose adult), and what was taken

| Vanilla | Here |
|---|---|
| The trunk is three boxes at their own angles (moose: rear -6, midsection +8, chest -5). The midsection is the widest (9 against 8 and 10). | The hindquarters fall 4 degrees to the tail. A croup cap falls 9 degrees. The barrel's back dips behind the withers. The belly box (9.6 wide, the spring of rib) rises to the flank under the saddle's flaps. A breast stands forward of the chest and slopes back between the forelegs. |
| The shoulder and haunch are slabs 3 thick, proud of the trunk and tilted (rotX 3, rotZ -10). | The scapula is a slab 1.3 thick, proud by about a voxel, tilted 24 degrees back to the withers. It is wider than the forearm and splayed 3 degrees out at the foot. The hip slab runs from the point of hip to the buttock and down over the stifle, tilted 7 degrees. |
| The legs come in angled parts with visible joints, and the hoof is two small angled boxes. | Fore: a muscular forearm tapering to a flat knee, a fine cannon, a fetlock bump, a sloped pastern and the hoof. Hind: the thigh, a gaskin sloping back 15 degrees to a pointed hock, an upright cannon, the fetlock, the pastern and the hoof. |
| A deep neck (moose 9.4 deep, then 7.4), each box narrower than the one behind it. | The neck rises from the withers in two boxes, 8.2 then 4.3 deep and 5.8 then 4.2 wide. The crest is steeper at its base. The upper neck is narrower than the skull, so no ledge crosses the head. The poll is 1.31 WH up and 0.50 WH ahead of the withers; the Steens dun in photo 01 measures 1.29 and 0.54. It was 1.19. |
| The head is built from angled pieces, the ears thin and set at an angle. | Forehead, a round jowl wider than the skull, a narrower face, the soft muzzle with dark nostril slots, the chin. The ears are 0.6 thick, splayed 14 degrees outward and 3.4 voxels long. The eye is 2x2 on the skull's corner, with a lid line and a warm glint. |
| Paint: every face is shaded as a volume, light in its middle and falling off hard to its lower and rear edges. The belly and the legs are far darker than the back. Fur shows as short strokes. | Paint does the same per face. On top of that, one vertical ramp over the animal (belly 0.58 to back 1.34 of the coat). The slabs get a lit front rim and a dark rear edge and foot, the legs an AO band under the body. The fur is 1-texel strands over a 2x2 blotch. |

No vanilla pixel or box is copied.

## Kept

- The tack hosts: Rear, Midsection, Chest, Hump and Head stay faceless frames placed by the same landmarks (the withers' back
  and the top of the back are unchanged; the head frame follows the poll and the face line). Offline tack fit:
  f3-offline/tack.png. The saddle, blanket and bags sit on the back as before, and the bridle sits on the head. The scapula's top
  corner lies under the saddle's front flap. The reins still rise behind the poll, a known blemish from round 2.
- The animation element names. The gaits are unchanged; the graze was re-solved by search on the new neck: horse 100/0/-20,
  foal 106/0/-75, burro 97/10/-45, burro foal 97/0/-70, with the muzzle 0.55-0.63 over the grass. Filmstrips:
  f3-offline/anim.png.
- The coat colours and marks. The bay is a step lighter (134, 77, 46). The burro's pale belly, muzzle and eye ring are now
  strong and keep their light under the shading. The ring is narrow, not a white disc.

## Checks (2026-12-21, before run 1)

- shapecheck: rc 0 for all four shapes.
- densitycheck equid: 0 findings.
- assetcheck: 0 orphans.
- Colour maps: none added.
- validate.py: 1 problem, not ours (hoe-slab lang key).
- stylecheck entity equid: 0 numbers outside vanilla's bands. vd 9-18; the black and the bay are the farthest, at 17.6 and 16.1.
- stepcheck, equid lines only (kept, anatomy):
  - "Cheek beside Skull, +0.29 out": the jowl is meant to stand wider than the forehead.
  - "Jaw plug narrower than Skull by 0.77": the chin under the face.
- scenariocheck fauna3-equids.yaml: 15 spawns, 0 unknown, estimated 13 min (estimates run 20-30 % high).
- `git diff --stat` after the rebuild: our shapes, textures and entities only. In the entities only `eyeHeight` changed
  (1.62 → 1.77 adult horse, 1.02 → 1.06 foal), from the higher head.

## Self-grade (offline only; offline grades ran about 0.1 high in round 2)

| Line | Horse | Foal | Burro | Evidence and weakest point |
|---|---|---|---|---|
| Silhouette | 4.2 | 4.0 | 3.9 | The neck rises from the withers, the head is carried high, the hock is angled. The back and belly are still nearly straight lines. The burro's body is still a box. |
| Palette fit | 4.3 | 4.2 | 4.3 | stylecheck all in band. |
| Value and contrast | 4.1 | 4.0 | 4.2 | Belly to back ramp, per-face falloff. Still less dark-edged than the elk side by side. |
| Pixel style | 4.2 | 4.2 | 4.2 | One grid; strokes and blotch. |
| Detail and identity | 4.2 | 4.0 | 4.2 | Bay points, star, dun stripe, grey dapples, flaxen palomino mane, mane fall; the burro's pale muzzle and ring, cross, long ears. |
| Model craft | 4.0 | 4.0 | 3.9 | Slabs and joints read. The croup cap is a visible ledge from above. There is a gap at the foot of the scapula in 3/4. |
| Animation | 4.0 | 4.0 | 4.0 | Filmstrips only. The graze head is tucked a little under. |
| In context | - | - | - | Needs the run. |

Not checked: anything in game, including mounting and riding. The ride test (fauna-equids-ride.yaml) has not been run on
this body, and nothing here is "done" until it has.

## Run 1

fauna3-equids.yaml, output reference/photos/graphics/horse/f3-1:
- the wolf yardstick, side;
- the bay stallion, side and 3/4 front;
- the grey mare, side;
- the bay foal, side and 3/4 front;
- the grey burro jack, side and 3/4 front;
- the grey burro foal, side.

Queued as run 20261221-141008-3228-fauna3-equids (commit 2930132d).

### Run 1 graded (coordinator; wolf yardstick about 4.7, same light)

Bay stallion 3/4 front 4.1, grey mare side 4.0, bay foal 3/4 front 4.0, burro jack 3.9, burro foal 3.9. The fault: the trunk is
a straight-sided box (flat back, straight belly, no barrel), and the shoulder and hip slabs read as vertical planks on the
sides. The bay stallion's and the bay foal's side frames were empty sand.

## Round 2: the trunk (all four forms)

Checked side by side with the Steens dun (photo 01) at every step (offline, scratch renders; f3-offline/views.png).

- Top line: the chest's top rises 6 degrees forward into the withers. The barrel's back dips 1.3 voxels behind them, under the
  saddle. A new Loin box rises 10 degrees from the dip to the point of the croup over the hip. The Croup then falls 19
  degrees to the tail's root, and the tail's root follows it. BodyRear sits under the croup and falls 15 degrees to the
  buttock. stepcheck allows no more than 0.75 of croup ledge above it; at 7 and 12 degrees it failed with 1.27 and 1.07.
- Underline: the old belly box has been split in two. The girth runs from the elbow under the middle; it is 1 voxel deeper
  than before and its front lifts 3.5 degrees toward the elbow. The Flank rises from the middle to the stifle (2.9 voxels of
  tuck). Both stay 9.6/9.2 wide under the saddle's flaps, for the spring of rib.
- Shoulder: the scapula is now built from its two ends. It runs from under the withers down and forward to the point of the
  shoulder at about 47 degrees, 3.9 wide and inside the chest's front. A new Humerus slab runs from the point of the shoulder
  back down to the elbow. Together they make the horse's shoulder triangle instead of one upright plank.
- Hindquarter: the hip slab now lies along the line from the point of the hip to the point of the buttock, its top edge under
  the croup. A new Thigh slab runs from the buttock down and forward to the stifle. It is a child of the thigh, so it swings
  with the gaits. From the side the quarter reads as a round mass, no longer a vertical plank.
- Coat painter: the new boxes are painted with their families (Loin and Flank as trunk; Humerus and Thigh as slabs). The dun
  stripe runs over the Loin.
- Rig: in each pose the animal is now teleported back onto its mark a second time, still from AWAY, 1.2 s after the spawn
  and before the camera comes down. This is for the empty side frames: in run 1 the foal was far off at the top of its frame
  after the first teleport.

Kept: element names for the animations and the tack hosts. The landmarks are unchanged. The saddle's seat still sinks into
the back (its seat spans 23.2-27.0 over a back at 25.5), so there is no gap at the dip. The gaits and the graze are unchanged;
see f3-offline/anim.png.

Checks:
- shapecheck rc 0 (4 shapes).
- densitycheck 0 findings.
- assetcheck 0 orphans.
- stylecheck 16/16 ok.
- validate: 1 problem, not ours (hoe-slab).
- stepcheck: the same two head lines as before, both kept, and nothing new.
- scenariocheck: 15 spawns, 0 unknown, estimated 14 min.
- Entities: only hitboxSize.y changed (horse 1.57 → 1.62, burro 1.13 → 1.16). The withers now stand higher by the chest's
  tilt.

Queued as run 20261221-143147-7392-fauna3-equids (commit 4f17b3f8), output reference/photos/graphics/horse/f3-2.

Self-grade (offline): silhouette horse 4.3, foal 4.1, burro 4.1. The barrel, the dip and the croup read. The slabs still
show box corners: the top corner of the scapula stands just above the withers, and the hip slab ends in a small step before
the buttock. All other lines are as in run 1. Not checked: in game, riding.

### Run 2 graded (coordinator)

Grey mare side 4.1, bay stallion 3/4 4.15, bay foal 3/4 4.05, burro jack side 4.0. The trunk work shows: the dip behind the
withers, the round croup, the barrel and the tuck-up. New largest fault: the limb slabs (scapula, humerus, hip, thigh) read
as four outlined armour plates. Vanilla's wolf has one big, simple shoulder slab and one haunch slab, flush at the top and
proud only at the rear and foot. Lost again: the bay stallion side and the bay foal side (empty sand), and the burro foal
side (only its rear edge). The chat shows each animal alive and in range before the shot, so it walked off its mark.

## Round 3: the slabs

- One shoulder slab instead of scapula plus humerus. It is 5.4 wide and runs from under the withers down and forward to the
  point of the shoulder and the arm, at about 33 degrees from upright.
- One quarter slab instead of hip plus thigh. Its top edge runs along the line from the point of the hip to the point of the
  buttock, and it reaches down over the thigh to the stifle. It stays on the body: in the canter and run strips the thigh
  swings under it without showing through.
- Both are nearly flush now. The outer face sits 0.1 proud at the middle and tilts out 1.2 degrees, so the top is flush and
  the foot is about 0.2 proud (under half a texel). Before, they stood about a voxel proud.
- Paint: the slabs use the trunk's value. Their top-edge darkening is gone, and the foot shadow is lighter (0.34 → 0.18).
  The muscle now reads from a light front rim and a dark rear edge (0.30). Their top faces are at the side's value (0.86).
- Rig: freeze() is now `/rw freeze <code> 96`, the cats agent's fix (WORKFLOW, "Freezing an animal"). The old stoptask and
  rmbh freeze left the walk controls set. The second teleport back onto the mark stays.

Checks:
- shapecheck rc 0 (4 shapes).
- densitycheck 0 findings.
- assetcheck 0 orphans.
- stylecheck 16/16 ok.
- validate: 1 problem, not ours (hoe-slab).
- stepcheck: only the two kept head lines.
- scenariocheck: 15 spawns, 0 unknown, estimated 13 min.
- Entities unchanged this round.

Self-grade (offline): model craft horse 4.2, foal 4.1, burro 4.1. The two slabs read as quiet muscle masses. Weakest: the
quarter slab's lower rear corner makes a small step behind the thigh, and the shoulder slab's edge is still a straight
diagonal line. Not checked: in game, riding.

Queued as run 20261221-145036-8981-fauna3-equids (commit bdbcdf06), output reference/photos/graphics/horse/f3-3.

### Run 3 graded (coordinator; wolf 4.7)

Bay stallion side 4.25, 3/4 4.2; grey mare 4.2; bay foal 4.15; burro jack 4.1; burro foal 4.1. `/rw freeze` fixed the empty
frames. Remaining fault, on all four forms:
- The shoulder still reads as a panel laid over the trunk, with a hard vertical step in front of the chest.
- Behind the withers there is a notch where the panel's top edge stands above the back slab, so the back looks
  saddle-dipped and stepped.
- The same edge shows at the top of the haunch.

## Round 4: shoulder and topline (all four forms)

- One continuous top line. The chest's top now starts at the back's height (0.8 below the old chest top) and rises 2 degrees
  forward. Before, its rear top stood 1.15 above the barrel: that was the notch. The withers are the neck's base, which
  reaches back over the chest.
  - The Loin's angle is now solved so its front meets the barrel's back. It rises about 4 degrees to the point of the croup.
  - BodyRear now starts under the loin (X 5.5, it was 4.0) at a lower top, and falls 13 degrees. Its front-top corner had
    made a step up at the loin. The Barrel reaches back to X 6.0 to close the gap.
  - The back dip is now 0.8 (it was 1.3).
- Slabs sunk inside the trunk. Each slab leans out: its outer face sits inside the trunk's face at the top and 0.22 proud at
  the foot, so only the lower outer bulge shows.
  - Shoulder: 0.4 inside at the top. Its top end is now 2.8 below the back (it was 1.8), so no corner rises to the top line.
  - Quarter: inside the croup's narrower face at the top. Its top edge is now 2.6 below the back (it was 2.0).
  - The lean pivots on the slab's own plane, not on the body's middle line.
- Chest front tapered into the neck. The chest box's front moves back from X -12.8 to X -10.8. A new Neck Base box (on
  BodyChest, 7.2 wide, between the neck's 5.8 and the chest's 8.6) lies along the neck base's underside, 2.2 deeper. The
  neck now runs down into the breast in steps instead of ending on a flat face. It is painted as neck.
- Entities: hitboxSize.y went from 1.62 to 1.56 (horse) and from 1.16 to 1.12 (burro), because the withers are lower now.
  No other change.

Checked:
- Offline side views beside the Steens dun.
- Tack fit: the saddle, flaps and bags sit on the back.
- Filmstrips: the gaits and the graze are clean, and the static Neck Base does not show when the neck is down.
- shapecheck rc 0 (4 shapes).
- densitycheck 0 findings.
- assetcheck 0 orphans.
- stylecheck 16/16 ok.
- validate: 1 problem, not ours (hoe-slab).
- stepcheck: only the two head lines we kept.

Self-grade (offline): silhouette horse 4.3, foal 4.2, burro 4.2; model craft 4.2 / 4.2 / 4.1.
- Weakest: from 3/4 front the chest's side still ends in a vertical front edge (a box corner), and the Neck Base makes a small
  step above the breast.
- Not checked: in game, riding. The burro's mane is untouched (next round).

Queued as run 20261221-151335-10664-fauna3-equids (commit 05bd6d4e), output reference/photos/graphics/horse/f3-4.

### Run 4 graded (coordinator)

Bay stallion side 4.3, 3/4 4.2; grey mare 4.25; bay foal 4.2; burro jack 4.15; burro foal 4.1. The topline now reads as one
line. The fault for round 5 is the neck:
- The throat is a staircase, with a notch at the head and a second at the Neck Base.
- The neck is as thick at the poll as at its base.
- From 3/4 front, the chest still ends in a vertical box corner.

The ride test was asked for this round as well.

## Round 5: the neck (all four forms), and the ride check

- **One throat line.** The neck's underside is now one straight line. It runs from the point of the breast (X -14, Y 21) up
  to the throatlatch, which is now on the upper neck's lower edge, 1.2 back from its front.
  - Two throat pieces have their floors on that line: Neck Base (the lower 45 %, 7.2 wide, flaring into the chest) and
    Throat (the upper part, 4.0 wide). Both are children of Neck.
  - Each neck box's depth is cut until its lower front corner sits at least 0.25 above the line, so nothing steps below
    it.
  - The jowl's back corner now lies inside the upper throat. The jaw's lower edge meets the throat line at an angle, with no
    second step.
- **Taper.** The upper neck is now 0.58 as deep as the base (4.8 against 8.2). The throat line closes on the crest toward the
  head, so the neck narrows behind the jaw and widens into the shoulder.
- **Neck Base.** It is now the throat's lower piece on the same line, no longer a separate box.
- **Chest corners.** Each front vertical edge of the chest and of the breast now has a rolled slab: Chest Bevel and Breast
  Bevel, L and R.
  - The cut runs from 1.6 in on the front face to 1.1 back on the side face, at 35 degrees. Each slab is 1 thick, its
    outer face on the cut, tilted with its parent and turned about its own centre.
  - The rig now takes `ry` on leaf elements.
  - I checked the angle in a top view: the first sign stood the slabs out as fins, so I flipped it.
- Coat: the bevels are painted as trunk.

**Kept:** codes, texture keys, animation codes, keyframe element names, the tack frames and landmarks, nesting depth
(shapecheck rc 0). The entity files are unchanged this round.

**Known, not this round:** in the graze, the base of the neck rises above the withers as a box. It has done so since
round 1.

**Checks:**
- shapecheck rc 0 (4 shapes).
- densitycheck 0 findings.
- assetcheck 0 orphans.
- stylecheck 16/16 ok.
- validate: 1 problem, not ours (hoe-slab).
- stepcheck: only the two head lines we kept.
- Tack fit and filmstrips: offline, clean.

**Ride check:** make_equid_scenario.py `ride3` writes tools/clientrig/scenarios/fauna3-equids-ride.yaml.
- It spawns a tamed bay horse and a tamed grey burro directly and freezes each with `/rw freeze`.
- It puts on bridle2 and saddle1 and asserts the wearablesInv slots, then takes the saddle from the side.
- It mounts and asserts mountedOn.
- Shots: the rider's view, then the rider from the side and from both 3/4 quarters.
- Then the gait ladder: walk, trot, canter, gallop and back down, with ms marks and anims. Then turns, stop and dismount.
- Estimated 14 min. ride() now also takes the two 3/4 shots, which changes the older ride and diag modes too when they are
  regenerated.

Self-grade (offline): silhouette horse 4.35, foal 4.25, burro 4.2; model craft 4.25, 4.2, 4.15.
- Weakest: from 3/4 the bevel reads as a narrow strip, not a round breast. The burro's neck is deep at the base (true to
  burros). The burro's mane is untouched (next round).

Queued as run 20261221-154722-13457-fauna3-equids (output reference/photos/graphics/horse/f3-5) and ride check 20261221-154727-13471-fauna3-equids-ride (output reference/photos/graphics/horse/f3-5-ride), commit 981326d9.

### Run 5 graded, and the ride check (coordinator)

Art: bay stallion side 4.35, 3/4 4.25; grey mare 4.3; bay foal 4.25; burro jack 4.2; burro foal 4.15.

Ride check 13471: all 553 steps passed, with no exceptions. Both animals took bridle and saddle, and mountedOn held through
the gaits. The horse is good. On the burro, all three outside shots showed the rider with no burro under them, and the
rider view showed no ears, mane or reins.

## Round 6: the burro under its rider; burro mane and the tails

**The ridden burro. Finding: it is there, below the frame. Not a render fault.**
- In ride3-b-7-outside-side the burro's ear (grey, dark tip) and a strip of brown leather show at the lower edge, in front
  of the rider's knees. The overhead camera frames the rider's head and seat. The horse's head stands above its seat and
  shows; the burro's head is carried at about seat height and falls below the frame. In the rider view the burro's ears are
  about 50 degrees below eye level, outside a 70 degree field of view.
- The client log has no render or attachment warnings, only weatherSim null-region warnings.
- Against the released 0.930.0-pre.1 (af240e7f, read with `git show`, no checkout):
  - The Rider and Rider2 seat points and MidAP are at the same place in the burro and horse shapes. Only HeadAP, FaceAP and
    rope moved, with the higher head.
  - tamedburro differs only in eyeHeight (1.02 → 1.06) and hitboxSize.y (1.13 → 1.12).
  - I did not run the released build in game.
- Re-run: ride() now adds a wide shot looking down 40 degrees on the mount from the side (outside-down, fov 60). It also
  logs the mount's and the player's positions while mounted (`/entity locateg`).

**Burro mane.** The mane strip is now a low base (0.55 of the mane's height), pale at the roots (the coat a step lighter).
Tufts of uneven height stand on it, 0.78 to 1.12 of the mane's height, about one per voxel, alternately narrower and leaning,
dark from a little above their foot. The top edge is ragged in outline. I first tried cutting texels out of the strip, but
that showed the box's hollow inside.

**Tails.**
- Horse: the hank is widest under the dock (Tail 2.2 wide, Tail2 3.0) and narrows to Tail3 (2.4), with no step to the side.
  - It darkens toward its end: Tail2 from 0.94 to 0.84, Tail3 from 0.86 to 0.66. Before, the end was the lightest part (the
    pale tip).
  - The ragged end is cut deeper (up to 0.36 of Tail3) and its underside is thinned.
- Burro: the cord is thicker at the dock (1.8) and tapers (1.3). The switch is fuller (1.5 deep, 1.3 wide), dark, with the
  same ragged end and a darker underside.

**Kept unchanged:** codes, texture keys, animation codes, keyframe element names, the seat and mount points, nesting depth
(shapecheck rc 0). The entity files are unchanged this round.

**Checks:**
- shapecheck rc 0 (4 shapes).
- densitycheck 0 findings.
- assetcheck 0 orphans.
- stylecheck 16/16 ok.
- validate: 1 problem, not ours (hoe-slab).
- stepcheck: only the two head lines we kept.
- Filmstrips and tack fit (offline): clean.

Self-grade (offline): detail and identity burro 4.3 (the brush mane reads as hair), horse 4.3. The other lines are as in
round 5.

Queued: ride check 20261221-162625-16051-fauna3-equids-ride (output reference/photos/graphics/horse/f3-6-ride), then art 20261221-162628-16065-fauna3-equids (output reference/photos/graphics/horse/f3-6); commit 8cb4018e.

### Run 6 graded (coordinator)

Art: bay stallion side 4.35, 3/4 4.25; grey mare 4.3; bay foal 4.25; burro jack 4.3; burro foal 4.2. Ride check 16051: the
outside-down shot shows the burro under its rider. The ride question is closed.

The fault for run 7 was the barrel, on all horses and burros, adult and foal. The trunk is a box with sharp corners. From
3/4 front, the shoulder and chest are flat walls that meet at a hard edge. From the side, the belly is a flat bottom with a
step at the girth.

## Round 7: the barrel rolled (the whales' octagon)

**Method.** I added `rolled()` to make_equid_body.py. It builds a trunk box with its edges rolled off, the way
make_whales_f3 bilge() and back_roof() do:
- The box is cut short at each rolled edge.
- A narrower cap ("<box> Top" / "<box> Under") fills the middle back up to the old line.
- On each side, a plank ("L <box> Roof" / "L <box> Bilge") lies across the cut corner. Its outer face runs from the cut
  on the side to the cut on the top. Its thickness is a·sin(angle) + 0.25, so it fills the corner and its back lies
  inside the box.
- The faces under the planks are kept. Only each plank's inner face is hidden.
- Each plank is a leaf child of its box with the box's own pitch. Its roll is a pure rotationX in the box's frame, about
  its own centre.
- The box keeps its old rotation origin, so the animations turn it exactly as before.

**Where.**
- Back (upper long edges):
  - Barrel: a 1.5 cut at 45°.
  - Loin: 1.2 at 45°.
  - Croup and BodyChest: 0.74 down the side and 1.2 or 1.5 across the top. These two are flatter because no taller box
    stands beside their caps, and stepcheck allows a box to rise at most 1.5 texels on another.
- Belly, girth and flank (lower long edges): a bilge cut of 0.22 of the belly's width at 45°, which leaves a flat belly
  about half the body's width.
  - The spring of rib (the belly 0.5 wider than the barrel) used to be a hidden-top ledge. Its upper edge is now rolled
    out over 1.8 of the side (about 15°), so it reads as a bulge, not a shelf.
- Underline:
  - The belly's lower front edge is rolled up into the chest ("Belly Point").
  - The line now rises to the stifle in three pieces instead of one sharp turn:
    1. Belly, 3.5° falling to the rear.
    2. A new Midbelly, rising 12° from X -2.2 to 2.4.
    3. The flank, rising about 28° (it was 25° at one kink).
- Chest front, where "the shoulder and chest are flat walls":
  - The round-4 bevels lay inside the box, so the box's corner stayed and showed only as a narrow strip.
  - Now the box itself starts further back. A narrower "<box> Front" fills the middle, and the bevel planks fill the
    corners for real.
  - Cuts: the chest 2.0 at 45°, the breast 1.6 at 35°, and the belly front 1.2 at 45° (new Belly Bevel).
  - The breast's lower long edges and its lower front edge (Breast Point) are rolled too, so the point of the breast curves
    under between the forelegs.
- Scapula: its top end is 0.6 lower, so it stays under the chest's rolled edge. Before, its top corner poked through the
  roof.

**Coat.** The planks and caps are painted as trunk (make_equid_coat.root()), with these values:
- Roof planks: 0.90 to 1.0, lighter toward the back.
- Bilge planks: 0.64 to 0.78, darker toward the belly.
- The spring's roll: the side's own value.
- Bevels: between the front and the side.
- Points: 0.70 to 0.82.

Boxes with a rolled top lose the dark band along their top edge. The dorsal stripe and the burro's cross carry onto the
caps. uvalpha: every texel of every new face is painted. The only clear texels are Tail3's ragged ends, which are
intended.

**Kept:**
- Codes, texture keys, animation codes and keyframe element names. The new elements are leaves, and Midbelly is a new
  leaf box.
- Nesting depth: shapecheck rc 0.
- The entity files are unchanged. make_equid.stats now counts the back's caps, so hitbox and eyeHeight stay as before.
- Seat and tack: every attachment point is identical to round 6 (max move 0.0000). Against 0.930 (af240e7f), Rider,
  Rider2, MidAP and the other trunk points are in the same place. Only HeadAP, FaceAP and rope differ, from the earlier
  head rework.
- The offline tack fit is unchanged. No ride re-run is needed.

**Checks:**
- shapecheck rc 0 (4 shapes).
- densitycheck 0 findings.
- assetcheck 0 orphans.
- stylecheck 16/16, 0 numbers outside the bands.
- validate: 1 problem, not ours (hoe-slab).
- stepcheck: only the two head lines we kept.
- scenariocheck OK (about 13 min).

Queued: art run 20261221-171926-19911-fauna3-equids (output reference/photos/graphics/horse/f3-7); commit 1523d404. No ride re-run: the seat and saddle fit did not move.

### Run 7 graded (coordinator)

Art scores:
- Bay stallion: side 4.35, 3/4 4.3 (was 4.25).
- Grey mare: 4.3.
- Bay foal: 4.25.
- Burro jack: 4.35 (was 4.3).
- Burro foal: 4.2.

The fault for run 8 is the shoulder and hip plates, on all horses and burros, worst on the grey mare and the burro foal. They lie on the rounded barrel as flat plates. Their edges catch the light as long pale diagonal lines, and their corners stand off the body.

## Round 8: the shoulder and hip sunk into the barrel

**What made the lines.** I identified the parts in colour-coded renders:
- The Scapula's front edge and rear edge showed as lines, and so did the Hip's lower edge.
- The long pale diagonal across the flank was the belly's spring-of-rib roll (round 7). It spread the 0.5 step out from the barrel over 1.8 of the side and faced up about 15°, so it caught the light.
- On the burro foal, the Hip's front lower corner stood out under the flank as a spike.

**Plates.** A new `plate()` helper in make_equid_body.py replaces `slab()`. Each plate is turned as one rotation matrix and written out as the game's X @ Y @ Z angles by `turned()`.
- The outer face is tilted two ways, so the top edge and the rear edge lie under the trunk's surface.
- Only the front lower part stands proud: at most 0.5 at its corner.
- The front, lower and rear edges are rolled at 45° by planks (the rolled-slab method): "<plate> Roll", "<plate> Foot" and "<plate> Rear".
- Scapula: its centre sits 0.1 inside the trunk's surface. Its front is sunk 0.2 deeper than its rear, so it follows the chest's bevelled corner. Its foot is 0.4 proud.
- Hip: its centre sits 0.3 inside the surface. It falls 0.4 toward the buttock and 1.2 toward the croup. It now starts 0.6 behind the point of the hip.
- Foals have the plates at half depth (plate_k 0.5). Their quarter is shorter (quarter_h 2.2 rather than 3.6) and starts 1.2 behind the point of the hip, so the masses are rounder and less defined.
- The lower end of each plate stays over the arm and the stifle. Joint names and pivots are unchanged: Shoulder and Haunch carry the plates as before, and neither plate is animated.

**Spring of rib.** The belly is now 0.2 wider than the barrel on each side, not 0.5 (belly_w 9.0). The step is no longer rolled, and the tops of the belly boxes are shown again.

**Coat.** The plates and their rolled edges are painted in the trunk's own value at that height: the same fall-off toward the belly, measured from the belly line. There is no lit front rim and no dark rear or foot edge any more. Their front and back faces are painted 0.92 and 0.84 (they were 0.86 and 0.70).

**Kept:**
- Codes, texture keys, animation codes and keyframe element names.
- Nesting: shapecheck rc 0.
- The entity files are unchanged.
- Every attachment point is identical to round 7 (max move 0.0000), so the seat matches 0.930 as in round 7.
- The offline tack sheet renders as before.

**Animation:** walk and trot filmstrips (offline) for the grey horse at 3/4 and the burro from the side show no poke-through. The burro foal's strip came out too small to judge.

**Checks:**

| Check | Result |
|---|---|
| shapecheck | rc 0 on all 4 shapes |
| densitycheck | 0 findings |
| assetcheck | 0 orphans |
| stylecheck | 0 numbers outside the bands |
| validate | 1 problem, not ours (hoe-slab) |
| stepcheck | only the two head lines we kept |
| uvalpha | only Tail3's intended ragged ends |

Queued: art run 20261221-175324-22560-fauna3-equids (output reference/photos/graphics/horse/f3-8); commit e298445f. No ride re-run: the seat and saddle fit did not move.

**Graded f3-8:** stallion side 4.4, stallion 3/4 4.35, mare 4.35, foal 4.3, burro 4.35, burro foal 4.25. Fault for round 9: the legs. From the side every leg was a stack of boxes stepping in and out by a voxel at the elbow/stifle, the knee/hock and the fetlock, worst on the foals.

## Round 9 (f3-9): legs as continuous tapers

**Method.** Two helpers in make_equid_body.py:
- `limb()` is a leg box with taper planks along its front and back outlines. Each plank runs from the width at the top of the segment to the width at the top of the next one, so the outlines meet within ¼ voxel at each joint.
- `rounded()` is an octagonal joint: the box is cut 0.3–0.35 at top and bottom, a narrower cap fills the height, and four 45° planks round the corners. Knee, hock and fetlock use it, so each reads as a slight bulge or a rounded step on a continuous line, not a cube.

**Front leg.**
- ArmUp tapers from (-1.75, 1.65) to (-1.45, 1.2), and ArmMid down to (-1.25, 1.0) at the knee.
- The knee is rounded, (-1.35, 1.1), only 0.1 proud of the forearm.
- The cannon is ±0.95 with a tapered top from the knee width, and the fetlock is rounded.

**Hind leg.**
- The gaskin (LegUp) tapers into a core (-1.1, 1.15).
- The hock is rounded. The cannon is ±0.9, with a back taper from the point of the hock down the cannon, and the fetlock is rounded.

**Foals.** Cannons are slimmer relative to the body (cannon_k 0.82, arm_k 0.88). Making them longer would have meant moving the knee and hock pivots, which this round keeps fixed, so the foal reads leggier through slimness, not length.

**Kept:**
- Every pivot, joint name and keyframe element name.
- The pasterns, hooves and LegUp Taper.
- All 16 attachment points are identical to round 8 (max move 0.0000), so there was no ride re-run.
- The entity files are unchanged.

**Coat.**
- Legs are no longer painted with a dark band at the top of each box, which drew the old steps. They now have only a slight dark back edge and a pale front edge.
- Foal leg grain is a little stronger (0.07), and the foal grain floor is 92 rather than 84, so the black foal keeps visible texel steps. Without this, black-baby measured flat 0.48, outside vanilla's band. It now measures 0.47.

**Animation:** large offline walk and trot filmstrips for the horse foal and the burro foal show no gaps at the knees, hocks or fetlocks.

**Checks:**

| Check | Result |
|---|---|
| shapecheck | rc 0 on all 4 shapes |
| densitycheck | no equid findings |
| assetcheck | 0 orphans |
| stylecheck | all equid textures in the bands (black-baby flat 0.47, close to the 0.48 edge) |
| validate | 1 problem, not ours (hoe-slab) |
| stepcheck | only the two head lines we kept |
| uvalpha | only Tail3's intended ragged ends |

Queued: art run 20261221-182236-25163-fauna3-equids (output reference/photos/graphics/horse/f3-9); commit 40b25179. No ride re-run: no attachment point moved.

**Paused after f3-9 (2026-12-21):** the rework is paused here, on the user's call. The open fault from the f3-9 grading is the head on all four shapes: one long rectangular block with a flat square muzzle, a cheek plate that steps out as a panel, and a single black texel for an eye. The work on it was not committed and has been discarded; f3-9 (commit 40b25179) is the current state.
