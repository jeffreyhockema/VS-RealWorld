using System;
using System.Threading;
using System.Collections.Generic;
using System.Reflection.Emit;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.ServerMods;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Keeps vanilla's soil pass (GenBlockLayers) from raising the real ground. For every column whose terrain height is
    /// below <see cref="TerraGenConfig.seaLevel"/>, vanilla stacks the column's top block upward by up to 20 blocks in a dry
    /// climate (<c>(0.5 − rain) × 40</c>, at most to sea level), takes the water out of those blocks and raises the terrain
    /// height map, but not the rain height map, from which it then lays the soil. Over vanilla's made-up terrain that makes dry
    /// regions' seas shallow; over the real ground it lifted the floor of every basin below sea level in a desert by up to 20
    /// blocks of bare rock, with the soil (a lake bed's sand and gravel) buried inside it at the old height: the Salton Sea's
    /// bed (y 25) became rock up to y 42 and its water went, Badwater and the Imperial Valley stood as much too high, and
    /// the sea floor along a dry coast (rain at sea level under about 430 mm a year) came up by a few blocks, shallow water
    /// to dry land.
    /// The real ground is the data's (TerrainPass), so this transpiler turns the test off: vanilla's <c>if (height &lt;
    /// seaLevel)</c> compares against <see cref="RaiseBelow"/>, which is <see cref="int.MinValue"/> while a Real World world
    /// is loaded. Everything else the pass does (the soil, the beaches, the grass) is vanilla's.
    /// </summary>
    public static class BlockLayersRaiseGuard
    {
        const string HarmonyId = "realworld.blocklayers";
        static Harmony harmony;
        static volatile bool active;
        static ILogger logger;
        static int warnedRewrite;
        [ThreadStatic] static int[] layersBackup;

        public static void Patch(ILogger log)
        {
            if (harmony != null) return;
            logger = log;
            warnedRewrite = 0;
            var m = AccessTools.Method(typeof(GenBlockLayers), "OnChunkColumnGeneration");
            if (m == null) { log.Warning("Real World: vanilla's GenBlockLayers.OnChunkColumnGeneration was not found; ground below sea level in dry climates may be raised."); return; }
            harmony = new Harmony(HarmonyId);
            try
            {
                harmony.Patch(m, transpiler: new HarmonyMethod(typeof(BlockLayersRaiseGuard), nameof(Transpiler)));
                active = true;
                var st = AccessTools.Method(typeof(TerraGenConfig), nameof(TerraGenConfig.SoilThickness));
                if (st != null) harmony.Patch(st, postfix: new HarmonyMethod(typeof(BlockLayersRaiseGuard), nameof(RescaleSoilThickness)));
                var ll = AccessTools.Method(typeof(GenBlockLayers), "LoadBlockLayers");
                if (ll != null) harmony.Patch(ll, postfix: new HarmonyMethod(typeof(BlockLayersRaiseGuard), nameof(AfterLoadBlockLayers)));
                else log.Warning("Real World: vanilla's GenBlockLayers.LoadBlockLayers was not found; the soil follows vanilla's climate only.");
            }
            catch (Exception e)
            {
                log.Warning("Real World: could not keep vanilla's soil pass from raising the ground below sea level in dry climates ({0}); basins and dry coasts may come out too high.", e.Message);
                harmony.UnpatchAll(HarmonyId);
                harmony = null;
            }
        }

        public static void Unpatch()
        {
            active = false;
            Soil = null;
            harmony?.UnpatchAll(HarmonyId);
            harmony = null;
        }

        /// <summary>The soil pass whose <see cref="SoilPass.Rewrite"/> adjusts the layers vanilla chose; null in vanilla worlds.</summary>
        public static volatile SoilPass Soil;

        /// <summary>Up to this height over sea level (blocks) vanilla's soil thickness is kept; above it a block of height counts only
        /// <see cref="Slope"/> for the thickness.</summary>
        const float Knee = 150f, Slope = 0.04f;

        /// <summary>
        /// Vanilla's soil thickness is 8 minus one per 35 blocks above sea level, made for terrain 150 blocks high. At 1:1 it is
        /// negative over about 280 m, and GenBlockLayers then stops after the first layer it tests (soil with grass: rain of 0.08
        /// and fertility of 0.22), so every dry hillside, the whole of eastern Oregon, got no soil but bare rock or a skin of sand.
        /// A Real World world counts the height over <see cref="Knee"/> at <see cref="Slope"/> (3,000 m counts as 264 blocks:
        /// thickness 1; Mt. Hood's summit as 290: none, bare rock), so the soil thins out with the real alpine zone, not at 280 m.
        /// Lower ground keeps vanilla's number (the coast ranges and the valleys are unchanged).
        /// </summary>
        public static float RescaledThickness(int distToSealevel)
        {
            float d = distToSealevel <= Knee ? distToSealevel : Knee + (distToSealevel - Knee) * Slope;
            return 8f - (int)(d / 35f);
        }

        static void RescaleSoilThickness(int distToSealevel, ref float __result)
        {
            if (!active) return;
            float t = RescaledThickness(distToSealevel);
            if (t > __result) __result = t;
        }

        /// <summary>After vanilla chose a column's layers: the real soil, vegetation and rock correct them (<see cref="SoilPass.Rewrite"/>).</summary>
        static void AfterLoadBlockLayers(List<int> ___BlockLayersIds, float rainRel, float temperature, int posY, BlockPos pos, int firstBlockId, bool isOcean)
        {
            var s = Soil;
            if (!active || s == null || isOcean && !s.IsPlaya(pos.X, pos.Z)) return;
            // Rewrite clears the list before it builds the new layers: keep vanilla's to put back if it fails part way
            var ids = ___BlockLayersIds;
            int n = ids.Count;
            var keep = layersBackup;
            if (keep == null || keep.Length < n) layersBackup = keep = new int[Math.Max(16, n)];
            ids.CopyTo(keep);
            try { s.Rewrite(ids, pos.X, pos.Z, rainRel, temperature, posY - TerraGenConfig.seaLevel, firstBlockId); }
            catch (Exception e)
            {
                // the layers vanilla chose stay; say so once, not for every column
                ids.Clear();
                for (int i = 0; i < n; i++) ids.Add(keep[i]);
                if (Interlocked.Exchange(ref warnedRewrite, 1) == 0)
                    logger?.Warning("Real World: the real soil could not rewrite a column's layers at {0}, {1} ({2}); vanilla's layers stay there (said once)", pos.X, pos.Z, e);
            }
        }

        /// <summary>The height under which vanilla raises a column: none while a Real World world is loaded.</summary>
        public static int RaiseBelow() => active ? int.MinValue : TerraGenConfig.seaLevel;

        /// <summary>The one <c>ldsfld TerraGenConfig.seaLevel</c> that a <c>bge</c> follows (vanilla's <c>if (height &lt;
        /// seaLevel)</c> around the raise) becomes a call to <see cref="RaiseBelow"/>; the other uses of the sea level (the
        /// climate, the beach) stay. Throws when there is not exactly one, so a changed vanilla is reported, not patched blind.</summary>
        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            var sea = AccessTools.Field(typeof(TerraGenConfig), nameof(TerraGenConfig.seaLevel));
            var below = AccessTools.Method(typeof(BlockLayersRaiseGuard), nameof(RaiseBelow));
            var list = new List<CodeInstruction>(instructions);
            int found = 0;
            for (int i = 0; i + 1 < list.Count; i++)
            {
                if (!list[i].LoadsField(sea)) continue;
                var next = list[i + 1].opcode;
                if (next != OpCodes.Bge && next != OpCodes.Bge_S) continue;
                found++;
                list[i] = new CodeInstruction(OpCodes.Call, below).MoveLabelsFrom(list[i]).MoveBlocksFrom(list[i]);
            }
            if (found != 1) throw new InvalidOperationException($"expected one 'height < seaLevel' test in GenBlockLayers.OnChunkColumnGeneration, found {found}");
            return list;
        }
    }
}
