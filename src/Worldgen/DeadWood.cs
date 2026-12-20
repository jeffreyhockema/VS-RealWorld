using System;
using System.Collections.Generic;
using System.Threading;
using Newtonsoft.Json.Linq;
using RealWorld.ClimateRules;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Dead wood in Real World forests (docs/VEGETATION.md, "Dead wood"): standing snags, fallen logs and old stumps, placed
    /// with the trees of a chunk that has vegetation classes (<see cref="VegetationPlacement"/> calls <see cref="Place"/> at
    /// the end of its tree step), by the class's age and tree density and by the fire mosaic.
    /// <list type="bullet">
    /// <item><b>Snags</b> are grown by a species' <c>snag</c> size class in the tree roster (Real World Asset Pack has one per
    /// species, tools/assets/make_snags.py). A species without one (Real World alone, with vanilla's trees) gets no snags.</item>
    /// <item><b>Fallen logs</b> are lines of the species' horizontal logs (bark or, for the long-dead, debarked) along the
    /// ground, with moss on top in a wet climate; small decayed ones are vanilla's rotten logs.</item>
    /// <item><b>Stumps</b>, the old logging's, are a block or two of upright log, or vanilla's rotten stump.</item>
    /// </list>
    /// Amounts per hectare are rough figures for Pacific Northwest forests a century on (old growth: about 20 big snags and
    /// 50 logs a hectare; managed mature stands far fewer; young stands after a fire or logging keep the old stand's logs),
    /// scaled by tree density and the fire class; a class may set its own with <c>deadWood: { snags, logs, stumps }</c>
    /// (per hectare) in vegetation-classes.json.
    /// </summary>
    public static partial class DeadWood
    {
        /// <summary>Per hectare (snags, logs, stumps) at a tree density of <see cref="DensityRef"/>, by the class's age.</summary>
        public static readonly Dictionary<string, (double snags, double logs, double stumps)> PerHa = new()
        {
            ["old"] = (20, 50, 0),
            ["mature"] = (8, 25, 4),
            ["young"] = (4, 30, 6),
            ["none"] = (1, 2, 0),
        };

        public const double DensityRef = 70;

        /// <summary>The fire class's factors on (snags, logs, stumps): a recent burn stands full of snags, frequent low fire
        /// burns up the dead wood (FireEffects classes 1-5).</summary>
        static readonly (double snags, double logs, double stumps)[] FireFactor =
        {
            (1, 1, 1),
            (3.0, 1.5, 0.5),   // 1 young regrowth: the burned stand's snags and logs
            (1.5, 1.5, 0.7),   // 2 young-to-mid stand
            (1.2, 1.6, 0.5),   // 3 a real burn of 1999-2025, 100+ years on: most snags fallen
            (0.4, 0.3, 0.5),   // 4 frequent low-severity fire
            (1.3, 1.2, 0.8),   // 5 mixed severity
        };

        // stats (/rwveg stats)
        static long snags, logs, stumps;
        public static string Stats() => $"dead wood: {Interlocked.Read(ref snags)} snags, {Interlocked.Read(ref logs)} logs, {Interlocked.Read(ref stumps)} stumps";
        public static void ResetStats() { snags = 0; logs = 0; stumps = 0; lock (recent) recent.Clear(); }

        // the last pieces placed, for /rwveg deadwood (finding one to look at)
        static readonly List<(string kind, int x, int y, int z)> recent = new();
        const int RecentMax = 4096;
        static void Remember(string kind, BlockPos p)
        {
            lock (recent)
            {
                if (recent.Count >= RecentMax) recent.RemoveRange(0, RecentMax / 4);
                recent.Add((kind, p.X, p.Y, p.Z));
            }
        }

        /// <summary>The nearest remembered piece of a kind (snag, log, stump or null for any) to a point, within a radius.</summary>
        public static (string kind, int x, int y, int z)? Nearest(string kind, double x, double z, double radius)
        {
            (string, int, int, int)? best = null; double bd = radius * radius;
            lock (recent)
                foreach (var r in recent)
                {
                    if (kind != null && r.kind != kind) continue;
                    double d = (r.x - x) * (r.x - x) + (r.z - z) * (r.z - z);
                    if (d < bd) { bd = d; best = r; }
                }
            return best;
        }

        /// <summary>A class's own amounts (per hectare), from its <c>deadWood</c> field; null = by its age.</summary>
        public static (double, double, double)? Override(JToken j)
        {
            if (j is not JObject o) return null;
            return ((double?)o["snags"] ?? 0, (double?)o["logs"] ?? 0, (double?)o["stumps"] ?? 0);
        }

        static Block moss;
        static readonly Dictionary<string, Block[]> logBlocks = new(StringComparer.Ordinal);
        static readonly object gate = new();
        static Block rotEast, rotMid, rotWest, rotStump;
        static volatile bool vanillaLooked;

        static ICoreServerAPI sapi;

        /// <summary>For a new world: forgets the last world's blocks and counts. Null lets go of the server (see <see cref="VegetationPlacement.Disable"/>).</summary>
        public static void Reset(ICoreServerAPI api)
        {
            lock (gate) { sapi = api; logBlocks.Clear(); moss = null; rotEast = rotMid = rotWest = rotStump = null; vanillaLooked = false; }
            ResetStats();
        }

        public sealed class Context
        {
            public IWorldGenBlockAccessor Ba;
            public ushort[] Heightmap;
            public int ChunkX, ChunkZ, WorldHeight;
            public System.Func<int, int, VegetationClasses.VegClass> ClassAt;
            public System.Func<int, int, int> FireAt;
            public System.Func<int, int, bool> CanPlace;
            public System.Func<int, int, float> MossAt;
            public System.Func<VegetationClasses.VegClass, LCGRandom, int, int, TreeGenInstance> Snag;
            public System.Func<VegetationClasses.VegClass, LCGRandom, string> Species;
            public EnumHemisphere Hemisphere;
        }

        /// <summary>Places a chunk's snags, logs and stumps (call after its trees, with the chunk's own random).</summary>
        public static void Place(Context c, LCGRandom rnd)
        {
            LookUpVanilla(c.Ba);
            // amounts from the class and fire at the chunk's middle (a chunk is 0.1024 ha); each spot checks its own class
            int mx = c.ChunkX * 32 + 16, mz = c.ChunkZ * 32 + 16;
            var main = c.ClassAt(mx, mz);
            if (main == null || !main.HasTrees) return;
            var rate = Rate(main, c.FireAt(mx, mz));
            int nSnag = Count(rate.snags * 0.1024, rnd), nLog = Count(rate.logs * 0.1024, rnd), nStump = Count(rate.stumps * 0.1024, rnd);
            for (int i = 0; i < nSnag; i++) PlaceSnag(c, rnd);
            for (int i = 0; i < nLog; i++) PlaceLog(c, rnd);
            for (int i = 0; i < nStump; i++) PlaceStump(c, rnd);
        }

        public static (double snags, double logs, double stumps) Rate(VegetationClasses.VegClass cls, int fireClass)
        {
            var r = cls.DeadWood ?? (PerHa.TryGetValue(cls.Age ?? "mature", out var a) ? a : PerHa["mature"]);
            if (cls.DeadWood == null)
            {
                double d = GameMath.Clamp(cls.TreeDensity / DensityRef, 0.2, 1.3);
                r = (r.Item1 * d, r.Item2 * d, r.Item3 * d);
            }
            var f = fireClass > 0 && fireClass < FireFactor.Length ? FireFactor[fireClass] : FireFactor[0];
            return (r.Item1 * f.snags, r.Item2 * f.logs, r.Item3 * f.stumps);
        }

        static int Count(double mean, LCGRandom rnd)
        {
            int n = (int)mean;
            return n + (rnd.NextDouble() < mean - n ? 1 : 0);
        }

        /// <summary>A spot in the chunk (1-block margin) with dry, fertile-enough ground and a class with trees; ground y, or -1.</summary>
        static int Ground(Context c, int lx, int lz, out VegetationClasses.VegClass cls, BlockPos pos)
        {
            cls = null;
            int x = c.ChunkX * 32 + lx, z = c.ChunkZ * 32 + lz;
            int y = c.Heightmap[lz * 32 + lx];
            if (y <= 0 || y >= c.WorldHeight - 20) return -1;
            cls = c.ClassAt(x, z);
            if (cls == null || !cls.HasTrees) return -1;
            pos.Set(x, y + 1, z);
            if (c.Ba.GetBlock(pos, BlockLayersAccess.Fluid).IsLiquid()) return -1;
            pos.Y = y;
            if (c.Ba.GetBlock(pos, BlockLayersAccess.Fluid).IsLiquid()) return -1;
            var ground = c.Ba.GetBlock(pos);
            if (ground.Fertility == 0 || ground.Replaceable >= 6000) return -1;
            if (!c.CanPlace(x, z)) return -1;
            return y;
        }

        static bool Free(IWorldGenBlockAccessor ba, BlockPos pos)
        {
            var b = ba.GetBlock(pos);
            return b.Replaceable >= 6000 && !ba.GetBlock(pos, BlockLayersAccess.Fluid).IsLiquid();
        }

        static void PlaceSnag(Context c, LCGRandom rnd)
        {
            var pos = new BlockPos(0);
            int lx = 2 + rnd.NextInt(28), lz = 2 + rnd.NextInt(28);
            int y = Ground(c, lx, lz, out var cls, pos);
            if (y < 0) return;
            var tree = c.Snag(cls, rnd, c.ChunkX * 32 + lx, c.ChunkZ * 32 + lz);
            if (tree == null) return;
            pos.Set(c.ChunkX * 32 + lx, y, c.ChunkZ * 32 + lz);
            pos.Up();
            if (!Free(c.Ba, pos)) return;
            pos.Down();
            tree.skipForestFloor = true;
            tree.hemisphere = c.Hemisphere;
            // how much bark it has lost: scales the generator's otherLogChance (vanilla's aged debarked log; make_snags.py), 0.2-1.8 times
            tree.otherBlockChance = 0.2f + 1.6f * (float)rnd.NextDouble();
            tree.GrowTree(c.Ba, pos, rnd);
            SplinterTop(c.Ba, pos, rnd.NextInt);
            Interlocked.Increment(ref snags);
            Remember("snag", pos);
        }

        static void PlaceLog(Context c, LCGRandom rnd)
        {
            var pos = new BlockPos(0);
            bool alongX = rnd.NextDouble() < 0.5;
            int len = 3 + rnd.NextInt(10);
            int lx = 1 + rnd.NextInt(30), lz = 1 + rnd.NextInt(30);
            int y0 = Ground(c, lx, lz, out var cls, pos);
            if (y0 < 0) return;
            string sp = c.Species(cls, rnd);
            if (sp == null) return;
            int x0 = c.ChunkX * 32 + lx, z0 = c.ChunkZ * 32 + lz;
            float mossChance = c.MossAt(x0, z0);
            // a small decayed log along x: vanilla's half-height rotten log; else full logs, with bark or long-dead debarked
            Block rE = rotEast, rM = rotMid, rW = rotWest, mo = moss;
            bool rotten = alongX && rE != null && rnd.NextDouble() < (cls.Age == "old" ? 0.15 : 0.35);
            Block log = rotten ? null : LogBlock(c, sp, alongX, rnd.NextDouble() < 0.4);
            if (!rotten && log == null) return;
            int y = y0 + 1, dir = rnd.NextDouble() < 0.5 ? -1 : 1;
            // walk the line: stop at the chunk edge, against rising ground, or over a drop of more than 2
            var cells = new List<(int lx, int lz)>(len);
            for (int i = 0; i < len; i++)
            {
                int ax = alongX ? lx + dir * i : lx, az = alongX ? lz : lz + dir * i;
                if (ax < 1 || ax > 30 || az < 1 || az > 30) break;
                int h = c.Heightmap[az * 32 + ax];
                if (h >= y || h < y - 3) break;
                pos.Set(c.ChunkX * 32 + ax, y, c.ChunkZ * 32 + az);
                if (!Free(c.Ba, pos) || !c.CanPlace(pos.X, pos.Z)) break;
                // a log is not held up by air below both its ends: the first and last must rest on the ground
                cells.Add((ax, az));
            }
            while (cells.Count > 0 && c.Heightmap[cells[^1].lz * 32 + cells[^1].lx] != y - 1) cells.RemoveAt(cells.Count - 1);
            if (cells.Count < (rotten ? 2 : 3)) return;
            if (rotten && dir < 0) cells.Reverse(); // rotten logs run west to east
            for (int i = 0; i < cells.Count; i++)
            {
                pos.Set(c.ChunkX * 32 + cells[i].lx, y, c.ChunkZ * 32 + cells[i].lz);
                Block b = !rotten ? log : i == 0 ? rW : i == cells.Count - 1 ? rE : rM;
                c.Ba.SetBlock(b.BlockId, pos);
                if (!rotten && mo != null && rnd.NextDouble() < mossChance) c.Ba.SetDecor(mo, pos, BlockFacing.UP);
            }
            Interlocked.Increment(ref logs);
            var mid = cells[cells.Count / 2];
            Remember("log", new BlockPos(c.ChunkX * 32 + mid.lx, y, c.ChunkZ * 32 + mid.lz));
        }

        static void PlaceStump(Context c, LCGRandom rnd)
        {
            var pos = new BlockPos(0);
            int lx = 1 + rnd.NextInt(30), lz = 1 + rnd.NextInt(30);
            int y = Ground(c, lx, lz, out var cls, pos);
            if (y < 0) return;
            pos.Up();
            if (!Free(c.Ba, pos)) return;
            string sp = c.Species(cls, rnd);
            Block log = sp == null ? null : LogBlock(c, sp, null, rnd.NextDouble() < 0.5);
            Block rS = rotStump, mo = moss;
            if (log == null || (rS != null && rnd.NextDouble() < 0.4))
            {
                if (rS == null) return;
                c.Ba.SetBlock(rS.BlockId, pos);
            }
            else
            {
                int h = 1 + (rnd.NextDouble() < 0.3 ? 1 : 0);
                float mossChance = c.MossAt(pos.X, pos.Z);
                for (int i = 0; i < h; i++)
                {
                    if (i > 0) { pos.Up(); if (!Free(c.Ba, pos)) break; }
                    c.Ba.SetBlock(log.BlockId, pos);
                    if (mo != null && rnd.NextDouble() < mossChance) c.Ba.SetDecor(mo, pos, BlockFacing.HORIZONTALS[rnd.NextInt(4)]);
                }
            }
            Interlocked.Increment(ref stumps);
            Remember("stump", pos);
        }

        /// <summary>A species' log, lying along x (true), along z (false) or upright (null); with its bark or debarked.</summary>
        static Block LogBlock(Context c, string species, bool? alongX, bool debarked)
        {
            string axis = alongX == null ? "ud" : alongX.Value ? "we" : "ns";
            string key = species + "|" + axis;
            Block[] pair;
            lock (gate)
            {
                if (!logBlocks.TryGetValue(key, out pair))
                {
                    // the wood a species' own generator grows (Real World Asset Pack's, or the base's vanilla stand-in)
                    Block bark = TreeRoster.WoodBlock(species, "log-grown-{wood}-" + axis);
                    // bare wood long dead is weathered grey-brown: vanilla's aged debarked log (the species' own debarked log is
                    // fresh, bright wood), else the species' own
                    Block bare = sapi?.World.GetBlock(new AssetLocation("game", "debarkedlog-aged-" + axis))
                        ?? TreeRoster.WoodBlock(species, "debarkedlog-{wood}-" + axis);
                    pair = new[] { bark, bare ?? bark };
                    logBlocks[key] = pair;
                }
            }
            return debarked ? pair[1] : pair[0];
        }

        static void LookUpVanilla(IWorldGenBlockAccessor ba)
        {
            if (vanillaLooked) return;
            lock (gate)
            {
                if (vanillaLooked) return;
                Block Get(string code) => sapi?.World.GetBlock(new AssetLocation("game", code));
                rotEast = Get("rottenlog-east"); rotMid = Get("rottenlog-mid"); rotWest = Get("rottenlog-west"); rotStump = Get("rottenlog-stump");
                if (rotEast == null || rotMid == null || rotWest == null) rotEast = rotMid = rotWest = null;
                moss = Get("attachingplant-spottymoss");
                vanillaLooked = true;
            }
        }
    }
}
