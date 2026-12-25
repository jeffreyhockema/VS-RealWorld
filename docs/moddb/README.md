# Mod database pages

The mod database pages (mods.vintagestory.at) for both mods, laid out like Modern Arsenal's and Backrooms: Survival Story's:

- Real World: [docs/moddb-description.html](../moddb-description.html), images in `docs/moddb/img/`.
- Real World: Flora & Fauna: [realworldassets/docs/moddb-description.html](../../realworldassets/docs/moddb-description.html), images in
  `realworldassets/docs/moddb/img/`.

To publish, open the page editor's source view (the <> button) and replace everything with the HTML file. Every style is
inline, and there are no HTML comments, because the editor shows them as text. The images load from
raw.githubusercontent.com, so push them to the repository before you paste.

`python tools/moddb/preview.py --shot` checks both pages (images present, one GitHub repository, no comments, version
the same as modinfo.json) and writes review/moddb/<mod>.html and .png with the local images.

## How the pages are laid out (2026-12-18)

Real World is the main page; Flora & Fauna is its companion and does not explain Real World again. What a player needs to
decide and start is always visible (concept, quick start, memory, pre-release notice, pictures). Settings, data sources, species
lists, the zoo guide and the long credits are in the mod database's spoilers (`<div class="spoiler">` with `spoiler-toggle` and
`spoiler-text`). The OpenStreetMap credit stays visible, outside the spoilers. Changes made in the page editor must be copied back
into the HTML files, or the next paste loses them. Changelog text: [changelog.md](changelog.md).

The photographs in the photo pairs are not ours: they keep their authors' licences (credited under the pictures).

## Before the first publish

- [ ] The GitHub repository exists and is public. The pages link to `jeffreyhockema/VS-RealWorld` (branch `main`); if the
      name is different, replace it in both files.
- [ ] The mod page addresses are `mods.vintagestory.at/realworld` and `/realworldassets`. Each page links to the other.
- [x] The first map data release is published and `DataRelease.DefaultBaseUrls` is set (2026-12-16). The Real World page says the first
      start downloads the data by itself.
- [ ] The DATA-LICENSES.md checklist has been walked: the ODbL attribution and the baker source, and the PRISM and ESA
      citations. The Real World page's credits list repeats them.
- [ ] Better screenshots. These are missing: a coast with cliffs and sea stacks, a volcano or Crater Lake, a wide hero
      vista, a world creation tab, birds, elk. The HUD and F8 menu shots show chat and debug lines, and the West Coast
      lineup, autumn and animal shots stand on test roads or flat sand. The vanilla vs West Coast comparison was not taken
      from the same camera position.

## Shared sections (the same on all of the author's mod pages)

Don't edit their wording; refresh them and paste the result over the old ones. The page ends as the author's other pages do: More mods, Notes and credits (this mod's own, with the OpenStreetMap credit), then Development & AI Transparency.

- **AI Disclosure** (near the top, after the requirements line) and **Development & AI Transparency** (the last section) are written
  by the shared tool in `../VS AI Transparency` into `docs/moddb/ai-top.html` and `ai-transparency.html` (Real World) and
  `realworldassets/docs/moddb/` (Flora & Fauna). Always run it with the pages' own colours:

  ```
  python -X utf8 "../VS AI Transparency/ai_transparency.py" "." --accent "#8fcfc0" --head "#1c2a2e" --head-text "#8fcfc0" --line "#d5dbd2" --card "#e9f3ef" --muted "#5d6866" --button "#eaf4f0" --button-text "#1c2a2e" --margin "20px 32px"
  python -X utf8 "../VS AI Transparency/ai_transparency.py" "realworldassets" --also "." --accent "#bcd77f" --head "#1f2a1c" --head-text "#bcd77f" --line "#d9dcc8" --card "#f3f5ea" --muted "#62695a" --button "#f1f5e4" --button-text "#1f2a1c" --margin "20px 32px"
  ```

  Both mods are made in the same sessions, so Flora & Fauna counts this folder's sessions too (`--also`). Each page adds one line of its own
  under the tool's "Counted from the project's history" line, saying the figures are shared with the other mod: keep it
  when you paste a refreshed section in. The tool shows the
  source buttons only when the folder's `origin` remote is a public GitHub repository: `origin` here points at the public
  VS-RealWorld repository for fetching only (its push address is disabled on purpose; the public repository is an export,
  see docs/RELEASE.md).
- **More mods by eXception386** (before the footer) comes from `tools/moddb/more_mods.py --page realworld` (or
  `--page florafauna`) in the Modern Power Tools project (`../VS OPE`). Its logos load from that repository, so a new logo
  for one of the mods is pushed there once.
