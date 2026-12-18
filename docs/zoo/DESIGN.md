# The Real World zoo: design

Status, 2026-12-16: built and shipping in Real World Asset Pack 0.900.0-pre.1. The first design of 2026-12-13 (stages 1-3) was expanded on 2026-12-14 (section 12), re-laid as an organic site on 2026-12-15 (section 13) and polished (section 14); where sections 2 and 12 describe a loop, strips or slots, section 13 replaced them. Players build it from the cheat menu's Extras tab (**Create a zoo here**, then **Confirm the zoo**) or `/rw zoo build` and `/rw zoo build confirm`; all zoo logic is in the Asset Pack, and the main mod only offers `RealWorldUi.AddMenuButton`. The coyote stands in the zoo only when Fauna of the Stone Age's Caninae is installed, and the zoo's wild horses are our own horse (Equus support was removed 2026-12-15). The zoo stays generated: `tools/assets/make_zoo.py` writes
`config/zoo.json`, and `/rw zoo build` lays it out in code. Hand-tuned templates set the look of the buildings, gates,
barriers and displays. A new species in the mods appears on the next build, with its sign, bed, enclosure or statue.

## 1. Zones

Seven zones, laid out roughly like a map of the West Coast with north up. The Cascade and Sierra spine is the raised
centre, with the main loop running around it.

| Zone | Habitats (zoo.json) | Our animals | Vanilla animals that really live there | Vanilla plants and fungi |
|---|---|---|---|---|
| **Pacific Coast** | coast | Steller and California sea lions, harbor and elephant seals (the pool) | Pacific salmon and sturgeon (`fish-saltwater`) in the pool | eelgrass (`seagrass`), seaweed |
| **Northwest Forests** | rainforest, westconifer, wetland | cougar | black bear, Roosevelt elk (`deer-elk`), Columbian white-tailed deer (`deer-whitetail`), raccoon, coho salmon and rainbow trout (`fish-freshwater`, wetland pond) | deer fern, bracken (`eaglefern`), horsetail, bog cranberry (westside lowland bogs, wetland), ghost pipe (white), water crowfoot, chanterelle, fly agaric, king bolete, lobster mushroom, Oregon reishi |
| **California** | oakwood, chaparral, redwood | coyote (Fauna of the Stone Age's Caninae when installed; ours was removed 2026-12-14) | (tule elk is the same vanilla model as the elk; noted on the elk's plaque) | California black walnut (vanilla walnut tree), California poppy (`goldenpoppy`), lupine (blue, purple), yarrow |
| **Sierra & High Country** | sierra, subalpine | hoary and yellow-bellied marmots, pika | grizzly (`bear-brown`, returned 100 years on; North Cascades today), mountain goat (`goat-mountain`), Sierra Nevada red fox (`fox-red`) | arnica, lupine (white), morel, huckleberry (vanilla blueberry bush) |
| **Great Basin & Eastside** | eastpine, steppe, playa | wild horses (pasture) | moose (NE Washington), gray wolf (`wolf`), honey mushroom (the Blue Mountains' giant one) | yarrow |
| **Deserts** | desert, oasis | burros | desert bighorn (`sheep-bighorn`), black-tailed jackrabbit (`hare-jackblack`) | barrel cactus, saguaro (the few in California on the Colorado River) |
| **Reclaimed Lands** | disturbed | (none of ours) | feral hog (`pig-eurasian`), persisting after 100 years | Himalayan blackberry, foxglove, gorse (`westerngorse`), dyer's woad, chicory, death cap (under the planted oaks) |

The vanilla picks are in a table in make_zoo.py (`VANILLA`: code, zone, a one-line reason). They are only species that
grow or live in the represented region, or that persist there as invasives (the native-plants rule). Vanilla assets with
no regional counterpart are left out: the European wolf model stands in for the gray wolf, but there are no hyenas,
gazelles, muskox or pudu.

Reclaimed Lands has no exhibit of its own: its plants are shown in the Plant Conservatory like every other zone's. The
forecourt outside the grand gate is a plain paved lot, smooth asphalt with the drive running through it (the user,
2026-12-16: no beds, no signs, no trees, no wear; it replaced the old-lot-gone-feral forecourt with labelled beds).

## 2. Site map (about 400 x 400, north up, the build starts at the caller)

Drawn for a caller facing south: the caller stands at the forecourt's edge and the whole site lies ahead. The site rotates
to the caller's facing (4 cardinal directions, section 8): "north" in this map is always the caller's side. One character
is 5 blocks; one row is 10 blocks.

```
 u: 0         50        100       150       200       250       300       350      400
v0  +------------------------------------[ caller ]-------------------------------+
    |                 RECLAIMED LANDS  (feral lot: asphalt slabs, broom, hogs)    |
 30 |  ..........  ~~~~~~~~~~~~~~~~~~~ ==GRAND GATE== ~~~~~~~~~~~~~~~~~~~  ......  |
    | +----------+      +=========== ENTRY PLAZA (concrete) ===========+ +------+ |
    | |  HALL OF |      |                                    rail spur || PLANT| |
 60 | |  ANIMALS |======|   lawn islands, flag oaks, zone map    ||    || CON- | |
    | | (statues |      |                                        ||    || SERV-| |
 90 | |  by zone)|      |                                        ||    || ATORY| |
    | +----------+      +=====+  +---- WOOD & EARTH HALL ----+   ||====+ +------+ |
120 |                         |  | woodyard bays + geology   |<==++  (track end)  |
    |   NORTHWEST FORESTS     |  +---------------------------+     GREAT BASIN    |
150 |   rainforest  westconif.##########  MAIN LOOP (asphalt) ######## eastpine   |
    |   cougar  bear  elk     #                                   #   moose  wolf  |
180 |   [aviary]   wetland    #     SIERRA & HIGH COUNTRY          #   steppe       |
    |   pond: salmon, trout   #     (raised core: sierra grove,    #  [horse pasture|
210 |   raccoon  deer         #      subalpine berm +4..+8,        #   ha-ha]       |
    |-------------------------#      grizzly, goat, fox,           #   playa        |
240 |   PACIFIC COAST         #      marmots, pika; aviary)        #  [aviary]      |
    |   dunes, estuary        #                                    #----------------|
270 |   SEA LION COVE pool    #                                    #   DESERTS      |
    |   (rock haul-outs,      ##########################################  desert    |
300 |    glass panes on the rim)               CALIFORNIA             oasis pond     |
    |   [coast aviary]         oakwood   chaparral   redwood          burros        |
330 |                          coyote   [aviary]   (big trees)        bighorn       |
    |                                                                  jackrabbit    |
400 +-------------------------------------------------------------------------------+
     ===  asphalt main loop, 6 wide          ||  ballast + rail spur
     side trails (gravel, stone path slabs) branch off the loop into every exhibit and come back
```

- **Gate** (v about 30). Reclaimed Lands lies north of it; the gate opens onto the plaza.
- **Entry plaza** (concrete, about 120 x 70). The three halls face onto it: Hall of Animals on the west, the Plant
  Conservatory on the east, and the Wood & Earth hall on the south, facing the gate across the plaza (Ahwahnee-style,
  the plaza's centrepiece). The plaza has lawn islands with native trees and a zone map (signs).
- **Rail spur**: a ballast bed with `realworld:rail-ns` running from a buffer stop by the gate down the plaza's east side
  to the Wood & Earth hall's east end, with a buffer stop at each end and a log stack beside the track as a display.
  It is built track that shows the rail blocks, not an amenity: no station, platform, cart or extra building.
- **Main loop**: asphalt, 6 wide, with `roadslab-asphalt` curbs where it meets the lower ground. It leaves the plaza at
  its south-west and south-east corners, rings the Sierra core (about 170 x 140), and passes every outer zone clockwise:
  Northwest Forests, Pacific Coast, California, Deserts, Great Basin & Eastside, then back past Reclaimed Lands.
  The loop is about 700 blocks long, around 3 minutes on foot.
- **Side trails**: gravel or `stonepathfullslab`, 3 wide, from the loop into each exhibit and back. Each trail ends in a
  short loop or turnaround, so no trail is a dead end that needs backtracking. Every exhibit has one trailhead on the
  main loop.
- The real sizes come from the content. The site map is the topology; the code sizes each zone's sector from what it
  holds and then packs the exhibits in (section 8).

## 3. Exhibits, enclosures and barriers

An **exhibit** is one habitat: its ground, water, trees, snags and native planting, scattered naturally (not in rows), with
a tree sign per species beside the trail. The rows-and-beds version of each habitat's plants moves to the Conservatory.
The animal enclosures and the zone's walk-through aviary sit in or beside their exhibit.

Every enclosure is a polygon, usually a rectangle with cut corners. Each side gets a barrier style. The visitor sides get
the see-through styles; the back sides get the cheap tall ones. Every barrier is also topped with a hidden line of
`game:meta-collider`, 3 high, along the animal side of the barrier. It is an invisible full-collision block (render
pass "meta", see the check below). The visible barrier is the look, and the collider is the guarantee. Animals never get past it, even with a pathfinding quirk or a jump onto a slab.

| Style | Cross-section (visitor on the left) | Used for |
|---|---|---|
| **Ha-ha ditch** | path, then a 2-deep ditch with a vertical river-stone retaining wall on the visitor side and a 1:1 grassed slope up on the animal side | grazers: horses, burros, elk, deer, moose, bighorn |
| **Rock wall** | drystone (`drystone-<rock>`) or cobble, 3-4 high, mossy and lichen variants, boulders (`looseboulders`) at the foot | the back sides of all enclosures; predators' back sides 4 high |
| **Moat** | a 3-deep dry moat with vertical walls on both sides, the visitor rim a 1-high cobble kerb with a log rail | bears, cougar, wolf |
| **Glass viewing window** | a 5-7 wide bay set into a rock wall: a cobble sill 1 high, glass panes (`glass-plain` panes) 2 high, a log lintel, a `plankslab` roof | predators and small mammals, at the trail's viewing spot |
| **Low rock garden** | a 1-high stone kerb with glass panes 1 high on it, the ground inside sunk 1 | marmots, pika, raccoon, jackrabbit, fox, coyote |
| **Pool** | saltwater 4 deep inside a rock rim. The rim's top sits 2 above the water. Rock haul-out islands. On the visitor side the rim carries glass panes at rim height, above the water only. Nothing is below the water line | the pinnipeds (Sea Lion Cove) |

- Animals are spawned on the dry ground of their enclosure, away from the barrier. The zoo's despawn stripping now runs
  again whenever an entity loads (section 7, persistence), so they stay after a server restart too.
- **Walk-through aviary**, one per zone, holding the zone's birds: a timber frame (log posts, `supportbeam` purlins), a
  `glass-plain` roof and upper walls, with a planted inside (the zone's snags, shrubs and perch posts, and a pool where
  the habitat has water). A double door (two fence gates with a 2-block vestibule) is at each end, and the trail runs
  through it. Birds use the existing captive brain (they never fly; the cage is the aviary's inside), so visitors walk
  among them.
- Fish swim in the coast pool and the wetland pond; they need no barrier.
- **Wetland boardwalk** (user-approved): the wetland's side trail crosses its pond as a short boardwalk loop. Plank slabs
  of our woods on Douglas-fir log posts set in the water, a low rail of fences, the deck a half block above the water.
- **Sierra overlook** (user-approved): a raised berm in the middle of the core (a granite outcrop with grassed terraces,
  about 8 high), reached by its own side trail from the loop's north leg between the two core exhibits, which climbs
  as a cobblestone stair cut into the berm. On top is a modest timber deck with a fence rail, looking over the whole
  zoo. It is not a tower.

## 4. The halls

All three are national-park rustic lodges: a river-stone base 2 high (cobble and `fanned` cobble, mossy at the corners),
heavy log posts on a 6-block bay rhythm with plank-stair knee braces, plank infill walls with glass-pane window bands,
`supportbeam` trusses inside, and shake roofs of red cedar `plankstairs` (cedar shakes are the real Timberline and
Ahwahnee roofs) with `plankslab` ridges and eaves. Each hall has a gabled entrance porch facing the plaza, with a timber
name board (wall signs). The woods are ours: red cedar for the roofs, Douglas-fir for the frames, ponderosa pine for the
walls, and white oak for the doors and display furniture. The stone is vanilla: granite cobble, andesite drystone and
basalt fanned cobble. A rig shot against a vanilla house checks it reads as vanilla.

### (a) Hall of Animals (about 100 x 50, long axis north-south)

- A central aisle 5 wide, with diorama bays on both sides, grouped by zone in loop order. A zone's bays share a back
  wall planted in its habitat ground, with a zone name board over the first bay.
- A **diorama bay** is 7 wide and 6 deep: a raised plinth (`polishedrockslab` edge, the habitat's ground on top, a
  shrub or plant of the habitat, a rock), the statue on it, and the front sign and plaque at the aisle edge.
  Big animals (horse, elk, moose, grizzly, elephant seal) get a double bay. Each species appears once: the adult male,
  plus the female where the sexes differ (sea lions, elephant seals, marmots, deer). A young one stands beside them where
  the mod has one.
- **Birds**: a bird bay per zone holds 4-8 perches (log stumps, snags, fence posts) at staggered heights, each with one
  bird and its own small sign on the bay's front rail.
- **Statues** are the real entities, frozen (section 7). About 75 in all: 11 mammal species of ours, 47 bird species,
  and about 12 vanilla species.
- **Light**: a clerestory window band and glass skylight strips in the roof between the trusses, plus **hanging lamps**
  (user-approved): vanilla iron lanterns hung on chains from the trusses, one per bay over the aisle, in this hall and
  the Wood & Earth hall. They are part of the hall template.

### (b) Plant Conservatory (about 100 x 45)

- A timber frame with a full `glass-plain` roof and upper walls: the glass-house wing of a lodge, with a stone base like
  the other halls. Daylight comes through the roof, so the plants grow and the room reads as a greenhouse.
- **Beds**: every plant block of zoo.json (about 110 now, plus about 20 vanilla), each in its own bed. A bed is 3 x 2:
  two plants on the soil it needs, plus a cell for the sign. Beds are grouped by zone, in loop order, along two long
  aisles. The soil comes from the plant's habitat ground (sand for the dunes, desert sand and gravel, forest floor, wet
  soil next to a channel of water for the wetland plants; the plant's `onBlock` if it has one). A plant whose placement
  check refuses the bed soil gets the fallback soil, with a warning in the build report, as today.
- Every zone section starts with a zone board. Wet plants sit along a 1-wide water channel down the aisle's side.

### (c) Wood & Earth hall (about 110 x 45)

- **Woodyard**: one bay per wood species (50 now), in the order of the tree roster. A bay is a 5-wide display wall:
  log, debarked log, log section and resin log stood up, then planks, slab, stairs, fence and gate, support beam, and
  leaves and branchy leaves on a shelf. The species' front sign and plaque (common name, scientific name, real uses, in
  game) stand at the bay. The bays run in two rows, back to back down the hall's middle and along both long walls.
- **Geology floor**: the 88 rock, gravel, sand, soil and volcanic slabs set into the floor as a labelled tile grid, one
  tile and one sign each, grouped by family (rock, gravel, sand, soil, forest floor, volcanic).
- **Lamps**: hanging lanterns from the trusses, one per bay, as in the Hall of Animals.
- **Track end**: the rail spur ends at the hall's east wall, with a buffer stop and the log stack.

## 5. Signs and plaques

(The first design. The signs as built are in section 15.)

**The front sign** is a ground sign facing the reader's path, 4 lines of up to 14 characters:

1. common name (1-2 lines);
2. scientific name (1-2 lines; the genus is abbreviated if needed, e.g. "U. americanus");
3. for vanilla things only, the last line is "Vintage Story". Real World things have no source line.

**The plaque** stands beside it: an interpretive board, a 3-wide timber frame with a `plankslab` cap and three wall signs.
Each of the three panels is written at font 16 (the block's own is 20), which fits 6 lines of about 17 characters.
The font size goes through the sign block entity's `fontSize` tree attribute. This is verified in code (section 6) and
in game: in run 59483 the probe panels at 12, 14 and 16 all read at about 2 blocks, and 16 holds 6 lines.

**Panel order**: panel 1 is on the reader's left. The order comes from the reader's facing, not a fixed axis: the
board's "left" step is the reader's right-hand direction turned around (a reader facing south has east on the left).
The probe board in run 59483 put panel 1 at +x and so read 3, 2, 1 to a reader facing south; the plaque builder fixes
that.

**Fitting, never truncating**: every sign text is fitted on purpose. make_zoo.py wraps each text to its sign (front
sign: 4 lines of 14 at font 20; panel: 6 lines of 17 at font 16) and FAILS with a list of every text that does not
fit. A long habitat or zone name gets a short display name in zoo.json (`signName`, e.g. "Oak savanna" for "Mixed oak
savanna and woodland (Willamette valley, Klamath, California foothills)"). The builder never cuts a text silently: if
one does not fit at build time (a lang name, a new species), it drops to font 16, and if it still does not fit it is
listed in the build report's warnings.

**Placement**: a sign stands on the trail side in front of what it names, with a clear cell between it and any
planting, so plants never hide it (run 59483 had a pen sign behind flowers).

| Panel | Animals | Plants and trees | Woods |
|---|---|---|---|
| 1 | Range / Habitat | Range / Habitat | Range / Grows |
| 2 | Size / Diet | Size / Blooms or bark / Soil | Wood: colour, weight, rot resistance |
| 3 | Fun fact / In game (food, hide, stand-in for X) | Fun fact / In game (food, dye, stand-in) | Real uses / In game |

The text is data, not code: `tools/assets/zoo_info.json`, keyed by species, with the fields common, scientific, range,
habitat, size, diet, fact and role. A sub-agent drafts it from our species data (docs, lang, the vegetation and bird
configs) and I review it. make_zoo.py merges it into zoo.json and fits every panel to its lines. It lists the species
with no text yet. Those build anyway, with a "notes to come" plaque, so a new species never blocks the build.

**Worked example (ours):** Steller sea lion

```
front sign          panel 1               panel 2               panel 3
Steller sea         RANGE                 SIZE                  DID YOU KNOW?
lion                Alaska to central     Bulls 3 m, 1 t;       Bulls roar, not
Eumetopias          California coast      cows half that.       bark like the
jubatus             HABITAT               DIET                  California kind.
                    Rocky shores, sea     Fish, squid,          IN GAME: hide,
                    caves, offshore rocks octopus               fat, meat
```

**Worked example (vanilla):** black bear

```
front sign          panel 1               panel 2               panel 3
Black bear          RANGE                 SIZE                  DID YOU KNOW?
Ursus               Forests of all three  1.5 m long,           Often brown or
americanus          states, coast to      60-200 kg             cinnamon in the
Vintage Story       Sierra                DIET                  West, not black.
                    HABITAT               Berries, nuts,        IN GAME: hide,
                    Mixed forest, meadows grubs, salmon         fat, meat
```

**Source line, everywhere**: ONLY vanilla things get a source line ("Vintage Story"); our things say nothing there. This
holds for every sign the build writes: front signs, plaques, surface signs, zone boards, woodyard and geology signs.
The rule is enforced in one place: the sign text builder adds the line when, and only when, the code's domain is `game`.

**Surface signs**: a small ground sign wherever a path surface starts. It names the surface: "Asphalt road" for ours,
"Stone path / Vintage Story" for a vanilla one.

**Zone boards**: a name board at each zone's trailhead on the main loop and over its section in each hall.

## 6. Verified against the game (read only, G:\Games\Vintagestory, decompiled 1.21 DLLs)

- **`game:meta-collider` exists and is invisible to players.** assets/game/blocktypes/meta.json has the variant
  `collider` (code `meta-collider`, domain game) with a full 0..1 collision box and `renderPass: "meta"`. The client
  draws the meta pass only when `ClientSettings.RenderMetaBlocks` is on (ChunkRenderer: `poolsByRenderPass[6]` behind
  that check). The setting is forced off whenever the game mode is not creative (GeneralPacketHandler), so a
  survival player never sees it. Ray selection skips meta blocks unless the setting is on (SystemMouseInWorldInteractions,
  ServerSystemEntitySimulation), so it can not be targeted either. Creative players see it only if they toggle the
  `rendermetablocks` hotkey. The rig's creative client has it off by default; the probe shot shows a collider column
  beside a cobble one.
- **The sign `fontSize` is honoured.** BlockEntitySign.FromTreeAttributes reads `fontSize` (default the block's 20) and
  hands it to its BlockEntitySignRenderer. ToTreeAttributes writes it, so it reaches the client. The renderer sets
  `font.UnscaledFontsize = fontSize / GUIScale` when it generates the text texture, and the texture wraps at the
  sign's text width. The zoo sets it server side: ToTreeAttributes, set `fontSize`, FromTreeAttributes, MarkDirty.
- **The sign facing (the bug fixed first).** A ground sign's drawn direction is its block entity's `MeshAngleRad`, not
  its variant. Code-placed signs kept angle 0, which shows the text to the south, so every zoo sign showed its back to
  the visitors coming from the north. PlaceSign now sets both, as a player's placement does (vanilla
  BlockSign.TryPlaceBlock): the variant is the side away from the reader, and the angle is atan2(dx, dz) toward the
  reader.

**Shots** (the coordinator's framing rule): the camera stands on the path at eye height, 3-4 blocks back from its
subject, never inside leaves or plants. Every run gets shotcheck, and the shots are eyeballed before they are sent (the
zoo has no plates).

## 7. Freezing the statues

Server side, on spawn and again whenever the entity loads (the `OnEntitySpawn` and `OnEntityLoaded` events: a removed
behaviour comes back when the entity is loaded from the save):

- The entity carries `WatchedAttributes` `rwzoo` (it is zoo stock, as today) and `rwzoostatue` (with its pose: yaw and
  position).
- Every behaviour is removed (`ZooSiteHalls.Freeze`): it does not think, breathe, hunger, multiply, despawn, move or fall,
  and with no physics nothing pushes it, so the position set on the plinth holds. No behaviour of the asset pack is added;
  a statue is not made invulnerable.
- Animations: every animation but `idle` is stopped. Each species can name a pose animation in zoo_info.json (e.g. a
  marmot standing up), and the pose is held.
- Birds: the bird brain gets a "statue" mode, the captive mode with no moves (perched, no flight, no preening). It is a
  small code addition to BirdBrain beside StartCaptive. The bird assets (models, textures) are not touched.
- Live stock (pens, aviaries) gets the same reload handling, minus the freezing: on load, `despawn` is stripped again for
  any `rwzoo` entity.

## 8. Templates and generation

- **What is built:** only `gate` is a template file. The halls, barriers, aviaries, plinths, beds, woodyard, geology floor and portals
  are laid out in code (`ZooSiteHalls.cs`, `ZooSiteExhibits.cs`, `ZooSiteGrounds.cs`), and `zoo.json` holds `zones`, `habitats`,
  `excluded` and `stats`. The rest of this section is the first design.
- **Templates** are JSON files in `realworldassets/assets/realworldassets/config/zoo/templates/`: a palette (one character per block code, with
  placeholders `{frame}`, `{wall}`, `{roof}`, `{stone}`, `{rock}`, `{ground}`) and layers of rows from the bottom up,
  plus named anchor points (door, sign, plinth top). The loader rotates a template by 0/90/180/270 degrees with
  `Block.GetRotatedBlockCode`. I hand-tune the templates; a sub-agent can draft the large repetitive ones.
  - `gate`: the grand entry gate. Two river-stone pylons 5 x 5 x 9 with log caps and a timber lintel beam spanning 14,
    with a cedar shake roof over it, a name board ("Real World Zoo"), a 6-wide drive under it and walk-throughs beside.
  - `hall-bay`, `hall-corner`, `hall-gable`, `hall-porch`, `glasshouse-bay`: the hall modules. The halls are assembled
    in code from these, repeated along the length, with the roof stepped in stairs over the span.
  - `zone-portal`: a small timber arch with the zone name board, at each trailhead.
  - Barrier profiles: `haha`, `moat`, `rockwall`, `rockgarden`, `glasswindow`, `pool-rim`. Each is a cross-section
    extruded along an enclosure side, with corner pieces.
  - `aviary-bay`, `aviary-door`: the walk-through aviary modules.
  - `plinth`, `plinth-double`, `bird-perch`: the diorama pieces.
  - `bed`: the conservatory bed. `woodbay`: the woodyard display wall. `geotile`: the geology tile.
  - `plaque`: the 3-panel interpretive board. `surface-sign`: the small path-surface post.
- **Generation**: make_zoo.py adds `zone` to each habitat and new top-level lists: `zones` (name, order, sector hint,
  trail surface, edging), `vanilla` (animals, plants, trees, with zone and reason), `statues` (every animal species and
  its pose), `conservatory` (every plant with its soil), `woodyard`, `geology` and `info` (the plaque text). The coverage
  check stays: every block and entity of ours is placed, shown or excluded with a reason, and a statue or bed is
  required for each.
- **Rotation** (user-approved): the site plan is drawn in site cells (u, v) for a caller facing south. At build time
  each cell maps to the world by the caller's facing F (the cardinal direction nearest their look): v runs along F and
  u along F's left hand, with the caller at the forecourt's middle. Block codes turn by the same quarter turns. A
  sign's reader side turns too, and plaque panel 1 goes on the reader's left whatever the facing.
- **Layout in code** (ZooPlan grows into ZooSite): fixed topology (the map above), sector sizes from content, then
  per sector: exhibits packed along the sector's loop edge, each with a trailhead and a side-trail loop. The enclosures
  sit on the trail's far side, with their see-through barrier facing the trail. The aviary sits where the trail turns.
  Signs always face the trail they stand on: PlaceSign takes the reader's side, and the text faces that side.

## 9. Build time and chunk loading

- The site is about 400 x 400 plus a 16-block margin, so 14 x 14 = 196 chunk columns. Each step asks for the columns it
  needs and adds them to the server's list of kept-loaded columns (the internal `forceLoadedChunkColumns`, found by
  reflection: the public `ChunkLoadOptions.KeepLoaded` cannot be undone without unloading the column), so the server
  does not drop one between two steps (the existing zoo lost aviaries that way). They are let go when the build ends. If
  the field is not found (a game update renamed it) the build is refused with a message and nothing is changed.
- The build runs as a queue of steps on the main thread, one step per 50 ms tick callback, each step at most one
  32 x 32 tile or one structure:
  1. ground: a tile a step (196 steps). Flatten to the caller's ground level, fill below, and clear above. The clearing
     height is 40 by default and 110 only in the tall-tree sectors. On the organic site the fill reaches down to the land
     (up to 200 blocks) and is granite under the habitat's top four layers: a site on a slope stands on it, and sand or
     gravel fill there (the coast, the desert, the subalpine) fell away and took the coast's crabs and turtles with it.
  2. paths and the rail: a tile a step.
  3. exhibits: ground patches, water, then trees (a few trees a step, since tree growth is the slowest part).
  4. barriers and aviaries: a structure a step.
  5. halls: a bay a step.
  6. signs and plaques.
  7. stock: the animals, birds and statues, last (no entity sees a half-built barrier).
- Estimated total: 3-6 minutes, with progress messages every 10 %. `/rw zoo build` refuses while a build runs; `/rw
  zoo clear` removes everything above the build level (not the ditches, pools and flattened ground below it), see section 16.
- `/rw zoo tp`: `gate`, `plaza`, `overview`, `halls|animals|plants|wood`, `<zone>` (its trailhead), and `<habitat>
  [entrance|trees|pens|aviary|inside|top]` (kept from today, now inside the zones).

## 10. Build stages and the shots for each

1. **Skeleton**: ground, loop, side trails, plaza, gate, rail spur, surface signs, the Sierra berm with the overlook
   trail and deck, and the site rotation. Shots: aerial overview, gate from the forecourt, plaza from the gate, a surface
   sign close-up, the overlook, and one rotated build (gate facing the caller, signs readable from their trails).
2. **Exhibits and barriers**: every habitat with trees and planting, every enclosure with its barrier, the aviaries, the
   stock, the wetland boardwalk. Shots: one exhibit per zone, the boardwalk from its trail, a ha-ha, a moat, a glass window, Sea Lion Cove, inside an
   aviary, and the escape check (each enclosure 2 minutes later, from above: every animal still inside).
3. **Halls**: the three buildings with their hanging lamps, then their contents. Shots: each hall's exterior from the plaza, each interior down
   its aisle, a diorama close-up, a conservatory bed row, a woodyard bay, the geology floor.
4. **Signs and plaques**: shots of a front sign and plaque pair, ours and vanilla, at reading distance.

## 11. Risks

- **meta-collider visibility**: if it renders in the rig's view, the fallback is the visible barriers alone, built a
  block higher (ha-ha 3 deep, rock walls 4). It is checked in the first stage-2 shot.
- **Entity load**: about 160 live animals and birds plus about 75 statues in a small area. Frozen statues without AI
  or physics cost little. If the server tick suffers, the live herds shrink (one family per colour group for the
  horses).
- **Escapes and drowning**: pinnipeds leaving the pool (the rim is 2 above the water plus the collider), animals
  stuck in a ha-ha (the animal-side slope lets them out). The stage-2 escape check catches both.
- **Tree crowns over paths and roofs**: crowns are allowed for by size class (as ZooPlan does now), with a 2-block margin
  to trails and halls. The tallest (redwood, sequoia) stand in the sector interiors.
- **Build time and the server watchdog**: every step is small (tile-bounded). Tree growth is metered a few per step.
- **Clear**: clearing removes what stands above the build level, in steps. The ponds, ditches, streams and the flattened
  ground stay (a rebuild flattens and digs over them again).
- **Scope creep**: no tower, underwater viewing, benches or cafe. The one overlook, the boardwalk, the hall lamps and the
  rotation are the four user-approved additions.
- **Rotation**: every block with an orientation (stairs, logs, rails, fences, signs) is turned with the site through
  `Block.GetRotatedBlockCode`, with a by-hand swap for the `-ns`/`-we` axis blocks it does not cover. The rotated build in
  the stage-1 shots checks this.

## 12. The expansion (user's request, 2026-12-14)

The user asked for a zoo that feels real: more landscaping, scenic paths, a logical layout, every plant and animal that can
spawn in the represented habitats (ours, vanilla's and the supported mods'), animals that ignore visitors, no wild animals
round the zoo, and a tall wall round it.

- **Who lives in the zoo** (`ZooFauna.cs`): at build time the zoo reads the spawn conditions as they stand in the world
  (vanilla's after `Wildlife` edited them, the animal mods' as `ModFauna` let them in) and matches them against each
  habitat's reference climate (zoo.json `clim`: temperature, rain, forest, elevation; make_zoo.py writes it). Each species
  goes once, to the habitat whose climate suits it best; what zoo.json already places (ours, `vanillaContext`, `modAnimals`)
  stays put. A vanilla animal must really spawn in one of the habitats; a mod's species is let in somewhere on the West Coast
  by ModFauna's rows, so it goes to the closest climate even when none passes outright. Monsters (dark spawns) and tamed
  variants (Caninae's semi-tamed wolf) are not wildlife. Vanilla's reef fish spawn only inside coral, which a Real World world
  never has (UnderstoryPass drops the reef patches), so they are left out; a vanilla fish must fit its water's height as well as
  its temperature (vanilla's fish spawn only in water at or below the sea, so the inland ponds get only what really lives there). The build report gives the count; the server log lists every species and where it went (`[zoo] fauna:`), so a
  vanilla animal that spawns where it should not (a Wildlife matter) shows up there.
  - land animals: their own enclosure; the small ones (under half a block: frogs, newts, salamanders, mice, snails, crabs,
    squirrels, chipmunks) share one **terrarium** per habitat, with a sign per species round it;
  - water animals (fish, turtles, frogs): the habitat's pond or water strip of the right water, a sign per species two or three
    cells from the water; frogs and turtles may sit on the bank (their keeper box is the pond and two cells round it);
  - birds that are not ours (a flying AI task, or a bird by name: the Critters Pack's swans and waxwing only walk and swim, and
    walked off from a pond and over a pen fence in the first run): the habitat's walk-through aviary;
  - a crab: the coast, whatever its climate fit;
  - butterflies: the Plant Conservatory, which becomes the **butterfly house**.
- **Vanilla plants** (make_zoo.py): vanilla's block patches that still run in a Real World world (UnderstoryPass's dropped
  lists are parsed from the C#) go to the habitats whose climate passes their limits, up to 16 per habitat, each at least
  once. The Conservatory shows every plant once (about 200 now). Shelf fungi (they need a trunk) are not shown yet.
- **The Hall of Animals**: two galleries, four rows of plinths 5 apart, 4 apart when 5 leaves too few places (about 70 or
  90 statues), the door corridor between the galleries. Both halls on the plaza's sides are 36 deep.
- **The perimeter wall** (`ZooSiteGrounds.cs`): a river-stone base 2 high under a Douglas-fir log palisade, 6 high in all,
  stone piers every 8 cells capped with a slab. Its front run leaves the gate's wing walls and goes to the site's edges, then
  it rings the site; the gate is the only way in. The paved forecourt lies outside it, as the lot in front of a zoo.
- **The loop's verge** (`ZooSite.Verge`, 5 cells each side of the asphalt): lawn, a staggered avenue of young trees of the
  nearest exhibit's own species, clumps of its shrubs and wildflowers, a boulder here and there; the chamfers stay open lawn
  for sight lines. The exhibits and enclosure strips start past it.
- **The forecourt**: a plain paved lot, smooth asphalt from edge to edge with the drive through it; nothing planted.
- **Signposts** where the plaza's connectors meet the loop, naming the zones each way (the map board stays on the plaza).
- **Calm stock** (`ZooWild.cs`): every AI task aimed at another entity (flee, seek, attack, look at, stay close) is taken out
  of a zoo animal's task list on spawn and on every load, so it wanders, idles, grazes, eats and sleeps as if nobody were
  there. The pinnipeds lose their run-to-the-sea task, and their haul-out ignores visitors in the zoo. Captive birds already
  ignored players. `/rw zoo check` counts any zoo animal still aimed at others ("not calm", must be 0).
- **The wild-free zone**: no natural animal within `ZooBuilder.WildFreeRadius` (64) blocks of the site. The spawner's tries
  there are refused (OnTrySpawnEntity) and the keeper's 3 s sweep removes loaded wild animals inside. Players' animals (owned,
  tamed, bred), traders and other people, monsters and butterflies are left alone, and so is an animal that spawns inside the
  zone after the spawner refused natural spawns there (a command's `/entity spawnat`, a creature item, a mod): it is marked
  `rwzoovisitor` as it spawns (a peer's bobcat test on the plaza lost its subject to the sweep, 2026-12-14). `ZooBuilder.InWildFreeZone(x, z)` is
  public for the bird population to skip the zone. `/rw zoo check` reports the wild animals in the zone ("wild in the zone").
- **The path survey** (the build's last step): every path cell should be open above its surface; a chunk column where more
  than three quarters are not is named in a warning with the block found there ("the build may not have taken there"), and a
  site sign with no room names the block in its way. Run 3 (2026-12-15) found every sign in one chunk column of the south
  row's redwood-desert seam blocked; run 4 named the cause, the column back to bare sandstone (regenerated). The server had
  unloaded it between two steps, and the next step's load was served before the unload's save was written. The fix: the
  site's chunk columns are kept loaded while it builds (the server's force-loaded list) and let go when it ends.
- Not added (the user's earlier choices stand): benches, a cafe, a tower, lamp posts along the paths.

## 13. The organic layout (user's request, 2026-12-15)

The user asked for a more refined layout with curves and themed areas, like a theme-park zoo map, and chose (asked in two
rounds): an organic web of paths; fully organic shapes (curved areas, enclosures fitted to the land, a wall that follows
the outline); theming by shaped terrain and water only (no landmark buildings, no themed entrances); an entry plaza
fountain as the only new amenity; the seven zones kept as organic areas; the halls near the entry; the site grown as
needed (about 400 x 470 now); the overlook kept on a real hill. It replaces the loop, the strips and the slots of
sections 2 and 12 (the halls, the forecourt, the wall's build, the enclosures' barriers and everything in section 12 but
the loop's verge and the signposts stand).

- **The plan** (`ZooSite.cs`, pure arithmetic, deterministic): the body's area is the habitats' needs (enclosures, aviary,
  water, beds, trees, lawn round them) times 1.32 for the paths; its outline a rounded square (superellipse, n 2.6) warped
  by noise and smoothed together with the entry band (gate run, plaza, halls, rail) into one shape. The zones are a warped
  power diagram over the body, each zone's area balanced to its habitats' needs, seeded like the map of the West (the
  coast west, the basin east, the deserts south-east, California south-west, the forests north-west, the Sierra in the
  middle); each zone's habitats the same inside it, along its long axis. A stray piece of an area joins its neighbour.
- **The paths**: the main paths (asphalt, seven wide) on the zones' borders, round the body twelve cells inside the wall
  and along the entry band's edge, with three ways down from the plaza (south, south-west, south-east) routed round the
  halls; the trails (the zone's own surface, three wide) on the habitats' borders. The Wood & Earth hall's door faces east
  now, a concrete walk from it to the nearest path.
- **The knoll** (the overlook): in the core zone, as far from the main paths as the zone allows; its size from that room
  (radius 10 to 22, height 6 to 10), a granite dome in terraces; the stair straight up the side toward the nearest path,
  never more than a block a step; a trail rings its foot.
- **Water**: a pond in each habitat with water, at its deepest spot (farthest from the paths), shaped by noise; the
  wetland's with a plank boardwalk across from the nearest path. A stream (three wide) runs from a spring pool at the
  knoll's foot to the wetland pond; where it crosses a path the deck is planks with water under it (a bridge).
- **The fountain**: a round granite basin (radius 5) in the oval plaza's middle, a white marble pillar in the water.
- **What fills each area** (`ZooLayout.cs`, also pure arithmetic; the offline plan harness draws it): the enclosures as
  near a path as they fit, fronting it, a clear walk from the door to the path in the zone's trail surface. A pen or the
  pool is an organic blob (a rounded square of its size, its edge wavering), the aviary the glass box. The plant beds
  along the area's paths (its trails first, from where the visitor comes in), a sign beside the path, a clear cell, the
  plants across. The trees scattered where the paths see them (five to fifteen cells off), their crowns clear of the
  paths, a sign per species beside the nearest path. An occupancy grid keeps all of it apart.
- **The verge** along the main paths: lawn three cells each side, young trees of the nearest habitat's species four cells
  off and about fifteen apart (an informal avenue), clumps of its shrubs and flowers, a boulder here and there.
- **The terrain**: rolling hills between what must stay at the build level (the paths and two cells round them, the
  water, the enclosures and two cells round them, the beds and signs, the wall), rising from nothing at their edge, at most
  a block a cell; the forests' up to 4, the coast's, California's and the Sierra's 3, the basin's 2; the deserts get
  flat-topped mesas up to 5 with sheer sandstone sides. The trees stand on it.
- **The wall** follows the outline (its cells traced round in order from the gate's east end back to its west end), piers
  every 8 cells. Outside it, inside the site's rectangle, the ground is the Reclaimed Lands' (flattened, as before).
- **The map board** groups the zones by where they lie from the plaza (east, south, west, the middle), its panels running
  east to west as the reader sees the ground.
- **Spots** (`/rw zoo tp`): each zone where a visitor first meets it (across the main path from its sign), each habitat
  from the path beside its sign, the pens, aviaries, the pool, the boardwalk, the fountain, a bridge, the overlook deck and
  stair foot, the avenue. (The signposts went here with the single loop; section 15 brings them back at the junctions.)
- **The cheat menu** (user's request, 2026-12-15): the Extras tab of Real World's cheat menu has **Create a zoo here** and
  **Confirm the zoo** (the same two steps as `/rw zoo build` and `/rw zoo build confirm`, with the same controlserver
  check). The zoo stays in the Asset Pack: Real World only offers `RealWorldUi.AddMenuButton` (a heading, a label and
  hover as lang keys, and the command a press runs); `ZooCommands.Register` adds the two buttons, and their strings are in
  `lang/parts/zoo.json`. The scenario builds the zoo through the menu.

## 14. Polish (user's request, 2026-12-15)

The layout stands; the finish was raised in place (nothing added that the user had left out):

- **Pens**: the hidden barrier's ring is a flush band of dry stone at the ground's level (it was a one-block hole showing
  bare soil), the collider four high over it. Each pen is furnished from its own habitat: a rock (a block of granite, of
  sandstone in the deserts, with loose boulders at its foot), a fallen log of one of the habitat's trees and clumps of its
  shrubs, ferns and grasses; never on the cells the animals are put on, never next to the edge, never two side by side.
- **Trails**: vanilla's stone path (flush with the ground) where Real World's half slab sat sunk in a groove.
- **Ground patches** (the playa's salt crust, the chaparral's gravel, the eastside's pumice and the like): soft-edged drifts
  from smooth noise, not a chequer of 3 x 3 squares; a share is read off the noise's own spread.
- **Hills and the knoll**: a half slab of the ground's own kind (Real World's soil, forest floor, sand and gravel slabs)
  at the foot of each one-block rise, so the slopes climb in half steps; the deserts' mesas keep their sheer sides.
- **Shores**: gravel (sand by salt water) in drifts along the ponds and the stream; cattails here and there on the fresh
  water's shores.
- **Meadows**: tall grass in drifts on the habitats' open soil, taller where a drift is thickest; the main paths' verge
  stays mown, the forest floor and the sand stay bare.
- **Spots**: the aviary's is outside its door (six cells off), looking at it.


## 15. The entrance and the signs (user's request, 2026-12-18)

The user asked for a more polished entrance with a detailed, beautiful sign, and for fewer signs: "a bit cluttered at times ...
duplicates that could be minimized". The build of section 14 had 1159 signs: one beside each of 446 plant beds (196 plants), one
per tree species in every habitat, one per species round each shared terrarium and pond, and a surface sign at every trail.
This section replaces the sign rules of sections 2, 3, 5, 12 and 13 where they differ.

- **The sign kinds** (`ZooSigns.cs`; our own blocks, not in the creative inventory or the handbook, vanilla's sign classes with
  smaller text areas): `zoopanel`, a national-park panel on two posts, a green title board over a brown text board;
  `zoolabel`, a small dark label on a stake, or a plaque on a wall or a plinth. Cream text on all of them.
- **The rules** (`ZooLayout.cs`): a plant or tree species is labelled **once in the whole zoo** outdoors (variants of one
  display name count as one), at most 8 plant labels a habitat (`LabelsPerHabitat`), and no label within 8 cells of another
  sign (`SignGap`). The other beds stay planted without a label; the Plant Conservatory labels every species. No surface signs
  outdoors: the path surfaces lie as labelled samples with the geology in the Wood & Earth hall.
- **One panel per enclosure**: a species' pen has its name, scientific name and a line about it; a terrarium, pond, pool or
  aviary lists who lives in it (an aviary up to four panels, two each side of its door). Vanilla animals keep the source line
  "Vintage Story" (in a list a star and "* Vintage Story"). A habitat's panel says what the place is. The texts are in
  `config/zoo/info.json` (by the species key, the first match wins); a species without one is named in the server log.
- **Carved signs** (`ZooCarvings.cs`): pictures with a depth, drawn by `tools/assets/make_zoo_signs.py` (our own 5 x 7 letters,
  polygon animals) into `config/zoo/carvings.json`, and chiselled at build time out of vanilla's chiselled block from our
  painted wood (`zoopaint-*`). `--preview DIR` renders them. The pieces: the **gate sign** (17 x 5 blocks, "Real World Zoo"
  under a mountain, forest, bear and elk) with two medallions on the pylons and a thank-you on the way out; the halls' name
  boards over their doors; each zone's **monument** (a carved board on a stone base, set two cells back from the main path).
- **The entrance**: brick paving with a granite edge through the gate, lanterns in its ways, a planted border at the wall's
  foot (the strip between the lot and the wall; the lot itself stays plain asphalt), and two kiosks either side of the way to
  the fountain: the **zoo map**, carved from the plan itself (zones in their colours and numbered, paths, water, halls, "you
  are here" in red, the way ahead at the top), and the **directory** by the same numbers. The fountain has turned marble
  bowls, the plaza a brick ring round it, a granite border and lamps.
- **Viewing places**: a low Douglas-fir rail across each pen's front with the panel standing in it, and paving before it.
- **Lamp posts** every twenty cells or so along the main paths; **fingerposts** (vanilla's signpost) where three of the zoo's
  parts meet, their arms following the paths to the zones and the plaza.
- The offline plan harness counts labels and near pairs; the scenario is `zoo-signs.yaml`.

## 16. After the build: keeping, clearing, refusing (code review, 2026-12-18)

- **The aviaries' birds come back.** Birds are never saved with their chunk (`EntityBird.StoreWithChunk`: wild ones come and
  go), so an aviary stood empty after a restart or once its chunks had unloaded. The zoo's record now lists each aviary's birds
  and perches, and the keeper puts them back when the aviary's chunks load (`ZooKeeping.cs`). Once a load: a bird that dies
  stays gone until then. A zoo built before this has no such list; build it again to get one.
- **A clearing takes every animal**, those of far chunks as it reaches them. A zoo animal that still turns up where no zoo is
  recorded is removed when its chunk loads, and the keeper rests while there is no zoo. An animal a player has made their own stays.
- **The record outlives an interruption.** It goes only when the last step of a clearing is done, and a build marks itself
  unfinished until it is; `/rw zoo list` and the server log say so after a restart, and `/rw zoo clear` finishes the job. A
  build over an earlier zoo remembers that one until it is gone.
- **Before a build**: it is refused where a land claim reaches into the area (players', traders' and story places' alike) or the
  map ends, before anything is cleared. The confirm question says that anything built there goes too, and names the chests
  and players in the loaded part of the area.
- The check in the game is `tools/clientrig/scenarios/zoo-keeping.yaml`.
