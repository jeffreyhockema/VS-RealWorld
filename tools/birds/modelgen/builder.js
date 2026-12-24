// Shape builder shared by all rigs: elements authored in the unrotated assembly frame (absolute voxel coordinates
// as if every rotation were zero), converted to VS parent-relative coordinates; face UV packing; JSON output.
'use strict';
const V = require('../lib/vsshape');

const r3 = v => { const x = Math.round(v * 1000) / 1000; return Object.is(x, -0) ? 0 : x; };

class Builder {
  constructor() { this.nodes = new Map(); this.order = []; }

  // name, parent (name|null), from/to/origin absolute [x,y,z], opts: { role, side, faces:[...], density, alpha }
  add(name, parent, from, to, origin, opts = {}) {
    if (this.nodes.has(name)) throw new Error('duplicate element ' + name);
    if (parent && !this.nodes.has(parent)) throw new Error('unknown parent ' + parent);
    const f = [Math.min(from[0], to[0]), Math.min(from[1], to[1]), Math.min(from[2], to[2])];
    const t = [Math.max(from[0], to[0]), Math.max(from[1], to[1]), Math.max(from[2], to[2])];
    const n = { name, parent, from: f, to: t, origin: origin || f.map((v, i) => (v + t[i]) / 2), rot: [0, 0, 0], children: [],
      role: opts.role || name, side: opts.side || null, faces: opts.faces || V.FACES.slice(), density: opts.density || 2, hidden: !!opts.hidden };
    this.nodes.set(name, n); this.order.push(name);
    if (parent) this.nodes.get(parent).children.push(name);
    return n;
  }
  get(name) { return this.nodes.get(name); }
  setRest(name, rx, ry, rz) { this.nodes.get(name).rot = [rx || 0, ry || 0, rz || 0]; }

  // Pack every enabled face into an atlas. Pixel sizes = round(face size in voxels * density px/voxel), min 1.
  // UV space = px / 2 (VS: PNG is twice textureWidth/Height). Shelf packing, deterministic.
  // gutter (opt-in, proportions.cleanEdges): that many px around every rect, which the painter fills with the rect's own border texels.
  pack(maxWpx, gutter) {
    const G = gutter || 0, G2 = 2 * G; this.gutter = G;
    const rects = [];
    for (const name of this.order) {
      const n = this.nodes.get(name); if (n.hidden) continue;
      const s = [n.to[0] - n.from[0], n.to[1] - n.from[1], n.to[2] - n.from[2]];
      for (const face of n.faces) {
        const [a, b] = face === 'north' || face === 'south' ? [s[0], s[1]] : face === 'east' || face === 'west' ? [s[2], s[1]] : [s[0], s[2]];
        const d = typeof n.density === 'object' ? (n.density[face] || n.density.default || 2) : n.density;
        rects.push({ name, face, w: Math.max(1, Math.round(a * d)), h: Math.max(1, Math.round(b * d)) });
      }
    }
    const sorted = rects.slice().sort((p, q) => q.h - p.h || q.w - p.w || (p.name + p.face < q.name + q.face ? -1 : 1));
    const area = rects.reduce((s, r) => s + r.w * r.h, 0);
    let W = 32; while (W * W < area * 1.25 && W < (maxWpx || 128)) W *= 2;
    for (;;) {
      let x = 0, y = 0, rowH = 0, ok = true;
      for (const r of sorted) {
        if (r.w + G2 > W) { ok = false; break; }
        if (x + r.w + G2 > W) { y += rowH; x = 0; rowH = 0; }
        r.x = x + G; r.y = y + G; x += r.w + G2; rowH = Math.max(rowH, r.h + G2);
      }
      const H = y + rowH;
      if (ok && H <= W) { this.atlas = { w: W, h: Math.max(8, Math.ceil(H / 8) * 8), rects }; break; }
      W *= 2; if (W > 512) throw new Error('atlas too large');
    }
    this.rectOf = {}; for (const r of rects) this.rectOf[r.name + '.' + r.face] = r;
    return this.atlas;
  }

  // Convert to VS element tree (parent-relative coordinates)
  toElements(texCode) {
    const conv = (name) => {
      const n = this.nodes.get(name), p = n.parent ? this.nodes.get(n.parent) : null;
      const off = p ? p.from : [0, 0, 0];
      const el = { name, from: n.from.map((v, i) => r3(v - off[i])), to: n.to.map((v, i) => r3(v - off[i])), rotationOrigin: n.origin.map((v, i) => r3(v - off[i])) };
      if (n.rot[0]) el.rotationX = r3(n.rot[0]);
      if (n.rot[1]) el.rotationY = r3(n.rot[1]);
      if (n.rot[2]) el.rotationZ = r3(n.rot[2]);
      el.faces = {};
      if (!n.hidden && !n.cutFaces) for (const face of V.FACES) {
        if (!n.faces.includes(face)) continue;
        if (n.uvs) { el.faces[face] = { texture: '#' + texCode, uv: n.uvs[face].map(v => v / 2) }; continue; }   // cutplates.js: part of the plate's rect
        const r = this.rectOf && this.rectOf[name + '.' + face];
        el.faces[face] = r ? { texture: '#' + texCode, uv: [r.x / 2, r.y / 2, (r.x + r.w) / 2, (r.y + r.h) / 2] } : { texture: '#' + texCode };
      }
      if (n.children.length) el.children = n.children.map(conv);
      return el;
    };
    return this.order.filter(n => !this.nodes.get(n).parent).map(conv);
  }
}

module.exports = { Builder, r3 };
