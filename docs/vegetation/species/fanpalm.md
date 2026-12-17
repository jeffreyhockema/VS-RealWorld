# fanpalm: California fan palm, *Washingtonia filifera*

General knowledge plus docs/research/wa-ca/california-flora.md (class `ca_fan_palm_oasis`) and the photos in docs/vegetation/reviews/photo-fanpalm.md. Colour hexes are from those photos.

## 1. Identity
- Common: California fan palm, desert fan palm. Scientific: *Washingtonia filifera* (Lindl. ex André) H.Wendl. (Arecaceae). Id: `fanpalm`. Evergreen monocot: **not real wood**; the trunk is a fibrous column with no annual rings and no branches. The only palm native to the western United States.

## 2. Form by age
| Age | Height | Note |
|---|---|---|
| young | 1-5 m | fans on long petioles straight from the ground, then a short trunk wrapped in dead fronds |
| mature | 10-15 m | a straight, slightly thick column (60-90 cm) under a dense crown, with a "petticoat" skirt of dead fronds hanging below the crown |
| old | 15-20 m | taller and the same width; skirts often burnt off, leaving a bare, ringed grey-brown trunk |

## 3. Bark
- No bark: a grey-brown to red-brown fibrous surface (`#4E3B25`) with faint horizontal rings of old leaf bases; under the skirt it is hidden.

## 4. Wood
- Fibrous and spongy, useless as timber. In the game it saws into vanilla kapok boards and burns briefly.

## 5. Foliage, flowers, fruit
- **Fans**: palmate leaves 1-2 m across on 1-2 m petioles with hooked spines, grey-green to olive (`#5C6A58`, `#63743B`), split into stiff segments with drooping tips and white threads (filifera) between them.
- **Skirt**: the dead fronds stay on and fold down against the trunk: brown just under the crown (`#4F2811`), weathering to grey-tan below (`#9E9A93`, `#87756B`).
- Long cream flower stalks in early summer; small black dates in autumn, eaten by people (Cahuilla) and animals.

## 6. Where and with what
- Spring-fed and fault-line oases of the Colorado Desert: Palm Canyon and Andreas Canyon (Palm Springs), Thousand Palms, Borrego Palm Canyon, Joshua Tree NP; planted and naturalised across southern California. The range overlay (Little range `washfili`) places it as class `ca_fan_palm_oasis` (weight 0.8), and since Little's dots miss most canyon oases a runtime overlay (vegetation-classes.json `runtimeOverlays`, docs/VEGETATION.md "Runtime overlays") makes the oasis class along the streams of eleven named oases (Palm, Andreas, Murray and Tahquitz canyons, Thousand Palms, Borrego Palm Canyon, Mara, Fortynine Palms, Lost Palms, Hidden Springs, Dos Palmas); also a minor member of desert riparian bosque, ruderal forest and feral urban.

## 7. In the game
| | |
|---|---|
| Form | Built like the Joshua tree, with hand-written generators and the block's own shapes (make_tree.py keys `leavesShape`, `branchyShape`, `saplingShape`). The log trunk carries the **skirt** block (`shapes/block/tree/fanpalm/skirt.json`: a thatch-textured core box and two rings of hanging dead-frond planes, untinted) and ONE **crown** block on top (`crown.json`: eleven big fans 2.7-3.0 blocks long at golden-angle azimuths, each one fan on its petiole as a shallow V of two planes folded 18-28 degrees along the midrib, its outer third bent down 12-38 degrees (`frond_droop`: the segment tips hang); one young frond near upright, the rest from 30 degrees off upright to 40 below level, the lowest three yellowing; plus three hanging brown dead fronds), so every crown is an open spray about 5 blocks across, wider than the skirt, with each fan's outline against the sky and gaps between them (pass 3, after the in-game review found pass 2's fourteen steep fans a tight ball). Neither block has a lod0 shape (`leavesShapeLod0` / `branchyShapeLod0` false: a lod0 shape is drawn in addition near the player) |
| Blocks | realworldassets:log-{grown,placed}-fanpalm-{ud,ns,we}, leaves-…-fanpalm (crown), leavesbranchy-…-fanpalm (skirt), sapling-fanpalm-{free,snow} (four small fans), planks etc. |
| Generators | realworldassets:fanpalm-young / -mature / -old: about 5 / 13 / 18 m at size 1: a log trunk, a skirt column 2-4 blocks deep, one crown block (dieAt 0.05 on mature and old); no limbs (a limb burst made lopsided clumps of crown blocks) |
| Textures | tools/assets/species/fanpalm.py: ringed fibrous trunk from vanilla bark pixels (`_woodstyle` entry `fanpalm`), skirt and thatch from vanilla aged thatch, dead fronds from vanilla hay, the fan drawn by `_leafstyle` (`fan=True`) and coloured in fanpalm.py (`fronds/fan.png` olive green, `fronds/fan-old.png` yellower for the lowest fronds). **Untinted**: in a hot dry oasis the shader's season weight is 0-0.33, so the climate map decides, and vanilla's plant climate maps are there straw, sage grey or yellow; a coloured texture (as vanilla's cacti and flowers) keeps the palm olive green everywhere and all year |
| Products | logs saw into vanilla kapok boards; the crown drops `fanpalmdate` (edible fruit, olive-shaped, 60 percent from crown blocks) and rarely a seed |
| Roster | realworldassets/.../worldgen/rw-trees/fanpalm.json: priority 10, no `trial` (grows only where the classes place it) |

## 8. Notes
- The Mexican fan palm (*W. robusta*, taller and thinner, planted in cities) could reuse everything with a thinner trunk and a higher, smaller crown.

## 9. Sources
- docs/research/wa-ca/california-flora.md; docs/vegetation/reviews/photo-fanpalm.md (Wikimedia Commons photos and colours).
