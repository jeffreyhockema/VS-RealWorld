using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

#if FLORA_PACK
namespace RealWorldAssets.Trees
#else
namespace RealWorld.ClimateRules
#endif
{
    /// <summary>
    /// Keeps vanilla's wild beehive patch from crashing on a content mod's logs, and gives them the hive of their own domain,
    /// &lt;domain&gt;:wildbeehive-inlog-&lt;wood&gt; (Real World Asset Pack has one per species). BlockBeehive.TryPlaceBlockForWorldGen hollows out the
    /// first upright log it finds 2-7 blocks under the patch position and puts game:wildbeehive-inlog-&lt;wood&gt; there, taking
    /// &lt;wood&gt; from the log block above it. Vanilla has that block only for its own woods, so for another mod's log the lookup is
    /// null, the method throws, and the whole Vegetation pass of that chunk column is lost. This prefix walks the same blocks
    /// with the same tests (BlockBeehive.cs, VS 1.22) and, only when the original would reach that lookup and find nothing,
    /// skips it and reports "not placed". Every other case, vanilla logs and hives hanging from leaves included, runs vanilla's
    /// code unchanged. Patched by TreeRoster.Patch on its Harmony instance.
    /// </summary>
    public static class BeehiveGuard
    {
        [System.ThreadStatic] static BlockPos at;

        public static bool Prefix(IBlockAccessor blockAccessor, BlockPos pos, ref bool __result)
        {
            at ??= new BlockPos(0);
            for (int i = 2; i < 7; i++)
            {
                at.Set(pos.X, pos.Y - i, pos.Z);
                Block block = blockAccessor.GetBlock(at);
                EnumBlockMaterial mat = block.GetBlockMaterial(blockAccessor, at, null);
                if ((mat != EnumBlockMaterial.Wood && mat != EnumBlockMaterial.Leaves) || !block.SideSolid[BlockFacing.DOWN.Index]) continue;

                at.Set(pos.X, pos.Y - i - 1, pos.Z);
                Block below = blockAccessor.GetBlock(at);
                EnumBlockMaterial matBelow = below.GetBlockMaterial(blockAccessor, at, null);
                BlockPos under = at.DownCopy();
                if (matBelow == EnumBlockMaterial.Wood && mat == EnumBlockMaterial.Wood
                    && blockAccessor.GetBlock(under).GetBlockMaterial(blockAccessor, under, null) == EnumBlockMaterial.Wood
                    && below.Variant["rotation"] == "ud")
                {
                    string wood = block.Variant["wood"];
                    if (blockAccessor.GetBlock(new AssetLocation("wildbeehive-inlog-" + wood)) != null) return true;
                    // a content mod's wood: its own hive block, in the log's domain (Oregon's are made by tools/assets/make_tree.py), as vanilla does
                    Block ours = blockAccessor.GetBlock(new AssetLocation(block.Code.Domain, "wildbeehive-inlog-" + wood));
                    if (ours != null && ours.BlockId != 0)
                    {
                        blockAccessor.SetBlock(ours.BlockId, at);
                        if (ours.EntityClass != null) blockAccessor.SpawnBlockEntity(ours.EntityClass, at, null);
                        __result = true;
                        return false;
                    }
                    __result = false;
                    return false;
                }
                // the original returns (or places a hanging hive) at this point either way
                if (matBelow == EnumBlockMaterial.Leaves || matBelow == EnumBlockMaterial.Air) return true;
            }
            return true;
        }
    }
}
