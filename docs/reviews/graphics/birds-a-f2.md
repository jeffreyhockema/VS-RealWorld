# Fauna round 2, birds-a: Cooper's hawk, ruddy duck, green heron, ruffed grouse, California condor

Brief: FAUNA-2026-12-21.md. Rubric and checks: WORKFLOW.md. Grades below are the maker's own, from offline renders; nothing here has been seen in game yet.

## What was built

| Bird | Rig | Forms | Length / span | Marks |
|---|---|---|---|---|
| Cooper's hawk | raptor | adult, immature | 43 / 80 cm | dark cap, red eye, rusty bars; long rounded banded tail with a white tip; immature brown, streaked, yellow eye |
| Ruddy duck | duck | drake (about Mar-Aug), winter drake (from Sep), hen | 39 / 57 cm | cocked stiff tail (level in flight), sky-blue bill, white cheek, chestnut body; the `months` of the forms switch the drakes |
| Green heron | heron | adult | 45 / 66 cm | hunched, short crest, chestnut neck with a white line, slaty green back, yellow legs |
| Ruffed grouse | quail | male, female (own shape, 0.92) | 44 / 57 cm | crest, black ruff (small and brown on the female), banded tail with a black band |
| California condor | vulture | adult, juvenile | 120 / 290 cm | bare orange-pink head, black ruff, long white underwing patches, spread primaries; juvenile dark-headed, mottled underwing |

Files per bird: tools/birds/data/{birds,tuning}/<code>.json, docs/birds/research/species/<code>.md, refmarks entry, generated shapes, skins, config and entity.
Generator additions (opt-in): `proportions.parts` (rigs/parts.js), `tailCock`, `tailFanTrim`, `fingerGap`; documented in tools/birds/modelgen/README.md.

## Reference photos

reference/photos/birds/<code>/ (untracked), refs.json with link, author and licence (CC0, public domain, CC BY, CC BY-SA). Listed in each research profile.

## Offline sheets (untracked, reference/photos/graphics/birds-a/offline/)

- compare-photos.png: every form beside its photo at the same bill-tail length
- perched-small.png (hawk, duck; beside red-tailed hawk, mallard, vanilla hen), perched-ground.png (heron, grouse; beside sooty grouse, great blue heron, hen), perched-condor.png (beside turkey vulture, hen)
- flight.png: under and upper side, beside red-tailed hawk and turkey vulture

## Checks (2026-12-20)

- modelgen validate: ok, all five (warnings only for fringed end faces that are fully transparent).
- Every existing species rebuilt with the old and the new generator: 279 files byte-identical.
- shapecheck ok; assetcheck 0 orphans, colour maps 40 of 40 (none added); scenariocheck ok, about 12 min.
- densitycheck: 1 finding, the ruffed grouse hen's tail base (0.59 of the median, limit 0.6; a sliver under the coverts), left as is.
- stepcheck: 0 findings, 1 warning (Cooper's hawk head chain has 7 boxes, limit 6: the two brow ridges).
- validate.py: the only messages about these birds are names and descriptions missing from en.json, until merge_lang.py is run (see Integration).
- stylecheck bird, distance from vanilla (0 = vanilla): condor 14.0 / 19.4, green heron 18.9, ruddy duck 20.1-25.2, ruffed grouse 26.0 / 26.6, Cooper's hawk 29.0 / 29.6. Accepted birds: red-tailed hawk 14.0 / 20.9, turkey vulture 18.8, mallard 22.0 / 25.2, sooty grouse 21.6 / 23.6.

Texel size: the condor is at vanilla's 2 px a voxel (at 3 it was 23.1 and 28.3). The four small birds are at 3 px, finer than their sister species (about 2): tried
at 2, the hawk's streaks became blotches and the grouse lost its crest, with the distance unchanged for the hawk, duck and heron and 5 better for the grouse.

## Own grades (offline; In context not graded before the run)

| Bird | Sil | Pal | Val | Pix | Det | Craft | Anim | Evidence, and the weakest point |
|---|---|---|---|---|---|---|---|---|
| Cooper's hawk | 4.5 | 4.5 | 4.5 | 4.25 | 4.5 | 4.5 | 4.5 | Long tail and flat dark cap read at once. Highest style distance of the five; finer texels than the red-tailed hawk. |
| Ruddy duck | 4.5 | 4.5 | 4.5 | 4.5 | 4.75 | 4.5 | 4.5 | Bill, cheek and tail unmistakable. The body is a plain long box, longer than the round bird of the photo. |
| Green heron | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.25 | Hunch and colours match both photos. The stalk was seen only as single frames. |
| Ruffed grouse | 4.5 | 4.5 | 4.25 | 4.25 | 4.5 | 4.25 | 4.5 | Crest, ruff and tail band right. The mottling is busy beside the sooty grouse; no drumming or fanned-tail display. |
| California condor | 4.75 | 4.5 | 4.5 | 4.5 | 4.75 | 4.5 | 4.5 | The soaring underside matches the photo. The pale upperwing bar runs across the opened wing; on the real bird it runs along it (shared `wingBars` mark). |

Animation is graded from key frames in the preview sheets, not from motion.

## In-game run

tools/clientrig/scenarios/fauna2-birds-a.yaml: one fixed camera on the Waldport beach, a one-block ledge with a vanilla hen on it (AI removed), a pool behind; 17 shots,
each with its own plate; a dusk group; habitat scores at two Oregon places. Output: reference/photos/graphics/birds-a/f2-1.

## Integration (for the coordinator)

- **Shared generated files, not committed here:** itemtypes/creature/creature.json, lang/parts/birds.json, patches/bird-wingspan.json, wingspan/config/species/realworldassets.json.
  They are up to date in the tree with birds-b's four and these five. Then run tools/assets/merge_lang.py (en.json).
- **Realms:** the biorealms.json rows are in already.
- **Spawning** is the birds' own system, from the tuning (no spawn row needed); all numbers are estimates:

| Bird | Temp C | Rain | Forest | Height m | Latitude | Water | Group (winter) | Abundance |
|---|---|---|---|---|---|---|---|---|
| Cooper's hawk | -8..40 | 0.06-1 | 0.2-0.8 | -100..2700 | all | none | 1 | 0.18 |
| Ruddy duck | -4..36 | 0.04-1 | 0-0.3 | -100..2000 | all | required | 1-3 (4-14) | 0.45 |
| Green heron | 2..40 | 0.1-1 | 0-0.8 | -100..900 | 32-49.1 | required | 1 | 0.22, low in winter |
| Ruffed grouse | -16..26 | 0.35-1 | 0.4-1 | 0..1900 | 40.2-49.1 | none | 1-2 (1-4) | 0.25 |
| California condor | 2..38 | 0.15-1 | 0-0.7 | -100..2700 | 33.9-37.6 and 40.2-42.4 | none | 1-2 | 0.05 |

  The condor cannot be held to the coast by latitude alone; a longitude limit would need code.
- **Cooper's hawk prey:** `prey` never takes a bird (by design), so the list is ground squirrels, pika, young rabbits and hares, fence and horned lizards. When the
  Douglas squirrel, the kangaroo rat or the new lizards land, add their codes to tools/birds/data/tuning/coopers-hawk.json.
- **Zoo:** condor and Cooper's hawk in "Mixed oak savanna and woodland" or "Chaparral" (condor also "Redwood and coast forest"); ruffed grouse in "Westside Douglas-fir"; ruddy duck and green heron in "Wetland, marsh and riparian forest". One of each form.
- **Drops** (by the generator, from the mass): hawk 4 feathers + 0.4 raw poultry, duck 5 + 0.5, heron 2, grouse 5 + 1 (own yield), condor 37 feathers and no meat (37 is what the mass rule gives; cap it if that is too many).
- **Voices:** pending with the voices agent; the arrays are empty. The grouse's drumming belongs there.
- **Not ours, seen on the way:** the committed shapes of the kestrel and the California, glaucous-winged, Heermann's and western gulls lack the `hover` animation the generator writes today: they need a rebuild.

# Round 2 (2026-12-21)

Run f2-1 (reference/photos/graphics/birds-a/f2-1/20261220-233820-8165-fauna2-birds-a): 6 of 17 shots passed shotcheck, 11 cut the birds off at the frame's bottom; two of three
ducks of the water shot stood in the granite rim, sea lions were in view, and the last teleport left the 60 km world. The coordinator's grades: hawk 4.4, heron 4.3, duck 4.0, grouse 4.1, condor 4.4.

## Changes

- **Cooper's hawk:** cap a tilted slab with a step at the nape; the breast swells in front of a body that tapers to the tail.
- **Ruddy duck:** body a fifth shorter (0.38 of the length, was 0.47) and a third deeper; bigger head; back rounded with a tilted rump and shoulder slab; the tail is separate spiky feathers cocked up; a third of the body's depth under water (was 0.4 of a flatter body).
- **Green heron:** crouched forward; the neck three tilted parts folded to the breast; bill level; two-step shaggy crest; pale stripe down the neck's middle.
- **Ruffed grouse:** rows of pale streaks on a rufous-brown back, dark bars on pale flanks, fine tail bars and one black band, a thin three-step crest.
- **California condor:** the folded wing's line is a broken grey edge; the white under the wing is widest at the body and steps down outward.
- Only the species files changed, no shared generator code; no animation touched.

## Checks

- modelgen validate ok (all five); existing species 279 files byte-identical; shapecheck ok; assetcheck 0 orphans; scenariocheck ok.
- densitycheck: the ruffed grouse hen's tail base again (0.59, limit 0.6). stepcheck: 0 findings, 1 warning on both grouse (head chain 7 boxes, limit 6: the crest's three steps); the hawk's is gone.
- stylecheck, distance from vanilla: condor 16.4 / 21.4 (was 14.0 / 19.4), green heron 18.6, ruddy duck 20.3-25.6, ruffed grouse 24.7 / 25.9, Cooper's hawk 29.0 / 29.4.
- Offline sheets: reference/photos/graphics/birds-a/offline-r2/.

## Own grades (offline only)

| Bird | Sil | Pal | Val | Pix | Det | Craft | Anim | Evidence, and the weakest point |
|---|---|---|---|---|---|---|---|---|
| Cooper's hawk | 4.5 | 4.5 | 4.5 | 4.25 | 4.5 | 4.5 | 4.5 | The breast now swells and the cap tilts. Finest texels and highest style distance of the five. |
| Ruddy duck | 4.5 | 4.5 | 4.5 | 4.5 | 4.75 | 4.25 | 4.5 | Short and deep, spiky tail up. From the side the tail feathers are thin lines; the flank is still a flat wall. |
| Green heron | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.25 | 4.25 | The crouch and the wedge neck read. From the side the pale stripe is only a sliver; it shows from the front. |
| Ruffed grouse | 4.5 | 4.5 | 4.5 | 4.25 | 4.5 | 4.25 | 4.5 | Streaks and bars are in rows. The male's ruff is one tilted black block from the side. |
| California condor | 4.75 | 4.5 | 4.5 | 4.5 | 4.75 | 4.5 | 4.5 | The hard white stroke is gone. One wing's white shows a dark strip where two plates overlap in the soar sheet: look for it in the run. |

## Run f2-2

The scenario now uses birds-b's sand plot and pit camera, one bird per shot, with field of view, pitch and turn solved from the bird's projected box over the animation (24 bird shots,
40-46 % of the frame's height; the two wide gliding shots are bound by their width). The projection was checked against birds-b's first run (burrowing owl from the front: 846, 417, 1074, 964 worked out,
832, 416, 1076, 964 measured), which also gave the camera's true eye height, 0.9 over the sand. Wild animals are killed before every species; the dusk group and the far teleports are gone.
Not covered: natural spawning, dusk, motion.

# Round 3 (2026-12-21)

Run f2-2 (20261221-000119-13002): 25 of 25 shots passed. Grades: hawk 4.45, condor 4.4, heron 4.35, grouse 4.25, duck 4.15.

## Changes

- **Hairlines (all five):** cut-away edges sampled their neighbours in the atlas. `cleanEdges` (opt-in) gives every face a 1 px gutter of its own border texels and leaves out faces that are cut away completely.
- **Right wing (all five):** the shared rig puts the right wing's covert and tertial plates on the inside of the arm. That was the dark strip in the condor's underwing white, and why its grey edge showed on one side only. `platesOut` (opt-in) puts them outside. Every other bird still has the fault.
- **Ruddy duck:** head about 14 % lower and 14 % narrower relative to before, set further back; crown in two tilted steps; the cheek is a raised white slab that narrows to the rear; the eye sits above it; the rig's upright chest box is gone, the breast is two tilted slabs with a narrower prow, drawn with feathers.
- **Ruffed grouse:** two ragged dark tufts down each side of the neck; three tail slabs a side, cupped; flank bars one dark to two buff texels.
- **Cooper's hawk:** level rufous bars one texel wide on whitish, with gaps, most at the sides; wider white tail tip.
- **Green heron:** face and bill root step down to the bill; pale feather edges in rows along the wing.
- **California condor:** only the two shared fixes; the grey edge no longer paints the plate's inner side.

## Checks

- modelgen validate ok; the 307 bird files (all species, rebuilt from the committed data) byte-identical with the old and the new generator; shapecheck ok; assetcheck 0 orphans; scenariocheck ok, 14 min.
- stepcheck: 2 findings, the rear ends of the duck's raised cheeks ("cheeks are paint"), kept because the raised cheek was asked for. Warnings for long head chains: duck 11 boxes, heron 8, grouse 7 (limit 6).
- densitycheck: the grouse hen's tail base again (0.59).
- stylecheck, distance from vanilla: hawk 25.2 / 27.4, duck 24.5-26.7, heron 22.9, grouse 20.4 / 21.9, condor 21.8 / 26.6. The texture sheets now have gutters, which count in this measure, so the numbers do not compare with round 2.
- Offline sheets: reference/photos/graphics/birds-a/offline-r3/. The offline renderer does not show the hairlines, so only the run can confirm that they are gone.

## Scenario

Two faults of run f2-2 fixed: the turn that centres a bird went the wrong way (the hawk, grouse and condor stood left of the middle), and the camera looked south-west while the pool was north-west,
so both "swim" shots showed a duck on sand, seen from the front and three-quarter. The flapping shots are framed closer.

# Round 4 (2026-12-21)

Run f2-4 (20261221-001919-15377): 23 of 25 passed; the two swim shots showed no duck. Grades: hawk 4.5, condor 4.45, heron 4.4, grouse 4.4, duck 4.3. The hairlines were still there.

## Changes

- **Hairlines (all five):** no edge face was opaque beside a cut one; the strips are transparent past the wing tip in the files. The likely cause is the game's smaller mip levels, where a
  thin strip seen edge-on takes the colour of its neighbours (not proved). `cutPlates` (opt-in, modelgen/cutplates.js) takes the cause away whatever it is: every plate with cut texels is built as boxes that cover
  its painted texels only, and the skins have no transparent texel. The validator now fails such a species if one is left.
  Before: 18-37 faces with transparent texels per shape, 12-27 thin sides beside a cut big face. After: 0 and 0 in all six shapes and ten skins.
  Cost: 64-92 boxes a bird instead of 45-54; animated bones unchanged.
- **Ruddy duck:** cheek painted flush again, large with cut corners, in three whites, the eye above its middle; the breast is one tilted slab almost as wide as the body, without prow, notch or ledge; the white strip by the leg is two soft tones.
- **Ruffed grouse:** shorter neck tufts that end before the body, so no specks; eye lower and further forward with a pale ring; level broken bars on the breast.
- **Green heron:** short buff dashes in staggered rows, every second texel row, instead of three bars.
- **Cooper's hawk, condor:** only the hairline change.

## Checks

- modelgen validate ok; all species rebuilt from the committed data, 307 files byte-identical; shapecheck ok; assetcheck 0 orphans; scenariocheck ok, 9 min.
- stepcheck: 0 findings; warnings for long head chains: heron 11 boxes (its crest is five boxes now), duck 7, grouse 7. densitycheck: the grouse hen's tail base (0.58).
- Offline sheets: reference/photos/graphics/birds-a/offline-r4/.

## Run f2-5

Only the shots that changed: 11 birds, no hen. The pool is dropped: the plot reference moved when the camera did, and it was dug deep. The swimming pose stands on the sand, which cuts the duck where the water's surface would.

# Round 5 (2026-12-21): ruddy duck and ruffed grouse only

Run f2-5 (20261221-004037-18615): 11 of 11 passed, the hairlines are gone. Grades: condor, heron and hawk 4.5 (done); grouse 4.45, duck 4.4.

- **Ruddy duck:** the cheek is three texel rows high, from the bill to well behind the eye, in two near-whites, rear corners cut, and meets the front face's white at the same height; a thin dark chin closes it below.
  The drake's flank and belly are rufous, darker below; only the under-tail is white. The hen keeps her two pale bars with less contrast. Calmer texel noise on all three forms.
- **Ruffed grouse:** one solid fan a side instead of two forks: a thicker root on a plate that is ragged only along its rear edge, black-brown with a faint lighter bar near it. Flank bars one texel pale, one dark brown behind it, one buff.
- Checks: modelgen validate ok, no transparent texel in either bird; no generator code changed; shapecheck, assetcheck and scenariocheck ok; densitycheck: the grouse hen's tail base, as before; stepcheck: 1 finding (the duck's bill is 1.3 texels a side narrower than the new chin, limit 1; the bill itself did not change) and the long head chain warnings.
- Offline sheets: reference/photos/graphics/birds-a/offline-r5/. Run f2-6: five shots (drake side and three-quarter, hen side, grouse male side and three-quarter).
