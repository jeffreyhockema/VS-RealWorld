# graypine: gray (foothill) pine, *Pinus sabiniana*

Written from the project's California flora research (docs/research/wa-ca/california-flora.md) and general knowledge of the species; not checked against opened sources. (estimate) marks guesses.

## 1. Identity
- Common: gray pine, foothill pine. Scientific: *Pinus sabiniana* Douglas. Family Pinaceae. Id: `graypine`. Evergreen conifer, endemic to California.

## 2. Form
- 12-25 m (estimate; most 12-20 m), trunk often forked low or leaning, dividing into several upswept limbs. Crown thin, open and see-through, with long drooping needles in tufts at the branch ends; rarely a symmetrical cone.
- Young (20 y): 7-12 m, a lanky single or two-stemmed sapling. Mature (50 y): 13-19 m. Old: 18-26 m.

## 3. Bark
- Dark grey-brown to almost black, thick, deeply and irregularly furrowed into rough ridges (hex estimates: furrows #1E1A18, ridges #6E6256 to #887A6C).

## 4. Wood
- Light, soft, yellowish brown heartwood, pale sapwood; heavily resinous (the tree is tapped for pitch). Hex: heart #C29C6E, sap #D8C294 (estimates).

## 5. Foliage, cones
- Needles in bundles of three, 20-30 cm, drooping, grey-green to blue-grey (a pale, glaucous green, never dark). Cones 15-25 cm, very heavy (up to 0.5 kg), spiny, hanging; a pine nut is eaten.

## 6. Where and with what
- The foothill ring around the Central Valley (Sierra foothills, Coast Ranges, Tehachapi), about 30-1,000 m (estimate), hot dry summers: about 13-19 C mean annual and 300-1000 mm.
- With blue oak (*Quercus douglasii*): blue oak-foothill pine woodland, sparse, 5-15 trees per hectare (research doc). LANDFIRE EVT 7114 and 7265.

## 7. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-graypine-{ud,ns,we}, leaves-…-graypine, leavesbranchy-…-graypine, sapling-graypine-{free,snow}, planks-…, plus the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:graypine-young / -mature / -old: 10 / 16 / 22 m at size 1 (38 / 150 / 290 blocks), built with `_form_treegen.py`'s pine archetype and its `stems` option (two or three leaning 1 x 1 stems from one base, a few thin upswept limbs a whorl, wide spacing). The generators were produced by a one-off script with the parameters in each file's comment, not by the shared `_form_table.py`. Graphics push r1 batch 3: trunk dieAt 0.2, so every stem and limb ends in a short tuft (no leaf sleeve along the stems), and fewer, longer limbs that fork once at the tip. |
| Textures | tools/assets/species/graypine.py (wood: `_woodstyle.py`, leaves: `_leafstyle.py`): near-black grey-brown furrowed bark; long comb of 7 px drooping needles, `needlesblue` season map (blue-grey green) with `climateDarkerPlantTint`; sparse leaf cover 40-48 percent |
| Products | logs saw into vanilla pine boards |
| Roster | priority 10, with a trial pick of 13-19 C and 20-70 (about 300-1000 mm) |

Limit: the generator cannot make a truly forked trunk at height (every stem starts at the ground), so the gray pine is a leaning cluster of two or three stems; and a crown of tufts is as sparse as limbs of leaves and branchy leaves go.

## Sources
- docs/research/wa-ca/california-flora.md (P1 table), USDA FEIS *Pinus sabiniana* (https://research.fs.usda.gov/feis/species-reviews/pinsab).
