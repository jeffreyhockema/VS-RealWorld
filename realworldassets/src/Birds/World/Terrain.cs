using System;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.World
{
    /// <summary>What a bird can stand or sit on.</summary>
    public enum PerchKind : byte
    {
        None = 0,
        Canopy,   // top of leaves
        Branch,   // branchy leaves / leaves edge
        Shrub,    // low leaves / bushes
        Snag,     // top of a log with air above (dead tree top, stump)
        Trunk,    // side of a log (woodpeckers)
        Fence,    // fence posts, walls
        Reed,     // tall plants at water
        Ground,
        Water,    // water surface (ducks)
        Shallows, // ground under shallow water (herons)
        Rock,
    }

    /// <summary>Cheap block queries for flight and perching. Main thread only (uses the world block accessor).</summary>
    public static class Terrain
    {
        /// <summary>True if the block blocks flight (anything with a collision box, leaves included).</summary>
        public static bool Blocks(IBlockAccessor ba, int x, int y, int z)
        {
            Block b = ba.GetBlockRaw(x, y, z, BlockLayersAccess.Solid);
            if (b == null || b.Id == 0) return false;
            var boxes = b.CollisionBoxes;
            return boxes != null && boxes.Length > 0;
        }

        public static bool Blocks(IBlockAccessor ba, double x, double y, double z)
            => Blocks(ba, (int)Math.Floor(x), (int)Math.Floor(y), (int)Math.Floor(z));

        /// <summary>
        /// True if the point is inside an actual collision box (finer than Blocks: slabs, fences). Also checks the block below,
        /// whose boxes may reach above it (fences and walls are 1.5 high).
        /// </summary>
        public static bool InsideCollision(IBlockAccessor ba, double x, double y, double z)
        {
            int bx = (int)Math.Floor(x), by = (int)Math.Floor(y), bz = (int)Math.Floor(z);
            double lx = x - bx, ly = y - by, lz = z - bz;
            return InBoxes(ba.GetBlockRaw(bx, by, bz, BlockLayersAccess.Solid), lx, ly, lz)
                || InBoxes(ba.GetBlockRaw(bx, by - 1, bz, BlockLayersAccess.Solid), lx, ly + 1, lz);
        }

        static bool InBoxes(Block b, double lx, double ly, double lz)
        {
            if (b == null || b.Id == 0) return false;
            var boxes = b.CollisionBoxes;
            if (boxes == null) return false;
            foreach (var c in boxes)
                if (lx >= c.X1 && lx <= c.X2 && ly >= c.Y1 && ly <= c.Y2 && lz >= c.Z1 && lz <= c.Z2) return true;
            return false;
        }

        public static bool IsWater(IBlockAccessor ba, int x, int y, int z)
        {
            Block f = ba.GetBlockRaw(x, y, z, BlockLayersAccess.Fluid);
            if (f == null || f.Id == 0 || !f.IsLiquid() || f.LiquidCode == null) return false;
            return f.LiquidCode.Contains("water") && !f.LiquidCode.Contains("boiling");
        }

        public static bool IsAnyLiquid(IBlockAccessor ba, int x, int y, int z)
        {
            Block f = ba.GetBlockRaw(x, y, z, BlockLayersAccess.Fluid);
            return f != null && f.Id != 0 && f.IsLiquid();
        }

        /// <summary>Top of the collision boxes of the block (0..1, + block y), or NaN if it has none.</summary>
        public static double TopOf(IBlockAccessor ba, int x, int y, int z)
        {
            Block b = ba.GetBlockRaw(x, y, z, BlockLayersAccess.Solid);
            if (b == null || b.Id == 0) return double.NaN;
            var boxes = b.CollisionBoxes;
            if (boxes == null || boxes.Length == 0) return double.NaN;
            double top = 0;
            foreach (var c in boxes) top = Math.Max(top, c.Y2);
            return y + top;
        }

        /// <summary>
        /// Standing surface under (x, y, z): scans down up to <paramref name="maxDown"/> blocks from y + 0.5 and returns the
        /// first collision top, or NaN. Liquid surfaces count as a surface only when <paramref name="water"/> is set.
        /// </summary>
        public static double SurfaceBelow(IBlockAccessor ba, double x, double y, double z, int maxDown, bool water = false)
        {
            int bx = (int)Math.Floor(x), bz = (int)Math.Floor(z);
            int start = (int)Math.Floor(y + 0.5);
            for (int by = start; by >= start - maxDown; by--)
            {
                if (water && IsAnyLiquid(ba, bx, by, bz) && !IsAnyLiquid(ba, bx, by + 1, bz)) return by + 0.9;
                double top = TopOf(ba, bx, by, bz);
                if (!double.IsNaN(top) && top <= y + 0.55) return top;
            }
            return double.NaN;
        }

        /// <summary>Height of the highest non-air block (rain map) at x, z.</summary>
        public static int RainTop(IBlockAccessor ba, double x, double z) => ba.GetRainMapHeightAt((int)Math.Floor(x), (int)Math.Floor(z));

        const byte Unknown = 255;
        static byte[] kindById = System.Array.Empty<byte>();

        /// <summary>Forgets the kinds by block id (block ids belong to a world).</summary>
        public static void ResetKinds() => kindById = System.Array.Empty<byte>();

        /// <summary>The kind of a block, worked out from its material and code once per block id (a column scan asks thousands of times).</summary>
        public static PerchKind KindOf(Block b)
        {
            if (b == null || b.Id == 0) return PerchKind.None;
            int id = b.Id;
            var cache = kindById;
            if (id >= cache.Length)
            {
                var grown = new byte[Math.Max(id + 1, cache.Length * 2)];
                System.Array.Fill(grown, Unknown);
                cache.CopyTo(grown, 0);
                kindById = cache = grown;
            }
            byte k = cache[id];
            if (k == Unknown) cache[id] = k = (byte)Classify(b);
            return (PerchKind)k;
        }

        static PerchKind Classify(Block b)
        {
            string path = b.Code?.Path ?? "";
            switch (b.BlockMaterial)
            {
                case EnumBlockMaterial.Leaves:
                    return path.StartsWith("leavesbranchy", StringComparison.Ordinal) ? PerchKind.Branch : PerchKind.Canopy;
                case EnumBlockMaterial.Wood:
                    if (path.StartsWith("log", StringComparison.Ordinal) || path.Contains("-log") || path.StartsWith("debarkedlog", StringComparison.Ordinal)) return PerchKind.Snag;
                    if (path.Contains("fence") || path.Contains("palisade")) return PerchKind.Fence;
                    return PerchKind.Rock;   // planks, furniture: a hard perch
                case EnumBlockMaterial.Plant:
                    if (path.StartsWith("tallplant", StringComparison.Ordinal) || path.Contains("cattail") || path.Contains("reed") || path.Contains("papyrus")) return PerchKind.Reed;
                    return PerchKind.None;
                case EnumBlockMaterial.Soil:
                case EnumBlockMaterial.Sand:
                case EnumBlockMaterial.Gravel:
                case EnumBlockMaterial.Snow:
                    return PerchKind.Ground;
                case EnumBlockMaterial.Stone:
                case EnumBlockMaterial.Ore:
                case EnumBlockMaterial.Brick:
                case EnumBlockMaterial.Ceramic:
                    if (path.Contains("fence") || path.Contains("wall")) return PerchKind.Fence;
                    return PerchKind.Rock;
                case EnumBlockMaterial.Ice:
                    return PerchKind.Ground;
                default:
                    return PerchKind.None;
            }
        }

        public static string KindName(PerchKind k) => k.ToString().ToLowerInvariant();

        public static PerchKind ParseKind(string s)
            => Enum.TryParse<PerchKind>(s, true, out var k) ? k : PerchKind.None;
    }
}
