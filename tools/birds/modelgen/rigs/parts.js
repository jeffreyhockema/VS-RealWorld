// Extra boxes described in the species data (proportions.parts; opt-in, any rig): brow ridges, ruffs, triangular crests,
// feather fringes, stepped tails... Each entry:
//   { name, parent, x: [a, b], y: [a, b], z: [a, b],   box as fractions of the parent's box (x 0 = bill end, y 0 = bottom,
//                                                       z 0..1 = right..left; values outside 0..1 stand proud of it)
//     pivot: [fx, fy, fz],                             same fractions (default: the box's centre)
//     rot: [rx, ry, rz],                               rest rotation, degrees
//     mirror: true,                                    makes nameL and nameR, the second mirrored in z
//     region: 'crest',                                 plumage region (or { south: '..', default: '..' } per face)
//     wingy: false,                                    true = painted as a feather plate (dark rims)
//     density, faces,                                  as Builder.add
//     fringe: { edge: 'east'|'west'|'up'|'down'|'side', depth: 0.3 },   ragged alpha edge: texels cut by up to that share
//     follow: { crest: [0, 0, -1], ... } }             degrees added per unit of an anim.js control
// Overrides can pick a part with `roles: ["part:<name>"]` (the name without L / R); `along` runs from bill to tail, `height` up.
'use strict';
function hash(...a) { let h = 2166136261 >>> 0; for (const c of a.join('|')) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; } h ^= h >>> 13; h = Math.imul(h, 2246822519) >>> 0; h ^= h >>> 15; return (h >>> 0) / 4294967296; }

function build(b, g, sp, d) {
  if (!sp.prop.parts) return;
  g.parts = {};
  for (const q of sp.prop.parts) {
    const p = b.get(q.parent); if (!p) throw new Error(`${sp.code}: part ${q.name}: unknown parent ${q.parent}`);
    const s = [0, 1, 2].map(i => p.to[i] - p.from[i]);
    for (const side of q.mirror ? ['L', 'R'] : [null]) {
      const m = side === 'R' ? v => 1 - v : v => v;
      const at = (f, i) => p.from[i] + (i === 2 ? m(f) : f) * s[i];
      const rng = [q.x || [0, 1], q.y || [0, 1], q.z || [0, 1]];
      const from = rng.map((r, i) => at(r[0], i)), to = rng.map((r, i) => at(r[1], i));
      const pv = (q.pivot || rng.map(r => (r[0] + r[1]) / 2)).map(at);
      const name = q.name + (side || '');
      const dens = q.density || ({ head: d.dHead, crownCap: d.dHead, tail: d.dTail }[q.parent] || d.dBody);
      const n = b.add(name, q.parent, from, to, pv, { role: 'part:' + q.name, side, density: dens, faces: q.faces });
      const r = q.rot || [0, 0, 0], sg = side === 'R' ? -1 : 1;
      g.parts[name] = { q, sg, rot: [r[0] * sg, r[1] * sg, r[2]] };
      if (!n) throw new Error('part');
    }
  }
}
function pose(model, c, set) {
  for (const [name, e] of Object.entries(model.g.parts || {})) {
    const r = e.rot.slice();
    for (const [k, f] of Object.entries(e.q.follow || {})) { const v = c[k] || 0; r[0] += f[0] * v * e.sg; r[1] += f[1] * v * e.sg; r[2] += f[2] * v; }
    set(name, { rx: r[0], ry: r[1], rz: r[2] });
  }
}
function classify(model, t) {
  const e = model.g.parts && model.g.parts[t.el]; if (!e) return null;
  const R = e.q.region || 'mantle', [fx, fy, fz] = t.f;
  let face = t.face; if (e.sg < 0) face = { north: 'south', south: 'north' }[face] || face;   // R parts read the L part's face names
  return { region: typeof R === 'string' ? R : R[face] || R.default, along: fx, height: fy, outer: e.sg < 0 ? 1 - fz : fz, plate: false, wingy: !!e.q.wingy };
}
// ragged edge: whole columns of texels are cut back by a hashed share of `depth`
function mask(model, t) {
  const e = model.g.parts && model.g.parts[t.el]; if (!e || !e.q.fringe) return true;
  const [fx, fy, fz] = t.f, F = e.q.fringe, w = F.edge === 'side' ? Math.abs(fz - 0.5) * 2 : { east: fx, west: 1 - fx, up: fy, down: 1 - fy }[F.edge];
  const el = model.b.get(t.el), n = F.steps || 8;
  const across = F.edge === 'east' || F.edge === 'west' ? (Math.abs(el.to[1] - el.from[1]) > Math.abs(el.to[2] - el.from[2]) ? fy : fz)
    : F.edge === 'side' ? fx : (Math.abs(el.to[0] - el.from[0]) > Math.abs(el.to[2] - el.from[2]) ? fx : fz);
  return w <= 1 - (F.depth || 0.3) * hash(e.q.name, Math.floor(across * n));
}
module.exports = { build, pose, classify, mask };
