// OWL rig: big round head sitting on the shoulders, eyes on the front (facial disc), upright posture, short tail,
// thick feathered legs, optional ear tufts (P.earTufts { length, height, x }).
'use strict';
const base = require('./passerine'), A = require('../anim'), X = require('./extras');
module.exports = Object.assign({}, base, {
  name: 'owl',
  ANIMATIONS: A.COMMON.slice(),
  DEFAULTS: { billWidth: 0.7, billCurve: 40, billUpperShare: 0.8, billLowerRatio: 0.5, head: 0.27, neck: 0, body: 0.5, tail: 0.18,
    headHeight: 0.95, headWidth: 1.1, bodyDepth: 0.66, bodyWidth: 0.98, breastBulge: 0.5, taper: 0.3, taperWidth: 0.8, taperDepth: 0.3, tailThickness: 0.35, posture: 80, headPitch: 0, headOnTop: true, headSink: 0.12, headShift: -0.08, throat: false,
    eyesFront: true, eyeSep: 0.52, eyeY: 0.58, eyePx: 4, eyeSize: 0.19, gapeY: 0.4, hookLength: 0.4, bill: 0.022, billDepth: 1.2,
    leg: 0.08, legThickness: 0.5, toes: 0.45, wingReach: 0.35, tailClearance: -4, handChord: 1.0, wingChordRatio: 0.42, dihedral: 2, wingFoldDepth: 0.72,
    tailShape: 'rounded', tailWidth: 0.8, tailAngle: -6 },
  extraBuild(b, g, sp, d) { X.billHook(b, g, sp, d); X.earTufts(b, g, sp, d); },
  extraContext(model, ctx) { ctx.flightNeck = 0; },
  // facial disc on the head's front: 'disc' inside, 'discRim' ring (fallbacks: disc -> face, discRim -> crown)
  classifyHook(model, t) {
    if (t.role === 'head' && (t.face === 'north' || t.face === 'south')) return { region: t.f[1] > 0.72 ? 'crown' : t.f[0] > 0.8 ? 'nape' : 'face', hx: t.f[0], hy: t.f[1] };
    if (t.role !== 'head' || t.face !== 'west') return null;
    const [, fy, fz] = t.f, r = Math.hypot((fz - 0.5) / 0.5, (fy - 0.5) / 0.5), dz = Math.abs(fz - 0.5);
    const at = { hx: fz, hy: fy };                                          // place on the face, for overrides with hx / hy
    if (r > 0.86 || fy > 0.9) return Object.assign({ region: 'discRim' }, at);
    const v = fy - (0.5 + 0.75 * dz);                                      // white "V" brows between and above the eyes
    if (v > 0 && v < 0.12 && dz < 0.3) return Object.assign({ region: 'discBrow' }, at);
    return Object.assign({ region: fy < 0.2 ? 'throat' : 'disc' }, at);
  },
  extraPose(model, c, pose, out) {                                         // ear tufts lean outward
    if (out.earTuftL) { out.earTuftL.rx = 22; out.earTuftR.rx = -22; }
  },
});
