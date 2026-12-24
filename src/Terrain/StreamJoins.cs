using System;
using System.Collections.Generic;
using System.Linq;

namespace RealWorld.Terrain
{
    /// <summary>
    /// Streams that stop on dry ground, carried on to the water they would run into. The stream data has many such ends: the baker's
    /// lidar step drops the stretches where the ground shows no channel (a creek on bare rock comes out as a row of pieces, docs/FORMAT.md
    /// "Stream snap"), and the small creeks traced on the terrain stop some 15 to 30 m short of the mapped stream they run to, or where
    /// the valley floor is flat. From such an end the cheapest way
    /// over the ground is looked for, on a grid of <see cref="JoinCell"/> blocks: it keeps to the steepest way down where the ground
    /// falls, climbs at most <see cref="JoinMaxRiseM"/> over the end's water, and stops at the first stream, lake, wide river or sea no
    /// higher than that water. An end with nothing in reach stays as it is (a creek that sinks into a desert flat).
    /// Worked out per tile of <see cref="JoinTile"/> blocks, for the lines that end in it, from the lines as the data has them (never from
    /// other joins), so the result does not depend on the order in which land is made.
    /// </summary>
    public sealed partial class WaterLines
    {
        /// <summary>How far (blocks) from a line's end its continuation may reach.</summary>
        public const double JoinReach = 200;
        /// <summary>How much higher (m) than the end's water the ground on the way may be: the channel is cut through a low rise.</summary>
        public const double JoinMaxRiseM = 1.5;
        /// <summary>How much higher (m) than the end's water the stream it joins may stand: half a block, which the steps of the water hide.</summary>
        public const double JoinMaxStepM = 0.5;
        /// <summary>How high (m) a join's water may stand over the ground on the way.</summary>
        public const double JoinMaxDamM = 1.5;
        /// <summary>The longest way (as cost: blocks, more across or against the slope), against the straight reach.</summary>
        const double JoinMaxCost = 3 * JoinReach;
        const int JoinCell = 4, JoinHalf = (int)JoinReach / JoinCell, JoinSide = 2 * JoinHalf + 1;

        /// <summary>Off: the lines as the data has them (for tests and comparisons).</summary>
        public static bool JoinsEnabled = true;

        /// <summary>The scratch space of one search.</summary>
        sealed class JoinScratch
        {
            public readonly WaterSet Set = new WaterSet();
            public readonly float[] H = new float[JoinSide * JoinSide];
            public readonly float[] Cost = new float[JoinSide * JoinSide];
            public readonly int[] From = new int[JoinSide * JoinSide];
            public readonly int[] Seg = new int[JoinSide * JoinSide];
            public readonly PriorityQueue<int, float> Open = new PriorityQueue<int, float>();
        }

        struct Join { public float[] X, Z, S; public float HalfW, Depth; public ulong Key; public byte Attr; }

        /// <summary>The joins of the lines that end in one tile (blocks a side): small, so that a chunk waits for the few ends round it and
        /// not for the tens of thousands of a 1° cell.</summary>
        internal const int JoinTile = 1024;
        /// <summary>How far past a rectangle a tile may lie whose joins come into it: the reach, the two cells into a lake and the buckets.</summary>
        const int JoinPad = (int)JoinReach + 2 * JoinCell + 80;

        static long JoinTileOf(double x, double z) => ((long)Math.Floor(z / JoinTile) << 32) ^ (uint)(int)Math.Floor(x / JoinTile);

        /// <summary>Adds the stores of the joins that may reach a rectangle.</summary>
        void AddJoins(List<ChainStore> stores, int x0, int z0, int x1, int z1)
        {
            if (!JoinsEnabled) return;
            int tx0 = (int)Math.Floor((double)(x0 - JoinPad) / JoinTile), tx1 = (int)Math.Floor((double)(x1 + JoinPad) / JoinTile);
            int tz0 = (int)Math.Floor((double)(z0 - JoinPad) / JoinTile), tz1 = (int)Math.Floor((double)(z1 + JoinPad) / JoinTile);
            for (int tz = tz0; tz <= tz1; tz++)
                for (int tx = tx0; tx <= tx1; tx++)
                {
                    int ax = tx, az = tz;
                    var j = cache.Get(FeatureCache.JoinKind, JoinTileOf((double)tx * JoinTile, (double)tz * JoinTile), () => BuildJoins(ax, az));
                    if (j.RunFirst.Length > 0) stores.Add(j);
                }
        }

        [ThreadStatic] static JoinScratch joinTL;

        WaterStore BuildJoins(int tx, int tz)
        {
            long tile = JoinTileOf((double)tx * JoinTile, (double)tz * JoinTile);
            var ends = new List<(WaterStore Store, int G)>();
            foreach (long k in files.Touching(model, (double)tx * JoinTile, (double)tz * JoinTile, (tx + 1.0) * JoinTile, (tz + 1.0) * JoinTile, 2))
            {
                var c = GetStore(k);
                int i = Array.BinarySearch(c.EndTile, tile);
                if (i < 0) continue;
                while (i > 0 && c.EndTile[i - 1] == tile) i--;
                var carried = new HashSet<ulong>(MouthOf(c, k).RunKey);   // the lines already carried on to the sea
                for (; i < c.EndTile.Length && c.EndTile[i] == tile; i++)
                    if (!carried.Contains((1UL << 63) | c.KeyOf(c.EndG[i], c.RunOf(c.EndG[i])))) ends.Add((c, c.EndG[i]));
            }
            if (ends.Count == 0) return WaterStore.Empty();
            var found = new Join?[ends.Count];
            System.Threading.Tasks.Parallel.For(0, ends.Count, k =>
            {
                var (c, g) = ends[k];
                int run = c.RunOf(g);
                found[k] = FindJoin(c, g, run, c.KeyOf(g, run), joinTL ??= new JoinScratch());
            });
            var joins = found.Where(f => f.HasValue).Select(f => f.Value).ToArray();
            int m = joins.Sum(f => f.X.Length);
            var st = new WaterStore
            {
                Vx = new float[m], Vz = new float[m], Vs = new float[m], Sflag = new byte[m], RunFirst = new int[joins.Length], RunKey = new ulong[joins.Length],
                RunHalfW = new float[joins.Length], RunDepth = new float[joins.Length], RunAttr = new byte[joins.Length],
            };
            int at = 0;
            for (int r = 0; r < joins.Length; r++)
            {
                var f = joins[r];
                st.RunFirst[r] = at; st.RunKey[r] = f.Key; st.RunHalfW[r] = f.HalfW; st.RunDepth[r] = f.Depth; st.RunAttr[r] = f.Attr;
                for (int i = 0; i < f.X.Length; i++, at++)
                {
                    st.Vx[at] = f.X[i]; st.Vz[at] = f.Z[i]; st.Vs[at] = f.S[i];
                    st.Sflag[at] = (byte)(i + 1 < f.X.Length ? 1 : 0);
                }
            }
            st.Buckets = new BucketIndex(m, (int g, out int x0, out int x1, out int z0, out int z1) =>
            {
                if (st.Sflag[g] == 0) { x0 = z0 = 0; x1 = -1; z1 = 0; return; }
                float mm = st.RunHalfW[st.RunOf(g)] + 3;
                x0 = (int)Math.Floor((Math.Min(st.Vx[g], st.Vx[g + 1]) - mm) / Bucket); x1 = (int)Math.Floor((Math.Max(st.Vx[g], st.Vx[g + 1]) + mm) / Bucket);
                z0 = (int)Math.Floor((Math.Min(st.Vz[g], st.Vz[g + 1]) - mm) / Bucket); z1 = (int)Math.Floor((Math.Max(st.Vz[g], st.Vz[g + 1]) + mm) / Bucket);
            });
            return st;
        }

        /// <summary>The key of a join's first segment: the line's own, in the top half of its ordinals, with room for the join's segments.</summary>
        static ulong JoinKey(ulong segKey) => (1UL << 63) | (segKey & ~((1UL << 26) - 1)) | (1UL << 25) | ((segKey & 0x7FFF) << 10);

        static double SegDistance(WaterSet set, int i, double x, double z, out double t)
        {
            double dx = set.Bx[i] - set.Ax[i], dz = set.Bz[i] - set.Az[i], len2 = dx * dx + dz * dz;
            t = len2 > 0 ? Math.Clamp(((x - set.Ax[i]) * dx + (z - set.Az[i]) * dz) / len2, 0, 1) : 0;
            double ex = set.Ax[i] + t * dx - x, ez = set.Az[i] + t * dz - z;
            return Math.Sqrt(ex * ex + ez * ez);
        }

        Join? FindJoin(WaterStore c, int g, int run, ulong segKey, JoinScratch w)
        {
            double x = c.Vx[g + 1], z = c.Vz[g + 1], s0 = c.Vs[g + 1];
            if (Array.BinarySearch(c.Starts, PointKey(x, z)) >= 0) return null;
            double ground = model.ElevationAt(x, z, out bool inData);
            if (!inData || IsSea(x, z, ground) || model.WaterAreaAt(x, z)) return null;
            var set = w.Set;
            int reach = (int)JoinReach + JoinCell;
            GatherBase((int)x - reach, (int)z - reach, (int)x + reach, (int)z + reach, set);
            ulong line = segKey >> 26;
            for (int i = 0; i < set.Count; i++)
                if (set.Key[i] >> 26 != line && SegDistance(set, i, x, z, out _) <= set.HalfW[i] + 1) return null;   // it ends on another line

            // the grid: the streams in reach (a place to stop, or a wall when their water stands higher than this one's)
            const int none = -1, wall = -2;
            Array.Fill(w.Seg, none);
            Array.Fill(w.H, float.NaN);
            Array.Fill(w.Cost, float.MaxValue);
            for (int i = 0; i < set.Count; i++)
            {
                if (set.Key[i] >> 26 == line) continue;
                double dx = set.Bx[i] - set.Ax[i], dz = set.Bz[i] - set.Az[i];
                int steps = Math.Max(1, (int)Math.Ceiling(Math.Sqrt(dx * dx + dz * dz) / 2));
                for (int k = 0; k <= steps; k++)
                {
                    double t = (double)k / steps;
                    int ci = (int)Math.Round((set.Ax[i] + t * dx - x) / JoinCell) + JoinHalf, cj = (int)Math.Round((set.Az[i] + t * dz - z) / JoinCell) + JoinHalf;
                    if (ci < 0 || cj < 0 || ci >= JoinSide || cj >= JoinSide) continue;
                    int at = cj * JoinSide + ci;
                    if (set.Sa[i] + t * (set.Sb[i] - set.Sa[i]) <= s0 + JoinMaxStepM) { if (w.Seg[at] < 0) w.Seg[at] = i; }
                    else if (w.Seg[at] == none) w.Seg[at] = wall;
                }
            }
            float Height(int i, int j)
            {
                int at = j * JoinSide + i;
                float h = w.H[at];
                if (!float.IsNaN(h)) return h;
                double e = model.ElevationAt(x + (i - JoinHalf) * JoinCell, z + (j - JoinHalf) * JoinCell, out bool inside);
                return w.H[at] = inside ? (float)e : float.MaxValue;
            }
            int start = JoinHalf * JoinSide + JoinHalf, goal = -1;
            bool area = false;
            double endS = double.NaN;   // the surface of the water it runs into
            w.Open.Clear();
            w.Cost[start] = 0; w.From[start] = -1;
            w.Open.Enqueue(start, 0);
            while (w.Open.TryDequeue(out int cur, out float cost))
            {
                if (cost > w.Cost[cur]) continue;
                if (cost > JoinMaxCost) break;
                int ci = cur % JoinSide, cj = cur / JoinSide;
                if (w.Seg[cur] >= 0) { goal = cur; break; }
                if (cur != start)
                {
                    double px = x + (ci - JoinHalf) * JoinCell, pz = z + (cj - JoinHalf) * JoinCell;
                    double lake = model.WaterAreaSurface(px, pz);
                    if (!double.IsNaN(lake))
                    {
                        if (lake > s0 + JoinMaxStepM) continue;   // a lake that stands higher
                        goal = cur; area = true; endS = lake; break;
                    }
                    if (IsSea(px, pz, Height(ci, cj))) { goal = cur; area = true; endS = model.P.SeaDatumM; break; }
                }
                if (ci < 1 || cj < 1 || ci >= JoinSide - 1 || cj >= JoinSide - 1) continue;
                // the way down here
                double gx = Height(ci - 1, cj) - Height(ci + 1, cj), gz = Height(ci, cj - 1) - Height(ci, cj + 1);
                double slope = Math.Sqrt(gx * gx + gz * gz) / (2 * JoinCell);
                if (!(slope < 100)) slope = 0;   // the data's edge
                else if (slope > 0) { gx /= slope * 2 * JoinCell; gz /= slope * 2 * JoinCell; }
                double pull = Math.Min(1, slope / 0.08);
                for (int dj = -1; dj <= 1; dj++)
                    for (int di = -1; di <= 1; di++)
                    {
                        if (di == 0 && dj == 0) continue;
                        int ni = ci + di, nj = cj + dj, next = nj * JoinSide + ni;
                        if (w.Seg[next] == wall) continue;
                        double ox = (ni - JoinHalf) * JoinCell, oz = (nj - JoinHalf) * JoinCell;
                        if (ox * ox + oz * oz > JoinReach * JoinReach) continue;
                        double h = Height(ni, nj);
                        if (h > s0 + JoinMaxRiseM) continue;
                        double len = di != 0 && dj != 0 ? 1.41421356 : 1;
                        double along = (di * gx + dj * gz) / len;
                        double step = len * JoinCell * (1 + 2.5 * pull * (1 - along)) + 12 * Math.Max(0, h - s0);
                        float total = (float)(cost + step);
                        if (total >= w.Cost[next]) continue;
                        w.Cost[next] = total; w.From[next] = cur;
                        w.Open.Enqueue(next, total);
                    }
            }
            if (goal < 0) return null;

            var xs = new List<double>(); var zs = new List<double>();
            for (int at = goal; at >= 0; at = w.From[at]) { xs.Add(x + (at % JoinSide - JoinHalf) * JoinCell); zs.Add(z + (at / JoinSide - JoinHalf) * JoinCell); }
            xs.Reverse(); zs.Reverse();
            if (area)
            {
                // two cells into the lake or river, so the channel meets its water and not its shore
                int l = xs.Count;
                double ux = xs[l - 1] - xs[l - 2], uz = zs[l - 1] - zs[l - 2];
                xs.Add(xs[l - 1] + ux); zs.Add(zs[l - 1] + uz);
            }
            else
            {
                // onto the stream's own line
                int seg = w.Seg[goal];
                SegDistance(set, seg, xs[^1], zs[^1], out double t);
                double ex = set.Ax[seg] + t * (set.Bx[seg] - set.Ax[seg]), ez = set.Az[seg] + t * (set.Bz[seg] - set.Az[seg]);
                endS = set.Sa[seg] + t * (set.Sb[seg] - set.Sa[seg]);
                if (xs.Count > 1) { xs[^1] = ex; zs[^1] = ez; } else { xs.Add(ex); zs.Add(ez); }
            }
            // the grid's corners rounded off
            for (int pass = 0; pass < 3; pass++)
            {
                double lx = xs[0], lz = zs[0];
                for (int i = 1; i + 1 < xs.Count; i++)
                {
                    double nx = (lx + 2 * xs[i] + xs[i + 1]) / 4, nz = (lz + 2 * zs[i] + zs[i + 1]) / 4;
                    lx = xs[i]; lz = zs[i]; xs[i] = nx; zs[i] = nz;
                }
            }
            var f = new Join { X = new float[xs.Count], Z = new float[xs.Count], S = new float[xs.Count], HalfW = c.RunHalfW[run], Depth = c.RunDepth[run], Key = JoinKey(segKey), Attr = (byte)(2 | c.RunAttr[run] & AttrDry) };
            double s = s0;
            for (int i = 0; i < xs.Count; i++)
            {
                if (i > 0)
                {
                    // level with the ground, never rising
                    double h = model.ElevationAt(xs[i], zs[i], out bool inside);
                    if (inside) s = Math.Min(s, h);
                    s = Math.Max(s, Math.Min(endS, s0));   // ...nor under the water it runs into
                    if (i == xs.Count - 1) s = Math.Min(s, endS);
                    s = Math.Min(s, f.S[i - 1]);
                    // a dip on the way, lower than the water at its far side: no join rather than a channel on a dam
                    if (inside && i < xs.Count - (area ? 2 : 1) && s > h + JoinMaxDamM) return null;
                }
                f.X[i] = (float)xs[i]; f.Z[i] = (float)zs[i]; f.S[i] = (float)s;
            }
            return f;
        }

        bool IsSea(double x, double z, double h) => model.Halves(h) < 0 && !model.InBasin(x, z);
    }
}
