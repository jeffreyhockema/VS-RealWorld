// RAPTOR rig: hawks. Hooked bill (billHook), big head, broad wings with slotted primaries, thick feathered legs.
// Extras: soar (wings fully spread, slight dihedral, tail fanned) and strike (pounce, talons forward).
'use strict';
const base = require('./passerine'), A = require('../anim'), X = require('./extras');
module.exports = Object.assign({}, base, {
  name: 'raptor',
  ANIMATIONS: A.COMMON.concat(['soar', 'strike']),
  DEFAULTS: { bill: 0.065, billDepth: 0.9, billWidth: 0.7, billCurve: 14, billUpperShare: 0.7, head: 0.15, neck: 0.02, body: 0.44, tail: 0.3,
    headHeight: 0.9, headWidth: 1.0, bodyDepth: 0.6, bodyWidth: 0.86, breastBulge: 0.45, posture: 58, headPitch: 4, headOnTop: true, headSink: 0.08, headShift: -0.28, leg: 0.14, thigh: 0.95, thighWidth: 2.6, taper: 0.34, tailThickness: 0.4, tailClearance: -1, legThickness: 0.42, toes: 0.55,
    wingFingers: 5, fingerLength: 0.18, handChord: 1.0, wingChordRatio: 0.38, wingReach: 0.5, wingFoldDepth: 0.84,
    tailShape: "rounded", tailWidth: 0.95, maxSpanFix: 2.6, soarDihedral: 6, dihedral: 2, eyeX: 0.4, eyeY: 0.64, headOverlap: 0.32, crownRise: 0.1, tailAngle: -10 },
  extraBuild(b, g, sp, d) { X.billHook(b, g, sp, d); },
});
