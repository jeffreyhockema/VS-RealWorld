# California plant assets still missing (research for Real World - California)

Basis: docs/VEGETATION.md (ids, classes 54-59, crosswalk point 10), lf_areas.md (LANDFIRE EVT and BpS km2 inside the California polygon, total about 410,000 km2), vanilla assets in G:\Games\Vintagestory\assets\survival, and web checks listed at the end. Items I could not verify on the web come from general botanical knowledge and are marked (unverified). Areas are km2 of the California polygon; "EVT" is what exists today, "BpS" is what would grow there naturally (and is what the 100-years-later crosswalk uses on farmland, towns and ruderal ground).

## 0. Findings that change priorities

1. **Blue oak woodland is far bigger as BpS than as EVT.** The four BpS rows named "California Lower Montane Blue Oak-Foothill Pine Woodland and Savanna" (921, 611, 952, 567, plus 830) sum to about 31,700 km2 (7.7 percent of the state), more than the redwood BpS (10,850), red fir (about 11,500) or Jeffrey pine (about 12,900). Add Central Valley mixed oak savanna BpS 920 and 950 (5,650), Southern California oak (2,654), coastal live oak (3,560), mixed oak (4,600), Central and Southern California mixed evergreen woodland 928 (11,400). Oak woodland of some kind is the potential vegetation of about 60,000 km2 (15 percent). Today's mapped EVT is small (blue oak 590+754, foothill pine 6,257) only because ruderal grassland (EVT 9301, 33,912 km2) and orchard/row crop (about 30,000 km2) cover the old oak ground, and the crosswalk reverts those by BpS. So `ca_oak_savanna` (id 56) is the most important California class, and it currently draws all of it with Oregon white oak (deciduous, wrong foliage and form) plus ponderosa.
2. **Desert is about 80,000 km2 (19 percent)** and is drawn with five Oregon stand-ins (bitterbrush, rabbitbrush, cheatgrass, bunchgrass, western juniper). Creosote bush-bursage alone is 38,821 EVT / 35,011 BpS km2. A creosote bush asset alone fixes the largest single California type.
3. **Joshua tree has no EVT of its own.** LANDFIRE folds Yucca brevifolia woodland into Mojave Mid-Elevation Mixed Desert Scrub (7082, 19,524 km2) and parts of creosote scrub (unverified inference; the CDFW range layer, ds3020, is a better source for an overlay). So any Joshua tree needs either a per-sample probability in the desert_upland_scrub class (elevation 900-1,800 m, Mojave only) or the CDFW range polygon as a mask. Today `desert_upland_scrub` is 100 percent western juniper at 8 trees/ha, which puts a shaggy conifer on the whole Mojave plateau.
4. **Giant sequoia is only about 144 km2** (about 75 groves, 35,607 acres, FEIS) and sits inside mesic mixed conifer (EVT 7028, 17,351 km2). It cannot be placed from LANDFIRE; it needs a grove polygon overlay (USFS/NPS grove boundaries, public domain) or a tiny-probability tree in the southern-Sierra mixed conifer. Highest iconic value per km2 in the state.
5. **Californian Ruderal Forest (EVT 9302, 1,313 km2) plus urban evergreen forest (7901 663, 7911 319, 7931 127)** are mostly eucalyptus (blue gum), Monterey pine/cypress and palms in cities (my reading of the type; unverified). crosswalk-evt.csv has no row naming them, so they fall to a generic rule. After 100 years eucalyptus groves persist and the big ones stand (Cal-IPC rates blue gum only Limited: it spreads slowly, but mature groves do not die out).
6. **Vanilla already supplies several fair stand-ins** (table in section 7). Notably `goldenpoppy` (flower variant, in worldproperties/block/flower.json) is a literal California poppy stand-in, vanilla `barrelcactus` is a real Mojave/Sonoran species (Ferocactus cylindraceus, in CA), `silvertorchcactus` (damage-on-touch columnar) reads as a cholla, `bristleconepine` treegen exists. Vanilla `saguarocactus` (blocks patches) must not appear in California: saguaro grows in California only on a tiny strip by the Colorado River. Vanilla's own patches spawn it by climate, so check that it is suppressed or restricted (UnderstoryPass.ReplacedVanilla).
7. **Cal-IPC ratings differ from intuition.** Eucalyptus globulus Limited, Ailanthus Moderate, Washingtonia robusta Moderate, Olea europaea Limited, Schismus Limited, Salsola tragus Limited, wild oats and Brassica nigra Moderate, Bromus diandrus (ripgut) Moderate. High: red brome (Bromus madritensis ssp. rubens), cheatgrass, Sahara mustard (Brassica tournefortii), yellow starthistle, medusahead, Arundo donax, Tamarix ramosissima and parviflora, Carpobrotus edulis, Cortaderia selloana and jubata, French and Scotch broom, English and Algerian ivy, Cape-ivy, Ehrharta calycina, perennial pepperweed, Himalayan blackberry. Rating is about ecological impact, not abundance: for a visual mod, abundance after 100 years matters more, so red brome, ripgut, wild oats, filaree and black mustard still drive the grassland look.

## 1. Trees

Ranked P1 / P2 / P3. "One asset covers" notes in brackets.

| Pri | Species | Where in CA, area | Current stand-in and how bad | Notes |
|---|---|---|---|---|
| P1 | **Blue oak**, *Quercus douglasii* | Foothill ring around Central Valley (Sierra, Coast Ranges, Tehachapi). BpS about 31,700 km2; EVT 590+754 | whiteoak. Medium-bad: blue oak is small (8-15 m), rounded, blue-grey leaf, drought-deciduous, with a pale grey scaly bark, and the summer hills are golden grass | **One "californiaoak" deciduous asset with a blue-grey tint can also cover Engelmann oak (*Q. engelmannii*, Southern CA, in 7118, 1,290 km2, nearly the same look) and Oregon-like valley oak with a bigger size.** |
| P1 | **Valley oak**, *Q. lobata* | Central Valley floor and valley margins, riparian terraces; Central Valley mixed oak savanna BpS 5,650, Central Valley riparian BpS 15,775 | whiteoak. Medium: valley oak is the biggest US oak (to 30 m), broad, with drooping branch tips and deeply lobed leaves | Could be a size variant of the same generator as blue oak (bigger, drooping). |
| P1 | **Live oaks**: coast live oak *Q. agrifolia*, interior live oak *Q. wislizeni*, canyon live oak *Q. chrysolepis* | Coast live oak EVT 3,586 + S Cal oak 1,290 + C&S Cal mixed evergreen 1,668; interior live oak is common in the foothills and chaparral edge; canyon live oak is in steep canyons and mixed conifer | whiteoak (deciduous, wrong). Bad: dense dark evergreen holly-like leaves, dome crown, most visible oak on coast and in the Bay and LA hills | **One evergreen "liveoak" asset covers all three** (dark glossy leaf, near-black fissured bark). Evergreen leaves need the darker-needles season map so it stays green. |
| P1 | **Gray (foothill) pine**, *Pinus sabiniana* | Rings the Central Valley with blue oak; EVT 7114 6,257 + 7265 754; BpS blue-oak-foothill pine woodland as above | ponderosapine. Bad: gray pine is thin-crowned, forked, blue-grey drooping needles up to 30 cm, huge heavy cones; it makes the foothills look like California | Sparse, 5-15 per ha among blue oak. Needs own treegen (open, forked, grey-green). |
| P1 | **Joshua tree**, *Yucca brevifolia* | Mojave, 600-1,800 m (see finding 3) | westernjuniper. Very bad | Custom shape: shaggy trunk, branching arms ending in leaf rosettes. Needs an overlay or probability rule. |
| P1 | **Giant sequoia**, *Sequoiadendron giganteum* | 75 groves, 144 km2 (FEIS) | ponderosapine/noblefir in the mixed conifer. Iconic loss | Oregon already has `redwood` with vanilla redwood textures: give sequoia a sibling with thick red-brown fibrous bark, a rounded crown and huge girth, and a grove overlay. Cheapest P1. |
| P1 | **Blue gum / eucalyptus**, *Eucalyptus globulus* (and red gum *E. camaldulensis*, lemon gum) | Coast, Bay, LA, Central Valley (ruderal forest 1,313 km2, urban evergreen forest about 1,100) | none | Peeling bark, sickle leaves, tall; groves persist and shed bark and litter. Cal-IPC: blue gum Limited, red gum Limited. |
| P1/P2 | **Jeffrey pine**, *Pinus jeffreyi* | Montane Jeffrey pine woodland EVT 3,741, BpS about 12,900 (588, 801, 935, 555, 1054) | ponderosapine. Mild: Jeffrey pine is nearly identical to ponderosa; the difference is vanilla-sized (vanilla-sweet-smelling bark, bigger purple cones, bluer needles) | **Could be a recolour of ponderosapine (bluer needle tint, vanillin-orange bark)**, cheap. P2 unless the user wants it accurate. |
| P2 | **White fir** *Abies concolor* | Sierra and Klamath mixed conifer (a large share of 33,600 km2 of mixed conifer) | grandfir (grand and white fir share the id). Fine | No new asset. |
| P2 | **Red fir** *Abies magnifica* | EVT 5,361, BpS about 11,500 | noblefir. Fair: red fir is the same narrow tiered form with dark red furrowed bark | Optional bark recolour. |
| P2 | **California fan palm** *Washingtonia filifera* and **Mexican fan palm** *W. robusta* | Desert oases (Palm Springs area, Anza-Borrego, 29 Palms) tiny; W. robusta in coastal and valley cities, watercourses (Cal-IPC Moderate) | none (no vanilla palm; ferntree is a weak stand-in) | **One "fanpalm" asset (a tall trunk with a shaggy skirt of dead fronds and a round crown) covers both.** Important for the desert oasis feel and southern coast; later also Canary Island date palm (Limited). |
| P2 | **California sycamore** *Platanus racemosa* | Riparian woodland, Southern CA and Central Valley foothills; riparian EVT 1,792 + CV riparian 354 | cottonwood. Medium: white mottled bark and big palmate leaves | |
| P2 | **Fremont cottonwood** *Populus fremontii* | Central Valley, desert rivers (Colorado, Owens, Mojave River) | cottonwood (black cottonwood). Good enough; Fremont is broader and more yellow | Recolour only. |
| P2 | **White alder** *Alnus rhombifolia* | Foothill streams | redalder. Good | none |
| P2 | **Pinyon, singleleaf** *Pinus monophylla* (and Utah juniper *Juniperus osteosperma*) | Great Basin pinyon-juniper EVT 2,825 + 7172 718; BpS about 3,500 | westernjuniper only (no pinyon). Medium: pinyon is a low rounded, grey-green, round-crowned pine, key cone nut | New pinyon asset (single needle, stubby cones). Utah juniper can reuse westernjuniper. Also feeds wild foods. |
| P2 | **Mesquite** *Prosopis glandulosa/pubescens*; **palo verde** *Parkinsonia florida, microphylla*; **desert ironwood**, **smoke tree**, **desert willow** | Desert washes, Colorado Desert (warm riparian BpS 523 + 522, 5,200; Sonoran paloverde 3,587) | none | **Reuse vanilla `acacia` generator family** (flat crown, thorny) for mesquite/paloverde; green-bark paloverde via recolour. Smoke tree and ironwood optional. P2 for mesquite+paloverde (one asset), P3 for rest. |
| P2 | **Black oak** | already have `blackoak`. Fine | | |
| P2 | **Monterey cypress** *Cupressus macrocarpa* and **Monterey pine** *Pinus radiata* | Natural: Monterey/Carmel (tiny), but windbreaks and planted trees everywhere on the coast; in the Californian ruderal forest/urban forest and Cal-IPC lists | none | One flat-topped "montereycypress" asset is more recognisable; Monterey pine could reuse shorepine/scotspine. P2. |
| P3 | **Closed-cone** knobcone *P. attenuata*, bishop, Coulter, Torrey, Bolander | EVT closed-cone 149 km2; knobcone scattered in the Klamath and Coast Ranges; Coulter pine S CA | scotspine/shorepine. Fine | Skip; Coulter pine only for huge cones, not worth it. |
| P3 | **Foxtail pine** *P. balfouriana*, **bristlecone** *P. longaeva*, **limber** *P. flexilis*, **whitebark** *P. albicaulis* | Subalpine woodland EVT 1,860 + 1,200 + 154; limber/bristlecone 154 | vanilla `bristleconepine` treegen exists; Oregon mountain hemlock/subalpine fir in `subalpine_parkland` | Wrong species but fits the look. `bristleconepine` can drive a gnarled "whitebark/foxtail/bristlecone" asset. P3. |
| P3 | **Curl-leaf mountain mahogany** *Cercocarpus ledifolius* | EVT 423 (Inter-Mountain basins), eastern Sierra | none (noted unmapped) | P3. |
| P3 | **California buckeye** *Aesculus californica* | Foothills, scattered | none | Distinctive (white-pink candles, summer leaf-drop, smooth grey bark): P3. |
| P3 | **Toyon** *Heteromeles arbutifolia*, **chamise**, etc. | chaparral | see shrubs | |
| P3 | **Tree of heaven** *Ailanthus altissima* (Moderate), black locust (Limited), Russian olive (not checked), tamarisk *Tamarix ramosissima* (High) | Desert and riparian washes everywhere; Tamarix is the dominant invader of Southwest rivers | cottonwood/willow stand-in | Tamarisk is a P2 shrub-tree for desert riparian (feathery pink, grey-green); ailanthus P3. |
| P3 | **Olive** *Olea europaea* (Limited), **pepper tree** *Schinus molle* (Limited), **acacia** (A. dealbata Moderate; A. melanoxylon Limited) | Ex-orchards and urban ruderal | | P3. |

### Orchard note (EVT 7980 "Western Warm Temperate Orchard" 13,917 km2, vineyard 2,839)
The crosswalk reverts these to BpS. Almonds, walnuts and citrus would be dead or feral by 100 years and mostly overtaken by the potential vegetation. No asset needed (vanilla `walnut` could mark feral English walnut on valley riparian ground, P3).

## 2. Shrubs and succulents

Oregon's pattern: one `shrub-<type>` block per species (vanilla berry-bush shape, baked colour, bloom colour). The list below assumes the same approach, so each costs a texture and a patch row. Areas are EVT km2 of the type the plant dominates.

| Pri | Species | Where, area | Current | Notes |
|---|---|---|---|---|
| P1 | **Creosote bush** *Larrea tridentata* | Mojave, Colorado Desert, Sonoran: 38,821 EVT (7087) + parts of 19,524 | bitterbrush (35 percent) | The biggest single type. Dark olive-green, small resinous leaves, small yellow flowers, white fluffy fruits; round, evenly spaced. Needs a shrub that is dark yellow-green and not seasonal. |
| P1 | **White bursage** *Ambrosia dumosa* | with creosote, co-dominant | rabbitbrush | Small grey-white round shrub. Could be a recolour of the sagebrush pale-grey shrub. |
| P1 | **Chamise** *Adenostoma fasciculatum* | Chaparral: about 45,000 km2 of chaparral EVT (N+C 21,684, S Cal 10,117, montane woodland-chaparral 10,979, mesic 1,959) | manzanita + ceanothus | Chaparral is 11 percent of the state; the dominant plant is chamise (needle-leaf, dark-green, white-flowered in spring). **Chaparral's look is drawn by 3 shrubs: chamise, a manzanita and a ceanothus.** |
| P1 | **Manzanitas (several)** *Arctostaphylos glauca, glandulosa, manzanita, viscida, pungens* | Chaparral, montane | Oregon `manzanita` (greenleaf, A. patula) | Fair: red bark, round pale leaves, pink urns. **Reuse with a bluer-grey tint to cover bigleaf, Eastwood and whiteleaf manzanita.** |
| P1 | **Ceanothus: buckbrush, wedgeleaf, hoaryleaf, bigpod, etc.** *C. cuneatus, C. crassifolius, C. leucodermis, C. megacarpus* | Chaparral | `ceanothus` (snowbrush). Fair: snowbrush is a bigger evergreen; Californian species have blue or white blooms | Reuse with recoloured blooms (blue-lilac "blueblossom" *C. thyrsiflorus* on the coast, white buckbrush inland). |
| P1 | **California sagebrush** *Artemisia californica* | S Cal coastal scrub BpS 14,869; EVT 6,735 + N coastal scrub 832 | `sagebrush` (big sagebrush) | Medium-bad: grey, feathery, much finer leaves, 1 m; Oregon sagebrush is blockier. Could be a finer recolour. |
| P1 | **Coyote brush** *Baccharis pilularis* | Coast and ruderal scrub (9337 5,184), invades all open ground | none | Dense, dark green, white fluffy fall seed heads. A great ground-filler for ex-farmland. P1 for "ruderal scrub" credibility. |
| P1 | **Black / white / purple sage** *Salvia mellifera, S. apiana, S. leucophylla* | S Cal coastal scrub, chaparral edge, Mojave margin | `sagebrush` | Distinctive; white sage's silver-white is iconic. Vanilla `herb-sage` and `herb-lavender` exist but are tiny pot herbs, not shrubs. **One "salvia" shrub with 3 tint variants.** |
| P1 | **Buckwheats**: California buckwheat *Eriogonum fasciculatum* (coastal and desert), others | Coastal scrub, desert, chaparral | rabbitbrush | Very widespread. Rust-brown seed heads, needle foliage. |
| P1 | **Brittlebush** *Encelia farinosa* | Colorado/Sonoran desert, S slopes | rabbitbrush | Silver-grey with yellow daisies; scenic. |
| P2 | **Chollas**: teddy bear and silver cholla *Cylindropuntia bigelovii, echinocarpa*, buckhorn | Mojave, Colorado Desert | `silvertorchcactus` (vanilla, damage on touch) is a fair stand-in; vanilla also has `barrelcactus` | Both vanilla assets stay. P2 for a dedicated cholla only if torch cactus looks off. |
| P2 | **Prickly pear / beavertail** *Opuntia basilaris, O. littoralis, O. ficus-indica* | Mojave and Colorado, S coast | none (vanilla has none) | Flat pad cactus: needs a new block. P2; beavertail has pink flowers, and prickly pear is a wild food. |
| P2 | **Ocotillo** *Fouquieria splendens* | Colorado Desert (Anza-Borrego), Sonoran | none | Whip-like stems with red flowers; distinctive. P2. |
| P2 | **Mojave yucca** *Y. schidigera*, **chaparral yucca / Our Lord's candle** *Hesperoyucca whipplei*, **Mojave yucca** | Mojave, S Cal slopes | none (westernjuniper as Joshua only) | **Yucca rosette block shared with Joshua tree's crown, giving 3 species.** |
| P2 | **Saltbushes and shadscale**: allscale *Atriplex polycarpa*, four-wing saltbush, shadscale *A. confertifolia*, iodine bush *Allenrolfea* | San Joaquin Valley floor, salt desert scrub: BpS 15,277 + 3,373; EVT 2,277 | rabbitbrush/cheatgrass in `salt_desert_scrub` | **One grey-green "saltbush" covers allscale, shadscale and four-wing.** Iodine bush and pickleweed already covered by `pickleweed`. |
| P2 | **Scrub oak** *Quercus berberidifolia*, *Q. durata* | Chaparral | none | Reuse the live oak's leaf as a shrub. P2. |
| P2 | **Toyon** *Heteromeles arbutifolia* | Chaparral, oak woodland understory | none | Dark leaves, red berries: could reuse a fruitingbush with redcurrant harvest. P2. |
| P2 | **Tamarisk** *Tamarix ramosissima* (High) | Desert streams, Colorado River, Owens | none | Grey-green feathery with pink plumes. |
| P2 | **Mormon tea** *Ephedra*, **desert holly** *Atriplex hymenelytra*, **blackbrush** *Coleogyne ramosissima* | Mojave | none | Blackbrush is the key: Mojave mid-elevation (7082) and Joshua tree understory. P2 for blackbrush, P3 for others. |
| P3 | Desert holly, Mormon tea, burrobush, rubber rabbitbrush (have), cheesebush, desert sunflower, buckbrush, bush lupine | various | | |
| P3 | Elderberry *Sambucus nigra* ssp. *caerulea* | Streams, oak woodland | none | Also a wild food. P3 (or P2 for foods). |
| P3 | Agave *A. deserti* | Desert | none | Joins the yucca rosette. P3. |
| P3 | Poison oak *Toxicodendron diversilobum* | Understory almost everywhere west of the Sierra | none | Red-leaved fall colour; ubiquitous. P3, though cheap with an existing shrub template. |

## 3. Grasses, forbs, wildflowers

California annual grassland is the largest single herbaceous look (EVT 9301 33,912 + 7129 3,274 + ruderal about 5,000). The existing `cheatgrass` carries all of it. 

| Pri | Species | Where | Notes |
|---|---|---|---|
| P1 | **Wild oats** *Avena fatua/barbata* (Moderate) and **ripgut brome** *Bromus diandrus* (Moderate) and **soft chess** *B. hordeaceus* | Everywhere west of the Sierra; the foothill and valley look | Tall (60-100 cm) golden grass with drooping spikelets. Cheatgrass is short, olive and purple-red-headed. **Need a tall "annualgrass" block (golden in summer).** The most visible California single thing. Vanilla `tallgrass` medium is dull green, not the golden dry-season look; a baked straw colour variant would do. |
| P1 | **Red brome** *B. madritensis* ssp. *rubens* (High) | Desert margins and S Cal scrub | Short, reddish. Can share the cheatgrass block with a red tint. |
| P1 | **California poppy** *Eschscholzia californica* | Grassland, desert and chaparral | Vanilla `flower-goldenpoppy` is a fair stand-in; check its shape. Optional orange-recolour. P2 since vanilla supplies it. |
| P2 | **Black mustard** *Brassica nigra* (Moderate), **Sahara mustard** *B. tournefortii* (High, desert), **yellow starthistle** *Centaurea solstitialis* (High; Central Valley and foothills, millions of acres) | Annual grassland and deserts | Yellow-flowering fields. Could share one tall yellow-flowered "wildflower" template (balsamroot slot). P2. |
| P2 | **Purple needlegrass** *Stipa/Nassella pulchra* and other native bunchgrass | Native perennial grass remnants | `bunchgrass` is fair. No asset. |
| P2 | **Lupines** (arroyo, bush, sky) | Everywhere | Oregon `lupine` fair; recolour blue. |
| P2 | **Goldfields, owl's clover, tidytips, baby blue-eyes** (Central Valley and vernal pool spring blooms) | Annual grassland and vernal pool margins | One "spring wildflower" mosaic block or a patch of tinted variants (Oregon wildflower template). P2 for the iconic spring colour. |
| P3 | **Desert marigold, desert sand verbena, desert lily, desert dandelion, evening primrose** | Desert spring bloom | P3. |
| P2 | **Giant reed (Arundo donax, High)** | River channels, Santa Ana, Salinas, Sacramento | Vanilla `bamboo` plant/`tallplant coopersreed` stand-ins already exist; bamboo works well as Arundo. No new asset. |
| P2 | **Iceplant** *Carpobrotus edulis* (High), *Mesembryanthemum crystallinum* (Moderate) | Coastal bluffs and dunes | Flat succulent mat; needs a flat-patch block (as `oxalis`). P2. |
| P2 | **European beachgrass** (have) and **pampas grass** *Cortaderia selloana/jubata* (High) | Dunes and disturbed coastal ground, SoCal washes | Pampas: big tuft with white plumes (needs a block, the beargrass shape). P2. |
| P3 | **Purple veldtgrass** *Ehrharta*, fountain grass, medusahead (High), Harding grass | Local | P3. |
| P3 | **Filaree (*Erodium cicutarium*)** | Everywhere | Forms the ground colour in spring; a texture only. |
| P3 | **Sedges** *Carex*, **cattail**, **bulrush** | Marsh, Delta | Oregon sedge, tule, rush cover the Delta and tidal marsh; cattail is vanilla. |
| P3 | **Giant kelp, eelgrass** | | Out of scope. |

## 4. Invasives that would persist 100 years (Cal-IPC)

Highest visual relevance in "100 years after people left": annual grasses and mustards (everywhere, section 3), eucalyptus (groves), tamarisk (desert rivers, Cal-IPC High), giant reed (Arundo, High), pampas grass (High), iceplant (High), French/Scotch broom (High; Scotch broom already in), Himalayan blackberry (High; already `blackberry`), English and Algerian ivy (High; Oregon notes ivy as a missing plant), Cape-ivy (High), Mexican fan palm (Moderate), tree of heaven (Moderate), perennial pepperweed (High), olive (Limited), Russian thistle (Limited, desert tumbleweed: no asset needed; maybe a tumbleweed entity).

## 5. Wild foods (as camas and wapato are in Oregon)

Oregon's `wildroot` item (camas, wapato; raw/cooked) with a surface-patch file `wildfood.json`. California equivalents, ranked by player value:

| Pri | Food | Source | Notes |
|---|---|---|---|
| P1 | **Acorns** (tanbark, valley, blue, live, black oak) | The staple of California Indian diets; present anywhere with oaks (60,000 km2 potential) | Needs an item (acorn) + leaching to edible meal; a drop from oaks. In Oregon whiteoak/blackoak also give acorns. One "acorn" item works for all oaks. |
| P2 | **Pinyon nuts** | *Pinus monophylla*, Great Basin | Needs the pinyon tree. |
| P2 | **Mesquite pods** | Mesquite washes | Needs mesquite. |
| P2 | **Prickly pear fruit and pads** | *Opuntia* | Needs the block. |
| P2 | **Elderberry, toyon berries, manzanita berries, wild grape (*Vitis californica*), California blackberry** | Fruitingbush variants (reuse vanilla blueberry/blackberry/redcurrant harvests, as Oregon did) | Cheap: add to fruitingbush types with a retextured harvest. |
| P3 | **Miner's lettuce, chia (*Salvia columbariae*), yucca fruit, agave hearts, bulbs (brodiaea, Indian potato), tules (already)** | | P3. |

## 6. Vegetation classes California needs beyond ids 54-59

The current mapping sends everything else to Oregon classes (klamath_*, red_fir_forest, westside_bottomland etc.). Draft classes (tree mix in percent of trees; understory by id; new ids marked *new*; tree/ha are design values):

| Proposed key | Replaces / area | Trees | Understory | Notes |
|---|---|---|---|---|
| `ca_blue_oak_woodland` | blue oak - foothill pine BpS, about 31,700 km2; 7114 EVT 6,257 | blueoak 62, graypine 20, liveoak 10 (interior), valleyoak 3, whiteoak 0, buckeye 5 (*new*) | wildoats 35 (*new*), ripgutbrome 15, bunchgrass 15, poppy 5, lupine 5, californiabuckwheat 5, poisonoak 10, ceanothus 10 | 25-60 trees/ha, savanna with wide crowns. Replaces ca_oak_savanna (56) for the foothills; keep 56 for valley margins and ruderal conversions. |
| `ca_valley_oak_riparian` | Central Valley riparian BpS 15,775 + CV mixed oak savanna 5,650; 7151/7152 EVT 720 | valleyoak 30, fremontcottonwood 20 (cottonwood), willow 20, whitealder 5, sycamore 10, boxelder 5, blueoak 10 | wildgrape 20 (*new*), blackberry 20, sedge 15, mugwort 10, wildoats 15, elderberry 10, arundo 10 | Currently `westside_bottomland` (red alder, bigleaf maple, redcedar): redcedar and red alder do not occur on the San Joaquin or Sacramento floodplains. Valley oak is the signature. |
| `ca_live_oak_woodland` | 7113 + 7014 + 7118 + 7029 + 586/553/799 BpS, about 20,000 km2 | liveoak 75 (coast, interior, canyon), blueoak 5, sycamore 5 (creeks), madrone 5, bayleaf (Oregon `myrtle`, *Umbellularia*, it is the same species as California bay) 10 | poisonoak 20, toyon 10, coyotebrush 10, wildoats 25, sword fern 10 (shade) | Oregon's `klamath_oak_woodland` draws whiteoak 35 and blackoak 28. `myrtle` is already right for California bay laurel. |
| `ca_giant_sequoia_grove` | 144 km2 | sequoia 35, sugarpine 20, whitefir 15, incensecedar 15, ponderosa 10, redfir 5 | bracken, dogwood, lupine, ceanothus | Grove overlay needed (finding 4). |
| `ca_sierra_mixed_conifer` | 7028 (17,351) + 7027 (10,278) + 7030 (5,952) | ponderosa 25, sugarpine 18, incensecedar 18, whitefir 22, blackoak 10, douglasfir 3, jeffreypine 4 | mountain misery (*Chamaebatia*, a major Sierra understory), manzanita 20, ceanothus 25, bracken, bearclover | The existing `klamath_mixed_conifer` uses Douglas-fir 29 and Oregon grape: Douglas-fir is minor in the Sierra, and its forest floor is mountain misery. Fair as is for a first pass; a refinement. |
| `ca_jeffrey_pine` | 3,741 + BpS about 12,900 | jeffreypine 85, whitefir 5, lodgepole 5, incensecedar 5 | sagebrush 25, bitterbrush 20, bunchgrass, wax currant, manzanita | Reuse `klamath_open_pine` (ponderosapine 42, incense 14, Douglas-fir 14): Douglas-fir should be 0 east of the crest. |
| `ca_coast_closed_cone` | 149 km2 (7177) + planted Monterey cypress/pine | montereypine 40, montereycypress 30, bishop/knobcone 20, coastlive oak 10 | coyotebrush, sagescrub, iceplant, ivy | Small. P3. |
| `ca_pinyon_juniper` | 2,825 + 718 | pinyon 50, utahjuniper 40, jeffrey 5, curlleafmahogany 5 | sagebrush, blackbrush, bitterbrush, bunchgrass | Currently `juniper_woodland` (western juniper 90): Great Basin pinyon-juniper is not western juniper (that is the Columbia Plateau). New pinyon asset required. P2. |
| `ca_joshua_tree_woodland` | within 7082 (19,524) and 7087 | joshua 100 (4-12 per ha) | blackbrush 25, creosote 15, bursage 10, yucca 10, buckwheat 10, galleta grass 10 (use bunchgrass), cholla 10, desert marigold 5 | Replaces desert_upland_scrub's western juniper. P1 together with the Joshua tree. |
| `ca_desert_riparian_bosque` | 523 + 522 BpS (5,200), 9010 washes; Colorado, Mojave and Owens rivers | mesquite 30, fremontcottonwood 20, willow 20 (Goodding's), tamarisk 20, palo verde 5, desertwillow 5 | arrowweed (*Pluchea sericea*), saltgrass, tule, giant reed | Currently `desert_upland_scrub` and `eastside_riparian` (aspen, redalder and Douglas-fir appear in that mix: clearly wrong in the Colorado Desert). P2. |
| `ca_fan_palm_oasis` | tiny polygons (Palm Springs, 29 Palms, Anza-Borrego) | fanpalm 95, cottonwood 5 | sedge, rush, saltgrass | Needs palm asset and spring position data (or palm spawn at spring blocks). P3 as a class; P2 as the single tree. |
| `ca_vernal_pool` / `ca_alkali_playa_edge` | Central Valley hardpan; not in LANDFIRE separately | none | goldfields, downingia, saltgrass | Cannot be placed from LANDFIRE; skip (P3). |
| `ca_serpentine` | 7021, 7270, 7099, 7234: Klamath and Coast Range, about 700 km2 | foothill pine, Jeffrey pine, incense-cedar, cypress (McNab, Sargent) | sparse | Existing class is `chaparral` or `klamath_open_pine`. Skip, P3. |
| `ca_coastal_scrub` refined | 7092 + 7128, 6,735+832 EVT; BpS 14,869 | liveoak 40, coastal scrub oak 20, elderberry 10 | coyotebrush 30, californiasagebrush 25, blacksage 15, buckwheat 10, ceanothus 5, ... | Existing 58 draws whiteoak 100 + sagebrush 35 + cheatgrass. Refine understory only. |
| `ca_chaparral` refined | 34 chaparral | scrub oak 10, ponderosa 0, madrone 0, toyon | chamise 40, ceanothus 25, manzanita 20, scrub oak 5, sagebrush 5, whiteoak 0 | Existing `chaparral` (34) is madrone 40, ponderosa 30, whiteoak 30 as trees and manzanita/ceanothus: the trees are wrong (madrone and ponderosa should be near 0 for chaparral). |
| `ca_ruderal_forest` | EVT 9302 1,313 + urban evergreen 1,100 | eucalyptus 60, montereycypress 15, fanpalm 10, olive 5, pepper 5 | ivy, iceplant, pampas, wild oat | Plantation/escaped eucalyptus. P1 with eucalyptus. |
| `ca_salt_desert_scrub` refined | 15,277 BpS (San Joaquin Valley floor) | none | allscale/saltbush, iodine bush, saltgrass, pickleweed | Currently `salt_desert_scrub` (rabbitbrush, cheatgrass, sagebrush). Refine with saltbush. |

## 7. Vanilla assets that are fair stand-ins (checked in G:\Games\Vintagestory\assets\survival)

| Need | Vanilla asset | Fit |
|---|---|---|
| California poppy | `flower-goldenpoppy` (worldproperties/block/flower.json, blocktypes/plant/flower.json) | good for a first pass |
| Barrel cactus (*Ferocactus cylindraceus*) | `barrelcactus-normal` | good |
| Cholla | `silvertorchcactus` | fair; damage-on-touch matches cholla |
| Saguaro | `saguarocactus` | **wrong in California; Colorado River edge only. Suppress.** |
| Giant reed | `tallplant-coopersreed`, `bamboo` | fair |
| Mesquite / paloverde | tree generator `acacia` (+ `deadacacia`, `pricklymoses`) | fair for form, wrong color/leaf |
| Foxtail/bristlecone/limber/whitebark | treegen `bristleconepine` | fair |
| Redwood and sequoia wood | wood type `redwood`; Oregon `redwood` asset | good base for sequoia |
| Feral walnut | wood/treegen `walnut` | fair |
| Palm | none (`ferntree` weakly) | missing |
| Sage, lavender | `herb-sage`, `herb-lavender` | tiny herbs, not shrubs |
| Red/blue berries | `fruitingbush` berry types (blueberry, redcurrant, blackberry, raspberry) | reuse for toyon, elderberry, manzanita, grape |
| Grass | `tallgrass` (veryshort to verytall) | green; the Californian golden dry grass needs a baked straw variant |

## 8. Suggested work items (ordered)

P1 (large area or iconic and clearly wrong without it):
1. Annual-grass block "wild oats/ripgut" tall golden (also red brome tint). Add to ca_annual_grassland and oak classes.
2. Creosote bush shrub + white bursage + California buckwheat + brittlebush (desert shrub quartet; replace bitterbrush/rabbitbrush in classes 54, 55, 59).
3. Joshua tree (yucca rosette generator, Mojave overlay) and blackbrush; new class `ca_joshua_tree_woodland`.
4. Evergreen live oak (covers coast, interior, canyon live oak and scrub oak).
5. Blue oak (grey-blue deciduous, also covers Engelmann oak) and valley oak (larger variant of the same).
6. Gray pine.
7. Chaparral shrub trio: chamise, recoloured manzanita and ceanothus; coyote brush; California sagebrush (finer recolour of sagebrush); sage trio (black, white, purple).
8. Giant sequoia (variant of redwood generator) with a grove overlay (USFS grove polygons).
9. Eucalyptus (blue gum) with `ca_ruderal_forest`.
10. Acorn item (one item for all oaks).
11. Class corrections: ca_oak_savanna to blue oak woodland, `chaparral` trees, `westside_bottomland` on Central Valley riparian to a valley-oak mix, `desert_upland_scrub` to Joshua tree, and `desert_riparian` to cottonwood/mesquite/tamarisk.

P2: fan palm; mesquite/palo verde via acacia generator; pinyon + Utah juniper; California sycamore; prickly pear/beavertail; ocotillo; cholla; yucca (Mojave/Whipple, shares rosette with Joshua tree); saltbush; tamarisk; iceplant; pampas grass; Monterey cypress; spring wildflower mosaic (goldfields, owl's clover); yellow starthistle/mustard yellow wildflower; toyon/elderberry fruit bushes; poppy retexture; Jeffrey pine tint; red fir tint.
P3: closed-cone pines, foxtail, curl-leaf mahogany, buckeye, poison oak, agave, desert annuals, ivy, vernal pools, serpentine, fan palm oasis class.

## 9. Sources

- Cal-IPC Inventory, https://www.cal-ipc.org/plants/inventory/ (ratings as read from the fetched page: High for Arundo donax, Bromus madritensis ssp. rubens, Bromus tectorum, Brassica tournefortii, Centaurea solstitialis, Carpobrotus edulis, Cortaderia selloana/jubata, Tamarix ramosissima/parviflora, Elymus caput-medusae, Cytisus, Genista, Hedera, Delairea, Lepidium latifolium, Rubus armeniacus; Moderate for Ailanthus, Avena, Brassica nigra, Bromus diandrus, Washingtonia robusta; Limited for Eucalyptus globulus, Olea, Schinus molle, Schismus, Salsola tragus, Robinia)
- Washingtonia robusta assessment, https://www.cal-ipc.org/?p=67606 and https://calinvasives.ucdavis.edu/scorecard/washingtonia-robusta-scorecard
- Giant sequoia FEIS (about 75 groves, 35,607 acres), https://research.fs.usda.gov/feis/species-reviews/seqgig and https://research.fs.usda.gov/silvics/giant-sequoia
- Blue oak - foothill pine: LANDFIRE BpS 11140, https://research.fs.usda.gov/sites/default/files/feis/bps/11140_4_5.pdf ; UC Oaks, https://ucanr.edu/site/uc-oaks/blue-oak-foothill-pine-woodland-wildlife-habitat ; FEIS gray pine, https://research.fs.usda.gov/feis/species-reviews/pinsab ; NVCS, https://www1.usgs.gov/csas/nvcs/unitDetails/899472
- Joshua tree range (CDFW ds3020), https://filelib.wildlife.ca.gov/Public/BDB/GIS/BIOS/metadata/DS3020.html ; USGS Joshua tree distribution data, https://www.usgs.gov/data/distribution-data-and-habitat-models-joshua-trees-yucca-brevifolia-and-y-jaegeriana-throughout ; ecological site R030XB174CA, https://edit.jornada.nmsu.edu/catalogs/esd/030X/R030XB174CA
- Not verified on the web (from general knowledge): form and colour descriptions of species, acorn/pinyon/mesquite use, Joshua tree's placement within LANDFIRE 7082, composition of EVT 9302.
- Local files: docs/VEGETATION.md, tools/baker/crosswalk-evt.csv and crosswalk-bps.csv, lf_areas.md, vanilla assets/survival/{blocktypes/plant, worldproperties/block, worldgen/treegen, worldgen/blockpatches/other.json}.
