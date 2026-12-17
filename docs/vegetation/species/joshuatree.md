# joshuatree: Joshua tree, *Yucca brevifolia*

Not checked against opened sources in this pass: general knowledge plus docs/research/wa-ca/california-flora.md (P1 row, finding 3, class `ca_joshua_tree_woodland`). Colour hexes are estimates. Treat numbers as approximate until sources are opened.

## 1. Identity
- Common: Joshua tree. Scientific: *Yucca brevifolia* Engelm. (Asparagaceae, a yucca). Id: `joshuatree`. Evergreen, monocot: **not real wood**; the "trunk" is a fibrous, light, pithy stem with no annual rings. The Mojave's signature plant; also the Mojave yucca (*Y. schidigera*) and Whipple's yucca share the rosette form (not made yet).

## 2. Form by age
| Age | Height | Note |
|---|---|---|
| ~50 y | 2-5 m | a single unbranched stem with one rosette (they branch only after flowering, at about 3-5 m) |
| ~150 y | 6-9 m | a thick shaggy trunk, then a few angular forked arms, each ending in a rosette |
| 300+ y | 9-12 m | a wide crown of many thick forked arms; slow growing (some centimetres a year when young) |

- 5-12 m (up to 15 m); trunk 30-90 cm across; arms thick, angular, forking after each flowering.

## 3. Bark
- No bark: the trunk is **covered in dead leaves** that hang down in overlapping shingles, a shaggy tan to grey-brown thatch (`#7e6a50`, `#9a8466`, `#5e4c38`); on old trunks the lowest part sheds to a rough, fibrous grey-brown surface.

## 4. Wood
- A light, fibrous, pithy stem (cream-tan `#d0b888`, `#e2d2aa`); worthless as timber. In the game it saws into vanilla birch boards (the lightest vanilla wood) and burns briefly.

## 5. Foliage, flowers, fruit
- **Rosettes** at the ends of every branch: dense pom-poms of stiff, spiky, dagger-shaped leaves 15-35 cm long, dark green to yellow-green (`#7c9c4c` to `#a8b058`, the colour map `yuccagreen`, row 0 green and row 15 yellow-green), with finely toothed margins; the lower leaves die and hang down the stem.
- Cream-white flower panicles (spring, in good years only) at the rosette tips; fleshy-fibrous fruit.

## 6. Where and with what
- The Mojave Desert at 600-1,800 m (Joshua Tree NP, the Antelope Valley, the Tehachapi and San Bernardino foothills, the Owens Valley margin), within LANDFIRE's Mojave mid-elevation mixed desert scrub; the range overlay rather than LANDFIRE places it (class `ca_joshua_tree_woodland`, from the CDFW range polygon). Open woodland with blackbrush, creosote, Mojave yucca, cholla, galleta grass.
- Climate: needs a winter freeze and low rain (100-300 mm): the roster has **no `trial` entry**, so it grows only where the class places it.

## 7. In the game
| | |
|---|---|
| Form | The new **yucca rosette** form, reusable for the Mojave yucca: a leaf block with its own shape, `realworldassets/assets/realworldassets/shapes/block/tree/yucca/rosette.json` (four crossed vertical planes and one horizontal plane of a 2-block-wide star texture, a spiky ball about 1.75 blocks across), selected by the species spec key `leavesShape` (make_tree.py). The texture is one star of dagger leaves radiating from its centre (`_leafstyle.py`, key `rosette`), not a tile of small leaves |
| Blocks | realworldassets:log-{grown,placed}-joshuatree-{ud,ns,we} (the shaggy trunk), leaves-…-joshuatree (the rosette), sapling-joshuatree-{free,snow}, planks etc. The branchy block exists (make_tree.py makes one per species) but the tree generators use the rosette leaf block for it too |
| Generators | realworldassets:joshuatree-young / -mature / -old: 5 / 8 / 12 m at size 1 (7 / 27 / 52 blocks). Hand-written from a script, not `_form_treegen.py`: a log trunk to about 40 percent of the height, thick log arms (branchStart and branchWidthLossMul cut a limb short at each fork), short forks whose thin tips are the rosette blocks |
| Textures | tools/assets/species/joshuatree.py: the trunk is vanilla-based shingled scales (a thatch of dead leaves), the stem's end and planks a pale fibrous tan |
| Products | logs saw into vanilla birch boards |
| Roster | priority 10; no `trial` |

## 8. Notes for the Mojave yucca and the other rosettes
- Copy `joshuatree.json` and `.py`; reuse `leavesShape`, the `rosette` leaf-style entry (`n`, `w0`, widths) and the colour map; write a short generator (a stout trunk of 1-3 blocks and one or a few rosettes on stalks), as Mojave yucca is 1-4 m. Agave and Spanish dagger can reuse it too.

## 9. Sources
- docs/research/wa-ca/california-flora.md (P1 and P2 rows, finding 3, the class table).
- CDFW range layer ds3020; USGS Joshua tree distribution data (named in the research file, not opened in this pass).
