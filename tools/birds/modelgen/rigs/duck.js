// DUCK rig: long low barrel body, head on a visible upright neck, flat broad bill, short legs set far back, webbed
// feet. Extras: swim (floating, waterline at the lower third), dabble (head under), upend (tail up, hold); walk waddles.
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'duck',
  ANIMATIONS: A.COMMON.concat(['swim', 'dabble', 'upend']),
  DEFAULTS: { bill: 0.11, billDepth: 0.32, billWidth: 1.45, billCurve: -4, billUpperShare: 0.55, billLowerRatio: 0.92, gapeY: 0.3,
    head: 0.13, headHeight: 0.85, headWidth: 0.82, neck: 0.15, body: 0.5, tail: 0.1, bodyDepth: 0.4, bodyWidth: 0.92, breastBulge: 0.6,
    posture: 4, headPitch: 0, hipX: 0.6, leg: 0.085, legThickness: 0.3, toes: 0.6,
    neckSegments: 1, neckAngles: [78], neckLengths: [1], neckThickness: 0.95, waterline: 0.4, neckExtend: [30], headFront: 0.6,
    tailShape: 'wedge', tailAngle: 12, tailWidth: 0.7, wingReach: 0, wingPointed: 0.6, handChord: 0.85, wingFoldDepth: 0.55, wingChordRatio: 0.3,
    waddle: 9, headBob: 0.15, footWidth: 3.2, legZ: 0.3, eyeX: 0.5, eyeY: 0.66 },
  // boat-shaped body: a rounded chest step in front, the stern tapering up into the tail, the drake's black tail curl
  extraBuild(b, g, sp, d) {
    const { bx0, bx1, by0, by1, D, W, Lb } = g;
    if (sp.prop.chest !== false) b.add('chest', 'body', [bx0 - 0.09 * Lb, by0 + 0.12 * D, 8 - W * 0.4], [bx0 + 0.05, by1 - 0.14 * D, 8 + W * 0.4], [bx0, by0 + 0.5 * D, 8],
      { role: 'breast', density: d.dBody, faces: ['north', 'south', 'west', 'up', 'down'] });
    b.add('stern', 'body', [bx1 - 0.05, by0 + 0.38 * D, 8 - W * 0.36], [bx1 + 0.1 * Lb, by1 - 0.04 * D, 8 + W * 0.36], [bx1, by0 + 0.6 * D, 8],
      { role: 'vent', density: d.dBody, faces: ['north', 'south', 'east', 'up', 'down'] });
    if (sp.prop.tailCurl) {
      const x = bx1 + 0.02 * Lb, y = by1 - 0.05;
      b.add('tailCurl', 'body', [x, y, 7.88], [x + 0.28, y + 0.42, 8.12], [x, y, 8], { role: 'tailCurl', density: d.dTail, faces: ['north', 'south', 'west', 'east', 'up'] });
    }
  },
  classifyHook(model, t) { return t.role === 'tailCurl' ? { region: 'rump' } : null; },
  extraContext(model, ctx) { ctx.flightNeck = 0; ctx.flightNeckS = -1; },
});
