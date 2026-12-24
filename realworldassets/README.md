# Real World: Flora & Fauna

The native trees, plants, birds and animals of the West Coast (Oregon, Washington and California), plus a generated zoo and museum that show them all. Mod id and asset domain `realworldassets`; version 0.940.0-pre.1, for VS 1.22.0 or later. It works on its own, in any world, and with [Real World](../README.md) it puts everything in its real place.

## Two ways to use it

**In an ordinary world** (vanilla's, or another world generator's) the 50 tree species, the plants, the animals and the 112 birds live beside vanilla's, each where the climate suits it. Nothing of vanilla's is removed or changed, and there is no setting to make. The pack can be added to an existing world: trees and plants appear only in land that is generated after that, animals and birds everywhere the climate fits. The tallest trees (coast redwood and giant sequoia, up to about 100 blocks) are rare and grow only where they fit under the sky. Introduced species (eucalyptus, Scotch broom, English ivy and others) grow by climate too. How it works is in [docs/VEGETATION.md](../docs/VEGETATION.md) ("Ordinary worlds") and [docs/GAMEPLAY.md](../docs/GAMEPLAY.md) ("Wildlife").

**With Real World** the real land decides what grows where, as before. Real World builds the land and plants trees by the LANDFIRE vegetation classes; on its own it grows vanilla's trees there, and with this pack the native species stand in their place. Nothing changes in Real World worlds.

If you use both mods, install both at the same version on the server and on every client. A world keeps the blocks of the mods it was made with, so for a Real World world add or remove the pack only for a new world. Install and download instructions are in the [main README](../README.md).

**Biomes** (mods.vintagestory.at/biomes): in an ordinary world with Biomes installed, our species carry its realms by their native (pre-Columbian) ranges. Most are Pacific Nearctic, eucalyptus is Australasian, and other introduced plants are only in their home realms. Biomes needs a new world (its own rule). In a Real World world Biomes stays out of the way by itself.

## What is in it

- **50 tree species** with logs, leaves, saplings, seeds, planks, slabs, stairs, fences, gates, support beams and wild hives, their tree generators and recipes. Oregon's 33 (Douglas-fir, western hemlock, Sitka spruce, ponderosa and sugar pine, western redcedar, red alder, bigleaf maple, Oregon white oak, madrone and more) plus Washington and California's: coast redwood, giant sequoia, Jeffrey and gray pine, red and white fir, live, valley, blue and black oak, sycamore, tanoak, Joshua tree, fan palm, eucalyptus, pinyon and others. [docs/VEGETATION.md](../docs/VEGETATION.md) lists every species id.
- **An understory** placed by the vegetation classes: ferns, salal, Oregon grape, berry bushes, shrubs, grasses, trillium, beargrass, marsh and dune plants, desert plants and wildflowers. With the pack installed, Real World leaves out vanilla's ferns and berry bushes.
- **Wild food:** camas and wapato, acorns, fan palm dates, and tannin from native barks.
- **Season colours:** colour maps for leaves vanilla's maps cannot make.
- **Ground:** pumice, cinder, playa and salt crust, where the real ground is volcanic or a dry lake.
- **112 bird species** that perch, forage, fly, flock, sing and flush: from juncos and Steller's jays to herons, hawks and owls. They spawn by the real climate, forest cover, water and season. Passing sky flocks and seasonal migration are our own. Raptors hunt small animals, terns and kites dive for fish. 83 of them have their own voices, from openly licensed recordings; the other 29 are silent for now. Game birds (ground quail, grouse, chukar, pheasant and turkey) take the wild chicken's place: you can hunt them for poultry and feathers.
- **Animals** (ours): cougar, marmots, pika, beaver, mountain beaver, river and sea otters, fisher, marten, wolverine, badger, ringtail, skunks, opossum, porcupine, rabbits and hares, Douglas, flying and ground squirrels, kangaroo rat, pronghorn, harbor and elephant seals, California and Steller sea lions, bottlenose dolphin, Dall's porpoise, gray, humpback and orca whales, rattlesnakes, gopher, garter and king snakes, rosy boa, fence, horned and alligator lizards, desert iguana, chuckwalla, desert tortoise and pond turtle. Each has its real range and elevation band. The bobcat is ours too, but it is built on Felinae's lynx and needs that mod; the coyote comes from Caninae.
- **Horses and burros.** Feral horses (Great Basin edge) and burros (Mojave and Death Valley) with their young. Tame them as you would a vanilla elk: feed a foal until it is semi-tame, put on a bridle and saddle, ride it until it is saddle-broken, then it comes to its owner and carries saddlebags (burros are the pack animal).
- **Wildlife tuning.** Vanilla's elk, deer, black bear, fish, bighorn, mountain goat, feral pig and others are made to spawn where they live on the West Coast, and vanilla animals that do not live there are shut out. Animal density runs about 1.25 times vanilla's, shifted from small animals to large ones, and follows habitat (more in rich lowlands, a little less in dry country, elk and deer more in the high country). `/rw wildlife` shows what is loaded and the rules. Details: [docs/GAMEPLAY.md](../docs/GAMEPLAY.md), "Wildlife".
- **A zoo and a museum** (below).

## Supported animal mods

When one of these is installed in a Real World world, its animals are shut out unless they lived on the West Coast 100 years after people, and those spawn in their real range. (In an ordinary world these mods keep their own rules.)

- **Fauna of the Stone Age** (Tentharchitect's modules, such as Capreolinae, Caninae and Felinae): deer, moose, wolf, fox, kit fox, island fox, lynx, sea turtles and others in their real ranges. The coyote comes from Caninae. The bobcat is ours, added to Felinae.
- **Hieronymus's reptiles collection:** ensatinas, Pacific newts, native frogs and banded geckos.
- **The Critters Pack:** squirrels, chipmunk, swan, waxwing and shore crab.

Not supported: Equus: Wild Horses (our own horse is the horse of the mod, and Equus spawns by its own rules), More Animals, and the standalone VS Birds mod (its birds are the same species, so with it installed this pack's birds stay off and the log says so). Optional extras: Heartwood: Wingspan registers every bird in its field guide, and Modern Arsenal's gunshots flush nearby birds. The per-mod rules are in [docs/GAMEPLAY.md](../docs/GAMEPLAY.md), "Animal mods".

## The zoo and the museum

The zoo is a generated showcase of the animals, birds, trees and plants of the pack: six areas laid out like a map of the West Coast (northwest forests, Pacific coast, California, deserts, Great Basin and eastside, Sierra and high country), joined by one main path and its side trails, with planted banks between them. The animals live in large enclosures without fences, each area has a walk-through aviary, and the plants and trees stand in beds and groves with a few signs. Signs name each species and never a mod. The halls (animals, plants, wood and earth, birds) are a separate **museum**, built with its own button (`/rw museum build`), so each site is quicker to build and a world can have either or both. Each build gives you a **paper map** of its site, with the areas numbered, the places and a list of where to find each animal, bird, plant and tree. The animals ignore visitors and stay in their pens.

How to build one:

1. Play in any world with the pack installed. You need the control server privilege (server admins; in single player you have it). Stand on open, fairly level ground, facing the way the zoo should extend.
2. Open the F8 menu and press **Build Zoo** (or **Build Museum**). In a Real World world the buttons are on Real World's cheat menu, **Extras** tab; in an ordinary world the pack has its own small F8 menu, for creative mode and server admins. You can also run `/rw zoo build` (`/rw museum build`). The mod says how much space it needs (the zoo about 520 x 510 blocks with the supported animal mods, the museum about 240 x 140), and how many chests stand in its loaded part: anything built there is removed with the ground. It moves the site aside where claimed land (a trader's, a player's) is in the way, says where it will stand, and refuses only when there is no room.
3. Press the same button (or give the same command) again within 30 seconds to start. You can walk about while it builds; the chat says how far it is. Both usually take less than a minute, longer where the land still has to be generated.
4. Visit with `/rw zoo tp gate|plaza|overlook|<area>`. `/rw zoo list` shows the spots, `/rw zoo check` checks that no animal has escaped, `/rw zoo clear` removes the last build and its animals (in steps; if the server stops in the middle, run it again to finish). It removes what stands above the build level and fills the ponds and pools; the flattened ground stays. The museum has the same commands under `/rw museum`.

The design is in [docs/zoo/DESIGN.md](../docs/zoo/DESIGN.md). The zoo logic lives only in this pack; in a Real World world the main mod just offers the Extras tab buttons.

## Commands

| Command | What it does |
| --- | --- |
| `/rw wildlife` | Loaded animals by code, nearest of each, spawn rules, animal mods seen (control server privilege) |
| `/rw birds list\|near\|habitat` | Bird species, the birds near you, and which species fit the climate here |
| `/rw birds spawn\|sky\|prey\|voices\|clear\|kill\|noise\|arena\|pose\|lineup\|reload` | Bird tools (control server privilege) |
| `/rw zoo build\|check\|clear\|list\|tp\|map`, `/rw museum ...` | The zoo, the museum and their paper maps (control server privilege) |
| `/rwtree list\|grow\|lineup\|show\|build\|sapling\|hive` | Tree tools, part of Real World itself: grow a species ahead of you, show its blocks, take saplings (control server privilege) |

`ModConfig/realworldassets-birds.json` holds the bird settings; `/rw birds reload` rereads it.

## Layout and build

- `modinfo.json`, `RealWorldAssets.csproj`, `src/` (the `AssetPackSystem` mod system, `Birds/`, `Zoo/`, `Wildlife.cs`, `ModFauna.cs`, `OwnFauna.cs`, `DensityPlan.cs`), `assets/realworldassets/`.
- Built by the repository's `dotnet build` and `build.ps1`, which makes `bin/realworldassets_<version>.zip` beside Real World's. The project compiles against `realworld.dll` from the same build and does not ship it. See the [main README](../README.md#building-from-source).
- Assets are made by generators in `tools/assets` (trees, plants, fauna, zoo) and `tools/birds`, which write here. `tools/assets/merge_lang.py` merges `lang/parts` into `lang/en.json`; `tools/assets/validate.py` and `stylecheck.py` check them against vanilla's style. Adding a tree or a plant: [docs/VEGETATION.md](../docs/VEGETATION.md). Bird design: [docs/birds/README.md](../docs/birds/README.md).

## Credits and licences

- Bird recordings, cut from openly licensed clips (CC0, public domain, CC BY, CC BY-SA): [CREDITS-BIRD-SOUNDS.md](CREDITS-BIRD-SOUNDS.md). Reptile and whale sounds: [CREDITS-SQUAMATE-SOUNDS.md](CREDITS-SQUAMATE-SOUNDS.md) and [CREDITS-WHALE-SOUNDS.md](CREDITS-WHALE-SOUNDS.md). These files ship in the zip.
- Code is GPL v3 and content (textures, shapes, text) is CC BY-SA 4.0, as in the [main repository](../README.md#licence).
- Reference photos used while making assets are kept out of the repository.
- Textures follow vanilla Vintage Story's style. Vintage Story belongs to Anego Systems; this mod is unofficial.
