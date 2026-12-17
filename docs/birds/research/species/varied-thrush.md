# Varied Thrush (*Ixoreus naevius*)

Code: `varied-thrush` · Family: Turdidae (thrushes) · Archetype: medium-passerine
AmbientsBird sound key: `ambientsbird:sounds/ixoreusnaevius.ogg`, `ixoreusnaevius2.ogg`, `ixoreusnaevius3.ogg`

## Oregon status
- Breeds widely in older moist montane conifer forest from the Cascade crest westward and in coniferous coastal lowlands (Coast Range, coast); local in Siskiyou, Wallowa and the highest Blue Mountains [3]. Fairly common on the south coast and eastern slopes of the Coast Range; rare to uncommon migrant in the high West Cascades; uncommon in winter [4].
- Seasons (by region): Coast: resident in forest (breeds), more numerous in winter. West Cascades/Coast Range high elevations: breeds ~Apr/May-Aug; most descend after the first snows (Oct-Nov). Willamette Valley: winter visitor Nov-Mar, irregular, abundant in some years and scarce in others (food crop and mountain snowfall; FeederWatch data suggest roughly a 2-year cycle) [3][5]; appears in yards, orchards, wooded parks and at feeders. Klamath/Siskiyou: winter in valleys and oak woodlands, breeds locally in high Siskiyous. Eastern Oregon: rare to uncommon winter visitor in riparian thickets and towns (east-bound winter dispersal is documented [1]); breeds locally only in the Wallowas and high Blues. No eBird frequency figure retrievable.
- Subspecies/forms: *meruloides* (Alaska/NW Canada), *naevius* (SE Alaska through W. Canada to WA/OR), *godfreii* (interior/Columbia Plateau), *carlottae* (Haida Gwaii) [1]. Differences are slight (interior birds paler); model one form. Sexes differ: male slate-blue and black breast band; female browner with a thin grey-brown band; juvenile resembles the female with a more mottled breast.

## Measurements
| | value | source |
|---|---|---|
| length | 20-26 cm (typical 24) | [1] |
| wingspan | 34-42 cm (use 38) | [1] |
| mass | 65-100 g (typical ~78) | [1] |
| wing chord / culmen / tarsus | 11.8-13.6 cm / 1.8-2.3 cm / 2.9-3.3 cm | [1] |
| tail length | ~8 cm (estimate, ~33% of length) | photo |
Derived (16 voxels = 1 m): length 24 cm = 3.8 voxels; wingspan 38 cm = 6.1 voxels; tarsus 3.1 cm = 0.5 voxel.

## Proportions (from side-male-01.jpg, side-female-01.jpg)
Estimated fractions of total length (bill tip to tail tip): bill 0.08 (slim, slightly decurved, dark), head 0.15, neck 0.05, body 0.37 (stocky, robin-like but a bit shorter and rounder), tail 0.35 (fairly short, dark, square-to-rounded). Body depth / body length ~0.55. Visible leg when standing on ground ~0.16 of length (longish orange-yellow tarsi). Folded wing tip reaches about 1/3 of the way down the tail; the wing bars give a banded look on the folded wing.

## Plumage map
Measured with palette.py. Male: side-male-01.jpg (white snow background, bright; greys may be a little lightened). Female: side-female-01.jpg (overcast-ish, warm). FM = field mark at 10-20 m.

| region | male | female | pattern / notes |
|---|---|---|---|
| crown | black-slate #3a3330 (est., dark cluster; box .42 .19 .48 .21 gives #635d5a) | brown #886f5a (.52 .22 .58 .27) | male dark cap, female brown cap |
| eye stripe / mask | black #362d28 (.46 .22 .48 .30) | dark brown-grey #665848 (.50 .32 .54 .36) | black mask through eye (male); brown mask (female) |
| supercilium | rich orange-buff #e7af5c / #c18a44 (.46 .22 .48 .30) | cream-buff #efc979 (.47 .29 .52 .31) | bold stripe above eye to nape. FM |
| throat | orange #e38e4b (.37 .30 .42 .35) | orange #eca02f (.52 .40 .58 .46) | |
| breast | orange (as throat) crossed by a black band #373331-#423d3c (.36 .37 .44 .39); female band thin brown-grey | orange breast without strong band; faint grey-brown breast band | black chest band in male is the key FM (looks like a necklace) |
| belly / flanks | pale orange #d2a463 to #eabc69 (.38 .56 .44 .64), scaled; lower belly whitish-buff | buff-orange #b58b3a / #d2ae5c (.45 .52 .55 .62) with brown scaling | belly fades to buff-white at vent |
| undertail coverts | whitish-grey with dark centres | same | |
| back / mantle / rump | slate-blue grey #666260 (dominant dark cluster of box .55 .40 .62 .48; blue cast in some photos, e.g. side-male-02.jpg) | olive-brown #887864 (.35 .31 .45 .38) | male blue-grey, female brown |
| wing coverts / wing bars | two orange bars #c79757 (.38 .46 .44 .49) on black-grey wing; tertials edged orange | buff-orange bars #e1b96c on dark brown #2c1f13/#695338 (.36 .46 .42 .50) | 2 wing bars (greater and median coverts), plus orange outer primary edges forming a patch FM, visible in flight |
| primaries / secondaries | dark grey #5c5653 with orange-buff bases/edges | brown with buff edges | |
| underwing | pale orange-buff band across underwing, grey flight feather tips (est., not measured: no clear under-wing photo) | same | orange-buff wing linings seen in flight |
| tail upper | dark slate #5c5653 / #5e5956 (.72 .72 .78 .78), pale orange-white corners (white tips on outer feathers) | brown #6b5a46 (est.) | tail with white corners (est.) |
| bill | blackish #484547 (est.) | blackish-horn with yellowish base | dark, slim |
| eye | dark brown/black | | |
| legs/feet | yellow-orange #e8c393 (.425 .75 .44 .82) | #b7a070 (est.) | pale orange-yellow, conspicuous on ground |
| juvenile | like the female but breast and belly mottled brown-buff, wing bars buff | | |

## Behaviour (for the AI)
- Activity: diurnal, strongest at dawn/dusk; sings in breeding season from dense conifer canopy; shy and often heard rather than seen. In winter feeds all day in groups.
- Habitat and perch: dense, damp mature conifer forest with thick understory and moss (Douglas-fir, hemlock, red cedar, spruce); winters in thickets, orchards, yards, wooded parks. Sings from mid to high conifer branches (10-30 m, estimate); forages on forest floor beneath shrubs; nests in a conifer, typically 1-6 m up (estimate; not stated in [1]).
- Foraging: hop-and-probe/leaf-toss on the ground in leaf litter and moss, turns over leaves, digs for worms, beetles, millipedes, snails; flies up to fruit trees. Summer diet mostly ground arthropods; fall and winter fruit, seeds and acorns [1]. Visits feeders for seeds and apples.
- Locomotion on ground: hops, long hops (0.2-0.4 m), pauses upright (estimate).
- Flight: thrush-like strong direct flight, slightly undulating; wingbeat ~ 5-6 Hz (estimate); cruising ~ 10-13 m/s (estimate); usually low through forest understory, shoots from the ground to a tree. Wing patches visible in flight. 
- Social: solitary or pairs when breeding; in winter small flocks, up to ~20 birds [1]; mixes with American Robins, Hermit Thrushes, juncos and towhees at berries and feeders.
- Response to people: wary in forests (flush 8-20 m, estimate); in suburbs may tolerate 3-8 m at feeders; flees up into a conifer or into thick cover and freezes. Calls: low "chook" / soft "tuk".
- Vocal behaviour: song = a long, eerie, single buzzy whistle on one pitch, held 1-3 s, then a pause of several seconds, then another whistle at a different pitch (e.g. "ooooo...", "eeeee..."); sings spring to midsummer; call is a soft "chook". Sometimes sings in winter on warm days (estimate).
- Interactions: preyed on by Sharp-shinned and Cooper's Hawks, owls; window collisions common; both parents feed nestlings, female incubates ~ 2 weeks, probably two broods [1]; rare white-plumaged birds exist [1].

## Vintage Story mapping (proposal)
- Climate: cool to temperate; VS temperature ~ -5 to 18 deg C (cool, wet); rainfall 0.6-1.0; forest density 0.6-1.0 (dense conifer); altitude mid-high in summer, low in winter; near-water not required.
- Season: breeding (spring/summer) in dense high forest; winter (autumn-late winter) drops into lowland woods, thickets, edges. Time of day: dawn and dusk peaks.
- Group size: 1-2 in summer; 1-6 in winter (up to 20 in rare irruptions). Rarity vs robin: ~0.3 in forest, 0.15 in lowland winter (estimate).
- AI: forest-floor forage (leaf toss), perch in conifer, flush upward into tree, shy (long flush), seasonal altitude migration. Animations: stand upright, hop, leaf toss, peck, sing (neck stretched, beak open), flight.

## Sounds
- AmbientsBird key(s): `ambientsbird:sounds/ixoreusnaevius.ogg`, `ixoreusnaevius2.ogg`, `ixoreusnaevius3.ogg` (existing; assumed song).
- No further recordings needed. If supplementary: search Wikimedia Commons "Ixoreus naevius" CC BY-SA copies of Xeno-canto (not verified).

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-male-01.jpg | side | male | https://commons.wikimedia.org/wiki/File:Varied_Thrush_DSC2922vv.jpg | VJAnderson | CC BY-SA 4.0 |
| side-male-02.jpg | side | male | https://commons.wikimedia.org/wiki/File:The_Varied_Thrush_of_Foristell.jpg | Wildreturn | CC BY 2.0 |
| side-male-03.jpg | side | male | https://commons.wikimedia.org/wiki/File:Varied_Thrush_-_Vancouver_Island_(6988285323).jpg | Eleanor Briccetti | CC BY-SA 2.0 |
| side-female-01.jpg | side | female | https://commons.wikimedia.org/wiki/File:Ixoreus_naevius_-Washington,_USA_-female-8.jpg | Minette Layne from Seattle, Washington | CC BY-SA 2.0 |
| back-female-01.jpg | back | female | https://commons.wikimedia.org/wiki/File:Varied_Thrush_(15837958026).jpg | Mike's Birds from Riverside, CA, US | CC BY-SA 2.0 |
| head-detail-female-01.jpg | head-detail | female | https://commons.wikimedia.org/wiki/File:Varied_Thrush_278_(38914714924).jpg | Gillfoto from Juneau, Alaska, United States | CC BY-SA 2.0 |
| head-detail-male-01.jpg | head-detail | male | https://www.inaturalist.org/observations/31162592 | (c) P Holroyd, some rights reserved (CC BY) | cc-by |
| flight-top-male-01.jpg | flight-top | male | https://www.inaturalist.org/observations/20148605 | (c) Brodie Cass Talbott, some rights reserved (CC BY) | cc-by |
| back-female-02.jpg | back | female | https://www.inaturalist.org/observations/144686672 | (c) Hilary Rose Dawson, some rights reserved (CC BY) | cc-by |
| front-male-01.jpg | front | male | https://commons.wikimedia.org/wiki/File:USFWS_varied_thrush_1_(23852931025).jpg | USFWS - Pacific Region | Public domain |

## Sources
1. https://en.wikipedia.org/wiki/Varied_thrush
2. (Cornell All About Birds returned HTTP 403; not used)
3. Oregon Breeding Bird Atlas species page (text via search): https://discmaster.textfiles.com/file/1354/Oregon Breeding Bird Atlas.iso/pc/SPC/text/tVATH.htm
4. https://myodfw.com/wildlife-viewing/species/varied-thrush and https://myodfw.com/wildlife-viewing/species/bluebirds-and-thrushes
5. Salem Audubon column on Willamette Valley winter numbers (via search; https://www.salemreporter.com/?p=63179)
