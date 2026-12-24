// Preview sheets for generated birds: views (side, top with wings spread in glide, front 3/4, below in glide) and a
// strip of key animation frames, for every form. Also writes the side view + bill/tail tip pixel positions that
// compare.py uses to put the render next to the reference photos.
// Usage: node tools/shapepreview/preview.js [species-code ...]      -> tools/shapepreview/out/<code>-<form>.png
'use strict';
const fs = require('fs'), path = require('path');
const V = require('../lib/vsshape');
const { Image } = require('../lib/png');
const { render, loadTex, blit, text } = require('./render');
const S = require('../modelgen/species');

const ROOT = path.resolve(__dirname, '..', '..');
const OUT = path.join(__dirname, 'out');
const SHAPES = require('../lib/paths').SHAPES;
const TEX = require('../lib/paths').TEXTURES;

const STRIP = [
  ['idle', 0], ['look', 22], ['peck', 10], ['hop', 7], ['takeoff', 6], ['flap', 0], ['flap', 7.5], ['flap', 15], ['flap', 22.5],
  ['glide', 0], ['land', 9], ['sing', 9], ['preen', 20], ['scratch', 9], ['sleep', 19], ['die', 9],
];

function extremes(shape, poses, names, axis, sign) {
  let best = null;
  V.walk(shape.elements, poses, (el, W) => {
    if (!names.includes(el.name) && !names.includes(el.name.replace(/\d+$/, ''))) return;   // bill2, bill3: the segments of a curved bill
    const s = [el.to[0] - el.from[0], el.to[1] - el.from[1], el.to[2] - el.from[2]];
    for (let i = 0; i < 8; i++) { const p = V.apply(W, [i & 1 ? s[0] : 0, i & 2 ? s[1] : 0, i & 4 ? s[2] : 0]); if (!best || p[axis] * sign > best[axis] * sign) best = p; }
  });
  return best;
}

function previewSpecies(code) {
  return S.loadAll(code).flatMap(sp => previewVariant(sp));
}
function previewVariant(sp) {
  const code = sp.code;
  const shape = V.readShape(path.join(SHAPES, sp.stem + '.json'));
  fs.mkdirSync(OUT, { recursive: true });
  const anim = c => shape.animations.find(a => a.code === c);
  const pose = (c, f) => (anim(c) ? V.animPose(anim(c), f) : null);
  const results = [];
  for (const form of sp.variantForms) {
    const tex = loadTex(path.join(TEX, sp.id, form + '.png'));
    const textures = { skin: tex };
    const CW = 300, CH = 230;
    const sheet = new Image(CW * 4, 26 + CH + 18 + 4 * 150 + 10, [250, 250, 250, 255]);
    text(sheet, `${sp.name} (${form})  length ${sp.M.toFixed(1)} vox  k ${sp.k.toFixed(2)}`, 6, 6);
    // common scale for the four views: fit the glide top view
    const views = [
      ['side', null, 'side', 'SIDE'],
      ['three', null, 'three', 'FRONT 3/4'],
      ['top', pose('glide', 0), 'top', 'TOP (GLIDE)'],
      ['below', pose('glide', 0), 'below', 'BELOW (GLIDE)'],
    ];
    const ref = render({ shape, textures, poses: pose('glide', 0), cam: 'top', w: CW, h: CH });
    const s0 = render({ shape, textures, cam: 'side', w: CW, h: CH });
    const scale = Math.min(ref.scale, s0.scale * 1.05);
    views.forEach(([, poses, cam, title], k) => {
      const r = render({ shape, textures, poses, cam, w: CW, h: CH, scale: cam === 'side' ? s0.scale : scale, ground: cam === 'side' ? 0 : null });
      blit(sheet, r.img, k * CW, 26); text(sheet, title, k * CW + 4, 28);
    });
    // animation strip, all at one scale, side-ish camera
    const FW = 150, FH = 150, cols = 8;
    const stripCam = { yaw: 28, pitch: 16 };
    let stripScale = Infinity;
    // common key frames this shape has, then every extra (rig-specific) animation at a telling frame
    const EXTRA = { hover: [0, 2, 4], cling: [0], drum: [6], soar: [0], strike: [10], swim: [10], dabble: [20], upend: [11], stalk: [15], scratch: [9] };
    const strip = STRIP.filter(([c]) => c !== 'scratch' && anim(c));
    for (const a of shape.animations) if (EXTRA[a.code]) for (const f of EXTRA[a.code]) strip.push([a.code, f]);
    for (const [c, f] of strip) { if (!anim(c)) continue; const r = render({ shape, textures, poses: pose(c, f), cam: stripCam, w: FW, h: FH - 14 }); stripScale = Math.min(stripScale, r.scale); }
    const y0 = 26 + CH + 18;
    text(sheet, 'ANIMATION KEY FRAMES', 6, 26 + CH + 4);
    strip.forEach(([c, f], k) => {
      if (!anim(c)) return;
      const r = render({ shape, textures, poses: pose(c, f), cam: stripCam, w: FW, h: FH - 14, scale: stripScale });
      const x = (k % cols) * FW, y = y0 + Math.floor(k / cols) * FH;
      blit(sheet, r.img, x, y + 14);
      const pct = c === 'flap' ? ` ${Math.round(f / 30 * 100)}%` : ` F${f}`;
      text(sheet, c + pct, x + 4, y + 2);
    });
    const file = path.join(OUT, `${code}-${form}.png`);
    fs.writeFileSync(file, sheet.png());
    // big side view for the comparison sheet (+ tip positions)
    const big = render({ shape, textures, cam: 'side', w: 900, h: 600, bg: [255, 255, 255, 255], checker: false, outline: false });
    const bill = extremes(shape, null, ['bill'], 0, -1), tail = extremes(shape, null, ['tail', 'tailFanL', 'tailFanR'], 0, 1);
    const sideFile = path.join(OUT, `${code}-${form}-side.png`);
    fs.writeFileSync(sideFile, big.img.png());
    fs.writeFileSync(sideFile.replace(/\.png$/, '.json'), JSON.stringify({ bill: big.project(bill).slice(0, 2), tail: big.project(tail).slice(0, 2) }));
    results.push(file);
    console.log('preview', file);
  }
  return results;
}

function previewAll(codes) { return codes.flatMap(previewSpecies); }
module.exports = { previewSpecies, previewAll };
if (require.main === module) {
  const codes = process.argv.slice(2).filter(a => !a.startsWith('--'));
  previewAll(codes.length ? codes : S.listCodes());
}
