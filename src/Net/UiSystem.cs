using System;
using System.Collections.Generic;
using System.Linq;
using RealWorld.Data;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Server;

namespace RealWorld.Net
{
    /// <summary>
    /// The coordinate box (top left: latitude, longitude, real elevation, the nearest named place and the vegetation class)
    /// and the cheat menu (F8 or /rw menu: teleport, time, weather, player, world info, trees, and the add-on mods'
    /// buttons on an Extras tab). This file is the shared
    /// part and the server's: it tells each joining player how the world maps to latitude and longitude, answers the box's
    /// status requests, and carries out the menu's buttons after checking the player may (creative mode or server admin).
    /// The client's part is src/Client/UiClient.cs.
    /// </summary>
    public partial class RealWorldUi : ModSystem
    {
        public const string Channel = "realworld-ui";

        // after RealWorldSystem (0.7), whose /rw command gets the menu and hud subcommands
        public override double ExecuteOrder() => 0.75;

        Places places;

        public override void Start(ICoreAPI api)
        {
            api.Network.RegisterChannel(Channel)
                .RegisterMessageType<UiWorldInfo>()
                .RegisterMessageType<UiStatusRequest>()
                .RegisterMessageType<UiStatus>()
                .RegisterMessageType<UiAction>()
                .RegisterMessageType<UiReply>();
        }

        /// <summary>Who may use the cheat menu: players in creative mode, and server admins (controlserver).</summary>
        public static bool MayCheat(IPlayer p) =>
            p?.WorldData?.CurrentGameMode == EnumGameMode.Creative || p?.HasPrivilege(Privilege.controlserver) == true;

        static string L(string key, params object[] args) => Lang.Get("realworld:ui-" + key, args);

        /// <summary>A server-side menu text in the language of the player it is for (the server's own locale may be another one).</summary>
        static string L(IServerPlayer plr, string key, params object[] args) => Lang.GetL(plr?.LanguageCode ?? Lang.CurrentLocale, "realworld:ui-" + key, args);

        // ------------------------------------------------------------------ add-on buttons

        /// <summary>A button an add-on mod puts on the cheat menu's Extras tab. The texts are lang keys with their domain
        /// (the client shows them in its own language); a press runs <see cref="Command"/> as the player who pressed it, so
        /// the command makes its own privilege check.</summary>
        public sealed class MenuButton
        {
            public string Id, Section, Label, Hover, Command;
        }

        readonly List<MenuButton> menuButtons = new();

        /// <summary>Adds a button to the cheat menu's Extras tab (shown when any add-on has one), under a heading
        /// (<paramref name="sectionKey"/>; buttons with the same heading go together). Call it on the server before players
        /// join (from StartServerSide). <paramref name="command"/> is the chat command a press runs, as that player; the
        /// client sends only the button's id. The Real World Asset Pack's zoo is one.</summary>
        public void AddMenuButton(string id, string sectionKey, string labelKey, string hoverKey, string command)
        {
            if (string.IsNullOrEmpty(id) || string.IsNullOrEmpty(command)) return;
            menuButtons.RemoveAll(b => b.Id == id);
            menuButtons.Add(new MenuButton { Id = id, Section = sectionKey, Label = labelKey, Hover = hoverKey, Command = command });
        }

        // ------------------------------------------------------------------ server

        ICoreServerAPI sapi;
        RealWorldSystem rw;
        IServerNetworkChannel serverChannel;
        bool[] placeAvailable;
        double[] placeX, placeZ;
        readonly Dictionary<string, long> lastStatusMs = new Dictionary<string, long>();

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            rw = api.ModLoader.GetModSystem<RealWorldSystem>();
            serverChannel = api.Network.GetChannel(Channel);
            if (rw == null || !rw.Active) return;
            places = Places.Load(api);
            serverChannel
                .SetMessageHandler<UiStatusRequest>(OnStatusRequest)
                .SetMessageHandler<UiAction>(OnAction);
            api.Event.PlayerJoin += OnPlayerJoin;
            api.Event.PlayerDisconnect += p => { lastStatusMs.Remove(p.PlayerUID); lock (lastInfo) lastInfo.Remove(p.PlayerUID); lock (actionTokens) actionTokens.Remove(p.PlayerUID); };
            RegisterCommands(api);
        }

        void RegisterCommands(ICoreServerAPI api)
        {
            var rwCmd = api.ChatCommands.Get("rw");
            if (rwCmd == null) { Mod.Logger.Warning("Real World: /rw is not registered; no /rw menu or /rw hud."); return; }
            rwCmd.BeginSubCommand("menu")
                    .WithDescription("Open the Real World cheat menu (creative mode or server admins)")
                    .RequiresPrivilege(Privilege.chat)
                    .RequiresPlayer()
                    .HandleWith(args =>
                    {
                        var plr = (IServerPlayer)args.Caller.Player;
                        if (!MayCheat(plr)) return TextCommandResult.Error(L(plr, "menu-denied"));
                        serverChannel.SendPacket(new UiReply { Kind = "openmenu" }, plr);
                        return TextCommandResult.Success();
                    })
                .EndSubCommand()
                .BeginSubCommand("hud")
                    .WithDescription("Show or hide the coordinate box (also .rwhud)")
                    .RequiresPrivilege(Privilege.chat)
                    .RequiresPlayer()
                    .HandleWith(args =>
                    {
                        serverChannel.SendPacket(new UiReply { Kind = "togglehud" }, (IServerPlayer)args.Caller.Player);
                        return TextCommandResult.Success();
                    })
                .EndSubCommand();
        }

        void OnPlayerJoin(IServerPlayer plr)
        {
            EnsurePlaces();
            var p = rw.Params;
            var roster = RealWorld.ClimateRules.TreeRoster.All.Values
                .Where(s => s.Sizes.Count > 0 && RealWorld.ClimateRules.TreeRoster.Available(s.Id))
                .OrderBy(s => s.Id).ToArray();
            serverChannel.SendPacket(new UiWorldInfo
            {
                CenterLat = p.CenterLat,
                CenterLon = p.CenterLon,
                RadiusKm = p.RadiusKm,
                MapSizeX = p.MapSizeX,
                MapSizeZ = p.MapSizeZ,
                SeaLevel = p.SeaLevel,
                PlaceAvailable = placeAvailable,
                PlacesHash = places.Hash,
                Species = roster.Select(s => s.Id).ToArray(),
                SpeciesSizes = roster.Select(s => string.Join(",", s.Sizes.Keys)).ToArray(),
                SpeciesDomains = roster.Select(s => s.Domain).ToArray(),
                Roads = rw.Model.Roads != null,
                Ruins = rw.Buildings != null,
                ButtonIds = menuButtons.Select(b => b.Id).ToArray(),
                ButtonSections = menuButtons.Select(b => b.Section ?? "").ToArray(),
                ButtonLabels = menuButtons.Select(b => b.Label ?? b.Id).ToArray(),
                ButtonHovers = menuButtons.Select(b => b.Hover ?? "").ToArray(),
            }, plr);
        }

        /// <summary>Where each named place is in this world, and whether it is in the baked area (inside the radius, with data).</summary>
        void EnsurePlaces()
        {
            if (placeAvailable != null) return;
            int n = places.All.Count;
            placeAvailable = new bool[n];
            placeX = new double[n];
            placeZ = new double[n];
            for (int i = 0; i < n; i++)
            {
                var pl = places.All[i];
                rw.Model.ToBlock(pl.Lat, pl.Lon, out placeX[i], out placeZ[i]);
                rw.Model.ElevationAt(placeX[i], placeZ[i], out bool inData);
                placeAvailable[i] = inData;
            }
            Mod.Logger.Notification("Real World: {0} of {1} named places are in this world.", placeAvailable.Count(b => b), n);
        }

        void OnStatusRequest(IServerPlayer plr, UiStatusRequest req)
        {
            // about once a second per player is all the box asks for; anything faster is dropped
            long now = sapi.World.ElapsedMilliseconds;
            if (lastStatusMs.TryGetValue(plr.PlayerUID, out long last) && now - last < 400) return;
            lastStatusMs[plr.PlayerUID] = now;
            var pos = plr.Entity?.Pos;
            if (pos == null) return;
            EnsurePlaces();
            double x = pos.X, z = pos.Z;
            var st = new UiStatus { Seq = req.Seq, ElevationM = rw.Model.ElevationAt(x, z, out bool inData) };
            st.InData = inData;
            st.CanGrow = plr.HasPrivilege(Privilege.controlserver);
            int best = -1;
            double bestD = double.MaxValue;
            for (int i = 0; i < placeX.Length; i++)
            {
                if (!placeAvailable[i]) continue;
                double dx = placeX[i] - x, dz = placeZ[i] - z, d = dx * dx + dz * dz;
                if (d < bestD) { bestD = d; best = i; }
            }
            if (best >= 0)
            {
                st.Place = places.All[best].Name;
                st.PlaceKm = Math.Sqrt(bestD) / 1000;
                // the direction from the place to the player: "3 km SW of Corvallis"
                st.PlaceDirection = Places.Compass(x - placeX[best], z - placeZ[best]);
            }
            if (rw.Vegetation != null)
            {
                int id = rw.Vegetation.ClassAt(x, z);
                if (id != 0) st.Vegetation = Short(VegName(id));
            }
            serverChannel.SendPacket(st, plr);
        }

        RealWorld.Worldgen.VegetationClasses vegClasses;
        bool vegClassesTried;

        /// <summary>
        /// A vegetation class's readable name ("Young coast forest (red alder, Sitka spruce, hemlock)") from
        /// config/vegetation-classes.json; the baked files only carry its key, which is tidied up if the table lacks it.
        /// </summary>
        string VegName(int id)
        {
            if (!vegClassesTried) { vegClassesTried = true; vegClasses = RealWorld.Worldgen.VegetationClasses.Load(sapi, s => Mod.Logger.Warning(s)); }
            string name = vegClasses?[id]?.Name;
            if (!string.IsNullOrEmpty(name)) return name;
            string key = rw.Vegetation.NameOf(id).Replace('_', ' ');
            return key.Length == 0 ? key : char.ToUpperInvariant(key[0]) + key.Substring(1);
        }

        /// <summary>A vegetation class name for the box: the long names lose their bracketed species list.</summary>
        static string Short(string name)
        {
            if (name == null) return null;
            int k = name.IndexOf(" (", StringComparison.Ordinal);
            return name.Length > 44 && k > 0 ? name.Substring(0, k) : name;
        }
    }
}
