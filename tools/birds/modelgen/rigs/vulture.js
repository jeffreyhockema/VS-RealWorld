// VULTURE rig: raptor body with a small bare head on a short visible neck, very long slotted wings and a strong
// dihedral (V) in soar.
'use strict';
const raptor = require('./raptor'), A = require('../anim');
module.exports = Object.assign({}, raptor, {
  name: 'vulture',
  ANIMATIONS: A.COMMON.concat(['soar']),
  DEFAULTS: Object.assign({}, raptor.DEFAULTS, { bill: 0.06, billDepth: 0.75, head: 0.1, headHeight: 0.8, headWidth: 0.8, neck: 0.1, body: 0.43, tail: 0.28,
    bodyDepth: 0.5, wingReach: 0.9, tailClearance: -1, headOnTop: false, neckSegments: 1, neckAngles: [14], neckLengths: [1], neckThickness: 0.7, headFront: 0.62, posture: 36, leg: 0.16,
    thigh: 0.3, thighWidth: 1.8, taper: 0.3, backHeight: 0.2, backEnd: 0.24, legThickness: 0.45,
    wingFingers: 6, fingerLength: 0.24, soarDihedral: 15, soarHandBend: 0, dihedral: 8, glideHandBend: -2, wingChordRatio: 0.34, eyeX: 0.45, eyeY: 0.62 }),
  extraContext(model, ctx) { ctx.flightNeck = 0; },
});
