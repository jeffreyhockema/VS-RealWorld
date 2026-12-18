using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using RealWorld.ClimateRules;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.Server;

namespace RealWorld.Net
{
    /// <summary>
    /// The cheat menu's buttons, on the server. Each press is checked again here (creative mode or server admin), its
    /// arguments are checked against what the menu offers, and then it mostly runs the command a player would type
    /// (/rw tp, /time, /weather, /gm, /rwtree grow) as that player, with only that player's own privileges, so the menu
    /// does what the commands do and each command makes its usual privilege check (a creative player without tp,
    /// gamemode or controlserver gets the command's own "no privilege" reply). The only things done here directly are
    /// per-player: back to spawn, fly, heal and feed, the info tab and giving saplings, logs and planks. The commands
    /// are built here from checked values; nothing the client sends is run as a command (an add-on's button on the Extras
    /// tab runs the command the add-on registered for it, found by the button's id).
    /// </summary>
    public partial class RealWorldUi
    {
        static readonly string[] Months = { "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec" };
        static readonly Dictionary<string, string> TimePresets = new()
        {
            ["dawn"] = "sunrise", ["morning"] = "8:00", ["noon"] = "12:00", ["afternoon"] = "15:00", ["dusk"] = "sunset", ["night"] = "23:00",
        };
        static readonly Dictionary<string, string[]> WeatherPresets = new()
        {
            ["clear"] = new[] { "/weather setprecip -1", "/weather seti clearsky" },
            ["cloudy"] = new[] { "/weather setprecip 0", "/weather seti overcast" },
            ["rain"] = new[] { "/weather seti overcast", "/weather setprecip 0.7" },
            ["fog"] = new[] { "/weather setprecip 0", "/weather seti stronghaze" },
            ["auto"] = new[] { "/weather setprecipa", "/weather acp on" },
        };
        static readonly string[] SurfaceNames = { "asphalt", "concrete", "paving", "gravel", "dirt", "grass", "ballast" };
        static readonly string[] BuildingNames = { "house", "apartments", "commercial", "industrial", "farm building", "public building", "building" };

        void OnAction(IServerPlayer plr, UiAction a)
        {
            if (a?.Action == null) return;
            if (!MayCheat(plr))
            {
                Tell(plr, L(plr, "menu-denied"), true);
                serverChannel.SendPacket(new UiReply { Kind = "denied", Text = L(plr, "menu-denied") }, plr);
                return;
            }
            if (!TakeToken(plr.PlayerUID, sapi.World.ElapsedMilliseconds)) return;
            if (a.Action == "info")
            {
                // the open World info tab asks every few seconds, and each answer searches roads and ruins: at most one a second a player
                long now = sapi.World.ElapsedMilliseconds;
                lock (lastInfo)
                {
                    if (lastInfo.TryGetValue(plr.PlayerUID, out long last) && now - last < 1000) return;
                    lastInfo[plr.PlayerUID] = now;
                }
            }
            // (the client's strings, cut short and without control characters, so a packet cannot forge or flood log lines)
            else if (a.Action is "heal" or "fly" or "give" or "random" or "spawn") Mod.Logger.VerboseDebug("Real World menu: {0} {1} {2} {3} {4:0.#####} {5:0.#####}", plr.PlayerName, ForLog(a.Action), ForLog(a.Arg), ForLog(a.Arg2), a.A, a.B);
            else Mod.Logger.Notification("Real World menu: {0} {1} {2} {3} {4:0.#####} {5:0.#####}", plr.PlayerName, ForLog(a.Action), ForLog(a.Arg), ForLog(a.Arg2), a.A, a.B);
            try { Run(plr, a); }
            catch (Exception e)
            {
                Mod.Logger.Error("Real World menu: {0} failed: {1}", a.Action, e);
                Tell(plr, L(plr, "menu-failed", a.Action), true);
            }
        }

        readonly Dictionary<string, long> lastInfo = new();

        /// <summary>Every menu action costs a token: a few at once, then about ten a second per player. A modified client cannot flood
        /// the main thread or the log; what is over the limit is dropped without a word.</summary>
        const double ActionsPerSecond = 10, ActionBurst = 5;
        readonly Dictionary<string, (double Tokens, long At)> actionTokens = new();

        internal static bool TakeToken(Dictionary<string, (double Tokens, long At)> buckets, string uid, long nowMs)
        {
            lock (buckets)
            {
                double tokens = ActionBurst;
                if (buckets.TryGetValue(uid, out var b)) tokens = Math.Min(ActionBurst, b.Tokens + Math.Max(0, nowMs - b.At) * ActionsPerSecond / 1000);
                bool ok = tokens >= 1;
                buckets[uid] = (ok ? tokens - 1 : tokens, nowMs);
                return ok;
            }
        }

        bool TakeToken(string uid, long nowMs) => TakeToken(actionTokens, uid, nowMs);

        static string ForLog(string s)
        {
            if (s == null) return null;
            if (s.Length > 40) s = s.Substring(0, 40) + "...";
            var sb = new System.Text.StringBuilder(s.Length);
            foreach (char c in s) sb.Append(char.IsControl(c) ? '?' : c);
            return sb.ToString();
        }

        void Run(IServerPlayer plr, UiAction a)
        {
            switch (a.Action)
            {
                case "tp":
                    if (!LatLonOk(a.A, a.B)) { Tell(plr, L(plr, "tp-bad"), true); return; }
                    Exec(plr, Inv($"/rw tp {a.A:0.######} {a.B:0.######}"));
                    return;
                case "tpname":
                    TeleportByName(plr, a.Arg);
                    return;
                case "spawn":
                {
                    if (!Allowed(plr, Privilege.tp)) return;
                    var sp = plr.GetSpawnPosition(false);
                    // onto the ground the world really has at the spawn (its column loaded first), not the height it was stored with
                    ClearArrival.TeleportToGround(sapi, plr, sp.X, sp.Z, () => (int)sp.Y, null);
                    Tell(plr, L(plr, "tp-spawn"));
                    return;
                }
                case "random":
                    TeleportRandom(plr);
                    return;
                case "time":
                    if (a.Arg != null && TimePresets.TryGetValue(a.Arg, out string t)) Exec(plr, "/time set " + t);
                    return;
                case "timestop":
                    Exec(plr, "/time stop");
                    return;
                case "timeresume":
                    Exec(plr, "/time resume");
                    return;
                case "month":
                {
                    // /time setmonth only goes forward (vanilla has no way back): an earlier month is most of a year
                    // ahead, and so is the month it already is (it counts from the current day, so May on 3 May is 12
                    // months less 2 days). Everything that grows by elapsed time then catches up at once, so the month it
                    // already is does nothing here.
                    int m = Array.IndexOf(Months, a.Arg);
                    if (m < 0) return;
                    var cal = sapi.World.Calendar;
                    if ((int)(cal.YearRel * Months.Length) == m) { Tell(plr, L(plr, "month-already", L(plr, "month-" + a.Arg))); return; }
                    Exec(plr, "/time setmonth " + a.Arg);
                    return;
                }
                case "weather":
                    if (a.Arg != null && WeatherPresets.TryGetValue(a.Arg, out var cmds)) ExecChain(plr, cmds, 0);
                    return;
                case "gamemode":
                    if (a.Arg is "creative" or "survival" or "spectator") Exec(plr, "/gm " + a.Arg);
                    return;
                case "fly":
                    if (!Allowed(plr, Privilege.freemove)) return;
                    plr.WorldData.FreeMove = !plr.WorldData.FreeMove;
                    plr.BroadcastPlayerData(false);
                    Tell(plr, L(plr, plr.WorldData.FreeMove ? "fly-on" : "fly-off"));
                    return;
                case "heal":
                    Heal(plr);
                    return;
                case "info":
                    SendInfo(plr);
                    return;
                case "column":
                {
                    rw.Model.ToGeo(plr.Entity.Pos.X, plr.Entity.Pos.Z, out double lat, out double lon);
                    Exec(plr, Inv($"/rw column {lat:0.0000000} {lon:0.0000000}"));
                    return;
                }
                case "grow":
                    if (!TreeRoster.All.TryGetValue(a.Arg ?? "", out var sp1) || !sp1.Sizes.ContainsKey(a.Arg2 ?? "")) { Tell(plr, L(plr, "tree-unknown"), true); return; }
                    Exec(plr, $"/rwtree grow {sp1.Id} {a.Arg2}");
                    return;
                case "give":
                    if (!Allowed(plr, Privilege.give)) return;
                    if (!TreeRoster.All.ContainsKey(a.Arg ?? "")) { Tell(plr, L(plr, "tree-unknown"), true); return; }
                    Give(plr, a.Arg, a.Arg2);
                    return;
                case "addon":
                    // an add-on's button (AddMenuButton): the command it registered, never text from the client
                    var btn = menuButtons.FirstOrDefault(b => b.Id == a.Arg);
                    if (btn == null) { Tell(plr, L(plr, "menu-unknown", a.Arg), true); return; }
                    Exec(plr, btn.Command);
                    return;
                default:
                    Tell(plr, L(plr, "menu-unknown", a.Action), true);
                    return;
            }
        }

        /// <summary>The menu's own spawn, fly and give do what vanilla's tp, freemove and give commands do, so they ask for the same privilege.</summary>
        bool Allowed(IServerPlayer plr, string privilege)
        {
            if (plr.HasPrivilege(privilege)) return true;
            Tell(plr, L(plr, "menu-no-privilege", privilege), true);
            return false;
        }

        static bool LatLonOk(double lat, double lon) => !double.IsNaN(lat) && !double.IsNaN(lon) && Math.Abs(lat) <= 90 && Math.Abs(lon) <= 180;

        static string Inv(FormattableString s) => s.ToString(CultureInfo.InvariantCulture);

        void Tell(IServerPlayer plr, string msg, bool error = false) =>
            plr.SendMessage(GlobalConstants.GeneralChatGroup, msg, error ? EnumChatType.CommandError : EnumChatType.CommandSuccess);

        /// <summary>
        /// Runs a command as the player, with the player's own privileges only (no extra CallerPrivileges, so
        /// Caller.HasPrivilege asks the player's role), and says its reply in the player's chat. Passing the menu's check
        /// (creative or admin) grants nothing: /time, /weather, /gm, /rw tp and /rwtree grow each check their privilege as
        /// if typed. The command line is always one this file built.
        /// </summary>
        void Exec(IServerPlayer plr, string command, Action<TextCommandResult> then = null)
        {
            var args = new TextCommandCallingArgs
            {
                Caller = new Caller { Player = plr, CallerPrivileges = null, FromChatGroupId = GlobalConstants.GeneralChatGroup },
            };
            sapi.ChatCommands.ExecuteUnparsed(command, args, r =>
            {
                if (then != null) { then(r); return; }
                if (!string.IsNullOrEmpty(r?.StatusMessage)) Tell(plr, r.StatusMessage, r.Status == EnumCommandStatus.Error);
            });
        }

        /// <summary>Runs a preset's commands one after the other and stops at the first one that is refused (one error, not one per command).</summary>
        void ExecChain(IServerPlayer plr, string[] commands, int i)
        {
            if (i >= commands.Length) return;
            Exec(plr, commands[i], r =>
            {
                bool failed = r?.Status == EnumCommandStatus.Error;
                if (!string.IsNullOrEmpty(r?.StatusMessage)) Tell(plr, r.StatusMessage, failed);
                if (!failed) ExecChain(plr, commands, i + 1);
            });
        }

        Data.NameIndex nameIndex;

        /// <summary>
        /// The Location box's Go with a name in it, as the world form's location box reads one (offline): a curated place (its
        /// arrival point), else a GNIS name, "Bend" or "Bend, OR". Then the /rw tp path, which refuses a place outside this world.
        /// </summary>
        void TeleportByName(IServerPlayer plr, string text)
        {
            text = text?.Trim() ?? "";
            if (text.Length == 0 || text.Length > 80) { Tell(plr, L(plr, "tp-bad"), true); return; }
            if (nameIndex == null)
            {
                try { nameIndex = Data.NameIndex.Parse(new Data.PlaceLookup.OwnFiles(Mod.SourcePath, Mod.SourceType == EnumModSourceType.ZIP).ReadText(Data.PlaceLookup.NamesAsset)); }
                catch (Exception e) { Mod.Logger.Warning("Real World menu: could not read the place-name index ({0}).", e.Message); nameIndex = Data.NameIndex.Parse(""); }
            }
            var m = Data.PlaceLookup.Find(text, places, nameIndex);
            if (m == null) { Tell(plr, L(plr, "tp-name-none", ForLog(text)), true); return; }
            string where = m.State != null ? m.Name + " (" + m.State + ")" : m.Name;
            Exec(plr, Inv($"/rw tp {m.Lat:0.######} {m.Lon:0.######}"), r =>
            {
                bool failed = r?.Status == EnumCommandStatus.Error;
                if (!failed) Tell(plr, L(plr, "tp-name-ok", where));
                if (!string.IsNullOrEmpty(r?.StatusMessage)) Tell(plr, r.StatusMessage, failed);
            });
        }

        /// <summary>A random dry spot on land in this world (not open water, not a lake), by the /rw tp path.</summary>
        void TeleportRandom(IServerPlayer plr)
        {
            var p = rw.Params;
            var rand = sapi.World.Rand;
            double reach = Math.Max(500, p.RadiusKm * 1000 - p.EdgeRampM);
            for (int tries = 0; tries < 400; tries++)
            {
                double ang = rand.NextDouble() * 2 * Math.PI, d = reach * Math.Sqrt(rand.NextDouble());
                double x = p.MapSizeX / 2.0 + Math.Cos(ang) * d, z = p.MapSizeZ / 2.0 + Math.Sin(ang) * d;
                double h = rw.Model.ElevationAt(x, z, out bool inData, out double lat, out double lon);
                if (!inData || h < p.SeaDatumM + 2) continue;
                if (!double.IsNaN(rw.Model.Cells.Sample("wsurf", lat, lon))) continue;
                Exec(plr, Inv($"/rw tp {lat:0.######} {lon:0.######}"));
                return;
            }
            Tell(plr, L(plr, "tp-random-none"), true);
        }

        /// <summary>Health and food to full (and alive again if dead).</summary>
        void Heal(IServerPlayer plr)
        {
            var e = plr.Entity;
            if (!e.Alive) e.Revive();
            var health = e.WatchedAttributes.GetTreeAttribute("health");
            if (health != null)
            {
                float max = health.GetFloat("maxhealth", 15);
                health.SetFloat("currenthealth", max);
                e.WatchedAttributes.MarkPathDirty("health");
            }
            var hunger = e.WatchedAttributes.GetTreeAttribute("hunger");
            if (hunger != null)
            {
                float max = hunger.GetFloat("maxsaturation", 1500);
                hunger.SetFloat("currentsaturation", max);
                e.WatchedAttributes.MarkPathDirty("hunger");
            }
            Tell(plr, L(plr, "healed"));
        }

        /// <summary>A species' sapling, logs or planks (or all three) into the player's inventory.</summary>
        void Give(IServerPlayer plr, string species, string what)
        {
            var codes = new List<(string code, int n)>();
            if (what is "sapling" or "all") codes.Add(("sapling-{wood}-free", 4));
            if (what is "logs" or "all") codes.Add(("log-placed-{wood}-ud", 16));
            if (what is "planks" or "all") codes.Add(("planks-{wood}-ud", 32));
            var given = new List<string>();
            foreach (var (code, n) in codes)
            {
                // the wood the species' trees grow (a content mod's own, or vanilla's for a vanilla stand-in), in its own
                // domain or vanilla's
                Block block = TreeRoster.WoodBlock(species, code);
                if (block == null) continue;
                var stack = new ItemStack(block, n);
                string name = stack.GetName();
                // what the inventory has no room for (all of it, or the rest of a stack it took part of) drops at the player's feet
                plr.InventoryManager.TryGiveItemstack(stack, true);
                if (stack.StackSize > 0) sapi.World.SpawnItemEntity(stack, plr.Entity.Pos.XYZ);
                given.Add($"{n} {name}");
            }
            Tell(plr, given.Count == 0 ? L(plr, "give-none", species) : L(plr, "given", string.Join(", ", given)), given.Count == 0);
        }

        /// <summary>The World info tab: /rw where, then the vegetation class, roads and ruins near the player, then /rw stats.</summary>
        void SendInfo(IServerPlayer plr)
        {
            var pos = plr.Entity.Pos;
            int x = (int)Math.Floor(pos.X), z = (int)Math.Floor(pos.Z);
            var sb = new StringBuilder();
            Exec(plr, "/rw where", r => sb.AppendLine(r?.StatusMessage));
            string veg = "none baked";
            if (rw.Vegetation != null)
            {
                int id = rw.Vegetation.ClassAt(x + 0.5, z + 0.5);
                veg = id == 0 ? "no data" : VegName(id);
            }
            sb.AppendLine(L(plr, "info-veg", veg));
            sb.AppendLine(L(plr, "info-road", RoadNear(plr, x, z)));
            sb.AppendLine(L(plr, "info-ruins", RuinsNear(plr, x, z)));
            sb.Append(Commands.Stats(rw));
            serverChannel.SendPacket(new UiReply { Kind = "info", Text = sb.ToString() }, plr);
        }

        /// <summary>The nearest road or railway within about 100 m, by sampling the road lines every 8 blocks.</summary>
        string RoadNear(IServerPlayer plr, int x, int z)
        {
            var roads = rw.Model.Roads;
            if (roads == null) return L(plr, "info-road-off");
            const int R = 100, Step = 8;
            var near = new RoadSet();
            roads.Candidates(x - R - 16, z - R - 16, x + R + 16, z + R + 16, near);
            if (near.Count == 0) return L(plr, "info-road-none");
            double best = double.MaxValue;
            RoadLines.Hit bestHit = default;
            RoadLines.Kind bestKind = RoadLines.Kind.Ground;
            int bdx = 0, bdz = 0;
            foreach (var kind in new[] { RoadLines.Kind.Ground, RoadLines.Kind.Bridge, RoadLines.Kind.Tunnel })
                for (int dz = -R; dz <= R; dz += Step)
                    for (int dx = -R; dx <= R; dx += Step)
                    {
                        double r = Math.Sqrt(dx * dx + dz * dz);
                        if (r > R || r >= best) continue;
                        if (!roads.Query(x + dx + 0.5, z + dz + 0.5, near, out var hit, kind)) continue;
                        double d = r + Math.Max(0, hit.D - hit.HalfWidth);
                        if (d < best) { best = d; bestHit = hit; bestKind = kind; bdx = dx; bdz = dz; }
                    }
            if (best == double.MaxValue) return L(plr, "info-road-none");
            string what = bestHit.Class == RoadLines.ClassRail ? L(plr, "info-railway") : L(plr, "info-roadword");
            string surface = bestHit.Surface < SurfaceNames.Length ? SurfaceNames[bestHit.Surface] : "?";
            string kindWord = bestKind == RoadLines.Kind.Ground ? "" : " " + bestKind.ToString().ToLowerInvariant();
            if (best <= 1) return L(plr, "info-road-on", what + kindWord, surface);
            return L(plr, "info-road-at", what + kindWord, surface, best.ToString("0", CultureInfo.InvariantCulture), Data.Places.Compass(bdx, bdz));
        }

        /// <summary>Ruins (building outlines) within 100 m: how many, and the nearest.</summary>
        string RuinsNear(IServerPlayer plr, int x, int z)
        {
            var b = rw.Buildings;
            if (b == null) return L(plr, "info-ruins-off");
            var list = new List<Bldg>();
            b.Candidates(x - 100, z - 100, x + 100, z + 100, list);
            int count = 0; Bldg best = Bldg.None;
            double bestD = double.MaxValue;
            foreach (var i in list.Distinct())
            {
                double d = b.Inside(i, x + 0.5, z + 0.5) ? 0 : b.EdgeDistance(i, x + 0.5, z + 0.5, out _, out _);
                if (d > 100) continue;
                count++;
                if (d < bestD) { bestD = d; best = i; }
            }
            if (best.IsNone) return L(plr, "info-ruins-none");
            string cls = b.Class(best) < BuildingNames.Length ? BuildingNames[b.Class(best)] : "building";
            return bestD <= 0 ? L(plr, "info-ruins-in", cls, count) : L(plr, "info-ruins-at", count, cls, bestD.ToString("0", CultureInfo.InvariantCulture));
        }
    }
}
