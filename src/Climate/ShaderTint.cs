using System;
using HarmonyLib;
using Vintagestory.API.Client;
using Vintagestory.API.Common;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// The plant and grass tint at the real lapse rate. Vanilla's colour map shader cools the tint by 1.5 units per block above
    /// sea level, made for a world whose mountains are 100-odd blocks tall: at 1:1 any hill turns the grass yellow. The client's
    /// shader loader (private, static, in the client's assembly) is where a program's source is read in, so a postfix rewrites
    /// that line there while a Real World world is loaded, and the shaders are reloaded when the level is ready. As Earth does.
    ///
    /// The same postfix keeps plants green through a mild winter and spring. Vanilla mixes in its season maps (grass brown
    /// in January, lime-yellow in April and May, autumn colours in October) by a weight that depends only on the place's
    /// mean temperature, and is near full for any temperate climate, so the Willamette Valley browned and frosted like a
    /// cold continental winter. Here, from November (December for leaves) to May, the weight fades out where the
    /// temperature now (the place's climate plus the season's offset at the player, vanilla's seasonTemperature) is above
    /// freezing: gone at 5 °C and up, so the climate tint, which is green for a wet climate, shows. Cold places (high
    /// ground, the east side in winter) keep vanilla's seasons. Summer and autumn colours are untouched. Deciduous foliage
    /// (season maps flagged by RealClimate.DeciduousSeasonMaps) is left out: its brown winter tint stands in for bare crowns.
    ///
    /// And it cures the grass in a dry summer. Western Oregon's grass goes straw-coloured from July to the October rains,
    /// the high desert's from June, while vanilla's grass stays green all summer in any climate it calls wet. Grass
    /// (the blocks on vanilla's seasonalGrass map: soil, tall grass) moves toward that map's own late-autumn straw by the
    /// summer drought where the player is (<see cref="Drought"/>: RealClimate.DroughtNow, the place's dryness times how
    /// far the dry season has come). It rides in two uniforms the patch declares, set each time a patched program is
    /// bound (a postfix on the shader program's Use, after vanilla's own uniforms).
    /// </summary>
    public static class ShaderTint
    {
        const string Needle = "x += max(0.0, seaLevelDist * 1.5);";
        // the climate's lapse (ClimatePatches): 6.5 °C per km in vanilla's temperature units (4.25 a degree)
        const string Replacement = "x += max(0.0, seaLevelDist) * 0.027625; // Real World: the real lapse";

        const string SeasonNeedle = "seasonWeight = clamp(0.5 - cos(x / 42.0) / 2.3 + max(0.0, 128 - x) / 256 / 2 - max(0.0,x - 130)/200, 0.0, 1.0);";
        const string SeasonReplacement = SeasonNeedle + @"
			if ((colormapData & 0xc0) != 0x80) { // Real World: a mild winter and spring keep grass, ground plants and evergreens green (ShaderTint); deciduous maps (0x80, RealClimate.DeciduousSeasonMaps) keep vanilla's bare-crown winter
				float rwNow = (tempRel + seasonTemperature) * 60.0 - 20.0;
				float rwMild = clamp(rwNow / 5.0, 0.0, 1.0);
				float rwFrom = isLeaves ? 0.917 : 0.833;
				float rwWinter = seasonRel >= rwFrom - 0.04 ? smoothstep(rwFrom - 0.04, rwFrom + 0.02, seasonRel) : 1.0 - smoothstep(0.40, 0.47, seasonRel);
				seasonWeight *= 1.0 - rwMild * rwWinter;
			}";

        const string UniformNeedle = "uniform float seasonTemperature;";
        const string UniformReplacement = UniformNeedle + "\nuniform float rwDrought;\nuniform int rwGrassMap;";
        const string DroughtCode = @"
			if (rwDrought > 0.0 && seasonMapIndex == rwGrassMap && !isLeaves) { // Real World: grass cures to straw in a dry summer (ShaderTint); shade under crowns keeps it greener
				float rwDry = rwDrought * smoothstep(0.55, 0.9, sunlightLevel);
				seasonColorMapUv.x = mix(seasonColorMapUv.x, rect.x + rect.z * clamp(0.87 + b / 60, 0.01, 0.99), rwDry);
				seasonWeight = mix(seasonWeight, 0.8, rwDry);
			}";

        static Harmony harmony;
        public static volatile bool Active;
        /// <summary>The grass's summer drought where the player is, 0–1 (set by RealClimate on the client).</summary>
        public static volatile float Drought;
        /// <summary>The seasonalGrass map's index in the colour map rectangles, or −2 while not known.</summary>
        public static volatile int GrassMap = -2;
        /// <summary>Whether the shaders as last loaded have the real lapse (to know when a reload is needed).</summary>
        public static volatile bool Applied;

        public static void Patch(ICoreClientAPI api, ILogger log)
        {
            if (harmony != null) return;
            var t = AccessTools.TypeByName("Vintagestory.Client.NoObf.ShaderRegistry");
            var m = t == null ? null : AccessTools.Method(t, "LoadShaderProgram");
            if (m == null) { log.Warning("Real World: the client's shader loader was not found; grass on hills keeps vanilla's tint."); return; }
            harmony = new Harmony("realworld.tint");
            harmony.Patch(m, postfix: new HarmonyMethod(typeof(ShaderTint), nameof(Loaded)));
            var pb = AccessTools.TypeByName("Vintagestory.Client.NoObf.ShaderProgramBase");
            var use = pb == null ? null : AccessTools.Method(pb, "Use");
            if (use == null) log.Warning("Real World: the shader program's Use was not found; grass stays green in a dry summer.");
            else harmony.Patch(use, postfix: new HarmonyMethod(typeof(ShaderTint), nameof(Used)));
        }

        public static void Unpatch()
        {
            harmony?.UnpatchAll("realworld.tint");
            harmony = null;
        }

        static void Loaded(object __0)
        {
            if (__0 is not IShaderProgram p || p.VertexShader?.Code is not string code || !code.Contains(Needle, StringComparison.Ordinal)) return;
            Applied = Active;
            if (Active)
            {
                p.VertexShader.Code = code.Replace(Needle, Replacement).Replace(SeasonNeedle, SeasonReplacement + DroughtCode)
                    .Replace(UniformNeedle, UniformReplacement);
                patched.AddOrUpdate(p, null);
            }
            else patched.Remove(p);
        }

        /// <summary>The programs whose source <see cref="Loaded"/> rewrote, so <see cref="Used"/> (every bind, every frame) asks only
        /// them for the uniform by name.</summary>
        static readonly System.Runtime.CompilerServices.ConditionalWeakTable<object, object> patched = new();

        static void Used(object __instance)
        {
            if (!Active || !patched.TryGetValue(__instance, out _) || __instance is not IShaderProgram p || !p.HasUniform("rwDrought")) return;
            p.Uniform("rwDrought", Drought);
            p.Uniform("rwGrassMap", GrassMap);
        }

        /// <summary>The seasonalGrass map's rectangle index once the client has laid out the colour maps, else −2.</summary>
        public static int FindGrassMap(ICoreClientAPI capi)
        {
            try
            {
                var f = AccessTools.Field(capi.World.GetType(), "ColorMaps");
                if (f?.GetValue(capi.World) is not System.Collections.Generic.IEnumerable<System.Collections.Generic.KeyValuePair<string, ColorMap>> maps) return -2;
                foreach (var kv in maps)
                    if (kv.Key == "seasonalGrass") return kv.Value == null || kv.Value.RectIndex < 0 ? -2 : kv.Value.RectIndex & 0x3f;
                return -2;
            }
            catch (Exception) { return -2; }
        }
    }
}
