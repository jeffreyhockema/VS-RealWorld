using System;
using System.Collections.Concurrent;
using System.Collections.Generic;

namespace RealWorld.Terrain
{
    /// <summary>
    /// Islets of surf-zone land that are not there. Along the open coast the lidar's ground over a wave-cut shelf holds breaking
    /// waves: flat patches 0 to 1 m over the sea's surface, tens of metres across, with 5 m of water all round them
    /// (n44w125 north of Sea Lion Caves: a dozen of them 30 to 500 m off the cliffs, all at 2.0 to 2.2 m, the water's own
    /// level). In the game they were soil and grass a block off the sea. The bake's "awash" specks (<see cref="Worldgen.SurfacePass.Awash"/>)
    /// catch only those up to four 10 m samples across; this catches any that is small and fully cut off.
    /// <para>A lattice of <see cref="Cell"/> block cells is read through <see cref="TerrainModel.SurfaceZoneClass"/>; the low
    /// land (class 1) 8-connected to a column is flooded, and when it holds at most <see cref="MaxCells"/> cells and every cell
    /// round it is sea (class 0), it is an islet and the sea runs over it. Land that touches any higher ground, a lake or river,
    /// a basin or the data's edge, or is bigger, is left alone (a shelf at a cliff's foot, a beach, a marsh). The answer is a
    /// function of the data only (never of the order chunks are made in): a flood that gives up marks the cells it saw as land
    /// to keep, and any other cell of that land gives up too.</para>
    /// Where the data has no coast surface (<see cref="TerrainModel.Surface"/> null) nothing is done.
    /// </summary>
    public sealed class SurfaceIslets
    {
        /// <summary>Highest ground (half blocks over the sea's surface block) that can be an islet: one block, the foreshore's top.</summary>
        public const int MaxHalves = 2;
        /// <summary>Lattice cell size (blocks) and the most cells an islet holds (about 2 ha).</summary>
        const int Cell = 3, MaxCells = 2500;
        /// <summary>Off switch, for comparing a world with and without (REALWORLD_RIG_NO_SURFZONE set).</summary>
        public static readonly bool Enabled = Environment.GetEnvironmentVariable("REALWORLD_RIG_NO_SURFZONE") == null;

        readonly Func<double, double, int> zoneClass;
        readonly int maxCells;
        /// <summary>Per lattice cell that was flooded: whether it is an islet.</summary>
        readonly ConcurrentDictionary<long, bool> known = new ConcurrentDictionary<long, bool>();
        /// <summary>Cache size before it starts over (about 30 MB; an answer is cheap to work out again, and two instances exist).</summary>
        const int MaxKnown = 500_000;

        /// <param name="zoneClass">The class of a block column (x east, z south): 0 sea, 1 low land, 2 anything else.</param>
        /// <param name="maxCells">The most lattice cells an islet holds.</param>
        public SurfaceIslets(Func<double, double, int> zoneClass, int maxCells = MaxCells) { this.zoneClass = zoneClass; this.maxCells = maxCells; }

        static long Key(int i, int j) => ((long)i << 32) ^ (uint)j;

        int ClassOf(int i, int j) => zoneClass(i * Cell + Cell * 0.5, j * Cell + Cell * 0.5);

        /// <summary>Whether the low ground at a block column is an islet. Its own lattice cell is low land: the flood decides.
        /// The cell is sea (the column is at its edge): kept if higher ground touches the cell or any low land around it is
        /// not an islet; otherwise (an islet's edge, or a stray speck) it is sea.</summary>
        public bool IsIslet(double x, double z, bool basin)
        {
            if (basin) return false;
            int i = (int)Math.Floor(x / Cell), j = (int)Math.Floor(z / Cell);
            int own = ClassOf(i, j);
            if (own == 2) return false;
            if (own == 1) return Islet(i, j);
            for (int dj = -1; dj <= 1; dj++)
                for (int di = -1; di <= 1; di++)
                {
                    if (di == 0 && dj == 0) continue;
                    int c = ClassOf(i + di, j + dj);
                    if (c == 2 || (c == 1 && !Islet(i + di, j + dj))) return false;
                }
            return true;
        }

        bool Islet(int i0, int j0)
        {
            if (known.TryGetValue(Key(i0, j0), out bool r)) return r;
            var seen = new HashSet<long> { Key(i0, j0) };
            var queue = new Queue<(int, int)>();
            queue.Enqueue((i0, j0));
            bool islet = true;
            while (queue.Count > 0 && islet)
            {
                var (i, j) = queue.Dequeue();
                for (int dj = -1; dj <= 1 && islet; dj++)
                    for (int di = -1; di <= 1; di++)
                    {
                        if (di == 0 && dj == 0) continue;
                        long k = Key(i + di, j + dj);
                        if (seen.Contains(k)) continue;
                        if (known.TryGetValue(k, out bool kn))
                        {
                            // a neighbour already decided: land of one piece is one answer
                            if (!kn) { islet = false; break; }
                            seen.Add(k);
                            continue;
                        }
                        int c = ClassOf(i + di, j + dj);
                        if (c == 2) { islet = false; break; }
                        if (c == 0) continue;
                        seen.Add(k);
                        if (seen.Count > maxCells) { islet = false; break; }
                        queue.Enqueue((i + di, j + dj));
                    }
            }
            if (known.Count > MaxKnown) known.Clear();
            foreach (long k in seen) known[k] = islet;
            return islet;
        }
    }
}
