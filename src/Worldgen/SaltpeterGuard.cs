using HarmonyLib;
using RealWorld.ClimateRules;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Keeps saltpeter underground in Real World worlds. Vanilla's saltpeter is a deposit of coating blocks in the air of
    /// caves (worldgen/deposits/mineralore/saltpeter.json, around y 0 to 0.8 sea levels). BlockFullCoating's worldgen
    /// placement only accepts y between 16/255 and 70/255 of the world's height, which in a 256-block world is y 16 to 70,
    /// deep under the ground. In a world a thousand or more blocks tall that window slides up (94 to 413 at 1,500 blocks),
    /// onto lowland ground just above sea level, and saltpeter coated valley floors. This prefix is the original method with
    /// 256 as the height, tested against the vanilla column's y (OreDepthSystem.VanillaY: the column lifted with the real
    /// ground, docs/GAMEPLAY.md "Ores and minerals"), so saltpeter forms at vanilla's depth under hills and lowlands alike. It
    /// runs only while a Real World world is loaded. Placing coatings by hand (the other overload) is untouched.
    /// </summary>
    public static class SaltpeterGuard
    {
        const float VanillaHeight = 256f;
        static Harmony harmony;

        /// <summary>Test switch (/rw saltguard off): vanilla's own placement, to compare counts.</summary>
        public static volatile bool Off;

        public static void Patch(ILogger log)
        {
            if (harmony != null) return;
            var m = AccessTools.Method(typeof(BlockFullCoating), nameof(BlockFullCoating.TryPlaceBlockForWorldGen),
                new[] { typeof(IBlockAccessor), typeof(BlockPos), typeof(BlockFacing), typeof(IRandom), typeof(BlockPatchAttributes) });
            if (m == null) { log.Warning("Real World: BlockFullCoating.TryPlaceBlockForWorldGen was not found; saltpeter may coat the surface"); return; }
            harmony = new Harmony("realworld.saltpeter");
            harmony.Patch(m, prefix: new HarmonyMethod(typeof(SaltpeterGuard), nameof(Prefix)));
        }

        public static void Unpatch()
        {
            Off = false;
            harmony?.UnpatchAll("realworld.saltpeter");
            harmony = null;
        }

        public static bool Prefix(BlockFullCoating __instance, IBlockAccessor blockAccessor, BlockPos pos, ref bool __result)
        {
            if (!ClimatePatches.Active || Off) return true;
            float lo = 16f / 255f * VanillaHeight, hi = 70f / 255f * VanillaHeight;
            __result = false;
            // the window applies to the vanilla column's y: OreDepthSystem lifts the saltpeter deposit with the real ground
            int vy = OreDepthSystem.VanillaY(blockAccessor, pos);
            if (vy < lo || vy > hi || blockAccessor.GetLightLevel(pos, EnumLightLevelType.OnlySunLight) > 15) return false;
            // under open sky is no cave: ground below the real sea level (Death Valley's Badwater, 85 m under) has a vanilla y inside the window
            // and the coating came to lie on the salt pan's surface
            if (blockAccessor.GetRainMapHeightAt(pos.X, pos.Z) <= pos.Y) return false;
            Block block = blockAccessor.GetBlock(pos);
            if (block.Replaceable < 6000 || block.IsLiquid()) return false;
            string faces = __instance.getSolidFacesAtPos(blockAccessor, pos);
            if (faces.Length > 0) blockAccessor.SetBlock(blockAccessor.GetBlock(__instance.CodeWithVariant("coating", faces)).BlockId, pos);
            __result = true;
            return false;
        }
    }
}
