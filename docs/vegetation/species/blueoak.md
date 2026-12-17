# blueoak: Blue oak, *Quercus douglasii*

Status: first pass from docs/research/wa-ca/california-flora.md (P1 table, class mixes) and general knowledge of the species; not yet checked against opened sources. Colour hexes are texture-target estimates.

## Identity and form
California's most important foothill tree: blue oak - foothill pine woodland and savanna, about 32,000 km2 around the Central Valley (Sierra foothills, Coast Ranges, Tehachapi). Small, 6-18 m, rounded open crown on a short, often crooked bole; widely spaced (25-60 trees/ha).

## Bark, wood, leaves
- Bark: pale bluish light grey, thin, shallowly checkered and scaly (#8A8986 mean).
- Wood: hard, light brown heartwood (#A88256), pale sapwood.
- Leaves: small (3-8 cm), oblong, shallowly wavy-edged, blue-grey-green (glaucous). Drought-deciduous: they brown and drop in late summer drought, the tree is bare in winter. Season map tools/assets/colormaps/blueoakdrought.json (realworldSeasonalBlueoakDrought).
- Acorns 2-3 cm, ripen in one season.

## Range
Foothill ring around the Central Valley, 100-1000 m, hot dry summers, 12-20 C mean annual. Associates: foothill pine, interior live oak, annual grasses.

## In the game

| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-blueoak-{ud,ns,we}, leaves-...-blueoak, leavesbranchy-...-blueoak, sapling-blueoak-{free,snow}, planks-blueoak-{ud,ns,we}; the seed realworldassets:treeseed-blueoak (an acorn shape) |
| Generators | blueoak-young 7 m, -mature 11 m (crown 12 m), -old 15 m (crown 17 m); roster priority 10 |
| Textures | tools/assets/species/blueoak.py (wood: _woodstyle.py, leaves: _leafstyle.py); pale grey checkered bark, small oblong wavy leaves, bluish tint |
| Products | logs saw into vanilla oak boards; two logs and a saw make 6 planks. Leaves also drop realworldassets:acorn-raw (itemtypes/food/acorn.json), roasted in a fire pit to a grain food |
