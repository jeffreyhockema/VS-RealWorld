# alaskacedar: Alaska yellow-cedar, *Callitropsis nootkatensis*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A narrow cone of limp sprays hanging straight down. Heights at size 1 (young / mature / old): 12 / 24 / 38 m.

## 2. Bark and wood
- Thin grey-brown, stringy, in long vertical strips; wood bright yellow.

## 3. Foliage
- Grey-green (needlesblue), flat scale sprays that hang limp.

## 4. Where
- Cascade and olympic subalpine forest. Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-alaskacedar-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:alaskacedar-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/alaskacedar.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from redcedar generator and leaf motif, droop raised |
| Roster | priority 10, worldgen/rw-trees/alaskacedar.json |
