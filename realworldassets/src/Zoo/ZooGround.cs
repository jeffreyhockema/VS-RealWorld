using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>The site's ground, a chunk column a step: the plan's own ground inside the site, and the trees round it.</summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>How far under the build level the ground is filled down to the land (a site on a slope: its downhill side
        /// stands on the fill, so it may not stop short and leave the ground floating).</summary>
        const int SiteFillDepth = 200;
        /// <summary>The band round the site where trees are taken away, so no crown is left floating over a cut trunk.</summary>
        const int SiteMargin = 12;

        /// <summary>The ground steps of a planned site: every chunk column of it and its margin, nearest to its gate first.</summary>
        List<SiteStep> GroundSteps(ZooRecord r)
        {
            var steps = new List<(long d, SiteStep s)>();
            int cs = GlobalConstants.ChunkSize;
            var (gx, gz) = frame.W(site.GateU, site.GateV);
            int x1 = Math.Max(0, r.X1 - SiteMargin), z1 = Math.Max(0, r.Z1 - SiteMargin), x2 = Math.Min(api.WorldManager.MapSizeX - 1, r.X2 + SiteMargin), z2 = Math.Min(api.WorldManager.MapSizeZ - 1, r.Z2 + SiteMargin);
            for (int cx = x1 / cs; cx <= x2 / cs; cx++)
                for (int cz = z1 / cs; cz <= z2 / cs; cz++)
                {
                    int xa = Math.Max(x1, cx * cs), za = Math.Max(z1, cz * cs), xb = Math.Min(x2, cx * cs + cs - 1), zb = Math.Min(z2, cz * cs + cs - 1);
                    long dx = cx * cs + cs / 2 - gx, dz = cz * cs + cs / 2 - gz;
                    steps.Add((dx * dx + dz * dz, new SiteStep { Name = "ground", X0 = xa, Z0 = za, X1 = xb, Z1 = zb, Do = () => GroundColumn(xa, za, xb, zb) }));
                }
            steps.Sort((a, b) => a.d.CompareTo(b.d));
            return steps.ConvertAll(s => s.s);
        }

        /// <summary>The blocks of one chunk column as they stand, read straight from the chunks: a step looks at some hundred
        /// thousand cells, nearly all of them air, and writes only what is not yet as it should be.</summary>
        sealed class ColumnCells
        {
            public readonly IWorldChunk[] Chunks;
            public readonly int Height;
            public readonly IMapChunk Map;
            /// <summary>The chunks that never held a block (the chunk's own Empty flag is not kept while the world generator works).</summary>
            readonly bool[] air;

            public ColumnCells(IWorldChunk[] chunks)
            {
                Chunks = chunks;
                foreach (var ch in chunks) { if (ch == null) return; ch.Unpack_ReadOnly(); }
                Height = chunks.Length * GlobalConstants.ChunkSize;
                Map = chunks[0].MapChunk;
                air = Array.ConvertAll(chunks, ch => ch.Data is Vintagestory.Common.ChunkData d && d.blocksLayer?.palette == null && d.fluidsLayer?.palette == null);
            }

            public static ColumnCells Loaded(ICoreServerAPI api, int cx, int cz)
            {
                var chunks = new IWorldChunk[api.WorldManager.MapSizeY / GlobalConstants.ChunkSize];
                for (int cy = 0; cy < chunks.Length; cy++) chunks[cy] = api.WorldManager.GetChunk(cx, cy, cz);
                return new ColumnCells(chunks);
            }

            public static int Idx(int x, int y, int z) => ((y & 31) * 32 + (z & 31)) * 32 + (x & 31);
            public int Solid(int x, int y, int z) => Chunks[y >> 5].Data.GetBlockIdUnsafe(Idx(x, y, z));
            public int Fluid(int x, int y, int z) => Chunks[y >> 5].Data.GetFluid(Idx(x, y, z));
            /// <summary>The next height from y up whose chunk is not all air (the tips of wild trees stand far above all else).</summary>
            public int Up(int y) { while (y < Height && air[y >> 5]) y = (y >> 5) + 1 << 5; return y; }
        }

        /// <summary>Writes a step's blocks in two lots: those that change the light, and those that do not (a plant gone, stone for
        /// stone). Each block of the first lot is a job for the server's light thread, a few thousand a chunk column.</summary>
        sealed class ColumnWriter
        {
            readonly IWorldAccessor world;
            readonly IBulkBlockAccessor lit, plain;
            readonly BlockPos p = new(0);

            public ColumnWriter(ZooBuilder b)
            {
                world = b.api.World;
                lit = b.Bulk(true); plain = b.Bulk(false);
            }

            /// <summary>Sets a cell that holds another block or a fluid: the block, and no fluid.</summary>
            public void Set(int x, int y, int z, int id, int old, bool wet)
            {
                var a = world.Blocks[old]; var b = world.Blocks[id];
                var to = wet || a.LightAbsorption != b.LightAbsorption || a.LightHsv[2] > 0 || b.LightHsv[2] > 0 ? lit : plain;
                p.Set(x, y, z);
                to.SetBlock(id, p);
                if (wet) to.SetBlock(0, p, BlockLayersAccess.Fluid);
            }

            public void Commit() { plain.Commit(); lit.Commit(); }
        }

        void GroundColumn(int xa, int za, int xb, int zb)
        {
            var cells = ColumnCells.Loaded(api, xa / GlobalConstants.ChunkSize, za / GlobalConstants.ChunkSize);
            if (cells.Height == 0) return;   // not loaded
            var w = new ColumnWriter(this);
            for (int x = xa; x <= xb; x++)
                for (int z = za; z <= zb; z++)
                {
                    var (u, v) = frame.Cell(x, z);
                    if (InSite(u, v)) LayGround(cells, x, z, u, v, w.Set);
                    else ClearTrees(cells, w, x, z);
                }
            w.Commit();
        }

        delegate void CellWriter(int x, int y, int z, int id, int old, bool wet);

        /// <summary>One column of the site's ground: the plan's top and under-layers, the fill down to the land, and nothing above.
        /// For the steps of a build, and for new land as the world generator makes it (ZooLevel.cs).</summary>
        void LayGround(ColumnCells cells, int x, int z, int u, int v, CellWriter write)
        {
            void Want(int y, int id)
            {
                int old = cells.Solid(x, y, z); bool wet = cells.Fluid(x, y, z) != 0;
                if (old != id || wet) write(x, y, z, id, old, wet);
            }
            int top = siteY0 + gH[u, v];
            // below the habitat's under-layers the fill is granite: sand or gravel there (the coast, the desert, the subalpine)
            // would fall wherever the land under the site lies lower than the fill reaches, taking the exhibits with it
            Block under = gUnder[u, v], fill = B("game:rock-granite") ?? under, slab = gSlab?[u, v];
            // a bank's layers run level, with a slow wave
            var core = site.BankH[u, v] > 0 && site.Zones[site.ZoneOf[u, v]].Border is { } bz && bz.Core.Count > 1 ? bz.Core : null;
            int wave = core == null ? 0 : (int)(ZooSite.Noise.Smooth(u, v, 24, 145) * 3);
            Block Layer(int dy) => core == null || dy < 1 || dy == gH[u, v] && Hash01(u, v, 146) >= 0.55 ? null : B(core[(dy + wave) % core.Count], "border core");
            if (slab != null) Want(top + 1, slab.Id);
            for (int y = cells.Up(top + (slab != null ? 2 : 1)); y < cells.Height; y = cells.Up(y + 1))
            {
                int old = cells.Solid(x, y, z); bool wet = cells.Fluid(x, y, z) != 0;
                if (old == 0 && !wet) continue;
                write(x, y, z, 0, old, wet);
            }
            for (int y = top; y >= top - 3; y--) Want(y, (Layer(y - siteY0) ?? (y == top ? gTop[u, v] : under)).Id);
            for (int y = top - 4, floor = Math.Max(top - SiteFillDepth, 1); y >= floor; y--)
            {
                var b = Layer(y - siteY0);
                if (b == null)
                {
                    int there = cells.Solid(x, y, z);
                    if (there != 0 && api.World.Blocks[there].BlockMaterial is not (EnumBlockMaterial.Plant or EnumBlockMaterial.Wood or EnumBlockMaterial.Leaves))
                    {
                        if (y <= siteY0) break;   // the land
                        continue;
                    }
                    b = fill;
                }
                Want(y, b.Id);
            }
        }

        /// <summary>The margin round the site: its trees (logs and leaves) go, the ground stays as it is.</summary>
        void ClearTrees(ColumnCells cells, ColumnWriter w, int x, int z)
        {
            int terr = cells.Map.WorldGenTerrainHeightMap[(z & 31) * 32 + (x & 31)];
            for (int y = cells.Up(Math.Max(1, Math.Min(terr, siteY0) - 2)); y < cells.Height; y = cells.Up(y + 1))
            {
                int id = cells.Solid(x, y, z); bool wet = cells.Fluid(x, y, z) != 0;
                if (id == 0 || api.World.Blocks[id].BlockMaterial is not (EnumBlockMaterial.Wood or EnumBlockMaterial.Leaves)) continue;
                w.Set(x, y, z, 0, id, wet);
            }
        }

        /// <summary>Takes away what a site built in one chunk column: all above its ground, the water sunk into it, its animals.</summary>
        void ClearBox(int xa, int za, int xb, int zb, int y0, int h, bool fillPools)
        {
            var cells = ColumnCells.Loaded(api, xa / GlobalConstants.ChunkSize, za / GlobalConstants.ChunkSize);
            if (cells.Height == 0) return;
            var soil = B("game:soil-medium-none"); var turf = B("game:soil-medium-normal") ?? soil;
            var w = new ColumnWriter(this);
            for (int x = xa; x <= xb; x++)
                for (int z = za; z <= zb; z++)
                {
                    // the pools and ponds sunk into the ground: filled, or the flat ground keeps holes full of water
                    for (int y = Math.Max(0, y0 - 5); y <= y0 && fillPools && soil != null; y++)
                    {
                        if (cells.Fluid(x, y, z) != 0) w.Set(x, y, z, (y == y0 ? turf : soil).Id, cells.Solid(x, y, z), true);
                    }
                    for (int y = y0 + 1; y <= y0 + h && y < cells.Height; y++)
                    {
                        int old = cells.Solid(x, y, z); bool wet = cells.Fluid(x, y, z) != 0;
                        if (old != 0 || wet) w.Set(x, y, z, 0, old, wet);
                    }
                }
            w.Commit();
            // its animals: those of chunks loaded only now were out of reach when the command ran
            cleared += KillZooAnimals((xa, za, xb, zb));
        }
    }
}
