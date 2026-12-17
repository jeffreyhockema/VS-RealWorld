using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// /rw qa [radius=48]: a fast, read-only sanity scan of the loaded chunk columns around the caller, for the randomized test
    /// sweep (tools/sweep). One compact line: the count of each failed check and up to 3 example coordinates (x,y,z) each.
    /// Checks: plants over air (vines excepted), steps in the ground over 6 blocks where the real terrain is gentle, water
    /// surfaces that differ between neighbouring still-water columns, water over air, logs standing in water, and road surface
    /// blocks with something solid at head height or nothing below them, and a stream's water that ends within 3 columns of
    /// the sea without reaching it (a creek mouth plugged by a block or two of land).
    /// </summary>
    static class SweepQa
    {
        const int StepBlocks = 6;
        const double GentleM = 3;

        sealed class Check
        {
            public readonly string Name;
            public int Count;
            public readonly List<string> Examples = new List<string>();
            public Check(string name) { Name = name; }
            public void Hit(int x, int y, int z, string what = null)
            {
                Count++;
                if (Examples.Count < 3) Examples.Add(x + "," + y + "," + z + (what == null ? "" : "=" + what));
            }
        }

        /// <summary>
        /// Plants that are not meant to stand on the ground: a tree fungus (vanilla's mushroom-side blocks, such as the dryad's
        /// saddle) grows from a trunk beside it, glow worms hang from the ceiling above. Those with a log or solid block on
        /// a side or above are attached, not floating.
        /// </summary>
        static bool HangsOnSomething(IBlockAccessor ba, sbyte[] kind, BlockPos pos, int x, int y, int z)
        {
            var b = ba.GetBlock(new BlockPos(x, y, z));
            string path = b.Code?.Path ?? "";
            bool side = path.StartsWith("mushroom-", StringComparison.Ordinal)
                && (path.EndsWith("-north", StringComparison.Ordinal) || path.EndsWith("-south", StringComparison.Ordinal) || path.EndsWith("-east", StringComparison.Ordinal) || path.EndsWith("-west", StringComparison.Ordinal));
            bool hang = path.StartsWith("glowworms", StringComparison.Ordinal);
            if (!side && !hang) return false;
            bool Solid(int sx, int sy, int sz) { int k = kind[ba.GetBlockId(new BlockPos(sx, sy, sz))]; return k == 2 || k == 5; }
            if (hang) return Solid(x, y + 1, z) || (ba.GetBlock(new BlockPos(x, y + 1, z)).Code?.Path.StartsWith("glowworms", StringComparison.Ordinal) ?? false);
            return Solid(x + 1, y, z) || Solid(x - 1, y, z) || Solid(x, y, z + 1) || Solid(x, y, z - 1);
        }

        public static string Run(ICoreServerAPI api, RealWorldSystem rw, int cx, int cz, int radius, double py = double.NaN)
        {
            var ba = api.World.BlockAccessor;
            var model = rw.Model;
            var roads = model.Roads;
            int n = api.World.Blocks.Count;
            // 0 other, 1 plant, 2 log, 3 road surface or slab, 4 own-road extras (slab, rail), 5 solid and not a plant or leaves
            var kind = new sbyte[n];
            var isVine = new bool[n];
            var isSlab = new bool[n];
            for (int i = 0; i < n; i++)
            {
                var b = api.World.Blocks[i];
                if (b == null || b.Code == null || i == 0) continue;
                string path = b.Code.Path;
                bool ours = b.Code.Domain == "realworld";
                if (ours && (path.StartsWith("roadsurface-", StringComparison.Ordinal) || path.StartsWith("roadslab-", StringComparison.Ordinal)))
                { kind[i] = 3; isSlab[i] = path.StartsWith("roadslab-", StringComparison.Ordinal); }
                else if (ours && path.StartsWith("rail-", StringComparison.Ordinal)) kind[i] = 4;
                else if (b.BlockMaterial == EnumBlockMaterial.Plant) { kind[i] = 1; isVine[i] = path.Contains("vine"); }
                else if (b.BlockMaterial == EnumBlockMaterial.Wood && path.StartsWith("log", StringComparison.Ordinal)) kind[i] = 2;
                else if (b.BlockMaterial != EnumBlockMaterial.Leaves && b.BlockMaterial != EnumBlockMaterial.Snow
                    && b.BlockMaterial != EnumBlockMaterial.Air && b.CollisionBoxes != null && b.CollisionBoxes.Length > 0) kind[i] = 5;
            }

            var plantAir = new Check("plantAir");
            var step = new Check("step");
            var waterStep = new Check("waterStep");
            var waterAir = new Check("waterAir");
            var logWater = new Check("logWater");
            var roadHead = new Check("roadHead");
            var roadAir = new Check("roadAir");
            var mouthPlug = new Check("mouthPlug");

            int size = 2 * radius + 1;
            var top = new int[size * size];   // terrain height, -1 when not loaded
            var wtop = new int[size * size];  // top still-water y, 0 when none
            var wet = new sbyte[size * size]; // over the ground: 0 nothing, 1 a stream's water (realworld:*riverwater), 2 sea water (saltwater), 3 other fluid
            var pos = new BlockPos(0);
            var near = new Terrain.RoadSet();
            int cols = 0;
            int maxY = api.WorldManager.MapSizeY - 2;
            for (int z = cz - radius; z <= cz + radius; z++)
                for (int x = cx - radius; x <= cx + radius; x++)
                {
                    int i = (z - (cz - radius)) * size + (x - (cx - radius));
                    top[i] = -1;
                    if (x < 0 || z < 0) continue;
                    var mc = api.WorldManager.GetMapChunk(x >> 5, z >> 5);
                    if (mc == null) continue;
                    int h = mc.WorldGenTerrainHeightMap[(z & 31) * 32 + (x & 31)];
                    top[i] = h;
                    cols++;
                    bool anyRoad = false, columnHead = false;
                    string headBlock = null;
                    int y0 = Math.Max(1, h - 4), y1 = Math.Min(maxY, h + 14);
                    for (int y = y0; y <= y1; y++)
                    {
                        pos.Set(x, y, z);
                        int id = ba.GetBlockId(pos);
                        if (id == 0) continue;
                        sbyte k = kind[id];
                        if (k == 1)
                        {
                            if (isVine[id]) continue;
                            pos.Set(x, y - 1, z);
                            if (ba.GetBlockId(pos) == 0 && ba.GetBlock(pos, BlockLayersAccess.Fluid).Id == 0 && !HangsOnSomething(ba, kind, pos, x, y, z))
                            {
                                // name the plant and the two blocks under it (the second shows what was removed from the ground)
                                pos.Set(x, y - 2, z);
                                plantAir.Hit(x, y, z, api.World.Blocks[id].Code.ToShortString() + "/below2=" + ba.GetBlock(pos).Code?.ToShortString());
                            }
                        }
                        else if (k == 2)
                        {
                            if (ba.GetBlock(pos, BlockLayersAccess.Fluid).Id != 0) logWater.Hit(x, y, z);
                        }
                        else if (k == 3)
                        {
                            anyRoad = true;
                            if (columnHead) continue;
                            for (int dy = 1; dy <= 2; dy++)
                            {
                                pos.Set(x, y + dy, z);
                                int a = ba.GetBlockId(pos);
                                // planks are ruin floors and wooden bridges over a road, not a fault
                                if (a == 0 || kind[a] != 5 || api.World.Blocks[a].Code.Path.StartsWith("plank", StringComparison.Ordinal)) continue;
                                columnHead = true;
                                headBlock = api.World.Blocks[a].Code.ToShortString();
                                break;
                            }
                        }
                    }
                    if (anyRoad && roads != null)
                    {
                        // roads: tunnels roof the road and bridge decks have air below, by design
                        near.Clear();
                        roads.Candidates(x - 1, z - 1, x + 1, z + 1, near);
                        bool tunnel = roads.Query(x + 0.5, z + 0.5, near, out var th, Terrain.RoadLines.Kind.Tunnel) && th.Inside;
                        bool bridge = roads.Query(x + 0.5, z + 0.5, near, out var bh, Terrain.RoadLines.Kind.Bridge) && bh.Inside;
                        // ruin floors use the same concrete block: only a column the road data says is on a road counts
                        bool onRoad = roads.Query(x + 0.5, z + 0.5, near, out var gh, Terrain.RoadLines.Kind.Ground) && gh.D <= gh.HalfWidth + 1.5;
                        if (columnHead && onRoad && !tunnel && !bridge) roadHead.Hit(x, h + 1, z, headBlock);
                        if (onRoad && !bridge && !tunnel)
                        {
                            pos.Set(x, h, z);
                            if (kind[ba.GetBlockId(pos)] == 3)
                            {
                                pos.Set(x, h - 1, z);
                                if (ba.GetBlockId(pos) == 0 && ba.GetBlock(pos, BlockLayersAccess.Fluid).Id == 0) roadAir.Hit(x, h, z);
                            }
                        }
                    }
                    // water: the stack above the ground; its top is the surface
                    pos.Set(x, h + 1, z);
                    var f = ba.GetBlock(pos, BlockLayersAccess.Fluid);
                    if (f.Id != 0)
                    {
                        pos.Set(x, h, z);
                        if (ba.GetBlockId(pos) == 0 && ba.GetBlock(pos, BlockLayersAccess.Fluid).Id == 0) waterAir.Hit(x, h + 1, z);
                        int yy = h + 1;
                        var topF = f;
                        while (yy < maxY)
                        {
                            pos.Set(x, yy + 1, z);
                            var up = ba.GetBlock(pos, BlockLayersAccess.Fluid);
                            if (up.Id == 0) break;
                            yy++; topF = up;
                        }
                        if (topF.Code != null && topF.Code.Path.Contains("-still-")) wtop[i] = yy;
                        string fp = f.Code?.Path ?? "";
                        wet[i] = (sbyte)(f.Code?.Domain == "realworld" && fp.Contains("riverwater") ? 1 : fp.StartsWith("saltwater", StringComparison.Ordinal) ? 2 : 3);
                    }
                }

            // steps in the ground against the real terrain, and uneven still water
            for (int z = cz - radius; z < cz + radius; z++)
                for (int x = cx - radius; x < cx + radius; x++)
                {
                    int i = (z - (cz - radius)) * size + (x - (cx - radius));
                    if (top[i] < 0) continue;
                    for (int d = 0; d < 2; d++)
                    {
                        int j = d == 0 ? i + 1 : i + size;
                        if (top[j] < 0) continue;
                        int nx = x + (d == 0 ? 1 : 0), nz = z + (d == 0 ? 0 : 1);
                        if (Math.Abs(top[i] - top[j]) > StepBlocks)
                        {
                            double e0 = model.ElevationAt(x + 0.5, z + 0.5, out bool in0), e1 = model.ElevationAt(nx + 0.5, nz + 0.5, out bool in1);
                            if (in0 && in1 && Math.Abs(e0 - e1) <= GentleM) step.Hit(x, Math.Max(top[i], top[j]), z);
                        }
                        if (wtop[i] > 0 && wtop[j] > 0 && wtop[i] != wtop[j]) waterStep.Hit(x, Math.Max(wtop[i], wtop[j]), z);
                    }
                }

            // a creek mouth plugged by land: a connected patch of a stream's water (4-neighbours) that comes within 3 columns
            // of the sea's water but touches it nowhere. A dry beach beside a creek that does reach the sea is not counted.
            var seen = new bool[size * size];
            var stack = new Stack<int>();
            for (int s0 = 0; s0 < size * size; s0++)
            {
                if (wet[s0] != 1 || seen[s0]) continue;
                bool touches = false, nearSea = false;
                int bestD = int.MaxValue, best = s0;
                stack.Push(s0); seen[s0] = true;
                while (stack.Count > 0)
                {
                    int i = stack.Pop();
                    int ix = i % size, iz = i / size;
                    for (int dz = -3; dz <= 3; dz++)
                        for (int dx = -3; dx <= 3; dx++)
                        {
                            int jx = ix + dx, jz = iz + dz;
                            if (jx < 0 || jz < 0 || jx >= size || jz >= size) continue;
                            int j = jz * size + jx;
                            if (wet[j] == 2)
                            {
                                int d = Math.Abs(dx) + Math.Abs(dz);
                                if (d == 1) touches = true;
                                nearSea = true;
                                if (d < bestD) { bestD = d; best = i; }
                            }
                            else if (wet[j] == 1 && !seen[j] && Math.Abs(dx) + Math.Abs(dz) == 1) { seen[j] = true; stack.Push(j); }
                        }
                }
                if (nearSea && !touches)
                {
                    int bx = cx - radius + best % size, bz = cz - radius + best / size;
                    mouthPlug.Hit(bx, top[best] + 1, bz, bestD + " short");
                }
            }

            var all = new[] { plantAir, step, waterStep, waterAir, logWater, roadHead, roadAir, mouthPlug };
            int fails = 0;
            var sb = new StringBuilder();
            foreach (var c in all) { sb.Append(' ').Append(c.Name).Append('=').Append(c.Count); if (c.Count > 0) fails++; }
            foreach (var c in all)
                if (c.Count > 0) sb.Append(" | ").Append(c.Name).Append(" e.g. ").Append(string.Join(" ", c.Examples));
            model.ToGeo(cx, cz, out double lat, out double lon);
            // what the caller stands in: the blocks under their feet, at their feet and at their head (a spawn or teleport check)
            string stand = "";
            if (!double.IsNaN(py))
            {
                int fy = (int)Math.Floor(py);
                string C(int y) { pos.Set(cx, y, cz); var b = ba.GetBlock(pos); return b.Id == 0 ? "air" : b.Code.ToShortString(); }
                stand = " stand=" + C(fy - 1) + "|" + C(fy) + "|" + C(fy + 1) + " y=" + py.ToString("0.00", CultureInfo.InvariantCulture);
            }
            return string.Format(CultureInfo.InvariantCulture, "QA @{4:0.00000},{5:0.00000} r={0} cols={1} fails={2}{3}{6}", radius, cols, fails, sb, lat, lon, stand);
        }
    }
}
