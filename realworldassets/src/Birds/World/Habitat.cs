using System;
using RealWorldAssets.Birds.Species;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.World
{
    public struct HabitatSample
    {
        public double Temp, Rain, Forest, Daylight, Hour;
        /// <summary>Real height of the ground above the sea, in metres (negative below it: Death Valley, the Delta's islands).</summary>
        public double ElevationM;
        /// <summary>Real latitude of the spot (NaN outside a Real World world's data).</summary>
        public double Lat;
        public int Month;          // 1..12, northern-hemisphere equivalent
        public bool WaterNear, WaterHere;

        public override string ToString() => $"T={Temp:0.0} rain={Rain:0.00} forest={Forest:0.00} month={Month} light={Daylight:0.00} elev={ElevationM:0}m lat={Lat:0.00} water={(WaterHere ? "here" : WaterNear ? "near" : "no")}";
    }

    /// <summary>Climate/season/time sampling and species fit.</summary>
    public static class Habitat
    {
        static IWorldAccessor modelOf;
        static RealWorld.Terrain.TerrainModel model;
        static RealWorld.WorldParams wparams;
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
                Daylight = world.Calendar.GetDayLightStrength(at.X, at.Z),
                Hour = world.Calendar.HourOfDay,
                Month = 1 + (int)(rel * 12) % 12,
                Lat = double.NaN,
            };
            if (modelOf != world || model == null)
            {
                modelOf = world;
                var rws = world.Api?.ModLoader.GetModSystem<RealWorld.RealWorldSystem>();
                model = rws?.Model; wparams = rws?.Params;
            }
            s.ElevationM = Metres(y - sea, wparams);
            if (model != null) { model.ToGeo(at.X, at.Z, out double lat, out _); s.Lat = lat; }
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

        /// <summary>Blocks above the sea as real metres: one block a metre, except above the compression height in a compressed world.</summary>
        static double Metres(int blocks, RealWorld.WorldParams p)
        {
            if (p != null && p.Vertical == "compressed" && blocks > p.CompressAboveM && p.CompressFactor > 0)
                return p.CompressAboveM + (blocks - p.CompressAboveM) / p.CompressFactor;
            return blocks;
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
