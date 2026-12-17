using System;
using System.Collections.Generic;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Which half-height block (assets/realworld/blocktypes/*slab.json) stands for a full ground block: soil keeps its
    /// fertility and grass, sand, gravel and rock their rock type, road surfaces their surface.
    /// </summary>
    public sealed class Slabs
    {
        readonly int[] slabOf, fullOf;
        public int Count { get; }

        static readonly (string full, string slab)[] Prefixes =
        {
            ("game:soil-", "soilslab-"), ("game:forestfloor-", "forestfloorslab-"), ("game:sandwavy-", "sandslab-"),
            ("game:sand-", "sandslab-"), ("game:gravel-", "gravelslab-"), ("game:rock-", "rockslab-"),
            ("realworld:roadsurface-", "roadslab-"), ("realworld:wetsand-", "wetsandslab-"),
        };
        static readonly (string full, string slab)[] Exact =
        {
            ("game:muddygravel", "muddygravelslab"), ("game:packeddirt", "packeddirtslab"),
            ("game:drypackeddirt", "drypackeddirtslab"), ("game:stonepathfullblock", "stonepathfullslab"),
        };

        public Slabs(IWorldAccessor world)
        {
            var blocks = world.Blocks;
            slabOf = new int[blocks.Count];
            fullOf = new int[blocks.Count];
            int n = 0;
            foreach (var b in blocks)
            {
                if (b?.Code == null || b.BlockId >= slabOf.Length) continue;
                string code = b.Code.ToString();
                string slab = null;
                foreach (var (full, s) in Exact)
                    if (code == full) slab = s;
                if (slab == null)
                    foreach (var (full, s) in Prefixes)
                        if (code.StartsWith(full, StringComparison.Ordinal)) { slab = s + code.Substring(full.Length); break; }
                if (slab == null) continue;
                var sb = world.GetBlock(new AssetLocation("realworld", slab));
                if (sb == null) continue;
                slabOf[b.BlockId] = sb.BlockId;
                // the full block a slab stands for (sand, not wavy sand)
                if (sb.BlockId < fullOf.Length && !code.StartsWith("game:sandwavy-", StringComparison.Ordinal)) fullOf[sb.BlockId] = b.BlockId;
                n++;
            }
            Count = n;
        }

        /// <summary>The slab for a full block, or 0 when it has none.</summary>
        public int Of(int blockId) => blockId >= 0 && blockId < slabOf.Length ? slabOf[blockId] : 0;

        /// <summary>The full block a slab stands for, or 0 when the block is not one of the slabs.</summary>
        public int FullOf(int slabId) => slabId >= 0 && slabId < fullOf.Length ? fullOf[slabId] : 0;
    }

    /// <summary>
    /// The last step of the vegetation pass: the columns the terrain pass marked (<see cref="HalfMap"/>) get a slab of their
    /// top block on top of it, so the ground stands at its real height to the half block. Grass, flowers and snow there
    /// are lifted onto the slab; under a tree's trunk or anything built the column keeps its full block.
    /// </summary>
    public sealed class SlabPass
    {
        readonly ICoreServerAPI sapi;
        readonly Slabs slabs;
        public long Placed, Lifted;
        /// <summary>Per block id: a coating (saltpeter) a slab replaces; a plant-like block a slab may lift (replaceable, a plant, or anything drawn lowered on a slab such as silver torch cactus and loose stones; no block entity, not liquid).</summary>
        readonly bool[] coating, liftable;

        public SlabPass(ICoreServerAPI sapi)
        {
            this.sapi = sapi;
            slabs = new Slabs(sapi.World);
            sapi.Logger.Notification("Real World: {0} ground blocks have half-height slabs.", slabs.Count);
            int n = sapi.World.Blocks.Count;
            coating = new bool[n]; liftable = new bool[n];
            for (int id = 1; id < n; id++)
            {
                var b = sapi.World.GetBlock(id);
                if (b == null) continue;
                coating[id] = b is Vintagestory.GameContent.BlockFullCoating;
                liftable[id] = !b.IsLiquid() && b.EntityClass == null && (b.Replaceable >= 5000 || b is Vintagestory.GameContent.BlockPlant || RealWorld.Blocks.TerrainSlabs.StandsOn(b));
            }
        }

        public void Place(IChunkColumnGenerateRequest request)
        {
            var chunks = request.Chunks;
            var mapChunk = chunks[0].MapChunk;
            var map = mapChunk.GetModdata(HalfMap.Key);
            if (map == null) return;
            mapChunk.RemoveModdata(HalfMap.Key);
            ushort[] terrain = mapChunk.WorldGenTerrainHeightMap, rain = mapChunk.RainHeightMap;
            int top = chunks.Length * 32 - 1;
            long placed = 0;
            for (int i2 = 0; i2 < 1024; i2++)
            {
                if (!HalfMap.Get(map, i2)) continue;
                int y = terrain[i2];
                if (y < 1 || y + 1 > top) continue;
                int lx = i2 & 31, lz = i2 >> 5;
                var below = chunks[y / 32].Data;
                int idx = ((y % 32) * 32 + lz) * 32 + lx;
                int slab = slabs.Of(below.GetBlockIdUnsafe(idx));
                if (slab == 0) continue;
                var data = chunks[(y + 1) / 32].Data;
                int above = (((y + 1) % 32) * 32 + lz) * 32 + lx;
                if (data.GetFluid(above) != 0) continue;
                int id = data.GetBlockIdUnsafe(above);
                // a coating (saltpeter) lying on the ground would stand full height above the slab: the slab replaces it
                if (id != 0 && !SaltpeterGuard.Off && id > 0 && id < coating.Length && coating[id]) { data.SetBlockUnsafe(above, 0); id = 0; }
                // grass, flowers, snow: lifted a block to stand on the slab (drawn half a block down there, see
                // Blocks.TerrainSlabs); where they can't be, or they are anything else (a trunk, a ruin), no slab
                if (id != 0 && !Lift(chunks, y + 1, lx, lz, top)) continue;
                data.SetBlockUnsafe(above, slab);
                if (rain[i2] < y + 1) rain[i2] = (ushort)(y + 1);
                placed++;
            }
            if (placed > 0) System.Threading.Interlocked.Add(ref Placed, placed);
        }

        /// <summary>
        /// Moves the plants standing at y (up to three high: tall grass, two-high flowers, snow) up a block onto the slab.
        /// Where there is no room the plants go instead. False (no slab) when anything there is not a plant, or has a
        /// block entity.
        /// </summary>
        bool Lift(IWorldChunk[] chunks, int y, int lx, int lz, int top)
        {
            int h = 0;
            while (h < 3 && y + h <= top)
            {
                int id = Get(chunks, y + h, lx, lz);
                if (id == 0) break;
                if (id < 0 || id >= liftable.Length || !liftable[id]) return false;
                h++;
            }
            bool room = h > 0 && y + h <= top && Get(chunks, y + h, lx, lz) == 0
                && chunks[(y + h) / 32].Data.GetFluid(Index(y + h, lx, lz)) == 0;
            if (room)
            {
                for (int k = h - 1; k >= 0; k--)
                    chunks[(y + k + 1) / 32].Data.SetBlockUnsafe(Index(y + k + 1, lx, lz), Get(chunks, y + k, lx, lz));
                System.Threading.Interlocked.Increment(ref Lifted);
            }
            else
                for (int k = 1; k < h; k++) chunks[(y + k) / 32].Data.SetBlockUnsafe(Index(y + k, lx, lz), 0);
            chunks[y / 32].Data.SetBlockUnsafe(Index(y, lx, lz), 0);
            return true;
        }

        static int Index(int y, int lx, int lz) => ((y % 32) * 32 + lz) * 32 + lx;
        static int Get(IWorldChunk[] chunks, int y, int lx, int lz) => chunks[y / 32].Data.GetBlockIdUnsafe(Index(y, lx, lz));
    }
}
