using System;
using System.Linq;
using System.Text;
using RealWorldAssets.Birds.Brain;
using RealWorldAssets.Birds.Integration;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Birds.Core
{
    /// <summary>/rw birds: spawn, list, near, clear, noise, reload, habitat. Needs controlserver except list/habitat.</summary>
    public static class BirdsCommands
    {
        public static void Register(ICoreServerAPI sapi)
        {
            var parsers = sapi.ChatCommands.Parsers;
            var rw = sapi.ChatCommands.Get("rw");
            if (rw == null) { sapi.Logger.Warning("Real World Asset Pack: Real World's /rw command was not found; no /rw birds."); return; }
            rw.BeginSubCommand("birds")
                .WithDescription("Wild birds: spawn and inspect them")
                .RequiresPrivilege(Privilege.chat)
                .BeginSubCommand("list")
                    .WithDescription("List the species")
                    .HandleWith(_ => TextCommandResult.Success(string.Join(", ", BirdsMod.Species.All.Select(s => s.Id + "(" + string.Join("/", s.Forms.Select(f => f.Code)) + ")"))))
                .EndSubCommand()
                .BeginSubCommand("spawn")
                    .WithDescription("Spawn birds near you: /rw birds spawn <species|random> [count] [perch|fly|soar|hunt|prey] [form]")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.Word("species"), parsers.OptionalInt("count", 1), parsers.OptionalWord("mode"), parsers.OptionalWord("form"))
                    .HandleWith(args => Spawn(sapi, args))
                .EndSubCommand()
                .BeginSubCommand("near")
                    .WithDescription("Birds within 48 m and what they are doing; with a species, only that species, within 160 m: /rw birds near [species]")
                    .RequiresPlayer()
                    .WithArgs(parsers.OptionalWord("species"))
                    .HandleWith(args => Near(args))
                .EndSubCommand()
                .BeginSubCommand("voices")
                    .WithDescription("How often birds sang and called since the last reset, and which were near enough to hear: /rw birds voices [reset]")
                    .RequiresPrivilege(Privilege.controlserver)
                    .WithArgs(parsers.OptionalWord("reset"))
                    .HandleWith(args =>
                    {
                        long now = sapi.World.ElapsedMilliseconds;
                        string msg = Brain.VoiceStats.Report(now);
                        if ((args[0] as string ?? "") == "reset") Brain.VoiceStats.Reset(now);
                        sapi.Logger.Notification(msg);
                        return TextCommandResult.Success(msg);
                    })
                .EndSubCommand()
                .BeginSubCommand("sky")
                    .WithDescription("Send a passing sky flock over you: /rw birds sky <species> [v|line|cloud|auto] [count] [drop] (drop = glide down onto water nearby)")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.Word("species"), parsers.OptionalWord("formation"), parsers.OptionalInt("count", 0), parsers.OptionalWord("drop"))
                    .HandleWith(args => Sky(args))
                .EndSubCommand()
                .BeginSubCommand("prey")
                    .WithDescription("Send the raptors (or just <species>) within 160 m after the nearest prey animal in view: /rw birds prey [species]")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.OptionalWord("species"))
                    .HandleWith(args =>
                    {
                        var pos = args.Caller.Entity.Pos.XYZ;
                        string only = (args[0] as string ?? "").ToLowerInvariant().Replace("-", "");
                        int n = 0;
                        foreach (var b in BirdsMod.Population.Live)
                            if (b.Alive && b.Brain?.Sp?.Prey != null && b.Pos.DistanceTo(pos) < 160 && (only.Length == 0 || b.Brain.Sp.Id == only) && b.Brain.ForcePrey()) n++;
                        return TextCommandResult.Success($"{n} raptors will go for the nearest prey in sight (needs prey animals in the open within their search distance)");
                    })
                .EndSubCommand()
                .BeginSubCommand("clear")
                    .WithDescription("Remove all birds within a radius (default 128)")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.OptionalInt("radius", 128))
                    .HandleWith(args =>
                    {
                        var pos = args.Caller.Entity.Pos.XYZ; int r = (int)args[0], n = 0;
                        int kept = 0;
                        foreach (var b in BirdsMod.Population.Live.ToList())
                        {
                            if (b.Pos.DistanceTo(pos) >= r) continue;
                            if (b.Brain != null && b.Brain.Captive) { kept++; continue; }   // the zoo's aviary birds stay
                            b.Die(EnumDespawnReason.Removed); n++;
                        }
                        return TextCommandResult.Success(kept > 0 ? $"removed {n} birds, left {kept} captive" : $"removed {n} birds");
                    })
                .EndSubCommand()
                .BeginSubCommand("kill")
                    .WithDescription("Kill the nearest bird within 48 m (to test corpses and harvesting)")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .HandleWith(args =>
                    {
                        var pos = args.Caller.Entity.Pos.XYZ;
                        var b = BirdsMod.Population.Live.Where(x => x.Alive && x.Pos.DistanceTo(pos) < 48).OrderBy(x => x.Pos.DistanceTo(pos)).FirstOrDefault();
                        if (b == null) return TextCommandResult.Error("no bird within 48 m");
                        b.Die(EnumDespawnReason.Death);
                        return TextCommandResult.Success($"killed a {b.Code.Path} {b.Pos.DistanceTo(pos):0} m away");
                    })
                .EndSubCommand()
                .BeginSubCommand("noise")
                    .WithDescription("Test a gunshot-like noise at your position: /rw birds noise [radius]")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.OptionalInt("radius", 64))
                    .HandleWith(args => TextCommandResult.Success($"{ArsenalNoise.Flush(args.Caller.Entity.Pos.XYZ, (int)args[0], "shot", false)} birds flushed"))
                .EndSubCommand()
                .BeginSubCommand("arena")
                    .WithDescription("Build a test woodland with a pond around you (scratch worlds only)")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.OptionalWord("confirm"))
                    .HandleWith(args =>
                    {
                        if ((args[0] as string) != "confirm")
                            return TextCommandResult.Success("This rewrites about 85 x 85 blocks around you (ground, trees and a pond) and cannot be undone. Run '/rw birds arena confirm' to do it.");
                        var pond = SoakTest.Arena(sapi, args.Caller.Entity.Pos.XYZ);
                        return TextCommandResult.Success($"arena built; pond at {pond.AsBlockPos}");
                    })
                .EndSubCommand()
                .BeginSubCommand("pose")
                    .WithDescription("Place one bird, frozen, for screenshots: /rw birds pose <species> [form] [anim] [height] [dist] [yawdeg|side] [bankdeg] [pitchdeg]")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.Word("species"), parsers.OptionalWord("form"), parsers.OptionalWord("anim"), parsers.OptionalDouble("height", 0),
                              parsers.OptionalDouble("dist", 3), parsers.OptionalWord("yaw"), parsers.OptionalDouble("bank", 0), parsers.OptionalDouble("pitch", 0))
                    .HandleWith(args => Pose(sapi, args))
                .EndSubCommand()
                .BeginSubCommand("lineup")
                    .WithDescription("Every species and form in a row in front of you, frozen, side-on: /rw birds lineup [anim] [height] [all|small|large|<species>]")
                    .RequiresPrivilege(Privilege.controlserver).RequiresPlayer()
                    .WithArgs(parsers.OptionalWord("anim"), parsers.OptionalDouble("height", 0), parsers.OptionalWord("group"))
                    .HandleWith(args => Lineup(sapi, args))
                .EndSubCommand()
                .BeginSubCommand("habitat")
                    .WithDescription("Habitat here and the species that fit")
                    .RequiresPlayer()
                    .HandleWith(args =>
                    {
                        var h = Habitat.Sample(sapi.World, args.Caller.Entity.Pos.XYZ);
                        var fits = BirdsMod.Species.All.Select(s => (s, w: Habitat.Score(s, h))).Where(x => x.w > 0).OrderByDescending(x => x.w)
                                     .Select(x => $"{x.s.Id} {x.w:0.00}");
                        return TextCommandResult.Success(h + "\n" + string.Join(", ", fits));
                    })
                .EndSubCommand()
                .BeginSubCommand("reload")
                    .WithDescription("Reload ModConfig/realworldassets-birds.json")
                    .RequiresPrivilege(Privilege.controlserver)
                    .HandleWith(_ =>
                    {
                        var cfg = BirdsConfig.Load(sapi, keepOnError: true);
                        if (cfg == null) return TextCommandResult.Error("birds config could not be read; the running one is kept (see the server log)");
                        BirdsConfig.Current = cfg;
                        return TextCommandResult.Success("birds config reloaded");
                    })
                .EndSubCommand()
            .EndSubCommand();
        }

        static TextCommandResult Spawn(ICoreServerAPI sapi, TextCommandCallingArgs args)
        {
            string id = (args[0] as string ?? "").ToLowerInvariant().Replace("-", "");
            int count = Math.Clamp((int)args[1], 1, 50);
            string mode = args[2] as string;
            string form = args[3] as string;
            var pos = args.Caller.Entity.Pos.XYZ;
            SpeciesDef sp = id == "random" ? BirdsMod.Species.All[sapi.World.Rand.Next(BirdsMod.Species.All.Count)] : BirdsMod.Species.Get(id);
            if (sp == null) return TextCommandResult.Error("unknown species; /rw birds list");
            if (mode != null && mode != "perch" && mode != "fly" && mode != "soar" && mode != "hunt" && mode != "prey") return TextCommandResult.Error("mode: perch, fly, soar, hunt or prey");
            if (mode == "prey" && sp.Prey == null) return TextCommandResult.Error(sp.Id + " does not hunt animals");
            if (mode == "hunt" && sp.Dive == null) return TextCommandResult.Error(sp.Id + " does not hunt by diving");
            // a few blocks in front of the player so you can watch them
            double yaw = args.Caller.Entity.Pos.Yaw;
            var spot = pos.AddCopy(Math.Sin(yaw) * 8, 0, Math.Cos(yaw) * 8);
            var h = Habitat.Sample(sapi.World, spot);
            // a group is the species' own group size (capped by what is left of count): spawn groups until count birds exist
            int made = 0;
            for (int tries = 0; made < count && tries < count + 2; tries++)
            {
                int got = BirdsMod.Population.SpawnGroup(sp, spot, h, count - made, mode == "prey" ? "perch" : mode ?? "perch", form);
                if (got == 0 && mode == null) got = BirdsMod.Population.SpawnGroup(sp, spot, h, count - made, "fly", form);
                if (got == 0) break;
                made += got;
            }
            if (mode == "prey") foreach (var b in BirdsMod.Population.Live) if (b.Brain?.Sp == sp && b.Alive && b.Pos.DistanceTo(spot) < 30) b.Brain.ForcePrey();
            return made > 0 ? TextCommandResult.Success($"spawned {made} {sp.Id}") : TextCommandResult.Error("no suitable spot nearby (try mode fly)");
        }

        /// <summary>Ground (or water) surface under a point, searching from 3 blocks above down to 8 below.</summary>
        static double Surface(ICoreServerAPI sapi, double x, double y, double z)
        {
            double s = Terrain.SurfaceBelow(sapi.World.BlockAccessor, x, y + 3, z, 11, water: true);
            return double.IsNaN(s) ? y : s;
        }

        static TextCommandResult Pose(ICoreServerAPI sapi, TextCommandCallingArgs args)
        {
            var sp = BirdsMod.Species.Get((args[0] as string ?? "").ToLowerInvariant().Replace("-", ""));
            if (sp == null) return TextCommandResult.Error("unknown species; /rw birds list");
            string form = args[1] as string; if (form == "-" || form == "*") form = null;
            string anim = args[2] as string ?? "idle";
            double height = (double)args[3], dist = (double)args[4];
            string yawArg = args[5] as string ?? "side";
            var pe = args.Caller.Entity;
            double look = pe.Pos.Yaw;
            double x = pe.Pos.X + Math.Sin(look) * dist, z = pe.Pos.Z + Math.Cos(look) * dist;
            double y = Surface(sapi, x, pe.Pos.Y, z) + height;
            // "side": the bird's left side faces the player (it faces to the player's right)
            float yaw;
            if (yawArg == "side") yaw = (float)(look - Math.PI / 2);
            else if (yawArg == "away") yaw = (float)look;
            else if (yawArg == "toward") yaw = (float)(look + Math.PI);
            else if (double.TryParse(yawArg, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out double deg))
                yaw = (float)(deg * GameMath.DEG2RAD);
            else return TextCommandResult.Error("yaw: side, away, toward or degrees");
            var bird = BirdsMod.Population.CreateBird(sp, form);
            if (bird == null) return TextCommandResult.Error("no such form; /rw birds list");
            bird.Pos.SetPos(x, y, z);
            sapi.World.SpawnEntity(bird);
            bird.Brain?.Pose(new Vec3d(x, y, z), yaw, anim, AnimSpeed(sp, anim), (float)((double)args[6] * GameMath.DEG2RAD), (float)((double)args[7] * GameMath.DEG2RAD));
            return TextCommandResult.Success($"posed {bird.Code.Path} ({anim}) at {x:0.0},{y:0.0},{z:0.0}");
        }

        static float AnimSpeed(SpeciesDef sp, string anim) => anim == "flap" ? (float)sp.Flight.FlapHz : anim == "hover" ? (float)(sp.Flight.FlapHz / 4) : 1f;

        static TextCommandResult Lineup(ICoreServerAPI sapi, TextCommandCallingArgs args)
        {
            string anim = args[0] as string ?? "idle";
            double height = (double)args[1];
            string group = (args[2] as string ?? "all").ToLowerInvariant().Replace("-", "");
            var list = BirdsMod.Species.All.Where(s => group == "all" || (group == "small" && s.LengthM < 0.3) || (group == "large" && s.LengthM >= 0.3) || s.Id == group)
                                           .OrderBy(s => s.LengthM).ToList();
            if (list.Count == 0) return TextCommandResult.Error("group: all, small, large or a species id");
            var pe = args.Caller.Entity;
            double look = pe.Pos.Yaw;
            // the row runs to the player's right, 4 blocks ahead; each bird faces along the row (side-on to the player)
            double rx = Math.Sin(look - Math.PI / 2), rz = Math.Cos(look - Math.PI / 2);
            double cx = pe.Pos.X + Math.Sin(look) * 4, cz = pe.Pos.Z + Math.Cos(look) * 4;
            double along = 0; int n = 0;
            foreach (var sp in list)
                foreach (var f in sp.Forms)
                {
                    var bird = BirdsMod.Population.CreateBird(sp, f.Code);
                    if (bird == null) continue;
                    // Properties is only set when the entity is spawned: read the hitbox from its type
                    var et = sapi.World.GetEntityType(bird.Code);
                    double w = Math.Max(0.5, et?.CollisionBoxSize.X ?? 0.5) + 0.4;
                    along += w / 2;
                    double x = cx + rx * along, z = cz + rz * along;
                    double y = Surface(sapi, x, pe.Pos.Y, z) + height;
                    bird.Pos.SetPos(x, y, z);
                    sapi.World.SpawnEntity(bird);
                    bird.Brain?.Pose(new Vec3d(x, y, z), (float)(look - Math.PI / 2), anim, AnimSpeed(sp, anim), 0, 0);
                    along += w / 2; n++;
                }
            // the vanilla bird models at the end of the row, for scale and style
            var refs = group == "small" ? new[] { "treesparrow" } : group == "large" ? new[] { "hawk", "hen" } : group == "all" ? new[] { "treesparrow", "hawk", "hen" } : new string[0];
            foreach (var r in refs)
            {
                var type = sapi.World.GetEntityType(new AssetLocation(BirdsMod.Domain, "vanillaref-" + r));
                if (type == null) continue;
                var e = sapi.World.ClassRegistry.CreateEntity(type);
                along += 0.8;
                double x = cx + rx * along, z = cz + rz * along;
                e.Pos.SetPos(x, Surface(sapi, x, pe.Pos.Y, z) + height, z);
                // the vanilla models face -X like ours: same yaw keeps them side-on (only in builds made with build.ps1 -DevRefs)
                e.Pos.Yaw = (float)(look - Math.PI / 2);
                sapi.World.SpawnEntity(e);
                along += 0.8; n++;
            }
            return TextCommandResult.Success($"lineup: {n} models over {along:0.0} m to your right");
        }

        static TextCommandResult Sky(TextCommandCallingArgs args)
        {
            string id = (args[0] as string ?? "").ToLowerInvariant().Replace("-", "");
            var sp = BirdsMod.Species.Get(id);
            if (sp == null) return TextCommandResult.Error("unknown species; /rw birds list");
            string form = (args[1] as string)?.ToLowerInvariant();
            if (form == "auto" || form == "-") form = null;
            bool drop = (args[3] as string) == "drop";
            if (BirdsMod.Sky == null) return TextCommandResult.Error("sky flocks are not running");
            var fl = BirdsMod.Sky.SpawnTest(sp, form, (int)args[2], args.Caller.Entity as EntityPlayer, drop, out string error);
            if (fl == null) return TextCommandResult.Error(error ?? "no flock");
            return TextCommandResult.Success($"sky flock f{fl.Id}: {fl.Members.Count} {sp.Id} in {fl.Formation} formation, y={fl.Y:0}{(drop ? ", gliding down to water" : "")}");
        }

        static TextCommandResult Near(TextCommandCallingArgs args)
        {
            var pos = args.Caller.Entity.Pos.XYZ;
            string only = (args[0] as string ?? "").ToLowerInvariant().Replace("-", "");
            double r = only.Length == 0 ? 48 : 160;
            var sb = new StringBuilder();
            sb.Append(BirdsMod.Sky?.DescribeNear(pos, 160, only) ?? "");   // passing sky flocks: one line each
            foreach (var b in BirdsMod.Population.Live.Where(b => b.Pos.DistanceTo(pos) < r && (only.Length == 0 || b.Brain?.Sp?.Id == only) && b.Brain?.IsTransit != true).OrderBy(b => b.Pos.DistanceTo(pos)).Take(30))
                sb.AppendLine($"{b.Code.Path} {b.Pos.DistanceTo(pos):0}m {b.Brain?.DebugState()}");
            return TextCommandResult.Success(sb.Length == 0 ? $"no {(only.Length == 0 ? "birds" : only)} within {r:0} m" : sb.ToString());
        }
    }
}
