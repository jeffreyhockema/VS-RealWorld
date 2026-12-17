# Western Meadowlark (*Sturnella neglecta*)

Code: `western-meadowlark` · Family: Icteridae (blackbirds, orioles) · Archetype: medium-passerine (ground-foraging open-country songbird; fence-post singer)
AmbientsBird sound key: none. AmbientsBird has an Eastern Meadowlark (*Sturnella magna*) recording, but it is NOT a good stand-in: the Eastern song is a few simple, slurred whistles ("see-you, see-yeeer"), while the Western song is a longer, flute-like, bubbling, descending warble (see Sounds).

## Oregon status
- Oregon state bird (chosen by schoolchildren, ratified 1927; reclassified "state songbird" in 2017 with the osprey as state raptor) [1][2].
- Year-round in Oregon, but the population shifts: most eastern-Oregon breeders leave the state in winter, and winter numbers statewide are generally higher than breeding numbers (northern/eastern birds move in) [1].
- Eastern Oregon (shrub-steppe, bunchgrass, hay and pasture, e.g. Blue Mountain prairies, Harney Basin): widespread, common to abundant breeder March to September; one of the most widely distributed open-country birds; sparse in Dec-Feb (some stay at low elevations) [1][3]. Singing begins late Feb to March.
- Willamette Valley: scarce and declining (listed Oregon Conservation Strategy species; valley population reported < 1,500 birds by 2015). Breeds in grass-seed fields, pastures and fallow fields; winter flocks of 50 or more are reported west of the Cascades [1][3][4].
- Rogue Valley / Klamath-Siskiyou: strongest western-Oregon breeding stronghold [1][3].
- Coast: scattered breeders in dune grass, pasture and headlands; winter flocks on pasture [1].
- Cascades: only in open meadows/lowland edges; absent from closed forest. (estimate)
- No eBird frequency figure obtained (eBird was not reachable); relative abundance above is from ODFW and the Oregon Encyclopedia.
- Forms: the Oregon bird is the nominate western form. Visual difference from Eastern Meadowlark: paler, greyer upperparts, yellow of the throat extends onto the malar (cheek) so the yellow reaches further up the face; whiter flanks; less buff. Eastern is not found in Oregon [5].

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 20-26 cm (typical adult ~23 cm) | [5] (Wikipedia gives 16-26 cm; the lower end looks too small) |
| wingspan | 35-41 cm (Wikipedia: 41 cm) | [5] |
| mass | 89-115 g (males heavier than females) | [5] |
| tail / bill / tarsus | tail ~7-9 cm (estimate from photo); bill ~2.5-3 cm; tarsus ~3.5 cm (estimate) | estimates from side-adult-01 |
Derived for the model: length 23 cm = 3.7 voxels (~4); wingspan 38 cm = 6.1 voxels (~6); mass-scaled body is a chunky 2-voxel-deep teardrop.

## Proportions (from side-adult-01.jpg, side-adult-03.jpg; all estimates)
- Total length 100%: bill ~11% (long, sharply pointed, conical, straight), head (excluding bill) ~14%, neck+body ~50%, tail ~25% (short, wedge-shaped, held a bit raised or cocked when singing).
- Body deep and plump: depth/length ~0.40; breast prominent, shoulders pushed forward in the upright singing posture (body angle 50-60 degrees from horizontal when singing, 20-30 degrees when feeding).
- Legs: long, strong, pinkish-flesh; ~3.5 cm of leg visible when perched (about 15% of length); toes long (ground walker).
- Folded wing tip reaches about to the base of the tail (not past the tail tip).

## Plumage map
Sexes similar (male slightly larger, black V bolder in breeding); there is a seasonal change: fresh fall plumage has buff tips that mask the yellow breast and black V (dull in Sept-Feb), wearing off by spring to the bright breeding look. Colours are measured with `tools/refs/palette.py` on docs/refs/western-meadowlark/side-adult-01.jpg (CC BY-SA, Pacific Coast breeding adult, direct light) unless noted; boxes are fractions x0 y0 x1 y1; the quantised palette also picks up green grass at the edges, ignore the green values (#5a8005 etc.).

| region | colour / hex (measured) | box | pattern / notes | field mark at 10-20 m |
|---|---|---|---|---|
| breast and belly (centre) | bright lemon-yellow #d8b704 (lit), #b09a03 (shaded) | 0.33 0.52 0.48 0.66 | solid yellow from the throat to the lower belly, fades to white at undertail | YES: the key mark |
| throat and malar | yellow #c4a606 to #dcbc36 | 0.345 0.25 0.375 0.30 | yellow extends up the cheek side (a western character) | yes |
| black breast V ("necklace") | black #010101 | 0.35 0.40 0.39 0.46 | crescent/V on the upper breast, bold in breeding plumage; in fall it is edged with buff | YES |
| lores / supraloral | yellow-orange #e8b30c | 0.32 0.205 0.36 0.22 | small yellow patch in front of the eye | partial |
| crown | striped: dark brown #5e4e4b, buff #9c9186, pale median stripe #e3dedb | 0.42 0.20 0.50 0.23 | 3 dark/2 pale longitudinal stripes with a pale median crown stripe, pale supercilium | partial |
| cheek / ear coverts | greyish-buff #a49a9a with dark #342928 streak behind the eye | 0.40 0.26 0.47 0.31 | dark eyeline | no |
| nape, back, mantle | streaked brown: buff #ad917f, cream #d5c5bd, dark brown #3d2e1b | 0.60 0.56 0.68 0.64 | each feather dark centre with buff/cream edge: gives a barred/scaled scaled look | pattern only |
| wing coverts / secondaries | brown #968864 with dark bars #3d2e1b | same | barred secondaries and tertials | no |
| flanks | white to pale buff #c3c0ac with black streaks #41351e | 0.55 0.62 0.62 0.68 | heavy streaking on a white flank | yes (breaks the yellow) |
| tail (upper) | brown/grey with dark bars; outer tail feathers WHITE (about 3 outer feathers each side) | photo flightx/side-adult-09 | white outer tail flashes on take-off and landing (best flight mark) | YES in flight |
| bill | grey-horn #a4aeab to #767780, paler lower mandible | 0.21 0.195 0.28 0.21 | long, pointed, conical | no |
| eye | dark brown/black #282913 | | | |
| legs and feet | pinkish-brown (flesh) | | long strong toes | no |
| undertail coverts | white to pale yellow | | | |
Juvenile: buffier, paler yellow, black V reduced to a few spots (no photo, descriptive from [5]); fall adults similar.
Lighting note: yellow reads orange-yellow in warm light; the model should use #e0bb04 for the base yellow, #b09a03 as shade.

## Behaviour (for the AI)
- Activity: diurnal. Males begin singing before sunrise (dawn song ~30-45 min before sunrise, estimate) and sing most strongly in the first 3 hours, then again at dusk; song perch rotates around the territory.
- Habitat and perch: grassland, pasture, sagebrush steppe, hay and grass-seed fields, dune grass. Perches on fence posts and fence wire (the iconic behaviour), utility wires, sagebrush tops, small shrubs, boulders, bales, 0.8-2.5 m typical perch height (estimate; wires and poles up to ~6 m) [6]. Never in closed forest.
- Foraging: walks and probes on the ground and in short vegetation; "gaping" with the bill to prise open soil and grass clumps; insects (grasshoppers, beetles, caterpillars) in summer, seeds and waste grain in winter; nestlings fed almost entirely insects [5].
- Locomotion on ground: walks (not hops), often with a flick of the tail; runs and crouches into grass when alarmed.
- Flight: distinctive stiff, rapid fluttering wingbeats alternating with short glides ("quail-like" burst-and-sail, flap/glide) [6]; wingbeat ~8-10 Hz in the flapping bursts (estimate, from mass/wingspan scaling), cruising speed ~11-14 m/s (estimate); typical flight height 1-5 m low over the grass; white outer tail feathers flared on take-off and landing. Territorial "pursuit flights" up to ~3 min, and a "jump flight" (springs a few feet straight up, wings fluttering, legs dangling) as a courtship display [6].
- Social: territorial in the breeding season (one male may have 2 females; territory ~2-8 ha, estimate); in winter flocks of 10-100+ (flocks of 50+ west of the Cascades [3]), often mixed with other blackbirds, horned larks and starlings (estimate).
- Response to people: flush distance ~15-40 m on foot; a singing male on a post often tolerates approach to ~20-30 m (estimates; vehicles are tolerated at much closer range). Flees low across the field with the white tail flash, lands on the next post 50-200 m away, or drops into the grass and runs. Alarm: a sharp rattle ("dzert") and a harsh "chuck".
- Vocal behaviour: song from exposed perch (post, wire, sagebrush top), head thrown back and bill pointing up; typical song ~2 s long (estimate), repeated every 10-20 s while the male is active; also a song in flight (singing during a flutter flight) [6].
- Interactions: nest is a domed grass cup on the ground (roofed with woven grass), incubation 13-15 d, fledge at 10-12 d, sustained flight ~21 d, two broods possible; mowing destroys nests; cowbird parasitism [5]. Predators: raptors (Northern Harrier, Prairie Falcon, Cooper's Hawk, shrikes take juveniles), snakes, coyotes. Bobbing and flicking the white tail when alarmed.

## Vintage Story mapping (proposal)
- Climate: temperature roughly 5-22 deg C (VS temperate), rainfall 0.15-0.55 (dry to moderate: grassland, steppe, farmland), forest density 0.0-0.15, near water not required, altitude low to mid (sea level to ~1500 m).
- Season presence: spring-summer (Mar-Sep) is the full-density breeding season with singing males; in winter keep about 25-40% of the summer density in lowland grassland as flocks (estimate).
- Time of day: peak at dawn (singing) and the first 3 h, again at dusk; mid-day mostly foraging, quiet.
- Group size: 1 (singing male) in summer, loose flocks of 6-30 in winter (estimate). Rarity relative to a robin = 1.0: roughly 0.35 in grassland biomes, 0 in forest.
- AI tasks: ground-forage-walk (probe), perch-and-sing on fence posts/shrubs/wires, flush (low, short burst-and-glide flight, drop into grass), winter flocking; animations: walk, probe/peck, sing (head back, bill open), flutter-glide flight, tail flick, jump-display flight.

## Sounds
- AmbientsBird: none for the Western Meadowlark. The AmbientsBird Eastern Meadowlark clip (*Sturnella magna*) is the wrong song and should not be used for this species.
- Openly licensed recordings (all hosted on Wikimedia Commons, derived from xeno-canto, all CC BY-SA; check the licence on the file page at the time of use; none downloaded):
  - https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_-_Western_Meadowlark_-_XC104522.ogg (Jonathon Jongsma, CC BY-SA 3.0, song)
  - https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_-_Western_Meadowlark_-_XC104523.ogg (Jonathon Jongsma, CC BY-SA 3.0, song)
  - https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_-_Western_Meadowlark_-_XC104524.ogg (Jonathon Jongsma, CC BY-SA 3.0, song)
  - https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_-_Western_Meadowlark_-_XC76505.ogg (Jonathon Jongsma, CC BY-SA 3.0, song)
  - https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_-_Western_Meadowlark_XC254454.mp3 and ..._XC254455.mp3 (Jonathon Jongsma, CC BY-SA 4.0, song)
  - https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_-_Western_Meadowlark_XC550994.mp3 (Peter Wilton, CC BY-SA 4.0)
  Note: BY-SA applies to the audio itself; a mod using an adaptation must carry attribution and share-alike for that asset. Recording localities were not checked (some may be outside Oregon).

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-adult-01.jpg | side-perched | adult, breeding | https://commons.wikimedia.org/wiki/File:Western_Meadowlark.jpg | Kevin Cole from Pacific Coast, USA (en:User:Kevinlcole) | CC BY 2.0 |
| front-adult-02.jpg | front | adult | https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_GNP_02.jpg | Cephas | CC BY-SA 4.0 |
| side-adult-03.jpg | side-perched | adult | https://commons.wikimedia.org/wiki/File:Western_meadowlark_at_Seedskadee_National_Wildlife_Refuge_(27163235528).jpg | USFWS Mountain-Prairie | Public domain |
| side-post-04.jpg | side-perched | adult on post, dorsal/side | https://commons.wikimedia.org/wiki/File:Sturnella_neglecta1_(edit1).jpg |  | Public domain |
| head-singing-05.jpg | head-detail | adult singing | https://commons.wikimedia.org/wiki/File:WesternMeadowlark23.jpg | U.S. Fish and Wildlife Service. | Public domain |
| side-nonbreeding-06.jpg | side-perched | non-breeding/dull | https://www.inaturalist.org/observations/252889105 | no rights reserved | cc0 |
| front-adult-07.jpg | front | adult | https://www.inaturalist.org/observations/88774096 | (c) Brian Henderson, some rights reserved (CC BY) | cc-by |
| singing-oregon-08.jpg | behaviour | singing, Grant Co., OR | https://www.inaturalist.org/observations/363225730 | (c) John Clonce, some rights reserved (CC BY) | cc-by |
| side-adult-09.jpg | side-perched | adult, clean side profile | https://commons.wikimedia.org/wiki/File:Sturnella_neglecta_(western_meadowlark).jpg | James St. John | CC BY 2.0 |
No in-flight photograph of an adult meadowlark under CC licence was found (white outer tail feathers are therefore documented from text [6], not from a measured photo). side-adult-09 (James St. John) looks like a studio/mounted-quality pose; use side-adult-01 for colour.

## Sources
1. ODFW Western Meadowlark species page: https://myodfw.com/wildlife-viewing/species/western-meadowlark
2. Oregon Encyclopedia, Western Meadowlark: https://www.oregonencyclopedia.org/articles/western_meadowlark/
3. Oregon Conservation Strategy / SWAP Western Meadowlark: https://swap.oregon.gov/sgcn/western-meadowlark/ ; eBird PNW grassland birds of the Willamette Valley: https://ebird.org/pnw/news/grassland-birds-in-oregons-willamette-valley/
4. Wikipedia, Western meadowlark: https://en.wikipedia.org/wiki/Western_meadowlark
5. Wikipedia and Audubon field guide (as above and https://www.audubon.org/field-guide/bird/western-meadowlark)
6. Cornell All About Birds (Western Meadowlark) via search summary: https://www.allaboutbirds.org/guide/western_meadowlark (direct page returned HTTP 403 to the fetch tool)
7. Photo palette measurements: docs/refs/western-meadowlark/side-adult-01.jpg
