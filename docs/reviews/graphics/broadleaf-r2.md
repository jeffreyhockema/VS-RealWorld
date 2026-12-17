# Graphics push r2: broadleaf family

Round 1 (sheets, numbers, batch 1): docs/reviews/graphics/broadleaf-r1.md. This round works the coordinator's r1 verdict
(valley oak old, cottonwood, madrone) plus the rest of batch 2, then one in-game run.

## Sheets (untracked, reference/photos/graphics/broadleaf/)

- After batch 2: `r2/<id>.png` for the 13 changed species and `r2/_contact.png`, same layout as r1. Whole-tree photos now
  `valleyoak/valleyoak-mature-01.jpg` (Mariposa), `cottonwood/cottonwood-whole-01.jpg`, `madrone/madrone-whole-01.jpg`.
- In game: `r2-game/` (scenario `tools/clientrig/scenarios/graphics-broadleaf.yaml`: each species' size classes beside its
  nearest vanilla tree on the Alsea field, ground and 30 m views, blocks close up, deciduous ones again in October).

## What changed (batch 2, commit 9715ddd)

Crowns (`_form_table.py`, no new treegen options):
- Valley oak old: limb drag 0.12 > 0.03, angle 1.4, crown from 0.32, quadtop: a broad dome 36 wide by 27 tall with only
  short droop at the rim. The weeping curtains are gone.
- Cottonwood: the crown is in the upper 60-70% on a straight bole (quadtop on the old 2 x 2 bole, so no leaf sleeve). Two
  limbs per tier, widely varied in angle (angv 0.5) and spacing (sp 0.12 +- 0.1), so the crown is ragged and open with gaps
  and side tufts. It is not a solid column or a lollipop. Narrower: 10 / 16 / 20 wide.
- Madrone: forks low into two or three leaning red stems. The crown starts at half height with few, widely spaced limbs, so
  the red limbs show under and through it.
- Myrtle: low and wide (20 x 26 old). Chinquapin: a narrow oval (13 wide old). Willow: stems lean apart into an open vase,
  each with a rounded top.
- quadtop on old blackoak, chinquapin, oregonash, sycamore, valleyoak and cottonwood: no leaf sleeve on the bare 2 x 2 bole.

Bark (`_woodstyle.py`):
- Madrone: a smooth cinnamon to orange-red base with thin dark curls scattered irregularly (lenticel strokes) and a few
  soft olive fresh patches. No repeated motif per tile.
- Cottonwood: deep grey-brown furrows with flat ridges, cooler and greyer, contrast at vanilla oak's level.
- Black oak: cool grey plates.
- Aspen: greyer, with lenticels. Vine maple: grey-green. Sycamore: crisper patches.

Leaves (`_leafstyle.py`; colour in the textures, no new colour maps):
- Madrone: darker and glossier, less grey-olive.
- Black oak: mid green. Sycamore: green, no longer acid. Blue oak: blue-grey.
- Valley oak and willow: retoned.
- Joshua rosettes: off the yellow-green.

## Numbers

- stylecheck: leaves, bark and treetrunk of every changed species inside vanilla's bands (0 numbers outside).
- validate.py: OK.
- Build: clean.

## In game (run 20261213-010721-32508, `reference/photos/graphics/broadleaf/r2-game/bot/`)

The run took 18 minutes. 461 of 462 steps passed. The one failure was step 8, the vanilla "RebuildLandClaimPartitions"
startup line; it is now marked `known` in the scenario. The run made 76 shots per species:
- `<id>-01-lineup-jul`: the lineup from the ground.
- `<id>-02-crowns-jul`: the same from 30 m up.
- `<id>-03-blocks`: the blocks close up.
- `<id>-04-lineup-oct`: the 13 deciduous species again in October.

The contact sheet is `r2-game/20261213-010721-32508-graphics-broadleaf/sheet.jpg`.

Limits of this run:
- The rig default world puts ruins and a road on the Alsea field.
- Lineups at other headings stay standing behind the current one, so every shot also shows neighbour species.
- The 30 m shots looked at the horizon rather than down at the lineup.
- Every species is in the Oregon climate, so the desert and California tints are not their home ones.

The scenario now looks down from 30 m (pitch -10) and names the world settings for a clean field (ruins and roads off).

Grades from the shots (1-5; Sil Pal Val Pix Det Craft Ctx):

| species | Sil | Pal | Val | Pix | Det | Craft | Ctx | in game |
|---|---|---|---|---|---|---|---|---|
| valleyoak | 4.5 | 4 | 4 | 4.5 | 4.5 | 4.5 | 4 | The old tree is a broad dome, wider than tall, with a short droop at the rim. No curtains. |
| cottonwood | 4.5 | 4 | 4 | 4.5 | 4 | 4.5 | 4 | Tall straight trunks under ragged crowns in the upper part: no lollipop, no sleeve. October yellow is a little dull. |
| madrone | 4.5 | 4.5 | 4 | 4.5 | 4.5 | 4.5 | 4.5 | Forked leaning red stems show under a dark glossy crown. The bark reads cinnamon close up. |
| blackoak | 4.5 | 4.5 | 4 | 4.5 | 4 | 4.5 | 4.5 | Mid-green dome. October is a strong russet-orange. |
| blueoak | 4 | 4 | 4 | 4.5 | 4 | 4.5 | 3.5 | Blue-grey and round in July. In October at the Oregon climate it goes nearly black-green. |
| whiteoak, liveoak, tanoak, myrtle, chinquapin | 4.5 | 4 | 4 | 4.5 | 4 | 4.5 | 4 | Each reads apart by form (broad, dark, tall dome, low wide, narrow). |
| aspen, redalder, eucalyptus, fanpalm, joshuatree | 4.5 | 4.5 | 4 | 4.5 | 4.5 | 4.5 | 4 | White and grey boles, palm and rosette silhouettes read at range. |
| bigleafmaple, vinemaple, pacificdogwood, oregonash, sycamore, willow | 4 | 4.5 | 4 | 4.5 | 4 | 4.5 | 4 | October colour is strong (vine maple and dogwood red, ash yellow). Sycamore and willow crowns are a little generic. |

Not yet 4.5 on every line in game:
- Value/contrast is held to about 4 by fog and haze at the 45-70 block distances.
- Ctx is held back by the cluttered field.
- Blue oak's October colour needs a check at its home climate before changing anything.

## Next

1. Re-shoot on a clean field: ruins and roads off, one heading, and a wider gap between lineups.
2. Look at blue oak in October at 16 C / rain 0.4, using the existing realworldSeasonal* map or the texture greys; no new
   colormap.
3. Brighten cottonwood's October texture greys.
4. Give sycamore its pale mottled limbs, and give the willow crown more strand texture.

## r3: clean field, two runs and a confirming run

Scenario `tools/clientrig/scenarios/graphics-broadleaf-a.yaml` and `-b.yaml` (each under 15 minutes). Each species is shot on
the same flat spot of the Alsea field, and the previous species is cleared first. Ruins and roads are off. The shots:
- the mature tree framed whole from the south, in July, plus October for deciduous species;
- a 3/4 view;
- the lineup beside vanilla;
- a block wall of vanilla oak, our log, debarked log, planks, leaves and birch.

Runs 20261213-042155-2445 (part a, 11 species) and 20261213-061119-16083 (part b, 10 species) both exited 0. The shots are
in `reference/photos/graphics/broadleaf/r3-game-a` and `r3-game-b` (untracked).

Changes before these runs: sycamore pale mottled bark and an open crown, cottonwood brighter October, willow rebuilt with
leaning stems from a low fork (the `ah0` option, so no stems cross into a ring), Joshua tree heads (an upward fan of daggers
with dead leaves below, darker and bluer), black oak bark lifted from near-black (1673f79), then taller plates (8c9d9d3).

Grades from the shots (1-5; Sil Pal Val Pix Det Craft Ctx):

| species | Sil | Pal | Val | Pix | Det | Craft | Ctx | in game |
|---|---|---|---|---|---|---|---|---|
| aspen, bigleafmaple, vinemaple, valleyoak, whiteoak, liveoak, chinquapin | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | Clean field and framing. Each reads by its form. |
| cottonwood | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | Tall straight trunks under ragged crowns. October is clear yellow. |
| redalder, oregonash, myrtle, pacificdogwood | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | Grey alder boles, ash yellow and dogwood red in October. |
| sycamore | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | Pale mottled trunk and limbs, an open crown, no leaf sleeve. |
| madrone | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | Forked red stems under a dark glossy dome. |
| eucalyptus, fanpalm | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | Blue crowns on tall pale trunks; the palm skirt and fronds. |
| blackoak | 4.5 | 4.5 | 4.5 | 4.5 | 4 | 4.5 | 4.5 | Good crown and russet October. The bark read like granite, which led to 8c9d9d3 (not in these runs). |
| blueoak | 4 | 4 | 4 | 4.5 | 4 | 4.5 | 4 | The crown reached the ground and hid the bole: a dense teal column. |
| tanoak | 4 | 4 | 4 | 4.5 | 4 | 4.5 | 4 | One solid yellow-olive box. |
| willow | 3.5 | 4.5 | 4 | 4.5 | 4 | 4 | 4 | Streaks and a rounded crown, but a low blob that hid the stems, with block ledges. |
| joshuatree | 4 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | 4.5 | The heads are now dark blue-green spiky fans, not lime pom-poms. The arms made a flat T of heads on the trunk top. |

Fixes after these runs (8290c23, 748bde1):
- **Willow:** taller (8/12/16 m). The crown starts at half height, on wider-spaced and more varied limbs that droop a little, so the leaning stems show under one merged, uneven dome.
- **Tanoak:** three limbs a tier, spaced and varied, give the crown an uneven edge. The leaves are darker and cooler: tone 112, cast (1.0, 1.04, 1.05).
- **Blue oak:** the crown starts at a third of the height, on three spaced, varied limbs a tier, with a slight bole lean. Old trees use quadtop 0.5, so the 2x2 bole has no leaf sleeve.
- **Joshua tree** (mature and old): the first arm level is steeper (0.5) and the arms run longer, so they step up diagonally before forking. The old tree is 12 m by 14 m.

Confirming run: `graphics-broadleaf-c.yaml` (black oak bark, blue oak, tanoak, willow, Joshua tree), out
`reference/photos/graphics/broadleaf/r3-game-c`.

### Run c (20261213-075200-28395, 14 min), graded at full resolution

Between the r3 runs and run c: eucalyptus, madrone, aspen and fanpalm reworked, the `twin` option added to
`_form_treegen.py` (8486635), and broadleaf snags got 2-3 spaced stubs and a top that splinters by wood (8c24b89).

| Species | Score | Notes |
|---|---|---|
| eucalyptus | 4.5 | Accepted by the coordinator. |
| madrone | 3.5 | The leaning stems rose from the ground as a cluster of 1x1 red pillars that ended at staggered heights. |
| aspen snag | 3.5 | White bark alternated with weathered blocks, so it read as a barber pole. |
| willow | 4.5 crown | A big leaning stem stepped sideways in blocks that touched only at the corners. |
| joshuatree | 3.5 | Chains of 6-9 rosettes trailed past the arm ends (the lower arm widthLoss from r3). |
| tanoak, blackoak, aspen, fanpalm | 4.5 | The tanoak crown edge is uneven now. The black oak plates read in 06. Aspen turns gold in October. The palm has a full crown and skirt. |
| blueoak | 4.25 | Good palette and bark, but the crown is a little boxy. |

The Y- and T-shaped trees behind the aspen snag have live crowns, so they are not snags. One is a conifer (another family's); the other shows a broadleaf's limbs under its crown.

Fixes (6bfdcae):
- **Madrone:** two or three leaders from one short bole. The trunk and stems start near-upright (0.15) and bend out as they rise (nod 1.1), each with its twin, and their log ends sit inside the crown. Young trees have one stem. A 2x2 fill column was tried and dropped: it hid the leaders.
- **Willow:** every stem gets its twin.
- **Snags:** `make_snags.py` has a per-species `BARK_LOSS`, set to 0 for the broadleaf species, so their snags keep one bark type. Use `--only` to regenerate a few species.
- **Joshua tree:** trunk dieAt is 0.22 (the game hands it to the arms), so each arm's tail ends two rosettes past its last log. Its arms still climb in diagonal steps.

Confirming run d: `graphics-broadleaf-d.yaml` (vinemaple, whiteoak, liveoak, oregonash, myrtle, pacificdogwood, madrone,
willow, joshuatree, plus aspen and redalder snags), out `reference/photos/graphics/broadleaf/r3-game-d`.

### Run d (20261213-095609-40014, 15 min), graded at full resolution

| Species | Score | Notes |
|---|---|---|
| joshuatree | 3 | Coordinator: FaceJoin made the arms a flat platform of logs with the rosettes floating a block above it. |
| madrone | 3.5 | Coordinator: the bent leaders still stepped sideways every block, and with their twins they read as stacked posts. |
| willow | 4 | Good crown, but the stems leaning half a radian still stacked in offset blocks. |
| liveoak | 4.25 | The stems and their twins ran on as leaf blocks round the foot of the trunk. |
| blueoak | 4.5 | Lumpy, flattened dome wider than tall, with gaps; the bole shows. |
| vinemaple, whiteoak, oregonash, myrtle, pacificdogwood | 4.5 | The vine maple turns scarlet and orange in October. |
| aspen and redalder snags | 4.5 | One bark type, a side stub, a bare or splintered top. |

Fixes:
- **Joshua tree:** built block by block. `DeadWood.BuildJoshuaTree` runs through AfterGrowth (worldgen and /rwtree), seeded by position. The generators grow only a log column, and its height is the height budget: young 2-4 (with a rosette on top), mature 5-8, old 9-11.
  - Young: one stem with a rosette.
  - Mature: a trunk of 2-3, then 2-3 arms. Each goes 1 up (the shared fork), 1 out and 1-3 up. A third of the longer arms kink out once more, and a quarter fork again.
  - Old: a trunk of 4-5, then 3-4 arms at two levels. Each has a second out-and-up kink, and half fork again.
  - Every log meets the next face to face, and a rosette sits directly on each tip.
  - The sapling block now grows the young generator directly; the shrunk sapling generator lost its rosette at some sizes.
- **Madrone, live oak:** one straight bole up to the crown base, as vanilla oak does it (1x1 young, 2x2 with quadtop after). The limbs stay inside the broad dome.
- **Willow:** stem leans of 0.2-0.25 (twin-joined), a short stocky multi-stem base under the one rounded dome.

Run e: `graphics-broadleaf-e.yaml` (joshuatree, madrone, willow, liveoak), out `reference/photos/graphics/broadleaf/r3-game-e`.
White oak and myrtle joined run e after the coordinator held white oak at 4. White oak now has four limbs a tier, held flatter with a slight droop, a lower leader dieAt and a quadratic limb share, so it reads as a rounded dome, not tiers with fingers. Myrtle's leader ends lower.

### Run e (20261213-115102-55568, 9 min), graded at full resolution

| Species | Score | Notes |
|---|---|---|
| joshuatree | 4.25 | Built trees work. Mature trees are a Y: a trunk of 3, arms 1 out and 1 up. Old trees are a 3-4 arm candelabra. Young trees are a stem and a rosette. Every log is face-joined and the rosettes sit on the tips. Mature trees are a little stiff and simple. |
| madrone | 4.25 | A straight orange 2x2 bole under a broad dome; the lineup reads as madrone. The 1x1 leader showed as a one-block stub above the 2x2 at the crown base. |
| willow | 4.5 | A weeping blue-green dome on a stocky 2x2 base; the stems no longer stack. |
| liveoak | 4.5 | A dense, dark, broad crown on a 2x2 bole. |
| whiteoak | 4.5 | Rounded lobed dome, no fingers or tiers (01, 03); October is mixed tan and yellow-green. |
| myrtle | 4.5 | A dense rounded crown on a short bole; no tips stand on top. |

The coordinator accepted willow, live oak, white oak and myrtle at 4.5. It held the Joshua tree at 3.5, because in joshuatree-03 the trees read as stacked lumber:
- the arm logs lay on their sides, so their cut rings faced the camera;
- the old crown was a boxy clump of arms touching each other;
- there was no dead-leaf skirt;
- the trunk was pale and clean;
- the rosettes were smaller than the arm block.

Fixes:
- **Madrone:** the 2x2 bole runs one block higher (quadtop 0.44 mature, 0.41 old), so the leader's stub sits inside the crown.
- **Joshua tree:**
  - **Logs:** every log is placed upright (-ud), even on the out steps, so only bark shows from the side.
  - **Arm spacing:** no arm log face-touches another arm's except at a fork (`Clear`).
    - Old arms go 2 out and rise 2-3 before the second kink, so there is sky between them.
    - With three arms on a mature tree, the middle one goes 2 out.
    - Second forks go 2 out to the side, so they never climb face to face beside their arm.
    - Mature arms rise 2-3 more often (room budget one higher) and kink out half the time.
  - **Skirt:** a new block, `realworldassets:joshuaskirt` (blocktypes/tree/joshuatree/skirt.json, shape block/tree/yucca/skirt). It replaces the log under each rosette.
    - It is a straw-brown sleeve of dead leaves hanging tip down, plus four ragged fringes 1.5/16 outside the sleeve that hang 6/16 over the log below.
    - It is untinted. Its textures come from species/joshuatree.py.
    - It is felled with the leaves and drops dry grass.
  - **Bark:** dark grey-brown, corky, in small checkered plates (_woodstyle plates). Mean is #5e5346 (was #7e6c54); stylecheck is in band.
  - **Rosettes:** the planes are 36/16 (were 28/16), about 1.5 trunks wide. The daggers are spikier: 23 of them, narrower and longer. stylecheck is in band.

Run f: `graphics-broadleaf-f.yaml` (joshuatree, madrone), out `reference/photos/graphics/broadleaf/r3-game-f`.

### Run f (20261213-133647-63422, 5 min), graded at full resolution

| Species | Score | Notes |
|---|---|---|
| joshuatree | 4.25 | Reads as a Joshua tree now. No cut rings show from the side. Old trees are an open candelabra with sky between the arms. Every arm tip has a straw-brown shaggy skirt under a rosette about 1.5 trunks wide; the bark is darker grey-brown. Left: the ring face of a horizontal arm log shows from below; the skirt reads a little boxy close up; mature trees with a small budget have arms that only go 1 out under the skirt. |
| madrone | 4.25 | Unchanged read. The 1x1 leader still shows a block above the 2x2 under the crown base; quadtop 0.5 may be needed. |

The coordinator accepted madrone at 4.5 and held the Joshua tree at 4.25. On the mature Y, each arm went 1 out and rose face to face with the leader, so the crown read as a flat-topped block with two rosettes side by side.

Fix: every arm now goes 2 out before rising, leaving a 1-block gap between parallel columns (second forks already went 2 out). Neighbouring arms on a mature tree end 1 block apart in height, and a third of the longer arms kink. Run g: `graphics-broadleaf-g.yaml` (joshuatree), out `reference/photos/graphics/broadleaf/r3-game-g`.

### Floating-leaf sweep (offline, 24 grows per generator, every species and size; snags have no leaves)

I swept the family for floating leaves offline with two counts. One counts leaves with no 6-neighbour path through leaves to a log, as the conifer sweep did. The other is the 26-neighbour version: a leaf touching nothing, not even at a corner, which reads as floating in the air.

**Truly floating (26-neighbour) leaves were 0 everywhere except willow:** young 2, mature 1, old 14 over 24 grows. These were single leaves 2 blocks clear of a drooping limb, mostly low in the crown: twigs leaving at 0.5 rad off a limb that droops. Willow twigs now leave at 0.3 rad (`sang`, its own row), which gives 0 over 72 grows with the same dome. Willow is added to run g.

**The 6-neighbour count is high for every branched broadleaf crown** (fan palm and the Joshua builder are 0). Per grow:
- Our crowns: aspen mature about 6 of 91 blocks; valley oak mature about 450 of 830; bigleaf maple old about 400 of 1150.
- Vanilla's oaks under the same port: englishoak about 4 of 310; oldenglishoak about 17 of 262.

These leaves are not detached. Leaves-only limb and twig trails step diagonally, so their blocks meet at edges and corners. None stands clear of the crown (26-neighbour count 0), and the crowns were graded in game at 4.5. Closing them face to face would mean rebuilding every oak-style crown. I raised that with the coordinator rather than doing it unasked.

### Run g (20261213-153640-8374, 5 min), graded at full resolution

| Species | Score | Notes |
|---|---|---|
| joshuatree | 4.5 (own) | Mature trees are now a small candelabra: arms 2 out, rosettes staggered by height, a gap between parallel columns, often a central leader rosette (01). The old tree is open, with sky between its arms (03). Straw skirts and spiky blue-green rosettes on dark grey-brown bark. Nit: the underside of a horizontal (upright-placed) arm log shows its pale end face from below; from the angled 03 view, the old tree's arms overlap in perspective. |
| willow | 4.5 | Same weeping dome after the 0.3 rad twigs; no stray leaves. |

Coordinator verdict on run g: willow stays at 4.5. The Joshua tree stays at 4.25. The old tree reads well, but on the mature tree a straight horizontal bar carried three rosettes at one height, the middle one on the trunk's axis: a man-made trident. The lineup was shot from too far away. The coordinator also asked about light-green leaf clumps floating in other families' rig shots.

Fixes (r3g):
- **Joshua mature form** (`Mature()` in BuildJoshuaTree; old trees unchanged): there is no shared bar.
  - The 2-3 arms leave the leader one above another, each toward its own compass point a quarter turn apart.
  - Each arm goes 1 out, then up 1-3. Where the leader still stands beside that column, the arm steps diagonally up and out first, so no column climbs face to face with the leader.
  - Half the leaders run on with their own rosette; otherwise nothing stands on the trunk's axis.
  - Every tip ends at its own height. The skirt stays one block under each rosette.
- **Floating clumps:**
  - Neither worldgen nor the generators make them. Swept offline at each size class's minSize, 1.0 and maxSize (16 grows each, 26-neighbour rule), only three young generators float, and only at their smallest sizes. There the trunk is under 0.3 wide from the start, so the tree is leaves with no log:
    - vine maple below 0.86;
    - blue oak below 0.9;
    - Pacific dogwood below 1.0.
    Their roster young minSize is raised to those values, which gives 0 over the whole range.
  - The clumps in the shots come from the rig. `/rwtree` clears trees in a box (lineup) or square (grow, 13 m), and a tree whose trunk stood inside but whose crown reached past the walls was left with that crown hanging in the air, cut flat by the box.
  - `TreeRoster.PruneOrphanLeaves` now runs after every clear. In a 14-block ring round the box, it removes every clump of leaves that touches nothing else at a face, edge or corner.
- **Lineup:** a second lineup shot from 20 m (joshuatree-05), centred on the three sizes, so the old tree fills about half the frame height.

Run h: `graphics-broadleaf-h.yaml` (joshuatree, plus young vine maple, blue oak and dogwood at their new min and their max size), out `reference/photos/graphics/broadleaf/r3-game-h`.

Coordinator verdict on run h:
- Young vine maple, blue oak and dogwood are fine at their min and max size. The rig explanation for the floating clumps holds, and the prune step stays.
- The Joshua tree stays at 4.25:
  - pale ring bands crossed the mature trunk;
  - the mature form read as a leader with one stub.

Fixes (r3h):
- **Ring bands:** these were the cut-ring top and bottom faces of upright logs: the out step of an arm toward the camera, and the bare ends of arms and leader. A new block, `realworldassets:joshuabark` (blocktypes/tree/joshuatree/bark.json), has bark on every face; it is felled with the logs and drops a Joshua log. `BarkEnds()` puts it in place of every builder log whose top or bottom is open, in mature and old trees alike.
- **Mature form:** every arm takes a diagonal step up and out after its out step, so all 2-3 arms stand 2 out, clear of the leader and visible. Only a third of the leaders run on with a rosette.

Run i: `graphics-broadleaf-i.yaml` (joshuatree, with the close lineup), out `reference/photos/graphics/broadleaf/r3-game-i`.

### Run i (20261213-171846-17477, 4 min), graded at full resolution

| Species | Score | Notes |
|---|---|---|
| joshuatree | 4.5 (own) | The pale ring bands are gone. Where an arm's out step faces the camera, its underside is now a dark bark seam that reads as a branch collar. The mature tree has a leader and 2-3 arms that go out, step diagonally up and out, then rise to rosettes at their own heights (01); the 03 tree shows the arms standing apart from the leader. The old candelabra is unchanged. |

The coordinator held the Joshua tree at 4.25 after run i:
- dark joint bands crossed the mature trunk;
- the old tree read as a saguaro: 4-5 parallel prongs rising from one level.

Fixes (r3i):
- **Joint bands:** in a crop of 01 these were not texture seams; the trunk is one block, one orientation, one texture. Each band is the underside of an arm's out step or diagonal step reaching toward the camera, in front of the trunk. The game shades a down face to about half its value. The bark-all-round block now has its own down face, `bark-under.png`: the bark lifted by 1.5, written by species/joshuatree.py. That brings the underside back near the sides' value.
- **Old form** (rewritten in BuildJoshuaTree): crooked, repeated branching.
  - The 3-4 arms leave the leader one above another, so the forks are at 3-4 heights, a third of them a block further apart. Each arm goes toward its own compass point.
  - Each arm goes 1-2 out, steps diagonally up and out, and climbs 1-2. Three in four then kink again near the top: out once more, ahead or a quarter turn to one side, sometimes with another diagonal step, then up 1-2.
  - Every prong ends at its own height, half the longer ones fork again, and half the leaders run on.
  - No arm log touches another at a face.

Run j: `graphics-broadleaf-j.yaml` (joshuatree, same shots as run i), out `reference/photos/graphics/broadleaf/r3-game-j`.

### Run j (20261213-180847-21349, 4 min), graded at full resolution

| Species | Score | Notes |
|---|---|---|
| joshuatree | 4.5 | No dark joint bands: the mature trunk reads as one even bark column from foot to fork (01, 05), and the undersides of arms reaching toward the camera sit near the sides' value. The old tree (03) forks at several heights. Its arms step out before turning up, some kink outward again near the top, and the prongs end at their own heights, so it no longer reads as a saguaro. |

The coordinator accepted the Joshua tree at 4.5 on every line. This closes the family.

## Final roster (closed 2026-12-13)

Every species in the family is at 4.5 or above on every rubric line (Sil, Pal, Val, Pix, Det, Craft, Ctx), as accepted by the coordinator in game.

| Species | Final | Accepted at |
|---|---|---|
| aspen (with snag) | 4.5 | r3 runs a/b; snag in run d |
| bigleafmaple | 4.5 | r3 runs a/b |
| vinemaple | 4.5 | run d; young minSize 0.86 checked in run h |
| blackoak | 4.5 | run c (bark plates 8c9d9d3) |
| blueoak | 4.5 | run d; young minSize 0.9 checked in run h |
| valleyoak | 4.5 | r3 runs a/b |
| whiteoak | 4.5 | run e |
| liveoak | 4.5 | run e |
| tanoak | 4.5 | run c |
| chinquapin | 4.5 | r3 runs a/b |
| cottonwood | 4.5 | r3 runs a/b |
| redalder (snag) | 4.5 | r3 runs a/b; snag in run d |
| oregonash | 4.5 | run d |
| sycamore | 4.5 | r3 runs a/b |
| willow | 4.5 | run e; floater fix (sang 0.3) checked in run g |
| madrone | 4.5 | run f |
| myrtle | 4.5 | run e |
| pacificdogwood | 4.5 | run d; young minSize 1.0 checked in run h |
| eucalyptus | 4.5 | run c |
| fanpalm | 4.5 | run c |
| joshuatree | 4.5 | run j |

Lasting changes outside the species files:
- `DeadWood.BuildJoshuaTree`: the Joshua tree is built block by block on the treegen's log column.
- New blocks `realworldassets:joshuaskirt` and `realworldassets:joshuabark`.
- `TreeRoster.PruneOrphanLeaves`: after every `/rwtree` clear, leaf clumps cut off by the box are removed.
- Floating leaves: 0 over the whole size range of every species, counting edge and corner contact as connected.
