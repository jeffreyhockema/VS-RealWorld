# Photo review round 2: westside broadleaves

Redalder, bigleafmaple, whiteoak, madrone, cottonwood, oregonash. Compared with the `reference/photos/<species>/` photos (gitignored; SOURCES.md in each folder) through the `<species>-v2.jpg` montages, all 24 rig PNGs in `scratchpad/bl/rig-v2/species-broadleaf-all/` (lineup, crowns, blocks, autumn), and fresh `treerender.py ... --view side --compare game:englishoak --compare-size 3` renders in `scratchpad/review-bl-r2/`. No asset or code was edited.

Limits of this review. Rig shots are cluttered lineups, so the tree under review often stands behind conifers. The 02-crowns shots are looking up at the sky and mostly show conifers. The side renders are one seed per species. Vanilla englishoak at size 3 is a nearly solid dome, so "open" here is relative to that. Our crowns are already clearly more open than vanilla, so no species needs more openness to match vanilla. The question is whether the shape is right.

## Verdicts

| Species | Verdict | Headline |
|---|---|---|
| redalder | minor fixes | Dark olive dome on a pale bole reads as alder and stays green in October. The bark is now near-white with black dashes, so the poles read as vanilla birch. The crown is a diamond. |
| bigleafmaple | minor fixes | Broad, lumpy, multi-stem crown with big leaves and the right gold-olive autumn. Bark is still vertical streaks with green blotches, not orange furrows. |
| whiteoak | minor fixes | Now properly broad (15 m by 21 m, limbs from 2 to 3 m), a big gain. The top is a spire, the leaves are blobs, and the autumn is orange-copper where the real tree is olive-bronze. |
| madrone | minor fixes | Crooked, forked and wide (18 m by 20 m) with orange stems showing. Bark is a regular column of tan peel blobs with checker pixels, and the crown is too dark and too dense. |
| cottonwood | minor fixes | Tall, bare, straight bole with a narrow diamond crown, heart leaves and the right yellow autumn. Bark is ladder-like vertical plates, and the crown is too solid and symmetric. |
| oregonash | needs fixes | Reads as a sapling or lollipop: a 1-block-wide brown stem about 8 m long with a small blob on top. Bark is a herringbone basket and the leaves are still ferns. |

Compared with round 1, redalder-old and whiteoak breadth, madrone shape, cottonwood bark and the oak planks are clearly better. The bark photos of the old trunks are matched poorly by redalder, bigleafmaple, madrone and oregonash bark. Ash is the only species that a player who knows Oregon would not recognise today.

---

## redalder: minor fixes

**What matches.** Mature is 29 m tall with a crown 13 m wide, on a straight pale bole with about 15 m clear. That is the Coast Range stand form from the photos. The crown is a dark olive-green (the Needles map), clearly darker than the vanilla birch and maple neighbours in the lineup, and in October (04-autumn) it stays green-olive while everything around it goes yellow. That is exactly what alder does. Leaves are toothed ovals and read acceptably at 32 px. Planks are warm tan.

**What does not.**
- Side render: the crown is a lozenge, pointed at both the top and the bottom, because the taper is linear. The photos show a rounded or dome-topped crown with a flat-ish underside, and open-grown alders are domes.
- In the lineup, the bole is near-white with black dashes. The real bark is grey (`#B5B3A8` lit, `#7C7A70` shade), mottled, with moss at the crotches. At distance our alder is a vanilla birch with a darker top. It is distinct from the oaks and maples, but not from birch.

**Top 3 fixes.**
1. Bark `bark.png` and `bark-h.png`. Lower the base to `#9C9B92` from the current ~`#C0C0B8`, so the lit bole reads grey rather than white. Remove most of the black dashes. Keep 2 or 3 per tile at `#55524A`, 3 px, and turn the rest into 1 px thin lenticel marks. Add `#7C7A70` mottling over about 20% of the tile and moss `#5F6B33` in one corner only, at most 8% of the tile. This gets it away from vanilla birch.
2. Crown shape in `redalder-mature.json`. Make the branches around the middle of the crown longest and the lowest ones shorter: raise the lower-branch `branchStart` toward 0.50 and drop `widthloss` of the main branches from the current taper to about 0.06, so the outline is a dome and not a diamond. Add 1 or 2 limbs at `branchVerticalAngle` about 1.2 near the base of the crown for a flatter underside.
3. Optional variety: an open-grown variant (18 m by 14 m, `branchStart` about 0.30) for edges and clearings, since alder colonises disturbed ground. The stand form alone makes every alder a lollipop on a pole in open terrain.

**Mixed stand.** Distinct by crown colour and tall pale bole. Fix 1 keeps it from being mistaken for birch.

---

## bigleafmaple: minor fixes

**What matches.** The mature tree splits into three leaning stems at the base and carries a broad, uneven crown (20 m by 16 m, round-topped, with gaps). That is right for the Hoh Valley and Willamette trees: multi-stemmed and broad. Leaves are the biggest in the set and read as maple. Mid-summer green is bright and clear. In October (04-autumn) the maple crowns go gold-olive, matching the photos (`#C5A04F` crowns). The trunk at block scale is a dark grey-brown with vertical grain, acceptable. Planks are pale tan, right.

**What does not.**
- Bark `bark.png` is vertical dark streaks with mid-green blotches over a light tan base. It is better than the old bands, but the real bark is warm orange-brown (`#AA7C53`) in fissures with grey ridge tops and moss on one side. Ours is paler and greyer, with no orange.
- The crown sits low and the V of three stems makes a fork shape in the side render. The real broad crowns are wider, up to 1.0 to 1.1 of the height.
- Lobes are short and blunt.

**Top 3 fixes.**
1. Bark. Shift the base from light tan to `#8A7A62` ridge tops and put `#9A5E36` orange into about 20% of the furrow pixels. Furrows `#3E2A18`, 12 to 20 px long. Restrict moss `#6E7A33` to one ragged patch of about 25% of the tile instead of green blotches in every column.
2. Width. In `bigleafmaple-mature.json` raise the main `branchHorizontalAngle`-side spread by lowering `branchVerticalAngle` avg by about 0.15 and raising `branchQuantity` avg by 0.5. Target 18 m by 18 m, keeping the 20 m height. Add `gravityDrag` 0.02 to the branches so the limbs droop at the tips, as in the Hoh photos.
3. Leaf shape: sharpen the three upper lobe tips by 1 px and notch between them. Raise the `small1` contrast a little.

**Mixed stand.** Distinct from every other species by its leaf size and its broad crown. Autumn gold is similar to cottonwood and ash, but the crown shapes differ.

---

## whiteoak: minor fixes

**What matches.** The step change. Mature is 15 m tall and 21 m wide, with the lowest limb at about 3 m and heavy near-level limbs, which is the savanna look. The leaf mass has gaps, as in the iNat open-grown photos. Bark is now vertical plates in pale grey with thin green moss flecks, which matches the pale-grey plate look of the BLM savanna trunks. Planks are now light tan, not chocolate brown.

**What does not.**
- The top is a narrow spire (one block wide at 15 m) over a flat-sided crown. Real Oregon white oaks have flat or round tops. The side render looks like a spruce on its side.
- Leaves in `leaves-large` are blobs with scalloped edges. The photos show deep lobes, glossy dark green (`#2F3A1E` to `#656D4B`).
- October: the rig shows orange-copper oak crowns on the right (the seasonalOak map peaks at `#F08A02`). The photos are olive-yellow with brown tips (`#64632A`), then dead brown (`#8D623A`). It reads as blackoak or vanilla oak, not white oak. It is not wrong enough to be jarring.

**Top 3 fixes.**
1. Crown top in `whiteoak-mature.json`. The central leader runs through the whole crown, so add `dieAt` about 0.35 to the trunk (or drop `trunks[0].widthloss` from 0.2 to 0.28) so the trunk ends at about 70% of the height, and give the upper branches `branchVerticalAngle` avg 1.1 so the top is round. Target 15 m by 22 m with a flat-round top.
2. Leaves. Redraw `leaves-large` as 5 by 9 px elongated shapes with 2 notches a side, 1 to 2 px deep, and a 1 px mid-vein `#8CB04C`. Mean about 110.
3. Autumn. Either give whiteoak its own season map (`#7A7A2A` at the peak, `#8D623A` after, no `#F08A02`), or desaturate by tinting leaves with `#8A8A60` multiplied after the map. If that is too much work, leave it. It is the lowest-priority fix here.

**Mixed stand.** Distinct by its low broad dome. Next to the blackoak it will be confusable in October until fix 3.

---

## madrone: minor fixes

**What matches.** The shape: three crooked stems from the base, visibly orange, with branch stubs and a wide irregular crown (18 m by 20 m). That matches the open-grown coastal photos and avoids the old cone. Leaves are dark oval and pointed, at the right dark green. In the lineup and in October it stays dark olive (evergreen), correct. The block texture is a strong terracotta, which is the species signature.

**What does not.**
- Bark `bark.png`: a regular column of tan blobs with black checker pixels, on a flat terracotta base. It reads as a repeated sprite. The real bark is smooth terracotta (`#945324`) with curling sheets exposing olive-yellow underbark (`#A69A4A`), and old trunks are dark scaly grey-brown.
- The crown is very dark (mean about 98) and solid: no sky shows through it in the side render apart from a few holes at the edges, with crown cover higher than that of the open-grown photos. At distance it is a dark blob.
- The stems are straight and parallel, and still symmetric.

**Top 3 fixes.**
1. Bark. Scatter 4 to 6 irregular peel shapes of different sizes (3 to 6 px wide, 5 to 10 px long) in `#A69A4A` with a lit `#D5AD66` edge, not a grid. Keep the base `#945324` with a darker `#6E3A1A` mottling. Delete the checker pixels. Add a second variant (or a vertical offset on `bark-h.png`) so the pattern does not repeat every 16 px.
2. Crown density. In `madrone-mature.json` reduce `branchQuantity` avg by about 0.5 on the secondary branches and raise `branchSpacing` by 0.05 so that more sky shows between limbs. Target 18 to 22% gaps, as in the coastal photos (compare vanilla oak, which has none).
3. Lean. Give the trunks `angleHori` variance and a `branchVerticalAngle` spread of 0.5 so the stems fork at different heights (40 to 60% height in the stand photos) and lean in different directions.

**Mixed stand.** The orange stems and the dark evergreen crown are unique among the six. Good.

---

## cottonwood: minor fixes

**What matches.** Proportions: 32 m tall, 14 m of clear bole, narrow crown (17 m). That is the river-bottom form in the park-row photo. Heart-shaped leaves with a notch read as poplar. October: yellow-olive crowns in 04-autumn, matching the Girdwood photo. Planks are pale cream. The bark is now vertical plates in tan and dark brown, a large improvement on the old wavy bands.

**What does not.**
- Bark: the plates are narrow and regularly spaced, with square ends, giving a ladder or barcode look. The photo is chunky, flat-topped ridges `#B89A6A` with near-black fissures and irregular cross-cracks.
- Crown: a symmetric diamond, with a single point at the top. Real black cottonwood has upright ascending limbs and a ragged, uneven top, with the old trees forking into a big spreading crown. A player will see a "poplar tree" but not a ragged one.
- Brightness: leaves are lighter than the dark real leaves, but this is a defensible choice.

**Top 3 fixes.**
1. Bark. Make plate widths vary (3 to 6 px), stagger the ends by different amounts per column, and add a 1 px horizontal crack at random every 6 to 10 px. Ridge tops `#B89A6A`, fissures `#2A1E12`. Delete the regular 2-column rhythm. Add a few `#C58B4A` lichen flecks.
2. Crown. In `cottonwood-mature.json` raise `branchVerticalAngle` variance, add `dieAt` variance on the branches (0.05) so some limbs end early, and give 2 or 3 limbs at 0.6 of the height `branchQuantity` +1. This breaks the symmetry and gives a lopsided crown.
3. Old variant: let it fork (a second trunk at 55% of the height) as in the early-spring photo.

**Mixed stand.** Tallest broadleaf, with a long bare pole: distinct. Autumn is similar to bigleafmaple and ash, but the height and crown width differ.

---

## oregonash: needs fixes

**What matches.** The declining, thin concept is right for the species (see the species sheet), and the pinnate leaf idea is right. October in the rig goes yellow, matching the Oregon Ash 08 photo. Planks are tan.

**What does not.**
- Side render: a 1-block-wide stem, about 8 m long, in dark brown with a gap in the stem (a floating leaf clump at 6 m), carrying a small flat blob at 10 to 18 m. It looks like a sapling or a bonsai. Real mature ash (see the park photo) has a thick trunk with limbs from 3 to 5 m and a rounded crown. Even a declining wild tree has a stout trunk with an open crown.
- Bark: a herringbone zigzag in near-black and grey-brown with green dots; it reads as a woven basket or camouflage. The real bark is shallow, interlacing diamond ridges in `#7A7060`, with moss.
- Leaves: still narrow fern-like sprigs. The photos show broad ovate leaflets.

**Top 3 fixes.**
1. Trunk and crown in `oregonash-mature.json`. `trunks[0].widthloss` 0.15 gives a long thin stem. Lower it to about 0.12 and drop `trunks[0].branchStart` from 0.42 to about 0.25. Raise the trunk width (a `widthMultiplier` above 1) so the trunk is 2 blocks wide. Raise the crown to about 3 limbs from 4 to 5 m, each `branchQuantity` avg 2.5 and `dieAt` 0.05 so some die back. Target 17 m by 13 m, crown starting at 4 m. The floating leaf clump at 6 m comes from the second trunk entry (`dx 0.9`): either lower its `dz` or remove the entry, since it reads as a glitch.
2. Bark. Replace the zigzag with 5 to 7 px diamond cells: base `#7A7060`, ridges `#8E8472`, fissures `#4A4338` (not black), moss `#6B7D3A` at about 12%. Cut the contrast so the std is about 28.
3. Leaves. Redraw `leaves-large` with 5 to 7 broad oval leaflets, 3 by 4 px each, per rachis (1 px stem), light green; fewer sprigs per tile, aiming at about 50% cover.

**Mixed stand.** Currently it blends into "generic thin tree". After the fixes it will be a pale-barked, thin-crowned riparian tree, which is right for a minor species.

---

## Priority list

1. oregonash trunk and crown (needs fixes), then its bark and leaves.
2. redalder bark so the bole is not read as birch; round the crown.
3. madrone bark pattern and crown density.
4. cottonwood bark irregularity and crown asymmetry.
5. whiteoak spire top and leaf outline; autumn colour is low priority.
6. bigleafmaple bark orange furrows and width.
