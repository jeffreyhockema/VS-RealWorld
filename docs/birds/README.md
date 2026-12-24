# Birds (Real World Asset Pack)

Real, physical wild birds: they perch in trees, hop about on the ground, swim, soar, sing at dawn, flush when you get too close,
flock in winter and roost at night. Every species is modelled on reference photos and behaves like the real bird. They were the
standalone Birds mod (VS Birds, now retired); since 2026-12-11 they are part of Real World Asset Pack.

- **In every world.** In a Real World world the birds are the real West Coast's; since 2026-12-20 they also live in ordinary worlds
  (vanilla's, or any other world generator's), with or without Real World installed, beside the world's own animals. An ordinary
  world has no latitudes, so a species goes by climate, forest, water and height there: today's temperature as everywhere, plus
  the year's mean (`Habitat.Home`), which keeps a meadow bird out of an arctic summer and a jungle (the real latitude bands do that
  in a Real World world); heights are what the world's own heights stand for in metres (`Land.Metres`). With the **Biomes** mod
  installed, an ordinary world's birds also keep to its realms (below).
- **Their habitat comes from the real data.** A species' range is set by temperature, rainfall, forest cover, water, altitude,
  season and time of day (`realworldassets/src/Birds/World/Habitat.cs`). In a Real World world those are the real ones: temperature and
  rainfall from PRISM, and forest cover from the vegetation classes (Real World fills vanilla's forest map from each class's tree
  density, `VegetationPlacement`), so juncos stay in the woods and meadowlarks on the steppe.
  A range edge the climate does not draw is an optional real latitude band (`habitat.lat`, 2026-12-12): the black-capped
  chickadee stops at the California border. California's heat and deserts (2026-12-12): Anna's hummingbird, the turkey
  vulture, red-tailed hawk, great horned owl and western meadowlark take temperatures to 36-42 C and drier ground.
- **All voices are their own.** 83 of the 112 species sing and call; the other 29 have no recording yet and are silent
  (docs/birds/SOUNDS.md). The clips are cut from openly licensed recordings (CC BY-SA,
  CC BY or CC0, credited in realworldassets/CREDITS-BIRD-SOUNDS.md). The standalone mod's optional AmbientsBird songs are gone.
- **Heartwood: Wingspan (optional):** every species is registered with Wingspan's field guide and journal (data only,
  `realworldassets/assets/wingspan/`, `patches/bird-wingspan.json`).
- **Modern Arsenal (optional):** gunshots and explosions flush every bird in earshot, nearest first.
- **Biomes (optional, ordinary worlds only):** Biomes cuts an ordinary world into realms and keeps each animal to the realms
  named in its entity type's `attributes.biorealm`. Our animals and birds all carry it, from one table, `tools/assets/biorealms.json`
  (the range before 1492; introduced birds have their home range; the animals are written by `tools/assets/biorealms.py`, the birds by
  `tools/birds/datagen/gen-species.js`). Our birds are placed by `BirdPopulation` and `SkyTraffic`, not by the vanilla spawner Biomes
  hooks, so `Birds/World/BiomesGate.cs` asks Biomes (by reflection, nothing of its assembly is referenced; the realm bits of a map chunk,
  cached) before a species is drawn at a spot; anything missing allows the bird. Real World switches Biomes off, so it is not asked there.
- **The standalone Birds mod** (mod id `birds`) has the same species: when it is installed too, Real World Asset Pack's birds stay
  off and the log says so.

## Species

112 species. The first 20 are the Oregon set, common in all three states; 27 more came with Washington and California
(2026-12-12, docs/CONTENT-WA-CA.md P1): 13 re-skins of the existing rigs and 14 species on seven new rigs. 33 more came on
2026-12-14 from the habitat gap check (docs/birds/research/roster-gaps-2026-12-14.md, Tiers 1 and 2), with three new rigs,
and 23 more on 2026-12-15 (Tier 3: coast, shore, sagebrush, chaparral and desert gaps) on the existing rigs. Nine more
on 2026-12-21, asked for by players: Cooper's Hawk, Ruddy Duck, Green Heron, Ruffed Grouse, California Condor, White-faced Ibis,
White-tailed Ptarmigan (white in winter), Tufted Puffin (dull in winter) and Burrowing Owl, all on existing rigs.

| Small songbirds | Corvids and others | Water, raptors, night |
|---|---|---|
| American Robin, Varied Thrush, Swainson's Thrush, Spotted Towhee, Dark-eyed Junco, Black-capped Chickadee, Ruby-crowned Kinglet, Red-winged Blackbird, Western Meadowlark | Steller's Jay, Canada Jay, American Crow, Northern Flicker, Anna's Hummingbird | Mallard, Great Blue Heron, Red-tailed Hawk, Turkey Vulture, Great Horned Owl, Northern Saw-whet Owl |
| Song Sparrow, Chestnut-backed Chickadee, House Finch, Brewer's Blackbird, European Starling, California Towhee, Bushtit | California Scrub-Jay, Yellow-billed Magpie, Common Raven, Acorn Woodpecker | Bald Eagle, Canada Goose |

New rigs and their species:

| Rig | Species | |
|---|---|---|
| `gull` | Glaucous-winged Gull (WA, winters to central CA), Western Gull (coast), California Gull (inland lakes, coast in winter) | walks, swims, flap-glides and soars |
| `swallow` | Barn Swallow, Cliff Swallow | summer only; long low circling flights (`soar` behaviour), perch on fences and snags |
| `dove` | Mourning Dove, Eurasian Collared-Dove | walk with a head bob, whirring take-off |
| `quail` | California Quail, Gambel's Quail (low desert), Mountain Quail, Wild Turkey | coveys that walk and run, flush low into cover; topknot plumes, the turkey's wattle, snood and beard |
| `roadrunner` | Greater Roadrunner | runs (3 m/s), rarely flies |
| `pelican` | Brown Pelican (CA coast, north to WA in summer and autumn) | swims, flap-glides low; no voice (adults are silent) |
| `kestrel` | American Kestrel | perches on posts and snags, soars and pounces |

2026-12-14 additions (Tier 1 and 2 of the roster gap check):

| Group | Species |
|---|---|
| Songbirds (passerine) | White-crowned and Golden-crowned Sparrow, Cedar Waxwing, Western Bluebird, American Goldfinch (dull winter form by month), Western Tanager, Northern Mockingbird, Black Phoebe, American Dipper |
| Re-skins | Osprey (raptor), Black-billed Magpie and Clark's Nutcracker (corvid), Pileated Woodpecker, Sandhill Crane and Great Egret (heron), Barn Owl, Rufous Hummingbird, Ring-necked Pheasant (quail; persisting introduced bird) |
| Waterfowl (duck) | Northern Pintail, Wood Duck, American Wigeon, Green-winged Teal, Snow Goose (white and blue forms), Tundra Swan, American Coot |
| `shorebird` (new) | Killdeer, Black Oystercatcher: run, stop and probe; the bill, leg and bill curve come from the species, ready for sandpipers, avocet, stilt and godwit |
| `cormorant` (new) | Double-crested and Brandt's Cormorant (wing-drying pose as their preen), Pied-billed and Western Grebe, Common Loon |
| `kingfisher` (new) | Belted Kingfisher |

2026-12-15 additions (no new rigs; females of the grouse and chukar use per-form `proportions`):

| Rig | Species |
|---|---|
| `gull` | Heermann's Gull, Caspian Tern |
| `cormorant` | Common Murre, Pigeon Guillemot |
| `shorebird` | American Avocet, Black-necked Stilt, Sanderling, Western Sandpiper, Marbled Godwit |
| `raptor`, `kestrel` | Northern Harrier, White-tailed Kite |
| `passerine` | Red-breasted Nuthatch, Pacific Wren, Oak Titmouse, Wrentit, California Thrasher, Cactus Wren, Phainopepla, Horned Lark, Mountain Bluebird |
| `quail` | Chukar, Sooty Grouse, Greater Sage-Grouse |

2026-12-21 additions (docs/reviews/graphics/birds-a-f2.md, birds-b-f2.md): Cooper's Hawk (`raptor`), Ruddy Duck (`duck`), Green Heron and
White-faced Ibis (`heron`), Ruffed Grouse and White-tailed Ptarmigan (`quail`), California Condor (`vulture`), Tufted Puffin (`cormorant`),
Burrowing Owl (`owl`).

Forms that differ in size or build (pheasant, turkey and grouse hens, quail females) carry their own `proportions` and
`sizeScale` (tools/birds/modelgen/README.md, `forms`); gen-species then writes a per-form shape with
`client.shapeByType { "*-<form>": ... }`.

New behaviours (tuning keys, `Species/SpeciesDef.cs`):
- `dive`: a hunting dive. The bird hovers over open water (or open ground) found from the rain map, drops onto it with
  `strike`, splashes (vanilla splash sound and spray) or pounces, then flies back to a perch. Belted kingfisher and osprey
  (water; the osprey also drops into a hunting hover from soaring, `fromSoar`), American kestrel (ground). A bird without a
  `hover` animation flaps at its full rate while hovering.
- `swimDive`: a swimmer tips forward and swims under water for a few seconds to most of a minute, coming up elsewhere; a flushed
  swimmer may dive instead of flying (`escape`). Grebes, loon, cormorants, coot.
- A form's `months` weights its share by month: seasonal plumage (goldfinch, loon, pied-billed grebe).

Range edges the climate cannot draw use the `habitat.lat` band, e.g. the California scrub-jay [32, 47.8], the yellow-billed
magpie [34.4, 40.8] (Central Valley and coastal valleys), Gambel's quail [32, 36.8], the roadrunner [32, 39.8], the
chestnut-backed chickadee south to 36.5, the glaucous-winged gull south to 38 (it only winters further south, and the band cannot follow the seasons); the coastal species (western gull, brown
pelican) stay at the shore with `elevation` [-100, 15-60] and need water.

`habitat.elevation` is the real height of the ground above the sea, in metres ([min, max], negative below it), fading out over
150 m past the band (`Habitat.Score`). Over water the height is the water's surface. It was `altitude`, a fraction of the
world's height above the sea, until 2026-12-12: tuned as if for a short world, so in a 1:1 world each band reached 20 times
higher than meant and the soft edge was 450 m. Most species run from -100 (Death Valley's floor, the Delta's islands) to
their real upper limit in the three states (yellow-billed magpie 900 m, the raven 4,500 m); mountain quail start at 100 m.

Birds are wild animals, tagged `huntable` as vanilla's chicken and hare: you can shoot or hit them. As vanilla's small animals they leave a corpse that is harvested with a knife (or by hand), because the loot is in a server `harvestable` behaviour, not in the entity's `drops` (the handbook lists it under the feather and poultry pages). The loot is scaled on body mass from vanilla's chicken (about 2 kg: 12 feathers, 1.75 raw poultry): feathers from every species (at least 1: a hummingbird gives 1, a crow 4, a mallard 7, a heron 12), raw poultry from 300 g up (a crow 0.4, a mallard 0.9, a heron 1.8; the turkey vulture none, a carrion eater, `"meat": false` in its tuning). Birds up to 1.1 kg carry `attributes.trappable.small` like the chicken and hare. Each species and form has a creature item (`realworldassets:creature-<id>-<form>`, one generated itemtype, creative tab Creatures) that spawns it. The values come from `massG` in `tools/birds/data/tuning/<code>.json` (`dropsFor` in `datagen/gen-species.js`). With `Invulnerable: true`
they still flush but take no damage. Birds are not saved with the world: the population system keeps the area around each
player stocked and removes birds nobody is near.

## Commands (`/rw birds ...`)

| Command | |
|---|---|
| `/rw birds list` | species ids and forms |
| `/rw birds near` | the birds within 48 m and what each one is doing |
| `/rw birds habitat` | the climate here and which species fit it |
| `/rw birds spawn <species\|random> [count] [perch\|fly\|soar\|hunt\|prey] [form]` | spawn birds 8 m ahead of you (controlserver) |
| `/rw birds sky ...`, `/rw birds prey ...`, `/rw birds voices` | passing flocks, raptor hunts and song counts, for testing (controlserver) |
| `/rw birds clear [radius]` | remove birds (controlserver) |
| `/rw birds kill ...` | kill birds, for testing what they drop (controlserver) |
| `/rw birds noise [radius]` | a test "gunshot" that flushes birds (controlserver) |
| `/rw birds pose ...`, `/rw birds lineup ...`, `/rw birds arena` | screenshot and test helpers (controlserver) |
| `/rw birds reload` | reload the config (controlserver) |

## Config: `ModConfig/realworldassets-birds.json`

| Key | Default | |
|---|---|---|
| `Spawning` | true | the natural population (with false, birds only come from `/rw birds spawn`) |
| `BirdsPerPlayer` | 24 | target number of birds around each player (shared between players near each other) |
| `GamebirdsPerKm2` | 110 | ground game birds (quail, grouse, chukar, pheasant, turkey) per km² in their best habitat, on top of `BirdsPerPlayer` |
| `GamebirdsMaxPerPlayer` | 12 | the most game birds kept near one player |
| `DensityMult` | 1.0 | multiplies the budget and group sizes |
| `DespawnDistance` | 128 | birds farther than this from every player despawn |
| `SpawnMin` / `SpawnMax` | 32 / 80 | spawn distance from the player, out of view |
| `Invulnerable` | false | birds take no damage |
| `FlushMult` | 1.0 | multiplies every flush distance |
| `ArsenalNoiseFlush` | true | Modern Arsenal noise flushes birds |
| `VoiceFrequency` | 1.0 | multiplies how often birds sing and call (0: alarms only) |
| `RaptorsHuntAnimals` | true | hawks, owls and kestrels hunt live animals |
| `RaptorHuntMult` | 1.0 | multiplies how often they hunt |
| `RaptorSpareCodes` | vanilla's chickens, pigs, sheep, goats and tame animals | entity codes raptors never take |
| `DisabledSpecies` | [] | species ids that never spawn naturally |
| `YieldToMods` | `{"mallard": ["flocks"]}` | a species does not spawn while one of the listed mods is installed (avoids duplicate mallards) |
| `DebugLog` | false | log spawns to the server log |

`BIRDS_SOAK=<seconds>` in the server's environment runs the headless behaviour soak at the world spawn (Real World worlds only)
and logs "Birds: soak OK" when every species behaved.

## Sky flocks and migration (2026-12-15)

Birds seen as passing flocks, not as birds that live near you: groups that fly high across the sky and never land near the player
(`BirdState.Transit`, `Brain/EntityBehaviorBirdBrain.Transit.cs`, `Sky/SkyTraffic.cs`, `Sky/SkyFlock.cs`, `Sky/SkyDef.cs`).
They are real `EntityBird` entities with their own budget (apart from the ground birds, which they do not count in).

- **How it flies.** A flock is one virtual leader (a straight line with a slight curve, a wheeling S for clouds, or a glide down to a
  pond) and a slot for every bird around it; each bird computes its slot from the leader every tick, so a transit bird costs a few
  multiplications: no perch search, no threat check, no collision probing (it keeps at least `minClear` over the tree tops, probed twice
  a second for the whole flock). A gunshot (Modern Arsenal) or a hit only startles the flock (faster for a while, an alarm call).
  A few birds of a flock call (geese honk, cranes bugle) with the species' own voice; the rest are silent.
- **Formations (`sky.formation`).** `v` (geese, swans, cranes, cormorants), `line` (pelicans, gulls, ducks, crows: single file with a ripple,
  two rows past 16 birds), `cloud` (starlings, blackbirds, waxwings, teal: loose, breathing, wheeling).
- **Range.** Flocks start about 100 m out, 40..120 m up, and are removed 140 m from every player (the server tracks and simulates entities
  to 128 m): about ten seconds overhead. They never land near the player. They never come down inside the zoo's wild-free zone.
- **Migration.** `sky.spring` / `sky.fall`: the months of the northward and southward passage and the compass heading (0 = north, 90 = east;
  `jitter` degrees of spread). Weight by `sky.weight`; at dawn and dusk `sky.dawnDusk` (2.5) times as often; none at night. Migrants pass
  anywhere (a passage is not a habitat), unless `sky.habitat` is true. At dusk a swimmer or wader may come down:
  `sky.dropIn` is the chance that a migrating flock glides down onto open water 40..100 m from the player; on arrival the birds become ordinary
  birds in a normal flock (they land, swim, forage and leave like the rest).
- **Commutes.** `sky.commute` (relative frequency; 0 = none): at dusk the flocks fly to a roost, at dawn back out. The roost has one bearing
  per 3 km cell and species group, so all the flocks of an area fly the same way. Only where the species' habitat fits now (`Habitat.Score`):
  gulls, pelicans and cormorants (water required) are seen only along their coast and waters.
- **Time and weather.** No flocks in heavy rain, at night, or when the player is under a roof or in a cave.

`sky` tuning keys (`SkyDef`, `tools/birds/data/tuning/<code>.json`, passed on by `gen-species.js`):

| Key | Default | |
|---|---|---|
| `formation` | `v` | `v`, `line`, `cloud` |
| `weight` | 1 | relative frequency of its migration passage (0 = commute only) |
| `altitude` | [40, 90] | height over the ground [min, max], m |
| `group` | [6, 20] | birds per flock (x `DensityMult`, capped by `SkyMaxFlock`) |
| `speed` | 0 | m/s; 0 = `flight.cruise` |
| `spring`, `fall` | none | `{ "months": [..], "heading": degrees }` |
| `commute` | 0 | relative frequency of dusk/dawn roost flights |
| `habitat` | false | require the habitat to fit here (coastal birds) |
| `dropIn` | 0 | chance a migrating flock lands on water near the player at dusk (swimmers and waders) |
| `dawnDusk` | 2.5 | frequency factor at dawn and dusk |
| `jitter` | 20 | heading spread, +- degrees |
| `minClear` | 28 | lowest clearance over the tree tops, m |

Species with a `sky` entry: snow goose, canada goose, tundra swan, sandhill crane, northern pintail, american wigeon, green-winged teal, cedar waxwing
and red-winged blackbird (migration); double-crested and Brandt's cormorant, brown pelican, western, california and glaucous-winged gull,
mallard, european starling, Brewer's blackbird and american crow (commutes; the geese and the blackbird do both).

Config (`ModConfig/realworldassets-birds.json`):

| Key | Default | |
|---|---|---|
| `SkyFlocksEnabled` | true | the natural sky flocks (`/rw birds sky` works with false) |
| `SkyFlockChance` | 0.25 | flocks per minute per player at weight 1, summed over the species passing now (a peak migrant is 1) |
| `SkyBirdsPerPlayer` | 80 | sky birds within 160 m of a player (x `DensityMult`); a flock is cut to fit |
| `SkyMaxFlock` | 60 | most birds in one flock (real snow goose flocks run to hundreds) |

Commands: `/rw birds sky <species> [v|line|cloud|auto] [count] [drop]` (controlserver) sends a flock across the view in front of you, 42 m up
(`drop`: it glides down onto water near you). `/rw birds near` prints one line per sky flock within 160 m (`Transit <species> <formation> f<id>
n/N <kind> <nearest>-<farthest>m y=<min>-<max> hdg=<compass>`; kind migrate, commute or test).

## Raptor prey, dipper wading, mockingbird night song (2026-12-15)

Code: `src/Birds/Brain/EntityBehaviorBirdBrain.Prey.cs` (states `Stoop`, `Mantle`) and `...Dipper.cs` (state `Wade`, night song).

**Raptors hunt animals** (tuning `prey`, runtime `SpeciesDef.Prey`; on red-tailed hawk, great horned owl, barn owl, American kestrel; opt in
any raptor by adding the block). Every 2-4 s, from a perch (`from: ["perch"]`) or while soaring (`"soar"`), a rested raptor whose hour fits its
`activity.cycle` (an owl hunts at night) looks for the nearest animal whose entity code matches `codes`, weighs at most `maxKg`
(entity type weight), is alive, in the open (no canopy over it, not in water), in line of sight (no collision block between) and within
`search` [min, max] m; it goes for it with probability `chance` (x RaptorHuntMult). The stoop is a straight accelerating glide at the
prey's led position at `speed` (default Flight.Max); on contact `catch` decides. Catch: lethal damage with the bird as source/cause entity
(other mods see a kill by the bird), the bird mantles over the corpse `mantle` seconds (peck/look), then flies to a perch; prey up to
`carryKg` is carried off (corpse removed), heavier prey is left lying and harvestable. Miss: the claws score the prey (small damage, which
sets vanilla's flee AI running) and the bird climbs away. After a hunt: `cooldown` s (doubled after a kill, divided by RaptorHuntMult).
Never taken: players, birds, anything with a rwzoo / rwzoopen / domesticationstatus / nametag / ownedby attribute, anything in the zoo's
wild-free zone, and codes matching config `RaptorSpareCodes` (chickens, hens, roosters, pigs, sheep, goats, "*-tame*", "*-domestic*").
A scared raptor (player near, hit) drops the hunt (a stooping one does not scare; a mantling one does and leaves the kill).
Tuning fields: `codes` (wildcards with domain), `maxKg`, `carryKg`, `search`, `from`, `chance`, `catch`, `cooldown`, `speed`, `mantle`.
Eagle: no prey block; the bald eagle got a water `dive` (fish: soars, hovers briefly, plunges, as the osprey) and `hover` 0.2. Not done:
saw-whet owl (no prey animal that small exists), harrier / kite (the new-species agent adds `prey` to their tuning).

Config: `RaptorsHuntAnimals` (true), `RaptorHuntMult` (1.0; 0 = never), `RaptorSpareCodes`. Test: `/rw birds spawn redtailedhawk 1 prey` (perches it
and arms it for 2 min: it ignores chance, cooldown and hour) or `/rw birds prey [species]` for raptors within 160 m; `/rw birds near <species>`
shows `preyHunts=` / `preyCatches=`. Scenario: tools/clientrig/scenarios/birds-prey-check.yaml.

**Wading** (tuning `wade`, `SpeciesDef.Wade`; American dipper): at idle moments on a rock or the bank: `bob` chance of a run of 4-9 bobs
(alert/idle every ~0.3 s), `chance` of a wade: it walks into water at most `maxDepth` blocks deep within `distance` m, walks along the bed
for `time` s at `speed` (pausing to peck, under water), and walks back to where it stood. A scare flushes it as usual.

**Night song** (tuning `activity.nightSong` {months, share, rate}; northern mockingbird): a fixed `share` of the birds (by entity id), in
`months` (1-12), do not sleep at night: they stay on their perch, sing at `rate` bouts/hour, and night spawns of the species are likelier.

## Wash-line running, quartering flight, trunk climbing, prey alarm (2026-12-15)

Code: `src/Birds/Brain/EntityBehaviorBirdBrain.Habits.cs` (states `Surf`, `Quarter`), small hooks in the main brain and the client.
Each habit is an opt-in tuning block (copied through by gen-species.js), so only the named species have it.

- **Surf** (`surf`, `SpeciesDef.Surf`; sanderling, western sandpiper). An idle moment on the ground rolls `chance` (off a `cooldown` s gap) for a run:
  it looks in 12 directions for the nearest water within `scan` m (any water, the wash line is the wet/dry boundary), runs down to the
  edge at `speed` m/s (ankle-deep at most), probes (`peck`, `probe` s), and runs back up `retreat` m at 1.4x speed as if from a wave, then
  does another cycle a little along the beach; `cycles` per run. With `group` the flock mates start their own run 0.2-2 s later, each from
  where it stands. Test: stand on a beach, `/rw birds spawn sanderling 6`, `/rw birds near sanderling` shows `Surf/...` and `surfRuns=`.
- **Quarter** (`quarter` + `behaviours.quarter` weight, `SpeciesDef.Quarter`; northern harrier; `flight.teeter` rocks the glide). From a perch or
  the ground it takes off and flies `time` s at `height` m over the highest ground ahead, swinging `swing` degrees either side of its course
  every `leg` s (the client banks it through the turns); trees or a rise ahead turn it round. Every 9-20 s it rolls `pounce` and, with a
  ground `dive` block, hovers a moment and drops onto open ground (the dive code, short hover), then goes on quartering; at the end it flies
  to a perch. `/rw birds near northernharrier`: `Quarter/Forage`, `quarters=` `pounces=` plus the usual `hunts= dives= hits=`.
- **Hover** (tuning `dive` + `behaviours.hover`, already in place): the gull and kestrel rigs now have the `hover` animation (the shared
  hummingbird-style wingbeat at a quarter of the flap rate), so the caspian tern hovers over water and plunges (kingfisher style; it also
  starts hunts from soaring, `dive.fromSoar`), and the white-tailed kite hovers over grassland and pounces like the kestrel.
  `/rw birds spawn caspiantern 1 hunt` (or `whitetailedkite`).
- **Climb** (`climb`, `SpeciesDef.Climb`; red-breasted nuthatch): on a trunk perch an activity is, with `chance`, a climb of `length` m at
  `speed` m/s up or (`down`) head first down; the body pitches +-66 degrees (watched attribute `birdsClimb` read by the client) and
  it steps along the log while the wood continues (stops at the end or the ground). Test: `/rw birds spawn redbreastednuthatch 1 perch`
  near a log; `near` shows `climbs=`, `climbDir=`.
- **Prey alarm** (every raptor with `prey`): when a stoop starts, birds within 20 m (not raptors, under 900 g, 85 % each) flush after
  0.15-1.5 s; flocks pass the alarm on. `near` on the raptor shows `alarmed=`.

## Layout

| Path | What |
|---|---|
| `realworldassets/src/Birds/` | the code (namespace `RealWorldAssets.Birds`; `Core/BirdsMod.cs` is the mod system) |
| `realworldassets/assets/realworldassets/config/birds/` | species tuning, generated |
| `realworldassets/assets/realworldassets/entities/bird/` | entity types (`realworldassets:<species>-<form>`), generated |
| `realworldassets/assets/realworldassets/shapes/entity/bird/`, `textures/entity/bird/` | models and plumage, generated |
| `realworldassets/assets/realworldassets/sounds/bird/voice/`, `sounds/bird/wing/` | recordings (cut) and synthesized wing sounds, generated |
| `realworldassets/assets/realworldassets/itemtypes/creature/creature.json` | the creature (spawner) items of every species and form, generated |
| `realworldassets/assets/realworldassets/lang/parts/birds.json` | names, generated; `tools/assets/merge_lang.py` puts them in en.json |
| `docs/birds/research/species/` | one research profile per species (the WA/CA ones are compact: status, measurements, field marks, mapping, sources) |
| `tools/birds/` | the generators: `data/` (per-species model data, tuning, voices), `modelgen/`, `texgen/`, `datagen/`, `soundgen/`, `soundsrc/`, `shapepreview/`, `refs/`; paths in `lib/paths.js` |
| `docs/birds/` | this file, DESIGN.md (the standalone mod's design), MODEL_SPEC.md (the model contract with the code), SOUNDS.md, research/ (one profile per species, with sources) |
| `reference/photos/birds/` | reference photos with their licences (`refs.json`), git-ignored like the other review photos |

## Rebuilding

Never edit generated files by hand; change `tools/birds/data/` or the generators and rebuild (all outputs are deterministic):

```
node tools/birds/modelgen/build.js [--preview]       # shapes + textures (+ preview sheets in tools/birds/shapepreview/out/)
node tools/birds/build-sounds.js [--fetch]           # wing sounds, voice clips, voices.json, CREDITS-BIRD-SOUNDS.md, then datagen
node tools/birds/datagen/gen-species.js [--check]    # species tuning, entity types, lang part, Wingspan data
tools/.venv/Scripts/python.exe tools/assets/merge_lang.py
tools/.venv/Scripts/python.exe tools/assets/validate.py
```

Node 22 (no packages), ffmpeg on PATH for the sounds, Python 3 with Pillow for the comparison sheets. `--fetch` re-downloads the
source recordings into `tools/birds/soundsrc/downloads/` (git-ignored; the originals are not redistributed). Model details:
MODEL_SPEC.md; sounds: SOUNDS.md.

## Licences

The bird models, textures and data were the standalone mod's, CC BY-SA 4.0 by the same author. The voice clips are adaptations of
other people's recordings: those cut from CC BY-SA recordings stay CC BY-SA, the CC BY and CC0 ones keep the credit given in
realworldassets/CREDITS-BIRD-SOUNDS.md, which must ship with the mod. The wing sounds are synthesized and contain no third-party material.
