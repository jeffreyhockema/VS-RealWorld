// DOVE rig: doves and pigeons (mourning dove, Eurasian collared-dove). Small round head on a plump body, a short slim
// bill with a soft cere, short pinkish legs, long pointed (mourning) or square-ended (collared) tail, pointed wings.
// Walks with a strong head bob; whirring take-off (voice.wings "whir").
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'dove',
  ANIMATIONS: A.COMMON.slice(),
  DEFAULTS: { bill: 0.045, billDepth: 0.42, billWidth: 0.7, billCurve: 6, billUpperShare: 0.6, head: 0.12, headHeight: 0.92, headWidth: 0.9, neck: 0.04,
    body: 0.4, tail: 0.39, bodyDepth: 0.6, bodyWidth: 0.92, breastBulge: 1.25, posture: 16, neckAngle: 24, leg: 0.08, legThickness: 0.3, toes: 0.6,
    tailShape: 'graduated', tailWidth: 0.72, tailAngle: 2, wingReach: 0.3, wingPointed: 0.65, wingChordRatio: 0.34, handChord: 0.95, wingFoldDepth: 0.66,
    headOverlap: 0.16, crownRise: 0.18, dihedral: 6, headBob: 1.3, eyeX: 0.46, eyeY: 0.6, eyeSize: 0.2 },
});
