// Dev helper: list Commons audio files for a search term with licence/artist.  node search.js "Ixoreus naevius" [...]
const { execFileSync } = require('child_process');
const UA = 'birds-mod-soundtool/1.0';
function api(params) {
  const q = Object.entries({ format: 'json', ...params }).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&');
  for (let i = 0; i < 8; i++) {
    const t = execFileSync('curl', ['-sL', '-A', UA, 'https://commons.wikimedia.org/w/api.php?' + q], { maxBuffer: 1 << 26 }).toString();
    try { return JSON.parse(t); } catch (e) { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 5000 * (i + 1)); }
  }
  throw new Error('API failed');
}
for (const term of process.argv.slice(2)) {
  const r = api({ action: 'query', generator: 'search', gsrsearch: term + ' filetype:audio', gsrnamespace: 6, gsrlimit: 30,
    prop: 'imageinfo', iiprop: 'extmetadata|size', iiextmetadatafilter: 'LicenseShortName|Artist' });
  console.log('## ' + term);
  for (const p of Object.values((r.query || {}).pages || {})) {
    const m = (p.imageinfo || [{}])[0].extmetadata || {};
    console.log(p.title + ' | ' + ((m.LicenseShortName || {}).value) + ' | ' + String((m.Artist || {}).value || '').replace(/<[^>]+>/g, '').slice(0, 40));
  }
}
