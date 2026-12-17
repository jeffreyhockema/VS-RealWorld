# Birds, small (passerines and small birds): round 1, paused

Family: acorn woodpecker, northern flicker, Anna's hummingbird, American robin, varied thrush, Swainson's thrush, barn
swallow, cliff swallow, black-capped chickadee, chestnut-backed chickadee, bushtit, ruby-crowned kinglet, dark-eyed junco,
song sparrow, spotted towhee, California towhee, house finch, European starling, Brewer's blackbird, red-winged blackbird,
western meadowlark, Steller's jay, California scrub-jay, Canada jay (24 species, 38 forms). Paused on 2026-12-13 at the
user's request (birds skipped for now), after the baseline and a first offline batch. No rig run was made.

## Sheets (reference/photos/graphics/birds-small/r1/, untracked)

- `before/<code>.png` and `after/<code>.png`, one per species: ours side | 3/4 | flap | glide | ours from about 20 blocks
  (box-downsampled, as mipmaps would) | vanilla tree sparrow at the same scale | its far view | reference photo (where one exists).
- `before/grid.png` and `after/grid.png`: every form side-on at the same scale next to the vanilla tree sparrow, with its far view.
- Made with scratch scripts (offline renderer tools/birds/shapepreview/render.js); not committed. The shared
  tools/assets/entityrender.py and sheet.py came later and were not used yet.

## Baseline findings

Nearest vanilla: the tree sparrow (passerine, 1.22, unused by any entity), the hawk and the chicken. Vanilla's sparrow
stands upright (body about 20 deg nose up, neck at 45 deg), on long legs (about 2.2 voxels of leg and foot on a 5.6 voxel
body and head), with a big head; 2 px per voxel everywhere (density 1.0); face marks are separate thin boxes (eyes,
eyeliner, eyeshadow); a three-plate stepped wing; calm, saturated colour patches with few distinct colours.

Ours, before: crouched, horizontal bodies (posture 14-24) on short legs, so small birds read as low slabs next to vanilla;
muted palette (paint.js mutes saturation to 0.74), noisy texels (ncol 0.8 against vanilla's 0.28, loc up to 2x); heads up
to 4 px per voxel (density 1.1-1.6, outside vanilla's 0.96-1.02 band); flat near-black birds (red-winged and Brewer's
blackbird males, p98 about 64, vanilla's lowest is 108); the red-winged blackbird's red epaulet was invisible (the
override named only the `arm` role, and the coverts plates cover it in the folded wing); the robin's back read black.
Model craft and animation are shared rigs (37-40 elements, validator clean, full animation set) and look sound.

## Self-scores (1-5; offline, after batch 1)

Lines: Sil(houette), Pal(ette), Val(ue/contrast), Pix(el style), Det(ail/identity), Mod(el craft), Anim(ation); In context
not scored (no in-game check yet). Evidence for the lines common to the family: Mod 4 = shared rigs, validator clean, no
z-fighting, but no vanilla-style stepped wing plates or face-mark boxes; Anim 4 = idle, look, peck, hop, takeoff, flap,
glide, land, sing, preen, scratch, sleep, die all play in the previews, not yet seen in game; Pix 4 = density now 1.0
like vanilla, still noisier than vanilla.

| Species | Sil | Pal | Val | Pix | Det | Mod | Anim | Note (weakest first) |
|---|---|---|---|---|---|---|---|---|
| Acorn woodpecker | 3 | 3 | 2 | 4 | 3 | 4 | 4 | harsh black/white (std 84, vd 34); the white forehead-to-throat "clown face" barely reads |
| Brewer's blackbird | 3 | 3 | 2 | 4 | 3 | 4 | 4 | male still a dark blob (p98 75); gloss added but weak; female fine |
| Red-winged blackbird | 4 | 3 | 3 | 4 | 4 | 4 | 4 | epaulet (red, buff border) now shows; male still very dark |
| Barn swallow | 3 | 3 | 3 | 4 | 4 | 4 | 4 | vd rose 21 to 28 with the stronger saturation: undo for this one (next) |
| Cliff swallow | 3 | 3 | 3 | 4 | 3 | 4 | 4 | same saturation regression; pale rump and forehead small |
| Anna's hummingbird | 3 | 3 | 3 | 4 | 3 | 4 | 4 | tiny; gorget reads; same saturation regression |
| Bushtit | 3 | 3 | 3 | 4 | 3 | 4 | 4 | grey blob (true to life); same saturation regression |
| Spotted towhee | 4 | 4 | 3 | 4 | 4 | 4 | 4 | bold black hood, rufous flanks, white spots; high contrast (std 65) |
| Black-capped chickadee | 3 | 4 | 3 | 4 | 4 | 4 | 4 | cap, white cheek, bib read up close; small at distance |
| Chestnut-backed chickadee | 3 | 4 | 3 | 4 | 4 | 4 | 4 | as above, chestnut back reads |
| Ruby-crowned kinglet | 3 | 4 | 4 | 4 | 3 | 4 | 4 | dull green ball (true); eye ring and wing bar small |
| Western meadowlark | 4 | 4 | 3 | 4 | 4 | 4 | 4 | yellow breast and black V read; back streaks busy |
| American robin | 4 | 4 | 4 | 4 | 4 | 4 | 4 | upright now; back lightened to grey-brown; orange breast reads far |
| Swainson's thrush | 4 | 4 | 3 | 4 | 3 | 4 | 4 | olive back darkened, breast spots stronger; spectacles faint |
| Dark-eyed junco | 4 | 4 | 4 | 4 | 4 | 4 | 4 | dark hood, brown back, white belly read far |
| Song sparrow | 4 | 4 | 3 | 4 | 4 | 4 | 4 | streaky brown, reads like vanilla's sparrow |
| Northern flicker | 4 | 4 | 3 | 4 | 4 | 4 | 4 | barred back, spotted belly, black bib |
| House finch | 4 | 4 | 4 | 4 | 4 | 4 | 4 | red head and breast read far |
| European starling | 4 | 4 | 3 | 4 | 4 | 4 | 4 | yellow bill, spotted; dark |
| California towhee | 4 | 4 | 3 | 4 | 3 | 4 | 4 | plain brown (true); rusty vent small |
| Varied thrush | 4 | 4 | 4 | 4 | 4 | 4 | 4 | orange and slate, breast band |
| Steller's jay | 4 | 4 | 4 | 4 | 4 | 4 | 4 | crest, black front, blue body |
| California scrub-jay | 4 | 4 | 4 | 4 | 4 | 4 | 4 | blue and grey, necklace |
| Canada jay | 4 | 4 | 4 | 4 | 4 | 4 | 4 | grey, white face, dark nape |

stylecheck `bird` vd (0 = vanilla; the vanilla band is only 24 textures, mostly chicken, so rank within birds only):
family mean 26.1 before, 25.4 after. Biggest gains: house finch female 26.9 to 20.6, junco 28.4 to 23.0, chickadee 30.2 to
25.2, Swainson's thrush 30.0 to 25.9, flicker 28.0 to 23.0, robin male 28.2 to 26.2, red-winged blackbird male 33.9 to 31.9.
Worse: barn swallow 20.9/22.5 to 27.8/28.7, Anna's hummingbird male 24.0 to 28.5, bushtit 24.6 to 27.7, acorn woodpecker
31.8 to 33.6, European starling breeding 20.4 to 23.1.

## Done (batch 1, offline, committed)

- `tools/birds/modelgen/species.js` (shared, additive): a species-wide `style` and per-form `style` now reach paint.js
  (they were dropped by form resolution before). Species without `style` are byte-identical (checked: mallard, American
  crow, red-tailed hawk, great horned owl, Canada goose).
- All 24 species: `style` (saturation 1.15, contrast 0.9, brightness 0.98, noise 0.06, mottle 0.06) and `texel` 2 px per
  voxel everywhere (vanilla's density).
- Upright, vanilla-like stance: posture +4 to +14 deg and longer legs (leg 0.13-0.19 of length) for the perching and
  ground birds; swallows and the hummingbird unchanged; jays longer legs only. Acorn woodpecker posture 33 (34 z-fought).
- Red-winged blackbird male: epaulet on arm and coverts plates, red with a buff lower border; scaled sheen on the black.
- Brewer's blackbird male: purple-gloss head, green-gloss body (scaling pattern). Robin male: grey-brown back and wings.
  Acorn woodpecker: blacks lifted with a blue-black sheen, rump less white. Swainson's thrush: darker olive, stronger spots.
- Entity types regenerated (hitboxes follow the new shapes); bird validator clean. validate.py's 3 problems are plant
  lang names (cholla, heather), not birds.

Not committed: `itemtypes/creature/creature.json` (regenerated by gen-species.js; it also holds the large-bird agent's
uncommitted quail changes, so it is left for whoever commits next to regenerate). Reference photos fetched for the WA/CA
species without refs (reference/photos/birds/<code>/candidates/, untracked, not curated yet; some fetches hit HTTP 429).

## Next (when birds resume)

1. Undo the stronger saturation for the swallows, the hummingbird and the bushtit (already saturated or grey; saturation
   about 0.9 and the old noise), and re-check the starling.
2. Acorn woodpecker: clown face (white forehead joined to the cream throat in front of the eye), softer black/white contrast.
3. Black birds (both blackbird males, starling): stronger gloss so p98 gets to 100 or more; the large-bird agent has the
   same problem with the crow and raven: a shared "gloss" pattern in paint.js would help both (additive).
4. Vanilla-style geometry: stepped wing plates and face-mark boxes like the tree sparrow's would lift Mod and Det for the
   whole passerine rig (shared rig: needs to stay additive behind an option).
5. Curate the fetched photos into refs.json, redo the sheets with tools/assets/entityrender.py and sheet.py, then one rig
   run (birds-wa-ca.yaml, /rw birds lineup small) for In context.
