# pinyon: Singleleaf pinyon, *Pinus monophylla*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A short stem and a dense rounded crown of stout limbs. Heights at size 1 (young / mature / old): 4 / 7 / 10 m.

## 2. Bark and wood
- Grey-brown, rough, irregularly furrowed into short scaly ridges; pale wood.

## 3. Foliage
- Short stout grey-green needles, dense (needlesblue).

## 4. Where
- Great basin and east sierra pinyon-juniper. Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-pinyon-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:pinyon-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/pinyon.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from graypine bark, westernjuniper (oak-archetype dome) form, pine leaf motif |
| Roster | priority 10, worldgen/rw-trees/pinyon.json |
