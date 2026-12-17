// CORMORANT rig: double-crested and Brandt's cormorants; meant to stretch to alcids (murres, guillemots, puffins) and
// loons/grebes through proportions only. Long low body tilted nose-up, legs set far back under the rump (upright stance
// on rocks, pilings and snags), a long snaky two-segment neck, a slim bill with a hooked tip, a stiff wedge tail,
// webbed feet, sits low in the water.
// Extras: swim (low waterline) and upend (surface dive: tail up, body nose-down). No dabble on purpose: the brain only
// preens afloat when a rig has dabble, and the wing-spread preen below must not play on the water.
// PREEN is overridden here: the classic wing-drying pose (both wings held out, neck up, bill raised, slow shake).
// Species knobs: hookLength 0 = no hook (alcids, loons, grebes); posture 55-70 + short neck + short tail = murre/puffin;
// neck/leg/bill lengths come from the species proportions.
'use strict';
const duck = require('./duck'), A = require('../anim'), X = require('./extras');
const LIB = {
  // afloat the body lies nearly level with the rump awash (the perched tilt is mostly lost), neck upright, bill tilted up
  swim: { frames: 40, end: 'Repeat', name: 'Swim', keys: () => A.range(0, 40, 5),
    at(f, ctx) {
      const c = A.defaults(), ph = 2 * Math.PI * f / 40;
      c.lift = ctx.swimLift + 0.04 * Math.sin(ph); A.both(c, 'legTuck', 0.55); c.legSwingL = 25 * Math.sin(ph); c.legSwingR = -25 * Math.sin(ph); A.both(c, 'toeCurl', 0.2);
      c.bodyPitch = -0.75 * ctx.posture; c.neckPitch = 8; c.headPitch = 12; c.tailPitch = 8 + 6 * Math.sin(ph);
      c.headYaw = 10 * Math.sin(ph); c.roll = 1.5 * Math.sin(2 * ph);
      return c;
    } },
  // wings out like a heraldic eagle, held a little below horizontal with the hands drooping, chest lifted, bill up;
  // slow breathing flutter, an occasional head turn, then fold and settle
  preen: { frames: 90, end: 'Repeat', name: 'Preen',
    keys: () => [0, 6, 12, 20, 28, 36, 44, 52, 60, 68, 74, 80, 86],
    at(f) {
      const c = A.defaults(), S = A.seq;
      const open = S([[0, 0], [12, 1], [74, 1], [86, 0], [89, 0]], f, 90);
      const flut = Math.sin(2 * Math.PI * f / 18) * open;
      const look = S([[0, 0], [28, 0], [38, 1], [52, 1], [62, 0], [89, 0]], f, 90);
      A.both(c, 'wingSpread', open); A.both(c, 'wingElev', -4 * open + 3 * flut);
      A.both(c, 'handBend', -16 * open + 4 * flut); A.both(c, 'wingSweep', -6 * open); A.both(c, 'wingTwist', 6 * open);
      A.both(c, 'handFold', 0.1 * open);
      c.neckPitch = -6 * open; c.headPitch = 18 * open; c.headYaw = 40 * look; c.headRoll = -8 * look;
      c.bodyPitch = 6 * open; c.tailPitch = -6 * open; c.tailFan = 0.35 * open; c.fluff = 0.06 * open;
      c.billOpen = 3 * look * (Math.sin(2 * Math.PI * f / 6) > 0 ? 1 : 0);
      return c;
    } },
};
module.exports = Object.assign({}, duck, {
  name: 'cormorant',
  LIB,
  ANIMATIONS: A.COMMON.concat(['swim', 'upend']),
  DEFAULTS: { bill: 0.08, billDepth: 0.3, billWidth: 0.62, billCurve: 2, billUpperShare: 0.55, billLowerRatio: 0.94, gapeY: 0.36, hookLength: 0.5,
    head: 0.08, headHeight: 0.8, headWidth: 0.72, neck: 0.19, body: 0.46, tail: 0.15, bodyDepth: 0.27, bodyWidth: 1.0, breastBulge: 0.5,
    posture: 26, headPitch: 0, hipX: 0.62, leg: 0.05, legThickness: 0.5, toes: 0.7, footWidth: 3.2, legZ: 0.3, toeSplay: 30,
    neckSegments: 2, neckAngles: [66, 100], neckLengths: [0.55, 0.5], neckThickness: 0.62, neckRetract: [105, -5], neckExtend: [28, 14], headFront: 0.6,
    waterline: 0.62, tailShape: 'graduated', tailAngle: -8, tailWidth: 0.7, tailThickness: 0.3, wingReach: 0.1, wingPointed: 0.5, wingTipStart: 0.55,
    handChord: 0.9, wingFoldDepth: 0.6, wingChordRatio: 0.42, maxSpanFix: 2.4, dihedral: 3,
    waddle: 6, headBob: 0.2, eyeX: 0.5, eyeY: 0.62, eyeSize: 0.16 },
  extraBuild(b, g, sp, d) { if (sp.prop.hookLength !== 0) X.billHook(b, g, sp, d); },
  classifyHook() { return null; },
  extraContext(model, ctx) { ctx.flightNeck = 0; ctx.flightNeckS = -1; },
});
