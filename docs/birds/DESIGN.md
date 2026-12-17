> **History.** This is the design of the standalone Birds mod (VS Birds), kept as written. Since 2026-12-11 the birds are part
> of Real World Asset Pack (docs/birds/README.md): asset domain `realworldassets`, birds only in Real World worlds, `/rw birds`
> instead of `/birds`, no AmbientsBird support (every species has its own openly licensed recordings), code in
> realworldassets/src/Birds, tools in tools/birds. Paths and AmbientsBird notes below are those of the standalone mod.

# Birds: design

Vintage Story 1.22.7 code mod (modid `birds`, name "Birds", author eXception386). Physical, naturally behaving wild
birds: they perch, forage, fly, flock, flush from people and gunfire, sing, and can be hunted. It is the visible half of
AmbientsBird (which only plays birdsong) and starts with the birds of Oregon.

Decisions taken with the user on 2026-12-03:

| Question | Decision |
|---|---|
| Relation to AmbientsBird | Standalone. AmbientsBird optional: when installed, species it records sing its recordings from the visible bird. Its files are CC BY-NC-SA, so they are never bundled, only played from the `ambientsbird:` domain. |
| Interaction | Wild and huntable (arrows, thrown stones, slings, Modern Arsenal birdshot). Drops: vanilla feathers, poultry meat for large birds. Server option `Invulnerable` turns them into pure ambience. |
| Wave 1 roster | ~20 species covering every behaviour archetype (below). |
| Name / modid | "Birds" / `birds` (free on the ModDB). |
| Wingspan | Supported, data-only (see Integrations). |
| Modern Arsenal | Gunshots and explosions flush birds through MA's `modernarsenal:noise` event (no assembly reference). |

## Wave 1 roster

Research per species: `docs/research/species/<code>.md` (measurements, measured plumage colours, behaviour numbers,
sources); reference photos: `docs/refs/<code>/` with attribution in `refs.json` (modelling references, never shipped).
Roster ranking and later waves: `docs/research/oregon-roster.md`. Other bird mods: `docs/research/vs-bird-mod-landscape.md`.

| Code | Species | Archetype | AmbientsBird voice |
|---|---|---|---|
| american-robin | American Robin | medium-passerine (ground hopper) | – |
| varied-thrush | Varied Thrush | medium-passerine (forest floor) | ixoreusnaevius |
| swainsons-thrush | Swainson's Thrush | medium-passerine (understory, summer) | catharusustulatus |
| spotted-towhee | Spotted Towhee | medium-passerine (ground scratcher) | – |
| dark-eyed-junco | Dark-eyed Junco (Oregon) | small-passerine (ground flock) | – |
| black-capped-chickadee | Black-capped Chickadee | small-passerine (canopy gleaner) | – |
| ruby-crowned-kinglet | Ruby-crowned Kinglet | small-passerine (hyperactive gleaner) | corthyliocalendula |
| red-winged-blackbird | Red-winged Blackbird | medium-passerine (marsh, flocks) | agelaiusphoeniceus |
| western-meadowlark | Western Meadowlark | medium-passerine (grassland, post singer) | – (AB's Eastern is wrong) |
| stellers-jay | Steller's Jay | corvid | – |
| canada-jay | Canada Jay | corvid (approaches people) | perisoreuscanadensis |
| american-crow | American Crow | corvid (flocks, walks) | – |
| northern-flicker | Northern Flicker (red-shafted) | woodpecker (trunk + ground) | – |
| annas-hummingbird | Anna's Hummingbird | hummingbird (hover) | – |
| mallard | Mallard | waterfowl | – |
| great-blue-heron | Great Blue Heron | wader | – |
| red-tailed-hawk | Red-tailed Hawk | raptor-soaring | – |
| turkey-vulture | Turkey Vulture | raptor-soaring (dihedral teeter) | – |
| great-horned-owl | Great Horned Owl | owl | – |
| northern-saw-whet-owl | Northern Saw-whet Owl | owl (small) | aegoliusacadicus |

Entity codes: `birds:<speciesid>-<form>` where speciesid is the code without hyphens (`americanrobin-male`,
`americanrobin-female`, `mallard-hen`, `stellersjay-adult`). Stable once released.

## Architecture

```
Birds/                    the mod: Birds.csproj, modinfo.json, assets/birds/
  src/Core                BirdsModSystem (registration, config, commands), BirdsConfig
  src/Species             SpeciesRegistry: loads assets/birds/config/species/*.json (one file per species, generated)
  src/Entity              EntityBird (EntityAgent subclass, StoreWithChunk = false), death/drops
  src/Flight              FlightBody: kinematic flight model (velocity, bank, pitch, flap/glide/bound/soar/hover), collision probes
  src/Brain               EntityBehaviorBirdBrain: per-bird state machine (server) + the activities below
  src/Brain/Activities    Perch, Ground (hop/walk/peck/scratch), TakeOff, Cruise, Land, Soar, Hover, Swim, Wade, Cling, Flush, Roost
  src/Flock               Flock (shared goal, boids offsets), FlockManager
  src/World               PerchFinder (leaves/branches/logs/fences/reeds/water surfaces), HabitatSampler (climate, forest, water)
  src/Spawn               BirdPopulationSystem: per-player population budget, species choice, group spawn and despawn
  src/Sound               BirdVoice: song/call scheduling, AmbientsBird bridge, wingbeat sounds (client)
  src/Integration         ModernArsenalNoise (event bus), Wingspan (data only, nothing in code)
tools/                    generators (Node/Python, no third-party packages besides Pillow): species data, shapes, textures, sounds, previews
docs/                     this file, research/, refs/ (photos), reference/ (decompiled game code, git-ignored)
```

### Why a custom state machine instead of vanilla `taskai`

Vanilla AI tasks (`AiTaskFlyWander`, the butterfly tasks) steer through `Controls.WalkVector` under
`controlledphysics`: no banking, no glide/flap rhythm, no landing approach, and every task re-plans independently. A bird
is one continuous motion (perch → take-off arc → cruise → approach → flare → perch) whose phases share velocity and
target. So:

- **Server**: `EntityBehaviorBirdBrain` owns the bird. In flight it integrates position itself (kinematic, no
  `controlledphysics`), probing blocks ahead with cheap ray steps; on the ground/perch it snaps to the surface it stands
  on. It sets the animation codes; the server is authoritative, clients interpolate (`interpolateposition`).
- **Client**: renders, plays voice and wingbeat sounds keyed off the animation state, and banks the model (roll from the
  synced yaw rate) so turns read as flight, not sliding.

### Flight model (per species numbers from the profiles)

State: position, velocity, yaw, pitch, roll (bank), flap phase. Parameters: cruise speed (m/s), max speed (flush),
turn rate, climb/sink rates, flight style:

- **bounding** (finches, chickadees, woodpeckers, flicker): flap burst then closed-wing ballistic dip.
- **direct flapping** (robin, thrushes, blackbird, jays, crow): steady flaps with short glides.
- **flap-glide** (crow, heron, owls): slow beats, long glides; heron with folded neck and trailing legs.
- **soaring** (red-tail, vulture): thermal circling (radius, sink, climb in sun), vulture dihedral teeter (roll noise).
- **hover** (hummingbird): zero-speed hold, darting translation, display dive.
- **waterfowl** (mallard): fast direct flight, near-vertical take-off from water, splash landing.

Take-off: short climb at steep pitch toward an open direction (probe for clear sky). Landing: pick the perch, plan an
approach from below/behind, decelerate, flare (wings spread anim), snap. Obstacles: probe 3 rays (ahead, ahead-up,
ahead-side) each tick in flight; turn away/climb; if stuck, teleport-free fallback = hover-climb straight up.

### Behaviour (activities)

Each species has weights per activity, time of day and season:

- **Perch**: idle with look-around, preen, sing (song bouts at dawn/evening), alert posture when a player nears.
- **Ground forage**: hop (passerines) or walk (crow, meadowlark, flicker, dove), peck/probe, towhee double-scratch.
- **Glean**: kinglet/chickadee: short hops and flutters among leaves (stays inside the canopy volume).
- **Cling**: woodpecker on trunk sides, hitching upward, drumming.
- **Hawk insects / flycatch**: short sallies from a perch (later species).
- **Soar / perch-hunt**: raptors circle high; red-tail sits on snags/posts and stoops on small creatures (cosmetic or real prey, config).
- **Swim / dabble / upend** (mallard); **wade / stalk / strike** (heron).
- **Roost**: diurnal birds go to cover at dusk; owls become active at night (and roost by day, hidden in conifers).
- **Flush**: player (sneaking halves the distance) or creature closer than the species' flush distance, being hit,
  a Modern Arsenal shot/explosion within its noise radius, a thunderclap/explosion: flee to cover or far away; flocks
  flush together (one bird spooks → neighbours follow within a few ticks).
- **Weather**: shelter in canopy in heavy rain/storms, less singing; temporal storms: silent, flee.
- **Mobbing** (later): jays/crows harass owls and hawks.

### Flocks

Flock = a group with one shared goal (forage patch / roost / destination) and boids steering (separation, alignment,
cohesion) around it. Juncos, blackbirds, crows, mallards flock; robins loosely; owls, hawks, heron solitary.

### Spawning and population

Custom server system, not vanilla `spawnconditions` (birds need canopy spawns, flocks flying in, time of day and
seasons):

- Every ~10 s per player: count birds within 96 m; if below the budget (config, default 24 per player, shared between
  nearby players), sample a spot 32-80 m away out of the player's view, read climate (temperature, rain, forest density,
  water, altitude, season, hour), score each enabled species by its habitat curve × season × activity, pick one, spawn
  a group of its typical size perched in suitable spots or arriving in flight from beyond render distance.
- Birds have `StoreWithChunk = false`: they never pile up in saves. Beyond 128 m from every player they despawn.
- Real-world mapping: VS climate (temperature at sea level, rainfall 0..1, forest 0..1) maps onto the species ranges
  given in each profile; Oregon "west of the Cascades" ≈ mild + wet + forested, "high desert" ≈ dry + open.

### Models, textures, animations

Generated, not hand-made (as in Modern Arsenal): `tools/modelgen` builds each species from an archetype rig
(passerine, corvid, woodpecker, hummingbird, raptor, owl, duck, heron) with the species' measured proportions;
`tools/texgen` paints each species from its plumage map (measured hex colours from the profile, patterns: streaks,
bars, spots, wing bars, eye rings). One animation set per rig (idle, look, preen, sing, hop, walk, peck, scratch,
flap, glide, bound, soar, takeoff, land, hover, swim, dabble, cling, drum, die). Previews: `tools/shapepreview`
(orthographic renders) next to the reference photos.

Scale: vanilla's unused tree sparrow and hawk shapes (1.22.7 files, not referenced by any entity) and the hen show
the house style: cuboids plus many small rotated pieces, 2 px per voxel textures, small birds exaggerated ~3.3x
(tree sparrow: 7.3 voxels for 14 cm), mid-size ~1.9x (hawk: ~15 voxels for ~50 cm), hen ~1.6x. Our readability
curve is anchored to those: displayed length = real length × k, k = 3.5 at ≤ 9 cm, 3.3 at 14 cm, 1.9 at 50 cm,
1.6 at 60 cm, 1.26 at 1 m, 1.2 at ≥ 1.4 m (piecewise linear in log length; tunable per species). A standing great blue
heron (k 1.24) is ~1.45 blocks tall, about 0.8 of a player.

### Hunting and drops

Health from mass (2-20 HP). Drops: `game:feather` 1-3 (small birds 1), `game:poultry-raw` for mallard/large birds,
nothing for owls/vultures beyond feathers. Arrows and stones hit normally; hitboxes are slightly larger than the model
to keep small birds huntable. `Invulnerable` option: no damage, arrows pass harmlessly, still flush.

### Sounds

- Voice: per-species song and call sets. Order of preference: AmbientsBird recording (when that mod is installed, by
  key), then our own openly licensed recordings (CC0 / PD / CC BY / CC BY-SA from Wikimedia Commons and xeno-canto
  copies there, fetched by a script, edited with ffmpeg, credited in CREDITS-SOUNDS.md), then a generic call.
- Non-vocal: wingbeat flutter (synthesized per size class), take-off whirr, flicker drumming, hummingbird hum, mallard
  wing whistle, splash.
- A bird singing suppresses nothing in AmbientsBird (its ambience stays as is); later we may relocate AmbientsBird's
  per-chunk song of a species to a nearby visible bird of that species (Harmony, optional).

## Integrations

- **AmbientsBird** (optional, client): `ModLoader.IsModEnabled("ambientsbird")` → voice tables use
  `ambientsbird:sounds/<latinname>[N]` for the species listed above.
- **Heartwood: Wingspan** (optional): ship `assets/wingspan/config/species/birds.json` (its species format,
  `entityCodes: ["birds:americanrobin-*"]`, our sound paths) and `assets/birds/patches/wingspan.json` adding the
  `wingspan-bird` tag (with `dependsOn: wingspan`). Wingspan's own ambient flocks only use species listed in its
  settings, so it never spawns or steers our birds; its journal, field guide and observation work on them. Its
  `wingspan.feederuser` behaviour is NOT added (it would fight our brain).
- **Modern Arsenal** (optional, server): `RegisterEventBusListener` on `modernarsenal:noise`; birds within
  `radius` (× species sensitivity) of `x,y,z` flush; suppressed shots scare at a third of the radius.
- **Other bird mods** (Critters Pack, Flocks, Crow Bros, More Animals): coexist; config `YieldToMods` lets a species of
  ours not spawn when a listed mod with the same species is installed (default: yield mallard to Flocks).

## Config (`ModConfig/birds.json`, server)

`Enabled species` (per species true/false), `BirdsPerPlayer` (24), `DensityMult`, `Invulnerable` (false),
`FlushMult`, `ArsenalNoiseFlush` (true), `YieldToMods`, `DebugOverlay`. Client: `VoiceVolume`, `WingbeatVolume`.

## Phases

1. **Foundation**: project, build, boot test; species data pipeline; one rig (passerine) + American Robin end to end:
   spawn, perch, forage, fly, land, flush, drops, sound. In-game check.
2. **All rigs and wave 1 species**: model/texture generators, per-species tuning, flocks.
3. **Integrations**: AmbientsBird voices, Wingspan data, Modern Arsenal noise, own sound pack.
4. **Polish**: performance (budget, tick LOD for far birds), config UI, handbook pages, ModDB page.
