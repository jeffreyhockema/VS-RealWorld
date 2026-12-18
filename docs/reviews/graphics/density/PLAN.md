# Density plan (implemented 2026-12-16)

Implements the user's rebalance of 2026-12-16 on top of `STATIC.md` and `MEASURED.md`. All factors live in ONE place, `realworldassets/src/DensityPlan.cs` (constants and the `Rules` table at the top). It is applied at the end of `Wildlife.Apply`, in memory, in Real World worlds only. Not yet re-measured: the expected ratios below are model estimates from the measured per-species counts, not game results.

## Mechanism

For every land species that can spawn (vanilla's allowed species, our own rows, the supported mods' allowed rows):

* **species factor** f = size class x dry guild x the rule's own multiplier. Small 0.65, medium 0.9, large 2.0; dry/open guild x0.35; wolf 0.7 in total (measured 50/km2 against vanilla's 35).
* **tries and chance** (worldgen `TriesPerChunk`, runtime `Chance`) are multiplied by f x K x TierMax, with K = 1.19 and TierMax = 3.5 (the largest tier weight, raised from 1.5 on 2026-12-16 for the alpine natives).
* **runtime `MaxQuantity`** of each code is multiplied by f (rounded, at least 1). Measured steady state equals the worldgen count (MEASURED.md, runtime section), so the cap mainly sets the floor around a player after kills; it follows the species factor, not the tier. Group caps (`MaxQuantityByGroup`) are left alone: they are shared by many codes and do not bind at these values.
* **habitat tier per position** (the lowland mechanism). `OnTrySpawnEntity` fires for vanilla and modded species alike, in worldgen and at runtime. For every scaled species a try is kept with probability tierWeight / TierMax, one decision per herd (hash of the herd id, so herds are not split). Tries were inflated by TierMax, so expected density = f x K x tierWeight. The tier is read at the try position from the worldgen climate (`GetClimateAt(WorldGenValues)`) and the height above the sea:
  * rich lowland, weight 1.5: at most 300 m, rain >= 0.30, annual mean >= 7 C (Willamette floor, coastal lowlands, Central Valley);
  * dry/harsh, weight 0.8: rain < 0.22 (high desert, sagebrush);
  * alpine/subalpine, weight 1.0: above 1500 m or annual mean < 3 C and not dry. No discount (2026-12-16 correction: vanilla there is about as rich as typical land). The natives that use the high country in summer get an extra weight here: elk, black-tailed deer, black and brown bear x3.0 (`AlpineLarge`), marmots and pika x3.5 (`AlpineSmall`);
  * typical, weight 1.0: everything else (forest and foothills). If the climate cannot be read the try counts as typical.
  Riparian strips are not detected separately (they fall under whichever tier the position has; river valleys are mostly low and wet, hence rich). A dedicated water-proximity test could be added in `TierAt`.
* **ranges** (`DensityPlan.GoatRange`, `BighornRange`): a try of mountain goat or bighorn outside their real populations is refused (vanilla species, so this is a new handler; the entity files had no range). Goat: Olympics, Washington Cascades, Wallowas, Elkhorns, a small Mount Jefferson box; none in California or the rest of Oregon. Bighorn: Sierra crest, southern California ranges, Hart Mountain/Steens, Hells Canyon/Wallowas. The ranges were previously climate/height only (every dry hill), so this tightens them. Inside the ranges they get an extra factor (goat x2.0, bighorn x1.5) and are not in the dry guild, to bring alpine and Sierra food back toward vanilla. Mouflon (feral flocks), angora and valais (feral goats) keep their climate bands and the dry guild.
* **feral chickens**: `NotFromHere` no longer zeroes `chicken-*`. `DensityPlan` scales their tries and chance to 8 percent (vanilla measured ~120/km2 where valid, so about 10/km2), caps forest at 0.25, and refuses a try unless it is in the Willamette, Umpqua, Rogue or Central Valley box, at most 300 m, annual mean >= 9 C, forest <= 0.25 (vanilla's rooster also needs shrubs >= 0.5, rain >= 0.32 and tallgrass cells, which stay).
* **mods**: the same size classes (rows by domain and token), niche-capped: `NicheCaps` gives the most all mod species of a niche may add together (deer 0.033 animals per chunk, moose 0.012, canids 0.196, felids 0.0077; equal to our own target for the niche). FotSA's rows are 6x to 190x below vanilla already (STATIC item 11), e.g. mule + white-tailed deer 0.005 per chunk against 0.033, so the guard does not cut today. When FotSA deer/canids are installed our whitetail/fox/wolf are switched off, so the mod rows replace ours rather than stack; only elk, cougar and our mustelids stack with them. Reptile pack and Critters get the small factor by domain (their tries were never on disk: unverified).
* **not touched**: fish (Wildlife.cs doubling), birds, seals, whales, sea otters, sea turtles, `Birds/`, `BirdsConfig`.

## Classification (land species)

* small x0.65: raccoon, red fox, jackrabbit, cottontails (3), snowshoe hare, skunks (2), opossum, mountain beaver, ground squirrel, marmots (2), pika, pond turtle, desert tortoise, fence lizard, horned lizards, rattlesnakes; mods: kit/red/gray/island fox, squirrels, chipmunk, deer mouse, newts, frogs, ensatinas, geckos, crabs, snails, woodlice.
* medium x0.9 (wolf 0.7): pig, wolf, cougar, beaver, river otter, fisher, marten, wolverine, angora, valais and mountain goat; mods: gray wolf, coyote, bobcat, lynx.
* large x2.0: elk, black-tailed/whitetail deer, moose, black and brown bear, mouflon, bighorn, pronghorn, horse, burro; mods: mule and white-tailed deer, moose.
* dry guild x0.35 additionally: jackrabbit, desert and mountain cottontail, ground squirrel, tortoise, fence and horned lizards, rattlesnakes, angora, valais, mouflon, pronghorn, horse, burro; mods: kit fox, banded geckos. Marmots and pika left the dry guild (they live above the trees; they help alpine food). Bighorn and mountain goat are range-limited instead.
* Horses and burros are large x2.0 x dry 0.35 = 0.7 (they are rare gameplay animals). The user's list had "turtle" under small: the desert tortoise is small and dry.

## Per-species factors (tries and chance, before -> after the tier inflation; typical land keeps 1/1.5 of the "after")

The tries and chance columns below are the effective values in typical land (before x f x 1.19); rich lowland x1.5; dry land x0.8; alpine x1.0 (natives x3.0 or x3.5). The stored value is that times TierMax 3.5 (the tier filter throws the surplus away).

| species | class | dry | f | tries/chunk | chance |
|---|---|---|---|---|---|
| raccoon-common | small | - | 0.65 | 0.12 -> 0.139 | 0.0009 -> 0.00104 |
| fox-red | small | - | 0.65 | 0.075 -> 0.087 | 0.0006 -> 0.0007 |
| hare-jackblack | small | dry | 0.227 | 0.14 -> 0.057 | 0.007 -> 0.0028 |
| cottontail-brush | small | - | 0.65 | 0.12 -> 0.139 | 0.005 -> 0.0058 |
| cottontail-desert, -mountain (each) | small | dry | 0.227 | 0.12 -> 0.049 | 0.005 -> 0.0020 |
| snowshoehare | small | - | 0.65 | 0.12 -> 0.139 | 0.005 -> 0.0058 |
| skunk striped, spotted (each) | small | - | 0.65 | 0.05 -> 0.058 | 0.0006 -> 0.0007 |
| opossum | small | - | 0.65 | 0.05 -> 0.058 | 0.0006 -> 0.0007 |
| mountainbeaver | small | - | 0.65 | 0.05 -> 0.058 | 0.0004 -> 0.00046 |
| groundsquirrel | small | dry | 0.227 | 0.08 -> 0.032 | 0.0006 -> 0.00024 |
| marmot hoary, yellowbellied (each) | small | - | 0.65 | 0.07 -> 0.081 | 0.0005 -> 0.00058 |
| pika | small | - | 0.65 | 0.09 -> 0.104 | 0.0006 -> 0.0007 |
| pondturtle | small | - | 0.65 | 0.06 -> 0.070 | 0.0004 -> 0.00046 |
| deserttortoise | small | dry | 0.227 | 0.024 -> 0.0097 | 0.00015 -> 0.00006 |
| fencelizard | small | dry | 0.227 | 0.12 -> 0.049 | 0.001 -> 0.0004 |
| hornedlizard coast, desert (each) | small | dry | 0.227 | 0.04 -> 0.016 | 0.0005 -> 0.0002 |
| rattlesnake x5 (each) | small | dry | 0.227 | 0.04 -> 0.016 | 0.0004 -> 0.00016 |
| pig-eurasian | medium | - | 0.9 | 0.044 -> 0.071 | 0.0003 -> 0.00048 |
| wolf-eurasian | medium | - | 0.7 | 0.07 -> 0.087 | 0.0002 -> 0.00025 |
| cougar | medium | - | 0.9 | 0.0085 -> 0.0137 | 0.00004 -> 0.000064 |
| beaver | medium | - | 0.9 | 0.05 -> 0.080 | 0.0004 -> 0.00064 |
| riverotter | medium | - | 0.9 | 0.03 -> 0.048 | 0.0004 -> 0.00064 |
| fisher | medium | - | 0.9 | 0.012 -> 0.019 | 0.00012 -> 0.00019 |
| marten | medium | - | 0.9 | 0.02 -> 0.032 | 0.0002 -> 0.00032 |
| wolverine | medium | - | 0.9 | 0.003 -> 0.0048 | 0.00003 -> 0.000048 |
| goat-angora | medium | dry | 0.315 | 0.05 -> 0.028 | 0.005 -> 0.0028 |
| goat-valais | medium | dry | 0.315 | 0.02 -> 0.011 | 0.005 -> 0.0028 |
| goat-mountain (in range only) | medium | - | 0.54 | 0.05 -> 0.032 | 0.005 -> 0.0032 |
| deer-elk, deer-whitetail (each) | large | - | 2.0 | 0.006 -> 0.0214 | 0.0005 -> 0.0018 |
| deer-moose | large | - | 2.0 | 0.003 -> 0.0107 | 0.00025 -> 0.00089 |
| bear black, brown (each variant row; both genders) | large | - | 2.0 | 0.014 -> 0.050 | 1.5e-5 -> 5.4e-5 |
| sheep-mouflon | large | dry | 0.7 | 0.004 -> 0.0050 | 0.0001 -> 0.000125 |
| sheep-bighorn (in range only) | large | - | 3.0 | 0.07 -> 0.375 | 0.0001 -> 0.00054 |
| pronghorn | large | dry | 0.7 | 0.004 -> 0.0050 | 0.0004 -> 0.0005 |
| horse (bay) / burro (grey) | large | dry | 0.7 | 0.00114 -> 0.00143 / 0.00187 -> 0.00233 | x1.25 |
| chicken (feral) | - | - | 0.08 | 0.1 -> 0.008, valley farmland only | 0.001 -> 0.00008 |

MaxQuantity: each code's cap x f, rounded, at least 1 (small 3 -> 2, dry small 3 -> 1, large 2 -> 4, bighorn 4 -> 12, mountain goat 2 -> 4, wolf 5 -> 4).

## Expected ratio against vanilla (model estimates)

Built from MEASURED.md's per-species counts times f x K x tier (tier 1.0 at Alsea, 1.5 in the Willamette floor), chickens counted in vanilla (as in the user's headline) and 8 percent of them added back in valley farmland.

| site | class | vanilla | ours now | after | after / vanilla |
|---|---|---|---|---|---|
| Alsea (typical forest, tier 1.0, x1.19) | small | 398 | 644 | 495 | 1.24 |
| | medium | 86 | 118 | 114 | 1.33 |
| | large | 23 | 11 | 26 | 1.14 |
| | land total | 507 | 773 | 635 | **1.25** |
| Willamette (rich lowland, tier 1.5, x1.79) | small | 427 | 535 | 593 | 1.39 |
| | medium | 106 | 115 | 166 | 1.57 |
| | large | 25 | 22 | 68 | 2.7 |
| | land total | 558 | 672 | 827 | **1.48** |

Leather follows the class mix: small hides 527 -> about 340 (vs vanilla 209: 1.6x, from 2.5x), large hides 9 -> about 20 (vanilla 21: ~1x, from 0.43x); satiety rises with the large game (Alsea 1.25x, Willamette about 1.5x). The Willamette large ratio is high because vanilla has almost no large game there; the total is what the user targets. Rich lowland needed a tier weight of 1.5 (not 1.2) over typical because the measured Willamette site sits at 0.83x vanilla after the class factors, vanilla's open land is padded by 131 chickens and hares per km2 that we do not have, and the target there is 1.5x; tune `TierRich` after re-measurement.

By STATIC 3.3 habitat (ideal model, factors from the table; indicative only):

| habitat | tier | expectation |
|---|---|---|
| H1 Coast Range wet forest | typical (rich in the valleys) | about 1.25x (1.5x in lowland strips) |
| H2 Willamette grass/oak | rich | about 1.5x |
| H3 sagebrush steppe | harsh | the dry guild falls to 0.23 of its tries and bighorn is range-limited: ideal land density roughly 480/km2 against vanilla's 62: well above vanilla (vanilla has nothing that fits), no longer 26x |
| H4 Mojave | harsh | desert bighorn only in the southern California box; ours stays at or above vanilla's 299 in ideal terms; vanilla's gazelle/goat/hyena are shut out for the native rule |
| H5 Sierra mixed conifer | typical/harsh | food about 0.9 of vanilla (was 0.83): the Sierra crest bighorn and the large game (elk, deer, bear x2) lift it; the vanilla exotic goats stay shut out |
| H6 subalpine Cascades | harsh | in the real goat ranges (Washington Cascades, Olympics, Wallowas, Elkhorns, Mount Jefferson) food about 0.9 to 1.0 of vanilla (mountain goat x1.8, marmot and pika out of the dry guild, large game x2); outside them (the Oregon Cascades south of Jefferson, California) it stays about 0.4 to 0.6 of vanilla. Shortfall reported, not widened: no species lives there that is not already included |

## What could not be verified

* No game run: the table is arithmetic on the measured counts. `GetClimateAt(WorldGenValues)` inside a try during chunk generation has not been exercised (the code falls back to "typical" if it throws or returns null); whether the worldgen and runtime spawner pass the same herd id to every companion is assumed.
* Reptile pack and Critters tries are not on disk; they get their size factor blindly. Fauna of the Stone Age's numbers were read from the zips earlier (STATIC 2C).
* The 300 m / 1500 m / rain thresholds of the tiers are judgement; real metres are `pos.Y - sea level` (not the compressed vertical mode, which only matters above the tier thresholds).
* The real range boxes of goat and bighorn are my coordinates for the user's list (Mount Jefferson box is about 30 km wide; Death Valley's Panamint bighorn are left out).
* Group caps unchanged; the runtime floor effect of the new caps is untested after depletion.

## Revision 2026-12-16 (alpine natives, no range changes)

The user's rule is that harsh land is about 1.0x vanilla and never below. The first version discounted all land above 1500 m or under 3 C (weight 0.8) and left subalpine outside the goat ranges at 0.4 to 0.6x food. Now:

| constant | value | meaning |
|---|---|---|
| `TierHarsh` | 0.8 | dry only (rain < 0.22) |
| `TierAlpine` | 1.0 | above 1500 m or annual mean < 3 C, not dry |
| `AlpineLarge` | 3.0 | extra tier weight for elk, black-tailed deer, black and brown bear in the alpine tier |
| `AlpineSmall` | 3.5 | the same for marmots and pika |
| `TierMax` | 3.5 | = AlpineSmall (tries are inflated by it; keep probability = weight / TierMax) |
| `MountainGoatInRange` | 0.6 (was 2.0) | with the natives lifted, goats inside their ranges would overshoot; f = 0.54 |

Mountain goat and bighorn ranges are unchanged. Model (STATIC 3.3's ideal habitat satiety per km2, factors from the table, P = 1; elk is valid only from 2 C and the H6 row has no elk, so it is upside):

| habitat | vanilla satiety | now (this plan) | before the revision | ratio |
|---|---|---|---|---|
| H5 Sierra mixed conifer (alpine tier at 1700 m) | 362k | about 490k (deer 279k, wolf 70k, small 131k, cougar etc 10k) | 302k plan 0.9x | about 1.35x |
| H6 subalpine outside the goat ranges | 1109k | about 970k (deer 279k, marmots 601k, pika 49k, fox/squirrel/cougar 39k), plus elk if its 2 C minimum is met (+about 400k) | 0.4-0.6x | about 0.87x, up to about 1.2x with elk |
| H6 inside the goat ranges | 1109k | about 1160k (outside value + mountain goat 193k) | | about 1.05x, up to about 1.4x with elk |

H6 outside the goat ranges is close to, not certainly at, 1.0x: it leans on marmots (ideal 3.5x their pre-plan density per valid chunk, cheap food at 840 satiety each, hide 1 small) and on the elk assumption; Todd Lake (44.03, -121.69) is the check. If marmots look absurd in game, lower `AlpineSmall` and raise `AlpineLarge`. The harsh weight now applies to dry land only, so sagebrush and desert stay at about 1.0x of 1.25 x 0.8.

## Revision 2 (2026-12-16, lean high country)

The user revised the mountain rule: vanilla's mountains are rich only because of its exotic goat herds, so above the treeline the target is about 0.6-0.8x of vanilla's food, not 1.0x. Typical land stays 1.25x, rich lowland 1.5x, dry land 0.8.

| constant | was | now |
|---|---|---|
| `AlpineSmall` (marmots, pika) | 3.5 | 1.5 (patchy colonies) |
| `AlpineLarge` (elk, black-tailed deer: summer meadow game) | 3.0 | 2.0 |
| bears | 3.0 | 1.0 (no alpine boost) |
| `TierMax` | 3.5 | 2.0 (= `AlpineLarge`, the largest weight) |
| `MountainGoatInRange` | 0.6 | 0.8 (f = 0.72) |

Expected food against vanilla (same model as Revision 1, ideal habitats, P = 1):

| habitat | vanilla | now | ratio |
|---|---|---|---|
| H5 Sierra mixed conifer (1700 m) | 362k | about 400k (deer 186k, wolf 70k, small 131k, other 10k) | about 1.1x |
| H6 subalpine outside the goat ranges | 1109k | about 500k (deer 186k, marmots 258k, pika 21k, other 39k); about 790k with elk if its 2 C minimum is met | 0.45x, about 0.7x with elk |
| H6 inside the goat ranges | 1109k | about 760k (plus mountain goat 257k); about 1050k with elk | 0.69x, up to about 0.95x with elk |

H6 outside the goats is at the low end without elk because marmots and pika are deliberately patchy; elk is the lever (the elk's 2 C minimum is borderline at Todd Lake). Sierra conifer at 1700 m stays about 1.1x because it has forest, wolves and deer (it is the alpine tier by height only).

Seasonal elk/deer (summer meadows in, winter out) was not done: `OnTrySpawnEntity` does not say whether a try is worldgen or runtime, so a season weight would also thin the herds a chunk gets when it is generated (by the date it is generated). It would need a way to tell the two apart, i.e. more than the existing hook.

## Revision 3 (2026-12-16, after the re-measure at HEAD 6bb86190)

Re-measure (MEASURED.md "Re-measure after the plan"): Alsea 2.08x, Willamette 1.79x, east dry 2.87x (1.07x without bighorn lambs), alpine 1.47x against targets 1.25 / 1.5 / 1.0 / 0.7; food 2.41x and leather 2.7-2.8x in the lowlands; large class 3.8-4.7x.

Causes found in the code:
1. **The tier weights were absolute, not relative.** K 1.19 was calibrated to make typical land 1.25x, and TierRich 1.5 then multiplied on top, so rich lowland came out at 1.19 x 1.5 = 1.8x of the pre-plan counts. Both measured lowland sites (Alsea valley floor, Willamette) are under 300 m with rain and temperature above the rich thresholds, so both are the rich tier; Alsea cannot be told apart from Willamette by the tier rule (both read about 55-60 percent forest in the map).
2. **Young bypassed the plan.** The try handler fires for each entity of a herd, companions included. Lambs, kids and pronghorn fawns have no spawn conditions of their own, so they were never in the scaled table and always passed, while the adult male was refused (range, tier): 568 bighorn lambs per km2 with no adults. Fixed: every type that matches a rule is registered, with or without spawn conditions, so the young get their adults' range, tier and rain checks (the herd decision is one hash of the herd id). The same flaw was in `OwnFauna` (byCode skipped types without spawn conditions): the young of our own species leaked out of their boxes; registered there too (OwnFauna.cs, one line).
3. **No feral chicken:** the forest limit 0.25 (set in the entity's own conditions and again in the handler) failed at the Willamette site, which reads 54-58 percent forest, and the hens and chicks (no spawn conditions) were not in the handler's chicken set, so they would have appeared without a rooster. Now `ChickenMaxForest` 0.45, `ChickenShare` 0.10, and every chicken type is in the set. Could not be verified in game: whether a rooster try finds its cells (shrubs >= 0.5, tallgrass, rain >= 0.32) at that forest density.

Constants, before -> after:

| constant | before | after | reason |
|---|---|---|---|
| `Small` | 0.65 | 0.80 | with K 1.0 and rich weight 1.2: small 1.45x vanilla at rich lowland (measured 1.74x at f x K x 1.5 = 1.16) |
| `Medium` | 0.9 | 0.85 | medium 1.4x (measured 2.2x at 1.61) |
| `Large` | 2.0 | 1.0 | large 1.5x (measured 4.3x at 3.57) |
| wolf Mul | 0.7 / Medium (f 0.7) | 0.5 / Medium (f 0.5) | wolf measured 93 per km2 vs vanilla 35 |
| `K` | 1.19 | 1.0 | the tier weights are now the whole habitat scale |
| `TierRich` / `TierTypical` / `TierHarsh` | 1.5 / 1.0 / 0.8 | 1.2 / 1.0 / 0.8 | relative to typical (rich 1.5x : typical 1.25x) |
| `TierAlpine` | 1.0 | 0.7 | alpine at 0.6-0.8x of vanilla (a 0.55 would land at about 0.55x) |
| `AlpineLarge` (elk, deer; absolute weight) | 2.0 | 1.0 | |
| `AlpineSmall` (marmots, pika; absolute weight) | 1.5 | 1.0 | |
| raccoon above 1500 m / under 3 C | weight 1.0 | 0 (none) | alpine small was 470 per km2 from raccoon, fox, snowshoe hare |
| fox above 1500 m / under 3 C | 1.0 | 0.5 x 0.7 | |
| `DryGuild` | 0.35 | 0.7 | east dry measured 1.07x of vanilla with 190 marmots per km2 that are now cut, so the rest of the guild is raised to keep the dry site near 1.0x |
| `MarmotMinRain` (new) | none | 0.30 | no marmots on open steppe (Fort Rock reads dry, rain under about 0.22) |
| `TierMax` | 2.0 | 1.2 (= `TierRich`) | |
| `ChickenShare`, `ChickenMaxForest` | 0.08, 0.25 | 0.10, 0.45 | |
| `MountainGoatInRange`, `BighornInRange` | 0.8, 1.5 | 0.8, 1.5 | unchanged (f 0.68 and 1.5; before the K x tier change they were about 1.3x higher) |

Predicted per-site ratios (arithmetic on the re-measured counts times the change in effective factor; the large class carries the most uncertainty):

| site | tier | small | medium | large | land total | target |
|---|---|---|---|---|---|---|
| Alsea (rich by the rule) | 1.2 | about 1.45x | about 1.4x | about 1.5x | about 1.45x | 1.25x |
| Willamette | 1.2 | about 1.4x | about 1.4x | about 1.5x | about 1.45x | 1.5x |
| typical forest and foothills | 1.0 | about 1.2x | about 1.2x | about 1.25x | about 1.2x | 1.25x |
| east dry (Fort Rock) | 0.8 | about 1.0x | about 0.2x | about 0.4x of vanilla's few | about 1.0x (lambs gone, marmots cut, guild 0.7) | 1.0x |
| alpine (Todd Lake) | 0.7 | about 0.7x | tiny | about 0.4x | about 0.55-0.65x | 0.7x |

Food at the lowlands should fall from 2.4x to about 1.4x, leather from 2.7x to about 1.5x (it is mostly small hides; small 1.45x is the floor if the total is to hold 1.45x; lower `Small` to 0.7 to bring leather to 1.35x and the total to 1.35x). Alsea lands on the rich tier and will read about 1.45x against its 1.25x target; separating it from the Willamette floor would need a map input the try hook does not have (the forest map reads the same at both sites).

Not touched: gamebirds (`BirdPopulation`), `CheatMenu.cs`, lang files. Left as is: ModFauna's own range handler has the same companion flaw for the young of mod species (not part of this task; FotSA young would pass its range).

## Revision 4 (2026-12-16, after round 3)

Round 3 (MEASURED.md "Round 3 (Revision 3)"): Alsea 1.12x (1.45x without vanilla's chickens), Willamette 1.08x (1.41x), east dry 0.55x, alpine 0.49x, food 0.74 / 1.34 / 0.43 / 0.37; no feral chicken anywhere.

**Is there a non-linear cause for the medium/large collapse (Alsea large 88 -> 10, wolf 93 -> 0)? None found in the code.** Checked against the decompiled `GenCreatures`: one `GetNextUniqueId()` per herd, then `TriggerTrySpawnEntity` per entity with that same id, so my keep decision (hash of the herd id) is identical for the leader and every companion: it is applied once per herd, not per animal. Niche caps only touch mod rows (`Niche` set only for FotSA/Critters types) and are not active in the rig. `MaxQuantity` is a runtime cap and does not enter worldgen; young are not counted against it. The tier weight acts once (keep = weight / `TierMax`, tries inflated by `TierMax`). The same constants gave Willamette wolves 38 and elk 27 per km2, i.e. on target; Alsea's medium (21) and large (10) are 4 to 20 animals per disc (+/- 40 to 60 percent each) and its wolf and whitetail zeros are most likely sampling of rare herds. So this is a constants step, not a bug fix (a 0 of an expected 5 to 10 herds is unlikely, so the new `/rw wildlife` line below also reports the kept and refused counts to look for a site-specific cause).

Constants, before -> after:

| constant | before | after |
|---|---|---|
| `Medium` | 0.85 | 1.0 (wolf stays at f 0.5 through its own multiplier) |
| `TierHarsh` (dry land) | 0.8 | 1.0 |
| `TierAlpine` | 0.7 | 0.85 |
| `AlpineLarge` (elk, deer) | 1.0 | 1.3 |
| `TierMax` | 1.2 | 1.3 (= `AlpineLarge`, the largest weight) |

Predicted: east dry about 0.7x (0.85x without chickens), alpine about 0.6x (0.75x without chickens; food up with the elk weight), Alsea and Willamette +15 to 18 percent in the medium class only (Alsea about 1.15x, food about 0.85x; Willamette unchanged within noise). Rich lowland is still 1.2 x typical.

**Feral chickens: path walked.**
1. Vanilla's rooster conditions reach the code: `NotFromHere` skips `chicken-*`, `Wildlife.Apply` does not touch them, `OurPlantsAsSpawnCells` adds our grass to its `tallgrass-*` cell (it also lists plain `air`), the `DensityPlan` chicken block scales tries 0.1 -> 0.01 and chance 0.001 -> 0.0001 (10 percent; there is no hash for chickens, the share is the tries) and caps forest at 0.45. Hens and chicks come as companions through the same handler (in the set since Revision 3).
2. Where it dies, most likely: the handler's `GetClimateAt(WorldGenValues)` on the world-gen block accessor. In rounds 2 and 3 a null or thrown climate returned false, so every chicken try was refused if that accessor gives no climate (the tier filter silently falls back to "typical" in the same case, so only the chicken rule was affected). Now an unreadable climate does not veto: the box (Willamette 43.55-45.75 N, -123.65..-122.5 W covers the round-3 site), the height (<= 300 m above the sea) and the spawner's own forest, rain and shrub tests decide, and the annual-mean minimum (9 C) is also set on the worldgen conditions.
3. Also in the way: the rooster needs shrubs >= 0.5 and forest <= 0.45; at the Willamette site (forest 0.55, shrubs 0.54) only the open, shrubby patches pass, and a try needs 3-5 valid cells at once. At 10 percent that is about 10 tries per km2 and probably one or two groups per km2 where it works, so a single disc can still show zero. It can only be confirmed in game: `/rw wildlife` now ends with "density plan: ... feral chicken tries seen N: out (too high, outside the valley boxes, too cold), allowed M"; after `/rwprogen` at the Willamette centre N > 0 shows the rooster reaches the handler, and `/entity count` of `chicken` shows the result.

## Revision 5 (2026-12-16, after round 4; the last tuning step)

Round 4 (two seeds): Willamette and east dry on target, feral chickens appear at Willamette (2-4 per km2), Alsea count high (1.58x chicken-free) but food 0.78x (medium 0.43-0.51x, large 0.33x), alpine noisy (seed 424242: 264 marmots per km2, 129 of them hoary, at Todd Lake).

1. **Marmot ranges.** The `marmot-` row was one row for both species with no range boxes, so hoary marmots spawned anywhere above 1300 m with rain >= 0.30 (the Oregon Cascades included). Split into two rows in `OwnFauna.cs`: hoary marmot: northern and central Washington Cascades (46.4-49.0 N, -122.2..-119.5) plus the Okanogan and Selkirk highlands (48-49 N, -118.5..-116.9); none in Oregon or California (the Olympic marmot is another species and not in the mod). Yellow-bellied marmot: 35.8-49.0 N, -121.9..-114.0 (east of the Cascade crest, Blue and Wallowa Mountains, Sierra, Great Basin; not the Coast Range or Olympics). The young are covered: since Revision 3 `OwnFauna` registers every type a row matches, with or without spawn conditions, so lambs-style orphans cannot slip through, and the plan's own `marmot-` rule (rain floor 0.30) also matches the young. Other alpine species checked: pika (American pika lives in the Cascades, Sierra and Wallowas; it keeps its 1500 m floor and no box is needed in Oregon), mountain cottontail, snowshoe hare, wolverine, fisher, marten, pronghorn, ground squirrel and mountain beaver already have boxes; mountain goat and bighorn have theirs from the plan. Nothing else alpine is in the wrong state.
2. **Alsea medium/large: the cause was a forest and shrub cap on the deer.** Our "whitetail" type is the black-tailed deer stand-in. Vanilla's whitetail conditions cap forest and shrub density at 0.75 each (`deer-adult.json`), and the Coast Range reads shrubs 0.75-0.90 (centre of the Alsea site: forest 0.39, shrubs 0.90), so the deer were shut out of the dense Coast Range forest altogether (round 1 already had whitetail at 2 per km2 there; rounds 3 and 4 had none). `Wildlife.cs` now sets `MaxForest` and `MaxShrubs` to 1 for it (worldgen and runtime), like the elk (which already had 1 and 1). Elk, pig and wolf are not excluded: their forest/shrub limits, climate and ranges admit the Alsea, and the Willamette result with the same constants shows the rest works. True white-tailed deer stay out of the Alsea: they come only from FotSA's white-tailed row (the Columbian populations: lower Columbia, Umpqua, Willamette floor, NE Washington boxes). No site-specific weight was added.
3. **`AlpineSmall` 1.0 -> 0.5** (marmots, pika above the treeline). **`Small` 0.80 -> 0.72**: small animals are 90 percent of the animals at Alsea and Willamette; with the deer back the total falls and food rises.

| constant | before | after |
|---|---|---|
| `Small` | 0.80 | 0.72 |
| `AlpineSmall` | 1.0 | 0.5 |
| whitetail MaxForest / MaxShrubs (Wildlife.cs) | 0.75 / 0.75 | 1 / 1 |
| hoary marmot | anywhere | Washington boxes only (OwnFauna row) |
| yellow-bellied marmot | anywhere | east of the crest, 35.8-49 N (OwnFauna row) |

Predictions (arithmetic on the round-4 means; Alsea large depends on how many deer the Coast Range now supports):
* Alsea: small 1.41-1.47 -> about 1.28-1.32 of vanilla (x0.9), large 0.33 -> about 0.7-0.9 (deer back, 2.5-5 per km2 of ours at the old tries), medium about 0.45-0.5; chicken-free total about 1.45 (1.1 with chickens), food 0.78 -> about 0.95-1.05.
* Willamette: small x0.9 -> chicken-free about 1.42, with chickens about 1.1 (still inside the definitional gap; food about 1.15x).
* East dry: small x0.9 -> chicken-free about 0.8, with chickens 0.65 (`DryGuild` 0.7 -> 0.85 would add 20 percent; left).
* Alpine: no hoary marmots in central Oregon, yellow-bellied halved: seed 424242 falls from about 613 to about 380-400 per km2 (chicken-free about 1.0); seed 777001 about 280-300 (about 0.7-0.75 chicken-free); the mean about 0.85 chicken-free (0.65 with chickens) against the 0.7 target.

## Revision 6 (2026-12-16, the last two fixes)

1. **Height limits.** The spawner reads relative height as 1 + (Y - 110) / (MapSizeY - 110) above the sea (`GenCreatures` line 417), and `Wildlife.RelativeY` builds the same number from real metres (1 + blocks / (MapSizeY - sea), blocks compressed above 1500 m), so a limit set from metres is right in any world height. The old values were not the cause at the Alsea, but several were still wrong in the tall world: elk had a literal `MaxY 2` (the world roof, not a real elevation), vanilla's bear 1.6, pig 1.3 and moose 1.5 are fractions of a 256-high world (a few hundred metres here). Now from real elevations, in worldgen and runtime: black-tailed deer (whitetail type) up to 1800 m, elk up to 2700 m, black and brown bear up to 3000 m (brown bear had no edit), feral pig up to 1500 m. Wolf and fox have no height limit; moose stays shut out by its climate.
2. **The likely cause of the missing Alsea deer and elk is the spawn cell, not the height.** Vanilla's deer and elk may only spawn inside `air`, `tallgrass-*`, `snowlayer-1` and `flower-*`; the Coast Range floor at surface+1 is ferns, shrubs, salal and tall plants (ours), none of which are in the list, while the pig's list includes `fern-*` and `leaves-*` and the Alsea pigs were normal. Deer and elk now also accept vanilla's `fern-*` and our `fern-*`, `shrub-*`, `tallplant-*`, `fruitingbush-*` and `heather-*` (worldgen and runtime; `DensityPlan.DeerCells`). The Willamette deer, in grass and flowers, never had the problem. This is a hypothesis from the data (forest and shrub caps, ranges and climate admit the Alsea; the height box is far above the hills), not seen in game: the check is a deer or elk count at the Alsea disc.
3. **`DryGuild` 0.7 -> 1.0** (east dry measured 0.60x against 1.0): the dry/open guild now keeps its size-class factor only. Predicted east dry about 0.85x (a factor 1.43 on the guild species, which are most of the dry land animals).

| constant | before | after |
|---|---|---|
| `DryGuild` | 0.7 | 1.0 |
| elk MaxY | world roof (2) | 2700 m |
| black-tailed deer MaxY | 3000 m | 1800 m |
| black bear MaxY | vanilla 1.6 | 3000 m |
| brown bear MaxY | vanilla 1.6 | 3000 m |
| feral pig MaxY | vanilla 1.3 | 1500 m |
| deer and elk spawn cells | air, tallgrass, flowers | plus ferns, shrubs, tall plants, fruiting bushes, heather |

## Revision 7 (2026-12-16, spawn audit; SPAWN-AUDIT.md)

One line per fix, with what it should change. Everything here is built; nothing is verified in game yet (no rig runs by this session).

1. **Temperature at altitude (general).** Decompiled: worldgen compares `GetScaledAdjustedTemperatureFloat(rawMapTemp, seaLevel * 0.09)`, a fixed nine blocks of altitude, and the runtime spawner reads the climate at 1.09 x sea level; with our `ScaleDist` near zero both compare a sea-level-equivalent, un-lapsed temperature (a mountain looks as warm as the coast). `DensityPlan.OpenTemperature` now copies each species' worldgen temperature limits onto its rule, opens the engine's check (-100..100; the runtime one only where it equalled worldgen's, so reptile activity bands stay) and `OnTry` refuses a try when the real `WorldGenTemperature` (lapse 6.5 C/km) at the spot is outside the limits. Young and mates use the adults' rule. Effect: at Fort Rock (7.1 C) horse (4..14) and goats fit and the burro (12..28) is shut out; brown bear and wolf follow their limits at altitude; warm-floored species no longer spawn on mountains. The server log lists the limits taken per rule; `/rw wildlife` shows "by temperature" with a count per species. Side effect to watch: elk MinTemp lowered 2 -> -6 so alpine elk are not cut by the real temperature.
2. **Deer and fox rain floor.** Black-tailed deer (whitetail rows) and red fox `MinRain` 0.25 -> 0.12 (Fort Rock reads 0.21); fox `MaxForest`/`MaxShrubs` 0.75 -> 1. Expect mule deer and foxes at Fort Rock and the east dry sites.
3. **Pika.** `MaxForest` 0.20 -> 0.60, `MinM` 1200, and a real range as boxes: Washington and Oregon Cascades, Mount Shasta and Lassen, the Sierra, Wallowas and Blues, Steens and Hart, the Warner and Great Basin ranges, the Klamath-Siskiyou and the northern Washington ranges; none in the Olympics or the Coast Range. Expect pikas at Todd Lake and on talus above the trees, none at Alsea.
4. **Reptiles.** Range gap closed over Fort Rock, La Pine and the Klamath Basin (42-44 N, -121.8 to -120.3) for the Northern Pacific rattlesnake and the desert horned lizard (horned lizard `MinT` 8 -> 5). The cause of the zero counts (rattlesnake, horned lizard 0 in every run, fence lizard 4) was **not isolated statically**: their worldgen conditions have the same shape as the cottontail's, which works, so the range gap (they were boxed away from every measured site) is the likely cause for rattlesnake and horned lizard. A spawn probe at Fort Rock is needed for the fence lizard.
5. **Cells.** The deer understory cells (ferns, shrubs, tall plants, fruiting bushes, heather) now also go to black and brown bears, the wolf and the FotSA mule/white-tailed deer.
6. **Marten.** Coastal box extended south to 40.8 N (the Oregon Coast Range at the Alsea, 44.4 N, was outside it).
7. **Critters.** Squirrels' runtime `MaxRain` 0.6 -> 1 (all three rows). Crabs gain `realworld:wetsand-*` as a spawn cell (our beaches turn the top two sand blocks into `realworld:wetsand-limestone`, which is not `sand-*`).
8. **Freshwater fish.** Bass, carp, catfish, walleye, pike and shad get `realworld:riverwater-*` beside the lake water they already had (as salmon and trout have).
9. **Moose by climate.** Vanilla moose (annual mean -19..-4 C) never spawned. Its conditions are now edited like the elk's (temperature opened, rain 0.3, 500 to 2500 m) and the plan applies a rule: the coldest month (`WorldGenTemperature` less `RealClimate.HalfRangeAt`) at or below -4.5 C, north of 44.5 N. NE Washington (Selkirks, Okanogan), the Wallowas and the Blues (half-range 11-13 C) come out at about -5 to -7; the Oregon Cascades and Coast Range (8-9 C) at -2 to -4; the Sierra is excluded by latitude. The FotSA moose gets the same rule on top of its existing box. A try whose half-range cannot be read is refused (the read may fail on a worldgen thread, leaving runtime spawns only).
10. **Feral pigs, rarer.** Class factor x0.28 (`PigMul`), and a regional share per try: California (32-42 N) 1.0, SW Oregon (42-43.6 N) 0.6, the Willamette and west Oregon valleys 0.3, nowhere else. Target about 17-25 a square kilometre in California (half of vanilla's 32-42) and about 5-8 in the Willamette (was 58-134).
11. **Wolves** unchanged in range (only the cells and the temperature rule apply).
12. **Hieronymus amphibians** (`ModFauna` rows): rain floor 0.60 for painted ensatina (was 0.90, above our 0.804 ceiling), red-bellied newt (0.80), Oregon ensatina, rough-skinned newt (0.75), northern red-legged frog and Cascades frog; `MaxShrubs` 1 for the four salamanders (was 0.7 to 0.8). Pond frogs also spawn in `realworld:riverwater-*` and our tall plants (reeds, sedges), with the river-water tries kept at 0.3 (`RiverShare`).
13. **Mouflon (decided 2026-12-16).** `sheep-mouflon-*` is out of the wild spawns, young included (`NotFromHere`/`FromHere`, commit 21ef273a); the entity type stays for spawn commands and taming; removed from the dry guild and plan tables; the zoo drops it because it only lists types with live spawn conditions; GAMEPLAY.md updated.

Not verified: the reptile cause, the deer/elk/bear cells on the Coast Range floor, the temperature probe on the worldgen thread, the moose winter rule on real ground, and the pig numbers.

## Revision 8 (2026-12-17, round 7 measured; MEASURED.md "Round 7")

1. **Feral goats and horses.** Round 7 at Fort Rock: angora 35-45, valais 14-16, horses 16-21 a square kilometre (site 1.34x); at Todd Lake seed 1 (1900 m) angora 102, valais 57, horses 22. Now: `GoatMul` 0.33 (angora, valais; set it to 0 to shut feral goats out, one constant), `HorseMul` 0.5, and the new `Rule.MaxM` (`FeralMaxM` 1500 m above the sea) refuses goats, horses and burros above it. Factors and a height rule, no boxes. Expect Fort Rock goats about 12-15 plus 5, horses 8-10; none at Todd Lake.
2. **Feral pigs, Willamette.** Shares halved: SW Oregon 0.6 -> 0.3, the Willamette and west Oregon valleys 0.3 -> 0.15 (15 a square kilometre measured against 5-8 targeted). California stays 1.0.
3. **Reptiles at 0: likely cause found.** Our reptile entity files carry `maxLightLevel 8` with `lightLevelType onlyBlockLight` in their **worldgen** conditions (nothing else of ours does; the cottontail has them only in the runtime block). Worldgen reads light with `GetLightLevel(pos, 2)` (max light, whatever the file's type says) before the chunk is lit, so the cap of 8 can only pass a column that is dark; open steppe never is. Removed from the worldgen blocks of the rattlesnake, horned lizard and fence lizard (the runtime blocks keep their light rules). This is from the code and the file diff, not yet confirmed in game: expect lizards and rattlesnakes at Fort Rock and the dry sites; if they stay 0 the probe below shows which test fails.
4. **Alsea deer and elk.** Checked the collision hypothesis in the code: `GenCreatures.CanSpawnAtConditions` ends with `IsColliding(type.SpawnCollisionBox grown 0.1, position)`, which tests every block the box touches (about 1.3 wide for a black-tailed deer, more for elk). But every understory block of ours (shrub, fern, tallplant, fruitingbush, heather, grasses, flowers, groundcover) and our leaves have `collisionbox: null`, so none of those can block. What does block a box is a solid block: trunks (1 x 1), logs, boulders, and any block with a full-cube default. In dense Coast Range forest a trunk beside the cell is plausible, but this is not shown. No change made (nothing in the plants to fix); a diagnostic was added instead (next point).
5. **Diagnostic.** `/rw wildlife` now ends with "spawn probe" lines for black-tailed deer, elk, the northern Pacific rattlesnake, fence lizard, desert horned lizard and the angora goat (`SpawnProbe.cs`): 400 random columns within 160 blocks of the player, the cell taken at the terrain height map + 1 as worldgen does, and for each column the first test failed: cell block (with the commonest cell blocks named), ground, rain, forest, shrubs, forest-or-shrubs, height, and the box fit (naming the blocks that block it). It runs against the loaded world, so the light test (worldgen's runs before lighting) is not part of it. Run it at the Alsea and Fort Rock.

Not verified: the light-cap cause (3) and the whole Alsea deer question (4).

## Revision 9 (2026-12-17, terrain slabs block the spawn cell; round 8 probe)

The round 8 spawn probe showed why every species was thin: Real World's terrain slabs (`realworld:forestfloorslab-*`, `gravelslab-*`, `soilslab-*`, and the other half-height ground blocks) lie in the cell at height map + 1, where both spawners look. No species listed them, so the cell test failed (Alsea: 13 of 400 columns passed for deer and elk, 53 for the fence lizard; Fort Rock 63-74 of 400 for every species), and in world gen the half-height collision box of the slab also overlapped the animal standing at the cell's floor ("box does not fit": 172 of 400 for deer at the Alsea).

1. **Cell test, general.** `Wildlife.SlabCells` finds every block that is an `ITerrainSlab` (by interface, so new slab families are covered), builds one wildcard per family, and adds them to the worldgen and runtime `insideBlockCodes` of every entity type that tries the surface (`tryOnlySurface`) and lists `air` (vanilla, ours, supported mods). Water, underwater and burrowing species have no `air` cell and are untouched. The server log says how many families and types.
2. **Box test, general (base mod).** `TerrainSlabs.SpawnOnSlab`, a Harmony prefix on `GenCreatures.CanSpawnAtConditions`: when the cell is a terrain slab, the position is lifted by the slab's collision height (`boxes[0].MaxY % 1`), so the animal stands on the slab and the box test runs from there. This is the same rule the runtime spawner already uses (`CanSpawnAt_offthread` adds `collisionBoxes[0].MaxY % 1` to the spawn y for the cell block), so **the runtime spawner needed only the cell fix**. The height map is untouched (snow, plants and ruins read it). The patch is wrapped in try/catch and registered with the other slab patches (`Try(... "animals spawned on slabs")`); a failure logs the same slab error.
3. **Probe.** `/rw wildlife` spawn probe lines now show the pass percentage and a count of columns where the animal stands on a slab or layer; it applies the same lift, so after the fix a pass rate near the forest and shrub limits (not 3 percent) is the check. Round 9 targets: Alsea deer and elk well above 50 percent, Fort Rock 80 percent or more.

Densities will rise a lot, species by species by the old pass rate (deer and elk at the Alsea by a factor of up to 10 or more; the lizards about 3 to 5; Fort Rock species 1.5 to 3 times). Every constant was calibrated on the old, low pass rates, so expect to bring down, in this order:
* `K` (global) and the class factors `Small`, `Medium`, `Large` (they were tuned up to make up for the lost columns);
* the tier weights `TierRich`, `AlpineLarge`, `AlpineSmall` (alpine columns are mostly slab-free, so they should rise least: the lowland-to-alpine ratio will have to be redone);
* `DryGuild` (Fort Rock's gravel and soil slabs were 85 percent of cells);
* `PigMul`, `GoatMul`, `HorseMul` and the chicken share, which were cut for an overshoot that was partly built on the old pass rates;
* the mod niche caps (`NicheCaps`) and ModFauna/OwnFauna tries for species whose own tries were inflated to compensate (pronghorn, marmots, pikas).
Retune after one round at the new pass rates rather than now.

Not verified: that the slab patch applies in game (check the server log for the slab patch error and the probe's pass rate); the lift of an animal on a slab in world gen (it should settle on the slab; the runtime path is the vanilla rule).

### 9b (2026-12-17): the slope lift

Round 9 at the Alsea: deer and elk pass 5 percent (20 of 400), failing "box does not fit" 357 times; the blockers are `forestfloor-1`, `forestfloorslab-1` and neighbours. Confirmed in the decompile: `GenCreatures.CanSpawnAtConditions` ends with `IsColliding(SpawnCollisionBox grown 0.1, posAsVec)`, and the runtime `CanSpawnAt_offthread` has the same test (`collisionTester.IsColliding(..., vec3d, alsoCheckTouch: false)`); each looks only at the cell's own floor, and a deer box of about 1.3 wide reaches the neighbouring columns, whose ground is higher uphill on the steep Coast Range.
* **Fix, both spawners** (`TerrainSlabs.TryLift`, Harmony transpilers on `GenCreatures.CanSpawnAtConditions` and `ServerSystemEntitySpawner.CanSpawnAt_offthread` that route the one `IsColliding` call through it): if the box collides, the animal is lifted in quarter blocks to the first height where it fits, never above the top of its cell (one block over the cell floor, slab lift included), and the position (the spawn position the caller keeps) is changed in place. The animal then settles onto the slope; nothing spawns in mid-air or beyond a block up. A failure to patch is logged with the other slab patches.
* **Probe:** applies the same `TryLift` and prints a "slope lift (quarter blocks)" histogram next to the pass rate. Expect Alsea deer and elk well above 5 percent.
* Not verified in game: that the transpilers found their call sites (the probe pass rate and a rise in deer and elk at the Alsea are the check).

## Revision 10 (2026-12-17, the retune after the slab and slope fixes; MEASURED.md "Round 9", eb6c960a)

Round 9 measured without vanilla's chickens: Alsea 1.65x vanilla (food 0.75x), Willamette 2.1x, East dry 3.1x (food 2.35x), Alpine 0.9x; the seed spreads were tight, so these are a rule, not noise. The slab fixes raised every column's pass rate; the constants were tuned on the old rates. Changes:

| setting | from | to |
|---|---|---|
| `Small` | 0.72 | 0.58 |
| `Medium` | 1.0 | 1.0 |
| `Large` | 1.0 | 0.65 |
| `TierHarsh` | 1.0 | 0.75 |
| `AlpineSmall` | 0.5 | 0.55 |
| `AlpineLarge`, `K`, `TierRich`, `TierTypical`, `TierAlpine` | unchanged | |
| `DryGuild` | 1.0 | 0.25 |
| pronghorn rule | x1 | x2 (its own, so the dry guild does not take it to about 4 per km2) |
| `NicheCaps` deer / moose / canid | 0.033 / 0.012 / 0.196 | 0.021 / 0.008 / 0.14 (felid unchanged) |
| raccoon / red fox / mountain beaver / ground squirrel | x1 | x0.75 / x0.6 / x0.5 / x0.5 (rule `Mul`) |
| mountain beaver `MaxM` (OwnFauna row) | 2900 | 2400 |

Unchanged on purpose: `GoatMul`, `HorseMul` (goats wait for the user's decision), `PigMul` and the pig shares, `ChickenShare`.

Mountain beaver: 45-69 a square kilometre at every site was too many. Real ones live in moist forest from the coast to the subalpine (Cascades to about 2100 m, Sierra to about 2500 m), so the 1900 m Todd Lake presence is plausible, and the row's height limit goes 2900 -> 2400 m (above the real subalpine; nothing at alpine plateaus). Its density falls by the x0.5 rule and the lower `Small`.

Predictions (arithmetic on the round 9 totals, class by class; uncertain by about 15 percent): Alsea 1.65 -> about 1.25-1.35 (small x0.81, large x0.65, deer niche cap down); Willamette 2.1 -> about 1.5; East dry 3.1 -> about 1.0-1.2 (the dry guild is x0.25 and small and large drop as above; pronghorn about 8 per km2); Alpine 0.9 -> about 0.75-0.85 (large x0.65 is the main cut, small is about even at x0.58/0.55). Food at the Alsea (0.75x) should stay or rise a little as deer and elk are capped by niche but meat-heavy large animals fall less than small ones; East dry food 2.35 -> about 1.0.

## Revision 11 (2026-12-17, round 10 measured; MEASURED.md "Round 10", a8009166)

1. **Neighbouring forest floor still rejected deer and elk (about 300 of 400 Alsea columns).** Cause, from the decompile and the block files: vanilla `forestfloor-0..7` is a **full cube** (shape `block/basic/cube`; the number is the grass cover, not a height), not a layer. When the ground of a neighbouring column is one block higher, a full block fills the cell row at the animal's feet, and only a lift to its top (cell floor + 1.0, plus the 0.005 margin) clears it. 9b's lift (a) went in quarter steps from the start height and (b) capped at `floor + 1.000001`. From a slab cell the start is 0.505, so the steps were 0.755 and nothing else: the 1.005 that clears a full block was never tried (the probe's lone "2/4" lift). The lift was applied (the test uses the lifted y); the steps just never reached the height needed.
2. **Fix (Option A, in `TerrainSlabs.TryLift`).** The heights tried, lowest first: quarter blocks, plus exactly the tops a neighbouring column can have (cell floor + 0.505 for a slab, cell floor + 1.005 for a full block). The cap stays one block above the cell floor (1.005 is its top plus the margin), so nothing is lifted higher and no animal appears in mid-air. Option B (making forest floor passable) was rejected: it is a solid full block, and passing the box through it would put animals inside the ground. Both spawners use the same function. Expect the deer and elk probe pass rate at the Alsea to rise from about 25 percent to well above 50 percent, and the lift histogram to show 2/4 and 4/4 steps (the labels are in quarter blocks above the start height).
3. **East dry.** `DryGuild` 0.25 -> 0.45 and `TierHarsh` 0.75 -> 1.0, for the measured 0.68 against 1.0. Prediction: about 0.68 x (0.45/0.25 on the dry-guild share, about 40 percent of the count) plus the harsh tier up by a third on the dry land: about 0.95-1.1.
4. Deer and elk at the Alsea will rise with (2); the deer niche cap (0.021) and `Large` 0.65 stay unchanged. If they overshoot, `Large` or the deer cap is the lever.

## Revision 12 (final, after round 11)

Round 11 put Alsea (1.35), Willamette (1.41) and alpine (0.76) on target; east dry overshot (1.30 against 1.0), with goats 23-42 per km2 and Willamette pigs about 14 (target 5-8).

| constant | before | after | why |
|---|---|---|---|
| `TierHarsh` | 1.0 | 0.8 | east dry to about 1.04x chicken-free (round 11 MEASURED.md) |
| `GoatMul` | 0.33 | 0.2 | feral goats stay rare, about 10-20 per km2 at Fort Rock |
| pig share, Willamette and west Oregon valleys | 0.15 | 0.08 | Willamette pigs from about 14 to about 7 per km2 |

Wolves (up to 2x vanilla in the lowlands) are left as they are: the user likes wolves across Oregon. Tuning stops here.

## Revision 13 (code review, 2026-12-18): temperature limits per species

`DensityPlan` kept one pair of temperature limits per rule, taken from the first entity type that matched it, so every species of a
shared rule had that one's: all five rattlesnakes 6 to 18 C (the sidewinder's own are 16 to 26, the Mojave's 14 to 24), both horned lizards
12 to 20 C (the desert horned lizard's are 5 to 26, so Fort Rock at 7.1 C refused it: the zero counts of Revision 7, item 4), the
spotted skunk the striped one's. The limits are now each entity type's own (`Scaled`), and young and mates without spawn conditions take those of
the types that bring them along. The log lists them at the start ("temperature limits (annual mean at the spot) of ..."). No factor was changed.

Measured: Fort Rock (`rw-eastdry`, seed 424242, one run, the same 13 boxes as Revision 12): desert horned lizards 11 (0 in Revisions 11 and 12),
northern Pacific rattlesnakes 9 (14), spotted skunks 42 (40), striped skunks 28 (35), all animals and birds 378 (372). One seed, so only the horned
lizard is beyond the noise between runs. The Great Basin rattlesnake is absent by design: its range starts
east of these boxes (120.3 W).
