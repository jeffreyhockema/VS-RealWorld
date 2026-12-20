using System;
using RealWorldAssets.Trees;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;

namespace RealWorldAssets.Ordinary
{
    /// <summary>
    /// One of our trees as an ordinary world's generator grows it. Our generators are drawn to real heights, up to a hundred
    /// blocks, and an ordinary world has some 146 over its sea: a tree too tall for the sky over its ground is grown smaller, and
    /// not at all where even the smallest of its size would not fit. A tall tree keeps its distance from the trunks already
    /// standing, has vanilla's resin logs per tree rather than per log, and gets its finish (a nodding leader, a Joshua tree's crown).
    /// </summary>
    sealed class WildTree : ITreeGenerator
    {
        /// <summary>Open sky kept over a tree's top, in blocks.</summary>
        const int Headroom = 4;

        readonly ITreeGenerator gen;
        readonly string species;
        readonly float minSize;

        public WildTree(ITreeGenerator gen, string species, float minSize) { this.gen = gen; this.species = species; this.minSize = minSize; }

        public void GrowTree(IBlockAccessor ba, BlockPos pos, TreeGenParams p, IRandom random)
        {
            float height = TreeShape.Height(gen, p.size);
            int room = ba.MapSizeY - Headroom - pos.Y;
            if (height > room)
            {
                p.size *= room / height;
                if (p.size < minSize) return;
                height = room;
            }
            if (height > 14 && Crowded(ba, pos, 1 + (int)(height / 14))) return;
            p.otherBlockChance = TreeShape.ResinChance(gen, p.size);
            // the generator's own copy on this thread: a TreeGen keeps the tree it grows in its fields, and a sapling may be growing with it
            var ground = pos.Copy();
            TreeRoster.Own(gen).GrowTree(ba, pos, p, random);
            if (DeadWood.HasAfterGrowth(species)) DeadWood.AfterGrowth(species, ba, ground, random.NextInt);
        }

        /// <summary>Whether a trunk stands within so many blocks of a spot.</summary>
        static bool Crowded(IBlockAccessor ba, BlockPos at, int r)
        {
            var p = new BlockPos(at.dimension);
            for (int dx = -r; dx <= r + 1; dx++)
                for (int dz = -r; dz <= r + 1; dz++)
                {
                    p.Set(at.X + dx, at.Y + 3, at.Z + dz);
                    if (ba.GetBlock(p).BlockMaterial == EnumBlockMaterial.Wood) return true;
                }
            return false;
        }
    }
}
