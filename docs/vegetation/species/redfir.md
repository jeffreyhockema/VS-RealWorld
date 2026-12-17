# redfir: Red fir, *Abies magnifica*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A very symmetrical narrow spire of short level tiers. Heights at size 1 (young / mature / old): 22 / 38 / 54 m.

## 2. Bark and wood
- Deep red-brown, thick, deeply furrowed into broad ridges.

## 3. Foliage
- Blue-green whorled sprays (needlesblue).

## 4. Where
- The high sierra nevada, 1,900-2,700 m. Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-redfir-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:redfir-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/redfir.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from noblefir crown and leaves, red bark |
| Roster | priority 10, worldgen/rw-trees/redfir.json |
