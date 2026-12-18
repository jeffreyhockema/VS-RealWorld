using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Threading;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// /rwprog [radius=256] [depth=100]: the progression checklist survey (docs/reviews/progression-checklist.md). Counts what a
    /// fresh player can pick up or dig for around them and how far the nearest is, by block code only, so it gives the same
    /// numbers in a vanilla world (the baseline) and a Real World world. It places nothing and changes no block. Surface
    /// things (stones, flint, sticks, reeds, wild crops, berry bushes, mushrooms, clay, peat, sand, gravel, fresh water, trees,
    /// resin logs, wild hives, loose ore hints) are looked for from the ground down 3 blocks up to the tree tops; ores,
    /// limestone and saltpeter from the ground down to the depth. Output lines "PQ ..." are machine-readable (the rig's
    /// server log has them). /rwprogen [chunkRadius] loads (generates) the chunk columns around the caller so traders and
    /// translocators within a few km can be counted; it also reports them when it is done.
    /// The command is a ModSystem of its own so it exists in vanilla worlds too (Real World's Harmony patches stay off there).
    /// </summary>
    public class ProgressionQaSystem : ModSystem
    {
        public override bool ShouldLoad(EnumAppSide forSide) => forSide == EnumAppSide.Server;

        const double MaxReads = 60e6;

        public override void StartServerSide(ICoreServerAPI api)
        {
            var p = api.ChatCommands.Parsers;
            api.ChatCommands.Create("rwprog")
                .WithDescription("QA/developer command (kept in every world for vanilla baselines). Real World: progression survey around you (stones, flint, clay, ores ... counts per km2 and nearest distance); works in vanilla worlds; changes nothing")
                .RequiresPrivilege(Privilege.controlserver)
                .WithArgs(p.OptionalInt("radius", 256), p.OptionalInt("depth", 100))
                .HandleWith(args =>
                {
                    var pos = args.Caller.Pos;
                    if (pos == null) return TextCommandResult.Error("No position.");
                    int radius = Math.Clamp((int)args[0], 32, 700), depth = Math.Clamp((int)args[1], 10, 300);
                    // it reads every block of every column on the server thread: about 60 million reads is some seconds, past that minutes
                    double reads = Math.PI * radius * radius * (depth + 40);
                    if (reads > MaxReads)
                        return TextCommandResult.Error($"/rwprog radius {radius} with depth {depth} would read about {reads / 1e6:0} million blocks and stall the server; keep radius squared times (depth + 40) under {MaxReads / 1e6 / Math.PI:0} million (radius 256 with depth 100 is the default; radius 400 allows depth {(int)(MaxReads / (Math.PI * 400 * 400)) - 40}).");
                    string text = ProgressionQa.Survey(api, (int)pos.X, (int)pos.Y, (int)pos.Z, radius, depth);
                    foreach (var line in text.Split('\n')) api.Logger.Notification("[rwprog] " + line);
                    return TextCommandResult.Success(text.Length > 3500 ? text.Substring(0, 3500) + "..." : text);
                });
            api.ChatCommands.Create("rwprogen")
                .WithDescription("QA/developer command (kept in every world for vanilla baselines). Real World: generate the chunk columns within a radius (chunks, up to 70) of you, then count trader camps and translocators in 2 km (for /rwprog); also works in vanilla worlds")
                .RequiresPrivilege(Privilege.controlserver)
                .WithArgs(p.OptionalInt("chunkRadius", 20), p.OptionalInt("structBlocks", 2000))
                .HandleWith(args =>
                {
                    var pos = args.Caller.Pos;
                    if (pos == null) return TextCommandResult.Error("No position.");
                    ProgressionQa.Generate(api, (int)pos.X, (int)pos.Z, Math.Clamp((int)args[0], 1, 70), Math.Clamp((int)args[1], 100, 4000));
                    return TextCommandResult.Success("Generating; the structure report follows in the log ([rwprog] structures).");
                });
        }
    }

    static class ProgressionQa
    {
        static readonly string[] Grades = { "poor", "medium", "rich", "bountiful" };

        class Cat
        {
            public long Blocks, Cols;
            public double Near = double.MaxValue;
            public int MinDepth = int.MaxValue;
            public long B30, B60, B100;
        }

        /// <summary>block id to (category key or null, kind) cache.</summary>
        sealed class Classifier
        {
            readonly ICoreServerAPI api;
            readonly string[] key;
            readonly byte[] kind; // 0 = unknown/none, 1 = surface thing, 2 = underground thing, 3 = log (wood type), 4 = water
            readonly bool[] done;
            public Classifier(ICoreServerAPI api)
            {
                this.api = api;
                int n = api.World.Blocks.Count;
                key = new string[n]; kind = new byte[n]; done = new bool[n];
            }
            public byte Get(int id, out string k)
            {
                if (id <= 0 || id >= done.Length) { k = null; return 0; }
                if (!done[id]) { Compute(id); done[id] = true; }
                k = key[id];
                return kind[id];
            }
            void Compute(int id)
            {
                var b = api.World.Blocks[id];
                string path = b?.Code?.Path;
                if (path == null) return;
                var parts = path.Split('-');
                string p0 = parts[0];
                string k = null; byte kd = 0;
                switch (p0)
                {
                    case "loosestones": k = "stone"; kd = 1; break;
                    case "looseboulders": k = "boulder"; kd = 1; break;
                    case "looseflints": k = "flint"; kd = 1; break;
                    case "loosestick": k = "stick"; kd = 1; break;
                    case "tallplant" when parts.Length > 1:
                        k = parts[1] switch { "coopersreed" => "cattail", "tule" => "tule", "papyrus" => "papyrus", "brownsedge" => "sedge", _ => "tallplant-" + parts[1] };
                        kd = 1; break;
                    case "crop": k = parts.Length > 1 && parts[1] == "flax" ? "flax" : "crop"; kd = 1; break;
                    case "fruitingbush": k = "berrybush"; kd = 1; break;
                    case "mushroom": k = "mushroom"; kd = 1; break;
                    case "rawclay" when parts.Length > 1: k = "clay-" + parts[1]; kd = 1; break;
                    case "peat": k = "peat"; kd = 1; break;
                    case "sand": k = "sand"; kd = 1; break;
                    case "gravel": k = "gravel"; kd = 1; break;
                    case "wildbeehive": k = "beehive"; kd = 1; break;
                    case "wildvine": k = "wildvine"; kd = 1; break;
                    case "looseores" when parts.Length >= 2: k = "hint:" + parts[1]; kd = 1; break;
                    case "logresin": k = "resinlog"; kd = 1; break;
                    case "log" when parts.Length >= 3 && parts[1] == "resin": k = "resinlog"; kd = 1; break;
                    case "log" when parts.Length >= 3 && parts[1] == "grown": k = "wood:" + parts[2]; kd = 3; break;
                    case "saltpeter": k = "ore:saltpeter"; kd = 2; break;
                    case "rock" when parts.Length == 2 && (parts[1] == "limestone" || parts[1] == "chalk"): k = "rock:" + parts[1]; kd = 2; break;
                    case "ore" when parts.Length >= 3:
                        {
                            bool graded = Array.IndexOf(Grades, parts[1]) >= 0;
                            k = "ore:" + string.Join("-", parts, graded ? 2 : 1, parts.Length - (graded ? 3 : 2));
                            kd = 2;
                            break;
                        }
                }
                if (k == null && p0 == "loosestones") { }
                key[id] = k; kind[id] = kd;
            }
        }

        public static string Survey(ICoreServerAPI api, int px, int py, int pz, int radius, int depthMax)
        {
            var ba = api.World.BlockAccessor;
            var tmp = new BlockPos(0);
            var cl = new Classifier(api);
            var cats = new Dictionary<string, Cat>();
            Cat C(string k) { if (!cats.TryGetValue(k, out var c)) cats[k] = c = new Cat(); return c; }
            int ccx0 = (px - radius) >> 5, ccx1 = (px + radius) >> 5, ccz0 = (pz - radius) >> 5, ccz1 = (pz + radius) >> 5;
            long columns = 0; int chunksLoaded = 0, chunksWanted = 0;
            long sumS = 0; int minS = int.MaxValue, maxS = 0;
            var seenCols = new HashSet<string>();
            long r2 = (long)radius * radius;
            int mapY = api.WorldManager.MapSizeY;
            for (int cx = ccx0; cx <= ccx1; cx++)
                for (int cz = ccz0; cz <= ccz1; cz++)
                {
                    double ddx = cx * 32 + 16 - px, ddz = cz * 32 + 16 - pz;
                    if (ddx * ddx + ddz * ddz > (radius + 23.0) * (radius + 23.0)) continue;
                    chunksWanted++;
                    var mc = api.WorldManager.GetMapChunk(cx, cz);
                    var h = mc?.WorldGenTerrainHeightMap;
                    if (h == null || ba.GetChunk(cx, 0, cz) == null) continue;
                    chunksLoaded++;
                    var rain = mc.RainHeightMap;
                    for (int lz = 0; lz < 32; lz++)
                        for (int lx = 0; lx < 32; lx++)
                        {
                            int x = cx * 32 + lx, z = cz * 32 + lz;
                            long dx = x - px, dz = z - pz;
                            if (dx * dx + dz * dz > r2) continue;
                            int s = h[lz * 32 + lx];
                            if (s <= 1) continue;
                            columns++;
                            sumS += s; minS = Math.Min(minS, s); maxS = Math.Max(maxS, s);
                            double dist = Math.Sqrt(dx * dx + dz * dz);
                            int top = rain != null ? Math.Max(s, rain[lz * 32 + lx]) + 1 : s + 40;
                            top = Math.Min(top + 2, mapY - 1);
                            seenCols.Clear();
                            bool waterSeen = false;
                            for (int y = top; y >= Math.Max(1, s - depthMax); y--)
                            {
                                if (y >= s - 3 && !waterSeen)
                                {
                                    // water lives in the fluid layer (and also under a plant that fills the block)
                                    var fl = ba.GetBlock(tmp.Set(x, y, z), BlockLayersAccess.Fluid);
                                    if (fl != null && fl.Id != 0)
                                    {
                                        string lc = fl.LiquidCode ?? fl.Code?.Path ?? "?";
                                        waterSeen = true;
                                        var wc = C(lc == "water" ? "freshwater" : "liquid:" + lc);
                                        wc.Blocks++; wc.Cols++;
                                        if (dist < wc.Near) wc.Near = dist;
                                    }
                                }
                                int id = ba.GetBlockId(tmp.Set(x, y, z));
                                if (id == 0) continue;
                                byte kd = cl.Get(id, out string k);
                                if (kd == 0) continue;
                                int depth = s - y; // negative above the ground
                                if (kd == 2)
                                {
                                    if (depth < 0) { if (k != "ore:saltpeter") continue; }
                                }
                                else if (y < s - 3) continue; // surface things: from 3 under the ground upward
                                var c = C(k);
                                c.Blocks++;
                                if (dist < c.Near) c.Near = dist;
                                if (kd == 2)
                                {
                                    if (depth < c.MinDepth) c.MinDepth = depth;
                                    if (depth <= 30) c.B30++;
                                    if (depth <= 60) c.B60++;
                                    c.B100++;
                                }
                                if (seenCols.Add(k)) c.Cols++;
                                if (k == "berrybush")
                                {
                                    // bushes that can bear fruit: all but vanilla's barren health state (most of Real World's wild bushes, WildBushes.cs)
                                    var bush = ba.GetBlockEntity(tmp)?.GetBehavior<Vintagestory.GameContent.BEBehaviorFruitingBush>();
                                    if (bush == null || bush.GetHealthState() != Vintagestory.GameContent.EnumFruitingBushHealthState.Barren)
                                    {
                                        var cb = C("berrybush-bearing");
                                        cb.Blocks++; cb.Cols++;
                                        if (dist < cb.Near) cb.Near = dist;
                                    }
                                    else if (bush.BState.Growthstate >= Vintagestory.GameContent.EnumFruitingBushGrowthState.Flowering && bush.BState.Growthstate <= Vintagestory.GameContent.EnumFruitingBushGrowthState.Ripe)
                                    {
                                        var cb = C("berrybush-barren-in-fruit");   // none, a few seconds after loading (WildBushes.LeafOnly)
                                        cb.Blocks++; cb.Cols++;
                                        if (dist < cb.Near) cb.Near = dist;
                                    }
                                }
                            }
                        }
                }
            if (columns == 0) return "PQ none: no loaded chunks here.";
            double km2 = columns / 1e6;
            var sb = new StringBuilder();
            var inv = CultureInfo.InvariantCulture;
            sb.Append(string.Format(inv, "PQ header at {0},{1},{2}: radius {3} depth {4}: {5} columns ({6:0.000} km2), chunks {7} of {8} loaded, ground y {9}..{10} (mean {11}), map height {12}\n",
                px, py, pz, radius, depthMax, columns, km2, chunksLoaded, chunksWanted, minS, maxS, sumS / columns, mapY));
            foreach (var kv in cats.OrderBy(k => k.Key, StringComparer.Ordinal))
            {
                var c = kv.Value;
                sb.Append(string.Format(inv, "PQ {0} blocks={1} cols={2} perkm2={3:0.#} colsperkm2={4:0.#} nearest={5:0}", kv.Key, c.Blocks, c.Cols, c.Blocks / km2, c.Cols / km2, c.Near));
                if (c.MinDepth != int.MaxValue) sb.Append(string.Format(inv, " mindepth={0} b30={1} b60={2} b100={3}", c.MinDepth, c.B30, c.B60, c.B100));
                sb.Append('\n');
            }
            var woods = cats.Keys.Where(k => k.StartsWith("wood:")).Select(k => k.Substring(5)).OrderBy(k => k).ToList();
            sb.Append("PQ woodtypes=" + woods.Count + " " + string.Join(",", woods) + "\n");
            sb.Append(Structures(api, px, pz, 2000));
            return sb.ToString().TrimEnd('\n');
        }

        /// <summary>Trader camps and translocators in the loaded map regions within a radius, with how much of the area is generated.</summary>
        static string Structures(ICoreServerAPI api, int px, int pz, int radius)
        {
            var inv = CultureInfo.InvariantCulture;
            var traders = new List<double>(); var trans = new List<double>(); var codes = new HashSet<string>();
            int rs = api.WorldManager.RegionSize;
            if (rs <= 0) rs = 512;
            int rx0 = Math.Max(0, (px - radius) / rs), rx1 = (px + radius) / rs, rz0 = Math.Max(0, (pz - radius) / rs), rz1 = (pz + radius) / rs;
            for (int rx = rx0; rx <= rx1; rx++)
                for (int rz = rz0; rz <= rz1; rz++)
                {
                    var region = api.World.BlockAccessor.GetMapRegion(rx, rz);
                    if (region?.GeneratedStructures == null) continue;
                    foreach (var g in region.GeneratedStructures)
                    {
                        double dx = g.Location.Center.X - px, dz = g.Location.Center.Z - pz, d = Math.Sqrt(dx * dx + dz * dz);
                        if (d > radius) continue;
                        string code = g.Code ?? "";
                        if (g.Group == "trader" || code.Contains("trader", StringComparison.OrdinalIgnoreCase)) traders.Add(d);
                        // vanilla's translocator structure is "gates" (survival/worldgen/structures.json, schematics translocator/gates-*)
                        else if (code.StartsWith("gates", StringComparison.OrdinalIgnoreCase) || code.Contains("translocator", StringComparison.OrdinalIgnoreCase)) trans.Add(d);
                    }
                }
            long n = 0;
            for (int cx = (px - radius) >> 5; cx <= (px + radius) >> 5; cx++)
                for (int cz = (pz - radius) >> 5; cz <= (pz + radius) >> 5; cz++)
                {
                    double ddx = cx * 32 + 16 - px, ddz = cz * 32 + 16 - pz;
                    if (ddx * ddx + ddz * ddz <= (double)radius * radius && api.WorldManager.GetMapChunk(cx, cz) != null) n++;
                }
            double km2 = n * 1024 / 1e6;
            traders.Sort(); trans.Sort();
            string Line(string name, List<double> l) => string.Format(inv, "PQ struct:{0} count={1} within={2} generated_km2={3:0.00} perkm2={4:0.00} nearest={5}\n",
                name, l.Count, radius, km2, km2 > 0 ? l.Count / km2 : 0, l.Count > 0 ? l[0].ToString("0", inv) : "none");
            return Line("trader", traders) + Line("translocator", trans);
        }

        public static void Generate(ICoreServerAPI api, int px, int pz, int chunkRadius, int structRadius)
        {
            int ccx = px >> 5, ccz = pz >> 5;
            var cols = new List<(int, int)>();
            for (int cx = ccx - chunkRadius; cx <= ccx + chunkRadius; cx++)
                for (int cz = ccz - chunkRadius; cz <= ccz + chunkRadius; cz++)
                {
                    if (cx < 0 || cz < 0 || cx >= api.WorldManager.MapSizeX / 32 || cz >= api.WorldManager.MapSizeZ / 32) continue;
                    double dx = cx - ccx, dz = cz - ccz;
                    if (dx * dx + dz * dz <= (double)chunkRadius * chunkRadius) cols.Add((cx, cz));
                }
            // the server's request queue overflows (and stops the server) if every column is asked for at once: keep a few hundred in flight
            int total = cols.Count, done = 0, next = 0, finished = 0;
            var t0 = DateTime.UtcNow;
            long listener = 0;
            // (per run: progress lines start again from zero, and a column whose load never finishes ends the run after 10 minutes without progress)
            int lastLogged = 0, lastDone = -1;
            var lastProgress = DateTime.UtcNow;
            listener = api.Event.RegisterGameTickListener(_ =>
            {
                while (next < total && next - Volatile.Read(ref done) < 150)
                {
                    var (cx, cz) = cols[next++];
                    api.WorldManager.LoadChunkColumnPriority(cx, cz, new ChunkLoadOptions
                    {
                        KeepLoaded = true,
                        OnLoaded = () => Interlocked.Increment(ref done),
                    });
                }
                int d = Volatile.Read(ref done);
                if (d != lastDone) { lastDone = d; lastProgress = DateTime.UtcNow; }
                else if ((DateTime.UtcNow - lastProgress).TotalMinutes >= 10 && Interlocked.Exchange(ref finished, 1) == 0)
                {
                    api.Event.UnregisterGameTickListener(listener);
                    api.Logger.Warning("[rwprog] generate stopped: no column finished for 10 minutes ({0}/{1} done)", d, total);
                    return;
                }
                if (d >= total && Interlocked.Exchange(ref finished, 1) == 0)
                {
                    api.Event.UnregisterGameTickListener(listener);
                    api.Logger.Notification("[rwprog] generated {0} columns in {1:0} s", total, (DateTime.UtcNow - t0).TotalSeconds);
                    foreach (var line in Structures(api, px, pz, structRadius).TrimEnd((char)10).Split((char)10)) api.Logger.Notification("[rwprog] " + line.Replace("PQ ", "PQ structures "));
                }
                else if (d - lastLogged >= 1000) { lastLogged = d; api.Logger.Notification("[rwprog] generate {0}/{1} columns, {2:0} s", d, total, (DateTime.UtcNow - t0).TotalSeconds); }
            }, 50);
        }
    }
}
