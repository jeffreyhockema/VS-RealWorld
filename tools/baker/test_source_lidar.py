"""source_lidar.py --fill-gaps: a downloaded tile covers only where it has heights, so another set fills the rest.

    python tools/baker/test_source_lidar.py
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_lidar as sl  # noqa: E402

S, W = 44.00, -121.02             # a 0.02 degree square in central Oregon (inside the state's outline)
N, E = 44.02, -121.00


class FakeSet:
    def __init__(self, name, rank, tiles):
        self.name, self.rank, self.shore, self.tiles = name, rank, False, tiles

    def bbox(self):
        return None

    def load_tiles(self, listings, log=print):
        return self.tiles


def write_tile(path: Path, west_half_empty: bool):
    import rasterio
    from rasterio.transform import from_bounds
    a = np.full((200, 200), 1000.0, np.float32)
    if west_half_empty:
        a[:, :100] = -9999.0
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=200, width=200, count=1, dtype="float32", crs="EPSG:4269",
                       transform=from_bounds(W, S, E, N, 200, 200), nodata=-9999.0) as r:
        r.write(a, 1)
    return {"dataset": path.parent.name, "file": path.name, "bbox": [W, S, E, N], "size": path.stat().st_size,
            "sizeKnown": True}


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        blocks = root / "blocks.json"
        blocks.write_text(json.dumps({"blocks": [{"bi": 4400 + i, "bj": -12102 + j} for i in range(2) for j in range(2)]}))
        sel = sl.Selection(blocks)
        a = write_tile(root / "A" / "a.tif", west_half_empty=True)
        b = write_tile(root / "B" / "b.tif", west_half_empty=False)

        # the tile's own test: heights only in the east half
        v = sl.tile_valid_at(root / "A" / "a.tif", np.array([-121.015, -121.005, -121.05]), np.array([44.01, 44.01, 44.01]))
        assert v.tolist() == [False, True, False], v

        sets = [FakeSet("A", 0, [a]), FakeSet("B", 1, [b])]
        old = sl.make_plan(sel, sets, root, log=lambda *x: None)
        assert [t["dataset"] for t in old["tiles"]] == ["A"], old["tiles"]          # the square assumed whole
        new = sl.make_plan(sel, sets, root, log=lambda *x: None, root=root)
        assert [t["dataset"] for t in new["tiles"]] == ["A", "B"], new["tiles"]     # B fills the empty west half
        west = sel.lon < -121.01
        assert new["covered"][west].all() and new["covered"].all()
        assert set(map(tuple, new["tiles"][1]["blocks"])) == {(4400, -12102), (4401, -12102)}
    print("test_source_lidar: all passed")


if __name__ == "__main__":
    main()
