#!/usr/bin/env node
// Generates the game data of every species from tools/birds/data/tuning/<code>.json (game tuning) and the generated shape
// (shapes/entity/bird/<id>.json: hitbox and the animation list), in Real World Asset Pack's assets (tools/birds/lib/paths.js):
//   config/birds/<id>.json          runtime tuning (realworldassets/src/Birds/Species/SpeciesDef.cs)
//   entities/bird/<id>.json         entity type, one variant per form
//   lang/parts/birds.json           names (merged: other keys are kept; tools/assets/merge_lang.py puts them in en.json)
//   realworldassets/assets/wingspan/config/species/realworldassets.json + patches/bird-wingspan.json   Heartwood: Wingspan support
// Deterministic; run: node tools/birds/datagen/gen-species.js [--check]
'use strict';
const fs = require('fs');
const path = require('path');

const P = require('../lib/paths');
const ROOT = P.REPO;
const TUNING = path.join(P.DATA, 'tuning');
const check = process.argv.includes('--check');
let stale = 0;

const idOf = code => code.replace(/-/g, '');

// Where each bird lived before 1492, for the Biomes mod (tools/assets/biorealms.json: one table for the birds and the animals)
const REALMS = JSON.parse(fs.readFileSync(path.join(P.REPO, 'tools', 'assets', 'biorealms.json'), 'utf8'));
// a new bird may carry its own row ("realms" in its tuning) until the table has one; the table wins
function bioRealms(id, own) {
  const spec = REALMS.birds[id] || own;
  if (!spec) throw new Error('tools/assets/biorealms.json: no realms for the bird ' + id);
  const out = [];
  for (const tok of spec.split(/\s+/)) for (const r of (REALMS.groups[tok] || tok).split(/\s+/)) {
    if (!REALMS.realms[r]) throw new Error('tools/assets/biorealms.json: unknown realm ' + r);
    if (!out.includes(REALMS.realms[r])) out.push(REALMS.realms[r]);
  }
  return out;
}

function write(file, text) {
  const old = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : null;
  if (old === text) return;
  if (check) { console.log('stale: ' + path.relative(ROOT, file)); stale++; return; }
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text);
  console.log('wrote ' + path.relative(ROOT, file));
}
const json = o => JSON.stringify(o, null, 2) + '\n';

// VS shape JSON allows comments/trailing commas; ours are plain JSON
function readShape(id) {
  const f = path.join(P.SHAPES, id + '.json');
  if (!fs.existsSync(f)) return null;
  return JSON.parse(fs.readFileSync(f, 'utf8'));
}

// Bounds of the posed rest shape (element rotations applied, so upright owls and long-necked herons measure right)
const vsshape = require('../lib/vsshape');
function shapeBounds(shape) {
  const b = { x0: 1e9, y0: 1e9, z0: 1e9, x1: -1e9, y1: -1e9, z1: -1e9 };
  for (const q of vsshape.quads(shape, null)) for (const [x, y, z] of q.pts) {
    b.x0 = Math.min(b.x0, x); b.y0 = Math.min(b.y0, y); b.z0 = Math.min(b.z0, z);
    b.x1 = Math.max(b.x1, x); b.y1 = Math.max(b.y1, y); b.z1 = Math.max(b.z1, z);
  }
  return b;
}

const BLEND = { flap: { easeIn: 20, easeOut: 20 }, hover: { easeIn: 30, easeOut: 30 }, die: { easeIn: 30, easeOut: 99 } };

const langPath = P.LANG;
const lang = fs.existsSync(langPath) ? JSON.parse(fs.readFileSync(langPath, 'utf8')) : {};
const wsSpecies = {};
const creatureForms = [];    // every <id>-<form>: the variants of the creature item
const creatureItem = { base: null, shapes: {}, textures: {}, gui: {}, tp: {}, ground: {} };
const wsPatches = [];

// Own recordings (written by the sound tools): species code -> { song: [...], call: [...], alarm: [...] } (realworldassets:sounds/bird/... prefixes)
const VOICES = path.join(P.DATA, 'voices.json');
const voices = fs.existsSync(VOICES) ? JSON.parse(fs.readFileSync(VOICES, 'utf8')) : {};

// ---------- drops, scaled on body mass from vanilla's chicken (entities/animal/bird/chicken-adult.json: feather 12 +-4, poultry-raw 1.75 +-0.25;
// a hen weighs about 2 kg). Feathers: every species, at least 1; meat: from pigeon size (300 g) up, unless the tuning says "meat": false
// (carrion eaters). The harvest takes vanilla's default duration, so the corpse must outlast it (EntityBird.ShouldDespawn).
const CHICKEN_G = 2000, MEAT_MIN_G = 300;
const r1 = x => Math.round(x * 10) / 10;
function dropsFor(t) {
  const k = t.massG / CHICKEN_G;
  const feathers = t.feathers ?? (t.massG < 10 ? 1 : Math.max(1, Math.round(12 * Math.pow(k, 0.75))));   // "feathers": a cap for a giant
  const out = [{ type: 'item', code: 'game:feather', quantity: { avg: feathers, var: t.massG < 10 ? 0 : feathers >= 4 ? Math.round(feathers / 3) : feathers > 1 ? 1 : 0.5 } }];
  if (t.poultry != null) {   // a gamebird's own yield (the chicken's role): [avg, var]
    out.push({ type: 'item', code: 'game:poultry-raw', quantity: { avg: t.poultry[0], var: t.poultry[1] } });
  } else if (t.massG >= MEAT_MIN_G && t.meat !== false) {
    const avg = r1(1.75 * k);
    out.push({ type: 'item', code: 'game:poultry-raw', quantity: { avg, var: r1(Math.min(0.25, avg / 4)) } });
  }
  return out;
}

const files = fs.readdirSync(TUNING).filter(f => f.endsWith('.json')).sort();
for (const f of files) {
  const t = JSON.parse(fs.readFileSync(path.join(TUNING, f), 'utf8'));
  const id = idOf(t.code);
  const shape = readShape(id);
  // per-form body proportions (modelgen/species.js): a form may have its own shape file, <id>-<form>.json
  let stemOf = {}; try { stemOf = require('../modelgen/species').load(t.code).stemOf; } catch (e) { /* no model data */ }
  const stemFor = form => stemOf[form] || id;
  const perFormShape = t.forms.some(x => stemFor(x.code) !== id);
  const v = voices[t.code];
  if (v) for (const k of ['song', 'call', 'alarm', 'drum']) if (v[k] && v[k].length) t.voice[k] = v[k];
  delete t.voice.ambientsbird; // (the standalone Birds mod's optional AmbientsBird songs; not used here)

  // ---------- runtime species
  const rt = {
    id, code: t.code, scientific: t.scientific, rig: t.rig,
    forms: t.forms.map(x => ({ code: x.code, weight: x.weight ?? 1, ...(x.months ? { months: x.months } : {}) })),
    lengthM: t.lengthM, massG: t.massG,
    flight: t.flight, ground: t.ground, perch: t.perch, social: t.social, flush: t.flush,
    activity: t.activity, habitat: t.habitat, voice: t.voice, behaviours: t.behaviours,
    ...(t.game ? { game: true } : {}),
    ...(t.dive ? { dive: t.dive } : {}),
    ...(t.swimDive ? { swimDive: t.swimDive } : {}),
    ...(t.sky ? { sky: t.sky } : {}),
    ...(t.prey ? { prey: t.prey } : {}),
    ...(t.wade ? { wade: t.wade } : {}),
    ...(t.surf ? { surf: t.surf } : {}),
    ...(t.quarter ? { quarter: t.quarter } : {}),
    ...(t.climb ? { climb: t.climb } : {}),
  };
  write(path.join(P.SPECIES, id + '.json'), json(rt));

  // ---------- entity type
  let hx = Math.max(0.3, t.lengthM * 1.2), hy = Math.max(0.25, t.lengthM * 0.8);
  if (shape) {
    const b = shapeBounds(shape);
    for (const x of t.forms) { const o = readShape(stemFor(x.code)); if (o && o !== shape) { const c = shapeBounds(o); b.x0 = Math.min(b.x0, c.x0); b.x1 = Math.max(b.x1, c.x1); b.y1 = Math.max(b.y1, c.y1); b.z0 = Math.min(b.z0, c.z0); b.z1 = Math.max(b.z1, c.z1); } }
    const len = (b.x1 - b.x0) / 16, wid = (b.z1 - b.z0) / 16, hei = (b.y1 - b.y0) / 16;
    hx = Math.max(0.3, Math.max(len, wid) * 0.9);
    hy = Math.max(0.25, hei * 1.05);
  }
  const animCodes = shape ? (shape.animations || []).map(a => a.code).filter(Boolean) : [];
  const texKey = shape && shape.textures ? Object.keys(shape.textures)[0] : 'skin';
  const textures = {};
  for (const form of t.forms) textures['*-' + form.code] = { [texKey]: { base: P.texLoc(id, form.code) } };

  const entity = {
    code: id,
    class: 'realworldassets.EntityBird',
    tags: ['animal', 'huntable', 'habitat-air'],
    variantgroups: [{ code: 'form', states: t.forms.map(x => x.code) }],
    habitat: 'Air',
    hitboxSize: { x: +hx.toFixed(3), y: +hy.toFixed(3) },
    deadHitboxSize: { x: +hx.toFixed(3), y: +(hy * 0.5).toFixed(3) },
    eyeHeight: +(hy * 0.8).toFixed(3),
    weight: Math.max(0.01, t.massG / 1000),
    canClimb: false,
    falldamage: false,
    drops: [],   // the loot is in the harvestable behaviour (as vanilla's chicken and hare), taken from the corpse with a knife or by hand
    attributes: Object.assign({ birds: { species: id }, handbook: { groupcode: 'creaturegroup-birds-' + id }, biorealm: bioRealms(id, t.realms) },
      // vanilla: chicken and hare are trappable.small (0.5, 0.01); here the birds up to a mallard / red-tailed hawk (1.1 kg)
      t.massG <= 1100 ? { trappable: { small: { trapChance: 0.5, trapDestroyChance: 0.01 } } } : {}),
    client: {
      renderer: 'Shape',
      ...(perFormShape ? { shapeByType: Object.fromEntries(t.forms.map(x => ['*-' + x.code, { base: P.shapeLoc(stemFor(x.code)) }])) } : { shape: { base: P.shapeLoc(id) } }),
      texturesByType: textures,
      size: 1,
      pitchStep: false,
      behaviors: [{ code: 'interpolateposition' }, { code: 'harvestable' }, { code: 'realworldassets.birdclient' }],
      animations: animCodes.map(c => ({
        code: c, animation: c, animationSpeed: 1, weight: 1, blendMode: 'Average',
        easeInSpeed: (BLEND[c] || {}).easeIn ?? 12, easeOutSpeed: (BLEND[c] || {}).easeOut ?? 12,
      })),
    },
    server: {
      behaviors: [
        { code: 'health', currenthealth: t.health, maxhealth: t.health },
        { code: 'harvestable', drops: dropsFor(t) },
        { code: 'realworldassets.birdbrain' },
      ],
    },
    sounds: { hurt: t.sounds?.hurt ?? 'realworldassets:bird/wing/hurt*', death: t.sounds?.death ?? 'realworldassets:bird/wing/hurt*' },
  };
  write(path.join(P.ENTITIES, id + '.json'), json(entity));

  // ---------- creature item (spawn egg): one itemtype for every species and form, as vanilla's creature/creature.json
  {
    const sizeBlocks = shape ? (() => { const b = shapeBounds(shape); return { s: Math.max(b.x1 - b.x0, b.z1 - b.z0, b.y1 - b.y0) / 16, cy: (b.y0 + b.y1) / 32 }; })() : { s: Math.max(hx, hy), cy: hy / 2 };
    const ratio = 0.45 / Math.max(0.08, sizeBlocks.s); // vanilla's hen is about 0.45 blocks long
    const sc = (v, lo, hi) => +Math.min(hi, Math.max(lo, v * ratio)).toFixed(2);
    const cy = +Math.min(0.9, Math.max(0.05, sizeBlocks.cy)).toFixed(2);
    for (const form of t.forms) {
      const c = `creature-${id}-${form.code}`;
      creatureForms.push(`${id}-${form.code}`);
      creatureItem.shapes[c] = { base: P.shapeLoc(stemFor(form.code)) };
      creatureItem.textures[c] = { [texKey]: { base: P.texLoc(id, form.code) } };
    }
    const sel = `creature-${id}-*`;
    // vanilla's hen: gui scale 2.36, hand 0.92, ground 3.9 (creature.json)
    creatureItem.gui[sel] = { rotate: true, translation: { x: 0, y: 3, z: 0 }, rotation: { x: -7, y: -37, z: -180 }, origin: { x: 0.5, y: cy, z: 0.5 }, scale: sc(2.36, 0.5, 9) };
    creatureItem.tp[sel] = { translation: { x: -0.5, y: -0.1, z: -0.4 }, rotation: { x: 180, y: -16, z: -158 }, origin: { x: 0.5, y: cy, z: 0.5 }, scale: sc(0.92, 0.3, 2.5) };
    creatureItem.ground[sel] = { translation: { x: 0, y: 0, z: 0 }, rotation: { x: 0, y: 0, z: 0 }, origin: { x: 0.5, y: 0, z: 0.5 }, scale: sc(2.4, 0.6, 5) };
  }

  // ---------- lang
  for (const form of t.forms) {
    lang[`item-creature-${id}-${form.code}`] = t.forms.length > 1 ? `${t.name} (${form.name || form.code})` : t.name;
    // the carcass item of a killed bird (vanilla names them item-dead-creature-<entity code>): "Dead wild turkey (tom)"
    const lower = t.name.split(' ').map(w => /^(American|California|Canada|Eurasian|European|Pacific|Steller|Brewer|Anna|Brandt|Gambel|Heermann|Swainson|Clark|Bewick|Cooper|Allen|Bullock)/.test(w) || w.includes("'") ? w : w.toLowerCase()).join(' ');
    lang[`item-dead-creature-${id}-${form.code}`] = t.forms.length > 1 ? `Dead ${lower} (${form.name || form.code})` : `Dead ${lower}`;
  }
  // the handbook's line on the bird: the field guide's description (written by hand in lang/parts/birds.json), where it lives and how it behaves
  if (lang[`game:birds-ws-desc-${id}`]) lang[`itemdesc-creature-${id}-*`] = ['desc', 'habitat'].map(k => lang[`game:birds-ws-${k}-${id}`]).join('\n');
  lang[`creaturegroup-birds-${id}`] = t.name;
  // the handbook resolves the group code with Lang.Get(code) (the game domain, as vanilla's creaturegroup-hare)
  lang[`game:creaturegroup-birds-${id}`] = t.name;
  // Wingspan looks names up with Lang.Get(key) without a domain, which resolves in the game domain
  lang[`game:birds-species-${id}`] = t.name;

  // ---------- Wingspan (data only; journal, field guide, sightings)
  if (t.wingspan !== false) {
    const first = k => t.voice[k]?.[0] ? t.voice[k][0].replace(/\*$/, '') : null; // (as the standalone mod gave Wingspan: the path without the *)
    const songPath = first('song') || first('call') || first('alarm') || 'game:sounds/creature/chicken/hen-idle3';
    const callPath = first('call') || songPath;
    wsSpecies[`${P.DOMAIN}:${id}`] = {
      canFly: true, name: `birds-species-${id}`, scientificName: t.scientific, rarity: t.wingspanRarity || 'common',
      description: `birds-ws-desc-${id}`, habitat: `birds-ws-habitat-${id}`, behavior: `birds-ws-behavior-${id}`, hint: `birds-ws-hint-${id}`,
      entityCode: P.entityCode(id, t.forms[0].code), entityCodes: [P.entityCode(id, '*')],
      preferredFeederTypes: t.wingspanFeeders || [], preferredFeedTypes: t.wingspanFeeds || [],
      callSoundPath: callPath, songSoundPath: songPath,
      isDiurnal: t.activity.cycle !== 'nocturnal',
      growthRate: 1, carryingCapacity: 8, minPopulation: 1, maxPopulation: 12,
      predationVulnerability: t.massG < 100 ? 0.8 : t.massG < 500 ? 0.4 : 0.05,
      seasonalPresence: t.habitat.months.map(m => (m > 0.2 ? 1 : 0)),
      habitatTypes: t.wingspanHabitats || [],
      territorySizeChunks: 1, maxPerChunk: 3, maxTotalLoaded: 20,
    };
    for (const k of ['desc', 'habitat', 'behavior', 'hint']) {
      const key = `game:birds-ws-${k}-${id}`;
      if (t.journal && t.journal[k]) lang[key] = t.journal[k];
      else if (!lang[key]) lang[key] = k === 'hint' ? `Look for it around ${t.perch.kinds.join(', ')}.` : t.name;
    }
    wsPatches.push({ file: P.entityFile(id), op: 'add', path: '/tags/-', value: 'wingspan-bird', side: 'server', dependsOn: [{ modid: 'wingspan' }] });
  }
}

write(path.join(P.ASSETS, 'itemtypes', 'creature', 'creature.json'), json({
  code: 'creature', class: 'ItemCreature', maxstacksize: 64,
  variantgroups: [{ code: 'type', states: creatureForms }],
  shapeByType: creatureItem.shapes,
  texturesByType: creatureItem.textures,
  creativeinventory: { general: ['*'], items: ['*'], creatures: ['*'] },
  materialDensity: 600,
  heldTpIdleAnimation: 'holdunderarm',
  guiTransformByType: creatureItem.gui,
  tpHandTransformByType: creatureItem.tp,
  groundTransformByType: creatureItem.ground,
}));

const sortedLang = {};
for (const k of Object.keys(lang).sort()) sortedLang[k] = lang[k];
write(langPath, json(sortedLang));
write(P.WINGSPAN, json({ modid: P.DOMAIN, species: wsSpecies }));
write(path.join(P.PATCHES, 'bird-wingspan.json'), json(wsPatches));

if (check && stale) { console.log(stale + ' stale file(s)'); process.exit(1); }
console.log(`${files.length} species`);
