# Graphics push r1: broadleaf family

Family: aspen, bigleafmaple, vinemaple, blackoak, blueoak, valleyoak, whiteoak, liveoak, tanoak, chinquapin, cottonwood,
redalder, oregonash, sycamore, willow, madrone, myrtle, pacificdogwood, eucalyptus, fanpalm, joshuatree. Workflow and rubric:
docs/reviews/graphics/WORKFLOW.md.

## Sheets (untracked, reference/photos/graphics/broadleaf/)

- Before: `r1/<id>.png`, one per species, plus `r1/_contact.png`. Panels: ours (shaperender, real block shapes, July | October,
  the nearest vanilla treegen beside it at the same scale) | texture strip (our bark, vanilla bark, our leaves, vanilla
  leaves, our planks, our debarked, 4x) | whole-tree photo | lineup young/mature/old | bark photo. Raw renders in `r1/raw/`.
- After batch 1: `r1-after/<id>.png` for the eight changed species (valleyoak, cottonwood, redalder, aspen, sycamore,
  eucalyptus, madrone, oregonash), same layout.
- Vanilla comparisons by form, not by colour: englishoak (the oaks, madrone, tanoak), walnut (chinquapin, myrtle, Oregon
  ash), sugarmaple (bigleaf maple), japanesemaple (vine maple, dogwood), silverbirch (aspen), riverbirch (cottonwood, red
  alder), norwaymaple (sycamore), mountainmaple (willow), kapok (eucalyptus), acacia (fan palm, Joshua tree). Climate: 11 C
  rain 0.69 for the west side, 16 C / 0.4 for the California oaks, sycamore and eucalyptus, 24 C / 0.15 for the desert.
- New reference photos (Commons, SOURCES.md in each folder): blueoak, valleyoak, liveoak, sycamore, eucalyptus, joshuatree.

## Numbers

stylecheck: bark, treetrunk, debarked, planks and leaves of all 21 species inside vanilla's bands (0 numbers outside, before
and after). vd (0 = vanilla): bark 5.7 (fan palm) to 19.8 (black oak), leaves-large 10.4 (aspen) to 17.0 (cottonwood, red
alder), planks1 9.2 to 17.0 (aspen). The texture statistics are not where this family is weak: silhouettes and crown
colour are.

## Self-scores (1-5): Sil(houette), Pal(ette), Val(ue), Pix(el style), Det(ail and identity), Craft, Ctx (in context)

Weakest first by the before scores; "a > b" is before > after batch 1. Offline only (no in-game run yet), so Ctx is a guess.

| species | Sil | Pal | Val | Pix | Det | Craft | Ctx | evidence (lowest lines) |
|---|---|---|---|---|---|---|---|---|
| valleyoak | 2 > 4 | 3 | 3 | 3 > 4 | 2 > 3.5 | 3.5 | 3 | was a haystack to the ground; now a broad weeping dome on a 6 m bole. Bark was a lattice of black crosses, now grey alligator plates. Leaves pale yellow-green at 16 C. |
| willow | 2 | 3 | 3 | 3.5 | 3 | 3 | 3 | flat-topped box crown; strip leaves read as a curtain; mint-silver tint |
| madrone | 2.5 | 3.5 | 3 | 3 > 3.5 | 2.5 > 3.5 | 3.5 | 3 | a 20 m solid ball hides the red stems (its identity); bark peel was a repeated column of khaki blobs, now ragged olive sheets with curled edges; planks very orange |
| cottonwood | 2.5 > 3.5 | 3.5 | 3.5 | 4 | 3 | 3.5 | 3.5 | was a Christmas-tree cone; now a ragged upright oval on a tall bole |
| eucalyptus | 2.5 > 3.5 | 3.5 | 3 | 4 | 3 | 3.5 | 3 | was a conifer triangle; now a high irregular crown; blue-grey foliage right |
| redalder | 2.5 > 4 | 4 | 3.5 | 4 | 3.5 | 3.5 | 3.5 | diamond became a round-topped oval; drab olive, green in October (right) |
| oregonash | 3.5 | 3 | 3 | 3 > 3.5 | 2.5 > 3.5 | 3.5 | 3 | bark was olive camouflage with pale specks, now grey-brown furrows with moss tufts |
| blackoak | 3.5 | 2.5 | 3 | 3.5 | 3 | 3.5 | 3 | July crown pale mint-lime (lightest tree of the set); bark near-black and flat |
| aspen | 3 > 4 | 4 | 3.5 | 4 | 3.5 | 3.5 | 3.5 | stepped pagoda became a narrow rounded oval high on the white bole; bark still birch-like dashes |
| blueoak | 3.5 | 3 | 3 | 4 | 3.5 | 3.5 | 3 | crown to the ground hides the bole; blue-grey right but washed out |
| sycamore | 3 > 3.5 | 3 | 3 | 3.5 | 3 | 3.5 | 3 | acid lime leaves at 16 C; patchy bark too soft (patches do not read at 10 blocks) |
| tanoak | 3 | 3.5 | 3 | 4 | 3 | 3.5 | 3 | tanoak, chinquapin, myrtle, live oak and madrone are five olive balls of one size: not separable at 20 blocks |
| chinquapin | 3 | 3.5 | 3 | 4 | 3 | 3.5 | 3 | as tanoak; reddish bark distinct up close |
| myrtle | 3 | 3.5 | 3 | 3.5 | 3 | 3.5 | 3 | as tanoak; bark pinkish scale noise |
| liveoak | 3.5 | 3.5 | 3 | 4 | 3 | 3.5 | 3.5 | dark dense dome, right, but a ball like its neighbours |
| vinemaple | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | low spreading bush, scarlet October; bark olive camouflage |
| joshuatree | 4 | 3 | 3.5 | 4 | 4 | 3.5 | 3.5 | rosettes yellow-green; the photos are dull blue-green |
| bigleafmaple | 4 | 4 | 3.5 | 4 | 3.5 | 3.5 | 3.5 | broad dome, gold October; bark fine |
| whiteoak | 4 | 4 | 3.5 | 4 | 3.5 | 3.5 | 3.5 | broad low dome, olive-bronze October; leaves fine |
| pacificdogwood | 4 | 4 | 4 | 4 | 4 | 3.5 | 4 | small tiered tree, white bracts in April, pink-red October |
| fanpalm | 4 | 4 | 4 | 4 | 4 | 4 | 4 | fan spray over the skirt; reads in vanilla's crossed-plane style |

## What changed (batch 1, offline)

- Crowns: the tall maple-archetype trees were cones because the linear limb share makes the limbs just above the crown base
  the longest. New generator option `bwet` in tools/assets/species/_form_treegen.py (additive, default linear: whiteoak's
  generator regenerates byte-identical): "quadratic" puts the longest limbs high in the crown. Used in _form_table.py for
  cottonwood, red alder, eucalyptus (ovals and domes), aspen (with steeper limbs, a narrow oval) and sycamore. Valley oak:
  quadratic share, near-level limbs (1.5), crown from 0.3 of the height, the leader stopped at 0.15, tips drooping: a broad
  weeping dome on a clear bole. Heights and crown widths unchanged (fitted as before). Saplings regenerated by make_tree.py
  --no-textures.
- Bark (tools/assets/species/_woodstyle.py, an own block at the end): valley oak plates, madrone peel, Oregon ash furrows
  and moss (see above). Only bark, bark-h, bark2, bark2-h and treetrunk of those three changed; planks and debarked are
  unchanged.
- No colour map added (the 14 custom slots are full).

## Next (batch 2, then one rig run)

1. Leaf colour in the textures (maps are full): black oak darker and greener, sycamore and valley oak less lime, blue oak
   a deeper blue-grey, Joshua tree rosettes blue-green.
2. Separate the five evergreen balls by form: madrone open, forked, red limbs showing (multi-stem, fewer limbs); myrtle low
   and wide; chinquapin a narrow oval; tanoak a tall dome; live oak broad and dark (keep).
3. Willow: an upright vase with a rounded top; shorter, angled leaf strips.
4. Bark: black oak (lighter, blocky checks), aspen (fewer, chevron marks), vine maple (grey-green, less camouflage), sycamore
   (crisper white / grey / tan patches).
5. Rig: the family's scenario (framework-wacatrees / ca-showcase / functional-trees) for the changed trees in summer and
   October.
