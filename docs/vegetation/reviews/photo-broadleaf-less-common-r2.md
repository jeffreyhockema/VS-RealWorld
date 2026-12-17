# Photo review round 2: less common broadleaves (tanoak, blackoak, chinquapin, myrtle, aspen, vinemaple, willow)

2026-12-05. Independent re-review of the round-1 fixes (`photo-broadleaf-less-common.md`), judged against the reference photos in `reference/photos/<species>/` (gitignored) and the rig7 shots in `scratchpad/rig7/species-broadleafb-all/` (lineups, above, blocks, season shots; all seven species viewed). Offline `treerender.py` side views with `--compare game:englishoak` were rendered to `scratchpad/review-blb-r2/`. No asset or code was edited. Not every file was opened individually (aspen/willow/vinemaple/myrtle montages and renders were sampled, not all 21 sizes), and no game was run.

Density calibration: the vanilla English oak is a completely solid crown (full leaf blocks, no gaps). Our tanoak, blackoak, myrtle and chinquapin crowns are about as solid as vanilla and are not worse than it. They are, however, more solid than the photos (which show open, twiggy interiors), so only the aspen, vine maple and willow, which should read open, are scored on density.

## Verdict table

| Species | Verdict | One line |
|---|---|---|
| tanoak | needs fixes | dome shape is right now, but spring (April) crown turns blue-grey (wrong season map for an evergreen) and the bark reads as cobblestone |
| blackoak | minor fixes | dome and gold/orange autumn are good; bark is a blocky "scale" cobble and the July green is too bright and close to white oak |
| chinquapin | minor fixes | oval crown and dark bark are now right; reads olive and is hard to tell from myrtle at distance; same needle season map as tanoak (April not shot, probably the same blue shift) |
| myrtle | needs fixes | olive colour fixed and the dome is good, but the bark is the same cobblestone block as tanoak (real bark is fine grey scales), and the crown is nearly indistinguishable from chinquapin |
| aspen | good | narrow crown high on a white bole, clean yellow autumn; only bark mark pattern is too birch-like |
| vinemaple | minor fixes | open bushy form and scarlet autumn work; bark is a teal-green camouflage rather than grey-green, and autumn is a single flat red |
| willow | minor fixes | the weeping skirt is gone in the offline view but the in-game mature still reads as a drooping mound; bark is near-black stripes, leaves too lime |

## tanoak: needs fixes

Matches: mature (20 m, 12 m crown) and old are broad rounded domes with a blunt top and a bare lower trunk; in the 01a lineup they read like a dense dark broadleaf and are distinct from the conifers. The crown colour in July (`#46603a`-ish, darker and greyer than the oaks) is a good match for the photo foliage `#46503c`. Leaf texture is lance-shaped with a pale rim, correct character.

Problems:
- April shot (01s) shows all three trees blue-grey, `#4c6b6a`-ish, like a blue spruce. `tanoak/leaves.json` uses `seasonalNeedles`, which in spring is a cold blue-green map. A tanoak is evergreen and its spring flush is yellow-green, never blue. Nobody who knows Oregon would call this a tanoak.
- Bark (01c) is rounded black-brown pebbles with a thin light outline: it reads as cobblestone. The photo (Nisene Marks) is pale grey, tall vertical flaky plates with dark fissures running up the trunk, `#cfcac4` plate tops over `#2a1e1a`.
- The mature tree is still a tall oval (20 m by 12 m) with the crown starting at about 6 m; the photo crown is as wide as tall on open-grown trees. The old tree is better.

Top 3 fixes:
1. Season map. In `assets/realworld/blocktypes/tree/tanoak/leaves.json` replace `seasonalNeedles` with a map that stays green year-round (the one the other evergreen broadleaves such as madrone use, or `seasonalOlive`/the vanilla broadleaf evergreen map); target April mean about `#5b7a3a` (yellow-green flush) and July `#46603a`. Test with `/time setmonth apr` and `oct`.
2. Bark texture (not in the treegen script). Replace the pebble pattern with long, broken vertical plates: plate `#8d8780` with tops `#b9b4ac`, fissure `#2a1e1a` 1 px, plates 3 px wide by 8-12 px tall, offset every 2 rows, 5% moss `#6c7a48`. Mean about `#6e665f`, not black.
3. In `_broadleaf_b_treegen.py` the `tanoak` mature block: widen the crown. Lower `bs` from 0.25 to 0.2 and raise `ang` from 1.2 toward 1.35 (flatter limbs) and `bw` from 0.22 to 0.26 for about 14 m crown at 19 m; keep `die=0.14` so the top stays blunt.

## blackoak: minor fixes

Matches: mature is a wide, low, flat-topped dome, 1.1:1 crown to height, standing on a short dark trunk. The old tree (right side of 02a) is a huge dome and no longer a cone. October (02s-oct) is a convincing gold, orange and brown mix (`#c99a2a`, `#b8651a`), like the Yosemite photos. Bark is dark brown, the right value.

Problems:
- July green is a saturated lime `#4a8a1a`-ish. The photos are a darker glossy `#285f28`. Side by side with the white oak and bigleaf maple (lineup right side) the crown is not distinguishable in colour and only the dome size separates them.
- Bark (02c) is large dark plates with orange-brown highlights, closer to cobble or alligator-skin than the small rectangular checks in the Briones photo.
- April has a bright green flush with no pink; acceptable, no usable photo.

Top 3 fixes:
1. Darken the leaf. In the leaf texture set grey mean 125 to about 110 and apply a cast (0.92, 0.95, 0.88) so the July crown is about `#3f6a22`; add pale `#8fb878` highlight pixels at lobe tips.
2. Bark: switch to small checks: columns 3-4 px wide, 4-5 px tall, 1 px dark gap `#150d08`, plate `#3b2b20`, highlight `#6a584a`, lichen `#7a7a6a` on 2% of pixels; remove the orange edge light.
3. Treegen: the mature trunk (`ang=1.35`, `bs=0.3`) is good; just raise `bq` from 7 to 8 and `bw` to 0.34 in the mature block so the limbs are heavier and the crown is 1-2 m wider than tall, matching the photos.

## chinquapin: minor fixes

Matches: the mature render (20 m tall, 11 m wide, crown from 4 m) is an oval with a rounded top and foliage low, as in the Mt Tam photos; bark in 03c is dark grey-brown with low contrast and no red, a correct fix; wood colours fine. Distinct from conifers in colour.

Problems:
- It is still the same olive as the myrtle (`#5a6a30` vs `#566a2a`) and the two are the same oval size. At 100 m they are the same tree. Chinquapin's real cue is a clearer yellow-green with a golden underside, `#7a9a2a`.
- Uses `seasonalNeedles` like tanoak; no April/October shot was taken, so the blue spring shift seen on tanoak is probably present. Not verified.
- The crown is more tidy and solid than the photos; the real tree has tufts at branch ends.

Top 3 fixes:
1. Colour: lift the grey mean from about 125 to 138 and keep the gold cast (1.18, 1.06, 0.72); aim for July `#78903a`, so the crown is lighter than the myrtle. Swap `seasonalNeedles` for the same evergreen map as tanoak and verify April.
2. Treegen, mature: raise `bq` from 8 to 10 and lower `bw` from 0.2 to 0.17 with `sp=0.02` for more, finer branchlets, so the leaf blocks cluster in tufts rather than one smooth oval.
3. Leaf texture: 8% rusty-gold `#b07a28` pixels (flipped undersides) as the photo shows; this also separates it from the myrtle and tanoak.

## myrtle: needs fixes

Matches: the dome is round and wide with a lower start and a blunt top (04a, 04b), and the colour is now an olive green, not teal, which agrees with the photos. Leaf has the lance shape. Planks fine.

Problems:
- Bark (04c) is the same cobblestone pattern as tanoak, just slightly lighter. Real myrtle bark is thin, fine, grey-brown, nearly smooth (Briones photo). Two different trees with identical bark is a visible clone.
- Crown colour and size are nearly identical to chinquapin (see above), and at 12-14 m width both sit in the same shape class as the white oak.
- Crown is very solid; the open form photo shows limbs through the foliage. Only mild concern because vanilla is the same.

Top 3 fixes:
1. Bark: fine and nearly smooth. Base `#4e4a44`, plate `#645a50`, cuts `#2a2622`; 2 px wide by 3-4 px tall scales, offset; 3-4 lichen pixels `#8a9aa0`; reddish `#7a5a44` in 10% of cuts. No pebble outlines.
2. Colour: darker than chinquapin and a touch more grey, `#4d6030`, via a lower grey mean (about 112) with cast (1.02, 1.0, 0.78).
3. Treegen mature: the dome is fine; to separate it from chinquapin make it wider and lower: in the `myrtle` mature block lower `bs` from 0.28 to 0.22 and raise `bw` from 0.28 to 0.32, giving about 16 m crown at 16 m; fork the trunk (add one more trunk like `quad` with `die=0.17`) for the multi-stem look.

## aspen: good

Matches: the best of the seven. In 05a the mature tree is a narrow, rounded crown sitting well above a long clean white bole, as in the Convict Lake photo (render: 20 m tall, crown 7 m wide starting at 11 m, in the target 5-8 m range). October (05s-oct) is now a clean yellow-gold `#e0b83a` with only a little orange, matching the photos. The white bole stands out strongly in a mixed stand and nothing else in the set looks like it.

Minor issues:
- Bark close up (05c) is bright white with dense black flecks and dashes. It reads as paper birch, which is exactly what vanilla birch looks like. The photo bark is chalky grey-white with sparse dark chevrons and scattered fine flecks, and is a bit darker/greyer.
- Mature crown is still a small solid cone in side view; a more oval, open crown would fit better.
- Crown colour in July is a good fresh green.

Top 3 fixes:
1. Bark: reduce the black marks to about half; change them to horizontal chevron/eye marks 3-4 px by 2 px `#1a1a1a`, few single-pixel flecks `#4a4a4a`; base `#c0c4be` with `#a6a79f` shading so it is greyer than birch.
2. Treegen mature: `bs=0.55` is right; reduce the cone by lowering `bw` from 0.3 to 0.26 and raising `ang` from 1.15 to 1.25 (flatter), and `bq` 6 to 5, for an oval 6 m wide, with a 1 block gap between bole and crown.
3. Add a trace of dark grey furrowing at the trunk base on the old class (photo graffiti: `#484445`), which makes old stems look old.

## vinemaple: minor fixes

Matches: 06a shows a low, wide, open multi-stem bush that sits under the conifers, as in the Longmire photo; size (mature roughly 8 m) is right. The October shot (06s-oct) is a vivid scarlet and orange with some yellow-green fringe, the clearest "vine maple in fall" read of any tree here; the previous review's dull dark red is fixed.

Problems:
- Bark (06c) is dark teal-green with moss-like blotches (`#4a6a5a` look), a colour no vine maple has. The photos are grey-green to grey-brown `#878f80` / `#6a5f50`.
- All crowns turn the same red at once; the photos have scarlet, orange and gold in the same stand (the 06s trees are slightly mixed, mostly red).
- July crown is very bright lime `#5fb02a`, brighter than the photos' matte `#698845`, and it is the brightest thing in the stand.

Top 3 fixes:
1. Bark: replace teal with `#6e6a52` base, `#878f80` light, `#443f33` dark, moss flecks `#5a7a3a` on 8% only, smooth vertical streaks.
2. Leaf: lower grey mean about 10%, apply cast (0.95, 0.98, 0.9) to get July `#5a8040`; keep the lobed shape.
3. Treegen: layering is fine; to get a flatter tier look raise `ang` in `vb` from 1.5 to 1.55 and drop `bq` from 1.6 to 1.3 for the mature class, so there are more gaps. For autumn variety, add a seasonal bake of 20-25% pale grey leaf pixels so that some turn orange-gold.

## willow: minor fixes

Matches: young and mature are small multi-stem bushes (mature 9 m tall, 7 m wide in the render) with long lance leaves, which is the right scale and shape for Pacific and Scouler's willow. October is a clean yellow (`#d8c030`), a good match to the Nevada photo.

Problems:
- In-game (07a) the trees still read as drooping curtains: the leaf blocks are long strips that hang vertically, so the crown reads as a small weeping willow. The photos show upright stems with leaves held out at angles, and a more open crown. This is a texture effect, not the treegen (the treegen `ang=0.7` is correct).
- Bark in 07c is near-black with vertical white-ish stripes, a zebra look; photo is grey-brown with pale ridge tops and moss `#343a3a` / `#828280`.
- Leaf colour is a vivid lime `#58b020` (07c) against the photo's grey-green `#5a6c53`; it is the brightest tree in the set.

Top 3 fixes:
1. Leaf texture: shorten the strips (14x3 to about 9x3), angle them diagonally rather than vertical, and add 15% pale `#a9b69a` pixels for the silvery underside; cast (0.95, 1.0, 0.93).
2. Bark: furrow `#1c1f1e`, plate `#343a3a`, ridge tops `#828280` as 2-3 px interlacing ridges (diamonds); drop the stripe-white edges and add moss `#4a5a32`.
3. Treegen mature (`wstems`): add a fourth stem (`n=3` already gives 4 trunks, so instead raise `lean` from 0.2 to 0.3) and lower `bq` from 3 to 2 for a more open vase; `gd=0.0` is correct, keep it.

## Mixed-stand distinctness

- Clearly distinct: aspen (white bole), vine maple (low open bush, scarlet), willow (small bright shrub), blackoak (wide dome, gold-orange October).
- Poorly distinct: tanoak, chinquapin and myrtle are three olive-to-dark-green rounded domes of 12-14 m crown. At lineup distance tanoak is slightly darker and greyer, but chinquapin and myrtle are the same tree, and all three share the same cobble bark family. Against the west-side species, blackoak July (bright green dome) is hard to separate from white oak and bigleaf maple; the dark green evergreens do separate from red alder and madrone (the madrone's orange bark helps).
- Known limitation noted: a pale yellow-green for chinquapin and a silvery grey-green for willow may not be reachable with the vanilla colour maps; use the leaf texture grey values instead of the map.

## Priority list across the set

1. tanoak (and probably chinquapin, myrtle): `seasonalNeedles` blue shift on evergreens, check April and October for all three.
2. Bark: tanoak, myrtle, blackoak all use the same cobble pattern; make three distinct bark textures (tanoak pale grey tall plates, myrtle fine smooth grey, blackoak small dark checks).
3. Separate chinquapin from myrtle by colour (lighter golden-green vs darker olive).
4. Tone down lime in blackoak, vinemaple and willow July leaves.
5. Aspen bark: fewer, more chevron-shaped marks.
