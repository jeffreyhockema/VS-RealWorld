using System;
using System.Collections.Concurrent;
using System.Linq;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

#if FLORA_PACK
namespace RealWorldAssets.Trees
#else
namespace RealWorld.Worldgen
#endif
{
    /// <summary>
    /// What a tree generator's file says of the tree it will grow: the length of its trunks. Compiled into both mods
    /// (RealWorldAssets.csproj, FLORA_PACK).
    /// </summary>
    public static class TreeShape
    {
        /// <summary>
        /// A vanilla resin tree's trunk in <see cref="ResinChance"/>'s units (trunk steps of TreeGen.growBranch): Scots pine
        /// about 16, fir about 9 (treegen/scotspine.json, fir.json: widthloss 0.044, size 0.2 to 1 plus the suitability bonus,
        /// fir 0.8 of that). A step is about half a block: the checklist's vanilla worlds have 5.75 pine log blocks a column
        /// (0.058 resin logs a tree at otherLogChance 0.01), and our trees 15 log blocks a column where the estimate says 33.
        /// </summary>
        public const float VanillaTrunkLogs = 12.5f;

        sealed class Shape
        {
            public float SizeMul, SizeVar;
            public bool Resin;
            public int YOffset;
            public (float width, float loss)[] Trunks;
        }

        static System.Reflection.FieldInfo fConfig;
        static readonly ConcurrentDictionary<TreeGen, Shape> shapes = new();

        static Shape Of(TreeGen tg) => shapes.GetOrAdd(tg, t =>
        {
            try
            {
                fConfig ??= AccessTools.Field(typeof(TreeGen), "config");
                if (fConfig?.GetValue(t) is not TreeGenConfig cfg || cfg.trunks == null) return new Shape();
                return new Shape
                {
                    SizeMul = cfg.sizeMultiplier, SizeVar = cfg.sizeVar?.avg ?? 0, YOffset = cfg.yOffset, Resin = cfg.treeBlocks?.otherLogBlockCode != null,
                    Trunks = cfg.trunks.Select(tr => (tr.widthMultiplier, tr.randomWidthLoss != null ? tr.randomWidthLoss.avg : tr.widthloss)).ToArray(),
                };
            }
            catch (Exception) { return new Shape(); }
        });

        /// <summary>
        /// The TreeGenParams.otherBlockChance that gives a tree of this generator and size vanilla's resin logs per tree:
        /// vanilla's chance is per trunk log, and our trunks are several times as long as vanilla's. The trunk is estimated
        /// as TreeGen grows it: each trunk loses its widthloss a step and is log while at least 0.3 wide
        /// (TreeGenBranch.getBlockId); compared with <see cref="VanillaTrunkLogs"/>, vanilla's in the same units. 1 for trees
        /// without resin logs or as small as vanilla's.
        /// </summary>
        public static float ResinChance(ITreeGenerator gen, float size)
        {
            if (gen is not TreeGen tg || Of(tg) is not { Resin: true, Trunks: not null } shape) return 1;
            float logs = 0, width = size * shape.SizeMul + shape.SizeVar;
            foreach (var (w, loss) in shape.Trunks) if (loss > 0) logs += Math.Max(0, width * w - 0.3f) / loss;
            return logs <= VanillaTrunkLogs ? 1 : VanillaTrunkLogs / logs;
        }

        /// <summary>About how many blocks a tree of this generator and size stands over its ground (its longest trunk, grown
        /// until it has no width left); 0 for a generator that is not TreeGen's.</summary>
        public static float Height(ITreeGenerator gen, float size)
        {
            if (gen is not TreeGen tg || Of(tg) is not { Trunks: not null } shape) return 0;
            float most = 0, width = size * shape.SizeMul + shape.SizeVar;
            foreach (var (w, loss) in shape.Trunks) if (loss > 0) most = Math.Max(most, width * w / loss);
            return Math.Max(0, most + shape.YOffset);
        }

        public static void Clear() => shapes.Clear();
    }
}
