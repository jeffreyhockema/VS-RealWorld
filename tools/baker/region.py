"""The region a bake is for: a short tag that names the cached source clips, and the lon/lat box they are cut to.

Every source that is clipped once and kept in the cache (LANDFIRE, PRISM, the Coastal Relief Model, the fire disturbance
stack) cuts its clip to `box()` and names it with `tag()`, so the clips of several regions sit side by side in one cache
and a bake of one state never re-cuts another's.

- A bake with `--state` sets the region from the state and its buffered coverage (`set_for_state`).
- A tool run on a bake folder (geology.py, soil.py, fire.py, surface.py, ...) takes it from the folder's coverage.json
  (`use_folder`): its "region" entry, else its bounds.
- Any area inside Oregon's box (the Oregon bake, and the small test bakes around the Coast Range) is "oregon" with the
  box the clips were always cut to, so the existing Oregon clips stay valid.

Also: the per-state source settings (Geofabrik extract, Microsoft footprint file, NWI states) a bake picks by default.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

# (W, S, E, N), Oregon plus 15 km rounded out: the box Oregon's clips have always been cut to.
OREGON_BOX = (-124.85, 41.8, -116.2, 46.5)
# The Coastal Relief Model volumes the baker reads (source_crm.VOLUMES) end at this longitude: no sea east of it.
CRM_EAST = -121.75

_tag = "oregon"
_box = OREGON_BOX
# worker processes (spawned, not forked, on Windows) start from the environment the bake set
_ENV = "REALWORLD_BAKER_REGION"


def _from_env() -> None:
    global _tag, _box
    import os
    v = os.environ.get(_ENV)
    if v:
        d = json.loads(v)
        _tag, _box = d["tag"], tuple(d["box"])


def _to_env() -> None:
    import os
    os.environ[_ENV] = json.dumps({"tag": _tag, "box": list(_box)})


def tag() -> str:
    return _tag


def box() -> tuple[float, float, float, float]:
    """(W, S, E, N) the cached clips are cut to."""
    return _box


def crm_box() -> tuple[float, float, float, float]:
    """(W, S, E, N) of the merged Coastal Relief Model: the region's box, east only to the volumes' east edge."""
    w, s, e, n = _box
    return (w, s, min(e, CRM_EAST), n)


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "region"


def _round_out(bounds_snwe, pad=0.05) -> tuple[float, float, float, float]:
    s, w, n, e = bounds_snwe
    f = lambda v, up: (math.ceil if up else math.floor)(v / 0.05) * 0.05
    return (round(f(w - pad, False), 2), round(f(s - pad, False), 2), round(f(e + pad, True), 2), round(f(n + pad, True), 2))


def _inside_oregon(bounds_snwe) -> bool:
    s, w, n, e = bounds_snwe
    W, S, E, N = OREGON_BOX
    return w >= W and s >= S and e <= E and n <= N


def set_region(name: str | None, bounds_snwe) -> None:
    """Set the region from a name (a state, or None) and the coverage's bounds (south, west, north, east)."""
    global _tag, _box
    if _inside_oregon(bounds_snwe) or (name or "").lower() == "oregon":
        _tag, _box = "oregon", OREGON_BOX
    else:
        _box = _round_out(bounds_snwe)
        _tag = slug(name) if name else "box-" + "_".join(f"{v:g}" for v in _box)
    _to_env()


def set_for_state(state: str, bounds_snwe) -> None:
    set_region(state, bounds_snwe)


def use_folder(folder: Path) -> None:
    """The region of a bake folder, from its coverage.json."""
    cov = json.loads((Path(folder) / "coverage.json").read_text())
    use_coverage(cov)


def use_coverage(cov: dict) -> None:
    b = cov.get("bounds") or {}
    try:
        snwe = (b["south"], b["west"], b["north"], b["east"])
    except KeyError:
        snwe = (OREGON_BOX[1], OREGON_BOX[0], OREGON_BOX[3], OREGON_BOX[2])
    reg = cov.get("region") or {}
    set_region(reg.get("state") or reg.get("name"), snwe)


# ------------------------------------------------------------------ per-state defaults

# Postal codes of the states (Census names); NWI downloads are per state, by postal code.
POSTAL = {
    "Alabama": "AL", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO", "Connecticut": "CT",
    "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA", "Idaho": "ID", "Illinois": "IL",
    "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
    "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
    "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}


# States with a sea coast (or tidal water). A bake of any other state has no sea step.
COASTAL = {"AL", "CA", "CT", "DE", "DC", "FL", "GA", "LA", "ME", "MD", "MA", "MS", "NH", "NJ", "NY", "NC", "OR", "PA", "RI", "SC",
           "TX", "VA", "WA"}


def has_sea(state: str) -> bool:
    return POSTAL[state_name(state)] in COASTAL


def state_name(name: str) -> str:
    """The Census name of a state given by name or postal code."""
    for n, c in POSTAL.items():
        if name.lower() in (n.lower(), c.lower()):
            return n
    raise SystemExit(f"{name}: not one of the lower 48 states or DC")


def osm_region(state: str) -> str:
    """Geofabrik's extract of a state (north-america/us/<name>)."""
    return "north-america/us/" + slug(state_name(state))


def ms_state(state: str) -> str:
    """The file name of Microsoft's US Building Footprints for a state (usbuildings-v2: no spaces)."""
    return state_name(state).replace(" ", "")


def nwi_states(cov_geom, cache_dir: Path, log=print) -> list[str]:
    """Postal codes of every state the coverage touches (NWI is downloaded per state)."""
    import shapely
    import source_census
    out = []
    for name, geom in source_census.all_states(cache_dir, log=log):
        if name in POSTAL and shapely.intersects(geom, cov_geom):
            out.append(POSTAL[name])
    return sorted(out)


_from_env()
