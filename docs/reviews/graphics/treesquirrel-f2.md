# Fauna round 2: Douglas squirrel (treesquirrel)

Tamiasciurus douglasii, adult male and female and young, code `douglassquirrel`. Brief: FAUNA-2026-12-21.md.

Files: tools/assets/fauna/make_treesquirrel.py (entities, items, lang), `_shape.py` (sizes, animations), `_paint.py` (skins), `_lib.py` (rig
toolkit), `_sheet.py` (offline sheets), `_scenario.py` (tools/clientrig/scenarios/fauna2-treesquirrel.yaml). Photos:
reference/photos/graphics/treesquirrel/photos/ (70 from Wikimedia Commons, sources.txt). Sheets: .../treesquirrel/f2-offline/.

## What vanilla does, and what was taken from it

| Vanilla (hare, raccoon) | Here |
|---|---|
| Few boxes, 5 to 8 texels a side; chest and rump at different angles (raccoon +15 / -20 degrees) | Rump, chest, neck and head at -66, -46, -30 and +6 degrees: the hunched back is the angles |
| Shoulder and thigh slabs lie over the trunk, tilted, proud of it | A 4 x 4 haunch, proud of the rump, its front edge orange with a light rim, its rear edge dark |
| Paws are long separate boxes at the hock's angle | Three-part legs; the long hind foot lies flat in front of the haunch |
| Raccoon's cheek fur: planes of no thickness with a single face | Tail fur and ear tufts: planes with ragged transparent edges |
| Hare's eye: one black texel over one dark one, wrapping the corner of the skull | The same, in a pale ring |
| Brightness mottle over flat colour fields, hard-edged marks | The mottle is read from the hare's and raccoon's pixels (brightness only) and laid over our own marks, plus one-texel strokes |

## Proportions (measured, then checked in overlay.png)

| | Photo | Model |
|---|---|---|
| Upright, height to the skull's top : nose to rump | 1.11 (CVP2) | 1.14 in `eat`, 0.95 at rest |
| Crouched, the same | 0.69 (Sitka Sedge 5) | the rest pose lies between the two photos on purpose |
| Ear with tuft : head height | 0.37 to 0.45 (Sitka Sedge 12) | 0.64: drawn bigger, an identity mark |
| Size in the game | body 16-20 cm, tail 10-16 cm | 18 cm nose to rump as it sits, 22 cm to the tail's top (size 0.28); young 12 and 11 cm (size 0.21) |

## Self-grades, offline only (nothing seen in the game yet)

| Line | Adult | Young | Evidence |
|---|---|---|---|
| Silhouette | 4.5 | 4.2 | Fits the upright photo's outline in overlay.png; the S tail stands clear of the back |
| Palette fit | 4.4 | 4.3 | stylecheck: every number inside vanilla's bands; the orange is the strongest colour of any small animal |
| Value and contrast | 4.4 | 4.2 | Luminance p2 to p98 about 25 to 195 (hare 69 to 174); belly, flank line and fringe separate clearly |
| Pixel style | 4.4 | 4.3 | One grid, 114 texels a block (cap 160); young 152 |
| Detail and identity | 4.5 | 4.2 | Orange belly and feet, black flank line, eye ring, tufts, pale-edged dark-tipped tail |
| Model craft | 4.3 | 4.2 | 34 boxes against the hare's 18 (10 of ours are fur planes); the elbow is a little busy under the chin |
| Animation | 4.3 | 4.2 | Filmstrips; nothing sinks more than 0.7 cm (the flinch; walk and run 0.4). Blending not seen |
| In context | not graded | not graded | needs the run |

Known weak points: from dead ahead the ears stand in front of the dark tail tip; in the run's stretched frame the haunch lies level; the
forepaws hold nothing in `eat`; `sleep` keeps its eyes open, as vanilla's do.

Checks: shapecheck, densitycheck, stepcheck, scenariocheck and assetcheck clean; validate.py's only findings are the lang keys not yet in
en.json (the coordinator runs merge_lang.py).

## Run 1 (20261220-235052-11909) and what changed

Graded by the coordinator: adult about 4.45, young about 4.3. Fixed since, to be seen in the kangaroo rat's scenario (fauna2-kangaroorat):

- Tail flicker: the "along" planes of all four segments lay in one plane, and the sides of three tail boxes too. Every plane now has its own
  level (0.3 to 0.5 units from its neighbours') and neighbouring boxes differ in width; the last segment is thicker and its planes shorter.
- Forelegs: shoulders set out of the chest, upper arm and forearm grey-brown, both paws side by side as one-unit dark orange blocks.
- The empty run shots are gone from this scenario; a pen shot of a loose animal is tried with the kangaroo rat first.

## The young, round 2 (graded in the game before it: adult 4.5, young 4.4)

The adult's shape and skins are byte for byte the same. The young:

- Face in two steps to a one-texel dark brown nose tip; before, a black bar on a wide flat muzzle made it a bear cub.
- The eye is a box of its own, two texels square, dark brown (stepcheck's rule for young) in the adult's pale ring.
- Tail of closed boxes, two units thick, dark on the outside and at its blunt tip, with one pale fringe across it. The loose planes along it are
  gone, and the segments bend less, so the fringes no longer cross.
- Haunch in one calm brown with a straight orange front edge. Ears brown with a one-texel tuft. Paws a little lower, in sight under the chin.

Self-grade, offline only: 4.45. From the side the fringe is edge-on, so the pale tail edge shows only from the front and behind.
Run f2-2 (fauna2-treesquirrel-young.yaml): the young, side and 34front.

## The young, round 3 (run f2-2 graded in the game: 4.45; face and eye right)

- Tail solid, no planes: from the side run 2 showed two boards with a pale plane between them. Now each section but the root is one core box with
  a layer one texel thick flush on its outside, one texel wider to each side: rufous centre, black line, pale rim with every third hair darker.
- Haunch in the back's brown running into the flank's olive, orange only as a one-texel front rim.
- The adult is unchanged.

Self-grade, offline only: 4.5. Run f2-3: the young, side and 34front.

## The young, round 4 (run f2-3 graded in the game: 4.45; haunch right)

- Run 3's outer layer stood off the core at the bend, with an open wedge. The young now has the adult's tail as built (cores, planes along and
  across, the same paint, leans and offsets) at about 0.7 of its length and 0.8 of its width, on whole texels.
- Compared with the adult's from the game's side camera, enlarged, at rest and in the tail flick of `idle`: no wedge.
- Nothing else changed; the adult is unchanged.

Self-grade, offline only: 4.5. Run f2-4: the young, side and 34front.

## The young, round 5 (run f2-4 graded in the game: 4.45; tail right)

- The near-black patches round the haunch were paint, not gaps: the adult's black flank line on the hips, which the young's smaller haunch leaves
  bare in pieces (shown offline by painting the dark texels of each part in a loud colour). On the young's hips the line is now plain flank
  brown and olive, shaded below; the orange stays at the belly's front.
- Only the young's skin changed, on the hips' two sides. Its shape, face, ears and tail and the adult are as they were.

Self-grade, offline only: 4.5. Run f2-5: the young, side and 34front.

## Integration (for the coordinator)

- **Spawn row (OwnFauna):** `douglassquirrel-`: 0 to 3300 m, temperature -4 to 16, rain 0.35 to 1, forest 0.35 to 1, shrubs to 1. Conifer forest
  from the coast to the timberline: Olympics, Cascades, Coast Range, Klamath, Sierra. Boxes to check against a range map: 45.5-49.0 N,
  -124.8 to -120.0; 42.0-45.5 N, -124.6 to -120.5; 38.5-42.0 N, -124.4 to -119.8; 35.5-38.5 N, -120.5 to -118.0 (Sierra). Not in north-eastern
  Washington or the Blue Mountains (the red squirrel lives there), nor southern California. Alone or a pair (group 1, var 1).
- **Entity file's own** worldgen and runtime conditions carry the same climate without height or boxes. Size class Small.
- **Ordinary worlds:** the ground squirrel's factor (0.14) or a little more; cool forest.
- **Zoo:** conifer forest, beside the marten or in the smallest pen; codes `douglassquirrel-{adult,baby}-{male,female}`.
- **Home realm:** `"douglassquirrel": { "realms": "PN", "note": "Douglas squirrel" }`.
- **Drops:** adult 0.5 (var 0.3) red meat and 0.1 small hide, young 0.15 meat, between our pika (0.16 kg) and ground squirrel (0.55 kg).
- **Prey:** Cooper's hawk, great horned owl and red-tailed hawk could list `realworldassets:douglassquirrel-*`; marten and fisher hunt it (it
  already flees them), as could the bobcat patch that names the ground squirrel.
- **Item:** itemtypes/creature/creature-douglassquirrel.json is its own file, so creature.json needs no change.
- **Sounds:** the hare's calls, higher. The real rattle and scold would need a CC recording.
- **Climbing, not built:** it stays on the ground. The game's `canClimbAnywhere` with `rotateModelOnClimb` (vanilla's animalbot.json) can move an
  animal up a wall, but nothing in vanilla's AI chooses a tree. It would need a C# task that finds a trunk within a few blocks, runs to it when
  chased, climbs to a branch, sits and comes down, plus a climbing animation (the run, turned head up) and a check that a squirrel on a leaf
  block does not despawn or fall when the tree is felled.
- **Flying squirrel:** a size table (flat wide tail: larger `fur` z, `fur` y near 0; big eyes; no tufts), a coat, and a skin-flap plane between the legs.
