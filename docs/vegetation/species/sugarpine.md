# sugarpine: sugar pine, *Pinus lambertiana*

Checked against sources: 2026-12-04, 3 sources opened.

Scope: sugar pine only. Western white pine (*Pinus monticola*) has its own id and sheet: [westernwhitepine.md](westernwhitepine.md).

Still unverified: bark and wood colours and furrow detail (the Silvics and FEIS pages opened give no bark or wood colour), sizes at 30 and 50-100 y (sources give only mature and record sizes), the east-slope Cascades occurrence, and the LANDFIRE BpS to species membership (names confirmed to exist, species lists not opened). All hex values are estimates.

## 1. Identity
- Sugar pine, *Pinus lambertiana* Douglas. Id: `sugarpine`. Evergreen conifer, five-needle (white) pine. [S1][S2]
- The sap contains a sugary substance. [S1]

## 2. Form by age
| Age | Height | Diameter | Basis |
|---|---|---|---|
| ~30 y | 10-16 m | 12-25 cm | estimate, not in sources; Silvics says growth is slow early compared with ponderosa pine and speeds up in the pole stage [S2] |
| 50-100 y | 25-40 m | 35-70 cm | estimate |
| 200+ y | typical mature 53-61 m, d.b.h. 91-152 cm | | [S2] |

- Record: 65.8 m tall and 310 cm d.b.h. (North Fork Stanislaus River, California); trees to 76 m reported; FEIS gives up to 76 m and 3 m diameter. [S1][S2]
- Old trees occasionally exceed 500 y (Silvics); FEIS says 400-500 y. Usually the largest trees in mature and old-growth stands. [S1][S2]
- Crown: FEIS describes a pyramidal crown with whorls of horizontal branches, several noticeably longer than the rest. Silvics says veteran crowns have "huge, asymmetrical branches" high up with long pendulous cones. The "flat-topped lumpy" look of old trees is general knowledge, not found in these sources. [S1][S2]
- Bole: thick and fire-resistant bark; mature trees survive low to moderate fire with bole scorch. [S1]

## 3. Bark (colours are estimates; sources give only "thick and fire-resistant")
- Young: smooth, thin, grey-green `#8E8A72`.
- Old: thick, dark purplish-brown to grey-brown `#5A4440`, long deep vertical furrows with scaly ridges, cinnamon to pink furrow bottoms `#8E4F3A`; fire-scarred base near black `#3D3029`. The thickness figure (5-10 cm) was not found in sources.

## 4. Wood
- Silvics: light (specific gravity 0.34 +/- 0.03), resists shrinkage, satin-textured finish. [S2]
- Heartwood pale creamy to light reddish brown `#D9B88A`, sapwood near white `#EFE0C0` (estimates; colours not in opened sources).

## 5. Foliage, cones
- Needles 5 per fascicle, about 7.5 cm (3 in) long (FEIS). Older sheet claimed 5-10 cm, up to 11; only the 7.5 cm average was confirmed. Twist and stomatal-line details not verified. [S1]
- Colour (estimate): blue-green `#4A7A5E` top, silver-white underside `#9DB8AA`.
- Cones: among the largest of any conifer; average 30 cm (12 in), up to 56 cm (22 in); hanging, pendulous. Cone production starts late: fewer than 5% of trees under 20 cm d.b.h. bore cones, 80% of trees 51 cm or larger did; heavy crops about every 4 y (range 2-7). Ripe colour `#B88A52` (estimate). [S1][S2]

## 6. Where and with what
- Oregon range: Silvics gives the species range from the west slope of the Cascade Range in north-central Oregon south to Baja California (about 45 deg 10' N at the north). FEIS adds smaller disjunct populations in the Coast Range of southern Oregon. Over 80% of growing stock is in California. [S1][S2]
  - The older sheet's Columbia Gorge, northern Coast Range and Willamette Valley claims and the east-slope claim are not supported by these sources (north limit is north-central Oregon Cascades west slope). Rogue/Umpqua/Klamath-Siskiyou presence is consistent with the southward range but a county-level map was not opened.
- Elevation in the Cascades: 335-1,645 m (1,100-5,400 ft). [S1][S2]
- Shade: tolerates shade better than ponderosa pine, slightly less than incense-cedar and Douglas-fir, much less than white fir; seral, less tolerant with age; overtopped trees decline unless released. White fir would be climax in mixed conifer without disturbance. [S1][S2]
- Associates, northern range (Silvics): Douglas-fir, ponderosa pine, grand fir, incense-cedar, western hemlock, western redcedar, Port-Orford-cedar, tanoak, Pacific madrone; upper elevations include Jeffrey pine, western white pine, California red fir, lodgepole pine. FEIS adds noble fir and white fir. [S1][S2]
- Fire: very resistant to low to moderate severity fire; regenerates after disturbance gaps and low-severity fire exposing mineral soil. [S1]
- Blister rust (*Cronartium ribicola*): introduced shortly after 1900; sugar pine is the most susceptible commercial North American white pine; infected seedlings and young trees usually die; infection most severe in Oregon and northern California. Cool, humid north slopes and stream bottoms are more hazardous. [S1][S2]
- LANDFIRE BpS names confirmed to exist (exact, from the TNC Rogue-region listing [S3]): "Mediterranean California Dry-Mesic Mixed Conifer Forest and Woodland" (10270), "Mediterranean California Mesic Mixed Conifer Forest and Woodland" (10280), "Klamath-Siskiyou Lower Montane Serpentine Mixed Conifer Woodland" (10210), "Northern Rocky Mountain Dry-Mesic Montane Mixed Conifer Forest" (10450), "Mediterranean California Lower Montane Black Oak-Conifer Forest and Woodland" (10300). That sugar pine is an indicator species in 10270 came from a search-result snippet, not an opened model document. The old "Mediterranean California Mixed Conifer Forest" is not an official BpS name found in any source and has been dropped. SAF cover types per Silvics: 243 Sierra Nevada Mixed Conifer (main, California) and minor in 207, 211, 229, 231, 232, 234, 244, 246, 247, 249. [S2][S3]

## 7. 100 years after people
- Existing dry mixed-conifer forest: shade-tolerant white fir, incense-cedar and Douglas-fir fill in; sugar pine regenerates in gaps and after fire, so large old pines persist as emergents. Blister rust keeps killing young trees. (Inference from [S1][S2].)
- Former fields, clearcuts in the Klamath/Rogue/Umpqua zone: sugar pine seeds in with Douglas-fir and ponderosa, scattered, rarely dense; a 100 y tree reaches about 25-40 m on good sites (estimate).

## 8. Vintage Story notes
- Closest generator: `scotspine.json` (sizeMultiplier 1.0, branchQuantity 4, widthloss 0.044, branchStart avg 0.4 var 0.2) for a bare lower bole and wide crown, `redwoodpine.json` (sizeMultiplier 1.82, thick trunk 2x2 at segment 4) for giants. Use a 2x2 trunk for old sugar pine, larger sizeMultiplier, long near-horizontal branches with drooping tips (higher `branchQuantity`, `gravityDrag` 0.1-0.15). Not `mountainpine.json` (too small).
- Wood type: `pine` (`textures/block/wood/bark/pine.png`, `pine-h.png`, planks `pine1-4.png`). Recolour bark purplish-brown with cinnamon furrows (`#5A4440`, `#8E4F3A`); planks pale `#D9B88A`.
- Leaves: `textures/block/plant/leaves/large/pine1.png`, recoloured blue-green `#4A7A5E`, long wispy needles.
- Generator hints (1 block = 1 m): mature 35-60 blocks; young 12-20; trunk 2x2 at base, 1x1 above 25 blocks; clear bole 20-30; branch start about 0.5-0.6 of height; limbs 6-10 blocks, 2-4 per ring, widely spaced; 3-4 whorls. Cones optional.

## 9. Sources
- [S1] USFS FEIS, *Pinus lambertiana*: https://www.fs.usda.gov/database/feis/plants/tree/pinlam/all.html (size, crown, needles, cones, Oregon range, elevation, associates, seral status, fire, blister rust)
- [S2] USDA Silvics of North America, sugar pine (Kinloch and Scheuner, current web version): https://research.fs.usda.gov/silvics/sugar-pine (size, record tree, longevity, cones, range, elevations, shade tolerance, associates, cover types, rust)
- [S3] TNC Rogue/Willamette "Past: Historical Ecosystems" BpS list: https://thenatureconservancy.github.io/rrb/past.html (official LANDFIRE BpS names and codes only)

## Photo pass (phase 3)
- Bark: khaki interlocking ridge network over cinnamon-brown furrows with orange patches (photo review). Mature crown: fewer, longer, thicker limbs with more droop (branchStart 0.5, gravityDrag 0.14).
