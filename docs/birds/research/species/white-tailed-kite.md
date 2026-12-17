# White-tailed Kite (*Elanus leucurus*)

Code: `white-tailed-kite` · Family: Accipitridae · Archetype: kestrel rig (long wings and tail)
AmbientsBird sound key: none

## Oregon, Washington and California status
- Resident in California's Central Valley, coastal valleys, foothills and the south coast, and in small numbers in the Willamette Valley and south-west Oregon; rare in Washington. Population fluctuates with vole numbers (All About Birds).

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 38 cm | All About Birds |
| wingspan | 99 cm | All About Birds |
| mass | 330 g | All About Birds |
| wing chord / tail / tarsus | ~29 / ~17 / ~5 cm | estimates from Birds of the World ranges |
Model: see modelgen output (rig `kestrel`; kestrel rig: bill 0.05, head 0.17, long tail 0.34, long wings (wingReach 0.7)).

## Plumage by form
- **adult**: pale blue-gray back, white head and underparts, black shoulder patch, black mask around a red eye, white tail, yellow legs.
- **juvenile**: head and breast washed buff with brown streaks, brown-tinged back with buff edges, brown eye (July-December).

## Habitat
Open grassland, oak savanna, farmland, marsh edges with scattered trees. Elevation -100..900 m, latitude 32-45.5.

## Behaviour (for the AI)
- Hovers (tail down, wings beating) 10-22 m above fields, then drops on voles: the same `dive` as the kestrel with target ground, chance 0.7, hover behaviour weight 1.2.
- Perches on treetops, poles and wires; roosts communally in winter (not modelled). Solitary, pairs 1-2.

## Vintage Story mapping
- Temperature [-2, 42] (opt [6, 30]), rain [0.05, 0.9], forest [0, 0.35], water `none`, elevation [-100, 900], latitude band [32, 45.5], abundance 0.12.
- Forms by month (weights, Jan-Dec): adult all year; juvenile [0, 0, 0, 0, 0.3, 0.8, 1, 1, 0.8, 0.4, 0, 0]. Overall presence: [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1].

## Sounds
- Voice pass pending (another pass records voices; arrays are empty in the tuning).

## Reference photos
- None saved yet. Proportions and plumage here come from field-guide descriptions (Cornell All About Birds, Birds of the World); compare against Commons photos (CC BY / CC BY-SA / PD) before a final art pass.

## Sources
1. https://www.allaboutbirds.org/guide/White-tailed_Kite
2. Birds of the World (Cornell Lab), species account: https://birdsoftheworld.org (search the common name)
3. https://commons.wikimedia.org/wiki/Category:Elanus_leucurus
