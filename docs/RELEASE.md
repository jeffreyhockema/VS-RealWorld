# Release checklist

How Real World goes public: the data repository (`VS-RealWorld-Data`), the main repository, and the two mods on the mod database. **State on 2026-12-17: the data repository and its three releases are published (2026-12-16), `DataRelease.DefaultBaseUrls` names them, and the main repository is public (2026-12-17, a squashed export, section 8). The two mod pages on the mod database are the step that is left (section 9).** The steps are kept as they were written before the release, for the next one. Prepared 2026-12-15 from `docs/PLAN.md` "Data distribution", `docs/FORMAT.md` "Data release", `docs/DATA-LICENSES.md` and `tools/release/package_data.py`.

`<owner>` below is `jeffreyhockema` (the owner the mod pages already link to: `github.com/jeffreyhockema/VS-RealWorld`). Change it everywhere if the account differs (grep for `jeffreyhockema`).

## 0. Decisions to make first

| Decision | Proposed | Where it lands |
|---|---|---|
| Account / organisation that owns the repositories | `jeffreyhockema` (decided 2026-12-16) | repo URLs, `DataRelease.cs`, README, both ModDB pages, `tools/release/data-repo/*` |
| Data repository name and visibility | `VS-RealWorld-Data`, public (decided 2026-12-16) | release URLs are public; the mod downloads without a login |
| Main repository name, default branch | `VS-RealWorld` (both mods), branch `main`, pushed from the squashed export (section 8) | the ModDB pages' image links use `raw.githubusercontent.com/.../main/` |
| Tag names | one release per state: `data-us-or-v1`, `data-us-wa-v1`, `data-us-ca-v1` (see 3) | `DataBaseUrls` |
| Licence of the data repository | none for the whole: per-layer licences (`NOTICE.md`, `LICENSE-ODbL.md`). The repo has no code | draft in `tools/release/data-repo/` |
| Licences of the main repository | already there: code GPL-3.0 (`LICENSE`), content CC BY-SA 4.0 (`LICENSE-CONTENT`) | keep |
| Whether to rewrite history, and how far | decided 2026-12-16: one squashed commit, `tools/release/make_public.py` | section 8 |
| Public name on commits | decided 2026-12-16: `Jeff Hockema <jeffreyhockema@gmail.com>`, as in the owner's other mods | section 8 |

## 1. Order of everything

1. Decisions (0).
2. Preflight (2): commit or stash other sessions' work, tag the baker source, `--check` the three bakes.
3. Make the squashed public export (8) and review it. Never push this private repository: a push cannot be taken back.
4. Package the three states (3), check the output.
5. Test the download path locally (5).
6. Create the data repository, push its README and notices (4).
7. Create the three releases as drafts, upload, check, publish (4).
8. Set the URLs in the source (6), build, run the rig once more against the real URLs (5, last step).
9. Push the main repository and its tags (7).
10. Mod release: `build.ps1`, upload both zips, paste both pages (9).

Steps 4-5 can be redone as often as needed; nothing is public until step 6.

## 2. Preflight

```sh
# the baker's source is what the data release points at: work from a clean tree (other sessions share this one)
git status --short                 # nothing under tools/baker, tools/release, docs/DATA-LICENSES.md, docs/FORMAT.md may be dirty
tools/.venv/Scripts/python tools/release/package_data.py D:/RealWorld/oregon --check
tools/.venv/Scripts/python tools/release/package_data.py D:/RealWorld/washington --check
tools/.venv/Scripts/python tools/release/package_data.py D:/RealWorld/california --check
```

`--check` writes nothing to a release folder: it reads every file listed in the bake's `coverage.json` (a few minutes per state, it hashes 5 to 8 GB), and prints per-layer totals; it fails (exit 1) on a missing file, a size or SHA-256 that differs from `coverage.json`, an unlisted cell file on disk, or a layer whose files carry different `bakeId` or bake times. `--check --fix-coverage` recomputes the entries whose file changed in place (it first copies `coverage.json` to `coverage.json.pre-fix-<time>` and never touches a cell file); `package_data.py` itself refuses a bake that fails the same test unless `--allow-mixed`.

Result on 2026-12-15 (after the vegetation, fire 1.1, geology 1.2, Washington detail and stream-snap changes; every entry already matched, no fix was needed):

| State | Cells | Files | Bake size (raw) | Mismatches |
|---|---|---|---|---|
| Oregon (`us-or`) | 52 | 579 | 5,391 MB | 0 |
| Washington (`us-wa`) | 43 | 484 | 5,041 MB | 0 |
| California (`us-ca`) | 74 | 790 | 8,463 MB | 0 |

The largest cell (California n34w119) is 488 MB raw, far below GitHub's 2 GiB asset limit. The three bakes total about 19 GB; the published zips total about 17 GB (4.9, 4.6 and 7.1 GB). Have about 20 GB free for the release folders.

Tag the baker source now, at the commit the release is built from (the data repo's notes name this tag):

```sh
git tag data-us-or-v1-source   # the same commit for the three; or one tag, then edit the notes files
git tag data-us-wa-v1-source
git tag data-us-ca-v1-source
```

(Local tags only; push them in step 9. After the history rewrite of section 8 the hashes change: tag again in the rewritten clone.)

## 3. Package the states

One release folder per state, outside the repository. `--data-version` is set explicitly because the default comes from the first cell's bake time (2026-12-08 for Oregon and Washington, 2026-12-09 for California), and several layers were changed in place after that.

```sh
PY=tools/.venv/Scripts/python
$PY tools/release/package_data.py D:/RealWorld/oregon     D:/RealWorld/release/us-or --data-version us-or-2026-12-15
$PY tools/release/package_data.py D:/RealWorld/washington D:/RealWorld/release/us-wa --data-version us-wa-2026-12-15
$PY tools/release/package_data.py D:/RealWorld/california D:/RealWorld/release/us-ca --data-version us-ca-2026-12-15
```

(Use the date you package.) Each folder gets `<cell>.zip` for every cell, `manifest.json`, `README.txt`, `LICENSE-roads.txt`, `LICENSE-buildings.txt`, `CREDITS-climate.txt`, `CREDITS-surface.txt` (58 to 80 files). The archives are repeatable: the same files give byte-identical zips. A test release of two cells: `--cells-only N44W124,N44W123`.

Check the output:

```sh
ls D:/RealWorld/release/us-or | wc -l          # 52 zips + 6 notice/manifest files
python -c "import json;m=json.load(open('D:/RealWorld/release/us-or/manifest.json'));print(m['dataVersion'],len(m['cells']),sum(c['bytes'] for c in m['cells'])/1e9,'GB', m['region'])"
```

Read `README.txt` and `manifest.json`'s `datasets` of each once: they must list DOGAMI OGDC-7 (Oregon), the WGS lidar citations (Washington), the PRISM line with the state's access date (6, 8 and 9 Dec 2026), ESA WorldCover, OSM and Microsoft, MTBS and LANDFIRE; California also the Coastal Relief Model Southern California; any state whose vegetation cells hold an overlay class (California; Nevada, by the Joshua tree and a grove in its buffer) the Giant Sequoia Groves and Little's Atlas credits (`package_data.py` reads the classes out of the `.rwv` tiles: every header lists all of them).

## 4. The data repository

Draft files are in `tools/release/data-repo/`: `README.md`, `NOTICE.md`, `LICENSE-ODbL.md`, and one `release-notes-us-*.md` per release (the GitHub release description; the PRISM citation must be in it, DATA-LICENSES checklist). Read them, adjust the owner, then:

```sh
OWNER=jeffreyhockema
# 1. the repository (public; no code, so no .gitignore or licence template)
gh repo create $OWNER/VS-RealWorld-Data --public \
  --description "Baked map data for the Real World Vintage Story mod: Oregon, Washington, California (releases only)"

# 2. its three files
mkdir ../VS-RealWorld-Data && cd ../VS-RealWorld-Data && git init -b main
cp "<repo>/tools/release/data-repo/README.md" "<repo>/tools/release/data-repo/NOTICE.md" "<repo>/tools/release/data-repo/LICENSE-ODbL.md" .
git add . && git commit -m "README and notices"
git remote add origin https://github.com/$OWNER/VS-RealWorld-Data.git
git push -u origin main

# 3. one draft release per state (not public until edited below); about 6 to 9 GB each
for id in or wa ca; do
  gh release create data-us-$id-v1 D:/RealWorld/release/us-$id/* \
    --repo $OWNER/VS-RealWorld-Data --draft --target main \
    --title "us-$id data v1" --notes-file "<repo>/tools/release/data-repo/release-notes-us-$id.md"
done
```

If an upload breaks off, continue with `gh release upload data-us-or-v1 D:/RealWorld/release/us-or/* --repo $OWNER/VS-RealWorld-Data --clobber` (it replaces what is there; run `gh release view data-us-or-v1 --repo $OWNER/VS-RealWorld-Data --json assets -q '.assets|length'` to compare with the file count).

Compare what GitHub holds with the manifest (draft assets are only visible to the owner, so do this with `gh`):

```sh
gh release view data-us-or-v1 --repo $OWNER/VS-RealWorld-Data --json assets -q '.assets[]|[.name,.size]|@tsv'
```

Publish, one at a time, after the checks in 5:

```sh
gh release edit data-us-or-v1 --repo $OWNER/VS-RealWorld-Data --draft=false --latest=false
```

The base URL the mod uses for each release is `https://github.com/$OWNER/VS-RealWorld-Data/releases/download/<tag>/` (with the trailing slash; `manifest.json` is in it).

A corrected release later: for the same bake (a fixed notice, a re-zip of a cell) `gh release upload <tag> <files> --clobber`; for new data a new tag (`data-us-or-v2`) and a new URL in the mod (the mod does not mix two releases in one folder, and keeps the cached manifest's `dataVersion`).

## 5. Test the download path before publishing

The rig can point the server's `ModConfig/realworld.json` at any address (`REALWORLD_RIG_MODCONFIG`) and give it an empty data folder (`REALWORLD_RIG_DATA`), which is how the download was tested (`tools/clientrig/scenarios/data-download.yaml`, `data-failure.yaml`). Serve the packaged folders from 127.0.0.1:

```sh
# one folder, three subfolders: .../release/us-or/ etc; python's server has no range requests, so resume is not tested here
python -m http.server 8765 --bind 127.0.0.1 --directory D:/RealWorld/release
```

`D:/RealWorld/rig-download/realworld.json`:

```json
{ "DataBaseUrls": ["http://127.0.0.1:8765/us-or/", "http://127.0.0.1:8765/us-wa/", "http://127.0.0.1:8765/us-ca/"],
  "AutoDownload": true, "Attempts": 2, "TimeoutSeconds": 60 }
```

Run (the rig is windowed and off-screen; see `tools/clientrig/rig.py`; use one lane and its lock):

```sh
mkdir -p D:/RealWorld/rig-download-data
REALWORLD_RIG_DATA=D:/RealWorld/rig-download-data \
REALWORLD_RIG_MODCONFIG=D:/RealWorld/rig-download/realworld.json \
  tools/clientrig/rig-locked.sh tools/clientrig/scenarios/data-download.yaml review/clientrig/release-download
```

Pass criteria: the log says each release's cells were downloaded and checked; `D:/RealWorld/rig-download-data/cells/us-or/` (and `us-wa`, `us-ca` for a world that needs them) holds the cell files and a `coverage.json` with a `release` entry; `/rw data` lists nothing missing; the `/rw column` and `/rw where` answers equal those of a run on the bake itself (the comment at the top of `data-download.yaml`). `data-failure.yaml` covers an unreachable address and a failed checksum. Clean the data folder between runs. The default world's map lies on 1-6 cells, so a world near the Oregon-Washington or Oregon-California border downloads from two releases (a border cell is installed from both).

The same scenario against the real URLs is the last check (step 8): put the `https://github.com/...` addresses in the config file instead of the 127.0.0.1 ones, with a fresh data folder.

## 6. Where the URLs go in the source

**Done 2026-12-16**, a little differently from the table: the three addresses are `DataRelease.DefaultBaseUrls`, used whenever `ModConfig/realworld.json` names none (or still holds the old placeholder), so the config file's own default stays empty. The table is the plan as it was written:

| File | What |
|---|---|
| `src/Data/DataRelease.cs` line 59 (`DefaultBaseUrl`) | the Oregon release's base URL (`.../releases/download/data-us-or-v1/`); the comment above it says the same. `IsPlaceholder` (a `TODO-owner` check) then returns false |
| `src/Data/DataRelease.cs`, `DataConfig` (line 30, `DataBaseUrls = new List<string>()`) | give it the three base URLs as its default. A world needs a state's release only for the cells under its map, so listing all three costs nothing and a California or Washington world works with no config. As long as the list has an entry `DataBaseUrl` is ignored (docs/FORMAT.md "Data release") |
| `README.md`, "The map data download" (the not-yet-published note) and the `DataBaseUrl`, `DataBaseUrls` row of the `realworld.json` table | the real defaults; remove the note |
| `docs/FORMAT.md` "Download", `docs/PLAN.md` "Data distribution" Status, `docs/DATA-LICENSES.md` checklist (below), `docs/ESTIMATES.md` ("Player download" row) | the published facts and sizes |
| `docs/moddb/README.md` "Before the first publish" | tick the boxes |

An existing `ModConfig/realworld.json` keeps the values it was written with (the placeholder), so a test machine must delete the file or edit it by hand once.

DATA-LICENSES.md checklist items this release closes: baker source public (section 7), ODbL "offer the database or the method" row (change "To do" to "Done"), "modinfo.json names ESA WorldCover", "release README names the detail datasets, MTBS/LANDFIRE fire, STATSGO2, Giant Sequoia groves, Little's Atlas and Crater Lake" (all are in the packaged `README.txt`/`manifest.json` and `NOTICE.md`; the to-do marks in the table rows can be removed).

## 7. The baker's source (ODbL 4.6)

ODbL 4.6 asks that whoever publicly uses a Produced Work (worlds and screenshots made from the roads and buildings files) can get the derivative database or the means to rebuild it from the public sources. Both are met by publishing the data (4) and the baker's source in the main repository. What has to be public, and is already in the repository:

| Path | Why |
|---|---|
| `tools/baker/` (all of it: `bake.py`, `roads.py`, `buildings.py`, `source_osm.py`, `source_msbuildings.py`, `cellsplit.py`, `grid.py`, `rwc.py`, `region.py`, `requirements.txt`, `README.md`, the tests) | rebuilds `roads.rwr` and `buildings.rwb` from the Geofabrik extract; the rest rebuilds every other layer, so anyone can bake an area we do not host |
| the baker's tables: `crosswalk-evt.csv`, `crosswalk-bps.csv`, `vegetation-crosswalk-oregon.csv`, `vegetation-overlays.json`, `geology-lithology.csv`, `geology-lithology-ogdc.csv`, `detail-states.json`, `detail-landmarks*.json`, `lake-bathymetry.json`, `hu4-*.json` | the classification decisions (EVT to vegetation class, rock to game rock, lidar projects and their credits); they are data the baker reads, and the derived layers cannot be rebuilt without them |
| `tools/release/` (`package_data.py`, `data-repo/`) | how the archives, manifests and notices are made |
| `docs/FORMAT.md`, `docs/DATA-LICENSES.md`, `docs/ESTIMATES.md` | the formats and the sources |

Not part of the source: the source cache (`baker-cache/`, the downloaded datasets, 59 GB), the bakes (`D:/RealWorld/<state>`), and the one-off patch scripts in `D:/RealWorld/` (`patch_*.py`, `bake.py.orig`: they edit baker files that are committed already). Reproducibility: the data was made by baker 0.8.0 plus the layer re-runs of 2026-12-12 to 15 (vegetation, geology 1.2, fire 1.1, detail, stream snap). Before tagging, check that `tools/baker` at the tagged commit is what produced them, i.e. that no baker change was left uncommitted (`git status --short tools/baker` was clean on 2026-12-15).

The data repository's README links the baker's repository and tag; the release notes name the tag (`data-us-<id>-v1-source`). Push those tags with the main repository (step 9). Also mention in the ModDB pages (already: "the baker is in the repository").

## 8. The public repository: one squashed commit

**Decided by the owner, 2026-12-16:** the public `jeffreyhockema/VS-RealWorld` has no history, only one commit of HEAD's
tracked files, by `Jeff Hockema <jeffreyhockema@gmail.com>` (the identity of the owner's other public mods). This private
repository keeps its full history locally and is never pushed. The ModDB author name stays `eXception386`.

```sh
python tools/release/make_public.py --force --build     # default output D:/RealWorld/public/VS-RealWorld
```

The script exports `git archive HEAD` (tracked files only: `archive/`, `reference/`, scratch folders and other sessions'
uncommitted edits stay out), replaces local paths naming the Windows user with `C:\Users\<user>`, commits as above,
lists anything it could not clean and the largest files, and with `--build` builds both mods in Release and runs the unit
tests in the export (first run 2026-12-16: 6,030 files, 98 MB, build clean, 1,045 checks passed). Re-run it right before
the push: HEAD keeps moving. Then review the export (`git log`, a skim of `git ls-files`) and push:

```sh
cd D:/RealWorld/public/VS-RealWorld
git remote add origin https://github.com/jeffreyhockema/VS-RealWorld.git
git push -u origin main
```

Later releases: re-export and commit on top of the public repository's `main` (copy the export's files over a clone of it),
or keep a second remote; never push this private repository's `master`. Keep `D:\RealWorld\scrub\before-scrub-2026-12-08.bundle`
private (it holds the old `creek.yaml`). Third-party content going public with the commit: 295 bird `.ogg` clips (credits in
`realworldassets/CREDITS-BIRD-SOUNDS.md`), the rattlesnake and whale sounds (their CREDITS files), and the ModDB screenshots
(confirm none is a reference photo; `reference/` is untracked and must stay so).

## 9. The mod release

Version: `modinfo.json` and `realworldassets/modinfo.json` are both `0.940.0-pre.1` (both mods must match on a server and client; the ModDB pages check the number: `python tools/moddb/preview.py --shot`).

```powershell
# builds both mods in Release: bin/realworld_0.940.0-pre.1.zip and bin/realworldassets_0.940.0-pre.1.zip
powershell -File build.ps1
python tools/moddb/preview.py --shot       # both pages: images present, one repository, no HTML comments, version matches modinfo
```

Dry check on a clean game folder: `build.ps1 -Install`, start a Real World world, confirm the download starts from the real URLs (5, last step). Then:

1. Push the images first (they load from `raw.githubusercontent.com/<owner>/VS-RealWorld/main/docs/moddb/img/...`): the main repository push (section 8) comes before the pages.
2. mods.vintagestory.at: create the two mods (`realworld`, `realworldassets`); in each page editor open the source view (the `<>` button) and replace everything with `docs/moddb-description.html` (Real World) and `realworldassets/docs/moddb-description.html` (Flora & Fauna). Upload `bin/realworld_0.940.0-pre.1.zip` and `bin/realworldassets_0.940.0-pre.1.zip` as the files; Flora & Fauna does not depend on `realworld` (it works on its own); on a server or client that uses both, both must be at the same version. Page addresses `mods.vintagestory.at/realworld` and `/realworldassets` (each page links to the other).
3. Both pages must repeat the credits (OSM/ODbL, Microsoft, PRISM, ESA WorldCover, DOGAMI, USGS, ...) as they do now (`/rw credits` in game as well). `modinfo.json`'s description credits them too (DOGAMI, MTBS and 3DEP lidar added 2026-12-16). Before the build, remove any untracked scratch file under `realworldassets/assets/` (a stray `sc.json` shipped in a test zip on 2026-12-16) and build from a clean tree: the zips take whatever is in the working tree.
4. Open items listed in `docs/moddb/README.md` ("Better screenshots") are not release blockers.
5. Tag the main repository `v0.940.0-pre.1` after the upload (`git tag v0.940.0-pre.1 && git push origin v0.940.0-pre.1`) and optionally attach the two zips to a GitHub release of the main repository: `gh release create v0.940.0-pre.1 bin/realworld_0.940.0-pre.1.zip bin/realworldassets_0.940.0-pre.1.zip --repo $OWNER/VS-RealWorld --title "Real World 0.940.0-pre.1" --notes "..."`.

## 10. After publishing

- Update `docs/PLAN.md` "Data distribution" Status (published, sizes), the "To do" lists, `docs/ESTIMATES.md`, and the checkboxes in `docs/DATA-LICENSES.md` and `docs/moddb/README.md`.
- Keep `D:/RealWorld/<state>` and `D:/RealWorld/release/<id>`: the SHA-256 in the manifests are of those archives. Any re-bake or layer patch means a new `--check`, a new `package_data.py` run and a new tag.
