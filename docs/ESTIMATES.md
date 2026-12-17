# Estimates: other regions, from the full Oregon bake

Rough numbers for baking and playing other regions, scaled from the first full-state bake (Oregon plus 15 km, baker 0.6,
2026-12-07, on the development PC). They are for planning, not promises: each says what it is scaled by and what could
make it wrong.

## The Oregon run

| | |
|---|---|
| Area | Oregon 251,335 km² (Census 1:500k outline); with the 15 km buffer 285,747 km² |
| Cells | 52 one-degree cells (23 wholly inside the buffered outline, the rest partly sea or outside it) |
| Working grid | 49,533 × 91,861 samples (4.55 billion; 1/3 arc-second, about 10 m) |
| Bake time | 14,036 s = **3 h 54 min** after downloads (all sources were already in the cache) |
| Peak memory | about 24 GB for the baker process (48 GB machine) |
| Scratch space | about 70 GB of work arrays (`--work`, deleted at the end) |
| Source cache | **59 GB** (below) |
| Bake output | **4.2 GB** (3.13 GB elevation and water cells, 0.68 GB water lines, 0.26 GB buildings, 0.25 GB roads, 0.09 GB vegetation, 4 MB climate) |
| Player download | **4.94 GB** in 52 cell zips for all of Oregon (published release `data-us-or-v1`, 2026-12-16; an older dry run gave 3.97 GB before the later layers); a world downloads only the cells under its map |
| Check | `verify.py`: every cell's checksum, 2,000 random points against the source DEM (0 mismatches), known places, the water-line format checks: all passed |

The machine: Intel i7-10700K (8 cores), 48 GB RAM, the cache, output and work arrays on a SATA SSD.

### Where the time went

| Step | Time | Scales with |
|---|---|---|
| DEM mosaic, ocean, sea floor, inland gap fill | 7 min | samples in the bounding box |
| Coverage masks (distance to the state outline) | 23 min | samples in the bounding box; the slowest raster step, and easy to speed up |
| NHD read, NHD lines, NWI read | 27 min | NHD flowlines (1.78 M read, 0.93 M kept); disk reads of the memory-mapped grid |
| Creeks traced from the DEM | **66 min** | land area; pure Python per channel head (2.1 M traced, 0.77 M kept) |
| OSM roads and railways | 27 min | road length (362,000 km, half of it tracks) |
| Buildings (OSM plus Microsoft footprints) | 5 min | building count (2.1 M) |
| Water areas (lakes, rivers, tidal water, beds) | **57 min** | samples in the bounding box, area of water |
| Cell files, vegetation, climate, per-cell feature files | 21 min | land area |

So about 45 % of the time scales with the bounding box's samples and 55 % with the land and what is on it. Two steps
(derived creeks, water areas) are 52 % of the run, and both are single-threaded Python: the times below would roughly halve
with a parallel derived-creek pass, at some development cost.

### What the source cache holds

| Source | Oregon | Per what |
|---|---|---|
| USGS 3DEP 1/3" DEM | 19 GB, 52 tiles | per one-degree tile touched (about 0.37 GB each) |
| NHDPlus HR | 18 GB, 10 basins (zip plus unpacked) | per HU4 basin touched (about 1.8 GB each) |
| LANDFIRE EVT, BpS, EVH | 12 GB | whole CONUS, once |
| NWI wetlands | 8.1 GB, 5 states (OR and its neighbours) | per state (about 1.6 GB each, unpacked) |
| Coastal Relief Model | 2.4 GB, 2 volumes | per coastal volume |
| OSM extract | 0.25 GB | per state extract (Geofabrik) |
| Microsoft footprints | 0.07 GB | per state |
| PRISM, Census outlines | under 10 MB | whole US, once |

This bake found everything in the cache, so download time is not in the 3.9 h; at 100 Mbit/s, 59 GB is about
1 h 20 min more.

## Other regions

Scaled by area (with the 15 km buffer) from Oregon's 3.9 h and 4.0 GB. "Cells" are the one-degree cells the region
touches, from the Census outlines; the player-download column is what a host would store, not what one player fetches
(see "What a player downloads" below).

| Region | Area with buffer | Cells | Bake on this PC | Source cache | Hosted data (zips) |
|---|---|---|---|---|---|
| Oregon (measured) | 285,700 km² | 52 | 3.9 h | 59 GB | 4.0 GB (first bake); 5.4 GB with every layer, 2026-12-15 |
| Washington | 210,400 km² | 43 | 3 to 4 h | 45 GB | estimate 3 to 3.5 GB; 5.0 GB measured with every layer, 2026-12-15 |
| California | 472,900 km² | 74 | 7 to 9 h | 80 GB | estimate 7 to 9 GB; 8.5 GB measured with every layer, 2026-12-15 |
| Pacific Northwest (WA, OR, ID) | 706,800 km² | 113 | 10 to 12 h | 100 GB | 10 to 11 GB |
| Western US (11 states) | 3.2 M km² | 402 | 2 to 2.5 days | 300 GB | 45 to 50 GB |
| Lower 48 | 8.2 M km² | 981 | 5 to 8 days | 0.9 TB | 120 to 150 GB |
| All 50 states | 9.9 M km² | about 1,400 | 7 to 10 days | 1.1 TB | 140 to 170 GB |
| The world's land | 149 M km² | about 22,000 | not possible yet (below) | | 0.4 to 0.6 TB (at 30 m) |

How the ranges were set:

- **Bake time.** Oregon's per-km² time, plus 20 to 50 % where there is more on the land than in Oregon: California and the
  eastern states have far more buildings (California roughly 11 M footprints, Oregon 2.1 M), denser roads and, in the humid east, about
  twice the NHD stream density. The dry West is close to Oregon's mix.
- **Source cache.** 0.37 GB per 3DEP tile, about 1.8 GB per NHD basin (the Lower 48 has about 200), 1.6 GB per NWI state,
  plus the fixed 12 GB of LANDFIRE. The cache can be emptied of a state's files once it is baked.
- **Hosted data.** Oregon's 13.9 GB per million km², a little more where roads and buildings are denser. Elevation is
  about 75 % of it and is nearly the same per km² everywhere.

### Bake one state at a time

A single bake of anything bigger than a state is not practical: the baker works on the region's whole bounding box, and
the Lower 48's box (25° × 58°) is 170 billion samples, about 680 GB per float layer. Baked state by state, each run's
box stays near Oregon's to California's size:

| Bounding box | Samples | Work arrays | Memory |
|---|---|---|---|
| Oregon (4.6° × 8.5°) | 4.6 billion | about 70 GB | about 24 GB |
| California (9.7° × 10.6°) | 12 billion | about 190 GB | 35 to 45 GB, at the edge of 48 GB |
| Texas (10.7° × 13°) | 16 billion | about 250 GB | over 48 GB: needs the coastal steps made block-wise |

What has to be built first:

- **Stitching neighbours.** Two state bakes both write the cells along their shared border. A merge step must pick each
  sample from the bake whose state it is in (the outlines are already there) and merge the feature files by id. Until
  then, states cannot be combined in one data folder.
- **The coast window.** The tidal and bathymetry steps only look at the columns west of 121.75° W (`CRM_BOX`), which is
  right for Oregon only. Other coasts need the window taken from the Coastal Relief Model volumes the state touches, and
  the Gulf and Atlantic coasts need their volumes added to `source_crm.py`.
- **Per-state source tables.** The HU4 basin table, the NWI state list, the Geofabrik extract and the Microsoft footprint
  file are picked per state; the HU4 picker exists (`prefetch.py`), the rest is a small table.
- **Vegetation.** LANDFIRE covers CONUS, so the classes work everywhere in the Lower 48; the class table and the trees are
  tuned for Oregon. Another state on the base mod alone gets vanilla trees by those classes; a content mod like
  Real World Asset Pack would give it its own species.
- **Alaska and Hawaii.** LANDFIRE has separate Alaska and Hawaii products; 3DEP's 1/3" coverage of Alaska is partial
  (5 m IfSAR elsewhere), and NHDPlus HR does not cover all of Alaska. Expect new source code there.

### The world

Outside the US there is no 10 m elevation, no NHD and no LANDFIRE. A world bake would need:
Copernicus GLO-30 (30 m DEM, open), creeks traced from the DEM only (the derived pass, without NWI), ESA WorldCover or
similar for vegetation, WorldClim for climate, and OSM for roads and buildings. At 30 m a cell is about 1/9 the size of
a 10 m cell, which is where the 0.4 to 0.6 TB above comes from; the bake would be weeks of this PC's time and new code
for every source. Not a near-term target.

## In the game

### What a player downloads

A world only fetches the cells under it. The world is a circle of up to 610 km radius (1.17 M km²), so whatever region
is hosted, one world needs at most about 200 cells, and only the land ones carry much data:

| World | Download |
|---|---|
| The default world over Oregon (610 km around the Coast Range) | 3.97 GB measured on the first bake; about 5.4 GB with the layers added since (geology, soil, fire, lidar detail). All 52 Oregon cells; Washington and California cells under the circle add to it |
| A 610 km world in the middle of the Lower 48, all hosted | about 16 GB (1.17 M km² of land at Oregon's density) |
| A 60 km world | 50 to 200 MB |

So the per-player cost does not grow with the hosted region; it grows with the world radius. A smaller default radius
(or a download limited to the cells near the player, as the UX ideas list suggests) caps it further.

### Save size and memory

- **Save file.** About **70 MB per km² explored** (one Real World test save: 3,376 chunk columns, 3.5 km², 245 MB; the
  real heights make about 47 chunks per column where vanilla has 8). Walking a 10 km by 10 km area is about 7 GB of save.
  This depends on the area explored, not on the region baked.
- **Memory while playing.** As now: about 8 GB at a 256-block view distance, 14 GB at 512 (the dense forest; README).
- **Start-up and memory for the features.** Every stream, road and building under the world is loaded when the world
  starts. For the default 610 km world over all of Oregon that is 1.6 M stream lines (31.7 M points), 0.69 M roads
  (11.3 M points) and 2.1 M buildings. Measured in the rig (dedicated server, 2026-12-07):

  | | 60 km test world | 610 km world over all of Oregon |
  |---|---|---|
  | Server start to ready | 34 s | 1 min 31 s (streams 43 s, roads 12 s, buildings 5 s) |
  | Managed heap after start | 1.2 to 1.6 GB | 3.6 GB |
  | Server working set after start | about 2 GB | 5.1 GB |

  Before two fixes made that night the full-Oregon world did not start at all within the rig's 10 minutes: the stream
  loader looked up the ground under each of the 31.7 M points in file order, which decoded about 520,000 elevation
  tiles (now looked up in spatial order on all cores, with the same result), and the load's temporary lists left the
  working set at 12.7 GB (now compacted once after loading). In single player the server runs inside the game, so these
  add to the client's memory: plan on 16 GB of RAM for a whole-state world at a 256 view distance, more at 512. A world
  over a bigger hosted region holds the same at most, since the radius caps what is loaded; loading only the features
  near the players would cut it further (an idea, not done).
- **Generating new land.** Unchanged by the region: Real World generates chunks at about 0.45 to 0.5 times vanilla's
  speed (the tall columns), whether the data is one state or fifty.
