// A species model = rig geometry + rest pose + forward kinematics + animation export. Rig-independent.
'use strict';
const V = require('../lib/vsshape');
const A = require('./anim');

class Model {
  constructor(sp, rig) {
    this.sp = sp; this.rig = rig;
    const { b, g } = rig.build(sp, rig);
    this.b = b; this.g = g;
    this.tailAngle = sp.prop.tailAngle;
    this.updateRest();
    if (rig.finalize) { rig.finalize(this); this.updateRest(); }
    this.ctx = rig.animContext(this);
  }
  applyControls(c) { return this.rig.applyControls(this, Object.assign(A.defaults(), c)); }
  updateRest() {
    this.rest = this.rig.applyControls(this, A.defaults());
    for (const [name, p] of Object.entries(this.rest)) {
      if (!this.b.get(name)) throw new Error('rig posed unknown element ' + name);
      if (Math.abs(p.ox) + Math.abs(p.oy) + Math.abs(p.oz) > 1e-6 || Math.abs(p.sx - 1) + Math.abs(p.sy - 1) + Math.abs(p.sz - 1) > 1e-6)
        throw new Error('rest pose must have zero offsets and unit stretch: ' + name);
      this.b.setRest(name, p.rx, p.ry, p.rz);
    }
    this.elements = this.b.toElements('skin');
    this.elementOrder = this.b.order.slice();
  }
  // absolute rig pose -> VS animation values (relative to the element's own rotation)
  relative(abs) {
    const out = {};
    for (const [name, p] of Object.entries(abs)) {
      const r = this.rest[name] || { rx: 0, ry: 0, rz: 0, ox: 0, oy: 0, oz: 0 };
      out[name] = { rx: p.rx - r.rx, ry: p.ry - r.ry, rz: p.rz - r.rz, ox: p.ox, oy: p.oy, oz: p.oz, sx: p.sx, sy: p.sy, sz: p.sz };
    }
    return out;
  }
  fk(rel) { return V.worldMatrices(this.elements, rel); }
  // lowest point of all visible boxes under the given relative pose
  minY(rel) {
    let m = Infinity;
    V.walk(this.elements, rel, (el, W) => {
      if (!el.faces || !Object.keys(el.faces).length) return;
      const s = [el.to[0] - el.from[0], el.to[1] - el.from[1], el.to[2] - el.from[2]];
      for (let i = 0; i < 8; i++) { const p = V.apply(W, [i & 1 ? s[0] : 0, i & 2 ? s[1] : 0, i & 4 ? s[2] : 0]); if (p[1] < m) m = p[1]; }
    });
    return m;
  }
  // shift the root so the lowest point rests on the ground (y = 0.02); offsets are in root's rotated frame
  groundRoot(rel, y) {
    const target = y == null ? 0.02 : y;
    for (let i = 0; i < 3; i++) {
      const d = target - this.minY(rel); if (Math.abs(d) < 1e-4) break;
      const W = this.fk(rel).root; const o = V.invRotDir(W, [0, d, 0]);
      const r = rel.root; r.ox += o[0]; r.oy += o[1]; r.oz += o[2];
    }
    return rel;
  }
  animations(codes) {
    return codes.map(code => {
      const def = this.rig.LIB && this.rig.LIB[code] || A.LIB[code];
      if (!def) throw new Error(`no animation '${code}' for rig ${this.rig.name}`);
      return A.exportAnimation(code, def, this);
    });
  }
}

module.exports = { Model };
