"""USGS 3DEP 1/3 arc-second DEM: find, download and cache 1x1 degree tiles.

Each tile is a fixed file in the "current" seamless folder on prd-tnm S3, named by its north-west corner:
    .../StagedProducts/Elevation/13/TIFF/current/n45w124/USGS_13_n45w124.tif
A tile is found by a HEAD request for that fixed URL; a tile the server does not have (403/404) is open ocean or
outside the US and is treated as nodata. No search service is asked: the project only fetches whole-state, CONUS or
fixed-tile files, never a query built from the bake's area (the TNM Access API's bbox search, used before, was one).

Downloaded files are untrusted data. They live in a cache folder outside the
repository and are only ever opened as rasters.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import time
from pathlib import Path

import requests

from grid import usgs_tile_id

CURRENT_URL = ("https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/"
               "current/{id}/USGS_13_{id}.tif")
SOURCE_NAME = "USGS 3DEP 1/3 arc-second (public domain)"
UA = {"User-Agent": "realworld-baker/0.1"}

_TILE_RE = re.compile(r"[ns]\d{2}[ew]\d{3}")


def default_cache_dir() -> Path:
    """REALWORLD_BAKER_CACHE if set, else %LOCALAPPDATA%/realworld-baker/cache (~/.cache/... elsewhere)."""
    if os.environ.get("REALWORLD_BAKER_CACHE"):
        return Path(os.environ["REALWORLD_BAKER_CACHE"])
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".cache")
    return Path(base) / "realworld-baker" / "cache"


def _head(url: str, attempts: int = 3):
    """The HEAD response if the file exists, None if the server says it does not (404, 403: S3 answers 403 for a
    missing key). Raises requests.RequestException if the server cannot be reached after `attempts` tries."""
    last = None
    for k in range(attempts):
        try:
            r = requests.head(url, headers=UA, timeout=30, allow_redirects=True)
        except requests.RequestException as e:
            last = e
            time.sleep(2 * (k + 1))
            continue
        if r.status_code == 200:
            return r
        if r.status_code in (403, 404, 410):
            return None
        last = requests.HTTPError(f"{url}: HTTP {r.status_code}")   # 5xx and the like: try again
        time.sleep(2 * (k + 1))
    raise last


def head_item(url: str, item_id: str, cache_dir: Path, subdir: str, log=print, allow_redirects=True) -> dict:
    """The download description of a file (size, ETag, Last-Modified) from a HEAD request, with retries. If the
    server cannot be reached but the file is already cached with its description, that description is used (so a
    bake from a complete cache works offline); otherwise the error is raised."""
    name = Path(url).name
    try:
        r = _head(url)
        if r is None:
            raise requests.HTTPError(f"{url}: not found on the server")
        return {"id": item_id, "url": r.url if allow_redirects else url, "kind": "current",
                "size": int(r.headers.get("Content-Length", 0)),
                "lastModified": r.headers.get("Last-Modified", ""),
                "etag": r.headers.get("ETag", "").strip('"')}
    except requests.RequestException as e:
        meta_path = Path(cache_dir) / subdir / (name + ".json")
        if (Path(cache_dir) / subdir / name).exists() and meta_path.exists():
            try:
                item = json.loads(meta_path.read_text())
                log(f"  {item_id}: server not reachable ({e}); using the cached copy")
                return item
            except ValueError:
                pass
        raise


def source_identity(cache_dir, subdir: str, url: str) -> dict:
    """etag, size and lastModified of a cached source file, from its <file>.json description ({} if there is none).
    Clip stamps keep it, so a clip is cut again when the source it was cut from has been replaced."""
    p = Path(cache_dir) / subdir / (Path(url).name + ".json")
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        return {}
    return {k: d.get(k) for k in ("etag", "size", "lastModified")}


def _cached_tile(tid: str, cache_dir) -> dict | None:
    """The description of a complete cached tile (from its .json), for use when the servers cannot be reached."""
    if cache_dir is None:
        return None
    d = Path(cache_dir) / "3dep13"
    for p in sorted(d.glob(f"USGS_13_{tid}*.tif.json")):
        if (d / p.name[:-5]).exists():
            try:
                return json.loads(p.read_text())
            except ValueError:
                return None
    return None


def resolve_tiles(cells, bounds=None, log=print, cache_dir=None) -> dict[tuple[int, int], dict]:
    """For each needed cell, the fixed "current" tile URL and its size and ETag (from a HEAD of that URL). Cells
    whose tile the server does not have (open ocean, outside the US) are left out: the baker treats them as nodata.
    A tile that is cached is used if the servers cannot be reached; a tile that cannot be found only because the
    network is down is an error, not nodata (a silent hole in the map). `bounds` is not used (kept so older callers
    still work): nothing about the bake's area is sent anywhere except the fixed tile names themselves.
    """
    out = {}
    for lat0, lon0 in cells:
        tid = usgs_tile_id(lat0, lon0)
        url = CURRENT_URL.format(id=tid)
        try:
            h = _head(url)
        except requests.RequestException as e:
            cached = _cached_tile(tid, cache_dir)
            if cached is None:
                raise RuntimeError(f"cannot reach the USGS server for tile {tid} ({e}) and it is not cached; "
                                   f"check the network and run again") from e
            log(f"  {tid}: server not reachable ({e}); using the cached copy")
            out[(lat0, lon0)] = cached
            continue
        if h is None:
            log(f"  {tid}: no 3DEP tile at {url} (treated as nodata)")
            continue
        out[(lat0, lon0)] = {
            "id": tid, "url": url, "kind": "current",
            "size": int(h.headers.get("Content-Length", 0)),
            "lastModified": h.headers.get("Last-Modified", ""),
            "etag": h.headers.get("ETag", "").strip('"'),
        }
    log(f"3DEP: {len(out)} of {len(cells)} tile(s) found: {', '.join(sorted(t['id'] for t in out.values()))}")
    return out


def _verify_tif(path: Path) -> None:
    import rasterio
    from rasterio.windows import Window
    with rasterio.open(path) as ds:
        if ds.count < 1 or ds.width < 10000 or ds.height < 10000:
            raise ValueError(f"unexpected raster shape {ds.width}x{ds.height}x{ds.count}")
        ds.read(1, window=Window(ds.width // 2, ds.height // 2, 16, 16))
        ds.read(1, window=Window(ds.width - 16, ds.height - 16, 16, 16))


def _check_space(folder: Path, need: int, what: str) -> None:
    """Stop early, with a clear message, if the drive cannot hold `need` more bytes (plus 5 % and 256 MB to spare)."""
    if need <= 0:
        return
    free = shutil.disk_usage(folder).free
    if free < need * 1.05 + (256 << 20):
        raise RuntimeError(f"not enough disk space for {what}: need about {need / 1e9:.1f} GB in {folder}, "
                           f"{free / 1e9:.1f} GB free. Free some space or use --cache on another drive.")


def download(tile: dict, cache_dir: Path, log=print, subdir: str = "3dep13",
             verify=None, extra_space: int = 0) -> Path:
    """Download (or reuse) one file. Resumes partial downloads with HTTP Range.
    `tile` needs "id", "url", and optionally "size" and "etag". `extra_space` is how many bytes more than the file's
    own size the caller will write afterwards (for example a clip of it), checked up front."""
    verify = verify or _verify_tif
    tdir = cache_dir / subdir
    tdir.mkdir(parents=True, exist_ok=True)
    name = tile.get("name") or Path(tile["url"]).name
    path = tdir / name
    meta_path = tdir / (name + ".json")
    if path.exists():
        try:
            meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
        except ValueError:
            meta = {}
        # A file without a description (a crash between the rename and the description) counts as the same if its
        # size is right: downloading half a gigabyte again for nothing is worse than trusting verify() below.
        same = (meta.get("etag", tile.get("etag")) == tile.get("etag") and
                (not tile.get("size") or path.stat().st_size == tile["size"]))
        if same:
            try:
                verify(path)
                log(f"  {tile['id']}: cached {path.stat().st_size / 1e6:.0f} MB")
                if not meta_path.exists():
                    meta_path.write_text(json.dumps(tile, indent=1))
                return path
            except Exception as e:  # noqa: BLE001
                log(f"  {tile['id']}: cached file is bad ({e}); downloading again")
        else:
            log(f"  {tile['id']}: source changed; downloading again")
        path.unlink()
        meta_path.unlink(missing_ok=True)
    part = path.with_name(path.name + ".part")
    part_meta = path.with_name(path.name + ".part.json")
    # A partial file from an older version of the source (its ETag differs) must not be continued.
    if part.exists():
        try:
            old = json.loads(part_meta.read_text()) if part_meta.exists() else {}
        except ValueError:
            old = {}
        if old.get("etag", tile.get("etag")) != tile.get("etag") or old.get("size", tile.get("size")) != tile.get("size"):
            log(f"  {tile['id']}: partial download is from another version; starting again")
            part.unlink()
    have0 = part.stat().st_size if part.exists() else 0
    _check_space(tdir, max(int(tile.get("size") or 0) - have0, 0) + extra_space, tile["id"])
    part_meta.write_text(json.dumps({"etag": tile.get("etag"), "size": tile.get("size")}))
    expected = int(tile.get("size") or 0)
    t0 = time.time()
    for attempt in range(8):
        have = part.stat().st_size if part.exists() else 0
        if expected and have == expected:
            break                                    # complete (an earlier run was interrupted after the last byte)
        if expected and have > expected:
            part.unlink()                            # cannot be a prefix of the file: start again
            have = 0
        headers = dict(UA)
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            with requests.get(tile["url"], headers=headers, stream=True, timeout=(30, 60)) as r:
                if r.status_code == 416:             # Range not satisfiable: the partial file is not a prefix
                    part.unlink(missing_ok=True)
                    raise requests.RequestException("server rejected the resume range; starting again")
                if have and r.status_code == 200:
                    have = 0  # server ignored Range: start over
                elif r.status_code not in (200, 206):
                    r.raise_for_status()
                total = have + int(r.headers.get("Content-Length", 0))
                with open(part, "ab" if have else "wb") as f:
                    done, last = have, 0.0
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        done += len(chunk)
                        if time.time() - last > 5:
                            last = time.time()
                            log(f"  {tile['id']}: {done / 1e6:.0f}/{total / 1e6:.0f} MB")
            if not expected or part.stat().st_size >= expected:
                break
            raise requests.RequestException(f"connection closed after {part.stat().st_size} of {expected} bytes")
        except (requests.RequestException, OSError) as e:
            if isinstance(e, OSError) and not isinstance(e, requests.RequestException) and getattr(e, "errno", None) == 28:
                raise RuntimeError(f"{name}: the disk is full ({e})") from e
            log(f"  {tile['id']}: download error ({e}), retry {attempt + 1}/8")
            time.sleep(min(30, 3 * (attempt + 1)))
    else:
        raise RuntimeError(f"could not download {tile['url']} (the partial file is kept; run again to resume)")
    if expected and part.stat().st_size != expected:
        got = part.stat().st_size
        part.unlink()
        raise RuntimeError(f"{name}: size {got} != {expected}; the partial file was removed, run again")
    part.replace(path)
    part_meta.unlink(missing_ok=True)
    try:
        verify(path)
    except Exception as e:  # noqa: BLE001
        path.unlink(missing_ok=True)
        raise RuntimeError(f"{name}: downloaded file failed its check ({e}); it was removed, run again") from e
    meta_path.write_text(json.dumps(tile, indent=1))
    log(f"  {tile['id']}: downloaded {path.stat().st_size / 1e6:.0f} MB "
        f"in {time.time() - t0:.0f} s")
    return path
