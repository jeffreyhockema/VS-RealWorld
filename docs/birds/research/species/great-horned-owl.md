# Great Horned Owl (*Bubo virginianus*)

Code: `great-horned-owl` · Family: Strigidae · Archetype: owl
AmbientsBird sound key: none

## Oregon status
- Common permanent resident statewide, the most commonly encountered owl in Oregon; absent only above timberline [2]. Forest edges, farmland, orchards, suburban parks, juniper/rimrock in the east, coastal forests. Earliest nesting raptor: hooting Dec-Jan, eggs late Jan-Mar, hooting declines at the start of laying [1]; owlets branch in April-May (estimate).
- Subspecies: *B. v. saturatus* (coastal, dark brownish, heavy barring, largest) from SE Alaska to N California; *lagophonus* (interior, greyer, clinal) to Oregon; *pallescens* (pale desert) at the SE Oregon edge [1]. ODFW: plumage "dark brown in coastal mountains to gray in eastern Oregon" [2]. Juvenile: buffy-grey down, short tufts, pale face with dark mask.

## Measurements
| | value | source |
|---|---|---|
| length | 43-64 cm, mean ~55 cm | [1] |
| wingspan | 91-153 cm, mean 122 cm | [1] |
| mass | female ~1,608 g, male ~1,224 g (max ~2.5 kg); pallescens 914/1,142 g | [1] |
| tail | 175-252 mm | [1] |
| wing chord | saturatus males 330-370 mm | [1] |
| wing loading | "highest among raptors" [1]; ~3.5-4.5 kg/m2 (estimate) | [1] |

Model: length 55 cm = ~9 voxels, wingspan 125 cm = ~20 voxels, tail ~21 cm = ~3.4 voxels.

## Proportions (side-01, front-02; estimated)
Head wide, ~28% of standing height, plus wide-set ear tufts (~5%); bill tiny, hidden (~2%); neck hidden; body ~55%, barrel-shaped (depth/length ~0.55); tail ~25%, short, rounded; legs fully feathered (no bare leg). Folded wings reach ~3/4 of the tail. Upright 60-80 degrees.

## Plumage map
Hex = palette.py medians (boxes as fractions), tolerance +/-10%.
| region | colour / hex | pattern |
|---|---|---|
| facial disc | tawny/rufous in interior birds #a39f66 (side-01 .45 .18 .80 .30; sun-lit), #887b66 (side-02); dark brown-grey #403b30 in dark coastal birds (front-01 .30 .20 .50 .30) | black rim, strong; FIELD MARK |
| ear tufts | dark brown/black #3c362d | wide-set |
| eye | bright yellow (#b0a12d cluster, front-01) | FIELD MARK, black pupil |
| throat | white bib #e2e8ee / #bab9bc (front-02) | bold on dark birds |
| breast / belly | coastal: dark grey-brown #302b1e-#3c3728, faint bars; interior: buff with brown horizontal bars #615c63 on #8a8a94 (front-02 .30 .40 .70 .70); pale inland #8a8080 (side-pale-01) | fine horizontal barring |
| back, wings | mottled brown/grey #443f38, #5b554f, #6f6561 | barred flight feathers, pale scapular spots |
| tail | brown, 5-6 narrow buff bars | |
| bill | dark slate | |
| feet | feathered buff; bare toes ~#78744b (estimate) | |
Forms: dark coastal saturatus (front-01, side-03 at dusk, near silhouette #201d1d), mid brown-barred (side-01, side-02), pale grey-buff interior (side-pale-01). Juvenile: grey-buff down (juvenile-01).

## Behaviour (for the AI)
- Activity: nocturnal/crepuscular; hunting peaks 20:30-00:00 and 04:30-sunrise [1]; roosts by day in dense conifers, tree cavities, against trunks.
- Habitat and perch: mixed woodland edge, farmland; hunting perches 3-12 m (snags, poles, posts, trees); nests in old hawk/crow/heron stick nests, cliffs, snags 5-25 m (estimate).
- Foraging: perch-and-wait; swoops 50-100 m between perches, effective range ~90 m [1]; low quartering over open ground; brief hover 6-18 s in wind [1]. Diet >500 species: ~88% mammals, 6% birds, 5% invertebrates [1]; 50-100 g/day [1]. Kills by crushing with feet [1].
- Locomotion on ground: clumsy walk/hop.
- Flight: silent (serrated edges, fringed trailing edge [1]); slow deep wingbeats ~3-4 Hz (estimate); level speed up to 65 km/h [1], can glide as slowly as ~1 m/s (2 mph [1]); hunting 1-10 m above ground; rounded broad wings.
- Social: solitary/pairs year-round; territory year-round [1]: ~2.1 km2 Wyoming to ~16 km2 Yukon [1]; Oregon valley ~2-4 km2 (estimate).
- Response to people: roosting owls freeze, flush at ~10-30 m (estimate) to a nearby tree; defends nests aggressively.
- Vocal: territorial hoots, 4-5 syllables "ho-ho-hoo hoo hoo", female higher and rising [1]; duets; peak after midnight; courtship Dec-Feb; owlets beg with raspy screeches.
- Interactions: crows find roosting owls and mob them for hours, following them when they fly [1]; jays, ravens, hawks also mob. Owls prey on crows, red-tail nestlings, small raptors.

## Vintage Story mapping (proposal)
- Climate: -10 to 30 deg C, rainfall 0.15-0.9, forest density 0.2-0.7 (edges, mixed), low-mid altitude, near open hunting ground.
- Season: all year; hooting Dec-Feb; active 21:00-05:00, hidden in dense conifers 06:00-19:00.
- Group size 1; rarity vs robin = 0.02-0.05 (estimate).
- AI tasks: day roost (freeze), dusk perch-wait and pounce, silent glide between perches, mobbing victim (crow event), hoot schedule. Animations: roost still, 270-degree head turn, silent take-off, flap-glide, pounce feet-first, land.

## Sounds
- AmbientsBird: none.
- [XC156403](https://commons.wikimedia.org/wiki/File:Bubo_virginianus_-_Great_Horned_Owl_XC156403.mp3): Bushman, CC BY-SA 3.0 (two birds, different pitch).
- [XC428421](https://commons.wikimedia.org/wiki/File:Bubo_virginianus_-_Great_Horned_Owl_XC428421.mp3): Jonathon Jongsma, CC BY-SA 4.0 (hoots before sunrise).
- [XC450919](https://commons.wikimedia.org/wiki/File:Bubo_virginianus_-_Great_Horned_Owl_XC450919.mp3): Michael and Katie LaTour, CC BY-SA 4.0 (hoots).
- [XC499998](https://commons.wikimedia.org/wiki/File:Bubo_virginianus_-_Great_Horned_Owl_XC499998.mp3): Rob Porter, CC BY-SA 4.0 (juvenile begging).

## Reference photos
| file | view | form | page | author | licence |
|---|---|---|---|---|---|
| front-01.jpg | front | dark-PNW | https://commons.wikimedia.org/wiki/File:20241022_great_horned_owl_hockanum_river_linear_trail_PD209658.jpg | Paul Danese | CC BY-SA 4.0 |
| front-02.jpg | front | dark | https://commons.wikimedia.org/wiki/File:Bubo_virginianus_-Canada-6.jpg | brendan.lally | CC BY 2.0 |
| side-01.jpg | side | adult | https://commons.wikimedia.org/wiki/File:20260808_great_horned_owl_cedar_hill_cemetery_PD03701.jpg | Paul Danese | CC BY-SA 4.0 |
| side-02.jpg | side | adult | https://www.inaturalist.org/observations/33019071 | (c) Garth Harwood, some rights reserved (CC BY) | cc-by |
| side-03.jpg | side | dark | https://www.inaturalist.org/observations/29223155 | (c) Brodie Cass Talbott, some rights reserved (CC BY) | cc-by |
| back-01.jpg | back | adult | https://commons.wikimedia.org/wiki/File:Great_Horned_Owl_in_Montana_01.jpg | Montanabw | CC BY-SA 4.0 |
| side-pale-01.jpg | side | pale-inland | https://www.inaturalist.org/observations/222767010 | (c) datadan, some rights reserved (CC BY) | cc-by |
| juvenile-01.jpg | juvenile | juvenile | https://www.inaturalist.org/observations/106035554 | (c) John Rosford, some rights reserved (CC BY) | cc-by |

Notes: no flight photos among candidates. side-03 is a dark Pacific-type bird at dusk; front-01 dark (saturatus-like); front-02 strongly barred; side-pale-01 pale interior form.

## Sources
1. https://en.wikipedia.org/wiki/Great_horned_owl
2. https://myodfw.com/wildlife-viewing/species/owls (ODFW)
3. https://deschuteslandtrust.org/news/blog/2020-blog-posts/owls-of-central-oregon
4. Wikimedia Commons recordings above
5. iNaturalist and Wikimedia Commons photos (refs.json)
