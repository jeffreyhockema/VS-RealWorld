using System;
using RealWorld;
using RealWorld.ClimateRules;
using RealWorld.Worldgen;
using Vintagestory.API.Datastructures;
using Vintagestory.GameContent;

/// <summary>Rules vanilla ties to the world's height or the sea, in a world of real height: deposits' height limits, snow by height.</summary>
static class HeightTests
{
    const int Sea = 110;

    public static void Run(Action<bool, string> check)
    {
        Deposits(check); Snow(check); Settings(check); Clouds(check);
    }

    static void Settings(Action<bool, string> check)
    {
        check(new WorldParams().HeightRules == 0 && WorldParams.FromSave("{\"MapSizeX\":200704}").HeightRules == 0, "an older world keeps the caves and deposit limits it was made with");
        check(WorldParams.FromSave("{\"MapSizeX\":200704,\"HeightRules\":1}").HeightRules == 1, "a new world keeps the new ones");
    }

    static void Clouds(Action<bool, string> check)
    {
        int low = CloudHeight.Over(Sea + 60, Sea, 3680), high = CloudHeight.Over(Sea + 1800, Sea, 3680);
        check(low == Sea + (int)RainFog.CloudBase, "over a valley the clouds hang at the rain's cloud base");
        check(high == Sea + 1800 + CloudHeight.OverGround, "and over high ground above it");
        check(CloudHeight.Over(Sea + 4390, Sea, 4650) == 4650, "but not over the top of the world");
    }

    static void Deposits(Action<bool, string> check)
    {
        // what DepositVariant compares: 1 + height above the sea / (world height - sea level)
        static double Rel(double above, int height) => 1 + above / (height - Sea);
        foreach (int height in new[] { 1504, 3680, 4650 })
        {
            float halite = OreDepthSystem.HeightLimit(1.1f, height, true);
            foreach (double m in new[] { 5.0, 180, 600, 1300 }) check(Rel(m, height) <= halite, $"halite may lie in a desert {m} m up in a world {height} high");
            check(OreDepthSystem.HeightLimit(1f, height, true) == 1f && OreDepthSystem.HeightLimit(0.5f, height, false) == 0.5f, "a limit at or under the sea is left");
            // 5 blocks over the sea in vanilla (1 + 5/146) are 5 blocks here, not a share of the sky
            float low = OreDepthSystem.HeightLimit(1 + 5f / 146, height, true);
            check(Math.Abs((low - 1) * (height - Sea) - 5) < 0.05, "a low limit stays the height it is");
        }
        check(OreDepthSystem.HeightLimit(1.1f, 256, true) == 1.1f, "and nothing changes at vanilla's height");
    }

    static void Snow(Action<bool, string> check)
    {
        check(SnowHeights.HourlyAccum(3f, 0.5f) == -0.2f && SnowHeights.HourlyAccum(-3f, 0.6f) == 0.6f / 3 && SnowHeights.HourlyAccum(0.5f, 0f) < 0 && SnowHeights.HourlyAccum(0.5f, 0.3f) > 0, "snow falls and thaws as vanilla's does");
        // an hour of 5 °C and rain at the sea, 6.5 °C colder each 1,000 m
        const int top = 3679, limit = 10;
        var hour = new SnowAccumSnapshot { SnowAccumulationByRegionCorner = new FloatDataMap3D(2, 2, 2), SumTemperatureByRegionCorner = new FloatDataMap3D(2, 4, 2) };
        for (int x = 0; x < 2; x++)
            for (int z = 0; z < 2; z++)
            {
                hour.SumTemperatureByRegionCorner.SetValue(x, 0, z, 5f);
                hour.SumTemperatureByRegionCorner.SetValue(x, 1, z, 5f - 1.5f * 6.5f);
                hour.SumTemperatureByRegionCorner.SetValue(x, 2, z, 0.3f);
                hour.SumTemperatureByRegionCorner.SetValue(x, 3, z, 0.3f);
                hour.SnowAccumulationByRegionCorner.SetValue(x, 0, z, SnowHeights.HourlyAccum(5f, 0.3f));
                hour.SnowAccumulationByRegionCorner.SetValue(x, 1, z, SnowHeights.HourlyAccum(-18f, 0.3f));
            }
        float At(int m)
        {
            var sum = new float[8];
            SnowHeights.AddHour(hour, sum, new float[8], 2, Sea + m, Sea, top, limit);
            for (int c = 1; c < 4; c++) check(sum[c] == sum[0], "the four corners alike");
            return sum[0];
        }
        check(Math.Abs(At(0) + SnowHeights.Thaw * 5f / 15) < 1e-4 && At(400) < 0, "it thaws at the sea and at 400 m (2.4 °C)");
        check(Math.Abs(At(600) - 0.1f) < 1e-4 && Math.Abs(At(1000) - 0.1f) < 1e-4 && Math.Abs(At(3000) - 0.1f) < 1e-4, "and snows from 1.5 °C (540 m) up");
        // an hour an older version saved: vanilla's straight line from the sea to the top, which thawed at 1,000 m
        hour.SumTemperatureByRegionCorner = null;
        float bottom = SnowHeights.HourlyAccum(5f, 0.3f), sky = 0.1f;
        check(Math.Abs(At(1000) - SnowHeights.Thaw * (bottom + (sky - bottom) * 1000f / (top + 1 - Sea))) < 1e-4 && At(1000) < 0, "an hour saved before is read as vanilla reads it");
        var full = new float[8];
        for (int k = 0; k < 200; k++) SnowHeights.AddHour(hour, full, new float[8], 2, Sea, Sea, top, 3.6f);
        check(full[0] == -3.6f, "the sum stays within the layers' limit");
        Pack(check);
    }

    /// <summary>A mountain in winter: a warm spell takes the snow nobody sees, spring takes it all.</summary>
    static void Pack(Action<bool, string> check)
    {
        static SnowAccumSnapshot Hour(float t, float rain)
        {
            var h = new SnowAccumSnapshot { SnowAccumulationByRegionCorner = new FloatDataMap3D(2, 2, 2), SumTemperatureByRegionCorner = new FloatDataMap3D(2, 4, 2) };
            for (int x = 0; x < 2; x++)
                for (int z = 0; z < 2; z++)
                    for (int k = 0; k < 4; k++) h.SumTemperatureByRegionCorner.SetValue(x, k, z, k < 2 ? t : rain);
            return h;
        }
        const float limit = 3.6f;
        float[] pack = new float[8], sum = new float[8];
        float Days(int days, float t, float rain)
        {
            var h = Hour(t, rain);
            for (int i = 0; i < 24 * days; i++) SnowHeights.AddHour(h, sum, pack, 2, Sea + 1000, Sea, 3679, limit);
            return sum[0];
        }
        check(Days(5, -2f, 0.4f) == limit && Math.Abs(pack[0] - 16) < 0.01, "five days of snow fill the ground and leave a pack");
        check(Days(4, 5f, 0f) == limit && pack[0] > limit, "four days of 5 °C leave the snow seen as it was");
        float bare = Days(8, 8f, 0f);
        check(bare < 0 && pack[0] == 0, "and a warm week more takes it all");
        // a chunk that had those hours already gets nothing for them, but knows its pack
        var late = new float[8];
        for (int i = 0; i < 120; i++) SnowHeights.AddHour(Hour(-2f, 0.4f), null, late, 2, Sea + 1000, Sea, 3679, limit);
        check(Math.Abs(late[0] - 16) < 0.01, "the pack is summed again from hours the chunk has had");
        for (int i = 0; i < 2000; i++) SnowHeights.AddHour(Hour(-9f, 1f), null, late, 2, Sea + 1000, Sea, 3679, limit);
        check(late[0] == SnowHeights.PackMost, "and has an end");
    }
}
