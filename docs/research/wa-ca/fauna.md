# Fauna gap research: Washington and California (vs Real World Asset Pack)

Method note. Web search returned little usable eBird frequency data (eBird pages are dynamic). Abundance grades below are the author's
synthesis from general ornithology, in the same style as docs/birds/research/oregon-roster.md (VC > 40% of in-season checklists, C 15-40,
U 5-15, Rare < 5). They are NOT live eBird numbers; spot-check each species page before building. Same caveat for status by region.

## 0. What exists

### Built Oregon birds (20) and rigs
Rigs in tools/birds/modelgen/rigs: passerine, corvid, woodpecker, hummingbird, duck, heron, raptor, vulture, owl.
Built: American Crow, American Robin, Anna's Hummingbird, Black-capped Chickadee, Canada Jay, Dark-eyed Junco, Great Blue Heron, Great Horned Owl,
Mallard, Northern Flicker, Northern Saw-whet Owl, Red-tailed Hawk, Red-winged Blackbird, Ruby-crowned Kinglet, Spotted Towhee, Steller's Jay,
Swainson's Thrush, Turkey Vulture, Varied Thrush, Western Meadowlark.
Rigs that do NOT exist yet (the Oregon roster's Wave 1 had them, the build did not): gamebird/quail, dove, seabird/gull, aerial insectivore (swallow),
falcon, wader-shore (killdeer), pelican/cormorant, swimming seabird. Each of these needs a new rig (new model generator), not a re-skin.
Habitat model per species (config/birds/*.json): temp, rain, forest, water, months, abundance, altitude. So "extending ranges" = editing those fields
(plus the real-data climate: Real World temps are real, so WA is cooler, CA hotter/drier; check `temp` windows).
Oregon wildlife edit (realworldassets/src/Wildlife.cs): elk, coho/trout (river water block, maxY, tries), pink salmon at sea, bighorn, mouflon, mountain goat,
ibexalp, markhor etc. feral goats; bears, deer, wolves unedited.

### Vanilla 1.22 fauna (G:\Games\Vintagestory\assets\survival\entities\animal)
- Birds: only chicken (tree-sparrow and hawk shapes exist in shapes/ but are not spawning wild entities). No wild bird entities at all.
- Deer family (deer-*): whitetail (-5..15 C, forest 0.25..0.75), redbrocket, marsh, caribou (-19..1), water, pudu, elk (-14..-2, edited by us), taruca,
  chital, guemal, pampas, fallow. Moose (deer-moose, -19..-4 C, rain>=0.35). Tamed elk variants (albino).
- Bear: black (-5..20 C, forest>=0.5, rain>=0.1?), brown (-15..10 C, forest>=0.2), sun, panda, polar.  Black bear fits WA/CA unmodified;
  brown = grizzly/brown-bear stand-in (cold only: needs edit for N Cascades/Sierra if ever wanted).
- Wolf (eurasian only; -15..15 C, forest>=0.5), fox (red, arctic; -15..15 C), hare (arctic, cape, european, indian, jackblack, scrub), hyena, raccoon (common).
- Pig (eurasian 0..20 C rain>=0.4 forest/shrub>=0.4; redriver, warthog 20..40 C). Gazelle (thomson, >=20 C, savanna). Goat (11 types), sheep (bighorn, mouflon).
- Fish: freshwater (alewife chub crappie perch piranha trout; bass carp catfish pickerel salmon tilapia walleye; pike; arapaima sheatfish; species
  coho, rainbow, brown, largemouth, smallmouth, channel, etc.), saltwater (bream gurnard haddock hake herring mackerel pollock perch barracuda grouper
  salmon snapper tuna wolf amberjack mahi-mahi wreckfish coelacanth sturgeon; species incl. pink, silver, pacific, black, yellowtail), reef (angel,
  butterfly, clown, puffer, tang, trigger, wrasse: tropical).
- Invertebrates: bees, butterfly, earthworm, grub (plus dragonfly/firefly shapes).
- Aquatic blocks: seaweed (top/section), seagrass, water crowfoot, waterlily, eight coral types, reef blocks, seashell, flotsam. So there IS seaweed/seagrass/coral
  but NO dedicated kelp; the "seaweed" block (tall, section stacking) is the kelp stand-in (a retexture to brown/olive would read as bull kelp).
- Not in vanilla: seals/sea lions/otters, marine mammals, cougar, coyote, marmot, pika, pronghorn, bighorn desert variant (bighorn exists), burro/horse
  (vanilla has no wild equids), squirrels/chipmunks, beaver, crabs, lizards/snakes (venomous reptiles absent).

## A. Birds

Ranking: P1 = common and visible and defines the landscape, P2 = common but less visible or more local, P3 = long tail.
"Skin" = can reuse an existing rig and model with a new texture/proportions (the generator is parametric: tools/birds/modelgen builds each species from
a rig, so a "re-skin" is a new species JSON + texture, cheap). "New rig" = needs a new model generator.

### A1. Washington: missing species
WA birds already covered by the 20: robin, junco, chickadee (black-capped is the lowland WA chickadee, good), varied thrush, Swainson's, kinglet, towhee,
Steller's jay, Canada jay, crow, flicker, Anna's (Puget Sound and southward), mallard, GBH, red-tail, vulture (summer, less in west WA), GHO, saw-whet, redwing, meadowlark (east WA).
Missing and notable (status W of Cascades / E of Cascades):
| Species | Archetype | Ab. | Vis. | In Oregon roster? | Build |
|---|---|---|---|---|---|
| Song Sparrow | small passerine | VC | M | yes, Wave 1 item 3 (not built) | skin (passerine) P1 |
| Bald Eagle (Puget Sound, Skagit, coast, Columbia) | raptor | C | H | yes (Wave 2) | skin from raptor rig (larger, white head) P1 |
| Glaucous-winged Gull (Puget Sound, coast; replaces western gull in WA) | seabird | VC | H | no (Western gull only) | NEW rig (gull) P1 |
| Canada Goose | goose/duck rig | VC | H | yes (Wave 2) | skin/scale from duck rig P1 |
| Chestnut-backed Chickadee | small passerine | VC | H | yes | skin P1 |
| Bushtit | small passerine | C | M | yes | skin P2 |
| House Finch, American Goldfinch, Pine Siskin | small passerine | VC/C | H | yes | skin P1/P2 |
| White-crowned and Golden-crowned Sparrow | small passerine | VC/C | M | yes | skin P2 |
| Dark-eyed Junco: already, OK | | | | | |
| Bewick's Wren, Pacific Wren (Cascadian sound), Red-breasted Nuthatch | small passerine | C | L-M | yes | skin P2 |
| Brewer's Blackbird, European Starling | medium passerine | VC | H | yes | skin P1 (starling is introduced, murmuration flocks) |
| Cedar Waxwing, Western Tanager, Black-headed Grosbeak, Bullock's Oriole (E), Western Bluebird/Mountain Bluebird (E) | medium passerine | C | H | yes (bluebirds Wave 2/extras) | skin P2 |
| American Dipper | medium passerine | U | M | yes | skin, needs stream behaviour P2 |
| Barn Swallow, Violet-green, Tree Swallow | aerial insectivore | VC/C | H | yes | NEW rig P1 (Barn); one rig serves all three |
| Rufous Hummingbird (migrant) | hummingbird | C | H | yes | skin P2 |
| Mourning Dove, Band-tailed Pigeon, Eurasian Collared-Dove | dove | VC/C | H | yes | NEW rig (dove) P1 |
| California Quail (E WA, Columbia Basin, introduced) | gamebird | C | H | yes | NEW rig P1 |
| Ring-necked Pheasant, Wild Turkey (E), Chukar (Snake canyons), Sooty/Ruffed Grouse, Greater Sage-Grouse (Columbia Basin, dwindling) | gamebird | U-C | M | partly | same new gamebird rig, P2/P3 |
| Pileated Woodpecker, Downy, Hairy | woodpecker | U/C | H | yes | skin P2 |
| American Kestrel | falcon | C | H | yes | NEW rig (falcon) or raptor skin P1 |
| Osprey | raptor | C | H | yes | raptor skin + dive P2 |
| Barred Owl, Western Screech-Owl, Barn Owl | owl | C/U | M | yes | skin P2 |
| Belted Kingfisher, Killdeer, Sandhill Crane (Ridgefield, Columbia Basin, Othello in spring), Great Egret | wader/shore | C | H | yes | skin heron rig (crane, egret); killdeer and kingfisher NEW P2 |
| Marsh/coast: Pigeon Guillemot, Marbled Murrelet, Harlequin Duck, Surf Scoter, Double-crested/Pelagic Cormorant, Black Oystercatcher, Common Murre, Tufted Puffin (San Juans, outer coast), Rhinoceros Auklet, Trumpeter Swan (Skagit winters) | seabird/diving | C coast | H | only murre, puffin, gull in roster; others in "PNW beyond Oregon" list | NEW rig(s): cormorant, alcid, swan (swan = duck rig scaled) P2/P3 |
| Dark/heavy-use E WA: Black-billed Magpie, Western Meadowlark (have), Sagebrush: Sage Thrasher, Sage Sparrow, Horned Lark, Loggerhead Shrike | corvid/passerine | C | M | magpie yes | skin, magpie corvid P2 |
| Clark's Nutcracker, Mountain Chickadee, Gray Jay (have) | corvid/small | U-C | M | yes | skin P3 |
| Northern Goshawk, Golden Eagle, Prairie Falcon | raptor | U | M | partial | skin P3 |
| Northern Pygmy-Owl, Great Gray Owl, Spotted Owl | owl | Rare | L | yes | skin P3 |
Summary WA: nearly all P1/P2 are already in the Oregon candidate roster. Not in roster: Glaucous-winged Gull (WA sound/Puget Sound signature),
Pigeon Guillemot, Marbled Murrelet, Harlequin Duck, Trumpeter Swan, Black Oystercatcher, Rhino Auklet, cormorants, scoters (PNW expansion list mentions several).

### A2. California: missing species (verify list from the brief; all are real and iconic)
| Species | Archetype | Region | Ab. | Vis. | In Oregon roster? | Build |
|---|---|---|---|---|---|---|
| California Quail (state bird) | gamebird | all but N coast rainforest and high desert | VC | H | yes | NEW rig P1 |
| California Scrub-Jay (now "California Scrub-Jay" Aphelocoma californica; interior is Woodhouse's) | corvid | oak/chaparral/suburbs | VC | H | yes (Wave 3) | skin corvid P1 |
| Yellow-billed Magpie (endemic Central Valley, Sacramento valley) | corvid | Central Valley oak savanna | C | H | no | skin corvid (long tail) P1 |
| Acorn Woodpecker | woodpecker | oak woodland (Sierra foothills, Coast Ranges, SoCal) | C | H | yes | skin P1 |
| Nuttall's Woodpecker, Downy | woodpecker | oaks | C/U | M | no | skin P3 |
| Oak Titmouse | small passerine | oak woodland | C | M | no | skin P2 |
| Wrentit | small passerine | chaparral, coastal scrub | C | L (heard, not seen) | no | skin P2 (sound is the point, bouncing-ball song) |
| California Towhee, Spotted Towhee (have) | small passerine | scrub/suburbs | VC | M | no | skin of towhee P1 |
| California Thrasher, Northern Mockingbird | medium passerine | chaparral/urban | C | M | no | skin P2 (mockingbird is very visible in SoCal) |
| Western Bluebird | medium passerine | oak | C | H | yes | skin P2 |
| House Finch, Lesser Goldfinch, American Goldfinch | small passerine | everywhere | VC | H | yes (house) | skin P1 |
| Bushtit | small passerine | oak/garden | VC | M | yes | skin P1 |
| Black Phoebe, Say's Phoebe | flycatcher | near water / open | VC/C | M | no | skin passerine (sally behaviour) P2 |
| Western Kingbird, Cassin's Kingbird | flycatcher | open | C | M | no | skin P3 |
| Phainopepla (desert washes, mistletoe) | small passerine | S/E CA | C local | H | no | skin passerine P2 |
| Cactus Wren (state bird of AZ but CA's SoCal and Mojave) | medium passerine | desert scrub | C | M | no | skin P2 |
| Greater Roadrunner | ground bird | SoCal, Central Valley, Mojave | C | H | no | NEW rig P1 (iconic runner) |
| Gambel's Quail, Mountain Quail | gamebird | Mojave/Colorado Desert; mountains | C/U | H | no | same quail rig P2 |
| Costa's Hummingbird, Allen's Hummingbird, Anna's (have) | hummingbird | desert/coast | C | H | no | skin P2 |
| Hooded and Western Meadowlark (have W. Meadowlark) | | | | | | |
| California Condor (Big Sur, Ventana, Pinnacles, Vermilion Cliffs shares) | vulture | S coastal ranges | Rare (~600 birds) | H | extras only | skin from vulture rig (bigger, different head) P2, icon |
| White-tailed Kite | raptor | grass/ag Valley | U-C | M | no | raptor skin / hover P2 |
| Red-shouldered Hawk, Cooper's Hawk | raptor | CA | C | M | partly | skin P2 |
| Barn Owl, Burrowing Owl | owl | Valley, desert | U-C | M | barn yes | skin P2 |
| American Kestrel | falcon | all | C | H | yes | falcon rig P1 |
| Common Raven | corvid | all, desert | VC | H | yes (Wave 1; not built) | skin crow P1 |
| Western Gull, California Gull, Heermann's Gull | seabird | coast | VC | H | W gull yes | NEW gull rig P1 |
| Brown Pelican | seabird | coast | C | H | extras | NEW rig P1 (iconic) |
| Double-crested Cormorant, Brandt's Cormorant | seabird | coast | C | M | no | NEW (cormorant) P2 |
| Snowy Egret, Great Egret, Black-crowned Night-Heron, Great Blue (have) | wader | wetlands | C | H | partly | skin heron P2 |
| American Avocet, Black-necked Stilt, Willet, Marbled Godwit, Sanderling, Whimbrel | shorebird | coast/ wetlands | C/VC | M | no | NEW shorebird rig P2 |
| Snow Goose, Ross's Goose, Greater White-fronted Goose, Tundra Swan, Northern Pintail, Cinnamon Teal (Central Valley/Klamath winters) | waterfowl | Pacific Flyway | VC winter | H | no | skin duck rig scaled P2 (the winter spectacle) |
| Western Grebe, Eared Grebe, American Coot | water | lakes | C | M | no | coot/grebe small swimming rig P3 |
| Brewer's Blackbird, Tricolored Blackbird (colonial, Central Valley), Red-winged (have) | blackbird | Valley | VC/C | H | brewer's yes | skin P1 (Brewer's), P2 (tricolored) |
| Great-tailed Grackle (S Valley/SoCal, expanded) | medium passerine | urban | C | H | no | skin P3 |
| Mourning Dove, Eurasian Collared-Dove, Rock Pigeon, White-winged Dove (SE) | dove | everywhere | VC | H | yes | NEW dove rig P1 |
| Barn Swallow, Cliff, Tree, Northern Rough-winged, Violet-green | aerial insectivore | all | VC | H | yes | NEW rig P1 |
| Common Poorwill, Lesser Nighthawk | nightjar | desert | U | L | no | P3 |
| Black-chinned Sparrow, Bell's Sparrow, Lark Sparrow, Savannah Sparrow | small passerine | scrub/grass | C | L | no | skin P3 |
| Steller's Jay (N CA), Clark's Nutcracker (Sierra), Mountain Chickadee | | Sierra | C | M | yes | skin P2 |
| Western Tanager, Lazuli Bunting, Black-headed Grosbeak, Bullock's Oriole | | summer | C | H | yes | skin P2 |
| Wild Turkey (introduced, abundant in foothills), Chukar (Great Basin) | gamebird | | C | H | yes | gamebird rig P2 |
| California Gnatcatcher, Least Bell's Vireo, Coastal Cactus Wren | | SoCal | Rare | L | no | skip |
| Common Murre, Pigeon Guillemot, Tufted Puffin (Farallones), Brandt's | seabird | N coast | C | M | murre/puffin yes | P3 |
| Greater Sage-Grouse (Modoc), Sandhill Crane (Central Valley winter) | | | U | H | yes | P3 |
Gaps to mention: no gull, quail, dove, swallow, falcon, shore, cormorant, pelican, roadrunner or nightjar rig exists. The cheapest, highest-return new rigs
are (in order): gamebird (quail covers CA quail, Gambel's, Mountain, WA introduced, turkey scaled, chukar, pheasant, grouse), dove (collared, mourning, band-tailed, rock),
gull (all gulls; pelican + cormorants share some skeleton), aerial insectivore (swallows, swifts), falcon (kestrel, merlin, peregrine; or reuse raptor with a falcon silhouette).
Re-skins of existing rigs give about 40 more species at low cost.

### A3. Range extension of the 20 Oregon species into WA/CA
Extend (with real-data climate, the existing temp/rain/forest windows already apply; main edit is where the West Coast mod's gating limits them):
- American Robin: WA all; CA all except deep desert (winter irruptions in lowlands). Fine, widen temp upper.
- American Crow: WA all; CA coast, valleys, Sierra foothills. Not in the true low desert (replaced by Common Raven).
- Dark-eyed Junco: WA and N/Sierra CA; winter flocks to the Central Valley and SoCal lowlands. Not in desert summers.
- Black-capped Chickadee: WA lowlands and E; in CA only extreme NW/N (Shasta, Sierra Nevada? no: replaced by Mountain/Chestnut-backed Chickadee) so exclude from CA.
- Steller's Jay: WA, N and coastal CA, Sierra, SoCal mountains. Replaced by CA Scrub-Jay in lowland oak/chaparral and desert.
- Canada Jay: WA Cascades, NE WA, Olympics; not CA (Sierra has none).
- Northern Flicker: all of WA, CA (red-shafted); add "gilded" in Sonoran/Colorado desert, optional. Extend.
- Anna's Hummingbird: WA W side, ALL of CA (best CA coverage; core species for CA). Extend to desert margins.
- Mallard, Great Blue Heron, Turkey Vulture (CA is its core range: very common, extend widely), Red-tailed Hawk (extend everywhere), Great Horned Owl (everywhere, incl. desert), Red-winged Blackbird (all CA, Central Valley), Western Meadowlark (CA grassland/valleys; E WA).
- Spotted Towhee: WA, coastal/N CA, Sierra; in CA lowland scrub replaced by California Towhee (keep only north, foothills).
- Varied Thrush: NOT in CA except N coast redwood belt and winter (NW coast down to Monterey in winter), WA W side. Exclude SoCal, Central Valley (winter vagrants only), all deserts.
- Swainson's Thrush: WA W side summer, CA N coast and riparian (summer) down to coast ranges. Not Central Valley or desert.
- Ruby-crowned Kinglet: winters all WA lowlands, all CA lowlands (VC winter in CA); breeds Cascades/Sierra. Extend widely.
- Northern Saw-whet Owl: WA all forest, N CA and mountains; low priority extension.
Not for the Sonoran/Mojave low desert: varied thrush, saw-whet, canada jay, chickadee, Steller's, swainson's, crow (replace with raven).

## B. Mammals

Vanilla gives: whitetail deer (-5..15 C), elk (we edit), moose, black bear, brown bear (cold), wolf (eurasian, -15..15), red fox (temp -15..15), hares, eurasian pig, raccoon.
Verdict key: S = spawn edit only; R = re-skin (model/texture variant of vanilla entity, needs a new variant in the entity JSON); N = new entity.
| Animal | State | Vanilla cover | Verdict | Priority |
|---|---|---|---|---|
| Roosevelt elk (coastal WA/OR/N CA), Rocky Mountain elk (E WA, Blue Mtns) | WA, CA N coast | deer-elk (already edited for OR) | S: extend Oregon edit to WA/CA, Olympic Peninsula, Humboldt (Prairie Creek) | P1 |
| Tule elk (Central Valley, Cache Creek, Point Reyes, Owens Valley, Carrizo) | CA | deer-elk | S (spawn in dry grassland/oak savanna; temp up to 20 C, rain 0.05..0.5); R optional for smaller body/paler coat | P1 (hot grassland) |
| Black-tailed/mule deer | WA W (blacktail), CA, E WA (mule) | deer-whitetail looks right enough; model differs (ears, tail) | S now; R to mule/blacktail variant (black-tipped tail, bigger ears) later | P1 (S), P2 (R) |
| Black bear | WA, CA | bear-black, -5..20 C forest>=0.5 | S: widen forest min to 0.3 and temp max to 25 for CA foothills | P1 |
| Grizzly (extirpated WA North Cascades by 1990s? effectively extirpated; extinct CA) | WA (rare), CA none (state flag; lore only) | bear-brown (-15..10 C) | Do not spawn in CA; optional rare in WA North Cascades | P3 |
| Cougar / mountain lion | WA, CA | NONE (nearest: wolf/hyena models, no cat) | N: new entity (cat rig, ambush AI); central to CA ecology | P1 |
| Coyote | WA, CA (everywhere; also desert) | fox (red) or wolf: mid-sized canid missing | R: coyote variant of fox/wolf (size and texture) with spawn edit | P1 |
| Gray wolf | WA (NE and Cascades packs), CA N (Lassen "Lassen pack") | wolf-eurasian (-15..15 C, forest>=0.5) | S for WA; CA rare. R to grey/timber wolf skin optional | P2 |
| Red fox / Sierra Nevada red fox | WA, CA | fox-red | S widen | P3 |
| Bobcat | WA, CA | none | N or reuse cougar rig scaled (the same cat rig, new skin) | P2 |
| Mountain goat (Cascades, Olympics introduced, Wallowas OR) | WA | goat-mountain (-19..1 C, we edit 1500 m up) | S extend our Oregon edit (alpine WA Cascades: Rainier, Glacier Peak, etc.) | P1 (WA) |
| Moose | NE WA (Selkirks, Okanogan) | deer-moose (-19..-4 C) | S: widen temp to about 8 C, rain>=0.35, only NE WA gating | P2 |
| Caribou (Selkirk mountain caribou) | N Idaho/NE WA (Selkirk herd, extirpated in WA by 2019) | deer-caribou | skip (extirpated) | P3 |
| Hoary marmot / yellow-bellied (Olympic marmot endemic) | WA Cascades/Olympics | none | N: marmot (small rodent rig; also used for ground squirrels, pika, chipmunk) | P2 |
| American pika | WA, CA Sierra talus | none | N: small rodent rig | P3 |
| California ground squirrel, Douglas squirrel, western gray squirrel | WA, CA | none | N: one squirrel rig, re-skinned for each; ground squirrel is the most seen CA mammal | P2 |
| Beaver | WA, CA | none | N; but builds structures (dam blocks) P3 | P3 |
| River otter / mink | WA, CA | none | skip; P3 | P3 |
| Pronghorn (Modoc, Lassen, E OR; some CA reintroductions; E WA extirpated) | CA NE | gazelle-thomson (>=20 C, maxForest 0.1, savanna) | S: spawn edit extends gazelle to cooler temp (0..30 C) only if reskin to pronghorn (R: new variant "pronghorn" with white rump, black cheek, horns) | P2 |
| Desert bighorn (Mojave/Sonoran/Death Valley, Sierra bighorn separate) | CA SE | sheep-bighorn (-10..17 C, edited) | S: edit to temp up to 30 C, shrubs 1, rain 0..0.3, rocky | P1 for CA desert |
| Feral burro and feral horse (Death Valley, Mojave, Modoc, Great Basin) | CA E (BLM herds; 100 years on: yes widespread in Mojave) | none (no equid) | N: equid entity (horse/burro share rig); strong gameplay payoff (pack animal) | P2 |
| Feral pig / wild boar (hybrid Eurasian x domestic: across oak foothills of Central/South coast, CDFW, estimated 400k) | CA (not WA) | pig-eurasian (0..20 C, rain>=0.4, forest/shrub>=0.4, maxY 1.3) | S: widen temp to 24 and rain to 0.2 for CA oak woodlands; wild pig is near-correct with vanilla | P1 |
| Wild turkey (see birds) | | | | |
| Collared peccary / javelina | AZ not CA | | skip | |
| Sea otter (Monterey Bay, Big Sur), California sea lion, Steller sea lion, Harbor seal, Northern elephant seal (Piedras Blancas, Año Nuevo) | CA coast; WA coast/Puget harbor seal and sea lions; orcas | none; no marine mammals in vanilla | N: pinniped rig (seal/sea lion/elephant seal share) hauled-out on beach and swim; sea otter separate small rig. Visible, iconic, concentrated | P1 (pinniped), P2 (otter) |
| Gray whale, orca, humpback | coast | none | N large marine; far-off and rarely seen; P3 | P3 |
| Mountain beaver, fisher, pine marten, wolverine, lynx | WA/CA N | none | skip | |
| Jackrabbit (black-tailed, white-tailed), brush rabbit, mountain/snowshoe hare | WA, CA | hare (jackblack, scrub, european) | S: jackblack hare spawn in CA grass/desert; scrub in coastal scrub; snowshoe in WA forest | P1 |
| Kit fox, San Joaquin kit fox, gray fox | CA | fox-red | R gray fox variant optional, S widen temp (CA ~15-22 C mean) | P3 |
| Raccoon, skunk, opossum | CA/WA | raccoon only | S raccoon wide; skunk/opossum N small | P3 |
| Mule deer in desert | CA | deer-whitetail | S | P1 |
| Desert tortoise, western rattlesnake, Gila monster | CA | none | skip (reptile rig missing) P3 | P3 |
Note: vanilla fox/wolf/deer temperature windows (about -15..15 C) will exclude much of CA lowlands (mean temp 15-25 C), so deer, wolf, fox, bear need upper temp widening in CA the way the West Coast mod widened elk; whitetail tops at 15 C, black bear 20 C.

## C. Fish and sea life
Vanilla gives fish types: freshwater (trout, salmon-coho, perch, bass, carp, catfish, crappie, pike, etc.), saltwater (salmon-pink/silver?, herring, hake, haddock, mackerel, tuna, yellowtail amberjack, barracuda, snapper, sturgeon, perch, pollock), reef (tropical). 
- Edit to extend (same 3-fix pattern as Oregon: temp max, minY/maxY, river water block, tries):
  - WA: Chinook (king) coho, sockeye, chum, steelhead (anadromous rainbow), cutthroat trout, bull trout, sturgeon (Columbia/Fraser), Pacific halibut (not in vanilla; use hake/pollock), lingcod (stand-in wolf/grouper). Coho covers coho; trout covers rainbow, cutthroat; vanilla salmon needs species variant for chinook/sockeye? Most players will not notice; salmon P1 (rivers), sturgeon P2.
  - CA: Chinook salmon run the Sacramento, Klamath, Smith, Eel, Russian; coho on N coast; steelhead down to San Luis Obispo/Santa Barbara coast (steelhead runs reach Malibu Creek/San Diego marginal). Native salmon stops at the Central Coast; none in SoCal inland. Trout: golden trout (Sierra, very notable, the state fish), rainbow, brown. Add spawn edits: coho/chinook only N of about 36 N (roughly Santa Cruz), trout in Sierra streams. Central Valley: largemouth and striped bass, catfish, carp, shad (American shad), sturgeon (green/white) are vanilla-covered by bass/carp/catfish/sturgeon types.
  - Sea: vanilla's saltwater mix (herring, hake, mackerel, tuna, yellowtail, snapper) roughly matches Pacific; pink salmon max temp raised for Oregon only; extend to WA (yes) and N CA coast; SoCal: tuna, yellowtail, barracuda, mackerel, bass appear naturally by temperature (vanilla windows tropical for barracuda/yellowtail/grouper). Garibaldi (state marine fish) and sheephead would need new reef fish; reef fish are tropical types (angel, butterfly, clown etc.): keep out of CA except maybe wrasse/angel-ish; the reef set does not look like Californian rocky reef.
- Kelp: vanilla 1.22 has seaweed (BlockSeaweed, top+section), seagrass, water crowfoot, coral, reef blocks, seashells. No kelp. A "bull kelp" and "giant kelp" retexture of the seaweed block (tall columns, golden-brown, climateWaterTint off) is the cheap fix; kelp forests off the CA and OR/WA coast; eelgrass = seagrass. Player will notice kelp forests on CA coast: P2.
- Invertebrates: Dungeness crab (WA/OR/CA coast, bays; edible; commercially iconic), red rock crab, sea stars (ochre, Pisaster; very visible in intertidal), sea urchins (purple and red), sea anemones, mussels, barnacles, abalone (red abalone, iconic CA), Pacific oyster, razor clams (WA coast), geoduck (Puget Sound; iconic), banana slugs (Redwoods). No vanilla crab/shellfish entities; seashell block only. P2 for crab, sea star, urchin, abalone, geoduck as simple stationary "intertidal" entities or even blocks (as cheaper clutter blocks like shells/coral). Blocks beat entities for non-moving shellfish.
- Freshwater invertebrates (crawfish) P3.
Highest value: salmon runs (P1, spawn edit), Dungeness crab and sea star intertidal clutter (P2), kelp retexture (P2), pinnipeds (P1, see B).

## D. Sounds
Pipeline (docs/birds/SOUNDS.md): Wikimedia Commons recordings only, filter CC0 / PD / CC BY / CC BY-SA, reject NC/ND; processed by tools/birds/soundsrc, credits written to realworldassets/CREDITS-BIRD-SOUNDS.md. xeno-canto licences vary (many are CC BY-NC-SA, which the user does not accept): must be filtered per recording; Macaulay Library is not CC (do not use). Alternative: xeno-canto "CC BY" and "CC BY-SA" only, plus Commons. Most WA/CA species are on Commons (many via xeno-canto/USFWS/NPS uploads); coverage of eared species such as California Quail, Wrentit, Roadrunner, Acorn Woodpecker on Commons is likely good (NPS and USFWS public-domain recordings exist for several), but confirm with tools/birds/soundsrc/search.js "<scientific name>".
Need recorded calls (voice), prioritized by player-audible impact:
- P1: California Quail ("Chi-CA-go"), Mourning Dove (coo), Common Raven (croak, Commons CC), Western/Glaucous-winged Gull (cries), Barn Swallow (twitter), California Scrub-Jay (harsh), Song Sparrow, House Finch (warble), California Towhee (metallic chip), Greater Roadrunner (coo and bill clapper), Acorn Woodpecker ("waka waka"), Bald Eagle (squeal; film uses red-tail so Commons recordings preferable), Brown Pelican (silent, bill clap; wing sound), Brewer's Blackbird, Steller's (CA), Wrentit (accelerating pings), Pacific Wren, Chestnut-backed Chickadee, Bushtit (contact trills), American Kestrel (klee), Killdeer, Canada Goose, Cedar Waxwing, Common Poorwill.
- P2: Oak Titmouse, Phainopepla, Cactus Wren (chugging), California Thrasher, Northern Mockingbird, Black Phoebe, Pigeon Guillemot, Brant, Trumpeter/Tundra Swan, Sandhill Crane (rolling), Osprey, Barn Owl, Barred Owl, Western Screech-Owl, Pileated Woodpecker, American Dipper.
- Mammal sounds: cougar scream and growl, coyote yips (CC0/Commons "coyote" recordings exist), elk bugle (vanilla elk may already have sounds), sea lion barks (Commons has CC BY-SA), elephant seal rattle, harbor seal; gray wolf howl (vanilla wolf sounds exist), pig grunts (vanilla), bighorn (vanilla sheep sounds).
- Already available: AmbientsBird is not used any more (license CC BY-NC-SA; the West Coast mod does not depend on it).
Licences to watch: xeno-canto per-recording license icons; Commons file pages state it. NPS "Sound Library" is public domain (US Government) and has many recordings (Yosemite, Death Valley, Joshua Tree, Olympic, Mt. Rainier, Redwoods). Sources: https://www.nps.gov/subjects/sound/index.htm , https://commons.wikimedia.org/wiki/Category:Audio_files_of_birds_of_the_United_States (unverified path).

## Sources
- Oregon roster and sound docs: docs/birds/research/oregon-roster.md, docs/birds/SOUNDS.md, docs/GAMEPLAY.md
- eBird WA: https://ebird.org/region/US-WA/bird-list?rank=hc ; eBird CA: https://ebird.org/region/US-CA/bird-list?rank=hc ; Birds of WA: https://www.pugetsound.edu/slater-museum-natural-history-0/biodiversity-resources/birds/birds-washington
- Birdzilla WA/CA common bird lists (eBird 2021-2023 data, cross-check only): https://www.birdzilla.com/?p=20169 , https://www.birdzilla.com/?p=18016
- List of birds of California: https://en.wikipedia.org/wiki/List_of_California_birds ; WA: https://en.wikipedia.org/wiki/List_of_birds_of_Washington_(state)
- Audubon CA top 10: https://www.audubon.org/california/news/top-10-birds-california
- CDFW elk (tule elk 22 herds, about 5,100-5,700): https://wildlife.ca.gov/Conservation/Mammals/elk ; CDFW pronghorn expansion: https://wildlife.ca.gov/News/Archive/pronghorn-seasons-winding-down-elk-seasons-opening-up-amid-habitat-population-changes-impacting-hunting-opportunities
- CDFW mammals index: https://wildlife.ca.gov/Conservation/Mammals ; WDFW species pages: https://wdfw.wa.gov/species-habitats/species (not fetched)
- Vanilla files read: G:\Games\Vintagestory\assets\survival\entities\animal\** (deer, goat, sheep, pig, bear, wolf, fox, hare, fish) and blocktypes\aquatic, plant\aquatic.
Verification gaps: web search returned no eBird frequency table, CDFW feral pig/burro/bighorn range text, or WDFW pages; those rows (feral burro range, marbled murrelet etc.) are from general knowledge and should be spot-checked. WA grizzly/caribou/wolf statuses vary by year; check WDFW before shipping any rare spawn.
