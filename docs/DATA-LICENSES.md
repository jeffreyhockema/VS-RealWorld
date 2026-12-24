# Data sources, licences and what they require

Every data source the baker uses, its licence, what that licence requires of us, and where we meet it. Check this list before publishing the mod or any baked data. Add a row whenever the baker gains a source.

## Sources

| Source | Used for | Licence | Requires |
|---|---|---|---|
| USGS 3DEP 1/3 arc-second DEM | `elev` layer (terrain) | Public domain (US Government work) | Nothing; credit is requested |
| NOAA NCEI U.S. Coastal Relief Model, Vols. 8 (Northwest Pacific) and 7 (Central Pacific), 2025 updates, 1 arc-second; built from NCEI's Continuously Updated DEMs (CUDEM) | Sea floor and the beds of tidal water (`elev` layer under the sea, estuaries and the surf zone) | Public domain (US Government work, NOAA) | Nothing; credit is requested (citation: NOAA National Centers for Environmental Information, U.S. Coastal Relief Model, https://doi.org/10.7289/V5H12ZXJ). Two whole-coast files (`crm_vol8_2025.nc` 1.36 GB, `crm_vol7_2025.nc` 0.77 GB) from NCEI's THREDDS file server; no location-specific queries. Named in `/rw credits` and modinfo.json. |
| NOAA NCEI U.S. Coastal Relief Model, Southern California version 2, 1 arc-second (NCEI has no 2025 Vol. 6; used south of 37° N, California bakes only; added 2026-12-08) | Sea floor and the beds of tidal water south of 37° N | Public domain (US Government work, NOAA) | Nothing; credit is requested (citation: National Geophysical Data Center, 2012, U.S. Coastal Relief Model - Southern California vers. 2, NOAA, https://doi.org/10.7289/V5V985ZM). One whole file (`crm_socal_1as_vers2.nc`, 2.2 GB) from NCEI's THREDDS file server; no location-specific queries. A California release's manifest names it (`tools/release/package_data.py`, from coverage.json `bathymetry.source`); `/rw credits` and modinfo.json name the Coastal Relief Model as a whole. |
| USGS NHDPlus High Resolution | Streams, rivers, lakes, estuaries (`water-lines.rwl`, `wsurf`); NHDPoint/NHDLine/NHDArea waterfalls and rapids (`water-points.rwp`) | Public domain | Nothing; credit is requested |
| USGS WBD (Watershed Boundary Dataset) service | Finding which NHD basins to download (not stored) | Public domain | Nothing |
| USGS / USFS LANDFIRE (EVT LF2025, BpS LF2020, EVH LF2025) | Vegetation classes (`.rwv` cells) | Public domain (US Government work) | Nothing; credit is requested (named in `/rw credits` when the world has a vegetation map, and in modinfo.json) |
| National Park Service and USDA Forest Service, Pacific Southwest Region: Giant Sequoia Groves 2024 (`PWR_Sequoia_Groves_2024`, NPS DataStore reference 2310715; the whole layer, 92 groves and 4 single trees, as GeoJSON, no location-specific queries; added 2026-12-11) | The `ca_giant_sequoia_grove` class inside the grove outlines (`.rwv` cells, `tools/baker/vegetation-overlays.json`) | Public domain (US Government work) | Nothing; credit is requested. Named in each `.rwv` header's `sources`. To do: `/rw credits` and the release README. |
| Little, E.L., Jr., Atlas of United States Trees (USGS; digitized range maps, the whole shapefiles for *Yucca brevifolia* and *Washingtonia filifera*, from the GitHub mirror wpetry/USTreeAtlas because the USGS host is gone; added 2026-12-11) | The `ca_joshua_tree_woodland` and `ca_fan_palm_oasis` classes inside the ranges (`.rwv` cells) | Public domain (US Government work) | Nothing; credit is requested. Named in each `.rwv` header's `sources`. |
| PRISM Group, Oregon State University (1991-2020 30-year normals: 800 m annual mean temperature and precipitation, 4 km monthly) | Climate (`.rwk` cells): temperature, rain and the seasons' swing in Real World worlds | PRISM terms of use (prism.oregonstate.edu/terms, read 2026-12-05): data "may be freely reproduced and distributed"; the group keeps ownership; provided as is. Not public domain. | Any description of its use must state, clearly and prominently, the group's name, its URL and the date the data was accessed: "PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 5 Dec 2026". The baker writes this line into each `.rwk` header and coverage.json (`climate.citation`; the date is when the cache was filled, `prism/accessed.json`). Met in `/rw credits` (when the world has climate data), `/rw climate` and the modinfo.json description (done 2026-12-05). Only whole-CONUS normals files are downloaded; no location-specific queries. |
| USFWS National Wetlands Inventory | Ponds (`wsurf`), confirming derived creeks (`water-lines.rwl` flag 4) | Public domain | Nothing; credit is requested |
| ESA WorldCover 10 m 2021 v200 (from Sentinel-1 and Sentinel-2) | The coastal surface (`.rws` cells): open beach and dune sand, bare coastal rock (added 2026-12-07) | **CC BY 4.0** | Attribution wherever the derived data goes: "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium", the licence, and that it was changed. In each `.rws` header and coverage.json (`surface.attribution`), `CREDITS-surface.txt` in a data release, and `/rw credits` when the world has a surface map. Whole 3 x 3 degree tiles from the project's public S3 bucket, only those the coast touches; no location-specific queries. |
| USGS Digital Data Series 72, Crater Lake bathymetry (Gardner and Dartnell 2001, DOI 10.3133/ds72; the whole-dataset grid `bathy.tgz`, 36 MB, 2 m, from pubs.usgs.gov, no location-specific queries; added 2026-12-07) | Crater Lake's bed (`elev` layer under the lake's `wsurf`, `tools/baker/lakebed.py`; other lakes go in `lake-bathymetry.json`) | Public domain (US Government work) | Nothing; credit is requested: "U.S. Geological Survey, Gardner, J.V., and Dartnell, P., 2001, Crater Lake bathymetry, DDS-72". In each changed cell's `sources` and coverage.json `lakeBathymetry`; `/rw credits` prints it from there. |
| English Wikipedia (each article's primary coordinates, fetched 2026-12-05) | The place lists `assets/realworld/config/places/<state>.json` (Real World; Oregon fetched 2026-12-05, Washington 2026-12-08, California later, the California coordinates written from memory and spot-checked; Nevada 2026-12-20 and Idaho 2026-12-24, mostly from USGS GNIS, the rest from Wikipedia): 555 well-known public towns and landmarks for the coordinate box and the cheat menu's teleport tab | Names and coordinates are facts, not copyrightable; no Wikipedia text is copied (its text is CC BY-SA 4.0) | Nothing; each entry names its article in a `source` field |
| OpenStreetMap (Geofabrik extracts) | Roads and railways (`roads.rwr`), building footprints (`buildings.rwb`), what the buildings were (`<state>.rwu`, in the mod itself; added 2026-12-20) | **ODbL 1.0** | See below |
| Microsoft US Building Footprints (github.com/microsoft/USBuildingFootprints; the whole-state `Oregon.geojson.zip` from the README's links, no location-specific queries) | Building footprints where OpenStreetMap has none (`buildings.rwb`, flag 8; added 2026-12-05) | **ODbL 1.0** (© Microsoft) | The same duties as OSM's, below: attribution "© Microsoft (US Building Footprints)" beside OSM's, share-alike for `buildings.rwb`, the method available. Microsoft's names and logos are not used. |
| USGS State Geologic Map Compilation (SGMC) ver. 1.1 (Horton, San Juan and Stoeser 2017, https://doi.org/10.5066/F7WH2N65; the one national geodatabase `USGS_SGMC_Geodatabase.zip`, 436 MB, from ScienceBase; no location-specific queries; added 2026-12-08) | Surface rock (`.rwg` cells, `tools/baker/geology.py`) | US Government work (USGS), no copyright in the US. The metadata's use constraints (read 2026-12-08): "Any user who modifies the data is obligated to describe the types of modifications they perform. … Acknowledgment of the U.S. Geological Survey would be appreciated in products derived from these data. User specifically agrees not to misrepresent the data, nor to imply that changes made were approved or endorsed by the U.S. Geological Survey." | Describe the changes and do not imply endorsement: each `.rwg` header and coverage.json (`geology.attribution`) say "Geology: U.S. Geological Survey, State Geologic Map Compilation (Horton et al. 2017), rasterized and classified to game rock by Real World; not endorsed by the USGS", and FORMAT.md "Geology" describes the method. Since 2026-12-15 SGMC is used outside Oregon and wherever OGDC-7 has no polygon (see the OGDC-7 row); `/rw credits` and the moddb description name it. |
| DOGAMI Oregon Geologic Data Compilation, release 7 (OGDC-7; Franczyk, Madin, Duda and McClaughry 2020, Oregon Department of Geology and Mineral Industries digital data, https://www.oregongeology.org/; the statewide geodatabase `OGDC7.gdb`, zip cached by hand in `baker-cache/geology/ogdc7/`; no location-specific queries; added 2026-12-15) | Surface rock inside Oregon (`.rwg` cells, `tools/baker/geology.py`, version 1.2; finer than SGMC, so Smith Rock's tuff, Marys Peak's intrusion and Painted Hills' John Day beds are their own units) | No licence is published with it: the metadata has use constraints (informational only, not for legal, engineering or surveying purposes) and a liability disclaimer (no warranty by DOGAMI on the data on any other system). **Decision (the user, 2026-12-15): OGDC-7 may be used and derived data redistributed; the obligation is to credit DOGAMI.** This replaces the earlier "not used, it has no licence" note. | Credit DOGAMI and do not imply endorsement or any warranty: each `.rwg` header and coverage.json (`geology.attribution`) name "Oregon Department of Geology and Mineral Industries (DOGAMI), Oregon Geologic Data Compilation release 7 (OGDC-7; Franczyk, Madin, Duda and McClaughry 2020)" and "not endorsed by DOGAMI or the USGS"; `/rw credits` and the moddb description credit it; FORMAT.md "Geology" describes the method. The derived rasters are one game rock per sample, not the map (the disclaimer on use for legal or engineering purposes stands: say so if the data is ever described as a geologic map). |
| USGS / USFS MTBS (Monitoring Trends in Burn Severity) thematic burn severity mosaics 1984–1998 (15 whole-CONUS yearly zips `mtbs_CONUS_<year>.zip`, ver. 9.0, from the USGS ScienceBase data release, DOI 10.5066/P9NETC0T, items found by their fixed ids; and the burned area boundaries `mtbs_perims_DD.zip`, ver. 12.0, DOI 10.5066/P9IED7RZ, one whole file, used only to leave out "Prescribed Fire" perimeters; no location-specific queries; sciencebase.gov's robots.txt allows it; added 2026-12-15) | The 1984–1998 real burns of the fire mosaic (`.rwf` cells, `tools/baker/fire.py`, fireVersion 1.1) | Public domain (US Government works) | Nothing; credit is requested: "U.S. Geological Survey, USDA Forest Service, and Nelson, K., 2021, Monitoring Trends in Burn Severity Thematic Burn Severity Mosaic (ver. 10.0, October 2024): U.S. Geological Survey data release, https://doi.org/10.5066/P9NETC0T". In each `.rwf` header (`sources`, `attribution`). |
| USGS / USFS LANDFIRE Annual Disturbance 1999–2025 (27 whole-CONUS yearly zips from landfire.gov; fire pixels carry MTBS burn severity, Monitoring Trends in Burn Severity, USGS/USFS, or RAVG/BARC where MTBS has none), and the fire-regime attributes of LANDFIRE BpS LF2020 | The fire mosaic (`.rwf` cells, `tools/baker/fire.py`; added 2026-12-08) | Public domain (US Government works) | Nothing; credit is requested. In each `.rwf` header (`attribution`). Named in `/rw credits` when the world has the layer; to do: the release README. |
| USDA NRCS U.S. General Soil Map (STATSGO2; the whole published state zips `wss_gsmsoil_{OR,WA,ID,NV,CA,AZ,UT}` of 2016-10-13, no location-specific queries; added 2026-12-08) | Soil texture and fertility (`.rwo` cells, `tools/baker/soil.py`) | Public domain (US Government work) | Nothing; credit is requested ("Soil Survey Staff, Natural Resources Conservation Service, United States Department of Agriculture. U.S. General Soil Map (STATSGO2)"). In each `.rwo` header (`attribution`). Named in `/rw credits` when the world has the layer; to do: the release README. |
| USGS 3DEP 1 m DEM projects, and NOAA Digital Coast copies of lidar DEMs (USACE/JALBTCX, Oregon Lidar Consortium, West Coast El Nino 2016, USFS, Oregon DOT, ODF/DOGAMI 2022) | Terrain detail the 10 m grid rounds away: height offsets in the `.rwd` cells (`dz` layer; `tools/baker/detail.py`, `source_lidar.py`; added 2026-12-07) | Public domain (US Government works) for USGS and some NOAA copies; no licence text for others. See below | Credit requested per dataset (USGS 3DEP; JALBTCX; DOGAMI / Oregon Lidar Consortium). See "Lidar detail layer" below |

## Sound recordings (Real World: Flora & Fauna)

The pack's bird voices (CC0, public domain, CC BY, CC BY-SA, from Wikimedia Commons, xeno-canto and iNaturalist observations), the rattlesnake rattle (US Fish and Wildlife Service, public domain) and the humpback and orca calls (US National Park Service hydrophone recordings, public domain) are credited file by file in `realworldassets/CREDITS-BIRD-SOUNDS.md`, `CREDITS-SQUAMATE-SOUNDS.md` and `CREDITS-WHALE-SOUNDS.md`, which ship in the mod's zip. Clips cut from CC BY-SA recordings stay CC BY-SA 4.0; the CC BY ones keep their attribution. Reference photos used to check asset looks are not distributed.

## Photographs on the mod pages

The photo pair on the Real World page (docs/moddb/img/pair-haystack.jpg) shows a photograph from Wikimedia Commons beside our own screenshot. It is cropped, credited and linked under the picture, and the joined picture keeps the photograph's licence. It is not in either mod.

| File | Photograph | Author | Licence |
|---|---|---|---|
| `pair-haystack.jpg` | https://commons.wikimedia.org/wiki/File:Cannon_Beach_October_2019_003.jpg | King of Hearts | CC BY-SA 4.0 |

The coverage map (docs/moddb/img/map.jpg) is drawn from the baked elevation (USGS 3DEP) and the US Census Bureau state outlines, both public domain.

## Place names for the location box (USGS GNIS)

| Source | Used for | Licence | Requires |
|---|---|---|---|
| USGS Geographic Names Information System (GNIS), Domestic Names; the four whole-state text files `DomesticNames_{OR,WA,CA,NV,ID}_Text.zip` from prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/, no location-specific queries; added 2026-12-11 | The compact name index `assets/realworld/config/names/gnis-names.tsv` (`tools/places/build_gnis_index.py`): about 77,100 names of towns, summits, lakes, reservoirs, falls, bays, capes, islands, beaches, valleys, ridges and similar features in Oregon, Washington, California, Nevada and Idaho, so a place name typed in the world form is found offline | Public domain (US Government work) | Nothing; the source is named in the index file's header and in the mod's credits |

The US Census Bureau's address geocoder (geocoding.geo.census.gov) is not a data source of the mod: it is called only when a player turns on "Street address lookup" and types an address, once at the world's first start; see docs/PLAN.md "World creation".

## OpenStreetMap and Microsoft footprints (ODbL 1.0): obligations

`buildings.rwb` also holds Microsoft US Building Footprints (ODbL 1.0) where OSM has no building; every duty below for `buildings.rwb` applies to both sources, and its attribution line names both: "© OpenStreetMap contributors; © Microsoft (US Building Footprints)". `roads.rwr` and `buildings.rwb` are built from OpenStreetMap, so each is a *Derivative Database* under the Open Database Licence. Worlds, screenshots and maps made with it are *Produced Works*.

| Obligation | What it means for Real World | Where it is met | Status |
|---|---|---|---|
| Attribution on the database | Any copy of `roads.rwr` or `buildings.rwb` (or their per-cell `<cell>.rwr` / `<cell>.rwb`) we publish carries "© OpenStreetMap contributors, ODbL 1.0" | The RWR1/RWB1 file header (`licence`, `attribution` fields; the per-cell files carry the whole file's header) and a `LICENSE-roads.txt` / `LICENSE-buildings.txt` in the data release, both beside the archives and inside every cell archive that holds such a file | Header: done in the baker. Release files: done in `tools/release/package_data.py` (2026-12-06); published with the releases (2026-12-16) |
| Share-alike | A published `roads.rwr` or `buildings.rwb` is itself licensed ODbL 1.0 | Same as above: the `LICENSE-*.txt` files state the ODbL 1.0 (and the DbCL 1.0 for the contents) with links | Done in the release files (2026-12-06); published 2026-12-16 |
| Keep it separate | Only the roads and buildings files are ODbL (two separate derivative databases). The terrain and water cells are not, as long as roads stay in their own file | Roads and buildings are never merged into the `.rwc` cells or into each other (FORMAT.md) | Done (design rule) |
| Attribution on Produced Works | Players see the credit wherever roads appear | Mod description (modinfo.json), the "Roads" and "Railways" world-setting tooltips, and `/rw credits` in game (it names OSM and the ODbL whenever the world has roads or railways on) | Tooltips and `/rw credits`: done (2026-12-04). modinfo description: done (2026-12-05) |
| Attribution on Produced Works (buildings) | Players see the credit wherever buildings (ruins) appear | Ruins setting tooltip and `/rw credits` (it names OSM and the ODbL whenever Ruins is on, and Microsoft when the buildings file holds its footprints), modinfo.json | OSM done (2026-12-04); Microsoft done (2026-12-05) |
| Offer the database or the method (ODbL 4.6) | Anyone who publicly uses a Produced Work must also make the derivative database, or the means to make it, available | The baker (tools/baker) is in the published repository and rebuilds `roads.rwr` and `buildings.rwb` from the Geofabrik extract; plus the published files themselves | Done: the data is published (2026-12-16) and the baker's source is public (2026-12-17) |
| The building uses (`assets/realworld/config/uses/<state>.rwu`) | A third derivative database, and the only one inside the mod's zip: ODbL 1.0, not the mod's own licences | `licence.txt` beside the files (attribution, ODbL and DbCL links, separate from the mod's licences); the `licence` and `attribution` header fields; `/rw credits` as for the ruins; the method is `tools/baker/uses.py` | Done (2026-12-20); goes out with the next release |
| No bulk use of OSM's own servers | Use extracts, not Overpass or tile servers, in the baker | The baker downloads Geofabrik's state extract only | Done |

## Lidar detail layer (`<cell>.rwd`): sources and obligations

The detail step (`tools/baker/detail.py`, FORMAT.md "Detail") reads whole lidar DEM tiles from public buckets (`tools/baker/source_lidar.py`) and keeps one derived thing: the height offset from the 10 m terrain (`dz`), resampled to a 1/9 arc-second grid. Two kinds of source:

- **USGS 3DEP 1 m DEM projects**: public domain (US Government work). Nothing required; credit requested: "U.S. Geological Survey, 3D Elevation Program".
- **NOAA Office for Coastal Management (Digital Coast) copies of lidar DEMs**: the metadata gives "Access Constraints: None" and no licence file. Listed separately:
  - **2016 West Coast El Nino survey (USGS/NOAA)**: public domain (produced for the USGS). No explicit licence text; credit the USGS and the NOAA citation.
  - **USACE / JALBTCX topobathy sets**: no restriction stated. Acknowledge JALBTCX; the 2020 NCMP metadata says "acknowledgement ... would be appreciated".
  - **Oregon Lidar Consortium sets (`OLC_*`, collected for DOGAMI)**: no explicit licence text in the older sets. The data.gov record says DOGAMI lidar is public domain and asks for credit. Credit DOGAMI and the Oregon Lidar Consortium. Residual risk is low but not zero.
  - **Other NOAA copies** (USFS, Oregon DOT, ODF / DOGAMI 2022): the 2022 ODF / DOGAMI sets state "U.S. Government has waived all copyright"; the rest have no explicit text.

| Dataset (`plan.json`) | Year | Licence | Credit |
|---|---|---|---|
| `OR_SouthEast_D22` | c. 2022-24 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_NorthEastGaps_D24` | c. 2022-24 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_UmatillaUnionMorrow_2021_D21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_UmatillaWallowaWhitman_B22` | c. 2022-24 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_WesternWildfires_A22` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_UpperJohnDay_2020_A20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_SouthCoast_2019_A19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_2023OLC_BLM_Fires_C25` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_Malheur_A22` | c. 2022-24 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_NRCSUSGS_2019_D19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_SouthwestCentralSycan_2021_B21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `OR_DOGAMI_OLC_2017_A17` | 2017 | Public domain (US Government) | Requested: USGS 3DEP; DOGAMI (the project's owner) |
| `Wallowa_Coos_Umpqua_Rogue_Lidar` | not stated | Public domain (US Government) | Requested: USGS 3DEP |
| `West_Coast_El_Nino_DEM_2016_6260` | 2016 | Public domain (USGS-produced; no explicit text) | Requested: USGS; NOAA OCM citation |
| `USACE_OR_DEM_2020_10117` | 2020 | No restriction (JALBTCX acknowledgement stated) | Acknowledge JALBTCX |
| `USACE_OR_Topobathy_DEM_2014_6282` | 2014 | No restriction stated | Acknowledge JALBTCX (requested) |
| `USACE_OR_Coos_Topobathy_DEM_2014_8498` | 2014 | No restriction stated | Acknowledge JALBTCX (requested) |
| `USACE_OR_WA_DEM_2010_9443` | 2010 | No restriction stated | Acknowledge JALBTCX (requested) |
| `USACE_Columbia_River_DEM_2010_8562` | 2010 | No restriction stated | Acknowledge JALBTCX (requested) |
| `USACE_Tillamook_OR_DEM_2015_9282` | 2015 | No restriction stated | Acknowledge JALBTCX (requested) |
| `OLC_Central_Coast_2012_6326` | 2012 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_Deschutes_DEM_2009-2011_7382` | 2009-11 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_HoodtoCoast_2009_8876` | 2007-09 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_South_Slough_NERR_DEM_2005_9177` | 2005 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_Wallowa_2015_8786` | 2015 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_clackamol_2013_6312` | 2013 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_lanecnty_2015_8870` | 2013-15 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_metro_2014_6378` | 2014 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_wasco_6342` | 2015 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium |
| `OLC_rogue_river_2012_6370` | 2012 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium (from v2) |
| `ODF_northwest_2015_7381` | 2015 | Public domain per data.gov; no explicit text | Requested: DOGAMI / Oregon Lidar Consortium (from v2) |
| `FEMA_Malheur_2016_8940` | 2016 | Public domain (US Government; NOAA: "Access Constraints: None") | None stated; name the source (FEMA, via NOAA Digital Coast) (from v2) |
| `OR_OLC_ODF_Prv_Frst_Acc_DEM_2022_14018` | 2022-23 | Public domain ("U.S. Government has waived all copyright") | Requested: DOGAMI / ODF (acknowledgement appreciated) |
| `OR_Priv_Forest_Acc_DEM_2022_13985` | 2022 | Public domain ("U.S. Government has waived all copyright") | Requested: DOGAMI / ODF (acknowledgement appreciated) |
| `USFS_Oregon_Forests_2020_9817` | 2020 | No explicit text (NOAA: "Access Constraints: None") | None stated; name the source (USFS) |
| `USFS_DiamondLakeOR_2017_9832` | 2017 | No explicit text (NOAA: "Access Constraints: None") | None stated; name the source (USFS) |
| `USFS_WAWMNE_2020_9756` | 2020 | No explicit text (NOAA: "Access Constraints: None") | None stated; name the source (USFS) |
| `OR_Blue_Pool_DEM_2020_9308` | 2020 | No explicit text (NOAA: "Access Constraints: None") | None stated; name the source (Oregon DOT) |

### Washington (the same step run on the Washington bake; `lidar_index.py --state Washington`, `source_lidar.py --state Washington`)

Same two kinds of source as above, plus Washington Geological Survey (WGS) lidar, which reaches the project as NOAA Digital Coast copies (`WA_*` DEM sets that Washington DNR, the Puget Sound LiDAR Consortium (PSLC), the Lummi Nation or the Department of Ecology contracted).

**Licence basis for the WGS / Washington Lidar Portal data.** WGS's "Disclaimers and Citation Guidelines" page (https://dnr.wa.gov/washington-geological-survey/publications-and-data/disclaimers-and-citation-guidelines) says WGS materials are free to use, commercially or not, including modifying them, as long as they are cited, and it gives this citation form for Lidar Portal datasets: *Washington Geological Survey, <publication year>, <project name with year flown> [lidar data]: originally contracted by <agency>. [accessed <date>, at https://lidarportal.dnr.wa.gov]*. The user cleared the use of this data on that basis. The page does not mention PSLC or partner-contracted sets separately; they are treated as covered by it and are cited with "originally contracted by <agency>". This reading, not an explicit licence statement for each set, is the basis. The NOAA copies themselves carry only "Access Constraints: None" and a no-warranty text. The baker writes the citation into each dataset's `citation` field (the `credits` entry of `tools/baker/detail-states.json`; the publication year is the collection year, the access date is 2026-12-08), so it reaches the release manifest and README.txt. The detail layer keeps only derived height offsets, never the tiles.

**Downloaded from the Lidar Portal by hand (2026-12-15).** The portal's robots.txt disallows `/download` for automated clients, so these were downloaded in the user's browser as custom downloads (the list of download links is kept with the development notes), kept in `<cache>/lidar/wa-dnr/`, and listed in `<cache>/lidar/sources-washington-dnr.json` (after the NOAA and USGS tiles, so they only fill gaps). Heights are US survey feet (`zScale` 0.3048006). Each is cited in the WGS form: *Washington Geological Survey, {year}, {project} [lidar data] [accessed 2026-12-15, at https://lidarportal.dnr.wa.gov]*: Pierce County 2026, Rainier Wali 2022, Rainier 2007 (Mount Rainier); Olympics Wali 2022, Olympics South OPSW 2019, Olympic Park 2014 (Olympus, Anderson, Deception, Mystery, Constance); WA Coast El Nino 2016 and Coast USACE 2010 (Cape Flattery). Mount Adams: neither candidate (East Cascades South 2020, Lewis East St. Helens 2020) returned a download for the summit box.

Left out on purpose: `OLC_*` sets, the CoNED, NCEI and SLR model products (interpolated or modelled, not lidar-native), and `WA_EasternCascades_2019_B19` (all its tiles sit about 1.9 m off the 10 m DEM, a datum error). A USGS 3DEP project that DNR or the PSLC collected (for example `WA_FEMAHQ_2018_D18`, `WA_KingCounty_2021_B21`) is public domain as USGS publishes it.

| Dataset (`plan-washington.json`) | Year | Licence | Credit |
|---|---|---|---|
| `Elwha_River_LiDAR_2014` | 2014 | Public domain (US Government) | Requested: USGS 3DEP |
| `Glacier_Peak_WA_QL1_LiDAR` | c. 2016 | Public domain (US Government) | Requested: USGS 3DEP |
| `NGS_PugetSound_Topobathy_2025_15773` | 2025 | No explicit text (NOAA: "Access Constraints: None"); NOAA data | Requested: NOAA |
| `NOAA_PadillaBay_WA_2019_9037` | 2019 | No explicit text (NOAA: "Access Constraints: None"); NOAA data | Requested: NOAA |
| `OR_UmatillaWallowaWhitman_B22` | c. 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `USACE_Columbia_River_DEM_2010_8562` | 2010 | No restriction stated (NOAA: "Access Constraints: None") | Acknowledge JALBTCX (requested) |
| `USACE_OR_WA_DEM_2010_9443` | 2010 | No restriction stated (NOAA: "Access Constraints: None") | Acknowledge JALBTCX (requested) |
| `USACE_WA_DEM_2020_10116` | 2020 | No restriction stated (NOAA: "Access Constraints: None") | Acknowledge JALBTCX (requested) |
| `USACE_WA_DEM_2021_10115` | 2021 | No restriction stated (NOAA: "Access Constraints: None") | Acknowledge JALBTCX (requested) |
| `USACE_WA_Topobathy_DEM_2014_6281` | 2014 | No restriction stated (NOAA: "Access Constraints: None") | Acknowledge JALBTCX (requested) |
| `USFS_ColvilleEast_2016_9835` | 2016 | No explicit text (NOAA: "Access Constraints: None"); US Forest Service data | None stated; name the source (USFS) |
| `USFS_GiffordPinchot_2017_9807` | 2017 | No explicit text (NOAA: "Access Constraints: None"); US Forest Service data | None stated; name the source (USFS) |
| `USFS_Oregon_Forests_2020_9817` | 2020 | No explicit text (NOAA: "Access Constraints: None"); US Forest Service data | None stated; name the source (USFS) |
| `WA_3_County_Lidar_2017_B17` | 2017 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_6County_A24` | c. 2024 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_Asotin_DEM_2023_14584` | 2023 | WGS terms: free to use and modify, cite | Required: WGS citation form (below), originally contracted by Washington Department of Natural Resources |
| `WA_CentralWildfire_D22` | c. 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_Chelan_DEM_2018_9507` | 2018 | WGS terms: free to use and modify, cite | Required: WGS citation form (below), originally contracted by Washington Department of Natural Resources |
| `WA_ColumbiaValley_2018_D19` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_Entiat_DEM_2017_9576` | 2017 | No explicit text (NOAA: "Access Constraints: None"); US Forest Service data | None stated; name the source (USFS) |
| `WA_FEMAHQ_2018_D18` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_Hood_Canal_DEM_2015_9511` | 2015 | WGS terms: free to use and modify, cite | Required: WGS citation form (below), originally contracted by Washington Department of Natural Resources |
| `WA_KingCounty_2021_B21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_Mount_Adams_LiDAR_2016_D16` | 2016 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_MtBaker_2015` | 2015 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_Nooksack_DEM_2022_9574` | 2022 | WGS terms: free to use and modify, cite | Required: WGS citation form (below), originally contracted by Washington Department of Natural Resources |
| `WA_NorthCentral_2021_B21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_NorthEast_B22` | c. 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_Olym_For_DEM_2017_9512` | 2017 | No explicit text (NOAA: "Access Constraints: None"); US Forest Service data | None stated; name the source (USFS) |
| `WA_Pasco_2020_D20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_PierceCounty_2020_A20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_SanJuan_DEM_2019_9496` | 2019 | WGS terms: free to use and modify, cite | Required: WGS citation form (below), originally contracted by Washington Department of Natural Resources |
| `WA_Yak_Basin_North_DEM_2018_9556` | 2018 | WGS terms: free to use and modify, cite | Required: WGS citation form (below), originally contracted by Washington Department of Natural Resources (from v2) |
| `WA_Tieton_DEM_2018_9489` | 2018 | No explicit text (NOAA: "Access Constraints: None"); US Forest Service data | None stated; name the source (USFS) |
| `WA_Western_WA_DEM_2016_8481` | 2016 | No explicit text (NOAA: "Access Constraints: None"); USGS-produced | Requested: USGS; NOAA OCM citation |
| `WA_Western_WA_QL1_LiDAR_2016_B16` | 2016 | Public domain (US Government) | Requested: USGS 3DEP |
| `Washington_PugetSound_DEM_2014_5119` | 2014 | No explicit text (NOAA: "Access Constraints: None"); USGS-produced | Requested: USGS; NOAA OCM citation |
| `West_Coast_El_Nino_DEM_2016_6260` | 2016 | Public domain (USGS-produced; no explicit text) | Requested: USGS; NOAA OCM citation |

Years are the collection years in the NOAA metadata or the year in the project name. `c.` marks USGS projects whose name carries only a funding code (D22, B22, A22, D24); their years come from the FESM project footprints and are approximate. Per-tile dates are in each project's metadata.

**What the release must do.** Carry the credits. The release manifest lists every dataset in coverage.json's `detail.datasets` (name, citation, licence), which the baker fills from each source's `citation` and `licence` fields. A dataset with no citation or licence gets no credit line, so its source entry must carry both before any world that uses it is published. Each detail dataset must also be named in the release README.txt.

**What is redistributed.** Only the derived height offsets (`dz`) in `<cell>.rwd`, resampled to a 1/9 arc-second grid. The lidar tiles themselves are not redistributed.

### California (`lidar_index.py --state California`, `source_lidar.py --state California`; release `data-us-ca-v2`, the first California release with a detail layer)

USGS 3DEP 1 m projects cover nearly the whole state (public domain, credit USGS 3DEP as requested). This includes the Los Angeles County, San Bernardino County and San Diego sets, which come through 3DEP. On the coast the federal shoreline sets come first, as NOAA Digital Coast copies: the USGS 2016 El Nino survey and USACE / JALBTCX NCMP sets (public domain; NOAA gives "Access Constraints: None"; acknowledgement of JALBTCX requested). One more NOAA copy is used, `CA_Morro_Bay_DEM_2022_9630`.

Left out on purpose (`tools/baker/detail-states.json`): county, city and state agency sets with no clear public licence (3DEP covers the same ground), the CoNED compilations, IfSAR, multibeam, the San Francisco Bay-Delta 2025 set, and the Oregon and Klamath sets on the border.

| Dataset (`sources-california.json`) | Year | Licence | Credit |
|---|---|---|---|
| `AZ_LowerColoradoRiver_2018_B18` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_2025LosAngelesPostWildfire_C25` | 2025 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_AZ_FEMA_R9_Lidar_2017_D18` | 2017 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_AlamedaCounty_2021_B21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_CaliforniaGaps_B23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_CarrHirzDeltaFires_2019_B19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_ContraCosta_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_FEMALevee_D23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_FEMAR9PanocheSanLuis_2019_D20` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_FEMAR9Southeast_D24` | 2024 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_FEMA_R9_Lidar_2016_D17` | 2016 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_LassenNP_LowerBearCreekHUC10_2020_D20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_LosAngeles_B23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_Montecito_Debris_2018_D18` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_Morro_Bay_DEM_2022_9630` | 2022 | Public domain (US Government work) | Requested: NOAA Office for Coastal Management (Digital Coast) |
| `CA_MountainPass_2019_D19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_NorthCoastRanges_B23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_NorthernCA_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SE_Fault_Zone_Lidar_2017_D17` | 2017 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SaltonSea_EarthMRI_2021_D21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SanBernardino_EarthMRI_2021_D21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SanDiegoCo_D24` | 2024 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SanFrancisco_B23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SantaClaraCounty_2020_A20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SantaCruzCounty_2020_A20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SierraNevada_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SoCAL_Wildfires_2018_D18` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SolanoCounty_A23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SouthernSierra_2020_B20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_UpperSouthAmerican_Eldorado_2019_B19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_YosemiteNP_2019_D19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_Yurok_T23` | 2025 | Public domain (US Government) | Requested: USGS 3DEP |
| `Los_Angeles_County_Lidar` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_Reno_Carson_Urban_Lidar_2017_B17` | 2017 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_WestCentral_EarthMRI_2020_D20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `San_Bernadino_County_Flood_Control_Lidar` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `San_Diego_CA_2014_LiDAR` | 2014 | Public domain (US Government) | Requested: USGS 3DEP |
| `USACE_CA_DEM_2009_9488` | 2009 | Public domain (US Government work; acknowledgement of JALBTCX requested) | Acknowledge JALBTCX (requested); via NOAA Digital Coast |
| `USACE_CA_DEM_2010_9438` | 2010 | Public domain (US Government work; acknowledgement of JALBTCX requested) | Acknowledge JALBTCX (requested); via NOAA Digital Coast |
| `USACE_CA_DEM_2011_9432` | 2011 | Public domain (US Government work; acknowledgement of JALBTCX requested) | Acknowledge JALBTCX (requested); via NOAA Digital Coast |
| `USACE_CA_Topobathy_DEM_2015_8482` | 2015 | Public domain (US Government work; acknowledgement of JALBTCX requested) | Acknowledge JALBTCX (requested); via NOAA Digital Coast |
| `USACE_California_Topobathy_DEM_2014_5189` | 2014 | Public domain (US Government work; acknowledgement of JALBTCX requested) | Acknowledge JALBTCX (requested); via NOAA Digital Coast |
| `West_Coast_El_Nino_DEM_2016_6260` | 2016 | Public domain (US Government work) | Requested: USGS; via NOAA Digital Coast |

### Nevada (`lidar_index.py --state Nevada`, `source_lidar.py --state Nevada`; release `data-us-nv-v1`)

USGS 3DEP 1 m projects only: public domain (US Government work), credit USGS 3DEP as requested. No NOAA or state copy is used.

| Dataset (`sources-nevada.json`) | Year | Licence | Credit |
|---|---|---|---|
| `AZ_CentralCoconino_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `AZ_LowerColoradoRiver_2018_B18` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_MountainPass_2019_D19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `CA_SierraNevada_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_ClarkCounty_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_EastCentral_2021_D21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_Humboldt_2021_D21` | 2021 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_Las_Vegas_Region_2016_A16` | 2016 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_NorthWestElko_2020_D20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_NyeNE_D23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_Southern_D23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_USFSR4_D23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_UpperHumboldt_2016_C17` | 2016 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_WestCentral_EarthMRI_2020_D20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |

### Idaho (`lidar_index.py --state Idaho`, `source_lidar.py --state Idaho --fill-gaps`; release `data-us-id-v1`)

USGS 3DEP 1 m projects only, as in Nevada: public domain (US Government work), credit USGS 3DEP as requested. No NOAA or state copy is used. The release reaches 15 km past the state line, so some projects are named for Montana, Nevada or Washington.

Left out on purpose: the NOAA copies (`tools/baker/detail-states.json`: Oregon Lidar Consortium, Washington, USFS and FEMA sets, which have credit or licence terms of their own, and 3DEP covers the same ground), the SLR, NCEI and CoNED model products, and `ID_FEMAHQ_2018` and `ID_Nez_Perce_2016` (their tiles sit off the 10 m DEM, a datum error).

| Dataset (`sources-idaho.json`) | Year | Licence | Credit |
|---|---|---|---|
| `ID_2023BlaineCaribou_C25` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_AdamsCounty_2019_B19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_Franklin_Bear_Lidar_2017_D17` | 2017 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_NorthCentral_D22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_NorthForkPayette_2020_B20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_NorthernID_2019_D19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_Payette_NF_QL1_Lidar_2017_D17` | 2017 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_SouthernGaps_D23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `ID_SouthernID_2018_D19` | 2018 | Public domain (US Government) | Requested: USGS 3DEP |
| `MT_Lincoln_D24` | 2024 | Public domain (US Government) | Requested: USGS 3DEP |
| `MT_RavalliGraniteCusterPowder_2019_B19` | 2019 | Public domain (US Government) | Requested: USGS 3DEP |
| `MT_Statewide_Phase2_2020_B20` | 2020 | Public domain (US Government) | Requested: USGS 3DEP |
| `MT_Statewide_Phase4_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |
| `NV_USFSR4_D23` | 2023 | Public domain (US Government) | Requested: USGS 3DEP |
| `WA_NorthEast_B22` | 2022 | Public domain (US Government) | Requested: USGS 3DEP |

## What ships with a data release

`tools/release/package_data.py` (docs/FORMAT.md "Data release") writes, beside the cell archives:

- `manifest.json`: per dataset its name, the layers it feeds, its licence and the credit or citation it needs (the PRISM line is copied from the bake's coverage.json `climate.citation`, so its access date is the bake's).
- `LICENSE-roads.txt` and `LICENSE-buildings.txt`: the ODbL 1.0 statement and link, the DbCL 1.0 for the contents, the attribution line from the file header (OSM, and Microsoft for buildings), the extract the files were made from, and where the method lives (the baker).
- `CREDITS-climate.txt`: the PRISM citation (name, URL, access date) and a summary of its terms.
- `CREDITS-surface.txt`: the ESA WorldCover attribution, the CC BY 4.0 licence and what was changed.
- `README.txt`: what the archives are, how they install, and every source with its licence.

Each cell archive also holds the notices for the files in it (an archive with an `.rwr` holds `LICENSE-roads.txt`, and so on), so a copy of one cell still carries them; the mod unpacks them into the cells folder with the data. The public-domain sources need nothing, but are named in the manifest and README.txt.

## Before publishing: checklist

- [x] modinfo.json description credits: USGS 3DEP and NHDPlus HR, USFWS NWI, and "© OpenStreetMap contributors (ODbL)" if road or building data is shipped or roads can be turned on.
- [x] Any hosted data package with `roads.rwr` includes `LICENSE-roads.txt` (ODbL 1.0 text or link, plus the attribution line): package_data.py writes it beside the archives and into each archive with an `.rwr` (2026-12-06).
- [x] Any hosted data package with `buildings.rwb` includes `LICENSE-buildings.txt` (ODbL 1.0 text or link, plus the attribution line naming both OpenStreetMap contributors and Microsoft): likewise.
- [x] The baker's source is public, so the roads and buildings files can be rebuilt (ODbL 4.6): in the main repository since 2026-12-17 (docs/RELEASE.md section 7).
- [ ] Reference photos used for asset reviews are not distributed: `reference/` is gitignored, and only their sources are noted in the development notes. Keep it so (Wikimedia Commons photos carry their own licences).
- [x] Any hosted data package with `.rwk` climate cells includes the PRISM citation (name, URL, access date) in its description or a `CREDITS-climate.txt`, and the access date matches the bake's `climate.citation`: package_data.py copies the bake's own citation into `CREDITS-climate.txt` and the manifest (2026-12-06). Put the same line in the release's description on GitHub when it is published.
- [x] Any hosted data package with `.rws` surface cells includes the ESA WorldCover attribution and the CC BY 4.0 licence: package_data.py writes `CREDITS-surface.txt` beside the archives and into each archive with an `.rws`, and names it in the manifest (2026-12-07).
- [x] modinfo.json description names ESA WorldCover (checked 2026-12-16).
- [ ] This file is up to date with every source in `coverage.json` and the file headers.
