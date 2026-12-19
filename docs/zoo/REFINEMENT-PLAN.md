# Zoo refinement plan (2026-12-18)

The user's requests after walking the installed zoo, their answers to the design questions, and the plan. When a stage is
built, what was built goes into [DESIGN.md](DESIGN.md) as sections 17 to 19.

**Status 2026-12-18:** all five stages built; DESIGN.md sections 17 to 19 say what stands.

## Decisions (the user's answers)

| Question | Answer |
|---|---|
| Animal halls | One big hall: a lobby and four themed rooms (large, medium, small, reptiles and amphibians). Birds in their own building |
| Bird house | Still displays only, every species |
| Displays | Small habitat scenes, sized to the animal |
| Per species | Male and female where they look different, else one |
| Between the areas | Living borders themed to each area, tall enough to block the view |
| Route | One main loop through the middle of every area, side trails to the exhibits |
| In front of outdoor animals | No fences: a natural edge (rocks, logs, low plants) with the hidden barrier above it |
| Enclosures | About double (10 to 18 blocks inside); the zoo may grow to about 600 x 650 |
| Mod names indoors | Short name on the label's second line; a carved key board in each hall with full name and creator |
| Entry to an area | The path bends through a gap in the border, the carved area sign beside it. No archways |
| Outdoor aviaries | One large themed walk-through aviary per area (six), instead of 14 small ones |
| Outdoor signs | No mod names at all, "Vintage Story" included |

This replaces three older rules: the 500 x 500 limit, "Real World signs carry no source line" (still true outdoors, no longer
indoors), and the viewing rails of DESIGN.md section 15.

## Stage 1: fixes that do not move anything

1. **Mushrooms.** Cause: `BlockMushroom.TryPlaceBlockForWorldGen` puts no mushroom down. It spawns a mycelium in the soil, which
   fruits only in its season, and returns true, so the bed looks placed. All 31 kinds are affected, indoors and outdoors.
   Fix: set the mushroom block itself, in the conservatory and in the outdoor beds; mushrooms that grow on trunks go on a log.
   Check: after the build every bed cell must hold its plant, or the build warns (this would have caught it).
2. **Conservatory door.** The middle pair of bed rows puts a sign row (plan row 17 of 36) in line with the door. Shift the rows so
   that a five-wide walkway runs from the door to the far wall; the labels stand at the bed edges facing the walkways.
3. **Fences** in front of the enclosures go. The panel stays, at the paving's edge.
4. **Mod names.** A new `config/zoo/sources.json`: mod id -> short name, full name, creator. One short name for a family of mods
   (the four Fauna of the Stone Age packs; the Hieronymus packs: `bandedgeckos`, `pacificnewts`, `pondfrogsiii`, `ensatinas`).
   A mod that is not listed takes its name and authors from its own modinfo, so nothing is left unnamed. Indoor labels get
   the second line in every hall, and each hall gets a key board inside the door that lists only the mods shown there.
   Outdoors every source line goes.

| Short name | Full name | Creator |
|---|---|---|
| Vintage Story | Vintage Story | Anego Studios |
| Real World | Real World Asset Pack | eXception386 |
| Stone Age Fauna | Fauna of the Stone Age (Caninae, Capreolinae, Chelonioidea, Felinae) | Tenth Architect |
| Hieronymus | Hieronymus Reptiles Collection | neonix |
| Critters Pack | The Critters Pack coral fork | Chiappo, Crumps, Razgriz, Coral, SilverValkyrie |

## Stage 2: route and borders

1. **The loop.** One main path, seven wide, from the plaza through the middle of every area and back:
   Northwest Forests -> Pacific Coast -> California -> Deserts -> Great Basin -> Sierra -> plaza. The Sierra stays in the middle, so the
   way home leads past the overlook. Today's main paths on the area edges go; side trails (three wide) loop off the main path to
   the exhibits and come back to it, with no dead ends. One short cut to the plaza, through the Sierra, halfway round.
2. **The borders**, 8 to 12 deep, between every two areas and along the entry band. Each side is planted as its own area:

| Area | Border |
|---|---|
| Northwest Forests | Conifers over a dense salal, huckleberry and sword fern hedge |
| Pacific Coast | Sand dunes with shore pine and dune shrubs |
| California | Oak, manzanita and other chaparral shrubs on a bank |
| Deserts | Banded sandstone ridge with desert shrubs |
| Great Basin | Sagebrush bank with juniper and dark basalt |
| Sierra | Granite boulders and ledges with pine and fir |

   A bank or rock core 4 to 5 high does the blocking; planting alone has gaps. Native plants only.
3. **Entries.** The loop goes through each border in an S-bend, so the next area shows only past the bend. The carved area sign stands
   at the inner end of the bend, read on the way in.
4. **Inside an area** low planting between the enclosures hides the neighbours and leaves the animal in view open.
5. **Follow-on:** map, directory numbers (in visiting order, 1 to 6), fingerposts (only where a side trail leaves) and lamps follow the new route.
6. **Check:** the offline plan measures sight lines: from every cell of the loop no enclosure, aviary or sign of another area is visible,
   entries excepted. Also: the loop visits each area once, and every exhibit is reachable.

## Stage 3: enclosures and aviaries

1. **Sizes** by animal, inside, across: small shared terrarium 8 to 10; fox to beaver size 10 to 12; deer, wolf, cougar 13 to 15; bear, elk,
   horse, moose 16 to 18; Sea Lion Cove about 22. Blob shapes as now.
2. **The edge:** rocks, fallen logs and knee-high plants of the habitat in an uneven line, the invisible barrier above it as now
   (four high, overhang at the top). Two open stretches for viewing, each with paving and at most one panel.
3. **Themes:** a table from animal to set, over the habitat's own ground and plants:

| Set | For | Holds |
|---|---|---|
| Forest den | bears, wolves, foxes, cats, mustelids | log and rock den, fallen trunk, trees, small pool |
| Meadow | elk, deer, horses, burros, pronghorn | tall grass drifts, shade trees, water hole, rub posts |
| Rock face | bighorn, mountain goat, marmot, pika | stepped ledges, boulders, crevices |
| Stream bank | beaver, otters, raccoon | running pool, lodge or holt, willows |
| Burrow ground | ground squirrels, rabbits, skunks | mounds, burrow mouths, logs, shrubs |
| Desert | tortoise, lizards, rattlesnake, kit fox | sand, warm flat rocks, shade shrubs, shallow burrow |

   Every enclosure: shelter, water, shade, something to climb or lie on. Nothing a given animal could climb out on stands near the edge.
4. **Aviaries:** one per area, about 20 x 28 and 9 high, timber and glass, a path through the middle, planted as the area, with trees to
   perch in and a pool. Today's birds of the area's habitats share it; birds of prey are kept out with prey-sized birds.
5. **Check:** `/rw zoo check` (0 outside, 0 dead) over a longer run, plus a look at each enclosure: the animal must be findable from the paving.

## Stage 4: the halls

1. **Hall of Animals**, rebuilt, about 110 x 80: lobby with the key board and a room map, a wide door to each room, the room's name carved over it.
   A walkway always lies straight ahead of a door.

| Room | Holds | Scenes |
|---|---|---|
| Large animals | bears, elk, moose, deer, wolves, cougar, horses, bighorn, sea lions and seals | low ground-level scenes, 7 to 9 wide, high ceiling |
| Medium animals | foxes, lynx, raccoon, beaver, otters, wolverine, marten, goats, pigs | 5 wide, one step up |
| Small animals | hares, pika, squirrels, chipmunk, mice, snails, crabs | 2 to 3 wide at table height, spot-lit |
| Reptiles and amphibians | tortoises, turtles, snakes, lizards, geckos, newts, salamanders, frogs, fish | glass tanks at eye height, dry ones on one side, water ones on the other; sea turtles and fish in large tanks |

   The room is chosen from the animal's measured size and kind, so animals from a new mod place themselves.
2. **Bird house**, new, about 110 x 45, every species (about 106 today, with male and female about 150 birds), in bays by kind: waterfowl and
   waders; seabirds and shorebirds; birds of prey and owls; game birds; woodpeckers and hummingbirds; crows and jays; songbirds. Perch by
   kind: water's edge, sea rock, snag, ground and grass, trunk, twig. Breeding and winter dress count as "look different".
3. **Scenes:** a back of plants, rock or logs, the animal's own ground, the label at the front edge. Male and female in one scene, one label.
   The frozen-statue code stays; birds need a standing pose without flight or preening, and must survive a reload
   (birds are not saved with their chunk, so the zoo's keeper has to put them back, as it does for the aviaries).
4. **Placement:** the plaza is redrawn: conservatory on one side, animals on the other, bird house and Wood & Earth behind them.
5. **Check:** every species in exactly one scene, every label with a known mod name, none hidden by its scene.

## Stage 5: finish

A walk of the whole loop on foot with pictures, fixes, build time and frame rate compared with today, DESIGN.md brought up to date,
commit, install. After each stage: build in the test game, all checks, pictures, commit. A zoo already in a world has to be built again.

## Risks

- **Size:** 600 x 650 is about 1.8 times today's area: a longer build, more chunks to keep loaded. Watch the build time after stage 2.
- **Frozen birds:** the one real unknown. Tried first, before the bird house is designed in detail.
- **Escapes:** larger enclosures with rocks and logs give new ways out. Hence the edge rule and the longer check.
- **Memory of the test machine:** in-game checks need 12 GB free and wait for other sessions.

## Not included

Archways, live birds in the bird house, whales (no scene is large enough), and the amenities the user passed on before.
