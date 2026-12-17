# Photo review: westside broadleaves (redalder, bigleafmaple, whiteoak, madrone, cottonwood, oregonash)

Reviewer pass, 2026-12-05. This is the second review of these six species; the first (`broadleaf-westside.md`) compared them with the written sheets. This one compares the files on disk, the offline `treepreview.py` renders and the rig shots in `species-broadleaf-all/` with real photographs (Wikimedia Commons, about 1024 px thumbnails, 4 to 9 per species). The standard is vanilla Vintage Story (blocky voxel trees, 32 px textures), so the judgement is readability and character, not photorealism. No asset was edited and the game was not run (the existing shots were enough).

Photos and montages live in `reference/photos/<species>/` (gitignored, never add them); every folder has a `SOURCES.md` with URL, author and licence for each file. Each montage is 2400 px wide, four rows: (1) silhouette and stand photos, `treepreview` young/mature/old, rig lineup; (2) bark photos beside our `bark.png`, `bark-h.png` and `planks1.png`, each tiled 3x3 at 8x nearest-neighbour; (3) leaf photos beside our `leaves-large/small1/small2` multiplied by `#5a7a3a`, tiled 3x3 at 8x; (4) autumn photos beside the rig `-04-autumn` shot.

Caveats. (1) Rig shots are cluttered forest lineups: the tree under review stands among vanilla neighbours, so autumn colour per species is judged from the colour-map PNGs (sampled below) as much as from the shots. (2) Several reference photos are of Washington, BC and California trees; Oregon forms match. (3) Hex values are medians of cropped regions of sunlit photos, so read them as hue and value targets (plus or minus 10%), not exact. (4) Wood/plank colours come from knowledge plus the one fresh-cut alder photo, not from planks photographed in the set.

## Verdicts

| Species | Verdict | One-line reason |
|---|---|---|
| redalder | needs fixes | old tree is still a bare pole (38 to 73 blocks); bark is camouflage blotches, not smooth mottled alder bark |
| bigleafmaple | minor fixes | good leaf and crown; bark is banded brown/green stripes, not furrowed with moss patches |
| whiteoak | needs fixes | crown not broad enough for open-grown Oregon white oak, leaves read as blobs not lobes, bark has a repeating dark blob, planks too dark |
| madrone | needs fixes | crown reads as a conifer cone; bark has a regular column of pale blotches instead of peeling olive-green sheets (bark file mtime noted below) |
| cottonwood | needs fixes | bark is smooth wavy bands, real bark is deeply furrowed chunky ridges; crown fair |
| oregonash | minor fixes (judged as small/declining) | structure and autumn right; bark too contrasty and herringbone, leaves read as ferns |

## Season colour maps (sampled from the game PNGs, tint at two heights of the map)

| map (used by) | summer x=0.5 | x=0.7 | x=0.8 | x=0.88 | x=0.95 |
|---|---|---|---|---|---|
| seasonalBirch (bigleafmaple, cottonwood, oregonash) | #5B8600 | #84AD00 / #E6E80A | #9F7400 / #C5A602 | #865400 | #7A5B26 |
| seasonalOak (whiteoak) | #71A30B | #B9B307 | **#F08A02 / #FBA606** | #8E4E07 | #674000 |
| seasonalNeedles (redalder, madrone) | #657312 | #4E5815 | #6D7637 | #565E24 | #51592A / #2D3506 |

Real autumn from the photos: bigleaf maple goes golden-yellow to ochre-brown (#C5A04F crown highlights, #6F500E shade; leaves on the ground #D7A063 orange-tan); Oregon ash goes uniform clear gold-yellow (the Oregon Ash 08 photo); white oak goes dull olive-yellow then brown (#64632A leaf, #8D623A dead leaf); alder and madrone do not colour (madrone sheds old leaves in autumn, brown-tan #70503C litter). The Birch map matches maple, ash and cottonwood well; Needles correctly keeps alder and madrone olive. White oak is the one mismatch: Oak map at x 0.8 is #F08A02 bright orange, where the photos show #64632A to #8D623A. All vanilla summer greens are yellow-green (#5B8600 to #71A30B) where the photographed Oregon leaves are bluer and darker (alder #547648, maple #45834F, madrone #4C704F, cottonwood #3B4D26, oak crown #2F3A1E); that is the vanilla look and nothing here needs fixing, but it limits how dark any species can read.

Observation to verify, not a finding: `blocktypes/tree/*/leavesbranchy.json` carries no `climateColorMap`/`seasonColorMap` (only `leaves.json` does). Branchy leaves would then not follow the season map and may be the red-brown flecks on the alder and cottonwood tops in the autumn shots.

---

## redalder: needs fixes

Montage: `reference/photos/redalder/redalder-compare.jpg`. No autumn colour photo exists because alder has none; the catkin photo is not an autumn-colour photo.

**Silhouette and crown (priority 1).**
- Photos: forest alders are straight pale boles 60% clear with a small rounded crown on the top third (Coast Range stand); an open-grown tree (Sunnyside Blvd) is a broad rounded dome, width about 0.8 of its height, foliage nearly to the ground. Both forms are a dome, not a cone and not a lollipop on a bare pole.
- Ours: mature 30 m, crown 12 m wide, 355 blocks: the stand form, reads correctly as a tall alder with a dome (rig lineup centre tree). That is acceptable.
- Old: 38 blocks at preview index 2, 73 at index 0 (the seed depends on position), crown 3 m wide, a pole with a tuft, although the file now has `dieAt` 0.7 and `branchStart` 0.45. A senescent alder still carries a thin round crown with dead limbs. Suggest in `redalder-old.json`: trunk `branchWidthMultiplier` avg 0.34 to 0.55, `branchQuantity` avg 3 to 5, branch `widthLoss` 0.07 to 0.05 so limbs reach 5 to 6 blocks; aim for 150 blocks and 9 to 10 m wide. Re-run treepreview at several list positions to see the seed range.
- Optional: an open-grown variant (dome, 18 m tall, 14 m wide, branches from 30% of height) for the field and edge placements, since the sheet says alder colonises clearings.

**Bark (priority 2).** Photo: pale grey-white (about #B5B3A8 in light, #7C7A70 in shade) with fine darker mottling, thin horizontal lenticel dashes, and moss only in clumps at limb crotches and the base (#5F6B33). Ours (`bark.png` and `bark-h.png`): the right colour, grey about 160, but built from large soft-edged 6 to 10 px blotches in grey and green; tiled it looks like military camouflage and in `03-blocks` as a spotted concrete log. Fix: smooth mid-grey base `#A9A89E`; 15 to 20% irregular lichen patches `#C9CAC0`, 3 to 5 px (smaller than now); 10% shade mottling `#7C7A70`; 2 to 3 horizontal dashes per tile, 3 to 4 px long, `#55524A`; moss clumps `#5F6B33` on at most 8% of the tile, 3 to 5 px, clustered in one corner of the tile, not spread. Do not make it birch-white (180+) or add black bars, so it stays distinct from vanilla birch and aspen. Keep luminance std near 28 to 32.

**Leaves (minor).** Photo: broad ovate leaf with a toothed margin, dull blue-green `#547648`, pale underside. Ours: small narrow pointed leaves with dark outlines, mean 112. At 32 px they read as generic broadleaf, acceptable. Make 20% of the leaves a little broader (4x5 px ovals) and add the 8 to 10% light tips (max near 205).

**Autumn.** Seasonal Needles is right (stays olive, no colour). Correct choice, no change.

**Wood.** The fresh-cut photo is a vivid orange-red `#C0581E` heartwood fading to `#D7A47F`; the sheets say alder wood turns red-orange when cut. Ours `planks1` is tan (about `#C9A06A`). Optional: shift planks to `#C98E5E` with a warmer streak.

**Recognisable?** After the old-tree fix, yes: tall pale boles with a rounded crown reads as alder, including from the lineup. Today the pole with a tuft would read as a dead birch.

---

## bigleafmaple: minor fixes

Montage: `reference/photos/bigleafmaple/bigleafmaple-compare.jpg`.

**Silhouette.** Photos (Hoh Valley, Big Leaf Maples 5211): multi-stemmed, leaning trunks, long horizontal limbs draped in moss and licorice fern, a broad open crown, ragged. Ours: mature 20 m, 14 m wide, a V of three stems (454 blocks); old 26 m, 19 m wide, 911 blocks, broad. The old tree is now closer to the sheet's 1.0x crown. Good; no change. Optional: let the mature tree reach 17 to 18 m wide to match the broad crown in the stand photos.

**Bark (priority 1).** Photo: old trunk is vertically furrowed with long plates, warm orange-brown in the fissures (`#AA7C53` median, `#422209` deep furrow, ridge tops greyer `#898377`), with moss (`#6E7A33`) carpeting one side and the base. Young trunk is smooth grey-tan. Ours: regular horizontal bands of brown blocks separated by uniform green stripes, repeating every 16 px; it reads as a striped log, not furrows plus moss. Fix: lay out 3 to 4 vertical ridge columns 4 to 6 px wide with long 12 to 20 px tapering dark furrows between them (`#3E2A18`), ridge tops `#8A7A62`, fissure orange accent `#9A5E36` on 20% of furrow pixels, and move the moss into irregular patches `#6E7A33` on one side (about 25% of the tile, ragged edge, not a full-width stripe). Keep grey about 95 to 105.

**Leaves.** Photos: huge 5-lobed palmate leaves with long pointed lobes, bright to mid green (`#45834F` to `#959523` in sun). Ours: broad ivy-like 3-lobe shapes, filling the tile well; the size reads (the biggest leaf in the set). The lobes are shorter and blunter than real. Optional: sharpen the three upper lobe tips by 1 px and add a notch between them; raise `small1` contrast to std 34 (noted before). Cover and brightness are fine.

**Autumn.** Birch map: yellow `#E6E80A` to ochre `#9F7400`; photos: golden ochre `#C5A04F` with orange-tan ground litter. Match; the rig shot reads yellow-olive among neighbours. No change.

**Wood.** Real maple wood is pale cream-tan; ours `planks1` pale tan: fine.

**Recognisable?** Yes, by leaf size and broad mossy form; a player will identify it as a bigleaf maple.

---

## whiteoak: needs fixes

Montage: `reference/photos/whiteoak/whiteoak-compare.jpg`.

**Silhouette (priority 1).** Photos: an open-grown Oregon white oak (iNat 44237132) is a very broad low dome: trunk 2 to 4 m to the first fork, crown width about 1.3 to 1.5 times the height, heavy horizontal limbs, flat to round top, dark foliage. In stands (savanna photo, iNat 45199190) the form is similar with twisted moss-draped limbs. Ours: mature 19 m tall and 18 m wide, young 12 by 12, and the preview is a conical tree with a tall trunk part; only the old tree (24 m tall, 25 m wide) approaches the photo. Fix `whiteoak-mature.json`: keep height 15 to 17 m but spread: lower `branchStart` avg to about 0.18, raise `branchHorizontalAngle`/lower `branchVerticalAngle` avg to about 1.2 so limbs go out nearly horizontal, raise branch `branchWidthMultiplier` avg by 0.1, aim for crown 22 to 26 m wide and 700 to 800 blocks. Old: 20 to 22 m tall, 28 to 32 m wide.

**Bark (priority 2).** Photo: pale ash-grey `#B8B2A5` with warm brown-pink furrows (`#757250` / `#3B2E27` in shadow), big flat scaly plates, the lower trunk often paler; limbs carry moss `#6B7A2A`. Ours `bark.png` is the right grey (112) and colour, but a dark blob repeats at the same spot on a 16 px grid, so on a log it looks like a regular pattern of holes. Fix: break the repeat (offset or remove the blob, scatter 3 irregular shapes), add vertical furrow lines 1 px dark `#4B4238` 10 to 14 px long staggered by column, plate faces `#A8A296` with lit edge `#C9C3B4`. Keep moss strokes but make them thinner and fewer.

**Leaves (priority 2).** Photos: deep-lobed leaves (3 to 4 rounded lobes each side), dark glossy green (`#656D4B` to `#2F3A1E` in crown), 8 to 15 cm; crown from afar a dark blue-green mass. Ours: leaves read as notched blobs, pairs of rounded shapes, still not obviously oak. Make each leaf a clear oak outline: elongated 5x9 px with 2 notches per side 1 to 2 px deep, a 1 px mid-vein highlight `#8CB04C`. Mean 118, max 205, std 38 (as before). Cover around .55.

**Autumn (priority 3).** Photos: leaves go olive-yellow with brown tips (`#64632A`) then dry brown (`#8D623A`); the real tree is a muted bronze-brown, not orange. Oak map at x 0.8 is `#F08A02` to `#FBA606` (bright orange) then `#8E4E07` brown. The rig shot shows orange-copper crowns identical to blackoak. Closest alternatives: seasonalLarch (bright yellow, no), seasonalNeedles (no colour, no). Keep seasonalOak: it ends in the right brown and the orange peak is brief; acceptable, as before.

**Wood.** White oak heartwood is a light tan-brown (about `#B58A55`); our `planks1` is a dark chocolate brown (`#7A4E28`), darker than the vanilla oak planks beside it. Lighten to `#B08850` with `#8E6A3C` seams.

**Recognisable?** The crown dome would do it if made broader; at present a player would read it as a generic oak, which is acceptable but loses the signature Willamette-Valley savanna look (wide, low, sprawling).

---

## madrone: needs fixes

Montage: `reference/photos/madrone/madrone-compare.jpg`. Bark files reviewed last, `assets/realworld/textures/block/tree/madrone/bark.png`, `bark-h.png`, `debarked.png`, `treetrunk.png` all have mtime **2026-12-05 00:28:08 -0800**, read at about 01:05 the same day. If the other agent's rework landed after that, repeat only the bark paragraph.

**Silhouette (priority 1).** Photos: madrone is crooked and leaning, with a trunk that forks low and twists, a few heavy limbs that curve outwards and up, and an irregular dome crown with gaps; open-grown (coastal) trees are wider than tall with the orange limbs visible. Stand trees are straighter but still lean and fork at 40 to 60% height. Ours: young, mature and old all read as a straight central trunk with symmetric branches, a Christmas-tree cone (old tree: 26 m tall, 24 m wide, 857 blocks, triangle with a tall straight spar in the middle). Fix: in `madrone-mature.json` and `-old.json` add a second trunk entry (or raise the trunk's `branchVerticalAngle` avg to about 1.0 and `branchHorizontalAngle` variance) so the top breaks into 2 to 3 leaders, give the trunk `widthloss` 0.12 and a lean via vertical angle variance 0.25, start branches at 0.3, and cap height at 18 to 20 m (the sheet says seldom over 34, most 15 to 25 m). Crown width roughly equal to height in the open.

**Bark (priority 2).** Photo (young peeling): smooth terracotta `#945324` with light `#D5AD66`, curling peeled sheets exposing an olive-green to yellow-green underbark (about `#A69A4A`), darker maroon-brown scaly plates `#4E351B`; the old lower trunk is dark grey-brown scaly `#756968` with orange patches above. Ours `bark.png`: a good terracotta base `#B3552A`-ish but with pale tan blotches `#D6B97A` stacked in one vertical column with an even pitch (every 16 px), and `bark-h.png` the horizontal version with identical blotches; it looks like a column of dashes. Fix: scatter 4 to 6 peel shapes per tile at irregular positions, each a curling diagonal 6 to 10 px long with an olive-green fill `#9A9248`, a light edge `#D8B070` on its upper side and a dark shadow `#3A1A0C` on its lower; keep the terracotta base `#94532B` with a gentle 1 px vertical streak; add maroon plates `#6A3426` as short 4 to 6 px flakes on 10% of the area. Do not put two peel shapes in the same x column.

**Leaves.** Photos: oval, leathery, dark glossy green (`#4C704F`), pale grey-green underside, new growth lighter and bluer; leaf 7 to 15 cm, pointed. Ours: neat oval pointed leaves; the shape reads. They are dark (mean 98): matches the species. Fine, keep, plus the 8% highlight tips.

**Autumn.** seasonalNeedles: olive, no colour change; photos: evergreen with old leaves shedding to brown-tan `#70503C` litter. Correct; the rig shot shows dark olive crowns. Optional: nothing.

**Wood.** Madrone wood is pinkish tan to orange-brown; ours `planks1` red-brown `#8A4A2A`: slightly too dark and red; `#B07B52` with pink `#C98A62` seams would read better.

**Recognisable?** The orange bark is the signature and the base colour is right; the cone silhouette and the column-of-dashes bark pattern would not be recognised as madrone by an Oregonian until fixed.

---

## cottonwood: needs fixes

Montage: `reference/photos/cottonwood/cottonwood-compare.jpg`. Autumn photo: Fall Cottonwoods, Girdwood (Alaska, same species).

**Silhouette.** Photos: tall, straight trunk, an open crown of upright, gently ascending limbs; old trees (the very-early-spring photo) have massive forked trunks with a huge spreading crown. Stand photos show the narrow, tall oval crown of river trees. Ours: young 26 m / 11 m, mature 33 m / 17 m (740 blocks), old 40 m / 23 m (1319 blocks): proportion matches the photos. No change.

**Bark (priority 1).** Photo (old bark): deeply furrowed chunky ridges, long vertical flat-topped plates 3 to 5 px wide in tan-grey `#B89A6A` tops with near-black fissures `#2A1E12` (overall median `#6F5F45`), broken horizontally in short, irregular cross-cracks, with orange-tan lichen flecks. Ours `bark.png`: smooth wavy vertical bands in pink-grey, lacking fissures; `bark-h.png` wavy horizontal bands with dark bubbles; it reads as woodgrain, not bark. Fix: replace with vertical plates (3 to 5 px wide, 8 to 16 px long, ends staggered) in `#A58B5E` with lit top edge `#C2A97C`, separated by 1 to 2 px fissures `#2E2418`, add 2 px cross-cracks at random, 6% `#B07A3A` lichen flecks. Overall mean grey about 90, std 38; warmer than now (earlier review said bark too cold; this agrees).

**Leaves.** Photos: heart-shaped (cordate) to broadly ovate, pointed, dark green above `#3B4D26`, pale below with a white midrib. Ours: heart shapes with a visible notch, good; reads as poplar. No change; mean 138 is brighter than the real dark leaf, so cottonwood will look lighter than the oaks: acceptable for a riparian tree whose leaves flutter and flash pale.

**Autumn.** Photo: a clear gold-yellow canopy (about `#C4A530` in the lit crowns) over dark trunks. Birch map: yellow `#E6E80A` to ochre `#9F7400`; matches. The rig shot shows the cottonwood crowns green-olive with red-orange patches, which the Birch map cannot produce (its reds do not exist), so those flecks are probably the untinted branchy leaves (observation above) or neighbours. Worth one check; the map itself is right.

**Wood.** Cottonwood is pale, nearly white; ours `planks1` pale cream: good.

**Recognisable?** After the bark fix, yes: heart-shaped leaves on a tall pale-yellow autumn tree with chunky bark beside a river.

---

## oregonash: minor fixes (judged as small, declining)

Montage: `reference/photos/oregonash/oregonash-compare.jpg`. The generator set (young 8 m / mature 18 m / old 21 m / snag 16 m with 26 blocks) fits the emerald-ash-borer brief: a thinning crown, a dead snag.

**Silhouette.** Photos: a healthy tree is a rounded crown on a short thick trunk with limbs from about 3 m; wild trees in the wet understorey (Oregon Ash 01) are sparse, with thin foliage and pale dead twigs: exactly what the declining tree should look like. The mature and old previews (370 and 308 blocks) already show an open, ragged crown; 8 m young is a bush. Keep. Consider the snag as 4 to 6 per hundred ash.

**Bark (priority 1).** Photo: grey-brown, shallowly furrowed into low interlacing ridges, flat and mossy on old trunks (moss `#6B7D3A`; overall `#7A7060` with fissures `#3E382E`). Ours `bark.png`: a herringbone/zigzag in near-black `#1E1A14` and tan, contrast far above the photo; it reads as a woven basket. Fix: base `#7A7060`, ridges `#8E8472` lit, fissures `#4A4338` (not black), diamond cells of 5 to 7 px, 12% moss `#6B7D3A`; reduce std to about 28.

**Leaves (priority 2).** Photos: pinnate leaves with 5 to 7 broad ovate leaflets of 6 to 12 cm, light green `#6E9E5A`, hanging samara clusters pale. Ours: narrow feather-like sprigs of tiny leaflets (at 8x they read as fern fronds). A pinnate shape is right, but the leaflets are far narrower than real. Make the leaflets broader, 3x4 px ovals, 5 to 7 per rachis, and fewer sprigs (leaves-large) so that cover is near .50; keep the 6 lone pixels away. Colour fine.

**Autumn.** Birch map; photo (Oregon Ash 08): full clear gold-yellow crown `#D8A722`; matches (Birch is already the mapped colour). The rig shot is cluttered with oranges from neighbouring species; ash itself should read yellow. No change.

**Wood.** Ash wood is light tan to pale brown; ours `planks1` tan: fine.

**Recognisable?** In its declining form it is a thin pinnate-leaved tree with pale mossy bark in the riparian zone; recognisable to a botanist, generic to others, which is the right outcome for a minor species.

---

## Priority list across the six

1. redalder-old crown (38 to 73 blocks, bare pole) and the camouflage alder bark.
2. madrone crown shape (cone to crooked forked) and bark peel pattern.
3. whiteoak crown breadth (low, wide dome) and leaf outline; bark repeating blob; planks too dark.
4. cottonwood bark (chunky furrows, not bands).
5. bigleafmaple bark (furrows + irregular moss, not stripes).
6. oregonash bark contrast and broader leaflets.
7. whiteoak autumn orange is too bright (muted bronze in photos); verify `leavesbranchy.json` season maps.

## Photo sources (used in the montages)

Each folder `reference/photos/<species>/SOURCES.md` lists every downloaded file; the montage files below are the used subset.

### redalder

Montage: `reference/photos/redalder/redalder-compare.jpg`

| role | URL | author | licence |
|---|---|---|---|
| silhouette, open-grown | https://commons.wikimedia.org/wiki/File:Red_alder,_Sunnyside_Blvd.jpg | Rosewoman from Seattle WA, USA | CC BY 2.0 |
| bark | https://commons.wikimedia.org/wiki/File:Alnus_rubra_(Red_alder)_with_moss_and_lichen_-_Flickr_-_brewbooks.jpg | brewbooks from near Seattle, USA | CC BY-SA 2.0 |
| fresh-cut wood colour | https://commons.wikimedia.org/wiki/File:Alnus_rubra_28199.JPG | Walter Siegmund | CC BY 2.5 |
| leaves (herbarium) | https://commons.wikimedia.org/wiki/File:Red_Alder_(50669460743).jpg | YVC Biology Department | CC BY 2.0 |
| leaves | https://commons.wikimedia.org/wiki/File:Red_alder_leaves.jpg | ? | Public domain |
| stand | https://commons.wikimedia.org/wiki/File:Coast_Range_Trees_(Lincoln_County,_Oregon_scenic_images)_(lincDA0018b).jpg | Gary Halvorson, Oregon State Archives | Attribution |
| bark/old trunk | https://commons.wikimedia.org/wiki/File:Alnus_rubra_(Red_alder)_near_Chenuis_Falls_Trail_-_Flickr_-_brewbooks.jpg | brewbooks from near Seattle, USA | CC BY-SA 2.0 |

### bigleafmaple

Montage: `reference/photos/bigleafmaple/bigleafmaple-compare.jpg`

| role | URL | author | licence |
|---|---|---|---|
| leaves | https://commons.wikimedia.org/wiki/File:Acer_macrophyllum_1199.jpg | Angilbas at English Wikipedia | Public domain |
| leaves | https://commons.wikimedia.org/wiki/File:Acer_macrophyllum_RF.jpg | Robert Flogaus-Faust | CC BY 4.0 |
| stand | https://commons.wikimedia.org/wiki/File:Acer_macrophyllum_in_Hoh_ValleyB.jpg | WolfmanSF | CC BY-SA 3.0 |
| bark (old) | https://commons.wikimedia.org/wiki/File:Acer_macrophyllum_bark_7532.jpg | Walter Siegmund (talk) | CC BY 2.5 |
| bark (young vs old) | https://commons.wikimedia.org/wiki/File:Bigleaf_Maple_Bark.jpg | Allyzilla | CC0 |
| autumn leaves | https://commons.wikimedia.org/wiki/File:Acer_macrophyllum_foliage_Portland.jpg | Sarah McD from Portland, OR, USA | CC BY 2.0 |
| autumn colour | https://commons.wikimedia.org/wiki/File:Autumn_Colors,_Rogue_River_(49248459043).jpg | BLM Oregon & Washington | Public domain |
| autumn leaf litter | https://commons.wikimedia.org/wiki/File:Maple_everywhere.jpg | Gaoyuan | CC BY-SA 3.0 |
| mossy bole | https://commons.wikimedia.org/wiki/File:Acer_macrophyllum_6359.jpg | Chris Light | CC BY-SA 4.0 |
| trunk/crown from below | https://commons.wikimedia.org/wiki/File:Tall_bigleaf_maple.JPG | Jsayre64 | CC BY-SA 3.0 |
| silhouette/mossy limbs | https://commons.wikimedia.org/wiki/File:Big_Leaf_Maples_5211.jpg | Chris Light | CC BY-SA 4.0 |

### whiteoak

Montage: `reference/photos/whiteoak/whiteoak-compare.jpg`

| role | URL | author | licence |
|---|---|---|---|
| leaves summer | https://commons.wikimedia.org/wiki/File:Quercus_garryana_1_(brewbooks).jpg | J Brew | CC BY-SA 2.0 |
| old limb with moss | https://commons.wikimedia.org/wiki/File:Quercus_garryana_Cowichan_2.jpg | Tim Gage from Vancouver, Canada | CC BY-SA 2.0 |
| silhouette, coastal | https://commons.wikimedia.org/wiki/File:Garry_Oak_(7743625120).jpg | David Stanley from Nanaimo, Canada | CC BY 2.0 |
| dead autumn leaves | https://commons.wikimedia.org/wiki/File:Quercus_garryana_9883.JPG | Walter Siegmund | CC BY 2.5 |
| leaves, dark glossy | https://commons.wikimedia.org/wiki/File:Quercus_garryana_(Oregon_white_oak)_-_Flickr_-_brewbooks.jpg | brewbooks from near Seattle, USA | CC BY-SA 2.0 |
| autumn leaf | https://commons.wikimedia.org/wiki/File:Quercus_garryana_(306337146).jpg | The Marmot from USA | CC BY 2.0 |
| stand and trunk bark | https://commons.wikimedia.org/wiki/File:Savanna_Oregon_oak_buttercup_BLM.jpeg | U.S. Bureau of Land Management | Public domain |
| silhouette, open-grown | https://commons.wikimedia.org/wiki/File:Oregon_white_oak_imported_from_iNaturalist_photo_44237132_on_5_February_2024.jpg | (c) Ed Alverson, some rights reserved (CC BY) | CC BY 4.0 |
| stand/forest-grown form | https://commons.wikimedia.org/wiki/File:Oregon_white_oak_imported_from_iNaturalist_photo_45199190_on_5_February_2024.jpg | (c) Ed Alverson, some rights reserved (CC BY) | CC BY 4.0 |

### madrone

Montage: `reference/photos/madrone/madrone-compare.jpg`

| role | URL | author | licence |
|---|---|---|---|
| silhouette, coastal | https://commons.wikimedia.org/wiki/File:Arbutus_menziesii_5822.JPG | Walter Siegmund (talk) | CC BY-SA 3.0 |
| leaf litter (autumn shed) | https://commons.wikimedia.org/wiki/File:Arbutus_menziesii-8.jpg | Eugene Zelenko | CC BY-SA 4.0 |
| bark, old dark scaly | https://commons.wikimedia.org/wiki/File:Arbutus_menziesii_Bark_Huckleberry_Preserve_CA_1.jpg | Awinch1001 | CC BY 4.0 |
| bark, young peeling | https://commons.wikimedia.org/wiki/File:Pacific_Madrone_Arbutus_menziesii_Closeup_2816px.jpg | Original photo by and (c)2007 NaJina McEnany. Photo prepared by User:Ram-Man. Used by perm | GFDL 1.2 |
| leaves | https://commons.wikimedia.org/wiki/File:Pacific_madrone_(Arbutus_menziesii)_7587.jpg | Chris Light | CC BY-SA 4.0 |
| new leaves | https://commons.wikimedia.org/wiki/File:Arbutus_menziesii-12.jpg | Eugene Zelenko | CC BY-SA 4.0 |
| silhouette, Oregon | https://commons.wikimedia.org/wiki/File:Pacific_madrone_in_Oregon.JPG | Jsayre64 | CC BY-SA 3.0 |
| bark mixed | https://commons.wikimedia.org/wiki/File:Madrone_Bark,_New_River_ACEC_(15517480657).jpg | BLM Oregon & Washington | Public domain |
| stand | https://commons.wikimedia.org/wiki/File:Arbutus_menziesii_Big_Sur.jpg | josh jackson | CC BY 2.0 |

### cottonwood

Montage: `reference/photos/cottonwood/cottonwood-compare.jpg`

| role | URL | author | licence |
|---|---|---|---|
| silhouette, mature | https://commons.wikimedia.org/wiki/File:Populus_trichocarpa_05897.JPG | ? | CC BY 2.5 |
| bark (old) | https://commons.wikimedia.org/wiki/File:Populus_trichocarpa_Bark_(3440743101).jpg | Axel Kristinsson from Reykjavík, Iceland | CC BY 2.0 |
| leaf | https://commons.wikimedia.org/wiki/File:Populus_trichocarpa_leaf_closeup.jpg | Thayne Tuason | CC BY-SA 4.0 |
| leaves | https://commons.wikimedia.org/wiki/File:Mono_Lake_-_Populus_trichocarpa_next_to_Lee_Vinning_Creek_-_branch_and_leaves.JPG | Daniel Mayer (mav) | CC BY-SA 3.0 |
| autumn colour | https://commons.wikimedia.org/wiki/File:Fall_Cottonwoods,_Girdwood.jpg | U.S. Department of Agriculture | CC BY 2.0 |
| silhouette, old tree | https://commons.wikimedia.org/wiki/File:Populus_trichocarpa_old_growth_tree_in_very_early_spring.jpg | Thayne Tuason | CC BY-SA 4.0 |
| stand | https://commons.wikimedia.org/wiki/File:Black_cottonwood_8139.jpg | Chris Light | CC BY-SA 4.0 |
| riparian stand | https://commons.wikimedia.org/wiki/File:Populus_trichocarpa_in_the_flooded_Columbia_River.jpg | Thayne Tuason | CC BY-SA 4.0 |

### oregonash

Montage: `reference/photos/oregonash/oregonash-compare.jpg`

| role | URL | author | licence |
|---|---|---|---|
| leaflets | https://commons.wikimedia.org/wiki/File:Ore_Ash_(Fraxinus_latifolia)_4080.jpg | Chris Light | CC BY-SA 4.0 |
| healthy tree/trunk | https://commons.wikimedia.org/wiki/File:Fraxinus_latifolia_JPG1A.jpg | Jean-Pol GRANDMONT | CC BY 3.0 |
| leaves and samaras | https://commons.wikimedia.org/wiki/File:Oregon_Ash,_Oregon_17.jpg | born1945 from Hillsboro, Oregon, USA | CC BY 2.0 |
| autumn colour | https://commons.wikimedia.org/wiki/File:Oregon_Ash,_Oregon_08.jpg | born1945 from Hillsboro, Oregon, USA | CC BY 2.0 |
| wild form, sparse | https://commons.wikimedia.org/wiki/File:Oregon_Ash,_Oregon_01.jpg | born1945 from Hillsboro, Oregon, USA | CC BY 2.0 |
| old trunk with moss | https://commons.wikimedia.org/wiki/File:Oregon_Ash,_Oregon_05.jpg | born1945 from Hillsboro, Oregon, USA | CC BY 2.0 |

