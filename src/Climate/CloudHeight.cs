using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using RealWorld.Worldgen;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.GameContent;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// Clouds over the land instead of at the top of the world. Vanilla hangs them at the world's height: 256 blocks, some 140 over its
    /// plains, where the field (8 view distances across) reaches down to the horizon. Our worlds are 1,504 to 4,650 tall, so over a valley the
    /// field shrank to a patch straight overhead and the sky around it was empty. Here they hang <see cref="OverGround"/> blocks over the ground
    /// where the player is, and never lower than the rain's cloud base (<see cref="RainFog.CloudBase"/>) over the sea, so a higher summit
    /// near by stands in them. They follow the ground slowly. Lightning starts there and the aurora hangs a tenth higher, as in vanilla. The
    /// world's own setting (cloudypos, 1 by default) still scales it. Client only.
    /// </summary>
    public static class CloudHeight
    {
        /// <summary>Blocks from the ground at the player to the clouds.</summary>
        public const int OverGround = 300;
        /// <summary>Seconds in which the clouds make most of the way to their new height, and the blocks from which they just go there (a teleport).</summary>
        const double EaseS = 20, Jump = 400;

        static ICoreClientAPI capi;
        static double at;
        static long lastMs;

        public static void Patch(Harmony harmony, ICoreClientAPI api, ILogger log)
        {
            capi = api;
            at = 0;
            void P(string what, Type type, string method)
            {
                try { harmony.Patch(AccessTools.Method(type, method) ?? throw new MissingMethodException(what), transpiler: new HarmonyMethod(typeof(CloudHeight), nameof(TopTranspiler))); }
                catch (Exception e) { log.Warning("Real World: {0} stay at the top of the world: {1}", what, (e.InnerException ?? e).Message); }
            }
            P("the clouds", typeof(CloudRenderer), "OnRenderFrame");
            P("the volumetric clouds", AccessTools.TypeByName("FluffyClouds.CloudRendererMap"), "OnRenderFrame");
            P("lightning bolts", typeof(LightningFlash), "genPoints");
            P("auroras", typeof(AuroraRenderer), "OnRenderFrame");
        }

        public static void Unpatch() => capi = null;

        static IEnumerable<CodeInstruction> TopTranspiler(IEnumerable<CodeInstruction> code)
        {
            MethodInfo top = AccessTools.PropertyGetter(typeof(IBlockAccessor), nameof(IBlockAccessor.MapSizeY));
            return UndergroundHeights.Replace(code, "the world's height", 1, (c, i) => c[i].Calls(top), c => new[] { new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(CloudHeight), nameof(Top))) });
        }

        /// <summary>The clouds' height over a ground (y).</summary>
        public static int Over(int ground, int sea, int worldTop) => Math.Min(worldTop, Math.Max(sea + (int)RainFog.CloudBase, ground + OverGround));

        /// <summary>The height (y) the clouds have now, in place of the world's.</summary>
        public static int Top(int worldTop)
        {
            var api = capi;
            var pos = api?.World?.Player?.Entity?.Pos;
            if (!ClimatePatches.Active || pos == null) return worldTop;
            long now = api.ElapsedMilliseconds;
            if (at > 0 && now == lastMs) return (int)at;
            int x = (int)pos.X, z = (int)pos.Z;
            var map = x < 0 || z < 0 ? null : api.World.BlockAccessor.GetMapChunk(x / 32, z / 32)?.WorldGenTerrainHeightMap;
            // no ground known yet: the first frames of a world or after a teleport
            if (map == null) return at > 0 ? (int)at : Over((int)pos.Y, api.World.SeaLevel, worldTop);
            double to = Over(map[z % 32 * 32 + x % 32], api.World.SeaLevel, worldTop);
            at = at <= 0 || Math.Abs(to - at) > Jump ? to : at + (to - at) * (1 - Math.Exp(-Math.Clamp(now - lastMs, 0, 1000) / 1000.0 / EaseS));
            lastMs = now;
            return (int)at;
        }
    }
}
