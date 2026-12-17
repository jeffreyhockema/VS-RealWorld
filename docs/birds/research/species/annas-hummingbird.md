# Anna's Hummingbird (*Calypte anna*)

Code: `annas-hummingbird` · Family: Trochilidae · Archetype: hummingbird
AmbientsBird sound key: none

## Oregon status
- The only hummingbird regularly present in Oregon in winter. ODFW: uncommon to fairly common at low elevations in western Oregon in winter, especially around feeders; a rare to locally uncommon summer resident in western interior valleys and along the coast [3]. Breeds very early (December to spring on the west side, estimate). Eastern Oregon and high Cascades: rare/absent in winter, mostly post-breeding wanderer in summer-autumn (estimate; no eBird figures found).
- Range history: originally California and Baja chaparral; expanded north to Oregon, Washington and British Columbia in the 1960s-70s, helped by exotic garden plants (eucalyptus, fuchsia), feeders and post-breeding dispersal; now the northernmost year-round hummingbird [1][4].
- Forms: no subspecies in Oregon. Sexes differ clearly; adult males and females both have some rose gorget feathers (female a small central spot, juvenile males show a patchy gorget).

## Measurements
| | value | source |
|---|---|---|
| length | 9.9-10.9 cm (3.9-4.3 in) | [1] |
| wingspan | about 12 cm (4.7 in) | [1] |
| mass | 2.8-5.7 g (males about 4.3 g typical, estimate) | [1] |
| bill | about 1.6-1.9 cm, straight, black (estimate) | est. |
Derived for the model (16 voxels = 1 m): length about 1.7 voxels, wingspan about 1.9 voxels. Practical modelling: a 2x2x2 body with a 1-2 voxel bill and wing planes at about 1 voxel; the real bird is smaller than 1 voxel in cross-section, so scale up if needed for visibility (estimate).

## Proportions (from side-male-lit-gorget-01.jpg and side-female-01.jpg)
Estimates, fractions of total length (bill tip to tail tip, perched):
- bill 0.17-0.19 (a long thin straight spike, roughly equal to head length plus half); head 0.17; neck negligible; body 0.38; tail 0.25 (folded, wings reach to tail tip or just past).
- body depth about 0.45 of body length (plump when perched, slender when hovering).
- legs tiny: feet barely visible, perches low profile; folded wing tip reaches about the tail tip.

## Plumage map
Hex = k-means colour from `tools/refs/palette.py` on side-male-lit-gorget-01.jpg (boxes in fractions) unless noted; hummingbird colours are structural and vary with angle (see Gorget).

| region | adult male | adult female / juvenile | notes |
|---|---|---|---|
| crown | rose-magenta, same as gorget, but often dark, glossy blackish-pink `#25151e` to `#6b1e49` when unlit (box 0.40,0.18,0.46,0.22 reads dark `#262a33` in cool light) | dull gray-green with pale scaly edging, `#928f68` | male crown can flare rose when facing light |
| face / cheek | black-brown mask `#131315` (0.38,0.26,0.43,0.33) with a small rose ear patch `#3e2541` to `#bf93d3` at the lit peak (0.45,0.22,0.49,0.285) | pale gray-buff face with dark ear patch, white post-ocular spot | white post-ocular spot is visible in both sexes |
| eye | black, large | same | |
| throat / gorget | see below, `#923e6e` to `#ca69a4` lit patches over `#441a33` shadow (0.44,0.36,0.48,0.41) | gray-white with dusky spotting `#aaada8` and a few rose-red central feathers | gorget extends in long lateral points behind the cheek, "flared" |
| breast / belly | gray-white, scaled green `#7a899f` as lit (cool), true about `#c8cfc4` (est.) | grayish-buff to white underparts `#bfc0b0` (side-female-01.jpg) | green wash on the flanks |
| flanks | green-washed gray `#53595a` | dull olive-green | |
| undertail coverts | gray-green-white | same | |
| nape / back / mantle | emerald green `#4e837b` median, bright patches `#7eac8c`, deep `#31626b` (0.49,0.42,0.60,0.54) | olive green `#928f68` / `#97966c` (side-female-01.jpg 0.38,0.42,0.50,0.56), pale yellow-green highlights `#cecf9e` | green is iridescent and shifts bronze/golden |
| rump | green | green | |
| wing | primaries and coverts dark purple-black `#334357` to `#23282f` (0.50,0.52,0.62,0.66), narrow and swept | brown-black `#4d443f` | wing silhouette is long, pointed, no wing bars |
| tail upper | green, bronzy-gray `#475b4a`/`#749a74`, dark tip band `#1f2826` | central feathers green, outer rectrices black-gray with white tips | females show white tail corners in flight (outer feathers) |
| bill | black `#121821` | black | long, straight |
| legs / feet | black | black | |

### Gorget: how it looks lit versus dark (texture guidance)
The rose-red gorget and crown are structural colour (feather barbules act as thin-film interference reflectors): they only appear coloured when the viewing angle puts the light-source, feather and eye in a line. When the feather angle is off, the waves cancel and the gorget looks black or very dark brown; the effect is strong enough that a perched male often shows a plain black head and throat until it turns [5]. Measured in the photos:
- Lit (side-male-lit-gorget-01.jpg, head-detail-male-gorget-flared-01.jpg): vivid magenta-rose with some hot pink highlights; k-means clusters `#6b1e49`, `#923e6e`, `#ca69a4`; the true saturated peak is about `#c2287a` to `#d0368c` (est., photo is under-saturated by shading). Iridescent at its brightest it can shift towards red-orange and violet at the fringes.
- Dark (side-male-gorget-dark-01.jpg, a male in overcast, back-lit): the throat and crown read `#1e1f24` to `#242629`, near black with a faint green sheen on the lower edge; the green back remains the only colour.
- Texture proposal (one or two colours): throat/crown base `#1f1d24` (unlit near-black) plus a magenta overlay `#b52a73` as the lit colour on the forward throat and crown; in game light the shader can lerp between the two based on the camera/sun angle if possible; otherwise bake `#8d2a5f` (the mid value) for both. A 2-colour texture is realistic: dark-black default, magenta when facing the player.

Field marks readable at 10-20 m: green back with a dark-looking head and gray underside (male), rose head flash when it turns (male), the size, the hover and dart, the loud rattling squeak display. Female: dull gray-white underside, green back, white tail corners.

## Behaviour (for the AI)
- Activity: diurnal; feeds from dawn through dusk, with peak feeding at sunrise and in the late afternoon; must feed every 10-15 minutes while active (estimate). Overnight and in cold snaps enters torpor (lowered metabolism), more often and longer in cold and at altitude [1]. Resident in the Pacific Northwest in winter; does not migrate, though some move to lower elevations.
- Habitat and perch: gardens, parks, forest edges, oak/madrone/chaparral, riparian thickets; perches on exposed twigs and wires, typically 1.5-6 m up (estimate) with a good view. Males guard a territory from a favourite perch (a bare twig or wire) with a feeding patch.
- Foraging: hovers to take nectar (fuchsia, currant, manzanita, eucalyptus, garden flowers) and sugar-water feeders; hawks small insects in the air and gleans from webs (sometimes eats the spiders); drinks tree sap [1]. Hovers 1-3 s at a flower, then darts to the next.
- Locomotion on ground: does not walk; legs are only for perching and scratching.
- Flight: hovering, dart and stop, backward flight. Wingbeat about 40-50 Hz hovering (population-level summary [6]; a climbing male reached 56 Hz [6]; no species-specific hover figure was extractable); during the display dive about 55 Hz (secondary report [6]). Cruising speed in transit about 7-12 m/s (estimate); darting accelerations are very high. Typical foraging flight height 0.5-6 m. Take-off is vertical or a rapid dart to a new perch; landing on a twig is a slow hover then settle.
- Display dive: the male climbs about 40 m (130 ft), then dives steeply over the female; at the bottom of the dive he reaches about 27 m/s (89 ft/s), about 385 body lengths per second, and makes an "explosive squeak" with the tail feathers [1]. Dive repeated several times from one perch (estimate 5-10 dives in a bout).
- Social: solitary; no flocks. Several birds gather at a feeder but fight. Territorial males chase intruders (other Anna's, Rufous and Allen's in migration, even larger birds) in tight spiral chases of several seconds, flare the gorget and give rapid chatter.
- Response to people: very tolerant of people near feeders and gardens (approach to 1-3 m; estimate); flushes only at a sudden movement, darting 10-20 m to a high perch.
- Vocal behaviour: males sing a long, scratchy, rambling series of squeaks and buzzes (a few minutes, sometimes 30 s bursts) from a perch in winter and early spring (December to May), unusual for hummingbirds; rapid "chk chk" chatter during chases; the display-dive squeak from the tail [1][3].
- Interactions: preys on none; preyed on by Cooper's hawks, sharp-shinned hawks, loggerhead shrike, domestic cats. Birds can shake their body up to 55 times per second to shed rain or pollen [1]. Notable reads in game: feeder dive-bombing and chases, hover at flowers, perched male with dark head that flashes rose when turning.

## Vintage Story mapping (proposal)
- Climate: mild; temperature -3 to 25 deg C (winter-active down to about -5, estimate), rainfall 0.3-0.9, forest density 0.0-0.5 (gardens, edges, flowering shrubs), altitude below 800 m (estimate), near flowers or sugar sources (flowering plants, beehives or a feeder block if added).
- Season presence: year-round in western Oregon (it is the winter hummingbird); activity is lower in the first half of the day in cold snaps. Active whole daylight period with peaks at dawn/dusk.
- Group size 1 (solitary); spawn rarity about 0.1-0.2 of a robin (estimate), only near flowers.
- AI tasks: hover-at-flower (nectar), perch-and-guard, territorial chase of other hummingbirds, display dive (male, vertical climb and fast swoop with squeak sound), feeder visit, flush-dart. Animations: hover (fast wing buzz, very short wing loop), perch, dart, display dive, tail-spread.

## Sounds
- AmbientsBird: not present.
- Openly licensed (do not download):
  - Display flight with loud squeak (dive sound), Jonathon Jongsma, xeno-canto XC109651, CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Calypte_anna_-_Anna%27s_Hummingbird_XC109651.mp3 [2]
  - Male song from a perch in chaparral, Jonathon Jongsma, XC109852, CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Calypte_anna_-_Anna%27s_Hummingbird_XC109852.mp3 [2]
  - Song from top of a 2 m bush, Jongsma, XC99550, CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Calypte_anna_-_Anna%27s_Hummingbird_XC99550.mp3 [2]
  - Perched male songs and cold-weather recordings by Bushman: XC153035, XC156822, XC157666, CC BY-SA 3.0; the same Commons file-name pattern (`Calypte anna - Anna's Hummingbird XC153035.mp3`) [2]
- No openly licensed isolated recording of the wing hum (hover buzz at about 40-50 Hz) was found; use a synthesised low buzz or layered insect hum and keep volume low (estimate). The tail-feather dive squeak is the one non-vocal sound to reproduce (XC109651).

## Reference photos
| file | view | form | source page | author | licence |
|---|---|---|---|---|---|
| side-male-lit-gorget-01.jpg | side | male-lit-gorget | https://commons.wikimedia.org/wiki/File:Anna%27s_Hummingbird_-_0L8A9194.jpg | Nigel | CC BY 2.0 |
| front-male-lit-gorget-01.jpg | front | male-lit-gorget | https://commons.wikimedia.org/wiki/File:Anna%27s_Hummingbird_7050g.jpg | Vickie J Anderson, http://www.wildlifeimagesupclose.com | CC BY-SA 4.0 |
| head-detail-male-gorget-flared-01.jpg | head-detail | male-gorget-flared | https://www.inaturalist.org/observations/193667173 | (c) River Ahlquist, some rights reserved (CC BY) | cc-by |
| side-male-gorget-dark-01.jpg | side | male-gorget-dark | https://www.inaturalist.org/observations/104850751 | (c) Brodie Cass Talbott, some rights reserved (CC BY) | cc-by |
| hover-male-01.jpg | hover | male | https://commons.wikimedia.org/wiki/File:Anna%27s_hummingbird_(Calypte_anna)_male_in_flight_Campbell_River.jpg | Charles J. Sharp | CC BY-SA 4.0 |
| side-female-01.jpg | side | female | https://commons.wikimedia.org/wiki/File:Anna%27s_hummingbird_(41124).jpg | Rhododendrites | CC BY-SA 4.0 |
| behaviour-flower-female-01.jpg | behaviour-flower | female | https://www.inaturalist.org/observations/299623938 | (c) Daniel S. Katz, some rights reserved (CC BY) | cc-by |
| head-detail-female-01.jpg | head-detail | female | https://www.inaturalist.org/observations/19005050 | (c) David Anderson, some rights reserved (CC BY) | cc-by |
| behaviour-feeder-male-01.jpg | behaviour-feeder | male | https://commons.wikimedia.org/wiki/File:Anna%E2%80%99s_Hummingbird_at_a_bird_feeder_in_Sea_Ranch,_California.jpg | Frank Schulenburg | CC BY-SA 4.0 |
| hover-female-01.jpg | hover | female | https://commons.wikimedia.org/wiki/File:Female_annas_hummingbird_hovering.jpg | Mfield, Matthew Field, http://www.photography.mattfield.com | CC BY-SA 3.0 |

Notes: the male-lit photo (Nigel, Flickr) is the best proportion and plumage reference; the "gorget-dark" iNaturalist photo shows the unlit (black) head. hover-male-01 (Charles J. Sharp, Campbell River BC) shows wings spread in hover. The female hover photo shows the wing blur and the tail fan; hover-female and hover-male are not Oregon but are the same species. No sharp wing-spread-from-below photo of a hovering Anna's was found.

## Sources
1. https://en.wikipedia.org/wiki/Anna%27s_hummingbird (measurements, display dive, range expansion, torpor)
2. https://commons.wikimedia.org/w/api.php (Commons audio search and licences read 2026-12); xeno-canto recordings mirrored on Commons
3. https://myodfw.com/taxonomy/term/1335 and https://myodfw.com/wildlife-viewing/species/hummingbirds (Oregon status; seen through search results)
4. https://www.journals.uchicago.edu/doi/10.1086/704249 (Ecological release of the Anna's hummingbird during northern range expansion; seen in search results); https://home.nps.gov/articles/anna-s-hummingbird.htm
5. https://www.allaboutbirds.org/news/?p=58465 (What is the essence of iridescence? Ask a hummingbird) and https://pmc.ncbi.nlm.nih.gov/articles/PMC2892424 (hovering Anna's hummingbird kinematics)
6. https://sfenvironment.org/node/3724 (40-50 wingbeats per second), https://www.nationalgeographic.com/science/article/annas-hummingbird-outflies-falcons-and-fighter-pilots (dive speed, 55 Hz), JEB climb study https://cob.silverchair.com/jeb/article-pdf/221/24/jeb191171/1906073/jeb191171.pdf (up to 56 Hz); all read only as search snippets
7. https://www.allaboutbirds.org/guide/Annas_Hummingbird/overview (HTTP 403, not read)
