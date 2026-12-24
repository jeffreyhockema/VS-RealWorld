# Fauna rework 2026-12-21: striped skunk, western spotted skunk, Virginia opossum (skunks)

Brief: FAUNA-REWORK-2026-12-21.md, section "skunks". Before: all three 3.6 (gallery 2026-12-21: opossum snout a tube with a pink cap; striped
skunk's tail two square boxes; spotted skunk mostly black with a few marks).

Rebuilt from scratch the way the round-2 badger and ringtail were (badger-f2.md), with make_badger_lib.py imported, not changed.

## Files

- tools/assets/fauna/make_skunkopossum_f3.py: the six shapes and seven skins (parts, painters). Run it alone:
  `tools/.venv/Scripts/python.exe tools/assets/fauna/make_skunkopossum_f3.py [skunk/adult ...]`. `SKOP_SCRATCH=<dir>` writes a trial build
  elsewhere; `SKOP_TEX_ONLY=1` writes the skins only.
- make_skunkopossum_f3anim.py: every animation, with the badger family's Poser (legs solved so the feet stay put).
- make_skunkopossum_f3sheet.py: offline sheets (views, yard beside the raccoon, film strips, photo overlay).
- make_skunkopossum_f3scenario.py: tools/clientrig/scenarios/fauna3-skunks.yaml.
- make_skunkopossum.py: its shapes_and_skins() now calls the f3 generator. **Do not run make_skunkopossum.py's main for the entities**: its
  entity writer predates the biorealm attributes added since and drops them (seen in this round, the four entity files restored from HEAD).
  For the coordinator: either the biorealm rows go into that writer, or the entity part is retired.

Unchanged: entity files, entity codes, variants, texture file names and the `skin` key, items, drops, spawn rows, AI, sounds, client sizes,
and every animation code (walk, run, sniff, attack, death, hurt, idle, dive, sit, lie, sleep, gather, eat; skunks warnwalk, spray, handstand;
opossum playdead, hiss) with its frame count and end mode. The element names changed (the shapes are new), which nothing outside the shapes
uses; the body keeps the Center attachment point.

## What vanilla does (raccoon, fox; shapes and skins read 2026-12-21) and what was taken

| Vanilla | Here |
|---|---|
| Raccoon: body +15, abdomen -20, two big masses tilted against each other; fox body +1, neck -29, head +36 | Skunk chest +15, abdomen +12, rump -36: the back climbs in one slope from the low shoulders to the high hips and falls to the tail. Opossum chest +9, abdomen +9, rump -32 |
| Leg slabs wider than the leg below; feet a separate box | Three parts a leg (slab reaching up into the trunk, shin, flat foot), plantigrade; the skunk's long pale front claws as a plane |
| Head: mouth +15 under the skull, ears thin at 30 degrees out, cheeks as zero-thickness planes at 30 degrees | Skull, muzzle tilted down, jaw, nose; ears out at 22-30 degrees; cheek planes at 46-52 degrees |
| Tail: two boxes | Skunks: a plume of 4-5 segments, each a core box and two crossed ragged fur planes, 3.2 / 4.8 / 5.6 / 5.0 / 3.6 wide (widest in the middle). Opossum: four round naked segments tapering 1.5 to 0.5 and curling down |
| Strong value range, 1-texel strokes along the fur | Strokes of vanilla's bear/raccoon brushwork (make_badger_lib.strokes), along the tail's length on the plume |

Fur planes: a ragged skirt along each flank (both species), a cape of long guard hair and a crest down the back (opossum), a crest of
long hair over the hips (striped skunk; white on the broad-striped coat and the kit, black on the narrow coat's spine).

## The three animals

- **Striped skunk**: small pointed head held low, white blaze up the face to a white crown cap, the cap parting over the shoulders into two
  broad white bands on the upper flanks (narrow coat: black spine between; broad coat: nearly joined), glossy black with brown-grey
  strokes, short legs, the plume with a white streak along its top, frosted edges and a frosted tip. Kit: bigger round head, short
  muzzle, shorter legs and plume, browner face so its 1-texel eye reads.
- **Western spotted skunk**: slimmer and lower, weasel-like; on each side a stripe along the back and one along the flank, broken into
  dashes, a short low one on the shoulder, two bars across the hips and a spot by the tail root; forehead spot and a spot before each
  ear; black plume with a white tip a third of its length.
- **Opossum**: a long white wedge of a face (skull, muzzle, narrower snout) to a pink nose, dark ring round the eye, grey crown in a V
  behind the white face, round black ears with pale rims; grizzled grey coat in strokes with white guard hair, ragged skirt, cape and
  crest; black legs, pale pink toes; naked tail black at the root, pink-grey with ring scales, curling down at the end.
  Joey: big round head, short snout, short body and legs, no dark eye ring (young-eye rule).

## Checks (2026-12-21, before run 1)

- shapecheck: none of ours (it exits 1 on the rattlesnake's nesting depth, another agent's work in progress).
- densitycheck 0 findings. assetcheck 0 orphans, 40 of 40 colour maps (none added). scenariocheck 0 unknown, estimated 12 min.
- validate.py exits 1 on one lang key, hoe-slab, not ours.
- stepcheck 4 findings, kept: three pair a kit shape with the other kit's skin (skunk/baby with spotted-baby, spotted-baby with striped-baby),
  which the game never does; the fourth is the joey's 5x5-texel head side, where the grey crown counts as "dark" round its one black eye
  pixel. Earlier muzzle-plug findings were cured by widening the muzzles to within a texel a side of the skull.
- stylecheck entity: all inside vanilla's bands except `loc` (opossum 355, skunks 323-381, band to 288) and `flat` on two skunk skins
  (0.49, band to 0.48). The black-and-white coats are all edges (the round-1 skunks sat at 267-282 too, the round-2 badger also over);
  the noise amplitudes are already down a third from the first draft. Luminance p2/p50/p98: opossum 20/123/228, raccoon 51/123/146.
- Animations: every foot solved on the ground; the jaw dips up to 1.0 unit (5 cm) into the ground at the bottom of `eat` (skunk) and
  1.4 (opossum); the opossum's tail end 1.5 under the ground at one frame of `run`. Seen as film strips only (f3-offline/anim-*.png).

Offline sheets: reference/photos/graphics/skunkopossum/f3-offline/ (yard-<kind>.png beside the raccoon at one scale, views-, anim-, over-).

## Self-grade, offline only (runs about 0.1 high)

| Line | Striped | Kit | Spotted | Kit | Opossum | Joey | Evidence and weakest point |
|---|---|---|---|---|---|---|---|
| Silhouette | 4.4 | 4.2 | 4.3 | 4.1 | 4.4 | 4.2 | Arched back to high hips, plume widest in the middle; opossum long and low with the wedge face and naked tail. Kits are close to scaled adults in the trunk |
| Palette fit | 4.4 | 4.4 | 4.4 | 4.4 | 4.4 | 4.4 | in band but loc/flat |
| Value and contrast | 4.5 | 4.4 | 4.4 | 4.3 | 4.3 | 4.2 | full black-to-white; the opossum's grizzle is busy |
| Pixel style | 4.2 | 4.2 | 4.1 | 4.1 | 4.1 | 4.1 | loc over the band: busier than the raccoon |
| Detail and identity | 4.5 | 4.3 | 4.4 | 4.2 | 4.5 | 4.3 | stripes, blaze, frosted plume; the spotted maze about 45 % white; white face, black ears, pink nose and toes, naked tail |
| Model craft | 4.3 | 4.3 | 4.3 | 4.2 | 4.3 | 4.2 | 46/43/42/39/37/36 boxes and planes; a moiré where a skirt plane meets the shoulder slab in the offline renderer (in game: unseen yet) |
| Animation | 4.1 | 4.1 | 4.1 | 4.1 | 4.1 | 4.1 | filmstrips only; jaw into the ground in eat; handstand checked only as strips |
| In context | - | - | - | - | - | - | needs the run |

## Run 1

Queued 2026-12-21: `20261221-142543-5944-fauna3-skunks`, output reference/photos/graphics/skunkopossum/f3-1. Side: raccoon, striped skunk,
spotted skunk, opossum. 3/4 front: striped skunk and kit, spotted skunk and kit, opossum and joey. Front: striped skunk, opossum. Fields of
view from each animal's length (opossum 15-17, spotted kit 7). The broad-striped coat is a random texture alternate and may not show.

## Integration (for the coordinator)

- No entity, spawn, drop, lang or item change. make_skunkopossum.py's entity writer would drop the biorealm attributes now in the four entity
  files (see Files): do not run its main until that is settled.

## Run 1 graded (coordinator), and round 2

Grades in game against the raccoon: opossum 4.2 (was 3.6), joey 4.0, striped skunk 4.0, striped kit 4.0, spotted skunk 4.0, spotted kit 3.95.
Largest fault: the striped skunk's coat read as a cow or panda pattern: the whole back and upper flanks white with ragged black blobs and
specks, a jagged black-white edge everywhere; the plume a jumble of white and black planes with spiky ends, like quills.

Fixed, the striped skunk's colouring only (adult, both coats, and kit; shapes untouched, so only the three striped skins changed):
- A black animal: the white is now a cap on the nape (1.3 units each side of the spine) that parts over the shoulders into two bands
  along the top of the back and the upper flanks, ending 0.9 units down the abdomen's side and narrowing over the rump. Narrow coat: black
  spine 1.8 units (4 texels) between them; broad coat: 0.5; kit: 1.2. The edge moves by at most a third of a texel with the fur strokes,
  so it is nearly straight; the white's own mottle is half what it was, so no black specks inside it and no white inside the black.
  Before, the outer edge sat 1.6-2.0 units down the flank on a 2.1-unit chest, and the stroke noise moved it by up to a texel.
- The hip crest is black on the narrow coat and the kit (no white flecks), white only on the broad coat.
- Head: a white blaze one texel each side of the midline from between the eyes up, widening over the back of the skull into the nape
  cap; the muzzle's blaze only on its rear part; the ears plain black.
- Plume: black, a clean white streak down its top (the lying planes' middle, the core's top, the standing planes' upper edge), the
  outermost row of hair frosted grey with a few whiter tips, a frosted tip. Ragged edges are now one texel short in runs of two or
  three columns (were 0-2 texels at random per column: the spikes), and the end is rounded.
- stylecheck: `loc` now in vanilla's band (striped-adult1 250, adult2 235, kit 277; was 323-352); `flat` 0.48-0.50 (band to 0.48).
  stepcheck: only the cross-pairings of the two kits' skins. Sheet: f3-offline/striped-f3-2.png.

Self-grade (offline), striped skunk and kit: silhouette 4.4 / 4.2, palette 4.5, value 4.5 / 4.4, pixel style 4.4, identity 4.5 / 4.3,
craft 4.3, animation 4.1 (filmstrips only). The side view at eye level shows little of the bands (they sit on the back's top edge as
in the photos); the rig's raised camera sees them.

Run 2 queued: `20261221-143713-7955-fauna3-skunks`. Scenario `make_skunkopossum_f3scenario.py striped` (raccoon side; striped male side, 3/4, front; female 3/4, which may draw the
broad-coat alternate; kit 3/4 and front), output reference/photos/graphics/skunkopossum/f3-2.

## Run 2 graded, and round 3

Coordinator: striped male 4.35, female 4.35, kit 4.3. It now reads as a striped skunk. Largest fault: the plume's white streak reads as
a ladder (white tiles, black grout at every joint) from behind, 3/4 and front. Fix only that.

- Shape (striped adult and kit only; spotted untouched): each plume core but the last runs 0.4 units past the next joint
  (`plume(..., overlap=0.4)`), so a bend opens no wedge between segments.
- The cores' end faces (east/west) are painted in the streak's white above their lowest fifth. Where a thicker segment follows a
  thinner one, its end face shows; it was black and made the crossbars.
- The standing fur plane is white from the core's top up, not only its top 14%. Its black band above the core top showed as a dark
  line down the middle of the streak from above.
- Fringe: the core top's outer texel column, the cores' side faces' top row and the end faces' outer columns are a soft grey-white
  (`ramp(WHITE, 0.08..0.20)`), so the streak's edge into the black is frosted, not cut.
- Side view: the shape is the same, but the plume's upper edge now shows a grey-white band along its whole arc. Before, it was black
  with a partial frosted rim. This is the standing plane's upper part, which is also what the camera sees from above. To keep the old
  side read, the streak would have to come from the top again. Flagged for the grade.
- stylecheck: `loc` adult1 292, adult2 278, kit 302 (band to 288; f3-2 had 250/235/277); `flat` 0.47-0.49. The new white-and-black
  edges at the joints are the cost. stepcheck: only the kit cross-pairings. Sheet: f3-offline/striped-f3-3.png (side, 3/4, high front,
  high rear; narrow, broad, kit).

Run 3 queued: `20261221-150414-9906-fauna3-skunks`. Scenario `make_skunkopossum_f3scenario.py f3-3`, 11 min estimated:
- side: raccoon, striped, spotted, opossum
- 3/4 front: striped, striped kit, spotted, opossum
- 3/4 rear: striped (new pose, from behind)
- front: striped

Output reference/photos/graphics/skunkopossum/f3-3.

## Run 3 graded, and round 4

Coordinator grades: striped 4.4, striped kit 4.3, spotted 4.0, opossum 4.2. The ladder on the striped plume is fixed. The grey-white
upper edge in the side view and `loc` 292-302 are accepted.

Small fix: a stray dark texel on the broad coat's white saddle read as a second eye. The broad coat now has no black spine at all
(gw 0), and a spine width under 0.05 paints white.

The one fault for this round: the spotted coat read as a maze or a zebra print. It had short hard bars running every way and a ladder
of crossbars over the back. Texture only; codes, keys and shape are unchanged.

New layout (`spotcoat()` in make_skunkopossum_f3.py):
- Black coat. On each side, three long wavy white stripes, two texels wide, running front to back:
  - one along the back, 1.35 units from the spine;
  - one along the upper flank, at 3.0;
  - a short one low on the shoulder, at 4.6.
- Each stripe is broken into dashes (3.6-unit period, 80% on). On the hips the dashes shorten into spots. There is a spot each side of
  the tail root. The two sides' dashes are out of step, so the gaps never line up across the back.
- The stripes follow one back line, the highest top edge of the trunk boxes at each x, so they run on from box to box.
  - They are not painted on the boxes' end faces, which showed as bars.
  - They do run over the shoulder and thigh slabs, which stand proud of the flank and had hidden the side stripes.
- Gone: the hip bars turning down the flank, the bars on the fringe, and the bars on the back legs.
- Edges: about half the texels next to the white are frosted grey-white, as on the striped plume.
- Head: the forehead spot is smaller; the spot before each ear is unchanged. The tail keeps its white tip.
- Same pattern on the kit.

White fraction of the trunk faces (adult): about 50% on top, frost included, and 39% on the sides. Seen from above, the black spine and
flanks dominate. stylecheck `loc`: adult 308, kit 340 (was 375/378). The band ends at 288.
Sheet: f3-offline/spotted-f3-4.png.

Run 4 queued: `20261221-152741-12095-fauna3-skunks`. It uses scenario `make_skunkopossum_f3scenario.py f3-4`, estimated at 10 minutes:
- side: raccoon, striped, spotted, opossum
- 3/4 front: all six (striped, striped kit, spotted, spotted kit, opossum, joey)

Output: reference/photos/graphics/skunkopossum/f3-4.

## Run 4 graded, and round 5

Grades: spotted 4.15, spotted kit 4.05, striped 4.4, striped kit 4.3, opossum 4.2, joey 4.05. The spotted stripes now run lengthwise
with no crossbars.

Leftovers on the skunks:
- **Stray dark texel.** It was not the spine. It was on the chest box's top (`body up`), at the front edge of the nape cap: the stroke
  noise added to the band's edge (`gs = g + 0.12 * s`) left one black texel inside the white. The band edges now have no noise
  (`gs = g`). A scan of every trunk face of all three striped skins finds no texel whose four neighbours are all the other colour.
- **Spotted dash ends.** The end texel column of each dash is now the frosted grey-white, so the ends round off. The hip spots are
  left as they were.

The one fault, the opossum and joey:
- **Topline.** The chest's top is raised and only its top; its belly line and everything hung from it stay put. Lift is 0.65 units on
  the adult, 0.30 on the joey. The chest now sits a tenth of a unit under the abdomen's slope, so one topline runs from the shoulders
  up to the hips and drops at the rump. The chest is also 0.4 wider, toward the abdomen's width. Its front fringe and crest follow;
  the legs stay where they were. The tops measured where chest and abdomen meet:

  | | chest top (before) | abdomen top | gap now |
  |---|---|---|---|
  | adult | 5.33 | 6.05 | 0.08 |
  | joey | 4.77 | 5.14 | 0.07 |

  Element names, parents and animations are unchanged.
- **Legs.**
  - The shoulder and thigh slabs are the flank's grizzled grey down to their last texel above the elbow or knee. That texel row is
    dark grey, the soft edge.
  - Shins are black.
  - The feet are pale pink with paler toes, and the leg's black runs onto the foot's top edge.
  - The noisy edge (`y + 0.8 * s`), which made the blotches up the haunch, is gone.
- **Coat.** The lower flanks darken less: -0.12 instead of -0.22, with less noise. The fringe is a darker grey, never near black. The
  grizzle is otherwise the same.

Checks:
- stylecheck `loc`:
  - opossum 297, joey 295;
  - spotted 295, spotted kit 321;
  - striped 289, 269 and 301.
- stepcheck finds only heuristic eye findings: the kit cross-pairings, and the joey's painted eye at 3 px in a 2x3 box. That eye
  paint is unchanged.
- Sheets: f3-offline/opossum-f3-5.png and f3-offline/spotted-f3-5.png.

Run 5 queued: `20261221-155533-14168-fauna3-skunks`. It uses scenario `make_skunkopossum_f3scenario.py f3-5`, estimated at 9 minutes:
- side: raccoon, striped, spotted, opossum
- 3/4 front: spotted, spotted kit, opossum, joey

Output: reference/photos/graphics/skunkopossum/f3-5.

## Run 5 graded, and round 6

Grades:

| | Grade |
|---|---|
| Striped | 4.35 |
| Spotted | 4.2 |
| Spotted kit | 4.1 |
| Opossum | 4.3 |
| Joey | 4.15 |

The striped kit was not shot in run 5; its shot was left out of the f3-5 scenario. It is back in for run 6.

**Bug: the dark texel on the striped back block.** It was not paint. It was the `crest` plane, a single north face standing on the
abdomen at z 8. Its ragged top left one lone texel above the back, and the game shades that texel dark from the side the plane faces
away from. A render with every part in its own colour found it. The broad coat (striped-adult2) now hides the crest (alpha 0). The
narrow coat and the kit keep it black, over their black spine. The nape fix from round 5 was real but was not this texel.

**The one fault: the spotted pattern read as maze glyphs.** It had right-angle L-shapes and T-joins. The causes:
- marks bending over the boxes' top edges;
- the wave and the noise stepping inside a dash;
- the low shoulder stripe running askew over the rotated leg slab;
- the frosted ring merging bars into blocks.

The marks are now redrawn (`spotcoat(x, d, z, top)`):
- Each mark is a straight bar two texels high running lengthwise. A stripe is a row of such dashes, each nudged up or down by up to
  half a texel from the last, so the stripe is broken and slightly wavy with no corner inside a dash.
- On top, one stripe each side of the black spine, 0.35-1.35 units from it. On the side, one stripe 0.5-1.5 units below the back
  line. Both measure from one back line, so they run on from box to box, and they stay a texel or more from the box edges, so
  nothing wraps a corner. That makes four stripes in all.
- Toward the rump the dashes shorten into spots. The two sides are out of step.
- The dash ends keep the frosted end column. The frosted ring, the low shoulder stripe and the marks on the leg slabs are gone.
- The head has the forehead spot and a white patch below each ear, raised clear of the cheek plane (which cut it into a glyph on
  the kit).
- The kit uses the same layout with dashes 0.85 as long.

stylecheck `loc` for the spotted skins is now inside the band: adult 229, kit 206 (was 295 and 321). Sheet:
f3-offline/spotted-f3-6.png.

Run 6 queued: `20261221-163155-16521-fauna3-skunks`. It uses scenario `make_skunkopossum_f3scenario.py f3-6`, estimated at 8 minutes:
- side: raccoon, striped, spotted
- 3/4 front: striped kit, spotted, spotted kit

Output: reference/photos/graphics/skunkopossum/f3-6.

## Run 6 graded, and round 7

Grades: striped 4.35, striped kit 4.3, spotted 4.25, spotted kit 4.2. The opossum and joey were not in the run, so they keep their
f3-5 grades of 4.3 and 4.15. The crest texel is gone.

**The one fault:** the spotted bars were all the same height, similar lengths, square-cornered and evenly spaced. The stripes ran
side by side in step, so from above, above all on the kit, they read as a ladder of white bricks.

**Changes (`dashes()` and `spotcoat()`, texture only):**
- Every stripe, and each side, draws its dashes from a generator of its own, so neighbouring stripes and the two sides never line up.
- Dash lengths vary from one to four texels; the gaps vary too.
  - On the flank, dashes are 1-2.5 texels with 1.5-3.5-texel gaps, so they are shorter and more broken than on top.
  - Toward the rump they halve into spots.
- Each dash is nudged up or down by half a texel at most, at random.
- Heights:
  - Two texels only on the adult's two top stripes, and there only on dashes three or more texels long.
  - One texel everywhere else: the adult's short top dashes, the flank and all of the kit.
- On the adult the top stripes sit 0.95 from the spine, leaving a black spine two texels wide, so the two sides' dashes never meet in
  a rung.
- Dashes three or more texels long have a frosted end column at each end, so they taper.

**Checks:**
- White on the top faces is 27% on the adult and 17% on the kit. On the side faces it is 5%.
- stylecheck `loc`: adult 209, kit 171, inside the band. `flat` is 0.49 / 0.52, just over 0.48.
- Sheet: f3-offline/spotted-f3-7.png.

**Run 7** (queued: `20261221-165918-18026-fauna3-skunks`) uses scenario `make_skunkopossum_f3scenario.py f3-7`, estimated at 9 minutes:
- side: raccoon, spotted, opossum
- 3/4 front: spotted, spotted kit, opossum, joey

Output: reference/photos/graphics/skunkopossum/f3-7.

## Run 7 graded, and round 8

Grades: spotted 4.3, spotted kit 4.25, opossum 4.3, joey 4.15, striped 4.35, striped kit 4.3. The spotted marks now read as broken
lengthwise stripes. The darker look is right for the western spotted skunk, so no white is to be added.

**The one fault:** the joey was the adult scaled down: the same long box trunk, a small head and the same harsh grizzle of white
dashes on dark grey. It read as a small adult, not a young one.

**Changes (joey only, `opossum_parts` and `opossum_painter` under `kit`):**
- Proportions:
  - The trunk is about 25% shorter: rump 9.4 → 8.6, belly 3.8 → 2.9 long, rump 2.2 → 1.8. It is a little lower, and the legs
    are shorter: the shoulder joint is 2.35 → 2.2 high and set back from 4.1 to 4.9, the hip 3.0 → 2.85 high.
  - The head is about 15% larger: 2.8×2.8×3.5 → 2.9×3.2×4.0. The neck is shorter and set further back.
  - The muzzle is a little shorter: 1.3 → 1.1, and the snout 0.9 → 0.75.
  - The tail is shorter and thinner to match.
- Rounding: the body and belly boxes are half a unit lower, with a rolled cap on each (`body roll`, `abdomen roll`). The caps are
  half a unit high and inset half a unit at each side, the badger family's chamfer.
- Coat:
  - It is now a fine grey speckle at half the adult's contrast.
  - There are no white hair dashes.
  - The fur planes' white tips are softer: 0.68 instead of the adult's white.
  - The dark ears, the pink nose, feet and tail are kept.

**Kept:**
- The joint names, animation codes and keyframe element names are unchanged. The only new elements are the two caps.
- Nesting depth is 6.

**Checks:**
- stylecheck `loc` 225, in the band.
- assetcheck: 0 orphans.
- stepcheck:
  - The two caps warn as one-texel lids, at the limit.
  - The muzzle plug is 0.70 narrower than the head a side, against a limit of 0.50. The bigger head widened that step. I left
    it, because the coordinator asked for a larger head and a shorter muzzle.
- Animation probe:
  - The walk's lowest point is 0.0.
  - Paw misses are 0.41 on the walk, 1.08 on the run, 0.3 on gather and 0.66 on the attack.
- Filmstrip `f3-offline/anim-joey.png`: on the walk, run, idle, eat and playdead strips the feet stay on the ground.

**Run 8** (queued: `20261221-171947-19953-fauna3-skunks`) uses scenario `make_skunkopossum_f3scenario.py f3-8`, estimated at 8 minutes:
- side: raccoon, opossum, joey
- 3/4 front: opossum, joey

Output: reference/photos/graphics/skunkopossum/f3-8.

## Run 8 graded, and round 9

Grades: joey 4.3 (was 4.15). It now reads as a young one and is not flat grey in game. Opossum 4.3, striped 4.35, striped kit 4.3,
spotted 4.3, spotted kit 4.25.

**The one fault:** the striped skunk's white back was a flat, untextured white block. It had hard straight edges and lit square
corners, so it read as a white brick on a black body.

**Changes (striped adult and kit only; the spotted skunk's boxes and paint are untouched):**
- Shape: the back is rolled.
  - The chest, abdomen and rump boxes are each half a unit (one texel) lower.
  - Each has a cap on top: `body roll`, `abdomen roll` and `rump roll`, inset half a unit at each side. This is the badger
    family's chamfer, as on the joey.
- Layout: one white cap on the nape splits into two stripes, with a black centre line between them that widens toward the rump.
  - The narrow coat keeps its split from behind the shoulders. Its line is 0.6 a side at the shoulders and about 1.2 at the
    rump.
  - The broad coat stays one saddle to mid-back, then splits. Its line is about 1.2 a side at the tail root.
  - The kit follows the narrow layout, at 0.45 → 1.0.
  - The stripes taper toward the tail: their outer edge comes 0.8 in, against 0.5 before. They also fade there.
- Edge:
  - Both edges of each stripe are ragged by one texel. The edge is a random walk along the body, with each side and each edge
    drawn on its own.
  - About half of the white's edge texels are frosted grey-white.
  - About a third of the black texels next to the edge are grizzled grey.
- Grain:
  - The white carries the same fur strokes as the black.
  - Its value falls from the spine to the edge (about two steps) and toward the tail.
  - The darkest strokes of the grain are soft cool-grey ticks, from the new `COOL` ramp. This is a palette ramp in the painter,
    not a colour map.
- The crest fix is kept: the crest is hidden on the broad coat and black on the narrow coat and the kit.

**Kept:**
- All old element names are present. The only new elements are the three caps.
- Animation codes are unchanged.
- Nesting depth is 9 on the adult and 8 on the kit, under the cap of 28.
- The walk's lowest point is 0.0.

**Checks:**
- assetcheck: 0 orphans.
- stepcheck: `abdomen roll` warns as a one-texel lid, at the limit, as the joey's caps did.
- stylecheck `loc` is 315 / 312 / 315 (adult1, adult2, kit), above the band's 288. Before this round it was about 290 / 270 / 300.
  That figure is estimated from the raw `loc` ratio, not measured. The rise comes from the ragged, frosted edges and the grain this
  round asked for. Halving the white's own grain barely moved it.
- Sheet: f3-offline/striped-f3-9.png.

**Run 9** (queued: `20261221-174341-21813-fauna3-skunks`) uses scenario `make_skunkopossum_f3scenario.py f3-9`, estimated at 9 minutes:
- side: raccoon, striped
- 3/4 front: striped, striped female, striped kit
- 3/4 rear: striped

Which coat each adult spawns with is the game's pick.

Output: reference/photos/graphics/skunkopossum/f3-9.

## Run 9 graded, and round 10

Grades: striped 4.35, striped kit 4.3, both held. The rolled back and the split stripes read cleanly along the shoulders, and the tail
is good.

**Gate:** stylecheck had loc at 315 / 312 / 315, above the band's top of 288.

**The one fault:** the rump read as a separate raised box. It had a flat white top and a vertical front face where the back stepped
up into it. A black square was set into its top and read as a hole, not as the stripes parting.

**Shape (striped only; the spotted skunk is untouched):**
- The chest is taller at the top by 0.8 (kit 0.45) and tilted 7° further (kit 5°). Its belly line is kept, and it is 0.5 wider
  (kit 0.4), with the legs kept where they were.
  - Its rear top now meets the abdomen's front top within 0.2 (kit 0.1), so the back rises in one arch with no vertical step.
- The rump reaches 0.5 further forward (kit 0.25), so its top meets the abdomen's top-rear edge. Its front face no longer shows
  in a notch behind the hip.
- The rump's cap stops half a unit short of the tail end, so the rump's top-rear edge is rolled. The cap now has a front face; it
  had none, and its front end lies open now that it meets the hip.

**Paint:**
- The black between the stripes opens from mid-back to the hips, then closes to a point at the tail root.
- The two stripes converge over the rump toward the tail base. Their outer edge comes in 55% (kit 50%) by the tail root, and they
  fade there.
- The inner edge is frosted and grizzled like the outer one, so the black is blended over a texel or two, not a square.

**The loc gate:**
- Measured against the f3-8 skins, most of the rise came from the atlas seams. These are the borders between faces packed side by
  side in the skin, never seen in game. Their share went from 4.9 to 6.7, because of the caps' many small faces.
- The paint's own knobs (grain, frost, ticks, ragged edges) each moved loc by under 1%.
- What brought it back into band:
  - Buried faces are not drawn: the chest's rear end (inside the abdomen), the abdomen's front end and the rump's front end
    (inside the box before), and on the adult the neck's rear end (inside the chest).
  - Texels no one sees are painted plainly: the middle of each box top under its cap, the abdomen's rear end below its top row
    (inside the rump), and the chest's front behind the neck.
  - The striped skunk's white stops two steps short of the ramp's brightest. Its top is now (222, 218, 207), against
    (245, 243, 236) before. The white against the black is most of what loc measures.
  - The black is lifted one step and given a little more grain, for stylecheck's `flat`, which these changes had pushed to 0.49.
- Result: loc 285 / 277 / 278 (adult1, adult2, kit), flat 0.48 / 0.46 / 0.47, all three `ok`.

**Kept:**
- All element names; no new elements.
- Animation codes.
- Nesting depth 9 / 8.
- The animation ground probe is identical to run 9's build.
- The crest fix.

**Checks:**
- assetcheck: 0 orphans.
- stepcheck:
  - `abdomen roll` is a one-texel lid, at the limit, as before.
  - A new eye-size warning names skunk/baby with texture spotted-baby. That pairing of the spotted kit's skin with the striped
    kit's shape is stepcheck's own, and the striped kit's skin raises nothing.
- Sheet: f3-offline/striped-f3-10.png.

**Run 10** (queued: `20261221-183011-26129-fauna3-skunks`) uses scenario `make_skunkopossum_f3scenario.py f3-10`, estimated at 9 minutes:
- side: raccoon, striped
- 3/4 front: striped, striped female, striped kit
- 3/4 rear: striped, striped kit

Output: reference/photos/graphics/skunkopossum/f3-10.

**Paused after run 10** (striped 4.4, striped female 4.4, striped kit 4.35), when the rework was wound down. The open fault, not started in the committed files: the striped tail reads as a segmented hose (a thin base, kinks at the joints, dark inner faces into the plume, a row of separate spikes). After that, the spotted skins' stylecheck `flat` of 0.49 / 0.52 is the next gate.
