// One command to rebuild every sound: node tools/birds/build-sounds.js [--fetch] [--spectrograms]
//   --fetch  also (re)download the source recordings from Wikimedia Commons and iNaturalist (slow, rate limited; run once)
//   gen.js (wing sounds, synthesized) -> process.js (voice clips, voices.json, realworldassets/CREDITS-BIRD-SOUNDS.md) -> datagen/gen-species.js
const { execFileSync } = require('child_process');
const path = require('path');
const run = (f, ...a) => execFileSync('node', [path.join(__dirname, f), ...a], { stdio: 'inherit' });
const spec = process.argv.includes('--spectrograms') ? ['--spectrograms'] : [];
if (process.argv.includes('--fetch')) run('soundsrc/fetch.js');
run('soundgen/gen.js', ...spec);
run('soundsrc/process.js', ...spec);
run('datagen/gen-species.js');
