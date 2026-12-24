using System;
using RealWorldAssets.Birds.Species;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.World
{
    public struct HabitatSample
    {
        public double Temp, Rain, Forest, Daylight, Hour;
        /// <summary>The year's mean temperature of the spot (world generation's climate), where <see cref="HasAnnualTemp"/>. Only an ordinary world uses it (see <see cref="Habitat.Score"/>).</summary>
        public double AnnualTemp;
        public bool HasAnnualTemp;
        /// <summary>Real height of the ground above the sea, in metres (an ordinary world: what its height stands for, Land.Metres; negative below it: Death Valley, the Delta's islands).</summary>
        public double ElevationM;
        /// <summary>Real latitude of the spot (NaN in an ordinary world, which has none).</summary>
        public double Lat;
        /// <summary>Real longitude (west negative; NaN in an ordinary world).</summary>
        public double Lon;
        public int Month;          // 1..12, northern-hemisphere equivalent
        public bool WaterNear, WaterHere;

        public override string ToString() => $"T={Temp:0.0} rain={Rain:0.00} forest={Forest:0.00} month={Month} light={Daylight:0.00} elev={ElevationM:0}m lat={Lat:0.00} water={(WaterHere ? "here" : WaterNear ? "near" : "no")}";
    }

    /// <summary>Climate/season/time sampling and species fit.</summary>
    public static class Habitat
    {
        static IWorldAccessor modelOf;
        static Land land;
        /// <summary>How far past a species' height band its spawn weight fades to nothing, in metres.</summary>
        const double ElevationSoftM = 150;

        public static HabitatSample Sample(IWorldAccessor world, Vec3d at)
        {
            var ba = world.BlockAccessor;
            var bp = at.AsBlockPos;
            var now = ba.GetClimateAt(bp, EnumGetClimateMode.NowValues);
            var gen = ba.GetClimateAt(bp, EnumGetClimateMode.WorldGenValues);
            float rel = world.Calendar.GetSeasonRel(bp);
            int sea = world.SeaLevel;
            // the ground, not the rain map's top (a redwood canopy is 100 m over it); over water its surface (the terrain map
            // there is the bottom, tens of metres under the sea)
            int yRain = ba.GetRainMapHeightAt(bp.X, bp.Z);
            int y = yRain > 0 && Terrain.IsWater(ba, bp.X, yRain, bp.Z) ? yRain : ba.GetTerrainMapheightAt(bp);

            var s = new HabitatSample
            {
                Temp = now?.Temperature ?? 10,
                Rain = gen?.WorldgenRainfall ?? now?.Rainfall ?? 0.5,
                Forest = gen?.ForestDensity ?? 0.3,
                Daylight = World.Daylight.At(world, at.X, at.Z),
                Hour = world.Calendar.HourOfDay,
                Month = 1 + (int)(rel * 12) % 12,
                Lat = double.NaN,
                Lon = double.NaN,
                AnnualTemp = gen?.WorldGenTemperature ?? 0,
                HasAnnualTemp = gen != null,
            };
            if (modelOf != world || land == null)
            {
                modelOf = world;
                land = world.Api is Vintagestory.API.Server.ICoreServerAPI sapi ? Land.Of(sapi) : null;
            }
            if (land?.RealWorld != false) s.HasAnnualTemp = false;   // the rule of a world without latitude is not for the real place
            s.ElevationM = land?.Metres(y - sea) ?? y - sea;
            if (land?.Model != null) { land.Model.ToGeo(at.X, at.Z, out double lat, out double lon); s.Lat = lat; s.Lon = lon; }
            // water: the spot itself or within ~20 m (cheap ring of rain-map probes)
            s.WaterHere = TopIsWater(ba, bp.X, bp.Z);
            if (s.WaterHere) s.WaterNear = true;
            else
            {
                for (int i = 0; i < 16 && !s.WaterNear; i++)
                {
                    double a = i * Math.PI / 8, r = 8 + (i % 2) * 12;
                    s.WaterNear = TopIsWater(ba, (int)(bp.X + Math.Sin(a) * r), (int)(bp.Z + Math.Cos(a) * r));
                }
            }
            return s;
        }

        static bool TopIsWater(IBlockAccessor ba, int x, int z)
        {
            int y = ba.GetRainMapHeightAt(x, z);
            return y > 0 && Terrain.IsWater(ba, x, y, z);
        }

        /// <summary>Spawn weight of a species at a sampled spot (0 = cannot live here now).</summary>
        public static double Score(SpeciesDef sp, HabitatSample h)
        {
            var hb = sp.Habitat;
            double w = hb.Abundance;
            w *= Band(h.Temp, hb.Temp, hb.TempOpt);
            w *= Range(h.Rain, hb.Rain, 0.15);
            w *= Range(h.Forest, hb.Forest, 0.15);
            w *= Range(h.ElevationM, hb.Elevation, ElevationSoftM);
            if (hb.Lat != null && !double.IsNaN(h.Lat)) w *= Range(h.Lat, hb.Lat, 0.3);
            if (hb.Boxes != null && !double.IsNaN(h.Lat)) w *= InBoxes(h.Lat, h.Lon, hb.Boxes);
            // an ordinary world has no latitude to keep a species to its own country, so its year's mean climate does: today's
            // temperature alone would give an arctic summer the songbirds of a meadow and a jungle the robin
            if (double.IsNaN(h.Lat) && h.HasAnnualTemp) w *= Home(h.AnnualTemp, hb.TempOpt);
            if (hb.Months != null && hb.Months.Length == 12) w *= hb.Months[h.Month - 1];
            switch (hb.Water)
            {
                case "required": w *= h.WaterHere ? 1 : h.WaterNear ? 0.6 : 0; break;
                case "near": w *= h.WaterNear ? 1.2 : 0.15; break;
            }
            // time of day: nocturnal birds mostly appear at dusk/night, diurnal by day (night spawns are roosting birds, rare)
            bool night = h.Daylight < 0.25;
            switch (sp.Activity.Cycle)
            {
                case "nocturnal": w *= night ? 1 : 0.08; break;
                case "crepuscular": w *= h.Daylight > 0.15 && h.Daylight < 0.7 ? 1 : 0.3; break;
                default: w *= night ? (sp.Activity.NightSong != null && sp.Activity.NightSong.Active(h.Month) ? 0.6 : 0.1) : 1; break;
            }
            return Math.Max(0, w);
        }

        /// <summary>
        /// How well a year's mean temperature suits a species that has no latitude to go by: 1 from 6 degrees under the bottom of its
        /// optimum to the top of it (the year's mean lies under the warm season the optimum describes), falling to 0 over 4 degrees
        /// below and 4 above. Where the mean is not known or the species names no optimum: 1.
        /// </summary>
        internal static double Home(double annual, double[] opt)
        {
            if (double.IsNaN(annual) || opt == null || opt.Length < 2) return 1;
            double lo = opt[0] - 6, hi = opt[1];
            if (annual >= lo && annual <= hi) return 1;
            return annual < lo ? Math.Max(0, 1 - (lo - annual) / 4) : Math.Max(0, 1 - (annual - hi) / 4);
        }

        /// <summary>Lets go of the world's land when it closes.</summary>
        internal static void Release() { modelOf = null; land = null; }

        /// <summary>The best of a species' range boxes ([south, north, west, east] in degrees), fading out over 0.3 degrees past an edge.</summary>
        static double InBoxes(double lat, double lon, double[][] boxes)
        {
            double best = 0;
            foreach (var b in boxes)
            {
                if (b == null || b.Length < 4) continue;
                double past = Math.Max(Math.Max(b[0] - lat, lat - b[1]), Math.Max(b[2] - lon, lon - b[3]));
                best = Math.Max(best, past <= 0 ? 1 : 1 - past / 0.3);
            }
            return best;
        }

        /// <summary>1 inside [a,b], falling linearly to 0 over `soft` outside.</summary>
        static double Range(double v, double[] r, double soft)
        {
            if (r == null || r.Length < 2) return 1;
            if (v >= r[0] && v <= r[1]) return 1;
            double d = v < r[0] ? r[0] - v : v - r[1];
            return Math.Max(0, 1 - d / soft);
        }

        /// <summary>Temperature: 0 outside the tolerated range, 1 in the optimum, 0.35..1 between.</summary>
        static double Band(double t, double[] tol, double[] opt)
        {
            if (tol != null && tol.Length >= 2 && (t < tol[0] || t > tol[1])) return 0;
            if (opt == null || opt.Length < 2) return 1;
            if (tol == null || tol.Length < 2) return 1;   // an optimum without a tolerated range: nothing to fade toward
            if (t >= opt[0] && t <= opt[1]) return 1;
            double edge = t < opt[0] ? (t - tol[0]) / Math.Max(1, opt[0] - tol[0]) : (tol[1] - t) / Math.Max(1, tol[1] - opt[1]);
            return 0.35 + 0.65 * Math.Clamp(edge, 0, 1);
        }
    }
}
