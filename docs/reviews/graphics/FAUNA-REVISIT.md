# Fauna: things to revisit

On 2026-12-15 the user decided to ship the new West Coast species **as they are**. Visual refinement stops here and resumes later.
This file is the list to start from when it does. It records each species' last grade (out of 5, graded by the coordinator from
in-game crops), the known faults with the largest first, and the fix runs that were already queued when work stopped.
The target bar was 4.5. Every species is below it.

Side-by-side review sheets (a reference photo beside the latest in-game shots, one row per species) are in
reference/photos/graphics/review-sheets/2026-12-15/index.html. That folder is local only and never added to git; species_sheets.py
in it rebuilds the sheets.

Method when work resumes: read FAUNA-2026-12-14.md, "Methodology review 6". Fix one fault per batch (the largest one a player
would notice), make a photo overlay before and after, run stepcheck before queueing, and treat a run under 90% frames as a rig bug.
Use the far freeze plus teleport-back for every shot.

## By species

| Species | Last grade | Largest known faults | Queued when paused |
|---|---|---|---|
| Cougar | adult 4.0, kitten 3.6 | Batch 8 (64556, 13/14) added the tuck-up: the belly line now rises toward the hind legs. The body is still too short (1.35 width/height against 1.95 in the photo) and the head reads small against the trunk. | done |
| Orca | 3.95, calf 3.7 | Closest to the bar. Check the calf's head. r5 (18249): the pod surfacing at sea reads well, fins above the water. | done |
| Gray whale | 3.7 (r5) | r5 softened the knuckles and showed the flukes; the body is still a long even cylinder, with no taper from mid-body to the stock. | done |
| Humpback whale | 3.65 (r5) | r5 deepened the stock and the sea camera now stays above water. The head's rostrum is still flat and wide with no knobs (tubercles) on top. | done |
| Western rattlesnake | 3.85, hatchling 3.6 (r6) | r6 (55015, 17/18) shows the hatchling coiled and patterned (the plain stick in r5 was an uncoiled frame) and the adult's broad triangular head. The coil is a ring of even segments with a hole in the middle; a real resting coil is a tighter, stacked spiral with the head resting on top. | done |
| Western fence lizard | 3.6 | r6 slimmed the feet. | done |
| Horned lizard | 3.55 (r6) | r6 laid the horns back and tinted them tan: more correct, but the crown of horns behind the head now barely shows from the usual 3/4 view, so the head reads as a plain box. The horns want to stay pale and stand a little up. | done |
| Pronghorn | buck 3.8, doe 3.7, fawn 3.55 (r7) | r7 (18137, 8/9 frames; the buck's side touched the frame edge) fixed the fawn's black eye patch. Buck from the front: the chest is a separate flat plate standing proud of the neck, and the body is a straight box; the fawn's legs are long, even sticks. | done |
| Sea otter | float 3.75, ashore 3.4, pup 3.4 (r8) | r8 (44571, 11/11 frames) fixed the pup's gaping mouth. The adult's face still shows a wide black mouth bar that reads as an open box; the nose and mouth want to be a small dark nose pad over a pale chin. Pose ashore. | done |
| River otter | 3.5 (r8) | r8 captured the side view at last: long low body and pale throat read well. The body is four even box segments; it wants a taper to a thicker tail root and a flatter, wider head. | done |
| Hoary marmot | 3.75 | Batch 9 (35991 rerun, 18/20) shows no visible change in the side view. The body is a single long box; a marmot is a heavy, low pear shape, widest at the hips. | done |
| Yellow-bellied marmot | 3.6 | As the hoary marmot (batch 9). | done |
| American pika | 3.4 | The young pika's eye is a 3-pixel black patch (stepcheck finding). The pika is so small that the grade crop picks up the plot edge instead of the animal: the scenario wants a closer camera for it. | done |
| Feral horse | 3.6-3.7, foal 3.5 | Batch 8 (26941, 10/16; six frames empty or cut off) is regenerated with walk and canter. Bay stallion side: the body is a tall, deep rectangle and the neck is short, so the head hangs low in front of the chest; a mustang's neck rises from the withers and carries the head higher. Walk and canter are a feature in progress, not a revisit. | ride test 19248 queued |
| Burro | 3.6 (batch 8) | Batch 8 gave the jack a visible eye and a thin tail with a dark switch at the tip: closer to the photos. No usable foal or jenny side shot yet. | done |
| Desert tortoise | 3.65, hatchling 3.45 | — | turtles 32748 |
| Western pond turtle | 3.45 (run 9) | Run 9 (32748, 8/11; three tortoise and water frames empty) shows the raised shell (0.33 of its length) with a low ridge down the middle: it now reads as a shallow dome. The head is still a long, flat block; the real head is short and rounded, with a pale throat. | done |
| Snowshoe hare | summer 3.6, winter 3.6 | Batch 10 (36063, 8/11; brush rabbit and summer side empty) added a haunch box on each side. In game it reads as an upright rectangular block standing in front of the tilted rump, not a rounded haunch: no better than the slab it replaced. Next try: shape the haunch by tilting the rump's own lower rear (a wedge) instead of adding a level box. The winter coat has no seasonal switch yet. | done |
| Desert, brush and mountain cottontails | 3.55 | Same haunch block as the hare (batch 10, 36063). | done |
| Virginia opossum | 3.6 | — | skunk/opossum 8068 |
| Striped and spotted skunks | 3.6 (run 8) | Batch 10 (8068, 11/14; the opossum's three misses were too small in frame) gives the skunk's real arched back and low head: the biggest jump of the pause. The tail is two square boxes; a skunk's tail is a full plume, widest in the middle. | done |
| California ground squirrel | 3.5 | Body reads as a brick of even width; the alert pose bends oddly at the neck. | — |
| American beaver | 3.5 | Back is a flat-topped brick. A real beaver is hunched: highest over the hips, head carried low. This was the next fault, not started. | — |
| Mountain beaver | 3.45 | — | — |
| Fisher, Pacific marten, wolverine | adults 3.6-3.8, kits 3.5-3.6 (qa-mustelids r2, runs 18604 and 15936) | Silhouette push (batches 9-13): chest tilted over a longer, lower back, longer legs on a slimmer trunk, thick tapering tails; the wolverine compact and bear-like with short thick legs at the chest front and abdomen rear and a pale side band; the fisher's loin step removed; the marten's bib shows at 3/4. 3/4 camera fixed. Still wrong: the marten's boxy head and slab ears, block legs and tails, the wolverine's visor face, faint arch from the side; none at 4.5. The scenario freezes with stoptask lists, which only worked by luck: use ShotBot `freeze` for any rerun. | revisit later (head shapes next) |
| Harbor seal | 3.55 (r2-7 plates-a), pup 3.4 | 20429 gave a longer, smoother taper. The dark spots on the flank now read as letters ("P D U" shapes): the spot generator needs rounder, irregular blotches with no straight strokes. | done (plates-b 20463, water 20496 still queued) |
| Steller sea lion | male 3.45, female 3.3 | 20463 (15/16) captured the male's side at last: the heavy neck and chest read right, but the head is a staircase of stepped boxes; it wants one skull box plus a muzzle step (review 6's head budget), the rest paint. The female looks much like the California sea lion's. | done |
| California sea lion | male 3.4, female 3.4 (20429) | 20429 gave the female a thicker neck and a longer body that reads more like a sea lion. The male was lost from 4 of his 5 shots (he drifted out of frame): the scenario's freeze for him needs the teleport-back. | done |
| Northern elephant seal | bull 3.35, pup 3.35 | 20463 captured the bull's side at last: a long even body with a blunt head and no proboscis, the bull's defining feature (the drooping trunk nose over the mouth). The bull reads as a box from the front. | done |
| Bobcat (Felinae skin) | not regraded lately | — | — |

## Rig and scenario debts

- New rodents: 10 of 23 frames were empty in run 7168. Its scenario needs the far freeze plus teleport-back.
- Pinniped plates: the Steller male and elephant bull side shots come back empty.
- Swim and water AI (beaver, otters, pond turtle) have not been seen in a water plot.

## Ideas held for later (not started)

- Beaver dams and lodges: a beaver AI task, or worldgen beaver ponds on small streams (rodents-r1.md, "Open questions").
- Sounds: a licensed California ground squirrel alarm chirp and a beaver tail slap. Vanilla sounds are reused for now.
- The snowshoe hare's winter coat switching with the season.

## Gameplay checks (horse, burro, elk)

- Riding works (gait diag 38905, 690 passed, 0 failed): tamed horse, burro and elk took bridle and saddle (burro bridle on try 3,
  tries 1-2 hit its neck box), mounted, and ran the ladder. Ridden m/s is about 136 x movespeed:
  horse walk 2.71 (walk anim), trot 5.43 (trot), canter 7.60 (canter), sprint 11.57 (run); burro trot 3.94, sprint 8.0-8.4; elk trot
  3.94, sprint 9.3-10.7. Each gait plays its own animation (idle(1.0) is listed next to trot on all three, vanilla's elk too).
- Open: slowing down and stopping are untested. Every ride's down taps sent "walkback" (the hotkey is walkbackward); fixed in 61ccffb9.
- Speeds judged against the player, not real m/s (user, 2026-12-15): the player walks about 2.5 m/s and sprints about 5 (about 1.8x a
  real person), so trot, canter and gallop already sit in the real horse-to-person ratios. Only the walk was raised, 0.020 to 0.023
  (about 3.1 m/s, 1.2x the player's walk, as a real horse to a person).
- Taming passes end to end for both: burro in ride 38942, our horse in ride 39567 (foal ate grain, semitamed, bridle and saddle, saddle
  break, tamed, ridden). New walk measured 3.14 m/s with walk(1.0). The down taps step canter -> trot -> walk (horse) and trot -> idle ->
  walkback (burro, elk), and the horse stopped on the stop tap.
- Closed 2026-12-16 (diag 43746, 707 passed; ride 43956, 835 passed; both 0 failed; details in equids-r2.md): horse walk 3.11, trot
  5.42, canter 7.60, sprint 12.21 m/s, the same on the way down, and the stop tap stops it; burro trot 3.94, sprint 8.4; elk trot 4.9,
  sprint 10.9. Both our horse and burro go wild foal -> fed -> semitamed -> tacked -> saddle broken -> tamed -> ridden -> led (about 9-10
  blocks behind the walking player). The rig freeze (`/rw freeze`, 90f97744) holds every animal at 0.00 and no aim missed.
- Left as is: the burro and elk have no walk gait, so their third down tap reaches walkback (vanilla gait order) and the stop tap
  can't go lower. Optional change: stop them on the second tap.
- Density: the in-game check (ownfauna-check, 55790) loaded about 73 mountain beavers, 63 brush cottontails, 42 opossums and about
  80 skunks in one square kilometre of the Alsea valley (vanilla's red fox: 77 there). Whether to thin the new small species is the user's call.

