# sycamore: California sycamore, *Platanus racemosa*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A leaning trunk and a broad open irregular crown of crooked limbs. Heights at size 1 (young / mature / old): 10 / 17 / 24 m.

## 2. Bark and wood
- Smooth mottled white, cream and grey where the bark flakes, tan-brown and rough low down.

## 3. Foliage
- Large pale-green palmate lobed leaves (bigleaf maple's leaf shape, paler), seasonalbirch colour.

## 4. Where
- California riparian corridors. Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-sycamore-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:sycamore-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/sycamore.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from eucalyptus bark pattern re-coloured, bigleafmaple leaves |
| Roster | priority 10, worldgen/rw-trees/sycamore.json |
