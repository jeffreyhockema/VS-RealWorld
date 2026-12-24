# Notice: sources, licences and credits

Derived from the sources below by the Real World baker (https://github.com/jeffreyhockema/VS-RealWorld, `tools/baker`). Changes made: the sources were resampled to the cells' grids, classified (vegetation, rock, soil, surface), clipped to the states and combined; features were simplified. The authoritative per-release list is each release's `manifest.json` (`datasets`) and `README.txt`; this file is the same list for reading.

None of the agencies or organisations named here endorse this data or the mod.

## Public domain (US Government works): credit requested

- **USGS 3D Elevation Program (3DEP) 1/3 arc-second DEM**: U.S. Geological Survey, 3D Elevation Program. Terrain.
- **USGS 3DEP 1 m DEM projects and lidar DEMs (NOAA Digital Coast copies from USACE/JALBTCX, USFS, NOAA, the 2016 West Coast El Nino survey)**: terrain detail, only derived height offsets are kept (`.rwd`). Credit: U.S. Geological Survey, 3D Elevation Program; USACE JALBTCX (NCMP); USFS; NOAA Office for Coastal Management. California (`us-ca-v2` on) uses USGS 3DEP projects, the 2016 El Nino survey, USACE JALBTCX shoreline sets (acknowledgement requested) and one other NOAA Digital Coast set (Morro Bay 2022). Nevada uses USGS 3DEP projects only. Idaho (`us-id-v1`) uses USGS 3DEP projects only. The per-project list with each citation is in `manifest.json` (`coverage.detail.datasets`).
- **NOAA NCEI U.S. Coastal Relief Model, Vols. 8 and 7 (2025)**: NOAA National Centers for Environmental Information, U.S. Coastal Relief Model, https://doi.org/10.7289/V5H12ZXJ. Sea floor.
- **NOAA NCEI U.S. Coastal Relief Model, Southern California version 2** (California only): National Geophysical Data Center, 2012, U.S. Coastal Relief Model - Southern California vers. 2, NOAA, https://doi.org/10.7289/V5V985ZM.
- **USGS NHDPlus High Resolution**: U.S. Geological Survey. Rivers, lakes, creeks.
- **USFWS National Wetlands Inventory**: U.S. Fish and Wildlife Service. Ponds, wetlands.
- **LANDFIRE (EVT LF2025, BpS LF2020, EVH LF2025)**: LANDFIRE, U.S. Geological Survey and USDA Forest Service. Vegetation, fire regimes.
- **Fire history**: U.S. Geological Survey, USDA Forest Service, and Nelson, K., 2021, Monitoring Trends in Burn Severity Thematic Burn Severity Mosaic (ver. 10.0, October 2024): U.S. Geological Survey data release, https://doi.org/10.5066/P9NETC0T; MTBS burned area boundaries, https://doi.org/10.5066/P9IED7RZ; LANDFIRE Annual Disturbance 1999-2025 (with RAVG/BARC severity where MTBS has none). Simulated burns are Real World's own, seeded noise.
- **Soil**: Soil Survey Staff, Natural Resources Conservation Service, United States Department of Agriculture. U.S. General Soil Map (STATSGO2).
- **Rock outside Oregon**: U.S. Geological Survey, State Geologic Map Compilation (SGMC) ver. 1.1, Horton, J.D., San Juan, C.A., and Stoeser, D.B., 2017, https://doi.org/10.5066/F7WH2N65. Rasterized and classified to game rock by Real World; not endorsed by the USGS, and the changes made are those stated at the top of this file.
- **Crater Lake bathymetry** (Oregon): U.S. Geological Survey, Gardner, J.V., and Dartnell, P., 2001, Crater Lake bathymetry, DDS-72, https://doi.org/10.3133/ds72.
- **California vegetation overlays**: National Park Service and USDA Forest Service, Pacific Southwest Region, Giant Sequoia Groves 2024 (NPS DataStore reference 2310715); Little, E.L., Jr., Atlas of United States Trees (USGS digitized range maps for Yucca brevifolia and Washingtonia filifera).

## With their own terms

- **DOGAMI Oregon Geologic Data Compilation, release 7 (OGDC-7)** (Oregon rock): Franczyk, J.J., Madin, I.P., Duda, C.J.M., and McClaughry, J.D., 2020, Oregon Geologic Data Compilation, release 7 (OGDC-7): Oregon Department of Geology and Mineral Industries digital data, Portland, Oregon, https://www.oregongeology.org/. No licence is published with it; its metadata has use constraints (informational only, not for legal, engineering or surveying purposes) and a liability disclaimer (no warranty by DOGAMI on the data on any other system). Used and redistributed in derived form with credit to DOGAMI. The derived rock layer is one game rock per sample, not a geologic map, and is not endorsed by DOGAMI or the USGS.
- **Oregon lidar (DOGAMI / Oregon Lidar Consortium)**: credit DOGAMI and the Oregon Lidar Consortium for the `OLC_*` and ODF / DOGAMI 2022 height-detail sets (public domain per data.gov; "U.S. Government has waived all copyright" for the 2022 sets).
- **Washington Geological Survey lidar (Washington `.rwd`)**: free to use and modify when cited (https://dnr.wa.gov/washington-geological-survey/publications-and-data/disclaimers-and-citation-guidelines). Citations, one per project, in the form *Washington Geological Survey, <year>, <project> [lidar data]: originally contracted by <agency>. [accessed <date>, at https://lidarportal.dnr.wa.gov]* are listed in the Washington release's `manifest.json` (`datasets`): Asotin 2023, Chelan 2018, Hood Canal 2015, Nooksack 2022, San Juan 2019, Pierce County 2026, Rainier 2007, Rainier WALI 2022, Olympics WALI 2022, Olympics South OPSW 2019, Olympic Park 2014, WA Coast El Nino 2016, Coast USACE 2010.
- **PRISM Group, Oregon State University** (climate, `.rwk`): 1991-2020 30-year normals (800 m annual mean temperature and precipitation, 4 km monthly). Terms: https://prism.oregonstate.edu/terms (the data may be freely reproduced and distributed; the PRISM Group keeps its ownership; provided as is). Citation, by release:
  - Oregon: PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 6 Dec 2026
  - Washington: PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 8 Dec 2026
  - California: PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 9 Dec 2026
  - Nevada: PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 20 Dec 2026
  - Idaho: PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 23 Dec 2026
- **ESA WorldCover 10 m 2021 v200** (coastal surface, `.rws`): (c) ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ . Changes: the land-cover classes were resampled to the cells' 1/10800 degree grid and combined with slope, roughness and distance to the sea into sand and rock classes.

## ODbL 1.0

- **OpenStreetMap** (roads, railways, building outlines): (c) OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright. Extracts from Geofabrik.
- **Microsoft US Building Footprints** (building outlines where OpenStreetMap has none): (c) Microsoft, ODbL 1.0, https://github.com/microsoft/USBuildingFootprints.

See [LICENSE-ODbL.md](LICENSE-ODbL.md).
