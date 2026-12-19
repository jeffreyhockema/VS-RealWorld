# Graphics push: workflow and rubric

Goal: every Asset Pack asset (trees, plants, ground blocks, wood products, animals, birds) reads as a top-tier Vintage
Story asset: it could ship in vanilla. Decided with the user on 2026-12-13:

- **May change:** textures, colour maps, shapes and box models, animations, growth stages; replace vanilla stand-ins with
  our own native assets (vanilla European heather for the alpine heathers, silver torch cactus for cholla). Not allowed:
  worldgen data re-bakes, removing species, changing spawn or placement rules except where a stand-in is replaced.
- **Vanilla look, reality-shaped:** keep each species' identity (silhouette, markings, colour pattern, size order); pull
  palette, saturation, contrast, texel density and box style into vanilla's bands, the way vanilla stylises its own real
  animals and trees.
- **Judge:** the coordinator session grades every asset against the rubric below; the user checks the gallery at
  checkpoints and can overrule.

## The loop (per asset family, one agent each)

1. **Baseline sheet.** For every asset in the family, one image: ours | the nearest vanilla asset at the same scale and
   light | a real reference photo (reference/photos/, untracked; save new photos there, never git add). Use the offline
   renderers first (tools/assets/shaperender.py, treerender.py, treepreview.py; tools/assets/fauna/*_preview.py;
   tools/birds/shapepreview) and the numbers from tools/assets/stylecheck.py. Write the sheet into
   reference/photos/graphics/<family>/r<N>/ and list it in docs/reviews/graphics/<family>-r<N>.md.
2. **Self-score** each asset 1-5 on every rubric line, with one sentence of evidence each. Order the family weakest first.
3. **Fix weakest first.** Change the generator scripts (tools/assets/..., tools/birds/...), not hand-edited outputs,
   so results are repeatable. Re-render offline after every change; iterate offline until the asset scores 4+ everywhere.
4. **In-game check, batched.** Only when a batch of assets is offline-good: queue ONE rig run for the family's scenario
   (tools/clientrig/scenarios/...; add shots if needed). The rig queue is shared and serial (5-18 min a run), so never
   queue more than one run at a time per family. Always pass the world settings a scenario needs (4th queue.sh argument).
5. **Checkpoint.** Stop and report to the coordinator: the round doc, sheet paths, in-game shot paths, self-scores,
   commits. The coordinator judges and resumes you with verdicts. An asset is done when the coordinator grades it 4.5+
   on every line in game.

## Methodology review (every two rounds)

Asked by the user on 2026-12-14. After every two graded rounds of a family (and across families at the same time), the
coordinator stops and reviews the method, not just the assets, before resuming anyone:

- **Is it converging?** Score deltas per round for each asset. Two rounds with under +0.25 on the weakest line means the current
  approach has stalled for that asset: change approach (new shape instead of re-proportioning a vanilla rig, painting from
  vanilla pixels instead of procedural noise, different reference photos or cameras), don't run a third round of the same.
- **Are we measuring the right thing?** Did offline scores predict the in-game grade? Where they diverged (renderer caveats,
  lighting, colour maps), move judging to whichever source held, and fix the tool if cheap.
- **Where did the time go?** Rig runs lost to framing, wrong scenarios, unloaded textures or queue waits; agent claims of
  "fixed" that did not hold. Fix the tools or the brief.
- **Lessons to carry.** Anything one family learned (a trap, a technique, a better reference) goes into this file or the family
  brief, so the remaining families start with it.
- **Re-plan the rest.** Order the remaining assets by gap times visibility; reassign or merge agents; decide which assets need a
  user checkpoint.

Agents add a short "Method notes" section to each checkpoint report: what worked, what wasted time, what they would change.
The coordinator writes the review into the family's round doc (or the push's brief) and reports the changes to the user.

## Pre-flight and post-run checks

About a quarter of early runs were partly ungradable (animals against pen walls or cut off, a horse on the wall, a goat in
front of a pot, a texture edited that the game never loads). These three tools (tools/clientrig/) catch that before the
coordinator spends grading effort. They need only Python with Pillow and numpy.

1. **Before queueing: `python tools/clientrig/assetcheck.py [--since <rev>]`.** Default scope is HEAD~1 plus uncommitted and
   untracked files. Every changed texture must be referenced by a blocktype, itemtype, entity or shape JSON of its domain
   (variant patterns and numbered variants are expanded; "wildcard only" means it matched through a `{type}` or `*` pattern,
   so confirm it is the file the game picks). It also lists, for each changed blocktype/entity JSON, the texture files it
   resolves to. Exit 1 = ORPHAN: you edited a file nothing loads (often a renamed texture, or a generator still writing the
   old name). Fix it before queueing. It cannot see textures chosen in C#.
   It also always checks the **colour-map budget**: vanilla's colour maps (26) plus every season map our patches add to
   `game:config/colormaps.json` must total **at most 40**. A 41st crashes every client at start-up
   (IndexOutOfRangeException in ClientWorldMap.PopulateColorMaps; on 2026-12-13 a 41st map crashed every rig run). We are
   at 40 now, so a species that needs a different colour reuses an existing map or bakes the colour into its texture. Do
   not add a map. Rig builds copy the working tree, so even an uncommitted extra map breaks every agent's runs.
   **Also before queueing: `python tools/clientrig/scenariocheck.py <scenario.yaml> [--mods <dir>]`.** The game answers "ok" to
   `/entity spawnat <code>` when the code does not exist and spawns nothing, so a scenario of unknown codes "passes" a long run
   with empty shots (24 minutes lost once). The check finds every `/entity spawn`/`spawnat` code, expands variantgroups
   (plus the variant states our patches add, e.g. felinae's lynxrufus, and skipVariants) and exits 1 listing each unknown code
   with its line. `game:` reads the game folder, our domains the repo; other mods need `--mods <dir>` (unpacked folders,
   `<mod>/x/` as in reference/mods, or .zip read in place), else the code is "unverified (mod not given)" and does not fail.
   `queue.sh add` runs it for you (passing REALWORLD_RIG_MODS) and refuses a bad scenario; REALWORLD_RIG_NOCHECK=1 overrides.
   **Zipped mods:** rig.py's server only used mod folders holding a modinfo.json, so a `--mods` dir of .zip files loaded
   nothing, silently. It now unpacks each .zip into the run's server mods (and exits with a clear message if a zip cannot be
   unpacked or has no top-level modinfo.json). Folder mods behave as before.
   **Time of day drifts?** Cause (2026-12-15): the server's autosave pauses and resumes the server, and the resume logs "A client
   reconnected, resuming game calendar" and restarts a calendar that `/time stop` had stopped (it is not a real reconnect; the
   same line also appears once at join, harmlessly). Plates fell from 201 to 92 over a run. Fixed in rig.py (read fresh at run
   time, so queued runs benefit): autosave is off in every rig run (`REALWORLD_RIG_AUTOSAVE=1` turns it on), and if the line
   still shows up after the scenario set the time, the rig re-sends the scenario's last `/time set` and `/time stop` before
   the next step (noted in the report). Scenarios that never set the time are untouched.
   **"Screenshot failed ... being used by another process"** (otters run 20261215-042648-49981): the game names screenshots by
   the second in the one shared %USERPROFILE%\Pictures\Vintagestory folder (not redirectable: GamePaths.Screenshots has no
   setting), so two clients writing in the same second collide. ShotBot's folder lock should keep lanes apart, and now it
   also hooks the client log: on that error it does NOT take the newest file (the other lane's frame) but retakes the shot
   after a random pause, up to 3 more times; after that the shot has no file and its step fails. rig.py's `expect_no_log`
   ignores that error pair. ShotBot is rebuilt from source at the start of each run, so queued runs get this too.
   **Later plots darker (weather, not light)?** ShotBot now logs the light before every shot ("light <shot> ..." in the rig's
   bot/log.txt: block and sun light at camera and floor, rain-map height and overhead, hour, daylight, sun vector, and the blended
   ambient: scene brightness, fog, cloud density). Lagomorph plots 5 to 8 had identical block light, open sky, the same hour and
   sun; what changed was cloud density 0 -> 0.78 and scene brightness 1.0 -> 0.71 (plate grey 210 -> 103). Cause: weather is
   simulated per 512-block region and `/weather set clearsky` only sets the regions loaded at that moment (and `seti`/`setir`
   only the current one); walking 170 m north loads a region with its own pattern, a heavythunder event and 73% precipitation.
   rig.py now re-sends the scenario's `/weather set <pattern>` (plus `setev noevent` and `setprecip -1` for a clearsky) before
   a shot that follows a teleport; scenarios that never set weather are untouched. Scenario authors: after a tp to a new
   plot, send `/weather set clearsky`, `/weather setev noevent`, `/weather setprecip -1` yourself if you shoot soon after. Not `setprecip 0`: no rain falls, but the game
   still lays half of the rain clouds (cloudiness = value + 0.5) over every loaded region, a grey ceiling with straight edges.
   **Also before queueing, for any shape or texture change: `python tools/clientrig/stepcheck.py [name ...]`** (shapes and textures
   only, 2 s for everything, exit 1 on findings, `--warn-only` to print without failing). It encodes the two faults that came
   back after review 5 (see FAUNA-2026-12-14.md, reviews 5 and 6). Run it with shapecheck and densitycheck; fix each finding or
   write in the round doc why the step is real anatomy.
   - **Young eyes** (shape or texture name matches baby/pup/kit/calf/foal/fawn/leveret/...): finds the eye (an element named
     eye/pupil, judged on its side faces; else a compact dark patch on a head side face) and flags a pixel under 0.35 of the
     head's median luminance (or all channels under 40 on a head lighter than 70) when there is more than one of them (one black pixel passes, as on vanilla's young), and an eye larger than one texel (more
     than 2x2 PNG pixels). On large young animals (equid, cougar, pronghorn, pinniped, whale, bear, deer) size alone is only
     a finding above 2x2 texels; more than one black pixel always is. A dark-mid texel at about 0.5 passes. The foals' "7-8 px wide" was
     a hidden face (the eye is a bar through the skull; its end faces show 1 px, half a texel, of black), now not measured.
     Vanilla's own young eyes are one pure-black pixel (deer, pig, wolf cub), hence the default `--black-px 1` (`--black-px 0` flags it).
     It cannot tell the old leveret (0.5, one texel) from the fixed one (0.7): a taste change, not a rule break.
   - **Steps** (head and trunk boxes; legs, feet, tails, ears, horns, fins, eyes, hair excluded by name): errors are a box
     standing out of the box it sits on by more than 1.5 texels (0.75 units at 2x; vanilla's own steps run 1.1-1.5) on top,
     left or right; a head box reaching past its host's front but narrower than it by more than 1 texel a side (a muzzle plug);
     and a cheek/jowl box flush with or outside the skull. Warnings (printed, exit stays 0): a trunk box rising exactly 1 texel
     over its host (a lid; the same inset 1-texel crown on a head is allowed) and a head chain of more than 6 named boxes (not
     ears, horns, eyes; vanilla uses up to six). Joints rotated more than 12 degrees are skipped, and so are whale body slices
     (b00a..b11e).
   - **Known false positives:** real anatomy (a moose hump, a beaver's cheek pouch, a mane's neck steps), and a box in a name
     the lists don't know (unnamed boxes inherit their parent's class). At these defaults `--vanilla` (same limits) gives 32
     findings and 17 warnings in 30 of 246 mammal shapes: 8 are steps (moose hump, two nose bridges, pig cheek, three mouflon
     neck, raccoon jaw) and the rest are vanilla's black young eyes. Flags: `--proud N`, `--black-px N`, `--root DIR` (another
     tree, e.g. an old commit from git archive), `--eyes`, `--steps`, `--birds`, `--verbose`, `--warn-only`.
   **Run time.** A run is stopped after 25 minutes (exit 124, no report.md). scenariocheck (and so `queue.sh add`) prints an
   estimate from the scenario's steps (startup 3 min, sleeps as written, a shot 4.7 s, a bot command 1 s, `ready` 3.5 s, plus the
   weather re-apply after a teleport) and warns above 24 min: split such a scenario in two files and queue both. (A 28-minute
   pinniped run was cut at step 1226.) Every run now keeps the ShotBot log, with the light lines, in `<out>/<scenario>/bot/log.txt`;
   a timed-out run also gets its console, client and server logs, chat, shots and a TIMEOUT.txt in that same `<out>/<scenario>/`
   folder (queue.sh run still copies the rig's files to `<out>/` itself; the copy under `<scenario>/` is the one to read).
   **Ride and tack verbs (ShotBot, 2026-12-15).** `bot: lookatap <code-part> <AP>` aims at the centre of that attachment point's
   selection box of the nearest matching entity and keeps following it every frame until the next look/lookat/camyaw/orbit; it logs
   whether the crosshair then selects the slot's box ("OK (the slot's box)" or the box it hit instead: another box can stand in the
   way, e.g. a head in front of MidAP, so stand at the animal's flank; freeze the animal first (`bot: freeze <code-part>`, below), it wanders out of
   reach in seconds). `bot: use <ms> [hotkeys...]` holds the right mouse button for ms with the hotkeys held (`use 300 sprint` =
   Ctrl + right click; the keys go down 150 ms before the button and stay down until it is released, because the client sends a key change in its own packet on its next tick and a same-frame click reached the server without Ctrl (a saddle on MidAP mounted instead of attaching); tested: it equipped game:hoovedwearables-head-bridle2 onto a tamed elk's HeadAP) and logs the held stack and the
   crosshair target before and after. `bot: drop [n]` drops n single items from the active slot (tested 20 -> 18); the game's
   `hotkey dropitem` handler does nothing when called with an empty key combination (tested: stack unchanged), use `drop`. `mark`
   lines now end with the clock to the millisecond and unix ms (`... 10:16:19.940 1797358579940`). `cmdseq` lines now go out every
   frame (54 ms per line measured for a 40 ms gap, was about 270 ms) and the real time is logged ("cmdseq: 8 lines in 428 ms").
   `bot: anims <code-part>` logs the animations running on the nearest matching entity in one line, e.g.
   `anims tamedhorse: walk(1.0) idle(0.0)  [game:..., 3.2 blocks]` (code and easing factor, 1 = fully on, 0 = easing out; only
   active or still-running animations are listed), for recording which animation runs at each gait.
   **Freezing an animal.** `rmbh taskai` alone does NOT stop an animal that is mid-walk: it only removes the behavior, the walk controls stay
   set and the animal keeps walking (an elk still showed `walk(1.0)` and drifted; ride run 852, horse run 7412 and gait diag 39520 saw the same).
   `/entity cmd ... stoptask <code>` does not help either: it matches the task's optional `id` field, which no vanilla or Asset Pack task sets,
   so it stops nothing (it answers "task stop executed" regardless). The recipe is `bot: freeze <code-part>`, which sends the server command
   `/rw freeze <exact entity code> 96` (Asset Pack, `RigFreeze.cs`): the active AI tasks are stopped (the path traverser is zeroed), taskai is
   removed, the walk controls and horizontal motion are cleared. It acts on every loaded animal of that exact type within 96 blocks, then
   samples the position twice, 1 s apart, and logs `freeze tamedhorse (realworldassets:tamedhorse-bay-male-adult): STOPPED (moved 0.00 blocks
   in 1 s)` or `STILL MOVING (x blocks)`. Evidence (gait-diag setting, animals spawned 1.5 s before): old recipe STILL MOVING 0.88 and 0.91
   blocks, still walking 11 blocks away 5 s later; `/rw freeze` STOPPED, `idle(1.0)`, same position 5 s later, and `lookatap` + `use` hit
   (`crosshair on ... selectionBoxIndex 1  OK`). The animal then stays frozen for the rest of the run (no taskai); the entity's idle animation
   may show. `bot: anims <code-part>` also logs the entity's position.
   scenariocheck flags unknown `bot:` verbs (a typo is a silent no-op) and wrong arguments of these three.
   **Login race.** The rig takes a machine-wide login lock (%LOCALAPPDATA%/realworld-rig-login.lock) from client start until the
   world is reached, and relaunches the client at once on "Bad game session" (up to 4 attempts) instead of waiting 15 minutes.
   A client that exits at once with code 0 handed itself to another running client (single-instance pipe; run 52255 lost a run to
   it, and the running client would have left its world for our server): rig.py now takes %LOCALAPPDATA%/vs-client.lock (the other
   projects' protocol) for the first 25 s of each client start, checks no other client runs, and relaunches (up to 5 attempts, also
   for "Bad game session") instead of failing.
   **Waiting for other projects' locks.** Another project holds vs-client.lock for its whole run (a pinnipeds run timed out at 25 min
   with its server up and no client, behind a 'backrooms' run). rig.py now waits for the lock BEFORE starting the server, logs each
   minute ("waiting for vs-client.lock held by <owner> (N min so far ...)"), writes "waited N min for vs-client.lock (held by ...)"
   into the report's notes, and counts only active time against the 25-minute limit (its own watchdog exits 124; rig-locked.sh's
   outer `timeout` is a 2-hour backstop). The same goes for waiting for a running game client and the rig login lock.
   **A lane's own folders (run 45546).** The lane lock was judged stale after 45 minutes while that run waited for vs-client.lock; a second
   run took the lane, wiped the first run's folders (its server then found no mods and died in selectPlayStyle) and shared its logs. Now
   rig-locked.sh keeps the lane lock fresh with a heartbeat while the run lives; rig.py waits for vs-client.lock before it touches
   anything, copies the server mods right before the server starts and refuses to start without the realworld mod, fails at once with the
   crash's first lines when the server exits or writes server-crash.log (not after 10 minutes), and reports only logs written during
   its own run, and no client log or chat when its client never started.
   rig-locked.sh builds a second time when the only build errors are MSB3030 ("could not copy ... not found": a file deleted from
   the shared tree mid-build).
2. **In the scenario: use the plate pattern.** Copy tools/clientrig/scenarios/_fauna-shot-template.yaml (animals, plants and
   pots). Per subject: kill everything in range, sleep, fix the camera, take `<name>-plate` (empty), then spawn or place the
   subject, wait about 1.5 s (animals), and shoot `<name>`. Fresh spawn per subject, shoot before it wanders, one plate per
   camera pose. The camera must be fixed (`look`, not `lookat`/`orbit`) so plate and shot line up.
3. **After the run, BEFORE reporting:**
   - `python tools/clientrig/shotcheck.py <out dir>` writes `<out>/shotcheck.md`: PASS, FAIL (box touches the frame edge, covers
     under 3% or over 70%, centre outside the middle 60%) or "no plate" per shot. Exit 1 on any FAIL.
   - `python tools/clientrig/gradesheet.py <out dir> [--prev <previous run's out dir>]` writes `<out>/grade/<shot>.png` (the
     subject cropped at full resolution; LEFT = previous run, RIGHT = new with `--prev`) and `<out>/grade/index.md`. Point
     the coordinator at grade/, not the raw 1920x1080 shots.
   - **If shotcheck FAILs, fix the scenario and requeue. Do not ask the coordinator to grade a run with failing framing.**
4. **Shoot only what is still open**: the assets not yet at 4.5+ on every line, plus one vanilla reference for scale and
   light. Do not re-shoot finished assets; every extra shot costs a minute of rig time and a minute of grading.

## Rubric (score each 1-5)

| Line | 5 means |
|---|---|
| Silhouette | Recognisable species from 20 blocks at a glance; proportions right; reads well at vanilla view distances. |
| Palette fit | Hue, saturation and value sit inside vanilla's bands for the kind (stylecheck); no colour pops out of a vanilla scene. |
| Value and contrast | Light/dark structure like vanilla's: clear form shading, no muddy or flat areas, no harsh noise. |
| Pixel style | 32 px per block face (or vanilla's entity texel density); hand-pixelled look; no photo noise, no blur, no banding. |
| Detail and identity | Species marks present and correct (bark pattern, leaf shape, plumage, markings), at vanilla's level of detail, not more. |
| Model craft | Box count and layout like vanilla's comparable asset; no gaps, z-fighting, floating parts, stretched UVs; tidy pivots. |
| Animation (animals, birds) | Idle, walk/fly, other states play smoothly and plausibly, matching vanilla's motion style. |
| In context | Sits naturally beside vanilla assets in game under day light, at dusk, and through seasons (colour maps). |

## Rules for agents

- Read docs/VEGETATION.md "Quality bar", the family's earlier reviews in docs/vegetation/reviews/ and docs/reviews/, and
  the generator scripts before changing anything.
- Commit only your own files with an explicit pathspec: `git commit -m "..." -- <files>` (several sessions share this
  working tree and stage things). Never push. Trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Builds go to a scratch folder (`dotnet build -o <scratchpad dir>`), never into the user's Mods folder.
- Never touch %APPDATA% realworld data or D:\RealWorld. No worldgen re-bakes.
- Asset domain is `realworldassets` (folder realworldassets/); the old westcoast names must not come back.
- Run tools/assets/validate.py after asset changes.
