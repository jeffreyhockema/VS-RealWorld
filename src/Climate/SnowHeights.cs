using System;
using System.Collections.Concurrent;
using System.Reflection;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// Snow that lies and melts by the temperature at its own height. Vanilla works out each hour's snowfall or thaw at a region's four
    /// corners for two heights, the sea level and the top of the world, and takes a straight line between the two. In a 256-block world
    /// that is close enough. Here the top is 1,500 to 4,700 m up, and as a thaw counts several times what a snowfall does, the line
    /// crosses zero far above the real snow line: with 5 °C at the sea, ground at 1,000 m (-1.5 °C) still thawed, and the Cascades lost
    /// the snow they were generated with in January.
    /// So each hour keeps the temperature and rain of the corners at two heights (both do run in a straight line with height), and a
    /// chunk's sum is made at its own ground's heights, every <see cref="Step"/> blocks. The corners' values ride in the snapshot's field the game
    /// has for temperatures but does not use; its own numbers are kept beside them, so a save opens without this too, and hours saved
    /// before are read as the game would.
    ///
    /// And snow that lasts. Vanilla's ground remembers three layers at most and a degree over zero takes a layer in 15 hours, so a mountain
    /// under a whole winter's snow went bare in a mild afternoon or two. Two changes, both what real snow does:
    /// <list type="bullet">
    /// <item>It thaws at a quarter of the rate (<see cref="Thaw"/>). Set against vanilla's snowfall (a third of a layer for an hour of the
    /// heaviest), that is about the 4 mm of water a real snowpack loses in a day for each degree over zero.</item>
    /// <item>What falls on full ground is kept as a hidden pack under the three layers seen (<see cref="PackMost"/>), and a thaw takes that first.
    /// The pack is not saved: it is summed again from the year of hours the region keeps.</item>
    /// </list>
    /// Where the snow never gets deep, in the valleys and the foothills, little changes: it is rain there.
    /// </summary>
    public static class SnowHeights
    {
        const string HarmonyId = "realworld.snow";
        static Harmony harmony;

        /// <summary>Blocks between the heights of a chunk's ground the snow is summed at (0.1 °C).</summary>
        public const int Step = 16;
        /// <summary>The upper height (blocks above the sea) of the kept temperatures: below where the climate map's scale ends (-20 °C).</summary>
        const int UpperM = 1500;

        /// <summary>How much of vanilla's thaw there is.</summary>
        public const float Thaw = 0.25f;
        /// <summary>The deepest pack in vanilla's layers, the three seen included: high ground is bare by July, as the Cascades at 1,800 to 2,400 m.</summary>
        public const float PackMost = 60f;

        public static void Patch(ICoreServerAPI api)
        {
            if (harmony != null) return;
            api.Event.ChunkColumnUnloaded += c => packs.TryRemove((c.X, c.Z), out _);
            var h = harmony = new Harmony(HarmonyId);
            try
            {
                void P(Type t, string name, string prefix) => h.Patch(AccessTools.Method(t, name) ?? throw new MissingMethodException(t.Name, name), prefix: new HarmonyMethod(typeof(SnowHeights), prefix));
                P(typeof(WeatherSimulationRegion), nameof(WeatherSimulationRegion.UpdateSnowAccumulation), nameof(UpdatePrefix));
                P(typeof(WeatherSimulationSnowAccum), "GetSnowUpdate", nameof(ChunkPrefix));
                P(typeof(SnowAccumSnapshot), nameof(SnowAccumSnapshot.GetAvgSnowAccumByRegionCorner), nameof(AtHeightPrefix));
                var post = new HarmonyMethod(typeof(SnowHeights), nameof(MeltPostfix));
                foreach (var t in new[] { typeof(Block), typeof(BlockSnowLayer) })
                    h.Patch(AccessTools.DeclaredMethod(t, nameof(Block.ShouldReceiveServerGameTicks)) ?? throw new MissingMethodException(t.Name, nameof(Block.ShouldReceiveServerGameTicks)), postfix: post);
            }
            catch (Exception e)
            {
                h.UnpatchAll(HarmonyId);
                api.Logger.Warning("Real World: snow lies by the temperatures at the sea and at the top of the world ({0}); mountains lose theirs.", e.Message);
            }
        }

        public static void Unpatch()
        {
            harmony?.UnpatchAll(HarmonyId);
            harmony = null;
            packs.Clear();
        }

        /// <summary>The pack under the snow of each chunk near players, for the blocks' own melting (<see cref="MeltPostfix"/>), by chunk x and z.</summary>
        static readonly ConcurrentDictionary<(int, int), GroundSum> packs = new();

        /// <summary>Vanilla's hour: layers gained by the precipitation, or lost by the warmth (negative).</summary>
        public static float HourlyAccum(float temperature, float rain) =>
            temperature > 1.5f || rain < 0.05 && temperature > 0f ? -temperature / 15f : rain / 3f;

        /// <summary>Vanilla's UpdateSnowAccumulation (VSEssentials 1.22), which also keeps the corners' temperature and rain (as a 2 × 4 × 2 map: the
        /// temperature at the sea and at the upper height, the rain at both).</summary>
        static bool UpdatePrefix(WeatherSimulationRegion __instance, int count, WeatherSystemBase ___ws)
        {
            if (!ClimatePatches.Active) return true;
            var r = __instance;
            var world = ___ws.api.World;
            var ba = world.BlockAccessor;
            int res = WeatherSimulationRegion.snowAccumResolution, sea = world.SeaLevel, top = ba.MapSizeY - 1, upper = Upper(sea, top), rs = ba.RegionSize;
            float hoursPerDay = world.Calendar.HoursPerDay;
            var hours = new SnowAccumSnapshot[count];
            for (int i = 0; i < count; i++)
                hours[i] = new SnowAccumSnapshot
                {
                    TotalHours = r.LastUpdateTotalHours + i,
                    SnowAccumulationByRegionCorner = new FloatDataMap3D(res, res, res),
                    SumTemperatureByRegionCorner = new FloatDataMap3D(res, 4, res),
                };
            var pos = new BlockPos(0);
            for (int ix = 0; ix < res; ix++)
                for (int iz = 0; iz < res; iz++)
                    for (int k = 0; k < 3; k++)
                    {
                        pos.Set(r.regionX * rs + ix * (rs - 1), k == 0 ? sea : k == 1 ? upper : top, r.regionZ * rs + iz * (rs - 1));
                        ClimateCondition c = null;
                        for (int i = 0; i < count; i++)
                        {
                            double days = (r.LastUpdateTotalHours + i + 0.5) / hoursPerDay;
                            if (c == null)
                            {
                                c = ba.GetClimateAt(pos, EnumGetClimateMode.ForSuppliedDateValues, days);
                                if (c == null) return false;
                            }
                            else ba.GetClimateAt(pos, c, EnumGetClimateMode.ForSuppliedDateValues, days);
                            if (k < 2)
                            {
                                hours[i].SumTemperatureByRegionCorner.SetValue(ix, k, iz, c.Temperature);
                                hours[i].SumTemperatureByRegionCorner.SetValue(ix, 2 + k, iz, c.Rainfall);
                            }
                            if (k != 1) hours[i].SnowAccumulationByRegionCorner.SetValue(ix, k == 0 ? 0 : 1, iz, HourlyAccum(c.Temperature, c.Rainfall));
                        }
                    }
            lock (WeatherSimulationRegion.snowAccumSnapshotLock)
                foreach (var s in hours)
                {
                    r.SnowAccumSnapshots.Add(s);
                    s.Checks++;
                }
            r.LastUpdateTotalHours += count;
            return false;
        }

        static int Upper(int sea, int top) => Math.Min(top, sea + UpperM);

        /// <summary>A chunk's sum of hours at its ground's heights, for <see cref="AtHeightPrefix"/>.</summary>
        sealed class GroundSum : SnowAccumSnapshot
        {
            public int Sea, Top, Y0, Levels, RegionSize;
            /// <summary>By level, then corner (x + 2 z): the layers to add to the chunk, and all the snow that lies there now.</summary>
            public float[] Sum, Pack;

            public float At(float x, float yRel, float z) => At(Sum, x, Sea + yRel * (Top + 1 - Sea), z);

            public float At(float[] v, float x, float y, float z)
            {
                float f = Math.Clamp((y - Y0) / Step, 0, Levels - 1);
                int k = Math.Min((int)f, Levels - 2);
                return GameMath.Lerp(Level(v, k, x, z), Level(v, k + 1, x, z), f - k);
            }

            static float Level(float[] v, int k, float x, float z) => GameMath.BiLerp(v[4 * k], v[4 * k + 1], v[4 * k + 2], v[4 * k + 3], x, z);
        }

        /// <summary>Adds an hour to a chunk's pack and, unless <paramref name="sum"/> is null (the chunk has had that hour), to its sums. Both by
        /// level (y0, y0 + <see cref="Step"/>, …), then corner. A thaw takes the pack over <paramref name="limit"/>, the snow not seen, first.</summary>
        public static void AddHour(SnowAccumSnapshot hour, float[] sum, float[] pack, int levels, int y0, int sea, int top, float limit)
        {
            var climate = hour.SumTemperatureByRegionCorner;
            bool real = climate?.Data != null && climate.Width == 2 && climate.Height == 4 && climate.Length == 2 && climate.Data.Length >= 16;
            float[] old = hour.SnowAccumulationByRegionCorner.Data;
            int upper = Upper(sea, top);
            for (int k = 0; k < levels; k++)
            {
                int y = y0 + k * Step;
                float t = (y - sea) / (float)Math.Max(1, upper - sea), tOld = Math.Clamp((y - sea) / (float)Math.Max(1, top + 1 - sea), 0f, 1f);
                for (int c = 0; c < 4; c++)
                {
                    float a;
                    if (real)
                    {
                        var d = climate.Data;
                        // past the upper height the temperature goes on falling; the rain is the same at every height
                        a = HourlyAccum(d[c] + (d[4 + c] - d[c]) * t, GameMath.Lerp(d[8 + c], d[12 + c], Math.Clamp(t, 0f, 1f)));
                    }
                    else a = GameMath.Lerp(old[c], old[4 + c], tOld);      // an hour saved before this was here
                    int i = 4 * k + c;
                    float p = pack[i], hidden = 0;
                    if (a < 0)
                    {
                        a *= Thaw;
                        hidden = Math.Min(Math.Max(0, p - limit), -a);
                    }
                    pack[i] = Math.Clamp(p + a, 0, PackMost);
                    if (sum != null) sum[i] = Math.Clamp(sum[i] + a + hidden, -limit, limit);
                }
            }
        }

        /// <summary>Vanilla's GetSnowUpdate (VSEssentials 1.22) with the sum made at the chunk's own ground.</summary>
        static bool ChunkPrefix(WeatherSimulationSnowAccum __instance, WeatherSimulationRegion simregion, IServerMapChunk mc, Vec2i chunkPos, IWorldChunk[] chunksCol,
            ref UpdateSnowLayerChunk __result, WeatherSystemBase ___ws, ICoreServerAPI ___sapi)
        {
            var ground = mc?.RainHeightMap;
            if (!ClimatePatches.Active || ground == null || WeatherSimulationRegion.snowAccumResolution != 2) return true;
            __result = null;
            double last = mc.GetModdata("lastSnowAccumUpdateTotalHours", 0.0), upTo = last;
            int low = int.MaxValue, high = 0;
            foreach (int y in ground) { if (y < low) low = y; if (y > high) high = y; }
            int levels = (high - low) / Step + 2;
            var sum = new GroundSum { Sea = ___sapi.World.SeaLevel, Top = ___sapi.World.BlockAccessor.MapSizeY - 1, RegionSize = ___sapi.World.BlockAccessor.RegionSize, Y0 = low, Levels = levels, Sum = new float[4 * levels], Pack = new float[4 * levels] };
            float limit = ___ws.GeneralConfig.SnowLayerBlocks.Count + 0.6f;
            // the year of hours the region keeps, oldest first; they are not changed once they are in
            SnowAccumSnapshot[] year;
            lock (WeatherSimulationRegion.snowAccumSnapshotLock)
            {
                var ring = simregion.SnowAccumSnapshots;
                year = new SnowAccumSnapshot[ring.Length];
                for (int i = 0, at = ring.EndPosition; i < ring.Length; i++, at = (at + 1) % ring.Length) year[i] = ring[at];
            }
            if (!Array.Exists(year, s => s != null && s.TotalHours > last)) return false;
            foreach (var s in year)
            {
                if (s == null) continue;
                bool due = upTo < s.TotalHours;
                AddHour(s, due ? sum.Sum : null, sum.Pack, levels, low, sum.Sea, sum.Top, limit);
                if (due) upTo = s.TotalHours;
            }
            packs[(chunkPos.X, chunkPos.Y)] = sum;
            var cal = ___sapi.World.Calendar;
            var res = __instance.UpdateSnowLayer(sum, upTo - last >= cal.DaysPerYear * cal.HoursPerDay, mc, chunkPos, chunksCol);
            if (res != null)
            {
                res.LastSnowAccumUpdateTotalHours = upTo;
                res.Coords = chunkPos.Copy();
            }
            __result = res;
            return false;
        }

        /// <summary>Snow blocks near players also melt by themselves, by the warmth of the moment (a plant's snow at once over 4 °C): not while snow
        /// lies there by the hours (<see cref="ChunkPrefix"/> takes it as those thaw), and elsewhere, as under a roof or where a player put it, at
        /// our rate. Called on the server's thread for random ticks.</summary>
        static void MeltPostfix(Block __instance, BlockPos pos, Random offThreadRandom, ref bool __result, object extra)
        {
            if (!__result || !ClimatePatches.Active || !(__instance is BlockSnowLayer || extra is "melt")) return;
            __result = offThreadRandom.NextDouble() < Thaw && !PackAt(pos);
        }

        static bool PackAt(BlockPos pos)
        {
            if (pos.dimension != 0 || !packs.TryGetValue((pos.X / 32, pos.Z / 32), out var g)) return false;
            int rs = g.RegionSize;
            return g.At(g.Pack, pos.X % rs / (float)rs, pos.Y, pos.Z % rs / (float)rs) > 0.05f;
        }

        static bool AtHeightPrefix(SnowAccumSnapshot __instance, float x, float y, float z, ref float __result)
        {
            if (__instance is not GroundSum g) return true;
            __result = g.At(x, y, z);
            return false;
        }
    }
}
