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
    public static class DeadWood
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

        /// <summary>
        /// A snag's broken top and plain limb stubs (graphics push r1, docs/reviews/graphics/conifers-fir-r1.md). Vanilla's TreeGen
        /// lays every log upright (-ud) and can only end a trunk flat, so after a snag grows this works on the shape alone. It
        /// finds the trunk: straight up from the base (with the +x/+z neighbours of a 2x2 trunk), stepping a block sideways
        /// only where the trunk leans, that is where the block beside has a log above it too (a one-block stub end is never
        /// taken for the trunk). A wide trunk breaks a block or two above where it stops being wide, if that is at least 55 %
        /// of the way up, so the last of it stands up from one side of the break and its other columns end raggedly, each
        /// zero to two blocks lower. Every other log joined to the trunk is a limb
        /// stub: it goes, and below the top four blocks one straight, level run of one or two logs (laid along the run) takes its
        /// place, out of the side it left from. Above the trunk only upright pieces: half the time the last block breaks away,
        /// and mostly a thin splinter (the species' fence post) one or two blocks high stands on it. Nothing is ever offset at
        /// the top. A broadleaf snag's top block is bare debarked wood half the time. A conifer snag (r1 game 8) loses the flare
        /// logs beside a 1-wide foot, keeps two or three runs (each out of its own side, the lowest shortest) or none, and its
        /// bark comes off from the top down: the top 30-45 % bare silver wood with a ragged edge, bark below with a bare patch or
        /// two low down. <paramref name="next"/>(n) is a random int in 0..n-1.
        /// </summary>
        public static void SplinterTop(IBlockAccessor ba, BlockPos ground, System.Func<int, int> next)
        {
            var p = ground.UpCopy();
            int bx = p.X, by = p.Y, bz = p.Z;
            var baseLog = ba.GetBlock(p);
            if (!IsLog(baseLog)) return;
            bool broadleaf = Broadleaf.Contains(WoodOf(baseLog));
            bool At(int x, int y, int z) => IsLog(ba.GetBlock(p.Set(x, y, z)));
            // the footprint: the base and every log beside it at the base's level, so a 2x2 bole and the flare columns of a redwood
            // (-1..2 round it) count as trunk, not as stubs
            var foot = new List<(int dx, int dz)> { (0, 0) };
            for (int fx = -1; fx <= 2; fx++)
                for (int fz = -1; fz <= 2; fz++)
                    if ((fx != 0 || fz != 0) && At(bx + fx, by, bz + fz)) foot.Add((fx, fz));
            // the trunk's main column, then each level's cells
            var main = new List<(int x, int y, int z)> { (bx, by, bz) };
            int cx = bx, cy = by, cz = bz;
            while (main.Count < 160)
            {
                if (At(cx, cy + 1, cz)) cy++;
                else
                {
                    bool moved = false;
                    for (int dx = -1; dx <= 1 && !moved; dx++)
                        for (int dz = -1; dz <= 1 && !moved; dz++)
                            if ((dx != 0 || dz != 0) && At(cx + dx, cy + 1, cz + dz) && At(cx + dx, cy + 2, cz + dz)) { cx += dx; cz += dz; cy++; moved = true; }
                    if (!moved) break;
                }
                main.Add((cx, cy, cz));
            }
            if (main.Count < 6) return;
            var levels = new List<List<(int x, int y, int z)>>();
            for (int k = 0; k < main.Count; k++)
            {
                var (mx, my, mz) = main[k];
                var cells = new List<(int x, int y, int z)> { (mx, my, mz) };
                foreach (var (fx, fz) in foot)
                    if ((fx != 0 || fz != 0) && At(mx + fx, my, mz + fz)
                        && (k == 0 || levels[k - 1].Contains((main[k - 1].x + fx, my - 1, main[k - 1].z + fz)))) cells.Add((mx + fx, my, mz + fz));
                levels.Add(cells);
            }
            // a conifer trunk only one block wide from its fifth block up does not buttress: the flare logs beside its foot go (one
            // left beside the ponderosa snag's base made a lopsided, one-sided foot in r1 game 8); a 2x2 bole keeps its flares
            if (!broadleaf && foot.Count > 1 && levels.Count > 4 && levels[4].Count == 1)
            {
                for (int k = 0; k < 4; k++)
                    for (int i = levels[k].Count - 1; i >= 1; i--) { var c = levels[k][i]; ba.SetBlock(0, p.Set(c.x, c.y, c.z)); levels[k].RemoveAt(i); }
                foot.RemoveRange(1, foot.Count - 1);
            }
            var trunk = new HashSet<(int, int, int)>();
            foreach (var l in levels) foreach (var c in l) trunk.Add(c);
            int top = main.Count - 1;
            bool wideBreak = false;
            if (foot.Count > 1)
            {
                int lw = 0;
                for (int k = 0; k < levels.Count; k++) if (levels[k].Count >= 2) lw = k;
                int cut = lw + 1 + next(2);
                if (cut < top && cut >= 0.55 * top) { top = cut; wideBreak = true; }
            }
            // the limb stubs: every log joined to the trunk (from its third block up) that is not trunk, removed whole
            var seen = new HashSet<(int, int, int)>(trunk);
            var stubs = new List<(int k, (int x, int y, int z) at, (int x, int y, int z) start, List<(int x, int y, int z)> comp)>();
            for (int k = 2; k < levels.Count; k++)
                foreach (var at in levels[k])
                    for (int dy = -1; dy <= 1; dy++)
                        for (int dx = -1; dx <= 1; dx++)
                            for (int dz = -1; dz <= 1; dz++)
                            {
                                var s = (at.x + dx, at.y + dy, at.z + dz);
                                if (s.Item2 < by || seen.Contains(s) || !At(s.Item1, s.Item2, s.Item3)) continue;
                                var comp = new List<(int x, int y, int z)>();
                                bool foreign = false;  // joined to logs farther out or lying down: another tree's, or a fallen log; left alone
                                var todo = new Stack<(int, int, int)>();
                                todo.Push(s); seen.Add(s);
                                while (todo.Count > 0)
                                {
                                    var c = todo.Pop(); comp.Add(c);
                                    for (int ey = -1; ey <= 1; ey++)
                                        for (int ex = -1; ex <= 1; ex++)
                                            for (int ez = -1; ez <= 1; ez++)
                                            {
                                                var n = (c.Item1 + ex, c.Item2 + ey, c.Item3 + ez);
                                                if (seen.Contains(n) || !At(n.Item1, n.Item2, n.Item3)) continue;
                                                if (n.Item2 < by || !ba.GetBlock(p.Set(n.Item1, n.Item2, n.Item3)).Code.Path.EndsWith("-ud") || System.Math.Abs(n.Item1 - main[k].x) > 6 || System.Math.Abs(n.Item3 - main[k].z) > 6
                                                    || System.Math.Abs(n.Item2 - at.y) > 6) { foreign = true; continue; }
                                                seen.Add(n); todo.Push(n);
                                            }
                                }
                                if (!foreign) stubs.Add((k, at, s, comp));
                            }
            Block logOf = null;  // a stub's log, read before it goes
            var stubLogs = new List<Block>();
            foreach (var st in stubs)
            {
                stubLogs.Add(ba.GetBlock(p.Set(st.start.x, st.start.y, st.start.z)));
                foreach (var c in st.comp) ba.SetBlock(0, p.Set(c.x, c.y, c.z));
            }
            for (int k = top + 1; k < levels.Count; k++)
                foreach (var c in levels[k]) ba.SetBlock(0, p.Set(c.x, c.y, c.z));
            // a conifer trunk still wide at its top (a redwood's 2x2 bole runs to the break) was cut flat, sawn-looking: its other
            // columns end one to three blocks lower, so the main column stands up from one side
            bool wideTop = !wideBreak && !broadleaf && levels[top].Count >= 2;
            if (wideBreak || wideTop)  // the other columns of a wide break end raggedly, each zero to two blocks lower, all upright
                foreach (var (fx, fz) in foot)
                {
                    if (fx == 0 && fz == 0) continue;
                    int drop = wideTop ? 1 + next(3) : next(3);
                    for (int k = top; k >= 0 && k >= top - 4 && drop > 0; k--)  // (near the break only: not a redwood's low flares)
                    {
                        var c = (main[k].x + fx, main[k].y, main[k].z + fz);
                        if (!levels[k].Contains(c)) continue;
                        ba.SetBlock(0, p.Set(c.Item1, c.Item2, c.Item3)); levels[k].Remove(c); trunk.Remove(c); drop--;
                    }
                }
            // a broadleaf snag keeps only two or three stubs, each at its own height, none in the top quarter (no T or cross)
            // a conifer snag (every other wood: firs, spruces, hemlocks, larches, pines, cedars, redwood, yew, juniper) keeps at
            // most one stub a level, levels two or more apart, none in the top fifth: a whorl's stubs side by side made a T or a cross
            var keep = broadleaf ? BroadleafStubs(stubs.ConvertAll(st => st.k), top, next) : ConiferStubs(stubs.ConvertAll(st => st.k), top, next);
            Block barkUd = null, bareUd = null;  // a conifer snag's bark log and long-dead bare wood (vanilla's aged debarked log)
            int bareFrom = int.MaxValue;         // the level its bare top starts at
            if (!broadleaf)
            {
                foreach (var c in main) { var b = ba.GetBlock(p.Set(c.x, c.y, c.z)); if (b.Code != null && b.Code.Path.StartsWith("log-")) { barkUd = b; break; } }
                bareUd = ba.GetBlock(new AssetLocation("game", "debarkedlog-aged-ud"));
                if (barkUd == null || bareUd == null || bareUd.Id == 0) barkUd = bareUd = null;
                else bareFrom = (int)System.Math.Round(top * (0.55 + 0.05 * next(4)));  // the top 30-45 % bare
            }
            if (broadleaf)
                for (int i = 0; i < stubs.Count; i++)
                {
                    var (k, at, s, _) = stubs[i];
                    if (k > top - 4) continue;  // the top's stubs all go
                    if (!keep.Contains(i)) continue;
                    int sx = System.Math.Sign(s.x - at.x), sz = System.Math.Sign(s.z - at.z);
                    if (sx != 0 && sz != 0) { if (next(2) == 0) sx = 0; else sz = 0; }
                    if (sx == 0 && sz == 0) continue;
                    Block along = Turned(ba, stubLogs[i], sx != 0 ? "we" : "ns");
                    if (along == null) continue;
                    // level with where the stub left the trunk (its first block may sit a level above or below; two stubs two levels
                    // apart then stood on neighbouring levels, an F on a pine snag in r1 game 6)
                    int len = 1 + next(2), ry = at.y;
                    for (int j = 1; j <= len; j++)
                    {
                        int x = at.x + sx * j, z = at.z + sz * j;
                        if (trunk.Contains((x, ry, z))) break;
                        var b = ba.GetBlock(p.Set(x, ry, z));
                        if (b.Id != 0 && b.Replaceable < 6000) break;
                        ba.SetBlock(along.BlockId, p);
                    }
                }
            else
            {
                // a conifer snag's runs: two or three, each out of its own side (two out of one side, one above the other, read as
                // an F in r1 game 7), the lowest shortest; never a lone one (a single long arm read as a gallows in r1 game 8)
                var plan = new List<(int y, (int x, int y, int z) at, int sx, int sz, int i)>();
                for (int i = 0; i < stubs.Count && plan.Count < 3; i++)
                {
                    var (k, at, s, _) = stubs[i];
                    if (k > top - 4 || !keep.Contains(i)) continue;
                    int sx = System.Math.Sign(s.x - at.x), sz = System.Math.Sign(s.z - at.z);
                    if (sx != 0 && sz != 0) { if (next(2) == 0) sx = 0; else sz = 0; }
                    if (sx == 0 && sz == 0) continue;
                    if (plan.Exists(q => q.sx == sx && q.sz == sz)) continue;
                    int x1 = at.x + sx, z1 = at.z + sz;
                    if (trunk.Contains((x1, at.y, z1))) continue;
                    var b1 = ba.GetBlock(p.Set(x1, at.y, z1));
                    if (b1.Id != 0 && b1.Replaceable < 6000) continue;
                    plan.Add((at.y, at, sx, sz, i));
                }
                if (plan.Count < 2) plan.Clear();
                plan.Sort((a, b) => a.y.CompareTo(b.y));
                for (int n = 0; n < plan.Count; n++)
                {
                    var (ry, at, sx, sz, i) = plan[n];
                    // bark below the bare top, bare wood in it (not the stub's own block: a stray debarked one striped the bark)
                    Block src = barkUd == null ? stubLogs[i] : ry - by >= bareFrom ? bareUd : barkUd;
                    Block along = Turned(ba, src, sx != 0 ? "we" : "ns");
                    if (along == null) continue;
                    int len = n == 0 ? 1 : 1 + next(2);
                    for (int j = 1; j <= len; j++)
                    {
                        int x = at.x + sx * j, z = at.z + sz * j;
                        if (trunk.Contains((x, ry, z))) break;
                        var b = ba.GetBlock(p.Set(x, ry, z));
                        if (b.Id != 0 && b.Replaceable < 6000) break;
                        ba.SetBlock(along.BlockId, p);
                    }
                }
                // bark comes off a snag from the top down: bare, silver wood over the top 30-45 %, a ragged edge (each block a level
                // either way), bark below with up to two bare patches low down (vanilla's scattered debarked logs striped the
                // ponderosa snag: barked top, a grey band, bark again, r1 game 8)
                if (barkUd != null)
                {
                    for (int k = 0; k <= top && k < levels.Count; k++)
                        foreach (var c in levels[k])
                        {
                            var b = ba.GetBlock(p.Set(c.x, c.y, c.z));
                            if (!IsLog(b)) continue;
                            if (k >= bareFrom + next(3) - 1) { if (b.Id != bareUd.Id) ba.SetBlock(bareUd.BlockId, p); }
                            else if (!b.Code.Path.StartsWith("log-")) ba.SetBlock(barkUd.BlockId, p);
                        }
                    int lowTop = System.Math.Min(bareFrom - 2, (int)(0.45 * top));
                    for (int n = next(3); n > 0 && lowTop > 1; n--)
                    {
                        int k = 1 + next(lowTop);
                        var c = levels[k][next(levels[k].Count)];
                        ba.SetBlock(bareUd.BlockId, p.Set(c.x, c.y, c.z));
                    }
                }
            }
            // the break: upright pieces only, on the main column
            var (tx, ty, tz) = main[top];
            foreach (var c in main) { var b = ba.GetBlock(p.Set(c.x, c.y, c.z)); if (b.Code != null && b.Code.Path.StartsWith("log-")) { logOf = b; break; } }
            if (!wideBreak && !wideTop && next(2) == 0 && top > 6) { ba.SetBlock(0, p.Set(tx, ty, tz)); ty--; }  // (a wide break keeps its tallest piece)
            if (logOf == null) return;
            string[] parts = logOf.Code.Path.Split('-');  // log-grown-<wood>-ud
            if (parts.Length < 4) return;
            string wood = string.Join("-", parts, 2, parts.Length - 3);
            if (broadleaf && next(2) == 0)  // (a conifer's top is already bare)
            {
                var bare = ba.GetBlock(new AssetLocation(logOf.Code.Domain, $"debarkedlog-{wood}-ud"));
                if (bare != null && bare.Id != 0) ba.SetBlock(bare.BlockId, p.Set(tx, ty, tz));
            }
            if (next(10) < 7)
            {
                var post = ba.GetBlock(new AssetLocation(logOf.Code.Domain, $"woodenfence-{wood}-empty-free"));
                if (post == null || post.Id == 0) return;
                int h = 1 + next(2);
                for (int j = 1; j <= h; j++)
                {
                    var b = ba.GetBlock(p.Set(tx, ty + j, tz));
                    if (b.Id != 0 && b.Replaceable < 6000) break;
                    ba.SetBlock(post.BlockId, p);
                }
            }
        }

        /// <summary>Broadleaf species whose snags keep only a few staggered stubs (SplinterTop, BroadleafStubs).</summary>
        static readonly HashSet<string> Broadleaf = new(StringComparer.Ordinal)
        {
            "aspen", "bigleafmaple", "vinemaple", "blackoak", "blueoak", "valleyoak", "whiteoak", "liveoak", "tanoak", "chinquapin",
            "cottonwood", "redalder", "oregonash", "sycamore", "willow", "madrone", "myrtle", "pacificdogwood", "eucalyptus"
        };

        /// <summary>The wood of a log block (log-grown-&lt;wood&gt;-ud, logresin-&lt;wood&gt;-ud, debarkedlog-&lt;wood&gt;-ud), or "".</summary>
        static string WoodOf(Block log)
        {
            string[] parts = log.Code.Path.Split('-');
            if (parts[0] == "log") return parts.Length > 3 ? parts[2] : "";
            return parts.Length > 2 ? parts[1] : "";
        }

        /// <summary>
        /// Which limb stubs a broadleaf snag keeps (indices into the stub list, whose trunk levels are <paramref name="levels"/>):
        /// two or three, each on its own level and at least two levels from another, none in the top quarter of the trunk nor
        /// its lowest third, so the top reads as a broken trunk with a few staggered stubs, never a T or a cross.
        /// </summary>
        static HashSet<int> BroadleafStubs(List<int> levels, int top, System.Func<int, int> next)
        {
            var keep = new HashSet<int>();
            var used = new List<int>();
            int want = 2 + next(2);
            var cand = new List<int>();
            for (int i = 0; i < levels.Count; i++)
                if (levels[i] <= 0.75 * top && levels[i] >= top / 3) cand.Add(i);
            while (cand.Count > 0 && keep.Count < want)
            {
                int pick = cand[next(cand.Count)];
                keep.Add(pick); used.Add(levels[pick]);
                cand.RemoveAll(i => { foreach (int u in used) if (System.Math.Abs(levels[i] - u) < 2) return true; return false; });
            }
            return keep;
        }

        /// <summary>
        /// Which limb stubs a conifer snag keeps (indices into the stub list, whose trunk levels are <paramref name="levels"/>):
        /// three to six, one a level, each at least two levels from another, none in the top fifth of the trunk, so a whorl's
        /// stubs never stand out side by side as a T or a cross.
        /// </summary>
        static HashSet<int> ConiferStubs(List<int> levels, int top, System.Func<int, int> next)
        {
            var keep = new HashSet<int>();
            var used = new List<int>();
            int want = 3 + next(4);
            var cand = new List<int>();
            for (int i = 0; i < levels.Count; i++)
                if (levels[i] <= 0.8 * top) cand.Add(i);
            while (cand.Count > 0 && keep.Count < want)
            {
                int pick = cand[next(cand.Count)];
                keep.Add(pick); used.Add(levels[pick]);
                cand.RemoveAll(i => { foreach (int u in used) if (System.Math.Abs(levels[i] - u) < 2) return true; return false; });
            }
            return keep;
        }

        static readonly int[] Dx = { 1, 0, -1, 0 }, Dz = { 0, 1, 0, -1 };

        /// <summary>Species whose leader nods over at the tip (NodLeader), opt-in (r1 batch 4: both hemlocks).</summary>
        public static readonly HashSet<string> NoddingLeaders = new(StringComparer.Ordinal) { "mountainhemlock", "westernhemlock" };

        /// <summary>Species whose old trees may end in a dead spike top (DeadSpike), opt-in (r1 batch 6: subalpine larch).</summary>
        public static readonly HashSet<string> DeadSpikeTops = new(StringComparer.Ordinal) { "subalpinelarch" };

        /// <summary>Species whose crown is built by hand after growth (BuildJoshuaTree), opt-in (graphics r3: the Joshua tree).</summary>
        public static readonly HashSet<string> BuiltCrowns = new(StringComparer.Ordinal) { "joshuatree" };

        /// <summary>The steps after a tree of a species grows (worldgen and /rwtree): a nodding leader, a dead spike top, a built crown.</summary>
        public static void AfterGrowth(string species, IBlockAccessor ba, BlockPos ground, System.Func<int, int> next)
        {
            if (species == null) return;
            if (NoddingLeaders.Contains(species)) NodLeader(ba, ground, next);
            else if (DeadSpikeTops.Contains(species)) DeadSpike(ba, ground, next);
            else if (BuiltCrowns.Contains(species)) BuildJoshuaTree(ba, ground);
        }

        /// <summary>True for a species with a step after growth (AfterGrowth).</summary>
        public static bool HasAfterGrowth(string species) => species != null
            && (NoddingLeaders.Contains(species) || DeadSpikeTops.Contains(species) || BuiltCrowns.Contains(species));

        /// <summary>
        /// A Joshua tree built block by block (graphics push r3, docs/reviews/graphics/broadleaf-r2.md): vanilla's TreeGen steps a
        /// 1-wide arm diagonally, so its logs meet only at the corners (floating stairs) and its leafy tails trail chains of
        /// rosettes. The species' generators grow only a log column, its height the tree's height budget (young 2-4 blocks under
        /// its own rosette, mature 5-8, old 9-11, from the roster's size range); this takes the column down and builds the tree on its spot,
        /// from a random seeded by the position (the same tree every time):
        /// <list type="bullet">
        /// <item>young (budget 4 or less): one unbranched stem with a rosette on top;</item>
        /// <item>mature: a trunk of 2-3, then 2-3 arms leaving the leader one above another, each toward its own compass point, 1 out,
        /// a diagonal step up and out, then 1-3 up; a third of the trees' leaders run on with their own rosette; every tip at its
        /// own height; a third of the longer arms fork again;</item>
        /// <item>old: a trunk of 4-5, then 3-4 arms leaving the leader one above another, each toward its own compass point, 1-2 out, a
        /// diagonal step, 1-2 up, most kinking again near the top (ahead or to one side), every prong at its own height, half the
        /// longer ones forking again; half the leaders run on.</item>
        /// </list>
        /// Every log meets the next face to face, and no arm log touches another arm's except at a fork. Every log stands upright
        /// (-ud), even on the out steps, so only bark shows from the side, never the cut rings. The log under each rosette is the
        /// dead-leaf skirt (realworldassets:joshuaskirt), and every log whose top or bottom is open is the bark-all-round block
        /// (realworldassets:joshuabark), so no cut rings show. Blocks go only into air, plants and leaves.
        /// </summary>
        public static void BuildJoshuaTree(IBlockAccessor ba, BlockPos ground)
        {
            var p = ground.UpCopy();
            var col = ba.GetBlock(p);
            if (!IsLog(col) || !col.Code.Path.StartsWith("log-grown-")) return;
            string dom = col.Code.Domain, wood = col.Code.Path.Substring("log-grown-".Length);
            wood = wood.Substring(0, wood.LastIndexOf('-'));
            Block ud = ba.GetBlock(new AssetLocation(dom, $"log-grown-{wood}-ud")), head = ba.GetBlock(new AssetLocation(dom, $"leaves-grown-{wood}"));
            if (ud == null || ud.Id == 0 || head == null || head.Id == 0) return;
            Block skirt = ba.GetBlock(new AssetLocation(dom, "joshuaskirt"));
            if (skirt == null || skirt.Id == 0) skirt = ud;
            Block bark = ba.GetBlock(new AssetLocation(dom, "joshuabark"));
            int x0 = p.X, y0 = p.Y, z0 = p.Z, h = 0;
            while (h < 40 && ba.GetBlock(p.Set(x0, y0 + h, z0)).Id == col.Id) h++;
            for (int i = 0; i < h; i++) ba.SetBlock(0, p.Set(x0, y0 + i, z0));
            var rnd = new System.Random((x0 * 73856093) ^ (y0 * 19349663) ^ (z0 * 83492791) ^ 0x105a);
            var mine = new HashSet<(int, int, int)>();

            void Put(int x, int y, int z, Block b)
            {
                var o = ba.GetBlock(p.Set(x, y, z));
                if (o.Id == 0 || o.Replaceable >= 6000 || IsLeaves(o)) { ba.SetBlock(b.BlockId, p); mine.Add((x, y, z)); }
            }
            bool Free(int x, int y, int z)
            {
                if (mine.Contains((x, y, z))) return false;
                var o = ba.GetBlock(p.Set(x, y, z));
                return o.Id == 0 || o.Replaceable >= 6000 || (IsLeaves(o) && o.Id != head.Id);
            }
            // free, and none of its faces touches this tree except the block it grows from: arms stay apart
            bool Clear(int x, int y, int z, int fx, int fy, int fz)
            {
                if (!Free(x, y, z)) return false;
                foreach (var (ax, ay, az) in new[] { (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1) })
                {
                    int nx = x + ax, ny = y + ay, nz = z + az;
                    if ((nx, ny, nz) != (fx, fy, fz) && mine.Contains((nx, ny, nz))) return false;
                }
                return true;
            }
            // free, and no face touches this tree (a block that meets its parent only at an edge: a diagonal step)
            bool Lone(int x, int y, int z) => Clear(x, y, z, int.MinValue, int.MinValue, int.MinValue);
            // a vertical run from (x, y, z) up n blocks, its last block the dead-leaf skirt, then the rosette on it
            void Rise(int x, int y, int z, int n)
            {
                for (int i = 0; i < n; i++) Put(x, y + i, z, i == n - 1 ? skirt : ud);
                Put(x, y + n, z, head);
            }
            // n blocks out from (x, y, z) along (dx, dz), each clear of the rest of the tree; returns how many went in
            int Reach(int x, int y, int z, int dx, int dz, int n)
            {
                for (int i = 1; i <= n; i++)
                {
                    int px = x + dx * (i - 1), pz = z + dz * (i - 1);
                    if (!Clear(x + dx * i, y, z + dz * i, px, y, pz)) return i - 1;
                    Put(x + dx * i, y, z + dz * i, ud);
                }
                return n;
            }
            // a column up from the log at (x, y, z), each block clear; returns how many went in
            int Climb(int x, int y, int z, int n)
            {
                for (int i = 1; i <= n; i++)
                {
                    if (!Clear(x, y + i, z, x, y + i - 1, z) || !Free(x, y + i + 1, z)) return i - 1;
                    Put(x, y + i, z, ud);
                }
                return n;
            }
            // ends an arm whose last log is at (x, y, z): that log becomes the skirt, the rosette on it
            void Tip(int x, int y, int z)
            {
                if (mine.Contains((x, y, z))) ba.SetBlock(skirt.BlockId, p.Set(x, y, z));
                Put(x, y + 1, z, head);
            }

            if (h <= 4)
            {
                Rise(x0, y0, z0, Math.Max(1, h));
                return;
            }
            bool old = h >= 9;
            int trunk = old ? 4 + rnd.Next(2) : 2 + rnd.Next(2);
            int arms = old ? 3 + rnd.Next(2) : 2 + rnd.Next(2);
            if (!old)
            {
                Mature();
                BarkEnds();
                return;
            }
            // an old tree (graphics r3i, coordinator: not a saguaro): crooked, repeated branching. The 3-4 arms leave the leader one
            // above another (forks at 3-4 heights), each toward its own compass point; each goes 1-2 out and steps diagonally up and
            // out, climbs 1-2, and most then kink again near the top (out once more, ahead or to one side, a diagonal step, then
            // up), so the prongs lean apart; every prong ends at its own height. Half the leaders run on with their own rosette.
            int ofork = y0 + trunk, otop = y0 + h;
            bool oLeader = rnd.Next(2) == 0;
            var oforks = new int[arms];
            for (int k = 0, y = ofork; k < arms; k++) { oforks[k] = y; y += 1 + (rnd.Next(3) == 0 ? 1 : 0); }
            int oTopFork = oforks[arms - 1];
            int oLeaderTop = oTopFork + (oLeader ? 1 + rnd.Next(2) : 0);
            for (int y = y0; y <= oLeaderTop; y++) Put(x0, y, z0, ud);
            var oheights = new HashSet<int>();
            if (oLeader) { Tip(x0, oLeaderTop, z0); oheights.Add(oLeaderTop); }
            int[] odx = { 1, 0, -1, 0 }, odz = { 0, 1, 0, -1 };
            int ostart = rnd.Next(4), oturn = rnd.Next(2) == 0 ? 1 : 3;
            var tips = new List<(int x, int y, int z, int dx, int dz)>();
            for (int k = 0; k < arms; k++)
            {
                int d = (ostart + k * oturn) % 4, dx = odx[d], dz = odz[d];
                int y = oforks[k];
                int got = Reach(x0, y, z0, dx, dz, 1 + rnd.Next(2));  // 1-2 out
                if (got == 0) continue;
                int x = x0 + dx * got, z = z0 + dz * got, cy = y;
                if (Lone(x + dx, y + 1, z + dz)) { Put(x + dx, y + 1, z + dz, ud); x += dx; z += dz; cy = y + 1; }  // diagonal up and out
                else if (y + 1 <= oLeaderTop && got == 1) { Tip(x, y, z); continue; }
                int c1 = Climb(x, cy, z, 1 + rnd.Next(2));
                cy += c1;
                if (c1 >= 1 && rnd.Next(4) != 0)
                {
                    // a second kink near the top: out once more, ahead or turned a quarter to one side, then a diagonal step
                    int d2 = rnd.Next(3) == 0 ? d : (d + (rnd.Next(2) == 0 ? 1 : 3)) % 4;
                    int ex = odx[d2], ez = odz[d2];
                    if (Reach(x, cy, z, ex, ez, 1) == 1)
                    {
                        x += ex; z += ez;
                        if (rnd.Next(2) == 0 && Lone(x + ex, cy + 1, z + ez)) { Put(x + ex, cy + 1, z + ez, ud); x += ex; z += ez; cy++; }
                    }
                }
                int up = Math.Clamp(1 + rnd.Next(2), 1, Math.Max(1, otop - cy));
                for (int tries = 0; tries < 4 && oheights.Contains(cy + up); tries++) up = up < 3 ? up + 1 : 1;
                int c2 = Climb(x, cy, z, up);
                Tip(x, cy + c2, z);
                oheights.Add(cy + c2);
                if (c2 >= 2 && rnd.Next(2) == 0) tips.Add((x, cy + 1, z, dx, dz));
            }
            // second forks, once every arm stands: from a rising arm's log, 2 out to one side (1 would climb face to face beside
            // the arm, a two-wide post), then 1-2 up and a rosette
            void SecondForks(List<(int x, int y, int z, int dx, int dz)> src)
            {
                foreach (var (x, y, z, dx, dz) in src)
                {
                    int s = rnd.Next(2) == 0 ? 1 : -1;
                    int bx = dx == 0 ? s : 0, bz = dz == 0 ? s : 0;
                    if (Reach(x, y, z, bx, bz, 2) != 2) continue;
                    int c = Climb(x + 2 * bx, y, z + 2 * bz, 1 + rnd.Next(2));
                    Tip(x + 2 * bx, y + c, z + 2 * bz);
                }
            }
            SecondForks(tips);
            BarkEnds();

            // an upright log's top and bottom are cut rings: every log whose top or bottom is open (an arm's out step, a diagonal
            // step, a leader that ends bare) becomes the bark-all-round block, so the arms read as one corky column (r3h)
            void BarkEnds()
            {
                if (bark == null || bark.Id == 0) return;
                var open = new List<(int, int, int)>();
                foreach (var (x, y, z) in mine)
                {
                    if (x == x0 && y == y0 && z == z0) continue;   // the foot stands on the ground
                    if (ba.GetBlock(p.Set(x, y, z)).Id != ud.Id) continue;
                    if (!mine.Contains((x, y - 1, z)) || !mine.Contains((x, y + 1, z))) open.Add((x, y, z));
                }
                foreach (var (x, y, z) in open) ba.SetBlock(bark.BlockId, p.Set(x, y, z));
            }

            // a mature tree (graphics r3g, coordinator): no shared bar and no rosette on the trunk's axis unless the trunk runs on
            // as a leader. The 2-3 arms leave the leader one above another, each toward its own compass point (a quarter turn
            // apart), go 1 out and then up 1-3; where the leader still stands beside that column, the arm steps diagonally up
            // and out first, so no arm climbs face to face with the leader. Every tip, the leader's included, ends at its own height.
            void Mature()
            {
                int mfork = y0 + trunk, mtop = y0 + h;
                bool leaderOn = rnd.Next(3) == 0;                  // a third of the trees' trunks run on as a leader with its own rosette
                int topFork = mfork + arms - 1;
                int leaderTop = topFork + (leaderOn ? 1 + rnd.Next(2) : 0);
                for (int y = y0; y <= leaderTop; y++) Put(x0, y, z0, ud);
                var mheights = new HashSet<int>();
                if (leaderOn) { Tip(x0, leaderTop, z0); mheights.Add(leaderTop); }
                int[] mdx = { 1, 0, -1, 0 }, mdz = { 0, 1, 0, -1 };
                int mstart = rnd.Next(4), mturn = rnd.Next(2) == 0 ? 1 : 3;
                var forks = new List<(int x, int y, int z, int dx, int dz)>();
                for (int k = 0; k < arms; k++)
                {
                    int d = (mstart + k * mturn) % 4, dx = mdx[d], dz = mdz[d];
                    int y = mfork + k;
                    if (Reach(x0, y, z0, dx, dz, 1) != 1) continue;
                    int x = x0 + dx, z = z0 + dz, cy = y;
                    {
                        // every arm steps diagonally up and out after its out step (meets it at an edge), so it stands 2 out,
                        // clear of the leader and of the arms below it, with sky between (r3h: 1 out hid the arms behind the leader)
                        if (!Lone(x + dx, y + 1, z + dz)) { Tip(x, y, z); continue; }
                        Put(x + dx, y + 1, z + dz, ud);
                        x += dx; z += dz; cy = y + 1;
                    }
                    int up = Math.Clamp(1 + rnd.Next(3), 1, Math.Max(1, mtop - cy));
                    for (int tries = 0; tries < 4 && mheights.Contains(cy + up); tries++)
                        up = up < 3 ? up + 1 : 1;                      // tips at their own mheights
                    int c = Climb(x, cy, z, up);
                    Tip(x, cy + c, z);
                    mheights.Add(cy + c);
                    if (c >= 2 && rnd.Next(3) == 0) forks.Add((x, cy + c - 1, z, dx, dz));
                }
                SecondForks(forks);
            }
        }

        /// <summary>
        /// An old subalpine larch's dead spike top (graphics push r1 batch 6, docs/reviews/graphics/conifers-fir-r1.md): on trees
        /// 15 blocks tall or more, six in ten, the leader's last two or three blocks become weathered bare wood (vanilla's aged
        /// debarked log) and lose the leaves beside them, a grey spike standing out of the crown. Vanilla's TreeGen cannot end a
        /// trunk in bare wood above its foliage (a dieAt high enough to leave the leader as logs starves the limbs of leaves too).
        /// </summary>
        public static void DeadSpike(IBlockAccessor ba, BlockPos ground, System.Func<int, int> next)
        {
            var p = ground.UpCopy();
            if (!IsLog(ba.GetBlock(p))) return;
            int x = p.X, y = p.Y, z = p.Z;
            var path = new List<(int x, int y, int z)> { (x, y, z) };
            for (int guard = 0; guard < 200; guard++)
            {
                if (Wood(ba.GetBlock(p.Set(x, y + 1, z)))) { y++; path.Add((x, y, z)); continue; }
                bool moved = false;
                for (int dx = -1; dx <= 1 && !moved; dx++)
                    for (int dz = -1; dz <= 1 && !moved; dz++)
                        if ((dx != 0 || dz != 0) && Wood(ba.GetBlock(p.Set(x + dx, y + 1, z + dz)))) { x += dx; z += dz; y++; moved = true; }
                if (!moved) break;
                path.Add((x, y, z));
            }
            if (y - ground.Y < 15 || next(10) >= 6) return;
            var spike = ba.GetBlock(new AssetLocation("game", "debarkedlog-aged-ud"));
            if (spike == null || spike.Id == 0) return;
            int n = 2 + next(2);
            for (int i = 0; i < n && i < path.Count; i++)
            {
                var (cx, cy, cz) = path[path.Count - 1 - i];
                ba.SetBlock(spike.BlockId, p.Set(cx, cy, cz));
                if (i == n - 1) break;  // the lowest spike block keeps the foliage round it
                for (int d = 0; d < 4; d++)
                    if (IsLeaves(ba.GetBlock(p.Set(cx + Dx[d], cy, cz + Dz[d])))) ba.SetBlock(0, p);
            }
        }

        /// <summary>
        /// A hemlock's drooping leader (graphics push r1 batch 4, docs/reviews/graphics/conifers-fir-r1.md): vanilla's TreeGen can
        /// only bend a whole trunk (its quadratic angle evolve curves the upper third into a swan neck), so after the tree grows
        /// this finds the very top of its leader (up the log column, then up the leaves above it, following a lean of a block)
        /// and bends only the top: the last two blocks go, and the leader turns over to the side (one block on trees under 20 m,
        /// else one or two), its tip hanging a block down. Leaves only go into air. <paramref name="next"/>(n) is a random int in 0..n-1.
        /// </summary>
        public static void NodLeader(IBlockAccessor ba, BlockPos ground, System.Func<int, int> next)
        {
            var p = ground.UpCopy();
            if (!IsLog(ba.GetBlock(p))) return;
            int x = p.X, y = p.Y, z = p.Z;
            for (int guard = 0; guard < 200; guard++)
            {
                if (Wood(ba.GetBlock(p.Set(x, y + 1, z)))) { y++; continue; }
                bool moved = false;
                for (int dx = -1; dx <= 1 && !moved; dx++)
                    for (int dz = -1; dz <= 1 && !moved; dz++)
                        if ((dx != 0 || dz != 0) && Wood(ba.GetBlock(p.Set(x + dx, y + 1, z + dz)))) { x += dx; z += dz; y++; moved = true; }
                if (!moved) break;
            }
            if (y - ground.Y < 6) return;
            Block tip = ba.GetBlock(p.Set(x, y, z)), below = ba.GetBlock(p.Set(x, y - 1, z));
            if (!IsLeaves(tip) || !IsLeaves(below)) return;  // the top two must be the leader's leaves, not its logs
            int d = next(4), reach = y - ground.Y >= 20 ? 1 + next(2) : 1;  // one block on a narrow young crown, else one or two
            ba.SetBlock(0, p.Set(x, y, z));
            ba.SetBlock(0, p.Set(x, y - 1, z));
            // up to y - 2 the leader stays; at y - 1 it turns over to the side, and the tip hangs down to y - 2
            for (int i = 1; i <= reach; i++) PutLeaf(ba, p, tip, x + Dx[d] * i, y - 1, z + Dz[d] * i);
            PutLeaf(ba, p, tip, x + Dx[d] * reach, y - 2, z + Dz[d] * reach);
        }

        static void PutLeaf(IBlockAccessor ba, BlockPos p, Block leaf, int x, int y, int z)
        {
            var b = ba.GetBlock(p.Set(x, y, z));
            if (b.Id == 0 || b.Replaceable >= 6000) ba.SetBlock(leaf.BlockId, p);
        }

        static bool IsLeaves(Block b) => b != null && b.Id != 0 && b.Code != null && b.Code.Path.StartsWith("leaves");
        static bool Wood(Block b) => IsLog(b) || IsLeaves(b);


        /// <summary>The same log laid the other way (ns or we), or null if there is no such block.</summary>
        static Block Turned(IBlockAccessor ba, Block log, string axis)
        {
            string path = log.Code.Path;
            if (path.EndsWith("-" + axis)) return log;
            var b = ba.GetBlock(new AssetLocation(log.Code.Domain, path.Substring(0, path.Length - 2) + axis));
            return b == null || b.Id == 0 ? null : b;
        }

        static bool IsLog(Block b) => b != null && b.Id != 0 && b.Code != null
            && (b.Code.Path.StartsWith("log-") || b.Code.Path.StartsWith("debarkedlog-") || b.Code.Path.StartsWith("logresin-"));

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
