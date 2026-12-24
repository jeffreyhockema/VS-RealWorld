# Dolphins, fauna round 2: Dall's porpoise and common bottlenose dolphin

Bull, cow and calf of each. Generators: `tools/assets/fauna/make_dolphins.py` (shapes, skins, animations), `make_dolphins_entity.py`,
`make_dolphins_sheet.py`, `make_dolphins_scenario.py`. The whales' generators are imported, not changed.
Offline sheets: `reference/photos/graphics/dolphins/f2-offline/` (untracked). Photos and licences: `.../dolphins/photos/sources.txt`.

## How vanilla builds a fish, and what was taken from it

Vanilla's large fish are 16 to 27 boxes: chest, head, midsection and rear at different tilts, the outline coming from the tilts; fins are planes
about 0.01 thick with the edge cut in the texture and turned along the leading edge. Ours: four trunk sections (neck, chest, loin, stock), each a
wide middle under a narrower back slab and over a narrower belly slab, all tilted along the measured back and belly lines; the tapering
middles are a left and a right half turned to the taper seen from above. The head is 4 to 6 tilted wedges. Every fin is a thin slab
inside cut planes, one along the leading and one along the trailing edge. 37 to 40 boxes with faces, 2 texels a voxel.

## Proportions (fractions of the length)

| | Dall's porpoise | bottlenose dolphin |
|---|---|---|
| source | Commons size drawing (Chris_huh, CC BY-SA 3.0) | Commons size drawing (Kurzon, CC BY-SA 3.0) |
| deepest | 0.25 at 0.42 | 0.184 at 0.375 |
| tail stock | 0.057 deep at 0.875 | about 0.13 up at the flukes |
| dorsal fin | base 0.37 to 0.51, 0.085 high | base 0.40 to 0.54, 0.09 high |
| other | white patch 0.34 to 0.75 (photo dall-a) | beak 0.047, eye at 0.105 |
| length built (bull, cow, calf) | 2.2, 1.95, 1.0 m | 3.0, 2.75, 1.3 m |

`silhouette-overlay.png` lays both outlines over the models. Drawn bigger than life on purpose: the dorsal fins (0.112 and 0.110 high).

## Checks

- shapecheck: clean. densitycheck: 0 findings. assetcheck: 0 orphans. scenariocheck: 18 spawns known, 11 minutes.
- stylecheck: all six inside vanilla's bands.
- stepcheck (round 1): 39 findings, exit 1, not worked around. Three kinds, all by design: the back slab over the wider middle (the rounded cross section),
  the left half "proud" of the right half (one shape in two boxes), and the beak as a "muzzle plug" (a dolphin has one).
- validate: fails, on this family only because `lang/parts/dolphins.json` is not merged into en.json yet (the coordinator's file).

## Round 1 in the game (run 20261220-234044-8414)

Coordinator: bodies about 4.45 (Dall's) and 4.35 (bottlenose); black slits at the joints; no water in any sea shot. `starttask <id>` does find our tasks.

- **Slits.** They were end faces, not gaps: each section stood 0.3 to 0.5 units proud of the next, and an end face is dark. Two causes: the half boxes' width
  was divided by the cosine of their turn instead of multiplied, and their shift along the body was a rule of thumb. The offline sheets
  look straight at the side and hid it: look at joints from 25 and 150 degrees too.
- **No water.** `/rw tp` at 3 m or less over the ground now moves a player who aims at open water to the nearest land. The chat log said so: "you are on the
  nearest land, 5146 m away". The whales' scenario goes in at 2 m and has the same fault now.

## Round 2: what changed

Sections meet at the same cross section, outer edge exactly on the node, with hidden tongues into each other that stand out by 0.025 at most; end faces painted
as light as the flank. Bottlenose: dorsal fin's rear edge a concave stair in an upright plane, beak tapered in two boxes a jaw. Dall's: eye with a dim lid and
one glint low in front, fin edge in upright steps, rounded front to the white patch. Mouths of the black animals a shade, not black. The leap arches.
stepcheck now lists 49 findings (the chest is a left and a right half too, and the beak has a tip box); same kinds as before. The orca hunts `dallsporpoise-*` and
`bottlenosedolphin-calf` (in `make_whales_entity.py` and `orca.json`; nothing else in that file changed).

Not proven: everything in round 2 is seen offline only. A leap is in the air for half a second, so it is shot at three delays.

## Round 3: what changed (after run 20261221-000258-13280)

- **Bottlenose beak (bull and cow).** One tapering slab a jaw instead of two boxes; the lower jaw is paler, shorter and narrower and sits up inside the upper one, whose
  lower edge is the mouth line. The line runs on over the cheek and turns up below the eye (eye half a voxel higher and further back). No bridle line any more.
- **Upright seams (bottlenose and both calves).** They were the hidden tongues of round 2: 0.025 proud, a strip of half texels each side of a joint. There the sections
  now just meet, and two sunken plugs a joint fill it when it bends. Dall's adults keep their tongues: their shapes and skins are unchanged to the byte.
- **Tones.** A flank turned to the taper came out about 10 to 20 % darker in the game than the straight one beside it; its paint is lighter by half the sideways part of its
  normal. Blaze and rake marks are at half strength. Bands blend over a row of texels on the calves; the fetal folds (the pale squares) are gone; the Dall's calf's
  patch slides from grey to white over two rows.
- **The pale strip on the Dall's back in s03** is the dorsal fin's frosted trailing edge, seen from above. It is on the real animal: kept.
- **Sea shots.** The held animals were not at the surface: they had sunk 2 to 9 m and drifted off by the shutter. Now a fresh animal, back 0.7 m deep, shot about half a
  second and a second after it is put in; camera 4 m further back, aimed 1 m under water, fov 34, at 12:00.

## Round 4: the calves (after run 20261221-002545-16283)

Adults unchanged to the byte. Seen offline only; the short scenario `fauna2-dolphins-calves.yaml` (wolf, both calves, side and three-quarter front) judges it.

- **Dall's calf.** Flank patch in whole texels: it climbs one, two, three rows behind the flipper, steps down to a point on the tail side and runs into the white belly; crisp, only its rim a
  shade greyer. No light strokes on the flank, half the grain. Eye: one black texel, a texel further back, in a ring a little lighter than the skin; no glint. The tail stock's middle is as
  tall as it can be next to the loin's, so the loin no longer ends in a tall dark edge.
- **Bottlenose calf.** The adults' beak at calf size: one tapering slab a jaw, the mouth line between them ending below a black eye; no lid, no bridle.
- **Both.** Sections meet with no overlap at all: 0.05 of a voxel was still two pixels at this distance, the dark slits.

## Integration (coordinator)

**Behaviour.** The entities use only what the orca uses (`EntityAgent`, habitat Underwater, wander at two light levels, short idle tasks for the moments,
`stayclosetoentity`, `fleeentity`). New against the orca: they flee from `orca-male` and `orca-female` within 24 blocks, breathe every 6 to 18 s, turn three times as
fast. No C# is needed to run. What existing code does not give: porpoising (leaving the water while travelling), riding a boat's bow wave,
a whole group turning together. All optional.

**Spawn rows** (`OwnFauna.cs`, `Sea = true`, MinM and MaxM 0 as the orca's):

| prefix | boxes (south, north, west, east) | sea floor | herd | climate |
|---|---|---|---|---|
| `dallsporpoise-` | WholeCoast 32.5, 49.0, -126.0, -117.1 | 25 to 500 m | 3 +/- 2 cows with companions, at most 8 | any |
| `bottlenosedolphin-` | 32.5, 34.6, -121.0, -117.1 and 34.6, 38.3, -123.2, -120.4 | 5 to 60 m | 4 +/- 2 cows with companions, at most 10 | mean over 8 C |

Dall's lives along the whole coast, scarcer south of Point Conception. The coastal bottlenose keeps within about a kilometre of shore from San Diego to north
of San Francisco. These ranges are from general knowledge, not from a source fetched for this round. Temperature, rain and forest are otherwise irrelevant at sea.

**Other C# and tables.** `OrdinaryFauna.cs`: `Factors` rows (suggest 0.8 for both), the `IsWhale()` prefix list and `WhaleDepths` (25 to 500, 5 to 60);
`Census.cs` type filter; `DensityPlan.cs` note. Size class: medium (sheep to deer).
`tools/assets/biorealms.json`: Dall's `pacific nearctic`, `pacific palearctic`; bottlenose as the orca's list (it lives in all warm and temperate seas).
**Zoo.** Same treatment as the orca (`config/zoo.json`; `ANIMAL_TOO_BIG` in `make_zoo.py` if there is no sea tank: 3 m would fit a large pool at least 4 deep).
**Lang.** Run `merge_lang.py`.
**Drops** (bull, cow, calf): Dall's red meat 6, 5, 1.5; fat 3, 3, 1; bone 3, 2, 1. Bottlenose red meat 8, 7, 2; fat 4, 3, 1; bone 4, 3, 1. Orca bull for
comparison 18, 8, 8. Health 22, 18, 8 and 28, 24, 10. They flee when hurt and never attack.
