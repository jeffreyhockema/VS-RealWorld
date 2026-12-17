// Shared extra parts for the rigs built on the passerine body plan.
'use strict';
// hooked bill tip (raptors, owls, vultures): a short box hanging from the upper bill's tip
function billHook(b, g, sp, d) {
  const P = sp.prop, len = Math.max(0.12, g.billD * (P.hookLength || 0.55)), w = g.billW * 0.7, t = Math.max(0.12, g.billL * 0.22);
  const x0 = g.hx0 - g.billL - 0.03, top = g.gy + g.bu;
  b.add('billHook', 'bill', [x0, top - g.bu - len, 8 - w / 2], [x0 + t, top - 0.02, 8 + w / 2], [x0 + t / 2, top, 8],
    { role: 'billHook', density: d.dHead, faces: ['north', 'south', 'west', 'down', 'east'] });
}
// owl ear tufts: two small feather boxes on the head's top corners
function earTufts(b, g, sp, d) {
  // two thin feather plates on the head's top corners; owl.extraPose leans them outward
  const T = sp.prop.earTufts; if (!T) return;
  const L = T.length * g.headL, H = T.height * g.headH, w = Math.max(0.12, g.headW * (T.thickness || 0.12));
  const x0 = g.hx0 + (T.x != null ? T.x : 0.18) * g.headL;
  for (const s of ['L', 'R']) {
    const zc = 8 + (s === 'L' ? 1 : -1) * (g.headW / 2 - w / 2 - 0.06);
    b.add('earTuft' + s, 'head', [x0, g.hy1 - 0.1, zc - w / 2], [x0 + L, g.hy1 + H, zc + w / 2], [x0 + L / 2, g.hy1 - 0.1, zc],
      { role: 'crest', density: d.dHead, faces: ['north', 'south', 'west', 'east', 'up'] });
  }
}
module.exports = { billHook, earTufts };
