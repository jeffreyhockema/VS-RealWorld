# P2 vegetation-class retunes for Washington (applied 2026-12-14)

**Applied 2026-12-14** (classes 86-89, crosswalk-evt.csv, Washington vegetation re-baked) with these changes from the draft: boxes in
whole degrees, since a row applies only in 1 degree cells wholly inside its box (W4 lat 46-49, lon -122..-120; W9 Palouse Prairie lat
46-48, lon -120..-117, and Columbia Plateau Steppe and Grassland only in lon -118..-117, the Palouse proper; W11 lat 46-49, lon -122..-117;
W12 lat 47-49, lon -123..-122); W4 takes pacificsilverfir 0.08 and noblefir 0.04 for the draft's noblefir 0.12, and snowberry for
"vinemaple (as snowberry)"; W12 drops sycamore (our sycamore is California's, not sycamore maple). The farmed Palouse still follows
its BpS's young column (cheatgrass steppe). W4 and W11 also got boxed BpS rows (crosswalk-bps.csv) and W11 the ruderal riparian
forest row, so clearcuts, fields and towns on those BpS in Washington regrow as the new classes too. Both in-place retunes applied
(they change Oregon too).

Written 2026-12-12. These need crosswalk rows (`tools/baker/crosswalk-evt.csv`) or new class ids, so they need a vegetation re-bake;
none is applied. Ids and mixes below use classes and plants that exist today (the P2 plants of 2026-12-12 included). W3, W5, W6, W9b
and W10 were done in P1 (classes 62-67). Class weights are relative; an understory entry that names a plant is read at run time, so
only the crosswalk rows and the new class ids need the re-bake. New class ids start at 85 (check `vegetation-classes.json` for the
next free id before writing; the tree work may take some).

## Crosswalk rows (insert before the generic row each one refines; first match wins)

| Row | EVT pattern | Class | Lat/lon box | Note |
|---|---|---|---|---|
| W4 | EVT 7018 (East Cascades mesic montane mixed conifer; read its exact EVT_NAME from the baker cache, the row is not in the csv by number) | `east_cascade_mesic_mixed` (new) | lon -122.2..-120.0, lat 45.9..49 | 4,951 km2 in WA, 1,482 in OR; the box keeps the Oregon rows as they are |
| W7 | `Subalpine Woodland\|Mesic Subalpine Woodland` | `subalpine_parkland` (retune in place, no row) | none | understory edit only; see below |
| W8 | (done: row 36, `east_subalpine_parkland`) | | | retune the mix with serviceberry-free alpine forbs below |
| W9 | `Palouse Prairie\|Steppe and Grassland` in WA | `palouse_steppe` (new) | lat 46.0..48.5, lon -119.5..-116.9 | splits WA's Palouse from Oregon's bunchgrass_steppe (row 94) |
| W11 | `Riparian,^Riparian$` (row 74) | `eastside_riparian_wa` (new) | lon -122.0..-116.9, lat 45.6..49 | keeps Oregon's `eastside_riparian` untouched |
| W12 | `^Developed-(Roads\|Medium Intensity\|High Intensity)` (row 16, `@disturbed`) | `puget_lowland_invaded` (new) | lat 46.9..48.8, lon -123.1..-121.7 | before row 16 |
| hardwood | `North Pacific (Broadleaf Landslide\|Lowland Mixed Hardwood-Conifer)` (row 40) | `westside_hardwood_conifer` (retune in place) | none | trees edit only; see below |

## New classes (JSON `trees` and `understory` as in the file)

**W4 `east_cascade_mesic_mixed`** (age young/mature like `east_moist_mixed_conifer`, id 37, which it copies):
trees grandfir 0.22, douglasfir 0.2, noblefir 0.12 (silver fir at the crest), westernlarch 0.1, engelmannspruce 0.08, westernhemlock 0.08,
redcedar 0.05, vinemaple 0.06, rockymaple 0.04, lodgepolepine 0.05. Understory mountainhuckleberry 0.22, vinemaple (as snowberry) 0.1,
thimbleberry 0.14, ninebark 0.06, oregongrape 0.09, beargrass 0.09, brackenfern 0.05, fireweed 0.05, avalanchelily 0.02.

**W9 `palouse_steppe`** (no trees; a few ponderosapine on edges via treeDensity 4):
bunchgrass 0.4, snowberry 0.1, wildrose 0.08, balsamroot 0.09, lupine 0.07, shootingstar 0.05, lomatium 0.05, phlox 0.05,
serviceberry 0.03, buckwheat 0.02, cheatgrass 0.06 (the young/disturbed column carries more).

**W11 `eastside_riparian_wa`**: trees cottonwood 0.28, willow 0.25, waterbirch 0.12, aspen 0.08, ponderosapine 0.04, douglasfir 0.04,
fremontcottonwood 0 (WA has none); understory wildrose 0.2, snowberry 0.18, sedge 0.14, rush 0.1, reedcanarygrass 0.15, knotweed 0.04,
bunchgrass 0.12, serviceberry 0.05, ninebark 0.02.

**W12 `puget_lowland_invaded`** (a `disturbed_thicket` extension): trees redalder 0.3, bigleafmaple 0.2, cottonwood 0.12, willow 0.1,
douglasfir 0.1, sycamore 0.04 (sycamore maple stand-in); understory blackberry 0.3, scotchbroom 0.1, englishivy 0.15, knotweed 0.06 (stream
edges: the NearWater patch already puts it there), reedcanarygrass 0.06, thimbleberry 0.08, snowberry 0.08, fireweed 0.07, holly omitted
(needs a plant).

## Retunes of existing classes (no crosswalk change; understory and trees are read at run time, so these can be applied without a re-bake)

- **`westside_hardwood_conifer` (id 15, EVT 7063 landslide forest)**: trees redalder 0.25 to 0.38, bigleafmaple 0.25 to 0.24,
  douglasfir 0.24 to 0.14, westernhemlock 0.12 to 0.08, cottonwood 0.02 to 0.08, vinemaple 0.05 to 0.06, redcedar 0.07 to 0.02.
- **`subalpine_parkland` (id 21)**: already has avalanchelily, westernanemone, heather and alaskacedar; add partridgefoot 0.04 and
  mountainhuckleberry 0.10 in place of the same weight of beargrass.
- **`east_subalpine_parkland` (id 67)**: trees and understory match W8 already; nothing to change.

## Why a re-bake

Only new class ids and crosswalk rows change the baked vegetation layer. The in-place retunes above do not. Recommended order: apply the
in-place retunes now, then add W4, W9, W11, W12 and re-bake Washington once.
