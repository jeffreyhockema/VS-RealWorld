// Vintage Story shape math, matching the game (ShapeElement.GetLocalTransformMatrix, animVersion 0, and
// Animation.lerpKeyFrameElement):
//   local = T(origin) * Rx(rotX + animX) * Ry(rotY + animY) * Rz(rotZ + animZ) * S(stretch) * T(from - origin + offset)
//   world(child) = world(parent) * local(child);  child from/origin are in the parent's frame relative to parent.from.
// Points are column vectors in voxel units. Matrices are row-major arrays of 16 numbers.
'use strict';
const D2R = Math.PI / 180;

const ident = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
function mul(a, b) {
  const r = new Array(16);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
    r[i * 4 + j] = a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] + a[i * 4 + 2] * b[8 + j] + a[i * 4 + 3] * b[12 + j];
  }
  return r;
}
const trans = (x, y, z) => [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z, 0, 0, 0, 1];
const scale = (x, y, z) => [x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1];
function rotX(d) { const c = Math.cos(d * D2R), s = Math.sin(d * D2R); return [1, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0, 0, 0, 0, 1]; }
function rotY(d) { const c = Math.cos(d * D2R), s = Math.sin(d * D2R); return [c, 0, s, 0, 0, 1, 0, 0, -s, 0, c, 0, 0, 0, 0, 1]; }
function rotZ(d) { const c = Math.cos(d * D2R), s = Math.sin(d * D2R); return [c, -s, 0, 0, s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; }
const apply = (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3], m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7], m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11]];
const applyDir = (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2], m[4] * p[0] + m[5] * p[1] + m[6] * p[2], m[8] * p[0] + m[9] * p[1] + m[10] * p[2]];
// inverse of a rotation-only 3x3 part (transpose), used to turn a world displacement into a local offset
const invRotDir = (m, v) => [m[0] * v[0] + m[4] * v[1] + m[8] * v[2], m[1] * v[0] + m[5] * v[1] + m[9] * v[2], m[2] * v[0] + m[6] * v[1] + m[10] * v[2]];

// pose: { rx, ry, rz, ox, oy, oz, sx, sy, sz } = ANIMATION values (added to the element's own rotation / offset)
function localMatrix(el, pose) {
  const o = el.rotationOrigin || [0, 0, 0], p = pose || {};
  let m = trans(o[0], o[1], o[2]);
  const ax = (el.rotationX || 0) + (p.rx || 0), ay = (el.rotationY || 0) + (p.ry || 0), az = (el.rotationZ || 0) + (p.rz || 0);
  if (ax) m = mul(m, rotX(ax));
  if (ay) m = mul(m, rotY(ay));
  if (az) m = mul(m, rotZ(az));
  const sx = p.sx == null ? 1 : p.sx, sy = p.sy == null ? 1 : p.sy, sz = p.sz == null ? 1 : p.sz;
  if (sx !== 1 || sy !== 1 || sz !== 1) m = mul(m, scale(sx, sy, sz));
  return mul(m, trans(el.from[0] - o[0] + (p.ox || 0), el.from[1] - o[1] + (p.oy || 0), el.from[2] - o[2] + (p.oz || 0)));
}

// Walk the element tree; cb(el, worldMatrix, parentEl, depth). poses: { name: pose } (animation values)
function walk(elements, poses, cb, parentM, parent, depth) {
  for (const el of elements || []) {
    const m = mul(parentM || ident(), localMatrix(el, poses && poses[el.name]));
    cb(el, m, parent || null, depth || 0);
    if (el.children) walk(el.children, poses, cb, m, el, (depth || 0) + 1);
  }
}
function worldMatrices(shapeOrElements, poses) {
  const els = Array.isArray(shapeOrElements) ? shapeOrElements : shapeOrElements.elements;
  const out = {};
  walk(els, poses, (el, m) => { out[el.name] = m; });
  return out;
}
function allElements(elements) { const out = []; walk(elements, null, el => out.push(el)); return out; }

// Face corners as seen from outside: BL, BR, TR, TL (index into [from,to] per axis). Same convention as the game's
// cube tessellation: uv [u1,v1,u2,v2] maps BL->(u1,v2) BR->(u2,v2) TR->(u2,v1) TL->(u1,v1).
const FACE_DEF = {
  north: [[1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0]], south: [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]],
  east: [[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1]], west: [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]],
  up: [[0, 1, 1], [1, 1, 1], [1, 1, 0], [0, 1, 0]], down: [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]],
};
const FACE_NORMAL = { north: [0, 0, -1], south: [0, 0, 1], east: [1, 0, 0], west: [-1, 0, 0], up: [0, 1, 0], down: [0, -1, 0] };
const FACES = ['north', 'east', 'south', 'west', 'up', 'down'];

// Local point (relative to el.from, in voxels) for a position (s,t) in [0,1]^2 on a face, where s runs along the
// texture u axis and t along the texture v axis (v grows downward in the texture).
function facePoint(el, face, s, t) {
  const size = [el.to[0] - el.from[0], el.to[1] - el.from[1], el.to[2] - el.from[2]];
  const c = FACE_DEF[face]; // BL, BR, TR, TL
  const lerp3 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  const corner = i => [c[i][0] * size[0], c[i][1] * size[1], c[i][2] * size[2]];
  const bottom = lerp3(corner(0), corner(1), s), top = lerp3(corner(3), corner(2), s);
  return lerp3(top, bottom, t);
}

// Quads of a (posed) shape: [{ el, face, pts:[4 world pts BL,BR,TR,TL], n, uv:[[u,v]x4], tex }]
function quads(shape, poses) {
  const out = [];
  walk(shape.elements, poses, (el, m) => {
    const size = [el.to[0] - el.from[0], el.to[1] - el.from[1], el.to[2] - el.from[2]];
    for (const face of FACES) {
      const f = (el.faces || {})[face]; if (!f || f.enabled === false) continue;
      const pts = FACE_DEF[face].map(c => apply(m, [c[0] * size[0], c[1] * size[1], c[2] * size[2]]));
      const n = norm(applyDir(m, FACE_NORMAL[face]));
      let uv = null;
      if (f.uv) { const [u1, v1, u2, v2] = f.uv; uv = [[u1, v2], [u2, v2], [u2, v1], [u1, v1]]; const r = (((f.rotation || 0) / 90) % 4 + 4) % 4; for (let k = 0; k < r; k++) uv.push(uv.shift()); }
      out.push({ el: el.name, face, pts, n, uv, tex: (f.texture || '').replace(/^#/, '') });
    }
  });
  return out;
}
function norm(a) { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }

// ---- animation sampling (same rules as Animation.GenerateFrameForElement) ----
// Returns poses {elName: {rx,ry,rz,ox,oy,oz,sx,sy,sz}} for the given frame (may be fractional).
function animPose(anim, frame) {
  const qf = anim.quantityframes;
  const tracks = {}; // name -> flag -> [{frame, vals}]
  for (const kf of anim.keyframes) for (const [name, e] of Object.entries(kf.elements || {})) {
    const t = tracks[name] || (tracks[name] = { o: [], r: [], s: [] });
    if (e.offsetX != null || e.offsetY != null || e.offsetZ != null) t.o.push({ f: kf.frame, v: [e.offsetX || 0, e.offsetY || 0, e.offsetZ || 0] });
    if (e.rotationX != null || e.rotationY != null || e.rotationZ != null) t.r.push({ f: kf.frame, v: [e.rotationX || 0, e.rotationY || 0, e.rotationZ || 0] });
    if (e.stretchX != null || e.stretchY != null || e.stretchZ != null) t.s.push({ f: kf.frame, v: [e.stretchX == null ? 1 : e.stretchX, e.stretchY == null ? 1 : e.stretchY, e.stretchZ == null ? 1 : e.stretchZ] });
  }
  const interp = (list) => {
    if (!list.length) return null;
    list.sort((a, b) => a.f - b.f);
    let li = -1; for (let i = 0; i < list.length; i++) if (list[i].f <= frame) li = i;
    const left = li >= 0 ? list[li] : list[list.length - 1];
    const right = li >= 0 && li + 1 < list.length ? list[li + 1] : list[0];
    if (left === right || left.f === right.f || left.f === frame) return left.v.slice();
    let t;
    if (right.f < left.f) t = (((frame - left.f) % qf) + qf) % qf / (right.f + (qf - left.f));
    else t = (frame - left.f) / (right.f - left.f);
    return left.v.map((a, i) => a + (right.v[i] - a) * t);
  };
  const poses = {};
  for (const [name, t] of Object.entries(tracks)) {
    const p = {}; const o = interp(t.o), r = interp(t.r), s = interp(t.s);
    if (o) { p.ox = o[0]; p.oy = o[1]; p.oz = o[2]; }
    if (r) { p.rx = r[0]; p.ry = r[1]; p.rz = r[2]; }
    if (s) { p.sx = s[0]; p.sy = s[1]; p.sz = s[2]; }
    poses[name] = p;
  }
  return poses;
}

// VS shape files are JSON5-ish: // and /* */ comments, trailing commas, unquoted keys. Normalise outside strings.
function json5ish(src) {
  let out = '', i = 0;
  const n = src.length;
  while (i < n) {
    const ch = src[i];
    if (ch === '"' || ch === "'") {
      let j = i + 1, str = '';
      while (j < n && src[j] !== ch) { if (src[j] === '\\') { str += src[j] + src[j + 1]; j += 2; } else str += src[j++]; }
      out += '"' + (ch === "'" ? str.replace(/"/g, '\\"') : str) + '"'; i = j + 1;
    } else if (ch === '/' && src[i + 1] === '/') { while (i < n && src[i] !== '\n') i++; }
    else if (ch === '/' && src[i + 1] === '*') { const e = src.indexOf('*/', i + 2); i = e < 0 ? n : e + 2; }
    else if (/[A-Za-z_$]/.test(ch) && /[{,]\s*$/.test(out)) {
      let j = i; while (j < n && /[\w$]/.test(src[j])) j++;
      const word = src.slice(i, j); let k = j; while (k < n && /\s/.test(src[k])) k++;
      out += src[k] === ':' ? '"' + word + '"' : word; i = j;
    } else { out += ch; i++; }
  }
  return out.replace(/,(\s*[}\]])/g, '$1');
}

function readShape(file) {
  const fs = require('fs');
  return JSON.parse(json5ish(fs.readFileSync(file, 'utf8').replace(/^﻿/, '')));
}

module.exports = { D2R, ident, mul, trans, scale, rotX, rotY, rotZ, apply, applyDir, invRotDir, localMatrix, walk, worldMatrices, allElements, FACE_DEF, FACE_NORMAL, FACES, facePoint, quads, norm, animPose, readShape, json5ish };
