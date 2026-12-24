using System;
using System.Diagnostics;
using RealWorld.Terrain;
using RealWorld.Worldgen;

namespace RealWorld
{
    /// <summary>
    /// The world's spawn: a good start within the spawn radius of the centre, the same for the same seed
    /// (docs/GAMEPLAY.md, "Structures and spawn"). Random spots are tried; dry, gently sloping ones are scored on what a
    /// first day needs within a short walk: fresh water (a stream, river or lake within <see cref="WaterWithin"/>
    /// blocks), trees (<see cref="TreesWithin"/>), flat open ground (where clay forms, and loose stones and flint are not
    /// wiped by a road), and never on a road, in a town's ruins, in water or on a cliff. The best of the first
    /// <see cref="MaxEvaluated"/> such spots wins.
    /// </summary>
    public static class Spawn
    {
        public const double WaterWithin = 150, TreesWithin = 60, FlatWithin = 120;
        const int MaxTries = 4000, MaxEvaluated = 120, EnoughGood = 40;

        public sealed class Pick
        {
            public int X, Y, Z;
            public double Elevation, Slope, Score;
            /// <summary>Blocks to fresh water, the nearest trees, the nearest road and building (+∞: none within the search).</summary>
            public double WaterDist = double.PositiveInfinity, TreeDist = double.PositiveInfinity, RoadDist = double.PositiveInfinity, BuildingDist = double.PositiveInfinity;
            /// <summary>The share of flat ground (clay can form) within <see cref="FlatWithin"/> blocks.</summary>
            public double FlatShare;
            /// <summary>Every good-start criterion met.</summary>
            public bool Good;
            public bool Fallback;
            /// <summary>Why this spawn is not a normal one (no land near the centre, a centre outside the bake), or null.</summary>
            public string Warning;
            public int Tries, Evaluated;
            public double Ms;

            static string D(double d) => double.IsInfinity(d) ? "none near" : FormattableString.Invariant($"{d:0} blocks");

            public override string ToString() =>
                FormattableString.Invariant($"{X}, {Y}, {Z}: {(Fallback ? "fallback (no good spot found), " : Good ? "good start, " : "best found, ")}") +
                FormattableString.Invariant($"ground {Elevation:0} m, slope {Slope:0.00}, fresh water {D(WaterDist)}, trees {D(TreeDist)}, flat ground {FlatShare:P0} within {FlatWithin:0}, ") +
                FormattableString.Invariant($"road {D(RoadDist)}, buildings {D(BuildingDist)}; score {Score:0.0} ({Evaluated} spots scored of {Tries} tried, {Ms:0} ms)") +
                (Warning != null ? "; WARNING: " + Warning : "");
        }

        /// <summary>The highest ground (m) a start is looked for on, where the centre is not itself about as high.</summary>
        const double MaxElevationM = 900;

        /// <summary>The spawn of a world (as before when <paramref name="sites"/> is null: the first dry, gentle spot).</summary>
        /// <param name="stop">Asked between spots: true ends the search (the world is closing), with no pick.</param>
        public static Pick Find(TerrainModel model, int seed, SiteCheck sites = null, VegetationMap veg = null, VegetationClasses classes = null, Func<bool> stop = null)
        {
            var sw = Stopwatch.StartNew();
            var p = model.P;
            var rnd = new Random(seed ^ 0x5EA1);
            double cx = p.MapSizeX / 2.0, cz = p.MapSizeZ / 2.0;
            double r = Math.Max(0, p.SpawnRadiusKm * 1000);
            var land = new Land(model);
            // no start high on a mountain; in high country (most of Nevada is over 1,200 m) high is meant against the ground at the centre
            double highest = MaxElevationM;
            double centre = model.ElevationAt(Math.Floor(cx) + 0.5, Math.Floor(cz) + 0.5, out bool centreIn);
            if (centreIn) highest = Math.Max(highest, centre + 300);
            Pick best = null, gentlest = null;
            double bestSlope = double.MaxValue;
            int tries = 0, evaluated = 0, good = 0;
            // a spawn radius of 0 (the form's default) has one spot, the centre
            int maxTries = r > 0 ? MaxTries : 1;
            for (; tries < maxTries && evaluated < MaxEvaluated && good < EnoughGood; tries++)
            {
                if (stop?.Invoke() == true) return null;
                double a = rnd.NextDouble() * Math.PI * 2, d = r * Math.Sqrt(rnd.NextDouble());
                double x = Math.Floor(cx + Math.Cos(a) * d) + 0.5, z = Math.Floor(cz + Math.Sin(a) * d) + 0.5;
                // the elevation under a lake or wide river is its bed: keep out of them, and off islands too small to start on
                if (!Land.Dry(model, x, z, out double h) || h > highest || !land.Mainland(x, z)) continue;
                double slope = SlopeAt(model, x, z, h);
                var spot = At(model, x, z, h);
                spot.Slope = slope;
                if (slope < bestSlope) { bestSlope = slope; gentlest = spot; }
                if (sites == null)
                {
                    if (slope < 0.15) { best = spot; break; }
                    continue;
                }
                if (slope >= 0.3) continue;
                evaluated++;
                if (!Evaluate(model, sites, veg, classes, x, z, h, spot)) continue;
                if (spot.Good) good++;
                if (best == null || spot.Score > best.Score) best = spot;
            }
            var pick = best;
            if (pick == null)
            {
                pick = gentlest;
                if (pick == null)
                {
                    // the centre is in a lake, a wide river or the sea (with spawn radius 0, the usual case for a place on the water):
                    // the nearest real land, not an island in the middle
                    pick = NearestLand(model, land, cx, cz, p.RadiusKm * 1000, out double dist);
                    if (pick != null)
                        pick.Warning = FormattableString.Invariant($"the centre is in water and no dry land is within the spawn radius ({p.SpawnRadiusKm:0.#} km); spawning on the nearest land, {dist:0} blocks from the centre");
                }
                pick ??= AtSea(model, cx, cz);
                pick.Fallback = true;
            }
            WarnIfOutsideData(model, pick);
            pick.Tries = tries;
            pick.Evaluated = evaluated;
            pick.Ms = sw.Elapsed.TotalMilliseconds;
            return pick;
        }

        /// <summary>The steepest rise or fall (blocks per block) from (x, z) to a few points 6 to 17 blocks away.</summary>
        public static double SlopeAt(TerrainModel model, double x, double z, double h)
        {
            double slope = 0;
            foreach (var (ox, oz) in new[] { (6, 0), (-6, 0), (0, 6), (0, -6), (12, 12), (-12, -12) })
                slope = Math.Max(slope, Math.Abs(model.ElevationAt(x + ox, z + oz, out _) - h) / Math.Sqrt(ox * ox + oz * oz));
            return slope;
        }

        /// <summary>Ground a player can walk off from: not a cliff face (a lake in a caldera, a sea stack).</summary>
        public const double WalkableSlope = 0.35;

        /// <summary>
        /// The nearest place to (cx, cz) to stand on real land (<see cref="Land.Mainland"/>: not the water, not a small island in it),
        /// by rings out to <paramref name="maxR"/> blocks (8 blocks apart near the centre, then 2 % of the distance, about 50,000
        /// samples to 8 km). Walkable ground (<see cref="WalkableSlope"/>) is preferred within 500 blocks past the first land met; the
        /// spot is then moved back toward the centre as far as the land goes, so it lands on the shore and not up to a ring's width
        /// inland. Null when there is no such land.
        /// </summary>
        public static Pick NearestLand(TerrainModel model, Land land, double cx, double cz, double maxR, out double dist)
        {
            dist = double.PositiveInfinity;
            Pick steep = null;
            double steepR = 0;
            for (double r = 0; r < maxR; r += Math.Max(8, r * 0.02))
            {
                if (steep != null && r > steepR + 500) break;
                double dr = Math.Max(8, r * 0.02);
                int n = r == 0 ? 1 : Math.Max(8, (int)Math.Ceiling(2 * Math.PI * r / dr));
                for (int k = 0; k < n; k++)
                {
                    double a = 2 * Math.PI * k / n;
                    double x = Math.Floor(cx + Math.Cos(a) * r) + 0.5, z = Math.Floor(cz + Math.Sin(a) * r) + 0.5;
                    if (!Land.Dry(model, x, z, out double h) || !land.Mainland(x, z)) continue;
                    double slope = SlopeAt(model, x, z, h);
                    if (slope >= WalkableSlope)
                    {
                        if (steep == null) { steep = At(model, x, z, h); steep.Slope = slope; steepR = r; }
                        continue;
                    }
                    // back toward the centre while the ground stays dry, walkable land: the shore, not a ring's width inland
                    double ux = Math.Cos(a), uz = Math.Sin(a), rr = r;
                    for (double back = r - 4; back >= Math.Max(0, r - dr); back -= 4)
                    {
                        double bx = Math.Floor(cx + ux * back) + 0.5, bz = Math.Floor(cz + uz * back) + 0.5;
                        if (!Land.Dry(model, bx, bz, out double bh) || !land.Mainland(bx, bz) || SlopeAt(model, bx, bz, bh) >= WalkableSlope) break;
                        x = bx; z = bz; h = bh; rr = back;
                    }
                    var spot = At(model, x, z, h);
                    spot.Slope = SlopeAt(model, x, z, h);
                    dist = rr;
                    return spot;
                }
            }
            if (steep != null) dist = steepR;
            return steep;
        }

        /// <summary>
        /// Land a player can start on: dry data ground (not the sea, a lake or a wide river) on a land mass of at least
        /// <see cref="MinKm2"/> km² (or a quarter of a small world), so not a rock or a small island out in the water. The size is
        /// measured by a flood fill over a <see cref="Step"/>-block grid that stops once it is big enough or meets ground already
        /// known to be; what it learns is kept, so nearby questions are quick. Not thread-safe: one per search.
        /// </summary>
        public sealed class Land
        {
            public const double MinKm2 = 2, Step = 16;
            readonly TerrainModel model;
            readonly int minNodes;
            readonly System.Collections.Generic.Dictionary<long, bool> known = new();

            public Land(TerrainModel model)
            {
                this.model = model;
                double worldKm2 = Math.PI * model.P.RadiusKm * model.P.RadiusKm;
                minNodes = Math.Max(4, (int)(Math.Min(MinKm2, worldKm2 / 4) * 1e6 / (Step * Step)));
            }

            /// <summary>Dry data ground: not the sea (below 3 m, except in a basin below sea level the sea does not reach:
            /// Death Valley is land), a lake or a wide river (the elevation there is the bed).</summary>
            public static bool Dry(TerrainModel model, double x, double z, out double h)
            {
                h = model.ElevationAt(x, z, out bool inData);
                return inData && !(h < 3 && !model.InBasin(x, z)) && !model.WaterAreaAt(x, z);
            }

            static long Key(long i, long j) => (i << 32) ^ (j & 0xFFFFFFFFL);

            /// <summary>Whether the dry ground at (x, z) is part of a land mass big enough to start on.</summary>
            public bool Mainland(double x, double z)
            {
                long i0 = (long)Math.Floor(x / Step), j0 = (long)Math.Floor(z / Step);
                if (known.TryGetValue(Key(i0, j0), out bool big)) return big;
                var seen = new System.Collections.Generic.HashSet<long> { Key(i0, j0) };
                var queue = new System.Collections.Generic.Queue<(long, long)>();
                queue.Enqueue((i0, j0));   // (x, z) is dry even when its node's centre is not
                big = false;
                while (queue.Count > 0 && !big)
                {
                    var (i, j) = queue.Dequeue();
                    foreach (var (ni, nj) in new[] { (i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1) })
                    {
                        long k = Key(ni, nj);
                        if (seen.Contains(k)) continue;
                        if (known.TryGetValue(k, out bool kb))
                        {
                            if (kb) { big = true; break; }
                            continue;
                        }
                        if (!Dry(model, (ni + 0.5) * Step, (nj + 0.5) * Step, out _)) continue;
                        seen.Add(k);
                        queue.Enqueue((ni, nj));
                        if (seen.Count >= minNodes) { big = true; break; }
                    }
                }
                // a small island was filled whole; ground joined to a big mass is big
                foreach (long k in seen) known[k] = big;
                return big;
            }
        }

        /// <summary>
        /// No data land anywhere in the world: the centre, at the sea's surface (the water's top block is
        /// SeaLevel − 1), not on the sea floor where the player would drown and respawn again and again.
        /// </summary>
        static Pick AtSea(TerrainModel model, double cx, double cz)
        {
            double x = Math.Floor(cx) + 0.5, z = Math.Floor(cz) + 0.5;
            double h = model.ElevationAt(x, z, out _);
            var spot = At(model, x, z, h);
            if (spot.Y < model.SeaLevel + 1) spot.Y = model.SeaLevel + 1;
            spot.Warning = "no data land anywhere in this world; spawning at the sea's surface at the world's centre";
            return spot;
        }

        /// <summary>
        /// Says so (in the log, by the cell store's logger, and in <see cref="Pick.Warning"/>) when the world's centre is
        /// outside the bake's coverage.json bounds, or there is no coverage.json: such a world is mostly or all open sea.
        /// </summary>
        static void WarnIfOutsideData(TerrainModel model, Pick pick)
        {
            var p = model.P;
            string outside = null;
            var cov = model.Cells.ReadCoverage();
            var b = cov?["bounds"];
            if (cov == null) outside = "there is no coverage.json, so no baked data at all";
            else if (b != null)
            {
                double s = (double?)b["south"] ?? double.NaN, w = (double?)b["west"] ?? double.NaN,
                       nn = (double?)b["north"] ?? double.NaN, e = (double?)b["east"] ?? double.NaN;
                if (!(p.CenterLat >= s && p.CenterLat <= nn && p.CenterLon >= w && p.CenterLon <= e))
                    outside = FormattableString.Invariant($"the bake covers {s:0.####} to {nn:0.####} N, {w:0.####} to {e:0.####} E");
            }
            if (outside != null)
                pick.Warning = (pick.Warning == null ? "" : pick.Warning + "; ") +
                    FormattableString.Invariant($"the world's centre {p.CenterLat:0.#####}, {p.CenterLon:0.#####} is outside the map data ({outside}), so this world is mostly or all open sea. Make the world with a centre inside the data");
            if (pick.Warning != null) model.Cells.Log("Real World: WARNING: spawn: " + pick.Warning + ".");
        }

        /// <summary>A spot on the ground as generated: the top full block, and over the half-block slab when it has one.</summary>
        static Pick At(TerrainModel model, double x, double z, double h)
        {
            int halves = model.Halves(h, model.InBasin(x, z));
            return new Pick { X = (int)Math.Floor(x), Y = model.TopOf(halves) + ((halves & 1) != 0 ? 2 : 1), Z = (int)Math.Floor(z), Elevation = h };
        }

        /// <summary>Scores a dry, gentle spot; false when it is on a road, in a town's ruins, by a stream's edge or at a cliff.</summary>
        static bool Evaluate(TerrainModel model, SiteCheck sites, VegetationMap veg, VegetationClasses classes, double x, double z, double h, Pick s)
        {
            int ix = (int)Math.Floor(x), iz = (int)Math.Floor(z);
            if (sites.RoadIn(ix - 4, iz - 4, ix + 4, iz + 4, 3)) return false;
            s.BuildingDist = sites.BuildingDistance(x, z, 250);
            if (s.BuildingDist < 40 || sites.BuildingsIn(ix - 120, iz - 120, ix + 120, iz + 120, 0) >= 4) return false;
            if (sites.WaterIn(ix - 6, iz - 6, ix + 6, iz + 6, 1)) return false;
            // a cliff within a few steps
            for (int k = 0; k < 8; k++)
            {
                double a = k * Math.PI / 4;
                if (Math.Abs(model.ElevationAt(x + Math.Cos(a) * 20, z + Math.Sin(a) * 20, out _) - h) / 20 > 0.6) return false;
            }
            s.RoadDist = sites.RoadDistance(x, z, 96);
            s.WaterDist = sites.FreshWaterDistance(x, z, 2 * WaterWithin);
            s.TreeDist = TreeDistance(veg, classes, x, z, 2 * TreesWithin);
            s.FlatShare = FlatShare(model, x, z);
            // loose stones and flint lie on open ground: not wiped by a road or ruin nearby (progression audit, finding 1)
            bool openGround = s.RoadDist > 40 && s.BuildingDist > 64;
            double score = 0;
            score += s.WaterDist <= WaterWithin ? 3 - s.WaterDist / WaterWithin : s.WaterDist <= 2 * WaterWithin ? 0.5 : -2;
            score += s.TreeDist <= TreesWithin ? 2 - s.TreeDist / TreesWithin : s.TreeDist <= 2 * TreesWithin ? 0 : -2;
            score += 2 * Math.Min(1, s.FlatShare / 0.25);
            score += openGround ? 1 : 0;
            score -= 6 * s.Slope;
            score -= Math.Max(0, h) / 800;
            s.Score = score;
            s.Good = s.WaterDist <= WaterWithin && s.TreeDist <= TreesWithin && s.FlatShare >= 0.1 && s.Slope < 0.15 && openGround;
            return true;
        }

        /// <summary>The distance to the nearest ground whose vegetation class has trees (0 where the world has no class data: vanilla's forest).</summary>
        static double TreeDistance(VegetationMap veg, VegetationClasses classes, double x, double z, double within)
        {
            if (veg == null || classes == null) return 0;
            bool anyData = false;
            for (double r = 0; r <= within; r += 10)
            {
                int n = r == 0 ? 1 : Math.Max(8, (int)(2 * Math.PI * r / 10));
                for (int k = 0; k < n; k++)
                {
                    double a = 2 * Math.PI * k / n;
                    int id = veg.ClassAt(x + Math.Cos(a) * r, z + Math.Sin(a) * r);
                    if (id == 0) continue;
                    anyData = true;
                    if (classes[id]?.HasTrees == true) return r;
                }
            }
            return anyData ? double.PositiveInfinity : 0;
        }

        /// <summary>
        /// The share of ground within <see cref="FlatWithin"/> blocks that is flat as vanilla's clay wants it (its height
        /// within a block of its neighbours 4 blocks away, and dry).
        /// </summary>
        static double FlatShare(TerrainModel model, double x, double z)
        {
            int flat = 0, n = 0;
            for (double r = 20; r <= FlatWithin; r += 25)
            {
                for (int k = 0; k < 8; k++)
                {
                    double a = k * Math.PI / 4 + r * 0.01;
                    double px = x + Math.Cos(a) * r, pz = z + Math.Sin(a) * r;
                    n++;
                    if (model.WaterAreaAt(px, pz)) continue;
                    int t = model.TopY(px, pz);
                    bool ok = true;
                    foreach (var (ox, oz) in new[] { (4, 0), (-4, 0), (0, 4), (0, -4) })
                        if (Math.Abs(model.TopY(px + ox, pz + oz) - t) > 1) { ok = false; break; }
                    if (ok) flat++;
                }
            }
            return n == 0 ? 0 : flat / (double)n;
        }
    }
}
