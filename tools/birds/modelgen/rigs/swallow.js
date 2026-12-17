// SWALLOW rig: aerial insectivores (barn and cliff swallow). Small flat head with a tiny bill and a wide gape, a
// slim body, tiny legs, very long pointed wings that reach the tail tip, and a tail that is square (cliff) or deeply
// forked with outer streamers (barn: P.tailFork = depth of the fork as a share of the tail, P.streamer = share of
// each outer plate's width carried on as a streamer). Extra: soar (the long swooping glides of foraging flight).
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'swallow',
  ANIMATIONS: A.COMMON.concat(['soar']),
  DEFAULTS: { bill: 0.04, billDepth: 0.38, billWidth: 1.5, billCurve: 2, head: 0.16, headHeight: 0.84, headWidth: 1.0, neck: 0.02, body: 0.36, tail: 0.42,
    bodyDepth: 0.52, bodyWidth: 0.92, breastBulge: 0.8, posture: 14, leg: 0.05, legThickness: 0.16, legMin: 0.03, toes: 0.5, thigh: 0.2,
    tailShape: 'forked', tailWidth: 0.78, tailAngle: 0, wingReach: 0.75, wingPointed: 1, wingTipStart: 0.45, wingChordRatio: 0.26, handChord: 0.8,
    wingFoldDepth: 0.6, dihedral: 2, soarDihedral: 3, soarHandBend: 6, glideHandBend: 4, headBob: 0.3, eyeX: 0.4, eyeY: 0.62, eyeSize: 0.16 },
  mask(model, t) {
    const P = model.sp.prop, [fx, , fz] = t.f;
    if (P.tailFork && (t.role === 'tail' || t.role === 'tailFan')) {
      const top = t.face === 'up' || t.face === 'down';
      if (t.role === 'tail') {                                     // central feathers stop short: the fork
        const lat = Math.abs(fz - 0.5) * 2;
        return fx < 1 - P.tailFork * (1 - 0.6 * lat);
      }
      const outer = t.side === 'L' ? fz : 1 - fz, s = 1 - P.tailFork * 0.85;
      if (fx > s && top) return outer > 1 - (P.streamer || 0.4) * (1 - 0.5 * (fx - s) / (1 - s));   // streamer narrows to the tip
      return true;
    }
    return base.mask(model, t);
  },
});
