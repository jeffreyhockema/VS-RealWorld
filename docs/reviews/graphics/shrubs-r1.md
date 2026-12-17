# Shrubs family, graphics push r1

Family: grasses (grass.json, every stage), ferns, shrubs (shrub.json), fruiting bushes (fruitingbush.json), English ivy, knotweed,
desert plants (desertplant.json), and two stand-in replacements: cholla (was vanilla silver torch cactus) and the alpine heathers
(was vanilla European heather).

Sheets (made by tools/assets/understory/plantrender.py, which renders any plant block with its real shape, scale, alternates and
tint; one row per asset: ours side and 3/4 | nearest vanilla at the same scale and light | first photo in reference/photos/plants/<id>):
- before: reference/photos/graphics/shrubs/r1/before/_sheet01-07.png (rows also as <code>.png)
- after:  reference/photos/graphics/shrubs/r1/after/_sheet01-07.png (sheet07: desert plants, cholla, heathers)
- after2 (batch 3, desert box models, smaller large shrubs): reference/photos/graphics/shrubs/r1/after2/_sheet01-07.png

## Found
- **Vanilla error near the zoo** (`BEBehaviorFruitingBushMesh.ensureMeshExists` line 175, NullReferenceException): a young
  fruiting bush is drawn with vanilla's tinted `1patch-cross` (youngShape), and the mesh behaviour writes the block's resolved
  climate and season maps into every tinted face. Salal, evergreen huckleberry, Oregon grape and toyon ("baked" types) had no block
  maps, so their young bushes threw and were not drawn. Fixed: every type has both maps (the grown baked shapes have no tinted faces,
  so nothing else changes).
- Fruiting bushes and shrubs were drawn at 1.1-1.95x vanilla's berry bush shape, with drawn leaf tiles covering 0.18-0.19 of the
  tile (vanilla blueberry 0.08): texels twice vanilla's, leaves read as big plates, bushes overflowed their block.
  The pass 2-5 fixes in docs/vegetation/reviews/style-understory-r1.md (salal 1.4, berrybush-medium shapes at 1.0 ...) are not in
  the generator any more; the current state is what the sheets show.
- Desert plants (prickly pear, ocotillo, yucca, agave) are flat cross sprites beside vanilla's box-model cacti: weakest silhouettes.
- Large-shape shrubs (rhododendron, scotchbroom, devil's club, Sitka alder, oceanspray, ceanothus) still fill 2+ blocks; scotchbroom's
  broom strokes and devil's club's red cones are oversized.
- Grasses, bracken, sword fern: vanilla pixels and shapes already; read as vanilla.

## Changed (commits bc05ee6, and the r1 batch 2 commit)
- make_blocktypes.py: colour maps on every fruiting bush type (crash fix); scales 1.0-1.4 (salal 1.25, red huckleberry 1.4,
  salmonberry/blackberry 1.15, thimbleberry 1.1, Oregon grape 1.2, mountain huckleberry 1.05; rhododendron 1.35, scotchbroom 1.4,
  devil's club 1.5, bitterbrush/chamise 1.2, buckwheat 1.15), size order kept.
- make_textures.py: drawn bush leaves at 0.7 of their size, 1.25x as many (`LEAF_SIZE`, `LEAF_COUNT`; thread and broom strokes unchanged),
  for fruiting bushes and shrubs, Oregon, Washington and P2 alike.
- New make_cholla_heather.py:
  - `realworldassets:cholla`: box model (16-29 boxes, 3 variants; vanilla silver torch 21-35): dark trunk of old black spines,
    3-4 arms of tilted short joints plus one upright, a fallen joint or two at the foot; 32 px texture, yellow-green body under dense
    pale silver-straw spines, joint rings. BlockPlantDamageOnTouch like the silver torch. The cholla patch places it.
  - `realworldassets:heather-pink` (Phyllodoce) / `heather-white` (Cassiope) on vanilla heather's shape, baked like vanilla's heather
    (stems in the petal tile, tinted tile transparent): needle-leaved stems with rosy urn-bell clusters / braided cord stems with single
    nodding white bells on red stalks. The heather patch places one species a patch. Placement rules otherwise unchanged.
  - zoo.json, lang, make_showcase updated; validate.py OK; plant-integration.yaml has no reference to either.

## Self-scores (1-5, offline; weakest first)
Lines: Silhouette, Palette, Value, Pixel, Identity, Model craft, In context (not yet in game: scored from renders).

| Asset | Sil | Pal | Val | Pix | Id | Craft | Evidence |
|---|---|---|---|---|---|---|---|
| prickly pear, ocotillo, yucca, agave | 2 | 4 | 3 | 3 | 3 | 2 | flat cross sprites beside vanilla's box cacti; next round: box/plane models |
| scotchbroom, devil's club | 2 | 3 | 3 | 2 | 3 | 3 | broom strokes and red cones oversized, overflow the block |
| rhododendron, sitkaalder, oceanspray, ceanothus | 3 | 4 | 3 | 3 | 3 | 3 | large shape still 2 blocks wide, dense |
| cholla (new) | 4 | 3 | 3 | 4 | 4 | 3 | teddy-bear silhouette reads; crown joints cube-like, spines a touch pale/yellow |
| Oregon grape, salmonberry | 3 | 4 | 3 | 3 | 3 | 4 | holly / trifoliate sprites still the biggest leaves |
| heather pink / white (new) | 4 | 4 | 3 | 4 | 4 | 4 | vanilla heather's shape and density; bells read; white stems a bit regular |
| salal, huckleberry, evergreen huckleberry, thimbleberry, mountain huckleberry, blackberry | 4 | 4 | 3 | 4 | 4 | 4 | now vanilla-scaled berry bushes; huckleberry is vanilla's own leaves |
| desert/steppe shrubs (sagebrush, bursage, stiffsage, saltbush, creosote ...) | 4 | 4 | 3 | 4 | 4 | 4 | right grey-greens; creosote's yellow flowers saturated |
| English ivy, knotweed | 4 | 4 | 4 | 4 | 4 | 4 | vanilla shapes (3-face patch, bamboo) with our tiles |
| grasses (7 types, all stages), bracken, sword fern, lady fern | 4 | 4 | 4 | 5 | 4 | 5 | vanilla blades / fern pixels and shapes |

## In game
Scenario tools/clientrig/scenarios/shrubs-gfx.yaml (make_showcase.py, SHOWCASE_ONLY=gfx-): vanilla beside ours for berries, heathers,
cholla, large shrubs; one close-up each. Out dir reference/photos/graphics/shrubs/r1/rig/ (queued; see the checkpoint report).
Also check its client-main.log for `ensureMeshExists` (freshly placed bushes are young: the crash fix).

## Next
1. Desert plants as box/plane models (prickly pear pads as thin boxes; agave and yucca rosettes of angled blade planes; ocotillo canes).
2. Large-shape shrubs: scale and sprite size; scotchbroom strokes and devil's club cones smaller.
3. Cholla: longer, more cylindrical joints, a little less yellow; Oregon grape/salmonberry leaf sprites smaller.
4. stylecheck shrub weakest (buckwheat, rabbitbrush, scotchbroom bloom tiles, vd 24-26): calmer bloom colours.

## Batch 3 (coordinator verdict: desert plants first, in vanilla's cactus idiom); commit 85e9e50
Coordinator offline grades: heather-pink 4.5, heather-white 4, grasses/ferns/ivy/knotweed 4+; cholla 3, prickly pear 2, yucca 2,
agave 2.5, ocotillo 3.
- New tools/assets/understory/make_desert3d.py (replaces the cholla part of make_cholla_heather.py and make_p2's sprites): body boxes
  with 32 px textures at vanilla's density, one-sided crossed "spine" planes (shade off, like vanilla's barrel cactus spikes; a plane
  with both faces z-fights and shows its mirror through the gaps), anchors for yaw-then-lean (VS applies an element's X rotation after
  its Y rotation, so both on one element lean every leaf the same way).
  - cholla: 4-6 arms of 1-3 joints, each joint 1.9-2.4 thick and 5-7 long inside two spine planes, dark dead trunk joint, fallen joints;
    olive body under silver spines (less yellow). About 1-1.3 blocks.
  - prickly pear: 4-5 base pads (three stacked 1-unit boxes each, narrow-wide-narrow) leaning out of the clump, 0-2 child pads on
    their top edges at angles, pale areoles, magenta flowers and red-purple fruit.
  - Mojave yucca: 1.4-1.9 block trunk (one head, or two leaning heads), two tiers of hanging dead-leaf skirt planes, 20-26 dagger
    box leaves in a golden-angle rosette, upright inside, spreading outside.
  - agave: 14-18 blue-grey leaves of three tapering boxes (curving out, dark teeth on the margins, dark tip), golden-angle rosette.
  - ocotillo: 10-14 whips of two crossed-plane segments, 2-2.6 blocks, grey cane, small leaves, a short red flower spike at each tip.
  - desertplant.json is JSON drawtype now (codes, patches and placement unchanged); no new colour maps (baked textures).
- Large shrubs 1.0-1.25 (rhododendron 1.15, scotchbroom 1.15, devil's club 1.25, Sitka alder 1.0, oceanspray 1.0, ceanothus 1.1);
  scotchbroom broom strokes 0.75; devil's club cones at most 2 a tile, 4x8 px (were 3 of 6x9), duller red; Oregon grape holly
  0.42 x 26, salmonberry trifoliate 0.48 x 48; yellow blooms (rabbitbrush, scotchbroom, creosote, brittlebush) and buckwheat calmer.

| Asset (offline, batch 3) | Sil | Pal | Val | Pix | Id | Craft | Evidence |
|---|---|---|---|---|---|---|---|
| ocotillo | 4 | 4 | 4 | 4 | 4 | 4 | tall vase of thin whips, red tips; planes like vanilla's tallgrass |
| cholla | 4 | 4 | 3 | 4 | 4 | 4 | jointed arms with fuzzy spine outline, dark base; joints still a little stubby |
| Mojave yucca | 4 | 4 | 3 | 4 | 4 | 3 | trunk, skirt and rosette read; leaves lighter green than real |
| prickly pear | 3.5 | 4 | 3 | 4 | 4 | 4 | pad clump at angles; pads rectangular-ish |
| agave | 3.5 | 4 | 3 | 4 | 4 | 3 | rosette of tapering leaves; small (0.4 block) |

## In game, run 20261213-002804-21487-shrubs-gfx (batch 3 included)
Exit 0, 376/376 steps, 12 min. client-main.log: 0 `ensureMeshExists`, no exceptions (the fruiting-bush crash fix holds; freshly
placed wild bushes are young and build their mesh from youngShape). Shots: reference/photos/graphics/shrubs/r1/rig/20261213-002804-21487-shrubs-gfx/
(g-gfx-desert, g-gfx-cholla, g-gfx-berries, g-gfx-heather, g-gfx-shrubs, c-*.png).
- cholla: reads well (fuzzy silver jointed arms beside vanilla's silver torch). agave: good. prickly pear: reads, small.
- Mojave yucca: reads; leaves too wide and pale. ocotillo: too dark and dense (grey-green whisk), red tips blocky.
- heather: white good; pink too dark magenta-purple. Berries: sit with vanilla's blueberry/cranberry.
- scotchbroom: yellow blooms still read as blocks; rhododendron: pink trusses are big plates.

## Batch 4 (fixes from the in-game run)
- ocotillo: cane #948e76-#bab69c (was #6a6452-#929078), leaves every 6 px (was 4) with fewer doubles, red panicle 5 px and sparser.
- Mojave yucca: live leaves darker olive (#3e5a2c-#6e8a50), dagger leaves 0.7 wide (were 0.9).
- pink mountain-heather: bells #b04a74/#c86890/#dc8eac, pedicel #8a4060 (rosy pink like Phyllodoce, not magenta-purple).
- scotchbroom: pea flowers 2x2 with a keel pixel (were 3x3 blocks), keep 0.6 (was 0.9).
- rhododendron: truss a 5x5 floret ball with gaps (was a solid 7x7 plate), keep 0.16 (was 0.1) so the bush still flowers.
Offline sheets: reference/photos/graphics/shrubs/r1/after3/_sheet01.png, after3b/_sheet01.png (rhododendron).

## Batch 5 (coordinator verdict on checkpoint 2)
- prickly pear (was the furthest behind; pads read as dark cubes): pads are thin flat ovals, five stacked slices 0.75 thick (2 px at
  the texture's density); 4-6 base pads leaning 22-50 degrees out of the clump, one or two levels of pads on their rims turned
  -70..70 and leaning away from the middle, so the clump is wider than tall, about 1-1.3 blocks. Lighter blue-green (#527c60-#7eaa84),
  sparse areoles on a staggered grid, light pad edges (no dark slab sides), magenta fruit and yellow flowers on the upper rims.
- cholla: the two fallen joints (read as logs) are gone; a dark woody trunk 8-10 tall with two drooping dead joints, 5-7 arms of
  silver-gold joints from its top: 1.2-1.5 blocks. Spines a touch warmer (silver-gold).
- agave: leaves 11-14 long, 2.6-3.2 wide (were 7.5-10 x 2.2-2.8), inner leaves more upright: about 0.75 block tall, 1.2 wide.
- sagebrush (white fuzz in game): a value step down (#7a8876, hi 1.0), 110 leaf clumps at 1.05 (were 140 at 0.9), half the wands.
- make_showcase.py (additive): desert and cholla rows stand on game:sand-sandstone (the whole row); SHOWCASE_TP moves the stage,
  SHOWCASE_PLACES adds real-place shots (3 m and 10 m, three headings), SHOWCASE_WORLD writes the world-settings header.
  New tools/clientrig/scenarios/shrubs-gfx-desert.yaml: the desert world (33.7,-116.2, 80 km), the Cholla Cactus Garden and
  Borrego first, then every gfx- row on a stage in the Pinto Basin (33.95,-115.75). shrubs-gfx.yaml regenerated (sand rows).
Offline: reference/photos/graphics/shrubs/r1/after4/_sheet01.png, after4b/_sheet01.png (agave).

## In game, run 20261213-010813-33583-shrubs-gfx (batch 5; desert world 33.7,-116.2 80 km; stage on sand in the Pinto Basin)
Exit 0, 467/467 steps, 16 min; client-main.log 0 `ensureMeshExists`, no exceptions. Shots: reference/photos/graphics/shrubs/r1/rig2/20261213-010813-33583-shrubs-gfx/
- Cholla Cactus Garden (place0-*): worldgen cholla stands read as teddy-bear cholla, dark trunks under silver-gold arms, at 3 m and
  from 10 m up. Borrego (place1-*) is a bare playa (no plants in view): a poor pick, drop it next time.
- prickly pear: thin oval pads read as Opuntia; still small (about 0.8 block) and dark teal in game (batch 6 below).
- cholla: no logs any more; 1.3-1.5 blocks; trunk very dark. agave: bigger, good. ocotillo: light grey whips, small red tips, good.
- yucca: darker narrower leaves, good. sagebrush: calmer blue-grey, no longer white fuzz.
- shrub row: rhododendron florets small and pink, good; scotchbroom peas smaller; devil's club red cones still blocky (next).
- pink heather: rosy now, a shade mauve; fine. The soil strips left by earlier rows show in the desert close-ups (cosmetic).

## Batch 6 (offline only, not yet seen in game)
- prickly pear: pads 6-7.5 x 7.5-9.5, base pads lean 15-38 (were 22-50), more pad-on-pad, a step lighter (#5a8868-#88b48e):
  about 1.1 blocks tall and wider than tall. Sheet: reference/photos/graphics/shrubs/r1/after5/_sheet01.png.

## Batch 7 (coordinator verdict on checkpoint 3: target 4.5 on every line for each desert plant)
- Mojave yucca: 42-52 leaves a head (were 20-26): a quarter short (4.5-6.5) near-upright inner leaves, then rising, spreading,
  and a lowest quarter pointing down and out from 2.6 below the crown, so the head is a dense spiky sphere, not an umbrella;
  leaves olive at vanilla saturation (#56602e-#868e56). Shaggy skirt trunk unchanged.
- prickly pear: warmer, toward yellow-green (#62885a-#90b282); batch 6 size kept.
- cholla: dead skin (trunk and drooping dead joints) a step lighter (#4a443a-#6c6252, spines #8a8474/#a09a88); dead joints 4.5-5.5
  long, 2.0 thick, 50-70 degrees out, so they show.
- devil's club: berry cones 3 x 7 px with gaps (were 4 x 8 solid): blocky red blobs in game.
- make_showcase.py: desert close-ups re-lay the sand floor first (other rows' soil strips showed behind them). shrubs-gfx-desert.yaml:
  second place Joshua Tree's Lost Horse Valley (34.03,-116.17) instead of the Borrego playa.
Offline: reference/photos/graphics/shrubs/r1/after6/_sheet01.png.

## In game, run 20261213-024351-52797-shrubs-gfx-desert (batch 7)
Exit 0, 539/539 steps, 17 min; client-main.log 0 `ensureMeshExists`, 0 exceptions. Shots: reference/photos/graphics/shrubs/r1/rig3/20261213-024351-52797-shrubs-gfx-desert/
/rw column: Cholla Garden ca_cholla_garden, Lost Horse Valley ca_joshua_tree_woodland, the Pinto Basin stage barren.
- Joshua Tree (place1-*): Joshua trees, cholla, creosote and bursage on yellow-green ground (the ground is the world's soil, not
  sand); our cholla reads at every distance; 10 m views (place1-high-*) show the mixed desert scrub. Cholla Garden as before.
- Mojave yucca: dense spiky head now, olive-green; still a little green in sun, and the skirt is thin.
- prickly pear: warmer green, upright clump about 1 block in g-gfx-desert; the close-up variant leans low (0.8 block).
- cholla: trunk grey-brown now, no longer a hole at distance; dead joints visible at close range.
- devil's club: cones are small red clusters, no longer blobs. ocotillo, agave unchanged (good).

| Desert plant (in game, batch 7) | Sil | Pal | Val | Pix | Id | Craft | In context |
|---|---|---|---|---|---|---|---|
| ocotillo | 4.5 | 4.5 | 4.5 | 4 | 4.5 | 4.5 | 4 |
| cholla | 4.5 | 4.5 | 4.5 | 4 | 4.5 | 4.5 | 4.5 |
| agave | 4 | 4.5 | 4 | 4 | 4.5 | 4 | 4 |
| Mojave yucca | 4.5 | 4 | 4 | 4 | 4.5 | 4 | 4 |
| prickly pear | 4 | 4 | 4 | 4 | 4.5 | 4 | 4 |

## Batch 8 (coordinator verdict on checkpoint 4: ocotillo, cholla accepted; desert scrub at Joshua Tree)
Grades before (c-creosote, place1-*): creosote 3 (yellow-olive leaf blobs, no stems, big yellow flowers), bursage 3 (pale per-pixel
noise, too tall), blackbrush 3 (the grey-green foreground mass at Lost Horse with pale cream specks: its blooms).
- creosote: dark olive (#4e5a2a), 90 small leaves at 0.75 (open, airy), grey stems fattened so they show, flowers keep 0.14.
- bursage: wedge leaf clumps (95 at 1.0, calm 0.4) instead of toothed noise; scale 0.8 (a low rounded mound); still pale.
- blackbrush: blooms #c4b878 at keep 0.04 (were #e6da8e at 0.08), 110 leaves at 1.0, calm 0.45.
- Mojave yucca: leaves yellow-olive with blue-green lights; skirt in three fuller tiers to 22 below the crown.
- prickly pear: base lean 10-28 (every variant upright), pad-on-pad on two of three base pads.
- agave: darker margins, lighter middle; leaf bases 1.6 thick.
- shrubs-gfx-desert.yaml: stage in the Cholla Garden (33.92,-115.935), so the rows have desert scrub behind them.
Offline: reference/photos/graphics/shrubs/r1/after7/_sheet01.png.

## In game, run 20261213-044025-4907-shrubs-gfx-desert (batch 8)
Exit 0, 650/650 steps, 19 min; client-main.log 0 `ensureMeshExists`, 0 exceptions. Shots: reference/photos/graphics/shrubs/r1/rig4/20261213-044025-4907-shrubs-gfx-desert/
/rw column: stage 33.92,-115.935 desert_scrub (scrub behind the rows), Cholla Garden, Lost Horse Valley ca_joshua_tree_woodland.
The run drifted into dusk: the close-ups of the later groups (c-creosote, c-bursage, c-blackbrush, c-brittlebush, the heathers,
berries) are dark; the group shots and the desert close-ups are in sun. Fixed in the scenario (time reset per group).
- Mojave yucca (c-desertplant-mojaveyucca): dense spiky olive head, skirt down the trunk: 4.5.
- prickly pear (c-desertplant-pricklypear): upright clump about 1 block, pads, fruit and flowers on rims: 4.5.
- agave: blue-grey with darker margins, reads well close; small at distance: 4.
- cholla, ocotillo: as accepted.
- desert scrub row (g-gfx-desertscrub, sun): creosote open, dark olive with grey stems and yellow flowers (4.5); bursage a low pale
  mound (4); brittlebush grey with yellow heads (4).
- Lost Horse foreground (place1-low-120): still the grey-green mass with sparse pale specks. It is blackbrush (the only shrub there
  with pale dot blooms); batch 8 halved its specks but its dense leaf cover is the problem (3.5).

## Batch 9 (offline)
- blackbrush: sparse small dark leaves (70 at 0.85, #565e4a), dark fattened branch frame, blooms at keep 0.02, scale 0.85: a low,
  dark, intricately branched shrub instead of a grey-green mass.
- make_showcase.py: /time set 11:00 before each group and each group's close-ups.

## Batch 10 (coordinator verdict on checkpoint 5: yucca 4, prickly pear 4, desert scrub pixel line)
- Mojave yucca: 95-115 leaves a head (0.6 of that on two-headed plants), each a narrow stiff dagger: a 0.55 base box and a
  0.32 tip box with the lighter, yellower tip pixels; a fifth short inner leaves, most angled up and out, only a tenth pointing
  down; leaves yellow-olive (#646a34-#80864a); skirt tiers every 5.5 units from the crown to the ground (continuous). 322 elements
  for one head, 386 for two.
- prickly pear: 3-4 base pads, each with chained pads off its side rims (two or three levels), leaning 35-58 outward, some turned
  square to the parent; the chain's summed lean stays within 70 degrees (it curled into rings otherwise). Wider than tall.
- agave: leaves 12.5-15.5 x 2.8-3.4 (a size step).
- texel density (desert scrub): smaller, more leaves at vanilla density (creosote 130 at 0.55, bursage 240 at 0.62, brittlebush
  170 at 0.52, blackbrush 90 at 0.62); shape scales bursage 0.6 (a low compact mound), brittlebush 0.95, creosote 1.0.
- brittlebush flowers: new bloom style stalkhead (a 2x2 head on a bare 1 px stalk 4-6 px above the leaf site), so the heads stand
  over the grey dome instead of sitting in it as flat 3x3 squares.
Offline: reference/photos/graphics/shrubs/r1/after8/_sheet01.png. In game: rig5 (request 18966, built from the tree when it runs).

## In game, rig5 run 20261213-063415-18966-shrubs-gfx-desert (batches 9-10)
Exit 0, 662/662 steps, 20 min; client-main.log 0 `ensureMeshExists`, 0 exceptions; every close-up in late-morning sun. Shots: reference/photos/graphics/shrubs/r1/rig5/20261213-063415-18966-shrubs-gfx-desert/
- Mojave yucca (c-desertplant-mojaveyucca): a dense rosette of narrow dagger leaves, skirt continuous to the ground: 4.5 (hue reads
  a little darker green in game than offline).
- prickly pear (c-desertplant-pricklypear): spreads wider than tall by chained pads, fruit on the rims: 4.5.
- agave (c-desertplant-agave): bigger, blue-grey with dark margins and teeth: 4.5.
- desert scrub (g-gfx-desertscrub): leaves at vanilla's size. creosote 4 (dark olive, grey stems show; a little dense), bursage 4.5
  (low pale compact mound), brittlebush 4 (grey dome; the stalked heads read but are small), blackbrush 4 (dark, branchy).
- Lost Horse (place1-low-120): the mass is blackbrush (its leaves and frame changed with batches 9-10, sparser and browner); the pale
  specks were still its blooms. Patch density (a hedge of them) is placement, unchanged.

## Batch 11 (offline)
- blackbrush: no bloom tiles at all.

## Batch 12 (coordinator: checkpoint 6 accepted; last polish)
- creosote: 62 leaves (was 130): open, the grey stems show through.
- brittlebush: stalked heads 3x3 daisies with an orange heart (were 2x2), still on bare stalks over the dome.
- Mojave yucca: leaves a touch more yellow-olive (#6c6c32-#888846).
- blackbrush: no bloom specks (batch 11); its patch thinned to 3 a patch (was 8, var 5 to 2) in rw-blockpatches/understory.json,
  our own patch file: the Lost Horse hedge becomes single shrubs with ground between. Species and climate rules unchanged.

## In game, rig6 run 20261213-083519-32877-shrubs-gfx-desert (batch 12)
Exit 0, 662/662 steps, 20 min; client-main.log 0 `ensureMeshExists`, 0 exceptions. Shots: reference/photos/graphics/shrubs/r1/rig6/20261213-083519-32877-shrubs-gfx-desert/
- creosote (c-creosote): open, grey stems through sparse dark olive leaves, small yellow flowers: 4.5.
- brittlebush (c-brittlebush): grey dome with yellow daisy heads standing over it on stalks: 4.5.
- Mojave yucca (c-desertplant-mojaveyucca): dense dagger rosette, olive, continuous skirt: 4.5.
- blackbrush (c-blackbrush; place1-low-120): no specks; at Lost Horse the hedge is gone, single dark shrubs with bare ground
  between them: 4.5. In context (place1-*): Joshua trees, cholla, yucca, blackbrush and grasses spaced as desert scrub: 4.5.
- Unchanged and accepted: prickly pear, agave, cholla, ocotillo, bursage (4.5).

## Round 2 batch 1 (offline; commit b49ffc4)
- Scotch broom upright: its own shape broom1-baked (make_blocktypes.py `broom_shape()`, from large1-baked: first-level planes
  stood at 68°, deeper planes flattened toward the stem). Texture: dense dark-green switches, pea flowers along them in
  #d8b82c (bright, not neon), keep 0.75. Size 0.8.
- Desert pixel pass against vanilla's barrel cactus (32 px textures, textureWidth 16: 2 px a unit): every face of the yucca,
  cholla, prickly pear, agave and ocotillo boxes now has a uv the size of the face (texcheck: 0 stretched faces). Yucca trunk
  split into segments of at most 16 units; yucca leaf base and tip boxes cut to their tile; cholla trunk in two boxes; fruit
  and flowers uv per face.

## Roster (round 2 start, 2026-12-13): every family asset and its latest in-game grade
"never" = not seen in game since the push began. Grades from rig1-rig6 (r1); rows on sand in the desert world for rig2-rig6,
so the PNW and steppe plants there were lit and tinted for the desert. Round 2 grades each in its home biome (scenarios
shrubs-pnw, shrubs-greatbasin, shrubs-chaparral beside vanilla blueberry, raspberry, blackberry, deer fern and tall grass).

| Group | Asset | Latest in-game grade | Run |
|---|---|---|---|
| desert | cholla | 4.5 | rig6 |
| desert | prickly pear, Mojave yucca, agave, ocotillo | 4.5 | rig6 |
| desert | creosote, bursage, brittlebush, blackbrush | 4.5 | rig6 |
| PNW berries | salal, huckleberry, Oregon grape, salmonberry, thimbleberry | 4 | rig2 (desert world) |
| PNW berries | evergreen huckleberry, mountain huckleberry, blackberry, elderberry, serviceberry | never | |
| PNW shrubs | rhododendron, devil's club | 4 | rig2 |
| PNW shrubs | Scotch broom | 3.5 (upright rework b49ffc4 not yet seen) | rig6 |
| PNW shrubs | oceanspray, snowberry, Sitka alder | never | |
| PNW floor | heather pink, heather white | 4 | rig2 |
| PNW floor | sword fern, bracken, lady fern, English ivy, knotweed | never | |
| steppe | sagebrush | 4 | rig2 |
| steppe | bitterbrush, rabbitbrush, saltbush, wild rose, ninebark | never | |
| chaparral | manzanita, ceanothus, chamise, toyon, coyote brush, California sagebrush | never | |
| chaparral | sage, stiff sage, buckwheat, wild grape | never | |
| grasses | bunchgrass, cheatgrass, beachgrass, wild oats, reed canarygrass, pampas grass, arundo (veryshort, short, medium, tall, eaten) | never | |

Order of work (worst first): the PNW run first (Scotch broom at 3.5 plus 16 never-graded assets), then the Great Basin run,
then chaparral.

## In game, r2 rig1 run 20261213-101820-41729-shrubs-pnw (world centred 44.4,-123.6): not gradable
Exit 0, 441/441 steps. Moving the world centre moved the seeded trees, so the usual stage (44.3815 -123.5955) was under a canopy
with leaves at camera height and deep shade. Every row and close-up was taken through leaves. The PNW scenario now uses the
default rig world, where that stage has been clear in many runs.

## In game, r2 rig2 run 20261213-114637-55207-shrubs-pnw (default rig world; batch 2 broom)
Exit 0, 440/440 steps, 12 min; client-main.log 0 `ensureMeshExists`; the only exceptions are equid shape loads (another agent's).
Shots: reference/photos/graphics/shrubs/r2/rig2/20261213-114637-55207-shrubs-pnw/ (close-ups c-*, rows g-pnw-*, bottomland place0-*).
- Scotch broom: upright switches, yellow peas along them, from one base: 4 (plane seams at the base; more and brighter flowers
  wanted). Batch 3 below.
- English ivy: a dark ball standing a block high, not a carpet: 2.5. Batch 3: its own low-mat shape.
- ocean spray: plumes read as flat cream blotches: 3. snowberry: berries read as white paper scraps: 3. Batch 3.
- rhododendron 4 (pink trusses), devil's club 4, Sitka alder 4 (plain green mass, fine beside vanilla).
- berries beside vanilla blueberry and raspberry: blackberry 4.5; salal, evergreen huckleberry, huckleberry 4; mountain
  huckleberry, Oregon grape, salmonberry, thimbleberry, elderberry, serviceberry 3.5 (larger and more ragged than vanilla, with
  lone leaves out of the silhouette; pale stage marks read as pink-tan flecks).
- floor: bracken 4.5, sword fern 4, lady fern 4, knotweed 4 (bamboo form, round leaf clusters), heather pink and white 4.
- grasses: bunchgrass tall/short, beachgrass tall, reed canarygrass tall/medium 4 (vanilla blades, own tints).
- In context (place0, bottomland): ferns, cattails and grasses under alder and maple read as a PNW floor: 4.5.

## Batch 3 (commit f886e6d8)
- English ivy: its own shape (make_p2.py `ivy_shape`): four leaf layers lying almost flat 0.2-2.6 units up, turned and shifted.
  Tiles drawn on 48 px and cropped, with a ragged round edge, so a block reads as a patch of carpet.
- ocean spray: new bloom style `spray` (drooping 3 px panicles with gaps), keep 0.32. snowberry: new style `berries2` (2x2
  berries with a light and a shaded pixel, gaps), keep 0.2. Both new styles are additive in make_textures.blooms().
- Scotch broom: pea keep 0.05 in #e0bf2a; planes spread ±4 units at the base and ±12° in yaw (no X seam).

## Batch 5 (coordinator: the PNW row read as one even hedge; commit 9b452c2a)
Real height ranges at vanilla's texel size (shape scales stay at or near 1). The heights are from an offline lineup beside
vanilla blueberry, which counts as 1 block.
- New two-tier tall shrub shape (make_blocktypes.py `tall_shape`: large1 plus its own planes one block up, turned 45°). Each
  upper copy sits in its own layer, so "Stem/*" and "Leaves/*" still select it. Used by salmonberry (about 2), elderberry
  (2.4), serviceberry (2.25) and ocean spray (2.3).
- Salal and Oregon grape: small shape, leaves held low in the tile (top 34), about 0.9. Evergreen huckleberry: top 24, about 1.3.
  Thimbleberry: large shape, about 1.5.
- Devil's club: scale 1.05. Its big leaves are held at the top of the bush (leafdraw `bot` option, additive) over the spiny
  canes, about 1.6.

## In game, r2 rig3 run 20261213-131242-61581-shrubs-greatbasin (world 42.3,-120.3 r80; batches 3-5)
Exit 0, 305/305 steps, 10 min, 0 `ensureMeshExists`. Stage and place are sagebrush_steppe. Shots:
reference/photos/graphics/shrubs/r2/rig3/20261213-131242-61581-shrubs-greatbasin/
- sagebrush 4: silver-grey, open. In context (place0-*), the worldgen sagebrush sea reads as steppe: 4. A touch pale in the
  steppe sun.
- wild rose 4 (pink flowers, red canes). bitterbrush 3.5 (washed-out pale grey-green, splayed). rabbitbrush 3 (whitish, gold
  blocks clumped on top). saltbush 3.5 (sparse pale speckle). ninebark 3 (white blotches).
- grasses: bunchgrass tall/medium/eaten 4 beside vanilla tall grass; cheatgrass short 4. Cheatgrass medium and tall are
  skipVariants by design (a short annual): the row's codes were wrong, not the assets.
- Confirm row: English ivy reads as a low ivy patch, 4.5. ocean spray on the tall shape (about 2.5), panicles read as cream
  flecks, 4. snowberry 4 (small berry clusters). Scotch broom 4: upright switches, peas a pale lemon in strong sun.

## Batch 6 (commit 5fd452af)
- bitterbrush: #66784e, top 20, small #e2c858 dots (keep 0.16). rabbitbrush: #879474, gold heads placed along the drawn
  threads (bloomsites leaves). saltbush: clumped wedge leaves, calm 0.5. ninebark: domed truss florets #e2dccc.
- Scotch broom: peas #e6b81a. ocean spray: leaves held lower (top 22), fewer lone leaves above the tall shape.

## Batch 7 (commit da409913)
- English ivy (coordinator: a uniform dark blob at close-up distance): the top layer's tile adds five lighter three-lobed 7 px
  leaves with a darker rim, pale midrib and side veins (baked with hi 1.75 for the headroom), and the patch outline trails
  1-2 px dark tendrils.
- sagebrush (coordinator: the palest thing on screen in the steppe sun): #6b7a64, about 11% darker and a hair greener;
  stylecheck shrub vd about 12, in band.
- Chaparral pre-fixes from the offline sheet: manzanita shows summer fruit (#a2522e dots) instead of the spring urns (a
  pink-white band), with greyer leaves; chamise taller and denser (thread 1.5) with small cured tan `spray` panicles;
  buckwheat keep 0.22.

## In game, r2 rig4 run 20261213-143157-1128-shrubs-chaparral (world 37.85,-121.95 r60; batches 4-7)
Exit 0, 496/496 steps, 14 min, 0 `ensureMeshExists`. The stage is ca_live_oak_woodland, the place chaparral. Shots:
reference/photos/graphics/shrubs/r2/rig4/20261213-143157-1128-shrubs-chaparral/
- Heights (g-chap-pnwfix, g-chap-pnwfix2): salal and Oregon grape low; evergreen huckleberry mid; thimbleberry about 1.3;
  salmonberry, elderberry, serviceberry and ocean spray tall; devil's club broad with big leaves on top. All 4; no even hedge
  any more.
- Scotch broom 4.5 (dense upright switches, saturated yellow peas). sagebrush 4.5 (silvery, not white). English ivy 4.
- bitterbrush 4, ninebark 4, rabbitbrush 3.5 (pale), saltbush 3.5.
- chaparral: manzanita 4, chamise 4, toyon 4, California sagebrush 4, buckwheat 4; ceanothus 3.5 (white flecks), coyote
  brush 3 (white blotches), sage 3.5 and stiff sage 3.5 (noisy grey sprays), wild grape 3.5 (blobby yellow-green).
- grasses: wild oats tall/medium 4, arundo 4, pampas 3.5 (whitish blades).
- In context (place0): dense shrub cover under oaks, 4; the camera was partly inside a bush.

## Batch 8 (commit 745470ef)
- ceanothus and coyote brush: no flowers (spring and fall bloomers; in July they are plain green).
- sage: #7a8a70, calm 0.4, 56 leaves, fewer wands. stiff sage: #728068, calm 0.4, wedge 0.6 x 80.
- rabbitbrush #78866a, saltbush #7c8670. wild grape: maple5 tone 132, scale 0.55, 32 leaves. pampas grass blades #6a7e4c.
- Confirm scenario tools/clientrig/scenarios/shrubs-r2confirm.yaml (run 6059).

## Batch 9 (coordinator: sagebrush 4, needs fine texture; commit 2ddc23b2)
- Big sagebrush: new leafdraw kind sagetuft (tufts of 6-9 tiny three-tipped leaves, 70 per tile) cut to a ragged dome wider
  than tall, over a visible gnarled grey-brown woody base. New dense1 shape (medium1 doubled, turned 45 degrees).
- Run 6059 got an extra row, r2c-sage (three sagebrush massed beside vanilla blueberry). Scenario commit 73f64ef1.

## In game, r2 rig5 run 20261213-152204-6059-shrubs-r2confirm (chaparral world; batches 8-9)
Exit 0, 269/269 steps, 8 min. Coordinator grades from the full-res shots:
- sagebrush 4.25: solid dome, right silhouette; too cyan or blue-grey, and the crossed-plane X shows through the dome.
- sage 4.25: needs a little more core shade.
- cheatgrass short and very short 4.25: needs a slightly denser tuft.
- ceanothus 4: rangy, with a stray low leaf blob.
- wild grape 3.75: small generic ovals; needs lobed leaves, a looser sprawl and tendrils.
- rabbitbrush 3.5: the close-up was in fog; the square heads look pasted on.
- saltbush 3.5 and stiff sage 3.5: pixel confetti, flat pale value.
- coyote brush 3.5: too bright, sparse, with floating edge leaves.
- pampas tall 3: one flat leaning sheet with stick-on plumes.

## Batch 10 (coordinator rig5 verdict: the confetti treatment first, then pampas and coyote brush; commit 57e2b837)
- New massify() in make_textures, the confetti fix. It applies to rabbitbrush, saltbush, stiff sage, sage (shading only),
  sagebrush, coyote brush and ceanothus. Each leaf plane is:
  - clipped to a ragged ellipse;
  - filled with 3-6 px leaf clumps to about 60% opaque;
  - stripped of bits under 6 px;
  - shaded in three value steps (0.62, 0.8, 1.0), darker toward the centre and bottom;
  - given lit tips (x1.28) on the upper and outer edge.

  Leaf luminance std is now 26-29, like vanilla blueberry's 28; ours was 8-13. stylecheck: 0 numbers outside the band.
- Rabbitbrush: a rounded mass. Flowers are irregular 2-4 px clumps only at the top edge (bloom style tipclump). Scale 1.0.
- Saltbush and stiff sage: move to the dense shape (the small shape's near-flat planes showed as streaks) at 0.9 and 0.85.
- Sagebrush: #727a5e, grey-olive instead of cyan, on a new thick1 shape (medium1 plus copies at 30 and 60 degrees).
- Coyote brush: #4a5c34, dense dark olive tiny leaves, cover 0.62, on the dense shape at 1.1.
- Ceanothus: clipped to its mass, mid-mass filled (cover 0.42), on the dense shape at 1.1.
- Wild grape: leafdraw kind grape, hand-set 6-7 px lobed palmate leaves. Some have a 1 px tendril curl. 18 leaves for a
  looser sprawl.
- Pampas medium and tall: the new shape shapes/block/plant/grass/pampas.json has:
  - six blade planes leaning 22-34 degrees outward, a fountain;
  - three upright plume planes (plume.png: cream #dcd2b4 plumes, 3-5 px wide, on bare stalks at staggered heights).

  grass.json sets drawtype, shape and textures per type; short pampas stays a cross. The blade tiles no longer carry heads.
- Cheatgrass: the tuft is vanilla's blades plus a mirrored, shifted copy.
- Scenario shrubs-r2confirm2 (chaparral world) pins a clear sky at the start and before every close-up
  (make_showcase SHOWCASE_CLEAR=1). It has four rows: r2d-scrub, r2d-chap, r2d-grass, and r2d-sage (three sagebrush).
- Offline renders: reference/photos/graphics/shrubs/r2/offline/b10.

## In game, r2 rig6 run 20261213-162221-12069-shrubs-r2confirm2 (chaparral world, clear sky pinned; batch 10)
Exit 0, 313/313 steps, 8 min, 0 `ensureMeshExists`. Coordinator grades: the confetti is fixed and the scrub reads as solid
plants. Two new problems: the scrub sits near white, and the four steppe shrubs all look like the same silver ball. A
vertical seam runs down each bush.
- sagebrush 4.25; rabbitbrush 4, saltbush 4, stiff sage 4 (up from 3.5).
- coyote brush 4 (too pale, too blue-green).
- pampas tall 3.75: the fountain base works; the plumes are small, grey and dim; the blades read dark teal.
- wild grape 3.75: the leaves still read as small ovals.

## Batch 11 (coordinator rig6 verdict; commit 3983911f)
- Value: baked colours about 25% darker (texture mass lum about 90, core about 50, tips about 105); tips x1.2; core step 0.56.
- Signatures:
  - big sagebrush: #545f56 (blue cast), the widest ragged dome (box 29 x 19, ragged 0.16, scale 1.05), grey twiggy trunk under it;
  - rabbitbrush: #536244, upright (box 20 x 22 high on the tile, not clipped, so the thread wand stems show below), yellow tip buds;
  - saltbush: #6e705c, the palest, yellow-grey, compact (21 x 19, cover 0.68), a few tan berries2 fruit clusters;
  - stiff sagebrush: #566248, a low cushion (22 x 14), stiff tan flower spikes up from its top edge (bloom style edgewand).

  Stiff sagebrush is *Artemisia rigida* (VEGETATION.md), not a Salvia. Its late-summer flowers are small yellowish heads
  on spikes, so no lavender.
- Seam: massify(seam=2.5). Within 2.5 px of the centre column, 70% of the pixels are dropped and the rest darkened x0.7.
- Coyote brush #404a28 (about 20% darker, warmer).
- Pampas:
  - blades: draw_fountain, 40-50 arching blades that leave the base at an angle and bend outward, #8e9e72, plane lean 8-16;
  - plumes: plume.png is 32x80, three or four cream #f0e8d2 plumes 7-9 x 24-30 px on stalks; plume planes 4-44 high.
- Wild grape: GRAPE sprites at 9-11 px, three pointed lobes with open sinuses and a petiole notch; 12 leaves per tile.
- Offline: reference/photos/graphics/shrubs/r2/offline/b11. Rig run 17238 (same scenario, rig7).

## In game, r2 rig7 run 20261213-171447-17238-shrubs-r2confirm2 (batch 11)
Exit 0, 313/313 steps, 8 min. Coordinator: rabbitbrush ACCEPTED at 4.5 (upright grey-green vase, yellow tips). The crossed-plane
X still shows on saltbush, ceanothus, the sagebrush hedge and stiff sage, and cuts a notch at the top of coyote brush.
- sagebrush 4.25, stiff sage 4.25, coyote brush 4.25, wild grape 4.25, cheatgrass 4.25.
- saltbush 3.75 (a pale cotton ball), ceanothus 4 (a dark ball with an X).
- pampas 3.75: the plumes read as flat grey paddles; the blades as dark teal.

## Batch 12 (coordinator rig7 verdict; commit 9c8f3369)
- Seam, structurally: a new scrub1 shape (make_blocktypes scrub_shape) for sagebrush, saltbush, stiff sage, coyote brush and
  ceanothus. The X was the medium shape's +/-35 degree tilted planes seen edge-on.
  - five near-upright planes at yaws 0/37/71/112/149, tilt within 9 degrees, each 1-3 units off the centre;
  - three inner 15x15 quads that show the tile core (uv 8-24 x 14-30).

  massify: seam thinning at 50% and only inside the mass (no top notch); the box can be a union of ellipses (bumps).
- Saltbush: a scruffy mound wider than tall with an uneven top, #62644f, silver tips, and pinkish-tan #c49c84 fruit bracts
  on about 10% of the top-edge tips.
- Ceanothus: bumps, pale-blue #a4b8e0 clusters on the top edge, blueberry stems. The flowers are the coordinator's
  signature; ceanothus is mostly a spring bloomer, so July is late for them.
- Coyote brush: bumps on the outline. Sagebrush: #5a5f54, warmer.
- Pampas:
  - plumes: creamy #e8dfc8, tapering and feathery, with a ragged edge, darker streaks, pinkish-buff pixels, heights spread
    1-22, and plume planes leaning 10-20 degrees outward;
  - blades: #9cb276;
  - grass.json vertexFlagsByType: the pampas JSON types drop the block-level wind flags (the likely cause of the dark render).
- Wild grape: a leaf counter-tint (x1.04/0.95/1.12), about 10% less saturated once the climate tint lands. The stem tiles get
  1-2 dark-purple grape clusters and 2-3 tendrils past the outline (make_p2 grape_extras).
- Cheatgrass: the second blade copy 3 px lower; drooping tips on the lower blades too.
- Offline: reference/photos/graphics/shrubs/r2/offline/b12. Rig run 21214 (rig8).

## In game, r2 rig8 run 20261213-180629-21214-shrubs-r2confirm2 (batch 12): my read, waiting on the coordinator's grades
Exit 0, 313/313 steps, 9 min, 0 `ensureMeshExists`.
- The diagonal X is gone on every scrub1 species. What is left is one faint vertical line at the bush centre (an upright
  plane seen edge-on), weaker than the X.
- The sagebrush hedge reads as a silvery stand with grey trunks under it. Saltbush is a scruffy grey mound with
  pinkish-tan bracts. Coyote brush is a dark olive mound with bumps.
- Ceanothus: the pale-blue clusters render near white (#a4b8e0 is too light); they want #7a90c8.
- Pampas: the vertexFlagsByType fix worked, and the plumes and blades now take their texture colours. They overshoot: the
  plumes are paper-white and the blades pale mint. Next step: plumes about #d4c8ac, blades about #7e9264.
- Wild grape: lobed leaves and faint clusters; still the most saturated green in the row.

## Roster (round 2 end): latest grades
| Asset | Grade | Run |
|---|---|---|
| rabbitbrush (rig7), ceanothus (rig8) | 4.5 accepted | rig7, rig8 |
| Scotch broom | open (my 4.5 was not the coordinator's; close shot in rig9) | rig4 |
| blackberry, bracken | 4.5 | rig2 |
| sagebrush, stiff sage, coyote brush, wild grape, cheatgrass | 4.25 | rig7 (batch 12 in rig8, not yet graded) |
| saltbush 3.75, ceanothus 4, pampas 3.75 | | rig7 (batch 12 in rig8, not yet graded) |
| sage, California sagebrush, manzanita, chamise, toyon, buckwheat, bitterbrush, ninebark, wild rose | 4-4.25 | rig4-rig5 |
| PNW berries and shrubs (salal ... ocean spray), heights row, English ivy, ferns, knotweed, heathers, grasses | 4 | rig2-rig4 |
| desert plants (cholla, prickly pear, yucca, agave, ocotillo, creosote, bursage, brittlebush, blackbrush) | 4.5 | r1 rig6 |

## Coordinator verdict on rig8 (run 21214)
- Ceanothus ACCEPTED at 4.5: the white clusters read as buckbrush, so its colours stay as rendered.
- The X is fixed. One thin vertical centre line remains on the singles: a full-height plane seen edge-on through the axis.
- sagebrush, coyote brush, stiff sage: 4.25, the line only.
- saltbush 4: a small pale ball, bracts unread.
- sage 4: all spikes.
- wild grape 4.25: the clusters barely show.
- pampas 4.25: stark white plumes, pale mint blades.
- cheatgrass 4.25: needs height variation.
- Scotch broom was never accepted by the coordinator, so it is open and needs a close shot. The stiff sage spikes stay tan.

## Batch 13 (commit 111a6b58)
- banded1 shape (scrub_shape banded=True) for sagebrush, coyote brush, stiff sage, saltbush and sage:
  - every big scrub plane is cut into three stacked bands on whole texel rows (rows 43 and 22), each with its own yaw (+-14)
    and anchor (2-4 units apart);
  - the inner quads sit 2-4 units off the axis.

  Ceanothus stays on scrub1, unchanged. Offline, the bands leave a few 1 px dashes at the rim where a band's edge row
  sticks out.
- saltbush: #585a46, the main ellipse 30.5 wide (was 26), 2x2 bract clusters #c88e78 on 15% of the top-edge tips (tip2x2).
- sage: a lower mass (box 25 x 16 at 48, cover 0.58), lavender edgewand spikes rising from its top.
- wild grape: 2-3 clusters, 3x4 px #3a3a6a/#262444 with a #8e8cba highlight, hanging from leaf pixels with air below, at the outer edge.
- pampas: plumes #d4c8ac, streaks x0.74, pointed tips; blades #7e9264.
- cheatgrass: 40% of the blades cut 2-7 px shorter; drooping tips down to 9 px below the top.
- Scenario: r2d-broom adds Scotch broom (and ceanothus) close shots. Offline: reference/photos/graphics/shrubs/r2/offline/b13. Rig run 24782 (rig9).

## Coordinator verdict on rig9 (run 24782)
- ACCEPTED at 4.5: Scotch broom and coyote brush. With ceanothus and rabbitbrush, that makes 4 shrubs accepted.
- The centre line remains on sagebrush, saltbush, sage and stiff sage. Rule: no quad may contain the vertical centre axis.
  Use 4-6 shorter quads (60-70% of the height), each offset 2-4 px, at varied yaws. Nothing may hang below the foliage.
- The sagebrush row merges into one flat-topped hedge: vary the height, round the crown, taper the ends.
- saltbush 4.25: a pancake, so lift the middle into a low dome.
- sage 4.25 and stiff sage 4.25: the line only.
- wild grape 4.25: the clusters read as 1 px dots. Wanted: 4-6 clusters of 2x3 to 3x4 px, #3a3a6a with a #5a5a9a highlight.
- pampas 4.25:
  - plumes near-white; wanted base #c8b898, shadow #a89878, highlight #ddd0b4, with a darker core;
  - blades pale mint; shift toward olive #7e9264.
- cheatgrass 4.25: the cross X shows. Use three small tufts, offset so none passes through the centre.

## Batch 14
- cards1 shape (card_shape) for sagebrush, saltbush, sage and stiff sage. Coyote brush stays on banded1.
  - Six cards at about 70% of the bush height: three low ones show the tile's lower 70%, three high ones its upper 70%.
  - Yaws are about 15/40/70/100/125/160, plus or minus 6.
  - Each card is pushed 2.5-4 units off the axis along its own normal, slid up to 2 units sideways, and tilted at most 3 degrees.
  - Three core quads sit 2-3.5 units off the axis along their normals.
- A new mass option, stemclip: stem pixels survive only within 2 px of the leaf mass, so nothing hangs under the bush.
- sagebrush:
  - smaller round crown: main ellipse (31.5,43,22,19), side bumps at 19 and 44, top bump at 28, leaves drawn down to row 61;
  - SCALE_VARY gives per-alternate scales of 0.82-1.1 x 1.1, so neighbours differ in height.
- saltbush: a central lift ellipse (31.5,41,16,10), making it a low dome.
- wild grape: 4-6 solid clusters, 5 px wide and 6 deep (20 px each), #3a3a6a with #5a5a9a highlights and a #2a2a50 underside.
- pampas textures are pre-darkened for the measured in-game brightening of the JSON planes (about x1.22 for plumes, x1.45 for blades):
  - plume base #a4967b, with x1.10 highlight, x0.84 shadow and a x0.8 core column;
  - blades #556a44, tips #8a8a64.
- cheatgrass short and very short: a JSON tufts shape. It has three half-width planes, 11.3 units wide showing 8 of the 16 uv,
  at yaws about 20/80/140. Each is pushed 2-3 units along its normal and slid 2-3.5 units sideways, with no block vertex flags.
  Risk: the JSON lighting may brighten it like pampas.
- Offline: reference/photos/graphics/shrubs/r2/offline/b14. validate OK, stylecheck shrub 0 outside the band.
- Rig run 28905 (rig10), 348 steps, all passed.

## Coordinator verdict on rig10 (run 28905)
- Wild grape ACCEPTED at 4.5. Accepted so far: ceanothus, rabbitbrush, Scotch broom, coyote brush and wild grape.
- Centre streak: still a vertical band on sagebrush, saltbush, sage and stiff sage, running down to the ground. In the row
  shot the bushes read as curtains. The coordinator suspected a painted stem column and suggested coyote brush's geometry.
- Sagebrush row: better, separate mounds with varied heights.
- Pampas 4.25: plumes near-white, leaves pale mint. The coordinator suspected a texture that isn't in use, or climate tint.
- Cheatgrass 4.25: still reads as two crossed cards.

## Batch 15: findings
- Stem textures: the stem tiles are vanilla blueberry's stems, near-identical for all six species, coyote brush and
  rabbitbrush included. None has a central column: the fullest column is x=23, with 6-8 px above the bottom 20%.
- Coyote brush geometry: it uses banded1. In rig9, banded1 showed the same line on these four species.
- Where the streak comes from: zoomed in at full resolution, it is a card seen nearly edge-on. Its 30 units of dense foliage
  are squeezed into a few pixels, so the dark-core and lit-tip steps stack into a striped band. Coyote brush has the same
  bands in the 8-yaw offline render. Its leaves are dark (mean L 51, against 65-89 for the grey species), so the bands hardly show.
- Pampas: the texture is in use. From rig9 to rig10 the render followed the texture change: plumes went from (234,224,190) to
  (220,201,166), blades from (129,140,98) to (108,123,80). No climate tint applies: climateColorMapByType covers only bunchgrass and
  wild oats. The blades measure olive, a little darker than #7e9264. They read mint next to the saturated yellow-olive ground.

## Batch 15: changes
- cards1: each card's top leans 10-15 degrees away from the axis (rotationX, sign from its normal offset). An edge-on card is
  now a slanted stroke fanning out from the base, not a vertical band.
- A new mass option, stembase=0.2: stem pixels stay only in the bottom 20% of the tile, as base twigs (applied to all four species).
- 8-yaw offline check (every 45 degrees, pitch -10, tools: scratch yaw8.py on plantrender.panel): no vertical band on any of
  the four in any view.
- Pampas:
  - plumes #94876f, 10% darker again;
  - blades #6a7b46, warmer and yellower, so they read olive against the yellow ground;
  - tips #94906a.
- Cheatgrass tufts:
  - three 8-unit tufts (5.66 of the 16 uv), centred on a ring of radius 5 at 120 degrees apart, so no two touch and none
    reaches the axis;
  - make_p2.cheat_tufts cuts each slice of the short and very short tiles to a dome (full height in the middle, about a quarter at the sides).
- Offline: reference/photos/graphics/shrubs/r2/offline/b15 (yaw-*.png). validate OK, stylecheck shrub 0 outside the band.
- Rig run 39001 (rig11), requeued by the coordinator after the 2-lane failure of 32003. 348 steps, all passed; shotcheck reports
  "no plate" on every shot (the old scenario has no plates); grade/ crops are against rig10.

## Coordinator verdict on rig11 (run 39001)
- The leaning cards fixed the centre streak on every single plant.
- Saltbush and stiff sage ACCEPTED at 4.5; leave them alone. Seven shrubs are now accepted.
- Sagebrush 4.25. The row reads as a hedge wall: flat aligned tops, curtain sides, chalk-white. Wanted: size variants of about
  0.6/0.85/1.1, gnarled trunks in the bottom 20-25% with sky between them, and a step darker.
- Sage 4.25: a stray arm on the left and loose bits at the lower right.
- Pampas 3.5: "pixel-identical to rig10". The coordinator asked for a magenta test.
- Cheatgrass 3.5: still flat cards. Wanted: 4-6 thin cards leaning out 15-25 degrees, nodding panicles, straw-tan with a purple-red cast.

## Batch 16
- Pampas: the run is not pixel-identical. 563k of 2.07M pixels differ between rig10 and rig11 c-pampastall.
  - Renders across three runs (plant pixels):
    | | plume | blade (mean) |
    |---|---|---|
    | rig9 | (234,224,190) | (141,151,108) |
    | rig10 | (218,199,163) | (96,112,71) |
    | rig11 | (201,184,151) | (118,129,76) |
  - Each step follows that run's texture change, so the textures do render.
  - assetcheck resolves pampas through grass.json, and no shape textures block overrides it (pampas.json uses #north/#south/#plume).
  - No colour map applies: climate and season maps cover only bunchgrass and wild oats.
  - No magenta run was spent; the coordinator can still ask for one.
  - Changes: blades #4f5d3d (darker, greyer olive), tips #7a7858, plumes #857a64 (10% darker again).
- Sagebrush:
  - SCALE_VARY now really applies. Batch 14 had put it in fruitingbush(), so rig10 and rig11 sagebrush were all 1.1.
    Alternates are now 0.605/0.847/1.1/0.682/0.99/0.77.
  - Leaves are a step darker: #4c5249, hi 1.1.
  - The crown is lifted: main ellipse (31.5,35,22,14) plus bumps, leaves down to row 49.
  - The bottom quarter keeps vanilla's branching stems as bare, thin, grey-brown trunks (#3e3a34-#7c766a), with sky between
    them. This is the new mass option trunks=True, used with stembase=0.25.
- Sage:
  - box 23 wide (was 25), ragged 0.06, minbit 14;
  - bloomnear=3: no spike pixel more than 3 px from the leaves.
- Cheatgrass:
  - tuft_shape is now six thin cards, 5.65 units wide, on a ring of radius 3.5. Each faces the centre and leans 15-25 degrees
    outward; the outward fan is confirmed in the 8-yaw render.
  - make_p2.cheat_tufts draws each 12 px column from scratch: 4-6 one-pixel straw-tan blades (#4e4230-#8c7450), each with a
    nodding panicle bent to one side and hanging 2-4 px, purple-red spikelets (#7a4a46/#946a54).
- Scenario shrubs-r2e.yaml (SHOWCASE_ONLY=r2e-) shoots only the open assets plus vanilla blueberry, 9 shots:
  - groups g-r2e-sage (blueberry, 3 sagebrush, sage) and g-r2e-grass (pampas tall/medium, cheatgrass short/very short);
  - close-ups: c-v-blueberry, c-sagebrush, c-sage, c-pampastall, c-pampasmedium, c-cheatshort, c-cheatveryshort.
  - make_showcase now shoots each plant's close-up once.
- Checks: offline 8-yaw renders in reference/photos/graphics/shrubs/r2/offline/b16. validate OK, stylecheck shrub 0 outside the
  band, assetcheck 0 orphans.
- Rig run 42287 (rig12, shrubs-r2e), 189 steps, all passed.

## Coordinator verdict on rig12 (run 42287)
- Sagebrush and white sage ACCEPTED at 4.5. Nine shrubs are now accepted; only pampas and cheatgrass are open.
- Pampas 3.5: "mint leaves and paper-white plumes, the same as rig10/11". Measure, and do the magenta test if render and PNG
  differ. Targets: leaves (100,112,72), plumes (215,205,180).
- Addendum: the forbs agent's pickleweed colour came from a tint map. Check pampas for the same.
- Cheatgrass 3.5: dead pale sticks. Paint it in vanilla's grass idiom: a dense tuft, green-tan below, straw with a purple-red
  cast above, drooping one-sided sprays in the top 35-40%.

## Batch 17
- Pampas, measured in rig12, bot c-pampastall:
  - Leaf texture tall-north is mean (70,82,54). The render's leaf pixels are mean (82,92,58), median (91,103,65), with 16-level
    clusters at (104,120,72) and (88,104,56). That is olive, at the target, not mint.
  - Plume texture is mean (133,122,96). The render clusters at (216,200,152), (184,168,120-136) and (200,184,152): darker and
    more yellow than the (215,205,180) target, so not paper-white.
  - No tint map applies to pampas anywhere. The grass.json climate and season maps cover only bunchgrass and wild oats. The
    pampas.json shape has no texture overrides (#north/#south/#plume). The C# code sets no colour maps.
  - The render tracks the PNG, so there is no override to find, and the magenta run was not needed. The mint reading must come
    from context: the cool olive sits next to a saturated yellow ground.
  - Set to the target renders: leaves #60704a (texture mean (84,98,65)), tips #80805e, plumes #8f8976 (mean (140,133,108)).
  - Medium and tall pampas share one colour (medium-north mean (88,101,67)). The medium is only scaled 0.75.
- Cheatgrass:
  - Each card is now a 16 px column (u 0/5.33/10.67), cut from vanilla's tall-grass pixels (mediumshort for short, short for
    very short), so it has vanilla's blade density.
  - Recoloured by height: green-tan #5a5c38-#6e6a42 below, straw #8a7650 above, with a 25% purple-red #734a44 cast at the top.
  - Drooping one-sided panicle sprays on 75% of the tips in the top 40%: a stalk arching to one side with spikelets hanging off
    its outer edge.
  - Cards are 7.53 units wide, on a ring of radius 3, leaning 10-16 degrees.
- Scenario shrubs-r2f.yaml shoots g-r2f-grass (vanilla short tall grass, pampas tall/medium, cheatgrass short/very short) and
  the close-ups c-v-tallshort, c-pampastall, c-pampasmedium, c-cheatshort, c-cheatveryshort.
- Checks: validate OK, assetcheck 0 orphans. Offline: reference/photos/graphics/shrubs/r2/offline/b17.
- Rig run 50662 (rig13, shrubs-r2f): the client crashed before the world loaded with System.IndexOutOfRangeException in
  ClientWorldMap.PopulateColorMaps. No shots.
  - The cause is outside this family: the uncommitted patches/colormap-graypinegrey.json (pines). Its PNG exists at 128x16, the
    same size as the others.
  - It is our 15th colormap patch on top of vanilla's 26, so 41 in all. The 14 before it loaded fine. The likely cause is a
    40-colormap limit.
  - Requeue r2f once that is resolved.
- Rig run 52001 (rig13, shrubs-r2f), requeued by the coordinator after the colormap fix. 158 steps, all passed, 0
  ensureMeshExists, shotcheck "no plate" on all 6 shots. Crops: rig13/grade/, against rig12.
  - Correction to the batch 17 numbers above: the rig12 leaf sampling window partly covered the yellow ground and the wall.
    Re-measured on the plant itself (leaf pixels with B > 0.62 G):
    | | pampas leaf (median) | plume (median) |
    |---|---|---|
    | rig12 | (98,110,70) | (188,173,142) |
    | rig13 | (116,127,84) | (189,177,149) |
  - rig13 leaves are about 15% above the (100,112,72) target. Plumes are below the (215,205,180) target, so not paper-white by
    value. They look mint and white against the bright green ground.
  - Cheatgrass rig13 median (124,114,72), quartiles (109,102,60) to (144,125,87). It now reads as a dense grass tuft:
    grey-green below, pinkish-straw tops with drooping sprays. The six-card ring gives it a slightly basket-like outline.

## Round 2 closed (2026-12-13): shrubs family 13 of 13 accepted
Final coordinator verdict on rig13 (run 52001): pampas grass and cheatgrass both ACCEPTED at 4.5.
- Pampas: the coordinator's own measurement of the rendered leaves was about (115,124,85), on the olive target, so the render
  tracks the texture. The "mint" was contrast against the lime ground; real Cortaderia foliage is a glaucous grey-green anyway.
- Cheatgrass: the vanilla-idiom tuft reads as a soft dry straw tuft with nodding pinkish heads beside vanilla tall grass.

Final grades, all 4.5, by the run that accepted them:
| asset | accepted at | run |
|---|---|---|
| rabbitbrush | rig7 | 17238 |
| ceanothus | rig8 | 21214 |
| Scotch broom, coyote brush | rig9 | 24782 |
| wild grape | rig10 | 28905 |
| saltbush, stiff sage | rig11 | 39001 |
| big sagebrush, white sage | rig12 | 42287 |
| pampas grass, cheatgrass | rig13 | 52001 |

Desert plants (cholla, prickly pear, yucca, agave, ocotillo, creosote, bursage, brittlebush, blackbrush) were accepted at 4.5
in round 1 (rig6).

Lessons:
- Any vertical card seen near edge-on shows as a band. Cards off the axis do not cure it; leaning each card's top outward
  10-15 degrees turns the band into a slanted twig-like stroke.
- JSON plant planes render about x1.15-1.5 brighter than their texture. Measure rendered colour on plant pixels only: a window
  that takes in the ground or the wall gives wrong numbers.
- Thin, sparse cards read as sticks. Slices of vanilla's own blade pixels, recoloured, carry the vanilla grass idiom.
- Check that a per-type setting lands in the function you meant. SCALE_VARY sat in fruitingbush() for two runs.
- Every colour map added counts toward the client's limit. A 41st map crashed PopulateColorMaps at start-up.
