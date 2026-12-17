# Photo review round 3: dry and high conifers

2026-12-05. Independent read against photos; builder claims ignored. No asset or code edited.

Material: r11 in-game shots (`species-pines-all\<id>-1-lineup/-2-crowns/-3-blocks`, heights from chat.txt), `reference/photos/<species>/<species>-v3.jpg` plus the photos themselves, `treerender.py --lineup` for all six, `--view closeup` for old subalpinefir and juniper (renders in `scratchpad\review-dh-r3\`), `treepreview.py` block counts. Compared against vanilla scotspine / fir in the same shots.

## Verdict table

| Species | R2 | R3 | Top remaining fix |
|---|---|---|---|
| ponderosapine | minor fixes | **good** (minor polish) | bark still a diagonal rope of orange; add grey flake and dark furrows |
| lodgepolepine | good | **good** (diminishing returns) | none needed; optional flake clustering |
| shorepine | needs fixes | **minor fixes** | no crooked stem or pad layering; reads as a small dome oak; bark near black |
| westernjuniper | minor fixes | **needs fixes** | foliage still olive-yellow; old crown is flat horizontal slabs plus a vertical spike |
| mountainhemlock | needs fixes | **minor fixes** | slight lean in preview; bark grid mostly fixed; crown dense but good |
| subalpinefir | minor fixes | **minor fixes** | bark still birch-like pale grey; old is 216 blocks vs 130-150 |

Diminishing returns: **lodgepolepine, ponderosapine, mountainhemlock** (stop after the one-line items). Subalpinefir is nearly there (bark only). Shorepine and western juniper still have real, visible work.

## Round 2 fix check

- Ponderosa bark: orange hue held. Pattern is better in game (reads as twisted rope, not columns) but it is not plated.
- Hemlock scythe lean: mostly fixed in game (tall straight spires). The treerender mature still leans to the right about 4 blocks over 20 m, and old is slightly off-axis. Minor.
- Shorepine lean: fixed. In-game trees now stand upright with a 1-2 block black trunk and a broad crown (no more fallen hedges).
- Juniper bark: good, kept. Juniper foliage hue: NOT fixed (still olive-yellow). Floating cubes and stray spike: spike still present on old.
- Subalpinefir pale bark through crown: still present in render (grey blocks inside the column) and in game (pale bare trunk shows through crown top and a pale zigzag trunk above the crown).

## ponderosapine: good

Matches: orange-rust bole under a dark open crown, tall bare trunk (old 41 m, mature 27 m) is the best identity in the set and is clearly unlike vanilla scotspine (21 m). Crown is open, layered, flat-topped with irregular lobes and few floating cubes; foliage is a dark blue-green with needle-stroke texture and sits well next to vanilla density.

Remaining (all small):
1. Bark: photo is grey-silver plates with orange furrows; ours is uniformly orange-pink with a diagonal rope twist at block scale. Mix in grey flake `#8c7c70` on about 25 percent of pixels and dark furrow `#2a1710` 1 px lines, keep the plate base `#a8603c`. Breaks the rope look.
2. Check the dark patch on the old trunk is gone (r2 flagged it; not visible in r11 lineup, so likely fixed).
3. Nothing in the treegen needs to change.

## lodgepolepine: good (diminishing returns)

Matches: narrow regular cone with a sharp top and a long bare grey pole is exactly the Cascades stand look; the stand is clearly distinct from ponderosa (grey vs orange bark). Crown is full but not dense relative to vanilla; foliage is darker green. Block-scale bark is grey with tan flakes and reads right.

Remaining (optional):
1. Logs in the blocks shot look charcoal-black with tan dashes, darker than the standing pole: lighten the log-side variant towards `#5e5b55`.
2. A bare stub shows above the leaf tip on several trees; drop `dieAt` slightly or let it be (reads as a dead leader, acceptable).

## shorepine: minor fixes

Matches: bark colour (dark grey-brown), short stem visible, wide asymmetric low crown, upright. In game it now reads as a sturdy coastal pine, distinct from lodgepole by being short (old 11 m) and broad. Foliage is a lighter yellow-green than other pines, which suits the photos.

Remaining:
1. Silhouette: the photo tree has a kinked stem and flat layered pads. In the treerender old has a symmetric bell with a hole and a floating square on the right; in game it is a round dome like a small oak. Make the crown pad-like: fewer, thicker branches (`branchQuantity` avg 3, var 1; `branchWidthMultiplier` 0.4+) with `branchVerticalAngle` about 1.1-1.3 so branches go outward, and add a mid-trunk kink (`angleVertEvolve` small sign flip) so the stem shows. Remove the floating cube at old upper right.
2. Bark: trunk reads near-black (`#1e1816` darkest). Lift the base to `#4e423c` and plate highlight `#7a6a5e`.
3. Mature leaves a long single-block-thick arm at lower left; shorten it with `branchWidthMultiplier` var down.

## westernjuniper: needs fixes

Matches: bark is excellent in the log blocks (orange-brown twisted ribbons, matches the Sierra trunk photo). Low stature (old 10 m) and wide crown (15 m) is right, and it is clearly different from every other tree in the scene.

Remaining:
1. Foliage hue: in-game and preview it is a yellow-olive (`~#6a6a2a`) with a dull speckle. Photos are grey-green `#5a6a4e` with pale blue-grey tips. Shift the leaf texture grey values so R:G:B is about 0.9:1.0:0.88 after tint (raise blue 8-10 percent, drop red 5 percent), mean grey about 100. If the species tint cannot do it, use a cooler climate colour map for this species.
2. Old silhouette: horizontal flat slabs (15 m wide, 1 block thick layers) plus a vertical 5-block bare spike. Photo is a stout 2 block bole with rounded crown lumps. Set `angleVert` for branches to about 0.8 rad (more upward than horizontal), `branchQuantity` +1, shorten `dieAt`/top so no bare leader spike, and cap branch length (`branchWidthMultiplier` 0.6 instead of long arms).
3. In game the trunk is hidden by a skirt of drooping leaf cubes on mature (sits like a bush). Raise `branchStart` to about 0.25 so 2 blocks of orange bole show.

## mountainhemlock: minor fixes

Matches: tall narrow spires with a skirt to the ground, dark green tiers, nodding top present, bark at block scale now dark ridged brown-black with a light edge (good, no longer a brick grid). In game it reads as a distinct dark spire next to vanilla fir, with proper density.

Remaining:
1. Preview lean: mature spire drifts about 4 blocks sideways over 20 m. Reduce trunk `angleVertEvolve` factor to about 0.25 so only the top 10 percent bends.
2. A pale grey bare trunk shows under the crown on some trees in the lineup (birch-like, centre tree); confirm it is not the hemlock `-h` face. The hemlock bark texture should be `#443c3c` throughout.
3. Foliage lacks the lime highlights (`#7b9a5a`) of the photo; lift tuft highlights about 10 percent.

## subalpinefir: minor fixes

Matches: dense dark narrow spires, sharp tips, tight shape matching photo 5922 and the Rainier stands. Very distinct in a stand from hemlock because of the narrower, denser column. Heights: young 8-9, mature 19, old 26 m, in range.

Remaining:
1. Bark: log blocks and the standing pale trunk read as birch (pale grey `#8d8b83`, black dashes, moss). Real subalpine fir is grey with blisters and warm tone. Shift base to `#7a766c` (darker, slightly warm), add 1x1 resin blister dots `#5a4a3a` (4-5 per tile) and vertical cracks `#4a463f`; remove the short black dash cadence. This also stops the pale blocks showing through the crown.
2. Old size: 216 blocks (mature 142; target 130-150 for old). Reduce `branchQuantity` avg 4 to 3, or increase `branchSpacing` avg 0.034 to 0.040. Height is correct; do not shorten it.
3. Old crown has horizontal gaps and a 3-4 block bare leader at the top in the preview (leaf stripe on a bare stem). Lower `dieAt` avg 0.004 to 0.002 so the tip is leafy.

## Calibration note

All six now sit at about vanilla leaf density or slightly above; none is sparse next to scotspine. Remaining differences are bark detail and the two shape problems (juniper old, shorepine pad layering), not leaf mass.
