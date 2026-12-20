using System;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// New land under a site being built. Most of a site's chunk columns are generated for it, and cutting a hill and its forest
    /// away again afterwards cost more than all the rest of the build (some 90 ms a column on the server's main thread and over a
    /// million light updates a zoo). So while a site builds, the world generator gives its new columns the site's ground at once:
    /// no tree or plant is put there (a patch modifier, as for roads), and after the vegetation pass, before the light is
    /// worked out, each column of the site is cut and filled. The build's own ground step still goes over every column and puts right
    /// what is left (a tree of a neighbour leaning in, snow). The margin keeps its own ground and plants, without trees.
    /// The height maps follow the new ground; climate, forest and geology maps are the land's own.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>The builder whose site is being built, read by the chunk thread. Its plan (frame, ground) stays as it is until the
        /// run has ended.</summary>
        static volatile ZooBuilder levelling;
        volatile ZooRecord levelArea;
        volatile bool levelFailed;
        /// <summary>The columns laid as they were made, and the time that took (for the log).</summary>
        int levelled; long levelTicks;

        public static void RegisterWorldgen(ICoreServerAPI api)
        {
            api.ModLoader.GetModSystem<GenVegetationAndPatches>()?.RegisterPatchModifier(new KeepSiteBare());
            // after the vegetation (vanilla's 0.5, Real World's 0.7), before the light of the same pass (0.95): the pack starts at 0.8
            api.Event.ChunkColumnGeneration(r => levelling?.LevelNew(r), EnumWorldGenPass.Vegetation, "standard");
        }

        void StartLevelling() { levelArea = record; levelFailed = false; levelled = 0; levelTicks = 0; levelling = this; }
        static void StopLevelling() => levelling = null;

        sealed class KeepSiteBare : IBlockPatchModifier
        {
            static bool In(ZooRecord r, int x, int z, int m) => r != null && x >= r.X1 - m && x <= r.X2 + m && z >= r.Z1 - m && z <= r.Z2 + m;

            public bool PreventPlacementAt(int x, int z, int category) =>
                levelling?.levelArea is { } r && (In(r, x, z, 0) || category == ModStdWorldGen.TreesHashCode && In(r, x, z, SiteMargin));

            public bool PreventPlacementBroadlyAt(int chunkX, int chunkZ)
            {
                const int cs = GlobalConstants.ChunkSize;
                return levelling?.levelArea is { } r && chunkX * cs <= r.X2 + SiteMargin && chunkX * cs + cs > r.X1 - SiteMargin && chunkZ * cs <= r.Z2 + SiteMargin && chunkZ * cs + cs > r.Z1 - SiteMargin;
            }

            public BlockPatchConfig GetPatchProviderAt(int chunkX, int chunkZ, ref EnumHandling handling) => null;
        }

        /// <summary>Real World's slab mark of a column (its HalfMap: one bit a column, read by its slab pass after this one), cleared.</summary>
        static void NoHalf(IMapChunk map, int i2)
        {
            var half = map.GetModdata("realworld:half");
            if (half == null || (half[i2 >> 3] & (1 << (i2 & 7))) == 0) return;
            half[i2 >> 3] &= (byte)~(1 << (i2 & 7));
            map.SetModdata("realworld:half", half);
        }

        /// <summary>The site's ground in a chunk column being generated (on the chunk thread).</summary>
        void LevelNew(IChunkColumnGenerateRequest request)
        {
            const int cs = GlobalConstants.ChunkSize;
            var r = levelArea;
            if (r == null || levelFailed) return;
            int x1 = Math.Max(r.X1, request.ChunkX * cs), x2 = Math.Min(r.X2, request.ChunkX * cs + cs - 1), z1 = Math.Max(r.Z1, request.ChunkZ * cs), z2 = Math.Min(r.Z2, request.ChunkZ * cs + cs - 1);
            if (x1 > x2 || z1 > z2) return;
            long t0 = System.Diagnostics.Stopwatch.GetTimestamp();
            try
            {
                var cells = new ColumnCells(request.Chunks);
                if (cells.Height == 0) return;
                var map = cells.Map;
                var p = new BlockPos(0);
                void Write(int x, int y, int z, int id, int old, bool wet)
                {
                    var ch = cells.Chunks[y >> 5]; int i = ColumnCells.Idx(x, y, z);
                    // (air by SetBlockAir: SetBlockUnsafe throws on a chunk that has no blocks at all)
                    if (id == 0) ch.Data.SetBlockAir(i); else { ch.Data.SetBlockUnsafe(i, id); ch.Empty = false; }
                    if (wet) ch.Data.SetFluid(i, 0);
                    if (old == 0) return;
                    ch.BreakAllDecorFast(api.World, p.Set(x, y, z), i, false);
                    ch.LightPositions?.Remove(i);
                }
                int high = 0;
                for (int x = x1; x <= x2; x++)
                    for (int z = z1; z <= z2; z++)
                    {
                        var (u, v) = frame.Cell(x, z);
                        LayGround(cells, x, z, u, v, Write);
                        int top = siteY0 + gH[u, v], i2 = (z - request.ChunkZ * cs) * cs + x - request.ChunkX * cs;
                        map.WorldGenTerrainHeightMap[i2] = map.RainHeightMap[i2] = (ushort)top;
                        NoHalf(map, i2);
                        high = Math.Max(high, top + 1);
                    }
                // the light pass takes all above YMax (one past the highest block) for open sky
                if (map.YMax <= high) map.YMax = (ushort)(high + 1);
                // a ruin's chest, say: its block is gone
                for (int cy = Math.Max(0, siteY0 / cs - 1); cy < cells.Chunks.Length; cy++)
                    if (cells.Chunks[cy].BlockEntities is { Count: > 0 } bes)
                        foreach (var q in bes.Keys.ToList())
                            if (q.X >= x1 && q.X <= x2 && q.Z >= z1 && q.Z <= z2 && q.Y >= siteY0 - 3) bes.Remove(q);
                levelled++; levelTicks += System.Diagnostics.Stopwatch.GetTimestamp() - t0;
            }
            catch (Exception e)
            {
                levelFailed = true;   // the ground steps do it
                api.Logger.Error("[{0}] the site's ground could not be laid as its land is made, so the build takes longer: {1}", KindCode, e);
            }
        }
    }
}
