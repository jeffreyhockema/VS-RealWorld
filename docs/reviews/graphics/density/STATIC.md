# Static spawn analysis: what spawns, how many, what it drops

Read-only analysis (2026-12-15). Companion to the in-game count measurement. Nothing in the repo was changed except this file.
Numbers come from the entity JSON (vanilla `G:/Games/Vintagestory/assets/survival/entities/animal/**`, ours `realworldassets/assets/realworldassets/entities/**`), the in-memory edits in `realworldassets/src/{Wildlife,OwnFauna,ModFauna}.cs`, and a decompile of the installed `VintagestoryLib.dll` / `VSEssentials.dll` (ilspycmd, scratch only) for the spawner logic.

## 0. Read this first (what the static numbers can and cannot say)

* "Ideal" below means **every spawn try finds a valid cell (P = 1)** and the climate is inside the species' limits. Real density = ideal x P(success). P is not knowable from files: it depends on how often `surface+1` is a block in the species' `insideBlockCodes`, the light, the forest/shrub maps, and (for ours) the range boxes. The in-game counts must supply P; the static side gives tries, herd sizes, areas and caps.
* 1 km2 = 977 chunk columns of 32 x 32 blocks (1,000,000 / 1,024).
* Herd size is the mean of the real `NatFloat` after the spawner's rule (stochastic rounding, re-roll while <= 0), simulated, not the JSON `avg` (uniform avg 2 var 3 gives 2.78, not 2).
* Reference habitats (my assumption, not measured; climate in degrees C annual mean as the spawner reads it): H1 Oregon Coast Range wet forest (10 C, rain 0.75, forest 0.8, shrub 0.3, 300 m), H2 Willamette valley grass/oak (12, 0.45, 0.15, 0.35, 80 m), H3 E-Oregon sagebrush (8, 0.2, 0.02, 0.5, 1300 m), H4 Mojave (20, 0.05, 0, 0.2, 700 m), H5 Sierra mixed conifer (8, 0.55, 0.7, 0.3, 1700 m), H6 subalpine Cascades (2, 0.6, 0.15, 0.3, 2000 m). The "vanilla world" column evaluates **all** vanilla spawners at their own vanilla limits, with vanilla relative heights 1.10 / 1.05 / 1.25 / 1.10 / 1.40 / 1.60 (256-high vanilla world, sea 110).
* Our relative-height conversion (`Wildlife.RelativeY`, `Wildlife.cs:46-51`) is 1 + metres / (MapSizeY - sea). I used 1394 m per unit (MapSizeY 1504, sea 110; **uncertain**, the real values come from `WorldParams`). Vanilla `maxY` limits that we did not edit (bear 1.6, pig 1.3, moose 1.5, fox/wolf/raccoon none) therefore mean roughly 840 m, 420 m, 700 m.
* Not found on this machine: Hieronymus's reptile collection and the Critters Pack (only our two mods are in `%APPDATA%/VintagestoryData/Mods`, the game's `Mods` folder holds only the engine DLLs). Their spawn numbers are **unknown**; `ModFauna.cs` only changes their climate/height/range, never tries, so whatever tries they ship stand. Fauna of the Stone Age (FotSA) Capreolinae, Caninae, Felinae, Chelonioidea zips were found in `C:/Users/<user>/Desktop/VS Mod Backups/` and read.

## 1. How the spawners count (verified from the decompile)

**Worldgen (`Vintagestory.ServerMods.GenCreatures.OnChunkColumnGen`, `TrySpawnGroupAt`)**
* Per chunk column, per entity type with `worldgen.TriesPerChunk`: tries = TriesPerChunk x `neutralCreatureSpawnMultiplier` (1.0, `assets/survival/worldgen/global.json:11`; hostile group exempt). The loop `while (n-- > rnd.NextDouble())` makes the expected number of tries exactly TriesPerChunk (0.05 = a 5 percent chance of one try per chunk).
* Each try picks one random (x,z) in the chunk, rolls the herd size N (re-roll up to 10 times while N <= 0), then needs **N valid cells** among up to 4N+5 attempts scattered about +-5 blocks around the origin. If fewer than N are found nothing spawns (all or nothing). Each cell must pass: block at surface+1 in `insideBlockCodes`, solid ground below, light, climate map (temp, rain), forest and shrub maps, height band, no collision; then `OnTrySpawnEntity` handlers (ours: `OwnFauna.InRange`, `ModFauna.InRange`) can veto the whole spawn after the cells were found.
* Herd composition: the first animal is always the type that owns the tries (usually the adult male); each further animal is the same type with probability min(0.2, 1/types) and otherwise a random companion (adult female, babies). So only a share of a herd are adults (deer 47 percent of the animals after the first).
* Expected animals per chunk = tries x herd x P. Only the types that have `worldgen` conditions spawn: for most vanilla animals that is the adult male only; the **bear and raccoon files give both genders the same conditions** (their tries count twice), and our reptiles' `*-adult-*` rows do too.

**Runtime (`ServerSystemEntitySpawner`, `ReloadSpawnStates_offthread`, `TrySpawnSomethingAt_offthrad`)**
* Every 0.5 s (`SpawnerOffthread`): each type with `MaxQuantity != 0` passes a coin flip of `runtime.chance`. 0.0006 is about one attempt per 14 minutes; 0.0001, one per 83 minutes.
* The cap is **loaded entities server-wide** of that exact entity code (`server.LoadedEntities`, not an area): `MaxQuantity x (1 + (players-1) x ServerConfig.SpawnCapPlayerScaling x type.SpawnCapPlayerScaling)` minus the loaded count. `ServerConfig.SpawnCapPlayerScaling` is 0.5 here (`%APPDATA%/VintagestoryData/serverconfig.json:32`); with one player scaling is 1. `maxQuantityByGroup` counts only entities whose own runtime block names the same group (so females and babies, which have no runtime block, are not counted: the cap limits the leader types, and the herd that spawns with each leader is on top).
* On top of that a per-player area cap: the count of that code inside the 7 x 7 chunk columns (+-3) around each player must not exceed cap / players. Spawn tries only happen inside those 49 columns (about 96 m around the player), at `MinDistanceToPlayer` (default 18) from the player. Defaults when a file omits them (API): `MaxQuantity 20`, `Chance 1.0`, herd uniform 1 (`Vintagestory.API.Common.Entities.RuntimeSpawnConditions`, `BaseSpawnConditions`). `hostile` types do nothing during the grace period.
* So: worldgen sets the baseline population per chunk (once, at generation); runtime is a slow top-up around the player that refills a code up to its cap. In a rich habitat the worldgen herds already exceed the caps and runtime adds nothing; in a poor one runtime keeps a floor of about `maxQuantity x herd` per code near the player.


## 2. Species table

Columns follow the request. "tries/chunk" is the sum over the variants that carry the tries (male and female both for bear, raccoon, our cougar and reptiles; 2 pig adult/elder; 2 moose genders). "habitats valid" is how many of the 6 reference habitats the species can spawn in under vanilla limits / under our limits (range boxes applied for ours). Drops are per adult: hides S/M/L = small/medium/large (bear hide counted large, fox/raccoon hide counted small, FotSA pelts counted medium), "bush" = `bushmeat-raw` (cooked satiety 120), "red" = `redmeat-raw` (cooked satiety 280), "poult" = `poultry-raw` (200) (`assets/survival/itemtypes/food/{bushmeat,redmeat,poultry}.json`). Danger values are the melee `damage` of the strongest `meleeattack` against `player` in the `taskai` block; "attacks" means it seeks the player without being hit first, "flees, bites back" means it flees and only fights after damage.

### 2A. Vanilla species that can spawn in a Real World world (`Wildlife.FromHere`, `Wildlife.cs:140-155`)

Source lines (vanilla tries): bear `mammal/bear-adult.json:604`, fox `:344`, hare `:350` (european, copied for jackrabbit), raccoon `:263`, wolf `:411`, deer `hooved/deer-adult.json:716`, goat `:721`, moose `:422`, pig `:533`, sheep `:488`, fish `freshwater-adult.json:321`, `saltwater-adult.json:283`. Our edits: `Wildlife.cs` elk 71-73, whitetail 75-79, fox 81-82, black bear 83-84, pig 85-87, sheep/goat table 36-43 and 106-111, fish 88-101, jackrabbit 224-243.
Everything not in `FromHere` is shut out (tries 0, runtime chance 0 and max 0, `Wildlife.cs:159-173`): gazelle, hyena, chicken, reef fish, arctic fox, every other hare/deer/goat/sheep/pig/bear/fish type.

| prefix | tries/chunk (sum of variants) | herd mean | animals/chunk (tries x herd) | animals/km2 ideal | runtime chance | max qty (code / group) | habitat limits used (ours) ; vanilla if changed | habitats valid (of 6): vanilla / ours | drops per adult (meat, hides S/M/L, fat) | danger |
|---|---|---|---|---|---|---|---|---|---|---|
| bear-black | 0.014 | 1.07 | 0.015 | 15 | 1.5e-05 | 1 / grp 4 | T -5..22; R 0.25..1; F 0.3..1; Y 0..1.6 ; vanilla: T -5..20; R 0.25..1; F 0.5..1; Y 0..1.6 | 2 / 1 | 12 bush; 1 L; fat 2 | attacks, 10 |
| bear-brown | 0.014 | 1.07 | 0.015 | 15 | 1.5e-05 | 1 / grp 4 | T -15..10; R 0.1..1; F 0.2..1; Y 0..1.6 | 2 / 1 | 16 bush; 1 L; fat 3 | attacks, 12 |
| fox-red | 0.075 | 2.00 | 0.1503 | 147 | 0.0006 | 4 | T -15..22; R 0.25..1; F 0..0.75; S 0..0.75; F|S>=0.25 ; vanilla: T -15..15; R 0.25..1; F 0..0.75; S 0..0.75; F|S>=0.25 | 3 / 3 | 2 bush; 1 S; fat 0.25 | flees, bites back 4 |
| raccoon-common | 0.12 | 2.01 | 0.2406 | 235 | 0.0009 | 4 | T -4..24; R 0.25..1; F 0.25..1.0 | 2 / 2 | 2 bush; 1 S; fat 0.25 | flees, bites back 3 |
| wolf-eurasian | 0.07 | 2.01 | 0.1404 | 137 | 0.0002 | 5 | T -15..15; R 0.25..1; F 0.5..1 | 2 / 2 | 7 bush; 1.5 M; fat 1.25 | attacks, 8 |
| deer-whitetail | 0.006 | 2.78 | 0.01667 | 16 | 0.0005 | 2 / grp 12 | T -5..22; R 0.25..1; F 0..0.75; S 0..0.75; F|S>=0.25; Y 0.9..3.15 ; vanilla: T -5..15; R 0.25..1; F 0..0.75; S 0..0.75; F|S>=0.25; Y 0.9..1.4 | 2 / 3 | 13 red; 1.7 L; fat 2 | flees, bites back 8 |
| deer-elk | 0.006 | 2.78 | 0.01665 | 16 | 0.0005 | 2 / grp 12 | T 2..19; R 0.2..1; F 0..1; S 0..1; Y 0.9..2 ; vanilla: T -14..-2; R 0.2..1; F 0..0.6; S 0..0.6; Y 1.2..1.8 | 0 / 3 | 20 red; 2 L; fat 2 | flees, bites back 12 |
| goat-angora | 0.05 | 2.78 | 0.1388 | 136 | 0.005 | 2 / grp 8 | T -5..14; R 0..0.5; F 0..0.4; S 0..1; Y 1.29..2.43 ; vanilla: T -5..12; R 0..0.5; F 0..0.4; S 0..0.8; Y 1.4..1.8 | 0 / 1 | 12 red; 1.7 M; fat 1.7 | flees, bites back 7 |
| goat-mountain | 0.05 | 2.78 | 0.139 | 136 | 0.005 | 2 / grp 8 | T -20..8; R 0..0.85; F 0..0.3; S 0..1; Y 2.08..99 ; vanilla: T -19..1; R 0..0.8; F 0..0.2; S 0..0.8; Y 1.5..1.99 | 0 / 1 | 12 red; 1.7 M; fat 1.7 | flees, bites back 7.5 |
| goat-valais | 0.02 | 2.77 | 0.05547 | 54 | 0.005 | 2 / grp 8 | T -5..12; R 0..0.6; F 0..0.4; S 0..1; Y 1.11..2.15 ; vanilla: T -5..10; R 0..0.5; F 0..0.4; S 0..0.8; Y 1.1..1.5 | 1 / 1 | 12 red; 1.7 M; fat 1.7 | flees, bites back 7 |
| deer-moose | 0.003 | 2.00 | 0.005997 | 6 | 0.00025 | 2 / grp 4 | T -19..-4; R 0.35..1; F 0..0.95; S 0..0.95; F|S>=0.35; Y 0.9..1.5 | 0 / 0 | 13 red; 1.7 L; fat 2 | attacks, 12 |
| pig-eurasian | 0.044 | 2.41 | 0.1061 | 104 | 0.0003 | 20(def) / grp 5 | T 0..24; R 0.2..1; F|S>=0.3; Y 0..1.3 ; vanilla: T 0..20; R 0.4..1; F|S>=0.4; Y 0..1.3 | 1 / 2 | 9 red; 1.5 M; fat 2 | attacks, 5 |
| sheep-bighorn | 0.07 | 3.00 | 0.21 | 205 | 0.0001 | 4 / grp 8 | T -12..27; R 0..0.55; F 0..0.4; S 0..1; Y 1.22..99 ; vanilla: T -10..17; R 0.05..0.5; F 0..0.4; S 0..0.4; Y 1.4..99 | 0 / 2 | 13 red; 1.2 L; fat 1 | attacks, 7.5 |
| sheep-mouflon | 0.004 | 3.00 | 0.01201 | 12 | 0.0001 | 4 / grp 8 | T 2..20; R 0.15..0.8; F 0..0.5; S 0..0.8; Y 1.03..2.08 ; vanilla: T 3..20; R 0.3..1; F 0..0.5; S 0..0.5; Y 1.1..1.4 | 0 / 2 | 13 red; 1.2 L; fat 1 | attacks, 7.5 |
| hare-jackblack | 0.14 | 2.28 | 0.3198 | 312 | 0.007 | 3 | T 5..30; R 0..0.4; F 0..0.3; S 0..1; Y 0.8..99 ; vanilla:  | - / 2 | 2 red; 0.5 S; fat 0 | flees |
Reading note for 2A: our tries for every one of these equal vanilla's (we only change climate, height and cell lists), except the **jackrabbit** (a new spawner copying the european hare's 0.14 tries, `Wildlife.cs:229-241`) and the **fish** (see 2D). So "ours vs vanilla" per species is about **where** it may spawn, not how many per valid chunk (the habitats-valid column).

### 2B. Our own species (`realworldassets:*`, climate/height/range from `OwnFauna.Rows`, `OwnFauna.cs:61-172`, applied at `OwnFauna.cs:197-224`; a try outside the boxes is wasted at `OwnFauna.cs:234-240`)

| prefix | tries/chunk (sum of variants) | herd mean | animals/chunk (tries x herd) | animals/km2 ideal | runtime chance | max qty (code / group) | habitat limits used (ours) | habitats valid (of 6): vanilla / ours | drops per adult (meat, hides S/M/L, fat) | danger |
|---|---|---|---|---|---|---|---|---|---|---|
| beaver | 0.05 | 2.00 | 0.1 | 98 | 0.0004 | 4 / grp 12 | T -12.0..24.0; R 0.12..1.0; F 0..1.0; S 0..1.0; Y 0.993..3.08 | - / 5 | 5 red; 1 M; fat 1.5 | flees, bites back 3 |
| cottontail-brush | 0.12 | 1.25 | 0.1504 | 147 | 0.005 | 3 / grp 9 | T 8.0..20.0; R 0.3..1.0; F 0..0.7; S 0..1.0; F|S>=0.2; Y 0.993..2.43 | - / 1 | 1 red; 0.4 S; fat 0 | flees |
| cottontail-desert | 0.12 | 1.25 | 0.15 | 147 | 0.005 | 3 / grp 9 | T 12.0..28.0; R 0..0.5; F 0..0.3; S 0..1.0; Y 0.928..2.43 | - / 1 | 1 red; 0.4 S; fat 0 | flees |
| cottontail-mountain | 0.12 | 1.25 | 0.1502 | 147 | 0.005 | 3 / grp 9 | T -6.0..16.0; R 0.05..0.55; F 0..0.5; S 0..1.0; Y 1.22..3.44 | - / 1 | 1 red; 0.4 S; fat 0 | flees |
| cougar | 0.0085 | 1.00 | 0.0085 | 8 | 4e-05 | 2 | T -2..24; R 0.1..1; F|S>=0.3; Y 0.928..3.51 | - / 5 | 9 bush; 2 M; fat 1.5 | attacks, 12 |
| fisher | 0.012 | 1.00 | 0.012 | 12 | 0.00012 | 2 / grp 4 | T -10.0..22.0; R 0.35..1.0; F 0.55..1.0; S 0..1.0; Y 1.07..2.79 | - / 1 | 1.5 bush; 1 S; fat 0.2 | flees, bites back 4 |
| groundsquirrel | 0.08 | 3.00 | 0.2396 | 234 | 0.0006 | 6 / grp 18 | T 2.0..22.0; R 0.1..0.75; F 0..0.45; S 0..1.0; Y 1..2.79 | - / 2 | 0.8 red; 0.25 S; fat 0 | flees |
| marmot-hoary | 0.07 | 3.00 | 0.2103 | 205 | 0.0005 | 4 / grp 12 | T -30.0..30.0; R 0..0.9; F 0..0.35; S 0..1.0; Y 1.93..99 | - / 2 | 3 red; 1 S; fat 0.4 | flees |
| marmot-yellowbellied | 0.07 | 3.00 | 0.2099 | 205 | 0.0005 | 4 / grp 12 | T -30.0..30.0; R 0..0.9; F 0..0.35; S 0..1.0; Y 1.93..99 | - / 2 | 3 red; 1 S; fat 0.4 | flees |
| marten | 0.02 | 1.00 | 0.02 | 20 | 0.0002 | 2 / grp 4 | T -30.0..30.0; R 0.35..1.0; F 0.5..1.0; S 0..1.0; Y 1..3.37 | - / 1 | 0.5 bush; 1 S; fat 0.1 | flees, bites back 4 |
| mountainbeaver | 0.05 | 1.50 | 0.07511 | 73 | 0.0004 | 3 / grp 9 | T 0.0..17.0; R 0.45..1.0; F 0.3..1.0; S 0..1.0; Y 1..3.08 | - / 2 | 1.2 red; 0.6 S; fat 0 | flees, bites back 1.5 |
| opossum | 0.05 | 1.07 | 0.05363 | 52 | 0.0006 | 3 / grp 6 | T 7.0..24.0; R 0.2..1.0; F 0..0.9; S 0..1.0; Y 1..1.86 | - / 2 | 2 bush; 1 S; fat 0.4 | flees, bites back 2 |
| pika | 0.09 | 2.00 | 0.1801 | 176 | 0.0006 | 4 / grp 12 | T -30.0..30.0; R 0..0.9; F 0..0.2; S 0..1.0; Y 2.08..99 | - / 1 | 0.5 red; -; fat 0 | flees |
| pronghorn | 0.004 | 6.00 | 0.02399 | 23 | 0.0004 | 2 / grp 12 | T 3.0..17.0; R 0..0.4; F 0..0.15; S 0..1.0; Y 1.18..3.01 | - / 1 | 11 red; 1.5 M; fat 0.8 | flees |
| riverotter | 0.03 | 2.00 | 0.06007 | 59 | 0.0004 | 3 / grp 6 | T -2.0..19.0; R 0.3..1.0; F 0..1.0; S 0..1.0; Y 0.996..2.43 | - / 4 | 2.5 bush; 1 S; fat 0.4 | flees, bites back 2.5 |
| seaotter | 0.02 | 3.00 | 0.06 | 59 | 0.0004 | 6 / grp 12 | T 7..17; Y 0.98..1.02 | - / 0 | 4 bush; 1 M; fat 1 | flees, bites back 2 |
| skunk-striped | 0.05 | 1.07 | 0.05358 | 52 | 0.0006 | 3 / grp 6 | T -2.0..24.0; R 0.05..1.0; F 0..0.8; S 0..1.0; Y 1..2.94 | - / 6 | 1.5 bush; 1 S; fat 0.25 | flees, bites back 1.5 |
| skunk-spotted | 0.05 | 1.07 | 0.05356 | 52 | 0.0006 | 3 / grp 6 | T 3.0..24.0; R 0.1..1.0; F 0..0.85; S 0..1.0; Y 1..2.72 | - / 4 | 1.5 bush; 1 S; fat 0.25 | flees, bites back 1.5 |
| snowshoehare-summer | 0.12 | 1.25 | 0.1497 | 146 | 0.005 | 3 / grp 9 | T -30.0..30.0; R 0.3..1.0; F 0.4..1.0; S 0..1.0; Y 1.43..3.37 | - / 1 | 1.5 red; 0.5 S; fat 0 | flees |
| wolverine | 0.003 | 1.00 | 0.003 | 3 | 3e-05 | 1 / grp 2 | T -30.0..30.0; R 0.15..1.0; F 0..0.8; S 0..1.0; Y 1.86..3.87 | - / 1 | 4 bush; 1 M; fat 0.5 | attacks, 6 |
| horse-bay | 0.001143 | 6.99 | 0.007992 | 8 | 0.0002143 | 2 / grp 14 | T 4.0..14.0; R 0.1..0.45; F 0..0.3; S 0..1.0; Y 1.14..3.01 | - / 1 | 18 red; 2 L; fat 2 | flees, bites back 10 |
| horse-chestnut | 0.0008 | 6.99 | 0.005589 | 5 | 0.00015 | 2 / grp 14 | T 4.0..14.0; R 0.1..0.45; F 0..0.3; S 0..1.0; Y 1.14..3.01 | - / 1 | 18 red; 2 L; fat 2 | flees, bites back 10 |
| horse-black | 0.000229 | 7.00 | 0.001603 | 2 | 4.29e-05 | 2 / grp 14 | T 4.0..14.0; R 0.1..0.45; F 0..0.3; S 0..1.0; Y 1.14..3.01 | - / 1 | 18 red; 2 L; fat 2 | flees, bites back 10 |
| horse-grey | 0.000229 | 7.00 | 0.001603 | 2 | 4.29e-05 | 2 / grp 14 | T 4.0..14.0; R 0.1..0.45; F 0..0.3; S 0..1.0; Y 1.14..3.01 | - / 1 | 18 red; 2 L; fat 2 | flees, bites back 10 |
| horse-dun | 0.000686 | 6.99 | 0.004796 | 5 | 0.0001286 | 2 / grp 14 | T 4.0..14.0; R 0.1..0.45; F 0..0.3; S 0..1.0; Y 1.14..3.01 | - / 1 | 18 red; 2 L; fat 2 | flees, bites back 10 |
| horse-palomino | 0.000114 | 7.00 | 0.0007983 | 1 | 2.14e-05 | 2 / grp 14 | T 4.0..14.0; R 0.1..0.45; F 0..0.3; S 0..1.0; Y 1.14..3.01 | - / 1 | 18 red; 2 L; fat 2 | flees, bites back 10 |
| burro-grey | 0.001867 | 5.00 | 0.009331 | 9 | 0.0003333 | 2 / grp 10 | T 12.0..28.0; R 0..0.25; F 0..0.15; S 0..1.0; Y 0.892..2.65 | - / 1 | 11 red; 1 M, 1 L; fat 1.5 | flees, bites back 7 |
| burro-brown | 0.000933 | 5.00 | 0.004661 | 5 | 0.0001667 | 2 / grp 10 | T 12.0..28.0; R 0..0.25; F 0..0.15; S 0..1.0; Y 0.892..2.65 | - / 1 | 11 red; 1 M, 1 L; fat 1.5 | flees, bites back 7 |
| pinniped-harborseal-female | 0.03 | 3.26 | 0.09769 | 95 | 0.00075 | 6 / grp 24 | T 5..21; Y 0.98..1.03 | - / 0 | 7 red; 1 M; fat 2 | flees |
| pinniped-californiasealion-female | 0.02 | 6.00 | 0.12 | 117 | 0.0005 | 6 / grp 24 | T 10..21; Y 0.98..1.03 | - / 0 | 8 red; 1.5 M; fat 2 | flees |
| pinniped-stellersealion-female | 0.012 | 5.04 | 0.06048 | 59 | 0.0003 | 6 / grp 24 | T 5..13.5; Y 0.98..1.03 | - / 0 | 14 red; 1.5 L; fat 4 | flees |
| pinniped-elephantseal-female | 0.005 | 3.01 | 0.01505 | 15 | 0.00013 | 6 / grp 24 | T 10..20; Y 0.98..1.03 | - / 0 | 18 red; 2 L; fat 6 | flees |
| deserttortoise | 0.024 | 1.00 | 0.024 | 23 | 0.00015 | 3 / grp 6 | T 16.0..26.0; R 0..0.2; F 0..0.15; S 0..1.0; Y 0.957..2.08 | - / 1 | 1 red; -; fat 0 | flees |
| fencelizard | 0.12 | 1.07 | 0.1288 | 126 | 0.001 | 4 / grp 8 | T 5.0..19.0; R 0.05..0.8; F 0..0.6; S 0..1.0; Y 1..3.15 | - / 2 | -; -; fat 0 | flees |
| hornedlizard-coast | 0.04 | 1.00 | 0.04 | 39 | 0.0005 | 2 / grp 4 | T 12.0..20.0; R 0.05..0.5; F 0..0.35; S 0..0.8; Y 1.01..2.72 | - / 0 | -; -; fat 0 | flees |
| hornedlizard-desert | 0.04 | 1.00 | 0.04 | 39 | 0.0005 | 2 / grp 4 | T 8.0..26.0; R 0..0.25; F 0..0.1; S 0..0.8; Y 0.957..2.43 | - / 2 | -; -; fat 0 | flees |
| pondturtle | 0.06 | 2.00 | 0.12 | 117 | 0.0004 | 3 / grp 6 | T 8.0..20.0; R 0.2..1.0; F 0..1.0; S 0..1.0; Y 0.993..2.08 | - / 3 | 0.4 red; -; fat 0 | flees |
| rattlesnake-northernpacific | 0.04 | 1.00 | 0.04 | 39 | 0.0004 | 2 / grp 4 | T 6.0..18.0; R 0.08..0.7; F 0..0.55; S 0..1.0; Y 1..2.79 | - / 1 | 0.6 bush; -; fat 0 | attacks, 2.5 |
| rattlesnake-southernpacific | 0.04 | 1.00 | 0.04 | 39 | 0.0004 | 2 / grp 4 | T 13.0..22.0; R 0.05..0.5; F 0..0.45; S 0..1.0; Y 1..2.94 | - / 1 | 0.6 bush; -; fat 0 | attacks, 2.5 |
| rattlesnake-greatbasin | 0.04 | 1.00 | 0.04 | 39 | 0.0004 | 2 / grp 4 | T 3.0..14.0; R 0..0.4; F 0..0.35; S 0..1.0; Y 1.43..3.15 | - / 1 | 0.6 bush; -; fat 0 | attacks, 2.5 |
| rattlesnake-mojave | 0.04 | 1.00 | 0.04 | 39 | 0.0004 | 2 / grp 4 | T 14.0..24.0; R 0..0.2; F 0..0.15; S 0..1.0; Y 1.22..2.79 | - / 1 | 0.6 bush; -; fat 0 | attacks, 2.5 |
| rattlesnake-sidewinder | 0.04 | 1.00 | 0.04 | 39 | 0.0004 | 2 / grp 4 | T 16.0..26.0; R 0..0.15; F 0..0.1; S 0..1.0; Y 0.943..2.31 | - / 1 | 0.6 bush; -; fat 0 | attacks, 2.5 |
Notes for 2B: tries per file are at `entities/animal/*.json` (beaver:534, cottontail:445/513/579, cougar:731/775, fisher:533, groundsquirrel:457, marmot:450/514, marten:532, mountainbeaver:456, opossum:447, pika:421, pronghorn:509, riverotter:522, seaotter:539, skunk:488/554, snowshoehare:439, wolverine:539), `equid/horse-adult.json:623`, `equid/burro-adult.json:627`, `mammal/pinniped.json:1149/1212/1273/1334`, `reptile/*.json` (tortoise:380, fencelizard:342, hornedlizard:323/381, pondturtle:464, rattlesnake:405-637). Each of the 3 cottontail, 2 marmot, 2 skunk, 2 horned lizard and 5 rattlesnake variants carries the full tries; their climates overlap, so in an overlap zone the tries add. Horse tries are split over six coats (sum 0.0032 x herd 7); burro 0.0028 x herd 5. Pinniped rows are females (tries 0.005-0.03, herd 3-6) and need the sea edge; sea otters and pinnipeds, river otters, beavers and pond turtles are water-bound, so P is the water share of a chunk (small), and their per-km2 numbers above are ceilings for a chunk that is all water. Whales (gray, humpback, orca): worldgen tries 0, runtime only (`mammal/graywhale.json`: chance 0.0016, max 3, group 5; humpback 0.0012/3/5; orca female 0.001/6/8), at sea, drops 40-45 red meat, 24 fat, 16-18 bone (adult).

### 2C. Mod species (FotSA zips read from `Desktop/VS Mod Backups`; row limits from `ModFauna.cs:77-155`, applied `ModFauna.cs:181-220`; every other FotSA type is shut out `ModFauna.cs:194-199`)

FotSA's own tries are tiny and its patches switch vanilla's deer, fox and wolf off (`Caninae/.../patches/survival-entities-animal-mammal-{fox,wolf}-adult.json`, `Capreolinae/.../patches/survival-entities-animal-mammal-hooved-deer-adult.json`; `Wildlife.cs:62-68` leaves them off). Herd and caps below are from the zips' resolved `spawnconditions(ByType)`; `ModFauna.Apply` changes only climate, height and range, so these tries stand.

| species (module) | tries/chunk | herd mean | animals/chunk | animals/km2 ideal | runtime chance | max qty / group cap | our row (ModFauna.cs) | drops per adult | replaces vanilla |
|---|---|---|---|---|---|---|---|---|---|
| mule / black-tailed deer `odocoileushemionus` (Capreolinae) | 0.001 | 1 (uniform 1, var 0) | 0.001 | 1 | 0.0002 | default 20 / group `cervidae-odocoileini-*` 2 | -8..24 C, rain from 0.05, -100..3500 m (`:80-81`) | 12.5 red, fat 2.5, 1 pelt | vanilla whitetail (0.006 x 2.78 = 0.0167/chunk, 16/km2): 6x sparser |
| white-tailed deer `odocoileusvirginianus` | 0.001 | 4 (uniform 4 +-1) | 0.004 | 4 | 0.0002 | group 2 (same group as mule deer) | 2..13 C, rain 0.35+, 5 boxes (`:82-86`) | 13.5 red, fat 2.5, 1 pelt | |
| moose `alcesalces` | 0.001 | 1 | 0.001 | 1 | 0.0002 | group `cervidae-alceini-*` 1 | 600-2500 m, lat >= 45, lon >= -120 (`:87-88`) | 42 red (male), fat 8, 1 pelt | vanilla moose (0.003 x 2.0) |
| coyote `canis-latrans` (Caninae) | 0.001 | 1 | 0.001 | 1 | 0.00001 | 1 / group 2 | -5..30 C, forest <= 0.6 (`:90`) | 2 bush, fat 1, 1 pelt | none |
| gray wolf `canis-lupus` | 0.0005 | 1.5 | 0.00075 | 0.7 | 0.00001 | 1 / group 2 | max 12 C, lat >= 40, 200-2800 m (`:91-92`) | 3 bush, fat 1, 1 pelt | vanilla wolf (0.07 x 2.0 = 0.14/chunk): 190x sparser |
| red fox `vulpes-vulpes` | 0.001 | 1.5 | 0.0015 | 1.5 | 0.0002 | 1 / group 4 | max 22 C (`:93`) | 2 bush, fat 1, 1 pelt | vanilla fox (0.15/chunk): 100x sparser |
| kit fox `vulpes-macrotis` | 0.001 | 1.5 | 0.0015 | 1.5 | 0.0002 | 1 / group 4 | 10..25 C, rain <= 0.4, lat <= 43.5 (`:94-95`) | 0 bush, 0 fat, 1 pelt | |
| gray fox `urocyon-cinereoargenteus` | 0.001 | 1.5 | 0.0015 | 1.5 | 0.0001 | 1 / group 2 | lat <= 46.3 (`:96`) | 1 bush, fat 0-0.3, 1 pelt | |
| island fox `urocyon-littoralis` | 0.001 | 1.5 | 0.0015 | 1.5 | 0.0001 | 1 / group 2 | Channel Islands only (`:98-99`) | 1 bush, 1 pelt | |
| bobcat `lynxrufus` (Felinae + our patch `patches/felinae-bobcat.json`) | 0.001 | 1 | 0.001 | 1 | 0.0002 | group `felinae-*` 1 | -6..30 C, 2600 m (`:102-103`) | 2 bush (+-0.5), fat 1 (patch), 1 pelt | none |
| Canada lynx `lynxcanadensis` | 0.001 | 1 | 0.001 | 1 | 0.0002 | group `felinae-*` 1 | 1200-2800 m, lat >= 48 (`:104-105`) | 2 bush, 1 pelt | |
| sea turtles (4 rows, Chelonioidea) | 0.005 each | n/a | | | group `chelonioidea-*` 2 | | at sea (`:107-110`) | not read | |

Not read (not on disk): the Critters Pack rows (`ModFauna.cs:139-154`: gray/red/fox squirrels, chipmunks, deer mouse, swans, waxwing, crabs, snails, woodlice) and Hieronymus's ensatinas, newts, frogs, banded geckos (`:112-135`). Treat them as unknown density, small animals with trivial drops.


### 2D. Fish (vanilla types, `freshwater-adult.json:321`, `saltwater-adult.json:283`; edits `Wildlife.cs:88-103`)

| group | tries per type | herd | animals per all-water chunk, per type | types allowed here | notes |
|---|---|---|---|---|---|
| freshwater, lakes only (`water-still-7`) | 0.05 | 2.0 (verynarrow 2 +-3) | 0.1 | 14 real species (`allowedVariants`) including the three in the next row: alewife shad, black and white crappie, yellow perch, largemouth and smallmouth bass, common carp, blue and channel catfish, common walleye, northern pike | vanilla limits: salmon max 0 C, trout max 3 C, others 12-25 C; ours leave all except salmon/trout; runtime chance 0.0001, group cap 4 per type |
| coho salmon, brown trout, rainbow trout | **0.1 (doubled, `Wildlife.cs:95`)** | 2.0 | 0.2 | 3 | max 15 C, height 0.8-2, **plus our river water (`Wildlife.cs:98-100`)**, so these three are the only fish that spawn in rivers |
| saltwater (`saltwater-still-7`) | 0.02 | 2.0 | 0.04 | 5: pink salmon, Pacific perch, Alaska pollock, skipjack, yellowtail (pink salmon max 14 C) | 0.2 per all-ocean chunk for all five |

At 10 C all 14 freshwater types are valid: 11 x 0.1 + 3 x 0.2 = 1.7 fish per chunk if the whole chunk is lake (vanilla limits at 10 C allow 11 types: 1.1). Each type also draws a random density map (`randomMapCodePool` fish1-9, rejected below 128), which roughly halves coverage; P is the water fraction of the chunk. A fish drops 1 raw fish (`fishraw-*`); a fillet is 50 raw / 100 cooked satiety (`itemtypes/food/fishfillet.json:62-63`); fish-to-fillet yield was not read.

### 2E. Birds (own spawner, not chunk tries)

`BirdPopulation` (`src/Birds/Spawn/BirdPopulation.cs:51-80`) keeps a **budget of 24 birds within 96 m of each player** (`BirdsConfig.BirdsPerPlayer`, `Core/BirdsConfig.cs:18`; 96 m radius = 0.029 km2, i.e. about 830 birds/km2 around the player), plus **80 sky birds within 160 m** (`SkyBirdsPerPlayer`, `:58`). Birds are not saved with chunks. One multiplier scales both budgets and group sizes: `DensityMult` (`:20`, clamped 0-10). Drops are small: a mallard gives 0.9 +-0.2 `poultry-raw` and 7 +-2 feathers (`entities/bird/mallard.json:250-262`). Vanilla's only land bird is the chicken (0.1 tries x herd 4, shut out here) so the birds are an addition, not a replacement.

### 2F. Marine mammals

Pinnipeds are in 2B (female tries 0.03 / 0.02 / 0.012 / 0.005, herd 3.3 / 6 / 5 / 3, shore strip only, `Wildlife.cs:245-266`). Whales are runtime only (2B notes). Sea turtles only when FotSA Chelonioidea is installed (2C).


## 3. Density comparison: ours vs vanilla

### 3.1 Per species, ideal climate

Per valid chunk, every vanilla species is **identical** to vanilla (same tries, herd, caps), so the per-km2 column in 2A is both "ours" and "vanilla's own config" (hare-european 312/km2 is replaced here by jackrabbit 312/km2). The only per-valid-chunk differences are the jackrabbit (new) and the fish (x2 for salmon/trout, plus rivers). What changed is the **area** each species is valid in. Habitats valid (of 6), vanilla -> ours: elk 0 -> 3, bighorn 0 -> 2, mouflon 0 -> 2, goat angora/mountain 0 -> 1, white-tailed deer 2 -> 3, pig 1 -> 2, black bear 2 -> 1 (the 840 m height cap now bites), moose 0 -> 0 (stays shut by -4 C), brown bear 2 -> 1.
Our own species have no vanilla counterpart (vanilla = 0).

### 3.2 Size-class ceilings (every allowed species valid at once, P = 1; unreal as a habitat but shows who contributes what), animals per km2

| class | vanilla species allowed here (2A, = vanilla config) | our own species (2B) | what dominates ours |
|---|---|---|---|
| small (rabbit to fox) | 694 (jackrabbit 312, raccoon 235, fox 147) | **2093** | groundsquirrel 234, marmot 2 x 205, cottontail 3 x 147, pika 176, snowshoe 146, mountain beaver 73, skunks 2 x 52, opossum 52, fence lizard 126, rattlesnakes 5 x 39 (both genders), horned lizards 4 x 20 |
| medium (deer, pig, wolf) | 800 (bighorn 205, goats 326, wolf 137, pig 104) | 31 | cougar 8, pronghorn 24 |
| large (elk, bear, moose, horse) | 52 (elk 16, bears 30, moose 6) | 37 | horse 22, burro 14 |
| water-bound | - | 619 | beaver 98, river otter 59, pond turtle 117, seals 286, sea otter 59 |

### 3.3 By reference habitat (ideal, P = 1; animals / adults / cooked satiety / hides small,medium,large per km2)

Vanilla world = every vanilla spawner at its vanilla limits in that climate. Ours = the allowed vanilla species with our edits plus our own species (range boxes applied for ours, not needed for vanilla). Satiety counts every drop as cooked 1:1 (red 280, bush 120, poultry 200). Aquatic rows are per km2 of land-and-water-share-1, i.e. ceilings.

| habitat (T, rain, forest, shrub; height) | class | vanilla world: animals / adults / satiety k / hides S,M,L | ours, vanilla species | ours, own species | ours total: animals / adults / satiety k / hides S,M,L | ratio ours/vanilla animals |
|---|---|---|---|---|---|---|
| H1 Coast Range wet forest (10 C, 0.75, 0.8, 0.3, 300 m) | small | 235 / 172 / 41k / 172,0,0 | 235 / 172 / 41k / 172,0,0 | 230 / 225 / 55k / 195,0,0 | 466 / 397 / 96k / 368,0,0 | 1.98x |
|   | medium | 249 / 186 / 321k / 0,262,17 | 241 / 181 / 301k / 0,262,6 | 8 / 8 / 9k / 0,17,0 | 249 / 189 / 310k / 0,279,6 | 1.00x |
|   | large | 29 / 29 / 49k / 0,0,29 | 46 / 40 / 109k / 0,0,51 | 0 / 0 / 0k / 0,0,0 | 46 / 40 / 109k / 0,0,51 | 1.56x |
|   | aquatic | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 274 / 232 / 126k / 43,72,0 | 274 / 232 / 126k / 43,72,0 | vanilla none |
| | **land total** | **513 / 388 / 411k / 172,262,46** | | | **760 / 626 / 516k / 368,279,57** | **1.48x** |
| H2 Willamette valley grass/oak (12 C, 0.45, 0.15, 0.35, 80 m) | small | 459 / 326 / 148k / 217,0,0 | 147 / 108 / 26k / 108,0,0 | 703 / 598 / 104k / 242,0,0 | 850 / 706 / 129k / 349,0,0 | 1.85x |
|   | medium | 41 / 27 / 74k / 0,18,27 | 132 / 98 / 282k / 0,112,33 | 8 / 8 / 9k / 0,17,0 | 140 / 106 / 291k / 0,128,33 | 3.44x |
|   | large | 0 / 0 / 0k / 0,0,0 | 16 / 11 / 60k / 0,0,21 | 0 / 0 / 0k / 0,0,0 | 16 / 11 / 60k / 0,0,21 | vanilla none |
|   | aquatic | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 274 / 232 / 126k / 43,72,0 | 274 / 232 / 126k / 43,72,0 | vanilla none |
| | **land total** | **500 / 353 / 222k / 217,18,27** | | | **1006 / 823 / 481k / 349,128,54** | **2.01x** |
| H3 Sagebrush steppe (E. Oregon) (8 C, 0.2, 0.02, 0.5, 1300 m) | small | 0 / 0 / 0k / 0,0,0 | 312 / 219 / 123k / 109,0,0 | 866 / 700 / 280k / 418,0,0 | 1178 / 919 / 402k / 527,0,0 | vanilla none |
|   | medium | 62 / 41 / 140k / 0,68,0 | 407 / 259 / 909k / 0,213,161 | 32 / 21 / 49k / 0,36,0 | 438 / 281 / 958k / 0,249,161 | 7.03x |
|   | large | 0 / 0 / 0k / 0,0,0 | 16 / 11 / 60k / 0,0,21 | 22 / 12 / 60k / 0,0,24 | 38 / 23 / 120k / 0,0,45 | vanilla none |
|   | aquatic | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 215 / 189 / 113k / 0,72,0 | 215 / 189 / 113k / 0,72,0 | vanilla none |
| | **land total** | **62 / 41 / 140k / 0,68,0** | | | **1655 / 1222 / 1480k / 527,249,206** | **26.54x** |
| H4 Mojave desert (20 C, 0.05, 0, 0.2, 700 m) | small | 0 / 0 / 0k / 0,0,0 | 312 / 219 / 123k / 109,0,0 | 379 / 361 / 61k / 103,0,0 | 691 / 580 / 183k / 212,0,0 | vanilla none |
|   | medium | 299 / 173 / 618k / 0,73,156 | 205 / 127 / 462k / 0,0,152 | 0 / 0 / 0k / 0,0,0 | 205 / 127 / 462k / 0,0,152 | 0.69x |
|   | large | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 14 / 8 / 24k / 0,8,8 | 14 / 8 / 24k / 0,8,8 | vanilla none |
|   | aquatic | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | vanilla none |
| | **land total** | **299 / 173 / 618k / 0,73,156** | | | **910 / 715 / 670k / 212,8,160** | **3.04x** |
| H5 Sierra mixed conifer (8 C, 0.55, 0.7, 0.3, 1700 m) | small | 694 / 499 / 190k / 389,0,0 | 382 / 280 / 67k / 280,0,0 | 358 / 339 / 102k / 242,3,0 | 740 / 619 / 170k / 521,3,0 | 1.07x |
|   | medium | 153 / 111 / 123k / 0,151,18 | 153 / 111 / 123k / 0,151,18 | 8 / 8 / 9k / 0,17,0 | 162 / 120 / 132k / 0,167,18 | 1.05x |
|   | large | 29 / 29 / 49k / 0,0,29 | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 0.00x |
|   | aquatic | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 156 / 115 / 113k / 43,72,0 | 156 / 115 / 113k / 43,72,0 | vanilla none |
| | **land total** | **877 / 639 / 362k / 389,151,48** | | | **902 / 739 / 302k / 521,170,18** | **1.03x** |
| H6 Subalpine Cascades (2 C, 0.6, 0.15, 0.3, 2000 m) | small | 459 / 326 / 148k / 217,0,0 | 147 / 108 / 26k / 108,0,0 | 873 / 595 / 283k / 353,0,0 | 1020 / 703 / 309k / 460,0,0 | 2.22x |
|   | medium | 388 / 256 / 960k / 0,280,89 | 152 / 100 / 340k / 0,152,18 | 8 / 8 / 9k / 0,17,0 | 160 / 108 / 348k / 0,169,18 | 0.41x |
|   | large | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | vanilla none |
|   | aquatic | 0 / 0 / 0k / 0,0,0 | 0 / 0 / 0k / 0,0,0 | 156 / 115 / 113k / 43,72,0 | 156 / 115 / 113k / 43,72,0 | vanilla none |
| | **land total** | **847 / 582 / 1109k / 217,280,89** | | | **1180 / 811 / 657k / 460,169,18** | **1.39x** |
Summary of the land totals (ours / vanilla, ideal):

| habitat | animals | adults | herds (encounters) | satiety |
|---|---|---|---|---|
| H1 Coast Range wet forest | 1.48x (760 / 513) | 1.62x | 1.80x (466 / 259) | 1.25x |
| H2 Willamette grass/oak | 2.01x (1006 / 500) | 2.33x | 2.84x (638 / 225) | 2.17x |
| H3 sagebrush steppe | 26.5x (1655 / 62) | 29.8x | 37.6x (846 / 22) | 10.6x |
| H4 Mojave | 3.0x (910 / 299) | 4.1x | 8.9x (554 / 63) | 1.08x |
| H5 Sierra mixed conifer | 1.03x (902 / 877) | 1.16x | 1.33x (571 / 429) | 0.83x |
| H6 subalpine Cascades | 1.39x (1180 / 847) | 1.39x | 1.40x (488 / 350) | 0.59x |

Vanilla is nearly empty in cold steppe and desert (it has no wildlife that fits that climate), so the ratio there is large by construction; our own species and the re-banded sheep/goats/jackrabbit fill those habitats. The densities also **invert the habitat gradient**: ideal land density is 1655/km2 on sagebrush steppe and 910 in the Mojave against 760 in the Coast Range wet forest and 902 in Sierra mixed conifer.

### 3.4 Runtime cap potential (animals the runtime spawner can stand up around a player: sum over species groups of min(group cap, sum of per-code caps) x herd)

| habitat | vanilla world | ours, vanilla species | ours, own species | ours total / vanilla |
|---|---|---|---|---|
| H1 wet forest | 50 | 50 | 18 | 1.4x |
| H2 grass/oak | 32 | 45 | 48 | 2.9x |
| H3 sagebrush | 11 | 48 | 151 | 18x |
| H4 Mojave | 59 | 19 | 49 | 1.2x |
| H5 Sierra conifer | 51 | 40 | 24 | 1.3x |
| H6 subalpine | 37 | 19 | 57 | 2.1x |

Ours add their own caps on top (each own species has its own code cap of 2-6 leaders per code, groups 4-18, `maxQuantityByGroup`); vanilla's group caps are 4-12. The caps are loaded-entity counts, so the number actually on screen depends on view distance; the per-player 7 x 7 chunk window limits where runtime spawns happen, not how many animals the worldgen herds put there.


## 4. Gameplay value

Per species, at ideal density (P = 1), adults only (babies drop nothing or a little; vanilla baby drops are 0-2 meat), cooked satiety = meat x (red 280 / bush 120 / poultry 200). "vanilla config" is the same species under vanilla's own tries; "-" means vanilla has no such animal.

| prefix | adults/km2 ideal (ours) | adults/km2 (vanilla config) | cooked satiety per adult | satiety/km2 ours (k) | satiety/km2 vanilla config (k) | hides/km2 ours S/M/L | fat/km2 ours |
|---|---|---|---|---|---|---|---|
| bear-black | 15 | 15 | 1440 | 21 | 21 | 0/0/15 | 29 |
| bear-brown | 15 | 15 | 1920 | 28 | 28 | 0/0/15 | 44 |
| fox-red | 108 | 108 | 240 | 26 | 26 | 108/0/0 | 27 |
| raccoon-common | 172 | 172 | 240 | 41 | 41 | 172/0/0 | 43 |
| wolf-eurasian | 101 | 101 | 840 | 84 | 84 | 0/151/0 | 126 |
| deer-whitetail | 11 | 11 | 3640 | 39 | 39 | 0/0/18 | 21 |
| deer-elk | 11 | 11 | 5600 | 60 | 60 | 0/0/21 | 21 |
| goat-angora | 89 | 89 | 3360 | 300 | 300 | 0/152/0 | 152 |
| goat-mountain | 89 | 89 | 3360 | 300 | 300 | 0/152/0 | 152 |
| goat-valais | 36 | 36 | 3360 | 120 | 120 | 0/61/0 | 61 |
| deer-moose | 5 | 5 | 3640 | 17 | 17 | 0/0/8 | 9 |
| pig-eurasian | 80 | 80 | 2520 | 202 | 202 | 0/120/0 | 160 |
| sheep-bighorn | 127 | 127 | 3640 | 462 | 462 | 0/0/152 | 127 |
| sheep-mouflon | 7 | 7 | 3640 | 26 | 26 | 0/0/9 | 7 |
| hare-jackblack | 219 | - | 560 | 123 | - | 109/0/0 | 0 |
| beaver | 72 | - | 1400 | 100 | - | 0/72/0 | 107 |
| cottontail-brush | 131 | - | 280 | 37 | - | 52/0/0 | 0 |
| cottontail-desert | 131 | - | 280 | 37 | - | 52/0/0 | 0 |
| cottontail-mountain | 131 | - | 280 | 37 | - | 52/0/0 | 0 |
| cougar | 8 | - | 1080 | 9 | - | 0/17/0 | 12 |
| fisher | 12 | - | 180 | 2 | - | 12/0/0 | 2 |
| groundsquirrel | 151 | - | 224 | 34 | - | 38/0/0 | 0 |
| marmot-hoary | 132 | - | 840 | 111 | - | 132/0/0 | 53 |
| marmot-yellowbellied | 132 | - | 840 | 111 | - | 132/0/0 | 53 |
| marten | 20 | - | 60 | 1 | - | 20/0/0 | 2 |
| mountainbeaver | 73 | - | 336 | 25 | - | 44/0/0 | 0 |
| opossum | 51 | - | 240 | 12 | - | 51/0/0 | 20 |
| pika | 129 | - | 140 | 18 | - | 0/0/0 | 0 |
| pronghorn | 13 | - | 3080 | 40 | - | 0/20/0 | 10 |
| riverotter | 43 | - | 300 | 13 | - | 43/0/0 | 17 |
| seaotter | 38 | - | 480 | 18 | - | 0/38/0 | 38 |
| skunk-striped | 50 | - | 180 | 9 | - | 50/0/0 | 13 |
| skunk-spotted | 50 | - | 180 | 9 | - | 50/0/0 | 13 |
| snowshoehare-summer | 131 | - | 420 | 55 | - | 65/0/0 | 0 |
| wolverine | 3 | - | 480 | 1 | - | 0/3/0 | 1 |
| horse-bay | 4 | - | 5040 | 21 | - | 0/0/8 | 8 |
| horse-chestnut | 3 | - | 5040 | 15 | - | 0/0/6 | 6 |
| horse-black | 1 | - | 5040 | 4 | - | 0/0/2 | 2 |
| horse-grey | 1 | - | 5040 | 4 | - | 0/0/2 | 2 |
| horse-dun | 3 | - | 5040 | 13 | - | 0/0/5 | 5 |
| horse-palomino | 0 | - | 5040 | 2 | - | 0/0/1 | 1 |
| burro-grey | 5 | - | 3080 | 16 | - | 0/5/5 | 8 |
| burro-brown | 3 | - | 3080 | 8 | - | 0/3/3 | 4 |
| pinniped-harborseal-female | 43 | - | 1960 | 83 | - | 0/43/0 | 85 |
| pinniped-californiasealion-female | 39 | - | 2240 | 88 | - | 0/59/0 | 78 |
| pinniped-stellersealion-female | 21 | - | 3920 | 83 | - | 0/0/32 | 85 |
| pinniped-elephantseal-female | 7 | - | 5040 | 35 | - | 0/0/14 | 41 |
| deserttortoise | 23 | - | 280 | 7 | - | 0/0/0 | 0 |
| fencelizard | 126 | - | 0 | 0 | - | 0/0/0 | 0 |
| hornedlizard-coast | 39 | - | 0 | 0 | - | 0/0/0 | 0 |
| hornedlizard-desert | 39 | - | 0 | 0 | - | 0/0/0 | 0 |
| pondturtle | 117 | - | 112 | 13 | - | 0/0/0 | 0 |
| rattlesnake-northernpacific | 39 | - | 72 | 3 | - | 0/0/0 | 0 |
| rattlesnake-southernpacific | 39 | - | 72 | 3 | - | 0/0/0 | 0 |
| rattlesnake-greatbasin | 39 | - | 72 | 3 | - | 0/0/0 | 0 |
| rattlesnake-mojave | 39 | - | 72 | 3 | - | 0/0/0 | 0 |
| rattlesnake-sidewinder | 39 | - | 72 | 3 | - | 0/0/0 | 0 |
Value per animal (satiety / hides), the useful ranking: bighorn 3,640 (1.2 large), elk 5,600 (2 large), mountain goat 3,360 (1.7 medium), pig 2,520 (1.5 medium), deer 3,640 (1.7 large), horse 5,040 (2 large), pronghorn 3,080, seal/sea lion 2,000-5,000, black bear 1,440 + 1 large hide, wolf 840 + 1.5 medium, marmot 840 + 1 small hide, jackrabbit 560, cottontail 280, raccoon/fox 240, skunk 180, pika 140, lizards 0 (no drops), rattlesnake 72. The small own species are worth very little per animal: the whole small-animal surplus of ours over vanilla is hides of 1 small (about 0.25-1) and 100-800 satiety each.

Totals by habitat (from 3.3): wet forest H1 satiety 516k vs vanilla 411k (1.25x), hides S/M/L 368/279/57 vs 172/262/46; grass/oak H2 481k vs 222k (2.17x), 349/128/54 vs 217/18/27; sagebrush H3 1480k vs 140k (10.6x); Mojave H4 670k vs 618k; Sierra conifer H5 302k vs 362k (0.83x); subalpine H6 657k vs 1109k (0.59x). In the wet and open-valley habitats the surplus satiety is mostly sheep/goat/pig/elk (medium and large, 70 to 90 percent of satiety), not the small animals; the small surplus is mostly hides. Fat follows hides of the larger species (sheep 1, goat 1.7, deer 2, pig 2, bear 2-3).

## 5. Findings: what inflates our numbers against vanilla

Ordered by effect on the totals in 3.3 and 3.4. None of these is a bug; they are design choices whose sum is large.

1. **Our own species stack on top of vanilla's set instead of replacing it.** 36 own spawning rows (plus 3 whale types, runtime only) carry 0.003-0.12 tries each (`entities/animal/*.json`, lines listed in 2B). Ceiling small-animal density is 2093/km2 for ours against 694 for the vanilla species allowed (3.2); in the valley H2 the own small animals are 703 of 850 small animals. Biggest single contributors: ground squirrel (0.08 x 3.0, `groundsquirrel-adult.json:457`), both marmots (0.07 x 3.0 each, `marmot-adult.json:450/514`), pika (0.09 x 2.0, `pika-adult.json:421`), all three cottontails and the snowshoe hare (0.12 x 1.25 each, `cottontail-adult.json:445/513/579`, `snowshoehare-adult.json:439`).
2. **Dry and open habitats are seeded by re-banding rather than by vanilla's biomes.** `Wildlife.cs:36-43,106-111` moves bighorn to T -12..27, rain 0-0.55, forest <= 0.4, from 300 m; angora goat 400-2000 m; mountain goat from 1500 m; the new jackrabbit (`Wildlife.cs:224-243`, 0.14 tries x 2.28, valid T 5-30, rain <= 0.4, forest <= 0.3, any height). Vanilla's bighorn (0.07 x 3.0) and goats (0.05 x 2.78) were rare because their height band (relative 1.4-1.99) and climate matched only high cold ground; here the same tries run over every dry hill. Result: sagebrush H3 ideal 1655/km2 vs vanilla 62; sheep and goats alone are 407 of the 438 medium animals there.
3. **Elk and black-tailed deer widened over the whole lowland.** Elk (`Wildlife.cs:71-73`): T 2-19, forest 0-1, shrub <= 1, height 0.9-2 (vanilla -14..-2 C, relative 1.2-1.8: a tiny alpine strip). Deer (`:75-79`): max 22 C and max height 3,000 m real (vanilla 15 C, relative 1.4). Both keep vanilla's 0.006 x 2.78 per chunk and **both are valid in the same chunks**, so in a valley chunk two deer-class herds can be valid at once. That is not more than vanilla's comparable chunk (H2: whitetail, marsh and pampas deer; H1: fallow), because we shut the other deer types out; the inflation is that elk, which in vanilla lives in almost no chunk, now lives in H1, H2 and H3. Elk drops 20 red meat + 2 large hides + 2 fat (the largest vanilla land drop in the allowed set; a horse gives 18).
4. **Pig, black bear and the other edited species grow their valid area.** Pig `Wildlife.cs:85-87`: T to 24, rain from 0.2, forest-or-shrub 0.3 (vanilla 20 C, rain 0.4, 0.4): 0.044 tries x 2.4 = 104/km2 where valid; a pig that attacks (damage 5) with 9 meat. Black bear `:83-84`: T to 22, forest 0.3 (vanilla 0.5); tries 0.014 per bear type because **both genders** carry the tries (`bear-adult.json:604`).
5. **Both genders spawn for raccoon, bear, our cougar and all our reptiles.** Raccoon tries 0.06 per gender = 0.12/chunk, 235/km2 ideal (`raccoon-adult.json:263`); lizards and snakes `*-adult-*` rows double (`fencelizard-adult.json:342`, `rattlesnake-adult.json:405-637`).
6. **Variants of one species stack in the overlap zones.** Cottontail brush/desert/mountain (climates overlap at 8-16 C, rain 0.3-0.55) put 0.36 tries/chunk; marmot hoary + yellow-bellied 0.14; striped + spotted skunk 0.1; five rattlesnakes 0.2 (both genders). Each variant is a separate entity code with its own cap.
7. **`OurPlantsAsSpawnCells` raises P for vanilla species** (`Wildlife.cs:181-217`, families at `:210-217`). Vanilla's `insideBlockCodes` list only game-domain `flower-*`, `fern-*`, `tallgrass-*`, `leaves-*`; the surface+1 block in our world is almost always one of our plants, so without this a creature rarely finds a cell. With it, deer, goat, sheep, pig, bear gain `wildflower-*`, `groundcover-*`, `oxalis`, `pickleweed`, `fern-*`; hare/fox/wolf/raccoon/bear gain our `grass-*` and `beargrass`; pig, sheep (and other lists with `leaves-*`) can spawn inside our leaf and `leavesbranchy` blocks. The direction is up (P toward 1); the size cannot be read from files. It is the most likely reason our measured numbers could exceed the ideal ratios above.
8. **Fish: doubled tries and river water for salmon and trout.** `Wildlife.cs:95` doubles tries (0.05 to 0.1, three species), `:98-100` adds `riverwater-*` to both worldgen and runtime cells. Rivers are most of our water (the comment at `:93-94` says so); 3 species x 0.2 = 0.6 fish per full-river chunk where vanilla would give 0. A 10x trial gave over 400 of each on Fern Ridge Lake (`docs/GAMEPLAY.md`, "River fish").
9. **Runtime caps stack per code.** Our species use runtime chances of 0.0002-0.005 (cottontail and snowshoe 0.005, ground squirrel 0.0006, marmot 0.0005, jackrabbit 0.007 copied from the hare) against 0.0001-0.0009 for most vanilla types (hare 0.007 and goat 0.005 are the vanilla exceptions), with maxQuantity 2-6 and group 4-18; this is the 18x in H3 and 2.9x in H2 of 3.4. The goat chance 0.005 (vanilla `goat-adult.json`) is itself high: one refill attempt every 100 s while under a cap of 2 per code.
10. **Temperature bands now overlap where vanilla staggers them.** After our edits whitetail (-5..22), elk (2..19), fox (-15..22), black bear (-5..22), pig (0..24), raccoon (-4..24) and bighorn (-12..27) are all valid across 2-19 C, while vanilla's elk (-14..-2), bighorn (<= 17), pig (<= 20) and bear (<= 20) cover narrower and colder bands. `NotFromHere` (`Wildlife.cs:159-173`) is the one place that reduces stacking: it removes fallow, marsh, pampas, taruca and other deer, every hare but the jackrabbit, hyena, gazelle, chicken and the exotic goats, sheep, pigs and bears.
11. **Not an inflator but relevant:** with FotSA Capreolinae/Caninae installed the picture reverses for deer, fox and wolf: their tries are 0.0005-0.001 (6x to 190x below vanilla), so a FotSA world has far fewer of those. Vanilla heights that we did not re-band (bear 1.6, pig 1.3, moose 1.5) are compressed at 1:1 and cut those species off above 420-840 m.

## 6. Suggested factors

Goal: encounter density about 2x vanilla for the same habitat, one factor for every species, density following habitat (rich riparian and wet forest, sparse desert and alpine), animal resources a bit generous.

**What the static numbers say.** In the temperate habitats that vanilla can be compared to, ideal ours/vanilla is already 1.2-2.3x (adults: H1 1.62, H2 2.33, H5 1.16, geometric mean 1.6; encounters/herds 1.3-2.8x, geometric mean 1.9). So with P equal, a factor near **1.0 to 1.3** would be needed for 2x in those habitats; the overpopulation seen in game therefore comes from (a) the dry/open and subalpine habitats where we are 3x to 30x vanilla (3.3), (b) stacking of many small own species and the runtime caps (3.4), and (c) a P of ours that is above vanilla's (item 7), which only the counts can tell. **A single uniform multiplier cannot fix a gradient that is upside down**: a global 0.5 would still leave steppe at 13x vanilla and cut the wet forest to 0.8x of vanilla.

**Recommended in two steps.**

1. **Habitat shape first (guild weights g, applied to worldgen tries and runtime chance, caps left alone):**
   * g = 1.0 for the rich guild: beaver, mountain beaver, river otter, pond turtle, raccoon, opossum, deer, elk, moose, black and brown bear, pig, marten, fisher, wolverine, snowshoe hare, salmon/trout and the other fish, birds.
   * g = 1.0 for the mixed guild: fox, wolf, cougar, skunks, brush cottontail, bobcat/coyote mods, pinnipeds, whales.
   * **g = 0.35 for the dry/open guild**: jackrabbit, bighorn, mouflon, angora/valais/mountain goat, pronghorn, marmots, pika, ground squirrel, desert and mountain cottontail, fence/horned lizards, rattlesnakes, tortoise, horse and burro (the last two are tiny anyway: 0.0032 and 0.0028 x herd).
   With g = 0.35 the ideal adult ratios become H1 1.62, H2 1.74, H3 12.3, H4 1.63, H5 1.16, H6 0.69 (from 1.62, 2.33, 29.8, 4.1, 1.16, 1.39), and ideal land density is 760 / 739 / 663 / 353 / 902 / 559 per km2 for H1..H6: still too high on steppe in relative terms (vanilla has almost nothing there, so the ratio cannot go to 2x without removing species), but wet forest and valley are now the richest and the desert the sparsest.
2. **Global factor F on every species, calibrated by the in-game count:** F = 2 x V_real / O_real, with V_real the count of animals per km2 a vanilla game gives in the matching habitat and O_real our measured count. Static estimate with P equal: **F = 1.2 to 1.35** (target 2 / 1.5-1.65). If the counts show our realized density already exceeds ideal-ratio expectations (item 7), F falls below 1 in proportion.

Per species the suggested multiplier is therefore m = F x g, applied to `TriesPerChunk` and `runtime.chance` of every row (all vanilla-allowed, own and mod species alike); caps `maxQuantity` and `maxQuantityByGroup` scale with F rounded up if the runtime floor should rise too. Concrete values at F = 1.0 (static, P equal): all rich and mixed species m = 1.0, the dry/open guild m = 0.35; at F = 1.3: 1.3 and 0.45. Examples (tries now -> suggested at F = 1.0): groundsquirrel 0.08 -> 0.028, marmots 0.07 -> 0.0245, pika 0.09 -> 0.0315, desert and mountain cottontail 0.12 -> 0.042, jackrabbit 0.14 -> 0.049, bighorn 0.07 -> 0.0245, angora and mountain goat 0.05 -> 0.0175, valais 0.02 -> 0.007, pronghorn 0.004 -> 0.0014, lizards 0.06/0.02 -> 0.021/0.007, rattlesnakes 0.02 -> 0.007; unchanged: brush cottontail 0.12, snowshoe 0.12, raccoon 0.06, fox 0.075, wolf 0.07, deer/elk 0.006, pig 0.04, beaver 0.05, skunks 0.05, opossum 0.05, mountain beaver 0.05.
Where to put it: one loop at the end of `Wildlife.Apply` (`Wildlife.cs:116-122`, after `OwnFauna.Apply`, `NotFromHere` and `OurPlantsAsSpawnCells`) over `api.World.EntityTypes` scaling `sc.Worldgen.TriesPerChunk.avg` and `sc.Runtime.Chance` by guild; fish tries `Wildlife.cs:95` would read 0.05 x F x ... (the doubling can then be dropped once the river codes carry the effect) and `BirdsConfig.DensityMult` (`BirdsConfig.cs:20`) covers the birds.

Because the dry guild also has the cheapest drops per animal (marmot 3 red, cottontail 1, pika 0.5), cutting it costs little satiety. In the rich habitats the satiety stays at or above vanilla (H1 516k vs 411k, H2 481k vs 222k) so "fairly balanced and a bit generous" holds there; the places that lose satiety against vanilla are the alpine H6 (0.59x) and Sierra conifer (0.83x), where the vanilla goats (ibex, markhor, takin, 3 x 135/km2) are shut out; raise `goat-mountain` tries (0.05) there if alpine meat should stay at vanilla level.

## 7. Open points / not verified

* P(success) per try, both for vanilla species and ours, and the real forest/shrub/rain/temperature maps of the three states: unknown from files; the reference habitats are my estimates.
* The metres-to-relative-height scale (1394 m per unit assumed) and the compressed vertical mode (`WorldParams.Vertical`/`CompressAboveM`).
* Reptile collection and Critters Pack tries, caps and drops: mods not on disk.
* Whether `ServerConfig.SpawnCapPlayerScaling` 0.5 applies (single player: no effect).
* Companion spawn counts for our own species are as listed in each entity file; babies' drops were ignored.
* Decompiled from the installed game files (version string not read); behaviour matches the Vintage Story 1.20/1.21-era spawner (`EntitySpawnerResult` / `SpawnState`), but I did not check it against the wiki. The wiki/docs were not consulted for the cap semantics: the decompile is the source.
* Scratch scripts (`dens_static/*.py`) live in the session scratchpad, not in the repo.
