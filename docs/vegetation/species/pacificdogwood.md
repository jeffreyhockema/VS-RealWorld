# pacificdogwood: Pacific dogwood, *Cornus nuttallii*

General knowledge plus docs/research/wa-ca/washington-flora.md and california-flora.md, and the photos in
docs/vegetation/reviews/photo-pacificdogwood.md. Colour hexes are from those photos.

## 1. Identity
- Common: Pacific dogwood, western flowering dogwood, mountain dogwood. Scientific: *Cornus nuttallii* Audubon ex Torr. & A.Gray (Cornaceae). Id: `pacificdogwood`. Deciduous broadleaf; British Columbia's floral emblem.

## 2. Form by age
| Age | Height | Note |
|---|---|---|
| young | 4-7 m | a slender single stem, an open crown |
| mature | 8-12 m | a short trunk, level, layered limbs, a rounded crown |
| old | 12-15 m (to 20) | broader, flat-topped tiers under the conifer canopy |

## 3. Bark
- Thin, smooth and grey-brown when young; older stems dark grey-brown (`#433e36`), finely broken into small squarish scales, often with pale lichen.

## 4. Wood
- Very hard, heavy, fine-grained, pale pinkish-tan (used for tool handles, shuttles, mallets). In the game: vanilla maple boards.

## 5. Foliage, flowers, fruit
- Leaves opposite, oval, 8-12 cm, with a short point, a smooth edge and deep curved veins; light to mid green (`#82a31d`, `#698741`), turning red-pink to burgundy in October (`#eab6bf` on the pink side).
- **Flowers**: in April and May (often a few again in September), each a button of tiny greenish-yellow flowers (`#aba258`) inside 4-7 (usually 6) broad white bracts 4-7 cm long (`#bccfd8`, `#d0dcdb`), the whole "flower" 10-15 cm across, so many that a tree in bloom reads white against the dark conifers.
- Fruit: tight clusters of bright red drupes in autumn, eaten by band-tailed pigeons and other birds.

## 6. Where and with what
- From southwest British Columbia and the Puget and Willapa lowlands through the Willamette Valley foothills, the Coast Range and the Cascades' west slope to the Klamath Mountains and the Sierra Nevada's mixed conifer forest, below about 1,500 m. An understory tree under Douglas-fir, bigleaf maple, Oregon white oak, ponderosa pine and incense cedar.
- In the classes: 3 % of the tree mix in `westside_df_hemlock` (and its old variant), `westside_hardwood_conifer`, `westside_dry_df_madrone` and `valley_oak_ash_fir` (Willamette Valley edges), 2 % in `westside_young_df_alder` and `westside_young_dry` (the other species scaled down to make room; Washington's west side uses the same classes); `ca_sierra_mixed_conifer` (0.03) and `ca_giant_sequoia_grove` (0.05).

## 7. In the game
| | |
|---|---|
| Form | `_form_treegen.py`, archetype maple (vanilla sugar maple and birch) made open: three limbs a tier, tiers 0.17 of the height apart, limbs nearly level, few twigs, so the crown is small and layered with sky between the tiers; young / mature / old about 6 / 9 / 12 m at size 1, crowns 4 / 6 / 8 m wide |
| Leaf block | Its own shapes (tools/assets/species/pacificdogwood.py): `crown.json` is vanilla's leaves/normal (two crossed planes of the leaf texture) with the colour maps on its elements (spec `leavesMapsInShape`), plus five planes of the bract texture, four tilted 40 degrees outward round the block and reaching past its leaf planes, one level on top; `crown-lod0.json` is vanilla's near-range normal-lod0 with the maps |
| White bracts | The bract planes have a season map (`realworldSeasonalDogwoodBract`) and **no climate map**. The shader starts such an element's tint at white and mixes the season map in by the season weight (shaderincludes/colormap.fsh), so the white key gives pure white in every climate; every other way of tinting leaves pulls toward green. White from mid April to late May (green buds before), leaf green in summer (the planes then read as more leaves), red in October (the berry clusters), brown in winter |
| Leaf colour | `realworldSeasonalDogwood` (tools/assets/colormaps/dogwood.json, flagged deciduous): bronze-green buds in March, fresh green in spring, mid green in summer, red-pink to burgundy in October, brown in winter; climate map `climatePlantTint` |
| Textures | Wood from `_woodstyle.py` (thin grey-brown bark in small square scales over vanilla maple and walnut pixels), leaves from `_leafstyle.py` (oval leaves with curved veins), bracts.png (32 x 32: flowers of 4-6 bracts round a yellow-green head, shaded in the pixels of vanilla's pear blossom) |
| Blocks | realworldassets:log-{grown,placed}-pacificdogwood-*, leaves-*, leavesbranchy-* (vanilla's branchy shapes with the species' maps, no bracts), sapling-pacificdogwood-*, planks, slabs, stairs, fence, gate, etc. |
| Roster | worldgen/rw-trees/pacificdogwood.json: priority 10, sizes young / mature / old; a small `trial` (weight 6, 6-16 C, moist) for worlds without vegetation data |

## 8. Notes
- The eastern flowering dogwood (*C. florida*) and the Kousa dogwood of gardens could reuse the bract planes and maps with other keys (pink for *C. florida* 'Rubra').
- Two of the shader's 40 colour map slots (vanilla uses 26) go to this species, 13 of ours in all.

## 9. Sources
- docs/research/wa-ca/washington-flora.md (P3 row), california-flora.md (Sierra classes), docs/vegetation/reviews/photo-pacificdogwood.md.
