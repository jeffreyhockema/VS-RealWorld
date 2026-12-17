# Photo review round 3: westside conifers

Pass of 2026-12-05. Species: douglasfir, westernhemlock, redcedar, sitkaspruce, grandfir, noblefir. Judged against `reference/photos/<species>/` (gitignored) with the `-v3.jpg` montages, and the fresh in-game shots in `scratchpad/rige/species-conifers-wc2/` (lineup shots for all six, block shots for hemlock and Sitka). I also ran `treerender.py --view side --compare game:fir` for Douglas-fir and noble fir (`scratchpad/review-wc-r3/`). Mature treegen files were read for parameters. No asset or code was edited. Builder claims were ignored.

Limits: the in-game shots look up from the ground, so overlap hides some openness. Hemlock, cedar, grand fir and Sitka renders were not run; their crown notes come from the in-game shots. Block shots for Douglas-fir, cedar, grand fir and noble fir were judged from the v3 montages only.

## Verdict table

| Species | Crown / silhouette | Bark | Foliage | Size | Distinct in a stand | Verdict |
|---|---|---|---|---|---|---|
| douglasfir | tapered cone, long clear bole, leafy top; still denser than the photo | good | yellow-lime, slightly bright | right | yes (lightest, broadest cone) | minor fixes |
| westernhemlock | narrow dense spire, lacy droop; top is a thin needle | too dark, near black | feathery, good texture; yellow-olive | right | confusable with grand fir and cedar | minor fixes |
| redcedar | narrow dense cone with a short bare spike on top | good | dense, plausible | a little small | confusable with hemlock | minor fixes |
| sitkaspruce | best crown of the set: open, tiered, drooping with upturned tips | too orange, leopard-spotted | dark, good | right | yes, the clearest | minor fixes (bark only) |
| grandfir | narrow cone with short bare tip; no flat shelves | acceptable | dark, uniform | right | no, reads as a second hemlock | minor fixes |
| noblefir | stiff level tiers with sky gaps, rounded top | good (grey platy) | blue-green, distinctive | right | yes | good |

## Round 2 fixes: done, and did they work?

Every crown fix on the list was applied, and the crowns changed for the better. Values are the mature treegen files as read.

- Douglas-fir crown: done. `branchWidthMultiplierEvolve` is now -0.10 (was +0.20), `branchStart` 0.42, `branchSpacing` 0.03, `branchQuantity` 4, `gravityDrag` 0.10, `angleVertEvolve` -0.20. It worked: the round blob on a pole is gone. The side render shows a widest-low, tapering cone, a clear bole and a foliage-covered leader. It is still much denser than the photo, which shows a few separate drooping tiers (see Douglas fix 1).
- Hemlock bark lightened: done in the file, but not enough. In 1c the log is still charcoal grey-black (about `#3a3a38`), not the grey-brown of the photo. Not fixed.
- Hemlock leader and tiers: `dieAt` is now 0.02 and `branchSpacing` 0.025, `branchQuantity` 5. The crown shows some lacy droop, but the very top is still a thin needle, not a nodding leader. Partly worked.
- Cedar `dieAt` (was 0.01, now 0.002), `branchStart` (0.3), `gravityDrag` 0.20 and `angleVertEvolve` +0.15: done. The antenna is much shorter, but a 3-4 block bare spike still shows in 2a. Partly worked.
- Sitka: `branchStart` 0.58, `gravityDrag` 0.14, `angleVertEvolve` +0.15, `branchSpacing` 0.03: done. This is the biggest win of the round. The crown now droops with upturned tips and shows gaps. The bark brick pattern is gone, but the replacement is too loud (see below).
- Grand fir: `dieAt` 0.002, `branchWidthMultiplierEvolve` -0.06, `gravityDrag` 0.08: done. The blob is gone and the cone is clean, but the "flat shelves" intent did not come through (grand fir fix 1).
- Noble fir: `branchSpacing` 0.075, `branchQuantity` 4, `dieAt` 0.005: done. It worked. The tiers and sky gaps are visible in 5a and in the render.
- Brick bark on spruce, grand fir and noble fir: re-done. Noble fir and grand fir are now acceptable, vertical, grey-brown and red-brown. Sitka went too far the other way (see below).

## douglasfir: minor fixes

What matches:
- Tall straight clear bole, tapered cone, leafy top; at 49 m it is the right size and the lineup in 0a reads as Douglas-fir in a stand.
- Bark: dark furrows, red flecks, vertical ridges. It matches the old-growth photo well.
- It is much more open than vanilla `game:fir` in the side render (leaves are noticeably less than half as dense), as the calibration asks.

Top 3 remaining fixes:
1. Still too full for the photo. The photo is a thin leader with separate drooping whorls and big sky gaps. Raise `branchSpacing` avg 0.03 to 0.042 (var 0.012) and drop `branchQuantity` avg 4 to 3 (var 1). In the render the middle crown is a solid mass from y 20 to 40 m.
2. Bare leader. The side render shows a 5 m bare stick above the top foliage (y 44 to 49 m). Raise the top: lower `widthloss` slightly or make the last branches longer (`branchWidthMultiplierEvolve` -0.10 to -0.05) so foliage reaches within 1-2 blocks of the tip.
3. Foliage colour. It is a lime-yellow that is lighter than the photo's dark blue-green with bright new tips. Shift the base toward `#4a6a2e` with highlights at `#8aa84a` (now roughly `#6f8a38` and brighter). Keep it the lightest of the six, but not neon in sun.

## westernhemlock: minor fixes

What matches:
- Narrow spire, drooping lacy foliage and the dense feathery leaf texture (1c) read like hemlock. The in-game crown shape is a good match for the species' narrow, drooping look.
- 45 m size is right. It is the most recognisable of the narrow cones.

Top 3 remaining fixes:
1. Bark is still the wrong colour. It reads as coal in 1c. Target mean `#6a5f52`, furrows `#3a3732` (not near-black), lit ridges `#8a8a81`, a few `#8a6a58` red tinges. Real hemlock is grey-brown to cinnamon-grey, not black.
2. Nodding top. The last 2-3 blocks are a straight needle. Raise `dieAt` avg 0.02 to 0.035 (var 0.015) and give the top branches a little more sideways reach, so the leader ends thin with a slight bend. If that is not controllable, accept it (see diminishing returns).
3. Foliage is yellow-olive in the block shot while the crown reads dark; cool the leaf tint: base `#3f5a2c`, highlights `#6f8a54`, plus a few `#aabcb1` underside pixels. This helps tell it apart from cedar and grand fir.

## redcedar: minor fixes

What matches:
- Dense, dark, drooping foliage and a heavy cone; vertical stringy bark matches the bark photo (long fibrous ridges, red-grey brown).
- Taller than the others in the cone shape: gives a good "dense mass" look in a stand.

Top 3 remaining fixes:
1. Spike top. The 2a lineup still shows a 3-4 block bare leader. Set `dieAt` var 0 (done) and extend foliage to the tip as for Douglas-fir fix 2, or accept as the "spike-top cedar" look on `-old` only.
2. Crown too much like hemlock. Real cedar is wide-based, with a fluted flared trunk and sweeping, hanging sprays. Raise `branchWidthMultiplier` 0.23 to 0.27 and `branchStart` 0.30 to 0.22, so the lower crown flares. `gravityDrag` 0.20 to 0.26 for visibly hanging lower sprays.
3. Colour. The foliage reads the same olive as hemlock. Move it yellow-green and flat: base `#4f6b2c`, highlight `#7d9a40` (cedar is the yellowest dark green), with fewer light pixels than hemlock.

## sitkaspruce: minor fixes

What matches:
- The crown is now the best in the set: widest at a third down, horizontal tiers that droop with upturned tips, sky between tiers, a leafy pointed top (3a). It also reads as Sitka among the others.
- Dark blue-green foliage suits the species, and the crown is clearly open versus vanilla.

Top 3 remaining fixes:
1. Bark is too orange. In 3c the tile is a grey base with bold orange and black spots plus green lichen, which reads as leopard or birch-like, not Sitka. The photo is grey-purple, with curled scaly plates and narrow dark cracks. Drop the orange: flecks at about `#7a5846` and only on about 3% of pixels, base `#695756`, plates in `#8a7f7c`, cracks `#26201f`, lichen `#9aa88a` on about 5%.
2. Bole base. The photos show a heavy, flared buttress; the game shows a straight pole. Optional: raise `widthloss` slightly at the base if the treegen allows it. Low priority.
3. Needle texture: keep the colour, but the sprays could be a little stiffer and shorter; low priority, polish only.

## grandfir: minor fixes

What matches:
- Clean narrow cone, no more blob or bare pole; dark glossy green, correct size (45 m).
- Bark is acceptable now: vertical, red-brown with dark furrows, differing from noble fir's grey.

Top 3 remaining fixes:
1. Too like hemlock. The photo shows a rounded, irregular open top with flat, level sprays. In 4a the crown is a smooth uniform cone. Use `branchVerticalAngle` avg 1.72 to 1.57 and `gravityDrag` 0.08 to 0.0, `branchSpacing` 0.03 to 0.04, `branchQuantity` 4 to 3, so that level tiers with gaps show. Keep it narrower than Douglas-fir.
2. Top. The tip is a short bare stub. Make the top round off: `dieAt` avg 0.002 to 0.04 with `branchWidthMultiplierEvolve` -0.06 to -0.02, which gives the "dome" the file comment asks for.
3. Foliage. It is uniformly dark and flat. Add lighter two-tone sprays: base `#3d5a30`, highlight `#6e8f4c`, with the upper face lighter than the lower so the flat shelves read.

## noblefir: good

What matches:
- Stiff level tiers, sky between whorls, rounded top, narrow crown on a tall clear bole (5a and the side render). It matches the photo's whorled form closely and clearly beats vanilla for openness.
- Blue-green foliage is unique in the set (`#425b5f` to `#62807f`), and the grey platy bark with red-brown tinge matches the bark photo well.
- Distinct from every other species in a mixed stand.

Remaining notes (below the top-3 bar):
1. In 5a some of the smaller trees show a bare 4-8 block trunk with a leaf tuft on top. Check the young and sapling `dieAt` and top-branch values; these look like broken leaders. Real noble fir keeps leaves to the tip.
2. Optional: slightly more droop at the lowest tier (`gravityDrag` 0.0 to 0.04 on the lowest branches) as in the photo.

## Bark, in one table

| Species | State in game | Target mean | Furrow | Lit ridge |
|---|---|---|---|---|
| douglasfir | good | `#5a4535` | `#1a1008` | `#8a7565` |
| westernhemlock | too dark | `#6a5f52` | `#3a3732` | `#8a8a81` |
| redcedar | good | `#593f30` | `#2a1b14` | `#95715a` |
| sitkaspruce | too orange | `#695756` | `#26201f` | `#8a7f7c` |
| grandfir | acceptable | `#5e4a3d` | `#1f1510` | `#8d7a68` |
| noblefir | good | `#6a5a58` | `#2a2224` | `#a39a96` |

## Mixed-stand distinctness

Now clearly distinct: noble fir (stiff tiers, blue), Sitka spruce (open, drooping), Douglas-fir (broad, light green cone). Still confusable: hemlock, redcedar and grand fir, all dark narrow dense cones. The differences to push are: hemlock gets a thin nodding top and cooler green; cedar gets a flared base and yellow-green; grand fir gets flat level tiers.

## Diminishing returns

- noblefir: done. Only the stub-top check remains, which is a bug fix, not art.
- sitkaspruce: crown is done. One bark retint and it is finished; anything beyond is polish.
- douglasfir: the shape is right. The openness and leader tweaks are small, and further changes are polish.
- Foliage textures across all six are at the point where players will not notice more changes; leave them unless a tint is needed for stand separation.
- Not yet at that point: hemlock, redcedar and grand fir, because the three still look alike at a distance. One more round on tint and tier structure would help there.
