# Real World

Real World is a Vintage Story 1.22 mod that builds a real place at 1:1 scale (1 block = 1 m) around a GPS point you pick when you create the world. It covers **Oregon, Washington, California, Nevada and Idaho** with real heights, coast, rivers, lakes, climate, rock and soil, forests, roads and ruins, all from public map data.

Status: pre-release 0.940.0-pre.1 (the first public release was 0.910.0-pre.1). It is early. Expect rough edges, and read [Known limitations](#known-limitations).

There are two mods, built from this repository:

| Mod | Id | What it is |
| --- | --- | --- |
| **Real World** | `realworld` | The framework: terrain, water, sea floor, climate, rock, soil, vegetation placement, roads, railways, ruins, the world form, the map data download, the cheat menu. On its own it grows vanilla's trees and plants on the real forests. |
| **Real World: Flora & Fauna** | `realworldassets` | The content: 50 native tree species, an understory of native plants, 112 bird species, native mammals and reptiles, rock blocks, and a generated zoo and museum. Optional, and it works on its own: in an ordinary world it adds all of this beside vanilla's, and with Real World everything stands in its real place. See [realworldassets/README.md](realworldassets/README.md). |

Documentation for developers is in [docs/](docs/): [PLAN.md](docs/PLAN.md) (decisions and status), [GAMEPLAY.md](docs/GAMEPLAY.md) (what changes in gameplay and why), [FORMAT.md](docs/FORMAT.md) (data format), [DATA-LICENSES.md](docs/DATA-LICENSES.md) (sources and licences), [ESTIMATES.md](docs/ESTIMATES.md) (sizes and timings), [RELEASE.md](docs/RELEASE.md) (how a release is made).

## What you get

- **Real terrain.** USGS 3DEP heights (about 10 m, with 1 m lidar detail in selected areas such as Crater Lake, Mount Rainier and the Olympics). Ground, road surfaces and water are to the half block, using the mod's own slabs. Heights are 1:1 by default, or compressed above 1,500 m.
- **Real water.** Every mapped stream, river, lake and pond (NHDPlus HR, National Wetlands Inventory), with white water and waterfalls where the stream steps down. The sea floor is real (NOAA Coastal Relief Model) and compressed only far offshore. Vanilla's made-up rivulets and ponds are off.
- **Real climate.** Temperature, rain and the size of the seasons come from PRISM 1991-2020 normals. The west side stays mild, wet and green in winter. The world map (M) has temperature and precipitation overlays.
- **Real rock and soil.** Surface rock from DOGAMI (Oregon) and the USGS State Geologic Map Compilation (elsewhere), down to a depth you choose (the **Real rock depth** setting, 10 m by default, 0 to 200 m). Vanilla's layers lie below. Soil texture and fertility come from the USDA soil map.
- **Real forests, about 100 years after people.** LANDFIRE vegetation, aged: fields and towns return to forest, old burns show as snags and regrowth, invasives such as blackberry and broom spread. With Flora & Fauna the trees and plants are the native ones.
- **Optional roads, railways and ruins** from OpenStreetMap, with Microsoft building footprints filling gaps. Roads are worn and grassed, bridges and tunnels are built, and ruins stand as wood-frame, brick or concrete shells with a little vanilla loot. All three are on by default and can be turned off on the world form.
- **Vanilla progression kept.** Ores at vanilla depth, vanilla surface items, traders, story locations, translocators and loot, placed to suit the real land. See [GAMEPLAY.md](docs/GAMEPLAY.md).
- **Tools for exploring.** A coordinate box (latitude, longitude, real elevation, nearest named place), a cheat menu (F8) with a teleport list of 356 well-known places, and `/rw` commands.

## Install

You need Vintage Story **1.22.0 or later**. Put the zips in `%APPDATA%\VintagestoryData\Mods` (or install from the mod database):

- `realworld_0.940.0-pre.1.zip` (required for Real World worlds)
- `realworldassets_0.940.0-pre.1.zip` (optional: native trees, plants, birds, animals, zoo and museum; it also works without Real World)

If you use both mods, both must be installed on the server and on every client, at the same version. Installing Real World on a server makes it required for every player on that server, in every world (other worlds are left unchanged). A Real World world keeps the blocks of the mods it was made with, so add or remove Flora & Fauna only for new Real World worlds. Flora & Fauna alone can also be added to an existing ordinary world (see [realworldassets/README.md](realworldassets/README.md)).

Clients download no map data. Only the server (or single player's game) does.

## Your first world

1. Create a world with the **Real World** play style. The **Real World** tab has the settings below.
2. Pick a start in the **Start at** list, or type a place name, coordinates or (optionally) a street address in **Location**. The default is Alsea, Oregon (44.38139, -123.59639), a small town in the Coast Range.
3. Join. On the first start the server works out which 1-degree map cells lie under your world and downloads the ones it does not have. It checks each against a SHA-256 checksum. The world waits while it loads. The cells are kept in `%APPDATA%\VintagestoryData\ModData\realworld\cells`, so the next world there downloads nothing.
4. Check it worked. The coordinate box at the top left shows latitude, longitude and the real elevation. `/rw where` says the same in chat. `/rw data` lists the cells this world needs and which are installed. To fly around, use creative mode.

If you see only flat, endless ocean, there is no map data: `/rw data` says what is missing and why. The log is `%APPDATA%\VintagestoryData\Logs\server-main.log` (lines starting "Real World:").

### The map data download

The baked data is hosted as GitHub release assets in a separate repository, one release per state. The releases are at [github.com/jeffreyhockema/VS-RealWorld-Data](https://github.com/jeffreyhockema/VS-RealWorld-Data/releases): Oregon (a download of about 4.9 GB), Washington (4.6 GB) and California (7.1 GB). The mod knows their addresses, so the download works with no setup, and a world only downloads the cells under its own map. You can also bake your own data (see [Baking your own data](#baking-your-own-data)) or point the mod at a release you made. You can cancel the first start while it downloads: open the world again and it goes on where it stopped.

### World settings (Real World tab)

| Setting | Meaning |
| --- | --- |
| Start at | One of 356 places, or `custom` to use Location. |
| Location | Coordinates (`44.38, -123.59`), a place name from the offline name index (about 59,000 US names; add `, OR`, `, WA` or `, CA` to narrow), or a street address when address lookup is on. |
| Radius | `auto` (the largest world the installed data supports, up to 1,000 km; 100 km on a first start with nothing installed), or 25, 50, 100, 250, 500, 1000 km. Land is limited to the data; the rest is ocean. |
| Spawn radius | How far from the centre the spawn may be searched (0 to 100 km, default 0). |
| Heights | Full (1:1) or compressed above 1,500 m. |
| Real rock depth | 0, 10, 25, 50, 100 or 200 m (default 10). |
| Roads, Railways, Ruins | On by default. |
| Other mods' loot in ruins | How often things other mods ask for are found in ruins: none, a quarter, half, normal (default), double or four times. Any mod can add its own ([RUINLOOT-CONTRACT.md](docs/RUINLOOT-CONTRACT.md)). |

Vanilla's landform, ocean and upheaval settings do nothing in this play style.

### `ModConfig/realworld.json`

Written with defaults at the first start. Every key is optional.

| Key | Default | Meaning |
| --- | --- | --- |
| `DataBaseUrl`, `DataBaseUrls` | blank, empty | Data release addresses (each ends with `/`). `DataBaseUrls` is a list, one per state. Both blank: the three published releases. |
| `AutoDownload` | `true` | `false` leaves downloads to `/rw data fetch`. |
| `MaxAutoDownloadMB` | `0` | Cap on what one start downloads by itself (0 = no limit). |
| `Attempts`, `TimeoutSeconds` | `4`, `60` | Download retries and the idle timeout. |
| `FeatureCacheMb` | `1536` | Memory for streams, roads and building outlines. |
| `CacheTiles` | `256` | Map tiles kept in memory (about 0.6 MB each, 16 to 4096). Lower both on a small PC. |

## Disk, memory and speed

Full figures are in [docs/ESTIMATES.md](docs/ESTIMATES.md). In short:

- **Map data:** on disk, about 5.4 GB for all of Oregon, 5.0 GB for Washington and 8.5 GB for California (about 19 GB for all three, measured on the 2026-12-15 bakes); the downloads are a little smaller. A world downloads only the cells under it, so it depends on the place: typically about 0.5 GB for a radius of 25 km (at most 1.2 GB), 1.5 GB for 100 km and 4.5 GB for 250 km.
- **Saves:** about 70 MB per km² explored, because Real World columns are about six times taller than vanilla's.
- **Memory:** the forest is far denser than vanilla's. Measured in single player: about 8 GB at view distance 256, 14 GB at 512, 23 to 26 GB at 768. Use 256 with 16 GB of RAM, 512 with 32 GB, and 768 only with 48 GB or more. A whole-state world needs about 16 GB of RAM at view distance 256.
- **Generation speed:** about half of vanilla's, because of the tall columns.

## Compatibility

- **Incompatible:** Algernon's Watersheds and Terra Prety. They make up their own rivers or terrain. Turn them off for Real World worlds.
- **VS Horror:** builds its levels over large parts of the map, which here are real places. Real World warns in the server log and tells admins in chat if it is installed.
- **Animal mods (with Flora & Fauna):** Fauna of the Stone Age (Tentharchitect's modules), Hieronymus's reptiles collection and The Critters Pack are supported: only species that lived on the West Coast 100 years after people spawn. Other animal mods spawn by their own rules. Equus: Wild Horses is not supported (our own horse is the horse of the mod).
- **Optional extras with Flora & Fauna:** Heartwood: Wingspan (every bird is registered in its field guide) and Modern Arsenal (gunshots flush nearby birds).
- **Biomes** (by Crabb and others, mods.vintagestory.at/biomes): in a Real World world it now stays out of the way by itself, because its realms would shut out most of the animals and plants of the real land. Both mods can stay installed. In ordinary worlds Biomes works as ever, and Flora & Fauna's species carry its realms.
- **Wildcraft: Fruits and Nuts** is supported. It replaces vanilla's berry bushes and cacti with its own. In a Real World world only those of its plants grow wild that live on the West Coast, or stand in for one that does; its crops all grow. In ordinary worlds all of its plants grow. A knife cut on one of Flora & Fauna's wild berry bushes gives Wildcraft's clipping.
- **Vanilla worlds** are untouched by Real World. Flora & Fauna alone adds its trees, plants and animals to an ordinary world and changes nothing of vanilla's.

## In game

- **Coordinate box:** top left. `/rw hud` or `.rwhud` hides or shows it. It colours by state and shows your distance from the world's edge.
- **Cheat menu:** **F8** (rebindable) or `/rw menu`, for creative players and server admins. Tabs: Teleport (the 356 places, searchable, plus a location box that takes a name or coordinates), Time and weather, Player (game mode, fly, heal, night vision), World info, and Extras (buttons added by Flora & Fauna, such as **Build Zoo** and **Build Museum**; in an ordinary world without Real World, Flora & Fauna has its own small F8 menu with the same two buttons). Each button runs its command with your own privileges.
- **Climate overlay:** the world map (M) has "Real climate: temperature" and "Real climate: precipitation" layers. Hovering shows the values.

## Commands

Player commands:

| Command | What it does |
| --- | --- |
| `/rw where` | Latitude, longitude and real elevation where you stand |
| `/rw info` | This world: centre, radius, installed data, settings |
| `/rw tp <lat> <lon> [m above ground]` | Teleport to a real place (needs the `tp` privilege) |
| `/rw tproad <lat> <lon>` | Teleport to the nearest road, bridge or tunnel (needs the `tp` privilege) |
| `/rw climate` | The real climate where you stand, and the game's |
| `/rw data [fetch]` | Map data cells this world needs, installed and missing. `fetch` downloads the missing ones (both need the control server privilege) |
| `/rw credits` | Data sources and their licences |
| `/rw menu`, `/rw hud` | Open the cheat menu, show or hide the coordinate box |
| `/rw wildlife` | Animals in the loaded world and their spawn rules (Flora & Fauna; needs the control server privilege) |
| `/rw birds ...` | Bird tools (Flora & Fauna): `list`, `near` and `habitat` for everyone; `spawn`, `sky` and the rest need the control server privilege |
| `/rw zoo build`, `/rw museum build`, `... tp ...`, `... map` | Build and visit the generated zoo and museum, and get their paper maps (Flora & Fauna; needs the control server privilege) |

Developer and QA commands (need the control server privilege): `/rw map`, `/rw pregen`, `/rw stats`, `/rw column`, `/rw slabscan`, `/rw qa`, `/rw waterqa`, `/rw roadqa`, `/rw townqa`, `/rw lootqa`, `/rw placeqa`, `/rw saltqa`, `/rw saltguard`, `/rwveg`, `/rwtree`, `/rwores`, `/rwstruct`, `/rwprog`, `/rwprogen`, `/rwsoil`. Each has a description in the game's command help.

## Known limitations

- **Data hosting:** see [The map data download](#the-map-data-download). Past the edge of Oregon, Washington, California, Nevada and Idaho, and in any cell with no installed data, the world is ocean.
- **Required everywhere on a server:** both mods are required on every client of a server that has them, in every world.
- **Seasons** keep vanilla's timing (coldest in mid-January everywhere); only their size is real. The menu's month only goes forward.
- **Water:** streams and rivers flow as the map draws them with a gentle current and never drain or spread. In dry country (under 400 mm of rain a year: the deserts and the high desert) the small streams that only run at times are dry washes of sand and gravel, in worlds made from this version on; rivers, year-round streams and lakes hold water. Small streams follow the map lines and may step where the line and the ground disagree. Lakes, ponds and the sea stand still.
- **Half slabs:** plants and anything without a solid side sit on a slab's top, drawn half a block lower. A solid block placed on a slab turns it into a full block.
- **Roads** end at lakes and wide rivers; grades step half a block at a time; bridges are level at their higher end; tunnels are straight lines.
- **Ruins** stand where OpenStreetMap or Microsoft has a building outline, and are left out on ground more uneven than 8 blocks.
- **Washington and California** still have vanilla stand-ins for a few trees and plants that Flora & Fauna has no model of yet ([docs/CONTENT-WA-CA.md](docs/CONTENT-WA-CA.md) lists the gaps). About a fifth of Mount Adams has no lidar detail.
- **Animals:** refinement of the new animal models was paused with the species shipped as they are. Expect some models to look rougher than vanilla's.

## Baking your own data

You only need this to cover an area that is not hosted. It needs Python 3.13 and a lot of disk: the first bake downloads about 12 GB of LANDFIRE alone plus elevation and hydrography tiles, and a whole state needs about 100 GB of working space. See [tools/baker/README.md](tools/baker/README.md).

```
python -m venv tools/.venv
tools/.venv/Scripts/python -m pip install -r tools/baker/requirements.txt
tools/.venv/Scripts/python tools/baker/bake.py --center 44.38139 -123.59639 --radius-km 60
```

The cells go to `%APPDATA%\VintagestoryData\ModData\realworld\cells`. A folder with a bake of your own is never downloaded into.

## Building from source

You need the .NET 10 SDK and a Vintage Story 1.22 install (the build uses its `VintagestoryAPI.dll`). If the game is not in `%APPDATA%\Vintagestory`, set `VINTAGE_STORY` or put the path in `RealWorld.csproj.user`.

```
powershell -File build.ps1            # bin/realworld_<version>.zip and bin/realworldassets_<version>.zip
powershell -File build.ps1 -Install   # also copies both into %APPDATA%\VintagestoryData\Mods
"C:\Program Files\dotnet\dotnet.exe" build   # debug build into bin/Debug/Mods/
```

`RealWorld.csproj` builds `realworldassets/RealWorldAssets.csproj` after itself. Flora & Fauna compiles against Real World's DLL, does not ship it and does not need it to run.

Tools: `tools/assets/validate.py` checks every asset JSON, texture, shape and recipe; `tools/assets/merge_lang.py` merges each mod's `lang/parts` into its `en.json`; `tools/test/server.py` starts a headless test server; `tools/clientrig/` drives the real game client for screenshots and in-game checks (windowed and off-screen). The Python tools need `tools/.venv`. [docs/VEGETATION.md](docs/VEGETATION.md) explains how to add a tree or a plant, and [docs/ASSET-INTEGRATION.md](docs/ASSET-INTEGRATION.md) lists what a new asset needs to work with the rest of the game.

A content mod can add trees, plants and places as data under its own asset domain: roster entries in `worldgen/rw-trees/` (a `priority` above 0 beats the base's vanilla stand-ins), `worldgen/rw-blockpatches/`, `worldgen/rw-surfacepatches/`, `config/places/<state>.json`, `config/rw-species.json`, and buttons on the cheat menu's Extras tab with `RealWorldUi.AddMenuButton`. Code can ask `RealWorldSystem.Active` whether a world is a Real World world.

## Data sources and licences

Most layers are US public domain (USGS 3DEP, NHDPlus HR, NWI, LANDFIRE, STATSGO2, SGMC, NOAA, MTBS). Exceptions that need credit or carry conditions:

- **OpenStreetMap** (roads, railways, building outlines, what the buildings were) and **Microsoft US Building Footprints**: ODbL 1.0.
- **PRISM** climate normals: free to redistribute with a citation.
- **ESA WorldCover** (beach sand, coastal rock): CC BY 4.0.
- **DOGAMI OGDC-7** (Oregon geology): used with credit to DOGAMI.

The full list, with what each licence requires and where we meet it, is [docs/DATA-LICENSES.md](docs/DATA-LICENSES.md). `/rw credits` in game names the sources a world uses.

## Licence

- **Code** (both mods, the baker and the tools): [GNU GPL v3.0](LICENSE).
- **Content** (textures, shapes, generated assets, lang text, documentation, screenshots): [Creative Commons Attribution-ShareAlike 4.0](LICENSE-CONTENT).
- **Map data** keeps the licences of its sources, above.
- **Bird recordings** carry their own licences, credited in `realworldassets/CREDITS-BIRD-SOUNDS.md`.
- **Vintage Story** and its assets belong to Anego Systems. This mod is unofficial.
