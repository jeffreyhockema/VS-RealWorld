# Measured animal density: Real World (ours) vs a vanilla game

Measured in game with the client rig on 2026-12-15/16, one seed per world, so the ratios are indicative (see Caveats). Companion to `STATIC.md` (the static spawn analysis). No spawn rate, mod code or game file was changed. Raw runs are in the untracked `scratch-density/` (rig jobs 36077 probe, 51686 climate scan, 46300 vanilla-wet, 46668 vanilla-open, 47026 rw-alsea, 47385 rw-willamette); tables below come from `analyze.py --report`.

## Headline

| per km2, land fauna | vanilla | ours | ours / vanilla |
|---|---|---|---|
| Alsea wet forest: all land animals (count) | 507 | 773 | **1.52** |
| Willamette valley: all land animals (count) | 558 | 672 | **1.20** |
| Alsea, mean land animals within 48 blocks (11-stop transect) | 2.91 | 5.64 | **1.94** |
| Willamette, same | 3.00 | 4.00 | **1.33** |

Calibrated factor F = 2 x V / O (STATIC.md section 6): by count 1.31 (Alsea) and 1.66 (Willamette); by transect 1.03 and 1.50. **F lies between about 1.0 and 1.65, central value about 1.3 to 1.4: our totals are NOT 2x vanilla, they are 1.2 to 1.9x.** Vanilla itself is not sparse in these habitats (about 500 to 560 land animals per km2, mostly raccoon, hare, fox, chickens, pigs and wolves).

## Method

* **Worlds.** Real World world: the rig default (60 km radius around 44.38, -123.60), our two mods (realworld + realworldassets), no third-party animal mods (FotSA, reptiles, Critters are not in the rig, see Caveats). Vanilla world: `REALWORLD_RIG_PLAYSTYLE=surviveandbuild`, `gameMode: survival`, seed 424242, and a scratch Mods dir holding only the realworld mod (so none of our fauna or edits is present; the realworld mod does nothing in a vanilla playstyle). `REALWORLD_RIG_AUTOSAVE=0`.
* **Area.** `/rwprogen 18` generates a disc of 18 chunks radius around the player, columns kept loaded: 1009 columns = **1.033 km2**, identical in both worlds. Then `/entity count` (vanilla server command) counts every loaded entity by exact code (vanilla, ours, birds, fish, insects, hostiles, the player). There is no radius-limited all-species census in the mod (`/rw wildlife` lists only our species), so this vanilla command is the census; nothing was added to the mod.
* **Runtime refill.** The player stays at the centre; `/entity count e[range=128]` (selector: within 128 blocks of the caller, roughly the spawner's reach) at 0, 2.5 and 5 min, and the whole-area count at 5 min. Only the wet-forest/Alsea runs have it (job budget).
* **Encounter rate.** East-west transect through the site centre, 11 stops 100 m apart (-500 to +500 m), the player standing on the ground (vanilla: dropped from y 230 and settled; ours: `/rw tp ... 6`, 6 blocks above ground; marks in chat.txt confirm ground heights), 6.5 to 10 s settle, then `/entity count e[range=48]`. e[range] is a sphere around the player. Mean over the 11 stops, player and hostiles removed.
* **Classes.** small = raccoon, fox, hares and rabbits, skunks, opossum, mountain beaver, ground squirrel, chickens, turtle; medium = pig, wolf, cougar, beaver, goats, small and mid deer (pampas, fallow, water, pudu); large = black/brown bear, elk, whitetail, sheep (mouflon, bighorn). Fish, birds and butterflies are separate and not in "land". Our birds appear only in Real World runs (vanilla has none). Chickens are vanilla "wild" chickens that really spawn in vanilla worlds; excluding them is shown below.
* Meat is cooked satiety of adults (STATIC.md section 4 values, gaps filled by class); hides are adults by hide size. Babies count as animals but drop nothing.

## Sites and climate

`/wgen pos climate` at the centre and at four points 400 m out (mean of the five; year average temperature, rain %, forest %, shrub %). The vanilla sites were chosen from a 45-point scan (job 51686) for a warm, wet, forested point and a warm, mid-rain, open point, but climate in vanilla varies strongly within 400 m (forest 100 % to 2 % between neighbouring points), so the site means are less extreme than the centre values.

| site | centre (yr avg C / rain / forest / shrub) | 5-point mean |
|---|---|---|
| vanilla wet (504000, 516000) | 9.6 / 85 / 100 / 86 | 4.8 C / 71 % / 43 % / 50 % |
| Real World Alsea (44.4170, -123.8600) | 11.4 / 71 / 39 / 90 | 10.9 C / 73 % / 62 % / 75 % |
| vanilla open (516000, 516000) | 9.6 / 53 / 7 / 0 | 2.5 C / 63 % / 21 % / 27 % |
| Real World Willamette (44.5650, -123.2600) | 11.5 / 65 / 54 / 58 | 11.5 C / 65 % / 58 % / 54 % |

The matches are loose: both vanilla sites average cooler than our sites (4.8 vs 10.9 C; 2.5 vs 11.5 C), and our Willamette floor reads 58 % forest, far from open grassland (the real-world forest map there is what the mod gives). Colder vanilla sites could cost vanilla some species, so the ratios may be slightly overstated in ours' favour; the vanilla spawn tables are mostly wide in temperature, so I expect the effect to be small, but it is not measured.

## Per-species counts per km2

Class rows (blank species omitted: butterflies, items, traders, hostiles, armor stands excluded).

#### Alsea (ours) vs vanilla wet forest

| species | class | vanilla /km2 | ours /km2 |
|---|---|---|---|
| raccoon-common | small | 101 | 196 |
| fox-red | small | 89 | 118 |
| cottontail-brush | small | 0 | 109 |
| hare-european | small | 95 | 0 |
| skunk-spotted | small | 0 | 58 |
| mountainbeaver | small | 0 | 55 |
| chicken-rooster | small | 48 | 0 |
| opossum | small | 0 | 47 |
| skunk-striped | small | 0 | 45 |
| chicken-hen | small | 39 | 0 |
| chicken | small | 26 | 0 |
| pondturtle | small | 0 | 10 |
| groundsquirrel | small | 0 | 6 |
| pig-eurasian | medium | 42 | 58 |
| wolf-eurasian | medium | 35 | 50 |
| beaver | medium | 0 | 5 |
| cougar | medium | 0 | 5 |
| deer-pampas | medium | 4 | 0 |
| deer-fallow | medium | 3 | 0 |
| deer-water | medium | 3 | 0 |
| bear-black | large | 6 | 6 |
| bear-brown | large | 9 | 0 |
| sheep-mouflon | large | 6 | 0 |
| deer-whitetail | large | 3 | 2 |
| deer-elk | large | 0 | 3 |
| fish-freshwater-carp-common | fish | 10 | 0 |
| fish-freshwater-crappie-white | fish | 8 | 0 |
| fish-freshwater-perch-yellow | fish | 7 | 0 |
| fish-freshwater-crappie-black | fish | 6 | 0 |
| fish-freshwater-pike-northern | fish | 4 | 0 |
| fish-freshwater-bass-largemouth | fish | 3 | 0 |
| fish-freshwater-bass-smallmouth | fish | 2 | 0 |
| fish-freshwater-salmon-coho | fish | 0 | 2 |
| fish-freshwater-pickerel-chain | fish | 2 | 0 |
| americancrow | bird | 0 | 5 |
| songsparrow | bird | 0 | 4 |
| darkeyedjunco | bird | 0 | 4 |
| chestnutbackedchickadee | bird | 0 | 3 |
| oaktitmouse | bird | 0 | 2 |
| americanrobin | bird | 0 | 2 |
| acornwoodpecker | bird | 0 | 2 |
| swainsonsthrush | bird | 0 | 1 |

#### Willamette (ours) vs vanilla open land

| species | class | vanilla /km2 | ours /km2 |
|---|---|---|---|
| raccoon-common | small | 113 | 148 |
| fox-red | small | 61 | 78 |
| hare-european | small | 122 | 0 |
| cottontail-brush | small | 0 | 98 |
| chicken-rooster | small | 53 | 0 |
| mountainbeaver | small | 0 | 52 |
| skunk-striped | small | 0 | 47 |
| chicken | small | 45 | 0 |
| opossum | small | 0 | 40 |
| groundsquirrel | small | 0 | 37 |
| chicken-hen | small | 33 | 0 |
| skunk-spotted | small | 0 | 33 |
| pondturtle | small | 0 | 2 |
| pig-eurasian | medium | 32 | 60 |
| wolf-eurasian | medium | 35 | 51 |
| goat-turdag | medium | 11 | 0 |
| goat-valais | medium | 8 | 0 |
| goat-takingold | medium | 8 | 0 |
| goat-angora | medium | 7 | 0 |
| deer-pudu | medium | 4 | 0 |
| cougar | medium | 0 | 4 |
| deer-fallow | medium | 3 | 0 |
| sheep-mouflon | large | 7 | 6 |
| bear-black | large | 4 | 8 |
| deer-whitetail | large | 7 | 4 |
| deer-elk | large | 0 | 5 |
| sheep-bighorn | large | 5 | 0 |
| bear-brown | large | 3 | 0 |
| fish-freshwater-bass-largemouth | fish | 2 | 0 |
| fish-freshwater-trout-rainbow | fish | 0 | 1 |
| bushtit | bird | 0 | 11 |
| acornwoodpecker | bird | 0 | 4 |
| spottedtowhee | bird | 0 | 3 |
| darkeyedjunco | bird | 0 | 3 |
| westerntanager | bird | 0 | 2 |
| californiascrubjay | bird | 0 | 1 |
| blackcappedchickadee | bird | 0 | 1 |

## Totals per size class (per km2, adult + young)

| class | vanilla wet | ours Alsea | ratio | vanilla open | ours Willamette | ratio |
|---|---|---|---|---|---|---|
| small | 398 | 644 | 1.62 | 427 | 535 | 1.25 |
| medium | 86 | 118 | 1.37 | 106 | 115 | 1.08 |
| large | 23 | 11 | 0.48 | 25 | 22 | 0.88 |
| **land total** | **507** | **773** | **1.52** | **558** | **672** | **1.20** |
| land total without chickens | 394 | 773 | 1.96 | 427 | 672 | 1.57 |
| fish (loaded) | 41 | 2 | 0.05 | 2 | 1 | 0.5 |
| birds (own spawner, loaded) | 0 | 22 | - | 0 | 24 | - |
| everything fauna (land + fish + birds) | 548 | 797 | 1.45 | 562 | 697 | 1.24 |

Resources per km2 (adults only):

| | vanilla wet | Alsea | ratio | vanilla open | Willamette | ratio |
|---|---|---|---|---|---|---|
| cooked satiety (thousands) | 245 | 306 | 1.25 | 297 | 305 | 1.03 |
| small hides | 209 | 527 | 2.5 | 228 | 447 | 2.0 |
| medium hides | 57 | 88 | 1.5 | 64 | 81 | 1.3 |
| large hides | 21 | 9 | 0.43 | 16 | 17 | 1.06 |

Reading: the extra animals are almost all small (skunks, opossum, mountain beaver, cottontail, ground squirrel are ours and absent in vanilla; raccoon is 1.5 to 2x). Large animals are at or below vanilla (Alsea 0.48). So small-game meat and hides are generous, large-game hides are scarce. Our wolf (50 per km2 vs vanilla 35) and pig (58 to 60 vs 32 to 42) are also above vanilla.

## Runtime steady state

| | t = 0 | 2.5 min | 5 min | whole disc t0 -> 5 min |
|---|---|---|---|---|
| vanilla wet, within 128 | 50 | 52 | 52 | 616 -> 619 |
| ours Alsea, within 128 | 83 | 88 | 85 | 859 -> 861 |

Over 5 real minutes the count stays within about 5 % of the worldgen count in both worlds, so worldgen density is also the steady state at this timescale and the runtime spawner (ours 0.0002 to 0.005 chance) adds nothing visible. This does not test recovery after depletion (nothing was killed) or a long session; STATIC.md section 3.4 gives the runtime cap potential.

## Encounter rate (animals within 48 blocks, land fauna, per stop, west to east)

| world | stops | mean | with fish and birds |
|---|---|---|---|
| vanilla wet | 2 1 7 0 6 1 3 5 5 0 2 | 2.91 | 3.27 |
| ours Alsea | 3 6 10 0 9 2 5 8 6 10 3 | 5.64 | 7.91 |
| vanilla open | 2 0 7 6 0 0 4 8 4 2 0 | 3.00 | 3.00 |
| ours Willamette | 4 0 4 6 0 10 0 2 7 7 4 | 4.00 | 5.82 |

Ratios 1.94 and 1.33 (land), 2.42 and 1.94 when our birds and fish are included. Eleven stops are noisy (a herd or a den moves the mean by 1); treat these as +/- 30 %. Zero-animal stops occur in every world (2 of 11 in vanilla open, 3 of 11 ours Willamette).

## Factor to land at 2x vanilla

F = 2 x V / O applied uniformly to tries and chance (STATIC.md section 6): count 1.31 / 1.66, transect 1.03 / 1.50 (Alsea / Willamette); without chickens 1.02 / 1.27 by count. Pooled, F is about 1.3 (1.0 to 1.65). I.e. to reach exactly 2x vanilla's encounter rate we would have to raise, not lower, our overall density by about 0.3x on average; our land density is currently 1.2 to 1.9x vanilla.

## Caveats and things that look wrong

* **Does not reproduce "overpopulated".** Land totals are 1.2 to 1.5x vanilla by count, 1.3 to 1.9x by encounters. What can still feel crowded: the small-animal mix (small hides 2 to 2.5x, 6 small species per site that vanilla lacks), wolf and raccoon counts, and our birds (22 to 24 per km2 loaded, plus sky flocks not counted here). The rig has no FotSA/reptile/Critters mods; the user's game with them adds animals this measurement does not see (STATIC.md item 11: FotSA lowers deer, fox, wolf there, but adds its own).
* Fish: Alsea and Willamette show 1 to 2 fish per km2 against 41 in the vanilla wet site. Vanilla lakes are numerous in that sample; the real map has few lakes in the disc, so this is mostly water area, not a rate, but our salmon/trout are the only fish seen (2 coho at Alsea).
* One seed, one site per habitat, one disc each. Vanilla forest/rain is noisy at 400 m, so site matching is loose (table above). Poisson noise on the counts is about 4 %, site-to-site variation is certainly larger.
* No run was broken: all four finished with every step passed, 1009 columns generated, counts 616/859/618/732, sensible climate. Not measured: whole disc refill for the open sites, the runtime after depletion, other habitats (the rig world reaches only western Oregon), time of day beyond 10:00 start.
* Alsea transect stops stand on steep ground (heights 392 to 611); `e[range]` is a sphere, so steep terrain removes some animals from range. Vanilla stops stand on flat to rolling ground.

## Re-measure after the plan (2026-12-16, HEAD 6bb86190: DensityPlan 1bbc2671 / 39469c1d / 0c66fc88, gamebirds b6149485)

Same method as above (1.033 km2 `/rwprogen 18` disc, `/entity count`, 11-stop transect), except the Real World transect stops now wait 20 s so the gamebird pass can tick. Jobs: Alsea 24492, Willamette 24511, east dry (Fort Rock basin 43.37, -121.05, about 1300 m) 24532, alpine (Todd Lake 44.027, -121.693, about 1900 m) 24558; vanilla comparison for dry and alpine 35488 and 35543 (sites from scan 30388: dry (516000, 512000) 5-point mean 7.5 C / 50 % rain / 19 % forest, alpine (512000, 506000) 2.5 C / 66 % / 65 %). The dry vanilla site is wetter than the real steppe (target 8.5 C / 22 %), so its vanilla food is probably a little high. Real World world for dry and alpine: `realworldCenter: '43.7, -121.4', realworldRadiusKm: '100'`, the default data folder (worked, no missing cells). Tables from `analyze.py --report` (round 2 directories are `*-r2`).

### Result against the tier targets

Land animals per km2 (small + medium + large; fish and birds excluded; the round 1 values are in brackets):

| site | target | vanilla | ours | ours / vanilla | small x | medium x | large x | food x (satiety) | leather x | transect x | factor to hit target (target x V / O) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Alsea (wet forest, coast valley) | 1.25x | 507 | 1054 (773) | **2.08** (1.52) | 1.92 | 2.35 | 3.79 | 2.41 | 2.76 | 1.16 | **0.60** |
| Willamette (valley floor) | 1.5x | 558 | 997 (672) | **1.79** (1.20) | 1.55 | 2.02 | 4.73 | 2.41 | 2.69 | 1.88 | **0.84** |
| East dry (Fort Rock) | 1.0x | 306 | 879 | 2.87 | 1.20 | 0.17 | 28.7 | 0.79 | 0.82 | 20.4 | 0.35 (0.93 without the bighorn lambs, below) |
| Alpine (Todd Lake) | 0.7x | 518 | 764 | **1.47** | 1.72 | 0.08 | 1.92 | 1.15 | 1.54 | 3.42 | **0.47** |

Per km2 absolute (class, ours; vanilla in brackets): Alsea small 764 (398), medium 202 (86), large 88 (23), satiety 591k (245k), leather 1068 (387); Willamette small 663 (427), medium 215 (106), large 119 (25), satiety 716k (297k), leather 1091 (406); east dry small 287 (239), medium 8 (46), large 584 (20), satiety 147k (185k), leather 197 (242); alpine small 604 + snowshoe hare, medium 7 (81), large 48 (25), satiety 251k (241k), leather 523 (393). The plan therefore did not lower the lowlands: the large class went up 8x at Alsea (11 -> 88) and 5x at Willamette (22 -> 119), and total land animals rose 36 % and 48 % against round 1.

Why: tries are inflated by the class factor x K (1.19) x TierMax (2.0) and then thinned by the tier weight; at Alsea (valley floor, under 300 m, rain and temperature above the rich thresholds) and Willamette the tier is TierRich 1.5, so small 0.65 x 1.19 x 1.5 = 1.16 (measured small 1.19x round 1), medium 0.9 x 1.19 x 1.5 = 1.6, large 2.0 x 1.19 x 1.5 = 3.6 (measured large 8x round 1 because ours started at 0.46x vanilla and also gained elk/whitetail the bear rows share). The user's "rich lowlands 1.5x" is thus applied to Alsea too, but Alsea is judged against 1.25x above; against 1.5x it is 2.08 / 1.5 = 1.39 too high.

### Large game, food, leather

* Large game (elk, whitetail, black bear per km2): Alsea 25 + 42 + 21 = 88 (vanilla 23: bear, whitetail, mouflon); Willamette elk 51, whitetail 25, bear 37, mouflon 6; alpine elk 21, whitetail 19, bear 8. That is 2 to 5x vanilla large game, well above the intended large x2.0; it is the main reason satiety is 2.4x vanilla at both lowland sites (each large animal is 1.4k to 5.6k satiety).
* Food (cooked satiety of adults): Alsea 2.41x, Willamette 2.41x (targets 1.25 and 1.5), alpine 1.15x (target 0.7), east dry 0.79x (target 1.0; lowered because the bighorns are all lambs).
* Leather (S1/M2/L3 per hide): 2.8x and 2.7x vanilla in the lowlands; alpine 1.5x; dry 0.8x.

### Gamebirds (transect, 11 stops, 48 blocks, 20 s each)

| site | gamebirds per stop | about per km2 near the player | seen |
|---|---|---|---|
| Alsea | 0.45 | 63 | pheasants (2+2 in the disc) |
| Willamette | 0.18 | 25 | California quail |
| East dry | 0.55 | 75 | California quail |
| Alpine | 0.18 | 25 | wild turkey, mountain quail |

All are below the plan's 110 per km2 x habitat fit and are derived from 2 to 6 birds over 11 stops, so very noisy; they are at least present everywhere. Entity codes match (`wildturkey`, `californiaquail`, `mountainquail`, `gambelsquail`, `sootygrouse`, `greatersagegrouse`, `chukar`, `ringneckedpheasant`; hens/cocks are `-hen`/`-cock`). Sage grouse and chukar were not seen at the dry site.

### Feral chickens

None in any Real World disc (0 of 1000+ animals), including Willamette. Vanilla chickens remain at 59 to 135 per km2 in the vanilla worlds (even in the alpine one, 123 per km2), so "chickens ours = 0" still counts against the ratio if chickens are part of vanilla's land total (ratios without chickens would be 1.1x higher still).

### Runtime

Alsea: within 128 blocks 79 / 89 / 76 at 0 / 2.5 / 5 min; whole disc 1146 -> 1142. Stable, as in round 1. (Only the Alsea run has the refill wait.)

### Anything absurd

* **East dry: 568 bighorn per km2, all lambs (`sheep-bighorn-baby-*`, 0 adults)**, plus 6 pronghorn kids with 0 adults and 11 mouflon lambs. Fort Rock (43.37) lies outside the plan's bighorn range boxes (Hart Mountain/Steens 41.9 to 43.1 N), so the adult rule works; the lamb entity type evidently has its own worldgen spawn conditions that the range, dry-guild and class factors do not reach (the pregen shows `sheep-bighorn-baby: 584 loaded, nearest 8 m`). 147 and 257 entities fall within 48 and 128 blocks of the player, which also made two `/entity count e[range=...]` calls fail with "More than 100 entities selected" (the 48-block stop is filled from the error's count). Without the lambs the dry site is about 329 land animals per km2 = 1.07x vanilla, on target.
* **Marmots**: 190 per km2 (yellow-bellied 110, hoary 74) at the dry site and 27 at the alpine one (vs 0 in vanilla); with 30 ground squirrels the dry site's small class is dominated by burrowers. Marmots at Fort Rock are out of their range in reality (they live in rock, not steppe), not a pile-up of the `AlpineSmall` 1.5x.
* **Alpine small game**: raccoon 210 and fox 156 per km2 at 1900 m (vanilla alpine itself has raccoon 127), snowshoe hare 101 (not in vanilla, which has 104 European hares there); these three alone are 470 per km2, the cause of 1.72x small.
* **Medium class is below vanilla in the dry and alpine sites** (0.17x and 0.08x): vanilla's pigs, wolves and goats are shut out or climate-limited there. Not absurd, but the 1.0x / 0.7x target cannot be met with ours small + large alone.
* Alsea: pig 103 (vanilla 42) and wolf 93 (vanilla 35) per km2 are the biggest medium contributors; both are vanilla species and both lost nothing in the plan (0.9 x 1.19 x 1.5 = 1.6x).

### Recommended constant tweaks (DensityPlan.cs; not applied)

Per-class factor needed to land a rich-lowland site at 1.5x (Alsea and Willamette averaged): small x0.78 to 0.97, medium x0.64 to 0.74, large x0.32 to 0.40. In constants:

| constant | now | suggested | reason |
|---|---|---|---|
| `Large` | 2.0 | **0.8** (x0.4) | large game is 3.8 to 4.7x vanilla; 0.8 x 1.19 x 1.5 = 1.4x of the pre-plan large density, giving about 1.5x vanilla large game |
| `Medium` | 0.9 | **0.6** | pig and wolf 2.0 to 2.35x vanilla; target 1.5x |
| `Small` | 0.65 | **0.55** | 1.55 to 1.92x vanilla; target 1.5x (Willamette is nearly on target, Alsea above) |
| `K` | 1.19 | keep, re-measure | with the three changes the model predicts Alsea about 1.5x, Willamette about 1.3x |
| `TierAlpine` | 1.0 | **0.45** | alpine 1.47x vs target 0.7x (0.47 needed); or keep 1.0 and exclude raccoon and fox above `HarshM` |
| `AlpineLarge` | 2.0 | **1.0** | alpine large game is 1.9x vanilla at a 0.7x target (this constant also sets `TierMax`, so the tries inflation falls to 1.5 and the plan's thinning must still keep `TierMax >= max(weights)`) |
| baby types | not scaled | **apply the range and class factors to the `-baby` worldgen conditions, or drop their worldgen spawns** | 568 bighorn lambs per km2 in eastern Oregon |
| `ChickenShare` | 0.08 | raise or check the rule | no feral chicken seen anywhere in over 4000 animals, so the Willamette farmland chicken never appears |

Also: marmots (`R("marmot-", ..., AlpineSmall)`) need a steppe cut-off or a lower dry factor at Fort Rock; the east-dry site hits its 1.0x target without the lamb bug (1.07x), so no class change is needed there once the lambs are fixed.

Caveats: one site per habitat, one disc each; the dry vanilla comparison site is wetter than real steppe; the alpine and dry sites' transects are noisy (11 stops; the dry transect is dominated by lambs and has a refused stop); gamebirds near the player are 2 to 6 birds per transect, so the per-km2 values above are order-of-magnitude only.

## Round 3 (Revision 3)

DensityPlan Revision 3 (db5df303 plus the ModFauna fix e7c20899; constants before and after in `PLAN.md` "Revision 3"). Same worlds and method as round 2: jobs Alsea 10765, Willamette 10799, east dry 10833, alpine 10868 (all steps passed), vanilla baselines unchanged (wet 46300, open 46668, dry 35488, alpine 35543). Tables from `analyze.py --report` (round 3 directories `*-r3`).

### Result against the tier targets

Land animals per km2 (small + medium + large; fish, birds, insects excluded; round 2 values in brackets):

| site | target | vanilla | ours | ours / vanilla | small x | medium x | large x | food x | leather x | transect (vanilla, ours, ratio) | count off target |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Alsea | 1.25 | 507 | 570 (1054) | **1.12** (2.08) | 1.36 | 0.25 | 0.42 | 0.74 | 1.31 | 2.91, 3.09, 1.06 | -10 % |
| Willamette | 1.5 | 558 | 604 (997) | **1.08** (1.79) | 1.02 | 1.06 | 2.19 | 1.34 | 1.58 | 3.00, 4.55, 1.52 | -28 % |
| East dry | 1.0 | 306 | 169 (879) | **0.55** (2.87) | 0.60 | 0.27 | 0.71 | 0.43 | 0.56 | 1.36, 1.64, 1.20 | -45 % |
| Alpine | 0.7 | 518 | 253 (764) | **0.49** (1.47) | 0.59 | 0.02 | 0.31 | 0.37 | 0.58 | 1.73, 2.27, 1.32 | -30 % |

Vanilla's own land total includes wild chickens (113, 131, 57 and 123 per km2 at the wet, open, dry and alpine sites; ours has none by design). Without them the vanilla totals are 394 / 427 / 249 / 395 and the ratios **1.45 / 1.41 / 0.68 / 0.64** (Alsea +16 %, Willamette -6 %, dry -32 %, alpine -9 % against target).

Absolute, ours (vanilla): Alsea small 539 (398), medium 21 (86), large 10 (23), satiety 182k (245k), leather 509 (387); Willamette small 436 (427), medium 113 (106), large 55 (25), satiety 399k (297k), leather 642 (406); east dry small 142 (239), medium 13 (46), large 15 (20), satiety 80k (185k), leather 136 (242); alpine small 243 (411), medium 2 (81), large 8 (25), satiety 90k (241k), leather 228 (393).

The round 2 overshoot is gone (Alsea 2.08 -> 1.12, Willamette 1.79 -> 1.08, alpine 1.47 -> 0.49, dry 2.87 -> 0.55). Every site now lands 25 to 40 % below the revision's own prediction (Alsea 1.45, Willamette 1.45, dry 1.0, alpine 0.55 to 0.65), mostly because the medium and large classes fell much more than the arithmetic of the constants says (Alsea large 88 -> 10 per km2 against about 30 predicted; wolf 93 -> 0).

### The specific checks

* **Bighorn lambs and young-only herds at Fort Rock: gone.** No `sheep-bighorn` of any age in the disc (568 lambs before). Young now come with adults: mouflon 7 adults + 5 young, pronghorn 3 adults + 10 young, elk 2 adults + 1 young. Pronghorn is still young-heavy (10 kids to 3 adults), a small sample.
* **Marmots at the dry site:** 2 yellow-bellied (1 adult, 1 young), 0 hoary, against 190 per km2 in round 2. The `MarmotMinRain` cut works. At alpine they are 14 + 5 per km2 (27 before, vanilla 0).
* **Raccoons and foxes at alpine:** raccoon 0 (210 before; vanilla alpine 127), fox 48 (156 before; vanilla 58). Snowshoe hare 56 (101), mountain beaver 33, skunks 58, ground squirrel 17, marten 8. Alpine small is 0.59x vanilla (0.64x of vanilla's chicken-free small), well down from 1.72x.
* **Feral chicken at Willamette: none.** 0 chickens of any kind in any of the four Real World discs, including Willamette (forest limit now 0.45, share 0.10, farmland rule). With 0 of about 600 animals at Willamette the 10 % share probably produces only a few groups per km2 when it works; the plan cannot be said to have fixed it. Needs a direct check (spawn a chicken at the Willamette centre with the handler running) rather than another density run.
* **Gamebirds per km2 near the player (transect, 48 blocks, 20 s a stop):** Alsea 63 (5 birds over the 11 stops; 2 pheasants and 2 mountain quail in the disc), Willamette 0 on the transect (4 California quail per km2 in the disc), east dry 63 (5 birds; quail), alpine 63 (5 birds; mountain quail, 1 wild turkey). The plan states 110 per km2 x habitat fit; the measured values are roughly half of that and are 0 to 5 birds per site, so only "present, order of magnitude" is supported.
* **Runtime (Alsea):** within 128 blocks 83 / 88 / 89 at 0 / 2.5 / 5 min; the whole disc 649 -> 650. Stable.
* New oddities: none like the lambs. Alsea has no wolves (35 in vanilla) and no whitetail at all in the disc, and Willamette has wolves 38 and 27 elk, so the large and medium game differs between the two lowlands by 4 to 10x with the same constants.

### Does the noise allow a call?

* **Counts** of the dominant small species are good to about +/- 5 to 8 % (raccoon, fox, cottontail 80 to 160 animals). **The totals per site** carry more: they depend on a single 1 km2 disc, one seed, and the vanilla baseline is also a single disc (vanilla totals differ 20 to 30 % between neighbouring discs of one world, from the forest and rain map). I would not call anything inside +/- 20 % on a single count.
* **Medium and large** classes are herd species with 4 to 55 animals per disc; Alsea large 10 and medium 21 are +/- 40 to 60 % each. The class ratios (0.25, 0.42) are real signs of "low", not accurate values.
* **The transect** (11 stops, 0 to 16 animals each) is +/- 30 to 40 % per site; it agrees with the count only to within that. Willamette's count says 1.08 while its transect says 1.52; the chicken-free count says 1.41. So Willamette is not clearly off.
* The vanilla dry site is wetter than real steppe (50 % rain vs about 22 %), so the true dry ratio is probably higher than 0.55; the vanilla alpine disc carries 123 chickens per km2 that our world intentionally lacks.

### Recommendation

Only a site that is off by more than 15 % *and* beyond the noise earns a change:

* **Alsea (-10 % of target by count, +16 % chicken-free, transect 1.06): no change.**
* **Willamette (-28 % by count, -6 % chicken-free, transect 1.52 on target): no change.**
* **East dry (-45 % by count, -32 % chicken-free, transect +20 %):** below target and the vanilla dry disc probably flatters vanilla, so the true gap is smaller; food is 0.43x and leather 0.56x (the user does not want food below vanilla). A modest raise: `TierHarsh` 0.8 -> **1.0** (+25 %) and `Medium` 0.85 -> 1.0 (pronghorn and goats are the missing food). Predicted dry land about 0.7 to 0.8x of vanilla's total, 0.85 to 1.0x chicken-free.
* **Alpine (-30 % by count, -9 % chicken-free, transect +32 %):** within the noise once vanilla's chickens are set aside; food 0.37x is below the lean 0.6 to 0.8 band though. If the lean band is the goal, `TierAlpine` 0.7 -> **0.85** and `AlpineLarge` 1.0 -> 1.3 (elk is the food); skip it if the transect (1.32x) is the felt measure.
* **Food at the lowlands:** Alsea food 0.74x is below vanilla (the user wants never below vanilla). That is a 21-animal medium class and a 10-animal large class, so a small constant change (`Medium` 0.85 -> 1.0, which also helps dry) may or may not show; re-measure rather than push `Large` (Willamette already has large at 2.2x with the same constant).
* Not a constant: feral chicken needs a code check (see above), and gamebirds are present but at about half the plan's density; a 0 to 5 bird sample cannot justify a change.

Net: Revision 3 hits Alsea and Willamette (the user-facing lowlands) within the noise; the two remaining gaps are the dry and alpine sites, and a single, small `TierHarsh`/`Medium`/`TierAlpine` step would address them without disturbing the lowlands.

## Round 4 (Revision 4, two seeds)

DensityPlan Revision 4 (f9ba0e8f; constants in `PLAN.md` "Revision 4": `Medium` 1.0, `TierHarsh` 1.0, `TierAlpine` 0.85, `AlpineLarge` 1.3). Each Real World site was run at two world seeds (424242 and 777001; eight runs, all steps passed). The vanilla baselines are the single-seed (424242) discs of round 1/2, so the vanilla side carries no seed spread. Seeds change the terrain and climate map, so the spread below is site + seed noise together, which is what a player would see between worlds. Tables from `analyze.py --report scratch-density r4-<seed>`.

### Per seed and mean

Land animals per km2 (small + medium + large). "x vanilla" is against the vanilla total with chickens (507 / 558 / 306 / 518); "without chickens" against 394 / 427 / 249 / 395. Food is cooked satiety of adults and leather S1/M2/L3, both as a ratio to the vanilla site.

| site | target | seed | land | x vanilla | without chickens | food x | leather x | transect x |
|---|---|---|---|---|---|---|---|---|
| Alsea | 1.25 | 424242 | 605 | 1.19 | 1.54 | 0.77 | 1.38 | 1.31 |
| | | 777001 | 635 | 1.25 | 1.61 | 0.78 | 1.40 | 0.88 |
| | | **mean** | 620 | **1.22** | **1.58** | **0.78** | **1.39** | 1.10 |
| | | spread | | 0.06 | 0.07 | 0.01 | 0.02 | 0.43 |
| Willamette | 1.5 | 424242 | 683 | 1.22 | 1.60 | 1.27 | 1.73 | 1.82 |
| | | 777001 | 645 | 1.15 | 1.51 | 1.13 | 1.60 | 1.12 |
| | | **mean** | 664 | **1.19** | **1.55** | **1.20** | **1.67** | 1.47 |
| | | spread | | 0.07 | 0.09 | 0.14 | 0.13 | 0.70 |
| East dry | 1.0 | 424242 | 240 | 0.78 | 0.96 | 0.59 | 0.86 | 1.27 |
| | | 777001 | 190 | 0.62 | 0.76 | 0.48 | 0.73 | 1.00 |
| | | **mean** | 215 | **0.70** | **0.86** | **0.54** | **0.80** | 1.14 |
| | | spread | | 0.16 | 0.20 | 0.11 | 0.13 | 0.27 |
| Alpine | 0.7 | 424242 | 613 | 1.18 | 1.55 | 1.09 | 1.24 | 0.95 |
| | | 777001 | 321 | 0.62 | 0.81 | 0.49 | 0.77 | 1.32 |
| | | **mean** | 467 | **0.90** | **1.18** | **0.79** | **1.01** | 1.14 |
| | | spread | | 0.56 | 0.74 | 0.60 | 0.47 | 0.37 |

Class ratios x vanilla (small / medium / large), seed 424242 | 777001: Alsea 1.41 / 0.43 / 0.33 | 1.47 / 0.51 / 0.33; Willamette 1.20 / 1.27 / 1.50 | 1.20 / 0.85 / 1.62; east dry 0.89 / 0.19 / 0.90 | 0.71 / 0.06 / 0.81; alpine 1.44 / 0.05 / 0.65 | 0.72 / 0.06 / 0.77.

Noise estimate: the two-seed spread of the chicken-free ratio is 0.07 to 0.09 at the two lowlands (about +/- 5 %), 0.20 at east dry (about +/- 12 %) and **0.74 at alpine (about +/- 30 %)**. The spread of two values underestimates the true standard error, so treat "within noise" below as "within about 1.5 spreads".

### Revision 4 diagnostics (`/rw wildlife`, the "density plan" line)

| run | tries seen by the tier filter | kept | refused by range | climate unreadable | feral chicken tries seen | out (too high / outside valley boxes / too cold) | allowed |
|---|---|---|---|---|---|---|---|
| Alsea 424242 | 888 | 745 | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| Alsea 777001 | 875 | 772 | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| Willamette 424242 | 909 | 822 | 0 | 0 | 2 | 0 / 0 / 0 | 2 |
| Willamette 777001 | 837 | 775 | 0 | 0 | 4 | 0 / 0 / 0 | 4 |
| East dry 424242 | 615 | 350 | 720 | 0 | 0 | 0 / 0 / 0 | 0 |
| East dry 777001 | 585 | 275 | 924 | 0 | 0 | 0 / 0 / 0 | 0 |
| Alpine 424242 | 983 | 733 | 574 | 0 | 0 | 0 / 0 / 0 | 0 |
| Alpine 777001 | 898 | 417 | 276 | 0 | 0 | 0 / 0 / 0 | 0 |

* "Climate unreadable" is 0 everywhere, so the climate-accessor veto suspected in round 3 is not what stopped the chickens (or it is fixed by the Revision 4 fallback; there is no way to separate the two from these runs).
* **Feral chickens now appear at Willamette:** 2 chickens in the 424242 disc and 4 in the 777001 disc (every try seen was allowed: 2 and 4). That is 2 to 4 animals per km2, about 0.5 to 1 % of Willamette's land animals, against 40 to 130 per km2 in vanilla. Alsea saw no chicken try at all (outside the valley boxes would have been counted, so the tries never reached the handler there: the rooster's own cell conditions did not match). The rare-feral-chicken goal is therefore met in effect ("rare") but is a handful of animals per disc.
* The range refusals follow the plan: 0 in the two lowlands (no ranged species there), 276 to 924 at the dry and alpine discs (bighorn, goats, marmots outside their boxes).

### Specific checks

* **Marmots at alpine, seed 424242: 135 yellow-bellied + 129 hoary = 264 per km2** (seed 777001: 12 + 0), with ground squirrel 84 and mountain cottontail 75. Vanilla has no marmots. This is the cause of the alpine seed gap (613 vs 321): a pile-up of a species the plan weights `AlpineSmall` 1.0 and whose herds are large. East dry now has none (0 and 0), the `MarmotMinRain` cut holds.
* **Bighorn lambs:** none at east dry in either seed (mouflon 12 to 15 per km2 is the large class).
* **Raccoons at alpine:** none in either seed; fox 49 and 61.
* **Gamebirds per km2 near the player (transect, 11 stops, 20 s):**

| site | 424242 | 777001 | mean |
|---|---|---|---|
| Alsea | 63 | 63 | 63 |
| Willamette | 38 | 25 | 32 |
| East dry | 113 | 113 | 113 |
| Alpine | 75 | 13 | 44 |

  Each is 1 to 9 birds over 11 stops (east dry quail 9 and 7 birds; Willamette 3 and 2), so the pattern is "present everywhere, near the plan's 110 only on the dry steppe, about 30 to 60 elsewhere". Not enough birds to justify a constant.
* **Alsea medium and large classes** remain thin (medium 0.43 to 0.51, large 0.33 of vanilla): no whitetail and no wolf at the 424242 disc beyond 13 wolves; pigs 23 to 34. Food 0.78x is below vanilla at both seeds. This is the same shortfall as round 3 and it is now consistent across seeds, so it is not noise. Willamette has medium 0.85 to 1.27 and large 1.5 to 1.6 with the same constants, so the shortfall is Alsea specific (the coast range disc has few elk, deer and wolf spawn cells).

### Recommendation

Main read is the chicken-free ratio against the target (the chicken-inclusive ratio is in the table for reference). A site is "within noise" if the gap is inside about 1.5 spreads.

| site | target | mean (without chickens / with) | spread | verdict | smallest fix |
|---|---|---|---|---|---|
| Alsea | 1.25 | 1.58 / 1.22 | 0.07 | 26 % high chicken-free, on target with chickens; consistent across seeds, so not noise | none unless chickens are excluded; if they are, `Small` 0.80 -> 0.72 (it is 90 % of the animals) gives about 1.45 / 1.10 |
| Willamette | 1.5 | 1.55 / 1.19 | 0.09 | on target chicken-free (+3 %); the chicken-inclusive 1.19 is -21 % but inside the 0.34 definitional gap | none (with the `Small` change above Willamette would read 1.40 / 1.10: still within 7 %) |
| East dry | 1.0 | 0.86 / 0.70 | 0.20 | -14 % chicken-free, inside the noise (0.20 spread) | none; if wanted, `DryGuild` 0.7 -> 0.85 (+20 %) |
| Alpine | 0.7 | 1.18 / 0.90 | 0.74 | +69 % chicken-free; the seeds disagree (1.55 vs 0.81), the low seed is already +16 %; seed 424242 contains 264 marmots per km2 | `AlpineSmall` 1.0 -> **0.5** (marmots and pika only; cuts the 264 to about 130, drops seed 1 to about 1.2 and leaves seed 2 near 0.75); do not touch `TierAlpine` |

Not a constant: Alsea food 0.78x is below vanilla in both seeds (medium 0.43 to 0.51, large 0.33). The class is a few dozen animals and is Alsea specific; the tier weights cannot raise it without lifting Willamette and the small class too. If food at the coast matters, give pig, wolf and whitetail an Alsea-specific weight (a rule for the Coast Range, not a global constant), or accept it as a lean year. The feral chicken works at Willamette but is a few animals per disc; raising `ChickenShare` 0.10 -> 0.25 would give 5 to 10 per disc, which is still rare; leave unless the user wants to see them more.

Caveats: the vanilla baselines are one seed, so the real spread of the ratio is larger than the table's; only two seeds per site; 11-stop transects (spread 0.3 to 0.7) cannot be read at this level, which is why the count is the main read.

## Round 5 (Revision 5)

DensityPlan Revision 5 (bd8894b5; `PLAN.md` "Revision 5": `Small` 0.80 -> 0.72, `AlpineSmall` 1.0 -> 0.5, whitetail forest/shrub caps 0.75 -> 1, marmot range boxes). Runs: Alsea and alpine at seeds 424242 and 777001, Willamette and east dry at seed 424242 only (six runs, all steps passed). Vanilla baselines as before (one seed). Tables from `analyze.py --report scratch-density r5-<seed>`; the Willamette and east-dry rows of the 777001 report are stale fallbacks and are not used.

### Per site

Land animals per km2 (ours; vanilla 507 / 558 / 306 / 518, chicken-free 394 / 427 / 249 / 395). Food = cooked satiety of adults, leather S1/M2/L3, both as ratios to the vanilla site. Round 4 means in brackets.

| site | target | seed | land | x vanilla (with chickens) | **chicken-free** | food x | leather x | small / medium / large x |
|---|---|---|---|---|---|---|---|---|
| Alsea | 1.25 | 424242 | 497 | 0.98 | 1.26 | 0.67 | 1.16 | 1.16 / 0.37 / 0.17 |
| | | 777001 | 527 | 1.04 | 1.34 | 0.72 | 1.21 | 1.22 / 0.43 / 0.29 |
| | | **mean** | 512 | **1.01** (1.22) | **1.30** (1.58) | **0.70** (0.78) | **1.19** (1.39) | |
| | | spread | | 0.06 | 0.08 | 0.05 | 0.05 | |
| Willamette | 1.5 | 424242 | 579 | 1.04 | **1.36** | 1.08 | 1.46 | 1.04 / 0.95 / 1.42 |
| | | (round 4 mean) | | (1.19) | (1.55) | (1.20) | (1.67) | |
| East dry | 1.0 | 424242 | 150 | 0.49 | **0.60** | 0.46 | 0.60 | 0.54 / 0.19 / 0.62 |
| | | (round 4 mean) | | (0.70) | (0.86) | (0.54) | (0.80) | |
| Alpine | 0.7 | 424242 | 305 | 0.59 | 0.77 | 0.49 | 0.71 | 0.64 / 0.04 / 1.46 |
| | | 777001 | 255 | 0.49 | 0.65 | 0.40 | 0.59 | 0.56 / 0.01 / 0.96 |
| | | **mean** | 280 | **0.54** (0.90) | **0.71** (1.18) | **0.45** (0.79) | **0.65** (1.01) | |
| | | spread | | 0.10 | 0.12 | 0.09 | 0.12 | |

The alpine seed gap of round 4 (1.55 vs 0.81 chicken-free) has closed to 0.77 vs 0.65, and Alsea has come down by the predicted small-class step. Both predictions for east dry and Willamette were a little high (Willamette 1.36 predicted 1.42; east dry 0.60 predicted 0.8).

### Specific checks

* **Deer at Alsea: the Revision 5 deer fix did not raise them.** Black-tailed stand-in (`deer-whitetail`) 0 per km2 at seed 424242 and 3 (+ 1 young) at 777001; elk 0 and 3 (+ 2). Large class 0.17x and 0.29x of vanilla, lower than round 4 (0.33). The caps now read 0..1 for forest and shrubs in the `/rw wildlife` line, so the cap was not (the only) cause. A candidate cause the Revision 5 notes do not mention: the height box. The whitetail worldgen line shows `y 0.9..2.02` and elk `y 0.9..2` (relative height, so up to about y 512 to 518 blocks), while the Alsea disc's ground runs from about y 385 to 611 in the transect (the Coast Range at real elevation), so a large part of it is above the maximum. I did not verify this; a quick check is to read the y of the deer-free parts against the box, or to raise the deer `MaxY` and re-count.
* **Marmots at Todd Lake:** no hoary marmot in either seed (the "hoary" hits in the chat are the range line of `/rw wildlife`, not animals); yellow-bellied 9 per km2 (424242) and 7 (777001), against 135 + 129 in round 4. Groundsquirrel 10 to 15.
* **Density plan line, chickens:** every run reports climate unreadable 0. Alsea 0 feral chicken tries seen (both seeds). Willamette 4 tries seen, 4 allowed (0 out of range), but **0 chickens in the disc at the time of the count** (round 4: 2 and 4). East dry and alpine 0 tries. So the handler works and lets them through, but a try needs valid cells and the result is a few animals at most per disc, sometimes none. Kept / refused by range: Alsea 633 / 0 and 659 / 0, Willamette 683 / 0, east dry 226 / 873, alpine 367 / 293 and 334 / 293.
* **Gamebirds near the player (transect, 11 stops, 20 s):**

| site | 424242 | 777001 | mean |
|---|---|---|---|
| Alsea | 88 | 38 | 63 |
| Willamette | 88 | - | 88 |
| East dry | 13 | - | 13 |
| Alpine | 100 | 88 | 94 |

  Pheasant at Alsea, quail at Willamette, sooty grouse and wild turkey at Todd Lake, sage grouse and quail at east dry. Each value is 1 to 8 birds over 11 stops, so only the pattern (present at all four sites; 40 to 100 per km2, the plan's 110 at best) is supported. East dry dropped from 113 to 13 and the 3 birds that make the difference are within one-group noise.

### Verdict

| site | target | measured, chicken-free (with chickens) | spread / seeds | within noise? |
|---|---|---|---|---|
| Alsea | 1.25 | 1.30 (1.01) | 0.08, two seeds | yes: +4 % chicken-free; food 0.70x is below vanilla (medium 0.4, large 0.2 to 0.3) |
| Willamette | 1.5 | 1.36 (1.04) | one seed; round 4 spread 0.09 | yes: -9 % |
| East dry | 1.0 | 0.60 (0.49) | one seed; round 4 spread 0.20 | **no: -40 %**, beyond the 0.20 spread and below the round 4 range (0.76 to 0.96) |
| Alpine | 0.7 | 0.71 (0.54) | 0.12, two seeds | yes: +1 % chicken-free (-23 % with chickens); food 0.45x is below the lean 0.6 to 0.8 band |

Recommendation: stop tuning the totals. Alsea, Willamette and alpine are on target within the noise. **Only east dry is clearly off** (one seed, but 0.60 against a round 4 mean of 0.86 +/- 0.1, and food 0.46x); the smallest constant is `DryGuild` 0.7 -> 1.0 (+43 %), which brings it to about 0.85 chicken-free and the food up in step, leaving the lowlands untouched (they carry no dry-guild species). Accept the east dry shortfall instead if sparse steppe is wanted: the vanilla dry disc is also wetter than real steppe, which inflates its vanilla total. Two non-total items remain open: Alsea's missing deer (large 0.17 to 0.29, food 0.70x; the likely lever is the deer height limit, not a tier constant) and the feral chicken (4 allowed tries, 0 animals this time).

## Round 7 (Revision 7, spawn audit)

Runs: `rw-alsea-r7-{424242,777001}`, `rw-eastdry-r7-{424242,777001}`, `rw-alpine-r7-{424242,777001}`, `rw-willamette-r7-424242`. All steps passed; "climate unreadable 0" everywhere. Disc area 1.033 km2, so counts are about equal to per km2. analyze.py now classes horses/burros as large and reptiles/lizards as small.

### Totals (ours / vanilla of the same habitat, with chickens; chicken-free in brackets)

| site | seed | land per km2 | ratio | chicken-free | small / medium / large x | food x | leather x | transect x |
|---|---|---|---|---|---|---|---|---|
| Alsea | 424242 | 578 | 1.14 | 1.47 | 1.40 / 0.16 / 0.25 | 0.61 | 1.29 | 0.97 |
| Alsea | 777001 | 557 | 1.10 | 1.41 | 1.33 / 0.17 / 0.58 | 0.68 | 1.27 | 0.91 |
| Willamette | 424242 | 563 | 1.01 | 1.32 | 1.13 / 0.51 / 1.08 | 0.73 | 1.36 | 0.91 |
| East dry | 424242 | 335 | 1.09 | 1.35 | 1.09 / 1.19 / 0.95 | 1.26 | 1.22 | 1.80 |
| East dry | 777001 | 333 | 1.09 | 1.34 | 1.00 / 1.31 / 1.62 | 1.39 | 1.27 | 1.40 |
| Alpine | 424242 | 642 | 1.24 | 1.63 | 1.08 / 1.92 / 1.65 | 2.24 | 1.55 | 1.32 |
| Alpine | 777001 | 320 | 0.62 | 0.81 | 0.68 / 0.29 / 0.62 | 0.54 | 0.83 | 1.05 |

### Fix checks

- **Fort Rock:** feral goats now present (angora 35/45, valais 14/16), wild horses present (bay/dun/chestnut, 16/21), burros gone from the disc (burro-grey/brown now in the "by temperature" refusals, 4 to 6 tries). Mule/black-tailed deer 5/9 and red fox 51/54 (both were absent). Elk 10/4, pronghorn 6/0, cougar 2/2. Rattlesnake, horned lizard and fence lizard: still 0 in both seeds (not fixed, or not reaching the disc; needs a direct check). Yellow-bellied marmot 3/0. Gamebirds 4/5 per km2. Plan line: tries seen 624/657, kept 436/429, refused by range 1939/1994.
- **Todd Lake:** pika present (2 / 28). Elk 12/5, deer 4/0, brown bear 5/5, black bear 0/6, wolf 0/18, cougar 2/3: none lost. No hoary marmots; yellow-bellied 93 (seed 1, absurd) / 3. Moose and pondturtle refused by temperature, as intended.
- **Newly wrong at Todd Lake seed 1:** dry-guild feral goats (angora 102 + valais 57) and horses (22) appear at 1900 m, plus groundsquirrel 127 and mountain cottontail 98. This causes the 642/km2. Seed 2 has only 3 goats.
- **Alsea:** black-tailed deer 0/3 (still thin), elk 2/7, marten 19/23 (fixed), black bear 4/3, wolf 6/6, no pika (fixed), pig 6/7, brown bear refused by temperature. Food stays 0.65x because deer, elk, wolf and pig are thin.
- **Willamette:** feral pigs 15 per km2 (target 5-8; was 58-134; about 2x high). No mouflon in any run (fixed). Wolf 33, whitetail 11, elk 7, black bear 10, marten 13, cougar 8; feral chicken 4 (allowed); brown bears refused by temperature (19). Gamebirds 4/km2.
- **Fish:** only coho salmon counted (Alsea 2 in one seed, Willamette 1); no lake fish.

### Verdict (chicken-free)

| site | target | measured | seeds / spread | on target |
|---|---|---|---|---|
| Alsea | 1.25 | 1.44 | 2, 0.06 | no: +15 %, consistent across seeds; food 0.65x too low |
| Willamette | 1.5 | 1.32 | 1 | yes: -12 %, within noise |
| East dry | 1.0 | 1.34 | 2, 0.01 | no: +34 %; goats and horses now in |
| Alpine | 0.7 | 1.22 | 2, 0.82 | no: seed 1 goat/horse/marmot pile-up, seed 2 is 0.81 |

Suggestions (not applied): dry-guild goats about x0.5 at east dry and excluded above roughly 1500 m real (alpine); Willamette pig regional share lower (15 vs 5-8); check why rattlesnake/lizards are 0; Alsea deer and elk still low.

### Mods run (animal-mods-check-4, 23194)

75 steps passed, 0 failed. Sierra foothill and Alsea `/rw wildlife` lists show mod species: gray/brown/black/red squirrel (squirrel-brown at Alsea, squirrel-red, squirrel-black at the big sweep), crab-both, rana-aurora/luteiventris/pretiosa frogs, taricha newts, ensatina, pondturtle, bobcat/lynx (felinae), mule deer (cervidae-odocoileini-odocoileushemionus at Sierra and Mojave points), whitetail via capreolinae, moose (alcesalces) once in the all-species sweep. Spawned bobcat and black squirrel by command worked. The density-plan line at the zoo point: tries seen 120, kept 83, refused by range 1164, by temperature brown bear x2, valais goat x2; climate unreadable 0; feral chicken tries 0. No "could not be spawned" messages. The scenario was not designed for density, so these are presence checks only.

## Round 9 (Revision 9, slab cells)

Runs: `rw-{alsea,willamette,eastdry,alpine}-r9-{424242,777001}`, all steps passed. `rw-alsea-r9-777001` had one `/entity count e[range=128]` refused (101); it was filled from the error as before (742 loaded). Disc 1.033 km2, so counts are about per km2. "Climate unreadable" is 0 everywhere. Chicken-free ratios divide by vanilla 394 / 427 / 249 / 395 (wet / open / dry / alpine) and subtract our few feral chickens (Willamette 10 in seed 424242, 0 in 777001).

### Totals against target

| site | target | seed | land/km2 | ratio (with chickens) | chicken-free | small x | medium x | large x | food x | leather x | transect x |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Alsea | 1.25 | 424242 | 652 | 1.29 | 1.65 | 1.54 | 0.28 | 0.71 | 0.75 | 1.46 | 1.00 |
| Alsea | 1.25 | 777001 | 654 | 1.29 | 1.66 | 1.55 | 0.26 | 0.58 | 0.74 | 1.51 | 0.97 |
| Willamette | 1.5 | 424242 | 915 | 1.64 | 2.12 | 1.85 | 0.63 | 2.31 | 1.26 | 2.23 | 2.33 |
| Willamette | 1.5 | 777001 | 878 | 1.57 | 2.06 | 1.76 | 0.77 | 1.69 | 1.15 | 2.13 | 1.48 |
| East dry | 1.0 | 424242 | 746 | 2.44 | 3.00 | 2.54 | 1.90 | 2.52 | 2.33 | 2.84 | 3.20 |
| East dry | 1.0 | 777001 | 800 | 2.62 | 3.21 | 2.80 | 1.62 | 2.76 | 2.38 | 3.06 | 5.20 |
| Alpine | 0.7 | 424242 | 355 | 0.69 | 0.90 | 0.71 | 0.37 | 1.27 | 0.67 | 0.91 | 1.05 |
| Alpine | 0.7 | 777001 | 367 | 0.71 | 0.93 | 0.78 | 0.35 | 0.73 | 0.63 | 0.94 | 1.47 |

Seed spread (chicken-free): Alsea 0.01, Willamette 0.06, East dry 0.21, Alpine 0.03. These are the tightest spreads so far, so the ratios are reliable and a 15% miss is a real miss.

### Probe pass rates (seed 424242, `/rw wildlife` spawn probe, 400 columns)

| species | Alsea | Willamette | East dry | Alpine |
|---|---|---|---|---|
| deer-elk / whitetail | 5% | 79 / 80% | 77% | 14% / 0% |
| fence lizard | 31% | 89% | 94% | 39% |
| rattlesnake | 0% | 48% | 94% | 0% |
| horned lizard, angora goat | 0% | 0% | 94% | 0% |

Fort Rock is at 77-94% (was 16-18%), Willamette 48-89%. Alsea deer and elk stay at 5% (slope box fit, being fixed separately), alpine elk 14%.

### Verdict (chicken-free, mean of seeds)

| site | target | measured | beyond noise? |
|---|---|---|---|
| Alsea | 1.25 | 1.65 (+32%) | yes. Small 1.55x carries it; food 0.75x and large 0.65x are low because deer and elk are at 5% pass. |
| Willamette | 1.5 | 2.09 (+39%) | yes. Small 1.8x, large 1.7-2.3x. |
| East dry | 1.0 | 3.1 (+210%) | yes, by far. Every class is 1.6-2.8x. |
| Alpine | 0.7 | 0.91 (+30%) | borderline (a chicken-free number; with chickens 0.70, on target). Food 0.65x is in the lean band. |

### Standouts per species (per km2, seed 424242 / 777001)

- **Raccoon:** Alsea 175 / 196, Willamette 202 / 188. Vanilla's own raccoon is 127. Absurd-class warning.
- **Red fox:** Alsea 142 / 115, Willamette 130 / 107, East dry 88-106, Alpine 38. Vanilla fox is 58. Too high everywhere.
- **Ground squirrel, East dry:** 169 / 183. Mountain cottontail 125 / 113, fence lizard 80 / 86, black-tailed jackrabbit 50 / 52, rattlesnake 27 / 23. This is the dry guild with the pass rate up fivefold.
- **Mountain beaver:** 46 / 58 (Alsea), 57 / 69 (Willamette), 45 (alpine). Vanilla has none, and this is not high-country habitat.
- **Willamette:** wolf 55 / 65 (vanilla 39) while Alsea wolf is 12 / 13, so Alsea wolf is held down by the same slope issue. Fence lizard 76 / 67. Elk 24 / 20, whitetail 22 / 12, black bear 12 / 11, pig 5 / 9 (target 5-8, on target), feral chickens 10 / 0.
- **East dry:** angora goat 55 / 55 and valais 13 / 8 (goats are 68 per km2 combined, as before), pronghorn 15 / 12, elk 25 / 25, whitetail 15 / 31.
- **Alsea:** deer-elk 10 and whitetail 4 (still thin), black bear 3, marten 19, pig 9, wolf 12.
- **Alpine:** snowshoe hare 81 (seed 777001), pika 44, marmot 8 (no hoary), elk 10, wolf 21, marten 19.
- No single species is above about 200 per km2, but raccoon, fox and ground squirrel are the three at or beyond twice vanilla's level. The earlier pile-ups (bighorn lambs, marmots, goats at 1900 m) did not recur. Fence lizard at alpine is refused by temperature (38-55), as designed.

### Retune recommendation (not applied; DensityPlan.cs unchanged)

Reasoning: the totals are dominated by small animals, whose pass rates rose 2-5x. Large and medium animals at Alsea are held down by the slope issue (5% pass); when it lands, deer and elk will rise about 10x (to about 40-50 per km2, as at Willamette with its 79% pass), so the large factor has to be set for the unconstrained case, from Willamette and Fort Rock.

| constant | now | set | why |
|---|---|---|---|
| K | 1.0 | 1.0 | Keep it as the global knob; use the class factors. |
| Small | 0.72 | 0.58 | Alsea small is 1.55x against about 1.25x wanted (0.72 x 1.25/1.55). Willamette then comes to about 1.45x (with the rich tier) and the dry and alpine tiers get their own cuts. |
| Medium | 1.0 | 1.0 | Medium is low only at Alsea (0.27x: wolf 12 against 55-65 at Willamette; the same slope gap). Willamette (0.63-0.77) and Fort Rock are fine once goats are cut. Revisit after the slope fix. |
| Large | 1.0 | 0.65 | Willamette large is 1.7-2.3x against 1.5x and Fort Rock 2.5-2.8x against 1.0x at pass rates of 77-80%. Alsea will land near 40 per km2 (about 1.8x) after the slope fix; 0.65 puts Willamette at about 1.5x and Alsea at about 1.2x. |
| TierRich | 1.2 | 1.2 | Willamette small over Alsea small is 1.16x, which is the intended rich tier. |
| TierTypical | 1.0 | 1.0 | Reference. |
| TierHarsh | 1.0 | 0.75 | Fort Rock large is 2.5-2.8x at the harsh weight of 1.0; with Large 0.65 it lands at about 1.2x, and 0.75 brings it to 1.0x. |
| TierAlpine | 0.85 | 0.85 | Alpine mediums and larges are at or below target. |
| AlpineSmall | 0.5 | 0.55 | Small drops 20%, and alpine small is on target (0.71-0.78x vs 0.7) so this nearly offsets it. Alpine pass rates are mostly slab-free, so they rose least (a 14% pass for elk). |
| AlpineLarge | 1.3 | 1.3 | With Large 0.65 the product 0.85 is 15% below the 1.0x mean now (1.27 / 0.73 over seeds, target 0.7), so it holds. If the slope fix lifts alpine elk, drop this to 1.0. |
| DryGuild | 1.0 | 0.25 | Fort Rock passes 77-94% where it passed 16-18%, a gain of 5x; the guild small total is about 470 per km2 against about 90-100 wanted (target 249 chicken-free in total). 0.25 x Small 0.58 puts the guild near 95 per km2. Raise it to 0.4 if the pronghorn count (15 to 4) is judged too low, or give pronghorn its own x2 rule. |
| GoatMul | 0.33 | 0.33 | Applies on top of DryGuild (goats 68 per km2 become about 17 with 0.25; keep). No change. |
| HorseMul | 0.5 | 0.5 | Horses are under 8 per km2 at Fort Rock; fine. |
| PigMul, pig shares | 0.28; 1 / 0.6 / 0.3 / 0.15 | no change | Willamette 5-9 against a 5-8 target; Alsea 9. |
| ChickenShare | 0.10 | 0.10 | Willamette 0-10 against vanilla 127-135. |
| Niche caps | deer 0.033, moose 0.012, canid 0.196, felid 0.0077 | 0.021, 0.008, 0.14, 0.0077 | These caps were computed from Large 2.0 and Small 0.65, so scale them with Large 0.65 and Small 0.58. Not observed directly in these runs (mod species did not show above 8 per km2). |
| OwnFauna tries | n/a | raccoon x0.75, fox-red x0.6, mountainbeaver x0.5, groundsquirrel own tries x0.5 (dry guild) | Raccoon (175-200) and fox (115-142) are 1.5-2x vanilla's own figures on top of the class cut; mountainbeaver has no vanilla analogue and sits at 45-69 even in the alpine disc. Marmot, pika and marten (8 / 44 / 19) are fine. |

Projected totals with these settings (my arithmetic from the per-species counts; they assume Alsea large rises to 40 per km2 and wolf to 40):

| site | projected chicken-free | target |
|---|---|---|
| Alsea | about 1.25x | 1.25 |
| Willamette | about 1.5x | 1.5 |
| East dry | about 1.0-1.1x | 1.0 |
| Alpine | about 0.85x (seed 777001 about 0.7x) | 0.7 |

Notes: re-run after the slope fix is in and use that round to check Alsea food (currently 0.75x, the lowest). The Alsea large factor can only be judged after the fix; if deer plus elk exceed about 45 per km2 there, lower Large to 0.55 instead of adding Alsea-specific rules.

## Round 10 (final: slope lift + Revision 10)

Runs: `rw-{alsea,willamette,eastdry,alpine}-r10-{424242,777001}`, all steps passed, climate unreadable 0. Disc 1.033 km2. Chicken-free ratios divide by vanilla 394 / 427 / 249 / 395 and subtract our feral chickens (Willamette 3 in seed 424242, 0 in 777001).

### Totals against target

| site | target | seed | land/km2 | with chickens | chicken-free | small x | medium x | large x | food x | leather x | transect x |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Alsea | 1.25 | 424242 | 532 | 1.05 | 1.35 | 1.16 | 0.64 | 0.71 | 0.73 | 1.31 | 0.69 |
| Alsea | 1.25 | 777001 | 462 | 0.91 | 1.17 | 0.96 | 0.64 | 1.04 | 0.66 | 1.15 | 0.66 |
| Willamette | 1.5 | 424242 | 611 | 1.09 | 1.42 | 1.12 | 0.85 | 1.58 | 0.89 | 1.58 | 1.27 |
| Willamette | 1.5 | 777001 | 612 | 1.10 | 1.43 | 1.14 | 0.73 | 1.92 | 0.96 | 1.58 | 0.91 |
| East dry | 1.0 | 424242 | 151 | 0.49 | 0.61 | 0.51 | 0.35 | 0.62 | 0.43 | 0.60 | 1.20 |
| East dry | 1.0 | 777001 | 186 | 0.61 | 0.75 | 0.63 | 0.42 | 0.81 | 0.67 | 0.77 | 0.67 |
| Alpine | 0.7 | 424242 | 312 | 0.60 | 0.79 | 0.56 | 0.61 | 1.19 | 0.66 | 0.88 | 1.26 |
| Alpine | 0.7 | 777001 | 311 | 0.60 | 0.79 | 0.53 | 0.70 | 1.35 | 0.71 | 0.95 | 0.74 |

Seed spread (chicken-free): Alsea 0.18, Willamette 0.01, East dry 0.14, Alpine 0.00.

### Probe pass rates (seed 424242, 400 columns)

| species | Alsea | Willamette | East dry | Alpine |
|---|---|---|---|---|
| elk / whitetail | 19% (was 5%) | 81 / 83% | 96% | 41% (was 14%) |
| fence lizard | 32% | 89% | 97% | 41% |
| rattlesnake | 0% (rain) | 48% | 97% | 0% (rain) |
| angora goat | 0% (rain) | 0% (rain) | 97% | 0% (rain) |

Slope lift histogram (quarter blocks lifted, elk probe): Alsea 2/4 in 52 columns, 3/4 in 2, 1/4 in 2; Willamette 2/4 in 11, 1/4 in 2; East dry 1/4 in 72, 2/4 in 4; Alpine 2/4 in 96, 1/4 in 9, 3/4 in 1. The lift is used mostly at Alsea and alpine, where the ground is forest floor; it covers a half-block step, not steeper slopes.

### What still blocks Alsea deer and elk (box does not fit 300 of 400)

The blocking blocks listed by the probe are not trunks and not slopes beyond a block: `forestfloor-1` 140, `realworld:forestfloorslab-1` 25, `forestfloor-0` 16, `forestfloor-2` 13. They are the forest floor layer blocks (leaf litter layers a fraction of a block high) lying in the animal's box beside the standing column; logs are only in the cell-block list (vine maple and Douglas fir logs, 2 each). So the box is rejected by the one-to-three-layer forest floor lumps next to the lifted position, over a footprint wider than one column. The lift handles the slab under the animal but not the layer blocks in the neighbouring columns of the box. The same signature shows at alpine (forestfloor-1 35, soil-medium-normal 28, forestfloor-7 17). Fix to try if wanted: treat `forestfloor-N` layers (and the neighbours' slabs) as passable for the box test when they are under half a block, or lift by the highest of the box's columns.

### Checks

- **Alsea deer and elk per km2:** whitetail 8 / 15, elk 4 / 2 (total 12 / 17, against 14 in round 9 and 28-40 at Willamette). The mod deer niche cap (0.021) is not in play: no mod deer (cervidae/capreolinae codes) appear in any of the 8 counts. Large is 0.71 / 1.04x vanilla, so the cap is not what limits Alsea deer; the 19% pass is.
- **Pronghorn at Fort Rock:** 6 / 0 (expected about 8). Seed 2 has none; two seeds with 6 and 0 sit below the expectation, driven by pass rates and the x2 rule being applied to few tries (pronghorn range boxes).
- **Feral goats at Fort Rock:** angora 5 / 4, valais 0 / 8; about 5-12 combined, down from about 68 (DryGuild x0.25). Burros are refused by temperature, horses 4 (grey, seed 2). No goats at Alsea, Willamette or alpine (rain refusal).
- **Willamette pig:** 13 / 9 (target 5-8; at the top of the band). Willamette wolf 75 / 61 against vanilla 39: still high.
- Raccoon 144 / 111 (Alsea), 113 / 155 (Willamette); fox 59 / 60 (Alsea), 65 / 46 (Willamette), 27 / 33 (East dry); groundsquirrel East dry 11 / 21; mountain beaver 27 / 24, 28 / 22, 21 / 13. All now at or below vanilla levels. Nothing absurd: the largest single species is raccoon at about 150, then snowshoe hare 75-81 at alpine and cottontail 78-111 at the lowland sites.
- Fish: none counted in any of the rw runs.

### Verdict (chicken-free, mean of seeds)

| site | target | measured | spread | within? |
|---|---|---|---|---|
| Alsea | 1.25 | 1.26 | 0.18 | yes. Food 0.70x is the weak point (deer and elk still held back by the box test). |
| Willamette | 1.5 | 1.43 | 0.01 | yes (-5%); large 1.6-1.9x is above, food 0.93x is right. |
| East dry | 1.0 | 0.68 | 0.14 | **no: -32%**, beyond the spread. Every class is low (small 0.51-0.63, medium 0.35-0.42, large 0.62-0.81). |
| Alpine | 0.7 | 0.79 | 0.00 | yes (+13%, within the 15% band); food 0.69x is in the lean band. |

### Final tweaks (only where beyond noise)

Only East dry needs a change. The Fort Rock pass rates are now 96-97%, so the cut of Revision 10 (DryGuild 0.25 on top of Small 0.58) was too hard. The target is about 249 per km2 chicken-free; we have 151 / 186.
- `DryGuild` 0.25 to 0.45: the guild small animals are only about 60-80 per km2 now (needs about +50), and the goats, which follow the guild, go from 5-12 to 10-20.
- `TierHarsh` 0.75 to 1.0: large is 0.62-0.81x; +33% reaches about 20 per km2 (target about 25).
- Expected East dry result: small about 180-200, medium about 25, large about 20, so about 230-245 or about 0.95x. If only one lever is wanted, DryGuild 0.45 alone gives about 0.85x.
Leave Alsea, Willamette and alpine alone. Alsea food will improve when the box test stops rejecting the forest floor layers; Willamette wolf (61-75) and pig (13 / 9) are the two items to watch but are inside the totals target.

## Round 11 (Revision 11)

Runs: `rw-alsea-r11-{424242,777001}`, `rw-eastdry-r11-{424242,777001}`, `rw-willamette-r11-424242`, `rw-alpine-r11-424242`; all steps passed. Willamette and alpine have one seed only, so their spread is unknown (earlier rounds: 0.01-0.06 and 0.00-0.03). The 777001 rows of Willamette and alpine in the analyzer's report are stale fallbacks from an old round and are ignored. Chicken-free ratios divide by vanilla 394 / 427 / 249 / 395; we had no feral chickens in these runs.

### Totals against target

| site | target | seed | land/km2 | with chickens | chicken-free | small x | medium x | large x | food x | leather x | transect x |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Alsea | 1.25 | 424242 | 541 | 1.07 | 1.37 | 1.05 | 1.09 | 1.21 | 0.84 | 1.41 | 0.91 |
| Alsea | 1.25 | 777001 | 520 | 1.02 | 1.32 | 1.05 | 0.82 | 1.42 | 0.85 | 1.36 | 0.78 |
| Willamette | 1.5 | 424242 | 601 | 1.08 | 1.41 | 1.08 | 0.80 | 2.12 | 1.01 | 1.60 | 1.06 |
| East dry | 1.0 | 424242 | 318 | 1.04 | 1.28 | 0.95 | 1.35 | 1.43 | 1.34 | 1.38 | 2.33 |
| East dry | 1.0 | 777001 | 331 | 1.08 | 1.33 | 0.97 | 1.38 | 1.76 | 1.40 | 1.44 | 1.93 |
| Alpine | 0.7 | 424242 | 299 | 0.58 | 0.76 | 0.48 | 0.98 | 0.96 | 0.69 | 0.91 | 1.42 |

Spread (chicken-free): Alsea 0.05, East dry 0.05; Willamette and alpine one seed.

### Probe pass rates (seed 424242)

| species | Alsea | Willamette | East dry | Alpine |
|---|---|---|---|---|
| elk (whitetail alike) | 54% (19% in round 10) | 82% | 98% | 70% (41%) |
| fence lizard | 32% | 89% | 97% | 39% |
| angora goat | 0% (rain) | 0% (rain) | 97% | 0% (rain) |

Alsea slope lift (quarter blocks): 2/4 in 122 columns, 4/4 (the full-block top next door) in 72. The remaining Alsea box failures (160 of 400) are still `forestfloor-1` 76, `forestfloorslab-1` 14, `forestfloor-0` 9, `forestfloor-3` 7: forest floor layers again, no longer the main cause.

### Checks

- **Alsea deer and elk:** whitetail 17 / 16, elk 3 / 5, so 20-23 per km2 (round 10: 12-17). Large is 1.21 / 1.42x vanilla against the 1.25x target, so the Large factor is not overshooting, and no mod deer appear in any run, so the deer niche cap is not in play. Elk stays below whitetail (3-5 against 16-17) even at 54% pass, which means the elk's own rule (not the box) holds it. Alsea food is 0.84 / 0.85x (was 0.66-0.73): better, still the lowest ratio; leather is 1.36-1.41x.
- **East dry:** now over, not under: 1.28 / 1.33 chicken-free (target 1.0). Medium 1.35-1.38x (pronghorn 35 / 12; angora 14 / 23 and valais 9 / 19, so goats 23 / 42; cougar 7 / 12), large 1.43-1.76x (whitetail 13 / 14, elk 9 / 12, horses 8 / 11), small 0.95-0.97x with chickens (1.27 chicken-free). Pronghorn at 12-35 is above the 8 expected. Goats are 23-42 per km2 against the 5-12 of round 10. Rattlesnake 9 / 10.
- **Willamette:** 1.41 chicken-free, on target (-6%). Large 2.12x (whitetail 33, elk 10, black bear 11) is high but food is 1.01x. Pig 14 (target 5-8), wolf 60, cougar 14.
- **Alpine:** 0.76 chicken-free, +9% against 0.7, on target. Elk pass 70% (was 41%) yet only 8 elk; wolf 67 (vanilla 39). Food 0.69x is in the lean band. The lift did not push alpine off target.
- **Absurd check:** nothing at several hundred. Largest: raccoon 125 (Alsea), 117-148 (Willamette), cottontail 71-105, wolf 54-79 at Alsea and 60-67 elsewhere, which is up to 2x vanilla's 39 and the only repeated oddity.

### Verdict (chicken-free, mean of seeds)

| site | target | measured | spread | within? |
|---|---|---|---|---|
| Alsea | 1.25 | 1.35 | 0.05 | +8%: inside the 15% band, but beyond the spread; food 0.85x is the weak part |
| Willamette | 1.5 | 1.41 | one seed | yes (-6%) |
| East dry | 1.0 | 1.30 | 0.05 | **no: +30%**; every class above, goats and pronghorn most |
| Alpine | 0.7 | 0.76 | one seed | yes (+9%) |

### Tweaks (only where beyond noise)

East dry is the only site beyond noise, and the cause is that the two Revision 11 levers together (DryGuild 0.45, TierHarsh 1.0) overshoot the round 10 estimate (about 0.95x); the lift also raised the Fort Rock deer, elk and goats a little. One lever is enough: set `TierHarsh` 1.0 to 0.8. Everything in the harsh tier falls by 20%, which takes the measured 318 / 331 per km2 to about 255-265, about 1.04x chicken-free of 249. The goats fall to about 18-34 and pronghorn to about 10-28, and DryGuild stays at 0.45. If goats should be rarer still, use `GoatMul` 0.33 to 0.2 rather than DryGuild. Leave Alsea, Willamette and alpine alone: Alsea is +8% with two seeds agreeing and the Large factor behaving; its remaining gap is food, 0.85x, from too few elk. Watch items, not changes: Alsea elk below whitetail, wolf at 54-79 per km2 in the lowlands, Willamette pig at 14 (the PigMul 0.28 lands at about 2x its 5-8 target).
