// Birds mod: deterministic, seeded synthesis of the wing sounds (realworldassets/assets/realworldassets/sounds/bird/wing/*.ogg).
// Wing sounds are filtered noise whose amplitude is gated by a wingbeat pulse train (asymmetric: sharp downstroke,
// soft upstroke) and whose band sweeps per beat, plus kind-specific tonal layers (hum, whistle). No beeps.
// usage: node tools/soundgen/gen.js [--spectrograms]   (spectrogram PNGs go to tools/soundgen/out/, git-ignored)
'use strict';
const fs = require('fs'), path = require('path');
const { SR, writeOgg, spectrogram } = require('./encode');
const OUT = require('../lib/paths').WING;
const PNG = path.join(__dirname, 'out');

function hashStr(s) { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function rngFor(name) {
  let a = hashStr(name) || 1;
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
let R;
const TAU = Math.PI * 2;

// state-variable filter with per-sample cutoff (fc[i] in Hz) -> bandpass or lowpass output
function svf(x, fcFn, q, mode) {
  const y = new Float32Array(x.length); let lo = 0, bp = 0;
  for (let i = 0; i < x.length; i++) {
    const f = 2 * Math.sin(Math.PI * Math.min(fcFn(i / SR), SR * 0.4) / SR);
    const hi = x[i] - lo - bp / q; bp += f * hi; lo += f * bp;
    y[i] = mode === 'bp' ? bp : mode === 'lp' ? lo : hi;
  }
  return y;
}
const noise = n => { const b = new Float32Array(n); for (let i = 0; i < n; i++) b[i] = R() * 2 - 1; return b; };

// Wingbeat gate: returns {gate, phaseBeat} arrays. rate(t) in Hz; each beat has its own random amplitude.
function wingGate(dur, rate, opts = {}) {
  const n = Math.round(dur * SR), g = new Float32Array(n), beat = new Float32Array(n);
  const { sharp = 0.55, jitter = 0.25, amp = t => 1 } = opts;
  let ph = R(), j = 0, a = 1 - jitter * R();
  for (let i = 0; i < n; i++) {
    const t = i / SR; ph += rate(t) / SR;
    if (ph >= 1) { ph -= 1; j++; a = 1 - jitter * R(); }
    // downstroke pulse in first 55% of the beat, small upstroke swish after
    const down = ph < 0.55 ? Math.pow(Math.sin(Math.PI * ph / 0.55), 1 + sharp * 2) : 0;
    const up = ph >= 0.55 ? 0.22 * Math.pow(Math.sin(Math.PI * (ph - 0.55) / 0.45), 2) : 0;
    g[i] = (down + up) * a * amp(t); beat[i] = j + ph;
  }
  return { gate: g, beat };
}
function smooth(x, ms) { // one-pole smoothing of gate to avoid hard edges
  const k = Math.exp(-1 / (ms * 0.001 * SR)); const y = new Float32Array(x.length); let s = 0;
  for (let i = 0; i < x.length; i++) { s = k * s + (1 - k) * x[i]; y[i] = s; }
  return y;
}
function finish(x, peakDb, fadeIn = 0.012, fadeOut = 0.02) {
  let pk = 0; for (const v of x) pk = Math.max(pk, Math.abs(v));
  const g = Math.pow(10, peakDb / 20) / (pk || 1);
  const fi = Math.round(fadeIn * SR), fo = Math.round(fadeOut * SR);
  for (let i = 0; i < x.length; i++) { x[i] *= g; if (i < fi) x[i] *= i / fi; const r = x.length - 1 - i; if (r < fo) x[i] *= r / fo; }
  return x;
}
const addTo = (y, b, g = 1) => { for (let i = 0; i < y.length; i++) y[i] += b[i] * g; return y; };
function mul(a, b) { const y = new Float32Array(a.length); for (let i = 0; i < a.length; i++) y[i] = a[i] * b[i]; return y; }
const env = (n, fn) => { const e = new Float32Array(n); for (let i = 0; i < n; i++) e[i] = fn(i / SR); return e; };

// generic flutter: noise through a bandpass sweeping per beat, gated by wingbeats
function flutter(p) {
  const n = Math.round(p.dur * SR);
  const { gate, beat } = wingGate(p.dur, p.rate, { sharp: p.sharp, jitter: p.jitter, amp: p.amp });
  const g = smooth(gate, p.smoothMs || 1.2);
  const sweep = i => { const fr = beat[i] % 1; return p.f0 + (p.f1 - p.f0) * Math.min(1, fr / 0.55); };
  let body = svf(noise(n), t => sweep(Math.min(n - 1, Math.round(t * SR))), p.q || 1.6, 'bp');
  let hiss = svf(noise(n), () => p.hissF || 5000, 0.8, 'hp');
  let y = mul(body, g);
  if (p.hiss) addTo(y, mul(hiss, g), p.hiss);
  if (p.thump) { // low body thump per downstroke
    const low = svf(noise(n), () => p.thump[0], 1.2, 'lp');
    addTo(y, mul(low, g), p.thump[1]);
  }
  return y;
}

const KINDS = {
  // tiny passerine whirr
  'flutter-small': (v, land) => flutter({ dur: land ? 0.28 : 0.32, rate: t => land ? 30 - 12 * t / 0.28 : 26 + 8 * Math.exp(-t * 6) + v * 2, f0: 1800, f1: 4200 + v * 300, q: 1.1,
    hiss: 0.5, hissF: 3500, sharp: 0.3, jitter: 0.35, amp: t => land ? 0.7 * Math.exp(-t * 3) : Math.min(1, t / 0.02) * Math.exp(-Math.max(0, t - 0.15) * 7) }),
  // robin / jay
  'flutter-medium': (v, land) => flutter({ dur: land ? 0.36 : 0.42, rate: t => land ? 18 - 9 * t / 0.36 : 15 + 5 * Math.exp(-t * 5) + v, f0: 500, f1: 2800 + v * 200, q: 1.0,
    hiss: 0.35, hissF: 3000, thump: [300, 0.5], sharp: 0.5, jitter: 0.3, amp: t => land ? 0.8 * Math.exp(-t * 2.5) : Math.min(1, t / 0.03) * Math.exp(-Math.max(0, t - 0.2) * 6) }),
  // crow / hawk / heron: slow deep whooshes
  'flap-large': (v, land) => flutter({ dur: land ? 0.7 : 0.85, rate: t => land ? 5.5 - 1.5 * t / 0.7 : 4.2 + 1.2 * Math.exp(-t * 2) + v * 0.2, f0: 120, f1: 900 + v * 80, q: 0.9,
    hiss: 0.12, hissF: 2200, thump: [160, 1.3], sharp: 0.9, jitter: 0.25, smoothMs: 6,
    amp: t => land ? Math.exp(-t * 1.2) : Math.min(1, t / 0.05) * Math.exp(-Math.max(0, t - 0.4) * 2.2) }),
  // quail / dove: loud whirr, with wing-clap pulses
  'whir': (v, land) => flutter({ dur: land ? 0.38 : 0.5, rate: t => land ? 22 - 8 * t / 0.38 : 20 + 10 * Math.exp(-t * 8) + v * 2, f0: 700, f1: 3600, q: 0.9,
    hiss: 0.4, hissF: 2500, thump: [250, 0.7], sharp: 0.2, jitter: 0.2, smoothMs: 0.8,
    amp: t => land ? 0.9 * Math.exp(-t * 4) : Math.min(1, t / 0.015) * Math.exp(-Math.max(0, t - 0.25) * 5) }),
  hum: (v, land) => hummer(v, land),
  whistle: (v, land) => whistle(v, land),
};

// hummingbird: ~45 Hz buzz = pulse train through resonant bandpasses -> harmonic comb, plus a soft pitched hum
function hummer(v, land) {
  const dur = land ? 0.5 : 0.6, n = Math.round(dur * SR), y = new Float32Array(n);
  const f0 = 44 + v * 2; let ph = 0, ph2 = 0, ph3 = 0;
  const raw = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const t = i / SR; const f = f0 * (1 + 0.04 * Math.sin(TAU * 3.1 * t + v) + 0.03 * (land ? -t : 0));
    ph += f / SR; if (ph >= 1) ph -= 1;
    raw[i] = Math.pow(Math.sin(Math.PI * ph), 6) * 2 - 0.4 + 0.15 * (R() * 2 - 1); // spiky glottal-like pulse
    ph2 += (f * 4) / SR; ph3 += (f * 9.5 + 3 * Math.sin(TAU * 5 * t)) / SR;
    y[i] = 0.35 * Math.sin(TAU * ph2) + 0.12 * Math.sin(TAU * ph3); // soft pitched hum (~180 Hz, ~420 Hz)
  }
  const buzz = svf(raw, () => 260, 1.2, 'bp'), buzz2 = svf(raw, () => 650, 1.5, 'bp');
  const air = svf(noise(n), () => 2500, 0.7, 'bp');
  const e = env(n, t => Math.min(1, t / 0.08) * Math.min(1, (dur - t) / 0.12));
  const am = env(n, t => 0.8 + 0.2 * Math.sin(TAU * f0 * t));
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = (buzz[i] * 0.9 + buzz2[i] * 0.5 + y[i] * 0.5 + air[i] * 0.08 * am[i]) * e[i];
  return out;
}
// mallard wing whistle: whistling wings = tone (~1.1-1.6 kHz) with beat-synchronous amplitude/pitch, over rhythmic swish
function whistle(v, land) {
  const dur = land ? 0.6 : 0.8, n = Math.round(dur * SR);
  const rate = t => land ? 8 - 3 * t / dur : 7 + 2 * Math.exp(-t * 3) + v * 0.3;
  const { gate, beat } = wingGate(dur, rate, { sharp: 0.7, jitter: 0.2, amp: t => land ? Math.exp(-t * 1.5) : Math.min(1, t / 0.06) * Math.exp(-Math.max(0, t - 0.45) * 3) });
  const g = smooth(gate, 4);
  const swish = svf(noise(n), t => 600 + 1800 * (beat[Math.min(n - 1, Math.round(t * SR))] % 1), 0.9, 'bp');
  const tone = new Float32Array(n); let ph = 0, ph2 = 0;
  for (let i = 0; i < n; i++) {
    const t = i / SR, fr = beat[i] % 1;
    const f = 1150 + 350 * Math.sin(Math.PI * Math.min(1, fr / 0.55)) + v * 60 + 20 * Math.sin(TAU * 31 * t);
    ph += f / SR; ph2 += (f * 2.01) / SR;
    tone[i] = Math.sin(TAU * ph) + 0.25 * Math.sin(TAU * ph2);
  }
  const wob = svf(noise(n), () => 1250, 18, 'bp'); // narrow noise -> breathy whistle
  const low = svf(noise(n), () => 200, 1, 'lp');
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = g[i] * (swish[i] * 0.6 + tone[i] * 0.22 + wob[i] * 1.6 + low[i] * 0.5);
  return out;
}

// feather puff / soft thump for hurt + death
function hurt(v) {
  const dur = 0.22 + v * 0.03, n = Math.round(dur * SR);
  const puff = svf(noise(n), t => 3200 * Math.exp(-t * 9) + 600, 0.9, 'lp');
  const sh = svf(noise(n), () => 3500, 0.8, 'hp');
  const y = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) {
    const t = i / SR, a = Math.min(1, t / 0.003);
    ph += (110 - 55 * (1 - Math.exp(-t * 18)) - v * 6) / SR;
    y[i] = a * (puff[i] * Math.exp(-t * 16) * 1.2 + sh[i] * Math.exp(-t * 28) * 0.25 + Math.sin(TAU * ph) * Math.exp(-t * 20) * 0.8);
  }
  return y;
}

const LEVEL = { 'flutter-small': -8, 'flutter-medium': -6, 'flap-large': -5, hum: -11, whistle: -7, whir: -4 };
const files = [];
function emit(name, buf, peak) { files.push(name); const f = path.join(OUT, name + '.ogg'); writeOgg(finish(buf, peak), f); return f; }
fs.rmSync(OUT, { recursive: true, force: true });
for (const kind of Object.keys(KINDS)) {
  for (let v = 1; v <= 3; v++) { R = rngFor(kind + '-takeoff' + v); emit(kind + '-takeoff' + v, KINDS[kind](v, false), LEVEL[kind]); }
  for (let v = 1; v <= 2; v++) { R = rngFor(kind + '-land' + v); emit(kind + '-land' + v, KINDS[kind](v, true), LEVEL[kind] - 2); }
}
for (let v = 1; v <= 3; v++) { R = rngFor('hurt' + v); emit('hurt' + v, hurt(v), -6); }
console.log('wing sounds: ' + files.length + ' files -> ' + OUT);
if (process.argv.includes('--spectrograms')) {
  for (const n of files) spectrogram(path.join(OUT, n + '.ogg'), path.join(PNG, 'wing-' + n + '.png'), 10000);
  console.log('spectrograms -> ' + PNG);
}
