# Vegetation (milestone M6)

The shared plan for Real World's vegetation. Several people and agents work on it at once, so this file is the contract.
Change it when a decision changes.

## Goal

The world as it would look about **100 years after people**, in western Oregon. The same decay applies in every climate
(docs/PLAN.md, row Condition). The vegetation of a place is worked out from two maps:

- **what grows there today**: LANDFIRE Existing Vegetation Type (EVT);
- **what would naturally grow there**: LANDFIRE Biophysical Settings (BpS).

How 100 years changes each kind of place (class rebalance of 2026-12-05, from a research report on Oregon's
vegetation 100 years after people; species mixes follow today's climate, not a projected 2125 one):

- **Today's forest** stays and matures, but a century is not enough for old growth. West of the Cascades today's
  plantations and second growth become **100–150-year mature stands** (mostly Douglas-fir, hemlock and cedar coming up
  under it). **Old-growth structure** (the old size mix, fewer and far bigger trees) goes only where LANDFIRE's mapped stand
  height says the forest is already tall and old (federal old-growth reserves: the `*_old` classes); everywhere else mature
  classes carry a small share of old-size "legacy giants".
- **Red alder dies out of upland stands.** It rarely lives past 60 years (100 at most), so young upland stands carry far less
  of it than before. It stays on streamsides, floodplains and wet ground, where floods keep resetting the soil.
- **Fields, pasture, clearcuts, burns and towns** become young forest, about 50–100 years old, of the BpS type. West of
  the Cascades that is Douglas-fir, bigleaf maple and some alder, more alder on wet ground and along streams.
- **Willamette Valley prairie and oak savanna** fill in with Douglas-fir, maple and grand fir over and around Oregon white
  oaks, which live on as old, wide "wolf trees"; Oregon ash is nearly gone (emerald ash borer, up to 99% loss).
- **The coast fog belt** is Sitka spruce and western hemlock with a real share of Douglas-fir. **The high Cascades** are
  true firs and mountain hemlock, with more tree islands filling the subalpine meadows.
- **Fire will burn again (a mosaic of burns comes later).** With no suppression, dry eastside pine burns every 10–50 years,
  the Klamath every 5–25, and even the wet west side has large east-wind fires. The world will show this as burn scars,
  snags, shrubfields and young regrowth: the fire mosaic (`.rwf`, 2026-12-08) and dead wood (snags, fallen logs, stumps,
  2026-12-11; "Dead wood" below) do that now. Besides, the classes carry the structural effects: open, clumpy ponderosa (fewer trees, not "denser since fire is
  gone"), Klamath oak woodland and mixed conifer reopened, lodgepole young-leaning, juniper thinned.
- **Sudden oak death** removes most tanoak in the coastal Klamath and the redwood belt (little left but sprouts and snags).
- **Juniper burns back.** The 20th-century expansion woodland burns by crown fire, leaving a thinner woodland of old trees on
  rock over cheatgrass and shrubs.
- **Cheatgrass expands.** Warm, low basin big sagebrush goes to `cheatgrass_steppe`; cheatgrass takes a larger share of
  ponderosa, juniper, sagebrush and bunchgrass ground; montane sagebrush steppe holds.
- **Riparian ground and wetlands** grow black cottonwood, willows, red alder and (few) ash.
- **Invasives that would persist**, shown strongly: Himalayan blackberry and Scotch broom on disturbed and open lowland ground
  (suppressed under closed young conifer), and cheatgrass east of the Cascades. English ivy has its own block and gorse is vanilla's `westerngorse`; holly has no plant yet.

In a Real World world the vegetation is placed by Real World, from the real map. In an **ordinary world** (vanilla's or another world generator's) Flora & Fauna adds its own trees and plants beside vanilla's by climate, without removing or changing any of vanilla's (see "Ordinary worlds" below). Real World itself changes no ordinary world.

## Species ids

Every asset, generator, data crosswalk and runtime table uses these ids (lower case, no spaces). "Vanilla" means an
existing vanilla generator or wood type is a good enough stand-in for now, and the new asset comes later.

The ids are Real World's (the base mod's) vocabulary: the class table names them, assets/realworld/config/rw-species.json
says which are conifers, which species stand in for one that cannot be grown (`nearest`) and the last resort of each kind
(`fallback`), and assets/realworld/worldgen/rw-trees/<id>.json gives every id a vanilla stand-in (`priority: 0`: game:fir
for the firs, hemlocks and spruces, game:scotspine for the pines, game:silverbirch for red alder and aspen, ...), so Real
World alone grows vanilla's trees on the same forests. Real World Asset Pack has a roster entry of its own (`priority: 10`, its realworldassets trees) for each of its 50
species, which are most of the ids below; the others keep the base's stand-in, and per id the highest priority wins (`TreeRoster.Load` logs a tie). Another
region's content mod would add its trees the same way, and new ids with its own config/rw-species.json.

| id | Species | Kind |
|---|---|---|
| douglasfir | Douglas-fir, *Pseudotsuga menziesii* | conifer |
| westernhemlock | western hemlock, *Tsuga heterophylla* | conifer |
| redcedar | western redcedar, *Thuja plicata* | conifer |
| sitkaspruce | Sitka spruce, *Picea sitchensis* | conifer |
| ponderosapine | ponderosa pine, *Pinus ponderosa* | conifer |
| lodgepolepine | lodgepole pine, *Pinus contorta* var. *murrayana / latifolia* (interior, tall and straight) | conifer |
| shorepine | shore pine, *Pinus contorta* var. *contorta* (coast, short and crooked) | conifer |
| grandfir | grand fir, *Abies grandis* | conifer |
| noblefir | noble fir, *Abies procera* | conifer |
| subalpinefir | subalpine fir, *Abies lasiocarpa* | conifer |
| mountainhemlock | mountain hemlock, *Tsuga mertensiana* | conifer |
| incensecedar | incense-cedar, *Calocedrus decurrens* | conifer |
| sugarpine | sugar pine, *Pinus lambertiana* | conifer |
| westernwhitepine | western white pine, *Pinus monticola* | conifer |
| westernjuniper | western juniper, *Juniperus occidentalis* | conifer |
| engelmannspruce | Engelmann spruce, *Picea engelmannii* | conifer |
| westernlarch | western larch, *Larix occidentalis* (vanilla larch wood) | conifer |
| portorfordcedar | Port Orford cedar, *Chamaecyparis lawsoniana* | conifer |
| pacificyew | Pacific yew, *Taxus brevifolia* | conifer |
| redalder | red alder, *Alnus rubra* | broadleaf |
| bigleafmaple | bigleaf maple, *Acer macrophyllum* | broadleaf |
| whiteoak | Oregon white oak, *Quercus garryana* | broadleaf |
| madrone | Pacific madrone, *Arbutus menziesii* | broadleaf |
| cottonwood | black cottonwood, *Populus trichocarpa* | broadleaf |
| oregonash | Oregon ash, *Fraxinus latifolia* (emerald ash borer reached Oregon in 2022: at 100 years assume heavy decline, so a minor component with stump sprouts) | broadleaf |
| aspen | quaking aspen, *Populus tremuloides* | broadleaf |
| tanoak | tanoak, *Notholithocarpus densiflorus* | broadleaf |
| chinquapin | golden chinquapin, *Chrysolepis chrysophylla* | broadleaf |
| blackoak | California black oak, *Quercus kelloggii* | broadleaf |
| myrtle | Oregon myrtle, *Umbellularia californica* | broadleaf |
| vinemaple | vine maple, *Acer circinatum* | small tree / shrub |
| willow | willows, *Salix* spp. | shrub / small tree |
| redwood | coast redwood, *Sequoia sempervirens* (far SW Oregon; its blocks from vanilla redwood textures) | conifer |

Washington and California tree ids (2026-12-11, docs/CONTENT-WA-CA.md). Until a content mod has a tree for one, it grows as
the first of its `nearest` species that has one (rw-species.json), or as the base mod's vanilla stand-in where there is a
close one (assets/realworld/worldgen/rw-trees: paper and water birch, subalpine larch, whitebark and bristlecone pine,
pinyon, mesquite, paloverde, Monterey cypress).

| id | Species | Kind |
|---|---|---|
| pacificsilverfir | Pacific silver fir, *Abies amabilis* | conifer |
| alaskacedar | Alaska yellow-cedar, *Callitropsis nootkatensis* | conifer |
| subalpinelarch | subalpine larch, *Larix lyallii* | conifer |
| whitebarkpine | whitebark pine, *Pinus albicaulis* | conifer |
| bristleconepine | Great Basin bristlecone, limber and foxtail pine, *Pinus longaeva / flexilis / balfouriana* | conifer |
| giantsequoia | giant sequoia, *Sequoiadendron giganteum* | conifer |
| jeffreypine | Jeffrey pine, *Pinus jeffreyi* | conifer |
| graypine | gray (foothill) pine, *Pinus sabiniana* | conifer |
| whitefir | white fir, *Abies concolor* | conifer |
| redfir | red and Shasta red fir, *Abies magnifica* | conifer |
| pinyon | singleleaf pinyon, *Pinus monophylla* | conifer |
| utahjuniper | Utah and California juniper, *Juniperus osteosperma / californica* | conifer |
| montereypine | Monterey pine, *Pinus radiata* | conifer |
| knobconepine | knobcone pine, *Pinus attenuata* | conifer |
| montereycypress | Monterey cypress, *Hesperocyparis macrocarpa* | conifer |
| paperbirch | paper birch, *Betula papyrifera* | broadleaf |
| waterbirch | water birch, *Betula occidentalis* | broadleaf |
| rockymaple | Rocky Mountain maple, *Acer glabrum* | small tree / shrub |
| pacificdogwood | Pacific dogwood, *Cornus nuttallii* | broadleaf |
| blueoak | blue oak, *Quercus douglasii* | broadleaf |
| valleyoak | valley oak, *Quercus lobata* | broadleaf |
| liveoak | coast, interior and canyon live oak, *Quercus agrifolia / wislizeni / chrysolepis* | broadleaf |
| buckeye | California buckeye, *Aesculus californica* | broadleaf |
| sycamore | western sycamore, *Platanus racemosa* | broadleaf |
| fremontcottonwood | Fremont cottonwood, *Populus fremontii* | broadleaf |
| whitealder | white alder, *Alnus rhombifolia* | broadleaf |
| eucalyptus | blue gum, *Eucalyptus globulus* (invasive) | broadleaf |
| fanpalm | California and Mexican fan palm, *Washingtonia filifera / robusta* (the second planted, escaping) | palm |
| joshuatree | Joshua tree, *Yucca brevifolia* | tree yucca |
| mesquite | honey and screwbean mesquite, *Prosopis glandulosa / pubescens* | broadleaf |
| paloverde | blue palo verde, *Parkinsonia florida* | broadleaf |
| tamarisk | saltcedar, *Tamarix* spp. (invasive) | shrub / small tree |

Understory and steppe plants (blocks and block patches, not wood types):

| id | Species |
|---|---|
| swordfern | western sword fern, *Polystichum munitum* |
| brackenfern | bracken, *Pteridium aquilinum* |
| salal | salal, *Gaultheria shallon* |
| oregongrape | Oregon grape, *Mahonia aquifolium / nervosa* |
| salmonberry | salmonberry, *Rubus spectabilis* |
| huckleberry | red huckleberry, *Vaccinium parvifolium* |
| evergreenhuckleberry | evergreen huckleberry, *Vaccinium ovatum* |
| thimbleberry | thimbleberry, *Rubus parviflorus* |
| oceanspray | oceanspray, *Holodiscus discolor* |
| snowberry | snowberry, *Symphoricarpos albus* |
| rhododendron | Pacific rhododendron, *Rhododendron macrophyllum* |
| devilsclub | devil's club, *Oplopanax horridus* |
| oxalis | redwood sorrel, *Oxalis oregana* |
| trillium | western trillium, *Trillium ovatum* |
| beargrass | beargrass, *Xerophyllum tenax* |
| camas | common camas, *Camassia quamash* |
| blackberry | Himalayan blackberry, *Rubus armeniacus* (invasive) |
| scotchbroom | Scotch broom, *Cytisus scoparius* (invasive) |
| sagebrush | big sagebrush, *Artemisia tridentata* |
| bitterbrush | antelope bitterbrush, *Purshia tridentata* |
| rabbitbrush | rubber rabbitbrush, *Ericameria nauseosa* |
| bunchgrass | Idaho fescue and bluebunch wheatgrass |
| cheatgrass | cheatgrass, *Bromus tectorum* (invasive) |
| manzanita | greenleaf manzanita, *Arctostaphylos patula* |
| ceanothus | snowbrush, *Ceanothus velutinus* |
| sedge | slough sedge, *Carex obnupta* |
| rush | soft rush, *Juncus effusus* |
| tule | hardstem bulrush (tule), *Schoenoplectus acutus* |
| beachgrass | European beachgrass, *Ammophila arenaria* (invasive) |
| pickleweed | pickleweed, *Salicornia pacifica* |
| balsamroot | arrowleaf balsamroot, *Balsamorhiza sagittata* |
| lupine | lupine, *Lupinus polyphyllus* and relatives |
| paintbrush | Indian paintbrush, *Castilleja* |
| fireweed | fireweed, *Chamerion angustifolium* |
| skunkcabbage | western skunk cabbage, *Lysichiton americanus* |

Washington and California plant ids (2026-12-11). A plant with no block patch yet is grown as its `understoryNearest` stand-in
(rw-species.json, followed through breadth first: wild oats as cheatgrass, creosote as bitterbrush, heather as huckleberry); one
with an empty list or no stand-in that has a patch is left out (`UnderstoryPass.StandIns`, logged once per plant). So the
classes can name the real plants now and their blocks come later, with no rebake. Four are vanilla's own blocks (Real World Asset Pack's
rw-blockpatches/understory.json, 2026-12-12): heather `game:flower-heather`, deer fern `game:fern-deerfern`, California poppy
`game:flower-goldenpoppy` and mugwort `game:flower-mugwort`.

| id | Species |
|---|---|
| moss | ground and log mosses (*Kindbergia*, *Hylocomium*, *Rhytidiadelphus*) |
| clubmoss | running clubmoss, *Lycopodium clavatum* |
| deerfern | deer fern, *Struthiopteris spicant* |
| ladyfern | lady fern, *Athyrium filix-femina* |
| mountainhuckleberry | thinleaf huckleberry, *Vaccinium membranaceum* |
| menziesia | rusty menziesia, *Rhododendron menziesii* |
| heather | pink and white mountain heather, *Phyllodoce* / *Cassiope* |
| avalanchelily | avalanche and glacier lily, *Erythronium montanum / grandiflorum* |
| westernanemone | western pasqueflower, *Anemone occidentalis* |
| partridgefoot | partridgefoot, *Luetkea pectinata* |
| sitkaalder | Sitka alder, *Alnus viridis* ssp. *sinuata* |
| mountainash | Cascade and Sitka mountain-ash, *Sorbus* |
| serviceberry | western serviceberry, *Amelanchier alnifolia* |
| wildrose | Woods' and Nootka rose, *Rosa* |
| ninebark | mallow ninebark, *Physocarpus malvaceus* |
| chokecherry | chokecherry, *Prunus virginiana* |
| stiffsage | stiff sagebrush, *Artemisia rigida* |
| buckwheat | wild buckwheats, *Eriogonum* |
| phlox | phlox, *Phlox* |
| lomatium | desert parsleys, *Lomatium* |
| shootingstar | shooting star, *Dodecatheon* |
| reedcanarygrass | reed canarygrass, *Phalaris arundinacea* (invasive) |
| knotweed | Japanese and giant knotweed, *Reynoutria* (invasive) |
| englishivy | English ivy, *Hedera helix* (invasive) |
| wildoats | wild oats, ripgut and red brome (annual grasses, invasive) |
| starthistle | yellow starthistle, *Centaurea solstitialis* (invasive) |
| mustard | black and Sahara mustard, *Brassica* (invasive) |
| galleta | big galleta, *Hilaria rigida* |
| saltgrass | saltgrass, *Distichlis spicata* |
| creosote | creosote bush, *Larrea tridentata* |
| bursage | white bursage, *Ambrosia dumosa* |
| brittlebush | brittlebush, *Encelia farinosa* |
| blackbrush | blackbrush, *Coleogyne ramosissima* |
| saltbush | allscale and shadscale, *Atriplex* |
| iodinebush | iodine bush, *Allenrolfea occidentalis* |
| arrowweed | arrowweed, *Pluchea sericea* |
| chamise | chamise, *Adenostoma fasciculatum* |
| scruboak | scrub oak, *Quercus berberidifolia* |
| toyon | toyon, *Heteromeles arbutifolia* |
| coyotebrush | coyote brush, *Baccharis pilularis* |
| casagebrush | California sagebrush, *Artemisia californica* |
| sage | black, white and purple sage, *Salvia* |
| mugwort | California mugwort, *Artemisia douglasiana* |
| poisonoak | Pacific poison oak, *Toxicodendron diversilobum* |
| elderberry | blue elderberry, *Sambucus cerulea* |
| wildgrape | California wild grape, *Vitis californica* |
| mountainmisery | mountain misery, *Chamaebatia foliolosa* |
| californiapoppy | California poppy, *Eschscholzia californica* |
| goldfields | goldfields, *Lasthenia* |
| desertmarigold | desert marigold, *Baileya multiradiata* |
| fennel | sweet fennel, *Foeniculum vulgare* (invasive) |
| iceplant | iceplant, *Carpobrotus edulis* (invasive) |
| pampasgrass | pampas and jubata grass, *Cortaderia* (invasive) |
| arundo | giant reed, *Arundo donax* (invasive) |
| mojaveyucca | Mojave yucca, *Yucca schidigera* |
| cholla | cholla, *Cylindropuntia* |
| pricklypear | prickly pear, *Opuntia* |

## Building and testing

- Build: `"C:\Program Files\dotnet\dotnet.exe" build` (bash finds an x86 dotnet without SDKs). It builds both mods and
  copies their assets into bin/Debug/Mods/realworld and bin/Debug/Mods/realworldassets (README.md, "Building from source"). The rig
  loads every mod in its --mods folder; for Real World alone give it a folder with only a copy of realworld/.
- Only one game client may run at a time, and concurrent builds clash. **Always** use `tools/clientrig/rig-locked.sh`. It
  takes a machine-wide lock, builds, then runs the rig with the Real World test-world settings:
  `tools/clientrig/rig-locked.sh <scenario.yaml> <out dir>`. Scenarios go in tools/clientrig/scenarios/ under a name that
  says what they check. The rig's screenshots are 1920×1080 PNGs. Read them to check your work.
- **Textured preview without the game:** `tools/.venv/Scripts/python.exe tools/assets/treerender.py --lineup <id> --out x.png`
  grows the generators with `treepreview.py`'s port and ray-casts them with the species' real textures and the game's leaf
  tint (climate map sampled at 11 C / rain 0.69, season map by `--month`). Views: `--view side|iso|closeup|bark`,
  `--compare game:fir` for a vanilla tree beside yours. A render takes 2-10 s, so iterate textures and crowns with it and
  keep the rig for the final check. It is close to the rig in colour and shape but not a pixel match (cube leaves, simple
  lighting); usage is at the top of the file.
- Never start the game or server any other way. Never touch the user's own game settings or worlds.
- `/rw tp <lat> <lon> <height above ground>` moves the player. Use public places such as towns, parks and the coordinates
  in existing scenarios. Never use or look up anyone's home.

## Wildlife

Moved to docs/GAMEPLAY.md, "Wildlife" (elk, river fish, sheep and goats).

## Quality bar

The standard is vanilla Vintage Story's own assets: assets/survival under G:\Games\Vintagestory.

- **Textures:** 32×32 per block face, the vanilla palette's saturation and contrast, vanilla's pixel-art texture style (no
  photo noise), and transparent leaf textures like vanilla's.
- **Making textures:** derive from vanilla textures (recolour, re-pattern, combine) with scripts in tools/assets/, so the
  results are repeatable. Hand-written pixel edits are fine too.
- **Accuracy:** bark colour and pattern, needle or leaf shape and colour, cone or fruit, crown form, height at 100 years,
  and where the species grows, each checked against reliable botanical sources (USDA Silvics of North America, USFS FEIS,
  OSU Oregon Wood Innovation Center, Jepson, OregonFlora). Each species gets a reference sheet in docs/vegetation/species/.
- **Review:** every asset gets a review pass, by someone other than its author, that compares in-game screenshots against
  vanilla and against the reference sheet.

## Classes

### Source and files

- **Data:** LANDFIRE (USGS and USFS, public domain), whole-CONUS full-extent downloads from landfire.gov, clipped once to each region's bounding box (region.py) and cached under the baker's cache folder in `landfire/` (where a box reaches past the CONUS raster, as California's does west of the grid's left edge in Albers, the clip is nodata there; clips cut before that fix, `clip` 1 in their stamp, were shifted about 280 km and are cut again): **LF2025 EVT** (existing vegetation type, LANDFIRE 2.5.0, 3.86 GB zip), **LF2020 BpS** (biophysical settings, LANDFIRE 2.2.0, the newest for the lower 48, 2.0 GB zip) and **LF2025 EVH** (existing vegetation height, 2.5.0, 5.9 GB zip; only used to mark tall, old forest). Nothing about any place was sent to any service.
- **Class table:** `assets/realworld/config/vegetation-classes.json` (the machine-readable source for the runtime): per class `id`, `key`, `name`, `age`, `treeDensity`, `treesPerHa`, `shrubDensity`, `trees` (species id to weight, summing to 1), `understory` (understory id to weight, summing to 1) and `note`, plus optional `sizeMix` ({young, mature, old} weights replacing the age's size mix), `gapAmplitude` (0 to 1, replacing the age's canopy-gap amplitude) and `oldVariantOf` (marks an old-growth variant of another class). Class 0 is no data. Ids are stable: new classes get new ids.
- **Crosswalk:** `tools/baker/crosswalk-bps.csv` (BpS name to a group and the classes `mature`, `young` and `disturbed`) and `tools/baker/crosswalk-evt.csv` (EVT name to a class, or to a column of the BpS row; first matching row wins). `tools/baker/vegetation-crosswalk-oregon.csv` is the generated list of every EVT × BpS pair in Oregon with its class (`python tools/baker/vegetation.py expand`). `vegetation.py stats` prints each class's area over Oregon.
- **Per-cell files:** `<cell>.rwv`, one uint8 class per 30 m sample (docs/FORMAT.md "Vegetation"); the reader is `src/Terrain/VegetationMap.cs` (`RealWorldSystem.Vegetation`, `ClassAt(x, z)`, `NameOf(id)`), and `/rw column <lat> <lon>` prints the class.

### Density scale

`treeDensity` is 0 to 255 like vanilla's forest density map. `treesPerHa` is a design figure, about 2 trees per hectare per point, counting trees over about 4 m tall: 255 is about 500 per hectare (a dense young stand), 190 about 380 (a closed westside forest), 90 about 180 (an open ponderosa stand), 12 a few scattered trees. `shrubDensity` is the same 0 to 255 scale for shrub and brush cover. Young stands carry more, thinner trees than old ones, but an old forest's big trees are the ones that matter in play, so old classes are also dense: the tree framework should make crowns bigger with age, not the stems fewer.

### How the crosswalk decides

For each 30 m sample, EVT says what is growing now and BpS says what would grow there naturally.

1. **Water, ice, rock, barren, dunes** keep their own classes (EVT). The `ice` class (LANDFIRE snow and ice) is laid as glacier ice, 4 to 9 blocks deep under a skin of snow where it is cold (`SoilPass.Glacier`, 2026-12-12).
2. **Existing forest and woodland** stays its own type, matured (EVT name to class; mature, not old, unless step 9 says so). Exceptions follow BpS: Douglas-fir-hemlock forest in the Sitka spruce fog belt becomes `coast_spruce_hemlock`, and Douglas-fir stands on Willamette Valley BpS become `valley_oak_ash_fir`.
3. **Agriculture, low-intensity development, ruderal grass and shrub, and grass or shrub where a forest BpS belongs** (clearcuts, burns, pasture) become the BpS's **young** class: west of the Cascades Douglas-fir, red alder and bigleaf maple (alder-heavy on streamside and wet ground and at the coast); in the Cascades noble fir, Douglas-fir, hemlock and lodgepole; in southwest Oregon Douglas-fir, madrone and oaks.
4. **Willamette Valley prairie and oak savanna** (BpS) fill in with oak, Douglas-fir, maple, minor ash (`valley_oak_ash_fir`): nobody burns them.
5. **Medium and high intensity development and roads** (the ground under towns and streets) become `disturbed_thicket` (blackberry, Scotch broom, young alder and maple) west of the Cascades, and steppe classes east of them.
6. **East of the Cascades** forests follow their EVT/BpS type. Sagebrush is split by EVT name (rebalance 2026-12-05): warm, low *Big Sagebrush Shrubland*, *Semi-Desert Shrub-Steppe* and *Xeric Mixed Sagebrush* become `cheatgrass_steppe` (about 43,000 of Oregon's 94,000 km² of sagebrush: the grass-fire cycle keeps them cheatgrass and rabbitbrush); *Big Sagebrush Steppe*, *Montane*, *Low Sagebrush* and *Scabland* stay `sagebrush_steppe`. EVT's introduced annual grass, annual forbland and annual-grass-infested shrubland become `cheatgrass_steppe`, and so does abandoned cropland on the steppe. Orchards and vineyards (LANDFIRE has no Christmas-tree type) go to the BpS's young class, or `valley_oak_ash_fir` on valley ground.
7. **Riparian and wetland ground** (EVT riparian and wetland types, riparian and swamp BpS): west `westside_bottomland`, `westside_montane_riparian` and `wooded_swamp`; east `eastside_riparian`; marsh and wet meadow `wet_meadow`; tidal marsh `tidal_marsh`.
8. Where BpS is water, barren, ice or missing, the nearest sample with a usable BpS decides. A BpS **name** that no row of
   crosswalk-bps.csv knows is not filled that way any more (that put ponderosa pine on the Mojave's creosote BpS, whose
   nearest known BpS was a mountain pine type): a keyword catch-all gives desert names `desert_scrub` and alpine names
   `alpine_meadow`, and the last rows (`^GROUPVEG=...`) take LANDFIRE's own vegetation group of the BpS (grassland,
   shrubland, riparian, conifer, hardwood...) to a class of that kind (`Crosswalk.bps_row_of` in vegetation.py).
9. **Old growth by mapped stand height.** After the steps above, existing forest (EVT physiognomy conifer or hardwood) whose LANDFIRE EVH tree height is at least 36 m (`OLD_HEIGHT_M` in vegetation.py) and whose class has an old-growth variant (`coast_spruce_hemlock`, `westside_df_hemlock`, `silver_fir_hemlock`) is written as the variant (`*_old`, ids 51 to 53). Everything else keeps the mature class, with its small share of old-size legacy giants. EVH saturates near 40 m, so this marks the tallest 3 to 6% of westside forest: mostly federal old-growth reserves, but tall young plantations on the best sites can reach it too (height cannot tell them apart). East of the Cascades no forest is mapped tall enough to matter, so those classes have no variant.
10. **California** (2026-12-10, refined 2026-12-11 with the Washington and California classes 60 to 83). Warm-desert EVT
   (creosote bush, paloverde, Sonoran and Chihuahuan scrub) is `desert_scrub`, Mojave mid-elevation scrub, blackbrush and
   desert washes `desert_upland_scrub`, and Sonora-Mojave saltbush scrub `ca_salt_desert_scrub`, on any BpS (these rules come
   before the grass-and-shrub-to-young-forest rule of point 3, so a desert sample can never become forest); playas, bedrock,
   volcanic rockland and alpine scree are `barren` (point 1), but desert pavement, badland and warm-desert dune are
   `desert_sparse` (2026-12-11: scattered creosote and bursage; as barren, the Pinto Basin and the Joshua Tree lowlands had no
   plants at all). Desert rivers, springs and mesquite bosque are `ca_desert_riparian_bosque`. Blue oak - foothill pine is
   `ca_oak_savanna`, valley oak savanna `ca_valley_oak_savanna`, coast live oak, the mixed oak and mixed evergreen woodland and
   the southern oak woodland `ca_live_oak_woodland`; the Central Valley and coastal grassland `ca_annual_grassland`; coastal sage
   scrub and northern coastal scrub `coastal_scrub`; chaparral `chaparral`; the Central Valley's riparian BpS and EVT
   `ca_valley_riparian` (levees fail and the floodplain forest comes back on the old fields); the foothill and canyon streams (the
   "Mediterranean California Foothill and Lower Montane Riparian" EVT) `ca_foothill_riparian` (2026-12-15: a band of sycamore, white
   alder and live oak, not the valley's forest; the "California Montane Riparian" BpS is shrubland south of 42 N, because its polygons
   are far wider than the creeks and the young-forest rule had grown Oregon's alder and maple on 5 million chaparral, scrub and
   town samples); closed-cone pine and cypress
   `ca_closed_cone`. The Sierra has its own: mixed conifer `ca_sierra_mixed_conifer` (white fir, not Oregon's grand fir),
   Jeffrey pine `ca_jeffrey_pine`, subalpine woodland `sierra_subalpine`, pinyon-juniper `ca_pinyon_juniper`, limber and
   bristlecone pine `limber_bristlecone_woodland`; red fir and lodgepole keep `red_fir_forest` and `lodgepole_forest`. California's
   planted and escaped forest (EVT Californian Ruderal Forest and the warm-temperate developed forests: blue gum, Monterey pine and
   cypress, palms) is `ca_ruderal_forest`. **Towns and roads** follow the BpS, not a forest default: on oak, grassland, coastal
   scrub and riparian BpS medium and high intensity development (the ground under cities: downtown Los Angeles, San Francisco)
   becomes `ca_feral_urban` (weedy annual grass, mustard and iceplant with eucalyptus, palms and live oak over the rubble), and
   low-intensity development and farmland the BpS's own class; on desert BpS both become the desert class, on salt desert BpS
   (the Imperial and Coachella valleys, and the San Joaquin Valley floor, which LANDFIRE maps as Sonora-Mojave saltbush scrub)
   `ca_salt_desert_scrub`, and on chaparral BpS chaparral.
11. **Washington** (2026-12-11). Seasonal Sitka spruce forest and the hypermaritime Sitka spruce BpS are `olympic_rainforest`
   on the Olympic Peninsula's west side (the cells inside 47-48 N, 125-123 W: the Hoh, Queets and Quinault) and
   `coast_spruce_hemlock` elsewhere; hypermaritime western redcedar-hemlock is `hypermaritime_cedar_hemlock`; the mesic montane
   mixed conifer of northeast Washington (cells from 47 N) `ne_cedar_hemlock`, and of the east Cascades `east_moist_mixed_conifer`;
   Northern Rocky Mountain subalpine parkland (cells from 47 N: whitebark pine and subalpine larch) `east_subalpine_parkland`;
   North Pacific avalanche chutes and montane shrubland `westside_montane_shrub`; North Pacific alpine dwarf-shrub and dry
   grassland, and the Sierra's alpine dwarf-shrubland, `alpine_heath_meadow` (heather); scabland shrubland `scabland_steppe`;
   montane-foothill deciduous shrubland `deciduous_foothill_shrub`. Most of these also occur in Oregon, which gains them too.
12. **Boxes and outlines** (2026-12-11). Both crosswalk files have optional `lat_min`, `lat_max`, `lon_min`, `lon_max` columns:
   such a row applies only in the 1 degree cells wholly inside the box, and a row without a box after it catches the rest. They
   split types whose look differs by region with whole-degree borders (Oregon and California meet at 42 N): Sierra and southern
   mixed conifer below 41 N, the California Jeffrey pine, oak woodland and pinyon below 42 N (Oregon has no pinyon or
   bristlecone), Washington's types above 47 N. Then `tools/baker/vegetation-overlays.json` re-classes samples inside outlines
   that LANDFIRE does not map (`Overlays` in vegetation.py, after the old-growth variants): the giant sequoia groves (NPS and
   USFS, 2024) become `ca_giant_sequoia_grove` (except water, barren, ice and meadow), desert upland scrub inside the Joshua
   tree's range (Little's atlas) `ca_joshua_tree_woodland`, and desert riparian and wet ground inside the fan palm's range
   `ca_fan_palm_oasis`. A missing outline file is reported and left out. tools/baker/README.md, "Overlays", says where they come
   from; `vegetation.py stats` and `expand` work without a cell and so leave the boxed rows and the outlines out.
13. **Runtime overlays** (2026-12-12). `runtimeOverlays` in `assets/realworld/config/vegetation-classes.json` re-class samples
   when the mod reads the map (`VegetationMap.Overlay`, applied in `ClassAt`, so trees, plants, wet-ground resources and
   `/rwveg here` all see it), with no re-bake. Each names circles (`places`: lat, lon, km), a highest elevation, classes that
   change anywhere inside (`from`) and classes that change only within `waterReach` blocks of a mapped stream's bank
   (`fromNearWater`, the baked water lines, NHD and derived). The one overlay so far is the fan palm oases: Little's range dots
   are rough (Palm, Andreas and Murray canyons, Borrego Palm Canyon and Thousand Palms all fall outside them) and LANDFIRE maps
   the groves, tens of metres wide, as desert scrub, desert sparse or bare rock, so the baked `ca_fan_palm_oasis` held only Dos
   Palmas. Inside eleven circles round the named oases, below 1,100 m, riparian and wet-meadow samples become the oasis, and
   desert scrub, desert sparse, barren, chaparral and salt desert scrub do within 5 blocks of a stream; the desert floor away
   from water keeps its class. What a California re-bake would do instead (not done): burn `ca_fan_palm_oasis` into the class
   map from a palm-oasis inventory (the oases' surveyed outlines, or NHD spring and seep points, buffered about 60 m, inside
   the Little range buffered 15 km) over desert classes, so the oasis shape comes from the source and the runtime circles can
   go; the oases with no wet sample at all (Thousand Palms, Oasis of Mara, Fortynine Palms, Lost Palms) would gain their own
   groves rather than palms along every wash near them.

Notes and doubts: Oregon ash is nearly gone everywhere (emerald ash borer). Sedge, rush, tule, beachgrass and pickleweed have ids since 2026-12-11 (with balsamroot, lupine, paintbrush, fireweed, skunkcabbage and evergreen huckleberry); the marsh and dune classes list them. Jeffrey pine, white fir, red fir, Alaska yellow-cedar and whitebark pine have ids of their own since 2026-12-11 (grown as their `nearest` until they have trees); curl-leaf mountain mahogany has none. `westside_young_wet_alder` is used only where EVT shows ruderal wet vegetation; the runtime can also use it for ground next to mapped streams. The `klamath_*` classes and `coastal_redwood` occur only in southwest Oregon, far outside the test area.

### Classes

| id | key | age (size mix young/mature/old) | trees/ha (density) | shrub | tree mix (%) | understory mix (%) |
|---|---|---|---|---|---|---|
| 1 | `water` | none | 0 (0) | 0 | - | - |
| 2 | `barren` | none | 0 (0) | 3 | - | - |
| 3 | `ice` | none | 0 (0) | 0 | - | - |
| 4 | `coastal_dune` | mature | 50 (25) | 60 | shorepine 75, sitkaspruce 15, westernhemlock 5, douglasfir 5 | beachgrass 30, salal 20, scotchbroom 20, huckleberry 11, evergreenhuckleberry 8, lupine 5 |
| 10 | `coast_spruce_hemlock` | mature | 410 (205) | 150 | sitkaspruce 34, westernhemlock 34, douglasfir 17, redcedar 8, redalder 4, vinemaple 2 | salal 26, swordfern 21, salmonberry 21, evergreenhuckleberry 15, huckleberry 13 |
| 11 | `coast_young_alder_spruce` | young | 330 (165) | 160 | sitkaspruce 35, westernhemlock 30, redalder 18, douglasfir 10, bigleafmaple 5, willow 2 | salmonberry 30, swordfern 17, blackberry 13, salal 9, thimbleberry 9, fireweed 8, evergreenhuckleberry 5 |
| 12 | `westside_df_hemlock` | mature | 300 (150) | 140 | douglasfir 55, westernhemlock 22, redcedar 8, bigleafmaple 5, vinemaple 4, grandfir 3 | swordfern 33, salal 19, oregongrape 14, huckleberry 9, oxalis 9, evergreenhuckleberry 6 |
| 13 | `westside_young_df_alder` | young | 380 (190) | 150 | douglasfir 50, bigleafmaple 18, redalder 12, westernhemlock 8, redcedar 5, vinemaple 5 | swordfern 18, salmonberry 18, brackenfern 14, blackberry 9, thimbleberry 9, fireweed 8 |
| 14 | `westside_young_wet_alder` | young | 370 (185) | 170 | redalder 40, bigleafmaple 15, cottonwood 12, redcedar 10, willow 10, douglasfir 7 | salmonberry 26, swordfern 13, blackberry 13, thimbleberry 9, snowberry 9, skunkcabbage 6, fireweed 4, sedge 4 |
| 15 | `westside_hardwood_conifer` | mature | 340 (170) | 150 | redalder 38, bigleafmaple 24, douglasfir 14, westernhemlock 8, cottonwood 8, vinemaple 6 | swordfern 30, salmonberry 25, thimbleberry 10, oregongrape 10, brackenfern 10, snowberry 10, trillium 5 |
| 16 | `westside_dry_df_madrone` | mature (15/63/22) | 220 (110) | 120 | douglasfir 45, madrone 16, whiteoak 14, incensecedar 5, grandfir 5, bigleafmaple 5 | oregongrape 25, oceanspray 20, snowberry 15, scotchbroom 15, brackenfern 10 |
| 17 | `westside_young_dry` | young (70/22/8) | 300 (150) | 140 | douglasfir 42, whiteoak 15, madrone 10, bigleafmaple 10, ponderosapine 6, incensecedar 5 | oregongrape 19, oceanspray 19, snowberry 14, blackberry 14, scotchbroom 14, fireweed 5 |
| 18 | `silver_fir_hemlock` | mature | 380 (190) | 150 | noblefir 30, westernhemlock 28, douglasfir 15, redcedar 7, vinemaple 6, mountainhemlock 5 | huckleberry 30, rhododendron 15, swordfern 15, beargrass 10, oxalis 10 |
| 19 | `silver_fir_young` | young | 360 (180) | 170 | noblefir 28, douglasfir 25, westernhemlock 15, redalder 8, lodgepolepine 8, vinemaple 8 | huckleberry 25, beargrass 12, thimbleberry 12, ceanothus 12, fireweed 10, lupine 4, paintbrush 3 |
| 20 | `mountain_hemlock_fir` | old | 280 (140) | 110 | mountainhemlock 42, noblefir 22, subalpinefir 14, westernwhitepine 8, lodgepolepine 6, douglasfir 4 | huckleberry 31, beargrass 26, rhododendron 9, ceanothus 9, manzanita 9, lupine 6, paintbrush 6 |
| 21 | `subalpine_parkland` | old (25/30/45) | 130 (65) | 70 | mountainhemlock 38, subalpinefir 28, noblefir 10, lodgepolepine 9, engelmannspruce 9, alaskacedar 6 | huckleberry 17, bunchgrass 13, lupine 13, heather 12, mountainhuckleberry 10, paintbrush 9, beargrass 8, avalanchelily 8, westernanemone 6, partridgefoot 4 |
| 22 | `alpine_meadow` | young | 15 (8) | 50 | mountainhemlock 70, subalpinefir 30 | beargrass 20, bunchgrass 20, lupine 20, huckleberry 14, paintbrush 12 |
| 23 | `red_fir_forest` | old | 300 (150) | 100 | redfir 50, mountainhemlock 12, westernwhitepine 10, lodgepolepine 10, whitefir 8, sugarpine 5 | beargrass 19, huckleberry 19, ceanothus 14, manzanita 14, oregongrape 10, snowberry 10, bunchgrass 10, fireweed 4 |
| 24 | `valley_oak_ash_fir` | young (50/25/25) | 300 (150) | 130 | douglasfir 32, whiteoak 28, bigleafmaple 15, grandfir 6, redalder 5, madrone 4 | snowberry 20, blackberry 20, oceanspray 15, oregongrape 15, brackenfern 10 |
| 25 | `westside_bottomland` | mature | 350 (175) | 170 | cottonwood 28, redalder 22, bigleafmaple 18, willow 18, redcedar 5, oregonash 3 | blackberry 18, salmonberry 18, snowberry 14, swordfern 14, thimbleberry 9, skunkcabbage 8, sedge 5 |
| 26 | `westside_montane_riparian` | mature | 330 (165) | 170 | redalder 35, bigleafmaple 20, redcedar 14, westernhemlock 10, willow 10, vinemaple 7 | salmonberry 28, devilsclub 19, swordfern 19, thimbleberry 9, oxalis 9, skunkcabbage 6 |
| 27 | `wooded_swamp` | mature | 300 (150) | 150 | redalder 34, sitkaspruce 15, redcedar 15, willow 12, shorepine 8, westernhemlock 7 | salmonberry 22, skunkcabbage 20, swordfern 11, brackenfern 11, sedge 8 |
| 28 | `klamath_mixed_evergreen` | mature | 300 (150) | 150 | douglasfir 38, madrone 15, tanoak 12, chinquapin 8, myrtle 6, sugarpine 6 | oregongrape 22, huckleberry 18, salal 14, evergreenhuckleberry 10, swordfern 9 |
| 29 | `klamath_young` | young | 280 (140) | 150 | douglasfir 38, madrone 15, blackoak 10, ponderosapine 10, tanoak 8, whiteoak 6 | oregongrape 19, ceanothus 19, manzanita 14, scotchbroom 14, snowberry 10, fireweed 5 |
| 30 | `coastal_redwood` | old | 430 (215) | 150 | redwood 43, douglasfir 20, tanoak 8, myrtle 7, portorfordcedar 5, sitkaspruce 5 | swordfern 28, oxalis 24, evergreenhuckleberry 20, salal 8, huckleberry 8 |
| 31 | `klamath_mixed_conifer` | mature (12/60/28) | 200 (100) | 130 | douglasfir 29, ponderosapine 18, incensecedar 15, sugarpine 14, whitefir 6, blackoak 5 | oregongrape 20, ceanothus 20, manzanita 15, brackenfern 15, snowberry 10, huckleberry 10, beargrass 5, oceanspray 5 |
| 32 | `klamath_oak_woodland` | mature (10/55/35) | 220 (110) | 120 | whiteoak 35, blackoak 28, madrone 14, ponderosapine 10, douglasfir 8, incensecedar 3 | manzanita 20, bunchgrass 20, ceanothus 15, oceanspray 10, brackenfern 10 |
| 33 | `klamath_open_pine` | mature | 140 (70) | 100 | ponderosapine 42, incensecedar 14, douglasfir 14, sugarpine 10, portorfordcedar 5, madrone 5 | manzanita 22, ceanothus 17, bunchgrass 17, beargrass 9, oregongrape 9, balsamroot 5, lupine 5, paintbrush 4 |
| 34 | `chaparral` | mature | 20 (10) | 200 | liveoak 35, graypine 20, knobconepine 15, whiteoak 15, madrone 10, ponderosapine 5 | chamise 30, manzanita 25, ceanothus 25, toyon 5, scruboak 5, oceanspray 4, bunchgrass 3, buckwheat 3 |
| 35 | `east_ponderosa` | mature (10/60/30) | 120 (60) | 100 | ponderosapine 82, whiteoak 4, westernjuniper 4, lodgepolepine 4, grandfir 3, incensecedar 3 | bunchgrass 24, bitterbrush 16, cheatgrass 12, balsamroot 10, ceanothus 8, lupine 6, paintbrush 5 |
| 36 | `east_dry_mixed_conifer` | mature | 220 (110) | 120 | ponderosapine 35, douglasfir 27, grandfir 15, westernlarch 10, lodgepolepine 5, incensecedar 3 | snowberry 23, ceanothus 14, oregongrape 14, bunchgrass 14, bitterbrush 9, lupine 5, balsamroot 4 |
| 37 | `east_moist_mixed_conifer` | mature (33/33/34) | 380 (190) | 130 | grandfir 25, douglasfir 21, westernlarch 18, engelmannspruce 10, westernwhitepine 8, redcedar 5 | huckleberry 24, snowberry 14, thimbleberry 14, ceanothus 10, oregongrape 10, fireweed 4 |
| 38 | `lodgepole_forest` | mature (50/45/5) | 340 (170) | 90 | lodgepolepine 90, subalpinefir 4, mountainhemlock 3, ponderosapine 3 | bunchgrass 18, huckleberry 18, beargrass 18, bitterbrush 18, ceanothus 9, lupine 5, paintbrush 4 |
| 39 | `subalpine_spruce_fir` | old | 300 (150) | 100 | subalpinefir 38, engelmannspruce 32, lodgepolepine 10, mountainhemlock 8, westernwhitepine 7, westernlarch 5 | huckleberry 32, beargrass 18, bunchgrass 14, ceanothus 14, snowberry 9, lupine 5, paintbrush 4 |
| 40 | `juniper_woodland` | mature (40/20/40) | 70 (35) | 150 | westernjuniper 90, ponderosapine 7, lodgepolepine 3 | sagebrush 24, bunchgrass 20, cheatgrass 20, balsamroot 10, bitterbrush 8, paintbrush 6, lupine 5 |
| 41 | `aspen_stand` | mature | 280 (140) | 120 | aspen 70, grandfir 5, subalpinefir 5, lodgepolepine 5, engelmannspruce 5, willow 5 | snowberry 29, bunchgrass 19, thimbleberry 14, ceanothus 14, brackenfern 10, lupine 5 |
| 42 | `mountain_shrub` | mature | 20 (10) | 170 | westernjuniper 30, aspen 25, ponderosapine 20, vinemaple 15, willow 10 | snowberry 25, oceanspray 17, bitterbrush 13, ceanothus 13, sagebrush 8, balsamroot 6, lupine 5, paintbrush 4 |
| 43 | `sagebrush_steppe` | mature | 0 (0) | 140 | - | sagebrush 36, bunchgrass 16, cheatgrass 12, balsamroot 10, rabbitbrush 8, lupine 5, paintbrush 5 |
| 44 | `cheatgrass_steppe` | young | 0 (0) | 100 | - | cheatgrass 52, rabbitbrush 19, sagebrush 10, bunchgrass 10, balsamroot 5 |
| 45 | `bunchgrass_steppe` | mature | 0 (0) | 40 | - | bunchgrass 42, cheatgrass 18, balsamroot 9, lupine 6, paintbrush 5, phlox 5, lomatium 5, buckwheat 4 |
| 46 | `salt_desert_scrub` | mature | 0 (0) | 90 | - | rabbitbrush 35, cheatgrass 25, sagebrush 20, bunchgrass 20 |
| 47 | `eastside_riparian` | mature | 300 (150) | 170 | cottonwood 30, willow 30, aspen 12, waterbirch 8, redalder 6, ponderosapine 6 | snowberry 24, bunchgrass 16, wildrose 12, thimbleberry 12, blackberry 8, cheatgrass 8, reedcanarygrass 8, sedge 7 |
| 48 | `wet_meadow` | mature | 70 (35) | 80 | willow 50, redalder 20, cottonwood 15, oregonash 5, sitkaspruce 5, aspen 5 | sedge 20, camas 16, snowberry 16, bunchgrass 12, rush 12, lupine 6 |
| 49 | `tidal_marsh` | mature | 8 (4) | 20 | sitkaspruce 50, willow 50 | pickleweed 30, sedge 25, tule 25, rush 20 |
| 50 | `disturbed_thicket` | young | 200 (100) | 230 | redalder 30, bigleafmaple 20, cottonwood 15, willow 15, douglasfir 10, whiteoak 8 | blackberry 40, scotchbroom 16, fireweed 10, englishivy 8, thimbleberry 8, snowberry 8, reedcanarygrass 6, knotweed 4 |
| 51 | `coast_spruce_hemlock_old` | old | 410 (205) | 150 | sitkaspruce 34, westernhemlock 34, douglasfir 17, redcedar 8, redalder 4, vinemaple 2 | salal 26, swordfern 21, salmonberry 21, evergreenhuckleberry 15, huckleberry 13 |
| 52 | `westside_df_hemlock_old` | old | 360 (180) | 140 | douglasfir 55, westernhemlock 22, redcedar 8, bigleafmaple 5, vinemaple 4, grandfir 3 | swordfern 33, salal 19, oregongrape 14, huckleberry 9, oxalis 9, evergreenhuckleberry 6 |
| 53 | `silver_fir_hemlock_old` | old | 380 (190) | 150 | noblefir 30, westernhemlock 28, douglasfir 15, redcedar 7, vinemaple 6, mountainhemlock 5 | huckleberry 30, rhododendron 15, swordfern 15, beargrass 10, oxalis 10 |
| 54 | `desert_scrub` | mature | 0 (0) | 55 | - | creosote 40, bursage 30, brittlebush 8, galleta 8, buckwheat 4, cholla 4, cheatgrass 4, pricklypear 2 |
| 55 | `desert_upland_scrub` | mature | 8 (4) | 80 | utahjuniper 70, pinyon 30 | blackbrush 30, creosote 15, bursage 10, mojaveyucca 10, buckwheat 10, bunchgrass 10, cheatgrass 10, cholla 5 |
| 56 | `ca_oak_savanna` | mature (15/50/35) | 50 (25) | 70 | blueoak 55, graypine 20, liveoak 12, valleyoak 5, buckeye 5, blackoak 3 | wildoats 45, bunchgrass 15, ceanothus 8, starthistle 7, manzanita 5, poisonoak 5, californiapoppy 5, lupine 5 |
| 57 | `ca_annual_grassland` | young | 6 (3) | 35 | valleyoak 60, blueoak 20, liveoak 10, willow 10 | wildoats 55, bunchgrass 12, starthistle 10, mustard 8, californiapoppy 5, lupine 5, goldfields 5 |
| 58 | `coastal_scrub` | mature | 4 (2) | 160 | liveoak 100 | coyotebrush 25, casagebrush 25, sage 15, buckwheat 12, wildoats 8, toyon 5, ceanothus 5, mustard 5 |
| 59 | `desert_sparse` | mature | 0 (0) | 18 | - | creosote 45, bursage 35, galleta 10, brittlebush 5, cheatgrass 5 |
| 60 | `hypermaritime_cedar_hemlock` | mature | 400 (200) | 150 | westernhemlock 40, redcedar 28, pacificsilverfir 10, sitkaspruce 8, alaskacedar 6, douglasfir 3 | huckleberry 25, deerfern 15, swordfern 15, salal 15, devilsclub 10, menziesia 10, oxalis 10 |
| 61 | `olympic_rainforest` | old (10/35/55) | 300 (150) | 120 | sitkaspruce 34, westernhemlock 30, bigleafmaple 12, vinemaple 8, redcedar 8, redalder 4 | swordfern 22, oxalis 18, deerfern 15, salmonberry 12, huckleberry 10, clubmoss 10, devilsclub 8, moss 5 |
| 62 | `ne_cedar_hemlock` | mature | 380 (190) | 140 | redcedar 28, westernhemlock 16, grandfir 14, douglasfir 12, westernlarch 10, westernwhitepine 6 | mountainhuckleberry 22, thimbleberry 14, ninebark 12, snowberry 10, ladyfern 10, devilsclub 8, beargrass 7, oregongrape 7 |
| 63 | `westside_montane_shrub` | mature | 16 (8) | 190 | noblefir 25, mountainhemlock 20, vinemaple 20, redalder 15, willow 10, subalpinefir 10 | sitkaalder 20, mountainhuckleberry 18, fireweed 14, thimbleberry 14, beargrass 10, mountainash 8, ceanothus 8, avalanchelily 4 |
| 64 | `alpine_heath_meadow` | young | 10 (5) | 60 | mountainhemlock 60, subalpinefir 30, alaskacedar 10 | heather 25, lupine 15, beargrass 12, avalanchelily 12, paintbrush 10, bunchgrass 10, westernanemone 8, partridgefoot 8 |
| 65 | `scabland_steppe` | mature | 0 (0) | 80 | - | bunchgrass 35, stiffsage 25, buckwheat 18, balsamroot 8, phlox 6, sagebrush 4, rabbitbrush 4 |
| 66 | `deciduous_foothill_shrub` | mature | 20 (10) | 170 | ponderosapine 40, aspen 25, douglasfir 20, rockymaple 10, waterbirch 5 | serviceberry 18, snowberry 18, wildrose 14, bunchgrass 14, chokecherry 8, ninebark 8, oceanspray 6, balsamroot 6 |
| 67 | `east_subalpine_parkland` | old (25/30/45) | 130 (65) | 70 | subalpinefir 32, engelmannspruce 22, whitebarkpine 18, subalpinelarch 12, lodgepolepine 10, mountainhemlock 6 | mountainhuckleberry 22, bunchgrass 18, beargrass 14, lupine 14, heather 12, paintbrush 10, partridgefoot 5, buckwheat 5 |
| 68 | `ca_valley_oak_savanna` | mature (10/45/45) | 40 (20) | 70 | valleyoak 70, blueoak 10, liveoak 10, buckeye 5, sycamore 5 | wildoats 45, bunchgrass 15, starthistle 10, mustard 8, californiapoppy 5, lupine 5, elderberry 4, wildgrape 4 |
| 69 | `ca_live_oak_woodland` | mature (10/55/35) | 220 (110) | 130 | liveoak 62, myrtle 10, blueoak 6, madrone 6, blackoak 6, sycamore 4 | wildoats 20, poisonoak 18, toyon 12, coyotebrush 10, ceanothus 8, swordfern 6, manzanita 6, elderberry 5 |
| 70 | `ca_valley_riparian` | mature | 350 (175) | 170 | fremontcottonwood 25, valleyoak 25, willow 20, sycamore 10, whitealder 8, oregonash 7 | wildgrape 18, blackberry 16, wildoats 10, sedge 10, elderberry 10, arundo 8, mugwort 8, poisonoak 8 |
| 71 | `ca_sierra_mixed_conifer` | mature (12/58/30) | 200 (100) | 130 | whitefir 22, ponderosapine 22, incensecedar 18, sugarpine 14, blackoak 10, jeffreypine 4 | mountainmisery 22, ceanothus 20, manzanita 18, brackenfern 14, snowberry 6, lupine 6, poisonoak 5, paintbrush 5 |
| 72 | `ca_jeffrey_pine` | mature (15/55/30) | 120 (60) | 110 | jeffreypine 75, whitefir 8, lodgepolepine 7, incensecedar 5, westernjuniper 5 | sagebrush 25, bitterbrush 22, manzanita 15, bunchgrass 14, ceanothus 10, rabbitbrush 6, lupine 4, buckwheat 4 |
| 73 | `ca_pinyon_juniper` | mature (30/40/30) | 140 (70) | 110 | pinyon 55, utahjuniper 35, westernjuniper 5, jeffreypine 5 | sagebrush 25, bunchgrass 15, blackbrush 15, bitterbrush 12, rabbitbrush 10, cheatgrass 10, buckwheat 8, mojaveyucca 5 |
| 74 | `limber_bristlecone_woodland` | old (15/30/55) | 60 (30) | 60 | bristleconepine 80, whitebarkpine 20 | sagebrush 30, bunchgrass 30, buckwheat 20, phlox 10, rabbitbrush 10 |
| 75 | `sierra_subalpine` | old (20/35/45) | 150 (75) | 70 | lodgepolepine 30, whitebarkpine 25, mountainhemlock 15, bristleconepine 10, westernwhitepine 10, redfir 5 | bunchgrass 25, lupine 15, heather 15, paintbrush 12, manzanita 10, buckwheat 10, phlox 8, sagebrush 5 |
| 76 | `ca_joshua_tree_woodland` | mature | 10 (5) | 90 | joshuatree 85, utahjuniper 10, pinyon 5 | blackbrush 22, creosote 15, bursage 10, mojaveyucca 10, buckwheat 10, galleta 10, cholla 8, cheatgrass 8 |
| 77 | `ca_giant_sequoia_grove` | old (10/30/60) | 220 (110) | 110 | giantsequoia 30, whitefir 22, sugarpine 15, incensecedar 12, ponderosapine 6, redfir 5 | brackenfern 18, ceanothus 14, mountainmisery 12, lupine 10, thimbleberry 8, manzanita 8, snowberry 6, sedge 6 |
| 78 | `ca_desert_riparian_bosque` | mature | 160 (80) | 130 | mesquite 30, fremontcottonwood 20, willow 20, tamarisk 20, paloverde 5, fanpalm 5 | arrowweed 20, saltgrass 15, tule 10, arundo 10, creosote 10, rush 8, iodinebush 8, sedge 7 |
| 79 | `ca_fan_palm_oasis` | mature | 300 (150) | 120 | fanpalm 80, fremontcottonwood 10, mesquite 5, willow 5 | saltgrass 25, rush 20, sedge 15, arrowweed 15, tule 10, arundo 10, creosote 5 |
| 80 | `ca_ruderal_forest` | young | 300 (150) | 120 | eucalyptus 60, montereypine 10, montereycypress 10, fanpalm 10, liveoak 10 | wildoats 20, englishivy 15, blackberry 10, iceplant 8, pampasgrass 8, mustard 8, coyotebrush 8, arundo 6 |
| 81 | `ca_feral_urban` | young | 60 (30) | 90 | eucalyptus 30, fanpalm 25, liveoak 15, montereypine 10, montereycypress 5, sycamore 5 | wildoats 35, mustard 15, starthistle 8, englishivy 8, iceplant 6, pampasgrass 6, coyotebrush 6, fennel 6 |
| 82 | `ca_salt_desert_scrub` | mature | 0 (0) | 90 | - | saltbush 40, iodinebush 15, saltgrass 15, bursage 8, creosote 8, cheatgrass 8, pickleweed 6 |
| 83 | `ca_closed_cone` | mature | 260 (130) | 140 | montereypine 40, montereycypress 25, knobconepine 15, liveoak 15, shorepine 5 | coyotebrush 25, poisonoak 15, ceanothus 15, manzanita 10, sage 10, wildoats 10, swordfern 8, iceplant 7 |
| 84 | `playa` | none | 0 (0) | 0 | - | - |
| 85 | `ca_cholla_garden` (runtime overlay only) | mature | 0 (0) | 55 | - | cholla 50, creosote 20, bursage 15, galleta 5, cheatgrass 5, brittlebush 5 |
| 86 | `east_cascade_mesic_mixed` (Washington) | mature (33/33/34) | 380 (190) | 130 | grandfir 22, douglasfir 20, westernlarch 10, pacificsilverfir 8, engelmannspruce 8, westernhemlock 8, vinemaple 6 | mountainhuckleberry 22, thimbleberry 14, snowberry 10, oregongrape 9, beargrass 9, ninebark 6, brackenfern 5, fireweed 5 |
| 87 | `palouse_steppe` (Washington) | mature | 8 (4) | 40 | ponderosapine 100 | bunchgrass 40, snowberry 10, balsamroot 9, wildrose 8, lupine 7, cheatgrass 6, shootingstar 5, lomatium 5, phlox 5 |
| 88 | `eastside_riparian_wa` (Washington) | mature | 300 (150) | 170 | cottonwood 28, willow 25, waterbirch 12, aspen 8, ponderosapine 4, douglasfir 4 | wildrose 20, snowberry 18, reedcanarygrass 15, sedge 14, bunchgrass 12, rush 10, serviceberry 5, knotweed 4 |
| 89 | `puget_lowland_invaded` (Washington) | young | 200 (100) | 230 | redalder 30, bigleafmaple 20, cottonwood 12, willow 10, douglasfir 10 | blackberry 30, englishivy 15, scotchbroom 10, thimbleberry 8, snowberry 8, fireweed 7, knotweed 6, reedcanarygrass 6 | 
| 90 | `ca_foothill_riparian` (California) | mature | 260 (130) | 170 | sycamore 25, liveoak 18, whitealder 15, willow 15, fremontcottonwood 10, myrtle 7, buckeye 5, valleyoak 5 | poisonoak 18, wildoats 16, wildgrape 14, mugwort 10, elderberry 10, sedge 10, blackberry 10, rush 6, arundo 6 |

Ids 54 to 59 are **California's** (2026-12-10; Oregon and Washington have almost none of them): the warm deserts, the
foothill oak savanna, the annual grassland of the Central Valley and the coast, and coastal sage scrub. Ids 60 to 83
(2026-12-11, docs/CONTENT-WA-CA.md) are **Washington's and California's**: the Olympic rainforest, hypermaritime and inland
cedar-hemlock, avalanche-chute shrub, heather meadow, scabland and foothill shrub, east-slope parkland (60 to 67); the
California valley oak, live oak and riparian forest, the Sierra's mixed conifer, Jeffrey pine, pinyon, bristlecone and
subalpine woodland, Joshua tree woodland, sequoia groves, desert bosque and palm oases, the ruderal and feral-city forests,
salt desert and closed-cone forest (68 to 83). Since 2026-12-11 every California and Washington class names the real species
and plants (blue oak, gray pine, creosote, wild oats, heather); until a content mod has their trees and blocks they grow as
their `nearest` and `understoryNearest` stand-ins (see "Species ids"). Vanilla's own cactus patches (barrel, saguaro) still
grow where vanilla's climate limits put them. Id 84, `playa` (2026-12-12), is the dry lake beds of all three states (until then
barren): bare ground whose clay and salt crust are laid by the soil rewrite (see "Playa").

Ids 51 to 53 are the **old-growth variants** of 10, 12 and 18: the same species, the old size mix and the old stem count, written
by the baker only where existing forest is mapped tall (see "How the crosswalk decides", point 9). Classes without a size mix
in the age column use their age's default (young 75/25/0, mature 20/65/15, old 15/35/50); the mature default is the "legacy
giants" share.

## Ordinary worlds

Since 0.920.0-pre.1 Flora & Fauna works without Real World. In a world that is not a Real World one, its trees and plants join vanilla's
own lists, each with a climate, as other flora mods' do. Nothing of vanilla's lists is taken out or changed, so a mod that filters them
(Biomes) sees ours too. Real World worlds do not use any of this: there Real World places our plants itself.

- **Code:** `realworldassets/src/Ordinary/OrdinaryFlora.cs` hooks the standard world generator at start and adds the trees to vanilla's
  `treeGenProps.TreeGens` and the plants to its block patches. `WildTree.cs` wraps a tree generator for this: our trees are drawn to real
  heights, up to about 100 blocks, and an ordinary world has some 146 blocks over its sea, so a tree too tall for the sky over its
  ground is grown smaller, and not at all where even its smallest size would not fit (4 blocks of open sky are kept over the top). A tall tree
  keeps its distance from trunks already standing. This is why the coast redwood and the giant sequoia are rare and grow only where they fit.
- **Trees:** the `ordinary` block of each `worldgen/rw-trees/<species>.json` (weight, minTemp/maxTemp, minRain/maxRain, minForest/maxForest,
  minHeight/maxHeight in vanilla's units at the spot, and `sizeWeights` for young, mature and old). One variant per size class is added, with the
  species' weight split by the size weights. Introduced species (eucalyptus and others) have their own climate like the rest.
- **Plants:** `worldgen/rw-ordinarypatches/*.json`, vanilla's block patch format (85 patches in `understory.json`, written by
  `tools/assets/understory/make_ordinary_patches.py`), placed by climate at densities like vanilla's berry bushes, flowers, ferns and reeds.
- **Checking the picks:** `python tools/assets/ordinary_trees.py` evaluates the game's pick over a grid of climates and fails when a species is
  nowhere picked, when our trees are over 65 % of the picks where vanilla has trees of its own, or when redwood and giant sequoia together are
  over 3 % of the picks anywhere. `--detail` lists the top species of each climate.
- **Existing worlds:** the pack can be added to a world that already exists. Trees and plants appear only in chunks generated afterwards.
- **Biomes:** our species carry the realms of the Biomes mod by their native (pre-Columbian) ranges: most are Pacific Nearctic, eucalyptus is
  Australasian, other introduced plants only their home realms. Biomes needs a new world.

## Adding a tree

Most species' treegen is generated: edit the table in `tools/assets/species/_form_treegen.py` (heights in `_form_table.py`) and run it (`tools/.venv/Scripts/python.exe tools/assets/species/_form_treegen.py [id ...]`), then `make_tree.py <id> --no-textures` for the sapling generator, instead of hand-editing the JSON.

Douglas-fir (`douglasfir`) is the worked example: copy its files and follow these steps. Every file below belongs to one
species, so species workers never touch the same file.

### How a tree is built

Each species gets **its own blocks** in Real World Asset Pack's domain (realworldassets), made by vanilla's classes (BlockLog, BlockLeaves,
BlockSapling, ItemTreeSeed, ...): logs, leaves, branchy leaves, a sapling, a tree seed, planks, and vanilla's cheap
building blocks of a wood (debarked log, plank slab and stairs, wooden fence and gate, support beam). Vanilla's wood list
(`game:worldproperties/block/wood.json`) is **not** patched: that would give every woodtyped block in vanilla and in
other mods (about 30 vanilla blocktypes, boats, shields, roofing, ...) a variant for each of our 50 species, each needing
about 50 textures and 60 names, and any other mod with its own per-wood textures would show missing textures. Instead a
species' logs saw into **vanilla boards of its nearest vanilla wood** (`productWood`), so they work in every vanilla
recipe, and two logs and a saw make 6 of the species' own planks (for building with its look). The tree generators are
ours (`realworldassets:<id>-<size>`) and are **not** in vanilla's treengenproperties.json file; the roster (src/Climate/TreeRoster.cs)
places them in Real World worlds, and in ordinary worlds the pack adds them to vanilla's list at world start (see "Ordinary worlds").

**What a player can do with a species**, as with a vanilla tree (in any world, not only Real World ones: vanilla's
TreeGeneratorsUtil registers every domain's worldgen/treegen, so `realworldassets:<id>-sapling` resolves everywhere):

- **Grow it.** Leaves drop the species' tree seed (`realworldassets:treeseed-<id>`, vanilla's ItemTreeSeed with a vanilla seed
  shape: pine cone, acorn, samara, ...) and sticks, as vanilla 1.22's leaves do (they drop seeds, not saplings).
  The per-block seed rates are vanilla's scaled down (conifer 0.01 / branchy 0.025, broadleaf 0.02 / 0.05), because our
  trees have 5–10 times vanilla's leaf blocks, so a felled tree gives about as many seeds as a vanilla one. Shift +
  right click on soil plants a seed, which sprouts into the sapling in a day or two (a dirt mound meanwhile:
  realworldassets/assets/realworldassets/shapes/block/plant/dirtmound.json, a copy of vanilla's, since BlockEntitySapling looks it up in the
  sapling's domain); the sapling matures in `saplingMatureDays` at 5 °C or warmer and grows the species'
  **sapling tree** `realworldassets:<id>-sapling`. make_tree.py writes that generator from `<id>-young` with its
  `sizeMultiplier` scaled so the tree is half the young tree's height, 6–14 m (or `saplingHeight`) at the sapling's
  average size: BlockEntitySapling grows at a size of 0.6–1.1, which with our 1:1 young generators would be a
  25–35 m tree. A sapling goes in a flower pot or planter too (vanilla's potted sapling shape, the species' textures).
- **Fell it**: vanilla's axe felling and leaf decay (the `wood` variant is the felling group).
- **Use the wood.** A log saws into 12 vanilla boards of `productWood` (every vanilla wood recipe: doors, chests,
  barrels, ladders, ...), splits into 4 firewood with an axe (firepit fuel, firewood piles, charcoal pits: vanilla's
  firewood), burns in a firepit itself (`burnDuration`), and makes the species' own planks (2 logs and a saw: 6). An axe,
  a hammer and a log make a debarked log, which saws into 3 support beams (vanilla's recipes). The species' planks make
  its slabs (2 planks: 4) and stairs (3 planks in a stair: 4), fence (stick, planks, stick: 8) and fence gate (2 rows
  of stick, planks, stick: 2); slabs, stairs and planks saw back into boards. All pieces burn as vanilla's do.
- **Find it**: every block and the seed have names, handbook pages (grouped as vanilla groups them: one page per
  species' logs, all our leaves, saplings or seeds on one page each) and sit in vanilla's creative tabs (general, plus
  flora / construction / decorative / items as vanilla's own wood pieces).

### Files per species

| File | Made by | What |
|---|---|---|
| `tools/assets/species/<id>.json` | you | the spec: `id`, `name` (as in the lang), `kind` (`conifer` or `broadleaf`), `productWood` (a vanilla wood: pine, larch, oak, birch, maple, redwood, baldcypress, walnut, ...), `burnDuration`, `materialDensity`, optional `saplingMatureDays`, `seasonTint`/`climateTint` (vanilla colour maps, e.g. `seasonalLarch` for western larch, `climateDarkerPlantTint`; they tint the leaves, the branchy leaves and the sapling), `branchyShape`/`branchyShapeLod0`/`saplingShape` (vanilla shapes; the sapling defaults to `productWood`'s vanilla sapling), `seedShape` (a vanilla tree seed: pine, larch, redwood, birch, maple, oak, walnut, baldcypress, acacia; default by species, productWood, kind), `seedDrop` (seeds per leaf block, `{leaves, branchy}`; `saplingDrop` is its old name), `saplingHeight` (m), `saplingTreeGen` (to use another generator than the made `<id>-sapling`), `logSections` (true: also make 2 × 2 trunk quarter blocks, for generators with trunk `segment`s; redwood), `resin` (true for resinous conifers: also make `logresin.json`, vanilla's resin log, and put it in the species' tree generators, 1 log in 100 as vanilla's fir; optional `resinChance`), `tannin` (true: `tools/assets/make_crafting.py` writes barrel recipes for weak and strong tannin from its logs), `fellingSpread`, `lang` (overrides) |
| `tools/assets/species/<id>.py` | you | the texture recipe: `make(out)` calls the shared wood style `_woodstyle.write(out, "<id>")` (its `SPECIES["<id>"]` entry: bark, log ends, debarked, planks, branch); make_tree.py then writes the three leaf textures from the shared leaf style `_leafstyle.py` (its `SPECIES["<id>"]` entry). A new species adds an entry to each and copies an existing recipe; both styles use `tools/assets/texlib.py` (vanilla textures, tileable noise, cells, gradients) |
| `realworldassets/assets/realworldassets/textures/block/tree/<id>/` | script | `bark`, `bark-h` (bark turned a quarter, for lying logs), `bark2`, `bark2-h` (the second bark: a texture alternate on the log blocks, so tall trunks don't repeat), `treetrunk` (log end), `debarked`, `planks1`–`planks4`, `branch` (64 × 64, the twigs in branchy leaves), `leaves-large` (64 × 64), `leaves-small1`, `leaves-small2`; with `logSections` also `bark-2x2`, `bark2-2x2`, `treetrunk-2x2`, `debarked-2x2` (64 × 64); all 32 × 32 unless noted. make_tree.py also derives `treetrunk-debarked` (the debarked log's end: the rings mirrored out over the bark) unless the recipe writes it |
| `realworldassets/assets/realworldassets/shapes/block/tree/<id>/` | script | vanilla's branchy-leaves (`branchy`, `branchy-lod0`), sapling and potted-sapling shapes with the species' colour maps: vanilla bakes `seasonalFoliage` / `seasonalNeedles` into those shapes' leaf elements, which overrides the block's maps, and leaves the twig elements untinted |
| `realworldassets/assets/realworldassets/blocktypes/tree/<id>/` | script | `log.json`, `debarkedlog.json`, `leaves.json`, `leavesbranchy.json`, `sapling.json`, `planks.json`, `plankslab.json`, `plankstairs.json`, `woodenfence.json`, `woodenfencegate.json`, `supportbeam.json`, and `logsection.json` with `logSections` (slab, stairs, fence, gate, beam and section are vanilla's blocktypes, read from the game, with the species' variant and textures); `wildbeehive.json` (`realworldassets:wildbeehive-inlog-<id>`, vanilla's in-log wild hive in the species' bark, placed by `BeehiveGuard`); with `resin` also `logresin.json` (`realworldassets:logresin-{resin,resinharvested}-<id>-ud`: vanilla's resin log, a click harvests `game:resin`, 168 hours to refill; the shapes are shared copies in `shapes/block/tree/logresin/`) |
| `realworldassets/assets/realworldassets/itemtypes/tree/<id>/treeseed.json` | script | the tree seed (vanilla's seed shape and textures, ItemTreeSeed) |
| `realworldassets/assets/realworldassets/worldgen/treegen/<id>-sapling.json` | script | the sapling tree: `<id>-young` with a smaller `sizeMultiplier`; its first line records the young file's hash, and validate.py fails when the young generator changed since (run make_tree.py `<id>` `--no-textures`) |
| `realworldassets/assets/realworldassets/recipes/grid/tree/<id>.json` | script | log → 12 vanilla boards (saw), log → 4 firewood (axe), 2 logs → 6 planks (saw), planks → 4 boards (saw); axe + hammer + log → debarked log, debarked log → 3 support beams (saw); 2 planks → 4 slabs, 3 planks → 4 stairs, slab → 2 boards and stairs → 3 boards (saw), slab placement mode; stick + planks + stick → 8 fences, 2 × (stick, planks, stick) → 2 gates; with `logSections`, log section → 12 boards (saw) or 4 firewood (axe) |
| `realworldassets/assets/realworldassets/lang/parts/tree-<id>.json` | script | the block and seed names, and the planted seed's name (`game:treeseed-planted-<id>`: BlockEntitySapling asks for that key in the game domain) |
| `realworldassets/assets/realworldassets/worldgen/treegen/<id>-<size>.json` | you | one tree generator per size class: `young` (about 50 years), `mature` (about 100), `old` (old growth); others if the species needs them |
| `realworldassets/assets/realworldassets/worldgen/rw-trees/<id>.json` | you | the roster entry (below), `priority: 10` so it wins over the base mod's vanilla stand-in for the id (assets/realworld/worldgen/rw-trees/<id>.json, `priority: 0`; leave that one as it is) |
| `docs/vegetation/species/<id>.md` | tree research | the reference sheet (form, bark, wood, foliage, range, sources); add an "In the game" table like douglasfir.md's |

Block codes (`<id>` is the variant `wood`, so vanilla's tree felling, leaf decay and leaf colour variety work):
`realworldassets:log-{grown,placed}-<id>-{ud,ns,we}`, `realworldassets:leaves-{grown,grown1..grown7,placed}-<id>`,
`realworldassets:leavesbranchy-{…}-<id>`, `realworldassets:sapling-<id>-{free,snow}`, `realworldassets:planks-<id>-{ud,ns,we}`,
`realworldassets:debarkedlog-<id>-{ud,ns,we}`, `realworldassets:plankslab-<id>-{north,east,south,west,up,down}-{free,snow}`,
`realworldassets:plankstairs-<id>-{up,down}-{north,east,south,west}-{free,snow}`, `realworldassets:woodenfence-<id>-<sides>-free`,
`realworldassets:woodenfencegate-<id>-{n,w}-{opened,closed}-{left,right}-{free,snow}`, `realworldassets:supportbeam-<id>`, with
`logSections` `realworldassets:logsection-{grown,placed}-<id>-{ne,se,sw,nw}-{ud,ns,we}`; the item `realworldassets:treeseed-<id>`.
Doors, trapdoors, ladders, chests, barrels and the other woodtyped pieces need per-wood textures (doors) or are fine in
the vanilla wood the logs saw into, so they are made from `productWood` boards.

### Steps

1. Copy `tools/assets/species/douglasfir.json` and `douglasfir.py` to `<id>.json` and `<id>.py`; set the spec; rewrite the
   colour stops and patterns in the recipe for your species' reference sheet. Keep vanilla's style: 32 × 32, smooth
   clusters of pixels, no photo noise, vanilla's saturation (compare with vanilla's bark, treetrunk, debarked, planks).
   Leaf textures are **grey** with see-through gaps (52–58% cover); the game tints them by climate and season, so a
   darker grey gives a darker green. Measured targets, from vanilla and the Douglas-fir review
   (the Douglas-fir review is kept with the development notes):
   - **leaves:** grey mean about 120, max about 205–212 (higher reads as pale specks, lime once tinted), standard
     deviation 38–45. Keep the needle lightness in a narrow band (Douglas-fir: 0.44–0.76) with a shadow no darker than
     0.30. Draw no isolated single pixels: `texlib.despeckle` removes them. A wide band, or single pixels, reads as a
     dithered checkerboard in game;
   - **wood** (bark, bark-h, log ends, debarked, planks, branch): add an entry for the species to `SPECIES` in
     `tools/assets/species/_woodstyle.py` and end the recipe's `make(out)` with `_woodstyle.write(out, "<id>")`
     (every species' recipe does). The style is built from vanilla's own pixels: bark from one or two vanilla barks
     (`src`, the closest vanilla relatives) with their edge shading divided out, re-patterned, shaped by a soft species
     pattern (`macro`: furrows, plates, scales, strips, blocks, smooth), coloured through a palette (`pal`, dark to light;
     `pal2` for furrows of another colour, `patches` for lichen, peel or moss, `lent` for lenticels) and given vanilla's
     per-pixel hue jitter and rounded-log edge darkening; log ends recolour vanilla's log-end template (`heart`, `sap`,
     `tt`); debarked, planks and branch recolour vanilla's (`debsrc`, `planksrc`) by colour gain, keeping their seams and
     contrast. `bark-h` gets its own seed, so lying and standing logs don't share landmarks; `bark2` (and `bark2-h`,
     `bark2-2x2`) is another seed's bark whose top and bottom rows are the first bark's, so any stack joins, and
     make_tree.py lists it as the bark's texture alternate in log.json and logsection.json. Check with
     `tools/.venv/Scripts/python.exe tools/assets/stylecheck.py bark <id> --sheet DIR` (and treetrunk, debarked, planks):
     every number inside vanilla's bands, and the sheet should not let you tell ours from vanilla's rows by style.
     (The wood style review is kept with the development notes.)
2. Make the files: `tools/.venv/Scripts/python.exe tools/assets/make_tree.py <id>` (it runs your recipe, then writes the
   blocktypes, recipes and lang part; `--no-textures` skips the recipe). Never edit its outputs by hand: change the spec
   or the recipe and run it again.
3. Look at your textures at 8× next to vanilla's before going in game (any image viewer; `texlib.save` writes PNGs).
4. Write the tree generators (vanilla's format, worldgen/treegen/*.json; read douglasfir-*.json's comments). The rules
   that matter at 1:1:
   - height in blocks ≈ (size × `sizeMultiplier` − `dieAt`) / trunk `widthloss`, with size from the roster;
   - the trunk is logs while its width is 0.3 or more, then branchy leaves (0.1–0.3) and leaves: a larger `widthloss`
     gives a shorter leafy leader. Branchy leaves alone read as a brown stick, so the leader needs limbs beside it;
   - **limbs use their parent's `dieAt`**, so the trunk's `dieAt` also stops the limbs. Raising it to shorten the leader
     strips the top limbs and leaves a longer bare top. To get foliage up to the leader, grow the limbs' share toward the
     top instead: a low `branchWidthMultiplier` (about 0.10) with `branchWidthMultiplierEvolve` linear 0.2–0.3;
   - a branch's length ≈ its start width / its `widthLoss`, its start width = the trunk's width there × the trunk's
     `branchWidthMultiplier` (`branchWidthMultiplierEvolve` linear grows it toward the top: rounder or flatter crowns).
     Check crown width and block count in treepreview after every change; both grow fast;
   - `branchStart` is the fraction of the trunk that is clear bole; `branchSpacing` and `branchQuantity` set how dense the
     crown is; `branchVerticalAngle` 1.57 is level, more droops; `angleVertEvolve` linear negative turns the tips up;
   - a 2 × 2 bole: three extra trunks at dx/dz 1.5 with `widthMultiplier` below 1 and `branchQuantity` 0; they share
     trunk 0's `dieAt` and `widthloss` (vanilla's rule), so their `widthMultiplier` sets how high they go;
   - name every block with its domain (`realworldassets:log-grown-<id>-ud`, `game:attachingplant-spottymoss`). Cap heights at
     what the species reaches (old growth 70–75 m at most); tall trees cost blocks, not form.
5. Write the roster entry `realworldassets/assets/realworldassets/worldgen/rw-trees/<id>.json`:
   ```
   {
       species: "<id>",
       priority: 10,
       sizes: {
           young:  { generator: "realworldassets:<id>-young",  minSize: 0.8,  maxSize: 1.2 },
           mature: { generator: "realworldassets:<id>-mature", minSize: 0.85, maxSize: 1.15 },
           old:    { generator: "realworldassets:<id>-old",    minSize: 0.95, maxSize: 1.16 }
       },
       trial: { weight: 100, minTemp: -8, maxTemp: 22, minRain: 50, maxRain: 255, minHeight: 0, maxHeight: 0.8,
                sizeWeights: { young: 40, mature: 45, old: 15 } }
   }
   ```
   `sizes` is what the vegetation classes use (class `age` young / mature / old picks the size class); `trial` is the
   interim climate pick (vanilla's units: °C, rain 0–255, height a fraction of the world height; weights relative to the
   other entries') used only where a world has no vegetation data. Leave `trial` out to keep a species out of that pick. No C#
   changes: TreeRoster reads every file in the folder.
6. Merge the names and check everything: `tools/.venv/Scripts/python.exe tools/assets/merge_lang.py`, then
   `tools/.venv/Scripts/python.exe tools/assets/validate.py <id>` (JSON parses; every texture every variant uses exists,
   shape textures included; sizes and leaf style; names for every block code; generators, roster and recipes name things
   that exist). Fix until it prints OK.
7. In game: copy `tools/clientrig/scenarios/functional-trees.yaml` to `<your owner name>-<id>.yaml`, change the
   species, and run `tools/clientrig/rig-locked.sh tools/clientrig/scenarios/<that>.yaml <out dir>`. The commands it
   uses (server admins):
   - `/rwtree lineup <id> [ahead] [vanilla generator]` grows each size class side by side `ahead` blocks in front (and a
     vanilla tree, e.g. `fir`, to compare), clearing trees in the way, and prints each tree's height;
   - `/rwtree grow <id> [size] [scale] [ahead]` grows one tree;
   - `/rwtree build <id> [ahead]` places its building blocks in a row (debarked logs upright and lying, slab, stairs,
     fence, gate, log section);
   - `/rwtree sapling <id>[,<id>...] [ahead] [spacing]` plants saplings in a row and makes them due now, so each
     BlockEntitySapling grows its tree within seconds (at 5 °C or warmer), and reports the heights;
   - `/rwtree show <id> [ahead]` places the species' blocks in a row (logs upright and lying, planks, leaves, branchy
     leaves, sapling);
   - `/rwtree hive <log code> [ahead]` stands five upright logs and runs vanilla's wild beehive worldgen placement on
     them: `game:log-grown-oak-ud` gets a hive in the trunk, and so do our logs (vanilla has in-log hives only for its own
     woods and threw on ours, losing the chunk column's Vegetation pass; `src/Climate/BeehiveGuard.cs` places our
     `realworldassets:wildbeehive-inlog-<id>` instead);
   - `/rwtree list` lists the roster.
   Read every screenshot: compare bark, wood, needles or leaves and crown form with vanilla's trees and with the
   reference sheet, and the printed heights with the sheet. The report must show no startup issues and no "No block
   found" or texture warnings in the logs.

### Custom colour maps

The leaf tint is `mix(climate map, season map, seasonWeight)` times the grey leaf texture (about 0.92 season in west-side
Oregon). Vanilla's season maps (`seasonalOak`, `seasonalFoliage`, ...) are 128 x 16 pngs: x is the time of year (0 = start
of the calendar year, jan..dec left to right, plus +-0.05 noise per block), y is one of 16 rows chosen per block by
noise. A species that needs a colour no vanilla map reaches (olive-bronze oak, yellow-green chinquapin, silvery
willow, a pink spring flush) gets its own **season** map:

1. Write `tools/assets/colormaps/<name>.json`: `code` (alphanumeric, starts `realworld`) and `keys`, colours by month
   name (the middle of the month) or number 0..1, linear in RGB and wrapping round the year. A key may be a pair
   (`["#7A7A2A", "#8D623A"]`): row 0 gets the first colour, row 15 the second, so one tree shows both. Optional
   `rowJitter` and `rowShift`. See `colormaps/whiteoakautumn.json`. Add `"deciduous": true` for a tree that drops
   its leaves: the real climate (`RealClimate`) fades the winter season tint back to green where the winter is mild,
   which is right for evergreens but would leave a bare oak green in January; a flagged map (and vanilla's
   `seasonalOak`, `seasonalBirch`, `seasonalMaple`, `seasonalLarch`, ... listed in `RealClimate.DeciduousSeasonMaps`)
   keeps its winter colour.
2. `python tools/assets/make_colormap.py <name>` writes `realworldassets/assets/realworldassets/textures/environment/seasons/<name>.png` and
   `realworldassets/assets/realworldassets/patches/colormap-<name>.json` (a patch adding the map to `game:config/colormaps.json`).
   Or put `"seasonMap": "<name>"` in the species spec: `make_tree.py` then makes the map and uses its code as the
   species' `seasonTint` (a `seasonTint` in the spec still wins), on the leaves blocks and the branchy and sapling shapes.
3. Preview offline: `treerender.py <species> --month oct --season-map realworldSeasonalWhiteoakAutumn`.
4. `validate.py` checks the patch, the png (16 rows) and that every `seasonColorMap` in our blocks and shapes exists.

Limits (from the game's code): the shader holds 40 maps (vanilla uses 26, so 14 are ours), so keep them few and share
one among species; a **climate** map cannot be custom (its index has 4 bits, the first 15 maps only), so a species
keeps a vanilla `climateTint`. To change a leaf colour you cannot reach with the season map, change the grey texture's
brightness or the climate map choice. Checked in game: a block-level and an element-level `seasonColorMap` both pick up a custom map.

**Making room for other mods.** The game does not check the limit of 40: with one map more, every client crashes while it joins
(`IndexOutOfRangeException` in `ClientWorldMap.PopulateColorMaps`). Vanilla and ours fill it, so any mod that adds a map is too many
(Wildcraft: Fruits and Nuts adds four). `realworldassets/src/ColorMapRoom.cs` then takes as many of ours out of the atlas as are over and
points each at a similar map, least noticeable first (its `Shares` list; mean colour difference over the year). With Wildcraft these are
needlescool, chinquapingold, blackoakflush and dogwood. Up to 13 can share. A new map of ours belongs in that list too. With 40 or
fewer nothing changes. The server never crashes from this, so test another mod's compatibility with a real client.

### For the placer (milestone M6)

`TreeRoster.Instance(speciesId, sizeClass, rnd, mossChance)` returns a `TreeGenInstance` ready to
`GrowTree(blockAccessor, groundPos, rnd)`; `TreeRoster.Variant(speciesId, sizeClass)` the `TreeVariant` (generator and
size range); `TreeRoster.PickSize(speciesId, rnd)` a size class by the trial size weights; `TreeRoster.All` every
species; `TreeRoster.Resolve(speciesId, sizeClass, out used)` the variant to grow, standing in the nearest species and size
class that exist for missing ones. The placer is src/Worldgen/VegetationPlacement.cs (section "Placement" below); the trial
pick now runs only where a world has no vegetation data.

## Understory

The plants are Real World Asset Pack's blocks (the `realworldassets` domain), made to behave like vanilla's. All are in realworldassets/assets/realworldassets/blocktypes/plant/.

| Block (code) | Plants (type) | Built on (vanilla) |
|---|---|---|
| `fruitingbush-wild-<type>` | salal, huckleberry, salmonberry, thimbleberry, blackberry, oregongrape | `fruitingbush` (same class, behaviours and block entity: flowering, ripening and ripe stages, harvested by right-click, dormancy in cold). Shapes are vanilla's berry bush shapes (small, medium, large). Harvest gives vanilla fruit: blueberry (salal, huckleberry, Oregon grape), raspberry (salmonberry, thimbleberry), blackberry. Leaves are tinted by `climatePlantTint` and the season; berry and flower colours are in our textures. Only the `wild` state exists. A knife takes a cutting (`cuttingBlockCodeByType`), which is vanilla's `fruitingbushcutting` of the same fruit, so a cutting grows the vanilla blueberry, raspberry or blackberry bush and can be farmed. |
| `shrub-<type>` | sagebrush, bitterbrush, rabbitbrush, manzanita, rhododendron, oceanspray, snowberry, scotchbroom, ceanothus, devilsclub | vanilla's berry bush shapes without the berry entity (a plain `BlockPlant`). The "berries" texture slots hold the bloom or fruit. Tinted ones take the climate colour; sagebrush, rabbitbrush, manzanita and Scotch broom have a baked colour (silver, blue-green, green) because the climate tint would turn them lime. Drops plant debris. |
| `fern-swordfern`, `fern-brackenfern` | sword fern, bracken | vanilla's `tallfern` shape (sword fern) and `fern-eaglefern` shape and season map (bracken, which browns in autumn). |
| `grass-bunchgrass-<height>`, `grass-cheatgrass-<height>` | bunchgrass (short, medium, tall), cheatgrass (veryshort, short) | vanilla's tall-grass cross shape and wind. Bunchgrass is tinted and seasonal like vanilla grass; cheatgrass is a baked straw colour. Drops dry grass with a knife or scythe. |
| `flower-trillium`, `flower-camas` | trillium, camas | vanilla's lily-of-the-valley and bluebell shapes. |
| `oxalis`, `beargrass` | redwood sorrel, beargrass | drawn textures on vanilla's flat patch and tall cross shapes. |
| `fruitingbush-wild-evergreenhuckleberry` | evergreen huckleberry | the same berry bush class, baked dark glossy leaves (stays green in winter), reddish twigs, pink-white bells, red then blue-black berries; harvest gives blueberry. |
| `tallplant-<type>-land-<state>-<cover>` | tule, sedge, rush | vanilla's `tallplant` (`BlockReeds`): the same variant groups, harvested state (regrows, `Transient`) and snow cover, on vanilla's tule and sedge shapes with our textures (vanilla's grey tule pixels mirrored; sedge baked green; rush the tule pattern darker on the shorter shapes). Worldgen: a patch with placement `NearWater` plants the block on the bed under up to `maxWaterDepth` blocks of water (tule 1, sedge and rush 0), so tule stands in shallow water at the edge. Drops thatch and tule root (tule) or dry grass (the others). |
| `grass-beachgrass-<height>` | European beachgrass (short, medium, tall) | vanilla's tall-grass cross; vanilla's blades mirrored and baked blue-green with straw tips (no climate tint, it is on sand: sand's fertility is above 0, so a `BlockPlant` stays). |
| `pickleweed` | pickleweed | a drawn shape of three crossed planes (`shapes/block/plant/pickleweed.json`) with vanilla's horsetail (jointed stems) in grey; climate tint and the cranberry season map turn it from green to red in autumn. |
| `wildflower-<type>` | balsamroot, lupine, paintbrush, fireweed | vanilla's lupine shapes (one to five plants a block, as vanilla's lupine and herb blocks); the tiles are vanilla's herb sprites split into a baked flower tile and a grey, climate-tinted leaf tile (balsamroot: arnica with golden heads and baked grey-green leaves; fireweed: foxglove recoloured magenta; paintbrush: lavender recoloured scarlet), lupine vanilla's lupine spikes in violet-blue. |
| `flower-skunkcabbage` | western skunk cabbage | vanilla's flat 3-face patch shape (as trillium) with drawn huge leaves (tinted) and a yellow spathe (baked). |
| `fruitingbush-wild-mountainhuckleberry` | mountain huckleberry (Washington, 2026-12-12) | the berry bush class (blueberry harvest), thin toothed tinted leaves that redden in autumn, pink-cream flowers, red-purple to blackish berries. |
| `shrub-sitkaalder` | Sitka alder (avalanche chutes) | vanilla's large bush shape at scale 1.8, drawn toothed tinted leaves, pale grey bark, drooping catkins. |
| `wildflower-avalanchelily`, `-westernanemone`, `-partridgefoot` | avalanche and glacier lily, western anemone (white cups and mop-top seed heads), partridgefoot | the wildflower block on vanilla's lupine shapes; Washington's subalpine meadows (2026-12-12). |
| `fern-ladyfern` | lady fern | a drawn shape of four leaning crossed planes (`shapes/block/plant/fern/ladyfern.json`) with vanilla's deer and cinnamon fern fronds, lighter, climate-tinted. |
| `groundcover-clubmoss`, `groundcover-moss` | running clubmoss, a moss carpet (the Olympic rainforest) | `groundcover`: drawn shapes (`clubmoss.json`: low crossed planes; `moss.json`: two flat carpets over low fringes), baked colours (green in winter). Vanilla has no moss plant (its spotty moss is a wall overlay on trunks). |
| `shrub-<type>` (California) | creosote, bursage, chamise, buckwheat, brittlebush, blackbrush, coyotebrush, casagebrush (California sagebrush), sage (black, white and purple sage) | the shrub block on vanilla's berry bush shapes, baked colours, drawn leaf tiles (2026-12-12). |
| `grass-wildoats-<height>` | wild oats (short, medium, tall) | vanilla's tall-grass cross, vanilla's blades with nodding panicles; tinted and season-mapped like bunchgrass, so it should cure gold in summer (to check in game). |

Textures are derived from vanilla's by tools/assets/understory/make_textures.py (it recolours by luminance, so vanilla's pixel patterns
stay; it also writes the shrub shapes). tools/assets/understory/make_blocktypes.py writes fruitingbush.json, shrub.json, tallplant.json, wildflower.json and groundcover.json. Run
both after changing a colour or a type. Reference sheets for each plant are in docs/vegetation/species/<id>.md.

**Pots and the scythe (2026-12-12).** Our flowers (trillium, camas, wapato, skunk cabbage), wildflowers (all seven), oxalis and ferns (sword, lady, bracken) carry `plantContainable` like vanilla's flowers and ferns: vanilla's `flowerpot/contents` and `planter/contents` shapes with a 32x32 side view per type in `textures/block/plant/potted/` (drawn by `make_potted()` in make_textures.py from the plants' own tiles; shrubs, berry bushes, grasses, ground cover and tall plants are not potted). The scythe mows grass, beargrass, sedge and rush (`patches/scythe-plants.json` adds their code prefixes; sedge and rush drop dry grass like the tall grass); our tule already matches vanilla's prefix. **Knife cut and regrowth (2026-12-12).** Our four grasses are cuttable like vanilla's tall grass: their height variant group is named `tallgrass` (vanilla's `CuttableTallGrass` behaviour reads that name; the block codes are unchanged) with an extra `eaten` state (a 7-block-high stub, textures cut from the short tile), which gives nothing and turns back into the grass after 200 game hours above 8 degrees C (`Transient`, as `tallgrass-eaten-free`). Beargrass is one tuft and is removed by a cut (accepted in integration-allow.json). **Planting camas and wapato.** A raw bulb or tuber is planted again with sneak and right-click on the ground (`ItemWildRoot` in realworldassets/src/Items, the class reads the block from the item's `plantBlock` attribute; vanilla's `ItemCattailRoot` does the same for cattail, tule and papyrus roots), giving `flower-camas` or `flower-wapato`, which yield roots again when picked (the audit's note that a dropped flower block would be an endless food loop is why the flower drops roots, not itself: planting costs a root).

Notes on form and season (polish pass 2026-12-04):
- Leaf shapes are drawn by tools/assets/understory/leafdraw.py for Oregon grape (holly-like compound leaves), salmonberry (three toothed leaflets), thimbleberry (maple lobes), devil's club (huge spiny maple leaves), manzanita (round, glossy, yellow-green), rhododendron, ceanothus, salal, oceanspray and snowberry. The rest use vanilla's bush leaf sprites.
- Shapes are vanilla's bush shapes at a `scale` (1.0 to 1.7) so tall shrubs (oceanspray, rhododendron, salmonberry) stand taller than a block.
- Season colour: deciduous plants use the birch map, evergreens (salal, rhododendron, ceanothus) the darker-needles map so they stay green, Oregon grape the blueberry map (reddens in the cold), bitterbrush the oak map (browns). Bracken keeps vanilla's eagle fern behaviour. Cheatgrass is baked olive-green blades under purple-brown heads.
- Evergreen huckleberry (*Vaccinium ovatum*) is its own plant, `evergreenhuckleberry`; `huckleberry` is the red huckleberry only.
- Photo-review pass (2026-12-05): sword fern is now a drawn vase of seven arching lanceolate fronds (`draw_swordfern`); beargrass has a round cream globe on a thin stalk over a dark wiry tuft; camas is a raceme of star flowers (grey stem tile plus baked flower tile, since only the stem planes of the vanilla shape are tinted); oxalis is baked mid-green notched hearts with white-lilac flowers on one untinted tile; blooms are clusters (`blooms()` styles: plume, truss, panicle, cluster, pea, head, urn, wand, cone) instead of single dots. Rabbitbrush is silver-grey with gold heads, manzanita dark blue-green with pink urns, oceanspray has drooping cream plumes, snowberry white berry clusters. Snowberry, like oceanspray, is now baked (keeps its bloom colours, loses the autumn colour change). Open: bracken frond shape, the Oregon grape bronze new growth, a flowering/non-flowering beargrass pair, a straw-coloured bunchgrass state.

### Placement

Patches are in vanilla's block patch format in realworldassets/assets/realworldassets/worldgen/rw-blockpatches/*.json. That folder is outside
vanilla's `worldgen/blockpatches/`, so vanilla worlds never load them. Each patch has the usual fields (`blockCodes`, `minTemp`,
`minRain`, `minForest`, `quantity`, `chance`, `placement`, ...) and one of ours: `plant`, the species id.

`src/Worldgen/UnderstoryPass.cs` registers with vanilla's `GenVegetationAndPatches` as an `IBlockPatchModifier`, only in Real
World worlds (RealWorldSystem, in the world generator's init, one line). What vanilla does with a provider (read from its
code): the config's patches **replace** vanilla's for that chunk; vanilla's are used only if no modifier answers with a handling
other than PassThrough. So the pass hands back one config: vanilla's patches minus ferns and fruiting bushes (they would put
European ferns and currants in Oregon; `UnderstoryPass.ReplacedVanilla`), plus ours: every domain's rw-blockpatches
(Real World Asset Pack's). Real World alone has no rw-blockpatches, and then nothing of vanilla's is taken out. Everything else of vanilla's (grass,
flowers, water plants, underground things, rocks) stays. It answers with `Handled`, so only one modifier may provide patches
(with a second one vanilla appends its own list again, a bug). The pass also gives the list to the forest-floor system, so
patches with `OnSurfacePlusUnderTrees` grow under trees as well. The road and ruin passes keep plants off their ground through
the same modifier interface (`PreventPlacementAt`); that is unaffected.

### Which plants where

By vegetation class, where the world has vegetation data (section "Placement" below): `UnderstoryPass.MixAt = (chunkX, chunkZ) =>
mix` gives each chunk its main class's weights (species id to weight). The weight multiplies the patch's `chance`; 0 or a missing id
drops the plant. A plant the mix calls for is freed of its patch's rain, forest, shrub and upper fertility limits, and its
temperature limits are widened by 10 C (`UnderstoryPass.MixTempSlack`): the class already says it grows there. `ConfigFor(mix)`
builds and caches the config for a mix.

Where there is no vegetation data (`MixAt` answers null): by the patch's own limits (temperature, rain, forest density, height,
fertility). That puts the forest plants in the Coast Range test climate (11 C, rain 0.69, dense forest) and the steppe plants
(sagebrush, bunchgrass...) only where the rain is under 0.4-0.5.

### Adding a plant

1. Add the id to the species table above and write docs/vegetation/species/<id>.md.
2. Add it to `FRUITING` or `SHRUBS` in make_textures.py and make_blocktypes.py (or write a plain blocktype in blocktypes/plant/), then run both.
3. Add a patch with `plant: "<id>"` to a file in rw-blockpatches/. Add lang strings to realworldassets/assets/realworldassets/lang/parts/understory.json.
4. Add the block to tools/assets/understory/make_showcase.py, run it, and run `tools/clientrig/rig-locked.sh tools/clientrig/scenarios/understory-showcase.yaml <out>`.

## Placement

How Real World worlds place trees, shrubs and plants from the vegetation classes (src/Worldgen/VegetationPlacement.cs and
VegetationClasses.cs; switched on in RealWorldSystem, in the world generator's init, after the understory pass). It runs only
in Real World worlds with vegetation data. Where a world has no `.rwv` for a cell (class 0), everything below steps aside and the
old behaviour runs: the roster's trial climate pick (TreeRoster) and the patches' own limits.

### Why this way

Vanilla's vegetation pass (`GenVegetationAndPatches`, read from VSSurvivalMod.dll) places trees in `genTrees`: about 70 candidate
spots a chunk (`treesPerChunk`), each kept with chance (forest map)², then `WgenTreeSupplier.GetRandomTreeGenForClimate`, which is
given the climate, forest and height but **not the position**. Three ways were weighed:

- **Only set the region's forest map from the classes** and keep vanilla's tree loop. The map is one value per 32 blocks
  (bilinear between chunk corners), so class edges blur, and vanilla's squared chance makes open classes far too empty
  (treeDensity 90 gives 85 trees/ha instead of the table's 180; 12 gives 2 instead of 24). The species pick still has no position.
- **Our own pass after vanilla's**: would have to repeat the patch modifiers, forest floor and hemisphere, and run vanilla's
  trees first only to hide them.
- **Replace `genTrees` for chunks with data** (a Harmony prefix on that private method), keeping vanilla's state and steps. This
  is what we do. Each candidate spot looks up its own block's class, so edges are sharp to the 30 m data, the chance is linear
  in the class's trees per hectare, and the species comes from the class. Everything around stays vanilla's: the road and ruin
  passes' `IBlockPatchModifier.PreventPlacementAt` (same call, same category), no trees in water or on infertile ground, the
  forest floor under each tree, the hemisphere, the world's forestation setting, `TreeGen.GrowTree` (so the slab pass's TreeGen
  prefix still applies), and the road clean-up and slab passes after it.

The region's **forest and shrub maps are set from the classes as well** (`FillRegionMaps`, called from RealWorldSystem's map
region handler): each point is the mean treeDensity / shrubDensity over its own cell. So what vanilla decides by those maps
follows the class too: grass and flower patches with forest limits, forest-floor soil, the forest floor's plant count, the shrub
count, creature spawns. Points without data keep the old map.

### Trees

For each of 96 candidate spots a chunk (`VegetationPlacement.Candidates`), at the spot's block:

1. The class there (`VegetationMap.ClassAt`). No data: vanilla's chance and the roster's trial pick. A class with no trees (water,
   barren, ice, steppe) places none.
2. Kept with chance `stems × gap / 96`, where `stems` = the class's `treesPerHa` × 0.1024 ha × the age's stem share
   (`VegetationClasses.StemShare`: young 1.0, mature 0.8, old 0.55), and `gap` a two-octave noise (48 and 16 blocks) that scales
   the local density between 0 and 2 around a mean of 1, with an amplitude by age (`GapAmplitude`: young 0.3, mature 0.55, old
   0.95). Young stands come out dense and even; old forest has fewer, much bigger trees, about 11% of its ground in gaps and a
   quarter in thick patches.
3. The species by the class's tree weights, the size class by its age (`SizeWeights`, young / mature / old: young 75/25/0,
   mature 20/65/15, old 15/35/50, so old forest keeps young hemlock and cedar under the big trees), the size in the size class's
   range, moss by vanilla's rain and temperature formula (no vines: vanilla's are a warm-climate liana).
4. `TreeRoster.Resolve` turns species and size class into a generator. A species without a working generator (no roster entry
   yet, or its generator or blocks missing) is grown as its nearest species (`nearest` in config/rw-species.json, e.g.
   sitkaspruce → engelmannspruce → westernhemlock → douglasfir; madrone → myrtle → tanoak → whiteoak), then as its `fallback`
   (douglasfir / westernhemlock for conifers, redalder / bigleafmaple for broadleaves), then anything. Each stand-in is logged
   once ("no tree asset for X yet; growing Y"). A missing size class falls back to the nearest one (young → mature → old). New
   roster entries take over by themselves. With the base mod's vanilla stand-ins every id has an entry, so this only matters
   when a content mod's generator is broken. If nothing at all can be grown, vanilla's own climate pick grows a tree in its
   place (logged once, "no tree can be grown for X"): a class with trees never stays bare.

Resulting design densities (trees over about 4 m, before gaps): young westside classes about 370-390 a hectare (39 a chunk), old
westside and coast forest about 200-230, valley oak-ash-fir 300, open pine 110-145, juniper 60, dune and chaparral under 20,
steppe 0.

### Shrubs

Vanilla's shrub pass (`genShrubs`: small bushy trees, vanilla's English oak, sugar maple and dwarf birch) counts by the shrub map,
now the class's shrubDensity. Where there is data, 15% of its spots (`ShrubTreeShare`) grow an **understory tree**: a young
tree of the class's species at a quarter to half its smallest size (4-9 m), the shade-tolerant trees coming up under the canopy
and vine maple and willow where the class has them; the rest grow nothing. Classes without trees get none. The berry bushes,
ferns and shrubs proper are block patches (next).

### Plants

`UnderstoryPass.MixAt` gives each chunk the weights of its main class (the commonest of 16 spots): a plant's weight is its share
of the class's understory × 5 × shrubDensity / 150, at most 3 (`UnderstoryShareScale`, `ShrubReference`, `MaxUnderstoryWeight`).
So a plant with an even share (one of five) in a typical westside forest is placed at its patch's own chance, a dominant one up
to three times that, and brushy classes (disturbed thicket, 230) more than open ones (bunchgrass steppe, 40). Open water has no
understory (vanilla's kept patches grow there); the wet meadow and the tidal marsh have sedge, rush, tule and pickleweed (patches with
placement `NearWater` or `OnSurface`; the marsh's shrub density is low, so its patches carry a high `chance`). The plants a class calls for are
freed of their patches' rain, forest, shrub and upper fertility limits (temperature widened by 10 C), so steppe plants grow in
steppe classes and blackberry in young forest whatever the climate map says. The forest floor under each tree (vanilla's
`ForestFloorSystem`) uses the tree's own class's patches (a prefix on its `GenPatches`).

### Fire pioneers

Young burns are not the class's forest in miniature (2026-12-15). On fire class 1 (regrowth_young, 0-30 years) and 2
(regrowth_mid, 30-100 years) a share of the stems (trees and the young trees of the shrub spots) is drawn from the class's
pioneer group in `assets/realworld/config/fire-pioneers.json` (`src/Terrain/FirePioneers.cs`, called from
`VegetationPlacement.ClassTree`) instead of its own species mix: 55 to 60 % and 20 % on the westside and in the Sierra,
60 to 65 % and 25 % in Klamath and the east side, 75 % and 30 % in lodgepole and 80 % and 30 % in aspen stands (each group has its own pair). The same draw uses the chunk's position-seeded random, so it is
deterministic. A group names vegetation class keys (the `_old` variants follow), the pioneer species by weight (ids of
`config/rw-species.json`; the Asset Pack's tree where it has one, else the base's stand-in or the id's `nearest`), and
optionally understory plants to boost (`plants`, ceanothus on the forest groups; class 1 full, class 2 half, via `MixAt`).
Groups (15, reviewed against the research the same day): westside lowland (Douglas-fir first, red alder second, bigleaf maple),
coast (Douglas-fir, alder, Sitka spruce, hemlock), westside montane (Douglas-fir, noble fir, a little lodgepole, white pine, alder),
westside dry (Douglas-fir, madrone, oak, no alder), Klamath/Siskiyou (madrone, Douglas-fir, tanoak trimmed for sudden oak death,
chinquapin and oak resprouts, a small knobcone share), coast redwood (sprouts first), east-side dry (ponderosa, Douglas-fir, a
little lodgepole and larch), east-side moist (lodgepole, Douglas-fir, larch, aspen), NE Washington cedar-hemlock (larch, Douglas-fir,
white pine), lodgepole forest, aspen stands, subalpine (no alpine meadows), Sierra red fir, Sierra mixed conifer (black oak sprouts),
sequoia grove. Alder weights are kept low because it is gone from uplands by 60 years, and the share is one number for fire class 2
too. Knobcone and whitebark pine have no Asset Pack tree yet (they grow as shore pine and western white pine).
Chaparral, oak savanna and woodland, riparian, juniper and desert classes have no group (they resprout or are not forest).
Left out: bitter cherry (no species id) and its deerbrush/snowbrush siblings other than the existing `ceanothus` plant.
`/rwveg pioneers off|on` switches it for chunks generated afterwards (QA, before/after shots).

### Tuning

- Per class: `treesPerHa` (or `treeDensity`), `age`, `shrubDensity`, `trees`, `understory` in
  assets/realworld/config/vegetation-classes.json (the Data owner's file).
- Dead wood: `deadWood` per class, or `DeadWood.PerHa` and `FireFactor` in src/Worldgen/DeadWood.cs.
- Globally: the constants at the top of src/Worldgen/VegetationClasses.cs (stem share, size weights, gap amplitude per age;
  understory scale) and src/Worldgen/VegetationPlacement.cs (candidates, understory-tree share and size).
- In game (server admins): `/rwveg here` prints the class where you stand, its trees a chunk with the gap factor, its species
  (with any stand-ins) and plant weights, and the chunk's main class; `/rwveg stats` the vegetation pass timings (by class and by
  climate), trees per column and the species placed; `/rwveg classes off|on` switches the class placement off for chunks generated
  from then on, to compare.
- Cost (measured 2026-12-04, test world, `integration-timing.yaml`): the whole vegetation pass 4.3-4.8 ms a chunk column by
  class against 5.6 ms by climate on the same kind of Coast Range forest (the class tree loop itself 2.8-3.2 ms, most of it
  growing the trees); region maps 5.5 ms a region (about 0.02 ms a column); the terrain pass is unchanged at 5.2 ms a column.
- Check: `tools/clientrig/rig-locked.sh tools/clientrig/scenarios/integration-places.yaml <out>` (Corvallis, the fields
  south-west of it, the Alsea valley, a Coast Range ridge, Marys Peak, Waldport and the coast south of it).

## Dead wood

Snags, fallen logs and old stumps (src/Worldgen/DeadWood.cs), placed with each chunk's trees where the world has vegetation
classes (`VegetationPlacement.GenTrees` calls `DeadWood.Place` after the trees, with its own random, so the trees do not move). It finds the ground by the chunk's terrain height map: the
rain height map vanilla's pass reads has just been raised by those trees, and until 2026-12-23 that left dead wood only in canopy
gaps.

- **How much:** per hectare by the class's age, at a tree density of 70, scaled by the class's tree density (0.2 to 1.3 times):

  | age | snags | logs | stumps |
  |---|---|---|---|
  | old | 20 | 50 | 0 |
  | mature | 8 | 25 | 4 |
  | young | 4 | 30 | 6 |
  | none (open woodland) | 1 | 2 | 0 |

  Rough Pacific Northwest figures a century on: old growth has about 10-30 big snags and far more logs a hectare; mature stands
  (most of today's westside forest was logged once) have fewer snags and the cut's stumps; young stands after fire or logging keep
  the old stand's logs. The fire class multiplies them (`DeadWood.FireFactor`): a burn's young regrowth stands full of snags
  (3x) and logs, a real 1999-2025 burn a century on has lost most of its snags but not its logs, and frequent low fire burns up
  the dead wood (0.4x snags, 0.3x logs). A class can set its own with `deadWood: { snags, logs, stumps }` (per hectare) in
  vegetation-classes.json. Classes without trees get none.
- **Snags** are grown by the species' `snag` size class in the tree roster. Real World Asset Pack has one per species
  (`worldgen/treegen/<id>-snag.json`, made by tools/assets/make_snags.py from the old-growth generator: the same trunk, 2 x 2 or
  3 x 3 build included, broken off at 35-75 % of the old tree's height while still a log, no leaves; limb stubs, short and flat
  or drooping on conifers, longer and upturned on broadleaf trees like vanilla's dead kapok; Oregon ash's is hand-written). The
  break height comes from the trunk's width loss, drawn per tree, because vanilla's TreeGen kills a branch at its parent's
  dieAt: a high dieAt (the first version's way to break the trunk) killed every stub. Bark falls off in patches: vanilla's aged
  debarked log (grey-brown weathered wood) in place of 30 % of the trunk's blocks times a per-snag factor of 0.2-1.8
  (`otherBlockChance`, so 6-54 %). The species is picked by the class's tree weights. Without a snag size class (Real World alone, vanilla's
  trees) there are no snags. Birds use them: `snag` is one of their perch kinds.
- **Fallen logs** are 3-12 blocks of the species' horizontal log (`log-grown-<wood>-we|ns`, 40 % bare: vanilla's aged debarked log, long dead) lying on
  the ground: the line stops at the chunk's edge, against rising ground, at a drop of more than 2 blocks, at anything not
  replaceable, and both ends rest on the ground. Moss (vanilla's spotty moss, by vanilla's moss-on-trees chance from rain and
  warmth) on top. Of the logs lying along x, 35 % (15 % in old growth) are vanilla's half-height rotten log instead.
- **Stumps** are one or two blocks of upright log (half bare aged wood, with moss), or vanilla's rotten stump.
- Not placed on water, infertile ground, roads and ruins (the same patch modifiers as the trees). `/rwveg stats` counts them.

## Volcanic ground

Real World's soil rewrite (src/Worldgen/SoilPass.cs) lays loose volcanic ground on the volcanic landscapes; the blocks are Real
World - Oregon's (`realworldassets:pumice`, `cinder-red`, `cinder-black`: vanilla's gravel recoloured, made by
tools/assets/make_volcanic.py), and without that mod pumice fields keep their ordinary ground and cinders are vanilla's scoria.

- **Obsidian** (vanilla's `rock-obsidian`): barren ground within Big Obsidian Flow (Newberry) and Rock Mesa (South Sister).
  Before 2026-12-11 the barren-lava rule ran first and took these flows, so no obsidian showed.
- **Pumice:** Mount Mazama's fall deposit (a circle of 42 km round 43.08, -121.98, off Crater Lake towards the north-east, where
  it lies metres thick: the Pumice Desert, Diamond Lake, Chemult) and Newberry's caldera (12 km). The strength falls from 1 at
  the centre to 0 at the edge. Barren and treeless ground becomes two or three blocks of loose pumice (in patches toward the
  edge); in forest the topsoil stays and the soil under it is pumice.
- **Cinders:** all the barren ground of the bare cinder cones (Lava Butte, Belknap Crater, Little Belknap, Collier Cone),
  three blocks deep, red over black; elsewhere on barren lava, patches where the soil survey says gravel.

## Playa

LANDFIRE's dry lake beds (North American Warm Desert Playa, Inter-Mountain Basins Playa) are class `playa`: about 6% of the
Death Valley and Mojave cells, and the Alvord Desert, Summer Lake and Lake Abert's shores in Oregon. The soil rewrite
(src/Worldgen/SoilPass.cs, `Playa`) lays 3 or 4 blocks of Real World Asset Pack's `realworldassets:playa` (pale buff
clay with mud cracks), under a block of `realworldassets:saltcrust` (white salt polygons) where it is hot and dry: the salt's
share rises from nothing at 11 C to all of the bed at 17 C, and from nothing at 200 mm of rain a year to all of it at 100 mm,
in pans some tens of blocks across, with white patches on any playa. Badwater (9 km zone), Owens Lake (14 km zone) and Soda Lake come out all white, Rogers
partly crusted, Racetrack (6 km zone) bare clay, the Alvord Desert clay. Nothing grows on either (fertility 0). Salt crust breaks into vanilla salt
(1 to 2); playa clay drops itself. Both are made by tools/assets/make_playa.py from vanilla's dry packed dirt grain; without
the content mod a playa keeps vanilla's layers, like bare ground.

Loose stones, boulders and flint are not laid on a playa (SurfaceResources: vanilla's patches put them thick on every dry lake bed);
about 3 in 100 stone tries are kept, so Racetrack has its few sliding stones. Badwater's pool and boardwalk stand on the pan's
east edge, on badland (class desert_sparse); the salt pan itself is the playa class west of -116.78 (the rig scenario stands at
36.23, -116.80). The clay is a grey tan (darkened 2026-12-12 so the salt crust shows against it).

California ruderal grass and scrub (LANDFIRE "California Ruderal Grassland and Meadow" and "California Ruderal Scrub", which
cover the Carrizo Plain) on a shrubland or grassland BpS are `ca_annual_grassland`, not the BpS's chaparral (crosswalk-evt.csv,
2026-12-12; before that rule they fell to the generic exotic rule and the plain came out oak and ceanothus woodland).

## Ephemeral lakes

The bake turns every NHD lake (FType 390) into water 1 to 10 m deep and drops the waterbody's FCode, so a lake that is dry most of the
year came out a deep lake (Soda Lake on the Carrizo Plain, FCode 39001 intermittent, was 10 m of water; Summer, Harney and Alvord Lakes
the same). `config/ephemeral-lakes.json` (tools/baker/ephemeral_lakes.py, from the NHDPlus HR waterbodies of FCode 39001 at least 2 km2
(3 km2 unnamed), not reservoirs, tanks, ponds or sumps, all east of 121° W) lists their outlines. At run time, inside one,
`TerrainModel.ColumnAt` lays the bed at the lake's surface and no water, and `VegetationMap.ClassAt` turns the water class into
playa (the playa clay and salt of "Playa"); the two real shallow lakes (Summer Lake and Malheur Lake, `SHALLOW` in the script) keep a
sheet of water one block deep over a bed one block under the surface. No re-bake. Perennial lakes (FCode 39004, 39009, 39010: Lake
Abert, Goose Lake, Klamath, Crater, every reservoir) are untouched. Roads, ruins and the water-area checks still see the old water
column there (they keep off it), and the stream map is not drawn across it.

Oregon lakes this changes: Alvord, Harney, Mud, Silver, Bluejoint, Garrison, Spanish, Desert, Alger, Long, Shallow, Jack and
Coleman Lakes, Cow Lakes (the unnamed 61 km2 lake near Jordan Valley) become dry beds; Summer Lake and Malheur Lake become a block of
water. California: Soda Lake and its neighbour on the Carrizo Plain, Buckhorn, Baldwin, Swan, Horse, Honey, Lower, Upper, Middle
Alkali and Big Mud Lakes and a few small Modoc ones. If a lake should hold water, delete its entry (or add its name to a skip list
in the script and regenerate).

## Saltpeter

Moved to docs/GAMEPLAY.md, "Saltpeter".

## Vanilla's own patches (2026-12-12)

The rule (the user's decision, 2026-12-12): a Real World world holds only plants that would really live on the West Coast 100 years
after people: natives, and the invasives the research says persist (the decision on invasives stands). Real World drops vanilla's fern
and berry patches where a content mod has its own (`UnderstoryPass.ReplacedVanilla`, "stand-in" in the table), and drops the
plants that do not belong (`UnderstoryPass.AbsentVanilla`, "dropped"). A native whose wild range here is a narrow strip keeps its
patch only inside a latitude and longitude box (`UnderstoryPass.VanillaOnlyIn`, "range only", by chunk centre). Every other vanilla
patch keeps vanilla's climate and forest limits. Checked by integration rule I8 (every prefix names a vanilla patch; every replaced fruit has a cutting of ours).

| Vanilla patch (blockpatches/) | Verdict | West Coast species it stands for |
|---|---|---|
| berrybush: blueberry, blackberry, raspberry | replaced by our thickets | huckleberry, salal, Himalayan blackberry, salmonberry, thimbleberry |
| berrybush: black, red, white currant | kept, stand-in | stink currant, red-flowering currant, golden currant (*Ribes*) |
| berrybush: wild strawberry, cranberry | kept, native | wild strawberry (*Fragaria*), Pacific cranberry (coastal bogs) |
| berrybush: cloudberry, beautyberry | dropped | none (Arctic; south-east US) |
| fern: eagle, cinnamon, deer, hartstongue, tallfern | replaced by our ferns | bracken, sword, lady, deer fern |
| flower: lupine (blue, purple), goldenpoppy, mugwort, horsetail, heather, orangemallow, ghostpipe (white, pink, red) | kept, native | *Lupinus*, California poppy, *Artemisia douglasiana*, *Equisetum*, mountain heathers, desert globemallow, ghost pipe, pinedrops |
| flower: forgetmenot, bluebell, lilyofthevalley, wilddaisy | kept, stand-in | *Myosotis laxa*, harebell and blue dick, false lily-of-the-valley (*Maianthemum*), fleabane and oxeye daisy |
| flower: westerngorse, cowparsley, woad, cornflower, redtopgrass | kept, persisting invasive or naturalized | gorse (coast), wild chervil, dyer's woad (east side), bachelor's button, redtop |
| flower: catmint, edelweiss, daffodil | dropped | none (garden plants and Alps; daffodil lingers at old farms but does not spread) |
| flower: rafflesia, croton (all groups) | dropped | none (tropical) |
| grass: tallgrass patches, waterlily | kept, stand-in | native bunchgrasses and sedge meadows; yellow pond lily (*Nuphar*) |
| other: coopersreed, brownsedge, tule | kept, native | cattail, *Carex*, tule |
| other: papyrus | kept, **decision** | umbrella sedge is the nearest; it is the only source of papyrus for paper |
| other: barrelcactus | kept, native | Mojave barrel cactus |
| other: saguarocactus | kept, **range only** | saguaro, only along the Colorado River (east of 114.9 W, 32.4 to 35.2 N: the Whipple Mountains to Picacho); `UnderstoryPass.VanillaOnlyIn` leaves vanilla's two patches out of every chunk outside that box (the Coachella Valley and Mojave have none) |
| other: silvertorchcactus, termitemound, glowworms | dropped | none (South America, tropics, Australasia) |
| other: wildbeehive | kept, persisting | feral honey bees |
| other: fruittree-branch | kept, **decision** | Pacific crabapple, bitter cherry, Klamath plum, and feral orchard trees; the only source of fruit tree cuttings |
| mushroom: 42 of 45 (chanterelle, morel, boletes, oysters, agarics, chicken of the woods ...) | kept, native or stand-in | the same genus in the Northwest (*Hericium abietis*, *Lactarius rubrilacteus*, *Psilocybe cyanescens*, ...) |
| mushroom: pinkoyster, shiitake, paddystraw | dropped | none (tropical and East Asian) |
| crop (wild crops): flax, onion, sunflower, licorice, amaranth | kept, native | blue flax, wild onion, sunflower, wild licorice, pigweed |
| crop: carrot, parsnip, turnip, fennel, rye | kept, persisting invasive | Queen Anne's lace, wild parsnip, field mustard and turnip, fennel, rye |
| crop: spelt, soybean, rice, cassava, pineapple, peanut | kept, **decision** | no native; they are the only source of those seeds in vanilla (wild crops are how a player first farms them) |
| aquatic: hornwort, muskgrass, northern milfoil, water crowfoot, seagrass, kelp, seaweed, bladderwrack | kept, native | the same genera in the Pacific and its lakes |
| aquatic: spiked milfoil, feather milfoil | kept, persisting invasive | Eurasian watermilfoil, parrot feather |
| aquatic: sealace, irishmoss | kept, stand-in | Pacific red and brown seaweeds |
| aquatic-coral: reefblock (all) | dropped | none (warm-water coral; the cold coast has none) |
| seashells, driftwood, stones, flint, sticks, bones, meteorite, lore items | kept | not plants |

Decisions for the user: papyrus, the fruit tree patch, and the six crops with no native look-alike are kept only for gameplay parity
(sources of paper, fruit trees and seeds). Dropping them would need another source of those items.

## Wildcraft: Fruits and Nuts (2026-12-20)

This mod (`wildcraftfruit`, 1.5.0 checked, needs Herbarium) turns off vanilla's `fruitingbush`, `fruitingbushcutting`, `saguarocactus` and
`plantdebris`, and brings its own berries, vines, cacti, crops and fruit trees under its own block codes. It also adds four colour maps, which crashed every client
that had it beside Flora & Fauna ("Custom colour maps" above, "Making room for other mods"). Three more things follow.

**What grows wild in a Real World world** (`src/Worldgen/WildcraftPlants.cs`). The rule is the one above, but as a list of what stays (`Kept`),
so a plant a later version adds is left out until it is on the list. Of the 161 patches of 1.5.0, 39 stay. Ordinary worlds keep all of them.

| Wildcraft plant | Verdict |
|---|---|
| huckleberry, snowberry, black elder, juniper (the mountain patch), honeysuckle, bearberry, crowberry, cranberry, bilberry, strawberry | kept, native |
| currants, gooseberry, hazel, bunchberry, dewberry, baneberry, woodbine, barrel cactus | kept, stand-in |
| dog rose, ivy, bitter and black nightshade, pokeberry | kept, persisting introduced |
| saguaro | kept, **range only**: vanilla's box along the Colorado River |
| sumac (as lemonade berry) | kept, **range only**: the southern California coast, 32.4 to 34.7 N, 120.7 to 116.8 W |
| blueberry, brambleberry, raspberry | replaced by our thickets, as vanilla's are |
| crops | kept, as vanilla's are: the only source of their seeds |
| fruit trees | 12 of 77 species (`KeptTrees`): hazelnut, hawthorn, crabapple, rowan, hackberry, and feral wild apple, mazzard, three plums, walnut, fig |
| fox grape | dropped: our wild grape covers it, and a range box does not hold a plant of vanilla's forest floor (one list for the whole world) |
| all others | dropped |

**Cuttings.** Vanilla's bush code throws "Can't create itemstack without block!" when the cutting block is missing, so a knife cut on one of
our wild bushes failed. `BEBehaviorWildCutting` (Flora & Fauna, in every world) answers the knife first: vanilla's cutting where it
exists, else the item in the block's `cuttingFallbackItem` (Wildcraft's clipping of the nearest berry), else the bush cannot be cut. The
map from our bushes to clippings is `WILDCRAFT` in `tools/assets/understory/make_blocktypes.py`.

**Drops and the zoo.** `patches/wildcraft-drops.json` (written by the same script, applied only with Wildcraft) replaces or removes the plant
debris our shrubs drop. The zoo plants Wildcraft's strawberry, cranberry, currants and saguaro where vanilla's are missing (`ZooBuilder.Present`).

An asset file that starts with a `//` comment cannot be patched by the game, so generated files keep the comment inside the first brace.
Client check: `tools/clientrig/scenarios/wildcraft.yaml`.
