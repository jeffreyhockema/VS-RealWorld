"""The public lidar DEM catalog of one state, for source_lidar.py (stage 2 of the lidar detail layer).

    python -I tools/baker/lidar_index.py --state Washington            # builds <cache>/lidar-index/catalog-washington.json
    python -I tools/baker/lidar_index.py --state Washington --dry      # only the first listing (how many datasets)

Oregon's catalog (catalog.json, oregon_tiles.txt per NOAA dataset) was built by hand-run scripts before this module
existed; its keys are the model: for a state with tag T (region.slug of the Census name) the catalog is
catalog-T.json (catalog.json for "oregon"), every NOAA dataset that touches the state has <dataset>/T_tiles.txt
(url, lon/lat bounding box of each tile that touches the state) and the entries carry T_bbox_lonlat, tile_count_T,
T_tile_bytes (NOAA) or T_km2_covered, project_bbox_lonlat (USGS 3DEP).

Everything fetched is a whole published file or a whole-prefix listing; nothing names an area or a place (the project's
privacy rule). The state's outline (Census) is only ever used on this PC:
- NOAA Digital Coast (bucket noaa-nos-coastal-lidar-pds): the listing of the `dem/` folders (one listing of the bucket's
  dataset names), then per dataset the tile index zip (a listing of the prefix dem/<dataset>/tileindex, then that file),
  which is intersected with the state's outline here. For the datasets that touch the state: the dataset's whole
  listing (tile sizes, metadata file) and its metadata XML (title, year, vertical units, access constraints).
- USGS 3DEP 1 m: the national footprint file FESM_1m.gpkg (2 GB, already in <cache>/lidar-index/USGS_3DEP_1m_FESM/),
  intersected with the state here; the tile list of a project is its TIFF/ prefix, listed later by source_lidar.py.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region  # noqa: E402
import source_lidar as SL  # noqa: E402

CACHE = SL.CACHE
INDEX = SL.INDEX
FESM = INDEX / "USGS_3DEP_1m_FESM" / "FESM_1m.gpkg"
USGS_MIN_KM2 = 5.0
USGS_LICENCE = ("USGS 3DEP: US Government work, public domain, no use restrictions; credit USGS requested "
                "(usgs.gov/3d-elevation-program policy). Contractor-produced under USGS contract.")
PRE = SL.NOAA_BUCKET + "/"


def tag_of(state: str) -> str:
    return region.slug(region.state_name(state))


def catalog_path(tag: str) -> Path:
    return INDEX / ("catalog.json" if tag == "oregon" else f"catalog-{tag}.json")


def state_outline(state: str):
    import shapely
    import zipfile as zf_
    import pyogrio.raw
    z = CACHE / "census" / "cb_2024_us_state_500k.zip"
    with zf_.ZipFile(z) as zf:
        shp = next(n for n in zf.namelist() if n.lower().endswith(".shp"))
    _m, _f, geom, (names,) = pyogrio.raw.read(f"/vsizip/{z.as_posix()}/{shp}", columns=["NAME"])
    name = region.state_name(state)
    return shapely.make_valid(next(shapely.from_wkb(g) for g, n in zip(geom, names) if str(n) == name))


def _get(url, params=None, dest: Path | None = None):
    last = None
    for k in range(4):
        try:
            r = requests.get(url, params=params, headers=SL.UA, timeout=90)
            if r.status_code == 200:
                if dest:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    # whole or not at all: a cut-short write must not be taken for the cached catalogue later
                    part = dest.with_name(dest.name + ".part")
                    part.write_bytes(r.content)
                    part.replace(dest)
                return r.content
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = e
        time.sleep(2 * (k + 1))
    raise RuntimeError(f"{url}: {last}")


def noaa_dataset_names(log=print) -> list[str]:
    """Every folder under dem/ of the NOAA bucket (one delimiter listing), cached."""
    f = INDEX / "_noaa-dem-folders.json"
    if f.exists():
        return json.loads(f.read_text())
    out, token = [], None
    import xml.etree.ElementTree as ET
    while True:
        params = {"list-type": "2", "prefix": "dem/", "delimiter": "/"}
        if token:
            params["continuation-token"] = token
        root = ET.fromstring(_get(SL.NOAA_BUCKET + "/", params))
        ns = {"s": root.tag.split("}")[0][1:]}
        out += [p.find("s:Prefix", ns).text.split("/")[1] for p in root.findall("s:CommonPrefixes", ns)]
        if root.findtext("s:IsTruncated", namespaces=ns) == "true":
            token = root.findtext("s:NextContinuationToken", namespaces=ns)
        else:
            break
    f.write_text(json.dumps(sorted(out)))
    log(f"noaa: {len(out)} dataset folders under dem/")
    return sorted(out)


def tileindex_zip(name: str) -> Path | None:
    """<index>/<name>/tileindex*.zip, fetched when missing (listing of the prefix dem/<name>/tileindex only)."""
    d = INDEX / name
    have = sorted(d.glob("tileindex*.zip")) if d.exists() else []
    if have:
        return have[0]
    miss = d / "_no_tileindex"
    if miss.exists():
        return None
    keys = [k for k, _ in SL.s3_list(SL.NOAA_BUCKET, f"dem/{name}/tileindex", INDEX / "_tileindex-listings" / f"{name}.json")
            if k.lower().endswith(".zip")]
    if not keys:
        d.mkdir(parents=True, exist_ok=True)
        miss.write_text("")
        return None
    dest = d / Path(keys[0]).name
    _get(f"{SL.NOAA_BUCKET}/{keys[0]}", dest=dest)
    return dest


def read_tileindex(z: Path):
    """(lon/lat bounds (n, 4) west south east north, urls) of a tile index zip."""
    import pyogrio
    import pyogrio.raw
    import shapely
    from pyproj import CRS, Transformer
    with zipfile.ZipFile(z) as zf:
        shp = next(n for n in zf.namelist() if n.lower().endswith(".shp"))
    path = f"/vsizip/{z.as_posix()}/{shp}"
    info = pyogrio.read_info(path)
    crs = CRS.from_user_input(info["crs"]) if info.get("crs") else CRS.from_epsg(4269)
    fields = list(info["fields"])
    cols = [c for c in ("url", "location", "URL", "Location") if c in fields]
    _m, _f, geom, data = pyogrio.raw.read(path, columns=cols or None)
    g = shapely.from_wkb(geom)
    ok = np.array([x is not None and not shapely.is_empty(x) for x in g])
    b = np.array([shapely.bounds(x) if o else (np.nan,) * 4 for x, o in zip(g, ok)])
    urls = [""] * len(g)
    if cols:
        d = dict(zip(cols, data))
        key = cols[0]
        urls = [str(v) if v is not None else "" for v in d[key]]
    tr = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    xs = np.stack([b[:, 0], b[:, 2], b[:, 0], b[:, 2]], 1)
    ys = np.stack([b[:, 1], b[:, 1], b[:, 3], b[:, 3]], 1)
    lo, la = tr.transform(xs.ravel(), ys.ravel())
    lo, la = np.asarray(lo).reshape(xs.shape), np.asarray(la).reshape(xs.shape)
    bb = np.stack([lo.min(1), la.min(1), lo.max(1), la.max(1)], 1)
    return bb[ok], [u for u, o in zip(urls, ok) if o], crs


def _clean(t, n=None):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", t or "")).strip()
    return t if n is None or len(t) <= n else t[:n] + " ...[truncated]"


def parse_meta(xml: str, name: str) -> dict:
    def grab(tag):
        return [_clean(x) for x in re.findall(rf"<gmd:{tag}>(.*?)</gmd:{tag}>", xml, re.S)]
    m = re.search(r"<gmd:title>\s*<gco:CharacterString>([^<]*)", xml)
    title = m.group(1).strip() if m else None
    m = re.search(r"<gmd:abstract>(.*?)</gmd:abstract>", xml, re.S)
    abstract = _clean(m.group(1)) if m else ""
    txt = _clean(xml)
    m = re.search(r"(NAVD ?88[^.;]{0,60})", abstract + " " + txt)
    years = sorted(set(re.findall(r"(20[0-2]\d|19\d\d)", (title or "") + " " + name)))
    geoid = sorted(set(x.replace(" ", "").lower() for x in re.findall(r"[Gg][Ee][Oo][Ii][Dd] ?\d{2}[A-Za-z]?", abstract)))
    cons = grab("useLimitation") + grab("otherConstraints") + grab("accessConstraints")
    return {"title": title, "year": years, "vertical": m.group(1).strip() if m else None, "geoid": geoid,
            "licence": " | ".join(cons), "abstract": abstract}


def noaa_entry(name: str, tag: str, state_geom, log=print):
    import shapely
    z = tileindex_zip(name)
    if z is None:
        return None
    try:
        bb, urls, crs = read_tileindex(z)
    except Exception as e:  # noqa: BLE001
        log(f"  {name}: tile index unreadable ({e})")
        return None
    if not len(bb):
        return None
    hit = shapely.intersects(shapely.box(bb[:, 0], bb[:, 1], bb[:, 2], bb[:, 3]), state_geom)
    if not hit.any():
        return None
    sel = np.nonzero(hit)[0]
    listing = SL.s3_list(SL.NOAA_BUCKET, f"dem/{name}/", INDEX / "_listings" / f"{name}.json")
    sizes = dict(listing)
    bn = {Path(k).name: (k, v) for k, v in listing}
    fixed, tot, keep = [], 0, []
    for i in sel:
        u = urls[i]
        k = re.sub(r"^https://[^/]*amazonaws\.com/", "", u)
        if k in sizes:
            tot += sizes[k]
            fixed.append(PRE + k)
        elif Path(u).name in bn:
            k2, v2 = bn[Path(u).name]
            tot += v2
            fixed.append(PRE + k2)
        else:                           # in the index but not in the bucket (an index can list tiles that were never published)
            continue
        keep.append(i)
    sel = np.array(keep, dtype=int)
    if not len(sel):
        return None
    d = INDEX / name
    metakey = next((k for k, _ in listing if re.search(r"_met\.xml$", k)), None) or \
        next((k for k, _ in listing if re.search(r"metadata[^/]*\.xml$", k, re.I)), None)
    meta = {}
    if metakey:
        mp = d / Path(metakey).name
        if not mp.exists():
            _get(PRE + metakey, dest=mp)
        meta = parse_meta(mp.read_text(encoding="utf8", errors="replace"), name)
    (d / f"{tag}_tiles.txt").write_text(
        "# url\tlon_min lat_min lon_max lat_max (tile bbox, NAD83/WGS84 degrees)\n" +
        "".join(f"{u}\t{b[0]:.6g} {b[1]:.6g} {b[2]:.6g} {b[3]:.6g}\n" for u, b in zip(fixed, bb[sel])), encoding="utf8")
    b = bb[sel]
    lat = (b[:, 1] + b[:, 3]) / 2
    area = float(((b[:, 2] - b[:, 0]) * 111.32 * np.cos(np.radians(lat)) * (b[:, 3] - b[:, 1]) * 110.57).sum())
    epsg = sorted(set(re.findall(r"EPSG-(\d+)", " ".join(k for k, _ in listing))))
    cons = meta.get("licence", "")
    pd_note = ('explicit CC0-style waiver: "U.S. Government has waived all copyright"' if "waived all copyright" in cons
               else '"Not subject to copyright protection within the United States" (NCEI)' if "Not subject to copyright" in cons
               else "Access Constraints: None; no explicit PD/CC0 statement in metadata (US-government funded)")
    return {"name": name, "source": "noaa", "collection_year": meta.get("year") or [],
            "horizontal_crs": ("EPSG:" + "/".join(epsg) + " (per .vrt in bucket)") if epsg else "see metadata",
            "tileindex_crs": crs.name, "vertical_datum": "NAVD88 (orthometric)",
            "vertical_text": meta.get("vertical"), "geoid": meta.get("geoid") or None,
            "tile_count_total": int(len(bb)), f"tile_count_{tag}": int(len(sel)),
            f"{tag}_bbox_lonlat": [round(float(b[:, 0].min()), 4), round(float(b[:, 1].min()), 4),
                                   round(float(b[:, 2].max()), 4), round(float(b[:, 3].max()), 4)],
            f"{tag}_tile_bbox_area_km2": round(area, 1),
            "tile_url_pattern": re.sub(r"[^/]+$", "<tile>.tif", fixed[0]), "sample_tile_url": fixed[0],
            "tileindex_url": f"{PRE}dem/{name}/{z.name}", f"{tag}_tile_bytes": tot,
            "dataset_tif_bytes_total": sum(v for k, v in listing if k.lower().endswith((".tif", ".tiff"))),
            "license_or_use_constraints": _clean(cons, 1500), "public_domain_note": pd_note,
            "local_folder": str(d).replace("\\", "/"), "inport_title": meta.get("title")}


def usgs_entries(tag: str, state_geom, log=print) -> list[dict]:
    import pyogrio.raw
    import shapely
    from pyproj import Transformer
    w, s, e, n = state_geom.bounds
    _m, _f, geom, data = pyogrio.raw.read(
        str(FESM), bbox=(w, s, e, n), columns=["project", "project_id", "pub_date", "product_link", "metadata_link"])
    cols = dict(zip(_m["fields"], data))
    g = shapely.from_wkb(geom)
    tr = Transformer.from_crs("EPSG:4269", "EPSG:5070", always_xy=True)
    out, byname = [], {}
    for i, geo in enumerate(g):
        inter = shapely.intersection(shapely.make_valid(geo), state_geom)
        if inter.is_empty:
            continue
        km2 = float(shapely.area(shapely.transform(inter, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))))) / 1e6
        if km2 < USGS_MIN_KM2:
            continue
        bx = shapely.bounds(inter)
        folder = str(cols["product_link"][i]).rsplit("/", 1)[-1]
        old = byname.get(str(cols["project"][i]))
        if old:                         # a project is several footprint polygons (work units): one entry, areas added
            old[f"{tag}_km2_covered"] = round(old[f"{tag}_km2_covered"] + km2, 1)
            ob = old["project_bbox_lonlat"]
            old["project_bbox_lonlat"] = [round(float(min(ob[0], bx[0])), 4), round(float(min(ob[1], bx[1])), 4),
                                          round(float(max(ob[2], bx[2])), 4), round(float(max(ob[3], bx[3])), 4)]
            old["fesm_pub_date"] = max(old["fesm_pub_date"], str(cols["pub_date"][i]))
            continue
        out.append({"name": str(cols["project"][i]), "source": "usgs", "project_id": int(cols["project_id"][i]),
                    "fesm_pub_date": str(cols["pub_date"][i]),
                    "collection_year": "see project metadata (project name year; D22/D24 = FY funding code, flown ~2022-2024)",
                    "dem_resolution": "1 m",
                    "horizontal_crs": "UTM zone 10N to 13N NAD83(2011), EPSG:6339 to 6342 (per-tile, zone in file name)",
                    "vertical_datum": "NAVD88 (GEOID18), EPSG:5703 heights in metres", "geoid": ["geoid18"],
                    f"{tag}_km2_covered": round(km2, 1),
                    "project_bbox_lonlat": [round(float(x), 4) for x in (bx[0], bx[1], bx[2], bx[3])],
                    "tile_url_pattern": f"{SL.TNM_BUCKET}/StagedProducts/Elevation/1m/Projects/{folder}/TIFF/USGS_1M_<utmzone>_x<E_km/10>y<N_km/10>_{folder}.tif",
                    "project_url": str(cols["product_link"][i]), "metadata_url": str(cols["metadata_link"][i]),
                    "license_or_use_constraints": USGS_LICENCE})
        byname[out[-1]["name"]] = out[-1]
    log(f"usgs: {len(out)} 3DEP 1 m projects cover {tag} by {USGS_MIN_KM2:g} km2 or more")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", required=True)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args(argv)
    tag = tag_of(args.state)
    if tag == "oregon":
        raise SystemExit("Oregon's catalog.json was built before this module and is kept as it is")
    geom = state_outline(args.state)
    import shapely
    shapely.prepare(geom)
    names = noaa_dataset_names()
    print(f"{len(names)} NOAA dem datasets; state {tag}")
    if args.dry:
        return
    out, t0 = [], time.time()

    def one(n):
        try:
            return noaa_entry(n, tag, geom, print)
        except Exception as e:  # noqa: BLE001
            print(f"  {n}: FAILED {e}")
            return None
    with ThreadPoolExecutor(args.workers) as ex:
        for k, e in enumerate(ex.map(one, names)):
            if e:
                out.append(e)
                print(f"  {e['name']}: {e[f'tile_count_{tag}']} of {e['tile_count_total']} tiles in {tag}, "
                      f"{e[f'{tag}_tile_bytes'] / 1e9:.2f} GB")
            if (k + 1) % 50 == 0:
                print(f"  {k + 1}/{len(names)} checked, {time.time() - t0:.0f} s")
    out += usgs_entries(tag, geom)
    catalog_path(tag).write_text(json.dumps(out, indent=1))
    print(f"{catalog_path(tag)}: {len(out)} datasets ({sum(1 for e in out if e['source'] == 'noaa')} NOAA)")


if __name__ == "__main__":
    main()
