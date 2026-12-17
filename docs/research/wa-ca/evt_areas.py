"""Area of each LANDFIRE EVT and BpS type inside each state polygon (sampled every 3rd pixel = 90 m)."""
import json, sys, zipfile, io
import numpy as np, rasterio
from rasterio.features import rasterize
from rasterio.enums import Resampling
from shapely.geometry import shape
from shapely.ops import transform as stransform
from pyproj import Transformer

LF = "D:/RealWorld/baker-cache/landfire"
OUT = sys.argv[1]
STEP = 3

sys.path.insert(0, "C:/Users/<user>/Documents/~Projects/VS Real World/tools/baker")
import source_census
from pathlib import Path
polys = {n: source_census.state_geometry(n, Path("D:/RealWorld/baker-cache"), log=lambda *a: None) for n in ("oregon", "washington", "california")}
tr = Transformer.from_crs("EPSG:4269", "EPSG:5070", always_xy=True)

def table(kind):
    t = json.load(open(f"{LF}/{kind}-table.json"))
    key = "EVT_NAME" if kind == "evt" else "BPS_NAME"
    out = {}
    for r in t:
        v = int(r["VALUE"])
        out[v] = {"name": r.get(key, r.get("BPS_NAME", "?")), "phys": r.get("EVT_PHYS", r.get("GROUPVEG", "")), "lf": r.get("EVT_LF", "")}
    return out

result = {}
for state, poly in polys.items():
    g = stransform(tr.transform, poly)
    result[state] = {}
    for kind in ("evt", "bps"):
        with rasterio.open(f"{LF}/{kind}-{state}.tif") as r:
            h, w = r.height // STEP, r.width // STEP
            a = r.read(1, out_shape=(h, w), resampling=Resampling.nearest)
            t = r.transform * r.transform.scale(r.width / w, r.height / h)
            m = rasterize([(g, 1)], out_shape=(h, w), transform=t, fill=0, dtype="uint8").astype(bool)
            px_km2 = abs(t.a * t.e) / 1e6
            vals, cnt = np.unique(a[m], return_counts=True)
            result[state][kind] = {int(v): round(float(c) * px_km2, 1) for v, c in zip(vals, cnt)}
        print(state, kind, "done", flush=True)

tabs = {k: table(k) for k in ("evt", "bps")}
json.dump(result, open(OUT + ".json", "w"))
with open(OUT + ".md", "w", encoding="utf-8") as f:
    for kind in ("evt", "bps"):
        for state in ("washington", "california"):
            tot = sum(result[state][kind].values())
            f.write(f"\n## {state} {kind.upper()} (state polygon, km2; share; Oregon km2 for comparison)\n\n")
            f.write("| value | name | life form/group | km2 | % | Oregon km2 |\n|---|---|---|---|---|---|\n")
            for v, km in sorted(result[state][kind].items(), key=lambda x: -x[1]):
                if km < 50: break
                info = tabs[kind].get(v, {"name": "?", "phys": "", "lf": ""})
                f.write(f"| {v} | {info['name']} | {info['lf'] or info['phys']} | {km:.0f} | {100*km/tot:.2f} | {result['oregon'][kind].get(v, 0):.0f} |\n")
print("wrote", OUT)
