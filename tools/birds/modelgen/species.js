// Loads and normalises species data (tools/data/birds/<code>.json) into model units.
'use strict';
const fs = require('fs'), path = require('path');

const DATA_DIR = path.resolve(__dirname, '..', 'data', 'birds');
const VOXEL_CM = 100 / 16; // 6.25 cm per voxel

// Readability factor k (displayed length = real length x k), anchored to the vanilla bird models: tree sparrow
// (14 cm) ~3.3, hawk (50 cm) ~1.9, hen (~60 cm) ~1.6; tiny birds up to 3.5, herons ~1.2. Piecewise linear in
// log(length) between the anchors, flat outside them.
const K_ANCHORS = [[9, 3.5], [14, 3.3], [50, 1.9], [60, 1.6], [100, 1.26], [140, 1.2]];
function readability(lengthCm) {
  const A = K_ANCHORS;
  if (lengthCm <= A[0][0]) return A[0][1];
  for (let i = 0; i + 1 < A.length; i++) {
    const [l0, k0] = A[i], [l1, k1] = A[i + 1];
    if (lengthCm <= l1) return k0 + (k1 - k0) * Math.log(lengthCm / l0) / Math.log(l1 / l0);
  }
  return A[A.length - 1][1];
}

// Defaults for proportions (fractions of total length bill tip -> tail tip unless noted). Rigs may add their own.
const PROPORTION_DEFAULTS = {
  bill: 0.07, head: 0.16, neck: 0.04, body: 0.36, tail: 0.37,
  billDepth: 0.45, billWidth: 0.85, billCurve: 0, billLowerRatio: 0.85, billUpperShare: 0.55,
  headHeight: 0.95, headWidth: 0.9,
  bodyDepth: 0.55, bodyWidth: 0.88, breastBulge: 1.0,
  neckAngle: 20, posture: 20, headPitch: 0,
  tailShape: 'square', tailWidth: 0.8, tailAngle: 0, tailThickness: 0.2,
  wingReach: 0.3, leg: 0.12, legThickness: 0.32, toes: 0.65,
  eyeX: 0.34, eyeY: 0.6, eyeSize: 0.13, throatLine: 0.3, crownLine: 0.0,
  crest: null,
};

function readRaw(code) { return JSON.parse(fs.readFileSync(path.join(DATA_DIR, code + '.json'), 'utf8')); }

// load(code) = the first shape variant (what every form shares unless a form sets `proportions`); loadAll(code) = every variant
function load(code, variant) { return normalise(readRaw(code), variant || 0); }
function loadAll(code) { const raw = readRaw(code); return variants(raw).map((_, i) => normalise(raw, i)); }

// Per-form body proportions: a form may carry `proportions` (merged over its parent's, then over the species'). Forms with the
// same effective override share one shape; the first form's variant is <id>.json, each other variant <id>-<first form>.json.
function formProportions(raw, name, seen = []) {
  const f = raw.forms[name];
  const base = f.extends && !seen.includes(name) ? formProportions(raw, f.extends, seen.concat(name)) : {};
  return Object.assign({}, base, f.proportions || {});
}
function variants(raw) {
  const names = Object.keys(raw.forms || {}), out = [], byKey = {};
  const id = raw.code.replace(/-/g, '');
  for (const n of names) {
    const over = formProportions(raw, n), key = JSON.stringify(over);
    if (!byKey[key]) { byKey[key] = { over, forms: [], stem: out.length ? id + '-' + n : id }; out.push(byKey[key]); }
    byKey[key].forms.push(n);
  }
  return out;
}

function listCodes() {
  return fs.readdirSync(DATA_DIR).filter(f => f.endsWith('.json')).map(f => f.replace(/\.json$/, '')).sort();
}

function resolveForms(raw) {
  const forms = {};
  const names = Object.keys(raw.forms || {});
  const resolve = (name, seen = []) => {
    if (forms[name]) return forms[name];
    const f = raw.forms[name];
    if (!f) throw new Error(`${raw.code}: unknown form ${name}`);
    let out = { regions: {}, overrides: [], marks: [], eye: {} };
    if (f.extends) {
      if (seen.includes(name)) throw new Error('form inheritance loop');
      const base = resolve(f.extends, seen.concat(name));
      out = JSON.parse(JSON.stringify(base));
      if (f.replaceOverrides) out.overrides = [];
      if (f.replaceMarks) out.marks = [];
    }
    Object.assign(out.regions, f.regions || {});
    out.overrides = out.overrides.concat(f.overrides || []);
    out.marks = out.marks.concat(f.marks || []);
    Object.assign(out.eye, f.eye || {});
    // texture style (paint.js STYLE keys): species-wide `style`, then each form's own; absent = paint.js defaults
    if (raw.style || f.style || out.style) out.style = Object.assign({}, f.extends ? {} : raw.style || {}, out.style || {}, f.style || {});
    if (f.removeMarks) out.marks = out.marks.filter(m => !f.removeMarks.includes(m.type));
    return (forms[name] = out);
  };
  for (const n of names) resolve(n);
  return forms;
}

function normalise(raw, variant = 0) {
  const m = raw.measurements || {};
  if (!m.lengthCm) throw new Error(`${raw.code}: measurements.lengthCm missing`);
  const k = raw.readability || readability(m.lengthCm);
  const toVox = cm => cm / VOXEL_CM * k * (prop.sizeScale || 1); // proportions.sizeScale: a form that is smaller or larger overall (pheasant hen)
  const rigDefaults = (require('./rigs')[raw.rig || 'passerine'] || {}).DEFAULTS || {};
  const vs = variants(raw), V = vs[variant] || { over: {}, forms: Object.keys(raw.forms || {}), stem: raw.code.replace(/-/g, '') };
  const prop = Object.assign({}, PROPORTION_DEFAULTS, rigDefaults, raw.proportions || {}, V.over);
  const stemOf = {}; for (const v of vs) for (const n of v.forms) stemOf[n] = v.stem;
  const sum = prop.bill + prop.head + prop.neck + prop.body + prop.tail;
  if (Math.abs(sum - 1) > 0.08) console.warn(`${raw.code}: length fractions sum to ${sum.toFixed(2)} (expected ~1)`);
  return {
    raw, code: raw.code, id: raw.code.replace(/-/g, ''), name: raw.name || raw.code, rig: raw.rig || 'passerine',
    k, M: toVox(m.lengthCm), span: toVox(m.wingspanCm || m.lengthCm * 1.5), wingChord: m.wingChordCm ? toVox(m.wingChordCm) : null,
    toVox, prop, stem: V.stem, variantForms: V.forms, stemOf, forms: resolveForms(raw), formNames: Object.keys(raw.forms || {}),
    seed: raw.seed || hashStr(raw.code), extraAnimations: raw.extraAnimations || [],
    texel: Object.assign({}, raw.texel || {}),
  };
}

function hashStr(s) { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; } return h; }

module.exports = { load, loadAll, variants, listCodes, normalise, readability, VOXEL_CM, DATA_DIR, hashStr };
