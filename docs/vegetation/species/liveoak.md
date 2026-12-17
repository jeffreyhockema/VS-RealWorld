# liveoak: Live oaks: coast (*Q. agrifolia*), interior (*Q. wislizeni*) and canyon live oak (*Q. chrysolepis*)

Status: first pass from docs/research/wa-ca/california-flora.md (P1 table, class mixes) and general knowledge of the species; not yet checked against opened sources. Colour hexes are texture-target estimates.

## Identity and form
One evergreen asset for the three live oaks (about 20,000 km2 of oak woodland, the most visible oak on the coast and in the Bay and LA hills). Broad dense dome 10-25 m, often two or three leaning trunks from one base, branches reaching the ground when open grown.

## Bark, wood, leaves
- Bark: dark grey-brown, smooth on young trunks, furrowed with narrow scaly ridges when old (#4A453F mean).
- Wood: reddish-brown, very hard and dense (#9A6A42).
- Leaves: small, 2-6 cm, dark glossy green, oval to elliptic with spiny holly-like teeth, evergreen. Tinted by seasonalNeedles and climateDarkerPlantTint so it stays dark green all year.

## Range
Coast ranges, Bay and southern California hills, Sierra foothills (interior), steep canyons (canyon live oak); 12-20 C mean annual.

## In the game

| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-liveoak-{ud,ns,we}, leaves-...-liveoak, leavesbranchy-...-liveoak, sapling-liveoak-{free,snow}, planks-liveoak-{ud,ns,we}; the seed realworldassets:treeseed-liveoak (an acorn shape) |
| Generators | liveoak-young 9 m, -mature 13 m (crown 17 m), -old 17 m (3 leaning stems, crown 24 m) |
| Textures | tools/assets/species/liveoak.py (wood: _woodstyle.py, leaves: _leafstyle.py); dark furrowed bark, small glossy holly-like leaves |
| Products | logs saw into vanilla oak boards; two logs and a saw make 6 planks. Leaves also drop realworldassets:acorn-raw (itemtypes/food/acorn.json), roasted in a fire pit to a grain food |
