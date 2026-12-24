# Gameplay

Decided 2026-12-05 (docs/PLAN.md, "Gameplay over accuracy"): **vanilla parity**. A Real World player finds what a vanilla
player finds, about as easily, everywhere; real data decides the look. An audit of vanilla's progression, done before
the checklist below, found the resources that real land makes scarce; the rest of this file is what was changed for them.

## Surface resources

What a player picks up off the ground: loose stones and flint, sticks, reeds, wild crops, clay, shells and driftwood, and
two Oregon wild foods. All of it is in `src/Worldgen/SurfaceResources.cs` and every domain's `worldgen/rw-surfacepatches/`
(Real World's `assets/realworld/worldgen/rw-surfacepatches/pickup.json`: sticks, driftwood and shells; Real World Asset Pack's
`realworldassets/assets/realworldassets/worldgen/rw-surfacepatches/wildfood.json`: camas and wapato),
and runs in Real World worlds only (vanilla worlds never load the patch folder, and every hook is switched off outside a
Real World world).

**Patches near roads and ruins (audit item 1).** Vanilla's `GenVegetationAndPatches.genPatches` hands `BlockPatch.Generate`
its placement check the wrong way round, so in a chunk that any patch modifier flags with `PreventPlacementBroadlyAt`, a
patch placed blocks only where placement was forbidden. Our road and ruin passes flag every chunk they touch, which wiped
out stones, flint, crops, reeds and flowers in towns and along roads, the default spawn included. In Real World worlds
`genPatches` is replaced by a port of it (same random sequence) that checks every patch block the right way round, always,
and keeps patches off ruin walls (a block either side of the outline). Inside a ruin, vanilla's grass and loose stones grow
on the grassed floor (not on the floor slab, rubble or walls), and not within a block of the ruins' loot spots
(`RealWorldSystem.RuinLoot`, which places its vessels and chests after the vegetation pass). The road and ruin passes still
answer `PreventPlacementBroadlyAt`: vanilla keeps trees and shrubs off roads only in such chunks.

**Repeatable patch maps.** Vanilla seeds each patch density map from its code's `string.GetHashCode()`, which .NET
randomises per process: the same world seed gets different patch maps (and, through the forest floor, different trees) after
every server start. Real World rebuilds the maps with the same parameters and a non-randomised hash
(`SurfaceResources.StablePatchMaps`), so a seed's patches are the same on every start. Other vanilla worldgen randomness that
is not tied to the seed (ruin schematics, hot springs, alluvial deposits) is left as vanilla has it, so two worlds of one seed
still differ in detail.

**Loose stones and flint (item 2).** Vanilla's own stone patches (the stone is the rock under the spot, a fifth of them
flint), with two changes:
- they are placed after our understory, so ferns and berry bushes no longer overwrite them (a loose stone or stick is
  replaceable 6500, our plants 3000 to 6000); the same goes for sticks, shells and driftwood;
- vanilla's height limits are read as heights above sea level in a 256-block vanilla world. Vanilla's mountain stones and
  boulders start about 105 to 117 blocks above the sea; read as a share of our 1,500-block world they started at y 1114,
  which no ground reaches. So Coast Range ridges get vanilla's mountain stones.
- where the soil is deeper than the 4 blocks vanilla looks down for rock, the column's top rock is used.
- the two everywhere patches' chance is ×1.6 (`SurfaceResources.LowlandStoneBoost`): our understory is several times denser
  than vanilla's, and the forest floor's plants, placed with each tree after the stones, take the place of stones they land
  on. Without it a lowland chunk held about 6 stones, with it 8 to 10 plus 2 to 4 flint, about vanilla's 9.5 and 2.5.

**Wild crops and flax (item 4).** Vanilla's wild crops stop at forest density 0.5 to 0.65; our forest map is vanilla's noise
squeezed into 0.67 to 1.0. The limit is read in the squeezed scale (0.5 becomes 0.83), so crops grow where vanilla's would:
the open half of the forest, valley classes and clearings.

**Cattails, tule and reeds (item 7).** Vanilla's water plants (and its shells and driftwood) need their random patch spot to
be water itself; vanilla's ponds are gone and our streams are narrow, so they almost never fired. Their spot is now moved
onto the chunk's shore with a chance of 5 × shore columns / 1024 (a creek across a chunk is hit about as often as a vanilla
lake filling a third of one). In wet vegetation classes (wet meadow, tidal marsh, wooded swamp, bottomland, riparian, wet
alder) reeds also grow away from open water. Tule is at 0.4 of vanilla's chance (`TuleShare`): with shore spots it was
thick along every river. Vanilla's ponds stay out (the real lakes come from the data). Rope comes from cattail tops and wild
vines in vanilla; tule gives no rope.

**Wild vines.** Back on, as vanilla has them: vanilla's chance from rain and warmth (none under rain 0.5, a little in the
11 °C coast climate, more where it is warm), and vanilla's vine blocks given to our tree generators (they named none). They
had been switched off on 2026-12-04 as "a warm-climate liana, not an Oregon plant"; vanilla parity overrides that.

**Clay (item 11).** Vanilla's forest floor replaces any soil-type top block under a new tree, clay deposits included. With
forest nearly everywhere that hid almost all clay one block down. The forest floor now leaves raw clay and peat alone.
Vanilla's blue clay lies at or below sea level (beaches, lake beds, low banks), which our real terrain barely has; a chunk
with a river or lake shore gets a small blue clay disc on its bank with chance 0.04 (`BlueClayChance`, about vanilla's
0.004 discs per chunk over all land). Vanilla puts no extra flint on gravel (its flint is a fifth of loose stones and the
flint deposits), so none is added.

**Per-plant parity** (the user's choice, 2026-12-06): a thing that grows on a plant or tree comes at vanilla's rate per
plant or tree; there is more of it a km2 only because Oregon is forest nearly everywhere.
- **Berry bushes.** The understory thickets (salal, huckleberry, salmonberry, thimbleberry, blackberry, Oregon grape) stay
  as dense as they are, about 30,000 bushes a km2, but only 0.09 of them bear fruit (`WildBushes.FruitingShare`), about
  vanilla's forest rate: vanilla's berry patches give a temperate forest about 3 fruiting bushes a chunk (2,800 a km2;
  blueberry, blackberry and wild strawberry, `blockpatches/berrybush.json` times the patch multiplier 2.5, half lost to
  rock, water and other plants). The rest are vanilla's barren wild bush: leafy, no berries shown, none picked; they stay in leaf
  (`WildBushes.LeafOnly`), where vanilla's would go on to a "ripe" that can be picked for nothing. The state
  is fixed when worldgen places the bush (`src/Worldgen/WildBushes.cs`) and kept for good, as vanilla keeps a wild bush's.
  The other vanilla bush patches stay as vanilla has them (`UnderstoryPass.ReplacedVanilla` drops only the blueberry,
  blackberry and raspberry patches, which our thickets stand in for): red, black and white currant (stand-ins for the
  native red-flowering, stink and golden currants), wild strawberry and cranberry, each with vanilla's own temperature,
  rain, forest and height limits. Dropping all `fruitingbush-` patches had made these fruits unobtainable in Real World
  worlds (audit 2026-12-12; checked by integration rule I8). Cloudberry and beautyberry are not West Coast plants and are
  dropped (`AbsentVanilla`; table in docs/VEGETATION.md, "Vanilla's own patches").
  At about ten times vanilla's bushes a chunk, two vanilla habits of wild bushes became hangs, so Real World changes them
  for its own bushes only (Harmony ids `realworld.bushes` and `realworld.bushes.client`, Real World worlds only):
  - After a time jump (the menu's month, `/time setmonth`, a long sleep) vanilla replays each bush every 3 to 4 game
    hours since it last ran and sends a chunk redraw for almost every step, one packet each. After a 99-day jump at view
    distance 768 that stopped the server for 155 s. Now one update sends one change, with a redraw only when what the bush
    shows changed, and a bush catches up at most 2 game days if barren, 2 months if fruiting (the older part of the
    replay is overwritten by the year's cycle anyway). The same jump now costs about 8 s of slow ticks, as in vanilla.
  - On the client, vanilla rebuilds a wild bush's mesh, and redraws its chunk, for every update packet even when nothing
    shown changed. About 3 game hours into a session that re-meshed 250 to 360 chunks every 5 s, for minutes at a time.
    Now the mesh is rebuilt only when the bush's growth state or wild state changed.
- **Resin logs.** Vanilla's chance is per trunk log (otherLogChance 0.01) and vanilla's pines and firs have about 6 trunk
  log blocks, so about 0.06 resin logs a tree; ours have 10 to 60. Each of our trees gets `otherBlockChance` = vanilla's
  trunk length / its own, both estimated the same way from the tree generators (`SurfaceResources.ResinChance`), so the
  same 0.06 a tree.
- **Wild hives.** Vanilla's hive patch is per chunk; our crowns give it far more places to hang (6.9 times vanilla's hives
  per tree column in the checklist), so its chance here is 0.2 of vanilla's (`HiveShare`).

**Oregon touches** (`rw-surfacepatches/pickup.json` in Real World, `wildfood.json` in Real World Asset Pack; vanilla blocks where vanilla has them):
- driftwood and loose shells on sea beaches (vanilla's are for fresh-water shores only, and stay there);
- more loose sticks under the forest, about 3 times vanilla's a km2, placed on the ground after the trees and their
  forest-floor plants (`afterTrees`), which otherwise take their place;
- camas (an existing flower, now also in open woods and meadows) gives camas bulbs; wapato, a new marsh plant on river and
  lake shores, gives wapato tubers. Both are cooked like vanilla's cattail root (`realworldassets:wildroot-<camas|wapato>-<raw|cooked>`).

`/rwveg stats` ends with the surface counters (water patch spots moved to a shore, reed spots on wet ground, clay blocks kept
clear of the forest floor). The in-game check is `tools/clientrig/scenarios/surface-progression.yaml`, counted with the
audit's scripts.

**Measured** (2026-12-05, one seed, 128 × 128 block boxes of 16 chunks; before = the audit's run, after = this change):

| Box | Loose stones | Flint | Sticks | Cattail / tule | Wild crops (flax) | Clay columns with clay on top | Road chunks with no plants |
|---|---|---|---|---|---|---|---|
| default spawn (town, river) | 8 → 124 | 35 → 62 | 3 → 20 | 0 / 0 → 65 / 330 | 0 → 74 (18) | 83 of 587 → 739 of 750 | 12 of 12 → 1 of 12 |
| Alsea town | 0 → 67 | 22 → 60 | 7 → 10 | 0 → 6 | 2 (2) → 71 (45) | 0 of 15 → 24 of 24 | 10 of 12 → 0 of 15 |
| Willamette, railway | 0 → 144 | 26 → 62 | 6 → 31 | 0 / 0 → 49 / 289 | 0 → 49 (35) | 0 of 538 → 690 of 690 | 3 of 5 → 0 of 5 |
| Alsea valley floor | 83 → 148 | 51 → 50 | 15 → 23 | 13 / 0 → 152 / 600 | 0 → 24 (10) | 6 of 658 → 828 of 872 | none |
| Willamette valley floor | 47 → 162 | 23 → 37 | 4 → 31 | 0 → 0 | 15 → 103 (18) | no clay | none |
| 0.6 km NE of spawn (144 m) | 96 → 485 | 46 → 150 | 6 → 24 | 0 → 0 | 2 → 72 (29) | 4 of 343 → 377 of 382 | none |
| Coast Range ridge (new) | 475 | 144 | 15 | 0 | 59 (32) | 285 of 285 | none |
| Marys Peak shoulder (new) | 511 | 115 | 22 | 0 | 4 | 55 of 55 | none |
| Waldport beach (new) | 175 | 60 | 0 | 0 | 71 (18) | 12 of 581 | none |

The flint column includes flint deposit hints (most of the "before" flint). Ground more than about 117 blocks above the sea
(the NE box and the ridges) gets vanilla's mountain stones and boulders (about 200 boulders a box). The beach box held 8
driftwood and 6 shells. Patches stay off road surfaces (no patch item on a road block in any box); the loose stones on
concrete inside the Alsea ruins are the ruins' own rubble.

A second run (same boxes, after sticks after trees, vines, tule at 0.4, blue clay and ruin interiors): sticks 53 to 93 a
box (3 to 6 a chunk, from 10 to 31 a box); tule 1219 → 531 over the three river boxes, cattails 266 → 354; wild vines on
133 tree generators, 1300 to 4300 vine blocks a forest box (23 at the beach); 4 blue clay discs among the generated chunks
(347 blue clay blocks in the beach box). Stones, flint and crops stayed at the first run's levels.

## Ores and minerals

Audit items 8, 9, 10, 14 and 15. Code: `src/Worldgen/OreDepth.cs`, `OreConfig.cs`, `OreSurvey.cs` and
`assets/realworld/config/ores.json`; Real World worlds only (every patch is applied in `StartPre` only when Real World is on,
and taken off in `Dispose`).

**Why ores were wrong.** Vanilla places ore discs at a share of a height: `disc-followsurface` at `yPosRel` × the local
ground height, `disc-followsealevel` at `yPosRel` × sea level, `disc-anywhere` at `yPosRel` × world height, and scales tries
with world height (×5.9 for our 1,504 blocks). Our sea level is y 110 (vanilla's config said 648 when the deposits were
loaded) and real ground runs from 0 to 1,250 m above it. So ores sat under the lowlands only, far below reach under hills;
sea-level deposits (coal, sulfur, saltpeter) were tied to the wrong sea; `maxYRoughness` (999) dropped every disc whose centre
was above y 999 (no copper or tin on Marys Peak); rock strata were thickened ×5.9, so a valley column was 140 blocks of
sandstone with no granite-hosted tin or bismuth in reach.

**The rule: a virtual vanilla column.** Every column is treated as a vanilla column (sea 110, ground at most 15 above it,
a vanilla spawn's lowland) lifted with the real ground: `VanillaTop = min(ground, sea + 15)`, `Offset = ground - VanillaTop`. Deposits are generated
as vanilla would in that column and moved up by `Offset`, so each ore lies at its vanilla depth below the local surface on a
ridge, a peak or a valley floor. Hooks (Harmony, in `OreDepth.cs`):
- `GenDeposits.initAssets`: deposits are set up with vanilla's 256-high world and sea, not the 1,504-high one (tries not
  scaled, `maxYRoughness` off for moved generators), plus our extra deposits and fallback hosts (below). The prospecting
  pick's own copy goes through the same path, so its readings match.
- disc generators' y (`followsurface`, `followsealevel`, `anywhere`): `+ Offset`. Surface hints use the moved depth, so hint
  rates are vanilla's.
- `GenRockStrataNew`: the strata use vanilla's 256-block thicknesses and amplitudes in the virtual column, so sedimentary rock
  is a vanilla-thin top layer over granite and the other province rocks. This is the only change to rock layering (TerrainPass
  is untouched). Visible effect: valley cliffs and quarries show granite, basalt or andesite 20 to 30 blocks down.
- underground structures (translocators, underground ruins, vugs, cave lakes): placed at vanilla's depth band below the local
  ground.
- deep drifters and other depth-tiered spawns: `OnTrySpawnEntity` reads the spawn's depth in the virtual column, so deep and
  tainted drifters appear at vanilla's depth below the ground, not only near y 0.
- saltpeter: the deposit is moved like the others; `SaltpeterGuard` tests vanilla's y window (16 to 70) against the vanilla
  column's y (`OreDepthSystem.VanillaY`), so saltpeter coats caves at vanilla depth under hills and lowlands alike. Its tries
  are vanilla's, as the caves are ("Heights" below). Worlds made before 2026-12-18 keep vanilla's ×height/256 tries: their
  caves start anywhere up to the top of the world, so a 1,504-block world has a sixth of the cave air in the window, and six
  times the discs coat as many cave walls as in a vanilla column.
- climate height limits (`minY`, `maxY` of a deposit's climate): a share of the height between the sea and the world's top, so
  halite's 1.1 meant 15 m over the sea in vanilla and 140 to 450 m here, changing with the area a world covers. New worlds read
  it as vanilla's 15 blocks in the vanilla column, whose ground is never higher: halite's salt beds now lie in any dry, hot,
  flat desert floor whatever its height.
- Not moved: `followsurfacebelow` and alluvial deposits (clay, peat, soil, alum, surface halite) already follow the ground;
  they only lose vanilla's ×height/256 tries, so clay and peat are as common per chunk as in a vanilla world.

**Fallback hosts.** Vanilla ties each ore to host rocks. Oregon's ground is mostly vanilla's sandstone, shale, claystone,
basalt and andesite, where vanilla has no tin and no malachite. `ores.json` adds hosts (copied from a vanilla host rock's ore
blocks and hints, so they look vanilla), at most grade 2 (poor and medium):

| Ore | Vanilla hosts | Extra hosts |
|---|---|---|
| Cassiterite (and its surface hint), bismuthinite | granite | sedimentary rocks |
| Malachite | limestone | the 12 common rocks (vanilla's native copper hosts) |
| Hematite | granite, peridotite, limestone, phyllite | sandstone (as hematite in sandstone, a vanilla block), and as in granite: andesite, basalt, claystone, shale, chalk, chert, conglomerate, slate |
| Limonite | basalt, shale, chert | as in shale: the other 10 common rocks |
| Magnetite | andesite, claystone, chalk, conglomerate, slate | as in andesite: granite, basalt, peridotite, sandstone, shale, limestone, chert, phyllite |
| Limestone | (rock layer) | `rw-limestone`: small lenses 4 to 20 blocks down in any common rock, loose limestone hints, so lime and fluxing work everywhere |

Sphalerite, galena, quartz, gold, silver, graphite, halite, sylvite, borax, cinnabar, lignite, olivine, pentlandite and
the rest keep vanilla's hosts: with granite now in reach they turn up at vanilla-like rates. When the real-rock layer (PLAN
M5) arrives it should map Oregon rocks onto vanilla ones (Coast Range basalt and Tyee sandstone or siltstone, Cascade andesite
and basalt, Klamath peridotite, slate and granite, eastern basalt, rhyolite and tuff); the fallbacks are keyed by rock and
keep working.

**Checking.** `/rwores [chunks=2] [depth=160]` (server admins) surveys loaded chunks: rock mix, each ore's count and depth
below the ground (min, p10, median, p90), surface hints, a vanilla-model estimate and its ratio, the propick reading, and
underground structure depths. The in-game check is `tools/clientrig/scenarios/ores.yaml`. Results of 2026-12-05 (5 × 5
chunks, 160 blocks down; depths in blocks below the ground):

| Site (ground, offset) | Before | After |
|---|---|---|
| Bake centre (51 m, 20) | sandstone 98 % to 140 down; coal, copper; no tin, bismuth or malachite | sandstone top 20, then granite; native copper (5 to 130) with hints, malachite (12+), cassiterite (11), bismuthinite (22+), sphalerite, borax, quartz and gold, flint |
| Alsea valley (89 m, 58) | copper ×2 to 3 vanilla, no tin | cassiterite 39 to 83, hematite 53 to 59, native copper (4+) and malachite, galena (4 to 24) with hint, sphalerite, silver; limestone lens 13 down; propick: sphalerite ultra high, copper high |
| Coast Range ridge (211 m, 180) | tin and bismuth only 74 to 154 down | bismuthinite 21+, cassiterite 74 to 77, malachite 3+ with 24 hints, cinnabar, graphite, lignite 11 to 15, halite, sylvite, quartz and gold; limestone 7 down |
| Marys Peak (1,231 m, 1,200) | no copper or tin at all | cassiterite 6 to 117, native copper 4+ with 13 hints, galena 1 to 26 with hints, lignite, malachite, gold, silver; limestone 6 down |
| Willamette (73 m, 42) | andesite top, tin absent | granite top; bismuthinite, cassiterite 58, hematite 47 to 76, native copper, pentlandite, quartz with 46 hints; limestone 19 down |

Measured counts are 0.4 to 0.6 of the simple vanilla model everywhere after the change (the model ignores disc taper, overlap
and soil), against ×0 to ×3 before. The table was measured with the column's ground at sea + 30; with sea + 15 (run 4) ores
lie about 10 % shallower, iron is found in the valley, on Marys Peak and in the Willamette sample (hematite 38 to 44 and
magnetite 48 to 105 down in the valley, limonite 56 to 60 on the peak), translocators (gates) 32 to 117 below the ground
(mean 64) and underground ruins 7 to 117 (mean 63), within vanilla's 5 to 135. Saltpeter (with `SaltpeterGuard`): 245 blocks
55 to 81 down at the centre, 139 at 55 to 89 on the ridge, 22 at 97 to 101 in the Willamette sample, 1 in the valley
(vanilla-column y 24 to 70, inside vanilla's 16 to 70), none on open ground.

The progression checklist (`/rwprog 256 100` on Real World seeds 1001 to 1004; the full run notes are kept with the development history, not in this repository's docs), before
and after the iron hosts, the saltpeter tries and the lower column ground (blocks per km2 / nearest in m):

| Seed | Iron before | Iron after | Saltpeter before | Saltpeter after | Bismuth before | Bismuth after |
|---|---|---|---|---|---|---|
| 1001 | 0 | 15,656 / 89 (magnetite) | 859 / 144 | 10,716 / 124 | 384 / 232 | 384 / 232 |
| 1002 | 74,340 / 21 | 204,546 / 21 (all three) | 947 / 91 | 8,443 / 75 | 4,243 / 165 | 4,887 / 160 |
| 1003 | 0 | 90,007 / 134 (limonite, magnetite) | 1,350 / 219 | 3,094 / 55 | 13,956 / 84 | 15,579 / 84 |
| 1004 | 0 | 79,772 / 49 (magnetite) | 1,383 / 87 | 16,225 / 73 | 112 / 237 | 112 / 237 |
| Vanilla 2001 to 2004 (mean) | 36,200, 4 of 4, nearest 23 to 105 | | 19,000, nearest 13 to 49 | | 26,800, nearest 4 to 64 | |

Iron: 4 of 4 seeds (was 1), 2.7 times vanilla's mean volume, nearest 21 to 134 m. Saltpeter: 0.51 of vanilla (was 0.06).
Bismuth: 0.20 (was 0.17); not a host problem (seeds 1001 and 1004 hold the same few discs before and after, though every
common rock hosts it), so its ore map at those spawns.

**Still off.**
- Bituminous coal follows vanilla's regional ore maps and sedimentary hosts: none in some samples, as in vanilla. Sulfur is
  as rare as vanilla's. Bismuth is held by its ore map at some spawns (all 13 common rocks host it): 0.2 of vanilla's volume
  over four seeds, nearest 84 to 237 m.
- In worlds made before 2026-12-18 saltpeter's volume is half of vanilla's, but in fewer caves (their caves are spread over
  the full height), so the nearest is 55 to 124 m from a spawn against vanilla's 13 to 49 m.
- Flint deposits are fewer than the model (sedimentary hosts under soil); surface flint is the surface pass's job.
- At very high sites the propick reads a little low.
- These checks (2026-12-05) were made when the bake covered only 60 km around Alsea (to 1,250 m); all three states are baked now.

## Heights

Vanilla's world is 256 blocks tall with the sea at 110 and its ground within some tens of blocks of it, and many rules lean on
that: a height as a share of the world, a fixed y, a depth counted from the sea. Ours are 1,504 to 4,650 tall with real ground
up to 4,400 m above the sea. Audited 2026-12-18; what was still read the vanilla way and is corrected now:

| Rule | Vanilla's reading, and what it did here | Now |
|---|---|---|
| Caves | start between y 8 and the world's top: a sixth (1,504 tall) to a fifteenth (3,680) of vanilla's caves near the ground | start in a vanilla column lifted to the ground over them; its lava and basalt floor too |
| Stalactites, glowworms, locust nests, stones in caves | a y between 0 and the ground, and fixed limits (locusts under y 99) | the same limits in the vanilla column |
| Meteorites | none above y 250, which is nearly all land | up to the world's top |
| Tiled dungeon | 20 to 40 blocks under the sea, wherever the ground is: 630 blocks down in the Hood foothills, its stairs ending in the rock 460 below the surface | its stairs reach the surface, the halls (80 to 90 down there) lie under the lowest ground within 48 blocks |
| Halite and other deposits with a height limit | a share of the world's height | vanilla's 15 blocks in the vanilla column ("Ores and minerals") |
| Snow lying and melting | worked out at the sea and at the world's top with a straight line between: ground at 1,800 m thawed all January | at the ground's own heights |
| Temporal stability | falls with the depth under the sea: a mine under a 600 m hill was as stable as the surface | falls with the depth in the vanilla column |
| Food spoilage | the temperature at sea level | the temperature at the ground's height |
| Spawn and respawn spots | refused in the top quarter of the world | any ground |
| Clouds, lightning bolts, the aurora | at the world's top, 1,500 to 4,650: a patch of cloud straight overhead and an empty sky around it | 300 blocks over the ground where the player is, at least 450 over the sea (the rain fog's cloud base) |
| The story's Erel | appears 90 blocks over the sea, inside higher ground | 90 over its place's ground |

The first five shape the ground, so they hold for worlds made from this version on (`WorldParams.HeightRules` 1); an older world
goes on as its chunks were made. The others save nothing of their own and hold in every Real World world. Code:
`src/Worldgen/UndergroundHeights.cs`, `OreDepth.cs` (`HeightLimit`), `src/Climate/SnowHeights.cs`, `HeightReaders.cs`, `CloudHeight.cs`. Each patch
that replaces a number in the game's code counts what it found: after a game update that changes the place it logs a warning and
leaves vanilla's rule.

Share of cave air by depth below the ground, %, generated ground of 81 chunks each:

| Depth (blocks) | Vanilla world | Hood foothills before / now | Mojave before / now | Corvallis before / now |
|---|---|---|---|---|
| 0 to 100 | 0.25 to 2.36 | 0.02 to 0.07 / 0.42 to 1.45 | 0.00 to 0.09 / 0.49 to 1.14 | 0.01 to 0.12 / 0.49 to 1.22 |

**Snow that lasts** (2026-12-18, every Real World world, `SnowHeights`). Vanilla's ground remembers three layers of snow at most and
loses one in 15 hours for each degree over zero, so a Cascade pass went bare in a mild day or two. Now:
- snow thaws at a quarter of vanilla's rate, which against vanilla's snowfall is about the 4 mm of water a real snowpack loses
  in a day for each degree;
- what falls on full ground is kept as a hidden pack (up to 60 layers, summed from the year of hours the region keeps, so nothing
  new is saved), and a thaw takes that first. Three layers are still all that is seen;
- snow blocks near players, which vanilla also melts by the warmth of the moment, wait until that pack is gone.

Mean share of December to February with snow on the ground, %, over 16 game winters (four world seeds; 8 and two for the last four
places) of the worlds' own weather, worked out hour by hour; in brackets the winters with snow for at least three quarters of it:

| Place | Before | Now |
|---|---|---|
| Hood at 2,398 m | 90 (13 of 16) | 100 (16) |
| Timberline (1,808 m) | 64 (8 of 16) | 84 (12) |
| Government Camp (1,182 m) | 28 (0 of 16) | 75 (12) |
| Hood foothills (351 m) | 1 | 3 |
| Bachelor (2,508 m) | 78 (5 of 8) | 87 (6) |
| Santiam Pass (1,469 m) | 29 (0 of 8) | 74 (5) |
| Bend (1,104 m) | 2 | 11 |
| Corvallis (54 m) | 1 | 1 |

Snow stays until March or April at Government Camp and May or June at Timberline. The winters still bare on high ground are mostly
dry ones, with rain or snow in 2 to 20 % of the hours instead of some 37 %: too little fell.

Left as they are: fish and the runtime spawner read the temperature at sea level, and the densities are tuned to that (see
"Wildlife").

## Crafting

Decided 2026-12-05: vanilla parity. A vanilla player's recipes must work with Real World's trees. No vanilla tree grows in data
areas, and a wildcard in a recipe only matches its own domain (`WildcardUtil.Match`: `log-placed-*-ud` is `game:` only, so none
of our `realworldassets:log-placed-<id>-ud` fit). Recipes are global (they only add options); the blocks, worldgen and spawn changes
below only act in worlds where our trees or Real World are in play. Generators: `tools/assets/make_tree.py` (per species) and
`tools/assets/make_crafting.py` (recipes); species flags are in `tools/assets/species/<id>.json`.

| Gap | Fix |
|---|---|
| **Tannin** (weak and strong, so leather, backpacks, armour and the glider) took only vanilla oak or acacia logs | Barrel recipes (`recipes/barrel/tannin-weak.json`, `tannin-strong.json`, vanilla's ratios: 1 log and 10 L water or weak tannin, 24 h, 10 L out) for tanoak, white oak, black oak, western hemlock, red alder and Douglas-fir logs (`"tannin": true` in the spec). Vanilla has no bark recipe (its oak bark item is unused), so the log is the ingredient. |
| **Resin** (pitch glue, mechanical power, churn, fruit press) came only from vanilla pine and acacia resin logs | `realworldassets:logresin-{resin,resinharvested}-<id>-ud` for ponderosa, lodgepole, shore, sugar and western white pine, Douglas-fir, grand, noble and subalpine fir, Sitka and Engelmann spruce, and western larch (`"resin": true`; Jeffrey pine is not in the roster). Same behaviour as vanilla's: a click takes `game:resin`, the log turns back in 168 hours, breaking it drops the placed log, and the tree-felling group is the species'. Worldgen: the species' young, mature and old generators carry `otherLogBlockCode` and `otherLogChance 0.01` (vanilla fir's), and the sapling generators inherit them; worldgen scales it to vanilla's resin logs per tree ("Per-plant parity" under Surface resources). As in vanilla, trees grown from saplings never get resin logs (`otherBlockChance` 0). |
| **Wood wildcards** in vanilla's grid recipes (crude door, raft and oar, pan, club, bow stave, rough-hewn fence and gate, figurehead, log quads, sod roofing, windmill rotor, axle, gears, brake, clutch, pounder, sail, linkage) | `recipes/grid/vanillawood/`, a copy of each recipe with our domain's wildcard, the species that match vanilla's own wood limits (a bow stave: oak, maple or walnut, so our oaks, tanoak, madrone, bigleaf and vine maple and so on, by `productWood`), and the output's `{wood}` set to the species' `productWood` (the vanilla wood its boards are). Recipes with no wood in the output are one recipe for every species; the rest one per `productWood`. Support-beam recipes take our `realworldassets:supportbeam-<id>`. |
| Already covered | Planks, boards (our logs saw into vanilla boards), firewood, debarking, support beams, slabs, stairs, fences and gates, 2 x 2 redwood sections (`recipes/grid/tree/<id>.json`); every `plank-*` recipe (chests, barrels, doors, boats, tools, shovel, sieve ...) because our boards are vanilla's; sticks; charcoal pits (any combustible block, our logs have `combustibleProps`); tree seeds and saplings. |
| **Birch and other single-wood recipes** (arctic face mask: birch log; seed amulets: pine, larch, redwood, oak, maple, birch) | Copies for the matching Oregon species: aspen stands in for birch; pine seed amulets from the five pines and Douglas-fir; larch, redwood, white and black oak (acorn amulet), bigleaf maple. Vanilla's `crimsonkingmaple`, `ebony`, `kapok`, `walnut` and `purpleheart` items have no Oregon equivalent and stay vanilla-only. |
| **Maple sap, birch bark** | Not in vanilla 1.22's recipes (no sap item or recipe; the bark item `oakbark` is unused), so nothing to add. |
| **Honey and beeswax** (candles, leather, jam, mead, waxed cheese, bow, poultice) | Hanging wild hives already generated. In-log hives were skipped on our logs (BeehiveGuard avoided vanilla's crash but placed nothing): now every species has `realworldassets:wildbeehive-inlog-<id>` and `BeehiveGuard` places it where vanilla would (audit finding 16). Skeps (hives to keep) need cattail tops or papyrus: see "Surface resources" for where reeds grow. |
| **Flax, reeds, cattails** (twine, linen, baskets, rope, skeps) | Recipes take vanilla's items directly; nothing tied to a tree. Where they grow: "Surface resources" (audit findings 4 and 7). |
| **Our own plants and ground** (2026-12-18: uses like vanilla's for what was only scenery) | Rope from 6 ivy, 3 Mojave yucca or 3 agave (`recipes/grid/rope-plants.json`; vanilla's papyrus and vines make rope the same way). Dyes from wildflowers, at the ratios of vanilla's dye flowers (`recipes/barrel/dye-flowers.json`): yellow from balsamroot, goldfields, mustard, starthistle, desert marigold and mountain-heather, blue from lupine, pink from fireweed, owl's clover and sand verbena. Pumice and cinders stand in for sand in mortar (`barrel/mortar-volcanic.json`, a Roman mortar); playa clay goes into mudbrick (`grid/mudbrick-playa.json`). Two old rails and a chisel give one iron bit (base mod, `grid/rail-iron.json`). Woody shrubs give a stick now and then, the fan palm's dead fronds thatch. Food: prickly pear fruit (`itemtypes/food/pricklypear.json`), pinyon, gray pine, sugar pine and chinquapin seeds, pickleweed, oxalis; none better than vanilla's. |
| Clay forming, knapping, smithing, alloys | No input tied to a tree or plant (clay, flint, stone, metal). |
| Left alone | Vanilla's dye plants (woad, cornflower, heather, lily of the valley) and wild-crop-only cooking: plant spawning, not crafting. Cosmetic clothing that needs vanilla-only seeds (kapok, ebony, purpleheart, walnut). |

### Sheep and goats

Spawn height is a fraction of the world's height (`1 + (y - sea) / (mapSizeY - sea)`), so vanilla's bighorn (from 1.4) needs
560 m of real height and its goats (1.5 to 1.99) 700 to 1,400 m, and the wet west side blocks the rest. `realworldassets/src/Wildlife.cs`
(runtime, Real World worlds only, like the elk and fish) gives each type a band in real metres and converts it with the world's
vertical mode and size: bighorn from 300 m with rain up to 0.55 (the dry east side) and no shrub cap (sagebrush); (mouflon: shut out since 2026-12-16)
mountain goat from 1,500 m with forest up to 0.3 (the Wallowas and the high
Cascades); valais and angora goats (feral) on dry rimrock and foothills. Since 2026-12-14 the wild goats of other continents
(ibexes, markhor, takin, tur, musk ox) and the hot-climate breeds are shut out (see "Not from here" under "Wildlife"). `/rw wildlife` counts and prints the conditions. See "Wildlife" below.

### In-game check

`tools/clientrig/scenarios/crafting-progression.yaml` (handbook pages of both tannins, the resin log and the hive; a hive on
our trunk; resin counts in grown trees; mouflon counts after pregeneration). Results of 2026-12-05 (reports in the session scratchpad, `progression/crafting/run1` and `run3`): the weak and strong tannin pages list our log recipe; resin logs appear in worldgen-parameter trees (ponderosa mature 1, Douglas-fir mature 1 and old 1, Sitka old 1, grand fir old 2); an in-log hive is placed on a Douglas-fir trunk; mouflon count after pregenerating 2,401 columns: 3 at Corvallis farmland, 0 on the eastern foothills, 14 at Fern Ridge (vanilla gave none).
At that date the baked data covered only 60 km around Alsea (to 1,250 m, no east side), so bighorn and goat conditions were checked
on paper against the printed y bands, and the count is of the valley's mouflon (shut out since).

## Structures and spawn

Vanilla's story locations, trader camps and ruins, and the spawn, on real ground (progression audit items 5 and 12). All of
it runs in Real World worlds only: `src/Worldgen/StructuresSystem.cs` wires it up and adds `/rwstruct`; vanilla worlds
load none of the hooks.

**Story locations** (`src/Worldgen/StorySites.cs`). Vanilla puts surface story locations at sea level plus an offset, on
the flat land it makes for them. Real ground is hundreds of metres higher, which buried them: the village 176 m down,
Tobias 141 m, the Resonance Archives 413 m. Now vanilla's own placement is replaced, with vanilla's random draws in
vanilla's order, so the seed still decides the direction and distance. A site is then searched for around vanilla's
spot: the same anchor (the world's centre, as in vanilla, or the spawn if one is set by then; or the location it depends on) and vanilla's distance box, plus a quarter of the
typical distance as slack. Vanilla's directions come first. A flipped direction is used only when nothing fits, such as
the sea or the world's edge. A site must be inside the data, above the tide, and clear of roads, railways, town ruins,
lakes, rivers and streams. Each kind is scored on what suits it:
- the village: a valley floor, fresh water close by, and away from towns;
- Tobias: a quiet valley, with no road within about 350 m and no town within 800 m;
- the Archives: under a mountain, scored on its prominence against a 1.5 km ring, its height, and a named peak nearby.
  The entrance must be on gentle, free ground. The floor is 189 blocks below the entrance, as in vanilla's worldgen, and
  always under at least 20 blocks of rock;
- the devastation area: few buildings inside its 700 m blight;
- the treasure hunter: flat ground at least 200 m from the spawn.
Surface sites get a pad, cut and filled in the terrain pass. It is level at the footprint's median height and blends back
into real ground over a margin of 1.5 times the relief plus 6 blocks (8 to 96). Vanilla then places the schematic on the
pad, through its own "world generation height". Gentle sites are preferred: up to 24 m of relief for the village and
Tobias, 20 m for the devastation area, 16 m for the lazaret, 6 m for the treasure hunter. Where nothing gentler is free
(much of the Coast Range), a site with up to four times that relief is taken on a wider, terraced pad. Vanilla's own spot,
levelled, is the last resort. The lore items, the locator maps, Tobias's teleporter, the timeswitch and the devastation
blight all read the location vanilla stores, so they lead to the new places. The sites are saved with the world
(`realworld-storysites`), and their heights are set again on every load.

**Trader camps** (`src/Worldgen/TraderPlacement.cs`). Vanilla only places a camp where five ground samples are exactly
level, which is rare on real slopes. Now the footprint can have up to about 0.4 times its size in relief (4 to 10 blocks).
The camp is then put on a small levelled pad blended into the ground. A camp is never placed in water or on a road, a
ruin or a stream. Vanilla's chance per chunk and its 600-block spacing between camps are unchanged. Camps lean towards
roads and town edges: a spot with no road within 120 blocks and no building within 150 is kept only one time in three.

**Ruins and other surface structures.** Every vanilla structure, surface ruins and vanilla's own villages included, is
turned down where its footprint would reach the surface on a road or a building footprint, or in the sea or salt water
(vanilla seats surface ruins on the sea floor under shallow water, and puts its swamp trader camp in any shallow water:
that camp still goes to fresh lakes and marshes, never the sea or an estuary). This uses vanilla's own
`OnPreventSchematicPlaceAt` event. The ruins of real buildings (`RuinsPass`) already leave out every column under water. Vanilla's rates and its seating on the lowest ground are unchanged. Underground
structures and translocators keep the depth band from `src/Worldgen/OreDepth.cs` (see "Ores and minerals").

**Spawn** (`src/Spawn.cs`). The radius and centre settings are unchanged, and the same seed gives the same spawn. Random
spots are tried. Dry, gentle ones (slope under 0.3) are rejected if they are on a road, within 40 blocks of a building,
among 4 or more buildings within 120, within 6 blocks of water, or at a cliff (a grade over 0.6 at 20 blocks). The rest
are scored on:
- fresh water (a stream, river or fresh lake) within 150 blocks;
- trees within 60;
- flat ground within 120 blocks, where clay forms;
- open ground, with no road within 40 blocks and no building within 64, where loose stones and flint are left alone;
- the slope.
No start is above 900 m, or, in high country, more than 300 m above the ground at the centre. Dry washes are no fresh water.
The best of the first 120 scored spots wins, or the first 40 that meet every condition. This takes about 100 ms.

Only land a player can walk off counts: a spot must be on a land mass of at least 2 km² (a quarter of the world in a
very small one), so never a rock or a small island out in a lake or the sea (Wizard Island, the Phantom Ship). When the
centre is on the water and no such land is within the spawn radius (with the default radius 0, any place on a lake,
a wide river or the sea), the spawn is the nearest such land to the centre: the shore, on walkable ground (slope under
0.35) when there is any within 500 blocks of the first land met. `/rw tp` (and the menu's teleports) to a place on the
water go to the nearest land the same way, within 30 km, and say how far it was.

At the first join the spawn gets a small clearing (`src/SpawnClearing.cs`): every tree with wood within 3 blocks of it is
taken down whole (trunk, branches, the leaves nearer its wood than another tree's, and the vines, wild hives and snow on
them; roots stay), and other trees' leaves overhanging the circle are cut back.

**Testing.** `/rwstruct story` lists each site and why it was chosen (the server log has the same at world creation).
`/rwstruct view <code> [m south] [m up]` and `/rwstruct tptrader [n] [m south] [m up]` teleport you to look at a site or
camp from outside. `/rwstruct traders [r]`, `/rwstruct structures [r]` (counts, and whether surface ones sit above or
under the ground), `/rwstruct spawn` and `/rwstruct spawnpick <seed> [tp]` report the rest. The scenario is
`tools/clientrig/scenarios/structures-story.yaml`.

Results of 2026-12-05 (seed 424242, default centre; reports in the session scratchpad, `progression/structures/run3`):

| Location | Where | Why |
|---|---|---|
| treasure hunter | 0.5 km N of the spawn | flat ground at 17 m, no levelling needed |
| Resonance Archives | 5.2 km S of the spawn, 18 km SE of Alsea Bay | under a ridge at 384 m, 180 m above its surroundings; entrance on gentle ground at 376 m, floor 189 blocks below; the entrance sits flush with the ground (shot `run1/.../22-archive-entrance`) |
| lazaret | 7.8 km W of the spawn | ground at 54 m, 6 m of relief levelled |
| village | 6.4 km W of the lazaret, 8 km SE of Waldport | ground at 366 m, 38 m of relief; no gentler free site in reach, so it is on a wide terraced pad (shot `31-village-above`) |
| Tobias | 2.5 km SW of the village, a little past vanilla's range | ground at 510 m, 24 m of relief |
| devastation area | 7.7 km S of the village, 7 km E of Yachats | flat ground at 25 m; 28 buildings fall inside its blight |

Trader camps: 7 within 1.8 km of the spawn, over 2.6 km² of generated land. Vanilla's 600-block spacing allows only a few
more there. 7 of the 8 placed were on a levelled pad. Across about 1,100 structures counted within 1.8 km (traders,
surface ruins, vanilla villages), none sat above the ground or under it. Spawn picks for seeds 1 to 8 and this world's
were all good starts: fresh water at 16 to 45 blocks, trees at the spot, 45 to 100% flat ground within 120 blocks, no road
within 96 blocks, the nearest building at least 128 blocks away.

Still open:
- Worlds made before this keep their buried story locations.
- The devastation area's brown haze hides everything from outside. That is vanilla's look.
- The 100-year forest hides camps and sites at eye height; only the views from above show them.
- The clay, stone and flint conditions are proxies (flat open ground, away from roads). They are not counts.

## Fog

Vanilla's rain brings a fog that thickens with height and starts a few blocks above sea level. In a vanilla world that is a haze on
the hilltops; at 1:1 nearly all land is far above it, so every rainy day was white, whatever the distance. In Real World
worlds `src/Climate/RainFog.cs` (client only) puts that ceiling at a real cloud base (450 m over the sea, and never less than 70 to
140 m over the player), so ridges go into the cloud and the valley under them stays clear, and cuts the distance fog of rain,
overcast and haze to a light haze. Fog is left where it belongs: from before dawn until about ten (thickest and longest from
October to February), along the sea below some 400 m (most in summer and at night), and on high ground above 900 m while it
rains. The sky keeps vanilla's grey. Haze picked by hand in the weather menu is shown as it is.

`tools/clientrig/scenarios/rain-fog.yaml` photographs each case; `RainFogs` in tests/RealWorld.Tests holds the numbers.

## Saltpeter

- **Vanilla's rule.** Saltpeter is a worldgen deposit (`survival/worldgen/deposits/mineralore/saltpeter.json`, generator `disc-followsealevel`): discs of coating blocks in the air of caves at 0 to 0.8 sea levels, 7 tries a chunk. `BlockFullCoating.TryPlaceBlockForWorldGen` also only accepts y between 16/255 and 70/255 of the world's height (y 16 to 70 in a 256-block world, far under the ground and under the sea), and rejects bright sky light.
- **The bug (found 2026-12-05).** Real World worlds are 1,500 to 3,700 blocks tall, so that window slid up (94 to 413 at 1,500 blocks) and met lowland ground just above sea level. Valley floors, streets and ruin walls were coated, and the slab pass left coatings full height on slabs.
- **The rule now.** The deposit is moved into the vanilla column like every other deposit ("Ores and minerals" above), and `src/Worldgen/SaltpeterGuard.cs` (Harmony prefix, Real World worlds only) tests vanilla's window (16 to 70) against the vanilla column's y (`OreDepthSystem.VanillaY`) instead of the raw y, keeping vanilla's sky-light test. In worlds made before 2026-12-18 saltpeter keeps vanilla's ×height/256 tries, because their caves are spread over the whole height ("Heights" above); newer ones have vanilla's caves and tries. `SlabPass` drops a coating left on top of a ground column rather than lifting it onto the slab. Placing coatings by hand is untouched.
- **Check.** `tools/clientrig/scenarios/saltpeter.yaml` counts coatings around a few places with `/rw saltqa [radius]` (loaded chunks; total, in the open, what they lie on). `/rw saltguard off` restores the unguarded placement for new chunks, to compare.

## Salt from the playas

With Real World Asset Pack, the salt crust of the hot desert playas (Badwater and the Death Valley floor, Soda, Searles and
Owens Lakes) breaks into vanilla salt, 1 to 2 a block, as salt was dug from such crusts in Death Valley and Saline Valley: a
surface source of salt in the desert, besides vanilla's halite. Playa clay drops itself; nothing grows on either. See
docs/VEGETATION.md, "Playa".

## Wildlife

In Real World worlds with Flora & Fauna installed (`realworldassets/src/Wildlife.cs`, the pack's `AssetPackSystem`; Real World
alone leaves every animal as vanilla has it). In **ordinary worlds** the pack works without Real World (0.920.0-pre.1):
`realworldassets/src/Ordinary/OrdinaryFauna.cs` applies our own animals' rows (`OwnFauna`) and the pinnipeds beside vanilla's animals, each where the climate,
the cover and the height are its own, and nothing of vanilla's or of other mods' animals is changed. The rows are in real metres, and `Land.cs` puts them on an ordinary
world's heights: an ordinary world has some 146 blocks over its sea, so up to 8 m a block is a metre, and from there to 4,000 m the real metres are spread evenly over
the rest of the height (`Land.Blocks` and `Land.Metres`), so an animal of the alpine lives on an ordinary world's peaks. Birds spawn wherever the climate fits.
The rest of this section describes Real World worlds. Sheep and goats are summarised under "Crafting" above; the full table is here.

**Not from here (2026-12-14).** Every vanilla wild animal that does not live on the West Coast 100 years after people is shut
out (`Wildlife.NotFromHere`, list `FromHere`). Vanilla's own climates kept most of them away, but not where the real climate
matches theirs: the zoo's spawn check (`ZooFauna`) found Thomson's gazelles, Nubian ibex and goats able to spawn in the Mojave,
chital, fallow deer, chickens and European hares in the chaparral, and Atlantic fish on the coast. Let in: black bear, grizzly
(`bear-brown`, back 100 years on), vanilla's whitetail (as the black-tailed and mule deer), elk, moose, red fox, wolf, raccoon,
black-tailed jackrabbit, feral pig, bighorn, mountain goat, feral goats (angora, valais); coho, rainbow and
brown trout, bass, common carp, catfish, crappie, yellow perch, walleye, northern pike, American shad; pink salmon, Pacific perch,
Alaska pollock, skipjack and yellowtail. Shut out: the other deer, bears, foxes, hares, pigs and goats, gazelle, hyena, chickens (except as feral valley chickens: see "Density" below),
Atlantic and tropical sea fish (herring, mackerel, haddock, hake, bream, gurnard, grouper, snapper, barracuda, mahi-mahi,
wreckfish, Atlantic sturgeon, Bering wolffish, coelacanth), the reef fish, and the freshwater piranha, tilapia, arapaima,
sheatfish, pickerel, grass carp and European perch. Stand-ins named for another species stay out (vanilla's Atlantic herring is
not the Pacific's). The non-salmon freshwater fish keep vanilla's height (at or below the sea), so they are found only in
low-lying lakes.

**Spawn cells (2026-12-12).** Vanilla's creatures may spawn only inside the blocks their spawn conditions list, by game-domain
wildcards (`flower-*`, `fern-*`, `tallgrass-*`, `leaves-*`) that never match our plants and leaves, so nothing could spawn
where our understory stands. `Wildlife.OurPlantsAsSpawnCells` puts our families beside each such wildcard, for every creature
(flowers: our flowers, wildflowers, oxalis, pickleweed and ground cover; ferns; grass and beargrass; leaves).

Vanilla's elk and salmon never spawn in Oregon because their climate limits are colder than Oregon's (mean temperature there is
about 4-12 C): elk -14 to -2 C, freshwater salmon at most 0 C, trout at most 3 C, saltwater pink salmon at most 5 C. Wolves
already spawn and are left as they are. California's lowlands are 15-22 C (deserts more), past vanilla's deer, fox, black bear
and wild pig, so their upper limits are raised (2026-12-12); Washington's 6-11 C needs nothing new (its elk, goats and fish
fall inside the Oregon bands).

`realworldassets/src/Wildlife.cs` edits the spawn conditions of those entity types in memory, in Real World worlds only (called from
`AssetPackSystem.StartServerSide` when `RealWorldSystem.Active` says the world is a Real World one, on the `ModsAndConfigReady`
run phase). It is runtime code, not a JSON patch, because a patch
would change every world the mod is installed in. VS builds each type's `Worldgen` and `Runtime` conditions as separate objects
once the types are loaded, and `GenCreatures` (worldgen) and `ServerSystemEntitySpawner` (runtime) read them later, at world
generator init and game ready; so editing both objects (and `Climate` if present) in that phase is enough. Rarity, group sizes,
companions, light, the block they spawn in and the fish map pool are vanilla's.

| Type | Vanilla | Real World | Why |
|---|---|---|---|
| `deer-elk-*` (elk) | temp -14..-2, forest 0..0.6, minY 1.2 | temp -6..19, forest 0..1, shrubs up to 1, minY 0.9, up to 2,700 m | Roosevelt elk in coastal forest and meadow (the Olympics too), Rocky Mountain elk on eastern forest edges and grassland, tule elk on California's valley grassland (2026-12-12: up to 19 C, no forest needed). The forest cap goes (old growth is elk habitat). Vanilla's minY 1.2 is a height above sea level of a fifth of the world's height, which no Oregon lowland reaches: 0.9 matches vanilla's whitetail deer. Rain stays at 0.2 minimum. |
| `fish-freshwater-salmon-*` (coho), `fish-freshwater-trout-*` (brown, rainbow) | max temp 0 (salmon) or 3 (trout); minY 0.8 / 0.9, maxY 1.0; spawn only in `water-still-7`; 0.05 worldgen tries a chunk | max temp 15; minY 0.8, maxY 2; also in `realworld:riverwater-*`; 0.1 worldgen tries a chunk | Coho and chinook run the Alsea and the other coast rivers, rainbow and cutthroat trout are native; Oregon's rivers are 4-12 C. See "River fish" below for the other three changes. |
| `fish-saltwater-salmon-pink-*` | max temp 5 | max temp 14 | Salmon at sea off the Oregon coast (about 11 C mean). |
| `sheep-bighorn-*` | temp -10..17, rain 0.05..0.5, forest 0..0.4, shrubs 0..0.4, minY 1.4 | temp -12..27, rain 0..0.55, shrubs up to 1, 300 m up | California bighorn on the dry rimrock east of the Cascades (Hells Canyon, Steens, Owyhee, Deschutes canyon); desert bighorn on the Mojave's and Death Valley's ranges (2026-12-12). Sagebrush country is shrubby, so the shrub cap goes. |
| `deer-whitetail-*` (black-tailed and mule deer) | temp -5..15, maxY 1.4 | temp -5..22, rain from 0.12, forest and shrubs up to 1, up to 1,800 m | California's foothills and coast (15-22 C), and up the mountains: vanilla's maxY 1.4 is a few hundred metres of real height (2026-12-12). |
| `fox-red-*` | temp -15..15 | temp -15..22 | Stand-in for California's gray and kit foxes in the lowlands (rain 0.25 up still keeps it out of the deserts). |
| `bear-black-*` | temp -5..20, forest 0.5 up | temp -5..22, forest 0.3 up | Black bears in California's oak and chaparral foothills. No brown bear edit: vanilla's (-15..10 C, forest 0.2) is unchanged; the grizzly is extinct in California, which climate limits cannot express (to do). |
| `pig-eurasian-*` (feral pig) | temp 0..20, rain 0.4 up, forest or shrubs 0.4 up | temp 0..24, rain 0.2 up, forest or shrubs 0.3 up | Feral pigs in California's oak woodland and chaparral (about 400,000 today; a century on, everywhere they can feed). |
| `hare-jackblack-*` (black-tailed jackrabbit) | never spawns | temp 5..30, rain 0..0.4, forest up to 0.3, any shrubs, any height | Dry open ground: California's grassland, chaparral and desert, the sagebrush east of the Cascades. The European hare's rarity, group, light and spawn blocks (`Wildlife.Jackrabbit`). |
| `horse-*` (feral horse, mustang; our entity, 6 coats) | none | temp 4..14, rain 0.1..0.45, forest up to 0.3, any shrubs, 200 to 1,500 m (`OwnFauna`, capped by `DensityPlan.FeralMaxM`: metres, converted to the world's relative height at start) | Great Basin edge: Steens and Kiger, Modoc, a few in central Washington. Stallion with 4-10 mares and foals; rare (BLM herds are patchy). Tamed like vanilla's elk: feed a foal 12 portions (grain, vegetables, fruit mash) and it grows into a partially tamed horse, which takes a vanilla bridle and saddle and is ridden until it is saddle-broken (20 days at the sprint gait), then `tamedhorse`: comes to its owner, carries the vanilla tack and saddlebags. Health 28, trot 0.04, sprint 0.09 (elk 0.036, 0.08). Drops 18 meat, 2 large hides, fat. |
| `burro-*` (feral burro; our entity, grey and brown) | none | temp 12..28, rain up to 0.25, forest up to 0.15, -150 to 1,500 m (`OwnFauna`, capped by `DensityPlan.FeralMaxM`) | Mojave, Death Valley, Panamint and Owens valleys. Jack with 2-8 jennies and foals. Same taming path as the horse (saddle-broken in 12 days); a tamed burro is the pack animal: vanilla saddlebags (16 or 20 slots) on its rear. About 60 percent of the horse's height, health 16, sprint 0.062. Drops 11 meat, a large and a medium hide. |
| `sheep-mouflon-*` | temp 3..20, rain 0.3.., forest 0..0.5, minY 1.1, maxY 1.4 | shut out (no spawns, young included) | Feral domestic sheep do not persist on the West Coast mainland (the only lasting flocks were on predator-free islands and were removed), so it does not fit the 100-years-after setting. The entity stays for `/entity spawn` and taming; the zoo drops it because it no longer spawns. |
| `goat-mountain-*`, `goat-ibexalp-*` | temp -19..1 / -15..5, minY 1.5 / 1.4 | temp -20..8 / -15..8, forest up to 0.3, 1,500 m / 1,300 m up | Mountain goats of the Wallowas and the high Cascades, above the trees. |
| `goat-markhor-*`, `-takingold-*`, `-turdag-*`, `-valais-*`, `-angora-*` | minY 1.1..1.4 | 150..500 m up to 1,600..2,500 m, rain up to 0.5..0.6 | Feral goats on dry rimrock and open foothills. |
| `goat-ibexnub-*`, `-muskox-*`, `-nubian-*`, `-sirohi-*` | | unchanged | Their climates (hot desert, arctic) are not Oregon's; they never spawn. |
| `pinniped-harborseal-*` (new, `entities/mammal/pinniped.json`) | none (vanilla has no marine mammal) | temp 5..21, minY 0.98, maxY 1.035 in the file, which in a 1:1 world is 160 m up, so `Wildlife.cs` sets the top to 8 m of real height above the sea (sea lions had spawned by a house in the Alsea valley, 2026-12-12); in air over the sea and beaches, `saltwater-still-7`, `realworld:riverwater-*`; 0.03 tries a chunk (cow as leader), group 3 +- 3 with a bull and two pups | Harbor seals everywhere on the three coasts, bays, Puget Sound and river mouths. Bull 1.6 m, cow 1.4 m, pup 0.85 m. |
| `pinniped-californiasealion-*` | none | temp 10..21 (Oregon's coast and south; the Washington coast, 9-10 C, is out), same height band; 0.02 tries, group 6 +- 5 | Large haul-outs and rocks; the bull has the forehead crest and bites back when hit (damage 4). Bull 2.2 m, cow 1.7 m. |
| `pinniped-stellersealion-*` | none | temp 5..13.5 (northern California north), 0.012 tries, group 5 +- 4 | Pale tan, much bigger (bull 3.0 m, health 40, damage 7). |
| `pinniped-elephantseal-*` | none | temp 10..20, 0.005 tries, group 3 +- 2 | Rare beaches of Oregon and California; bull 4.5 m with the trunk nose (health 60, damage 9, knockback resistant). |

**Pinnipeds (2026-12-12).** One rig, two body plans (`tools/assets/fauna/make_pinniped.py`): the true seals (harbor, elephant) hump along on
the belly with short fore flippers, the sea lions walk on four flippers with the chest lifted. Shapes `seal`, `sealmale` (elephant bull),
`sealion`, `sealionmale` (crest, thick neck), 22-25 cuboids each, animations idle, rest, sleep, stand, walk, run, swim, swimfast, bark,
hurt, die; the species are size and skin variants (client `size`, 12 skins at 2 texels a voxel, painted from the 3D model so spots and fur
run across the cuboids). Each species has male, female and pup; pups grow in 30 days (720 h), cows spawn with the bull and two pups.
Drops are scaled from the pig and bear: red meat 3-30, a hide (small to huge), fat (blubber) 1-10. Everything is a vanilla behaviour: a
land mammal (`EntityAgent`, `LandCreature`) that floats and swims on its own physics, `wander` with `maxDistanceToSpawn` (14 blocks on
land, 28 swimming, a leash on where it spawned) so a haul-out stays a haul-out, `idle` tasks for rest, sleep, stand and bark (stopped by a
player within 8 blocks), `fleeentity` (run ashore, `swimfast` afloat via `whenSwimming`), `stayclosetoentity` (pups to the cow, cows to
the bull), `meleeattack` for the big bulls. Spawn is in "air" and sea water at the surface at the sea-level height band, so a try over
the beach hauls out and a try over the sea swims. **Not possible with vanilla tasks (small C# in the Asset Pack, `realworldassets/src/PinnipedTasks.cs`, 2026-12-12):** two AI tasks,
registered in `AssetPackSystem`. `pinnipedtosea` (priority 1.92, above vanilla's `fleeentity` 1.9): ashore, when a survival or
guest player, wolf, bear or hyena is within `seekingRange` (8 blocks; 4 for the elephant seal, 6 for the Steller), or the animal was
hurt, it runs to the nearest water within 28 blocks instead of straight away, then the swimming flee task (`swimfast`) takes over;
a stray more than `maxDistanceFromWater` (12) blocks from any water walks back to it (this is the "stay near water" rule, since the
land `wander` has no such check; the 14-block spawn leash keeps the rest). With no water in reach it does nothing, so the vanilla
flee still runs the animal away. `pinnipedhaulout` (priority 1.5): afloat with nobody within 24 blocks it swims to the nearest shore
spot (solid below, air above, water beside) within 12 blocks and stays there. The idle poses (rest, sleep, stand, bark) run only
ashore (`whenSwimming: false`). Still open: a spawn that requires a coast within 20 blocks (open-ocean tries qualify; the leash only
starts after spawning). The sounds are vanilla's closest (bear growl for sea lions and elephant seal, pig for the harbor seal, lamb
for pups).
| `coyote-*` | removed 2026-12-14 | | Our coyote was removed: Fauna of the Stone Age's Caninae brings the coyote (`caninae:caninae-canina-*-canis-latrans`), let in where ours lived (see "Animal mods" below). Without Caninae there is no coyote. |
| `cougar-*` (ours: `realworldassets:cougar-{adult,baby}-{male,female}`) | no cat | temp -2..24, rain from 0.1, forest or shrubs at least 0.3, single animals; worldgen 0.006 tries a chunk (wolf 0.07), runtime chance 0.00004 (max 2; the wolf 0.0002), a female with two kittens at about a third of that | A cat on the wolf's rig (`make_cougar.py`, `cougar_shape.py`: longer, lower body, short round head, small ears, heavy forelegs, a thick tail 0.7 of the body; the wolf animations drive it). Health 24 (male) / 20, bite 12 (wolf 8 x 1.5), drops 9 bushmeat, 2 medium hides, fat. Solitary; hunts deer, elk, sheep, goats and pigs, leaps at a player who comes within 6 blocks and otherwise slinks off; deer, goats, sheep, pigs and hares flee it like a wolf (patch `fauna-cougar-predator.json`). Sneaking players are sensed later, as with every vanilla predator; "attacks a crouching player" is not expressible in task JSON. Real World worlds only. |
| `marmot-{hoary,yellowbellied}-*` (ours: `realworldassets:marmot-<type>-{adult,baby}-{male,female}`) | no marmot | any temperature (the runtime spawner reads the sea-level climate, so the height band is the limit), forest up to 0.35, rain 0.3 to 0.9, 1,300 m up (`OwnFauna`, `DensityPlan.MarmotMinRain`); worldgen 0.07 tries a chunk, groups of 3 +- 2 (a male with females and young), runtime chance 0.0005 (max 4), `neutral` | Alpine meadows and talus: hoary in the northern and central Washington Cascades (south to Mount Rainier and Goat Rocks) and the Okanogan and Selkirk highlands, none in Oregon or California; yellow-bellied east of the crest, in the Cascades' east side, the Blue and Wallowa Mountains, the Sierra and the Great Basin ranges. The hare's rig re-proportioned (`tools/assets/fauna/make_smallrodent.py`, `smallrodent_shape.py`: stout, short legs, small round ears, a long low bushy tail; the hare's animations drive it) at 1.1 times the hare. Health 5, drops 3 red meat, a small hide, fat. Diurnal (asleep 21-5), flees from the player at 18 blocks and from every predator including the coyote and cougar; litters of 2-4. Real World worlds only. |
| `pika-{adult,baby}-{male,female}` (ours) | no pika | any temperature, rain up to 0.9, forest up to 0.6, 1,200 m up | Talus in and beside subalpine forest. The same rig, 0.42 of the hare, round ears, no tail to speak of; health 1.5, drops half a red meat; groups of 2 +- 1. Real World worlds only. |

**Density (2026-12-16).** Real World worlds are meant to hold about 1.25 times vanilla's animals per km² on typical land, with
more of the large animals and fewer of the small. `realworldassets/src/DensityPlan.cs` holds every factor in one place and applies
them in memory, in Real World worlds only, after all the spawn edits above:

- A **species factor** from its size class (small 0.58, medium 1.0, large 0.65, as tuned against the measured counts, docs/reviews/graphics/density/MEASURED.md) and, for dry-open species, a guild factor. It scales
  the worldgen tries, the runtime chance and the herd cap of every land species that can spawn: vanilla's allowed ones, ours and
  the supported mods'.
- A **habitat tier** by position, from the real climate and height: rich lowland (low, wet, mild) keeps more spawn tries,
  typical land the base amount, dry country somewhat fewer, and the high country keeps its full count with elk, deer, marmots
  and pika boosted (vanilla's exotic goats are shut out there). The decision is made once per herd, so herds are not split.
- **Ranges** for mountain goat and bighorn (their real mountains only), **feral chickens** back at a share of vanilla's density
  on mild open valley farmland only, and **caps** so a supported mod's species do not stack on ours in the same niche.
- Fish, birds, seals, whales, sea otters and sea turtles are not touched.

The numbers were set from measured densities in game (ours against vanilla, per km² by species and size class) and are tuned in
`DensityPlan.cs`.

**Game birds (2026-12-16).** Vanilla's wild chicken is nearly gone (feral chickens only on valley farmland, above), so California and mountain and Gambel's quail, sooty grouse,
greater sage-grouse, chukar, ring-necked pheasant and wild turkey (our bird entities) fill its role: their own spawn density
(about 110 per km² in their habitat), chicken-like health, and poultry and feather drops when hunted.

**Our own animals' real places** (`realworldassets/src/OwnFauna.cs`, 2026-12-15). Every animal of ours has a row of real metres, climate limits and a
real range (latitude and longitude boxes, the design of `ModFauna`'s rows), applied in memory in Real World worlds only. The entity files' own heights are
placeholders, since a relative height is different metres in each vertical mode. One `OnTrySpawnEntity` handler refuses a spawn try outside the species'
boxes and keeps every land species off the Channel Islands unless its row lists the islands it lives on. At-sea species (sea otter, whales) keep the entity's depth band.
The zoo's animals are spawned directly (`World.SpawnEntity`), never through a spawn try, so the handler never sees them. `/rw wildlife` lists each row (band, limits,
boxes, islands) and any loaded animal of ours outside its range. The temperatures of the reptiles' rows go to the worldgen only: the runtime spawner reads today's
temperature, so their entity files' activity bands (14-42 C and so on) stay.

- **Rodents.** California ground squirrel, 0-2,500 m: California west of the deserts, Oregon and south-central Washington (not the Olympics or Puget Sound); Catalina is the only island.
  Douglas squirrel (conifer forest 0.45, the sea to 3,300 m): the coast and Cascades south to the Bay, and the Sierra. Flying squirrel (old conifer forest 0.55), nocturnal, also in the
  Blue Mountains, the Selkirks and the San Bernardino Mountains; its glide is the game's own falling state with light `physics` attributes, no code. Porcupine: Oregon, Washington, northern California and the
  Sierra; it turns its back, raises its quills and strikes only when crowded. Desert kangaroo rat (dunes and sandy flats of the Mojave and Colorado deserts), nocturnal.
  Beaver, any water from the sea to 2,900 m. Mountain beaver (needs forest 0.3): damp forest of the coast and Cascades from northern California to Washington, and the Sierra.
- **Rabbits and hares.** Brush rabbit (brush, west of the Cascade-Sierra crest, Oregon south), desert cottontail (the Central Valley, southern California and its deserts),
  mountain cottontail (sagebrush east of the crest). Snowshoe hare, 600-3,300 m in conifer forest (forest 0.4): the Olympics, Cascades, Okanogan, Blue Mountains and Sierra. Only the summer coat spawns.
- **Otters.** River otter from the sea to 2,000 m, Washington, Oregon and California north of the southern Sierra. Sea otter: central California (Half Moon Bay to Point Conception),
  the Washington outer coast, and San Nicolas Island; none on the Oregon coast.
- **Mustelids.** Fisher (100-2,500 m, forest 0.55): the southern Sierra, Klamath, southern Oregon Cascades, Olympics, Washington Cascades. Pacific marten (forest 0.5, to 3,300 m): Sierra,
  Klamath, Cascades, Olympics, and the Humboldt marten of the northern coast. Wolverine (1,200-4,000 m, rare): the Washington Cascades and the Sierra.
  American badger (open grass and steppe, to 3,000 m): California but its humid north coast, and east of the Cascades. **Ringtail**, to 2,400 m: canyons and chaparral of California and southwest Oregon.
- **Skunks and opossum.** Striped skunk and western spotted skunk in all three states; the island spotted skunk on Santa Cruz and Santa Rosa. Opossum below 1,200 m on the coast, the Central Valley and the Puget and Willamette lowlands, not east of the crest.
- **Pronghorn**, 250-2,800 m: northeast California and southeast Oregon, central Washington, the Carrizo Plain, the Mono Basin. **Cougar**, -100 to 3,500 m, all three states.
- **Whales** (at sea): gray whale and humpback along the whole coast, orca too; no month rules yet (the gray whale's winter migration, the humpback's summer stay).
  Dall's porpoise along the whole coast in deeper water; the coastal bottlenose dolphin from San Diego to just north of San Francisco.
- **Reptiles.** Rattlesnakes by subspecies: Northern Pacific (Washington east of the Cascades, Oregon, northern and central California), Southern Pacific (southern California; Catalina),
  Great Basin (southeast Oregon, northeast California, Mono basin), Mojave, sidewinder (Mojave and Colorado deserts). Western fence lizard (the northern Channel Islands too); coast horned lizard
  (southern and central coast, Sierra foothills) and desert horned lizard (Mojave and Great Basin). Desert tortoise (Mojave and Colorado deserts, -60 to 1,500 m); western pond turtle
  (western Oregon and California, south Puget Sound). Desert iguana and chuckwalla (the Mojave and Colorado deserts), southern alligator lizard (west of the deserts, western Oregon's valleys, the Channel Islands).
- **Harmless snakes.** Gopher snake (nearly everywhere but the wet northwest; it coils, hisses and shakes its tail as a rattlesnake does, then flees), common garter snake (damp ground west of the deserts and all of
  Oregon and Washington), California kingsnake, California mountain kingsnake (pine and oak mountains; the eastern Columbia Gorge) and desert rosy boa. None bites or poisons a player.

Sheep and goats: spawn height is a fraction of the world's height (1.4 = 40 percent of the way from the sea to the sky), which
in a Real World world is 1 + metres above the sea / (world height - sea level): vanilla's 1.4 is 560 m of real height, and goats' 1.5..1.9
is 700-1,400 m. `Wildlife.Hooved` states each type's band in real metres and converts it with the world's vertical mode and size,
so the bands stay right in any world. Rain 0.5 is about 650 mm a year, so the dry east side and the high Cascades qualify while the wet
west side does not.

Temperature here is the worldgen (yearly mean) climate at sea level in the runtime spawner and the height-adjusted one in
worldgen. The other fish (bass, perch, carp and so on) already fit Oregon's temperatures and are unchanged, so they keep
appearing in rivers and the sea. The conditions only widen when to spawn: elk still need grass or shrub cover to stand in, and
vanilla's worldgen tries (0.006 a chunk for an elk herd) make them rare.

### Animal mods

Optional animal mods (`realworldassets/src/ModFauna.cs`, 2026-12-14): Tentharchitect's **Fauna of the Stone Age** modules,
**Hieronymus's reptiles collection** and **The Critters Pack** (the 1.22 continuation, domain `thecritterpack`). Not supported:
Equus: Wild Horses (supported until 2026-12-15; our own horse is the horse of the mod, and an Equus install spawns by its
own rules with nothing changed by us) and More Animals (left out 2026-12-14: its only West Coast bird is the ring-necked
pheasant, which our birds have). In a Real World world every wild animal of theirs is shut out (no worldgen tries, runtime
chance 0) unless `ModFauna.Rows` lets it in: a species living on the West Coast 100 years after people. A row sets a real
elevation band (as `Wildlife.Own`), climate limits where the mod's own do not fit our real climate (the reptile collection's
temperature bands are widened 3 °C each side), and a range of latitude and longitude boxes checked at every spawn try
(`OnTrySpawnEntity`), since a climate alone would put moose in the Sierra and island foxes on the mainland. Other worlds, and
mods not installed, are untouched. Where a module brings a species we built, ours was removed (the coyote). The modules switch
off vanilla's own foxes, wolves and most deer when installed (their patches); `Wildlife` then leaves `deer-whitetail` and
`fox-red` alone instead of widening them, so they stay off. `/rw wildlife` lists the mods seen, the species let in, their
conditions, and loaded animals of these mods that should not be there (shut out, or outside their range). Every land species
but the island fox is kept off the Channel Islands (`ModFauna.ChannelIslands`): their fauna is the island fox's own, and the
first three-state run (2026-12-14) found gray foxes, Monterey ensatinas and banded geckos on Santa Cruz Island.

| Mod (domain) | Let in | Range and band |
|---|---|---|
| Capreolinae | mule and black-tailed deer (`odocoileushemionus`) | everywhere the climate allows, -100 to 3,500 m, -8..24 °C |
| | white-tailed deer (`odocoileusvirginianus`: Columbian on the lower Columbia and Umpqua, northeastern Washington's) | five boxes: lower Columbia, Umpqua basin, Willamette Valley floor, northeastern Washington, Blue Mountains; to 1,500 m, 2..13 °C, rain 0.35 up |
| | moose (`alcesalces`) | north of 45° N and east of 120° W (northeastern Washington, Blue Mountains, Wallowas), 600-2,500 m |
| Caninae | coyote (`canis-latrans`) | everywhere, -150 to 3,500 m, -5..30 °C, forest up to 0.6 (our coyote's conditions) |
| | gray wolf (`canis-lupus`) | north of 40° N, 200-2,800 m, up to 12 °C |
| | red fox (`vulpes-vulpes`) | everywhere, to 3,800 m, up to 22 °C |
| | kit fox (`vulpes-macrotis`) | south of 43.5° N, to 2,000 m, 10..25 °C, rain up to 0.4, forest up to 0.25 |
| | gray fox (`urocyon-cinereoargenteus`) | south of 46.3° N, to 2,500 m |
| | island fox (`urocyon-littoralis`) | the Channel Islands only (four boxes clear of the mainland shore) |
| Felinae | Canada lynx (`lynxcanadensis`) | north of 48° N and east of 121.5° W, 1,200-2,800 m, up to 5 °C, forest 0.4 up. No cougar in the module: our cougar stays |
| | bobcat (`lynxrufus`, ours: see below) | everywhere but the Channel Islands, -100 to 2,600 m, -6..30 °C, rain 0.05 up, any forest |
| Chelonioidea | leatherback (whole coast), green, loggerhead, olive ridley (south of 34-34.5° N) | at sea, the module's own depth band |
| Hieronymus: ensatinas | all seven subspecies, each in its own range (Monterey, yellow-eyed, Oregon, painted, Sierra Nevada, yellow-blotched, large-blotched) | 0-2,600 m by subspecies |
| Hieronymus: Pacific newts | rough-skinned, red-bellied, California, Sierra newts | by species |
| Hieronymus: pond frogs III | northern and California red-legged, foothill, Sierra Nevada and mountain yellow-legged, Columbia and Oregon spotted, Cascades frogs | by species (Cascades frog 700-2,700 m, Sierra Nevada yellow-legged 1,400-3,700 m) |
| Hieronymus: banded geckos | western banded, barefoot banded geckos | the California deserts and the inland south coast (east of 118.8° W) |
| The Critters Pack | its grey squirrel as the western gray squirrel (`squirrel-*-black`, the code's "black" wears the grey skin) | oak and pine west of the Cascade and Sierra crests, 0-2,000 m, forest 0.3 up |
| | its red squirrel as the Douglas and American red squirrels | conifer forest north of 35.6° N, to 3,000 m, forest 0.5 up |
| | its brown squirrel as the eastern fox squirrel (introduced, persists) | valleys to 900 m, 6..22 °C |
| | chipmunk; field mouse (as the deer mouse) | chipmunk to 3,600 m in forest 0.25 up; mouse everywhere |
| | trumpeter swan; Bohemian waxwing | swan: lowland Washington and Oregon; waxwing: east of 121.5° W, north of 44° N |
| | shore crab, garden snails, woodlice | crab at the shore (-20 to 20 m); snails and woodlice (introduced, everywhere) |

Shut out: every other species of these mods (the other deer, canids, cats and turtles; the Bovinae, Cervinae, Pantherinae,
Elephantidae and other modules entirely; monitors, bearded dragons, leopard and knob-tailed geckos, giant tortoises, New Zealand
frogs, rain frogs, the Eurasian pond frogs; the Critters Pack's hedgehog, yak, Pekin and call ducks, mute and black swans,
European robin, tawny owl, rubber-duck isopod, dark brown squirrel and house sparrow (bound to people, as on our bird roster)). Where one
of these mods has a bird our birds already have (the Critters Pack's crow and mallard), ours stays and
theirs is shut out: ours fly, flock and fill the zoo's aviaries.

**The bobcat** is ours, made as a Felinae type: Felinae's Eurasian and Iberian lynxes are its Canada lynx's shape with their own
skins, so `realworldassets/assets/realworldassets/patches/felinae-bobcat.json` adds a `lynxrufus` type the same way (every
`dependsOn` Felinae: without it the patch does nothing). It is generated by `tools/assets/fauna/make_bobcat_patch.py` from the
installed Felinae (rerun it when Felinae updates; it copies nothing of Felinae, only adds `lynxrufus` beside `lynxcanadensis`
in variant states, recipe variants and ByType maps, 8 % smaller and 20 % lighter than the lynx). Its skin is ours, painted by
`tools/assets/fauna/make_bobcat.py` into `realworldassets/assets/felinae/textures/.../lynxrufus-{adult,baby}.png`, where Felinae's
own `{type}` texture paths look. Names: `lang/parts/felinae-bobcat.json` (`felinae:` keys). With Biomes installed, Felinae's
biome-realm patch has no entry for the bobcat.

The zoo stands Caninae's coyotes in the oak savanna when Caninae is installed
(`modAnimals` in `config/zoo.json`, from `make_zoo.py`'s `MOD_ANIMALS`), with no source line on their sign; likewise the bobcat
in the chaparral (Felinae) and the western gray squirrel in the oak savanna (the Critters Pack).

### River fish

Raising the temperature limit was not enough: freshwater fish still never spawned, for three more reasons (found by reading
`GenCreatures` and our `TerrainPass`, then testing).

1. **Water block.** Our streams and rivers are `realworld:riverwater-<flow>-<level>` (and `rapidriverwater-*`, left out: white
   water), placed by `TerrainPass.ApplyWater`. Lakes and ponds are vanilla `water-still-7` and the sea `saltwater-still-7`. The
   fish's `insideBlockCodes` hold only `water-still-7`, so they could not spawn in a river. `Wildlife` adds `realworld:riverwater-*` (`TerrainPass.RiverWaterWildcard`)
   to the worldgen and runtime conditions of coho and trout (the fish AI and swimming use the block's liquid properties, which
   our copy of vanilla's water keeps).
2. **Height.** Worldgen tests the spawn height as a fraction of sea level (1.0 at sea level; above it 1 + height above / world
   headroom). Vanilla's freshwater fish have maxY 1.0, which admits only water at or below the sea; Oregon's rivers and lakes
   lie above it, so every try failed. Salmon and trout now have minY 0.8, maxY 2. (The runtime spawner skips this test for
   `tryOnlySurface` types, which these are.)
3. **Tries.** Vanilla's 0.05 worldgen tries a chunk suits wide lakes; a chunk of Oregon is mostly land with a thin river. They
   are doubled to 0.1 for coho and trout. Group size, the map density (`fish1`..`fish9`), the runtime chance (0.0001) and the cap
   of 4 per type are vanilla's. With 10 times the tries, Fern Ridge Lake held over 400 of each species in 2,400 chunk columns,
   so more would be too many.

Elk density: elk keep vanilla's 0.006 tries a chunk, the same as vanilla's whitetail deer, with a herd of an adult male, females
and calves. About 30 adults and calves in 2,400 chunk columns (roughly 14 tries) is in line with that.

Check: `/rw wildlife` prints the conditions in force and the loaded elk, salmon, trout, sheep and goats with the nearest of each;
`tools/clientrig/scenarios/wildlife.yaml` pregenerates forest, river and coast country and calls it.
