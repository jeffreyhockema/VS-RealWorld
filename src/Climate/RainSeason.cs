using System;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// The seasons of the rain. Vanilla rains by the yearly figure alone, all year the same: in the Coast Range, where 1,900 mm
    /// fall and 4% of it in June to August, two hours in five were wet in July as in December. Here the share of wet hours
    /// follows the month (docs/FORMAT.md "Climate"): the place's yearly rain and its June-August share (PRISM, in the map region's
    /// mod data, so the clients agree) give the month's rain, that the share of wet hours, and that the number vanilla's weather
    /// wants (ClimatePatches.SeasonalRain puts it in). The yearly figure stays what plants, animals and the rain labels read.
    /// </summary>
    public static class RainSeason
    {
        /// <summary>Region mod data: one byte per climate map pixel, 1 + 254 x the June-August share of the year's rain (0 = none).</summary>
        public const string ModDataKey = "realworld:rainseason";

        public static byte PackShare(double share) => (byte)Math.Clamp(1 + (int)Math.Round(share * 254), 1, 255);

        /// <summary>
        /// The month's rain over the yearly mean, less one, where the summer is bone dry: January to December, at mid-month. The
        /// shape is western Oregon's; its June-August mean is -1 and its yearly mean 0, so a place keeps both its yearly rain and
        /// its own summer share.
        /// </summary>
        static readonly double[] Shape = { 1.07, 0.52, 0.375, -0.21, -0.47, -0.76, -1.13, -1.10, -0.80, -0.14, 1.145, 1.50 };

        /// <summary>The rain of this time of year over the yearly mean rate, at a place with this June-August share. Month: 0 to 12 from 1 January.</summary>
        public static double Factor(double summerShare, double month)
        {
            double p = GameMath.Mod(month - 0.5, 12);
            int i = Math.Min((int)p, 11);
            double t = p - i, s = Shape[i] + (Shape[(i + 1) % 12] - Shape[i]) * t;
            return Math.Max(0, 1 + (1 - 4 * summerShare) * s);
        }

        /// <summary>
        /// The share of hours with rain when it falls at this yearly rate (mm a year). Wetter months rain harder as well as longer,
        /// hence the power: 0.32 in a Coast Range December, 0.05 over the year in Bend.
        /// </summary>
        public static double WetShare(double mmPerYear) => 0.32 * Math.Pow(Math.Max(0, mmPerYear) / 3800, 0.7);

        // vanilla's weather noise, measured over 48 seeds and two years each: the share of hours in which it rains for its
        // wetness term w = (rainfall - 0.6) x 2. Under -1 (vanilla's driest, 3% of hours) the rest is taken off the clouds.
        static readonly double[] Wet = { 0, 0.0087, 0.0115, 0.0151, 0.0194, 0.0248, 0.0315, 0.0403, 0.0520, 0.0651, 0.0814, 0.0999, 0.1213, 0.1460, 0.1731, 0.2026, 0.2337, 0.2675, 0.3025, 0.3396, 0.3794, 0.4193, 0.4597, 0.5014, 0.5426 };
        static readonly double[] W = { -2, -1.5, -1.4, -1.3, -1.2, -1.1, -1, -0.9, -0.8, -0.7, -0.6, -0.5, -0.4, -0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8 };

        /// <summary>Vanilla's wetness term for a share of wet hours (-2 to 0.8; under -1 see above).</summary>
        public static double Wetness(double wetShare)
        {
            if (!(wetShare > 0)) return W[0];
            for (int i = 1; i < Wet.Length; i++)
                if (wetShare <= Wet[i]) return W[i - 1] + (W[i] - W[i - 1]) * (wetShare - Wet[i - 1]) / (Wet[i] - Wet[i - 1]);
            return W[W.Length - 1];
        }

        [ThreadStatic] static IBlockAccessor lastBa;
        [ThreadStatic] static int lastX, lastZ;
        [ThreadStatic] static double lastDay;
        [ThreadStatic] static double lastW;

        /// <summary>The wetness term at a place and time, or NaN where the region has no data (vanilla's rain then). Called from several threads.</summary>
        public static double WetnessAt(IWorldAccessor world, double x, double z, double totalDays)
        {
            var ba = world?.BlockAccessor;
            var cal = world?.Calendar;
            if (ba == null || cal?.OnGetLatitude == null || x < 0 || z < 0) return double.NaN;
            // the weather asks several times over for one spot; 16 blocks and a tenth of a day change nothing
            int kx = (int)x >> 4, kz = (int)z >> 4;
            double day = Math.Floor(totalDays * 10);
            if (cal.SeasonOverride == null && ReferenceEquals(lastBa, ba) && kx == lastX && kz == lastZ && day == lastDay) return lastW;
            double w = double.NaN;
            if (YearAt(ba, (int)x, (int)z, out double mm, out double share))
                w = Wetness(WetShare(mm * Factor(share, RealClimate.Month(cal, cal.OnGetLatitude(z), totalDays))));
            if (double.IsNaN(w)) return w;      // the region may not have come yet: ask again
            lastBa = ba; lastX = kx; lastZ = kz; lastDay = day; lastW = w;
            return w;
        }

        /// <summary>The year's rain (mm) and its June-August share at a block from its map region; false where it has none.</summary>
        public static bool YearAt(IBlockAccessor ba, int x, int z, out double mm, out double share)
        {
            mm = share = 0;
            int rs = ba.RegionSize;
            if (rs <= 0 || x < 0 || z < 0) return false;
            var region = ba.GetMapRegion(x / rs, z / rs);
            var map = region?.ClimateMap;
            var season = region?.GetModdata(ModDataKey);
            if (map?.Data == null || map.Size == 0 || season == null || season.Length < map.Size * map.Size) return false;
            int inner = map.InnerSize, pad = map.TopLeftPadding, size = map.Size;
            double fx = (x % rs) / (double)rs * inner, fz = (z % rs) / (double)rs * inner;
            int x0 = (int)fx, z0 = (int)fz;
            double tx = fx - x0, tz = fz - z0, wsum = 0, units = 0;
            for (int k = 0; k < 4; k++)
            {
                int ix = x0 + (k & 1) + pad, iz = z0 + (k >> 1) + pad;
                if (ix >= size || iz >= size) continue;
                int i = iz * size + ix;
                double w = ((k & 1) == 1 ? tx : 1 - tx) * ((k >> 1) == 1 ? tz : 1 - tz);
                if (season[i] == 0 || w <= 0) continue;
                units += w * ((map.Data[i] >> 8) & 0xFF);
                share += w * (season[i] - 1) / 254.0;
                wsum += w;
            }
            if (wsum < 1e-6) return false;
            mm = ClimateMap.RainMm(units / wsum);
            share /= wsum;
            return true;
        }
    }
}
