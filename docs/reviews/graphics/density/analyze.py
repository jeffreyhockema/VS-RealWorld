"""Parses the chat.txt of the density rig runs (tools/clientrig/scenarios/density-*.yaml) into tables.
python analyze.py <run dir> [<run dir> ...]   (each holds chat.txt, marks.txt)"""
import re, sys, glob, os, json, collections

NONFAUNA = re.compile(r'^(player|armorstand|drifter|shiver|bowtorn|locust|erel|strawdummy|thrownstone|thrownspear|projectile|item|chicken-hen-|trader|humanoid|boat|raft|sheep-.*-tame|butterfly|bell|bee|beemob|echochamber|eidolon|gear|pearl|sealion|seal)\b')
BUTTERFLY = re.compile(r'^(butterfly|bee|beemob)')
VANILLA_FAUNA = re.compile(r'^(bear-(black|brown|polar|sun|panda)|wolf|hyena|fox|raccoon|hare|deer|gazelle|goat|pig|sheep|chicken|rooster|moose|caribou|bighorn|boar|lion|panther|bison|eagle|bird|fish|salamander|crab|clam|oyster|snail|tortoise|turtle|lizard|snake)')

def parse(path):
    """list of (total_line, {code: n}) for every /entity count reply in chat.txt"""
    out, cur = [], None
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.rstrip('\n')
        m = re.match(r'(\d+) total entities, of which (\d+) active', line)
        if m:
            cur = (int(m.group(1)), collections.OrderedDict()); out.append(cur); continue
        if cur is not None:
            m = re.match(r'([a-z0-9_.\-:]+): (\d+)$', line)
            if m: cur[1][m.group(1)] = int(m.group(2)); continue
            if line.strip() == '' or line.startswith('#mark'): 
                if line.strip() == '': cur = None
                continue
            cur = None
    return out

def species(code):
    c = code.split(':')[-1]
    c = re.sub(r'-(adult|baby|elder|young|juvenile|male|female|kit|cub|calf|fawn|lamb|kid|piglet|chick|pup)\b', '', c)
    c = re.sub(r'-(adult|baby|elder|young|juvenile|male|female|hen|cock)\b', '', c)
    return c.strip('-')

if __name__ == '__main__' and sys.argv[1:2] != ['--report']:
    for d in sys.argv[1:]:
        res = parse(os.path.join(d, 'chat.txt'))
        print(d, len(res), 'count replies')
        for i, (t, c) in enumerate(res):
            print(i, t, len(c))


# ---- report: python analyze.py --report <scratch-density dir> > tables.md ----
AREA = 1009 * 1024 / 1e6   # km2 of the /rwprogen 18 disc (1009 columns)
# species -> (class, cooked satiety per adult, hide size or '-'), satiety from STATIC.md section 4 where it lists the species
SP = {}
def _s(names, cls, sat, hide):
    for n in names.split():
        SP[n] = (cls, sat, hide)
_s('raccoon-common fox-red opossum', 'small', 240, 'S'); _s('hare-european hare-jackblack', 'small', 560, 'S')
_s('cottontail-brush', 'small', 280, 'S'); _s('skunk-striped skunk-spotted', 'small', 240, 'S'); _s('mountainbeaver', 'small', 336, 'S')
_s('groundsquirrel', 'small', 224, 'S'); _s('chicken chicken-hen chicken-rooster', 'small', 300, '-'); _s('pondturtle', 'small', 100, '-')
_s('marmot-yellowbellied marmot-hoary', 'small', 840, 'S'); _s('cottontail-mountain cottontail-desert cottontail-snowshoe', 'small', 280, 'S')
_s('pronghorn', 'medium', 3080, 'M'); _s('horse-bay horse-dun horse-chestnut horse-black horse-grey horse-palomino horse-buckskin burro', 'large', 3640, 'L'); _s('rattlesnake-northernpacific rattlesnake horned-lizard hornedlizard-desert fencelizard-western fencelizard deserttortoise', 'small', 100, 'S'); _s('riverotter snowshoehare-summer snowshoehare-winter snowshoehare pika', 'small', 300, 'S'); _s('marten fisher', 'small', 120, 'S'); _s('coyote bobcat', 'medium', 600, 'M')
_s('beaver', 'medium', 1400, 'M'); _s('pig-eurasian', 'medium', 2520, 'M'); _s('wolf-eurasian', 'medium', 840, 'M'); _s('cougar', 'medium', 1080, 'M')
_s('goat-turdag goat-takingold goat-valais goat-angora goat-mountain', 'medium', 3360, 'M')
_s('deer-pampas deer-water deer-fallow deer-pudu deer-marsh', 'medium', 2000, 'M')
_s('deer-whitetail', 'large', 3640, 'L'); _s('deer-elk', 'large', 5600, 'L'); _s('deer-moose', 'large', 3640, 'L')
_s('sheep-bighorn sheep-mouflon sheep-bighorn-refused', 'large', 3640, 'L'); _s('bear-black', 'large', 1440, 'L'); _s('bear-brown', 'large', 1920, 'L')
# native gamebirds (realworldassets entities; poultry drop assumed 200 satiety per poultry: quail 1, grouse/pheasant/chukar 1.5, turkey 3.5; no hide)
GAMEBIRDS = 'wildturkey californiaquail mountainquail gambelsquail sootygrouse greatersagegrouse chukar ringneckedpheasant'
_s('californiaquail mountainquail gambelsquail', 'small', 200, '-'); _s('sootygrouse greatersagegrouse chukar ringneckedpheasant', 'small', 300, '-')
_s('wildturkey', 'small', 700, '-')
LEATHER = {'S': 1, 'M': 2, 'L': 3}   # vanilla barrel recipe leather.json: small hide 1, medium 2, large 3
# per-site tier targets, times the vanilla land total of the matching vanilla site (user decision 2026-12-16)
TIERS = {'rw-alsea': ('vanilla-wet', 1.25), 'rw-willamette': ('vanilla-open', 1.5), 'rw-eastdry': ('vanilla-dry', 1.0), 'rw-alpine': ('vanilla-alpine', 0.7)}
SKIP = re.compile(r'^(player|armorstand|drifter|shiver|bowtorn|locust|erel|item|trader|bell|echochamber|projectile|thrown)')
BUT = re.compile(r'^(butterfly|bee)')
FISH = re.compile(r'^fish')

def klass(sp):
    if SKIP.match(sp): return 'skip'
    if sp in GAMEBIRDS.split(): return 'small'
    if BUT.match(sp): return 'insect'
    if FISH.match(sp): return 'fish'
    if sp in SP: return SP[sp][0]
    return 'bird'   # every other code seen in these runs is one of our birds (checked by the unknown list below)

def tally(counts):
    sp = collections.Counter(); ad = collections.Counter()
    for c, n in counts.items():
        s = species(c); sp[s] += n
        if not re.search(r'-(baby|kit|cub|calf|fawn|lamb|kid|piglet|chick)\b', c): ad[s] += n
    return sp, ad

def sums(sp, ad):
    cls = collections.Counter(); sat = 0; hides = collections.Counter()
    for s, n in sp.items():
        cls[klass(s)] += n
    for s, n in ad.items():
        if s in SP:
            sat += n * SP[s][1]
            if SP[s][2] != '-': hides[SP[s][2]] += n
    return cls, sat, hides

def leather(hides):
    return sum(LEATHER[k] * v for k, v in hides.items())

def gamebirds(sp):
    return sum(n for s, n in sp.items() if s in GAMEBIRDS.split())

def fauna_in_view(counts):
    sp, _ = tally(counts)
    land = sum(n for s, n in sp.items() if klass(s) in ('small', 'medium', 'large'))
    allf = sum(n for s, n in sp.items() if klass(s) in ('small', 'medium', 'large', 'fish', 'bird'))
    return land, allf

if __name__ == '__main__' and sys.argv[1:2] == ['--report']:
    # every job directory present under the given scratch dir; refill series only where the run has one (16 count replies)
    R = {}
    only = sys.argv[3] if len(sys.argv) > 3 else None   # e.g. r4-424242: that round's runs on top of the unsuffixed vanilla baselines
    def _suffix(q):
        m = re.search(r'-(r\d+(?:-\d+)?)$', os.path.basename(os.path.dirname(os.path.dirname(q))))
        return m.group(1) if m else None
    for dd in sorted(glob.glob(os.path.join(sys.argv[2], '*', '*', 'chat.txt')), key=lambda q: (_suffix(q) is not None, _suffix(q) or '', q)):
        if only and _suffix(dd) not in (None, only): continue
        if not only and _suffix(dd) and re.search(r'-\d+$', _suffix(dd)): continue
        j = os.path.basename(os.path.dirname(os.path.dirname(dd)))
        if j in ('probe', 'scan', 'scan2'): continue
        res = parse(dd)
        rep = os.path.join(os.path.dirname(dd), 'report.md')
        if os.path.exists(rep):
            rows = [l for l in open(rep, encoding='utf-8') if '/entity count' in l]
            # the stops are the last 11 rows (e[range=48]); a refused one gets a pseudo reply of N-1 'refused-selection' animals
            stop_rows = rows[-11:]
            okc = 0; fixed = []
            base = len(res) - sum(1 for l in stop_rows if 'REFUSED' not in l)
            for l in stop_rows:
                if 'REFUSED' in l:
                    n = int(re.search(r'selected \((\d+)\)', l).group(1))
                    fixed.append((n, collections.OrderedDict([('sheep-bighorn-refused', n - 1)])))
                else:
                    fixed.append(res[base + okc]); okc += 1
            if any('REFUSED' in l for l in stop_rows):
                print(f'NOTE {j}: refused selections (>100 entities within range) filled from the error count, counted as one animal class:', [l.split('|')[1].strip() for l in stop_rows if 'REFUSED' in l])
            res = res[:base] + fixed
        R[re.sub(r'-r\d+(-\d+)?$', '', j)] = res   # a -r2 directory (round 2) overrides round 1 of the same job
    summ = {}
    for j, r in R.items():
        sp, ad = tally(r[0][1]); cls, sat, hides = sums(sp, ad)
        land = sum(cls[k] for k in ('small', 'medium', 'large'))
        summ[j] = dict(land=land / AREA, small=cls['small'] / AREA, medium=cls['medium'] / AREA, large=cls['large'] / AREA,
                       sat=sat / AREA / 1000, leather=leather(hides) / AREA, game=gamebirds(sp) / AREA)
        print(f'\n### {j}: {r[0][0]} loaded, {AREA:.3f} km2\n')
        print('| species | count | per km2 | adults |\n|---|---|---|---|')
        for s_, n in sp.most_common():
            print(f'| {s_} ({klass(s_)}) | {n} | {n / AREA:.0f} | {ad[s_]} |')
        print('\nclasses per km2:', {k: round(v / AREA) for k, v in cls.items()}, 'satiety/km2 (k):', round(sat / AREA / 1000), 'hides/km2:', {k: round(v / AREA) for k, v in hides.items()}, 'leather/km2:', round(leather(hides) / AREA), 'gamebirds/km2:', round(gamebirds(sp) / AREA))
        print('unclassified-as-bird codes:', sorted(s_ for s_ in sp if klass(s_) == 'bird'))
        if len(r) >= 16: print('range128 series:', [x[0] for x in r[1:4]], 'whole 0 -> 5 min:', r[0][0], '->', r[4][0])
        stops = r[-11:]
        lv = [fauna_in_view(c) for t, c in stops]
        summ[j]['stop'] = sum(a for a, b in lv) / 11
        gb = [gamebirds(tally(c)[0]) for t, c in stops]
        summ[j]['gb_stop'] = sum(gb) / 11; summ[j]['gb_km2'] = sum(gb) / 11 / (3.14159 * 0.048 ** 2)   # a stop sees a 48-block sphere (about a 0.0072 km2 disc)
        ch = sum(n for c, n in r[0][1].items() if species(c).startswith('chicken'))
        print('gamebirds per stop:', gb, 'mean', round(summ[j]['gb_stop'], 2), '= about', round(summ[j]['gb_km2']), 'per km2 near the player; chickens in the disc:', ch)
        print('transect land per stop:', [a for a, b in lv], 'mean', round(summ[j]['stop'], 2), '| incl fish+birds:', [b for a, b in lv], 'mean', round(sum(b for a, b in lv) / 11, 2))
    print('\n### ours vs vanilla, with the tier target\n')
    print('| site | tier target | vanilla land/km2 | ours land/km2 | target land/km2 | ours/vanilla | small x | medium x | large x | satiety x | leather x | transect x | F = target*V/O (count) |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for o, (v, t) in TIERS.items():
        if o in summ and v in summ:
            a, b = summ[o], summ[v]
            f = lambda k: a[k] / b[k] if b[k] else float('nan')
            print(f"| {o} | {t}x | {b['land']:.0f} | {a['land']:.0f} | {t * b['land']:.0f} | {f('land'):.2f} | {f('small'):.2f} | {f('medium'):.2f} | {f('large'):.2f} | {f('sat'):.2f} | {f('leather'):.2f} | {f('stop'):.2f} | {t * b['land'] / a['land']:.2f} |")
