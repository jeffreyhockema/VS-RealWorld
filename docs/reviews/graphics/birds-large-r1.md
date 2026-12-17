# Graphics push: birds-large, round 1 (paused)

Family: raptors, waterbirds, game birds, corvids and doves (23 species): bald eagle, red-tailed hawk, American kestrel,
turkey vulture, great horned owl, northern saw-whet owl, great blue heron, brown pelican, western / California /
glaucous-winged gull, Canada goose, mallard, wild turkey, California / Gambel's / mountain quail, greater roadrunner,
common raven, American crow, yellow-billed magpie, mourning dove, Eurasian collared-dove.

Status 2026-12-13: **paused at the user's request (birds skipped for now)**. No asset was changed and no rig run was queued.

## Done

- Read the workflow, docs/birds/README.md and the generator layout (tools/birds/modelgen, texgen, shapepreview).
- Rebuilt every bird with `node tools/birds/modelgen/build.js --preview`: previews in tools/birds/shapepreview/out/
  (git-ignored). The build output was then reset to the committed files.
- Reference photos fetched and curated for the 16 species that had none (reference/photos/birds/<code>/, untracked,
  licences in each refs.json; CC0 / CC BY / CC BY-SA only): bald eagle (adult, juvenile), kestrel (male, female), brown
  pelican, the three gulls, Canada goose, wild turkey (tom, hen), the three quails (with females), roadrunner, raven,
  yellow-billed magpie, both doves. Gaps: no flight photo for goose, turkey, quails, raven, doves; eagle side views are
  upright perches; the juvenile eagle's tail is cut off; the tom is a 3/4 view.
- Bill and tail tip marks for those 34 side photos are in the session scratchpad (refmarks-large.json), not yet merged
  into tools/birds/shapepreview/refmarks.json. Merging them makes `compare.py` work for these species.

## Baseline findings (not yet a full scored sheet)

- Coordinator's stylecheck `bird` vanilla-distance scores, weakest first (use them to rank within birds only, because
  vanilla's bird band is just chicken, tree sparrow and hawk): American crow 32.0, yellow-billed magpie 31.1, Canada goose
  30.4, glaucous-winged gull 29.6 (27.4 juvenile), saw-whet owl 29.4, raven 27.9, kestrel female 27.5, great blue heron
  27.4, California gull 27.3.
- Bald eagle preview: the folded tail reads as a long thin pale rod angled down and out behind the body, not a broad
  white fan. The body looks narrow side-on, and the head is a large flat grey-white block. Silhouette scores about 3.
- Committed `gambelsquail` / `mountainquail` shapes and textures did not match a fresh build from the committed
  generator. Possible causes: stale outputs, or the small-bird agent's in-progress change to modelgen/species.js. Check
  this before rebuilding the quails.

## Next (when resumed)

1. Baseline sheet per species: ours (side and glide) | vanilla hawk or hen at the same ppb (tools/assets/entityrender.py)
   | reference photo (tools/assets/sheet.py tri). Merge refmarks-large.json and run compare.py.
2. Self-score all 23 species on the rubric.
3. Fix the weakest first in tools/birds/data and the rigs (crow, magpie, goose, gulls, saw-whet owl, raven): palette into
   vanilla's band (saturation, contrast), less noise, broader tails on raptors.
4. One batched rig run with birds-wa-ca.yaml plus `/rw birds lineup` shots.
