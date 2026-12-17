# Douglas-fir (`douglasfir`)

Coast Douglas-fir, *Pseudotsuga menziesii* var. *menziesii*: the tree of western Oregon, and the tree framework's
reference species (docs/VEGETATION.md, "Adding a tree").

## Form

- **Size:** on average to good western Oregon sites about 30–35 m at 50 years and 45–55 m at 100 years; old growth
  commonly 60–75 m and 1.5–2 m across at breast height, the tallest over 90 m. Lives 500 years or more, some over 1,000.
- **Bole:** tall, straight, little taper; in a stand it sheds its lower limbs, so the trunk is clear for half its height or
  more (two-thirds in old growth).
- **Crown:** young trees a narrow, regular cone; with age it widens and the top rounds; old trees have an irregular,
  flat or broken top (the leader dies back or snaps), with big, crooked limbs and gaps where limbs broke off.
- **Branches:** level to drooping, the tips turned up; the twigs hang in flat sprays.

## Bark

Young: thin, smooth, grey-brown with resin blisters. Older: thick (10–30 cm in old growth), deeply furrowed into long,
interlacing corky ridges; dark red-brown to grey-brown, the furrow walls cinnamon red-brown, the furrow bottoms near
black. A cut through old bark shows alternating dark red-brown and pale corky layers.

## Wood

Heartwood light orange-brown to reddish brown (darkening in air), with sharply contrasting latewood bands, so the growth
rings stand out on planks; sapwood narrow, whitish to pale yellow. Dry density about 530 kg/m³. Burns hot and fast,
like pine.

## Foliage, buds, cones

- **Needles:** flat, soft, 2–3 cm, standing out all round the twig but often looking two-ranked on the sprays; dark
  yellow-green to blue-green, two white bands beneath. Smooth, round leaf scars.
- **Buds:** sharp-pointed, shiny chestnut brown, not resinous.
- **Cones:** 5–10 cm, hanging, with three-pointed bracts sticking out past the scales.

## Range

Western Oregon from sea level to about 1,500 m: Coast Range, the Willamette Valley's edges and (100 years on) much of
its former farmland and oak savanna, the western Cascades, the Klamath and Siskiyou mountains. Less on the fog-belt
coast (Sitka spruce, western hemlock) and the high Cascades (true firs, mountain hemlock). The interior variety
(var. *glauca*) grows east of the Cascades and in the Blue Mountains. Moderately shade-tolerant: it seeds in after fire
and logging and dominates for centuries, with western hemlock and western redcedar coming up beneath.

## In the game

| | |
|---|---|
| Blocks | realworldassets:log-{grown,placed}-douglasfir-{ud,ns,we}, leaves-…-douglasfir, leavesbranchy-…-douglasfir, sapling-douglasfir-{free,snow}, planks-douglasfir-{ud,ns,we} |
| Generators | realworldassets:douglasfir-young / -mature / -old: 29 / 49 / 65 m (in game, round 4: open tiered crowns, distinct per species) |
| Textures (photo review 2026-12-05) | tools/assets/species/douglasfir.py (wood: _woodstyle.py, leaves: _leafstyle.py); bark: vertical flat ridges between near-black furrows, grey-brown with ~10% red cork flecks (mean #544134); sprays: drooping feathery midribs; crown from ~47% of height, tapering |
| Products | logs saw into vanilla pine boards (closest vanilla softwood); two logs and a saw make 6 Douglas-fir planks |

The old-growth height is capped at about 72 m: the tree generator's branches are lines of leaf blocks, so taller trees
add blocks without adding form, and the world's tallest real trees are rare outliers.

## Sources

- Hermann, R. K.; Lavender, D. P. 1990. *Pseudotsuga menziesii* (Mirb.) Franco, Douglas-fir. In: Burns, R. M.;
  Honkala, B. H., tech. coords. Silvics of North America, vol. 1, Conifers. Agriculture Handbook 654. USDA Forest Service.
- Uchytil, R. J. 1991. *Pseudotsuga menziesii* var. *menziesii*. Fire Effects Information System (FEIS). USDA Forest
  Service, Rocky Mountain Research Station.
- Jensen, E. C. 2014. Trees to Know in Oregon and Washington. Oregon State University Extension (EC 1450).
- Forest Products Laboratory. 2021. Wood Handbook: Wood as an Engineering Material. FPL-GTR-282 (density, colour).
- McArdle, R. E.; Meyer, W. H.; Bruce, D. 1961. The yield of Douglas-fir in the Pacific Northwest. USDA Technical
  Bulletin 201 (height by age and site).
