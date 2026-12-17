# Steller's Jay (*Cyanocitta stelleri*)

Code: `stellers-jay` · Family: Corvidae · Archetype: corvid (small, crested forest jay)
AmbientsBird sound key: none (AmbientsBird has no Steller's Jay clip; needs an openly licensed recording, see Sounds)

## Oregon status
- Common resident statewide in mesic and dry conifer and mixed conifer-hardwood forest from valley floors to near timberline [1].
- Coast Range and Cascades: common to abundant year-round; breeds in both ranges [1].
- Willamette Valley: resident in wooded suburbs, riparian forest and Douglas-fir stands; some downslope winter movement and feeder visits in cold weather (apparently nomadic, not a set migration) [2][3].
- Klamath/Siskiyou: common in conifer and oak-conifer woods. Eastern Oregon: Blue Mountains, Wallowas and east-slope Cascades pine and mixed conifer; absent from treeless steppe (birds there may be the paler interior type, see below) [1].
- No eBird frequency figure found; qualitatively one of the five most visible forest birds in western Oregon.
- Forms: the Pacific coastal birds (*C. s. stelleri* group, includes the Oregon Coast/Willamette birds) have a blackish-brown head, crest and mantle fading into deep blue (dark overall with brilliant blue wings/tail), with small whitish streaks on the forehead and above the eye. Interior (Rocky Mountain) forms are paler, with a bold white eyebrow streak above the eye; which race occupies the Blue Mountains was not verified (uncertain). Most photos in this set are the coastal/Cascade type [4].

## Measurements
| | value | source |
|---|---|---|
| length | 30-34 cm | [4] |
| wingspan | ~44-49 cm (estimate from references; not given in fetched sources) | estimate |
| mass | 100-140 g | [4] |
| tail / bill / tarsus | tail ~14-15 cm (about 45% of the total length, estimate from photo); bill ~3 cm, straight, strong, black; tarsus ~4.5 cm | estimates from side-adult-02 |
Derived for the model: length 32 cm = 5.1 voxels (~5); wingspan 46 cm = 7.4 voxels (~7).

## Proportions (from side-adult-02.jpg and side-adult-01.jpg; estimates)
- Total length 100%: bill ~9%, head including crest ~20%, body ~32%, tail ~40% (long, slightly rounded, pointed down at rest).
- Head crest: tall, ~3 cm, adds height; flattened when feeding, raised when excited or alarmed.
- Body depth/length ~0.30. Body is compact; long tail and fairly long legs (jay "stands high") with ~4.5 cm tarsus visible.
- Wingtip when folded reaches about 1/3 along the tail from the base.

## Plumage map
Sexes alike. Juveniles are duller, browner/greyer, with a shorter crest and a pale-ish gape (juvenile-09 photo, Wasco Co.). Colours measured with `tools/refs/palette.py` on docs/refs/stellers-jay/side-adult-02.jpg (sunlit adult, boxes x0 y0 x1 y1):

| region | colour / hex (measured) | box | pattern / notes | field mark at 10-20 m |
|---|---|---|---|---|
| crest and crown | charcoal/black #373739 to #555658 | 0.52 0.12 0.58 0.17 | tall pointed crest; faint white streaks on the forehead and over the eye (coastal) | YES: black crested head |
| face / cheek | dark grey-black #434347 to #626167 | 0.55 0.22 0.60 0.26 | blue-grey streaks on the forehead and throat in some | yes |
| nape and upper mantle | grey-slate #9698a6 (lit grey) | 0.40 0.28 0.50 0.34 | the black head fades into the blue body over the back/shoulder; on this bird the shoulder band reads grey; darker blackish in coastal birds | transition mark |
| back / scapulars / wing coverts | bright blue #668ad3 (lit), #4c68a2 (shade); lit highlights #89b0ee | 0.38 0.42 0.52 0.52 | barred with fine darker blue barring on the secondaries, tail and greater coverts | YES |
| belly and flanks | blue-teal #79a1cc (lit), #516b85 (shade) | 0.45 0.52 0.57 0.58 | duller than the back; dark blue-black on the lower belly | yes |
| rump | pale blue (azure) #8faeda | | pale rump shows in flight | partial |
| tail (upper) | blue #6186c6 with black barring | 0.24 0.68 0.32 0.82 | barring visible in direct light | yes |
| primaries / secondaries | dark blue-black with blue edges | | barred; underwing dark grey-black (flight-under-10) | in flight |
| underwing | dark grey-brown, slight blue | | | |
| bill | black | | strong, straight | |
| eye | dark brown | | | |
| legs and feet | black | | long, strong | |
Lighting note: blue is structural colour, reads much darker and more black in shade and much brighter in sun; use #4c68a2 base and #668ad3 highlight. Note the Oregon coastal birds are visibly darker than this one (see side-adult-01, back-adult-08).

## Behaviour (for the AI)
- Activity: diurnal; most active early morning and again late afternoon; comes to feeders year-round; stays active in winter (no migration; may drop to lower elevation) [2][3].
- Habitat and perch: conifer forest; mid-canopy and sub-canopy, 3-20 m up perches (estimate), but forages on the ground; perches on stumps, feeder rails, picnic tables; nest in conifers 3-15 m high (estimate; nest 25-43 cm across, includes mud) [4].
- Foraging: omnivorous: about 2/3 plant matter (conifer seeds, acorns, nuts, berries) and 1/3 animal matter (insects, small rodents, eggs, nestlings; occasional small reptiles) [4]; hops and walks on the ground, gleans bark, hammers acorns held under a foot, raids campsites and bird feeders (peanuts, sunflower seeds).
- Caching: stores acorns and conifer seeds in the ground or in trees for the non-breeding season; competes with Canada Jays at campsites [4].
- Locomotion on ground: hops; long-legged bounding hops, tail up.
- Flight: strong, direct flight with deep wingbeats, not undulating over long distances; wingbeat ~4-5 Hz (estimate by mass-scaling), cruising speed ~10-13 m/s (estimate); short flights between trees, 5-25 m high; glides down to a perch with wings partly spread; short broad wings make flight look floppy, tail long and trailing.
- Social: pairs in the breeding season (monogamous); in autumn and winter small loose groups of 2-8 (estimate) at feeders; will join mixed-species flocks of chickadees, nuthatches and kinglets (estimate).
- Response to people: bold at feeders and campsites (approaches within 1-3 m); in wild woods flush distance 10-25 m (estimate); flees up into a conifer, often giving the harsh "shaack-shaack-shaack" alarm [4].
- Vocal behaviour: harsh "shaack, shaack" call; a "shook-shook-shook" rattle; soft "hoodle" whistle and a female rattle; males give a high "gleep"; alarm is a harsh nasal "wah". Jays mimic hawk calls (Red-tailed Hawk, scream) to scare other birds away from food, and vary alarm calls by predator type (e.g. they hold off foraging longer after seeing a Northern Goshawk than after hearing one) [4]. Calls from the mid-canopy in all seasons; a quiet "whisper song" in spring.
- Interactions: mobs owls and hawks; steals eggs and nestlings (including Marbled Murrelet nestlings); competes with Canada Jay and Gray Jay; the pair bond is monogamous and the nest is built by both, the female incubates ~16 d, nestling period ~16 d, 2-6 eggs [4].

## Vintage Story mapping (proposal)
- Climate: temperate to cool, temperature 3-20 deg C, rainfall 0.4-0.9 (moist conifer to dry conifer), forest density 0.4-1.0 (conifer and mixed forest; also edge), altitude 0-2000 m; absent from open grassland.
- Season presence: year-round; a bit more near human structures or feeders in winter (cold months); little change in density.
- Time of day: diurnal, peaks at 07:00-10:00 and 16:00-19:00 (estimate).
- Group size: 1-2 at spawn, up to 4 in winter. Rarity relative to a robin = 1.0: about 0.5 in conifer forest, 0.1 in mixed edge, 0 in open land.
- AI tasks: perch-in-canopy and call, ground-forage-hop, seed/nut caching (a distinct behaviour with a small hole animation and a stash block), flush (flee up into a conifer, with the harsh alarm call), approach feeder/dropped food (bold behaviour), mobbing of owls (optional), mimic hawk call (a flavour sound). Animations: hop, crest raise/lower, peck, flap flight with long tail, glide to perch, head tilt.

## Sounds
- AmbientsBird: none for Steller's Jay.
- Openly licensed recordings (Commons copies of xeno-canto, CC BY-SA 3.0; none downloaded):
  - https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri_-_Steller%27s_Jay_-_XC109653.ogg (Jonathon Jongsma, CC BY-SA 3.0, calls)
  - https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri_-_Steller%27s_Jay_-_XC109654.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri_-_Steller%27s_Jay_-_XC110259.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  - https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri_-_Steller%27s_Jay_-_XC110261.ogg (Jonathon Jongsma, CC BY-SA 3.0)
  Recording localities not checked; the dataset is probably California/Pacific coast. BY-SA share-alike applies to the audio asset. Also a possible mimic, "Red-tailed Hawk scream", which could be made from the AmbientsBird Red-tailed Hawk clip if present.

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-adult-01.jpg | side-perched | adult (dark, Oregon-type) | https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri_462844093.jpg | Cricket Raspet | CC BY 4.0 |
| side-adult-02.jpg | side-perched | adult, rear 3/4 on branch | https://commons.wikimedia.org/wiki/File:Steller%27s_Jay_DSC1327.jpg | VJAnderson | CC BY-SA 4.0 |
| side-ground-03.jpg | side-perched | adult on ground | https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri,_Guatay,_San_Diego_County,_California_1.jpg | gaudettelaura | CC BY 4.0 |
| side-tail-04.jpg | side-perched | adult, long tail | https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri_stelleri,_Vancouver_1.jpg | Thomas Quine | CC BY-SA 2.0 |
| back-front-adult-05.jpg | front | adult (note white eyebrow streaks) | https://commons.wikimedia.org/wiki/File:Cyanocitta_stelleri_459430401.jpg | Dan Vickers | CC BY 4.0 |
| head-detail-06.jpg | head-detail | adult, crest raised (Oregon) | https://www.inaturalist.org/observations/196772669 | (c) Michele Karmartsang, some rights reserved (CC BY) | cc-by |
| front-adult-07.jpg | front | adult (Washington Co., OR) | https://www.inaturalist.org/observations/195040824 | (c) Casey H. Richart, some rights reserved (CC BY) | cc-by |
| back-adult-08.jpg | back | adult (Oregon) | https://www.inaturalist.org/observations/277758967 | (c) Michele Karmartsang, some rights reserved (CC BY) | cc-by |
| juvenile-09.jpg | juvenile | juvenile/molting (Wasco Co., OR) | https://www.inaturalist.org/observations/106003926 | (c) John Rosford, some rights reserved (CC BY) | cc-by |
| flight-under-10.jpg | flight-under | adult, wings spread from below/behind | https://commons.wikimedia.org/wiki/File:Steller%27s_Jay,_Running_Springs,_California_2009_-_12.jpg | tracie7779 | CC BY-SA 2.0 |
Notes: side-adult-01 and back-adult-08 show the dark coastal-Oregon look; side-adult-02 is the best lit colour reference (blue-grey mantle). Only one in-flight image (flight-under-10, California, wings spread from below, carrying a peanut) was usable; no true top-view flight photo.

## Sources
1. ODFW Crows, Jays and Magpies: https://myodfw.com/wildlife-viewing/species/crows-jays-and-magpies
2. NPS Bryce Canyon, Steller's Jay: https://www.nps.gov/brca/learn/nature/stellersjay.htm
3. Morrison and Yoder-Williams banding study (nomadic winter movement): https://sora.unm.edu/sites/default/files/journals/nabb/v009n02/p0012-p0015.pdf
4. Wikipedia, Steller's jay: https://en.wikipedia.org/wiki/Steller%27s_jay
5. Cornell All About Birds (blocked 403): https://www.allaboutbirds.org/guide/stellers_jay
6. Photo palettes: docs/refs/stellers-jay/side-adult-02.jpg
