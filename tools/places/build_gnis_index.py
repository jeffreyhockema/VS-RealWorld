#!/usr/bin/env python
"""Builds the compact place-name index the mod reads when the location box holds a name (assets/realworld/config/names/gnis-names.tsv).

Source: the USGS Geographic Names Information System (GNIS), Domestic Names, the per-state whole-file text downloads
(https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_<ST>_Text.zip). US Government
work, public domain (docs/DATA-LICENSES.md). Only whole files are downloaded; the zips are kept in --work so a rerun does not fetch
again.

    python tools/places/build_gnis_index.py --work <folder for the downloads> [--out assets/realworld/config/names/gnis-names.tsv]

Keeps the feature classes that make a useful start point (towns, summits, lakes, falls, bays, capes, islands, beaches and so on;
not streams, springs, flats, civil divisions, ...), one line each: name, state, class code, latitude, longitude (4 decimals, about
10 m). A feature that appears in two states' files is kept once, under the state its row names. Sorted by name; the mod reads it
whole (about 0.1 s). Needs only the Python standard library.
"""
import argparse
import csv
import io
import os
import sys
import urllib.request
import zipfile

URL = "https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_{st}_Text.zip"
STATES = {"OR": "Oregon", "WA": "Washington", "CA": "California", "NV": "Nevada", "ID": "Idaho"}
# GNIS feature class -> the one-letter code in the index (src/Data/NameIndex.cs reads the same letters; its order is the preference
# order when a name matches several features: a populated place first)
CLASSES = {
    "Populated Place": "P", "Summit": "S", "Lake": "L", "Falls": "F", "Bay": "B", "Cape": "C", "Island": "I",
    "Range": "N", "Reservoir": "R", "Glacier": "Z", "Crater": "T", "Beach": "H", "Valley": "V", "Pillar": "K",
    "Arch": "A", "Cliff": "W", "Rapids": "D", "Gap": "G", "Ridge": "E",
}


def fetch(st, work):
    path = os.path.join(work, "DomesticNames_%s_Text.zip" % st)
    if not os.path.exists(path):
        os.makedirs(work, exist_ok=True)
        req = urllib.request.Request(URL.format(st=st), headers={"User-Agent": "realworld-mod-build/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r, open(path + ".part", "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        os.replace(path + ".part", path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="folder for the downloaded zips (created)")
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--out", default=os.path.join(here, "..", "..", "assets", "realworld", "config", "names", "gnis-names.tsv"))
    a = ap.parse_args()
    seen, rows = set(), []
    counts = {}
    for st in STATES:
        with zipfile.ZipFile(fetch(st, a.work)) as z:
            member = [n for n in z.namelist() if n.endswith("DomesticNames_%s.txt" % st)][0]
            text = io.TextIOWrapper(z.open(member), encoding="utf-8-sig", newline="")
            for r in csv.DictReader(text, delimiter="|"):
                code = CLASSES.get(r["feature_class"])
                state = {v: k for k, v in STATES.items()}.get(r["state_name"])
                if not code or not state or r["feature_id"] in seen:
                    continue
                try:
                    lat, lon = float(r["prim_lat_dec"]), float(r["prim_long_dec"])
                except ValueError:
                    continue
                if lat == 0 and lon == 0:
                    continue
                name = r["feature_name"].strip()
                if not name or "\t" in name:
                    continue
                seen.add(r["feature_id"])
                rows.append((name, state, code, lat, lon))
                counts[(state, code)] = counts.get((state, code), 0) + 1
    rows.sort(key=lambda t: (t[0].casefold(), t[1], t[2], t[3], t[4]))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        names = list(STATES.values())
        f.write("# Place names of %s and %s for the Real World location box.\n" % (", ".join(names[:-1]), names[-1]))
        f.write("# Source: USGS Geographic Names Information System (GNIS), Domestic Names, whole-state text files; US Government work, public domain.\n")
        f.write("# Built by tools/places/build_gnis_index.py. Columns: name, state, class (%s), latitude, longitude.\n"
                % ", ".join("%s=%s" % (v, k) for k, v in CLASSES.items()))
        for name, state, code, lat, lon in rows:
            f.write("%s\t%s\t%s\t%.4f\t%.4f\n" % (name, state, code, lat, lon))
    size = os.path.getsize(a.out)
    print("%d names, %.2f MB -> %s" % (len(rows), size / 1048576, a.out))
    for st in STATES:
        print(st, sum(v for (s, c), v in counts.items() if s == st), {c: v for (s, c), v in sorted(counts.items()) if s == st})


if __name__ == "__main__":
    sys.exit(main())
