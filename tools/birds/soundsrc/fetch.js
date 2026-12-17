// Fetch source recordings from Wikimedia Commons and iNaturalist (untrusted data; only ffmpeg reads them).
// Reads sources.json {key: "Commons file title"}; for each file queries the Commons API, REFUSES anything whose
// licence is not CC0 / public domain / CC BY / CC BY-SA, downloads with curl into downloads/<key>.<ext>, and writes
// sources-meta.json (artist, licence, page URL, recording location) which process.js turns into the credits.
// usage: node tools/birds/soundsrc/fetch.js
const fs = require('fs'), path = require('path');
const { execFileSync } = require('child_process');
const UA = 'birds-mod-soundtool/1.0';
const DIR = __dirname, DL = path.join(DIR, 'downloads');
fs.mkdirSync(DL, { recursive: true });
const sleep = ms => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
const curl = (args) => execFileSync('curl', ['-sL', '-A', UA, ...args], { maxBuffer: 1 << 28 });
const OK = /^(CC0|Public domain|CC BY(-SA)? [34]\.0|CC BY(-SA)? 2\.5|CC BY(-SA)? 2\.0)$/i;
const BAD = /NC|ND/;
function api(params) {
  const q = Object.entries({ format: 'json', ...params }).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&');
  for (let i = 0; i < 8; i++) {
    try { return JSON.parse(curl(['https://commons.wikimedia.org/w/api.php?' + q]).toString()); } catch (e) { sleep(4000 * (i + 1)); }
  }
  throw new Error('Commons API failed');
}
const validFile = f => { try { execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', f], { stdio: 'pipe' }); return true; } catch (e) { return false; } };
const strip = s => String(s || '').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const srcs = JSON.parse(fs.readFileSync(path.join(DIR, 'sources.json'), 'utf8'));
const metaPath = path.join(DIR, 'sources-meta.json');
const meta = fs.existsSync(metaPath) ? JSON.parse(fs.readFileSync(metaPath, 'utf8')) : {};
const INAT_OK = new Set(['cc0', 'cc-by', 'cc-by-sa']);
// iNaturalist sounds ("inaturalist:<sound id>" in sources.json; their sources-meta.json entry, with the observation page and
// audioUrl, is written by hand when the recording is chosen): the licence is checked again on the observation's API record.
function fetchInat(key, soundId) {
  const m = meta[key];
  if (!m || !m.audioUrl || !m.page) { console.error('no sources-meta.json entry (page, audioUrl) for ' + key); return; }
  const file = path.join(DL, m.file);
  if (fs.existsSync(file) && validFile(file)) return;
  const obs = /observations\/(\d+)/.exec(m.page)[1];
  const r = JSON.parse(curl(['https://api.inaturalist.org/v1/observations/' + obs]).toString());
  const s = ((r.results[0] || {}).sounds || []).find(x => String(x.id) === soundId);
  if (!s || !INAT_OK.has(String(s.license_code || '').toLowerCase())) { console.error('REFUSED licence "' + (s && s.license_code) + '": ' + key); return; }
  curl(['-o', file, m.audioUrl]);
  console.log((validFile(file) ? 'ok ' : 'DOWNLOAD FAILED ') + key + ' [' + s.license_code + '] ' + m.artist);
  sleep(2000);
}
for (const [key, title] of Object.entries(srcs)) {
  if (title.startsWith('inaturalist:')) { fetchInat(key, title.slice(12)); continue; }
  const ext = path.extname(title).toLowerCase();
  const file = path.join(DL, key + ext);
  if (meta[key] && fs.existsSync(file) && validFile(file)) continue;
  const r = api({ action: 'query', titles: 'File:' + title, prop: 'imageinfo', iiprop: 'url|extmetadata|size' });
  const page = Object.values(r.query.pages)[0];
  if (!page.imageinfo) { console.error('MISSING on Commons: ' + title); continue; }
  const ii = page.imageinfo[0], m = ii.extmetadata || {};
  const lic = strip((m.LicenseShortName || {}).value);
  if (!OK.test(lic) || BAD.test(lic)) { console.error('REFUSED licence "' + lic + '": ' + title); continue; }
  const desc = strip((m.ImageDescription || {}).value);
  const loc = (/Location\s*(.*?)(Elevation|Country|$)/.exec(desc) || [])[1] || '';
  const country = (/Country\s*(.*)$/.exec(desc) || [])[1] || '';
  meta[key] = { title, page: ii.descriptionurl, artist: strip((m.Artist || {}).value), license: lic,
    licenseUrl: strip((m.LicenseUrl || {}).value), location: (loc.trim() + ' ' + country.trim()).trim(), file: key + ext };
  let got = false;
  for (let i = 0; i < 5 && !got; i++) { // upload.wikimedia.org rate-limits (HTTP 429 -> HTML error page): back off and retry
    const hdr = file + '.hdr';
    curl(['-o', file, '-D', hdr, ii.url.replace(/\?.*$/, '')]);
    got = validFile(file);
    if (!got) { // honour HTTP 429 Retry-After (the server tells us how long to stay away)
      const ra = /retry-after:\s*(\d+)/i.exec(fs.existsSync(hdr) ? fs.readFileSync(hdr, 'utf8') : '');
      const wait = ra ? Math.min(900, +ra[1] + 10) : 30 * (i + 1);
      console.error('rate limited, waiting ' + wait + ' s'); sleep(wait * 1000);
    }
    if (fs.existsSync(hdr)) fs.unlinkSync(hdr);
  }
  if (!got) { console.error('DOWNLOAD FAILED: ' + title); delete meta[key]; continue; }
  console.log('ok ' + key + ' [' + lic + '] ' + meta[key].artist + ' ' + meta[key].location);
  fs.writeFileSync(metaPath, JSON.stringify(meta, null, 1));
  sleep(8000);
}
fs.writeFileSync(metaPath, JSON.stringify(meta, null, 1));
