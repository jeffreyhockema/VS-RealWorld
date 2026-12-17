using System;
using System.Collections.Generic;
using System.Threading;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Roads and railways on the graded ground (<see cref="TerrainModel.ColumnAt"/>): in the terrain pass, after vanilla's
    /// soil (GenBlockLayers), each road column's top block becomes its surface (asphalt, concrete, paving, gravel, packed
    /// dirt, track ballast; grass tracks keep their grass) over a packed-dirt base. Railways are a bare ballast bed (decided
    /// 2026-12-08: the rails are long gone, and rail blocks could only run north-south or east-west). In the vegetation
    /// pass, vanilla's trees, shrubs and plants are kept off them (<see cref="IBlockPatchModifier"/>) and anything left
    /// standing on a road is cleared. Everything is worked out again from the road vectors, so nothing is carried between
    /// passes.
    /// </summary>
    public sealed class RoadPass : IBlockPatchModifier
    {
        /// <summary>How far past a road's edge trees and shrubs (blocks) and plant patches stay back.</summary>
        public const double TreeMargin = 1, PatchMargin = 0.5;
        /// <summary>
        /// Centuries without upkeep (decided 2026-12-04: worn but easy to follow): this share of a road's columns has
        /// broken up into grassy soil, by surface (asphalt, concrete, paving, gravel, dirt, grass, ballast), and a few
        /// more paved ones into loose gravel. Grass, flowers and shrubs grow on the soil, and now and then a tree.
        /// </summary>
        static readonly double[] SoilShare = { 0.12, 0.10, 0.15, 0.30, 0.45, 0, 0.10 }, GravelShare = { 0.06, 0.06, 0.05, 0, 0, 0, 0 };
        /// <summary>Of the broken-up columns, the share where a shrub, or a tree, may grow.</summary>
        public const double ShrubChance = 0.25, TreeChance = 0.03;
        /// <summary>Head height (blocks over a road's surface) kept clear of leaves and the like.</summary>
        const int ClearHead = 2;
        /// <summary>
        /// Streets stay easy to follow and to see from a hill (decided 2026-12-05: worn but clear). Trees keep this far
        /// (blocks) back from the edge of every road but tracks and railways, so the crowns of the stands beside a street
        /// do not close over it; between that and <see cref="StreetThinTo"/> only <see cref="StreetThinKeep"/> of the tree
        /// spots grow a tree. Leaves over a road column are cut back up to <see cref="ClearCanopy"/> blocks over its surface.
        /// </summary>
        public const double StreetTreeMargin = 3, StreetThinTo = 6, StreetThinKeep = 0.35;
        const int ClearCanopy = 7;
        const int ClearAbove = 6;

        readonly ICoreServerAPI sapi;
        readonly TerrainModel model;
        readonly int[] surfaceIds = new int[7];
        readonly Slabs slabs;
        readonly int[] wornSoil = new int[3];
        /// <summary>Per block id: leaves (cut back over roads), wood (a trunk: its tree keeps its crown).</summary>
        readonly bool[] leafy, woody;
        readonly int baseId, wornGravel, concreteId, plankNs, plankWe, postId, beamNs, beamWe;
        /// <summary>Bridge piers: every this many blocks along concrete (paved road) bridges, and timber (other) ones.</summary>
        public const double PierSpacingConcrete = 16, PierSpacingTimber = 8;
        /// <summary>Headroom (blocks) carved above a tunnel's floor.</summary>
        public const int TunnelHeadroom = 5, TunnelHeadroomRail = 6;
        readonly ThreadLocal<(long key, RoadSet set)> cache = new ThreadLocal<(long, RoadSet)>(() => (long.MinValue, new RoadSet()));

        public long Columns;

        public RoadPass(ICoreServerAPI sapi, TerrainModel model, Action<string> warn)
        {
            this.sapi = sapi;
            this.model = model;
            int Id(string code, string fallback = null)
            {
                var b = sapi.World.GetBlock(new AssetLocation(code));
                if ((b == null || b.Id == 0) && fallback != null) b = sapi.World.GetBlock(new AssetLocation(fallback));
                if (b == null || b.Id == 0) { warn?.Invoke($"Real World: road block {code} not found"); return 0; }
                return b.Id;
            }
            slabs = new Slabs(sapi.World);
            leafy = new bool[sapi.World.Blocks.Count];
            woody = new bool[sapi.World.Blocks.Count];
            foreach (var b in sapi.World.Blocks)
            {
                if (b == null || b.BlockId <= 0 || b.BlockId >= leafy.Length) continue;
                leafy[b.BlockId] = b.BlockMaterial == EnumBlockMaterial.Leaves;
                woody[b.BlockId] = b.BlockMaterial == EnumBlockMaterial.Wood;
            }
            surfaceIds[RoadLines.SurfaceAsphalt] = Id("realworld:roadsurface-asphalt");
            surfaceIds[RoadLines.SurfaceConcrete] = Id("realworld:roadsurface-concrete");
            surfaceIds[RoadLines.SurfacePaving] = Id("game:stonepathfullblock", "realworld:roadsurface-concrete");
            surfaceIds[RoadLines.SurfaceGravel] = Id("realworld:roadsurface-gravel");
            surfaceIds[RoadLines.SurfaceDirt] = Id("game:packeddirt");
            surfaceIds[RoadLines.SurfaceGrass] = 0;
            surfaceIds[RoadLines.SurfaceBallast] = Id("realworld:roadsurface-ballast");
            baseId = Id("game:packeddirt");
            wornSoil[0] = Id("game:soil-low-verysparse");
            wornSoil[1] = Id("game:soil-low-sparse");
            wornSoil[2] = Id("game:soil-medium-normal");
            wornGravel = Id("realworld:roadsurface-gravel");
            concreteId = Id("realworld:roadsurface-concrete");
            plankNs = Id("game:planks-aged-ns");
            plankWe = Id("game:planks-aged-we");
            postId = Id("game:log-placed-aged-ud");
            beamNs = Id("game:log-placed-aged-ns");
            beamWe = Id("game:log-placed-aged-we");
        }

        RoadSet CandidatesFor(int chunkX, int chunkZ)
        {
            long key = ((long)chunkX << 32) ^ (uint)chunkZ;
            var c = cache.Value;
            if (c.key != key)
            {
                model.Roads.Candidates(chunkX * 32 - 2, chunkZ * 32 - 2, chunkX * 32 + 34, chunkZ * 32 + 34, c.set);
                cache.Value = c = (key, c.set);
            }
            return c.set;
        }

        static int Index(int y, int lx, int lz) => ((y % 32) * 32 + lz) * 32 + lx;

        /// <summary>Terrain pass, after GenBlockLayers: the surfaces and rails, so the passes after see the road.</summary>
        public void PlaceSurfaces(IChunkColumnGenerateRequest request) => Apply(request, false);

        /// <summary>
        /// Vegetation pass, after vanilla's: the surfaces and rails again (deposits, ruins and forest floor may have gone over
        /// them since), and anything left standing on a road column of this chunk (a tree from a neighbour, a boulder) goes.
        /// </summary>
        public void ClearRoads(IChunkColumnGenerateRequest request) => Apply(request, true);

        void Apply(IChunkColumnGenerateRequest request, bool final)
        {
            int cx = request.ChunkX, cz = request.ChunkZ;
            var near = CandidatesFor(cx, cz);
            if (near.Count == 0) return;
            var chunks = request.Chunks;
            var mapChunk = chunks[0].MapChunk;
            ushort[] terrain = mapChunk.WorldGenTerrainHeightMap, rain = mapChunk.RainHeightMap;
            int maxY = chunks.Length * 32 - 2 - ClearAbove;
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    int bx = cx * 32 + lx, bz = cz * 32 + lz;
                    double x = bx + 0.5, z = bz + 0.5;
                    int i2 = lz * 32 + lx;
                    bool ground = model.Roads.Query(x, z, near, out var hit) && hit.Inside;
                    if (ground) Road(chunks, terrain, rain, lx, lz, i2, bx, bz, hit, final, maxY);
                    if (!final && model.Roads.Query(x, z, near, out var tun, RoadLines.Kind.Tunnel) && tun.Inside)
                        Tunnel(chunks, terrain, rain, lx, lz, i2, bx, bz, tun, maxY);
                    if (model.Roads.Query(x, z, near, out var br, RoadLines.Kind.Bridge) && br.Inside)
                        Bridge(chunks, terrain, rain, lx, lz, i2, bx, bz, br, ground, final, maxY);
                }
            }
        }

        void Road(IWorldChunk[] chunks, ushort[] terrain, ushort[] rain, int lx, int lz, int i2, int x, int z, RoadLines.Hit hit, bool final, int maxY)
        {
            int y = terrain[i2];
            // (below the sea's surface is the sea floor, but not in a basin below sea level that the sea does not reach)
            if (y < 2 || y > maxY || y < model.SeaLevel - 1 && !model.InBasin(x + 0.5, z + 0.5)) return;
            // a lake or wide river over the spot: no road was graded there (in the terrain pass the water is already in, so
            // the rain height shows it; later it may be a tree's)
            if (final ? model.WaterAreaAt(x + 0.5, z + 0.5) : rain[i2] != y) return;
            int id = SurfaceId(hit.Surface);
            int wear = Wear(x, z, hit.Surface);
            if (id != 0 && wear == 1) id = wornSoil[(int)(Hash(x, z, 3) * 3)];
            else if (id != 0 && wear == 2) id = wornGravel;
            if (id != 0)
            {
                Set(chunks, y, lx, lz, id);
                if (baseId != 0) Set(chunks, y - 1, lx, lz, baseId);   // (0: the block is missing, logged; never carve air)
            }
            // before vegetation, nothing on it (snow, vanilla's plants); after, the hard surface is kept clear at head
            // height, and the broken-up soil keeps what grew there (grass tracks keep their grass)
            int top = !final ? y + 1 : id == 0 || wear == 1 ? y : y + ClearHead;
            for (int yy = y + 1; yy <= top; yy++) Set(chunks, yy, lx, lz, 0);
            if (final && top > y && rain[i2] <= top) rain[i2] = (ushort)y;
            if (final && hit.Class < RoadLines.ClassTrack) TrimCanopy(chunks, rain, lx, lz, i2, y);
            if (!final) Interlocked.Increment(ref Columns);
        }

        /// <summary>
        /// Leaves hanging over a street column, up to <see cref="ClearCanopy"/> blocks over it, are cut back, so the street
        /// stays open to walk and to see along. Not where a trunk stands within two blocks (in this chunk): a young tree that
        /// grew on the broken-up road keeps its crown.
        /// </summary>
        void TrimCanopy(IWorldChunk[] chunks, ushort[] rain, int lx, int lz, int i2, int y)
        {
            for (int dz = -2; dz <= 2; dz++)
                for (int dx = -2; dx <= 2; dx++)
                {
                    int nx = lx + dx, nz = lz + dz;
                    if (nx < 0 || nz < 0 || nx > 31 || nz > 31) continue;
                    for (int yy = y; yy <= y + 3; yy++)
                    {
                        int id = Get(chunks, yy, nx, nz);
                        if (id > 0 && id < woody.Length && woody[id]) return;
                    }
                }
            bool cut = false;
            for (int yy = y + 1; yy <= y + ClearCanopy; yy++)
            {
                int id = Get(chunks, yy, lx, lz);
                if (id > 0 && id < leafy.Length && leafy[id]) { Set(chunks, yy, lx, lz, 0); cut = true; }
            }
            if (!cut || rain[i2] > y + ClearCanopy) return;
            int r = y;
            for (int yy = rain[i2]; yy > y; yy--)
                if (Get(chunks, yy, lx, lz) != 0) { r = yy; break; }
            rain[i2] = (ushort)r;
        }

        static int Get(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            int ci = y / 32;
            if (y < 0 || ci >= chunks.Length) return 0;
            return chunks[ci].Data.GetBlockIdUnsafe(Index(y, lx, lz));
        }

        /// <summary>
        /// A tunnel: bored through the ground from its floor (the road's height) up to the headroom, with the road's surface
        /// on the floor. Where a block of ground or less is left over the headroom, it is an open cut instead. Not under
        /// water (it would flood), and not where the ground is below the floor (it is a road there).
        /// </summary>
        void Tunnel(IWorldChunk[] chunks, ushort[] terrain, ushort[] rain, int lx, int lz, int i2, int x, int z, RoadLines.Hit hit, int maxY)
        {
            int top = terrain[i2];
            if (rain[i2] != top || top > maxY) return;
            int y = Math.Clamp(model.TopOf(model.Halves(hit.Z, model.InBasin(x + 0.5, z + 0.5)) & ~1), 2, maxY);
            if (y >= top) return;
            int head = y + (hit.Class == RoadLines.ClassRail ? TunnelHeadroomRail : TunnelHeadroom);
            bool open = head + 1 >= top;
            int carveTo = open ? top : head;
            for (int yy = y + 1; yy <= carveTo; yy++) Set(chunks, yy, lx, lz, 0);
            int id = SurfaceId(hit.Surface);
            if (id != 0) { Set(chunks, y, lx, lz, id); if (baseId != 0) Set(chunks, y - 1, lx, lz, baseId); }
            // a lined roof under soft ground (soil, gravel): the block above the headroom
            if (!open && IsPaved(hit) && concreteId != 0) Set(chunks, head + 1, lx, lz, concreteId);
            if (open) { terrain[i2] = (ushort)y; rain[i2] = (ushort)y; HalfMap.Clear(chunks[0].MapChunk, i2); }
            Interlocked.Increment(ref Columns);
        }

        static bool IsPaved(RoadLines.Hit hit) => hit.Surface <= RoadLines.SurfacePaving;

        /// <summary>A surface's block (RoadLines maps a bake's surfaces to its own ids; anything else is laid as gravel).</summary>
        int SurfaceId(byte surface) => surfaceIds[surface < surfaceIds.Length ? surface : RoadLines.SurfaceGravel];

        /// <summary>
        /// A bridge: a deck at the bridge's height (the road's surface over a concrete slab on paved roads, over aged planks
        /// otherwise), with a parapet (concrete) or a log rail along its edges (not on railways), and piers down to the ground
        /// or the bed every <see cref="PierSpacingConcrete"/> or <see cref="PierSpacingTimber"/> blocks. A pier never stands
        /// on a road below.
        /// </summary>
        void Bridge(IWorldChunk[] chunks, ushort[] terrain, ushort[] rain, int lx, int lz, int i2, int x, int z, RoadLines.Hit hit, bool roadBelow, bool final, int maxY)
        {
            // level, to the half block: a half deck is its surface block with a slab of it on top
            int d2 = model.DeckHalves(hit, model.InBasin(x + 0.5, z + 0.5));
            int y = model.TopOf(d2);
            int ground = terrain[i2];
            if (y < 3 || y > maxY) return;
            bool paved = IsPaved(hit) && hit.Class != RoadLines.ClassRail;
            int slab = paved ? concreteId : hit.EastWest ? plankWe : plankNs;
            int surf = SurfaceId(hit.Surface);
            if (surf == 0) surf = slab;
            Set(chunks, y, lx, lz, surf, clearFluid: true);
            if (y - 1 > ground) Set(chunks, y - 1, lx, lz, slab, clearFluid: true);
            // along the sides only: not across the ends, where the road goes on
            bool rails = hit.Class != RoadLines.ClassRail && hit.HalfWidth >= 1.6 && hit.D > hit.HalfWidth - 1 && !hit.AtWayEnd;
            int railing = rails ? (paved ? concreteId : hit.EastWest ? beamWe : beamNs) : 0;
            int clear = final ? ClearAbove : 3;
            for (int yy = y + 1; yy <= y + clear; yy++) Set(chunks, yy, lx, lz, 0, clearFluid: true);
            // a half deck: a slab of its surface on top
            int over = railing != 0 ? railing : (d2 & 1) != 0 ? slabs.Of(surf) : 0;
            if (over != 0) Set(chunks, y + 1, lx, lz, over);
            if (!final)
            {
                double spacing = paved ? PierSpacingConcrete : PierSpacingTimber;
                if (!roadBelow && hit.Along % spacing < 1.0 && y - 2 > ground)
                {
                    int pier = paved ? concreteId : postId;
                    if (pier != 0) for (int yy = Math.Max(1, ground + 1); yy <= y - 2; yy++) Set(chunks, yy, lx, lz, pier, clearFluid: true);
                }
                Interlocked.Increment(ref Columns);
            }
            int topY = y + (over != 0 ? 1 : 0);
            if (rain[i2] < topY || final && rain[i2] <= y + clear) rain[i2] = (ushort)topY;
            // the light pass fills everything above YMax's chunk with sunlight: a deck over the terrain's top must raise
            // it, or the deck casts no shadow on the water or valley under it
            var mapChunk = chunks[0].MapChunk;
            // (YMax is one past the highest block, as TerrainPass and Pads set it)
            if (topY + 1 > mapChunk.YMax) mapChunk.YMax = (ushort)(topY + 1);
        }

        static void Set(IWorldChunk[] chunks, int y, int lx, int lz, int id, bool clearFluid = false)
        {
            int ci = y / 32;
            if (y < 0 || ci >= chunks.Length) return;
            var data = chunks[ci].Data;
            int idx = Index(y, lx, lz);
            // air through SetBlockAir: a chunk with no blocks that was stored and read back (as a neighbour's chunks are by
            // the vegetation pass) has a block layer with no data, and SetBlockUnsafe(idx, 0) on it throws; air there is
            // already air
            if (id == 0) data.SetBlockAir(idx);
            else data.SetBlockUnsafe(idx, id);
            if (clearFluid) data.SetFluid(idx, 0);
        }

        public bool PreventPlacementBroadlyAt(int chunkX, int chunkZ) => CandidatesFor(chunkX, chunkZ).Count > 0;

        public bool PreventPlacementAt(int x, int z, int category)
        {
            bool tree = category == ModStdWorldGen.TreesHashCode, shrub = category == ModStdWorldGen.ShrubsHashCode;
            var near = CandidatesFor(x >> 5, z >> 5);
            if (near.Count == 0) return false;
            // on the road itself only where it has broken up: plants there, and shrubs and trees now and then
            bool onGround = model.Roads.Query(x + 0.5, z + 0.5, near, out var hit);
            if (onGround && hit.Inside)
            {
                if (Wear(x, z, hit.Surface) != 1) return true;
                return tree ? Hash(x, z, 7) >= TreeChance : shrub && Hash(x, z, 8) >= ShrubChance;
            }
            // beside a road or under a bridge (without asking for the road on the ground twice)
            double margin = tree || shrub ? TreeMargin : PatchMargin;
            if (onGround && hit.D <= hit.HalfWidth + margin) return true;
            // trees stand back from streets and roads, so their crowns leave the road open to the sky
            if (tree && onGround && hit.Class < RoadLines.ClassTrack)
            {
                double beyond = hit.D - hit.HalfWidth;
                if (beyond <= StreetTreeMargin) return true;
                if (beyond <= StreetThinTo && Hash(x, z, 9) >= StreetThinKeep) return true;
            }
            return model.Roads.Query(x + 0.5, z + 0.5, near, out var br, RoadLines.Kind.Bridge) && br.D <= br.HalfWidth + margin;
        }

        /// <summary>How a road column has worn: 0 its surface, 1 broken up into soil, 2 loose gravel. Patchy: whole
        /// stretches of a few blocks break up together.</summary>
        public static int Wear(int x, int z, byte surface)
        {
            if (surface >= SoilShare.Length) return 0;
            double soil = SoilShare[surface], gravel = GravelShare[surface];
            if (soil + gravel <= 0) return 0;
            // clumps: a coarse value for 3-block cells, made ragged by a fine one
            double v = CoarseWeight * Hash(WorldgenHash.FloorDiv(x, 3), WorldgenHash.FloorDiv(z, 3), 1)
                + (1 - CoarseWeight) * Hash(x, z, 2);
            if (v > Above(soil)) return 1;
            if (v > Above(soil + gravel)) return 2;
            return 0;
        }

        const double CoarseWeight = 0.6;

        /// <summary>The value the clump mix (a sum of two uniform values) exceeds with probability p.</summary>
        static double Above(double p)
        {
            double a = CoarseWeight, b = 1 - CoarseWeight;
            return p <= b / (2 * a) ? 1 - Math.Sqrt(2 * a * b * p) : a + b / 2 - a * p;
        }

        static double Hash(int x, int z, int salt) => WorldgenHash.Unit(0, x, z, salt);

        public BlockPatchConfig GetPatchProviderAt(int chunkX, int chunkZ, ref EnumHandling handling) => null;
    }
}
