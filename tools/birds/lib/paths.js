// Where the bird tools read and write: Real World Asset Pack's assets (domain realworldassets), under bird/ subfolders.
// Every generator takes its paths from here (docs/birds/README.md, "Layout").
'use strict';
const path = require('path');

const TOOLS = path.resolve(__dirname, '..');                 // tools/birds
const REPO = path.resolve(TOOLS, '..', '..');                // the repository root
const DOMAIN = 'realworldassets';
const MOD = path.join(REPO, 'realworldassets');
const ASSETS = path.join(MOD, 'assets', DOMAIN);

module.exports = {
  REPO, TOOLS, DOMAIN, MOD, ASSETS,
  DATA: path.join(TOOLS, 'data'),
  OUT: path.join(TOOLS, 'out'),                              // previews, spectrograms (git-ignored)
  SHAPES: path.join(ASSETS, 'shapes', 'entity', 'bird'),
  TEXTURES: path.join(ASSETS, 'textures', 'entity', 'bird'),
  SPECIES: path.join(ASSETS, 'config', 'birds'),
  ENTITIES: path.join(ASSETS, 'entities', 'bird'),
  LANG: path.join(ASSETS, 'lang', 'parts', 'birds.json'),
  VOICE: path.join(ASSETS, 'sounds', 'bird', 'voice'),
  WING: path.join(ASSETS, 'sounds', 'bird', 'wing'),
  PATCHES: path.join(ASSETS, 'patches'),
  WINGSPAN: path.join(MOD, 'assets', 'wingspan', 'config', 'species', DOMAIN + '.json'),
  CREDITS: path.join(MOD, 'CREDITS-BIRD-SOUNDS.md'),
  REFS: path.join(REPO, 'reference', 'photos', 'birds'),     // reference photos (git-ignored, docs/birds/README.md)
  // asset locations as the game sees them
  shapeLoc: id => `${DOMAIN}:entity/bird/${id}`,
  texLoc: (id, form) => `${DOMAIN}:entity/bird/${id}/${form}`,
  voiceLoc: (id, kind) => `${DOMAIN}:sounds/bird/voice/${id}/${kind}*`,
  entityCode: (id, form) => `${DOMAIN}:${id}-${form}`,
  entityFile: id => `${DOMAIN}:entities/bird/${id}.json`,
};
