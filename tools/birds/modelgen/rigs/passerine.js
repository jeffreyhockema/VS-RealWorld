// PASSERINE rig: songbird body plan (robin, thrushes, sparrows, juncos, towhees, chickadees, kinglets, blackbirds).
// Other rigs copy this file's structure: build() lays out boxes from the species proportions, applyControls() maps the
// shared animation controls (anim.js) onto bones, classify() names the plumage region of every texel, mask() cuts
// feather tips with alpha.
//
// Bones (MODEL_SPEC names):
//   root (invisible, pivot at the hip) -> body -> breast (fluff), neck -> head -> bill, billLower, [crest]
//                                          body -> tail -> tailFanL, tailFanR (outer feathers, fan out about Y)
//                                          body -> wingL -> wingLOuter, wingR -> wingROuter
//   root -> legL -> footL, legR -> footR
// Wing kinematics: the folded inner wing (wingL, "arm") hangs on the body side, hinged along its top edge; spreading
// rotates it about X by 90 deg (outer face becomes the upper surface). The hand (wingLOuter) lies inside the arm,
// pivoting at the wrist (arm's lower-front corner); spreading rotates it -90 deg about its plate normal (Z) so the
// primaries point outward with the leading edge at the wrist. Both are proper rotations, so the folded side view and
// the spread top view are both painted correctly.
'use strict';
const V = require('../../lib/vsshape');
const { Builder } = require('../builder');
const A = require('../anim');
const X = require('./parts');   // extra boxes from the species data (proportions.parts)

const REQUIRED = ['root', 'body', 'neck', 'head', 'bill', 'billLower', 'tail', 'wingL', 'wingLOuter', 'wingR', 'wingROuter', 'legL', 'footL', 'legR', 'footR'];
const ANIMATIONS = A.COMMON.concat(['scratch']);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

function build(sp, rig) {
  const P = sp.prop, M = sp.M, T = sp.texel || {};
  const g = {};
  g.Lb = P.body * M; g.D = P.bodyDepth * g.Lb; g.W = P.bodyWidth * g.D;
  g.headL = P.head * M; g.headH = g.headL * P.headHeight; g.headW = g.headL * P.headWidth;
  g.billL = P.bill * M; g.billD = g.billL * P.billDepth; g.billW = g.billD * P.billWidth;
  g.neckL = P.neck * M; g.tailL = P.tail * M; g.tailW = P.tailWidth * g.W; g.tailT = P.tailThickness;
  // legs: vanilla birds have chunky legs (tree sparrow 0.6 voxel on 7.3): at least legMin x length
  g.legL = P.leg * M; g.legT = Math.max(P.legThickness * clamp(M / 8, 1, 2), (P.legMin != null ? P.legMin : 0.04) * M); g.footH = Math.max(0.12, g.legT * 0.55);
  // keep side faces of different parts from being coplanar (z-fighting): nudge widths equal to the body's/breast's
  const avoid = (v, others) => { for (const o of others) if (Math.abs(v - o) < 0.03) v = o + 0.06; return v; };
  g.headW = avoid(g.headW, [g.W, g.W * 0.9]); g.tailW = avoid(g.tailW, [g.W, g.W * 0.9, g.headW]);
  const hipY = g.footH + g.legL + 0.3 * g.D;
  g.hip = [8, hipY, 8];
  const bx0 = 8 - (P.hipX != null ? P.hipX : 0.45) * g.Lb, bx1 = bx0 + g.Lb, by0 = hipY - 0.3 * g.D, by1 = by0 + g.D;
  Object.assign(g, { bx0, bx1, by0, by1 });

  // texel density (px per voxel) per part: enough pixels for field marks, chunky like vanilla otherwise
  // (vanilla birds use 2 px per voxel; small heads get up to 4 so the face marks still read)
  const dHead = T.head || clamp(5 / g.headH, 2, 4);
  const dBody = T.body || clamp(4 / g.D, 2, 3);
  const dWing = T.wing || clamp(4 / (g.D * 0.8), 2, 3);
  const dTail = T.tail || clamp(Math.max(3 / g.tailW, 6 / g.tailL), 2, 3);
  const dLeg = T.leg || 2;

  const b = new Builder();
  b.add('root', null, [7.5, hipY - 0.5, 7.5], [8.5, hipY + 0.5, 8.5], g.hip, { hidden: true });
  // P.taper (upright raptors/owls/vultures): the body box stops short of the rump and a narrower, shallower
  // 'lowerBody' carries on to the tail, so the bird narrows from the chest into the tail instead of being one slab
  const bodyX1 = P.taper ? bx1 - P.taper * g.Lb : bx1;
  b.add('body', 'root', [bx0, by0, 8 - g.W / 2], [bodyX1, by1, 8 + g.W / 2], g.hip, { density: dBody });
  if (P.taper) {
    let lw = g.W * (P.taperWidth || 0.84); if (Math.abs(lw - g.W * 0.9) < 0.05) lw -= 0.08; if (Math.abs(lw - (g.W * 0.8 - 0.02)) < 0.05) lw += 0.08;
    b.add('lowerBody', 'body', [bodyX1 - 0.15, by0 + (P.taperDepth != null ? P.taperDepth : 0.24) * g.D, 8 - lw / 2], [bx1, by1 - 0.05, 8 + lw / 2], [bodyX1, by0 + 0.6 * g.D, 8],
      { role: 'lowerBody', density: dBody, faces: ['north', 'south', 'up', 'down', 'east'] });
  }
  // breast: rounder, deeper front-lower bulge (narrower than the body so the folded wing clears it)
  const bb = P.breastBulge, bw = g.W * 0.9;
  b.add('breast', 'body', [bx0 + 0.04 * g.Lb, by0 - 0.16 * g.D * bb, 8 - bw / 2], [bx0 + 0.74 * g.Lb, by0 + 0.72 * g.D, 8 + bw / 2],
    [bx0 + 0.4 * g.Lb, by0 + 0.5 * g.D, 8], { density: dBody });
  // undertail coverts: tapers the belly into the tail from below
  // (its top meets the underside of the outer tail plates so there is no notch at the tail base)
  const vw = Math.min(g.W * 0.6, g.W * P.tailWidth - 0.08);
  const ventTop = by0 + (P.tailY != null ? P.tailY : 0.76) * g.D - g.tailT - 0.13;
  b.add('vent', 'body', [bx1 - 0.2 * g.Lb, by0 + 0.2 * g.D, 8 - vw / 2], [bx1 + 0.16 * g.tailL, Math.max(by0 + 0.4 * g.D, ventTop), 8 + vw / 2],
    [bx1, by0 + 0.4 * g.D, 8], { density: dBody, faces: ['north', 'south', 'down', 'east'] });

  // Head placement (no visible neck): the head is placed in the WORLD rest frame relative to the body's front-top
  // corner C so the crown flows into the back: its rear overlaps the body by headOverlap x headL and its top sits
  // crownRise x headH above C. The neck element is an invisible frame pivoting at J that is LEVEL at rest (its
  // rotation cancels the posture), so head yaw is a true horizontal turn and neck-subtree assembly coordinates are
  // world offsets from J. 'throat' (child of neck, rest rotation -posture, i.e. body-aligned) fills the chin-breast gap.
  const pr = P.posture;
  const toWorld = q => { const v = V.apply(V.rotZ(-pr), [q[0] - g.hip[0], q[1] - g.hip[1], 0]); return [g.hip[0] + v[0], g.hip[1] + v[1]]; };
  const toBody = q => { const v = V.apply(V.rotZ(pr), [q[0] - g.hip[0], q[1] - g.hip[1], 0]); return [g.hip[0] + v[0], g.hip[1] + v[1]]; };
  const J = [bx0 + 0.2 * g.Lb, by1 - 0.3 * g.D, 8], Jw = toWorld(J), Cw = toWorld([bx0, by1]);
  const ov = P.headOverlap != null ? P.headOverlap : 0.12, cr = P.crownRise != null ? P.crownRise : 0.22;
  let hx1w = Cw[0] + ov * g.headL, hy1wOverride = null;
  if (P.headOnTop) {          // upright birds (owls): head centred on the top end of the body, sunk in by headSink
    const top = toWorld([bx0, by0 + 0.5 * g.D]);
    hx1w = top[0] + 0.5 * g.headL + (P.headShift || 0) * g.headL;
    hy1wOverride = top[1] - (P.headSink != null ? P.headSink : 0.15) * g.headH + g.headH;
  }
  if (P.faceFlush != null) {   // upright birds (owls): the face sits flush with the most forward point of the breast
    const xs = [[bx0, by0 - 0.16 * g.D * bb], [bx0, by1], [bx0 + 0.74 * g.Lb, by0 - 0.16 * g.D * bb]].map(q => toWorld(q)[0]);
    hx1w = Math.min(...xs) - P.faceFlush * g.headL + g.headL;
  }
  const hy1w = hy1wOverride != null ? hy1wOverride : Cw[1] + cr * g.headH;
  const asm = (x, y) => [J[0] + x - Jw[0], J[1] + y - Jw[1]];            // world (level) -> neck-subtree assembly
  let [hx0, hy0] = asm(hx1w - g.headL, hy1w - g.headH), hx1 = hx0 + g.headL, hy1 = hy0 + g.headH;
  let hp = [hx0 + 0.74 * g.headL, hy0 + 0.3 * g.headH, 8];              // head pivot (rear-bottom of the head)
  g.J = J; g.alpha = Math.atan2(hy0 + 0.5 * g.headH - J[1], J[0] - (hx0 + 0.5 * g.headL));
  b.add('neck', 'body', [J[0] - 0.2, J[1] - 0.2, 7.8], [J[0] + 0.2, J[1] + 0.2, 8.2], J, { hidden: true });
  const chinB = toBody([hx1w - g.headL + 0.2 * g.headL, hy1w - g.headH]);
  const nw = Math.min(g.headW * 0.84, g.W * 0.82);
  let headParent = 'neck';
  g.neckSegs = [];
  if (!P.neckSegments && P.throat === false) {
    // no chin filler (owls: the facial disc sits flush on the breast)
  } else if (!P.neckSegments) {
    const tx0n = Math.min(chinB[0] + 0.15 * g.headL, bx0 + 0.02), ty1n = Math.max(chinB[1] + 0.35 * g.headH, by1 - 0.3 * g.D);
    b.add('throat', 'neck', [tx0n, by1 - 0.62 * g.D, 8 - nw / 2], [bx0 + 0.32 * g.Lb, Math.min(ty1n, by1 + 0.6 * g.headH), 8 + nw / 2], J,
      { density: dBody, faces: ['north', 'south', 'west', 'down'] });
  } else {
    // Visible neck (duck, vulture, heron): 1-3 column segments from J, each a box along its own -X, rest angles
    // P.neckAngles (deg above the forward horizontal, world), lengths P.neckLengths (shares of the neck length).
    // Every segment's rest rotation is relative to its parent; the head is re-levelled at the end of the chain.
    const n = P.neckSegments, angs = P.neckAngles || [70, 40], lens = P.neckLengths || [1, 0.6];
    const th = P.neckVox || Math.min(P.neckThickness ? P.neckThickness * g.headH : g.headH * 0.62, g.D * 0.6);
    let piv = [J[0], J[1]], prevA = 0, parent = 'neck', base = 0.35 * g.D;      // first segment starts inside the body
    for (let i = 0; i < n; i++) {
      const name = i === 0 ? 'neckLow' : i < n - 1 ? 'neckMid' : 'neckUp', len = lens[i] * g.neckL + (i === 0 ? base : 0) + (i === n - 1 ? 0.25 * g.headH : 0);
      let w = i === 0 ? nw : Math.min(nw, g.headW * 0.8), t = i === 0 ? th : th * 0.86;
      if (P.neckW) w = P.neckW[i] * g.headW;                                   // opt-in: a neck that narrows to the head (shares of the head's width / height)
      if (P.neckT) t = P.neckT[i] * g.headH;
      b.add(name, parent, [piv[0] - len, piv[1] - t / 2, 8 - w / 2], [piv[0] + (i === 0 ? base * 0.3 : t * 0.4), piv[1] + t / 2, 8 + w / 2], [piv[0], piv[1], 8],
        { role: 'neckSeg', density: dBody, faces: ['north', 'south', 'up', 'down', 'west'] });
      g.neckSegs.push({ name, rest: angs[i], rel: angs[i] - prevA, len });
      prevA = angs[i]; parent = name; piv = [piv[0] - len + (i === n - 1 ? 0.25 * g.headH : 0), piv[1]];
    }
    headParent = parent; g.alpha = prevA * Math.PI / 180;
    // head (level box in the last segment's unrotated frame), pivot at the neck end
    const hx0c = piv[0] - (P.headFront != null ? P.headFront : 0.6) * g.headL, hy0c = piv[1] - 0.45 * g.headH;
    g.headTotal = prevA;
    hx0 = hx0c; hy0 = hy0c; hx1 = hx0 + g.headL; hy1 = hy0 + g.headH; hp = [piv[0], piv[1], 8];
  }
  g.throatRot = -P.posture;
  b.add('head', headParent, [hx0, hy0, 8 - g.headW / 2], [hx1, hy1, 8 + g.headW / 2], hp, { density: dHead });
  g.head = { x0: hx0, x1: hx1, y0: hy0, y1: hy1 };
  const gy = hy0 + (P.gapeY != null ? P.gapeY : 0.38) * g.headH;
  const bu = g.billD * P.billUpperShare, bl = g.billD - bu;
  b.add('bill', 'head', [hx0 - g.billL, gy, 8 - g.billW / 2], [hx0 + 0.08, gy + bu, 8 + g.billW / 2], [hx0 + 0.04, gy, 8],
    { density: dHead, faces: ['north', 'south', 'up', 'down', 'west'] });
  b.add('billLower', 'head', [hx0 - g.billL * P.billLowerRatio, gy - bl, 8 - g.billW * 0.44], [hx0 + 0.08, gy - 0.001, 8 + g.billW * 0.44], [hx0 + 0.04, gy, 8],
    { density: dHead, faces: ['north', 'south', 'up', 'down', 'west'] });
  g.gy = gy; g.hx0 = hx0; g.hy1 = hy1; g.bu = bu;
  if (P.crest) {
    // stepped crest: n plates, each further back and higher than the last (a swept-back staircase rising ~45 deg)
    const c = P.crest, n = c.steps || 1, stepH = (c.height * g.headH) / n, len = (c.length || 0.35) * g.headL;
    let parent = 'head';
    for (let i = 0; i < n; i++) {
      const name = i ? 'crest' + (i + 1) : 'crest', x0 = hx0 + (0.3 + (c.back != null ? c.back : 0.2) * i) * g.headL, y0 = hy1 - 0.06 + i * stepH;
      const w = g.headW * Math.max(0.12, (c.width || 0.3) - 0.05 * i);
      b.add(name, parent, [x0, y0, 8 - w / 2], [x0 + len, y0 + stepH + 0.08, 8 + w / 2], [x0 + len, y0, 8], { role: 'crest', density: dHead });
      parent = name;
    }
  }

  const round = P.round !== false;
  // eyes (vanilla style): a thin box through the head, just proud of both cheeks, so the eye stays a crisp 1-2 px
  // whatever the head's texel density; owls (eyesFront) get two plates on the facial disc instead.
  {
    const e = Math.max(0.16, (P.eyeSize || 0.13) * g.headL), px = P.eyePx || (e >= 0.45 ? 2 : 1);
    const ex = hx0 + P.eyeX * g.headL, ey = hy0 + P.eyeY * g.headH;
    if (P.eyesFront) {
      for (const s of ['L', 'R']) {
        const zc = 8 + (s === 'L' ? 1 : -1) * (P.eyeSep || 0.5) * g.headW / 2;
        b.add('eye' + s, 'head', [hx0 - 0.04, ey - e / 2, zc - e / 2], [hx0 + 0.06, ey + e / 2, zc + e / 2], [hx0, ey, zc], { role: 'eye', side: s, density: px / e, faces: ['west'] });
      }
    } else b.add('eyes', 'head', [ex - e / 2, ey - e / 2, 8 - g.headW / 2 - 0.03], [ex + e / 2, ey + e / 2, 8 + g.headW / 2 + 0.03], [ex, ey, 8], { role: 'eye', density: px / e, faces: ['north', 'south'] });
    g.eye = { e, px };
  }
  // crown cap: a narrower, shorter box on the head top rounds the skull
  if (round && P.crownCap !== false) {
    const cw = g.headW * 0.76, ch = 0.13 * g.headH;
    b.add('crownCap', 'head', [hx0 + 0.14 * g.headL, hy1 - 0.03, 8 - cw / 2], [hx1 - 0.1 * g.headL, hy1 + ch, 8 + cw / 2], [hx0 + 0.5 * g.headL, hy1, 8],
      { role: 'crownCap', density: dHead, faces: ['north', 'south', 'up', 'west', 'east'] });
  }
  // nape: a block on the diagonal from the back of the head to the shoulders (vanilla sparrow's 45 deg neck), so the
  // head grows out of the body instead of sitting on its corner. Child of the level neck frame; rest angle in g.napeRot.
  if (round && !P.neckSegments && P.throat !== false && P.nape !== false) {
    const a = [hx1 - 0.22 * g.headL, hy0 + 0.42 * g.headH];
    const bw = toWorld([bx0 + 0.34 * g.Lb, by1 - 0.12 * g.D]), bp = asm(bw[0], bw[1]);
    const dx = bp[0] - a[0], dy = bp[1] - a[1], len = Math.hypot(dx, dy) + 0.3 * g.headH, th = 0.5 * g.headH;
    const mx = (a[0] + bp[0]) / 2, my = (a[1] + bp[1]) / 2;
    let nwN = g.headW * 0.9; if (Math.abs(nwN - nw) < 0.05) nwN = nw + 0.08; if (Math.abs(nwN - g.headW) < 0.05) nwN = g.headW - 0.06;
    b.add('nape', 'neck', [mx - len / 2, my - th / 2, 8 - nwN / 2], [mx + len / 2, my + th / 2, 8 + nwN / 2], [mx, my, 8],
      { role: 'napeBlock', density: dHead });
    g.napeRot = Math.atan2(dy, dx) * 180 / Math.PI;
  }
  // back: a narrower cap along the top of the body rounds the back between the folded wings
  if (round) {
    const cw = g.W * 0.8 - 0.02;
    b.add('back', 'body', [bx0 + 0.12 * g.Lb, by1 - 0.1, 8 - cw / 2], [bx1 - (P.backEnd != null ? P.backEnd : 0.14) * g.Lb, by1 + (P.backHeight || 0.1) * g.D, 8 + cw / 2], [bx0 + 0.5 * g.Lb, by1, 8],
      { role: 'back', density: dBody, faces: ['north', 'south', 'up', 'west', 'east'] });
  }

  // tail: central rectrices + two outer-feather plates underneath that fan out
  const tyT = by0 + (P.tailY != null ? P.tailY : 0.76) * g.D, tx0 = bx1 - 0.3 * g.Lb, tEnd = bx1 + g.tailL;
  b.add('tail', 'body', [tx0, tyT - g.tailT, 8 - g.tailW / 2], [tEnd, tyT, 8 + g.tailW / 2], [bx1 - 0.1 * g.Lb, tyT - g.tailT / 2, 8],
    { density: dTail, faces: ['north', 'south', 'up', 'down'] });
  const fanLen = { square: 1, rounded: 0.93, graduated: 0.84, wedge: 0.78, notched: 1.05, forked: 1.12, fan: 0.96 }[P.tailShape] || 1;
  const fW = g.tailW * 0.5 - 0.015, fT = 0.12, fy1 = tyT - g.tailT - 0.002, fEnd = bx1 + g.tailL * fanLen;
  g.tail = { tx0, tEnd, fEnd, fW, tyT };
  for (const s of ['L', 'R']) {
    const z = s === 'L' ? [8 + g.tailW / 2 - fW, 8 + g.tailW / 2 - 0.012] : [8 - g.tailW / 2 + 0.012, 8 - g.tailW / 2 + fW];
    b.add('tailFan' + s, 'tail', [tx0 + 0.05, fy1 - fT, z[0]], [fEnd, fy1, z[1]], [bx1 - 0.05 * g.Lb, fy1 - fT / 2, 8 + (s === 'L' ? 1 : -1) * 0.1 * g.tailW],
      { role: 'tailFan', side: s, density: dTail, faces: ['north', 'south', 'up', 'down'] });
  }

  if (round) {
    const cw = Math.max(0.3, Math.min(g.tailW * 0.86, g.W * 0.7)) - 0.01, x1 = bx1 + 0.28 * g.tailL, h = Math.max(0.2, 0.14 * g.D);
    b.add('tailBase', 'tail', [bx1 - 0.22 * g.Lb, tyT - 0.04, 8 - cw / 2], [x1, tyT + h, 8 + cw / 2], [x1, tyT, 8],
      { role: 'tailBase', density: dTail, faces: ['north', 'south', 'up', 'east'] });
  }

  // wings
  // Folded: the arm covers the upper side of the body from the shoulder to the rump; the hand (primaries) lies
  // inside it and projects past it over the tail. Spread: stretch restores the real span and chord (VS stretch).
  const semi = sp.span / 2 - g.W / 2;
  const armFront = bx0 + (P.wingFront != null ? P.wingFront : 0.2) * g.Lb;
  const tipX = bx1 + P.wingReach * g.tailL;
  const handL = Math.min(sp.wingChord || 0.55 * M, tipX - armFront);
  const armChord = (bx1 - armFront) * 0.97;
  const armSpan = clamp(semi - handL, 0.35 * g.D, (P.wingFoldDepth || 0.62) * g.D);
  const handH = Math.min(armSpan * 0.94, armChord * 0.8);
  const hingeY = by1 + 0.03, wristY = hingeY - armSpan;
  const hT = 0.12, aT = 0.14, gap = 0.02;
  // spread inner-wing chord (real birds: about 0.3-0.45 of the semispan; the folded arm is longer than that on
  // long-bodied birds, so the spread arm may shrink along its chord as well as grow)
  const chord = (P.wingChordRatio || 0.4) * semi;
  const armSx = clamp(chord / armChord, 0.4, 1.6);
  g.wing = { semi, armFront, handL, armChord, armSpan, handH, hingeY, armSx,
    spanFix: clamp(semi / (armSpan + handL), 1, P.maxSpanFix || 1.7), chordFix: clamp((P.handChord || 0.95) * armChord / handH, 0.4, 2.4) };
  // hand toe-in so the folded wingtips sit alongside the tail
  g.wing.toeIn = clamp(Math.atan2(g.W / 2 + gap + hT - (g.tailW / 2 + 0.05), Math.max(0.5, handL - armChord * 0.5)) * 180 / Math.PI, 0, 12);
  for (const s of ['L', 'R']) {
    const sg = s === 'L' ? 1 : -1;
    const hz = [8 + sg * (g.W / 2 + gap), 8 + sg * (g.W / 2 + gap + hT)];
    const az = [8 + sg * (g.W / 2 + 2 * gap + hT), 8 + sg * (g.W / 2 + 2 * gap + hT + aT)];
    b.add('wing' + s, 'body', [armFront, wristY, az[0]], [armFront + armChord, hingeY, az[1]], [armFront + 0.15 * armChord, hingeY, az[0]],
      { role: 'arm', side: s, density: dWing });
    b.add('wing' + s + 'Outer', 'wing' + s, [armFront, wristY + 0.005, hz[0]], [armFront + handL, wristY + 0.005 + handH, hz[1]], [armFront, wristY + 0.005, (hz[0] + hz[1]) / 2],
      { role: 'hand', side: s, density: dWing, faces: ['north', 'south', 'up', 'down', 'west'] });
    if (round) {
      // feather plates on the outside of the folded arm: coverts (upper front) over tertials (rear)
      // (without `platesOut` the right wing's plates sit on the INSIDE of its arm, as in every bird before 2026-12-21)
      const o = az[sg > 0 || P.platesOut ? 1 : 0], zz = (a0, a1) => sg > 0 ? [o + a0, o + a1] : [o - a1, o - a0];
      const cz = zz(-0.02, 0.1), tz = zz(-0.01, 0.05);
      b.add('wing' + s + 'Cov', 'wing' + s, [armFront - 0.03, wristY + 0.4 * armSpan, cz[0]], [armFront + 0.64 * armChord, hingeY + 0.03, cz[1]],
        [armFront, hingeY, (cz[0] + cz[1]) / 2], { role: 'covertsPlate', side: s, density: dWing });
      b.add('wing' + s + 'Tert', 'wing' + s, [armFront + 0.56 * armChord, wristY + 0.08 * armSpan, tz[0]], [armFront + armChord + 0.06, hingeY - 0.06 * armSpan, tz[1]],
        [armFront + armChord, hingeY, (tz[0] + tz[1]) / 2], { role: 'tertialPlate', side: s, density: dWing });
    }
  }

  // legs and feet
  const legZ = (P.legZ || 0.24) * g.W, footW = g.legT * (P.footWidth || 1.45), toeF = P.toes * g.legL + 0.1, toeB = (P.toeBack != null ? P.toeBack : 0.42) * g.legL;
  for (const s of ['L', 'R']) {
    const z = 8 + (s === 'L' ? 1 : -1) * legZ;
    b.add('leg' + s, 'root', [8 - g.legT / 2, g.footH, z - g.legT / 2], [8 + g.legT / 2, hipY, z + g.legT / 2], [8, hipY, z],
      { role: 'leg', side: s, density: dLeg, faces: ['north', 'south', 'west', 'east', 'down'] });
    if (!round) {
      b.add('foot' + s, 'leg' + s, [8 - toeF, 0, z - footW / 2], [8 + toeB, g.footH, z + footW / 2], [8, g.footH, z], { role: 'foot', side: s, density: dLeg });
      continue;
    }
    // vanilla-style foot: middle toe (the 'foot' bone) with inner/outer toes splayed about Y and a hind toe
    const sgz = s === 'L' ? 1 : -1;
    // foot width: keep its side faces off the vent's / breast's side planes
    let tw = Math.max(0.16, g.legT * 0.62) + 0.007;
    // (also the toes' side planes, which sit 0.01-0.02 inside the foot's)
    for (let it = 0; it < 6; it++) {
      let hit = false;
      for (const half of [vw / 2, bw / 2, g.W / 2]) for (const o of [0, 0.01, 0.015, 0.02]) for (const sg2 of [1, -1])
        if (Math.abs(legZ + sg2 * (tw / 2 - o) - half) < 0.03) hit = true;
      if (!hit) break; tw += 0.07;
    }
    const ty = sgz * 0.006;  // left and right inner toes must not share a plane when the feet are close
    b.add('foot' + s, 'leg' + s, [8 - toeF, 0, z - tw / 2], [8 + g.legT / 2, g.footH, z + tw / 2], [8, g.footH, z], { role: 'foot', side: s, density: dLeg });
    b.add('toeIn' + s, 'foot' + s, [8 - toeF * 0.82, 0.004, z - tw / 2 + 0.01], [8, g.footH - 0.012 + ty, z + tw / 2 - 0.01], [8, g.footH / 2, z], { role: 'toe', side: s, density: dLeg, faces: ['north', 'south', 'up', 'west'] });
    b.add('toeOut' + s, 'foot' + s, [8 - toeF * 0.82, 0.008, z - tw / 2 + 0.02], [8, g.footH - 0.03, z + tw / 2 - 0.02], [8, g.footH / 2, z], { role: 'toe', side: s, density: dLeg, faces: ['north', 'south', 'up', 'west'] });
    b.add('toeBack' + s, 'foot' + s, [8, 0.002, z - tw / 2 + 0.015], [8 + toeB, g.footH - 0.045, z + tw / 2 - 0.015], [8, g.footH / 2, z], { role: 'toe', side: s, density: dLeg, faces: ['north', 'south', 'up', 'east'] });
    g.toeSplay = sgz;
    // thigh: feathered upper leg at the hip (mostly inside the belly; raptors show it as 'pants')
    let thW = g.legT * (P.thighWidth || 2.2); const thH = (P.thigh || 0.32) * g.legL + 0.25 * g.D;
    for (const half of [vw / 2, bw / 2, g.W / 2]) if (Math.abs(legZ + thW * 0.4 - half) < 0.03) thW -= 0.12;
    const tq = sgz * 0.008;  // left/right thighs never share a plane
    b.add('thigh' + s, 'leg' + s, [8 - thW / 2 + tq, hipY - thH + 0.15 * g.D + tq, z - thW * 0.4], [8 + thW / 2 + tq, hipY + 0.15 * g.D + tq, z + thW * 0.4], [8, hipY, z],
      { role: 'thigh', side: s, density: dBody, faces: ['north', 'south', 'west', 'east', 'down'] });
  }
  g.legLen = hipY - g.footH;
  if (rig && rig.extraBuild) rig.extraBuild(b, g, sp, { dHead, dBody, dWing, dTail, dLeg });
  X.build(b, g, sp, { dHead, dBody, dWing, dTail, dLeg });
  return { b, g };
}

// ---- controls -> absolute element poses ----
function applyControls(model, c) {
  const { g, sp } = model, P = sp.prop, w = g.wing;
  const out = {};
  const pose = (name, o) => { out[name] = Object.assign({ rx: 0, ry: 0, rz: 0, ox: 0, oy: 0, oz: 0, sx: 1, sy: 1, sz: 1 }, o); };
  // crouch: lower the hip, tilt the tarsi forward, slide the body back so the feet stay planted
  const drop = clamp(c.crouch, 0, 1) * 0.5 * g.legLen;
  const th = Math.acos(clamp(1 - drop / g.legLen, -1, 1)) * 180 / Math.PI;
  const slide = g.legLen * Math.sin(th * Math.PI / 180);
  pose('root', { rx: c.roll, ry: c.yaw, rz: c.rootPitch || 0, ox: c.shiftX + slide, oy: c.lift - drop });
  pose('body', { rz: -P.posture - c.bodyPitch });
  const fl = 1 + c.fluff, th2 = c.throat || 0;
  pose('breast', { sx: fl, sy: 1 + c.fluff * 1.25 + 0.05 * th2, sz: fl + 0.04 * th2 });
  pose('neck', { rz: P.posture + c.neckPitch, ox: -Math.cos(g.alpha) * c.neckExt, oy: Math.sin(g.alpha) * c.neckExt });
  let headBase = 0;
  if (g.neckSegs.length) {
    // neckS: 0 = rest, +1 = retracted (P.neckRetract angles), -1 = extended (P.neckExtend angles)
    const ns = clamp(c.neckS || 0, -1, 1), tgt = ns > 0 ? P.neckRetract : P.neckExtend;
    let prev = 0;
    g.neckSegs.forEach((sg, i) => {
      const a = sg.rest + (tgt ? (tgt[i] - sg.rest) * Math.abs(ns) : 0);
      pose(sg.name, { rz: -(a - prev) }); prev = a;
    });
    headBase = prev;
  } else if (model.b.get('throat')) pose('throat', { rz: g.throatRot });
  if (g.napeRot != null) pose('nape', { rz: g.napeRot });
  pose('head', { rx: c.headRoll, ry: c.headYaw, rz: headBase - P.headPitch - c.headPitch + c.bodyPitch - c.neckPitch });
  pose('bill', { rz: P.billCurve });
  pose('billLower', { rz: (P.billLowerCurve != null ? P.billLowerCurve : P.billCurve) + c.billOpen });   // billLowerCurve: a wedge-shaped bill (puffin)
  if (P.crest) pose('crest', { rz: -(P.crest.angle || 0) - c.crest });
  // fanned tail (flight): the outer feathers spread about Y and roll a little (cupped fan, reads side-on too) and the
  // whole tail widens and thickens a little
  const fan01 = clamp(c.tailFan, 0, 1);
  const cock = P.tailCock ? P.tailCock * clamp(Math.max(c.wingSpreadL, c.wingSpreadR), 0, 1) : 0;   // a cocked tail (ruddy duck) levels out in flight
  pose('tail', { rz: model.tailAngle + c.tailPitch - cock, ry: c.tailYaw, sz: 1 + 0.35 * fan01, sy: 1 + 0.6 * fan01 });
  if (model.b.get('tailBase')) pose('tailBase', { rz: -(P.tailBaseTilt != null ? P.tailBaseTilt : 10) });
  const fan = clamp(c.tailFan, 0, 1) * (P.tailFanAngle || 30);
  const cup = fan01 * (P.tailCup != null ? P.tailCup : 12);
  pose('tailFanL', { ry: -fan, rx: cup, sz: 1 + 0.4 * fan01 }); pose('tailFanR', { ry: fan, rx: -cup, sz: 1 + 0.4 * fan01 });
  for (const s of ['L', 'R']) {
    const sg = s === 'L' ? 1 : -1, spread = clamp(c['wingSpread' + s], 0, 1);
    const fold = clamp(c['handFold' + s], 0, 1), ext = spread * (1 - fold);
    const splay = (P.wingSplay != null ? P.wingSplay : 5) * (1 - spread);
    pose('wing' + s, { rx: -sg * (90 * spread + c['wingElev' + s] + splay), ry: sg * c['wingTwist' + s], rz: c['wingSweep' + s] + c['wingDroop' + s],
      sx: 1 + (w.armSx - 1) * spread, sy: 1 + (w.spanFix - 1) * spread });
    pose('wing' + s + 'Outer', { rx: sg * c['handBend' + s], ry: sg * (w.toeIn * (1 - spread) + c['handTwist' + s]), rz: -90 * ext,
      sy: 1 + (w.chordFix - 1) * ext });
    const tuck = clamp(c['legTuck' + s], 0, 1);
    const legRz = -th + c['legSwing' + s] + tuck * 92 + (P.stance || 0) * (s === 'L' ? 1 : -1) * (1 - tuck);
    pose('leg' + s, { rz: legRz, sy: 1 - (P.legTuckShrink != null ? P.legTuckShrink : 0.45) * tuck });
    pose('foot' + s, { rz: th - (P.stance || 0) * (s === 'L' ? 1 : -1) * (1 - tuck) - c['legSwing' + s] - tuck * (20 - (P.footTrail || 0)) + c['toeCurl' + s] * 55 });   // footTrail: feet of long legs trail straight back in flight
    if (model.b.get('toeIn' + s)) {
      const spl = (P.toeSplay != null ? P.toeSplay : 26) * (1 - 0.9 * tuck), curl = c['toeCurl' + s] * 30;
      pose('toeIn' + s, { ry: -sg * spl, rz: curl }); pose('toeOut' + s, { ry: sg * spl, rz: curl }); pose('toeBack' + s, { rz: -curl });
    }
  }
  if (model.rig.extraPose) model.rig.extraPose(model, c, pose, out);
  X.pose(model, c, pose);
  return out;
}

// ---- texel classification ----
// t: { role, side, face, f:[fx,fy,fz] fractions inside the box, el } -> { region, ...tags }
function classify(model, t) {
  const part = X.classify(model, t); if (part) return part;
  if (model.rig.classifyHook) { const r = model.rig.classifyHook(model, t); if (r) return r; }
  const { sp } = model, P = sp.prop, [fx, fy, fz] = t.f, face = t.face;
  const lat = Math.abs(fz - 0.5) * 2; // 0 centre .. 1 side
  const side = face === 'north' || face === 'south';
  switch (t.role) {
    case 'head': {
      if (face === 'up') return { region: fx > 0.84 ? 'nape' : 'crown' };
      if (face === 'down') return { region: 'throat' };
      if (face === 'west') return { region: fy > 0.66 ? 'crown' : fy > P.throatLine + 0.08 ? 'lores' : 'throat' };
      if (face === 'east') return { region: fy > 0.4 ? 'nape' : 'throat' };
      const g = model.g, hl = g.headL, hh = g.headH;
      const ex = P.eyeX, ey = P.eyeY, er = P.eyeSize * hl / 2; // eye radius in voxels
      const dx = (fx - ex) * hl, dy = (fy - ey) * hh, dist = Math.hypot(dx, dy) / er;
      const ang = Math.atan2(dy, dx);
      const tags = { eyeDist: dist, eyeAng: ang, eyeDy: dy / er, eyeDx: dx / er, hx: fx, hy: fy }; // hx / hy: place in the head side (hx 0 bill .. 1 nape, hy 0 chin .. 1 crown), for overrides
      const ryUp = ey + (er * 1.0) / hh, crown = ey + (er * (P.crownLine ? 1 + P.crownLine : 2.1)) / hh;
      if (fy > crown) return Object.assign({ region: fx > 0.88 ? 'nape' : 'crown' }, tags);
      if (fy > ryUp && fx > ex - 0.18) return Object.assign({ region: 'supercilium' }, tags);
      if (Math.abs(dy) < er * 0.95) return Object.assign({ region: fx < ex ? 'lores' : 'eyeline' }, tags);
      if (fy < P.throatLine + 0.06 * (1 - fx)) return Object.assign({ region: 'throat' }, tags);
      if (fy > ey) return Object.assign({ region: fx < ex ? 'lores' : 'crown' }, tags);
      return Object.assign({ region: fx > 0.9 ? 'nape' : (fx < ex - 0.1 ? 'malar' : 'face') }, tags);
    }
    case 'neckSeg': // visible neck column: +Y side = hind neck
      if (face === 'up') return { region: 'nape', along: fx };
      if (face === 'down' || face === 'west') return { region: 'throat', along: fx };
      return { region: fy > 0.5 ? 'nape' : 'throat', along: fx };
    case 'throat': // body-aligned plate under the chin: front = throat, lower part = breast
      if (face === 'west') return { region: fy > 0.45 ? 'throat' : 'breast' };
      if (face === 'down') return { region: 'breast' };
      return { region: fx > 0.6 && fy > 0.7 ? 'nape' : fy > 0.5 ? 'throat' : 'breast' };
    case 'vent':
      return { region: face === 'down' || fy < 0.5 ? 'vent' : 'rump' };
    case 'bill': return { region: 'bill', along: 1 - fx };
    case 'billHook': return { region: 'bill', along: 1 };
    case 'billLower': return { region: 'billLower', along: 1 - fx };
    case 'crest': return { region: 'crest' };
    case 'body':
      if (face === 'up') return { region: fx < 0.62 ? 'mantle' : 'rump' };
      if (face === 'down') return { region: fx < 0.28 ? 'breast' : fx > 0.8 ? 'vent' : lat > 0.72 ? 'flanks' : 'belly' };
      if (face === 'west') return { region: fy > 0.8 ? 'mantle' : 'breast' };
      if (face === 'east') return { region: fy > 0.62 ? 'rump' : 'vent' };
      if (fy > 0.7) return { region: fx > 0.75 ? 'rump' : 'scapulars' };
      if (fx < 0.3) return { region: 'breast' };
      if (fx > 0.86 && fy < 0.36) return { region: 'vent' };
      return { region: fy < 0.2 ? 'belly' : 'flanks' };
    case 'lowerBody':
      if (face === 'up') return { region: fx < 0.4 ? 'scapulars' : 'rump' };
      if (face === 'down') return { region: fx > 0.55 ? 'vent' : 'belly' };
      if (face === 'east') return { region: fy > 0.6 ? 'rump' : 'vent' };
      if (fy > 0.72) return { region: 'rump' };
      if (fx > 0.7 && fy < 0.4) return { region: 'vent' };
      return { region: fy < 0.25 ? 'belly' : 'flanks' };
    case 'breast':
      if (face === 'down') return { region: fx < 0.45 ? 'breast' : lat > 0.75 ? 'flanks' : 'belly' };
      if (face === 'east') return { region: 'belly' };
      if (face === 'west' || face === 'up') return { region: 'breast' };
      return { region: fx < 0.45 ? 'breast' : fy < 0.25 ? 'belly' : 'flanks' };
    case 'tail': {
      const tg = { along: fx, lateral: lat };
      return Object.assign({ region: face === 'down' ? 'tailUnder' : 'tail' }, tg);
    }
    case 'tailFan': {
      // outerness: 1 at the bird's outer edge of this plate
      const outer = t.side === 'L' ? fz : 1 - fz;
      const tg = { along: fx, outer };
      if (face === 'down') return Object.assign({ region: outer > 0.45 ? 'tailOuterUnder' : 'tailUnder' }, tg);
      if (face === 'north' || face === 'south') return Object.assign({ region: 'tailOuter' }, tg);
      return Object.assign({ region: outer > 0.5 ? 'tailOuter' : 'tail' }, tg);
    }
    case 'arm': {
      const outerFace = t.side === 'L' ? 'south' : 'north', innerFace = t.side === 'L' ? 'north' : 'south';
      const tg = { along: fx, height: fy };
      if (face === innerFace) return Object.assign({ region: 'underwing' }, tg);
      if (face === 'up') return Object.assign({ region: 'scapulars' }, tg);
      if (face === 'down') return Object.assign({ region: 'secondaries' }, tg);
      if (face === 'west') return Object.assign({ region: 'coverts' }, tg);
      if (face === 'east') return Object.assign({ region: 'tertials' }, tg);
      if (face === outerFace) {
        if (fy > 0.86) return Object.assign({ region: 'scapulars' }, tg);
        if (fx > 0.7) return Object.assign({ region: 'tertials' }, tg);
        if (fy > 0.5) return Object.assign({ region: 'coverts', wingCoverts: true }, tg);
        return Object.assign({ region: 'secondaries' }, tg);
      }
      return { region: 'coverts' };
    }
    case 'hand': {
      const outerFace = t.side === 'L' ? 'south' : 'north', innerFace = t.side === 'L' ? 'north' : 'south';
      const tg = { along: fx, height: fy };
      if (face === innerFace) return Object.assign({ region: 'underPrimaries' }, tg);
      if (face === outerFace && fx < 0.12) return Object.assign({ region: 'primaryCoverts' }, tg);
      return Object.assign({ region: 'primaries' }, tg);
    }
    case 'leg': return { region: 'legs' };
    case 'foot': case 'toe': return { region: 'feet' };
    case 'eye': return { region: 'eye' };
    case 'thigh': return { region: 'thigh' };
    case 'crownCap': return { region: face === 'east' || fx > 0.86 ? 'nape' : 'crown' };
    case 'napeBlock':
      if (face === 'up' || face === 'east') return { region: 'nape' };
      if (face === 'down' || face === 'west') return { region: 'throat' };
      return { region: fy > 0.45 ? 'nape' : 'throat' };
    case 'back':
      if (face === 'west') return { region: 'mantle' };
      if (face === 'east') return { region: 'rump' };
      return { region: fx < 0.55 ? 'mantle' : fx < 0.82 ? (face === 'up' ? 'mantle' : 'scapulars') : 'rump' };
    case 'tailBase': return { region: 'rump', along: fx };
    case 'covertsPlate': case 'tertialPlate': {
      // feather plates on the folded arm: tags in the arm's own fractions so wing bars line up across plates
      const el = model.b.get(t.el), arm = model.b.get('wing' + t.side);
      const ah = arm.to[1] - arm.from[1], ax = arm.to[0] - arm.from[0];
      const tg = { along: (el.from[0] + fx * (el.to[0] - el.from[0]) - arm.from[0]) / ax, height: (el.from[1] + fy * (el.to[1] - el.from[1]) - arm.from[1]) / ah,
        hScale: (el.to[1] - el.from[1]) / ah, plate: true };
      const outerFace = t.side === 'L' ? 'south' : 'north', innerFace = t.side === 'L' ? 'north' : 'south';
      if (face === innerFace) return Object.assign({ region: 'underwing' }, tg);
      if (t.role === 'tertialPlate') return Object.assign({ region: 'tertials' }, tg);
      if (face === 'up' || (face === outerFace && tg.height > 0.88)) return Object.assign({ region: 'scapulars' }, tg);
      return Object.assign({ region: 'coverts', wingCoverts: true }, tg);
    }
  }
  return { region: 'body' };
}

// alpha mask: false = transparent texel (pointed folded wingtip, tail tip shape)
function mask(model, t) {
  if (model.g.parts && !X.mask(model, t)) return false;
  const [fx, fy, fz] = t.f, P = model.sp.prop;
  if (t.role === 'hand') {
    // rounded passerine wingtip: the trailing edge (top when folded) curves down, the leading edge curves up a little
    const s = P.wingTipStart != null ? P.wingTipStart : 0.62; if (fx < s) return true;
    const t = (fx - s) / (1 - s), pointed = P.wingPointed || 0;          // 0 = rounded (songbirds) .. 1 = pointed (swift)
    if (!(fy <= 1 - (0.55 + 0.3 * pointed) * t * t && fy >= (0.28 - 0.25 * pointed) * Math.pow(t, 3))) return false;
    if (P.wingFingers && fx > 1 - (P.fingerLength || 0.2)) {                // slotted primaries (raptors, vultures, crows)
      if (P.fingerGap) return (fy * P.wingFingers) % 1 < 1 - P.fingerGap;      // broad fingers with narrow slots (condor)
      const nf = P.wingFingers, k = Math.floor(fy * (2 * nf - 1)); return k % 2 === 0;
    }
    return true;
  }
  if (t.role === 'tail' || t.role === 'tailFan') {
    const shape = P.tailShape;
    const lat = t.role === 'tail' ? Math.abs(fz - 0.5) * 2 : (t.side === 'L' ? fz : 1 - fz);
    const tipFrac = 0.035 / Math.max(0.3, model.g.tailL) * 8; // ~ a third of a voxel
    if (shape === 'rounded' || shape === 'graduated' || shape === 'wedge') {
      // side faces show the silhouette of the longest (central) feathers, so they are barely cut
      const sideFace = t.face === 'north' || t.face === 'south';
      const k = sideFace ? (t.role === 'tail' ? 0 : P.tailFanTrim ? 1 : 0.2) : t.role === 'tail' ? lat : lat * 0.8 + 0.2;
      return fx < 1 - tipFrac * 1.5 * k * k;
    }
    if (shape === 'notched' || shape === 'forked') {
      if (t.role === 'tail') return fx < 1 - tipFrac * 1.4 * (1 - lat);
    }
  }
  return true;
}

// Ventral / dorsal landmark polylines (rest world positions) for u / d coordinates used by plumage overrides.
function landmarks(model, W) {
  const g = model.g, pt = (name, local) => V.apply(W[name], local);
  const hs = [g.head.x1 - g.head.x0, g.head.y1 - g.head.y0];
  const body = model.b.get('body'), bs = [body.to[0] - body.from[0], body.to[1] - body.from[1]];
  const breast = model.b.get('breast'), br = [breast.to[0] - breast.from[0], breast.to[1] - breast.from[1]];
  const ventral = [
    pt('head', [0.1 * hs[0], 0, model.g.headW / 2]),     // chin
    pt('head', [0.75 * hs[0], 0, model.g.headW / 2]),    // throat
    pt('body', [0, 0.7 * bs[1], g.W / 2]),               // upper breast
    pt('breast', [0.08 * br[0], 0.2 * br[1], g.W / 2]),  // lower breast (front of the breast bulge)
    pt('breast', [0.6 * br[0], 0, g.W / 2]),             // belly
    pt('body', [0.85 * bs[0], 0, g.W / 2]),              // vent
    pt('body', [bs[0], 0.4 * bs[1], g.W / 2]),           // undertail
  ];
  const dorsal = [
    pt('head', [0, hs[1], model.g.headW / 2]), pt('head', [hs[0], hs[1], model.g.headW / 2]),
    pt('body', [0.15 * bs[0], bs[1], g.W / 2]), pt('body', [0.65 * bs[0], bs[1], g.W / 2]), pt('body', [bs[0], bs[1], g.W / 2]),
  ];
  // flatten z (use the side profile)
  // u / d are landmark-indexed so data ranges mean the same thing on every species:
  // u: chin 0, throat 0.15, upper breast 0.3, lower breast 0.5, belly 0.7, vent 0.9, undertail 1
  // d: forehead 0, nape 0.2, upper mantle 0.4, lower back 0.75, rump 1
  return { ventral: ventral.map(p => [p[0], p[1]]), dorsal: dorsal.map(p => [p[0], p[1]]),
    ventralU: [0, 0.15, 0.3, 0.5, 0.7, 0.9, 1], dorsalU: [0, 0.2, 0.4, 0.75, 1],
    center: (c => [c[0], c[1]])(pt('body', [0.5 * bs[0], 0.5 * bs[1], g.W / 2])),
    // collar coordinate: distance behind the body's front-top corner along a plane tilted `tilt` deg from vertical,
    // in body lengths (0 = the corner; head points are negative). Bands in it wrap around the bird like a collar.
    collar: (wp, tilt) => { const o = V.apply(W.body, [0, 0, 0]); const q = V.invRotDir(W.body, [wp[0] - o[0], wp[1] - o[1], wp[2] - o[2]]);
      return (q[0] + (bs[1] - q[1]) * Math.tan((tilt != null ? tilt : 40) * Math.PI / 180)) / bs[0]; } };
}

// Context numbers for the animation library (solved per species)
function animContext(model) {
  const { g, sp } = model, P = sp.prop;
  const ctx = { posture: P.posture, legLen: g.legL, neckLen: g.neckL, dihedral: P.dihedral != null ? P.dihedral : 4, glideHandBend: P.glideHandBend,
    flightNeck: Math.max(0, P.posture + P.neckAngle - 22), wingbeat: P.wingbeat || {} };
  // peck: solve the body lean so the bill tip touches the ground (y ~ 0.1)
  const tip = c => { const Wm = model.fk(model.relative(applyControls(model, c))); const bill = model.b.get('bill'); return V.apply(Wm.bill, [0, 0, (bill.to[2] - bill.from[2]) / 2]); };
  const peck = { neckPitch: 30, headPitch: -62, bodyPitch: 0, neckExt: 0 };
  const yAt = (bp, ne) => { const c = A.defaults(); c.bodyPitch = bp; c.neckPitch = peck.neckPitch; c.headPitch = peck.headPitch; c.neckExt = ne; return tip(c)[1]; };
  let bp = 0;
  const maxLean = P.peckLean || (P.posture + 50);
  for (; bp >= -maxLean; bp -= 1) if (yAt(bp, 0) <= 0.12) break;
  peck.bodyPitch = Math.max(bp, -maxLean);
  if (yAt(peck.bodyPitch, 0) > 0.12) for (let ne = 0; ne <= 0.35 * g.headH; ne += 0.02) { peck.neckExt = ne; if (yAt(peck.bodyPitch, ne) <= 0.12) break; }
  ctx.peck = peck;
  Object.assign(ctx, { waddle: P.waddle, headBob: P.headBob, soarDihedral: P.soarDihedral, soarHandBend: P.soarHandBend });
  // swim: lower the root so the waterline (y = 0) sits at the lower third of the body
  const Wr = model.fk({}); let bot = Infinity;
  for (const n of ['body', 'breast']) { const e = model.b.get(n); if (!e) continue; const sz = [0, 1, 2].map(i => e.to[i] - e.from[i]);
    for (let i = 0; i < 8; i++) bot = Math.min(bot, V.apply(Wr[n], [i & 1 ? sz[0] : 0, i & 2 ? sz[1] : 0, i & 4 ? sz[2] : 0])[1]); }
  ctx.swimLift = -(bot + g.D * (P.waterline != null ? P.waterline : 0.36));
  if (model.rig.extraContext) model.rig.extraContext(model, ctx);
  return ctx;
}

// rest-pose adjustments that need forward kinematics (tail clears the ground)
function finalize(model) {
  const P = model.sp.prop;
  model.tailAngle = P.tailAngle;
  for (let i = 0; i < 60; i++) {
    const Wm = model.fk(model.relative(applyControls(model, A.defaults())));
    const tl = model.b.get('tail'), s = [tl.to[0] - tl.from[0], tl.to[1] - tl.from[1], tl.to[2] - tl.from[2]];
    const y = Math.min(V.apply(Wm.tail, [s[0], 0, 0])[1], V.apply(Wm.tail, [s[0], 0, s[2]])[1]);
    if (y >= (P.tailClearance != null ? P.tailClearance : 0.25)) break;
    model.tailAngle += 1;
  }
}

module.exports = { name: 'passerine', REQUIRED, ANIMATIONS, build, applyControls, classify, mask, landmarks, animContext, finalize };
