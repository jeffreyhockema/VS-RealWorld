# Fauna round 2: snakes (2026-12-21)

Gopher snake, common garter snake (the red-spotted coast form), California kingsnake, California mountain kingsnake, desert rosy boa. One slender
snake model with other numbers. **Everything below was seen offline only; the grades are my own and wait for the run.**

- Generators: `tools/assets/fauna/make_snakes.py` (entities, items, lang, `--sound`), `make_snakes_shapes.py` (model, poses, animations),
  `make_snakes_paint.py` (skins), `make_snakes_sheet.py` (offline sheets), `make_snakes_scenario.py` (`fauna2-snakes.yaml`)
- Photos and their licences: `reference/photos/graphics/snakes/photos/sources.txt`. Sheets: `reference/photos/graphics/snakes/f2-1/offline/`

## The model

- 14 to 22 body segments (short where the body bends, long where it runs straight), 48 to 68 boxes. A segment is a belly box and two back slabs
  rolled outward, so the back is round; the thin end of the tail is single boxes. Neighbours overlap 0.5 to 1.0 units and alternate segments sit
  0.07 higher, so no wedge gaps and no two faces in one plane.
- The chain hangs on a segment in the middle of the body. A pose is a list of headings along the body, solved into turns, and the shape's rest is
  itself such a pose. A check keeps parts that are not neighbours from running into each other (least gap 0.8 units).
- Thickest at 42 to 50 % of the length, neck 60 to 76 % of that, a fine tail (the boa's blunt).
- Texels: 128 a block for the gopher snake, 160 for the others, 320 for the hatchlings (own proportions: a bigger head, fewer segments).

| | length | at rest | segments |
|---|---|---|---|
| gopher snake | 1.30 m | 0.73 x 0.29 | 22 |
| garter snake | 0.70 | 0.45 | 18 |
| California kingsnake | 1.00 | 0.62 | 21 |
| mountain kingsnake | 0.80 | 0.52 | 19 |
| rosy boa | 0.70 | 0.46 | 16 |

Hatchlings: 35 to 40 % of the adult.

## Skins

In the body's own coordinates (texels from the snout, texels from the spine), so a pattern runs through the joints. Gopher snake: dark brown saddles
every fifth texel, darker on the neck, ringed on the tail, small flank spots between, a dark bar from eye to eye and down to the mouth. Garter:
three pale-yellow stripes on near black, red-orange flecks between. California king: dark and cream bands, wider toward the belly, barred lips.
Mountain king: black, red, black, white, the snout black. Boa: three rust stripes on blue-grey.

## Animations

idle (breathing, a slow turn of the head, the tongue out twice), walk and run (a wave from head to tail along one curve that lies still in the
ground; the playback speed comes from the movespeed, so the body should not slide), bask, hurt, die (the middle rolled belly up), attack
(neck drawn back into an S, then out; gopher snake and kingsnakes), defend (gopher snake: loose coil, raised S, jaw corners spread, tail shaken).

## Behaviour

- All flee: range and speed gopher 4 blocks, garter 5 and quickest, California king 3.5, mountain king 3 and slow, boa 3 and slowest.
- Gopher snake: when something big comes within 1.8 blocks it bluffs for 2.4 s (display and hiss), at most every 9 to 16 s, then flees. The task is
  the rattlesnake's warning: a melee attack with damage 0 of the type Heal. It harms nobody. No poison, no attack on players by any of the five.
- Hunting by the pair of tasks other predators use, every 6 to 30 game hours within 6 blocks: gopher snake field mice, chipmunks, young ground
  squirrels, cottontails and pikas; California king young rattlesnakes, fence lizards, field mice; mountain king fence lizards. Boa and garter: none.
- Drops: bushmeat, as the rattlesnake without venom.

## Sound

`sounds/creature/gophersnake/hiss1.ogg`, `hiss2.ogg` are **synthesised** (filtered noise that swells and dies, with a dry tick for the tail,
`make_snakes.py --sound`). I found no recording of a gopher snake under a free licence. Nobody's recording is in them, so no credit is due.

## Checks

- shapecheck, densitycheck, assetcheck clean; scenariocheck 0 unknown codes, estimated 14 minutes (the lizards' 12.4 took 8); rig dry run ok.
- stepcheck, 10 findings, none acted on: `snout` (`jowl`) "stands proud of the jaw" is the snout lying on the lower jaw, no step on the outline; the
  gopher hatchling's "eye larger than one texel" is the dark bar through the eye.
- stylecheck: the boa is inside every band. The other four are over on one number, the local contrast (444 to 711, limit 288): it is the banding
  itself. A faint second grain brought the share of equal neighbours into the band (0.54 to 0.62 before, 0.2 to 0.4 now).
- validate: one problem, not ours (`hoe-slab`).

## Self-grades (offline)

| | silhouette | skin | style beside the hare | motion (strips) | grade |
|---|---|---|---|---|---|
| gopher snake | 4.5 | 4.5 | 4.4 | 4.5 | 4.45 |
| garter snake | 4.4 | 4.4 | 4.4 | 4.4 | 4.4 |
| California king | 4.5 | 4.5 | 4.4 | 4.4 | 4.45 |
| mountain king | 4.5 | 4.6 | 4.4 | 4.4 | 4.5 |
| rosy boa | 4.4 | 4.4 | 4.4 | 4.3 | 4.4 |

Weakest points: the garter snake's segments are long for its girth, so its bends look angular; the boa's stripes nick at the tightest bend.

## Look for in the run

The display (07) must show the raised coil: it is started by `starttask defend`. In 10 a kingsnake flees from a frozen fox: does the wave show, and
does it slide? Specks at the joints and shimmer of the thin tail. 11 is the desert iguana's last touch (lizards-f2.md).

## Integration

The coordinator has already written rows, densities, zoo homes and realms. To know:

- **The kingsnakes are one entity file with a type variant** (`kingsnake`, type `california` or `mountain`, then age and gender), as the rattlesnake.
  Pace, warmth, health and prey differ by `ByType`.
- Runtime temperatures in the entities: gopher 12 to 38 C, garter 8 to 34, California king 12 to 38, mountain king 10 to 32, boa 15 to 38.
- Lang: `lang/parts/snakes.json` for merge_lang.py.
- `make_snakes.py` rewrites the entity files without the `biorealm` attribute: run the realms script after it (the same goes for make_lizards.py).
- The game matches a task's `entityCodes` against the code without its domain, and ignores players in creative mode. An entry such as
  `realworldassets:rattlesnake-*` in the flee lists of the squamates and lizards therefore probably never matches. Not changed.
- Not done: the snakes in the prey lists of hawks, roadrunner and foxes.

## Run f2-1 (20261221-003259-17490): gopher 4.4, California king 4.45, mountain king 4.35, garter 4.2, boa 4.2 (iguana 4.45)

The coordinator's grades. The display works. The fault of all five was the joints: the rolled back slabs of one segment stabbed through the
next, stubs stood out past the outer corners, the garter kinked by 40 to 60 degrees. The sections above describe that model; replaced in f2-2:

- **Cross-section.** A box with a box on it, one texel narrower a side and one higher, all faces level or upright. Overlapping neighbours hide in
  each other. Height differs by 0.025 and width by 0.02 units from one to the next against flicker.
- **Joints.** The number and place of the cuts follow from the resting curve and the slither's waves: no joint turns more than 19 degrees at rest
  (gopher snake 35 segments, 74 boxes; the others 27 to 32 segments, 55 to 66 boxes). A box passes its joint by half its width times tan(half the angle).
- **One texel grid** runs through the whole body from the snout; a box's uv starts where the box starts, with fractions, so patterns do not jump
  at a joint and width and height taper evenly down to the tail's tip.
- **Resting curves** longer and shallower: gopher snake 0.99 x 0.27 blocks, garter 0.58, California king 0.77, mountain king 0.62, boa 0.55.
- **Skins.** Boa 3.4 units thick (was 4.1), warm grey, duller and narrower straight stripes. Mountain king: clean rings, no notches; the black is one
  texel on the back as on the sides (a wider black there read as a notch again). Garter: a stripe one texel wide on the spine. Gopher snake: the
  muzzle wider and in the head's colour. All: the eye on the front corner of the skull, so it shows from three-quarter front. California king: pale nose.
- **Animations** over the new segments; the display's coil searched again (least gap 2.0 units, head 11 units up); wave and playback speeds recomputed.
- make_snakes.py now keeps the realms already in the entity files.
- Iguana: a finer, slightly darker net with single pale spots in rows; the eye one texel on each face of the skull's front corner.

Checks: shapecheck, densitycheck, assetcheck clean; stepcheck only the bar behind the gopher hatchling's eye (2); stylecheck: local contrast over
the band as before for the banded ones (364 to 657, limit 288), its hatchling just over (297), the boa inside; validate one foreign problem.

Self-grades, offline only: gopher snake 4.5, California king 4.5, mountain king 4.5, garter 4.5, boa 4.45, iguana 4.45. Known: hairlines at the joints where
the body tapers fastest (neck, boa's tail), and the foot of the raised coil shows a few box corners from the front.

Run f2-2: side and top of each, gopher snake three-quarter and display, iguana three-quarter, and a loose boa seen from the side as it flees a fox.

## Run f2-2 (20261221-011101-20960): gopher snake 4.55, California king 4.55, mountain king 4.55, garter 4.5, boa 4.5: done (iguana 4.45)

The coordinator's grades; the five snakes stay as they are (d5e4cb07). The slither's frame was empty, the boa had left. Run f2-3 is short:

- **Desert iguana**, side and three-quarter. Its back is now a regular lattice, the same left and right: every other row across has single pale texels,
  staggered from one such row to the next, in brown; the rows between are a lighter brown. The brown weakens down the flank to short cross-dashes and is gone on the
  belly, and fades at the neck and hips. Tail: thin broken rings, every third texel row. Eye: 2 by 1 texels on the side of the head, a pale lid row above, no black
  on the front. Head: a warmer, pinker cream than the body, a small extra box rounds the snout off.
- **Slither** of the gopher snake from above, on the spot: a frozen wolf 3 blocks off makes it flee, 0.8 s after the spawn its AI is removed in the same burst of commands and
  `run` goes on. Three shots; the rig needs about 4 s a shot, so they are not 0.3 s apart, but the sleeps keep them off the cycle (0.6 s). The pictures' file times
  tell the phase between them.
- By the construction the wave goes from head to tail (the heading at a share x of the length from the snout is sin(phase - waves * x)). Not yet confirmed in game frames.

Checks on the iguana: shapecheck, densitycheck, assetcheck clean; stepcheck: the hatchling's eye too black (2 texels, as before), the adult clean; stylecheck: local contrast 354,
hatchling 487, over the band (288), up from 315 and 420 in lizards-f2.md because of the lattice; validate one foreign problem. Scenario 7 minutes, 0 unknown codes, dry run ok.
Self-grade, offline only: 4.5; the risk is that the lattice reads as a checked cloth from straight above.
