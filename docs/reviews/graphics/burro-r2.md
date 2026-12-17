# Graphics push: feral burro, round 2 (judge only)

Agent qa-burro, 2026-12-14. Judge only: no equid file was edited. The fix list below is for qa-horse (which owns
make_equid*.py, equid_paint.py and the equid entities/shapes/textures), relayed by the coordinator.
Round 1 (equids-r1.md) accepted the burro at 4.5 on run 38676 and then reworked the legs and head with the horse's batch 12
(burro chest 0.51, legs 0.49). This round grades the burro as it stands in the working tree on 2026-12-14 (HEAD fd3d196a
for make_equid_shape.py / equid_paint.py; the rig builds the working tree).

## Material

- Photos: reference/photos/graphics/burro/photos/ (22 images, burro00-21.jpg; sources.txt has URL, author, licence).
  All are public domain (BLM Nevada / BLM California, Mojave, Gold Butte, Piute Mountains, Chemehuevi Wash, Seaman HA) except
  two CC BY-SA 3.0 (Donkey in the Mojave Desert, Xspartachris). Side-on and low-angle: 10, 15 (three-quarter), 20; front: 03,
  04, 00, 02, 13; walking: 05-09, 11, 12; foals with mares: 12, 17, 21; coats: dark brown/near-black (04, 07, 11), grey-brown
  (01, 03, 10, 15), buff/sand (03, 12), near-white (12, 13). contact.jpg is the index. Never git add reference/.
- Offline sheets (entityrender, rest pose): reference/photos/graphics/burro/r2/ours-grey.png, ours-brown.png, ours-*-baby.png,
  elk.png, ours-grey-zoom.png. Caveat from equids-r1/FAUNA: offline ignores some uv rotations; everything below that depends on
  texture was confirmed in game.
- In game: run 20261214-230252-20064-fauna-burro-judge (scenario tools/clientrig/scenarios/fauna-burro-judge.yaml, plate
  pattern on open plots, 11:00 July noon and a dusk block; grey male, brown female, grey and brown foals, tamed grey,
  semi-tamed brown; vanilla elk and our bay horse for scale; exit 0, 17 min).
  Shots and crops: reference/photos/graphics/burro/r2/game/ and game/grade/ (index.md). Review sheets of the crops:
  r2/sheetA.png (elk, horse, grey male: side, 34front, front, rear), r2/sheetB.png (brown female four views, both foals),
  r2/sheetC.png (tamed, semi-tamed, dusk).
- shotcheck: 14 PASS, 8 FAIL, all staging: grey male 34front (cut at the bottom edge), brown female 34front (2.1 %), the three
  foal/semi-tamed 34front shots (subject missing from the frame: the animal walked off), dusk grey side/34front and dusk brown
  34front (under 3 %). Not requeued: every view needed for grading (side, front, rear for both adults; side for both foals,
  tamed, semi-tamed) passed. Staging notes for whoever reuses this scenario: the camera pitch (about -33) shows every "side" from
  25-30 degrees above, so legs and belly read foreshortened; 19:40 is far too dark for the dusk block (use about 18:30); the bay
  horse in burro-00-horse-scale-side is lying on its side (mid-fall), so it is no scale reference (the elk is).
- stylecheck entity (0 numbers outside vanilla's bands): grey-adult vd 9.8, brown-adult 10.0, grey-baby 12.1, brown-baby 8.5.

## Real versus ours

Real = measured on the photos (grid read, fractions of the withers height WH, ground to withers) where the photo allows it,
otherwise the standard donkey figure; ours = entityrender side view at idle (grey, scale 0.7), checked against the in-game side.

| Feature | Real (burro) | Ours | Off by |
|---|---|---|---|
| Height | WH about 1.1-1.25 m (jack 1.2) | size 0.7 gives about 1.0 m; reads smaller than the elk (elk shoulder 1.5) by a plausible margin | about 10 % small; acceptable, +5 % would help the legs |
| Body length (shoulder point to buttock) / WH | about 1.0-1.15 (body about 2.3 x chest depth, photo 10 and 15) | 1.21 | about 10 % long |
| Chest depth (withers to girth) / WH | 0.48-0.52 (photo 15: 0.52) | 0.48 geometry, but the pale apron hangs 0.1 lower and in game the underline reads at about 0.58 | apron adds 10-20 % |
| Leg (elbow to ground) / WH | 0.48-0.52 | 0.52 geometry; in game they read as 0.40 because the apron hides the joint | reads short |
| Leg thickness (cannon width / WH) | about 0.085 (sturdy, bony) | about 0.055 (deer-thin sticks) | about 35 % too thin |
| Head length (poll to muzzle) / WH | about 0.41 (photo 10) | 0.40 | 0 % |
| Neck top (withers to poll) / WH | about 0.41, so head / neck about 1.0 (the donkey's short thick neck) | 0.48, head/neck 0.83; in game the head is carried low and the neck reads as a thin tube, short and thin at once | neck too long and too thin |
| Neck depth at base / chest depth | about 0.7 (thick, flows into the shoulder) | about 0.45 | too thin |
| Ear length / head length | 0.5 (photo 10), ears broad (width 0.4 of length), pale inner, dark tip | 0.73 of the head, 2-3 px wide sticks, dark back, no inner | 30 % long, 50 % too narrow |
| Mane | short stiff upright brush from poll to withers, 1-2 voxels tall, continuous, darker than the coat | three diagonal dark sticks lying back off the neck | wrong direction and read |
| Tail | thin dock hanging to the hock, with a tuft of long hair at the end (cow-like), about 0.5 WH | a 1-2 voxel dark stub at the rump, invisible in every side view | missing |
| Coat, grey | warm grey-brown (about 120,110,98), darker dorsal stripe, dark shoulder cross, pale belly/muzzle/inner leg, dark lower legs | cool light taupe, evenly flat | slightly cold and light |
| Coat, brown | dark brown to near-black (about 70,55,45), grey-brown nose; saturation low | chestnut red-brown (sat 0.37, reads like our bay horse) | too red |
| Belly pale | fades over the lower 15 % of the barrel, soft | hard-ended band about 25 % of the barrel's depth with a ragged lower edge | reads as a saddle blanket |
| Dorsal stripe and shoulder cross | narrow, about 15-25 % darker than the coat; the cross crosses the withers and ends about mid-shoulder | near-black strap, 2 px, ridge along the whole back and a bar down the full barrel | too dark, too long |

## Grades (in game; Sil / Pal / Val / Pix / Det / Craft / Anim / Ctx)

| Asset | Grades | Weakest first, evidence |
|---|---|---|
| Burro foals, grey and brown | 3 / 3.5 / 3 / 3.5 / 2.5 / 3 / 3 / 3 | Both foals read as wolf or fox pups: pointed wedge muzzle, small upright triangular ears, thin bent legs and a flat slab body (sheetB, bottom row). Det 2.5: none of the foal's identity (huge ears, shaggy coat, big head, pale fluffy belly). |
| Burro grey, male | 3.5 / 3.5 / 3 / 4 / 3 / 3 / n.g. / 3.5 | See below. |
| Burro brown, female | 3.5 / 3 / 3 / 4 / 3 / 3 / n.g. / 3 | See below. The coat is the horse's red. |
| Tamed grey male, semi-tamed brown female | as the adults | The same model; the semi-tamed side shows the cleanest side view: the apron and straps are the most obvious flaws there. |
| Dusk | not gradable | 19:40 is night; the shots are black. Staging, not the asset. |
| Scale elk | reference | The elk next to the burro is plainly more animal-like: a deeper chest slab, a thicker neck and fuller legs. Our burro's legs are thinner than the elk's relative to its size. |

Adult burro lines in detail (grey and brown similar):

- Craft 3 (weakest, with Detail and Value). The body is a flat-topped slab; from the front (sheetA, sheetB) the chest is a
  wide box with a narrow tube neck on one corner and thin ears; from the rear the croup is a flat tall box with no rounding.
  The mane is three diagonal sticks. The legs are thin black sticks (deer-like). The tail does not show.
- Detail 3. All the right marks exist (pale muzzle, shoulder cross, dorsal stripe, belly) but they are rendered at the wrong
  strength: the stripe and cross read as harness straps and the pale belly as a horse blanket hung under the barrel.
- Value 3. The body tops are flat and light; a black strap pair is the only structure; the legs are the only dark mass.
  The real animal is tonally even and soft, with the contrast in the face, the ears and the lower legs.
- Silhouette 3.5. Long ears and the pale muzzle still say donkey from 20 blocks, but the thin legs, tube neck and slab
  barrel make it read as a goat or small deer on the side shots.
- Palette 3.5 (grey) / 3 (brown). Grey is inside the band and plausible; the brown is the horse's red-brown, not a Mojave burro.
- Pixel 4. 0 stylecheck numbers outside the bands, 2 texels per voxel, no photo noise; the ragged belly edge is the only
  hand-pixelling lapse.
- Animation n.g.: AI is removed, the elk's walk is frozen mid-stride in every shot; the elk-rig animations are unchanged
  from round 1 (already graded there).
- In context 3.5 (grey) / 3 (brown): sits beside the vanilla elk without a palette clash; the brown stands out as too red.

Overall the burro is not at the 4.5 of round 1: about 3.3 adult, 3.0 foal. Round 1 judged it by side shots from the far camera;
the closer, steeper shots show the problems above.

## Fix list for qa-horse (priority order)

All are generator changes (tools/assets/fauna/make_equid_shape.py, make_equid.py, equid_paint.py), burro branch only.

1. Pale belly apron (equid_paint.py, burro belly). Weakest visual: it reads as a blanket. Target: pale only on the lower
   15 % of the barrel's side (it is about 25 % now), a smooth value ramp with dither only inside the ramp (no ragged lower edge
   and no hard upper edge), and the underline of the barrel rounded (a bevelled bottom row) so the band wraps under. Keep the
   pale inner legs and the pale chest/throat.
2. Dorsal stripe and shoulder cross (equid_paint.py). Target: 15-25 % darker than the coat (not near-black), 1 texel wide on the
   back and not a raised ridge along the top edge; the cross's vertical bar ends at about half the barrel's depth (not the
   full barrel) and fades; the dorsal stripe stops at the croup. Fewer harness cues: no stripe on the neck's side.
3. Tail (make_equid_shape.py burro Tail*, then the paint): a 1.2 voxel wide dock hanging to the hock (about 0.5 WH, 9-10 voxels
   against a withers of about 19) with a dark tuft 2.5 voxels wide and 3 long at the end. Colour: tuft black-brown, dock the
   coat colour. It is a stub now and does not show.
4. Legs (make_equid_shape.py): cannon and pastern about 1.35 x thicker (cannon about 0.085 WH, hoof 1.7 voxels wide, round);
   keep the length. Paint the forearm and gaskin in the coat colour fading to dark from the knee/hock down, not black from the
   elbow. They are deer-thin sticks.
5. Neck and head carriage: thicker neck (depth at the base 0.7 of the chest's depth, width 0.6) and shorter (neck top 0.41 WH,
   head/neck 1.0); raise the head carriage about 10 degrees (it reads as head-down). The mane must be an upright brush: one
   continuous strip 1.2 voxels tall from poll to withers standing straight up (the three diagonal sticks lie back), dark
   brown, the same strip on the foal.
6. Ears: 0.5 of the head's length (about 4.0 voxels against the 5.0 of batch 6: the ears were lengthened at the
   coordinator's request, but they are too narrow, so keep 4.5 long and widen to 1.8-2.0 voxels), a pale inner face (the front
   face lighter, cream), a dark rim and a black tip. The ears read as 2-3 px sticks with dark backs from the side and front.
7. Brown coat: re-tint to a Mojave burro: body about (78, 62, 52) with lighter grey-brown flanks (95, 80, 68), the muzzle and
   eye ring pale grey-cream, the lower legs darker (45, 36, 32). Saturation about 0.25 (0.37 now). Keep the grey coat but warm it
   a step (about 120,110,98, cooler now) and darken the lower legs and ear backs. An optional third coat (sand/buff with a white
   muzzle, as in photos 03 and 12) would match the Mojave herds; near-black appears often (photos 04, 07, 11).
8. Barrel and rump (make_equid_shape.py burro): bevel the front of the chest so the front view narrows toward the neck (a
   chest 70 % of the barrel's width at the brisket), and round the croup's rear top (the rear view is a flat tall box); body
   length 5-10 % shorter (1.21 to 1.1 WH).
9. Foals (make_equid.py foal branch, burro): they read as canid pups. Target: a big head, the muzzle blunt and square (shorter,
   deeper, 0.6 of the head's depth at the tip, not a pointed wedge), ears 0.5 of the head's length, wide and set back, legs 15 %
   thicker with the knees low, a shaggy coat (a slightly lighter, wavy grain), a pale muzzle ring and pale belly, a short upright
   mane, and a short thin tail with a tuft. Keep the size 0.85.
10. Check order: re-render the offline side/three/front/rear (entityrender, rest pose) for ratios (chest 0.48-0.52, leg 0.48-0.52,
    head/neck 1.0, ear/head 0.5), then queue fauna-burro-judge.yaml unchanged (it is ready; the failing 34front shots need a
    4-5 block closer camera or `settle_ms` 600, and the dusk block at 18:30).

## Re-run recipe (for me or the coordinator)

tools/clientrig/queue.sh add tools/clientrig/scenarios/fauna-burro-judge.yaml reference/photos/graphics/burro/r3/game qa-burro;
then shotcheck.py and gradesheet.py --prev reference/photos/graphics/burro/r2/game on the output. Open items before the run:
shorten the cameras of the foal and 34front poses, move the dusk block to 18:30.
