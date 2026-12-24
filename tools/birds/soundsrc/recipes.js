// Cut list. Each entry: species code, kind (song|call|alarm|drum), source key (sources.json), t0/t1 seconds in the original,
// hp = high-pass Hz, optional lp, denoise (afftdn nr dB, 0 = off), note (shown in credits). Order = variant number per kind.
const R = [];
const add = (code, kind, src, t0, t1, o = {}) => R.push({ code, kind, src, t0, t1, ...o });

// ---- American robin: song = clear caroled phrases; call = tut/peek series
add('american-robin', 'song', 'robin132864', 152.0, 154.0, { hp: 1000, note: 'song phrase' });
add('american-robin', 'song', 'robin132864', 161.1, 163.7, { hp: 1000, note: 'song phrase' });
add('american-robin', 'song', 'robin132864', 166.6, 169.8, { hp: 1000, note: 'song phrase' });
add('american-robin', 'call', 'robin128490', 6.9, 10.7, { hp: 1000, note: 'tut/peek call series' });

// ---- Dark-eyed junco: song = dry trill (~5 kHz); call = Oregon-group smacks / twitters
add('dark-eyed-junco', 'song', 'junco142588', 11.15, 12.7, { hp: 1800, note: 'trill' });
add('dark-eyed-junco', 'song', 'junco142588', 7.35, 9.1, { hp: 1800, note: 'trill' });
add('dark-eyed-junco', 'song', 'junco142588', 1.2, 2.8, { hp: 1800, note: 'trill' });
add('dark-eyed-junco', 'call', 'junco110975', 1.0, 3.9, { hp: 1500, note: 'Oregon-group call series' });

// ---- Black-capped chickadee: song = fee-bee; call = chick-a-dee; alarm = scolding dee series
add('black-capped-chickadee', 'song', 'chick70185', 10.0, 11.2, { hp: 1500, note: 'fee-bee song' });
add('black-capped-chickadee', 'song', 'chick70185', 2.75, 3.9, { hp: 1500, note: 'fee-bee song' });
add('black-capped-chickadee', 'song', 'chick70185', 17.75, 18.9, { hp: 1500, note: 'fee-bee song' });
add('black-capped-chickadee', 'call', 'chick114086', 14.45, 15.75, { hp: 1500, note: 'chick-a-dee call' });
add('black-capped-chickadee', 'call', 'chick114086', 30.05, 32.0, { hp: 1500, note: 'chick-a-dee call' });
add('black-capped-chickadee', 'call', 'chick114086', 45.7, 47.0, { hp: 1500, note: 'chick-a-dee call' });
add('black-capped-chickadee', 'alarm', 'chick86760', 3.9, 5.4, { hp: 1500, note: 'scolding' });
add('black-capped-chickadee', 'alarm', 'chick86760', 5.95, 8.55, { hp: 1500, note: 'scolding' });

// ---- Steller's jay: shaak series = alarm; rattle / shook call = call (no real song)
add('stellers-jay', 'alarm', 'steller109653', 1.6, 4.9, { hp: 400, denoise: 14, note: 'shaack series' });
add('stellers-jay', 'alarm', 'steller109653', 4.8, 8.8, { hp: 400, denoise: 14, note: 'shaack series' });
add('stellers-jay', 'call', 'steller109654', 1.75, 3.3, { hp: 400, denoise: 12, note: 'rattle call' });
add('stellers-jay', 'call', 'steller109653', 33.2, 36.5, { hp: 400, denoise: 14, note: 'shaack call and softer notes' });

// ---- American crow: caw series
add('american-crow', 'call', 'crow69128', 0.45, 3.5, { hp: 250, note: 'caw series' });
add('american-crow', 'call', 'crow80525', 0.5, 2.1, { hp: 250, note: 'caws' });
add('american-crow', 'call', 'crow112829', 14.6, 17.4, { hp: 250, note: 'caw series' });
add('american-crow', 'alarm', 'crow80525', 15.9, 19.3, { hp: 250, note: 'rapid caw series' });

// ---- Red-tailed hawk: scream (kee-eeer)
add('red-tailed-hawk', 'call', 'hawk71575', 0.4, 1.75, { hp: 700, note: 'scream' });

// ---- Great horned owl: hoot phrases (territorial song)
add('great-horned-owl', 'song', 'owl450919', 2.2, 5.5, { hp: 70, denoise: 8, note: 'hoot phrase' });
add('great-horned-owl', 'song', 'owl428421', 0.9, 3.9, { hp: 70, denoise: 8, note: 'hoot phrase' });
add('great-horned-owl', 'song', 'owl428421', 85.5, 88.5, { hp: 70, denoise: 8, note: 'hoot phrase' });

// ---- Western meadowlark: flute-like song
add('western-meadowlark', 'song', 'meadow104524', 1.7, 3.3, { hp: 1000, note: 'song' });
add('western-meadowlark', 'song', 'meadow104524', 27.0, 28.7, { hp: 1000, note: 'song' });
add('western-meadowlark', 'song', 'meadow76505', 1.6, 3.2, { hp: 1000, note: 'song' });
add('western-meadowlark', 'song', 'meadow76505', 19.9, 21.2, { hp: 1000, note: 'song' });

// ---- Spotted towhee: buzzy trill song, mew call
add('spotted-towhee', 'song', 'towhee104528', 11.75, 13.25, { hp: 1200, note: 'song' });
add('spotted-towhee', 'song', 'towhee104528', 16.2, 17.7, { hp: 1200, note: 'song' });
add('spotted-towhee', 'song', 'towhee104528', 55.4, 56.95, { hp: 1200, note: 'song' });
add('spotted-towhee', 'call', 'towhee109660', 58.8, 59.7, { hp: 1000, note: 'mew call' });
add('spotted-towhee', 'call', 'towhee109660', 20.95, 21.9, { hp: 1000, note: 'mew call' });
add('spotted-towhee', 'call', 'towhee109660', 51.5, 52.4, { hp: 1000, note: 'mew call' });

// ---- Northern flicker: wicka series (call) and drumming roll
add('northern-flicker', 'call', 'flicker254591', 14.85, 18.65, { hp: 500, denoise: 12, note: 'wicka-wicka call series' });
add('northern-flicker', 'call', 'flicker254591', 28.6, 32.0, { hp: 500, denoise: 12, note: 'wicka-wicka call series' });
add('northern-flicker', 'call', 'flicker254591', 81.3, 83.5, { hp: 500, denoise: 12, note: 'wicka call series' });
add('northern-flicker', 'drum', 'flicker254591', 49.9, 50.9, { hp: 120, denoise: 10, fadeOut: 0.06, note: 'drumming roll on a dead tree' });

// ---- Mallard: quack series
add('mallard', 'call', 'mallard62258', 1.05, 2.7, { hp: 250, note: 'quacks' });
add('mallard', 'call', 'mallard112828', 6.7, 8.9, { hp: 250, note: 'quack series' });
add('mallard', 'call', 'mallard112828', 2.0, 4.75, { hp: 250, note: 'quacks' });
add('mallard', 'call', 'mallard112828', 11.75, 14.0, { hp: 250, note: 'quacks' });

// ---- Great blue heron: croak
add('great-blue-heron', 'call', 'heron1', 0.05, 2.65, { hp: 150, note: 'croak' });

// ---- Anna's hummingbird: chip bursts and dive-display squeaks (same display recording), male song
add('annas-hummingbird', 'song', 'hummer109852', 21.55, 24.95, { hp: 2500, denoise: 14, note: 'male song' });
add('annas-hummingbird', 'call', 'hummer109651', 8.2, 9.0, { hp: 2500, denoise: 14, note: 'chip' });
add('annas-hummingbird', 'call', 'hummer109651', 10.15, 10.7, { hp: 2500, denoise: 14, note: 'chip' });
add('annas-hummingbird', 'alarm', 'hummer109651', 7.0, 7.9, { hp: 2500, denoise: 14, note: 'dive-display squeak' });
add('annas-hummingbird', 'alarm', 'hummer109651', 11.7, 12.5, { hp: 2500, denoise: 14, note: 'dive-display squeak' });

// ---- Turkey vulture: broadband hiss burst (vocalisation type of the source is not stated; judged from the spectrogram)
add('turkey-vulture', 'alarm', 'vulture1', 2.1, 3.4, { hp: 300, denoise: 6, note: 'hiss burst' });

// ---- Ruby-crowned kinglet: call/song notes
add('ruby-crowned-kinglet', 'call', 'kinglet131366', 3.9, 6.0, { hp: 2000, denoise: 12, note: 'notes' });

// ---- Swainson's thrush: spiralling song
add('swainsons-thrush', 'song', 'swainson142624', 0.7, 2.05, { hp: 1200, note: 'song phrase' });
add('swainsons-thrush', 'song', 'swainson142624', 4.95, 6.3, { hp: 1200, note: 'song phrase' });
add('swainsons-thrush', 'song', 'swainson142624', 9.4, 11.0, { hp: 1200, note: 'song phrase' });

// ---- Red-winged blackbird: conk-la-ree
add('red-winged-blackbird', 'song', 'rwbl82755', 0.0, 1.5, { hp: 1200, note: 'conk-la-ree' });
add('red-winged-blackbird', 'song', 'rwbl82755', 8.55, 9.85, { hp: 1200, note: 'conk-la-ree' });
add('red-winged-blackbird', 'song', 'rwbl82755', 25.85, 27.8, { hp: 1200, note: 'conk-la-ree' });

// ---- Varied thrush, northern saw-whet owl, Canada jay: iNaturalist research-grade observations (CC0 / CC BY 4.0),
// found 2026-12-11; Commons had nothing usable. Quiet sources: varied thrush song2/4, saw-whet song3 and jay call3 keep some hiss.
add('varied-thrush', 'song', 'inat1944366', 0.85, 2.4, { hp: 1500, denoise: 12, note: 'buzzy whistle note' });
add('varied-thrush', 'song', 'inat444237', 5.8, 7.3, { hp: 1500, denoise: 12, note: 'buzzy whistle note' });
add('varied-thrush', 'song', 'inat1913189', 8.8, 10.3, { hp: 1500, denoise: 12, note: 'whistle note' });
add('varied-thrush', 'song', 'inat444237', 13.3, 14.75, { hp: 1500, denoise: 12, note: 'buzzy whistle note' });
add('varied-thrush', 'song', 'inat380300', 2.7, 4.45, { hp: 1500, denoise: 12, note: 'buzzy whistle note' });
add('northern-saw-whet-owl', 'song', 'inat1345445', 1, 4.2, { hp: 500, denoise: 10, note: 'toot series' });
add('northern-saw-whet-owl', 'song', 'inat882309', 0.9, 4, { hp: 500, denoise: 10, note: 'toot series' });
add('northern-saw-whet-owl', 'song', 'inat1761042', 1, 4.2, { hp: 500, denoise: 10, note: 'toot series' });
add('canada-jay', 'call', 'inat1812057', 0.3, 3.2, { hp: 700, denoise: 10, note: 'whistled calls' });
add('canada-jay', 'call', 'inat1812057', 4, 7.2, { hp: 700, denoise: 10, note: 'whistled calls' });
add('canada-jay', 'call', 'inat1717868', 0, 4.4, { hp: 700, denoise: 10, note: 'call notes' });
add('canada-jay', 'alarm', 'inat1595657', 2, 4.5, { hp: 600, denoise: 10, note: 'chatter' });
add('canada-jay', 'alarm', 'inat1595657', 4.9, 6.9, { hp: 600, denoise: 10, note: 'chatter' });

// ---- West coast species added 2026-12-12 (27 species for Real World Asset Pack). Commons XC recordings (CC BY-SA) and
// iNaturalist research-grade sounds (CC0 / CC BY 4.0).
// Song sparrow: song
add('song-sparrow', 'song', 'songsp142621', 1.9, 5.3, { hp: 1200, note: 'song' });
add('song-sparrow', 'song', 'songsp142621', 14.3, 17.6, { hp: 1200, note: 'song' });
add('song-sparrow', 'song', 'songsp78060', 1.4, 4.7, { hp: 1200, note: 'song' });
// Chestnut-backed chickadee: hoarse chick-a-dee calls
add('chestnut-backed-chickadee', 'call', 'inat313158', 2.3, 3.5, { hp: 1500, denoise: 10, note: 'tsick-zee call' });
add('chestnut-backed-chickadee', 'call', 'inat313158', 7.9, 9.1, { hp: 1500, denoise: 10, note: 'tsick-zee call' });
add('chestnut-backed-chickadee', 'call', 'inat313158', 22.9, 24.1, { hp: 1500, denoise: 10, note: 'tsick-zee call' });
// House finch: warbling song
add('house-finch', 'song', 'hofi99546', 8.9, 11.0, { hp: 1500, note: 'warbling song' });
add('house-finch', 'song', 'hofi99546', 12.0, 14.5, { hp: 1500, note: 'warbling song' });
add('house-finch', 'song', 'hofi124078', 4.6, 7.8, { hp: 1500, note: 'warbling song' });
// Brewer's blackbird: wheezy ksh-eee song, clack call
add('brewers-blackbird', 'song', 'inat1829311', 39.3, 41.0, { hp: 1000, denoise: 10, note: 'wheezy song' });
add('brewers-blackbird', 'song', 'inat1829311', 52.0, 53.6, { hp: 1000, denoise: 10, note: 'wheezy song' });
add('brewers-blackbird', 'song', 'inat1829311', 56.6, 58.2, { hp: 1000, denoise: 10, note: 'wheezy song' });
add('brewers-blackbird', 'call', 'inat1829311', 40.6, 42.8, { hp: 800, denoise: 10, note: 'chack calls' });
// European starling: varied song, wheezy call
add('european-starling', 'song', 'stl1', 3.8, 6.9, { hp: 1000, note: 'whistles and slides' });
add('european-starling', 'song', 'stl1', 8.0, 11.3, { hp: 1000, note: 'mixed phrases' });
add('european-starling', 'song', 'stl1', 16.0, 19.0, { hp: 1000, note: 'click rattle and whistles' });
add('european-starling', 'call', 'stl1', 0.8, 3.7, { hp: 1000, note: 'wheeze and whistles' });
// Yellow-billed magpie: kyah calls
add('yellow-billed-magpie', 'call', 'inat777357', 0.5, 1.6, { hp: 800, denoise: 10, note: 'kyah calls' });
add('yellow-billed-magpie', 'call', 'inat777357', 7.6, 9.0, { hp: 800, denoise: 10, note: 'kyah series' });
add('yellow-billed-magpie', 'call', 'inat777357', 15.1, 16.4, { hp: 800, denoise: 10, note: 'kyah calls' });
// Gulls: long calls
add('glaucous-winged-gull', 'call', 'inat568208', 0.0, 2.8, { hp: 300, note: 'long call' });
add('california-gull', 'call', 'inat6921', 14.2, 16.4, { hp: 400, denoise: 8, note: 'long call (colony)' });
add('california-gull', 'call', 'inat6921', 7.0, 9.2, { hp: 400, denoise: 8, note: 'keow calls (colony)' });
// Gambel's quail: call notes
add('gambels-quail', 'call', 'inat700526', 1.9, 3.0, { hp: 700, denoise: 8, note: 'call note' });
add('gambels-quail', 'call', 'inat926317', 7.1, 8.3, { hp: 700, denoise: 8, note: 'call note' });
// Greater roadrunner: descending coo
add('greater-roadrunner', 'song', 'inat1383367', 8.4, 12.2, { hp: 150, note: 'descending coo' });
add('greater-roadrunner', 'song', 'inat1383367', 33.9, 36.9, { hp: 150, note: 'descending coo' });

// Bald eagle: chatter (Yellowstone sound library, public domain)
add('bald-eagle', 'call', 'eagle002', 4.0, 7.6, { hp: 800, note: 'chatter call' });
add('bald-eagle', 'call', 'eagle002', 24.8, 27.9, { hp: 800, note: 'chatter call' });
add('bald-eagle', 'call', 'eagle002', 47.9, 50.5, { hp: 800, note: 'chatter call' });
// Canada goose: honks
add('canada-goose', 'call', 'goose62259', 7.9, 9.4, { hp: 300, note: 'honks' });
add('canada-goose', 'call', 'goose62259', 22.8, 24.8, { hp: 300, note: 'honks' });
add('canada-goose', 'call', 'goose62259', 28.3, 29.9, { hp: 300, note: 'honks' });
// California scrub-jay: rasping calls
add('california-scrub-jay', 'call', 'scrubjay110976', 0.2, 2.2, { hp: 500, denoise: 10, note: 'rasping call' });
add('california-scrub-jay', 'call', 'scrubjay110976', 2.1, 4.1, { hp: 500, denoise: 10, note: 'rasping call' });
add('california-scrub-jay', 'call', 'scrubjay2014', 0.5, 2.1, { hp: 500, denoise: 10, note: 'rasping call' });
add('california-scrub-jay', 'call', 'scrubjay2014', 3.7, 5.5, { hp: 500, denoise: 10, note: 'rasping call' });
// Common raven: croaks
add('common-raven', 'call', 'raven139573', 13.6, 16.8, { hp: 150, note: 'croaks' });
add('common-raven', 'call', 'raven139573', 20.2, 23.5, { hp: 150, note: 'croaks' });
add('common-raven', 'call', 'raven110257', 45.0, 49.0, { hp: 150, denoise: 12, note: 'croaks' });

// Acorn woodpecker: waka-waka calls
add('acorn-woodpecker', 'call', 'acwo110258', 0.2, 2.8, { hp: 500, note: 'waka-waka call' });
add('acorn-woodpecker', 'call', 'acwo110258', 3.8, 6.6, { hp: 500, note: 'waka-waka call' });
add('acorn-woodpecker', 'call', 'acwo110258', 10.4, 13.4, { hp: 500, note: 'waka-waka call' });
// California towhee: metallic chink calls
add('california-towhee', 'call', 'calt110260', 0.0, 2.6, { hp: 1200, denoise: 10, note: 'chink calls' });
add('california-towhee', 'call', 'calt110260', 3.7, 7.6, { hp: 1200, denoise: 10, note: 'chink calls' });
add('california-towhee', 'call', 'calt110260', 25.8, 28.9, { hp: 1200, denoise: 10, note: 'chink calls' });

// Bushtit: high trilled contact calls
add('bushtit', 'call', 'bushtit109666', 0.9, 2.5, { hp: 2500, denoise: 12, note: 'trilled contact calls' });
add('bushtit', 'call', 'bushtit109666', 4.8, 6.4, { hp: 2500, denoise: 12, note: 'contact calls' });
// Western gull: kak-kak calls (National Park Service, public domain)
add('western-gull', 'call', 'wegu1', 0.2, 3.4, { hp: 300, denoise: 8, note: 'kak calls' });
// Barn swallow: twittering song ending in a rattle
add('barn-swallow', 'song', 'bars254488', 2.8, 6.8, { hp: 1500, note: 'twittering song with rattle' });
add('barn-swallow', 'song', 'bars254488', 35.8, 39.8, { hp: 1500, note: 'twittering song with rattle' });
add('barn-swallow', 'song', 'bars83449', 14.0, 17.3, { hp: 1500, note: 'twittering song with rattle' });

// Cliff swallow: descending churr calls
add('cliff-swallow', 'call', 'clsw254492', 1.8, 5.3, { hp: 1500, note: 'churr calls' });
add('cliff-swallow', 'call', 'clsw254492', 5.0, 8.4, { hp: 1500, note: 'churr calls' });
add('cliff-swallow', 'call', 'clsw254492', 43.8, 47.5, { hp: 1500, note: 'churr calls' });

// Mourning dove: coos
add('mourning-dove', 'song', 'modo128006', 1.4, 3.4, { hp: 300, denoise: 8, note: 'coo' });
add('mourning-dove', 'song', 'modo128006', 6.0, 7.8, { hp: 300, denoise: 8, note: 'coo' });
add('mourning-dove', 'song', 'modo128006', 9.8, 12.3, { hp: 300, denoise: 8, note: 'coo series' });
// Eurasian collared dove: coo-COO-coo
add('eurasian-collared-dove', 'song', 'eucd82758', 2.1, 4.9, { hp: 150, denoise: 8, note: 'coo-COO-coo' });
add('eurasian-collared-dove', 'song', 'eucd82758', 6.9, 9.6, { hp: 150, denoise: 8, note: 'coo-COO-coo' });
add('eurasian-collared-dove', 'song', 'eucd82758', 10.9, 13.4, { hp: 150, denoise: 8, note: 'coo-COO-coo' });
// California quail: call notes and pit-pit pulse series
add('california-quail', 'call', 'caqu109664', 4.9, 7.0, { hp: 500, denoise: 10, note: 'call notes' });
add('california-quail', 'alarm', 'caqu109825', 1.8, 4.2, { hp: 1500, denoise: 8, note: 'pulse series' });
add('california-quail', 'alarm', 'caqu109825', 32.0, 34.3, { hp: 1500, denoise: 8, note: 'pulse series' });
// Mountain quail: low call
add('mountain-quail', 'call', 'inat81550', 2.0, 3.4, { hp: 250, denoise: 12, note: 'low call note' });
add('mountain-quail', 'call', 'inat81550', 11.8, 13.1, { hp: 250, denoise: 12, note: 'low call note' });

// Wild turkey: gobbles (Gobbler.ogg is public domain)
add('wild-turkey', 'call', 'witu1', 4.0, 5.8, { hp: 150, denoise: 6, note: 'gobble' });
add('wild-turkey', 'call', 'witu1', 8.3, 10.4, { hp: 150, denoise: 6, note: 'gobble' });
add('wild-turkey', 'call', 'witu136045', 74.8, 76.7, { hp: 150, denoise: 8, note: 'gobble' });
add('wild-turkey', 'call', 'witu136045', 158.3, 159.8, { hp: 150, denoise: 8, note: 'gobble' });

// American kestrel: klee-klee-klee
add('american-kestrel', 'call', 'kest254589', 0.7, 3.4, { hp: 1500, note: 'klee-klee-klee' });
add('american-kestrel', 'call', 'kest254589', 21.6, 24.6, { hp: 1500, note: 'klee-klee-klee' });
add('american-kestrel', 'call', 'kest254588', 59.8, 63.2, { hp: 1500, note: 'klee-klee-klee' });

// ---- 2026-12-14 batch: white-crowned sparrow, cedar waxwing, American goldfinch, pintail, magpie, pileated, crane, killdeer, kingfisher
add('white-crowned-sparrow', 'song', 'wcsp99572', 37.3, 39.6, { hp: 1800, note: 'whistle + buzzy trill song' });
add('white-crowned-sparrow', 'song', 'wcsp99572', 49.6, 51.9, { hp: 1800, note: 'whistle + buzzy trill song' });
add('white-crowned-sparrow', 'song', 'wcsp565001', 0.5, 4.0, { hp: 1800, note: 'song' });
add('white-crowned-sparrow', 'call', 'wcsp565001', 11.6, 12.9, { hp: 1800, note: 'sweeping calls' });
add('cedar-waxwing', 'call', 'cewa107623', 0.45, 1.7, { hp: 3000, note: 'high thin sree trills' });
add('cedar-waxwing', 'call', 'cewa107623', 3.9, 5.1, { hp: 3000, note: 'sree trills' });
add('cedar-waxwing', 'call', 'cewa86750', 0.75, 1.45, { hp: 3000, note: 'sree trills' });
add('american-goldfinch', 'song', 'amgo131637', 74.6, 76.9, { hp: 1500, note: 'warbling song' });
add('american-goldfinch', 'song', 'amgo131637', 151.95, 154.3, { hp: 1500, note: 'warbling song' });
add('american-goldfinch', 'song', 'amgo131637', 67.6, 69.9, { hp: 1500, note: 'warbling song' });
add('american-goldfinch', 'call', 'amgo124312', 42.9, 44.7, { hp: 1500, note: 'per-chic-o-ree flight calls' });
add('american-goldfinch', 'call', 'amgo124312', 49.7, 50.7, { hp: 1500, note: 'flight calls' });
add('northern-pintail', 'call', 'nopi543138', 0.0, 4.39, { hp: 300, denoise: 8, note: 'drake whistles' });
add('northern-pintail', 'call', 'nopi1', 0.0, 0.9, { hp: 300, denoise: 8, note: 'call' });
add('black-billed-magpie', 'call', 'bbma254489', 1.4, 3.7, { hp: 600, denoise: 8, note: 'chatter' });
add('black-billed-magpie', 'call', 'bbma254489', 5.5, 6.9, { hp: 600, denoise: 8, note: 'chatter' });
add('black-billed-magpie', 'alarm', 'bbma254491', 127.3, 129.35, { hp: 600, denoise: 8, note: 'harsh chatter' });
add('black-billed-magpie', 'alarm', 'bbma254491', 132.1, 134.5, { hp: 600, denoise: 8, note: 'harsh chatter' });
add('pileated-woodpecker', 'call', 'pilw71727', 2.8, 4.3, { hp: 400, denoise: 8, note: 'wuk-wuk call' });
add('pileated-woodpecker', 'call', 'pilw61518', 1.7, 3.4, { hp: 400, denoise: 8, note: 'wuk-wuk call' });
add('sandhill-crane', 'call', 'sacr111491', 0.55, 1.2, { hp: 400, denoise: 8, note: 'rolling bugle' });
add('sandhill-crane', 'call', 'sacr111491', 2.35, 3.3, { hp: 400, denoise: 8, note: 'rolling bugle' });
add('sandhill-crane', 'call', 'sacr111491', 6.95, 7.95, { hp: 400, denoise: 8, note: 'rolling bugle' });
add('killdeer', 'call', 'kill_ys1', 40.3, 43.8, { hp: 1500, note: 'kill-deer / dee-dee calls' });
add('killdeer', 'alarm', 'kill62728', 8.4, 11.0, { hp: 1500, note: 'alarm trill series' });
add('killdeer', 'call', 'kill62728', 0.65, 1.35, { hp: 1500, note: 'dee call' });
add('belted-kingfisher', 'call', 'kfis132873', 47.0, 50.9, { hp: 800, denoise: 8, note: 'dry rattle' });
add('belted-kingfisher', 'call', 'kfis132870', 30.0, 33.5, { hp: 800, denoise: 8, note: 'dry rattle' });
add('belted-kingfisher', 'call', 'kfis132873', 42.85, 45.1, { hp: 800, denoise: 8, note: 'dry rattle' });


// ---- 2026-12-15 batch: the species that had no voices (iNaturalist research-grade sounds, CC0 / CC BY; see sources.json)
add('american-coot', 'call', 'amco1829969', 7.55, 8.85, { hp: 300, denoise: 8, note: 'grunt calls' });
add('american-coot', 'call', 'amco1829969', 5.3, 5.95, { hp: 300, denoise: 8, note: 'grunt call' });
add('american-coot', 'call', 'amco1829969', 10.2, 10.75, { hp: 300, denoise: 8, note: 'grunt call' });
add('american-dipper', 'call', 'dipper372709', 7.5, 8.1, { hp: 1500, denoise: 12, note: 'zeet call' });
add('american-dipper', 'call', 'dipper372709', 14.1, 15.0, { hp: 1500, denoise: 12, note: 'call' });
add('american-dipper', 'call', 'dipper372709', 29.15, 30.0, { hp: 1500, denoise: 12, note: 'zeet call' });
add('american-wigeon', 'call', 'amwi2219666', 3.0, 6.0, { hp: 700, denoise: 8, note: 'whistled whew calls' });
add('american-wigeon', 'call', 'amwi2219666', 18.6, 21.0, { hp: 700, denoise: 8, note: 'whistled whew calls' });
add('american-wigeon', 'call', 'amwi2219666', 6.2, 9.0, { hp: 700, denoise: 8, note: 'whistled whew calls' });
add('barn-owl', 'call', 'bnow1268995', 1.0, 2.3, { hp: 500, denoise: 8, note: 'screech' });
add('barn-owl', 'call', 'bnow1268995', 5.9, 7.3, { hp: 500, denoise: 8, note: 'screech' });
add('barn-owl', 'call', 'bnow166525', 0.8, 1.9, { hp: 500, denoise: 8, note: 'screech' });
add('black-oystercatcher', 'call', 'bloy1310096', 21.3, 21.9, { hp: 1200, denoise: 8, note: 'piping whistle' });
add('black-oystercatcher', 'call', 'bloy1310096', 18.95, 19.5, { hp: 1200, denoise: 8, note: 'piping whistle' });
add('black-oystercatcher', 'call', 'bloy514979', 10.0, 11.1, { hp: 1200, denoise: 8, note: 'piping whistles' });
add('black-phoebe', 'song', 'blph505713', 1.0, 1.9, { hp: 1500, denoise: 8, note: 'fee-bee song' });
add('black-phoebe', 'song', 'blph505713', 5.0, 5.9, { hp: 1500, denoise: 8, note: 'fee-bee song' });
add('black-phoebe', 'call', 'blph335404', 8.3, 9.0, { hp: 2500, denoise: 8, note: 'chip calls' });
add('black-phoebe', 'call', 'blph335404', 10.5, 11.1, { hp: 2500, denoise: 8, note: 'chip calls' });
add('black-phoebe', 'call', 'blph335404', 12.4, 13.0, { hp: 2500, denoise: 8, note: 'chip calls' });
add('clarks-nutcracker', 'call', 'clnu371504', 4.4, 5.5, { hp: 600, denoise: 8, note: 'kraaa call' });
add('clarks-nutcracker', 'call', 'clnu371504', 6.4, 7.5, { hp: 600, denoise: 8, note: 'kraaa call' });
add('clarks-nutcracker', 'call', 'clnu371504', 10.1, 11.15, { hp: 600, denoise: 8, note: 'kraaa call' });
add('common-loon', 'call', 'loon1717869', 5.6, 8.6, { hp: 250, denoise: 8, note: 'wail' });
add('common-loon', 'call', 'loon1717869', 12.7, 15.3, { hp: 250, denoise: 8, note: 'wail' });
add('common-loon', 'call', 'loon2082125', 22.7, 25.7, { hp: 250, denoise: 8, note: 'tremolo/wail' });
add('golden-crowned-sparrow', 'song', 'gcsp163502', 1.0, 2.1, { hp: 1800, denoise: 8, note: 'oh-dear-me whistle' });
add('golden-crowned-sparrow', 'song', 'gcsp163502', 14.8, 16.1, { hp: 1800, denoise: 8, note: 'oh-dear-me whistle' });
add('golden-crowned-sparrow', 'song', 'gcsp542907', 9.0, 10.5, { hp: 1800, denoise: 8, note: 'oh-dear-me whistle' });
add('double-crested-cormorant', 'call', 'dcco522707', 3.3, 3.9, { hp: 120, lp: 3500, denoise: 8, note: 'grunt (replaced noisy source 2026-12-16)' });
add('double-crested-cormorant', 'call', 'dcco522707', 12.45, 13.0, { hp: 120, lp: 3500, denoise: 8, note: 'grunt' });
add('double-crested-cormorant', 'call', 'dcco522707', 16.2, 17.6, { hp: 120, lp: 3500, denoise: 8, note: 'grunts' });
add('great-egret', 'call', 'greg6922', 0.0, 1.5, { hp: 250, denoise: 8, note: 'croak' });
add('great-egret', 'call', 'greg1542806', 9.45, 10.5, { hp: 250, denoise: 8, note: 'croak (replaced noisy source 2026-12-16)' });
add('green-winged-teal', 'call', 'gwte344309', 14.4, 15.4, { hp: 1000, denoise: 8, note: 'whistle' });
add('green-winged-teal', 'call', 'gwte344309', 8.0, 8.9, { hp: 1000, denoise: 8, note: 'whistle' });
add('green-winged-teal', 'call', 'gwte344309', 10.0, 10.9, { hp: 1000, denoise: 8, note: 'whistle' });
add('northern-mockingbird', 'song', 'mock1378853', 23.6, 25.0, { hp: 1200, denoise: 6, note: 'phrase series' });
add('northern-mockingbird', 'song', 'mock1378853', 25.8, 27.5, { hp: 1200, denoise: 6, note: 'phrase series' });
add('northern-mockingbird', 'song', 'mock1378853', 29.2, 30.5, { hp: 1200, denoise: 6, note: 'phrase series' });
add('osprey', 'call', 'osprey316201', 7.55, 10.6, { hp: 1500, denoise: 8, note: 'whistled chirps' });
add('osprey', 'call', 'osprey319282', 10.65, 13.8, { hp: 1500, denoise: 8, note: 'whistled chirps' });
add('osprey', 'call', 'osprey433774', 1.0, 2.7, { hp: 1500, denoise: 8, note: 'whistled chirps' });
add('pied-billed-grebe', 'call', 'pbgr211250', 0.7, 3.3, { hp: 400, lp: 5500, denoise: 8, note: 'cow-cow call series (replaced noisy source 2026-12-16)' });
add('pied-billed-grebe', 'call', 'pbgr1717870', 2.9, 4.1, { hp: 400, denoise: 8, note: 'call' });
add('pied-billed-grebe', 'call', 'pbgr1717870', 10.4, 11.0, { hp: 400, denoise: 8, note: 'call' });
add('ring-necked-pheasant', 'call', 'rnph1854362', 5.5, 7.5, { hp: 400, lp: 4500, denoise: 8, note: 'crowing call' });
add('ring-necked-pheasant', 'call', 'rnph1854362', 1.0, 1.8, { hp: 400, lp: 4500, denoise: 8, note: 'call' });
add('rufous-hummingbird', 'call', 'ruhu2075611', 2.4, 3.1, { hp: 3500, denoise: 8, note: 'chips' });
add('rufous-hummingbird', 'call', 'ruhu2075611', 9.35, 11.55, { hp: 3500, denoise: 8, note: 'chip series' });
add('rufous-hummingbird', 'call', 'ruhu2075611', 4.2, 4.7, { hp: 3500, denoise: 8, note: 'chip' });
add('snow-goose', 'call', 'sngo355882', 4.7, 5.9, { hp: 400, denoise: 10, note: 'honks (replaced weak sources 2026-12-16)' });
add('snow-goose', 'call', 'sngo355882', 7.0, 8.4, { hp: 400, denoise: 10, note: 'honks' });
add('snow-goose', 'call', 'sngo353234', 6.2, 7.2, { hp: 400, denoise: 10, note: 'honk' });
add('snow-goose', 'call', 'sngo353234', 12.3, 12.8, { hp: 400, denoise: 10, note: 'honk' });
add('tundra-swan', 'call', 'tusw346215', 17.3, 18.0, { hp: 300, denoise: 8, note: 'whoo call' });
add('tundra-swan', 'call', 'tusw346215', 9.6, 11.2, { hp: 300, denoise: 8, note: 'whoo calls' });
add('tundra-swan', 'call', 'tusw346215', 15.95, 16.5, { hp: 300, denoise: 8, note: 'whoo call' });
add('western-grebe', 'call', 'wegr348018', 5.3, 6.5, { hp: 500, denoise: 8, note: 'creed-lick call' });
add('western-grebe', 'call', 'wegr348018', 7.4, 8.4, { hp: 500, denoise: 8, note: 'creed-lick call' });
add('western-grebe', 'call', 'wegr348018', 3.2, 4.5, { hp: 500, denoise: 8, note: 'creed-lick call' });
add('western-tanager', 'call', 'weta1511627', 0.95, 2.1, { hp: 1800, lp: 7500, denoise: 10, note: 'pit-er-ick calls (replaced quiet sources 2026-12-16)' });
add('western-tanager', 'call', 'weta273074', 0.6, 1.05, { hp: 1800, lp: 7500, denoise: 10, note: 'pit call' });
add('western-tanager', 'call', 'weta273074', 8.05, 8.45, { hp: 1800, lp: 7500, denoise: 10, note: 'pit call' });
add('western-tanager', 'call', 'weta273074', 9.7, 10.1, { hp: 1800, lp: 7500, denoise: 10, note: 'pit call' });
add('wood-duck', 'call', 'wodu2178834', 7.3, 8.0, { hp: 700, denoise: 8, note: 'oo-eek call' });
add('wood-duck', 'call', 'wodu2178834', 14.8, 15.5, { hp: 700, denoise: 8, note: 'oo-eek call' });
add('wood-duck', 'call', 'wodu2178834', 35.5, 36.3, { hp: 700, denoise: 8, note: 'oo-eek call' });

// ---- Western bluebird (added 2026-12-16): soft few / chur calls, three CC0 iNaturalist sources picked by SNR (20-30 dB)
add('western-bluebird', 'call', 'webl420347', 2.45, 3.05, { hp: 1500, denoise: 8, note: 'few call' });
add('western-bluebird', 'call', 'webl420347', 4.0, 5.1, { hp: 1500, denoise: 8, note: 'few calls' });
add('western-bluebird', 'call', 'webl420347', 6.0, 7.2, { hp: 1500, denoise: 8, note: 'few calls' });
add('western-bluebird', 'call', 'webl895697', 1.35, 2.9, { hp: 1500, denoise: 10, note: 'soft calls' });
add('western-bluebird', 'call', 'webl895697', 4.95, 6.0, { hp: 1500, denoise: 10, note: 'soft calls' });

// ---- Fauna round 2 (2026-12-21): nine more species. Cut by spectrogram only (not by ear); sources are Commons XC (CC BY-SA) and iNaturalist (CC0 / CC BY).
add('coopers-hawk', 'call', 'coop83153', 2.95, 3.5, { hp: 1000, denoise: 8, note: 'cak call' });
add('coopers-hawk', 'call', 'coop83153', 4.1, 4.65, { hp: 1000, denoise: 8, note: 'cak call' });
add('coopers-hawk', 'call', 'coop83153', 5.7, 6.3, { hp: 1000, denoise: 8, note: 'cak call' });
add('coopers-hawk', 'call', 'coop83153', 25.4, 29.2, { hp: 1000, denoise: 8, note: 'cak series' });
add('green-heron', 'call', 'grhe1028199', 0.85, 1.9, { hp: 600, denoise: 10, note: 'skeow call' });
add('green-heron', 'call', 'grhe1028199', 3.4, 4.4, { hp: 600, denoise: 10, note: 'skeow call' });
add('green-heron', 'call', 'grhe1028199', 7.75, 8.75, { hp: 600, denoise: 10, note: 'skeow call' });
add('ruffed-grouse', 'drum', 'rugr132863', 65.9, 73.8, { hp: 30, denoise: 0, fadeOut: 0.25, note: 'wing drumming, beats accelerating into a roll' });
add('ruffed-grouse', 'drum', 'rugr132868', 4.8, 11.3, { hp: 40, denoise: 0, fadeOut: 0.25, note: 'wing drumming, accelerating' });
add('white-tailed-ptarmigan', 'call', 'wtpt1594615', 0.55, 4.4, { hp: 400, denoise: 8, note: 'croaking call series' });
add('white-tailed-ptarmigan', 'call', 'wtpt1594615', 4.85, 8.0, { hp: 400, denoise: 8, note: 'croaking call series' });
add('white-tailed-ptarmigan', 'call', 'wtpt835834', 12.9, 14.3, { hp: 400, denoise: 8, note: 'croaking calls' });
add('white-tailed-ptarmigan', 'call', 'wtpt835834', 17.5, 19.0, { hp: 400, denoise: 8, note: 'croaking calls' });
add('burrowing-owl', 'call', 'buow1814861', 3.75, 4.95, { hp: 400, denoise: 6, note: 'coo-cooo call (Texas)' });
add('burrowing-owl', 'call', 'buow1814861', 6.3, 7.5, { hp: 400, denoise: 6, note: 'coo-cooo call (Texas)' });
add('burrowing-owl', 'call', 'buow1814861', 8.8, 10.1, { hp: 400, denoise: 6, note: 'coo-cooo call (Texas)' });
add('burrowing-owl', 'call', 'buow1814861', 16.3, 17.5, { hp: 400, denoise: 6, note: 'coo-cooo call (Texas)' });
add('burrowing-owl', 'call', 'buow861431', 0.35, 1.7, { hp: 500, denoise: 8, note: 'chuck / chatter call (Brazil)' });
add('burrowing-owl', 'call', 'buow861431', 6.1, 7.2, { hp: 500, denoise: 8, note: 'chuck / chatter call (Brazil)' });

module.exports = R;
