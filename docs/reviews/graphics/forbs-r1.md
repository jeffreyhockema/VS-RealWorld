# Forbs family, graphics push r1 (baseline only)

Sheet: reference/photos/graphics/forbs/r1/baseline-tiles.png (made by tools/assets/understory/forb_sheet.py): vanilla flower
tiles on the top row, then every herb/flower tile of ours at 3x. Sheet is tiles, not the ours|vanilla|photo triptych
(tools/assets/sheet.py and vanilla_nearest.py had not landed; stylecheck's "flower" kind is uncommitted and not selectable yet).

Numbers (mean per tile; vanilla flower petals: cov 0.04, std 22, sat 0.48, val 0.69, ncol 0.94):
ours cov 0.06-0.20 (3-5x vanilla), std 21-55, sat 0.35-0.73, val 0.51-0.71, ncol 0.87-0.99 (lupine 0.67, camas/wapato 0.76).

## Self-scores (1-5; weakest first)
Wildflowers use vanilla's lupine plane shapes (one..five plants), so model craft is vanilla's by construction.
| Asset | Silh | Palette | Value | Pixel | Identity | Notes |
|---|---|---|---|---|---|---|
| desertlily, phlox | 3 | 3 | 2 | 3 | 3 | cov 0.16-0.20, std 47-55: busy, speckled white dots read noisy |
| camas, wapato | 3 | 3 | 3 | 3 | 3 | ncol 0.76 = flat fills; stems are single grey lines; wapato white dots sparse and tiny |
| lupine | 3 | 4 | 4 | 3 | 4 | ncol 0.67 flat fills, spikes narrower than vanilla's; vanilla-like otherwise |
| fireweed | 3 | 3 | 3 | 3 | 3 | spike thin; stem tiles grey blobs |
| goldfields, mustard, starthistle, balsamroot, desertmarigold | 4 | 4 | 3 | 4 | 3 | near-identical yellow clumps; hard to tell apart at 20 blocks |
| paintbrush, owlsclover, shootingstar, sandverbena, avalanchelily, lomatium | 4 | 4 | 4 | 4 | 4 | read as small hand-pixelled plants, a little denser than vanilla |
| westernanemone, partridgefoot | 3 | 4 | 3 | 4 | 3 | b-variant (seed head / bare tuft) is weak |
| trillium, skunkcabbage, oxalis, beargrass, pickleweed, moss, clubmoss | 3-4 | 4 | 3 | 4 | 4 | pickleweed and skunkcabbage leaf are grey bake tiles, tint-dependent |

## Plan
1. Thin the densest tiles (desertlily, phlox, goldfields) toward cov ~0.10, add per-pixel colour variety to lupine and camas/wapato.
2. Differentiate the five yellow composites (silhouette: ray flowers vs umbels vs thistle).
3. Re-render the sheet, then one rig run of understory-showcase.yaml.
No generator or asset changes yet this round.

## Batch 1 (commit bd98d55)
tools/assets/understory/make_forbs.py (run after make_textures.py and make_p2.py) draws 32x48 tiles by hand: balsamroot (silvery
arrowhead basal leaves, three big sunflower heads on bare stalks), desert marigold (grey-white woolly mound, many long-stalked
heads), star-thistle (grey-green forked spiny stems, small heads ringed by pale spines), mustard (tall thin branched stems, small
4-petal clusters high up), goldfields (low carpet of tiny heads), desert lily (wavy blue-green strap leaves, stalk of white funnel
lilies), phlox (calmer cushion, fewer bigger flowers). Lupine keeps vanilla's spikes (jittered) with palmate basal leaves added.
Sheet: reference/photos/graphics/forbs/r1/after-changed.png (baked colours, so no tint applies to these tiles).
Stem-a/b tiles are used by the shapes but blank by design (the leaf is baked into the petal tile); left alone. Fireweed's stem
tile is grey and tinted by the game (unchanged, not yet checked tinted). No reference photos or triptychs yet (no network photo step this round).
Rig run queued: p2-showcase -> reference/photos/graphics/forbs/r1-game (results in %LOCALAPPDATA%/realworld-rig-queue/done).

## Batch 1b (after coordinator verdict)
Palmate lupine leaves (seven leaflets on a petiole, 2-3 per tile), clean single-colour desert marigold stems, desert lily flowers
redrawn as 3/4-view funnels with a tepal hint. Triptychs (ours | vanilla | photo): reference/photos/graphics/forbs/r1/*.png and
_contact.png, from spec-r1.json; photos in reference/photos/graphics/forbs/refs/ (balsamroot, desert marigold, star-thistle,
mustard; the others were rate-limited by the source). Untracked.
Tint check: the grey tiles (fireweed stem, camas/wapato/trillium/skunkcabbage/oxalis leaves, ivy) are used on faces keyed
"...Tinted", the same mechanism vanilla's flower.json uses with no colour map on the block (the engine's default plant tint);
pickleweed sets climatePlantTint and seasonalCranberry on the shape faces. No untinted grey texture found.

## In game (p2-showcase, run 20261213-001152, 13 min, exit 0)
Shots: reference/photos/graphics/forbs/r1-game/20261213-001152-16067-p2-showcase/c-wild*.png; grid reference/photos/graphics/forbs/r1/game-grid.jpg.
The camera is about 5 blocks back, so plants are small in frame. Balsamroot (three sunflower heads over silvery leaves) reads at once and sits well beside
the vanilla grass; mustard and star-thistle read as airy yellow sprays, desert marigold as a pale mound with yellow heads, desert lily
as a white-flowered stalk over blue-green leaves. Phlox and goldfields are small, low and legible but need a closer shot to judge.
No tint problems, no floating or gap artifacts. Lupine not in this scenario (it is in understory-showcase.yaml, c-wildlupine; not yet run).

## Batch 2 (commit "Forbs batch 2")
make_forbs.py: fireweed redrawn (tall magenta four-petal raceme with buds on top; grey tinted stalk with willow leaves and a foot
rosette), wapato leaves redrawn as true arrowheads with long backward lobes. Camas, westernanemone and partridgefoot unchanged
(camas and anemone read well in game; partridgefoot b is the mat plane by design). stylecheck flower --score: every forb tile vd
under 20, 4 numbers outside the bands (camas/wapato stem tiles, which are meant to be flat grey).
No colormap added. New scenario tools/clientrig/scenarios/forbs-closeups.yaml (13 species, f-* eye height 3 blocks, t-* from above, vanilla cornflower beside).
Run 20261213-003002 (7 min): reference/photos/graphics/forbs/r2-game/*/f-*.png, t-*.png; grid reference/photos/graphics/forbs/r2/game-grid.jpg.
In game: fireweed 4.5 (pink spikes over leaves read at once), wapato 4 (white whorls over arrowhead foliage), camas 4, lupine 4
(blue spikes with leaves, slightly small), westernanemone 4, partridgefoot 4. Triptychs (all families' photos fetched except partridgefoot):
reference/photos/graphics/forbs/r2/*.png.

## Batch 3: pale foliage (run 20261213-012346, 7 min; shots reference/photos/graphics/forbs/r3-game/*/f-*.png, t-*.png; grids reference/photos/graphics/forbs/r3/grid1-3.jpg)
Cause: not a missing tint. The petal tiles are baked colours on untinted faces (the stem faces carry climatePlantTint, as in vanilla's
lupine shape); baked greens and silvers simply render about 1.4x brighter in game than in the file, so they read white or mint
beside vanilla's tinted leaves. Fix in make_forbs.py: dim() darkens baked leaf pixels x0.68 and saturated flower pixels x0.9 for every
forb drawn there, lupine leaves x0.8, and the western anemone is redrawn through the same step. Goldfields (denser carpet, bigger heads)
and phlox (eight-petal flowers) enlarged; shape scales lupine 1.0 to 1.2, phlox 0.8 to 1.1, goldfields 0.8 to 1.15 (make_blocktypes.py and
wildflower.json). Wapato leaf mound lowered so the white whorls stand above it. No colour map added; validate OK.
In-game grades, all 13 (f-* shots at full res): balsamroot 4.5, desertmarigold 4, starthistle 3.5, mustard 4, desertlily 4, goldfields 4.5,
phlox 4, lupine 4.5, fireweed 4.5, westernanemone 3.5, partridgefoot 4, camas 4.5, wapato 4.5.
Remaining: starthistle is still pale (cream spines on grey-green stems); western anemone still cream-white overall. Next: green the starthistle stems and darken its spine ring, give the anemone leaves more green.

## Batches 4 to 9 (r4 to r15 in-game runs), summary

- r4/r5: heads de-flattened, silver species moved to grey tinted stem tiles, phlox/lupine/wapato/camas/fireweed/anemone rebuilt (see above); lupine spikes as stacked pea-flower whorls (4.5 accepted).
- r8/r10a: pots and ground covers added to the roster; pickleweed, trillium, skunk cabbage, moss, clubmoss rebuilt (c4e19b9).
- r11a/r13a: phlox accepted at 4.5, avalanche lily and partridgefoot 4.5; skunk cabbage darkened, moss/clubmoss/pickleweed rebuilt from flat decals into 3D (boxes and crossed planes; wind modes removed from box faces).
- r5b/r12b/r14/r15: all 22 potted tiles rebuilt from current tiles and darkened (`repot()` in make_forbs.py); 14 built as three-copy fans; desert lily, desert marigold, goldfields, star-thistle, oxalis, wapato and skunk cabbage pots drawn directly (`pot_custom`).
- Note for later judges: the pale straw sticks beside `f-pickleweed` are the vanilla horsetail used as the scale reference.

## Batches 10 to 20 (r16 to r20c in-game runs), summary

- Pots accepted at 4.5 by the coordinator through r19: lupine, camas, fireweed, paintbrush, shooting star, balsamroot, partridgefoot, sand verbena, trillium, mustard, owl's clover, western anemone, lomatium, desert lily, desert marigold, wapato, skunk cabbage, goldfields, star-thistle (17-19 of 22; the open ones were avalanche lily, phlox, oxalis at 4 to 4.25).
- Ground blocks: moss 4.5 and clubmoss 4.5 accepted; skunk cabbage has its own shape (`shapes/block/plant/skunkcabbage.json`: a group node per leaf for the Y spin, a child leaf carrying only the X lean, because the engine applies a combined X+Y rotation in the element's local frame and stacked all leaves into one disc); pickleweed is crossed alpha planes of leafless jointed stems tinted by seasonalFoliage.
- r20c (skunk cabbage lean 42, pixel-shaded leaf, forward taller spathe; lighter jointed pickleweed; scattered-trefoil oxalis pot): the skunk cabbage reads as an open vase with the spathe visible; pickleweed is still a saturated green tuft whose joints do not show at the shot distance (the climate/seasonal tint sets the final colour, not the grey tile).
- The pale straw rods beside `f-pickleweed` are vanilla `game:flower-horsetail-free`, the scale reference.
