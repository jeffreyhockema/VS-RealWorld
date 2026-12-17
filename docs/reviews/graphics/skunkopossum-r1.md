# Graphics push: skunks and opossum, round 1 (new species)

Agent: new-skunk-opossum (docs/reviews/graphics/FAUNA-2026-12-14.md). Workflow and rubric: WORKFLOW.md.

Built: the striped skunk (two stripe widths), the western spotted skunk as a variant of the same entity, and the Virginia
opossum, each with a young form. All are nocturnal ground mammals on vanilla's raccoon rig.

| Entity code | Species | Real size (nose to tail tip) | Weight | client size |
|---|---|---|---|---|
| realworldassets:skunk-striped-adult-{male,female} | striped skunk, Mephitis mephitis | 0.65 m | 2.5 kg | 0.8 |
| realworldassets:skunk-spotted-adult-{male,female} | western spotted skunk, Spilogale gracilis (and the island spotted skunk, S. g. amphiala) | 0.43 m | 0.7 kg | 0.528 |
| realworldassets:skunk-{striped,spotted}-baby-{male,female} | kits | 0.30 m (spotted 0.66 of that) | | 0.625 / 0.4125 |
| realworldassets:opossum-adult-{male,female} | Virginia opossum, Didelphis virginiana | 0.76 m | 3 kg | 0.8 |
| realworldassets:opossum-baby-{male,female} | joey, just off the mother's back | 0.35 m | | 0.625 |

Vanilla's raccoon is 1.03 blocks long at size 1. Ours are modelled at 1.25 x real length and drawn at client size 0.8, so
the adults stand at their real size in metres. The kits are modelled at 1.6 x real length and drawn at 0.625, so they keep
the texel density at their small size. The spotted skunk is the striped model at 0.66 x (sizeByType), with its own skin.
The opossum is a persisting non-native (here since the 1890s, wild across lowland California, Oregon and western
Washington), so it is allowed under the 100-years-on rule.

## Files

- Generators:
  - tools/assets/fauna/make_skunkopossum.py: skins, entities, items, lang.
  - make_skunkopossum_shape.py: shapes, new animations, pose lift.
  - make_skunkopossum_paint.py: atlas layout and 3D paint. This is a copy of equid_paint.py adapted for this rig, so the
    shared file stays untouched.
  - make_skunkopossum_sheet.py: sheets, animation grid, closeups.
  - make_skunkopossum_scenario.py: writes the scenario.
- Shapes: shapes/entity/animal/{skunk,opossum}/{adult,baby}.json.
- Skins:
  - textures/entity/animal/skunk/{striped-adult1,striped-adult2,spotted-adult,striped-baby,spotted-baby}.png
  - textures/entity/animal/opossum/{adult,baby}.png
- Entities: entities/animal/{skunk,opossum}-{adult,baby}.json.
- Spawner items: itemtypes/creature/creature-{skunk,opossum}.json.
- Lang: lang/parts/skunkopossum.json, merged with merge_lang.py. en.json is not committed; that is left to the coordinator.
- Scenario: tools/clientrig/scenarios/fauna-skunkopossum.yaml.

## Shape: the raccoon rig with new boxes

Vanilla's raccoon (22 boxes) is the nearest vanilla animal in size and gait: a low, plantigrade, night-walking omnivore.
Every element name and the hierarchy are kept, so all 13 of its animations drive ours unchanged: walk, run, sniff, attack,
hurt, death, idle, dive, sit, lie, sleep, gather, eat. Every box is new and placed at real proportions (skunk 22 boxes,
opossum 23 with a tail-tip box).

**Striped skunk**
- Small head and a short, pointed muzzle.
- High arched back: the abdomen box sits above the shoulders.
- Short legs.
- A plume tail as long as the body, carried at 34 degrees and ending in a wide 3.5-voxel brush that bends back down.

**Opossum**
- Long conical snout with a drooping tip.
- Big naked ears.
- Low, long body.
- A long, thin, two-box naked tail that tapers.

**Babies:** the same layout with a bigger head (+0.25) and stubbier proportions.

**Pose lift.** The raccoon's sit, lie, sleep, eat and death poses sank our short-legged bodies up to 2.5 voxels into the
ground. make_skunkopossum_shape.lift_poses() measures each pose's lowest point (tails excluded) and adds a body offsetY so it
matches the raccoon's scaled lowest point. It only edits keyframes that already have a body offset. Death and play-dead are
measured on the held end frame.

**UV atlas.** A fresh atlas with every face its own rectangle and no uv rotation, at 2 px per voxel (density 0.96-1.00,
vanilla 0.92-1.00). There is a 3 px gap between faces, bled by 1 px, so the middle of each gutter stays transparent.
Adults use 80x64 px (textureWidth 40), kits 64x48.

**New animations** (all on the same rig):

| code | for | what |
|---|---|---|
| warnwalk | skunk | the raccoon walk with the tail straight up, plume tipped forward: the stiff-legged warning walk |
| spray | skunk (striped) | 50 frames: two front-foot stamps, then a U-turn with the body bent so rump and raised tail face the target, held, then back |
| handstand | skunk (spotted) | 50 frames: the spotted skunk's handstand on the front feet, rump and tail over the head |
| playdead | opossum | 61 frames: rolls onto its side into the death pose with the jaw open (34 degrees) and the tail curled, then held (Hold) |
| hiss | opossum | 40 frames: jaw wide (40 degrees), head low: the open-mouth threat display |

The opossum's tail is damped to 0.4 in the raccoon's hurt animation; at full rotation the long tail went into the ground.

## Paint

Every texel is coloured from where it sits on the animal in the rest pose, in 3D (equid_paint's method). There is baked top
light, separate fur strands, and +/-8 per-texel jitter. The bled gutters get their own jitter, so the stylecheck flat and
loc values stay in band.

**Striped skunk**
- Glossy brown-black fur.
- Two white stripes from a white crown cap that meet over the shoulders.
- A thin white blaze between the eyes.

**Stripe widths**
- striped-adult1: narrow stripes that split at the shoulders.
- striped-adult2: broad stripes that almost join down the back.
- Both are texture alternates, as in real populations.

**Plume.** Black with a white top streak, white-tipped "frost" texels and a frosted white tip. Most striped skunks in the
West have a white-shot tail; stripedskunk2.jpg (California, tail raised) shows it.

**Spotted skunk**
- Four to six broken white stripes on the back and flanks.
- White spots on the face and before the ears.
- A white tail tip.

**Opossum**
- Grizzled fur: a grey-white underfur with dark guard hairs, mixed at 0.48 (the joey at 0.3, smoother and paler).
- White face with a grey crown and a dark smudge round the eyes.
- Pink nose.
- Black naked ears with pale tips.
- Black legs with pink toes.
- The tail is black at the base and turns to pink-grey, with ring scales.

stylecheck entity (2026-12-14, after the last change): all seven skins are **ok**, inside every one of vanilla's entity bands.

| skin | std | loc | flat | ncol | p2 | p98 | sat | sat98 | dens | vd |
|---|---|---|---|---|---|---|---|---|---|---|
| skunk/striped-adult1 | 70 | 267 | 0.36 | 0.15 | 28 | 227 | 0.09 | 0.13 | 0.97 | 17.8 |
| skunk/striped-adult2 | 74 | 229 | 0.35 | 0.15 | 28 | 227 | 0.09 | 0.13 | 0.97 | 17.8 |
| skunk/spotted-adult | 57 | 245 | 0.36 | 0.14 | 28 | 220 | 0.10 | 0.13 | 0.97 | 17.4 |
| skunk/striped-baby | 70 | 268 | 0.38 | 0.21 | 27 | 225 | 0.10 | 0.14 | 0.96 | 19.0 |
| skunk/spotted-baby | 52 | 217 | 0.40 | 0.20 | 27 | 205 | 0.10 | 0.13 | 0.96 | 18.2 |
| opossum/adult | 64 | 175 | 0.30 | 0.35 | 25 | 222 | 0.09 | 0.19 | 1.00 | 18.7 |
| opossum/baby | 64 | 169 | 0.34 | 0.48 | 23 | 222 | 0.09 | 0.30 | 0.98 | 17.2 |

The skunks' std and loc sit high in the band because of the black-and-white pattern; vanilla's badger and raccoon sit
there too.

## Behaviour (vanilla AI tasks only)

**Nocturnal**
- An idle Sleep task with duringDayTimeFrames 7-19.
- Runtime spawn needs maxLightLevel 7 by TimeOfDaySunLight, so they come out at dusk.

**Spawn conditions:** modelled on marmot-adult.json. Groups of 1, babies with mothers.

**Striped and spotted skunk**
- seekentity on a player or predator near it: plays warnwalk (tail up) and walks at the threat.
- fleeentity at range 7: plays warnwalk at a slow 0.011, because a skunk does not run.
- When hit, emotion state aggressiveondamage (chance 0.85, 6 s) starts meleeattack:
  - damageType Poison, with the sound game:effect/extinguish1 (a hiss);
  - plays spray for the striped skunk and handstand for the spotted (animationByType).
- In game this is: tail up, stamp, turn, and a poison hit at melee range.

**Opossum**
- When hit, emotion state fleeondamage (50 s) starts an idle task at priority 2.6 that plays playdead, so it lies still on
  its side with its mouth open.
- aggressiveondamage (chance 0.3, 4 s) runs meleeattack with hiss instead.
- Otherwise it flees at run speed.

**Babies:** stayclosetoentity to their mother, and the same emotion states.

**Drops (vanilla items only)**
- game:bushmeat-raw.
- game:hide-raw-small.
- game:fat.
- Amounts scale with weight.

**Sounds:** vanilla's raccoon set (game:creature/raccoon/*; pup-* for the babies), pitched 1.25 for the skunks and 0.85 for
the opossum. There is nothing new, so no sound credits are needed.

### Code for later (parked: the coordinator's answer on 2026-12-15 is not now; a later feature for the user to decide on)

1. **A real spray.** The vanilla melee poison is a stand-in. A small EntityBehavior on the skunk would, when the spray
   animation reaches its turn frame:
   - emit a cone of pale yellow-green particles from the rump toward the target, about 3-4 blocks;
   - give players inside it a "skunked" effect: nausea camera sway or blur for about 30 s, a hunger tick, and no damage;
   - mark the player for about 1 in-game day, so a smell particle trails them and vanilla's wolves, foxes and bears
     avoid them;
   - make the skunk itself avoided by vanilla's carnivores (a fleeentity-from-skunk entry, or a prey-list patch that
     leaves skunks out, as patches/lagomorph-prey.json does the reverse).
2. **Opossum joey on the mother's back.** Joeys ride on the mother for weeks. This would need a mount or attachment
   behaviour; the stayclosetoentity follow is the stand-in.
3. **Opossum play-dead until the threat leaves.** The idle task holds playdead for a fixed time. A behaviour that holds it
   while a player is within about 6 blocks would be truer.

## Sheets (offline)

Latest: reference/photos/graphics/skunkopossum/r1/b4/ (after the defect checklist pass, untracked):

| file | contents |
|---|---|
| _contact.png | all assets in one image |
| skunk-striped.png, skunk-broad.png, spotted.png, kit.png, spotted-kit.png, opossum.png, joey.png | per asset: ours side view, vanilla raccoon (or baby raccoon) side view at the same scale and light, real photo |
| closeups.png | fit-size renders: side, three-quarter, front |
| anims.png | every animation at its key frame, side and three-quarter |

Earlier batches b1-b3 are in the same folder (b3: before the checklist pass).

Reference photos are in reference/photos/graphics/skunkopossum/photos/, with sources.txt (untracked):

| photo | subject | licence and author |
|---|---|---|
| stripedskunk.jpg | | CC BY 2.0, Dzurisin |
| stripedskunk2.jpg | California, tail raised | CC BY 4.0, Dcrjsr |
| stripedskunk3.jpg | | CC BY-SA 4.0 |
| spottedskunk.jpg | island spotted skunk | PD |
| spottedskunk2.jpg | eastern | PD |
| spottedskunk-warning.jpg | | CC BY-SA 4.0, Warren Garst |
| opossum.jpg | | CC BY-SA 4.0, Garst |
| opossum2.jpg | face | CC BY-SA 4.0, Stang |
| opossum3.jpg | whole body | CC BY-SA 4.0, Cortés |

## Fauna defect checklist pass (FAUNA-2026-12-14.md, methodology review 1)

Every view checked against the eight items. Commit cb2e1763.

| # | item | found | fix |
|---|---|---|---|
| 1 | stacked segments | skunk: a step of about a texel where the body box met the higher abdomen, and another from neck to shoulders; opossum: the same at the body/abdomen seam | skunk: a new narrow sloped "back" strip over the shoulders (box 23; a child of body, no animation needs it), so the back climbs from the neck to the high hips in one run, and the neck raised to meet it. Opossum: the shoulders' top level with the hips', the neck raised |
| 2 | box heads, square eyes | skunk eye is 2x2 but dark-in-black with only a dull catch-light; opossum head is a long tapering snout in two steps | kept: the skunk's eye barely reads in real life either; the opossum has big black beady eyes |
| 3 | hard pale fields | skunk stripes: hard white bands on black; opossum: white face cut hard against the grey neck | a dither row on a checker along every stripe edge (striped skunks; the spotted skunk's short dashes would only get noisier); the opossum's face broken into the neck grey by a checker over the back of the head |
| 4 | flat fur | the skunk's black read smoother than the raccoon's mottle | single-texel rusty and deep texels through the black (about 20 %; kits softer) |
| 5 | pencil legs, post feet | no: short thick plantigrade legs with a foot box and pale claws (skunk) or pink toes (opossum) | |
| 6 | missing tail mass | no: the plume is as long as the body and 3.5 voxels wide; the opossum's naked tail is real | |
| 7 | painted straps | no dark straps (the skunk's stripes are white) | |
| 8 | juveniles as scaled adults | yes: kit and joey were the adult with a bigger head | kit: rounder head, snout 0.75 (adult 1.05), a deeper body over shorter legs. Joey: a bigger, rounder head with a snout of 1.55 (adult 2.4), a deeper and wider body |

stylecheck after the pass: all seven skins **ok**. The skunks' loc sits near the top of the band (250-282, band to 288), because
black-and-white fur is all edges; to stay in band the frost on the plume runs in two-texel strands and the spotted kit's dashes
are longer. vd 17.8-21.2.

## In game

Scenario: tools/clientrig/scenarios/fauna-skunkopossum.yaml (28 shot steps), from _fauna-shot-template.yaml with the
fauna_pens plate pattern at Waldport (44.3692, -124.0925).

**Subjects**
- skop-01: raccoon yardstick (side).
- 02, 03: striped skunk, male and female (side, three-quarter, front).
- 04: spotted skunk.
- 05: striped kit.
- 06: opossum.
- 07: joey.
- 08, 09: skunk and opossum at dusk (20:10).

**Run 1:** 20261214-234851-45318-fauna-skunkopossum, in reference/photos/graphics/skunkopossum/r1-game-1/. shotcheck: 3 pass,
11 fail. No entity errors; every spawn reported. Causes, read from the chat marks:
- **Arrival.** The scenario arrived on the first plot. Real World's arrival check then moved the player 3.5 down to the real
  ground at the first plot's teleport, so that floor was built 3.5 too low and the raccoon fell out of the shot. Fix: arrive
  44 blocks north, like the pronghorn's scenario, which passed.
- **Pitch.** The eye sits 2.2 over the floor after the drop (feet 0.5 over it, eye 1.7 over the feet), not the 2.6 the
  lagomorphs' scenario assumed. Every skunk sat at the top edge, and the kit (fov 7) was above the frame. The lagomorphs' run
  failed the same way.
- **Flight.** The opossums never appeared. They flee from the camera 5 blocks away at 0.022, and at 150 ms between spawn and
  AI removal they were already running; they kept going, off the top of the frame. Fix: 40 ms.
- **Center point.** The client warned that our shapes lacked the raccoon's Center attachment point, which FloatUpWhenStuck
  uses. Added on the body (commit dc06b634).

The 3 passes show the skunk's in-game read: the stripes and plume read clearly at day, and it goes very dark at dusk.

**Run 2:** 20261215-021221-19812-fauna-skunkopossum, in reference/photos/graphics/skunkopossum/r1-game-2/. It used the art of
commit cb2e1763 (checklist pass 1, before the torso caps) and aimed with an eye height of 2.2.
- shotcheck: 8 pass, 6 fail.
- Grade crops: reference/photos/graphics/skunkopossum/r1-game-2/20261215-021221-19812-fauna-skunkopossum/grade/ (index.md).
- Passes:
  - the raccoon yardstick;
  - striped skunk male, side and 34front; female, side;
  - spotted skunk, side and 34front;
  - striped skunk at dusk, side and 34front.
- Fails:
  - The kit and every opossum walked or ran out of frame after the AI came off: their walk and flee kept going. The joey shows
    at the left edge mid-stride.
  - The skunks and the raccoon stood still.
  - Fix in run 3: for these animals the spawn goes onto the plate floor itself, and controlledphysics comes off together with
    taskai, so the animal stays where it was put.
- Read in game: the stripes, plume and spotted dashes read at day. The three-quarter front shows the brick cross-section and
  the boxy head that checklist item 10 names. That led to the torso caps below.

**Checklist item 10 (brick cross-sections), commit 24978ba2:**
- Each torso segment is now a wide lower box with a narrower top cap riding the same segment, inset about 1/6 a side:
  - skunk: abdomen cap; the shoulder strip narrowed into the body's cap;
  - opossum: body cap and abdomen cap.
- The caps are painted by the angle round their parent segment, so the stripes and the grizzle run on across the seam.
- Boxes: skunk 24, opossum 25.
- The skunks' white is now a warmer, lower off-white (216, 211, 199), which also keeps loc in band.
- The kits' plume is plain soft fur.
- stylecheck: all seven skins ok (skunk loc 230-284, band to 288). shapecheck: ok.
- Sheets: reference/photos/graphics/skunkopossum/r1/b5/.

Scenario changes for run 3, from the FAUNA Rig notes and the mustelids' finding:
- the eye aimed at 2.29;
- a warm-up spawn of every animal at the start point;
- a hover start teleport at 3.5;
- opossums and the kit pinned with physics off.

**Coordinator verdict on run 2** (pre-caps art):
- **Striped skunk, about 2.75-3.** The top of the back was one flat, paper-bright white plate, which reads as a panda or a
  badger.
- **Spotted skunk, about 3.25.** The bars were hard grey-white slabs.

**Run 3:** 20261215-032613-41461-fauna-skunkopossum, in reference/photos/graphics/skunkopossum/r1-game-3/. It used the art with the
torso caps (24978ba2).
- shotcheck: 8 pass, 6 fail, the same shots as run 2.
- Grade crops, side by side with run 2 (gradesheet --prev):
  reference/photos/graphics/skunkopossum/r1-game-3/20261215-032613-41461-fauna-skunkopossum/grade/
- The caps read in the three-quarter front view: the shoulders and the hips step in at the top, and the back is no longer a
  slab. The stripes there are still the pre-verdict pattern.
- The kit and all opossums are missing again. Removing controlledphysics did nothing: the server answers "has no such
  behavior".

**Batch after the verdict** (commit c4869ffb, built after run 3's "Build succeeded"):
- **Striped skunk:**
  - a thin blaze on the forehead and a white cap on the nape;
  - the cap SPLITS at the shoulders into two stripes along the upper sides, with black down the spine between them;
  - the stripes close in again over the rump and run into the tail;
  - the two skins differ only in the stripes' width;
  - white (222, 214, 200), with a dither row along the adults' stripe edges.
- **Spotted skunk:**
  - wavy stripes that wander up and down the flank;
  - broken into dashes and spots behind the shoulders, with ragged breaks;
  - a white forehead spot and a round spot under each ear;
  - the white tail tip.
- **Opossum:** patches/opossum-prey.json. Vanilla's wolf-adult, fox-adult and fox-baby take "opossum-*" wherever they take
  "hare-*". Skunks stay off every prey list, and bears are left alone.
- stylecheck: all seven skins ok. shapecheck: ok.
- Sheets: reference/photos/graphics/skunkopossum/r1/b6/.

**Run 4:** 20261215-050604-1925-fauna-skunkopossum, in reference/photos/graphics/skunkopossum/r1-game-4/. It used the b6 art
(split stripes, wavy spotted bars) and new-lagomorphs' far freeze.
- shotcheck: 6 pass, 8 fail, 6 found shots with no plate.
- Grade crops, side by side with run 3:
  reference/photos/graphics/skunkopossum/r1-game-4/20261215-050604-1925-fauna-skunkopossum/grade/
- Coordinator's read:
  - **Striped skunk, about 3.25.** No longer a panda. The stripes were too wide (the whole upper half of the flank), the nape
    cap was a blob at the 3/4 front, and the tail was one big square block.
  - **Spotted skunk, about 3.5.** The wavy broken stripes read.
- **The opossums and the kit still left the frame,** even with the camera 25 up at the freeze.
  - The marks put each found camera 4 blocks from the animal. The adult opossum ended about 13 blocks south of its plot centre
    and the dusk opossum about 10; the joey ended about 3.5 south-west.
  - All of them went south, the way a spawn with yaw 0 faces. They walk straight on along their spawn heading: they are not
    fleeing.
  - The skunk at dusk did the same (its side shot was empty, its 34front at the bottom edge). By day the skunks stand still,
    most likely because their first task is the daytime Sleep idle.
- **Diagnosis:** `rmbh taskai` removes the AI but leaves a walk it already started running. The walk is the path traverser's
  controls, and nothing clears them once the AI is gone.

**Batch after run 4** (commit 4515b344):
- **Striped skunk:**
  - stripes about a quarter of the side's height (narrow skin 10-11 degrees half-width, broad 15-16), with black below them
    to the belly and black down the spine;
  - a narrow nape cap that splits right behind the ears;
  - the plume tapers from a slim root (1.6 voxels) through the brush (2.6) to a slightly fanned tip, a new "tail tip" box of
    3.2, frosted white over the top with a white tuft at the end;
  - mottle about 30 % softer, for the game's light (Rig notes).
- **Spotted skunk:** a white tail-tip box.
- **AI:** every walking AI task carries an id (wander, fleeentity, seekentity, stayclosetoentity, seekfoodandeat,
  getoutofwater).
- stylecheck: all seven skins ok. shapecheck: our shapes are clean; the only findings are the mustelids' partial offset
  triplets.
- Sheets: reference/photos/graphics/skunkopossum/r1/b7/.
- **Scenario (not yet queued):**
  - one cmdseq at 40 ms steps: spawn, `stoptask <id>` for each walking task (which halts the traverser), then `rmbh taskai`;
  - for the opossums and the kit, a `mark` and `/entity locateg <code>` after the freeze and again before the shot, so the
    run records whether they moved;
  - the approach/lookat "-found" shots stay as a fallback.

**Run 5:** 20261215-062847-57664-fauna-skunkopossum, in reference/photos/graphics/skunkopossum/r1-game-5/.
- shotcheck: 3 pass (raccoon side, spotted side, skunk dusk side), 11 fail, 6 found shots with no plate. gradesheet --prev
  run 4: .../r1-game-5/20261215-062847-57664-fauna-skunkopossum/grade/.
- **stoptask works.** chat.txt has "task stop executed" 78 times and no unknown-id error, then "behavior removed". The
  coordinator found the frozen opossum within about 0.6 block of its spawn.
- **Empty frames are a render dropout, not a walk-off** (coordinator): the striped male's side and 34front, the kit and the
  opossums' plate-matched frames show nothing although the animal stood there. The plate and shot camera marks match.
- **The skunks still moved in some frames.** The female's side shot has her turned toward the camera and about 1.5-2 blocks
  nearer; the spotted 34front is at the bottom edge; the dusk 34front at the right edge, the dusk side turned end for end. So a
  task may restart between the 40 ms steps, before `rmbh taskai`.
- `/entity locateg <code>` failed: it takes a selector ("Not a player name and not a selector p, e, l or s").
- Coordinator's read: opossum about 3.5 from the found 3/4 shot; "the body is a plain box".
- My read of the skunk side shots that rendered (against the raccoon yardstick, scored about 0.5 lower than my old offline
  numbers, per "your 4s are about 1 high"):
  - spotted side, **3.25**: the wavy bars read as bars at last, but the head is still a cube and the white tail tip is one flat
    pale cube;
  - striped female side, **3.0**: the split cap and stripes read, but the white ledges beside the caps show as pale slabs (the
    stairs from review 4), and the plume's top is a white brick from above;
  - dusk side, **3.0**: a black silhouette with grey slab edges; the shoulder strip shows as a separate step.

**Batch 8 (after run 5): the review 4 shared-fault pass and the render-dropout A/B.**
- **Wedge heads**, both species (make_skunkopossum_shape._head, after make_rodents_shape._wedge):
  - the head box is now the lower head (the cheeks' width), 78 % of the height;
  - a "crown" box rides on it over the back 80 %, narrower by 0.3 a side (opossum adult 0.25, for the texel grid);
  - a "cheek fur" box is 0.18 wider a side over the back lower part;
  - the snout stays in front, lower and narrower;
  - the ears sit on the crown's side edges.
  - Paint: Geo's "head" box is the whole wedge, so every face feature keeps its place. The crown is painted as the head
    (blaze and cap); the skunk's cheeks are black.
- **Ears sized from the reference photos' ear-to-head height:**
  - striped skunk about 0.2 (adult 0.45 of 2.2, kit 0.6 of 2.45);
  - opossum about 0.4 (adult 0.95 of 2.4, joey 1.15 of 2.65). They were 0.62.
- **Opossum body taper:** the chest is 2.8 wide against the abdomen's 3.9. Its cap is sloped 6 degrees down to the neck about
  its back end, so the back climbs to the hips in one run. The tail tip is 0.72 thick, the tail end 0.85.
- **Ledges at 0.74:** the top faces of the lower trunk boxes (body, abdomen), beside the caps, are painted at the side's value
  x 0.74 (make_mustelids.LEDGE_K), so they read as side and not as a pale step. This covers the skunk's white stripe ledges.
- Checks:
  - stylecheck: all seven skins ok (skunk loc 195-266, opossum 159-183, opossum adult dens 1.00);
  - shapecheck clean; densitycheck has no finding of ours; scenariocheck 22 spawns, 0 unknown; validate has none of ours.
- Sheets: reference/photos/graphics/skunkopossum/r1/b8/.
- **Scenario:**
  - `locateg e[type=<code>,range=40]` for every one of our animals: after the freeze, before the shot and before the nudge
    shot;
  - the freeze cmdseq at 20 ms steps (was 40);
  - **the render-dropout A/B on every pose**, all on the same camera:
    - X: the control, 0.7 s after the drop, as before;
    - X-wait4: 4 s after the drop. Does waiting fix it?
    - X-nudge: then `/tp ~ ~0.01 ~` and 1 s. Does a camera move fix it?
  - shotcheck pairs only X with its plate. The A/B shots are checked against copies of the plate.
  - The approach/lookat "-found" shots follow the nudge shot, for the opossums and the kit.

**Run 6:** 20261215-074623-24794-fauna-skunkopossum, in reference/photos/graphics/skunkopossum/r1-game-6/.
- **A/B result (coordinator): there is no render dropout.** In every pose the plain shot, -wait4 and -nudge matched exactly.
  When the plain shot was empty, so were the other two, and -found showed the animal some blocks away. The animals walked off
  before the freeze held. This is now in the brief's Rig notes (b27ff506), and the A/B shots are dropped.
- Coordinator's grades (0 exceptions):
  - striped skunk male **3.4** (was 3.0): the twin white stripes and the white crown read now;
  - spotted skunk **3.3** (was 3.25): the spot pattern is weak at distance, and the tail tip is still a pale cube on the tail;
  - opossum **3.5**: the pale face, dark ears, bare tail and the taper read.
- Shared fault: on all three the hip is still a separate raised box with its own lit top, a step in the back line behind the
  shoulders.

**Batch 9 (after run 6; methodology review 5):**
- **Overlay first.** `make_skunkopossum_sheet.py --overlay-only` draws each shape's flat side silhouette (every faced box,
  rest pose) over a side photo, fitted on two landmarks: the nose and the tail root. Output: r1/b9/overlay-*.png.

  | Photo | Landmarks (px, as stored) | Measured | Ours before | Ours after |
  |---|---|---|---|---|
  | stripedskunk.jpg (mirrored) | nose (790, 490), tail root (365, 395) | feet to hips 0.75 of nose-to-tail-root; hips 0.25 over the shoulders (fluffed fur included) | 0.65; 0 (level back) | 0.74; 0.08 |
  | opossum.jpg | nose (292, 348), tail root (690, 388) | hips about 0.07 over the shoulders (crouched on a branch, so no leg length) | 0 | 0.06 |

  Ear heights (batch 8, from the same photos) as a share of the head's height: striped skunk about 0.2, opossum about 0.4.
- **Back line: one box per trunk segment.** There are no caps now (body cap, abdomen cap and the skunk's "back" strip are gone).
  - The abdomen tilts up to the rear about the hip joint: skunk 10 degrees, opossum 8.
  - Its top meets the body's top at the joint, at most 0.2 units proud, so the back climbs to the hips in one slope with no
    lit step.
  - The hind legs are turned back by the same angle, so they stand upright and on the ground.
  - The skunk trunk is 0.5 deeper, with the neck, after the overlay.
  - The chest is still narrower than the hips: skunk 0.3 a side, opossum 0.45.
  - The crown on the wedge head is now inset at the back as well.
- **Paint the volume** (both species, `volume()`):
  - a vertical value gradient on the trunk, +8 % at the back to -12 % at the belly;
  - a 1-texel darker rim behind the shoulder and behind the haunch on the flanks;
  - the head's top ledges beside and behind the crown, and the cheek fur's top, painted at LEDGE_K x the side's value.
- **Spotted skunk:**
  - it has its own shape (skunk/spotted-adult and spotted-baby, given by `shapeByType`) with no tail tip box;
  - the white tip is painted on the last two voxels of the tail end itself;
  - the marks are bolder and fewer, each at least 2 x 2 texels:
    - two stripes a side on the front half, at 30 and 90 degrees, 12 degrees half-width, broken into dashes of four texels or
      more behind the shoulders;
    - square 2 x 2 spots on a 3-texel grid over the rump, in nearly half the cells;
    - a larger forehead spot and a larger spot under each ear.
- **Striped skunk tail:**
  - the white ridge of the tail end runs on over the tip box;
  - a frosted fringe runs along the upper edges, with black underneath;
  - the tip's end face is white only over its upper half, so the tip no longer reads as a white cube;
  - the plume still widens toward the tip (1.5, 2.6, 3.1).
- **Opossum:**
  - the black legs fade up into the grey over most of the leg (smoothstep 0.2-1.0);
  - the white guard hairs are 3x as dense along the back's midline as on the flanks;
  - the face is kept.
- **Freeze and aim** (Rig notes):
  - one 40 ms cmdseq: spawn, stoptask on every moving task (by id; by code on the raccoon), rmbh taskai, stopanim walk and run;
  - then `locateg e[type=...,range=40]` and ShotBot's `orbit` on the frozen animal: 5 blocks off, 90 degrees round from its nose
    for the side and 45 for the 3/4 front, the eye 2.23 over its feet;
  - the shot, then `/entity remove`, then the plate from the same camera.
  - The A/B shots and the approach "-found" shots are gone. `/weather set clearsky` is set at the start.
- Checks:
  - stylecheck: all seven skins ok (density 0.97-1.00);
  - shapecheck clean; densitycheck has no finding of ours; validate OK;
  - assetcheck: colour maps 40/40;
  - scenariocheck: 22 spawns, estimated run time 13 min.
- Sheets: reference/photos/graphics/skunkopossum/r1/b9/ (closeups.png, overlay-*.png).

**Run 7:** 20261215-092039-58625-fauna-skunkopossum, in reference/photos/graphics/skunkopossum/r1-game-7/.
- shotcheck: 11 of 14 pass. The striped male's 3/4 was at the edge, and his side and the skunk dusk side were empty.
- With orbit, the male side was aimed at 5.5 blocks and was still empty. locateg reported 2 matches near the plot (wild skunks
  spawn on this coast), and 44 entities were killed in range at the next pose.
- Coordinator's grades:
  - opossum **3.6** (was 3.5): it reads true (grizzled grey body, white face, pink nose, dark ears, bare tail);
  - spotted skunk **3.4** (was 3.3): the broken stripes and pale tail tip read;
  - striped skunk **3.4** (unchanged).
- **The single fault for batch 10** (methodology review 6: one fault per batch): "the skunk body is one tall rectangular box,
  a black crate with a small head stuck low on the front." A skunk's back arches: low at the shoulders, highest over the hips,
  then falling to the tail, with the head carried low on a short neck.
- The spotted skunk's slim, straight-back tail (agreed after batch 9) waits for a later batch: this batch is the arch only.

**Batch 10: the arch, alone (both skunks and the kits).**
- **Measured on stripedskunk.jpg.**
  - The photo is mirrored. Landmarks: nose (792, 485), tail root (350, 380), ground line y 545, all in px as stored.
  - The shoulder is measured over the front legs (x about 700). The hips' top is at about (530, 222).
  - The head runs from the nose to the back of the skull at about x 670.
  - Ratios to the nose-to-tail-root length (442 px):

  | Ratio | Photo | Ours, batch 9 | Ours, batch 10 |
  |---|---|---|---|
  | shoulder height | 0.43 | 0.65 | 0.49 |
  | hip height | 0.73 | 0.74 | 0.70 |
  | rise, shoulders to hips | 0.30 | 0.09 | 0.21 |
  | nose height (the head carried low) | 0.14 | 0.21 | 0.18 |
  | head length (nose to back of skull) | 0.28 | 0.36 | 0.39 |

  - The kits measure 0.52 shoulder and 0.74 hip.
  - The head-length ratio rose only because the tail root moved forward as the abdomen tilted; the head is the same box.
  - The head's length is not this batch's fault, so it is left as it is.
- **Overlays.** The fit is now nose plus tail root in x, with the feet on the ground line and no rotation, so heights compare
  directly. The two-point similarity fit tilted the model with its own back line.
  - before: r1/b10/overlay-skunk-striped-before-b9.png (a crate up to the photo's stripe line over the shoulders);
  - after: r1/b10/overlay-skunk-striped.png.
- **Built from the trunk chain, with no box added:**
  - The chest (body) is shallower (top 4.4) and turns 6 degrees down to the front about the shoulder joint. The front legs are
    turned back by the same angle, so they stay planted. The neck (top 4.5) and head go down with the chest.
  - The abdomen turns 22 degrees up to the rear about the hip joint. Its front top meets the chest's top at the joint (0.23
    units, under a texel), so the back climbs in one slope to the peak over the hind legs. Its rear end is shortened to x 10.0,
    so the peak sits over the hips, and the tilted rear face drops to the tail.
  - The hind legs are turned back 28 degrees and made 0.58 longer, so all four feet stand on y = 0.
  - The tail's base angle is reduced by the trunk's tilt, so the plume keeps its carriage.
  - The parameters (`SK` in make_skunkopossum_shape.py) were fitted by a search against the photo ratios.
- **Paint follows the tilt.** Geo.angle is now measured in each element's own frame. With the abdomen tilted 22 degrees, its
  axis-aligned box had broken the stripes into patches. No other paint changed.
- **stepcheck findings fixed:** the "cheek fur" boxes are gone from all six of our shapes (cheeks are paint). stepcheck now
  reports 0 findings on skunk and opossum.
- **Rig: far freeze plus teleport-back** (methodology review 6; qa-smallrodents' pattern), replacing orbit:
  - per pose: the plate from the fixed camera;
  - then the camera 25 up over the plot centre;
  - one 40 ms cmdseq: spawn, stoptask on every moving task, rmbh taskai, stopanim walk and run, and
    `/tp e[...] ~ ~-24.4 ~` onto the mark;
  - then the same camera tp and drop, locateg, and the shot.
- Checks:
  - stepcheck 0, shapecheck clean, densitycheck has no finding of ours;
  - stylecheck: all seven skins ok (density 0.97-1.00);
  - scenariocheck: 22 spawns, estimated 17 min.
- Sheets: reference/photos/graphics/skunkopossum/r1/b10/ (closeups.png, anims.png, overlay-*.png).

**Run 8:** 20261215-135355-8068-fauna-skunkopossum (queued). Output: reference/photos/graphics/skunkopossum/r1-game-8/.

## Self-scores (offline, against the vanilla raccoon in the same crop; In context after run 2)

The coordinator's note: self-scores have run about a point high. These are scored against the raccoon side by side at the same
pixels per block (b4 triptychs), not against my earlier batches. Weakest first.

| Asset | Silhouette | Palette | Value | Pixel | Detail | Model | Animation | In context |
|---|---|---|---|---|---|---|---|---|
| spotted kit | 3.5 | 4 | 3.5 | 3.5 | 3.5 | 3.5 | 4 | run 2 |
| joey | 4 | 4 | 3.5 | 3.5 | 4 | 3.5 | 4 | run 2 |
| striped kit | 4 | 4 | 3.5 | 3.5 | 4 | 3.5 | 4 | run 2 |
| spotted skunk | 4 | 4 | 4 | 4 | 4 | 3.5 | 4 | run 2 (pre-caps): 3.5 |
| opossum | 4 | 4 | 4 | 4 | 4 | 4 | 4 | run 2 |
| striped skunk (both widths) | 4 | 4 | 4 | 4 | 4.5 | 3.5 | 4 | run 2 (pre-caps): 3.5; the 3/4 front read as a brick |

Evidence:
- **Silhouette:**
  - The skunk's arched back (now one line), small head and plume as long as the body read as a skunk.
  - The opossum's long snout, big black ears and long naked tail read as an opossum.
  - Kits and joey now have their own proportions. The spotted kit is small and reads mostly as a black box with a white
    tail tip.
- **Palette:**
  - Inside stylecheck's bands. The whites are off-white (p98 218-227).
  - It is cooler and greyer than the raccoon's warm brown, but that is the animals' own colour.
- **Value:**
  - The raccoon's coat has a wider mid-tone spread than ours.
  - Black and white leaves few mid-tones; the mottle and dither help but the skunk still reads as two values close up.
  - The babies are softer and flatter.
- **Pixel:**
  - 2 px per voxel, as vanilla.
  - The skunks' loc sits near the band top; the raccoon's mottle is finer and more even.
- **Detail:** the identity marks are all present: the stripes, the blaze, the plume, the spotted skunk's dashes, the opossum's
  face, ears, toes and tail.
- **Model:**
  - 22-23 boxes, like the raccoon.
  - The heads are still boxy beside the raccoon's tapered head-and-mask.
  - The babies' boxes are coarse at their small size.
- **Animation:**
  - The raccoon's 13 animations plus 5 of ours, all lifted clear of the ground offline.
  - Not yet seen moving in game: the rig freezes the AI.

## For the coordinator

### Proposed Wildlife.Own rows (same columns as the marmot's)

```
("skunk-striped-",   0, 2700,  -2, 24, 0.05f, 1.00f, 0.80f, 1f),   // everywhere but the barest desert floor and deep closed forest
("skunk-spotted-",   0, 2400,   3, 24, 0.10f, 1.00f, 0.85f, 1f),   // brushy and rocky ground, riparian woods; milder climate than the striped
("opossum-",         0, 1200,   7, 24, 0.20f, 1.00f, 0.90f, 1f),   // lowland, wet and mild: frost-limited (frostbitten ears and tail), absent from deserts
```

### Range boxes B(S, N, W, E)

**Striped skunk.** B(32.5, 49.0, -124.8, -114.1): all three states. The rain and temperature columns keep it off the
driest Mojave and Colorado Desert floors.

**Western spotted skunk.** B(32.5, 49.0, -124.8, -114.1).
- The rows already keep it out of the coldest high country.
- It is thinner in the Columbia Basin than west of the Cascades. If the coordinator wants that gap, replace the box with:
  - B(42.0, 49.0, -124.8, -119.5) for western Washington and Oregon and the east slope;
  - B(32.5, 42.0, -124.8, -114.1) for California.

**Virginia opossum.** B(32.5, 49.0, -124.8, -121.3) plus B(32.5, 35.5, -121.3, -116.8).
- The first box covers the coast, the Willamette and Puget lowlands, and the Central Valley and Sierra foothills.
- The second covers the southern California coastal basins.
- The opossum is not established east of the Cascades and Sierra, apart from patches at Walla Walla and Boise, which are
  outside our area.

### Channel Islands

| Species | Islands | Status | Row setting |
|---|---|---|---|
| Island spotted skunk (Spilogale gracilis amphiala) | Santa Cruz, Santa Rosa | Endemic subspecies; native and present today | Islands = true, with a range limited to B(33.85, 34.10, -120.50, -119.40) |
| Island spotted skunk | San Miguel | Last recorded in the late 1800s | Leave out; the box above includes San Miguel's east end |
| Striped skunk | none | Not on any island | Islands = false |
| Opossum | none (Catalina included) | No records | Islands = false |

- Source for the island spotted skunk: nps.gov/chis/learn/nature/spotted-skunk.htm.
- Source for the striped skunk: the NPS Channel Islands terrestrial animals page.
- For the island skunk, the coordinator can give the spotted skunk a second row for the islands only, or a flag on the main
  row.

### Zoo zones (habitat codes in config/zoo.json)

| animal | zone | habitat |
|---|---|---|
| striped skunk | california | oakwood |
| striped skunk (second pen if wanted) | reclaimed | disturbed |
| western spotted skunk (and the island form) | california | chaparral |
| opossum | reclaimed | disturbed (the town and farm animal of the West) |
| opossum (alternative) | nwforests | wetland |

## Open questions (answered by the coordinator, 2026-12-15)

1. **Do animationByType and sizeByType resolve in game?** Run 3 shows the spotted skunk drawn smaller than the striped, so the
   size resolves. The spray and handstand play only in a real fight; that is for the user to see in play.
2. **A real spray in C#:** not now. The proposal is parked under "Code for later".
3. **The joey following its mother** (not riding on her back): fine as it is.
4. **Prey:** done. The opossum is on vanilla's wolf and fox prey lists (patches/opossum-prey.json); skunks are on none, and
   bears are left alone.
5. **The opossums and the kit don't stay in their shots.** Answered by run 5: they no longer walk off. `stoptask` by id
   holds them. The empty frames are a render dropout; run 6's A/B tests the fix.
