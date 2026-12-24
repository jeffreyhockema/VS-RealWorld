Real World map data for Idaho plus 15 km, first release: 51 one-degree cells (about 6.2 GB), baked with Real World baker 0.8.0 from source tag `data-us-id-v1-source` of https://github.com/jeffreyhockema/VS-RealWorld.

Terrain from USGS 3DEP, with 1 m lidar detail in the areas that show it best (the Sawtooths and White Clouds, Borah Peak and the Lost River Range, Hells Canyon and the Seven Devils, Shoshone Falls and the Snake River canyon, Craters of the Moon, City of Rocks, the Salmon River gorges and more), from the datasets listed in manifest.json. Rivers, lakes and reservoirs from NHDPlus HR; vegetation from LANDFIRE; rocks from the USGS State Geologic Map Compilation; climate from PRISM.

Needs Real World 0.940.0-pre.1 or newer. The Real World mod downloads the cells a world needs by itself. Add this release to `ModConfig/realworld.json` if you want to pick it by hand:

    "DataBaseUrls": ["https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-id-v1/"]

Sources and licences: README.txt and manifest.json in this release, NOTICE.md in the repository. Roads, railways and building outlines (.rwr, .rwb) are ODbL 1.0, (c) OpenStreetMap contributors and (c) Microsoft (US Building Footprints). Climate (.rwk): PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 23 Dec 2026. The rest is US public domain or credited in NOTICE.md. Not endorsed by any agency named.
