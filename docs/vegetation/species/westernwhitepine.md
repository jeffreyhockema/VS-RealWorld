# westernwhitepine: western white pine, *Pinus monticola*

Checked against sources: 2026-12-04, 3 sources opened.

Split from `sugarpine`; sugar pine is covered in [sugarpine.md](sugarpine.md). Older notes about "white pine" in that sheet were moved here and corrected.

Still unverified: wood colour (not in opened sources), a bark thickness for old trees beyond FEIS's 3 cm, sizes at 30 y, the Blue Mountains and northern Coast Range occurrence in detail, and which LANDFIRE BpS carry it in Oregon (none found by name). All hex values are estimates.

## 1. Identity
- Western white pine (silver pine), *Pinus monticola* Douglas ex D. Don. Id: `westernwhitepine`. Evergreen, monoecious, five-needle white pine. [S1][S3]

## 2. Form by age
| Age | Height | Diameter | Basis |
|---|---|---|---|
| ~30 y | 8-15 m | 10-20 cm | estimate; Silvics: 20-y trees grow 0.8-1.0 m/y on good sites and 0.23-0.46 m/y on poor [S2] |
| 50 y (dominants, Inland Empire, base age 50) | 26.8 m / 40.2 m / 53.3 m | 29.5 / 41.9 / 56.9 cm | site index 12.2 / 18.3 / 24.4 m [S2] |
| 300-400 y | overmature often over 60 m | often over 180 cm | [S2] |

- Largest recorded: 200 cm d.b.h. and 72.8 m tall near Medford, Oregon. [S2]
- FEIS: to about 60 m (200 ft) tall and 2.4 m diameter, 400+ y. Silvics: 300-400 y commonly, rarely 500, without blister rust. [S1][S2]
- Crown: narrow, with regularly spaced branches; in dense stands self-prunes to a long clean bole with little taper. [S1][S2]
- Roots: taproot plus laterals to about 8 m. [S1]

## 3. Bark
- Young: smooth, grey-green. Mature: grey-brown, scaly, divided into rectangular plates; moderately thick (about 3 cm). [S1]
- Colours (estimates): young `#A09C8E`, old `#5C5148`, furrows `#3B332D`.

## 4. Wood
- Silvics: lightweight, nonresinous, straight-grained, good dimensional stability. Colour not given. [S2]
- Heartwood light cream-brown `#D6B48A`, sapwood white `#F0E4C8` (estimates).

## 5. Foliage, cones
- Needles 5 per fascicle, 5-10 cm (2-4 in); retained 3-4 y; old needles turn straw yellow mid-August to early September. [S1][S2]
- Colour (estimate): blue-green `#4F7F78`, paler silver underside `#9DB8AA`.
- Cones: Silvics about 20-25 cm (extremes 5 and 36 cm); FEIS 12-38 cm; ripe yellowish/beige-brown to dark brown, reddish-purple when young; males yellow. Cones begin as early as age 7, frequent about age 70. Estimate ripe colour `#9B7B4E`. [S1][S2]

## 6. Where and with what
- Oregon range (Silvics): Cascade Mountains, Siskiyou Mountains, and the Blue Mountains of northeastern Oregon (southern interior limit, 44 deg 14' N). Elevations: west Cascades 600-1,850 m; east Cascades 350-1,450 m; Siskiyous 1,830-2,140 m (FEIS cites 1,830-2,140 m for Oregon). No Blue Mountain elevation given. The older sheet's "northern Coast Range, rare" claim is not supported by these sources. [S1][S2]
- Shade: Silvics says intermediate; FEIS says intolerant to very intolerant, seral to fir, spruce or hemlock, and not responsive to release after 30-60 y of suppression. Treat as pioneer-leaning seral. [S1][S2]
- Fire: moderately fire-resistant mature trees (bark about 3 cm); young trees very susceptible; needs stand-replacing fire to establish. [S1][S2]
- Associates: Silvics cover type 215 (grand fir, subalpine fir, California red fir, lodgepole, ponderosa, western larch, western redcedar, western hemlock, Douglas-fir, Engelmann spruce, mountain hemlock); also Pacific silver fir, white fir, noble fir, sugar pine, whitebark pine, Pacific yew. FEIS understory: huckleberry, willow, currant, Rocky Mountain maple, snowberry, oceanspray. [S1][S2]
- Blister rust: introduced about the turn of the century on seedlings from France; the most serious damaging agent; needs *Ribes*. Stocking fell from 44% (1941) to 5% (1979) with fire exclusion; breeding gave about 65% resistant strains (FEIS), 66% nursery and 88% field (Silvics). [S1][S2]
- LANDFIRE: no BpS specific to western white pine in Oregon was found in sources. Official names exist for plausible host types (exact, from [S3]): "North Pacific Mesic Western Hemlock-Silver Fir Forest" (10420), "Northern Rocky Mountain Dry-Mesic Montane Mixed Conifer Forest" (10450), "East Cascades Mesic Montane Mixed-Conifer Forest and Woodland" (10180), "North Pacific Mountain Hemlock Forest-Xeric" (10412). That it occurs in them is unconfirmed. "Sierran-Intermontane Desert Western White Pine-White Fir Woodland" (11720) is listed but appears to be a California/Nevada type.

## 7. 100 years after people
- Seral pine in higher west Cascade and Siskiyou forest: with no fire suppression gaps and burns favour regeneration, but rust keeps killing young trees; resistant survivors recover slowly. (Inference from [S1][S2].)
- Cool moist clearcuts in the Cascades: scattered in mixed seral stands with Douglas-fir and noble fir; by 100 y expect 25-40 m on good sites (estimate; Silvics base-age-50 heights above are for the Inland Empire and run higher).

## 8. Vintage Story notes
- Narrower, regular-crowned variant of the sugar pine setup: generator `scotspine.json`-like, 25-40 blocks, branch start about 0.3, 5-6 whorls of short horizontal limbs, conical crown, straight leader, 1x1 trunk (2x2 only for the largest).
- Wood `pine`; bark recoloured grey-brown with blocky plate pattern (`#5C5148` / `#3B332D`); leaves `plant/leaves/large/pine1.png` recoloured `#4F7F78`.

## 9. Sources
- [S1] USFS FEIS, *Pinus monticola*: https://fs.usda.gov/database/feis/plants/tree/pinmot/all.html (size, bark, needles, cones, elevation 1,830-2,140 m, shade, fire, rust). Note: the FEIS code `pinmon` is singleleaf pinyon, not this species.
- [S2] USDA Silvics of North America, western white pine (Graham): https://research.fs.usda.gov/silvics/western-white-pine (size, site-index table, record tree, Oregon range and elevations, shade, longevity, cones, rust)
- [S3] TNC "Past: Historical Ecosystems" BpS list: https://thenatureconservancy.github.io/rrb/past.html (official LANDFIRE BpS names and codes only)

## Photo pass (phase 3)
- Bark: cooler grey-brown vertical plate columns (plates 110,102,94 / furrow 58,52,50).
