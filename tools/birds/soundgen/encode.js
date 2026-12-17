// Shared helpers: WAV writing, deterministic ffmpeg ogg encode, spectrogram render. Pure Node + ffmpeg (+ python for PNGs).
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const { execFileSync } = require('child_process');
const SR = 44100;

function wavBuffer(x) { // Float32Array -> 16-bit mono WAV buffer
  const n = x.length, b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34);
  b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(x[i] * 32767))), 44 + i * 2);
  return b;
}
// Deterministic ogg: bitexact flags make serial number / vendor tags stable across runs.
function ffmpegOgg(inFile, outFile, filter, quality = 4) {
  fs.mkdirSync(path.dirname(outFile), { recursive: true });
  const args = ['-y', '-v', 'error', '-fflags', '+bitexact', '-flags', '+bitexact', '-i', inFile];
  if (filter) args.push('-af', filter);
  args.push('-ac', '1', '-ar', String(SR), '-map_metadata', '-1', '-c:a', 'libvorbis', '-q:a', String(quality),
    '-fflags', '+bitexact', '-flags:a', '+bitexact', outFile);
  execFileSync('ffmpeg', args);
}
function writeOgg(x, outFile, quality = 4) {
  const tmp = path.join(os.tmpdir(), 'birds-' + process.pid + '-' + Math.random().toString(36).slice(2) + '.wav');
  fs.writeFileSync(tmp, wavBuffer(x));
  try { ffmpegOgg(tmp, outFile, null, quality); } finally { fs.unlinkSync(tmp); }
}
function spectrogram(oggFile, pngFile, maxHz = 12000) {
  fs.mkdirSync(path.dirname(pngFile), { recursive: true });
  execFileSync('python', ['-P', path.join(__dirname, 'spec.py'), oggFile, pngFile, String(maxHz)]);
}
module.exports = { SR, wavBuffer, ffmpegOgg, writeOgg, spectrogram };
