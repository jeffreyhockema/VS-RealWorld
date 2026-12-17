using System;
using RealWorld.Client;
using RealWorld.Data;
using RealWorld.Geo;
using Vintagestory.API.Client;
using Vintagestory.API.Common;

namespace RealWorld.Net
{
    /// <summary>
    /// The client's part of the coordinate box and the cheat menu (src/Net/UiSystem.cs has the rest). The box opens when
    /// the server says this is a Real World world, unless the player turned it off (.rwhud, /rw hud or the menu; kept in
    /// the client settings). The menu opens with its hotkey (F8 by default, rebindable in the controls) or /rw menu.
    /// </summary>
    public partial class RealWorldUi
    {
        public const string HotkeyCode = "realworldmenu";
        /// <summary>The client setting that remembers whether the coordinate box is shown.</summary>
        public const string HudSetting = "realworldCoordHud";

        ICoreClientAPI capi;
        IClientNetworkChannel clientChannel;
        HudRealWorldCoords hud;
        CheatMenu menu;
        NightVision nightVision;
        int statusSeq;

        /// <summary>This world's mapping and lists, as the server sent them on join (null: not a Real World world).</summary>
        public UiWorldInfo Info { get; private set; }
        /// <summary>The server's last answer about where the player stands.</summary>
        public UiStatus Status { get; private set; }
        /// <summary>The World info tab's text, as the server last sent it.</summary>
        public string InfoText { get; private set; }
        public TransverseMercator Projection { get; private set; }
        public bool NightVisionOn { get; set; }
        public Places ClientPlaces => places ??= Places.Load(capi);

        public override void StartClientSide(ICoreClientAPI api)
        {
            capi = api;
            // Real World's lapse rate (and the rest of the climate patches) from the start: the world config comes with the
            // server's identification, before client mods start, so map regions and chunks that arrive before
            // LevelFinalize (where RealWorldSystem sets it again, and clears it for other worlds) are not read with
            // vanilla's lapse. Only ever switched on here, so a single-player server's own setting is never undone.
            if (api.World.Config?.GetBool(WorldParams.ActiveKey, false) == true) RealWorld.ClimateRules.ClimatePatches.Active = true;
            clientChannel = api.Network.GetChannel(Channel)
                .SetMessageHandler<UiWorldInfo>(OnWorldInfo)
                .SetMessageHandler<UiStatus>(s => Status = s)
                .SetMessageHandler<UiReply>(OnReply);
            // (the F8 hotkey is registered when the server says this is a Real World world: OnWorldInfo)
            api.ChatCommands.Create("rwhud")
                .WithDescription("Show or hide the Real World coordinate box")
                .HandleWith(_ =>
                {
                    ToggleHud();
                    return TextCommandResult.Success();
                });
            nightVision = new NightVision(this, api);
            api.Event.RegisterRenderer(nightVision, EnumRenderStage.Before, "realworld-nightvision");
            api.Event.RegisterGameTickListener(_ => RequestStatus(), 1000);
        }

        bool hotkeyRegistered;

        void OnWorldInfo(UiWorldInfo info)
        {
            Info = info;
            // only in a Real World world, so a vanilla world has no extra key in its controls and nothing takes F8 from another mod
            if (!hotkeyRegistered)
            {
                hotkeyRegistered = true;
                capi.Input.RegisterHotKey(HotkeyCode, L("hotkey-menu"), GlKeys.F8, HotkeyType.GUIOrOtherControls);
                capi.Input.SetHotKeyHandler(HotkeyCode, _ => ToggleMenu());
            }
            Projection = new TransverseMercator(info.CenterLat, info.CenterLon);
            if (capi.Settings.Bool.Get(HudSetting, true)) ShowHud(true);
        }

        void OnReply(UiReply r)
        {
            switch (r.Kind)
            {
                case "openmenu":
                    if (menu?.IsOpened() != true) ToggleMenu();
                    break;
                case "togglehud":
                    ToggleHud();
                    break;
                case "info":
                    InfoText = r.Text;
                    menu?.OnInfo();
                    break;
                case "denied":
                    menu?.TryClose();
                    break;
            }
        }

        /// <summary>Block x, z to latitude and longitude, as the server's terrain model does (TerrainModel.ToGeo).</summary>
        public bool ToGeo(double x, double z, out double lat, out double lon)
        {
            lat = lon = double.NaN;
            if (Info == null || Projection == null) return false;
            Projection.Inverse(x - Info.MapSizeX / 2.0, Info.MapSizeZ / 2.0 - z, out lat, out lon);
            return true;
        }

        public void RequestStatus()
        {
            if (Info == null || hud?.IsOpened() != true) return;
            clientChannel.SendPacket(new UiStatusRequest { Seq = ++statusSeq });
        }

        public void Send(UiAction a)
        {
            if (Info == null) return;
            clientChannel.SendPacket(a);
        }

        public bool HudShown => hud?.IsOpened() == true;

        /// <summary>A server that turns vanilla's coordinate HUD off (allowCoordinateHud) gets no coordinate box either, except
        /// for players who may cheat.</summary>
        bool CoordinatesAllowed => capi.World.Config?.GetBool("allowCoordinateHud", true) != false || MayCheat(capi.World.Player);

        public void ToggleHud()
        {
            if (Info == null) { capi.ShowChatMessage(L("not-realworld")); return; }
            if (!CoordinatesAllowed) { capi.ShowChatMessage(L("hud-disallowed")); return; }
            bool show = !HudShown;
            capi.Settings.Bool[HudSetting] = show;
            ShowHud(show);
            capi.ShowChatMessage(L(show ? "hud-on" : "hud-off"));
        }

        void ShowHud(bool show)
        {
            if (show && CoordinatesAllowed)
            {
                hud ??= new HudRealWorldCoords(capi, this);
                if (!hud.IsOpened()) hud.TryOpen();
                RequestStatus();
            }
            else hud?.TryClose();
        }

        bool ToggleMenu()
        {
            if (menu?.IsOpened() == true) { menu.TryClose(); return true; }
            if (Info == null) { capi.ShowChatMessage(L("not-realworld")); return true; }
            if (!MayCheat(capi.World.Player)) { capi.ShowChatMessage(L("menu-denied")); return true; }
            menu ??= new CheatMenu(capi, this);
            menu.TryOpen();
            return true;
        }

        /// <summary>The key the menu opens with now, for the menu's footer ("F8").</summary>
        public string HotkeyText => capi.Input.GetHotKeyByCode(HotkeyCode)?.CurrentMapping?.ToString() ?? "F8";

        public override void Dispose()
        {
            hud?.Dispose();
            menu?.Dispose();
            if (capi != null && nightVision != null) capi.Event.UnregisterRenderer(nightVision, EnumRenderStage.Before);
        }

        /// <summary>
        /// Night vision from the menu: vanilla's night-vision shader strength, set every frame after vanilla's own night
        /// vision system has set it from the worn device (it runs at the same stage, earlier). Only for players who may cheat.
        /// </summary>
        sealed class NightVision : IRenderer
        {
            readonly RealWorldUi ui;
            readonly ICoreClientAPI capi;
            public NightVision(RealWorldUi ui, ICoreClientAPI capi) { this.ui = ui; this.capi = capi; }
            public double RenderOrder => 0.5;
            public int RenderRange => 1;
            public void OnRenderFrame(float deltaTime, EnumRenderStage stage)
            {
                if (ui.NightVisionOn && MayCheat(capi.World.Player)) capi.Render.ShaderUniforms.NightVisionStrength = 0.8f;
            }
            public void Dispose() { }
        }
    }
}
