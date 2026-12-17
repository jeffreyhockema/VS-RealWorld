# Content for Washington and California

What Washington and California need, beyond the Real World Asset Pack set, to look and play as detailed as Oregon.
Written 2026-12-11 as a plan. The sections below are that original plan and keep its wording ("will", "new", "P1"); read them
with the status that follows.

**Status, 2026-12-16.**

- **Where the content lives: decided.** Option 1 below was taken. The pack was renamed Real World Asset Pack
  (`realworldassets`) and holds the content for all three states.
- **Trees: built.** The pack has 50 tree species of its own (docs/VEGETATION.md, "Species ids"), including the Washington
  and California ones named below (Pacific silver fir, Alaska yellow-cedar, subalpine larch, giant sequoia, Jeffrey, gray and
  pinyon pine, white and red fir, the California oaks, sycamore, Joshua tree, fan palm, eucalyptus). Ids without a tree of our
  own (whitebark and bristlecone pine, Monterey pine and cypress and others) grow as the base mod's vanilla stand-ins.
- **Birds and animals: built.** 103 bird species (docs/birds/README.md) and our own cougar, bobcat, marmots, pika, otters,
  mustelids, rabbits, pronghorn, pinnipeds, whales, reptiles, horse and burro (the coyote comes from Fauna of the Stone Age's
  Caninae; docs/GAMEPLAY.md, "Wildlife"). The supported
  animal mods add deer, canids, lynx and more.
- **Classes and data fixes: partly built.** The class table now reaches id 90 and includes California classes (giant
  sequoia grove, Joshua tree woodland, fan palm oasis, foothill riparian), the geology classifier was extended (DOGAMI for
  Oregon, SGMC elsewhere), and fire pioneers and the Washington lidar gaps are in. Check docs/VEGETATION.md "Classes" for
  the current list.
- **Plants and ground: partly built, not audited against this list.** Planned items not found in
  docs/VEGETATION.md "Understory" are still open. Treat every row below as planned unless that file says otherwise.
- **Open question 2 (new animal entities) and 3 (grove and Joshua tree data): answered yes.** The sources are in
  docs/DATA-LICENSES.md.

Both states are already baked. Today they are drawn with Oregon's species and vanilla's as stand-ins
(docs/VEGETATION.md, classes 54-59 and "How the crosswalk decides", point 10).

## How this was worked out

- **Area first.** LANDFIRE EVT (vegetation today) and BpS (potential vegetation) were counted inside each state outline
  from the baker's cached clips (90 m sampling), next to Oregon's area of the same type. The area tables are kept with the
  development notes, not in this repository's docs. BpS matters as much as EVT, because the 100-year rule
  turns farms and towns back into their BpS.
- **Rock by area.** The project's own `classify_unit` was run over SGMC for OR, WA and CA.
- **Species research** (Washington and California flora and fauna, with per-item tables, draft class mixes and sources) is kept
  with the development notes. Where the text below says "drafts in washington-flora.md" or "california-flora.md", it means those notes.
- **Confidence.** Web access was thin during the research. Areas and vanilla asset names were checked against the data
  and the game files. Species mixes, bird abundance grades and mammal ranges are expert judgement, like the first Oregon
  roster. Check each species before it is built, as the Oregon profiles were.

Priorities:
- **P1:** large area or iconic, and clearly wrong without it.
- **P2:** noticeable to a player who knows the place.
- **P3:** completeness.

## The short answer

| | Washington | California |
|---|---|---|
| Vegetation types Oregon lacks | almost none: every WA type is already mapped to a class | about half the state: desert, oak savanna, chaparral, annual grassland |
| New trees (P1/P2) | 0 / 3 | 7 / 6 |
| New plants (P1/P2) | ~8 / ~12 | ~14 / ~16 |
| New or reworked classes | ~6 / ~8 | ~8 / ~5 |
| New ground blocks | glacier placement (vanilla ice) | salt crust, desert varnish, dune sands |
| Birds (P1) | 7 re-skins, 4 new rigs | 8 re-skins, 6 new rigs |
| Mammals (P1) | spawn edits + cougar | spawn edits + cougar, coyote, seals |
| Size of the job | a "fidelity pass" on Oregon's set | a second content set about Oregon's size |

Washington is mostly retuning, a few plants and the high country. California's lowlands need their own species.

## A decision first: where the content lives

Real World Asset Pack holds every custom tree, plant, bird and the volcanic ground. Washington reuses about 90% of it, and
California's mountains (Klamath, Cascades, Sierra conifers, Great Basin) reuse much of it too. Three ways to go:

1. **Grow the West Coast mod into a West Coast content mod.** One asset domain, one roster, no duplication. It has to be
   renamed, or keep its name and cover more than Oregon.
2. **A shared Pacific Northwest content mod plus a California mod** that depends on it. This matches the
   "shared PNW content mod later" note from 2026-12-08.
3. **One mod per state, each depending on Oregon's.** This is simplest to start, but the Washington mod would be
   nearly empty.

Recommendation: option 1 for now. It can be split later, because rosters already pick by priority and ids are shared.
Ground blocks (pumice, cinder, obsidian and the new ones) could instead move into the base mod, since the code already
falls back to vanilla when they are missing.

## Washington

### No assets needed: data and table fixes (P1)

- **Crosswalk fix.** North Pacific Montane Shrubland (EVT 7084, 2,287 km2) and Avalanche Chute (7083) map to
  `mountain_shrub`. That class is western juniper, aspen and ponderosa pine over sagebrush, which is wrong on the Olympics
  and the west Cascades (`crosswalk-evt.csv` rows 64 and 72). Give them a westside class (W5 below).
- **Rock classifier terms.**
  - Gneiss → granite. "Pre-Upper Jurassic gneiss" (3,849 km2, North Cascades) is filler today.
  - Arkose → sandstone (5,040 km2).
  - Dunite (Twin Sisters) → peridotite.
- **Glaciers.** There are 531 km2 of ice and snow (Rainier, Baker, Glacier Peak, Olympus). Class 3 `ice` grows nothing,
  but no code places ice blocks. Put vanilla `glacierice` (or packed snow) on the LANDFIRE Snow-Ice class, or on Randolph
  Glacier Inventory outlines. No new art. First check in game what Rainier's summit looks like now.
- **Wildlife spawn edits** in `realworldassets/src/Wildlife.cs`:
  - Extend elk to the Olympics and Cascades, and mountain goats to the WA Cascades and Olympics.
  - P2: moose in northeast Washington, with vanilla's moose window widened. Black bear, deer and wolves already spawn.
  - Salmon and trout: the same edits reach WA rivers if the temperature bands cover them. Check this.

### Trees

Washington needs no P1 tree. Its biggest forest type, Pacific silver fir–western hemlock (EVT 7042, 12,057 km2 or 6.9%
of WA; BpS 729, 10,327 km2), runs fine on `noblefir`.

| P | Tree | Where | Plan |
|---|---|---|---|
| P2 | Pacific silver fir (`pacificsilverfir`) | west Cascades, Olympics; the largest WA forest type | crown-shape clone of noblefir (narrow, short-branched) |
| P2 | Alaska yellow-cedar (`alaskacedar`) | Cascade and Olympic subalpine | clone of the redcedar generator: drooping, grey-green |
| P2 | subalpine larch | North Cascades crest (Larch Madness); iconic gold in October | short, gnarled form of `westernlarch` (vanilla larch wood and gold colour map already exist). Raised from the research's P3 for how visible it is in autumn. |
| P2 | water birch / paper birch | eastside riparian, northeast WA | vanilla `riverbirch` / `silverbirch` stand-ins via roster entries, no new art |
| P3 | whitebark pine | Northern Rockies subalpine parkland (EVT 7046, 696 km2) | vanilla `bristleconepine` roster entry |
| P3 | Pacific dogwood, cascara, bitter cherry, Pacific crabapple, Rocky Mountain maple, hawthorn | understory trees | dogwood is the only one players would notice (white spring bracts) |

### Plants

| P | Plant | Why | Plan |
|---|---|---|---|
| P1 | mossy trunk / moss carpet | the Olympic rainforest (Hoh, Quinault) look; vanilla has no moss plant | mossy bigleaf maple bark variant (texture), a moss ground-cover block, vanilla `hanginglichen` on spruce and maple |
| P1 | clubmoss (+ licorice fern if epiphytes are feasible) | rainforest floor and trunks | new low plant |
| P1 | mountain / Alaska huckleberry | the subalpine berry; wild food | `fruitingbush` variant (Oregon has red and evergreen huckleberry) |
| P1 | heather (pink and white mountain-heather) | alpine dwarf-shrubland (EVT 7068 + BpS 738, ~1,400 km2) | vanilla `heather` flower; recolour for white heather |
| P1 | avalanche lily, glacier lily, western anemone, partridgefoot | subalpine meadows of Rainier and Olympic | wildflower variants |
| P1 | Sitka alder | avalanche chutes, west montane shrub | shrub variant (or small `redalder` form) |
| P1 | deer fern, lady fern | wet westside forest | vanilla `fern-deerfern` is the exact genus; add lady fern |
| P2 | Palouse forbs: shooting star, lomatium, phlox; serviceberry, wild rose, stiff sagebrush, buckwheat mats, ninebark | Palouse and scabland steppe (BpS 672 is 31,590 km2 = 18% of WA, now drawn as one grass + one forb) | wildflower and shrub variants; serviceberry is a fruiting bush |
| P2 | English ivy, knotweed, reed canarygrass | invasives that persist 100 years (WA weed list 2026) | ivy from vanilla `wildvine`, knotweed from vanilla `bamboo` form, reed canarygrass as tall grass |
| P3 | hopsage, greasewood, red-osier dogwood, hardhack, Labrador tea, hazel, elderberry; holly, Russian olive, loosestrife, spartina, butterfly bush; bitterroot, cous, cattail as foods | | |

### Vegetation classes (drafts in washington-flora.md section 8)

| P | Class | Area | Gist |
|---|---|---|---|
| P1 | W1 `olympic_rainforest` | Hoh, Queets, Quinault valleys | Sitka spruce, hemlock and mossy bigleaf maple; elk-browsed open floor; moss, clubmoss, oxalis |
| P1 | W2 `hypermaritime_cedar_hemlock` | BpS 759 5,758 km2, EVT 7178 1,250 | hemlock, redcedar, silver fir, no Douglas-fir; wind, not fire |
| P1 | W3 `ne_cedar_hemlock` | EVT 7047 3,941 | redcedar, hemlock, grand fir, larch, paper birch |
| P1 | W5 `westside_montane_shrub` | EVT 7084 + 7083 | Sitka alder, vine maple, huckleberry, fireweed, mountain-ash (with the crosswalk fix) |
| P1 | W6 `alpine_heath_meadow` | ~3,000 km2 | heather, lilies, lupine, paintbrush, partridgefoot |
| P2 | W4 east Cascade mesic mixed, W7/W8 subalpine parkland retunes (west/east), W9 Palouse prairie, W9b scabland, W10 NE foothill shrub (EVT 7106, 3,196), W11 eastside riparian, W12 invaded Puget towns | | mostly new mixes of existing ids |
| P2 | retune `westside_hardwood_conifer` | EVT 7063 "landslide forest" 6,986 km2 is really regrown alder and maple | more red alder |

### Ground

- **P2:** a Mount St. Helens pumice plain and grey ash, using Oregon's pumice and the disc mechanism in SoilPass.
- **P3:** black-sand beaches (vanilla `sand-basalt`) and a Palouse loess soil tint.
- **Already fine:** channeled scablands (bare basalt) and glacial till and outwash (gravel).

### Birds and animals

- **P1 re-skins on existing rigs** (all already in the Oregon candidate roster): song sparrow, chestnut-backed
  chickadee, house finch, Brewer's blackbird, European starling, bald eagle, Canada goose.
- **P1 new rigs:**
  - Glaucous-winged gull. The gull rig serves California too.
  - Barn swallow.
  - Mourning dove.
  - California quail (east Washington). The quail rig serves California too.
- **P2 birds:**
  - bushtit, white- and golden-crowned sparrows, cedar waxwing, western tanager
  - American dipper, osprey, pileated woodpecker, barred owl, sandhill crane
  - black-billed magpie, rufous hummingbird, bluebirds
  - new rigs for kestrel, killdeer and kingfisher
  - coastal seabirds (P2/P3)
- **P1 new mammal:** cougar. Vanilla has none, and the cougar is everywhere in all three states.
- **P2 new mammals:** marmot and pika, which can share one small-rodent rig.

## California

### No assets needed: data and table fixes (P1)

- **Rock classifier terms.**
  - Gneiss and orthogneiss → granite (~6,000 km2).
  - Melange → sandstone (Franciscan: 3,582 km2 is filler today, and 5,530 km2 of Paleozoic melange becomes slate).
  - Also add anorthosite, hornfels, latite, dolostone and evaporite.
  - P2: ash-flow tuff (Bishop) → vanilla tuff instead of chalk.
- **Class corrections with today's ids:**
  - `chaparral` has madrone 40 and ponderosa 30 as its trees; chaparral has almost none.
  - Central Valley riparian (BpS 15,775 km2) uses `westside_bottomland`, which has red alder and redcedar. Those don't
    grow there.
  - Desert riparian and `eastside_riparian` carry aspen, red alder and Douglas-fir in the desert.
  - EVT 9302 "Californian Ruderal Forest" (1,313 km2, mostly eucalyptus) has no crosswalk row of its own.
- **Vanilla's saguaro** grows only at the Colorado River edge in reality. Check that vanilla's cactus patches don't put it
  across the Mojave. Vanilla `barrelcactus` is a true Mojave species and can stay.
- **Wildlife spawn edits** (vanilla entities, `Wildlife.cs` pattern):
  - tule elk (the elk entity in hot grassland)
  - feral pig (vanilla wild pig, widen its temperature and rain windows; pigs thrive 100 years on)
  - desert bighorn (the bighorn edit with a hot, dry band)
  - mule deer and black bear
  - jackrabbit (vanilla hare)
  - Widen deer, fox and bear upper temperature limits for California lowlands, as was done for elk.
  - No grizzly: it is extinct in California.
- **Bird range edits** to Oregon's 20 species:
  - Keep varied thrush, saw-whet owl, Canada jay, Swainson's thrush, Steller's jay and crow out of the deserts.
  - No black-capped chickadee in California.
  - Spotted towhee only in the north and the Sierra foothills.
  - Anna's hummingbird, turkey vulture, red-tailed hawk, great horned owl and the meadowlark extend everywhere.

### Trees

| P | Tree | Area / why | Plan |
|---|---|---|---|
| P1 | blue oak (also Engelmann oak) | blue oak–foothill pine BpS ~31,700 km2 (7.7% of CA), and ~60,000 km2 counting all oak BpS. The most important CA class, now drawn with Oregon white oak | new: small, blue-grey, drought-deciduous |
| P1 | valley oak | Central Valley savanna and riparian | larger, weeping variant of the blue oak generator |
| P1 | live oak (one asset for coast, interior and canyon live oak; scrub oak as a shrub form) | ~20,000 km2 of oak and mixed-evergreen woodland; evergreen, broad dome | new |
| P1 | gray (foothill) pine | with blue oak everywhere in the foothills; ponderosa is clearly wrong | new: thin, forked, sparse grey-green |
| P1 | Joshua tree | the Mojave's signature; no EVT of its own (inside Mojave mid-elevation scrub, 19,524 km2), so it needs a rule (Mojave + elevation band) or an overlay. Today western juniper stands in | new "yucca rosette" generator, also used for Mojave yucca |
| P1 | giant sequoia | only ~144 km2 (~75 groves) but the iconic tree; needs a grove-outline overlay (data) | sibling of the `redwood` asset |
| P1 | eucalyptus (blue gum) | the coast and Bay Area's ruderal forest (EVT 9302); persists and spreads | new |
| P2 | fan palm (California + Mexican fan palm) | oases and abandoned LA streets | new |
| P2 | mesquite, palo verde | desert washes and bosques | vanilla `acacia` generator with new textures |
| P2 | singleleaf pinyon (+ Utah juniper via `westernjuniper`) | Great Basin pinyon-juniper (2,825 km2) | new pinyon |
| P2 | California sycamore, Fremont cottonwood | riparian | sycamore new; cottonwood a recolour of `cottonwood` |
| P2 | Jeffrey pine, red fir, white fir | Sierra (Jeffrey BpS ~12,900 km2, red fir ~11,500) | bark and needle tints of ponderosa, noblefir and grandfir |
| P2 | tamarisk, Monterey cypress | invasive desert riparian; coast | |
| P3 | Coulter, knobcone, Monterey, bishop and Torrey pines; foxtail, limber and whitebark pine (vanilla `bristleconepine`); curl-leaf mountain mahogany; California buckeye; white alder; tree-of-heaven | | |

### Plants

| P | Plant | Why | Plan |
|---|---|---|---|
| P1 | tall golden annual grass (wild oats, ripgut, red brome, by tint) | the Central Valley and foothill grass (ruderal grassland is 33,912 km2, the 2nd biggest EVT). Short olive cheatgrass carries it all now | new tall-grass variant that cures gold early (summer curing exists) |
| P1 | creosote bush, white bursage | creosote–bursage is the biggest CA type (EVT 38,821 km2, 9.5%) | new shrubs; replace bitterbrush and rabbitbrush in 54 and 59 |
| P1 | California buckwheat, brittlebush, blackbrush | coastal sage scrub, desert upland | shrub variants |
| P1 | chamise | the dominant plant of ~45,000 km2 of chaparral | new fine-needled shrub |
| P1 | chaparral recolours: grey-leaved manzanitas, blue and white ceanothus; coyote brush; finer California sagebrush; black, white and purple sage | chaparral and coastal sage scrub (~20,000 km2) | mostly recolours of Oregon's manzanita and ceanothus plus 4-5 new shrubs |
| P1 | acorn item (one for all oaks) | the key California wild food, as camas is in Oregon; also feeds pigs | item + drop from oak leaves |
| P2 | prickly pear / beavertail, cholla (vanilla `silvertorchcactus` hurts on touch), ocotillo, Mojave yucca and agave (the Joshua tree's rosette) | Sonoran and Mojave | |
| P2 | saltbush, iodine bush | San Joaquin and Imperial salt desert | |
| P2 | iceplant, European beachgrass (exists), pampas grass, Arundo (vanilla `coopersreed`/`bamboo` form), yellow starthistle, black and Sahara mustard | Cal-IPC High invasives that define coast, dunes and road edges | |
| P2 | spring wildflower mosaic: California poppy (vanilla `goldenpoppy`), goldfields, owl's clover, desert lily, sand verbena | the super-bloom look | wildflower variants; vanilla poppy may do |
| P2 | toyon, elderberry, wild grape (fruiting bushes); pinyon nuts, mesquite pods, prickly pear fruit | foods | |
| P3 | poison oak, vernal pool flora, serpentine endemics, purple needlegrass | | |

### Vegetation classes (drafts in california-flora.md section 6)

| P | Class | Gist |
|---|---|---|
| P1 | retarget `ca_oak_savanna` (56) | blue oak, gray pine, interior live oak over tall golden grass |
| P1 | `ca_live_oak_woodland` | coast live oak (EVT 3,586 + mixed evergreen woodland) |
| P1 | `ca_valley_riparian` | valley oak, Fremont cottonwood, willow, sycamore, wild grape (BpS 15,775 km2: the levee-failure forest) |
| P1 | `ca_joshua_tree_woodland` | Joshua tree, blackbrush, creosote, buckwheat |
| P1 | `ca_ruderal_forest` | eucalyptus, some Monterey pine and cypress |
| P1 | fixed `chaparral` (34), `desert_scrub` (54), `desert_sparse` (59), `coastal_scrub` (58) | the new shrubs; almost no trees in chaparral |
| P1 | `sequoia_grove` | grove overlay inside mesic mixed conifer |
| P2 | `ca_pinyon_juniper`, `ca_desert_riparian_bosque` (mesquite, cottonwood, tamarisk, palms), `ca_salt_desert_scrub`, refined `ca_coastal_scrub` | |
| P3 | fan palm oasis, closed-cone pine and cypress, vernal pools, serpentine chaparral | |

### Ground

- **P1:** salt crust and playa for Death Valley, Owens Lake, the Mojave playas (EVT 4,684 km2) and the Salton shore.
  This is a recoloured vanilla gravel or sand clone like Oregon's pumice. Place it from LANDFIRE playa, NHD playa or
  STATSGO.
- **P2:**
  - Obsidian and cinder discs: Medicine Lake / Glass Mountain, Mono-Inyo, Lassen, Amboy. This reuses Oregon's
    mechanism.
  - Dark desert-varnish gravel for desert pavement (16,178 km2).
  - Gold (Algodones) and white (Kelso) dune sand.
- **P3:** tufa and travertine (Mono Lake, hot springs, vanilla travertine) and a serpentinite tint.
- **Already fine:** granite, peridotite, marble and badlands map to vanilla.

### Birds and animals

- **P1 re-skins:** California scrub-jay, yellow-billed magpie, common raven, acorn woodpecker, California towhee,
  house finch, bushtit, Brewer's blackbird.
- **P1 new rigs:**
  - The quail rig also covers Gambel's and mountain quail and the wild turkey.
  - Greater roadrunner.
  - The gull rig covers Western and California gull.
  - Brown pelican.
  - Doves.
  - Swallows.
  - Kestrel.
- **P2 birds:**
  - oak titmouse, wrentit (its call is the point), California thrasher, mockingbird, black phoebe
  - phainopepla, cactus wren, Costa's and Allen's hummingbirds
  - California condor (vulture skin), white-tailed kite, tricolored blackbird, egrets
  - cormorant and shorebird rigs
  - winter geese and swans as scaled duck skins
- **P1 new mammals:**
  - cougar (shared with WA)
  - coyote (re-skin of fox or wolf)
  - pinnipeds: one rig for sea lion, harbor seal and elephant seal
- **P2 new mammals:**
  - sea otter, bobcat, California ground squirrel
  - pronghorn
  - feral burro and horse (a new equid; high gameplay value)
- **Fish:**
  - Chinook and coho on the north coast only. Steelhead runs further south. Golden trout in the Sierra.
  - Keep vanilla's tropical reef fish out.
  - Retexture vanilla seaweed as kelp (P2).

## Suggested order

1. **The free fixes:** the crosswalk and class corrections, the rock terms, glacier placement, and spawn and range edits.
   This improves both states with no art. It is about a day of code and table work plus a re-bake of the vegetation and
   geology layers.
2. **Washington P1:** about 8 plants, 5 classes, cougar, and the 7 bird re-skins plus the gull, swallow, dove and quail
   rigs. The quail, gull, dove and swallow rigs then serve California.
3. **California P1:** the 7 trees, ~14 plants, the acorn, ~8 classes, salt crust, and the CA bird and mammal set.
   This is the big one: about as many trees and shrubs as Oregon's first species round.
4. **Both states' P2,** then P3 as interest allows.

Every new tree and plant goes through the vanilla-style review (`tools/assets/stylecheck.py`, reference photos in
`reference/photos/`), as Oregon's did.

## Open questions for you

1. Where the content lives (options above). Is option 1 (grow the West Coast mod) OK?
2. Cougar, coyote, pinnipeds and equids are new entities. Is that scope in? Vanilla has none of them.
3. Giant sequoia and Joshua tree need placement data that LANDFIRE doesn't map: a grove outline and a Joshua tree range
   (USGS/NPS publish both). Is it OK to add those sources (licences go in DATA-LICENSES.md)?
4. Eucalyptus and fan palms across abandoned LA and the Bay Area: realistic for 100 years, but a strong look. Keep it,
   as with the Oregon invasives?
