# Progression checklist: Real World spawns against vanilla spawns

Run 2026-12-05 with `/rwprog` (src/Worldgen/ProgressionQa.cs) on the rig (tools/clientrig/scenarios/progression-checklist.yaml).
Decision behind it: "vanilla parity" (docs/GAMEPLAY.md, docs/PLAN.md "Gameplay over accuracy"): everything vanilla early and
mid progression needs must be as easy to find from a fresh spawn as in a vanilla world.

**Method.** A fresh world (the seed picks the spawn; the spawn pick for Real World, vanilla's own for the baseline), 16 chunk
radius generated, then `/rwprog 256 100`: every column inside a 256 block disc (0.206 km2) around the player. Surface things
are counted from 3 blocks under the ground up to the tree tops; ores, limestone and saltpeter from the ground down 100 blocks.
It counts by block code only, so it is the same command in both kinds of world, and it changes nothing. Real World seeds
1001 to 1004 (default centre and radius 60 km, roads, railways and ruins on), vanilla standard-world seeds 2001 to 2004
(the survive-and-build play style, no Real World options). Values are blocks per km2 (columns per km2 for clay, peat, sand,
gravel, fresh water) and the distance in metres to the nearest one; ore rows are ore blocks (volume, not deposits).

**Verdict rule.** PASS: mean density at least 0.5 of the vanilla mean and, in at least as many seeds as vanilla (one fewer is
allowed), present at all; or present in every seed and the median nearest within 1.5 times vanilla's (and at least 60 m).
WARN: 0.25 of vanilla, or present in at least half as many seeds, or present everywhere but sparse. FAIL: otherwise. The
table's verdict column is the script's; the "Verdicts after review" section overrides it where the sample is too small
or the item matters more than its number.

**Limits.** Four seeds a side and 0.2 km2 a seed: rare things (fire clay, bismuth, sulfur, coal) turn up or not by chance
in vanilla too, and the vanilla spawns sit on coasts and beaches more often than a Real World spawn (sand and gravel
densities are inflated by beaches; vanilla ground y 24 to 239). Treat a ratio between 0.3 and 3 as noise. Trader camps
and translocators in 2 km were not generated for the shorter runs (`/rwprogen 63 2000` does it, 12 minutes a world):
the table's structure rows cover only the 1 km2 or so around the spawn. A 2 km run on Real World seed 1002 found 30
trader camps in 12.6 km2 (2.4 per km2, nearest 14 m from the spawn) and no translocator.

## Results

Cells are "per km2 / nearest in m" (surface rows: blocks or columns per km2 as marked; underground rows: ore blocks within 100 blocks under the ground per km2).

#### Surface

| Resource | RW g-rw1 | RW g-rw2 | RW g-rw3 | RW g-rw4 | Vanilla f-van1 | Vanilla f-van2 | Vanilla h-van3 | Vanilla h-van4 | Ratio RW/van | Seeds with it | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Loose stones (stones + boulders) | 9,461 / 1.0 m | 15,757 / 2.0 m | 8,937 / 6.0 m | 8,845 / 13 m | 1,121 / 12 m | 3,131 / 11 m | 4,995 / 8.0 m | 6,796 / 3.0 m | 2.68 | 4/4 vs 4/4 | **PASS** |
| Loose flint | 2,350 / 13 m | 3,267 / 7.0 m | 2,495 / 14 m | 2,272 / 11 m | 257 / 21 m | 456 / 14 m | 1,277 / 10 m | 1,733 / 10 m | 2.79 | 4/4 vs 4/4 | **PASS** |
| Sticks (rerun 2026-12-06, per-plant parity; was 7,612, 5,888, 6,180, 4,238: 18.4 times) | 1,171 / 12 m | 942 / 27 m | 1,044 / 2.0 m | 520 / 22 m | 102 / 58 m | 388 / 40 m | 345 / 90 m | 466 / 76 m | 2.83 | 4/4 vs 4/4 | **PASS** |
| Cattail (cooper's reed) | 917 / 14 m | 4,568 / 10 m | 7,092 / 14 m | 2,893 / 28 m | 223 / 34 m | 0.0 / - m | 2,214 / 40 m | 1,393 / 55 m | 4.04 | 4/4 vs 3/4 | **PASS** |
| Tule | 1,883 / 28 m | 5,743 / 25 m | 8,184 / 9.0 m | 3,932 / 9.0 m | 403 / 52 m | 0.0 / - m | 364 / 28 m | 1,432 / 196 m | 8.98 | 4/4 vs 3/4 | **PASS** |
| Reeds/papyrus/sedge (all tall water plants) | 3,786 / 10 m | 15,218 / 10 m | 22,602 / 9.0 m | 8,325 / 9.0 m | 626 / 34 m | 0.0 / - m | 2,578 / 28 m | 2,825 / 55 m | 8.28 | 4/4 vs 3/4 | **PASS** |
| Flax | 1,617 / 30 m | 1,879 / 49 m | 1,617 / 13 m | 2,083 / 70 m | 121 / 22 m | 0.0 / - m | 704 / 75 m | 126 / 144 m | 7.56 | 4/4 vs 3/4 | **PASS** |
| Other wild crops | 2,345 / 10 m | 2,383 / 18 m | 2,748 / 13 m | 2,476 / 48 m | 199 / 13 m | 19 / 117 m | 1,825 / 19 m | 680 / 107 m | 3.65 | 4/4 vs 4/4 | **PASS** |
| Berry bushes (all, rerun 2026-12-06) | 29,612 / 6.0 m | 28,893 / 3.0 m | 27,368 / 3.0 m | 34,888 / 1.0 m | 184 / 29 m | 248 / 88 m | 1,194 / 26 m | 1,757 / 29 m | 35.70 | 4/4 vs 4/4 | **PASS** |
| Berry bushes that bear fruit (not barren; all of vanilla's wild bushes bear) | 2,492 / 11 m | 2,638 / 6.0 m | 2,356 / 16 m | 3,065 / 2.0 m | 184 / 29 m | 248 / 88 m | 1,194 / 26 m | 1,757 / 29 m | 3.12 | 4/4 vs 4/4 | **PASS** |
| Mushrooms | 1,092 / 15 m | 1,024 / 20 m | 432 / 61 m | 850 / 58 m | 117 / 53 m | 184 / 86 m | 908 / 52 m | 922 / 94 m | 1.59 | 4/4 vs 4/4 | **PASS** |
| Blue clay (surface, columns) | 0.0 / - m | 0.0 / - m | 442 / 55 m | 252 / 121 m | 417 / 78 m | 0.0 / - m | 146 / 199 m | 0.0 / - m | 1.23 | 2/4 vs 2/4 | **PASS** |
| Red clay (surface, columns) | 6,010 / 84 m | 9,816 / 1.0 m | 0.0 / - m | 3,010 / 189 m | 0.0 / - m | 24 / 109 m | 2,830 / 0.0 m | 3,451 / 138 m | 2.99 | 3/4 vs 3/4 | **PASS** |
| Fire clay (surface, columns) | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 252 / 57 m | 0.0 / - m | 0.0 / - m | 0.00 | 0/4 vs 1/4 | **FAIL** |
| Any clay (columns) | 6,010 / 84 m | 9,816 / 1.0 m | 442 / 55 m | 3,262 / 121 m | 417 / 78 m | 277 / 57 m | 2,976 / 0.0 m | 3,451 / 138 m | 2.74 | 4/4 vs 4/4 | **PASS** |
| Peat (surface, columns) | 17,238 / 23 m | 20,811 / 81 m | 7,165 / 73 m | 10,607 / 79 m | 1,772 / 14 m | 0.0 / - m | 3,636 / 0.0 m | 9,248 / 74 m | 3.81 | 4/4 vs 3/4 | **PASS** |
| Sand (surface, columns) | 3,427 / 114 m | 1,782 / 53 m | 3,932 / 112 m | 1,233 / 145 m | 5,194 / 12 m | 18,126 / 77 m | 11,320 / 30 m | 4,714 / 49 m | 0.26 | 4/4 vs 4/4 | **WARN** |
| Gravel (surface, columns) | 7,757 / 91 m | 3,005 / 136 m | 1,854 / 10 m | 2,956 / 87 m | 0.0 / - m | 219,607 / 0.0 m | 127,791 / 48 m | 44,670 / 85 m | 0.04 | 4/4 vs 3/4 | **WARN** |
| Fresh water (columns) | 4,180 / 15 m | 13,340 / 43 m | 44,442 / 35 m | 38,354 / 31 m | 85,709 / 13 m | 0.0 / - m | 176,398 / 26 m | 37,408 / 8.0 m | 0.33 | 4/4 vs 3/4 | **PASS** |
| Resin logs (rerun 2026-12-06; was 1,223, 641, 563, 1,170: 15.4 times) | 549 / 16 m | 238 / 13 m | 267 / 22 m | 398 / 20 m | 0.0 / - m | 170 / 45 m | 9.7 / 146 m | 53 / 122 m | 6.24 | 4/4 vs 3/4 | **PASS** |
| Wild beehives (rerun 2026-12-06; was 121, 136, 199, 83: 37 times) | 29 / 90 m | 19 / 125 m | 39 / 77 m | 19 / 145 m | 9.7 / 112 m | 0.0 / - m | 4.9 / 228 m | 0.0 / - m | 7.32 | 4/4 vs 2/4 | **PASS** |
| Ore hints, copper (native copper, malachite) | 121 / 34 m | 180 / 87 m | 83 / 145 m | 73 / 92 m | 0.0 / - m | 0.0 / - m | 136 / 9.0 m | 223 / 33 m | 1.27 | 4/4 vs 2/4 | **PASS** |
| Ore hints, tin (cassiterite) | 4.9 / 96 m | 4.9 / 224 m | 0.0 / - m | 4.9 / 68 m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | nan | 3/4 vs 0/4 | **PASS (vanilla has none)** |
| Ore hints, any | 379 / 25 m | 228 / 87 m | 92 / 145 m | 102 / 68 m | 39 / 13 m | 0.0 / - m | 320 / 9.0 m | 359 / 33 m | 1.11 | 4/4 vs 3/4 | **PASS** |

#### Underground (to 100 blocks under the ground)

| Resource | RW g-rw1 | RW g-rw2 | RW g-rw3 | RW g-rw4 | Vanilla f-van1 | Vanilla f-van2 | Vanilla h-van3 | Vanilla h-van4 | Ratio RW/van | Seeds with it | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Copper ore (native copper, malachite) | 395,437 / 6.0 m | 232,985 / 6.0 m | 54,718 / 54 m | 145,767 / 17 m | 186,442 / 22 m | 458,204 / 0.0 m | 116,257 / 8.0 m | 221,034 / 31 m | 0.84 | 4/4 vs 4/4 | **PASS** |
| Tin ore (cassiterite) | 3,155 / 64 m | 59,539 / 15 m | 8,170 / 22 m | 4,277 / 67 m | 13,626 / 21 m | 1,083 / 191 m | 0.0 / - m | 6,631 / 86 m | 3.52 | 4/4 vs 3/4 | **PASS** |
| Bismuth ore (bismuthinite) | 383 / 232 m | 4,243 / 165 m | 13,956 / 84 m | 112 / 237 m | 14,277 / 64 m | 60,830 / 9.0 m | 32,092 / 4.0 m | 0.0 / - m | 0.17 | 4/4 vs 3/4 | **WARN** |
| Zinc ore (sphalerite) | 69,073 / 6.0 m | 5,568 / 9.0 m | 4,961 / 67 m | 1,485 / 121 m | 40,403 / 5.0 m | 2,286 / 91 m | 70,354 / 4.0 m | 0.0 / - m | 0.72 | 4/4 vs 3/4 | **PASS** |
| Iron ore (hematite, limonite, magnetite) | 0.0 / - m | 74,340 / 21 m | 0.0 / - m | 0.0 / - m | 48,218 / 86 m | 15,466 / 98 m | 12,757 / 105 m | 68,364 / 23 m | 0.51 | 1/4 vs 4/4 | **WARN** |
| Coal (lignite, bituminous) | 0.0 / - m | 0.0 / - m | 123,485 / 52 m | 19 / 199 m | 0.0 / - m | 0.0 / - m | 13,689 / 127 m | 149,296 / 14 m | 0.76 | 2/4 vs 2/4 | **PASS** |
| Limestone | 32,291 / 44 m | 20,471 / 45 m | 4,810,354 / 0.0 m | 15,476 / 85 m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | nan | 4/4 vs 0/4 | **PASS (vanilla has none)** |
| Halite (rock salt) | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | nan | 0/4 vs 0/4 | **PASS (vanilla has none)** |
| Sulfur | 0.0 / - m | 10,956 / 150 m | 408 / 180 m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 0.0 / - m | 6,476 / 45 m | 1.75 | 2/4 vs 1/4 | **PASS** |
| Saltpeter | 859 / 144 m | 947 / 91 m | 1,350 / 219 m | 1,383 / 87 m | 17,155 / 13 m | 17,723 / 17 m | 13,010 / 49 m | 28,078 / 16 m | 0.06 | 4/4 vs 4/4 | **WARN** |

#### Wood types and structures

| | RW g-rw1 | RW g-rw2 | RW g-rw3 | RW g-rw4 | Vanilla f-van1 | Vanilla f-van2 | Vanilla h-van3 | Vanilla h-van4 |
|---|---|---|---|---|---|---|---|---|
| Distinct tree species (log-grown, within 256 m) | 11 | 11 | 10 | 13 | 3 | 4 | 6 | 5 |
| Trader camps (2 km) | 6 in 1.1 km2 (5.40/km2), nearest 30.0 | 6 in 1.1 km2 (5.33/km2), nearest 14.0 | 6 in 1.3 km2 (4.61/km2), nearest 10.0 | 4 in 1.2 km2 (3.19/km2), nearest 39.0 | 0 in 1.4 km2 (0.00/km2), nearest none | 1 in 1.4 km2 (0.73/km2), nearest 520.0 | 2 in 1.2 km2 (1.62/km2), nearest 79.0 | 4 in 1.3 km2 (3.14/km2), nearest 44.0 |
| Translocators (2 km) | 0 in 1.1 km2 (0.00/km2), nearest none | 0 in 1.1 km2 (0.00/km2), nearest none | 0 in 1.3 km2 (0.00/km2), nearest none | 0 in 1.2 km2 (0.00/km2), nearest none | 0 in 1.4 km2 (0.00/km2), nearest none | 0 in 1.4 km2 (0.00/km2), nearest none | 0 in 1.2 km2 (0.00/km2), nearest none | 0 in 1.3 km2 (0.00/km2), nearest none |

#### Header

- g-rw1: 205861 columns (0.206 km2), chunks 241/241, ground y 188..216 (mean 202), world height 1504
- g-rw2: 205861 columns (0.206 km2), chunks 236/236, ground y 173..300 (mean 209), world height 1504
- g-rw3: 205861 columns (0.206 km2), chunks 235/235, ground y 169..180 (mean 176), world height 1504
- g-rw4: 205861 columns (0.206 km2), chunks 235/235, ground y 136..225 (mean 165), world height 1504
- f-van1: 205861 columns (0.206 km2), chunks 241/241, ground y 24..139 (mean 79), world height 256
- f-van2: 205861 columns (0.206 km2), chunks 236/236, ground y 25..130 (mean 85), world height 256
- h-van3: 205861 columns (0.206 km2), chunks 235/235, ground y 95..239 (mean 138), world height 256
- h-van4: 205861 columns (0.206 km2), chunks 239/239, ground y 26..184 (mean 121), world height 256

## Verdicts after review

| Resource | Verdict | Blocks progression? |
|---|---|---|
| Loose stones, flint, sticks, reeds (cattail, tule), flax and other wild crops, berry bushes, mushrooms, wild beehives, resin logs, wood types | PASS (2 to 35 times vanilla's density; nearest 1 to 70 m; after per-plant parity, fruiting bushes 3.1, sticks 2.8, resin logs 6.2, hives 7.3 times, see below) | no |
| Clay (any) | PASS in reach in 4 of 4 seeds, but 2.7 times vanilla's columns per km2 (see below) | no |
| Blue clay | PASS (2 of 4 seeds, as vanilla: 2 of 4) | no |
| Fire clay | WARN: none in 4 of 4 seeds, vanilla 1 of 4 (252 columns/km2, a single seed); too small a sample to call a fail, recheck over a larger area | not early (fire clay is for fire bricks and crucibles-later steps); worth a larger-area recheck |
| Peat | PASS in reach, 3.8 times vanilla (see below) | no |
| Fresh water | PASS: in all 4 seeds, nearest 15 to 43 m (vanilla 8 to 26 m); fewer water columns than vanilla because the real rivers are narrow (ratio 0.33) | no |
| Sand | WARN: ratio 0.26, nearest 53 to 145 m (vanilla 12 to 77 m); vanilla's spawns include beaches | no (glass and mortar are later); worth watching |
| Gravel | WARN: ratio 0.04 against beach-heavy vanilla seeds, but in all 4 seeds, nearest 10 to 136 m (vanilla 0 to 85 m) | no |
| Ore hints (loose nuggets) copper and tin | PASS (copper hints in all 4 seeds, tin hints in 3; vanilla's samples show none of tin) | no |
| Copper ore, tin ore, zinc ore | PASS (0.84, 3.5 and 0.72 of vanilla; every seed has them within 256 m; nearest 6 to 67 m, tin up to 67 m) | no |
| Bismuth ore | WARN: 0.17 of vanilla, nearest 84 to 237 m (vanilla 4 to 64 m) | no: bismuth bronze is optional (tin bronze is the main alloy) |
| **Iron ore** | **FAIL**: present in 1 of 4 Real World seeds (seed 1002, 74,340 blocks/km2, nearest 21 m) against 4 of 4 vanilla seeds (nearest 23 to 105 m) | **yes: no iron within 256 m and 100 blocks down in 3 of 4 spawns** |
| Coal | PASS: 2 of 4 seeds in each kind of world (RW seed 1003 has 123,485 blocks/km2 at 52 m), same rate as vanilla | no, but half the spawns have none within 256 m, as in vanilla (needs travel) |
| Limestone | PASS: in 4 of 4 seeds (the extra `rw-limestone` lenses; vanilla's spawns held none within 100 blocks) | no |
| Halite | Not found in any of the 8 worlds (vanilla included): it lies deeper or farther in vanilla too | n/a |
| Sulfur | PASS (rare in both: 2 of 4 against 1 of 4) | no |
| **Saltpeter** | **FAIL**: 0.06 of vanilla's volume, nearest 87 to 219 m (vanilla 13 to 49 m), in all 4 seeds | not early: needed for gunpowder-type and later chemistry; not for bronze or iron |
| Traders (2 km) | PASS (RW 2.4 to 5.4 per km2 around the spawn, nearest 10 to 39 m; vanilla 0 to 3.1 per km2, nearest 44 to 520 m) | no |
| Translocators (2 km) | UNVERIFIED: 0 found in all 8 worlds including vanilla, so the counter (structure codes containing "translocator" in map-region data) is not finding them; use `/rwstruct` or `/wgen story` | unknown |

### Clay and peat after `ScaleWithWorldheight = false`

Clay (red, blue and fire together) in Real World is 442 to 9,816 columns per km2 (mean 4,800) against vanilla's 277 to 3,451
(mean 1,780), and peat is 7,165 to 20,811 (mean 14,000) against 0 to 9,248 (mean 3,700). The six-fold excess is gone: the
ratios are 2.7 and 3.8, inside the spread of the vanilla seeds themselves (vanilla clay is 12 times apart between seeds).
Real World spawns are picked on flat ground near water, where clay and peat form, so some excess is expected, and
clay now lies within 1 to 189 m in every seed. Blue clay is present in 2 of 4 seeds (vanilla 2 of 4); fire clay is absent
from all 4 (vanilla 1 of 4).

## Diagnosis of the FAIL and WARN rows

- **Iron (FAIL).** Vanilla's three iron deposits (`worldgen/deposits/metalore/iron.json`) are tied to host rocks: limonite
  to basalt, shale and chert; hematite to granite, peridotite, limestone and phyllite; magnetite to andesite, claystone,
  chalk, conglomerate and slate. `assets/realworld/config/ores.json` (line 43 on) adds sandstone as a fallback host for
  hematite only. The Coast Range under the spawns is mostly sandstone with granite below, so limonite and magnetite have
  little to sit in and hematite has only its sandstone fallback (poor and medium grade). Likely fix: give limonite and
  magnetite fallback hosts as hematite has (sandstone, shale, claystone), or raise iron's tries. Also check that the
  `followsealevel` iron deposits' depth band (yPosRel 0.45 +/- 0.4 of the sea level, which `OreDepth.cs` moves under
  the real ground) is mostly within 100 blocks: a part is deeper and is not counted here.
- **Saltpeter (FAIL).** Saltpeter coats cave walls in vanilla (y 16 to 70 of the vanilla column). Real World keeps the
  vanilla caves, `SaltpeterGuard` tests the vanilla y window against the virtual column (`OreDepthSystem.VanillaY`), and
  this count was 0.06 of vanilla. Probable cause: far fewer cave blocks in the window (our terrain pass replaces vanilla's
  GenTerra, and caves are carved by vanilla's cave generator before our strata change?), or the guard rejecting walls.
  Not checked in detail: `/rwores` gives the saltpeter depths (45 to 64 blocks at 71 to 114 down in earlier runs).
- **Bismuth (WARN).** Granite-only in vanilla; the fallback hosts in `ores.json` (lines 22 to 32) take sedimentary rock at
  poor and medium grade, and the spawn columns often have granite only below 20 to 30 blocks. Not blocking.
- **Sand and gravel (WARN).** Sources are beaches and alluvial gravel at river beds; Real World's coast is far from
  the spawns and its rivers are narrow. Both are present in all four seeds (nearest 10 to 145 m).
- **Fire clay (WARN).** One vanilla seed in four, none in the Real World seeds: sample size more than a cause.
- **Translocators and halite.** The counter misses translocators (0 in vanilla too): fix it before relying on the row. Halite
  was in none of 8 worlds; a deeper or wider survey is needed.

## Per-plant parity (2026-12-06)

The user chose "per-plant parity": what grows on a plant or tree comes at vanilla's rate per plant or tree, and is more
common per km2 only because Oregon is forest nearly everywhere (docs/GAMEPLAY.md, "Per-plant parity"). Rerun on seeds
1001 to 1004 with the same scenario and `REALWORLD_RIG_AUTOSAVE=0` (rows above marked "rerun"; other rows are the first run).
- **Berry bushes.** The thickets keep their 27,000 to 35,000 bushes a km2; 0.09 of them bear (2,356 to 3,065 a km2, row
  "bear fruit"), the rest are vanilla's barren wild bush. Target: vanilla's berry patches in a temperate forest, about
  2,800 fruiting bushes a km2 (worked out from blockpatches/berrybush.json; the vanilla spawns above are partly beach and
  grassland). `/rwprog` now also prints `berrybush-bearing` (bushes whose health state is not barren).
- **Resin logs.** 0.065 to 0.071 resin logs per resinous conifer log column (was 0.15 to 0.20); vanilla 0.050 per pine
  column (48 in 969 columns of the vanilla seeds).
- **Wild hives.** 1.0e-3 hives per log column (22 in 23,273; was 4.7e-3); vanilla 0.7e-3 (3 in 4,371, a small sample).
- **Sticks.** 920 a km2 on average, 2.8 times the vanilla seeds' 325 (the user's "about 3 times").

## How to rerun

```
# Real World world (the rig-locked.sh defaults), seed of your choice:
REALWORLD_RIG_AUTOSAVE=0 bash tools/clientrig/rig-locked.sh tools/clientrig/scenarios/progression-checklist.yaml <out dir> --seed 1001 --port 42801
# Vanilla standard world:
REALWORLD_RIG_AUTOSAVE=0 REALWORLD_RIG_PLAYSTYLE=surviveandbuild REALWORLD_RIG_WORLD="gameMode: 'survival'" \
  bash tools/clientrig/rig-locked.sh tools/clientrig/scenarios/progression-checklist.yaml <out dir> --seed 2001 --port 42801
```
Each run takes 3 to 4 minutes after the build. The report is the last block of "[rwprog] PQ ..." lines in the rig's server
console (%LOCALAPPDATA%/realworld-clientrig/run/server/console.txt, replaced by the next run: copy it out). The same command
works by hand in any world: `/rwprog [radius=256] [depth=100]` reports around the caller; `/rwprogen [chunkRadius=20]
[structBlocks=2000]` first generates the columns around the caller and logs trader camps and translocators (`/rwprogen 63 2000`
covers 2 km, about 12 minutes). `/rwprog` needs the controlserver privilege. It does not place or remove a block; `/rwprogen`
only generates chunks. The command lives in its own mod system, so it exists in vanilla worlds (the mod's Harmony patches
stay off there). The scratch parsers used here (`pq.py`, `table.py`) are in the session scratchpad
(`progression/checklist`); the PQ line format is documented at the top of ProgressionQa.cs.

Rig changes made for this (tools/clientrig/rig.py): `REALWORLD_RIG_PLAYSTYLE` selects the play style (vanilla baselines), and
`REALWORLD_RIG_AUTOSAVE=0` turns autosave off (`servermagicnumbers.json` `ServerAutoSave`): an autosave in the middle of a
long `/rwprogen` pregeneration crashed the server's chunk thread (vanilla's SQLite transaction error, in vanilla worlds too).
