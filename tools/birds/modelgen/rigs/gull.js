// GULL rig: gulls (glaucous-winged, western, California). Passerine body plan held level, a stout bill with a hooked
// tip and a red gonys spot (paint), long narrow pointed wings whose folded tips cross well past the short square tail,
// webbed feet. Extras: swim (floats high, waterline at the lower third) and soar (wings crooked: arm up, hand down).
'use strict';
const base = require('./passerine'), A = require('../anim'), X = require('./extras');
module.exports = Object.assign({}, base, {
  name: 'gull',
  ANIMATIONS: A.COMMON.concat(['swim', 'soar', 'hover']),
  DEFAULTS: { bill: 0.085, billDepth: 0.42, billWidth: 0.6, billCurve: 3, billUpperShare: 0.56, billLowerRatio: 0.9, hookLength: 0.35,
    head: 0.14, headHeight: 0.9, headWidth: 0.86, neck: 0.04, body: 0.45, tail: 0.27, bodyDepth: 0.52, bodyWidth: 0.9, breastBulge: 0.8,
    posture: 12, neckAngle: 20, headPitch: 0, leg: 0.13, legThickness: 0.3, toes: 0.55, footWidth: 2.6, legZ: 0.3, toeSplay: 30,
    tailShape: 'square', tailWidth: 0.78, tailAngle: 4, wingReach: 1.25, wingPointed: 0.85, wingTipStart: 0.5, wingChordRatio: 0.28, handChord: 0.9,
    wingFoldDepth: 0.66, dihedral: 6, glideHandBend: 10, soarDihedral: 9, soarHandBend: 14, waterline: 0.3, headBob: 0.45, waddle: 4,
    eyeX: 0.5, eyeY: 0.66, eyeSize: 0.14 },
  extraBuild(b, g, sp, d) { if (sp.prop.hookLength !== 0) X.billHook(b, g, sp, d); },
});
