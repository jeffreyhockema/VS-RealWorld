using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Text;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;
using Vintagestory.ServerMods;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// /rwores [chunks] [depth]: what a player would find around here, for checking ores against vanilla (docs/GAMEPLAY.md,
    /// "Ores and minerals"). Counts every ore block, rock lens and surface hint in the loaded chunks within a square of
    /// 2·chunks+1 chunks, from the ground down to depth; gives each ore's depths under the ground and the nearest one to the
    /// caller; sets them against a vanilla-model estimate (each deposit's average volume × tries × ore map × the share of its
    /// host rock in its depth band, which vanilla's own configs give); adds vanilla's prospecting pick reading here. The
    /// report goes to chat and the server log ("[rwores]").
    /// </summary>
    static class OreSurvey
    {
        static readonly string[] Grades = { "poor", "medium", "rich", "bountiful" };

        public static void Register(ICoreServerAPI api)
        {
            var p = api.ChatCommands.Parsers;
            api.ChatCommands.Create("rwores")
                .WithDescription("Real World: ores, rock lenses and surface hints in the loaded chunks around you, by depth under the ground, against a vanilla-model estimate")
                .RequiresPrivilege(Privilege.controlserver)
                .WithArgs(p.OptionalInt("chunks", 2), p.OptionalInt("depth", 160))
                .HandleWith(args =>
                {
                    var pos = args.Caller.Pos;
                    if (pos == null) return TextCommandResult.Error("No position.");
                    int chunks = Math.Clamp((int)args[0], 0, 6), depth = Math.Clamp((int)args[1], 10, 600);
                    // it reads every block of every column on the server thread: about 60 million reads is some seconds, past that minutes
                    double reads = Math.Pow(2 * chunks + 1, 2) * 1024 * (depth + 40);
                    if (reads > 60e6)
                        return TextCommandResult.Error($"/rwores {chunks} chunks with depth {depth} would read about {reads / 1e6:0} million blocks and stall the server; use fewer chunks or less depth (6 chunks allows depth {(int)(60e6 / (169 * 1024)) - 40}, the default 2 chunks and depth 160 is fine).");
                    string text = Survey(api, (int)pos.X, (int)pos.Z, chunks, depth);
                    foreach (var line in text.Split('\n')) api.Logger.Notification("[rwores] " + line);
                    return TextCommandResult.Success(text);
                });
        }

        enum Kind : byte { Other, Ore, Hint, Rock, Stone }

        static string Survey(ICoreServerAPI api, int px, int pz, int rc, int depthMax)
        {
            var ba = api.World.BlockAccessor;
            var tmp = new BlockPos(0);
            int ccx = px / 32, ccz = pz / 32;
            var kinds = new Dictionary<int, (Kind k, string name)>();
            (Kind k, string name) Classify(int id)
            {
                if (kinds.TryGetValue(id, out var c)) return c;
                var b = api.World.Blocks[id];
                string path = b?.Code?.Path ?? "", dom = b?.Code?.Domain ?? "";
                c = (Kind.Other, null);
                if (dom == "game")
                {
                    var parts = path.Split('-');
                    if (parts[0] == "ore" && parts.Length >= 3)
                    {
                        bool graded = Array.IndexOf(Grades, parts[1]) >= 0;
                        c = (Kind.Ore, string.Join("-", parts, graded ? 2 : 1, parts.Length - (graded ? 3 : 2)));
                    }
                    else if (parts[0] == "saltpeter") c = (Kind.Ore, "saltpeter");
                    else if (parts[0] == "looseores" && parts.Length >= 3) c = (Kind.Hint, parts[1]);
                    else if (parts[0] == "rock" && parts.Length == 2) c = (Kind.Rock, parts[1]);
                    else if (parts[0] == "loosestones" && parts.Length >= 2) c = (Kind.Stone, parts[1]);
                }
                kinds[id] = c;
                return c;
            }

            var oreDepth = new Dictionary<string, int[]>();
            var oreNear = new Dictionary<string, double>();
            var hintCount = new Dictionary<string, int>();
            var hintNear = new Dictionary<string, double>();
            var stoneCount = new Dictionary<string, int>();
            var rockDepth = new Dictionary<string, int[]>();
            int[] solidDepth = new int[depthMax + 1];
            int columns = 0, chunks = 0;
            long sumS = 0, sumSv = 0;
            int minS = int.MaxValue, maxS = 0, hereS = -1;
            var chunkList = new List<(int cx, int cz)>();
            for (int cx = ccx - rc; cx <= ccx + rc; cx++)
                for (int cz = ccz - rc; cz <= ccz + rc; cz++)
                {
                    var mc = api.WorldManager.GetMapChunk(cx, cz);
                    var h = mc?.WorldGenTerrainHeightMap;
                    if (h == null || ba.GetChunk(cx, 0, cz) == null) continue;
                    chunks++;
                    chunkList.Add((cx, cz));
                    for (int lz = 0; lz < 32; lz++)
                        for (int lx = 0; lx < 32; lx++)
                        {
                            int x = cx * 32 + lx, z = cz * 32 + lz, s = h[lz * 32 + lx];
                            if (s <= 1) continue;
                            columns++;
                            sumS += s; sumSv += OreDepthSystem.VanillaTop(s);
                            minS = Math.Min(minS, s); maxS = Math.Max(maxS, s);
                            if (x == px && z == pz) hereS = s;
                            double dist = Math.Sqrt((double)(x - px) * (x - px) + (double)(z - pz) * (z - pz));
                            // hints and loose stones lie on the ground (or on a water's floor): a few blocks around the top
                            for (int y = Math.Min(s + 4, api.WorldManager.MapSizeY - 1); y >= s - 1; y--)
                            {
                                var c = Classify(ba.GetBlockId(tmp.Set(x, y, z)));
                                if (c.k == Kind.Hint)
                                {
                                    hintCount[c.name] = hintCount.GetValueOrDefault(c.name) + 1;
                                    if (dist < hintNear.GetValueOrDefault(c.name, double.MaxValue)) hintNear[c.name] = dist;
                                }
                                else if (c.k == Kind.Stone) stoneCount[c.name] = stoneCount.GetValueOrDefault(c.name) + 1;
                                else if (c.k == Kind.Ore && c.name == "saltpeter" && y > s)
                                {
                                    // saltpeter belongs in caves: any on the open ground is reported as a "hint"
                                    hintCount["saltpeter"] = hintCount.GetValueOrDefault("saltpeter") + 1;
                                    if (dist < hintNear.GetValueOrDefault("saltpeter", double.MaxValue)) hintNear["saltpeter"] = dist;
                                }
                            }
                            for (int dpt = 0; dpt <= depthMax && s - dpt >= 1; dpt++)
                            {
                                int id = ba.GetBlockId(tmp.Set(x, s - dpt, z));
                                if (id == 0) continue;
                                var c = Classify(id);
                                if (c.k == Kind.Ore)
                                {
                                    if (!oreDepth.TryGetValue(c.name, out var arr)) oreDepth[c.name] = arr = new int[depthMax + 1];
                                    arr[dpt]++;
                                    if (dpt <= 50 && dist < oreNear.GetValueOrDefault(c.name, double.MaxValue)) oreNear[c.name] = dist;
                                    solidDepth[dpt]++;
                                }
                                else if (c.k == Kind.Rock)
                                {
                                    if (!rockDepth.TryGetValue(c.name, out var arr)) rockDepth[c.name] = arr = new int[depthMax + 1];
                                    arr[dpt]++;
                                    solidDepth[dpt]++;
                                }
                            }
                        }
                }
            if (columns == 0) return "No loaded chunks here.";

            var sb = new StringBuilder();
            int svMean = (int)(sumSv / columns), sMean = (int)(sumS / columns);
            int sea = OreDepthSystem.SeaLevel;
            if (hereS < 0) hereS = api.World.BlockAccessor.GetTerrainMapheightAt(new BlockPos(px, 0, pz));
            sb.AppendFormat(CultureInfo.InvariantCulture, "rwores at {0},{1}: {2} chunks, {3} columns, ground y {4} here ({5} m), {6}..{7} (mean {8}); vanilla column ground {9}, offset {10}; depth 0..{11}\n",
                px, pz, chunks, columns, hereS, hereS - sea + 1, minS, maxS, sMean, OreDepthSystem.VanillaTop(hereS), OreDepthSystem.Offset(hereS), depthMax);

            // rock composition in the vanilla column's depth (0..vanilla ground)
            int band = Math.Min(depthMax, svMean);
            long tot = 0;
            for (int d = 0; d <= band; d++) tot += solidDepth[d];
            var rocks = rockDepth.Select(kv => (kv.Key, n: kv.Value.Take(band + 1).Sum())).OrderByDescending(t => t.n).Take(8);
            sb.Append("rock 0.." + band + ": " + string.Join(", ", rocks.Select(t => FormattableString.Invariant($"{t.Key} {100.0 * t.n / Math.Max(1, tot):0.#}%"))) + "\n");
            int shallow = Math.Min(depthMax, 20);
            long totS = 0;
            for (int d = 0; d <= shallow; d++) totS += solidDepth[d];
            var rocksS = rockDepth.Select(kv => (kv.Key, n: kv.Value.Take(shallow + 1).Sum())).Where(t => t.n > 0).OrderByDescending(t => t.n).Take(6);
            sb.Append("rock 0.." + shallow + ": " + string.Join(", ", rocksS.Select(t => FormattableString.Invariant($"{t.Key} {100.0 * t.n / Math.Max(1, totS):0.#}%"))) + "\n");
            foreach (var lime in new[] { "limestone", "chalk" })
                if (rockDepth.TryGetValue(lime, out var la))
                {
                    int first = Array.FindIndex(la, v => v > 0);
                    sb.Append($"{lime}: {la.Sum()} blocks, shallowest {first} down; loose {lime} stones {stoneCount.GetValueOrDefault(lime)}\n");
                }

            // the vanilla-model estimate per ore type
            var gd = api.ModLoader.GetModSystem<GenDeposits>();
            var est = new Dictionary<string, double>();
            var bands = new Dictionary<string, string>();
            if (gd?.Deposits != null)
            {
                foreach (var v in gd.Deposits)
                {
                    if (v.GeneratorInst is not DiscDepositGenerator gen || gen is ChildDepositGenerator) continue;
                    string type = TypeOf(api, gen, out var hostNames);
                    if (type == null) continue;
                    if (!DepthBand(gen, svMean, out double dlo, out double dhi)) continue;
                    long inBand = 0, host = 0;
                    for (int d = Math.Max(0, (int)dlo); d <= Math.Min(depthMax, (int)dhi); d++)
                    {
                        inBand += solidDepth[d];
                        foreach (var hn in hostNames) if (rockDepth.TryGetValue(hn, out var ra)) host += ra[d];
                        if (oreDepth.TryGetValue(type, out var oa)) host += oa[d];
                    }
                    double frac = inBand == 0 ? 0 : (double)host / inBand;
                    double oreMap = v.WithOreMap ? chunkList.Average(c => v.GetOreMapFactor(c.cx, c.cz)) : 1;
                    est[type] = est.GetValueOrDefault(type) + gen.absAvgQuantity * oreMap * chunks * frac;
                    string b = FormattableString.Invariant($"{Math.Max(0, dlo):0}-{dhi:0}");
                    bands[type] = bands.TryGetValue(type, out var ob) ? ob + "," + b : b;
                }
            }

            foreach (var type in oreDepth.Keys.Union(est.Keys.Where(k => est[k] >= 1)).Union(hintCount.Keys).OrderBy(k => k))
            {
                oreDepth.TryGetValue(type, out var arr);
                int n = arr?.Sum() ?? 0;
                sb.Append(type).Append(": ").Append(n);
                if (n > 0)
                {
                    int first = Array.FindIndex(arr, v => v > 0);
                    sb.Append($" blocks, depth min {first} p10 {Pct(arr, 0.1)} med {Pct(arr, 0.5)} p90 {Pct(arr, 0.9)}");
                    if (oreNear.TryGetValue(type, out double near)) sb.Append(FormattableString.Invariant($", nearest within 50 down {near:0} m away"));
                }
                if (hintCount.TryGetValue(type, out int hc)) sb.Append(FormattableString.Invariant($"; hints {hc} (nearest {hintNear[type]:0} m)"));
                if (est.TryGetValue(type, out double e)) sb.Append(FormattableString.Invariant($" | vanilla model {e:0} (x{(e > 0 ? n / e : 0):0.00}), band {bands[type]}"));
                sb.Append('\n');
            }
            sb.Append(Propick(api, px, hereS, pz));
            if (!OreDepthSystem.Placed.IsEmpty)
                sb.Append("underground structures so far (depth under ground): " + string.Join(", ", OreDepthSystem.Placed.OrderBy(kv => kv.Key).Select(kv =>
                {
                    var a = kv.Value;
                    lock (a) return $"{kv.Key} {a[0]}x mean {(a[0] > 0 ? a[1] / a[0] : 0)} ({a[2]}..{a[3]})";
                })) + "\n");
            if (!OreDepthSystem.TierSwaps.IsEmpty)
                sb.Append("deep tiers swapped: " + string.Join(", ", OreDepthSystem.TierSwaps.Select(kv => kv.Key + " " + kv.Value)) + "\n");
            return sb.ToString().TrimEnd('\n');
        }

        static int Pct(int[] hist, double q)
        {
            long total = hist.Sum(), acc = 0;
            for (int i = 0; i < hist.Length; i++) { acc += hist[i]; if (acc >= q * total) return i; }
            return hist.Length - 1;
        }

        static readonly FieldInfo placeField = typeof(DiscDepositGenerator).GetField("placeBlockByInBlockId", BindingFlags.NonPublic | BindingFlags.Instance);

        /// <summary>The ore type a deposit places ("cassiterite", "rock:limestone") and the rocks it takes.</summary>
        static string TypeOf(ICoreServerAPI api, DiscDepositGenerator gen, out List<string> hosts)
        {
            hosts = new List<string>();
            if (placeField?.GetValue(gen) is not Dictionary<int, ResolvedDepositBlock> place || place.Count == 0) return null;
            string type = null;
            foreach (var kv in place)
            {
                var hb = api.World.Blocks[kv.Key];
                if (hb?.Code?.Path?.StartsWith("rock-") == true) hosts.Add(hb.Code.Path.Substring(5));
                var b = kv.Value.Blocks.FirstOrDefault();
                if (type != null || b?.Code == null) continue;
                var parts = b.Code.Path.Split('-');
                if (parts[0] == "ore" && parts.Length >= 3)
                {
                    bool graded = Array.IndexOf(Grades, parts[1]) >= 0;
                    type = string.Join("-", parts, graded ? 2 : 1, parts.Length - (graded ? 3 : 2));
                }
                else if (parts[0] == "rock" && parts.Length == 2) type = "rock:" + parts[1];
            }
            return type != null && type.StartsWith("rock:") ? null : type;
        }

        /// <summary>The depths under the ground a deposit takes in a vanilla column whose ground is sv (y), vanilla's own
        /// configuration in vanilla's world (256 blocks, sea level 110): what the moved generators reproduce.</summary>
        static bool DepthBand(DiscDepositGenerator gen, int sv, out double lo, out double hi)
        {
            lo = hi = 0;
            switch (gen)
            {
                case FollowSurfaceDiscGenerator fs when fs.YPosRel != null:
                    lo = (1 - (fs.YPosRel.avg + fs.YPosRel.var)) * sv;
                    hi = (1 - (fs.YPosRel.avg - fs.YPosRel.var)) * sv;
                    return true;
                case FollowSealevelDiscGenerator sl when sl.YPosRel != null:
                    lo = sv - (sl.YPosRel.avg + sl.YPosRel.var);
                    hi = sv - (sl.YPosRel.avg - sl.YPosRel.var);
                    return true;
                case AnywhereDiscGenerator aw when aw.YPosRel != null:
                    lo = sv - (aw.YPosRel.avg + aw.YPosRel.var);
                    hi = sv - (aw.YPosRel.avg - aw.YPosRel.var);
                    return true;
            }
            return false;
        }

        /// <summary>Vanilla's prospecting pick density reading at the caller's column (ItemProspectingPick.GenProbeResults).</summary>
        static string Propick(ICoreServerAPI api, int x, int y, int z)
        {
            try
            {
                var item = api.World.Items.FirstOrDefault(i => i is ItemProspectingPick);
                var m = typeof(ItemProspectingPick).GetMethod("GenProbeResults", BindingFlags.NonPublic | BindingFlags.Instance);
                if (item == null || m == null) return "propick: no prospecting pick item\n";
                if (m.Invoke(item, new object[] { api.World, new BlockPos(x, y, z) }) is not PropickReading reading) return "propick: no reading\n";
                string[] words = { "very poor", "poor", "decent", "high", "very high", "ultra high" };
                var shown = reading.OreReadings.Where(kv => kv.Value.TotalFactor > PropickReading.MentionThreshold)
                    .OrderByDescending(kv => kv.Value.TotalFactor)
                    .Select(kv => kv.Value.TotalFactor > 0.025
                        ? FormattableString.Invariant($"{kv.Key} {words[(int)GameMath.Clamp(kv.Value.TotalFactor * 7.5, 0, 5)]} ({kv.Value.PartsPerThousand:0.##}‰)")
                        : $"{kv.Key} traces");
                return "propick: " + string.Join(", ", shown) + "\n";
            }
            catch (Exception e)
            {
                return "propick: failed (" + (e.InnerException?.Message ?? e.Message) + ")\n";
            }
        }
    }
}
