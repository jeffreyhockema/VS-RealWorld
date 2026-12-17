// Shared animation library. Animations are written ONCE in terms of semantic controls (body pitch, head yaw, wing
// spread/elevation/sweep/twist, hand fold, tail fan, leg swing/tuck...). Each rig maps controls onto its own bones
// (rig.applyControls), so a new rig reuses every animation here and only overrides what differs.
// Export samples the controls at chosen frames and writes VS keyframes relative to the rest pose.
'use strict';

// ---------------- controls ----------------
const SIDED = ['wingSpread', 'wingElev', 'wingSweep', 'wingTwist', 'handFold', 'handBend', 'handTwist', 'wingDroop', 'legSwing', 'legTuck', 'toeCurl', 'legSpread'];
function defaults() {
  const c = { lift: 0, shiftX: 0, roll: 0, yaw: 0, bodyPitch: 0, crouch: 0, fluff: 0, neckPitch: 0, neckExt: 0,
    headPitch: 0, headYaw: 0, headRoll: 0, billOpen: 0, crest: 0, tailPitch: 0, tailYaw: 0, tailFan: 0, throat: 0, rootPitch: 0, neckS: 0 };
  for (const k of SIDED) { c[k + 'L'] = 0; c[k + 'R'] = 0; }
  return c;
}
// set a sided control on both sides
function both(c, k, v) { c[k + 'L'] = v; c[k + 'R'] = v; return c; }

// ---------------- curve helpers ----------------
const clamp01 = x => Math.max(0, Math.min(1, x));
const EASE = {
  lin: t => t, io: t => t * t * (3 - 2 * t), in: t => t * t, out: t => 1 - (1 - t) * (1 - t), step: t => (t < 1 ? 0 : 1),
  snap: t => 1 - Math.pow(1 - t, 3), // fast start, soft stop (head saccades)
};
// piecewise curve: pts = [[frame, value, ease], ...] (ease of the segment that STARTS at the point; default 'io').
// loop = total frames: after the last point the curve runs back to the first at frame + loop.
function seq(pts, f, loop) {
  if (f <= pts[0][0] && !loop) return pts[0][1];
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], b = pts[i + 1] || (loop ? [pts[0][0] + loop, pts[0][1]] : null);
    if (!b) return a[1];
    let ff = f; if (loop && f < pts[0][0]) ff = f + loop;
    if (ff >= a[0] && ff <= b[0]) { const t = b[0] === a[0] ? 1 : (ff - a[0]) / (b[0] - a[0]); return a[1] + (b[1] - a[1]) * EASE[a[2] || 'io'](t); }
  }
  return pts[pts.length - 1][1];
}
const breaks = (...lists) => lists.flatMap(l => l.map(p => p[0]));
const range = (a, b, step) => { const o = []; for (let x = a; x < b; x += step) o.push(x); return o; };

// One wingbeat of a passerine-style flapper: phase p in [0,1). p=0 = top of the stroke, downstroke ~55%.
function wingbeat(c, p, o = {}) {
  const amp = o.amp || 62, mid = o.mid != null ? o.mid : 8, down = o.down || 0.55;
  // asymmetric cosine: downstroke from top (+amp+mid) to bottom (mid-amp) over [0,down], upstroke back
  const ph = p < down ? (p / down) * 0.5 : 0.5 + ((p - down) / (1 - down)) * 0.5;
  const elev = mid + amp * Math.cos(2 * Math.PI * ph);
  const up = p >= down ? Math.sin(Math.PI * (p - down) / (1 - down)) : 0;      // 0..1..0 during the upstroke
  const dn = p < down ? Math.sin(Math.PI * p / down) : 0;                        // 0..1..0 during the downstroke
  both(c, 'wingSpread', 1);
  both(c, 'wingElev', elev);
  both(c, 'handFold', (o.fold != null ? o.fold : 0.55) * up);                    // hand flexes on the upstroke
  both(c, 'wingSweep', -6 * dn + 22 * up);                                       // forward on the down, back on the up
  both(c, 'wingTwist', -10 * dn + 16 * up);                                      // pronate down, supinate up
  both(c, 'handBend', 12 * Math.cos(2 * Math.PI * (ph - 0.12)) - 4);             // hand lags the arm
  both(c, 'handTwist', -12 * dn + 20 * up);
  c.lift += 0.12 * Math.sin(2 * Math.PI * (ph - 0.15));                          // body rises on the downstroke
  return c;
}
function flightBody(c, ctx, pitch) {
  c.bodyPitch = -ctx.posture + (pitch || 0);   // body horizontal (+ pitch nose up)
  both(c, 'legTuck', 1); both(c, 'toeCurl', 1);
  c.neckPitch = ctx.flightNeck || 0; c.neckS = ctx.flightNeckS || 0;
  return c;
}

// ---------------- the library ----------------
// Each entry: { frames, end: 'Repeat'|'Hold', keys(ctx) -> frame list, at(f, ctx) -> controls }
const LIB = {};

LIB.idle = { frames: 60, end: 'Repeat', name: 'Idle',
  keys: () => [...range(0, 60, 4), 38, 40, 42, 44, 46, 12, 14, 30, 32],
  at(f) {
    const c = defaults();
    c.fluff = 0.03 + 0.03 * Math.sin(2 * Math.PI * f / 20);                            // breathing
    c.headYaw = seq([[0, 0], [12, 0, 'snap'], [14, 14], [30, 14, 'snap'], [32, 0]], f, 60);
    c.headRoll = seq([[0, 0], [12, 0, 'snap'], [14, 6], [30, 6, 'snap'], [32, 0]], f, 60);
    c.tailPitch = seq([[0, 0], [38, 0, 'snap'], [40, 16], [42, 4], [44, 10], [46, 0]], f, 60);   // tail flick
    c.tailFan = seq([[0, 0], [38, 0, 'snap'], [40, 0.25], [46, 0]], f, 60);
    both(c, 'wingDroop', seq([[0, 0], [38, 0, 'snap'], [40, -5], [44, 0]], f, 60));
    return c;
  } };

LIB.look = { frames: 90, end: 'Repeat', name: 'Look',
  keys: () => [0, 3, 18, 20, 33, 36, 50, 53, 58, 60, 72, 75, 86, 88],
  at(f) {
    const c = defaults();
    const P = [[0, 0, 'snap'], [3, 38], [18, 38, 'snap'], [20, 38], [33, 38, 'snap'], [36, -32], [50, -32, 'snap'], [53, -32], [58, -32, 'snap'], [60, 12], [72, 12, 'snap'], [75, -16], [86, -16, 'snap'], [88, 0]];
    const R = [[0, 0, 'snap'], [3, 0], [18, 0, 'snap'], [20, 28], [33, 28, 'snap'], [36, -8], [50, -8, 'snap'], [53, -30], [58, -30, 'snap'], [60, 0], [72, 0, 'snap'], [75, 18], [86, 18, 'snap'], [88, 0]];
    const Pi = [[0, 0, 'snap'], [3, 4], [18, 4, 'snap'], [20, 12], [33, 12, 'snap'], [36, -4], [58, -4, 'snap'], [60, 0], [72, 0, 'snap'], [75, -8], [86, -8, 'snap'], [88, 0]];
    c.headYaw = seq(P, f, 90); c.headRoll = seq(R, f, 90); c.headPitch = seq(Pi, f, 90);
    c.neckExt = seq([[0, 0], [3, 0.08], [36, 0.08], [60, 0], [88, 0]], f, 90);
    return c;
  } };

LIB.alert = { frames: 10, end: 'Hold', name: 'Alert',
  keys: () => [0, 3, 6, 9],
  at(f, ctx) {
    const c = defaults(); const t = EASE.out(clamp01(f / 6));
    c.bodyPitch = 12 * t; c.neckPitch = -14 * t; c.neckExt = (ctx.neckLen * 0.6 + 0.1) * t; c.headPitch = 4 * t;
    c.tailPitch = 14 * t; c.fluff = -0.06 * t; c.crest = 35 * t; c.lift = 0.06 * t;
    both(c, 'wingDroop', -3 * t);
    return c;
  } };

LIB.preen = { frames: 75, end: 'Repeat', name: 'Preen',
  keys: () => [0, 4, 8, 12, 16, 20, 24, 28, 30, 34, 38, 42, 46, 50, 52, 54, 55, 56, 57, 58, 59, 60, 62, 66, 70],
  at(f) {
    const c = defaults();
    const wing = seq([[0, 0], [8, 1], [28, 1], [34, 0], [74, 0]], f, 75);        // head at the left wing
    const brst = seq([[0, 0], [28, 0], [36, 1], [50, 1], [54, 0], [74, 0]], f, 75); // head at the breast
    const nib = Math.sin(2 * Math.PI * f / 4) > 0 ? 1 : 0;                          // nibbling
    c.headYaw = 125 * wing; c.headPitch = -45 * wing - 72 * brst + 6 * nib * (wing + brst); c.headRoll = -25 * wing;
    c.neckPitch = 12 * wing + 30 * brst; c.billOpen = 10 * nib * (wing + brst);
    c.wingSpreadL = 0.1 * wing; c.wingDroopL = -10 * wing;
    c.fluff = 0.12 * (wing + brst) + seq([[0, 0], [52, 0], [55, 0.4], [60, 0.05], [74, 0]], f, 75);
    c.roll = seq([[0, 0], [54, 0, 'lin'], [55, 9, 'lin'], [56, -9, 'lin'], [57, 9, 'lin'], [58, -8, 'lin'], [59, 6, 'lin'], [60, 0], [74, 0]], f, 75); // shake
    c.tailYaw = seq([[0, 0], [62, 0, 'lin'], [64, 12, 'lin'], [66, -12, 'lin'], [68, 8, 'lin'], [70, 0]], f, 75);
    c.tailFan = 0.3 * brst;
    return c;
  } };

LIB.sing = { frames: 45, end: 'Repeat', name: 'Sing',
  keys: () => [0, 3, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 41],
  at(f) {
    const c = defaults();
    const up = seq([[0, 0], [5, 1], [38, 1], [44, 0]], f, 45);
    c.headPitch = 26 * up; c.neckPitch = -10 * up; c.neckExt = 0.1 * up; c.tailPitch = -6 * up;
    const ph = (f - 6) / 6; // ~5 notes
    c.billOpen = f >= 6 && f < 38 ? (Math.sin(Math.PI * ph) ** 2) * 24 + 3 : 0;
    c.throat = f >= 6 && f < 38 ? 0.5 + 0.5 * Math.sin(Math.PI * ph * 2) : 0;
    c.fluff = 0.04 + 0.05 * c.throat;
    c.tailYaw = up * 3 * Math.sin(2 * Math.PI * f / 7);
    return c;
  } };

LIB.peck = { frames: 30, end: 'Repeat', name: 'Peck',
  keys: () => [0, 4, 7, 9, 10, 12, 14, 15, 17, 20, 24],
  at(f, ctx) {
    const c = defaults();
    const lean = seq([[0, 0], [7, 0.8, 'out'], [9, 1, 'lin'], [10, 1, 'lin'], [12, 0.85, 'lin'], [14, 1, 'lin'], [15, 1], [20, 0.25], [26, 0]], f, 30);
    c.bodyPitch = ctx.peck.bodyPitch * lean; c.neckPitch = ctx.peck.neckPitch * lean; c.headPitch = ctx.peck.headPitch * lean; c.neckExt = (ctx.peck.neckExt || 0) * lean;
    c.tailPitch = 16 * lean; c.headRoll = seq([[0, 0], [4, 10], [9, 0], [20, 0]], f, 30);
    c.billOpen = seq([[0, 0], [9, 0, 'lin'], [10, 8], [12, 0], [14, 0, 'lin'], [15, 8], [17, 0]], f, 30);
    return c;
  } };

LIB.hop = { frames: 15, end: 'Repeat', name: 'Hop',
  keys: () => [0, 2, 4, 6, 8, 10, 12, 13],
  at(f, ctx) {
    const c = defaults(); const L = ctx.legLen;
    c.crouch = seq([[0, 0.15], [2, 0.6], [4, 0.0], [10, 0.0], [12, 0.55], [14, 0.25]], f, 15);
    c.lift = seq([[0, 0], [2, 0, 'out'], [4, 0.45 * L], [7, 0.75 * L], [10, 0.35 * L, 'in'], [12, 0], [14, 0]], f, 15);
    both(c, 'legSwing', seq([[0, 0], [2, -8], [4, 38], [7, 10], [10, -22], [12, -6], [14, 0]], f, 15));
    both(c, 'toeCurl', seq([[0, 0], [4, 0.2], [7, 0.6], [10, 0], [14, 0]], f, 15));
    c.bodyPitch = seq([[0, 0], [2, -8], [4, 4], [8, 2], [12, -6], [14, 0]], f, 15);
    c.tailPitch = seq([[0, 0], [4, -8], [8, 10], [12, 14], [14, 2]], f, 15);
    both(c, 'wingDroop', seq([[0, 0], [4, -6], [8, -2], [12, 0]], f, 15));
    c.headPitch = seq([[0, 0], [4, -4], [10, 2], [14, 0]], f, 15);
    return c;
  } };

LIB.walk = { frames: 24, end: 'Repeat', name: 'Walk',
  keys: () => [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22],
  at(f, ctx) {
    const c = defaults(); const ph = 2 * Math.PI * f / 24;
    c.legSwingL = 24 * Math.sin(ph); c.legSwingR = -24 * Math.sin(ph);
    c.toeCurlL = Math.max(0, Math.cos(ph)) * 0.6; c.toeCurlR = Math.max(0, -Math.cos(ph)) * 0.6;
    c.lift = 0.05 * Math.abs(Math.cos(ph)) * ctx.legLen;
    c.crouch = 0.12 + 0.1 * Math.abs(Math.sin(ph));
    c.roll = (ctx.waddle || 3) * Math.sin(ph);                                      // ducks waddle (ctx.waddle ~10)
    // head bob: head holds still in the world while the body walks on, then thrusts forward
    const n = (ctx.neckLen * 0.9 + 0.12) * (ctx.headBob != null ? ctx.headBob : 1);
    c.neckExt = seq([[0, n], [10, -n * 0.6, 'snap'], [12, n], [22, -n * 0.6, 'snap']], f, 24);
    c.tailPitch = 4 * Math.sin(2 * ph);
    return c;
  } };

LIB.scratch = { frames: 24, end: 'Repeat', name: 'Scratch',
  keys: () => [0, 3, 5, 7, 9, 11, 13, 16, 19, 22],
  at(f, ctx) {
    const c = defaults(); const L = ctx.legLen;
    c.crouch = seq([[0, 0], [3, 0.6], [5, 0], [11, 0.0], [13, 0.45], [16, 0.2], [22, 0]], f, 24);
    c.lift = seq([[0, 0], [3, 0, 'out'], [5, 0.5 * L], [7, 0.7 * L], [9, 0.45 * L, 'in'], [11, 0], [24, 0]], f, 24);
    c.shiftX = seq([[0, 0], [3, 0], [5, -0.25 * L], [7, -0.35 * L], [9, -0.1 * L], [11, 0.05 * L], [16, 0]], f, 24);
    both(c, 'legSwing', seq([[0, 0], [3, -6], [5, -30], [7, -20], [9, 52, 'out'], [11, 40], [13, 4], [16, 0]], f, 24));
    both(c, 'toeCurl', seq([[0, 0], [5, 0.3], [9, 0.8], [11, 0.2], [13, 0]], f, 24));
    c.bodyPitch = seq([[0, 0], [3, -12], [7, 6], [9, -10], [13, -14], [19, -6], [22, 0]], f, 24);
    c.tailPitch = seq([[0, 0], [5, -6], [9, 18], [13, 10], [19, 0]], f, 24);
    c.tailFan = seq([[0, 0], [7, 0.4], [11, 0.2], [16, 0]], f, 24);
    both(c, 'wingSpread', seq([[0, 0], [5, 0.12], [9, 0.05], [13, 0]], f, 24));
    c.headPitch = seq([[0, 0], [9, 0], [13, -22], [19, -16], [22, 0]], f, 24);
    return c;
  } };

LIB.takeoff = { frames: 12, end: 'Hold', name: 'Takeoff',
  keys: () => [0, 2, 3, 5, 6, 8, 9, 11],
  at(f, ctx) {
    const c = defaults();
    const crouch = seq([[0, 0], [3, 0.75], [6, 0], [12, 0]], f);
    const go = seq([[0, 0], [3, 0, 'out'], [6, 0.6], [9, 1], [11, 1]], f);
    c.crouch = crouch; c.lift = seq([[0, 0], [3, 0], [6, 0.35 * ctx.legLen], [11, 0.9 * ctx.legLen]], f);
    c.bodyPitch = seq([[0, 0], [3, -14], [6, -ctx.posture * 0.4 + 20], [11, -ctx.posture + 18]], f);
    both(c, 'legSwing', seq([[0, 0], [3, -10], [6, 45], [9, 40], [11, 20]], f));
    both(c, 'legTuck', seq([[0, 0], [6, 0], [9, 0.6], [11, 1]], f));
    both(c, 'toeCurl', seq([[0, 0], [6, 0.3], [11, 1]], f));
    both(c, 'wingSpread', seq([[0, 0], [2, 0.25], [5, 0.85], [8, 1], [11, 1]], f));
    both(c, 'wingElev', seq([[0, 0], [2, 10], [5, 45], [8, 72], [11, 70]], f));
    both(c, 'handFold', seq([[0, 0], [5, 0.5], [8, 0.25], [11, 0]], f));
    both(c, 'wingSweep', seq([[0, 0], [5, 18], [11, 0]], f));
    c.tailFan = 0.6 * go; c.tailPitch = seq([[0, 0], [3, -10], [6, 8], [11, 0]], f);
    c.headPitch = seq([[0, 0], [3, 6], [6, -6], [11, 0]], f);
    return c;
  } };

LIB.flap = { frames: 30, end: 'Repeat', name: 'Flap',
  keys: () => range(0, 30, 2).concat([1, 15, 17]).sort((a, b) => a - b),
  at(f, ctx) {
    const c = flightBody(defaults(), ctx, 4);
    wingbeat(c, f / 30, ctx.wingbeat || {});
    c.tailFan = 0.35; c.tailPitch = 2 * Math.sin(2 * Math.PI * f / 30);
    c.headPitch = -1.5 * Math.sin(2 * Math.PI * f / 30);
    return c;
  } };

LIB.glide = { frames: 6, end: 'Hold', name: 'Glide',
  keys: () => [0, 5],
  at(f, ctx) {
    const c = flightBody(defaults(), ctx, 2);
    // wings straight out sideways, nearly flat (side-on they read edge-on); hand in line with the arm
    both(c, 'wingSpread', 1); both(c, 'wingElev', ctx.dihedral != null ? ctx.dihedral : 4); both(c, 'wingSweep', 4);
    both(c, 'handBend', ctx.glideHandBend != null ? ctx.glideHandBend : 0); both(c, 'wingTwist', 2); c.tailFan = 0.7; c.tailPitch = -8;
    return c;
  } };

LIB.bound = { frames: 6, end: 'Hold', name: 'Bound',
  keys: () => [0, 5],
  at(f, ctx) { const c = flightBody(defaults(), ctx, 2); c.fluff = -0.05; c.tailFan = 0; c.neckExt = -0.05; return c; } };

LIB.land = { frames: 10, end: 'Hold', name: 'Land',
  keys: () => [0, 2, 4, 6, 8, 9],
  at(f, ctx) {
    const c = defaults(); const t = seq([[0, 0], [6, 1, 'out'], [9, 1]], f);
    flightBody(c, ctx, 2 + 36 * t);
    both(c, 'legTuck', 1 - seq([[0, 0], [5, 1], [9, 1]], f)); both(c, 'toeCurl', 1 - seq([[0, 0], [5, 1]], f));
    both(c, 'legSwing', -40 * seq([[0, 0], [5, 1], [9, 0.8]], f));
    both(c, 'wingSpread', 1);
    both(c, 'wingElev', seq([[0, 8], [5, 40], [7, 30], [9, 52]], f));
    both(c, 'wingSweep', -24 * t); both(c, 'wingTwist', 24 * t); both(c, 'handBend', 12 * t); both(c, 'handFold', 0.15 * t);
    c.tailFan = 0.35 + 0.65 * t; c.tailPitch = -22 * t; c.headPitch = 4 * t;
    return c;
  } };

LIB.sleep = { frames: 20, end: 'Hold', name: 'Sleep',
  keys: () => [0, 4, 8, 12, 19],
  at(f) {
    const c = defaults(); const t = seq([[0, 0], [12, 1], [19, 1]], f);
    c.crouch = 0.9 * t; c.fluff = 0.32 * t; c.headYaw = 160 * t; c.headPitch = -28 * t; c.headRoll = 10 * t;
    c.neckPitch = 22 * t; c.neckExt = -0.1 * t; c.tailPitch = -6 * t; both(c, 'wingDroop', 4 * t);
    return c;
  } };

LIB.die = { frames: 10, end: 'Hold', stopped: 'PlayTillEnd', name: 'Die',
  keys: () => [0, 3, 6, 9],
  ground: true, // export lifts/lowers root so the lowest point touches y = 0.02 at each key
  at(f) {
    const c = defaults(); const t = seq([[0, 0], [7, 1, 'in'], [9, 1]], f);
    c.roll = 90 * t; c.bodyPitch = -6 * t; c.neckPitch = 25 * t; c.headPitch = -30 * t; c.headYaw = 10 * t; c.billOpen = 12 * t;
    c.wingSpreadR = 0.55 * t; c.wingElevR = -35 * t; c.handFoldR = 0.3 * t; c.wingDroopL = -6 * t;
    both(c, 'legSwing', -35 * t); both(c, 'toeCurl', 1 * t); c.tailFan = 0.3 * t; c.tailPitch = 6 * t; c.fluff = 0.08 * t;
    return c;
  } };


// ---------------- archetype extras (MODEL_SPEC "Archetype extras"); rigs list the ones they use in ANIMATIONS ----
LIB.soar = { frames: 6, end: 'Hold', name: 'Soar',
  keys: () => [0, 5],
  at(f, ctx) {
    const c = flightBody(defaults(), ctx, 1);
    both(c, 'wingSpread', 1); both(c, 'wingElev', ctx.soarDihedral != null ? ctx.soarDihedral : (ctx.dihedral != null ? ctx.dihedral : 4) + 3);
    both(c, 'wingSweep', 2); both(c, 'handBend', ctx.soarHandBend != null ? ctx.soarHandBend : 4); both(c, 'wingTwist', 1);
    c.tailFan = 1; c.tailPitch = -10; c.headPitch = -6;                                                // tail fully fanned, looking down
    return c;
  } };

// raptor pounce: wings thrown up and back, talons swung far forward, tail fanned down (loop: glide -> strike -> glide)
LIB.strike = { frames: 20, end: 'Repeat', name: 'Strike',
  keys: () => [0, 4, 8, 12, 16],
  at(f, ctx) {
    const t = seq([[0, 0], [8, 1, 'out'], [12, 1], [19, 0]], f);
    const c = flightBody(defaults(), ctx, 2 + 40 * t);
    both(c, 'wingSpread', 1); both(c, 'wingElev', 8 + 62 * t); both(c, 'wingSweep', 30 * t); both(c, 'handFold', 0.2 * t);
    both(c, 'legTuck', 1 - t); both(c, 'legSwing', -70 * t); both(c, 'toeCurl', 1 - 1.3 * t);
    c.tailFan = 0.4 + 0.6 * t; c.tailPitch = -20 * t; c.headPitch = -30 * t; c.neckExt = 0.08 * t;
    return c;
  } };

// hummingbird hover: ONE 30-frame cycle = 4 wingbeats (the game plays hover at FlapHz / 4). Body ~40 deg nose-up,
// wings sweep forward/back nearly horizontally with the twist flipping each half stroke (figure-eight), tail fanned.
LIB.hover = { frames: 30, end: 'Repeat', name: 'Hover',
  keys: () => [0, 2, 4, 6, 8, 9, 11, 13, 15, 17, 19, 21, 23, 24, 26, 28],
  at(f, ctx) {
    const c = flightBody(defaults(), ctx, 40);
    const ph = 2 * Math.PI * ((f / 7.5) % 1);                                      // 7.5 frames per wingbeat
    both(c, 'wingSpread', 1); both(c, 'handFold', 0);
    both(c, 'wingSweep', -55 * Math.cos(ph));                                       // forward (-) / back (+) stroke
    both(c, 'wingElev', 8 + 14 * Math.sin(2 * ph));                                 // figure-eight
    both(c, 'wingTwist', 50 * Math.sin(ph));                                        // flip on the backstroke
    c.tailFan = 0.8; c.tailPitch = -14 + 4 * Math.sin(2 * Math.PI * f / 30); c.headPitch = -34; c.lift = 0.06 * Math.sin(2 * ph);
    return c;
  } };

// woodpecker: the bird is vertical on a trunk face (code places it); root rotated -90 about Z, belly toward the trunk
function clingPose(ctx) {
  const c = defaults();
  c.rootPitch = -88; c.bodyPitch = -ctx.posture + 6;                               // body leans out a little at the top
  c.tailPitch = -26; c.tailFan = 0.2;                                               // stiff tail braced on the bark
  both(c, 'legSwing', -60); both(c, 'toeCurl', 0.8); both(c, 'legSpread', 6);
  c.headPitch = -40; c.neckPitch = 0;
  return c;
}
LIB.cling = { frames: 40, end: 'Hold', name: 'Cling',
  keys: () => [0, 39],
  at(f, ctx) { return clingPose(ctx); } };
LIB.drum = { frames: 30, end: 'Repeat', name: 'Drum',
  keys: () => [0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 20, 29],
  at(f, ctx) {
    const c = clingPose(ctx);
    const hit = f >= 2 && f <= 14 ? Math.abs(Math.sin(Math.PI * (f - 2) / 2)) : 0;  // ~6 strikes in 0.4 s, then a pause
    c.headPitch = -40 - 28 * hit; c.neckPitch = 10 * hit; c.neckExt = 0.06 * hit; c.tailPitch = -26 - 2 * hit;
    return c;
  } };

// duck on water: waterline at the body's lower third (ctx.swimLift lowers the root), feet paddling inside the body
function swimPose(ctx, f, period) {
  const c = defaults(); const ph = 2 * Math.PI * f / period;
  c.lift = ctx.swimLift + 0.04 * Math.sin(ph);
  both(c, 'legTuck', 0.55); c.legSwingL = 25 * Math.sin(ph); c.legSwingR = -25 * Math.sin(ph); both(c, 'toeCurl', 0.2);
  c.tailPitch = 6; c.headYaw = 0;
  return c;
}
LIB.swim = { frames: 40, end: 'Repeat', name: 'Swim',
  keys: () => range(0, 40, 5),
  at(f, ctx) { const c = swimPose(ctx, f, 40); c.headYaw = 10 * Math.sin(2 * Math.PI * f / 40); c.roll = 1.5 * Math.sin(2 * Math.PI * f / 20); return c; } };
LIB.dabble = { frames: 40, end: 'Repeat', name: 'Dabble',
  keys: () => [0, 6, 10, 16, 22, 28, 32, 36],
  at(f, ctx) {
    const c = swimPose(ctx, f, 40); const t = seq([[0, 0], [6, 1], [32, 1], [38, 0]], f, 40);
    c.bodyPitch = -12 * t; c.neckPitch = 55 * t; c.headPitch = -30 * t; c.neckExt = 0.25 * t * ctx.neckLen;
    c.headYaw = t * 8 * Math.sin(2 * Math.PI * f / 8); c.tailPitch = 6 + 10 * t;
    return c;
  } };
LIB.upend = { frames: 12, end: 'Hold', name: 'Upend',
  keys: () => [0, 4, 8, 11],
  at(f, ctx) {
    const c = swimPose(ctx, 0, 40); const t = seq([[0, 0], [8, 1, 'io'], [11, 1]], f);
    c.bodyPitch = -80 * t; c.neckPitch = 25 * t; c.headPitch = -40 * t; c.tailPitch = 6 + 24 * t; c.lift = ctx.swimLift + 0.25 * t * ctx.legLen;
    both(c, 'legTuck', 0.55 * (1 - t)); both(c, 'legSwing', 40 * t);
    return c;
  } };

// heron: slow deliberate step with the neck extended forward (neckS -1), and the spear-lunge strike
LIB.stalk = { frames: 60, end: 'Repeat', name: 'Stalk',
  keys: () => range(0, 60, 5),
  at(f, ctx) {
    const c = defaults(); const ph = 2 * Math.PI * f / 60;
    c.legSwingL = 18 * Math.sin(ph); c.legSwingR = -18 * Math.sin(ph);
    c.toeCurlL = Math.max(0, Math.cos(ph)) * 0.4; c.toeCurlR = Math.max(0, -Math.cos(ph)) * 0.4;
    c.neckS = -0.7; c.neckPitch = 8; c.headPitch = -14; c.bodyPitch = -6; c.crouch = 0.15;
    return c;
  } };

const COMMON = ['idle', 'look', 'alert', 'preen', 'sing', 'peck', 'hop', 'walk', 'takeoff', 'flap', 'glide', 'bound', 'land', 'sleep', 'die'];

// ---------------- export ----------------
const r = (v, d) => { const k = Math.pow(10, d); const x = Math.round(v * k) / k; return Object.is(x, -0) ? 0 : x; };

// model: { rest: {el: pose}, rig, ctx, ground(poses)->{minY, rootM} }
function exportAnimation(code, def, model) {
  const ctx = model.ctx;
  const frames = Array.from(new Set(def.keys(ctx).map(Math.round))).filter(f => f >= 0 && f < def.frames).sort((a, b) => a - b);
  if (def.end === 'Hold' && frames[frames.length - 1] !== def.frames - 1) frames.push(def.frames - 1);
  const samples = frames.map(f => {
    const abs = model.applyControls(def.at(f, ctx));
    const rel = model.relative(abs);
    if (def.ground) model.groundRoot(rel);
    return { f, rel };
  });
  // which elements / groups move at all
  const used = {};
  for (const s of samples) for (const [name, p] of Object.entries(s.rel)) {
    const u = used[name] || (used[name] = { o: false, r: false, s: false });
    if (Math.abs(p.ox) > 1e-3 || Math.abs(p.oy) > 1e-3 || Math.abs(p.oz) > 1e-3) u.o = true;
    if (Math.abs(p.rx) > 1e-2 || Math.abs(p.ry) > 1e-2 || Math.abs(p.rz) > 1e-2) u.r = true;
    if (Math.abs(p.sx - 1) > 1e-3 || Math.abs(p.sy - 1) > 1e-3 || Math.abs(p.sz - 1) > 1e-3) u.s = true;
  }
  const names = model.elementOrder.filter(n => used[n] && (used[n].o || used[n].r || used[n].s));
  const keyframes = samples.map(s => {
    const elements = {};
    for (const n of names) {
      const p = s.rel[n], u = used[n], e = {};
      if (u.o) { e.offsetX = r(p.ox, 3); e.offsetY = r(p.oy, 3); e.offsetZ = r(p.oz, 3); }
      if (u.r) { e.rotationX = r(p.rx, 2); e.rotationY = r(p.ry, 2); e.rotationZ = r(p.rz, 2); }
      if (u.s) { e.stretchX = r(p.sx, 3); e.stretchY = r(p.sy, 3); e.stretchZ = r(p.sz, 3); }
      elements[n] = e;
    }
    return { frame: s.f, elements };
  });
  return { name: def.name || code, code, quantityframes: def.frames, onActivityStopped: def.stopped || 'EaseOut', onAnimationEnd: def.end, keyframes };
}

module.exports = { LIB, COMMON, defaults, both, seq, EASE, range, breaks, wingbeat, flightBody, exportAnimation, SIDED };
