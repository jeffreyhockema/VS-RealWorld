using System;
using System.Collections.Generic;
using System.Threading;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// The real rock (<c>.rwg</c> files, docs/FORMAT.md "Geology"; tools/baker/geology.py): the geologic map's unit at
    /// each place, as a Vintage Story rock, from the surface down to <see cref="DepthBlocks"/> blocks (the world setting
    /// "Real rock depth", realworldRealRockDepth, default 100; 0 leaves vanilla's strata everywhere), vanilla's rock layers below. It runs in the terrain pass right after vanilla's
    /// rock strata (GenRockStrataNew) and before the caves and the soil (GenBlockLayers), so everything laid later (the
    /// soil's top rock, sand and gravel, the slabs, loose stones, ore hosts) follows the real rock as it would vanilla's.
    /// The units' edges are moved by smooth noise (up to <see cref="JitterBlocks"/> blocks), so they do not follow the
    /// 30 m samples in straight lines, and the depth varies a little. Only rock blocks are changed. Where the files have no
    /// data (class 0) vanilla's strata stay.
    /// </summary>
    public sealed class RockPass
    {
        /// <summary>The default real-rock depth (blocks), for worlds whose settings do not say.</summary>
        public const int DefaultDepthBlocks = 100;
        /// <summary>How deep (blocks under the terrain's surface) the real rock goes, give or take <see cref="wobble"/>.</summary>
        public readonly int DepthBlocks;
        /// <summary>How much the depth varies (blocks): 8, less for a shallow depth so the real rock never ends above ground.</summary>
        readonly int wobble;
        /// <summary>How far (blocks) the units' edges move: a broad and a fine octave.</summary>
        public const int JitterBlocks = 16;
        const int Pad = JitterBlocks;
        const int Side = 32 + 2 * Pad;

        readonly TerrainModel model;
        readonly VegetationMap map;
        /// <summary>Class id → rock block id (0: none, leave vanilla's).</summary>
        readonly int[] classBlock = new int[256];
        /// <summary>Per block id: a rock that the real rock replaces.</summary>
        readonly bool[] rock;
        public long Columns, Blocks;

        public RockPass(ICoreServerAPI sapi, TerrainModel model, VegetationMap map, int depthBlocks, Action<string> warn)
        {
            this.model = model;
            DepthBlocks = Math.Max(0, depthBlocks);
            wobble = Math.Min(8, DepthBlocks / 4);
            this.map = map;
            var missing = new List<string>();
            foreach (var kv in map.Names)
            {
                if (kv.Key <= 0 || kv.Key > 255 || string.IsNullOrEmpty(kv.Value)) continue;
                var b = sapi.World.GetBlock(new AssetLocation("game:rock-" + kv.Value));
                if (b == null || b.Id == 0) { missing.Add(kv.Value); continue; }
                classBlock[kv.Key] = b.Id;
            }
            if (missing.Count > 0) warn?.Invoke("Real World: no rock block for the geologic classes " + string.Join(", ", missing) + "; vanilla's rock stays there.");
            var blocks = sapi.World.Blocks;
            rock = new bool[blocks.Count];
            for (int i = 0; i < blocks.Count; i++)
            {
                var b = blocks[i];
                if (b == null || b.Id == 0 || b.BlockMaterial != EnumBlockMaterial.Stone) continue;
                rock[i] = b.Code?.Domain == "game" && b.Code.Path.StartsWith("rock-", StringComparison.Ordinal) && b.Variant?["rock"] != null;
            }
        }

        sealed class Grid
        {
            public int Cx = int.MinValue, Cz = int.MinValue;
            public bool Any;
            public readonly byte[] Raw = new byte[Side * Side];
            public readonly byte[] Class = new byte[32 * 32];
        }
        readonly ThreadLocal<Grid> grids = new ThreadLocal<Grid>(() => new Grid());

        Grid GridOf(int cx, int cz)
        {
            var g = grids.Value;
            if (g.Cx == cx && g.Cz == cz) return g;
            // marked as this chunk's only once filled: a throw midway must not leave a half-built grid cached
            g.Cx = g.Cz = int.MinValue;
            Fill(g, cx, cz);
            g.Cx = cx; g.Cz = cz;
            return g;
        }

        void Fill(Grid g, int cx, int cz)
        {
            int x0 = cx * 32 - Pad, z0 = cz * 32 - Pad;
            g.Any = map.AnyIn(x0, z0, x0 + Side, z0 + Side);
            if (!g.Any) { Array.Clear(g.Class); return; }
            // the chunk and a margin as wide as the noise moves the edges
            for (int j = 0; j < Side; j++)
                for (int i = 0; i < Side; i++)
                    g.Raw[j * Side + i] = map.ClassAt(x0 + i + 0.5, z0 + j + 0.5);
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    int x = cx * 32 + lx, z = cz * 32 + lz;
                    int dx = (int)Math.Round(12 * Noise(x, z, 32, 0x2F1) + 4 * Noise(x, z, 8, 0x2F2));
                    int dz = (int)Math.Round(12 * Noise(x, z, 32, 0x2F3) + 4 * Noise(x, z, 8, 0x2F4));
                    byte moved = g.Raw[(lz + Pad + dz) * Side + lx + Pad + dx];
                    // no data does not spread over data (the edge of the map, a hole in it)
                    g.Class[lz * 32 + lx] = moved != 0 ? moved : g.Raw[(lz + Pad) * Side + lx + Pad];
                }
            }
            return;
        }

        /// <summary>The geologic class at a block column, edges moved by the noise (0 where there is none).</summary>
        public byte At(int x, int z) => GridOf(x >> 5, z >> 5).Class[(z & 31) * 32 + (x & 31)];

        public void Place(IChunkColumnGenerateRequest request)
        {
            var chunks = request.Chunks;
            int cx = request.ChunkX, cz = request.ChunkZ;
            if (DepthBlocks <= 0) return;
            var g = GridOf(cx, cz);
            if (!g.Any) return;
            var heights = chunks[0].MapChunk.WorldGenTerrainHeightMap;
            int top = chunks.Length * 32 - 1;
            long cols = 0, n = 0;
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    int id = classBlock[g.Class[lz * 32 + lx]];
                    if (id == 0) continue;
                    int x = cx * 32 + lx, z = cz * 32 + lz;
                    int h = Math.Min(heights[lz * 32 + lx], top);
                    int bottom = Math.Max(1, h - DepthBlocks - (int)Math.Round(wobble * Noise(x, z, 24, 0x2F5)));
                    cols++;
                    for (int y = h; y >= bottom; y--)
                    {
                        var data = chunks[y >> 5].Data;
                        int idx = ((y & 31) * 32 + lz) * 32 + lx;
                        int b = data.GetBlockIdUnsafe(idx);
                        if (b == id || b <= 0 || b >= rock.Length || !rock[b]) continue;
                        data.SetBlockUnsafe(idx, id);
                        n++;
                    }
                }
            }
            Interlocked.Add(ref Columns, cols);
            Interlocked.Add(ref Blocks, n);
        }

        /// <summary>Smooth value noise in [-1, 1] (bilinear between hashed values every <paramref name="lattice"/> blocks).</summary>
        static double Noise(int x, int z, int lattice, int salt)
        {
            int ix = WorldgenHash.FloorDiv(x, lattice), iz = WorldgenHash.FloorDiv(z, lattice);
            double fx = (x - ix * lattice) / (double)lattice, fz = (z - iz * lattice) / (double)lattice;
            fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz);
            double a = Hash(ix, iz, salt), b = Hash(ix + 1, iz, salt), c = Hash(ix, iz + 1, salt), d = Hash(ix + 1, iz + 1, salt);
            return (a + (b - a) * fx) * (1 - fz) + (c + (d - c) * fx) * fz;
        }

        static double Hash(int x, int z, int salt)
        {
            unchecked
            {
                uint h = (uint)x * 0x8DA6B343u ^ (uint)z * 0xD8163841u ^ (uint)salt * 0xCB1AB31Fu;
                h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15;
                return h / (double)uint.MaxValue * 2 - 1;
            }
        }
    }
}
