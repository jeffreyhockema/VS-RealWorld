using System.Linq;
using System.Globalization;
using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using RealWorld.Util;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld
{
    /// <summary>
    /// /rw: where you are on the real map (where, credits; anyone; stats, data: controlserver), teleports (tp, tproad; tp privilege), and test
    /// tools (column, map, pregen, waterqa, roadqa, townqa, lootqa; controlserver). Places are latitude and longitude in decimal degrees,
    /// west and south negative. Registered only in Real World worlds.
    /// </summary>
    static class Commands
    {
        public static void Register(ICoreServerAPI api, RealWorldSystem rw)
        {
            var p = api.ChatCommands.Parsers;
            api.ChatCommands.Create("rw")
                .WithDescription("Real World: where you are on the real map, and test tools")
                .RequiresPrivilege(Privilege.chat)
                .BeginSubCommand("where")
                    .WithDescription("Latitude, longitude and the real elevation here")
                    .HandleWith(args =>
                    {
                        var pos = args.Caller.Pos;
                        if (pos == null) return TextCommandResult.Error("No position.");
                        return TextCommandResult.Success(Describe(rw, pos.X, pos.Y, pos.Z));
                    })
                .EndSubCommand()
                .BeginSubCommand("info")
                    .WithDescription("This world's centre, radius, map data and settings, and anything the mod changed when it was made")
                    .HandleWith(args => TextCommandResult.Success(Info(rw, args.Caller.Player as IServerPlayer)))
                .EndSubCommand()
                .BeginSubCommand("tp")
                    .WithDescription("Teleport to a latitude and longitude (decimal degrees, west negative, or a pasted \"lat, lon\" pair), optionally some metres above the ground: /rw tp <lat> <lon> [above]")
                    .RequiresPrivilege(Privilege.tp)
                    .WithArgs(p.All("lat lon [above]"))
                    .HandleWith(args =>
                    {
                        if (args.Caller.Player is not IServerPlayer plr) return TextCommandResult.Error("Players only.");
                        if (!ParsePlace(args[0] as string, out double lat, out double lon, out string extra))
                            return TextCommandResult.Error("Usage: /rw tp <lat> <lon> [metres above the ground], e.g. /rw tp 44.38139 -123.59639 or /rw tp 44.38139, -123.59639");
                        double above = 2;
                        if (extra != null && !(double.TryParse(extra, NumberStyles.Float, CultureInfo.InvariantCulture, out above) && double.IsFinite(above)))
                            return TextCommandResult.Error($"'{extra}' is not a height in metres (use a point as the decimal mark).");
                        if (!ToWorld(api, rw, lat, lon, out double x, out double z, out var bad)) return bad;
                        // arriving near the ground (not looking down from above): load the column first and stand on the ground it really
                        // has (not the model's height: a tree, a ruin or a lake shore differ), clear of bushes and leaves
                        if (above <= 3)
                        {
                            // a place out on a lake, a wide river or the sea: onto the nearest real land instead (not a small island);
                            // the search reads a lot of the model, so it runs off the main thread
                            if (!Spawn.Land.Dry(rw.Model, x, z, out _))
                            {
                                var model = rw.Model;
                                double wx = x, wz = z;
                                System.Threading.Tasks.Task.Run(() =>
                                {
                                    Spawn.Pick land = null;
                                    double dist = 0;
                                    try { land = Spawn.NearestLand(model, new Spawn.Land(model), wx, wz, ShoreSearchM, out dist); }
                                    catch (Exception e) { api.Logger.Error("Real World: /rw tp: the search for land near {0:0}, {1:0} failed: {2}", wx, wz, e); }
                                    api.Event.EnqueueMainThreadTask(() =>
                                    {
                                        if (land == null)
                                        {
                                            Reply(api, plr, string.Format(CultureInfo.InvariantCulture, "That place is on the water, and there is no land within {0:0} km of it; not moved.", ShoreSearchM / 1000));
                                            return;
                                        }
                                        double lx = land.X + 0.5, lz = land.Z + 0.5;
                                        ClearArrival.TeleportToGround(api, plr, lx, lz, () => StandY(api, rw, lx, lz), (fx, fy, fz) =>
                                            Reply(api, plr, string.Format(CultureInfo.InvariantCulture, "That place is on the water; you are on the nearest land, {0:0} m away. ", dist) + Describe(rw, fx, fy, fz)));
                                    }, "realworld-tp-land");
                                });
                                return TextCommandResult.Success("That place is on the water; looking for the nearest land.");
                            }
                            bool sync = true;
                            string text = null;
                            ClearArrival.TeleportToGround(api, plr, x, z, () => StandY(api, rw, x, z), (fx, fy, fz) =>
                            {
                                text = Describe(rw, fx, fy, fz);
                                if (!sync) Reply(api, plr, text);
                            });
                            sync = false;
                            return TextCommandResult.Success(text ?? "Loading the chunk column there first; you are moved onto its ground when it is in.");
                        }
                        int y = Math.Min(StandY(api, rw, x, z) + 1 + (int)Math.Clamp(above, 1, api.WorldManager.MapSizeY), api.WorldManager.MapSizeY - 2);
                        // to look around from above in creative, fly there rather than fall
                        if (plr.WorldData.CurrentGameMode is EnumGameMode.Creative or EnumGameMode.Spectator && !plr.WorldData.FreeMove)
                        {
                            plr.WorldData.FreeMove = true;
                            plr.BroadcastPlayerData(false);
                        }
                        plr.Entity.TeleportToDouble(x, y, z);
                        return TextCommandResult.Success(Describe(rw, x, y, z));
                    })
                .EndSubCommand()
                .BeginSubCommand("tproad")
                    .WithDescription("Teleport onto the road, bridge deck or tunnel floor nearest a latitude and longitude (within a few metres)")
                    .RequiresPrivilege(Privilege.tp)
                    .WithArgs(p.All("lat lon"))
                    .HandleWith(args =>
                    {
                        if (args.Caller.Player is not IServerPlayer plr) return TextCommandResult.Error("Players only.");
                        var roads = rw.Model.Roads;
                        if (roads == null) return TextCommandResult.Error("This world has no roads or railways (they are chosen when the world is made).");
                        if (!ParsePlace(args[0] as string, out double lat, out double lon, out string extra) || extra != null)
                            return TextCommandResult.Error("Usage: /rw tproad <lat> <lon>");
                        if (!ToWorld(api, rw, lat, lon, out double x, out double z, out var bad)) return bad;
                        var near = new Terrain.RoadSet();
                        roads.Candidates((int)x - 2, (int)z - 2, (int)x + 2, (int)z + 2, near);
                        foreach (var kind in new[] { Terrain.RoadLines.Kind.Tunnel, Terrain.RoadLines.Kind.Bridge, Terrain.RoadLines.Kind.Ground })
                        {
                            if (!roads.Query(x, z, near, out var hit, kind) || hit.D > hit.HalfWidth + 2) continue;
                            int y = kind == Terrain.RoadLines.Kind.Ground ? rw.Model.TopY(x, z) : rw.Model.TopOf(rw.Model.Halves(hit.Z, rw.Model.InBasin(x, z)));
                            if (kind == Terrain.RoadLines.Kind.Ground)
                            {
                                var mc = api.WorldManager.GetMapChunk((int)x / 32, (int)z / 32);
                                if (mc != null) y = mc.WorldGenTerrainHeightMap[((int)z % 32) * 32 + (int)x % 32];
                            }
                            plr.Entity.TeleportToDouble(x, y + 1, z);
                            return TextCommandResult.Success($"On the {kind.ToString().ToLowerInvariant()} road at y {y + 1}. " + Describe(rw, x, y + 1, z));
                        }
                        return TextCommandResult.Error("No road within a few metres of there.");
                    })
                .EndSubCommand()
                .BeginSubCommand("column")
                    .WithDescription("What the terrain model and the world have in one column: /rw column <lat> <lon> [full] (full: the world's blocks from y 1 up, in runs)")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.All("lat lon [full]"))
                    .HandleWith(args =>
                    {
                        string text = (args[0] as string ?? "").Trim();
                        // "full" first: the coordinates parser would pass over the word
                        bool full = text.EndsWith(" full", StringComparison.OrdinalIgnoreCase);
                        if (full) text = text.Substring(0, text.Length - 5);
                        if (!ParsePlace(text, out double lat, out double lon, out string extra) || extra != null)
                            return TextCommandResult.Error("Usage: /rw column <lat> <lon> [full]");
                        if (!ToWorld(api, rw, lat, lon, out double x, out double z, out var bad)) return bad;
                        string msg = ColumnReport(api, rw, (int)Math.Floor(x), (int)Math.Floor(z), full);
                        api.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("slabscan")
                    .WithDescription("Debug: counts the (block at terrain height, block above) pairs in the loaded columns within 64 blocks of you, with sample columns and one slab column's stack: /rw slabscan")
                    .RequiresPrivilege(Privilege.controlserver)
                    .HandleWith(args =>
                    {
                        var at = args.Caller.Pos;
                        if (at == null) return TextCommandResult.Error("Needs a player position.");
                        string msg = SlabScan(api, (int)at.X, (int)at.Z);
                        api.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("map")
                    .WithDescription("Render the terrain model around you to a PNG: /rw map [size km] [metres per pixel]")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.OptionalDouble("km", 20), p.OptionalDouble("mpp", 20))
                    .HandleWith(args =>
                    {
                        double km = (double)args[0], mpp = (double)args[1];
                        if (!(km > 0 && km <= 400) || !(mpp >= 1 && mpp <= 1000))
                            return TextCommandResult.Error("Usage: /rw map [size km, up to 400] [metres per pixel, 1 to 1000]; the image is at most 4096 pixels across.");
                        var pos = args.Caller.Pos ?? new Vec3d(api.WorldManager.MapSizeX / 2.0, 0, api.WorldManager.MapSizeZ / 2.0);
                        // up to 16.7 million samples: off the main thread, one map at a time, the answer when it is written
                        if (Interlocked.CompareExchange(ref mapping, 1, 0) != 0) return TextCommandResult.Error("A map is already being drawn; its answer comes here when it is done.");
                        var caller = args.Caller.Player as IServerPlayer;
                        double px = pos.X, pz = pos.Z;
                        new Thread(() =>
                        {
                            string msg;
                            try
                            {
                                string file = RenderMap(rw, px, pz, km * 1000, mpp, out bool cut, out int n);
                                msg = "Map written to " + file + (cut ? FormattableString.Invariant($" (the area was cut to the limit of {n} pixels: {n * mpp / 1000:0.##} km across, not {km:0.##} km)") : "");
                            }
                            catch (Exception e) { msg = "/rw map failed: " + e.Message; api.Logger.Error("Real World: /rw map failed: {0}", e); }
                            finally { Volatile.Write(ref mapping, 0); }
                            api.Event.EnqueueMainThreadTask(() => Reply(api, caller, msg), "realworld-map");
                        }) { IsBackground = true, Name = "realworld-map" }.Start();
                        return TextCommandResult.Success("Drawing the map; the answer comes here when it is written.");
                    })
                .EndSubCommand()
                .BeginSubCommand("pregen")
                    .WithDescription("Generate the chunk columns within a radius (in chunks, 0 to 64) of you, the spawn or a latitude and longitude, and time it: /rw pregen [radius] [lat lon]")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.All("[radius] [lat lon]"))
                    .HandleWith(args =>
                    {
                        if (!ParsePregen(args[0] as string, out int radius, out double lat, out double lon))
                            return TextCommandResult.Error("Usage: /rw pregen [radius in chunks, 0 to 64] [lat lon]");
                        return Pregen(api, rw, args, radius, lat, lon);
                    })
                .EndSubCommand()
                .BeginSubCommand("waterqa")
                    .WithDescription("Check the water levels in a square around a place: steps between neighbouring water columns and single raised ones")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.All("lat lon [km]"))
                    .HandleWith(args =>
                    {
                        if (!PlaceAndKm(args[0] as string, 2, "waterqa", out double lat, out double lon, out double km, out var usage)) return usage;
                        if (!ToWorld(api, rw, lat, lon, out double x, out double z, out var bad)) return bad;
                        string msg = WaterQa(rw, x, z, km * 1000);
                        api.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("roadqa")
                    .WithDescription("Check the generated roads in a square around a place (its chunks must be generated): surfaces, rails, and anything left standing on them")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.All("lat lon [km]"))
                    .HandleWith(args =>
                    {
                        if (rw.Model.Roads == null) return TextCommandResult.Error("This world has no roads or railways (they are chosen when the world is made).");
                        if (!PlaceAndKm(args[0] as string, 0.5, "roadqa", out double lat, out double lon, out double km, out var usage)) return usage;
                        if (!ToWorld(api, rw, lat, lon, out double x, out double z, out var bad)) return bad;
                        double size = km * 1000;
                        var caller = args.Caller.Player as IServerPlayer;
                        int n = Math.Clamp((int)size, 32, 4096);
                        int c0x = ((int)x - n / 2) >> 5, c0z = ((int)z - n / 2) >> 5, c1x = ((int)x - n / 2 + n - 1) >> 5, c1z = ((int)z - n / 2 + n - 1) >> 5;
                        // only chunk columns on the map (as pregen does): one past the edge never loads, so the count would never be reached
                        int chunksX = api.WorldManager.MapSizeX / 32, chunksZ = api.WorldManager.MapSizeZ / 32;
                        c0x = Math.Max(0, c0x); c0z = Math.Max(0, c0z); c1x = Math.Min(chunksX - 1, c1x); c1z = Math.Min(chunksZ - 1, c1z);
                        if (c1x < c0x || c1z < c0z) return TextCommandResult.Error("That place is outside the map.");
                        int total = (c1x - c0x + 1) * (c1z - c0z + 1), done = 0;
                        // the square's chunk columns are loaded (and generated if need be) first; the check runs once all are in
                        for (int cx = c0x; cx <= c1x; cx++)
                            for (int cz = c0z; cz <= c1z; cz++)
                                api.WorldManager.LoadChunkColumnPriority(cx, cz, new ChunkLoadOptions
                                {
                                    KeepLoaded = false,
                                    OnLoaded = () =>
                                    {
                                        if (Interlocked.Increment(ref done) != total) return;
                                        Reply(api, caller, RoadQa(api, rw, x, z, size));
                                    },
                                });
                        return TextCommandResult.Success($"Checking the roads in {total} chunk columns; the result follows in chat and the log.");
                    })
                .EndSubCommand()
                .BeginSubCommand("townqa")
                    .WithDescription("Check a town in a square around a place (generating its chunks): ruins left out and standing, and streets worn, overgrown or under tree crowns")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.All("lat lon [km]"))
                    .HandleWith(args =>
                    {
                        if (!PlaceAndKm(args[0] as string, 0.5, "townqa", out double lat, out double lon, out double km, out var usage)) return usage;
                        if (!ToWorld(api, rw, lat, lon, out double x, out double z, out var bad)) return bad;
                        var caller = args.Caller.Player as IServerPlayer;
                        Worldgen.TownQa.Run(api, rw, x, z, km * 1000, msg => Reply(api, caller, msg));
                        return TextCommandResult.Success("Checking the town; the result follows in chat and the log.");
                    })
                .EndSubCommand()
                .BeginSubCommand("lootqa")
                    .WithDescription("List the ruin loot (loot vessels, collapsed chests) in the loaded chunks around you (default radius 48) with what is inside, and move you beside the nearest; mode chest: only our chests, the nearest marked; mode check: whether the marked chest kept its contents (radius 8: load its chunk back from the save first)")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.OptionalInt("radius", 48), p.OptionalWord("mode"))
                    .HandleWith(args =>
                    {
                        if (args.Caller.Player is not IServerPlayer plr) return TextCommandResult.Error("Players only.");
                        if ((int)args[0] > 96) return TextCommandResult.Error("/rw lootqa: the radius is at most 96 blocks (it reads every block within it on the server thread).");
                        string msg = Worldgen.RuinLoot.Qa(api, plr, Math.Clamp((int)args[0], 8, 96), rw.Buildings, rw.Model, (args[1] as string)?.ToLowerInvariant());
                        api.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("saltqa")
                    .WithDescription("Count the saltpeter coating blocks in the loaded chunks around you (default radius 48): how many stand in the open, what they sit on, and their heights")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.OptionalInt("radius", 48))
                    .HandleWith(args =>
                    {
                        var pos = args.Caller.Pos;
                        if (pos == null) return TextCommandResult.Error("No position.");
                        string msg = SaltQa(api, (int)pos.X, (int)pos.Z, Math.Clamp((int)args[0], 8, 160));
                        api.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("qa")
                    .WithDescription("Read-only sanity scan of the loaded chunks around you (default radius 48), one line: plants over air, steps in the ground, uneven or floating water, logs in water, roads with a roof or nothing below (for tools/sweep)")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.OptionalInt("radius", 48))
                    .HandleWith(args =>
                    {
                        var pos = args.Caller.Pos;
                        if (pos == null) return TextCommandResult.Error("No position.");
                        string msg = Worldgen.SweepQa.Run(api, rw, (int)pos.X, (int)pos.Z, Math.Clamp((int)args[0], 8, 160), pos.Y);
                        api.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("placeqa")
                    .WithDescription("Test: put a log, a campfire, a chest, a lantern, a hay bed, a torch and tall grass on slabs around you, and say for each whether it stands on the slab, drawn lower, or the slab became a full block; /rw placeqa break breaks what the last one placed, debris and all; /rw placeqa fall undermines sand, gravel and muddy gravel slabs (and vanilla sand) and logs which fell")
                    .RequiresPrivilege(Privilege.controlserver)
                    .RequiresPlayer()
                    .WithArgs(p.OptionalWord("break"))
                    .HandleWith(args =>
                    {
                        if (args.Caller.Player is not IServerPlayer plr) return TextCommandResult.Error("Players only.");
                        string mode = args[0] as string;
                        string msg = mode == "break" ? RealWorld.Blocks.TerrainSlabs.BreakQa(api)
                                   : mode == "fall" ? RealWorld.Blocks.TerrainSlabs.FallQa(api, plr)
                                   : RealWorld.Blocks.TerrainSlabs.PlaceQa(api, plr);
                        api.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("saltguard")
                    .WithDescription("Test switch for new chunks: /rw saltguard off lets saltpeter be placed at the world's height (the old behaviour), on restores the vanilla height window")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(p.Word("state"))
                    .HandleWith(args =>
                    {
                        string state = (string)args[0];
                        if (state != "on" && state != "off") return TextCommandResult.Error("Usage: /rw saltguard on|off");
                        Worldgen.SaltpeterGuard.Off = state == "off";
                        return TextCommandResult.Success("saltguard " + state);
                    })
                .EndSubCommand()
                .BeginSubCommand("credits")
                    .WithDescription("Where this world's map data comes from, and its licences")
                    .HandleWith(args => TextCommandResult.Success(Credits(rw)))
                .EndSubCommand()
                .BeginSubCommand("stats")
                    .WithDescription("Terrain timings, white water, waterfalls and slabs placed, and memory (server admins)")
                    .RequiresPrivilege(Privilege.controlserver)
                    .HandleWith(args => TextCommandResult.Success(Stats(rw)))
                .EndSubCommand()
                .BeginSubCommand("data")
                    .WithDescription("The map data cells this world needs: installed, missing and their sizes, and the streams, roads and footprints loaded from them. /rw data fetch downloads the missing ones (server admins)")
                    .RequiresPrivilege(Privilege.controlserver)
                    .HandleWith(args => TextCommandResult.Success(DataStatus(rw)))
                    .BeginSubCommand("fetch")
                        .WithDescription("Download this world's missing map data cells from the data release (ModConfig/realworld.json); the world uses them from its next start")
                        .RequiresPrivilege(Privilege.controlserver)
                        .HandleWith(args => DataFetch(api, rw, args.Caller.Player as IServerPlayer))
                    .EndSubCommand()
                .EndSubCommand();
        }

        static string W(IServerPlayer plr, string key, params object[] a) =>
            Lang.GetL(plr?.LanguageCode ?? Lang.CurrentLocale, "realworld:world-" + key, a);

        /// <summary>/rw info: what this world is, for a player (the centre and radius, the map data installed, the settings it was made with,
        /// and anything clamped or replaced when it was made). Plain lines; the spawn and the settings are the saved ones.</summary>
        static string Info(RealWorldSystem rw, IServerPlayer plr)
        {
            var p = rw.Params;
            var inv = CultureInfo.InvariantCulture;
            var sb = new System.Text.StringBuilder();
            sb.Append(W(plr, "info-centre", p.CenterLat.ToString("0.#####", inv), p.CenterLon.ToString("0.#####", inv), p.RadiusKm.ToString("0.##", inv),
                p.MapSizeX, p.MapSizeY, p.MapSizeZ, p.SeaLevel));
            sb.Append('\n').Append(W(plr, p.Vertical == "compressed" ? "info-heights-compressed" : "info-heights-true",
                p.CompressAboveM.ToString("0", inv), p.CompressFactor.ToString("0.##", inv)));
            var names = new System.Collections.Generic.List<string>();
            var folders = rw.Regions?.Folders;
            if (folders != null)
                foreach (var f in folders)
                {
                    string n = (string)f.Coverage?["region"]?["name"] ?? (string)f.Coverage?["description"] ?? f.Label;
                    names.Add(n);
                }
            sb.Append('\n').Append(W(plr, "info-data", names.Count == 0 ? W(plr, "info-none") : string.Join(", ", names)));
            var feats = new System.Collections.Generic.List<string>();
            if (p.Roads) feats.Add(W(plr, "feat-roads"));
            if (p.Railways) feats.Add(W(plr, "feat-railways"));
            if (p.Ruins) feats.Add(W(plr, "feat-ruins"));
            if (p.DerivedStreams) feats.Add(W(plr, "feat-streams"));
            sb.Append('\n').Append(W(plr, "info-settings", string.Join(", ", feats.Count == 0 ? new System.Collections.Generic.List<string> { W(plr, "info-none") } : feats),
                p.RealRockDepthM > 0 ? W(plr, "info-rock-depth", p.RealRockDepthM) : W(plr, "info-rock-off"), p.SpawnRadiusKm.ToString("0.##", inv)));
            string notes = rw.Notes;
            if (!string.IsNullOrEmpty(notes)) sb.Append('\n').Append(W(plr, "info-clamped", notes.Replace("\n", " ")));
            sb.Append('\n').Append(W(plr, "info-more"));
            return sb.ToString();
        }

        /// <summary>/rw data: the cells this world needs against the folder, and fingerprints of what was loaded from it (the
        /// same data gives the same numbers, whether from whole-bake files or per-cell ones).</summary>
        static string DataStatus(RealWorldSystem rw)
        {
            var r = rw.Release;
            if (r == null || rw.NeededCells == null) return "Real World data: no status (the world started without the data check).";
            var st = r.Check(rw.NeededCells);
            var sb = new System.Text.StringBuilder();
            sb.Append($"Real World data: this world needs {st.Needed.Count} cells");
            // one block per data folder: a bake of one's own, each region's folder, each configured release
            foreach (var f in st.Folders)
            {
                string where = f.Dir != null && f.Dir != RealWorldSystem.CellsDirectory ? System.IO.Path.GetFileName(f.Dir) : "cells";
                string region = f.RegionId != null ? $"region {f.RegionId} ({f.RegionState ?? f.RegionName})" : "no region";
                sb.Append($" || [{where}] ");
                if (f.LocalBake) sb.Append($"a bake of your own, {region} (nothing is downloaded into it)");
                else if (f.Dir == null) sb.Append($"release at {f.Url} not downloaded yet" + (Data.DataRelease.IsPlaceholder(f.Url) ? " (a placeholder: set DataBaseUrl or DataBaseUrls in ModConfig/realworld.json)" : ""));
                else sb.Append($"{region}, release {f.DataVersion ?? "(none installed yet)"}" + (f.Url != null ? $" from {f.Url}" : " (installed by hand)"));
                if (f.Dir == null) continue;
                long inst = 0, miss = 0;
                foreach (var c in f.Installed) inst += c.Bytes;
                foreach (var c in f.Missing) miss += c.Bytes;
                sb.Append($" | installed {f.Installed.Count} ({Data.DataRelease.Mb(inst)})");
                if (f.Installed.Count > 0) sb.Append(": " + string.Join(", ", System.Linq.Enumerable.Select(f.Installed, c => $"{c.Name} {Data.DataRelease.Mb(c.Bytes)}")));
                if (f.Missing.Count > 0) sb.Append($" | missing {f.Missing.Count} ({Data.DataRelease.Mb(miss)}): " + string.Join(", ", System.Linq.Enumerable.Select(f.Missing, c => $"{c.Name} {Data.DataRelease.Mb(c.Bytes)}")));
                if (f.NotInRelease.Count > 0) sb.Append($" | {f.NotInRelease.Count} not in it (open sea, or outside its area)");
            }
            if (st.Folders.Count == 0) sb.Append(" || no data installed");
            if (st.NotInRelease.Count > 0) sb.Append($" || {st.NotInRelease.Count} cells with no data anywhere (open sea, or outside every release)");
            if (st.Unknown.Count > 0) sb.Append($" || {st.Unknown.Count} cells not installed (no manifest at hand to say whether a release has them): " + string.Join(", ", st.Unknown));
            var m = rw.Model;
            sb.Append(" | loaded:");
            sb.Append(m?.Lines == null ? " no stream lines" : $" streams from {m.Lines.Source}, read cell by cell as chunks need them");
            sb.Append(m?.Points == null ? "; no waterfalls" : $"; waterfalls and rapids {m.Points.Count} #{m.Points.Fingerprint():x16}");
            if (m?.Roads != null) sb.Append($"; roads from {m.Roads.Source}");
            if (rw.Buildings != null) sb.Append($"; footprints from {rw.Buildings.Source}");
            if (rw.Features != null) sb.Append($" | in memory: {rw.Features.Describe()}");
            var problems = r.Problems;
            if (problems.Count > 0) sb.Append(" | problems: " + string.Join(" ", problems));
            return sb.ToString();
        }

        /// <summary>/rw data fetch: the download of <see cref="DataStatus"/>'s missing cells, on its own thread (the log has
        /// its progress); the answer comes when it is done.</summary>
        static int fetching;

        static TextCommandResult DataFetch(ICoreServerAPI api, RealWorldSystem rw, IServerPlayer caller)
        {
            var r = rw.Release;
            if (r == null || rw.NeededCells == null) return TextCommandResult.Error("No data status: the world started without the data check.");
            // one fetch at a time: a second would only wait for the first one's lock, then answer late with nothing to do
            if (Interlocked.CompareExchange(ref fetching, 1, 0) != 0) return TextCommandResult.Error("A data fetch is already running; its answer comes here when it is done.");
            new Thread(() =>
            {
                string msg;
                try
                {
                    var st = r.Ensure(rw.NeededCells, automatic: false);
                    var problems = r.Problems;
                    msg = st.LocalBake ? "Real World data fetch: this folder holds a bake of your own; nothing is downloaded into it."
                        : problems.Count > 0 ? "Real World data fetch: " + string.Join(" ", problems) + (r.Summary != null ? " Also: " + r.Summary : "")
                        : r.Summary != null ? "Real World data fetch: " + r.Summary + " Restart the world to use them."
                        : $"Real World data fetch: nothing to download ({st.Installed.Count} cells installed).";
                }
                catch (Exception e) { msg = "Real World data fetch failed: " + e.Message; }
                finally { Volatile.Write(ref fetching, 0); }
                api.Event.EnqueueMainThreadTask(() => Reply(api, caller, msg), "realworld-datafetch");
            }) { IsBackground = true, Name = "realworld-data" }.Start();
            return TextCommandResult.Success("Fetching the missing data cells; progress goes to the server log, and the answer comes here when it is done.");
        }

        /// <summary>How far /rw tp looks for land around a place on the water (blocks).</summary>
        const double ShoreSearchM = 30000;

        static string Describe(RealWorldSystem rw, double x, double y, double z)
        {
            rw.Model.ToGeo(x, z, out double lat, out double lon);
            double h = rw.Model.ElevationAt(x, z, out bool inData);
            double above = y - rw.Model.SeaLevel;
            return string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "{0:0.000000}, {1:0.000000} | ground {2} | you are {3:0} m above sea level | {4:0.0} km from the centre",
                lat, lon, inData ? $"{h:0.0} m (real)" : "open sea", above, rw.Model.DistanceFromCenter(x, z) / 1000);
        }

        /// <summary>
        /// The highest block to stand above at a column: the terrain model's ground or water surface (a bay, lake or the sea
        /// floor under water), and where the chunk is already generated also what stands on it (trees, ruins: the rain height map).
        /// </summary>
        static int StandY(ICoreServerAPI api, RealWorldSystem rw, double x, double z)
        {
            var near = new Terrain.WaterSet();
            rw.Model.Lines?.Candidates((int)x - 2, (int)z - 2, (int)x + 2, (int)z + 2, near);
            var c = rw.Model.ColumnAt(x, z, near);
            int y = Math.Max(c.Top, c.WaterTop);
            var mc = api.WorldManager.GetMapChunk((int)x >> 5, (int)z >> 5);
            if (mc?.RainHeightMap != null) y = Math.Max(y, mc.RainHeightMap[(((int)z) & 31) * 32 + (((int)x) & 31)]);
            return Math.Clamp(y, 1, api.WorldManager.MapSizeY - 2);
        }

        /// <summary>
        /// A latitude and longitude to block x and z, or the error to show: out of range, not a number, or outside this
        /// world. Every command that takes a place goes through here, so a typo never teleports anyone to NaN.
        /// </summary>
        /// <summary>
        /// A latitude and longitude typed after a command, in any form the world creation's location box takes (decimal degrees
        /// with a point, a pasted "lat, lon" pair, N/S/E/W letters, degrees-minutes-seconds), with an optional last word after
        /// them in <paramref name="extra"/> (a height, say). Never the game's own number parser, which reads "1,5" as 15.
        /// </summary>
        static bool ParsePlace(string text, out double lat, out double lon, out string extra)
        {
            extra = null;
            text = (text ?? "").Trim();
            if (WorldParams.TryParseLatLon(text, out lat, out lon)) return true;
            int sp = text.LastIndexOfAny(new[] { ' ', '\t' });
            if (sp <= 0 || !WorldParams.TryParseLatLon(text.Substring(0, sp), out lat, out lon)) return false;
            extra = text.Substring(sp + 1);
            return true;
        }

        /// <summary>A place with an optional last number, the km of a QA square (up to 4), for waterqa, roadqa and townqa.</summary>
        static bool PlaceAndKm(string text, double defKm, string cmd, out double lat, out double lon, out double km, out TextCommandResult error)
        {
            error = null;
            km = defKm;
            if (ParsePlace(text, out lat, out lon, out string extra)
                && (extra == null || (double.TryParse(extra, NumberStyles.Float, CultureInfo.InvariantCulture, out km) && km > 0 && km <= 4)))
                return true;
            error = TextCommandResult.Error($"Usage: /rw {cmd} <lat> <lon> [km, up to 4 (a point as the decimal mark)]");
            return false;
        }

        /// <summary>/rw pregen's arguments: nothing, a radius, a place, or a radius and a place. A whole number first is the radius when
        /// something follows it that is a place; "44 -123" (two whole numbers) is therefore not a place, give them a decimal point.
        /// The radius is 4 when none was given, lat and lon NaN without a place.</summary>
        internal static bool ParsePregen(string text, out int radius, out double lat, out double lon)
        {
            radius = 4; lat = lon = double.NaN;
            text = (text ?? "").Trim();
            if (text.Length == 0) return true;
            int sp = text.IndexOfAny(new[] { ' ', '\t' });
            string first = sp < 0 ? text : text.Substring(0, sp);
            if (first.Length <= 3 && first.All(char.IsDigit))
            {
                if (!int.TryParse(first, NumberStyles.None, CultureInfo.InvariantCulture, out radius) || radius > 64) return false;
                if (sp < 0) return true;
                return WorldParams.TryParseLatLon(text.Substring(sp + 1), out lat, out lon);
            }
            return WorldParams.TryParseLatLon(text, out lat, out lon);
        }

        static bool ToWorld(ICoreServerAPI api, RealWorldSystem rw, double lat, double lon, out double x, out double z, out TextCommandResult error)
        {
            x = z = double.NaN;
            error = null;
            if (!(Math.Abs(lat) <= 90 && Math.Abs(lon) <= 180))
            {
                error = TextCommandResult.Error("Give a latitude (-90 to 90) and a longitude (-180 to 180) in decimal degrees, south and west negative: 44.38139 -123.59639.");
                return false;
            }
            rw.Model.ToBlock(lat, lon, out x, out z);
            if (!(x >= 0 && z >= 0 && x < api.WorldManager.MapSizeX && z < api.WorldManager.MapSizeZ))
            {
                error = TextCommandResult.Error(string.Format(CultureInfo.InvariantCulture,
                    "That place is outside this world, which reaches {0:0} km from {1:0.#####}, {2:0.#####}.", rw.Params.RadiusKm, rw.Params.CenterLat, rw.Params.CenterLon));
                return false;
            }
            return true;
        }

        /// <summary>A result that arrives after the command returned: to the player who asked, or to everyone when it was
        /// run from the server console; always to the log.</summary>
        /// <summary>Saltpeter coatings (y 1 to 200) in a square of loaded chunks: total, in the open (nothing solid above in the column), tops of columns, and what they sit on.</summary>
        static string SaltQa(ICoreServerAPI api, int cx, int cz, int radius)
        {
            var ba = api.World.BlockAccessor;
            var pos = new BlockPos(0);
            long total = 0, open = 0, nearSlab = 0, scanned = 0;
            int minY = int.MaxValue, maxY = int.MinValue;
            var under = new System.Collections.Generic.Dictionary<string, int>();
            var samples = new System.Collections.Generic.List<string>();
            for (int z = cz - radius; z <= cz + radius; z++)
                for (int x = cx - radius; x <= cx + radius; x++)
                {
                    var mc = api.WorldManager.GetMapChunk(x >> 5, z >> 5);
                    if (mc == null) continue;
                    scanned++;
                    int rain = mc.RainHeightMap[(z & 31) * 32 + (x & 31)];
                    for (int y = 1; y <= 200; y++)
                    {
                        pos.Set(x, y, z);
                        var b = ba.GetBlock(pos);
                        if (b.Code == null || !b.Code.Path.StartsWith("saltpeter-", StringComparison.Ordinal)) continue;
                        total++;
                        minY = Math.Min(minY, y); maxY = Math.Max(maxY, y);
                        bool inTheOpen = y >= rain - 1;
                        if (inTheOpen) open++;
                        string face = b.Code.Path.Substring("saltpeter-".Length);
                        string firstSolid = "";
                        foreach (var f in BlockFacing.ALLFACES)
                        {
                            if (face.IndexOf(f.Code[0]) < 0) continue;
                            var nb = ba.GetBlock(pos.AddCopy(f)); // the block the coating lies on
                            if (nb.Code != null && nb.Code.Path.Contains("slab")) nearSlab++;
                            string key = f.Code[0] + ":" + (nb.Code?.ToString() ?? "?");
                            under.TryGetValue(key, out int cnt); under[key] = cnt + 1;
                            if (firstSolid == "") firstSolid = nb.Code?.ToString();
                        }
                        if (samples.Count < 6) samples.Add($"{x},{y},{z} {b.Code.Path} on {firstSolid} rain {rain}{(inTheOpen ? " OPEN" : "")}");
                    }
                }
            var top = new System.Text.StringBuilder();
            foreach (var kv in System.Linq.Enumerable.Take(System.Linq.Enumerable.OrderByDescending(under, kv => kv.Value), 8)) top.Append(kv.Key).Append('=').Append(kv.Value).Append(' ');
            return $"saltqa: radius {radius} around {cx},{cz}: {scanned} loaded columns, {total} saltpeter blocks (y {(total > 0 ? minY + " to " + maxY : "-")}), {open} in the open, {nearSlab} faces on slabs. On: {top}| e.g. {string.Join("; ", samples)}";
        }

        static void Reply(ICoreServerAPI api, IServerPlayer caller, string msg)
        {
            api.Logger.Notification(msg);
            if (caller == null) api.BroadcastMessageToAllGroups(msg, EnumChatType.Notification);
            else if (caller.ConnectionState == EnumClientState.Playing) caller.SendMessage(GlobalConstants.GeneralChatGroup, msg, EnumChatType.CommandSuccess);
        }

        /// <summary>
        /// The generated world against the road vectors, over a square: road columns (by the vectors) that are generated, how
        /// many have the right surface block on top, how many have something other than air or a rail above, rails placed,
        /// and the tally of the blocks found on top of the wrong ones.
        /// </summary>
        static string RoadQa(ICoreServerAPI api, RealWorldSystem rw, double cx, double cz, double sizeM)
        {
            var roads = rw.Model.Roads;
            if (roads == null) return "this world has no roads";
            int n = Math.Clamp((int)sizeM, 32, 4096);
            int x0 = (int)cx - n / 2, z0 = (int)cz - n / 2;
            var ba = api.World.BlockAccessor;
            var near = new Terrain.RoadSet();
            long inside = 0, generated = 0, right = 0, blocked = 0, rails = 0, bridges = 0, water = 0, bridgeGaps = 0, tunnels = 0, tunnelBlocked = 0, worn = 0;
            var wrong = new System.Collections.Generic.Dictionary<string, int>();
            var blockers = new System.Collections.Generic.Dictionary<string, int>();
            var pos = new BlockPos(0);
            for (int bz = z0 >> 5; bz <= (z0 + n - 1) >> 5; bz++)
                for (int bx = x0 >> 5; bx <= (x0 + n - 1) >> 5; bx++)
                {
                    var mc = api.WorldManager.GetMapChunk(bx, bz);
                    roads.Candidates(bx * 32 - 2, bz * 32 - 2, bx * 32 + 34, bz * 32 + 34, near);
                    if (near.Count == 0) continue;
                    for (int lz = 0; lz < 32; lz++)
                        for (int lx = 0; lx < 32; lx++)
                        {
                            int x = bx * 32 + lx, z = bz * 32 + lz;
                            if (x < x0 || z < z0 || x >= x0 + n || z >= z0 + n) continue;
                            if (roads.Query(x + 0.5, z + 0.5, near, out var bh, Terrain.RoadLines.Kind.Bridge) && bh.Inside)
                            {
                                bridges++;
                                if (mc != null)
                                {
                                    pos.Set(x, rw.Model.TopOf(rw.Model.DeckHalves(bh, rw.Model.InBasin(x + 0.5, z + 0.5))), z);
                                    string deck = ba.GetBlock(pos)?.Code?.ToShortString() ?? "?";
                                    if (deck == "air" || deck == "?") bridgeGaps++;
                                }
                            }
                            if (roads.Query(x + 0.5, z + 0.5, near, out var th, Terrain.RoadLines.Kind.Tunnel) && th.Inside && mc != null)
                            {
                                tunnels++;
                                pos.Set(x, rw.Model.TopOf(rw.Model.Halves(th.Z, rw.Model.InBasin(x + 0.5, z + 0.5)) & ~1) + 2, z);
                                if (ba.GetBlock(pos)?.Id is int tid && tid != 0) tunnelBlocked++;
                            }
                            if (!roads.Query(x + 0.5, z + 0.5, near, out var hit) || !hit.Inside) continue;
                            inside++;
                            if (mc == null) continue;
                            generated++;
                            int y = mc.WorldGenTerrainHeightMap[lz * 32 + lx];
                            pos.Set(x, y, z);
                            if (ba.GetBlock(pos, BlockLayersAccess.Fluid)?.Id is int f && f != 0) { water++; continue; }
                            pos.Set(x, y + 1, z);
                            if (ba.GetBlock(pos, BlockLayersAccess.Fluid)?.Id is int f1 && f1 != 0) { water++; continue; }
                            pos.Set(x, y, z);
                            string top = ba.GetBlock(pos)?.Code?.ToShortString() ?? "?";
                            string want = hit.Surface switch
                            {
                                Terrain.RoadLines.SurfaceAsphalt => "realworld:roadsurface-asphalt",
                                Terrain.RoadLines.SurfaceConcrete => "realworld:roadsurface-concrete",
                                Terrain.RoadLines.SurfacePaving => "stonepathfullblock",
                                Terrain.RoadLines.SurfaceGravel => "realworld:roadsurface-gravel",
                                Terrain.RoadLines.SurfaceDirt => "packeddirt",
                                Terrain.RoadLines.SurfaceBallast => "realworld:roadsurface-ballast",
                                _ => null,
                            };
                            // broken up on purpose (Worldgen.RoadPass.Wear): soil with what grows on it, or loose gravel
                            if (Worldgen.RoadPass.Wear(x, z, hit.Surface) != 0) { worn++; continue; }
                            if (want == null || top == want) right++;
                            else wrong[top] = (wrong.TryGetValue(top, out int wv) ? wv : 0) + 1;
                            for (int dy = 1; dy <= 2; dy++)
                            {
                                pos.Set(x, y + dy, z);
                                var b = ba.GetBlock(pos);
                                if (b == null || b.Id == 0) continue;
                                string code = b.Code.ToShortString();
                                if (code.StartsWith("realworld:rail-")) { if (dy == 1) rails++; continue; }
                                // the road's own half block on top of it
                                if (dy == 1 && code.StartsWith("realworld:roadslab-")) continue;
                                blocked++;
                                blockers[code] = (blockers.TryGetValue(code, out int bv) ? bv : 0) + 1;
                                break;
                            }
                        }
                }
            string Top(System.Collections.Generic.Dictionary<string, int> d) => string.Join(", ", System.Linq.Enumerable.Take(
                System.Linq.Enumerable.Select(System.Linq.Enumerable.OrderByDescending(d, kv => kv.Value), kv => $"{kv.Key} {kv.Value}"), 6));
            return string.Format(CultureInfo.InvariantCulture,
                "road QA {0} m square: {1} road columns ({2} generated, {3} under water, {14} worn on purpose), right surface {4} ({5:0.#}%), wrong: [{6}]; something standing on {7} [{8}]; rails {9}; bridge columns {10} (deck missing {11}); tunnel columns {12} (blocked {13})",
                n, inside, generated, water, right, 100.0 * right / Math.Max(1, generated - water - worn), Top(wrong), blocked, Top(blockers), rails, bridges, bridgeGaps, tunnels, tunnelBlocked, worn);
        }

        public static string Credits(RealWorldSystem rw)
        {
            var sb = new System.Text.StringBuilder();
            sb.Append("Real World map data: terrain from USGS 3DEP; the sea floor from the NOAA NCEI U.S. Coastal Relief Model; streams, rivers and lakes from USGS NHDPlus High Resolution; ponds and wetlands from the USFWS National Wetlands Inventory");
            if (rw.Vegetation != null) sb.Append("; vegetation from LANDFIRE (USGS and USDA Forest Service)");
            sb.Append(" (all public domain).");
            sb.Append(RealWorld.ClimateRules.RealClimate.CreditSentence);
            var p = rw.Params;
            if (p != null && (p.Roads || p.Railways || p.Ruins))
            {
                var parts = new System.Collections.Generic.List<string>();
                if (p.Roads) parts.Add("roads");
                if (p.Railways) parts.Add("railways");
                if (p.Ruins) parts.Add("building outlines (for the ruins)");
                string what = string.Join(", ", parts);
                what = char.ToUpperInvariant(what[0]) + what.Substring(1);
                string attr = rw.Model?.Roads?.Attribution ?? rw.Buildings?.Attribution ?? "© OpenStreetMap contributors";
                // (the buildings file may also carry Microsoft's footprints: its own attribution names both)
                if (p.Ruins && rw.Buildings?.Attribution is string ba && ba.Contains("Microsoft") && !attr.Contains("Microsoft"))
                    attr += "; building outlines where OpenStreetMap has none: © Microsoft (US Building Footprints)";
                sb.Append($" {what}: {attr}, under the Open Database Licence 1.0 (openstreetmap.org/copyright).");
            }
            if (rw.Surface != null)
                sb.Append(" Beach sand and bare coastal rock: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium (CC BY 4.0).");
            if (rw.Geology != null)
                sb.Append(" Geology: Oregon Department of Geology and Mineral Industries (DOGAMI), Oregon Geologic Data Compilation, release 7 (OGDC-7; Franczyk, Madin, Duda and McClaughry 2020) in Oregon; U.S. Geological Survey, State Geologic Map Compilation (Horton et al. 2017) elsewhere; rasterized and classified to game rock by Real World; not endorsed by DOGAMI or the USGS.");
            if (rw.Soil != null)
                sb.Append(" Soil: USDA Natural Resources Conservation Service, U.S. General Soil Map (STATSGO2).");
            if (rw.Fire != null)
                sb.Append(" Past fires: LANDFIRE Annual Disturbance 1999-2025 (USGS/USDA Forest Service) with Monitoring Trends in Burn Severity (MTBS) severities, and the MTBS burn severity mosaics 1984-1998 (USGS/USDA Forest Service, doi:10.5066/P9NETC0T).");
            var cov = rw.Model?.Cells?.ReadCoverage();
            if (rw.Model?.Detail != null)
                sb.Append(" Fine terrain on cliffs, canyons, craters and the coast: lidar from USGS 3DEP and NOAA Digital Coast (collected by USGS, NOAA, USACE/JALBTCX, the USDA Forest Service, DOGAMI and the Oregon Lidar Consortium; public domain).");
            if (cov?["lakeBathymetry"] is Newtonsoft.Json.Linq.JArray lakes)
                foreach (var l in lakes)
                    if ((string)l["citation"] is string cite) sb.Append($" {(string)l["name"] ?? "Lake"} floor: {cite}.");
            return sb.ToString();
        }

        /// <summary>Debug for /rw slabscan: the block at the terrain height and the block over it, counted over the loaded columns around (cx, cz).</summary>
        static string SlabScan(ICoreServerAPI api, int cx, int cz)
        {
            var ba = api.World.BlockAccessor;
            var counts = new System.Collections.Generic.Dictionary<string, (int n, string sample)>();
            string stackAt = null;
            var pos = new BlockPos(0, 0, 0, 0);
            for (int x = cx - 64; x <= cx + 64; x++)
                for (int z = cz - 64; z <= cz + 64; z++)
                {
                    var mc = api.WorldManager.GetMapChunk(x >> 5, z >> 5);
                    if (mc == null) continue;
                    int i2 = (z & 31) * 32 + (x & 31);
                    int ty = mc.WorldGenTerrainHeightMap[i2], ry = mc.RainHeightMap[i2];
                    pos.X = x; pos.Z = z;
                    pos.Y = ty; var b0 = ba.GetBlock(pos, BlockLayersAccess.Solid);
                    pos.Y = ty + 1; var b1 = ba.GetBlock(pos, BlockLayersAccess.Solid);
                    if (b0 == null || b1 == null) continue;
                    string key = b0.Code.ToShortString() + " + " + b1.Code.ToShortString() + (ry != ty ? " (rain " + (ry - ty) + ")" : "");
                    counts.TryGetValue(key, out var v);
                    counts[key] = (v.n + 1, v.sample ?? (x + "," + z));
                    if (stackAt == null && b1.Code.Path.Contains("slab") && b1.Code.Path.StartsWith("sand"))
                    {
                        var sb2 = new System.Text.StringBuilder("stack at " + x + "," + z + " (terrain " + ty + ", rain " + ry + "):");
                        for (int y = ty - 3; y <= ty + 2; y++) { pos.Y = y; var b = ba.GetBlock(pos, BlockLayersAccess.Solid); sb2.Append(" " + y + ":" + b?.Code.ToShortString()); }
                        stackAt = sb2.ToString();
                    }
                }
            var lines = new System.Collections.Generic.List<string>();
            foreach (var kv in counts) lines.Add(kv.Value.n + " x " + kv.Key + " e.g. " + kv.Value.sample);
            lines.Sort(StringComparer.Ordinal);
            return "slabscan around " + cx + "," + cz + ": " + string.Join("; ", lines) + (stackAt != null ? " | " + stackAt : " | no sand slab column");
        }

        /// <summary>The model's column at a block and, where the chunk is loaded, its blocks and fluids from below the ground
        /// to above the water; <paramref name="full"/>: from y 1 to a few blocks over the highest of the model's ground, its
        /// water and the generated world's terrain and rain heights, runs of the same block as one entry (y0-y1:block).</summary>
        static string ColumnReport(ICoreServerAPI api, RealWorldSystem rw, int x, int z, bool full = false)
        {
            var near = new Terrain.WaterSet();
            rw.Model.Lines?.Candidates(x - 2, z - 2, x + 2, z + 2, near);
            var wide = new Terrain.WaterSet();
            if (rw.Model.Lines != null)
                rw.Model.Lines.ArtificialCandidates(x - 200, z - 200, x + 200, z + 200, new Terrain.WaterSet(), wide);
            var roads = new Terrain.RoadSet();
            rw.Model.Roads?.Candidates(x - 2, z - 2, x + 2, z + 2, roads);
            var c = rw.Model.ColumnAt(x + 0.5, z + 0.5, near, roads, wide);
            rw.Model.ToGeo(x + 0.5, z + 0.5, out double colLat, out double colLon);
            var sb = new System.Text.StringBuilder($"column {x},{z} (region {rw.Regions.LabelOf(rw.Regions.Owner(colLat, colLon))}): top {c.Top}{(c.Half ? " +slab" : "")}, water top {c.WaterTop}{(c.WaterHalf ? " (half)" : "")}, flow {c.Flow}, salt {c.Salt}, basin {rw.Model.InBasinGeo(colLat, colLon)}, road {c.Road}, dry wash {c.Wash}, vegetation {VegetationLine(rw, x, z)}, surface {(rw.Surface == null ? "none baked" : rw.Surface.NameOf(rw.Surface.ClassAt(x + 0.5, z + 0.5)))}, rock {(rw.Geology == null ? "none baked" : rw.Geology.NameOf(rw.RockPass?.At(x, z) ?? rw.Geology.ClassAt(x + 0.5, z + 0.5)))}. World:");
            var ba = api.World.BlockAccessor;
            var pos = new BlockPos(x, 0, z, 0);
            int hi = Math.Max(c.Top, c.WaterTop) + 4;
            // the chunk is not generated (or not loaded): the block accessor would answer air
            var mc = api.WorldManager.GetMapChunk(x >> 5, z >> 5);
            if (mc == null) return sb.Append(" (not loaded)").ToString();
            if (!full)
            {
                for (int y = c.Top - 1; y <= hi; y++)
                {
                    pos.Y = y;
                    var b = ba.GetBlock(pos, BlockLayersAccess.Solid);
                    var f = ba.GetBlock(pos, BlockLayersAccess.Fluid);
                    if (b == null) { sb.Append(" (not loaded)"); break; }
                    sb.Append($" {y}:{BlockName(b, f)}");
                }
                return sb.ToString();
            }
            int i2 = (z & 31) * 32 + (x & 31);
            int terrainY = mc.WorldGenTerrainHeightMap?[i2] ?? 0, rainY = mc.RainHeightMap?[i2] ?? 0;
            sb.Append($" terrain height {terrainY}, rain height {rainY}:");
            hi = Math.Min(Math.Max(hi, Math.Max(terrainY, rainY) + 4), api.WorldManager.MapSizeY - 1);
            string run = null;
            int from = 1;
            for (int y = 1; y <= hi + 1; y++)
            {
                string name = null;
                if (y <= hi)
                {
                    pos.Y = y;
                    var b = ba.GetBlock(pos, BlockLayersAccess.Solid);
                    if (b == null) { sb.Append(" (not loaded)"); break; }
                    name = BlockName(b, ba.GetBlock(pos, BlockLayersAccess.Fluid));
                }
                if (name == run) continue;
                if (run != null) sb.Append(from == y - 1 ? $" {from}:{run}" : $" {from}-{y - 1}:{run}");
                run = name; from = y;
            }
            return sb.ToString();
        }

        static string BlockName(Block b, Block fluid) =>
            (b.Id == 0 ? "air" : b.Code.ToShortString()) + (fluid != null && fluid.Id != 0 ? "+" + fluid.Code.ToShortString() : "");

        /// <summary>The vegetation class at a block (id and name), for /rw column.</summary>
        static string VegetationLine(RealWorldSystem rw, int x, int z)
        {
            if (rw.Vegetation == null) return "none baked";
            int id = rw.Vegetation.ClassAt(x + 0.5, z + 0.5);
            return $"{id} {rw.Vegetation.NameOf(id)}";
        }

        internal static string Stats(RealWorldSystem rw)
        {
            var t = rw.Terrain;
            double ms = t == null || t.Columns == 0 ? 0 : t.Ticks * 1000.0 / Stopwatch.Frequency / t.Columns;
            using var proc = Process.GetCurrentProcess();
            string roads = rw.Model?.Roads == null ? "" : $" | roads: {rw.RoadPass?.Columns ?? 0} road columns surfaced";
            if (rw.Buildings != null) roads += $" | ruins: {rw.Ruins?.Columns ?? 0} columns ({rw.Ruins?.Walls ?? 0} wall, {rw.Ruins?.Chimneys ?? 0} chimneys)";
            if (rw.RuinLoot is Worldgen.RuinLoot loot) roads += $" | ruin loot: {loot.Vessels} vessels, {loot.Chests} chests, {loot.Stashes} chests for other mods' loot: {loot.Mods.Describe()}";
            roads += $" | water: {t?.RapidColumns ?? 0} white-water and {t?.FallColumns ?? 0} waterfall columns | slabs: {rw.Slabs?.Placed ?? 0} ({rw.Slabs?.Lifted ?? 0} with plants lifted onto them)";
            return FormattableString.Invariant($"terrain: {t?.Columns ?? 0} columns, {ms:0.00} ms each{roads}{(rw.Features == null ? "" : " | features " + rw.Features.Describe())} | managed heap {GC.GetTotalMemory(false) / 1048576} MB, working set {proc.WorkingSet64 / 1048576} MB");
        }

        static TextCommandResult Pregen(ICoreServerAPI api, RealWorldSystem rw, TextCommandCallingArgs args, int radius, double lat = double.NaN, double lon = double.NaN)
        {
            if (radius < 0 || radius > 64) return TextCommandResult.Error("Usage: /rw pregen [radius in chunks, 0 to 64] [lat lon]");
            if (double.IsNaN(lat) != double.IsNaN(lon)) return TextCommandResult.Error("Give both a latitude and a longitude, or neither: /rw pregen [radius] [lat lon]");
            var pos = args.Caller.Pos;
            var caller = args.Caller.Player as IServerPlayer;
            int cx, cz;
            if (!double.IsNaN(lat))
            {
                if (!ToWorld(api, rw, lat, lon, out double bx, out double bz, out var bad)) return bad;
                cx = (int)bx / 32; cz = (int)bz / 32;
            }
            else if (pos != null) { cx = (int)pos.X / 32; cz = (int)pos.Z / 32; }
            else { var sp = api.World.DefaultSpawnPosition; cx = (int)sp.X / 32; cz = (int)sp.Z / 32; }
            int chunksX = api.WorldManager.MapSizeX / 32, chunksZ = api.WorldManager.MapSizeZ / 32;
            int x0 = Math.Max(0, cx - radius), x1 = Math.Min(chunksX - 1, cx + radius), z0 = Math.Max(0, cz - radius), z1 = Math.Min(chunksZ - 1, cz + radius);
            int total = (x1 - x0 + 1) * (z1 - z0 + 1), done = 0;
            var sw = Stopwatch.StartNew();
            long cols0 = rw.Terrain?.Columns ?? 0, ticks0 = rw.Terrain?.Ticks ?? 0;
            for (int ccx = x0; ccx <= x1; ccx++)
            {
                for (int ccz = z0; ccz <= z1; ccz++)
                {
                    api.WorldManager.LoadChunkColumnPriority(ccx, ccz, new ChunkLoadOptions
                    {
                        KeepLoaded = false,
                        OnLoaded = () =>
                        {
                            int n = Interlocked.Increment(ref done);
                            if (n == total || n % 50 == 0)
                            {
                                long cols = (rw.Terrain?.Columns ?? 0) - cols0;
                                double terrainMs = ((rw.Terrain?.Ticks ?? 0) - ticks0) * 1000.0 / Stopwatch.Frequency;
                                string msg = FormattableString.Invariant($"Real World pregen: {n}/{total} columns loaded in {sw.Elapsed.TotalSeconds:0.0} s; {cols} new, terrain pass {terrainMs / Math.Max(1, cols):0.00} ms each. {Stats(rw)}");
                                if (n == total) Reply(api, caller, msg);
                                else api.Logger.Notification(msg);
                            }
                        },
                    });
                }
            }
            return TextCommandResult.Success($"Generating {total} chunk columns around chunk {cx},{cz}; progress goes to the log.");
        }

        static double Wsurf(RealWorldSystem rw, double x, double z)
        {
            rw.Model.ToGeo(x, z, out double lat, out double lon);
            return rw.Model.Cells.Sample("wsurf", lat, lon);
        }

        /// <summary>
        /// The water columns of a square, as the terrain pass makes them (chunk by chunk, with its candidates): how many there
        /// are, how many neighbouring pairs differ in level, and how many stand above all their water neighbours (bumps).
        /// </summary>
        static string WaterQa(RealWorldSystem rw, double cx, double cz, double sizeM)
        {
            int n = Math.Clamp((int)sizeM / 32 * 32, 64, 4096);
            int x0 = (int)cx - n / 2 & ~31, z0 = (int)cz - n / 2 & ~31;
            var top = new int[n * n];
            var near = new Terrain.WaterSet();
            for (int bz = 0; bz < n; bz += 32)
                for (int bx = 0; bx < n; bx += 32)
                {
                    if (rw.Model.Lines != null) rw.Model.Lines.Candidates(x0 + bx - 2, z0 + bz - 2, x0 + bx + 34, z0 + bz + 34, near);
                    else near.Clear();
                    for (int lz = 0; lz < 32; lz++)
                        for (int lx = 0; lx < 32; lx++)
                        {
                            var c = rw.Model.ColumnAt(x0 + bx + lx + 0.5, z0 + bz + lz + 0.5, near);
                            top[(bz + lz) * n + bx + lx] = c.WaterTop > c.Top ? c.WaterTop : -1;
                        }
                }
            long water = 0, pairs = 0, steps = 0, bigSteps = 0, bumps = 0;
            for (int r = 1; r < n - 1; r++)
                for (int c = 1; c < n - 1; c++)
                {
                    int t = top[r * n + c];
                    if (t < 0) continue;
                    water++;
                    int higherThan = 0, wn = 0;
                    foreach (int j in new[] { r * n + c + 1, (r + 1) * n + c, r * n + c - 1, (r - 1) * n + c })
                    {
                        int u = top[j];
                        if (u < 0) continue;
                        wn++;
                        if (u < t) higherThan++;
                        if (j > r * n + c) { pairs++; if (u != t) steps++; if (Math.Abs(u - t) > 1) bigSteps++; }
                    }
                    if (wn >= 2 && higherThan == wn) bumps++;
                }
            return string.Format(CultureInfo.InvariantCulture,
                "water QA {0} m square: {1} water columns, {2} of {3} neighbour pairs differ in level ({4:0.##}%), {5} by more than a block, {6} raised single columns ({7:0.###}%)",
                n, water, steps, pairs, 100.0 * steps / Math.Max(1, pairs), bigSteps, bumps, 100.0 * bumps / Math.Max(1, water));
        }

        /// <summary>/rw map: one map is drawn at a time.</summary>
        static int mapping;

        /// <summary>The terrain model around a block as a PNG; runs on its own thread (the model is read by the worldgen threads
        /// the same way). <paramref name="cut"/>: the area was larger than 4096 pixels allow, and the file is named for what is drawn.</summary>
        static string RenderMap(RealWorldSystem rw, double x0, double z0, double sizeM, double mpp, out bool cut, out int n)
        {
            int want = (int)(sizeM / mpp);
            n = Math.Clamp(want, 16, 4096);
            cut = want > 4096;
            var h = new double[n * n];
            var sea = new bool[n * n];
            var near = new Terrain.WaterSet();
            double minH = double.MaxValue, maxH = double.MinValue;
            for (int r = 0; r < n; r++)
            {
                for (int c = 0; c < n; c++)
                {
                    double x = x0 + (c - n / 2) * mpp, z = z0 + (r - n / 2) * mpp;
                    double e = rw.Model.ElevationAt(x, z, out _);
                    h[r * n + c] = e;
                    sea[r * n + c] = e < rw.Params.SeaDatumM;
                    if (mpp <= 4 && rw.Model.Lines != null)
                    {
                        rw.Model.Lines.Candidates((int)x - 2, (int)z - 2, (int)x + 2, (int)z + 2, near);
                        var col = rw.Model.ColumnAt(x, z, near);
                        if (col.WaterTop > col.Top) sea[r * n + c] = true;
                    }
                    else if (!double.IsNaN(Wsurf(rw, x, z))) sea[r * n + c] = true;
                    if (e > maxH) maxH = e;
                    if (e < minH) minH = e;
                }
            }
            var rgb = new byte[n * n * 3];
            for (int r = 0; r < n; r++)
            {
                for (int c = 0; c < n; c++)
                {
                    int i = r * n + c;
                    double e = h[i];
                    double dzdx = (h[r * n + Math.Min(n - 1, c + 1)] - h[r * n + Math.Max(0, c - 1)]) / (2 * mpp);
                    double dzdy = (h[Math.Min(n - 1, r + 1) * n + c] - h[Math.Max(0, r - 1) * n + c]) / (2 * mpp);
                    double shade = Math.Clamp(0.6 + (-dzdx + dzdy) * 1.5, 0.15, 1.0);
                    byte R, G, B;
                    if (sea[i]) { R = 40; G = 80; B = (byte)Math.Clamp(200 + e, 90, 220); }
                    else
                    {
                        double t = Math.Clamp(e / Math.Max(1, maxH), 0, 1);
                        R = (byte)((90 + 130 * t) * shade); G = (byte)((140 + 60 * t) * shade); B = (byte)((70 + 120 * t) * shade);
                    }
                    rgb[i * 3] = R; rgb[i * 3 + 1] = G; rgb[i * 3 + 2] = B;
                }
            }
            string dir = Path.Combine(GamePaths.DataPath, "RealWorldMaps");
            Directory.CreateDirectory(dir);
            rw.Model.ToGeo(x0, z0, out double lat, out double lon);
            string file = Path.Combine(dir, FormattableString.Invariant($"map-{lat:0.0000}_{lon:0.0000}-{n * mpp / 1000:0.##}km.png"));
            Png.WriteRgb(file, n, n, rgb);
            return file;
        }
    }
}
