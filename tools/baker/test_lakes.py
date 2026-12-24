"""lakes.fit and water.build_areas on made-up ground: `python tools/baker/test_lakes.py` (no network, seconds)."""
from __future__ import annotations

import sys

import numpy as np
import shapely

import bake
import grid
import lakes
import water

FAIL = 0


def check(ok, what):
    global FAIL
    print(("ok    " if ok else "FAIL  ") + what)
    FAIL += not ok


def box(m, r0, c0, r1, c1):
    """The outline of the samples r0..r1, c0..c1 of a mosaic."""
    lon, lat = lambda c: (m.J0 + c) / grid.SPD - 180, lambda r: 90 - (m.I0 + r) / grid.SPD
    return shapely.box(lon(c0), lat(r1), lon(c1), lat(r0))


def ground(h=400, w=400):
    """A valley: a plain at 100 m, in it a reservoir at 60 m held by a dam (columns 200-209, crest 70 m) over a river at 20 m."""
    e = np.full((h, w), 100.0, np.float32)
    e[100:200, 50:200] = 60
    e[60:100, 50:200] = np.linspace(100, 60.5, 40)[:, None]       # its bare shore, inside the outline of the full lake
    e[100:200, 200:210] = 70
    e[100:200, 210:400] = 20
    return e


def main():
    m = bake.Mosaic(540000, 700000, 400, 400, True)
    m.e[:] = ground()
    full = box(m, 70, 50, 200, 200)
    s, keep, st, _ = lakes.fit(m.e, lakes.burn(full, (m.I0, m.J0, 400, 400)))
    check(s == 60 and keep[150, 100] and not keep[75, 100] and st["hang"] == 0, "a reservoir below its full pool: the lake's level, its bare shore stays dry")
    dam = box(m, 100, 195, 200, 230)
    s, keep, st, _ = lakes.fit(m.e, lakes.burn(dam, (m.I0, m.J0, 400, 400)))
    check(not np.isfinite(s) or not (keep & (m.e < s - lakes.HANG_M)).any(), "an outline over the dam: no water hangs down its face")
    face = ground(); face[100:200, 210:216] = (66, 61, 58, 50, 40, 30)
    s, keep, _, _ = lakes.fit(face, lakes.burn(box(m, 100, 60, 200, 230), (m.I0, m.J0, 400, 400)))
    check(s == 60 and keep[150, 100] and not keep[:, 210:].any(), "no scraps of water on the dam's sloping face")
    canyon = ground(); canyon[60:70, 50:200] = 100; canyon[70:200, 50:200] = np.linspace(100, 62, 150)[None, :]; canyon[135:165, 192:200] = 60
    canyon[100:200, 200:210] = 110
    s, keep, _, _ = lakes.fit(canyon, lakes.burn(full, (m.I0, m.J0, 400, 400)))
    check(s <= 62.5 and keep[150, 195] and not keep[150, 100] and not (keep & (s - canyon > lakes.DEEP_M)).any(), "a reservoir surveyed nearly empty (a canyon floor, a pool at the dam): "
          "the pool's level, not the canyon's middle height")
    slope = np.tile(np.linspace(300, 0, 400, dtype=np.float32)[:, None], (1, 400))
    s, keep, _, _ = lakes.fit(slope, lakes.burn(box(m, 50, 100, 350, 104), (m.I0, m.J0, 400, 400)))
    check(not np.isfinite(s) and not keep.any(), "a pond mapped down a mountainside is no pond")
    bowl = ground(); bowl[140:160, 90:120] = 40
    s, keep, _, _ = lakes.fit(bowl, lakes.burn(full, (m.I0, m.J0, 400, 400)))
    check(s == 60 and keep[150, 100], "a hollow in the lake's own bed holds water")
    two = ground(); two[100:200, 50:90] = 61.4
    s, keep, _, _ = lakes.fit(two, lakes.burn(full, (m.I0, m.J0, 400, 400)))
    check(s == 60 and keep[150, 70], "a lake surveyed on two days, 1.4 m apart, is one lake")

    two = ground(); two[100:200, 50:80] = 52; two[100:200, 80:84] = (53, 55, 57, 59)
    s, keep, _, pools = lakes.fit(two, lakes.burn(full, (m.I0, m.J0, 400, 400)))
    check(s == 60 and keep[150, 60] and not pools, "a part surveyed 8 m lower in a dry year is the same lake, not a pool below a dam")
    ponds = ground(); ponds[100:200, 50:200] = 61; ponds[102:198, 52:120] = 60; ponds[102:198, 122:198] = 57.5
    s, keep, _, pools = lakes.fit(ponds, lakes.burn(box(m, 100, 50, 200, 200), (m.I0, m.J0, 400, 400)))
    check({s, *(h for h, *_ in pools)} == {57.5, 60}, "two ponds with a dike between keep their own heights")

    river = ground()
    river[100:200, 200:210] += np.random.default_rng(1).random((100, 10), np.float32) * 0.5     # a dam's top is never as level as water
    river[100:200, 360:362] = 23            # a bridge over the river cuts off a small arm
    chain = box(m, 100, 50, 200, 366)       # one outline over the reservoir, the dam and the river below it
    s, keep, _, pools = lakes.fit(river, lakes.burn(chain, (m.I0, m.J0, 400, 400)))
    got = np.full((400, 400), np.nan)
    got[keep] = s
    for h, g, part in pools:
        got[g][part] = h
    check(got[150, 100] == 60 and got[150, 300] == 20 and np.isnan(got[150, 205]), "one outline over two pools: each at its own height, the dam dry")
    check(got[150, 364] == 20, "... and a small arm beyond a bridge at its pool's")
    m.e[:] = river
    no, ws = np.zeros((400, 400), bool), np.full((400, 400), np.nan, np.float32)
    water.build_areas({"id": np.arange(1.0), "ftype": np.array([9390]), "geom": np.array([chain], dtype=object)}, m, ~no, no, no, 10.3,
                      log=lambda *_: None, ocean=no, wsurf=ws, block=130)
    check(ws[150, 100] == 60 and ws[150, 300] == 20 and np.isnan(ws[150, 205]) and m.e[150, 300] <= 19, "... and the baker makes them so")

    steps = ground()        # above the reservoir the river comes in at 62 m and falls 0.009 m a sample
    steps[100:200, 0:50] += np.random.default_rng(2).random((100, 50), np.float32)
    steps[143:157, 0:60] = 62 - 0.009 * np.arange(60, dtype=np.float32)
    arm = box(m, 100, 2, 200, 200)
    s, keep, _, pools = lakes.fit(steps, lakes.burn(arm, (m.I0, m.J0, 400, 400)))
    got = np.full((400, 400), np.nan)
    got[keep] = s
    for h, g, part in pools:
        got[g][part] = h
    check(got[150, 150] == 60 and np.nanmax(np.abs(got[145:155, 6:46] - steps[145:155, 6:46])) <= 0.5 and np.isfinite(got[145:155, 6:46]).all()
          and np.isnan(got[120, 20]), "a gentle river into the lake, inside its outline, runs down in small steps")

    # the same reservoir drawn twice: the coarser outline's slivers lie on the banks
    inner = box(m, 95, 52, 200, 198)
    polys = {"id": np.arange(3.0), "ftype": np.array([390, 436, 390]), "geom": np.array([full, inner, dam], dtype=object)}
    for block in (4096, 130):
        m.e[:] = ground()
        no = np.zeros((400, 400), bool)
        ws = np.full((400, 400), np.nan, np.float32)
        st = water.build_areas(polys, m, ~no, no, no, 10.3, log=lambda *_: None, ocean=no, wsurf=ws, block=block)
        g = ground()
        wet = np.isfinite(ws)
        check(np.unique(ws[wet & (np.arange(400) < 200)]).tolist() == [60.0], f"drawn twice, one level (blocks of {block})")
        check(not (wet & (g > 62)).any() or not (ws[wet] < g[wet] - 6).any(), f"no bank dug away (blocks of {block})")
        check(not (wet & (ws - g > lakes.HANG_M)).any(), f"no water in the air (blocks of {block})")
        check((m.e[~wet] == g[~wet]).all() and (m.e[wet] <= ws[wet] - 1).all(), f"dry ground untouched, every bed at least 1 m down (blocks of {block})")
    print("FAILED" if FAIL else "all passed")
    return FAIL


if __name__ == "__main__":
    sys.exit(main())
