# Real World data cells (format 1; per-cell feature files format 2)

The baker (`tools/baker/`) writes these files, and the mod (`src/Data/CellStore.cs`) reads them. Change both together.

## Where they live

`VintagestoryData/ModData/realworld/cells/` by default: one `.rwc` file per 1° × 1° cell, plus `coverage.json`. From baker 0.5 every other kind of file is per cell too (`.rwv`, `.rwk`, and the feature files `.rwl`, `.rwp`, `.rwr`, `.rwb`: "Per-cell feature files" below), so a cell's data is a handful of files named after it, and a data release ships one archive per cell ("Data release" below).

## The sample grid

All layers share one global lat/lon grid with **10,800 samples per degree** (1/3 arc-second, about 10 m; 3DEP's own spacing).

- **Sample centres:** a cell whose south-west corner is (`lat0`, `lon0`) has 10,800 × 10,800 samples. Sample row `i` (0 = northernmost) and column `j` (0 = westernmost) is centred at:
  - `lat = lat0 + 1 − (i + 0.5) / 10800`
  - `lon = lon0 + (j + 0.5) / 10800`
- **Cells tile without overlap.** A global sample index is `I = floor((90 − lat) · 10800)` and `J = floor((lon + 180) · 10800)`, so neighbouring cells meet with no shared or duplicated samples.
- **Horizontal datum:** WGS84 / NAD83. The ~1 m difference between them is ignored.
- **Vertical datum:** the layer header says which (NAVD88 metres for 3DEP).

## File name

`n44w124.rwc` is the cell with `lat0 = 44`, `lon0 = −124`, covering 44–45° N and 124–123° W. The name gives the **south-west** corner: `n`/`s` then a 2-digit latitude, `e`/`w` then a 3-digit longitude.

USGS names its 3DEP tiles by the **north-west** corner instead (`USGS_13_n45w124` is this same cell). Don't mix them up.

## File layout

Everything is little-endian.

| Part | Contents |
| --- | --- |
| Magic | 4 bytes: `RWC1` |
| Header length | uint32: byte length of the header JSON |
| Header | UTF-8 JSON (below) |
| Tile index | For each layer, in header order, `tilesPerSide²` entries in tile order, each 12 bytes packed (no padding): uint64 offset from the start of the file, uint32 compressed length |
| Tile data | zlib (RFC 1950) streams, one per tile and layer |

### Tiles

- `tileSize` = 540 samples, so `tilesPerSide` = 20 per cell (about 5 km per tile).
- **Tile order:** tile row `tr` (0 = north), tile column `tc` (0 = west); index = `tr · tilesPerSide + tc`.
- **Within a tile:** samples are row-major, row 0 north, column 0 west.
- **Empty tiles:** a tile where every sample is nodata has length 0 (offset 0), and readers treat it as all nodata.

### Header JSON

```json
{
  "format": 1,
  "lat0": 44, "lon0": -124,
  "samplesPerDegree": 10800, "tileSize": 540, "tilesPerSide": 20,
  "layers": [
    {"name": "elev", "type": "int16", "scale": 0.25, "offset": 0, "nodata": -32768, "units": "m", "datum": "NAVD88"}
  ],
  "sources": ["USGS 3DEP 1/3 arc-second (public domain)"],
  "baked": "2026-12-04T03:00:00Z",
  "bakerVersion": "0.4.0"
}
```

A stored value converts to a real value as `stored · scale + offset`. Readers must skip layers they don't know, and layers whose `encoding` they don't know.

### Tile encodings

A layer without `encoding` stores each tile's values as they are. With `"encoding": "delta2"` (the lidar detail, below), a tile stores second differences: along each row (the first value kept), then down each column (the first row kept), in 16-bit wrapping arithmetic. To decode, sum down each column, then along each row, wrapping at 16 bits; the result is exact whatever the values. Neighbouring values are close, so the differences compress much better.

## Layers

| Name | Type | Meaning |
| --- | --- | --- |
| `elev` | int16, 0.25 m | Ground or sea-floor elevation. Land is the real DEM. The sea floor, and the beds of tidal water, are the NOAA Coastal Relief Model raised to NAVD88 (baker 0.4 and later; coverage.json `bathymetry` says so), or the baker's synthetic shelf in older bakes and where the model has no value: either way at least 0.5 m below the sea surface (1.0 m) from the shoreline out. Nodata means outside the coverage: the mod makes it open ocean, `openSeaDepthM` deep. Within the coverage's ramp distance of its edge, land and sea floor are already blended to that depth (−20 m before baker 0.4), so the coverage ends in a shoreline on land and with no step under water. The format is unchanged: older cells still load, with their shallower shelf. |

## coverage.json

```json
{
  "format": 1,
  "description": "Test area: 40 km around 44.38139, -123.59639",
  "cells": [{"name": "n44w124", "bytes": 123456, "sha256": "…", "elevMin": -80.0, "elevMax": 1249.0}],
  "bounds": {"south": 44.0, "west": -124.3, "north": 44.8, "east": -123.2},
  "elevMin": -80.0, "elevMax": 1249.0,
  "waterLines": {"name": "water-lines.rwl", "bytes": 23167957, "sha256": "…"},
  "waterPoints": {"name": "water-points.rwp", "bytes": 24000, "sha256": "…"},
  "roads": {"name": "roads.rwr", "bytes": 1000000, "sha256": "…", "licence": "ODbL-1.0", "attribution": "© OpenStreetMap contributors"},
  "buildings": {"name": "buildings.rwb", "bytes": 1000000, "sha256": "…", "licence": "ODbL-1.0", "attribution": "© OpenStreetMap contributors"},
  "vegetation": {"cells": [{"name": "n44w124", "bytes": 1000000, "sha256": "…"}], "classes": 48, "samplesPerDegree": 3600},
  "openSeaDepthM": 80.0,
  "bathymetry": {"source": "NOAA NCEI U.S. Coastal Relief Model Vols. 8 and 7 …", "navd88MinusEgm2008": 0.999, "offsetSamples": 663245, "surfStripSamples": 466141, "samples": 51220802, "bathymetry": 51220802, "deepest": -330.7}
}
```

**Per-cell feature files (baker 0.5 and later):** `waterLines`, `waterPoints`, `roads` and `buildings` list their cell files instead of naming one file: `{"format": 2, "count": N, "bakeId": "…", "cells": [{"name": "n44w124", "bytes": …, "sha256": "…", "count": …}], "licence": …, "attribution": …}` (`n44w124.rwl` and so on; `count` at the top is the whole bake's number of features, a cell's own `count` the features in its file). A folder the mod's download filled has a `release` entry as well, `{"dataVersion": "…", "baseUrl": "…", "format": 2, "installed": "…", "cells": ["n44w124", …]}`: the cells installed whole from that release. The baker never writes `release`, and the mod never downloads into a folder whose coverage.json lacks it (a bake of one's own).

`elevMin` and `elevMax` are in metres, over non-nodata samples, after the sea floor and the edge ramp. `openSeaDepthM` (baker 0.4 and later) is how deep the edge ramp ends and so how deep the mod makes the open sea outside the coverage in a new world (a bake without it: 20 m). `bathymetry` is present when the sea floor came from the Coastal Relief Model: its source, the NAVD88 − EGM2008 offset the baker measured on land and added, the 3DEP surf-strip samples it replaced, the open-sea samples and how many of them had a model value, and the deepest floor (over the whole bake box, before the edge ramp, so it can be deeper than `elevMin`). The mod uses the top-level `elevMax` to size a new world's height. `waterLines` is present when the bake has the stream lines file, `waterPoints` when it has the waterfalls and rapids file, and `roads`, `buildings` and `vegetation` when those steps ran (a bake with `--no-vegetation` keeps the entry for `.rwv` files already in the folder).

## Regions (format 1): several bakes in one game

A **region** is the bake of one state (`bake.py --state`, baker 0.9 and later), published on its own. Regions overlap along a shared border: each runs its buffer (15 km) into its neighbour and slopes its own edge down to the sea there. When a game has two of them, the mod takes each place from the region that **owns** it, so neither one's edge ramp shows, and each region still works alone.

- **coverage.json** of a region has `"region": {"id": "us-wa", "name": "Washington", "state": "Washington", "bufferKm": 15}` (the id is `us-` and the state's postal code) and, once `tools/baker/ownership.py` has run on the folder, `"ownership": {"cells": [{"name", "bytes", "sha256"}], "allOwned": ["n47w121", …], "samplesPerDegree": 3600, "values": "…", "ownershipVersion": "1.0"}`. The state's buffer stops 2.5 km into Canada or Mexico (Natural Earth's outline of their land, less 2.5 km around US land), so the edge ramp lies there and not on US land; their waters stay in the coverage.
- **Ownership file `<cell>.rwa`:** the `.rwv` layout (RWV1, uint8, 3,600 samples per degree, tiles of 360), one per baked cell that the region does not own throughout. Value **255** inside the region's own state (the Census `cb_2024_us_state_500k` outline), **1 to 254** in its buffer (1 + metres from the coverage's edge / 100, at most 254), **0** outside its coverage. A cell in `allOwned` is 255 throughout. A bake without an `ownership` entry (a bake of one's own, any older bake) counts as 128 wherever its `.rwc` has data. Ownership depends only on the state outlines, which every bake reads from the same file, so two regions agree on it without seeing each other's data: a place inside one state is that state's; a place both only buffer (Idaho, the sea off the Columbia's mouth) goes to the region whose coverage edge is further away, nearly always the nearer state.
- **Folders in the game:** the data root (`ModData/realworld/cells/`) holds a bake of one's own in the root (coverage.json there, as before) and/or regions in subfolders `cells/<region id>/`, each a whole bake folder with its own coverage.json that has a `region` or a `release` entry (subfolders whose name starts with `.`, and subfolders without either entry, such as a backup of a bake, are not data; the mod says so in its log). A region published as a data release installs itself into its subfolder (see "Data release"). Order: the root first, then the subfolders by name; it breaks ties.
- **Which region a place comes from:** of the folders with a `.rwc` for the place's cell, the one with the highest ownership value at the place (its 3,600-per-degree sample); a cell only one folder has needs no lookup. Every layer at that place comes from the same region: `elev`, `wsurf`, `.rwd`, `.rwv`, `.rws`, `.rwg`, `.rwo`, `.rwf`, `.rwn` and `.rwk`.
- **Feature files** (`.rwl`, `.rwp`, `.rwr`, `.rwb`) are read from every region, and each keeps only what it owns: a line keeps its vertices whose place it owns, split where ownership changes, with one vertex past each change so the pieces of the two regions meet (both bake the same NHD streams and OSM roads across the border); a point or a building (by its first vertex) is kept where its region owns it.
- **A world** is sized for the highest `elevMax` of all folders, and its coverage is the union of theirs.

## Basins (format 1): dry ground below sea level

The mod turns ground below the sea's surface into salt sea at sea level (`TerrainModel.ColumnAt`). That is right for the diked tidal lowlands of Oregon and Washington (the world is about 100 years after people: failed levees let the tide back in), and wrong for Death Valley (Badwater, -86 m) or the Salton Sea, Imperial and Coachella basins (down to about -70 m), which lie below sea level and which the sea never reached. The rule:

> Ground below sea level floods to sea level only where it joins the open sea through ground or water no higher than **+5 m** (the baker's tidal rule, `water.py` `TIDAL_SURF_MAX`). Everything else below sea level stays as it is: dry ground dry at its real height, a lake at its own `wsurf`.

`tools/baker/basins.py CELLS` (a post-step on a finished bake folder, like `ownership.py`; `bake.py` runs it after the geology, soil and fire steps, skipped by `--no-basins`) finds the ground that does **not** join the sea and marks it. **A folder without marks (every older bake) floods as before:** the marks name the exceptions, and their absence means "flood".

- **File `<cell>.rwn`:** the `.rwv` layout (RWV1, uint8, 3,600 samples per degree, tiles of 360; `.rwa`'s grid), one per cell that has any mark; a cell without marks has no file (and tiles with none are empty). Value **1** = basin: below sea level and not joined to the open sea, no sea fill; **0** = not marked. The header has `basinsVersion`, `poolSamples`, `seaMaxM` and `belowM`.
- **coverage.json** gets `"basins": {"cells": [{"name", "bytes", "sha256", "samples"}], "samplesPerDegree": 3600, "values": "…", "basinsVersion": "1.0", "seaMaxM": 5.0, "belowM": 2.0, "poolSamples": 6, "rampM": 1500, "landTest": true, "stats": {…}, "largest": […]}`. The entry is written even when no cell has a basin (the step ran). `stats` counts 10 m samples: `belowSamples` (at or under `belowM`), `below0Samples` (at or under 0 m), `markedSamples`/`marked0Samples` (in a basin), `floodSamples`/`flood0Samples` (joined to the sea), `rampSamples`/`ramp0Samples` (inland edge ramp, below), `basins` (number of disconnected regions) and `markedBlocks`. `largest` lists up to 40 basins of at least 12 blocks: `lat`, `lon`, `blocks`, `km2`, `minM`, `below0Samples`.
- **Method.** (1) Each cell's `elev` (and `wsurf`: a place's height is the higher of the two) is min-pooled over 6 × 6 samples (1,800 per degree, about 60 m) onto one mosaic of the folder's cells, so connection works across cell borders and a whole state is one pass. Min-pooling can only join places, never separate them: a ridge narrower than the block is lost and the place keeps flooding (always the old behaviour). (2) Blocks at most `seaMaxM` (+5 m) high are passable. Blocks outside the coverage (nodata) are open sea, the seeds, where Natural Earth and the Census outlines say it is not land; 8-connected passable blocks that touch a seed join the sea. (3) The bake's **edge ramp is not ground**: within `rampM` of the coverage's edge the baker slopes land down to the open sea depth, so at an inland edge (Mexico, Nevada, Idaho) it is a continuous low strip that would join every low place along the border to the Pacific. Land (US states, Canada, Mexico) within `rampM` of nodata is neither passable nor a seed and is never marked: it floods as it did. Water in the ramp (the sea off the coast) stays passable. (`--no-land-test`: every edge is open sea; for a bake with no inland edge.) (4) Blocks at or under `belowM` (2.0 m: the sea datum 1.6 m plus a quarter metre, so no ground the mod would flood is missed) that are passable and not joined are marked, and the mark grows by one block over anything that is not joined sea or ramp, since a column's ground is interpolated between samples.
- **In the mod** (`TerrainModel.Basins`, `VegetationMap.LoadBasins`; read through `DataRegions.Owner` like every per-place layer, so a place is a basin only if the region that owns it says so, and a region without `.rwn` files floods as before): inside a basin no sea fill; dry ground keeps its real height (the deep-sea compression, `DeepSeaM`, applies to the sea floor only, so Badwater stands 86 m under sea level, `Halves`/`WaterHalves`/`TopY`/`DeckHalves` take a `dry` flag); a lake (`wsurf`) keeps its own surface and its existing salt flag (`wsurf` at or under `SaltBelow`: the Salton Sea stays salt), a stream there is fresh. Elsewhere the sea check is as it was: `SiteCheck.SeaIn`, the spawn (a basin is land, not sea), roads, ruins and soil treat a basin column as ground. Story structures and traders still keep off ground below sea level (`StorySites`, `TraderPlacement`).

## Water (format 1, trial)

Three parts, all written by the baker's water step into the same folder as the cells.

### Lines: `water-lines.rwl`

Streams and rivers narrower than about 30 m, as centre lines, from NHDPlus HR flowlines. Everything is little-endian.

| Part | Contents |
| --- | --- |
| Magic | 4 bytes: `RWL1` |
| Header length | uint32 |
| Header | UTF-8 JSON: `{"format":1, "count":N, "sources":[…], "baked":"…", "filters":"…"}` |
| Records | N records, below |

Each record is one flowline, digitised **from upstream to downstream**:

| Field | Type | Meaning |
| --- | --- | --- |
| `n` | uint32 | Vertex count (≥ 2) |
| `width` | float32 | Channel width in metres (≥ 1) |
| `depth` | float32 | Channel depth in metres below the water surface, at the centre (≥ 1) |
| `flags` | uint32 | Bit 0: intermittent. Bit 1: artificial path (a line through a lake or a wide river; the mod skips these where the area raster already has water). Bit 2: derived: a small creek not in NHD, traced on the DEM where at least 4 ha drains and kept from the first point the National Wetlands Inventory confirms (a riverine polygon within ~25 m, more than ~50 m from an NHD line) or where at least 20 ha drains (`tools/baker/derived.py`; its width is 1 to 3 m and its depth 1 m); the world setting "Unmapped creeks" leaves these out. Bit 3: an artificial path through a lake or reservoir (NHD waterbody FType 390 or 436 under the middle of its vertices): the mod keeps its water still, where a path through a river area gives that river's flow direction (bakes without this bit: a path whose surface falls less than 0.2 m/km end to end counts as a lake). Other bits are 0. Lines run downstream; the mod takes their direction as the water's. |
| vertices | n × (float64 lat, float64 lon, float32 surface) | `surface` is the water-surface elevation in metres (vertical datum as the `elev` layer), never rising downstream, at or below the ground under it |

Vertices are densified so no two consecutive vertices are more than 30 m apart.

**Stream snap (baker 0.8, `tools/baker/snap.py`; `bake.py --no-snap` skips it).** NHD flowlines are generalised, so a stretch can run straight 15 to 30 m off the creek it stands for, and the mod would carve a slot there. Where the lidar detail (`.rwd`) shows the ground, a post step moves each line's vertices onto the channel the lidar shows, and drops the stretches where it shows none. A channel is a local minimum across the line within 20 m of it that stands at least 0.3 m under the ground 14 m either side; the track along the line is chosen by dynamic programming, not point by point (docs in the module). Gaps of up to 30 m with a channel on both sides are bridged; longer ones split the line. Only points at least 45 m inside the detail's coverage, and not in a lake or river area, change; artificial paths, lake paths and lines wider than 12 m are left alone, and so is every line off lidar ground (byte for byte). Vertices on a changed stretch are about 10 m apart (never more than 30 m); lines that met still meet at one place; surfaces never rise downstream and are not above the new ground. Run on a finished folder it rewrites the per-cell `.rwl` files that hold a changed line and coverage.json's `waterLines` entry, and adds `"streamSnap": {"snapVersion", counts, "params"}` to coverage.json (a folder with it is not snapped again without `--force`) and `"streamSnap": "1.0"` to each rewritten file's header. A line split by a dropped stretch keeps its id for the first piece; each later piece takes the next free id (from `total` up), so a file's ids can pass the header's `total`, which is left as baked. No OpenStreetMap data is read.

### Points: `water-points.rwp`

Mapped waterfalls and rapids from NHDPlus HR (public domain): FType 487 (waterfall) and 431 (rapids) in the NHDPoint, NHDLine and NHDArea layers. Lines give a point every ~10 m; areas give their centroid plus an interior grid every ~20 m; points of the same kind within 15 m of each other are merged. Points outside the baked coverage (or in its edge ramp, or in the sea) are dropped. Little-endian.

| Part | Type | Meaning |
|---|---|---|
| magic | 4 bytes | `RWP1` |
| header length | uint32 | Length of the JSON header in bytes |
| header | UTF-8 JSON | `{"format":1,"count":N,"sources":[…],"baked":"…","kinds":["waterfall","rapids"]}` |
| records | N × 24 bytes | `uint8 kind` (index into `kinds`), `uint8` reserved, `uint16` reserved, `float64 lat`, `float64 lon`, `float32 surface` |

`surface` is the water-surface elevation in metres (vertical datum as the `elev` layer): taken from the nearest water-line vertex within 40 m, else from the `wsurf` value under the point, else the DEM elevation.

### Areas: the `wsurf` layer

Lakes, ponds, estuaries and rivers wide enough to be mapped as areas (NHD waterbodies and areas, plus National Wetlands Inventory ponds and lakes with standing water most of the year: water regimes F, G, H and K; NHD wins where both are) go in a second int16 layer, `wsurf`, in the **same `.rwc` cells**. It has the same grid and the same 0.25 m scale as `elev`.

- **Value:** the water-surface elevation in metres where the sample is inside a water area; nodata elsewhere.
- **Bed:** the `elev` layer under a `wsurf` sample is the **bed**, already lowered by the baker. The baker sets the bed to `min(elev, surface − depth)`, with depth growing from 1 m at the shore to `min(10 m, 1 + 0.05·distance to shore)` inside. In tidal water (below), baker 0.4 and later use a gentler depth, `min(3 m, 0.5 + 0.02·distance to shore)`, and the Coastal Relief Model's bed wherever that is deeper (its channels). Tidal water is water joined to the open sea through water whose surface is at most 5 m (baker 0.6; before, any water joined to the sea, so a whole river system such as the Columbia counted), so rivers above the tide get the ordinary depth.
- **Salt water:** areas whose surface is at most half a metre over the mod's sea (`TerrainModel.SaltBelow`: ≤ 2.1 m NAVD88 in new worlds, ≤ 1.5 m in worlds whose sea is at 1.0 m) and that connect to the sea (estuaries, tidal sloughs) are salt water. The baker (0.6) calls water tidal only when it joins the open sea through water at or below 5 m, so a river is salt only in its tidal reach. Streams drawn from lines are salt up to the sea's surface itself.

**Lake beds from bathymetry.** Where a lake has a published survey, the bed is the survey's, not the synthetic one above. `python tools/baker/lakebed.py CELLS` (after the bake; table of lakes in `tools/baker/lake-bathymetry.json`: name, source grid, the lake level the survey assumed, citation, licence, bbox) rewrites the `elev` layer under that lake's `wsurf` samples: bed = baked surface at the sample − (assumed level − surveyed elevation), so the survey's own vertical datum does not matter. The survey is averaged over each 10 m sample from its own grid. The bed is never above the baked bed or above surface − 1 m. Where the survey has no data (the shallowest metres), the baked bed eases into the survey's over `blendM` (40 m) with a smoothstep, so there is no step; `wsurf`, and so the shoreline, is unchanged. Only the tiles that change are re-encoded. The header gets `lakebedVersion` (`{"crater-lake": "1.0"}`; a cell with the lake's id is skipped, so a second run changes nothing; a fresh bake starts over), the citation joins `sources`, and coverage.json has `"lakeBathymetry": [{"name", "citation", "licence", "cells"}]`. Crater Lake (USGS DDS-72, Gardner and Dartnell 2001, 2 m multibeam of 2000, assumed level 1882.6 m) goes from 10 m deep to 593.5 m, with Wizard Island and the Merriam Cone standing on the floor. The mod needs no change for it: depths are 1:1 for fresh water, and the world's height is sized for the data's highest ground.

## Roads (format 1, trial): `roads.rwr`

Roads and railways from OpenStreetMap, written by the baker's roads step (`tools/baker/roads.py`) into the cells folder. This file is an **ODbL 1.0 derivative database** (docs/DATA-LICENSES.md): it is kept apart from the cells, never merged into them. The mod reads it only when the world has "Roads" or "Railways" on. Everything is little-endian.

| Part | Contents |
| --- | --- |
| Magic | 4 bytes: `RWR1` |
| Header length | uint32 |
| Header | UTF-8 JSON: `{"format":1, "count":N, "sources":[…], "licence":"ODbL-1.0", "attribution":"© OpenStreetMap contributors", "baked":"…", "classes":[…], "surfaces":[…], "flags":{…}, "filters":"…"}` |
| Records | N records, below |

| Field | Type | Meaning |
| --- | --- | --- |
| `n` | uint32 | Vertex count (≥ 2) |
| `class` | uint8 | 0 motorway, 1 trunk, 2 primary, 3 secondary, 4 tertiary, 5 link (ramps), 6 residential, 7 unclassified, 8 service, 9 track, 10 rail |
| `surface` | uint8 | 0 asphalt, 1 concrete, 2 paving, 3 gravel, 4 dirt, 5 grass, 6 ballast (railways) |
| `flags` | uint16 | Bit 0: bridge. Bit 1: tunnel. Bit 3: ford. Bit 4: unreviewed TIGER import. Bit 5: private access. Bit 6: approach: built up by the baker to meet a level bridge (the mod lets it stand up to 40 blocks above the ground instead of 4) |
| `width` | float32 | Surfaced width in metres: OSM `width=`, else `lanes` × 3.5 m plus shoulders, else by class |
| vertices | n × (float64 lat, float64 lon, float32 z) | `z` is the road's own height in metres (datum as `elev`): the DEM along the way, smoothed and held to a per-class maximum grade. Bridges are level, at the higher of their two ends (the height of the road joining there, or the DEM); the roads at the lower end are raised to meet the deck, falling away at their maximum grade, as far along the joining ways as that reaches (flag bit 6). Tunnels: a straight line from one end of the chain of ways that make them up to the other. Bridge chains over 3 km, or over 300 m on service roads and tracks, are taken as mistagged and baked as ordinary roads |

A way is split into several records where it leaves the usable area (outside the coverage, in the sea, or in the coverage's edge ramp). Vertices are simplified in 3D (0.4 m across, 0.25 m in height) after being sampled every ≤ 8 m.

**In the mod:** the ground under a road is set to the road's height (at most 4 blocks of cut or fill), and slopes back to the ground beside it over 1.5 blocks per block of difference. The top block becomes the surface: `realworld:roadsurface-asphalt`, `-concrete`, `-gravel` or `-ballast`, vanilla `stonepathfullblock` for paving, and vanilla `packeddirt` for dirt. Grass tracks are graded but keep their grass. Railways are a bare ballast bed, with no rails (a hundred years on they are gone). Bridges get a deck at their height: the road's surface over concrete (paved roads) or aged planks (others and railways), a concrete parapet or log rail along the edges of road bridges at least 3.2 m wide, and piers down to the ground or the bed every 16 (concrete) or 8 (timber) blocks, never onto a road below. Tunnels are bored from their floor up 5 blocks (6 for railways), with a concrete roof on paved ones; where a block or less of ground is left above, they become an open cut. Tunnels under water are left out. Roads stop at lakes and wide rivers. A hundred years on (PLAN.md "Ruins at 100 years": worn but clear), part of each road has broken up into grassy soil or loose gravel, where plants, the odd shrub and now and then a tree grow; trees keep 3 blocks back from the edge of every road but tracks and railways, and only about a third of the spots 3 to 6 blocks out grow one, so the crowns beside a street leave it open; leaves hanging over a street are cut back to 7 blocks over it (not around a trunk that stands on the road).

## Buildings (format 1, trial): `buildings.rwb`

Building footprints from OpenStreetMap, written by the baker's buildings step (`tools/baker/buildings.py`) beside `roads.rwr`, from the same Geofabrik extract. This file is an **ODbL 1.0 derivative database** (docs/DATA-LICENSES.md): it is kept apart from the cells and from `roads.rwr`. The mod uses it for optional ruins. Everything is little-endian.

| Part | Contents |
| --- | --- |
| Magic | 4 bytes: `RWB1` |
| Header length | uint32 |
| Header | UTF-8 JSON: `{"format":1, "count":N, "sources":[…], "licence":"ODbL-1.0", "attribution":"© OpenStreetMap contributors", "baked":"…", "classes":[…], "flags":{…}, "filters":"…"}` |
| Records | N records, below |

| Field | Type | Meaning |
| --- | --- | --- |
| `n` | uint32 | Vertex count (≥ 3) |
| `class` | uint8 | 0 house, 1 apartments, 2 commercial, 3 industrial, 4 farm, 5 civic, 6 other (OSM `building=` value; `yes` is other, unless the same polygon has `amenity=` (a school, church, fire station and the like: civic; a restaurant, bank, fuel station and the like: commercial), `shop=` or `office=` (commercial)) |
| `levels` | uint8 | OSM `building:levels`, rounded, 0 to 60; 0 unknown |
| `flags` | uint16 | Bit 0: levels tagged. Bit 1: height tagged. Bit 2: tagged as ruins or abandoned. Bit 3: from Microsoft US Building Footprints (below) |
| `height` | float32 | OSM `height=` in metres (feet converted); 0 unknown |
| vertices | n × (float64 lat, float64 lon) | The outer ring only, not closed (the last vertex is not repeated) |

Footprints under 12 m² are left out, rings are simplified to 0.3 m, and a building is kept when its centroid is inside the usable area (not in the sea or the coverage's edge ramp). Multipolygons are split into one record per polygon.

**Gaps filled from Microsoft US Building Footprints** (ODbL 1.0, © Microsoft; the whole-state file, `--ms-state Oregon`; `--no-ms-buildings` leaves them out): a Microsoft outline that touches or overlaps any OSM building polygon is dropped, so OSM always wins; the rest are added as `building=yes` with flag bit 3. Such an outline takes `amenity=`, `shop=` or `office=` from an OSM point inside it or within 6 m (GNIS schools, churches and post offices are amenity points), and its class from those as above; otherwise it is `other` and the mod treats it by size. The header's `sources` lists both, and `attribution` reads "© OpenStreetMap contributors; © Microsoft (US Building Footprints)".

## Building uses (format 1): `<state>.rwu`

What some of the footprints were: petrol station, supermarket, school and so on. Unlike everything else here it is no part of the map data: the three files (1.3 MB together) ship in the mod, `assets/realworld/config/uses/`, because they are needed only for other mods' ruin loot (docs/RUINLOOT-CONTRACT.md) and the published cells need no new download. ODbL 1.0, as the footprints.

| Part | Contents |
| --- | --- |
| Magic, header length | 4 bytes `RWU1`; uint32 |
| Header | UTF-8 JSON: `format`, `state`, `source`, `licence`, `attribution`, `baked`, `units` (steps in a degree, 100000), `kinds` (names; a kind's place is its bit), `count` (points in the file), `counts` (by kind) |
| Data | one zlib stream; for each 1° cell int8 lat0, int16 lon0, uint32 n, then n latitudes (varints, each the step from the one before; rising), n longitudes (3 bytes each) and n sets of kinds (varints, bits). A point is at `lat0 + (u + 0.5) / units`, `lon0 + (v + 0.5) / units` |

- **One point inside each building**, not its feature id, so the files fit any bake of the footprints: the mod takes the points that lie inside a footprint (`src/Terrain/BuildingUses.cs`). Files are read only when an installed mod's loot names one of these kinds, or by `/rw townqa`.
- **Made by** `tools/baker/uses.py STATE --cells BAKE --cache CACHE` from the cached Geofabrik extract and the baked `.rwb` files (about 1.5 minutes a state, California 5; 20 to 60 s once the extract has been read). A tagged building outline gives its own footprint its kinds; tagged grounds (a school's, a hospital's, a base's) give them to every building on them but homes, and on a base also not to untagged buildings of up to 400 m², which are mostly housing; a tagged point gives them to the smallest footprint around it, or else to the nearest within 10 m (30 m for a petrol station, often mapped at its pumps) that is no home or shed.

## Per-cell feature files (format 2): `<cell>.rwl`, `.rwp`, `.rwr`, `.rwb`

From baker 0.5 the water lines, water points, roads and buildings are written one file per 1° cell, named like the cells (`n44w124.rwl`, `n44w124.rwp`, `n44w124.rwr`, `n44w124.rwb`), so a server can hold just the cells its world needs. `tools/baker/cellsplit.py split` cuts an older bake's whole files into them without any download; `bake.py --whole-lines` still writes the whole files. The mod reads the cell files when the folder has any of a kind, and otherwise the whole file (format 1, above), so existing installs keep working.

- **Nothing is clipped.** A feature goes, whole and unchanged, into **every cell its bounding box touches** (a line from n44w124 into n45w123 is in n44w124, n44w123, n45w124 and n45w123). A point goes into the one cell it lies in (`floor(lat)`, `floor(lon)`).
- **Feature id:** each record is led by its id, the record's place in the whole bake's file (0 for the first), and its length. A file's records are in rising id order.
- **Reading (on demand):** the mod does not read the files at world start. A query for a block rectangle (a chunk, a command, a site check) loads the 1° cells whose degree square touches the rectangle widened by 192 blocks (320 for footprints, about 470 for stream mouths), and keeps them in a shared cache (`FeatureCache`, src/Terrain/FeatureCells.cs) of at most `FeatureCacheMb` (ModConfig/realworld.json, default 1536; env `REALWORLD_FEATURE_CACHE_MB` overrides it), dropping the least recently used cells that were not touched in the last 20 s. A cell's store keeps the segments or footprints of its file whose lat/lon box touches the cell (a feature that crosses edges is in each file it touches, with the same key in each). Keys (data folder, feature id, place along the feature) give the order the whole bake's file would; a query takes the segments of the 64-block buckets over its rectangle bucket by bucket, in key order, each once, so the same query gives the same segments in the same order whichever cells happened to be loaded before, or whether a cell was dropped and read again. Streams and roads are held as chains (each vertex once, per run its class, width and key), footprints as one outline array; nothing is an object per line.
- **Stream mouths** (`WaterLines`, the extension of a line that ends on dry ground near the sea) are worked out per cell, for the lines that end in it, from the segments within `MouthReach` of the line's end (neighbouring cells included), the first time a query is near them; the result is the same as working them out over the whole file. Where a line starts (to tell a line that flows on from one that ends) is kept per cell.
- **Dry washes** (new worlds, `WorldParams.StreamRules` 1): an intermittent (bit 0) or derived (bit 2) line, not a path through a lake or river (bit 1), whose middle gets less than 400 mm of rain a year (`WaterLines.DryRainMm`; the `ppt` layer of `.rwk`) is a channel without water. Its bed is cut a block or more into the ground and laid with the local rock's sand and gravel (`TerrainPass.LayWashes`). Running water wins where both cover a column, a stream's bank stands across a wash that meets it, and beside a lake, pond or wide river the bed is level with the water, so nothing runs out into a wash. The joins of such a line are dry too. Without climate data, and in worlds made before, every line holds water.
- **Stream joins** (`src/Terrain/StreamJoins.cs`): a line that ends on dry ground, not on another line, in a lake or river area or at the sea, is carried on over the ground to the next water within `JoinReach` (200 blocks). Such ends are common: the stream snap (above) drops stretches where the lidar shows no channel, and derived creeks stop some 15 to 30 m short of the NHD line they run to, or where the valley floor is flat. The way is the cheapest on a 4-block grid: down the steepest slope, at most 1.5 m above the end's water, to the first stream (its water at most 0.5 m above the end's), lake, wide river or sea (a lake's surface is held to the same half metre); its water never rises, keeps to the ground down to the surface of the water it runs into, and is dropped where it would stand more than 1.5 m over a dip on the way (`JoinMaxDamM`). An end with nothing in reach stays (a creek that sinks into a desert flat), and so does one carried to the sea as a mouth. Joins are worked out per tile of 1,024 blocks when a query is near (about 2 ms each), from the data's lines only, never from other joins, so they do not depend on the order in which land is made. They are the mod's work: the data files are unchanged, and older worlds get them in new chunks.
- **Not from the file order any more:** ruin randomness is seeded by the footprint's feature id (and data folder), not by its place in a loaded list; segment ties are broken by key. `/rw data` prints what is in memory (cells and MB per kind, peak, loads, drops) instead of whole-file fingerprints.
- **Layout:** the same magic as the format 1 file of the kind (`RWL1`, `RWP1`, `RWR1`, `RWB1`), the uint32 header length and the UTF-8 JSON header, then the records:

| Part | Contents |
| --- | --- |
| Header | The whole file's header fields (sources, licence, attribution, classes, surfaces, kinds, filters…), with `"format": 2` and `"cell": "n44w124"`, `"lat0"`, `"lon0"`, `"count"` (features in this file), `"total"` (features in the whole bake), `"bakeId"` (the first 16 hex digits of the whole file's SHA-256: cell files from different bakes must not be mixed, and the mod warns when they are), `"records"` (a reminder of the layout) and `"bakerVersion"`. The water lines' header adds `"lakeMarks"`: whether the bake marks lake paths (flag bit 3) at all, since the mod reads level paths differently without it and a cell may hold none |
| Records | per feature: uint32 id, uint32 length in bytes, then the format 1 record exactly as in the whole file (a water point's 24 bytes; a line's, road's or footprint's head and vertices) |

## Vegetation (format 1, trial): `<cell>.rwv`

One file per 1° cell, beside the `.rwc` files, written by the baker's vegetation step (`tools/baker/vegetation.py`). Public-domain data (LANDFIRE, USGS and USFS), so it can sit with the cells. It holds one **vegetation class** per sample: what the place would look like about 100 years after people (docs/VEGETATION.md "Classes"). It is a sibling file, not an `.rwc` layer, because its grid is coarser (LANDFIRE's own 30 m) and its values are uint8 class ids, which `.rwc` layers (int16) do not carry. Everything is little-endian.

| Part | Contents |
| --- | --- |
| Magic | 4 bytes: `RWV1` |
| Header length | uint32 |
| Header | UTF-8 JSON: `{"format":1, "lat0":44, "lon0":-124, "samplesPerDegree":3600, "tileSize":360, "tilesPerSide":10, "nodata":0, "classes":{"1":"water", …}, "sources":[…], "baked":"…", "bakerVersion":"…"}` |
| Tile index | 100 entries, tile order as for `.rwc` (row 0 north, `tr · 10 + tc`), each 12 bytes: uint64 offset from the start of the file, uint32 compressed length |
| Tile data | zlib (RFC 1950) streams of 360 × 360 uint8 values, row-major, row 0 north, column 0 west. A tile whose samples are all 0 has length 0 (offset 0) |

- **Grid:** 3,600 samples per degree (1 arc-second, about 30 m), on the same lat/lon lattice as FORMAT.md's main grid but a third as fine: sample row `i` and column `j` of a cell are centred at `lat = lat0 + 1 − (i + 0.5)/3600` and `lon = lon0 + (j + 0.5)/3600`; a global index is `I = floor((90 − lat) · 3600)`, `J = floor((lon + 180) · 3600)`. Each sample is the nearest LANDFIRE pixel (EPSG:5070, 30 m) to its centre.
- **Value:** the class id (1 to 90, with gaps; the table is `assets/realworld/config/vegetation-classes.json`, and the header's `classes` maps id to key). **0 is no data**: outside LANDFIRE's coverage or the offshore sea.
- **Only the cells the bake touches have a file**, as for `.rwc`. coverage.json has a `"vegetation": {"cells": [{"name", "bytes", "sha256"}], "classes": N, "samplesPerDegree": 3600}` entry.
- **How a class is chosen:** from LANDFIRE LF2025 Existing Vegetation Type (EVT) and LF2020 Biophysical Settings (BpS), plus LF2025 Existing Vegetation Height (EVH) to mark tall old forest (the `*_old` class variants), through the rules `tools/baker/crosswalk-bps.csv` and `crosswalk-evt.csv` (`vegetation-crosswalk-oregon.csv` is the generated table of every EVT × BpS pair in Oregon). Where BpS is water, barren, ice or has no value, the nearest sample with a usable BpS gives it. Source files: whole-CONUS full-extent zips from landfire.gov, clipped once to Oregon's bounding box (`tools/baker/source_landfire.py`).
- **Bake:** part of the normal bake (skip with `--no-vegetation`); `bake.py --center … --radius-km … --vegetation-only` writes only these files and the coverage.json entry into an existing folder, keeping the first `coverage.json.bak`. In the mod: `src/Terrain/VegetationMap.cs`.

## Surface (format 1): `<cell>.rws`

The coast's own ground, written by the baker's surface step (`tools/baker/surface.py`, after the cells are in place; baker 0.7). Same layout as `.rwv` (magic `RWV1`, header, tile index, zlib tiles of uint8) on the cells' own grid: `samplesPerDegree` 10800, `tileSize` 540, `tilesPerSide` 20, so sample `(i, j)` of a cell is the `.rwc` sample `(i, j)`. Only cells with coast have a file; tiles away from the coast are empty (length 0).

- **Values:** 0 nothing (the mod's ordinary soil), 1 `sand` (open beach and dune sand), 2 `rock` (bare rock: sea cliffs, wave-cut shores, the sides of sea stacks), 3 `rocktop` (the flat top of a sea stack: soil and grass, no trees), 4 `awash` (a speck of surf the DEM took for land, up to 4 samples, no higher than 3 m, that WorldCover sees as water: the mod puts the sea over it; surfaceVersion 1.2), 5 `shoresand` and 6 `shorerock` (sand and rock within 150 m of the sea and no higher than 4 m: the foreshore; surfaceVersion 1.3; from 1.4 also any other ground there within 500 m of open water but trees and built-up land, so no grass grows where the surf washes, while an estuary's salt marsh keeps its plants; from 1.5 trees too (WorldCover's 10 m pixels at a forested headland's foot take in the low rock shelf before it), and washed ground that is rough is `shorerock`, not `shoresand`). On the foreshore, where the top block lies between the sea's surface and high water (one block over the sea's top water block for sand, two for rock: mean high water is about 0.5 m over the sea's surface of new worlds at Newport), the mod makes the top two blocks of sand `realworld:wetsand-limestone` (vanilla's sand texture at 0.68 of its brightness, from Sentinel-2 over the wet beach; `tools/assets/make_wetsand.py`) and gives rock vanilla's barnacles (on top and on the faces of the step down to the sea) and, on a tenth of its columns where all four sides hold water, a tide pool a block deep, some with a sea star. The tide itself does not move. The header's `classes` maps them.
- **How:** within 5 km of the real sea (ground below the sea surface or tidal water, where ESA WorldCover sees water too, so the inland edge ramp is no coast), WorldCover's "bare / sparse vegetation" is sand unless steeper than 40°, higher than 100 m or rough on the shore itself (wave-cut rock); the shore strip (within 300 m of the sea, up to 6 m high) that WorldCover calls water is wet beach or, where rough, rock; untreed ground steeper than 40° within 300 m of the sea is rock; land up to 20 ha cut off by the sea and at least 4 m high is a sea stack (rock where steeper than 25°, `rocktop` where flatter), and so is a rock of that size standing at least 4 m above an 8 m shelf with the sea within 25 m of half its foot and under half tree-covered (at 10 m the DEM joins Heceta Head's rocks to the headland); smaller land cut off by the sea near open water (up to 0.5 ha, any height) is rock within 150 m of other rock. The baker's sea is the mod's: ground more than a quarter metre under the sea's surface (`TerrainModel.Halves` < 0), or water at most `SALT_MAX_M`; ground flush with the water is land and gets a class (surfaceVersion 1.4). In the game the classes' edges are moved outwards up to 4 blocks by smooth noise (over unclassed ground only, so the sea's side never pulls the sand back from the water), `shoresand` reaches 2 blocks further over unclassed ground (land flush with the water between two 10 m samples the baker took for sea), soil next to rock thins out over 4 blocks (at most distance − 1 blocks of it), no tree grows within 4 blocks of any class, and no plant on sand or bare rock (a patch spreading from the ground beside it included; shells, driftwood and stones still lie there). Tidal rivers and narrow bays are sea in the game but no coast: away from the 300 m shore strip, bare ground is sand, and land a sea stack, only within 5 km of open water (sea at least 1.5 km from any land: the ocean and the Columbia's mouth), so Portland's port lots and the Columbia's islands keep their soil and trees. The numbers are in `surface.py`; they were checked against Sentinel-2 at Heceta Head, Yachats, Seal Rock, Waldport and the dunes south of Heceta Head.
- **Header:** as `.rwv`, plus `attribution` (the CC BY 4.0 credit, docs/DATA-LICENSES.md) and `surfaceVersion`. coverage.json has `"surface": {"cells": [{"name", "bytes", "sha256"}], "samplesPerDegree": 10800, "classes": {…}, "licence": "CC BY 4.0", "attribution": "…"}`.
- **Bake:** part of the normal bake (skip with `--no-surface`); `python tools/baker/surface.py CELLS` writes only these files and the coverage.json entry into an existing bake folder. WorldCover tiles (3° × 3°, about 20 MB) are downloaded whole, only for the windows that have sea.
- **In the mod:** `src/Terrain/VegetationMap.cs` (`LoadSurface`) reads them; `src/Worldgen/SurfacePass.cs` turns a sand column's soil into sand (`game:sand-limestone`, at least 4 blocks) and a rock column's soil into the rock under it, after vanilla's soil and the running water, and keeps trees and shrubs off all three; `SurfaceResources` keeps plant patches off sand and rock (shells, driftwood and stones still come).

## Detail (format 1): `<cell>.rwd`

Lidar where it shows what the 10 m DEM rounds away: sea cliffs, canyon walls, crater rims, rock formations. Written by the baker's detail step (`tools/baker/detail.py`, before the surface step; baker 0.8). Only cells with detail have a file.

- **Layout:** the `.rwc` layout exactly (magic `RWC1`, header, tile index, zlib tiles), with one int16 layer, `dz` (encoding `delta2`, "Tile encodings" above), on a finer grid: `samplesPerDegree` 97,200 (1/9 arc-second: 9 detail samples per 10 m sample each way, nested in it), `tileSize` 540, `tilesPerSide` 180. Each tile is about 620 × 440 m. Sample `(I, J)` is centred at `lat = 90 − (I + 0.5)/97200`, `lon = −180 + (J + 0.5)/97200`. Only tiles with detail are stored; the rest have length 0.
- **Value:** metres to add to the `elev` layer as the mod samples it (`CellStore.Sample`, Catmull-Rom), at `scale` 0.1 (±3,276 m): about the lidar's own vertical accuracy (around 10 cm on open ground), and a fifth of the game's half block. `detailVersion` 1.0 files have 0.05 m steps stored plain; the reader takes both. 0 and nodata both mean nothing to add. The mod adds it bilinearly (`CellStore.SampleOffset`) in `TerrainModel.ElevationAt`, so everything that reads the ground (terrain, water, roads, sites) sees the lidar.
- **How:**
  - The lidar is resampled onto the grid: averaged from finer data, bilinear otherwise. Where datasets overlap, the first one listed wins.
  - The offset is the lidar less the 10 m ground at each sample, computed with the mod's own sampler, so the game's ground is the lidar's to within 0.05 m.
  - It is faded to 0 over `featherM` (20 m) towards any sample without detail: no lidar, outside the selection, or outside the coverage. The ground never steps at the lidar's edge.
  - Lidar DEMs show water as a flat surface at the flight's water level. Where the lidar is below `seaLineM` (1.35 m: the sea's surface in new worlds, less the quarter metre that rounds to sea) and the 10 m ground is lower still, the 10 m ground stays, so the lidar's water never raises the sea floor. Lidar land below the sea line still lowers the ground. Worlds with the old 1.0 m sea get the same offsets.
  - Under a lake or wide river (wherever the mod reads a `wsurf` value), the lidar is never above the baked bed: the lidar shows the water's surface, so without this rule the offset would lift the bed back up to it. The bed keeps its baked or surveyed depth (Crater Lake's floor, from "Lake beds from bathymetry" above).
- **Which places:** by default, only where the 10 m data hides block-scale detail, scored by `tools/baker/detail_need.py` (steepness, local relief, mapped cliffs, bare rock and lava, the coast), plus a hand list. The lidar tiles come whole from the public datasets (`tools/baker/source_lidar.py`).
- **Any state:** the whole step follows the bake's state (coverage.json `region.state`, or `--state`). `detail_need.py` takes the state's Geofabrik extract and its hand list (`detail-landmarks.json` for Oregon, `detail-landmarks-<state>.json` named in `tools/baker/detail-states.json` for the others); `lidar_index.py --state NAME` builds the state's catalog of public lidar (NOAA Digital Coast tile indexes, USGS 3DEP 1 m footprints, intersected with the state's Census outline on this PC); `source_lidar.py --state NAME` plans, fetches and prunes with the state's settings (shoreline sets, coarse sets, datasets and owners never used). The files of a state other than Oregon carry its tag (`detail-need-washington/`, `lidar/plan-washington.json`, `lidar/sources-washington.json`); the tiles share one folder, so a tile two states use is fetched once. Nothing but whole-state, national or fixed-tile files is ever downloaded: no request names an area or a place.
- **The surface step** (`.rws`) uses the elevation plus the detail's mean over each 10 m sample, so its classes follow the ground the game builds.
- **Header:** as `.rwc`, plus `detailVersion`, `seaLineM` and `featherM`. Its `sources` lists the lidar datasets used in the cell. coverage.json has `"detail": {"cells": [{"name", "bytes", "sha256", "tiles"}], "samplesPerDegree": 97200, "detailVersion", "sources", "datasets": [{"name", "citation", "licence"}]}`.
- **In the mod:** `src/Terrain/DetailDem.cs` holds a `CellStore` over the `.rwd` files, keeping at most 192 decoded tiles (about 110 MB).

## Geology (format 1): `<cell>.rwg`

The real surface rock, written by the baker's geology step (`tools/baker/geology.py`, after the cells are in place). Same layout as `.rwv` (magic `RWV1`, header, tile index, zlib tiles of uint8): `samplesPerDegree` 3600, `tileSize` 360, `tilesPerSide` 10, on the lattice of "Vegetation" (sample `(i, j)` centred at `lat0 + 1 − (i + 0.5)/3600`, `lon0 + (j + 0.5)/3600`). Every sample of every cell is filled, the sea too; 0 is no data.

- **Values:** a class id; the header's `classes` maps it to a vanilla rock code (andesite, basalt, chalk, chert, claystone, conglomerate, granite, limestone, peridotite, phyllite, sandstone, shale, slate). Ids 1–13 are mapped bedrock. Ids 101–113 (header `fillClasses`) are the same rock as id − 100 where the map shows loose cover (alluvium, dunes, glacial, landslide, loess), water or ice: the rock of the nearest mapped bedrock sample.
- **How:** two sources, burned into one raster per cell, SGMC first and OGDC-7 over it. Inside Oregon the Oregon Department of Geology and Mineral Industries' Oregon Geologic Data Compilation, release 7 (OGDC-7, Franczyk et al. 2020, much finer than SGMC) supplies the polygons; outside Oregon, and wherever OGDC-7 has no polygon, the USGS State Geologic Map Compilation (about 1:500,000, Horton et al. 2017) does. Both are reprojected to lat/lon and rasterized per cell. SGMC units get their rock from their lithology terms (MAJOR1–3, MINOR1–5, the unit's name; `geology.py` `classify_unit`; `tools/baker/geology-lithology.csv` lists every Oregon SGMC unit with its rock and area); OGDC-7 units from ThematicLithology, ThematicRockType, ThematicTerraneGroup and MapUnitName (`classify_ogdc`; `tools/baker/geology-lithology-ogdc.csv`; OGDC-7's "sediments" are loose cover and take the fill below). The rules below name SGMC's terms; OGDC-7's equivalents follow them ("ashflow tuff", "welded tuff", "tuff" and "airfall deposits" are `chalk`; John Day beds `claystone`; "turbidite" sandstone `sandstone`; "slope mudstone" `claystone`; serpentinite and ultramafics `peridotite`). Basalt and basaltic andesite are `basalt`; andesite and dacite `andesite`; tuff, ash-flow tuff and pumicite `chalk` (pale and soft-looking); rhyolite lava and granitic rocks `granite`; tuffaceous and John Day sediments, mudstone and claystone `claystone`; sandstone and graywacke `sandstone`; siltstone and shale `shale`; ultramafics and serpentinite `peridotite`; argillite `slate`; phyllite and schist `phyllite`. Fill is a nearest-neighbour fill inside a 0.1° window, falling back to a 1/720° statewide fill. Inside Oregon the fill takes OGDC-7's nearest bedrock. SGMC alone left small features unresolved (Smith Rock's tuff was the basalt around it, Heceta Head's basalt came from the fill); OGDC-7 maps both.
- **Header:** as `.rwv`, plus `fillClasses`, `fill`, `sources`, `attribution` and `rockVersion` ("1.2.1": 1.1 added WA/CA terms, 1.2 Oregon from OGDC-7, 1.2.1 its review; `sources`, `attribution` and `licence` name both). coverage.json has `"geology": {"cells": [{"name", "bytes", "sha256"}], "samplesPerDegree": 3600, "classes": {…}, "fillClasses": […], "rockVersion": "1.0", "source": "…", "licence": "…", "attribution": "…"}`.
- **Bake:** `python -I tools/baker/geology.py CELLS --cache DIR [--only CELL …]` writes the files and the coverage.json entry into an existing bake folder (about 2 minutes for Oregon's 52 cells, 7.4 MB). `geology.py show LAT LON` prints the rock at a place.
- **In the mod:** `VegetationMap.LoadGeology` reads them; `src/Worldgen/RockPass.cs` replaces the rock blocks of each column from the surface down to the world's "Real rock depth" setting (10 blocks by default, 0 for off; the bottom wobbles by a quarter of it, at most 8 blocks) with `game:rock-<code>`, in the terrain pass right after vanilla's rock strata (GenRockStrataNew) and before the caves and soil, so the soil's sand and gravel, loose stones, slabs and ore hosts follow the real rock. Unit edges move up to 16 blocks by smooth noise. Below the real rock, and where there is no data, vanilla's strata stay. `/rw column` names the rock.

## Soil (format 1): `<cell>.rwo`

Texture and fertility of the ground, written by the baker's soil step (`tools/baker/soil.py`, after the cells are in place) from the USDA NRCS U.S. General Soil Map (STATSGO2). Same layout as `.rwv` (magic `RWV1`, header, tile index, zlib tiles of uint8): `samplesPerDegree` 3600, `tileSize` 360, `tilesPerSide` 10; 0 is no data (water, urban, outside the survey).

- **Values:** fertility (1 very low, 2 low, 3 medium, 4 high) + 4 × texture (0 loam, 1 sand, 2 gravel, 3 clay, 4 peat, 5 rock), so 1–24. The header's `classes` names them (`"10": "gravel-low"`).
- **How:** each map unit's components get a texture and a fertility score from the surface horizon (sand, silt, clay, coarse fragments, organic matter, pH and CEC of the top 25 cm), the depth to bedrock, drainage and the non-irrigated capability class, with penalties for Aridisols and for sand, gravel and rock; the score's cut-offs are 0.8, 2.3 and 4.8. Within a polygon the components are spread by their `comppct_r` shares in smooth noise patches of about 100–250 m. Peat is Histosols or 40 cm or more of organic horizon; rock is lithic bedrock within 30 cm, or rock outcrop, lava or badland. Over Oregon plus 15 km: very low 12 %, low 29 %, medium 50 %, high 8 %; loam 71 %, gravel 17 %, sand 5 %, rock 4 %, clay 3 %, peat 0.1 %.
- **Header:** as `.rwv`, plus `sources`, `attribution` and `soilVersion` ("1.0"). coverage.json has `"soil": {"cells": [{"name", "bytes", "sha256"}], "samplesPerDegree": 3600, "classes": {…}, "source": "…", "licence": "public domain"}`.
- **Bake:** `python -I tools/baker/soil.py CELLS --cache DIR [--jobs N] [--only CELL …]` (about 3 minutes for Oregon, 124 MB). It downloads the whole published state zips only (`wss_gsmsoil_<ST>`).
- **In the mod:** `VegetationMap.LoadSoil` reads them; `src/Worldgen/SoilPass.cs`, in the terrain pass after vanilla's soil and before the coast's surface, sets every soil block of a column (down to 12 blocks) to the survey's fertility, keeping its grass coverage (compost is left alone); sand puts the local rock's sand in the top 1–2 blocks where the grass is sparse; gravel goes under the soil, and in its top here and there where the grass is sparse; clay puts patches of blue clay 1–2 blocks down; peat goes on flat ground; rock leaves one block of soil and bare rock in patches on steep ground. The sample is the nearest 30 m one, moved up to 5 blocks by smooth noise. `/rwsoil LAT LON` prints the class and the column.

## Fire (format 1): `<cell>.rwf`

The forest's fire mosaic about 100 years after people (docs/PLAN.md: fires burn at their natural regimes, without suppression or human burning), written by the baker's fire step (`tools/baker/fire.py`, after the cells are in place). Same layout as `.rwv` (magic `RWV1`, header, tile index, zlib tiles of uint8): `samplesPerDegree` 3600, `tileSize` 360, `tilesPerSide` 10, on the lattice of "Vegetation".

- **Values:** 0 none (not forest, or unburned), 1 `regrowth_young` (a stand-replacing fire 0–30 years before the world's time), 2 `regrowth_mid` (30–100 years), 3 `real_burn` (a real high-severity burn of 1984–2025, or moderate severity in forest: 100–141 years old by then, mature with no old growth), 4 `open_frequent` (frequent low-severity fire keeps the stand open and park-like), 5 `mixed_patch` (mixed-severity patchwork). The header's `classes` maps them.
- **How:** the real burns are LANDFIRE Annual Disturbance 1999–2025 wildfire pixels with their MTBS (or RAVG/BARC) severity, plus the MTBS annual thematic burn severity mosaics of 1984–1998 (the years Dist lacks; USGS ScienceBase data release, one whole CONUS file per year; class 4 high, class 3 moderate; samples inside a "Prescribed Fire" perimeter of the MTBS burned area boundaries, and in no other perimeter, are left out; same 30 m Albers grid as LANDFIRE, so no resampling). The next 100 years are simulated from LANDFIRE BpS fire-regime attributes (`FRI_REPLAC`, `FRI_MIXED`, `FRI_SURFAC`, `PRC_*`): each forest sample's chance of a stand-replacing fire in 100 years is 1 − exp(−100/FRI), and a seeded two-octave value noise in global sample coordinates (rank-transformed to uniform, seed 20261208) decides which samples burn, so patches are deterministic and match across cell edges. Patch size grows with the interval (4.5 km lattice for 200+ years, 2.4 km for 80–200, 1.2 km below), and a second field gives the years since the fire. BpS with surface fire at least every 35 years making at least half its fires are `open_frequent`. Priority: real burn, then regrowth, then mixed, then open. Prairie, savanna and oak woodland, whose short intervals came from people's burning, get no simulated fire.
- **Header:** as `.rwv`, plus `fireVersion` ("1.1"; 1.0 had no 1984–1998 burns), `method`, `sources` and `attribution`. coverage.json has `"fire": {"cells": [{"name", "bytes", "sha256"}], "samplesPerDegree": 3600, "classes": {…}, "sources": […]}`.
- **Bake:** `python -I tools/baker/fire.py CELLS --cache DIR [--workers N] [--only CELL …]` (about 3 minutes for Oregon, 37 MB; the first run downloads the 27 yearly CONUS disturbance zips, the 15 MTBS mosaics of 1984–1998 (4 MB each) and the 374 MB MTBS boundaries zip).
- **In the mod:** `VegetationMap.LoadFire` reads them; `src/Terrain/FireMap.cs` (`FireEffects`) holds each class's factors on tree density, shrubs, saplings, understory and the young/mature/old size mix, applied per column in `VegetationPlacement`; classes 1 and 2 also draw a share of their stems from the vegetation class's pioneer group (`config/fire-pioneers.json`, docs/VEGETATION.md "Fire pioneers"); classes 1–3 also turn an old-growth class (51–53) back into its ordinary one. `/rwveg here` names the class.

## Climate (format 1): `<cell>.rwk`

One file per 1° cell, beside the `.rwc` files, written by the baker's climate step (`tools/baker/climate.py`, data from `tools/baker/source_prism.py`). It holds PRISM's 1991–2020 30-year normals as physical values; the mod turns them into vanilla's climate units (below). PRISM is not public domain: its terms let the data be freely reproduced and distributed, but any description of its use must name the PRISM Group, its URL and the date the data was accessed (docs/DATA-LICENSES.md). The header's `citation` carries that line. Everything is little-endian.

| Part | Contents |
| --- | --- |
| Magic | 4 bytes: `RWK1` |
| Header length | uint32 |
| Header | UTF-8 JSON: `{"format":1, "lat0":44, "lon0":-124, "samplesPerDegree":120, "layers":[{"name","type":"int16","scale","offset":0,"nodata":-32768,"units","meaning"}, …], "sources":[…], "citation":"PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed 5 Dec 2026", "baked":"…", "bakerVersion":"…", "climateVersion":"1.1", "seasons":{…}}` |
| Layers | For each layer in header order: uint32 compressed length, then a zlib (RFC 1950) stream of 120 × 120 int16 values, row-major, row 0 north, column 0 west |

- **Grid:** 120 samples per degree (30″, about 0.9 km north–south; PRISM's 800 m grid exactly). Sample row `i` and column `j` of a cell are centred at `lat = lat0 + 1 − (i + 0.5)/120`, `lon = lon0 + (j + 0.5)/120`; a global index is `I = floor((90 − lat) · 120)`, `J = floor((lon + 180) · 120)`. A real value is `stored · scale + offset`.
- **No gaps:** samples with no PRISM value (the sea, outside the lower 48) take the nearest sample that has one, so the coast's climate carries out over the sea. Nodata is declared but not used.
- **Only the cells the bake touches have a file.** coverage.json has `"climate": {"cells": [{"name", "bytes", "sha256"}], "samplesPerDegree": 120, "source": "…", "citation": "…"}`.
- **Bake:** part of the normal bake (after the cells are written, as it reads their elevation; skip with `--no-climate`); `bake.py --center … --radius-km … --climate-only` writes only these files and the coverage.json entry into an existing folder, keeping the first `coverage.json.bak`. `climate.py show <lat> <lon>` prints a point's values.

| Layer | Scale | Units | Meaning |
| --- | --- | --- | --- |
| `tmean` | 0.01 | °C | Annual mean temperature (PRISM 800 m annual normal, bilinear onto the grid), at the elevation `zref` |
| `tcold` | 0.01 | °C | Mean of the coldest month: `tmean` plus the 4 km monthly normals' coldest-month anomaly from their own annual mean |
| `twarm` | 0.01 | °C | Mean of the warmest month, likewise |
| `ppt` | 1 | mm | Annual precipitation (PRISM 800 m) |
| `pjja` | 1 | mm | June–August precipitation: `ppt` times the 4 km monthly normals' June–August share |
| `dtr` | 0.01 | °C | Mean daily range: the 4 km monthly normals' maximum minus minimum, averaged over the 12 months (climate 1.1) |
| `zref` | 1 | m | Mean ground elevation over the sample (the cell's `elev` layer, 90 × 90 samples, sea and nodata as 0): where `tmean`, `tcold` and `twarm` apply |

Source grids (whole-CONUS zips from data.prism.oregonstate.edu, clipped once to Oregon's bounding box, the zips then deleted): `prism_{tmean,ppt}_us_30s_2020_avg_30y` (800 m annual) and `prism_{tmean,ppt,tmin,tmax}_us_25m_2020MM_avg_30y` (4 km, months 01–12).

**The course of the year (`seasons`, climate 1.1).** Fitted once over every sample inside the bake's cells and written into each header and the coverage.json entry. A month's mean temperature is `tmean + h·(f(x) + (h − halfRefC)·g(x))`, with `h = (twarm − tcold)/2`, `x` the months since 1 January (0–12), and `f` (`temperature`) and `g` (`temperaturePerHalfC`) sums of harmonics `[k, a, b]` → `a·cos(2πkx/12) + b·sin(2πkx/12)` (harmonics 1–3, each divided by the damping a month's averaging gives it, so the curve's monthly means match). The day-night range is `dtr·(1 + d(x))`, `d` from `dayRange` (harmonics 1–2 of the median ratio of each month's range to the place's yearly mean). Over Oregon: coldest near 1 January, warmest in early August on the coast and late July inland (the `g` term), a fit of 0.47 °C RMSE to PRISM's monthly normals (vanilla's symmetric mid-January to mid-July curve with the same range: 1.8 °C, up to 4 °C in single months); the day-night range runs from 0.62 of its mean in December to 1.37 in August. `zref` takes a lake's or river's surface (`wsurf`) where there is one, not its floor, so a surveyed lake bed (Crater Lake, 594 m deep) leaves the climate above it alone.

### In the mod (`src/Climate/`)

`ClimateMap.cs` reads the files and `RealClimate.cs` writes every new map region's climate map from them, inside the data only (elsewhere the map is left as it is). A climate map pixel is a point every 32 blocks:

The world map's climate overlay (`src/Climate/ClimateOverlayServer.cs`, `src/Client/ClimateOverlay.cs`) samples `tmean` and `ppt` once per world over the whole map, at most 1,024 × 1,024 pixels of a multiple of 64 blocks (256 or more), and sends the planes to each joining player (`ClimateRaster` on the `realworld-climate` channel: ushort tenths of a degree over −30 °C and whole millimetres, 65535 = no data, row-differenced and deflated).

| Bits | Vanilla's meaning | Real World |
| --- | --- | --- |
| 16–23 | Temperature, 0–255 (°C = value / 4.25 − 20), at sea level | `round((tmean + 0.0065 · zref + 20) · 4.25)`: the annual mean brought down to sea level at the real lapse rate. Vanilla's readers cool it again by height, at the same rate in Real World worlds (`ClimatePatches`) |
| 8–15 | Rain, 0–255 | `ppt` through the table below. Real World worlds drop vanilla's extra rain with height and near sea level (`ClimatePatches`): the map's value is the rain |
| 0–7 | Geologic activity | Kept (vanilla's, for hot springs) |
| 24–31 | Unused (vanilla's lerps mask it off) | Half the year's swing, `(twarm − tcold)/2`, in 0.1 °C, 1–255; 0 means no data |

**Rain:** piecewise linear in the annual precipitation (`ClimateMap.RainTable`):

| mm a year | 0 | 200 | 300 | 500 | 800 | 1,100 | 2,000 | 3,500 | 5,000+ |
|---|---|---|---|---|---|---|---|---|---|
| rain | 0 | 40 | 65 | 100 | 145 | 170 | 188 | 200 | 205 |

Calibrated against vanilla's own climate envelopes (worldgen/treengenproperties.json), which put a Great Basin bristlecone pine at 40–80, savanna acacia at 80–140, a European English oak (600–900 mm) at 95–170, coast redwood and river birch at 180 and up, and tropical rainforest kapok at 185 and up; and against vanilla's plant tint map (environment/planttint.png), which is greenest at 170–195 and turns olive and brown above about 200 at temperate temperatures. A linear or exponential mapping that let the Coast Range's 3–4.5 m reach 230–255 would tint its forests olive-brown. Real World's own trial tree envelopes agree: western juniper 15–85 (high desert, 250–300 mm → 50–65), ponderosa pine 25–110 (350–600 mm → 74–115), Sitka spruce 150 and up (the coast, about 1.9 m → 187).

**Region mod data** (`realworld:climate`, synced to the clients with the region): two bytes per climate map pixel, the mean day-night range in 0.1 °C (0 = no data) and the summer drought, 0–255 (`1 − pjja / (6 mm/°C · max(twarm, 5 °C))`, clamped: the Willamette Valley about 0.6, the fog coast 0.1, the high desert 0.75, the Cascade crest 0). Regions generated before climate 1.1 get it when they load.

**The rain's seasons** (`RainSeason.cs`; region mod data `realworld:rainseason`, one byte per climate map pixel, 1 + 254 × `pjja / ppt`, 0 = no data; existing regions get it when they load). Vanilla rains by the yearly rain value alone, the same in every month. Here the rain of the month is the yearly figure (the rain value read back through the table) times `1 + (1 − 4 · share) · S(month)`, `S` western Oregon's shape (mean 0 over the year, −1 over June–August, so each place keeps its yearly rain and its own summer share). The share of wet hours is `0.32 · (mm a year at that rate / 3,800)^0.7`, and a table measured from vanilla's weather noise turns it into the rainfall that vanilla's `GetRainCloudness` needs (`ClimatePatches.SeasonalRain`, both sides). Alsea (1,700–1,900 mm, 4% in summer): about 33% of hours in December, 13% at the start of May, 2% in July (vanilla: 39% all year). Plants, trees, animals and the world map's rain labels still read the yearly value; `/rw climate` prints the twelve months. Outside the data vanilla's rain is left.

**The live temperature:** vanilla's (ModTemperature) is 65 °C × latitude/90° of season swing (32 °C at 44.5° N) on a symmetric mid-January to mid-July curve, and 18 °C between 4:00 and 16:00 on every dry day (5 °C in heavy rain), whatever the climate. An OnGetClimate handler on both sides, after vanilla's, sets it whole: the place's annual mean at its height, plus the season (the top byte's half range on the fitted curve; the clients get the curve in the world configuration, `realworldSeasons`), plus the day-night swing (vanilla's shape, the real range for the time of year; its monthly mean already averages in the wet days, so a storm does not shrink it further), plus vanilla's two weather noises (the same seeds). Outside the data it leaves vanilla's.

**Summer drought:** the client's grass (blocks on vanilla's `seasonalGrass` map) moves toward that map's late-autumn straw by the drought where the player is, times how far the dry season has come (from mid-June, full from mid-August to mid-October, gone by mid-November): two uniforms added to the colour-map shader (`ShaderTint`).

## Data release

The baked data is published as a release (docs/PLAN.md "Data distribution"): one zip archive per 1° cell holding all of that cell's files, plus `manifest.json`, made by `tools/release/package_data.py` from a bake folder (whole-bake feature files are cut per cell on the fly). A region bake (coverage.json has `region`, above) is one release of its own: Oregon, Washington and so on are published separately and installed together. The mod's server side downloads from one or several releases (src/Data/DataRelease.cs).

**Archive** `<cell>.zip`: the cell's `.rwc`, `.rwv`, `.rwk`, `.rws`, `.rwd`, `.rwg`, `.rwo`, `.rwf`, `.rwa` (ownership, region bakes), `.rwn` (basins), `.rwl`, `.rwp`, `.rwr` and `.rwb` (whichever it has), stored flat (no folders), the tiled layers stored (their tiles are zlib already) and the feature files deflated, plus the notices its files need: `LICENSE-roads.txt` with an `.rwr`, `LICENSE-buildings.txt` with an `.rwb`, `CREDITS-climate.txt` with an `.rwk` (docs/DATA-LICENSES.md). Entry times are fixed, so the same files give the same archive.

**Manifest** `manifest.json`:

```json
{
  "manifest": 1, "format": 2, "dataVersion": "us-or-2026-12-08", "description": "…", "bakerVersion": "0.8.0",
  "baked": "…", "created": "…",
  "region": {"id": "us-or", "name": "Oregon", "state": "Oregon", "bufferKm": 15.0},
  "coverage": {"region": {…}, "bounds": {…}, "elevMin": -101.0, "elevMax": 1250.75, "openSeaDepthM": 80.0, "bathymetry": {…},
               "waterLines": {"format": 2, "count": 93198, "bakeId": "…"}, "roads": {"format": 2, "count": …, "bakeId": "…", "licence": "ODbL-1.0", "attribution": "…"},
               "vegetation": {"classes": 48, "samplesPerDegree": 3600}, "climate": {"samplesPerDegree": 120, "source": "…", "citation": "…"},
               "geology": {…}, "soil": {…}, "fire": {…}, "ownership": {"allOwned": ["n44w124", …], "samplesPerDegree": 3600, "values": "…", "ownershipVersion": "1.0"}, …},
  "datasets": [{"name": "USGS 3DEP 1/3 arc-second DEM", "layers": ["cells"], "licence": "…", "notice": "…"}, …],
  "notices": ["CREDITS-climate.txt", "LICENSE-buildings.txt", "LICENSE-roads.txt"],
  "cells": [{"name": "n44w124", "file": "n44w124.zip", "bounds": {"south": 44, "west": -124, "north": 45, "east": -123},
             "bytes": 129649159, "sha256": "…", "rawBytes": …, "elevMin": -80.0, "elevMax": 1250.75,
             "layers": ["cells", "vegetation", "climate", "waterLines", "waterPoints", "roads", "buildings"],
             "files": [{"name": "n44w124.rwc", "layer": "cells", "bytes": …, "sha256": "…"},
                       {"name": "n44w124.rwl", "layer": "waterLines", "bytes": …, "sha256": "…", "count": 79711}, …,
                       {"name": "LICENSE-roads.txt", "layer": "notice", "bytes": …, "sha256": "…"}]}]
}
```

`manifest` is this schema's version and `format` the newest data format the release uses (2: per-cell feature files); a mod that reads less refuses the release. `dataVersion` names the release (default: the region id and the bake's date, `us-or-2026-12-08`; `bake-<date>` without a region): the mod does not mix two releases in one folder (cells of different bakes would leave seams at their edges); a second release of a region gets a folder of its own (see *Folders* and *Data pins* below). `region` (only for a region bake) is `{id, name, state, bufferKm}` as in coverage.json: it decides the folder the mod installs the release into. `coverage` holds the bake's own coverage.json fields that are not per cell, including `region` and the `ownership` entry's fields other than the per-cell list (`allOwned` and the rest); the mod copies them into the coverage.json it writes (the top-level `elevMax` sizes a new world's height, as for a bake of one's own). `package_data.py --cells-only n44w124,n44w123` packages just those cells (a test release). A cell's `layers` are the coverage.json keys of its files (`cells` for the `.rwc`), `notice` marks a licence file. Cells the bake does not reach (open sea beyond the coverage) have no archive; the mod treats them as open sea, as it does a missing `.rwc`.

**Download** (server or single player only, Real World worlds only; clients download nothing): `ModConfig/realworld.json` holds

- `DataBaseUrl`: one release's address (the folder with `manifest.json` and the archives), as before;
- `DataBaseUrls`: a list of release addresses, for example one per state: `{"DataBaseUrls": ["https://…/us-or/", "https://…/us-wa/"]}`. Both settings are used together, each address once; with neither set (the default: `DataBaseUrl` blank, the list empty) the mod uses the three published releases (`DataRelease.DefaultBaseUrls`); an old config's placeholder address (`TODO-owner`) counts as not set;
- `AutoDownload` (default true), `MaxAutoDownloadMB` (default 0, no limit: a start that would download more waits for `/rw data fetch`), `Attempts` (default 4) and `TimeoutSeconds` (default 60). `FeatureCacheMb` and `CacheTiles` are memory settings in the same file, not part of the download.

Status (2026-12-16): published at https://github.com/jeffreyhockema/VS-RealWorld-Data, releases `data-us-or-v1`, `data-us-wa-v1` and `data-us-ca-v1` (data versions `us-<id>-2026-12-16`).

On a world's start, before anything reads the data, the mod works out the cells under the world's map: the square of the map's half size (the radius plus 4 km, in whole regions) around the centre in the world's own projection, plus 4 km, since the climate and forest maps are written for every region of the map and not only inside the radius. It then goes through the releases one by one, each independently, and takes from each the cells under that square that the release has (a cell on a shared border is installed from both regions).

*Folders.* A release whose manifest has `region` installs into `cells/<region id>/`, with a coverage.json of its own (written as below, with the `region` and `ownership` entries and a `release` entry) and its own `release-manifest.json` and `.download/` staging folder; a release without a region installs into `cells/` itself, as before. The folder is known from the cached `release-manifest.json` (which records the address it came from), or from the manifest just fetched. A folder whose coverage.json has no `release` entry is a bake of one's own and is never downloaded into: a release that would land in it is skipped and logged, and a world whose every cell a bake of one's own in the root has asks the network for nothing. A folder whose installed `dataVersion` differs from the release's is not touched either (mixing would leave seams): a new release of a region installs beside the old one, into `cells/<region id>@<dataVersion>/` (0.940; before that the download was refused).

*Data pins (0.940).* Each world saves which release it reads for each region (`realworld-datapins` in the save: region id → `{DataVersion, BaseUrl}`), so its new chunks always meet its old ones. A world made before pins is pinned, at its first start with 0.940, to the folders older versions installed (`cells/<region id>/`); a new world is pinned to the releases the server is set to download (`DataBaseUrls`, else the built-in list), once its download is done. Where several releases of a region are installed, the reading side (`DataRegions.Discover`) takes only the pinned one; a pinned release that is not installed is downloaded from the pinned address (added when the configuration no longer names it), and a configured release of that region with another data version is left alone for that world. A region the world has not pinned yet (one added to the mod later) is pinned at the start that first installs it. `DataPinTests` covers two releases of one region side by side.

*Download.* When a needed cell the release has is not installed, it gets `manifest.json` afresh, downloads each missing archive to `<folder>/.download/<cell>-<first 12 hex of its SHA-256>.zip.part` (resumed with an HTTP range request after an interruption, where the server allows it; retried with a growing pause), checks the archive's size and SHA-256, unpacks the listed files to `<folder>/.download/<cell>/`, checks each file's size and SHA-256, moves them into the folder, and only then lists the cell in that folder's coverage.json (written whole, then swapped in). The manifest is kept as `<folder>/release-manifest.json`: with the manifests of all releases, a world whose cells are all installed starts without the network. One process downloads at a time (`cells/.download.lock`). Failures (no connection, a checksum that does not match after every attempt, too little disk space, a release of another `dataVersion`) are logged, told to each player who joins, and shown by `/rw data`, which lists the world's cells per folder (region id and state, release, installed, missing); nothing is installed from them, and the world goes on with what is there (missing cells are open sea, or come from the other region). Stopping the server while it downloads (in single player, Cancel on the loading screen) ends the download within a second and the start with it: a new world's options are saved before its download, so the next start goes on from the part files and then makes the world.

The coverage.json the mod writes holds the manifest's `coverage` fields (with `region` and `ownership`'s non-per-cell fields), a `cells` list and, per layer, a `cells` list of `{name, bytes, sha256}` for the installed cells, plus `release`: `{dataVersion, baseUrl, format, installed, cells}`.

## Sea level

NAVD88 0 m is not mean sea level. On the Oregon coast mean sea level is about +1.1 m NAVD88: the DEM's bay and surf-zone water sits there, while the baker's ocean fill starts at 0. NOAA's tidal datums at South Beach, Newport (station 9435380, 1983–2001 epoch, in NAVD88): mean lower low water −0.23 m, mean low water +0.19, mean sea level +1.12, mean tide level +1.14, mean high water +2.10, mean higher high water +2.31. The mod puts its sea surface at **+1.6 m** of the data's datum in new worlds (`WorldParams.SeaDatumM`): mid to high tide, halfway between mean tide level and mean high water, so the low rocks and flats that only show at low tide are under water. Worlds made before keep +1.0 m (about mean sea level), stored in their save. Ground rounds to the sea where it is more than a quarter metre under that surface. Everything else stays in the data's own datum. The baker's `water.py` still raises tidal water to at least +1.0 m; any surface up to the mod's sea is drawn at the sea's level, so that needs no new bake.

**Depth in the mod.** Depths are 1:1 near the shore and on the shelf. A world made with this version (`WorldParams.SeaRules` 1) compresses water deeper than 40 m (`DeepSeaM`) so that the deepest sea still fits above the world's bottom: blocks below the surface = `40 + R·(1 − exp(−(depth − 40)/R))`, with `R` = sea level − 44 (66 at sea level 110), so 80 m of water is 70 blocks, 150 m is 93 and 3,000 m is 106, never reaching the mantle. Its open sea outside the data is coverage.json's `openSeaDepthM` deep, and the radius' own edge ramp brings the sea floor up or down to it as well. Older worlds (`SeaRules` 0) keep depths 1:1 down to the world's floor and a 20 m open sea.
