using System;
using System.Collections.Generic;
using ProtoBuf;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>A player opened a paper map: which, and the stamp of the one this client has (0 none).</summary>
    [ProtoContract]
    public sealed class GuideRequest
    {
        [ProtoMember(1)] public bool Museum;
        [ProtoMember(2)] public long Have;
    }

    /// <summary>The answer: the site's map; or nothing, where the client has the latest or the world has no such site.</summary>
    [ProtoContract]
    public sealed class GuideReply
    {
        [ProtoMember(1)] public bool Museum;
        [ProtoMember(2)] public bool None;
        [ProtoMember(3)] public GuideMap Map;
    }

    /// <summary>The paper map's item class and network channel, on both sides, and the open map on the client. The server's map is
    /// asked for each time a player opens the item; it is sent only when it changed.</summary>
    public class GuideSystem : ModSystem
    {
        const string Channel = "realworldassets.guide";
        ICoreClientAPI capi;
        IClientNetworkChannel toServer;
        readonly Dictionary<SiteKind, GuideDialog> dialogs = new();

        /// <summary>Where the server's maps come from: the builders' records.</summary>
        internal static System.Func<SiteKind, GuideMap> Source = kind => ZooBuilder.Of(kind)?.Guide;

        public override void Start(ICoreAPI api)
        {
            api.RegisterItemClass("RealWorldGuideMap", typeof(ItemGuideMap));
            api.Network.RegisterChannel(Channel).RegisterMessageType<GuideRequest>().RegisterMessageType<GuideReply>();
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            var channel = api.Network.GetChannel(Channel);
            channel.SetMessageHandler<GuideRequest>((plr, ask) =>
            {
                var map = Source(ask.Museum ? SiteKind.Museum : SiteKind.Zoo);
                channel.SendPacket(new GuideReply { Museum = ask.Museum, None = map?.Packed == null, Map = map?.Packed == null || map.Stamp == ask.Have ? null : map }, plr);
            });
        }

        public override void StartClientSide(ICoreClientAPI api)
        {
            capi = api;
            toServer = api.Network.GetChannel(Channel).SetMessageHandler<GuideReply>(Answer);
            GuideDrawing.ScaleText = n => Lang.Get("realworldassets:guide-scale", n);
            GuideDrawing.North = Lang.Get("realworldassets:guide-north");
        }

        public override void Dispose()
        {
            foreach (var d in dialogs.Values) d.Dispose();
            dialogs.Clear();
        }

        /// <summary>The player opens (or, when it is open, closes) a site's map.</summary>
        public void Open(SiteKind kind)
        {
            if (dialogs.TryGetValue(kind, out var d) && d.IsOpened()) { d.TryClose(); return; }
            if (!toServer.Connected) { None(kind); return; }
            toServer.SendPacket(new GuideRequest { Museum = kind == SiteKind.Museum, Have = d?.Map.Stamp ?? 0 });
        }

        void None(SiteKind kind) => capi.TriggerIngameError(this, "noguide", Lang.Get("realworldassets:guide-none-" + (kind == SiteKind.Museum ? "museum" : "zoo")));

        void Answer(GuideReply r)
        {
            var kind = r.Museum ? SiteKind.Museum : SiteKind.Zoo;
            dialogs.TryGetValue(kind, out var d);
            if (r.None || (r.Map == null && d == null)) { None(kind); return; }
            if (r.Map != null)
            {
                if (d != null) { d.TryClose(); d.Dispose(); }
                dialogs[kind] = d = new GuideDialog(capi, r.Map);
            }
            foreach (var other in dialogs.Values) if (other != d && other.IsOpened()) other.TryClose();
            d.TryOpen();
        }
    }
}
