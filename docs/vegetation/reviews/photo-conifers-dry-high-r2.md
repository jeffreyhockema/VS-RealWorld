# Photo review round 2: dry and high conifers

2026-12-05. Follow-up to `photo-conifers-dry-high.md` (round 1). No asset edited, rig not run.

Material:
- Textures and generators on disk now.
- New `tools/assets/treerender.py` renders (lineup jul, `--view closeup`, `--view bark`), seed 7, in `scratchpad\photo2\`.
- r8 in-game shots `r8\species-pines-all\<id>-1-lineup / -2-crowns / -3-blocks`.
- Montages (gitignored): `reference/photos/<species>/<species>-r2.jpg`. Each is a 3x3 grid. Row 1: silhouette photo, treerender lineup, in-game lineup. Row 2: bark photo, `bark.png` 3x3 at 8x nearest, in-game blocks. Row 3: foliage photo, treerender closeup, in-game crowns. The shore pine bark cell reuses the lodgepole photo, as in round 1.

Texture means are from `bark.png` on disk. Photo values are central-crop means, darkest sixth and lightest sixth, so treat them as colour direction only. In the treerender the VS game light, fog and moss are absent, so judge the in-game column for colour and the treerender for structure.

## Summary

| Species | Round 1 | Round 2 | Top remaining fix |
|---|---|---|---|
| ponderosapine | minor fixes | **minor fixes** | bark reads as regular vertical bands with dashes, not plates; old tree shows a dark trunk patch |
| lodgepolepine | needs fixes | **good** (minor polish) | bark colour now right; tan flakes too evenly spaced; crown still a little thin |
| shorepine | needs fixes | **needs fixes** | silhouette: in-game it lies down like a bush, no visible crooked stem; bark is a barcode of black rectangles |
| westernjuniper | needs fixes | **minor fixes** | bark much improved; foliage still saturated mid-green, crown a mound with a stray spike and floating blocks |
| mountainhemlock | needs fixes | **needs fixes** | bark colour fixed but pattern is a regular grid; the nodding leader was over-applied, so the whole tree bends like a scythe |
| subalpinefir | minor fixes | **minor fixes** | bark is now nearly blank pale grey; old and mature crowns are blocky columns, and bare pale bark blocks show through the crown |

## ponderosapine: minor fixes

Photos used: Dixie Mountain stand, bark 68450, Needle Detail.

Improved:
- Bark hue is now orange (mean #9a6844, was #967256; target #8a553a). It is no longer pink-beige and no longer closed cobble cells.
- In-game the trunk at distance reads as a rust-orange bole with a dark crown on top. This is the best silhouette identity of the six.
- Foliage tufts are good; the closeup shows long needle strokes, grey mean 118, cover 55 percent. Keep.

Still missing:
- **Bark pattern.** The 8x tile is 4 or 5 wide vertical bands of orange with short dark dashes at the band edges. They are too regular and repeat every ~16 px (the vertical columns are obvious in the 3x3). The photo has jigsaw plates with a broken furrow network and dark black-brown pockets. Ours has lightest sixth #c59975 and darkest sixth #492a18, versus photo #f1b68e and #170502, so contrast is about half what it should be. Fix:
  - Break the columns. Alternate plate width 4/6/5/7 px and stagger the plate ends so no two adjacent columns end on the same row.
  - Add a connected furrow network in #2a1710: 1 px lines running vertically for 8-14 px, then a 1-2 px jog sideways. Replace the isolated dashes.
  - Plate palette: #b0683f base, #d9a070 flaked top edge on about 20 percent of plates, #8a4a30 shaded underside rows.
  - Grey flake #8c7c70 on about 10 percent of pixels.
- **New problem, old lineup.** In the treerender the old tree has a dark, near-black trunk segment at about 5-12 m, a different texture from the orange bole above and below. That is probably `bark-h` or the black young-bark variant selected for a trunk section. In-game r8 shows a dark blocky patch on a tall bole too. Either the variant is being picked by height rather than age, or the rotated texture does not match. Check which block is used (`log-grown-ponderosapine-ud` versus a `-h` face). The user will see a burnt patch halfway up the old trunk.
- **Silhouette.** The old tree has a few floating leaf cubes at the crown edges and a high flat crown, which is fine. The mature crown is still a cone, 15 m wide on 27 m. Round 1 suggested `branchStart` avg 0.55 and `branchWidthMultiplierEvolve` 0.3 to get a column. Not visible in the render; check it was applied.

Verdict: minor fixes (bark pattern and the dark trunk patch).

## lodgepolepine: good

Photos used: Oregon Cascades whorled tree, latifolia_1 bark, Uinta branch.

Improved:
- **Bark** is the big win. Mean #5e5b55 against the photo #696b6a, darkest sixth #252523 against #282b2a, grey scales with tan flakes. The tan palette is close to the photo flake colour (#b88a60). It now reads clearly as lodgepole and is clearly different from ponderosa in a lineup.
- The crown is a fuller, regular tiered cone with a sharp tip and a long bare pole. The Cascades photo is matched fairly well in the closeup. Mature is 24 m with crown 9 m wide (was 7 m).
- Foliage: grey mean 113 gives a darker green than ponderosa, as requested.

Still missing:
- **Bark flakes are too regular.** The tan 3-4 x 1 px horizontal dashes sit on a near-even grid, so the 3x3 reads as polka dots of orange. Photo flakes are irregular and cluster; there are none on about 40 percent of the surface. Drop the count by a third and cluster them in 2-3 flakes per 8 px cell. Vary length 2-5 px and add a 1 px dark shadow under each. That is a polish item, not a blocker.
- **In-game blocks** shot: the foreground standing trunk is red-brown with ivy, not grey. That is probably another species in the scene (ponderosa). The log pieces are grey and correct.
- **Crown.** Still slightly sparse on old (35 m with crown only 7 m wide, the upper third is a narrow blob). Round 1 asked for +1 `branchQuantity` and spacing -15 percent. If wanted, extend the live crown downward (`branchStart` 0.5 to 0.45) for a longer cone.

Verdict: good. Optional bark flake clustering.

## shorepine: needs fixes

Photos used: Lighthouse Park lone tree, lodgepole bark stand-in, 5252 tufted foliage.

Improved:
- **Bark** is no longer salmon. Mean #4a3e39 against the target #4a4340. The darkest sixth is #120b08, a touch too black. Colour is right.
- Foliage grey mean 120 as asked.

Still missing:
- **Bark pattern is a barcode.** Black rectangles about 2 x 4 px in even rows, repeating in tight columns, so at 8x it looks like a punch card. The brightest cells are a flat #7e6f68. Real bark: blocky plates with irregular furrows. Fix:
  - Reduce the black rectangle count by about half.
  - Offset every second row by 2-3 px.
  - Make furrows 1 px, broken, and mostly connected vertically (#1e1816, not near black #120b08).
  - Add plate highlight #7a6a5e on the plate tops.
  - Add a few #8a5a3a rust crack pixels (5 percent).
- **Silhouette is the main failure.** In the r8 lineup the trees are dark masses lying almost horizontal like fallen hedges, with no visible stem. The treerender old tree has a diagonal lean of about 45 degrees with a hole in the middle, 14 m tall and wide. The photo is an upright, crooked 3-4 m stem that kinks, then a flat layered crown of separate cloud pads leaning perhaps 15-20 degrees. Fix:
  - The old and mature trunk lean must come down: if the generator uses a trunk `angleVert` bias, halve it so the stem rises 3-4 blocks before the crown begins.
  - Keep the first 3 blocks of trunk straight (`branchStart` at 0.25 or higher) so the stem shows.
  - Reduce crown to separate pads: fewer, thicker branches with wide `branchWidthMultiplier`, spaced out. Today it is one blob.
- **Foliage.** Closeup is cube-heavy and dark, mean much lower than the photo's bright yellow-green tufts (#6c7764 mean, lightest sixth #a1ba81). The strokes look fine but the closeup crown is chunky. Raise the grey mean to about 128 and keep cover at 44 percent or higher, so the tufts read as separate pads.

Verdict: needs fixes (silhouette and lean first, then bark pattern).

## westernjuniper: minor fixes

Photos used: Old Juniper Redmond-Bend, JuniperBark, scale foliage 8247.

Improved:
- **Bark** is now the most convincing in the set: twisted vertical ribbons of orange #b0693f and grey #8a7a6a with dark gaps, which matches the JuniperBark photo (orange-brown strands with grey and dark). Mean #7a533d (target #7a4a2e area). In-game it reads clearly. Possibly slightly too bright and orange (photo mean #604a3b); lower the orange ribbon value about 10 percent, and add 1-2 darker strands #3a281d.
- Foliage cover 62 percent, grey mean 107. The in-game bushes are darker and the speckle is gone.

Still missing:
- **Foliage tint.** The treerender closeup and the in-game crowns are still a fairly saturated mid-green (about #4a6a3a), while photos 8247 and the old tree are a dusty grey-olive (#504e43 shade, #687062 sunlit). Fix: grey mean to about 100 and shift the blue channel up by 1.06 in the texture, aiming for the tinted result #5a6a4e. Alternatively use a drier climate colour map for this species.
- **Silhouette.** In the r8 lineup the trees are low rounded dark bushes with no trunk. The treerender mature has a visible short trunk, and the old tree has a stray vertical spike (the dead leader, 3-4 blocks) and a loose log block on the trunk. The old-tree photo is a stout, 1.5 m wide bole under a broad rounded crown with big limbs. Fix:
  - `branchStart` for old so 2-3 blocks of stout trunk show, with a 2x2 bole.
  - Remove the stray floating blocks at the right edge of the old crown (a small number of isolated leaf cubes are drawn disconnected).
  - Check the stray log block mid-trunk on the old tree. It looks like a cross-section end-grain block placed sideways, which reads as a bug.
- Young tree is a plain plus-shaped mound; fine, but a cone tapering to a pointed top would match photo 8247.

Verdict: minor fixes (foliage hue and trunk visibility).

## mountainhemlock: needs fixes

Photos used: 0261 full tree, 15824 bark, foliage in Alpine Lakes.

Improved:
- **Bark colour** is now right: mean #443c3c (target #4a413b), darkest sixth #0e0a0a, lightest #756b69. It is dark grey-brown, not pink.
- The in-game crowns are dark green tiered cones with a skirt to the ground, and the mass (old 28 m, 16 m crown) is close to the photo.

Still missing:
- **New problem: the leader fix was over-applied.** The generator uses `angleVertEvolve: { transform: "quadratic", factor: 1.1 }` on the trunk. In the treerender every size curves like a scythe or sail, with the top of the old tree about 8 blocks out of line. The photo has a straight stem with only the last 1-2 m nodding. In-game the effect shows as leaning spires. Fix: cut the factor to about 0.35, or use `transform: "cubic"` (or whichever sharper power the engine supports) at 0.8 so only the last tenth bends. Keep the quadratic form only if it is paired with a much smaller factor.
- **Bark pattern is a regular grid.** The tile is columns of black 1 x 3 px slots and light 3 x 4 px blocks in a repeating brick layout. It reads like a Minecraft deepslate or coal-ore pattern, not deeply furrowed ridged bark. The 3x3 shows 2 px tall pale bricks between the slots at constant spacing. Fix:
  - Draw 2 px wide vertical furrows #14100c of random length 8-24 px, branching and joining.
  - Make ridge plates 4-7 px wide and 16-28 px long in #4f453d, with a #8a8070 highlight on 12 percent.
  - Add a few #5a3a2a red-brown pixels.
  - Drop the isolated slots.
- **Foliage.** Closeup is fine and star tufts read well, but it is a dense uniform block mass: no gaps in tiers, so the character of "dark, gappy tiers" is missing. Add 10 percent more branch gaps or +15 percent `branchSpacing` var. Real foliage in sun is a bright lime (#7b9a5a mean, lightest #d3f1a9), so keep a lime top-light by lifting the highlights of `leaves-small1`.

Verdict: needs fixes (leader bend and bark grid).

## subalpinefir: minor fixes

Photos used: 5922 tree, arizonica bark (stand-in), 15846 foliage with cones.

Improved:
- **Bark** no longer looks like planks. It is now a smooth pale grey #8d8b83 with a few dark marks, in line with the round 1 spec (base #8c8a82, mean target #85837a).
- The in-game crowns are narrow, dark, tapered spires with branches reaching to low heights. Identity and spire shape are good in-game and closest to photo 5922.

Still missing:
- **Bark is nearly blank.** Darkest sixth #76746d to lightest #98968e: only 34 levels of range, so it reads as a flat concrete slab. Marks are isolated vertical dashes in a regular grid. Add the specified blisters #5a4a3a (2 x 1 px, 4-5 per tile, random), vertical cracks #4a463f of 4-8 px every 8-10 px, and soft horizontal lines #a4a29a. Raise range so dark about #5a5750 and light about #a4a29a.
- **Pale bark blocks show through the crown in the treerender.** The mature and old trees show light grey squares inside the dark green column (at ~5, 8, 10 and 14 m on old), which look like holes or snow patches. Cause: pale bark (light value) is now much brighter than the dark leaves. In-game, the standing trunk in the blocks shot is dark and pine-like, so it may be a different species. Fix by either darkening the bark base to about #7a786f, or giving the trunk more branch cover so bark is hidden within the crown (`branchSpacing` smaller in the crown zone).
- **Crown shape in the treerender.** Old and mature are straight rectangular columns, 5 m wide on 21-27 m, with no taper at the top and a 1-block-wide naked stem above the crown (the top 6 m of old is a bare spike with a leaf stripe). The photo spire tapers smoothly with a sharp tip. Round 1 asked for old `branchQuantity` +1 and spacing -10 percent. It now has density but no taper. Fix: raise the top branch `angleVertEvolve` negative factor (more upswept near the top) and set `branchWidthMultiplierEvolve` so the upper branches shorten steadily, and lower `dieAt` so the spike is not bare.
- Foliage: leaves read as flat upswept sprays, in dark green, correct. In the closeup they are a bit texture-noisy (many dark pixels); fine at game distance.

Verdict: minor fixes.

## Remaining fix list, by priority

1. shorepine: straighten the stem, reduce the lean, split the crown into pads; rewrite the bark pattern.
2. mountainhemlock: reduce the trunk `angleVertEvolve` factor from 1.1 to about 0.35; redo bark with random 2 px furrows.
3. ponderosapine: break up the regular bark bands and add a furrow network; find the source of the dark patch on the old trunk.
4. subalpinefir: add contrast and blisters to the bark; fix the taper and the pale blocks inside the crown.
5. westernjuniper: cool and darken the foliage; fix the old tree's stray log block, spike and floating cubes.
6. lodgepolepine: optional flake clustering and a slightly fuller old crown.

Montages: `reference/photos/<species>/<species>-r2.jpg` for ponderosapine, lodgepolepine, shorepine, westernjuniper, mountainhemlock and subalpinefir (gitignored; do not add).
