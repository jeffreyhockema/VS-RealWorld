"""Fetch candidate reference photos of one bird species, with licence metadata.

Sources (both return only openly licensed photos):
  - iNaturalist: research-grade observations made in Oregon (place_id 10), licences cc0 / cc-by / cc-by-sa,
    most-faved first. Good for the Oregon subspecies / local plumage.
  - Wikimedia Commons: file search on the scientific name, Quality images first, then any.

Output: <out>/<code>/candidates/<source>-<id>.jpg (longest side <= --max px) and
        <out>/<code>/candidates/candidates.json (one row per file: source page, author, licence, title).
Curate afterwards: keep the good ones in <out>/<code>/ and record them in <out>/<code>/refs.json.

Usage:
  python -I tools/birds/refs/fetch_refs.py --code american-robin --sci "Turdus migratorius" [--inat 24] [--commons 16]
         [--place 10] [--extra "Turdus migratorius in flight"] [--out reference/photos/birds] [--max 1600]
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

UA = "VSBirdsRefFetcher/0.1 (bird reference research for a game mod)"


def _curl(url, accept=None):
    # The system curl (Windows Schannel) is used instead of urllib: the bundled Python CA store here has an
    # expired certificate for some hosts.
    cmd = ["curl", "-sSL", "--fail", "--max-time", "60", "-A", UA]
    if accept:
        cmd += ["-H", "Accept: " + accept]
    cmd.append(url)
    for attempt in range(4):
        r = subprocess.run(cmd, capture_output=True)
        if r.returncode == 0:
            return r.stdout
        if attempt == 3:
            raise RuntimeError(f"curl {r.returncode}: {r.stderr.decode(errors='replace').strip()}")
        time.sleep(2 + attempt * 3)


def get_json(url):
    return json.loads(_curl(url, "application/json").decode("utf-8"))


def get_bytes(url):
    return _curl(url)


def save_image(data, path, max_side):
    from PIL import Image

    im = Image.open(io.BytesIO(data))
    im = im.convert("RGB")
    w, h = im.size
    s = max(w, h)
    if s > max_side:
        k = max_side / s
        im = im.resize((round(w * k), round(h * k)), Image.LANCZOS)
    im.save(path, "JPEG", quality=90)
    return im.size


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def inat(sci, n, place):
    taxa = get_json("https://api.inaturalist.org/v1/taxa?" + urllib.parse.urlencode({"q": sci, "rank": "species,subspecies", "per_page": 5}))
    taxon = None
    for t in taxa.get("results", []):
        if t.get("name", "").lower() == sci.lower():
            taxon = t
            break
    if taxon is None and taxa.get("results"):
        taxon = taxa["results"][0]
    if taxon is None:
        print(f"  iNat: no taxon for {sci}")
        return []
    q = {
        "taxon_id": taxon["id"],
        "quality_grade": "research",
        "photo_license": "cc0,cc-by,cc-by-sa",
        "order_by": "votes",
        "per_page": min(n, 200),
        "photos": "true",
    }
    if place:
        q["place_id"] = place
    obs = get_json("https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(q))
    rows = []
    for o in obs.get("results", []):
        for p in o.get("photos", [])[:1]:  # first photo of each observation: the observer's best shot
            lic = p.get("license_code")
            if lic not in ("cc0", "cc-by", "cc-by-sa"):
                continue
            url = p["url"].replace("/square.", "/large.")
            rows.append({
                "id": f"inat-{p['id']}",
                "url": url,
                "page": f"https://www.inaturalist.org/observations/{o['id']}",
                "author": p.get("attribution", ""),
                "license": lic,
                "title": f"{taxon.get('preferred_common_name', '')} ({o.get('taxon', {}).get('name', sci)})",
                "place": o.get("place_guess", ""),
                "date": o.get("observed_on", ""),
            })
    print(f"  iNat taxon {taxon['id']} {taxon.get('name')} ({taxon.get('preferred_common_name')}): {len(rows)} photos")
    return rows[:n]


def commons(query, n, quality_first=True):
    rows = []
    searches = []
    if quality_first:
        searches.append(f'"{query}" incategory:Quality_images filetype:bitmap')
    searches.append(f'"{query}" filetype:bitmap')
    seen = set()
    for s in searches:
        if len(rows) >= n:
            break
        q = {
            "action": "query", "format": "json", "generator": "search", "gsrsearch": s, "gsrnamespace": 6,
            "gsrlimit": min(50, n * 2), "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1600,
        }
        res = get_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q))
        pages = sorted(res.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
        for p in pages:
            if len(rows) >= n:
                break
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") not in ("image/jpeg", "image/png"):
                continue
            title = p.get("title", "")
            if title in seen:
                continue
            seen.add(title)
            md = ii.get("extmetadata", {})
            lic = strip_html(md.get("LicenseShortName", {}).get("value", ""))
            low = lic.lower()
            if not ("cc0" in low or "public domain" in low or low.startswith("cc by") or low.startswith("cc-by") or "pd" == low[:2]):
                continue
            if "nc" in low.replace("cc0", ""):
                continue
            rows.append({
                "id": f"commons-{p['pageid']}",
                "url": ii.get("thumburl") or ii.get("url"),
                "page": ii.get("descriptionurl", ""),
                "author": strip_html(md.get("Artist", {}).get("value", "")),
                "license": lic,
                "title": title,
                "place": "",
                "date": strip_html(md.get("DateTimeOriginal", {}).get("value", "")),
            })
    print(f"  Commons '{query}': {len(rows)} files")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True)
    ap.add_argument("--sci", required=True)
    ap.add_argument("--inat", type=int, default=24)
    ap.add_argument("--commons", type=int, default=16)
    ap.add_argument("--place", type=int, default=10, help="iNaturalist place id (10 = Oregon, 0 = anywhere)")
    ap.add_argument("--extra", action="append", default=[], help="extra Commons search phrase (e.g. '<sci> flight')")
    ap.add_argument("--out", default="reference/photos/birds")
    ap.add_argument("--max", type=int, default=1600)
    a = ap.parse_args()

    cand = os.path.join(a.out, a.code, "candidates")
    os.makedirs(cand, exist_ok=True)
    man_path = os.path.join(cand, "candidates.json")
    manifest = json.load(open(man_path, encoding="utf-8")) if os.path.exists(man_path) else []
    have = {r["id"] for r in manifest}

    rows = []
    if a.inat:
        rows += inat(a.sci, a.inat, a.place or None)
    if a.commons:
        rows += commons(a.sci, a.commons)
    for e in a.extra:
        rows += commons(e, max(4, a.commons // 2), quality_first=False)

    added = 0
    for r in rows:
        if r["id"] in have:
            continue
        fn = r["id"] + ".jpg"
        try:
            size = save_image(get_bytes(r["url"]), os.path.join(cand, fn), a.max)
        except Exception as e:  # noqa: BLE001
            print(f"  skip {r['id']}: {e}")
            continue
        r["file"] = fn
        r["size"] = list(size)
        manifest.append(r)
        have.add(r["id"])
        added += 1
        time.sleep(0.3)
    json.dump(manifest, open(man_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{a.code}: +{added} candidates, {len(manifest)} total in {cand}")


if __name__ == "__main__":
    sys.exit(main())
