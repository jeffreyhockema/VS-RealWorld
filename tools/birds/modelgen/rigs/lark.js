// LARK rig: the passerine body plan plus the horned lark's two small black feather horns (P.earTufts, as the owls').
'use strict';
const base = require('./passerine'), X = require('./extras');
module.exports = Object.assign({}, base, {
  name: 'lark',
  extraBuild(b, g, sp, d) { X.earTufts(b, g, sp, d); },
  extraPose(model, c, pose, out) {                                         // horns lean slightly outward
    if (out.earTuftL) { out.earTuftL.rx = 14; out.earTuftR.rx = -14; }
  },
});
