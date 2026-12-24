# Lizards, fauna round 2: desert iguana, southern alligator lizard, common chuckwalla

Adult and hatchling of each; only the chuckwalla's sexes differ (male: black head and forelimbs, rusty back, straw tail; female banded).
Codes `realworldassets:{desertiguana,alligatorlizard,chuckwalla}-{adult,baby}-{male,female}`.
Generators: `tools/assets/fauna/make_lizards.py` (with `_lib`, `_shapes`, `_paint`), `make_lizards_sheet.py`, `make_lizards_scenario.py`. The squamates'
scripts are imported, not changed; no existing species' output changed. Offline sheets: `reference/photos/graphics/lizards/f2-1/offline/`
(untracked). Photos and licences: `.../lizards/photos/sources.txt` (14, CC0, CC BY or CC BY-SA).

## How vanilla builds its hare, and what was taken from it

Twelve boxes; the outline comes from the tilts (neck -29 degrees, abdomen -29, head +47), not from steps. Thigh and shoulder are slabs over the
trunk. The coat is 3 or 4 muted tones in short strokes, light above, near-black only at eye and nose. Taken: a trunk of three belly boxes at different
yaws (a gentle S), each under two back slabs rolled outward into a low roof (the chuckwalla has a third facet a side, its loose folds); thighs as
tilted slabs of their own tone; every joint pitched so the tail settles to the ground; toes cut from a plate with transparent texels.
2 PNG pixels a shape unit; 145 to 160 texels a block for adults, 305 to 320 for hatchlings.

## Proportions against the photos (SVL = snout to vent)

| | photo | model |
|---|---|---|
| iguana head, depth, tail / SVL | 0.20, 0.26, 2.0 | 0.26, 0.24, about 1.7 |
| alligator lizard head, gap between limbs / SVL | 0.31, 0.64 | 0.28, 0.62 |
| alligator lizard trunk width / SVL | 0.14 | about 0.19 or more |
| chuckwalla head / SVL | 0.24 | 0.25 |

`overlay.png` lays the models over the photos. Known differences: the iguana's head is bigger and its tail shorter than life; the alligator lizard is
a little too wide and its legs a little low; the chuckwalla's back is slightly low and its tail straighter than in the photo.

## Animations

idle, walk, run, bask, hurt, die; push-up for the iguana and the chuckwalla. Feet are planted by two-bone leg solving in every state but die.
The iguana runs on its hind legs. All were judged on offline strips (`anims-*.png`) only.

## Checks

- shapecheck clean, densitycheck 0 findings, stepcheck 0 findings and 0 warnings, assetcheck 0 orphans, scenariocheck 0 unknown codes, estimated
  12.4 minutes (4 of them startup), a little over the brief's 12. make_lizards.py runs clean.
- validate: one problem, not ours: `hoe-slab` in the base mod's en.json.
- stylecheck: every chuckwalla inside vanilla's bands. The iguana (356), the alligator lizard and both their hatchlings are over vanilla's band on one
  number, the local contrast (`loc`, 32 to 288): bars and spots 1 texel wide on a body 6 texels wide. Not worked around. vd 13.4 to 19.5 (the
  fence lizard 19 to 21).

## Run f2-1 (20261220-234605-11248): chuckwalla about 4.45, alligator lizard 4.4, desert iguana 4.25

Framing passed. The numbers above are of that round. Changed for f2-2 (sheets in `f2-2/offline/`):

- **Feet, all three.** The foot was one flat plate with an up and a down face in one plane. The game draws entity faces from both sides and mirrors the
  down face's skin, so the mirrored claws and heel lay over the toe gaps (the "buckle") and the two faces flickered. There were no side faces.
  Now: a sole and separate toes, each a strip one texel wide with an up face only, 0.36 units over the ground and dipping to it. Four toes in
  front, five behind (four on hatchlings), fanned, of different lengths, the fourth hind toe longest, dark claws. **Lesson for flat parts: never give
  a zero-thickness box both faces when its skin has holes or is not symmetric.**
- **Iguana.** Head 2.0 x 1.5 x 2.0 with a snout 1.5 x 1.0 x 1.5 (was 2.5 x 2.0 x 2.5 and 1.5 x 1.5 x 2.0), on a narrower neck, the skull level to slightly
  down. Eye in the top row inside a dark line from snout to shoulder, pale throat. The net: one-texel pale spots every third texel in staggered rows
  on a lighter brown that thins out down the flank, at the neck and over the hips. The first tail band no longer sits on the joint.
- **Alligator lizard.** The mid-trunk is as wide as chest and rump (3.0 units with the slabs), which is also nearer the photo's 0.14.
- **Chuckwalla.** The last two tail parts 1.0 and 0.5 thick (were 1.5 and 1.0). Nothing else but the feet.
- **Scenario.** The group shot did show all three lizards; the grade crop had cut to the hare, so look at the full frame. The loose shot was empty
  because the rig sent the weather again for 7 seconds between spawn and shot and the iguanas had fled. Now one iguana with its AI in a 2 by 2 pen
  under the camera. Side views of the chuckwalla and the hare and the female chuckwalla are dropped, the iguana hatchling is new.
- Checks: shapecheck, densitycheck, stepcheck, assetcheck clean. stylecheck: only the local contrast is over the band (32 to 288): iguana 303 (was 356),
  its hatchling 361, alligator lizard 365, its hatchling 350, chuckwalla hatchling 313; the adult chuckwallas are inside.

## Not proven yet

Nothing here has been seen in the game. Watch for: the pale iguana on sand (little contrast, as in life), whether the 1-texel spots shimmer
at a distance, the dark belly edge of the alligator lizard, and whether the run on the hind legs shows when it flees.

## Integration (coordinator)

aa7738f6 already added the spawn rows, size classes, densities, zoo homes and realms, and they agree with the entities' own temperature
limits. Nothing further is needed for the run. Notes:

- Temperature limits in the entities (kept by `KeepRuntimeTemp`): iguana 18 to 48, chuckwalla 16 to 44, alligator lizard 9 to 34 C.
- Drops: none, as the fence lizard. Health 1, 1, 2. They flee from 5, 3 and 5 blocks and never attack.
- Lang: `lang/parts/lizards.json` (60 keys) for merge_lang.py; en.json already has the names.
- Possible later: roadrunner, hawk, kestrel and fox prey lists could name them beside the fence lizard. Not checked or changed here.

## Run f2-2 (20261221-000513-13792): alligator lizard 4.5, chuckwalla 4.5, hatchlings 4.4, desert iguana 4.4

Coordinator's grades. The iguana read as a dull grey-brown lizard. Last touch, paint and one slab, **seen offline only** (sheets in
`snakes/f2-1/offline/lizards/`), shot 11 of the snakes' run:

- Sandy cream ground, head and limbs lighter and warmer with a few rufous flecks; the back is a rufous-brown net round pale spots two texels long that
  breaks up toward the flank, neck and hips; pale tail with thin brown rings; pale feet, claws tan.
- Eye two texels, dark, under a pale lid row, and carried round to the front of the skull beside the snout, so it shows from three-quarter front.
- A small slab tilted on the crown rounds the skull; the snout is 0.25 units shorter.
- shapecheck and densitycheck clean; stepcheck has the hatchling's eye as too black (2 texels). stylecheck: local contrast 315 (hatchling 420, up from 361), over the band.

After f2-1 of the snakes (4.45): the net finer and a little darker, the eye one texel on each face of the front corner; see snakes-f2.md.

Last round (snakes f2-3): a regular lattice on the back, a 2 by 1 eye on the side only, a pinker head with a rounder snout; see snakes-f2.md.
