# Bird model + texture generator

Every bird shape and texture under `Birds/assets/birds/shapes/entity/` and `Birds/assets/birds/textures/entity/` is
generated from `tools/data/birds/<code>.json`. Never edit the outputs by hand; change the data or the rig and rebuild.
The contract with the game code (element names, animation codes, paths) is `docs/MODEL_SPEC.md`.

## One command

```
node tools/modelgen/build.js --preview
```

This builds every species (shape and one PNG per form), validates them and renders the previews and comparison sheets.
The build is deterministic: the same data gives byte-identical shapes and PNGs. It needs Node 22 with no packages; the
comparison sheets also need Python 3 with Pillow, run as `python -P`.

| Command | What |
|---|---|
| `node tools/modelgen/build.js [code ...] [--no-validate] [--preview]` | Build the named species, or all of them. Validates unless `--no-validate`. |
| `node tools/modelgen/validate.js [code ...]` | Validate only. Exits 1 on any error. |
| `node tools/shapepreview/preview.js [code ...]` | Write `tools/shapepreview/out/<code>-<form>.png`: side, front 3/4, top and below (glide), plus a strip of key animation frames. |
| `python -P tools/shapepreview/compare.py [code ...]` | Write `tools/shapepreview/out/compare/<code>.png`: the side render next to the reference photos, scaled to the same bill-to-tail length. |
| `node tools/shapepreview/lineup.js [--ppv 14] [--forms] [--view side\|three] [--out file.png]` | Scale lineup: every species side-on at one pixels-per-voxel scale next to the vanilla tree sparrow, hawk and hen (read from the game install, `--game` or `VINTAGE_STORY`), with a 1-block grid and a player-height bar. Writes `tools/shapepreview/out/lineup.png`. |
| `node tools/shapepreview/render.js <shape.json> <tex.png> <out.png> [--view side\|top\|below\|front\|three] [--anim code --frame f]` | Render one view. |
| `PERSP=d,ox,oy node tools/shapepreview/frames.js <code> <form> <out.png> <cam> anim:frame ...` | Frames side by side; with `PERSP` a pinhole camera `d` voxels away, the bird `ox`/`oy` voxels off the view axis (what a close in-game screenshot sees; a wing's dihedral shows up much more than in the orthographic views). |

What the validator checks:

- required element names, a single `root`, unique names, no zero-size boxes;
- UVs inside the atlas, every face on `#skin`;
- every required animation code is present, with Hold or Repeat per MODEL_SPEC;
- keyframes name existing elements, use complete x/y/z triplets and stay inside the frame range;
- fewer than 46 animated elements;
- no coplanar faces z-fighting in the rest pose;
- one PNG per form, at 2x the UV size, with no face fully transparent.

## Layout

| Path | What |
|---|---|
| `modelgen/species.js` | Loads the data, fills proportion defaults, resolves form inheritance, computes the readability factor `k` and the model length in voxels. |
| `modelgen/builder.js` | Places boxes in absolute assembly coordinates, converts them to VS parent-relative elements and packs the UV atlas (shelf packing, adaptive px/voxel per part). |
| `modelgen/anim.js` | The shared animation library, written in semantic controls, and the keyframe exporter. |
| `modelgen/model.js` | Builds the rest pose, forward kinematics and grounding (feet on y = 0), and samples the animations. |
| `modelgen/rigs/<rig>.js` | Archetype rigs: `passerine.js` holds the shared body plan; `corvid`, `woodpecker`, `hummingbird`, `raptor`, `vulture`, `owl`, `duck`, `heron`, `gull`, `swallow`, `dove`, `quail`, `roadrunner`, `pelican` and `kestrel` extend it (defaults, extra parts in `extras.js`, hooks, extra animations). |
| `texgen/paint.js` | Plumage painter: regions, fallbacks, overrides, patterns, marks and eye. |
| `lib/vsshape.js` | The exact VS element transform and keyframe interpolation. |
| `lib/png.js` | Dependency-free PNG encoder and decoder. |
| `shapepreview/` | Software renderer, preview sheets, comparison sheets, and `refmarks.json` (bill and tail tip pixels in each reference photo). |

## Species data (`tools/data/birds/<code>.json`)

```jsonc
{
  "code": "dark-eyed-junco",          // file name; speciesid = code without hyphens
  "name": "Dark-eyed Junco (Oregon)",
  "rig": "passerine",
  "source": "docs/research/species/dark-eyed-junco.md",
  "measurements": { "lengthCm": 15.5, "wingspanCm": 23, "wingChordCm": 7.6, "tailCm": 6.7, "tarsusCm": 2.1 },
  "readability": null,                 // null = automatic k (2.2 at <=12 cm, falling to 1.0 at 60 cm)
  "extraAnimations": [],               // beyond the rig's list
  "proportions": { ... },
  "forms": { "male": { ... }, "female": { "extends": "male", ... } }
}
```

### `proportions`

All values are fractions or degrees; defaults are in `species.js`.

- **Length shares** (they sum to about 1, bill tip to tail tip): `bill`, `head`, `neck`, `body`, `tail`.
- **Bill**:
  - `billDepth` and `billWidth`, as fractions of the head;
  - `billCurve` (degrees down);
  - `billUpperShare`, the share of bill depth in the upper mandible.
- **Head**: `headHeight` and `headWidth`, as fractions of the head length.
- **Body**: `bodyDepth` and `bodyWidth`, as fractions of the body length; `breastBulge`.
- **Pose**:
  - `posture`: body tilt, nose up, in degrees (thrush about 30, sparrow about 16);
  - `neckAngle`;
  - `headPitch`;
  - `headDrop`.
- **Tail**:
  - `tailShape`: `square`, `rounded`, `graduated`, `wedge`, `notched` or `forked`;
  - `tailWidth`, `tailThickness`;
  - `tailAngle`, raised automatically until the tip clears the ground by `tailClearance`.
  - `tailCup`: deg the outer tail feathers roll when fanned (default 12); fanning also widens (×1.35) and thickens the tail.
- **Wing**:
  - `wingReach`: how far the folded tip reaches along the tail;
  - `wingFoldDepth`: the folded arm's height as a fraction of body depth;
  - `dihedral`: glide dihedral (default 4°), `glideHandBend` (hand droop in glide, + = down);
  - `wingChordRatio`: spread arm chord as a share of the semispan (default 0.4; real birds 0.3-0.45); the spread arm may shrink as well as grow along its chord, so long-bodied birds don't glide on huge rectangles; `handChord`: hand chord relative to the arm's (default 0.95);
  - `wingbeat`: `{ amp, mid, down, fold }`;
  - span and chord come from `measurements`.
- **Legs**: `leg` (tarsus as a share of length), `legThickness`, `toes`.
- **Paint geometry**:
  - `eyeX`, `eyeY`, `eyeSize`: fractions of the head side;
  - `throatLine`: height of the throat/face border;
  - `crownLine`: cap depth above the eye;
  - `crest`: `{ length, height, angle, steps, back, width }`; `steps` > 1 builds a swept-back staircase of plates (each `back` head lengths further back and height/steps higher).
  - `earTufts` (owl): `{ length, height, x, thickness }`, two plates leaning outward. `tailCurl` (duck): black curled feathers on the tail.
  - `tailClearance`: how far (vox) the tail tip must stay above the foot line; negative lets it hang below the perch (owls, raptors, jays).
- **Head placement** (no visible neck): `headOverlap` (how far the head's rear overlaps the body's front-top corner, in head lengths), `crownRise` (head top above that corner, in head heights), `faceFlush` (face flush with the breast front), `headOnTop` (upright birds: head centred on the body's top end, sunk in by `headSink` head heights and moved by `headShift` head lengths; owls, raptors), `throat: false` (no chin filler).
- **Visible neck** (duck, vulture, heron): `neckSegments` (1 or 2), `neckAngles` (deg above horizontal, world), `neckLengths`, `neckThickness` (or `neckVox`, an absolute thickness), `waterline` (swim: share of body depth below water, default 0.36), `neckRetract` / `neckExtend` (angles for the `neckS` control: flight / stalk), `headFront`. Heron rig: `flightNeckS` (default 1, the neck drawn in; -1 flies with it stretched out, as an ibis does); `footTrail` (degrees, any rig) turns the tucked feet straight back; `toeBack` is the hind toe's length as a share of the leg (default 0.42). `neckSegments` may be 3 (low, mid, up); `neckW` and `neckT` give each segment's width and thickness as shares of the head's width and height, so a neck can narrow to the head. `billLowerCurve` tilts the lower mandible on its own (default: with `billCurve`), for a wedge-shaped bill.
- **Other rig options**: `hipX` (legs further back), `legZ`, `footWidth`, `legTuckShrink`, `eyesFront` + `eyeSep` + `eyePx` (owls), `earTufts`, `hookLength` (billHook), `wingFingers` + `fingerLength` (slotted primaries), `wingPointed`, `wingTipStart`, `handChord`, `maxSpanFix`, `soarDihedral`, `soarHandBend`, `waddle`, `headBob`.
- **Vanilla-style detail** (on by default; `round: false` turns all of it off): eye element (`eyeSize`, `eyePx`), `crownCap: false`, `nape: false`, `wingSplay` (deg the folded wing's lower edge stands off the body, default 5), `tailBaseTilt` (deg, default 10), `toeSplay` (deg, default 26), `thigh` (share of leg length, default 0.32) and `thighWidth` (× leg thickness, default 2.2). Leg thickness `legThickness` grows with bird size (× length/8 vox, up to 2×) and is at least `legMin` × length (default 0.04, vanilla-chunky; heron 0.018).
- **Upright large birds**: `taper` (share of body length at the rear carried by a narrower, shallower `lowerBody` box so the bird narrows from the chest into the tail; `taperWidth` × body width, default 0.84, `taperDepth` share of body depth cut from the belly side, default 0.24), `backHeight` (back cap height × body depth, default 0.1; the vulture's hunch), `backEnd` (where the back cap stops, share of body length from the rear, default 0.14).
- **Animation tuning**: `peckLean`, `tailFanAngle` (deg each outer tail plate fans, default 30; long tails such as the magpie's use less).
- **New-rig options** (2026-12-12): swallow `tailFork` (fork depth, share of the tail) and `streamer` (share of each outer plate carried on as a streamer); quail `plume { length, height, x, thickness, angle, count, spread }`, `wattle { length, height }`, `snood { length }`, `beard { length }`.
- **Extra parts** (2026-12-20, any rig, opt-in): `parts: [{ name, parent, x, y, z, pivot, rot, mirror, region, fringe, follow, wingy }]` adds boxes from the data alone (brow ridge, ruff, crest, ragged fringe); the keys are described at the top of `rigs/parts.js`. Overrides pick a part with `roles: ["part:<name>"]`.
- **Opt-in tail and wing keys** (2026-12-20): `tailCock` (degrees a cocked tail comes down as the wings open: ruddy duck), `tailFanTrim: true` (the fan feathers' side faces are cut like the tip, so a rounded tail with a pale tip has no dark corner), `fingerGap` (0-1, the open share of each `wingFingers` slot: broad primaries with narrow slots, condor).
- **Opt-in fixes** (2026-12-21): `cleanEdges: true` gives every face a 1 px gutter in the atlas filled with its own border texels and leaves out faces that are cut away completely, which alone did not remove the hairlines past wing tips (use `cutPlates`); `platesOut: true` puts the right wing's covert and tertial plates on the outside of the arm, as on the left (without it they sit on the inside); `cutPlates: true` (`cutplates.js`) builds plates with cut texels as boxes of their painted texels, so the skin has no transparent texel and nothing shows past a wing tip (the validator then allows none); duck `chest: false` leaves out the rig's upright chest box. Paint: `bars` take `broken` (share of missing texels, three times as many at the sides), `edges` take `straight: true`.

Each rig has `DEFAULTS` (in `rigs/<rig>.js`) that sit between the global defaults and the species' `proportions`.

### `forms`

Each form produces one PNG. `"extends": "male"` inherits everything. Each form has these fields:

- `regions`: a colour per region. A value is `"#hex"` or `{ "color", "pattern" | [patterns], "jitter" }`.
  - Regions: `crown nape supercilium eyeline lores malar face throat breast belly flanks vent mantle scapulars rump coverts tertials secondaries primaries primaryCoverts underwing underPrimaries tail tailUnder tailOuter tailOuterUnder bill billLower billTip legs feet crest`; the owl rig adds `disc discRim discBrow` (fall back to face, crown, disc) and gives the face `hx` (0..1 across) and `hy` (0..1 up) for overrides.
  - A missing region falls back along a chain (nape → crown, flanks → breast, tertials → secondaries ...), so a dull bird needs about 10 entries.
  - Patterns: `streaks`, `spots`, `bars`, `scaling`, `edges` (pale feather edges), `mottle` and `fringe`, each `{ type, color, density, spacing, cell, ... }`. Drawn feathers instead of scattered texels: `dots` (staggered rows of spots: `cell`, `cellC`, `len`, `size`), `feathers` (the rear edge of overlapping feathers: `cell`, `cellC`) and `wavy` (broken cross bars: `spacing`, `run`, `width`) and `crossbars` (fine dashes in rows, each row moved on: `spacing`, `run`, `gap`, `shift`).
- `eye`: `{ iris, pupil, glint }`.
- `overrides`, applied in order (`ragged: 0.15` makes the edges of an override's `u`, `height`, `hx` and `hy` ranges uneven, texel column by column). Each is `{ regions | roles, u, d, along, height, outer, faces, paint | region }`.
  - `regions` may name a group: `head`, `underparts`, `upperparts`, `wing` or `tailAll`.
  - `u` runs down the underside and is landmark-indexed, so ranges mean the same on every bird: chin 0, throat 0.15, upper breast 0.3, lower breast 0.5, belly 0.7, vent 0.9, undertail 1.
  - `d` runs along the back: forehead 0, nape 0.2, upper mantle 0.4, lower back 0.75, rump 1.
  - `collar` (with `collarTilt`, default 40°) is the distance behind the body's front-top corner along a plane tilted from vertical, in body lengths: ranges in it wrap around the bird like a collar or hood edge. Examples: junco hood `[-9, 0.58]`, thrush breast band `[0.47, 0.6]` at tilt 55.
  - `marks`:
  - `wingBars {color, count, at, width, until}`
  - `primaryPatch {color, from, to}`
  - `underwingBar {color}`
  - `tailCorners {color, size, lateral, central}`
  - `eyeRing {color, style: full|broken|upper|lower|rear, width}`
- `style {saturation, contrast, brightness, noise, mottle, edge, gradient}` (optional, per form): overrides the vanilla-style texture treatment in `tools/texgen/paint.js` (`STYLE`: saturation 0.74, contrast 0.86 around mid-grey, brightness 1.06, noise 0.075, 2x2 mottle 0.07, plate rim 0.84, countershading 0.07). `flecks` (0.07, warm and cool hue per texel) and `cells` (0.1, lighter and darker feathers): low on a white bird, or it shimmers.
- `replaceOverrides` / `replaceMarks: true`: an extending form replaces the parent's lists instead of appending. `removeMarks: ["type"]` drops marks by type.
- `proportions` (optional): body proportions for this form, merged over its parent form's, then over the species'. Use it
  when the sexes differ in build (a pheasant or grouse hen with a short tail). Forms with the same effective override share
  one shape: the first form's is `<id>.json`, each other one `<id>-<form>.json`, and gen-species maps it with
  `client.shapeByType`. `sizeScale` (default 1) scales the whole form, for a hen that is smaller overall; the texture
  painter takes the same per-form sizes.


## Adding a species

1. Copy the closest existing JSON to `tools/data/birds/<code>.json` and set `measurements` from the research profile.
2. Tune `proportions` against side-on photos.
   - Add the photo's bill-tip and tail-tip pixels to `shapepreview/refmarks.json` (`{ "<code>": [{ "file", "form", "bill": [x,y], "tail": [x,y] }] }`). Photos and their credits live in `docs/refs/<code>/` (`refs.json`).
   - Run `node tools/modelgen/build.js <code> --preview` and compare `out/compare/<code>.png` until the silhouette matches.
3. Paint the regions, then add the field marks with overrides and marks. Check that the bird reads at a glance in the small strip frames.
4. The validator must pass, and the C# species data must reference the forms by name.

## Adding a rig

The easy way: `Object.assign({}, require('./passerine'), { name, DEFAULTS, ANIMATIONS, LIB?, extraBuild?, extraPose?, classifyHook?, extraContext? })`
(see `owl.js`, `duck.js`, `heron.js`). `extraBuild(b, g, sp, densities)` adds parts after the base build,
`extraPose(model, c, pose, out)` adjusts poses, `classifyHook(model, texel)` overrides regions, `extraContext(model, ctx)`
sets animation context (e.g. `flightNeckS`). A completely different body plan is a module in `modelgen/rigs/` exporting
`{ name, REQUIRED, ANIMATIONS, build, applyControls, classify, mask, landmarks, animContext, finalize }`. Register it in
`rigs/index.js`.

- `build(model)`: add boxes with `model.b.add(name, parent, fromAbs, toAbs, originAbs, { role, side, density, faces, hidden })` in absolute coordinates. The bird faces −X, sits centred on x = z = 8 and has its feet at y = 0. Store any geometry you need in `model.g`.
- `applyControls(model, c)`: map the semantic controls in `anim.js` (`bodyPitch`, `crouch`, `headYaw`, `wingSpreadL`, `handFoldL`, `legTuckL`, `tailFan` ...) to per-element `{rx, ry, rz, ox, oy, oz, sx, sy, sz}`. The rest pose is `applyControls(defaults())`; keyframes are exported as pose minus rest. A new rig reuses every animation in `anim.js` through these controls.
- `classify(model, texel)`: return `{ region, ...tags }` for a texel, given its element role, face and element-local fraction `f`.
- `mask(model, texel)`: return false for texels that should be transparent.
- `landmarks(model, W)`: return the `u`/`d` polylines and centre.
- `animContext(model)`: per-species numbers the library needs, such as the peck lean solved so the bill reaches the ground.
- `finalize(model)`: rest fixes that need forward kinematics.
- Rig-specific animations go in `anim.LIB` (`{ frames, end, keys(), at(f, ctx) }`) and in the rig's `ANIMATIONS` list.
