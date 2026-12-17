# Roads, railways and building outlines: Open Database License 1.0

The files `<cell>.rwr` (roads and railways) and `<cell>.rwb` (building outlines) in every release of this repository are a database derived from OpenStreetMap, and for `.rwb` also from Microsoft US Building Footprints. Each is made available under the Open Database License (ODbL) 1.0:

    https://opendatacommons.org/licenses/odbl/1-0/

Any rights in individual contents of the database are licensed under the Database Contents License 1.0:

    https://opendatacommons.org/licenses/dbcl/1-0/

**Attribution.**

- `.rwr`: (c) OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright).
- `.rwb`: (c) OpenStreetMap contributors; (c) Microsoft (US Building Footprints), ODbL 1.0.

**Share-alike.** If you publicly use an adapted version of these files, or a database derived from them, you must offer it under the ODbL 1.0 too. Worlds, screenshots and maps made from them are Produced Works: they need the attribution above, and the database or the means to rebuild it must be available (it is: this repository, and the baker).

**Kept apart.** Only the `.rwr` and `.rwb` files are ODbL. The terrain, water and other layers are not, because roads and buildings are never merged into them.

**How they were made** (ODbL 4.6). By the Real World baker, https://github.com/jeffreyhockema/VS-RealWorld, `tools/baker/roads.py` and `buildings.py`, from the Geofabrik extract of each state (OpenStreetMap; extract date in each file's header `sources`) and, for buildings, the Microsoft US Building Footprints state file (https://github.com/microsoft/USBuildingFootprints), then cut into cells by `cellsplit.py`. Each file's header holds `licence`, `attribution` and `sources`. The baker is GPL-3.0; the files are ODbL 1.0.

Each cell archive that holds an `.rwr` or `.rwb` also carries `LICENSE-roads.txt` or `LICENSE-buildings.txt` with the same statement.
