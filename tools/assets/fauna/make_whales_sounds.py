"""Whale sounds: synthesized blows and calls cut from public-domain hydrophone recordings (US National Park Service, Glacier
Bay, Alaska; via Wikimedia Commons). Writes mono 44.1 kHz Ogg Vorbis under sounds/creature/whale/ and
realworldassets/CREDITS-WHALE-SOUNDS.md.

    tools/.venv/Scripts/python.exe tools/assets/fauna/make_whales_sounds.py           # fetch the sources if missing, then build

The source recordings are kept in reference/photos/graphics/whales/sounds/ (git-ignored, never committed). Output is
deterministic (seeded synthesis, ffmpeg with bitexact flags).

    blow1..3.ogg          the breath at the surface: a burst of shaped noise (no third-party material); each species plays it
                          at its own pitch (gray whale and humpback low and long, orca short and sharp)
    humpback/call1..3     humpback "moo" calls, NPS Glacier Bay hydrophone
    orca/call1..5         killer whale pulsed calls, NPS Glacier Bay hydrophone
The breach, flipper slap and fluke slap use vanilla's game:environment/largesplash sounds.
"""
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from mods import CONTENT  # noqa: E402

SRC_DIR = ROOT / "reference" / "photos" / "graphics" / "whales" / "sounds"
OUT = CONTENT / "sounds" / "creature" / "whale"
CREDITS = ROOT / "realworldassets" / "CREDITS-WHALE-SOUNDS.md"
UA = "RealWorldAssetFetch/1.0 (asset build script)"
SR = 44100

SOURCES = {  # file -> (Commons upload path, page)
    "Humpback_whale_moo.ogg": "6/67",
    "Killer_whale.ogg": "7/79",
    "Killer_whale_simple.ogg": "2/21",
}
NPS = ("US National Park Service (hydrophone near the mouth of Glacier Bay, Alaska), public domain (US federal government work, "
       "PD-USGov-NPS)")

# (output, source, start s, end s, high-pass Hz, low-pass Hz, note)
CUTS = [
    ("humpback/call1.ogg", "Humpback_whale_moo.ogg", 0.0, 2.0, 60, 900, "moo"),
    ("humpback/call2.ogg", "Humpback_whale_moo.ogg", 12.9, 16.4, 60, 900, "moo series"),
    ("humpback/call3.ogg", "Humpback_whale_moo.ogg", 24.6, 26.5, 60, 900, "moo"),
    ("orca/call1.ogg", "Killer_whale.ogg", 0.6, 1.5, 450, 9000, "pulsed call"),
    ("orca/call2.ogg", "Killer_whale.ogg", 7.6, 9.4, 450, 9000, "pulsed call"),
    ("orca/call3.ogg", "Killer_whale.ogg", 12.4, 13.6, 450, 9000, "pulsed call"),
    ("orca/call4.ogg", "Killer_whale.ogg", 16.3, 17.4, 450, 9000, "pulsed call"),
    ("orca/call5.ogg", "Killer_whale_simple.ogg", 5.1, 6.1, 450, 9000, "pulsed call"),
]


def fetch():
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    for f, h in SOURCES.items():
        p = SRC_DIR / f
        if p.exists() and p.stat().st_size > 20000:
            continue
        url = f"https://upload.wikimedia.org/wikipedia/commons/{h}/{f}"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        p.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        print("fetched", f)


def encode(wav_or_src, out, filters, ss=None, to=None):
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if ss is not None:
        cmd += ["-ss", f"{ss}", "-to", f"{to}"]
    cmd += ["-i", str(wav_or_src), "-af", filters, "-ac", "1", "-ar", str(SR), "-c:a", "libvorbis", "-q:a", "4",
            "-fflags", "+bitexact", "-flags", "+bitexact", "-map_metadata", "-1", str(out)]
    subprocess.run(cmd, check=True)


def blow(seed, dur, bright, wheeze):
    """A whale's blow heard from above the water: a fast hard burst of breath, a long rushing exhale that fades, a softer
    inhale. Filtered noise with a slowly wandering band, plus a little low rumble."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    white = rng.normal(0, 1, n)
    # pink-ish: a sum of one-pole low-passes
    def lp(x, fc):
        a = np.exp(-2 * np.pi * fc / SR)
        y = np.empty_like(x)
        acc = 0.0
        for i in range(len(x)):
            acc = a * acc + (1 - a) * x[i]
            y[i] = acc
        return y
    body = lp(white, 1400 * bright) - lp(white, 180)
    hiss = white - lp(white, 2500 * bright)
    rumble = lp(lp(white, 90), 90) * 6
    ex = 0.82 * dur
    env = np.where(t < 0.05, t / 0.05, np.exp(-(t - 0.05) / (ex * 0.38)))
    env *= np.where(t < ex, 1.0, np.exp(-(t - ex) / 0.05))
    inh = np.exp(-((t - (ex + 0.12)) / 0.09) ** 2) * 0.35
    sig = (body * 1.0 + hiss * 0.35 * env) * env + rumble * env ** 2 + (body * 0.6 + hiss * 0.5) * inh
    if wheeze:
        f = 900 + 250 * np.sin(2 * np.pi * 1.7 * t)
        sig += 0.08 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env * np.std(sig)
    sig = sig / np.max(np.abs(sig)) * 0.7
    return sig


def write_wav(p, sig):
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(sig, -1, 1) * 32767).astype("<i2").tobytes())


def build():
    fetch()
    tmp = SRC_DIR / "tmp"
    for i, (seed, dur, bright, wheeze) in enumerate(((11, 1.9, 1.0, False), (12, 2.3, 0.85, True), (13, 1.6, 1.15, False)), 1):
        wav = tmp / f"blow{i}.wav"
        write_wav(wav, blow(seed, dur, bright, wheeze))
        encode(wav, OUT / f"blow{i}.ogg", "afade=t=in:d=0.01,areverse,afade=t=in:d=0.05,areverse,alimiter=limit=0.7")
    lines = ["# Whale sound credits", "",
             "Generated by `tools/assets/fauna/make_whales_sounds.py`; do not edit by hand.", "",
             "- `sounds/creature/whale/blow1..3.ogg`: synthesized by the script (shaped noise), no third-party material.",
             "- Breach, flipper slap and fluke slap use Vintage Story's own `game:environment/largesplash1..2` (not redistributed).",
             "", "Calls are cut from public-domain hydrophone recordings, high-pass and low-pass filtered, lightly spectrally denoised,",
             "faded and peak-normalised, then encoded to mono Ogg Vorbis:", ""]
    for out, src, a, b, hp, lp_, note in CUTS:
        filt = f"highpass=f={hp},highpass=f={hp},lowpass=f={lp_},afftdn=nf=-25"
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a}", "-to", f"{b}", "-i", str(SRC_DIR / src), "-af", filt, "-ac", "1",
                              "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
        sig = np.frombuffer(raw, np.int16).astype(float) / 32768
        n = len(sig)
        fade_in, fade_out = int(0.03 * SR), int(0.08 * SR)
        sig[:fade_in] *= np.linspace(0, 1, fade_in)
        sig[n - fade_out:] *= np.linspace(1, 0, fade_out)
        sig = sig / max(1e-6, np.max(np.abs(sig))) * 0.7   # peak-normalise to about -3 dBFS
        wav = tmp / (out.replace("/", "-") + ".wav")
        write_wav(wav, sig)
        encode(wav, OUT / out, "anull")
        page = "https://commons.wikimedia.org/wiki/File:" + src
        lines.append(f"- `sounds/creature/whale/{out}`: {NPS}; {page}; cut {a}-{b} s ({note}); high-pass {hp} Hz, low-pass {lp_} Hz.")
    CREDITS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for p in sorted(OUT.rglob("*.ogg")):
        print(p.relative_to(CONTENT), p.stat().st_size)


if __name__ == "__main__":
    build()
