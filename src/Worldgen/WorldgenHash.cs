namespace RealWorld.Worldgen
{
    /// <summary>
    /// The one integer hash the generation passes use for repeatable choices (road wear, ruins, canopy gaps): the same
    /// inputs give the same number in any chunk, on any thread, in any order.
    /// </summary>
    public static class WorldgenHash
    {
        /// <summary>A repeatable number in [0, 1) from up to four integers (a key such as a seed or a building, a position, and a salt).</summary>
        public static double Unit(int a, int x, int z, int salt)
        {
            unchecked
            {
                uint h = (uint)a * 0x9E3779B1u ^ (uint)x * 0x85EBCA77u ^ (uint)z * 0xC2B2AE3Du ^ (uint)salt * 0x27D4EB2Fu;
                h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15;
                return (h & 0xFFFFFF) / (double)0x1000000;
            }
        }

        /// <summary>Floor division (rounds towards −∞, unlike C#'s <c>/</c>, which truncates towards 0).</summary>
        public static int FloorDiv(int a, int b) => a >= 0 ? a / b : -((-a + b - 1) / b);
    }
}
