using System;
using System.Collections.Generic;
using System.Threading;
using HarmonyLib;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Vanilla's structures on real ground (docs/GAMEPLAY.md, "Structures and spawn"):
    /// <list type="bullet">
    /// <item><b>Traders:</b> vanilla places a trader camp only where its footprint's four corners and centre are at
    /// exactly the same height, which real slopes almost never are (progression audit, finding 12). In Real World worlds
    /// a camp may stand where the ground varies by up to <see cref="MaxRelief"/>: a small pad is levelled for it
    /// (<see cref="Pads"/>), with a blended margin, the way vanilla's flat landforms give it level ground. Everything else
    /// is vanilla's (its tries per chunk, climate, forest and 600-block spacing between camps), so the camps come about as
    /// often as on vanilla's flat land. Camps lean toward old roads and town edges: away from them only
    /// <see cref="AwayFromRoadsChance"/> of the spots that would take a camp do.</item>
    /// <item><b>Every vanilla structure</b> (traders, surface ruins and their loot vessels) is kept off our roads and
    /// railways, town ruins and water: vanilla's own "would overlap" hook says no there.</item>
    /// </list>
    /// </summary>
    public static class TraderPlacement
    {
        /// <summary>Of the trader spots that would take a camp but have no road or town within <see cref="LeanReach"/> blocks, the share kept.</summary>
        public const float AwayFromRoadsChance = 0.35f;
        public const int LeanReach = 120;

        static Harmony harmony;
        static ICoreServerAPI sapi;
        static SiteCheck check;
        static volatile bool active;
        static GenStructures genStructures;
        public static long Placed, Levelled, RejectedRelief, RejectedSite, RejectedLean, RejectedSea;

        static AccessTools.FieldRef<WorldGenStructure, LCGRandom> fRand;
        static AccessTools.FieldRef<WorldGenStructure, BlockSchematicStructure[][]> fSchematics;
        static AccessTools.FieldRef<WorldGenStructure, int> fClimUL, fClimUR, fClimBL, fClimBR;
        static AccessTools.FieldRef<WorldGenStructure, Dictionary<int, Dictionary<int, int>>> fRemaps;
        static AccessTools.FieldRef<WorldGenStructure, int[]> fReplaceIds;
        static System.Func<WorldGenStructure, IBlockAccessor, BlockSchematicStructure[], BlockPos, int> mEntrance;
        static System.Func<WorldGenStructure, IBlockAccessor, BlockPos, BlockPos[], bool> mAbove, mUnder;
        static System.Func<WorldGenStructure, IBlockAccessor, BlockPos, BlockSchematicStructure, string, bool> mOverlap;

        /// <summary>How much a camp's footprint may vary in height to be levelled (blocks): 40% of its width, 4 to 10.</summary>
        public static int MaxRelief(int sizeX, int sizeZ) => Math.Clamp((int)Math.Round(0.4 * Math.Max(sizeX, sizeZ)), 4, 10);

        public static void Enable(ICoreServerAPI api, SiteCheck sitecheck)
        {
            sapi = api; check = sitecheck;
            Placed = Levelled = RejectedRelief = RejectedSite = RejectedLean = RejectedSea = 0;
            try
            {
                var t = typeof(WorldGenStructure);
                fRand = AccessTools.FieldRefAccess<WorldGenStructure, LCGRandom>("rand");
                fSchematics = AccessTools.FieldRefAccess<WorldGenStructure, BlockSchematicStructure[][]>("schematicDatas");
                fClimUL = AccessTools.FieldRefAccess<WorldGenStructure, int>("climateUpLeft");
                fClimUR = AccessTools.FieldRefAccess<WorldGenStructure, int>("climateUpRight");
                fClimBL = AccessTools.FieldRefAccess<WorldGenStructure, int>("climateBotLeft");
                fClimBR = AccessTools.FieldRefAccess<WorldGenStructure, int>("climateBotRight");
                fRemaps = AccessTools.FieldRefAccess<WorldGenStructure, Dictionary<int, Dictionary<int, int>>>("resolvedRockTypeRemaps");
                fReplaceIds = AccessTools.FieldRefAccess<WorldGenStructure, int[]>("replacewithblocklayersBlockids");
                mEntrance = AccessTools.MethodDelegate<System.Func<WorldGenStructure, IBlockAccessor, BlockSchematicStructure[], BlockPos, int>>(AccessTools.Method(t, "FindClearEntranceRotation"));
                mAbove = AccessTools.MethodDelegate<System.Func<WorldGenStructure, IBlockAccessor, BlockPos, BlockPos[], bool>>(AccessTools.Method(t, "TestAboveGroundCheckPositions"));
                mUnder = AccessTools.MethodDelegate<System.Func<WorldGenStructure, IBlockAccessor, BlockPos, BlockPos[], bool>>(AccessTools.Method(t, "TestUndergroundCheckPositions"));
                mOverlap = AccessTools.MethodDelegate<System.Func<WorldGenStructure, IBlockAccessor, BlockPos, BlockSchematicStructure, string, bool>>(AccessTools.Method(t, "WouldOverlapAt"));
                // (/wgen regen runs this again: the patches are put on once per world, Disable takes them off)
                bool patched = harmony != null;
                harmony ??= new Harmony("realworld.traders");
                if (!patched)
                {
                harmony.Patch(AccessTools.Method(t, "TryGenerateAtSurface") ?? throw new MissingMethodException(t.FullName, "TryGenerateAtSurface"),
                    prefix: new HarmonyMethod(typeof(TraderPlacement), nameof(AtSurfacePrefix)));
                // the water veto below must not turn away what vanilla means for the water
                var shallow = AccessTools.Method(t, "TryGenerateInShallowWater");
                waterVeto = shallow != null;
                if (shallow != null)
                    harmony.Patch(shallow, prefix: new HarmonyMethod(typeof(TraderPlacement), nameof(ShallowEnter)),
                        finalizer: new HarmonyMethod(typeof(TraderPlacement), nameof(ShallowLeave)));
                }
                active = true;
            }
            catch (Exception e)
            {
                api.Logger.Error("Real World: trader camps could not be hooked ({0}); they need exactly level ground as in vanilla.", e.Message);
                Disable();
                return;
            }
            // vanilla's own veto for every structure placement: off our roads, town ruins and water (PreventAt)
            api.Event.InitWorldGenerator(() =>
            {
                genStructures = api.ModLoader.GetModSystem<GenStructures>();
                if (genStructures != null)
                {
                    // (once however often the world generator restarts)
                    genStructures.OnPreventSchematicPlaceAt -= PreventAt;
                    genStructures.OnPreventSchematicPlaceAt += PreventAt;
                }
            }, "standard");
        }

        public static void Disable()
        {
            active = false;
            waterVeto = false;
            harmony?.UnpatchAll("realworld.traders");
            harmony = null;
            if (genStructures != null) genStructures.OnPreventSchematicPlaceAt -= PreventAt;
            genStructures = null;
            sapi = null; check = null;
        }

        /// <summary>
        /// No vanilla structure that reaches the surface on a road, railway, town ruin or water (a lake, river or stream of
        /// the map data), nor in the sea or salt water (vanilla puts surface ruins on the sea floor under shallow water).
        /// Structures vanilla places in shallow water on purpose (the swamp trader) are kept off the sea and salt water
        /// only: fresh lakes and marshes still take them.
        /// </summary>
        static bool PreventAt(IBlockAccessor ba, BlockPos pos, Cuboidi loc, string locationCode)
        {
            var c = check;
            if (!active || c == null) return false;
            try
            {
                var mc = ba.GetMapChunk((loc.X1 + loc.X2) / 2 / 32, (loc.Z1 + loc.Z2) / 2 / 32);
                int cx = (loc.X1 + loc.X2) / 2, cz = (loc.Z1 + loc.Z2) / 2;
                int ground = mc != null ? mc.WorldGenTerrainHeightMap[(cz % 32) * 32 + cx % 32] : c.TopAt(cx, cz);
                // well underground (ruins, translocators, vugs): not ours to judge
                if (loc.Y2 < ground - 2) return false;
                if (c.BuildingsIn(loc.X1, loc.Z1, loc.X2 - 1, loc.Z2 - 1, 2) > 0 || c.RoadIn(loc.X1, loc.Z1, loc.X2 - 1, loc.Z2 - 1, 2)) return true;
                if (c.SeaIn(loc.X1, loc.Z1, loc.X2 - 1, loc.Z2 - 1)) { Interlocked.Increment(ref RejectedSea); return true; }
                return waterVeto && shallowWater == 0 && c.WaterIn(loc.X1, loc.Z1, loc.X2 - 1, loc.Z2 - 1, 1);
            }
            catch (Exception) { return false; }
        }

        /// <summary>Set while vanilla places a structure meant for shallow water (on this thread).</summary>
        [ThreadStatic] static int shallowWater;
        /// <summary>Whether structures are kept off water (only when the shallow-water placement could be told apart).</summary>
        static volatile bool waterVeto;
        static void ShallowEnter() => shallowWater++;
        static void ShallowLeave() { if (shallowWater > 0) shallowWater--; }

        /// <summary>In place of vanilla's TryGenerateAtSurface, for trader camps in Real World worlds: the same, on a levelled pad.</summary>
        static bool AtSurfacePrefix(WorldGenStructure __instance, IBlockAccessor blockAccessor, IWorldAccessor worldForCollectibleResolve, BlockPos startPos, string locationCode, ref bool __result)
        {
            if (!active || __instance.Group != "trader") return true;
            try
            {
                __result = TryTrader(__instance, blockAccessor, worldForCollectibleResolve, startPos, locationCode);
                return false;
            }
            catch (Exception e)
            {
                sapi?.Logger.Warning("Real World: a trader camp failed to place on a levelled pad ({0}); vanilla tries instead.", e.Message);
                return true;
            }
        }

        static bool TryTrader(WorldGenStructure s, IBlockAccessor ba, IWorldAccessor world, BlockPos startPos, string locationCode)
        {
            var rand = fRand(s);
            var datas = fSchematics(s);
            if (datas == null || datas.Length == 0) return false;
            // vanilla's picks, in vanilla's order
            int num = rand.NextInt(datas.Length);
            int rot = rand.NextInt(4);
            var sch = datas[num][rot];
            sch.Unpack(world.Api, rot);
            startPos = startPos.AddCopy(0, sch.OffsetY, 0);
            if (sch.EntranceRotation != -1)
            {
                rot = mEntrance(s, ba, datas[num], startPos);
                sch = datas[num][rot];
                sch.Unpack(world.Api, rot);
            }
            int sx = sch.SizeX, sz = sch.SizeZ;
            int x0 = startPos.X, z0 = startPos.Z, x1 = x0 + sx, z1 = z0 + sz;
            // the ground over the footprint (vanilla looks at the corners and centre; we look at all of it, every 2 blocks)
            int min = int.MaxValue, max = int.MinValue, n = 0;
            long sum = 0;
            for (int x = x0; ; x = Math.Min(x + 2, x1))
            {
                for (int z = z0; ; z = Math.Min(z + 2, z1))
                {
                    var mc = ba.GetMapChunk(x >> 5, z >> 5);   // (shifts: x or z can be negative at the world's edge)
                    if (mc == null) return false;
                    int i2 = ((z & 31) << 5) | (x & 31);
                    int h = mc.WorldGenTerrainHeightMap[i2];
                    // water over the ground (a lake, a stream, the sea)
                    if (mc.RainHeightMap[i2] > h) { Interlocked.Increment(ref RejectedSite); return false; }
                    min = Math.Min(min, h); max = Math.Max(max, h); sum += h; n++;
                    if (z >= z1) break;
                }
                if (x >= x1) break;
            }
            int centre = ba.GetTerrainMapheightAt(new BlockPos(x0 + (sx + 1) / 2, 0, z0 + (sz + 1) / 2));
            if (centre < world.SeaLevel - s.MaxBelowSealevel) return false;
            int relief = max - min;
            if (relief > MaxRelief(sx, sz)) { Interlocked.Increment(ref RejectedRelief); return false; }
            int margin = relief == 0 ? 0 : Math.Clamp(relief + 3, 4, 10);
            // off our roads, town ruins and streams (the pad's margin too)
            if (!check.Free(x0, z0, x1, z1, margin, out _)) { Interlocked.Increment(ref RejectedSite); return false; }
            if (!s.SatisfiesMinDistance(startPos, world)) return false;
            int level = relief == 0 ? centre : (int)Math.Round(sum / (double)n);
            startPos.Y = level + 1 + sch.OffsetY;
            if (mOverlap(s, ba, startPos, sch, locationCode)) return false;
            // lean toward old roads and town edges
            int cx = x0 + sx / 2, cz = z0 + sz / 2;
            bool nearPeople = check.RoadDistance(cx, cz, LeanReach) <= LeanReach || check.BuildingDistance(cx, cz, LeanReach + 30) <= LeanReach + 30;
            if (!nearPeople && rand.NextFloat() > AwayFromRoadsChance) { Interlocked.Increment(ref RejectedLean); return false; }
            if (relief > 0)
            {
                // vanilla's last checks (open air over the camp, solid ground under it) against the ground as the pad will
                // leave it, before anything is moved: a camp turned down here leaves no levelled scar behind
                if (!AboveAfterLevel(ba, startPos, sch.AbovegroundCheckPositions, x0, z0, x1, z1, level, margin)
                    || !UnderAfterLevel(ba, startPos, sch.UndergroundCheckPositions, x0, z0, x1, z1, level, margin)) return false;
                Pads.Level(ba, x0, z0, x1, z1, level, margin);
                Interlocked.Increment(ref Levelled);
            }
            else if (!mAbove(s, ba, startPos, sch.AbovegroundCheckPositions) || !mUnder(s, ba, startPos, sch.UndergroundCheckPositions)) return false;
            s.LastPlacedSchematicLocation.Set(startPos.X, startPos.Y, startPos.Z, startPos.X + sch.SizeX, startPos.Y + sch.SizeY, startPos.Z + sch.SizeZ);
            s.LastPlacedSchematic = sch;
            sch.PlaceRespectingBlockLayers(ba, world, startPos, fClimUL(s), fClimUR(s), fClimBL(s), fClimBR(s), fRemaps(s), fReplaceIds(s), GlobalConfig.ReplaceMetaBlocks, replaceBlockEntities: false, suppressSoilIfAirBelow: false, displaceWater: true);
            Interlocked.Increment(ref Placed);
            return true;
        }

        /// <summary>Vanilla's TestAboveGroundCheckPositions (every position above the ground) on the ground after <see cref="Pads.Level"/>.</summary>
        static bool AboveAfterLevel(IBlockAccessor ba, BlockPos start, BlockPos[] deltas, int x0, int z0, int x1, int z1, int level, int margin)
        {
            if (deltas == null) return true;
            foreach (var d in deltas)
            {
                int x = start.X + d.X, y = start.Y + d.Y, z = start.Z + d.Z;
                if (y <= Pads.PlannedHeight(ba, x, z, x0, z0, x1, z1, level, margin)) return false;
            }
            return true;
        }

        /// <summary>Vanilla's TestUndergroundCheckPositions (every position in soil, gravel, sand or stone) on the ground after <see cref="Pads.Level"/>.</summary>
        static bool UnderAfterLevel(IBlockAccessor ba, BlockPos start, BlockPos[] deltas, int x0, int z0, int x1, int z1, int level, int margin)
        {
            if (deltas == null) return true;
            foreach (var d in deltas)
            {
                var m = Pads.PlannedBlock(ba, start.X + d.X, start.Y + d.Y, start.Z + d.Z, x0, z0, x1, z1, level, margin).BlockMaterial;
                if (m != EnumBlockMaterial.Stone && m != EnumBlockMaterial.Soil && m != EnumBlockMaterial.Sand && m != EnumBlockMaterial.Gravel) return false;
            }
            return true;
        }

        public static string Stats() => $"trader camps placed this session: {Placed} ({Levelled} on a levelled pad); spots turned down: {RejectedRelief} too steep, {RejectedSite} on a road, ruin or water, {RejectedLean} away from roads and towns (lean); structures kept out of the sea: {RejectedSea}";
    }
}
