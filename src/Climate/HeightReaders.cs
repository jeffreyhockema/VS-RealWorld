using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using RealWorld.Worldgen;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;
using Vintagestory.ServerMods;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// The game's live rules that read a height against the sea level or the world's total height, as they are meant: a depth counts from
    /// the real ground, a temperature is the place's own (docs/GAMEPLAY.md, "Heights"). In every Real World world, as nothing of it is saved:
    /// <list type="bullet">
    /// <item>Temporal stability falls with depth under the sea level: a deep mine under a 600 m hill stands above it and was as stable as
    /// the open country. It reads the height in the vanilla column (<see cref="OreDepthSystem"/>); both sides, as both compute it.</item>
    /// <item>Food in a container spoils by the temperature at sea level, as vanilla's land is never far above it. At 1:1 that is
    /// 6.5 °C too warm for every 1,000 m: it is the ground's there.</item>
    /// <item>A spawn or respawn spot is refused in the upper quarter of the world's height, which is real land here.</item>
    /// <item>The story's Erel appears 90 blocks above the sea, inside any higher ground: 90 above its place's ground.</item>
    /// </list>
    /// </summary>
    public static class HeightReaders
    {
        const string HarmonyId = "realworld.heights";
        static Harmony harmony;

        public static void Patch(ILogger log)
        {
            if (harmony != null) return;
            var h = harmony = new Harmony(HarmonyId);
            void P(string what, System.Func<MethodBase> find, string transpiler)
            {
                try { h.Patch(find() ?? throw new MissingMethodException(what), transpiler: new HarmonyMethod(typeof(HeightReaders), transpiler)); }
                catch (Exception e) { log.Warning("Real World: {0} keeps reading heights as vanilla does: {1}", what, (e.InnerException ?? e).Message); }
            }
            P("temporal stability", () => AccessTools.Method(typeof(SystemTemporalStability), nameof(SystemTemporalStability.GetTemporalStability), new[] { typeof(double), typeof(double), typeof(double) }), nameof(StabilityTranspiler));
            P("food spoilage", () => AccessTools.Method(typeof(InWorldContainer), nameof(InWorldContainer.GetPerishRate)), nameof(PerishTranspiler));
            P("the search for a spawn spot", () => AccessTools.Method(AccessTools.TypeByName("Vintagestory.Server.ServerSystemSupplyChunks"), "AdjustForSaveSpawnSpot"), nameof(SpawnTranspiler));
            P("the Erel's first place", () => AccessTools.Method(typeof(ModSystemDevastationEffects), "loadErel"), nameof(ErelTranspiler));
        }

        public static void Unpatch()
        {
            harmony?.UnpatchAll(HarmonyId);
            harmony = null;
        }

        static CodeInstruction Call(string name) => new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(HeightReaders), name));

        /// <summary>The ground of a column as it was generated, or -1 where its map chunk is not loaded.</summary>
        static int GroundAt(IWorldAccessor world, int x, int z)
        {
            if (x < 0 || z < 0) return -1;
            var h = world?.BlockAccessor.GetMapChunk(x / 32, z / 32)?.WorldGenTerrainHeightMap;
            return h == null ? -1 : h[z % 32 * 32 + x % 32];
        }

        // ------------------------------------------------------------------ temporal stability

        /// <summary>GetTemporalStability(x, y, z): the depth under the sea and the share of it read the vanilla column's y; the noise, the
        /// first use of y, and the event's y stay the real ones, so the stable and unstable spots stay where they are.</summary>
        static IEnumerable<CodeInstruction> StabilityTranspiler(IEnumerable<CodeInstruction> code)
        {
            int n = 0;
            var l = UndergroundHeights.Replace(code, "the height", 2, (c, i) => c[i].IsLdarg(2) && ++n is 2 or 3, c => new[]
            {
                new CodeInstruction(OpCodes.Ldarg_0), new CodeInstruction(OpCodes.Ldarg_1), new CodeInstruction(OpCodes.Ldarg_3), Call(nameof(StableY)),
            });
            if (n != 4) throw new InvalidOperationException($"expected 4 uses of the height, found {n}");
            var top = AccessTools.PropertyGetter(typeof(IBlockAccessor), nameof(IBlockAccessor.MapSizeY));
            return UndergroundHeights.Replace(l, "the world's height", 1, (c, i) => c[i].Calls(top), c => new[] { Call(nameof(StableTop)) });
        }

        public static int StableTop(int mapSizeY) => ClimatePatches.Active ? OreDepthSystem.VanillaMapHeight : mapSizeY;

        public static double StableY(double y, SystemTemporalStability sys, double x, double z)
        {
            if (!ClimatePatches.Active) return y;
            int sea = TerraGenConfig.seaLevel;
            // another dimension's heights count from its own floor, and the game gives them here without it
            int ground = GroundAt(StabilityApi(sys)?.World, (int)x, (int)z);
            return ground < 0 ? y : y - Math.Max(0, ground - sea - OreDepthSystem.GroundAboveSea);
        }

        static AccessTools.FieldRef<SystemTemporalStability, ICoreAPI> fStabilityApi;
        static ICoreAPI StabilityApi(SystemTemporalStability s) => (fStabilityApi ??= AccessTools.FieldRefAccess<SystemTemporalStability, ICoreAPI>("api"))(s);

        // ------------------------------------------------------------------ food

        static IEnumerable<CodeInstruction> PerishTranspiler(IEnumerable<CodeInstruction> code)
        {
            var sea = AccessTools.PropertyGetter(typeof(IWorldAccessor), nameof(IWorldAccessor.SeaLevel));
            return UndergroundHeights.Replace(code, "the sea level", 1, (c, i) => c[i].Calls(sea), c => new[] { new CodeInstruction(OpCodes.Ldarg_0), Call(nameof(StoreY)) });
        }

        static AccessTools.FieldRef<InWorldContainer, Vintagestory.GameContent.PositionProviderDelegate> fPosition;
        static AccessTools.FieldRef<InWorldContainer, ICoreAPI> fStoreApi;

        /// <summary>The height whose temperature a container's food has: its column's ground (a cellar's chill is the room's), never below the sea's.</summary>
        public static int StoreY(int sea, InWorldContainer store)
        {
            if (!ClimatePatches.Active) return sea;
            var pos = (fPosition ??= AccessTools.FieldRefAccess<InWorldContainer, Vintagestory.GameContent.PositionProviderDelegate>("positionProvider"))(store)?.Invoke();
            return pos == null ? sea : Math.Max(sea, GroundAt((fStoreApi ??= AccessTools.FieldRefAccess<InWorldContainer, ICoreAPI>("Api"))(store)?.World, pos.X, pos.Z));
        }

        // ------------------------------------------------------------------ spawn spots and the Erel

        static IEnumerable<CodeInstruction> SpawnTranspiler(IEnumerable<CodeInstruction> code) =>
            UndergroundHeights.Replace(code, "the highest share of the world", 1, (c, i) => c[i].opcode == OpCodes.Ldc_R8 && (double)c[i].operand == 0.75, c => new[] { Call(nameof(SpawnShare)) });

        /// <summary>The terrain always leaves 128 blocks above the highest ground.</summary>
        public static double SpawnShare(double vanilla) => ClimatePatches.Active ? 1 : vanilla;

        static IEnumerable<CodeInstruction> ErelTranspiler(IEnumerable<CodeInstruction> code)
        {
            var sea = AccessTools.Field(typeof(TerraGenConfig), nameof(TerraGenConfig.seaLevel));
            return UndergroundHeights.Replace(code, "the sea level", 1, (c, i) => c[i].LoadsField(sea), c => new[] { new CodeInstruction(OpCodes.Ldarg_0), Call(nameof(ErelGround)) });
        }

        public static int ErelGround(int sea, ModSystemDevastationEffects deva)
        {
            var p = deva.DevaLocationPresent;
            return ClimatePatches.Active && p != null ? Math.Max(sea, StorySites.GroundAt(p.X, p.Z)) : sea;
        }
    }
}
