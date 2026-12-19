# Progression audit: first day to steel in a Real World world

Question: can a player get from the first day to steel in a Real World world with no more trouble than in vanilla 1.22? The user reported one gap: no loose stones on the surface. This audit finds the cause of that gap and looks for the others.

## Scope and method

**What was read:**
- every resource and feature vanilla's progression needs, and whether Real World keeps, replaces or blocks the vanilla generator behind it;
- `src/` (RealWorldSystem, Worldgen, Climate, Wildlife);
- `assets/realworld/` (trees, plants, block patches, vegetation classes);
- `worldconfig.json` and `docs/PLAN.md`;
- vanilla 1.22: `assets/survival/worldgen`, recipes, and decompiled VSEssentials, VSSurvivalMod and VintagestoryAPI.

**What was run in game:** one rig scenario, `tools/clientrig/scenarios/progression-audit.yaml`, against the 2026-12-05 tree (see [In-game samples](#in-game-samples)).
- No source, asset or config file was changed.
- A vanilla comparison world was not run, because `tools/clientrig/rig.py` always makes a `realworld` world. The "vanilla" figures below come from vanilla's own configs and code.

**Status key:**
- **as vanilla**: available about as easily as in vanilla.
- **reduced**: still available, but harder to find or slower to get.
- **missing**: cannot be had in a Real World world, or only in a way no player would find.
- **unknown**: could not be settled.

Each item also says whether it **blocks** progression (some step cannot be done without it) or **slows** it (there is a way round, or it only costs time).

## How Real World changes vanilla world generation

These are the facts behind every finding below.

- **Terrain.** `TerrainPass` takes GenTerra's place. It fills the mantle at y 0, then `defaultRockId` up to the real ground height, then water as vanilla still water.
  - `RemoveVanillaWater` takes out GenRivulets and GenPonds.
  - Vanilla's other generators still run on top: GenRockStrataNew, GenBlockLayers, GenDeposits, GenCaves, GenVegetationAndPatches (trees replaced), GenStructures, GenStoryStructures and GenCreatures.
- **Real rocks and soil are not built yet.** `docs/PLAN.md` lists them under "Not built yet". So vanilla's strata and deposits sit in a world that is much taller and steeper than vanilla's.
  - The test world is 1504 blocks high, with sea level at 110 and the highest ground at 1251 m.
  - A world holding all of Oregon would be about 3680 blocks high.
- **Height scaling.** Several vanilla generators scale with `MapSizeY`:
  - deposit tries: ×`MapSizeY/256`, which is ×5.9 here and ×14.4 for full Oregon;
  - strata thickness: ×`MapSizeY/256`;
  - patch `minY`/`maxY`: relative, `(y − sea)/(MapSizeY − sea)`;
  - creature spawn heights: relative in the same way;
  - cave starts: spread over the full height.
- **Climate.** One climate covers the world: 11 °C at sea level and rain 175/255. `ClimatePatches` scales the lapse rate to the real one.
- **Forest.** The forest map is squeezed to 170–255. Where there is vegetation data it is filled from each class's `treeDensity` (westside classes 0.43–0.84).
- **Plants and trees.**
  - `VegetationPlacement` replaces vanilla's trees with our 34 species; no vanilla tree grows where there is data.
  - 85% of shrub spots stay empty.
  - Vines are off: `vinesGrowthChance = 0`.
  - `UnderstoryPass` drops vanilla's fern and berry-bush patches and adds ours.
  - Vanilla's other patches (stones, crops, reeds, flowers, mushrooms) are kept with their own climate limits.
- **Roads and ruins.** `RoadPass` and `RuinsPass` are `IBlockPatchModifier`s. Both answer `PreventPlacementBroadlyAt = true` for every chunk that has a road or building candidate. This matters a great deal; see finding 1.

## Ranked findings

Ranked by how badly each item blocks the road to steel. **B** = blocks, **S** = slows. Fix sizes: S = under a day, M = a few days, L = a week or more.

| # | Item | Status | B/S | Fix |
|---|------|--------|-----|-----|
| 1 | Every open-ground block patch (loose stones, flint, wild crops, reeds, berry bushes, flowers, ferns) is wiped out in every chunk near a road or ruin | missing there | **B** | S |
| 2 | Loose stones away from roads: about half vanilla's lowland rate, no mountain patches | reduced | S | S |
| 3 | Leather: no tannin, which needs vanilla oak or acacia logs | missing | **B** | S |
| 4 | Wild crops and flax: seeds and flax twine | flax missing, crops reduced | **B** | S |
| 5 | Story structures buried 140–410 m under the real ground | missing (buried) | **B** for story and lore | M |
| 6 | Resin: no resin logs | missing | S (B for pitch glue and mechanical power) | S |
| 7 | Rope: vines off, few cattails | reduced | S (B for ladder, crude bellows, raft) | S |
| 8 | Iron, coal and sulfur deposits tied to sea level, 300+ blocks down under hills | reduced on high ground | S (B on a ridge start) | M |
| 9 | Copper surface hints on high ground; malachite hints | reduced | S | S–M |
| 10 | Tin surface hints on high ground | reduced / unknown | S | S–M |
| 11 | Clay hidden 1–2 blocks under the forest floor; no blue clay | reduced | S | S |
| 12 | Traders: the placement test needs exactly flat ground | reduced on slopes | S | S |
| 13 | Sheep and goats nearly absent | missing | S | S |
| 14 | Translocators, underground ruins and deep drifter tiers far deeper under hills | reduced | S | M |
| 15 | Lime and sedimentary rock thin on high ground | reduced | S | S |
| 16 | Wild beehives: none in logs, only hanging ones | reduced | S | S |
| 17 | Caves spread over the whole 1504-block height | fixed 2026-12-18 (new worlds) | S | S |
| 18 | Future risk: real Oregon geology has no tin, no bismuth and little limestone | risk | **B** once real rocks land | design |

**Available about as in vanilla** (checked in game where marked):
- sticks (game) and sticks from our branchy leaves;
- firewood and planks from our trees, saplings and tree seeds;
- berries: our six bushes, 250–560 bushes per 128×128 box away from roads (game);
- mushrooms (game);
- dry grass, which our grass drops;
- peat (game);
- charcoal;
- animals: chickens, pigs, hares, foxes, wolves, bears, raccoons and most deer; elk and fish from `Wildlife.cs`;
- fire clay, both from deposits (game) and from the recipe (8 clay + powdered flint);
- flint from deposit hints (game), quartz, sand and gravel;
- iron and coal under valley floors (game).

---

### 1. Open-ground block patches are wiped out in every chunk near a road or ruin

- **Status:** missing in those chunks. In the samples that is 30 of 91 chunks: every chunk at the default spawn, in the Alsea town and on the Willamette railway site.
- **Blocks:** yes. A player who starts in or near a town or on a road finds no loose stones and no flint (except deposit hints), so cannot knap the first tools. This is the user's "no rock fragments".

**What vanilla does.**
- `GenVegetationAndPatches.OnChunkColumnGen` sets `preventBroadly` if any patch modifier's `PreventPlacementBroadlyAt(chunkX, chunkZ)` is true.
- `genPatches` then hands `BlockPatch.Generate` this callback: `(tx, tz) => canGenerateAt(tx, tz, PatchesHashCode)`.
- `canGenerateAt` is true where placement is **allowed**.
- `BlockPatch.Generate` (VSEssentials `BlockPatch.cs`, line 218 decompiled) reads it as "intersects": `if (!blockAccessor.IsValidPos(pos) || (intersectsWith != null && intersectsWith.Invoke(pos.X, pos.Z))) continue;`.
- So in a "broadly prevented" chunk, a patch block is skipped wherever placement is allowed. It is placed only where a modifier forbids it.
- This is a vanilla bug. In vanilla only the chunks around structures and story locations (`GenStructures`, `GenStoryStructures`) trigger it, so it goes unnoticed.

**What Real World changes.**
- `RoadPass.PreventPlacementBroadlyAt` and `RuinsPass.PreventPlacementBroadlyAt` return true for every chunk with a road or building candidate. With OSM roads and buildings, that is a large share of the land, including the default spawn.
- Every open-ground patch in those chunks loses its blocks: vanilla's loose stones, wild crops, cattails and tule, and flowers, and our own ferns, berry bushes and flowers too.
- The forest floor's under-tree patches do not use the callback, so mushrooms and loose sticks under trees remain.
- Deposit surface hints, including flint, come from GenDeposits and are not affected.

**Evidence** (in game; per-chunk counts from `scripts/perchunk.py`, scratch):

| Site | Full chunks | Chunks with no open-ground plants | Loose stones per chunk, those chunks | Loose stones per chunk, other chunks |
|------|-------------|-----------------------------------|--------------------------------------|--------------------------------------|
| spawn-c (default spawn, town and river) | 16 | 16 | 0.6 (all in an underground ruin) | — |
| alsea-a (Alsea town) | 9 | 6 | 0.5 | 0.3 |
| will-b (railway, buildings) | 9 | 8 | 0.5 | 0 |
| the six sites with no roads in the box | 57 | 0 | — | 3.9–5.9 |

- At spawn-c, 10 loose stones in 16 chunks: 8 sit at y 3–4 on the floor of a vanilla underground ruin and 2 on the surface. Our own plants: 9 ferns and 13 berry bushes in the whole box, against 1,300–1,700 ferns and 360–560 bushes in boxes with no road.

**Fix (S).** Either of these works:
- A Harmony prefix on `BlockPatch.Generate` that wraps a non-null `intersectsWith` in a negation. Vanilla's only caller is `genPatches`, which passes `canGenerateAt`. The prefix also fixes vanilla's structure and story chunks.
- Or `RoadPass` and `RuinsPass` return false from `PreventPlacementBroadlyAt`. Vanilla then checks each patch centre with `canGenerateAt`. But vanilla's shrubs are only kept off roads when `preventBroadly` is true (`genShrubs`: `!preventBroadly || canGenerateAt`), so shrubs would need `ClearRoads` or our own check.

Report the bug upstream too.

### 2. Loose stones away from roads

- **Status:** reduced, to about half of vanilla's lowland rate, with no mountain bonus.
- **Blocks:** slows. Stones are findable but sparser than vanilla's, worst on ridges where vanilla is at its richest.

**How vanilla places them** (`worldgen/blockpatches/stonesshells.json`):
- a single stone (chance 1.5) and a small patch (3±6, chance 1), both anywhere;
- two mountain patches: 3±6 at `minY 0.8` (chance 5) and 25±15 at `minY 0.72` (chance 0.2);
- all chances are multiplied by `blockpatches.json` `chanceMultiplier` (uniform 0.5–4.5, mean 2.5);
- `BlockLooseStones.generate` makes 20% of placed stones flint.

That gives vanilla about 12 placements per chunk in lowland (about 9.5 stones and 2.5 flint), and several times that in mountains.

**What Real World changes.**
- In chunks with no road, 3.9–5.9 loose stones per chunk were counted (six sites, 57 chunks). Flint was 2–6 per chunk, most of it in deposit-hint clusters.
- The likely losses:
  - later patches' plants overwrite stones: `Block.IsReplacableBy`, stones are `replaceable 6500` and our understory plants are 3000–6000, at 100–250 plants per chunk;
  - slopes;
  - tree trunks.
- The mountain patches never fire. `minY 0.72` is y 1114 in this world, against y 215 in a 256-high vanilla world.
- The rock lookup itself works. 4 soil layers over rock lets the 1–4 block lookup find rock in about 95% of columns (`scripts/stack.py`).

**Fix (S).** A Real World loose-stone patch with no `minY`, its chance raised with slope or height above the valley floor. Flint on beach and river gravel (agate and jasper are real there).

### 3. Leather: no tannin

- **Status:** missing.
- **Blocks:** yes: no backpack, no leather armour, no glider.
- **What vanilla needs:**
  - weak and strong tannin take only `log-placed-oak-ud` or `log-placed-acacia-ud` (`recipes/barrel/tannin.json`);
  - leather makes backpacks, leather armour, books and the glider.
- **What Real World changes:** no vanilla tree grows in data areas. Our oaks and tanoak are `realworld:log-*` and no recipe takes them.
- **Fix (S):** barrel recipes for weak and strong tannin from tanoak (the real tanbark tree), black and white oak, western hemlock bark and red alder.

### 4. Wild crops and flax

- **Status:** flax missing, other wild crops reduced.
- **Blocks:** yes, for farming and anything made of flax twine. Rope stands in only for the bucket.
- **What vanilla needs:**
  - all farming seeds come from wild crops (`worldgen/blockpatches/crop.json`);
  - flax gives flax twine, which makes the bow, fishing gear, sieve, linen, linen sack, sewing kit, bandages and early clothes, and the bucket's twine recipe.
- **What Real World changes:** vanilla's maximum forest for wild crops is far below Real World's forest, and the patches are vanilla's, so `UnderstoryPass.Relax()` does not open them.

  | Crop | Vanilla `maxForest` |
  |------|---------------------|
  | Flax, spelt, rye | 0.5 |
  | Carrot, onion | 0.6 |
  | Parsnip, turnip | 0.65 |

  Real World's forest is 0.67–1.0, or 0.43–0.84 in westside classes. Finding 1 also removes crops near every road.
- **Evidence** (in game):
  - all 91 chunks held 2 flax plants (alsea-a);
  - other wild crops: 15 at will-a (valley oak class, forest 58%); 0–5 at the other sites.
- **Fix (S):** Real World wild crop patches for the open classes and forest edges, the way the understory adds ferns; or relax `crop-*` `maxForest` in `UnderstoryPass`. Real Oregon has naturalised wild carrot and flax in prairie and roadsides, and camas, wapato and yampah as native staples.

### 5. Story structures buried

- **Status:** missing in practice. They are generated, but buried.
- **Blocks:** the story, lore and the treasure hunter route. Not steel.
- **How vanilla places them** (`worldgen/storystructures.json`):
  - placement `surface` (village, Tobias' cave, devastation area) puts the structure at `SeaLevel + OffsetY`, after forcing a `veryflat` landform around the spot;
  - the resonance archive is underground.
- **What Real World changes:** our `TerrainPass` ignores the forced landform, so the real hills stand over the structures.
- **Evidence** (in game, `/wgen story tp`, then `/rw where`; the screenshots show the structures inside rock):

  | Structure | Placed at | Real ground |
  |-----------|-----------|-------------|
  | Story village | 15 m | 190.8 m, so 176 m under |
  | Tobias' cave | 27 m | 168.5 m, so 141 m under |
  | Resonance archive | −59 m | 353.8 m, so 413 m under |

  The treasure hunter's location showed no structure at the teleport point, so it is unverified. `/wgen story listmissing`: none missing.
- **Fix (M):** a postfix on story-structure location: set Y to the real ground (as `SurfaceRuin` does) and flatten the footprint in `TerrainPass`, as we do for ruins. Or pick the nearest flat valley spot within a few km.

### 6. Resin

- **Status:** missing.
- **Blocks:** slows. Steel (bloomery, then the cementation stone coffin) needs neither resin nor mechanical power. Pitch glue is the main loss.
- **What vanilla needs:**
  - resin comes from `log-resin-pine` and `log-resin-acacia` (`blocktypes/wood/log-withresin.json`);
  - it makes pitch glue (mechanical power parts, the churn and the fruit press);
  - torches and the bow have fat or beeswax alternatives.
- **What Real World changes:** our logs are `BlockLog` with no resin variant.
- **Fix (S):** a `log-resin` variant for ponderosa, sugar and lodgepole pine and Douglas fir. Those tree assets are being edited by another agent.

### 7. Rope

- **Status:** reduced.
- **Blocks:** slows. Flax twine (itself missing, see finding 4) is the bucket's alternative, but the ladder, crude bellows and raft need rope.
- **What vanilla needs:** rope makes the bucket, ladder, crude bellows, fishing gear and raft. It comes from wild vine, cattail tops or papyrus tops. Cattails and papyrus also make reed baskets, the first storage.
- **What Real World changes:**
  - vines are off;
  - cattails and tule are `NearWater` patches, whose random spot must itself be water; GenPonds is gone and streams are narrow;
  - papyrus wants heat;
  - finding 1 wipes them by every riverside road.
- **Evidence** (in game): 13 cattails (alsea-b) and 58 tule (spawn-nw, spawn-se) across the nine boxes, none in road chunks.
- **Fix (S):** a cattail and tule patch along our rivers and lakes (`TerrainPass` knows the water); or vines back on for bigleaf maple and vine maple. Real Willamette and coastal marshes are thick with both, and tule was the native cordage.

### 8. Iron, coal and other ores tied to sea level

- **Status:** reduced on high ground; about as vanilla under valley floors.
- **Blocks:** slows; blocks a player who stays on ridges.
- **How vanilla places them:** these are `FollowSealevel` deposits at `y = yPosRel × 110` (absolute):
  - limonite, hematite, magnetite;
  - bituminous coal, anthracite;
  - sulfur, saltpeter, borax;
  - chromite, ilmenite, graphite, cinnabar.

  Vanilla land is 5–60 blocks above sea level, so they lie 20–140 blocks down.
- **What Real World changes:** under the Coast Range they are 300–450 blocks down; under valley floors 80–170.
- **Evidence** (in game): in the valley boxes (ground 50–145 m) ores were within the top 40 blocks:
  - 517 magnetite blocks at alsea-a;
  - bituminous coal at six sites and lignite at four;
  - sulfur at alsea-a and spawn-nw.

  Ridges were not sampled.
- **Fix (M):** make the sea-level generator follow the surface in Real World worlds, or rewrite those deposits as `FollowSurface`. Real Oregon iron: bog iron and laterite, mined at Oswego in the 1860s–1890s; this reads as limonite.

### 9. Copper

- **Status:** reduced on high ground; present in valleys.
- **Blocks:** slows.
- **What vanilla needs:** copper is the first metal. `surfacecopper` and malachite deposits show `looseores` hints only within about 10 blocks of the surface: chance `× max(0, 1.11 − depth/9)`.
- **What Real World changes:** vanilla's formula with our heights (`scripts/hints.py`, scratch):

  | Hint | Valley floor | Ridge | Cascades |
  |------|--------------|-------|----------|
  | Surface copper | 0.68× vanilla | 0.20× | 0 |
  | Malachite | 0 | 0 | 0 |

  Malachite is a sea-level deposit.
- **Evidence** (in game): native copper hints at 6 of 9 sites (1, 1, 2, 2, 1 and 13 per box); no malachite hints.
- **Fix (S–M):** keep `surfacecopper` at a fixed shallow depth; move malachite to `FollowSurface`.

### 10. Tin

- **Status:** reduced on high ground (model); unknown in the samples, which held no cassiterite hint and 9 poor cassiterite ore blocks (will-a).
- **Blocks:** slows. Bismuth bronze and black bronze are other routes.
- **What Real World changes:** the hint model gives 2.99× vanilla on valley floors (more tries) and 0.03× on ridges.
- **Fix (S–M):** with copper. See finding 18 for real geology.

### 11. Clay

- **Status:** reduced: present, but hidden.
- **Blocks:** slows. Moulds and fire bricks (the bloomery) need clay, and the player must dig to find it.
- **What vanilla needs:**
  - clay makes moulds and pottery;
  - fire clay makes fire bricks for the bloomery; it comes from deposits or from 8 red or blue clay + 1 powdered flint;
  - red clay lies on flat soil, at `maxYRoughness 1`;
  - blue clay needs ground at or below sea level.
- **What Real World changes:** `ForestFloorSystem` replaces soil-type top blocks with forest floor, and clay counts as soil-type (`BlockSoilDeposit`).
- **Evidence** (in game, `scripts/claytop.py`):
  - red clay at 8 of 9 sites, 15–658 columns per box;
  - at 7 of those 8 sites, 95–100% of it is 1–2 blocks under the top block (spawn-c: 83 of 587 columns show it at the top);
  - fire clay at 4 sites (46–773 columns, deeper);
  - no blue clay.
- **Fix (S):** a guard (like `SaltpeterGuard`) that keeps the forest floor off `rawclay-*`; blue clay along river banks and estuaries.

### 12. Traders

- **Status:** reduced on slopes.
- **Blocks:** slows, but traders are a main way round findings 3, 4 and 6.
- **How vanilla places them:** `TryGenerateAtSurface` needs the same terrain height at the four footprint corners and the centre.
- **Evidence** (in game; the share of footprints that pass):

  | Footprint | Coast Range slopes (4 boxes) | Valley floors |
  |-----------|------------------------------|---------------|
  | 11×11 | 0.1–0.4% | 36–87% |
  | 23×23 | 0% | 19–88% |

- **Fix (S):** flatten a trader's footprint, or allow ±2 blocks for traders.

### 13. Sheep and goats

- **Status:** missing; other animals as vanilla.
- **Blocks:** slows. Wool is not on the road to steel.
- **What Real World changes:** spawn height is relative, `1 + (y − sea)/(mapSizeY − sea)`. Sheep and goats need 1.4 or more and low forest. Whitetail deer `maxForest 0.75`.
- **Fix (S):** a spawn config like `Wildlife.cs`: bighorn and mountain goats (Wallowas, Hells Canyon) and feral sheep and goats in valley farmland.

### 14. Translocators, underground ruins and deep drifters

- **Status:** reduced under hills.
- **Blocks:** slows. Temporal gears come from drifters and ruins.
- **What Real World changes:** underground structures sit at absolute `y 8..H−5`, and drifter tiers go by absolute height relative to sea level. Under real hills they are hundreds of blocks down.
- **Fix (M):** clamp underground structures to within about 100–150 blocks of the real ground.

### 15. Lime and sedimentary rock

- **Status:** reduced on high ground.
- **Blocks:** slows.
- **What Real World changes:** GenRockStrataNew takes `0.5 × (height − sea)` off each sedimentary stratum, so limestone, chalk, shale and the coal layers thin out on hills. Seashells (beaches) still give lime, and borax stands in for hide soaking.
- **Evidence** (in game): the boxes were sandstone, shale, claystone and andesite, with no limestone or chalk. `/wgen pos rockstrata` gave limestone and chalk a province thickness of 0 at 6 of 7 readings. The seventh (will-a) allows them, but the column there was andesite all the way down (182 blocks).
- **Fix:** none needed now; see finding 18.

### 16. Wild beehives

- **Status:** reduced.
- **Blocks:** slows (wax, honey).
- **What Real World changes:** `BeehiveGuard` skips in-log hives on our logs, because vanilla has `wildbeehive-inlog-<wood>` only for its own woods. Hanging hives remain.
- **Evidence** (in game): 1–3 hanging hives at 5 of 9 sites.
- **Fix (S):** in-log hive variants for a few of our hardwoods.

### 17. Caves

- **Status:** reduced.
- **Blocks:** slows.
- **What Real World changes:** GenCaves spreads cave starts over `1024 × (worldheight − 20)`, so many start in the air or far below the ground.
- **Fix (S):** start caves in a band around the real ground. Done 2026-12-18 for new worlds (docs/GAMEPLAY.md, "Heights").

### 18. Future risk: real Oregon geology

When real rocks land (M5):
- **Tin and bismuth:** Oregon has no recorded production of either, at most trace placer grains. Strict geology would rule out tin bronze and bismuth bronze.
- **Black bronze:** possible. It needs copper, gold and silver, and the Western Cascades districts (Bohemia, Blue River, North Santiam) and the Klamath have all three.
- **Limestone:** rare. Real sources are the Klamath (Oregon Caves marble), the Wallowas and Lime (Baker County). The Coast Range is Siletz River basalt and Tyee sandstone and siltstone.
- **Other ores:**
  - Klamath: chromite, nickel (Riddle) and cinnabar;
  - Coos Bay: coal (sub-bituminous and lignite);
  - Borax Lake: borax;
  - Newberry and Glass Buttes: obsidian, a good flint stand-in;
  - NW Oregon: ferruginous laterite bauxite.
- **Absent:** halite except alkali lakes; graphite.

**Decision needed.** Real rock types by region, but vanilla's progression ores available everywhere at playable depth. Options: a "trace" deposit set keyed by rock class, or a "strict geology" world option.

---

## In-game samples

Scenario: `tools/clientrig/scenarios/progression-audit.yaml`. Run 2026-12-05 18:00, test world 1504 high, ruins and roads on.

**Method.**
- At each site the bot teleported with `/rw tp`.
- It then ran `/rw where`, `/rwveg here`, `/wgen pos rockstrata` (and `gprov`/`climate` at some sites), took a screenshot, and exported a 128 × 128 block box (y −40…+25 around the player) with WorldEdit.
- The exports were counted offline with scratch scripts:
  - `count.py`: totals and flatness;
  - `perchunk.py`: per-chunk counts;
  - `stack.py`: soil depth and rock lookup;
  - `where.py`: positions of loose blocks;
  - `claytop.py`: clay depth.

**Sites:**

| Site | Place | Ground (m) | Class | Rock |
|------|-------|------------|-------|------|
| spawn-c | default spawn (town, river) | 53 | westside_young_df_alder | sandstone |
| spawn-ne | 0.6 km NE | 144 | westside_df_hemlock | sandstone, shale |
| spawn-nw | 0.6 km NW | 91 | westside_hardwood_conifer | sandstone |
| spawn-se | 0.6 km SE | 63 | westside_df_hemlock | shale |
| spawn-sw | 0.6 km SW | 51 | westside_young_df_alder | sandstone |
| alsea-a | Alsea town | 90 | westside_young_df_alder | claystone |
| alsea-b | Alsea valley floor | 84 | westside_bottomland | claystone |
| will-a | Willamette Valley | 74 | valley_oak_ash_fir | andesite |
| will-b | Willamette Valley, railway | 77 | westside_young_wet_alder | sandstone |

**Counts per box** (16,384 columns = 16 chunks; "stones" excludes rubble within 3 blocks of a surface ruin):

| Site | Stones | Flint | Ore hints | Sticks | Cattail/tule | Red clay blocks | Berry bushes | Ferns (ours) | Wild crops | Hives |
|------|--------|-------|-----------|--------|--------------|-----------------|--------------|--------------|------------|-------|
| spawn-c | 10 (8 in an underground ruin) | 35 | 7 | 3 | 0 | 947 | 13 | 9 | 0 | 0 |
| spawn-ne | 96 | 46 | 21 | 6 | 0 | 819 (+302 fire) | 563 | 1713 | 2 | 0 |
| spawn-nw | 61 | 35 | 6 | 13 | 17 | 264 (+112 fire) | 361 | 1533 | 5 | 3 |
| spawn-se | 73 | 53 | 0 | 6 | 41 | 1301 (+46 fire) | 486 | 1617 | 0 | 0 |
| spawn-sw | 86 | 34 | 4 | 17 | 0 | 592 | 473 | 1335 | 0 | 1 |
| alsea-a | 4 | 22 | 16 | 7 | 0 | 15 | 17 | 11 | 2 (flax) | 0 |
| alsea-b | 83 | 51 | 13 | 15 | 13 | 1081 | 456 | 1325 | 0 | 3 |
| will-a | 47 | 23 | 1 | 4 | 0 | 0 | 251 | 383 | 15 | 2 |
| will-b | 5 | 26 | 68 | 6 | 0 | 927 (+773 fire) | 4 | 6 | 0 | 0 |

**Notes on the counts:**
- **Flint** is mostly deposit-hint clusters: flint ore is in 8 of 9 boxes (all but will-a), at 777–2,517 blocks.
- **Ore hints:** galena (alsea-a, spawn-ne, will-b), native copper (6 sites), coal (3), quartz (will-b), sulfur (2), fluorite and kernite (spawn-c).
- **Ore blocks within 40 blocks under the ground:** quartz, flint, galena (up to 8,542 blocks), sphalerite, lignite, bituminous coal, magnetite (alsea-a, 517), native copper (5–176 per box), native silver (alsea-a, spawn-se), bismuthinite and poor cassiterite (will-a).
- **Soil profile:** 3–4 blocks of soil or forest floor over rock, with no gravel layer, so the rock lookup succeeds.
- **Story structures:** see finding 5. All are generated; the village, Tobias' cave and the archive were confirmed buried.

**Limits:**
- All nine sites are low ground, 50–145 m. Coast Range ridges (300–700 m) were not sampled, so the ridge figures in findings 8–10 come from the model.
- Single run, single seed.
- No vanilla world to compare against; the vanilla rates come from configs and code.
