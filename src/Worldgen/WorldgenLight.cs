using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.Common;
using Vintagestory.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// A faster worldgen sunlight pass with the same result as vanilla's, bit for bit (docs/PLAN.md, "Worldgen sunlight").
    /// A Real World column is 47 chunks tall with real relief and 40 to 70 m trees, and vanilla's sunlight pass
    /// (GenLightSurvival: WorldAPI.SunFloodChunkColumnForWorldGen, then SunFloodChunkColumnNeighboursForWorldGen) walks the
    /// air from the top of the chunk holding the column's highest block down to the ground, then floods the light sideways
    /// into the shade (tens of thousands of steps per column under a tall forest's canopy), through interface calls and a
    /// lock for every read and write. It was the largest single cost of generating a column.
    ///
    /// These prefixes replace the two WorldAPI methods (only ever used by GenLightSurvival with the worldgen illuminator, never
    /// for block changes at run time) with vanilla's steps in vanilla's order, reading the chunk data directly:
    /// <list type="bullet">
    /// <item>Sunlight: chunk by chunk instead of column by column (each chunk's light layer sees its writes in the same order).
    /// A chunk with no light yet gets its layer built at once from the values vanilla would write; one that has light gets
    /// vanilla's writes one by one.</item>
    /// <item>SunlightFlood and the neighbour flood: vanilla's walks. A chunk under uniform light is skipped when none of its
    /// blocks can absorb a negative amount (no block there comes out brighter than a neighbour, so vanilla pushes nothing from
    /// it); a level of the neighbour flood likewise where both columns' chunks have the same uniform light: the sky above the
    /// ground and the dark below it, most of a 47-chunk column.</item>
    /// <item>The spread both floods end in (SpreadSunLightInColumn): the same stack, popped in the same order.</item>
    /// </list>
    /// During the column's own sunlight and flood each chunk's light is read from words decoded from its layer, and the writes
    /// are kept and put into the layer at the end (<see cref="ChunkState.Commit"/>): each value new to the palette is added where vanilla first wrote
    /// it, so the palette grows the same, in the same order, then the written blocks' bits are set, and the layer's lookup
    /// cache is left on vanilla's last value. Air is read from a bit mask of the block and fluid layers; any other block goes
    /// through vanilla's own GetLightAbsorptionAt with the position vanilla passes. The neighbour flood touches only a few
    /// blocks per chunk, so it reads the layers directly under their read lock (held over a run of reads instead of taken for
    /// each) and writes through vanilla's Set, as its neighbours' chunks may be written by another thread meanwhile. Anything unexpected (another chunk data
    /// type, an illuminator of another chunk size, a light layer in a state this does not model) runs vanilla's code.
    /// Only patched while a Real World world is loaded.
    /// </summary>
    public static class WorldgenLight
    {
        const string HarmonyId = "realworld.light";
        const int Size = 32, Area = Size * Size, Volume = Area * Size, Words = Volume / 32;
        static Harmony harmony;
        static ICoreServerAPI sapi;
        static ServerMain server;

        static AccessTools.FieldRef<ChunkIlluminator, ushort> fDefaultSun;
        static AccessTools.FieldRef<ChunkIlluminator, IList<Block>> fBlockTypes;
        static AccessTools.FieldRef<ChunkIlluminator, IChunkProvider> fProvider;
        static AccessTools.FieldRef<ChunkIlluminator, BlockPos> fTmpPos;
        static AccessTools.FieldRef<ChunkIlluminator, int> fChunkSize;
        static AccessTools.FieldRef<ChunkIlluminator, int> fMapSizeY;
        static AccessTools.FieldRef<ChunkDataLayer, int[][]> fDataBits;
        static AccessTools.FieldRef<ChunkDataLayer, int> fBitsize;
        static AccessTools.FieldRef<ChunkDataLayer, int> fCacheIndex;
        static AccessTools.FieldRef<ChunkDataLayer, int> fCacheValue;
        static AccessTools.FieldRef<ChunkData, ChunkDataPool> fPool;

        public static void Patch(ICoreServerAPI api, ILogger log)
        {
            if (harmony != null) return;
            try
            {
                server = api.World as ServerMain ?? throw new InvalidOperationException("the server world is not a ServerMain");
                sapi = api;
                fDefaultSun = AccessTools.FieldRefAccess<ChunkIlluminator, ushort>("defaultSunLight");
                fBlockTypes = AccessTools.FieldRefAccess<ChunkIlluminator, IList<Block>>("blockTypes");
                fProvider = AccessTools.FieldRefAccess<ChunkIlluminator, IChunkProvider>("chunkProvider");
                fTmpPos = AccessTools.FieldRefAccess<ChunkIlluminator, BlockPos>("tmpPosDimensionAware");
                fChunkSize = AccessTools.FieldRefAccess<ChunkIlluminator, int>("chunkSize");
                fMapSizeY = AccessTools.FieldRefAccess<ChunkIlluminator, int>("mapsizey");
                fDataBits = AccessTools.FieldRefAccess<ChunkDataLayer, int[][]>("dataBits");
                fBitsize = AccessTools.FieldRefAccess<ChunkDataLayer, int>("bitsize");
                fCacheIndex = AccessTools.FieldRefAccess<ChunkDataLayer, int>("setBlockIndexCached");
                fCacheValue = AccessTools.FieldRefAccess<ChunkDataLayer, int>("setBlockValueCached");
                fPool = AccessTools.FieldRefAccess<ChunkData, ChunkDataPool>("pool");
                var args = new[] { typeof(IWorldChunk[]), typeof(int), typeof(int) };
                var t = api.WorldManager.GetType();
                var column = AccessTools.Method(t, "SunFloodChunkColumnForWorldGen", args) ?? throw new MissingMethodException(t.FullName, "SunFloodChunkColumnForWorldGen");
                var neighbours = AccessTools.Method(t, "SunFloodChunkColumnNeighboursForWorldGen", args) ?? throw new MissingMethodException(t.FullName, "SunFloodChunkColumnNeighboursForWorldGen");
                harmony = new Harmony(HarmonyId);
                harmony.Patch(column, prefix: new HarmonyMethod(typeof(WorldgenLight), nameof(ColumnPrefix)));
                harmony.Patch(neighbours, prefix: new HarmonyMethod(typeof(WorldgenLight), nameof(NeighboursPrefix)));
            }
            catch (Exception e)
            {
                log.Warning("Real World: the faster worldgen sunlight could not be set up ({0}); new chunks are lit by vanilla's own pass.", e.Message);
                Unpatch();
            }
        }

        public static void Unpatch()
        {
            harmony?.UnpatchAll(HarmonyId);
            harmony = null;
            server = null;
            sapi = null;
        }

        static ChunkIlluminator Illuminator()
        {
            var il = server?.WorldMap?.chunkIlluminatorWorldGen;
            return il != null && fChunkSize(il) == Size ? il : null;
        }

        /// <summary>WorldAPI.SunFloodChunkColumnForWorldGen: the chunks above the highest block full of sunlight, then the sun
        /// down each column and the flood sideways from it.</summary>
        public static bool ColumnPrefix(IWorldChunk[] chunks, int chunkX, int chunkZ)
        {
            var il = Illuminator();
            if (il == null || chunks.Length != server.WorldMap.ChunkMapSizeY) return true;
            int top = chunks[0].MapChunk.YMax / Size;
            ushort sun = (ushort)server.SunBrightness;
            for (int i = top + 1; i < chunks.Length; i++)
            {
                chunks[i].Unpack();
                chunks[i].Lighting.FillWithSunlight(sun);
            }
            var session = Session.Get();
            try
            {
                var states = session.Column(chunks);
                if (!SunlightCore(il, chunks, states, chunkX, top, chunkZ, 0)) il.Sunlight(chunks, chunkX, top, chunkZ, 0);
                if (!SunlightFloodCore(il, chunks, states, chunkX, top, chunkZ)) il.SunlightFlood(chunks, chunkX, top, chunkZ);
            }
            finally { session.CommitAll(); }
            return false;
        }

        /// <summary>WorldAPI.SunFloodChunkColumnNeighboursForWorldGen: the same height as vanilla's (the highest of this column and
        /// its four neighbours, the world's top for a neighbour whose map chunk is not loaded), the flood across the borders.</summary>
        public static bool NeighboursPrefix(IWorldChunk[] chunks, int chunkX, int chunkZ)
        {
            var il = Illuminator();
            if (il == null) return true;
            var wm = sapi.WorldManager;
            int fallback = server.WorldMap.MapSizeY - 1;
            int ymax = chunks[0].MapChunk.YMax;
            ymax = Math.Max(ymax, wm.GetMapChunk(chunkX + 1, chunkZ)?.YMax ?? fallback);
            ymax = Math.Max(ymax, wm.GetMapChunk(chunkX - 1, chunkZ)?.YMax ?? fallback);
            ymax = Math.Max(ymax, wm.GetMapChunk(chunkX, chunkZ + 1)?.YMax ?? fallback);
            ymax = Math.Max(ymax, wm.GetMapChunk(chunkX, chunkZ - 1)?.YMax ?? fallback);
            return !NeighbourFlood(il, chunks, chunkX, ymax / Size, chunkZ, 0);
        }

        /// <summary>The chunk's data, if it is the plain ChunkData whose layers these methods read (always so on a server).</summary>
        static ChunkData DataOf(IWorldChunk chunk)
        {
            var d = chunk?.Data as ChunkData;
            return d != null && d.GetType() == typeof(ChunkData) ? d : null;
        }

        /// <summary>WorldChunk.GetLightAbsorptionAt: air (no block, no fluid) from the block list, anything else through vanilla.</summary>
        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        static int Absorption(ChunkState s, int index, BlockPos pos, IList<Block> blockTypes, int airAbsorption)
            => s.Air(index) ? airAbsorption : s.Chunk.GetLightAbsorptionAt(index, pos, blockTypes);

        /// <summary>ChunkData.GetSunlight, under the layer's read lock held by <paramref name="lk"/> (kept for the reads that
        /// follow on the same layer, instead of taken and dropped for each). The layer is read again each time, as a flood may
        /// have just created it.</summary>
        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        static int Sun(ChunkData d, int index, LightLock lk)
        {
            var l = d.lightLayer;
            if (l == null) return 0;
            lk.Hold(l);
            return l.GetUnsafe(index) & 31;
        }

        /// <summary>The same, read straight from the chunk's layers (the neighbour flood, which touches few blocks per chunk).</summary>
        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        static int Absorption(IWorldChunk chunk, ChunkDataLayer blocks, ChunkDataLayer fluids, int index, BlockPos pos, IList<Block> blockTypes, int airAbsorption)
        {
            int solid = blocks == null ? 0 : blocks.GetUnsafe_PaletteCheck(index);
            int fluid = fluids == null ? 0 : fluids.GetUnsafe_PaletteCheck(index);
            return (solid | fluid) == 0 ? airAbsorption : chunk.GetLightAbsorptionAt(index, pos, blockTypes);
        }

        // per block id: 1 if its light absorption can never be negative (LightAbsorption >= 0 and Block's own
        // GetLightAbsorption(chunk, pos), which returns it), 2 if it might be (an override such as chiseled blocks', or no block)
        // the table and the block list it was made for, swapped as one: two separate statics could pair one world's table with
        // another's list (a second world in the same process)
        sealed class SafeTable { public IList<Block> For; public sbyte[] Safe; }
        static volatile SafeTable absorptionSafe;

        static bool SafeBlock(IList<Block> blockTypes, sbyte[] safe, int id)
        {
            if ((uint)id >= (uint)safe.Length) return false;
            sbyte v = safe[id];
            if (v == 0)
            {
                Block block = blockTypes[id];
                var m = block?.GetType().GetMethod(nameof(Block.GetLightAbsorption), new[] { typeof(IWorldChunk), typeof(BlockPos) });
                v = safe[id] = (sbyte)(block != null && block.LightAbsorption >= 0 && m?.DeclaringType == typeof(Block) ? 1 : 2);
            }
            return v == 1;
        }

        static bool SafeLayer(ChunkDataLayer l, IList<Block> blockTypes, sbyte[] safe)
        {
            if (l == null || l.palette == null || fBitsize(l) == 0) return true;
            // every id the layer can hold is in its palette (unused entries are 0 or an old id: checking them only costs a skip)
            foreach (int id in l.palette) if (!SafeBlock(blockTypes, safe, id)) return false;
            return true;
        }

        /// <summary>True if no block of the chunk can absorb a negative amount of light: then no block comes out brighter than
        /// the light it was given, which is what makes a chunk of uniform light flood nothing.</summary>
        static bool NoNegativeAbsorption(ChunkData d, IList<Block> blockTypes)
        {
            var table = absorptionSafe;
            if (table == null || table.For != blockTypes || table.Safe.Length != blockTypes.Count)
                absorptionSafe = table = new SafeTable { For = blockTypes, Safe = new sbyte[blockTypes.Count] };
            var safe = table.Safe;
            // air (no block and no fluid) reads the absorption of block 0
            return SafeBlock(blockTypes, safe, 0) && SafeLayer(d.blocksLayer, blockTypes, safe) && SafeLayer(d.fluidsLayer, blockTypes, safe);
        }

        /// <summary>True if every block of the chunk has the same sunlight (given), read from the light layer's bits.</summary>
        static bool UniformSun(ChunkData d, out int sun)
        {
            sun = 0;
            var l = d.lightLayer;
            if (l == null) return true;
            // under the layer's read lock: a neighbour's chunk may be written by another thread meanwhile (see NeighbourFlood)
            l.readWriteLock.AcquireReadLock();
            try
            {
                if (l.palette == null) return true;
                int bits = fBitsize(l);
                if (bits == 0) return true;
                if (bits != 1) return false;
                var a = fDataBits(l)[0];
                int first = a[0];
                if (first != 0 && first != -1) return false;
                for (int n = 1; n < a.Length; n++) if (a[n] != first) return false;
                sun = l.palette[first == 0 ? 0 : 1] & 31;
                return true;
            }
            finally
            {
                l.readWriteLock.ReleaseReadLock();
            }
        }

        /// <summary>The same for a chunk state; false while the chunk has writes not yet in its layer (then it is simply walked).</summary>
        static bool UniformSun(ChunkState s, out int sun)
        {
            sun = 0;
            return !s.Pending && UniformSun(s.Data, out sun);
        }

        /// <summary>Uniform light that floods nothing: 0 or 1 (vanilla stops at once), or any level over blocks that cannot absorb
        /// a negative amount.</summary>
        static bool FloodsNothing(ChunkState s, IList<Block> blockTypes)
            => UniformSun(s, out int sun) && (sun <= 1 || NoNegativeAbsorption(s.Data, blockTypes));

        [ThreadStatic] static LayerBuilder builder;
        [ThreadStatic] static int[] columnSun;

        /// <summary>ChunkIlluminator.Sunlight, chunk by chunk. False (nothing changed but unpacking) if vanilla must do it.</summary>
        public static bool Sunlight(ChunkIlluminator il, IWorldChunk[] chunks, int chunkX, int chunkY, int chunkZ, int dim)
        {
            var session = Session.Get();
            try { return SunlightCore(il, chunks, session.Column(chunks), chunkX, chunkY, chunkZ, dim); }
            finally { session.CommitAll(); }
        }

        /// <summary>ChunkIlluminator.SunlightFlood. False (nothing changed but unpacking) if vanilla must do it.</summary>
        public static bool SunlightFlood(ChunkIlluminator il, IWorldChunk[] chunks, int chunkX, int chunkY, int chunkZ)
        {
            var session = Session.Get();
            try { return SunlightFloodCore(il, chunks, session.Column(chunks), chunkX, chunkY, chunkZ); }
            finally { session.CommitAll(); }
        }

        static bool SunlightCore(ChunkIlluminator il, IWorldChunk[] chunks, ColumnStates states, int chunkX, int chunkY, int chunkZ, int dim)
        {
            int last = chunks.Length - 1;
            if (chunkY != last) chunks[chunkY + 1].Unpack();
            for (int c = chunkY; c >= 0; c--) chunks[c].Unpack();
            for (int c = Math.Min(chunkY + 1, last); c >= 0; c--) if (DataOf(chunks[c]) == null) return false;
            int sky = fDefaultSun(il);
            // sunlight has 5 bits; anything else is not a light this builder knows
            if (sky > 31) return false;

            fTmpPos(il).SetDimension(dim);
            var blockTypes = fBlockTypes(il);
            int airAbsorption = blockTypes[0].LightAbsorption;
            var b = builder ??= new LayerBuilder();
            var sun = columnSun ??= new int[Area];
            // the light coming down into each column (x + 32 z): the bottom of the chunk above, or the sky at the top
            if (chunkY != last)
            {
                var above = DataOf(chunks[chunkY + 1]);
                for (int col = 0; col < Area; col++) sun[col] = above.GetSunlight(col);
            }
            else for (int col = 0; col < Area; col++) sun[col] = sky;

            var pos = new BlockPos(0, 0, 0, dim);
            int x0 = chunkX * Size, z0 = chunkZ * Size;
            int open = Area;
            for (int c = chunkY; c >= 0 && open > 0; c--)
            {
                var s = states[c];
                var d = s.Data;
                bool air = airAbsorption == 0 && s.AllAir();
                var layer = d.lightLayer;
                bool build = layer == null;
                if (build) b.Reset();
                // vanilla's order within one chunk: x, then z, then down the column; -1 marks a column whose light has stopped
                for (int i = 0; i < Size; i++)
                    for (int j = 0; j < Size; j++)
                    {
                        int col = j * Size + i;
                        int light = sun[col];
                        if (light < 0) continue;
                        int index = ((Size - 1) * Size + j) * Size + i;
                        if (air)
                        {
                            for (int y = Size - 1; y >= 0; y--, index -= Area)
                                if (build) b.Write(index, light); else layer.Set(index, (layer.GetUnsafe(index) & -32) | light);
                            continue;
                        }
                        pos.Set(x0 + i, c * Size + Size - 1, z0 + j);
                        for (int y = Size - 1; y >= 0; y--)
                        {
                            int absorption = Absorption(s, index, pos, blockTypes, airAbsorption);
                            if (build) b.Write(index, light); else layer.Set(index, (layer.GetUnsafe(index) & -32) | light);
                            index -= Area;
                            if (absorption > light) { light = -1; open--; break; }
                            light -= (ushort)absorption;
                            pos.Y--;
                        }
                        sun[col] = light;
                    }
                if (build) b.Commit(d);
            }
            return true;
        }

        static bool SunlightFloodCore(ChunkIlluminator il, IWorldChunk[] chunks, ColumnStates states, int chunkX, int chunkY, int chunkZ)
        {
            for (int c = chunkY; c >= 0; c--) chunks[c].Unpack();
            // the spread may reach any chunk of the column (those above were unpacked when they were filled with sunlight)
            for (int c = 0; c < chunks.Length; c++) if (DataOf(chunks[c]) == null) return false;
            var blockTypes = fBlockTypes(il);
            int airAbsorption = blockTypes[0].LightAbsorption;
            int dim = fTmpPos(il).dimension;
            var stack = new PosStack();
            var pos = new BlockPos(0, 0, 0, dim);
            var spreadPos = new BlockPos(0, 0, 0, dim);
            int x0 = chunkX * Size, z0 = chunkZ * Size;
            for (int c = chunkY; c >= 0; c--)
            {
                var s = states[c];
                if (FloodsNothing(s, blockTypes)) continue;
                for (int i = 0; i < Size; i++)
                {
                    // as vanilla: the position's y runs on from one z row to the next (only blocks that read it see it)
                    pos.Set(x0 + i, c * Size + Size, z0);
                    for (int j = 0; j < Size; j++)
                    {
                        int index = (Area + j) * Size + i;
                        pos.Z = z0 + j;
                        for (int y = Size - 1; y >= 0; y--)
                        {
                            index -= Area;
                            pos.Y--;
                            int light = (s.Read(index) & 31) - 1;
                            if (light <= 0) break;
                            light -= Absorption(s, index, pos, blockTypes, airAbsorption);
                            if (light > 0 && ((i < Size - 1 && (s.Read(index + 1) & 31) < light) || (j < Size - 1 && (s.Read(index + Size) & 31) < light)
                                || (i > 0 && (s.Read(index - 1) & 31) < light) || (j > 0 && (s.Read(index - Size) & 31) < light)))
                            {
                                stack.Push(i, c * Size + y, j);
                                if (stack.Count > 50) Spread(il, stack, states, x0, z0, blockTypes, airAbsorption, spreadPos);
                            }
                        }
                    }
                }
            }
            Spread(il, stack, states, x0, z0, blockTypes, airAbsorption, spreadPos);
            return true;
        }

        [ThreadStatic] static IWorldChunk[][] neighbourColumns;

        /// <summary>ChunkIlluminator.SunLightFloodNeighbourChunks with direct reads, skipping the chunk levels where nothing can
        /// cross. False (nothing changed) if vanilla must do it.</summary>
        public static bool NeighbourFlood(ChunkIlluminator il, IWorldChunk[] cur, int chunkX, int chunkY, int chunkZ, int dimension)
        {
            var provider = fProvider(il);
            var faces = BlockFacing.HORIZONTALS;
            var columns = neighbourColumns;
            if (columns == null || columns.Length < faces.Length) columns = neighbourColumns = new IWorldChunk[faces.Length][];
            // the neighbours' chunks as vanilla will find them (a lookup with no side effects), to check every data type first
            for (int f = 0; f < faces.Length; f++)
            {
                var col = columns[f];
                if (col == null || col.Length != cur.Length) col = columns[f] = new IWorldChunk[cur.Length];
                Array.Clear(col);
                for (int j = 0; j < cur.Length; j++)
                {
                    col[j] = provider.GetChunk(chunkX + faces[f].Normali.X, j + dimension * 1024, chunkZ + faces[f].Normali.Z);
                    if (col[j] == null) break;
                    if (DataOf(col[j]) == null || DataOf(cur[j]) == null)
                    {
                        for (int k = 0; k <= f; k++) Array.Clear(columns[k]);
                        return false;
                    }
                }
            }

            fTmpPos(il).SetDimension(dimension);
            var blockTypes = fBlockTypes(il);
            int airAbsorption = blockTypes[0].LightAbsorption;
            var stack = new PosStack();
            var stack2 = new PosStack();
            var curData = new ChunkData[cur.Length];
            var nbData = new ChunkData[cur.Length];
            var spreadPos = new BlockPos(0, 0, 0, dimension);
            int[] axes = new int[2];
            int[] p = new int[3];
            var pos = new BlockPos(0, 0, 0, dimension);
            int x0 = chunkX * Size, z0 = chunkZ * Size;
            var nLock = LightLock.Neighbour;
            var cLock = LightLock.Current;
            try
            {
                for (int f = 0; f < faces.Length; f++)
                {
                    BlockFacing face = faces[f];
                    var nb = columns[f];
                    bool full = true;
                    int x = face.Normali.X, z = face.Normali.Z;
                    for (int j = 0; j < cur.Length; j++)
                    {
                        if (nb[j] == null)
                        {
                            full = false;
                            if (j != 0) provider.Logger.Error("not full column loaded @{0} {1} {2}, lighting error will probably happen", chunkX, j, chunkZ);
                            break;
                        }
                        nb[j].Unpack();
                        cur[j].Unpack();
                    }
                    if (!full) continue;
                    for (int j = 0; j < cur.Length; j++)
                    {
                        curData[j] = DataOf(cur[j]);
                        nbData[j] = DataOf(nb[j]);
                    }
                    int yAxis = face.Normali.Y;
                    p[0] = (Size - 1) * Math.Max(0, x);
                    p[1] = (Size - 1) * Math.Max(0, yAxis);
                    p[2] = (Size - 1) * Math.Max(0, z);
                    int nx0 = (chunkX + x) * Size;
                    int n = 0;
                    if (x == 0) axes[n++] = 0;
                    if (yAxis == 0) axes[n++] = 1;
                    if (z == 0) axes[n++] = 2;
                    for (int c = chunkY; c >= 0; c--)
                    {
                        IWorldChunk nChunk = nb[c], cChunk = cur[c];
                        ChunkData nd = nbData[c], cd = curData[c];
                        // the same uniform light on both sides (the open sky above the ground, darkness below it): nothing crosses
                        // the border unless a block can absorb a negative amount
                        if (UniformSun(nd, out int ns) && UniformSun(cd, out int cs) && ns == cs && NoNegativeAbsorption(nd, blockTypes) && NoNegativeAbsorption(cd, blockTypes)) continue;
                        ChunkDataLayer nBlocks = nd.blocksLayer, nFluids = nd.fluidsLayer, cBlocks = cd.blocksLayer, cFluids = cd.fluidsLayer;
                        for (int a = Size - 1; a >= 0; a--)
                        {
                            p[axes[0]] = a;
                            for (int bb = Size - 1; bb >= 0; bb--)
                            {
                                p[axes[1]] = bb;
                                int index = (p[1] * Size + p[2]) * Size + p[0];
                                int nxl = GameMath.Mod(p[0] + x, Size);
                                int nzl = GameMath.Mod(p[2] + z, Size);
                                int nIndex = (p[1] * Size + nzl) * Size + nxl;
                                int nSun = Sun(nd, nIndex, nLock) - 1;
                                int cSun = Sun(cd, index, cLock) - 1;
                                pos.Set(x0 + p[0], c * Size + p[1], z0 + p[2]);
                                int cAbs = Absorption(cChunk, cBlocks, cFluids, index, pos, blockTypes, airAbsorption);
                                // as vanilla: the neighbour's position takes its z from the neighbour's x origin (only blocks that read it see it)
                                pos.Set(nx0 + nxl, c * Size + p[1], nx0 + nzl);
                                int nAbs = Absorption(nChunk, nBlocks, nFluids, nIndex, pos, blockTypes, airAbsorption);
                                int intoCur = nSun - nAbs;
                                int intoNb = cSun - cAbs;
                                if (intoNb > nSun)
                                {
                                    cLock.Release();
                                    SetSun(nd, nIndex, intoNb, nLock);
                                    // as vanilla: pushed with this column's x and z origin, spread through the neighbour's chunks
                                    stack2.Push(nxl, c * Size + p[1], nzl);
                                }
                                else if (intoCur > cSun)
                                {
                                    nLock.Release();
                                    SetSun(cd, index, intoCur, cLock);
                                    stack.Push(p[0], c * Size + p[1], p[2]);
                                }
                            }
                        }
                        nLock.Release();
                        cLock.Release();
                    }
                    if (stack2.Count > 0)
                    {
                        SpreadDirect(il, stack2, nb, nbData, x0, z0, blockTypes, airAbsorption, spreadPos, nLock);
                        for (int k = 0; k < nb.Length; k++) nb[k].MarkModified();
                    }
                    if (stack.Count > 0) SpreadDirect(il, stack, cur, curData, x0, z0, blockTypes, airAbsorption, spreadPos, cLock);
                }
            }
            finally
            {
                nLock.Release();
                cLock.Release();
                for (int f = 0; f < faces.Length; f++) Array.Clear(columns[f]);
            }
            return true;
        }

        /// <summary>ChunkData.SetSunlight, with the read lock <paramref name="lk"/> holds dropped first: vanilla's Set takes the
        /// layer's write lock, which would wait forever on a read lock held by this thread.</summary>
        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        static void SetSun(ChunkData d, int index, int sun, LightLock lk)
        {
            lk.Release();
            d.SetSunlight(index, sun);
        }

        /// <summary>
        /// The read lock of one light layer, held over a run of reads and dropped before every write, at the end of each chunk
        /// level and when the reads move to another layer. Vanilla takes ChunkDataLayer's lock (a spin lock, not reentrant for
        /// a writer) for each read and write; the neighbour flood writes into the neighbouring columns, which another worldgen
        /// thread, or the main thread just after a column is finished and loaded, may be writing at the same time.
        /// </summary>
        sealed class LightLock
        {
            [ThreadStatic] static LightLock neighbour, current;
            public static LightLock Neighbour => neighbour ??= new LightLock();
            public static LightLock Current => current ??= new LightLock();

            ChunkDataLayer held;

            [MethodImpl(MethodImplOptions.AggressiveInlining)]
            public void Hold(ChunkDataLayer l)
            {
                if (held == l) return;
                Release();
                l.readWriteLock.AcquireReadLock();
                held = l;
            }

            public void Release()
            {
                if (held == null) return;
                held.readWriteLock.ReleaseReadLock();
                held = null;
            }
        }

        /// <summary>
        /// ChunkIlluminator.SpreadSunLightInColumn with direct reads: each position taken off the stack gives its light, less its
        /// absorption and 1, to each of its six neighbours in the column that is darker, which then goes on the stack. The same
        /// stack order, so the same writes in the same order. Positions are kept as column-local x and z and the world y; x0 and
        /// z0 are the origin vanilla's positions carry (only blocks whose absorption depends on their position see it).
        /// </summary>
        static void SpreadDirect(ChunkIlluminator il, PosStack stack, IWorldChunk[] chunks, ChunkData[] data, int x0, int z0,
            IList<Block> blockTypes, int airAbsorption, BlockPos pos, LightLock lk)
        {
            int mapSizeY = fMapSizeY(il);
            var normals = BlockFacing.ALLNORMALI;
            while (stack.Count > 0)
            {
                int e = stack.Pop();
                int lx = e & 31, lz = e >> 5 & 31, y = e >> 10;
                int cy = y / Size;
                int index = (y % Size * Size + lz) * Size + lx;
                IWorldChunk chunk = chunks[cy];
                var d = data[cy];
                pos.Set(x0 + lx, y, z0 + lz);
                int light = Sun(d, index, lk) - Absorption(chunk, d.blocksLayer, d.fluidsLayer, index, pos, blockTypes, airAbsorption) - 1;
                if (light <= 0) continue;
                int current = cy;
                for (int i = 0; i < 6; i++)
                {
                    var v = normals[i];
                    int ny = y + v.Y, nx = lx + v.X, nz = lz + v.Z;
                    if (nx < 0 || ny < 0 || nz < 0 || nx >= Size || ny >= mapSizeY || nz >= Size) continue;
                    int ncy = ny / Size;
                    if (ncy != current)
                    {
                        lk.Release();
                        chunk = chunks[ncy];
                        chunk.Unpack();
                        d = data[ncy];
                        current = ncy;
                    }
                    int nIndex = (ny % Size * Size + nz) * Size + nx;
                    if (Sun(d, nIndex, lk) < light)
                    {
                        SetSun(d, nIndex, light, lk);
                        stack.Push(nx, ny, nz);
                    }
                }
            }
            lk.Release();
        }

        /// <summary>
        /// ChunkIlluminator.SpreadSunLightInColumn: each position taken off the stack gives its light, less its absorption and 1,
        /// to each of its six neighbours in the column that is darker, which then goes on the stack. The same stack order, so the
        /// same writes in the same order. Positions are kept as column-local x and z and the world y; x0 and z0 are the origin
        /// vanilla's positions carry (only blocks whose absorption depends on their position see it).
        /// </summary>
        static void Spread(ChunkIlluminator il, PosStack stack, ColumnStates states, int x0, int z0, IList<Block> blockTypes, int airAbsorption, BlockPos pos)
        {
            int mapSizeY = fMapSizeY(il);
            var normals = BlockFacing.ALLNORMALI;
            while (stack.Count > 0)
            {
                int e = stack.Pop();
                int lx = e & 31, lz = e >> 5 & 31, y = e >> 10;
                int cy = y / Size;
                int index = (y % Size * Size + lz) * Size + lx;
                var s = states[cy];
                pos.Set(x0 + lx, y, z0 + lz);
                int light = (s.Read(index) & 31) - Absorption(s, index, pos, blockTypes, airAbsorption) - 1;
                if (light <= 0) continue;
                int current = cy;
                for (int i = 0; i < 6; i++)
                {
                    var v = normals[i];
                    int ny = y + v.Y, nx = lx + v.X, nz = lz + v.Z;
                    if (nx < 0 || ny < 0 || nz < 0 || nx >= Size || ny >= mapSizeY || nz >= Size) continue;
                    int ncy = ny / Size;
                    if (ncy != current)
                    {
                        s = states[ncy];
                        s.Chunk.Unpack();
                        current = ncy;
                    }
                    int nIndex = (ny % Size * Size + nz) * Size + nx;
                    if ((s.Read(nIndex) & 31) < light)
                    {
                        s.Write(nIndex, light);
                        stack.Push(nx, ny, nz);
                    }
                }
            }
        }

        /// <summary>Vanilla's Stack&lt;BlockPos&gt; for positions in one column, without an object per position: last in, first out.</summary>
        sealed class PosStack
        {
            int[] items = new int[256];
            public int Count;

            [MethodImpl(MethodImplOptions.AggressiveInlining)]
            public void Push(int lx, int y, int lz)
            {
                if (Count == items.Length) Array.Resize(ref items, Count * 2);
                items[Count++] = lx | lz << 5 | y << 10;
            }

            [MethodImpl(MethodImplOptions.AggressiveInlining)]
            public int Pop() => items[--Count];
        }

        /// <summary>The chunk states of one column, made when first asked for.</summary>
        sealed class ColumnStates
        {
            Session session;
            IWorldChunk[] chunks;
            ChunkState[] states = new ChunkState[64];

            public void Reset(Session owner, IWorldChunk[] column)
            {
                session = owner;
                chunks = column;
                if (states.Length < column.Length) states = new ChunkState[column.Length];
                else Array.Clear(states);
            }

            public ChunkState this[int c]
            {
                [MethodImpl(MethodImplOptions.AggressiveInlining)]
                get => states[c] ?? (states[c] = session.Take(chunks[c]));
            }
        }

        /// <summary>The chunk states in use by one call on this thread; at the end every chunk's writes go into its layer.</summary>
        sealed class Session
        {
            [ThreadStatic] static Session current;
            readonly List<ChunkState> pool = new List<ChunkState>();
            readonly List<ColumnStates> columns = new List<ColumnStates>();
            int used, usedColumns;

            public static Session Get() => current ??= new Session();

            public ColumnStates Column(IWorldChunk[] chunks)
            {
                if (usedColumns == columns.Count) columns.Add(new ColumnStates());
                var c = columns[usedColumns++];
                c.Reset(this, chunks);
                return c;
            }

            public ChunkState Take(IWorldChunk chunk)
            {
                if (used == pool.Count) pool.Add(new ChunkState());
                var s = pool[used++];
                s.Reset(chunk, DataOf(chunk));
                return s;
            }

            public void CommitAll()
            {
                for (int i = 0; i < used; i++)
                {
                    pool[i].Commit();
                    pool[i].Release();
                }
                used = 0;
                for (int i = 0; i < usedColumns; i++) columns[i].Reset(this, Array.Empty<IWorldChunk>());
                usedColumns = 0;
            }
        }

        /// <summary>
        /// One chunk during a call: a bit mask of its air, and its light, read from words decoded from the layer and written
        /// here until <see cref="Commit"/> puts the writes into the layer as vanilla's writes one by one would have left it.
        /// A layer in a state this does not model (or whose palette would grow past 100 values, where vanilla starts cleaning
        /// it up) is written through instead, with vanilla's own per-block write.
        /// </summary>
        sealed class ChunkState
        {
            const int PaletteLimit = 100;
            public IWorldChunk Chunk;
            public ChunkData Data;

            readonly int[] air = new int[Words];
            bool airReady;

            int[] values;
            readonly int[] decoded = new int[Words / 32];
            readonly int[] written = new int[Words];
            readonly List<int> dirty = new List<int>();
            readonly List<int> addValue = new List<int>(), addIndex = new List<int>();
            int[] palette = new int[16];
            int paletteCount;
            bool lightReady, through, anyWrite;
            int lastIndex, lastValue, memoValue, memoIndex;
            ChunkDataLayer layer;

            /// <summary>Writes not yet in the layer.</summary>
            public bool Pending => anyWrite;

            public void Reset(IWorldChunk chunk, ChunkData data)
            {
                Chunk = chunk;
                Data = data;
                airReady = false;
                lightReady = false;
                anyWrite = false;
            }

            public void Release()
            {
                Chunk = null;
                Data = null;
                layer = null;
            }

            // ---- air

            [MethodImpl(MethodImplOptions.AggressiveInlining)]
            public bool Air(int index)
            {
                if (!airReady) MakeAir();
                return (air[index >> 5] >> (index & 31) & 1) != 0;
            }

            public bool AllAir()
            {
                if (!airReady) MakeAir();
                for (int w = 0; w < Words; w++) if (air[w] != -1) return false;
                return true;
            }

            void MakeAir()
            {
                airReady = true;
                Array.Fill(air, -1);
                Clear(Data.blocksLayer);
                Clear(Data.fluidsLayer);
            }

            /// <summary>Takes out of the air mask every block the layer gives a palette index other than 0 (or every block, if
            /// index 0 is not 0): those go through vanilla's GetLightAbsorptionAt.</summary>
            void Clear(ChunkDataLayer l)
            {
                // a layer with no palette or no bits reads 0 everywhere (ChunkDataLayer.GetUnsafe_PaletteCheck)
                if (l == null || l.palette == null) return;
                int bits = fBitsize(l);
                if (bits == 0) return;
                if (l.palette[0] != 0) { Array.Clear(air); return; }
                var planes = fDataBits(l);
                for (int k = 0; k < bits; k++)
                {
                    var a = planes[k];
                    for (int w = 0; w < Words; w++) air[w] &= ~a[w];
                }
            }

            // ---- light

            void StartLight()
            {
                lightReady = true;
                values ??= new int[Volume];
                Array.Clear(decoded);
                foreach (int w in dirty) written[w] = 0;
                dirty.Clear();
                addValue.Clear();
                addIndex.Clear();
                anyWrite = false;
                lastValue = 0;
                memoValue = int.MinValue;
                layer = Data.lightLayer;
                through = false;
                paletteCount = 1;
                palette[0] = 0;
                if (layer == null) return;
                int bits = fBitsize(layer);
                if (layer.palette == null)
                {
                    // an empty layer: vanilla's first value starts its palette
                    through = bits != 0;
                    return;
                }
                if (bits == 0 || layer.palette.Length == 1 || layer.paletteCount > PaletteLimit || layer.paletteCount > layer.palette.Length)
                {
                    through = true;
                    return;
                }
                paletteCount = layer.paletteCount;
                if (palette.Length < paletteCount) palette = new int[Math.Max(paletteCount, palette.Length * 2)];
                Array.Copy(layer.palette, palette, paletteCount);
            }

            /// <summary>The block's whole light value (sunlight in the low 5 bits), as ChunkDataLayer.Get gives it.</summary>
            [MethodImpl(MethodImplOptions.AggressiveInlining)]
            public int Read(int index)
            {
                if (!lightReady) StartLight();
                int w = index >> 5;
                if ((decoded[w >> 5] >> (w & 31) & 1) == 0) Decode(w);
                return values[index];
            }

            void Decode(int w)
            {
                decoded[w >> 5] |= 1 << (w & 31);
                int b0 = w << 5;
                var l = layer;
                int bits = l == null || l.palette == null ? 0 : fBitsize(l);
                if (bits == 0)
                {
                    Array.Clear(values, b0, 32);
                    return;
                }
                var planes = fDataBits(l);
                var pal = l.palette;
                for (int b = 0; b < 32; b++)
                {
                    int k = 0;
                    for (int p = 0; p < bits; p++) k |= (planes[p][w] >> b & 1) << p;
                    values[b0 + b] = pal[k];
                }
            }

            /// <summary>ChunkData.SetSunlight: the block's sunlight set, its block light kept.</summary>
            public void Write(int index, int sun)
            {
                int full = (Read(index) & -32) | sun;
                if (!through && full != 0 && IndexOf(full) < 0 && paletteCount >= PaletteLimit)
                {
                    // vanilla would soon tidy the palette: put what is kept into the layer and write through from here
                    Commit();
                    through = true;
                }
                values[index] = full;
                if (through)
                {
                    var l = Data.lightLayer;
                    if (l == null) Data.SetSunlight(index, sun);
                    else l.Set(index, (l.GetUnsafe(index) & -32) | sun);
                    layer = Data.lightLayer;
                    return;
                }
                int w = index >> 5;
                if (written[w] == 0) dirty.Add(w);
                written[w] |= 1 << (index & 31);
                anyWrite = true;
                if (full == 0) return;
                if (IndexOf(full) < 0)
                {
                    if (paletteCount == palette.Length) Array.Resize(ref palette, palette.Length * 2);
                    palette[paletteCount++] = full;
                    addValue.Add(full);
                    addIndex.Add(index);
                    memoValue = int.MinValue;
                }
                lastIndex = index;
                lastValue = full;
            }

            /// <summary>The palette index ChunkDataLayer.Set gives the value: 0 for 0, else its first entry after 0.</summary>
            int IndexOf(int value)
            {
                if (value == 0) return 0;
                if (value == memoValue) return memoIndex;
                for (int k = 1; k < paletteCount; k++)
                    if (palette[k] == value)
                    {
                        memoValue = value;
                        memoIndex = k;
                        return k;
                    }
                return -1;
            }

            /// <summary>Puts the kept writes into the layer: the new palette values added where vanilla first wrote them (the same
            /// palette, grown at the same points), the written blocks' bits, and the lookup cache on the last value written.</summary>
            public void Commit()
            {
                if (!lightReady || through || !anyWrite) return;
                var l = Data.lightLayer;
                if (l == null)
                {
                    // vanilla's first write to a chunk with no light makes its layer
                    l = new ChunkDataLayer(fPool(Data));
                    Data.lightLayer = l;
                }
                for (int i = 0; i < addValue.Count; i++) l.Set(addIndex[i], addValue[i]);
                // once under the layer's write lock, as vanilla's Set takes it for each write (the column is not yet handed to
                // the main thread, and no other worldgen pass reaches it now, but this costs one lock per chunk)
                l.readWriteLock.AcquireWriteLock();
                try
                {
                    int bits = l.palette == null ? 0 : fBitsize(l);
                    if (bits > 0)
                    {
                        var planes = fDataBits(l);
                        foreach (int w in dirty)
                        {
                            int mask = written[w], b0 = w << 5;
                            for (int p = 0; p < bits; p++) planes[p][w] &= ~mask;
                            for (int m = mask; m != 0; m &= m - 1)
                            {
                                int b = System.Numerics.BitOperations.TrailingZeroCount(m);
                                int k = IndexOf(values[b0 + b]);
                                for (int p = 0; k >> p != 0; p++) if ((k >> p & 1) != 0) planes[p][w] |= 1 << b;
                            }
                        }
                    }
                    if (lastValue != 0)
                    {
                        fCacheIndex(l) = IndexOf(lastValue);
                        fCacheValue(l) = lastValue;
                    }
                }
                finally
                {
                    l.readWriteLock.ReleaseWriteLock();
                }
                layer = l;
                foreach (int w in dirty) written[w] = 0;
                dirty.Clear();
                addValue.Clear();
                addIndex.Clear();
                anyWrite = false;
                lastValue = 0;
            }
        }

        /// <summary>
        /// Builds a chunk's new light layer from the values vanilla's Sunlight would write into it, in vanilla's order, when the
        /// chunk had no light layer: the palette gets each new value where vanilla first writes it (so the same palette, in the
        /// same order, grown at the same points), then the bits are set at once, then the last write repeated leaves the
        /// layer's lookup cache on the value vanilla's last write left it on.
        /// </summary>
        sealed class LayerBuilder
        {
            const int Planes = 5; // up to 31 sunlight values besides 0
            readonly int[][] planes = new int[Planes][];
            readonly int[] paletteIndex = new int[32];
            readonly int[] firstIndex = new int[32], firstValue = new int[32];
            int count, lastIndex, lastValue;
            bool written;

            public LayerBuilder()
            {
                for (int k = 0; k < Planes; k++) planes[k] = new int[Words];
            }

            public void Reset()
            {
                for (int k = 0; k < Planes; k++) Array.Clear(planes[k]);
                Array.Clear(paletteIndex);
                count = 0;
                lastValue = 0;
                written = false;
            }

            [MethodImpl(MethodImplOptions.AggressiveInlining)]
            public void Write(int index, int value)
            {
                written = true;
                // 0 is the palette's first entry: no bits
                if (value == 0) return;
                int p = paletteIndex[value];
                if (p == 0)
                {
                    p = paletteIndex[value] = ++count;
                    firstIndex[p] = index;
                    firstValue[p] = value;
                }
                int word = index >> 5, bit = 1 << (index & 31);
                for (int k = 0; p >> k != 0; k++) if ((p >> k & 1) != 0) planes[k][word] |= bit;
                lastIndex = index;
                lastValue = value;
            }

            public void Commit(ChunkData d)
            {
                if (!written) return;
                var layer = new ChunkDataLayer(fPool(d));
                for (int p = 1; p <= count; p++) layer.Set(firstIndex[p], firstValue[p]);
                if (count > 0)
                {
                    int bits = fBitsize(layer);
                    var data = fDataBits(layer);
                    for (int k = 0; k < bits; k++) Array.Copy(planes[k], data[k], planes[k].Length);
                    layer.Set(lastIndex, lastValue);
                }
                d.lightLayer = layer;
            }
        }
    }
}
