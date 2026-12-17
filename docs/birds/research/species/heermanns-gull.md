# Heermann's Gull (*Larus heermanni*)

Code: `heermanns-gull` · Family: Laridae · Archetype: gull rig, slimmer bill
AmbientsBird sound key: none

## Oregon, Washington and California status
- Breeds almost entirely on islands in the Gulf of California (Isla Rasa); after breeding, adults and juveniles move north along the coast, reaching California from May-June, Oregon and Washington (and BC) by July-August, peaking in autumn, mostly gone by December-January except in southern California where some stay (All About Birds range map).
- Common on beaches, harbours and piers; follows brown pelicans to steal fish.

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 48 cm | All About Birds |
| wingspan | 119 cm | All About Birds |
| mass | 500 g | All About Birds |
| wing chord / tail / tarsus | ~33 / ~14 / ~5.5 cm | estimates from Birds of the World ranges |
Model: see modelgen output (rig `gull`; gull rig: slimmer, longer bill (bill 0.11, depth 0.34), billTip painted black).

## Plumage by form
- **breeding**: white head, slate-gray body and mantle, black tail with a narrow white tip, black primaries, red bill with a black tip, black legs. Present Dec-May mostly in Mexico, so in these states it appears in the first part of the season as the clean white-headed adult.
- **nonbreeding**: same body; head smoky brown-gray with dusky streaks (late summer to autumn in OR/WA/CA, the commonest look here).
- **juvenile**: uniform chocolate-brown with pale feather edges, pinkish bill with a dark tip, black tail (July-December).

## Habitat
Coastal only: beaches, harbours, piers, estuaries, jetties, rocky islets. Elevation -100..15 m, latitude band 32-49.

## Behaviour (for the AI)
- Gregarious, loose flocks of 3-12 (more in autumn). Walks and swims like other gulls; flap-glides low over the water.
- Kleptoparasitic: chases pelicans and other gulls for food (not modelled; would need new brain behaviour).
- Flushes at about 13 m.

## Vintage Story mapping
- Temperature [2, 32] (opt [10, 24]), rain [0.05, 1], forest [0, 0.35], water `required`, elevation [-100, 15], latitude band [32, 49], abundance 0.3.
- Forms by month (weights, Jan-Dec): breeding [1, 1, 1, 1, 0.7, 0.3, 0.1, 0.1, 0.2, 0.4, 0.8, 1]; nonbreeding [0, 0, 0, 0, 0.3, 0.7, 1, 1, 1, 0.8, 0.3, 0.1]; juvenile [0, 0, 0, 0, 0, 0.1, 0.5, 0.8, 0.8, 0.6, 0.3, 0.1]. Overall presence: [0.4, 0.3, 0.3, 0.3, 0.4, 0.8, 1, 1, 1, 1, 0.8, 0.5].

## Sounds
- Voice pass pending (another pass records voices; arrays are empty in the tuning).

## Reference photos
- None saved yet. Proportions and plumage here come from field-guide descriptions (Cornell All About Birds, Birds of the World); compare against Commons photos (CC BY / CC BY-SA / PD) before a final art pass.

## Sources
1. https://www.allaboutbirds.org/guide/Heermanns_Gull
2. Birds of the World (Cornell Lab), species account: https://birdsoftheworld.org (search the common name)
3. https://commons.wikimedia.org/wiki/Category:Larus_heermanni
