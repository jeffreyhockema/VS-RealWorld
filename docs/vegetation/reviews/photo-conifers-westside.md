# Photo review: westside conifers (douglasfir, westernhemlock, redcedar, sitkaspruce, grandfir, noblefir)

Pass 2026-12-05. Compares the current assets with real photos (Wikimedia Commons, 5-9 per species; local copies in `reference/photos/<species>/`, gitignored, each with a SOURCES.md). Earlier written-sheet reviews: `douglasfir.md`, `conifers-westside.md`. No asset edited, no game run (existing in-game shots from `wc/rig3/species-conifers-wc` and `tf-rig6/framework-douglasfir` were enough).

Method: montage per species (silhouette photo vs in-game shot or treepreview; bark photo vs our `bark.png` tiled 3x3 at 8x nearest; foliage photo vs `leaves-large/small1/small2` multiplied by `#5a7a3a`, plus `branch.png`). Photo hex values are medians of hand-picked crops (lit bark, shaded furrows), so treat them as +-10% in each channel: lighting, moss and lichen shift them. Montage images are 1560 px wide; transparent leaf pixels show as black.

Measured on current textures (this pass):

| | bark mean | bark dark 10% | bark light 10% | bark std | leaves-s1 max / cover | treetrunk end mean | planks1 mean |
|---|---|---|---|---|---|---|---|
| douglasfir | #6e4a37 | #1b100b | #ae8d76 | 39 | 206 / .56 | #9a6944 | #9b5f37 |
| westernhemlock | #5a4a3b | #0f0a0a | #897660 | 33 | 215 / .57 | #997a5e | #a57a57 |
| redcedar | #593f30 | #2a1b14 | #95715a | 32 | 221 / .60 | #8f6146 | #9f6a4a |
| sitkaspruce | #695756 | #332628 | #a8a19d | 35 | 237 / .61 | #b09d82 | #c7a982 |
| grandfir | #705c4e | #3d2c24 | #a69b8f | 34 | 215 / .61 | #ad9479 | #bd9d79 |
| noblefir | #77615b | #3c2d2b | #ada39d | 35 | 237 / .57 | #ae9278 | #bf9a77 |

Since the first reviews the leaf highlight caps and bark contrast were fixed (max grey 206-237, bark std 32-39), so those old issues are mostly closed. What the photos show are different problems: bark colour and pattern type, and crown architecture.

## Cross-species findings (photos vs ours)

1. **Bark hue is too orange/saturated for Douglas-fir and cedar, and the firs and spruce are cobblestone.** Real bark in the Pacific Northwest is desaturated: mostly grey-brown with olive/lichen casts; red only in fresh fissures and on cut faces. Ours: Douglas-fir `#6e4a37` and cedar `#593f30` are chocolate/orange; spruce, grand fir and noble fir have rounded cells with mortar lines, which in game (3c/4c/5c) read as vanilla cobblestone, not bark.
2. **Crowns are all one dense cone; real crowns are layered and open.** Photos show whorled tiers with visible gaps (noble fir, Douglas-fir tops), long horizontal-to-drooping limbs (spruce, hemlock, cedar), and a crown that is a small fraction of the height on old trees with a clean bole. In game, the Douglas-fir crowns are lollipops on poles (01-lineup) and the others are solid Christmas-tree cones with no internal gaps. The generator can only approximate this (see per-species parameter notes).
3. **Foliage reads well at the 32 px standard** for hemlock, cedar, grand fir and noble fir (spray-shaped clusters); spruce and Douglas-fir leaf textures are still noise-like (see below). Greens: photos of needles in sun are `#7c8b49` / `#a0b96d` highlights over `#2b3d0e`-`#2f3716` mid-tones (yellow-green, very dark in shade). Blue casts only appear on noble fir (`#62807f` / `#425b5f`) and on silvery undersides of grand fir/hemlock (`#aabcb1`). With `#5a7a3a` tint our leaves come out a plausible dark olive; no colour change needed except the blue species (see sitka/noble).
4. **Wood**: not checked against photos (no usable cut-face photos); previous review stands.

---

## douglasfir: needs fixes

Photos: 04 young crown, 06 young tree with drooping sprays, 08 old-growth boles (Mt Hood), 07 old growth (Mount June, Oregon), 02 young bark, 05 foliage, 03 look-up of a coast bole, 01 wind-pruned shore tree, 09 trunk. Montage: `reference/photos/douglasfir/douglasfir-compare.jpg`.

What the photos show: a very long, straight, tapering bole; old bark is dark and deeply furrowed, grey-brown not red: ridges flat-topped and wide (4-8 cm), furrows deep and near black, median in shade `#514337` (dark furrows near `#1a1008`, lit ridges `#8a7565`); young trees have smooth grey bark `#867f83` with horizontal resin blisters and reddish cracks. Branches in the crown droop with upturned tips; the foliage is bright yellow-green fresh growth (`#829a8e` pale, `#567059` dark in the one photo, lit sprays up to `#8fae5a`-ish) with a feathery drooping spray habit. Crown top is a leafy, pointed leader with ragged whorls that go out horizontally, then droop; old trees have a rough, irregular crown.

Fixes, in priority order:
1. **Crown is a lollipop** (01-lineup: spherical blob on a 35 m bare pole). The reference photos have a conical-to-irregular crown that tapers to a leafy leader, with branch tiers visible. Parameters (`douglasfir-mature/old.json`): lower `branchStart` avg to about 0.45-0.5 (old) so the crown is 50% of the height; widen branch spread at the bottom (`branchWidthMultiplier` start higher than the top: factor going negative along the length, i.e. a cone, not a ball); keep `dieAt` so the top ends in leaves. Check with treepreview that the widest point is at about 1/3 down from the crown base, not at the middle.
2. **Bark pattern is a braided herringbone** (diagonal woven look); real bark is vertical, with flat ridges separated by deep, near-vertical, slightly wandering furrows. Pattern: ridges 4-6 px wide, 12-24 px long, offset between columns, 1-2 px furrows in `#1a1008` that join and split; ridge faces `#5a4838` mean with a lighter top edge `#8a7565` on ~15% of pixels. No diagonal strokes.
3. **Bark colour**: shift from `#6e4a37` to a less red mean: about `#5a4535` (mean), furrows `#1a1008`, ridge light `#8a7565`; keep a few `#7a4a32` red-brown flecks (about 5%) for the inner cork showing in fissures, which is where the red comes from in real trees. Young variant is not possible without a second texture; skip.
4. **Leaf texture**: still the least feather-like of the group; real sprays are 2-3 px-wide midrib lines with short needles at 45 degrees, drooping. Match hemlock/cedar's spray look (the hemlock `leaves-large` is a better model) instead of blotchy clumps.
5. Optional: base flare is slight in photos; no change.

Keep: heights, clear bole, planks, darkest-yellowest conifer role.

Sources (all Wikimedia Commons; local files `reference/photos/douglasfir/NN.jpg`, details in its SOURCES.md):
- 04: Chris Light, CC BY-SA 4.0, https://commons.wikimedia.org/wiki/File:Douglas-fir_top,_Lakeland_Hill,_Pierce_County,_Washington_7446.jpg
- 06: Daniel Mayer, CC BY-SA 3.0, https://commons.wikimedia.org/wiki/File:Douglas_Fir_in_Lassen_VNP-750px.JPG
- 08: U.S. Forest Service Pacific Northwest Region, public domain, https://commons.wikimedia.org/wiki/File:Mt_Hood_National_Forest,_douglas_fir_old_growth_(37051406541).jpg
- 07: Jsayre64, CC BY-SA 3.0, https://commons.wikimedia.org/wiki/File:Mount_June_old-growth,_Oregon.JPG
- 02: Chris Light, CC BY-SA 4.0, https://commons.wikimedia.org/wiki/File:Bark_3670.jpg
- 05: Mav (en.wikipedia), CC BY-SA 3.0, https://commons.wikimedia.org/wiki/File:Douglas_Fir_branch-750px.JPG
- 03: Bernini123, CC0; 01: Shantham11, CC BY-SA 4.0; 09: Wsiegmund (assumed), CC BY 2.5.

Montage: `reference/photos/douglasfir/douglasfir-compare.jpg`

---

## westernhemlock: minor fixes

Photos: 05 whole tree with nodding leader, 09 drooping leader close-up, 03 Hoh stand (moss, curved trunks), 04 old-growth base, 08 old bark, 01 young bark, 02 foliage with cone, 06 spray from above/below. Montage `reference/photos/westernhemlock/westernhemlock-compare.jpg`.

Photos show: narrow spire crown with a pronounced nodding (curved-over) leader, short drooping lateral branches, feathery flat sprays of short needles of two lengths in one plane, dark green above (`#2b3d0e` in shade, `#758568` lit) and silvery-white below (`#aabcb1`). Bark: grey-brown, rather thin, flat, scaly ridges with narrow vertical fissures; old trunks are grey in sun (`#8a8a81` lit, dark furrows `#26251d`), brown in shade (`#33322d`); young bark paler and smoother (`#777359` with moss).

Our state: in-game silhouette (1a) is good: narrow dense cones at the right proportions, reads as hemlock/spruce spire. Foliage texture (fine wisps) matches the photos' feathery sprays well.

Fixes:
1. **Bark pattern**: ours is a dashed/L-shaped grid of short black segments (reads as brick or Tetris, in game 1c is masonry). Photo: long vertical flat-topped ridges 3-5 px wide, 16-32 px long, separated by 1 px darker lines that run mostly vertically and break only occasionally; ridge colour grey-brown `#6a5f52`, lit edge `#8a8a81` on 10-15% of pixels, furrow `#26251d`. Drop horizontal connector dashes (that is the L-shapes).
2. **Drooping leader/branches**: silhouette lacks the nodding top. Cheapest: end the trunk with a thin short top whose last 2-3 blocks lean (not possible in treegen) - skip; instead increase lower branch droop (gravityDrag 0.1 -> 0.18) as before so the lower tiers hang.
3. **Bark colour** is fine (`#5a4a3b`), slightly warm; could move 5% towards grey (`#575047`).

Keep: crown form, spray texture, cover 57%.

Sources (Commons): 05 `Old Western Hemlock.jpg`, 09 `Western Hemlock Blue Sky.jpg`, 03 `Hoh rain forest trees.jpg`, 04 `Old Growth Western Hemlock.jpg`, 08 `Western Hemlock Bark.jpg`, 01 `Bark 5537.jpg`, 02 `Hemlock foliage and cone.jpg`, 06 `Tsuga heterophylla foliage cones Change Creek.jpg`, 07 `Well-formed Western Hemlock.jpg`. Authors, licences (CC BY / CC BY-SA / PD) and page URLs: `reference/photos/westernhemlock/SOURCES.md`.

Montage: `reference/photos/westernhemlock/westernhemlock-compare.jpg`

---

## redcedar (western redcedar): needs fixes

Photos: 09 old tree (thin crown, long bole), 03 fluted buttressed base, 04 grove (Liberty Lake), 01 and 06 bark, 05 scale sprays, 02 drooping sprays. (Walbran old-growth and Wells Gray branch photos were not kept: download failed.) Montage `reference/photos/redcedar/redcedar-compare.jpg`.

Photos show: huge tapering, fluted trunk flaring at the base; very long clear bole; crown small, open, with drooping then upturned J-shaped limbs and irregular dead tops with silver snags; foliage flat, glossy yellow-green sprays (`#2f3716` mid, `#a0b96d` highlights; in shade blue-grey green `#738573`), pendulous. Bark: fibrous, long thin vertical strips and ridges, silver-grey (`#80807e`) on old trees, pinkish grey-brown on others (`#736c69` lit, `#6d6a68`), shaded furrows `#3a3333`-`#3b3530`, pale ridges `#958d8d`. Not dark chocolate.

Our state: mature/old (2a): compact dense cone with a point and a clear stub at the top, crown starts low; no flare, no thin open crown. Bark: correct stringy vertical pattern but chocolate brown with bright white streaks that look like highlights painted on.

Fixes:
1. **Bark colour**: desaturate and lighten the mid: mean `#593f30` -> `#6a5448`; furrows `#3a2f2a`; ridge light `#958d8d` rather than the `#95715a` salmon. Remove the isolated bright vertical lightning streaks (single 1 px lines of near white); strands should vary 10-15% in tone only. Keep the vertical stringy structure. An optional silver-grey second tone for old tree trunks `#80807e` is not feasible with one texture; compromise mean toward grey-brown.
2. **Crown**: old cedar is mostly bole with a modest crown; in game the cone is too full and uniformly dense. Raise `branchStart` for old to 0.35 (not 0.25 from the earlier review: photos show a clearer bole than that) and cut `branchQuantity` so the crown is more open; keep droop (higher gravityDrag on lower branches). Add the flared 2x2 base if the framework allows (earlier sheet says it does); photo 03 shows the flare reaching 3-4 m up.
3. **Leaf texture** is a good match for the dangling flat scale-sprays; shorten the longest strokes slightly as the earlier review said. No colour change.

Sources (Commons; details in `reference/photos/redcedar/SOURCES.md`): 09 `Western redcedar.jpg` (Bernini123, CC0); 03 `Giant Western Redcedar in South Whidbey State Park.jpg` (Jtmorgan, CC BY-SA 3.0); 04 `Liberty Lake Loop Redcedar Grove.jpg` (T85cr1ft19m1n, CC0); 01 `Bark 3283.jpg`, 06 `Thuja plicata bark, West Hylebos, Washington 5160.jpg`, 02 `Foliage 3282.jpg` (Chris Light, CC BY-SA 4.0); 05 `Thuja plicata RF.jpg` (Robert Flogaus-Faust, CC BY 4.0).

Montage: `reference/photos/redcedar/redcedar-compare.jpg`

---

## sitkaspruce: needs fixes

Photos: 05 tall tree near Tolovana, OR; 02 wind-shaped coast trees (Fourmile Creek, Coos Bay); 07 Cape Meares stand; 09 coast bluff; 01 giant stump near Klootchy Creek; 04 bark; 03 branch with lichen; 06 and 08 needles. Montage `reference/photos/sitkaspruce/sitkaspruce-compare.jpg`.

Photos show: a straight, slightly tapered bole, clean for 2/3 of the height in stands, grey-brown and heavily lichened; open-grown/coast trees have wide spreading limbs with flat tops. Bark: thin, curling, flaky plates with irregular rounded edges, grey-olive (`#72726c` median, dark furrows `#1b191e`, light plates `#bcbebb`; lichen makes it pale green-grey). Needles: stiff, sharp, 4-sided, bright green (`#7c8b49`) to blue-green (`#555542` shade), arranged all around the twig, with orange-brown pegs on the twig. Crowns are broad and irregular with long horizontal limbs and sweeping tips.

Our state (3a): neat dark cone-in-tiers, good height; bark is a pinkish-purple cobblestone `#695756` of 6-8 px cells with dark mortar and white highlights; leaves are 1 px static noise (mean and max 237, std high) with ice-white highlights.

Fixes:
1. **Bark**: the cells are the problem. Make it flaky plates: horizontal-ish overlapping plates 6-10 px wide, 3-5 px tall, rising irregularly in vertical columns, with a darker `#2a2828` gap on the lower edge of each plate (not around it) and plate faces in grey-olive `#72726c` with `#8a8a82` highlight on 15% of pixels and a few pale green-grey lichen pixels `#8f9a85` (5%). Drop the purple (mean `#695756` -> `#625f58`); the first review's purple was from a written sheet, the photos are olive-grey.
2. **Leaves**: replace the static speckle by 2-3 px radial bursts (a bright centre and 4-6 spokes 3-5 px long) as before; cap max grey 215 (now 237); aim mean 115-125. Needle colour: not blue; real is olive-to-bright green, only the cold light looks blue. Use the default tint, do not push a blue cast.
3. **Crown**: add a wider, flatter open crown for open-grown/old: `branchVerticalAngle` toward 1.57 with small positive `Evolve`, and cut the foliage density in the lower tiers so the horizontal limbs show; old size should have the crown at about 1/3 of height.

Sources (Commons; `reference/photos/sitkaspruce/SOURCES.md`): 05 `Picea sitchensis Tolovana Park Oregon.jpg`; 02 `Picea sitchensis, Fourmile Creek, Coos Bay, Oregon 1.jpg`; 03 `... Oregon 3.jpg`; 07 `Sitka Spruce grove - Cape Meares - Oregon USA.jpg`; 09 `Sitka spruce on the undercut bluff above the surf, Cape Lookout State Park, Oregon.jpg`; 01 `Klootchy Creek County Park.jpg`; 04 `Picea sitchensis (Sitka Spruce) bark, Auchinleck, East Ayrshire, Scotland.jpg` (Scottish tree, bark pattern only); 06 `Sitka Spruce Needles with ruler for scale.jpg`; 08 `Sitka spruce needles - Flickr - brewbooks.jpg`. Authors and licences in SOURCES.md.

Montage: `reference/photos/sitkaspruce/sitkaspruce-compare.jpg`

---

## grandfir: needs fixes

Photos: 04 old crown, 07 young tree in understory, 06 old boles (stand), 01/02/03/05/08 foliage. There is no usable bark close-up of grand fir on Commons; 06 is the only bark view. Montage `reference/photos/grandfir/grandfir-compare.jpg`.

Photos show: tall, narrow, irregular crown, with long horizontal-to-slightly drooping branches in flat layered planes and a rounded top; very flat sprays (two ranks of needles) with a "comb" look: dark glossy green above `#5f725d`-`#3f6a5e`, white-silver stomatal bands below (`#c1d0c8`-like). Old trunk bark in 06: brown-grey `#59594b`, thick, vertically ridged and fissured, dark furrows `#33251a`, with a large fluted base. Young bark smooth with resin blisters.

Our state: crown a dense symmetrical cone with a pointed spike on top; bark is overlapping diamond scales (`#705c4e`), which looks like a pine cone, not fir; flat sprays in leaves are good.

Fixes:
1. **Bark**: replace the diamond scales with vertical, deeply furrowed, irregular ridges: ridges 4-6 px wide, 14-30 px long, furrows 1-2 px `#33251a`, ridge `#5f5648` mean with `#7b7060` on 15%. Mean overall `#5f5649` (now `#705c4e`, 15% too light). Remove the white resin dots (they read as polka dots).
2. **Crown top**: the photos show a rounded, irregular top; ours is a spike. Shorten the leader (trunk `dieAt` +0.08) as the earlier review said, and widen the upper branches. Add gaps: reduce branch count in the middle of the crown so planes of limbs show.
3. **Leaves**: flat comb-like sprays: 2 parallel rows of 1 px needles at 60 degrees from a 1 px midrib; ours are chunky horizontal slabs (earlier review). Photo 01 is the target pattern.

Sources (Commons; `reference/photos/grandfir/SOURCES.md`): 04 `Abies grandis crownoldtree.jpg`; 07 `Abies grandis youngtrees.jpg`; 06 `Abies grandis oldtrees.jpg`; 01 `Abies grandis 01243.JPG`; 05 `Abies grandis leaves.jpg`; 02/03 `Abies grandis 5356/5358.JPG`; 08 `Fir 8853.jpg`. (09 `GrandFir 7591.jpg` failed to download, not kept.) Authors and licences in SOURCES.md.

Montage: `reference/photos/grandfir/grandfir-compare.jpg`

---

## noblefir: needs fixes

Photos: 05 Mt St Helens tree, 09 crown (silver-blue), 01 slope stand, 08 blue-green foliage, 06 branch with upturned needles, 02/04 tops with whorls and cones, 03 shaded boughs. (07 failed to download, not kept.) No bark photo available on Commons for this species (the category has none); bark judged from the written sheet only. Montage `reference/photos/noblefir/noblefir-compare.jpg`.

Photos show: a very regular, narrow conical crown of distinct whorls (4-5 limbs per tier), short stiff limbs, clear gaps between tiers, a clear bole, and a leader with a candelabra of upturned shoots. Foliage: needles curve upward along the twig (hockey-stick), showing the silver-blue undersides in a mass: median `#62807f` / `#425b5f` in sun (grey-teal), vs grand fir `#5f725d`; this is the most blue-silver conifer in the group. Tree overall reads grey-blue-green from a distance.

Our state: in-game (5a) crown is a smooth blob-like cone with no whorls visible, dark green with a slight olive cast; bark (5c) is rectangular bricks/cobblestone `#77615b` with dark mortar, reads as vanilla brick.

Fixes:
1. **Whorled tiers**: the signature field mark. Generator: raise `branchSpacing` (fewer, more widely separated tiers: avg about 0.04-0.05), 4-6 `branchQuantity` per tier, `branchStart` 0.45, short branches (`branchWidthMultiplier` about 0.18) with a flat angle of 1.57 and a slight upturn. Check with treepreview that tier gaps of about 1 block show in the side view.
2. **Foliage colour**: add a real blue cast: the sun-lit sample is `#62807f`, i.e. blue about 30% above red; multiply greys by (0.82, 1.0, 1.05) or set a bluer `climateTint`. In the montage our leaves with the `#5a7a3a` tint are olive and indistinguishable from Douglas-fir/hemlock. Keep `climateDarkerPlantTint` and cover 57%. Cap leaf max at 215 (now 237).
3. **Bark**: keep the purple-grey hue (the sheet says purple-grey, gray in older trees) but drop the cobble: use smooth grey bark `#77615b` -> `#7a6b68` with thin horizontal resin-blister marks (1-2 px dark dashes) on young trunk and shallow broken vertical fissures on old; stdev 25. Same pattern family as the sitka fix 1 but smaller plates. Needs a bark photo to confirm; fetch one later (e.g. a Mt Hood or Cascade noble fir trunk) before final.
4. **Leaves**: needle pattern with the upturn: sprays angled rather than horizontal; the second montage row shows the twig with needles pointing up and forward. Optional.

Sources (Commons; `reference/photos/noblefir/SOURCES.md`): 05 `Abies procera MtStHelens.jpg`; 09 `Noble fir, Diamond Peak Wilderness, Oregon.jpg`; 01 `Abies procera 2115.JPG`; 08 `Branch of a noble fir (red fir, Abies procera) tree, Marys Peak, Benton County, Oregon, USA.jpg`; 06 `Abies procera foliage Rainier.jpg`; 02 `Abies procera 3111.JPG`; 04 `Abies procera 7137.JPG`; 03 `Abies procera 3145.JPG`. Authors and licences in SOURCES.md.

Montage: `reference/photos/noblefir/noblefir-compare.jpg`

---

## Summary table

| species | verdict | top fixes |
|---|---|---|
| douglasfir | needs fixes | crown lollipop -> tapered irregular crown; bark: vertical flat ridges with deep furrows, desaturate to `#5a4535` (not orange); leaf spray shape |
| westernhemlock | minor fixes | bark pattern (remove dash/L-shapes, long vertical ridges); a bit more droop; colours fine |
| redcedar | needs fixes | bark desaturate `#6a5448` and remove white streaks; open crown with clearer bole; flared base |
| sitkaspruce | needs fixes | bark: flaky olive-grey plates, not purple cobble; leaf bursts not static; wider open crown |
| grandfir | needs fixes | bark: furrowed vertical ridges `#5f5649` not diamond scales; rounded top; combed flat sprays |
| noblefir | needs fixes | whorled tiers with gaps; real blue-silver foliage cast; bark no cobble (needs a bark photo) |

Photo gaps: no Commons bark close-up for grand fir (used the stand photo) or noble fir; four downloads failed (redcedar 07/08, grandfir 09, noblefir 07) and are not in `reference/photos/`.
