using System;
using System.Threading;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// The coast's own ground (<c>.rws</c> files, docs/FORMAT.md "Surface"; tools/baker/surface.py): open beach and dune
    /// sand, bare rock on sea cliffs and wave-cut shores and sea stacks, the grassy tops of sea stacks, and specks of
    /// surf the DEM took for land (<see cref="Awash"/>: <see cref="Terrain.TerrainModel.ColumnAt"/> puts the sea over
    /// them). In the terrain pass, after vanilla's soil (GenBlockLayers) and the running water, a sand column's soil
    /// becomes sand (at least <see cref="SandDepth"/> blocks of it) and a rock column's soil goes, leaving the rock under
    /// it; the grass on either goes with it. Next to rock the soil thins out over <see cref="TaperBlocks"/> blocks, so a
    /// slope's steps show stone under a skin of soil rather than a wall of dirt beside a wall of rock, and the classes'
    /// edges are moved a few blocks by smooth noise (<see cref="JitterBlocks"/>), so they do not run along the data's
    /// 10 m samples in straight lines. In the vegetation pass, no tree grows on any of them or within
    /// <see cref="TreeClearBlocks"/> blocks of one, and no shrub on one (<see cref="IBlockPatchModifier"/>), and
    /// <see cref="SurfaceResources"/> keeps the plant patches off sand and rock (shells, driftwood and loose stones still
    /// come). On the foreshore (<see cref="ShoreSand"/>, <see cref="ShoreRock"/>: near the sea and low), where the ground's
    /// top block lies between the sea's surface and high water (<see cref="TideBlocks"/>), the sand is wet
    /// (realworld:wetsand) and the rock gets barnacles and, here and there, a tide pool a block deep, now and then with a
    /// sea star in it: the tide's mark, fixed, since the game's sea does not move. Without the files nothing changes.
    /// </summary>
    public sealed class SurfacePass : IBlockPatchModifier
    {
        public const byte None = 0, Sand = 1, Rock = 2, RockTop = 3, Awash = 4, ShoreSand = 5, ShoreRock = 6;
        public static bool IsSand(byte c) => c == Sand || c == ShoreSand;
        public static bool IsRock(byte c) => c == Rock || c == ShoreRock;
        /// <summary>
        /// How high (blocks over the sea's top water block) the foreshore reaches: the sea's surface is mean sea level
        /// (docs/FORMAT.md "Sea level"), mean high water is about 1.2 m over it on this coast (NOAA, Newport) and spring
        /// tides and the swash a little more. Wet sand up to 1, the rock's marks up to 2 (the splash).
        /// </summary>
        public const int TideBlocks = 1, SplashBlocks = 2;
        /// <summary>
        /// A stack's top this low (blocks over the sea) is washed by the winter's waves and stays bare rock: on the open coast
        /// plants start some 8 to 10 m up. The bake calls every small sea rock's top <see cref="RockTop"/> (soil and grass),
        /// which made green mounds of the rocks awash off Cape Perpetua and Ecola.
        /// </summary>
        public const int WashedBlocks = 8;
        /// <summary>The class as it is placed: a stack's top within the waves' reach is foreshore rock.</summary>
        public static byte Washed(byte c, int blocksOverSea) => c == RockTop && blocksOverSea <= WashedBlocks ? ShoreRock : c;
        /// <summary>Shares of foreshore rock with barnacles on top, and with a tide pool.</summary>
        const double BarnacleShare = 0.35, PoolShare = 0.10, StarShare = 0.15;
        /// <summary>How far (blocks) the classes' edges move with the noise.</summary>
        public const int JitterBlocks = 4;
        /// <summary>Soil next to rock keeps at most (distance − 1) blocks, out to this distance.</summary>
        public const int TaperBlocks = 4;
        /// <summary>No tree this close (blocks) to sand, rock or a stack's top: a crown would hang over the beach.</summary>
        public const int TreeClearBlocks = 4;
        /// <summary>Margin of the per-chunk class grid: room for the taper and the tree clearance.</summary>
        const int Pad = 4;
        /// <summary>Blocks the foreshore's sand reaches over unclassed ground beside it (to the water's edge).</summary>
        const int ShoreReach = 2;
        /// <summary>Blocks from foreshore ground within which low unclassed ground is foreshore too (see <see cref="Place"/>).</summary>
        const int ForeshoreReach = 3;
        const int Side = 32 + 2 * Pad;
        const int Lattice = 8;

        /// <summary>
        /// The beach sand: vanilla's limestone sand. Sentinel-2 puts Oregon's dry beach sand at a red : green : blue of
        /// 1.24 : 1.19 : 1 (median over the beaches between Newport and Florence, 2026-12-07), and limestone sand's texture
        /// is 1.26 : 1.18 : 1 (granite 1.14 : 1.10 : 1, sandstone 1.80 : 1.47 : 1). The local rock's own sand would be black
        /// under the basalt headlands, but the beaches are drift sand from far up the coast, the same colour everywhere.
        /// </summary>
        public const string SandCode = "game:sand-limestone";
        /// <summary>Sand at least this deep (blocks), whatever the soil above the rock was.</summary>
        public const int SandDepth = 4;
        /// <summary>How deep (blocks) to look for the soil layers' bottom.</summary>
        const int MaxSoil = 16;

        readonly TerrainModel model;
        readonly VegetationMap map;
        readonly int sandId, wetSandId, saltId;
        readonly Block[] barnacles;
        readonly int[] stars;
        /// <summary>Per block id: loose ground (soil, gravel, sand, clay, peat) that sand or rock replaces; plants on top;
        /// stone.</summary>
        readonly bool[] soft, plant, stone;
        public long SandColumns, RockColumns, TaperedColumns, WetColumns, Pools, BarnacleFaces;

        public SurfacePass(ICoreServerAPI sapi, TerrainModel model, VegetationMap map, Action<string> warn)
        {
            this.model = model;
            this.map = map;
            var sand = sapi.World.GetBlock(new AssetLocation(SandCode));
            sandId = sand?.Id ?? 0;
            if (sandId == 0) warn?.Invoke($"Real World: {SandCode} does not exist; beaches keep their soil.");
            wetSandId = sapi.World.GetBlock(new AssetLocation("realworld:wetsand-limestone"))?.Id ?? 0;
            saltId = sapi.World.GetBlock(new AssetLocation("game:saltwater-still-7"))?.Id ?? 0;
            var bl = new System.Collections.Generic.List<Block>();
            for (int v = 1; v <= 4; v++)
            {
                var b = sapi.World.GetBlock(new AssetLocation($"game:aquatic-decor-barnacles-{v}"));
                if (b != null) bl.Add(b);
            }
            barnacles = bl.ToArray();
            var st = new System.Collections.Generic.List<int>();
            foreach (var c in new[] { "darkpurple", "cinnamon" })
            {
                var b = sapi.World.GetBlock(new AssetLocation($"game:seashell-seastar-{c}"));
                if (b != null) st.Add(b.Id);
            }
            stars = st.ToArray();
            if (wetSandId == 0 || saltId == 0 || barnacles.Length == 0)
                warn?.Invoke("Real World: the foreshore's blocks (wet sand, salt water, barnacles) are not all there; it stays plain.");
            var blocks = sapi.World.Blocks;
            soft = new bool[blocks.Count];
            plant = new bool[blocks.Count];
            stone = new bool[blocks.Count];
            for (int i = 0; i < blocks.Count; i++)
            {
                var b = blocks[i];
                if (b == null || b.Id == 0) continue;
                var m = b.BlockMaterial;
                soft[i] = m == EnumBlockMaterial.Soil || m == EnumBlockMaterial.Gravel || m == EnumBlockMaterial.Sand;
                plant[i] = m == EnumBlockMaterial.Plant || m == EnumBlockMaterial.Snow;
                stone[i] = m == EnumBlockMaterial.Stone;
            }
        }

        static int Index(int y, int lx, int lz) => ((y % 32) * 32 + lz) * 32 + lx;

        bool AnyInChunk(int cx, int cz) => map.AnyIn(cx * 32 - Pad - JitterBlocks, cz * 32 - Pad - JitterBlocks,
            cx * 32 + 32 + Pad + JitterBlocks, cz * 32 + 32 + Pad + JitterBlocks);

        /// <summary>One chunk's classes (with the noise applied) and the margin around it, for the calling thread.</summary>
        sealed class Grid
        {
            public int Cx = int.MinValue, Cz = int.MinValue;
            public bool Any;
            public byte[] Class = new byte[Side * Side], Spread = new byte[Side * Side];
            public readonly byte[] Raw = new byte[(Side + 2 * JitterBlocks) * (Side + 2 * JitterBlocks)];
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
            g.Any = AnyInChunk(cx, cz);
            if (!g.Any) { Array.Clear(g.Class); return; }
            int rs = Side + 2 * JitterBlocks, x0 = cx * 32 - Pad - JitterBlocks, z0 = cz * 32 - Pad - JitterBlocks;
            for (int j = 0; j < rs; j++)
                for (int i = 0; i < rs; i++)
                    g.Raw[j * rs + i] = map.ClassAt(x0 + i + 0.5, z0 + j + 0.5);
            for (int j = 0; j < Side; j++)
            {
                for (int i = 0; i < Side; i++)
                {
                    int x = cx * 32 - Pad + i, z = cz * 32 - Pad + j;
                    int dx = (int)Math.Round(JitterBlocks * Noise(x, z, 0x51)), dz = (int)Math.Round(JitterBlocks * Noise(x, z, 0xA3));
                    // the edges move only outwards over unclassed ground: a beach's sea side has no class, so its noise
                    // would otherwise pull the sea's "none" back over the sand and leave grass at the water
                    byte moved = g.Raw[(j + JitterBlocks + dz) * rs + i + JitterBlocks + dx];
                    g.Class[j * Side + i] = moved != None ? moved : g.Raw[(j + JitterBlocks) * rs + i + JitterBlocks];
                }
            }
            // the beach reaches the water: ground beside the foreshore's sand that the 10 m samples called sea (land flush
            // with the water, between two samples) is foreshore sand too. Under water nothing is changed (Place).
            var c = g.Class;
            var d = g.Spread;
            Array.Copy(c, d, c.Length);
            for (int j = ShoreReach; j < Side - ShoreReach; j++)
            {
                for (int i = ShoreReach; i < Side - ShoreReach; i++)
                {
                    if (c[j * Side + i] != None) continue;
                    for (int k = -ShoreReach; k <= ShoreReach && d[j * Side + i] == None; k++)
                        for (int l = -ShoreReach; l <= ShoreReach; l++)
                            if (c[(j + k) * Side + i + l] == ShoreSand) { d[j * Side + i] = ShoreSand; break; }
                }
            }
            g.Spread = c; g.Class = d;
            return;
        }

        /// <summary>Smooth value noise in [-1, 1] (bilinear between hashed values every <see cref="Lattice"/> blocks).</summary>
        static double Noise(int x, int z, int salt)
        {
            int ix = (int)Math.Floor(x / (double)Lattice), iz = (int)Math.Floor(z / (double)Lattice);
            double fx = (x - ix * Lattice) / (double)Lattice, fz = (z - iz * Lattice) / (double)Lattice;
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

        /// <summary>The surface class at a block column, edges moved by the noise (0 where there is none).</summary>
        public byte At(int x, int z)
        {
            var g = GridOf(x >> 5, z >> 5);
            return g.Class[((z & 31) + Pad) * Side + (x & 31) + Pad];
        }

        /// <summary>Blocks from column (lx, lz) of the grid's chunk to the nearest rock, up to <see cref="TaperBlocks"/>
        /// (0 when there is none that close).</summary>
        static int RockWithin(Grid g, int lx, int lz)
        {
            int best = 0;
            double bestD = double.MaxValue;
            for (int dz = -TaperBlocks; dz <= TaperBlocks; dz++)
            {
                int row = (lz + Pad + dz) * Side + lx + Pad;
                for (int dx = -TaperBlocks; dx <= TaperBlocks; dx++)
                {
                    byte c = g.Class[row + dx];
                    if (!IsRock(c)) continue;
                    double d = dx * dx + dz * dz;
                    if (d < bestD) { bestD = d; best = Math.Max(1, (int)Math.Round(Math.Sqrt(d))); }
                }
            }
            return best <= TaperBlocks ? best : 0;
        }

        /// <summary>Terrain pass, after vanilla's soil and the running water.</summary>
        public void Place(IChunkColumnGenerateRequest request)
        {
            int cx = request.ChunkX, cz = request.ChunkZ;
            var g = GridOf(cx, cz);
            if (!g.Any) return;
            var chunks = request.Chunks;
            var mapChunk = chunks[0].MapChunk;
            ushort[] terrain = mapChunk.WorldGenTerrainHeightMap, rain = mapChunk.RainHeightMap;
            int[] topRock = mapChunk.TopRockIdMap;
            int top = chunks.Length * 32 - 2;
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    byte s = g.Class[(lz + Pad) * Side + lx + Pad];
                    int near = s == None ? RockWithin(g, lx, lz) : 0;
                    int i2 = lz * 32 + lx;
                    int y = terrain[i2];
                    int sea = model.SeaLevel - 1;
                    // dry ground only: under the sea or a river the bed is vanilla's (sand and gravel there already)
                    if (y < 2 || y > top || rain[i2] != y || y < sea) continue;
                    s = Washed(s, y - sea);
                    // a small low rock cut off by the sea that no class reached, off a rocky shore
                    if (s == None && SurfaceIslets.Enabled && y - sea <= WashedBlocks && model.OnSeaRock(cx * 32 + lx + 0.5, cz * 32 + lz + 0.5)
                        && RockyShoreNear(cx * 32 + lx, cz * 32 + lz)) s = ShoreRock;
                    // low ground that no class reached, within a few blocks of the foreshore's: foreshore too, never soil and grass
                    // in the surf (the classes' own edges and the 10 m samples between them leave such strips)
                    if (s == None && near == 0 && SurfaceIslets.Enabled && y <= sea + TideBlocks) s = ForeshoreAround(g, lx, lz);
                    if (!IsSand(s) && !IsRock(s) && near == 0) continue;
                    int rockId = topRock != null ? topRock[i2] : 0;
                    if (IsSand(s))
                    {
                        if (sandId != 0 && MakeSand(chunks, y, lx, lz)) Interlocked.Increment(ref SandColumns);
                        if (s == ShoreSand && y <= sea + TideBlocks && wetSandId != 0 && MakeWet(chunks, y, lx, lz))
                            Interlocked.Increment(ref WetColumns);
                    }
                    else if (IsRock(s))
                    {
                        if (MakeRock(chunks, y, lx, lz, rockId, 0)) Interlocked.Increment(ref RockColumns);
                        if (s == ShoreRock && y <= sea + SplashBlocks) Foreshore(chunks, terrain, cx * 32 + lx, cz * 32 + lz, y, lx, lz, sea);
                    }
                    else if (MakeRock(chunks, y, lx, lz, rockId, near - 1)) Interlocked.Increment(ref TaperedColumns);
                }
            }
        }

        /// <summary>Whether the surface classes have rock (a cliff, a wave-cut shore, a stack) within 150 blocks: an islet there is
        /// a sea rock, one in a sandy bay or an estuary's marsh is not.</summary>
        bool RockyShoreNear(int x, int z)
        {
            for (int dz = -150; dz <= 150; dz += 25)
                for (int dx = -150; dx <= 150; dx += 25)
                {
                    byte c = map.ClassAt(x + dx + 0.5, z + dz + 0.5);
                    if (IsRock(c) || c == RockTop) return true;
                }
            return false;
        }

        /// <summary>The foreshore class (rock before sand) of the nearest classed ground within <see cref="ForeshoreReach"/> blocks
        /// of a column, or <see cref="None"/>.</summary>
        static byte ForeshoreAround(Grid g, int lx, int lz)
        {
            byte found = None;
            for (int dz = -ForeshoreReach; dz <= ForeshoreReach; dz++)
            {
                int row = (lz + Pad + dz) * Side + lx + Pad;
                for (int dx = -ForeshoreReach; dx <= ForeshoreReach; dx++)
                {
                    byte c = g.Class[row + dx];
                    if (c == ShoreRock) return ShoreRock;
                    if (c == ShoreSand) found = ShoreSand;
                }
            }
            return found;
        }

        /// <summary>The top two blocks of beach sand become wet sand.</summary>
        bool MakeWet(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            bool any = false;
            for (int k = 0; k < 2 && y - k > 1; k++)
            {
                if (Get(chunks, y - k, lx, lz) != sandId) break;
                Set(chunks, y - k, lx, lz, wetSandId);
                any = true;
            }
            return any;
        }

        /// <summary>Foreshore rock: a tide pool (where every side holds the water and it is no higher than high water),
        /// else barnacles on top; barnacles on the sides facing lower ground within the splash.</summary>
        void Foreshore(IWorldChunk[] chunks, ushort[] terrain, int x, int z, int y, int lx, int lz, int sea)
        {
            if (!stone[Get(chunks, y, lx, lz)] || barnacles.Length == 0) return;
            int idx = Index(y, lx, lz);
            var chunk = chunks[y / 32];
            bool inner = lx > 0 && lx < 31 && lz > 0 && lz < 31;
            if (saltId != 0 && inner && y <= sea + TideBlocks && Unit(x, z, 0x7001) < PoolShare
                && terrain[lz * 32 + lx - 1] >= y && terrain[lz * 32 + lx + 1] >= y
                && terrain[(lz - 1) * 32 + lx] >= y && terrain[(lz + 1) * 32 + lx] >= y)
            {
                ClearPlant(chunks, y + 1, lx, lz);
                int star = stars.Length > 0 && Unit(x, z, 0x7002) < StarShare ? stars[(int)(Unit(x, z, 0x7003) * stars.Length) % stars.Length] : 0;
                chunk.Data.SetBlockUnsafe(idx, star);
                chunk.Data.SetFluid(idx, saltId);
                if (stone[Get(chunks, y - 1, lx, lz)])
                    chunks[(y - 1) / 32].SetDecor(barnacles[(int)(Unit(x, z, 0x7004) * barnacles.Length) % barnacles.Length], Index(y - 1, lx, lz), BlockFacing.UP);
                Interlocked.Increment(ref Pools);
                return;
            }
            if (Unit(x, z, 0x7005) < BarnacleShare && Get(chunks, y + 1, lx, lz) == 0)
            {
                chunk.SetDecor(barnacles[(int)(Unit(x, z, 0x7006) * barnacles.Length) % barnacles.Length], idx, BlockFacing.UP);
                Interlocked.Increment(ref BarnacleFaces);
            }
            if (!inner) return;
            // the faces of the step down to the sea or a lower rock, within the splash
            for (int f = 0; f < 4; f++)
            {
                int low = terrain[(lz + nz[f]) * 32 + lx + nx[f]];
                for (int yy = Math.Max(low + 1, sea - 1); yy <= y; yy++)
                {
                    if (yy / 32 >= chunks.Length || !stone[Get(chunks, yy, lx, lz)] || Unit(x + 7 * f, z + yy, 0x7007) >= BarnacleShare) continue;
                    chunks[yy / 32].SetDecor(barnacles[(int)(Unit(x, z + yy * 3 + f, 0x7008) * barnacles.Length) % barnacles.Length],
                        Index(yy, lx, lz), Faces[f]);
                    Interlocked.Increment(ref BarnacleFaces);
                }
            }
        }

        static readonly BlockFacing[] Faces = { BlockFacing.WEST, BlockFacing.EAST, BlockFacing.NORTH, BlockFacing.SOUTH };
        static readonly int[] nx = { -1, 1, 0, 0 }, nz = { 0, 0, -1, 1 };

        /// <summary>A repeatable number in [0, 1) for a block column.</summary>
        static double Unit(int x, int z, int salt) => (Hash(x, z, salt) + 1) / 2 * 0.999999;

        bool MakeSand(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            ClearPlant(chunks, y + 1, lx, lz);
            int changed = 0;
            for (int k = 0; k < MaxSoil && y - k > 1; k++)
            {
                int id = Get(chunks, y - k, lx, lz);
                if (id == 0 || (k >= SandDepth && !soft[id])) break;
                if (!soft[id] && !stone[id]) break;   // anything else (a ruin's floor, ice): leave it
                Set(chunks, y - k, lx, lz, sandId);
                changed++;
            }
            return changed > 0;
        }

        /// <summary>The soil of a column down to the rock becomes that rock, all but the top <paramref name="keep"/> blocks
        /// of it (0: bare rock, its plant cleared).</summary>
        bool MakeRock(IWorldChunk[] chunks, int y, int lx, int lz, int topRock, int keep)
        {
            int k = 0, rock = 0;
            for (; k < MaxSoil && y - k > 1; k++)
            {
                int id = Get(chunks, y - k, lx, lz);
                if (stone[id]) { rock = id; break; }
                if (!soft[id]) return false;
            }
            if (k <= keep) return false;       // already rock at the top, or no more soil than may stay
            if (rock == 0) rock = topRock;
            if (rock == 0 || rock >= stone.Length || !stone[rock]) return false;
            if (keep == 0) ClearPlant(chunks, y + 1, lx, lz);
            for (int j = keep; j < k; j++) Set(chunks, y - j, lx, lz, rock);
            return true;
        }

        void ClearPlant(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            int id = Get(chunks, y, lx, lz);
            if (id > 0 && id < plant.Length && plant[id]) Set(chunks, y, lx, lz, 0);
        }

        static int Get(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            int ci = y / 32;
            if (y < 0 || ci >= chunks.Length) return 0;
            return chunks[ci].Data.GetBlockIdUnsafe(Index(y, lx, lz));
        }

        static void Set(IWorldChunk[] chunks, int y, int lx, int lz, int id)
        {
            int ci = y / 32;
            if (y < 0 || ci >= chunks.Length) return;
            chunks[ci].Data.SetBlockUnsafe(Index(y, lx, lz), id);
        }

        public bool PreventPlacementBroadlyAt(int chunkX, int chunkZ) => GridOf(chunkX, chunkZ).Any;

        /// <summary>No tree on sand, rock or a sea stack's top or within <see cref="TreeClearBlocks"/> of one, no shrub on
        /// one; plant patches are SurfaceResources' to keep off.</summary>
        public bool PreventPlacementAt(int x, int z, int category)
        {
            bool tree = category == ModStdWorldGen.TreesHashCode;
            if (!tree && category != ModStdWorldGen.ShrubsHashCode) return false;
            var g = GridOf(x >> 5, z >> 5);
            if (!g.Any) return false;
            int lx = (x & 31) + Pad, lz = (z & 31) + Pad;
            if (g.Class[lz * Side + lx] != None) return true;
            if (!tree) return false;
            // no tree or snag on the foreshore's height or lower (the beach, the surf, ground a block over the sea): the class
            // grid's edges and the 10 m samples do not always reach it
            if (SurfaceIslets.Enabled && model.TopY(x, z) <= model.SeaLevel) return true;
            for (int dz = -TreeClearBlocks; dz <= TreeClearBlocks; dz += 2)
                for (int dx = -TreeClearBlocks; dx <= TreeClearBlocks; dx += 2)
                    if (dx * dx + dz * dz <= TreeClearBlocks * TreeClearBlocks && g.Class[(lz + dz) * Side + lx + dx] != None) return true;
            return false;
        }

        public BlockPatchConfig GetPatchProviderAt(int chunkX, int chunkZ, ref EnumHandling handling) => null;
    }
}
