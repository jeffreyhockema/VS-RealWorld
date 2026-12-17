# Randomized test sweep

A cheap, repeatable look at random places across Washington, Oregon and California. No AI in the loop: a script picks the
places, the client rig (tools/clientrig) visits them, and a script writes a text report and contact sheets. Look at the report
first; open the sheets only for the flagged places.

## Run one (two commands, from the project root)

    tools/.venv/Scripts/python.exe tools/sweep/make_sweep.py --seed 7 --count 60 --out reference/photos/sweeps/s7
    tools/sweep/run_sweep.sh reference/photos/sweeps/s7

The first writes `places.csv` (index, lat, lon, stratum, label), `world.env` and the scenario file(s) `sweep*.yaml`. The same
seed gives the same places. The second runs them through `rig-locked.sh` (it waits for the machine-wide lock, builds, never
touches the screen) and then `summarize.py`. It refuses to start while a Vintage Story client is running or under 20 GB of
memory is free (the 1000 km world takes about 24 GB). Needs the rig data folder `D:/RealWorld/rig-sweep` (`REALWORLD_RIG_DATA` names another) (cells/us-wa, us-or,
us-ca: junctions to the three states' data folders). `make_sweep.py` reads the baked cells from `D:/RealWorld/{washington,oregon,california}`; `--bakes <folder>` or `REALWORLD_SWEEP_BAKES` names another parent folder.

Output in the sweep folder: `report.md` (table of places with the QA line and FLAG or ok, server errors with counts, the sheets),
`sheet-1.jpg`, `sheet-2.jpg` ... (12 places each, ground shot and oblique shot side by side, labelled with the place index),
`run-*/` (the rig's own folders: every shot, chat.txt, server.log, its report.md). Shots are named `NNN-g` (ground) and `NNN-o`
(oblique, 30 blocks up) with the index of `places.csv`.

Under `reference/photos/` the output is untracked (never `git add` it).

## What is checked

`/rw qa [radius]` (src/Worldgen/SweepQa.cs; radius 48 by default) scans the loaded chunks around the player, read-only. A place
is FLAG when any check counts above zero (or no QA line arrived). The line gives each count and up to 3 example coordinates
`x,y,z`; `/rw tp` and `/rw column` work in lat/lon, the examples are block coordinates (`/rw where` at the spot gives lat/lon).

| check | meaning |
|---|---|
| plantAir | a plant block with air below it; vines, tree fungi (mushroom-...-north/south/east/west, on a trunk beside them) and glow worms (hanging from the block above) are fine when attached. Each example names the plant and the block two below it |
| step | neighbouring ground columns differing by more than 6 blocks where the real terrain differs by 3 m or less |
| waterStep | neighbouring still-water columns whose surface differs |
| waterAir | water standing on air |
| logWater | a log block with water in its own cell |
| roadHead | a road surface with a solid block 1 or 2 blocks above it (tunnels and bridges excepted; planks do not count); the block is named. Only columns the road data (the model's Roads query) says are on a road count: ruins use the same surface block for their floors |
| roadAir | a road surface with nothing below it (bridges and tunnels excepted; road data columns only) |
| mouthPlug | a connected patch of a stream's water (realworld riverwater) that comes within 3 columns of sea water but touches it nowhere: a creek mouth plugged by land (the example names the gap) |

The QA line ends with `stand=<below>|<feet>|<head> y=` the blocks the caller stands on, in and at head height: a spawn or
teleport check (`/rw tp lat lon` with the default 2 m above moves the player to the nearest clear ground within 16 blocks,
src/ClearArrival.cs; the server log has an `arrival:` line when it does).

Each place's scenario first clears the weather (`/weather acp 0`, `setprecip 0`, then `/weather set clearsky` at each arrival, as weather is per
region) and stops the clock at 11:00, so fog and rain do not blank the shots. `make_sweep.py --only 4,21,36` keeps just those places
of a bigger sweep (same seed, same numbers): a smoke test of chosen places.

Also in the report: every `[Error]`, `[Fatal]` and exception line of the server log, grouped, with counts.

## Strata

Shares: coast 25%, inland 20%, mountains 20%, desert 15%, towns 20%; states WA 25%, OR 35%, CA 40%. Places are sampled in the
data's coverage cells (`coverage.json`), kept on land (baked elevation above 2 m), at least 6 km apart and inside the 1000 km
world centred 41.0, -121.5 (the mod's largest radius; places beyond 985 km are dropped and counted in the script's output).
Towns come from a short built-in list of cities. Desert and mountain are rough boxes and elevation (1400 m and up).

## How long

See the timing line at the end of this file (measured by the smoke test). The streams, roads and footprints are read per cell as chunks need them (since then the 1000 km world starts in about a minute, not 8), but each
scenario file still boots the world once, so `make_sweep.py` writes parts of 20 places
(`--part-size`) to keep each rig run under rig-locked.sh's 25 minute limit. Per place about 26 s.

Measured: smoke test (6 places, 1 part) 12 min; a 60-place run (3 parts of 20) 61 min: each part about 9 min for the server to load
the 1000 km world, 0.5 min for the client, about 10 min for 20 places (about 31 s each), plus the shutdown.
