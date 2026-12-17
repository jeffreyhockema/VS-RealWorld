"""Randomized test sweep: picks places across Washington, Oregon and California and writes a client-rig scenario for them.

    python tools/sweep/make_sweep.py --seed 7 --count 60 --out reference/photos/sweeps/s7 [--part-size 20]

Writes into --out: sweep.yaml (the rig scenario; or sweep-1.yaml, sweep-2.yaml ... with --part-size), world.env (the rig's
REALWORLD_RIG_WORLD text: one world centred at 41.0,-121.5 with the largest radius the mod allows), places.csv
(index,lat,lon,stratum,label) and the exact commands to run (printed). Same seed, same places. No AI in the loop: see README.md.

Strata (shares of the places): coast 25%, inland 20%, mountains 20%, desert 15%, towns 20%; split over the states 25/35/40
(WA/OR/CA), by the data's coverage.json cells. Land is checked by sampling the baked elevation (tools/baker/rwc.py).
"""
import argparse
import csv
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "baker"))
import rwc  # noqa: E402

# the baked state folders: REALWORLD_SWEEP_BAKES (a folder holding washington/, oregon/, california/), or --bakes
BAKES = os.environ.get("REALWORLD_SWEEP_BAKES", "D:/RealWorld")
RIG_DATA = os.environ.get("REALWORLD_RIG_DATA", "D:/RealWorld/rig-sweep")   # run_sweep.sh's default
DATA = {}


def set_bakes(root):
    DATA.clear()
    DATA.update({"WA": root.rstrip("/\\") + "/washington", "OR": root.rstrip("/\\") + "/oregon",
                 "CA": root.rstrip("/\\") + "/california"})


set_bakes(BAKES)
STATE_W = {"WA": 0.25, "OR": 0.35, "CA": 0.40}
STRATA = [("coast", 0.25), ("inland", 0.20), ("mountain", 0.20), ("desert", 0.15), ("town", 0.20)]
CENTER = (41.0, -121.5)
RADIUS_KM = 1000.0          # WorldOptions.MaxRadiusKm
EDGE_KM = 985.0             # keep clear of the world's edge ramp
MIN_APART_KM = 6.0
# the player's own spot in the town stratum (centre, state)
TOWNS = {
    "WA": [("Seattle", 47.6062, -122.3321), ("Spokane", 47.6588, -117.426), ("Tacoma", 47.2529, -122.4443), ("Yakima", 46.6021, -120.5059),
           ("Olympia", 47.0379, -122.9007), ("Bellingham", 48.7519, -122.4787), ("Wenatchee", 47.4235, -120.3103), ("Walla Walla", 46.0646, -118.343),
           ("Port Angeles", 48.1181, -123.4307), ("Vancouver WA", 45.6387, -122.6615), ("Ellensburg", 46.9965, -120.5478), ("Aberdeen", 46.9754, -123.8157)],
    "OR": [("Portland", 45.5152, -122.6784), ("Eugene", 44.0521, -123.0868), ("Bend", 44.0582, -121.3153), ("Medford", 42.3265, -122.8756),
           ("Salem", 44.9429, -123.0351), ("Astoria", 46.1879, -123.8313), ("Klamath Falls", 42.2249, -121.7817), ("Pendleton", 45.6721, -118.7886),
           ("Coos Bay", 43.3665, -124.2179), ("Burns", 43.5863, -119.0541), ("Ashland", 42.1946, -122.7095), ("Hood River", 45.7054, -121.5215)],
    "CA": [("Los Angeles", 34.0522, -118.2437), ("San Francisco", 37.7749, -122.4194), ("San Diego", 32.7157, -117.1611), ("Sacramento", 38.5816, -121.4944),
           ("Fresno", 36.7378, -119.7871), ("Redding", 40.5865, -122.3917), ("Eureka", 40.8021, -124.1637), ("Bakersfield", 35.3733, -119.0187),
           ("Santa Barbara", 34.4208, -119.6982), ("Truckee", 39.328, -120.1832), ("Barstow", 34.8958, -117.0173), ("Mendocino", 39.3077, -123.7995),
           ("San Jose", 37.3382, -121.8863), ("Palm Springs", 33.8303, -116.5453), ("Crescent City", 41.7558, -124.2026)],
}


def dist_km(lat, lon, lat2=CENTER[0], lon2=CENTER[1]):
    p1, p2 = math.radians(lat), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon) / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))


def cells_of(folder):
    cov = json.load(open(os.path.join(folder, "coverage.json")))
    out = []
    for c in cov["cells"]:
        n = c["name"]
        lat = int(n[1:3]) * (1 if n[0] == "n" else -1)
        lon = int(n[4:7]) * (1 if n[3] == "e" else -1)
        out.append((lat, lon))
    return out


class Sampler:
    def __init__(self):
        self.stores = {s: rwc.CellStore(f) for s, f in DATA.items()}
        self.cells = {s: cells_of(f) for s, f in DATA.items()}

    def elev(self, st, lat, lon):
        # the neighbouring state's data may hold a point just across a border
        own = state_of(lat, lon)
        for s in [own] + [x for x in self.stores if x != own]:
            try:
                v = self.stores[s].sample(lat, lon)
            except Exception:  # noqa: BLE001
                v = None
            if v is not None and not (isinstance(v, float) and math.isnan(v)):
                return float(v)
        return None

    def near_sea(self, st, lat, lon):
        for km in (4, 9):
            for k in range(8):
                a = k * math.pi / 4
                la = lat + km * math.cos(a) / 111.0
                lo = lon + km * math.sin(a) / (111.0 * math.cos(math.radians(lat)))
                v = self.elev(st, la, lo)
                if v is not None and v < -2:
                    return True
        return False


def state_of(lat, lon):
    """The state by rough borders (the data folders carry margins that are not that state's own good data)."""
    if lat < 42.0 or (lon > -120.0 and lat < 42.0):
        return "CA"
    return "WA" if lat >= 46.25 or (lon > -119.0 and lat >= 46.0) else "OR"


def in_desert(st, lat, lon):
    if st == "WA":
        return lon > -119.8 and lat < 47.5
    if st == "OR":
        return lat < 44.3 and lon > -120.3
    return (lat < 37.8 and lon > -118.3) or (lat > 40.5 and lon > -120.6)


def pick(rng, sp, st, stratum, taken):
    """One place for the stratum in the state, or None. Returns (lat, lon, label)."""
    if stratum == "town":
        towns = TOWNS[st][:]
        rng.shuffle(towns)
        for name, lat, lon in towns:
            lat += rng.uniform(-0.003, 0.003)
            lon += rng.uniform(-0.004, 0.004)
            e = sp.elev(st, lat, lon)
            if e is not None and e > 1 and dist_km(lat, lon) <= EDGE_KM and all(dist_km(lat, lon, a, b) > 1.0 for a, b, _ in taken):
                return lat, lon, "%s %s" % (st, name)
        return None
    cells = sp.cells[st]
    for _ in range(600):
        la0, lo0 = rng.choice(cells)
        lat, lon = la0 + rng.random(), lo0 + rng.random()
        if dist_km(lat, lon) > EDGE_KM:
            continue
        e = sp.elev(st, lat, lon)
        if e is None or e < 2:
            continue
        if any(dist_km(lat, lon, a, b) < MIN_APART_KM for a, b, _ in taken):
            continue
        st = state_of(lat, lon)
        coast = sp.near_sea(st, lat, lon) if (e < 120 and lon < -117) else False
        if stratum == "coast" and not coast:
            continue
        if stratum == "mountain" and e < 1400:
            continue
        if stratum == "desert" and not (in_desert(st, lat, lon) and e < 1800 and not coast):
            continue
        if stratum == "inland" and (coast or e > 1300 or in_desert(st, lat, lon)):
            continue
        return lat, lon, "%s %.0f m" % (st, e)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--count", type=int, default=60)
    ap.add_argument("--out", required=True)
    ap.add_argument("--part-size", type=int, default=20, help="places per scenario file (each file boots the world once and must fit the rig lock script's 25 minute limit); 0: one file")
    ap.add_argument("--ready", type=int, default=96, help="chunk radius waited for at each place")
    ap.add_argument("--only", default="", help="comma-separated place numbers to keep (after the shuffle; the others are dropped, the numbers stay): a smoke test of chosen places of a bigger sweep")
    ap.add_argument("--bakes", default=BAKES, help="folder holding the washington, oregon and california bakes (env REALWORLD_SWEEP_BAKES; default %(default)s)")
    ap.add_argument("--qa-radius", type=int, default=48)
    a = ap.parse_args()
    set_bakes(a.bakes)
    rng = random.Random(a.seed)
    sp = Sampler()
    # how many of each stratum and state
    plan = []
    for name, share in STRATA:
        plan += [name] * max(1, round(a.count * share))
    while len(plan) > a.count:
        plan.pop(rng.randrange(len(plan)))
    while len(plan) < a.count:
        plan.append(rng.choice(STRATA)[0])
    states = list(STATE_W)
    places, dropped, failed = [], 0, 0
    taken = []
    for stratum in plan:
        got = None
        for _ in range(8):
            st = rng.choices(states, [STATE_W[s] for s in states])[0]
            got = pick(rng, sp, st, stratum, taken)
            if got:
                break
            dropped += 1
        if not got:
            failed += 1
            continue
        taken.append(got)
        places.append((st, stratum) + got)
    rng.shuffle(places)
    keep = {int(v) for v in a.only.split(",") if v.strip()}
    numbered = [(i, pl) for i, pl in enumerate(places, 1) if not keep or i in keep]
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "places.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["index", "lat", "lon", "stratum", "label"])
        for i, (st, stratum, lat, lon, label) in numbered:
            w.writerow([i, "%.5f" % lat, "%.5f" % lon, stratum, label])
    with open(os.path.join(a.out, "world.env"), "w", encoding="utf-8") as f:
        f.write("realworldCenter: '%s,%s', realworldRadiusKm: '%d', realworldRoads: 'true', realworldRailways: 'true', realworldRuins: 'true'" % (CENTER[0], CENTER[1], RADIUS_KM))
    head = ["- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd 128", "- bot: cmd /time set 11:00", "- bot: cmd /time stop",
            "- bot: cmd /weather acp 0", "- bot: cmd /weather setprecip 0"]
    steps_of = []
    for i, (st, stratum, lat, lon, label) in numbered:
        p = "%03d" % i
        steps_of.append([
            "- note: place %s %s %s %.5f %.5f" % (p, stratum, label.replace(":", " "), lat, lon),
            "- cmd: /rw tp %.5f %.5f 2" % (lat, lon),
            "- bot: ready %d" % a.ready,
            "- sleep: 2500",   # /rw tp then moves us to the nearest clear ground (ClearArrival), once the chunks are loaded
            # the weather is per region: clear it where we landed, so fog and rain do not blank the shot. Only once the
            # place's chunks (and its weather region) are loaded: a /weather set while the client is still adding regions
            # crashed vanilla's WeatherSystemClient.OnAssetsPacket (collection modified during enumeration)
            "- cmd: /weather set clearsky",
            "- cmd: /weather setprecip 0",
            "- sleep: 1500",
            "- cmd: /rw where",
            "- cmd: /rw column %.5f %.5f full" % (lat, lon),
            "- cmd: /rw qa %d" % a.qa_radius,
            "- bot: look 0 0",
            "- shot: %s-g" % p,
            "- cmd: /rw tp %.5f %.5f 30" % (lat, lon),
            "- bot: ready %d" % a.ready,
            "- bot: look 0 -25",
            "- shot: %s-o" % p,
        ])
    size = a.part_size or max(1, len(steps_of))
    parts = [steps_of[i:i + size] for i in range(0, len(steps_of), size)] or [[]]
    names = []
    for k, part in enumerate(parts, 1):
        name = "sweep.yaml" if len(parts) == 1 else "sweep-%d.yaml" % k
        with open(os.path.join(a.out, name), "w", encoding="utf-8") as f:
            f.write("\n".join(head + [s for st_ in part for s in st_]) + "\n")
        names.append(name)
    by = {}
    for st, stratum, *_ in places:
        by[stratum] = by.get(stratum, 0) + 1
    print("%d places (%s); %d candidate picks dropped (outside the %g km world or coverage, or no land); %d strata slots left empty"
          % (len(places), ", ".join("%s %d" % kv for kv in sorted(by.items())), dropped, RADIUS_KM, failed))
    out = os.path.relpath(a.out, os.getcwd()).replace("\\", "/") if not os.path.isabs(a.out) else a.out.replace("\\", "/")
    print("run:      tools/sweep/run_sweep.sh %s" % out)
    print("(it runs %s through tools/clientrig/rig-locked.sh with REALWORLD_RIG_DATA=%s, then summarize.py %s)" % (", ".join(names), RIG_DATA, out))


if __name__ == "__main__":
    main()
