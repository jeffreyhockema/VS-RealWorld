# subalpinelarch: Subalpine larch, *Larix lyallii*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A short, gnarled, wind-shaped tree, limbs crooked from low down. Heights at size 1 (young / mature / old): 5 / 9 / 14 m.

## 2. Bark and wood
- Thin grey-brown, scaly and furrowed in small plates; reddish heartwood.

## 3. Foliage
- Soft light-green tufts, deciduous; the larchgold map turns them gold in october.

## 4. Where
- North cascades crest and the east-slope subalpine parkland. Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-subalpinelarch-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:subalpinelarch-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/subalpinelarch.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from westernlarch (wood, leaves, colour map), larch archetype made short and leaning |
| Roster | priority 10, worldgen/rw-trees/subalpinelarch.json |
