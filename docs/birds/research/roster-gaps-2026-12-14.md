# Bird roster gaps (47 species), 2026-12-14

Goal: every major West Coast habitat has its common, conspicuous birds. Grades (VC/C/U) are the same synthesis as
oregon-roster.md, not live eBird numbers. Sources: docs/birds/README.md, oregon-roster.md, docs/CONTENT-WA-CA.md, docs/research/wa-ca/fauna.md.

## Rigs that exist (tools/birds/modelgen/rigs, 16)

passerine (16 species; base plan the others extend), corvid (6), woodpecker (2), hummingbird (1), raptor (red-tail, bald eagle),
vulture (1), owl (2), duck (mallard, Canada goose), heron (1), gull (3), pelican (1), swallow (2), dove (2), quail (4, incl. turkey),
roadrunner (1), kestrel (1). Not existing: shorebird, cormorant/alcid, grebe/loon, kingfisher, crane, tern, swift/nighthawk, grouse (use quail), rail/coot.

## Setting filter (100 years after people)

Dropped: house sparrow, rock pigeon (human-bound). Kept as persisting invasives: starling, collared-dove, wild turkey (in), ring-necked pheasant and chukar (feral
populations persist, Tier 3). Mute swan skipped. Cliff/barn swallows already in (they nest on cliffs/ruins). Urban-ruins birds are the generalists
(crow, raven, starling, finch, robin, mockingbird, black phoebe, no pigeons).

## Habitat coverage

| Habitat | Covered by (of 47) | Gaps |
|---|---|---|
| Outer coast, rocky shore | western gull, glaucous-winged gull, brown pelican, common raven, bald eagle | cormorants, oystercatcher, murre, guillemot, shorebirds (sanderling, turnstone, whimbrel), Heermann's gull, terns. Weakest habitat |
| Estuary and marsh | great blue heron, mallard, Canada goose, red-winged blackbird, gulls, bald eagle | egrets, shorebirds (avocet, stilt, dowitcher, yellowlegs), wintering ducks and geese, coot, grebes, tricolored blackbird, marsh wren, harrier |
| Rivers and streams | great blue heron, mallard, bald eagle, barn swallow | kingfisher, dipper, osprey, spotted sandpiper, wood duck, mergansers |
| Lakes and reservoirs | mallard, Canada goose, California gull, great blue heron | grebes, loon, coot, cormorant, white pelican, bufflehead and diving ducks, swans, osprey |
| Westside conifer forest | Steller's jay, chestnut-backed chickadee, varied thrush, Swainson's thrush, kinglet, junco, saw-whet, flicker, GHO, red-tail | pileated woodpecker, Pacific wren, red-breasted nuthatch, golden-crowned kinglet, barred owl, grouse, pine siskin, brown creeper, Wilson's/orange-crowned warbler |
| Oak woodland, savanna | scrub-jay, yellow-billed magpie, acorn woodpecker, quail, bushtit, towhees, turkey, mourning dove | oak titmouse, western bluebird, black-headed grosbeak, Bewick's wren, lesser goldfinch, band-tailed pigeon, white-tailed kite |
| Chaparral, coastal sage | California quail, towhee, scrub-jay, Anna's, roadrunner, bushtit | wrentit, California thrasher, mockingbird, black-throated sparrow, Allen's hummingbird |
| Valley grassland, farmland | meadowlark, Brewer's, red-wing, starling, kestrel, red-tail, collared-dove, crow | white-crowned and golden-crowned sparrow (winter flocks), killdeer, white-tailed kite, northern harrier, barn owl, burrowing owl, tricolored blackbird, goldfinch, geese and swans (winter), ring-necked pheasant, horned lark |
| Sagebrush steppe, Palouse | meadowlark, raven, red-tail, kestrel, vulture, magpie only in CA | black-billed magpie, horned lark, sage thrasher, sage sparrow, loggerhead shrike, mountain bluebird, sage-grouse, chukar, ferruginous/Swainson's hawk, long-billed curlew |
| Juniper, pinyon | scrub-jay (CA only), raven, junco | pinyon jay, juniper titmouse, bushtit (in), Woodhouse's scrub-jay, mountain bluebird, Say's phoebe |
| East-side ponderosa | flicker, junco, Steller's jay, mountain quail (CA), red-tail, GHO | Clark's nutcracker, mountain chickadee, red-breasted nuthatch, white-breasted nuthatch, western tanager, pygmy nuthatch, Lewis's woodpecker, pine siskin |
| Subalpine, alpine | Canada jay, raven, junco | Clark's nutcracker, mountain chickadee, gray-crowned rosy-finch, white-tailed ptarmigan (WA, rare), American pipit |
| Mojave, Sonoran | Gambel's quail, roadrunner, raven, turkey vulture, red-tail, house finch | cactus wren, phainopepla, black-throated sparrow, verdin, Costa's hummingbird, loggerhead shrike, burrowing owl |
| Urban ruins | crow, raven, starling, house finch, robin, collared-dove, mourning dove, Brewer's, gulls | mockingbird, black phoebe, Say's phoebe, Vaux's swift, white-crowned sparrow, American goldfinch, barn owl |

Cross-cutting: the biggest gap is the whole shoreline guild (shorebirds, cormorants, grebes, kingfisher, egrets). Second is winter flocks
(sparrows, waterfowl, geese). Third is the "mid-sized songbirds" a player sees daily (waxwing, bluebird, goldfinch, nuthatch, mockingbird, phoebe).

## Ranked candidates (36)

Rig column: "skin" = re-skin of an existing rig (no new generator). Season: R resident, S summer, W winter. States: O Oregon, W Washington, C California.

| # | Species | Code | Habitat | States | Season | Why it matters | Rig |
|---|---|---|---|---|---|---|---|
| 1 | Killdeer | killdeer | fields, shores, gravel, ruins lots | OWC | R | VC, loud "kill-deer", feigns injury, seen in every open habitat | new rig shorebird: long-legged upright plover, short bill, two breast bands, runs and stops |
| 2 | White-crowned Sparrow | white-crowned-sparrow | brush, edges, fields, urban | OWC | R/W | VC, winter flocks everywhere, striking head, familiar song | skin passerine |
| 3 | Osprey | osprey | rivers, lakes, coast | OWC | S (R in S CA) | C, dives for fish, stick nests on snags and poles, whistled call | skin raptor (white head and underparts, dark eye stripe, crooked wings; fish-dive pose) |
| 4 | Belted Kingfisher | belted-kingfisher | rivers, lakes, estuaries | OWC | R | C, rattle call, hovers and dives, shaggy crest | new rig kingfisher: big crested head, long heavy bill, tiny feet, short tail (passerine variant) |
| 5 | Double-crested Cormorant | double-crested-cormorant | lakes, rivers, coast | OWC | R | C, wing-drying posture on snags and rocks, swims low | new rig cormorant: long neck, hooked bill, low-swimming, upright perch with spread wings |
| 6 | Cedar Waxwing | cedar-waxwing | fruit trees, riparian | OWC | R/S | C, tight flocks, crest, yellow tail tip, high thin trill | skin passerine (crest part) |
| 7 | Western Bluebird | western-bluebird | oak savanna, farms, east-side pine | OWC | R | C, vivid blue and rust, perches on posts and wires | skin passerine (robin proportions) |
| 8 | Northern Pintail | northern-pintail | marsh, valley wetlands, lakes | OWC | W (R east) | VC winter in the Valleys, huge flocks, elegant long neck and tail | skin duck |
| 9 | Black-billed Magpie | black-billed-magpie | steppe, ranches, juniper, valleys | OW, NE CA | R | C east of the Cascades, long tail, bold, yellow-billed magpie covers only central CA | skin corvid |
| 10 | Pileated Woodpecker | pileated-woodpecker | old conifer, bottomland forest | OWC | R | U-C but iconic, huge, red crest, drumming and wacka call | skin woodpecker (large; also crow-sized body scale) |
| 11 | American Goldfinch | american-goldfinch | weedy fields, riparian, gardens | OWC | R/S | C, bright yellow, bouncing flight with call, thistle feeder | skin passerine |
| 12 | Sandhill Crane | sandhill-crane | Valley, Klamath, Columbia Basin, Ridgefield | OWC | W (S breed, E OR) | VC where present, Pacific Flyway spectacle, bugling flocks | skin heron (shorter bill, gray, red crown; flight with neck out) |
| 13 | Golden-crowned Sparrow | golden-crowned-sparrow | brush, gardens | OWC | W | C, winter flocks, "oh dear me" whistle | skin passerine |
| 14 | Western Tanager | western-tanager | open conifer, east-side pine | OWC | S | C, spectacular colour, instant recognition | skin passerine |
| 15 | Great Egret | great-egret | marsh, estuary, valley fields | OWC | R (W north) | C, all-white, striking in wetlands | skin heron (white, yellow bill) |
| 16 | Barn Owl | barn-owl | farmland, grassland, ruins | OWC | R | C, white heart face, screech at night, roosts in buildings (ruins) | skin owl (no ear tufts) |
| 17 | Pied-billed Grebe | pied-billed-grebe | ponds, marshes, lakes | OWC | R | C, floats low, sinks, loud cow-cow call | new rig grebe-loon: low-floating, lobed feet, pointed (grebe) or heavy (loon) bill, dives |
| 18 | Western/Clark's Grebe | western-grebe | big lakes, bays | OWC | R/W | C, courtship rushing, red-eye elegance | grebe-loon rig |
| 19 | Common Loon | common-loon | lakes (S), coast (W) | OW, N CA | S/W | U, voice is iconic, checkered back | grebe-loon rig |
| 20 | Northern Mockingbird | northern-mockingbird | scrub, urban ruins, desert edge | C, S OR | R | VC in SoCal, mimic, perches high, white wing flash | skin passerine |
| 21 | Black Phoebe | black-phoebe | streams, ponds, ruins, roofs | OC, SW W | R | C, tail pumping, hawks from low perches | skin passerine |
| 22 | American Dipper | american-dipper | fast streams | OWC | R | U, walks underwater, bobs; stream showpiece | skin passerine (plump, short tail; needs wade/dive anim) |
| 23 | Rufous Hummingbird | rufous-hummingbird | meadows, flowers, gardens | OWC | S | C, aggressive, orange | skin hummingbird |
| 24 | Clark's Nutcracker | clarks-nutcracker | subalpine, whitebark pine | OWC | R | U-C, Crater Lake and Sierra icon, raspy kra | skin corvid |
| 25 | Wood Duck | wood-duck | wooded streams, ponds | OWC | R | U-C, most colourful duck | skin duck (crest) |
| 26 | American Wigeon / Green-winged Teal | american-wigeon | wetlands, flooded fields | OWC | W | VC winter, flocks | skin duck (two small variants) |
| 27 | Snow Goose / Ross's Goose | snow-goose | Skagit, Klamath, Central Valley | OWC | W | VC winter, 10,000-bird flocks, Pacific Flyway spectacle | skin duck/goose (Canada goose body) |
| 28 | Heermann's Gull / Caspian Tern | heermanns-gull | coast, bays | C, S OR | S/R | C in CA, red bill, dark body | skin gull (tern: new skin, same rig) |
| 29 | Black Oystercatcher | black-oystercatcher | rocky shore | OWC | R | C on rocks, red bill, shrill piping | shorebird rig |
| 30 | Common Murre / Pigeon Guillemot | common-murre | sea stacks, nearshore | OWC | R (breed summer) | VC at colonies, penguin-like cliff rows | cormorant rig (upright pose) |
| 31 | Avocet / Black-necked Stilt | american-avocet | valley wetlands, salt ponds | OWC | R/S | C, upswept bill, long pink legs | shorebird rig |
| 32 | Sanderling / Western Sandpiper / Marbled Godwit | sanderling | beaches, mudflats | OWC | W | VC winter, running with waves | shorebird rig |
| 33 | Northern Harrier | northern-harrier | marsh, grassland | OWC | R | C, low quartering flight, white rump | skin raptor (long wings and tail; soar) |
| 34 | Red-breasted Nuthatch / Pacific Wren | red-breasted-nuthatch | conifer forest | OWC | R | C, but small and shy; forest sound bed | skin passerine (nuthatch can use woodpecker climbing) |
| 35 | CA oak, chaparral and desert passerines: Oak Titmouse, Wrentit, California Thrasher, Cactus Wren, Phainopepla | oak-titmouse | oak, chaparral, desert | C | R | C locally, wrentit call is the point | skin passerine (5 re-skins) |
| 36 | Game birds: Ring-necked Pheasant, Chukar, Sooty Grouse, Sage-Grouse | ring-necked-pheasant | farmland, steppe, mountain forest | OWC | R | U-C, game birds (pheasant, chukar persist feral) | skin quail |

Also considered, Tier 3 only: Horned Lark, Mountain Bluebird, Sage Thrasher, Mountain Chickadee, Pine Siskin, Bewick's Wren, Violet-green and Tree Swallow
(swallow rig), Vaux's Swift and Common Nighthawk (swallow rig), California Condor (vulture), White-tailed Kite and falcons (kestrel/raptor), burrowing owl,
American Coot (duck rig), tricolored blackbird, Brewer's-like blackbirds, Yellow-rumped Warbler, black-headed grosbeak, Bullock's Oriole, Say's Phoebe.

## New rigs, grouped (4 serve 16+ species)

| New rig | Species it unlocks | Body plan |
|---|---|---|
| shorebird | killdeer, oystercatcher, avocet, stilt, sanderling, sandpipers, godwit, yellowlegs, curlew | Upright round-bodied wader: long thin legs, small head, straight/upcurved/long bill by species (set by bill params), runs then stops; wing stripe in flight |
| cormorant (diver) | double-crested, Brandt's and pelagic cormorant, common murre, guillemot, rhinoceros auklet, puffin | Long low body, long neck with hook bill (cormorant), or short upright torpedo with stubby bill (alcid); swims low, perches on rocks with wings out |
| grebe-loon | pied-billed, western, Clark's and eared grebe, common loon, coot (as skin variant) | Floating body riding low, short tail, lobed feet far back, dagger or stout bill; dives |
| kingfisher | belted kingfisher (only one species; cheap, passerine variant) | Big head and shaggy crest, heavy bill, short legs and tail; hover, plunge dive |

Existing rigs absorb the rest: heron serves crane and egrets, duck serves waterfowl and swans, raptor/kestrel serve osprey, harrier, kite, falcons.
Swallow rig serves swifts and nighthawks; quail rig serves pheasant, chukar, grouse.

## Priority tiers

**Tier 1 (12): cheap re-skins plus 3 new rigs, biggest visible gaps**

| Rank | Species | Rig | Gap closed |
|---|---|---|---|
| 1 | Killdeer | new shorebird | open ground everywhere; unlocks 8+ shorebirds |
| 2 | White-crowned Sparrow | skin passerine | winter flocks in brush, valleys, urban |
| 3 | Osprey | skin raptor | rivers, lakes, coast; nests on snags |
| 4 | Belted Kingfisher | new kingfisher | rivers and lakes; rattle call |
| 5 | Double-crested Cormorant | new cormorant | lakes, coast, rivers; unlocks alcids |
| 6 | Cedar Waxwing | skin passerine | fruit-tree flocks |
| 7 | Western Bluebird | skin passerine | oak, farms, ponderosa |
| 8 | Northern Pintail | skin duck | winter wetlands; unlocks wigeon, teal, wood duck |
| 9 | Black-billed Magpie | skin corvid | whole steppe and Palouse (only the raven there now) |
| 10 | Pileated Woodpecker | skin woodpecker | old forest icon |
| 11 | American Goldfinch | skin passerine | weedy fields and ruins |
| 12 | Sandhill Crane | skin heron | Flyway spectacle, Valley and Klamath |

Alternates if one is dropped: Golden-crowned Sparrow (cheaper than goldfinch to add beside #2).

**Tier 2 (13-27, finish habitats, plus the grebe-loon rig):** golden-crowned sparrow, western tanager, great egret, barn owl, pied-billed and western grebe,
common loon, mockingbird, black phoebe, dipper, rufous hummingbird, Clark's nutcracker, wood duck, wigeon/teal, snow goose.

**Tier 3 (28-36 and the also-considered list):** Heermann's gull and tern, oystercatcher, murre and guillemot, avocet and stilt, sanderling and godwit, harrier,
nuthatch and wren, CA chaparral and desert passerines (titmouse, wrentit, thrasher, cactus wren, phainopepla), game birds, condor, kite, falcons, swifts and nighthawk.

## Effort note

Tier 1 needs 3 new generators (shorebird, cormorant, kingfisher); the other nine are parameter and texture data like the existing 13 WA/CA re-skins.
Each species also needs a voice (docs/birds/SOUNDS.md; CC-licensed recordings), a habitat block in data/birds, a research profile, and a Wingspan entry.
