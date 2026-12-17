# Real World map data

Baked map data for the [Real World](https://github.com/jeffreyhockema/VS-RealWorld) mod for Vintage Story: real terrain, water, climate, vegetation, geology, soil, fire history, land ownership, roads and building outlines for Oregon, Washington and California, one release per state. The mod downloads what a world needs by itself on the world's first start; you do not have to do anything here to play.

This repository holds no code. The data is made by the baker in the mod's repository (`tools/baker`), and packaged by `tools/release/package_data.py` there.

## Releases

| Release (tag) | State | Cells | Size | `DataBaseUrls` entry |
|---|---|---|---|---|
| `data-us-or-v1` | Oregon plus 15 km | 52 | about 4.9 GB | `https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-or-v1/` |
| `data-us-wa-v1` | Washington plus 15 km | 43 | about 4.6 GB | `https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-wa-v1/` |
| `data-us-ca-v1` | California plus 15 km | 74 | about 7.1 GB | `https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-ca-v1/` |

Each release holds one `<cell>.zip` per 1 degree cell (named by its south-west corner: `n44w124` is 44-45 N, 124-123 W), a `manifest.json` (sizes and SHA-256 of every archive and file, the layers, and every dataset's licence and citation), the licence notices below and a `README.txt`.

## Using it

Normally nothing: a server (or single-player game) with the Real World mod downloads the cells under its world's map from these releases and checks each against its SHA-256. To pick the releases by hand, put them in `ModConfig/realworld.json`:

```json
{ "DataBaseUrls": [
    "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-or-v1/",
    "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-wa-v1/",
    "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-ca-v1/" ] }
```

To install by hand, unpack the archives into `VintagestoryData/ModData/realworld/cells/<region id>/` (`us-or`, `us-wa`, `us-ca`); letting the mod do it is easier, because it also writes the `coverage.json` the mod reads.

## What is in a cell

`.rwc` terrain, sea floor and water (3DEP, Coastal Relief Model, NHDPlus HR, NWI); `.rwv` vegetation (LANDFIRE; California adds grove and range overlays); `.rwk` climate (PRISM); `.rws` coastal surface (ESA WorldCover); `.rwd` lidar height detail (lidar DEM tiles, only the derived height offsets are kept); `.rwg` rock (DOGAMI OGDC-7 in Oregon, USGS SGMC elsewhere); `.rwo` soil (STATSGO2); `.rwf` fire history (MTBS, LANDFIRE); `.rwa` ownership (the state's own area); `.rwn` below-sea-level basins; `.rwl` and `.rwp` water lines and points; `.rwr` roads and railways (OpenStreetMap); `.rwb` building outlines (OpenStreetMap and Microsoft). The formats are specified in the mod repository's `docs/FORMAT.md`.

## Licences

The layers are not under one licence. Most are US Government works in the public domain; some need a credit or carry their own licence. The complete list, with each source's citation, is in [NOTICE.md](NOTICE.md); the short form:

| Layers | Licence |
|---|---|
| Roads and railways (`.rwr`), building outlines (`.rwb`) | **ODbL 1.0**, (c) OpenStreetMap contributors and (c) Microsoft (US Building Footprints). These two file types are separate databases, share-alike. See [LICENSE-ODbL.md](LICENSE-ODbL.md) |
| Coastal surface (`.rws`) | **CC BY 4.0**, (c) ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium |
| Climate (`.rwk`) | PRISM terms of use: free to reproduce and distribute with a citation (PRISM Group, Oregon State University, https://prism.oregonstate.edu, accessed on the dates in NOTICE.md) |
| Rock in Oregon (`.rwg`) | DOGAMI OGDC-7, used and redistributed in derived form with credit to DOGAMI; no licence is published with it; not endorsed by DOGAMI |
| Lidar height detail in Washington (`.rwd`) | Washington Geological Survey terms: free to use and modify, cited |
| Everything else (terrain, water, vegetation, rock outside Oregon, soil, fire, ownership, other lidar detail) | Public domain (US Government works); credit requested |

The data is derived and simplified for a game. It is not a survey, a map for navigation, or a geologic map, and comes with no warranty. It is not endorsed by any of the agencies named.

## How the data is made (ODbL 4.6)

The roads and buildings databases are made from the Geofabrik state extracts of OpenStreetMap (and the Microsoft US Building Footprints state files) by the Real World baker, published with its source under GPL-3.0 at https://github.com/jeffreyhockema/VS-RealWorld (`tools/baker`, mainly `roads.py`, `buildings.py`, `cellsplit.py`). Anyone can rebuild the files, or bake any other area, from the public sources with it. Each release names the baker's version in its manifest (`bakerVersion`) and the source tag it was built from in its notes.
