# Turkey Vulture (*Cathartes aura*)

Code: `turkey-vulture` · Family: Cathartidae · Archetype: raptor-soaring
AmbientsBird sound key: none (AmbientsBird deliberately has no raptors)

## Oregon status
- Summer resident and migrant (estimate from general knowledge; no eBird figures retrieved): arrives late Feb-April, breeds across lowlands and foothills (cliffs, caves, hollow logs, rock outcrops), departs Sept to mid-Oct; a few overwinter in the Rogue/Klamath and Willamette Valleys. Common Willamette Valley, Rogue/Klamath, Columbia Gorge, east Cascade slope and Eastern Oregon lowlands; fairly common on the Coast (headlands, beaches with carcasses); rare in the high Cascades. Autumn concentrations along ridges and the Gorge (estimate).
- Western *C. a. meridionalis* is the most migratory race, reaching South America [1]. Juvenile: grey/dusky head with black-tipped bill, duller plumage; adult head red.

## Measurements
| | value | source |
|---|---|---|
| length | 62-81 cm | [1] |
| wingspan | 150-200 cm (Oregon ~170-180, estimate) | [1] |
| mass | 0.8-2.4 kg; northern birds ~2 kg | [1] |
| tail | long, slim, ~28-30 cm (estimate) | [1] |
| min sink rate | ~0.6 m/s (2 ft/s); black vulture 2.6 ft/s | [4] |
| wing loading | not found; ~2.5-3 kg/m2 (estimate, ~2 kg / 0.7-0.8 m2) | estimate |

Model: length 70 cm = ~11 voxels, wingspan 175 cm = ~28 voxels, tail ~29 cm = ~4.5 voxels.

## Proportions (side-01, side-02; estimated)
Head tiny ~8% of length (bill ~3%, ivory hooked); neck ~12% (bare red, hunched); body ~48% (long, slender, depth/length ~0.30); tail ~30%, extends beyond folded wings. Pale pink-white legs, ~8 cm tarsus visible (1.3 voxels). Wingtips near the tail tip. Perches hunched; often stands with wings open (spread-perched-01) to sun-dry/warm.

## Plumage map
Hex = palette.py medians; photos are saturated/lit, tolerance +/-10%.
| region | colour / hex | pattern, notes |
|---|---|---|
| head (adult) | red; photo clusters #d85f87 / #da8aa4 (side-01 .30 .10 .40 .22; back-01 head), real colour closer to #c8344c-#d65a6a (estimate) | bare wrinkled skin; FIELD MARK at 10-20 m |
| bill | ivory/pale horn ~#e8dfc5 (estimate) | |
| neck | dark brown ruff at base | |
| body, mantle | blackish-brown, median #624a4d (side-01 .40 .30 .65 .55); dark #2c2128 | feathers pale-edged, scaled look |
| wing coverts upper | brown #5b4d41-#7c5f5f, pale edged | |
| flight feathers upper | dark brown/black | |
| underbody + underwing coverts | blackish #1b1813, #100f10 (flight-under-01) | dark leading half of wing |
| underwing remiges | silvery-grey, true ~#9a9a9e-#b3b0aa (estimate; photos sky-contaminated, flight-under-04 backlit .45 .30 .70 .55 median #5b4d41, translucent edges #7a8a98) | two-toned wing: dark coverts / pale flight feathers, the main field mark from the ground |
| tail | blackish-brown #3a2f26-#51453a | long, slightly rounded |
| legs/feet | flesh-pink (#908e6b in photo), often whitewashed | |
| eye | dark brown | |
Silhouette from below: long broad wings, six deep finger slots, small pale-red head, tail long; wings in a shallow V (~20 degrees dihedral), rocking side to side.

## Behaviour (for the AI)
- Activity: diurnal; leaves roost 2-3 h after sunrise when thermals begin; returns 1-2 h before dusk; at night body temperature drops ~6 deg C to 34 deg C [1].
- Habitat and perch: open country, farms, forest edges, hillsides, gorges, roads. Communal roosts (few to 100+) in dead trees, conifers, towers, cliff ledges [1]. Perch 5-30 m.
- Foraging: soars low (often 15-60 m; <50 m along forest edges when thermals are weak [3]) quartering for carrion by smell (ethyl mercaptan, large olfactory lobes [1]) and by watching other scavengers. Eats roadkill, livestock, fish, marine mammals. Spirals down, lands 5-30 m from the carcass, walks in; hisses and shoves in groups of 3-20. Cannot kill; weak feet. Sometimes vomits to take off [1].
- Locomotion on ground: heavy walk/hop; running hops and several flaps to take off [1].
- Flight: static soarer, flaps very rarely [1]; min sink ~0.6 m/s [4]; soaring airspeed ~10-14 m/s, glide ratio ~12-15:1 (both estimates); thermal circle radius ~10-25 m (estimate, black vulture 12-18 m [5]); climb 1-3 m/s (estimate); typical height 50-300 m above ground, 1,000+ m on migration (estimate); flap rate when flapping ~2.5-3.5 Hz (estimate). Wings in shallow V, teetering; tail twisted for balance.
- Social: loosely gregarious; kettles of 5-50+ on thermals/migration; pairs on territory; family groups until autumn [1].
- Response to people: wary on ground, flush ~50-100 m (estimate); at nest/threat regurgitates foul material or feigns death [1].
- Vocal: essentially voiceless; hisses, low grunts; nestlings hiss.
- Interactions: mobbed by crows/ravens; red-tails and eagles dominate at carcasses; black vultures and condors follow it to food [1].

## Vintage Story mapping (proposal)
- Climate: 5-30 deg C (summer), rainfall 0.15-0.7, forest density low (open/edges); sunny weather needed for thermals; cliffs/rocks for nests; strongly attracted to dead animals/carcasses.
- Season: April-September (absent Dec-Feb); diurnal 09:00-17:00; soaring only in sunny conditions; roost evening/dawn.
- Group size 1-5, kettles up to 8-12 (estimate); rarity vs robin = 0.04-0.1 (estimate).
- AI tasks: thermal soaring circle (30-150 m above ground, dihedral teeter), carrion detection (100-200 m radius, spiral down, feed), roost on snags/rocks, wing-spread sunning, hiss/vomit defence. Animations: perch idle, wing spread, hop-run takeoff, slow flap, soar with teeter, landing, walk, head-dip feed.

## Sounds
- AmbientsBird: none.
- [Turkey Vulture.ogg](https://commons.wikimedia.org/wiki/File:Turkey_Vulture.ogg): G. McGrane (Badgermcgrane), public domain (PD-self), 20 s, Gainesville FL; vocalization type not stated (hiss/grunt likely).
- No hiss-specific Commons file found; xeno-canto has recordings (check per-file licence for NC/ND).

## Reference photos
| file | view | form | page | author | licence |
|---|---|---|---|---|---|
| side-01.jpg | side | adult | https://commons.wikimedia.org/wiki/File:Turkey_vultures_(01731).jpg | Rhododendrites | CC BY-SA 4.0 |
| back-01.jpg | back | adult | https://commons.wikimedia.org/wiki/File:Turkey_vultures_(Cathartes_aura)_in_Santa_Rosa_(01757).jpg | Rhododendrites | CC BY-SA 4.0 |
| front-01.jpg | front | adult | https://commons.wikimedia.org/wiki/File:Urubu_a_tete_rouge_-_Turkey_Vulture.jpg | This illustration was made by Samuel Blanc.
If you plan on using it, an email to samuel @ sblanc.com would be greatly appreciated. | CC BY-SA 3.0 |
| side-02.jpg | side | adult | https://commons.wikimedia.org/wiki/File:Turkey_vulture_(Cathartes_aura)_Orange_Walk.jpg | Charles J. Sharp | CC BY-SA 4.0 |
| spread-perched-01.jpg | behaviour-wings-spread | adult | https://commons.wikimedia.org/wiki/File:Turkey_vultures_(Cathartes_aura)_(01747).jpg | Rhododendrites | CC BY-SA 4.0 |
| flight-under-04.jpg | flight-under (backlit, wings partly flexed) | adult | https://commons.wikimedia.org/wiki/File:Juvenile_Turkey_Vulture_(Cathartes_aura)_-_Flickr_-_Gregory_Slobirdr_Smith,_crop.jpg | Gregory "Slobirdr" Smith | CC BY-SA 2.0 |
| flight-under-01.jpg | flight-under | adult | https://www.inaturalist.org/observations/314894298 | (c) Tser, some rights reserved (CC BY) | cc-by |
| flight-under-02.jpg | flight-under | adult | https://www.inaturalist.org/observations/364880703 | (c) John Clonce, some rights reserved (CC BY) | cc-by |
| flight-under-03.jpg | flight-under | adult | https://commons.wikimedia.org/wiki/File:Turkey_vulture_(Cathartes_aura)_in_flight.JPG | Charles J. Sharp | CC BY-SA 4.0 |
| soar-silhouette-01.jpg | flight-silhouette | adult | https://www.inaturalist.org/observations/315880161 | (c) Tser, some rights reserved (CC BY) | cc-by |

Notes: flight-under-01/02/04 and soar-silhouette-01 show dihedral and the two-toned underwing; flight-under-04 is backlit (translucent silver flight feathers). No true dorsal flight view among candidates; spread-perched-01 shows the dorsal wing.

## Sources
1. https://en.wikipedia.org/wiki/Turkey_vulture
2. Cornell All About Birds Turkey Vulture (blocked to automated fetch; not used)
3. https://hal.umontpellier.fr/hal-02393999/document (vultures soar under 50 m along forest edges)
4. https://web.stanford.edu/group/stanfordbirds/text/essays/Soaring.html (min sink 2 ft/s)
5. https://arxiv.org/pdf/2409.03849 (circling radius 12-18 m, black vulture/frigatebird/pelican)
6. https://commons.wikimedia.org/wiki/File:Turkey_Vulture.ogg
7. iNaturalist and Wikimedia Commons photos (refs.json)
