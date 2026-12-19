# The museum

`/rw museum build` (the user's request, 2026-12-18): what the zoo's four halls held (animals, birds, plants, wood and rock), in one
building of its own. Plan: `ZooMuseumPlan.cs` (`ZooSite.MakeMuseum`, pure arithmetic, tested in `MuseumTests.cs`); building, light,
boards and grounds: `ZooMuseum.cs`; displays: `ZooSiteGalleries.cs` (scenes) and `ZooSiteHalls.cs` (plants, wood, rock); guide map:
`ZooMuseumGuide.cs`; carvings: `tools/assets/make_zoo_signs.py`.

## Plan

The site is 243 x 137. The caller stands at the middle of its north edge and looks at the portico, 26 blocks ahead (in the plan they
face south).

| No. | Room | Inside | Holds |
|---|---|---|---|
| 1 | Great Hall | 33 x 65, 15 high to the beams | the elk and moose in one great scene at its far end, fish and sea turtles in tanks |
| 2 | Plant Conservatory | 91 x 45, glass | every plant in a bed on its own ground, the butterflies |
| 3 | Bird House | 91 x 47 | every species of the bird system |
| 4 | Reptiles & Amphibians | 33 x 33 | behind glass |
| 5 | Small Animals | 28 x 26 | |
| 6 | Medium Animals | 62 x 26 | |
| 7 | Large Animals | 91 x 20 | one long gallery between two rows of scenes six deep |
| 8 | Wood & Earth | 91 x 45 | a bay a wood, the rocks, sands and soils along the walls; the rail spur stands outside its east wall |

- **A loop.** The hall opens into the wings on both sides, front and back, and the wings join at their far ends: hall, conservatory,
  birds, reptiles, small, medium, large, wood, hall. The rooms are numbered in that order on the carved floor plan, the directory and
  the paper map. No room has only one doorway.
- **Every doorway opens on a walk**, never on a row of labels, and nothing stands within five cells of one. Walks are four to seven wide.
- **The long view**: from the doors to the great scene nothing stands in the hall's middle; four planters with a vine maple each
  line it on both sides.
- **Sizes follow the contents.** A test checks the beds, bays and places for rocks against the catalogue. The scenes share their rows'
  spare width, and a build warns when a row is too short.

## Building

National park rustic: river stone, log posts six apart, plank walls, cedar shake roofs at half pitch. A wing 45 deep under one roof
would stand higher than the hall, so the wings have parallel gables some 17 to 28 wide, their valleys on posts that stand in the
lines between two rows of displays. Each wing's front has a cross gable; the conservatory carries a glass lantern. The hall has a log
portico, windows above the wings' roofs, chandeliers and a compass star in its floor where its two ways cross. Skylights run along the
ridges, and over the great scene most of the hall's roof is glass, so the light falls on what the hall leads to. Windows behind scenes sit above the scenes' backs.

## Decisions

- One mod key for the whole museum, beside the directory in the entrance: six mods fit it, and every label has the mod's short name.
- The plants stand in raised stone beds two deep, with a plaque on the edge like the scenes' (they were single plants in the floor with a
  stake before them).
- The woods and rocks stand on benches in two steps, so the back row is seen over the front one.
- Outside: a brick walk, lawn, a native border at the front walls and a few young trees. No amenities.

## Build

The shell goes up in tiles of 16 x 16: each cell's floor, wall, timber and roof follow from the plan. After it each scene, bay, group
of six beds and board is a step of its own, so no step holds the server for long. The museum has its own branch in `PlanSite`: none of
the zoo's layout, wall, gate, plaza or exhibits is planned for it. Some 470 steps; about 5 s in test runs on loaded land.

`/rw museum tp entrance, front, hall, animals, map, directory, plants, birds, reptiles, small, medium, large, wood, rail, overview`.
Scenario: `tools/clientrig/scenarios/museum.yaml`.
