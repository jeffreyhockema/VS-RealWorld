# Mallard (*Anas platyrhynchos*)

Code: `mallard` · Family: Anatidae · Archetype: waterfowl
AmbientsBird sound key: none

## Oregon status
- Common to abundant resident statewide wherever there is open water: Coast (estuaries, lakes, sloughs), Willamette Valley (ponds, rivers, flooded fields, city parks), Cascades (lowland lakes, rivers, reservoirs; fewer at altitude and frozen lakes in winter), Klamath/Siskiyou (Klamath Basin is a major waterfowl area), Eastern Oregon (marshes, Malheur Basin, irrigated fields, rivers). The breeding population is resident; winter numbers rise greatly in the Willamette Valley, Columbia Basin and Klamath as northern birds arrive (October-March). General-knowledge summary; no eBird frequency figures retrieved (estimate).
- Pairs form in autumn (October-November); drakes leave the hen once she starts to lay (April-May) and gather in groups to moult from June [1].
- Forms: only the wild-type mallard in the wild; domestic-type and hybrid (mallard x Pekin, Muscovy x mallard) birds are common in city parks and show white, blotched, or large-bodied plumage; do not model them. Hybridisation with American black duck is irrelevant in Oregon.

## Measurements
| | value | source |
|---|---|---|
| length | 50-65 cm (body about two thirds of that) | [1] |
| wingspan | 81-98 cm; about 90 cm typical | [1] |
| mass | 0.7-1.6 kg; drake about 1.1 kg, hen about 1.0 kg (estimate) | [1] |
| wing chord / bill / tarsus | wing chord 25.7-30.6 cm, bill 4.4-6.1 cm, tarsus 4.1-4.8 cm | [1] |
Derived for the model (16 voxels = 1 m): length about 9 voxels (58 cm), wingspan about 14 voxels (90 cm), body height standing about 5 voxels, floating about 3 voxels.

## Proportions (from side-drake-01.jpg, swim-drake-01.jpg and swim-hen-01.jpg)
Estimates, fractions of total length (bill tip to tail tip), standing drake:
- head (crown to base of bill) 0.10; bill 0.11 (flat, broad, long); neck 0.17 (upright S when alert, tucked back when floating); body (breast to rump) 0.45; tail 0.12 (short, upcurved central curls in drake).
- body depth about 0.50 of body length (barrel body, deep keel); legs short and set well back: visible tarsus about 0.10 of length when standing. Webbed orange feet.
- folded wing tip reaches the tail base; the swimming bird sits with the rear up and the tail clear of the water.
- Swimming: body about 50-60% below the waterline, neck usually in an upright S, tail raised at an angle of about 20 degrees.

## Plumage map
Hex = k-means colour from `tools/refs/palette.py` on side-drake-01.jpg unless noted (box fractions are of the image, warm low sun, so whites read cream/warm and grays read buff).

### Drake (breeding / basic plumage, November to June)
| region | colour | notes |
|---|---|---|
| head and upper neck | iridescent bottle green; clusters `#283f20` (shadow) and `#5b9648` (lit) (0.54,0.20,0.64,0.32); true lit green about `#1f9a45` to `#2aa05a`, at some angles blue-violet or black (est.) | glossy; the iridescence is strong; texture one colour `#2f7a3a` mid-green |
| eye | black-brown | |
| bill | yellow-olive `#ab9859` to `#c8b173` (0.68,0.255,0.73,0.275); true clean yellow about `#d4c04a` (est.) | black nail at tip, drake bill is uniform yellow |
| white collar | thin white ring on the lower neck `#cdb9a2` as lit (white in neutral light) (0.548,0.375,0.58,0.385) | |
| breast | dark chestnut-purple `#3b251e` to `#916e54` highlight (0.57,0.43,0.64,0.55) | sharply bordered against the gray flank |
| flanks / belly | pale gray `#cdb295` as lit warm, neutral about `#bdbdb8` (est.); finely vermiculated | pale silvery gray |
| back / scapulars | gray-brown `#c6a88c` as lit warm, deeper `#906e52`; neutral about `#8f8a80` (est.) with brown cast | |
| rump / uppertail coverts | black | black "bar" at the rear |
| undertail coverts | black | |
| tail | white outer feathers `#ddcebd` (as lit) (0.11,0.69,0.21,0.74), grayish-brown central, 2-4 black upcurled central feathers ("drake curl") | white outer tail visible from behind and in flight |
| wing coverts | gray-brown | |
| tertials | brown `#48301f` to `#82634a` (0.20,0.64,0.32,0.68) with chestnut and black edges | |
| speculum (secondaries) | iridescent blue-purple, bordered above and below by black then white bars; photos read `#1b202c` unlit to `#2a3f8a` lit (est.) | visible folded as a blue patch with a white trailing edge, and fully visible in flight |
| primaries | gray-brown | |
| underwing | white to pale silvery-gray lining, darker flight feathers | flight-drake photos show a white wing lining |
| legs / feet | orange `#dc7949` to `#d07450` (0.44,0.83,0.485,0.89) | |

### Hen (and juvenile)
| region | colour | notes |
|---|---|---|
| crown and eye stripe | dark brown, black eye line through a buff supercilium | |
| cheek, throat | warm buff-tan, lightly streaked `#957359` to `#a3866e` (swim-hen-01.jpg 0.55,0.36,0.61,0.42; 0.50,0.45,0.58,0.52) | |
| breast, flanks, back | tawny-brown with dark chevrons and spots: ground `#573a26`/`#957258`, dark marks `#27190f` (swim-hen-01.jpg 0.42,0.62,0.58,0.78) | strongly mottled |
| belly | buff-white, mottled | |
| bill | orange with a dusky saddle (black patches on the top) and dark nail; in the curated swim-hen photo it is wet and looks gray | field mark: hen bill is orange, drake yellow |
| speculum | same blue as the drake with white borders | |
| tail | brown, whitish edge | |
| legs | orange, duller | |

### Eclipse plumage (drake, about June to September)
The drake moults into a female-like plumage after breeding and loses the flight feathers for about 3-4 weeks (flightless in July-August, estimate): brown mottled body, dark crown, duller, but the bill stays yellow and the head shows a dark brown-green wash and the chestnut breast remains visible as a darker patch (side-drake-eclipse-01.jpg). Both sexes also temporarily lose the speculum during the summer moult [1]. Eclipse drakes can still be told from hens by the olive-yellow bill and darker, plain head.

Field marks readable at 10-20 m: green head with a white collar and chestnut breast (drake), mottled brown (hen), orange feet, blue speculum with white borders (esp. in flight), white tail edges.

## Behaviour (for the AI)
- Activity: diurnal and crepuscular; feeds at dawn and dusk, moves between roost ponds and fields at first light and last light; also nocturnal feeding in winter.
- Habitat and perch: any shallow water, ponds, slow rivers, estuaries, parks, flooded fields; roosts on water or on shore, logs, mudbanks; on land walks and grazes; occasionally perches on logs or low branches near the water (nest in a hole, estimate). Not a tree-perching bird except for nesting.
- Foraging: dabbling (head down, tail up "upending") in water up to about 30-40 cm deep (estimate), also filtering the surface, grazing on grass, picking up grain in fields; diet is mainly plant matter with gastropods, insects and crustaceans [1]. Upends for 3-8 s (estimate).
- Locomotion on ground: walks with a rolling waddle (around 0.5-1 m/s, estimate); swims at about 0.5-1 m/s and paddles with alternating feet; sprints on the surface during take-off.
- Flight: fast, direct, strong; take-off is nearly vertical, springing straight up from the water with rapid wingbeats (no running start), then levelling out; wingbeat about 5-9 Hz (the pectoral cycle frequency of trained mallards was 8.4 Hz in slow level flight at about 3 m/s and 8.9 Hz in ascent [7]; free cruising is lower, estimate 5-6 Hz). Cruising speed typically 15-25 m/s (estimate; the 80-100 km/h often quoted is not in any source retrieved). Flies at 10-100 m height in lines, V-shapes or loose groups; landing by a long glide, feet forward, skidding onto the water. The wings make a whistling or whooshing sound on take-off [1].
- Social: pairs in the breeding season; family groups (hen with 6-12 ducklings in May-July); winter flocks of 10-1000 (estimate); drake groups in summer (moult). Mixed flocks with other dabbling ducks (American wigeon, gadwall, northern pintail, green-winged teal) and coots and geese.
- Response to people: in parks and on ponds with feeding, tolerates people at 0-5 m (habituated); wild birds in marshes flush at about 30-100 m (estimate); flushes with an explosive spring from the water and a flock-wide take-off, then circles. Hens with ducklings hiss and feign injury.
- Vocal behaviour: the hen gives the loud descending "quack" series, 2-10 quacks, getting quieter [1]; the drake gives a soft, raspy "rhaeb" and a whistle in courtship; hens give a shorter quack to ducklings and hiss when the brood is threatened [1]. Calls at dawn and dusk and in flight.
- Interactions: preyed on by raccoons, foxes, coyotes, snapping turtles, large fish and bullfrogs (ducklings), bald eagles, red-tailed hawks, peregrines, great horned owls, domestic dogs and cats. Courtship display in autumn and winter: head-pumping, grunt-whistle; pursuit flights where several drakes chase a hen; forced copulation attempts are common. Notable: tail-wagging and wing flapping after bathing; upending in groups.

## Vintage Story mapping (proposal)
- Climate: temperate (about -5 to 28 deg C), rainfall 0.2-1.0, forest density 0.0-0.5 (open or edges), requires shallow water (lake, river, pond, marsh) and nearby shore or meadow for grazing; altitude low to mid.
- Season presence: all year; winter has higher density in lowlands; hen with ducklings in about months 4-7 (estimate); eclipse males in months 6-9. Time of day: active dawn, dusk and day; roosting at night.
- Group size: 1-2 pairs spring/summer, 6-30 winter flocks (estimate); spawn rarity about 3-4 times a robin at suitable water (it is a very common bird; estimate).
- AI tasks: swim (idle drifting with head turns), dabble and upend, graze on shore, preen, flush (vertical take-off from water), flock flight in lines, landing glide on water, hen with ducklings following. Animations: swim paddle, dabble/upend, walk waddle, preen, wing flap (shake after bath), take-off (vertical, wings beating), fly, glide, land, quack (beak open).

## Sounds
- AmbientsBird: not present.
- Openly licensed (do not download):
  - Mallard calls, Jonathon Jongsma, xeno-canto XC112828 and XC62258, CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Anas_platyrhynchos_-_Mallard_XC112828.mp3 and https://commons.wikimedia.org/wiki/File:Anas_platyrhynchos_-_Mallard_XC62258.mp3 [2]
  - Female mallard muttering while foraging, Marie-Lan Taÿ Pamart, XC518422, CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Anas_platyrhynchos_-_Mallard_XC518422.mp3 [2]
  - Calls of a female mallard, Rye Grove, Surrey, CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Mallard_(Anas_platyrhynchos)_(W1CDR0001518_BD17).ogg [2]
  - Ducks landing in water (splash, wing noise), USFWS, public domain; https://commons.wikimedia.org/wiki/File:Ducks_landing_in_water.ogg [2]
  - Pekin duck and mallard on a pond, WaderClub, CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Pekin_duck_%26_mallard.ogg [2] (domestic-duck sounds in the mix; use only the mallard part)
  - Wild duck scene (Statsbiblioteket, Ruben collection, CC0); https://commons.wikimedia.org/wiki/File:3,1_Scene_fra_Vildanden.flac [2] (old film or stage recording; check suitability)
- No isolated, licence-clean recording of the mallard take-off wing whistle was found; the "Ducks landing" file has wing noise and splash. Layer a short whoosh with the quack series.

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-drake-01.jpg | side | drake | https://commons.wikimedia.org/wiki/File:Mallard_Ducks_at_Downsview_Park_15.jpg | Fabian Roudra Baroi | CC BY-SA 4.0 |
| swim-drake-01.jpg | swim | drake | https://commons.wikimedia.org/wiki/File:Mallard_(Anas_platyrhynchos)_02.jpg | Nrik kiran | CC BY-SA 4.0 |
| swim-hen-01.jpg | swim | hen | https://commons.wikimedia.org/wiki/File:Stockente_im_Feldsee_(NSG_Feldberg).jpg | Stephan Sprinz | CC BY 4.0 |
| side-pair-01.jpg | side | pair | https://commons.wikimedia.org/wiki/File:Anas_platyrhynchos_male_female.jpg | This picture was realized by Richard Bartz by using a Canon EF 70-300mm f/4-5.6 IS USM Lens | CC BY-SA 2.5 |
| side-drake-eclipse-01.jpg | side | drake-eclipse | https://commons.wikimedia.org/wiki/File:20240531_mallard_wethersfield_cove_PD207621.jpg | Paul Danese | CC BY-SA 4.0 |
| head-detail-drake-01.jpg | head-detail | drake | https://www.inaturalist.org/observations/146566279 | no rights reserved | cc0 |
| behaviour-dabble-hen-01.jpg | behaviour-dabble | hen | https://commons.wikimedia.org/wiki/File:Domestic_duck_bathing_and_splashing_in_a_pond_at_golden_hour_in_Don_Det_Laos_-_side_view.jpg | Basile Morin | CC BY-SA 4.0 |
| behaviour-wingstretch-hen-01.jpg | behaviour-wingstretch | hen | https://commons.wikimedia.org/wiki/File:Domestic_duck_waving_its_wings_and_shaking_the_head_at_golden_hour_in_a_pond_in_Don_Det_Laos.jpg | Basile Morin | CC BY-SA 4.0 |
| flight-drake-01.jpg | flight | drake | https://commons.wikimedia.org/wiki/File:Anas_platyrhynchos_flying.jpg | M.Buschmann | CC BY-SA 3.0 |
| flight-drake-02.jpg | flight | drake | https://commons.wikimedia.org/wiki/File:Anas_platyrhynchos_-New_Jersey_-USA_-male_flying-8.jpg | Keith | CC BY 2.0 |
| flight-hen-01.jpg | flight | hen | https://commons.wikimedia.org/wiki/File:Anas_platyrhynchos_-Texas,_USA_-female_flying-8.jpg | Manjith Kainickara from Dallas, Texas, USA | CC BY-SA 2.0 |
| flight-hen-02.jpg | flight | hen | https://commons.wikimedia.org/wiki/File:Flying_mallard_duck_-_female.jpg | Martin Correns | CC BY-SA 3.0 |

Notes: side-drake-01 is the key proportion and plumage photo (low warm light, so whites and grays read warm). swim-drake-01 and swim-hen-01 show the swimming posture. flight-drake-01/02 and flight-hen-01/02 show the flight posture and upper or lateral wing patterns (speculum and white borders); no clean underwing photo with the wings spread directly above was found, but flight-hen-01 shows the pale underwing lining. Photos are mostly from Europe and the eastern US; mallards in Oregon are the same species. Eclipse drake and dabbling hen are labelled in the file names.

## Sources
1. https://en.wikipedia.org/wiki/Mallard (size, plumage, moult, pair formation, calls, wing whistle; first 100000 characters read)
2. https://commons.wikimedia.org/w/api.php (Commons audio search and licences, read 2026-12)
3. https://www.allaboutbirds.org/guide/Mallard/overview (HTTP 403, not read)
4. https://api.inaturalist.org/v1/observations (Oregon research-grade photos)
5. Oregon seasonal abundance from general knowledge of the Birds of Oregon (Marshall et al.) and ODFW; not individually cited (estimate)
6. https://cob.silverchair.com/jeb/article-pdf/150/1/171/2640396/jexbio_150_1_171.pdf (Pennycuick, predicting wingbeat frequency; formula only)
7. https://cob.silverchair.com/jeb/article-pdf/204/3/495/2609498/jexbio_204_3_495.pdf (pectoral cycle frequency of trained mallards 8.4-8.9 Hz; from a search summary)
