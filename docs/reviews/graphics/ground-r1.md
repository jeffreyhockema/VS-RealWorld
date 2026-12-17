# Graphics push, ground family, round 1

Sheets (untracked, reference/photos/graphics/ground/r1/): ground-vs-vanilla.png (before), ground-after1.png, ground-after2.png (after),
planks-by-value.png (all species' planks1 and vanilla's, sorted by lightness), planks.png (stylecheck sheet).

## Baseline self-scores (1-5: silhouette n/a, palette, value/contrast, pixel style, detail, in context)
| asset | palette | value | pixel | detail | notes |
|---|---|---|---|---|---|
| playa | 4 | 3 | 2 | 3 | ncol 0.15 (vanilla clay 0.87): flat fills, ruled 1 px cracks |
| saltcrust | 3 | 3 | 2 | 3 | bluish pure white, p98 232 (vanilla pale rock 216), ncol 0.22, ruled ridges |
| pumice, cinder-black | 4 | 4 | 4 | 4 | fixed in style-volcanic-r1 |
| cinder-red | 3 | 4 | 4 | 4 | too orange (sat 0.68) next to vanilla slate gravel |
| wetsand | 3 | 3 | 3 | 3 | drab olive, grain std 5.4 (vanilla sand 6.5-9) |
| road surfaces, slabs, forest floor | 5 | 5 | 5 | 5 | use vanilla textures directly |
| wood planks (33 species) | 4 | 4 | 4 | 4 | stylecheck 0 outside; value steps even; alaskacedar and lodgepole too canary yellow |

## Changes
- make_playa.py: per-pixel lightness/colour jitter (ncol 0.15 -> 0.82 playa, 0.85 salt), wobbly and broken mud cracks, salt a neutral, dimmer white.
- make_volcanic.py: cinder-red stops browner and darker (sat 0.68 -> 0.58).
- make_wetsand.py: saturation 1.08 and grain contrast x1.4 about the mean (kept tan, vanilla-strength speckle).
- _woodstyle.py: alaskacedar and lodgepolepine get a `plank` colour (muted; heart for logs unchanged); only planks1-4 of those two changed.
- Blocktype/lang jsons byte-identical; validate.py OK; stylecheck gravel and planks 0 numbers outside.

## Next
In-game check (style-wa-ca-places-desert for playa/salt, deadwood-volcanic-birds, /rw zoo geology/woodyard), then product shapes (slabs, stairs).

## In-game grades (r3 run 37726, reference/photos/graphics/ground/r3-ingame/20261213-012707-37726-style-wa-ca-places-desert/, 105 steps, no setblock errors)
Shots: wc-{pale-alaskacedar,red-redwood,mid-douglasfir,dark-blackoak}[-down], wc-ground-row[-down], pl-01..10, gz-*.
| asset | grade | evidence |
|---|---|---|
| saltcrust | 4.5 | even white pan, crisp cracks (pl-*) |
| playa (3 variants) | 4.5 | no tile repeat, lighter cracks (pl-09/10) |
| pumice | 4.5 | pale gravel grain beside vanilla andesite gravel (wc-ground-row-down) |
| cinder-red | 4.5 | brown-red speckle, sits with vanilla gravel |
| cinder-black | 4.5 | basalt-like speckle, no flat areas |
| wet sand | 4.5 | warm tan, darker than vanilla limestone sand beside it |
| road surfaces, forest floor slab | 5 (vanilla textures) | back row of wc-ground-row is hidden by the front row: not graded in this shot, unchanged vanilla textures |
| planks / slabs / stairs / fences / gates (alaskacedar, redwood, douglasfir, blackoak) | 4.5 | hand-pixelled, vanilla board seams, even value steps pale to dark; fence and gate keep vanilla's model |
| log, log end, debarked | 4.5 | log ends and debarked read as vanilla's; blackoak bark near black-grey, alaskacedar log end canary (tree agents) |
Nothing below 4.5, so no further fixes this batch. Scenario flaw: the vanilla oak row (z-4) is hidden behind the ours row in the close-ups (only top edges show); to compare, put vanilla to the side.
