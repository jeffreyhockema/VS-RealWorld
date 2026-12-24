"""Stream snap: water lines moved onto the real channel wherever lidar detail shows it (docs/FORMAT.md "Lines", "Detail").

    python tools/baker/snap.py CELLS [--cache DIR] [--force] [--report FILE.json] [--only CELL ...] [--workers N]
    python tools/baker/snap.py CELLS --clean-from DIR --prev-report FILE.json --only CELL ...      (a re-snap, see below)

NHDPlus HR flowlines are generalised: a stretch can run straight 15 to 30 m from the creek it stands for. The mod carves
every water line as a channel, so a line off the creek cuts a slot through the ground with water standing a block above
its banks, and the real creek is left beside it. Where the lidar detail (<cell>.rwd) shows the ground at 1 m, this step
puts each line back on the channel the lidar shows, and drops the stretches where it shows none. It runs on a finished
folder (like basins.py) and rewrites the per-cell water-line files (<cell>.rwl) and coverage.json's waterLines entry.
Everything else in the folder stays as it is, and so does every line that is not on lidar ground (byte for byte).

The rules (all lengths in metres)
1. Which lines. Every line except artificial paths and lake paths (flag bits 1 and 3: they run through water areas) and
   wide rivers (width over SKIP_WIDTH_M: the lidar shows a river's surface as a flat plateau, not its channel). Only the
   stretches that are on lidar ground change: a point is on lidar ground when it is at least ELIG_EDGE_M inside the
   coverage of the .rwd (where the offset is whole: the .rwd fades to nothing over its last 20 m), is not in a lake or
   river area (wsurf), and has ground in all directions. Without any .rwd tile the line is not even read.
2. The ground is the mod's own: the 10 m elevation (Catmull-Rom, as detail.ground10 and CellStore.Sample) plus the
   detail offset, sampled at the detail grid (1/9 of 10 m) and bilinear between.
3. The line is resampled every SPACING_M (its own vertices kept) and a profile of that ground is taken across it at every
   point, from -(SEARCH_M + banks) to +(SEARCH_M + banks), every metre.
4. A channel candidate on a profile is a local minimum of the profile (smoothed over the line's width, at least 3 m)
   within SEARCH_M (20 m) of the line that is clearly lower than its banks: the lower of the two bank heights (the
   highest ground in a 6 m band starting half a width plus 1 m out from the candidate, each side) is at least MIN_PROM_M
   (0.3 m) above it, within BANK_REACH_M (14 m) each side. A flat plateau (a creek the lidar shows as flat water) is
   centred by the smoothing. Guards, from the elevation alone (never from the road map, so the output stays free of
   its licence): no candidate on ground under MIN_GROUND_M (1.5 m: the sea shelf), none in a level stretch wider than
   FLAT_MAX_M (20 m: a pond or a lake shore), and no track that jumps about: where its sideways steps average more
   than ROUGH_MAX_M (2.5 m) a point over ROUGH_WIN (7) points it is chasing terrace edges, road benches or field edges,
   and the stretch is uncertain: the line keeps its own vertices there (eased back over TAPER_M like any stretch not on
   lidar ground). Where no candidate exists at all, or the ground floor or pond guard leave none, the stretch is dropped.
5. The channel is followed along the line, not chosen point by point: a Viterbi path over each run of points on lidar
   ground picks, from the candidates (and a "no channel" state), the cheapest track. A candidate costs its height above
   the lowest candidate of its profile, less a bonus for its prominence, plus 1 cm a metre for distance from the line
   (a tie-break, so a line already on its creek stays there); moving sideways costs 0.08 m of height a metre (at most
   JUMP_M a step); entering or leaving "no channel" costs 0.5; "no channel" itself costs 1.0 a point.
6. Where no candidate exists the stretch is dropped, the line split there (a new record, with the next free feature id,
   for each piece after the first). A gap of at most GAP_M (30 m) with a channel on both sides is bridged: the sideways
   offset is interpolated across it (a culvert, a road fill, a blocked stretch). A piece left shorter than MIN_PIECE_M
   (20 m) after a drop is dropped as well.
7. The track is smoothed ([1 2 1]/4 on the sideways offsets) and eased back to the line over TAPER_M (30 m) towards any
   stretch that is not on lidar ground, so the line never jumps at the lidar's edge. A line whose track stays within
   QUIET_M (2 m) of it, with nothing dropped, is left exactly as it was.
8. Junctions: a line's end shared with other lines (NHD ends lines at the confluence node) is moved to the mean of the
   ends' snapped places when every line there has been snapped, so connected lines stay connected (the mod joins a
   line that ends at another's start); otherwise it stays where it was (eased in as in 7).
9. Water-surface heights: at every point of a touched line the surface is the lower of the line's own surface (interpolated along
   the line) and the lidar ground at that place (where there is none, the 10 m ground: a point added between two vertices
   can lie in a dip the line's own surface passes over); then never rising downstream (running
   minimum), never above the line's own value at the piece's start, and never above the lowest end of the snapped lines
   that flow into it (the baker's node cap, in its order: ids rise downstream). A line downstream that is not touched
   keeps its own start surface, so at such a junction the water can step up by what the lidar ground lies below the
   10 m ground; the mod lifts every vertex to just under the ground anyway.
   At least the sea's surface (1 m), as the baker clamps.
Re-snapping some cells (new lidar detail). Snapping the lines again from their snapped state would chase the old snap, so
with --clean-from DIR (a folder with the pre-snap .rwl files, as bake.py's snap-backup) and --prev-report (the report
of the snap that made them: it names the extra pieces a split line got), every line with a vertex in an --only cell goes
back to its pre-snap record (its extra pieces removed from every cell file) and is snapped again; every other line stays
as it is. A node shared with a line not re-snapped is joined to where that line's end now is. The folder's streamSnap
entry stays; the re-snap's counts are added to coverage.json as streamSnapRedo (a list).

No OSM data is read: the ditches beside roads are not excluded here (that would make the lines depend on ODbL data); the
report's spot checks look for them instead.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import time
from collections import OrderedDict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cellsplit  # noqa: E402
import detail  # noqa: E402
import rwc  # noqa: E402
from grid import cell_name, parse_cell_name  # noqa: E402

VERSION = "1.0"
KIND = cellsplit.KINDS["waterLines"]
M_PER_DEG = 111_195.0            # water.py _densify
SEA_SURFACE = 1.0                # water.py SEA_SURFACE
MAX_SPACING_M = 30.0             # water.py MAX_SPACING_M

SEARCH_M = 20.0
SKIP_WIDTH_M = 12.0
SPACING_M = 10.0
MIN_PROM_M = 0.3
BANK_REACH_M = 14.0         # how far each side the banks are looked for (a flat channel the lidar shows as water is
                             # as wide as the water: the rim is where the ground has risen by MIN_PROM_M)
JUMP_M = 8.0
LAMBDA = 0.08
OFFSET_PEN = 0.01
NONE_COST = 1.0
SWITCH_COST = 0.5
GAP_M = 30.0
MIN_PIECE_M = 20.0
ELIG_EDGE_M = 45.0
COVER_M = 25.0
TAPER_M = 30.0
QUIET_M = 2.0
MIN_GROUND_M = 1.5               # a channel is on land: no candidate (and no snapping) on ground lower than this (the sea shelf)
FLAT_TOL_M = 0.15                # ground within this of the candidate's is level with it
FLAT_MAX_M = 20.0                # a level stretch wider than this across the candidate is a pond, a lake or a bench, not a channel
ROUGH_WIN = 7                    # points (70 m) over which the track's sideways steps are averaged
ROUGH_MAX_M = 2.5                # a track that steps sideways more than this a point on average is chasing terrace edges, not a creek
STEP_M = 1.0                     # profile spacing
PROFILE_HALF = int(SEARCH_M + BANK_REACH_M)   # profile reaches this far each side: the search plus the banks
TANGENT_M = 12.0
FLAG_ARTIFICIAL, FLAG_LAKE_PATH = 2, 8

DS = detail.DETAIL_SPD
BLOCK = 1024                     # detail samples per block side (about 1.1 km)
BMARGIN = 64                     # samples of margin round a block (73 m: more than the profile and the 20 m fade)
DETAIL_M = M_PER_DEG / DS        # metres per detail sample (latitude direction)
_HEAD = struct.Struct("<IffI")


# ------------------------------------------------------------------ the ground (the mod's, at the detail grid)

class Block:
    __slots__ = ("g", "dist", "water", "I0", "J0")


class Ground:
    """Ground height (10 m ground plus detail offset), distance inside the detail's coverage and water-area fraction at
    any place, from blocks of the detail grid kept in a small cache."""

    def __init__(self, folder: Path, cache_blocks: int = 24):
        self.folder = Path(folder)
        self.elev = detail.Elev(folder)
        self.rwd: dict[str, rwc.Cell | None] = {}
        self.cache: OrderedDict = OrderedDict()
        self.max_blocks = cache_blocks

    def _rwd(self, cr: int, cc: int):
        name = cell_name(89 - cr, cc - 180)
        if name not in self.rwd:
            p = self.folder / f"{name}.rwd"
            self.rwd[name] = rwc.Cell(p) if p.exists() else None
        return self.rwd[name]

    def has_tile(self, I: int, J: int) -> bool:
        c = self._rwd(I // DS, J // DS)
        if c is None:
            return False
        _, ents = c.layers["dz"]
        tr, tc = (I % DS) // c.ts, (J % DS) // c.ts
        return ents[tr * c.tps + tc][1] > 0

    def touches(self, lat: np.ndarray, lon: np.ndarray) -> bool:
        """Whether any of the places is in a stored detail tile."""
        I = np.floor((90.0 - lat) * DS).astype(np.int64)
        J = np.floor((lon + 180.0) * DS).astype(np.int64)
        seen = set()
        for i, j in zip(I.tolist(), J.tolist()):
            ti, tj = i // 540, j // 540
            if (ti, tj) in seen:
                continue
            seen.add((ti, tj))
            if self.has_tile(i, j):
                return True
        return False

    def dz_window(self, I0: int, J0: int, h: int, w: int) -> np.ndarray:
        """The detail offset in metres (0 where there is none) over a window of detail samples."""
        out = np.zeros((h, w), np.float32)
        for cr in range(I0 // DS, (I0 + h - 1) // DS + 1):
            for cc in range(J0 // DS, (J0 + w - 1) // DS + 1):
                c = self._rwd(cr, cc)
                if c is None:
                    continue
                meta, ents = c.layers["dz"]
                ts, tps = c.ts, c.tps
                a0, a1 = max(I0, cr * DS), min(I0 + h, (cr + 1) * DS)
                b0, b1 = max(J0, cc * DS), min(J0 + w, (cc + 1) * DS)
                for tr in range((a0 - cr * DS) // ts, (a1 - 1 - cr * DS) // ts + 1):
                    for tc in range((b0 - cc * DS) // ts, (b1 - 1 - cc * DS) // ts + 1):
                        if ents[tr * tps + tc][1] == 0:
                            continue
                        t = c.tile_raw(tr, tc, "dz")
                        ti0, tj0 = cr * DS + tr * ts, cc * DS + tc * ts
                        r0, r1 = max(a0, ti0), min(a1, ti0 + ts)
                        s0, s1 = max(b0, tj0), min(b1, tj0 + ts)
                        raw = t[r0 - ti0:r1 - ti0, s0 - tj0:s1 - tj0]
                        v = raw.astype(np.float32) * np.float32(meta["scale"])
                        v[raw == meta["nodata"]] = 0
                        out[r0 - I0:r1 - I0, s0 - J0:s1 - J0] = v
        return out

    def _block(self, bi: int, bj: int):
        key = (bi, bj)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        I0, J0 = bi * BLOCK - BMARGIN, bj * BLOCK - BMARGIN
        n = BLOCK + 2 * BMARGIN
        # no stored tile under the block: nothing here is lidar ground (the 10 m ground alone is not enough to snap to)
        any_tile = any(self.has_tile(I, J) for I in range(max(I0, 0) // 540 * 540, I0 + n, 540)
                       for J in range(max(J0, 0) // 540 * 540, J0 + n, 540))
        blk = None
        if any_tile:
            from scipy import ndimage
            blk = Block()
            blk.I0, blk.J0 = I0, J0
            dz = self.dz_window(I0, J0, n, n)
            g = detail.ground10(self.elev, I0, J0, n, n)
            has = dz != 0
            g = g + dz
            # coverage: within COVER_M of a sample the detail changes (a flat patch of exactly 0 offset, a beach or a meadow
            # the 10 m ground already has right, is not a hole in it), and how far inside that is
            lat = 90.0 - (I0 + n / 2) / DS
            samp = (DETAIL_M, DETAIL_M * math.cos(math.radians(lat)))
            if has.any():
                cov = ndimage.distance_transform_edt(~has, sampling=samp) <= COVER_M
            else:
                cov = has
            if cov.all():
                dist = np.full((n, n), 1e4, np.float32)
            elif not cov.any():
                dist = np.zeros((n, n), np.float32)
            else:
                dist = ndimage.distance_transform_edt(cov, sampling=samp).astype(np.float32)
            blk.g, blk.dist = g.astype(np.float32), dist
            blk.water = detail.water10(self.elev, I0, J0, n, n).astype(np.float32)
        self.cache[key] = blk
        if len(self.cache) > self.max_blocks:
            self.cache.popitem(last=False)
        return blk

    def sample(self, lat: np.ndarray, lon: np.ndarray):
        """(ground m, metres inside the detail's coverage, water fraction) at the places; ground NaN where there is none,
        coverage 0 and water 0 where there is no detail block."""
        from scipy import ndimage
        lat, lon = np.asarray(lat, np.float64), np.asarray(lon, np.float64)
        u = (90.0 - lat) * DS - 0.5
        v = (lon + 180.0) * DS - 0.5
        bi = np.floor((u + 0.5) / BLOCK).astype(np.int64)
        bj = np.floor((v + 0.5) / BLOCK).astype(np.int64)
        g = np.full(lat.shape, np.nan)
        dist = np.zeros(lat.shape)
        wat = np.zeros(lat.shape)
        key = bi * 1_000_003 + bj
        for k in np.unique(key):
            sel = key == k
            i, j = int(bi[sel][0]), int(bj[sel][0])
            blk = self._block(i, j)
            if blk is None:
                continue
            co = np.stack([u[sel] - blk.I0, v[sel] - blk.J0])
            g[sel] = ndimage.map_coordinates(blk.g, co, order=1, mode="nearest")
            dist[sel] = ndimage.map_coordinates(blk.dist, co, order=1, mode="nearest")
            wat[sel] = ndimage.map_coordinates(blk.water, co, order=1, mode="nearest")
        return g, dist, wat

    def stored10(self, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        """The stored 10 m elevation at the places, as the baker sets a vertex's surface (NaN: no data, or a lake or river
        area, where the bed says nothing about the water)."""
        I = np.floor((90.0 - np.asarray(lat, np.float64)) * detail.SPD).astype(np.int64)
        J = np.floor((np.asarray(lon, np.float64) + 180.0) * detail.SPD).astype(np.int64)
        out = np.full(I.shape, np.nan)
        for k, (i, j) in enumerate(zip(I.tolist(), J.tolist())):
            if np.isnan(self.elev.window(i, j, 1, 1, "wsurf")[0, 0]):
                out[k] = self.elev.window(i, j, 1, 1)[0, 0]
        return out

    def close(self):
        self.elev.close()
        for c in self.rwd.values():
            if c is not None:
                c.close()


# ------------------------------------------------------------------ records

def parse_record(rec: bytes):
    n, w, d, flags = _HEAD.unpack_from(rec, 0)
    v = np.frombuffer(rec, dtype=rwc.LINE_VERTEX, count=n, offset=16)
    return n, w, d, flags, v


def build_record(w: float, d: float, flags: int, lat, lon, surf) -> bytes:
    v = np.empty(len(lat), dtype=rwc.LINE_VERTEX)
    v["lat"], v["lon"], v["surface"] = lat, lon, surf
    return _HEAD.pack(len(lat), w, d, flags) + v.tobytes()


def read_cell_file(path: Path):
    """(header, [(id, record bytes)]) of one per-cell .rwl."""
    data = path.read_bytes()
    h, pos = cellsplit._header(data, KIND.magic, path)
    items = []
    while pos < len(data):
        fid, n = cellsplit._IDLEN.unpack_from(data, pos)
        items.append((fid, data[pos + 8:pos + 8 + n]))
        pos += 8 + n
    return h, items


# ------------------------------------------------------------------ the channel on a profile

def candidates(prof: np.ndarray, width: float):
    """Channel candidates on profiles (rows: points; columns: -PROFILE_HALF .. PROFILE_HALF, one per STEP_M).
    Returns (cost, prominence): cost is inf where there is no candidate; columns outside +-SEARCH_M never are."""
    from scipy import ndimage
    P, M = prof.shape
    half = (M - 1) // 2
    sm_w = int(max(3, min(round(width), 9)))
    bad = ~np.isfinite(prof)
    cnt = (~bad).sum(axis=1)
    rm = np.where(bad, 0.0, prof).sum(axis=1) / np.maximum(cnt, 1)
    fill = np.where(bad, rm[:, None], prof)
    s = ndimage.uniform_filter1d(fill, sm_w, axis=1, mode="nearest")
    reach = int(BANK_REACH_M)
    cost = np.full((P, M), np.inf)
    prom = np.zeros((P, M))
    lo, hi = half - int(SEARCH_M), half + int(SEARCH_M)
    badf = ndimage.maximum_filter1d(bad.astype(np.float32), 2 * reach + 1, axis=1, mode="constant", cval=1.0)
    for j in range(lo, hi + 1):
        left = s[:, j - reach:j + 1].max(axis=1)
        right = s[:, j:j + reach + 1].max(axis=1)
        p = np.minimum(left, right) - s[:, j]
        ismin = (s[:, j] <= s[:, j - 1]) & (s[:, j] < s[:, j + 1])
        ok = ismin & (p >= MIN_PROM_M) & (badf[:, j] == 0) & (s[:, j] >= MIN_GROUND_M)
        # elevation-only guards against ponds and the sea shelf (see the module docstring)
        if ok.any():
            lev = np.abs(s - s[:, j:j + 1]) < FLAT_TOL_M
            run = np.cumprod(lev[:, j::-1], axis=1).sum(axis=1) + np.cumprod(lev[:, j:], axis=1).sum(axis=1) - 1
            ok &= run * STEP_M <= FLAT_MAX_M
        prom[:, j] = p
        cost[ok, j] = s[ok, j]
    best = cost.min(axis=1, keepdims=True)
    offs = np.abs(np.arange(M) - half) * STEP_M
    out = np.where(np.isfinite(cost), cost - np.where(np.isfinite(best), best, 0.0) - 0.3 * np.minimum(prom, 2.0)
                   + OFFSET_PEN * offs[None, :], np.inf)
    return out, prom


def viterbi(unary: np.ndarray, arc: np.ndarray) -> np.ndarray:
    """The cheapest channel track over a run of points: the column chosen at each point, or -1 for "no channel"."""
    K, M = unary.shape
    half = (M - 1) // 2
    lo, hi = half - int(SEARCH_M), half + int(SEARCH_M)
    idx = np.arange(lo, hi + 1)
    d = (idx - half) * STEP_M
    trans = LAMBDA * np.abs(d[:, None] - d[None, :])
    trans[np.abs(d[:, None] - d[None, :]) > JUMP_M] = np.inf
    u = unary[:, lo:hi + 1]
    N = len(idx)
    cost = np.empty((K, N + 1))
    back = np.empty((K, N + 1), np.int32)
    cost[0, :N] = u[0]
    cost[0, N] = NONE_COST
    back[0] = -2
    for k in range(1, K):
        prev = cost[k - 1]
        pc = prev[:N]
        tot = pc[:, None] + trans                     # [from, to]
        bf = tot.argmin(axis=0)
        bc = tot[bf, np.arange(N)]
        # from "no channel" into a candidate
        sw = prev[N] + SWITCH_COST
        use_none = sw < bc
        bc = np.where(use_none, sw, bc)
        bf = np.where(use_none, N, bf)
        cost[k, :N] = bc + u[k]
        back[k, :N] = bf
        # into "no channel": from a candidate (switch) or from itself
        cc = pc.min() + SWITCH_COST
        if cc < prev[N]:
            cost[k, N] = cc + NONE_COST
            back[k, N] = int(pc.argmin())
        else:
            cost[k, N] = prev[N] + NONE_COST
            back[k, N] = N
    path = np.empty(K, np.int32)
    j = int(cost[-1].argmin())
    for k in range(K - 1, -1, -1):
        path[k] = j
        j = int(back[k, j])
        if j == -2:
            break
    out = np.where(path == N, -1, path + lo)
    return out


# ------------------------------------------------------------------ one line

class Plan:
    """A line's resampled points and what became of each: state 0 kept as it was, 1 snapped, 2 dropped."""
    __slots__ = ("fid", "w", "d", "flags", "lat", "lon", "state", "arc", "s_up", "n0", "orig_lat", "orig_lon",
                 "moved_m", "ref_lat", "ref_lon", "shift")


def _arc(lat, lon, kx, ky):
    seg = np.hypot(np.diff(lon) * kx, np.diff(lat) * ky)
    return np.concatenate([[0.0], np.cumsum(seg)])


def plan_line(fid: int, rec: bytes, ground: Ground, dbg: dict | None = None):
    """A Plan for the line, or None when it is left exactly as it is (not eligible, not on lidar ground, or already on
    its channel)."""
    n, w, d, flags, v = parse_record(rec)
    if n < 2 or flags & (FLAG_ARTIFICIAL | FLAG_LAKE_PATH) or w > SKIP_WIDTH_M:
        return None
    lat, lon, sur = v["lat"].astype(np.float64), v["lon"].astype(np.float64), v["surface"].astype(np.float64)
    if not ground.touches(lat, lon):
        return None
    ky = M_PER_DEG
    kx = M_PER_DEG * math.cos(math.radians(float(lat.mean())))
    arc_v = _arc(lat, lon, kx, ky)
    L = float(arc_v[-1])
    if L < 5:
        return None
    # the points: the line's vertices and a point every SPACING_M between them (not within 3 m of a vertex)
    K = max(1, int(round(L / SPACING_M)))
    grid = np.linspace(0, L, K + 1)[1:-1]
    if len(grid):
        pos = np.searchsorted(arc_v, grid)
        near = np.minimum(np.abs(grid - arc_v[np.clip(pos - 1, 0, n - 1)]), np.abs(arc_v[np.clip(pos, 0, n - 1)] - grid))
        grid = grid[near > 3.0]
    arc_all = np.concatenate([arc_v, grid])
    vert_all = np.concatenate([np.arange(n), np.full(len(grid), -1)])
    o = np.argsort(arc_all, kind="stable")
    arc, vert = arc_all[o], vert_all[o]
    blat, blon = np.interp(arc, arc_v, lat), np.interp(arc, arc_v, lon)
    isv = vert >= 0
    blat[isv], blon[isv] = lat[vert[isv]], lon[vert[isv]]      # the line's own vertices, exactly
    P = len(arc)
    # tangent over +-TANGENT_M, normal to its left
    a_hi, a_lo = np.minimum(arc + TANGENT_M, L), np.maximum(arc - TANGENT_M, 0)
    tx = (np.interp(a_hi, arc_v, lon) - np.interp(a_lo, arc_v, lon)) * kx
    ty = (np.interp(a_hi, arc_v, lat) - np.interp(a_lo, arc_v, lat)) * ky
    nl = np.hypot(tx, ty)
    nl[nl == 0] = 1
    nx, ny = -ty / nl, tx / nl
    offs = np.arange(-PROFILE_HALF, PROFILE_HALF + 1) * STEP_M
    plat = blat[:, None] + ny[:, None] * offs[None, :] / ky
    plon = blon[:, None] + nx[:, None] * offs[None, :] / kx
    g, dist, wat = ground.sample(plat.ravel(), plon.ravel())
    g = g.reshape(P, -1)
    half = PROFILE_HALF
    dist_c = dist.reshape(P, -1)[:, half]
    wat = wat.reshape(P, -1)
    wat_c = wat[:, half]
    g[wat > 0.5] = np.nan                       # lake and river beds are the baker's, not the lidar's
    elig = (dist_c >= ELIG_EDGE_M) & (wat_c < 0.5) & np.isfinite(g[:, half]) & (np.nan_to_num(g[:, half], nan=-9) >= MIN_GROUND_M) \
        & (np.isfinite(g[:, half - int(SEARCH_M):half + int(SEARCH_M) + 1]).mean(axis=1) >= 0.5)
    if dbg is not None:
        dbg.update(arc=arc, elig=elig, dist_c=dist_c, g=g, wat_c=wat_c, blat=blat, blon=blon, nx=nx, ny=ny)
    if not elig.any():
        return None
    cost, _ = candidates(np.where(np.isfinite(g), g, np.nan), w)
    choice = np.full(P, -2, np.int32)             # -2: not on lidar ground; -1: no channel; else the profile column
    k = 0
    while k < P:
        if not elig[k]:
            k += 1
            continue
        e = k
        while e < P and elig[e]:
            e += 1
        choice[k:e] = viterbi(cost[k:e], arc[k:e])
        k = e
    # a track that jumps about is following terraces, road benches or field edges, not one creek: where its sideways
    # steps average more than ROUGH_MAX_M over ROUGH_WIN points the stretch has no channel
    from scipy import ndimage as _ndi
    stepm = np.zeros(P)
    offc = np.where(choice >= 0, (choice - half) * STEP_M, np.nan)
    both = (choice[1:] >= 0) & (choice[:-1] >= 0)
    stepm[1:][both] = np.abs(np.diff(offc))[both]
    valid = np.zeros(P)
    valid[1:] = both
    cnt = _ndi.uniform_filter1d(valid, ROUGH_WIN, mode="constant")
    rough = _ndi.uniform_filter1d(stepm, ROUGH_WIN, mode="constant") / np.maximum(cnt, 1e-9)
    choice[(choice >= 0) & (rough > ROUGH_MAX_M) & (cnt > 0.4)] = -2     # uncertain: the line stays as it was (eased back over TAPER_M)
    # short gaps with a channel on both sides: bridged by interpolating the sideways offset
    off = np.where(choice >= 0, (choice - half) * STEP_M, np.nan)
    k = 0
    while k < P:
        if choice[k] != -1:
            k += 1
            continue
        e = k
        while e < P and choice[e] == -1:
            e += 1
        if k > 0 and e < P and choice[k - 1] >= 0 and choice[e] >= 0 and arc[e] - arc[k - 1] <= GAP_M + SPACING_M:
            off[k:e] = np.interp(arc[k:e], [arc[k - 1], arc[e]], [off[k - 1], off[e]])
            choice[k:e] = half                    # (marked as having a channel; the offset is the interpolated one)
        k = e
    snapped = choice >= 0
    dropped = choice == -1
    if dbg is not None:
        dbg.update(choice=choice, off=off)
    # smoothing within runs of snapped points, then the taper towards stretches that are not on lidar ground
    sm = off.copy()
    for k in range(1, P - 1):
        if snapped[k - 1] and snapped[k] and snapped[k + 1]:
            sm[k] = (off[k - 1] + 2 * off[k] + off[k + 1]) / 4
    kept_arcs = arc[choice == -2]
    if len(kept_arcs):
        pos = np.searchsorted(kept_arcs, arc)
        dl = np.abs(arc - kept_arcs[np.clip(pos - 1, 0, len(kept_arcs) - 1)])
        dr = np.abs(kept_arcs[np.clip(pos, 0, len(kept_arcs) - 1)] - arc)
        wt = np.minimum(1.0, np.minimum(dl, dr) / TAPER_M)
        sm = np.where(snapped, sm * wt, sm)
    sm = np.where(snapped, sm, 0.0)
    if not dropped.any() and np.abs(sm).max() <= QUIET_M:
        return None
    pl = Plan()
    pl.fid, pl.w, pl.d, pl.flags = fid, w, d, flags
    pl.lat = blat + ny * sm / ky
    pl.lon = blon + nx * sm / kx
    pl.state = np.where(dropped, 2, np.where(snapped, 1, 0)).astype(np.int8)
    pl.arc = arc
    pl.s_up = np.interp(arc, arc_v, sur)
    pl.orig_lat, pl.orig_lon = lat, lon
    pl.n0 = n
    pl.moved_m = np.abs(sm)
    pl.ref_lat, pl.ref_lon = blat, blon
    pl.shift = sm
    return pl


# ------------------------------------------------------------------ junctions, surfaces, pieces

def reconcile(plans: dict, ends: dict, cur_end: dict | None = None) -> int:
    """Moves the ends of snapped lines that meet at a node to one place (see rule 8). Returns the nodes joined."""
    joined = 0
    for key, members in ends.items():
        snapped = []
        pinned = False
        fixed = []
        for fid, which in members:
            pl = plans.get(fid)
            if pl is None:
                pinned = True
                if cur_end and (fid, which) in cur_end:
                    fixed.append(cur_end[(fid, which)])      # a line left as it is now: where its end stands
                continue
            k = 0 if which == 0 else len(pl.arc) - 1
            if pl.state[k] == 1:
                snapped.append((pl, k))
            elif pl.state[k] == 0:
                pinned = True
            # a dropped end no longer reaches the node
        if not snapped:
            continue
        if pinned:
            target = (float(np.mean([f[0] for f in fixed])), float(np.mean([f[1] for f in fixed]))) if fixed else key
        else:
            target = (float(np.mean([pl.lat[k] for pl, k in snapped])), float(np.mean([pl.lon[k] for pl, k in snapped])))
        kx = M_PER_DEG * math.cos(math.radians(target[0]))
        for pl, k in snapped:
            dlat, dlon = target[0] - pl.lat[k], target[1] - pl.lon[k]
            if dlat == 0 and dlon == 0:
                continue
            dist = np.abs(pl.arc - pl.arc[k])
            f = np.clip(1.0 - dist / TAPER_M, 0.0, 1.0) * (pl.state == 1)
            f[k] = 1.0
            pl.lat = pl.lat + dlat * f
            pl.lon = pl.lon + dlon * f
            pl.lat[k], pl.lon[k] = target
        joined += len(snapped) > 1
    return joined


def finish(pl: Plan, ground: Ground):
    """The pieces a plan comes to, each {a, b (its points), lat, lon, s (surface), g (ground), snapped}: the surface before
    the node caps of run() (the line's own, lowered to the ground wherever it is known, never rising)."""
    keep = pl.state != 2
    pieces = []
    P = len(pl.arc)
    k = 0
    while k < P:
        if not keep[k]:
            k += 1
            continue
        e = k
        while e < P and keep[e]:
            e += 1
        pieces.append((k, e))
        k = e
    g, _, _ = ground.sample(pl.lat, pl.lon)
    away = ~np.isfinite(g)                           # no lidar near: the 10 m ground is the ground there
    if away.any():
        g[away] = ground.stored10(pl.lat[away], pl.lon[away])
    out = []
    for (a, b) in pieces:
        snapped = pl.state[a:b] == 1
        length = float(pl.arc[b - 1] - pl.arc[a])
        cut_here = a > 0 or b < P
        if b - a < 2 or (cut_here and snapped.any() and length < MIN_PIECE_M):
            continue                                 # (a stub left by a drop)
        gm = np.where(np.isfinite(g[a:b]), g[a:b], np.inf)      # (the running minimum below smooths a noisy bed)
        up = pl.s_up[a:b]
        s = np.minimum(up, gm)       # (every point of a touched line, not only the snapped: a resampled point's own surface
                                     # can stand above the ground beside the line, and the mod would raise a dyke to it)
        s = np.minimum.accumulate(np.minimum(s, up[0]))
        out.append({"a": a, "b": b, "lat": pl.lat[a:b].copy(), "lon": pl.lon[a:b].copy(), "s": s, "g": g[a:b].copy(),
                    "snapped": snapped})
    return out


# ------------------------------------------------------------------ the step

CHUNK = 400         # lines (neighbours, in spatial order) a worker takes at a time
_GROUND = None      # a worker's ground


def _open_ground(folder):
    global _GROUND
    _GROUND = Ground(Path(folder))


def _plan_chunk(lines):
    return [pl for pl in (plan_line(fid, rec, _GROUND) for fid, rec in lines) if pl is not None]


def _finish_chunk(plans):
    return [(pl.fid, finish(pl, _GROUND)) for pl in plans]


class _Workers:
    """The lines' work (each line on its own, so the result is the same with any number) in `n` processes; 1: in this one."""

    def __init__(self, folder: Path, n: int):
        self.pool = None
        if n > 1:
            from multiprocessing import get_context
            self.pool = get_context("spawn").Pool(n, _open_ground, (str(folder),))
        else:
            _open_ground(folder)

    def map(self, f, chunks):
        return self.pool.imap(f, chunks) if self.pool else map(f, chunks)

    def close(self):
        global _GROUND
        if self.pool:
            self.pool.terminate()
            self.pool.join()
        elif _GROUND is not None:
            _GROUND.close()
            _GROUND = None



def sha256_file(p: Path) -> str:
    return cellsplit.sha256_file(p)


def _cells_of_vertices(rec: bytes) -> set:
    v = parse_record(rec)[4]
    return {cell_name(int(a), int(b)) for a, b in set(zip(np.floor(v["lat"]).astype(int).tolist(),
                                                           np.floor(v["lon"]).astype(int).tolist()))}


def load_originals(clean_from: Path, only: set, log=print) -> dict:
    """({id: pre-snap record} of the lines with a vertex in one of the cells `only`, {id: (start, end)} of every line), from
    the pre-snap per-cell files."""
    out: dict[int, bytes] = {}
    all_ends: dict[int, tuple] = {}
    seen: set = set()
    for p in cellsplit.cell_files(Path(clean_from), KIND):
        _, items = read_cell_file(p)
        for fid, rec in items:
            if fid in seen:
                continue
            seen.add(fid)
            n = struct.unpack_from("<I", rec, 0)[0]
            all_ends[fid] = (struct.unpack_from("<dd", rec, 16), struct.unpack_from("<dd", rec, 16 + (n - 1) * 20))
            if only & _cells_of_vertices(rec):
                out[fid] = rec
    log(f"snap: {len(out)} pre-snap line(s) with a vertex in {', '.join(sorted(only))}")
    return out, all_ends


def run(folder: Path, force: bool = False, report: Path | None = None, only: set | None = None, box=None, log=print,
        clean_from: Path | None = None, prev_report: Path | None = None, workers: int = 1) -> dict:
    t0 = time.time()
    folder = Path(folder)
    cov_path = folder / "coverage.json"
    cov = json.loads(cov_path.read_text()) if cov_path.exists() else {}
    files = cellsplit.cell_files(folder, KIND)
    if not files:
        log("snap: no per-cell water-line files (.rwl) here (run cellsplit.py split first); nothing to do")
        return {}
    if not any(folder.glob("*.rwd")):
        log("snap: no lidar detail (.rwd) in this folder; nothing to do")
        return {}
    if cov.get("streamSnapInProgress"):
        raise SystemExit("snap: an earlier snap stopped while it swapped this folder's .rwl files in, so they are a mix of "
                         "snapped and unsnapped lines: split the water lines again (cellsplit.py split) and run snap again")
    if clean_from is not None:
        if not only or prev_report is None:
            raise SystemExit("snap: --clean-from needs --only (the cells to re-snap) and --prev-report")
    elif cov.get("streamSnap") and not force:
        log(f"snap: this folder's lines were already snapped ({cov['streamSnap'].get('snapVersion')}); --force snaps them again")
        return {}
    # every line once, with the cells it is in
    cell_items: dict[str, list] = {}
    headers: dict[str, dict] = {}
    recs: dict[int, bytes] = {}
    for p in files:
        h, items = read_cell_file(p)
        headers[p.stem] = h
        cell_items[p.stem] = items
        for fid, rec in items:
            recs.setdefault(fid, rec)
    cur_end: dict[tuple, tuple] = {}        # (line id, 0 start / 1 end) -> where a line that is not re-snapped now ends
    originals: dict[int, bytes] = {}
    orig_ends: dict[int, tuple] = {}
    stale: set = set()
    if clean_from is not None:
        originals, orig_ends = load_originals(clean_from, only, log)
        prev = {l["id"]: l["newIds"] for l in json.loads(Path(prev_report).read_text())["lines"]}
        for fid in originals:
            stale |= set(prev.get(fid, [])[1:])
        for fid, rec in recs.items():
            if fid not in originals:
                n = struct.unpack_from("<I", rec, 0)[0]
                cur_end[(fid, 0)] = struct.unpack_from("<dd", rec, 16)
                cur_end[(fid, 1)] = struct.unpack_from("<dd", rec, 16 + (n - 1) * 20)
        for fid in stale:
            recs.pop(fid, None)
        recs.update(originals)
        log(f"snap: {len(originals)} line(s) back to their pre-snap records, {len(stale)} extra piece(s) of them removed")
    ids = sorted(recs)
    log(f"snap: {len(files)} cell file(s), {len(ids)} lines read in {time.time() - t0:.0f} s")
    # the line ends, to join where they meet
    ends: dict[tuple, list] = {}
    for fid in ids:
        rec = recs[fid]
        n = struct.unpack_from("<I", rec, 0)[0]
        a = struct.unpack_from("<dd", rec, 16)
        b = struct.unpack_from("<dd", rec, 16 + (n - 1) * 20)
        if fid in orig_ends:                 # (a re-snap: the nodes as they were before any snap)
            a, b = orig_ends[fid]
        ends.setdefault(a, []).append((fid, 0))
        ends.setdefault(b, []).append((fid, 1))
    ends = {k: m for k, m in ends.items() if len(m) > 1}
    # candidates in spatial order (the ground blocks are cached)
    order = []
    for fid in ids:
        n = struct.unpack_from("<I", recs[fid], 0)[0]
        lat, lon = struct.unpack_from("<dd", recs[fid], 16)
        order.append((math.floor(lat * 100), math.floor(lon * 100), fid))
    order.sort()
    plans: dict[int, Plan] = {}
    todo = []
    for _, _, fid in order:
        if clean_from is not None:
            if fid not in originals:
                continue
        elif only is not None:
            lat, lon = struct.unpack_from("<dd", recs[fid], 16)
            if cell_name(math.floor(lat), math.floor(lon)) not in only:
                continue
        if box is not None:
            lat, lon = struct.unpack_from("<dd", recs[fid], 16)
            if not (box[0] <= lat <= box[2] and box[1] <= lon <= box[3]):
                continue
        todo.append(fid)
    last = time.time()
    work = _Workers(folder, workers if len(todo) > CHUNK else 1)
    for k, part in enumerate(work.map(_plan_chunk, [[(f, recs[f]) for f in todo[c:c + CHUNK]] for c in range(0, len(todo), CHUNK)])):
        plans.update((pl.fid, pl) for pl in part)
        if time.time() - last > 60:
            log(f"  {min((k + 1) * CHUNK, len(todo))}/{len(todo)} lines, {len(plans)} changing, {time.time() - t0:.0f} s")
            last = time.time()
    log(f"  {len(plans)} line(s) change of {len(ids)} ({time.time() - t0:.0f} s)")
    joined = reconcile(plans, ends, cur_end)
    # new records
    next_id = max(max(ids) + 1, max((h.get("total", 0) for h in headers.values()), default=0))
    new_recs: dict[int, list] = {}          # original id -> [(id, record bytes, box)]
    st = {"lines": len(ids), "linesTouchedByLidar": len(plans), "linesRemoved": 0, "piecesAdded": 0, "junctionsJoined": joined,
          "verticesBefore": 0, "verticesAfter": 0, "verticesMoved3m": 0, "verticesMoved10m": 0, "droppedKm": 0.0,
          "snappedKm": 0.0, "surfaceAboveGround": 0, "surfaceAtSeaClamp": 0}
    # the surfaces (the ground blocks are cached, so in spatial order), then the node caps in the baker's order (upstream
    # first: ids rise downstream): a line's start is never above the lowest end of the snapped lines that flow into it
    pieces_of = {}
    touched = [f for f in todo if f in plans]
    for part in work.map(_finish_chunk, [[plans[f] for f in touched[c:c + CHUNK // 20]] for c in range(0, len(touched), CHUNK // 20)]):
        pieces_of.update(part)
    node_surface: dict[tuple, float] = {}
    for fid in sorted(plans):
        pl = plans[fid]
        P = len(pl.arc)
        for pc in pieces_of[fid]:
            if pc["a"] == 0:
                cap = node_surface.get((float(pl.orig_lat[0]), float(pl.orig_lon[0])))
                if cap is not None:
                    pc["s"] = np.minimum(pc["s"], cap)
            pc["s"] = np.maximum(pc["s"], SEA_SURFACE)
            pc["s"] = np.minimum.accumulate(pc["s"])
            if pc["b"] == P:
                key = (float(pl.orig_lat[-1]), float(pl.orig_lon[-1]))
                node_surface[key] = min(node_surface.get(key, np.inf), float(pc["s"][-1]))
    rep = []
    for fid in sorted(plans):
        pl = plans[fid]
        n, w, d, flags, v = parse_record(recs[fid])
        items = []
        for k, pc in enumerate(pieces_of[fid]):
            if k == 0:
                nid = fid
            else:
                nid = next_id
                next_id += 1
                st["piecesAdded"] += 1
            la, lo, s = pc["lat"], pc["lon"], pc["s"].astype(np.float32)
            items.append((nid, build_record(w, d, flags, la, lo, s),
                          (float(la.min()), float(la.max()), float(lo.min()), float(lo.max()))))
            st["verticesAfter"] += len(la)
            gg = np.where(np.isfinite(pc["g"]), pc["g"], np.inf)
            st["surfaceAboveGround"] += int(np.sum(pc["snapped"] & (s > gg + 0.125) & (s > SEA_SURFACE + 1e-4)))
            st["surfaceAtSeaClamp"] += int(np.sum(pc["snapped"] & (s <= SEA_SURFACE + 1e-4) & (gg < SEA_SURFACE - 0.125)))
        st["verticesBefore"] += n
        new_recs[fid] = items
        if not items:
            st["linesRemoved"] += 1
        seg = np.diff(pl.arc)
        dropped_len = float(seg[(pl.state[:-1] == 2) | (pl.state[1:] == 2)].sum()) if len(seg) else 0.0
        st["droppedKm"] += dropped_len / 1000
        st["snappedKm"] += float(seg[(pl.state[:-1] == 1) & (pl.state[1:] == 1)].sum()) / 1000
        mv = pl.moved_m[pl.state == 1]
        st["verticesMoved3m"] += int((mv > 3).sum())
        st["verticesMoved10m"] += int((mv > 10).sum())
        if report is not None:
            rep.append({"id": fid, "width": round(float(w), 2), "flags": int(flags), "n": int(n), "points": int(len(pl.arc)),
                        "lat": round(float(pl.orig_lat[0]), 6), "lon": round(float(pl.orig_lon[0]), 6),
                        "lengthM": round(float(pl.arc[-1]), 1), "snappedPts": int((pl.state == 1).sum()),
                        "droppedPts": int((pl.state == 2).sum()), "maxMoveM": round(float(pl.moved_m.max()), 1),
                        "meanMoveM": round(float(mv.mean()) if len(mv) else 0.0, 1), "pieces": len(items),
                        "newIds": [i for i, _, _ in items]})
    st["verticesMoved3mShare"] = round(st["verticesMoved3m"] / max(1, st["verticesAfter"]), 4)
    log(f"  junctions joined {joined}; {st['linesRemoved']} line(s) removed, {st['piecesAdded']} piece(s) added, "
        f"{st['droppedKm']:.1f} km dropped, {st['snappedKm']:.1f} km snapped ({time.time() - t0:.0f} s)")
    work.close()

    # the cell files: every piece in every cell its box touches
    present = {p.stem for p in files}
    have_cells = {p.stem for p in folder.glob("*.rwc")}
    place: dict[str, dict[int, bytes]] = {}
    skipped = 0
    for fid, items in new_recs.items():
        for nid, rec, box in items:
            for la0, lo0 in cellsplit.cells_of_box(box):
                nm = cell_name(la0, lo0)
                if nm in present or nm in have_cells:
                    place.setdefault(nm, {})[nid] = rec
                else:
                    skipped += 1
    if clean_from is not None:
        for fid in originals:                    # a line back to its pre-snap record that did not change: placed as it was
            if fid not in plans:
                n = struct.unpack_from("<I", originals[fid], 0)[0]
                v = np.frombuffer(originals[fid], dtype=rwc.LINE_VERTEX, count=n, offset=16)
                new_recs[fid] = [(fid, originals[fid], (float(v["lat"].min()), float(v["lat"].max()),
                                                        float(v["lon"].min()), float(v["lon"].max())))]
                for la0, lo0 in cellsplit.cells_of_box(new_recs[fid][0][2]):
                    nm = cell_name(la0, lo0)
                    if nm in present or nm in have_cells:
                        place.setdefault(nm, {})[fid] = originals[fid]
    baked_ids = set(new_recs) | stale
    template = headers[sorted(headers)[0]]
    entries = {e["name"]: e for e in cov.get("waterLines", {}).get("cells", [])}
    changed_files = 0
    names = sorted(present | set(place))
    # every new file is written (.new) before any is swapped in: a stop while writing leaves the folder as it was, and
    # the swaps, all at the end, are marked in coverage.json until they are done
    swaps: list[tuple[Path, Path | None]] = []
    for nm in names:
        old = cell_items.get(nm, [])
        keep = [(fid, rec) for fid, rec in old if fid not in baked_ids]
        merged = dict(keep)
        merged.update(place.get(nm, {}))
        fin = sorted(merged.items())
        if nm in present and fin == old:
            continue
        p = folder / f"{nm}{KIND.ext}"
        if not fin:
            if p.exists():
                swaps.append((p, None))
            entries.pop(nm, None)
            changed_files += 1
            continue
        h = dict(headers.get(nm) or template)
        la0, lo0 = parse_cell_name(nm)
        h.update({"cell": nm, "lat0": la0, "lon0": lo0, "count": len(fin), "streamSnap": VERSION})
        tmp = p.with_name(p.name + ".new")
        size = cellsplit._write_cell_file(tmp, KIND, h, fin)
        swaps.append((p, tmp))
        entries[nm] = {"name": nm, "bytes": size, "sha256": sha256_file(tmp), "count": len(fin)}
        changed_files += 1
    if swaps and (cov_path.exists() or cov):
        cov["streamSnapInProgress"] = True
        mark = cov_path.with_name("coverage.json.new")
        mark.write_text(json.dumps(cov, indent=1))
        os.replace(mark, cov_path)
    for p, tmp in swaps:
        if tmp is None:
            p.unlink()
        else:
            os.replace(tmp, p)
    cov.pop("streamSnapInProgress", None)
    st["cellFilesRewritten"] = changed_files
    st["piecesOutsideTheFolder"] = skipped
    st["seconds"] = round(time.time() - t0, 1)
    wl = dict(cov.get("waterLines", {"format": cellsplit.CELL_FORMAT}))
    final_ids = set(recs) - stale - {f for f, items in new_recs.items() if not items}
    for items in new_recs.values():
        final_ids |= {i for i, _, _ in items}
    wl["count"] = len(final_ids)
    wl["cells"] = [entries[k] for k in sorted(entries)]
    cov["waterLines"] = wl
    info = dict(st, snapVersion=VERSION, params={
        "searchM": SEARCH_M, "minProminenceM": MIN_PROM_M, "spacingM": SPACING_M, "gapM": GAP_M, "minPieceM": MIN_PIECE_M,
        "skipWidthM": SKIP_WIDTH_M, "eligibleEdgeM": ELIG_EDGE_M, "quietM": QUIET_M})
    if clean_from is not None:
        info.update(cells=sorted(only), linesRestored=len(originals), extraPiecesRemoved=len(stale))
        cov.setdefault("streamSnapRedo", []).append(info)
    else:
        cov["streamSnap"] = info
    if cov_path.exists() or cov:
        tmp = cov_path.with_name("coverage.json.new")
        tmp.write_text(json.dumps(cov, indent=1))
        os.replace(tmp, cov_path)
    if report is not None:
        Path(report).write_text(json.dumps({"stats": st, "lines": rep}, indent=1))
    log(f"snap: {changed_files} cell file(s) rewritten, {len(plans)} lines changed, {time.time() - t0:.0f} s")
    return st


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cells", type=Path, help="a bake folder (per-cell .rwl and the lidar detail .rwd)")
    ap.add_argument("--cache", type=Path, default=None, help="(accepted for bake.py's step loop; not used)")
    ap.add_argument("--force", action="store_true", help="snap a folder whose lines were already snapped")
    ap.add_argument("--report", type=Path, default=None, help="write per-line results (JSON) here")
    ap.add_argument("--only", nargs="*", default=None, help="only lines starting in these cells (nXXwYYY)")
    ap.add_argument("--clean-from", type=Path, default=None, help="folder with the pre-snap .rwl files: re-snap from them "
                    "the lines with a vertex in the --only cells (needs --prev-report)")
    ap.add_argument("--prev-report", type=Path, default=None, help="the --report of the snap that made the current lines")
    ap.add_argument("--box", nargs=4, type=float, default=None, metavar=("S", "W", "N", "E"),
                    help="only lines whose first vertex is in this box (a trial run)")
    ap.add_argument("--workers", type=int, default=6, help="processes (about 1.3 GB each)")
    a = ap.parse_args(argv)
    run(a.cells, force=a.force, report=a.report, only={c.lower() for c in a.only} if a.only else None, box=a.box,
        clean_from=a.clean_from, prev_report=a.prev_report, workers=a.workers)


if __name__ == "__main__":
    main()
