# Asset integration

Every block, item and creature we add must work in survival the way the vanilla thing it stands in for does: it drops what
the player expects, it is eaten if it should be, vanilla's recipes and tools accept it, and the handbook explains it. This is
the "vanilla parity" rule of docs/GAMEPLAY.md applied to each asset. The look is judged separately (stylecheck.py and the
style reviews); this page is about play.

The first audit of everything in Real World Asset Pack (2026-12-12) found one crash and a list of gaps. The findings and
their status are at the end. `tools/assets/validate.py` runs the automatic part of this page (`tools/assets/integration.py`,
rules I1 to I8, also runnable alone in a few seconds); the rest is the checklist below and an in-game check.

**The allowlist.** `tools/assets/integration-allow.json` has two sections. `accepted` is for deliberate choices (with the
reason), and those findings are not reported. `todo` is for known gaps not fixed yet, with the audit that found them: each is
printed as a `note:` line, so validate.py passes while the gap stays visible. Anything not in either fails. A failure line
prints the allowlist key to copy. When you fix a gap, delete its `todo` entry (a stale entry is printed as a note). Never put
a real bug under `accepted`.

## The one trap behind most gaps: wildcards stay in their own domain

Vanilla names its inputs by wildcard in the `game` domain: `flower-*`, `tallgrass-*`, `log-placed-*-ud`, `supportbeam-*`,
`gravel-*`, `chicken-*`. A wildcard only matches its own domain (`WildcardUtil.Match`), so none of them ever sees a
`realworldassets:` block, however vanilla-like it is. This silently shuts our assets out of recipes, construction stages,
the scythe, the pan, animal spawn rules (`insideBlockCodes`), predator diets and the wreath recipe. Nothing logs an error.

So for every new asset, ask: **which vanilla files name its vanilla counterpart?** Search vanilla's `recipes/`, `itemtypes/`,
`entities/` and `patches/` for the counterpart's code prefix, and for each hit decide one of:

1. **Give the vanilla item instead.** Best where possible: our berry bushes give `game:fruit-blueberry`, our logs saw into
   vanilla boards, our soil slabs drop vanilla soil. Everything downstream then just works.
2. **Copy the recipe into our domain** (`tools/assets/make_crafting.py` does this for wood), or add a bridge recipe that
   turns ours into the vanilla input (our log into `game:log-placed-<productWood>-ud` for the ship and water wheel).
3. **Patch the vanilla file** to add our codes (a JSON patch adding our prefixes to the scythe's `codePrefixes`, our slab
   codes to the pan's `panningDrops`), or do it in code at load (`realworldassets/src/Wildlife.cs` for spawn rules).
4. **Accept the gap** and write the reason in `tools/assets/integration-allow.json` (`accepted`).

## Checklist by kind

Every asset, before it is committed:

- **Name and handbook:** a lang name for every variant (validate.py step 4), a description where vanilla has one,
  `handbook.groupBy` like vanilla's (one page for all variants of a kind), creative tabs like vanilla's.
- **Drops:** the right stack for each tool (hand, knife, shovel, pick, scythe, axe), at vanilla's amounts for the same
  material. A half block (slab) gives half. Every drop code exists (validate.py step 6).
- **Obtainable:** can a survival player get it, and is there a reason to? If it is creative-only, say so in the docs.
- **`*ByType` keys** must match real variant codes (rule I1). A key that matches nothing is ignored by the game without a
  word: the harvested resin log kept its full shape because of one.

**Plants**

- Fruiting bushes: `cuttingBlockCode` for every variant (rule I2; without it a knife throws on the server), harvested stacks
  are vanilla fruit, `foodTags` like vanilla's.
- Grass, reeds, sedges: knife and scythe drops like vanilla's (dry grass, thatch, cattail or tule roots and tops); the scythe
  only mows codes in its `codePrefixes`, so add ours by patch; vanilla's knife cut leaves `tallgrass-eaten` to regrow.
- Flowers and ferns: `plantContainable` (flower pots and planters) where vanilla's counterpart has it; `beeFeed` and
  `butterflyFeed`; snow-cover variants where vanilla has them.
- Anything vanilla animals spawn inside (`insideBlockCodes`: `flower-*`, `tallgrass-*`, `fern-*`) needs our codes added, or
  deer, sheep, hares and butterflies avoid our plants.

**Food**

- `nutritionProps` with `transitionableProps` (perishing, drying), like the vanilla food it resembles (rule I6).
- Raw and cooked forms, and `nutritionPropsWhenInMeal` / `inPieProperties` if vanilla's equivalent goes into meals and pies.
- Nothing poisonous in reality is food unless it is prepared (skunk cabbage is not food; death camas must never look like
  camas).
- Replanting: a seed or root that plants it, or a note that it does not.

**Trees and wood** (`make_tree.py`, `make_crafting.py`, species specs)

- Every vanilla woodtyped block a vanilla wood has, or the vanilla block reached from ours (boards, planks).
- Every vanilla recipe that names a wood by wildcard, of any type, including construction stages (ship, water wheel) and
  `allowedVariants` forms (`supportbeam-*`): copied, bridged, or accepted with a reason.
- Recipe costs board for board with vanilla's.
- Leaves drop sticks and seeds, saplings grow our generator, resin logs give resin, `combustibleProps` so logs burn and
  make charcoal.

**Ground blocks** (stone, gravel, sand, soil, slabs)

- The vanilla block's material, mining tier, resistance, sounds, `propickable`, falling behaviour (`UnstableFalling`,
  `fallSideways` in the instability world mode) and fertility (rule I4 for slabs).
- `pannable` with a `pannedBlock`, and a `panningDrops` key that matches our code, where vanilla's block is pannable
  (rule I3; `pannable` alone crashes the pan).
- A hoe on soil makes farmland from any code starting with `soil`: a soil slab must not turn into full-height farmland.
- Held-block fields (`heldTp*` animations, hand transforms) for blocks a player carries.

**Creatures** (`tools/birds` generators)

- Server behaviours include `harvestable` holding the drops (a knife harvest, and the handbook lists the loot); top-level
  `drops` empty, like vanilla's animals (rule I5).
- Tags include `huntable` (and `trappable` where small enough).
- Drops scale with body size; vanilla items (feathers, poultry) so arrows and meals work.
- A creature item for every code and form (creative spawner), a corpse that lasts long enough to harvest, a `hurt`
  animation and sound.
- Predator diets and spawn rules in vanilla name vanilla prey by wildcard: add ours where it matters.

## Handbook and story

The setting: the real West Coast at its real size, about a hundred years after people. Towns are ruins, roads are cracked and
grassed over, the forest is back, and so are the animals. Nobody is left to farm, mow, log or shoot. Vanilla's survival,
monsters and lore stay as they are. Every text a player reads keeps to that (rule H4): no farmers, hunters, hikers, highways
with traffic, parks or laws in the present tense. "Since the mills stopped" is right, "popular with anglers" is not.

- **Name** in vanilla's form (kind first, variant in brackets or after it), a **description** of one or two plain sentences as
  vanilla's items have: what it is, where it grows, what it is good for (rule H1). The zoo's signs and statues are props: a name is enough.
- **A note in the handbook** (`block-handbooktext-<code>`, `item-handbooktext-<code>`) when the use cannot be guessed from the
  recipes and drops that the page already lists, such as barren berry bushes, resin logs, seeds that are eaten.
- **Guides** (`config/handbook/*.json`): "Real World: the West Coast" in the base mod, "Wild Foods and Plants of the West
  Coast" in the asset pack. Links in them must lead to a page that exists (rule H3): the first variant in the creative tabs.
- **Texts come from their generators** where there is one: `about` in a tree's spec, `journal` in a bird's tuning file, the `lang`
  functions in `tools/assets/fauna/*.py`. The rest is in `lang/parts/handbook.json`.
- **Food categories** are the game's own: Fruit, Vegetable, Protein, Grain, Dairy (rule H5). "Meat" is none of them, and one such word in one
  animal's `creatureDiet` broke every page of the handbook (the pond turtle's, 2026-12-14 to 12-18).

`tools/assets/handbookcheck.py` checks H1 to H5 (validate.py runs it). `tools/clientrig/scenarios/asset-handbook.yaml` has the running game
build every page of ours and lay out every grid recipe that takes or makes something of ours in a crafting grid, to see that the
game finds that recipe and not another.

Two wildcards in one ingredient's code do not go with `allowedVariants`: the game takes everything from the first `*` on as the variant, so
`logsection-placed-*-*` with `allowedVariants: ["redwood"]` matches nothing. Write the second part out (`-ne-ud`).

## In-game check

The automatic rules cannot run the game. For a new kind of asset, add a rig scenario that places it, uses each tool on it
(knife, scythe, shovel, hoe, pan, propick), eats it, crafts with it, and opens its handbook page; follow the style scenarios
in `tools/clientrig/scenarios/`.

## Audit of 2026-12-12

Reports (scratchpad, not in the repository): plants, trees, ground, birds. Rule I1 to I8 findings that are known and not yet
fixed are listed under `todo` in `tools/assets/integration-allow.json` and printed by validate.py as notes (none are open now).

| Area | Finding | Status |
|---|---|---|
| Fruiting bushes | Knife on a wild bush threw on the server (no `cuttingBlockCode`) | Fixed: cuttings grow the vanilla bush |
| Fruiting bushes | No farming; strawberry, cranberry, currants, cloudberry, beautyberry unobtainable in Real World worlds (vanilla bush patches removed) | Fixed: `UnderstoryPass.ReplacedVanilla` now drops only vanilla's blueberry, blackberry and raspberry patches (our thickets stand in for those); currants, wild strawberry and cranberry keep vanilla's patches and limits; cloudberry and beautyberry (not West Coast plants) and other absent vanilla plants are dropped, see docs/VEGETATION.md "Vanilla's own patches". Rule I8 checks every dropped fruit has a cutting of ours. Farmable with knife cuttings, like vanilla's |
| Grass, beargrass, rush | Fixed: scythe patch (verified, bfcc6dd); grasses are now cuttable like vanilla's tall grass (`tallgrass` variant group, `eaten` stubble regrows in 200 hours). Beargrass, a single tuft, is removed by a cut (accepted); rush and sedge regrow from their harvested states already |
| Plants | Flower pots and planters: fixed (`plantContainable`). Open: animal and butterfly spawn rules (`flower-*`, `fern-*`, and `leaves-*` for bear, pig and sheep) and the wreath recipe ignore our plants and leaves | X |
| Camas, wapato, acorn | Not usable in meals or pies; camas and wapato cannot be replanted (only a code comment about a dropped flower block, no design reason) | Fixed: raw camas and wapato go into meals and pies (bfcc6dd), and plant again with sneak + right-click (`ItemWildRoot`, as vanilla's cattail root); roasted acorns have meal and pie props |
| Trees | Harvested resin log keeps its full-resin shape (dead `*ByType` key in make_tree.py) | Fixed: `logresin-resinharvested-*` |
| Trees | Windmill sail recipe not copied (`supportbeam-*` with `allowedVariants`) | Fixed: make_crafting.py copies it |
| Trees | Sailing ship and water wheel cannot be built from our wood (construction stages) | Fixed: our log and log section craft 1:1 into `game:log-placed-<productWood>-ud`, our beam into `game:supportbeam-<productWood>` (the water wheel still takes only vanilla's beam woods, as in vanilla) |
| Trees | Arm wraps not copied; no cypress or walnut amulet stand-ins; fence gate costs twice vanilla's boards; no snow-covered fences | Fixed: arm wraps copied; cedars and western juniper stand in for cypress (walnut has no Oregon equivalent); 2 planks make 4 gates; `woodenfencesnow.json` per species |
| Base slabs | Sand, gravel and wet sand slabs not pannable; hoe makes full farmland on soil slabs; no `propickable` on rock slabs; sand, gravel and muddy gravel slabs do not fall | Fixed: pannable (with a `pan.json` patch for their drops), the hoe leaves slabs alone, rock slabs prospectable, the slabs fall like vanilla's sand and gravel (checked in game with `/rw placeqa fall`), snow on soil and forest-floor slabs |
| Play style | The Real World play style did not set Survive and Build's gameplay settings: vanilla reads `allowFallingBlocks` with a default of false where a world lacks it, and the prospecting node search defaults to off (Survive and Build: 6 blocks) | Fixed: worldconfig.json sets them as Survive and Build does (new worlds only) |
| Pumice, cinder | No sideways falling in the instability mode; no held-block fields | Fixed (e51ad71): vanilla gravel's held animations, rockslide sound, sideways-falling patch |
| Birds | No `harvestable` behaviour, no `huntable` tag, no creature items, 25 s corpse, small drops | Fixed (fd34ecb): knife-harvested corpse with drops scaled from the chicken, `huntable`, small-trap sizes, creature items. Corpse time fixed (a8ebe44): a corpse lies at least 25 s, up to 3 minutes while a player is within 48 m |
