# Pigeon Guillemot (*Cepphus columba*)

Code: `pigeon-guillemot` · Family: Alcidae · Archetype: cormorant rig, alcid variant
AmbientsBird sound key: none

## Oregon, Washington and California status
- Resident along the rocky Pacific coast from Washington and Oregon to central California (south to the Channel Islands in small numbers); nests in rock crevices and burrows on cliffs and sea caves, even under piers and in harbour walls. Breeding plumage March-August; some move offshore in winter (All About Birds).

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 33 cm | All About Birds |
| wingspan | 58 cm | All About Birds |
| mass | 450 g | All About Birds |
| wing chord / tail / tarsus | ~17 / ~5 / ~3.2 cm | estimates from Birds of the World ranges |
Model: see modelgen output (rig `cormorant`; cormorant rig alcid variant as the murre, smaller, wing fold deeper so the white patch reads).

## Plumage by form
- **breeding**: all black with a large white wing patch crossed by a black wedge, bright red legs and feet, black bill, red mouth lining (not modelled).
- **nonbreeding**: head and underparts white, crown and nape mottled gray, back finely barred black and white, white wing patch kept, legs red-pink.

## Habitat
Rocky nearshore waters, harbours, cliffs and sea caves. Elevation -100..30 m, latitude 34-49, needs water.

## Behaviour (for the AI)
- Single birds or pairs, not colonial. Floats low near rocks, dives for small fish and crabs (`swimDive`, shorter than the murre), perches upright on ledges. Flies low with rapid whirring beats.
- Thin, high whistled trills (voice pass pending).

## Vintage Story mapping
- Temperature [2, 22] (opt [6, 16]), rain [0.1, 1], forest [0, 0.4], water `required`, elevation [-100, 30], latitude band [34, 49], abundance 0.25.
- Forms by month (weights, Jan-Dec): breeding [0, 0, 0.3, 1, 1, 1, 1, 0.5, 0.1, 0, 0, 0]; nonbreeding [1, 1, 0.7, 0, 0, 0, 0, 0.5, 0.9, 1, 1, 1]. Overall presence: [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1].

## Sounds
- Voice pass pending (another pass records voices; arrays are empty in the tuning).

## Reference photos
- None saved yet. Proportions and plumage here come from field-guide descriptions (Cornell All About Birds, Birds of the World); compare against Commons photos (CC BY / CC BY-SA / PD) before a final art pass.

## Sources
1. https://www.allaboutbirds.org/guide/Pigeon_Guillemot
2. Birds of the World (Cornell Lab), species account: https://birdsoftheworld.org (search the common name)
3. https://commons.wikimedia.org/wiki/Category:Cepphus_columba
