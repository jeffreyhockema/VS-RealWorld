# Washington plant assets missing from the Real World Asset Pack set

Research only; no project files edited. Areas are km2 inside the Washington polygon from lf_areas.md (EVT = existing, BpS = potential). "OR" = Oregon km2 of the same type.

## 0. Sources and confidence

Fetched and read:
- LANDFIRE BpS 759 model, North Pacific Hypermaritime Western Red-cedar-Western Hemlock Forest (Henderson and Lesher, 2020): https://research.fs.usda.gov/sites/default/files/feis/bps/11780_1_2_7.pdf
- WA State Noxious Weed List 2026 (class letters below come from this): https://www.nwcb.wa.gov/pdfs/common-name-2026.pdf
- Palouse Prairie description (NRCS ecological site groups, USGS NVCS, Idaho CDC): https://idfg.idaho.gov/ifwis/idnhp/cdc_pdf/palous97.pdf , https://edit.jornada.nmsu.edu/catalogs/esg/009X/R009XG430WA

Not individually fetched (species lists below are from standard references, e.g. Franklin and Dyrness, Burke Herbarium, WNPS, FEIS, WA DNR NHP ecological systems). Check before building: https://burkeherbarium.org/imagecollection/ , https://www.wnps.org/native-plants , https://www.fs.usda.gov/database/feis/plants/ , https://www.dnr.wa.gov/NHP , https://www1.usgs.gov/csas/nvcs . The web search was thin, so treat the "where in WA" and the species mixes as informed expert judgement, not citations.

## 1. Most important findings

1. **The crosswalk already maps every Washington type, so nothing in WA falls to "no class".** crosswalk-bps.csv / crosswalk-evt.csv have rows for Hypermaritime (to `coast_spruce_hemlock`), Mesic Subalpine Parkland, Broadleaf Landslide, Avalanche Chute / Montane Shrubland (to `mountain_shrub`), Palouse and all steppe (to `bunchgrass_steppe` / `cheatgrass_steppe`), Alpine (to `alpine_meadow`), Spruce-Fir and Subalpine Woodland and Parkland (to `subalpine_spruce_fir`). The gap is fidelity, not coverage. Many BpS names show Oregon km2 = 0 only because LANDFIRE codes them by map zone; they are not missing types.
2. **`mountain_shrub` is wrong for the west side.** EVT 7084 North Pacific Montane Shrubland (2,287 km2) and 7083 Avalanche Chute (105) map to `mountain_shrub`, whose mix is western juniper 30, aspen 25, ponderosa 20 plus bitterbrush and sagebrush. Fine on the east slope, absurd on the Olympics and west Cascades. Check row order in crosswalk-evt.csv (clearcut shrub may already be caught by the "young forest" rule). Needs a westside class (section 6, class W5).
3. **The biggest WA forest EVT is the Pacific silver fir type.** 7042 Mesic Hemlock-Silver Fir is 12,057 km2 (6.9% of WA; OR 1,992), 7174 adds 4,122, BpS 729 is 10,327. It currently runs on `noblefir`. The tree is a modest visual miss (see T1).
4. **7063 Broadleaf Landslide Forest is 6,986 km2 (4%) but its BpS is only 236 km2.** In practice it is LANDFIRE's label for regrown alder/maple/cottonwood stands on logged ground. It maps to `westside_hardwood_conifer` (bigleafmaple 28, douglasfir 28); a red-alder-heavier mix is closer.
5. **The largest single WA BpS (672 Columbia Plateau Steppe and Grassland, 31,590 km2, 18%) plus about 21,000 km2 of wheat, fallow and row crop on it** is all `bunchgrass_steppe` / `cheatgrass_steppe`. Oregon covers the species, but the look is one grass and one forb. Cheap diversification here is the most area-efficient visual win in the state.
6. **Vanilla already has strong stand-ins** for several things (section 2), so a good share of the "missing" list is retexturing or id reuse, not new models.
7. **Washington's weed list changes the invasive picture.** English ivy and holly are only Class C (widespread, meaning they persist); knotweeds and Scotch broom are Class B; reed canarygrass, Himalayan and evergreen blackberry and Russian olive are Class C.

## 2. Vanilla assets worth reusing (G:\Games\Vintagestory\assets\survival)

- **Treegen:** `silverbirch`, `himalayanbirch`, `riverbirch` (paper birch and water birch: good), `dwarfbirch` (shrub birch, bog birch), `larch` and `deepforestlarch` (western larch, subalpine larch: good), `bristleconepine` and `mountainpine` (whitebark pine: good look), `mountainmaple` (Rocky Mountain / Douglas maple: acceptable), `norwaymaple` (Norway and sycamore maple escapes), `englishoak` (none needed; Garry oak is `whiteoak`), `baldcypress*` (not needed), `scotspine`, `fir`.
- **Flowers (blocktypes/plant/flower.json variants):** `heather` (fine stand-in for pink mountain-heather, Phyllodoce), `horsetail` (Equisetum, good), `ghostpipewhite/pink/red` (Monotropa and Pterospora, genuine WA forest-floor plants: good), `lilyofthevalley` (false lily-of-the-valley, Maianthemum dilatatum: good), `bluebell` (harebell / Campanula, camas-like blue: ok), `forgetmenot` (forget-me-not, Myosotis), `edelweiss` (alpine white: stand-in for pearly everlasting / western anemone, ok), `wilddaisy` (fleabane, aster, daisy), `cowparsley` (cow parsnip: good), `mugwort` (Artemisia / sagebrush forb), `goldenpoppy`, `woad` (yellow mustards).
- **Ferns:** `fern-deerfern` (deer fern, Blechnum spicant: exact genus match), `fern-cinnamonfern` (lady fern / wood fern stand-in), `fern-eaglefern` (bracken, already ours), `fern-hartstongue`, plus `tallfern`.
- **Epiphytes and ground:** `hanginglichen` (type `oldmansbeard`: a good Hoh / hypermaritime look), `lichen`, `mushroom`, `reedpapyrus` (tule, ours), `wildvine` (English ivy / clematis stand-in on trunks), `bamboo` (knotweed stand-in: tall, canes, dense stands), `fruitingbush` and `berrybush` patches. No vanilla moss or clubmoss plant exists.
- **Blockpatches:** vanilla flower patches already place heather, horsetail and ghostpipe in the right zones in Oregon runs.

## 3. Trees

| id | Species | Where in WA, importance | Stand-in and cost | Pri |
|---|---|---|---|---|
| `pacificsilverfir` | Pacific silver fir, *Abies amabilis* | Dominant mid-slope on the Olympics and west Cascades (EVT 7042 12,057, 7174 4,122; BpS 729 10,327, 758 2,939). Narrow, dense, spire crown, pale bark | `noblefir` (OR has Abies procera/amabilis in one id). Stand-in is acceptable; difference is crown width and branch droop, not obvious in blocks | P2 |
| `alaskacedar` | Alaska yellow-cedar, *Callitropsis nootkatensis* | Upper hemlock zone, Olympics, Cascades crest, North Cascades; drooping branchlets, sparse crown; sits in the BpS 759 description at the top of the zone; ~ low thousands km2 within 7041 (2,425), 7038 (587) | `redcedar` (poor: fatter, glossier) or `mountainhemlock`; a droopy-branch variant of redcedar generator is cheap | P2 |
| `whitebarkpine` | Whitebark pine, *Pinus albicaulis* | Treeline, east Cascades and Okanogan (7046 696, BpS 731 1,422). Blister rust has killed most; at 100 years assume rare snags | vanilla `bristleconepine` / `mountainpine` is a good stand-in | P3 |
| `subalpinelarch` | Subalpine larch, *Larix lyallii* | North Cascades (Enchantments, Glacier Peak), tiny but iconic gold in fall (7046) | `westernlarch` (vanilla larch): good | P3 |
| `paperbirch` | Paper birch, *Betula papyrifera* | NE WA mesic mixed conifer, Okanogan, riparian (inside 7047 3,941, 7106 3,196) | vanilla `silverbirch`: excellent | P3 (P2 if NE class is built) |
| `waterbirch` | Water birch, *Betula occidentalis* | Columbia Basin foothill and canyon riparian (9002 392; 9502 73; 9012 403) | `riverbirch` or `silverbirch` small | P2 with eastside riparian |
| `pacificdogwood` | Pacific dogwood, *Cornus nuttallii* | Puget and Willapa lowlands, small understory tree under Douglas-fir; white spring bracts | `vinemaple` (ok); very low visual priority | P3 |
| `cascara`, `bittercherry`, `pacificcrabapple` | *Frangula purshiana*, *Prunus emarginata*, *Malus fusca* | Lowland riparian and swamp edges (9165 96 km2; 7156 3,669). Crabapple thickets in tidal swamps and Puget fringes | `vinemaple` / `willow` / `redalder`; barely noticeable | P3 |
| `rockymaple` | Rocky Mountain / Douglas maple, *Acer glabrum* (var. douglasii) | NE WA, east Cascades, canyon shrub layer | `vinemaple` or vanilla `mountainmaple` small | P3 |
| `blackhawthorn` | Black hawthorn, *Crataegus douglasii* | Eastside riparian and Palouse thickets (Palouse snowberry-rose-hawthorn) | `willow`/`vinemaple` stand-in; better as a shrub (section 4) | P3 |
| `rockyjuniper` | Rocky Mountain juniper | NE WA scabland edge, few km2 | `westernjuniper` fine | skip |
| Garry oak, madrone, bigleaf maple, western larch, yew, white pine, grand fir, Engelmann spruce, subalpine fir, aspen, black cottonwood | all exist | Verified: `whiteoak`, `madrone`, `bigleafmaple`, `westernlarch`, `pacificyew`, `westernwhitepine`, `grandfir`, `engelmannspruce`, `subalpinefir`, `aspen`, `cottonwood` | no work | - |

Not an asset but worth doing: `bigleafmaple` and vine maple draped with moss and licorice fern in the Hoh / Quinault rainforest (7036 4,262; BpS 723 6,218; 759 5,758). A "mossy" texture variant of the bigleafmaple leaf and trunk plus vanilla hanginglichen on spruce branches is the single most recognisable Washington look. Cost: texture variant only. P1.

## 4. Shrubs and understory

| id | Species | Where, importance | Stand-in | Pri |
|---|---|---|---|---|
| `alaskahuckleberry` | Alaska / oval-leaf blueberry, *Vaccinium alaskaense / ovalifolium*; also rusty menziesia, *Menziesia ferruginea* | Understory dominant of BpS 759 and 729 (about 16,000 km2 of BpS) | `huckleberry` (red huckleberry) is the same family and a good stand-in; add menziesia as `shrub` retexture | P3 (class tweak only) |
| `sitkaalder` | Sitka / slide alder, *Alnus viridis ssp. sinuata* | Avalanche chutes (7083 105; 7084 2,287), montane shrubland | `redalder` small, or `vinemaple`; best as shrub type | P2 |
| `mountainash` | Sitka / Cascade mountain-ash, *Sorbus sitchensis / scopulina* | Subalpine, avalanche chutes, NE WA montane | none (a red-berry shrub; retexture `fruitingbush`) | P3 |
| `serviceberry` | Saskatoon, *Amelanchier alnifolia* | Foothill deciduous shrubland (7106 3,196 km2; BpS 671 817), Palouse thickets, forest edges. Wild food | none in OR set; new `shrub`/`fruitingbush` type | P2 |
| `mockorange` | *Philadelphus lewisii* | Same 7106 type, eastside canyons; white scented flowers | `oceanspray` (acceptable) | P3 |
| `rose` | Wood and Nootka rose, *Rosa woodsii / nutkana* | Eastside shrubland, Palouse thickets, westside riparian | `snowberry` retexture with pink flower | P2 |
| `ninebark` | Pacific / mallow ninebark, *Physocarpus capitatus / malvaceus* | Westside riparian and NE WA mesic forest edge | `oceanspray` / `snowberry` | P3 |
| `redosierdogwood` | *Cornus sericea* | All riparian, red stems; both sides | `willow` (shrub) | P3 |
| `hardhack` | Douglas spiraea, *Spiraea douglasii* | Wet meadows, tidal marsh edge, wooded swamp (7662 430; 9165 96) | `willow` / `salmonberry` | P3 |
| `labradortea` | Labrador tea, bog laurel, *Rhododendron groenlandicum*, *Kalmia* | Sphagnum bogs (Willapa, Pend Oreille); small area | `rhododendron` | P3 |
| `stiffsage` | Stiff sagebrush, *Artemisia rigida* | Channeled scabland (7065 1,902; BpS 668 2,258 + 427 929). Low, compact grey mat | `sagebrush` (poor: too tall) | P2 |
| `threetipsage` / `hopsage` | *Artemisia tripartita*, spiny hopsage *Grayia spinosa* | Basin sagebrush, Hanford, Columbia Basin (7080 5,908; 7125 3,623) | `sagebrush` / `bitterbrush` | P3 |
| `buckwheat` | Rock, sulfur and thyme buckwheat, *Eriogonum* spp. | Scabland and shrub-steppe mats; yellow and cream flowers | none; wildflower retexture | P2 |
| `greasewood` | *Sarcobatus vermiculatus* | Alkaline flats (BpS 681 67; 7153); tiny in WA | `rabbitbrush` | P3 |
| `chokecherry` | *Prunus virginiana* | Eastside shrub and riparian; wild food | `serviceberry` | P3 |
| `hazel` | Beaked hazelnut, *Corylus cornuta* | Westside lowland and mesic forests; nuts | none | P3 |
| `redelder` | Red elderberry, *Sambucus racemosa* | Westside everywhere; red berries (toxic raw) | `thimbleberry` | P3 |
| `twinberry`, `indianplum`, `snowbrush` | *Lonicera involucrata*, *Oemleria cerasiformis*, *Ceanothus* | Westside lowland; ceanothus exists | existing | skip |

## 5. Grasses, forbs, wildflowers, epiphytes

| id | Species | Where, importance | Stand-in | Pri |
|---|---|---|---|---|
| `avalanchelily` | Avalanche lily, *Erythronium montanum*; glacier lily *E. grandiflorum* (east) | Subalpine meadows right after snowmelt, Rainier, Olympics, North Cascades (BpS 738 1,096; 725 742; 756 703) | `trillium` (white flower, reasonable) | P1 (retexture) |
| `westernanemone` | Western pasqueflower, *Anemone occidentalis* | Subalpine meadows, famous mop-head seeds; Rainier | `edelweiss` | P2 |
| `partridgefoot`, `mountainheather` | *Luetkea pectinata*; pink and white mountain-heather, *Phyllodoce empetriformis*, *Cassiope mertensiana* | Alpine dwarf shrubland (7068 325; BpS 738 1,096) | vanilla `heather`: good for pink heather; partridgefoot uses `edelweiss`/low sedge | P1 (heather), P3 (partridgefoot) |
| `subalpinelupine` | *Lupinus latifolius / arcticus / lepidus* | Subalpine meadows | already `lupine` | exists |
| `bistort`, `valerian`, `subalpinedaisy` | *Bistorta bistortoides*, *Valeriana sitchensis*, *Erigeron peregrinus* | Meadows | `wilddaisy`, `cowparsley` | P3 |
| `shootingstar`, `yellowbell`, `lomatium`, `phlox`, `lupine-silky` | Palouse and shrub-steppe spring forbs | Columbia Plateau (BpS 672 31,590; 7123 7,230; 7134 3,528; 7142 Palouse 98 km2, BpS 680 219) | `balsamroot`, `paintbrush`, `lupine` existing; add one pink/white spring forb | P2 |
| `sandbergbluegrass` | Sandberg bluegrass, *Poa secunda*; Idaho fescue; bluebunch wheatgrass | Steppe; `bunchgrass` covers the grass, height variants exist | adequate | P3 (add a very short sandberg type, scabland) |
| `bitterroot` | *Lewisia rediviva* | Basin scabland, rocky steppe, wild food | wildflower retexture | P3 |
| `clubmoss` | Spikemoss / clubmoss, *Selaginella oregana*, licorice fern *Polypodium glycyrrhiza* | Hoh/Quinault/Queets and Puget lowlands, on bigleaf maple limbs | maple texture variant (see section 3) | P1 (with the mossy maple) |
| `ladyfern` | *Athyrium filix-femina*, deer fern *Blechnum spicant*, spiny wood fern | Westside forest floor, every wet forest | vanilla deerfern and cinnamonfern as `fern` variants: good | P2 (cheap: reuse vanilla) |
| `forestherbs` | Vanilla leaf, bunchberry, queen's cup, foamflower, twinflower, false Solomon's seal, wild ginger | NE WA and westside understory | vanilla `lilyofthevalley` | P3 |
| `horsetail` | *Equisetum* | Wet ground, riparian; vanilla exists | use `flower-horsetail` | P2 (patch placement only) |
| `devilsclub`, `oxalis` | exist | Hoh/Quinault | no work | - |
| `nettle` | Stinging nettle, *Urtica dioica* | Riparian and disturbed westside | `tallfern`/`fireweed` | P3 |

## 6. Invasives that would persist 100 years (WA Noxious Weed list 2026)

| id | Species, class | Where, why it persists | Stand-in | Pri |
|---|---|---|---|---|
| `englishivy` | *Hedera helix* (Class C, listed cultivars) | Puget Sound lowlands and Columbia Gorge forests; carpets floor and climbs trunks; shade-tolerant, no natural control | vanilla `wildvine`, plus an `oxalis`-style carpet | P2 |
| `holly` | English holly, *Ilex aquifolium* (Class C "common holly") | Lowland Puget second growth; bird-dispersed, shade-tolerant, 5 to 10 m evergreen understory tree | `evergreenhuckleberry` shrub (poor) or a new dark shrub | P3 |
| `knotweed` | Japanese, giant, Bohemian and Himalayan knotweed (Class B) | Riparian corridors both sides of the Cascades; dense monotypes 2 to 4 m | vanilla `bamboo` plants: good | P2 |
| `reedcanary` | Reed canarygrass, *Phalaris arundinacea* (Class C) | Wetlands, valley floors, ditches, Skagit, Yakima; usually permanent | `sedge` / `tallplant` retexture | P2 |
| `evergreenblackberry` | Cutleaf (evergreen) blackberry, *Rubus laciniatus* (Class C) | with Himalayan; same habitat | `blackberry` | skip |
| `cheatgrass`, `medusahead` | *Bromus tectorum*; *Taeniatherum caput-medusae* (Class B) | Columbia Basin, Palouse; fire cycle | `cheatgrass` exists | skip |
| `russianthistle` | tumbleweed, *Salsola tragus* | Disturbed ground, old fields east | `rabbitbrush` | P3 |
| `knapweed` | Diffuse, spotted knapweed (Class B) | East side open ground, pink and white flowers | `balsamroot` retexture | P3 |
| `yellowstarthistle`, `toadflax` | Class B | Klickitat / Yakima / Gorge | wildflower retexture | P3 |
| `russianolive` | *Elaeagnus angustifolia* (Class C) | Eastside riparian | `willow` | P3 |
| `saltcedar` | *Tamarix ramosissima* (Class B) | Columbia and Snake, tiny | skip | - |
| `butterflybush` | *Buddleja davidii* (Class B) | Gravel bars, roads, lowlands | `ceanothus` | P3 |
| `purpleloosestrife`, `yellowflag` | Wetlands (Class B) | pink spikes / yellow irises | `fireweed` | P3 |
| `spartina` | Smooth and common cordgrass (Class A/B, eradication) | Willapa Bay, Puget deltas; at 100 years assume it survived | `sedge`/`beachgrass` | P3 |
| `sycamoremaple`, `treeofheaven`, `blacklocust` | Escaped urban trees | Puget lowlands, east riparian towns | vanilla `norwaymaple`, `walnut`-type | P3 |
| `blackberry`, `scotchbroom`, `beachgrass` | exist | | | - |

## 7. Wild foods worth adding

Already: camas, wapato, salal, huckleberry, evergreen huckleberry, thimbleberry, salmonberry, blackberry, Oregon grape.
- **Mountain huckleberry** (*Vaccinium membranaceum*): the iconic WA huckleberry (Yakama and Cascades subalpine). New `fruitingbush` type, red-purple berry. P1/P2 (cheap: one type in fruitingbush.json).
- **Alaska blueberry** (V. alaskaense): P3, reuse huckleberry.
- **Serviceberry (Saskatoon)**, **chokecherry**, **red elderberry**: P2 for serviceberry, P3 others (fruitingbush types).
- **Hazelnut** (beaked hazelnut): P3.
- **Bitterroot** and **biscuitroot / cous** (*Lomatium cous*), **Indian celery** (*Lomatium nudicaule*): the eastside counterparts of camas; P3 `flower` types with root drop like camas/wapato.
- **Pacific silverweed** (*Argentina egedii*) and **springbank clover** (tidal marsh roots), **riceroot** (*Fritillaria camschatcensis*): P3, tidal marsh.
- **Cattail** (*Typha latifolia*): P3, vanilla reeds as stand-in.
- Acorns (Garry oak), bracken fiddleheads, nettle, kinnikinnick: P3.

## 8. New or retuned vegetation classes

Proposed ids continue from 59. Weights sum to ~100.

**W1 `olympic_rainforest`** (Hoh, Queets, Quinault valley floors; part of EVT 7036 4,262, BpS 723 6,218). P1.
Trees: sitkaspruce 34, westernhemlock 34, bigleafmaple 12 (mossy variant), vinemaple 8, redcedar 6, redalder 4, douglasfir 2. Understory: swordfern 22, oxalis 20, deerfern (vanilla fern) 15, salmonberry 15, huckleberry 10, devilsclub 8, clubmoss patches 10. Hanging lichen on spruce.

**W2 `hypermaritime_cedar_hemlock`** (BpS 759 5,758; EVT 7178 1,250; currently folded into `coast_spruce_hemlock`). P1/P2.
Trees: westernhemlock 40, redcedar 28, noblefir/silver fir 10, sitkaspruce 8, alaskacedar 6, douglasfir 3, bigleafmaple 3, vinemaple 2. Understory: alaskahuckleberry (huckleberry) 25, deerfern 15, swordfern 15, salal 15, devilsclub 10, menziesia 10, oxalis 10. Note: BpS text says too wet for Douglas-fir and no fire; wind is the disturbance.

**W3 `ne_cedar_hemlock`** (NE and N-central WA: Pend Oreille, Colville, Okanogan Highlands; NRM mesic montane mixed conifer 7047 3,941 km2, OR 1,593; BpS 421 2,736). P1.
Trees: redcedar 28, westernhemlock 16, grandfir 14, douglasfir 12, westernlarch 10, westernwhitepine 6, engelmannspruce 5, paperbirch 4, lodgepolepine 3, rockymaple 2. Understory: huckleberry (mountain) 22, ninebark 12, thimbleberry 14, snowberry 10, oxalis/forest herbs 12, deerfern/cinnamonfern 10, devilsclub 8 (wet sites), mountainash 5, beargrass 7.

**W4 `east_cascade_mesic_mixed`** (7018 4,951 km2, OR 1,482; BpS 721 4,923). P2. The existing `east_moist_mixed_conifer` is close; add silver fir (noblefir) at the crest and vinemaple, Douglas maple, mountain huckleberry in the understory.

**W5 `westside_montane_shrub`** (EVT 7084 2,287 and 7083 105; BpS 741 205, 740 146). P1 (replaces `mountain_shrub` on the west side).
Trees: noblefir 25, mountainhemlock 20, vinemaple 20, redalder 15, willow 10, subalpinefir 10 (sparse, 15/ha). Understory: sitkaalder 20, vinemaple, fireweed 15, huckleberry 20, thimbleberry 15, beargrass 10, mountainash 10, avalanchelily patches. Keep `mountain_shrub` for the east slope.

**W6 `alpine_heath_meadow`** (7068 325; 7171 1,150; BpS 738 1,096; 756 703; scree 7734 1,648; glaciers 531 are barren/ice already). P1.
Trees: mountainhemlock 60, subalpinefir 30, alaskacedar 10 (8 to 15/ha, krummholz). Understory: heather 25, beargrass 15, avalanchelily 15, lupine 15, paintbrush 10, westernanemone 8, partridgefoot 6, bunchgrass (short sedge) 6.

**W7 `subalpine_meadow_parkland` retune** (7038 587; BpS 725 742; `subalpine_parkland` already exists). P2: add alaskacedar 6, avalanchelily, heather, anemone to the understory.

**W8 `east_subalpine_parkland`** (7046 696; BpS 731 1,422; N Cascades east side, Okanogan). P2. Trees: subalpinefir 35, engelmannspruce 25, whitebarkpine (bristlecone stand-in) 15, subalpinelarch 10, lodgepolepine 10, mountainhemlock 5. Understory: huckleberry 25, heather 15, beargrass 15, bunchgrass 15, lupine 15, paintbrush 15.

**W9 `palouse_steppe`** (BpS 672 31,590; Palouse BpS 680 219, EVT 7142 98; Idaho fescue / bluebunch with snowberry-rose-hawthorn thickets, which the NRCS and Idaho CDC descriptions call out as the Palouse's distinguishing feature). P2.
Trees: none (a few ponderosa on edges). Understory: bunchgrass 45, snowberry 12, rose 8, balsamroot 10, lupine 8, spring forbs (shootingstar, lomatium, phlox) 12, serviceberry 3, cheatgrass 5 (mapped aggressively on abandoned wheat; keep in the young/disturbed column).
**W9b `scabland_steppe`** (7065 1,902; BpS 668 2,258, 427 929): stiffsage 25, Sandberg bluegrass (short bunchgrass) 35, buckwheat 20, balsamroot 10, sagebrush 5, rabbitbrush 5. P2.

**W10 `ne_foothill_shrub`** (7106 3,196, BpS 671 817 + 431 290): serviceberry 20, snowberry 20, rose 15, mockorange 10, chokecherry 10, bunchgrass 15, ninebark 5, ceanothus 5; trees ponderosapine 40, aspen 30, douglasfir 20, rockymaple 10 at 20/ha. P2.

**W11 `eastside_riparian_wa`** (9002 392, 9012 403, 9504 177, 9502 73; BpS 682 2,515): cottonwood 28, willow 25, waterbirch 12, aspen 8, redosierdogwood 10 (as willow), blackhawthorn 5, russianolive 4 (persists), ponderosapine 4, douglasfir 4. Understory: rose 20, snowberry 20, sedge 15, rush 10, reedcanary 15, knotweed 5, bunchgrass 15. P2.

**W12 `puget_lowland_invaded`** (disturbed class for the Puget Sound towns, 7296/7297/7298 are ~3,400 km2 combined in WA; OR ~1,764): extend `disturbed_thicket` with englishivy, holly, blackberry (Himalayan and evergreen), knotweed on stream edges, reedcanary on wet ground, sycamore maple. P2.

**Retunes of existing classes:**
- `westside_hardwood_conifer` for EVT 7063 (6,986 km2): raise redalder to ~25 and add cottonwood on the wet slopes. P2.
- `tidal_marsh` for Puget and Willapa deltas: add silverweed, saltgrass, Lyngbye sedge (use `sedge`), spartina patches. P3.
- `wooded_swamp` (9165, 96 km2): add Pacific crabapple, hardhack, Labrador tea. P3.
- `valley_oak_ash_fir` for South Puget prairie oaks (BpS 743 74, EVT 7008 111): keep; add camas (exists) and shooting star. P3.

## 9. Suggested build order (work items)

1. P1: mossy bigleafmaple variant plus clubmoss / licorice fern patch plus hanginglichen on spruce (W1), class W2.
2. P1: classes W3 (NE cedar-hemlock), W5 (westside montane shrub), W6 (alpine heath meadow); crosswalk fix so 7084 and 7083 stop going to `mountain_shrub`.
3. P1: wildflower retextures (avalanche lily, heather via vanilla, western anemone) and `mountainhuckleberry` fruitingbush.
4. P2: `pacificsilverfir`, `alaskacedar` ids (clone noblefir / redcedar generators); serviceberry, rose, stiffsage, buckwheat shrub/wildflower types; W4, W7, W8, W9, W9b, W10, W11, W12; deer fern and cinnamon fern as fern variants.
5. P2 invasives: English ivy (via vanilla wildvine), knotweed (via vanilla bamboo), reed canarygrass.
6. P3: the rest (whitebark and subalpine larch via vanilla bristlecone and larch, paper birch via vanilla silverbirch, food plants, minor invasives).
