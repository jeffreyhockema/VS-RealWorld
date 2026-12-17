using System;
using System.Collections.Concurrent;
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
    /// Ruins where real buildings stand (<see cref="BuildingLines"/>), as they would look about a hundred years after people,
    /// in western Oregon. The same decay is used in every climate, so a desert town looks no better kept than a coast town.
    /// The ruins are placed in the terrain pass, after the roads.
    ///
    /// Each footprint gets a level floor, cut into the slope or built up on a foundation. What stands on it depends on what
    /// the building was made of:
    ///
    /// Wood-frame buildings are houses, barns, garages and small buildings of unknown use, as most are in the US. The roof is
    /// long down and most of the frame has rotted:
    /// <list type="bullet">
    /// <item>a concrete foundation traces the outline at ground level;</item>
    /// <item>here and there a stretch of weathered plank wall stands one to three blocks high (most runs are down to the
    /// foundation), with window and door gaps;</item>
    /// <item>roof boards lie in heaps inside;</item>
    /// <item>on most houses (and footprints the size of one) a brick chimney, often the tallest thing left.</item>
    /// </list>
    /// The ground inside has grassed over, and shrubs and young trees grow there.
    ///
    /// Masonry buildings are apartments, shops, offices, factories, public and large buildings. Their brick or concrete shells
    /// still stand to part of their height, with window rows, collapsed sections, and rubble heaped inside along the walls.
    ///
    /// How tall the walls stood comes from the building's levels or height when the map has them. Each column is worked out
    /// on its own from the footprint and a hash of the building and the position. A ruin across a chunk edge therefore comes
    /// out whole, whichever chunk generates first.
    /// </summary>
    public sealed class RuinsPass : IBlockPatchModifier
    {
        readonly ICoreServerAPI sapi;
        readonly TerrainModel model;
        readonly BuildingLines b;
        readonly ConcurrentDictionary<int, Materials> byRock = new ConcurrentDictionary<int, Materials>();
        /// <summary>Plans worked out lately, per thread (a plan is the same whoever works it out, so a small cache that is
        /// dropped when full keeps memory flat however many buildings a world has).</summary>
        readonly ThreadLocal<Dictionary<ulong, Plan>> plans = new ThreadLocal<Dictionary<ulong, Plan>>(() => new Dictionary<ulong, Plan>());
        const int PlanCacheSize = 4096;
        readonly ThreadLocal<(long key, List<Bldg> list)> cache = new ThreadLocal<(long, List<Bldg>)>(() => (long.MinValue, new List<Bldg>()));
        readonly ThreadLocal<RoadSet> roadCand = new ThreadLocal<RoadSet>(() => new RoadSet());
        readonly int plankNs, plankWe, oldPlankNs, oldPlankWe, boardSlab, oldBoardSlab, concreteId, stemSlab, fallbackRock;
        /// <summary>Clay brick by colour, the commoner colours repeated so a hash picks them more often.</summary>
        readonly int[] brickIds;

        public long Columns, Walls, Chimneys;

        sealed class Materials
        {
            public int Cobble, MossyCobble, Loose;
        }

        /// <summary>The parts of a building worked out once from the whole footprint: its door and its chimney.</summary>
        sealed class Plan
        {
            public int DoorEdge = -1;
            public double DoorAlong;
            public bool Chimney;
            public int ChimneyX1, ChimneyZ1, ChimneyX2, ChimneyZ2, ChimneyH1, ChimneyH2;
            public int Brick;
        }

        public RuinsPass(ICoreServerAPI sapi, TerrainModel model, BuildingLines buildings)
        {
            this.sapi = sapi;
            this.model = model;
            b = buildings;
            plankNs = Id("game:planks-veryaged-ns", "game:planks-aged-ns");
            plankWe = Id("game:planks-veryaged-we", "game:planks-aged-we");
            oldPlankNs = Id("game:planks-aged-ns");
            oldPlankWe = Id("game:planks-aged-we");
            boardSlab = Id("game:plankslab-veryaged-down-free", "game:plankslab-aged-down-free");
            oldBoardSlab = Id("game:plankslab-aged-down-free");
            concreteId = Id("realworld:roadsurface-concrete", "game:cobblestone-andesite");
            stemSlab = Id("realworld:roadslab-concrete");
            fallbackRock = Id("game:rock-granite");
            var bricks = new List<int>();
            foreach (var (color, weight) in new[] { ("red", 6), ("brown", 2), ("orange", 1), ("tan", 1), ("gray", 1), ("cream", 1) })
            {
                int id = Id($"game:claybricks-uneven-four-running-{color}");
                for (int k = 0; k < weight && id != 0; k++) bricks.Add(id);
            }
            if (bricks.Count == 0) bricks.Add(Id("game:stonebricks-granite"));
            brickIds = bricks.ToArray();
        }

        int Id(string code, string fallback = null)
        {
            var bl = sapi.World.GetBlock(new AssetLocation(code));
            if ((bl == null || bl.Id == 0) && fallback != null) bl = sapi.World.GetBlock(new AssetLocation(fallback));
            return bl?.Id ?? 0;
        }

        /// <summary>The rubble for a rock (the chunk's top rock), falling back to granite where a rock has no such block.</summary>
        Materials For(int rockBlockId)
        {
            return byRock.GetOrAdd(rockBlockId, id =>
            {
                string rock = sapi.World.Blocks[id]?.Variant?["rock"] ?? "granite";
                // chalk is near white and reads as snow from afar: the limestone beside it instead
                if (rock == "chalk") rock = "limestone";
                int Pick(string pattern)
                {
                    int v = Id("game:" + pattern.Replace("{rock}", rock));
                    return v != 0 ? v : Id("game:" + pattern.Replace("{rock}", "granite"));
                }
                return new Materials
                {
                    Cobble = Pick("cobblestone-{rock}"),
                    MossyCobble = Pick("mossycobblestone-{rock}"),
                    Loose = Pick("loosestones-{rock}-free"),
                };
            });
        }

        List<Bldg> CandidatesFor(int chunkX, int chunkZ)
        {
            long key = ((long)chunkX << 32) ^ (uint)chunkZ;
            var c = cache.Value;
            if (c.key != key)
            {
                b.Candidates(chunkX * 32, chunkZ * 32, chunkX * 32 + 31, chunkZ * 32 + 31, c.list);
                cache.Value = c = (key, c.list);
            }
            return c.list;
        }

        /// <summary>A repeatable number in [0, 1) from a building and a position.</summary>
        double Hash(Bldg i, int x, int z, int salt) => WorldgenHash.Unit(b.Seed(i), x, z, salt);

        /// <summary>How tall (blocks) the building's walls stood: from its height or levels, else by class and size.</summary>
        int StoodHeight(Bldg i)
        {
            float h = b.Height(i);
            if (h > 0) return Math.Clamp((int)Math.Round(h * 0.8), 2, 12);
            int lev = b.Levels(i);
            if (lev > 0) return Math.Clamp(lev * 3, 2, 12);
            return b.Class(i) switch
            {
                BuildingLines.ClassFarm => 3,
                BuildingLines.ClassApartments => 6,
                BuildingLines.ClassCommercial or BuildingLines.ClassIndustrial or BuildingLines.ClassCivic => 5,
                _ => b.Area(i) > 400 ? 5 : 3,
            };
        }

        /// <summary>Wood-frame: most US houses, garages and barns, and small buildings of unknown use. The rest are masonry.</summary>
        bool Wood(Bldg i) => b.Class(i) is BuildingLines.ClassHouse or BuildingLines.ClassFarm
            || b.Class(i) == BuildingLines.ClassOther && b.Area(i) <= 400;

        /// <summary>Masonry of concrete (factories and big sheds) rather than brick (apartments, shops, offices, public buildings).</summary>
        bool Concrete(Bldg i) => b.Class(i) == BuildingLines.ClassIndustrial
            || b.Class(i) == BuildingLines.ClassOther && b.Area(i) > 400;

        /// <summary>Footprints under this (m²) are sheds and garages: a slab floor, no chimney, shrubs but no trees inside.</summary>
        const float SmallBuilding = 60;
        /// <summary>The share of tree spots inside a ruin that grow a tree, on a wood ruin's grassed floor and a masonry
        /// ruin's cracked slab.</summary>
        const double InsideTreesWood = 0.4, InsideTreesMasonry = 0.15;
        /// <summary>The share of houses whose brick chimney still stands, at least in part (the research: 40-60%).</summary>
        const double ChimneyShare = 0.6;

        /// <summary>A house, or a footprint of unknown use the size of one (most US houses are mapped as building=yes): it
        /// gets a brick chimney most of the time.</summary>
        bool HouseLike(Bldg i) => b.Class(i) == BuildingLines.ClassHouse && b.Area(i) >= 40
            || b.Class(i) == BuildingLines.ClassOther && b.Area(i) >= SmallBuilding && b.Area(i) <= 400;

        /// <summary>What footprint i's ruin is built of, for /rw townqa: wood, brick or concrete.</summary>
        public string Material(Bldg i) => Wood(i) ? "wood" : Concrete(i) ? "concrete" : "brick";

        /// <summary>Edge k of footprint i: its length, and how far along it (blocks from its first vertex) a point lies.</summary>
        double Along(Bldg i, int k, double x, double z, out double len)
        {
            int n = b.VertexCount(i);
            b.Vertex(i, k, out float ax, out float az);
            b.Vertex(i, (k + 1) % n, out float bx, out float bz);
            double dx = bx - ax, dz = bz - az;
            len = Math.Sqrt(dx * dx + dz * dz);
            if (len <= 0) return 0;
            return Math.Clamp(((x - ax) * dx + (z - az) * dz) / len, 0, len);
        }

        /// <summary>
        /// The building's door, the middle of one long edge, and, for most houses, a chimney. The chimney is two bricks wide,
        /// just inside another edge, and stands 2-5 blocks (on most houses: ChimneyShare).
        /// </summary>
        Plan PlanOf(Bldg i)
        {
            var known = plans.Value;
            if (known.TryGetValue(i.Id, out var plan)) return plan;
            if (known.Count >= PlanCacheSize) known.Clear();
            return known[i.Id] = MakePlan(i);
        }

        /// <summary>Whether column (x, z) is one of footprint i's two chimney columns, or next to one (for RuinLoot).</summary>
        public bool IsChimneyColumn(Bldg i, int x, int z)
        {
            var p = PlanOf(i);
            if (!p.Chimney) return false;
            return Math.Min(Math.Abs(x - p.ChimneyX1), Math.Abs(x - p.ChimneyX2)) <= 1
                && Math.Min(Math.Abs(z - p.ChimneyZ1), Math.Abs(z - p.ChimneyZ2)) <= 1;
        }

        Plan MakePlan(Bldg i)
        {
            var p = new Plan { Brick = brickIds[(int)(Hash(i, 0, 0, 40) * brickIds.Length)] };
            int n = b.VertexCount(i);
            int Pick(int salt, double minLen, int not)
            {
                int s = (int)(Hash(i, 0, 0, salt) * n);
                for (int t = 0; t < n; t++)
                {
                    int k = (s + t) % n;
                    if (k == not) continue;
                    b.Vertex(i, k, out float ax, out float az);
                    b.Vertex(i, (k + 1) % n, out float bx, out float bz);
                    if ((bx - ax) * (bx - ax) + (bz - az) * (bz - az) >= minLen * minLen) return k;
                }
                return -1;
            }
            p.DoorEdge = Pick(30, 3, -1);
            if (p.DoorEdge >= 0)
            {
                b.Vertex(i, p.DoorEdge, out float ax, out float az);
                Along(i, p.DoorEdge, ax, az, out double len);
                p.DoorAlong = len * (0.3 + 0.4 * Hash(i, 0, 0, 31));
            }
            if (HouseLike(i) && Hash(i, 0, 0, 32) < ChimneyShare)
            {
                int k = Pick(33, 4, p.DoorEdge);
                if (k >= 0)
                {
                    b.Vertex(i, k, out float ax, out float az);
                    b.Vertex(i, (k + 1) % n, out float bx, out float bz);
                    double dx = bx - ax, dz = bz - az, len = Math.Sqrt(dx * dx + dz * dz);
                    dx /= len; dz /= len;
                    double t = len * (0.25 + 0.4 * Hash(i, 0, 0, 34));
                    double px = ax + dx * t, pz = az + dz * t;
                    // just inside the wall: whichever side of the edge is inside
                    double nx = -dz, nz = dx;
                    if (!b.Inside(i, px + nx * 1.3, pz + nz * 1.3)) { nx = -nx; nz = -nz; }
                    double c1x = px + nx * 1.3, c1z = pz + nz * 1.3, c2x = c1x + dx, c2z = c1z + dz;
                    int x1 = (int)Math.Floor(c1x), z1 = (int)Math.Floor(c1z), x2 = (int)Math.Floor(c2x), z2 = (int)Math.Floor(c2z);
                    if (b.Inside(i, x1 + 0.5, z1 + 0.5) && b.Inside(i, x2 + 0.5, z2 + 0.5))
                    {
                        p.Chimney = true;
                        p.ChimneyX1 = x1; p.ChimneyZ1 = z1; p.ChimneyX2 = x2; p.ChimneyZ2 = z2;
                        p.ChimneyH1 = 2 + (int)(Hash(i, 0, 0, 35) * 4);
                        p.ChimneyH2 = Math.Max(1, p.ChimneyH1 - 1 - (Hash(i, 0, 0, 36) < 0.5 ? 1 : 0));
                    }
                }
            }
            return p;
        }

        /// <summary>
        /// What lies on the floor of a wood ruin's column away from its walls: 0 nothing (grass), 1 a roof board (half
        /// block), 2 a heap of boards (a plank with a board on it), 3 fallen chimney bricks. Roof boards lie in patches.
        /// </summary>
        int WoodDebris(Bldg i, Plan p, int x, int z)
        {
            if (p.Chimney)
            {
                int dx = Math.Min(Math.Abs(x - p.ChimneyX1), Math.Abs(x - p.ChimneyX2));
                int dz = Math.Min(Math.Abs(z - p.ChimneyZ1), Math.Abs(z - p.ChimneyZ2));
                if (dx <= 1 && dz <= 1 && Hash(i, x, z, 12) < 0.35) return 3;
            }
            // the frame and roof rotted down into a low mound of boards over much of the floor
            if (Hash(i, x >> 1, z >> 1, 9) >= 0.45) return 0;
            double f = Hash(i, x, z, 10);
            return f < 0.12 ? 2 : f < 0.6 ? 1 : 0;
        }

        /// <summary>
        /// What lies on the floor of a masonry ruin's column away from its walls: 0 nothing, 1 one block of rubble, 2 two,
        /// 3 loose stones. Rubble heaps up along the walls, where the upper floors came down.
        /// </summary>
        int MasonryDebris(Bldg i, int x, int z, double edge)
        {
            double heap = edge < 2.5 ? 0.45 : edge < 4.5 ? 0.2 : 0.06;
            double c = Hash(i, x >> 1, z >> 1, 11), f = Hash(i, x, z, 13);
            if (c < heap) return f < 0.3 ? 2 : f < 0.85 ? 1 : 3;
            return f < 0.04 ? 3 : 0;
        }

        /// <summary>The most a ruin's floor is cut into the ground, or built up on a foundation over it, in one column (blocks).</summary>
        const int MaxCut = 3, MaxFill = 3;

        static int Index(int y, int lx, int lz) => ((y % 32) * 32 + lz) * 32 + lx;

        static void Set(IWorldChunk[] chunks, int y, int lx, int lz, int id)
        {
            int ci = y / 32;
            if (y < 1 || ci >= chunks.Length) return;
            chunks[ci].Data.SetBlockUnsafe(Index(y, lx, lz), id);
        }

        static int Get(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            int ci = y / 32;
            if (y < 0 || ci >= chunks.Length) return 0;
            return chunks[ci].Data.GetBlockIdUnsafe(Index(y, lx, lz));
        }

        /// <summary>Terrain pass, after the roads.</summary>
        public void Place(IChunkColumnGenerateRequest request)
        {
            int cx = request.ChunkX, cz = request.ChunkZ;
            var cands = CandidatesFor(cx, cz);
            if (cands.Count == 0) return;
            var chunks = request.Chunks;
            var mapChunk = chunks[0].MapChunk;
            ushort[] terrain = mapChunk.WorldGenTerrainHeightMap, rain = mapChunk.RainHeightMap;
            int[] topRock = mapChunk.TopRockIdMap;
            byte[] halves = mapChunk.GetModdata(HalfMap.Key);
            bool halvesChanged = false;
            int highest = 0;
            int maxY = chunks.Length * 32 - 14;
            var roads = roadCand.Value;
            if (model.Roads != null) model.Roads.Candidates(cx * 32 - 2, cz * 32 - 2, cx * 32 + 34, cz * 32 + 34, roads);
            else roads.Clear();
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    int x = cx * 32 + lx, z = cz * 32 + lz;
                    double px = x + 0.5, pz = z + 0.5;
                    Bldg bi = Bldg.None;
                    foreach (var i in cands)
                        if (b.InBox(i, px, pz) && b.Inside(i, px, pz)) { bi = i; break; }
                    if (bi.IsNone || !b.Floor(bi, model, out int level) || level > maxY || b.BelowSea(bi, model, level)) continue;
                    int i2 = lz * 32 + lx;
                    int top = terrain[i2];
                    // the building's level, kept within MaxCut/MaxFill of the ground here: on a slope the floor steps with the
                    // ground instead of standing a cliff of foundation (or a pit) over it, and meets the ground outside the
                    // footprint at a modest step
                    int floor = top + Math.Clamp(level - top, -MaxCut, MaxFill);
                    // water over the spot (a creek through the footprint), or a road through it: left as it is
                    if (rain[i2] != top) continue;
                    if (roads.Count > 0 && model.Roads.Query(px, pz, roads, out var rh) && rh.D <= rh.HalfWidth + 0.5) continue;
                    var m = For(topRock != null && topRock[i2] != 0 ? topRock[i2] : fallbackRock);
                    var plan = PlanOf(bi);
                    bool wood = Wood(bi), concrete = !wood && Concrete(bi);
                    int wallId = concrete ? concreteId : plan.Brick;
                    // the ground's own top block (grass, sand, ...), to grass the floor over again
                    int surface = Get(chunks, top, lx, lz);
                    int fill = wood ? concreteId : m.Cobble;
                    // the level: cut into the slope, or a foundation up to it
                    for (int y = top + 1; y < floor; y++) Set(chunks, y, lx, lz, fill);
                    // (and what the terrain pass left standing on the old ground, tall grass and loose stones one block over its top,
                    // which would hang in the air over the cut; vanilla's patches plant at the rain height + 1 on what is left)
                    if (floor < top) for (int y = floor + 1; y <= top + 3; y++) Set(chunks, y, lx, lz, 0);
                    if (top != floor && surface != 0) Set(chunks, floor, lx, lz, surface);
                    double edge = b.EdgeDistance(bi, px, pz, out int edgeIdx, out double corner);
                    int wallTop = floor;
                    bool chimney1 = plan.Chimney && x == plan.ChimneyX1 && z == plan.ChimneyZ1;
                    bool chimney2 = plan.Chimney && x == plan.ChimneyX2 && z == plan.ChimneyZ2;
                    if (chimney1 || chimney2)
                    {
                        // the chimney, its top courses fallen
                        int h = chimney1 ? plan.ChimneyH1 : plan.ChimneyH2;
                        Set(chunks, floor, lx, lz, plan.Brick);
                        for (int k = 1; k <= h; k++) Set(chunks, floor + k, lx, lz, plan.Brick);
                        wallTop = floor + h;
                        if (chimney1) Interlocked.Increment(ref Chimneys);
                    }
                    else if (edge < 1.0)
                    {
                        wallTop = Wall(chunks, lx, lz, x, z, floor, bi, plan, wood, wallId, edgeIdx, corner, px, pz);
                        Interlocked.Increment(ref Walls);
                    }
                    else if (wood)
                    {
                        // grassed over, now and then a bit of the slab floor showing; the roof's boards in heaps
                        double r = Hash(bi, x, z, 5);
                        bool garage = b.Class(bi) == BuildingLines.ClassOther && b.Area(bi) < SmallBuilding;
                        if (r < (garage ? 0.5 : 0.03)) Set(chunks, floor, lx, lz, concreteId);
                        switch (WoodDebris(bi, plan, x, z))
                        {
                            case 1:
                                Set(chunks, floor + 1, lx, lz, Hash(bi, x, z, 14) < 0.3 ? oldBoardSlab : boardSlab);
                                wallTop = floor + 1;
                                break;
                            case 2:
                                bool ew = Hash(bi, x, z, 15) < 0.5;
                                Set(chunks, floor + 1, lx, lz, ew ? plankWe : plankNs);
                                Set(chunks, floor + 2, lx, lz, boardSlab);
                                wallTop = floor + 2;
                                break;
                            case 3:
                                Set(chunks, floor + 1, lx, lz, plan.Brick);
                                wallTop = floor + 1;
                                break;
                        }
                    }
                    else
                    {
                        // a concrete floor cracked open, grass in the cracks; rubble heaped along the walls
                        if (Hash(bi, x, z, 5) < 0.45) Set(chunks, floor, lx, lz, concreteId);
                        int rubble = Hash(bi, x, z, 16) < 0.5 ? wallId : Hash(bi, x, z, 17) < 0.3 ? m.MossyCobble : m.Cobble;
                        switch (MasonryDebris(bi, x, z, edge))
                        {
                            case 1:
                                Set(chunks, floor + 1, lx, lz, rubble);
                                wallTop = floor + 1;
                                break;
                            case 2:
                                Set(chunks, floor + 1, lx, lz, rubble);
                                Set(chunks, floor + 2, lx, lz, m.MossyCobble);
                                wallTop = floor + 2;
                                break;
                            case 3:
                                if (m.Loose != 0) Set(chunks, floor + 1, lx, lz, m.Loose);
                                break;
                        }
                    }
                    terrain[i2] = (ushort)floor;
                    rain[i2] = (ushort)wallTop;
                    if (wallTop > highest) highest = wallTop;
                    // the ruin's floor is level: no slab on it
                    if (HalfMap.Get(halves, i2)) { HalfMap.Set(halves, i2, false); halvesChanged = true; }
                    Interlocked.Increment(ref Columns);
                }
            }
            if (halvesChanged) mapChunk.SetModdata(HalfMap.Key, halves);
            // the light pass fills everything above YMax's chunk with sunlight: walls and chimneys over the terrain's top
            // must raise it, or they cast no shadow
            // (YMax is one past the highest block, as TerrainPass and Pads set it)
            if (highest + 1 > mapChunk.YMax) mapChunk.YMax = (ushort)(highest + 1);
        }

        /// <summary>
        /// One column of outer wall on its foundation. The wall stands in runs: some fallen, some standing to their own
        /// heights. Corners, where walls brace each other, stand best. Returns the top block's y.
        /// </summary>
        int Wall(IWorldChunk[] chunks, int lx, int lz, int x, int z, int floor, Bldg bi, Plan plan, bool wood, int wallId,
            int edgeIdx, double corner, double px, double pz)
        {
            Set(chunks, floor, lx, lz, wood ? concreteId : wallId);
            double along = Along(bi, edgeIdx, px, pz, out _);
            int runLen = (wood ? 3 : 4) + (int)(Hash(bi, edgeIdx, 0, 7) * 3);
            int run = (int)Math.Floor(along / runLen);
            double r = Hash(bi, edgeIdx, run, 8);
            bool isCorner = corner < 1.6;
            int stood = StoodHeight(bi);
            int h;
            if (wood)
            {
                // a hundred years on, most of a frame wall is down to its foundation (docs/research/building-decay-100-years.md:
                // 5-15% of houses keep any wall); what stands is low. A little more stands here than there, so every house
                // leaves something to see (PLAN.md "Ruins at 100 years"): low runs, and the corners, where walls brace each other
                h = r < 0.55 ? 0 : r < 0.85 ? 1 : r < 0.97 ? 2 : 3;
                if (isCorner) h = Math.Max(h, Hash(bi, edgeIdx, 0, 18) < 0.3 ? 2 : 1);
                h = Math.Min(h, stood);
            }
            else
            {
                // brick and concrete shells stand (the research's in-game table): public buildings (reinforced masonry, cast
                // concrete: schools, churches, civic) keep 80-90% of their walls; tilt-up concrete (factories, big sheds) keeps
                // 60-90% of its panels, each standing whole or fallen whole; brick blocks (shops, flats) keep 40-70%, between
                // stumps of wall under 2 m and tall facade fragments
                double h19 = Hash(bi, edgeIdx, run, 19);
                if (b.Class(bi) == BuildingLines.ClassCivic)
                    h = r < 0.12 ? 1 + (int)(h19 * 2) : (int)Math.Round(stood * (0.7 + 0.3 * h19));
                else if (wallId == concreteId)
                    h = r < 0.22 ? (int)(h19 * 2) : (int)Math.Round(stood * (0.85 + 0.15 * h19));
                else
                    h = r < 0.4 ? 1 + (int)(h19 * 1.5) : (int)Math.Round(stood * (0.5 + 0.5 * h19));
                if (isCorner) h = Math.Max(h, (int)Math.Round(stood * 0.8));
            }
            if (h > 1 && Hash(bi, x, z, 2) < 0.25) h--;
            bool door = edgeIdx == plan.DoorEdge && Math.Abs(along - plan.DoorAlong) < (wood ? 0.9 : 1.4);
            bool ew = b.EdgeRunsEastWest(bi, edgeIdx);
            int phase = (int)(Hash(bi, edgeIdx, 0, 20) * 4);
            int pos = (int)Math.Floor(along) + phase;
            int top = floor;
            if (wood && h == 0)
            {
                // a fallen run: the stem wall showing, or the boards that fell from it
                double f = Hash(bi, x, z, 21);
                // (nearly all the way round: the footprint is what lasts)
                if (f < 0.75 && stemSlab != 0) { Set(chunks, floor + 1, lx, lz, stemSlab); top = floor + 1; }
                else if (f < 0.9) { Set(chunks, floor + 1, lx, lz, boardSlab); top = floor + 1; }
                return top;
            }
            for (int k = 1; k <= h; k++)
            {
                // the door, and window rows: one every storey (3 blocks), two blocks of wall then a window two wide
                if (door && k <= 2) continue;
                bool window = k % 3 == 2 && k < h && (wood ? pos % 4 >= 2 : concreteOrBrickWindow(pos, wallId == concreteId));
                if (window) continue;
                int id;
                if (wood)
                {
                    if (k == h && Hash(bi, x, z * 31 + k, 22) < 0.35) id = Hash(bi, x, z, 14) < 0.3 ? oldBoardSlab : boardSlab;
                    else id = Hash(bi, x, z * 31 + k, 4) < 0.6 ? (ew ? plankWe : plankNs) : (ew ? oldPlankWe : oldPlankNs);
                }
                else id = wallId;
                Set(chunks, floor + k, lx, lz, id);
                top = floor + k;
            }
            return top;

            // factories have fewer windows than shops and flats
            static bool concreteOrBrickWindow(int pos, bool concrete) => concrete ? pos % 5 >= 3 : pos % 3 != 0;
        }

        public bool PreventPlacementBroadlyAt(int chunkX, int chunkZ) => CandidatesFor(chunkX, chunkZ).Count > 0;

        /// <summary>
        /// Trees and shrubs stay off the walls and a block around them, and off the heaps of debris. Inside, on the grassed
        /// floor, they grow, as they would after a hundred years.
        /// </summary>
        public bool PreventPlacementAt(int x, int z, int category)
        {
            if (category != ModStdWorldGen.TreesHashCode && category != ModStdWorldGen.ShrubsHashCode) return false;
            double px = x + 0.5, pz = z + 0.5;
            foreach (var i in CandidatesFor(x >> 5, z >> 5))
            {
                if (!b.InBox(i, px, pz, 1.5)) continue;
                double edge = b.EdgeDistance(i, px, pz, out _, out _);
                bool inside = b.Inside(i, px, pz);
                if (edge < (inside ? 2.0 : 1.5)) return true;
                if (!inside) continue;
                var plan = PlanOf(i);
                if (plan.Chimney && Math.Abs(x - plan.ChimneyX1) <= 2 && Math.Abs(z - plan.ChimneyZ1) <= 2) return true;
                if (Wood(i) ? WoodDebris(i, plan, x, z) != 0 : MasonryDebris(i, x, z, edge) is 1 or 2) return true;
                // the smallest ruins (sheds, garages) get shrubs only
                if (category == ModStdWorldGen.TreesHashCode && b.Area(i) < SmallBuilding) return true;
                // a floor slows the trees: fewer inside a ruin than around it, fewest on a masonry building's slab, so a
                // town still reads as a town from a hill
                if (category == ModStdWorldGen.TreesHashCode && Hash(i, x, z, 41) >= (Wood(i) ? InsideTreesWood : InsideTreesMasonry)) return true;
            }
            return false;
        }

        public BlockPatchConfig GetPatchProviderAt(int chunkX, int chunkZ, ref EnumHandling handling) => null;
    }
}
