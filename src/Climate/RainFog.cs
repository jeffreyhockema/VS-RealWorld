using System;
using HarmonyLib;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.GameContent;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// The fog of the weather, where and when it is to be expected. Vanilla's rain brings a "ceiling fog" that starts 6 to 16
    /// blocks above sea level and thickens with height (game/config/weather.json, rainOverlayPattern: mist 11 at y 11): at
    /// vanilla's heights a haze on the hilltops, but at 1:1 nearly all land stands far above that, so a rainy day at 90 m lost
    /// 97% of its colours to white whatever the distance. Its haze and overcast patterns add dense fog at any hour too.
    /// In Real World worlds the rain's ceiling lies at a real cloud base instead, so ridges and summits go into the cloud and the
    /// valleys stay clear; and the distance fog is cut to a light haze except early in the morning, along the sea (the marine
    /// layer, strongest in summer), and up in the rain clouds. Client only, after vanilla has blended the weather of the frame.
    /// </summary>
    public static class RainFog
    {
        /// <summary>Vanilla's clear air (pattern density 1 / 1000), in the shader's fog per block.</summary>
        public const double ClearAir = 0.001;
        /// <summary>The part of a pattern's own fog that is left when no fog is expected, and the most of it.</summary>
        public const double HazeShare = 0.12, HazeMost = 0.0025;
        /// <summary>Distance fog of full rain and of full snowfall with no fog expected, and what expected fog adds to them.</summary>
        public const double RainHaze = 0.003, SnowHaze = 0.007, RainMist = 0.012;
        /// <summary>The cloud base over the sea (blocks), the least height of the ceiling over the viewer, and its thickening per block.</summary>
        public const double CloudBase = 450, CeilingOverViewer = 140, CeilingDensity = 0.011;

        static ICoreClientAPI capi;
        static AccessTools.FieldRef<WeatherDataReaderBase, WeatherDataSnapshot> dryRef;
        static WeatherSystemClient weather;
        static double marine;
        static long nextMs;

        public static void Patch(Harmony harmony, ICoreClientAPI api, ILogger log)
        {
            try
            {
                dryRef = AccessTools.FieldRefAccess<WeatherDataReaderBase, WeatherDataSnapshot>("blendedWeatherDataNoPrec");
                var m = AccessTools.Method(typeof(WeatherDataReaderPreLoad), "UpdateAdjacentAndBlendWeatherData");
                if (m == null || dryRef == null) throw new MissingMemberException("WeatherDataReaderPreLoad.UpdateAdjacentAndBlendWeatherData");
                harmony.Patch(m, postfix: new HarmonyMethod(typeof(RainFog), nameof(AfterBlend)));
                // the sky takes its grey from the same fog: it keeps vanilla's, or a rainy day would have a blue sky between the clouds
                var sky = AccessTools.Method(AccessTools.TypeByName("Vintagestory.Client.NoObf.SystemRenderSkyColor"), "OnRenderFrame3D");
                var ambient = api.Ambient.GetType();
                setDensity = AccessTools.PropertySetter(ambient, "BlendedFogDensity");
                setFlat = AccessTools.PropertySetter(ambient, "BlendedFlatFogDensity");
                if (sky == null || setDensity == null || setFlat == null) log.Warning("Real World: the sky's renderer has changed; rain may have a blue sky.");
                else
                {
                    densitySetter = Setter(ambient, setDensity);
                    flatSetter = Setter(ambient, setFlat);
                    harmony.Patch(sky, prefix: new HarmonyMethod(typeof(RainFog), nameof(BeforeSky)), finalizer: new HarmonyMethod(typeof(RainFog), nameof(AfterSky)));
                }
                capi = api;
                nextMs = 0;
            }
            catch (Exception e) { log.Warning("Real World: the weather's fog stays vanilla's, dense on high ground in rain ({0}).", e.Message); }
        }

        public static void Unpatch() { capi = null; weather = null; }

        static System.Reflection.MethodInfo setDensity, setFlat;
        /// <summary>The two setters as compiled calls: they run twice a frame while there is weather, where reflection would box and allocate.</summary>
        static Action<object, float> densitySetter, flatSetter;

        static Action<object, float> Setter(Type owner, System.Reflection.MethodInfo setter)
        {
            var o = System.Linq.Expressions.Expression.Parameter(typeof(object));
            var v = System.Linq.Expressions.Expression.Parameter(typeof(float));
            var call = System.Linq.Expressions.Expression.Call(System.Linq.Expressions.Expression.Convert(o, owner), setter, v);
            return System.Linq.Expressions.Expression.Lambda<Action<object, float>>(call, o, v).Compile();
        }
        /// <summary>How much more fog vanilla has than we do, as the frame's blended values count it.</summary>
        static float skyDensity, skyFlat;

        static void BeforeSky(out (float density, float flat, float uniform)? __state)
        {
            __state = null;
            var api = capi;
            if (api == null || !ClimatePatches.Active || (skyDensity == 0 && skyFlat == 0)) return;
            var u = api.Render.ShaderUniforms;
            __state = (api.Ambient.BlendedFogDensity, api.Ambient.BlendedFlatFogDensity, u.FlagFogDensity);
            Set(api, api.Ambient.BlendedFogDensity + skyDensity, api.Ambient.BlendedFlatFogDensity + skyFlat);
            u.FlagFogDensity += skyFlat;
        }

        static void AfterSky((float density, float flat, float uniform)? __state)
        {
            if (__state is not { } s || capi == null) return;
            Set(capi, s.density, s.flat);
            capi.Render.ShaderUniforms.FlagFogDensity = s.uniform;
        }

        static void Set(ICoreClientAPI api, float density, float flat)
        {
            densitySetter(api.Ambient, density);
            flatSetter(api.Ambient, flat);
        }

        static void AfterBlend(WeatherDataReaderPreLoad __instance)
        {
            var api = capi;
            var pos = api?.World?.Player?.Entity?.Pos;
            if (!ClimatePatches.Active || pos == null) return;
            double height = pos.Y - api.World.SeaLevel, rain = Math.Clamp(__instance.lerpRainOverlay, 0, 1);
            long now = api.ElapsedMilliseconds;
            if (now >= nextMs || nextMs - now > 2000)
            {
                nextMs = now + 1000;
                double half = RealClimate.HalfRangeAt(api.World, (int)pos.X, (int)pos.Z);
                if (!double.IsNaN(half)) marine = Marine(half);
            }
            var cal = api.World.Calendar;
            double month = RealClimate.Month(cal, cal.OnGetLatitude == null ? 0.5 : cal.OnGetLatitude(pos.Z), cal.TotalDays);
            double expected = Expected(cal.HourOfDay, month, marine, height, rain);

            var dry = dryRef(__instance).Ambient;
            var wet = __instance.BlendedWeatherData.Ambient;
            // haze picked by hand in the weather menu (/weather seti stronghaze) is shown as it is
            bool byHand = __instance.AdjacentSims[0]?.NewWePattern?.config?.Code == "stronghaze" && (weather ??= api.ModLoader.GetModSystem<WeatherSystemClient>())?.OverridePrecipitation != null;
            bool snow = rain > 0 && SnowAt(api, pos.AsBlockPos);
            float vanillaDensity = wet.FogDensity.Value, vanillaFlat = wet.FlatFogDensity.Value;
            wet.FogDensity.Value = (float)Density(dry.FogDensity.Value, rain, byHand ? 1 : expected, snow);
            Flat(dry.FlatFogDensity.Value, dry.FlatFogYPos.Value, rain, expected, height, out double flat, out double flatY);
            wet.FlatFogDensity.Value = (float)flat;
            wet.FlatFogYPos.Value = (float)flatY;
            float weight = wet.FogDensity.Weight;
            skyDensity = Math.Max(0, vanillaDensity - wet.FogDensity.Value) * weight * weight;
            skyFlat = vanillaFlat > 0 ? Math.Max(0, vanillaFlat - wet.FlatFogDensity.Value) * wet.FlatFogDensity.Weight : 0;
        }

        static long snowMs;
        static bool snowing;
        static bool SnowAt(ICoreClientAPI api, Vintagestory.API.MathTools.BlockPos at)
        {
            long now = api.ElapsedMilliseconds;
            if (now < snowMs && snowMs - now <= 2000) return snowing;
            snowMs = now + 1000;
            var c = api.World.BlockAccessor.GetClimateAt(at, EnumGetClimateMode.NowValues);
            return snowing = c != null && c.Temperature < 1;
        }

        /// <summary>How much of the sea's air a place has, 0 to 1, from half its year's temperature swing (°C): Newport 3.7 and San
        /// Francisco 3.5 are the sea's, Seattle 7, Alsea 7 and everything farther in are not.</summary>
        public static double Marine(double halfRange) => Smooth((6.2 - halfRange) / 2.0);

        /// <summary>
        /// How much fog is to be expected, 0 to 1: the early morning (from before dawn until about ten; longer and thicker from
        /// October to February, thin in summer), the sea's air below some 400 m (all day, most in summer and at night), and high
        /// ground while it rains, up in the cloud.
        /// </summary>
        public static double Expected(double hour, double month, double marine, double height, double rain)
        {
            double winter = 0.5 + 0.5 * Math.Cos((month - 0.5) / 12 * 2 * Math.PI);    // 1 in mid-January, 0 in mid-July
            double end = 9 + 2 * winter;
            double morning = Smooth((hour - 2.5) / 2.5) * (1 - Smooth((hour - end + 1.5) / 2.5)) * (0.35 + 0.65 * winter);
            double night = 1 - Smooth((hour - 8) / 3) * (1 - Smooth((hour - 18) / 3));
            double sea = marine * (1 - Smooth((height - 250) / 300)) * (0.35 + 0.35 * (1 - winter) + 0.3 * night);
            double cloud = 0.7 * Smooth((height - 900) / 900) * Math.Min(1, rain * 3);
            return Math.Clamp(Math.Max(morning, Math.Max(sea, cloud)), 0, 1);
        }

        /// <summary>The distance fog: the patterns' own (vanilla's), cut to a light haze by how little fog is expected, and the rain's.</summary>
        public static double Density(double dry, double rain, double expected, bool snow)
        {
            double over = Math.Max(0, dry - ClearAir);
            double haze = Math.Min(HazeMost, over * HazeShare);
            double own = Math.Min(dry, ClearAir) + haze + (over - haze) * expected;
            return Math.Max(own, ClearAir + rain * (snow ? SnowHaze : RainHaze)) + rain * RainMist * expected * (1 - Math.Min(1, own / 0.02));
        }

        /// <summary>
        /// The fog by height. Below zero it lies on the sea (vanilla's sea level mist, kept where fog is expected), above zero it is
        /// the cloud's ceiling, which thickens upwards from the cloud base, or from above the viewer on higher ground.
        /// </summary>
        public static void Flat(double dry, double dryY, double rain, double expected, double height, out double density, out double y)
        {
            double cloud = Smooth((rain - 0.08) / 0.35);
            if (cloud <= 0 && dry < 0)
            {
                density = dry * (0.15 + 0.85 * expected) * (1 - Math.Min(1, rain / 0.08));
                y = dryY;
                return;
            }
            density = CeilingDensity * Math.Max(cloud, dry > 0 ? 0.6 : 0);
            y = Math.Max(CloudBase - 200 * expected, height + CeilingOverViewer * (1 - 0.5 * expected));
        }

        static double Smooth(double t) { t = Math.Clamp(t, 0, 1); return t * t * (3 - 2 * t); }
    }
}
