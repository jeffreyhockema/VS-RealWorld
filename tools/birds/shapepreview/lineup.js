// Scale lineup: every generated species side-on (rest pose) at one common pixels-per-voxel scale, next to the
// vanilla Vintage Story bird models (tree sparrow, hawk, hen) read from the game install (never copied into the repo),
// with a 1-block grid and a 1.8-block player marker. For checking scale and style against vanilla.
// Usage: node tools/shapepreview/lineup.js [--out file.png] [--ppv 8] [--forms] [--view side|three] [--game <VS dir>]
'use strict';
const fs = require('fs'), path = require('path');
const V = require('../lib/vsshape');
const { Image } = require('../lib/png');
const { render, loadTex, blit, text } = require('./render');
const S = require('../modelgen/species');

const ROOT = path.resolve(__dirname, '..', '..');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const PPV = +arg("--ppv", 14), VIEW = arg('--view', 'side');
const OUTF = path.resolve(arg('--out', path.join(__dirname, 'out', 'lineup.png')));
const GAME = arg('--game', process.env.VINTAGE_STORY || 'G:/Games/Vintagestory');
const SHAPES = require('../lib/paths').SHAPES;
const TEX = require('../lib/paths').TEXTURES;
const VB = path.join(GAME, 'assets', 'survival');
const VANILLA = [
  ['vanilla tree sparrow', 'shapes/entity/animal/bird/passerine/treesparrow-adult-male.json', 'textures/entity/animal/bird/passerine/treesparrow-adult-male.png', 14],
  ['vanilla hawk', 'shapes/entity/animal/bird/raptor/hawk/hawk.json', 'textures/entity/animal/bird/raptor/hawk/hawk-redtail-male1.png', 50],
  ['vanilla hen', 'shapes/entity/animal/bird/chicken/chicken-hen.json', 'textures/entity/animal/bird/chicken/hen1.png', 45],
];

function bounds(shape) {
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  for (const q of V.quads(shape, null)) for (const p of q.pts) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  return { x0, x1, y0, y1 };
}
function countEls(shape) { let n = 0, r = 0; V.walk(shape.elements, null, el => { n++; if (el.rotationX || el.rotationY || el.rotationZ) r++; }); return { n, r }; }

const items = [];
for (const [label, shp, tex, cm] of VANILLA) {
  const sf = path.join(VB, shp);
  if (!fs.existsSync(sf)) { console.warn('missing vanilla ' + sf); continue; }
  const shape = V.readShape(sf), t = loadTex(path.join(VB, tex));
  const textures = {}; for (const k of Object.keys(shape.textures || { skin: 1 })) textures[k] = t;
  items.push({ label, sub: `${cm} cm`, shape, textures, vanilla: true });
}
const codes = fs.readdirSync(path.join(require('../lib/paths').DATA, 'birds')).filter(f => f.endsWith('.json')).map(f => f.slice(0, -5)).sort();
for (const code of codes) {
  const sp = S.load(code);
  const forms = process.argv.includes('--forms') ? sp.formNames : sp.formNames.slice(0, 1);
  for (const form of forms) items.push({ label: code + (forms.length > 1 ? ' ' + form : ''), sub: `${sp.raw.measurements.lengthCm} cm k${sp.k.toFixed(2)}`, shape: V.readShape(path.join(SHAPES, sp.stemOf[form] + '.json')), textures: { skin: loadTex(path.join(TEX, sp.id, form + '.png')) } });
}
// sort by size so neighbours are comparable; vanilla items placed among them by length
for (const it of items) { const b = bounds(it.shape); it.b = b; it.len = b.x1 - b.x0; it.hgt = b.y1 - b.y0; }
items.sort((a, b) => a.len - b.len);

const W = 2400, pad = 14, rowsOut = [];
let row = [], rw = pad;
for (const it of items) {
  it.w = Math.ceil(Math.max(it.len * PPV, 170)) + 2 * pad; it.h = Math.ceil(it.hgt * PPV) + 2 * pad;
  if (rw + it.w > W && row.length) { rowsOut.push(row); row = []; rw = pad; }
  row.push(it); rw += it.w;
}
if (row.length) rowsOut.push(row);
const playerH = 1.8 * 16 * PPV;
const rowH = rowsOut.map(r => Math.max(...r.map(i => i.h), 16 * PPV) + 60);
const img = new Image(W, rowH.reduce((a, b) => a + b, 0) + 30, [236, 236, 232, 255]);
text(img, `lineup: ${VIEW} view, rest pose, ${PPV} px per voxel; grid = 1 block; red bar = player 1.8 blocks`, 6, 6);
let y = 30;
rowsOut.forEach((r, ri) => {
  const base = y + rowH[ri] - 46;                                // ground line
  for (let gy = base; gy > y; gy -= 16 * PPV) for (let x = 0; x < W; x += 2) img.set(x, gy, [190, 190, 186, 255]);
  for (let k = 0; k < Math.min(playerH, rowH[ri] - 30); k++) for (let x = 2; x < 6; x++) img.set(x, base - k, [200, 60, 60, 255]);
  let x = pad + 8;
  for (const it of r) {
    const res = render({ shape: it.shape, textures: it.textures, cam: VIEW, w: it.w, h: it.h, scale: PPV, center: [(it.b.x0 + it.b.x1) / 2, -(it.b.y0 + it.b.y1) / 2], bg: [236, 236, 232, 255], checker: false });
    blit(img, res.img, x, base - it.h + pad);
    const c = countEls(it.shape);
    text(img, it.label, x + 2, base + 4, it.vanilla ? [150, 30, 30, 255] : undefined);
    text(img, it.sub, x + 2, base + 17);
    text(img, `${c.n} el, ${(it.len / 16).toFixed(2)} x ${(it.hgt / 16).toFixed(2)} b`, x + 2, base + 30);
    x += it.w;
  }
  y += rowH[ri];
});
fs.mkdirSync(path.dirname(OUTF), { recursive: true });
fs.writeFileSync(OUTF, img.png());
console.log('wrote ' + OUTF);
