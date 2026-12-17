"""Summarize a sweep run: reads the rig output folder (chat.txt, server.log, places.csv, the shots) and writes report.md and
contact sheets (sheet-1.jpg ... of 12 places each: ground shot and oblique shot side by side, labelled with the index).

    python tools/sweep/summarize.py <sweep out dir> [--per-sheet 12]

The rig writes into a folder named after the scenario (OUT/sweep/, or OUT/part1/sweep-1/ ... for a scenario split with
make_sweep --part-size); all of them are read together. The rig's own report.md stays in those folders. Needs PIL (tools/.venv).
"""
import argparse
import csv
import glob
import os
import re
from collections import Counter

TAGS = re.compile(r"<[^>]+>")
ERR = re.compile(r"\[(Server )?(Error|Fatal)\]|\w+Exception\b|Exception:|\bat [A-Za-z_.]+\(.*\) in |CS\d{4}")
QA = re.compile(r"QA @(-?[\d.]+),(-?[\d.]+) r=(\d+) cols=(\d+) fails=(\d+)(.*)")
COORD = re.compile(r"(-?\d+\.\d+), (-?\d+\.\d+) \|")


def clean(s):
    return TAGS.sub("", s).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").strip()


def read(path):
    try:
        return open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--per-sheet", type=int, default=12)
    a = ap.parse_args()
    out = a.out
    # the rig puts its files in a folder named after the scenario (out/sweep, out/part1/sweep-1 ...)
    dirs = sorted(os.path.dirname(p) for p in glob.glob(os.path.join(out, "**", "chat.txt"), recursive=True))
    places = list(csv.DictReader(open(os.path.join(out, "places.csv"), encoding="utf-8")))
    for p in places:
        p["lat"], p["lon"] = float(p["lat"]), float(p["lon"])
        p["qa"], p["where"], p["fails"] = None, None, None
    chat, slog = [], []
    for d in dirs:
        chat += [clean(x) for x in read(os.path.join(d, "chat.txt")).splitlines()]
        slog += read(os.path.join(d, "server.log")).splitlines()
    # a QA line names where it ran (lat, lon), so it belongs to the nearest place; the player's position in other replies can lag a teleport
    for line in chat:
        q = QA.search(line)
        if not q:
            continue
        la, lo = float(q.group(1)), float(q.group(2))
        best = min(places, key=lambda p: abs(p["lat"] - la) + abs(p["lon"] - lo), default=None)
        if best and abs(best["lat"] - la) + abs(best["lon"] - lo) < 0.02 and best["qa"] is None:
            best["qa"] = q.group(0)
            best["fails"] = int(q.group(5))
    # server errors
    errs = Counter()
    for line in slog:
        if ERR.search(line) and "QA @" not in line:
            key = re.sub(r"^\S+ \S+ ", "", line.strip())  # drop the date and time
            key = re.sub(r"\d+", "#", key)[:200]
            errs[key] += 1
    flagged = [p for p in places if p["fails"] is None or p["fails"] > 0]
    # contact sheets
    sheets = []
    try:
        from PIL import Image, ImageDraw
        w, h = 480, 270
        for s, i0 in enumerate(range(0, len(places), a.per_sheet), 1):
            grp = places[i0:i0 + a.per_sheet]
            rows = (len(grp) + 1) // 2
            sheet = Image.new("RGB", (w * 4, (h + 18) * rows), (20, 20, 20))
            d = ImageDraw.Draw(sheet)
            for k, p in enumerate(grp):
                idx = "%03d" % int(p["index"])
                for j, tag in enumerate(("g", "o")):
                    x, y = ((k % 2) * 2 + j) * w, (k // 2) * (h + 18)
                    f = next((c for dd in dirs for e in (".png", ".jpg") for c in [os.path.join(dd, "%s-%s%s" % (idx, tag, e))] if os.path.exists(c)), None)
                    if f:
                        sheet.paste(Image.open(f).convert("RGB").resize((w, h)), (x, y + 18))
                    else:
                        d.rectangle((x, y + 18, x + w - 1, y + 18 + h - 1), outline=(255, 0, 255))
                        d.text((x + 8, y + 30), "MISSING", fill=(255, 0, 255))
                    d.text((x + 4, y + 3), "%s %s %s %s %.4f,%.4f%s" % (idx, "ground" if tag == "g" else "oblique", p["stratum"], p["label"], p["lat"], p["lon"],
                                                                      "  FLAG" if p["fails"] != 0 else ""),
                           fill=(255, 120, 120) if p["fails"] != 0 else (255, 255, 255))
            name = "sheet-%d.jpg" % s
            sheet.save(os.path.join(out, name), quality=85)
            sheets.append(name)
    except ImportError as e:
        sheets = ["(no sheets: %s; run with tools/.venv/Scripts/python.exe)" % e]
    rep = os.path.join(out, "report.md")
    L = ["# Sweep report", "", "%d places, %d flagged (FLAG: a check failed or the QA line never arrived), %d distinct server error lines."
         % (len(places), len(flagged), len(errs)), "",
         "| # | lat, lon | stratum | label | QA | result |", "|---|---|---|---|---|---|"]
    for p in places:
        qa = (p["qa"] or "no QA line").replace("|", "/")
        L.append("| %s | %.5f, %.5f | %s | %s | %s | %s |" % (p["index"], p["lat"], p["lon"], p["stratum"], p["label"], qa, "ok" if p["fails"] == 0 else "FLAG"))
    L += ["", "## Server errors and exceptions", ""]
    if not errs:
        L.append("None.")
    for k, v in errs.most_common(30):
        L.append("- %d x `%s`" % (v, k.replace("`", "'")))
    L += ["", "## Contact sheets", ""] + ["- %s" % os.path.join(out, s).replace("\\", "/") for s in sheets] + [""]
    open(rep, "w", encoding="utf-8").write("\n".join(L))
    print("wrote %s: %d places, %d flagged, %d error kinds, %d sheets" % (rep, len(places), len(flagged), len(errs), len(sheets)))


if __name__ == "__main__":
    main()
