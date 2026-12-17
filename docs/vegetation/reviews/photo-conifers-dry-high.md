# Photo review: dry and high conifers (ponderosapine, lodgepolepine, shorepine, westernjuniper, mountainhemlock, subalpinefir)

Second pass, 2026-12-05. The first pass (conifers-dry-high.md) judged against written sheets; this one compares against real photographs from Wikimedia Commons. No asset edited, rig not run (the existing r5 and r6 shots settled the silhouette questions).

Material compared: textures now on disk (bark.png, leaves-large.png, leaves-small1.png, planks1.png, treetrunk.png), treepreview renders of the current generators (young, mature, old), in-game shots r5/species-pines-all (all six) and r6/species-pines-final (ponderosa, shore pine, subalpine fir; newer). Bark has been rewritten since pass one (the cobblestone cells are gone for lodgepole, shore pine, hemlock, juniper, fir), so earlier bark findings are mostly superseded; ponderosa still has the closed jigsaw cells.

Montages (photo left, ours right: silhouette + treepreview + in-game, bark 3x3 at 8x nearest, leaves tinted grey x #5a7a3a x2): `reference/photos/<species>/<species>-compare.jpg` (gitignored copies; originals in scratchpad\photoref). Photo credits are in each folder's SOURCES.md and in the Sources section below.

Sampled values are the mean, darkest-sixth, median and lightest-sixth RGB of a central crop. Sun and shade shift photo values, so treat them as colour direction, not exact targets.

## Summary

| Species | Verdict | Top fix |
|---|---|---|
| ponderosapine | minor fixes | bark: plates are round closed cells and too pale and pink; make tall, grey-edged orange plates |
| lodgepolepine | needs fixes | bark colour is warm red-brown but real is dark grey with small tan flakes; crown too thin and too short |
| shorepine | needs fixes | bark is pink-red (real is near-black grey); foliage should read as clumped tufts on a contorted, lean stem |
| westernjuniper | needs fixes | foliage too bright and too green (real is dusty grey-olive); trunk should be short, stout, with a spreading rounded crown |
| mountainhemlock | needs fixes | bark is pink-grey (real is near-black brown-grey, deeply ridged); crown reads as a smooth spire, real has a wide skirt and a nodding wispy top |
| subalpinefir | minor fixes | bark reads as wooden planks (real is pale grey and smooth or scaly); crown lacks the persistent skirt |

## ponderosapine: minor fixes

Photos: Dixie Mountain, Oregon stand (tall orange bole, level-limbed open crown, larch and fir understorey); old-plate bark 68450; young black bark (bark_01); grey-orange mid-age bark; 3-needle foliage.

- **Silhouette.** In r6 the old tree (orange bole, round dark crown on top) is the best match of the six and a player would recognise it: long clear bole, crown in the top third, rounded and slightly flat. Photo stand trees carry the crown on roughly the top 25-30 percent, with a few dead lower limbs, and the crown is open (sky shows through). Ours mature tree is a bit solid and conical in the preview (13 m wide, 233 blocks, crown starts at 50 percent); that is acceptable. Suggestion: on the mature generator increase trunk `branchStart` avg from 0.5 to 0.55 and the trunk `branchWidthMultiplierEvolve` factor from 0.5 to 0.3 so the crown is a column rather than a cone; the old tree is fine as is.
- **Bark (main fix).** Ours (mean #967256, dark #3a291f, light #b4957a) is pale tan polygons with closed dark outlines: cobble-like, and much too pink-beige. Photos:
  - old yellow-orange plates: mean #81513d, plates #b8693f to #f1b68e (sunlit), furrows #170502 to #36231b;
  - mid-age: plates #a1938a grey on top with orange-red #8e4a30 flaking edges, furrows #36231b;
  - young blackjack: near black #2b2420 with a faint red-brown #5a3a2c.
  Pattern: long vertical plates 5-8 px wide and 14-24 px tall, irregular jigsaw but clearly elongated, separated by 1 px dark furrow lines that are broken, never closed rings. Each plate has a lighter flaked top edge and a shaded lower edge. Palette to use: plate #b0683f (orange), plate edge highlight #d9a070 on 20 percent of plates, furrow #2a1710, flake grey #8c7c70 on 10 percent of pixels. Mean target #8a553a (slightly darker and more orange than now). bark-h can carry the young black-bark variant (mean #3a2c26, furrows #14100e) if the engine picks bark by age; otherwise skip.
- **Foliage.** Photo mean #78835d (sunlit needles, mid #758355, dark #363d17, light #c1ccba, a cooler grey-green cast than the other pines). Ours tinted is acceptable. The real needles are long (15-25 cm) and in bushy radial tufts at branch ends; ours have the long strokes, which is right. Keep.
- **Planks.** Ours planks1 mean #bc9060: fine (real ponderosa heartwood is pale yellow-pink; sapwood nearly white). Do not darken.
- **Recognisable?** Yes, with the orange bole. Fix the bark and it is good.

## lodgepolepine: needs fixes

Photos: Oregon Cascades young tree (open yellow-green whorled crown), USDA PLANTS full tree, dense pole stand, bark close-up (latifolia_1), bison-rub trunk, needle branch.

- **Silhouette.** Real lodgepole is a narrow, straight-stemmed cone with regular tiers, short horizontal branches turning up at the tips, and a very sharp, narrow, dense-for-a-pine crown; in stands the crown is the top quarter on a long bare pole. In r5 our trees are acceptable cones on a clear pole, but mature (25 m, crown 7 m wide, 102 blocks) is thin: only about 100 blocks vs 233 for ponderosa and 223 for hemlock. A photo-quality lodgepole is as full as the Cascades photo (regular layered whorls, wide at the bottom of the live crown). Suggestion: mature trunk `branchQuantity` avg +1, `branchSpacing` avg -15 percent; keep `branchStart` at about 0.5-0.55; branch `angleVertEvolve` so the tips ascend. Target 140-160 blocks. Old (36 m, 145 blocks) should not be more spare than ponderosa old; give it the same added density.
- **Bark (main fix).** Ours: warm red-brown (mean #87503c, light #c4805e). Photos: latifolia mean #696b6a, dark #282b2a, median #656867, light #b5b5b1, with orange-tan scale flakes #b88a60 on 8-12 percent of the surface; bison-rub shot shows sapwood under bark #d0a050. So lodgepole bark is a dark charcoal-grey with a small-scale scaly pattern and pale tan flakes, nothing like reddish ponderosa. Pattern: small irregular scale flakes about 3-4 px wide and 4-6 px tall, staggered, with the pale flake the face and dark grey the gap; roughly 70 percent grey #5e605d to #6e706e, 20 percent dark #2a2c2b gaps, 10 percent tan #b08c64 flakes. Mean target #626260 with warm tint; because the game light and moss decor add green, do not go colder than #5e5e5c. This also makes it clearly different from ponderosa in a lineup.
- **Foliage.** Photo: dark glossy green needles in tight fascicles of two, 3-7 cm, radial tufts (needle branch mean #4b5c25 in sun, deeper than ponderosa); crown in the Oregon photo reads yellow-green #8aa020 only on new growth. Our strokes are short and look right; the tinted greyed leaves are a bit olive but fine. Lodgepole should be a darker, denser green than ponderosa: set the grey mean to about 112 (it is 118-123 now) and keep cover at 52 percent.
- **Planks.** #b48a59: ok, a pale golden pine.
- **Recognisable?** As a pale conifer on a long pole, partly. The bark is what currently lets it down.

## shorepine: needs fixes

Photos: lone shore pine on a headland (leaning stem, horizontal cloud-like crown), coastal stand with contorted stems, small-cluster tufted foliage (5252), cone and candle close-up. The bark photo is lodgepole (same species); Commons had no usable plain shore pine bark photo.

- **Silhouette.** Real: wind-trained, leaning, crooked, often multi-stemmed; a flat-topped irregular crown made of distinct tufted pads (foliage in "cloud" masses), lots of sky and bare crooked limbs visible. The in-game shot (r6) reads as a large dark bush leaning to one side; that is a good basic identity, but its crown is a solid mass with no open structure and no visible stem. Preview: old 13 m, crown 18 m wide, 328 blocks (very heavy); mature 8 m, 10 m wide, 83 blocks. The old tree is now a mass, but photos show an open crown where branches are visible. Suggestions: reduce old density to 220-250 blocks by raising branch `branchSpacing` avg by 20 percent so limbs show; keep the lean; raise `branchStart` so the crooked stem shows for 2-3 blocks; keep the horizontal flat top (angleVertEvolve negative).
- **Bark (main fix).** Ours is salmon-red (mean #773e35, light #b16a5b), clearly wrong. Shore pine bark: dark grey-brown to near black, thick, deeply furrowed into blocky plates, little orange except in cracks. From the lodgepole photo: mean #696b6a with dark #282b2a; shore pine runs darker and browner. Target mean #4a4340, plates #5a504a with an occasional #7a6a5e highlight, furrow #1e1816, a few #8a5a3a rust cracks (5 percent). Pattern: blocky plates 4-6 px wide and 6-9 px tall, rectangular rather than elongated (shorter than ponderosa), furrows broken.
- **Foliage.** Photo mean #697163, light #99ae7d, a yellow-green when new and glaucous grey-green in the shade. The needles are short (3-6 cm) and in dense twisted tufts at branch tips; ours (3-5 px strokes) are right. Tint is darker; compare 5252: the real foliage is lighter than ours. Raise grey mean from 111 to about 120 so it sits between lodgepole and ponderosa.
- **Planks.** #936344 is a good darker coastal wood.
- **Recognisable?** As a coastal contorted pine, only barely: it needs the open crown with a visible crooked stem and the dark bark.

## westernjuniper: needs fixes

Photos: old tree at Redmond-Bend (short thick trunk, big rounded irregular crown), young tree (conical pine-like crown, grey-green), grove in central Oregon (Malheur), shaggy bark trunk (JuniperBark), crisscross bark, scale foliage (8247) and a branch.

- **Silhouette.** Real old juniper: a very short, stout, twisted trunk (0.5-1.5 m tall at base, 0.8-1.5 m wide) with massive limbs, crown 8-10 m wide and rounded or flat-topped and often lopsided; mature younger trees are a dense conical to egg-shaped mass. Foliage hangs in layered, slightly open pads. In r5 ours are small dense round mounds, which is not wrong for a young tree but the old tree in the photo is far more architectural: thick bare limbs against the sky, gaps. The old generator (11 m, 116 blocks) is correct in size; the crown should look like a few big limbs with foliage pads rather than a sphere. Suggestion: raise old `branchStart` so a 2-3 block stout bole is visible (the first pass said 0.3), thicken the bole to 2x2, and lower branch count while keeping a big `branchWidthMultiplier` so there are visible limbs. The dead spike (first pass) still holds.
- **Bark.** Ours (mean #72503e) is vertical strips in uniform brown, which is the right idea but too regular and too dark pink. Photos: JuniperBark mean #604a3b, strips of #8a4a2a (orange-red) alternating with #3a281d dark and #8f7767 grey; crisscross mean #95714f, strands #d2b38f light, #402714 dark. Pattern: long twisted ribbons 3-5 px wide and 16-28 px long that wander sideways 1-2 px and cross each other, orange-brown and grey-brown strips alternating, with shadowed 1 px dark gaps and a few lighter frayed tips. Palette: #7a4a2e, #9a6a44, #5a3a28, gap #2c1c14, grey #8a7a6a on 15 percent. Our texture needs more orange variety and more irregular strip width (currently uniform).
- **Foliage (main fix).** Photo 8247: mean #504e43, median #424033, light #b5b1a3; Oregon: mean #687062. The real foliage is a grey-green with a powdery blue-grey tint and a dark interior. Ours renders bright mid-green with sharp light dots, which is too saturated and too bright. Fix: drop the light single-pixel dots (they look like speckle, not scale), compress the grey range to about 60-170, and tint cooler: use a blue bias of about 1.06 in the texture, or switch the leaves to the darker tint map. Target tinted result about #5a6a4e. Keep cover at 55-58 percent.
- **Planks.** #9d6950 is the right reddish heartwood; good.
- **Recognisable?** In the lineup it reads as a generic bush. Photo shows the character is the trunk and limbs. The bole and grey foliage are the fixes.

## mountainhemlock: needs fixes

Photos: Walter Siegmund 0261 (full tree on a talus slope), treetops (nodding leader and wispy irregular whorls), kz03 (clump trees at Lassen), bark (dark with deep fissures and resin), curved trunk, foliage close-ups (needles in star-like radial tufts all around the twig).

- **Silhouette.** Real: a conical crown with a distinct slender nodding leader, branches that sweep down then curve up at the tips, a wide skirt to the ground on open-grown trees, and dense layered pads of foliage; treetop view shows irregular, gappy, dark tiers with dead twigs and bent leaders. Ours (r5) are smooth dense spires with a straight, narrow tip: more like spruce. The preview old tree (29 m, 11 m wide, 431 blocks) is the right mass but the top and edges are too tidy. Suggestions: add `angleVert` var 0.15 on the trunk's last 10 percent (bent leader); raise `gravityDrag` on the first branch level from 0.10 to about 0.16 so tiers droop; reduce branch regularity (raise `branchSpacing` var). The skirt to the ground on young and mature trees is already right.
- **Bark (main fix).** Ours (mean #7c6062, light #ab9093) is a light dusty pink-grey, nothing like the photo: 15824 mean #47423b, dark #060401, light #a4a197; the curved-trunk photo is reddish-brown #6a4a3a in the shaded plates and grey lichen-silver on top. Pattern: deep, wide vertical furrows 2 px wide with ridge plates 4-7 px wide, long (16-28 px), irregular, sometimes branching and joining, ridges lighter with greyish #8a8478 tops. Palette: ridge #4f453d, ridge highlight #8a8070 on 12 percent, furrow #14100c, a few #5a3a2a red-brown pixels. Mean target #4a413b; lower than the planks so the log reads as dark.
- **Foliage.** Photo foliage: mean #7e9d5a bright yellow-green in sun (needles pale, with white-blue undersides); 0261 mean #525f54 in shade, glaucous blue-grey. Needles radial around the twig, short (1-2.5 cm). Our star-tuft strokes (leaves-large) read well; fine. The shade colour of the real crowns is blue-grey, and hemlock shows a paler lime colour on new growth: ours is acceptable. Mean grey 116-120 is right.
- **Planks.** #a37957 is a plausible light-tan; fine.
- **Recognisable?** As a narrow high-elevation conifer, but it looks like a spruce or Douglas fir. Fix the bent leader and the bark.

## subalpinefir: minor fixes

Photos: slender 5922 tree (very narrow spire, dense dark crown, skirt of drooping lower limbs), cone-laden top (26008), subalpine firs in the Skyline shot (narrow dense spires), foliage with cones (15846), bark of subsp. arizonica (corkbark fir; stand-in).

- **Silhouette.** Photos: an extremely narrow, almost columnar spire, crown 3-4 m wide on a 15-20 m tree, dense short branches that droop slightly then turn up, a sharp spike top, and old trees with a clump of long drooping lower limbs. Ours (r6) matches best of all six: dense dark narrow spires, close to the photo of 5922. Weak points: preview mature has only 99 blocks, old only 89 blocks (down from 152 in pass one), a thin stem with a fuzzy crown. The old tree should be as full as mature. Suggestion: old `branchQuantity` +1, `branchSpacing` -10 percent so old reaches 130-150 blocks, and `branchStart` 0.08 so the skirt reaches nearly to the ground (the photo of 5922 has branches to about 2 m).
- **Bark (main fix).** Ours: tan, planky vertical grain with twisty black seams and dark pixel marks (mean #958060, dark #553e1e): reads as a wooden board, not bark. Photos: smooth to finely scaly, ash grey-white. arizonica bark mean #4a4b43 is a dark shaded crop; its highlights run #a7aaab; real Cascade subalpine fir is pale grey #8e8c84 with resin blisters (small tan or dark dots 2 px wide) on young trees, and rough scaly grey plates #5a5750 on old ones. Pattern: base #8c8a82, soft horizontal 1 px marks #a4a29a, 4-5 blisters #5a4a3a (2 x 1 px) and shallow vertical cracks #4a463f every 8-10 px with 1-2 px of gap on old; mean target #85837a. Drop the wavy brown seams entirely.
- **Foliage.** Photo mean #4a5f4a (shade, glossy dark green with silver-blue undersides on the needle rows), 15846 mean #656941 in sun with blue-green needles, upturned in flat sprays. Ours are flat upswept brush strokes in a dense dark green, correct for the identity. Leave it; keep cover near 58 percent.
- **Planks.** #c9b691: pale cream, correct.
- **Recognisable?** Yes, as a narrow dark spire; this is the closest to photos. The bark is the visible miss, but only from close.

## Sources

Commons pages (author, licence); file names are in each species folder's SOURCES.md. The shore pine bark comparison borrows the lodgepole latifolia_1 photo.

- ponderosapine: Chris Light (Dixie Mountain, CC BY-SA 4.0); Rhododendrites (68450 bark, CC BY-SA 4.0); Aaron Liston (bark 01, CC BY 4.0); Spiritia (Pinus Ponderosa tree bark 1, CC BY-SA 4.0); David J. Stang (31zz, CC BY-SA 4.0); Matt Lavin (52356249176 CC BY-SA 2.0, 6299105318 CC BY-SA 2.0); Moosicorn Ranch (needle detail, CC BY 2.0); James St. John (Florissant 4, CC BY 2.0); Kenraiz (kz01, CC BY-SA 4.0).
- lodgepolepine: Jsayre64 (Oregon Cascades, CC BY-SA 3.0); USDA-NRCS PLANTS (latifolia tree, public domain); Chris Light (Lodgepole Pine 1583 and 6167, CC BY-SA 4.0); Thayne Tuason (latifolia 1, CC BY-SA 4.0); Miguel del Fuego (Uinta branch, CC BY-SA 4.0); Squidocto (bison rub, CC BY-SA 3.0); public-domain forest 1965.
- shorepine: Kiwibirdman (Lighthouse Park, CC BY 3.0); Aaron Carlson (Shore Pine, CC BY-SA 2.0); Chris Light (5251, 5252, CC BY-SA 4.0); Robert Flogaus-Faust (Richmond Nature Park, CC BY 4.0); BLM Oregon and Washington (New River ACEC, CC BY 2.0).
- westernjuniper: Orygun (Old Juniper, CC BY-SA 4.0); Jsayre64 (Western juniper, Oregon, CC BY-SA 3.0); Dave Powell, USDA Forest Service (Malheur, public domain); Wilson44691 (JuniperBark, public domain); Dcrjsr (crisscross bark and branches needles, CC BY 3.0); Juniperus occidentalis 8247 (CC BY 2.5); Robert Ashworth (central Oregon, CC BY 2.0).
- mountainhemlock: Walter Siegmund (0261 CC BY-SA 3.0; 15824 CC BY 2.5); Dcrjsr (treetops, curved trunk, needles, CC BY-SA 3.0); Kenraiz (kz03, CC BY-SA 4.0); Vertaholic (foliage in Alpine Lakes Wilderness, CC BY-SA 4.0).
- subalpinefir: Walter Siegmund (5922 CC BY-SA 3.0; 0775 CC BY-SA 3.0; 15846 CC BY 2.5; 26008 CC BY 2.5); iwona_kellie (Skyline, CC BY 2.0); Matt Lavin (53134457959, CC BY-SA 2.0); Famartin (Jarbidge forest, CC BY-SA 3.0); C. Hart Merriam (arizonica bark, public domain).

Montages (repo copies, gitignored): reference/photos/ponderosapine/ponderosapine-compare.jpg, reference/photos/lodgepolepine/lodgepolepine-compare.jpg, reference/photos/shorepine/shorepine-compare.jpg, reference/photos/westernjuniper/westernjuniper-compare.jpg, reference/photos/mountainhemlock/mountainhemlock-compare.jpg, reference/photos/subalpinefir/subalpinefir-compare.jpg.
