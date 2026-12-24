using System;
using HarmonyLib;
using Vintagestory.API.Common;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// Vanilla cools 1 climate unit per 1.5 blocks above sea level (about 0.157 °C a block), tuned for worlds a few hundred
    /// blocks tall. At 1:1 a 1,250 m hill would sit near −200 °C. In Real World worlds these prefixes scale the height above
    /// sea level that vanilla's climate readers see down to the real lapse rate, 6.5 °C per km, and drop its rain-with-height
    /// (the real climate map has the real rain: <see cref="ScaleRainY"/>). Every reader of the climate goes through these methods (world generation, the live climate, the client's
    /// tints), so they are patched at mod start, before anything has compiled them into its callers.
    /// </summary>
    public static class ClimatePatches
    {
        /// <summary>Set while a Real World world is loaded.</summary>
        public static volatile bool Active;

        /// <summary>Vanilla's units per block (1/1.5) over the real ones (0.0065 °C/m × 4.25 units/°C) at 1 block = 1 m.</summary>
        public const double LapseFactor = 0.0065 * 4.25 * 1.5;

        static Harmony harmony;

        public static void Patch(ILogger log)
        {
            if (harmony != null) return;
            harmony = new Harmony("realworld.climate");
            var t = typeof(Vintagestory.API.Common.Climate);
            var prefixDist = new HarmonyMethod(typeof(ClimatePatches), nameof(ScaleDist));
            foreach (var name in new[] { "GetScaledAdjustedTemperature", "GetScaledAdjustedTemperatureFloat", "GetScaledAdjustedTemperatureFloatClient", "GetAdjustedTemperature" })
            {
                var m = AccessTools.Method(t, name, new[] { typeof(int), typeof(int) });
                if (m == null) { log.Warning("Real World: Climate.{0} not found; heights will cool at vanilla's rate", name); continue; }
                harmony.Patch(m, prefix: prefixDist);
            }
            var rain = AccessTools.Method(t, "GetRainFall", new[] { typeof(int), typeof(int) });
            if (rain != null) harmony.Patch(rain, prefix: new HarmonyMethod(typeof(ClimatePatches), nameof(ScaleRainY)));
            var wind = AccessTools.Method(typeof(Vintagestory.GameContent.WeatherSimulationRegion), "GetWindSpeed", new[] { typeof(double) });
            if (wind == null) log.Warning("Real World: WeatherSimulationRegion.GetWindSpeed not found; wind will grow with height at vanilla's rate (dust storms on high ground)");
            else harmony.Patch(wind, prefix: new HarmonyMethod(typeof(ClimatePatches), nameof(WindAtHeight)));
            var cloud = AccessTools.Method(typeof(Vintagestory.GameContent.WeatherSystemBase), "GetRainCloudness", new[] { typeof(ClimateCondition), typeof(double), typeof(double), typeof(double) });
            if (cloud == null) log.Warning("Real World: WeatherSystemBase.GetRainCloudness not found; it will rain as often in summer as in winter");
            else harmony.Patch(cloud, prefix: new HarmonyMethod(typeof(ClimatePatches), nameof(SeasonalRain)), postfix: new HarmonyMethod(typeof(ClimatePatches), nameof(DrierRain)));
        }

        /// <summary>The client's own part: the weather's fog (<see cref="RainFog"/>) and the clouds' height (<see cref="CloudHeight"/>). After <see cref="Patch"/>.</summary>
        public static void PatchClient(Vintagestory.API.Client.ICoreClientAPI api, ILogger log)
        {
            if (harmony == null) return;
            RainFog.Patch(harmony, api, log);
            CloudHeight.Patch(harmony, api, log);
        }

        public static void Unpatch()
        {
            RainFog.Unpatch();
            CloudHeight.Unpatch();
            harmony?.UnpatchAll("realworld.climate");
            harmony = null;
        }

        /// <summary>
        /// Every reader of the rain (the weather, the live climate, farmland, the snow) asks GetRainCloudness, which uses nothing of
        /// the climate but its yearly rainfall: give it the rainfall of the month (<see cref="RainSeason"/>), in a condition of its
        /// own, for the caller's is shared and goes on to hold the yearly value. Vanilla's formula bottoms out at 3% of hours;
        /// what a drier month still needs comes off the clouds afterwards (<see cref="DrierRain"/>).
        /// </summary>
        static void SeasonalRain(Vintagestory.GameContent.WeatherSystemBase __instance, ref ClimateCondition conds, double posX, double posZ, double totalDays, out float __state)
        {
            __state = 0;
            if (!Active || conds == null || __instance.OverridePrecipitation.HasValue) return;
            double w = RainSeason.WetnessAt(__instance.api?.World, posX, posZ, totalDays);
            if (double.IsNaN(w)) return;
            if (w < -1) { __state = (float)(-1 - w); w = -1; }
            // a scratch of our own (vanilla reads only its Rainfall), so the caller's instance is not touched and nothing is
            // allocated on this often-called path
            var mine = seasonalConds ??= new ClimateCondition();
            mine.Rainfall = (float)(0.6 + w / 2);
            conds = mine;
        }

        [ThreadStatic] static ClimateCondition seasonalConds;

        static void DrierRain(ref float __result, float __state)
        {
            if (__state > 0) __result = Math.Max(0, __result - __state);
        }

        /// <summary>Below sea level too: the climate map holds the mean brought to sea level at the real rate (ClimateMap.TSea), so
        /// vanilla's rate would make Badwater (86 m down) 13 °C too warm.</summary>
        static void ScaleDist(ref int distToSealevel)
        {
            if (Active) distToSealevel = (int)Math.Round(distToSealevel * LapseFactor);
        }

        /// <summary>
        /// Vanilla's wind grows 1% a block above sea level (x1.9 at 90 blocks, capped at 1.5 units), tuned for worlds a few
        /// hundred blocks tall. At 1:1 nearly all land stands hundreds of metres up, so every breeze sat at the 1.5 cap: far
        /// over the 0.65 at which the client raises dust and the sand storm fog (WeatherSimulationParticles.desertStormSim:
        /// a solid tan wall on any sand). In Real World worlds the wind above sea level is the pattern's own strength, as
        /// vanilla's is at the shore; only storms and strong gusts raise dust, and only on sand. Below sea level vanilla's
        /// calm under the surface is kept.
        /// </summary>
        static bool WindAtHeight(Vintagestory.GameContent.WeatherSimulationRegion __instance, double posY, ref double __result)
        {
            if (!Active || __instance.CurWindPattern == null || posY <= Vintagestory.API.Common.Climate.Sealevel) return true;
            __result = Math.Min(__instance.CurWindPattern.Strength, 1.5);
            return false;
        }

        /// <summary>
        /// Vanilla adds rain with height (half a unit a block) and a lot near sea level (up to 40 units on ground within 8
        /// blocks of it). Real World's climate map already holds the real precipitation of each place (PRISM's normals
        /// include the mountains' extra rain), so in Real World worlds the map's value is the rain, unchanged.
        /// </summary>
        static bool ScaleRainY(int rainfall, ref int __result)
        {
            if (!Active) return true;
            __result = Math.Clamp(rainfall, 0, 255);
            return false;
        }
    }
}
