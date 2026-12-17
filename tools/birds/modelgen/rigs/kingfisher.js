// KINGFISHER rig: belted kingfisher. Passerine body plan with an oversized head carrying a long heavy dagger bill and a
// ragged crest, a compact body held upright on a perch, a short square tail and tiny legs. Extras: hover (the hold
// above the water, reused from the hummingbird/kestrel idea) and strike (the plunge: wings back, head down).
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'kingfisher',
  ANIMATIONS: A.COMMON.concat(['hover', 'strike']),
  DEFAULTS: { bill: 0.16, billDepth: 0.62, billWidth: 0.78, billCurve: 0, billUpperShare: 0.52, head: 0.22, headHeight: 1.05, headWidth: 0.9, neck: 0.02,
    body: 0.34, tail: 0.22, bodyDepth: 0.62, bodyWidth: 0.82, breastBulge: 1.0, posture: 34, neckAngle: 24, headPitch: 0,
    leg: 0.04, legThickness: 0.3, legMin: 0.03, toes: 0.45, thigh: 0.4,
    crest: { steps: 2, length: 0.45, height: 0.45, back: 0.2, width: 0.45, angle: 10 },
    tailShape: 'square', tailWidth: 0.7, tailAngle: -4, tailThickness: 0.5, tailFanAngle: 10,
    wingReach: 0.12, wingFingers: 0, wingPointed: 0.3, wingChordRatio: 0.3, handChord: 0.9, wingFoldDepth: 0.8, dihedral: 2,
    eyeX: 0.4, eyeY: 0.6, eyeSize: 0.12, headBob: 0 },
});
