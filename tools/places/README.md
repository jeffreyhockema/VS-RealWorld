# Place lists for the world form

- `gen_place_options.py` writes the "Start at" dropdown (`realworldPlace` in worldconfig.json) and its labels (`worldconfig-realworldPlace-*` in assets/game/lang/worldconfig-en.json) from `assets/realworld/config/places/{oregon,washington,california}.json`. Re-run it after adding, renaming or removing a place there: `python tools/places/gen_place_options.py` (`--check` only reports). Values are slug ids ("or-alsea"), never display names, so saved worlds are not affected by label changes.
- `build_gnis_index.py --work <folder>` downloads the USGS GNIS whole-state files (OR, WA, CA; public domain) and writes `assets/realworld/config/names/gnis-names.tsv`, the offline name index for the location box. Re-run it only when a newer GNIS is wanted.

Unit tests: `dotnet build -c Release`, then `dotnet run -c Release` in tests/RealWorld.Tests (set VINTAGE_STORY to the game folder).
