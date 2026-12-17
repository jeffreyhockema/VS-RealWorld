# Black-capped Chickadee (*Poecile atricapillus*)

Code: `black-capped-chickadee` · Family: Paridae · Archetype: small-passerine
AmbientsBird sound key: none

## Oregon status
- Resident (ODFW [1]). ODFW: resident at low to moderate elevations in western Oregon from the Willamette Valley and coastal counties south to Douglas County, and across most of eastern Oregon except the southeastern corner [1]. No eBird frequency figures retrieved (marked unknown).
- By region: Willamette Valley: resident, uses deciduous and mixed woods, riparian cottonwood/alder/ash, orchards and suburbs; Salem observers note black-caps prefer deciduous trees [2]. Coast: resident in coastal counties (range is patchy). Cascades: reaches roughly 2-10 miles west of the Cascade crest and occurs east of it, and in the Blue, Siskiyou, Wallowa and Warner mountains [1]. Klamath/Siskiyou: resident in the mountains, sparse (estimate). Eastern Oregon: resident in riparian/aspen/willow and foothill woods, not in treeless steppe.
- Oregon form: the west-coast subspecies *P. a. occidentalis* (SW British Columbia to NW California) [3]; visually very close to eastern birds: slightly darker flanks and less white in the wing/tertial edges (general knowledge).
- Look-alike to avoid confusing in game: Chestnut-backed Chickadee (conifer forests, western Oregon, abundant [1]) and Mountain Chickadee (montane conifers) occur in the same areas; Black-capped has no white eyebrow and has a gray back.

## Measurements
| | value | source |
|---|---|---|
| length | ~12-15 cm (typical 13 cm; Cornell figure from memory, Cornell page not readable) | recall of Cornell, unverified |
| wingspan | ~16-21 cm (typical 19 cm) | recall of Cornell, unverified |
| mass | 10-14 g | Wikipedia [3] |
| wing | male 63.5-67.5 mm, female 60.5-66.5 mm | [3] |
| tail | male 58-63 mm, female 56.3-63 mm (long, about 45% of total length) | [3] |
| bill / tarsus | bill 8-9.5 mm, tarsus 16-17 mm | [3] |
Derived (1 voxel = 6.25 cm): length 2.1 voxels, wingspan 3.0 voxels, tail ~0.95 voxel, bill ~0.14 voxel (sub-voxel; consider 0.25-voxel units or a 2x readability scale).

## Proportions (from `side-adult-02.jpg`, approximate, perspective-affected)
- Head ~0.22 of length (large round head, almost no neck); bill ~0.05; body ~0.33 (round, depth/length ~0.7); tail ~0.42, held in line with or slightly below the body axis, with a rounded/graduated tip.
- Legs: short, dark gray; tarsus visible ~0.10 of length. Folded wingtip reaches the base of the tail then the wing sits mid-tail-base (about one quarter of the tail covered).

## Plumage map (measured with `tools/refs/palette.py` on `side-adult-02.jpg`; the photo has a cool blue-lilac cast, so greys read ~5-8% too blue)
| region | colour | box | pattern / notes |
|---|---|---|---|
| cap and nape | glossy black #38323c (shadow #262229) | .44 .24 .55 .27 | cap extends over eye to nape; field mark |
| face/cheek | white #e6e3f4 (blue-cast; true ~#f0efec) | .46 .30 .54 .34 | broad white cheek patch under the cap; field mark |
| bib/throat | black #2b272e | .44 .35 .49 .40 | sharp-edged black bib, ragged lower edge; field mark |
| breast/belly | white to pale gray-buff #bdb9c3 (lit #e3e0ee) | .45 .44 .56 .57 | white centre, shaded gray underneath |
| flanks | buff #9a9293 measured (shadow; photographed birds range from pale buff #d8c9ae to cream); true flank is warm buff, estimated #cdb99b | .49 .52 .56 .61 | buffy wash on the lower sides in good light (see side-adult-03, behaviour-adult-01) |
| back/mantle and rump | soft blue-gray #76727d (true ~#8a8f98) | .575 .38 .625 .455 | plain gray, no streaks |
| wing | gray-brown #635f69, dark centres #2b272a | same | tertials and greater coverts have broad white edges; creates a pale panel on the folded wing; primaries narrowly edged white |
| tail | dark gray #575050 with pale edges #afadbc | .76 .70 .80 .76 | long, outer feathers edged white |
| bill | black | visual | short, tiny, thin |
| eye | black-brown, indistinct | visual | in black/white head the eye is only visible as a dot in the white cheek/cap boundary |
| legs/feet | dark blue-gray ~#4a4a58 | visual | |
- Sexes alike. Juvenile similar but duller, cap sooty-black, fresher with fluffed look (general knowledge). Plumage changes: fresh fall birds more buff; spring birds worn and paler (general knowledge).
- Field marks at 10-20 m: black cap and bib with white cheek, small round body, long tail; "chick-a-dee" voice.

## Behaviour (for the AI)
- Activity: diurnal; small energy budget, feeds nearly continuously in cold weather; males sing "fee-bee" mostly Jan-May at dawn. Nocturnal torpor: lowers body temperature by up to 12 deg C (from ~42) on cold nights; roosts alone in dense foliage or cavities [3].
- Habitat/perch: deciduous and mixed woods, riparian thickets, orchards, suburbs; perches at 1-10 m in shrubs and mid-canopy twigs, trunks; nests in tree cavities 1-7 m up (excavates in soft rotted wood or uses nest boxes) [3].
- Foraging: acrobatic gleaning along twig tips, hanging upside-down, brief hovers and short sally flights; hammers sunflower seeds held under its feet. Summer diet largely caterpillars and insects; seeds and berries in winter. Caches seeds in bark crevices, needle clusters and knotholes, remembering sites for up to 28 days [3].
- Ground locomotion: hops, rarely on ground; usually feeds off the ground.
- Flight: slightly undulating with rapid wingbeats; typical flights under 15 m at about 20 km/h (5.5 m/s) [3]. Wingbeat rate ~20-25 Hz (estimate); avoids open ground and follows tree lines [3]. Short whirring flit between branches, flies one at a time in a loose stream when crossing gaps.
- Social: winter flocks of ~4-10 (estimate; stable dominance hierarchy [3]); mixed-species flocks with Bushtits, Golden- and Ruby-crowned Kinglets, nuthatches, Brown Creepers, Downy Woodpeckers, warblers [3]. Chickadee calls recruit the others [3].
- Response to people: bold; approaches to within 1-3 m, readily feeds at feeders and may land on a still hand in some areas; flush distance ~2-5 m (estimate). Alarm: high "see"/"tseet", hawk "zee"; more "dee" notes signal a smaller, more dangerous predator (up to 23 notes for a pygmy-owl) [3].
- Vocal: "fee-bee" two-note whistle (male, mostly when isolated from flock), "chick-a-dee-dee-dee" call, gargle, hiss, snarl, twitter [3]. Sings from tree-top and mid-canopy perches.
- Interactions: mobbing leader around owls and hawks; predators Sharp-shinned and Cooper's Hawks, pygmy-owls, shrikes, cats; competes with Chestnut-backed Chickadee for nest sites.

## Vintage Story mapping (proposal)
- Climate: temperate, temperature 0-20 deg C; rainfall 0.3-0.8; forest density 0.3-0.8 (deciduous/mixed preferred); near water/riparian bonus; altitude low to moderate.
- Season: all year; flocks in winter; pairs in spring/summer. Diurnal; midday lull in heat.
- Group size: 2-6 in winter (in mixed flocks), 1-2 in summer; rarity vs robin 1.0: about 0.8.
- Behaviour set: canopy-glean (hang under twigs), short hops between perches, flit flight, cache-seed, curious approach, mob calls; animations: perch idle, hop, hang inverted, flit flight, tail flick.

## Sounds
- AmbientsBird: none.
- Openly licensed (Wikimedia Commons, xeno-canto recordings, recordist Jonathon Jongsma, CC BY-SA 3.0; not downloaded):
  - XC114086 (calls) https://commons.wikimedia.org/wiki/File:Poecile_atricapillus_-_Black-capped_Chickadee_-_XC114086.ogg
  - XC70185 https://commons.wikimedia.org/wiki/File:Poecile_atricapillus_-_Black-capped_Chickadee_-_XC70185.ogg
  - XC77884 (gargle call) https://commons.wikimedia.org/wiki/File:Poecile_atricapillus_-_Black-capped_Chickadee_-_XC77884.ogg
  - XC86760 (scolding) https://commons.wikimedia.org/wiki/File:Poecile_atricapillus_-_Black-capped_Chickadee_-_XC86760.ogg
  - XC132861 (several birds singing) https://commons.wikimedia.org/wiki/File:Poecile_atricapillus_-_Black-capped_Chickadee_XC132861.ogg
  - XC123506 (soft chatter between pair) https://commons.wikimedia.org/wiki/File:Poecile_atricapillus_-_Black-capped_Chickadee_XC123506.ogg
  - XC121068 (two birds flitting) https://commons.wikimedia.org/wiki/File:Poecile_atricapillus_-_Black-capped_Chickadee_XC121068.ogg
  - Locations for these were not verified (eastern/Rocky Mountain birds likely, Jongsma records in Colorado/Wyoming area); use Oregon recordings if available.

## Reference photos
All in `docs/refs/black-capped-chickadee/`; refs.json has full attribution. No licence worse than CC BY-SA.

| file | view | form | source | licence |
|---|---|---|---|---|
| side-adult-01.jpg | side, perched on twig (tail in profile) | adult | Commons 100722573 | CC BY-SA 4.0 |
| side-adult-02.jpg | side/3-4, perched on branch (best measuring photo) | adult | Commons 15305238 | CC BY-SA 3.0 |
| side-adult-03.jpg | side, perched | adult | Commons 9658990 | CC BY-SA 3.0 |
| front-adult-01.jpg | front/3-4 | adult | Commons 141699038 | CC BY-SA 4.0 |
| back-adult-01.jpg | back and tail, bending | adult | Commons 146436999 | CC BY-SA 4.0 |
| underside-hanging-adult-01.jpg | hanging, back and tail visible | adult | Commons 154353712 | CC BY-SA 4.0 |
| behaviour-adult-01.jpg | back, Oregon, on rail | adult | iNat 573846155 (Oregon) | CC BY |
| behaviour-adult-02.jpg | inverted feeding | adult | Commons 200434507 | CC BY-SA 4.0 |
- No in-flight photographs were found in the candidates; flight views remain a gap. Most Commons photos are from eastern North America (no location in the metadata); one is from Oregon. Western birds are very similar.

## Sources
1. https://myodfw.com/wildlife-viewing/species/chickadees-and-nuthatches
2. https://www.salemreporter.com/2024/03/28/column-its-nesting-season-for-salems-chickadees/
3. https://en.wikipedia.org/wiki/Black-capped_chickadee
4. Cornell All About Birds Black-capped Chickadee pages returned HTTP 403; length/wingspan are recalled values and marked unverified.
5. Wikimedia Commons file pages listed under Sounds.
