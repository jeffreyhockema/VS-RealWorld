# Fauna round 2: American badger and ringtail (badger)

Taxidea taxus and Bassariscus astutus, adult male and female plus kit, codes `badger-` and `ringtail-{adult,baby}-{male,female}`.
Brief: FAUNA-2026-12-21.md. Nothing below has been seen in the game yet.

Files: tools/assets/fauna/make_badger.py (badger shape and skin), `_ringtail.py`, `_anim.py`, `_entity.py` (entities, creature items, lang part),
`_lib.py` (rig, leg solver, atlas, brush), `_sheet.py` (offline sheets), `_scenario.py` (tools/clientrig/scenarios/fauna2-badger.yaml).
Rebuild: make_badger.py, make_badger_ringtail.py, make_badger_entity.py. Photos with author and licence: reference/photos/graphics/badger/photos/sources.txt.
Sheets: reference/photos/graphics/badger/offline/ (views-, yard-, anim- for each of badger, badger-kit, ringtail, ringtail-kit; over-badger, over-ringtail).

## What vanilla does, and what was taken from it

| Vanilla (raccoon, fox, wolf, bear) | Here |
|---|---|
| Two trunk masses tilted against each other | Badger body, abdomen and rump; ringtail body +9, abdomen -8 degrees |
| Shoulder and thigh slabs proud of the trunk | The same, with thin shins and flat feet under them |
| Planes of no thickness with ragged edges for fur | The badger's skirt, cape and cheek fringe; two crossed planes round each of the ringtail's four tail pieces |
| Strong brightness mottle over flat colour fields | One-texel strokes with the brightness residual of vanilla's bear and raccoon pixels over our own colour map |

No vanilla shape or colour pixel is copied.

## Proportions (measured, then checked in the overlays)

| | Reference | Model |
|---|---|---|
| Badger, back height at the photo's scale | 8.7 units (badger-70) | 8.1 |
| Badger, muzzle width : head width | about 0.45 (badger-21) | 0.50 |
| Ringtail, back height at the reference's scale | 7.0 units (ringtail-62, a skeleton) | 7.1 |
| Ringtail, tail | as long as nose to rump or longer | the same end point as the skeleton's |
| Texels a block | vanilla's cap in our rules 160 | badger 45, ringtail 53 |

The ringtail's legs are drawn straighter than the skeleton's crouch and its ears and eye larger than life, as identity marks.

## Self-grades, offline only

| Line | Badger | Kit | Ringtail | Kit | Evidence, and the weakest point |
|---|---|---|---|---|---|
| Silhouette | 4.5 | 4.3 | 4.5 | 4.3 | Low wide wedge with a skirt; long tail and ears. Overlays fit. The kits are close to scaled adults |
| Palette fit | 4.4 | 4.4 | 4.4 | 4.4 | stylecheck: all in vanilla's bands but `loc` (and `dens`, just, on the ringtail kit). The badger's buff rump and tail are warmer than most photos |
| Value and contrast | 4.5 | 4.4 | 4.5 | 4.4 | Luminance p2, p50, p98: badger 20, 137, 222; ringtail 27, 153, 233; vanilla fox 13, 95, 220 |
| Pixel style | 4.3 | 4.3 | 4.4 | 4.4 | One grid; the coats are busier than the raccoon's (`loc` over the band) |
| Detail and identity | 4.6 | 4.4 | 4.6 | 4.4 | Stripe, badge, white ears, foreclaws; rings, black tip, eye ring |
| Model craft | 4.3 | 4.3 | 4.3 | 4.2 | 48 and 37 boxes. A dark seam at the badger's waist in `sleep`; the ringtail's thigh slab is plain |
| Animation | 4.2 | 4.2 | 4.2 | 4.2 | Filmstrips only, blending not seen. Badger's jaw goes 1.2 units (5 cm) into the ground at the bottom of `dig`, 0.9 in `eat`; run paws miss by up to 1.9 units at full stretch, in the air |
| In context | - | - | - | - | needs the run |

Both `sleep` poses keep the eyes open.

## Checks (2026-12-21)

- shapecheck clean; densitycheck 0 findings; assetcheck 0 orphans, 40 of 40 colour maps (none added); scenariocheck 0 unknown, about 12 min.
- stepcheck 4 findings, kept: the badger's muzzle is 2.5 wide on a head of 5.0 (adult and kit), which is the animal's own proportion; two
  "eye larger than one texel" on the kit are the dark cheek badge, not the eye.
- validate.py exits 1. The findings about these two are names and keys missing from en.json, and "no description" for the 8 creature items, most
  likely for the same reason: run merge_lang.py and look again. Its other findings belong to other families.
- A search for boxes sharing a plane found four overlaps in the ringtail's tail and chest (they would have flickered); offset, now none.

## In-game run

tools/clientrig/scenarios/fauna2-badger.yaml: one sand plot, plates first. Side: raccoon, badger, ringtail, badger digging, ringtail standing.
3/4 front: raccoon, badger male, female and kit, ringtail and kit. Front: badger, ringtail (no raccoon, for the time limit). Digging and standing
start by task id (`starttask dig`, `starttask stand`) and then lose their AI; not tried before, so those two shots may show the idle pose.
Output: reference/photos/graphics/badger/f2-1.

## Integration (for the coordinator)

- **Already in the shared tree** (yours): rows in OwnFauna, DensityPlan, OrdinaryFauna, ZooSitePens and biorealms.json. They agree with what I would
  have proposed, with one question: does the badger's floor of 1 degree
  still leave it the high sagebrush of eastern Oregon, where it belongs? Not checked against the map.
  Herd size 1 for both. The entity files' own climate numbers are placeholders behind those rows.
- **Lang:** merge_lang.py for lang/parts/badger.json. **Items:** own file creature-badger.json; creature.json needs nothing.
- **Zoo:** badger in open grassland or sagebrush, ringtail in rocky canyon or chaparral; `ringtail` has no den mapping yet ("den" or "burrow").
  No config/zoo.json entries for either yet.
- **Drops:** badger (9 kg) red meat 2.6, medium raw hide 1, fat 0.6; kit meat 0.4. Ringtail (1.1 kg) meat 0.5, small raw hide 1, fat 0.05; kit meat 0.15.
- **Runtime group:** neutral since 2026-12-21 (it only defends itself).
- **Prey and predators:** the badger hunts ground squirrel, young marmot, pika, chipmunk, young cottontail and hare, rattlesnake, chicks.
  Great horned owl, coyote and bobcat could list `realworldassets:ringtail-*`; kits of both could join the coyote's list.
- **Info text:** the `itemdesc-` lines in the lang part can serve for the zoo.
- **Sounds:** vanilla's raccoon and wolf calls, reused; no recording of either species.

## After the first run (2026-12-21)

Graded in game by the coordinator: badger, sow and kit 4.5, ringtail 4.5, its kit 4.45. Then changed, offline only: the badger's ears are low, thick and dark
with a pale rim, one texel lower (they read as horns from the front); the brown line between head and neck is painted over with the stripe and the dark. The
porcupine's scenario has a front shot of it. After that run the ears showed as two white bars: now dark brown, a quarter narrower, with a pale rim one texel wide.

The ringtail's kit (4.45) got a small round of its own, offline only: the adult's eye in a round pale spectacle instead of a white mask (six dark texels round
the skull's corner, two of them on the front), a dusky brown nose that stands out less, and legs 0.4 units shorter, more bent at elbow and hock. Run: fauna2-ringtail-kit.yaml
(make_badger_scenario.py kit), output reference/photos/graphics/badger/f2-3.
