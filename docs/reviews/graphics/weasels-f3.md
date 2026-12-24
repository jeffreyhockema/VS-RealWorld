# Fauna rework 2026-12-21: weasels (fisher, Pacific marten, wolverine, river otter, sea otter)

Brief: FAUNA-REWORK-2026-12-21.md, section "weasels". Released grades: sea otter floating 3.75, ashore 3.4, pup 3.4; river otter 3.5;
fisher 3.6-3.8, kit 3.5; marten about 3.5-3.6; wolverine about 3.5-3.7. Goal 4.5 for every adult and young.

## Files

| file | what |
|---|---|
| tools/assets/fauna/make_mustelids_f3.py | fisher, marten, wolverine: parts (make_badger_lib's Rig), skins; `RENDER` model scale per species |
| tools/assets/fauna/make_mustelids_f3anim.py | their 13 released animation codes, written with make_badger_anim's Poser (legs solved) |
| tools/assets/fauna/make_otters_f3.py | river otter, sea otter (male, female skins), pups: parts, skins; scaled to make_otters_entity.py's MODEL_LEN |
| tools/assets/fauna/make_otters_f3anim.py | their released codes incl. swim, swimfast, swimidle, floatback, swimback |
| tools/assets/fauna/make_mustelids_f3sheet.py | offline sheets (views, yard beside vanilla fox or raccoon, filmstrips); `--dir` reads a scratch folder |
| tools/assets/fauna/make_mustelids_f3scenario.py | tools/clientrig/scenarios/fauna3-weasels.yaml (`--float` adds the deep-pool sea otter) |
| make_mustelids.py, make_otters.py | now call the f3 builders; entities, items and lang as before |

Rebuild: `make_mustelids.py` (shapes, skins, entities, items, lang part) and `make_otters.py` (shapes and skins; make_otters_entity.py unchanged).
`WEASELS_OUT=<dir>` sends the f3 shapes and skins to a scratch folder instead. Sheets: reference/photos/graphics/{mustelids,otters}/f3-offline/.

## What vanilla does, and what was taken (fox, raccoon, the round-2 badger and ringtail)

- Trunk as three masses tilted against each other (chest, abdomen, rump): the back arches over the loin and falls to the tail. The wolverine
  hunched, highest at the hips; the fisher and marten a long low arch; the river otter rising to the hips; the sea otter a heavy barrel.
- Shoulder and thigh slabs proud of the trunk, coat-coloured on top with a lit front rim and a dark rear, then thin shins and flat feet
  (three parts per leg, joints at elbow and hock; the leg lengths are solved so every paw stands on y = 0).
- Head: skull, a muzzle tilted down, nose, jaw, ears as thin angled slabs. Eyes 2 x 2 texels on the skull's corner (one texel wide on the
  front), a catch-light; the young one black pixel and three dark-mid ones.
- Bushy tails as a chain of tapering boxes with two crossed fur planes each, ragged at the edges (fisher, marten, wolverine). The
  wolverine has ragged fringe planes along the lower flanks and cheek ruffs.
- Paint texel by texel from the rest-pose place (light top, darker flank, dark belly line, dark lower legs), with one-texel strokes mixed
  with vanilla bear/raccoon brushwork (no vanilla pixel copied).

## Changes per animal (the gallery's "needs")

- **River otter:** rebuilt: a long tube rising to the hips, a thick tail from a root as deep as the rump tapering in three pieces, a flat
  broad head on a neck as thick as it, small round ears low at the sides, a broad blunt muzzle (whisker pads, a small dark nose pad), the
  pale grey throat and cheeks, longer three-part legs with webbed feet.
- **Sea otter:** rebuilt: a heavy barrel ashore, a big round pale face with a small nose pad and pale whiskered cheeks (whisker planes),
  no dark mouth bar; a short flat tail; small fore paws; long flipper hind feet. Male frosted far back over the neck, female a browner crown,
  pup the buff natal coat. Floatback: on its back, head raised, fore paws folded on the chest, flippers up behind; the back's lowest point at
  2.4 (released model 2.37), so the waterline under floatatsurface is unchanged.
- **Fisher:** rebuilt on the same plan: long, low, arched, a thick bushy tail of three pieces; grizzled hoary head, neck and shoulders fading
  back along the spine; chocolate body, near-black legs and tail; feet with toes, a short wedge face.
- **Pacific marten:** rebuilt: short pointed face (muzzle 1.5 on a skull of 3.0), large rounded ears with a pale rim and cream inside, pale
  buff-grey head, the orange-cream bib down the throat and onto the chest's side, rufous body, dark legs and bushy tail.
- **Wolverine:** rebuilt: compact and hunched, separate thick legs (the fore pair under the chest's front, the hind under the rump), big
  paws with pale claws, a broad head with a brown face, a dark mask round the eyes and a pale brow band, the buff side band from the
  shoulder over the flank, fringe and thigh to meet over the rump, a bushy tail carried low, cheek ruffs and flank fringes.

## Sizes (proposal; done in my entity generator, only `client.sizeByType` and the creature item's gui/hand scale changed)

The mustelids are drawn larger than life and shown smaller (`RENDER`), for more texels on a small animal as the badger (0.7) and
ringtail (0.6): fisher 0.72 (male 0.72, female 0.612, kit 0.396), marten 0.55 (0.55, 0.484, 0.33), wolverine 0.8 (0.8, 0.72, 0.44). In-game
lengths nose to tail tip: fisher 16.4 units (was 16.2), marten 11.6 (10.5), wolverine 15.9 (15.0). Hitboxes, eye heights, drops, AI,
sounds, codes unchanged. The otters keep their model lengths, so their sizes are unchanged. The entity generator now carries over the
`biorealm` attribute it used to drop.

## Checks (2026-12-21, before f3-1)

- stepcheck on all five: 0 findings (fixed: muzzle plugs on the wolverine, sea otter and pups, widened to the skull less one texel a
  side; young eyes with more than one pixel under 0.35 of the head ground on the marten kit and sea otter pup).
- stylecheck entity: all ten skins `ok` (fisher's flatness 0.52 fixed with a six-step dark ramp: 0.47). vd: marten 21.9 (saturated rufous,
  inside the bands), sea otter pup 16.4, others 11-16.
- densitycheck: no finding on these shapes. assetcheck: 0 orphans, colour maps untouched. validate.py: one problem, `hoe-slab` lang key, not
  ours. scenariocheck: 0 unknown codes, estimated 12 min.
- `git status` before and after the rebuild: only my files changed.

## Self-grades, offline only (expect about 0.1 lower in game)

| line | fisher | marten | wolverine | river otter | sea otter | young |
|---|---|---|---|---|---|---|
| Silhouette | 4.3 | 4.4 | 4.2 | 4.3 | 4.2 | 4.2 |
| Palette fit | 4.4 | 4.3 | 4.3 | 4.4 | 4.3 | 4.3 |
| Value and contrast | 4.2 | 4.4 | 4.2 | 4.2 | 4.3 | 4.2 |
| Pixel style | 4.2 | 4.3 | 4.1 | 4.2 | 4.2 | 4.2 |
| Detail and identity | 4.3 | 4.4 | 4.2 | 4.3 | 4.3 | 4.2 |
| Model craft | 4.2 | 4.2 | 4.1 | 4.2 | 4.2 | 4.1 |
| Animation | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 |

Evidence and weak points: the fisher's coat is still dark (the in-game light may sink it again); the wolverine's band breaks into patches
where the strokes cross its edge and its face from the front is a dark square with the eyes small; the river otter's back is near level
from the side; the sea otter's head is a box (no rounding planes); the floatback flippers are thin from the side. Animations seen only as
filmstrips (side): sniff and eat put the jaw up to 1.9 units into the ground (as the badger's dig did), run paws miss their marks by up
to 1 unit in the air. Not seen in game at all yet.

## Rig run f3-1

Scenario tools/clientrig/scenarios/fauna3-weasels.yaml, output reference/photos/graphics/mustelids/f3-1 (all five families' shots in one
folder). Side: fox, marten, wolverine, river otter. 3/4 front: fisher, marten, wolverine, river otter, sea otter (ashore), and the five
young. The floating sea otter is left out of this run for time (14 min with it); `--float` adds it for the next.

## Integration (for the coordinator)

- No new codes, items, drops or spawn rows. en.json unchanged (lang part regenerated identical).
- The size change above touches the six mustelid entities' `client.sizeByType` and creature-mustelid.json's gui/hand scales only.

## f3-2: the sea otter's body and head, and both otters' nose (coordinator grade of f3-1)

f3-1 grades: fisher 4.1, marten 4.1/4.0, wolverine 4.1, river otter 4.0/3.9, sea otter ashore 3.7; the young 3.7-4.0. The largest fault was
the sea otter: a rectangular brick with a white box head (hippo, not otter), and a black slot across the muzzle on both otters.

- Sea otter trunk: chest lower, narrower and tilted down to the front (4.4 x 3.8 x 4.4, 16 deg); the loins the highest, widest mass
  (5.6 x 4.6 x 5.6); the rump sloping down 28 deg into the flat tail. Narrower lids on the chest, loins and hips round the back in the
  front view, a loose belly sags 0.6 under the loins, and ragged fur planes hang at the lower flanks (chest and loins).
- Sea otter head: smaller skull (3.0 x 2.8 x 3.4 against 3.2 x 3.0 x 3.8), carried low (neck 14 deg down), a narrower crown lid, a short
  blunt muzzle (1.0 long). The male's pale hood now runs over the whole neck and the chest front; the crown a shade greyer than the
  painted whitest cheeks. (Cheek boxes tried and dropped: stepcheck's rule, cheeks are paint; head chain 5 boxes.)
- Nose, both otters: a 2-texel pad on top of the muzzle's front edge (0.6 x 0.3 x 1.0), no longer a slot across the muzzle's face.
- Floatback/swimback keep the trunk at the released height (BACK); the new back lid rides 0.6 lower, under water.
- Checks: stepcheck 0/0; stylecheck all otter skins ok (male flat 0.41 vd 15.0, female vd 13.6, pup vd 15.4); density/shape: nothing.
- Not changed this round: marten ears and pale face (the coordinator's later round); wolverine kit's box.

## f3-3: the sea otter as a small core under a ragged pelt (coordinator grade of f3-2)

f3-2 grades: river otter 4.1, pup 4.0 (the nose pad worked); sea otter 3.85, pup 3.8. Two rounds moved the sea otter only 0.15, so
this round takes a different approach: the bulk comes from fur planes, as on the round-2 badger and porcupine, not from a big box.

- Core trunk: smaller and lower (chest 4.4 x 2.6 x 3.2, loins 5.6 x 3.4 x 4.4, rump 3.6 x 3.2 x 4.6). From above it is pear-shaped, narrow
  at the chest and wide at the hips. Chest down 18 deg, loins raised 0.5 and tipped up behind, rump down 30 deg: head and chest low, the
  hips highest.
- The pelt: two ragged planes per mass (chest, loins, rump), hinged on a ridge over the spine and sloping 24-28 deg down past the core's
  sides (reach half-width + 1.0). The ridge stands just high enough that the slope clears the core's top edge, so the flat top is hidden.
  The tufts are 1 texel deep, so no daylight shows through them. The planes are rolled in each mass's own frame, then pitched with it
  (composed with euler(); rolling about the model's x had yawed the pitched planes into an X).
- Under the pelt: baggy flank capes (lean 10-16 deg) and a ragged fringe near the ground; a pale hood cape on the neck (the female's
  browner). Lids and the belly box from f3-2 removed.
- Hind feet: flippers reaching back from the ankle (heel = foot length - 0.8), splayed out 28 deg, flat on the ground.
- Pup: the same build; its skull x1.12 (was x1.25) and muzzle width x1.3.
- Waterline: floatback and swimback still place the core trunk at BACK. The pelt now rides under it, in the water.
- Shots: sea otter and pup side shots added. The marten and wolverine side shots were dropped to keep the run at 12 min; both were
  graded at f3-1 and have not changed since.
- Checks: stepcheck 0/0; stylecheck otter skins ok (male vd 15.6, female 14.6, pup 16.8); density/shape nothing; assetcheck 0 orphans.

## f3-4: round ears on the fisher, marten and wolverine (coordinator grade of f3-3)

f3-3 grades: sea otter 4.15, pup 4.05 (the pelt worked), river otter 4.1, pup 4.0; fisher, marten, wolverine as at f3-1. Later for the
sea otter: smaller dark eye patches, and no lid on the head box. The fault this round was the ears. On all three species and their kits
they read as pale upright plates on stalks, horns or a bow on the head; on the fisher they made an antler V.

- Each ear is now a short, thick lobe (1.5 deep, 1.5 wide; the marten 1.5 x 1.5 x 2.0). It is set 0.75 into the skull's upper rear
  corner, not standing on top, and tilted out 12-16 deg (from 22-30). A narrower "ear tip" box sits on the lobe, flush with its front,
  and makes the corner step that rounds the top. On the fisher and wolverine the tip is on the inner side, so the step is outside; on the
  marten it is centred, a rounded triangle. Above the skull the ears rise 1.5 texels (fisher), 2.5 (marten, the biggest) and 1.5
  (wolverine, its tip only 1 texel wide). The kits' ears are a texel wider each side. No alpha cut-outs, no thin plates.
- Paint: the lobe is head colour (the marten's a little darker than its pale head) with one darker inner texel on its front. The tip is
  the one-texel paler rim: grizzled on the fisher, cream on the marten, buff on the wolverine.
- "L ear" and "R ear" keep their names, so the keyframes that move them still apply; "L/R ear tip" are their children.
- Wolverine kit: a one-texel crown step on the skull (kl - 1.2 long, kw - 1.0 wide). It is painted like the head: brown, with the pale
  brow band at its front. Head chain still within 6, stepcheck 0/0.
- Shots: the marten and wolverine side shots are back; the river otter and sea otter side shots were dropped to stay at 12 min.
- The float run now has its own scenario: `make_mustelids_f3scenario.py --float-only` writes fauna3-weasels-float.yaml (only the deep
  pool; estimated 6 min).
- Checks: stepcheck 0/0; stylecheck all six skins ok; densitycheck and shapecheck nothing; assetcheck 0 orphans. Only the six mustelid
  shapes and skins changed; the entities and the creature item are byte-stable.

## f3-5: round heads with rolled-slab chamfers (coordinator grade of f3-4)

f3-4 grades: fisher 4.2, kit 4.1; marten 4.15, kit 4.0; wolverine 4.15, kit 3.9. The ears now read as round lobes, but the marten's
still looked like cream puffs. The fault this round was the heads reading as cubes, worst on the wolverine kit (a dark box with a visor
band).

- `octagon()` in make_mustelids_f3.py is the rolled-slab chamfer of make_pinniped3.py (round 5). "head" keeps the full width between
  the cuts, with its bottom raised by the lower cut. A narrower box sits on top (hdT) and under it (hdB), and the four long edges are cut
  by 0.5-thick slabs rolled to the cut's angle (hdTL/TR/BL/BR). The slabs reach 0.125 into their neighbours, so no slit shows. Like
  pinniped3's seg<k>TL, these added boxes have no class name, so stepcheck does not count them in the head chain.
- Cuts (across, down), on the half-unit grid:

  | | Skull top | Cheeks (bottom) |
  |---|---|---|
  | Fisher, marten | 0.75, 0.5 (34 deg) | 0.5, 0.5 |
  | Wolverine | 1.0, 0.75 (37 deg) | 0.5, 0.5 |
  | Fisher and marten kits | 1.0, 0.75 | 0.5, 0.5 |
  | Wolverine kit | 1.25, 0.75 | 0.5, 0.5 |

  1.0 down on the wolverine kit stood 2 texels proud (stepcheck), so 0.75 it is. The muzzle (mouth) has its top edges cut 0.5 x 0.5
  (the marten's 0.5 x 0.25), mzT/mzTL/mzTR, so it tapers into the nose.
- Paint: the slabs are painted from the skull's or the muzzle's own field. The painter's head frame is the whole skull, its y shifted
  by the lower cut, so eyes, mask and band stay where they were.
- Wolverine brow band: one field over the skull and its slabs. It covers the forehead in front (hx < 2.2) from the mask up, then a stripe
  along each side running back into the cheeks, so it wraps the chamfered crown as a curved band. It has a soft two-shade edge: the
  outer texel is a darker buff. The kit's mask is a little softer (coat 0.32), which also keeps its eye a single dark texel for
  stepcheck. The f3-4 kit crown box is gone; the octagon's top box replaces it.
- Marten ears: the lobe and tip are the head's buff-brown, and only the rim (the tip's front, the lobe's top row) is cream.
- Checks: stepcheck 0/0; stylecheck all six skins ok; densitycheck and shapecheck nothing; assetcheck 0 orphans.

## f3-6: the marten's ears (coordinator grade of f3-5)

f3-5 grades: fisher 4.2, kit 4.1; marten 4.1, kit 4.1; wolverine side 4.3, 3/4 4.25, kit 4.1; river otter 4.2, pup 4.15; sea otter 4.15,
pup 4.1. The fault this round was the marten head: big ears flaring sideways with cream rims made it read as a red panda, and the ears
stacked into a tower above the skull.

- Marten ears are now about half as wide and upright: lobe 1.0 x 1.0 x 1.0 (was 1.5 x 1.5 x 2.0), set 0.5 into the skull and 0.3 in
  from its edge, so they sit on the skull. No outward roll (was 14 deg); yaw 4 deg. A 1-texel tip on the inner side, the full depth of
  the lobe (a step behind it read as a spike from the side). Above the skull they rise 2 texels.
- Paint: the lobe is a darker buff-brown than the face (griz 0.28), with a thin buff rim (griz 0.62, was cream pale 0.85) on the tip's
  front only. The crown and the buff throat bib are unchanged. The kit gets the same build, a texel wider each side.
- UV check (the pinnipeds agent's finding): every solid face of the six mustelid shapes and the sea otter has opaque texels over its
  whole UV rect. The lib's Atlas maps each face to a whole-texel rect and pads it. No unpainted edges; only the ragged fur planes are
  transparent, by design.
- Checks: stepcheck 0/0, stylecheck marten ok (vd 21.8 / 21.1), densitycheck and shapecheck nothing, assetcheck 0 orphans. Only the
  marten shapes and skins changed.

## f3-7: small eyes on the fisher and marten (coordinator grade of f3-6)

f3-6 grades: marten 4.25, kit 4.2 (red panda gone); the others as at f3-5. The fault this round was the fisher's and marten's eyes. Each
was a 2x2 black block on the side plus a black column on the front face, about 2x3 texels from 3/4. On a pale face they read as
goggles, a raccoon mask.

- Adult eye: on the side, a one-texel-wide iris two texels high at the skull's front, black below and a lighter wet dark (74,62,56)
  above as the catch-light. On the front face there is one soft dark texel (40,32,28) where the eye curves round the corner.
- Kit eye: a single black texel with a softer one (KEYE) behind it, and one KEYE texel on the front face.
- The fisher's pale lid over the eye is gone. Its face is darker and more grizzled: griz 0.3 + 0.3 noise (was 0.45 + 0.35) with 30%
  brown speckle, so the face no longer frames the eye like a mask.
- The chamfer slabs (hd*, mz*) no longer take eye paint. Their west ends had been getting stray dark eye texels from the shared head
  field. The wolverine keeps its eye and mask; its skins are byte-identical.
- Checks: stepcheck 0/0 on fisher and marten (eye rules included); stylecheck all four skins ok; shapes unchanged (paint only);
  assetcheck 0 orphans.

## f3-8: sea otter back without fur planes, lower afloat (coordinator grade of f3-7)

f3-7 grades: fisher 4.3, kit 4.2; marten 4.3, kit 4.25. The fault this round was on the sea otter, adult and pup, ashore and afloat.
The standing fur planes on its back and rump read as shards, and afloat it rode too high, like a log on the surface.

- The pelt, cape and fringe planes from f3-3 are gone, along with the neck cape.
- The trunk is three rolled slabs, the pinniped chamfer: chest (cs), loins (ln) and rump (hp). Each is a full-width core with narrower
  top and bottom boxes, and four 0.5-thick slabs cut across the long edges. The joint names body/abdomen/rump are unchanged. The
  chamfer pieces have no class name, as on the pinniped. Sizes: chest 4.4x3.4x3.8 (pitch 18), loins 5.6x4.4x5.2 (pitch 4, up 0.5),
  rump 3.6x4.0x5.0 (pitch -30).
- The fur is now in the paint:
  - Fine grizzle on the trunk and neck: 8% texels a shade lighter, plus 2% pale guard hairs (adult only).
  - The pale frost on the head and neck fades back into the dark brown by dither, not a hard edge. It reaches the shoulders on the
    male and stops short of them on the female.
- Afloat (floatback, swimback): the pose is placed with the middle of the trunk at the released waterline (BACK 2.4 adult, 1.5 pup),
  so about half the belly-up body is under water.
  - Adult measured: trunk -0.8..5.6, head 2.9..7.2, front paws 3.9..4.7 (all above 2.4).
  - Pup: raised 0.4 more and its neck lifted a further 10 deg, so the head's lowest point (~1.56) clears its 1.5 waterline.
  - The river otter's poses are untouched (none of its names are in the trunk list).
- Scenario: side shots are now fox, sea otter and sea otter pup. The float shot is included. The 3/4 shots of animals unchanged since
  f3-7 (wolverine, wolverine kit, marten kit, river otter pup) are dropped to keep the run at 11 min.
- Checks:
  - stepcheck sea and river otter 0/0.
  - stylecheck: sea otter male vd 15.2, female 14.7, pup 16.9, all ok.
  - densitycheck and shapecheck: nothing on otters. assetcheck: 0 orphans.
  - UV alpha: 0 transparent texels inside solid faces.
  - Only the sea otter shapes and skins changed.
- Still open: the face. The eye patches are still large, and the head box shows a lid on top.

## f3-9: neck into trunk (coordinator grade of f3-8)

f3-8 grades: sea otter 4.2 (was 4.15), pup 4.15 (was 4.1). The shards are gone and it floats lower; both are kept. The fault this round
was the step from neck to trunk. The pale neck and chest read as a narrow tube pushed into the square brown front face of the loins,
with the colour changing in a hard line at that edge.

- The shoulder stage: the chest (cs) is now midway between the neck and the loins, 4.4x3.8x4.4 (was 4.4x3.4x3.8). It is pitched 13
  deg (was 18), so its top rises into the loins instead of dropping away from them.
- Front roll (`front_roll` in make_otters_f3.py) on the chest and the loins:
  - Each slab starts further back, and a smaller octagon (pre+F) fills its front, the top dropped and the sides set in (chest
    0.75/0.6/0.5, loins 1.0/0.75/0.6).
  - Rolled slabs close the step: pre+FS over the top and pre+FL/FR down the sides, their outer faces on the cut.
  - A half-way ring (pre+G) turns the four corners in half steps where the top and side rolls do not meet.
  - The rolls end on the edges they join. With the 0.125 overreach they stood proud as a ridge across the back.
  - None of the new boxes has a class name. The joint names and pivots of body/abdomen/rump are unchanged.
- Paint: the pale frost now fades over the shoulders onto the front of the loins.
  - It is a dither about 3 texels wide centred on the loins' front edge, where the hard line was. The female's fade sits 1.6 further
    forward, as before.
  - In the fade and up to ~3 texels behind it, pale-tipped guard hairs are sprinkled on the brown (35% at most, fading out).
- Afloat: the trunk's middle is still placed at the waterline. The deeper chest lowered the pup's head by 0.1, so its lift is now
  +0.5 (was +0.4).
  - Adult floatback: head 2.77..8.1 and front paws 3.72..5.44, above the 2.4 waterline.
  - Pup: head 1.56.., paws 3.37.., above 1.5.
- Boxes 45 -> 79 per shape. Skins are now 112x112 (adult) and 128x112 (pup), still one colour map each.
- Scenario: the fox, the sea otter and the pup in profile; the sea otter and the pup at 3/4; the float shot. Estimated 9 min.
- Checks:
  - stepcheck: nothing on the otters.
  - stylecheck: 0 numbers outside the bands; vd male 15.4, female 15.2, pup 17.3.
  - densitycheck and shapecheck: nothing on the otters. assetcheck: 0 orphans.
  - UV alpha: 0.
  - Only the sea otter shapes and skins changed. The skunk diffs in the tree are another agent's.

## f3-10: the sea otter's face (coordinator grade of f3-9)

f3-9 grades: sea otter 4.3 (was 4.2), pup 4.25 (was 4.15). The shoulder hump, the frost blend and the float are all kept. The fault
this round was the face, adult and pup. Each eye sat in a 3-4 texel dark patch on a flat white face, and with the black nose it read as
a panda.

- Face colour: a FACE palette of its own, a warm cream-grey for the adult (204,194,171 at its palest, was near white 228,223,208) and
  a soft buff for the pup. It is used on the head, crown, jaw and muzzle. The neck frost keeps its palette, so the face still runs into
  it.
- Ticking: 1-texel darker tips on the head, crown, jaw and ear, two steps down at 12% (pup 10%), with a few darker ones at 2.5%. The
  face is no flat block. On the male there are no brown coat specks on the head: they read as dirt.
- Eye:
  - Adult: one texel wide and two high at the skull's front, black below and a wet dark (62,51,44) above. One faint shade texel sits
    behind each, and one faint shade texel on the front face.
  - Pup: one black texel with one shade texel behind it, and one shade texel on the front face. No patch.
- Muzzle: the whisker roots are a few scattered dark dots (55% of the old grid, coat-brown on the adult) on the cream pad. The broad
  dark nose pad is unchanged.
- The head lid is left for the next round. The shapes are unchanged (paint only), and the river otter's skins are byte-identical.
- Checks:
  - stepcheck: nothing on the otters.
  - stylecheck: 0 numbers outside the bands; vd male 15.1, female 14.3, pup 16.7.
  - densitycheck and shapecheck: nothing on the otters. assetcheck: 0 orphans.
  - UV alpha: 0.
- Scenario: as f3-9 (the sea otter and the pup in profile and at 3/4, plus the float shot).

## f3-w1: the wolverine's face, adult and kit (coordinator, from f3-7's 3/4 front)

The wolverine kit (4.1) is the family's lowest. The fault was the head. The face was a flat dark-brown front with no readable features:
the eyes were lost in the brown and the muzzle did not stand out. Across the brow sat a pale tan slab that read as a lid or visor. On
the kit it was a dark box with a pale lid.

- Brow band, now fur rather than a plate. It is one dithered field over the skull and its chamfer slabs:
  - It rises from just above the eyes (on the forehead's front face down to the eye line) and fades back over the crown in front of
    the ears.
  - Every edge fades over about 2 texels.
  - The colour is a grizzled silvery buff (griz 0.3-0.7 with 22% brown tips). It runs down the sides between eye and ear, and the
    crown behind the ears stays brown.
  - The hdT slab is no longer a flat tan lid; it takes the same field.
- Eye: 2x2 at the skull's front, with a wet highlight (150,132,116) at its upper front and a lighter brown rim texel behind it.
  - The adult's is three black texels. The kit's is one black and two soft dark, so it reads bigger on its larger head without
    breaking the young-eye rule.
  - On the front face there is one texel.
  - The mask round it is as before (adult coat 0.2, kit 0.3).
- Muzzle: it was already its own box, 1.45 units proud of the skull's front and 1.4 lower than the forehead. It now reads by tone:
  - a mid brown, its bridge lighter;
  - the front darker round a broad black nose (1.5 wide, was 1.0);
  - a one-texel buff lip line along the bottom of the sides and front.
  - Its width stays within one texel a side of the skull: stepcheck's muzzle-plug rule, so the taper is paint.
- Only the wolverine's shapes (the nose) and skins changed. Fisher and marten are byte-identical.
- Scenario: `make_mustelids_f3scenario.py --wolv` writes fauna3-weasels-wolv.yaml: the fox and the wolverine in profile, the wolverine
  and the kit at 3/4. Estimated 7 min.
- Checks:
  - stepcheck: nothing on the mustelids, eye rules included.
  - stylecheck: wolverine adult and kit ok, vd 16.1 each.
  - densitycheck and shapecheck: nothing. assetcheck: 0 orphans.
  - UV alpha: 0.

Rework paused here (2026-12-21, on the user's call); open faults: the sea otter's eyes (adult and pup) vanish from 3/4 front since f3-10, and the sea otter's head lid (a flat crown plate standing proud of the skull); f3-w1 (wolverine face) was queued but is ungraded.
