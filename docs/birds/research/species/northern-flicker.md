# Northern Flicker, red-shafted form (*Colaptes auratus*, *cafer* group)

Code: `northern-flicker` · Family: Picidae (woodpeckers) · Archetype: woodpecker
AmbientsBird sound key: none

## Oregon status
- Common resident throughout western Oregon (Coast, Willamette Valley, Cascades foothills, Klamath/Siskiyou) in open woodland, forest edge, oak savanna, farmland edges, suburbs and burns; common breeder east of the Cascades in ponderosa/juniper/riparian woodland and aspen. Oregon birds are partial migrants: northern and high-elevation birds leave the Cascades and Eastern Oregon in autumn and winter numbers on the west side and in the Columbia Basin are boosted by migrants (spring movement from early April, return September-October [1]). Abundance is a general-knowledge summary (estimate); no eBird frequency figures were retrievable.
- Form: the red-shafted flicker (*C. a. cafer*, and the interior *collaris* in Eastern Oregon) is the Oregon bird. Visual differences from the eastern yellow-shafted form: salmon-red (not yellow) underwing, tail underside and shafts; gray face with a brown cap and no red nape crescent; males have a RED moustache (malar) stripe (black in the east); no black-bordered tan face [1]. Yellow-shafted birds are vagrants and intergrades occur on the eastern edge of the state. All curated photos below are red-shafted or Pacific-Northwest/western birds (see the uncertainty note under Reference photos).

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 28-36 cm (species); about 31 cm typical | [1] |
| wingspan | 42-54 cm; about 48 cm typical | [1] |
| mass | 86-167 g (species); red-shafted about 120-140 g (estimate) | [1] |
| tail / bill / tarsus | tail 7.5-11.5 cm, bill 2.2-4.3 cm (nostril to tip, long and slightly down-curved), tarsus 2.2-3.1 cm; tongue extends about 5 cm beyond the bill | [1] |
Derived for the model (16 voxels = 1 m): length about 5 voxels (31 cm), wingspan about 7.5 voxels (48 cm), body height perched about 2 voxels.

## Proportions (from side-female-02.jpg, side-male-01.jpg)
Estimates, fractions of total length (bill tip to tail tip, tail pointing down/back when on a post):
- head (crown to base of bill) 0.13; bill 0.09; neck short and thick (almost no visible neck) 0.08; body (nape to vent) 0.40; tail (stiff, tapered, braced against trunk) 0.28.
- body depth about 0.38 of body length (stocky, long-bodied).
- legs short: tarsus barely visible when perched upright on a post (about 0.07 of length). Zygodactyl feet.
- folded wing tip reaches roughly halfway down the tail.

## Plumage map (red-shafted)
Hex = k-means colours from `tools/refs/palette.py`; photos are cool/blue-lit so grays read slightly blue. Items marked (est.) are visual estimates.

| region | adult male | adult female | notes / pattern |
|---|---|---|---|
| crown | tan-brown cap `#745442` to `#927969` (head-detail-male-01.jpg box 0.355,0.235,0.45,0.29) | same | cap runs from bill base over crown to nape; warm cinnamon-brown |
| face / cheek / throat | soft gray `#767a83` to `#8a8f98` (head-detail-male-01.jpg 0.42,0.36,0.50,0.47); true hue approx `#8c8c8e` (est., removes blue cast) | same | face and throat uniformly gray, no stripes |
| malar (moustache) | red `#95292e` (head-detail-male-01.jpg 0.375,0.33,0.405,0.40) | absent (gray) | field mark for sex; small red nape patch is absent in red-shafted birds (a red mark seen on eastern birds) |
| eye | dark brown/black, small | same | |
| breast bib | black crescent `#0c0d0e` (head-detail-male-01.jpg 0.40,0.57,0.50,0.68) | same | big black crescent across upper breast; FIELD MARK at 10-20 m |
| breast / belly | warm cream-buff to pinkish-buff, `#aca9aa` as lit (cool), true about `#d8c7ac` (est.), densely spotted with round black spots | same | spots large and round, about 10 voxels across the chest |
| flanks | buff with black spots and some bars | same | |
| undertail coverts | cream with black bars | same | |
| nape / back / mantle | brown-gray barred: pale tan ground `#9a8670` (est.) with black crescentic bars | same | bars run across the back and folded wing; the pattern reads as a scalloped brown back |
| rump | WHITE patch, conspicuous in flight | same | field mark in flight: white rump above dark tail |
| wing coverts / tertials | same brown with black bars | same | no wing bars |
| primaries / secondaries (upper) | brown-gray with dark barring | same | |
| underwing | salmon-red `#b97452` to `#c38f7a` blurred in flight-under-male-01.jpg (0.64,0.20,0.78,0.31); true salmon about `#d9805a` (est.) | same | the red-shafted field mark; flash in flight, hidden when perched |
| tail upper | black, stiff pointed feathers | same | |
| tail under / shafts | salmon-red shafts, dark underside `#381408` (flight-under-male-01.jpg 0.78,0.47,0.88,0.50) | same | red shafts visible as a stripe on the central tail |
| bill | long, slender, slightly curved, dark gray to black `#393b42` | same | |
| legs / feet | gray `#555a64` | same | |
Juvenile resembles the adult; no distinct plumage needed.
Field marks readable at 10-20 m: white rump (flight), black bib, spotted belly, red moustache (male), salmon underwing and tail flash, tan-brown cap over gray face.

## Behaviour (for the AI)
- Activity: diurnal; most active morning and late afternoon. Males drum and call from early spring (February-April on the west side).
- Habitat and perch: open woodland and edges with snags, oak, poplar, fence posts and utility poles; perches on trunks (clinging with tail braced) and on horizontal limbs, unlike most woodpeckers; typical perch 2-15 m (estimate), ground feeding at 0 m.
- Foraging: ground-feeding specialist among woodpeckers. Hops and probes lawns and bare soil for ants and beetle larvae; ants alone can be 45% of the diet; the 5 cm barbed tongue extends beyond the bill [1]. Also bark gleaning and excavating rotten wood, plus fruit, berries and seeds, especially in winter. Practises "anting" (rubbing ants through feathers) [1].
- Locomotion on ground: hops with an upright posture, short hops (about 10-20 cm, estimate), with stops to probe.
- Flight: strongly undulating bounding flight (series of rapid flaps then a closed-wing glide), "roller coaster" [1]. Wingbeat rate not found in a source; estimate 6-9 Hz in the flapping phase, with flap bursts of 3-6 beats (estimate). Cruising speed estimate 12-16 m/s. Flies 3-20 m above ground, tree to tree, rarely high. Takes off with a quick upward flush and flashes salmon underwing and white rump.
- Social: solitary or pairs; loose groups of 5-30 on migration and on favoured ant-rich lawns in autumn and winter (estimate). Pairs defend territories; mixed with starlings and robins on lawns incidentally.
- Response to people: wary; flushes at roughly 10-25 m (estimate), flies to the nearest tree and moves round the trunk to hide; tolerant in suburbs (estimate 5-10 m).
- Vocal behaviour: loud "wik-a wik-a wik-a" territorial series and a long "kleer" call, plus the sustained laugh "ki ki ki ki" [1]; a soft "flick-a" in close pair contact [7]. Calls from exposed branches, trunks and tops of snags; also in flight.
- Interactions: drums on resonant objects (dead limbs, gutters, metal chimney caps) to defend territory; territorial display with head-swinging, wing-spread and tail-fanning to show the red underside [1]. Cavity excavator whose holes are reused by starlings, swallows, small owls and ducks. Preyed on by Cooper's and sharp-shinned hawks, falcons.

## Vintage Story mapping (proposal)
- Climate: temperate (about -5 to 25 deg C), rainfall 0.3-0.8, forest density 0.15-0.6 (edges and open woodland preferred over dense forest), altitude any below subalpine, near water not needed.
- Season presence: resident year-round; winter peak in lowlands (estimate), thinner in high forest in winter. Diurnal: peak at 0600-1000 and 1600-1900, low at midday.
- Group size 1-2; spawn rarity about 0.3 of a robin (estimate).
- AI tasks: ground-forage (hop and probe) on grass and soil blocks, trunk-cling (perch on tree trunk blocks with tail brace), undulating flap-glide flight, short flush to a trunk, drum on dead logs or metal blocks (sound only), territorial call from snags. Animations: perch, trunk-cling, hop, probe, undulating flap, folded glide, wing-spread display.

## Sounds
- AmbientsBird: not present.
- Openly licensed (do not download):
  - Drumming plus calls from a dead ponderosa pine: Jonathon Jongsma, xeno-canto XC254591, CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Colaptes_auratus_-_Northern_Flicker_XC254591.mp3 [3]
  - Call and hammering on a building: `Northern Flicker 202280456.wav`, user *ngoomie, CC0; https://commons.wikimedia.org/wiki/File:Northern_Flicker_202280456.wav [3]
  - Northern Flicker in Yosemite National Park (call), National Park Service, public domain; https://commons.wikimedia.org/wiki/File:Northern_Flicker_Yosemite_National_Park.ogg [3]
  - Call of the Northern Flicker, Tony Phillips, CC BY 3.0; https://commons.wikimedia.org/wiki/File:Colaptes_auratus.ogg [3]
  - Rattle and "flick-a" calls: Jonathon Jongsma, XC104537, CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Colaptes_auratus_-_Northern_Flicker_-_XC104537.ogg [3]
  - Chicks being fed (nest hole), USFWS, public domain; https://commons.wikimedia.org/wiki/File:Flicker_(subgenus_Colaptes)_chicks_being_fed.ogg [3]
  - Oregon (Portland) drumming recordings by Thomas Magarian exist at xeno-canto (XC737159, XC737161) but the licence was not visible in search results; check the page before use [4]. Chris Parrish XC13643 is CC BY-NC-ND and must not be used.

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-male-01.jpg | side | male | https://commons.wikimedia.org/wiki/File:Northern_Flicker_(Red-shafted).jpg | Dominic Sherony | CC BY-SA 2.0 |
| head-detail-male-01.jpg | head-detail | male | https://commons.wikimedia.org/wiki/File:Northern_Flicker_(Colaptes_auratus_cafer)_(Red-shafted)_(4411670853).jpg | Dominic Sherony | CC BY-SA 2.0 |
| side-female-01.jpg | side | female | https://commons.wikimedia.org/wiki/File:Colaptes_auratus_(Linnaeus,_1758)_3031766953.jpg | iNaturalist.org (Andy Kleinhesselink) (Andy Kleinhesselink) | CC0 |
| ground-feeding-male-01.jpg | ground-feeding | male | https://www.inaturalist.org/observations/41347707 | (c) Matt D'Agrosa, some rights reserved (CC BY) | cc-by |
| side-female-02.jpg | side | female | https://www.inaturalist.org/observations/26895242 | (c) Sam Kieschnick, some rights reserved (CC BY) | cc-by |
| trunk-male-01.jpg | trunk | male | https://commons.wikimedia.org/wiki/File:NorthernFlicker-male.jpg | Greg Hume | CC BY-SA 3.0 |
| front-male-01.jpg | front | male | https://www.inaturalist.org/observations/332857384 | (c) Tser, some rights reserved (CC BY) | cc-by |
| back-male-01.jpg | back | male | https://www.inaturalist.org/observations/321966257 | (c) Tser, some rights reserved (CC BY) | cc-by |
| flight-under-male-01.jpg | flight-under | male | https://commons.wikimedia.org/wiki/File:Flicker_in_Flight.jpg | Regan Fernbrook | CC BY-SA 4.0 |
| flight-side-adult-01.jpg | flight-side | adult | https://www.inaturalist.org/observations/102733580 | (c) David Anderson, some rights reserved (CC BY) | cc-by |
| side-tail-shafts-adult-01.jpg | side-tail-shafts | adult | https://www.inaturalist.org/observations/225175554 | (c) Paul McClellan, some rights reserved (CC BY) | cc-by |
| side-female-03.jpg | side | female | https://commons.wikimedia.org/wiki/File:Northern_(red-shafted)_Flicker_on_Seedskadee_National_Wildlife_Refuge_(26419076532).jpg | USFWS Mountain-Prairie | Public domain |

Notes: side-male-01 and head-detail-male-01 are Dominic Sherony photos (southwestern US, red-shafted male, red malar). side-female-01 (CC0, Linnaeus 1758 label) is a western gray-faced female whose exact location is unknown. flight-under-male-01 is a motion-blurred red-shafted male whose salmon underwing and tail are clear but wings are not sharp. No sharp spread-wing underside photo of a red-shafted flicker with open licence was found; the yellow-shafted flight photos on Commons were rejected. Identification of the iNaturalist birds as red-shafted is by Oregon location plus visible red malar/gray face.

## Sources
1. https://en.wikipedia.org/wiki/Northern_flicker (size, red-shafted description, diet, flight, migration)
2. https://www.allaboutbirds.org/guide/Northern_Flicker/overview (Cornell All About Birds; returned HTTP 403, not read; cited as the reference to check)
3. https://commons.wikimedia.org/w/api.php (Commons audio search, licence metadata read 2026-12)
4. https://xeno-canto.org/species/Colaptes-auratus?pg=12 and https://www.xeno-canto.org/13643 (listings seen via search)
5. https://api.inaturalist.org/v1/observations (Oregon research-grade photos)
6. https://sora.unm.edu/sites/default/files/journals/condor/v100n02/p0350-p0356.pdf (drumming paper surfaced in search; not read)
7. Commons description of Jongsma XC104537 (rattle and flick-a calls)
