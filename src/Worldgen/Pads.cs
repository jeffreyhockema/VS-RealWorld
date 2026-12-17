using System;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// A level pad cut and filled into the real ground for a vanilla structure that needs flat land (story locations,
    /// trader camps), the way vanilla's forced "veryflat" landform gives it flat land: the pad's rectangle is at one
    /// height, and a margin around it blends back to the ground's own height (a smoothstep on the distance from the
    /// rectangle). A column keeps its own top layers (grass, soil) at its new height; a fill below them is the soil
    /// and rock that were under it. Columns under water are left alone (sites are chosen dry), and so are columns with
    /// something built on them (a ruin's walls, a bridge deck, a structure placed before).
    /// </summary>
    public static class Pads
    {
        /// <summary>
        /// The ground height (top block) a pad asks of column (x, z) whose own height is <paramref name="h"/>: the level
        /// inside the rectangle (inclusive corners), blending back to h across the margin, and h beyond it.
        /// </summary>
        public static int Target(int x, int z, int x0, int z0, int x1, int z1, int level, int margin, int h)
        {
            int dx = x < x0 ? x0 - x : x > x1 ? x - x1 : 0;
            int dz = z < z0 ? z0 - z : z > z1 ? z - z1 : 0;
            if (dx == 0 && dz == 0) return level;
            double d = Math.Sqrt(dx * dx + dz * dz);
            if (margin <= 0 || d >= margin) return h;
            double t = d / margin;
            double s = t * t * (3 - 2 * t);
            return (int)Math.Round(level + (h - level) * s);
        }

        /// <summary>Whether column (x, z) is within a pad's rectangle or its margin.</summary>
        public static bool Touches(int x0, int z0, int x1, int z1, int margin, int ax0, int az0, int ax1, int az1)
            => ax1 >= x0 - margin && ax0 <= x1 + margin && az1 >= z0 - margin && az0 <= z1 + margin;

        /// <summary>
        /// Moves one column of a chunk column being generated (the terrain pass, after the soil layers) to a new ground
        /// height. False when nothing changed (same height, or water over it).
        /// </summary>
        public static bool ReshapeColumn(IServerChunk[] chunks, int lx, int lz, int target)
        {
            var mc = chunks[0].MapChunk;
            int i2 = lz * 32 + lx;
            int h = mc.WorldGenTerrainHeightMap[i2];
            int maxY = chunks.Length * 32 - 3;
            target = Math.Clamp(target, 4, maxY);
            if (target == h || h < 4 || h >= maxY) return false;
            int Idx(int y) => ((y % 32) * 32 + lz) * 32 + lx;
            if (chunks[(h + 1) / 32].Data.GetFluid(Idx(h + 1)) != 0 || chunks[h / 32].Data.GetFluid(Idx(h)) != 0) return false;
            int Get(int y) => chunks[y / 32].Data.GetBlockIdUnsafe(Idx(y));
            void Set(int y, int id)
            {
                var d = chunks[y / 32].Data;
                d.SetBlockUnsafe(Idx(y), id);
                d.SetFluid(Idx(y), 0);
            }
            int l0 = Get(h), l1 = Get(h - 1), l2 = Get(h - 2), deep = Get(h - 3);
            if (target < h)
            {
                for (int y = target + 1; y <= h + 1; y++) Set(y, 0);
                Set(target, l0); Set(target - 1, l1); Set(target - 2, l2);
            }
            else
            {
                Set(h + 1, 0);
                for (int y = h; y < target; y++)
                {
                    int depth = target - y;
                    Set(y, depth == 1 ? l1 : depth == 2 ? l2 : deep);
                }
                Set(target, l0);
            }
            mc.WorldGenTerrainHeightMap[i2] = (ushort)target;
            mc.RainHeightMap[i2] = (ushort)target;
            if (mc.YMax <= target) mc.YMax = (ushort)(target + 1);
            HalfMap.Clear(mc, i2);
            return true;
        }

        /// <summary>
        /// Levels a pad through a world generation block accessor (structure placement in the terrain-features pass, which
        /// may reach into the neighbouring chunk columns): every column of the rectangle and its margin but those
        /// <see cref="Plan"/> leaves alone. Returns the columns changed.
        /// </summary>
        public static int Level(IBlockAccessor ba, int x0, int z0, int x1, int z1, int level, int margin)
        {
            var pos = new BlockPos(0);
            int changed = 0;
            for (int x = x0 - margin; x <= x1 + margin; x++)
            {
                for (int z = z0 - margin; z <= z1 + margin; z++)
                {
                    if (!Plan(ba, pos, x, z, x0, z0, x1, z1, level, margin, out var mc, out int i2, out int h, out int target)) continue;
                    int l0 = ba.GetBlockId(pos.Set(x, h, z)), l1 = ba.GetBlockId(pos.Set(x, h - 1, z)), l2 = ba.GetBlockId(pos.Set(x, h - 2, z)), deep = ba.GetBlockId(pos.Set(x, h - 3, z));
                    if (target < h)
                    {
                        for (int y = target + 1; y <= h + 1; y++) ba.SetBlock(0, pos.Set(x, y, z));
                        ba.SetBlock(l0, pos.Set(x, target, z)); ba.SetBlock(l1, pos.Set(x, target - 1, z)); ba.SetBlock(l2, pos.Set(x, target - 2, z));
                    }
                    else
                    {
                        ba.SetBlock(0, pos.Set(x, h + 1, z));
                        for (int y = h; y < target; y++)
                        {
                            int depth = target - y;
                            ba.SetBlock(depth == 1 ? l1 : depth == 2 ? l2 : deep, pos.Set(x, y, z));
                        }
                        ba.SetBlock(l0, pos.Set(x, target, z));
                    }
                    mc.WorldGenTerrainHeightMap[i2] = (ushort)target;
                    mc.RainHeightMap[i2] = (ushort)Math.Max(target, 0);
                    if (mc.YMax <= target) mc.YMax = (ushort)(target + 1);
                    HalfMap.Clear(mc, i2);
                    mc.MarkDirty();
                    changed++;
                }
            }
            return changed;
        }

        /// <summary>
        /// Whether <see cref="Level"/> would move column (x, z), and to what height. Not a column under water, nor one with
        /// something standing above its ground (a structure or ruin placed before): cutting under it would leave it floating.
        /// </summary>
        static bool Plan(IBlockAccessor ba, BlockPos pos, int x, int z, int x0, int z0, int x1, int z1, int level, int margin,
            out IMapChunk mc, out int i2, out int h, out int target)
        {
            // shifts and masks, not / and %: a pad's margin at the world's west or north edge reaches negative x or z
            i2 = ((z & 31) << 5) | (x & 31);
            h = target = 0;
            mc = ba.GetMapChunk(x >> 5, z >> 5);
            if (mc == null) return false;
            int maxY = ba.MapSizeY - 3;
            h = mc.WorldGenTerrainHeightMap[i2];
            target = Math.Clamp(Target(x, z, x0, z0, x1, z1, level, margin, h), 4, maxY);
            if (target == h || h < 4 || h >= maxY) { target = h; return false; }
            if (mc.RainHeightMap[i2] > h
                || ba.GetBlock(pos.Set(x, h + 1, z), BlockLayersAccess.Fluid).Id != 0 || ba.GetBlock(pos.Set(x, h, z), BlockLayersAccess.Fluid).Id != 0)
            {
                target = h;
                return false;
            }
            return true;
        }

        /// <summary>The ground height (top block) column (x, z) will have after <see cref="Level"/> with these arguments.</summary>
        public static int PlannedHeight(IBlockAccessor ba, int x, int z, int x0, int z0, int x1, int z1, int level, int margin)
        {
            Plan(ba, new BlockPos(0), x, z, x0, z0, x1, z1, level, margin, out var mc, out _, out int h, out int target);
            return mc == null ? ba.GetTerrainMapheightAt(new BlockPos(x, 0, z)) : target;
        }

        /// <summary>The block that will be at (x, y, z) after <see cref="Level"/> with these arguments (the same moves as there).</summary>
        public static Block PlannedBlock(IBlockAccessor ba, int x, int y, int z, int x0, int z0, int x1, int z1, int level, int margin)
        {
            var pos = new BlockPos(0);
            if (!Plan(ba, pos, x, z, x0, z0, x1, z1, level, margin, out _, out _, out int h, out int target)) return ba.GetBlock(pos.Set(x, y, z));
            int from;
            if (target < h)
            {
                // a cut: the top three layers move down to the new height, everything above it up to h + 1 goes
                if (y > target && y <= h + 1) return ba.GetBlock(0);
                from = y == target ? h : y == target - 1 ? h - 1 : y == target - 2 ? h - 2 : y;
            }
            else
            {
                // a fill: the top layer at the new height, the next two under it, then the layer below them down to h
                int depth = target - y;
                from = y > target ? y : depth == 0 ? h : y < h ? y : depth == 1 ? h - 1 : depth == 2 ? h - 2 : h - 3;
            }
            return ba.GetBlock(pos.Set(x, from, z));
        }
    }
}
