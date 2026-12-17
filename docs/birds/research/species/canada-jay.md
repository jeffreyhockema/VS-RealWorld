# Canada Jay (*Perisoreus canadensis*)

Code: `canada-jay` · Family: Corvidae · Archetype: corvid (small, fluffy, long-tailed jay, no crest)
AmbientsBird sound key: `ambientsbird:sounds/perisoreuscanadensis.ogg`, `perisoreuscanadensis2.ogg`, `perisoreuscanadensis3.ogg` (as listed by the project; the file names are the ones given by the project owner)
Also known as Gray Jay, Whisky Jack, Camp Robber (Canada Jay is the AOS name since 2018).

## Oregon status
- Resident, non-migratory, cold-adapted conifer forest bird; permanent pair territories year-round [1][2].
- Cascades: the main Oregon population. Found in high-elevation fir, hemlock and lodgepole forest (roughly 900-2000 m, estimate; Mount Hood, Government Camp, Timberline, Santiam Pass, Crater Lake NP, Cascade Lakes) and on the east slope (Fort Klamath, Bobby Lake / Deschutes Co.); uncommon to fairly common but local; regularly at campsites, picnic areas and ski lodges [1][2][3].
- Coast Range / Coast: the coastal belt form is resident from Washington through western Oregon to NW California (Lincoln Co. photos in this set), local, in spruce/hemlock/Douglas-fir forest, mostly in the northern and central coast, uncommon [3][4].
- Willamette Valley: absent, apart from rare wandering individuals; Clackamas Co. foothills and Mount Hood foothills have records (Clackamas Co. photo) (estimate).
- Klamath/Siskiyou: resident in the upper-elevation conifer forest of the southern Cascades (Klamath Co.); southwestern Oregon mountains [1].
- Eastern Oregon: Blue Mountains, Wallowas and the Warner/Strawberry mountains in subalpine fir and spruce forest (white-crowned birds, see Forms) [1].
- No eBird frequency figure found. The ODFW page says it is "a common visitor at mountainous campsites and parks" [1].
- Forms and how they look (Oregon): ODFW states "Blue Mountain birds have a white top of the head, Cascade and Coast birds have white only on the forehead, and Coast Range birds are browner" [1]. In detail [3][4]:
  - *obscurus* ("Oregon jay"): Pacific coastal belt, W Oregon. Darker, brownish-grey ("sooty", smoky chocolate) upperparts and body, the whitish only on the forehead and a small area at the front of the crown, and a darker, more brownish breast (see side-obscurus-02.jpg and front-obscurus-05.jpg, Lincoln Co.). The black hood reaches farther forward.
  - *griseus*: Cascades from SW British Columbia through central Washington/Oregon to N California; paler grey than obscurus but still dark-capped with a whitish forehead and face and a dark hood/nape (side-griseus-01.jpg, Klamath Co.; back-06.jpg, Deschutes Co.).
  - Boreal *canadensis* (not in Oregon; photos side-boreal-07.jpg and front-boreal-08.jpg are included for contrast): paler and cleaner light grey, with a large clean white head, neat black nape patch ("cap" at the back of the head only) and a bright white face; the white of the forehead and cheeks extends to the crown.
  - Blue Mountains birds have a white crown (per ODFW) and look more like the boreal form; the subspecies name was not verified (uncertain).
  - Model the Cascade/Oregon bird: dark grey-brown body, small white forehead patch, black or dark crown/hood extending down below the eye to the nape; this is more "capped" than the boreal bird.

## Measurements
| | value | source |
|---|---|---|
| length | 25-33 cm (typical ~28-30 cm) | [3] |
| wingspan | about 45 cm | [3] |
| mass | 65-70 g | [3] |
| tail / bill / tarsus | tail ~13-14 cm (about 45% of length; long, graduated, tipped pale grey), bill ~1.8-2 cm, short, stubby and black, tarsus ~3.5 cm (estimates from photos) | estimates |
Derived for the model: length 29 cm = 4.6 voxels (~5); wingspan 45 cm = 7.2 voxels (~7). Plump and very fluffy: feathering makes the body appear ~25% deeper than the skeleton.

## Proportions (from side-griseus-01.jpg; estimates)
- Total length 100%: bill ~7%, head ~14% (rounded, no crest), body ~35%, tail ~44% (long relative to the body, tapering).
- Body depth/length ~0.30 (fluffed in cold ~0.36); rounded head and neck merge into a plump breast, a "round teddy" look.
- Legs: short and black; hardly visible when perched on branches; ~3 cm tarsus shows when standing on the ground.
- Wing tip when folded reaches about 1/4 of the way along the tail.

## Plumage map
Sexes alike; males slightly larger. Juveniles (until ~Aug-Sep of the first year) are uniformly dark sooty-grey with a pale moustachial streak and no white head, a distinctive dark "ghost" chick; no good CC photo was found in the candidate set (only text [3]). Colours measured with `tools/refs/palette.py` on docs/refs/canada-jay/side-griseus-01.jpg (Klamath Co. adult, bright overcast light). The coast photo (side-obscurus-02.jpg) was boxed too but is in a shaded, bluish-cast scene, so its values are rough (marked "rough"):

| region | colour / hex (measured) | box | pattern / notes | field mark at 10-20 m |
|---|---|---|---|---|
| forehead / face front (griseus) | cream-white #f2e2d7 (pale buff #e4cfc0 median) | 0.62 0.17 0.66 0.21 | small white-cream frontal patch and lores; in coast birds paler brownish | YES: the pale front of the head |
| crown / hood / nape | dark grey #454a4c, darker #2e2d2c | 0.53 0.15 0.60 0.18 | the dark hood is a dark charcoal cap that begins above the eye and goes to the nape; in coast birds it is a smoky brown-black #29252b (rough) | YES |
| throat | pale grey-white | | the pale throat contrasts with the dark cap | yes |
| breast / belly | mid grey #776d68 (lit #89807d, shaded #6d6461) | 0.46 0.35 0.57 0.52 | soft, uniform, fluffy, no streaks; coast birds darker brown-grey #5e5854 (rough) | body colour |
| back / mantle | grey-brown #6d6461 to #8a8480; coast birds #38332f to #433d3c (rough) | | slightly darker than the breast | |
| wing coverts and flight feathers | dark grey-olive #2d3a2f / #293628 (lit looks green; true colour slate-grey) | 0.38 0.28 0.46 0.38 | no wing bars, slightly paler feather edges | no |
| tail (upper and under) | dark grey #4e4a3f / #3e422e with pale grey-white tips #9f938e | 0.12 0.70 0.22 0.84 | long, graduated, pale-tipped | yes in flight |
| bill | black | | short, stubby | |
| eye | dark brown/black | | | |
| legs and feet | black | | | |
Colour notes: the grey is a warm neutral grey-brown (about #776d68) in daylight; the coast form is visibly browner and darker (~#55514e). Use #e8d8cb (white), #3a3a3e (hood), #7a726e (body), #4a4640 (wing/tail) for the Cascade bird; brown the whole body ~15% darker for the coast form.

## Behaviour (for the AI)
- Activity: diurnal; active in all weather; stays through the winter, which it survives using its food caches and fluffy plumage [3].
- Habitat and perch: closed to semi-open conifer forest (spruce, fir, hemlock, lodgepole pine); perches on conifer branches, trunks (clings), stumps, picnic tables, ski racks; 2-12 m typical perch height (estimate), nests at 2.4-9.1 m (mean ~4.9 m) [3].
- Foraging: omnivore; gleans insects, berries, fungi, carrion, nestlings; the "camp robber": takes bread, crumbs, nuts, jerky and fat from campsites, tables and the hands of hikers [3].
- Caching: scatter-hoarder: thousands of items hidden each summer, each glued by a sticky saliva bolus into bark crevices, under lichen and in conifer needles; retrieved from memory months later (the caches feed it in winter) [3]. Southern populations cache less in summer because of spoilage [3].
- Locomotion on ground: hops, with a tail-up bounce; spends little time on the ground.
- Flight: quiet, buoyant glide-and-flap flight (a few quick flaps then a long, silent glide, wings fully spread, "flight like a soft floating owl"); wingbeat ~5-6 Hz (estimate), cruising speed ~8-10 m/s (estimate), typical flight height 2-12 m, 20-60 m flights between trees (estimate); floats up to a perch and lands with a short upward swoop.
- Social: permanent pairs on a territory (~ 50-100 ha, estimate); the family often includes a dominant juvenile that stays with the pair; groups of 2-5 [3]. Some mixed groups at campsites with Steller's Jays, Clark's Nutcracker and chipmunks.
- Response to people: extremely tame at camps and trailheads; often approaches to 1-2 m and lands on hands and heads for food (front-hand-04.jpg is the Mt Hood hand-feeding photo); where unhabituated, flush distance ~5-15 m (estimate) [3]. Birds remember people who feed them.
- Vocal behaviour: soft whistled "quee-oo", chuckles and clicks, mimics ~40 bird species plus red squirrels and cats; alarm: harsh clicks for a ground predator, repeated whistles for an aerial one [3]. Quiet bird; not a loud singer.
- Interactions: Steller's jays inhibit caching; thefts of caches increase with cache density; nest very early (Feb-Mar even in snow), 2-5 eggs, female incubates ~18.5 d, nestlings leave at 22-24 d; one brood [3]. Lifespan of territory holders ~8 years, record 17+ [3]. Predators: hawks (accipiters), owls, martens.

## Vintage Story mapping (proposal)
- Climate: cold to cool, temperature -5 to 14 deg C (VS), rainfall 0.45-0.95, forest density 0.5-1.0 (conifer only), altitude higher bands (mid to high); absent from warm lowlands.
- Season presence: year-round; slightly stronger near player camps/campfires in winter.
- Time of day: diurnal; peak morning and midday (estimate).
- Group size: 1-3 per spawn; rarity relative to a robin = 1.0: about 0.15-0.2 in cold conifer forest, 0 elsewhere.
- AI tasks: perch-in-conifer, silent glide flight between trees, cache food (use a block or the ground at a small hole animation), approach the player when the player holds or drops food ("camp robber": take an item thrown or landed on the player), flee only when the player runs or an owl appears. Animations: fluff-up, tail-pump, hop, glide with spread wings, peck at hand, head tilt, cache-bolus.

## Sounds
- AmbientsBird: `ambientsbird:sounds/perisoreuscanadensis.ogg`, `perisoreuscanadensis2.ogg`, `perisoreuscanadensis3.ogg` (already present).
- Additional openly licensed recordings (Commons, xeno-canto copies; "Grey Jay"; CC BY-SA 4.0 by Jonathon Jongsma; none downloaded): https://commons.wikimedia.org/wiki/File:Perisoreus_canadensis_-_Grey_Jay_XC254431.mp3 and the same series _XC254432.mp3 _XC254433.mp3 _XC254434.mp3 _XC254435.mp3. Probably not needed as the 3 existing recordings are available.

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-griseus-01.jpg | side-perched | adult, Cascades "griseus" (Klamath Co., OR) | https://www.inaturalist.org/observations/256462965 | no rights reserved | cc0 |
| side-obscurus-02.jpg | side-perched | adult, coastal "obscurus" (Lincoln Co., OR) | https://www.inaturalist.org/observations/112690262 | (c) Alan Rockefeller, some rights reserved (CC BY) | cc-by |
| side-ground-03.jpg | side-perched | adult on ground (Mt Hood) | https://www.inaturalist.org/observations/33877272 | (c) David Anderson, some rights reserved (CC BY) | cc-by |
| front-hand-04.jpg | behaviour | adult taking food from hand (Mt Hood) | https://www.inaturalist.org/observations/112348648 | (c) jacquisimmons, some rights reserved (CC BY-SA) | cc-by-sa |
| front-obscurus-05.jpg | front | adult, coastal obscurus (Lincoln Co., OR) | https://www.inaturalist.org/observations/112805867 | (c) Mandy Hackney, some rights reserved (CC BY) | cc-by |
| back-06.jpg | back | adult (Deschutes Co., OR) | https://www.inaturalist.org/observations/395820464 | (c) Gail A Baker, some rights reserved (CC BY) | cc-by |
| side-boreal-07.jpg | side-perched | adult boreal (Quebec) for contrast | https://commons.wikimedia.org/wiki/File:Perisoreus_canadensis_mercier2.jpg | Cephas | CC BY-SA 3.0 |
| front-boreal-08.jpg | front | adult boreal (Ontario) for contrast | https://commons.wikimedia.org/wiki/File:Perisoreus_canadensis_Lake_Opeongo1.jpg | Mykola Swarnyk | CC BY-SA 3.0 |
| flight-09.jpg | flight-under | adult in flight | https://commons.wikimedia.org/wiki/File:Gray_jay_in_flight_-_Flickr_-_brewbooks.jpg | brewbooks from near Seattle, USA | CC BY-SA 2.0 |
| side-timberline-10.jpg | back | adult 3/4 back (Timberline Lodge, OR) | https://www.inaturalist.org/observations/409614309 | no rights reserved | cc0 |
Oregon photos (iNaturalist, Oregon): griseus Klamath Co., obscurus Lincoln Co., Mt Hood, Deschutes. Boreal photos (Commons) are only for contrast and must not drive the Oregon texture. flight-09 (Washington state, a bird low over snow) is the only flight photo; no spread-wing top/bottom shot with the wing pattern was found. The wing and tail are plain grey so the lack matters little.

## Sources
1. ODFW Crows, Jays and Magpies: https://myodfw.com/wildlife-viewing/species/crows-jays-and-magpies
2. NPS Crater Lake species list (Gray Jay): https://irma.nps.gov/NPSpecies/Reports/Species/Species%20Profile/CRLA/86237
3. Wikipedia, Canada jay: https://en.wikipedia.org/wiki/Canada_jay
4. Subspecies range notes (griseus, obscurus; Aldrich 1955): https://sora.unm.edu/sites/default/files/journals/wilson/v055n04/p0217-p0222.pdf ; Wikimedia Commons category: https://commons.wikimedia.org/wiki/Perisoreus_canadensis
5. Photo palettes: docs/refs/canada-jay/side-griseus-01.jpg, side-obscurus-02.jpg
