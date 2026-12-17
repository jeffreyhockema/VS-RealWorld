// Colour helpers (sRGB 0..255 arrays)
'use strict';
function hex(h) {
  if (Array.isArray(h)) return h.slice(0, 3);
  const s = String(h).replace('#', '');
  if (!/^[0-9a-fA-F]{6}$/.test(s)) throw new Error('bad colour ' + h);
  return [parseInt(s.slice(0, 2), 16), parseInt(s.slice(2, 4), 16), parseInt(s.slice(4, 6), 16)];
}
const clamp = v => Math.max(0, Math.min(255, Math.round(v)));
const mix = (a, b, t) => [clamp(a[0] + (b[0] - a[0]) * t), clamp(a[1] + (b[1] - a[1]) * t), clamp(a[2] + (b[2] - a[2]) * t)];
const scale = (a, k) => [clamp(a[0] * k), clamp(a[1] * k), clamp(a[2] * k)];
const lum = a => 0.299 * a[0] + 0.587 * a[1] + 0.114 * a[2];
module.exports = { hex, mix, scale, clamp, lum };
