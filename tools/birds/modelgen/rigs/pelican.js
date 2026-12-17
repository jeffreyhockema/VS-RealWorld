// PELICAN rig: the brown pelican. Heavy body on short legs set well back, webbed feet, a long neck held in an S with
// the head pulled back on the shoulders and the huge bill resting on the breast, a long flat bill with a deep pouch on
// the lower mandible, broad slotted wings, short tail. Extras: swim (floats high) and soar; flies with the neck folded
// (neckS +1, P.neckRetract) and the bill on the chest.
'use strict';
const duck = require('./duck'), A = require('../anim');
module.exports = Object.assign({}, duck, {
  name: 'pelican',
  ANIMATIONS: A.COMMON.concat(['swim', 'soar']),
  DEFAULTS: { bill: 0.26, billDepth: 0.3, billWidth: 1.0, billCurve: 4, billUpperShare: 0.38, billLowerRatio: 0.96, gapeY: 0.36,
    head: 0.08, headHeight: 0.9, headWidth: 0.85, neck: 0.16, body: 0.4, tail: 0.1, bodyDepth: 0.42, bodyWidth: 0.95, breastBulge: 0.6,
    posture: 10, headPitch: -32, hipX: 0.55, leg: 0.085, legThickness: 0.34, toes: 0.6, footWidth: 3.2, legZ: 0.3,
    neckSegments: 2, neckAngles: [72, 104], neckLengths: [0.7, 0.45], neckThickness: 0.95, neckRetract: [100, -10], neckExtend: [60, 30], headFront: 0.55,
    waterline: 0.3, tailShape: 'square', tailAngle: 6, tailWidth: 0.7, wingReach: 0.6, wingPointed: 0.2, handChord: 1.0, wingFoldDepth: 0.62, wingChordRatio: 0.36,
    wingFingers: 5, fingerLength: 0.16, maxSpanFix: 2.6, dihedral: 2, soarDihedral: 3, soarHandBend: 2, glideHandBend: 4,
    waddle: 7, headBob: 0.25, eyeX: 0.55, eyeY: 0.62, eyeSize: 0.14 },
  extraBuild() {},
  classifyHook() { return null; },
  extraContext(model, ctx) { ctx.flightNeck = 0; ctx.flightNeckS = 1; },
});
