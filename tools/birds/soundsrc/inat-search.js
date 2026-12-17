// Dev helper: list iNaturalist research-grade observations with sounds (sound licence CC0 / CC BY / CC BY-SA only).
//   node inat-search.js "Fulica americana" [pages]      list candidates (sound id, licence, place, observer, obs id)
//   node inat-search.js --add <key> <soundId> <obsId>   write the sources.json + sources-meta.json entries (fetch.js downloads it)
const fs = require('fs'), path = require('path');
const { execFileSync } = require('child_process');
const UA = 'birds-mod-soundtool/1.0';
const get = u => JSON.parse(execFileSync('curl', ['-sL', '-A', UA, u], { maxBuffer: 1 << 26 }).toString());
const sleep = ms => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
const OK = new Set(['cc0', 'cc-by', 'cc-by-sa']);
if (process.argv[2] === '--add') {
  const [key, sid, obs] = process.argv.slice(3);
  const r = get('https://api.inaturalist.org/v1/observations/' + obs).results[0];
  const s = r.sounds.find(x => String(x.id) === sid);
  if (!s || !OK.has(s.license_code)) throw new Error('sound not found or licence not allowed: ' + (s && s.license_code));
  const LIC = { 'cc0': ['CC0', 'https://creativecommons.org/publicdomain/zero/1.0/'], 'cc-by': ['CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'], 'cc-by-sa': ['CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'] }[s.license_code];
  if (!s.file_url) { console.error('no file_url for sound ' + sid); process.exit(2); }
  const url = s.file_url.replace(/\?.*$/, '');
  const ext = path.extname(url);
  const dir = __dirname;
  const srcs = JSON.parse(fs.readFileSync(path.join(dir, 'sources.json'), 'utf8')); srcs[key] = 'inaturalist:' + sid;
  fs.writeFileSync(path.join(dir, 'sources.json'), JSON.stringify(srcs, null, 1) + '\n');
  const mp = path.join(dir, 'sources-meta.json'); const meta = JSON.parse(fs.readFileSync(mp, 'utf8'));
  meta[key] = { title: 'iNaturalist sound ' + sid, page: 'https://www.inaturalist.org/observations/' + obs,
    artist: (r.user.name || r.user.login) + ' (iNaturalist @' + r.user.login + ')', license: LIC[0], licenseUrl: LIC[1],
    location: r.place_guess + ', ' + (r.observed_on || ''), file: key + ext, audioUrl: url };
  fs.writeFileSync(mp, JSON.stringify(meta, null, 1));
  console.log('added', key, meta[key]);
} else {
  const pages = +process.argv[3] || 1;
  for (let p = 1; p <= pages; p++) {
    const r = get('https://api.inaturalist.org/v1/observations?taxon_name=' + encodeURIComponent(process.argv[2]) +
      '&sounds=true&quality_grade=research&per_page=60&page=' + p + '&order_by=votes');
    if (p === 1) console.log('## ' + process.argv[2] + ' total ' + r.total_results);
    for (const o of r.results) for (const s of o.sounds) if (OK.has(s.license_code))
      console.log([s.id, s.license_code, o.place_guess, o.observed_on, o.user.login, 'obs=' + o.id].join(' | '));
    sleep(1500);
  }
}
