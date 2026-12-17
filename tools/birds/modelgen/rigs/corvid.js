// CORVID rig: crows, jays. Passerine body plan, heavier bill and legs, slotted primaries for soaring crows.
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'corvid',
  ANIMATIONS: A.COMMON.concat(['soar']),
  DEFAULTS: { bill: 0.11, billDepth: 0.5, billWidth: 0.7, billCurve: 4, head: 0.15, neck: 0.02, body: 0.42, tail: 0.3,
    bodyDepth: 0.6, posture: 20, leg: 0.13, legThickness: 0.3, wingFingers: 4, fingerLength: 0.14, handChord: 0.95, wingChordRatio: 0.38,
    wingReach: 0.25, eyeX: 0.4, eyeY: 0.62, headBob: 1 },
});
