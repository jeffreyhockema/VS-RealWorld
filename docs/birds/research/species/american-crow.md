# American Crow (*Corvus brachyrhynchos*)

Code: `american-crow` · Family: Corvidae · Archetype: corvid (large all-black)
AmbientsBird sound key: none (needs an openly licensed recording, see Sounds)

## Oregon status
- Very common resident west of the Cascades; abundant in the south Willamette Valley, fairly common in the Coast Range lowlands and west Cascade foothills; records are spread evenly through the year [1].
- Willamette Valley / Portland: breeding pairs everywhere in town and farmland; huge winter roost downtown Portland: counted since Nov 2017, over 10,000 birds, about 13,700 in a 120-block downtown area (one count), and over 22,000 in January 2024 (count by Gary Granger and Rebecca Provorse, citizen science); the roost roughly tripled in under a decade [5][6]. The birds stage in the Park Blocks around dusk then fly to the roost sites; the peak is November to March; Harris's hawks have been used by the Portland Metro Chamber since 2019 to haze them away [6].
- Coast: common along beaches, estuaries and towns; the coastal birds (the Pacific "caurinus" type, formerly Northwestern Crow, merged into the American Crow by the AOS in 2020) are slightly smaller with a hoarser voice (flight-side-09 is a caurinus from Vancouver Island); the field distinction is unreliable [4].
- Cascades: uncommon above the montane forest; found in lower valleys, campgrounds and pass roads. Klamath/Siskiyou: common in valleys (Rogue, Klamath basins). Eastern Oregon: common near farms, towns and rivers; more widespread in irrigated valleys and wintering flocks of hundreds[1][4].
- No eBird frequency figure obtained; as a guideline the crow is among the most frequently reported birds in western Oregon (estimate).
- Forms: *C. b. hesperis* (western) is the Oregon form; *caurinus* on the coast. Identification versus Common Raven (also resident in Oregon): the raven is distinctly larger [4] (about 60-68 cm and 0.7-1.5 kg, general knowledge, not from the fetched pages), with a heavier, deeper bill, shaggy throat feathers, a wedge/lozenge-shaped tail, long soaring/gliding flight, a deep croaking "kronk", a bigger head and more often in pairs; the crow has a fan-shaped (squared) tail, flaps nearly continuously, and says "caw" [4].

## Measurements
| | value | source |
|---|---|---|
| length | 40-53 cm (typical ~45 cm); the source says the tail is about 40% of the length, photos suggest nearer 30% | [4] |
| wingspan | 85-100 cm | [4] |
| mass | 316-620 g (males larger) | [4] |
| tail / bill / tarsus | tail 13.5-19 cm; bill 3-5.5 cm (varies by location); tarsus 5.5-6.5 cm; wing chord 24.5-33 cm | [4] |
Derived for the model: length 45 cm = 7.2 voxels (~7); wingspan 92 cm = 14.7 voxels (~15).

## Proportions (from side-adult-01.jpg; Commons, adult perched; estimates)
- Bill tip at x=0.08 to tail tip at x=0.96 of the frame (0.88 of the width = 100% of the length): bill ~13%, head ~17% (from the back of the bill to the nape), neck and body ~42%, tail ~28%.
- Bill: strong, deep, slightly arched culmen with a rounded tip and visible nasal bristles covering the base; the lower mandible is slightly shorter; length ~ the head length.
- Body depth/length ~0.30 (the body is slim and "thinner" than a raven; belly narrows to the tail); leg height visible when perched ~15% of total (long black legs, tarsus 6 cm).
- Folded wing tip reaches to about 2/3 of the tail length (wing tips end ~ 4-5 cm short of the tail tip).

## Plumage map
Sexes alike. Adults are black overall with a purple-blue gloss on the upperparts in direct light and a bronzy/green gloss on the head only in some lighting. Juveniles are duller, brown-black, with a fine pink-grey gape and blue-grey eyes (side-juvenile-03). Measured with `tools/refs/palette.py` on docs/refs/american-crow/side-adult-01.jpg (adult in strong, even sun; boxes x0 y0 x1 y1):

| region | colour / hex (measured) | box | pattern / notes | field mark at 10-20 m |
|---|---|---|---|---|
| base black (head, breast, belly) | #151516 to #292929 | 0.40 0.55 0.55 0.65 / 0.28 0.12 0.34 0.20 | solid, matte-looking black, a slight brownish tinge when worn | YES: all-black |
| back / mantle | #2e2e2f, sheen #57585e | 0.45 0.34 0.58 0.40 | scaly sheen from feather edges | no |
| wing coverts and secondaries | #252629, sheen (blue-grey) #45474a to #717379 | 0.50 0.42 0.65 0.50 | glossy, separate feather edges visible: blue-violet sheen in the sun | no |
| tail (upper) | #282625 with a slight sheen #4a4a4b | 0.78 0.58 0.88 0.68 | broad, squared or slightly rounded fan; each feather black | yes: fan tail |
| bill | #20201e (black), tip and edges sheen #575c60; nasal bristles | 0.09 0.18 0.15 0.22 | thick, curved, all black (the pale patch at the base of the bill in the photo is a food-pale reflection) | yes: heavy black bill, not as thick as a raven |
| eye | dark brown/black; juvenile blue-grey | | | |
| legs and feet | black (grey-lit #8f9b9b is reflection) | 0.43 0.72 0.47 0.82 | long black legs | |
| gloss colours (documented separately from base black) | purple-blue #45474a / #717379 (body in sun), green-bronze on head in some lighting | see inat-590754143 (side-ground-02.jpg: strong blue-purple sheen over the wing and back) | the iridescence: blue-violet over the back, wings and tail; green only on the head/neck at some angles | |
Lighting note: crow "black" varies a lot with light: shade = #101012; sun with sky reflection = blue-violet #3a3a55 highlights; use #1a1a1c base and #3a3d4c as the gloss accent.

## Behaviour (for the AI)
- Activity: diurnal; leaves the roost at dawn in flight lines, forages through the day, returns to the roost 30-60 minutes before sunset (estimate); roosts in winter from late October to March in Oregon [5][6].
- Habitat and perch: farmland, lawns, parks, suburbs, beaches, landfills and tidal flats; perches on tree tops, utility poles, wires, rooftops, light posts, streetlights, fence posts, 3-25 m typical perch height (estimate); builds a stick nest in the crown of a conifer or deciduous tree 5-20 m up (estimate).
- Foraging: omnivore; walks (with some hops) on the ground; picks up insects and earthworms, grain, nuts, acorns, carrion, road-kill, garbage, shellfish (dropping them on hard surfaces), eggs and nestlings, and small mice and frogs [4]; uses tools (rare); caches food.
- Locomotion on ground: walks with a deliberate, confident stride (head-bobbing), hops to move fast, can run.
- Flight: steady, direct, rowing wingbeats; wingbeat ~3-4 Hz (estimate, mass-scaling), cruising speed ~11-14 m/s (estimate; flapping nearly continuously, "rarely flies more than a few seconds without flapping" [4]), occasional short glides, rarely soars (a raven is the long soarer); flight height 5-50 m on commuting flights, up to 200 m moving to the roost. Take-off: crouch and a strong leap with a few quick deep flaps, landing on branches with a flare of the fan tail.
- Social: pairs, family groups of up to 15 (offspring stay and help raise the new brood; cooperative breeding) [4]; foraging flocks of 5-50 outside the breeding season; communal winter roosts of hundreds to tens of thousands (Portland downtown 10,000-22,000+) [5][6]. In late summer-autumn young birds flock with non-breeders.
- Response to people: urban crows allow 5-15 m approach and often less; rural/hunted crows flush at 40-100+ m (estimates); flees up into a tall tree or pole, then watches from a distance; gives alarm "caws" that alert the whole neighbourhood. Recognises individual human faces and holds grudges (documented in research; general knowledge, no citation fetched).
- Vocal behaviour: loud "caw-caw-caw" (short, rapid, with a head thrust and a flick of the tail, [4]), rattles, coos, and "kaa"; mimics other sounds occasionally [4]; the Pacific coast type has a hoarser voice. Calls from a high exposed perch; nestlings beg with a nasal "ah-ah".
- Interactions: mobbing is a signature: crows gather (5-50) to chase hawks, owls (great horned owl, red-tailed hawk), eagles and cats, with loud caws and dives; the mob follows the target for 100-300 m (estimate). A pair will chase a red-tailed hawk from its nest [4]. Predators: great horned owls, red-tailed hawks, peregrines, eagles; West Nile virus has cut populations up to 45% since 1999 [4]. Clutch 3-6 eggs, incubation 18 d, fledge ~36 d [4]; lifespan average 7-8 years [4].

## Vintage Story mapping (proposal)
- Climate: broad, temperature 0-28 deg C, rainfall 0.2-0.9, forest density 0.0-0.6 (prefers edges and open ground with scattered trees), near water and villages/ruins/farms a plus, altitude 0-1500 m.
- Season presence: year-round; winter density of flocks ~2x summer near settlements; a roost mechanic (hundreds of crows converging at dusk in a favoured tree grove or at a settlement) in autumn to winter (Nov-Mar) is the standout behaviour.
- Time of day: diurnal; commute to feeding grounds at dawn, roost return before dusk.
- Group size: pairs 2, family 3-8, foraging flocks 5-20, roost aggregate 50-500 (scaled down). Rarity relative to a robin = 1.0: about 1.0 near farmland and villages, 0.4 in forest edges, 0.1 in dense forest.
- AI tasks: ground-forage-walk, perch-in-treetop and caw, flush (up into a tall tree, then caw), flock-follow, dawn flight-out and dusk roost-return, mobbing of raptors and owls, scavenging (carrion/items), pecking. Animations: walk with head-bob, caw (head thrust), flap flight (rowing), fan-tail landing, head tilt, preen.

## Sounds
- AmbientsBird: none for the American Crow.
- Openly licensed recordings (Commons copies of xeno-canto recordings, all by Jonathon Jongsma, CC BY-SA 3.0; none downloaded):
  - https://commons.wikimedia.org/wiki/File:Corvus_brachyrhynchos_-_American_Crow_-_XC112598.ogg (CC BY-SA 3.0, call)
  - https://commons.wikimedia.org/wiki/File:Corvus_brachyrhynchos_-_American_Crow_-_XC115429.ogg (CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Corvus_brachyrhynchos_-_American_Crow_-_XC80525.ogg (CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Corvus_brachyrhynchos_-_American_Crow_XC110263.mp3 , _XC112829.mp3 , _XC164832.mp3 (CC BY-SA 3.0)
  Recording localities not checked; BY-SA share-alike applies to the audio asset.

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-adult-01.jpg | side-perched | adult | https://commons.wikimedia.org/wiki/File:2014-04-29_01_Northwestern_crow_(Corvus_brachyrhynchos_caurinus).jpg | Gordon Leggett | CC BY-SA 4.0 |
| side-ground-02.jpg | side-perched | adult, blue-purple gloss visible | https://www.inaturalist.org/observations/326204636 | (c) Tser, some rights reserved (CC BY) | cc-by |
| side-juvenile-03.jpg | side-perched | juvenile/young (browner, pale gape) | https://commons.wikimedia.org/wiki/File:Corvus_caurinus_(profile).jpg | IanarÃ© SÃ©vi | CC BY-SA 3.0 |
| head-detail-04.jpg | head-detail | adult | https://www.inaturalist.org/observations/331531091 | (c) Tser, some rights reserved (CC BY) | cc-by |
| head-back-05.jpg | head-detail | adult, bill/nasal bristles | https://commons.wikimedia.org/wiki/File:20240204_american_crow_646_PD204773.jpg | Paul Danese | CC BY-SA 4.0 |
| side-post-06.jpg | side-perched | adult on post | https://www.inaturalist.org/observations/333391113 | (c) Bob Miller, some rights reserved (CC BY) | cc-by |
| flight-under-07.jpg | flight-under | adult, wings spread from below | https://commons.wikimedia.org/wiki/File:American_Crow_(Corvus_brachyrhynchos_in_flight_(33333522342).jpg | Mark Nenadov | CC BY 2.0 |
| flight-under-08.jpg | flight-under | adult, from below | https://commons.wikimedia.org/wiki/File:American_crow_in_flight_at_sunrise_(23537872215).jpg | Russ | CC BY 2.0 |
| flight-side-09.jpg | flight-side | adult (caurinus) low over water | https://commons.wikimedia.org/wiki/File:American_crow_(Corvus_brachyrhynchos_caurinus)_in_flight_Quatsino.jpg | Charles J. Sharp | CC BY-SA 4.0 |
| wing-tail-spread-10.jpg | flight-top | dead bird, wing and tail spread (Oregon) | https://www.inaturalist.org/observations/108558024 | (c) Matt Muir, some rights reserved (CC BY) | cc-by |
Oregon photos: wing-tail-spread-10 (a dead bird with the wing and tail spread open, Oregon iNaturalist, the only top view of the wing/tail fan), others are from Commons (Pacific Northwest/other); the two from-below flight photos show the wing: long, finger-like primaries spread at the tip, rounded (not pointed) wing, short fan-shaped tail. No live top-view flight photo.

## Sources
1. ODFW Crows, Jays and Magpies: https://myodfw.com/wildlife-viewing/species/crows-jays-and-magpies
2. Portland roost counts: https://wweek.com/outdoors/2024/12/20/over-22000-crows-roosted-in-downtown-portland-last-winter-portland-researchers-find
3. Crows in Portland, Oregon: https://en.wikipedia.org/wiki/Crows_in_Portland,_Oregon ; OPB: https://www.opb.org/article/2023/04/11/crows-took-over-downtown-portland-then-they-left-what-happened/
4. Wikipedia, American crow: https://en.wikipedia.org/wiki/American_crow
5. Portland State UERC poster, Counting Crows: https://pdxscholar.library.pdx.edu/uerc/2020/posters/21
6. Portland Mercury / KPTV coverage of the pre-roost staging: https://www.kptv.com/2025/03/05/i-like-mystery-meet-man-counting-all-portlands-crows/
7. Photo palettes: docs/refs/american-crow/side-adult-01.jpg
