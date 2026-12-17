# Species profile template

One file per species: `docs/research/species/<code>.md` (code = lower-case English name, hyphens: `american-robin`).
Reference photos: `docs/refs/<code>/` (curated) with `docs/refs/<code>/refs.json`. These are modelling references
only: they never ship in the mod zip.

Profiles feed the model generator (proportions, plumage map), the texture generator (measured colours), the AI
tuning table (flight, foraging, flocking, flush distances) and the spawn rules (habitat, season, time of day).
Give numbers wherever a number exists, with the source. Mark estimates as estimates.

```markdown
# <Common name> (*<Scientific name>*)

Code: `<code>` · Family: <family> · Archetype: <one of: small-passerine, medium-passerine, corvid, woodpecker,
hummingbird, dove, gamebird, raptor-soaring, raptor-falcon, owl, waterfowl, wader, aerial-insectivore, seabird>
AmbientsBird sound key: `<ambientsbird:sounds/xxx>` or none

## Oregon status
- Abundance and seasons in Oregon (resident / summer / winter / migrant), by region (Coast, Willamette Valley,
  Cascades, Klamath/Siskiyou, Eastern Oregon). eBird frequency figures if found.
- Subspecies / forms seen in Oregon and how they differ visually (e.g. "Oregon" junco, red-shafted flicker).

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | cm | |
| wingspan | cm | |
| mass | g | |
| tail length / bill length / tarsus (if found) | | |
Derived for the model (16 voxels = 1 m in Vintage Story): length in voxels, wingspan in voxels.

## Proportions (from the side-profile reference)
Fractions of total length, measured or estimated from the curated side-view photo (name the file):
head, bill, neck, body, tail; body depth / length; leg height visible when perched; wing tip reach vs tail when folded.

## Plumage map
Per body region and per form (adult male / adult female / juvenile if notably different; note seasonal plumage):
crown, face/cheek, eye ring/eye stripe, throat, breast, belly, flanks, undertail coverts, nape, back/mantle, rump,
wing coverts, wing bars, primaries, secondaries, underwing, tail upper, tail under/outer feathers, bill, eye (iris),
legs/feet. For each: colour name + hex measured with `tools/refs/palette.py` (give file and box), pattern (streaks,
bars, spots, scaling), and notes. Mark which features are field marks a player must be able to read at 10-20 m.

## Behaviour (for the AI)
- Activity: diurnal / crepuscular / nocturnal; dawn chorus; winter behaviour.
- Habitat and perch: where it perches (canopy, mid-story, shrub, ground, fence posts, snags, tree trunks, reeds,
  water surface), typical perch height (m).
- Foraging: style (hop and probe, run-stop, scratch, glean, hawk insects, flycatch, bark-climb, peck/drill, dabble,
  stalk/wade, soar-and-stoop, still-hunt from perch), food, where.
- Locomotion on ground: hops / walks / runs.
- Flight: style (undulating/bounding, direct, flap-glide, soaring on thermals, hovering, kiting), wingbeat rate (Hz),
  cruising speed (m/s), typical flight height, take-off and landing habits.
- Social: solitary / pairs / family groups / flocks; flock size by season; mixed flocks with which species.
- Response to people: approach / flush distance (m), where it flees (cover, up into tree, far away), alarm call.
- Vocal behaviour: song vs call, when it sings, from where (exposed perch, hidden, in flight).
- Interactions: predators, mobbing, territoriality, notable behaviours that would read well in game.

## Vintage Story mapping (proposal)
- Climate: temperature range (deg C, VS climate), rainfall (0..1), forest density (0..1), near water, altitude.
- Season presence in game months; time-of-day activity curve.
- Suggested group size at spawn, spawn rarity relative to a robin = 1.0.
- Suggested in-game behaviour set (which of the mod's AI tasks it uses), animations needed.

## Sounds
- AmbientsBird key(s) if the species is in AmbientsBird (`ambientsbird:sounds/<latinname>[N].ogg`).
- Openly licensed recordings found (CC0, public domain, CC BY, CC BY-SA ONLY; never NC/ND): URL, recordist,
  licence, what it is (song/call/alarm/wingbeat). Wikimedia Commons audio and US government (USFWS/NPS, public domain)
  sources are preferred. Do not download audio.

## Reference photos
Table of the curated files in docs/refs/<code>/: file, view (side-perched / front / back / flight-under /
flight-top / head-detail / female / juvenile / behaviour), form, source page, author, licence.

## Sources
Numbered list of URLs used.
```

## Curating reference photos

1. `python -P tools/refs/fetch_refs.py --code <code> --sci "<Scientific name>" --inat 30 --commons 20 --extra "<Scientific name> flight"`
   (add `--extra "<Scientific name> female"` etc. as useful). Photos land in `docs/refs/<code>/candidates/`.
2. `python -P tools/refs/sheet.py docs/refs/<code>/candidates` and look at the sheet (Read the PNG).
3. Keep 6-12 of the best: sharp, typical plumage (no leucistic/aberrant birds, no birds in hand unless no other
   view exists), covering the views needed: side profile perched (most important, adult male and female), front,
   back/top, in flight from below and from above with wings spread, head detail, juvenile if distinct.
   Move each keeper to `docs/refs/<code>/<view>-<form>-NN.jpg` (e.g. `side-male-01.jpg`, `flight-under-01.jpg`).
4. Write `docs/refs/<code>/refs.json`: an array of { file, view, form, source, page, author, license, title } copied
   from candidates.json (attribution must be preserved exactly).
5. Delete the `candidates/` folder when done (the keepers and refs.json are the record).
