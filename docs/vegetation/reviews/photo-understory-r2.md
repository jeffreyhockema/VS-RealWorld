# Photo review round 2: understory plants

Independent pass. Judged against the reference photos in `reference/photos/plants/<id>/` (gitignored) and the fresh July shots in `scratchpad/o9/understory-showcase/`. Vanilla VS grass and the grass/fern sprites in the same frames were the yardstick. No assets or code were edited. All shots carry the yellow-green climate tint, so colour targets below are for the grey/base sprite before tint unless stated.

Coverage: I opened the full-size c-*.png for swordfern, salal, oregongrape, huckleberry, salmonberry, thimbleberry, devilsclub, brackenfern, camas, beargrass, blackberry, rhododendron, bitterbrush, trillium and g-ground (oxalis, bunchgrass, cheatgrass, trillium). The rest (sagebrush, rabbitbrush, manzanita, oceanspray, snowberry, scotchbroom, ceanothus, individual bunchgrass shots) were judged from sheet.jpg and g-shrubs-a/b, so those verdicts are lower confidence.

## Verdict table (ordered by forest impact)

| # | Plant | Verdict | One line |
|---|---|---|---|
| 1 | swordfern | needs fixes | still reads as one narrow upright tuft, not a vase of broad arching fronds |
| 2 | salal | needs fixes | near-black olive mass, leaves pointy and tiny, flowers/berries invisible |
| 3 | oregongrape | needs fixes | darkest plant in the set, shapeless, no yellow flowers or blue berries legible |
| 4 | huckleberry | minor fixes | red berries good but plant is short and reads as a red currant or holly; too few green stems |
| 5 | thimbleberry | good | big pale maple leaves read right; only flower/berry tweaks |
| 6 | salmonberry | minor fixes | berries and stems read; leaves still blobby, trifoliate shape absent |
| 7 | devilsclub | minor fixes | leaf size and shape good; too lime/bright, too short, spines absent |
| 8 | brackenfern | needs fixes | looks like a lime grass clump; real is waist-high broad triangular fronds |
| 9 | rhododendron | minor fixes | leaf shape and colour right; pink trusses too sparse and too small |
| 10 | blackberry | minor fixes | sprawling bramble silhouette good; leaves lime, berries almost invisible |
| 11 | beargrass | minor fixes | globe does read cream-white; leaf mass too dark and sparse |
| 12 | camas | needs fixes | blue spike not visible at all in play; only sub-block flecks |
| 13 | oxalis | minor fixes | leaves too pale, flowers fine |
| 14 | trillium | minor fixes | flower is cartoonishly huge; leaf whorl is good |
| 15 | bitterbrush | minor fixes | sparse floating leaf cards, tan flowers fine; reads dead-ish |
| 16 | oceanspray | minor fixes (low confidence) | right dark leaf and cream plumes, plumes blocky |
| 17 | snowberry | minor fixes (low confidence) | fine round shrub, white berries tiny |
| 18 | manzanita | minor fixes (low confidence) | no red bark, leaves not glaucous |
| 19 | ceanothus | minor fixes (low confidence) | dark glossy leaf OK, blue/white bloom weak |
| 20 | scotchbroom | good | yellow is legible and unmistakable |
| 21 | rabbitbrush | good | grey foliage with yellow heads reads |
| 22 | sagebrush | good | silver-grey fuzzy mound is right |
| 23 | bunchgrasses, cheatgrass | good | readable fine-bladed tufts; cheatgrass pink-purple tinge is right |

## Per-plant detail

### 1. swordfern (needs fixes)
Matches: dark glossy green with the pinnate pectinate frond texture and a visible midrib; the pixel detail on the pinnae is good; it reads as a fern at once.
Problem: in-game it is a single column about 1 block wide and 2 tall. The fronds fan only about 25 degrees off vertical and are all in one plane, so it looks like a tall palm sapling or a young bracken, not the real vase: 8 to 12 broad rigid fronds, 80 to 120 cm, arching outward with tips drooping, a clump about 1.5 m across at the base. The v2 montage shows the same sprite, only a little broader.
Fixes:
1. Change the blocktype shape to 3 crossed planes at 60 degrees (not 2) and scale x/z to 1.6 to 1.8, y to 1.3 to 1.5. A clump width of 1.5 to 2 blocks is correct.
2. In the sprite code make fronds spread to plus or minus 70 degrees from the centre (outer fronds nearly horizontal with a drooping tip pixel run), centre fronds upright. Make the pinnae shorter and wider (pinnae width about 5 px vs the current 3 to 4), so a frond is a broad blade not a feather.
3. Two sprite variants (more open and more upright) and rotate them in the blocktype so a forest does not repeat identical clones.
4. Colour: base `#2E5A1E`, highlights `#4A7A2C`, shadow `#1D3C14`. The in-game tint makes it fine already; just keep it darker than bracken.

### 2. salal (needs fixes)
Matches: evergreen, dense, shrub-height mass; the dark leathery tone is right in principle; glimpsed pale bell flowers and purple-black berries exist in the sprite.
Problem: in play the plant is `#2F3A12`-ish olive almost black, with pointy lance-shaped leaves. Real salal leaves are broad ovate, 5 to 10 cm, with a finely serrated edge and a glossy mid-green, forming a thick 1 to 1.5 m carpet. The colour map `seasonalDarkerNeedles` darkens the sprite on top of a dark sprite. The flowers and berries are 1 to 2 px, invisible beyond about 3 blocks. It looks like a dead or burnt bush.
Fixes:
1. Colour map: switch to `seasonalBirch` (or a custom map with a floor), and set the sprite base to `#4A7A2A` with highlights `#6B9A3C`, shadow `#2F5420`. After the darkening the in-game mean should land near `#3C6A24`, not `#2F3A12`.
2. Redraw leaves as ovate 7 to 8 px wide by 9 to 10 px long (currently about 4 by 8, lance-like), with a midrib line and a lighter lower-left rim for gloss.
3. Berries: 3x3 px clusters of `#2A1A3A` with a `#4A3A6A` highlight pixel, and flowers as 2x3 px `#F4E6E6` bells hanging from a pink-red stem `#C85070`. Group in 5 to 8 bells in a row, not scattered singles.
4. Blocktype: widen to about 1.6 x 1.3 so it forms a thicket.

### 3. oregongrape (needs fixes)
Matches: low evergreen shrub; spiny-holly like leaflets are the right idea; the plant has a rough compound shape.
Problem: darkest plant in the frame, a shapeless olive-black mass; none of the identifiers read. The real plant is glossy bright-to-mid green leaflets (`#3F7A2C` with `#6FA040` shine), bright yellow flower clusters in spring, and dusty blue berry clusters (`#4A5A8A` with bloom) in summer. The same colour-map problem as salal applies.
Fixes:
1. Colour map change as for salal; sprite base `#3A7028`, highlights `#6FA040`, spine tips `#8AB050`.
2. Make each leaf a pinnate compound of 5 to 7 holly-shaped leaflets with 1 px spine notches on the edge, arranged so the leaf reads as a rosette of spiky stars, not a blob.
3. Flowers: yellow `#E8C42A` clusters of 4 to 6 px blobs on upright stalks, and blueberries `#5A6AA0` as 2x2 px grapelike clusters on top of leaves. Make them visible in the July (berry) state.
4. Shape: keep low (0.8 to 1 block) but spread to about 1.4 wide.

### 4. huckleberry (minor fixes)
Matches: red berries `#D0182C` are legible from a distance; leaf shape is a small ovate; delicate, open habit.
Problem: reads more like a red currant or a holly bush than huckleberry (red huckleberry is a 1 to 3 m green-stemmed, zigzag-branched, airy shrub with translucent red berries; evergreen huckleberry is a dense dark shrub with black berries). Too short (about 0.8 block) and too many berries concentrated on a few stems.
Fixes:
1. Scale y to 1.5 to 1.8 and keep a 1.2 width; add 2 to 3 thin green stems `#6A9A3A` going up through the plant.
2. Berries: fewer, 2x2 px, `#E03040` with a 1 px highlight `#FF8090`; scatter evenly along stems.
3. Leaf colour a lighter `#5A9A3A` (red huckleberry leaves are bright), keep the evergreen variant dark with black berries `#1E1830`.

### 5. thimbleberry (good)
Matches: large, pale, soft maple-lobed leaves, clear red raspberry-like berries in the July state; clearly different from salmonberry. Brighter and larger than the round-one version.
Fixes: shift the leaf slightly toward `#6AA040` (it is a bit lime under tint); add a 5 px white flower disc `#FFFFFF` with a yellow centre `#F0D030` on the spring variant; make the stems a little pale-brown `#8A7A5A` (shreddy bark).

### 6. salmonberry (minor fixes)
Matches: orange berries and tan stems are visible and right; open habit and height are plausible.
Problem: leaves are rounded dark blobs; real are trifoliate, doubly toothed, bright green, each leaflet about 5 to 8 cm.
Fixes: draw leaves as 3-leaflet groups (one terminal, two lateral) with a serrated edge, base `#5A9A30`; berry colour `#F08A28` with a `#D05A18` shadow pixel; magenta flower `#C0307A` 3 px at 5-petal size for the spring state.

### 7. devilsclub (minor fixes)
Matches: leaf size is right (very large palmate, about a block across, the biggest in the set) and the lobed maple-like outline is correct; the red berry spike clusters stand above the foliage as in life.
Problem: leaf colour is bright lime (`#7FD020` after tint), whereas real leaves are a matte mid green `#4E8A2E`; plant is under 1.5 blocks while real ones are 2 to 3 m tall with a few thick stems; stems have no spines.
Fixes:
1. Darken the leaf sprite about 25 percent: base `#4F8A2E`, highlight `#72A83C`, shadow `#34601E`.
2. Raise to y scale 1.8 to 2.0 and add a tan stem `#9A8A60` with 1 px dark spine dots `#4A3A2A`.
3. Berries: `#C41E28` cone cluster, 4 px wide at the top; currently deep maroon in shade, brighten `#B01820` to `#D02830`.

### 8. brackenfern (needs fixes)
Matches: colour is a plausible bright fern green; pinnate texture.
Problem: it is a low, ragged, lime clump about 0.8 block high that looks like long grass. Real bracken is a waist-high (to 1.5 m) field of broad, flat-topped triangular fronds on single upright stalks, standing in colonies.
Fixes: redraw as a single stalk with a horizontal triangular blade (3 pinna tiers, widest at the base, about 14 px wide); scale y to 1.3, x/z 1.2; colour `#5A9A3A` summer, `#B0742A` autumn variant; make it a vertical sprite on a straight stalk `#7A8A50`.

### 9. rhododendron (minor fixes)
Matches: big, thick, oblong dark-green leaves, correct shrub scale (this is the one plant that really reads as 2 m tall); pink blooms present.
Problem: pink dots are 3 to 4 px and few; the real thing carries a dense dome-shaped truss of 10 to 20 flowers `#E07AA8` to `#F0A0C8`. Leaves slightly too uniformly flat.
Fixes: bloom sprite as a 7 to 9 px round truss with a 1 px darker centre `#C85088`; place at branch tips; leaf base `#2E6A34`, add midrib pixel `#4A8A48`.

### 10. blackberry (minor fixes)
Matches: sprawling arching canes with purple-red stems; rough low mound; real habit.
Problem: leaves quite lime (`#78C020`); trifoliate shape not clear; black berries 1 px and nearly invisible; no white flowers.
Fixes: leaf base `#4E8A2C`; berries 2x2 px `#1A1022` with a `#5A4A7A` highlight, clustered at cane tips; add 5-petal white flowers 3 px `#F8F0F0` for spring.

### 11. beargrass (minor fixes)
Matches: yes, the globe reads as cream-white (`#EFE8C8`-ish) and is visible from far away; the tall stalk is right; clump of grassy leaves.
Problem: the leaf mass is near black-green and sparse, and the tuft is narrow. Real beargrass is a big dense mop of wiry mid-green leaves (`#4F7A30`), 50 to 90 cm, with the bloom a fat 10 cm globe.
Fixes: leaf base `#4F7A30`; 30 percent more blades, arching outward with curved tips; make the globe rounder and fatter (6 px by 6 px, rather than the narrow cylinder) with a slight green base `#C8D098` at the bottom.

### 12. camas (needs fixes)
Matches: blue-lavender is the correct hue family and leaves are grass-like.
Problem: the flower spike is not visible at play distance at all. At full size the blooms are 1 to 2 px specks inside a half-block-high tuft, hidden by the grass sprites around it. Real camas has a 40 to 70 cm spike of 10 to 20 star-shaped blue-violet flowers (`#5B5FC8`) standing clear of the leaves, which is the signature view of a camas meadow.
Fixes:
1. Add a flower stalk sprite 1 block to 1.3 blocks tall, thin stem `#6A8A3A`, with a 3 px wide by 10 px tall spike of blue `#5A5FD0` / `#7A80E0` alternating pixels.
2. Make the flower texture brighter and saturated and keep it above the leaf tuft.
3. Scale up the base tuft slightly (0.7 block) and keep lance leaves `#5A8A3A`.

### 13. oxalis (minor fixes)
Matches: clover-like trifoliate leaves, white 5-petal flowers on thin stalks; scale right.
Problem: leaves look washed out pale mint (`#A8D8A0`); real leaves are `#5E9A3A` mid-green with a faint purple underside.
Fix: darken leaf base to `#5A9A38`; keep white flower `#F8F4F4` with pink veins `#E8B0C0` and the yellow centre.

### 14. trillium (minor fixes)
Matches: the 3-leaf whorl below the flower and the 3 white petals aging to pink are correct and recognisable.
Problem: the flower sprite is about 1.5 blocks wide, enormous compared to the 12 to 15 cm real bloom, and the leaves are barely larger than it. It looks like a giant lily.
Fix: shrink the bloom quad to about 0.6 x 0.5 blocks, enlarge the leaf whorl (3 broad ovate leaves about 0.9 block wide, `#4E8A30`), and keep petals `#FAFAF8` with a `#F0D8E0` pink age tint.

### 15. bitterbrush (minor fixes)
Matches: pale cream flowers `#F0D8A0` and wedge-shaped grey-green leaves exist.
Problem: leaves are isolated cards floating in a sparse bare frame, and shift toward olive (`#6A7A3A`); the plant looks half dead. Real bitterbrush is a dense, rounded, grey-green shrub 1 to 2 m.
Fixes: more leaves, clustered (3-lobed wedge sprites 5 px), grey-green `#7A8A60`; keep flowers; fill in the lower half with a dense branchlet sprite.

### 16 to 19. oceanspray, snowberry, manzanita, ceanothus (minor fixes, from sheet and group shots)
- oceanspray: leaf and habit fine. Cream plumes are blocky squares; draw drooping pyramidal sprays `#F0E8D0` 4 px wide by 8 px long.
- snowberry: round mound fine; white berries `#F8F8F8` are 1 px. Make them 2x2 and in pairs on the stem.
- manzanita: needs the signature smooth mahogany red bark `#7A2E1E` on the visible branches and glaucous grey-green leaves `#6A8A5A`; currently looks like a generic green shrub with pink flowers.
- ceanothus: glossy leaf `#2E5A30` fine; add clearly blue (`#6A8AD8`) or white panicles 5 px wide, currently almost lost.

### 20 to 23. scotchbroom, rabbitbrush, sagebrush, bunchgrasses and cheatgrass (good)
- scotchbroom: yellow `#F0D020` reads; ok. Tweak the stems from lime to `#4A8A30`.
- rabbitbrush: yellow heads over grey foliage correct.
- sagebrush: silver-grey fuzz is correct and has the right tone vs the green shrubs; maybe 20 percent taller.
- bunchgrasses: blue-green and tan, fine blades, read as bunchgrass among vanilla tall grass. Cheatgrass: pink-purple tinge on the seed heads is right; the short variant almost vanishes into vanilla grass, acceptable.

## Answers to the specific questions

- Swordfern: reads as a single narrow tuft, not a vase. Fix the splay, number of fronds, and block footprint (see 1).
- Camas: the blue spike is effectively invisible; fix urgently (see 12).
- Salal and Oregon grape: both too dark, nearly black olive; this is partly the colour map `seasonalDarkerNeedles` stacked on a dark sprite. Highest-leverage single change is the colour map and brighter base colour on both.
- Devil's club: leaf size is right; colour too bright and lime; plant too short.
- Beargrass: the globe does read as cream-white; the leaves are the problem (too dark and thin).

## Top fixes in priority order

1. swordfern: wider, 3-plane blocktype, scale 1.6/1.4, arching fronds with outer drooping, broader pinnae.
2. salal and oregongrape: drop `seasonalDarkerNeedles` (or add a brightness floor) and lift sprite bases to `#4A7A2A` / `#3A7028`; broader ovate / holly-like leaves.
3. huckleberry: taller (y 1.5 to 1.8), green stems, fewer, lighter berries.
4. brackenfern: triangular blades on stalks, 1.3 block high.
5. camas: tall visible blue spike (`#5A5FD0`), above leaf tuft.
6. devilsclub: darken leaves to `#4F8A2E`, raise to 2 blocks, add spines.
7. trillium: shrink the oversized bloom; oxalis leaf colour; beargrass leaf brightness.
8. manzanita red bark; rhododendron bigger trusses; salmonberry trifoliate leaves; blackberry berries.
