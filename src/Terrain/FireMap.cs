using System;

namespace RealWorld.Terrain
{
    /// <summary>
    /// What each fire-mosaic class (<c>.rwf</c>, docs/FORMAT.md "Fire") does to the vegetation placement. The map itself is a
    /// <see cref="VegetationMap"/> (<see cref="VegetationMap.LoadFire"/>); this is the table of effects, the numbers to tune.
    /// 0 none, 1 young regrowth after a stand-replacing fire, 2 young-to-mid stand, 3 a real recent burn (mature, no old
    /// growth), 4 open frequent-fire forest, 5 mixed-severity patch.
    /// </summary>
    public static class FireEffects
    {
        public readonly struct Effect
        {
            /// <summary>Multiplies the class's tree density (stems per chunk; the forest density map).</summary>
            public readonly double Trees;
            /// <summary>Multiplies the shrub density (the shrub map and the understory plants' weights).</summary>
            public readonly double Shrubs;
            /// <summary>Multiplies the share of vanilla's shrub spots that grow a young tree.</summary>
            public readonly double Saplings;
            /// <summary>Size-class weights young / mature / old that replace the class's own; null keeps them.</summary>
            public readonly (double young, double mature, double old)? Sizes;
            /// <summary>Canopy-gap amplitude that replaces the class's own; negative keeps it.</summary>
            public readonly double GapAmp;
            /// <summary>The old-growth variant of a class gives way to its ordinary class.</summary>
            public readonly bool NoOldGrowth;

            public Effect(double trees, double shrubs, double saplings, (double, double, double)? sizes, double gapAmp, bool noOld)
            {
                Trees = trees; Shrubs = shrubs; Saplings = saplings; Sizes = sizes; GapAmp = gapAmp; NoOldGrowth = noOld;
            }

            public bool IsNone => Trees == 1 && Shrubs == 1 && Saplings == 1 && Sizes == null && GapAmp < 0 && !NoOldGrowth;
        }

        public static readonly Effect None = new(1, 1, 1, null, -1, false);

        static readonly Effect[] effects =
        {
            None,
            // 1 young regrowth, 0-30 years: dense thin stems, a shrubfield and many saplings, hardly a big tree
            new(1.25, 1.6, 2.5, (92, 8, 0), 0.30, true),
            // 2 young-to-mid stand, 30-100 years: smaller trees, a thick understory
            new(1.10, 1.2, 1.5, (70, 30, 0), 0.40, true),
            // 3 a real burn of 1999-2025, 100-140 years old in the world: mature trees, no old growth
            new(0.95, 1.0, 1.0, (30, 70, 0), -1, true),
            // 4 frequent low-severity fire: an open, park-like stand of big trees, grass between, little brush
            new(0.55, 0.55, 0.4, (8, 57, 35), 0.80, false),
            // 5 mixed severity: a patchwork of gaps and thinned stands
            new(0.80, 1.3, 1.4, null, 1.0, false),
        };

        public static Effect Of(int fireClass) => fireClass > 0 && fireClass < effects.Length ? effects[fireClass] : None;
    }
}
