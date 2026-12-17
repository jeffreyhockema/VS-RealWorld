# Dark-eyed Junco, Oregon form (*Junco hyemalis*, *oreganus* group)

Code: `dark-eyed-junco` · Family: Passerellidae (New World sparrows) · Archetype: small-passerine
AmbientsBird sound key: none

## Oregon status
- Year-round resident, one of Oregon's most abundant birds (ODFW [1], Oregon Encyclopedia [2]). ODFW: resident from the Columbia River south to Douglas County and from the Cascades to the coast; some southward movement in winter [1]. No eBird frequency figures retrieved (eBird pages not fetched; marked unknown).
- By region (ODFW wording plus Wikipedia migration dates [3], remainder is my estimate):
  - Coast and Willamette Valley: resident, numbers swell in winter (Oct-Mar). Winter birds use valley hedgerows, foothill lower forests, parks and feeders [2]. Nests on the ground or low in shrubs/banks; breeds in Valley edges and forests.
  - Cascades: breeds in conifer and mixed forest, deep shade, where it is the only local sparrow [2]. High-elevation breeders drop to the valleys in winter (estimate, altitudinal migration is typical).
  - Klamath/Siskiyou: breeds in open conifer forest; Klamath-Siskiyou monitoring 2002-2013 found adult abundance of Oregon juncos declining near-significantly in some populations [4].
  - Eastern Oregon: breeds in Blue/Wallowa/Warner mountain conifer forest (estimate); in winter the lowlands also hold Slate-colored, "Cassiar" and Pink-sided forms mixed with Oregon birds [5] (the Oregon form is most numerous west of the Cascades).
  - Arrival of northern migrants in mid-Sep to Nov; departure from mid-March, nearly all gone by end of April [3].
- Forms: Oregon group (this profile) has blackish-slate hood ending in a sharp line on the upper breast, rufous-brown back and wings, pinkish-buff flanks, white belly. Slate-colored (gray all over, no brown) and Pink-sided (gray hood, paler, cinnamon flanks) occur as winter visitors [5]. Do not use Commons photos of slate-colored birds.

## Measurements
| | value | source |
|---|---|---|
| length (bill tip to tail tip) | 13-17.5 cm, typical 15-16 cm | Wikipedia (species-wide) [3] |
| wingspan | 18-25 cm, typical ~23 cm | [3] |
| mass | 18-30 g (typical ~20-24 g) | [3] |
| tail / bill / tarsus | tail 6.1-7.3 cm, bill 0.9-1.3 cm, tarsus 1.9-2.3 cm | [3] |
Derived for the model (1 voxel = 6.25 cm): length 2.5 voxels, wingspan 3.7 voxels, tail ~1.1 voxel, bill ~0.2 voxel (sub-voxel; consider 0.25-voxel or 0.5-voxel cuboid units, or a model scale factor of ~2 for readability).

## Proportions (from `side-male-01.jpg`, approximate, perspective-affected; fractions of total length)
- Head including bill ~0.28; bill ~0.07; neck effectively none (head sits on the shoulders); body (breast to vent) ~0.40; tail projecting beyond the body ~0.32 (tail is long relative to a typical sparrow, with white outer feathers).
- Body depth / body length ~0.45 (plump, tilted slightly forward when foraging). Legs short and pink: tarsus visible ~0.12 of length when standing on the ground.
- Folded wingtip reaches about the base of the tail (~one third of the way along the tail).

## Plumage map (hex measured with `tools/refs/palette.py`; lighting affects all values)
| region | colour (adult male, Oregon form) | measured from | pattern / notes |
|---|---|---|---|
| hood: crown, face, throat, upper breast | dark slate-black #4c4849 (range #251b1e shadow to #696668 lit) | side-male-01, box .64 .31 .72 .38 | uniform hood, sharp lower edge on breast, small pale feather fringe at throat edge. Field mark. |
| eye | dark brown-black, iris ~#160d0b; no eye ring | side-male-01 | |
| bill | pale pink #ecdbdf (shade #cdb6b4) | side-male-01, box .76 .345 .79 .375 | short conical, near-white pink; strong field mark at 10 m |
| mantle/back | rufous-brown #98694b (shade #815539) | side-male-01, box .55 .40 .65 .45 | unstreaked, warm brown; field mark of the Oregon form |
| wing coverts / tertials | brown #896750 with dark #332119 feather centres | side-male-01, box .44 .49 .59 .56 | faint paler edges, no wing bars |
| primaries/secondaries | dark brown-gray #60483a, paler gray-buff edges | same | |
| rump / uppertail coverts | blue-gray #90908d | side-male-01, box .36 .49 .44 .53 | gray rump contrasts with brown back |
| flanks | pinkish-brown (cinnamon-buff) ~#c9a58a; female measured #d9c2a1 | side-female-01, box .29 .53 .36 .65 | male flank tone is estimate: my boxes on the male flank hit shadow (measured #563a27 in shade) |
| belly / undertail coverts | white to pale cream (~#e8e0d0, estimate, my boxes on the male belly landed on shadowed flank so no clean measurement) | visual, side-male-01 | white belly sharply bounded from hood; field mark |
| tail upper | dark gray-brown #493a32 | side-male-01 | |
| tail outer feathers | white (outer 2 pairs, visible as flashing white edges) | all photos, flight/ground | key field mark in flight; show white on the outer rectrices |
| legs/feet | pink-brown ~#b5a088 (in shade #5c3f2c) | side-male-01 | |
- Adult female: hood is browner-gray (#595c4b olive-gray measured in side-female-01, box .27 .35 .38 .45, lighting affected, green cast from the background), back dull brown-gray with weak rufous tint (#646244 measured, green-biased), flanks peach-buff #d9c2a1, white belly, bill pink. Duller than male; Oregon females often look like "brown-headed" juncos.
- Juvenile: streaked brown breast and head, pale bill with dark gape, fades to adult plumage by early autumn (from general knowledge; not photo-verified).
- Season: no marked seasonal plumage change; bill stays pink year-round.
- Field marks readable at 10-20 m: dark hood, white belly, pale pink bill, flashing white outer tail feathers, rufous back (at close range).

## Behaviour (for the AI)
- Activity: diurnal; feeds most in early morning and late afternoon; sings (males) from late Feb to July from exposed low perches [6]. Winter: loose flocks, roost in dense conifers.
- Habitat and perch: conifer and mixed forest edges, brushy clearings, hedgerows, gardens, parks, feeders. Perches 0-6 m (ground, low shrubs, fence posts, low branches, feeder rims; singing perches up to ~10 m in conifers, estimate). Nest on the ground or in banks and low in shrubs [3].
- Foraging: hops on the ground with double-scratch kicks and picks seeds; occasionally gleans low foliage and hawks insects briefly in breeding season. Seeds ~75% of annual diet; insects almost half of adult diet in breeding season and main food for young [3].
- Ground locomotion: hops (not walks); tail flicks open exposing white outer feathers.
- Flight: direct, slightly undulating, fast low flights between cover. Wingbeat rate ~15-20 Hz (estimate for a 20 g sparrow-sized passerine); cruising 8-11 m/s (estimate); typical flight height 1-5 m; flights of 10-50 m to nearest cover. Flushes with a short sharp take-off, usually flies up into a shrub or tree, then stays quiet.
- Social: winter flocks usually 5-30, occasionally 50+ (estimate; flock called a "blizzard" [3]); flocks are mostly single-species but join mixed sparrow flocks (White-crowned, Golden-crowned, Song, Spotted Towhee) [1]. Strict dominance hierarchy within flock (general knowledge). In breeding season: territorial pairs.
- Response to people: flush distance ~3-8 m in the wild (estimate), 0-2 m at feeders in towns. Alarm call: sharp "tick/tsick" and rapid twittering; fleeing birds flash white tail.
- Vocal: song a dry musical trill resembling a Chipping Sparrow, but more musical; calls "tick", tinkling "chip" and a high twitter in flight [3]. Males sing from exposed low perches.
- Interactions: predators include Sharp-shinned and Cooper's Hawks, shrikes, domestic cats; freezes then flees to dense cover. Males display the white tail feathers in aggression.

## Vintage Story mapping (proposal)
- Climate: temperature roughly -5 to 22 deg C (VS temperate, forests); rainfall 0.3-0.9; forest density 0.2-0.7 (forest edges, shrubland); near water not required; altitude from sea level to forest line (summer high, winter low).
- Season: present all year; densest in winter (flocks in lowlands, game months Nov-Mar), fewer and territorial pairs in summer. Time of day: crepuscular peaks, active all day.
- Group size at spawn: winter 4-12, summer 1-2; rarity vs robin = 1.0: about 1.5 (very common).
- Behaviour set: ground-forage hop, short flush flight to cover, perch idle, small flock follow; animations: idle, hop, tail flick, take-off, flap-undulate flight, peck.

## Sounds
- AmbientsBird: none.
- Openly licensed (CC BY-SA 3.0, all recorded by Jonathon Jongsma via xeno-canto, hosted on Wikimedia Commons; not downloaded):
  - Oregon group call recording XC109855: https://commons.wikimedia.org/wiki/File:Junco_hyemalis_Oregon_group_-_Dark-eyed_Junco_-_XC109855.ogg (calls)
  - Song, same bird, two clips: https://commons.wikimedia.org/wiki/File:Junco_hyemalis_-_Dark-eyed_Junco_XC142588.ogg and https://commons.wikimedia.org/wiki/File:Junco_hyemalis_-_Dark-eyed_Junco_XC142589.ogg (song from exposed perch; subspecies/location not verified)
  - Further Commons files (not checked for licence/recordist): XC97211, XC104512, XC96803 and others, under Category "Junco hyemalis" audio.
- Verify subspecies and licence on each Commons page before use; xeno-canto recordings on Commons are usually CC BY or CC BY-SA but each file is individual.

## Reference photos
All in `docs/refs/dark-eyed-junco/`; refs.json has full attribution. Oregon-origin photos are marked (OR).

| file | view | form | source | author | licence |
|---|---|---|---|---|---|
| side-male-01.jpg | side, on ground (best measuring photo) | Oregon male | Commons 86893012 | see refs.json | CC BY-SA 4.0 |
| side-male-02.jpg | side/back, perched | Oregon male (dark, worn) | iNat 593945641 (OR) | refs.json | CC BY |
| three-quarter-male-01.jpg | 3/4 front-side | Oregon male | iNat 573845265 (OR) | refs.json | CC BY |
| side-male-03.jpg | side, Jackson Co. | Oregon male | iNat 641435744 (OR) | refs.json | CC BY |
| side-female-01.jpg | side, perched | Oregon female | iNat 63482066, Portland (OR) | refs.json | CC0 |
| side-female-02.jpg | side/back | Oregon female | iNat 640462423, Portland (OR) | refs.json | CC0 |
| front-male-01.jpg | front | Oregon male | iNat 417425295, Portland (OR) | refs.json | CC BY |
| ground-male-01.jpg | on snow, behaviour | Oregon male | iNat 346777340, Polk Co. (OR) | refs.json | CC0 |
- No usable in-flight photographs (below/above, wings spread) were found in the candidate sets; flight views remain a gap. The white outer tail feather pattern is visible in side-male-01 and side-female-01 (tail edge).

## Sources
1. https://myodfw.com/wildlife-viewing/species/towhees-sparrows-grosbeaks-and-buntings (ODFW)
2. https://oregonencyclopedia.org/articles/oregon_junco/
3. https://en.wikipedia.org/wiki/Dark-eyed_junco
4. https://bioone.org/journals/the-condor/volume-119/issue-4/CONDOR-17-44.1/Spatial-variation-in-songbird-demographic-trends-from-a-regional-network/10.1650/CONDOR-17-44.1.pdf (Klamath-Siskiyou trend, as summarised by search)
5. https://ebird.org/pnw/news/dark-eyed-junco-races-oregon-slate-colored-and-cassiar/
6. Cornell All About Birds Dark-eyed Junco pages returned HTTP 403 and were not read; song timing is from general knowledge.
7. Wikimedia Commons file pages listed under Sounds.
