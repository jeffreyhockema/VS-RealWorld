# Mod database pages

The mod database pages (mods.vintagestory.at) for both mods, laid out like Modern Arsenal's and Backrooms: Survival Story's:

- Real World: [docs/moddb-description.html](../moddb-description.html), images in `docs/moddb/img/`.
- Real World Asset Pack: [realworldassets/docs/moddb-description.html](../../realworldassets/docs/moddb-description.html), images in
  `realworldassets/docs/moddb/img/`.

To publish, open the page editor's source view (the <> button) and replace everything with the HTML file. Every style is
inline, and there are no HTML comments, because the editor shows them as text. The images load from
raw.githubusercontent.com, so push them to the repository before you paste.

`python tools/moddb/preview.py --shot` checks both pages (images present, one GitHub repository, no comments, version
the same as modinfo.json) and writes review/moddb/<mod>.html and .png with the local images.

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
