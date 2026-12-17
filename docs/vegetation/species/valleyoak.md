# valleyoak: Valley oak, *Quercus lobata*

Status: first pass from docs/research/wa-ca/california-flora.md (P1 table, class mixes) and general knowledge of the species; not yet checked against opened sources. Colour hexes are texture-target estimates.

## Identity and form
The largest North American oak: 20-30 m (to 35 m), massive trunk, huge spreading crown wider than tall with long weeping outer branches. Central Valley savanna and riparian terraces (Central Valley mixed oak savanna BpS 5,650 km2, riparian BpS 15,775 km2).

## Bark, wood, leaves
- Bark: thick, grey to grey-brown, deeply checkered into square 'alligator' blocks (#625B52 mean).
- Wood: brown heartwood (#A67C50), pale sapwood.
- Leaves: 5-10 cm, deeply lobed (7-11 lobes), bright medium green above, deciduous with a late yellow-brown autumn: shares the whiteoakautumn season map.
- Acorns long (3-6 cm), slender, pointed.

## Range
Central Valley floor and valley margins, coastal valleys, deep soils with ground water; 12-20 C mean annual.

## In the game

| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-valleyoak-{ud,ns,we}, leaves-...-valleyoak, leavesbranchy-...-valleyoak, sapling-valleyoak-{free,snow}, planks-valleyoak-{ud,ns,we}; the seed realworldassets:treeseed-valleyoak (an acorn shape) |
| Generators | valleyoak-young 15 m, -mature 22 m (crown 28 m), -old 28 m (2 x 2 trunk, crown 36 m); the outer twigs droop (gravityDrag 0.05-0.1) |
| Textures | tools/assets/species/valleyoak.py (wood: _woodstyle.py, leaves: _leafstyle.py); deeply checkered grey bark, deeply lobed leaves |
| Products | logs saw into vanilla oak boards; two logs and a saw make 6 planks. Leaves also drop realworldassets:acorn-raw (itemtypes/food/acorn.json), roasted in a fire pit to a grain food |
