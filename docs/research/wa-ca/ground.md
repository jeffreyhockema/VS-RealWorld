# Washington and California: rock, ground and surface assets beyond Oregon's set

Research only; no project files edited. Areas computed from the real SGMC geodatabase in D:\RealWorld\baker-cache using the project's own `classify_unit` (script: scratchpad\area.py, raw output scratchpad\area.out). Areas are km2 of SGMC polygons (includes water; WA/CA state polygons include coastal water).

## 1. What exists now

### Rocks (geology.py)
13 VS rocks used: andesite basalt chalk chert claystone conglomerate granite limestone peridotite phyllite sandstone shale slate. Vanilla `rock` has 14 (adds bauxite) and `rockwithdeposit` adds obsidian, kimberlite, scoria, tuff, halite, suevite, whitemarble, redmarble, greenmarble, travertine (G:\Games\Vintagestory\assets\survival\worldproperties\block\rock.json, rockwithdeposit.json). Textures exist for all of those (textures/block/stone/rock/*.png).

Vanilla families: `rock` (14 types) gets raw rock, loose stones, cobblestone (+slab, stairs, mossy, lichen, cracked, fanned), stone bricks (+aged, cracked, mossy, slab, stairs), polished rock (+slab), sand-{rock}, gravel-{rock}, crackedrock-{rock}, regolith (disabled), drystone, wallcarving, tile, quern, etc. `rockwithdeposit` types (obsidian, tuff, scoria, halite, marble x3, travertine, kimberlite, suevite) get raw rock plus bricks/polished but cobblestone skips halite/scoria/tuff/travertine, and they have NO sand-/gravel- variant (sand.json and gravel.json load "block/rock" only). So a "new rock" is a large family; a "new ground" block (like Oregon's pumice) is a single gravel-clone block. Oregon's pumice/cinder-red/cinder-black are single recoloured gravel clones (make_volcanic.py), placed by hard-coded lat/lon discs (SoilPass.cs PumiceFields, ObsidianFlows, CinderCones). That is the pattern to reuse; no data layer drives them.

### Ground (soil.py / SoilPass.cs)
STATSGO2 -> texture class 0 loam, sand, gravel, clay, peat, rock. Sand/gravel use the local rock's vanilla sand-{rock}/gravel-{rock}. Clay = vanilla blue rawclay patches; peat = vanilla peat. Lava = bare rock + gravel patches + scoria; obsidian and pumice and cinders = lat/lon discs. SurfacePass: WorldCover/DEM -> beach sand (one sand type, wet sand at shore), sea cliffs rock, stacks. Vegetation classes `salt_desert_scrub`, `coastal_dune`, `desert_sparse` keep vanilla soil.

## 2. SGMC area comparison (km2, classify_unit result)

| rock | OR | WA | CA |
|---|---|---|---|
| (fill: water, unconsolidated, loose Quaternary, unusable) | 125,989 (38%) | 124,625 (56%) | 388,327 (61%) |
| basalt | 115,951 | 38,548 | 13,089 |
| granite | 10,005 | 18,726 | 83,177 |
| sandstone | 19,030 | 13,560 | 53,238 |
| andesite | 15,246 | 12,471 | 44,293 |
| claystone | 23,667 | 0 | 6,757 |
| chalk | 15,125 | 0 | 0 |
| slate | 2,016 | 4,040 | 16,896 |
| phyllite | 862 | 4,105 | 9,911 |
| peridotite | 1,919 | 398 | 5,785 |
| shale | 4,348 | 2,488 | 5,767 |
| conglomerate | 347 | 4,294 | 2,899 |
| limestone | 126 | 513 | 2,207 |
| chert | 0 | 47 | 67 |

Fill (nearest-bedrock) is dominated by water and unconsolidated cover, which is by design. Real classifier problems found (cheap fixes, no new assets):

1. **Gneiss has no entry in TERM_ROCK** (and no NAME_STEMS). WA "Pre-Upper Jurassic gneiss" 3,849 km2 (North Cascades crystalline core: Skagit/Chelan gneiss) falls to "(fill)" (no usable lithology), so it takes the neighbour's rock. CA "Precambrian igneous and metamorphic" (2,950 km2, Mojave/San Gabriel) goes to granite only through minor terms. Map gneiss/orthogneiss -> granite (look is right; vanilla has no gneiss) or phyllite for paragneiss. orthogneiss CA 2,975 km2.
2. **Melange is unmapped**: CA Franciscan melange 3,582 km2 (+5,530 km2 "Paleozoic marine rocks, unit 9" melange, currently slate) is "no usable lithology" -> fill. Franciscan is greywacke (sandstone) with chert, greenstone, serpentinite blocks. Map melange -> sandstone (dominant matrix; shale where marked) is the best vanilla answer; serpentinite blocks are too small for SGMC.
3. **Arkose** (WA 5,040 km2: Chuckanut/Swauk/Cretaceous) unmapped; goes via other terms to conglomerate/shale/fill (1,239 km2 fill). Map arkose -> sandstone.
4. **Dunite** (WA 108 km2 by MAJOR1, Twin Sisters; also "Pre-Tertiary dunite intrusive" 2 km2 fill): add dunite -> peridotite. Also add `anorthosite` (CA 302, -> granite), `hornfels` (CA 236 -> slate), `latite`/`trachyte` (WA 234 -> andesite), `dolostone` (limestone; currently only via minor terms), `evaporite`/`gypsum` (currently LOOSE_TERMS -> fill; see section 4), `gneiss`.
5. Sibling terms present in CA but missing from TERM_ROCK: coarse-detrital in CA is 131,884 km2 (mostly Quaternary alluvium handled as loose cover, 21,308 km2 listed as "Quaternary clastic cover"); fine-detrital WA 18,938 km2 maps to shale (fine); "silt" WA 33,849 km2 is the Palouse loess and channeled-scabland cover (unconsolidated, fill from basalt: correct bedrock-wise).
6. Peridotite/serpentinite: CA 5,785 km2 rock (MAJOR1 serpentinite 2,307 + peridotite 3,478), WA 398 km2, OR 1,919 km2. Oregon already uses vanilla peridotite for the Klamath/Josephine ophiolite; same logic applies. Vanilla peridotite texture is dark green-black; serpentinite is green-grey and Josephine/Klamath outcrops are orange-brown weathered. Acceptable; no new rock (P3 optional tint).
7. Marble: CA 137 km2 + dolostone 700 km2 mapped limestone. Vanilla has whitemarble/redmarble/greenmarble/travertine: marble is a rockwithdeposit type (raw rock, bricks, polished only). Could map metamorphic carbonate (`Metamorphic, carbonate`, CA 137 km2) to whitemarble but the area is small. P3.
8. No glaciers/ice in SGMC for WA/CA (Ice appears only 10 km2 in OR); glaciers come from land cover, not geology.

Net: WA and CA are mostly granite, basalt, sandstone, andesite, slate/phyllite. Everything is a vanilla rock. CA's look is dominated by granite (83,000 km2, 13% of polygons; Sierra, Peninsular Ranges, Klamath) and unconsolidated desert/valley fill, WA by basalt (Columbia River) and granite/gneiss (North Cascades, Okanogan, Idaho batholith edge).

## 3. Rock decisions

| Item | Vanilla / Oregon coverage | Verdict | Data layer | Priority |
|---|---|---|---|---|
| Sierra Nevada granite, N. Cascades granite (Cascade Pass, Chelan) | vanilla granite (white-pink-grey speckle) | acceptable; Sierra granite is very pale, the vanilla texture is slightly pink-grey; no change | SGMC | - |
| Gneiss (WA 3,849, CA ~6,000) | none; falls to fill | map to granite (or phyllite); classifier fix | SGMC | P1 (cheap) |
| Melange / Franciscan (CA 3,582+) | none; fill | map to sandstone (greywacke); fix classifier | SGMC | P1 (cheap) |
| Arkose (WA 5,040) | falls partly to fill | -> sandstone | SGMC | P2 (cheap) |
| Serpentinite / peridotite / dunite | vanilla peridotite | acceptable, Oregon precedent. Optional tinted "serpentinite" ground only if wanted | SGMC | P3 |
| Schist (CA 5,424, mica-schist 3,904, WA 2,131) | -> phyllite | acceptable (grey-silver schist ~ phyllite); watch it reads vanilla | SGMC | P3 |
| Marble | vanilla whitemarble/redmarble/greenmarble | map carbonate-metamorphic to whitemarble: small area | SGMC (Metamorphic, carbonate) | P3 |
| Red sandstone (Red Rock Canyon, Anza-Borrego, Sespe) | vanilla sandstone is tan-orange-ish | acceptable; add a red variant of sandstone sand/gravel only if cliffs look wrong | SGMC + name stems ("red") | P3 |
| Bishop Tuff / welded tuff (Owens Valley, Long Valley), Cascade tuff | chalk (current rule: felsic+tuffy -> chalk); vanilla also has `rock-tuff` | switch ash-flow tuff to `rock-tuff` (rockwithdeposit; no sand/gravel family, no cobble) or keep chalk. Tuff texture matches Bishop Tuff better; but loses cobble/sand/gravel, so a block-level placement choice. Bishop tuff is pink-tan; chalk is white. | SGMC | P2 |
| Diatomite (Monterey, Lompoc) | -> chalk | fine | SGMC | - |
| Chert (Franciscan, Monterey, small) | vanilla chert | fine | SGMC | - |
| Obsidian | vanilla `rock-obsidian`, placed on Oregon discs only | add discs: Medicine Lake / Glass Mountain (CA 41.58N,121.59W), Mono Craters/Obsidian Dome (37.88N,119.02W), Coso (36.0N,117.8W), Inyo domes; Little Glass Mountain; Obsidian Cliff is WY (not relevant). | lat/lon discs like ObsidianFlows | P2 |
| Scoria / cinders (Lava Beds, Amboy, Cinder Cone/Lassen, Mono, Pinnacles, San Francisco volcanic field not in scope) | Oregon cinder-red/black + vanilla scoria | reuse Oregon blocks via CinderCones list (Lassen Cinder Cone 40.53N,121.31W; Amboy Crater 34.55N,115.78W; Cinder Cone Lava Beds; Mono-Inyo cones; Medicine Lake). Needs the Oregon content mod dependency or a base-mod fallback. | discs; later maybe LANDFIRE barren on volcanic units | P2 |
| Halite (rockwithdeposit) | vanilla | see section 4 | - | - |

New rock families are NOT recommended anywhere. Every WA/CA unit has an adequate vanilla analogue; a new rock would need 10-plus block files (raw, cobble, bricks, polished, sand, gravel, cracked, mossy, ...) and ore/rockstrata integration for little visual gain.

## 4. Ground and surface features

Vanilla already has: halite rock, saltwater, snow block/layer, glacierice, packedglacierice, `saltpeter` coating, sulfur ore textures, travertine/whitemarble rocks, sand-{rock} (14 colours: granite, chalk (white), sandstone, basalt (black), etc.), gravel-{rock}, muddy gravel, sludgy gravel, rawclay (blue, red, fire), peat, kimberlite. Oregon adds pumice, cinder-red, cinder-black.

| Feature | Vanilla? Oregon? | Need | Data layer for placement | Priority |
|---|---|---|---|---|
| Playa / salt-crust flats (Death Valley Badwater, Bonneville is UT, Searles, Owens dry lake, Bristol/Cadiz, Mojave Soda Lake, Salton shore, Black Rock-like, Alvord is OR) | Not in Oregon set (Alvord/Summer Lake/Abert are OR playas but only handled via STATSGO and keepVanilla salt_desert_scrub). Vanilla has halite rock and saltpeter coating, no loose salt crust | New block `saltcrust` (white granular gravel-clone, like pumice) and maybe `salt-clay` (pale cracked mud) | LANDFIRE/NLCD "Barren / Playa", STATSGO "salt flat/playa" map-unit names, NHD "Playa" (FCode 36100), SGMC `evaporite` unit | P1 for CA (Death Valley, Mojave, Owens), P2 WA (none really) |
| Borax / evaporite crust (Boron, Searles) | No | same salt-crust block; borax is cosmetic | NHD playa + SGMC evaporite | P3 |
| Tufa towers (Mono Lake, Searles) | vanilla travertine rock (rockwithdeposit; no cobble) | use vanilla `rock-travertine` as a feature stamped at Mono Lake (37.95N,119.03W) and Pyramid Lake NV shores; towers are structure-scale, not ground | lat/lon list | P3 |
| Travertine terraces / hot springs (Mammoth Terraces, Lassen Bumpass Hell, Sulphur Works) | vanilla travertine, boiling water, sulfur | stamp vanilla boilingwater + travertine + sulfur patches via discs. Boiling water liquid exists (blocktypes/liquid/boilingwater.json) | discs | P3 |
| Desert pavement / desert varnish (Mojave, Sonoran, Anza-Borrego, Great Basin) | not covered; STATSGO gives gravel/rock -> vanilla gravel-{rock} already replaces sand with gravel (DesertGravelColumns) | acceptable; a dark-brown "varnished gravel" recolour would help in Mojave/Death Valley, very visible (large area). Single gravel-clone block, like cinder-black | STATSGO name keywords (desert pavement; "Aridisols" gravel texture), vegetation class desert_sparse | P2 |
| Dune sand colours: Oceano (grey-tan), Algodones/Imperial (golden-tan), Kelso (white-pink, Mojave), Eureka Valley/Death Valley Mesquite Flat (tan), Samoa (OR-like), Kelso, Coral Pink is UT | vanilla sand-{rock}: sandstone sand, chalk sand (white), granite sand (pale pink-grey), basalt sand (black). Oregon beaches use one sand (limestone sand wet = realworld:wetsand-limestone) | Sufficient for P1; add 2 recoloured sands later: `sand-gold` (Algodones, Imperial) and `sand-white` (Kelso/Oceano) | WorldCover bare + vegetation class coastal_dune/desert dunes + SGMC unit name "dune"; per-dune table | P2 |
| Black sand beaches (Black Sands Beach, Shelter Cove, Fort Ross is not black; Washington none large) | vanilla sand-basalt = black sand | surface.py picks one sand for all beaches. Use sand-basalt where beach is backed by basalt/Franciscan (Shelter Cove 40.03N,124.07W) or by a lat/lon list | SGMC rock behind the beach | P3 |
| Kelp-wrack / driftwood beaches | Oregon already has driftwood and shells (SurfaceResources); vanilla seagrass/kelp (aquatic) | wrack blocks (kelp piles) for CA coast only; vanilla `flotsam`, seashell in blocktypes/aquatic could be reused without new art | SurfacePass beach class | P3 |
| Glaciers and permanent snowfields (Rainier, Baker, Adams, Olympus, Glacier Peak, Shasta, Lassen has none, Sierra Palisade Glacier) | Vanilla has glacierice, packedglacierice, snowblock, snowlayer. Oregon: only Hood/Jefferson/Sisters small glaciers; project has no ice class yet (LANDFIRE "Perennial Ice/Snow" appears in test_vegetation.py class list; GLIMS/RGI polygons are better) | Use vanilla glacierice on top of terrain where LANDFIRE perennial ice/snow or RGI 7 / GLIMS says glacier: no new art. Colder temps already give snow. Rainier alone has about 25 glaciers; Washington's total is a few hundred km2 (from memory). Highly player-visible | LANDFIRE EVT "Snow-Ice" (already in the vegetation raster) or RGI 7.0 (CC BY 4.0). SGMC has no ice for WA/CA | P1 for WA, P2 CA |
| Mount St. Helens: pumice plain, blast zone, ash, Pumice Plain, Spirit Lake mat of logs | Oregon pumice block + disc mechanism | add pumice disc (46.20N,122.18W, r ~10 km; N of crater) and gray-ash ground (use `pumice` recoloured grey: a second block `ash`); blown-down trees are vegetation (LANDFIRE barren) | lat/lon discs; LANDFIRE barren | P2 |
| Mount Mazama / Lassen / Medicine Lake pumice (Lassen Devastated Area, Pilot Butte) | pumice block | add discs | discs | P3 |
| Palouse loess soil (WA) | STATSGO loam; vanilla soil | no asset; rolling hills are a terrain/soil-fertility matter. Loess silt is pale tan: vanilla soil is dark brown: a "loess" soil retexture is possible but large-area P3 | STATSGO unit names ("Palouse") | P3 |
| Glacial till and outwash (Puget Sound lowland) | vanilla gravel-{rock}, soil, STATSGO gravel texture | acceptable; boulder-strewn till is `looseboulders` already in vanilla | STATSGO gravel | - |
| Channeled scabland bare basalt (eastern WA) | Oregon lava rule: bare rock on basalt | STATSGO "rock outcrop"/"scabland" names -> ROCK tex gives bare basalt. Acceptable; check coverage | STATSGO | P3 |
| Columbia basalt columns | vanilla basalt | no asset | terrain/lidar | - |
| Lava flows (Amboy, Lava Beds, Medicine Lake, Modoc, Cima, Pisgah, Newberry-like) | Lava rule + scoria + Oregon cinders | Lava() works for any basalt/andesite/rhyolite barren; check LANDFIRE barren-volcanic classes exist for CA; add cinder discs | LANDFIRE barren + SGMC | P2 |
| Hot springs / fumaroles | vanilla boilingwater, sulfur | stamp-able, small | list | P3 |
| Redwood forest floor / giant sequoia duff | vanilla forestfloor, soil | vegetation topic not rock | - | - |
| Badlands / clay hills (Zabriskie Point, Painted Hills OR) | claystone rock + red/blue rawclay | Oregon John Day -> claystone rule. For CA Furnace Creek formation (claystone, yellow-brown) use same rule. Fine | SGMC | P3 |

## 5. Priorities

P1 (large, visible, cheap): 
- Classifier fixes in geology.py: gneiss/orthogneiss -> granite; melange -> sandstone; arkose -> sandstone; dunite -> peridotite; evaporite -> keep loose but flag a playa mask. About 20,000 km2 of WA and CA currently falls to fill.
- Glacier/permanent snow ice from LANDFIRE or RGI to vanilla glacierice (Rainier, Baker, Olympus, Shasta, Adams).
- Salt crust / playa ground block (Death Valley, Mojave, Owens lake): single recoloured gravel-clone block; needs one new data class (playa flag from NHD FCode 36100 Playa or LANDFIRE barren/playa + STATSGO).

P2:
- Obsidian and cinder discs for CA (Medicine Lake, Mono-Inyo, Cinder Cone, Amboy); Mount St. Helens ash/pumice plain.
- Desert-varnish dark gravel for Mojave/Colorado deserts.
- Gold and white dune sand blocks.
- Tuff rock (vanilla `rock-tuff`) for ash-flow tuff vs chalk.

P3: tufa, hot-spring travertine/sulfur stamps, black sand beaches (vanilla sand-basalt), serpentinite tint, marble, loess soil, kelp wrack.

## 6. Notes on cost
- Single-block clones (pumice-style: gravel clone with a recoloured texture, one JSON, ~20 lines in make_volcanic.py) are the right unit: salt crust, ash, desert varnish gravel, gold/white sand. No loose-stone/cobble/brick family needed.
- Any new full rock must clone the whole `rock` family (raw rock with UnstableRock behaviour, cobblestone x(slab, stairs, mossy, lichen, cracked, fanned), stonebricks (aged, cracked, mossy, lichen, slab, stairs), polishedrock (slab, mossy, lichen), sand, gravel, crackedrock, drystone, looseboulders/loosestones/rubble items, wallcarving, tiles, quern, plus handbook groups and rockstrata/ore host lists) and sit in every ore generator's allowed-host list: 30+ JSONs and patches; not justified here.
- Oregon's volcanic blocks live in the Oregon content mod, not in the base mod. WA/CA volcanic ground need either another content mod or those assets moved into base `realworld:`; the code already falls back to vanilla gravel/scoria when the blocks are missing.

## 7. Sources
Numbers from the local SGMC cache (https://doi.org/10.5066/F7WH2N65). Geology facts below are from memory of published work and were not re-fetched in this session; treat as unverified:
- https://pubs.usgs.gov/publication/ds905 (SGMC, Horton et al. 2017)
- https://mrdata.usgs.gov/geology/state/ (state geologic map units)
- https://geologyscience.com/ and https://www.nps.gov/subjects/geology/ (park geology: Death Valley, Mono Lake, Lassen, Mount Rainier, Mount St. Helens)
- https://www.usgs.gov/volcanoes/mount-st-helens (pumice plain)
- https://www.glims.org/RGI/ (Randolph Glacier Inventory 7.0)
- https://www.landfire.gov/ (EVT Snow-Ice, Barren, playa classes)
- https://www.usgs.gov/national-hydrography (NHD FCode 36100 Playa)
