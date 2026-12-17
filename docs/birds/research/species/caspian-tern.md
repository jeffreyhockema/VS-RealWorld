# Caspian Tern (*Hydroprogne caspia*)

Code: `caspian-tern` · Family: Laridae (Sternidae) · Archetype: gull rig, tern proportions
AmbientsBird sound key: none

## Oregon, Washington and California status
- Largest tern in the world. Breeds in colonies on sandy islands and spits (Columbia River estuary islands, Klamath Basin, San Francisco Bay, southern California); arrives March-April and leaves by September-October; a smaller number winter in California (All About Birds).
- Regular at big lakes, bays and river mouths in all three states.

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 53 cm | All About Birds |
| wingspan | 135 cm | All About Birds |
| mass | 650 g | All About Birds |
| wing chord / tail / tarsus | ~39 / ~13 / ~4.5 cm | estimates from Birds of the World ranges |
Model: see modelgen output (rig `gull`; gull rig: no hook, dagger bill (bill 0.15), slim body, notched tail, longer wings, cap extended (crownLine 0.55)).

## Plumage by form
- **breeding**: black cap reaching just below the eye, pale gray mantle and wings, white underparts, short white tail with a shallow notch, thick dagger bill bright red-orange with a dark tip, black legs; dark underside of the primaries.
- **nonbreeding**: cap white with dense black streaking and a black mask through the eye; bill slightly paler orange.

## Habitat
Coasts, bays, estuaries, large lakes and rivers. Elevation -100..1500 m, needs water.

## Behaviour (for the AI)
- Flies over water with the bill pointed down, hovers, then plunges bill-first for fish (tuning `dive`, target water). The gull rig has no hover animation, so it flaps at full rate while hovering.
- Colonial; 2-8 together. Voice is a harsh, deep rasping kraah.

## Vintage Story mapping
- Temperature [0, 34] (opt [8, 26]), rain [0.04, 1], forest [0, 0.4], water `required`, elevation [-100, 1500], abundance 0.2.
- Forms by month (weights, Jan-Dec): breeding [0.1, 0.1, 0.5, 1, 1, 1, 0.8, 0.5, 0.3, 0.1, 0, 0.1]; nonbreeding [1, 1, 0.6, 0.1, 0, 0, 0.3, 0.6, 1, 1, 1, 1]. Overall presence: [0.4, 0.4, 0.6, 1, 1, 1, 1, 0.9, 0.8, 0.6, 0.4, 0.4].

## Sounds
- Voice pass pending (another pass records voices; arrays are empty in the tuning).

## Reference photos
- None saved yet. Proportions and plumage here come from field-guide descriptions (Cornell All About Birds, Birds of the World); compare against Commons photos (CC BY / CC BY-SA / PD) before a final art pass.

## Sources
1. https://www.allaboutbirds.org/guide/Caspian_Tern
2. Birds of the World (Cornell Lab), species account: https://birdsoftheworld.org (search the common name)
3. https://commons.wikimedia.org/wiki/Category:Hydroprogne_caspia
