// QUAIL rig: gamebirds (California, Gambel's and mountain quail; the wild turkey scaled up). Plump round body held
// level, a small head with a short deep down-curved bill, short rounded wings that barely reach the tail, a short
// rounded tail, sturdy legs. Walks and runs (walk with head bob), flushes with a whir (voice.wings "whir").
// Extras: P.plume { length, height, x, thickness, angle, count, spread } = topknot plume(s) standing on the crown
//   (angle + = leaning forward: the Callipepla teardrop; - = swept back: mountain quail's two straight plumes);
//   P.wattle { length, height } = bare red skin hanging under the chin; P.snood { length } = the turkey's snood over
//   the bill; P.beard { length } = the turkey's hair-like breast tuft.
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'quail',
  ANIMATIONS: A.COMMON.slice(),
  DEFAULTS: { bill: 0.05, billDepth: 0.78, billWidth: 0.8, billCurve: 14, billUpperShare: 0.62, billLowerRatio: 0.75, head: 0.19, headHeight: 0.9, headWidth: 0.88,
    neck: 0.04, body: 0.46, tail: 0.22, bodyDepth: 0.6, bodyWidth: 0.96, breastBulge: 0.9, posture: 10, neckAngle: 26, leg: 0.16, legThickness: 0.32, toes: 0.62,
    tailShape: 'rounded', tailWidth: 0.7, tailAngle: 12, wingReach: 0, wingPointed: 0, wingFoldDepth: 0.64, wingChordRatio: 0.42, handChord: 1.0, headOverlap: 0.14,
    crownRise: 0.24, dihedral: 3, headBob: 1.0, eyeX: 0.44, eyeY: 0.62, eyeSize: 0.17 },
  extraBuild(b, g, sp, d) {
    const P = sp.prop;
    if (P.plume) {
      const Q = P.plume, n = Q.count || 1, L = (Q.length || 0.3) * g.headL, H = (Q.height || 0.9) * g.headH, w = Math.max(0.12, (Q.thickness || 0.16) * g.headW);
      const x0 = g.hx0 + (Q.x != null ? Q.x : 0.22) * g.headL;
      for (let i = 0; i < n; i++) {
        const xi = x0 + i * (Q.spread || 0.12) * g.headL, zc = 8 + (n > 1 ? (i - (n - 1) / 2) * 0.04 : 0);
        b.add(i ? 'plume' + (i + 1) : 'plume', 'head', [xi, g.hy1 - 0.08, zc - w / 2], [xi + L, g.hy1 + H, zc + w / 2], [xi + L / 2, g.hy1 - 0.08, zc],
          { role: 'crest', density: d.dHead, faces: ['north', 'south', 'west', 'east', 'up'] });
      }
    }
    if (P.wattle) {
      const W = P.wattle, L = W.length * g.headL, H = W.height * g.headH, w = g.headW * 0.36;
      const x0 = g.hx0 + 0.02 * g.headL;
      b.add('wattle', 'head', [x0, g.head.y0 - H, 8 - w / 2], [x0 + L, g.head.y0 + 0.05, 8 + w / 2], [x0, g.head.y0, 8],
        { role: 'wattle', density: d.dHead, faces: ['north', 'south', 'west', 'east', 'down'] });
    }
    if (P.snood) {
      const L = P.snood.length * g.billL + 0.1, w = Math.max(0.12, g.billW * 0.4), top = g.gy + g.bu;
      b.add('snood', 'head', [g.hx0 - 0.12, top - L, 8 - w / 2], [g.hx0 + 0.04, top + 0.12, 8 + w / 2], [g.hx0 - 0.04, top + 0.1, 8],
        { role: 'wattle', density: d.dHead, faces: ['north', 'south', 'west', 'east', 'down'] });
    }
    if (P.beard) {
      const L = P.beard.length * g.D, w = 0.18, x = g.bx0 + 0.1 * g.Lb, y = g.by0 + 0.55 * g.D;
      b.add('beard', 'body', [x - 0.1, y - L, 8 - w / 2], [x + 0.1, y, 8 + w / 2], [x, y, 8],
        { role: 'beard', density: d.dBody, faces: ['north', 'south', 'west', 'east', 'down'] });
    }
  },
  classifyHook(model, t) {
    if (t.role === 'wattle') return { region: 'wattle' };
    if (t.role === 'beard') return { region: 'beard' };
    return null;
  },
  extraPose(model, c, pose, out) {
    const Q = model.sp.prop.plume; if (!Q) return;
    for (let i = 0; i < (Q.count || 1); i++) { const n = i ? 'plume' + (i + 1) : 'plume'; if (out[n] || model.b.get(n)) pose(n, { rz: (Q.angle || 0) + c.crest * 0.3 }); }
    if (model.b.get('beard')) pose('beard', { rz: model.sp.prop.posture + c.bodyPitch });
  },
});
