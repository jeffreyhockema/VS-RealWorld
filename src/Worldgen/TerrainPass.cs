using System;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Server;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Which columns of a chunk get a half-block slab on their top block (<see cref="TerrainModel.Column.Half"/>): one bit a
    /// column, kept in the map chunk between the terrain pass (which knows) and the slab pass after vegetation (which places
    /// them). Passes in between that rebuild a column's top (ruins, open cuts) clear its bit.
    /// </summary>
    public static class HalfMap
    {
        public const string Key = "realworld:half";
        public const int Bytes = 128;

        public static bool Get(byte[] map, int i2) => map != null && (map[i2 >> 3] & (1 << (i2 & 7))) != 0;

        public static void Set(byte[] map, int i2, bool on)
        {
            if (on) map[i2 >> 3] |= (byte)(1 << (i2 & 7));
            else map[i2 >> 3] &= (byte)~(1 << (i2 & 7));
        }

        /// <summary>Clears a column's bit in a map chunk (writes the map back when it changes).</summary>
        public static void Clear(IMapChunk mapChunk, int i2)
        {
            var map = mapChunk.GetModdata(Key);
            if (!Get(map, i2)) return;
            Set(map, i2, false);
            mapChunk.SetModdata(Key, map);
        }
    }

    /// <summary>
    /// The running water of a chunk's columns, kept in the map chunk from the terrain pass (which works it out) to
    /// <see cref="TerrainPass.ApplyWater"/> (which places it after vanilla's block layers): 8 bytes a column.
    /// </summary>
    public static class WaterPlan
    {
        public const string Key = "realworld:water";
        public const int Bytes = 1024 * 8;

        public static void Set(byte[] p, int i2, int flow, bool rapid, bool half, int top, int fallTop)
        {
            int o = i2 * 8;
            p[o] = 1;
            p[o + 1] = (byte)(flow < 0 ? 255 : flow);
            p[o + 2] = (byte)((rapid ? 1 : 0) | (half ? 2 : 0));
            p[o + 4] = (byte)top; p[o + 5] = (byte)(top >> 8);
            p[o + 6] = (byte)fallTop; p[o + 7] = (byte)(fallTop >> 8);
        }

        public static bool Get(byte[] p, int i2, out int flow, out bool rapid, out bool half, out int top, out int fallTop)
        {
            int o = i2 * 8;
            flow = p[o + 1] == 255 ? -1 : p[o + 1];
            rapid = (p[o + 2] & 1) != 0; half = (p[o + 2] & 2) != 0;
            top = p[o + 4] | p[o + 5] << 8;
            fallTop = p[o + 6] | p[o + 7] << 8;
            return p[o] != 0;
        }
    }

    /// <summary>
    /// The terrain pass in place of vanilla's GenTerra: each chunk column gets mantle at y 0, rock up to the real ground, and
    /// water over it where the model has some: the sea (salt), lakes, wide rivers and streams. The water goes in as vanilla's
    /// still water first, so vanilla's soil and lake-bed layers see it; <see cref="ApplyWater"/> turns streams into running
    /// water, half levels, white water and falls afterwards. The columns that get a half-block slab are kept in
    /// <see cref="HalfMap"/>. Everything after (rock strata, caves, ores, soil, plants, structures) is vanilla's, running on
    /// top as in any world.
    /// </summary>
    public sealed class TerrainPass
    {
        const int W = 34;
        readonly ICoreServerAPI sapi;
        readonly TerrainModel model;
        readonly GlobalConfig gcfg;
        /// <summary>Block ids of the river water (kind 0) and white water (kind 1): [kind, flow 0..7, 8 falling, 9 still, level 1..7].</summary>
        readonly int[,,] river = new int[2, 10, 8];
        readonly System.Threading.ThreadLocal<TerrainModel.Column[]> cols = new System.Threading.ThreadLocal<TerrainModel.Column[]>(() => new TerrainModel.Column[W * W]);
        readonly System.Threading.ThreadLocal<RealWorld.Terrain.WaterSet> cand = new System.Threading.ThreadLocal<RealWorld.Terrain.WaterSet>(() => new RealWorld.Terrain.WaterSet());
        readonly System.Threading.ThreadLocal<RealWorld.Terrain.RoadSet> roadCand = new System.Threading.ThreadLocal<RealWorld.Terrain.RoadSet>(() => new RealWorld.Terrain.RoadSet());
        readonly System.Threading.ThreadLocal<RealWorld.Terrain.WaterSet> scratch = new System.Threading.ThreadLocal<RealWorld.Terrain.WaterSet>(() => new RealWorld.Terrain.WaterSet());
        readonly System.Threading.ThreadLocal<RealWorld.Terrain.WaterSet> wide = new System.Threading.ThreadLocal<RealWorld.Terrain.WaterSet>(() => new RealWorld.Terrain.WaterSet());
        readonly System.Threading.ThreadLocal<System.Collections.Generic.List<int>> pointCand = new System.Threading.ThreadLocal<System.Collections.Generic.List<int>>(() => new System.Collections.Generic.List<int>());
        readonly System.Threading.ThreadLocal<byte[]> marks = new System.Threading.ThreadLocal<byte[]>(() => new byte[32 * 32]);
        readonly System.Threading.ThreadLocal<int[]> lips = new System.Threading.ThreadLocal<int[]>(() => new int[32 * 32]);
        readonly System.Threading.ThreadLocal<sbyte[]> fallFlow = new System.Threading.ThreadLocal<sbyte[]>(() => new sbyte[32 * 32]);

        static readonly string[] FlowCodes = { "n", "ne", "e", "se", "s", "sw", "w", "nw", "d", "still" };
        /// <summary>The unit step of each flow index (x east, z south).</summary>
        static readonly int[] StepX = { 0, 1, 1, 1, 0, -1, -1, -1 }, StepZ = { -1, -1, 0, 1, 1, 1, 0, -1 };
        /// <summary>A drop (half blocks) at least this high from one water column to the next downstream is a waterfall;
        /// any smaller drop is white water.</summary>
        public const int FallHalves = 3;
        const byte MarkRapid = 1;

        public long Columns, Ticks, RapidColumns, FallColumns;

        /// <summary>
        /// Every block of the rivers' calm water (riverwater-&lt;flow&gt;-&lt;level&gt;), for other mods that ask what an
        /// entity may spawn in (Real World Asset Pack's salmon and trout): rivers are this block, not vanilla's water, which
        /// only lakes, ponds and the sea are.
        /// </summary>
        public static readonly AssetLocation RiverWaterWildcard = new AssetLocation("realworld", "riverwater-*");

        public TerrainPass(ICoreServerAPI sapi, TerrainModel model)
        {
            this.sapi = sapi;
            this.model = model;
            gcfg = GlobalConfig.GetInstance(sapi);
            string[] codes = { "riverwater", "rapidriverwater" };
            int missing = 0;
            for (int k = 0; k < 2; k++)
                for (int f = 0; f < 10; f++)
                    for (int h = 1; h <= 7; h++)
                    {
                        var b = sapi.World.GetBlock(new AssetLocation("realworld", $"{codes[k]}-{FlowCodes[f]}-{h}"));
                        if (b == null) { missing++; river[k, f, h] = gcfg.waterBlockId; }
                        else river[k, f, h] = b.BlockId;
                    }
            if (missing > 0) sapi.Logger.Error("Real World: {0} river water blocks are missing; rivers will be still water.", missing);
        }

        static int At(int lx, int lz) => (lz + 1) * W + lx + 1;

        /// <summary>The height of a water column's surface in half blocks (comparable between columns).</summary>
        static int Surface2(in TerrainModel.Column c) => 2 * c.WaterTop + (c.WaterHalf ? 1 : 2);

        public void Generate(IChunkColumnGenerateRequest request)
        {
            long t0 = System.Diagnostics.Stopwatch.GetTimestamp();
            var chunks = request.Chunks;
            int cx = request.ChunkX, cz = request.ChunkZ;
            int bx0 = cx * 32, bz0 = cz * 32;
            var col = cols.Value;
            var near = cand.Value;
            var widePaths = wide.Value;
            if (model.Lines != null)
            {
                model.Lines.Candidates(bx0 - 3, bz0 - 3, bx0 + 35, bz0 + 35, near);
                int r = (int)TerrainModel.WideFlowReach;
                model.Lines.ArtificialCandidates(bx0 - r, bz0 - r, bx0 + 32 + r, bz0 + 32 + r, scratch.Value, widePaths);
            }
            else { near.Clear(); widePaths.Clear(); }
            var roads = roadCand.Value;
            if (model.Roads != null) model.Roads.Candidates(bx0 - 3, bz0 - 3, bx0 + 35, bz0 + 35, roads);
            else roads.Clear();
            int minTop = int.MaxValue;
            bool fresh = false;
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    var c = model.ColumnAt(bx0 + lx + 0.5, bz0 + lz + 0.5, near, roads, widePaths);
                    col[At(lx, lz)] = c;
                    if (c.Top < minTop) minTop = c.Top;
                    if (c.WaterTop > c.Top && !c.Salt) fresh = true;
                }
            }
            // the ring of columns around the chunk, for the drops at its edges
            for (int k = -1; k <= 32; k++)
            {
                if (fresh)
                {
                    col[At(k, -1)] = model.ColumnAt(bx0 + k + 0.5, bz0 - 0.5, near, roads, widePaths);
                    col[At(k, 32)] = model.ColumnAt(bx0 + k + 0.5, bz0 + 32.5, near, roads, widePaths);
                    if (k >= 0 && k < 32)
                    {
                        col[At(-1, k)] = model.ColumnAt(bx0 - 0.5, bz0 + k + 0.5, near, roads, widePaths);
                        col[At(32, k)] = model.ColumnAt(bx0 + 32.5, bz0 + k + 0.5, near, roads, widePaths);
                    }
                }
            }

            int rockId = gcfg.defaultRockId;
            var data = chunks[0].Data;
            data.SetBlockBulk(0, 32, 32, gcfg.mantleBlockId);
            for (int y = 1; y <= minTop; y++)
            {
                if (y % 32 == 0 || y == 1) data = chunks[y / 32].Data;
                data.SetBlockBulk((y % 32) * 32 * 32, 32, 32, rockId);
            }

            var mark = marks.Value;
            var lip = lips.Value;
            var fallDir = fallFlow.Value;
            if (fresh) FindDrops(col, mark, lip, fallDir, bx0, bz0);

            var mapChunk = chunks[0].MapChunk;
            ushort[] terrainHeight = mapChunk.WorldGenTerrainHeightMap;
            ushort[] rainHeight = mapChunk.RainHeightMap;
            int yMax = 0;
            int saltId = gcfg.saltWaterBlockId, freshId = gcfg.waterBlockId;
            byte[] halves = null, plan = null, washes = null;
            long rapids = 0, falls = 0;
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    int i2 = lz * 32 + lx;
                    var c = col[At(lx, lz)];
                    int t = c.Top;
                    // the rock above the level every column reaches, a chunk at a time (the chunk's data fetched once, the index stepping a layer)
                    for (int y = minTop + 1; y <= t;)
                    {
                        int cy = y >> 5, yEnd = Math.Min(t, cy * 32 + 31), idx = ((y & 31) * 32 + lz) * 32 + lx;
                        var cd = chunks[cy].Data;
                        for (; y <= yEnd; y++, idx += 1024) cd.SetBlockUnsafe(idx, rockId);
                    }
                    int surface = t;
                    if (c.WaterTop > t)
                    {
                        // vanilla's water for now, so vanilla's soil and lake-bed layers see it as water; the running water,
                        // half levels and falls go in after them (ApplyWater), from the plan kept in the map chunk
                        int top = c.WaterTop;
                        int id = c.Salt ? saltId : freshId;
                        // a chunk at a time, as the rock above (sea and lake columns run tens to hundreds of blocks deep)
                        for (int y = t + 1; y <= top;)
                        {
                            int cy = y >> 5, yEnd = Math.Min(top, cy * 32 + 31), idx = ((y & 31) * 32 + lz) * 32 + lx;
                            var cd = chunks[cy].Data;
                            for (; y <= yEnd; y++, idx += 1024) cd.SetFluid(idx, id);
                        }
                        surface = top;
                        if (!c.Salt)
                        {
                            bool rapid = (mark[i2] & MarkRapid) != 0;
                            int fallTop = lip[i2];
                            int flow = c.Flow >= 0 ? c.Flow : rapid && fallDir[i2] >= 0 ? fallDir[i2] : -1;
                            if (rapid) rapids++;
                            if (fallTop > top) { falls++; surface = fallTop; }
                            if (flow >= 0 || c.WaterHalf || fallTop > top)
                            {
                                plan ??= new byte[WaterPlan.Bytes];
                                WaterPlan.Set(plan, i2, flow, rapid, c.WaterHalf && fallTop <= top, top, Math.Max(fallTop, 0));
                            }
                        }
                    }
                    if (c.Half) HalfMap.Set(halves ??= new byte[HalfMap.Bytes], i2, true);
                    if (c.Wash && c.WaterTop <= t) HalfMap.Set(washes ??= new byte[HalfMap.Bytes], i2, true);
                    terrainHeight[i2] = (ushort)t;
                    rainHeight[i2] = (ushort)surface;
                    if (surface > yMax) yMax = surface;
                }
            }
            if (halves != null) mapChunk.SetModdata(HalfMap.Key, halves);
            if (plan != null) mapChunk.SetModdata(WaterPlan.Key, plan);
            if (washes != null) mapChunk.SetModdata(WashKey, washes);
            mapChunk.YMax = (ushort)(yMax + 1);
            System.Threading.Interlocked.Add(ref Columns, 1);
            System.Threading.Interlocked.Add(ref RapidColumns, rapids);
            System.Threading.Interlocked.Add(ref FallColumns, falls);
            System.Threading.Interlocked.Add(ref Ticks, System.Diagnostics.Stopwatch.GetTimestamp() - t0);
        }

        /// <summary>
        /// The running water, after vanilla's block layers (which only know vanilla's water): each planned column's water
        /// becomes river water running its way, its top block half full or white water, and a falling column above it up
        /// to the lip of a waterfall. Water a later step took out (a road over it) stays out.
        /// </summary>
        public void ApplyWater(IChunkColumnGenerateRequest request)
        {
            var chunks = request.Chunks;
            var mapChunk = chunks[0].MapChunk;
            LayWashes(chunks, mapChunk, request.ChunkX * 32, request.ChunkZ * 32);
            var plan = mapChunk.GetModdata(WaterPlan.Key);
            if (plan == null) return;
            mapChunk.RemoveModdata(WaterPlan.Key);
            int freshId = gcfg.waterBlockId, maxY = chunks.Length * 32 - 1;
            for (int i2 = 0; i2 < 1024; i2++)
            {
                if (!WaterPlan.Get(plan, i2, out int flow, out bool rapid, out bool half, out int top, out int fallTop)) continue;
                if (top < 1 || top > maxY) continue;
                int lx = i2 & 31, lz = i2 >> 5;
                for (int y = top; y > 0; y--)
                {
                    var data = chunks[y / 32].Data;
                    int idx = ((y % 32) * 32 + lz) * 32 + lx;
                    if (data.GetFluid(idx) == 0 || data.GetBlockIdUnsafe(idx) != 0 && y != top) break;
                    int level = y == top && half ? 4 : 7;
                    int id = flow < 0 ? (level == 7 ? freshId : river[0, 9, level]) : river[y == top && rapid ? 1 : 0, flow, level];
                    data.SetFluid(idx, id);
                    if (flow < 0) break;   // still water: the fill already made every block below the top still fresh water
                }
                for (int y = top + 1; y <= Math.Min(fallTop, maxY); y++)
                {
                    var data = chunks[y / 32].Data;
                    int idx = ((y % 32) * 32 + lz) * 32 + lx;
                    if (data.GetBlockIdUnsafe(idx) != 0) break;
                    data.SetFluid(idx, river[1, 8, 6]);
                }
            }
        }

        /// <summary>The chunk's dry washes (a bit a column, as <see cref="HalfMap"/>), kept in the map chunk until <see cref="LayWashes"/>.</summary>
        const string WashKey = "realworld:wash";

        /// <summary>Per block id: loose ground or stone a wash's bed may take the place of; plants (and snow) that go with it; and per rock its sand and gravel.</summary>
        bool[] bedable, onBed, isRock;
        int[] sandOf, gravelOf;
        public long WashColumns;

        void FindBedBlocks()
        {
            var blocks = sapi.World.Blocks;
            int n = blocks.Count;
            var bed = new bool[n]; var on = new bool[n]; var rock = new bool[n];
            sandOf = new int[n]; gravelOf = new int[n];
            for (int i = 1; i < n; i++)
            {
                var b = blocks[i];
                if (b?.Code == null || b.Id == 0) continue;
                var m = b.BlockMaterial;
                // vanilla's ground only: a content mod's playa clay and salt crust stay a playa
                bed[i] = b.Code.Domain == "game" && (m == EnumBlockMaterial.Soil || m == EnumBlockMaterial.Sand || m == EnumBlockMaterial.Gravel || m == EnumBlockMaterial.Stone);
                on[i] = m == EnumBlockMaterial.Plant || m == EnumBlockMaterial.Snow;
                if (b.Code.Domain != "game" || !b.Code.Path.StartsWith("rock-", System.StringComparison.Ordinal)) continue;
                rock[i] = true;
                sandOf[i] = sapi.World.GetBlock(new AssetLocation("game:sand-" + b.Code.Path.Substring(5)))?.Id ?? 0;
                gravelOf[i] = sapi.World.GetBlock(new AssetLocation("game:gravel-" + b.Code.Path.Substring(5)))?.Id ?? 0;
            }
            onBed = on; isRock = rock;
            System.Threading.Volatile.Write(ref bedable, bed);   // last, with a release: the others are there once this is (also on ARM64)
        }

        /// <summary>
        /// The beds of the dry washes (<see cref="TerrainModel.Column.Wash"/>), after vanilla's block layers: the top two blocks become the
        /// local rock's sand and gravel, in bars and patches some blocks long. The soil pass leaves such ground alone, and little grows on it.
        /// </summary>
        void LayWashes(IWorldChunk[] chunks, IMapChunk mapChunk, int bx0, int bz0)
        {
            var map = mapChunk.GetModdata(WashKey);
            if (map == null) return;
            mapChunk.RemoveModdata(WashKey);
            if (System.Threading.Volatile.Read(ref bedable) == null) lock (river) if (bedable == null) FindBedBlocks();
            var terrain = mapChunk.WorldGenTerrainHeightMap;
            var topRock = mapChunk.TopRockIdMap;
            int maxY = chunks.Length * 32 - 1;
            long laid = 0;
            for (int i2 = 0; i2 < 1024; i2++)
            {
                if (!HalfMap.Get(map, i2)) continue;
                int y = terrain[i2], lx = i2 & 31, lz = i2 >> 5;
                if (y < 3 || y + 3 > maxY || !Is(bedable, Solid(chunks, y, lx, lz))) continue;
                int rock = 0;
                for (int k = 0; k < 12 && rock == 0 && y - k > 1; k++) { int id = Solid(chunks, y - k, lx, lz); if (Is(isRock, id)) rock = id; }
                if (rock == 0 && topRock != null && Is(isRock, topRock[i2])) rock = topRock[i2];
                if (rock == 0) continue;
                int x = bx0 + lx, z = bz0 + lz;
                bool gravel = SoilPass.Noise(x, z, 0xD1, 7) + 0.5 * SoilPass.Noise(x, z, 0xD2, 2) > -0.1;
                int bed = gravel ? gravelOf[rock] : sandOf[rock];
                if (bed == 0) bed = gravel ? sandOf[rock] : gravelOf[rock];
                if (bed == 0) continue;
                for (int k = 0; k < 2; k++)
                    if (Is(bedable, Solid(chunks, y - k, lx, lz))) chunks[(y - k) / 32].Data.SetBlockUnsafe((((y - k) % 32) * 32 + lz) * 32 + lx, bed);
                for (int k = 1; k <= 3 && Is(onBed, Solid(chunks, y + k, lx, lz)); k++)
                    chunks[(y + k) / 32].Data.SetBlockUnsafe((((y + k) % 32) * 32 + lz) * 32 + lx, 0);
                laid++;
            }
            System.Threading.Interlocked.Add(ref WashColumns, laid);
        }

        static bool Is(bool[] of, int id) => id > 0 && id < of.Length && of[id];

        static int Solid(IWorldChunk[] chunks, int y, int lx, int lz) => chunks[y / 32].Data.GetBlockIdUnsafe(((y % 32) * 32 + lz) * 32 + lx);

        /// <summary>
        /// Where running water steps down to the next water column downstream: the upper column and the lower one turn to
        /// white water, and where the step is <see cref="FallHalves"/> or more the lower column gets a falling column up
        /// to the upper one's surface (<paramref name="lip"/>, −1 for none). Water near a mapped waterfall or rapids is
        /// white water too.
        /// </summary>
        void FindDrops(TerrainModel.Column[] col, byte[] mark, int[] lip, sbyte[] fallDir, int bx0, int bz0)
        {
            var points = pointCand.Value;
            if (model.Points != null) model.Points.Candidates(bx0 - 9, bz0 - 9, bx0 + 41, bz0 + 41, points);
            else points.Clear();
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    int i2 = lz * 32 + lx;
                    mark[i2] = 0; lip[i2] = -1; fallDir[i2] = -1;
                    var c = col[At(lx, lz)];
                    if (c.WaterTop <= c.Top || c.Salt) continue;
                    int s = Surface2(c);
                    for (int d = 0; d < 8; d++)
                    {
                        var n = col[At(lx + StepX[d], lz + StepZ[d])];
                        if (n.WaterTop <= n.Top) continue;
                        int sn = Surface2(n);
                        // this column runs down onto its neighbour: white water at the top of the step
                        if (c.Flow >= 0 && Downstream(c.Flow, d) && s > sn) mark[i2] |= MarkRapid;
                        // the neighbour runs down onto this column: white water at the foot, and a fall when the step is high
                        if (n.Flow >= 0 && !n.Salt && Downstream(n.Flow, (d + 4) & 7) && sn > s)
                        {
                            mark[i2] |= MarkRapid;
                            if (fallDir[i2] < 0) fallDir[i2] = n.Flow;
                            if (sn - s >= FallHalves && n.WaterTop > lip[i2]) lip[i2] = n.WaterTop;
                        }
                    }
                    if (points.Count > 0 && (mark[i2] & MarkRapid) == 0 && c.Flow >= 0
                        && model.Points.Near(bx0 + lx + 0.5, bz0 + lz + 0.5, points))
                        mark[i2] |= MarkRapid;
                }
            }
        }

        /// <summary>Whether neighbour direction d is downstream of flow f: the same way, or one of the two next to it.</summary>
        static bool Downstream(int f, int d)
        {
            int diff = (d - f + 8) & 7;
            return diff == 0 || diff == 1 || diff == 7;
        }
    }
}
