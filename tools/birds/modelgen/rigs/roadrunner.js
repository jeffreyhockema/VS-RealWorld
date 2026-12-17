// ROADRUNNER rig: the greater roadrunner (a ground cuckoo). Slim streaky body held low and level, a long straight
// bill, a shaggy crest (stepped crest plates), a very long graduated tail it cocks up and pumps, long strong legs,
// short rounded wings. Runs (walk at speed) and rarely flies.
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'roadrunner',
  ANIMATIONS: A.COMMON.slice(),
  DEFAULTS: { bill: 0.1, billDepth: 0.4, billWidth: 0.7, billCurve: 4, billUpperShare: 0.55, head: 0.12, headHeight: 0.86, headWidth: 0.86, neck: 0.05,
    body: 0.28, tail: 0.45, bodyDepth: 0.48, bodyWidth: 0.82, breastBulge: 0.7, posture: 14, neckAngle: 30, headPitch: 0, leg: 0.18, legThickness: 0.17, legMin: 0.022, legZ: 0.34, thighWidth: 1.8, toes: 0.55,
    thigh: 0.28, crest: { steps: 2, length: 0.42, height: 0.5, back: 0.32, width: 0.32, angle: 18 }, crownLine: 0.4,
    tailShape: 'graduated', tailWidth: 0.72, tailAngle: -4, tailThickness: 0.3, tailFanAngle: 12, wingReach: 0.08, wingPointed: 0, wingChordRatio: 0.42, handChord: 1.0,
    wingFoldDepth: 0.66, dihedral: 3, headBob: 0.5, eyeX: 0.52, eyeY: 0.62, eyeSize: 0.16 },
});
