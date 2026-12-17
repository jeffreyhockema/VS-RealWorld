// SHOREBIRD rig: plovers, sandpipers and kin (killdeer, black oystercatcher; later sanderling, western sandpiper, avocet,
// stilt, godwit, curlew). Plump body held fairly level, a round head on a short neck, a straight bill whose length, depth
// and curve are set per species (plover stubby, oystercatcher heavy and long, sandpiper medium, godwit/curlew very long,
// avocet upcurved via negative billCurve), long thin legs (set by `leg`), long pointed wings crossing past the short tail.
// Runs in short bursts (walk, fast) and stops to peck or probe (peck). No swim. Flight is fast and direct, in tight flocks.
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'shorebird',
  ANIMATIONS: A.COMMON.slice(),
  DEFAULTS: { bill: 0.08, billDepth: 0.4, billWidth: 0.72, billCurve: 0, billUpperShare: 0.56, billLowerRatio: 0.85, head: 0.17, headHeight: 0.88, headWidth: 0.82, neck: 0.05,
    body: 0.43, tail: 0.27, bodyDepth: 0.5, bodyWidth: 0.86, breastBulge: 1.0, posture: 8, neckAngle: 40, headPitch: 0,
    leg: 0.26, legThickness: 0.16, legMin: 0.02, legZ: 0.3, thighWidth: 1.6, thigh: 0.2, toes: 0.4, stance: 4,
    tailShape: 'rounded', tailWidth: 0.6, tailAngle: -2, wingReach: 0.8, wingPointed: 0.85, wingChordRatio: 0.3, handChord: 0.9, wingFoldDepth: 0.62,
    headOverlap: 0.2, crownRise: 0.2, dihedral: 4, headBob: 0.8, eyeX: 0.5, eyeY: 0.6, eyeSize: 0.2, crownLine: 0.45 },
});
