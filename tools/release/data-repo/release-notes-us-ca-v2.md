Real World map data for California plus 15 km, second release: 74 one-degree cells (about 12.1 GB), baked with Real World baker 0.8.0 from source tag `data-us-ca-v2-source` of https://github.com/jeffreyhockema/VS-RealWorld.

New since v1:
- Lidar detail: 1 m USGS 3DEP and NOAA lidar terrain in the areas that show it best (mountains, canyons, coast, volcanoes), from the datasets listed in manifest.json.
- Lakes: reservoirs whose water sat above the dam crest are repaired; streams follow the lidar valleys.

Needs Real World 0.940.0-pre.1 or newer. Worlds made with v1 keep reading v1: the mod installs this release beside the old one and new worlds use it. Release v1 stays available for those worlds.

The Real World mod downloads the cells a world needs by itself. Add this release to `ModConfig/realworld.json` if you want to pick it by hand:

    "DataBaseUrls": ["https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-ca-v2/"]

Sources and licences: README.txt and manifest.json in this release, NOTICE.md in the repository. Roads, railways and building outlines (.rwr, .rwb) are ODbL 1.0, (c) OpenStreetMap contributors and (c) Microsoft (US Building Footprints). Coastal surface (.rws): (c) ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium, CC BY 4.0. Climate (.rwk): PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 9 Dec 2026. USACE lidar: acknowledgement of JALBTCX requested. The rest is US public domain or credited in NOTICE.md. Not endorsed by any agency named.
