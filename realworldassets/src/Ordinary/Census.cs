using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Ordinary
{
    using Birds_ = RealWorldAssets.Birds;

    /// <summary>
    /// /rw census [chunks] [x] [z]: a test of what lives on an ordinary world's land. Generates and loads the square of chunk columns around
    /// a spot (from the map's middle, as the coordinates in game read), then counts the standing trees (trunks at the ground) by wood, the plants and
    /// the loaded animals by kind, ours and vanilla's, and reports the climate and the land's heights. Works from the server console.
    /// </summary>
    static class Census
    {
        public static void Register(ICoreServerAPI api, IChatCommand rw)
        {
            var p = api.ChatCommands.Parsers;
            rw.BeginSubCommand("census")
                .WithDescription("Test: generates the land around a spot and counts its trees, plants and animals: /rw census [radius in chunks] [x] [z]")
                .RequiresPrivilege(Privilege.controlserver)
                .WithArgs(p.OptionalInt("radius", 6), p.OptionalInt("x", 0), p.OptionalInt("z", 0))
                .HandleWith(args =>
                {
                    int r = Math.Clamp((int)args[0], 0, 40);
                    int x = (int)args[1] + api.WorldManager.MapSizeX / 2, z = (int)args[2] + api.WorldManager.MapSizeZ / 2;
                    Run(api, r, x, z);
                    return TextCommandResult.Success($"census of {2 * r + 1} x {2 * r + 1} chunk columns at {x} {z} begun; the result goes to the server log as [census]");
                })
            .EndSubCommand();
        }

        static void Run(ICoreServerAPI api, int r, int x, int z)
        {
            const int cs = GlobalConstants.ChunkSize;
            int cx = x / cs, cz = z / cs, left = (2 * r + 1) * (2 * r + 1);
            var t0 = System.Diagnostics.Stopwatch.StartNew();
            for (int dx = -r; dx <= r; dx++)
                for (int dz = -r; dz <= r; dz++)
                    api.WorldManager.LoadChunkColumnPriority(cx + dx, cz + dz, new ChunkLoadOptions
                    {
                        KeepLoaded = true,
                        OnLoaded = () => { if (Interlocked.Decrement(ref left) == 0) api.Event.RegisterCallback(_ => Count(api, r, cx, cz, t0.Elapsed.TotalSeconds), 3000); }
                    });
        }

        static void Count(ICoreServerAPI api, int r, int cx, int cz, double seconds)
        {
            const int cs = GlobalConstants.ChunkSize;
            var ba = api.World.BlockAccessor;
            var trees = new Dictionary<string, int>(); var plants = new Dictionary<string, int>(); var tops = new Dictionary<string, int>();
            int lo = int.MaxValue, hi = 0, water = 0, n = 0;
            var seaFloors = new List<int>();   // the seabed of the columns under salt water
            int lowNear = 0, lowFar = 0, whaleOk = 0;   // low dry land (up to 8 blocks over the sea) with and without salt water near; sea columns where a whale may spawn
            var p = new BlockPos(0); var q = new BlockPos(0);
            for (int x = (cx - r) * cs; x < (cx + r + 1) * cs; x++)
                for (int z = (cz - r) * cs; z < (cz + r + 1) * cs; z++)
                {
                    p.Set(x, 0, z);
                    int y = ba.GetTerrainMapheightAt(p);
                    if (y <= 0) continue;
                    n++; lo = Math.Min(lo, y); hi = Math.Max(hi, y);
                    var fluid = ba.GetBlock(p.Set(x, y + 1, z), BlockLayersAccess.Fluid);
                    if (fluid.IsLiquid()) { water++; if (fluid.Code?.Path.StartsWith("saltwater") == true) { seaFloors.Add(y); if (OrdinaryFauna.SeaOk(ba, new Vec3d(x + 0.5, y + 1, z + 0.5), true)) whaleOk++; } }
                    else if (y > api.World.SeaLevel && y <= api.World.SeaLevel + 8) { if (OrdinaryFauna.SeaOk(ba, new Vec3d(x + 0.5, y + 1, z + 0.5), false)) lowNear++; else lowFar++; }
                    var b = ba.GetBlock(p);
                    if (b.Id == 0 || b.Code == null) continue;
                    string path = b.Code.Path;
                    string wood = b.Variant?["wood"];
                    if (b.BlockMaterial == EnumBlockMaterial.Wood && wood != null)
                    {
                        // a trunk more than one block wide is one tree: only its first column is counted
                        if (Same(ba.GetBlock(q.Set(x - 1, y + 1, z)), wood) || Same(ba.GetBlock(q.Set(x, y + 1, z - 1)), wood)) continue;
                        string key = Dom(b) + wood;
                        Bump(trees, key);
                        int h = 1; while (h < 200 && y + h < ba.MapSizeY && Same(ba.GetBlock(q.Set(x, y + h + 1, z)), wood)) h++;
                        tops[key] = Math.Max(tops.GetValueOrDefault(key), h);
                    }
                    else if (b.BlockMaterial is EnumBlockMaterial.Plant or EnumBlockMaterial.Leaves) Bump(plants, Dom(b) + (b.FirstCodePart() is var f && b.Code.Domain == "game" ? f : path.Split('-') is var s && s.Length > 1 ? s[0] + "-" + s[1] : path));
                }
            var animals = new Dictionary<string, int>();
            foreach (var e in api.World.LoadedEntities.Values)
                if (e.Code != null && e.Alive && Math.Abs(e.Pos.X / cs - cx) <= r + 1 && Math.Abs(e.Pos.Z / cs - cz) <= r + 1) Bump(animals, (e.Code.Domain == "game" ? "" : e.Code.Domain + ":") + (e.Code.Path.StartsWith("hare-") ? string.Join('-', e.Code.Path.Split('-').Take(2)) : e.Code.Path.Split('-')[0]));
            p.Set(cx * cs, api.World.SeaLevel, cz * cs);
            var c = ba.GetClimateAt(p, EnumGetClimateMode.WorldGenValues);
            var sb = new StringBuilder();
            sb.Append(FormattableString.Invariant($"[census] {(2 * r + 1) * (2 * r + 1)} columns at chunk {cx} {cz} in {seconds:0} s ({1000 * seconds / ((2 * r + 1) * (2 * r + 1)):0} ms each); climate at the sea {c?.Temperature:0.0} C, rain {c?.WorldgenRainfall:0.00}, forest {c?.ForestDensity:0.00}, shrubs {c?.ShrubDensity:0.00}; ground {lo}..{hi} (sea {api.World.SeaLevel}, height {ba.MapSizeY}), water {100.0 * water / Math.Max(1, n):0}%\n"));
            sb.Append("[census] trees: ").Append(Text(trees, k => $" (to {tops[k]})")).Append('\n');
            sb.Append("[census] plants: ").Append(Text(plants, _ => "")).Append('\n');
            sb.Append("[census] animals: ").Append(Text(animals, _ => ""));
            sb.Append('\n').Append(Sea(api, seaFloors, n) + FormattableString.Invariant($"; low dry land (to 8 blocks over the sea): {lowNear} columns with salt water near, {lowFar} without; {whaleOk} of {seaFloors.Count} sea columns with open sea around"));
            sb.Append('\n').Append(Birds(api, r, cx, cz));
            foreach (var line in sb.ToString().Split('\n')) api.Logger.Notification(line);
        }

        /// <summary>The salt water of the square: how deep it is, and what share of it each animal that lives at sea may spawn over (its height band against the seabed).</summary>
        static string Sea(ICoreServerAPI api, List<int> floors, int columns)
        {
            int sea = api.World.SeaLevel;
            if (floors.Count == 0) return "[census] sea: no salt water";
            floors.Sort();
            double Pct(double q) => sea - floors[(int)(q * (floors.Count - 1))];
            var sb = new StringBuilder(FormattableString.Invariant($"[census] sea: {floors.Count} of {columns} columns, depth at 10/50/90 %: {Pct(0.9):0}/{Pct(0.5):0}/{Pct(0.1):0}, deepest {sea - floors[0]}; share inside the height band of"));
            foreach (EntityProperties t in api.World.EntityTypes)
            {
                var rt = t.Server?.SpawnConditions?.Runtime;
                var w = t.Server?.SpawnConditions?.Worldgen;
                var sc = (BaseSpawnConditions)rt ?? w;
                if (t.Code?.Domain != "realworldassets" || sc == null || !(sc.InsideBlockCodes?.Any(c => c.Path.StartsWith("saltwater")) ?? false) || !(t.Code.Path.Contains("adult") || t.Code.Path.Contains("female") || t.Code.Path.StartsWith("orca-male"))) continue;
                var cl = (ClimateSpawnCondition)sc;
                // relative height of a seabed block: below the sea y / sea, as the spawner reads it
                int fit = floors.Count(f => { double rel = f < sea ? (double)f / sea : 1 + (f - sea) / (double)Math.Max(1, api.WorldManager.MapSizeY - sea); return rel >= cl.MinY && rel <= cl.MaxY; });
                sb.Append(FormattableString.Invariant($" {t.Code.Path} {100.0 * fit / floors.Count:0}%"));
            }
            return sb.ToString();
        }

        /// <summary>
        /// The birds the habitat scores would draw here: samples spots of the square (by day, then by night for the nocturnal ones),
        /// and reports each species' share of the draw and how many species live here at all.
        /// </summary>
        static string Birds(ICoreServerAPI api, int r, int cx, int cz)
        {
            const int cs = GlobalConstants.ChunkSize, samples = 400;
            var species = Birds_.BirdsMod.Species.All;
            if (species.Count == 0) return "[census] birds: none loaded";
            var rnd = new Random(7);
            var clock = System.Diagnostics.Stopwatch.StartNew();
            var share = new Dictionary<string, double>();
            double total = 0; int none = 0, wet = 0;
            var ba = api.World.BlockAccessor;
            for (int i = 0; i < samples; i++)
            {
                int x = (cx - r) * cs + rnd.Next((2 * r + 1) * cs), z = (cz - r) * cs + rnd.Next((2 * r + 1) * cs);
                int y = ba.GetRainMapHeightAt(x, z);
                if (y <= 0) continue;
                var h = Birds_.World.Habitat.Sample(api.World, new Vec3d(x + 0.5, y + 1, z + 0.5));
                if (h.WaterHere) wet++;
                bool night = i % 5 == 4;   // one sample in five is a night one
                h.Daylight = night ? 0 : 1;
                double sum = 0;
                var w = new double[species.Count];
                var at = new Vec3d(x + 0.5, y + 1, z + 0.5);
                for (int k = 0; k < w.Length; k++) { w[k] = Birds_.World.BiomesGate.Allows(species[k], at) ? Birds_.World.Habitat.Score(species[k], h) : 0; sum += w[k]; }
                if (sum <= 0) { none++; continue; }
                for (int k = 0; k < w.Length; k++) if (w[k] > 0) { share[species[k].Id] = share.GetValueOrDefault(species[k].Id) + w[k] / sum; }
                total += 1;
            }
            var top = share.OrderByDescending(k => k.Value).Take(14).Select(k => FormattableString.Invariant($"{k.Key} {100 * k.Value / Math.Max(1, total):0.0}%"));
            return FormattableString.Invariant($"[census] birds: {share.Count} of {species.Count} species could be drawn in {samples} samples{(Birds_.World.BiomesGate.Active ? ", kept to Biomes' realms" : "")} ({none} samples with none, {wet} over water; {1000 * clock.Elapsed.TotalSeconds / samples:0.00} ms a sample, habitat and all species): {string.Join(", ", top)}");
        }

        static bool Same(Block b, string wood) => b.BlockMaterial == EnumBlockMaterial.Wood && b.Variant?["wood"] == wood;
        static string Dom(Block b) => b.Code.Domain == "game" ? "" : b.Code.Domain == "realworldassets" ? "rwa:" : b.Code.Domain + ":";
        static void Bump(Dictionary<string, int> d, string k) { d.TryGetValue(k, out int v); d[k] = v + 1; }
        static string Text(Dictionary<string, int> d, System.Func<string, string> more) => d.Count == 0 ? "none" : d.Values.Sum() + ": " + string.Join(", ", d.OrderByDescending(k => k.Value).Select(k => k.Key + " " + k.Value + more(k.Key)));
    }
}
