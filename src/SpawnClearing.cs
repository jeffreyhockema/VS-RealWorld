using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld
{
    /// <summary>
    /// A small clearing at a new world's spawn: no tree stands within <see cref="Radius"/> blocks of it (a circle about 6
    /// blocks across), so the first thing a player sees is the sky and the land around, not a trunk. Every tree with wood in
    /// the circle is taken down whole (its trunk, branches and the leaves nearer its wood than any other tree's), with what
    /// hangs on it (vines, a wild beehive, the snow on its leaves); leaves of trees outside that overhang the circle are cut
    /// back too. Roots in the ground stay. Done once, when the spawn is checked at the first join (RealWorldSystem.CheckSpawn).
    /// </summary>
    static class SpawnClearing
    {
        public const int Radius = 3;
        /// <summary>How far (blocks, horizontally) from the spawn a tree taken down may reach: the chunks this far out are loaded first.</summary>
        public const int Reach = 20;
        const int Up = 120, LeafReach = 5, MaxLogs = 30000;

        /// <summary>Takes the trees out of the circle around (x, z); returns the number of blocks removed. The chunks within
        /// <see cref="Reach"/> + <see cref="LeafReach"/> must be loaded.</summary>
        public static int Clear(ICoreServerAPI api, int x, int z)
        {
            var ba = api.World.BlockAccessor;
            int maxY = api.WorldManager.MapSizeY - 1;
            var pos = new BlockPos(0);
            int Ground(int px, int pz)
            {
                var mc = api.WorldManager.GetMapChunk(px >> 5, pz >> 5);
                return mc?.WorldGenTerrainHeightMap == null ? -1 : mc.WorldGenTerrainHeightMap[(pz & 31) * 32 + (px & 31)];
            }
            Block At(int px, int py, int pz) => py < 0 || py > maxY ? null : ba.GetBlock(pos.Set(px, py, pz));
            bool InCircle(int px, int pz) => (px - x) * (px - x) + (pz - z) * (pz - z) <= Radius * Radius + 1;

            // the wood of every tree that stands in the circle, followed through its trunk and branches
            var logs = new HashSet<(int, int, int)>();
            var queue = new Queue<(int, int, int)>();
            var cut = new HashSet<(int, int, int)>();
            for (int dz = -Radius; dz <= Radius; dz++)
                for (int dx = -Radius; dx <= Radius; dx++)
                {
                    int px = x + dx, pz = z + dz;
                    if (!InCircle(px, pz)) continue;
                    int g = Ground(px, pz);
                    if (g < 0) continue;
                    for (int py = g + 1; py <= Math.Min(maxY, g + Up); py++)
                    {
                        var b = At(px, py, pz);
                        if (b == null) continue;
                        if (IsWood(b)) { if (logs.Add((px, py, pz))) queue.Enqueue((px, py, pz)); }
                        else if (b.BlockMaterial == EnumBlockMaterial.Leaves) cut.Add((px, py, pz));
                    }
                }
            while (queue.Count > 0 && logs.Count < MaxLogs)
            {
                var (lx, ly, lz) = queue.Dequeue();
                for (int oy = -1; oy <= 1; oy++)
                    for (int oz = -1; oz <= 1; oz++)
                        for (int ox = -1; ox <= 1; ox++)
                        {
                            int nx = lx + ox, ny = ly + oy, nz = lz + oz;
                            if ((nx - x) * (nx - x) + (nz - z) * (nz - z) > Reach * Reach || logs.Contains((nx, ny, nz))) continue;
                            var b = At(nx, ny, nz);
                            if (b == null || !IsWood(b)) continue;
                            // the roots under the ground stay
                            int g = Ground(nx, nz);
                            if (g < 0 || ny <= g) continue;
                            logs.Add((nx, ny, nz));
                            queue.Enqueue((nx, ny, nz));
                        }
            }

            // their leaves: each leaf goes with the nearest wood within reach, so a neighbour keeps its own crown
            if (logs.Count > 0)
            {
                int x0 = int.MaxValue, y0 = int.MaxValue, z0 = int.MaxValue, x1 = int.MinValue, y1 = int.MinValue, z1 = int.MinValue;
                foreach (var (lx, ly, lz) in logs)
                {
                    x0 = Math.Min(x0, lx); y0 = Math.Min(y0, ly); z0 = Math.Min(z0, lz);
                    x1 = Math.Max(x1, lx); y1 = Math.Max(y1, ly); z1 = Math.Max(z1, lz);
                }
                x0 -= LeafReach; y0 -= LeafReach; z0 -= LeafReach; x1 += LeafReach; y1 += LeafReach; z1 += LeafReach;
                // all the wood around, ours or not, by 4-block buckets
                var buckets = new Dictionary<(int, int, int), List<(int, int, int)>>();
                var leaves = new List<(int, int, int)>();
                for (int py = Math.Max(0, y0 - LeafReach); py <= Math.Min(maxY, y1 + LeafReach); py++)
                    for (int pz = z0 - LeafReach; pz <= z1 + LeafReach; pz++)
                        for (int px = x0 - LeafReach; px <= x1 + LeafReach; px++)
                        {
                            var b = At(px, py, pz);
                            if (b == null || b.Id == 0) continue;
                            if (IsWood(b))
                            {
                                var key = (px >> 2, py >> 2, pz >> 2);
                                if (!buckets.TryGetValue(key, out var list)) buckets[key] = list = new List<(int, int, int)>();
                                list.Add((px, py, pz));
                            }
                            else if (b.BlockMaterial == EnumBlockMaterial.Leaves && px >= x0 && px <= x1 && py >= y0 && py <= y1 && pz >= z0 && pz <= z1)
                                leaves.Add((px, py, pz));
                        }
                foreach (var (px, py, pz) in leaves)
                {
                    int best = int.MaxValue;
                    bool ours = false;
                    for (int by = (py - LeafReach) >> 2; by <= (py + LeafReach) >> 2; by++)
                        for (int bz = (pz - LeafReach) >> 2; bz <= (pz + LeafReach) >> 2; bz++)
                            for (int bx = (px - LeafReach) >> 2; bx <= (px + LeafReach) >> 2; bx++)
                            {
                                if (!buckets.TryGetValue((bx, by, bz), out var list)) continue;
                                foreach (var w in list)
                                {
                                    int d = (w.Item1 - px) * (w.Item1 - px) + (w.Item2 - py) * (w.Item2 - py) + (w.Item3 - pz) * (w.Item3 - pz);
                                    if (d > LeafReach * LeafReach) continue;
                                    bool o = logs.Contains(w);
                                    if (d < best || d == best && o) { best = d; ours = o; }
                                }
                            }
                    if (ours) cut.Add((px, py, pz));
                }
            }
            foreach (var l in logs) cut.Add(l);
            if (cut.Count == 0) return 0;

            // what hangs on them
            var extra = new List<(int, int, int)>();
            foreach (var (px, py, pz) in cut)
            {
                foreach (var (ox, oy, oz) in new[] { (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0) })
                {
                    var n = (px + ox, py + oy, pz + oz);
                    if (cut.Contains(n)) continue;
                    var b = At(n.Item1, n.Item2, n.Item3);
                    string path = b?.Code?.Path;
                    if (path == null) continue;
                    if (path.Contains("vine") || path.Contains("beehive") || oy == 1 && path.StartsWith("snowlayer")) extra.Add(n);
                }
            }
            foreach (var e in extra) cut.Add(e);

            var bulk = api.World.GetBlockAccessorBulkUpdate(true, true);
            var p = new BlockPos(0);
            foreach (var (px, py, pz) in cut) bulk.SetBlock(0, p.Set(px, py, pz));
            bulk.Commit();
            api.Logger.Notification("Real World: spawn clearing at {0}, {1}: {2} blocks of {3} tree wood and their leaves removed{4}.", x, z, cut.Count, logs.Count,
                logs.Count >= MaxLogs ? " (the wood search stopped at its limit)" : "");
            return cut.Count;
        }

        /// <summary>The wood of a tree as it grew (vanilla's and the Asset Pack's logs, resin logs, giant trunks' sections, dead
        /// wood's bare snags and fallen logs, a Joshua tree's bark), never a log a person placed.</summary>
        static bool IsWood(Block b)
        {
            string path = b.Code?.Path;
            if (path == null || b.BlockMaterial != EnumBlockMaterial.Wood || path.Contains("placed")) return false;
            return path.StartsWith("log-") || path.StartsWith("logresin") || path.StartsWith("logsection") || path.StartsWith("debarkedlog")
                || path.StartsWith("joshua");
        }
    }
}
