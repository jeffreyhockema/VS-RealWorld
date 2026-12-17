# Turtles, round 1 (new-turtles agent, 2026-12-14)

Two new West Coast turtles for the Asset Pack (brief: FAUNA-2026-12-14.md). Vanilla has no turtles, so the nearest vanilla
yardsticks are the hare (ground animal of similar build height), the raccoon (low quadruped, legs splayed), the bass
(swimmer, texel density at small size) and the chick (hatchling scale). Nothing was taken from Hieronymus's reptiles or
FotSA (no tortoise or sea turtle shapes or textures were opened).

| Species | Entity codes | Real size used | Client size |
|---|---|---|---|
| Mojave desert tortoise (*Gopherus agassizii*) | realworldassets:deserttortoise-adult-{male,female}, deserttortoise-baby-{male,female} | carapace 32 cm male, 27 cm female, 4.8 cm hatchling | 0.4231 / 0.357 / 0.0635 |
| Western pond turtle (*Actinemys marmorata* / *A. pallida*, one entity) | realworldassets:pondturtle-adult-{male,female}, pondturtle-baby-{male,female} | carapace 17 cm male, 16 cm female, 2.8 cm hatchling | 0.2667 / 0.251 / 0.0439 |

## Files

- Generators: tools/assets/fauna/make_turtles.py (shapes, textures, animations), make_turtles_lib.py (box/uv/pack helpers),
  make_turtles_entity.py (entity JSONs, creature item, lang part), make_turtles_sheet.py (offline sheets),
  make_turtles_scenario.py (rig scenario). Re-run in that order, then tools/assets/merge_lang.py.
- Shapes: realworldassets/assets/realworldassets/shapes/entity/animal/reptile/{deserttortoise,pondturtle}-{adult,baby}.json
- Textures: textures/entity/animal/reptile/{deserttortoise,pondturtle}-{adult,baby}.png (2 texels per voxel, 120x128 /
  152x128 / 120x64 / 136x64 px)
- Entities: entities/reptile/{deserttortoise,pondturtle}-{adult,baby}.json; creature item itemtypes/creature/creature-turtles.json
- Lang: lang/parts/turtles.json (merged into en.json by merge_lang.py; en.json not committed by me)
- Rig scenario: tools/clientrig/scenarios/fauna-turtles.yaml (8 plots on the open Newport test strip: hare yardstick, each
  adult sex and hatchling on land, pond turtle in a 5x3 pool)

## Build

- **Shells**: thin tiers on a superellipse profile (dome(): each tier's half length and width (1 - t^p)^(1/p) at its mid
  height, every step one texel or more), so the side outline arches in small even steps; the wide tiers have cut corners (a
  narrower full-length box beside the full-width core), the marginal tier stops short at the front so the next overhangs the
  head. Tortoise: six tiers, p 2.6, high dome (5.35 voxels over 11.5 long), gular projection under the chin (adults). Pond
  turtle: five tiers, p 2.0, low (about 2.8 over 9.5).
- **Skins** are painted in 3D: every texel is placed at its rest position and coloured by a scute map (vertebral and costal
  scutes from the plan projection, marginals by azimuth), with crisp one-texel seams. Tortoise: tan-brown scutes, paler
  areolae, two growth-ring lines per scute, light wear; big overlapping scales on the flattened forelegs, stumpy elephantine
  hind feet, pale grey-brown head with a dark eye ring. Pond turtle: dark olive-brown scutes with fine radiating paler flecks,
  yellow-olive head with a dark reticulation, yellow jaw and throat, ochre reticulated limbs, dark blotched plastron.
- **Eyes**: two texels wide and one high, a black pupil in front of a dark amber iris, in a one-texel rim of dark skin.
- **Animations** (12 animated elements each): walk, run (diagonal gait), idle, hide (head and limbs drawn into the shell,
  shell drops onto the plastron; held), sleep (hidden plus breathing), eat, swim and swimfast (limbs out, sweeping), bask
  (neck up, hind legs stretched back), hurt, die.
- **AI**: tortoise wanders very slowly (0.0022), eats, sleeps at night, and withdraws (fleeentity at 0.0004 with the hide
  animation) when a player, wolf, fox, coyote, cougar, bear, hyena or raccoon comes within 4 blocks. Pond turtle withdraws on
  land at 2 blocks, otherwise heads for water (the Asset Pack's pinnipedtosea task) and flees by swimming, hauls out to bask
  (pinnipedhaulout, low chance), basks 8-18 h unless a player is within 10 blocks, sleeps 21-6 h, wanders in water and rarely
  on land.
- **Drops** (adults only, vanilla items): tortoise 1 raw red meat + 2 tiny bones; pond turtle 0.4 raw red meat + 1 tiny bone.
  Dead bodies decay to game:carcass-tiny. Hatchlings drop nothing and grow up (tortoise 1440 h, pond turtle 960 h). No
  breeding task (reptiles; numbers come from spawning).
- **Sounds**: vanilla only, quiet hisses (game:effect/extinguish, pitched) for hurt and death; no idle sounds.
- **Spawn conditions** (in the entity JSON, before the coordinator's Wildlife rows): tortoise on air/tall grass, 14-30 °C,
  rain 0-0.3, forest under 0.15; pond turtle inside still water and realworld river water, 6-24 °C, rain 0.2-1.0, groups of
  1-3.

## Sheets (offline)

reference/photos/graphics/turtles/r1/batch5/ (current: batch 3 after the run 4 verdict; batch4 is what run 4 showed):
`_contact.png`, `deserttortoise-{male,female,hatchling}.png`, `pondturtle-{male,female,hatchling}.png`. Each: ours at real
size at the same pixels per block as vanilla | hare | raccoon or bass (chick for hatchlings) | reference photo | ours close up.
Reference photos and sources.txt: reference/photos/graphics/turtles/photos/ (PD, CC0, CC BY, CC BY-SA; untracked).

stylecheck entity (vd, 0 = vanilla), batch 2: deserttortoise-adult 9.3, deserttortoise-baby 10.4, pondturtle-adult 11.3,
pondturtle-baby 10.4; all "ok" (in vanilla's bands). validate.py: no errors or warnings for the turtle files.
assetcheck.py: all four textures referenced (shape, entity, creature item); colour maps untouched (40/40).

## In game

- **Run 1** (20261214-233310-60863-fauna-turtles, before the checklist pass): reference/photos/graphics/turtles/r1-game-1,
  grade crops in r1-game-1/grade/. shotcheck 6 pass, 5 fail: the hare yardstick never appeared (game:hare-european is shut
  out of the world by Wildlife.cs as not from here, so spawnat does nothing; now the vanilla black-tailed jackrabbit,
  hare-jackblack), the hatchlings sat low in the frame (the camera eye is 2.22 over the floor, not 2.1; measured from the
  adults' offsets), the pond hatchling too small (fov 4 to 2.5), and the pool shots missed the turtle (without its AI it
  sinks to the pool floor a block down; the water poses now aim half a block under the floor with fov 14). Seen in the crops:
  the four-slab shell read as stacked bricks with near-black seams, the pond shell near-black on sand, the eyes 2 x 2 holes:
  all fixed offline since (dome tiers, seams, eyes, a lighter pond shell).
- **Run 2** (20261215-021036-16871-fauna-turtles, after the checklist pass): reference/photos/graphics/turtles/r1-game-2,
  grade crops with run 1 beside them in r1-game-2/grade/. shotcheck 8 pass, 3 fail: the jackrabbit yardstick missing too
  (the first subject of a run often never shows, new-mustelids' finding; so run 1's hare was most likely that, not the
  shut-out), and the pool shots: the turtle lay on the pool floor, visible but under 3 % of the frame at fov 14. The domed
  stack reads as a dome now; the pond shell still near-black on sand (lightened another step since).
- **Run 3** (20261215-030925-55537-fauna-turtles): reference/photos/graphics/turtles/r1-game-3, grade crops (run 2 beside)
  in r1-game-3/grade/. shotcheck 5 pass, 6 fail. Coordinator's verdict: tortoise male 3/4 front about 3.5 (head and elephantine
  forelegs good; the carapace a 4-step ziggurat, checklist 10), tortoise female side the same, pond female side about 3 (a dark
  slab, black-cube feet, a stick neck). My own read agrees (tortoise 3.5, pond turtle 3). Shot failures, with what chat.txt
  shows: with eye 2.29 assumed every subject sat high (the adults' frame centre at 66 %, 52 %, 43 % over runs 1-3 with
  2.1, 2.22, 2.29: 2.22 is this plot pattern's eye); the hatchlings at fov 4 and 2.5 from the hover were specks or missing;
  the pond male shots lost the subject (a killed corpse left at the centre; the next spawn pushed out); the pool side shot
  empty and the 3/4 one showing two turtles (the corpse again).
- **Batch 2 (offline, not yet run):** carapaces rebuilt as a domed stack (base, middle tier one texel in at the sides, cap
  0.75 in; ledges painted in the side colour; thin flare plates for the marginals over the neck and tail on the tortoise;
  long front cuts round the pond turtle's front corners; the pond shell lower, 3.65 top); the pond shell lifted to the
  tortoise's value with denser pale flecks; pond feet as wide flat paddles (2.0 x 2.0-2.2) with a dark web rim and claws, the
  neck thicker (2.1 wide) with yellowish speckle. Sheets: reference/photos/graphics/turtles/r1/batch4/. Scenario: own plot
  builder (make_turtles_scenario.py), hover eye 2.22, a pit camera for the hatchlings (eye 0.95, 2.5 away), corpses removed
  between poses (the WorldEdit purge, down into the pool on the pool plot, the water set again), freeze 0.1 s, the pool shots at about 52 degrees on the pool floor.

- **Run 4** (20261215-045027-30843-fauna-turtles): reference/photos/graphics/turtles/r1-game-4, grade crops (run 3 beside)
  in r1-game-4/grade/. shotcheck 9 pass, 2 fail (pond hatchling cut at the top; pool 3/4 "too small"). Coordinator: tortoise
  about 3.75 (the domed stack works; steps still show at 3/4; a plain cube head), pond turtle about 3.25 (better shape; still
  near-black, flecks barely show). My read: the same. Both pool shots in fact hold the turtle, centred on the pool floor
  (bot/turtles-08-*.png): the 3/4 one fails shotcheck only on contrast, dark turtle on dark granite under water.
  Measured value: the lit shell top in game is about 0.56 of its texture value for both species (tortoise texture lum 119,
  game 67; pond texture 125, game 43-49), and both sit at 0.32-0.36 of the plate's sand. The pond plots' sand was itself 121-133
  against the tortoise plots' 210: the light fell through the run (the rig's time drift, fixed in c323302a), which is most of
  why the pond turtle read so much darker than the tortoise.
- **Batch 3 (offline, not yet run):** ledge tops at 0.74 of the side value (FAUNA brief, ledge colour); the tortoise head's top
  front edge cut one texel (a crown on a lower head block, the crown darker), so it steps down to the beak; the pond shell
  lifted again (scute #958b64, a step above the tortoise's texture) with denser, brighter flecks (mixed 0.8); every face 2 px
  clear of the texture border (atlas bleed). Scenario: pit eye 0.90 (hatchlings framed high with 0.95), a sand floor under the
  pool, the pool shots at fov 6. Sheets: reference/photos/graphics/turtles/r1/batch5/. stylecheck all ok: tortoise 8.6 / 10.3,
  pond 11.7 / 10.8.
- **Run 5** (20261215-060048-27129-fauna-turtles): reference/photos/graphics/turtles/r1-game-5. Coordinator: tortoise about
  3.75 (the steps still read as a ziggurat; the pale-centred scutes good), pond turtle 3.4 ashore, 3.4 in water (the shell
  still dark and plain, limbs near-black slabs).
- **Hatchling density (FAUNA brief item 11):** the hatchlings were the adult texel grid on a scaled rig, 500 and 714 texels per
  block against the young cap of 320. They are now built on a scaled rig (0.5 tortoise, 0.4 pond) with every side snapped to
  whole texels, painted on a coarser scute map (3 vertebrals, 3 costals, 12 marginals), one-texel eyes and no mouth or
  nostril marks; densitycheck clean (no turtle lines), real sizes, hitboxes and camera framing unchanged.
- **Batch 4 (offline, run 6):** tortoise carapace two levels (a wide rim tier and a top tier whose ends sit 0.9 lower, so the
  side still slopes down front and back), ledge tops at 0.65 of the side; snout one voxel shorter and lower with the beak's
  dark mouth line at the corner; foreleg scales paler than the shell (#b49c78). Pond turtle: carapace lifted about two value
  steps toward olive-brown (#a3946a) with dark seams kept, fine dark reticulation between the flecks, 3-4 pale yellow head
  flecks, limbs lifted a step, hands and feet narrowed to 1.5 x 1.0 with a paler toe row and two dark claw texels at the tip.
  Checks: shapecheck clean, densitycheck no turtle lines, stylecheck all ok (tortoise 8.9 / 14.4, pond 12.2 / 13.6).
- **Run 6** (20261215-070913-52376-fauna-turtles): reference/photos/graphics/turtles/r1-game-6, shotcheck 11/11, 0 exceptions.
  Coordinator: tortoise male 3.6 (down from 3.75: the two-tier shell read as a crate on a crate, the lower tier's front a porch
  step; scutes and colour right, the snout taper helps), pond turtle 3.4 (the carapace a one-texel checker of three greens, the
  head a pale olive block), pond hatchling 3.2 (the eye a black square, the tail a long stick).
- **Batch 5 (offline, run 7).** Sheets and overlay: reference/photos/graphics/turtles/r1/batch6/ (all.png, flat-*.png,
  overlay-tortoise-side.png).
  - Tortoise dome, outline first (methodology review 5). The profile was traced from a public-domain low side photo
    (photos/deserttortoise_side2.jpg, Commons "Desert Tortoise3 (6215057441)"). Height above the ground (plastron at 0, top at 1)
    against the position along the shell from rear (0) to front (1):

    | Position (rear 0, front 1) | 0.015 | 0.076 | 0.15 | 0.23 | 0.38 | 0.53 | 0.68 | 0.83 | 0.95 | 1.0 |
    |---|---|---|---|---|---|---|---|---|---|---|
    | Height | 0.47 | 0.71 | 0.84 | 0.91 | 0.98 | 1.0 | 0.99 | 0.94 | 0.84 | 0.78 |

    The photo is a little three-quarter front, so the front end reads high; I used about 0.65 there (photos/deserttortoise_side.jpg
    gives 0.54 from behind).
    Three tiers now: base 100 %, middle 80 % (4.5-14.0, half width 0.78 W), top 50 % (6.2-12.2, half width 0.5 W).
    - Each tier is inset on all four sides and each is thinner than the one below: 2.9, 1.0 and 0.8 voxels.
    - Each tier's longer, narrower box sits one texel lower.
    - The top tier's corners are cut by 1 voxel.
    - In the flat-colour side render the outline steps in seven runs from the rear marginal (4.0) to the top (6.35), within about
      half a voxel of the traced curve except at the front.
    - The flare plates are gone.
    - Every ledge top (all boxes except the top one) is painted at LEDGE_K 0.74 of its side's texture value.
    - The head opening is painted on the lower part of the rim front only.
  - Pond carapace:
    - An even olive-brown ground (#9c8c62).
    - The pale flecks and the reticulation are gone, and the grain is halved.
    - Every seam is a shade darker; a dark seam only in broken runs.
    - A few dark rays and specks near each scute's seams.
    - Measured: 15 % dark texels (under 0.8 of the ground) on the visible shell. The seams alone had been 40-50 % at 2 texels a
      voxel, which was the checker.
  - Pond head: darker olive (#6c663f), a lighter dark net, pale yellow single-texel flecks on the sides above the cheek mark (the
    pale jaw, kept).
  - Hatchlings:
    - The eye is one texel at 0.55 of the head ground, no black, no darkened rim.
    - The pond hatchling's tail is 3.0 voxels, 0.3 of the 10-voxel shell.
    - Its shell is paler (#a09268) and keeled: tiers 7, 5 and 3 texels wide on its coarse grid, the cap a ridge down the middle.
  - Tortoise hands: 1.0 high (was 0.75, which drew 1.0 of texture, 1.33x in densitycheck).
  - Scenario: a 3.2 s wait after every camera drop and after every spawn, before the shot (Rig notes, provisional).
  - Checks:
    - shapecheck clean; densitycheck 0 findings.
    - stylecheck all ok: tortoise 8.9 / 14.5, pond 10.9 / 13.9.
    - scenariocheck: 12 spawns, 0 unknown.
    - validate and assetcheck: no turtle problems.
- **Run 7** (20261215-083029-46793-fauna-turtles): reference/photos/graphics/turtles/r1-game-7, shotcheck 11/11, 0 exceptions.
  - Coordinator's grades: tortoise 3.75, pond turtle 3.5, pond hatchling 3.4.
  - What worked: the dome reads as a dome (no crate, no porch), the pond shell is calm, and the hatchling eye and tail are right.
  - Still wrong on the tortoise: the base's tall walls with vertical marginal stripes read as a crate side, and the scute seams
    break at every ledge, so the top reads as many busy steps.
  - Still wrong on the pond turtle: it is too dark and uniform (near-black at distance), the head is a block, and the shell stands
    too high.
- **Batch 6 (offline, run 8).** Sheets: reference/photos/graphics/turtles/r1/batch7/ (all.png, tort.png, pond.png,
  overlay-tortoise-side.png).
  - Tortoise shape: the base walls are a quarter lower (0.62 to 0.47 of the shell height, 2.9 to 2.2 voxels). The middle tier
    carries the height (1.7) and is a little longer (4.3-14.4), so the outline stays on the overlay's curve. The rear is closer to
    the curve than before.
  - Tortoise scutes, one pattern draped over the dome (tortoise_cells):
    - Vertebrals and costals are split by planes x = const, so every transverse seam runs straight over tier sides and ledges.
    - The vertebral strip is set by |z| and runs on down the front and back.
    - Each costal's across-coordinate is the unrolled surface distance from the midline (|z| plus the drop from the top), which is
      continuous across the ledges.
    - Marginals are a band 1.5 voxels high round the base, plates 2 voxels wide (3 x 3 texels plus the seam), plain ground and
      no rings.
    - One growth ring per scute (two drew stripes down the tier sides). Ledge tops stay at LEDGE_K.
  - Paint the volume: one value gradient over each shell, +8 % at the top to -12 % at the rim, replacing each box's own side
    gradient (which banded every tier).
  - Pond turtle:
    - Carapace ground lifted 10 % (#ab9a6c), still 15 % dark texels.
    - The adult's top half a voxel lower (3.65 to 3.15) and the plastron a quarter lower: the shell is 0.28 of its length high.
      The literature gives about 0.33-0.36. pondturtle6.jpg is shot from above, so it could not settle the height; the lower top
      follows the in-game read.
    - Head as wide as the neck (2.0), the nose 1 voxel narrower (a wedge), darker olive (#605a36) with the single-texel pale
      flecks.
  - Rig (brief b27ff506): the 3 s waits are gone.
    - Each spawn and its freeze are one 40 ms cmdseq: stoptask on every moving task (the turtles' task ids; by code for the
      jackrabbit), then rmbh taskai, then stopanim on walk, run, swim and swimfast.
    - `/entity locateg` logs the animal's position before each shot.
    - The camera keeps its fixed aim on the spawn spot: turtles are slow, and runs 6-7 held 11/11.
    - scenariocheck estimate: 10 min.
  - Checks:
    - shapecheck clean; densitycheck 0 findings.
    - stylecheck all ok: tortoise 8.8 / 14.8, pond 12.3 / 14.2.
    - scenariocheck: 12 spawns, 0 unknown.
    - validate and assetcheck: no turtle problems, 0 orphans.
- **Run 8** (20261215-100403-16560-fauna-turtles): reference/photos/graphics/turtles/r1-game-8.
  - Frames: 10 of 11 passed; only the hare yardstick was empty.
  - Coordinator's grades: tortoise male 3.65 (draped scutes and the lower base read well, the dome steps down properly); female
    about the same; tortoise hatchling 3.45; pond turtle male 3.35, female 3.3, hatchling 3.3.
  - The wedge head is better, but the pond turtle is now the weakest model in the batch.
- **Batch 7 (offline, run 9): one fault (methodology review 6), the pond shell too flat.**
  - The fault: at 0.28 of its length high, the shell read as a slab. Published figures for Actinemys marmorata are 0.33-0.36.
  - The fix: a low crown on the vertebral scutes, 1 texel (0.5 voxel) over the cap, as tier() boxes "ridge" (5.4-10.0, half
    width 1.0) and "ridgeEnd" (4.8-10.8, half width 0.5). The side margins and every other tier are unchanged. The shell now
    stands 3.3 over the plastron's 0.35: 0.33 of the 10-voxel length.
  - Its plan and height come from the side overlay against photos/pondturtle5.jpg (basking on a log, near side view), traced
    and scaled to the 10-voxel shell and the 0.33 height. The dome's high part runs about 5-10.5, a little ahead of the middle.
  - Overlays: reference/photos/graphics/turtles/r1/batch8/overlay-pond-side-before.png and overlay-pond-side-after.png.
  - The crown's top is painted as the shell's top (not a ledge), and the value gradient runs a little over 1 there, so it is the
    lightest strip.
  - stepcheck warns about it as a lid on the cap (1.0 texel, under the 1.5-texel limit). The crown is the step the
    coordinator asked for (the vertebral keel of the species), so it stays.
  - Nothing else changed: same palettes, other shapes, entity files and scenario. The tortoise and the hatchlings are byte-identical.
  - Checks:
    - stepcheck: no turtle findings, one warning (the crown above).
    - shapecheck clean; densitycheck 0 findings.
    - stylecheck all ok (pond adult vd 12.9).
    - scenariocheck: 12 spawns, 0 unknown, estimate 12 min.
    - validate and assetcheck: no turtle problems, 0 orphans.

## Defect checklist (FAUNA-2026-12-14.md)

| Item | Turtles |
|---|---|
| 1 Stacked segments, 10 brick cross-sections | Was the worst defect (four slabs). Now two levels on the tortoise (wide rim, top tier with lowered ends) and three thin tiers on the pond turtle; ledge tops painted at 0.65 of the side colour. |
| 2 Box heads, square eyes | Head steps down to a narrower, lower snout; eyes 2 x 1 with a dark rim (were 2 x 2 black with a pale ring). |
| 3 Hard pale fields | The pond turtle's yellow jaw and throat are real; the tortoise has no pale fields beyond the plastron underneath. |
| 4 Flat fur (texture) | Scales and scutes; stylecheck flat 0.23-0.39, in band. |
| 5 Pencil legs, post feet | Tortoise legs thick (elephantine hind, flattened scaly fore); pond feet thickened 0.35 to 0.5 voxel. |
| 6 Tail mass | Turtle tails are short (pond hatchling's long, as in life). |
| 7 Painted straps | Seams were near-black; now 25-35 % darker than the scute, rings 60 % mixed. |
| 8 Juveniles as scaled adults | Hatchlings have their own proportions: wider and lower shells, bigger heads (1.3x), thicker short legs, longer pond tail. |

## Self-scores (against the vanilla yardstick in the same crop, weakest first; lowered after run 1)

| Asset | Silhouette | Palette | Value | Pixel | Detail | Model | Animation | In context |
|---|---|---|---|---|---|---|---|---|
| pondturtle-baby | 3.5 | 4 | 3.5 | 3.5 | 3 | 3.5 | 3.5 | 3 |
| deserttortoise-baby | 3.5 | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 | 3.5 |
| pondturtle-adult | 3.5 | 4 | 3.5 | 4 | 3.5 | 3.5 | 3.5 | 3.5 |
| deserttortoise-adult | 4 | 4 | 3.5 | 4 | 4 | 3.5 | 3.5 | 3.5 |

Evidence:

- **Silhouette.** Tortoise: high domed shell over short pillar legs with the head low in front reads as a tortoise in the
  close-up and at real size (the real-size panel is small beside the hare, which is correct: 32 cm vs a hare's 60 cm).
  Pond turtle: low flat shell, long neck stretched forward, splayed limbs; at 17 cm it is a few pixels tall at 20 blocks,
  as small as a vanilla fish. The tier steps still show as two or three stacked slabs from a low side view (not 5).
- **Palette fit.** All four in vanilla's entity bands (stylecheck "ok", vd 7.6-12.1); tortoise browns sit between the hare
  and raccoon, pond olive sits near the bass. The baby tortoise is the furthest (vd 12.1, its contrast is higher to keep the
  scutes readable at 6 cm).
- **Value and contrast.** Up-faces 1.04, sides 0.94, down 0.8 like vanilla's painted shading; scute seams are one-texel dark
  lines, not noise. The pond shell is dark overall (it is in life), so its form reads from the seams and rim more than from
  shading.
- **Pixel style.** 2 texels per voxel, uv nets snapped to whole texels so no face shares or stretches texels; flat colours
  with stepped jitter, no blur. The hatchlings carry the same texel density as the adults, which at 3-6 cm means only a few
  screen pixels in game (same as vanilla fish fry).
- **Detail and identity.** Tortoise: scute pattern with areolae and growth rings, gular projection, big foreleg scales,
  elephantine hind feet, pale head: all present. Pond turtle: radiating flecks, yellow jaw and throat, reticulated head and
  limbs, blotched plastron: present; the hatchling's long tail (as in life) is there but its flecks barely show.
- **Model craft.** 20-21 elements (hare 21, raccoon 24); tidy pivots on neck, head, four limbs with hands/feet, tail;
  no gaps in the offline renders. Tortoise foreleg plus hand reads as a stacked block from the front; the pond limbs are
  thin plates.
- **Animation.** Checked offline frame by frame (walk, hide, sleep, eat, swim, bask, die): slow diagonal gait, a clear
  withdraw-into-shell, swim strokes with limbs out sideways. Not yet seen in game (blending and speed against the AI).
- **In context.** Run 1: the tortoise sits well on desert sand at real size; the pond turtle read near-black (lightened
  since). Not yet seen in water.

## For the coordinator

Proposed Wildlife.Own rows (heights in real metres, temperatures as the runtime spawner reads them, sea-level climate):

```
("deserttortoise-", -60, 1500, 16, 26, 0.00f, 0.20f, 0.15f, 1f),   // Mojave and Colorado deserts, creosote and Joshua tree flats, washes
("pondturtle-",     -10, 1500,  8, 20, 0.20f, 1.00f, 1.00f, 1f),   // ponds, marshes, slow rivers, reservoirs; spawns in water
```

Range boxes (S, N, W, E):

- deserttortoise: B(32.5, 37.6, -118.6, -114.0) (SE California deserts, the southern Nevada edge; west edge at the Tehachapi
  and Antelope Valley, east at the Colorado River).
- pondturtle: B(32.0, 46.3, -124.5, -118.5) (western OR and CA west of the Cascade-Sierra crest to the Mexican border) plus
  B(46.8, 47.4, -123.2, -122.3) (south Puget Sound, rare: a lower spawn weight there if the row supports it). Keep out of
  the Great Basin and the deserts (the east edge -118.5 only matters in southern CA, where the rain floor 0.20 already
  shuts the deserts).

Zoo zones (config/zoo.json): deserttortoise in **deserts** (desert habitat); pondturtle in **nwforests** (wetland
habitat), optionally also **california** (oak woodland pond). The pond turtle needs a pen with still water at least 2 deep
and a sunny log or bank to bask on.

## Open questions

1. The pond turtle reuses the Asset Pack's pinnipedtosea and pinnipedhaulout tasks from JSON (any liquid; flees survival
   players, wolf, bear, hyena). Fine for now; a turtle-specific threat list would need C# (coordinator).
2. Pond turtles spawn inside water blocks (game:water-still-7 and realworld:riverwater-*, which matches the base mod's
   riverwater flow/height variants). Vanilla's other still-water heights and lakes made of game:water-still-* at full
   height are covered; rapid river water is left out on purpose.
3. No breeding (reptiles lay eggs; vanilla has no egg path for these). Hatchlings only come from spawns (none spawn now:
   spawn conditions are for adults) or the creative creature item. Spawn some hatchlings too?
4. Hitboxes are a little larger than the real shells (tortoise 0.36x0.18, pond 0.22x0.09, hatchlings 0.12/0.10) so they
   can be clicked; smaller would be truer.
5. The northern and southern pond turtles (A. marmorata, A. pallida) are one entity; they look alike.
6. The creature item's held and ground transforms are untested in game.
