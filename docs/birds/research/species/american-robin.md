# American Robin (*Turdus migratorius*)

Code: `american-robin` · Family: Turdidae (thrushes) · Archetype: medium-passerine
AmbientsBird sound key: none

## Oregon status
- Resident statewide; the most widespread large songbird in the state. ODFW: most abundant in northwestern Oregon (breeds from Lincoln County northward and across the Willamette Valley) [3]. Common to abundant breeder in all lowland regions, in lawns, farmland, orchards, riparian and open conifer forest; breeds up to subalpine meadows in the Cascades and Blue/Wallowa Mountains (estimate, from range maps).
- Seasonality (estimates from general Oregon knowledge; eBird bar chart not retrievable): Coast and Willamette Valley, present year round (territorial, spread out Mar-Aug; roaming flocks Oct-Feb). Cascades and Eastern Oregon: breeding birds arrive Feb-Apr and leave Oct-Nov; lower-elevation Eastern Oregon (Klamath basin, Bend, Columbia Basin) gets large winter influxes, flocks "down from the north, even as far away as Alaska" [5]. Winter flocks are nomadic, follow berry crops (juniper, madrone, hawthorn, mistletoe, holly, Pyracantha, Oregon grape).
- Klamath/Siskiyou: resident in valleys, summer in the mountains, winter flocks in oak/juniper woodland (estimate).
- Subspecies: *T. m. caurinus* breeds from SE Alaska to NW Oregon: slightly smaller, very dark head [1]. *T. m. propinquus* breeds in interior west (E. Oregon, southern Oregon): same size or a bit larger, paler (greyer back, paler breast) [1]. Eastern *migratorius* also winters in small numbers (estimate). Visual differences are small; model one form, optionally darken the head for the coast.

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 23-28 cm (typical 25) | [1] |
| wingspan | 31-41 cm (use 37) | [1] (Cornell gives 31-40; typical ~ 37 is an estimate) |
| mass | mean ~77 g; male 72-94, female 59-91 | [1] |
| wing chord / culmen / tarsus | 11.5-14.5 cm / 1.8-2.2 cm / 2.9-3.3 cm | [1] |
| tail length | ~9-10 cm (estimate, ~38% of length) | photo |
Derived (16 voxels = 1 m): length 25 cm = 4.0 voxels; wingspan 37 cm = 5.9 voxels; tarsus 3.1 cm = 0.5 voxel; mass 77 g.

## Proportions (from side-male-01.jpg and side-female-01.jpg)
Estimates from photo, fractions of total length bill-tip to tail-tip:
- bill ~0.07 (exposed culmen ~2 cm), head (bill base to nape) ~0.15, neck ~0.05 (short, held tucked upright), body (breast to vent) ~0.33, tail ~0.38 (rounded, long, projecting beyond folded wingtips by ~4 cm).
- body depth / body length ~0.55 (plump, upright posture ~50-60 deg from horizontal when alert, more horizontal when hunting).
- visible leg ~0.14 of length when perched (long tarsus, about 3 cm; legs dark, thin).
- folded wing tip reaches about 1/3 of the way down the tail (primary projection short, wingtips end near the base of the tail plus ~3 cm).

## Plumage map
Measured with tools/refs/palette.py (hex = dominant cluster/median; boxes as fractions x0 y0 x1 y1). Male = side-male-01.jpg (sunlit, saturated); female = side-female-01.jpg (greyer back, overcast; this individual looks like an interior-type female). "FM" = field mark readable at 10-20 m.

| region | male (hex) | female (hex) | pattern / notes |
|---|---|---|---|
| crown, face, nape | black-brown #271d24 (box .53 .24 .62 .33; darkest #140b12) | dark slate #464041-#575052 (.58 .27 .64 .31) | male almost black head, female duller grey-black. FM |
| eye ring | white #dfdada | white | broken white arcs above and below the eye; iris dark brown #3f2b2d. FM at close range |
| throat | black with white streaks | white streaks on dark | thin white streaking, mostly dark |
| breast | brick orange #b75f26 (dominant; median #a3541e) (.55 .45 .65 .65) | deeper rusty #88431e (.55 .43 .63 .50) | uniform, no streaks; female paler/browner. Main FM, visible at 20+ m |
| belly / undertail coverts | white #f0eeea (estimate; vent patch white, tail corners white) | white with grey mottling, #735f52 mix | white lower belly, white vent; orange ends abruptly above it |
| flanks | orange fading to grey-brown | same | |
| back / mantle / scapulars | slate grey-black #514b4e-#766e62 (.48 .40 .52 .46) | grey #bebdc1 (.50 .36 .58 .42), pale because of sun | grey-brown back, blackest in coastal birds |
| rump | dark grey | grey | |
| wing coverts / primaries | very dark #332e2b median, darks #0a0707-#2d2622 (.34 .52 .44 .60) | grey-brown #6d584a-#8a8888 | no wing bars; faint pale edging on flight feathers |
| underwing | pale grey, whitish axillaries/underwing coverts (estimate, not measured: no flight photo) | same | |
| tail upper | black #111004-#353314 (.18 .70 .26 .74) | dark grey #4a4a52 (est.) | dark; outer feathers with small white tips (corner spots) FM in flight |
| tail under | dark with white corners | | |
| bill | yellow #f6c247 / #d19031 shaded (.69 .235 .73 .26) (sun-washed highlights #f7ce70) | duller yellow, dusky tip | yellow bill, dusky tip in winter and females |
| legs/feet | dark brown #4a3a22 (est.; dark #281812 and lit yellow-tan #cbb761 clusters) | same | thin dark legs |
| juvenile | buff-spotted breast: orange-buff with black spots, dark-spotted back with buff streaks (commons juvenile-juvenile-01.jpg, head-detail-juvenile-01.jpg); pale buff bill base; short-tailed | | Fledged May-Aug; spotted young follow adults on lawns |

## Behaviour (for the AI)
- Activity: diurnal. Among the first to sing at dawn (dawn chorus ~ 45-60 min before sunrise, estimate) and sings again at dusk. Roosts communally in winter (hundreds to thousands) and disperses in small groups to feed by day [1][5].
- Habitat and perch: lawns, fields, edges, orchards, parks, open conifer/mixed woods; sings from exposed treetops and wires (typically 5-15 m), nests 1.5-4.5 m high in a shrub or tree fork [1], often on building ledges. Forages on open ground, perches in fruiting shrubs and trees (2-8 m).
- Foraging: run-stop-listen on short grass: runs 2-4 steps, stops, tilts head and stabs for earthworms; also gleans from foliage and eats fruit in trees. Diet roughly 40% invertebrates (worms, grubs, caterpillars) and 60% fruit [1]. Flies out of tree to grab berries; hovers briefly. Active on mowed or irrigated lawns, especially after rain.
- Locomotion on ground: hops and runs (long legs, runs in short bursts of ~0.3-0.5 m; estimate).
- Flight: strong, direct, slightly undulating; wingbeat ~ 5-6 Hz in sustained flight with brief wing closes (estimate, no source found); cruising speed ~ 10-14 m/s (estimate, migrating thrush-sized birds 9-15 m/s); low-level escape flights 1-3 m above ground along hedges, long flights to tree canopy at 5-15 m. Take-off: springs up with a loud wing whir and often a "tut tut" alarm. Migrating flocks of 50-100 [5].
- Social: territorial pairs in breeding season (males defend ~0.1-0.5 ha; estimate); post-breeding family groups; autumn/winter flocks of 10 to several hundred, up to thousands in berry-rich areas [5]; mixes with Cedar Waxwings, Varied Thrush, starlings and Western Bluebirds at berries.
- Response to people: tolerant in towns (flush distance ~ 3-8 m in parks, estimate); wary in wild areas (10-25 m, estimate). Flushes to the nearest tree or hedge 3-10 m high, then watches. Alarm: "tut-tut-tut" and a high thin "tseeep" for aerial predators; gives a rapid "chirry" while mobbing.
- Vocal behaviour: song = rich, caroled "cheerily, cheer-up, cheerio" phrases from an exposed high perch, dawn and dusk and through the day Mar-Jul; calls: "tut", "tseep", "yeep".
- Interactions: preyed on by Cooper's Hawk, Sharp-shinned Hawk, Merlin, Northern Goshawk, domestic cats, crows and jays (nests); mobs owls and cats; the male chases rivals low across lawns; two broods (up to three) per season.

## Vintage Story mapping (proposal)
- Climate: temperature -5 to 28 deg C (VS temperate band); rainfall 0.3-0.9; forest density 0.0-0.5 (edges, clearings, grassland); altitude low to mid; tolerates near-water but not required.
- Season: present all months in lowland; flocks bigger in winter; in game months, year-round with winter flock groups. Time of day: peak 05:00-09:00 and 17:00-20:00, moderate midday, none at night (roost).
- Group size at spawn: 1-2 in spring/summer, 3-8 in autumn/winter, rarely up to 15 near fruiting bushes. Rarity 1.0 (reference).
- AI: ground forage (run-stop-peck), perch in shrubs/treetops, short flush flights (hop up to tree), flock follow, sing from high perch at dawn. Animations: idle upright, head-tilt, run, hop, peck, flight flap, glide, sing (beak open), take-off, land.

## Sounds
- AmbientsBird: none for robin.
- Openly licensed recordings (all via Wikimedia Commons copies of Xeno-canto; all CC BY-SA, do not download): 
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_-_XC75498.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_-_XC75499.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_-_XC107523.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_-_XC112597.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_XC130246.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_XC174852.mp3 (Jonathon Jongsma, CC BY-SA 4.0)
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_XC566186.mp3 (radrat, CC BY-SA 4.0)
  - https://commons.wikimedia.org/wiki/File:Turdus_migratorius_-_American_Robin_XC570791.mp3 (Doug Hynes, CC BY-SA 4.0)
  - https://commons.wikimedia.org/wiki/File:Turdus-migratorius-003.ogg (CC BY-SA 3.0)
  Content type per file (song vs call) is not verified; check each file page. Note Animal Diversity Web audio is CC BY-NC-SA and must NOT be used; most native Xeno-canto uploads are BY-NC-SA, only the Commons copies above are BY-SA.

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-male-01.jpg | side | male | https://commons.wikimedia.org/wiki/File:American_robin_(71307).jpg | Rhododendrites | CC BY-SA 4.0 |
| side-female-01.jpg | side | female | https://commons.wikimedia.org/wiki/File:American_robin_squeaking_(30126).jpg | Rhododendrites | CC BY-SA 4.0 |
| side-male-02.jpg | side | male | https://commons.wikimedia.org/wiki/File:Turdus_migratorius_4494.jpg | Dori | CC BY-SA 3.0 us |
| head-detail-male-01.jpg | head-detail | male | https://www.inaturalist.org/observations/339065555 | (c) Tser, some rights reserved (CC BY) | cc-by |
| side-male-03.jpg | side | male | https://www.inaturalist.org/observations/118688913 | (c) David Rankin, some rights reserved (CC BY) | cc-by |
| front-female-01.jpg | front | female | https://www.inaturalist.org/observations/267834855 | (c) Casey H. Richart, some rights reserved (CC BY) | cc-by |
| juvenile-juvenile-01.jpg | juvenile | juvenile | https://commons.wikimedia.org/wiki/File:20240627_juvenile_american_robin_south_meadows_PD202566.jpg | Paul Danese | CC BY-SA 4.0 |
| head-detail-juvenile-01.jpg | head-detail | juvenile | https://commons.wikimedia.org/wiki/File:Juvenile_robin_(12336).jpg | Rhododendrites | CC BY-SA 4.0 |
| back-female-02.jpg | back | female | https://www.inaturalist.org/observations/356166312 | (c) Gail A Baker, some rights reserved (CC BY) | cc-by |

Notes: no in-flight photos from below or above were available openly (none among Oregon research-grade candidates or Commons); build the flight wing pattern from the perched wing: dark grey-brown wing, no bars, pale underwing, white tail corners. Robin photos are mostly from outside Oregon; Oregon coastal birds have darker heads.

## Sources
1. https://en.wikipedia.org/wiki/American_robin
2. (Cornell All About Birds returned HTTP 403; not used)
3. https://myodfw.com/wildlife-viewing/species/american-robin (via search summary)
4. https://www.audubon.org/birds/american-robin (search listing)
5. https://www.bendsource.com/outside/holy-migration-batman-robins-robins-everywhere-2132839/ (winter flocks, 50-100 migrating)
6. https://commons.wikimedia.org (audio search, licences from file metadata)
