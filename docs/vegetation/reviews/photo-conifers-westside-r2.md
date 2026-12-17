# Photo review round 2: westside conifers

Pass of 2026-12-05. Species: douglasfir, westernhemlock, redcedar, sitkaspruce, grandfir, noblefir. Judged against the photos in `reference/photos/<species>/` (gitignored) and the fresh in-game shots in `scratchpad/rigd/species-conifers-wc2/` (0a-5c plus `sheet.jpg`), with the `<species>-v2.jpg` montages for bark and leaf texture. The `-mature` treegen files were read for parameters. No asset or code was edited. Builder claims were ignored.

Limits of this review: the in-game shots are low-angle looks up from the ground, so crown openness is partly hidden by overlap. I did not run the offline renderer. The parameter diagnoses below come from reading the JSON and are hypotheses to confirm with `treerender.py`, not measured results.

## Verdict table

| Species | Crown form | Bark | Foliage | Size | Distinct in a stand | Verdict |
|---|---|---|---|---|---|---|
| douglasfir | solid rounded blob on a bare pole (wrong) | good, vertical, now close to photo | blotchy, a little yellow | plausible | confused with grand fir | needs fixes |
| westernhemlock | narrow solid spire, no nodding top | too dark and charcoal in game | good, feathery | plausible | confused with noble fir and cedar | minor fixes |
| redcedar | dark mid cone with a bare "antenna" above it | good, stringy and vertical | acceptable | crown too small and dense for the trunk | decent (fat dark cone) but the antenna reads as a bug | needs fixes |
| sitkaspruce | wide solid pyramid, hard horizontal tiers | brick-like block pattern | pixel-noise, no spray structure | plausible | most distinct, but for the wrong reason | needs fixes |
| grandfir | solid rounded-conical blob with a bare pole top | brick pattern, too pale | acceptable | plausible | confused with douglasfir | needs fixes |
| noblefir | narrow dense cone, no tier gaps | brick pattern, too grey | good (blue-green) | plausible | closest to a correct spire | minor fixes |

## Cross-species answer to the first-impression question: confirmed

Your Douglas-fir read is right, and it holds for every species. In-game crowns are solid, with almost no sky visible inside the crown envelope. The photos show open, tiered limbs. Look at the Douglas-fir photo in `douglasfir-v2.jpg`: a thin leader, whorls of separate drooping branches, and sky between every tier. In 0a/0b the crowns are dense, round, bushy masses. Only the outer edge shows any raggedness.

Species-specific shape errors:

- **Douglas-fir** reads as a round broadleaf-style crown on a pole, not a conifer. The trunk config has `branchWidthMultiplierEvolve.factor: +0.20` and the branch config has `angleVertEvolve: -0.55` with `gravityDrag: 0`. Branches get wider toward the top and curl upward. That gives a ball, or an inverted cone, where a real Douglas-fir is widest low in the crown and narrows to a pointed leader.
- **Grand fir** has the same cause: `branchWidthMultiplierEvolve +0.26` and `gravityDrag 0`. It is a blob with a stick on top.
- **Sitka spruce** has `branchVerticalAngle 1.57` (horizontal), `gravityDrag 0.05` and `branchWidthMultiplier 0.24`. It forms a wide, solid, flat-tiered pyramid. Real Sitka has a shorter, narrower crown with drooping branch tips and upturned ends.
- **Hemlock and noble fir** are the most correct. Both are narrow cones. Both are still solid. Neither has the hemlock's nodding leader or the noble fir's visible whorl gaps.

Why the crowns are solid: `branchSpacing` of 0.014-0.02 puts a whorl every few blocks, `branchQuantity` is 4-7 per whorl, and the leaf blocks fill every gap between branches. For openness, the levers in the files are bigger `branchSpacing` (0.04-0.07 so whorls separate), lower `branchQuantity` (3-4), and leaf density. Noble fir already uses `branchSpacing 0.06` and is the least blobby of the six, which supports this.

## Cross-species: the bare pole above the crown

Redcedar (2a/2b), grand fir (4a/4b) and to a lesser degree noble fir show a bare, single-block-wide trunk stick above the foliage. It looks like an antenna or a lightning rod. Real conifers carry foliage to a tapering leader. The exceptions are old broken or spike-topped cedars and snags, which are rare. Cause: `dieAt` is above zero (cedar 0.01, grand fir 0.06, noble 0.04) while branches stop short of the tip. Set `dieAt` to about 0.002 as on Douglas-fir, hemlock and spruce, or lower `widthloss` so the trunk tapers out before the crown ends. Keep the spike-top look for the `-old` cedar variant only, as a deliberate choice.

---

## douglasfir: needs fixes

What matches:
- The long straight clear bole and the overall height are right for the type.
- Bark is now the right kind: vertical flat ridges with deep dark furrows, red flecks, grey-brown mean (the 8x tile resembles the old-growth bark photo well). In 0c it reads as Doug-fir bark.
- Colour of the foliage in the lineup is a plausible yellow-olive green, a bit lighter than the other species, which is the right role.

Top 3 fixes:
1. Crown shape. Change the trunk `branchWidthMultiplierEvolve` from `+0.20` to about `-0.15` to `-0.25`, so lower branches are the thickest and the crown tapers to a pointed leader. Set `branchStart` avg to 0.40-0.45 for mature (crown about 55-60% of height) and keep 0.5-0.55 for old. Check with `treerender.py --view side` that the widest point is a third of the way down the crown.
2. Open it up and make it droop. Raise `branchSpacing` avg to 0.035-0.05 (var 0.015), drop `branchQuantity` to avg 3 (var 1.5), and give branches `gravityDrag` 0.08-0.14 with `angleVertEvolve` near `-0.2` (not `-0.55`, which curls them skyward). Target: visible tiers with sky gaps from the ground, drooping limbs that turn up at the tips.
3. Foliage texture. The leaf texture in `douglasfir-v2.jpg` is clumped bark-like strokes, grey patches all the same size. Make narrower feathery sprays (a 2-px midrib with 2-3 px needle ticks, hemlock-style), and tint a bit yellower, around `#6f8a38` base with `#97b04e` highlights. Real Doug-fir foliage is dark `#2f3a1c`-`#567059` in shade with bright new-growth tips.

## westernhemlock: minor fixes

What matches:
- The narrow spire reads as hemlock or spruce from a distance (1a/1b), and the proportions are right: tall, slim, long tapering crown.
- Feathery fine foliage reads well and the dense, drooping look suits the species.
- It is clearly distinct from the Douglas-fir and Sitka silhouettes.

Top 3 fixes:
1. Bark colour in game. In 1c the log looks near-charcoal grey-black, darker than the bark photo (grey-brown, `#6a5f52` ridges, lit `#8a8a81`). Lighten the mean from about `#5a4a3b` to `#6a5f52` and raise the furrow colour from near-black to `#33322d`. The block should look like weathered grey-brown bark, not coal.
2. Nodding leader and droop. Keep `gravityDrag 0.26`. Make the top less of a needle: raise `dieAt` avg from 0.002 to about 0.02, so the tip ends thin and one or two blocks shorter than the leading branch tips. Also reduce `branchQuantity` avg 7 to 5, `branchSpacing` avg 0.015 to 0.025, so the cone shows tiers and gaps in its lower half. Real hemlock is feathery and lacy, not a solid cone.
3. Foliage colour. Leaves in 1c look olive-yellow while the crowns look dark blue-green. Pull the leaf tint a little cooler and darker: base `#3f5a2c`, highlight `#6f8a54`, with a slight silver `#aabcb1` on a few underside pixels for the two-tone look hemlock has.

## redcedar: needs fixes

What matches:
- Vertical stringy bark matches the bark photo's long, fibrous ridges; the mean is a plausible red-grey brown.
- Dark, dense, heavy green with drooping sprays suits cedar, and the overall form (a fat, ragged cone) is acceptable at the distance.
- It is distinct from the spruces and firs because of its fat dark mid-cone.

Top 3 fixes:
1. Remove the bare pole above the crown (2a/2b). Set `dieAt` avg 0.01 to 0.002 (var 0), or move trunk top branching up. Real cedars have foliage to the tip, which is slightly drooping. Keep the spike for `-old` only.
2. Crown too small for the bole. The photo is a massive, fluted trunk with branches that start low and drooping sprays. In game the crown is a compact cone on a long stick. Lower `branchStart` avg 0.35 to 0.25 (old 0.3), raise `sizeMultiplier` from 2.4 toward 2.8, and widen the lower branches with `branchWidthMultiplierEvolve` `0.16` to `-0.05`. Cedar has a strong taper, with a wide base flare, so also raise `widthloss` slightly if the trunk looks cylindrical.
3. Droop. Real redcedar branches hang with turned-up tips. `gravityDrag 0.14` with `angleVertEvolve -0.4` is close, but raise `gravityDrag` to 0.20 and `angleVertEvolve` to `+0.15` so the tips lift. Use a flat-spray leaf texture in a yellow-green `#4f6b2c` (cedar is the yellowest of the dark greens).

## sitkaspruce: needs fixes

What matches:
- Bark colour (purple-grey, mean `#695756`) fits the photo's grey-purple lichen-flaked bark.
- It is the most obviously different crown in a mixed stand: a wide spiky pyramid.
- Size and bole are plausible.

Top 3 fixes:
1. Bark pattern. The tile has a regular brick or cobblestone look (clearly offset rectangular cells). The photo has big scaly, curled plates with crisp dark cracks, not rectangles. Break the grid: vary ridge lengths 6-20 px, tilt a few cracks, scatter lichen flecks `#9aa88a` and `#b7bdaa` on about 8% of pixels, and keep furrows `#26201f`.
2. Crown shape. A solid, wide flat-tier pyramid is more like a Christmas tree than Sitka. Lower the width: `branchWidthMultiplier` 0.24 to 0.18. Add droop with `gravityDrag` 0.05 to 0.16 and `angleVertEvolve` `-0.1` to `+0.2` so tips turn up. Raise `branchSpacing` avg 0.017 to 0.03 so tiers show gaps. Real Sitka has a smaller crown on a very long clear bole with a heavy buttress at the base.
3. Foliage texture. The `leaves-large` tile is random pixel noise, with no needle or spray structure. Replace it with directional sprays, 2-3 px midribs with short stiff needle ticks (Sitka needles are sharp and stiff, not feathery), and shift the green to a blue-green `#3d5a3c` with `#6f8f6a` highlights.

## grandfir: needs fixes

What matches:
- The overall height and crown size is plausible, and the colour is a dark glossy green.
- The slightly lighter, greyer bark suits the species (grey-brown, furrowed).

Top 3 fixes:
1. Crown shape and pole. In 4a/4b it is a solid rounded blob on a bare stick, and it sits very close to the Douglas-fir silhouette. Real grand fir has a narrow-conical, layered crown with flattened sprays in two ranks, pointing to a leafy leader. Set `dieAt` 0.06 to 0.002 and `branchWidthMultiplierEvolve` 0.26 to `-0.2`. Use `branchStart` 0.3 to 0.4.
2. Droop and tiers. `gravityDrag 0.0` plus `angleVertEvolve -0.25` gives skyward-curving arms. Use `gravityDrag` 0.06-0.10 and `angleVertEvolve` near 0, with branches more horizontal (`branchVerticalAngle` 1.6 to 1.75) and `branchSpacing` 0.025-0.035. The aim is flat shelves of foliage with gaps.
3. Bark. The block uses a brick-like regular pattern (see 4c) and a grey-tan mean `#705c4e`. The photo shows red-brown, deeply furrowed old bark with darker ridges. Switch to vertical wandering furrows, ridge mean `#5e4a3d`, lit edge `#8d7a68`, furrows `#1f1510`, and a few `#7a4a32` flecks. Fix the brick look so it does not match noble fir.

## noblefir: minor fixes

What matches:
- Narrow, spire-shaped, dense blue-green crown reads as noble fir at a distance (5a/5b).
- The blue-green foliage tint is distinct and correct for the species, and no other tree in the set has it.
- Fairly widely spaced whorls, with the largest `branchSpacing` (0.06) in the set.

Top 3 fixes:
1. Bark pattern. 5c is the cobblestone brick look: rounded rectangles with mortar lines and a flat grey mean `#77615b`. Photo: purple-grey scaly plates, platy, with narrow dark cracks, and often a red-brown tinge in the cracks. Use irregular plates, ridge mean `#6a5a58`, furrows `#2a2224`, a few `#7a5846` red tinges.
2. Crown. It is the best of the set but still a solid cone. The photo shows strongly tiered whorls with stiff horizontal branches and visible gaps between tiers. Raise `branchSpacing` avg 0.06 to 0.075 and `branchQuantity` avg 5 to 4 (var 1). Keep `gravityDrag 0` (noble fir branches are stiff and level). Set `dieAt` avg 0.04 to 0.005 to stop the bare tip.
3. Foliage. Keep the blue-green. Make sure highlights stay at about `#62807f` and shadows `#425b5f`. Make the sprays upturned along the branch (noble fir needles curve up), so tiers look like shelves from below.

---

## Bark, in one table

| Species | Verdict on bark in game | Target mean | Furrow | Lit ridge |
|---|---|---|---|---|
| douglasfir | good | `#5a4535` | `#1a1008` | `#8a7565` |
| westernhemlock | too dark | `#6a5f52` | `#33322d` | `#8a8a81` |
| redcedar | good | `#593f30` | `#2a1b14` | `#95715a` |
| sitkaspruce | brick, needs plates | `#695756` | `#26201f` | `#a8a19d` |
| grandfir | brick, too pale | `#5e4a3d` | `#1f1510` | `#8d7a68` |
| noblefir | brick, too grey | `#6a5a58` | `#2a2224` | `#a39a96` |

## Mixed-stand distinctness

From a distance the six collapse into three groups:
1. Douglas-fir and grand fir (round blobs on poles). Fix: make Douglas-fir conical with droop and gaps, grand fir a flat-shelf narrow cone.
2. Hemlock, noble fir and cedar (dark narrow cones). Fix: hemlock gets the lacy droop and a thinner nodding top, noble fir gets stiff level tiers with gaps and a blue cast, cedar gets a wide low-branching shaggy base with drooping sprays and a yellower green.
3. Sitka spruce stands alone (wide pyramid), but it should also droop and be narrower.

Order of work with the best payoff for effort: (a) flip the `branchWidthMultiplierEvolve` signs and remove `dieAt` bare tops on Douglas-fir, grand fir and cedar; (b) widen `branchSpacing` and lower `branchQuantity` across the set for openness; (c) re-do the three brick bark tiles (spruce, grand fir, noble fir).
