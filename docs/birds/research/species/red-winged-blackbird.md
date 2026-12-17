# Red-winged Blackbird (*Agelaius phoeniceus*)

Code: `red-winged-blackbird` · Family: Icteridae · Archetype: medium-passerine
AmbientsBird sound key: `ambientsbird:sounds/agelaiusphoeniceus.ogg`, `agelaiusphoeniceus2.ogg`, `agelaiusphoeniceus3.ogg`, `agelaiusphoeniceus4.ogg`, `agelaiusphoeniceus5.ogg` (ambientsbird:sounds/ prefix)

## Oregon status
- Abundant breeder in major wetlands, in smaller numbers at small wetlands statewide; occurs west of the Cascades in coastal and valley locations and east of the Cascades in the eastern counties [1]. Seasonal details are not in the ODFW text I read; I treat the following as estimates from general knowledge: year-round resident west of the Cascades with flocks in winter, many eastern Oregon breeders (Harney, Malheur, Klamath basin) move out in winter to the Klamath basin, Rogue Valley and Willamette Valley. No eBird frequency figures retrieved (marked unknown).
- By region: Coast: resident in marshes, estuaries, pastures (common). Willamette Valley: common year-round in cattail marshes, ditches, wet pasture (Sauvie Island, Baskett Slough, Finley); big winter flocks mixed with starlings, cowbirds and Brewer's Blackbirds. Cascades: scarce above ~1,000 m, local at lakes and meadows. Klamath/Siskiyou: abundant breeder in the Klamath marshes. Eastern Oregon: abundant breeder at Malheur, Harney, Summer Lake, Columbia Basin irrigation ditches; winter reduced.
- Forms: the northwest subspecies *A. p. caurinus* (SW British Columbia to NW California) occurs west of the Cascades; *A. p. nevadensis* (SE British Columbia to Idaho and Nevada) east of the Cascades [2]. They look alike at game scale. "Bicolored" blackbirds (*A. p. californicus*, California) have an all-red epaulet without the yellow edge; they do not occur in Oregon proper (I found no Oregon source for the "bicolored" form; treat the Oregon form as the standard red-and-yellow epaulet). The Tricolored Blackbird (separate species) is rare, mostly Klamath and Jackson counties.

## Measurements
| | value | source |
|---|---|---|
| length | male 22-24 cm, female 17-18 cm | Wikipedia [2] |
| wingspan | 31-40 cm (male ~35-40, female ~31-35, estimate) | [2] |
| mass | male 64 g typical (65-80 g range), female 41.5 g (29-35 g in some sources) | [2] |
| tail / bill / tarsus | tail 6.1-10.9 cm, culmen 1.3-3.2 cm, tarsus ~2.1 cm | [2] |
Derived (1 voxel = 6.25 cm): male length 3.6 voxels, wingspan 5.6 voxels, female length 2.8 voxels, wingspan 5.0 voxels; tail ~1.3 voxels, bill ~0.35 voxel.

## Proportions (from `side-male-01.jpg`, approximate)
- Head including bill ~0.22 of length, bill ~0.09 (sharp, conical, about as long as the head is deep); neck short; body ~0.42, depth/length ~0.40 (elongated, slim, not plump); tail ~0.34, long, graduated and often fanned.
- Legs strong, black; tarsus visible ~0.12 of length. Perched posture upright with tail down at ~45 degrees when calling. Folded wing tip reaches about one third down the tail (above the rump).

## Plumage map (measured with palette.py; males are black and the photo has a slight blue-gray cast)
| region | adult male | measured from | notes |
|---|---|---|---|
| head, neck, body | glossy black ~#232427 (head), #32373e (body, lit) | side-male-01, boxes .62 .27 .68 .33 and .375 .52 .50 .58 | sheen blue-black in sunlight; essentially no pattern; field mark is size and all-black form |
| epaulet (lesser coverts) | scarlet red #cc3a30 (orange-red in some lighting, #cb8c49 edge) | side-male-01, box .50 .34 .59 .41 | red epaulet; can be hidden when perched relaxed (only the yellow band peeks out). Strongest field mark at 20+ m |
| epaulet border (median coverts) | cream-yellow #e6d4ab (#f2ead1 lit) | side-male-01, box .475 .35 .50 .385 | pale yellow-cream crescent below and in front of the red patch; present in Oregon birds |
| wings and tail | black-brown #2d3136, faint pale feather edges | side-male-01 | |
| bill | black-gray ~#2c2e33 (measured #8a909c where sky reflection hit the bill, ignore) | visual | conical, sharply pointed |
| eye | dark brown ~#2a1d15 | visual | indistinct in black head |
| legs/feet | black | visual | |
| Adult female | head crown dark brown #534241 with whitish eyebrow; throat buff-peach #d6c3b0 | side-female-01, boxes .41 .27 .475 .30 and .39 .355 .44 .39 | |
| female underparts | white-cream #f1ebf1 base heavily streaked dark brown #504742 | box .39 .45 .45 .58 | bold dark streaks from throat to belly: field mark that distinguishes from sparrows by size |
| female back/wings | dark brown #64585a with buff-rusty feather edges (#908483) | box .5 .42 .625 .56 | mottled; some females show an orange-brown wash on the epaulet |
| female bill | dark gray-brown #55525e | visual | sharp, conical |
- Juvenile: like female but paler with buff fringes and cleaner underparts. Young males (first-year) have a duller orange epaulet, brownish-black patches [2].
- Season: male has pale feather edges in autumn which wear off by spring.
- Field marks at 10-20 m: red epaulet flashed (male), sharp pointed bill, long tail; female: heavily streaked.

## Behaviour (for the AI)
- Activity: diurnal; males begin singing before dawn in breeding season (Feb-Jul in western Oregon, estimate); flocks leave roosts at dawn to feed on fields and return at dusk.
- Habitat/perch: cattail and bulrush marshes, ditches, wet pastures, farm fields. Males perch conspicuously on reed tops, shrubs, fence wires and poles at 1-4 m (up to 10 m on trees/posts); females stay low in vegetation [2]. Nests in cattail/rush/sedge or alder/willow 7.6 cm to 4.3 m above water (typically 0.5-2 m) [2].
- Foraging: omnivorous; weed seeds and waste grain mostly, about a quarter insects and small animals (more in breeding) [2]. Picks plants from stems, probes bases of aquatic plants, hawks insects in flight sometimes [2]; on the ground feeds by walking.
- Ground locomotion: walks (a strut) with a bobbing gait, rarely hops.
- Flight: rapid flaps punctuated by brief glides; undulating [2]. Wingbeat ~10-13 Hz (estimate for a 60 g icterid), cruising 10-15 m/s (estimate), long flights up to 100+ m, flocks fly low (3-10 m) over fields or high (20-50 m) when commuting. Male display flight: slow, fluttery, with the epaulets flared. Take-off: leaps from the perch with a rapid flap, tail fanned.
- Social: territorial polygynous breeders; males defend up to 10 females [2]. Winter flocks from tens to thousands (Oregon: hundreds typical, estimate); post-breeding mixed flocks with Brewer's Blackbird, Brown-headed Cowbird, European Starling [2]; roosts in marshes of thousands in winter (Wikipedia: hundreds of thousands to over a million nationally [2]).
- Response to people: flush distance ~10-25 m for wary flock birds, 5-10 m for territorial males that stay on the perch calling (estimate); males swoop and chase humans near nests [2]. Alarm: harsh "check" and "chee" notes; females chatter.
- Vocal: male song a scratchy "oak-a-lee / konk-la-ree" with a trill, often with the epaulets flared and tail fanned; call "check" and a slurred "terrr-eeee" whistle; female scolding chatter [2]. In western birds the song may be "ooPREEEEEom" [2]. Sings from the top of reeds or posts.
- Interactions: attacks hawks, crows, herons, even much larger birds in territory; males with larger epaulets are better at holding territory (64% of males with dyed-black epaulets lost territories vs 8% of controls) [2]; predators include Northern Harrier, marsh wrens (egg predators), raccoons, owls.

## Vintage Story mapping (proposal)
- Climate: temperate; temperature 0-28 deg C; rainfall 0.4-1.0; forest density 0.0-0.3 (open); near water REQUIRED (marsh, shallow water, tall reeds), altitude low.
- Season: spring/summer in marshes (Mar-Aug); autumn flocks on fields; winter fewer; singing peak Mar-June. Time of day: from dawn to dusk, roosting at night.
- Group size: males 1 (territorial) with 2-5 females in summer; flocks of 8-40 in autumn/winter. Rarity vs robin 1.0: about 0.8 near water, 0 elsewhere.
- Behaviour set: reed-top perch and sing with epaulet flash, ground walk-forage, flock flight with undulation, mobbing chase of raptors, flush to reeds; animations: perch idle, epaulet flare/sing, walk, flap-glide flight, tail fan.

## Sounds
- AmbientsBird: `ambientsbird:sounds/agelaiusphoeniceus.ogg` (plus 2-5), existing.
- No additional recordings catalogued (covered).

## Reference photos
All in `docs/refs/red-winged-blackbird/`; refs.json has full attribution.

| file | view | form | source | licence |
|---|---|---|---|---|
| side-male-01.jpg | side, perched on board (best measuring photo) | adult male | Commons 190298397 | CC BY-SA 4.0 |
| side-male-02.jpg | side, singing | adult male | Commons 193437289 | CC BY-SA 4.0 |
| side-male-03.jpg | side, singing in reeds | adult male | Commons 132636913 | CC BY-SA 4.0 |
| display-wings-male-01.jpg | display, epaulets flared | adult male | Commons 10271562 | CC BY-SA 3.0 |
| back-male-01.jpg | back/side vertical | adult male | Commons 132224768 | CC BY-SA 4.0 |
| front-male-01.jpg | front | adult male | Commons 131949683 | CC BY-SA 4.0 |
| side-female-01.jpg | side, perched (best female) | adult female | Commons 164690007 | CC BY-SA 4.0 |
| side-female-02.jpg | side, small, streaks | female | Commons 165232475 | CC BY-SA 4.0 |
| side-female-03.jpg | side, Beaverton OR | female | iNat 637501444 (Oregon) | CC BY |
| side-female-04.jpg | side on fence | female | Commons 149909532 | CC BY-SA 4.0 |
- No in-flight photographs were obtained; flight views (wing pattern from below/above) remain a gap. The epaulet pattern is shown in display-wings-male-01.jpg.

## Sources
1. https://myodfw.com/wildlife-viewing/species/blackbirds-grackles-and-orioles (ODFW)
2. https://en.wikipedia.org/wiki/Red-winged_blackbird
3. Cornell All About Birds pages returned HTTP 403 and were not read; seasonal/flush/wingbeat values are estimates.
