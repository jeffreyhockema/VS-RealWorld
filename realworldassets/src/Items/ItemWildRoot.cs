using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Util;

namespace RealWorldAssets
{
    /// <summary>Registers <see cref="ItemWildRoot"/> on both sides (the item class must exist wherever the item does).</summary>
    public class WildRootSystem : ModSystem
    {
        public override void Start(ICoreAPI api)
        {
            api.RegisterItemClass("RealWorldWildRoot", typeof(ItemWildRoot));
        }
    }

    /// <summary>
    /// A wild root (camas bulb, wapato tuber) that can be planted again, as vanilla's cattail, tule and papyrus roots can
    /// (<c>ItemCattailRoot</c>: sneak and right-click the ground and the root becomes its plant). Vanilla's class names its
    /// plant blocks in code; this one reads them from the item's <c>plantBlock</c> attribute (a block code, in our domain unless
    /// it names another), so the same class serves both roots. The plant is the full wild plant (<c>flower-camas</c>), which
    /// gives roots again when picked, so a patch is farmed by planting roots from the last one, as vanilla's cattails are.
    /// </summary>
    public class ItemWildRoot : Item
    {
        public override void OnHeldInteractStart(ItemSlot itemslot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handHandling)
        {
            string plant = Attributes?["plantBlock"]?.AsString();
            if (blockSel == null || byEntity?.World == null || !byEntity.Controls.ShiftKey || plant == null)
            {
                base.OnHeldInteractStart(itemslot, byEntity, blockSel, entitySel, firstEvent, ref handHandling);
                return;
            }
            Block block = byEntity.World.GetBlock(new AssetLocation(plant.Contains(":") ? plant : Code.Domain + ":" + plant));
            if (block == null)
            {
                base.OnHeldInteractStart(itemslot, byEntity, blockSel, entitySel, firstEvent, ref handHandling);
                return;
            }
            IPlayer player = (byEntity as EntityPlayer) != null ? byEntity.World.PlayerByUid(((EntityPlayer)byEntity).PlayerUID) : null;
            blockSel = blockSel.Clone();
            blockSel.Position.Add(blockSel.Face, 1);
            string failure = "";
            if (block.TryPlaceBlock(byEntity.World, player, itemslot.Itemstack, blockSel, ref failure))
            {
                byEntity.World.PlaySoundAt(block.Sounds.GetBreakSound(player), blockSel.Position, 0.0, player, 1f);
                itemslot.TakeOut(1);
                itemslot.MarkDirty();
                handHandling = EnumHandHandling.PreventDefault;
            }
            else base.OnHeldInteractStart(itemslot, byEntity, blockSel, entitySel, firstEvent, ref handHandling);
        }

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot)
        {
            if (Attributes?["plantBlock"]?.AsString() == null) return base.GetHeldInteractionHelp(inSlot);
            return new[] { new WorldInteraction { HotKeyCode = "shift", ActionLangCode = "heldhelp-plant", MouseButton = EnumMouseButton.Right } }
                .Append(base.GetHeldInteractionHelp(inSlot));
        }
    }
}
