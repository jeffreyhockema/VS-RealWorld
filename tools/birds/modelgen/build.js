// Regenerates every bird shape and texture from tools/birds/data/birds/*.json, then validates them.
// Usage: node tools/birds/modelgen/build.js [species-code ...] [--no-validate] [--preview]
'use strict';
const fs = require('fs'), path = require('path');
const S = require('./species');
const RIGS = require('./rigs');
const { Model } = require('./model');
const { paintForm } = require('../texgen/paint');
const { cutPlates } = require('./cutplates');

const P = require('../lib/paths');
const ROOT = P.REPO;
const SHAPES = P.SHAPES;
const TEXTURES = P.TEXTURES;

// stable, readable JSON: short objects/arrays on one line
function fmt(v, ind = '') {
  const one = JSON.stringify(v);
  if (v === null || typeof v !== 'object' || one.length <= 110) return one;
  const ni = ind + '  ';
  if (Array.isArray(v)) return '[\n' + v.map(x => ni + fmt(x, ni)).join(',\n') + '\n' + ind + ']';
  return '{\n' + Object.entries(v).map(([k, x]) => ni + JSON.stringify(k) + ': ' + fmt(x, ni)).join(',\n') + '\n' + ind + '}';
}

function buildSpecies(code) {
  const res = S.loadAll(code).map(sp => buildVariant(code, sp));
  // forget shapes of variants that no longer exist
  const id = res[0].sp.id, keep = res.map(r => r.sp.stem + '.json');
  for (const f of fs.readdirSync(SHAPES)) if (f.startsWith(id + '-') && f.endsWith('.json') && !keep.includes(f)) fs.unlinkSync(path.join(SHAPES, f));
  return res[0];
}

function buildVariant(code, sp) {
  const rig = RIGS[sp.rig]; if (!rig) throw new Error(`${code}: unknown rig ${sp.rig}`);
  const model = new Model(sp, rig);
  const gutter = sp.prop.cleanEdges ? 1 : 0;
  model.b.pack(128, gutter);
  if (gutter) {
    // cleanEdges: a face that is cut away completely in every form (the outer end of a ragged plate) is not built at all
    const imgs = sp.variantForms.map(form => paintForm(model, sp.forms[form], { seed: sp.seed + S.hashStr(form), alpha: true }));
    for (const r of model.b.atlas.rects) {
      const seen = imgs.some(img => { for (let y = r.y; y < r.y + r.h; y++) for (let x = r.x; x < r.x + r.w; x++) if (img.data[(y * img.w + x) * 4 + 3]) return true; return false; });
      if (!seen) { const n = model.b.get(r.name); n.faces = n.faces.filter(f => f !== r.face); }
    }
    model.b.pack(128, gutter);
  }
  if (sp.prop.cutPlates) {
    const imgs = sp.variantForms.map(form => paintForm(model, sp.forms[form], { seed: sp.seed + S.hashStr(form), alpha: true }));
    cutPlates(model.b, (r, i, j) => imgs.some(img => img.data[((r.y + j) * img.w + r.x + i) * 4 + 3] > 0));
  }
  model.elements = model.b.toElements('skin');
  const codes = rig.ANIMATIONS.concat(sp.extraAnimations.filter(c => !rig.ANIMATIONS.includes(c)));
  const animations = model.animations(codes);
  const atlas = model.b.atlas;
  const shape = {
    editor: { allAngles: true, entityTextureMode: true },
    textureWidth: atlas.w / 2, textureHeight: atlas.h / 2,
    textureSizes: { skin: [atlas.w / 2, atlas.h / 2] },
    textures: { skin: P.texLoc(sp.id, sp.variantForms[0]) },
    elements: model.elements,
    animations,
  };
  fs.mkdirSync(SHAPES, { recursive: true });
  const shapeFile = path.join(SHAPES, sp.stem + '.json');
  fs.writeFileSync(shapeFile, fmt(shape) + '\n');
  const texDir = path.join(TEXTURES, sp.id);
  fs.mkdirSync(texDir, { recursive: true });
  for (const f of fs.readdirSync(texDir)) if (f.endsWith('.png') && !sp.formNames.includes(f.replace(/\.png$/, ''))) fs.unlinkSync(path.join(texDir, f));
  for (const form of sp.variantForms) {
    const img = paintForm(model, sp.forms[form], { seed: sp.seed + S.hashStr(form) });
    fs.writeFileSync(path.join(texDir, form + '.png'), img.png());
  }
  const count = model.b.order.length;
  console.log(`${code}${sp.stem === sp.id ? '' : ' [' + sp.stem + ']'}: ${count} elements, atlas ${atlas.w}x${atlas.h}px (UV ${atlas.w / 2}x${atlas.h / 2}), length ${sp.M.toFixed(2)} vox (k ${sp.k.toFixed(2)}), forms ${sp.variantForms.join('/')}, ${animations.length} animations`);
  return { sp, model, shapeFile, texDir };
}

if (require.main === module) {
  const args = process.argv.slice(2);
  const codes = args.filter(a => !a.startsWith('--'));
  const list = codes.length ? codes : S.listCodes();
  for (const c of list) buildSpecies(c);
  if (!args.includes('--no-validate')) {
    const ok = require('./validate').validateAll(list);
    if (!ok) process.exitCode = 1;
  }
  if (args.includes('--preview')) {
    require('../shapepreview/preview').previewAll(list);
    // comparison sheets against the reference photos (Python + Pillow; `-P`, not `-I`, so the user site-packages load)
    const r = require('child_process').spawnSync('python', ['-P', path.join(__dirname, '..', 'shapepreview', 'compare.py'), ...codes], { stdio: 'inherit' });
    if (r.status !== 0) console.log('compare.py failed or python is missing: comparison sheets not written');
  }
}

module.exports = { buildSpecies, SHAPES, TEXTURES, ROOT };
