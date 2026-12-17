// Textured orthographic renderer for VS shape JSON (no dependencies).
// Library: render({ shape, textures, poses, cam, scale, w, h, center, bg }) -> { img, project }
// CLI:     node tools/shapepreview/render.js <shape.json> <texture.png> <out.png> [--anim code] [--frame f] [--view side|top|front|three|below]
'use strict';
const fs = require('fs'), path = require('path');
const V = require('../lib/vsshape');
const { decodePng, Image } = require('../lib/png');

const VIEWS = {
  side: { yaw: 0, pitch: 0 },            // camera at +Z: head (-X) to the left, left wing toward the viewer
  top: { yaw: 0, pitch: 90 },            // camera above
  below: { yaw: 0, pitch: -90 },         // camera below
  front: { yaw: 90, pitch: 0 },          // camera at -X looking at the bill
  three: { yaw: 40, pitch: 22 },         // front 3/4 from above-left
  rear3: { yaw: -140, pitch: 25 },
};

function camMatrix(cam) {
  // view = Rx(pitch) * Ry(yaw): yaw turns the model about Y, pitch tilts the camera over it
  return V.mul(V.rotX(cam.pitch || 0), V.rotY(cam.yaw || 0));
}

// textures: { code: {w,h,data} }, sizes in UV from shape.textureWidth/Height (or textureSizes)
function render(opt) {
  const { shape, textures } = opt;
  const cam = typeof opt.cam === 'string' ? VIEWS[opt.cam] : (opt.cam || VIEWS.side);
  const W = opt.w || 320, H = opt.h || 240;
  const qs = V.quads(shape, opt.poses || null);
  const cm = camMatrix(cam);
  // opt.persp = { d, ox, oy, pivot }: pinhole camera d voxels from the pivot (default: bbox centre), the pivot shifted
  // ox/oy voxels off the view axis (like a bird left/right of the screen centre in a game screenshot)
  let proj = p => { const v = V.apply(cm, p); return [v[0], -v[1], v[2]]; };
  if (opt.persp) {
    const ps = opt.persp; let pv = ps.pivot;
    if (!pv) { const b = [[1e9, -1e9], [1e9, -1e9], [1e9, -1e9]]; for (const q of qs) for (const p of q.pts) for (let k = 0; k < 3; k++) { b[k][0] = Math.min(b[k][0], p[k]); b[k][1] = Math.max(b[k][1], p[k]); } pv = b.map(r => (r[0] + r[1]) / 2); }
    proj = p => { const v = V.apply(cm, [p[0] - pv[0], p[1] - pv[1], p[2] - pv[2]]); const x = v[0] + (ps.ox || 0), y = v[1] + (ps.oy || 0), f = ps.d / Math.max(1e-3, ps.d - v[2]); return [x * f, -y * f, v[2]]; };
  }
  // fit
  let scale = opt.scale, center = opt.center;
  if (!scale || !center) {
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const q of qs) for (const p of q.pts) { const s = proj(p); x0 = Math.min(x0, s[0]); x1 = Math.max(x1, s[0]); y0 = Math.min(y0, s[1]); y1 = Math.max(y1, s[1]); }
    if (!scale) scale = 0.86 * Math.min(W / Math.max(1e-3, x1 - x0), H / Math.max(1e-3, y1 - y0));
    if (!center) center = [(x0 + x1) / 2, (y0 + y1) / 2];
  }
  const toScreen = p => { const s = proj(p); return [W / 2 + (s[0] - center[0]) * scale, H / 2 + (s[1] - center[1]) * scale, s[2]]; };
  const img = new Image(W, H);
  const bg = opt.bg || [228, 230, 233, 255];
  img.fill(bg);
  if (opt.checker !== false) for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (((x >> 3) + (y >> 3)) & 1) img.set(x, y, bg.map((c, i) => i < 3 ? c - 10 : 255));
  if (opt.ground != null) { // ground line at world y = opt.ground (side-ish views)
    const g = toScreen([0, opt.ground, 8]); const gy = Math.round(g[1]);
    for (let y = gy; y < H; y++) for (let x = 0; x < W; x++) img.set(x, y, [196, 186, 165, 255]);
  }
  const zb = new Float32Array(W * H).fill(-Infinity);
  const light = V.norm([-0.35, 0.85, 0.45]);
  const tw = shape.textureWidth || 16, th = shape.textureHeight || 16;
  for (const q of qs) {
    const tex = textures && textures[q.tex];
    const P = q.pts.map(toScreen);
    const nd = q.n[0] * light[0] + q.n[1] * light[1] + q.n[2] * light[2];
    const lit = 0.62 + 0.38 * Math.max(0, nd) + 0.06 * Math.min(0, nd);
    const ts = (shape.textureSizes && shape.textureSizes[q.tex]) || [tw, th];
    for (const [ia, ib, ic] of [[0, 1, 2], [0, 2, 3]]) {
      const a = P[ia], b = P[ib], c = P[ic];
      const den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); if (Math.abs(den) < 1e-9) continue;
      const xa = Math.max(0, Math.floor(Math.min(a[0], b[0], c[0]))), xb = Math.min(W - 1, Math.ceil(Math.max(a[0], b[0], c[0])));
      const ya = Math.max(0, Math.floor(Math.min(a[1], b[1], c[1]))), yb = Math.min(H - 1, Math.ceil(Math.max(a[1], b[1], c[1])));
      for (let y = ya; y <= yb; y++) for (let x = xa; x <= xb; x++) {
        const px = x + 0.5, py = y + 0.5;
        const w1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den, w2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den, w3 = 1 - w1 - w2;
        if (w1 < -1e-5 || w2 < -1e-5 || w3 < -1e-5) continue;
        const z = w1 * a[2] + w2 * b[2] + w3 * c[2], zi = y * W + x;
        if (z <= zb[zi] + 1e-5) continue;
        let col = [200, 0, 200, 255];
        if (tex && q.uv) {
          const ua = q.uv[ia], ub = q.uv[ib], uc = q.uv[ic];
          const u = w1 * ua[0] + w2 * ub[0] + w3 * uc[0], v = w1 * ua[1] + w2 * ub[1] + w3 * uc[1];
          let tx = Math.floor(u / ts[0] * tex.w - 1e-6), ty = Math.floor(v / ts[1] * tex.h - 1e-6);
          tx = Math.min(tex.w - 1, Math.max(0, tx)); ty = Math.min(tex.h - 1, Math.max(0, ty));
          const o = (ty * tex.w + tx) * 4;
          if (tex.data[o + 3] < 128) continue; // alpha test
          col = [tex.data[o], tex.data[o + 1], tex.data[o + 2], 255];
        }
        zb[zi] = z;
        img.set(x, y, [Math.min(255, col[0] * lit), Math.min(255, col[1] * lit), Math.min(255, col[2] * lit), 255].map(Math.round));
      }
    }
  }
  if (opt.outline !== false) { // darken silhouette and depth-discontinuity edges a little
    const cp = Buffer.from(img.data);
    for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
      const z = zb[y * W + x]; if (z === -Infinity) continue;
      const nb = [zb[y * W + x - 1], zb[y * W + x + 1], zb[(y - 1) * W + x], zb[(y + 1) * W + x]];
      if (nb.some(n => n === -Infinity)) { const o = (y * W + x) * 4; for (let k = 0; k < 3; k++) img.data[o + k] = cp[o + k] * 0.6; }
    }
  }
  return { img, scale, center, project: p => toScreen(p) };
}

function loadTex(file) { return decodePng(fs.readFileSync(file)); }

// paste src Image into dst at x,y
function blit(dst, src, x, y) {
  for (let j = 0; j < src.h; j++) for (let i = 0; i < src.w; i++) { const o = (j * src.w + i) * 4; dst.set(x + i, y + j, [src.data[o], src.data[o + 1], src.data[o + 2], src.data[o + 3]]); }
}

// tiny 3x5 font, 2x scaled
const FONT = { A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111', F: '111100110100100', G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111', M: '101111111101101', N: '110101101101101', O: '010101101101010', P: '110101110100100', Q: '010101101110011', R: '110101110101101', S: '011100010001110', T: '111010010010010', U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101', Y: '101101010010010', Z: '111001010100111', '0': '111101101101111', '1': '010110010010111', '2': '110001010100111', '3': '110001010001110', '4': '101101111001001', '5': '111100110001110', '6': '011100111101111', '7': '111001010010010', '8': '111101111101111', '9': '111101111001110', '.': '000000000000010', '/': '001001010100100', '(': '010100100100010', ')': '010001001001010', '%': '101001010100101', '-': '000000111000000', ':': '000010000010000', ',': '000000000010100', ' ': '000000000000000', '_': '000000000000111', '=': '000111000111000' };
function text(img, str, x, y, col) {
  col = col || [20, 20, 20, 255]; let cx = x;
  for (const ch of String(str)) { const g = FONT[ch.toUpperCase()] || FONT[' ']; for (let i = 0; i < 15; i++) if (g[i] === '1') for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) img.set(cx + (i % 3) * 2 + a, y + Math.floor(i / 3) * 2 + b, col); cx += 8; }
}

module.exports = { render, VIEWS, loadTex, blit, text };

if (require.main === module) {
  const args = process.argv.slice(2);
  const opt = k => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : null; };
  const pos = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--')));
  if (pos.length < 3) { console.error('usage: node render.js shape.json texture.png out.png [--anim code] [--frame f] [--view side]'); process.exit(1); }
  const shape = V.readShape(pos[0]);
  const tex = loadTex(pos[1]);
  const textures = {}; for (const k of Object.keys(shape.textures || { skin: 1 })) textures[k] = tex;
  let poses = null; const ac = opt('--anim');
  if (ac) { const a = shape.animations.find(x => x.code === ac); poses = V.animPose(a, +(opt('--frame') || 0)); }
  const r = render({ shape, textures, poses, cam: opt('--view') || 'side', w: 480, h: 360, ground: 0 });
  fs.mkdirSync(path.dirname(path.resolve(pos[2])), { recursive: true });
  fs.writeFileSync(pos[2], r.img.png());
  console.log('wrote', pos[2]);
}
