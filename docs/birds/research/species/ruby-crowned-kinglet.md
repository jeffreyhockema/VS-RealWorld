# Ruby-crowned Kinglet (*Corthylio calendula*)

Code: `ruby-crowned-kinglet` · Family: Regulidae · Archetype: small-passerine
AmbientsBird sound key: `ambientsbird:sounds/corthyliocalendula.ogg`, `ambientsbird:sounds/corthyliocalendula2.ogg`

## Oregon status
- Winter resident throughout Oregon (ODFW [1]), breeds in high-elevation conifer forest, mainly east of the Cascade crest where it is common in summer, plus the Blue, Wallowa and locally the Warner mountains [1]. After breeding it disperses west into the Columbia Gorge, Willamette Valley and Cascades [1]. No eBird frequency figures retrieved (marked unknown).
- By region: Coast and Willamette Valley: common winter resident (about Oct-Apr), peak migrants April and Sept-Oct (estimate); found in garden shrubs, riparian woods, oak, conifer edges, often in mixed flocks. Cascades: breeds in higher-elevation fir/spruce/lodgepole (estimate for west slope; ODFW says primarily east of crest) and moves downslope in winter. Klamath/Siskiyou: winter resident, a few breed at high elevations (estimate). Eastern Oregon: summer breeder in Blue/Wallowa/Warner mountain conifers, winter sparse (most leave).
- Forms: Pacific/northwestern breeders belong to *C. c. grinnelli* (resident or short-range migrant in the Pacific Northwest) [2]; no visible difference at game scale. Males have a concealed scarlet crown patch shown only when excited; females and immatures lack it. Easy to confuse with Hutton's Vireo (shorter wingbar, thicker bill, no black bar below the wingbar).

## Measurements
| | value | source |
|---|---|---|
| length | 9-11 cm | Wikipedia [2] |
| wingspan | 16-18 cm | [2] |
| mass | 5-10 g (typical ~6.5 g) | [2] |
| tail / bill / tarsus | tail ~4 cm (about 40% of length), bill ~0.8 cm, tarsus ~1.8 cm (estimates from the photograph) | estimate |
Derived (1 voxel = 6.25 cm): length 1.6 voxels, wingspan 2.7 voxels, tail ~0.65 voxel. A real-scale kinglet is smaller than 2 voxels; recommend modelling at 0.25-voxel precision or a 2x readability scale.

## Proportions (from `side-adult-01.jpg`, approximate; bird facing left and rotated slightly toward the camera)
- Head ~0.25 of length; bill ~0.07 (thin, short, pointed); neck absent; body ~0.40 and very round (depth/length ~0.8); tail ~0.35, short, notched.
- Legs thin dark; tarsus visible ~0.12 of length; feet relatively big with long toes. Folded wing tip reaches about one third down the tail.

## Plumage map (measured with palette.py on `side-adult-01.jpg`; the photo is cool-toned and desaturated; olive-yellow edge colours are close to reality)
| region | colour | box | notes |
|---|---|---|---|
| crown (male) | scarlet-red crown patch, concealed; sunlit measured #f6a87c (overexposed). True pigment closer to #d8402c (estimate) | head-detail-male-01.jpg, box .38 .20 .46 .27 | visible only in display/agitation; mostly olive crown. Field mark when shown |
| crown (female/normal) | gray-olive #8c9582 | side-adult-01, box .50 .26 .625 .32 | |
| face/cheek | pale gray-olive #969c90 | box .34 .41 .40 .45 | plain, with bold eye-ring |
| eye-ring | broken white-buff ring, ~#e8e8d8 | visual (too small to box) | broken at top, bold; makes the large black eye "bug-eyed"; key field mark |
| back/mantle, rump | olive-gray #8c9582 (true olive-green ~#8d9868) | box .50 .26 .625 .32 | rump slightly more yellow-green |
| wing bars | white-buff, upper bar bold, lower bar fainter #dcdfd9 | box .66 .26 .68 .35 | two bars, with a dark bar (blackish-brown) between and below the first bar: field mark |
| flight-feather edges | olive-yellow #8d8756 (sunlit lighter #b4b060) | box .71 .27 .78 .33 | greenish-yellow edge on the folded primaries |
| breast/belly/flank | pale grayish olive-buff #7d7964 (shadow) to #a7a98b (lit) | box .375 .44 .53 .55 | washed yellowish-buff flank, unstreaked |
| undertail coverts | whitish buff | visual | |
| tail | dark brown-gray with olive edges | visual | |
| bill | thin black | visual | |
| eye | black | visual | |
| legs/feet | dark brown-black, pale yellow-brown soles | visual | |
- Sexes alike except crown; juveniles like females. Autumn birds slightly more yellow-green; spring birds duller (general knowledge).
- Field marks at 10-20 m: tiny size, white eye-ring, bold wingbar with dark bar below, constantly flicking wings.

## Behaviour (for the AI)
- Activity: diurnal, highly active, always on the move; males sing in spring (April-June) from the canopy [2].
- Habitat/perch: conifer and mixed forest (breeding), in winter low shrubs, riparian willows, oak, gardens. Perches 1-15 m, usually in the outer foliage of shrubs and small trees; nest is a hanging cup of moss, lichen, spider silk, down, suspended from a conifer branch (typically 3-30 m up, estimate).
- Foraging: gleans tiny insects, spiders and sap from twigs and leaves in rapid hops; frequent hover-gleaning beside a leaf or branch tip; sometimes flycatches in the air [2]. Also berries and sap [2].
- Locomotion on ground: rarely descends; hops if so.
- Flight: bursts of very rapid wingbeats; short, swift, jerky and erratic flits [2]. Wingbeat ~25-30 Hz (estimate for a 6 g bird), cruising speed ~6-9 m/s (estimate), distances usually under 10 m between twigs; shows frequent wing flicks, nervous half-opens the wings every 1-2 s while perched [2]. Migrates at night.
- Social: solitary or pairs on territory; in winter joins mixed flocks with chickadees, bushtits, Golden-crowned Kinglets, Brown Creepers, nuthatches, warblers (estimate for Oregon; Wikipedia gives no flock data [2]). Foraging flock of 1-3 kinglets within a larger mixed flock.
- Response to people: tame; often ignores people within 1-3 m; flush distance ~1-4 m (estimate); flies up into the next shrub. Mobs intruders including cats, squirrels and humans at the nest and does a "broken-wing" display to lure predators [2].
- Vocal: loud complex song of high thin notes, low trills and a repeated three-part phrase; males only produce the third part [2]. Call a dry "je-dit" rattle. Sings from the mid-canopy.
- Interactions: crown raised when agitated or in display [2]; predators include Sharp-shinned Hawk, small falcons, jays, shrikes; largest clutch of any North American passerine of this size (up to 12 eggs) [2].

## Vintage Story mapping (proposal)
- Climate: temperate to cool; temperature -5 to 18 deg C (winter) / breeding in cool montane areas; rainfall 0.4-0.9; forest density 0.3-0.9 (conifer preferred); altitude mid (breeding), low (winter).
- Season: winter (Oct-Apr) in lowlands; spring/summer only in montane conifer zones; peaks at migration (Apr, Sep-Oct).
- Group size 1-2 (inside mixed flocks); rarity vs robin 1.0: about 0.5 in lowlands in winter.
- Behaviour set: hover-glean, jittery flit between shrub tips, constant wing flick, mixed-flock follow; animations: perch idle, wing flick, hover (rapid flap), hop, crown-raise (optional).

## Sounds
- AmbientsBird: `ambientsbird:sounds/corthyliocalendula.ogg` and `ambientsbird:sounds/corthyliocalendula2.ogg` (existing, song).
- Further openly licensed recordings were not catalogued (AmbientsBird already covers this species).

## Reference photos
All in `docs/refs/ruby-crowned-kinglet/`; refs.json has full attribution.

| file | view | form | source | licence |
|---|---|---|---|---|
| side-adult-01.jpg | side, eye ring, wingbars (best measuring photo) | adult (no crown shown) | Commons 202326917 | CC BY-SA 4.0 |
| side-adult-02.jpg | side, perched | adult | Commons 155174568 | CC BY-SA 4.0 |
| side-adult-03.jpg | side, plump | adult | Commons 158977054 | CC BY 4.0 |
| side-adult-04.jpg | side | adult | Commons 177827796 | CC BY-SA 4.0 |
| head-detail-male-01.jpg | head, red crown visible | male | Commons 130166961 | CC BY 2.0 |
| head-detail-male-02.jpg | head/body, Oregon | male | iNat 601179147 (Oregon) | CC BY |
| front-adult-01.jpg | front | adult | Commons 116917231 | CC BY-SA 4.0 |
| back-adult-01.jpg | back and tail (dorsal pattern) | adult | Commons 116917232 | CC BY-SA 4.0 |
- No flight photographs were obtained (candidates show no in-flight kinglet). Gap.

## Sources
1. https://myodfw.com/wildlife-viewing/species/ruby-crowned-kinglet (via search summary)
2. https://en.wikipedia.org/wiki/Ruby-crowned_kinglet
3. Cornell All About Birds pages returned HTTP 403 and were not read; wingbeat and flock values are estimates.
