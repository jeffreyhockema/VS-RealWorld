using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.GameContent;

namespace RealWorldAssets
{
    /// <summary>
    /// Taking a cutting from our wild berry bushes with a knife. The cutting is vanilla's (the block's cuttingBlockCode), and vanilla's
    /// code throws, on the client too, when that block does not exist: Wildcraft: Fruits and Nuts turns vanilla's berry bushes and their
    /// cuttings off. Then the bush gives the item its cuttingFallbackItem names (Wildcraft's clipping of the same berry), and where that is
    /// missing too no cutting can be taken. The knife asks the first behaviour that answers, so the blocktype lists this one before
    /// vanilla's FruitingBush, which does the rest as ever.
    /// </summary>
    public class BEBehaviorWildCutting : BlockEntityBehavior, IHarvestable
    {
        public const string Name = "RealWorldWildCutting";

        public BEBehaviorWildCutting(BlockEntity blockentity) : base(blockentity) { }

        BEBehaviorFruitingBush Bush => Blockentity.GetBehavior<BEBehaviorFruitingBush>();

        /// <summary>The code an attribute of the block names, in the block's own domain unless it says another.</summary>
        AssetLocation Code(string attribute)
        {
            string code = Block?.Attributes?[attribute].AsString();
            return string.IsNullOrEmpty(code) ? null : AssetLocation.Create(code, Block.Code.Domain);
        }

        bool HasVanilla => Code("cuttingBlockCode") is AssetLocation c && Api.World.GetBlock(c) != null;
        Item Fallback => Code("cuttingFallbackItem") is AssetLocation c ? Api.World.GetItem(c) : null;

        public string HarvestAnimation => (Bush as IHarvestable)?.HarvestAnimation ?? "knifecut";
        public AssetLocation HarvestableSound => Bush?.HarvestableSound ?? new AssetLocation("sounds/player/scrape");
        public bool IsHarvestable(ItemSlot slot, Entity forEntity) => Bush?.IsHarvestable(slot, forEntity) == true && (HasVanilla || Fallback != null);
        public float GetHarvestDuration(ItemSlot slot, Entity forEntity) => Bush?.GetHarvestDuration(slot, forEntity) ?? 1f;

        public void SetHarvested(IPlayer byPlayer, float dropQuantityMultiplier = 1f)
        {
            var bush = Bush;
            if (bush == null) return;
            if (HasVanilla) { bush.SetHarvested(byPlayer, dropQuantityMultiplier); return; }
            var item = Fallback;
            if (item == null) return;
            if (Api.Side == EnumAppSide.Server)
            {
                var stack = new ItemStack(item);
                if (byPlayer?.InventoryManager.TryGiveItemstack(stack) != true) Api.World.SpawnItemEntity(stack, Pos.ToVec3d().Add(0.5, 0.5, 0.5));
            }
            bush.BState.LastCuttingTakenTotalDays = Api.World.Calendar.TotalDays;
            Blockentity.MarkDirty(true);
        }
    }

    /// <summary>Registers it on both sides, in every world.</summary>
    public class WildCuttingSystem : ModSystem
    {
        public override void Start(ICoreAPI api) => api.RegisterBlockEntityBehaviorClass(BEBehaviorWildCutting.Name, typeof(BEBehaviorWildCutting));
    }
}
