# Photo review: less common conifers (incensecedar, engelmannspruce, sugarpine, westernwhitepine, westernlarch, portorfordcedar, pacificyew, redwood)

Reviewer pass, 2026-12-05, after the written-sheet review (`conifers-less-common.md`) and the builder's fix pass. Nothing edited, no rig run (the existing shots were enough).

Method:
- 8-14 Wikimedia Commons photos per species in `reference/photos/<species>/` (gitignored; `SOURCES.md` there lists file, page, author, licence).
- One montage per species, `reference/photos/<species>/<species>-compare.jpg`. Row 1: silhouette/stand photos, `treepreview` (young / mature / old, side and top), in-game crown shot. Row 2: bark photos, our `bark.png` tiled 3x3 at 8x nearest. Row 3: foliage photos, our `leaves-large.png` tiled 2x2 at 6x, multiplied with the July tint (grey/255 x tint x 2, so mid grey = the tint; #5a7a3a, larch #7a9a44) on a dark ground, `planks1`, `planks3`, `treetrunk` at 12x, the in-game blocks shot (and a wood photo where one exists).
- Photo hex values are sampled from the centre of the crop (mid-luminance band, dark 10 % and light 10 % bands) and judged by eye against the montage; sunlit photos read lighter than the shaded bark in game, so aim 10-15 % darker than the lit values.
- Current state: textures and generators on disk (the lighter, warmer white pine bark and the redwood top fix included, judged from the files and `treepreview`, not from game shots). Shots: `all-1`, `blocks-1`, `fix-1`.
- Preview block counts now: incense 123 / 390 / 424, Engelmann 78 / 268 / 395, sugar pine 139 / 780 / 770, white pine 128 / 450 / 625, larch 153 / 348 / 458, Port Orford 117 / 402 / 1063, yew 24 / 62 / 157, redwood 219 / 710 / 651 (young / mature / old).

Limits of the sources: Commons has no good Port Orford cedar bark close-up (the one useful photo is a worm's-eye trunk view, and the hand-coloured lantern slide next to it is only a rough colour guide), no clean white pine bark macro, and larch bark only in context shots. For those the bark advice is from the sheet plus those trunk photos; verify in game.

## Verdict table

| Species | Verdict | Top fix |
|---|---|---|
| incensecedar | minor fixes | planks too red and dark (real wood is pale tan); bark grey is lilac, should be warm grey; slightly wider, denser lower crown |
| engelmannspruce | minor fixes | bark is pink-purple with 6-8 px diamond scales; real bark is neutral dark grey-brown and finely scaly |
| sugarpine | needs fixes | bark hue is wrong (purple, striped); real is khaki-brown reticulated ridges; mature crown is a plain cone, needs long sparse limbs |
| westernwhitepine | minor fixes | bark pattern is now un-cobble but flat and busy; add vertical emphasis, cool it to grey-brown; crown is fine |
| westernlarch | minor fixes | July colour must be a light yellow-green (it reads as dark conifer in game); bark is good; crown needs feathery open look |
| portorfordcedar | minor fixes | bark is too warm and red, real is grey-brown with silvery ridges; crown needs drooping, denser sprays |
| pacificyew | needs fixes | bark reads as woven fabric, not flaking purple-red bark; mature is still wider than tall (7 x 6 m) |
| redwood | minor fixes | confirm the top fix in game; optional own bark (vanilla is noise with no fissures) |

## incensecedar: minor fixes

Photos (see SOURCES.md): Yosemite NP and kz05 (open-grown, Sierra), a 2021 Cedrzyniec park tree (young, dense), bark close-ups 2019-08-03_01 and 2021-09-18_01, foliage PAN, wood slab CL_MHNT. Montage: `reference/photos/incensecedar/incensecedar-compare.jpg`.

- **Silhouette.** Real: a narrow, dense, dark-green column or steep cone with a flat-ish rounded top on old trees, foliage to the ground when young and open-grown, a stout fluted trunk with a visible swollen base, old trees with a ragged lumpy crown. Ours: a clean conifer cone in game, 13 m wide at 27 m. It is recognisable as a cedar-like column in the lineup, and at 390 blocks is no longer thin. Remaining gaps: the old tree (39 m, 15 m wide, 424 blocks) shows a bare pole for the lower third in the preview; real old trees keep limbs lower, and young trees carry green to the ground. Suggest old `branchStart` avg 0.25 to 0.20 and young 0.05, as the earlier review said, if not yet done.
- **Bark.** Photo: reddish-brown ridges, lit mid #A9816B to #B08971, shaded #826955, furrow #492314, loose silvery-grey flake strips #B7AA9A, long (20-40 px at 32 px/m scale) vertical stringy strips that peel at the top, no closed holes. Ours: mean #804F38, orange ridges with lilac-grey wavy strips (read as stripes). Colour is close for a shaded trunk; the grey is cold and the pattern is regular. Target: ridge #94694F, light fibre #A8805F on 25 %, furrow #43241A (not black), weathered flake #A8998A (warm, not lilac) on 15 % as 2 px wide x 6-10 px tall patches that break the stripe rhythm, mean about #8A6046. Keep the ridge width of 4-6 px; add one 1 px diagonal crack per 16 px.
- **Foliage.** Photo: flat drooping fans of scale-leaf sprays, yellow-green to mid green (#535E26 shaded mid, #5C673A mean), dense. Ours tinted: bright lacy fronds with a dark gap network; the lace is right for flat sprays but the highlight is a pale lime that will glow next to the photo's deeper green. Lower the top tone from 191 to about 175 when tinted, keep the floor. Cover is fine.
- **Wood.** Photo wood slab: pale tan heartwood #CAAC7A with a darker streak #A57C3F, light sapwood #E7CC9C. Ours `planks1` mean #A26C4B (red-brown). This is the clearest mismatch: target planks mean #C2A271, grain #A07C48, light #DEC391; log end heart ring #B58A5C, sapwood rim #E7D1A6.
- **Recognisable?** Yes in outline and bark red; fix the wood and the grey.

Prioritised: 1) planks and log end to pale tan; 2) bark flake grey to warm and break the regular stripes; 3) old crown start lower, young to ground; 4) foliage highlight down slightly.

## engelmannspruce: minor fixes

Photos: PCT Washington (open spire), Pikes Peak and Hyas Lake (stands), bark Engelmann_Spruce and Boulder Pond (old trunks), foliage wierk_02 (blue needles), Burroughs Mountain (new growth). Montage: `reference/photos/engelmannspruce/engelmannspruce-compare.jpg`.

- **Silhouette.** Real: a very narrow, spiry, sharply pointed column; short drooping branches, dense dark foliage, upper branches slightly upswept, trunk straight, trees look "combed" in stands, dead snags common at the top. Ours: preview 25 m x 10 m (268 blocks) mature, 31 m x 11 m (395) old; narrow cone and a clean spire. Good; the right narrowness, and old is now bigger than mature as asked. A minor character point: in stands most real crowns are 1/2 of the tree height and very spindly; ours reads a little full. Reduce mature `branchWidthMultiplier` about 10 % to hold the width at 8-9 m.
- **Bark.** Photo: nearly neutral dark grey-brown with fine thin scales, shaded mid #3E393A, mean #4D4A48, lit scale tops #8A8480 to #A09A92, moss-green on damp trunks, pattern is small (3-4 px) vertically elongated scales on a slightly furrowed trunk; no red tone. Ours: mean #624945 (rosy purple), scales are 6-8 px diamonds with pink-tan highlights. Too big in scale, too pink. Target: mean #4E4745, scale tops #6B625D with 10 % at #8A8480, furrow #2A2527; scales 3 x 5 px, offset by row, no diamond outline; keep a purple hint only at 5 % (#5A4650).
- **Foliage.** Photo: blue-green to silvery needles, stiff and radial around the twig (frosty #6E7266 mean in shade), newly flushed tips lime. Ours lacy clumps; fine. The blue-green cast comes from the climate tint, so check in game that it stays cool; do not push the RGB bias beyond the current 112/124/137.
- **Wood.** Pale cream-yellow, nearly white (engelmann is a classic tone-wood). Ours `planks1` #C4AB81: right.
- **Recognisable?** Yes as a spruce spire; bark is the only weak point.

Prioritised: 1) bark colour and scale; 2) trim crown width about 10 %; 3) keep planks.

## sugarpine: needs fixes

Photos: Sugar_Pines (two trees, Sierra), trees Sequoia NP, Sugar_Pine.jpg (mountain tree), bark Sugar_Pine_Bark (young orange plates) and Flickr pellaea (old trunk), foliage Cucamonga branch (drooping limb with cones) and Icehouse Canyon. Montage: `reference/photos/sugarpine/sugarpine-compare.jpg`.

- **Silhouette.** Real: very tall bare trunk (often cinnamon-red in the upper part), then a crown of a few huge, nearly horizontal limbs that droop and curve upward at the tips, ending in tufts, with the crown open and irregular, not conical; cones hang as 30-50 cm tassels on limb ends; the top is often a thin, ragged spire. Ours: young is a thin pole, mature (38 m x 18 m, 780 blocks) is a symmetric cone and in game reads as a generic pine (see 04-sugarpine-crowns), old (52 m x 19 m, 770 blocks) is a good flat umbrella on a long clear bole. Mature is the gap: no long limbs, nothing to say "sugar pine" apart from Douglas-fir. Parameters (`sugarpine-mature`, trunk): `branchStart` avg 0.5 to 0.55; `branchQuantity` avg 4 to 3 with var 1.5; `branchWidthMultiplier` avg 0.26 to 0.30 and its evolve factor 0.3 to 0.15 (limbs thicker at the top third, so they run 10-14 blocks); `branchVerticalAngle` avg 1.68 to 1.75 (horizontal); branches `gravityDrag` 0.08 to 0.14 and `angleVertEvolve` factor -0.3 to -0.45 so tips droop then curve; leaf shape then clumps at limb ends. The result should be 14-16 m wide at 38 m with gaps in the crown; block count can fall to about 600.
- **Bark.** Photo: young (and upper trunk) orange-brown plates, mid #996542, light #CFA075; old trunk an interlocking network of long ridges and deep furrows, khaki-brown #665A43 mean (mid #57492C, ridge tops #8A7B62 to #A8987C, furrows near black #2E2418). Ours: mean #533933 (purple-brown), vertical wavy parallel stripes of grey-mauve with orange notches. The pattern reads as wood grain, and the hue is purple where the photos are khaki, so this is the species' main mismatch (the earlier review praised it; against photos it is the wrong hue and pattern). Target: base ridge #6E6049, ridge top #8A7B62 on 25 %, furrow #2F2419, 10-15 % orange-brown inner patches #9A6544 where plates have fallen. Pattern: ridges 4-6 px wide and 10-20 px long, interconnected (ridges split and rejoin, diagonal cross-links every 8-12 px, not parallel stripes), furrows 1-2 px, offset between neighbouring ridges.
- **Foliage.** Photo: long soft needles in bundles of five, blue-green and silvery, hanging in brushes along the limbs; the mass is a loose tuft, not a solid. Ours: three-tone blotches, now with a good tonal spread but they read as camouflage blobs, not needle tufts, and there are still isolated pixels. Target: draw 5-7 px needle strokes radiating from tuft centres (3 px arms at 5 directions, drooping), three tones (80, 125, 190), no single pixels, cover about 52 %, so the 6x tile looks like brushes.
- **Wood.** Real: creamy light brown, uniform. Ours #BB9566: good.
- **Recognisable?** Old: yes (flat crown, long bole). Mature: no, as above.

Prioritised: 1) bark hue and network pattern; 2) mature crown (long drooping limbs); 3) needle-tuft leaf texture.

## westernwhitepine: minor fixes

Photos: Idaho2, Idaho3, Larix_occidentalis mixed stand (white pine tall tiers), bark Umatilla (old trunk) and Lake George (old gnarled trunk, cinnamon), foliage Pinus_monticola_foliage and closeup. Montage: `reference/photos/westernwhitepine/westernwhitepine-compare.jpg`. In game `c1` still shows the older cobble-like bark; the new one is judged from the file.

- **Silhouette.** Real: a slender straight tree with a narrow crown of whorled, nearly horizontal branches in distinct tiers, a pointed top with a slim leader, dense blue-green plume-like foliage; old trees have a few huge irregular limbs. Ours: 13 m x 45 m mature (450 blocks), 15 m x 58 m old (625 blocks), crown on the upper third; in the stand photos the live crown is the top 40-50 % of the height, so ours fits. In game it reads as a slim, tall conifer. Good. If wanted, add visible tiers: `branchSpacing` avg 0.035 to 0.045 with `branchQuantity` var 0.8 (clear whorls, gaps between them).
- **Bark.** Photo: grey-brown, deeply and finely checked into rectangular plates in old trees; mean #675E56, mid #645A54, furrow #2E231B, plate tops #B3B0A6 (grey); reddish #8A5A3A only in the gnarled Lake George tree. Young bark is smooth grey-green. Ours (new): warm brown #715E51, 2-3 px plates, 1 px dark gaps, no closed shapes, so it no longer reads as cobble. Problems: it is warmer and more uniform than the photos (a regular brick-like pattern with no vertical direction) and light blocks are scattered evenly. Target: mean #655B54, plate #7A6F66 with 15 % at #9A9288, furrow #2E231B, columns of plates 2 px wide x 4-8 px tall that line up vertically (ridges), with a 1 px furrow every 3rd to 4th column running 12-20 px unbroken. This keeps the "blocky" read and adds the upright grain.
- **Foliage.** Photo: soft blue-green (mid #62886A) drooping bundles of 5 long needles, brush-like. Ours: dark-and-light blotches, now with a proper spread; cover fine. Same needle-tuft suggestion as sugar pine, at 5-6 px.
- **Wood.** Real: pale cream to light brown. Ours #B89468: good.
- **Recognisable?** Yes (slim blue-green tiered tree; bark no longer cobble).

Prioritised: 1) bark colour and vertical grain; 2) needle-tuft leaves; 3) optional tier gaps.

## westernlarch: minor fixes

Photos: Western_Larch.jpg (old tree, bare trunk), Okanogan stand, Typical_Fall_Day and Navaho Ridge (autumn gold), Dixie Mountain Oregon (cinnamon trunks), bark in context (old_fire_scar), foliage spur-shoot (49911121296), Larix_occidentalis_4, young leaves, autumn needles. Montage: `reference/photos/westernlarch/westernlarch-compare.jpg`.

- **Silhouette.** Real: a very tall, straight, branch-free trunk (often two thirds of the height), a narrow open pyramid crown on top, short horizontal branches with drooping, feathery sprays, sparse and light so the sky shows through, usually spire-topped; in stands the crowns are small and high. Ours: 39 m x 13 m mature (348 blocks), 50 m x 12 m old (458 blocks). Silhouette in the preview and in game matches: tall pole, small high pyramid. Fine.
- **Bark.** Photo: thick cinnamon-red to orange-brown (Dixie Mountain trunks glow orange-red, about #9A5A3A lit), deep furrows, large plates; old and shaded grey-brown #6A5A4A. Ours: mean #754E35, orange plates (#B57B4F light) in vertical blocks, dark gaps, no scale pattern any more. A good match; keep. Optionally add 8 % warm red flakes #A8603C.
- **Foliage in July (priority).** Photo: bright, light yellow-green needles #94B156 (mid), feathery spur tufts of 15-30 radiating needles, pale compared with the surrounding fir. Ours tinted: lime clumps, bright, which suits. But in game (08-westernlarch-crowns and lineup) the larches are as dark as Douglas-fir, so the July tint is not coming through: check `seasonalLarch` is lightening the summer colour; target in game about #8FB04F to #7FA848, lighter than all neighbours. Autumn: photos show saturated gold #C8962A to #D9A832 with orange in the shade; the October shot (08-westernlarch-lineup-oct) matches that, good.
- **Leaf shape.** Photo: needles radiate in rosettes from knobby spur shoots with bare twig between; ours is a lacy blob mass. Give a 3-4 px star tuft pattern (centre light, 4 short rays) with bare gaps; singles removed.
- **Wood.** Real: reddish-brown heartwood, pale sapwood. Ours `planks1` #935634: reasonable (slightly orange); could go a little browner #8A5A3A.
- **Recognisable?** In autumn: instantly. In summer only if the tint is light.

Prioritised: 1) July tint lighter in game; 2) star-tuft leaf texture; 3) bark unchanged.

## portorfordcedar: minor fixes

Photos: Villard park trunks, Cook Park (Orange, July 2026) tree, North Bend Oregon stand (mid-century b/w), trunk looking up (theforestprimeval), lantern slide "big fir in an Oregon forest" (colour unreliable), foliage Siskiyou NF_3 and kz08 (cones). Montage: `reference/photos/portorfordcedar/portorfordcedar-compare.jpg`.

- **Silhouette.** Real: a dense, narrow, columnar to conical crown with drooping flat sprays, a nodding leader, the foliage hanging in curtains to the ground on open-grown trees, trunks buttressed and often clustered in parks; old forest trees are clear-boled with a high small crown. Ours: mature 27 m x 13 m (402 blocks), old 51 m x 18 m (1063 blocks, a big dense crown after the fix), preview shows the bent leader. In game it is a tidy cone, indistinguishable at distance from Douglas-fir or hemlock. Suggestion: add hanging curtains: branches `gravityDrag` avg 0.08 to 0.14 and `angleVertEvolve` factor -0.3 to -0.4 so tips droop; mature crown starts lower (`branchStart` 0.25) so the skirt reaches 6 m off the ground; old keep.
- **Bark.** Photo: grey-brown with silvery weathered ridges (mean #54534F, shaded mid #464641, light ridge #BEB8BD from sky glare, so about #8A817B for the real ridge tops), vertical fibrous ridges, some red-brown showing deep in furrows. Ours: mean #675044, orange-brown with pinkish highlights. Too warm and red. Target: mean #5E5249, ridge tops #857A72 on 30 %, furrow #2C231E, reddish inner #6E4A3A on 10 %, ridges 3-4 px, vertical, 1 px deep furrows, no lens eyes. This also separates it from redcedar, whose bark is warm and shaggy.
- **Foliage.** Photo: flat, fern-like fans of fine scale-leaf sprays, blue-green (mid #7D9B66, shadow #1F3F12), the underside pale blue-white. Ours: fine lace, good. Floor of tinted leaves is dark; fine for a dense dark tree. Good.
- **Wood.** Real: creamy yellow-white, very fragrant, uniform. Ours `planks1` #AF905C is slightly dark; target #C4AA78.
- **Recognisable?** In foliage and colour, partly; the silhouette lacks the drooping curtains.

Prioritised: 1) bark to grey-brown silver; 2) drooping branch tips and lower skirt on mature; 3) wood a little lighter.

## pacificyew: needs fixes

Photos: Pac_Yew_6048, 7286, 7287 (Oregon/Washington old forest understory), denstein 142 (garden shrub), bark Pacific_yew (red-purple under grey flake) and theforestprimeval bark, foliage PacificYew_8538 and denstein 143, Yew_bark_Taxol_PD (sapwood and inner bark). Montage: `reference/photos/pacificyew/pacificyew-compare.jpg`.

- **Silhouette.** Real: a small, slender, irregular understory tree, often multi-stemmed or leaning, thin drooping branches, sparse foliage so the stem shows, 6-12 m tall and 3-5 m wide; open-grown garden specimens are a broad shrub. Ours: young 5 x 4 m (24 blocks), mature 6 m tall x 7 m wide (62 blocks), old 12 x 9 m (157 blocks). The old tree is no longer wider than tall, but mature is still wider than tall and young/mature are very small. Adjust `pacificyew-mature` trunk: `branchWidthMultiplier` 0.42 to 0.32, `branchQuantity` avg 10 to 7, `widthloss` 0.1 to 0.09 and branches `widthLoss` 0.08 to 0.10 (shorter limbs) for 5 m wide x 7 m tall; `sizeMultiplier` 0.7 to 0.8. Add a second, thinner stem in 1 in 3 trees to get the multi-stem look.
- **Bark.** Photo: thin purplish-grey scaly flakes that peel to show a bright rose-red to maroon inner layer (inner mid #8A2F41, mean #8A4951, dark #53222B, flake grey #7B7075 to #A39A9C); older trunks fluted, grey-brown, mossy. Ours: purple-brown (#654341), a regular woven/basket pattern with orange dots and thin light streaks. Reads as woven fabric. Target: base #6A4048; flake patches in #A0959A, 2-3 px wide x 5-8 px tall, curled with a 1 px lighter edge, covering 30 %; exposed red #9A3548 as 8-12 % patches under them; furrows #3A2126. Irregular, no vertical repeat.
- **Wood.** Real: orange-brown to rose heartwood with thin white sapwood (the Taxol shot shows white sapwood and red bark). Ours `planks1` #9D5226 is an orange-brown that works; slightly lighten to #A8683A and keep the white-ish ring on the log end.
- **Foliage.** Photo: flat, two-ranked sprays of dark glossy green needles, lighter below (garden shot mean about #416A10 sunlit, dark #224109 shade). Ours dark blotches; the right darkness. Fine.
- **Recognisable?** Only by the bark and wood; the shape is too small to register. Add blocks (target 80 mature) and keep the understory placement.

Prioritised: 1) bark pattern (flaking, red exposed); 2) mature width/height and the block count; 3) multi-stem variant.

## redwood: minor fixes

Photos: Big Basin crown, US 199 Highway (tall stand with sunlit trunks), kz02 (crown in a gap), bark Boulder Creek (old trunk) and Flickr brewbooks (grey-silver flaky), foliage 06 and Coker Arboretum. Montage: `reference/photos/redwood/redwood-compare.jpg` (our textures are the vanilla redwood bark, pine1 leaves, redwood planks and trunk end, since the species reuses vanilla blocks).

- **Silhouette.** Real: an enormously tall, straight, slightly tapering column, clear of branches for most of its height, with a small, irregular, flat-sprayed crown high up, often with a broken top and a few huge twisted limbs; buttressed base. Ours (from `treepreview`, the fix on disk): 51 m x 15 m mature (710 blocks) and 62 m x 14 m old (651 blocks): long bare 2 x 2 bole, a compact rounded crown on the top 20 m, now with leaves to the tip. It reads as a redwood from a distance (tall red pole, small crown). Not seen in game: `c3` (older) still shows a 2-3 block bare tip above the crown, so reshoot to confirm the top is leafy. The preview crown is lollipop-like; adding 2-3 asymmetric long limbs in the top third (branch `branchWidthMultiplier` var up from 0.02 to 0.04 on trunk 0) and letting about 1 in 5 trees have a snapped top (`dieAt` var 0.08) would match the stand photos better.
- **Bark.** Photo: lit mid #A47F5E (tan-orange), mean #9E7B5D, furrows #1D0802 black-brown; flat-topped ridges 10-30 cm wide separated by deep vertical fissures, fibrous peeling in grey strips on old trees, lichen on some; shaded, the trunk is #6A4630. Vanilla `redwood.png`: mean #4A2613, a noisy brown with yellow flecks, no ridges, no fissures, and darker than any photo. In game the trunk is a dark rust pole. Optional own bark (it will not clash, as only our redwood uses its own texture): ridge #8A5C3E (mean about #7A5238), light ridge top #A5775A 20 %, fissures #2F1A10 1 px, vertical, every 5-7 px and 12-24 px long, offset per column, no horizontal breaks. If vanilla stays, accept: it is a recognisable "redwood trunk" for players, just darker.
- **Foliage.** Photo: flat, feathery distichous sprays of short needles, rich mid green (#5A7146), yellow-green new growth, hanging in layers. Vanilla `pine1` tinted: tiered fern-chevron layers; this reads as the flat drooping sprays, a good fit.
- **Wood.** Real heartwood is a deep red-brown (not salmon). Vanilla planks `redwood1` #BF8162 are pinker and lighter, but they are vanilla and accepted.
- **Recognisable?** Yes (tallest, reddest trunk, small crown).

Prioritised: 1) reshoot to confirm the top fix; 2) optional asymmetric limbs and broken tops; 3) optional custom bark.

## Cross-species notes

1. **Wood colours** are right for yew, redwood, sugar pine, white pine and Engelmann, but incense cedar (#A26C4B, should be pale tan) and Port Orford (slightly dark) are off.
2. **Bark hue errors** are the main finding: sugar pine (purple, should be khaki-brown), Engelmann (pink-purple, should be neutral grey-brown), Port Orford (warm red-brown, should be grey-brown silver). The patterns for incense cedar, larch and white pine are acceptable.
3. **Foliage:** all eight leaf textures now have a usable tonal spread; sugar pine and white pine would profit from radial needle tufts instead of blotches, and larch from star tufts.
4. **Larch July colour** is the item most likely to be seen in game and is wrong there.
5. **Montage limits:** photos are sunlit, game bark is shaded, so apply the targets with 10-15 % less brightness for logs that stand in forest.

## Files

- Montages (JPEG, about 4-6 k px wide; the montage rows hold the full-res 8x tiles): `reference/photos/<species>/<species>-compare.jpg` for all eight.
- Photo sets and licences: `reference/photos/<species>/SOURCES.md`.
