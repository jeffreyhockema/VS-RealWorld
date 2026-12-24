# Birds: sounds

Everything under `realworldassets/assets/realworldassets/sounds/bird/` is mono Ogg Vorbis, 44.1 kHz (the game decodes every file there; the build
refuses other extensions). Two parts: synthesized wing sounds and cut-up openly licensed bird recordings.

## Rebuild everything

```
node tools/birds/build-sounds.js            # wing sounds + voice clips + voices.json + CREDITS-SOUNDS.md + datagen
node tools/birds/build-sounds.js --fetch    # same, after (re)downloading the source recordings (slow, see below)
node tools/birds/build-sounds.js --spectrograms   # also render spectrogram PNGs to tools/soundgen/out/ (git-ignored)
```

Individual steps: `node tools/birds/soundgen/gen.js`, `node tools/birds/soundsrc/fetch.js`, `node tools/birds/soundsrc/process.js`,
`node tools/birds/datagen/gen-species.js`. All outputs are deterministic (seeded synthesis; ffmpeg runs with
`-fflags +bitexact -flags +bitexact`), so re-runs are byte-identical.

## Wing sounds (`sounds/wing/`, synthesized, `tools/birds/soundgen/gen.js`)

Filtered noise gated by an asymmetric wingbeat pulse train (sharp downstroke, soft upstroke, per-beat random amplitude), with a
bandpass that sweeps per beat, plus kind-specific layers. No oscillator beeps except the hummingbird hum and the mallard whistle,
which are deliberately tonal and breathy.

| kind | used by | length | character |
|---|---|---|---|
| `flutter-small` | tiny passerines | ~0.3 s | 26-34 Hz whirr, 1.8-4.5 kHz band |
| `flutter-medium` | robin, jay | ~0.4 s | ~15-20 Hz flutter, 0.5-3 kHz plus low thump |
| `flap-large` | crow, hawk, heron | ~0.8 s | 4-5.5 Hz deep whooshes, 120-900 Hz, 160 Hz thump |
| `hum` | hummingbird | 0.6 s | ~45 Hz pulse-train buzz through resonant bands, soft ~180 / 420 Hz hum |
| `whistle` | mallard | 0.8 s | ~7 Hz beats, 1.1-1.6 kHz breathy wing whistle over a swish |
| `whir` | quail, dove | 0.5 s | ~20-30 Hz loud whirr with clap pulses |

Files: `<kind>-takeoff1..3.ogg`, `<kind>-land1..2.ogg` (land = shorter, decelerating, quieter), and `hurt1..3.ogg` (feather puff plus
soft thump, used for hurt and death). Spectrograms in `tools/birds/soundgen/out/wing-*.png` were inspected as the listen-proxy.

## Voices (`sounds/bird/voice/<speciesid>/{song,call,alarm,drum}N.ogg`)

`tools/birds/soundsrc/fetch.js` reads `sources.json` (key -> Wikimedia Commons file title), queries the Commons API for each file,
**refuses anything that is not CC0 / public domain / CC BY / CC BY-SA** (it also rejects any licence string containing NC or ND),
downloads into `tools/birds/soundsrc/downloads/` (git-ignored; the originals are not redistributed) and records recordist, page URL,
licence and location in `sources-meta.json`. `tools/birds/soundsrc/process.js` applies `recipes.js` (source, start/end second, high-pass,
optional denoise) with ffmpeg: cut, high-pass (800-1800 Hz for small songbirds, 250-400 Hz for crow/jay, ~80 Hz for owls), light
`afftdn` spectral denoise, 15 ms fade in / 30 ms fade out, peak-normalise to -3 dBFS (with a soft limiter), mono 44.1 kHz Vorbis.
It then writes `tools/birds/data/voices.json` (only kinds that were produced; trailing `*` = numbered variants) and
`realworldassets/CREDITS-BIRD-SOUNDS.md` (recordist, URL, licence, cut range per output file).

Dev helpers: `analyze.py <key> [hp] [gap] [minlen]` lists the cleanest segments of a source and writes a spectrogram with a 1 s
grid; `search.js "<scientific name>"` lists Commons audio candidates with licences; `sheet.py` stacks spectrogram PNGs.

Wikimedia rate-limits uncached originals (HTTP 429 with `Retry-After: 600`), so a full fetch takes about an hour; `fetch.js`
honours `Retry-After` and resumes where it stopped. Run only one copy at a time.

Licence note: Jongsma's/others' xeno-canto recordings re-hosted on Commons are CC BY-SA, so the cut clips are an adaptation and stay
CC BY-SA (attribution list in `realworldassets/CREDITS-BIRD-SOUNDS.md`).

## When they sing

`Brain/EntityBehaviorBirdBrain.Voice.cs` (each bird) and `Brain/Soundscape.cs` (a place). The species data's `dawnSong` and `daySong` are
song bouts per six minutes of play (owls and the night singers: per half hour); a bout is 2-4 songs. At most one bout in 45 s (4 minutes by night) per bird,
scaled by the month (full March to July, a fifth in winter) and the rain (0.4 in drizzle, 0.1 in steady rain). Calls and drum rolls
keep 1.5-4 minutes apart per bird.

- **One at a time:** within 60 m a bird starts only when nobody has just started: about 22 s between bouts by day, 9 s in the dawn
  chorus, 18 s at dusk, 75 s at night, half that after a call, and 2.5 times as long for the same species, which
  holds back as far as it can be heard (a crow 96 m, a raven 110 m).
- **Night is the sun's** (`World/Daylight.cs`), not the game's daylight, which counts the moon. Day birds go to a roost, or sleep where they
  are when the species has none near, and are silent; a bird flushed at night mostly leaves without a call. At most two owls near a player.
- **Sky flocks:** one bird of the flock calls every 3-7 s.
- `VoiceFrequency` in ModConfig/realworldassets-birds.json scales all of it but the alarms (0 = only alarms).
- `/rw birds voices [reset]` counts what was sung and what a player was near enough to hear; `birds-voices.yaml`
  (noon), `birds-voices-dawn.yaml` (and dusk) and `birds-voices-night.yaml` measure it.

## Coverage

| species | song | call | alarm | drum |
|---|---|---|---|---|
| american-robin | 3 | 1 | - | |
| dark-eyed-junco | 3 | 1 | - | |
| black-capped-chickadee | 3 (fee-bee) | 3 (chick-a-dee) | 2 (scolding) | |
| stellers-jay | - (no true song) | 2 | 2 (shaack series) | |
| american-crow | - | 3 | 1 | |
| red-tailed-hawk | - | 1 (scream) | - | |
| great-horned-owl | 3 (hoots) | - | - | |
| western-meadowlark | 4 | - | - | |
| spotted-towhee | 3 | 3 (mew) | - | |
| northern-flicker | - | 3 (wicka) | - | 1 (drum roll) |
| mallard | - | 4 (quacks) | - | |
| great-blue-heron | - | 1 (croak) | - | |
| annas-hummingbird | 1 | 2 (chips) | 2 (dive-display squeaks) | |
| turkey-vulture | - | - | 1 (hiss burst, see below) | |
| ruby-crowned-kinglet | - | 1 | - | |
| swainsons-thrush | 3 | - | - | |
| red-winged-blackbird | 3 | - | - | |
| varied-thrush | 5 (buzzy whistle) | - | - | |
| northern-saw-whet-owl | 3 (toot series) | - | - | |
| canada-jay | - | 3 (whistled wheeoo, call notes) | 2 (chatter) | |
| song-sparrow | 3 | - | - | |
| chestnut-backed-chickadee | - | 3 (tsick-zee) | - | |
| house-finch | 3 | - | - | |
| brewers-blackbird | 3 (wheezy) | 1 (clack) | - | |
| european-starling | 3 | 1 (wheeze) | - | |
| bald-eagle | - | 3 (chatter) | - | |
| canada-goose | - | 3 (honks) | - | |
| california-scrub-jay | - | 4 (rasp) | - | |
| yellow-billed-magpie | - | 3 (kyah) | - | |
| common-raven | - | 3 (croaks) | - | |
| acorn-woodpecker | - | 3 (waka-waka, no drum clip) | - | |
| california-towhee | - | 3 (chink) | - | |
| bushtit | - | 2 | - | |
| glaucous-winged-gull | - | 1 (long call) | - | |
| western-gull | - | 1 (kak calls) | - | |
| california-gull | - | 2 (colony noise) | - | |
| barn-swallow | 3 | - | - | |
| cliff-swallow | - | 3 (churr) | - | |
| mourning-dove | 3 (coo) | - | - | |
| eurasian-collared-dove | 3 (coo-COO-coo) | - | - | |
| california-quail | - | 1 | 2 (pit series) | |
| gambels-quail | - | 2 | - | |
| mountain-quail | - | 2 (faint) | - | |
| wild-turkey | - | 4 (gobble) | - | |
| greater-roadrunner | 2 (descending coo) | - | - | |
| american-kestrel | - | 3 (klee) | - | |
| brown-pelican | - (adult is nearly silent, no clip) | - | - | |
| white-crowned-sparrow | 3 | 1 (sweeping calls) | - | |
| cedar-waxwing | - (no true song) | 3 (sree) | - | |
| american-goldfinch | 3 | 2 (flight calls) | - | |
| northern-pintail | - | 2 (whistles; Spanish and PD sources) | - | |
| black-billed-magpie | - | 2 (chatter) | 2 (harsh chatter) | |
| pileated-woodpecker | - | 2 (wuk series, no drum clip) | - | |
| sandhill-crane | - | 3 (bugle) | - | |
| killdeer | - | 2 | 1 (trill series) | |
| belted-kingfisher | - | 3 (rattle) | - | |
| american-coot | - | 3 (grunts) | - | |
| american-dipper | - | 3 (zeet) | - | |
| american-wigeon | - | 3 (whistles) | - | |
| barn-owl | - | 3 (screech) | - | |
| black-oystercatcher | - | 3 (piping) | - | |
| black-phoebe | 2 (fee-bee) | 3 (chips) | - | |
| clarks-nutcracker | - | 3 (kraaa) | - | |
| common-loon | - | 3 (wail/tremolo) | - | |
| double-crested-cormorant | - | 2 (grunts, low confidence) | - | |
| golden-crowned-sparrow | 3 (oh-dear-me) | - | - | |
| great-egret | - | 2 (croaks) | - | |
| green-winged-teal | - | 3 (whistles) | - | |
| northern-mockingbird | 3 | - | - | |
| osprey | - | 3 (whistled chirps) | - | |
| pied-billed-grebe | - | 3 | - | |
| ring-necked-pheasant | - | 2 | - | |
| rufous-hummingbird | - | 3 (chips) | - | |
| snow-goose | - | 3 (honks, quiet source, 33-37 dB gain) | - | |
| tundra-swan | - | 3 | - | |
| western-grebe | - | 3 | - | |
| western-tanager | - | 3 (pit-er-ick, quiet sources, 30-34 dB gain) | - | |
| wood-duck | - | 3 (oo-eek) | - | |
| western-bluebird | - | 5 (few calls, 3 CC0/CC BY iNaturalist sources, added 2026-12-16) | - | |
| brandts-cormorant | - (silent: only a wind/noise licensed source exists) | - | - | |
| coopers-hawk | - | 4 (cak, 2026-12-21) | - | |
| green-heron | - | 3 (skeow, noisy) | - | |
| ruffed-grouse | - | - | - | 2 (wing drumming, Minnesota) |
| white-tailed-ptarmigan | - | 4 (croaks) | - | |
| burrowing-owl | - | 6 (4 coo-cooo from Texas, 2 chatter from Brazil) | - | |
| ruddy-duck, white-faced-ibis | - (silent: only noisy, unconfirmed sources) | - | - | |
| california-condor, tufted-puffin | - (silent: no licensed recording exists) | - | - | |

The last three (added 2026-12-11 for the merge into Real World Asset Pack, which dropped AmbientsBird) come from iNaturalist
research-grade observations, CC0 or CC BY 4.0: sources.json names them `inaturalist:<sound id>`, their sources-meta.json entry
(observation page, audioUrl) was written when they were chosen, and fetch.js checks the licence again on the observation's API
record before downloading. Commons had nothing usable for them, xeno-canto's are mostly NC. Quiet sources needed 30-45 dB of
gain, so varied thrush song2/song4, saw-whet song3 and jay call3 keep some background hiss; none of the jay clips is from Oregon.

The 27 West Coast species (added 2026-12-12): Commons XC recordings (CC BY-SA) and iNaturalist research-grade sounds (CC0 / CC BY 4.0), same pipeline as above. Weak spots: the Brewer's blackbird songs and Eurasian collared dove coos are low and noisy, the mountain quail clips (iNaturalist, CC0) are faint, the California gull clips are cut from a colony recording, the California quail `alarm` clips are rapid pulse series (a pit-pit alarm, species not confirmed by ear) and its single `call` is a faint call note rather than a clear chi-CA-go, the towhee clips are bare chink notes. Brown pelican has no voice clip; wild turkey gobbles and roadrunner coos are from CC0/public-domain sources. Many sources are not from the West Coast (Midwest, South Dakota, Wisconsin, Berlin starling).

The 22 species added 2026-12-15 (previously silent) all come from iNaturalist research-grade sounds (CC0 / CC BY), found with
`inat-search.js` (list candidates; `--add <key> <soundId> <obsId>` writes the sources.json / sources-meta.json entries) and downloaded by
`fetch.js`; clips were picked by spectrogram/SNR, not by ear, so check weak ones in game. Western bluebird got clips on 2026-12-16 from better recordings (the first four candidates were faint) and Brandt's cormorant (the single licensed sound is wind/noise only) stay silent; brown pelican stays silent
by design. The double-crested cormorant clips are low grunts from a single noisy source, kept to two.

**Still missing:** varied thrush call, saw-whet owl call/alarm. Also missing: red-tailed hawk song/alarm, owl call/alarm, crow song, robin and junco alarm, hummingbird wing-hum
recording (the synthesized `hum` wing sound covers it), heron wingbeat and mallard take-off whistle recordings (synthesized
`flap-large` / `whistle` cover them), turkey-vulture song/call.

**Caveats:** most sources are Midwest/California recordings (only the great horned owl source XC156403 is from Oregon, and it
was too quiet to use; clips come from Minnesota/Ohio birds), so regional dialect differs. The turkey-vulture source does not state
the vocalisation; the clip is a broadband burst judged from the spectrogram. The hummingbird chip/squeak clips are noisy (high
denoise). Rejected: the junco 109855 Oregon-group file and chickadee `201947598` (CC0) for being too noisy to cut clean clips;
`Screaming Hawk.wav` (species unverified); the Steller's jay XC110259 (very noisy); owl XC156403 (hoots barely above the noise).


**2026-12-16 clean-up:** snow goose, western tanager, double-crested cormorant, great egret call2 and pied-billed grebe call1 were re-cut from stronger iNaturalist recordings (SNR proxy up from ~5-12 dB to ~25-38 dB), with low-pass added for cormorant, grebe, pheasant and tanager to remove amplified hiss. Brown pelican has no CC0/CC BY/CC BY-SA sounds on iNaturalist and stays silent.
