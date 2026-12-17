// HUMMINGBIRD rig: tiny body, needle bill, minute legs, long pointed wings. 'hover' = one 30-frame cycle holding
// 4 wingbeats (the game plays it at FlapHz / 4).
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'hummingbird',
  ANIMATIONS: A.COMMON.concat(['hover']),
  DEFAULTS: { bill: 0.2, billDepth: 0.16, billWidth: 0.95, billCurve: 3, billUpperShare: 0.6, head: 0.16, neck: 0.0, body: 0.38, tail: 0.26,
    bodyDepth: 0.62, bodyWidth: 0.86, posture: 24, headPitch: 6, leg: 0.045, legThickness: 0.16, toes: 0.4, wingPointed: 1, wingTipStart: 0.35,
    handChord: 0.75, wingReach: 0.05, wingFoldDepth: 0.5, eyeX: 0.46, eyeY: 0.62, tailShape: 'rounded', tailWidth: 0.7, dihedral: 0 },
});
