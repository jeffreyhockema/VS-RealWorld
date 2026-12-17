# eucalyptus: blue gum, *Eucalyptus globulus*

Not checked against opened sources in this pass: the facts below are from general knowledge and from docs/research/wa-ca/california-flora.md (Cal-IPC rating Limited, "Californian Ruderal Forest" EVT 9302 and the urban evergreen forest types). Colour hexes are estimates chosen to match the colour words. Treat numbers as approximate until sources are opened.

## 1. Identity
- Common: blue gum, Tasmanian blue gum. Scientific: *Eucalyptus globulus* Labill. (Myrtaceae). Id: `eucalyptus` (also stands for red gum, lemon gum and other planted eucalypts). **Broadleaf evergreen**, native to Tasmania and south-eastern Australia; planted across coastal California from the 1850s on (windbreaks, timber, street and park trees), and persisting and spreading 100 years on. Cal-IPC: Limited (spreads slowly, but mature groves do not die out).

## 2. Form by age
| Age | Height | Note |
|---|---|---|
| ~50 y | 25-30 m | fast growing, straight, slender |
| ~100 y | 38-42 m | a tall straight bole, open crown |
| 150+ y | 50-55 m | 30-55 m is the usual range; a few old groves reach 60 m |

- A tall, straight, unbranched bole for the lower half or more, then an open, irregular, high crown of long limbs; the foliage hangs, so light passes through (not a dense ball).
- Sheds bark, leaves and branches (litter, "widow makers"); groves are open underneath with a deep litter of bark ribbons.

## 3. Bark
- Smooth bark shed in long strips: patchy **cream, grey-white and tan** (`#d4c8b0`, `#b4b8aa`, `#a29274`), with ribbons of loose brown bark hanging from it (`#7a5c40`). The base of old trunks keeps a rough, stringy, brown bark (not shown: one texture per species).

## 4. Wood
- Hard, heavy, pale yellow-brown, interlocked grain, prone to splitting; used for fuel, pulp and poles. Heartwood `#c8a876`, sapwood `#dac8a0` (estimates).

## 5. Foliage, flowers, fruit
- Juvenile leaves are opposite, round and powder-blue; **adult leaves** are long (15-30 cm), narrow, sickle-shaped, leathery, dull **blue-green**, and hang vertically. Evergreen all year (the colour map `eucalyptusblue`: `#6a9482`, a constant tint).
- Large white flowers (summer-winter); ribbed, warty, button-shaped woody capsules ("gumnuts").

## 6. Where and with what
- California coast and the Bay Area, Los Angeles and San Diego, parts of the Central Valley and the foothills; plantations and escaped groves (LANDFIRE "Californian Ruderal Forest" 9302, about 1,313 km2, and urban evergreen forest types 7901/7911/7931). The mod's classes: `ca_ruderal_forest` (eucalyptus 60 percent) and `ca_feral_urban`.
- Climate: mild, frost-tender when young; about 12-18 C mean annual, 400-1,200 mm rain (the roster's `trial` window), best near the fog coast.
- Allelopathic litter: little grows beneath old groves (understory is ivy, iceplant, wild oat).

## 7. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-eucalyptus-{ud,ns,we}, leaves-…-eucalyptus, leavesbranchy-…-eucalyptus, sapling-eucalyptus-{free,snow}, planks-…, plus the building blocks of every species (docs/VEGETATION.md) |
| Generators | realworldassets:eucalyptus-young / -mature / -old: 27 / 40 / 52 m at size 1 (207 / 419 / 974 blocks), crown 13 / 19 / 24 m wide. Built from vanilla's maple form (`_form_treegen.py`, table entry `eucalyptus`): a 1 x 1 log bole, the crown starting at 0.5 / 0.42 / 0.38 of the height with long drooping limbs |
| Textures | tools/assets/species/eucalyptus.py (wood: `_woodstyle.py`, leaves: `_leafstyle.py`): smooth cream, grey-white and tan bark with loose brown ribbons; long, narrow, vertically hanging lance leaves, grey in the texture and tinted blue-green by `tools/assets/colormaps/eucalyptusblue.json` |
| Products | logs saw into vanilla oak boards (hard wood); two logs and a saw make 6 blue gum planks |
| Roster | priority 10; `trial`: 12-18 C, rain 80-150 (400-1,200 mm), low weight 4 |

## 8. Sources
- docs/research/wa-ca/california-flora.md (findings 5 and 7, section 1 table, section 6 class `ca_ruderal_forest`).
- Cal-IPC Inventory (blue gum rated Limited).
