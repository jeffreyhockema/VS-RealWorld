using System;

namespace RealWorldAssets.Birds.Species
{
    /// <summary>
    /// A species' high flights (tuning key "sky"): passing flocks that cross the sky and never land near the player (migration
    /// in spring and fall, commutes to and from a roost at dusk and dawn), see Sky/SkyTraffic.cs. null = the species is never
    /// seen as a passing flock (it can still be sent over with /rw birds sky).
    /// </summary>
    public class SkyDef
    {
        /// <summary>v (geese, swans, cranes, cormorants), line (pelicans, gulls, ducks) or cloud (starlings, blackbirds, waxwings).</summary>
        public string Formation = "v";
        /// <summary>Relative frequency among the species that pass now (1 = a common migrant at its peak).</summary>
        public double Weight = 1;
        /// <summary>Flight height above the ground [min,max], metres.</summary>
        public double[] Altitude = { 40, 90 };
        /// <summary>Birds per flock [min,max] (scaled by DensityMult, capped by SkyMaxFlock).</summary>
        public int[] Group = { 6, 20 };
        /// <summary>Ground speed in m/s; 0 = the species' flight.cruise.</summary>
        public double Speed = 0;
        /// <summary>Months (1..12) of the northward passage and the compass heading in degrees (0 = north, 90 = east).</summary>
        public SkyPassage Spring;
        /// <summary>Months of the southward passage and its heading.</summary>
        public SkyPassage Fall;
        /// <summary>Commuting to a roost at dusk and out at dawn, relative frequency (0 = does not commute). The roost lies in a
        /// bearing that is the same for every flock of the area, so they all fly the same way; at dawn the other way.</summary>
        public double Commute = 0;
        /// <summary>Only where the species' habitat fits here (a coastal gull, pelican or cormorant is seen only along its coast and waters).</summary>
        public bool Habitat = false;
        /// <summary>Chance that a flock at dusk comes down to land on water near the player (swimmers only).</summary>
        public double DropIn = 0;
        /// <summary>Multiplier on the frequency at dawn and dusk (the usual time of passage).</summary>
        public double DawnDusk = 2.5;
        /// <summary>Spread of the heading, +- degrees.</summary>
        public double Jitter = 20;
        /// <summary>Lowest clearance over the treetops, metres.</summary>
        public double MinClear = 28;
    }

    public class SkyPassage
    {
        public int[] Months = Array.Empty<int>();
        /// <summary>Compass heading of the flight, degrees (0 = north, 90 = east, 180 = south).</summary>
        public double Heading = 0;

        public bool Has(int month) { foreach (var m in Months) if (m == month) return true; return false; }
    }
}
