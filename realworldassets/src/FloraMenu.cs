using System;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Server;

namespace RealWorldAssets
{
    /// <summary>
    /// The mod's own small cheat menu for an ordinary world (F8, rebindable): build, remove and visit the zoo and the museum. In a
    /// Real World world these buttons are in Real World's own menu (Land.AddMenuButton), so this one is not there: its key is
    /// registered only when the world is not a Real World world. For players in creative mode or with server admin rights; a press
    /// gives the chat command (the server checks it again, as for anything typed).
    /// </summary>
    public class FloraMenuSystem : ModSystem
    {
        public const string HotkeyCode = "floramenu";
        const string ActiveKey = "realworldActive";   // the world config Real World sets on its own worlds

        FloraMenu menu;

        public override bool ShouldLoad(EnumAppSide side) => side == EnumAppSide.Client;

        public override void StartClientSide(ICoreClientAPI api)
        {
            // the world's config comes with the server's identification, before the client's mods start (as Real World's own client reads it)
            if (api.World.Config?.GetBool(ActiveKey, false) == true) return;
            menu = new FloraMenu(api);
            api.Input.RegisterHotKey(HotkeyCode, Lang.Get("realworldassets:menu-hotkey"), GlKeys.F8, HotkeyType.GUIOrOtherControls);
            api.Input.SetHotKeyHandler(HotkeyCode, _ => menu.ToggleMenu());
        }

        public override void Dispose() => menu?.Dispose();
    }

    public class FloraMenu : GuiDialog
    {
        const double Width = 460, ButtonHeight = 26, Gap = 6, RowGap = 10, LineHeight = 18;

        public FloraMenu(ICoreClientAPI capi) : base(capi) { }

        public override string ToggleKeyCombinationCode => null;

        static string L(string key, params object[] args) => Lang.Get("realworldassets:menu-" + key, args);

        public static bool MayCheat(IPlayer p) =>
            p?.WorldData?.CurrentGameMode == EnumGameMode.Creative || p?.HasPrivilege(Privilege.controlserver) == true;

        public bool ToggleMenu()
        {
            if (IsOpened()) { TryClose(); return true; }
            if (!MayCheat(capi.World.Player)) { capi.ShowChatMessage(L("denied")); return true; }
            TryOpen();
            return true;
        }

        long ticker;

        public override void OnGuiOpened()
        {
            Compose();
            base.OnGuiOpened();
            // the game mode or role can change while the menu is open
            ticker = capi.Event.RegisterGameTickListener(_ => { if (!MayCheat(capi.World.Player)) TryClose(); }, 2000);
        }

        public override void OnGuiClosed()
        {
            base.OnGuiClosed();
            capi.Event.UnregisterGameTickListener(ticker);
        }

        void Compose()
        {
            ElementBounds dialogBounds = ElementStdBounds.AutosizedMainDialog.WithAlignment(EnumDialogArea.RightMiddle)
                .WithFixedAlignmentOffset(-GuiStyle.DialogToScreenPadding, 0);
            ElementBounds bgBounds = ElementBounds.Fill.WithFixedPadding(GuiStyle.ElementToDialogPadding);
            bgBounds.BothSizing = ElementSizing.FitToChildren;
            var c = capi.Gui.CreateCompo("floramenu", dialogBounds)
                .AddShadedDialogBG(bgBounds)
                .AddDialogTitleBar(L("title"), () => TryClose())
                .BeginChildElements(bgBounds);
            double y = GuiStyle.TitleBarHeight + 6;
            y = Site(c, y, "zoo");
            y = Site(c, y + RowGap, "museum");
            y = Note(c, L("note", HotkeyText), y + RowGap);
            c.EndChildElements();
            SingleComposer?.Dispose();
            SingleComposer = c.Compose();
        }

        string HotkeyText => capi.Input.GetHotKeyByCode(FloraMenuSystem.HotkeyCode)?.CurrentMapping?.ToString() ?? "F8";

        /// <summary>A site's heading and its buttons: build (press it twice), remove, and take me there.</summary>
        double Site(GuiComposer c, double y, string kind)
        {
            c.AddStaticText(L(kind), CairoFont.WhiteSmallishText(), ElementBounds.Fixed(0, y, Width, 24));
            y += 26;
            double w = (Width - 2 * Gap) / 3;
            (string key, string command)[] buttons = { ("build", $"/rw {kind} build"), ("remove", $"/rw {kind} clear"), ("go", $"/rw {kind} tp " + (kind == "zoo" ? "gate" : "entrance")) };
            for (int i = 0; i < buttons.Length; i++)
            {
                string command = buttons[i].command;
                var b = ElementBounds.Fixed(i * (w + Gap), y, w, ButtonHeight);
                c.AddSmallButton(L(buttons[i].key + "-" + kind), () => { Press(command); return true; }, b);
                c.AddAutoSizeHoverText(L(buttons[i].key + "-" + kind + "-hover"), CairoFont.WhiteDetailText(), 360, b);
            }
            return y + ButtonHeight + Gap;
        }

        void Press(string command)
        {
            if (!MayCheat(capi.World.Player)) { TryClose(); return; }
            capi.SendChatMessage(command);
        }

        double Note(GuiComposer c, string text, double y)
        {
            var font = CairoFont.WhiteDetailText();
            int n = Math.Max(1, capi.Gui.Text.GetQuantityTextLines(font, text, GuiElement.scaled(Width)));
            c.AddStaticText(text, font, ElementBounds.Fixed(0, y, Width, LineHeight * n + 2));
            return y + LineHeight * n + Gap;
        }
    }
}
