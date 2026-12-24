// HERON rig: long legs, dagger bill, two-segment S neck (neckLow, neckUp). neckS: 0 = standing S, +1 = retracted
// onto the shoulders (flight), -1 = extended (stalk / strike). P.flightNeckS -1: flies with the neck out (ibis). Legs trail straight behind in flight.
'use strict';
const base = require('./passerine'), A = require('../anim');
const LIB = {
  strike: { frames: 20, end: 'Repeat', name: 'Strike',     // cocked S -> spear lunge forward-down -> recover
    keys: () => [0, 6, 8, 9, 11, 14, 19],
    at(f, ctx) {
      const c = A.defaults();
      const cock = A.seq([[0, 0], [6, 1], [8, 1, 'snap'], [9, 0], [19, 0]], f);
      const lunge = A.seq([[0, 0], [8, 0, 'snap'], [9, 1], [12, 1], [19, 0]], f);
      c.neckS = 0.6 * cock - lunge; c.neckPitch = 40 * lunge; c.headPitch = -10 * lunge - 8 * cock; c.neckExt = 0.4 * lunge;
      c.bodyPitch = -14 * lunge; c.crouch = 0.2 + 0.2 * cock; c.billOpen = 6 * lunge;
      return c;
    } },
};
module.exports = Object.assign({}, base, {
  name: 'heron',
  LIB,
  ANIMATIONS: A.COMMON.concat(['stalk', 'strike']),
  DEFAULTS: { bill: 0.13, billDepth: 0.26, billWidth: 0.85, billCurve: 0, billUpperShare: 0.55, billLowerRatio: 0.95, head: 0.1, headHeight: 0.8, headWidth: 0.7,
    neck: 0.27, body: 0.4, tail: 0.1, bodyDepth: 0.42, bodyWidth: 0.74, breastBulge: 0.45, posture: 15, headPitch: 0,
    neckSegments: 2, neckAngles: [50, 98], neckLengths: [0.6, 0.6], neckVox: 2.1, maxSpanFix: 2.6, neckRetract: [125, -10], neckExtend: [40, 40], headFront: 0.78,
    leg: 0.48, legThickness: 0.2, legMin: 0.018, thighWidth: 1.5, thigh: 0.12, toes: 0.5, stance: 7, legZ: 0.3, legTuckShrink: 0, tailShape: 'square', tailWidth: 0.75, tailAngle: -10,
    wingReach: 0.4, handChord: 0.95, wingChordRatio: 0.36, wingFoldDepth: 0.8, dihedral: 0, glideHandBend: 10, headBob: 0.6, eyeX: 0.55, eyeY: 0.62, crownLine: 0.5 },
  extraContext(model, ctx) { ctx.flightNeck = 0; ctx.flightNeckS = model.sp.prop.flightNeckS != null ? model.sp.prop.flightNeckS : 1; },
});
