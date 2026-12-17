# Photo review: less common broadleaves (tanoak, blackoak, chinquapin, myrtle, aspen, vinemaple, willow)

2026-12-05. Second pass, this time against real photographs (Wikimedia Commons). The first pass is `broadleaf-less-common.md` (written-sheet review). No asset was edited; no game was run (existing shots from rig5 `species-broadleafb-all` and rig6 `species-broadleafb-evergreens` were enough).

Photos and montages are kept in `reference/photos/<species>/` (gitignored, never `git add`; each folder has `SOURCES.md` with file, Commons URL, author, licence). Every montage is `reference/photos/<species>/<species>-compare.jpg` and holds: two photos, the in-game lineup (young/mature/old), the offline treepreview (side and top views, 1 m grid), photo bark next to our `bark.png` tiled 3x3 at 8x, `bark-h`, planks/debarked/trunk-end, photo leaf next to our three leaf textures tinted to the in-game crown colour, and (where a photo exists) autumn photo next to the season shot.

Hex values below are sampled from the photos (crops of the bark, leaf, crown; "p10/p90" = 10th/90th percentile by brightness) and are lighting-dependent: use them as hue and value targets, not exact fills. In-game crown colours were measured on rig5/rig6 lineups.

## Summary

| Species | Verdict | Biggest problems |
|---|---|---|
| tanoak | minor fixes | old tree is a cone (real old tanoak is a broad dense dome); bark is reddish with vertical stripes, real is grey-brown plated; crown hue slightly too clean/cool |
| blackoak | minor fixes | old tree outline is a pointed triangle over a bare pole, real is a wide dome on a forked trunk; bark lozenges should be rectangular checks; leaf green a little bright |
| chinquapin | needs fixes | bark colour wrong (photos: dark grey-brown, low contrast; ours red-brown with bright stripes); mature/old stay a thin spire with a bare lower half; reads olive like a conifer |
| myrtle | needs fixes | crown is a dark teal cone; photos show a yellow-green rounded multi-stem dome; bark chunky and orange, photos grey-brown and fine |
| aspen | minor fixes | crowns are solid cones 9-12 m wide; photos show narrow open ovals; bark mark pattern repeats visibly per tile; autumn is olive-rust rather than clean gold |
| vinemaple | needs fixes | bark is orange-red with a lime moss band, real stems are green-grey; autumn is a dull uniform dark red, real is scarlet/orange/yellow mix |
| willow | minor fixes | silhouette is a drooping weeping-willow skirt, Pacific/Scouler willow are upright vase-shaped multi-stem shrubs; bark too tan |

## tanoak: minor fixes

Photos: `Notholithocarpus_densoflorus_Purisima_Creek_Preserve_09` (whole tree), `_04` (tree in forest), `Notholithocarpus_densiflorus_bark_Nisene_Marks_6` (bark and trunk), `Purisima_Creek_Preserve_01` and `Lithocarpus_densiflorus_leaves1` (leaf), `kz06` (young leaves). Montage: `reference/photos/tanoak/tanoak-compare.jpg`. No autumn applies (evergreen).

What the photos show:
- Silhouette: tall, usually forked trunk, bare for the lower half in a forest, then a broad, dense, rounded crown with long limbs sweeping out and up. Not a cone at any age; old trees are wider than the mature ones, with several leaders.
- Foliage: dull, slightly grey dark green, hue about 95-105 degrees. Upper leaf `#3c4a30` to `#6b7b54`; the underside flips up often and is buff-cream `#c9c79a` with an orange midrib. Distant crown mean about `#46503c`. New flush yellow-green.
- Bark: on the big Santa Cruz tree pale grey `#cfcac4` plates over dark brown `#2a1e1a` fissures (mean `#6e665f`); other trunks are plain dark grey-brown `#534b48`. Pattern: irregular blocky/checked plates 3-6 cm, broken vertical ridges, lichen/moss `#6c7a48` patches. Burl knobs on forks.

Our state: mature is a rounded dome (rig6 01a left/centre), good. Old (right in 01a, preview 24 m tall, 13 m crown, 759 blocks) is a tall cone. In-game crown mean `#407339`, hue 112-116, clean green; it already separates from the conifers. Bark mean `#5a4030`, vertical wavy ridges with light stripes `#b79a80`, reads reddish-brown and stripey. Leaf: lance shape with 2 px teeth, correct character.

Prioritised fixes:
1. Old crown: make it a wide dome, 18-20 m wide at 24 m (generator `tanoak-old.json`: lower `branchStart` to about 0.25, `branchVerticalAngle` toward horizontal, raise `branchWidthMultiplier`, shorten the leader with a larger trunk `dieAt` so the top is blunt). The mature crown is the right shape; copy its parameters and scale up.
2. Bark: re-base to grey-brown. Dark fissure `#2a1e1a`, plate `#6e665f`, highlight `#9a948c`, few `#6c7a48` moss flecks (about 5%). Replace the continuous vertical stripes with broken ridges: plates 3 px wide by 4-6 px tall, offset every row, fissures 1 px. Keep std 32-38.
3. Crown tint slightly greyer and darker: target in-game mean about `#46603a` (hue 100-105). Either lower the leaf grey mean from 135 to about 120, or keep the map and add a (0.95, 0.97, 0.9) cast.
4. Leaf: tanoak leaves are large and ribbed (parallel side veins every 2 px). Put a 1 px lighter midrib line and 2-3 px pale-buff `#c9c79a` leaves (flipped undersides, about 8%) among the green ones for the character the photos show.
5. Planks `#a2734c` and debarked `#dcbe94`: fine (tanoak wood is pale reddish brown).

## blackoak: minor fixes

Photos: `Quercus_kelloggii_2` (whole tree, gold autumn), `Quercus_kelloggii_tree_in_situ_Briones_Preserve_11` (spreading limbs), `Quercus_kelloggii_Las_Trampas`, `bark_Briones_Preserve_1` (bark), `..._Calistoga..._1_(49093363746)` (glossy leaf), `kz01` (leaf cluster), `leaves_Briones_Preserve_9`, `Fall_in_yosemite2` and `San_Gabriel_Mountains` (autumn). Montage: `reference/photos/blackoak/blackoak-compare.jpg`. The pink spring flush: no suitable photo found on Commons in this pass (the Briones leaves photo shows only a few red-tipped new leaves); see note at the end.

What the photos show:
- Silhouette: short, thick trunk that forks low (at about a quarter of the height) into 2-3 heavy leaders, then a wide rounded-to-flat-topped dome with big crooked horizontal limbs; crown wider than tall in the open (about 1.1-1.3:1). Dark trunk `#21130a` to `#2a2018`.
- Bark: dark brown to near black, broken into small rectangular checks (about 3-5 cm), grey lichen `#8c8c7a` on some trees (Briones trunk mean `#7d6e5d` is the lichened extreme, not typical).
- Leaf: large, deeply 7-lobed, bristle-tipped, glossy dark green above `#285f28` (p10 `#183f0a`, highlights `#639e64`), paler yellow-green beneath. Autumn: yellow-gold `#ab8e42` and `#e2b85a` with brown `#67560e` and some orange.

Our state: mature is a good dome (614 blocks, 17 m crown). Old is 21 m tall, 22 m wide but the preview side view is a pointed triangle with a bare trunk and the rig5 02a old tree reads as a tall ovoid with a stick on top; the real silhouette has a flat or round top and the heavy limbs show. Bark mean `#3b2b20` is the right dark value; pattern is lozenges/diamonds (vertical diamond furrows) which is close to the oak check pattern but too regular and too long. In-game crown `#4f7119`, lime-yellow, brighter than the photo leaves. October shot: gold/orange/brown, correct family.

Prioritised fixes:
1. Old crown top: remove the cone. Trunk 0 `dieAt` larger (the leader stops early), `branchVerticalAngle` nearer horizontal, add a second leader (fork at 0.25-0.3 height). Target flat-topped, 24-26 m wide, 20-22 m tall. Mature fine, but also truncate its leader.
2. Bark: change lozenges to rectangular checks: columns 3-4 px wide, 4-5 px tall plates, 1 px dark gaps `#150d08`, plate `#3b2b20` with highlight `#6a584a`, a few `#7a7a6a` lichen pixels (2%) on ridge tops. Keep mean about 50-60.
3. Leaf grey mean 125 to about 112 (darker glossy green; photo p50 `#285f28`) or a cast (0.92, 0.95, 0.9); target in-game crown about `#456a22`. Keep lobed bristles; add 1 px pale `#8fb878` highlight pixels at lobe tips.
4. Autumn is good; add some red-brown `#8a4a1a` (the oak map already gives it). No change needed.
5. Spring flush: not verified against photo; if wanted, the Briones leaf photo shows red-pink `#c9604a` leaf tips; a seasonal map cannot do per-leaf tips, so skip.

## chinquapin: needs fixes

Photos: `Castanopsis_Chrysophylla_(Chinquapin),_Detroit,_Santiam,_Oregon,_1920 NARA 299127` (open-grown Oregon tree), `Chrysolepis_chrysophylla_Mount_Tam_Blithedale_Ridge_Road_14` and `_10` (crowns), `Henry_Cowell_Redwoods_19` (foliage), `foliage_and_fruit_Big_Basin` (leaf and burr), `bark_Mount_Tam_Blithedale_Ridge_Road_2` and `bark_and_foliage_Big_Basin` (bark). Montage: `reference/photos/chinquapin/chinquapin-compare.jpg`.

What the photos show:
- Silhouette: the 1920 Oregon photo is a dense, pyramidal to ovoid tree with foliage nearly to the ground and a pointed-to-rounded top; the California shots are broad, rounded, multi-stem and shrubby. So a cone is right for a young or open-grown tree, but mature and old trees in the mixed-conifer stands are oval with a rounded top, not a spire. The crown is dense and full: leaves cluster in tufts at branch ends.
- Leaf: lance, 7-12 cm, entire, glossy yellow-green above `#7a9a2a` (highlights `#b9c36d`), dull golden-brown scaly beneath `#715911`; foliage often shows gold and rusty `#b07a28` as the undersides flip. Burrs (spiny `#c8c030` balls).
- Bark: dark grey-brown `#2c2b27` to `#4a4235`, low contrast, deeply furrowed with broad scaly ridges. No red, no pale stripes.

Our state: lineup 03a rig6 shows an olive-gold tall tree (in-game crown mean `#545e39`, hue about 70-85). It is distinct from the conifers by colour only slightly (olive vs dark olive) and its outline is the cone of the old one (30 m, 16 m crown wide, 865 blocks, preview a thin spire on a long bare pole); mature is a small cone (21 m, 14 m crown, 480 blocks) with the lower 8 m bare. Bark mean `#592a2a`-ish reddish with a high-contrast set of light vertical bands `#b08868`; reads as a striped red tree, not like the photo. Leaf: narrow lances, right shape and size; tint pale olive.

Prioritised fixes:
1. Bark: dark grey-brown, low contrast. Ridge `#4a4235`, mid `#352f28`, furrow `#1c1814`, rare ridge highlight `#6a6154`. Broad ridges 3-5 px wide, broken every 6-10 px, with 1 px diagonal scale cuts. Drop the red and the light stripes. Pattern similar to Douglas-fir bark but greyer and flatter.
2. Crown mass: foliage should start lower and be denser. Mature: `branchStart` about 0.25 (crown from a quarter of the height), more and shorter branches, target 11-12 m crown wide at 18-20 m. Old: round the top (larger trunk `dieAt`, `branchVerticalAngle` flatter at the top) to an ovoid 16-18 m wide rather than a cone; 30 m is the extreme top of the range, prefer 24-26 m.
3. Colour: the photo leaves are a warmer, clearer yellow-green than the conifers (`#7a9a2a` against conifer `#3b4a2a`). Raise brightness: grey mean 125 to 135 and keep the gold cast (1.18, 1.06, 0.72) so the in-game crown reads about `#78903a`. Switch season map to `seasonalOlive` if it is still `seasonalNeedles` (the blocktype leaves.json still says `climatePlantTint` + `seasonalNeedles`).
4. Leaf detail: add the 1-2 px rusty-gold `#b07a28`-equivalent bright flecks (grey 210+ after cast) for the flipped undersides, about 8% of leaf pixels.
5. Planks `#a78054`, debarked `#e1c99e`: fine.

## myrtle: needs fixes

Photos: `Umbellularia_californica_Grizzly_peak_open_form_6` (open-grown), `Grizzly_peak_dense_foliage_7`, `Mt_Tam_Blithedale_Ridge_Road_1`, `whole_tree_Wildcat_Canyon_preserve_3` (limbs), `trunk_and_bark_Briones_Preserve_6` (bark), `Umbellularia_californica_04` (leaf, flowers). Montage: `reference/photos/myrtle/myrtle-compare.jpg`. These are California bay laurel; Oregon myrtle is the same species.

What the photos show:
- Silhouette: a dense rounded dome, as wide as tall or wider when open-grown, often multi-stem from a low fork with smooth crooked limbs; in woods a tall slender trunk with a smaller crown. Never a cone.
- Leaf: lance-elliptic, glossy, olive yellow-green `#5d6a2a` (mean `#5e603f` in the crown, lit leaves `#9ab046`, p90 `#b7b23c`), pale yellow-green flower umbels `#d8d060`; the crown reads as olive-green, not blue.
- Bark: thin, nearly smooth to finely scaly, grey-brown `#4e4a44` (mean `#5f6b7b` with blue-grey lichen `#8a9aa0`, dark moss `#4a5a30`); reddish-brown showing where it flakes. Limbs dark grey-brown `#3a3430`.

Our state: rig6 02a shows two very dark teal-green cones (crown mean `#355025`, hue about 100-125, value 0.23); the old tree at 26 m, 20 m wide is a tall cone. Dark teal reads as a spruce or cypress in the lineup, nothing like the olive dome. Bark: mean `#583d2c`, chunky braided plates with orange highlights `#c0805a`; more like madrone or redwood than the fine grey-brown myrtle bark. Leaf: lance leaves with a pale rim, fine.

Prioritised fixes:
1. Colour: the previous review's "blue-green" target is not supported by the photos. Aim for an olive yellow-green, darker than the other broadleaves but warm: in-game crown about `#566a2a` with highlights `#80983a`. Use `climatePlantTint` + `seasonalOlive` (or keep `climateDarkerPlantTint` and lift the grey mean to about 120 and the cast to (1.05, 1.0, 0.8)); drop any blue cast.
2. Crown form: rounded dome. Mature 14-15 m wide at 16-17 m tall is acceptable but the shape must be round: `branchVerticalAngle` nearer horizontal, `branchStart` about 0.3, blunt top (no leader). Old: 20-22 m tall and 20-24 m wide dome (currently 26 m tall, 20 m wide cone); fork the trunk at 0.2 height into 2-3 leaders.
3. Bark: finer and greyer. Base `#4e4a44`, plate `#645a50`, dark cuts `#2a2622`; fine vertical scales 2 px wide by 3-4 px tall; a faint reddish-brown `#7a5a44` in 10% of the cuts only; 3-4 lichen pixels `#8a9aa0`. Drop the bright orange `#c0805a`.
4. Leaf cover small1/small2 are 41-43%, thinner than the others; photo crown is dense. Raise to 52-55% (one extra layer of leaves) so the dome reads solid.
5. Planks `#a48455`: the golden myrtlewood is right.

## aspen: minor fixes

Photos: `Aspen_woods_Convict_Lake_inlet` (stand), `Populus_tremuloides_1` (whole crown in autumn), `Aspens_(Populus_tremuloides)_during_autumn`, `Golden_Gate_Aspen_Oct_16` (autumn stand), `Bark_close-up_-_American_Aspen` (bark), `Populus_tremuloides_graffiti_on_bark_2` (old, dark bark), `Populus_tremuloidesLeaves` (fallen leaves). Montage: `reference/photos/aspen/aspen-compare.jpg`. The photos are Rocky Mountain and Sierra aspens; the Oregon form (Cascades east side, Steens, Wallowas) is the same.

What the photos show:
- Silhouette: slender straight white boles, bare for two thirds or more of their height, with a small narrow oval crown (crown width about 0.25-0.35 of the height), open and twiggy, with leaves in loose clusters on fine branches. Stands are dense: many thin trunks close together, lots of white.
- Bark: chalky grey-white `#a6a79f` to `#dde2e5` (a cool neutral, not green or cream), with black-brown `#151515` eye and chevron scars at branch scars, 4-8 cm, and many tiny 1 px dark flecks. Base of old trees turns dark grey `#484445` and furrowed (graffiti photo).
- Leaf: rounded-triangular with a short tip, fine-toothed, flat on a long petiole (the quaking). Summer green `#6f9a38`; autumn clean yellow-gold: mean `#9f9367`, lit `#e0b83a`, p90 `#f1d687`, with a little orange `#d98a2a` and almost no red.

Our state: bark mean `#c4cbb2`, a faintly green cream with black dashes; the 3x3 montage shows the mark pattern repeating identically every tile (the same marks at the same places), which will show as a grid on a long trunk; `bark-h` has too few marks. Crowns: preview mature 19 m tall, 9 m wide, 205 blocks, old 25 m / 12 m / 403; shapes are solid cones (rig5 05a: dense green cones on short white trunks). Real crowns are narrower, open ovals starting high. Autumn (05s): olive-gold with rust, mixed with a dull olive `#8a7a2a`; in the photos the colour is a clean bright yellow.

Prioritised fixes:
1. Crown: narrow and oval, not conical. Mature: crown 5-6 m wide at 19 m (now 9 m), starting at 55-60% of the height (`branchStart` about 0.5), short steep-ish branches (`branchVerticalAngle` about 1.2), blunt top. Old: 7-8 m wide at 25 m. Keep the block count lowish (150-200 mature) but spread: fewer leaf blocks near the trunk, a gap between the white bole and the crown. Young 10-13 m crown about 3 m wide.
2. Bark: neutral and less repetitive. Base `#c9cdc4` with cool pale `#dde2e5` bands and `#a6a79f` shading (remove the green/yellow tinge; mean about `#c2c6bf`). Marks: more of them, irregular: 6-8 chevron/eye marks (3-4 px wide, 2 px tall, `#1a1a1a`) at different offsets per row, plus about 30 single-pixel flecks `#4a4a4a`; make the tile non-repeating by seeding marks across the full 32x32 with no mirror. Give `bark-h` its own seed.
3. Autumn: swap to a cleaner yellow: in the October shot target `#e0b83a` main with `#d98a2a` accents. If `seasonalBirch` gives olive tones, test `seasonalLarch` or `seasonalMaple` yellow stage; check with one render (the aspen stand in the photo is nearly monochrome yellow).
4. Leaf: add the pointed tip and one lighter 1 px midrib; slightly lighter grey (mean 130) so the summer crown reads a fresher `#6f9a38`; the current in-game crown `#5a7046` is grey-olive.
5. Wood/planks: cream `#cdb98e`, correct.

## vinemaple: needs fixes

Photos: `Vine_Maple_in_Longmire` and `Vine_Maple_at_Ohanapecosh` (growth form), `Vine_maple_(Acer_circinatum)_4347` (stems), `Acer_circinatum_9468` and `Vine_Maple_(Acer_circinatum)_3049` (leaf), `Acer_circinatum_kz01` (young leaf and flower), `Autumn_vine_maple_(d9d782...)`, `(eb0b50...)` and `Vine_Maple_Fall_Color_Detail-Mt_Hood` (autumn). Montage: `reference/photos/vinemaple/vinemaple-compare.jpg`.

What the photos show:
- Silhouette: an understory multi-stem tree to 6-8 m, stems curving and leaning out, branches in horizontal layers with the leaves held in flat planes; open and airy under the conifers, sprawling. Not a dense hemisphere.
- Stems and bark: smooth, green to grey-green when young `#878f80` (p10 `#444639`), turning grey-brown `#6a5f50` with age; some branches reddish `#7a4a40` on the sunny side. No orange.
- Leaf: 7-9 lobes, matte green `#698845` (p10 `#223515`, p90 `#8aa86a`), toothed, 8-12 cm.
- Autumn: a mix in the same tree: scarlet `#df5040`, orange `#e0762c`, gold `#e8b828`, with some yellow-green `#b8c040`, glowing from the shade. Average sampled around `#cd7c54`.

Our state: bark is `#8a4a2a` orange-red with a pale lime moss band `#9ac08a` down the middle of every tile (mean `#765131`); a loud stripe that repeats along every trunk. Leaf shapes fine, the in-game crown `#5c6d46` is dull. Shape: rig5 06a shows dense, hemispherical green bushes, mature 12 m wide at 8 m, old 11 m at 9 m; solid. October shot (06s): uniform dark red `#8a2a1a` blobs, very dark and flat in value compared with the photos.

Prioritised fixes:
1. Bark: replace the orange-red with grey-green-brown. Base `#6e6a52`, light `#878f80`, dark `#443f33`, fine; moss flecks `#5a7a3a` at about 8% only (not a band); a few `#7a4a40` pixels. Smooth (long 1 px vertical streaks, few furrows). Contrast std about 28-32. This is the top fix.
2. Autumn: more value and variety. The season map should give scarlet, orange and yellow trees in the same stand; if the vanilla maple map is uniform red, add a baked grey variation (lighter leaves, grey 150-170, about 25% of pixels) so that lit leaves read orange-gold. Make sure October is brighter than `#8a2a1a`; a mean near `#cd5a3a` is the target.
3. Form: open and layered. Fewer leaf blocks inside the crown (gaps between layers), 3-4 leaning stems, mature 8-10 m wide at 7 m (now 12 m), old 10 m wide (now 11 m, only 156 blocks so it is not heavy). `branchVerticalAngle` nearer horizontal to make flat tiers.
4. Leaf: the photo's lobes are sharper and the blade is flatter; raise the large leaf cover from 48% to 52-56% and brighten the grey mean (summer `#698845` against in-game `#5c6d46`).
5. Wood: pale cream `#d8c8a0`, fine.

## willow: minor fixes

Photos: `Pac_willow_(Salix_lucida)_4506` (whole shrub-tree), `Salix_lucida_4486` (trunk), `Pac_Willow_5970` (twig), `Salix_scouleriana_(7894197784)` (shrub), `(7894221186)` and `kz01` (leaf), `2015-10-31 Willow with yellow autumn foliage ... Mount Rose Trail, Nevada` (autumn). Montage: `reference/photos/willow/willow-compare.jpg`. Pacific willow (Salix lucida ssp. lasiandra) and Scouler's willow are not weeping willows.

What the photos show:
- Silhouette: an upright, vase-shaped multi-stem shrub-tree, 6-10 m, stems straight and ascending from a thick base, a rounded to oval, fairly open crown; leaves droop slightly but there is no curtain to the ground. Scouler's is a broader, bushier thicket.
- Leaf: Pacific willow long lance, 6-12 cm by 2 cm, glossy green above `#49802d`, grey-white beneath (the crown looks grey-green overall, mean `#5a6c53`); Scouler's leaves broader (obovate, 3-4 cm wide), dull `#4f7f35` with pale `#8a9a7a` underside.
- Bark: dark grey-brown `#343a3a`, deeply furrowed into rough ridges with pale grey tops `#828280`; moss green patches. Twigs yellow-olive `#a0a030` (Pacific) or red-brown (Scouler's).
- Autumn: butter yellow, mean `#987a3b`, lit `#f1d687` (p90), with olive-green remnants.

Our state: leaf texture is the long thin strips (14 x 3 px), good for Pacific willow, tinted a bright lime in-game (`#627051` at the sample point, lineup bright `#4a9a1c`). The lineup 07a shows layered drooping skirts down to the ground on a pyramid mound: that is a weeping willow, which the photos disprove. Old: 13 m tall and 15 m wide. Bark `#55482f` tan-beige with light stripes `#a89870`: too light and brown against the photo's dark grey. Autumn shot: yellow-olive mound, fine in colour.

Prioritised fixes:
1. Silhouette: upright, vase or oval, not a skirt. Mature 8-10 m tall, 5-7 m wide (now 9 m wide), several stems (2-3 trunks with `dieAt` short branches), branches ascending (`branchVerticalAngle` about 0.6-0.8 from vertical rather than drooping), only the leaf-bearing twig tips hanging. Old: 12-13 m tall and 8-9 m wide (now 15 m wide). Remove any `branchDroop` style behaviour that makes the curtain.
2. Bark: dark grey, furrowed. Furrow `#1c1f1e`, plate `#343a3a`, ridge `#6c6c68`, tops `#828280`; some moss `#4a5a32`. Vertical ridges 2-3 px wide, interlacing (diamonds). Currently the beige stripes make it read as a birch.
3. Leaf colour: greyer, paler. Photo crown `#5a6c53` and a silvery underside: use a cast (0.97, 1.0, 0.95) on the grey and raise 15% of leaf pixels to grey 190-205 (flipped undersides) so the crown reads silvery green rather than lime. (Optionally `climateLighterPlantTint`.)
4. Leaf shape: keep lance strips for most; add a few broader leaves (4 px wide) for Scouler's variety, in `leaves-small2`.
5. Autumn: yellow is right; reduce the olive: target `#d8b84a` to `#e8c860`.

## Cross-species notes

- Colour is now broadly separated, but the in-game crowns are all clean mid-greens at hue 100-115. In the photos the broadleaf evergreens are greyer and more olive (tanoak `#46503c`, myrtle `#566a2a`, chinquapin yellow-green `#7a9a2a` lit) and the deciduous ones fresher (aspen `#6f9a38`, vine maple `#698845`). The main lever is the grey mean and the cast per species, not the maps.
- Cone outlines are still the main tell: old tanoak, blackoak, chinquapin, myrtle, and the aspen crowns are all cones in side view. Reference shapes: blackoak and tanoak old broad domes, myrtle dome, aspen narrow oval high, willow and vine maple upright and layered.
- Bark: only aspen's bark matches its photo well in colour. The others should move from warm red-brown to grey-brown: tanoak, chinquapin, myrtle, willow, and vine maple (to grey-green). The Oregon-typical dark checkered black oak bark is right in value.
- Photo coverage gaps: no black oak pink spring flush photo (not found on Commons in this pass); no dark-bark tanoak photo (the available bark photo is a pale lichen-grey tree, other trunks in the same photo are darker); no Oregon-grown myrtle or vine-maple trunk close-up (California and Washington photos used).
