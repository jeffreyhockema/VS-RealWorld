"""Writes the Real World ModDB showcase scenarios (tools/clientrig/scenarios/moddb-rw-<run>.yaml) from the site table below.

    python tools/moddb/make_shots.py [--vd 1536] [--queue] [run ...]

Each run is one rig world (a small radius round its sites); each site is a /rw tp, a long wait for the far chunks to load,
then one 2x supersampled shot ("mega") per view at the view's time of day. --queue adds the runs to the shared rig queue
(tools/clientrig/queue.sh) with REALWORLD_RIG_VIEW set, results in reference/moddb-shots/rw/<run>-<n> (gitignored).
Picked shots are converted with tools/moddb/publish_shots.py.
"""
import argparse, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCEN = os.path.join(ROOT, "tools", "clientrig", "scenarios")

# run: (world centre lat, lon, radius km, month, [sites])
# site: (name, lat, lon, height above ground, kind, [(heading, pitch, label)])
# kind "vista" shoots each view at the VISTA hours, "forest" (under the canopy) at the FOREST hours. A vista camera stands
# 50-80 m over the ground: at 25 m it stood in an oak's crown (calibration run 2026-12-16). 19:00 is already dusk.
VISTA = [7.0, 9.5, 17.75, 18.25]
FOREST = [10.5, 13.0]
RUNS = {
    "coast-north": (45.20, -123.90, 110, "aug", [
        ("ecola", 45.9183, -123.9757, 45, "vista", [(175, -9, "cannon-beach-haystack")]),
        ("drift-creek", 44.5000, -123.8600, 1.6, "forest", [(90, 2, "coast-range-forest-a"), (270, 2, "coast-range-forest-b"), (0, 14, "coast-range-forest-up")]),
        ("marys-peak", 44.5044, -123.5520, 40, "vista", [(250, -8, "marys-peak-west"), (90, -10, "marys-peak-valley")]),
    ]),
    "coast-central": (44.20, -124.00, 50, "aug", [
        ("perpetua", 44.2827, -124.1082, 50, "vista", [(195, -12, "cape-perpetua-south"), (330, -10, "cape-perpetua-north")]),
        ("heceta", 44.1290, -124.1215, 50, "vista", [(350, -8, "heceta-head"), (260, -6, "heceta-sea")]),
        ("alsea", 44.3814, -123.5964, 60, "vista", [(90, -10, "alsea-valley"), (270, -10, "alsea-valley-west")]),
    ]),
    "gorge-hood": (45.40, -121.95, 40, "aug", [
        ("crown-point", 45.5394, -122.2442, 50, "vista", [(95, -7, "columbia-gorge")]),
        ("multnomah", 45.5762, -122.1170, 3, "forest", [(180, 18, "multnomah-falls")]),
        ("trillium", 45.2660, -121.7360, 12, "vista", [(5, 3, "mount-hood-trillium")]),
    ]),
    "central-or": (43.60, -121.60, 110, "aug", [
        ("smith-rock", 44.3653, -121.1365, 40, "vista", [(10, -9, "smith-rock")]),
        ("sparks-lake", 44.0150, -121.7380, 12, "vista", [(320, 2, "sparks-lake-south-sister"), (60, 2, "sparks-lake-broken-top")]),
        ("crater-rim", 42.9104, -122.1427, 50, "vista", [(350, -12, "crater-lake-wizard-island"), (20, -12, "crater-lake-rim")]),
    ]),
    "washington": (47.10, -122.80, 160, "aug", [
        ("reflection-lakes", 46.7685, -121.7310, 12, "vista", [(345, 5, "rainier-reflection")]),
        ("hoh", 47.8615, -123.9350, 1.6, "forest", [(0, 4, "hoh-rainforest-a"), (180, 4, "hoh-rainforest-b"), (90, 18, "hoh-rainforest-up")]),
        ("ruby-beach", 47.7110, -124.4150, 45, "vista", [(200, -8, "ruby-beach-sea-stacks")]),
        ("johnston-ridge", 46.2770, -122.2160, 50, "vista", [(160, -4, "st-helens-crater")]),
    ]),
    "norcal": (40.00, -123.00, 200, "aug", [
        ("prairie-creek", 41.3640, -124.0230, 1.6, "forest", [(0, 18, "redwoods-a"), (180, 10, "redwoods-b"), (90, 32, "redwoods-up")]),
        ("siskiyou", 41.2830, -122.3410, 15, "vista", [(45, 4, "shasta-lake-siskiyou")]),
    ]),
    "sierra": (37.20, -119.10, 90, "aug", [
        ("tunnel-view", 37.7156, -119.6770, 70, "vista", [(72, -6, "yosemite-tunnel-view")]),
        ("glacier-point", 37.7306, -119.5735, 40, "vista", [(95, -8, "yosemite-half-dome"), (330, -20, "yosemite-valley-floor")]),
        ("giant-forest", 36.5816, -118.7514, 1.6, "forest", [(0, 22, "sequoias-a"), (180, 15, "sequoias-b")]),
    ]),
    "socal": (35.20, -119.00, 330, "apr", [
        ("big-sur", 36.3600, -121.8970, 50, "vista", [(10, -9, "big-sur-north"), (190, -9, "big-sur-south")]),
        ("joshua-tree", 34.0120, -116.1680, 3, "vista", [(270, 0, "joshua-tree-west"), (90, 0, "joshua-tree-east")]),
        ("zabriskie", 36.4204, -116.8102, 40, "vista", [(260, -9, "death-valley-zabriskie")]),
    ]),
    "autumn-or": (44.30, -122.80, 70, "oct", [
        ("mckenzie", 44.1690, -122.2400, 2, "forest", [(90, 4, "autumn-mckenzie-a"), (270, 4, "autumn-mckenzie-b")]),
        ("marys-peak-oct", 44.5044, -123.5520, 40, "vista", [(90, -10, "autumn-willamette")]),
    ]),
}


def hm(h):
    return "%d:%02d" % (int(h), round((h - int(h)) * 60))


def scenario(run, vd):
    lat, lon, km, month, sites = RUNS[run]
    out = ["# ModDB showcase shots, run %s (written by tools/moddb/make_shots.py; edit the table there, not this file)." % run,
           "# Queue with REALWORLD_RIG_VIEW=%d and REALWORLD_RIG_WORLD=\"realworldCenter: '%.2f,%.2f', realworldRadiusKm: '%d'\"." % (vd, lat, lon, km),
           "- bot: closeguis", "- bot: cmd /gm creative", "- bot: hud off", "- bot: vd %d" % vd,
           "- bot: cmd /time setmonth %s" % month, "- bot: cmd /time set 10:00", "- bot: cmd /weather setprecip 0",
           "- bot: cmd /weather set clearsky", "- bot: cmd /time stop"]
    for name, slat, slon, h, kind, views in sites:
        out += ["- note: site %s" % name, "- bot: cmd /rw tp %.4f %.4f %g" % (slat, slon, h), "- bot: movewait", "- bot: ready 128"]
        # each ready waits at most 60 s; the far chunks of a 1:1 world keep loading meanwhile
        out += ["- bot: ready %d" % vd] * (3 if kind == "forest" else 5)
        for hour in (FOREST if kind == "forest" else VISTA):
            out += ["- bot: cmd /time set %s" % hm(hour), "- bot: wait 4000"]
            for heading, pitch, label in views:
                out += ["- bot: look %d %d" % (heading, pitch), "- bot: wait 2500", "- bot: mega %s-%s" % (label, hm(hour).replace(":", ""))]
    # the last frame is moved into the bot folder ~2.5 s after its key press: the run must not end before that
    out.append("- bot: wait 6000")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--vd", type=int, default=1024)
    ap.add_argument("--queue", action="store_true")
    ap.add_argument("--tag", default="1")
    a = ap.parse_args()
    for run in a.runs or RUNS:
        path = os.path.join(SCEN, "moddb-rw-%s.yaml" % run)
        open(path, "w", encoding="utf-8", newline="\n").write(scenario(run, a.vd))
        print("wrote", os.path.relpath(path, ROOT))
        if a.queue:
            lat, lon, km = RUNS[run][:3]
            win = lambda p: p.replace("\\", "/")
            subprocess.run(["bash", os.path.join(ROOT, "tools", "clientrig", "queue.sh"), "add", win(path),
                            win(os.path.join(ROOT, "reference", "moddb-shots", "rw", "%s-%s" % (run, a.tag))), "release-prep moddb rw %s" % run,
                            "realworldCenter: '%.2f,%.2f', realworldRadiusKm: '%d'" % (lat, lon, km), "", "REALWORLD_RIG_VIEW=%d" % a.vd, "REALWORLD_RIG_LIMIT_MIN=45"],
                           check=True)


if __name__ == "__main__":
    main()
