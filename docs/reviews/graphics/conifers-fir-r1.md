# Graphics push r1: conifers-fir family

Family: douglasfir, grandfir, noblefir, pacificsilverfir, redfir, whitefir, subalpinefir, engelmannspruce, sitkaspruce,
mountainhemlock, westernhemlock, subalpinelarch, westernlarch (bark, log end, debarked, planks, leaves and season maps,
crowns per size class, snags, saplings). Workflow: [WORKFLOW.md](WORKFLOW.md).

## Final (round closed after request 4497)

The coordinator accepted every line at 4.5. Shots are under `reference/photos/graphics/conifers-fir/` (untracked).

| Line | Grade | Last word | What carried it to 4.5 |
|---|---|---|---|
| Douglas-fir | 4.5 | 54310 (old growth); snag 33361, 60999 | Clear lower bole and a ragged, flat-topped old crown; the snag a 2x2 pole with a ragged break, bare top over bark |
| Grand fir | 4.5 | 35023 | Warm grey-brown bark with reddish cracks; tiers framed close up |
| Noble fir | 4.5 | 54310 | Stiff level tiers, blue; bark out of lavender; told apart from silver fir |
| Pacific silver fir | 4.5 | 54310 | Pale cool silver bark with lichen; denser, darker crown top than noble fir |
| Red fir | 4.5 | r1 batches 3-4 | Narrow symmetrical spire; planks a light reddish brown of their own |
| White fir | 4.5 | r1 batches 3-4 | Darker ash-grey corky bark; crown broader at the base |
| Subalpine fir | 4.5 | r1 batches 3-4 | Narrow spire; flecked, blistered bark; snag no longer a totem |
| Engelmann spruce | 4.5 | r1 batches 3-4 | Stiff narrow spire against vanilla fir; bark out of pink-lavender |
| Sitka spruce | 4.5 | crown r1; snag 33361 | Open drooping tiers; the snag a clean 2x2 pole, no stubs near the top |
| Mountain hemlock | 4.5 | 33361 | Tiered ragged spire with drooping skirts and a nodding leader (NodLeader) |
| Western hemlock | 4.5 | 54310 | Drooping leader (NodLeader post-pass) |
| Western larch | 4.5 | July 20024; October and snag earlier | Light yellow-green summer, gold October (larchgold) |
| Subalpine larch, mature | 4.5 | 571 | Open clumps with the trunk showing, soft light yellow-green, foot clear |
| Subalpine larch, old | 4.5 | 4497 | Crown wraps the trunk from about a third up; dead spike top on most trees of 15 m or more |
| Conifer snags (SplinterTop, every conifer wood) | 4.5 | ponderosa 60999; redwood 54861; Sitka, Douglas 33361 / 60999 | Upright pieces only at the top; bark off from the top down; two or three stub runs on their own sides, or none; no flare beside a 1-wide foot; a wide top ends raggedly |

No floating leaves: 0 in every species, sapling to snag (24 grows per generator). Colour maps: 14 of 14 custom slots in
use. needlescool is this family's one new map; larchgold is shared by both larches.

## Sheets (untracked, reference/photos/graphics/conifers-fir/r1/)

| Sheet | Before | After |
|---|---|---|
| Wood + leaf texture grid (vanilla pine, larch, redwood on top; 2 x 2 tiles) | `before/textures.png` | `after/textures.png` |
| Per species: lineup young/mature/old + vanilla fir or larch, iso, photos | `before/<id>.png` | `after/<id>.png` |
| Larches through the year (apr, jul, oct, jan) | `before/_<id>-seasons.png` | `after/_<id>-seasons.png` |
| Contact sheets of the lineups | `before/contact-lineups-a.png`, `-b.png` | `after/contact-changed.png` |
| Snags beside vanilla deadkapok; saplings beside vanilla pine | `before/snags.png`, `saplings.png` | `after/snags.png`, `saplings.png` |

Made with a scratch script around shaperender.py (sheet.py was not in yet when the baseline was made). Photos: the four
species without any (pacificsilverfir, redfir, whitefir, subalpinelarch) now have them in reference/photos/<id>/ (iNaturalist
research-grade observations, SOURCES.md beside them; Wikimedia had answered 429). Checked after batch 2: red fir's blue spire on
a clean reddish furrowed bole, silver fir's dark narrow spire on a smooth grey lichened bole, white fir's broad pale cone and
dark furrowed old bark all agree with the renders; subalpine larch's photos (gnarly, sparse, leaning, gold) are what batch 2
aimed at. In-game scenario: `tools/clientrig/scenarios/graphics-conifers-fir.yaml` (wood wall of
all 13 beside vanilla pine and larch at noon and dusk; lineups of the reshaped crowns beside vanilla fir/larch; larches in July
and October).

## Self-scores (1-5), weakest first, before -> after offline

Lines: Sil(houette), Pal(ette), Val(ue/contrast), Pix(el style), Det(ail/identity), Mod(el craft), Ctx (in context, offline
guess until the rig run). Animation does not apply.

| Species | Sil | Pal | Val | Pix | Det | Mod | Ctx | Evidence (one line per weak point) |
|---|---|---|---|---|---|---|---|---|
| subalpinelarch | 2 -> 4 | 2 -> 4 | 3 -> 4 | 3 | 3 -> 4 | 3 -> 4 | 2 -> 3.5 | Was a dense lime blob with a flat slab limb (summer tint #9bbe3f, brighter than any vanilla summer map); now a sparse, conical, gappy crown (3 limbs a whorl, wide spacing, no 2 x 2 bole on a 14 m tree), summer #76982c. Leaf sprites still clumpy at 32 px (Pix 3). |
| westernlarch | 4 | 2 -> 4 | 3 -> 4 | 3 | 4 | 4 | 3 -> 4 | Same map: July lime-yellow popped beside vanilla; now light yellow-green inside vanilla's summer band, gold October kept (vanilla larchtint is as bright). Bark a touch less hot (#69301f -> #66382a). Leaf small textures clumpy (Pix 3). |
| subalpinefir | 3 -> 4 | 4 | 3 -> 4 | 3 -> 4 | 3 -> 4 | 3 -> 4 | 3 -> 4 | Was a column with a flat top and the pale trunk showing up the crown; now a narrow spire (limbs shrink to the top, thinner log core). Bark was the flattest of the family (vd 23.5: std 22, loc 12); now vanilla's flecks, resin-blister dashes, vd 12.7. |
| pacificsilverfir | 4 | 3 -> 4 | 3 -> 4 | 4 | 3 -> 4 | 4 | 3 -> 4 | Bark was one of three near-identical pale greys (grand, white, silver at value 116-141, paler than every vanilla bark but birch); now the palest, cool silver with chalky lichen blotches, the other two moved apart. |
| whitefir | 4 | 3 -> 4 | 3 -> 4 | 4 | 3 -> 4 | 4 | 3 -> 4 | Bark now a darker cool ash-grey with deep corky furrows (value 130 -> ~102); planks' board gaps as dark as vanilla's (planks2 vd 19.7 -> under 17.7). |
| grandfir | 4 | 3 -> 4 | 4 | 4 | 3 -> 4 | 4 | 3.5 -> 4 | Bark warm grey-brown with reddish inner bark in the cracks (was pale ash-grey); crown unchanged (narrow cone, r3 review's "too like hemlock" still open). |
| engelmannspruce | 3 -> 4 | 4 | 4 | 4 | 3.5 | 4 | 3.5 | Crown was a broad stepped pyramid; now narrower with a spire top. Still close to mountain hemlock in colour and form at distance (both blue-grey cones). |
| mountainhemlock | 3.5 -> 4 | 4 | 3 -> 4 | 3.5 | 3.5 | 4 | 3.5 | Crown narrowed with a cleaner top, limbs droop more. Bark lifted out of near-black (p98 106 -> 150). Leaves-large vd 25.4 -> 22: shadows lifted to vanilla pine's spread; the rest is the blue cast (see notes). |
| sitkaspruce | 4.5 | 4 | 3.5 -> 4 | 4 | 4 | 4 | 4 | Best crown of the family (open, drooping tiers). Leaves-large vd 25.5 -> 22 after the tone fit. |
| redfir | 4 | 4 | 4 | 4 | 3.5 -> 4 | 4 | 4 | Planks were noble fir's colour; now a light reddish brown of their own. Narrow symmetrical spire reads right. |
| noblefir | 4.5 | 4 | 4 | 4 | 4 | 4 | 4 | Good since the photo r3 round (stiff level tiers, blue). Planks' gaps darkened. |
| douglasfir | 4 | 4 | 3.5 -> 4 | 4 | 4 | 4 | 4 | Bark flecks brighter (vd 21.9 -> 20.1); still the darkest, most saturated bark, which is the species. |
| westernhemlock | 4 | 4 | 4 | 4 | 4 | 4 | 4 | Untouched apart from the shared leaf tone fit. |

Snags (douglasfir, grandfir, noblefir, sitkaspruce, westernhemlock, westernlarch, subalpinefir, engelmannspruce,
mountainhemlock): 3.5 everywhere, the flat break top is the open item from style-snags-r1. Saplings use vanilla's pine/larch
sapling shapes with our leaves: 4.

## Changes (generators only; outputs regenerated)

- `tools/assets/colormaps/larchgold.json` (both larches only): summer keys pulled into vanilla's summer band (jul #9cc040 ->
  #76982c; apr/may/aug/sep scaled to match), October gold kept; map rewritten with make_colormap.py.
- `tools/assets/species/_form_table.py`, family rows only: subalpinelarch sparse conical crown (W 4/7/11 -> 3/5/8, 3 limbs a
  whorl, spacing 0.09-0.12, no 2 x 2 bole); subalpinefir spire (limb width falls to the top, bwe -0.15, smax 0.8);
  engelmannspruce and mountainhemlock narrower spires (bwe -0.1, smax 0.85-0.9, hemlock droop 0.16). Treegens, saplings and
  the three affected snags regenerated (make_snags' write_snag per species, so no other species' snag was touched).
- `tools/assets/species/_woodstyle.py`, appended block for family ids only: grand/white/silver fir barks split apart, western
  larch bark mean, subalpine fir flecks and blister dashes, Douglas-fir flecks, mountain hemlock lifted, darker board gaps
  (seamk 0.56) for the pale fir and spruce planks, red fir plank colour.
- `tools/assets/species/_leafstyle.py`: new opt-in `tone` option in texture() (mean and std per size; default None, so every
  other species is byte-identical: checked by rewriting redcedar, ponderosapine, bigleafmaple and jeffreypine, no diff), set
  for the 13 family species to vanilla pine's light spread (large 131/28, small 120/37), quant 2.

Shared-helper checks: `_woodstyle.py redcedar alaskacedar jeffreypine` and `_leafstyle.py redcedar ponderosapine bigleafmaple
--write` leave those files unchanged. validate.py OK.

## Notes on the vd numbers

Every family texture is inside every vanilla band, so vd here is only the 30 % "distance from vanilla's median" part. For
leaves that median is mostly broadleaf, and vanilla's leaves are pure grey, so a conifer with a faint blue cast (Sitka,
mountain hemlock, noble, red, Engelmann) maxes the saturation term whatever else is done; the cast carries Sitka's blue (it
has no blue season map), so it stays. Family worst after the round: bark 20.5 (douglasfir, its dark red identity), leaves 24
(blue-cast smalls), planks 18.5, treetrunk 20.3.

## Batch 2 (after the coordinator's offline verdict: westernlarch 4, subalpinefir 4, engelmannspruce 3.5, mountainhemlock 3, subalpinelarch 3)

Sheets: `reference/photos/graphics/conifers-fir/r1/after2/` (same layout; `contact-batch2.png` for the changed crowns).

- **subalpinelarch** (3 -> 4 offline): tier regularity broken: uneven whorl spacing (spv), per-limb length jitter (new opt-in
  `bwmv` in `_form_treegen.py`, with no width evolve so each limb draws its own), 2-3 limbs a whorl, a leaning trunk
  (lean 0.14-0.16 rad), a thinner log core. A forked second stem was tried and dropped: vanilla's TreeGen grows a leaning
  stem from the ground, which left floating log runs. Leaves of both larches: one rosette per short stub, more of them,
  placed where they overlap least, so the textures are an even scatter instead of clumps with holes.
- **mountainhemlock** (3 -> 4) vs **engelmannspruce** (3.5 -> 4): hemlock narrower (W 4/6/9), denser whorls, pendulous limbs
  (drag 0.26) and a nodding leader (new opt-in `nod` in `_form_treegen.py`: a quadratic angleVertEvolve on the trunk, so it
  bends over in its top quarter by 2-3 blocks); Engelmann a stiff narrow spire on a straight leader (drag 0.03, W 5/8/10).
  Colour: one new season map shared by the two, `needlescool` (needlesblue pulled a fifth of the way to vanilla
  seasonalNeedles, value x0.95), replacing their use of needlesblue; no baked leaf cast; hemlock's leaves darker (tone
  116/106), Engelmann's lighter (140/130), so hemlock reads dark blue-green and Engelmann light blue-grey. A first try with
  two maps broke the shader's 40-map budget (validate.py); the pack now uses 14 of its 14 slots.
- **grandfir** (crown): flat, level tiers with sky between (whorls every 2.4-2.8 blocks, 6 limbs, no droop, limb angle
  spread 0.12).
- **quadtop** (the pine agent's option) on every old tree of the family with a 2 x 2 bole (Douglas-fir, grand, noble, Pacific
  silver, white and red fir, Sitka, western hemlock, western larch), at the crown base: the dark leaf sleeve below the
  crowns (seen on old Douglas-fir and western larch) is gone. Their snags regenerated (their 2 x 2 base now reaches about a
  third of the snag, as the live tree's does).
- **Snag tops**: jagged and splintered. TreeGen alone cannot do it: splinter trunks bending out near the break were tried in
  make_snags.py, but the break height is random per tree while the bend is not, so 10-40 % of snags grew a long twin column.
  So a post-pass in the base mod, `DeadWood.SplinterTop` (src/Worldgen/DeadWood.cs): after a snag grows, find the trunk's top,
  half the time knock off the last block, then stand a shard of the same log (3-4 blocks from one below the break) beside it
  and sometimes a shorter shard opposite; shards only go into air and rest against the trunk. Called by dead wood's worldgen
  and by /rwtree grow, lineup and the zoo (TreeRoster, generators ending in -snag). Builds (dotnet build to a scratch folder).

Scores after batch 2 (offline): subalpinelarch 3.5-4, mountainhemlock 4, engelmannspruce 4, grandfir 4 (crown 4), snags 4
(top) / 3.5 (to be seen in game). The rig scenario now also has Douglas-fir, western hemlock and Sitka lineups (sleeve check)
and six snags grown with /rwtree grow. Commit 367c429.

### In game (request 21694, batch 2 built; `reference/photos/graphics/conifers-fir/r1-game/<run>/`, sheet.jpg)

248 of 249 steps passed; the one failure is vanilla's own startup warning (RebuildLandClaimPartitions); no server or client
error lines, no missing blocks or generators.

- Wood wall (01-04): all 13 read as vanilla logs beside pine and larch, at noon and dusk; bark hues spread (grand fir
  grey-brown, white fir dark grey, silver fir pale lichened, larch red-brown, hemlock dark plum); log ends and planks in the
  vanilla band. 4.
- Mountain hemlock vs Engelmann (08, 09): now apart at a glance: hemlock a dark, dense, narrow column; Engelmann a lighter
  blue-grey spire, broader at the base. Both blues sit beside vanilla fir without looking dyed. The hemlock's nodding tip is
  too small to read at lineup distance (it shows in the offline renders). 4 each.
- Grand fir (10): level tiers with sky between, rounded top; the old 65 m tree has no leaf sleeve (quadtop). 4.
- Douglas-fir, western hemlock, Sitka (13-15): no dark sleeve under the crowns on the old 2x2 boles (quadtop works in game). 4.
- Larches in October (11, 12): the larchgold map turns both the same gold as vanilla larch beside them; subalpine larch
  sparse and leaning, western larch a tall open spire. 4.
- Snags (lineups 06-10, close-ups 16-21): bleached mixed bark and wood boles with stub limbs, like vanilla dead wood; the
  splintered tops (a shard beside the broken top) show in the lineups. The close-ups stood 12 m from 25-30 m snags, so
  their tops were out of frame; 05 (July subalpine larch) caught the lineup before it was drawn.
- Retake queued (only 05 and the six snags, grown 30 m away, camera pitched 18): request
  20261213-011347-35023-graphics-conifers-fir-retake -> `reference/photos/graphics/conifers-fir/r1-game2/`.

## Batch 3 (coordinator's verdict on 21694: 4s accepted, bar 4.5 on every line)

Sheets: `reference/photos/graphics/conifers-fir/r1/after3/` (same layout as after/ and after2/).

- Framing: the lineups were shot from the lineup's own spot, trees about 15 % of the frame. Now each species gets a wide shot
  and two close ones of two trees each (young + mature, then old + snag or vanilla), with the camera 0.9 x the subject's
  height away at fov 70 and pitched to its middle (the subject is about 70 % of the frame height). Noble, Pacific silver, red
  and white fir get lineups too (they had none in game), 55 shots in all. The scenario is generated: a scratch script
  rewrites the lineup part of graphics-conifers-fir.yaml from a table of species, heights and lineup distances.
- Snags: the stubs read as crosses (flat, all round, two at one height, on the block grid; 18, 20, 21 like telegraph poles).
  make_snags.py has a new opt-in stub style, `conifer-sparse` (other species' snags are byte-identical), for this family's
  13: about half the stub blocks (mean 3 a snag, against 6-8; about a third of snags are bare poles), one stub at most per
  whorl (no pairs), angled 20-45 degrees down, all within +-50 degrees of the trunk's own heading (drawn per tree, so each
  snag has its stubs on one side), lengths far more uneven (many die at once or stay one block). The jagged tops
  (SplinterTop) are unchanged.
- Bark hue: four barks had blue at or above green and read lavender beside vanilla's browns and greys: noble fir (hue 287),
  Sitka (322), mountain hemlock (355), Engelmann (5). Same luma, the hue moved to warm grey or grey-brown (now 30, 28, 20,
  23): noble fir warm grey with its reddish flakes, Sitka dark grey-brown, mountain hemlock dark reddish brown, Engelmann light
  russet grey. Stylecheck: all in band, vd 9.4-16.6. Pacific silver fir and subalpine fir already measured warm (hue 40 and
  30, blue under green), so they were left as they are.
- Mountain hemlock: the leader nods harder (quadratic nod 0.46 -> 0.8 on the old size, 0.7 mature, 0.85 young: the top now
  hooks over by about 0.6 rad) and the limb tips turn down along their length (`tip` 0.45-0.5 on top of the drag), so the
  crown edge and skirt hang. A nod of 0.9 or more breaks the crown fit (the bent leader alone makes the crown wide and the
  fit strips the limbs), so 0.8 is the ceiling with vanilla's transforms.

### What moves each species from 4 to 4.5 (done this batch: marked done)

| Species | To 4.5 |
|---|---|
| mountainhemlock | Nodding top and hanging limb tips that read at a distance (done); bark out of plum (done). Next: check the nod reads in the close shot. |
| engelmannspruce | Bark out of pink-lavender (done). Next: in game, the stiff spire against vanilla fir in the close shots; leaves-large vd 22 (blue cast). |
| noblefir | Bark out of lavender (done). Close shots of the stiff level tiers (done: new lineup). |
| sitkaspruce | Bark out of purple (done). Leaves-large vd 22: the blue cast against a broadleaf-grey median; the crown is already 4.5. |
| subalpinefir | Snag no longer a totem (done). Next: the narrow spire close up; the planks (pale yellow) are the lightest of the family, check them on the wall. |
| grandfir | Tiers need judging close up (done: framing). Next, if they read flat: more sky between tiers on the old size. |
| douglasfir | Snag stubs (done). Next: old growth has a clear lower bole and an irregular, flat-topped crown; ours stays a clean cone. |
| westernhemlock | The drooping leader is its signature and we have none. Vanilla's quadratic nod on a 62 m trunk is a 12-block lean, not a nod (0.6 barely shows, 0.9 breaks the fit), so it needs a post-pass that bends the top 3-4 blocks of the leader (like SplinterTop): next batch if wanted. |
| westernlarch | Snag stubs (done). Next: the October gold close up; the planks' orange is the hottest of the family. |
| subalpinelarch | Close shots of the irregular crown (done: framing). Next: the leaf sprites at 32 px (Pix 3.5). |
| pacificsilverfir, redfir, whitefir | In-game close shots (done: new lineups; they had none). From the photos: silver fir's crown denser and darker at the top, red fir's limbs shorter and more level, white fir's crown broader at the base. These species have no snag (no roster size class); adding one is a worldgen change, so it is left to the coordinator. |

### In game (request 35023 ran the batch-3 scenario; `reference/photos/graphics/conifers-fir/r1-game2/<run>/`, sheet.jpg)

397 of 398 steps passed; the one failure is vanilla's RebuildLandClaimPartitions startup line (now marked `known:` on step 8,
as zoo.yaml does). No mod errors.

- Wood wall (01-04): the lavender is gone; every bark reads brown or neutral grey beside vanilla pine and larch (noble fir
  warm grey, Sitka dark grey-brown, mountain hemlock dark brown, Engelmann light russet). Wall 4.5.
- Framing (05-19 a/b/c): two trees fill the close shots; the wide shots keep the context. Up close the trees lean outward
  a little (fov 70 pitched up 20 degrees), which is perspective, not the trees.
- Mountain hemlock (09c): the nod reads from the close shot and the wide one, the top hooks over, the skirt hangs. A touch
  strong on the old tree (the upper third curves, not only the tip); 0.7 if it reads as a bent tower in the forest. 4.5.
- Grand fir (10b): flat level tiers with sky between them, read clearly at this size. 4.5.
- Noble, Pacific silver, red, white fir (11-14, first time in game): narrow spires beside vanilla fir; red fir's reddish
  bole and white fir's broader base show; noble and silver fir are close at a distance (both dark blue-green spires). 4 each,
  silver fir vs noble fir the open item.
- Subalpine larch (18c, October): a sparse, ragged gold crown beside vanilla larch's round gold blob, the irregular whorls
  read. The July lineup (05) missed again: it grew before the shot (chat), but it was the run's first big edit and the client
  had not redrawn it after 9 s; the first group now settles 25 s.
- Snags: in the lineups (06c-19c) the stubs are fewer and one-sided, but the last stub just under the break plus the
  SplinterTop shard still made a cross or a crank at the top (09c hemlock, 11c noble, 17c Sitka: a telegraph pole from afar).
  SplinterTop now first strips the stubs of the top four blocks (sideways ns/we logs joined to the column, within three blocks,
  removed whole so nothing floats; a trunk is never ns/we). The separate snag close-ups (20-25) grew 30 blocks ahead into the
  forest and show only leaves; they now grow one at a time on the cleared lineup site. Base mod builds (0 errors).
- Retake for those two (July larch, six snags; 9 shots): request 20261213-025652-54310-graphics-conifers-fir-b3b -> `reference/photos/graphics/conifers-fir/r1-game3/`.

## Batch 4 (coordinator on 35023: wall and grand fir 4.5 accepted; hemlock 4, a swan neck; stubs read as hooks)

- Hemlock leaders: vanilla's quadratic nod bends the whole upper third (09c: a question mark), and no vanilla transform is
  sharper. New C# step `DeadWood.NodLeader`, opt-in per species (`DeadWood.NoddingLeaders`: mountain and western hemlock):
  after the tree grows it finds the top of the leader (up the log column, then the leaves above it), removes the last two
  blocks and turns the leader over 1-2 blocks to the side with the tip hanging a block down; leaves only go into air. Called
  in worldgen right after the tree grows (VegetationPlacement: ClassTree now leaves the species it picked for the thread; the
  bend draws from its own position-seeded random so the chunk's other draws are unchanged) and by /rwtree grow and lineup
  (TreeRoster). Mountain hemlock's vanilla nod is down to 0.4 on every size (a slight lean only); the hanging limb tips stay.
  Western hemlock gets the bend with no vanilla nod.
- Snag stubs: vanilla starts a stub as wide as the trunk where it sprouts, so low stubs ran 3-6 blocks and stepped down or
  sideways on the block grid, often with an upright block on the end (hooks on a pole); no generator setting keeps them at 1-2
  blocks. `SplinterTop` (every snag passes through it: worldgen, /rwtree, the zoo) now trims them (`TrimStubs`): each stub on
  the top four blocks goes (batch 3's crank fix), every other stub keeps one straight, level run of 1-2 blocks straight out of
  the side it left from, laid along its run (we/ns), the rest of it removed whole.
- Douglas-fir old growth: limbs start at 45 % of the height (was 30 %), three a whorl and far apart (spacing 2.4), more
  droop, and (the pine agent's flat-top recipe) a high trunk dieAt (0.2) with the limb share growing up the stem (0.8): a long
  clear bole under a ragged, rounded-off crown with a few heavy limbs showing wood. A high dieAt alone leaves a bare pole above
  the crown (vanilla hands the trunk's dieAt down to its limbs); a negative width evolve strips the crown.
- Noble vs Pacific silver fir: noble a narrower column (crown 8/11/15 m, was 11/16/21) of short upturned limbs (angle 1.3,
  tips turning up, no droop, little taper) with lighter needles; silver fir pendant lower limbs (droop 0.24, tips turning down)
  and darker, higher-contrast needles (leaf tone 112 against noble's 140). Leaves stylecheck vd 16-22.
- In game: folded into request 54310 (its scenario swapped for the full 55-shot one before it ran: lineups of both hemlocks,
  Douglas-fir, noble and silver fir, the snags close up on the cleared site, the first lineup settling 25 s)
  -> `reference/photos/graphics/conifers-fir/r1-game3/`.

### In game (request 54310, batch 4; `reference/photos/graphics/conifers-fir/r1-game3/<run>/`, sheet.jpg)

391 steps passed, 0 failed (the vanilla startup line counted as known). No mod errors.

- Snags (20-25 close up on the cleared site, and in every lineup): plain poles, a jagged shard top, a few short level stubs;
  no hooks, no crosses, no telegraph poles. 4.5.
- Douglas-fir old growth (15c): a long clear bole under a ragged, rounded-off crown with heavy limbs showing wood; reads as
  old growth beside the young and mature cones. 4.5.
- Noble vs Pacific silver fir (11, 12): noble a narrow, light blue column of short upturned limbs; silver fir a darker green,
  fuller spire with its lower limbs hanging. Apart at a glance now. 4.5 each.
- Mountain hemlock (09): the old tree's tip hooks over and the trunk below it is straight (4.5 there), but the mature tree
  was still a swan neck: its top 5-6 m is a single thin leader column (the limb share shrank to nothing up the stem) which
  the remaining vanilla nod (0.4) curved, with the hook as a knob on top. Fixed after the run: no vanilla nod at all (the
  C# step does the tip), the limb share grows a little up the stem (bwe 0.1: the top is a narrow spire, not a bare neck),
  and the hook reaches one block on trees under 20 m. Western hemlock (16c): the tip nod is small but there at 65 m. 4 until
  the retake.
- July subalpine larch (05): missed a third time, even with 25 s: the first visit to the lineup site draws stale (the lineup
  grew where the later ones do, but the frame shows the uncleared forest). The scenario now visits once first (lineup, wait,
  leave), then shoots.
- Retake (hemlocks and the July larch): request below.

### Batch 5: snag tops (after the coordinator's look at 09c and 15c)

Accepted at 4.5 from 54310: Douglas-fir old growth, noble vs silver fir, the snag stubs in general, the western hemlock nod.
Not accepted: the snag tops. 09c's mountain hemlock snag ended in a cross (a block sticking out sideways near the top
and an offset block beside the top), 15c's Douglas snag in a staircase of offset blocks.

The cause: vanilla's TreeGen lays every log upright (`TreeGenBranch.getBlockId` returns `logBlockId`, the `-ud` block,
whatever the direction), so TrimStubs, which found stubs by their ns/we logs, never fired in game (the offline port
orients logs by direction, which hid it). The top stubs survived, and the trunk walk, which stepped sideways onto any log
above, climbed onto them, so the "top" was a stub and the shard went beside that.

`src/Worldgen/DeadWood.cs` SplinterTop now works on the shape alone:
- The trunk goes straight up from the base (with the +x/+z columns of a 2x2 trunk). It steps a block sideways only where
  the block beside has a log above it as well, so a one-block stub end is never taken for the trunk.
- Every other log joined to the trunk is a stub. It is removed whole; below the top four blocks one straight, level run of
  one or two logs, laid along the run, takes its place. Lying logs and logs farther out than 6 blocks (another tree's, a
  fallen log) are left alone.
- A wide trunk breaks a block or two above where it stops being wide, if that is at least 55 % of the way up. The last of
  it then stands up from one side of the break (Douglas-fir: thick to the break, not a pole on a pedestal).
- Above the trunk, only upright pieces on the trunk's own column: half the time the last block breaks off, half the time
  the top block is bare (the species' debarked log), and seven times in ten a thin splinter (the species' fence post, one
  or two high) stands on it. Nothing is placed offset at the top.

Offline: `reference/photos/graphics/conifers-fir/r1/after3/snag-tops-b5.png` (port of the new code on all-upright logs, 7
species x 3 seeds: every top a plain column, stubs level runs well below it). Across 426 stubs, none were left as
foreign. Three snag close-ups (mountain hemlock, Douglas-fir, western hemlock; at pitch 18 and at 38 for the top) were added
to request 7033 before it started.

### In game (request 7033, batch 4b + 5; `reference/photos/graphics/conifers-fir/r1-game4/<run>/`, sheet.jpg)

91 steps passed, 0 failed (the vanilla startup line counted as known).

- Snag tops (09c, 16c in the lineups; 31-33 close up): every top is upright. 09c's mountain hemlock snag is a plain
  leaning pole whose top block is bare wood, with no cross. 32b's Douglas snag is thick to its break, 33b's western hemlock
  a pole, and none has a staircase or an offset block. But the wide (Douglas) break ended almost level: the 50 % "last
  block breaks away" step levelled the tallest piece with the others. The thin splinter post is too small to read past
  ~30 m, but it does no harm. 4.5 for "no cross or staircase"; the Douglas break was made ragged after the run (below).
  The close-ups were grown 30 ahead, right in front of the lineup's old tree, so they read against its crown. The next
  ones are grown 12 ahead, where the top stands against the sky.
- Mature mountain hemlock (09b): no swan neck any more (straight, the tip hooks over), but it reads as a bottle: a broad
  lower crown with shoulders, then a bare 1-wide column of leaves for the top 5-6 m. Offline the same shape is there (the
  leader's last blocks carry no limbs). Fixed after the run: the young and mature trees' limb share grows up the stem
  (bwe 0.5, it was 0.1), so the crown narrows 5 → 3 → 1 as a cone with only a 3-block tip (two of which NodLeader turns
  over). The old tree (4.5, unchanged) keeps 0.1. 4 until the retake.
- July subalpine larch (05): my earlier "stale first lineup" was wrong. The lineup did grow (05b: the young and mature
  trees 14 blocks off, 22 apart, exactly where the reply puts them). In July green against the forest backdrop they read
  as leafy bushes, the old tree (05c) as a dense, irregular broad crown beside vanilla's much larger larch. The warm-up
  visit is harmless and stays. Grade 4 (bushy and broadleaf-like in summer); the October gold (18) is unaffected.

Batch 5b (after 7033): the wide break keeps its tallest piece (no break-away step there), and the other columns of a
wide trunk each end zero to two blocks lower, so a Douglas break is a ragged set of upright columns. Offline:
`reference/photos/graphics/conifers-fir/r1/after3/snag-tops-b5b.png` (the top 8 m of 24 snags, front and side).

### Batch 6: subalpine larch (coordinator: every asset to 4.5)

The verdict on 7033: snag tops accepted; the hemlock cone and the ragged Douglas break accepted pending the retake. Subalpine larch
in July read as bright lime leafy bushes (05b). A real one in summer is a sparse, open, irregular cone of soft blue-green tufts,
with crooked limbs showing through.
- Form (`_form_table.py`): taller (7 / 13 / 16 m, it was 5 / 9 / 14), and an open cone with a leader and sky between the whorls:
  four limbs a whorl, a whorl every 1-1.7 m. The limb share grows up the stem (bwe 0.45), so the top tapers instead of a
  bare leader on a bushy base. A thicker stem (smin), so the lower limbs start as logs and branchy wood inside the crown.
  The old tree is one-sided (hvar 1.8) and leans more.
- Dead spike (`src/Worldgen/DeadWood.cs` DeadSpike, opt-in per species; `AfterGrowth` now runs a species' steps after growth
  in worldgen and in /rwtree): six in ten trees 15 blocks tall or more end in 2-3 blocks of vanilla's aged debarked log, the
  leaves beside them gone.
- Leaves (`_leafstyle.py`): fewer tufts (10 sprays, clumps of 2-3; cover 0.34-0.42, it was 0.46-0.54), darker greys
  (large 110, small 100) and a faint cool cast. stylecheck vd about 22.
- Colour (`tools/assets/colormaps/larchgold.json`, shared with western larch: the map budget is full):
  - summer a little darker and less lime, with its blue raised to the photos' share (jul #76982c to #668642, aug #7c922c to
    #6e8640)
  - October a little brighter and yellower (#ecb82a to #f4c628), so subalpine larch's darker greys still read gold
  - Offline, subalpine larch in July is a soft blue-green just under vanilla larch's value, and in October an ochre gold,
    a little darker than vanilla's.
  - Western larch in July is now a softer yellow-green (closer to its photos, #8FB04F); it stays the lightest conifer.
- Offline: `reference/photos/graphics/conifers-fir/r1/after3/subalpinelarch-b6-{jul,oct}.png` (treerender lineup beside
  vanilla larch).
- Scenario: subalpine larch heights updated; the warm-up visit dropped (it rested on my wrong diagnosis); the snag close-ups
  are grown 12 ahead, with a second shot of the top.

### In game (request 20024, batch 6; `reference/photos/graphics/conifers-fir/r1-game5/<run>/`) and batch 6b

Verdict on 20024:
- Western larch July (shared map) accepted. Snags good. The Sitka snag (22) still showed two stubs stacked near the top: the
  run built before f355e3b.
- Mature mountain hemlock 4: the outline is a cone now, but it rendered as a solid dark obelisk of square block faces with
  no layering.
- Subalpine larch: colour right (July soft blue-green, October gold), but the old tree's leaning trunk was a staircase of
  offset blocks. The density should stay vanilla larch's (don't thin toward the offline render); what sets it apart is a
  narrower, ragged, irregular cone, the dead spike, and a trunk without steps.

f355e3b (all conifer woods): SplinterTop already ran for every wood. Pine snags' T and cross shapes were a whorl's stubs side
by side. Now a conifer snag keeps one stub a level, levels two or more apart, 3-6, none in the top fifth. The trunk
footprint takes every log beside the base (redwood's flare columns). Offline:
`reference/photos/graphics/conifers-fir/r1/after3/snag-conifers-b6b.png`.

Batch 6b:
- Mountain hemlock young and mature: whorls of eight limbs every 1.3-2 m, drooping harder at the tips (drag 0.3-0.36,
  tip 0.5-0.6). They stack as tiers with ragged drooping skirts and short gaps; dense, but layered. The old tree is
  unchanged.
- Subalpine larch: back to vanilla larch's density (four limbs a whorl every 1-1.7 m). It is a narrow cone (3 / 6 / 7 m
  wide beside vanilla's 10), ragged (limb angles scattered, a little one-sided), with almost no lean (0.02-0.03, it was up
  to 0.16) so the trunk does not step.

### In game (request 33361, batch 6b; `reference/photos/graphics/conifers-fir/r1-game6/<run>/`, sheet.jpg)

85 steps passed, 0 failed.
- Snags with f355e3b: the Sitka (22) and Douglas-fir (20) snags are clean upright 2x2 poles, ending raggedly, with no
  stubs near the top. The ponderosa snag (27) had two stubs on neighbouring levels on one side, an F: a run went in at its
  stub's first block, which can sit a level above or below where the stub leaves the trunk. Fixed after the run (runs are
  level with the trunk cell, so the two-level spacing holds).
- Subalpine larch: July (05) and October (18c) a narrow, ragged, tall cone of vanilla density beside vanilla's broad round
  larch. The colour holds (soft blue-green, gold). The old trunk tilts in 18c from perspective (close camera pitched up,
  tree at the frame edge; its lean is 0.03), with no staircase. No dead spike on this seed (six in ten trees of 15 m or
  more get one).
- Mature mountain hemlock (09b): a ragged spire with drooping skirts low down and some layering. It is still a dense dark
  tree, as in life.

Verdict on 33361: mature mountain hemlock accepted at 4.5 (dense, ragged edges, tip bend right). Sitka spruce and Douglas-fir
snags accepted at 4.5. Subalpine larch in July is 4: in 05b the trees read as dark spruce or juniper bushes, darker and bluer
than everything round them, where a summer subalpine larch is a soft, light blue-green, lighter than spruce or fir. The
right-hand (mature) tree showed a tilted second trunk, and the lineup stood inside dense forest.

Batch 6c:
- Leaves: greys 16 % lighter (large 128, small 116) and the cast evened out (1.02, 1.0, 1.06: red and blue a little up),
  towards grey-green. Tinted mean in July: luma 59 (it was about 50; vanilla larch 50). October gold, lighter with it, is
  now luma 98 (vanilla larch 99.5).
- Form: limbs from 15 % of the height and thinner at the trunk (bwm 0.36-0.4), so none starts as a log: offline, no log
  off the trunk column on mature or old (the "tilted trunk" was a low thick limb). Lean 0.01-0.02.
- Scenario: the July subalpine larch lineup moved to the open Alsea field (44.3815 -123.5955), as the broadleaf r3
  scenario does, so its silhouette stands clear.

ebc561a (from the pine agent's run 39313): a redwood snag's 2x2 bole runs to the break, so its top was a flat, sawn-looking
cut (the wide-break raggedness only fired where the trunk narrows below the top). A conifer trunk still wide at its top now
ends its other columns one to three blocks lower, the main column standing up from one side; broadleaf unchanged. The
cedar snags (incense cedar, Port Orford, western redcedar) showed one stub a level, no T or F.

### In game (request 41137, batch 6c; `reference/photos/graphics/conifers-fir/r1-game7/<run>/`, sheet.jpg)

53 steps passed, 0 failed.
- Subalpine larch, July, on the Alsea field (05): lighter, a soft green near the field's broadleaf trees and a little
  darker and bluer than vanilla's larch, as wanted. The "tilted 2x2 trunk" is the lens: the closer shots put each tree at
  the frame's edge, at fov 70, pitched up 16-19 degrees, so the trunk leans towards the middle and two faces of the
  1-block trunk show side by side. Vanilla's TreeGen lays one block a step on a one-trunk tree, so it cannot be 2x2.
  Batch 6d shoots each tree centred.
- Snags: grown at the forest site, which no lineup had cleared in this retake, so they stand in dense forest. The
  ponderosa snag (27) still reads as an F, but the levels are right: the two runs are two levels apart (with 67c1b93 the
  bark run dropped a level). Both run out of the same side, one above the other with one level between, and that is the
  F. 8eaf508: a conifer snag never lays two runs out of the same side within four levels; broadleaf unchanged.
- Batch 6d: larches centred one at a time (young, mature, old, vanilla). Snags (ponderosa, Sitka, Douglas-fir) grown on
  the field. A redwood snag 30 ahead (whole, then its top at fov 25) shows ebc561a's wide-top break.

### In game (request 54861, batch 6d; `reference/photos/graphics/conifers-fir/r1-game8/<run>/`, sheet.jpg)

72 steps passed, 0 failed.
- Subalpine larch, July, each tree centred (05b-d): the trunk is one straight, upright block column, so the tilt in 6b/6c
  was the lens. Mature and old are narrow, ragged, one-sided cones in soft green, a shade bluer than the field's
  broadleaf trees and lighter than spruce and fir. The young tree is a small dense bush. Vanilla's broad round larch is
  in 05e.
- Ponderosa snag (27): one level run halfway up, a plain pole, a splinter on top; no F (8eaf508).
- Sitka (22) and Douglas-fir (20) snags: on the open field, unchanged (2x2 poles, ragged ends).
- Redwood snag (28, 27 m): the 2x2 bole's columns end at different heights, the main column a block above the rest, and
  the top is bare debarked wood. There is no flat sawn cut (ebc561a).

Verdict on 54861: redwood snag accepted at 4.5 (staggered 2x2 top). Sitka and Douglas-fir snags still 4.5. Ponderosa snag 4:
barked top, a grey band, then bark again (a striped pole); a lone level stub halfway up (a gallows arm); one flare log
beside the base (a lopsided foot). July subalpine larch 4: a dense, dark blue-green column, the spruce's value, where it
should be soft, light yellow-green, sparse and open; a bush at its foot. Floating leaf clumps in 05c (x780,y330 and x680,y440).

Batch 7 (6997a25e) and 7b (97805b19):
- Conifer snags (SplinterTop): bark comes off from the top down. The top 30-45 % is vanilla's aged debarked log, with a
  ragged edge (each block a level either way), bark below, and up to two bare patches low down; the generator's
  scattered debarked logs in the bark zone go back to bark. Runs: two or three, each out of its own side, the lowest one
  block long, or none (never a lone arm). Flare logs beside a foot that is 1 wide from its fifth block up go. Broadleaf
  snags unchanged.
- Subalpine larch: leaf texture sparser (cover 0.30-0.36, the least validate allows), lighter greys, a warm cast
  (1.07, 1.03, 0.93). Limbs from 22 % on mature and old, so the foot stands clear. 7b: three limbs a whorl, whorls 2 m
  apart, and larchgold's summer a little yellower (jul #6c8a38). The larches use larchgold, not needlescool. No new map.
- The floating clumps in 05c belong to a background broadleaf tree in the park, not to a lineup tree or any fir-family
  species. They sit where `/rwtree lineup` clears a square of side 22 round each sapling (TreeRoster.Clear), which cuts
  through trees on its edge.

### In game (request 60999, batch 7; `reference/photos/graphics/conifers-fir/r1-game9/<run>/`, sheet.jpg)

72 steps passed, 0 failed.
- Snags: every conifer snag now has a bare top over bark, with a ragged edge. Ponderosa (27): a clean pole with no stubs
  (fewer than two sides free) and no flare. Douglas-fir (20) shows a bare patch low down. Sitka (22) and redwood (28) have
  bare tops.
- Subalpine larch: foot clear, lighter (crown luma 59-63, it was 52-57; vanilla larch 42) and a little yellower, but
  still dense. Hence batch 7b, a larch-only retake (request 571).

Verdict on 60999: ponderosa snag accepted at 4.5 (27a); Douglas-fir still 4.5 with the new bark order. The floating clumps are
a lineup-tool artifact and stay.

### In game (request 571, batch 7b, larch only; `reference/photos/graphics/conifers-fir/r1-game10/<run>/`)

34 steps passed, 0 failed. Mature (05c): the upper crown is in clumps with sky between them, the trunk shows to mid-height,
and the crown is lighter and yellower (crown luma 72, 67 in game 9; vanilla larch 42; blue 0.50 of green, it was 0.56).
Old (05d): much as in game 9 (luma 64): a long bare bole under a one-sided crown, still fairly full. In game the crown
reads denser than offline: vanilla's leaf blocks overlap from every side.

Verdict on 571: mature July subalpine larch accepted at 4.5. The old tree was 4: a bare bole with the whole crown behind and to
one side. Batch 7c (960b9b6e, old only): limbs all round (no hvar), whorls 2.4 m apart, longer low limbs (bwm 0.5) from 30 %.

Floating-leaf sweep (coordinator, after the pine agent's find): treepreview, 24 grows per generator (sizes 0.85-1.15), counting
leaves not joined to a log through leaves (26-neighbour). All 13 species, sapling to snag, came out at 0. A DeadSpike
simulation on 24 old and mature subalpine larch grows also gave 0. Nothing changed.

### In game (request 4497, batch 7c, old larch only; `reference/photos/graphics/conifers-fir/r1-game11/<run>/`)

21 steps passed, 0 failed. Old (05d): the crown now wraps the trunk on both sides from about a third of the way up, an
irregular open cone with a short log limb showing, the trunk visible through the lower crown. It reads as a whole tree.

## Open, next

Nothing open: the old July subalpine larch was accepted at 4.5 on 4497, which closes the family (see Final, above).
Colour maps: 14 of 14 custom slots used. needlesblue is still used by other species, so it cannot be retired.
