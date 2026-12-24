# Fauna round 2: northern flying squirrel (flyingsquirrel)

Glaucomys sabrinus, adult male and female and young, code `flyingsquirrel`. Brief: FAUNA-2026-12-21.md.

Files: tools/assets/fauna/make_flyingsquirrel.py (entities, items, lang; the writers are make_treesquirrel.py's), `_shape.py` (sizes, kite,
animations), `_paint.py` (skins); offline sheets from make_kangaroorat_sheet.py; scenario fauna2-flyingsquirrel from
make_treesquirrel_scenario.py. Photos: reference/photos/graphics/flyingsquirrel/photos/ (54, Wikimedia Commons, sources.txt). Sheets:
.../flyingsquirrel/f2-offline/.

## Build

- Low arched body, big head, a 1-black-over-1-dark eye wrapping the skull corner, larger than the Douglas squirrel's; grey-brown back
  (reddish in the light, less than the warmest photos), cream belly.
- The skin is one sheet a side, two slabs 0.3 thick that meet at mid-flank. On the ground they hang aslant with their upper part inside the
  body, so the fold and its dark edge show over the cream. In `glide` and `flatten` they slide out and turn level; the code puts wrist and
  ankle on the corners and stretches the limbs along the front and back. Fur above, whitish below, one dark line along the outer edge.
- Tail flat and wide: thin boxes with one-face fringes, each on its own level (the lizards' and the Douglas squirrel's lesson). From the side
  it is a thin line, from above a feather.

| Measure | Real | Model |
|---|---|---|
| Nose to rump, as it stands | body 15-19 cm | 17.0 cm (size 0.22); young 0.17 |
| Height | | 8.8 cm, crouched low |
| Texels per block | cap 160 adults, 320 young | 145, 188 |

Animations: idle, eat, sniff, dig, walk, run, glide, flatten (lies with the skin spread, an idle), sleep, hurt, death.

## The glide

No C# was needed for the honest minimum, and it is in the entity now. The game sets the "Fall" activity on any creature dropping faster than
0.05 a tick (3 blocks a second) and starts a client animation with `triggeredBy: { onControls: ["Fall"] }`; vanilla uses that for the player.
The `physics` attributes go to the game's own gravity, drag and air modules: gravity 0.4, falling drag 2.4, air push 0.078, computed to sink at
about 6.5 blocks a second and to keep some forward way while a flee or wander task drives it over an edge. `fallDamageMultiplier` 0 stops
damage on landing. It does not choose a tree, climb it or leap on purpose; that would need an AI task in C#.

Seen in the logs of runs f2-1 and f2-2 (falling drag 3.2, air push 0.07): it glides, sinks 5.1 blocks a second, goes forward 1.4 blocks for
each one down while it flees, and lands unhurt. Fault found there: in a long fall `glide` dropped out for a second at a time. The client works
the fall out from the positions it receives, apparently at half the true speed when two arrive in one step, and 5.1 halved is under the
trigger. Round 3 sinks a little faster for that reason, goes farther forward (1.6 to 1 by calculation) and flees up to 30 blocks, because the
forward way ends when the flight does.

Run f2-3: `glide` holds at full weight, 13 blocks down and 30 forward, the open kite seen from below. Beyond about 24 blocks the log shows it
stuck at a low weight; that is only the client no longer animating a far animal.

## Night life

As the kangaroo rat: asleep from 7:00 to 17:30 by its task, runtime spawns with `maxLightLevel` 7 by `TimeOfDaySunLight`; world generation
places it at any hour.

## Round 2 (run 1 graded in the game: adult 4.35, young 4.2)

- The skin rebuilt as above; it was five dark-rimmed boards.
- Head 3 x 3 x 3.5 (was 3.5 a side) with a tilted crown slab, two narrowing snout steps to a nose two texels wide, no mouth line; ears larger,
  a blade and a rim, pink inside, out to the side.
- The young's eye two by two like the adult's, softer than black (stepcheck's rule for young).
- Dark edges gone from arms and haunch.

## Round 3 (run 2 graded in the game: adult 4.4, young 4.4)

- Crouched low: belly just over the ground, elbows and knees out, short feet showing. It rises to hop, sit up and dig.
- The haunch is two steps thick, in the flank's colours, and swells out of the rump. The skin hangs as one low fold from elbow to knee with its
  dark edge near the ground.
- Ears broad, thin and round, clear of the head to the side, pale rim, flesh inside. Eye a small square box in a thin dusky ring, no bar.
- Tail evenly wide with one blunt end, no splinters, no black tip.

## Round 4 (run 3 graded in the game: adult 4.45, young 4.45)

- Ears a quarter smaller and two texels higher, on the skull's upper back corners above and behind the eye, turned more forward; back
  grey-brown, thin pale rim, a little flesh inside.
- The haunch lies square with the flank on the same texel grid, in the flank's colours: a tall slab and a long one across it a third of a texel
  lower, one mass with cut corners. It stands out half as far as before.
- The crown's brown runs down between the eyes in a wedge and along the muzzle; grey only on the cheeks, cream on the lips.
- The young's front fold sits lower, so its end no longer comes through the rear one.

## Self-grades of round 4, offline only

| Line | Adult | Young | Evidence |
|---|---|---|---|
| Silhouette | 4.5 | 4.45 | Low arched crouch, ears on the skull's corners, broad tail |
| Palette fit | 4.5 | 4.4 | stylecheck inside vanilla's bands |
| Value and contrast | 4.5 | 4.4 | Eye in its ring, brown crown, pale lips, dark fold edge |
| Pixel style | 4.5 | 4.4 | One grid; the haunch's texels now run with the flank's |
| Detail and identity | 4.5 | 4.5 | Eye, fold, kite, flat tail |
| Model craft | 4.5 | 4.4 | From the front the haunch still shows two thin steps |
| Animation | 4.4 | 4.4 | Glide seen in the game; the rest filmstrips |
| In context | not graded | not graded | needs the run |

Known weak points: `sleep` keeps its eyes open, as vanilla's do; no voice but the hare's cry when hurt.

## Run f2-4

Stills 01 male and 03 young, side and 34front. 06 the glide from 2.5 blocks below, two shots.

## Round 5 (run 4 graded in the game: adult 4.45, young 4.45; face, eye, ears and tail right)

- Only the haunch and the fold changed. Run 4's haunch lay square with the flank and the rear half of the skin hung out below it along its whole
  length: a board with a black underline.
- The haunch is one slab tilted 20 degrees, half sunk in the flank: a quarter unit proud at the top, up to 0.6 at the knee (0.3 for the
  young). A step half a texel lower goes on behind it and rounds the rear lower corner. It ends above the foot.
- The fold hangs almost upright (78 degrees, was 55) and turns into the flank toward the tail, so its dark edge, one texel, shows only between
  elbow and knee. Nothing hangs free at the rear; the cream of the belly shows there, as in the photos.
- The open kite of `glide` and `flatten` keeps its size; its rear half and the hind feet moved by at most half a unit (measured).

Compared offline with runs 3 and 4 at the game's camera angles before the run. Self-grade, offline only: adult 4.5, young 4.45.
Run f2-5: adult and young, side and 34front.

**Run f2-5, graded in the game: adult 4.5, young 4.5. Done.**

## Integration (for the coordinator)

- **Spawn row (OwnFauna):** `flyingsquirrel-`: 0 to 2500 m, temperature -4 to 14, rain 0.4 to 1, forest 0.45 to 1. Old conifer forest. Boxes to
  check against a range map: 42-49 N, -124.7 to -120.5 (Coast Range, Cascades); 40-42 N, -124.4 to -121; 35.8-40 N, -122 to -118.2 (Sierra);
  47.5-49 N, -120.5 to -117 (north-east Washington); 44-46.3 N, -119.5 to -116.8 (Blue Mountains). Not in the southern Coast Ranges or the
  dry basins. One or two together.
- **Size class** Small. **Ordinary worlds:** cool, wet, forested; rarer than the Douglas squirrel.
- **Zoo:** conifer forest; codes `flyingsquirrel-{adult,baby}-{male,female}`. It sleeps by day there.
- **Home realm:** the Pacific Northwest realm, as the Douglas squirrel; note "northern flying squirrel".
- **Drops:** adult 0.35 (var 0.25) red meat, no hide; young nothing.
- **Prey:** owls (its chief hunter), marten, fisher, ringtail and bobcat could list it.
- **Item:** its own file, creature-flyingsquirrel.json.
