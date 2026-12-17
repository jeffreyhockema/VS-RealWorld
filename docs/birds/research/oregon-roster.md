# Oregon bird roster and wave plan

Candidate species for the Vintage Story bird mod, ranked for implementation order. Written 2026-12-03.

## How to read this

**Regions:** C = Coast, WV = Willamette Valley, Cas = Cascades, KS = Klamath-Siskiyou, E = Eastern Oregon / high desert, BM = Blue Mountains.

**Status codes (by region):** R = year-round resident, S = summer breeder (spring to autumn), W = winter visitor, M = migrant only, r = rare/local. "-" means absent or very rare there.

**Abundance grade** (Oregon-wide, in the right habitat and season): VC = very common (seen on most outings, eBird frequency roughly above 40 percent of checklists in season), C = common (roughly 15-40 percent), U = uncommon (roughly 5-15 percent), Rare (below 5 percent). These grades are the author's synthesis of eBird bar charts and range maps, the Oregon Breeding Bird Atlas and ODFW species notes. They are not pulled from live eBird numbers. Before a species gets a profile in `docs/research/species/`, replace the grade with the actual eBird frequency for the relevant counties and cite it in the profile. Region-by-season status was written from general knowledge of Oregon ornithology and should be spot-checked the same way.

**Visibility** (how recognisable to a player): H = high (conspicuous, large, vocal or iconic), M = medium, L = low (small, secretive, or easily missed).

**AmbientsBird recording:** Y = recording of this exact species in the supplied list. S = stand-in only (closest relative, flagged). V = probably in the Europe-heavy list because it is Holarctic or widespread, but not in the supplied list, so verify against the mod's `credits.txt` / sound folder. N = no recording. Sources for the mod: https://mods.vintagestory.at/ambientsbird (author Cicaskokusz, 87 species, VS 1.22.3-1.22.5, licence not stated), repo https://github.com/Aronnemmondommeg/AmbientsBird.

## Sources

- Oregon Breeding Bird Atlas update: https://oregonbirding.org/obba-update/ (the atlas records range, not relative abundance)
- eBird Oregon bar charts and species pages (frequency): https://ebird.org/region/US-OR
- Birds of Oregon list (Wikipedia, status overview): https://en.wikipedia.org/wiki/List_of_birds_of_Oregon
- ODFW wildlife viewing species notes: https://myodfw.com/wildlife-viewing/species (for example thrushes https://myodfw.com/taxonomy/term/1419, blackbirds https://myodfw.com/index.php/taxonomy/term/1489, sparrows and grosbeaks https://myodfw.com/index.php/taxonomy/term/1461)
- Cornell Lab All About Birds (identification, habitat, size): https://www.allaboutbirds.org/
- Oregon Birding Association checklists and regional guides: https://oregonbirding.org/
- Birdzilla common-Oregon-birds list (consumer source, method unverified, used only as a cross-check): https://www.birdzilla.com/?p=784
- AmbientsBird species list: https://mods.vintagestory.at/ambientsbird
- Reference photo set already in the project: `docs/refs/` (american-robin, annas-hummingbird, black-capped-chickadee, dark-eyed-junco, great-blue-heron, great-horned-owl, mallard, northern-flicker, northern-saw-whet-owl, red-tailed-hawk, turkey-vulture, varied-thrush, western-meadowlark). Wave 1 below is biased toward species that already have references.

## 1. Master roster (requested species)

Columns: Archetype, Oregon status by region, Abundance, Habitat, Visibility, Sound, Why include.

### Small passerines

| Species (scientific), family | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Song Sparrow (*Melospiza melodia*), Passerellidae | small-passerine | R / R / R / R / r(R near water) / R | VC | brush, riparian, edges, gardens | M | N | Ubiquitous low-brush bird; defines "ground-and-shrub forager" AI |
| Dark-eyed Junco, "Oregon" form (*Junco hyemalis*), Passerellidae | small-passerine | R / R / R / R / W-S / R | VC | conifer forest edges, yards, winter flocks | H | N (Zonotrichia albicollis is not a stand-in) | Classic flocking ground forager, white outer tail flashes; winter feeder bird |
| Spotted Towhee (*Pipilo maculatus*), Passerellidae | small-passerine | R / R / R / R / S-r / R | VC | dense shrub, thickets | M | N | Double-scratch foraging behaviour, loud, unmistakable |
| White-crowned Sparrow (*Zonotrichia leucophrys*), Passerellidae | small-passerine | R(pugetensis) / R-W / S-W / S-W / S-M / S | VC | brush, edges, fields | M | N | Winter flocks everywhere; striking head pattern |
| Golden-crowned Sparrow (*Zonotrichia atricapilla*), Passerellidae | small-passerine | W / W / W-M / W / M / M | C | brush, gardens, winter flocks | M | N | Winter-only; good for season variety |
| House Finch (*Haemorhous mexicanus*), Fringillidae | small-passerine | R / R / r / R / R / R | VC | towns, farms, feeders | H | N | Flocks at feeders; red male vs streaky female dimorphism |
| Purple Finch (*Haemorhous purpureus*), Fringillidae | small-passerine | R / R / R / R / r / r | C | conifer-mixed forest, feeders | M | N | Forest counterpart to House Finch |
| American Goldfinch (*Spinus tristis*), Fringillidae | small-passerine | R / R / S / S / S / S | C | weedy fields, riparian, thistle | H | N | Bright, undulating flight, seed-head feeding |
| Pine Siskin (*Spinus pinus*), Fringillidae | small-passerine | R / R / R / R / W-S / R | C (irruptive) | conifers, feeders | M | N | Erratic irruptive flocks; good "flock" behaviour test |
| Red Crossbill (*Loxia curvirostra*), Fringillidae | small-passerine | R / r / R / R / r / R | U | cone-bearing conifers | M | Y (Loxia curvirostra) | Has exact recording; cone-prying behaviour |
| Black-capped Chickadee (*Poecile atricapillus*), Paridae | small-passerine | R / R / r / - / - / r | VC (WV, N Coast) | deciduous woods, yards | H | N (Poecile hudsonicus is Boreal, not a stand-in) | Iconic, curious, hangs upside down; in reference set |
| Chestnut-backed Chickadee (*Poecile rufescens*), Paridae | small-passerine | R / R / R / r / - / - | VC (W of Cascades) | conifer forest, gardens | H | N | The dominant chickadee of the wet side |
| Mountain Chickadee (*Poecile gambeli*), Paridae | small-passerine | - / - / R / R / R(mtn) / R | C | montane conifer | M | N | Eastside/high-elevation replacement for the above |
| Bushtit (*Psaltriparus minimus*), Aegithalidae | small-passerine | R / R / r / R / R / R | C | oak, brush, gardens; flocks of 10-40 | M | N | Tiny flocking contact-calling birds; hanging nests |
| Red-breasted Nuthatch (*Sitta canadensis*), Sittidae | small-passerine | R / R / R / R / R / R | C | conifer forest, feeders | M | N | Head-first trunk climber; adds tree-surface locomotion |
| Ruby-crowned Kinglet (*Corthylio calendula*), Regulidae | small-passerine | W / W / S / W-S / M / S | C | conifer and brush (winter lowlands, summer montane) | L | Y (Corthylio calendula) | Exact recording; tiny hover-gleaner |
| Golden-crowned Kinglet (*Regulus satrapa*), Regulidae | small-passerine | R / R / R / R / W / R | C | conifer canopy | L | N | Very common but hard to see; ambient flocks in mixed-species parties |
| Pacific Wren (*Troglodytes pacificus*), Troglodytidae | small-passerine | R / R / R / R / - / r | C | dark moist forest floor, root tangles | L | S (Troglodytes troglodytes, close relative; formerly lumped) | Iconic Cascadia sound; skulking mouse-like ground behaviour |
| House Wren (*Troglodytes aedon*), Troglodytidae | small-passerine | S / S / S / S / S / S | C | open woods, edges, nest boxes | M | Y (Troglodytes aedon) | Exact recording; nest-box tenant |
| Bewick's Wren (*Thryomanes bewickii*) (extra) | small-passerine | R / R / r / R / r / r | C | brush, oak | M | N | Optional, wave 3 |
| Yellow-rumped Warbler (*Setophaga coronata*) (extra) | small-passerine | W / W / S / W-S / M / S | VC | conifer, brush | M | N | Abundant migrant; first warbler |
| House Sparrow (*Passer domesticus*) (extra) | small-passerine | R (towns) / R / - / R / R / R | C | towns, farms | H | V (European list likely) | Introduced; overlaps The Critters Pack house sparrow (see landscape doc) |

### Medium passerines

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| American Robin (*Turdus migratorius*), Turdidae | medium-passerine | R / R / S-R / R / S / S | VC | lawns, forest edge, orchards | H | N | Most recognisable bird; ODFW calls it the largest, most abundant, most widespread thrush in Oregon (https://myodfw.com/taxonomy/term/1419) |
| Varied Thrush (*Ixoreus naevius*), Turdidae | medium-passerine | R(W) / W / R / W / r / r | C (W of Cascades) | dark conifer forest; lowland winter yards | M | Y (Ixoreus naevius) | Exact recording; Pacific NW signature species |
| Swainson's Thrush (*Catharus ustulatus*), Turdidae | medium-passerine | S / S / S / S / r / S | C | riparian and conifer understory | L | Y (Catharus ustulatus) | Exact recording; the "summer evening song" bird |
| Hermit Thrush (*Catharus guttatus*), Turdidae | medium-passerine | S-W / W / S / S / M / S | U-C | montane forest, winter brush | L | Y (Catharus guttatus) | Exact recording |
| Western Bluebird (*Sialia mexicana*), Turdidae | medium-passerine | R / R / S / R / S / S | C | oak savanna, farms, nest boxes | H | N | Bright, nest-box bird, perches on wires/posts |
| Mountain Bluebird (*Sialia currucoides*) (extra) | medium-passerine | - / - / S / S / S / S | C | open sagebrush, meadows | H | N | Eastside counterpart; wave 3 |
| Cedar Waxwing (*Bombycilla cedrorum*), Bombycillidae | medium-passerine | R-S / R / S / R / S-M / S | C | fruiting trees, riparian | H | S-weak (Bombycilla garrulus is Bohemian; similar trill, not identical) | Flocking fruit-eater; sleek crest; The Critters Pack has a waxwing (overlap) |
| Western Tanager (*Piranga ludoviciana*), Cardinalidae | medium-passerine | S / S / S / S / S-M / S | C | open conifer forest | H | N | Spectacular colours, summer only, very recognisable |
| Black-headed Grosbeak (*Pheucticus melanocephalus*), Cardinalidae | medium-passerine | S / S / S / S / S-r / S | C | oak, riparian, deciduous | H | N (Cardinalis cardinalis is a different species) | Loud rich song, feeder visitor |
| Red-winged Blackbird (*Agelaius phoeniceus*), Icteridae | medium-passerine | R / R / S / R / S / S | VC | cattail marshes, ditches, fields | H | Y (Agelaius phoeniceus) | Exact recording; marsh signature |
| Brewer's Blackbird (*Euphagus cyanocephalus*), Icteridae | medium-passerine | R / R / S / R / S / S | VC | parking lots, farms, open ground | H | N | Everywhere humans are; iridescent males |
| Western Meadowlark (*Sturnella neglecta*), Icteridae | medium-passerine | R / R / S / R / S / S | C | grasslands, fence posts | H | N (Sturnella magna is NOT a stand-in; very different song) | Oregon state bird; in reference set |
| Bullock's Oriole (*Icterus bullockii*) (extra) | medium-passerine | S / S / - / S / S / S | U-C | riparian cottonwoods | H | N | Showy summer visitor; wave 3 |
| European Starling (*Sturnus vulgaris*), Sturnidae | medium-passerine | R / R / r / R / R / R | VC | towns, farms, murmurations | H | V (Europe-heavy list) | Introduced; murmuration flocking showcase; native in Europe for later |
| American Dipper (*Cinclus mexicanus*), Cinclidae | medium-passerine | R / R / R / R / r / R | U | fast streams | M | N | Walks underwater; requires stream behaviour, a unique showpiece |

### Aerial insectivores

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Barn Swallow (*Hirundo rustica*), Hirundinidae | aerial-insectivore | S / S / S / S / S / S | VC | farms, bridges, open water | H | V (European species, likely) | Iconic; nests on buildings (player structures); also native in Europe |
| Violet-green Swallow (*Tachycineta thalassina*), Hirundinidae | aerial-insectivore | S / S / S / S / S / S | C | forest edges, cliffs, nest boxes | M | N | Common cavity nester; colony behaviour |
| Tree Swallow (*Tachycineta bicolor*) (extra) | aerial-insectivore | S / S / S / S / S / S | C | wetlands, nest boxes | M | N | Nest-box staple; wave 3 |
| Vaux's Swift (*Chaetura vauxi*) (extra) | aerial-insectivore | S / S / S / S / M / S | C | forest, chimney roosts | L | N | Wave 3 |

### Corvids

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Steller's Jay (*Cyanocitta stelleri*), Corvidae | corvid | R / R / R / R / r / R | VC | conifer forest, campsites, feeders | H | N | Visual icon of Pacific NW forest; bold with humans |
| California Scrub-Jay (*Aphelocoma californica*), Corvidae | corvid | R / R / r / R / r(SE lowlands) / - | C | oak woodland, suburbs | H | N | Caching behaviour; replaces Steller's in drier lowlands |
| Canada Jay (*Perisoreus canadensis*), Corvidae | corvid | - / - / R / R(high) / r / R | U | subalpine conifer | M | Y (Perisoreus canadensis) | Exact recording; "camp robber" |
| Clark's Nutcracker (*Nucifraga columbiana*), Corvidae | corvid | - / - / R(high) / R(high) / r / R(high) | U-C locally | whitebark pine, subalpine | M | N | High-elevation seed caching; Crater Lake icon |
| Black-billed Magpie (*Pica hudsonica*) (extra) | corvid | - / - / r / r / R / R | C (E) | sagebrush, ranches | H | V (Pica pica in Europe list likely; not same species) | Eastside corvid; Europe expansion link |
| American Crow (*Corvus brachyrhynchos*), Corvidae | corvid | R / R / R / R / R / R | VC | everywhere | H | N (Eurasian corvid recordings are not stand-ins) | Most common large bird; Critters Pack and Crow Bros overlap |
| Common Raven (*Corvus corax*), Corvidae | corvid | R / R / R / R / R / R | VC | everywhere, especially wild terrain | H | V (Holarctic, likely in list) | Huge presence in lore; ambient soaring play behaviour |

### Woodpeckers

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Northern Flicker (*Colaptes auratus*), Picidae | woodpecker | R / R / R / R / R / R | VC | open woods, lawns (ground-feeds on ants) | H | N | "Red-shafted" form; ground foraging unusual for a woodpecker; in reference set |
| Downy Woodpecker (*Dryobates pubescens*), Picidae | woodpecker | R / R / R / r / r / R | C | deciduous, suburbs, feeders | M | N | Small, suet feeders |
| Hairy Woodpecker (*Dryobates villosus*), Picidae | woodpecker | R / R / R / R / R / R | C | forests | M | N | Larger lookalike |
| Pileated Woodpecker (*Dryocopus pileatus*), Picidae | woodpecker | R / R / R / R / - / R | U | old conifer forest | H | N | Largest; huge visual payoff, logs-chewing behaviour |
| Acorn Woodpecker (*Melanerpes formicivorus*), Picidae | woodpecker | - / R(S) / - / R / - / - | C (local) | oak woodland | H | N | Granary trees; social behaviour; fits oak biomes |
| Red-breasted Sapsucker (*Sphyrapicus ruber*), Picidae | woodpecker | R / R / R / R / - / r | C | forests, sap wells | M | N | Sap wells; links to tree mechanics |
| American Three-toed Woodpecker (*Picoides dorsalis*) (extra) | woodpecker | - / - / R(high) / r / - / R | Rare | burnt/subalpine conifer | L | S (Picoides tridactylus, Eurasian three-toed) | Only if we want a use for the AmbientsBird stand-in |

### Hummingbirds

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Anna's Hummingbird (*Calypte anna*), Trochilidae | hummingbird | R / R / - / R / r / - | C | gardens, flowers, feeders | H | N | Year-round; feeder visitor; in reference set; hover physics |
| Rufous Hummingbird (*Selasphorus rufus*), Trochilidae | hummingbird | S / S / S / S / M / S | C (spring-summer) | meadows, flowers | H | N | Migratory, aggressive territorial behaviour |

### Doves and pigeons

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Mourning Dove (*Zenaida macroura*), Columbidae | dove | R / R / S / R / S / S | VC | open country, wires, feeders | H | N | Gentle ground feeder, wing-whistle takeoff |
| Band-tailed Pigeon (*Patagioenas fasciata*), Columbidae | dove | S-R / R / S / R / - / - | C | conifer and oak, mineral springs | M | N | Native big pigeon; flocks to mineral springs |
| Eurasian Collared-Dove (*Streptopelia decaocto*), Columbidae | dove | R / R / - / R / R / R | C | towns | M | V (European species, likely) | Introduced; also in Europe expansion |
| Rock Pigeon (*Columba livia*) (extra) | dove | R / R / - / R / R / R | C | towns, bridges | H | V | Optional; city ambience |

### Gamebirds

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| California Quail (*Callipepla californica*), Odontophoridae | gamebird | R / R / - / R / R / R | C | brush, edges, suburban | H | N | Covey behaviour, plume topknot |
| Ruffed Grouse (*Bonasa umbellus*), Phasianidae | gamebird | R / R / R / R(r) / - / R | U | young deciduous forest | M | N | Drumming display, huntable |
| Sooty Grouse (*Dendragapus fuliginosus*), Phasianidae | gamebird | R / R / R / R / - / - | U | conifer forest, ridges | M | N | Deep hooting, huntable |
| Wild Turkey (*Meleagris gallopavo*), Phasianidae | gamebird | r / R / R / R / R / R | C | oak woodland, farms | H | N | Introduced; overlaps More Animals turkey |
| Ring-necked Pheasant (*Phasianus colchicus*) (extra) | gamebird | r / R / - / r / R / R | U | farmland | H | N | Introduced; overlaps More Animals |
| Greater Sage-Grouse (*Centrocercus urophasianus*) (extra) | gamebird | - / - / - / - / R / r | U (declining) | sagebrush steppe | M | N | Lek display, iconic high-desert species; later wave |
| Chukar (*Alectoris chukar*) (extra) | gamebird | - / - / - / - / R / R | U | rocky canyons | L | N | Wave 3 |

### Raptors (soaring and falcons)

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Red-tailed Hawk (*Buteo jamaicensis*), Accipitridae | raptor-soaring | R / R / R / R / R / R | C | open country, roadsides | H | N | Most common hawk; also a vanilla-asset shape (see landscape doc); in reference set |
| Cooper's Hawk (*Astur cooperii*), Accipitridae | raptor-soaring (accipiter; short wings, ambush) | R / R / R / R / S / R | U | woods, feeders | M | N | Predator of songbirds at feeders |
| American Kestrel (*Falco sparverius*), Falconidae | raptor-falcon | R / R / S / R / R / S | C | fields, wires | H | N | Small falcon, hovering hunt |
| Peregrine Falcon (*Falco peregrinus*) (extra) | raptor-falcon | R / R / r / R / r / r | U | cliffs, cities | M | V (Holarctic) | Dive; coastal cliff nests |
| Bald Eagle (*Haliaeetus leucocephalus*), Accipitridae | raptor-soaring | R / R / R / R / R-W / R | C | rivers, coast, lakes | H | N | Iconic, huge scale; wave 2 for modelling effort |
| Golden Eagle (*Aquila chrysaetos*) (extra) | raptor-soaring | r / r / r / R / R / R | U | cliffs, open | M | V | Overlaps Flocks (golden eagle) |
| Osprey (*Pandion haliaetus*), Pandionidae | raptor-soaring | S / S / S / S / S / S | C | rivers, lakes, coast; nests on poles | H | V (Holarctic) | Plunge-dive fishing; platform nests |
| Turkey Vulture (*Cathartes aura*), Cathartidae | raptor-soaring | S-r / S / S / S / S / S | C | thermals over open | H | N | Soaring dihedral; in reference set |
| Northern Harrier (*Circus hudsonius*) (extra) | raptor-soaring | R / R / r / R / R / R | U | marsh, fields | M | V | Low quartering flight; wave 3 |

### Owls

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Great Horned Owl (*Bubo virginianus*), Strigidae | owl | R / R / R / R / R / R | C | everywhere | H | S (Bubo bubo, Eurasian eagle-owl; similar genus, deeper and slower hooting; flag as stand-in) | Night ambience; in reference set |
| Barred Owl (*Strix varia*), Strigidae | owl | R / R / R / R / - / r | C | mature forest | M | S (Strix aluco is a different call; use only if needed) | Invasive pressure on spotted owl; "who cooks for you" call |
| Northern Spotted Owl (*Strix occidentalis caurina*), Strigidae | owl | R / R / R / R / - / - | Rare (threatened) | old-growth | L | N | Conservation icon; use a rare-spawn/journal-only treatment |
| Western Screech-Owl (*Megascops kennicottii*), Strigidae | owl | R / R / r / R / R / R | U | riparian woods | L | N | Tiny, bouncing-ball call |
| Northern Saw-whet Owl (*Aegolius acadicus*), Strigidae | owl | R / R / R / R / R / R | U | conifer woods | L | Y (Aegolius acadicus) | Exact recording; in reference set |
| Barn Owl (*Tyto alba*) (extra) | owl | R / R / - / R / R / r | U | farms, barns | M | V | Pairs with player buildings |
| Great Gray Owl (*Strix nebulosa*) (extra) | owl | - / - / R(r) / R / r / R | Rare | meadow edges in forest | M | Y (Strix nebulosa) | Exact recording; iconic; wave 3 |

### Waterfowl, waders, kingfisher, seabirds

| Species | Archetype | Status C / WV / Cas / KS / E / BM | Ab. | Habitat | Vis. | Sound | Why include |
|---|---|---|---|---|---|---|---|
| Mallard (*Anas platyrhynchos*), Anatidae | waterfowl | R / R / R / R / R / R | VC | any water | H | V (European Anas platyrhynchos very likely in list) | Overlaps Critters Pack and Flocks mallards; in reference set |
| Wood Duck (*Aix sponsa*), Anatidae | waterfowl | R / R / S / R / S / S | C | wooded ponds, nest boxes | H | N | Tree-cavity nester; striking plumage |
| Canada Goose (*Branta canadensis*), Anatidae | waterfowl | R / R / R / R / R / R | VC | lakes, lawns, fields | H | N | V-formations; overlaps Flocks (greylag only) in function |
| Great Blue Heron (*Ardea herodias*), Ardeidae | wader | R / R / r / R / R-S / R | C | shallows, fields | H | N | Stalking behaviour; in reference set |
| Great Egret (*Ardea alba*), Ardeidae | wader | R / R / r / R / S / S | C | marsh, shallows | H | V (Holarctic/Europe, verify) | White silhouette |
| Belted Kingfisher (*Megaceryle alcyon*), Alcedinidae | wader (perch-and-dive fisher) | R / R / R / R / R / R | C | streams, ponds | H | N | Plunge-diving at ponds; rattle call |
| Killdeer (*Charadrius vociferus*), Charadriidae | wader | R / R / S / R / S / S | VC | gravel, fields, parking lots | H | N | Broken-wing display, ground nest |
| Sandhill Crane (*Antigone canadensis*), Gruidae | wader | M-r / W(Ridgefield nearby WA) / M / M / S(Malheur) / S | U-C locally | wet meadows, refuges | H | N | Large, famed migration; Flocks requests cranes |
| Western Gull (*Larus occidentalis*), Laridae | seabird | R / r / - / R(coast) / - / - | VC (coast) | coast, jetties | H | N (European gull recordings are not stand-ins) | Coastal ambience, scavenging |
| Common Murre (*Uria aalge*) (extra) | seabird | R / - / - / - / - / - | C (coast) | sea stacks | M | N | Wave 3 coastal; colonies |
| Brown Pelican (*Pelecanus occidentalis*) (extra) | seabird | S(M) / - / - / - / - / - | C (coast, summer) | coast | H | N | Wave 3 coastal |
| Tufted Puffin (*Fratercula cirrhata*) (extra) | seabird | S / - / - / - / - / - | U | offshore rocks | H | N | Iconic but marine; wave 3+ |

### Extras (not requested, listed so planners can see the long tail)

American Three-toed Woodpecker, Red Crossbill, Great Gray Owl, Boreal Owl (*Aegolius funereus*, very rare in Oregon; the AmbientsBird recording is a European species so not applicable), Pine Grosbeak (*Pinicola enucleator*, essentially absent from Oregon), Bohemian Waxwing (rare winter visitor in the NE), White-throated Sparrow (rare winter visitor; recording exists in AmbientsBird, so a rare "vagrant" spawn is possible but a poor use of a wave slot). Minor: Northern Waterthrush (*Parkesia noveboracensis*), Wood Thrush, Yellow-breasted Chat (*Icteria virens*, Oregon status only local in the south and east) and Grasshopper Sparrow (*Ammodramus savannarum*, local) have AmbientsBird recordings but are rare or local in Oregon; the AmbientsBird author's list is a sound pool, not a roster, so the mod should not prioritise species merely because a recording exists.

Note on taxonomy: use *Astur cooperii* for Cooper's Hawk (recent AOS split from *Accipiter*), *Dryobates* for Downy and Hairy (current AOS genus), and *Pica hudsonica* for Black-billed Magpie (split from the European magpie). Verify against the current AOS checklist: https://checklist.americanornithology.org/

## 2. Ranking and wave plan

Selection criteria: (1) abundance and "seen on a typical walk"; (2) recognisability to a player with no birding background; (3) archetype coverage (every archetype should appear in Wave 1 so animation, AI, and model pipelines are proven once per type); (4) modelling difficulty (small simple bodies first, large raptors and waterfowl with swimming/dive code later where they would delay delivery); (5) AmbientsBird exact recordings are a bonus, not a gate; (6) overlap with other mods (see `vs-bird-mod-landscape.md`).

### Wave 1 (20 species, every archetype covered)

| # | Species | Archetype | Reason |
|---|---|---|---|
| 1 | American Robin | medium-passerine | Most recognisable; lawn forager; reference photos exist |
| 2 | Dark-eyed Junco | small-passerine | Ubiquitous flocking ground forager; reference photos exist |
| 3 | Song Sparrow | small-passerine | Brush forager, most common sparrow |
| 4 | Black-capped Chickadee | small-passerine | Iconic acrobat, feeder bird; reference photos exist |
| 5 | Varied Thrush | medium-passerine | Pacific NW signature; exact AmbientsBird recording; reference photos exist |
| 6 | Western Meadowlark | medium-passerine | State bird, perches on posts; reference photos exist (sound: none, so Wave 1 needs custom or silent) |
| 7 | Steller's Jay | corvid | Visual icon of the forest, bold |
| 8 | American Crow | corvid | Most common large bird (coordinate with Critters Pack/Crow Bros overlap) |
| 9 | Common Raven | corvid | Cultural weight; soaring and tumbling |
| 10 | Northern Flicker | woodpecker | Ground-feeding woodpecker, everywhere; reference photos exist |
| 11 | Anna's Hummingbird | hummingbird | Year-round, hover flight; reference photos exist |
| 12 | Mourning Dove | dove | Calm ground feeder, simple model |
| 13 | California Quail | gamebird | Covey behaviour, huntable, simple ground AI |
| 14 | Red-tailed Hawk | raptor-soaring | Thermal soaring; reference photos exist; also a vanilla-asset shape |
| 15 | American Kestrel | raptor-falcon | Hover-hunting, wire perching |
| 16 | Turkey Vulture | raptor-soaring | Soaring dihedral; reference photos exist; cheap carrion hook |
| 17 | Great Horned Owl | owl | Night archetype; reference photos exist |
| 18 | Mallard | waterfowl | Needs water+land+air; reference photos exist; resolve overlap with Critters Pack and Flocks mallards (see landscape doc) |
| 19 | Great Blue Heron | wader | Stalking behaviour; reference photos exist |
| 20 | Barn Swallow | aerial-insectivore | Only aerial-insectivore needed for the archetype; ties to buildings |
| (21) | Western Gull | seabird | Seabird archetype; only if the coast is in scope for Wave 1, otherwise move seabirds to Wave 3 and note an archetype gap |

If scope must shrink to 16: drop Song Sparrow, Western Meadowlark, Kestrel, Mourning Dove; keep one species per archetype (robin, junco/chickadee, jay/crow, flicker, hummingbird, quail, red-tail, kestrel, owl, mallard, heron, swallow).

### Wave 2 (about 20 species)

Spotted Towhee, White-crowned Sparrow, House Finch, American Goldfinch, Pine Siskin, Chestnut-backed Chickadee, Bushtit, Red-breasted Nuthatch, Pacific Wren, Cedar Waxwing, Western Bluebird, Red-winged Blackbird (has recording), Brewer's Blackbird, European Starling, Downy Woodpecker, Pileated Woodpecker, Bald Eagle, Osprey, Cooper's Hawk, Barred Owl, Canada Goose, Wood Duck, Belted Kingfisher, Killdeer, Band-tailed Pigeon.

### Wave 3 (about 25 species)

Rufous Hummingbird, Swainson's Thrush, Hermit Thrush (exact recordings; low visibility so low priority for a visual mod but good for sound and journal), Western Tanager, Black-headed Grosbeak, Violet-green Swallow, Golden-crowned Kinglet, Ruby-crowned Kinglet, Golden-crowned Sparrow, House Wren, Hairy Woodpecker, Acorn Woodpecker, Red-breasted Sapsucker, Purple Finch, California Scrub-Jay, Canada Jay, Clark's Nutcracker, Eurasian Collared-Dove, Ruffed Grouse, Sooty Grouse, Wild Turkey (coordinate with More Animals), Western Screech-Owl, Northern Saw-whet Owl, Northern Spotted Owl (rare spawn), Great Egret, Sandhill Crane, American Dipper, Mountain Chickadee. Add Oregon coast seabirds here if not in Wave 1: Western Gull, Common Murre, Brown Pelican, Tufted Puffin.

### Later expansions

1. **Rest of Oregon extras:** Greater Sage-Grouse, Chukar, Mountain Bluebird, Black-billed Magpie, Bullock's Oriole, Great Gray Owl, Barn Owl, Peregrine, Northern Harrier, Golden Eagle, Tree Swallow, Vaux's Swift, Yellow-rumped Warbler, Bewick's Wren, Rock Pigeon.
2. **Pacific Northwest beyond Oregon (WA, BC, ID, N California):** Marbled Murrelet, Pigeon Guillemot, Harlequin Duck, Trumpeter Swan, Pacific-slope Flycatcher, Black Oystercatcher, Rhinoceros Auklet, Northern Goshawk, Rock Wren, California Condor (extra-rare, tie into northern California).
3. **Rest of North America:** Northern Cardinal (exact recording, Cardinalis cardinalis), Blue Jay, Eastern Meadowlark (Sturnella magna, exact recording), Wood Thrush (exact recording), Baltimore Oriole, Ruby-throated Hummingbird, Carolina Wren, Eastern Bluebird, Great Crested Flycatcher, Pileated across the east, Whooping Crane, Roseate Spoonbill, Sandpipers, Burrowing Owl, Roadrunner, Painted Bunting.
4. **Europe** (AmbientsBird is Europe-heavy, so the sound library already exists): Common Blackbird, European Robin, Eurasian Blue Tit, Great Tit, Eurasian Wren (exact for Troglodytes troglodytes), House Sparrow, Eurasian Magpie, Eurasian Jay, Carrion Crow, Rook, Jackdaw, Tawny Owl (Strix aluco, exact recording), Eagle Owl (Bubo bubo, exact recording), Barn Owl, Common Buzzard, Eurasian Sparrowhawk, Common Kestrel, White Stork, Grey Heron, Eurasian Hoopoe, Common Cuckoo, Skylark, Nightingale, Eurasian Collared Dove, Common Wood Pigeon, Black-headed Gull, Mute Swan. Many of these overlap The Critters Pack (European robin, brown owl, house sparrow, mute swan) and Flocks (greylag, grey heron, herring gull, carrion crow, tawny owl); resolve those per the compatibility policy in the landscape doc before implementing.

## 3. AmbientsBird sound matching notes

- **Exact matches in Oregon (supplied list):** Hermit Thrush, Swainson's Thrush, Varied Thrush, Ruby-crowned Kinglet, House Wren, Red-winged Blackbird, Red Crossbill, Canada Jay, Northern Saw-whet Owl, Great Gray Owl.
- **Stand-ins to flag explicitly in `sounds.json`:** Pacific Wren to Eurasian Wren (Pacific Wren was split from Winter/Eurasian Wren; songs are similar in style but not identical, so the stand-in is acceptable for ambient play but should be labelled as such), Great Horned Owl to Eurasian Eagle-Owl (similar genus; similar but not identical), Cedar Waxwing to Bohemian Waxwing (similar trilled call), American Three-toed Woodpecker to Eurasian Three-toed.
- **Not stand-ins:** Western Meadowlark must not use Eastern Meadowlark; White-throated Sparrow is not a White-crowned stand-in; Boreal Chickadee is not a Black-capped stand-in; Northern Cardinal is not a Black-headed Grosbeak stand-in.
- **Likely recordings to verify against the mod's sound folder or `credits.txt`:** Common Raven, Barn Swallow, Mallard, Osprey, Peregrine, Great Egret, Eurasian Collared-Dove, Black-billed Magpie, Rock Pigeon, European Starling, House Sparrow, Golden Eagle, Northern Harrier, Barn Owl.
- **Birds with no recording at all that are still Wave 1 or 2 and need a sound source** (Xeno-canto, Macaulay Library, with licences checked): American Robin, Dark-eyed Junco, Song Sparrow, Black-capped Chickadee, Steller's Jay, American Crow, Northern Flicker, Anna's Hummingbird, Mourning Dove, California Quail, Red-tailed Hawk, American Kestrel, Turkey Vulture, Great Blue Heron, Western Meadowlark, Western Gull. Sources: https://xeno-canto.org/ and https://www.macaulaylibrary.org/ (check each recording's Creative Commons terms before shipping).
- Because AmbientsBird plays ambient sound with no entity attached, the mod should either (a) coordinate so that a bird entity near the player suppresses or replaces ambient playback for its species, or (b) leave AmbientsBird alone and add entity sounds only for species it lacks. See the landscape doc.
