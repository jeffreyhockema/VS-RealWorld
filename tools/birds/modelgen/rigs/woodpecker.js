// WOODPECKER rig: flickers and woodpeckers. Chisel bill, stiff wedge tail used as a prop; cling (vertical on a trunk
// face, root rotated -90 deg about Z) and drum (hammering while clinging) from the shared library.
'use strict';
const base = require('./passerine'), A = require('../anim');
module.exports = Object.assign({}, base, {
  name: 'woodpecker',
  ANIMATIONS: A.COMMON.concat(['cling', 'drum']),
  DEFAULTS: { bill: 0.11, billDepth: 0.42, billWidth: 0.8, billCurve: 3, head: 0.15, body: 0.42, tail: 0.3, bodyDepth: 0.56,
    posture: 26, leg: 0.1, legThickness: 0.26, tailShape: 'wedge', tailAngle: -6, wingReach: 0.35 },
});
