// KESTREL rig: small falcons (American kestrel). Raptor body plan scaled to a slim falcon: a round head with a short
// hooked bill, long pointed wings without slotted fingers, a long square-ended tail, slender legs. Extras: soar and
// strike (the pounce).
'use strict';
const raptor = require('./raptor'), A = require('../anim');
module.exports = Object.assign({}, raptor, {
  name: 'kestrel',
  ANIMATIONS: A.COMMON.concat(['soar', 'strike', 'hover']),
  DEFAULTS: Object.assign({}, raptor.DEFAULTS, { bill: 0.05, billDepth: 0.9, head: 0.16, body: 0.36, tail: 0.42, bodyDepth: 0.56, posture: 40,
    headShift: -0.22, leg: 0.12, thigh: 0.7, thighWidth: 2.0, taper: 0.3, legThickness: 0.3, wingFingers: 0, wingPointed: 0.9, wingTipStart: 0.5,
    wingChordRatio: 0.3, handChord: 0.85, wingReach: 0.3, wingFoldDepth: 0.72, tailShape: 'square', tailWidth: 0.74, tailAngle: -2, tailClearance: 0.3, tailFanAngle: 18,
    soarDihedral: 4, dihedral: 2, eyeX: 0.42, eyeY: 0.62, eyeSize: 0.2, hookLength: 0.5 }),
});
