# Red-tailed Hawk (*Buteo jamaicensis*)

Code: `red-tailed-hawk` · Family: Accipitridae · Archetype: raptor-soaring
AmbientsBird sound key: none (AmbientsBird deliberately has no raptors)

## Oregon status
- Year-round resident statewide, in every habitat and at every elevation, scarce only in dense forest (ODFW [3]). The most conspicuous roadside raptor: Willamette Valley and Coast valleys (fence posts, power poles, freeway lights), Klamath basin and Eastern Oregon (poles, junipers, rimrock, irrigated farmland). Pacific Northwest coastal birds are largely non-migratory [1]; northern/interior birds add to winter numbers (estimate). eBird frequency figures not retrieved (qualitatively among the top 3 raptors on Oregon lists; estimate).
- Subspecies/forms: *B. j. calurus* (western) is the Oregon bird: "most variable subspecies", three morphs - light, intermediate/rufous, dark; dark + intermediate = 10-20% of the population [1]. Dark morph: chocolate-to-blackish body and underwing coverts, tail still rufous above in adults. Rufous morph: rusty-brown underparts. A few Harlan's (*harlani*) winter in Oregon (blackish/white, tail whitish/grey/mottled, no rufous), rare (estimate). Juvenile (all morphs): pale yellow iris, tail grey-brown with ~6 thin dark bars, no red until the first autumn moult; iris turns red-brown over 3-4 years [1].

## Measurements
| | value | source |
|---|---|---|
| length | 45-65 cm (males 45-60, females 48-65); mean ~55 cm | [1] |
| wingspan | 105-141 cm (calurus ~120-130, estimate) | [1] |
| mass | 690-1,600 g; male ~840 g, female ~1,040 g | [1] |
| tail | 188-259 mm | [1] |
| wing chord | 325-445 mm | [1] |
| wing loading | not found; ~4-4.5 kg/m2 (estimate, 1.1 kg / ~0.25 m2); measured in 117 hawks by Mueller et al. 2004 [6] | estimate |

Model (16 voxels = 1 m): length 55 cm = ~9 voxels, wingspan 125 cm = ~20 voxels, tail ~22 cm = ~3.5 voxels.

## Proportions (side-light-01, side-light-02; estimated)
Head ~15% of length; bill ~4% (short hooked, dark tip); neck ~5% (hidden, hunched); body ~50% (stout, depth/length ~0.40); tail ~28-30% (short, broad). Yellow bare legs ~6 cm visible when perched (~1 voxel), feathered "pants". Folded wingtips reach about 2/3 down the tail. Perches upright (45-60 degrees) on poles, hunched on branches.

## Plumage map
Hex = median of the dominant cluster from `tools/refs/palette.py` (box x0 y0 x1 y1 as fractions). Sun/sky-lit photos: +/-10% lighting error; box placement was approximate.
| region | colour / hex | pattern, notes |
|---|---|---|
| crown, nape | brown #7b6354 (head-light-01 .15 .35 .45 .65) | rufous-brown, paler edges |
| face / cheek | warm rufous-buff #bc9c80 (head-light-01) | darker eye line, pale supercilium |
| throat, upper breast | cream-white #e5d5c1 (side-light-02 .25 .28 .45 .40) | unmarked chest, FIELD MARK (light morph) |
| belly band | buff #b19679 with dark streaks #5c4130 (side-light-02 .25 .50 .50 .62) | dark streaking across lower belly and flanks: FIELD MARK from side and below |
| flanks, undertail | buff #d5bc9d, lightly streaked | |
| mantle/back | brown #7c5e48 (back-light-01 .25 .35 .65 .60), dark core #503a2d | pale scapular "V" lines |
| wing coverts | brown #725442 (side-light-02 .62 .32 .80 .60) | pale-edged |
| primaries | dark brown/black tips ~#3a2927 | pale inner webs |
| tail upper (adult) | rufous/brick-red; measured #957758 (shaded) to ~#a5522e in sun (estimate) | narrow dark subterminal band, thin pale tip; FIELD MARK from above/behind. Juvenile: barred grey-brown |
| tail under | pale buff-pink #d8ceb5-#ae9f86 (flight-under-02) | glows orange-pink backlit |
| underwing | whitish-buff coverts #ae9f86; dark brown **patagial bar** (leading-edge from shoulder to wrist, #3d2f25) plus dark carpal comma; remiges pale with fine bars and **dark trailing edge**, 5 dark emarginated "fingers" (flight-under-02, -03) | patagial bar + belly band + pale chest = main ID from the ground, FIELD MARK |
| bill | blue-grey/horn #495561, dark tip; cere yellow-green #baa13b | |
| eye | amber to red-brown (dark-brown median in head-light-01); juvenile pale yellow | heavy brow |
| legs/feet | yellow ~#bfa63e (estimate) | |

Dark morph (side-dark-01, flight-under-dark-01, soar-silhouette-01): body, head, underwing coverts uniform chocolate-black (#23232a to #41403b measured, cool-cast photo), tail upper rufous, flight feathers paler grey with dark trailing band; belly band and patagial bar not visible. Rufous morph: rust breast/belly ~#8b4f2f (estimate, not measured).

## Behaviour (for the AI)
- Activity: diurnal; leaves roost ~1 h after sunrise, soars 10:00-16:00 when thermals form; roosts in dense conifers.
- Habitat and perch: open country with trees (pasture, farmland, freeway edges, orchards, rimrock). Perches on utility poles, fence posts, snags, isolated tall trees; typical perch 3-15 m (poles 8-12 m, estimate).
- Foraging: still-hunting from perch (most common); soaring-and-stoop; low quartering; brief hover in headwind on beating wings [1]; pairs sometimes hunt cooperatively at a tree [1]. Rodents up to 85% of diet [1] (voles, gophers, squirrels, rabbits); also snakes, birds, carrion. Pounce distance ~50-100 m from perch (estimate). Territory ~1-3 km2 (estimate; not found).
- Locomotion on ground: heavy walk/hop, wings mantling over prey.
- Flight: flap-glide with slow deep wingbeats ~3-4 Hz (estimate); cruising 32-64 km/h (9-18 m/s) [1]; thermal soaring airspeed ~8-15 m/s (estimate), circle radius ~20-50 m (estimate; black vulture 12-18 m [5]), soaring height 100-500 m, >1,000 m in strong thermals (estimate); stoop can exceed 190 km/h [1]. Wings in slight dihedral, tail fanned. Take-off: leap and heavy flaps; landing with braking flap and legs forward.
- Social: solitary or pairs; sky-dancing courtship Feb-Apr; winter aggregations in good fields.
- Response to people: tolerates vehicles; flushes ~50-150 m from walkers (estimate); flies low then soars away.
- Vocal: raspy descending scream "kee-eeeee-arr", 1.5-3 s, in flight and from perch.
- Interactions: mobbed by American crows, jays and small songbirds; crows working together can displace it from a carcass [1]; prey of great horned owls at nests.

## Vintage Story mapping (proposal)
- Climate: -10 to 30 deg C, rainfall 0.2-0.8, forest density 0.1-0.5 (edge/open), low-mid altitude; avoid dense forest and deep desert.
- Season: all months (resident), slightly more in winter; daytime only, peak mid-morning to mid-afternoon.
- Group size 1; rarity vs robin = 0.04-0.08 (estimate).
- AI tasks: perch-wait then pounce on small prey; thermal soaring circle (dihedral, tail fan); low glide; flap-glide cruise; crow-mobbing reaction; scream. Animations: perched idle with head turns, mantle, take-off, flap, glide, soar, stoop (wings pulled in), brake-land. Dark and rufous morphs as texture variants.

## Sounds
- AmbientsBird: none.
- [Buteo jamaicensis - Red-tailed Hawk - XC71575.ogg](https://commons.wikimedia.org/wiki/File:Buteo_jamaicensis_-_Red-tailed_Hawk_-_XC71575.ogg): Jonathon Jongsma, CC BY-SA 3.0 (call/scream, Iowa 2011; from xeno-canto XC71575 [7]).
- [Screaming Hawk.wav](https://commons.wikimedia.org/wiki/File:Screaming_Hawk.wav): PsychoBird, CC BY 3.0 (hawk scream, species not verified).
- Not usable: Acoustic Atlas (Montana) recording, CC BY-NC-ND. Xeno-canto has many Oregon red-tail recordings under mixed licences; check each for NC/ND.

## Reference photos
| file | view | form | page | author | licence |
|---|---|---|---|---|---|
| side-light-01.jpg | side | light | https://commons.wikimedia.org/wiki/File:Red-tailed_hawk_in_Prospect_Park_(05505).jpg | Rhododendrites | CC BY-SA 4.0 |
| side-light-02.jpg | side | light | https://commons.wikimedia.org/wiki/File:Red-tailed_hawk_in_Prospect_Park_(21258).jpg | Rhododendrites | CC BY-SA 4.0 |
| back-light-01.jpg | back | light | https://commons.wikimedia.org/wiki/File:20240915_red_tailed_hawk_north_meadow_lane_PD205089.jpg | Paul Danese | CC BY-SA 4.0 |
| front-light-01.jpg | front | light | https://commons.wikimedia.org/wiki/File:Red-tailed_hawk_in_Central_Park_(24886).jpg | Rhododendrites | CC BY-SA 4.0 |
| head-light-01.jpg | head-detail | light | https://commons.wikimedia.org/wiki/File:Red-tailed_hawk_(44371).jpg | Rhododendrites | CC BY-SA 4.0 |
| side-light-03.jpg | side (fence post, distant, Oregon) | light | https://www.inaturalist.org/observations/15124931 | (c) Brodie Cass Talbott, some rights reserved (CC BY) | cc-by |
| flight-under-02.jpg | flight-under | light | https://www.inaturalist.org/observations/106957339 | (c) John Rosford, some rights reserved (CC BY) | cc-by |
| flight-under-03.jpg | flight-under | light | https://www.inaturalist.org/observations/314510923 | (c) zr217, some rights reserved (CC BY) | cc-by |
| flight-under-dark-01.jpg | flight-under | dark | https://www.inaturalist.org/observations/395700354 | (c) Barbara Banfield, some rights reserved (CC BY) | cc-by |
| side-dark-01.jpg | side | dark | https://www.inaturalist.org/observations/90920936 | (c) Millie Basden, some rights reserved (CC BY) | cc-by |
| soar-silhouette-01.jpg | flight-silhouette | dark | https://www.inaturalist.org/observations/325822326 | no rights reserved | cc0 |

Notes: flight-under-02 (Clatsop Co., Oregon) and flight-under-03 show the underwing pattern with spread wings; no clean from-above spread-wing shot among the candidates. soar-silhouette-01 and flight-under-dark-01 are dark morph. side-light-03 is a distant fence-post perch.

## Sources
1. https://en.wikipedia.org/wiki/Red-tailed_hawk
2. https://hawkwatch.org/learn/factsheets/item/104-redtailed-hawk (listed, not read)
3. https://myodfw.com/wildlife-viewing/species/birds (ODFW)
4. Cornell All About Birds Red-tailed Hawk (blocked to automated fetch; not used)
5. https://arxiv.org/pdf/2409.03849 (circling radius and wing loading across species)
6. https://bioone.org/journals/the-wilson-bulletin/volume-116/issue-3/03-070/ (Mueller et al. 2004)
7. https://www.xeno-canto.org/71575
8. iNaturalist and Wikimedia Commons photos (refs.json)
