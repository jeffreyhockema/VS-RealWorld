# Graphics push r1: conifers-pine

Family: ponderosa, Jeffrey, lodgepole, shore, sugar, western white and gray pine, pinyon, western juniper, coast redwood, giant
sequoia, incense-cedar, Alaska yellow-cedar, Port Orford cedar, western redcedar, Pacific yew. Workflow and rubric:
[WORKFLOW.md](WORKFLOW.md).

## Sheets

Each row: our young / mature / old crowns beside vanilla's nearest tree (shaperender, July, west-side tint) | our bark 3x3 | vanilla
bark 3x3 | our leaf block from 4 angles | real tree photo | real bark photo (dark red = no photo on disk yet). In
reference/photos/graphics/conifers-pine/r1/ (untracked):

- before-pines.jpg, before-cedars.jpg: the baseline
- after-pines.jpg, after-cedars.jpg: after the first batch
- in game: graphics-conifers-pine.yaml (wood wall of the 16 species beside vanilla pine and baldcypress, at noon and at dusk;
  lineups of the changed crowns beside scotspine, redwoodpine and fir), output r1-game/ when the queued run is done.

No photos on disk yet for Jeffrey pine, gray pine, pinyon, giant sequoia and Alaska yellow-cedar.

## Changes (batch 1)

| Commit | What |
|---|---|
| 0ffb6ca | **Leaf sleeve round old pine boles.** The game gives every trunk the first trunk's dieAt (VSEssentials TreeGen.GrowTree, checked in the decompiled code), so the thin extra stems of a 2 x 2 bole ran on as branchy leaves for 0.3 / widthloss blocks after their logs ended: a dark sleeve of leaves 10 m long round the bare bole of old ponderosa, Jeffrey, sugar and western white pine, and a leaf tuft at the redwood's base. `_form_treegen.py` gets an opt-in `quadtop` (default off: no other species changes); the redwood's buttress stubs lean into the bole as the sequoia's do. **The other families' old trees with `quad` have the same sleeve** (Douglas-fir, firs, hemlocks, oaks, maples, cedars); hidden where the crown starts low, visible where it starts high. They can opt in with `quadtop` = crown base. |
| b275409 | **Barks**: narrower furrows, vanilla's stroke detail and highlight flecks, contrast like vanilla pine's; Jeffrey darker and redder than ponderosa; redwood, sequoia and incense-cedar (were one orange-red) now deep red-brown with grey weathering / bright soft cinnamon / orange-cinnamon in long furrows; lodgepole and shore pine muted grey-brown; gray and western white pine warm dark greys. **Log ends**: pinyon and western white pine amber, not cream; Alaska yellow-cedar straw, not canary (debarked too). Planks unchanged (b55be59's plank colours kept). **Leaves**: gray pine's comb (straight-down teeth on a level twig) becomes drooping raked sprays; giant sequoia's maze of forking cords becomes stubby scale sprigs; both plain grey (their blue is the needlesBlue map). |

| b723808 | **Log-end saturation** (coordinator, from the ground agent's value sheets): heart colours muted to vanilla's saturation: lodgepole cream-tan, not canary (sat 0.58 -> 0.43); Alaska yellow-cedar pale straw (log end and debarked, 0.50 -> 0.34); redwood and sequoia orange-red at vanilla redwood's saturation (0.71 / 0.66 -> 0.61 / 0.60), western juniper brown-red, not pink; Pacific yew deep orange-brown (0.76 -> 0.55). Planks unchanged (plank = the old heart where none was set). Sheet: r1/logends-after.png (vanilla pine, larch, redwood, then ours). |

stylecheck vanilla distance (vd, 0 = vanilla), before -> after: Jeffrey bark 23.2 -> 14.7, western white pine bark 21.0 -> 9.7, shore
pine bark 20.2 -> 6.7, gray pine bark 20.1 -> 7.8, ponderosa bark 16.9 -> 11.1, sequoia bark 16.9 -> 13.2, redwood bark 21.4 -> 18.1,
pinyon log end 21.4 -> 13.7, western white pine log end 20.6 -> 14.2, Alaska cedar debarked 21.5 -> 16.9, gray pine leaves 21.6 ->
10.0, giant sequoia leaves 19.4 -> 17.0. Family worst now: redwood bark 18.1, sugar pine bark2 18.9, redwood leaves 18.7.

## Self-scores (after batch 1, offline; in context not yet seen in game)

Sil = silhouette, Pal = palette fit, Val = value and contrast, Pix = pixel style, Det = detail and identity, Mod = model craft.
Weakest first.

| Species | Sil | Pal | Val | Pix | Det | Mod | Evidence |
|---|---|---|---|---|---|---|---|
| graypine | 3 | 4 | 4 | 4 | 3 | 3 | Crowns are dense blue blobs on stair-stepped forked logs; the real tree is sparse and see-through. Leaves now pine-like. |
| westernjuniper | 3 | 4 | 3.5 | 3.5 | 3 | 4 | Flat-topped table crowns read as a broadleaf; young junipers are conical, old ones irregular domes. Bark has horizontal dashes. |
| shorepine | 3 | 4 | 4 | 4 | 3.5 | 3.5 | Young is a flat table, mature a stack of shelves; the real tree is crooked and irregular. Bark now dark small blocks. |
| jeffreypine | 3 | 4 | 4 | 3.5 | 3.5 | 4 | Old crown the same pointed cone as ponderosa (real: shorter, rounder). One bright plate per bark tile repeats up the trunk. |
| sugarpine | 3 | 3.5 | 3.5 | 3 | 3 | 4 | No long level top limbs (the flag-like crown); grey-purple bark plates still soft (vd 19); no long cones. |
| pacificyew | 3.5 | 3 | 3.5 | 3.5 | 3.5 | 4 | Bark magenta-pink, outside a vanilla scene's palette; small ragged tree reads fine. |
| alaskacedar | 4 | 4 | 3.5 | 3 | 3 | 4 | Leaves are busy hanging thread lines; log end and debarked now straw. |
| giantsequoia | 3.5 | 4 | 4 | 4 | 3.5 | 3.5 | Bare log pole sticks out above the crown with a small cap; crown should be a high rounded dome. Bark now distinct from redwood. |
| redwood | 3.5 | 4 | 4 | 4 | 4 | 3.5 | Same bare pole tip above the crown; base tuft fixed. |
| ponderosapine | 3 | 4 | 4 | 4 | 4 | 4 | Old crown is a pointed cone; the real old ponderosa is flat-topped and open. Sleeve fixed, bark crisp orange plates. |
| pinyon | 3.5 | 4 | 3.5 | 3.5 | 3.5 | 4 | Low round bush fine; bark plain grey-brown, leaves generic. |
| westernwhitepine | 3.5 | 4 | 4 | 4 | 4 | 4 | Tall narrow crown right; sleeve fixed; bark small warm-grey blocks. |
| lodgepolepine | 4 | 4 | 4 | 4 | 4 | 4 | Narrow crown high on a straight bole; bark muted scales. |
| incensecedar | 4 | 4 | 4 | 4 | 4 | 4 | Dense column-cone, scale fronds; bark now its own orange-cinnamon furrows. |
| portorfordcedar | 4 | 4 | 4 | 4 | 4 | 4 | Narrow drooping cone; pale silver bark with red furrows. |
| redcedar | 4 | 4 | 4 | 4 | 4 | 4 | Drooping cone, flared base, fibrous bark. |

Not yet reviewed this round: saplings, snags, cones, sugar pine's long cones, juniper berries.

## Changes (batch 2, after the coordinator's verdict on batch 1)

Sheets (untracked, in reference/photos/graphics/conifers-pine/r1/): batch2-crowns.jpg (lineups of ponderosa, Jeffrey, sugar pine,
pinyon, western juniper, gray pine), batch2-redwood-sequoia.png, batch2-barks.jpg (Jeffrey, sugar pine, yew: lineup, bark 3x3,
vanilla bark, photo, bark photo).

| Commit | Change |
|---|---|
| 4b3f0d3, ed649f3 | **Jeffrey bark**: the repeating plate is gone. Walnut was dropped from the source because its dark hook repeated block after block; the plates are now smaller and shallower (vd 14.8 / 13.5). **Sugar pine bark**: moved off purple-maroon to grey-brown, with long, narrow, scaly plates and cinnamon furrows, at lower saturation (vd 18.9 -> 9.0 / 12.3). **Pacific yew bark**: moved off magenta to reddish-purple-brown thin scales, with red-orange inner-bark flakes (patches). The log-end rim follows (vd 16.4 / 15.5). |
| 3033e89 | **Old ponderosa, Jeffrey and sugar pine crowns**: an open top of a few heavy limbs on a bole clear for about half its height. Ponderosa's top is broad, flat and rounded; Jeffrey's is shorter and rounder; sugar pine has long level limbs in tiers high up. **Pinyon**: few limbs, sparse twigs and one or two low leaning stems give an irregular, slightly open crown, not one dense dome. **Western juniper**: a ragged cone when young (pine archetype); older trees have an irregular crown on one to three stems (the old one was an 18 m wide pancake, now 13 m). **Gray pine**: fewer, shorter limbs, so the crown is see-through. **Redwood (mature, old) and giant sequoia (mature)**: the crown reaches the tip, with no bare pole. Cause: vanilla's TreeGen passes each level's dieAt down to the limbs it grows (GrowBranchesHere), so a trunk dieAt of 0.12 killed every top limb under about 0.14 wide. Fix: a low trunk dieAt, plus a limb share that grows up the stem. The old redwood's buttress stubs lean less, so their longer leaf tails stay inside the bole. The old sequoia is unchanged, because there a low dieAt pushes leaf tufts out of its stepped base. Saplings were regenerated from the new young trees. _form_treegen.py gains a per-size `arch` (additive). |
| 5f6ed2a | **Alaska yellow-cedar leaves**: fewer, wider flat sprays that hang a little, where there were busy vertical threads (vd 14.9 / 13.5 / 12.0). Pinyon leaf variants (single short needles as tufts or swept sprays) read as combs or noise, no better than the current ones, so they are not changed. |

Photos fetched (untracked, Commons, SOURCES.md in each folder): reference/photos/{jeffreypine,graypine,pinyon,giantsequoia,alaskacedar}/.

Self-scores after batch 2, from offline renders (Sil = silhouette, Pal = palette fit, Det = detail and identity; other columns as
after batch 1):

| Species | Sil | Pal | Det | Note |
|---|---|---|---|---|
| graypine | 3.5 | 4 | 3.5 | sparser forked crown; still blockier than the wispy real tree |
| westernjuniper | 3.5 | 4 | 3.5 | irregular crown on stems; young a ragged cone |
| pinyon | 4 | 4 | 3.5 | broken outline, low stems; leaves still generic |
| jeffreypine | 4 | 4 | 4 | rounded open top on a clear bole; the bark repeat is gone |
| sugarpine | 3.5 | 4 | 3.5 | level top limbs read; grey-brown plates; no long cones |
| ponderosapine | 4 | 4 | 4 | flat open top, heavy limbs |
| pacificyew | 3.5 | 4 | 3.5 | reddish-brown flaking bark |
| redwood | 4 | 4 | 4 | crown to the tip |
| giantsequoia | 3.5 | 4 | 3.5 | mature crown to the tip; old still has a short pole |
| shorepine | 3 | 4 | 3.5 | unchanged: the tested variants (crooked, narrower) were worse; batch 3 |

In game: run 20261213-004125-25232-graphics-conifers-pine (reference/photos/graphics/conifers-pine/r1-game/20261213-004125-25232-graphics-conifers-pine/,
sheet.jpg) built the working tree at its start, so it shows all of batch 2. It exited 1 only on step 8, vanilla's
"RebuildLandClaimPartitions, but RegionSize is 0" startup warning, now marked known in the scenario. The other 216 steps passed.
Grades:
- Wood wall (01-04): Jeffrey's dark red-brown plates show no repeat over the stacked logs. Sugar pine is brown, with no purple
  left. Yew is red-brown with orange flakes, no magenta, and its log-end rim is red-brown.
- 07 sugar pine: the old tree's tiered high crown of level limbs on a long clear bole reads as sugar pine.
- 06 and 13 Jeffrey: an open top on a clear bole.
- 10 redwood: all three crowns reach the tip; the bare pole is gone.
- 11 sequoia: the mature crown reaches the tip.
- 09 gray pine: forked and sparser, still clumpy.
- Not usable: 05 ponderosa (the first lineup grew into standing forest and is hidden), and 14 pinyon / 15 juniper (shot too
  close, among floating leftovers of earlier lineups; pinyon still reads dense in game). Retakes are queued as
  20261213-022240-47723-graphics-conifers-pine-b2 (graphics-conifers-pine-b2.yaml, out r1-game-b2/).
Retake 20261213-022240-47723 exited 0; step 8 is reported KNOWN. Shots in r1-game-b2/20261213-022240-47723-graphics-conifers-pine-b2/:
- 01 ponderosa: the old tree has a flat, rounded, open crown of heavy limbs on a long clear bole, and the young and mature
  trees are cones. It reads as old ponderosa.
- 02 and 03 pinyon: low blue-grey mounds with lumpy, broken outlines, the old one wider and irregular. That matches the
  photo (Single-leaf_pinyon_1.jpg is a dense round mound).
- 04 juniper: the mature and old trees are irregular crowns on short stems. The young one was not grown ("no ground found",
  chunk not loaded).
- 05 redwood tops: empty, because the lineup at 120 blocks found no loaded chunks. Run 25232 shot 10 already shows the
  crowns to the tip, so no retake is needed.

## Next (batch 3)

Still open: shore pine crown (oak-style variants read as broadleaf); pinyon leaves; the old sequoia's pole; saplings, snags, cones; and the in-game
grade of batch 2. Batch 1's plan, kept for reference:

1. Crowns (weakest first): gray pine sparse and open; juniper conical young, irregular dome old; shore pine crooked and irregular;
   old ponderosa and Jeffrey flatter, rounder tops; sugar pine long level limbs high up; redwood and sequoia without the bare pole tip.
2. Sugar pine bark, Pacific yew bark hue, Alaska yellow-cedar leaves, pinyon leaves; Jeffrey bark repeat.
3. Photos for the five species that have none (Commons, into reference/photos/, untracked).
4. Saplings, snags and cones; then the in-game results of this batch.

## Batch 3 (runs 234, 17093)

Run 234 (scenario b3) found the framing wrong: the lineup camera stood outside its clear box, the clock ran into night and the
pitched-up wide shots made trunks lean. Scenario b3c fixed it (lineups grown from the camera's spot, 11:00 per species, a flown,
level camera). Fixed between the runs (14164e6, d5d4e1d, 3605dcb): the sequoia flare ring ends flush, the second sequoia is
upright, gray pine stems twinned, the old redwood crown in narrow layered sprays (no ball), ponderosa lean subtle, pinyon and
juniper squat on two or three stems, sugar pine, juniper and yew cones.

## Batch 4 (full-res grade of b3c, run 20261213-062431-17093)

Every species' 01, 03, 04 and 06 opened at full resolution
(reference/photos/graphics/conifers-pine/r1-game-b3c/20261213-062431-17093-graphics-conifers-pine-b3c/). Scores are the lowest
of the eight lines (animation n/a):

| species | b3c | what held it down |
|---|---|---|
| ponderosa, Jeffrey, lodgepole, sugar, western white pine | 4 | crowns read right; leaf mass a little dense |
| redwood | 4.5 | old crown now layered with a spire |
| incense cedar, Port Orford, western redcedar | 4 | dense columns to the ground; Port Orford's snag bands read birch-like |
| Alaska cedar | 4 | drooping blue-green column; the leaf texture's small square holes repeat |
| Pacific yew | 4 | small ragged tree, red bole in view |
| giant sequoia | 3 | the 4 x 4 bole showed the pale inside texture on every face |
| gray pine | 3 | the twinned stems read as a candelabra of 1 x 1 log posts with a tuft on each |
| shore pine | 3.5 | the lean stepped the bole into floating columns; a broadleaf dome; bark near-black with white flecks |
| pinyon, western juniper | 3.5 | leaf boxes to the ground, no stem in view |

Fixed (c423bed):

- Giant sequoia: TreeGen picks a trunk's section by its `segment` (1 ne, 2 se, 3 sw, 4 nw; the bark faces are the two
  named). The redwood 2 x 2 pattern repeated over the 6 x 6 ring and the 4 x 4 core put the inside faces outward on the whole
  core (old) and the whole ring (mature). Every section is now turned bark-out by its place in its ring.
- Gray pine: every TreeGen trunk starts at the ground, so side stems lean out from the base and step in long vertical runs.
  Now one grey trunk whose own limbs make the fork: spreading (0.85 rad), 1.6 a whorl from a quarter of the height, long
  (widthLoss 0.035), with short forking tufts (the old limb config, now depth 2). The result is a sparse, open crown 9-12 m
  wide.
- Shore pine: upright, a ragged cone of whorls three limbs each with gaps between them, lopsided (hvar). Bark lighter and
  flatter (mean #5c4c40, std 22, less walnut, fewer highlights; stylecheck in band).
- Pinyon and western juniper: at oak's wl 0.07 a 6-8 m tree is about 0.45 wide at its base. Its stems are under 0.3, so
  they are leaves from the ground up. Now wl 0.13-0.14 (the stems are logs for their lower half), the crown from 30 %, and
  the stems lean apart on fixed headings with twins. The result: a squat crown of clumps on short, crooked, joined stems.
- Scenario split in two runs (b4a: species 1-8; b4b: species 9-16), because one run of 16 hit the queue's 25 min limit.
  The block wall moved to ~0/~1, because at the ground spot the player stands and b3c's ~-1 row went into the ground.

Still open: the conifer snags' T and cross stub tops (SplinterTop, runtime code, gated to broadleaf woods by the broadleaf
agent); Alaska cedar leaf repeat; the dense leaf mass of the cedars and pines.

## Batch 5 (the coordinator's notes on b3c; 2b7f878)

- Sky in the pine crowns: ponderosa, Jeffrey and sugar pine (young and mature) now have whorls of three, 12 % of the height
  apart (were four limbs every 8 %). Western white pine and lodgepole: whorls of three, 9 % apart (were four every 5 %).
  The old pines already have open flat tops and are unchanged.
- Cedar columns: western redcedar, incense cedar, Port Orford and Alaska cedar crowns start a little higher (6-20 % of
  the height by age). Four limbs a whorl at absolute spacing 1.6-2.4 m, so the drooping tiers show sky between them.
- Alaska cedar leaves: the side-shoot ladder (a shoot every other pixel) made repeating square holes. The new leaves
  are longer, limp drooping sprays with a side shoot every third pixel, 30 % of them kept. A 3 x 3 tile check offline
  shows no grid.
- Port Orford bark: warmer, darker and flatter (mean #86705e, was #94826e; std 20; stronger red furrows), so the snag's
  pale bands no longer read as birch. Stylecheck in band.
- Incense cedar old: keeps its 2 x 2 base (quad 0.45, about 7.5 m) and its cinnamon furrowed bark. A shorter flare
  would leave a leaf sleeve around the bare trunk below the crown, the problem quadtop was set to avoid.
- Conifer snag T and cross tops: fixed for every conifer wood by the fir agent (f355e3b, DeadWood.cs).

All of this is carried by run b4a (20261213-083024-32380) and then b4b, because each run builds the working tree when it starts.

## Batch 6 (full-res grade of b4a, run 20261213-083024-32380; 4a2efe4)

| species | grade | notes |
|---|---|---|
| ponderosa, Jeffrey, sugar pine | 4.5 | whorls of three with sky between; old crowns open and flat-topped; snags one stub a level (f355e3b) |
| lodgepole, western white pine | 4.5 | slim spires, tiers with gaps; bark in band (stylecheck vd 7-10) |
| shore pine | 3.5 | still an even leaf dome from low down; the old tree a lollipop |
| gray pine | 3.5 | a pole with a tuft on top: the limbs were 1-3 log stubs, then leaves |
| pinyon | 4 | squat and right from afar; close up one leaf mass to the ground with a row of log ends under it |

Fixed (4a2efe4):

- Gray pine: the limbs ascend (0.65 rad), two a whorl 0.25 apart from 35 % of the height. They stay logs far longer (limb
  widthLoss about half the trunk's: 0.024 / 0.015 / 0.011), so the trunk forks into long, bare, upswept stems that carry
  the tufts. Heights stay in the species ranges (11, 15-19 and 26 m).
- Pinyon: the crown starts at 40 %, with fewer limbs spaced up the stems (1.3 a tier, 2 when old, 0.15 apart) and sparser
  twigs, so a short, thick, forked trunk shows under a lumpy crown.
- Shore pine: crown base a little higher, whorls 18-20 % apart, flatter and less varied limbs (1.45-1.5 rad): level pads
  with sky between them.

b4b (species 9-16) builds after this commit; shore pine, gray pine and pinyon get a short re-run after it.

## Batch 7 (full-res grade of b4b, run 20261213-094722-39313; 2b7bbe7)

| species | grade | notes |
|---|---|---|
| redwood | 4.5 | spire over layered tiers; flare columns stay trunk (f355e3b); the snag's 2 x 2 top reads sawn flat |
| giant sequoia | 4.5 | cinnamon bark-out bole on every face now; old crown rounded and high |
| incense cedar | 4.5 | crown raised, drooping tiers with sky between; old tree buttressed 2 x 2 base |
| Alaska cedar | 4.5 | limp drooping blue-green sprays, no square-hole ladder in the leaves |
| western redcedar | 4.5 | drooping J-sprays with gaps; snag one stub a level |
| Port Orford cedar | 4 | form right; the bark still pale pinkish grey in sun, birch-like from afar |
| western juniper | 4 | a leaf mass to the ground with a row of log ends, as pinyon in b4a |
| Pacific yew | 4 | small dense cone with the red bole in glimpses; an offline try at fewer limbs barely changed it |

Fixed (2b7bbe7): juniper mature and old take pinyon's batch 6 fix (crown from 40 %, 1.5 / 2 limbs a tier 0.15 apart,
sparser twigs): a short, forked, shaggy trunk under the crown. Port Orford bark darker and redder (mean #785e4c, mix of the red
furrow palette 0.9; stylecheck in band). Run b6 re-shoots shore pine, gray pine, pinyon, juniper and Port Orford.

## Batch 8 (coordinator's full-res b4b notes; f6c60e0)

The coordinator graded the giant sequoia about 4 and Pacific yew 4 at full resolution:

- Giant sequoia: both trees in giantsequoia-03 stood on a plinth one block wider than the bole, which read as a column on a
  pedestal. The cause was that every flare-ring stem had the same width, so they all ended at the same height (6 blocks old,
  9 mature). Now each ring stem has its own width, so the buttresses end at irregular heights that rise toward the bole.
  The corners end lowest or are gone (treepreview: 1-11 blocks over the roster sizes). The old crown is now a rounded,
  irregular dome, not a cone: the limb share grows faster up the stem (1.2, was 0.8), limbs are held a little higher
  (1.0 rad), and the leader stops a little sooner (dieAt 0.08).
- Pacific yew: rebuilt on the oak archetype using the pinyon and juniper approach:
  - two leaning, twinned stems;
  - the crown from about 40 %, on few spaced level limbs (two a tier, 22 % apart);
  - sparse drooping sprays (drag 0.15, side shoots 30 % apart), so the red trunk shows through open layers;
  - old 12 x 14, wider than tall; young a single slightly leaning stem.
  Offline shaperender side views (3 seeds) show forked red stems inside layered, drooping sprays.

b6 (20261213-111116-48960) now also shoots the giant sequoia and Pacific yew: seven species.

## Batch 9 (full-res grade of b6, run 20261213-111116-48960; 3221a00)

| species | grade | notes |
|---|---|---|
| shore pine | 4.5 | clear bole under separate pads; the old tree flat-topped with a windswept side pad |
| gray pine | 4 | the forked V reads, but the long log limbs step up diagonally as log staircases (blocks meeting at edges) |
| pinyon | 4.5 | squat, rounded crowns on short visible stems; reads right in the lineup |
| western juniper | 4.5 | crown raised on a short, thick, shaggy red-brown trunk |
| giant sequoia | 4 | plinth gone (irregular stepped buttresses), old crown a dome, but a detached leaf clump floats beside the old crown |
| Port Orford cedar | 4.5 | bark now a dark red-brown in sun, no longer pale birch-grey |
| Pacific yew | 4 | open, drooping, the red stems show; but the twinned stems make a 3-block red trunk mass and the old tree's log columns stand bare |

Fixed (3221a00):

- Pacific yew: one crooked, leaning trunk and one smaller stem, both twinned, with thinner logs (wl 0.16). The old tree is
  now a slim trunk under open layers of drooping sprays (shaperender side views, 3 seeds).
- Gray pine: the limbs are leaves (NoLogs, vanilla's TreeGenBranch flag). There are no log staircases any more; the grey
  trunk carries an open, upswept V of needle sprays.
- Giant sequoia old: the floating clump was vanilla's quirk of a limb's first block landing two blocks off its parent, made
  frequent by batch 8's crown (15 floating blocks in 30 treepreview grows). Limbs are back at 1.1 rad with trunk dieAt 0.03,
  and the limb share is 1.1: still a rounded dome, and no floaters in 80 grows over sizes 0.95-1.16 (scratch tool floaters.py).

b7 (20261213-124709-59984) re-shoots gray pine, giant sequoia and Pacific yew.

## Batch 10 (coordinator's b6 spot check; 254a89d)

The coordinator graded shore pine 4, not 4.5. In shorepine-03 the mature tree was a bare bole about 5 blocks tall under a
round dome, a broadleaf lollipop. In the lineup it read as a stick with a thin tuft. (Its trunk is 1 x 1; the 3/4 view
shows two faces of the one log.)

The mature tree now uses the old tree's flat, wind-swept recipe from low down:
- limbs from 20 % of the height, four a whorl, 15 % apart;
- a limb share that grows up the stem (0.9), on a thinner trunk (smax 0.6) so the longer top limbs stay leaves;
- dieAt 0.15.

The result is a dense, flat-topped, one-sided crown of dark pads on a 1 x 1 stem. Young and old are unchanged. Shore pine
rides on the next run after b7.

## b7 grade (run 20261213-124709-59984)

| species | grade | notes |
|---|---|---|
| gray pine | 4.5 | no log staircases; the grey trunk carries an open, upswept V of grey-green sprays (3/4 view); from afar the old tree is a tall pole under a thin crown |
| giant sequoia | 4.5 | no floating clump; old crown a rounded, irregular dome over a stepped, buttressed base |
| Pacific yew | 4.5 | crooked, leaning red trunks under open, drooping sprays; young a small bush; the twinned stems step like short organ pipes up close |

b8 re-shoots shore pine (batch 10).

## Batch 11 (coordinator's b7 spot check; dc3aa9f)

The coordinator accepted the giant sequoia at 4.5 and graded the other two 4:

- Pacific yew: the twins stood as parallel red columns of stepped heights, an organ pipe.
- Gray pine: the old tree read as a tall bare pole with a small tuft.

Fixed:

- Pacific yew: no twins. Two crooked 1 x 1 stems leave the base in a V on opposite axis headings. Each lean jogs sideways
  every two to four blocks, with its steps edge to edge in one plane, as vanilla leans do. The stems are 3-4 blocks apart at
  the crown. Scratch checks over 12 grows found no 2 x 2 parallel log faces (pairs2.py) and no floating blocks in the old tree.
- Gray pine old and mature now fork low:
  - The trunk's first whorl sits at about a third of the height. It is two or three log stems that lean out at 0.6 rad,
    jog like vanilla leans and diverge.
  - The limb share falls up the trunk, so the later trunk limbs are thin sprays.
  - Each stem carries NoLogs sprays along its upper 60 %.
  - Heights 22 m (old) and 16 m (mature), crowns 11-17 m wide. Young is unchanged.

b8 (20261213-140138-64688, still pending) now shoots shore pine, gray pine and Pacific yew.

## b8 grade (run 20261213-140138-64688)

| species | grade | notes |
|---|---|---|
| shore pine | 4 | mature: a 1 x 1 stem under a dense, dark, flat-topped crown, but short bare log limb stubs poke out under it (01, 03); from afar (04) a dense tuft |
| gray pine | 3.5 | the low fork's log stems leaned out at 0.6 rad and stepped up as bare 1 x 1 log staircases under thin tufts (01, 03); from afar thin poles |
| Pacific yew | 4.5 | one crooked 1 x 1 trunk that jogs every 2-3 blocks; the mature tree's second stem leaves the base on its own heading and stands apart at the crown; dense, drooping, dark sprays; scratch check: one same-level face pair per grow (the base), none in the crown |

## Batch 12 (b8 grades; 79591e5)

- Shore pine mature: limb share 0.5 → 0.4, so every limb starts under 0.3 wide and is leaves. Only the 1 x 1 stem is log
  (7 logs a grow, was 13). Young and old are unchanged.
- Gray pine old and mature:
  - The fork stems lean 0.45 rad (was 0.6), so they jog every couple of blocks.
  - Each stem carries three sprays a node from 30 % of its run, 0.1 apart, and the sprays are longer (widthLoss 0.04).
  - The forked log stems now sit inside a grey-green crown of upswept prongs instead of standing bare.
  - Scratch checks over 24 grows:

    | tree | blocks a grow (was) | floating leaf blocks | heights |
    |---|---|---|---|
    | old | 179 (90) | 2-3 in 4 grows | 23 m |
    | mature | 130 (63) | 1-2 in 2 grows | 16-17 m |

b9 shoots shore pine and gray pine.

## Batch 12b and 12c (coordinator: floating leaves are a hard fail; 619876c, 92cab37)

The batch 12 offline check still found a few floating leaves in gray pine. A sweep of the whole family (24 grows per size,
sapling to snag) found single floating leaves in:

| tree | floating leaves over 24 grows |
|---|---|
| shore pine mature | 4 |
| shore pine old | 4 |
| ponderosa old | 35 |
| Jeffrey old | 33 |
| sugar old | 4 |
| redwood young | 12 |
| pinyon mature | 4 |
| Pacific yew young | 2 |
| giant sequoia old | 1 |

The cause is a vanilla quirk:

- A child branch starts up to 0.5 block out along its parent (0.7 x the sine of the parent's angle).
- It places its first block a full step on, so a level or wide child can land two blocks clear of its parent.
- TreeGen measures branch progress from the tree's origin, not from the limb's base, so every limb high in the crown sprouts
  such twigs.

Fixes:

- Gray pine old and mature: sprays rise at 0.6 rad off the fork stems, and their twigs at 0.5 (var 0.1). The offset plus the
  first step stays under a block per axis. The sprays are longer (widthLoss 0.03).
- `_form_treegen.py` has a new `thv` option: the twigs point back along their limb, heading pi +- thv, and stay level. Off by
  default.
  - Used at 0.8 on ponderosa, Jeffrey and sugar old, and on shore pine mature and old.
  - The crowns render the same.
- Hand-written generators:
  - Redwood young: the twigs rise (0 +- 0.45).
  - Giant sequoia old: the twigs hang (pi +- 0.5), which fills the crown's underside.
- Pinyon mature: limb angle spread 0.3 (was 0.5).
- Pacific yew young: lean 0.06 (was 0.12).

The sweep now finds 0 floating blocks in every generator of the family. The changed gray pine and shore pine generators were
also checked over 48 grows and the sequoia over 80.

b9 (4631, still pending) now also shoots ponderosa, Jeffrey, sugar, pinyon, redwood, giant sequoia and Pacific yew, to confirm
their crowns are unchanged in game.

## b9 (run 20261213-151005-4631) and batch 13

- b9 ran in the default world with ruins and roads. I queued it without the world settings argument. The gray pine mature
  and old lineup spots were on asphalt, where TreeGen stops at the first block, so they came out "0 m tall". The
  generators are fine.
- The coordinator accepted the seven floater-fixed species as unchanged: ponderosa, Jeffrey, sugar, pinyon, redwood, giant
  sequoia and Pacific yew.
- Shore pine stays at 4:
  - The 01 camera ended up on the ground and cut off the crown.
  - A flat one-block leaf shelf at mid trunk read as a box, on both the mature and the old tree.
- Batch 13, shore pine mature and old:
  - Limbs spread 1.35 +- 0.5 rad (was 1.45 +- 0.25) and droop (drag 0.15).
  - Whorl spacing is more varied (0.08).
  - The pads now stagger and slope into irregular clumps.
  - Still 0 floating blocks over 48 grows.
- Scenario: trees under 14 m are framed from the ground and pitched up, so the camera no longer depends on staying 3 m up.
- b10 shoots gray pine and shore pine in the flat test world (no ruins, no roads).

## b10 (run 20261213-160433-10267) and batch 14

The coordinator graded b10 at full resolution:

- Gray pine, 3.5. It grows now (15 m mature, 23 m old), but:
  - The leaning trunk stepped a block sideways with its logs meeting only along an edge, so the tree looked snapped. The old
    tree was a zigzag stack.
  - The crown was far too dense for gray pine.
- Shore pine, 4. The drooping low limbs hung as a rectangular hedge cube beside the trunk, and the lower skirt had a flat top.

Batch 14:

- Gray pine mature and old:
  - An upright 1 x 1 trunk with no lean.
  - It forks at a quarter of its height into three short log stems at 0.5 rad. Each stem is log for 2-3 blocks and touches
    the trunk face to face, then runs on as a thin, upswept leafy prong.
  - One spray a node, 0.35 apart, short (widthLoss 0.07). The crown is a few separate grey-green tufts with sky between them
    and an open centre.
  - Leaves are about half of batch 12: 83 blocks a grow for old (was 179), 60 for mature (was 130).
  - The trunk dies at 0.05, with its widthloss set for the same height (22 m and 16 m).
  - Over 48 grows: 0 floating blocks, and 0.1-0.3 edge-only log steps a grow.
- Shore pine mature and old:
  - No droop (drag -0.05). Limbs are upswept (1.2 +- 0.4 rad), so the pads slope and stagger, three a whorl.
  - The crown starts at 35 % (mature) and 40 % (old) of the height, so the main crown carries the tree with no low skirt.
  - 0 floating blocks over 48 grows.
- b11 shoots both.

## b11 (run 20261213-165849-15572), batch 15 and batch 16

The coordinator graded b11:

- Gray pine, 3.75. It read as a lollipop: a bare 5-6 block post under one dense blue-grey mass with a hard flat base. The
  coordinator asked for:
  - A fork 1/3-1/2 up into 2-3 leaning stems on face-joined steps.
  - Sky through 40-50 % of the crown, with tufts only at the prong tips and along their upper sides.
  - A broken crown base.
  - More variety from tree to tree.
- Shore pine, 3.75:
  - The 1 x 1 stem ended as a post inside the crown, with its flat top face showing.
  - In the lineup, the mature and old trees read as bare posts. Their crowns sat high and merged with the forest behind.
    The third post is the snag, which is bare as intended. The short pieces at the right end are in the vanilla
    mountainpine slot, not ours.
  - Camera 01 was 9 m away and too low.

Batch 15 (gray pine mature and old), built from trunks:

- A bole forks into log stems: 3 on the old tree, 2 on the mature.
- Each stem is a trunk from the same spot. It stands upright at first, then bends out on a fixed heading (quadratic
  angleVertEvolve), so it shares the bole up to the fork at about 8 m.
- Each stem has a limbless twin 0.45 behind it, so every sideways step shares a face with the block below.
- Sparse upswept tufts grow only from 60 % of each stem, with an open centre. A few low tufts on one side break the crown
  base.
- Over 48 grows: 0 floating blocks and 0 edge-only log steps.
- Limit: a roster size class has one generator, and the headings are fixed, so every tree of a size has the same fork plan.
  Only the random tufts vary.

Batch 16 (shore pine mature and old):

- `lstems` is a new opt-in option in `_form_treegen.py`; every other generator is unchanged. It adds three limb stems that
  share the bole and bend out from its top third.
- Each limb stem has a face-joining twin. Its logs run past the bole's log top, so the stem ends in a fork of short limb
  logs that taper on into branchy leaves and leaves.
- The old tree's crown starts at 30 %, and its limb share is 0.45.
- Over 48 grows, for both sizes:
  - 0 floating blocks.
  - 0 edge-only log steps.
  - 0 to 0.17 log tops open to the air.
  - About 0.6 of the 3 x 3 x 2 cell above the top log is leaves.
- Scenario: trees under 14 m are now framed from at least 14 m away. Shore pine 01 is shot from 14 m, at 1 m up, with a
  13° pitch.
- b12 shoots both.

## b12 (run 20261213-180504-21123) and batch 17

The coordinator graded b12:

- Gray pine, 4 (was 3.75). The forked, open crown with wispy tips reads as gray pine. Remaining:
  - The fork zone was a dense cluster of stair-stepped logs, and the prongs were long log staircases.
  - Some prong tips had no leaves and showed a log end face.
  - The tufts should droop a little.
- Shore pine, 4 (was 3.75). The crown base is better, and the trunk now enters the crown. Remaining:
  - A limb stub jutted out at the crown base with its flat end face showing.
  - The crown was one dense dark mass.
  - The lineup's bare post and stumps needed an explanation.

Two findings drove batch 17:

- The game clamps every evolve transform to an optional `maxvalue` (decompiled `EvolvingNatFloat.nextFloat`). A stem can
  therefore bend out fast and then hold a set angle. `treepreview.py` now reads `maxvalue`; this is additive, and files
  without the key behave as before.
- The game's trunk `inherit` copies every field it does not skip, `NoLogs` included. A leafy trunk that inherits must
  therefore skip `NoLogs`. `treepreview.py` already did the same.

The step geometry: every face-joined sideways step leaves one log top open to the sky and one log bottom (end grain) open
underneath. Two leaf twins (NoLogs trunks on the stem's path) cover both:

- A trailing twin lags a level at each step, so it leaves a leaf on the open top.
- A leading twin steps a level early, so it leaves a leaf under the step's log.

Batch 17, gray pine mature and old (hand-built, `gp_trunks.py`):

- A Y of two stems on opposite headings along a block axis. They bend out fast at a third of the height, then hold
  0.33 rad, so each stem is a single log column that steps sideways once every 3 blocks.
- Twins: a log twin 0.3 behind each stem, a trailing leaf twin 0.64 behind and a leading leaf twin 0.32 ahead. All of them
  start inside the bole's block, so no leaf sleeve hugs the bole.
- Trunk dieAt 0.2, so each stem ends in a short tuft, not a long leafy arc.
- Bigger tufts leave at 0.9 rad and sag (gravityDrag 0.6), so they droop about a block on one side.
- Over 12 seeds at every size 0.80-1.25:
  - 0 floating blocks.
  - 0 edge-only log steps.
  - 0 open log tops.
  - Open log bottoms: 0.04 a grow on the old tree (was 6.1), 0 on the mature.

Batch 17, shore pine mature and old:

- The `lstems` option gains `lscap`, `lsa`, `lstw`, `lslt` and `lsld`. All are opt-in, and all other generators are
  byte-identical (checked).
- The limb stems are on block-axis headings, with the same leaf twins as gray pine.
- Whorls are 35-40 % apart, with four limbs a whorl and limb share 0.35. The crown is a low pad and an upper crown with sky
  between them.
- Open log bottoms fell from 1.8 to 0 a grow (mature) and from 4.2 to 0.2 (old). 0 floating blocks.
- The young tree is unchanged.

Lineup:

- The lineup order is young, mature, old, snag, then the vanilla comparison tree.
- The bare post with a thin spike (x≈1280) is the shore pine snag, a deliberate dead tree.
- The short log pieces at x≈1550-1580 are in the vanilla `game:mountainpine` slot, not ours.
- Each lineup shot's file name now spells out the order.
- b13 shoots both species.

## b13 (run 20261213-190802-25499) and batch 18

The coordinator graded b13 as a regression: both species fell to about 3.

- The leaf twins sheathed every stem, and the bole too. Gray pine became a solid pillar, and shore pine a dark mushroom
  with no trunk showing.
- Offline, the twins added only a leaf at each step. The cause in game: the bases of the leaf twins sat within 0.03 of a
  block edge, at dx 0.97-0.99 and 0.01. The game adds dx to the block coordinate as a float (`(float)basePos.X + dx`,
  then `BlockPos.Set` truncates). At world X near 576,000 a float's step is 0.0625, so 0.99 rounds up into the next
  column, and the twins ran up beside the bole.
- Rule from now on: every trunk base offset stays 0.15-0.85 inside its block. All batch 18 offsets do.
- The same float rounding is coarser in the full 1:1 world: steps of 0.125 at X above 1,048,576, and 0.25 above
  2,097,152. Sub-block trunk offsets will quantize there.

Batch 18 keeps the skeleton and covers only the tips:

- Gray pine (young, mature and old):
  - The batch 17 Y without the leaf twins. The bare grey log stems hold 0.33 rad (old), 0.4 (mature) and 0.38 (young),
    each with a log twin behind it for face-joined steps.
  - Trunk dieAt 0.22, so each stem's logs end in a 2-3 block leaf cap.
  - Loose drooping tufts grow only on the outer 40-45 % of each stem, with a few low tufts on one side under the fork.
  - The young tree is now a small Y too; b13's young was a lollipop. Its sapling was regenerated.
  - Offline, 24 grows at sizes 0.8-1.2: crown-box sky 46-54 %. The trunk is clear below the crown for 33 % (young), 45 %
    (mature) and 42 % (old).
  - 0 floating blocks. 0 edge-only log steps over 400 grows across each roster size range.
- Shore pine (mature and old):
  - No leaf twins.
  - One whorl of four flat limbs at 38 %, on one side, is the low pad.
  - The limb stems carry the upper crown. Each stem has three rising limbs a node from 72 % of its run (`lsang`, a new
    opt-in option). Their bend is held at 0.45 / 0.35 rad, and each stem ends in leaves.
  - The crown is fitted to 6 m (mature) and 7 m (old), so the pads stay apart.
  - The trunk is clear for the lower 36-37 %. Crown-box sky is 42 % (mature) and 47 % (old).
  - 0 floating blocks. 0 edge-only log steps over 400 grows across each roster size range.
- b14 shoots both species.

## b14 verdict (run 29579, both 3.25) and batch 19: new designs

Coordinator's b14 read:
- Gray pine: a bare 1 x 1 pole with a tall leaf column on top (mature); in the 3/4 view, offset log columns that step sideways in 1-block jogs with end faces at every jog.
- Shore pine: one dark blob on a trunk with 3-4 horizontal 1-block limb stubs whose end faces show at the crown base.
- The tuning was oscillating between bare staircases (b12, b14) and sheathed pillars (b13), so the design changed.

What the end grain really is: TreeGen places only the upright (ud) log, so any log's top and bottom faces are end grain.
A horizontal limb log therefore shows end grain above and below, not only at its tip, and needs leaves on three sides.
TreeGen cannot place leaves that exactly, so batch 19 has no horizontal logs at all:
- every log column is vertical;
- all foliage is leaves-only sprays (NoLogs);
- the only bottom faces in the air are the stems' feet, and each foot gets two leaves placed under it.

New check (additive, `tools/assets/treepreview.py --check <gen> [lo,hi] [n] [quant]`):
- Per tree: exposed end grain (log top or bottom face against air, the foot excepted), floaters (26-connectivity), edge-only logs, crown-box sky and bare-trunk share.
- `quant` emulates the game's float block coordinates (1/16 at the rig's X of about 576,000; 1/8 above X 1,048,576).
- `grow()` gained an optional `quant=None`, and the Evo class gained the `linearnullify` transform; defaults are unchanged.

### Gray pine (young / mature / old)

- **Stems.** Each stem is a trunk from the ground on a block-axis heading with a tiny constant lean (0.045-0.075 rad). It rises inside the centre column (the shared bole) and crosses into the neighbour column exactly once.
  - The crossing comes at a fixed step: edge distance / sin(lean), about 15-25 % of the height. It does not depend on tree size.
  - The second crossing would come after the top.
  - Two stems on opposite sides stand two blocks apart. Old has a third stem that forks off the -x stem at about 40 % (a second axis crossing).
- **Feet.** Each stem has a limbless log twin one step behind, which keeps one more log beside the foot (face-joined). It also has a leaf-only twin exactly two steps ahead on the same path, which drops two leaves under the foot.
  - Because the twin is ahead by a whole number of steps, its positions are the stem's shifted by exactly two steps, so the cover holds at any float quantization.
- **Fork tuft.** Trunk 0 is leaves only: a leaf column up the bole that caps the shared column at the fork. It replaces the b18 log stub, whose height scaled with size while the fork does not.
- **Tufts.** Loose drooping leaf sprays, 0.85 a node from 40 % of each stem. The width multiplier rises up the stem, so the top tufts are the largest.
- **Offline (24 grows, roster sizes, exact and quant 1/16 and 1/8):** 0 end grain, 0 floaters, 0 edge-only logs. Sapling (make_tree.py): 0 / 0 / 0.

| | crown-box sky | height |
|---|---|---|
| young | 0.24-0.67 | 7-12 |
| mature | 0.53-0.73 | 13-19 |
| old | 0.63-0.74 | 21-26 |

Parameters (scratch builder gp_v3.py; fields: stems = [wm, dx, dz, lean, heading, leaf-twin wm], L = leaf twin lead, lag = log twin lag, stubleaf = trunk 0 NoLogs, bs/sp/q/bva = tuft start/spacing/quantity/angle, b0 + b1·seq = tuft width multiplier, twl = tuft widthLoss, t* = twigs):
- young: `{"S": 0.66, "wl": 0.1, "die": 0.08, "wm0": 1.35, "stems": [[1.64, 0.5, 0.28, 0.07507, -1.5708, 1.2], [1.55, 0.5, 0.72, 0.07507, 1.5708, 1.2]], "L": 2, "lag": 1, "lagwm": 1.0, "stubleaf": true, "bs": 0.4, "sp": 0.4, "q": 0.85, "bva": 1.65, "bvav": 0.3, "b0": -0.3, "b1": 1.2, "twl": 0.045, "tdrag": 0.1, "tq": 1.0, "tsp": 0.35, "tbva": 2.4, "tbw": 0.6, "twwl": 0.09}`
- mature: `{"S": 0.8, "wl": 0.1, "die": 0.08, "wm0": 1.0, "stems": [[2.1, 0.25, 0.5, 0.05503, 3.14159, 1.3], [1.95, 0.73, 0.5, 0.05503, 0.0, 1.3]], "L": 2, "lag": 1, "lagwm": 1.0, "stubleaf": true, "bs": 0.4, "sp": 0.4, "q": 0.85, "bva": 1.65, "bvav": 0.3, "b0": -0.3, "b1": 1.2, "twl": 0.045, "tdrag": 0.1, "tq": 1.0, "tsp": 0.35, "tbva": 2.4, "tbw": 0.6, "twwl": 0.09}`
- old: `{"S": 1.0, "wl": 0.1, "die": 0.08, "wm0": 1.0, "stems": [[2.3, 0.22, 0.5, 0.04502, 3.14159, 1.6], [2.15, 0.78, 0.5, 0.04502, 0.0, 1.6], [2.0, 0.25, 0.58, 0.0566, 2.35619, 1.6]], "L": 2, "lag": 1, "lagwm": 1.0, "stubleaf": true, "bs": 0.4, "sp": 0.4, "q": 0.85, "bva": 1.65, "bvav": 0.3, "b0": -0.3, "b1": 1.2, "twl": 0.045, "tdrag": 0.1, "tq": 1.0, "tsp": 0.35, "tbva": 2.4, "tbw": 0.6, "twwl": 0.09}`

### Shore pine (young / mature / old)

- **Trunk.** One upright 1 x 1 log trunk with its own leaf cap.
- **Upper pad.** Trunk 0's sprays from 72-73 % of its run.
- **Lower pad.** Wider and one-sided (headings within 2.4 rad of one side). It comes from a second trunk on the same column (identical logs) whose spray count is held and then falls to 0 at 40 % of the run (branchQuantityEvolve linearnullify with maxvalue). Both pads therefore scale with the tree.
- **Sprays.** Leaves only, with short upward twigs; no limb logs.
- **Offline (24 grows):** 0 end grain, 0 floaters, 0 edge-only logs.

| | gap (leaf-free rows between the pads, trunk column ignored) | bare trunk below the lower pad | crown-box sky |
|---|---|---|---|
| mature | 2-5 | 30-40 % | 0.62-0.74 |
| old | 3-5 | 31-38 % | 0.66-0.75 |
| young | none | 25-50 % | |

- **Young** is 4-7 m, too short for two pads with a gap, so it has one crown.
- **_form_table.py:** the three rows carry `hand=True`, and `_form_treegen.py` skips such rows (additive; lodgepole regenerates as before).

Parameters (scratch builder sp_v3.py; pads[0] = trunk 0 = upper pad; qend = the lower pad's end):
- young: `{"S":0.7,"wl":0.1,"die":0.1,"pads":[{"wm":1.0,"bs":0.7,"sp":0.04,"q":3.5,"bva":1.5,"bvav":0.1,"bw":1.1},{"wm":1.0,"bs":0.36,"qend":0.45,"sp":0.04,"q":5,"bva":1.49,"bvav":0.03,"bw":0.65,"h":4.0,"hv":2.4}],"twl":0.08,"tq":1.5,"tsp":0.1,"tbva":0.35,"tbvav":0.1,"tbw":0.6,"twwl":0.25}`
- mature: `{"S":0.7,"wl":0.05,"die":0.08,"pads":[{"wm":0.97,"bs":0.73,"sp":0.04,"q":4,"bva":1.5,"bvav":0.1,"bw":1.35},{"wm":0.97,"bs":0.335,"qend":0.405,"sp":0.04,"q":5.5,"bva":1.49,"bvav":0.03,"bw":1.1,"h":0.0,"hv":2.4}],"twl":0.08,"tq":1.5,"tsp":0.1,"tbva":0.35,"tbvav":0.1,"tbw":0.6,"twwl":0.25}`
- old: `{"S":0.84,"wl":0.05,"die":0.08,"pads":[{"wm":0.97,"bs":0.73,"sp":0.04,"q":4,"bva":1.5,"bvav":0.1,"bw":1.35},{"wm":0.97,"bs":0.335,"qend":0.405,"sp":0.04,"q":5.5,"bva":1.49,"bvav":0.03,"bw":1.1,"h":2.0,"hv":2.4}],"twl":0.08,"tq":1.5,"tsp":0.1,"tbva":0.35,"tbvav":0.1,"tbw":0.6,"twwl":0.25}`

### b15

- Shoots the open species only (graded block close-ups dropped): mature, 3/4 and lineup per species. The shore lineup carries vanilla mountainpine and the gray lineup vanilla scotspine.
- Each shot has a plate: our trees are deleted with WorldEdit after the shots and every pose is flown again.
- Clock stopped and clear sky, so plate and shot match.
- Limitation: one generator per size class with fixed headings, so every tree of a class has the same plan; only size varies.


## b15 verdict (run 40154: gray pine 3.75, shore pine 3.5) and batch 20

Verdict: framing failed 3 of 6 in shotcheck (gray 01 at the frame edges, shore 03 with the camera in the crown, shore 04 too
small) and the vanilla Scots pine was missing from the gray lineup crop. Gray pine read as a dense flat dome (an acacia) with a
leaf skirt at the foot, dark teal like shore pine. Shore pine read as a lollipop.

### Gray pine: a V (scratch builder gp_v4.py)

- **Bole.** A bare single bole up to the fork at about 27-30 % of the height. The foot leaf twin is gone.
- **Stems.** Two stems part at the fork. Each is a trunk from the ground on a block-axis heading (+x and -x) with a constant lean (young 0.15, mature 0.143, old 0.12, plus a third +x+z stem on old). A stem crosses into the next column every 1/lean steps, face-joined to the column it left: 2 steps outward with straight upward runs between, so the tops stand 4 columns apart.
- **Joints.** Every joint is hidden by exact path-shift twins at the stem's own width: leaves 1 step ahead (a leaf under the new column's foot), a limbless log 1 step behind (a log beside it) and leaves 2 steps behind (a leaf on the old column's top). Twins are exact under any float quantization.
- **Base offsets.** These keep every twin in its column: dx >= 2*lean on the outward side, dx + 2*lean <= 0.93 on the inward side. That caps the first crossing at about 1/lean - 2 steps, which is why the bole is 25-30 % and not more.
- **Tufts.** Small separate drooping leaf tufts at the joints and the stem tips. Sky between them: 0.51-0.70 in the crown box (young 0.12-0.55).
- **Colour.** Leaf greys 136 to 146 (p2 still inside vanilla's band) with a blue cast (0.94, 1.0, 1.12; saturation 0.16, vanilla up to 0.24). The cast cancels needlesBlue's yellow, so the crown reads as the palest blue-grey conifer. stylecheck: 0 numbers outside vanilla's bands.
- **No own season map.** A new colour map (graypinegrey) made 41 and crashed every client at start-up (IndexOutOfRangeException in ClientWorldMap.PopulateColorMaps). It is removed, and assetcheck now fails above 40.
- **Offline.** treepreview --check, 24 grows, exact and at 1/16 and 1/8: 0 end grain, 0 floaters, 0 edge-only logs. Over 200 further grows each: 0 floaters. A fuller tuft (1.25 a node) floated a twig in about 1 of 200 old trees, so old keeps 0.9.

Parameters:
- young: `{"S":0.66,"wl":0.1,"die":0.08,"wm0":1.0,"stems":[[1.64, 0.3, 0.5, 0.1505683, 0.0, 1.64], [1.55, 0.62, 0.5, 0.1505683, 3.1415927, 1.55]],"nostub":true,"twins":[[1,true],[-1,false],[-2,true]],"bs":0.4,"sp":0.45,"q":1.25,"bva":1.65,"bvav":0.3,"b0":-0.15,"b1":0.9,"twl":0.06,"tdrag":0.1,"tq":1.4,"tsp":0.35,"tbva":2.4,"tbw":0.6,"twwl":0.09}`
- mature: `{"S":0.8,"wl":0.1,"die":0.08,"wm0":1.0,"stems":[[2.1, 0.29, 0.5, 0.1434919, 0.0, 2.1], [1.95, 0.64, 0.5, 0.1434919, 3.1415927, 1.95]],"nostub":true,"twins":[[1,true],[-1,false],[-2,true]],"bs":0.4,"sp":0.45,"q":1.25,"bva":1.65,"bvav":0.3,"b0":-0.15,"b1":0.9,"twl":0.06,"tdrag":0.1,"tq":1.4,"tsp":0.35,"tbva":2.4,"tbw":0.6,"twwl":0.09}`
- old: `{"S":1.0,"wl":0.1,"die":0.08,"wm0":1.0,"stems":[[2.3, 0.25, 0.5, 0.1202899, 0.0, 2.3], [2.15, 0.75, 0.5, 0.1202899, 3.1415927, 2.15], [2.0, 0.25, 0.15, 0.1393752, 0.5280744, 2.0]],"nostub":true,"twins":[[1,true],[-1,false],[-2,true]],"bs":0.4,"sp":0.45,"q":0.9,"bva":1.65,"bvav":0.3,"b0":-0.15,"b1":0.9,"twl":0.06,"tdrag":0.1,"tq":1.0,"tsp":0.35,"tbva":2.4,"tbw":0.6,"twwl":0.09}`

### Shore pine: a step, a one-sided lower pad, a wide top (scratch builder sp_v4.py = sp_v3 + lean and twins)

- **Trunk.** Leans 0.08 on a block axis (mature and young +x, old +z), so it crosses into the next column once, at a fixed step at about 40 % of the height. The same three twins hide the step.
- **Lower pad.** A second trunk on the same path. Its spray count falls to 0 at 37.5-43 % of the run. Its headings are within 0.8 rad of the lean side, so it sticks out 2-4 blocks round the step.
- **Top pad.** Starts at 66-70 % of the run, with long near-level sprays and a wide spread of angles (bvav 0.35), so the top crown is wider than tall: mature 4 rows x 7 columns.
- **Trunk thickness.** The trunk is thicker (S 1.0, widthloss 0.065, dieAt 0.15), so logs reach the top pad and the leaf cap is short. Mature is 11-15 m (was 9-14).

| | gap (leaf-free rows between the pads, log columns ignored) | bare trunk | crown-box sky |
|---|---|---|---|
| mature | mostly 2-3 (1 at 3 of 24 sizes) | 27-36 % | 0.46-0.66 |
| old | 2-4 | 26-36 % | 0.49-0.66 |
| young | 0 at the smaller sizes, up to 2 | 27-38 % | 0.27-0.57 |

- **Offline.** 0 end grain, 0 floaters, 0 edge-only logs, at all three quantizations. Over 200 further grows each: 0 floaters.

Parameters:
- young: `{"S":0.75,"wl":0.065,"die":0.15,"lean":0.08,"lh":0.0,"ldx":0.6,"ldz":0.5,"twins":[[1,true],[-1,false],[-2,true]],"pads":[{"wm":0.97,"bs":0.68,"sp":0.03,"q":8,"bva":1.5,"bvav":0.35,"bw":1.4},{"wm":0.97,"bs":0.36,"qend":0.43,"sp":0.04,"q":6,"bva":1.52,"bvav":0.05,"bw":0.55,"h":0.0,"hv":0.8}],"twl":0.07,"tq":2,"tsp":0.1,"tbva":0.9,"tbvav":0.2,"tbw":0.6,"twwl":0.25}`
- mature: `{"S":1.0,"wl":0.065,"die":0.15,"lean":0.08,"lh":0.0,"ldx":0.52,"ldz":0.5,"twins":[[1,true],[-1,false],[-2,true]],"pads":[{"wm":0.97,"bs":0.66,"sp":0.03,"q":8,"bva":1.5,"bvav":0.35,"bw":1.4},{"wm":0.97,"bs":0.31,"qend":0.375,"sp":0.04,"q":6,"bva":1.52,"bvav":0.05,"bw":0.55,"h":0.0,"hv":0.8}],"twl":0.07,"tq":2,"tsp":0.1,"tbva":0.9,"tbvav":0.2,"tbw":0.6,"twwl":0.25}`
- old: `{"S":1.2,"wl":0.065,"die":0.15,"lean":0.08,"lh":1.5707963,"ldx":0.5,"ldz":0.44,"twins":[[1,true],[-1,false],[-2,true]],"pads":[{"wm":0.97,"bs":0.66,"sp":0.03,"q":8,"bva":1.5,"bvav":0.35,"bw":1.4},{"wm":0.97,"bs":0.31,"qend":0.375,"sp":0.04,"q":6,"bva":1.52,"bvav":0.05,"bw":0.55,"h":1.5707963,"hv":0.8}],"twl":0.07,"tq":2,"tsp":0.1,"tbva":0.9,"tbvav":0.2,"tbw":0.6,"twwl":0.25}`

### b16 scenario

- **Cameras pulled back.** Mature and 3/4 shots now stand about 22-24 m from the tree (gray at height 8, shore at 6). The lineups shoot from 45 m.
- **01/03 plates.** Delete only the mature tree, so the box is the subject alone and its neighbours appear in both shot and plate.
- **Lineup plate.** Deletes every tree, the vanilla reference too, so the gradesheet crops it in.
- **Entities.** Killed (range 80) before every shot and plate.
- **Still a limitation.** One generator per size class with fixed headings: every tree of a class has the same plan, and only size varies.


## b16 verdict (run 54779: both about 3.0) and batch 21: vanilla's pine generator

**Verdict.** b16 regressed: the leaf twins wrapped both trunks.
- Gray pine read as a blue-teal cypress pillar.
- Shore pine read as a leaf-sheathed T.

**New approach.** Start from vanilla's own Scots pine treegen (survival worldgen/treegen/scotspine.json) with our blocks, and change only what the species needs. Each generator is vanilla's trunk and branch dicts plus the overrides below (scratch builder v5/vp.py, which applies the overrides to vanilla's dicts).
- **Structure.** Upright log trunks, side branches of branchy leaves and leaves, and a bare log trunk to the first branches.
- **Removed.** No twins, no NoLogs and no hand-placed steps.
- **Leader fields.** `leaders` entries are [angleHori avg, var, dx, dz]: extra trunks that inherit trunk 0 (vanilla's multi-trunk, as redwoodpine). `lt` overrides apply to the leaders after the first.

**Findings.**
- **Branch children.** Vanilla's branches[0].branchStart 1.25 does not switch branch children off. frac is the distance from the tree's origin divided by the branch's own run, so the upper, thinner branches pass 1.25 and fork. A child starts up to half a block sideways (0.7 sin(parent angle), clamped), so its first block can sit two columns from its parent. With our thinner branches that left one floating leaf in 2-7 % of trees (vanilla's wider branches: 0 of 200). branchStart 99 switches the children off: 0 floaters in 200 grows of every generator.
- **Fork limit (vanilla).** Trunks are straight lines from the ground. A leader leaning a rad from a base offset e from the column edge leaves the bole after e/sin(a) rows, so fork height x lean <= 1 column. A fork at 35-40 % therefore means leans of 0.13-0.16 and tops 3-5 apart. Leaders step into a neighbouring column as vanilla's leaning mountain pine does, which exposes end grain at the step (2-11 faces; vanilla mountain pine up to 10, Scots pine up to 6 at large sizes).
- **Gray pine colour.** Season map juniperdusty (western juniper's dusty grey-green, evergreen) instead of needlesBlue, with leaf greys 146 and no cast. stylecheck: 0 numbers outside vanilla's bands. No new colour map: the client caps colour maps at 40.

| | bare trunk | crown sky | end grain (max faces) | floaters (24 + 200 grows) |
|---|---|---|---|---|
| gray young | 40-56 % | 0.42-0.59 | 2 | 0 |
| gray mature | 40-58 % | 0.27-0.54 | 8 | 0 |
| gray old | 41-53 % | 0.36-0.53 | 11 | 0 |
| shore young | 29-50 % | 0.19-0.49 | 1 | 0 |
| shore mature | 30-45 % | 0.24-0.51 | 2 | 0 |
| shore old | 31-45 % | 0.33-0.56 | 4 | 0 |

Parameters (vp.py):
- gray young: `{"S": 0.7, "trunk": {"widthloss": 0.06, "angleVert": {"avg": 0.06, "var": 0.03}, "angleHori": {"avg": 0, "var": 3.1416}, "branchStart": {"dist": "gaussian", "avg": 0.45, "var": 0.04}, "branchQuantity": {"avg": 3, "var": 0}, "branchSpacing": {"avg": 0.2, "var": 0.01}}, "branch": {"widthLoss": 0.045, "branchStart": {"avg": 99, "var": 0}}}`
- gray mature: `{"S": 1.0, "trunk": {"widthloss": 0.065, "angleVert": {"avg": 0.16, "var": 0.02}, "branchStart": {"dist": "gaussian", "avg": 0.5, "var": 0.04}, "branchQuantity": {"avg": 2, "var": 0}, "branchSpacing": {"avg": 0.2, "var": 0.01}}, "leaders": [[0, 0.3, 0.2, 0.5], [3.1416, 0.3, 0.8, 0.5]], "branch": {"widthLoss": 0.07, "branchStart": {"avg": 99, "var": 0}}}`
- gray old: `{"S": 1.4, "trunk": {"widthloss": 0.065, "angleVert": {"avg": 0.13, "var": 0.01}, "branchStart": {"dist": "gaussian", "avg": 0.5, "var": 0.04}, "branchQuantity": {"avg": 1.5, "var": 0}, "branchSpacing": {"avg": 0.2, "var": 0.01}, "branchWidthMultiplier": {"avg": 0.27, "var": 0}}, "leaders": [[0, 0.1, 0.1, 0.5], [3.1416, 0.1, 0.9, 0.5], [1.5708, 0.1, 0.5, 0.05]], "lt": {}, "branch": {"widthLoss": 0.07, "branchStart": {"avg": 99, "var": 0}}}`
- shore young: `{"S": 0.5, "trunk": {"widthloss": 0.06, "angleVert": {"avg": 0.08, "var": 0.04}, "angleHori": {"avg": 0, "var": 3.1416}, "branchStart": {"dist": "gaussian", "avg": 0.33, "var": 0.03}, "branchQuantity": {"avg": 3, "var": 0}, "branchSpacing": {"avg": 0.15, "var": 0.01}, "branchWidthMultiplierEvolve": {"transform": "linear", "factor": 1.0}, "branchVerticalAngle": {"dist": "gaussian", "avg": 1.3, "var": 0.3}, "branchWidthMultiplier": {"avg": 0.16, "var": 0}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "branch": {"widthLoss": 0.03, "gravityDrag": 0.03, "branchStart": {"avg": 99, "var": 0}}}`
- shore mature: `{"S": 0.7, "trunk": {"widthloss": 0.06, "angleVert": {"avg": 0.08, "var": 0.04}, "angleHori": {"avg": 0, "var": 3.1416}, "branchStart": {"dist": "gaussian", "avg": 0.33, "var": 0.03}, "branchQuantity": {"avg": 3.5, "var": 0}, "branchSpacing": {"avg": 0.15, "var": 0.01}, "branchWidthMultiplierEvolve": {"transform": "linear", "factor": 0.8}, "branchVerticalAngle": {"dist": "gaussian", "avg": 1.3, "var": 0.3}, "branchWidthMultiplier": {"avg": 0.12, "var": 0}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "branch": {"widthLoss": 0.03, "gravityDrag": 0.03, "branchStart": {"avg": 99, "var": 0}}}`
- shore old: `{"S": 0.88, "trunk": {"widthloss": 0.06, "angleVert": {"avg": 0.08, "var": 0.04}, "angleHori": {"avg": 0, "var": 3.1416}, "branchStart": {"dist": "gaussian", "avg": 0.33, "var": 0.03}, "branchQuantity": {"avg": 3.5, "var": 0}, "branchSpacing": {"avg": 0.15, "var": 0.01}, "branchWidthMultiplierEvolve": {"transform": "linear", "factor": 0.65}, "branchVerticalAngle": {"dist": "gaussian", "avg": 1.3, "var": 0.3}, "branchWidthMultiplier": {"avg": 0.09, "var": 0}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "branch": {"widthLoss": 0.03, "gravityDrag": 0.03, "branchStart": {"avg": 99, "var": 0}}}`

**b17 scenario.** As b16. The gray mature and 3/4 cameras move from 24 m to 20 m from the tree (graypine-01 was 2.9 % of the frame in b16).


## b17 verdict (run 1001: gray 4.0, shore 3.75; the vanilla-generator approach is right) and batch 22

The scratch builder is now v5/vp2.py: vp.py plus leaders as dicts {h, hv, dx, dz, av, lag, o}. `lag` adds a limbless log trunk on the same straight path one step behind.

### Gray pine
- **Lean steps (verdict 1).**
  - Leader headings are now exact block axes (heading variance 0). Diagonal crossings were what joined logs only at an edge.
  - Each leader has a log lag trunk, so the column a leader steps into is face-joined to the one it left: 0 edge-only logs.
  - The first branch tier sits at the fork (branchStart 0.36-0.38), over the step.
  - Per tree: 1-3 shelf faces (log top under air, at the fork) and 2-3 overhang faces.
- **Old tree (verdict 2).**
  - Two leaders, not three (three made a three-wide log block from the side).
  - The bole is clearly one trunk up to about 35 %: lean 0.115, bases 0.12 and 0.81, lag twins inside their columns at 0.93 or less.
  - Branches lean outward (branchHorizontalAngle var 1.6 around the leader's own heading), so the crowns spread apart above the narrow V (crown 11 m). This is option (a) from your message.
- **Young (verdict 3).** One slim leader (S 0.85, widthloss 0.075), 2 short branches a tier, sky 0.40-0.62.

### Shore pine
- **Tufts (verdicts 1 and 2).**
  - Layered tufts: 3-4 branches a tier, tier spacing 0.28-0.3, rising 1.4 ± 0.35 rad.
  - Branches lean to one side (headings within 1.9 rad of the trunk's lean, which has a random heading), so each crown is windswept and uneven, in a different direction per tree.
  - widthloss 0.08 shortens the leafy top spike.
- **Lower branches (verdict 3).** Branches start at 27 %.
- **No trunk step (verdict 4).** The lean (0.03-0.05 rad) stays under half a column over the log part, so the log trunk never steps: 0 shelves and 0 overhangs in all 24 grows.
- **What failed.** A dieAt of 0.12-0.13 (to flatten the top) is inherited by the branches, which then barely grow. A bending leader (angleVertEvolve) stepped the logs again.

**Offline checks.** 0 floaters (24 grows, plus 200 more for every generator and both saplings).

Parameters (vp2.py):
- gray young: `{"S":0.85,"trunk":{"widthloss":0.075,"angleVert":{"avg":0,"var":0},"branchStart":{"dist":"gaussian","avg":0.42,"var":0.03},"branchQuantity":{"avg":2,"var":0},"branchSpacing":{"avg":0.2,"var":0.01}},"branch":{"widthLoss":0.08,"branchStart":{"avg":99,"var":0}}}`
- gray mature: `{"S":1.0,"trunk":{"widthloss":0.065,"branchStart":{"dist":"gaussian","avg":0.36,"var":0.02},"branchQuantity":{"avg":2,"var":0},"branchSpacing":{"avg":0.2,"var":0.01},"branchHorizontalAngle":{"avg":0,"var":1.6}},"leaders":[{"h":0,"dx":0.2,"dz":0.5,"av":0.14,"lag":true},{"h":3.1415927,"dx":0.78,"dz":0.5,"av":0.14,"lag":true}],"branch":{"widthLoss":0.06,"branchStart":{"avg":99,"var":0}}}`
- gray old: `{"S":1.4,"trunk":{"widthloss":0.065,"branchStart":{"dist":"gaussian","avg":0.38,"var":0.02},"branchQuantity":{"avg":2.5,"var":0},"branchSpacing":{"avg":0.18,"var":0.01},"branchHorizontalAngle":{"avg":0,"var":1.6},"branchWidthMultiplier":{"avg":0.27,"var":0}},"leaders":[{"h":0,"dx":0.12,"dz":0.5,"av":0.115,"lag":true},{"h":3.1415927,"dx":0.81,"dz":0.5,"av":0.115,"lag":true}],"branch":{"widthLoss":0.055,"branchStart":{"avg":99,"var":0}}}`
- shore young: `{"S":0.65,"trunk":{"widthloss":0.08,"angleVert":{"avg":0.05,"var":0.01},"angleHori":{"avg":0,"var":3.1416},"branchStart":{"dist":"gaussian","avg":0.27,"var":0.02},"branchQuantity":{"avg":3,"var":0},"branchSpacing":{"avg":0.3,"var":0.03},"branchWidthMultiplier":{"avg":0.28,"var":0},"branchWidthMultiplierEvolve":{"transform":"linear","factor":0.4},"branchVerticalAngle":{"dist":"gaussian","avg":1.4,"var":0.35},"branchHorizontalAngle":{"avg":0,"var":1.9}},"branch":{"widthLoss":0.03,"gravityDrag":0.03,"branchStart":{"avg":99,"var":0}}}`
- shore mature: `{"S":0.9,"trunk":{"widthloss":0.08,"angleVert":{"avg":0.04,"var":0.015},"angleHori":{"avg":0,"var":3.1416},"branchStart":{"dist":"gaussian","avg":0.27,"var":0.02},"branchQuantity":{"avg":4,"var":0},"branchSpacing":{"avg":0.3,"var":0.03},"branchWidthMultiplier":{"avg":0.22,"var":0},"branchWidthMultiplierEvolve":{"transform":"linear","factor":0.4},"branchVerticalAngle":{"dist":"gaussian","avg":1.4,"var":0.35},"branchHorizontalAngle":{"avg":0,"var":1.9}},"branch":{"widthLoss":0.025,"gravityDrag":0.03,"branchStart":{"avg":99,"var":0}}}`
- shore old: `{"S":1.1,"trunk":{"widthloss":0.08,"angleVert":{"avg":0.03,"var":0.01},"angleHori":{"avg":0,"var":3.1416},"branchStart":{"dist":"gaussian","avg":0.27,"var":0.02},"branchQuantity":{"avg":4,"var":0},"branchSpacing":{"avg":0.28,"var":0.03},"branchWidthMultiplier":{"avg":0.18,"var":0},"branchWidthMultiplierEvolve":{"transform":"linear","factor":0.35},"branchVerticalAngle":{"dist":"gaussian","avg":1.4,"var":0.35},"branchHorizontalAngle":{"avg":0,"var":1.9}},"branch":{"widthLoss":0.025,"gravityDrag":0.03,"branchStart":{"avg":99,"var":0}}}`

**b18 scenario.** Same as b17.


## b18 verdict (run 5259: gray 4.25, shore 3.75-4.0) and batch 23

**Framing.** shorepine-01 failed shotcheck because the first teleport after the lineup left the camera at ground level, looking over sand; b17 used the same pose and passed. The pose is now flown twice. I queued a rerun of b18 with this fix, then withdrew it from the pending queue when your verdict arrived, so only one run of mine is pending.

### Gray pine
- **Old (verdict 1).** Lean 0.12, bases 0.13 and 0.80, size 1.12 (16 m at size 1).
  - Each leader steps only once inside its log part; the second step falls in the leafy top, so no leader ends in a log stub. A check over 24 grows found 1 tree with a high short log column standing on leaves.
  - The first branch tier sits at the fork (branchStart 0.43), over the ledge.
  - The fork is now at about 45 % (was 35 %). This is the cost of fork height × lean <= 1 column with a single in-log step.
- **Young (verdict 2).** One slim leader (S 0.95, widthloss 0.09), 2 short branches a tier, 0.28 apart, sky 0.42-0.61.

### Shore pine (modelled on vanilla mountain pine's layers)
- **Trunk.** A vertical log trunk ending in its own leaf top.
- **Tiers.** Trunk 0 carries level tiers: 5-6 branches all round, rising 1.45 ± 0.12 rad, no gravity drag, tiers 0.34-0.4 apart. The tufts stand apart with gaps.
- **One-sidedness.** Trunk 1 shares the same path, so its logs are identical. It adds 2-3 longer branches a tier within 0.8 rad of its own random heading. The crown is one-sided from branch lengths, on a different side per tree.
- **Lean dropped.** Two trunks with random-heading leans would take two paths. A fixed-heading lean would tilt every tree the same way.

**Offline checks.** 0 floaters (24 grows, plus 200 more). Shore pine shows 0 end grain.

Parameters (vp2.py):
- gray young: `{"S":0.95,"trunk":{"widthloss":0.09,"angleVert":{"avg":0,"var":0},"branchStart":{"dist":"gaussian","avg":0.42,"var":0.03},"branchQuantity":{"avg":2,"var":0},"branchSpacing":{"avg":0.28,"var":0.02},"branchWidthMultiplier":{"avg":0.3,"var":0}},"branch":{"widthLoss":0.06,"branchStart":{"avg":99,"var":0}}}`
- gray mature: unchanged (batch 22)
- gray old: `{"S":1.12,"trunk":{"widthloss":0.065,"branchStart":{"dist":"gaussian","avg":0.43,"var":0.02},"branchQuantity":{"avg":2.5,"var":0},"branchSpacing":{"avg":0.18,"var":0.01},"branchHorizontalAngle":{"avg":0,"var":1.6},"branchWidthMultiplier":{"avg":0.3,"var":0}},"leaders":[{"h":0,"dx":0.13,"dz":0.5,"av":0.12,"lag":true},{"h":3.1415927,"dx":0.8,"dz":0.5,"av":0.12,"lag":true}],"branch":{"widthLoss":0.055,"branchStart":{"avg":99,"var":0}}}`
- shore young: `{"S": 0.65, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.3, "var": 0.02}, "branchQuantity": {"avg": 5, "var": 0}, "branchSpacing": {"avg": 0.4, "var": 0.03}, "branchWidthMultiplier": {"avg": 0.3, "var": 0}, "branchWidthMultiplierEvolve": {"transform": "linear", "factor": 0.2}, "branchVerticalAngle": {"dist": "gaussian", "avg": 1.45, "var": 0.12}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 2, "var": 0}, "branchWidthMultiplier": {"avg": 0.4, "var": 0}, "branchSpacing": {"avg": 0.4, "var": 0.03}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`
- shore mature: `{"S": 0.9, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.27, "var": 0.02}, "branchQuantity": {"avg": 6, "var": 0}, "branchSpacing": {"avg": 0.38, "var": 0.03}, "branchWidthMultiplier": {"avg": 0.26, "var": 0}, "branchWidthMultiplierEvolve": {"transform": "linear", "factor": 0.2}, "branchVerticalAngle": {"dist": "gaussian", "avg": 1.45, "var": 0.12}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 3, "var": 0}, "branchWidthMultiplier": {"avg": 0.38, "var": 0}, "branchSpacing": {"avg": 0.38, "var": 0.03}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`
- shore old: `{"S": 1.1, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.27, "var": 0.02}, "branchQuantity": {"avg": 6, "var": 0}, "branchSpacing": {"avg": 0.34, "var": 0.03}, "branchWidthMultiplier": {"avg": 0.22, "var": 0}, "branchWidthMultiplierEvolve": {"transform": "linear", "factor": 0.2}, "branchVerticalAngle": {"dist": "gaussian", "avg": 1.45, "var": 0.12}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 3, "var": 0}, "branchWidthMultiplier": {"avg": 0.32, "var": 0}, "branchSpacing": {"avg": 0.34, "var": 0.03}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`

**b19 scenario.** Same as b18.


## b19 verdict (run 9749: gray 4.25, shore 4.25) and batch 24

**Run 9749 problems.**
- The gray lineup shot failed in the rig with a 0 KB screenshot. The step order was correct: the subject shot came before the plate. The screenshot step simply failed.
- The graypine-01 plate was taken from the wrong place: the camera sat at ground level over sand, with a coyote in frame. This was the same teleport fault as shorepine-01 in run 5259.
- From b19 on, every camera pose is flown twice. I withdrew the b19 rerun (run 16301) from the pending queue when your verdict arrived.

**Gray old.** The branch count now rises up each leader (branchQuantityEvolve linear 3), so tufts reach the leader tops and the upper logs are hidden. A stronger width evolve (0.8) made horizontal log branches and was dropped. Crown sky 0.41-0.56, 0 floaters.

**Shore tufts.**
- Each branch takes its own width multiplier (±30 %, uniform, no evolve), so the tufts in one tree vary in size.
- Branches rise 1.05-1.55 rad (uniform; never below level, so no leaves fall onto the lower trunk). Rims sit a block up here and there.
- The one-sided trunk's width variance is kept at ±0.03, so no branch reaches log width.
- Results: 0 end grain, 0 floaters, bare trunk 17-33 %.

Parameters (vp2.py):
- gray old: `{"S": 1.12, "trunk": {"widthloss": 0.065, "branchStart": {"dist": "gaussian", "avg": 0.43, "var": 0.02}, "branchQuantity": {"avg": 2.5, "var": 0}, "branchSpacing": {"avg": 0.18, "var": 0.01}, "branchHorizontalAngle": {"avg": 0, "var": 1.6}, "branchWidthMultiplier": {"avg": 0.3, "var": 0}, "branchQuantityEvolve": {"transform": "linear", "factor": 3}, "branchWidthMultiplierEvolve": {"transform": "linear", "factor": 0.5}}, "leaders": [{"h": 0, "dx": 0.13, "dz": 0.5, "av": 0.12, "lag": true}, {"h": 3.1415927, "dx": 0.8, "dz": 0.5, "av": 0.12, "lag": true}], "branch": {"widthLoss": 0.055, "branchStart": {"avg": 99, "var": 0}}}`
- shore young: `{"S": 0.65, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.3, "var": 0.02}, "branchQuantity": {"avg": 5, "var": 0}, "branchSpacing": {"avg": 0.4, "var": 0.03}, "branchWidthMultiplier": {"avg": 0.324, "var": 0.09}, "branchVerticalAngle": {"avg": 1.3, "var": 0.25}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 2, "var": 0}, "branchWidthMultiplier": {"avg": 0.4, "var": 0.12}, "branchSpacing": {"avg": 0.4, "var": 0.03}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`
- shore mature: `{"S": 0.9, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.27, "var": 0.02}, "branchQuantity": {"avg": 6, "var": 0}, "branchSpacing": {"avg": 0.38, "var": 0.03}, "branchWidthMultiplier": {"avg": 0.281, "var": 0.078}, "branchVerticalAngle": {"avg": 1.3, "var": 0.25}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 3, "var": 0}, "branchWidthMultiplier": {"avg": 0.34, "var": 0.03}, "branchSpacing": {"avg": 0.38, "var": 0.03}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`
- shore old: `{"S": 1.1, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.27, "var": 0.02}, "branchQuantity": {"avg": 6, "var": 0}, "branchSpacing": {"avg": 0.34, "var": 0.03}, "branchWidthMultiplier": {"avg": 0.23, "var": 0.05}, "branchVerticalAngle": {"avg": 1.3, "var": 0.25}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 3, "var": 0}, "branchWidthMultiplier": {"avg": 0.3, "var": 0.03}, "branchSpacing": {"avg": 0.34, "var": 0.03}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`
- gray young and mature: unchanged.

**b20 scenario.** Same as b19 (every pose flown twice).


## b20 verdict (run 17020: gray 4.5 accepted, shore 4.25) and batch 25

Gray pine is accepted at 4.5. Its files are unchanged from batch 24 and stay that way.

**Shore tufts (batch 25).** In b20 the tufts read as stacked hedge slabs.
- Fewer branches per tier: trunk 0 has 3-4 (was 6; young 3, was 5; old 4, was 6), and trunk 1 has 2 (was 3). The tiers sit a little closer together (spacing 0.26-0.3).
- Each branch's width varies ±40 % (was ±30 %), so the spokes have different lengths. The rim is notched, and single tips stick out.
- Branches rise 0.85-1.45 rad, uniform, from level to upturned and never hanging, so the rim tips sit at different heights.
- Mature only: trunk 1 stops branching near the top (branchQuantityEvolve linearnullify, factor -40, maxvalue 2), so the crown tapers.

| Measure (offline, 24 grows) | Batch 24 | Batch 25 | Vanilla mountain pine |
|---|---|---|---|
| Mature footprint, top 5 rows (blocks) | 1.8 / 3.6 / 5.6 / 5.3 / 9.1 | 1.0 / 1.4 / 4.4 / 5.5 / 7.1 | 1.0 / 1.2 / 2.7 / 4.5 / 7.2 |
| Mature branchy-leaf share | 0.37 | 0.45 | 0.30 |

- Leaf blocks per tree are about 15 % fewer.
- Checks: 0 floaters (200 grows each), 0 end grain, 0 edge-only logs, 0 shelves, bare trunk 17-33 %.

Parameters (vp2.py):
- shore young: `{"S": 0.65, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.3, "var": 0.02}, "branchQuantity": {"avg": 3, "var": 0}, "branchSpacing": {"avg": 0.3, "var": 0.04}, "branchWidthMultiplier": {"avg": 0.324, "var": 0.13}, "branchVerticalAngle": {"avg": 1.15, "var": 0.3}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 2, "var": 0}, "branchWidthMultiplier": {"avg": 0.4, "var": 0.12}, "branchSpacing": {"avg": 0.3, "var": 0.04}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}, "branchVerticalAngle": {"avg": 1.15, "var": 0.3}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`
- shore mature: `{"S": 0.9, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.27, "var": 0.02}, "branchQuantity": {"avg": 3.5, "var": 0}, "branchSpacing": {"avg": 0.28, "var": 0.04}, "branchWidthMultiplier": {"avg": 0.281, "var": 0.112}, "branchVerticalAngle": {"avg": 1.15, "var": 0.3}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 24.8, "var": 0}, "branchWidthMultiplier": {"avg": 0.34, "var": 0.03}, "branchSpacing": {"avg": 0.28, "var": 0.04}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}, "branchQuantityEvolve": {"transform": "linearnullify", "factor": -40, "maxvalue": 2}, "branchVerticalAngle": {"avg": 1.15, "var": 0.3}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`
- shore old: `{"S": 1.1, "trunk": {"widthloss": 0.08, "angleVert": {"avg": 0, "var": 0}, "branchStart": {"dist": "gaussian", "avg": 0.27, "var": 0.02}, "branchQuantity": {"avg": 4, "var": 0}, "branchSpacing": {"avg": 0.26, "var": 0.04}, "branchWidthMultiplier": {"avg": 0.23, "var": 0.065}, "branchVerticalAngle": {"avg": 1.15, "var": 0.3}, "branchHorizontalAngle": {"avg": 0, "var": 3.1415}}, "leaders": [{"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0}, {"h": 0, "dx": 0.5, "dz": 0.5, "av": 0.0, "o": {"branchQuantity": {"avg": 2, "var": 0}, "branchWidthMultiplier": {"avg": 0.3, "var": 0.03}, "branchSpacing": {"avg": 0.26, "var": 0.04}, "branchHorizontalAngle": {"avg": 0, "var": 0.8}, "angleHori": {"avg": 0, "var": 3.1416}, "branchVerticalAngle": {"avg": 1.15, "var": 0.3}}}], "branch": {"widthLoss": 0.045, "gravityDrag": 0.0, "branchStart": {"avg": 99, "var": 0}}}`

**b21 scenario.** Shore only: the b20 shore section unchanged, with vanilla mountain pine at the right end of the lineup.
