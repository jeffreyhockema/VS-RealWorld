# Photo review: understory plants (24)

Reviewer pass, 2026-12-05. This compares the understory assets with real photographs (Wikimedia Commons, 1024 px thumbnails, 4 to 8 per plant). The standard is vanilla Vintage Story (blocky shapes, 64 px leaf sprites on vanilla bush shapes), so the judgement is readability and character, not photorealism. No asset was edited and the game rig was not run (the July close-ups in `scratchpad/o8/understory-showcase/c-<plant>.png` were used as they are).

Photos and montages: `reference/photos/plants/<id>/` (gitignored, never `git add`). Each folder has numbered `NN.jpg`, a `SOURCES.md` (URL, author, licence per file) and `<id>-compare.jpg`. Each montage has two rows: the photos on top; below, the in-game close-up, then our textures at 8x nearest-neighbour. Grey leaf sprites (the ones the game tints by the climate/season map) are multiplied by `#7FA83C` in the montage so they can be compared with green photos; bloom, berry, stem and petal sprites are shown raw.

## Caveats

1. Hex values are medians of crops of lit areas in the photos (plus or minus 10%). Where a crop caught background, the value is given as "eyeballed" and is a hue target only. Sprite colours are the mean of opaque pixels in our PNGs.
2. Several photos are of Washington, BC, California or garden plants. Oregon forms match. Camas, bunchgrass, cheatgrass and sagebrush photos include Great Basin/Idaho/Nevada sites.
3. All in-game shots show the world's yellow-green climate tint (vanilla grass in the same frames is the same lime). Hue of grey sprites was judged from the PNG brightness, not the lime of the shot.
4. A first automatic search returned several bad photos (a microscope slide of bracken, a lawn for cheatgrass, a stem macro, engravings, a bulb advert). Those were removed or are marked rejected below; the remaining sets were checked by eye.
5. vinemaple (named in the brief) has no understory block (`vinemaple` has a species sheet only, and a tree reference folder). It is not reviewed here; photos are in `reference/photos/plants/vinemaple/` for later (autumn photo set, not montaged).

## Verdicts

| Plant | Verdict | Main reason |
|---|---|---|
| salal | minor fixes | dark leaf and berry colours right; leaves too small and pointy, bell flowers read as dots, plant too short for a forest thicket |
| swordfern | needs fixes | real plant is a vase of 8 to 12 broad rigid fronds; ours is one thin feathery stalk |
| brackenfern | minor fixes | no autumn orange-brown; frond too light and fine; real fronds are broad triangles |
| huckleberry | minor fixes | leaf shape and red berry good; plant should be taller, airier, greener-stemmed; evergreen huckleberry still missing |
| salmonberry | minor fixes | magenta flower and orange berry right; leaves are dark blobs, not toothed bright trifoliate leaves |
| thimbleberry | minor fixes | maple lobes right; leaf sprite too dark and small (real: huge, pale, soft); white flower is the right idea but tiny |
| blackberry | minor fixes | reads as vanilla blackberry; needs an arching, thorny, mounded habit and larger 5-leaflet leaves |
| oregongrape | minor fixes | berries are royal blue, real are dusty blue with bloom; spiny leaf and yellow flower good |
| oceanspray | needs fixes | upright white rectangles instead of drooping cream plumes |
| devilsclub | minor fixes | huge maple leaf is right; berries should be one dense red spike, not scattered dots |
| rhododendron | minor fixes | pink and big leaves right; flower should be a dense truss, colour slightly more saturated |
| snowberry | minor fixes | white berries right; leaves tiny and over-bright; habit too short and tufty |
| scotchbroom | minor fixes | green angular twigs and yellow flowers right; needs to be denser, taller, flower-covered |
| ceanothus | minor fixes | dark glossy leaf and cream bloom right; blooms should be bunched panicles |
| manzanita | needs fixes | leaf is pale lime, real is dark blue-green and glossy; flower should be pink-white urns; red bark is right |
| sagebrush | minor fixes | silver-grey hue right; wedge leaf right; mass too airy, no tan flower stalks |
| rabbitbrush | needs fixes | foliage is pale yellow-green mush; real is silver-grey-green with gold flower heads |
| bitterbrush | minor fixes | wedge leaf and cream flower right; habit should be upright, narrower |
| beargrass | needs fixes | flower is a spire; real is a white globe on a tall stem above a dense dark wiry tuft |
| trillium | good | three white petals over three whorled leaves, instantly readable |
| camas | needs fixes | a few blue dots at ground level; real is a tall raceme of blue-violet star flowers |
| oxalis | needs fixes | leaflets are tiny spikes (reads as fern/clover sprig); real is broad heart-shaped trifoliate leaves |
| bunchgrass | good | blue-green clump with straw heads matches Idaho fescue and bluebunch wheatgrass |
| cheatgrass | minor fixes | pink heads on green blades right for June; no straw-colour state for July on |

## Cross-cutting fixes (apply to several plants)

1. Leaf sprites for forest shrubs run too dark and flat for grey/tinted leaves: salal `#4F4F4F`, oregongrape `#545454`, salmonberry `#5E5E5E` mean, versus vanilla blueberry `#999999`. That is right for salal, rhododendron and ceanothus (photos `#34593C`, `#668071`) but wrong for the soft pale-leaved plants: thimbleberry (photo leaf `#A3BB88` lit, sprite `#686868`), devil's club (photo `#89BC66` lit, `#4F8040` shaded; sprite `#6D6D6D`), oxalis (photo `#9DBD82`).
2. Flowers and berries are the right colours on almost every plant but are 1 to 2 px dots. Vanilla's berries are 2 to 3 px. Where a species shows a conspicuous cluster (oceanspray, devil's club berries, rhododendron, beargrass, camas, ceanothus, snowberry, rabbitbrush), draw 3 to 5 px clusters, not scattered singles.
3. Silhouette is the main lever. Most shrubs are one vanilla bush shape at scale 1.0 to 1.5, so every plant is a rounded blob. Tall species (oceanspray, snowberry, devil's club, bitterbrush, rhododendron 2 to 4 m) should be taller than wide; mounds (blackberry, manzanita, sagebrush) wider than tall.

---

## salal: minor fixes

Montage `reference/photos/plants/salal/salal-compare.jpg`. Photos: 01 bell flowers, 02 red and black berries with leaves, 03 leaf plus flowers, 04 flower close-up, 05 forest-floor thicket (Wind River), 06 flowers on leaf.

- Real: glossy, leathery, broad egg-shaped leaves with a pointed tip and fine teeth, 5 to 10 cm, dark `#34593C`; dense knee-to-head-high thickets in the Coast Range understory. Flowers are white-pink urn bells (`#E8E4E8` with pink stalks `#D04F80`) hanging in a one-sided raceme; berries dark purple-black `#2A1E34` (some pink-red unripe `#B83A3A` on stalks).
- Ours: leaf sprite is a scatter of 4 to 6 px dark leaves (good colour, mean `#4F4F4F` grey tinted dark), ripe berries `#291B39` (right), flowering `#E5D6D2` (right). In game the shrub is loose and light because most of the leaves are small and pointy; it does not read as a thick glossy mass.

Fixes, in priority order:
1. Make the leaves broader: 7 x 5 px ovals with a pointed tip, 3-tone (light midrib/top `#4A7A50`, body `#34593C`, dark lower edge `#1F3A26`), and 25% more of them, so the plant reads as a solid dark-green mound.
2. Raise the scale from 1.0 to about 1.3 (thickets of 1 to 2 m), keep the medium shape.
3. Berry: 3 px dark `#2A1E34` dots with one lighter highlight pixel `#5A4A6A`; blooms: 2 x 3 px white urn `#EEE8EC` with a pink pixel `#D05A8A` at the stalk.
4. Keep the evergreen season map (already).

## swordfern: needs fixes

Montage `swordfern/swordfern-compare.jpg`. Photos: 01 vase habit, 02 forest canyon with ferns, 03 sunlit rosette, 04 fiddlehead.

- Real: a tight vase/rosette of 8 to 15 arching lanceolate fronds 0.6 to 1.2 m long, each frond wide (about 1/6 of its length), with 40+ short toothed pinnae in a regular herringbone. Colour `#719958` in even light, deep `#3E6A34` in shade; the base is shaggy brown. Fiddleheads are golden-brown `#B8782C`.
- Ours: a single thin feathery stalk with narrow pinnae (a "fish-bone"), two lanes crossing; in game it is a tall skinny spike, not a clump. Sprite mean `#5B5B5B` (dark, tinted).

Fixes:
1. Biggest: replace the two crossing lanes by a splayed cross of 4 to 6 fronds (several lane sprites around the block) so it reads as a vase. Add 2 shorter outward-arching fronds at the base.
2. Make each frond fatter: pinnae 3 px long, 1 px gap, frond width 7 to 9 px at the middle, tapering at both ends (lanceolate), not parallel-sided.
3. Add brown base pixels `#6B4A2A` at the bottom 3 rows (shaggy stipe).
4. Keep the height at about 1.2 blocks (not 2).

## brackenfern: minor fixes

Montage `brackenfern/brackenfern-compare.jpg`. Photos: 02 green frond, 03 autumn orange (`#C47223`), 04 dead brown (`#AE7750`), 05 aspen stand with brown bracken carpet, 06 fiddleheads, 07 green frond on log (`#628346`). The microscope photo from the first search was removed.

- Real: single large triangular frond 0.5 to 1.5 m on a stiff stalk, coarse tripinnate (leaflets in distinct finger-like lobes), colour mid-green `#628346`; in autumn it turns bronze `#C47223` then pale brown `#AE7750` (carpets of tan under open pines/aspen).
- Ours: a bright, fine, lime feathery V-shape (mean `#929292`, bright), the same shape as vanilla eagle fern; the fronds are the right "fern" read but too light and fine. Autumn browning comes from the vanilla eagle-fern season map (good).

Fixes:
1. Darken the grey sprite by about 25% (mean `#6E6E6E`) so it tints `#628346`-like.
2. Make the pinnae coarser, 3 px lobes with a 1 px gap, in a broader (triangular) outline (wider at the base).
3. Check the season colour in the game: autumn target `#C47223` early, `#AE7750` late. If the eagle fern map yields yellow, swap to a custom bronze map.

## huckleberry (red huckleberry): minor fixes

Montage `huckleberry/huckleberry-compare.jpg`. Photos: 01 shrub habit with red berries, 02 winter twigs, 05 evergreen huckleberry (V. ovatum) habit, 06 V. ovatum black berries, 07 V. ovatum flowers, 08 red berries on a twig (V. parvifolium). Few good V. parvifolium photos exist on Commons; the evergreen ones are used for the known gap (see the species table).

- Real: an airy, upright shrub of green angular stems 1 to 3 m, small oval thin leaves 1 to 3 cm in a flat herringbone, light green `#70975D`; berries translucent red `#C8281E`, 8 mm, loose along the twigs; flowers small pink-white bells. Evergreen huckleberry: dark leathery leaves with glossy black berries `#1E1E2E` in a bunch, flowers pink-bronze bells.
- Ours: right leaf shape (small pointed ovals on thin stalks, mean `#838383`) and `#C7172D` berries; a low rounded tuft, scale 1.5.

Fixes:
1. Make the plant taller than wide: scale 1.7 in height (or a larger shape), green stems (the stem texture is grey-brown; use `#6E8A3E` for the young stems).
2. Berries are right; add a second tone (`#E04A3A` pale ripe highlight pixel).
3. Add the evergreen huckleberry as a separate shrub (dark `#2F4A2A` leaf, black `#1E1E2E` berries) when time allows; it is the commoner Coast Range plant.

## salmonberry: minor fixes

Montage `salmonberry/salmonberry-compare.jpg`. Photos: 01 ripe berry (`#BA1503` red form), 02 leaves, 03 leaves with magenta flowers, 04 flower on a bare cane in early spring.

- Real: 2 to 4 m thicket of thin golden-brown canes with a few prickles; trifoliate leaves, each leaflet doubly toothed and ribbed, bright mid-green `#3E7548`; magenta-pink flowers `#D6307E` on the bare canes in March to May; berries orange-gold to red (`#E8923A` to `#BA1503`).
- Ours: orange 2 px berries and magenta crosses right; leaves are 6 to 10 px dark, lumpy shapes (mean `#5E5E5E`), not clearly trifoliate or toothed; they read as moss.

Fixes:
1. Redraw the leaf as a 3-leaflet star: centre leaflet 6 x 4 px, two side leaflets 4 x 3 px, a serrated edge (alternate dark/light pixels on the rim), 3 tones (light `#6AA05A`, body `#3E7548`, dark `#26503A`). Slightly brighter overall, mean about `#7A7A7A`.
2. Draw the canes as visible light-brown stems (`#B88A4A`) with a few more of them than the current ones; scale 1.5 height.
3. Add a berry cluster: 3 px berry, 2 px lighter highlight.

## thimbleberry: minor fixes

Montage `thimbleberry/thimbleberry-compare.jpg`. Photos: 01 berries (pink unripe, one red `#B01D22`), 02 flowers with large leaves, 03 flowers and leaf, 04 berries on leaves.

- Real: a thornless shrub of 1 to 2.5 m; very large (10 to 20 cm), soft, fuzzy, maple-shaped leaves with 5 shallow lobes, pale grey-green `#A3BB88` lit, `#6A8A4E` shaded; white flowers 3 to 5 cm with a yellow centre; berries soft pale red `#B01D22`, flat and caplike.
- Ours: lobed leaves (the right idea) but the sprite is dark (mean `#686868`) and the lobes are sharp and star-like; flowering is white, ripe berries red dots (right).

Fixes:
1. Brighten the grey to about `#8E8E8E` mean; round the lobes (maple, not star); lighter midrib lines.
2. Make leaves bigger (10 to 12 px across) and fewer (6 to 8 per tile): it is the plant with large leaves.
3. Flower: a 5-petal 5 x 5 px white `#F2F0E8` with a yellow `#E8C83A` centre pixel; berry: 3 x 3 px `#B01D22`.

## blackberry: minor fixes

Montage `blackberry/blackberry-compare.jpg`. Photos: 01 pink-white flowers and buds, 02 five-leaflet leaves with red thorny canes, 03 flowers, 04 thicket habit (a mound over a fence-sized bush).

- Real (Himalayan blackberry, the one Oregonians know): huge arching, ribbed, red-thorned canes forming impenetrable mounds 2 to 3 m; leaves 3 to 5 pointed, toothed leaflets, dark-green on top, white underneath (`#4A7A3A` top); flowers white-pink; berries glossy black.
- Ours: vanilla blackberry sprite (mean `#8E9388`), a dense mass of leaf clusters on red canes; it reads as a blackberry in game. Berries `#180E20` (right), flower `#E8E2E5` (right).

Fixes:
1. Raise the scale a little (1.2 to 1.5) and use the wide large shape so it forms a mound.
2. Optional: a red-thorn pixel (`#A03030`) on the stem sprite; leaflets slightly bigger.

## oregongrape: minor fixes

Montage `oregongrape/oregongrape-compare.jpg`. Photos: 01 and 04 berries (dusty blue `#2B7197` against a green backdrop; the real hue is dull blue-grey with a bloom), 02 new foliage bronze (`#9F5929`), 03 flower buds in yellow clusters.

- Real: a low, spreading, evergreen shrub 0.5 to 1.5 m; holly-like pinnate leaves with 5 to 9 spiny leaflets, glossy dark green `#2F5A2F`, new growth bronze-red `#9F5929`, red-purple in winter; spring flowers yellow `#E8C020` in dense upright clusters; berries dusty blue `#3A5F8A` with a pale bloom.
- Ours: spiny compound leaves (good), yellow flowering `#E2CA2B` (right); ripe berries are `#374799` pure blue, too saturated and violet.

Fixes:
1. Change the berry colour to `#3C628C` with a 1 px `#9BB0C8` bloom highlight, and make the berries 3 px grape clusters.
2. Add a few bronze-red leaflets (`#9F5929`) to the leaf sprite for new growth (and winter) so it is not uniformly olive.
3. Plant is short: keep the small shape (matches the real height).

## oceanspray: needs fixes

Montage `oceanspray/oceanspray-compare.jpg`. Photos: 01 drooping plume, 02 autumn leaves (peach `#D09A72` to yellow-green), 03 plume, 04 night shot of the habit with several plumes.

- Real: 2 to 4 m arching shrub with 3 to 8 cm toothed, wedge-shaped leaves (dull green `#4F7A4A`); showy drooping pyramid panicles of tiny cream flowers `#EFE6CC`, 10 to 20 cm long, that dominate in June; they brown to tan `#B8A078` and persist. Autumn leaves turn peach-pink to yellow-orange (`#D09A72`).
- Ours: bloom is 2 x 5 px white-cream upright rectangles (`#F0EAD0`), scattered; leaves are small ovals with highlights; in game the flowers look like white matches stuck in a bush. The silhouette is a rounded mass, scale 1.4.

Fixes:
1. Draw each plume as a tapered teardrop 4 px wide at the top and 1 px at the point, 8 to 10 px long, hanging, with a 2-tone dither (`#F2EBD2` / `#D8CFA8`). Put the plumes at the ends of the branches, not scattered.
2. Leaf: wedge shape, toothed edge, 6 x 4 px; keep the mean.
3. A seasonal variant: tan `#B8A078` plumes late in the year (no bloom switch exists; drop this if no map allows it).
4. Silhouette: taller than wide, scale 1.6 in height with a narrow base.

## devilsclub: minor fixes

Montage `devilsclub/devilsclub-compare.jpg`. Photos: 01 green flower spike, 02 leaf (`#89BC66` lit), 03 habit under conifers, 04 red berry cluster (`#C41E1E` visual; crop sample was background).

- Real: a tangle of thick, spiny, gnarled stems 1 to 3 m, topped by huge (20 to 40 cm) maple-like leaves, light green `#5E9A3E` (shade `#4F8040`), with spines on the veins; flowers a greenish-white spike; fruit one dense conical cluster of bright red berries `#C41E1E` at the top of the plant.
- Ours: a lime-green mass of big spiny lobed leaves with scattered red 2 x 2 px squares (the "bloom" `#DB2B2B`); the leaf drawing is the best-read large leaf in the set; stem is pale `#828258`.

Fixes:
1. Berries: group into one 5 x 7 px conical cluster of 1 px `#C41E1E` dots and a few darker `#8E1414`, at the top of one stem, instead of 20 scattered squares.
2. Add 2 to 3 thick spiny stem pixels (`#7A6A4A`) in the stem sprite and keep the leaves large. Consider a slightly darker leaf (`#6D6D6D` is fine, check lime in July).

## rhododendron: minor fixes

Montage `rhododendron/rhododendron-compare.jpg`. Photos: 01 flowers with ferns, 02 shrub in forest, 03 truss close-up, 04 truss with leaves (`#668071`).

- Real (Pacific rhododendron): 2 to 6 m, whorled leathery oblong leaves 8 to 15 cm, dark blue-green `#668071` top (undersides pale); flowers in a large truss of 10 to 20 funnel flowers, pink to magenta `#E88EB7` with brown speckles; flowers are about 4 cm.
- Ours: large dark-green oval leaves (mean `#254724`, good), blooms `#E27DB5` 2 x 2 px (right hue) scattered singly; in game the pink squares look like confetti. Shape scale 1.5.

Fixes:
1. Make the bloom a truss: a 5 x 4 px ball of pink (`#E88EB7`, `#D2639B`, lighter `#F6C0D8` top) at the branch ends, 3 to 5 per tile, not 20 single pixels.
2. Leaf: slightly longer (9 x 4 px) and with a pale midrib.
3. Height: taller than wide (scale 1.8 high, narrower).

## snowberry: minor fixes

Montage `snowberry/snowberry-compare.jpg`. Photos: 01 white berries (`#CCCFC2` median, real `#F0F0E8`), 02 leaves (`#41652F`), 03 pink flower buds and flowers, 04 berries in winter on bare twigs.

- Real: a 1 to 2 m thicket of thin arching twigs; rounded, thin, blue-green leaves 2 to 4 cm, dull `#41652F`; small pink bells in summer; white waxy berries 1 cm in tight clusters, which persist after leaf fall (distinctive, an Oregonian identifies it by them).
- Ours: round, small dark leaves (mean `#686868`) in a tuft; white bloom `#F0F0ED` is right; in game the bush is yellow-lime and not distinguishable from any other small-leaved shrub; berries are single pixels.

Fixes:
1. Berries: 3 x 3 px white `#F2F2EA` with a 1 px grey shade `#C4C8BC`, in clusters of 3 to 4 at the twig ends. This is the one-glance identifier.
2. Leaves: slightly bigger (5 x 5 px rounded with a notch) and 15% darker for a blue-green tint; twigs thin and arching (stem sprite is good).
3. Scale 1.0 to 1.3 high.

## scotchbroom: minor fixes

Montage `scotchbroom/scotchbroom-compare.jpg`. Photos: 01 flowering mound on heath, 02 trifoliate leaves, 03 pea flower (`#F2D01A` yellow), 04 black seed pods.

- Real: dense green 5-angled twigs, 1 to 3 m, tiny trifoliate leaves; in May the whole shrub is a mass of bright yellow `#F2D01A` pea flowers, so the plant reads yellow; later it is green with black pods.
- Ours: green twig fans (`#446D35`) and 2 to 3 px yellow `#EED212` flowers; in game it reads as a green grass clump with some yellow. Vertical twig lanes, no flower mass.

Fixes:
1. Increase the flower density at least 2x and make the flowers 3 x 3 px pea shapes (2 px yellow, 1 px darker `#C8A010` base) along the twigs.
2. Taller (scale 1.8) and vertical, with a few arching twigs; add tiny 2 px trifoliate leaves.
3. Add a "pods" variant later (black `#2A2420` 4 x 1 px).

## ceanothus: minor fixes

Montage `ceanothus/ceanothus-compare.jpg`. Photos: 01 snowbrush flowers with leaves, 05 snowbrush on rock, 06 C. integerrimus white-cream plume, 07 blue blossom (C. thyrsiflorus, blue `#8F9AD8`), 08 cream flowers. The first search returned a line drawing and a macro; both removed.

- Real (Ceanothus velutinus, snowbrush, most likely in the mix): an evergreen spreading shrub 1 to 3 m; leaves oval, glossy and dark `#2F5A2A`, 3 clear veins, sticky; flowers dense cream-white `#EDE6C8` panicles 5 to 10 cm that cover the bush in June. Blue-flowered coastal species are the same plant family.
- Ours: dark glossy leaves (mean `#264328`, right) and white 2 x 2 px blooms `#ECECEF` scattered; in game it reads as a dark bush with white spots; the cream panicle is missing.

Fixes:
1. Bloom: bunch into a 5 x 5 px cream-white panicle `#EDE6C8` (mixed `#F6F1DC` and `#D4CBA6` pixels) at branch tips; 4 to 6 per tile.
2. Leaf: a little rounder and 3-vein pale line `#4A7A50`.
3. Keep the evergreen season map; scale 1.3 is fine.

## manzanita: needs fixes

Montage `manzanita/manzanita-compare.jpg`. Photos: 01 flowers and leaves, 03 flowers and leaves (the rust-leaf photo 02 is a disease close-up; rejected).

- Real: a bush or small tree 1 to 3 m; very crooked smooth mahogany-red bark `#853928` (ours matches), stiff leaves round-oval 3 to 5 cm, blue-grey to dark green `#3F6B45`, glossy; pink-white urn flowers `#E8C8D8` in drooping clusters in spring; berries small and red-brown.
- Ours: bright lime-green round leaves (mean `#4B6E39` baked, but they appear `#6A9A58` in the sprite and light in game); flowers `#EDE0E0` almost white; the leaves look like a mint or aspen bush, not manzanita.

Fixes:
1. Darken and bluen the leaf: base `#3F6B45`, lit highlight `#5A8A62`, 1 px darker lower edge `#2A4A30`. This is the main fix (the plant should look blue-green and glossy, not lime).
2. Flower: 2 x 3 px urn (`#E9C6D6` top, `#F4E4EC` bottom), hanging in clusters of 4 to 5 at branch tips.
3. Branching: wider spread (rounded mound 1.5 wide) and let the red stems show through (the bark sprite is good).

## sagebrush: minor fixes

Montage `sagebrush/sagebrush-compare.jpg`. Photos: 01 mixed habit with tan stalks (`#8E9B86` leaf, `#B89A64` dry stalks), 02 leaf macro (silvery, wedge with 3 lobes), 04 steppe, 05 habit, 06 Oregon steppe along the Warner Highway.

- Real: a 0.5 to 2 m rounded grey-green shrub, dense, with wedge-shaped three-toothed leaves covered in silvery hairs: sage grey `#8E9B86` (lit `#A8B4A0`); old plants have shaggy bark; flower stalks tan `#B89A64`, narrow wands in autumn.
- Ours: grey-mint triangular chips (baked, mean `#57655A` in the sprite, but lit in game pale mint `#A8C0A8`); the silhouette is airy and the shading is flickery. No flower stalks (bloom sprite is empty).

Fixes:
1. Keep the hue (grey-green `#8A9886`), but remove blown-out highlights (max `#C0D0BC`) and make the mass denser (fewer gaps).
2. Add a bloom sprite: thin tan wands `#B89A64`, 1 px wide, 6 to 8 px tall above the foliage (they give the steppe its brown-grey texture in autumn).
3. Shape: a broad mound wider than tall.

## rabbitbrush: needs fixes

Montage `rabbitbrush/rabbitbrush-compare.jpg`. Photos: 01 habit (grey bush on red soil), 02 flowers (gold `#E8B800`), 03 flowers with silver foliage (`#9BA89A`), 04 roadside flowering.

- Real: a 0.5 to 2 m bush of thin, upright, grey-green to near-white woolly stems with narrow leaves (`#9BA89A` to `#8F9A8E`), crowned in Aug to Oct with dense golden-yellow `#E8B800` flower heads in flat clusters. The plant reads silver with gold.
- Ours: a pale yellow-green mass (leaf `#93A173` mean, lit it is `#C0D090`), with `#E7CE25` flower dots; in game it looks like a pale yellow-lime tuft; the grey tone is gone.

Fixes:
1. Change the leaf colour to silver-grey-green `#8F9A8E` (lit `#A8B4A8`), thin vertical strokes (1 px wide).
2. Flowers: 3 x 3 px gold `#E8B800` with a lighter top pixel `#F6D44A`, at the stem tips; density about double.
3. Stems: pale `#B8B49A`; shape upright, scale 1.2 high.

## bitterbrush: minor fixes

Montage `bitterbrush/bitterbrush-compare.jpg`. Photos: 01 habit (tall narrow, flowering wands, ponderosa forest), 02 leaves (`#5D6D3F`, three-lobed wedge, grey underside), 03 flowers (pale cream-yellow `#F2E8A0`), 04 flowering twig.

- Real: a 1 to 3 m upright shrub, stiff grey-brown branches, small three-lobed wedge leaves `#5D6D3F` with grey underside, scattered cream-yellow 5-petal flowers `#F2E8A0` along the twigs in spring.
- Ours: dark olive wedge chips and pale-yellow dashes (`#E7E07C`) look right; the habit is a low scruffy tuft; the leaves are slightly sparse and dark.

Fixes:
1. Taller and narrower (scale 1.4 high) with more upright branches.
2. Flower: 2 x 2 px `#F2E8A0` with a 1 px orange centre `#E8A840`; keep the density.
3. Leaf a little lighter, `#6A7A4A`, with grey-white underside pixels.

## beargrass: needs fixes

Montage `beargrass/beargrass-compare.jpg`. Photos: 01 single plant on rock, 02 meadow of flowering plants (Mt Hood area), 03 flower ball close-up (`#DDE0AB` on green), 04 flowers in meadow.

- Real: a dense tussock of tough wiry grass-like leaves 0.3 to 0.8 m, dark green `#33402C` (the tuft is dark and fine-textured); every 5 to 7 years a stout stalk 1 to 1.5 m rises with a compact white-cream globe of flowers (`#F4F0DC`, 8 to 12 cm, round to pear-shaped, not a spike).
- Ours: a lighter, broader-bladed tuft (`#839860` mean) with a tall stalk topped by a tapered cream column (a spire), and the same in every block; in game it looks like a pampas/yucca spire.

Fixes:
1. Make the flower a rounded dome: 6 x 6 px ball, `#F4F0DC` with `#D8D4A8` shading and 1 px light dots at the edge (fuzzy), on a thin stalk. Spire shape to be removed.
2. Make the tuft denser, thinner and darker: 1 px-wide curved blades in `#33402C` and `#4A5E3C`, 25 to 30 blades radiating, height about 0.6 block.
3. Two variants if the block system allows (`flowering` and non-flowering tuft): most plants in the real world do not flower.

## trillium: good

Montage `trillium/trillium-compare.jpg`. Photos: 01 white flower on leaves, 02 habit (small plant on a forest floor), 03 flower close-up with yellow stamens, 04 habit on moss.

- Real: three broad pointed leaves in a whorl (`#486323`, mottled in some), a stalk with three white petals `#F2F0EC` fading to pink-purple with age, yellow stamens `#E8B820`.
- Ours: a large white three-petal flower over a whorl of three leaves; instantly recognisable, readable in game. Sprite white `#E2E4D7`, leaves tinted `#7F7F7F` mean.

Minor polish (optional):
1. Make leaves 15% broader and darker (`#486323` target).
2. Add the `trillium-aged` pink version in the world as a rare state (the texture exists).
3. The flower is a little large; keep it for readability.

## camas: needs fixes

Montage `camas/camas-compare.jpg`. Photos: 01 habit on a coastal meadow, 03 violet-blue spike (`#6A4FA8`), 04 single blue flower (`#4A5CC0`), 05 pale blue raceme, 06 clump at a pond. The engraving (07) was rejected.

- Real: grass-like basal leaves 20 to 50 cm (`#5A7F40`) and a 30 to 80 cm leafless stem carrying a raceme of 10 to 30 star-shaped flowers, deep blue-violet `#5B5FB8`, opening from the bottom up; fields of blue in May in the Willamette Valley.
- Ours: 6 to 8 scattered 1 to 2 px blue dots near the ground (petal sprite mean `#6765A1`), plus a short grass clump; in game it is a few blue specks in the grass.

Fixes:
1. Draw a vertical raceme: a thin green stem `#5A7F40` rising 12 to 14 px with 5 to 7 star flowers of 3 px (`#5B5FB8` with a lighter pixel `#8A8EE0` and a yellow centre `#E8D060`) alternating left and right; tip buds `#3A3F8A`.
2. The stem sprite is grey (not tinted); make it green and 2 px thick.
3. Height 0.7 to 0.9 block (the vanilla bluebell shape is shorter; use a taller shape or `scale` 1.5).

## oxalis (redwood sorrel): needs fixes

Montage `oxalis/oxalis-compare.jpg`. Photos: 01 white flower among leaves, 02 leaf with dew (`#9DBD82`), 03 pink flower (`#D1C1D2` with yellow centre), 04 white flower. `oxalis-leaves.png` is an empty sprite; everything is in `oxalis-flowers.png`.

- Real: a carpet of clover-like leaves: three broad heart-shaped leaflets (obcordate, each 2 to 4 cm) joined at the centre, soft pale green `#9DBD82` on an upright petiole, dark `#4A7A3A` in shade; single 5-petal flowers white to pale lilac `#D1C1D2` with darker veins, 2 to 3 cm, on a stalk above the leaves.
- Ours: a dark-green bush of small spiky 3-px leaflets (mean `#496C37`) with white 1 px flower dots; in game it is a green fern-or-clover sprig; the white dots read as sparkles.

Fixes:
1. Redraw the leaf as three 4 x 4 px heart-shaped leaflets (notched at the top) on a 2 px stalk, repeated 5 to 6 times, 3-tone (`#B2D098`, `#7FA860`, `#4A7A3A`).
2. Flower: 3 x 3 px white-lilac `#E8DCE8` with a yellow centre pixel, on a thin stalk above the leaves, 2 to 3 per tile.
3. The plant is low; keep the flat patch shape.

## bunchgrass: good

Montage `bunchgrass/bunchgrass-compare.jpg`. Photos: 01 panicle (oat-like, blurred), 04 wheatgrass spikes, 05 bluebunch wheatgrass clump on rock, 06 Idaho fescue clump, 07 Artemisia on dry soil (not a grass; rejected for grass detail but good for landscape), 08 close-up of blades.

- Real: Idaho fescue and bluebunch wheatgrass: clumps 0.3 to 0.9 m of fine blades, blue-green `#6E8254` (grey-green `#8A9A7A` for wheatgrass), with straw seed spikes `#C8B070` in summer.
- Ours: three heights (short, medium, tall) of blue-green blades (`#647C65` mean) with tan seed heads; in game a pale bluish clump. It reads as bunchgrass and matches the set.

Optional polish: slightly more yellow `#7A8A5C` tint on the short one (dry sites), and a straw `#C8B070` seasonal state in late summer.

## cheatgrass: minor fixes

Montage `cheatgrass/cheatgrass-compare.jpg`. Photos: 01 plant with drooping panicle, 02 drooping panicle (silvery in the sun), 04 red-brown infestation (`#A06A60`), 05 slope in spring, 06 stem macro (rejected).

- Real: a 20 to 60 cm annual with soft, hairy, drooping panicles; green blades `#7FA060` in spring, panicles purple-red `#A06A60` in May-June, and turning straw-tan `#C8B070` by July (whole hillsides go straw to pale pink-brown).
- Ours: olive blades `#7F784B` under pinkish heads; the short block is a flat strip of lime blades with pink points. The June stage is right; it never goes straw.

Fixes:
1. Drooping panicles: heads should bend over at the tip (2 px tail to one side), and be 2 to 3 px wide, not straight points.
2. If the plant is baked (no season map), shift the blade colour toward straw-olive `#A08C50` so that it reads as dry in the July and August shots (the earlier showcase is July).
3. Slightly denser (more blades per tile).

---

## Priority order for the asset owner

1. swordfern (silhouette, the most common forest plant), beargrass and camas (wrong shape), oceanspray and rabbitbrush (wrong silhouette and colour).
2. manzanita colour, oxalis leaf shape, devil's club and rhododendron clusters, snowberry berries.
3. Thickness and scale of the berry shrubs (salal, huckleberry, salmonberry, thimbleberry, blackberry) and leaf-sprite brightness (cross-cutting fix 1).
4. Small polish items for scotchbroom, ceanothus, sagebrush, bitterbrush, bracken, cheatgrass, oregongrape berry hue.
