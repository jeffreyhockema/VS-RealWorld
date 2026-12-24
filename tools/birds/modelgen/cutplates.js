// Opt-in (proportions.cutPlates): ragged plates as real boxes. A rig cuts wing tips, tail tips and fringes with transparent texels, but
// in the game the plate's edges still show there as hairlines: seen edge-on, the thin sides are sampled from far down the mip chain, where
// a cut-away texel has taken its neighbours' colour. Here every plate with cut texels is replaced by boxes that cover its painted texels
// only (children of the plate, which keeps its pivot and animations but loses its faces) and that reuse the plate's own atlas rects, and
// the skins are painted without any transparent texel.
'use strict';
const V = require('../lib/vsshape');
const AX = { north: [0, 1], south: [0, 1], up: [0, 2], down: [0, 2], east: [2, 1], west: [2, 1] };

// alphaAt(rect, i, j) -> true when that texel is painted
function cutPlates(b, alphaAt) {
  const out = [];
  for (const name of b.order.slice()) {
    const n = b.get(name); if (n.hidden) continue;
    const rects = {}; for (const f of n.faces) rects[f] = b.rectOf[name + '.' + f];
    const cut = Object.values(rects).some(r => { for (let j = 0; j < r.h; j++) for (let i = 0; i < r.w; i++) if (!alphaAt(r, i, j)) return true; return false; });
    if (!cut) continue;
    const size = [0, 1, 2].map(k => n.to[k] - n.from[k]), box = { from: [0, 0, 0], to: size };
    // painted span along x of every texel row of a face, with the row's place on the other axis
    const spans = f => {
      const r = rects[f], ax = AX[f][1], rows = [];
      for (let j = 0; j < r.h; j++) {
        let lo = Infinity, hi = -Infinity;
        for (let i = 0; i < r.w; i++) if (alphaAt(r, i, j)) for (const e of [0, 1]) { const x = V.facePoint(box, f, (i + e) / r.w, 0.5)[0]; lo = Math.min(lo, x); hi = Math.max(hi, x); }
        const v = [0, 1].map(e => V.facePoint(box, f, 0.5, (j + e) / r.h)[ax]).sort((p, q) => p - q);
        rows.push({ lo, hi, v0: v[0], v1: v[1] });
      }
      return rows.sort((p, q) => p.v0 - q.v0);
    };
    const kinds = rows => new Set(rows.map(r => r.lo.toFixed(3) + '|' + r.hi.toFixed(3))).size;
    const cand = ['south', 'north', 'up', 'down'].filter(f => rects[f]).map(f => ({ f, rows: spans(f) }));
    const main = cand.sort((p, q) => kinds(q.rows) - kinds(p.rows) || q.rows.length - p.rows.length)[0];
    const ax = AX[main.f][1], other = ax === 1 ? 2 : 1;
    const groups = [];
    for (const r of main.rows) {
      if (!(r.hi > r.lo)) { groups.push(null); continue; }
      const g = groups[groups.length - 1];
      if (g && Math.abs(g.lo - r.lo) < 1e-6 && Math.abs(g.hi - r.hi) < 1e-6) g.v1 = r.v1; else groups.push({ lo: r.lo, hi: r.hi, v0: r.v0, v1: r.v1 });
    }
    // part of a parent rect that belongs to the sub-box, in px
    const sub = (f, from, to) => {
      const r = rects[f], [a, c] = AX[f], p0 = V.facePoint(box, f, 0, 0), p1 = V.facePoint(box, f, 1, 1);
      const at = (k, v) => (v - p0[k]) / (p1[k] - p0[k] || 1);
      const s = [at(a, from[a]), at(a, to[a])].sort((p, q) => p - q), t = [at(c, from[c]), at(c, to[c])].sort((p, q) => p - q);
      const px = (q, len) => { let lo = Math.round(q[0] * len), hi = Math.round(q[1] * len); if (hi <= lo) { lo = Math.min(len - 1, Math.floor(q[0] * len)); hi = lo + 1; } return [lo, hi]; };
      const [x0, x1] = px(s, r.w), [y0, y1] = px(t, r.h);
      return [r.x + x0, r.y + y0, r.x + x1, r.y + y1];
    };
    const [lowF, highF] = ax === 1 ? ['down', 'up'] : ['north', 'south'], big = ax === 1 ? ['north', 'south'] : ['up', 'down'];
    const reach = g => g ? g.hi - g.lo : 0;
    groups.forEach((g, k) => {
      if (!g) return;
      const from = [0, 0, 0], to = size.slice(); from[0] = g.lo; to[0] = g.hi; from[ax] = g.v0; to[ax] = g.v1;
      const uvs = {};
      for (const f of big) if (rects[f]) uvs[f] = sub(f, from, to);
      // sides along x: the outer ones, and between two boxes only on the longer one
      for (const [f, nb, outer] of [[lowF, groups[k - 1], k === 0], [highF, groups[k + 1], k === groups.length - 1]]) {
        if (!outer && nb && (reach(nb) > reach(g) || (reach(nb) === reach(g) && f === lowF))) continue;
        if (rects[f]) uvs[f] = sub(f, from, to);
        else if (!outer) { const u = uvs[big[0]]; if (u) uvs[f] = [u[0], u[1], u[2], u[1] + 1]; }
      }
      // ends: the plate's own end face, or (at a cut) the last painted texels of the big face
      for (const [f, x, end] of [['west', g.lo, 0], ['east', g.hi, size[0]]]) {
        const isEnd = Math.abs(x - end) < 1e-6;
        if (isEnd && rects[f]) uvs[f] = sub(f, from, to);
        else if (!isEnd) {
          const bf = big.find(q => uvs[q]); if (!bf) continue;
          const u = uvs[bf], left = V.facePoint(box, bf, 0, 0)[0] < V.facePoint(box, bf, 1, 0)[0] === (f === 'west');
          const c = left ? u[0] : u[2] - 1;
          uvs[f] = ax === 1 ? [c, u[1], c + 1, u[3]] : [c, u[1], c + 1, u[1] + 1];
        }
      }
      const abs = v => v.map((q, i) => q + n.from[i]);
      out.push({ name: `${name}Cut${k}`, parent: name, from: abs(from), to: abs(to), uvs, src: n });
    });
    n.cutFaces = true;
  }
  for (const c of out) {
    const q = b.add(c.name, c.parent, c.from, c.to, null, { role: 'cut', side: c.src.side, density: c.src.density, faces: V.FACES.filter(f => c.uvs[f]) });
    q.uvs = c.uvs;
  }
  return out.length;
}
module.exports = { cutPlates };
