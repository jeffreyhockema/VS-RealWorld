// Debug helper: render chosen animation frames of one species/form side by side.
// Usage: node tools/shapepreview/frames.js <code> <form> <out.png> <cam> anim:frame [anim:frame ...]
//   cam: side|top|below|front|three|rear3 or yaw,pitch
'use strict';
const fs = require('fs'), path = require('path');
const V = require('../lib/vsshape');
const { Image } = require('../lib/png');
const { render, loadTex, blit, text } = require('./render');
const S = require('../modelgen/species');
const [code, form, out, camArg, ...specs] = process.argv.slice(2);
const sp = S.load(code);
const ROOT = path.resolve(__dirname, '..', '..');
const shape = V.readShape(path.join(require('../lib/paths').SHAPES, sp.id + '.json'));
const tex = loadTex(path.join(require('../lib/paths').TEXTURES, sp.id, form + '.png'));
const cam = camArg.includes(',') ? { yaw: +camArg.split(',')[0], pitch: +camArg.split(',')[1] } : camArg;
const W = +(process.env.FW || 360), H = +(process.env.FH || 300);
const persp = process.env.PERSP ? (([d, ox, oy]) => ({ d: +d, ox: +(ox || 0), oy: +(oy || 0) }))(process.env.PERSP.split(",")) : null;
const frames = specs.map(s => { const [a, f] = s.split(':'); return { a, f: +(f || 0) }; });
let sc = Infinity;
for (const fr of frames) { const an = shape.animations.find(x => x.code === fr.a); const r = render({ shape, textures: { skin: tex }, poses: an ? V.animPose(an, fr.f) : null, cam, w: W, h: H, persp }); sc = Math.min(sc, r.scale); }
const img = new Image(W * frames.length, H + 16, [250, 250, 250, 255]);
frames.forEach((fr, k) => {
  const an = shape.animations.find(x => x.code === fr.a);
  const r = render({ shape, textures: { skin: tex }, poses: an ? V.animPose(an, fr.f) : null, cam, w: W, h: H, scale: sc, persp });
  blit(img, r.img, k * W, 16); text(img, `${fr.a} ${fr.f}`, k * W + 4, 3);
});
fs.writeFileSync(out, img.png());
