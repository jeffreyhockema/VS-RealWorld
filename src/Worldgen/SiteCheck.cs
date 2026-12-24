using System;
using System.Collections.Generic;
using System.Threading;
using RealWorld.Terrain;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// What stands on a piece of real ground, from the terrain model and the map data (no chunks needed): its heights and
    /// relief, roads and railways, town ruins (building footprints), lakes, rivers and streams. Used to place vanilla's
    /// story locations and trader camps and to pick the spawn, so none of them lands in water, on a road or in a town.
    /// Safe to call from the world generation threads.
    /// </summary>
    public sealed class SiteCheck
    {
        readonly TerrainModel model;
        readonly BuildingLines buildings;
        readonly ThreadLocal<RoadSet> roadSet = new(() => new RoadSet());
        readonly ThreadLocal<WaterSet> waterSet = new(() => new WaterSet());
        readonly ThreadLocal<List<Bldg>> buildingList = new(() => new List<Bldg>());

        public SiteCheck(TerrainModel model, BuildingLines buildings)
        {
            this.model = model;
            this.buildings = buildings;
        }

        public TerrainModel Model => model;

        public struct Heights
        {
            public int Min, Max, Median, Samples;
            public double Mean;
            /// <summary>Every sample inside the data (not the open sea beyond it).</summary>
            public bool InData;
            public int Relief => Max - Min;
        }

        /// <summary>The top block heights over a rectangle (inclusive), sampled every <paramref name="step"/> blocks and on its edges.</summary>
        public Heights HeightsIn(int x0, int z0, int x1, int z1, int step)
        {
            var list = new List<int>();
            bool inData = true;
            step = Math.Max(1, step);
            for (int x = x0; ; x = Math.Min(x + step, x1))
            {
                for (int z = z0; ; z = Math.Min(z + step, z1))
                {
                    double h = model.ElevationAt(x + 0.5, z + 0.5, out bool ok, out double lat, out double lon);
                    if (!ok) inData = false;
                    list.Add(model.TopOf(model.Halves(h, ok && model.InBasinGeo(lat, lon))));
                    if (z >= z1) break;
                }
                if (x >= x1) break;
            }
            list.Sort();
            double sum = 0;
            foreach (int v in list) sum += v;
            return new Heights { Min = list[0], Max = list[^1], Median = list[list.Count / 2], Samples = list.Count, Mean = sum / list.Count, InData = inData };
        }

        /// <summary>The top block at a column, by the model.</summary>
        public int TopAt(double x, double z)
        {
            double h = model.ElevationAt(x + 0.5, z + 0.5, out bool inData, out double lat, out double lon);
            return model.TopOf(model.Halves(h, inData && model.InBasinGeo(lat, lon)));
        }

        /// <summary>Whether a road, railway or bridge comes within <paramref name="margin"/> blocks of a rectangle's columns (checked every 5 blocks).</summary>
        public bool RoadIn(int x0, int z0, int x1, int z1, double margin = 2)
        {
            var roads = model.Roads;
            if (roads == null) return false;
            var set = roadSet.Value;
            roads.Candidates(x0 - 16, z0 - 16, x1 + 16, z1 + 16, set);
            if (set.Count == 0) return false;
            for (int x = x0; ; x = Math.Min(x + 5, x1))
            {
                for (int z = z0; ; z = Math.Min(z + 5, z1))
                {
                    if (roads.Query(x + 0.5, z + 0.5, set, out var hit) && hit.D <= hit.HalfWidth + margin) return true;
                    if (roads.Query(x + 0.5, z + 0.5, set, out var b, RoadLines.Kind.Bridge) && b.D <= b.HalfWidth + margin) return true;
                    if (z >= z1) break;
                }
                if (x >= x1) break;
            }
            return false;
        }

        /// <summary>About how far (blocks, within about 6) the nearest road's edge is from a point, up to <paramref name="within"/> (+∞ past it or with no roads).</summary>
        public double RoadDistance(double x, double z, double within)
        {
            var roads = model.Roads;
            if (roads == null) return double.PositiveInfinity;
            var set = roadSet.Value;
            roads.Candidates((int)(x - within - 16), (int)(z - within - 16), (int)(x + within + 16), (int)(z + within + 16), set);
            if (set.Count == 0) return double.PositiveInfinity;
            if (roads.Query(x, z, set, out var hit0)) return Math.Max(0, hit0.D - hit0.HalfWidth);
            for (double r = 12; r <= within; r += 12)
            {
                int n = Math.Max(8, (int)(2 * Math.PI * r / 12));
                for (int k = 0; k < n; k++)
                {
                    double a = 2 * Math.PI * k / n;
                    // the road's edge is within Reach of this ring point: about r away (rings 12 apart)
                    if (roads.Query(x + Math.Cos(a) * r, z + Math.Sin(a) * r, set, out var hit))
                        return Math.Max(0, r + Math.Max(0, hit.D - hit.HalfWidth) - 6);
                }
            }
            return double.PositiveInfinity;
        }

        /// <summary>How many building footprints (town ruins) come within <paramref name="margin"/> blocks of a rectangle.</summary>
        public int BuildingsIn(int x0, int z0, int x1, int z1, double margin)
        {
            if (buildings == null) return 0;
            var list = buildingList.Value;
            int m = (int)Math.Ceiling(margin);
            buildings.Candidates(x0 - m, z0 - m, x1 + m, z1 + m, list);
            int n = 0;
            foreach (var i in list)
            {
                buildings.Box(i, out float bx0, out float bz0, out float bx1, out float bz1);
                if (bx1 >= x0 - margin && bx0 <= x1 + margin && bz1 >= z0 - margin && bz0 <= z1 + margin) n++;
            }
            return n;
        }

        /// <summary>The distance (blocks) from a point to the nearest building footprint's box, up to <paramref name="within"/> (+∞ past it).</summary>
        public double BuildingDistance(double x, double z, double within)
        {
            if (buildings == null) return double.PositiveInfinity;
            var list = buildingList.Value;
            buildings.Candidates((int)(x - within), (int)(z - within), (int)(x + within), (int)(z + within), list);
            double best = double.PositiveInfinity;
            foreach (var i in list)
            {
                buildings.Box(i, out float bx0, out float bz0, out float bx1, out float bz1);
                double dx = x < bx0 ? bx0 - x : x > bx1 ? x - bx1 : 0, dz = z < bz0 ? bz0 - z : z > bz1 ? z - bz1 : 0;
                best = Math.Min(best, Math.Sqrt(dx * dx + dz * dz));
            }
            return best <= within ? best : double.PositiveInfinity;
        }

        /// <summary>
        /// Whether any of the box (every 4 blocks, and its corners) is the sea or salt water: ground below the sea's surface,
        /// outside the data (the open sea past the coverage), or a tidal water area (an estuary, a slough).
        /// </summary>
        public bool SeaIn(int x0, int z0, int x1, int z1)
        {
            double salt = model.SaltBelow;
            for (int x = x0; ; x = Math.Min(x + 4, x1))
            {
                for (int z = z0; ; z = Math.Min(z + 4, z1))
                {
                    double h = model.ElevationAt(x + 0.5, z + 0.5, out bool inData, out double lat, out double lon);
                    if (!inData) return true;
                    // a basin below sea level that the sea does not reach (docs/FORMAT.md "Basins") is dry land or a lake, not sea
                    if (!model.InBasinGeo(lat, lon))
                    {
                        if (model.Halves(h) < 0) return true;
                        double ws = model.Cells.Sample("wsurf", lat, lon, bilinear: true);
                        if (!double.IsNaN(ws) && ws <= salt) return true;
                    }
                    if (z >= z1) break;
                }
                if (x >= x1) break;
            }
            return false;
        }

        /// <summary>Whether a lake, wide river or stream (its channel, plus <paramref name="bank"/> blocks) touches a rectangle (checked every 6 blocks).</summary>
        public bool WaterIn(int x0, int z0, int x1, int z1, double bank)
        {
            for (int x = x0; ; x = Math.Min(x + 8, x1))
            {
                for (int z = z0; ; z = Math.Min(z + 8, z1))
                {
                    if (model.WaterAreaAt(x + 0.5, z + 0.5)) return true;
                    if (z >= z1) break;
                }
                if (x >= x1) break;
            }
            var lines = model.Lines;
            if (lines == null) return false;
            var set = waterSet.Value;
            int b = (int)Math.Ceiling(bank) + 8;
            lines.Candidates(x0 - b, z0 - b, x1 + b, z1 + b, set);
            if (set.Count == 0) return false;
            for (int x = x0; ; x = Math.Min(x + 6, x1))
            {
                for (int z = z0; ; z = Math.Min(z + 6, z1))
                {
                    if (set.Nearest(x + 0.5, z + 0.5, bank + 3, false, out double inside, out _, out _, out _, out _) && inside > -bank - 3) return true;
                    if (z >= z1) break;
                }
                if (x >= x1) break;
            }
            return false;
        }

        /// <summary>
        /// The distance (blocks) from a point to the nearest fresh water: a stream or river (the edge of its channel, its
        /// water above the tide) or a fresh lake, up to <paramref name="within"/> (+∞ past it).
        /// </summary>
        public double FreshWaterDistance(double x, double z, double within)
        {
            double best = double.PositiveInfinity;
            var lines = model.Lines;
            if (lines != null)
            {
                var set = waterSet.Value;
                int w = (int)Math.Ceiling(within) + 8;
                lines.Candidates((int)x - w, (int)z - w, (int)x + w, (int)z + w, set);
                if (set.Count > 0 && set.Nearest(x, z, within, false, out double inside, out double surface, out _, out _, out _, Channels.Wet)
                    && surface > model.SaltBelow)
                    best = Math.Max(0, -inside);
            }
            // lakes and wide rivers: rings outwards
            for (double r = 0; r <= Math.Min(within, best); r += 15)
            {
                int n = r == 0 ? 1 : Math.Max(8, (int)(2 * Math.PI * r / 15));
                for (int k = 0; k < n; k++)
                {
                    double a = 2 * Math.PI * k / n;
                    double px = x + Math.Cos(a) * r, pz = z + Math.Sin(a) * r;
                    model.ElevationAt(px, pz, out bool inData, out double lat, out double lon);
                    if (!inData) continue;
                    double ws = model.Cells.Sample("wsurf", lat, lon, bilinear: true);
                    if (!double.IsNaN(ws) && ws > model.SaltBelow) return Math.Min(best, r);
                }
            }
            return best <= within ? best : double.PositiveInfinity;
        }

        /// <summary>
        /// Whether a rectangle (with a margin) is free for a structure: inside the data, no road or railway, no town ruin,
        /// no lake, river or stream. <paramref name="why"/> says what is in the way.
        /// </summary>
        public bool Free(int x0, int z0, int x1, int z1, int margin, out string why)
        {
            why = null;
            int ax0 = x0 - margin, az0 = z0 - margin, ax1 = x1 + margin, az1 = z1 + margin;
            if (BuildingsIn(ax0, az0, ax1, az1, 2) > 0) { why = "town ruins"; return false; }
            if (RoadIn(ax0, az0, ax1, az1, 2)) { why = "a road"; return false; }
            if (WaterIn(ax0, az0, ax1, az1, 2)) { why = "water"; return false; }
            return true;
        }
    }
}
