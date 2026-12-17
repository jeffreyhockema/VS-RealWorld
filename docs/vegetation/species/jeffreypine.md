# jeffreypine: Jeffrey pine, *Pinus jeffreyi*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A long bole and a short open rounded crown of stout upswept limbs. Heights at size 1 (young / mature / old): 18 / 30 / 44 m.

## 2. Bark and wood
- Dark purple-brown to cinnamon plates between deep furrows (darker, narrower plates than ponderosa).

## 3. Foliage
- Long stiff blue-green needles in tufts (needlesblue).

## 4. Where
- Sierra nevada east slope, klamath and the southern california ranges. Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-jeffreypine-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:jeffreypine-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/jeffreypine.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from ponderosapine |
| Roster | priority 10, worldgen/rw-trees/jeffreypine.json |
