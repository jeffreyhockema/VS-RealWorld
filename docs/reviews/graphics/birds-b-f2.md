# Birds-b, fauna round 2 (2026-12-21): white-faced ibis, white-tailed ptarmigan, tufted puffin, burrowing owl

Generator: tools/birds (docs/birds/README.md). Data: `tools/birds/data/birds|tuning/<code>.json`; profiles:
`docs/birds/research/species/<code>.md`; photos: `reference/photos/birds/<code>/` (iNaturalist, CC0, CC BY, CC BY-SA).
Offline sheets: `reference/photos/graphics/birds-b/offline/` (untracked): `f2-round1-a|b|c.png` (each form in seven views, the vanilla
hen last), `compare-<code>.png` (beside photos at one bill-tail length), `lineup.png` (every bird at one scale).
Scenario: `tools/clientrig/scenarios/fauna2-birds-b.yaml`.

| Bird | Rig | Forms | Identity marks, drawn bigger than life |
|---|---|---|---|
| White-faced ibis | heron | breeding, winter | four-piece decurved bill, white line round a pink face with a red eye, maroon body, green wing |
| White-tailed ptarmigan | quail | summer, winter | white tail and wings in both, barred brown back, red comb; all white with black eye and bill |
| Tufted puffin | cormorant | breeding, winter (own shape) | three-step orange bill with an olive base, white mask, hanging yellow plumes, orange feet |
| Burrowing owl | owl | adult | long pale legs, spotted round head, white brows over yellow eyes, pale chin on a dark collar |

## Method notes
- `texel` 3 to 4 on the head pays off on small birds: at 2 the owl's face was a smear.
- Drawn patterns instead of scattered texels: `dots`, `feathers` and `wavy` in `texgen/paint.js`.
- A thin tail seen from the side reads as a rod: thicker tail, nearly flat `tailBaseTilt`, wing tips reaching over it.
- Shared generator changes are opt-in: the three patterns, `flightNeckS` (heron), `footTrail` (passerine base), `hx`/`hy` on the owl's
  face. Proof: the 103 earlier species built with the generator of HEAD and with this one give 279 identical files.
- Found on the way: five committed shapes (American kestrel and four gulls) are older than the generator. A rebuild adds
  their `hover` animation (asked for in 86d7e4e3); without it the game plays `flap` while the bird hovers. Left as they are.

## Integration (for the coordinator)
Birds spawn from their own tuning (`config/birds/<id>.json`): no Wildlife.cs row.

1. **Generated, to commit with everyone's birds**: `itemtypes/creature/creature.json`, `lang/parts/birds.json`,
   `patches/bird-wingspan.json`, `assets/wingspan/config/species/realworldassets.json`; then `tools/assets/merge_lang.py`
   (validate.py reports the new names as missing from en.json until then).
2. **biorealms.json**, `birds`: `"whitefacedibis": "AMERICAS"`, `"whitetailedptarmigan": "PN"`, `"tuftedpuffin": "PN EP PP"`,
   `"burrowingowl": "AMERICAS"`. Until the table has them, gen-species reads the same text from `realms` in the tuning (the table wins).
3. **Ptarmigan, the Oregon gap (C#, small)**: its `habitat.lat` is `[46.3, 49.1, 36.3, 38.6]`, two bands. `Habitat.Score` reads the first
   pair only, so today it lives in Washington only, never in Oregon. For the Sierra birds take the best of the pairs:
   `double b = 0; for (int i = 0; i + 1 < hb.Lat.Length; i += 2) b = Math.Max(b, Range(h.Lat, new[] { hb.Lat[i], hb.Lat[i + 1] }, 0.3)); w *= b;`
   Every other species has one pair, so nothing else changes. (Not compiled or tested here.)
4. **Burrowing owl by day (C#, optional)**: `cycle: diurnal` keeps it awake and on the ground by day, but it then flies to a roost at
   night. A cycle `cathemeral` (never resting, weight 1 in `Habitat.Score`) would fit better, with a body-bob when a player comes
   within 1.5 times the flush distance (the dipper's `Bob` is there). Roosting on the ground for a species whose perch
   kinds hold no tree would do for the night.
5. **Owl prey**: when the desert kangaroo rat is in, add its code to `prey.codes` in `tools/birds/data/tuning/burrowing-owl.json`.
6. **Zoo** (`config/zoo.json`, `birds` of a habitat): ibis breeding and winter in `wetland`; ptarmigan summer and winter in the alpine
   habitat; puffin breeding and winter in `coast`; burrowing owl, two, in `playa` or `steppe`, on the ground.
7. **Drops**: from body mass as for every bird (feathers; meat from 300 g). The ptarmigan is `game: true` with `poultry` [0.8, 0.25].
8. **Voices**: the arrays are empty here; the sound pass fills them through `voices.json`.

## Rounds
### Round 1 (offline)
Own view from the offline sheets only; nothing seen in game yet. The grades are in the hand-back to the coordinator.

### Round 1 in game (f2-1), the coordinator's verdicts
Owl about 4.5, puffin 4.1, ptarmigan 4.0, ibis 4.2, provisional: the hen stood in front of every standing bird. `/entity cmd ... remove`
does not exist (the game answers with its list of subcommands), so she was never taken away. Checked in the same run: two
loose owls were awake at 11:00, one on the sand and one on a rock.

### Round 2 (offline)
- **Scenario**: one hen, spawned after every single shot, in the line-up and then alone; the script that writes the scenario checks that
  neighbours in the line-up are farther apart than their widths. More room above the flapping ibis; a front view of the puffin's bill.
- **Puffin**: the bill is a wedge of tilted slabs (upper mandible 17, 30 and 45 degrees down, lower mandible 9 degrees up), half as wide as the
  head, olive only at the base and along the back of its ridge; three value steps in the white face; each plume is three thin planes that
  sweep back and droop, and stream back in flight.
- **Ptarmigan**: smaller head with a sloping forehead, a neck that narrows upwards, a full breast. Summer: dark feather-edged back, buff barred
  breast and flanks, white belly, wings and tail, no scattered texels. Winter: warm white from a bright back to a soft grey
  belly, the hue flecks turned off (they made it shimmer blue), black eye and bill, a trace of the comb.
- **Ibis**: a three-part S neck narrowing from 98 to 62 % of the head's width, a smaller rounder head, the bill's base a third of the head's
  height, brighter green, bronze and purple steps on the wing.
- **Owl**: only the underside of the head: pale chin, dark collar, spotted brown behind.
- The 108 other species still build byte-identical with the new keys (`neckW`, `neckT`, `billLowerCurve`, `flecks`, `cells`).

### Round 2 in game (f2-2), the coordinator's verdicts
Owl 4.5 and puffin breeding 4.5: done. Ibis 4.4, ptarmigan 4.35 to 4.4, puffin winter 4.35. The hen stood in front of the ibis again: her place was
worked out with z = +cos(look), and the game's is -cos(look). A drifter from a rift walked in behind the puffin by day.

### Round 3 (offline)
- **Ptarmigan**: the forehead slab is gone, a plain low cap sits on the crown; the white front edge of the folded hand (the sliver at the
  shoulder) is brown; the white wing panel is one row of white with ragged tips over it; winter crown, nape and back have
  the wing's faint warm-grey feather edges and no longer clip to flat white.
- **Ibis**: hind toe about 40 % of the front toes, front toes fanned to 36 degrees.
- **Puffin winter**: one dark texel in a pale ring for an eye, brown-grey face under a near-black crown, a lower head.
- **Scenario**: eight single shots, the line-up and the hen; no rifts in the world; everything within 60 blocks killed before each plate.

### Round 3 in game (f2-3), the coordinator's verdicts
Ibis 4.5, owl 4.5, puffin breeding 4.5. Ptarmigan 4.45 in both coats (big loose rectangles on the breast; body and wing one white), puffin winter 4.45
(smudgy breast side, one-tone front).

### Round 4 (offline)
- **All four**: `cleanEdges` and `platesOut` on. In the standing pose the left side is the same to the pixel; the right wing now shows its covert and tertial
  plates like the left one.
- **Ptarmigan summer**: breast and flanks in fine broken cross-bars, two texels long, two rows apart, each row moved on; a paler barred zone, then white, both with
  uneven edges. **Winter**: grey belly, flank and wing edge under the cream wing (a clear blue was tried and looked painted).
- **Puffin winter**: breast, sides and belly in three tones; the cheek's edge a little ragged. The smear on the breast side in f2-3 was not in the texture: it is the
  game's shadow map at a grazing sun (it crosses texels and runs over the leg too, and the ptarmigan's belly had it). The scenario now runs at 10:00.

### Round 4 in game (f2-4), the coordinator's verdicts
Ptarmigan 4.5 in both coats. Puffin winter 4.45: the ragged cheek edge made a horn above the eye. Hairlines past the outer primary still there in every glide.

### Round 5 (offline)
- **All four**: `cutPlates` on; the validator finds no transparent texel in any form. Standing pose from six sides, old against new: at most 2.3 % of the bird's pixels
  differ, 1.6 % without the winter puffin, whose cheek was repainted. 57 to 65 boxes a bird instead of 41 to 48; animated bones unchanged.
- **Puffin winter**: the cheek's top edge is level from the bill to behind the eye; ragged only at the rear and below.
- **Scenario**: tighter flight shots, and a standing shot of the ibis, owl and breeding puffin, whose near wing changed with `platesOut`.
