# whitefir: White fir, *Abies concolor*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A narrow cone of level whorls, a spire top. Heights at size 1 (young / mature / old): 26 / 40 / 58 m.

## 2. Bark and wood
- Smooth ashy grey with blisters, thick and furrowed when old; pale wood.

## 3. Foliage
- Long blue-green needles in flat sprays (needlesblue).

## 4. Where
- Sierra nevada mixed conifer and the southern california ranges. Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-whitefir-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:whitefir-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/whitefir.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from grandfir (bark, sprays), bluer |
| Roster | priority 10, worldgen/rw-trees/whitefir.json |
