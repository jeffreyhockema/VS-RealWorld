using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Ores, minerals, rock strata, underground structures and the deep drifter tiers at vanilla's depth below the real
    /// ground (docs/GAMEPLAY.md, "Ores and minerals"). Vanilla ties them to fixed heights: deposits to sea level or to a share
    /// of the terrain height, strata thicknesses and deposit counts to the world's height, underground ruins to y 8 up to the
    /// ground, drifter tiers to y relative to sea level. In a world 1,500 or more blocks tall with ridges hundreds of metres
    /// above the sea, that puts iron 300 to 450 blocks under the Coast Range and smears the rest over the whole height.
    ///
    /// The fix is one rule for all of them: every column is treated as a vanilla column (a 256-block world, sea level 110)
    /// whose ground is at <see cref="VanillaTop"/>, at most <see cref="GroundAboveSea"/> above the sea, lifted by
    /// <see cref="Offset"/> to the real ground. Below it, down to y 1, is the plain base rock. Low ground (the coast,
    /// estuaries) has no offset and is vanilla's column as it stands. Vanilla's own generators still do the work; these
    /// patches only move where they put things, and run only in Real World worlds:
    /// <list type="bullet">
    /// <item>GenDeposits: the disc generators' heights (sea level, surface and anywhere), their counts per chunk (no ×height/256),
    /// and the prospecting pick's reading of them; fallback hosts and deposits from realworld:config/ores.json.</item>
    /// <item>GenRockStrataNew: strata as thick as in a 256-block world, laid in the vanilla column.</item>
    /// <item>WorldGenStructure: underground structures with no set depth (translocators, underground ruins, lakes, vugs).</item>
    /// <item>The entity spawner: drifters, shivers and bowtorns take the tier that fits the vanilla depth.</item>
    /// </list>
    /// Saltpeter (a sea-level deposit of coatings in cave air) moves too; <see cref="SaltpeterGuard"/> tests its y window
    /// on the vanilla column's y (<see cref="VanillaY"/>), so it lands at vanilla's cave depth under hills as under lowlands.
    /// </summary>
    public class OreDepthSystem : ModSystem
    {
        /// <summary>Set while a Real World world is loaded (server).</summary>
        public static volatile bool Active;
        /// <summary>The ground of a typical vanilla spawn, in blocks above the sea (vanilla spawns sit on lowland 0 to 30
        /// above it; docs/reviews/progression-checklist.md), and the highest ground a column is treated as having. Everything
        /// vanilla puts at a depth below its ground goes that far below ours. 30 put iron and cave saltpeter 15 blocks deeper
        /// than at a vanilla spawn, half of the saltpeter window beyond 100 blocks down.</summary>
        public const int GroundAboveSea = 15;
        public const int VanillaMapHeight = 256;
        /// <summary>Deposits whose height another part of the mod looks after (none now).</summary>
        static readonly HashSet<string> Skip = new HashSet<string>();

        public static int SeaLevel = 110;
        static int mapSizeY = 256;
        /// <summary>This world's height limits are real heights (<see cref="WorldParams.HeightRules"/>).</summary>
        static bool heightRules;
        static Harmony harmony;
        static ILogger log;
        static GenStructures genStructures;
        ICoreServerAPI sapi;
        readonly Dictionary<AssetLocation, EntityProperties[]> families = new Dictionary<AssetLocation, EntityProperties[]>();
        // the spawner asks from the main thread and from the chunk thread (worldgen spawns): a thread-safe generator
        static Random SpawnRand => Random.Shared;

        public override double ExecuteOrder() => 0.71;
        public override bool ShouldLoad(EnumAppSide side) => side == EnumAppSide.Server;

        /// <summary>The vanilla column's ground for a real ground height (both y of the top block).</summary>
        public static int VanillaTop(int s) => Math.Min(s, SeaLevel + GroundAboveSea);
        /// <summary>How far a column's vanilla underground is lifted: real ground minus the vanilla column's ground.</summary>
        public static int Offset(int s) => s - VanillaTop(s);
        static int Offset(IMapChunk mc, int lx, int lz)
        {
            var h = mc?.WorldGenTerrainHeightMap;
            return h == null ? 0 : Offset(h[lz * 32 + lx]);
        }

        public override void StartPre(ICoreAPI api)
        {
            if (api is not ICoreServerAPI) return;
            var rw = api.ModLoader.GetModSystem<RealWorldSystem>();
            if (rw == null || !rw.Active || rw.Params == null) return;
            SeaLevel = rw.Params.SeaLevel;
            mapSizeY = rw.Params.MapSizeY;
            heightRules = rw.Params.HeightRules >= 1;
            log = Mod.Logger;
            // vanilla's private fields are bound here, in a Real World world only (not when the type is first touched, which
            // happens in every world): a game update that renames one turns the feature off instead of breaking other worlds
            if (!BindFields()) return;
            Active = true;
            Patch();
            UndergroundHeights.Patch(rw.Params, log);
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            if (!Active) return;
            genStructures = api.ModLoader.GetModSystem<GenStructures>();
            api.Event.ServerRunPhase(EnumServerRunPhase.RunGame, BuildFamilies);
            api.Event.OnTrySpawnEntity += OnTrySpawnEntity;
            OreSurvey.Register(api);
        }

        public override void Dispose()
        {
            if (sapi != null && Active) sapi.Event.OnTrySpawnEntity -= OnTrySpawnEntity;
            UndergroundHeights.Unpatch();
            harmony?.UnpatchAll("realworld.oredepth");
            harmony = null;
            Active = false;
            genStructures = null;
            OreConfig.logged = 0;
            // /rwores reports this world's: in single player the statics outlive it
            Placed.Clear();
            TierSwaps.Clear();
        }

        // ---------------------------------------------------------------------------------------------------------------
        // patches

        static AccessTools.FieldRef<DepositGeneratorBase, DepositVariant> _fVariant;

        static AccessTools.FieldRef<DepositGeneratorBase, DepositVariant> fVariant => _fVariant ??= AccessTools.FieldRefAccess<DepositGeneratorBase, DepositVariant>("variant");
        static AccessTools.FieldRef<DepositVariant, DepositVariant> _fParent;
        static AccessTools.FieldRef<DepositVariant, DepositVariant> fParent => _fParent ??= AccessTools.FieldRefAccess<DepositVariant, DepositVariant>("parentDeposit");
        static AccessTools.FieldRef<GenDeposits, NormalizedSimplexNoise> _fShapeNoise;
        static AccessTools.FieldRef<GenDeposits, NormalizedSimplexNoise> fShapeNoise => _fShapeNoise ??= AccessTools.FieldRefAccess<GenDeposits, NormalizedSimplexNoise>("depositShapeDistortNoise");
        static AccessTools.FieldRef<DiscDepositGenerator, Dictionary<int, ResolvedDepositBlock>> _fPlace;
        static AccessTools.FieldRef<DiscDepositGenerator, Dictionary<int, ResolvedDepositBlock>> fPlace => _fPlace ??= AccessTools.FieldRefAccess<DiscDepositGenerator, Dictionary<int, ResolvedDepositBlock>>("placeBlockByInBlockId");
        static AccessTools.FieldRef<DiscDepositGenerator, Dictionary<int, ResolvedDepositBlock>> _fSurface;
        static AccessTools.FieldRef<DiscDepositGenerator, Dictionary<int, ResolvedDepositBlock>> fSurface => _fSurface ??= AccessTools.FieldRefAccess<DiscDepositGenerator, Dictionary<int, ResolvedDepositBlock>>("surfaceBlockByInBlockId");
        static AccessTools.FieldRef<GenStructures, ushort[]> _fStructHeight;
        static AccessTools.FieldRef<GenStructures, ushort[]> fStructHeight => _fStructHeight ??= AccessTools.FieldRefAccess<GenStructures, ushort[]>("heightmap");

        static bool BindFields()
        {
            try
            {
                _ = fVariant;
                _ = fParent;
                _ = fShapeNoise;
                _ = fPlace;
                _ = fSurface;
                _ = fStructHeight;
                _ = sHeight;
                _ = sMapChunk;
                _ = sRdx;
                _ = sRdz;
                _ = sRegionChunks;
                _ = sMap;
                _ = sLerpInv;
                _ = sInRegionX;
                _ = sInRegionZ;
                _ = sDistX;
                _ = sDistZ;
                _ = sStrata;
                _ = sMaxT;
                _ = sCurT;
                return true;
            }
            catch (Exception e)
            {
                log.Error("Real World: ore depths are off: a private field of vanilla's deposit or strata generator was not found ({0}); ores sit at vanilla's absolute heights.", e.Message);
                return false;
            }
        }

        static void Patch()
        {
            if (harmony != null) return;
            harmony = new Harmony("realworld.oredepth");
            void P(Type t, string name, string prefix = null, string postfix = null)
            {
                var m = AccessTools.Method(t, name);
                if (m == null) { log.Warning("Real World: {0}.{1} was not found; ores may sit at vanilla's absolute heights.", t.Name, name); return; }
                harmony.Patch(m, prefix: prefix == null ? null : new HarmonyMethod(typeof(OreDepthSystem), prefix),
                    postfix: postfix == null ? null : new HarmonyMethod(typeof(OreDepthSystem), postfix));
            }
            P(typeof(GenDeposits), nameof(GenDeposits.initAssets), nameof(InitAssetsPrefix), nameof(InitAssetsPostfix));
            P(typeof(FollowSurfaceDiscGenerator), "loadYPosAndThickness", postfix: nameof(SurfaceYPostfix));
            P(typeof(FollowSealevelDiscGenerator), "loadYPosAndThickness", postfix: nameof(ShiftYPostfix));
            P(typeof(AnywhereDiscGenerator), "loadYPosAndThickness", postfix: nameof(ShiftYPostfix));
            P(typeof(DiscDepositGenerator), nameof(DiscDepositGenerator.GetPropickReading), prefix: nameof(PropickPrefix));
            P(typeof(GenRockStrataNew), nameof(GenRockStrataNew.genBlockColumn), prefix: nameof(StrataPrefix));
            P(typeof(WorldGenStructure), "TryGenerate", prefix: nameof(StructurePrefix), postfix: nameof(StructurePostfix));
        }

        /// <summary>Whether a generator's heights are moved (a child deposit goes with its parent).</summary>
        static bool Remapped(DepositGeneratorBase gen)
        {
            if (gen is ChildDepositGenerator)
            {
                var v = fVariant(gen);
                var p = v == null ? null : fParent(v);
                return p?.GeneratorInst != null && p.GeneratorInst != gen && Remapped(p.GeneratorInst);
            }
            if (gen is not (FollowSurfaceDiscGenerator or FollowSealevelDiscGenerator or AnywhereDiscGenerator)) return false;
            string code = fVariant(gen)?.Code;
            return code == null || !Skip.Contains(code);
        }

        /// <summary>The sea level the disc generators are about to scale their heights by (vanilla's 0.43 × world height until
        /// Real World sets the real one when the world is ready).</summary>
        public static void InitAssetsPrefix(out int __state) => __state = TerraGenConfig.seaLevel;

        public static void InitAssetsPostfix(GenDeposits __instance, ICoreServerAPI __0, bool __1, int __state)
        {
            if (!Active || __instance.Deposits == null) return;
            try { OreConfig.Apply(__instance, __0, __1, __state); }
            catch (Exception e) { log?.Error("Real World: the ore and deposit settings could not be applied: {0}", e); }
        }

        /// <summary>
        /// Heights and counts of the disc deposits, in the vanilla column: sea-level deposits get vanilla's sea level (their
        /// heights were scaled by the sea level of the moment, <paramref name="initSea"/>), anywhere-deposits a 256-block
        /// world, and none of them more tries for a taller world (each column holds one vanilla column's worth), except
        /// deposits in cave air, whose caves a taller world spreads thinner.
        /// </summary>
        internal static void ScaleToVanillaColumn(DepositVariant v, int initSea, int worldHeight, ref int moved)
        {
            var gen = v.GeneratorInst;
            if (heightRules && v.Climate != null)
            {
                v.Climate.MinY = HeightLimit(v.Climate.MinY, worldHeight, false);
                v.Climate.MaxY = HeightLimit(v.Climate.MaxY, worldHeight, true);
            }
            // surface-bound deposits (clay, peat, compost soil, alluvial gravel) sit just under the ground whatever the world's
            // height, so a taller world must not give them more tries: vanilla's ×height/256 would make clay and peat ~6× as common
            if (gen is FollowSurfaceBelowDiscGenerator or AlluvialDepositGenerator) { v.ScaleWithWorldheight = false; return; }
            if (gen == null || !Remapped(gen)) return;
            switch (gen)
            {
                case FollowSealevelDiscGenerator sl when initSea > 0 && initSea != SeaLevel:
                    sl.YPosRel.avg *= (float)SeaLevel / initSea;
                    sl.YPosRel.var *= (float)SeaLevel / initSea;
                    break;
                case AnywhereDiscGenerator aw when worldHeight > 0 && worldHeight != VanillaMapHeight:
                    aw.YPosRel.avg *= (float)VanillaMapHeight / worldHeight;
                    aw.YPosRel.var *= (float)VanillaMapHeight / worldHeight;
                    break;
            }
            // cave-air deposits (saltpeter) keep vanilla's ×height/256 tries: vanilla's caves start anywhere from y 8 to the top
            // of the world, so a 1,500-block world has a sixth of the cave air in any 256-block band, and as many more discs
            // are needed to coat as many cave walls as a vanilla column has
            // (worlds with HeightRules 1 have vanilla's caves in that band, so vanilla's tries: UndergroundHeights)
            v.ScaleWithWorldheight = !UndergroundHeights.CavesLifted && gen is DiscDepositGenerator d && d.InBlock?.Code?.Path == "air";
            // vanilla skips every block more than MaxYRoughness (default 999) from the deposit centre's y, which for these
            // generators is 0 or the unlifted height: above y 1,000 (Marys Peak, the Cascades) nothing would be placed
            if (gen is DiscDepositGenerator disc && disc.MaxYRoughness >= 999) disc.MaxYRoughness = int.MaxValue;
            moved++;
        }

        /// <summary>
        /// A deposit's climate height limit (1 is the sea, 2 the world's top) in a world of another height. Above the sea vanilla's share of
        /// 146 blocks is a height in blocks: halite's 1.1 keeps its salt beds within 15 m of the sea, where a vanilla desert's floor lies. The
        /// vanilla column's ground is never higher than that (<see cref="GroundAboveSea"/>), so such a limit holds for every real ground and is
        /// opened: the deposit's temperature, rain and flat ground decide. A lower one is kept as the height it is, not as a share of the world.
        /// </summary>
        public static float HeightLimit(float rel, int worldHeight, bool max)
        {
            if (!(rel > 1) || worldHeight <= VanillaMapHeight) return rel;
            double h = (rel - 1.0) * (VanillaMapHeight - SeaLevel);
            if (max && h >= GroundAboveSea - 1) return float.MaxValue;
            return (float)(1 + h / (worldHeight - SeaLevel));
        }

        /// <summary>Surface deposits: vanilla's share of the vanilla column's height, below the real ground.</summary>
        public static void SurfaceYPostfix(DiscDepositGenerator __instance, IMapChunk __0, int __1, int __2, BlockPos __3, float ___ypos)
        {
            if (!Active || !Remapped(__instance)) return;
            var h = __0?.WorldGenTerrainHeightMap;
            if (h == null) return;
            int s = h[__2 * 32 + __1], sv = VanillaTop(s);
            if (sv == s) return;
            int distort = (int)(___ypos * s) - __3.Y;
            __3.Y = (int)(___ypos * sv) + (s - sv) - distort;
        }

        /// <summary>Sea-level and anywhere deposits: their vanilla height, lifted with the column.</summary>
        public static void ShiftYPostfix(DiscDepositGenerator __instance, IMapChunk __0, int __1, int __2, BlockPos __3)
        {
            if (!Active || !Remapped(__instance)) return;
            int d = Offset(__0, __1, __2);
            __3.Y += d;
            lastX = __3.X; lastZ = __3.Z; lastOffset = d;
        }

        /// <summary>The column a disc deposit is placing into on this thread, and its offset (blocks placed by a block
        /// callback, saltpeter's coatings, come right after their column's height).</summary>
        [ThreadStatic] static int lastX, lastZ, lastOffset;

        /// <summary>
        /// A position's y in its vanilla column (y minus the column's offset), for vanilla rules on absolute heights such as
        /// saltpeter's y window. Outside Real World worlds, or where the column is not known, the y itself.
        /// </summary>
        public static int VanillaY(IBlockAccessor ba, BlockPos pos)
        {
            if (!Active || pos == null) return pos?.Y ?? 0;
            if (pos.X == lastX && pos.Z == lastZ) return pos.Y - lastOffset;
            var h = ba?.GetMapChunkAtBlockPos(pos)?.WorldGenTerrainHeightMap;
            return h == null ? pos.Y : pos.Y - Offset(h[GameMath.Mod(pos.Z, 32) * 32 + GameMath.Mod(pos.X, 32)]);
        }

        /// <summary>
        /// The prospecting pick's density reading, as vanilla reads it in the vanilla column: the deposit's height range
        /// lifted with the column, and the share of ore-bearing rock in it over the vanilla column's height (vanilla
        /// divides by the real height, which would read a 600-block ridge as a quarter of what is there).
        /// </summary>
        public static bool PropickPrefix(DiscDepositGenerator __instance, BlockPos __0, int __1, int[] __2, ref double __3, ref double __4)
        {
            if (!Active || __0 == null || __2 == null || !Remapped(__instance)) return true;
            int s = __instance.Api.World.BlockAccessor.GetTerrainMapheightAt(__0);
            int sv = Math.Max(1, VanillaTop(s)), d = s - sv;
            if (d <= 0) return true;
            var vpos = __0.Copy();
            vpos.Y -= d;
            __instance.GetYMinMax(vpos, out double miny, out double maxy);
            miny += d; maxy += d;
            var bearing = new HashSet<int>(__instance.GetBearingBlocks());
            int n = 0;
            for (int j = Math.Max(0, (int)Math.Ceiling(miny)); j < __2.Length && j <= maxy; j++)
                if (bearing.Contains(__2[j])) n++;
            double total = (__1 & 0xFF) / 255.0 * n / sv;
            __4 = total;
            __3 = total * __instance.absAvgQuantity / (sv * 1024.0) * 1000.0;
            return false;
        }

        static AccessTools.FieldRef<GenRockStrataNew, ushort[]> _sHeight;

        static AccessTools.FieldRef<GenRockStrataNew, ushort[]> sHeight => _sHeight ??= AccessTools.FieldRefAccess<GenRockStrataNew, ushort[]>("heightMap");
        static AccessTools.FieldRef<GenRockStrataNew, IMapChunk> _sMapChunk;
        static AccessTools.FieldRef<GenRockStrataNew, IMapChunk> sMapChunk => _sMapChunk ??= AccessTools.FieldRefAccess<GenRockStrataNew, IMapChunk>("mapChunk");
        static AccessTools.FieldRef<GenRockStrataNew, int> _sRdx;
        static AccessTools.FieldRef<GenRockStrataNew, int> sRdx => _sRdx ??= AccessTools.FieldRefAccess<GenRockStrataNew, int>("rdx");
        static AccessTools.FieldRef<GenRockStrataNew, int> _sRdz;
        static AccessTools.FieldRef<GenRockStrataNew, int> sRdz => _sRdz ??= AccessTools.FieldRefAccess<GenRockStrataNew, int>("rdz");
        static AccessTools.FieldRef<GenRockStrataNew, int> _sRegionChunks;
        static AccessTools.FieldRef<GenRockStrataNew, int> sRegionChunks => _sRegionChunks ??= AccessTools.FieldRefAccess<GenRockStrataNew, int>("regionChunkSize");
        static AccessTools.FieldRef<GenRockStrataNew, LerpedWeightedIndex2DMap> _sMap;
        static AccessTools.FieldRef<GenRockStrataNew, LerpedWeightedIndex2DMap> sMap => _sMap ??= AccessTools.FieldRefAccess<GenRockStrataNew, LerpedWeightedIndex2DMap>("map");
        static AccessTools.FieldRef<GenRockStrataNew, float> _sLerpInv;
        static AccessTools.FieldRef<GenRockStrataNew, float> sLerpInv => _sLerpInv ??= AccessTools.FieldRefAccess<GenRockStrataNew, float>("lerpMapInv");
        static AccessTools.FieldRef<GenRockStrataNew, float> _sInRegionX;
        static AccessTools.FieldRef<GenRockStrataNew, float> sInRegionX => _sInRegionX ??= AccessTools.FieldRefAccess<GenRockStrataNew, float>("chunkInRegionX");
        static AccessTools.FieldRef<GenRockStrataNew, float> _sInRegionZ;
        static AccessTools.FieldRef<GenRockStrataNew, float> sInRegionZ => _sInRegionZ ??= AccessTools.FieldRefAccess<GenRockStrataNew, float>("chunkInRegionZ");
        static AccessTools.FieldRef<GenRockStrataNew, SimplexNoise> _sDistX;
        static AccessTools.FieldRef<GenRockStrataNew, SimplexNoise> sDistX => _sDistX ??= AccessTools.FieldRefAccess<GenRockStrataNew, SimplexNoise>("distort2dx");
        static AccessTools.FieldRef<GenRockStrataNew, SimplexNoise> _sDistZ;
        static AccessTools.FieldRef<GenRockStrataNew, SimplexNoise> sDistZ => _sDistZ ??= AccessTools.FieldRefAccess<GenRockStrataNew, SimplexNoise>("distort2dz");
        static AccessTools.FieldRef<GenRockStrataNew, RockStrataConfig> _sStrata;
        static AccessTools.FieldRef<GenRockStrataNew, RockStrataConfig> sStrata => _sStrata ??= AccessTools.FieldRefAccess<GenRockStrataNew, RockStrataConfig>("strata");
        static AccessTools.FieldRef<GenRockStrataNew, float[]> _sMaxT;
        static AccessTools.FieldRef<GenRockStrataNew, float[]> sMaxT => _sMaxT ??= AccessTools.FieldRefAccess<GenRockStrataNew, float[]>("rockGroupMaxThickness");
        static AccessTools.FieldRef<GenRockStrataNew, int[]> _sCurT;
        static AccessTools.FieldRef<GenRockStrataNew, int[]> sCurT => _sCurT ??= AccessTools.FieldRefAccess<GenRockStrataNew, int[]>("rockGroupCurrentThickness");

        /// <summary>The province weights of one strata column, reused per thread (one column is 1,024 of them per chunk).</summary>
        [ThreadStatic] static float[] strataWeights;

        /// <summary>
        /// Vanilla's rock strata column (GenRockStrataNew.genBlockColumn, 1.22) laid in the vanilla column: thicknesses as in a
        /// 256-block world (vanilla scales the strata noise and the provinces' maximum thickness by height/256), sedimentary
        /// strata thinned by the vanilla column's height above the sea, and every block lifted by the column's offset. Below
        /// the vanilla column the base rock stays. Also serves the prospecting pick's rock column (it calls this method).
        /// </summary>
        public static bool StrataPrefix(GenRockStrataNew __instance, IServerChunk[] __0, int __1, int __2, int __3, int __4)
        {
            if (!Active) return true;
            var g = __instance;
            IServerChunk[] chunks = __0;
            int chunkX = __1, chunkZ = __2, lx = __3, lz = __4;
            int s = sHeight(g)[lz * 32 + lx];
            int sv = VanillaTop(s), d = s - sv;
            float inv = (float)VanillaMapHeight / mapSizeY;
            if (d == 0 && inv >= 1f) return true;

            float[] maxT = sMaxT(g);
            int[] curT = sCurT(g);
            for (int i = 0; i < 4; i++) { maxT[i] = 0; curT[i] = 0; }
            var provinces = NoiseGeoProvince.provinces;
            float[] w = strataWeights;
            if (w == null || w.Length != provinces.Variants.Length) strataWeights = w = new float[provinces.Variants.Length];
            else Array.Clear(w);
            float lerpInv = sLerpInv(g);
            sMap(g).WeightsAt(sInRegionX(g) + lx * lerpInv, sInRegionZ(g) + lz * lerpInv, w);
            for (int i = 0; i < w.Length; i++)
            {
                if (w[i] == 0) continue;
                var rs = provinces.Variants[i].RockStrataIndexed;
                for (int k = 0; k < 4; k++) maxT[k] += rs[k].ScaledMaxThickness * w[i];
            }
            float dx = (float)sDistX(g).Noise(chunkX * 32 + lx, chunkZ * 32 + lz);
            float dz = (float)sDistZ(g).Noise(chunkX * 32 + lx, chunkZ * 32 + lz);
            float distort = GameMath.Clamp((dx + dz) / 30f, 0.9f, 1.1f);

            var regionStrata = sMapChunk(g).MapRegion.RockStrata;
            var variants = sStrata(g).Variants;
            int rcs = sRegionChunks(g), rdx = sRdx(g), rdz = sRdz(g);
            int def = g.rockBlockId, sea = TerraGenConfig.seaLevel;
            int bottom = 1, top = sv, si = -1, grp = 0;
            RockStratum st = null;
            float left = 0;
            while (bottom <= top)
            {
                if (--left <= 0)
                {
                    si++;
                    if (si >= variants.Length || si >= regionStrata.Length) break;
                    st = variants[si];
                    var map = regionStrata[si];
                    float step = (float)map.InnerSize / rcs;
                    grp = (int)st.RockGroup;
                    float room = maxT[grp] * inv * distort - curT[grp];
                    float px = Math.Max(rdx * step + step * (lx + dx) / 32f, -1.499f);
                    float pz = Math.Max(rdz * step + step * (lz + dz) / 32f, -1.499f);
                    left = Math.Min(room, map.GetIntLerpedCorrectly(px, pz) * inv);
                    if (st.RockGroup == EnumRockGroup.Sedimentary) left -= Math.Max(0, top - sea) * 0.5f;
                    if (left < 2f) { left = -1f; continue; }
                    if (st.BlockId == def)
                    {
                        int n = (int)left;
                        curT[grp] += n;
                        if (st.GenDir == EnumStratumGenDir.BottomUp) bottom += n; else top -= n;
                        continue;
                    }
                }
                curT[grp]++;
                int y = (st.GenDir == EnumStratumGenDir.BottomUp ? bottom++ : top--) + d;
                var data = chunks[y / 32].Data;
                int idx = ((y % 32) * 32 + lz) * 32 + lx;
                if (data.GetBlockIdUnsafe(idx) == def) data.SetBlockUnsafe(idx, st.BlockId);
            }
            return false;
        }

        /// <summary>
        /// Underground structures with no set depth: vanilla picks y uniformly from 8 to 5 under the ground; the same share
        /// of the vanilla column, lifted with it. Runs before the structure's climate test, so that tests the new height.
        /// </summary>
        public static void StructurePrefix(WorldGenStructure __instance, IBlockAccessor __0, BlockPos __2, out int __state)
        {
            __state = -1;
            if (!Active || __2 == null || __instance.Placement != EnumStructurePlacement.Underground || __instance.Depth != null) return;
            int i2 = GameMath.Mod(__2.Z, 32) * 32 + GameMath.Mod(__2.X, 32);
            // the structure position's own column: GenStructures' heightmap is only the chunk it is generating now, and a
            // TryGenerate from elsewhere (/wgen tests, other mods) may be anywhere; that heightmap only when there is no
            // map chunk to ask
            ushort[] h = __0?.GetMapChunkAtBlockPos(__2)?.WorldGenTerrainHeightMap ?? (genStructures != null ? fStructHeight(genStructures) : null);
            int s = h != null ? h[i2] : 0;
            __state = s;
            int sv = VanillaTop(s), d = s - sv;
            if (d <= 0 || __2.Y > s) return;
            double frac = (__2.Y - 8) / (double)Math.Max(1, s - 8 - 5);
            __2.Y = 8 + (int)(GameMath.Clamp(frac, 0, 1) * Math.Max(1, sv - 8 - 5)) + d;
        }

        /// <summary>Underground structures placed since the server started, by code: count, and depth under the ground
        /// (sum, least, most), for /rwores.</summary>
        internal static readonly System.Collections.Concurrent.ConcurrentDictionary<string, long[]> Placed = new System.Collections.Concurrent.ConcurrentDictionary<string, long[]>();
        /// <summary>Hostile spawns given another tier of their family, by "from>to".</summary>
        internal static readonly System.Collections.Concurrent.ConcurrentDictionary<string, long> TierSwaps = new System.Collections.Concurrent.ConcurrentDictionary<string, long>();

        public static void StructurePostfix(WorldGenStructure __instance, BlockPos __2, bool __result, int __state)
        {
            if (!__result || __state < 0 || __2 == null) return;
            long depth = __state - __2.Y;
            var a = Placed.GetOrAdd(__instance.Code ?? "?", _ => new long[] { 0, 0, long.MaxValue, long.MinValue });
            lock (a) { a[0]++; a[1] += depth; a[2] = Math.Min(a[2], depth); a[3] = Math.Max(a[3], depth); }
        }

        // ---------------------------------------------------------------------------------------------------------------
        // deep hostile tiers

        /// <summary>Hostile entity families whose variants differ by spawn depth (drifter, shiver, bowtorn): code without the
        /// last part to its variants.</summary>
        void BuildFamilies()
        {
            families.Clear();
            var byFamily = new Dictionary<AssetLocation, List<EntityProperties>>();
            foreach (var t in sapi.World.EntityTypes)
            {
                var rt = t?.Server?.SpawnConditions?.Runtime;
                if (rt == null || rt.Group != "hostile" || t.Code == null) continue;
                int k = t.Code.Path.LastIndexOf('-');
                if (k <= 0) continue;
                var fam = new AssetLocation(t.Code.Domain, t.Code.Path.Substring(0, k));
                if (!byFamily.TryGetValue(fam, out var list)) byFamily[fam] = list = new List<EntityProperties>();
                list.Add(t);
            }
            foreach (var kv in byFamily)
            {
                var deep = kv.Value.Where(t => t.Server.SpawnConditions.Runtime.MaxY < 1f).ToArray();
                if (deep.Length == 0 || kv.Value.Count < 2) continue;
                var arr = kv.Value.ToArray();
                foreach (var t in arr) families[t.Code] = arr;
            }
            Mod.Logger.Notification("Real World: deep spawn tiers follow the vanilla depth under the real ground for {0} hostile types.", families.Count);
        }

        /// <summary>Vanilla's relative spawn height (RuntimeSpawnConditions MinY/MaxY) of a y in a 256-block world.</summary>
        static double VanillaRel(double y) => y > SeaLevel ? 1 + (y - SeaLevel) / (VanillaMapHeight - SeaLevel) : Math.Max(0, y) / SeaLevel;

        /// <summary>
        /// The spawner picks a hostile's tier by absolute height. Here a tier that does not fit the vanilla depth under the
        /// real ground becomes one of its family that does, as often as that tier's own cap allows against the first's
        /// (the spawner counts it against the first type: entity attribute "originaltype").
        /// </summary>
        bool OnTrySpawnEntity(IBlockAccessor ba, ref EntityProperties properties, Vec3d pos, long herdId)
        {
            if (!Active || properties?.Code == null || pos == null || !families.TryGetValue(properties.Code, out var fam)) return true;
            var mc = ba.GetMapChunk((int)pos.X / 32, (int)pos.Z / 32);
            var h = mc?.WorldGenTerrainHeightMap;
            if (h == null) return true;
            int d = Offset(h[GameMath.Mod((int)pos.Z, 32) * 32 + GameMath.Mod((int)pos.X, 32)]);
            if (d <= 0) return true;
            double r = VanillaRel(pos.Y - d);
            var rt = properties.Server.SpawnConditions.Runtime;
            if (r >= rt.MinY && r <= rt.MaxY) return true;
            var fit = fam.Where(t => { var c = t.Server.SpawnConditions.Runtime; return c.MaxQuantity > 0 && r >= c.MinY && r <= c.MaxY; }).ToArray();
            if (fit.Length == 0) return false;
            var pick = fit[SpawnRand.Next(fit.Length)];
            double p = rt.MaxQuantity <= 0 ? 1 : Math.Min(1.0, pick.Server.SpawnConditions.Runtime.MaxQuantity / (double)rt.MaxQuantity);
            if (SpawnRand.NextDouble() > p) return false;
            TierSwaps.AddOrUpdate(properties.Code.Path + ">" + pick.Code.Path, 1, (_, n) => n + 1);
            properties = pick;
            return true;
        }

        // ---------------------------------------------------------------------------------------------------------------
        // fallback hosts

        /// <summary>
        /// Lets a vanilla deposit also take rocks it has no ore block for, placing its ore as it looks in another host
        /// (cassiterite in sandstone as cassiterite-in-granite): the variant's own tries, ore map, grades (capped) and surface
        /// hints, so where the vanilla host is missing the ore still turns up at the vanilla rate, and the prospecting pick
        /// counts the new hosts (they become bearing blocks).
        /// </summary>
        internal static int AddHosts(ICoreServerAPI api, DepositVariant v, OreConfig.ExtraHost x)
        {
            if (v.GeneratorInst is not DiscDepositGenerator gen) return 0;
            var place = fPlace(gen);
            var surface = fSurface(gen);
            var like = api.World.GetBlock(new AssetLocation("game", "rock-" + x.HostLike));
            if (like == null || !place.TryGetValue(like.BlockId, out var model) || model.Blocks.Length == 0) return 0;
            surface.TryGetValue(like.BlockId, out var modelSurface);
            string asRock = x.As ?? x.HostLike;
            Block[] As(Block[] blocks, int max)
            {
                var list = new List<Block>();
                foreach (var b in blocks)
                {
                    if (list.Count >= max) break;
                    var code = b.Code.Clone();
                    if (asRock != x.HostLike)
                    {
                        string p = code.Path;
                        int k = p.LastIndexOf("-" + x.HostLike, StringComparison.Ordinal);
                        if (k < 0) continue;
                        code.Path = p.Substring(0, k) + "-" + asRock + p.Substring(k + 1 + x.HostLike.Length);
                    }
                    var nb = api.World.GetBlock(code);
                    if (nb != null && nb.BlockId != 0) list.Add(nb);
                }
                return list.ToArray();
            }
            var ores = As(model.Blocks, x.MaxGrades > 0 ? x.MaxGrades : int.MaxValue);
            if (ores.Length == 0) return 0;
            // vanilla looks a host's hint up unchecked whenever the deposit has hints: every new host needs one
            Block[] hints = null;
            if (gen.SurfaceBlock != null)
            {
                if (modelSurface == null || modelSurface.Blocks.Length == 0) return 0;
                hints = As(modelSurface.Blocks, int.MaxValue);
                if (hints.Length == 0) hints = modelSurface.Blocks;
            }
            int added = 0;
            foreach (var rock in x.Rocks)
            {
                var host = api.World.GetBlock(new AssetLocation("game", "rock-" + rock));
                if (host == null || host.BlockId == 0 || place.ContainsKey(host.BlockId)) continue;
                place[host.BlockId] = new ResolvedDepositBlock { Blocks = ores };
                if (hints != null) surface[host.BlockId] = new ResolvedDepositBlock { Blocks = hints };
                added++;
            }
            return added;
        }

        internal static NormalizedSimplexNoise ShapeNoise(GenDeposits gd) => fShapeNoise(gd);
        internal static void SetParent(DepositVariant child, DepositVariant parent) => fParent(child) = parent;
    }
}
