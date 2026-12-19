using System;
using System.Linq;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.Server;
using Vintagestory.API.Util;

namespace RealWorldAssets.Zoo
{
    /// <summary>The zoo's or the museum's paper map (item guidemap-zoo, guidemap-museum): right click opens it, sneak and right
    /// click lays it on the ground.</summary>
    public class ItemGuideMap : Item
    {
        WorldInteraction[] help;

        public SiteKind Kind => Variant["site"] == "museum" ? SiteKind.Museum : SiteKind.Zoo;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            help = new[] { new WorldInteraction { MouseButton = EnumMouseButton.Right, ActionLangCode = "heldhelp-read" } };
        }

        public override void OnHeldInteractStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handling)
        {
            if (byEntity.Controls.ShiftKey) { base.OnHeldInteractStart(slot, byEntity, blockSel, entitySel, firstEvent, ref handling); return; }
            handling = EnumHandHandling.PreventDefaultAction;
            if (firstEvent && api is ICoreClientAPI capi && byEntity == capi.World.Player.Entity) capi.ModLoader.GetModSystem<GuideSystem>().Open(Kind);
        }

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot) => help.Append(base.GetHeldInteractionHelp(inSlot));
    }

    public static partial class GuideItems
    {
        static AssetLocation CodeOf(SiteKind kind) => new("realworldassets", "guidemap-" + (kind == SiteKind.Museum ? "museum" : "zoo"));

        static void GiveImpl(ICoreServerAPI api, IServerPlayer plr, SiteKind kind)
        {
            if (plr?.Entity == null || plr.ConnectionState != EnumClientState.Playing || Carries(plr, kind)) return;
            New(api, plr, kind);
        }

        /// <summary>A new copy of a site's map for the player who asks for one (/rw zoo map, /rw museum map).</summary>
        public static TextCommandResult Copy(ICoreServerAPI api, IServerPlayer plr, SiteKind kind)
        {
            string lang = plr.LanguageCode, site = kind == SiteKind.Museum ? "museum" : "zoo";
            if (GuideSystem.Source(kind) == null) return TextCommandResult.Error(Lang.GetL(lang, "realworldassets:guide-none-" + site));
            return New(api, plr, kind) ? TextCommandResult.Success(Lang.GetL(lang, "realworldassets:guide-given-" + site)) : TextCommandResult.Error("The guide map item is missing.");
        }

        static bool Carries(IServerPlayer plr, SiteKind kind) =>
            plr.InventoryManager.Inventories.Values.Where(i => i.ClassName != GlobalConstants.creativeInvClassName && i.ClassName != GlobalConstants.groundInvClassName)
                .Any(i => i.Any(s => s?.Itemstack?.Collectible?.Code is { } c && c.Equals(CodeOf(kind))));

        /// <summary>A map into the player's empty hand, else the bags, else at their feet.</summary>
        static bool New(ICoreServerAPI api, IServerPlayer plr, SiteKind kind)
        {
            if (api.World.GetItem(CodeOf(kind)) is not { } item) return false;
            var stack = new ItemStack(item);
            var hand = plr.InventoryManager.ActiveHotbarSlot;
            if (hand is { Empty: true }) { hand.Itemstack = stack; hand.MarkDirty(); plr.InventoryManager.NotifySlot(plr, hand); }
            else if (!plr.InventoryManager.TryGiveItemstack(stack, true)) api.World.SpawnItemEntity(stack, plr.Entity.Pos.XYZ.Add(0, 0.5, 0));
            return true;
        }
    }
}
