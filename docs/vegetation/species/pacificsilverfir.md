# pacificsilverfir: Pacific silver fir, *Abies amabilis*

A stylised sheet for a P2 tree of docs/CONTENT-WA-CA.md, written from general knowledge and the WA/CA flora research (docs/research/wa-ca/); not checked against opened sources.

## 1. Form
- A narrow spire of short level limbs, foliage low. Heights at size 1 (young / mature / old): 22 / 38 / 58 m.

## 2. Bark and wood
- Smooth pale grey bark with resin blisters, scaly and reddish-grey only when old; pale cream wood.

## 3. Foliage
- Dark glossy green, flat two-ranked sprays (no blue cast, unlike noble fir).

## 4. Where
- West cascades and olympics, the largest forest type of washington (evt 7042). Placed by the vegetation classes (assets/realworld/config/vegetation-classes.json); no trial pick.

## 5. In the game
| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-pacificsilverfir-{ud,ns,we}, leaves, leavesbranchy, sapling, planks and the standard building blocks (tools/assets/make_tree.py) |
| Generators | realworldassets:pacificsilverfir-young / -mature / -old, from tools/assets/species/_form_table.py (`_form_treegen.py`) |
| Textures | tools/assets/species/pacificsilverfir.py; wood in `_woodstyle.py`, leaves in `_leafstyle.py`; built from noblefir (crown shape), grandfir (bark and sprays) |
| Roster | priority 10, worldgen/rw-trees/pacificsilverfir.json |
