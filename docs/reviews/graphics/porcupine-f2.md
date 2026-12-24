# Fauna round 2: North American porcupine (porcupine)

Erethizon dorsatum, adult male and female plus young, codes `porcupine-{adult,baby}-{male,female}`. Brief: FAUNA-2026-12-21.md. Round 1
graded in game by the coordinator: adult 4.35, young 4.3. Round 2 is below, seen offline only.

Files: tools/assets/fauna/make_porcupine.py (shape, skin), `_anim.py`, `_entity.py`, `_sheet.py`, `_scenario.py`; rig, leg solver and brush from
make_badger_lib.py and make_badger_anim.py. Photos with author and licence: reference/photos/graphics/porcupine/photos/sources.txt (nine, Wikimedia
Commons). Sheets: reference/photos/graphics/porcupine/offline/ (views-, yard-, anim- for porcupine and porcupine-kit; over-porcupine, poses, sit).

## Round 2 (2026-12-21)

| Fault in game | Now |
|---|---|
| Coat reads as camouflage | Each quill is a line one texel wide, 4 to 6 long, along the lie of the coat: dark root, pale tip, on every other row and staggered. Few and brown on shoulder and belly, dense and yellow on loins, rump and upper tail. Black-brown guard hairs on the crest |
| Back a flat roof with a step | Two slabs, 23 degrees up and 7 down, meeting behind the shoulder; the top planes are left and right pairs that slope like a low roof; a third pair of crest planes breaks the edge |
| Pale pig snout | Muzzle shorter and as dark as the head, nostrils one texel each, eye one texel with a faint light beside it, white-tipped strokes on the brow |

`loc` in stylecheck: 269 and 171 (were 343 and 313, limit 288); both skins are in all of vanilla's bands. No two parts share a plane. The sections below
describe round 1 where they differ. Run: the same scenario, now side porcupine and defend, 3/4 front porcupine and young, 3/4 rear porcupine, front badger;
output reference/photos/graphics/porcupine/f2-2.

## Round 3 (2026-12-21)

Round 2 graded in game by the coordinator: adult 4.45, young 4.4. Changed since, seen offline only:

- Face: a stepped muzzle (a new, narrower nose box) with one soft dark pad, no nostrils, no orange teeth. The eye sits on the skull's corner, on both the
  side and the front face, two texels high, black with a light in it (the young: one dark texel a face), paler brown round it.
- Crest: nine small upright tufts of single hairs, leaning back 10 to 20 degrees steeper than the coat, uneven in length, about half with a pale tip.
- Forehead: six small planes in place of one; every other hair stands alone and only its last one or two texels are white.
- Young: single pale ends on back and flanks.

70 elements, `loc` 267 and 184. Run: side, 3/4 front, front and young 3/4 front; output reference/photos/graphics/porcupine/f2-3.

## The coat (round 1)

59 elements (53 in round 1: 22 boxes, 4 claw planes, 27 fur planes). Every fur plane is one flat piece hinged at its front edge, its rear edge free, ragged and
slightly lifted, so all hair sweeps back: four along the back, three rows down each flank, a skirt, two midline crests of long dark hair, a brow,
cheeks, fans on rump and tail. One drawn face each; no two parts share a plane. Raising the quills is one rotation (rotationZ) at each hinge.
The skin is ticked: along every row of texels one hair after another, a dark foot and a pale end, rows out of step. Straw ends on head, shoulders and
flanks; cream with a dark tip on rump and tail. The young one is nearly black (photo 07).

## Proportions

| | Photo | Model |
|---|---|---|
| Back height, scaled to nose-to-rump | 9.55 units (porcupine-16, a walking animal side on) | 9.55 |
| Highest point | over the loins (16, 17, 24) | the same |
| Tail | about 0.35 of nose to rump | 0.33 |
| Texels a block | | 43 |

## Behaviour (vanilla tasks only)

Within 3 blocks of a player or predator it turns away and waddles off with the quills up (`bristlewalk`). Within 1.2 it strikes: 2.5 damage, tier 1. The
melee task faces its target, so the turn is in the animation: the body swings 160 degrees, slaps with the tail on the frame the damage falls, and
swings back. Hurt, it trots off for 12 seconds. It never follows, never hunts. Asleep 8 to 17 h. `defend` (hunched on the spot, tail lashing) is a rare
idle, and what `starttask defend` plays.

## Self-grades of round 1, offline only

| Line | Adult | Young | Evidence, and the weakest point |
|---|---|---|---|
| Silhouette | 4.5 | 4.4 | Outline on photo 16 fits; shaggy, not spiky |
| Palette fit | 4.5 | 4.4 | stylecheck: all in vanilla's bands but `loc` |
| Value and contrast | 4.4 | 4.2 | Luminance p2 to p98 31 to 209. Seen from straight ahead the dark face hardly parts from the dark chest |
| Pixel style | 4.3 | 4.3 | One grid; `loc` 343 and 313 against a limit of 288, the busiest coat of the three |
| Detail and identity | 4.5 | 4.3 | Quilled rump and tail, blunt dark face, orange teeth, claws |
| Model craft | 4.3 | 4.2 | From straight ahead the flank planes show as thin blades. The young one's crest has a notch at the shoulder |
| Animation | 4.3 | 4.3 | Filmstrips only. At the lowest key planes go under the ground: tail 1.7 units (8 cm) in the slap, flank 1.7 in death, tail 0.9 in `sit` and 1.0 in `run` |
| In context | - | - | needs the run |

`sleep` is a ball with the eyes open. No climbing.

## Checks (2026-12-21)

shapecheck clean, densitycheck 0, assetcheck 0 orphans and 40 of 40 colour maps, scenariocheck 0 unknown and 9.8 min, `rig.py --dry-run` ok.
stepcheck: one finding, "eye larger than one texel" on the young; the eye is one texel, the others counted are dark coat behind it. validate.py exits 1; of
this species it names only lang keys missing from en.json (run merge_lang.py).

## In-game run, round 1

fauna2-porcupine.yaml: side raccoon, porcupine, defend; 3/4 front porcupine, sit, young; 3/4 rear porcupine; and the badger from the front (its new ears).
Output: reference/photos/graphics/porcupine/f2-1.

## Integration (for the coordinator)

- **Rows:** OwnFauna, DensityPlan, OrdinaryFauna, ZooSitePens and biorealms.json already have it. Sources for the range: Washington, sea level to treeline
  in the forests of every county but San Juan and Island, and wooded or brushy streamsides in the open country
  (naturemappingfoundation.org/natmap/maps/wa/mammals/WA_porcupine.html). Northern California, most regions and habitats: Appel and others 2017
  (research.fs.usda.gov/treesearch/54480). These agree with your three boxes. Read as search summaries, not in full; a secondary source has it in Oregon mostly
  east of the Cascades; I found no source for its absence from the southern deserts, nor for the 3,300 m.
- **Lang:** merge_lang.py for lang/parts/porcupine.json. **Item:** own file creature-porcupine.json.
- **Zoo:** pine wood; no config/zoo.json entries yet.
- **Drops:** red meat 1.5 to 2, small raw hide 0 to 1, fat 0.5; young 0.4 meat.
- **Predators:** the fisher is its classic hunter; the cougar and bobcat too. None of them lists it yet.
- **Sounds:** vanilla's raccoon calls, reused.
