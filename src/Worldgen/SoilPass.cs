using System;
using System.Collections.Generic;
using System.Threading;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Real soil (<c>.rwo</c> files, docs/FORMAT.md "Soil"; tools/baker/soil.py): the USDA soil survey's texture and
    /// fertility of the ground. In the terrain pass, after vanilla's soil (GenBlockLayers) and the running water, it
    /// changes the soil columns vanilla laid:
    /// <list type="bullet">
    /// <item>fertility: every soil block of the column takes the survey's fertility (vanilla's very low, low, medium,
    /// high), keeping the grass coverage vanilla's climate gave it;</item>
    /// <item>sand: where the grass is sparse the top 1 to 2 blocks become the local rock's sand, elsewhere the soil
    /// stays, one tier less fertile;</item>
    /// <item>gravel and stones: gravel under the soil (and, where the grass is sparse, in the surface here and there);</item>
    /// <item>clay: patches of vanilla's blue clay a block or two down;</item>
    /// <item>peat: in flat ground only, the top blocks become peat;</item>
    /// <item>rock outcrop and very shallow soil: the soil thins to a skin, and on steeper ground the rock shows.</item>
    /// </list>
    /// The column's sample is the nearest 30 m one, moved by smooth noise (<see cref="JitterBlocks"/>), so the classes do
    /// not run along the data's raster in straight lines. Where vanilla's top block is not soil (sand, gravel, rock,
    /// snow, ice) nothing changes, and no data means vanilla's soil. Vanilla worlds never load the map.
    /// </summary>
    public sealed class SoilPass
    {
        public const int Sand = 1, Gravel = 2, Clay = 3, Peat = 4, Rock = 5;
        /// <summary>How far (blocks) the classes' edges move with the noise.</summary>
        public const int JitterBlocks = 5;
        const int Lattice = 12;
        /// <summary>How deep (blocks) to look for the soil layers' bottom.</summary>
        const int MaxSoil = 12;
        const string FertilityKeys = "verylow low medium compost high";
        static readonly string[] Fert = { "verylow", "low", "medium", "compost", "high" };
        static readonly string[] Grass = { "none", "verysparse", "sparse", "normal" };

        readonly TerrainModel model;
        readonly VegetationMap map;
        readonly Action<string> log;
        /// <summary>The soil block of a fertility (0 very low .. 4 high) and a grass coverage (0 none .. 3 normal), 0 if missing.</summary>
        readonly int[,] soil = new int[5, 4];
        /// <summary>Per block id: its fertility (-1 if not a soil block) and grass coverage.</summary>
        readonly sbyte[] fertOf, grassOf;
        readonly bool[] plant, stone;
        /// <summary>Per rock block id: the sand and gravel of that rock (0 if none).</summary>
        readonly int[] sandOf, gravelOf;
        readonly int clayId, peatNone, peatSparse, obsidianId, scoriaId;
        /// <summary>Loose volcanic ground (Real World Asset Pack's pumice and cinders; vanilla's gravel and scoria without it).</summary>
        readonly int pumiceId, cinderRedId, cinderBlackId;
        /// <summary>Vanilla's infertile layers: the ids of every rock's sand and gravel, and the gravel of each sand.</summary>
        readonly HashSet<int> sandIds = new HashSet<int>(), gravelIds = new HashSet<int>();
        readonly Dictionary<int, int> sandToGravel = new Dictionary<int, int>();
        VegetationMap vegetation, geology;
        int barrenClass, graniteClass, iceClass, playaClass;
        readonly int glacierIceId, snowBlockId;
        /// <summary>Dry lake bed ground (Real World Asset Pack's playa clay and salt crust; 0 without it, and playas keep vanilla's layers).</summary>
        readonly int playaId, saltCrustId;
        public long LavaColumns, SteppeColumns, DesertGravelColumns, BareRockColumns, PumiceColumns, GlacierColumns, PlayaColumns, SaltColumns;
        public long Columns, FertilityChanged, SandColumns, GravelColumns, ClayColumns, PeatColumns, RockColumns, Chunks;
        /// <summary>Soil surface blocks by fertility before and after (index 0..4), to compare with vanilla.</summary>
        public readonly long[] Before = new long[5], After = new long[5];
        public readonly long[] Textures = new long[6];

        public SoilPass(ICoreServerAPI sapi, TerrainModel model, VegetationMap map, Action<string> log)
        {
            this.model = model;
            this.map = map;
            this.log = log;
            var blocks = sapi.World.Blocks;
            fertOf = new sbyte[blocks.Count];
            grassOf = new sbyte[blocks.Count];
            plant = new bool[blocks.Count];
            stone = new bool[blocks.Count];
            sandOf = new int[blocks.Count];
            gravelOf = new int[blocks.Count];
            for (int f = 0; f < 5; f++)
            {
                for (int g = 0; g < 4; g++)
                {
                    var b = sapi.World.GetBlock(new AssetLocation($"game:soil-{Fert[f]}-{Grass[g]}"));
                    soil[f, g] = b?.Id ?? 0;
                    if (b == null) log?.Invoke($"Real World: game:soil-{Fert[f]}-{Grass[g]} does not exist; soil of that kind is left as it is.");
                    else { fertOf[b.Id] = (sbyte)f; grassOf[b.Id] = (sbyte)g; }
                }
            }
            for (int i = 0; i < blocks.Count; i++)
            {
                var b = blocks[i];
                if (b == null || b.Id == 0) continue;
                if (i < fertOf.Length && !IsSoil(i)) fertOf[i] = -1;
                var m = b.BlockMaterial;
                plant[i] = m == EnumBlockMaterial.Plant || m == EnumBlockMaterial.Snow;
                stone[i] = m == EnumBlockMaterial.Stone;
                if (b.Code.Domain == "game" && b.Code.Path.StartsWith("rock-"))
                {
                    string rock = b.Code.Path.Substring(5);
                    sandOf[i] = sapi.World.GetBlock(new AssetLocation("game:sand-" + rock))?.Id ?? 0;
                    gravelOf[i] = sapi.World.GetBlock(new AssetLocation("game:gravel-" + rock))?.Id ?? 0;
                    if (sandOf[i] != 0) sandIds.Add(sandOf[i]);
                    if (gravelOf[i] != 0) gravelIds.Add(gravelOf[i]);
                    if (sandOf[i] != 0 && gravelOf[i] != 0) sandToGravel[sandOf[i]] = gravelOf[i];
                }
            }
            clayId = sapi.World.GetBlock(new AssetLocation("game:rawclay-blue-none"))?.Id ?? 0;
            peatNone = sapi.World.GetBlock(new AssetLocation("game:peat-none"))?.Id ?? 0;
            peatSparse = sapi.World.GetBlock(new AssetLocation("game:peat-verysparse"))?.Id ?? 0;
            obsidianId = sapi.World.GetBlock(new AssetLocation("game:rock-obsidian"))?.Id ?? 0;
            scoriaId = sapi.World.GetBlock(new AssetLocation("game:rock-scoria"))?.Id ?? 0;
            glacierIceId = sapi.World.GetBlock(new AssetLocation("game:glacierice"))?.Id ?? 0;
            snowBlockId = sapi.World.GetBlock(new AssetLocation("game:snowblock"))?.Id ?? 0;
            // a content mod's loose pumice and cinders (Real World Asset Pack); without them pumice fields keep the ground vanilla
            // and the survey give them, and cinder ground is vanilla's scoria
            pumiceId = sapi.World.GetBlock(new AssetLocation("realworldassets:pumice"))?.Id ?? 0;
            cinderRedId = sapi.World.GetBlock(new AssetLocation("realworldassets:cinder-red"))?.Id ?? scoriaId;
            cinderBlackId = sapi.World.GetBlock(new AssetLocation("realworldassets:cinder-black"))?.Id ?? scoriaId;
            playaId = sapi.World.GetBlock(new AssetLocation("realworldassets:playa"))?.Id ?? 0;
            saltCrustId = sapi.World.GetBlock(new AssetLocation("realworldassets:saltcrust"))?.Id ?? 0;
            pumiceZones = Zones(PumiceFields);
            obsidianZones = Zones(ObsidianFlows);
            saltPanZones = Zones(SaltPans);
            clayPlayaZones = Zones(ClayPlayas);
            cinderZones = Zones(CinderCones);
            if (clayId == 0) log?.Invoke("Real World: game:rawclay-blue-none does not exist; no clay patches.");
            if (peatNone == 0 || peatSparse == 0) log?.Invoke("Real World: game:peat-none or peat-verysparse does not exist; no peat.");
        }

        // ---- the soil layers vanilla's block-layer pass lays (BlockLayersRaiseGuard calls Rewrite for every land column) ----

        /// <summary>The maps the rewrite reads besides the soil: the vegetation (its "barren" class, which LANDFIRE gives cliffs, scree and
        /// lava) and the geology (the rock of the ground).</summary>
        public void Attach(VegetationMap veg, VegetationMap geo)
        {
            vegetation = veg; geology = geo;
            barrenClass = ClassNamed(veg, "barren");
            iceClass = ClassNamed(veg, "ice");
            playaClass = ClassNamed(veg, "playa");
            graniteClass = ClassNamed(geo, "granite");
            foreach (var n in new[] { "salt_desert_scrub", "ca_salt_desert_scrub", "coastal_dune", "desert_sparse", "playa" }) { int c = ClassNamed(veg, n); if (c > 0) keepVanilla[c] = true; }
            if (barrenClass > 0) keepVanilla[barrenClass] = true;
        }

        readonly bool[] keepVanilla = new bool[256];

        static int ClassNamed(VegetationMap m, string name)
        {
            if (m == null) return 0;
            foreach (var kv in m.Names) if (kv.Value == name && kv.Key > 0 && kv.Key < 256) return kv.Key;
            return 0;
        }

        /// <summary>Rock types whose flows show as barren lava in the vegetation map: basalt, andesite and rhyolite (the geology's granite).</summary>
        bool VolcanicRock(int cls)
        {
            if (cls <= 0 || cls >= 100) return false;       // mapped bedrock only: not the fill under alluvium
            return geology.Names.TryGetValue(cls, out var n) && (n == "basalt" || n == "andesite" || n == "granite");
        }

        /// <summary>Obsidian flows (lat, lon, radius m): Newberry's Big Obsidian Flow, and Rock Mesa on South Sister (rhyolite and
        /// obsidian, about 2,000 years old). Both are barren in LANDFIRE.</summary>
        static readonly (double lat, double lon, double r)[] ObsidianFlows = { (43.6925, -121.2325, 1000), (44.0828, -121.7900, 700) };

        /// <summary>Bare cinder cones (lat, lon, radius m) whose barren ground is all cinders: Lava Butte, Belknap Crater, Little
        /// Belknap and Collier Cone. Elsewhere on the lava fields cinders come in patches where the soil survey says gravel.</summary>
        static readonly (double lat, double lon, double r)[] CinderCones =
            { (43.9172, -121.3572, 650), (44.2850, -121.8410, 1300), (44.2920, -121.8140, 450), (44.1680, -121.7830, 550) };

        /// <summary>
        /// Pumice fields (lat, lon, radius m): Mount Mazama's fall deposit, metres thick for tens of kilometres north-east of Crater
        /// Lake (the Pumice Desert, Diamond Lake, Chemult), centred off the caldera towards the north-east; and Newberry's caldera
        /// and the land east of it. The strength falls from 1 at the centre to 0 at the radius.
        /// </summary>
        static readonly (double lat, double lon, double r)[] PumiceFields = { (43.08, -121.98, 42000), (43.72, -121.20, 12000),
              // Mount St. Helens: the 1980 blast's Pumice Plain north of the crater (the strong, bare core) and the thin ashy
              // ground of the blast zone and the Toutle/Spirit Lake side around it (only bare or treeless ground turns to pumice)
              (46.25, -122.17, 4000), (46.26, -122.15, 11000) };

        readonly (double x, double z, double r)[] pumiceZones, obsidianZones, cinderZones, saltPanZones, clayPlayaZones;

        /// <summary>
        /// Dry lakes whose crust the climate cannot tell apart: Owens Lake (alkali crust, whitish) and Badwater (salt pan) are
        /// salt all over; Racetrack Playa is smooth mud clay with no crust (its climate is the same as Owens Lake's). lat, lon, radius m.
        /// </summary>
        static readonly (double lat, double lon, double r)[] SaltPans = { (36.40, -117.95, 14000), (36.23, -116.80, 9000) };
        static readonly (double lat, double lon, double r)[] ClayPlayas = { (36.68, -117.56, 6000) };

        (double, double, double)[] Zones((double lat, double lon, double r)[] list)
        {
            var z = new (double, double, double)[list.Length];
            for (int i = 0; i < list.Length; i++)
            {
                model.ToBlock(list[i].lat, list[i].lon, out double bx, out double bz);
                z[i] = (bx, bz, list[i].r);
            }
            return z;
        }

        /// <summary>How deep into a zone a column is: 1 at a centre, 0 at or past the radius (the most of all zones).</summary>
        static double Strength((double x, double z, double r)[] zones, int x, int z)
        {
            double best = 0;
            foreach (var (zx, zz, r) in zones)
            {
                double dx = x - zx, dz = z - zz;
                if (Math.Abs(dx) >= r || Math.Abs(dz) >= r) continue;
                double s = 1 - Math.Sqrt(dx * dx + dz * dz) / r;
                if (s > best) best = s;
            }
            return best;
        }

        /// <summary>A dry lake bed column. Vanilla calls ground below its sea level ocean floor (Death Valley's pan lies 85 m below the real sea
        /// level, so patches of Badwater kept vanilla's sand and sand slabs); a playa is laid there all the same.</summary>
        public bool IsPlaya(int x, int z) => vegetation != null && playaClass > 0 && playaId != 0 && vegetation.ClassAtBlock(x, z) == playaClass;

        /// <summary>
        /// Called after vanilla has chosen a column's soil layers (the list), in place of vanilla's climate alone, with the column's real
        /// soil, vegetation and rock:
        /// <list type="bullet">
        /// <item>lava: barren ground on basalt, andesite or rhyolite is bare rock, in patches the loose gravel of that rock (and scoria where the
        /// survey says gravel; obsidian over Big Obsidian Flow), never soil;</item>
        /// <item>steppe and grassland: where vanilla's dry climate laid only sand or gravel (or nothing) but the survey says loam, clay or peat,
        /// the column gets soil (the survey's fertility, a grass cover that follows the rain), as deep as the rescaled thickness says;</item>
        /// <item>desert: sand stays only where the survey says sand; where it says gravel, vanilla's sand becomes gravel; where it says rock (outcrop), the rock shows with patches of its gravel.</item>
        /// </list>
        /// <item>glaciers: LANDFIRE's snow and ice class is glacier ice, under a skin of snow where it is cold, at any temperature
        /// (vanilla lays ice only where its climate is polar, which leaves Rainier's and Mount Hood's lower glaciers bare rock).</item>
        /// <item>playas: LANDFIRE's dry lake beds are playa clay, salt-crusted where hot and dry (<see cref="Playa"/>).</item>
        /// Other cold ground (under -12 C: snow and ice layers) and vegetation classes of bare ground are left to vanilla.
        /// </summary>
        public void Rewrite(List<int> ids, int x, int z, float rainRel, float temp, int distToSea, int firstBlock)
        {
            if (vegetation == null || geology == null) return;
            int veg = vegetation.ClassAtBlock(x, z);
            if (veg == iceClass && iceClass > 0 && glacierIceId != 0)
            {
                Glacier(ids, x, z, temp);
                return;
            }
            if (temp < -12f) return;
            if (veg == playaClass && playaClass > 0 && playaId != 0)
            {
                Playa(ids, x, z, rainRel, temp);
                return;
            }
            int geo = geology.ClassAtBlock(x, z);
            bool barren = barrenClass > 0 && veg == barrenClass;
            // obsidian first: the flows are barren rhyolite, which the lava rule below would take (and did: no obsidian showed)
            if (obsidianId != 0 && (barren || geo == graniteClass && graniteClass > 0) && Strength(obsidianZones, x, z) > 0)
            {
                ids.Clear();
                Lava(ids, x, z, firstBlock, geo, true);
                Interlocked.Increment(ref LavaColumns);
                return;
            }
            double pumice = pumiceId == 0 ? 0 : Strength(pumiceZones, x, z);
            if (pumice > 0 && (barren || !(VegetationPlacement.Classes?[veg]?.HasTrees ?? true)) && Unit(x, z, 0x7C) < pumice * 2.2 + 0.15 * Noise(x, z, 0x7D, 8))
            {
                // bare or treeless ground in a pumice field: loose pumice, a few blocks deep (the Pumice Desert)
                ids.Clear();
                ids.Add(pumiceId); ids.Add(pumiceId);
                if (pumice > 0.3) ids.Add(pumiceId);
                Interlocked.Increment(ref PumiceColumns);
                return;
            }
            if (barren && VolcanicRock(geo))
            {
                ids.Clear();
                Lava(ids, x, z, firstBlock, geo, false);
                Interlocked.Increment(ref LavaColumns);
                return;
            }
            if (pumice > 0) PumiceSubsoil(ids, x, z, pumice);
            byte v = AtRemembered(x, z);
            if (v == 0 || veg >= 0 && veg < keepVanilla.Length && keepVanilla[veg]) return;
            int fert = (v - 1) % 4, tex = (v - 1) / 4;
            bool infertileFirst = ids.Count == 0 || sandIds.Contains(ids[0]) || gravelIds.Contains(ids[0]);
            if ((tex == 0 || tex == Clay || tex == Peat) && infertileFirst && temp > -7f)
            {
                int target = fert == 3 ? 4 : fert;
                int g = rainRel >= 0.33f ? 3 : rainRel >= 0.19f ? 2 : 1;
                int top = soil[target, g], sub = soil[target, 0];
                if (top == 0 || sub == 0) return;
                int n = Math.Max(1, Math.Min(4, (int)BlockLayersRaiseGuard.RescaledThickness(distToSea)));
                ids.Clear();
                ids.Add(top);
                for (int k = 1; k < n; k++) ids.Add(sub);
                Interlocked.Increment(ref SteppeColumns);
            }
            else if (tex == Rock && infertileFirst)
            {
                // survey rock (lithic bedrock within 30 cm, outcrop, badland) where vanilla's climate laid sand or gravel (every warm
                // desert): vanilla's 3-4 blocks of sand, turned to gravel, were a skin that read as sand over the outcrops. The rock shows,
                // with patches of its own loose gravel, as on lava (the sand and gravel are the rock's own, so a block of it stays in places)
                int gravel = firstBlock > 0 && firstBlock < gravelOf.Length ? gravelOf[firstBlock] : 0;
                ids.Clear();
                if (gravel != 0 && Noise(x, z, 0xB4, 6) > 0.35) ids.Add(gravel);
                Interlocked.Increment(ref BareRockColumns);
            }
            else if (tex == Gravel || tex == Rock)
            {
                bool any = false;
                for (int i = 0; i < ids.Count; i++)
                    if (sandToGravel.TryGetValue(ids[i], out int gr)) { ids[i] = gr; any = true; }
                if (any) Interlocked.Increment(ref DesertGravelColumns);
            }
        }

        /// <summary>A glacier column: snow over the ice where it is cold (the accumulation zone), bare ice lower down; the ice is
        /// 4 to 9 blocks of the ground's top (the terrain's height already is the ice's surface), thinner where the noise says.</summary>
        void Glacier(List<int> ids, int x, int z, float temp)
        {
            ids.Clear();
            if (snowBlockId != 0 && temp < -3f + 2f * (float)Noise(x, z, 0x81, 7)) ids.Add(snowBlockId);
            int n = 4 + (int)Math.Round(2.5 * (1 + Noise(x, z, 0x82, 16)));
            for (int k = 0; k < n; k++) ids.Add(glacierIceId);
            Interlocked.Increment(ref GlacierColumns);
        }

        /// <summary>
        /// A dry lake bed column: 3 or 4 blocks of playa clay, under a block of salt crust where the climate is hot and dry enough
        /// to leave salt at the surface. The salt's share rises from nothing at 11 C to all of the bed at 17 C, and from nothing at
        /// rain 0.16 (200 mm a year, ClimateMap.RainTable) to all of it at 0.08 (100 mm). It comes in pans some tens of blocks
        /// across, with white patches of efflorescence on any playa. Badwater, Owens and Soda Lake come out white (the first two by zone), Rogers
        /// partly crusted, Racetrack clay by zone, the Alvord Desert clay.
        /// </summary>
        void Playa(List<int> ids, int x, int z, float rainRel, float temp)
        {
            ids.Clear();
            double hot = Math.Max(0, Math.Min(1, (temp - 11) / 6.0)), dry = Math.Max(0, Math.Min(1, (0.16 - rainRel) / 0.08));
            double chance = Math.Max(0.05, hot * dry);
            if (Strength(clayPlayaZones, x, z) > 0) chance = 0;
            else if (Strength(saltPanZones, x, z) > 0) chance = 1;
            double field = 0.5 + 0.5 * Noise(x, z, 0x85, 48) + 0.12 * Noise(x, z, 0x86, 6);
            if (saltCrustId != 0 && chance > 0 && field < chance * 1.1)
            {
                ids.Add(saltCrustId);
                Interlocked.Increment(ref SaltColumns);
            }
            int n = Unit(x, z, 0x87) < 0.5 ? 3 : 4;
            for (int k = 0; k < n; k++) ids.Add(playaId);
            Interlocked.Increment(ref PlayaColumns);
        }

        /// <summary>Forest in a pumice field: the topsoil stays, the soil under it is pumice (the region's ashy, pumice soils).</summary>
        void PumiceSubsoil(List<int> ids, int x, int z, double strength)
        {
            if (ids.Count < 2 || !IsSoil(ids[0]) || Unit(x, z, 0x7E) >= strength * 2.5) return;
            for (int i = 1; i < ids.Count; i++) if (IsSoil(ids[i])) ids[i] = pumiceId;
            Interlocked.Increment(ref PumiceColumns);
        }

        /// <summary>The top of a lava column: nothing (the rock itself shows) with patches of its loose gravel; scoria where the survey says gravel.</summary>
        void Lava(List<int> ids, int x, int z, int firstBlock, int geo, bool obsidianFlow)
        {
            if (obsidianFlow && Noise(x, z, 0x78, 10) > -0.35)
            {
                ids.Add(obsidianId);
                if (Unit(x, z, 0x79) < 0.5) ids.Add(obsidianId);
                return;
            }
            int gravel = firstBlock > 0 && firstBlock < gravelOf.Length ? gravelOf[firstBlock] : 0;
            // cinders: all of a bare cinder cone, else patches where the survey says gravel (red over black, as on Lava Butte)
            bool cone = Strength(cinderZones, x, z) > 0;
            if (cinderRedId != 0 && (cone || AtRemembered(x, z) is byte sv && sv != 0 && (sv - 1) / 4 == Gravel && Noise(x, z, 0x7A, 5) > 0.6))
            {
                int top = Noise(x, z, 0x7B, 9) > 0 ? cinderRedId : cinderBlackId;
                ids.Add(top);
                if (cone) { ids.Add(top); ids.Add(cinderBlackId); }
                return;
            }
            if (gravel != 0 && Noise(x, z, 0x77, 6) > 0.25) ids.Add(gravel);
        }

        bool IsSoil(int id)
        {
            for (int f = 0; f < 5; f++)
                for (int g = 0; g < 4; g++)
                    if (soil[f, g] == id) return true;
            return false;
        }

        static int Index(int y, int lx, int lz) => ((y % 32) * 32 + lz) * 32 + lx;

        static int Get(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            int ci = y / 32;
            if (y < 0 || ci >= chunks.Length) return 0;
            return chunks[ci].Data.GetBlockIdUnsafe(Index(y, lx, lz));
        }

        static void Set(IWorldChunk[] chunks, int y, int lx, int lz, int id)
        {
            int ci = y / 32;
            if (y < 0 || ci >= chunks.Length || id == 0) return;
            chunks[ci].Data.SetBlockUnsafe(Index(y, lx, lz), id);
        }

        /// <summary>Smooth value noise in [-1, 1] (bilinear between hashed values every <see cref="Lattice"/> blocks).</summary>
        static double Noise(int x, int z, int salt, int lattice = Lattice)
        {
            int ix = (int)Math.Floor(x / (double)lattice), iz = (int)Math.Floor(z / (double)lattice);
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

        /// <summary>A repeatable number in [0, 1) for a block column.</summary>
        static double Unit(int x, int z, int salt) => (Hash(x, z, salt) + 1) / 2 * 0.999999;

        /// <summary>The soil value (fertility + 4 * texture, 0 none) at a block column, edges moved by the noise.</summary>
        public byte At(int x, int z)
        {
            int dx = (int)Math.Round(JitterBlocks * Noise(x, z, 0x61)), dz = (int)Math.Round(JitterBlocks * Noise(x, z, 0xB7));
            byte v = map.ClassAt(x + dx + 0.5, z + dz + 0.5);
            return v != 0 ? v : map.ClassAt(x + 0.5, z + 0.5);
        }

        /// <summary>Each thread's soil values (<see cref="At"/>) for the columns of the chunk it worked on last. The block-layer
        /// pass (<see cref="Rewrite"/>) and <see cref="Place"/> read the same columns one after the other on one thread: the
        /// value, two map samples and two noises, is worked out once. Keyed by the pass too (single player keeps the threads).</summary>
        sealed class Remembered { public SoilPass Of; public long Key = long.MinValue; public readonly byte[] V = new byte[1024]; public readonly bool[] Have = new bool[1024]; }
        static readonly ThreadLocal<Remembered> remembered = new ThreadLocal<Remembered>(() => new Remembered());

        /// <summary><see cref="At"/>, kept for the chunk (the same value, read once per column).</summary>
        byte AtRemembered(int x, int z)
        {
            var r = remembered.Value;
            long key = ((long)(x >> 5) << 32) ^ (uint)(z >> 5);
            if (r.Key != key || !ReferenceEquals(r.Of, this))
            {
                Array.Clear(r.Have);
                r.Key = key;
                r.Of = this;
            }
            int i = (z & 31) * 32 + (x & 31);
            if (!r.Have[i]) { r.V[i] = At(x, z); r.Have[i] = true; }
            return r.V[i];
        }

        /// <summary>Terrain pass, after vanilla's soil and the running water.</summary>
        public void Place(IChunkColumnGenerateRequest request)
        {
            int cx = request.ChunkX, cz = request.ChunkZ;
            if (!map.AnyIn(cx * 32 - 8, cz * 32 - 8, cx * 32 + 40, cz * 32 + 40)) return;
            var chunks = request.Chunks;
            var mapChunk = chunks[0].MapChunk;
            ushort[] terrain = mapChunk.WorldGenTerrainHeightMap, rain = mapChunk.RainHeightMap;
            int[] topRock = mapChunk.TopRockIdMap;
            int top = chunks.Length * 32 - 2;
            int sea = model.SeaLevel - 1;
            for (int lz = 0; lz < 32; lz++)
            {
                for (int lx = 0; lx < 32; lx++)
                {
                    int i2 = lz * 32 + lx;
                    int y = terrain[i2];
                    if (y < 2 || y > top || rain[i2] != y) continue;
                    int x = cx * 32 + lx, z = cz * 32 + lz;
                    // dry ground under the sea's surface level is a basin the sea does not reach (docs/FORMAT.md "Basins"): soil as anywhere
                    if (y < sea && !model.InBasin(x + 0.5, z + 0.5)) continue;
                    int id = Get(chunks, y, lx, lz);
                    if (id <= 0 || id >= fertOf.Length || fertOf[id] < 0 || !IsSoilFast(id)) continue;
                    byte v = AtRemembered(x, z);
                    if (v == 0) continue;
                    int fert = (v - 1) % 4, tex = (v - 1) / 4;
                    // the rock to show or to make sand and gravel of: the first stone under the soil, else the column's top rock
                    int rock = RockUnder(chunks, y, lx, lz, topRock != null ? topRock[i2] : 0);
                    Interlocked.Increment(ref Columns);
                    Interlocked.Increment(ref Textures[Math.Min(tex, 5)]);
                    int grass = grassOf[id];
                    bool sparse = grass <= 2;
                    int oldFert = fertOf[id];
                    Interlocked.Increment(ref Before[oldFert]);
                    bool done = false;
                    switch (tex)
                    {
                        case Sand:
                            if (sparse && sandOf.Length > rock && rock > 0 && sandOf[rock] != 0 && Unit(x, z, 0x81) < 0.85)
                            {
                                ClearPlant(chunks, y + 1, lx, lz);
                                int n = Unit(x, z, 0x82) < 0.5 ? 1 : 2;
                                for (int k = 0; k < n; k++) Set(chunks, y - k, lx, lz, sandOf[rock]);
                                Interlocked.Increment(ref SandColumns);
                                done = true;
                            }
                            break;
                        case Gravel:
                            if (gravelOf.Length > rock && rock > 0 && gravelOf[rock] != 0)
                            {
                                bool any = false;
                                if (sparse && Noise(x, z, 0x91, 6) > 0.35)
                                {
                                    ClearPlant(chunks, y + 1, lx, lz);
                                    Set(chunks, y, lx, lz, gravelOf[rock]);
                                    done = true; any = true;
                                }
                                if (Noise(x, z, 0x92, 9) > -0.15 && Get(chunks, y - 1, lx, lz) is int below && below > 0 && below < fertOf.Length && fertOf[below] >= 0)
                                {
                                    Set(chunks, y - 1, lx, lz, gravelOf[rock]);
                                    if (Unit(x, z, 0x93) < 0.5 && fertOf[Math.Max(0, Get(chunks, y - 2, lx, lz))] >= 0) Set(chunks, y - 2, lx, lz, gravelOf[rock]);
                                    any = true;
                                }
                                if (any) Interlocked.Increment(ref GravelColumns);
                            }
                            break;
                        case Clay:
                            if (clayId != 0 && Noise(x, z, 0xA1, 10) > -0.1)
                            {
                                bool any = false;
                                int below = Get(chunks, y - 1, lx, lz);
                                if (below > 0 && below < fertOf.Length && fertOf[below] >= 0) { Set(chunks, y - 1, lx, lz, clayId); any = true; }
                                int below2 = Get(chunks, y - 2, lx, lz);
                                if (any && Unit(x, z, 0xA2) < 0.4 && below2 > 0 && below2 < fertOf.Length && fertOf[below2] >= 0) Set(chunks, y - 2, lx, lz, clayId);
                                if (any) Interlocked.Increment(ref ClayColumns);
                            }
                            break;
                        case Peat:
                            if (peatNone != 0 && peatSparse != 0 && Flat(terrain, lx, lz, y))
                            {
                                ClearPlant(chunks, y + 1, lx, lz);
                                Set(chunks, y, lx, lz, grass == 0 ? peatNone : peatSparse);
                                for (int k = 1; k <= 2; k++)
                                {
                                    int b = Get(chunks, y - k, lx, lz);
                                    if (b > 0 && b < fertOf.Length && fertOf[b] >= 0) Set(chunks, y - k, lx, lz, peatNone);
                                }
                                Interlocked.Increment(ref PeatColumns);
                                done = true;
                            }
                            break;
                        case Rock:
                            if (rock > 0 && rock < stone.Length && stone[rock])
                            {
                                // a skin of soil on the rock; where the ground is steep and in patches, the rock shows
                                bool steep = Steep(terrain, lx, lz, y) && Noise(x, z, 0xB1, 9) > -0.2;
                                if (ThinSoil(chunks, y, lx, lz, rock, steep ? 0 : 1))
                                {
                                    if (steep) ClearPlant(chunks, y + 1, lx, lz);
                                    Interlocked.Increment(ref RockColumns);
                                    done = steep;
                                }
                            }
                            break;
                    }
                    if (done) continue;
                    // the column's soil takes the survey's fertility, keeping the grass coverage (the survey's 0..3 are
                    // vanilla's very low, low, medium and high: index 4, since 3 is compost, which stays as it is)
                    int target = fert == 3 ? 4 : fert;
                    if (oldFert != 3)
                    {
                        // the subsoil too, whatever vanilla's climate gave each layer
                        for (int k = 0; k < MaxSoil && y - k > 1; k++)
                        {
                            int b = Get(chunks, y - k, lx, lz);
                            if (b <= 0 || b >= fertOf.Length || fertOf[b] < 0) break;
                            int nb = soil[target, grassOf[b]];
                            if (nb != 0 && nb != b) Set(chunks, y - k, lx, lz, nb);
                        }
                        if (target != oldFert) Interlocked.Increment(ref FertilityChanged);
                    }
                    Interlocked.Increment(ref After[oldFert == 3 ? 3 : target]);
                }
            }
            long n2 = Interlocked.Increment(ref Chunks);
            if (n2 % 500 == 0) log?.Invoke(Summary());
        }

        bool IsSoilFast(int id) => id < fertOf.Length && fertOf[id] >= 0 && (soilIds ??= BuildSoilIds()).Contains(id);
        HashSet<int> soilIds;
        HashSet<int> BuildSoilIds()
        {
            var s = new HashSet<int>();
            for (int f = 0; f < 5; f++) for (int g = 0; g < 4; g++) if (soil[f, g] != 0) s.Add(soil[f, g]);
            return s;
        }

        static readonly string[] TextureNames = { "loam", "sand", "gravel", "clay", "peat", "rock" };

        /// <summary>
        /// <c>/rwsoil lat lon</c>: the survey's class at a place (as the game reads it, edges moved) and the blocks of the
        /// column from 10 blocks under its top up to 2 over it. For checking the pass.
        /// </summary>
        public static void RegisterCommand(ICoreServerAPI api, TerrainModel model, Func<SoilPass> pass)
        {
            api.ChatCommands.Create("rwsoil")
                .WithDescription("The soil class and the top blocks at a latitude and longitude: /rwsoil <lat> <lon>")
                .RequiresPrivilege(Privilege.controlserver)
                .WithArgs(api.ChatCommands.Parsers.Double("lat"), api.ChatCommands.Parsers.Double("lon"))
                .HandleWith(args =>
                {
                    model.ToBlock((double)args[0], (double)args[1], out double fx, out double fz);
                    int x = (int)Math.Floor(fx), z = (int)Math.Floor(fz);
                    var sp = pass();
                    if (sp == null) return TextCommandResult.Error("The soil pass is not ready yet.");
                    byte v = sp.At(x, z);
                    var ba = api.World.BlockAccessor;
                    int top = ba.GetTerrainMapheightAt(new BlockPos(x, 0, z));
                    var sb = new System.Text.StringBuilder();
                    sb.Append(v == 0 ? "soil: no data" : $"soil: {TextureNames[Math.Min(5, (v - 1) / 4)]}, fertility {Fert[(v - 1) % 4 == 3 ? 4 : (v - 1) % 4]} ({v});");
                    sb.Append($" top {top}:");
                    for (int y = top + 2; y >= top - 10; y--)
                        sb.Append(' ').Append(y - top).Append('=').Append(ba.GetBlock(new BlockPos(x, y, z)).Code.Path);
                    return TextCommandResult.Success(sb.ToString());
                });
        }

        /// <summary>One line with the counts, for the log.</summary>
        public string Summary() =>
            $"Real World soil: {Columns} columns in {Chunks} chunks; surface fertility before (very low/low/medium/-/high) " +
            $"{Before[0]}/{Before[1]}/{Before[2]}/{Before[3]}/{Before[4]}, after {After[0]}/{After[1]}/{After[2]}/{After[3]}/{After[4]}; " +
            $"textures loam {Textures[0]}, sand {SandColumns}/{Textures[1]}, gravel {GravelColumns}/{Textures[2]}, clay {ClayColumns}/{Textures[3]}, peat {PeatColumns}/{Textures[4]}, rock {RockColumns}/{Textures[5]}; block layers rewritten: lava {LavaColumns}, pumice {PumiceColumns}, steppe soil {SteppeColumns}, sand to gravel {DesertGravelColumns}, bare survey rock {BareRockColumns}, glacier {GlacierColumns}, playa {PlayaColumns} (salt {SaltColumns})";

        /// <summary>The first stone under the soil (at most <see cref="MaxSoil"/> blocks down), else the column's top rock.</summary>
        int RockUnder(IWorldChunk[] chunks, int y, int lx, int lz, int topRock)
        {
            for (int k = 0; k < MaxSoil && y - k > 1; k++)
            {
                int id = Get(chunks, y - k, lx, lz);
                if (id > 0 && id < stone.Length && stone[id]) return id;
            }
            return topRock;
        }

        /// <summary>The soil of the column down to the rock becomes that rock, all but the top <paramref name="keep"/> blocks.</summary>
        bool ThinSoil(IWorldChunk[] chunks, int y, int lx, int lz, int rock, int keep)
        {
            int k = 0;
            for (; k < MaxSoil && y - k > 1; k++)
            {
                int id = Get(chunks, y - k, lx, lz);
                if (id <= 0 || id >= fertOf.Length) return false;
                if (stone[id]) break;
                if (fertOf[id] < 0 && !IsLooseGround(id)) return false;
            }
            if (k <= keep || k >= MaxSoil) return false;
            for (int j = keep; j < k; j++) Set(chunks, y - j, lx, lz, rock);
            return true;
        }

        bool IsLooseGround(int id) => id == clayId || id == peatNone || id == peatSparse
            || (id < sandOf.Length && Array.IndexOf(sandOf, id) >= 0) || (id < gravelOf.Length && Array.IndexOf(gravelOf, id) >= 0);

        void ClearPlant(IWorldChunk[] chunks, int y, int lx, int lz)
        {
            int id = Get(chunks, y, lx, lz);
            if (id > 0 && id < plant.Length && plant[id]) Set(chunks, y, lx, lz, 0);
        }

        /// <summary>No neighbour in the chunk more than a block away in height: wet flats and benches.</summary>
        static bool Flat(ushort[] t, int lx, int lz, int y)
        {
            for (int dz = -1; dz <= 1; dz++)
                for (int dx = -1; dx <= 1; dx++)
                {
                    int x = lx + dx, z = lz + dz;
                    if (x < 0 || x > 31 || z < 0 || z > 31) continue;
                    if (Math.Abs(t[z * 32 + x] - y) > 1) return false;
                }
            return true;
        }

        /// <summary>Steeper than about 35 degrees towards some neighbour two blocks away in the chunk.</summary>
        static bool Steep(ushort[] t, int lx, int lz, int y)
        {
            int[] d = { -2, 2 };
            foreach (int s in d)
            {
                if (lx + s >= 0 && lx + s <= 31 && Math.Abs(t[lz * 32 + lx + s] - y) >= 2) return true;
                if (lz + s >= 0 && lz + s <= 31 && Math.Abs(t[(lz + s) * 32 + lx] - y) >= 2) return true;
            }
            return false;
        }
    }
}
