// Validates generated bird shapes and textures against MODEL_SPEC and the rig contract.
// Usage: node tools/birds/modelgen/validate.js [species-code ...]     (exit code 1 on any error)
// Checks: required element names, unique names, required animation codes (+ Hold/Repeat kind), keyframes reference
// existing elements and complete value triplets, frames < quantityframes, UVs inside the texture and not inverted,
// no zero-size boxes, no coplanar z-fighting faces (rest pose), animated joint count, one PNG per form with the
// size the shape expects (2 px per UV unit), texture alpha not cutting a whole face.
'use strict';
const fs = require('fs'), path = require('path');
const V = require('../lib/vsshape');
const { decodePng } = require('../lib/png');
const S = require('./species');
const RIGS = require('./rigs');
const A = require('./anim');

const P = require('../lib/paths');
const ROOT = P.REPO;
const SHAPES = P.SHAPES;
const TEX = P.TEXTURES;
const HOLD = new Set(['soar', 'alert', 'takeoff', 'glide', 'bound', 'land', 'sleep', 'die', 'upend', 'cling']);
const MAX_JOINTS = 46;

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

function zfight(shape, eps = 0.004, minArea = 0.0025) {
  const faces = V.quads(shape, null).map(q => {
    const u = V.norm(sub(q.pts[1], q.pts[0])), v = cross(q.n, u);
    return Object.assign(q, { u, v, d: dot(q.n, q.pts[0]) });
  });
  const hits = [];
  for (let i = 0; i < faces.length; i++) for (let j = i + 1; j < faces.length; j++) {
    const a = faces[i], b = faces[j];
    if (a.el === b.el) continue;
    if (dot(a.n, b.n) < 0.9995 || Math.abs(a.d - b.d) > eps) continue;
    const pr = q => q.pts.map(p => [dot(p, a.u), dot(p, a.v)]);
    const bb = P => [Math.min(...P.map(p => p[0])), Math.max(...P.map(p => p[0])), Math.min(...P.map(p => p[1])), Math.max(...P.map(p => p[1]))];
    const [ax0, ax1, ay0, ay1] = bb(pr(a)), [bx0, bx1, by0, by1] = bb(pr(b));
    const w = Math.min(ax1, bx1) - Math.max(ax0, bx0), h = Math.min(ay1, by1) - Math.max(ay0, by0);
    if (w > 0 && h > 0 && w * h >= minArea) hits.push(`${a.el}.${a.face} <-> ${b.el}.${b.face} (${(w * h).toFixed(3)} vox²)`);
  }
  return hits;
}

function validateSpecies(code) {
  let all;
  try { all = S.loadAll(code); } catch (e) { return { errors: [e.message], warnings: [] }; }
  const rs = all.map(sp => validateVariant(sp));
  return Object.assign({}, rs[0], { errors: rs.flatMap(r => r.errors), warnings: rs.flatMap(r => r.warnings) });
}

function validateVariant(sp) {
  const errors = [], warnings = [];
  const rig = RIGS[sp.rig];
  if (!rig) return { errors: [`unknown rig ${sp.rig}`], warnings };
  const file = path.join(SHAPES, sp.stem + '.json');
  if (!fs.existsSync(file)) return { errors: [`missing shape ${file}`], warnings };
  const shape = V.readShape(file);
  const els = V.allElements(shape.elements);
  const names = new Set();
  for (const e of els) { if (names.has(e.name)) errors.push(`duplicate element name ${e.name}`); names.add(e.name); }
  for (const n of rig.REQUIRED) if (!names.has(n)) errors.push(`missing required element ${n}`);
  if (shape.elements.length !== 1 || shape.elements[0].name !== 'root') errors.push('the single top element must be root');
  const TW = shape.textureWidth, TH = shape.textureHeight;
  for (const e of els) {
    const s = [0, 1, 2].map(i => e.to[i] - e.from[i]);
    if (s.some(v => v <= 0.005)) errors.push(`zero-size box ${e.name} ${JSON.stringify(s)}`);
    if (!e.rotationOrigin) warnings.push(`${e.name}: no rotationOrigin`);
    for (const [face, f] of Object.entries(e.faces || {})) {
      if (f.enabled === false) continue;
      if (!f.uv) { errors.push(`${e.name}.${face}: no uv`); continue; }
      const [u1, v1, u2, v2] = f.uv;
      if (u1 < 0 || v1 < 0 || u2 > TW || v2 > TH) errors.push(`${e.name}.${face}: uv ${JSON.stringify(f.uv)} outside ${TW}x${TH}`);
      if (u2 <= u1 || v2 <= v1) errors.push(`${e.name}.${face}: degenerate/inverted uv ${JSON.stringify(f.uv)}`);
      if (f.texture !== '#skin') errors.push(`${e.name}.${face}: texture ${f.texture} (expected #skin)`);
    }
  }
  // animations
  const codes = new Set();
  const joints = new Set();
  for (const a of shape.animations || []) {
    if (codes.has(a.code)) errors.push(`duplicate animation ${a.code}`); codes.add(a.code);
    if (!a.keyframes || !a.keyframes.length) { errors.push(`animation ${a.code} has no keyframes`); continue; }
    const want = HOLD.has(a.code) ? 'Hold' : 'Repeat';
    if (a.onAnimationEnd !== want) errors.push(`animation ${a.code}: onAnimationEnd ${a.onAnimationEnd}, spec wants ${want}`);
    for (const kf of a.keyframes) {
      if (kf.frame < 0 || kf.frame >= a.quantityframes) errors.push(`${a.code}: keyframe ${kf.frame} outside 0..${a.quantityframes - 1}`);
      for (const [n, e] of Object.entries(kf.elements || {})) {
        if (!names.has(n)) errors.push(`${a.code}@${kf.frame}: unknown element ${n}`);
        joints.add(n);
        for (const g of [['offsetX', 'offsetY', 'offsetZ'], ['rotationX', 'rotationY', 'rotationZ'], ['stretchX', 'stretchY', 'stretchZ']]) {
          const set = g.filter(k => e[k] != null).length;
          if (set && set !== 3) errors.push(`${a.code}@${kf.frame}.${n}: incomplete ${g[0].replace(/X$/, '')} triplet`);
          for (const k of g) if (e[k] != null && !Number.isFinite(e[k])) errors.push(`${a.code}@${kf.frame}.${n}.${k} not finite`);
        }
      }
    }
  }
  const wantAnims = rig.ANIMATIONS.concat(sp.extraAnimations || []);
  for (const c of wantAnims) if (!codes.has(c)) errors.push(`missing animation ${c}`);
  for (const c of A.COMMON) if (!codes.has(c)) errors.push(`missing common animation ${c}`);
  if (joints.size >= MAX_JOINTS) errors.push(`${joints.size} animated elements (low-end GPUs cap at ${MAX_JOINTS})`);
  // z-fighting
  for (const h of zfight(shape)) errors.push('z-fighting: ' + h);
  // textures
  for (const form of sp.variantForms) {
    const tf = path.join(TEX, sp.id, form + '.png');
    if (!fs.existsSync(tf)) { errors.push(`missing texture ${tf}`); continue; }
    const img = decodePng(fs.readFileSync(tf));
    if (img.w !== TW * 2 || img.h !== TH * 2) errors.push(`${form}.png is ${img.w}x${img.h}, shape expects ${TW * 2}x${TH * 2} (2 px per UV unit)`);
    for (const e of els) for (const [face, f] of Object.entries(e.faces || {})) {
      if (!f.uv) continue;
      let opaque = 0, n = 0;
      for (let y = f.uv[1] * 2; y < f.uv[3] * 2; y++) for (let x = f.uv[0] * 2; x < f.uv[2] * 2; x++) { n++; if (img.data[(y * img.w + x) * 4 + 3] >= 128) opaque++; }
      if (sp.prop.cutPlates && opaque < n) errors.push(`${form}: face ${e.name}.${face} has ${n - opaque} transparent texels (cutPlates: must be 0)`);
      if (n && !opaque) warnings.push(`${form}: face ${e.name}.${face} is fully transparent`);
    }
  }
  return { errors, warnings, elements: els.length, joints: joints.size, atlas: [TW, TH] };
}

function validateAll(codes) {
  let ok = true;
  for (const c of codes) {
    const r = validateSpecies(c);
    const status = r.errors.length ? 'FAIL' : 'ok';
    console.log(`validate ${c}: ${status}` + (r.elements ? ` (${r.elements} elements, ${r.joints} animated, UV ${r.atlas.join('x')})` : ''));
    for (const e of r.errors) console.log('  ERROR ' + e);
    for (const w of r.warnings) console.log('  warn  ' + w);
    if (r.errors.length) ok = false;
  }
  return ok;
}

module.exports = { validateSpecies, validateAll, zfight };
if (require.main === module) {
  const codes = process.argv.slice(2).filter(a => !a.startsWith('--'));
  process.exit(validateAll(codes.length ? codes : S.listCodes()) ? 0 : 1);
}
