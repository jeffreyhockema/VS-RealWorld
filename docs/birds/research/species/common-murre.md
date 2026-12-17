# Common Murre (*Uria aalge*)

Code: `common-murre` · Family: Alcidae · Archetype: cormorant rig, alcid variant
AmbientsBird sound key: none

## Oregon, Washington and California status
- Most numerous seabird of the West Coast: dense breeding colonies on sea stacks and islands from Washington's coast through Oregon (Three Arch Rocks, Yaquina Head) to northern and central California (Farallones, Castle Rock); visits colonies March-August, spends the rest of the year near shore and offshore (All About Birds).
- Seen from shore mostly in summer at colonies and in winter in nearshore waters.

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 43 cm | All About Birds |
| wingspan | 66 cm | All About Birds |
| mass | 1000 g | All About Birds |
| wing chord / tail / tarsus | ~20 / ~3.5 / ~3.6 cm | estimates from Birds of the World ranges |
Model: see modelgen output (rig `cormorant`; cormorant rig with hookLength 0, short neck, torpedo body, hips far back, tiny tail).

## Plumage by form
- **breeding**: head, neck and upperparts dark chocolate-brown, underparts white, brown streaks on the flanks, thin black dagger bill, dark legs.
- **nonbreeding**: face, throat and neck sides white with a dark line curving back from the eye; crown and upperparts dark.

## Habitat
Sea stacks and nearshore ocean. Elevation -100..40 m, latitude 33-49, needs water.

## Behaviour (for the AI)
- Stands upright in tight rows on ledges (the cormorant rig's perched pose at posture 64, hook off), swims low and dives deep (tuning `swimDive`, escape 0.8, flushed birds dive instead of flying).
- Flies fast and low on rapidly whirring wings (flapHz 9). Groups of 4-20.
- Needs no new brain behaviour.

## Vintage Story mapping
- Temperature [2, 24] (opt [6, 18]), rain [0.1, 1], forest [0, 0.4], water `required`, elevation [-100, 40], latitude band [33, 49], abundance 0.35.
- Forms by month (weights, Jan-Dec): breeding [0, 0, 0.4, 1, 1, 1, 0.7, 0.2, 0, 0, 0, 0]; nonbreeding [1, 1, 0.6, 0, 0, 0, 0.3, 0.8, 1, 1, 1, 1]. Overall presence: [0.7, 0.7, 0.8, 1, 1, 1, 1, 0.8, 0.7, 0.7, 0.7, 0.7].

## Sounds
- Voice pass pending (another pass records voices; arrays are empty in the tuning).

## Reference photos
- None saved yet. Proportions and plumage here come from field-guide descriptions (Cornell All About Birds, Birds of the World); compare against Commons photos (CC BY / CC BY-SA / PD) before a final art pass.

## Sources
1. https://www.allaboutbirds.org/guide/Common_Murre
2. Birds of the World (Cornell Lab), species account: https://birdsoftheworld.org (search the common name)
3. https://commons.wikimedia.org/wiki/Category:Uria_aalge
