using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// /rw townqa: how a town came out, over a square of generated chunks. Ruins: the footprints whose middle is in the square,
    /// how many were left out and why (uneven ground, water, height), and how many stand (a wall block above the floor
    /// somewhere along the outline), by material. Streets: the road columns (not bridges or tunnels), how many are worn on
    /// purpose, how many have something standing on them (a plant, shrub or tree within two blocks), and how many lie under
    /// leaves or wood (a tree's crown over the street, up to 24 blocks up): the share that cannot be seen from above.
    /// </summary>
    public static class TownQa
    {
        public const int CanopyReach = 24;

        static readonly string[] ClassNames = { "house", "apartments", "commercial", "industrial", "farm", "civic", "other" };

        public static void Run(ICoreServerAPI api, RealWorldSystem rw, double cx, double cz, double sizeM, Action<string> reply)
        {
            int n = Math.Clamp((int)sizeM, 32, 4096);
            int c0x = ((int)cx - n / 2) >> 5, c0z = ((int)cz - n / 2) >> 5, c1x = ((int)cx - n / 2 + n - 1) >> 5, c1z = ((int)cz - n / 2 + n - 1) >> 5;
            var cols = new List<(int, int)>();
            for (int x = c0x; x <= c1x; x++)
                for (int z = c0z; z <= c1z; z++) cols.Add((x, z));
            // a few hundred in flight, as ProgressionQa does: the priority queue is drained in one blocking loop, so a whole square
            // asked for at once would hold up the chunk loading for everyone until it was done
            int total = cols.Count, done = 0, next = 0, finished = 0, lastDone = -1;
            var lastProgress = DateTime.UtcNow;
            long listener = 0;
            listener = api.Event.RegisterGameTickListener(_ =>
            {
                while (next < total && next - System.Threading.Volatile.Read(ref done) < 150)
                {
                    var (x, z) = cols[next++];
                    api.WorldManager.LoadChunkColumnPriority(x, z, new ChunkLoadOptions
                    {
                        KeepLoaded = false,
                        OnLoaded = () => System.Threading.Interlocked.Increment(ref done),
                    });
                }
                int d = System.Threading.Volatile.Read(ref done);
                if (d != lastDone) { lastDone = d; lastProgress = DateTime.UtcNow; }
                else if ((DateTime.UtcNow - lastProgress).TotalMinutes >= 10 && System.Threading.Interlocked.Exchange(ref finished, 1) == 0)
                {
                    api.Event.UnregisterGameTickListener(listener);
                    reply($"town QA stopped: no column finished for 10 minutes ({d}/{total} done)");
                    return;
                }
                if (d < total || System.Threading.Interlocked.Exchange(ref finished, 1) != 0) return;
                api.Event.UnregisterGameTickListener(listener);
                string msg;
                try { msg = Report(api, rw, cx, cz, n); }
                catch (Exception e) { msg = "town QA failed: " + e.Message; }
                reply(msg);
            }, 50);
        }

        static bool IsRuinMaterial(Block b)
        {
            if (b == null || b.Id == 0 || b.Code == null) return false;
            string p = b.Code.Path;
            return p.StartsWith("planks-") || p.StartsWith("plankslab-") || p.StartsWith("claybricks-") || p.StartsWith("stonebricks-")
                || p == "roadsurface-concrete" || p == "roadslab-concrete" || p.StartsWith("cobblestone-") || p.StartsWith("mossycobblestone-");
        }

        static bool IsCanopy(Block b) => b != null && b.Id != 0 && (b.BlockMaterial == EnumBlockMaterial.Leaves || b.BlockMaterial == EnumBlockMaterial.Wood);

        public static string Report(ICoreServerAPI api, RealWorldSystem rw, double cx, double cz, int n)
        {
            var ba = api.World.BlockAccessor;
            int x0 = (int)cx - n / 2, z0 = (int)cz - n / 2;
            var pos = new BlockPos(0);
            var sb = new System.Text.StringBuilder();
            sb.AppendFormat(CultureInfo.InvariantCulture, "town QA {0} m square", n);

            var b = rw.Buildings;
            if (b == null) sb.Append(" | ruins off");
            else
            {
                var cands = new List<Bldg>();
                b.Candidates(x0, z0, x0 + n - 1, z0 + n - 1, cands);
                int fp = 0, uneven = 0, water = 0, height = 0, standing = 0, lowOnly = 0;
                var byKind = new Dictionary<string, int[]>();   // kind -> footprints, standing
                var byUse = new Dictionary<string, (int n, string first)>();
                long wallCols = 0, wallUp = 0;
                int ms = 0, lootV = 0, lootC = 0, withLoot = 0;
                var chestSamples = new List<string>();
                int maxY = api.WorldManager.MapSizeY - 14;
                foreach (var i in cands)
                {
                    b.Box(i, out float bx0, out float bz0, out float bx1, out float bz1);
                    double mx = (bx0 + bx1) / 2, mz = (bz0 + bz1) / 2;
                    if (mx < x0 || mz < z0 || mx >= x0 + n || mz >= z0 + n) continue;
                    fp++;
                    if (b.FromMicrosoft(i)) ms++;
                    foreach (var use in BuildingUses.NamesOf(rw.RuinLoot?.UsesOf(i) ?? 0))
                    {
                        if (!byUse.TryGetValue(use, out var u))
                        {
                            rw.Model.ToGeo(mx, mz, out double ula, out double ulo);
                            u.first = string.Create(CultureInfo.InvariantCulture, $"{ula:0.00000} {ulo:0.00000}, {ClassNames[Math.Min(b.Class(i), (byte)6)]} {b.Area(i):0} m2");
                        }
                        byUse[use] = (u.n + 1, u.first);
                    }
                    string kind = rw.Ruins == null ? "?" : rw.Ruins.Material(i);
                    if (!byKind.TryGetValue(kind, out var k)) byKind[kind] = k = new int[2];
                    k[0]++;
                    var why = b.SkipReason(i, rw.Model, out int floor);
                    if (why == BuildingLines.Skip.Uneven) { uneven++; continue; }
                    if (why == BuildingLines.Skip.Water) { water++; continue; }
                    if (floor > maxY || b.BelowSea(i, rw.Model, floor)) { height++; continue; }
                    int cols = 0, up = 0, tall = 0;
                    for (int z = (int)Math.Floor(bz0); z <= (int)Math.Ceiling(bz1); z++)
                        for (int x = (int)Math.Floor(bx0); x <= (int)Math.Ceiling(bx1); x++)
                        {
                            double px = x + 0.5, pz = z + 0.5;
                            if (!b.Inside(i, px, pz) || b.EdgeDistance(i, px, pz, out _, out _) >= 1.0) continue;
                            if (api.WorldManager.GetMapChunk(x >> 5, z >> 5) == null) continue;
                            cols++;
                            int h = 0;
                            for (int dy = 1; dy <= 12; dy++)
                            {
                                pos.Set(x, floor + dy, z);
                                if (IsRuinMaterial(ba.GetBlock(pos))) h = dy;
                            }
                            if (h >= 1) up++;
                            if (h >= 2) tall++;
                        }
                    wallCols += cols; wallUp += up;
                    if (up > 0) { standing++; k[1]++; if (tall == 0) lowOnly++; }
                    var (lv, lc, contents) = RuinLoot.Count(api, b, i, floor);
                    lootV += lv; lootC += lc;
                    if (lv + lc > 0) withLoot++;
                    if (contents != null && chestSamples.Count < 4) chestSamples.Add($"{ClassNames[Math.Min(b.Class(i), (byte)6)]} {b.Area(i):0} m2 {contents}");
                }
                sb.AppendFormat(CultureInfo.InvariantCulture,
                    " | ruins: {0} footprints, left out {1} (uneven {2}, water {3}, height {4}), standing {5} ({6} only a block high), wall columns with wall {7:0}% | by kind: {8}",
                    fp, uneven + water + height, uneven, water, height, standing, lowOnly, 100.0 * wallUp / Math.Max(1, wallCols),
                    string.Join(", ", byKind.Select(kv => $"{kv.Key} {kv.Value[1]}/{kv.Value[0]}")));
                sb.AppendFormat(CultureInfo.InvariantCulture, " | outlines from Microsoft {0} | loot: {1} vessels, {2} chests, in {3} footprints",
                    ms, lootV, lootC, withLoot);
                if (byUse.Count > 0) sb.Append(" | by use: ").Append(string.Join("; ", byUse.Select(kv => $"{kv.Key} {kv.Value.n} (first at {kv.Value.first})")));
                if (rw.RuinLoot is RuinLoot rl)
                    sb.AppendFormat(CultureInfo.InvariantCulture, " (placed this session: {0} vessels, {1} chests, {2} spots with no room, {3} chests failed{4}; {5} chests for other mods' loot: {6})",
                        rl.Vessels, rl.Chests, rl.Skipped, rl.Failed, rl.HasAccessor ? "" : ", NO BLOCK ACCESSOR", rl.Stashes, rl.Mods.Describe());
                foreach (var c in chestSamples) sb.Append(" | chest: ").Append(c);
            }

            var roads = rw.Model.Roads;
            if (roads == null) sb.Append(" | roads off");
            else
            {
                var near = new RoadSet();
                long cols = 0, worn = 0, onTop = 0, canopy = 0, openHard = 0;
                var onTopCodes = new Dictionary<string, int>();
                for (int bz = z0 >> 5; bz <= (z0 + n - 1) >> 5; bz++)
                    for (int bx = x0 >> 5; bx <= (x0 + n - 1) >> 5; bx++)
                    {
                        var mc = api.WorldManager.GetMapChunk(bx, bz);
                        if (mc == null) continue;
                        roads.Candidates(bx * 32 - 2, bz * 32 - 2, bx * 32 + 34, bz * 32 + 34, near);
                        if (near.Count == 0) continue;
                        for (int lz = 0; lz < 32; lz++)
                            for (int lx = 0; lx < 32; lx++)
                            {
                                int x = bx * 32 + lx, z = bz * 32 + lz;
                                if (x < x0 || z < z0 || x >= x0 + n || z >= z0 + n) continue;
                                if (!roads.Query(x + 0.5, z + 0.5, near, out var hit) || !hit.Inside || hit.Class == RoadLines.ClassRail) continue;
                                if (roads.Query(x + 0.5, z + 0.5, near, out var br, RoadLines.Kind.Bridge) && br.Inside) continue;
                                int y = mc.WorldGenTerrainHeightMap[lz * 32 + lx];
                                pos.Set(x, y, z);
                                if (ba.GetBlock(pos, BlockLayersAccess.Fluid)?.Id is int f && f != 0) continue;
                                cols++;
                                bool w = RoadPass.Wear(x, z, hit.Surface) == 1;
                                if (w) worn++;
                                bool stand = false;
                                for (int dy = 1; dy <= 2 && !stand; dy++)
                                {
                                    pos.Set(x, y + dy, z);
                                    var bl = ba.GetBlock(pos);
                                    if (bl == null || bl.Id == 0) continue;
                                    string code = bl.Code.Path;
                                    if (code.StartsWith("rail-") || code.StartsWith("roadslab-") || code.StartsWith("soilslab-") || code.StartsWith("snowlayer")) continue;
                                    // grass on worn soil reads as a grassy road: not counted as something standing
                                    if (code.StartsWith("tallgrass-")) continue;
                                    stand = true;
                                    string key = code.Split('-')[0];
                                    onTopCodes[key] = (onTopCodes.TryGetValue(key, out int v) ? v : 0) + 1;
                                }
                                if (stand) onTop++;
                                bool covered = false;
                                for (int dy = 1; dy <= CanopyReach && !covered; dy++)
                                {
                                    pos.Set(x, y + dy, z);
                                    covered = IsCanopy(ba.GetBlock(pos));
                                }
                                if (covered) canopy++;
                                if (!w && !stand && !covered) openHard++;
                            }
                    }
                sb.AppendFormat(CultureInfo.InvariantCulture,
                    " | streets: {0} columns, worn {1:0}%, something standing on {2:0}% [{3}], under a crown {4:0}%, clear hard surface {5:0}%",
                    cols, 100.0 * worn / Math.Max(1, cols), 100.0 * onTop / Math.Max(1, cols),
                    string.Join(", ", onTopCodes.OrderByDescending(kv => kv.Value).Take(6).Select(kv => $"{kv.Key} {kv.Value}")),
                    100.0 * canopy / Math.Max(1, cols), 100.0 * openHard / Math.Max(1, cols));
            }
            return sb.ToString();
        }
    }
}
