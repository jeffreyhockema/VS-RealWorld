# Fauna round 2: desert kangaroo rat (kangaroorat)

Dipodomys deserti, adult male and female and young, code `kangaroorat`. Brief: FAUNA-2026-12-21.md.

Files: tools/assets/fauna/make_kangaroorat.py (entities, items, lang; the writers are make_treesquirrel.py's), `_shape.py` (sizes, animations),
`_paint.py` (skins), `_sheet.py` (offline sheets, also for the flying squirrel); scenario fauna2-kangaroorat from make_treesquirrel_scenario.py.
Photos: reference/photos/graphics/kangaroorat/photos/ (63 from Wikimedia Commons, sources.txt; mostly other Dipodomys, few of deserti are
free). Sheets: .../kangaroorat/f2-offline/.

## Build

- Rump end, hips, chest, neck, head, snout and muzzle at -58, -32, -14, +2, +10, +19 and +27 degrees, each narrower than the one behind: the egg.
- Hind foot long and flat on the ground, white shank, a haunch slab proud of the hips with the white stripe across it. Two paws side by side;
  nothing crosses the chest.
- Tail of four segments in an S, dusky over white, dark crest, white plume. The crest and plume are planes with one face; each lies on its own
  level, and neighbouring tail boxes differ 0.1 in width, so nothing shares a plane (the Douglas squirrel's flicker, run 11909).
- Contrast on sand: white below, black eye, hip stripe, dark tail crest, dark whisker line (colours: round 3).

| Measure | Real | Model |
|---|---|---|
| Nose to rump, as it stands | body 13-16 cm | 16.2 cm (size 0.2, at the texel cap); young 0.16 |
| Tail | 18-21 cm | about 19 cm |
| Texels per block | cap 160 adults, 320 young | 160, 200 |

Animations: idle, wash, eat, sniff, dig (scrapes, then kicks both feet), drum, walk (two-footed hop), run, sleep, hurt, death.

## Round 2 (run 1 graded in the game: adult 4.3, young 4.2)

- Head an eighth smaller (3.5 x 3.5 x 4), then two narrowing, dropping steps (3 and 2 wide) to a pink nose two texels wide. Eye two by two,
  high on the side and round the corner, under a white spot; lower face white; one thin whisker line on the snout's side only.
- Paws pale and small, folded back under the chest, clear of the chin.
- Coat paler and less saturated: flank (216,178,134) fading to buff (232,206,170) before the white belly. The haunch has one straight white
  stripe that ends at the tail's root.
- Haunch slab tilted with the knee forward and its front edge slightly out; bare shank, heel far back; foot 5.5 long, 1 wide, 0.3 thick.
- Ears a low blade with a shorter rim on top, so the corners read round.
- The pen shots are gone. The hop is held on the spot: a frozen wolf starts the flight, the AI is taken off, the controls are cleared.

## Round 3 (run 2 graded in the game: adult 4.4, young 4.35)

- Ears clear of the head: a blade and a shorter top on each side, facing out and forward, pale rim, flesh inside, about level with the crown.
- The eye is a small box of its own, one unit square, standing 0.12 out of the head in a pale ring; the young's is as large but dark brown
  (stepcheck's rule for young).
- Coat golden sand (204,163,110) with a light grizzle instead of the dark saddle; orange flank and cheek (220,170,112); belly, lower haunch
  and lower face white with hardly any grain.
- The walk's hop is higher (2.2 units, was 1.3).
- Why run 2 showed no hop: the flight lasts two seconds and the AI was taken off after it had ended. In the side shots the animal was idle;
  in the front ones it was walking (the log says `walk`) and the shots fell on the low frames. Now one burst of commands does it, 0.8 s after
  the spawn for the first animal and 1.4 s for the second.

**Run f2-3, graded in the game: adult 4.5, young 4.5. Done.** The hop was seen, held on the spot. The self-grades below were made before it.

## Night life

It sleeps from 7:00 to 17:30 (the sleep task's day hours) and is about from dusk to dawn. The runtime spawner uses the rule of our skunk and
opossum: `maxLightLevel` 7 by `TimeOfDaySunLight`. World generation places it at any hour. It flees at 5 blocks. The despawn rule is the
family's (below light 8, player over 8 blocks away, 5 minutes), as for vanilla's fox and hare.

## Self-grades of round 3, offline only

| Line | Adult | Young | Evidence |
|---|---|---|---|
| Silhouette | 4.5 | 4.3 | Egg, long feet and plumed tail read at once; the stance lies between the crouched and the upright photo |
| Palette fit | 4.4 | 4.3 | stylecheck inside vanilla's bands |
| Value and contrast | 4.4 | 4.3 | Eye, stripe and white underside separate; the golden back on sand is unproven |
| Pixel style | 4.4 | 4.3 | One grid at the 160 cap |
| Detail and identity | 4.5 | 4.3 | Stripe, eye spot, ear patch, whisker line, crest and plume |
| Model craft | 4.4 | 4.3 | Wedge head, tilted haunch, thin foot |
| Animation | 4.2 | 4.2 | Filmstrips only |
| In context | not graded | not graded | needs the run |

Known weak points: `sleep` keeps its eyes open, as vanilla's do; no voice (hare's cry when hurt only).

## Integration (for the coordinator)

- **Spawn row (OwnFauna):** `kangaroorat-`: -80 to 1700 m, temperature 10 to 32, rain 0 to 0.28, forest 0 to 0.15. Sand and dunes of the Mojave,
  Sonoran and Great Basin deserts. Boxes to check against a range map: 32.6-37.5 N, -118.3 to -114.1; 36.5-40.5 N, -119.0 to -114.0 (Nevada, low
  basins). Not in the San Joaquin valley (other species), Oregon or Washington. Alone (group 1, var 0.5). Sand under it if the table can say so.
- **Size class** Small. **Ordinary worlds:** hot, dry, open; the ground squirrel's factor.
- **Zoo:** desert, with the iguana and chuckwalla; codes `kangaroorat-{adult,baby}-{male,female}`. It sleeps by day there.
- **Home realm:** the desert realm; note "desert kangaroo rat".
- **Drops:** adult 0.25 (var 0.25) red meat, no hide; young nothing.
- **Prey:** owls, badger, ringtail, foxes and the rattlesnakes could list it.
- **Item:** its own file, creature-kangaroorat.json.
