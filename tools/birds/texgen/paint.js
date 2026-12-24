// Paints one form's texture atlas from the plumage map. Rig-independent: the rig names the region of every texel
// (rig.classify) and cuts alpha (rig.mask); this module resolves colours, patterns, overrides and marks.
// Deterministic: all randomness comes from a hash of (seed, element, face, texel).
'use strict';
const V = require('../lib/vsshape');
const { Image } = require('../lib/png');
const C = require('./color');

// region fallbacks: a region not given in the plumage map takes the colour of the next one in its chain
const FALLBACK = {
  disc: 'face', discRim: 'crown', discBrow: 'disc', nape: 'crown', face: 'crown', lores: 'face', malar: 'face', eyeline: 'face', supercilium: 'face', crest: 'crown',
  throat: 'breast', flanks: 'breast', belly: 'breast', vent: 'belly',
  scapulars: 'mantle', rump: 'mantle', coverts: 'mantle', secondaries: 'coverts', tertials: 'secondaries',
  primaries: 'secondaries', primaryCoverts: 'primaries', underwing: 'belly',
  tail: 'primaries', tailUnder: 'tail', tailOuter: 'tail', tailOuterUnder: 'tailOuter',
  billLower: 'bill', feet: 'legs', crown: 'mantle', mantle: 'crown', thigh: 'flanks',
};
const GROUPS = {
  head: ['crown', 'nape', 'face', 'lores', 'malar', 'eyeline', 'supercilium', 'throat', 'crest'],
  underparts: ['throat', 'breast', 'flanks', 'belly', 'vent'],
  upperparts: ['nape', 'mantle', 'scapulars', 'rump'],
  wing: ['scapulars', 'coverts', 'secondaries', 'tertials', 'primaries', 'primaryCoverts'],
  tailAll: ['tail', 'tailUnder', 'tailOuter', 'tailOuterUnder'],
};
// Vanilla-style texture treatment (all deterministic): measured colours are muted toward their own grey and the
// contrast is pulled toward the middle, then each texel gets value noise, a soft 2x2 mottle, irregular feather
// scallops, darker plate edges and a gentle top-dark / belly-light gradient. Species may override with
// form.style = { saturation, contrast, brightness, noise, mottle, edge, gradient }.
const STYLE = { saturation: 0.74, contrast: 0.86, brightness: 1.06, noise: 0.075, mottle: 0.07, edge: 0.84, gradient: 0.07, flecks: 0.07, cells: 0.1 };   // flecks: warm / cool hue per texel, cells: lighter and darker feathers (both low on a white bird)
function mute(col, st) {
  const l = 0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2];
  return col.map(v => { const x = l + (v - l) * st.saturation; return Math.max(0, Math.min(255, (124 + (x - 124) * st.contrast) * st.brightness)); });
}
const DEFAULTS = { bill: '#3a3434', legs: '#6b5a4a', breast: '#a09080', mantle: '#7a6a5a' };
const NO_TEXTURE = new Set(['bill', 'billLower', 'legs', 'feet', 'eye']);

function hash(...a) { let h = 2166136261 >>> 0; for (const v of a) { const s = String(v); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } h ^= 0x9e37; h = Math.imul(h, 2246822519) >>> 0; } h ^= h >>> 15; return (h >>> 0) / 4294967296; }

function parsePaint(p) {
  if (p == null) return null;
  if (typeof p === 'string') return { color: C.hex(p), patterns: [] };
  const pats = p.pattern ? (Array.isArray(p.pattern) ? p.pattern : [p.pattern]) : [];
  return { color: C.hex(p.color), patterns: pats.map(x => Object.assign({}, x, { color: x.color ? C.hex(x.color) : null })), jitter: p.jitter, shade: p.shade };
}
function resolveRegion(form, region) {
  const seen = new Set(); let r = region;
  while (r && !seen.has(r)) {
    seen.add(r);
    if (form.regions[r] != null) return parsePaint(form.regions[r]);
    if (r === 'underPrimaries') { // derived: flight feathers seen from below are paler
      const a = resolveRegion(form, 'primaries'), b = resolveRegion(form, 'underwing');
      return { color: C.mix(a.color, b.color, 0.45), patterns: [] };
    }
    if (DEFAULTS[r] && !FALLBACK[r]) return parsePaint(DEFAULTS[r]);
    r = FALLBACK[r];
  }
  return parsePaint(DEFAULTS[region] || '#808080');
}
const inGroup = (names, region) => names.some(n => n === region || (GROUPS[n] && GROUPS[n].includes(region)));
const inRange = (rng, v) => !rng || (v != null && v >= rng[0] && v <= rng[1]);

// closest-point parameter (0..1) of p on a 2D polyline. With `stops` (one value per vertex) the parameter is
// landmark-indexed: segment i maps linearly onto [stops[i], stops[i+1]] instead of by arc length.
function polyParam(poly, p, stops) {
  let total = 0; const segs = [];
  for (let i = 0; i + 1 < poly.length; i++) { const l = Math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1]); segs.push(l); total += l; }
  let best = Infinity, bestT = 0, acc = 0;
  for (let i = 0; i + 1 < poly.length; i++) {
    const a = poly[i], b = poly[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy || 1;
    const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2));
    const d = Math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1]);
    if (d < best) { best = d; bestT = stops ? stops[i] + t * (stops[i + 1] - stops[i]) : (acc + t * segs[i]) / total; }
    acc += segs[i];
  }
  return bestT;
}

// Angular landmark parameter: the side-profile angle of p around `c` (the body centre), interpolated between the
// angles of the landmark vertices. Unlike closest-point projection this gives clean bands across side faces.
function angParam(poly, stops, c, p) {
  const ang = q => Math.atan2(q[1] - c[1], q[0] - c[0]);
  const a = [ang(poly[0])];
  for (let i = 1; i < poly.length; i++) { let v = ang(poly[i]); while (v - a[i - 1] > Math.PI) v -= 2 * Math.PI; while (v - a[i - 1] < -Math.PI) v += 2 * Math.PI; a.push(v); }
  const dir = Math.sign(a[a.length - 1] - a[0]) || 1, mid = (a[0] + a[a.length - 1]) / 2;
  let ap = ang(p); while (ap - mid > Math.PI) ap -= 2 * Math.PI; while (ap - mid < -Math.PI) ap += 2 * Math.PI;
  const s = (ap - a[0]) * dir;
  if (s <= 0) return stops[0];
  for (let i = 0; i + 1 < a.length; i++) {
    const s0 = (a[i] - a[0]) * dir, s1 = (a[i + 1] - a[0]) * dir;
    if (s <= s1) return stops[i] + (s1 > s0 ? (s - s0) / (s1 - s0) : 1) * (stops[i + 1] - stops[i]);
  }
  return stops[stops.length - 1];
}

function patternHit(pat, tx, seed) {
  // tx: { i, j, w, h, along, across, key }  along/across are texel indices in the feather direction / perpendicular
  const { along: a, across: c, key } = tx;
  const d = pat.density != null ? pat.density : 0.35;
  switch (pat.type) {
    case 'streaks': { // short dark dashes along the feather direction, scattered in staggered cells (no straight rows)
      const sp = pat.spacing || 2, len = pat.length || 2, ci = Math.floor((c + (pat.offset || 0)) / sp);
      const ai = Math.floor((a + (ci & 1 ? Math.ceil(len / 2) : 0)) / len);
      if (hash(seed, key, 'st', ai, ci) >= d) return false;
      return ((c + (pat.offset || 0)) - ci * sp) === Math.floor(hash(seed, key, 'so', ai, ci) * sp);
    }
    case 'spots': {
      const cell = pat.cell || 2, ci = Math.floor(a / cell), cj = Math.floor(c / cell);
      if (hash(seed, key, 'sp', ci, cj) >= d) return false;
      const oi = Math.floor(hash(seed, key, 'sx', ci, cj) * cell), oj = Math.floor(hash(seed, key, 'sy', ci, cj) * cell);
      const sz = pat.size || 1;
      return a - ci * cell >= oi && a - ci * cell < oi + sz && c - cj * cell >= oj && c - cj * cell < oj + sz;
    }
    case 'bars': { // hand-drawn bars: each column's bar wobbles by up to a texel
      const sp = pat.spacing || 3, w = pat.width || 1, wob = pat.straight ? 0 : Math.floor(hash(seed, key, 'bw', c, Math.floor(a / sp)) * 2.2) - 1;
      if (pat.broken && hash(seed, key, 'bk', c, Math.floor(a / sp)) < pat.broken * (c === 0 || c === (key.endsWith('.west') || key.endsWith('.east') ? tx.w : tx.h) - 1 ? 3 : 1)) return false;   // opt-in: gaps, most at the sides
      return ((a + wob + (pat.offset || 0)) % sp + sp) % sp < w; }
    case 'scaling': { // staggered feather crescents
      const cw = pat.cell || 3, row = Math.floor(c / 2), shift = (row % 2) * Math.floor(cw / 2);
      return c % 2 === 1 && ((a + shift) % cw) !== 0 && hash(seed, key, 'sc', Math.floor((a + shift) / cw), c) < (pat.density || 0.8);
    }
    case 'edges': { const sp = pat.spacing || 2, wob = !pat.straight && hash(seed, key, 'ew', Math.floor(a / 2), c) < 0.25 ? 1 : 0;
      return ((c + wob + (pat.offset || 0)) % sp + sp) % sp === sp - 1 && hash(seed, key, 'ed', a, c) < (pat.density || 0.85); }
    case 'mottle': return hash(seed, key, 'mo', a, c) < d;
    // opt-in patterns of the 2026-12-21 birds: drawn feathers instead of scattered texels
    case 'dots': {                          // staggered rows of spots (burrowing owl): one spot per cell, jittered by a texel, some missing
      const ca = pat.cell || 3, cc = pat.cellC || ca, cj = Math.floor(c / cc), sh = (cj & 1) * (ca >> 1), ci = Math.floor((a + sh) / ca);
      if (hash(seed, key, 'dt', ci, cj) >= (pat.density != null ? pat.density : 0.85)) return false;
      const oi = Math.floor(hash(seed, key, 'da', ci, cj) * Math.max(1, ca - (pat.len || 1))), oj = Math.floor(hash(seed, key, 'dc', ci, cj) * Math.max(1, cc - 1));
      const pa = a + sh - ci * ca, pc = c - cj * cc;
      return pa >= oi && pa < oi + (pat.len || 1) && pc >= oj && pc < oj + (pat.size || 1);
    }
    case 'feathers': {                      // overlapping feathers: the rear edge of every staggered cell
      const ca = pat.cell || 4, cc = pat.cellC || 2, cj = Math.floor(c / cc), sh = (cj & 1) * (ca >> 1) + (hash(seed, key, 'fj', cj) < 0.4 ? 1 : 0), pa = ((a + sh) % ca + ca) % ca;
      return pa === ca - 1 && hash(seed, key, 'fe', Math.floor((a + sh) / ca), cj, c - cj * cc) < (pat.density != null ? pat.density : 0.85);
    }
    case 'wavy': {                          // broken wavy bars across the feather direction, `run` texels at a stretch
      const sp = pat.spacing || 3, run = pat.run || 2, k = Math.floor(c / run), wob = Math.floor(hash(seed, key, 'wy', k) * sp), row = Math.floor((a + wob) / sp);
      return (a + wob) - row * sp < (pat.width || 1) && hash(seed, key, 'wr', k, row) < (pat.density != null ? pat.density : 0.75);
    }
    case 'crossbars': {                     // fine broken cross-bars (ptarmigan): dashes of `run` texels with `gap` between, every row moved on from the last
      const sp = pat.spacing || 3, run = pat.run || 2, per = run + (pat.gap || 1), row = Math.floor(a / sp);
      const cc = c + row * (pat.shift != null ? pat.shift : 1) + Math.floor(hash(seed, key, 'cr', row) * per), k = Math.floor(cc / per);
      return a - row * sp < (pat.width || 1) && cc - k * per < run && hash(seed, key, 'cb', row, k) < (pat.density != null ? pat.density : 0.9);
    }
    case 'fringe': return (pat.at || 'end') === 'end' ? a >= tx.alongN - (pat.width || 1) : a < (pat.width || 1);
  }
  return false;
}

// model: Model (packed), rig, form: resolved form, opts: { seed }
function paintForm(model, form, opts = {}) {
  const rig = model.rig, b = model.b, atlas = b.atlas, seed = opts.seed || 1;
  const img = new Image(atlas.w, atlas.h, [0, 0, 0, 0]);
  const Wm = model.fk({});
  const lm = rig.landmarks(model, Wm);
  const P = model.sp.prop, eyeSpec = form.eye || {};
  const marks = form.marks || [];
  const mark = type => marks.find(m => m.type === type);
  const overrides = (form.overrides || []).map(o => Object.assign({}, o, { paintP: parsePaint(o.paint) }));
  const hasEyeEl = !!(b.get('eyes') || b.get('eyeL'));
  const st = Object.assign({}, STYLE, form.style || {});
  const body = b.get('body'), cy = lm.center ? lm.center[1] : 8, halfD = body ? (body.to[1] - body.from[1]) * 0.8 : 2;

  for (const rect of atlas.rects) {
    const n = b.get(rect.name), size = [n.to[0] - n.from[0], n.to[1] - n.from[1], n.to[2] - n.from[2]];
    const elLike = { from: [0, 0, 0], to: size };
    const face = rect.face, sideFace = face === 'north' || face === 'south', endFace = face === 'east' || face === 'west';
    for (let j = 0; j < rect.h; j++) for (let i = 0; i < rect.w; i++) {
      const s = (i + 0.5) / rect.w, t = (j + 0.5) / rect.h;
      const lp = V.facePoint(elLike, face, s, t);
      const f = [lp[0] / (size[0] || 1), lp[1] / (size[1] || 1), lp[2] / (size[2] || 1)];
      const wp = V.apply(Wm[rect.name], lp);
      const tx = { role: n.role, side: n.side, face, f, el: rect.name };
      const info = rig.classify(model, tx);
      let region = info.region;
      const u = lm.center ? angParam(lm.ventral, lm.ventralU, lm.center, wp) : polyParam(lm.ventral, wp, lm.ventralU);
      const d = lm.center ? angParam(lm.dorsal, lm.dorsalU, lm.center, wp) : polyParam(lm.dorsal, wp, lm.dorsalU);
      // feather-direction texel coordinates
      const along = endFace ? j : i, across = endFace ? i : j, alongN = endFace ? rect.h : rect.w;
      const key = rect.name + '.' + face;
      const ptx = { i, j, w: rect.w, h: rect.h, along, across, alongN, key };

      let paint = resolveRegion(form, region);
      if (region === 'bill' || region === 'billLower') {
        const tip = form.regions.billTip;
        if (tip && info.along > 1 - (form.regions.billTipLength || 0.35)) paint = parsePaint(tip);   // along = 1 at the tip
      }
      for (const o of overrides) {
        if (o.regions && !inGroup(o.regions, region)) continue;
        if (o.roles && !o.roles.includes(n.role)) continue;
        // ragged (opt-in): the edges of the u / height / hy (and hx) ranges are moved by up to half of it either way, texel column by column (hx: row by row)
        const q = o.ragged ? (hash(seed, key, 'rg', endFace || sideFace ? i : j) - 0.5) * o.ragged : 0, qx = o.ragged ? (hash(seed, key, 'rx', j) - 0.5) * o.ragged : 0;
        const add = (v, x) => v == null ? v : v + x;
        if (!inRange(o.u, add(u, q)) || !inRange(o.d, d) || !inRange(o.along, info.along) || !inRange(o.height, add(info.height, q)) || !inRange(o.outer, info.outer) || !inRange(o.hx, add(info.hx, qx)) || !inRange(o.hy, add(info.hy, q))) continue;
        if (o.faces && !o.faces.includes(face)) continue;
        if (o.collar && !(lm.collar && inRange(o.collar, lm.collar(wp, o.collarTilt)))) continue;
        if (o.paint) paint = o.paintP;
        if (o.region) { region = o.region; paint = resolveRegion(form, region); }
      }
      let col = paint.color.slice();
      for (const pat of paint.patterns) if (patternHit(pat, ptx, seed)) col = pat.color ? C.mix(col, pat.color, pat.opacity != null ? pat.opacity : 1) : C.scale(col, pat.shade || 0.8);

      // ---- marks ----
      const wb = mark('wingBars');
      if (wb && (n.role === 'arm' || info.plate) && sideFace && info.region !== 'underwing' && info.along < (wb.until || 0.74)) {
        // bars at arm heights `at`; one texel tall (two with width 2), ragged: a few texels skipped or softened
        const ys = (wb.at || [0.55, 0.72]).slice(0, wb.count || 2), dh = (info.hScale || 1) / rect.h;
        for (const y of ys) {
          const d = info.height - y;
          if (d > -dh / 2 && d <= dh / 2 + (wb.width === 2 ? dh : 0)) {
            const hv = hash(seed, key, 'wb', i, y);
            if (hv > 0.1) col = C.mix(col, C.hex(wb.color), hv < 0.3 ? 0.6 : 1);
          }
        }
      }
      const pp = mark('primaryPatch');
      if (pp && n.role === 'hand' && sideFace && region !== 'underPrimaries' && info.along >= pp.from && info.along <= pp.to && info.height < (pp.height || 0.85)) col = C.hex(pp.color);
      const ppu = mark('underwingBar');
      if (ppu && (region === 'underwing' || region === 'underPrimaries') && (n.role === 'arm' ? info.height < 0.5 : info.along < 0.35)) col = C.hex(ppu.color);
      const tc = mark('tailCorners');
      if (tc && (n.role === 'tailFan' || (tc.central && n.role === 'tail')) && (face === 'up' || face === 'down' || sideFace) &&
          info.along > 1 - (tc.size || 0.15) && (n.role === 'tail' || info.outer > 1 - (tc.lateral || 0.6))) col = C.hex(tc.color);
      // ---- eye (head side faces): one dark texel (2x2 with a glint on big heads or with eyePx); ring = thin, blended ----
      let isEye = false;
      const eyeFaces = P.eyesFront ? face === 'west' : sideFace;            // owls: both eyes on the facial disc
      if (n.role === 'eye') {                                              // eye element: the whole face is the eye
        isEye = true;
        const iris = C.hex(eyeSpec.iris || '#1a1210'), pupil = C.hex(eyeSpec.pupil || '#0c0a0a'), e = rect.w;
        const li = face === 'north' ? rect.w - 1 - i : i, bright = C.lum(iris) >= 60;
        if (e === 1) col = bright ? iris : pupil;
        else {
          const c0 = (e - 1) / 2; col = bright && Math.hypot(li - c0, j - c0) >= e * 0.3 ? iris : pupil;
          if (li === 0 && j === 0 && eyeSpec.glint !== false) col = C.mix(pupil, [255, 255, 255], 0.55);
        }
      }
      if (n.role === 'head' && eyeFaces) {
        const e = P.eyePx || (rect.w >= 16 ? 2 : 1);                      // eye size in px
        const ey0 = Math.round((1 - P.eyeY) * rect.h - e / 2);
        const cx = P.eyesFront ? [0.5 - (P.eyeSep || 0.5) / 2, 0.5 + (P.eyeSep || 0.5) / 2] : [face === 'north' ? 1 - P.eyeX : P.eyeX];
        let ex0 = Math.round(cx[0] * rect.w - e / 2);
        for (const x of cx) { const e0 = Math.round(x * rect.w - e / 2); if (i >= e0 - 1 && i <= e0 + e) ex0 = e0; }
        const inX = i >= ex0 && i < ex0 + e, inY = j >= ey0 && j < ey0 + e;
        const er = mark('eyeRing');
        if (er) {
          const st = er.style || 'full';
          const rowAbove = inX && j === ey0 - 1, rowBelow = inX && j === ey0 + e;
          const front = face === 'south' ? i === ex0 - 1 : i === ex0 + e, back = face === 'south' ? i === ex0 + e : i === ex0 - 1;
          const ring = (st === 'full' && ((rowAbove || rowBelow) || ((front || back) && inY))) || (st === 'broken' && (rowAbove || rowBelow)) ||
            (st === 'upper' && rowAbove) || (st === 'lower' && rowBelow) || (st === 'rear' && back && inY);
          if (ring) col = C.mix(col, C.hex(er.color), er.opacity != null ? er.opacity : 0.55);
        }
        if (inX && inY && !hasEyeEl) {
          isEye = true;
          const iris = C.hex(eyeSpec.iris || '#1a1210'), pupil = C.hex(eyeSpec.pupil || '#0c0a0a');
          const li = face === 'south' ? i - ex0 : ex0 + e - 1 - i, lj = j - ey0; // li 0 = bill side
          const bright = C.lum(iris) >= 60;                                  // coloured iris (towhee, owls) shows
          if (e === 1) col = bright ? iris : pupil;
          else {
            const c0 = (e - 1) / 2; col = bright && Math.hypot(li - c0, lj - c0) >= e * 0.3 ? iris : pupil;
            if (li === 0 && lj === 0 && eyeSpec.glint !== false) col = C.mix(pupil, [255, 255, 255], 0.55);
          }
        }
      }
      // ---- feather texture & noise ----
      if (!isEye) col = mute(col, st);
      if (!NO_TEXTURE.has(region) && !isEye) {
        const jit = paint.jitter != null ? paint.jitter : st.noise;
        let k = 1 + (hash(seed, key, 'n', i, j) - 0.5) * 2 * jit;                          // per-texel value noise
        k += (hash(seed, key, 'm', i >> 1, j >> 1) - 0.5) * 2 * st.mottle;                  // soft 2x2 mottle
        const wingy = ['arm', 'hand', 'tail', 'tailFan', 'covertsPlate', 'tertialPlate', 'tailBase'].includes(n.role) || !!info.wingy;
        // painterly feathers: staggered 3x2 feather cells, each a little lighter or darker, darker at its tip
        // (the end pointing back), lighter at its base - overlapping feathers without straight rows
        {
          const fr = Math.floor(across / 2), sh = (fr & 1) ? 1 + Math.floor(hash(seed, key, 'fs', fr) * 2) : 0;
          const fc = Math.floor((along + sh) / 3), pos = (along + sh) % 3;
          k += (hash(seed, key, 'fc', fc, fr) - 0.5) * st.cells;
          if (pos === 2 && hash(seed, key, 'ft', fc, fr) < 0.75) k -= wingy ? 0.06 : 0.045; else if (pos === 0) k += 0.025;
        }
        // darker feather edges: plate rims (strongest along the lower / trailing edge)
        if (wingy && (sideFace || face === 'up')) {
          if (j === rect.h - 1 || i === rect.w - 1) k *= st.edge; else if (j === 0 || i === 0) k *= 1 - (1 - st.edge) * 0.5;
        }
        // gentle countershading: darker back, lighter belly (world height around the body centre)
        k *= 1 - st.gradient * Math.max(-1, Math.min(1, (wp[1] - cy) / halfD));
        col = C.scale(col, k);
        const hue = (hash(seed, key, 'h', i >> 1, j) - 0.5) * st.flecks;                         // warm / cool flecks
        col = [Math.min(255, col[0] * (1 + hue)), col[1], Math.min(255, col[2] * (1 - hue))];
      } else if (!isEye) col = C.scale(col, 1 + (hash(seed, key, 'n', i, j) - 0.5) * 0.06);
      const alpha = (P.cutPlates && !opts.alpha) || rig.mask(model, tx) ? 255 : 0;   // cutPlates: the cuts are in the model, not in the skin
      img.set(rect.x + i, rect.y + j, [col[0], col[1], col[2], alpha]);
    }
  }
  if (model.b.gutter) bleedBorders(img, model.b.atlas.rects, model.b.gutter);
  return img;
}

// cleanEdges: each rect's border texels, colour and alpha, are repeated into the empty gutter around it. Without it the edge of a face
// samples its neighbour in the atlas, and a cut-away (transparent) edge shows as a hairline or a dotted outline.
function bleedBorders(img, rects, G) {
  for (const r of rects) for (let y = -G; y < r.h + G; y++) for (let x = -G; x < r.w + G; x++) {
    if (x >= 0 && x < r.w && y >= 0 && y < r.h) continue;
    const sx = r.x + Math.min(r.w - 1, Math.max(0, x)), sy = r.y + Math.min(r.h - 1, Math.max(0, y)), o = (sy * img.w + sx) * 4;
    img.set(r.x + x, r.y + y, [img.data[o], img.data[o + 1], img.data[o + 2], img.data[o + 3]]);
  }
}

module.exports = { paintForm, resolveRegion, FALLBACK, GROUPS };
