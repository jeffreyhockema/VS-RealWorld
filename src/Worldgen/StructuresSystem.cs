using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using RealWorld.Data;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Vanilla's story locations, trader camps and ruins on real ground, in Real World worlds (docs/GAMEPLAY.md,
    /// "Structures and spawn"): <see cref="StorySites"/>, <see cref="TraderPlacement"/>, the story pads in the terrain
    /// pass, and the /rwstruct test command. Runs after <see cref="RealWorldSystem"/> (which loads the model, roads and
    /// building outlines), so the pads are cut after the roads and ruins of the same pass.
    /// </summary>
    public class StructuresSystem : ModSystem
    {
        ICoreServerAPI sapi;
        RealWorldSystem rw;
        SiteCheck check;

        public override double ExecuteOrder() => 0.71;

        public override bool ShouldLoad(EnumAppSide forSide) => forSide == EnumAppSide.Server;

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            rw = api.ModLoader.GetModSystem<RealWorldSystem>();
            if (rw == null || !rw.Active || rw.Model == null) return;
            check = new SiteCheck(rw.Model, rw.Buildings);
            StorySites.Enable(api, rw, check);
            TraderPlacement.Enable(api, check);
            api.Event.ChunkColumnGeneration(r => StorySites.ApplyPads(r), EnumWorldGenPass.Terrain, "standard");
            RegisterCommands(api);
        }

        public override void Dispose()
        {
            if (sapi == null) return;
            StorySites.Disable();
            TraderPlacement.Disable();
        }

        // ------------------------------------------------------------------ /rwstruct

        void RegisterCommands(ICoreServerAPI api)
        {
            var p = api.ChatCommands.Parsers;
            api.ChatCommands.Create("rwstruct")
                .WithDescription("Real World: vanilla's story locations, trader camps, ruins and the spawn on real ground (test tools)")
                .RequiresPrivilege(Privilege.controlserver)
                .BeginSubCommand("story")
                    .WithDescription("Where each story location went, and why")
                    .HandleWith(args => TextCommandResult.Success(StoryReport(args.Caller.Pos)))
                .EndSubCommand()
                .BeginSubCommand("view")
                    .WithDescription("Teleport to look at a story location from outside: /rwstruct view <code> [metres south of its footprint] [metres up]; then look north")
                    .WithArgs(p.Word("code"), p.OptionalDouble("dist", 40), p.OptionalDouble("up", 0))
                    .HandleWith(args => View(args, (string)args[0], (double)args[1], (double)args[2]))
                .EndSubCommand()
                .BeginSubCommand("traders")
                    .WithDescription("Trader camps generated within a radius (blocks) of you: count, density and the nearest")
                    .WithArgs(p.OptionalInt("radius", 4000))
                    .HandleWith(args => TextCommandResult.Success(Traders(args.Caller.Pos, (int)args[0])))
                .EndSubCommand()
                .BeginSubCommand("tptrader")
                    .WithDescription("Teleport to look at the nth nearest generated trader camp: /rwstruct tptrader [n] [metres south] [metres up]")
                    .WithArgs(p.OptionalInt("n", 1), p.OptionalDouble("dist", 16), p.OptionalDouble("up", 0))
                    .HandleWith(args => TpTrader(args, (int)args[0], (double)args[1], (double)args[2]))
                .EndSubCommand()
                .BeginSubCommand("structures")
                    .WithDescription("Vanilla structures generated within a radius of you, by kind, and whether the surface ones sit on the ground")
                    .WithArgs(p.OptionalInt("radius", 2000))
                    .HandleWith(args => TextCommandResult.Success(Structures(args.Caller.Pos, (int)args[0])))
                .EndSubCommand()
                .BeginSubCommand("spawn")
                    .WithDescription("How this world's spawn was picked")
                    .HandleWith(args => TextCommandResult.Success(rw.SpawnPick == null ? "This world's spawn was picked before this session." : "Spawn " + rw.SpawnPick))
                .EndSubCommand()
                .BeginSubCommand("spawnpick")
                    .WithDescription("Run the spawn picker for another seed (this world's map and settings) and report it: /rwstruct spawnpick <seed> [tp]")
                    .WithArgs(p.Int("seed"), p.OptionalWord("tp"))
                    .HandleWith(args => SpawnPick(args, (int)args[0], (string)args[1] == "tp"))
                .EndSubCommand()
                .BeginSubCommand("stats")
                    .WithDescription("Trader camp placement counts this session")
                    .HandleWith(args => TextCommandResult.Success(TraderPlacement.Stats()))
                .EndSubCommand();
        }

        string StoryReport(Vec3d pos)
        {
            var sites = StorySites.Sites;
            if (sites.Count == 0) return "No story locations placed by Real World in this world (lore off, a world made before, or none had room: the server log says why).";
            var sp = sapi.World.DefaultSpawnPosition;
            var sb = new StringBuilder();
            foreach (var s in sites)
            {
                double dx = s.CX - sp.X, dz = s.CZ - sp.Z;
                sb.Append(FormattableString.Invariant($"{s.Code}: {Math.Sqrt(dx * dx + dz * dz) / 1000:0.0} km {Places.Compass(dx, dz)} of the spawn; {StorySites.Describe(s)}\n"));
            }
            return sb.ToString().TrimEnd();
        }

        TextCommandResult View(TextCommandCallingArgs args, string code, double dist, double up)
        {
            if (args.Caller.Player is not IServerPlayer plr) return TextCommandResult.Error("Players only.");
            var s = StorySites.Sites.FirstOrDefault(x => x.Code == code);
            if (s == null) return TextCommandResult.Error("No such story location: " + string.Join(", ", StorySites.Sites.Select(x => x.Code)));
            double x, z;
            if (s.Pad) { x = s.CX + 0.5; z = s.Z1 + Math.Max(1, dist) + 0.5; }
            else { x = s.EX + 0.5; z = s.EZ + Math.Max(1, dist) + 0.5; }
            return Teleport(plr, x, z, up, FormattableString.Invariant($"{code}: looking north at it from {dist:0} m south, {up:0} m up"));
        }

        TextCommandResult Teleport(IServerPlayer plr, double x, double z, double up, string what)
        {
            int ground = Ground((int)x, (int)z);
            double y = Math.Min(ground + 1 + Math.Max(0, up), sapi.WorldManager.MapSizeY - 2);
            if (up > 3 && plr.WorldData.CurrentGameMode is EnumGameMode.Creative or EnumGameMode.Spectator && !plr.WorldData.FreeMove)
            {
                plr.WorldData.FreeMove = true;
                plr.BroadcastPlayerData(false);
            }
            plr.Entity.TeleportToDouble(x, y, z);
            return TextCommandResult.Success(string.Format(CultureInfo.InvariantCulture, "{0} (at {1:0}, {2:0}, {3:0}, ground {4})", what, x, y, z, ground));
        }

        /// <summary>The ground at a column: the generated one where loaded, else the model's.</summary>
        int Ground(int x, int z)
        {
            var mc = sapi.WorldManager.GetMapChunk(x / 32, z / 32);
            if (mc != null) return mc.WorldGenTerrainHeightMap[(z % 32) * 32 + x % 32];
            return rw.Model.TopY(x + 0.5, z + 0.5);
        }

        List<GeneratedStructure> StructuresNear(Vec3d pos, int radius, System.Func<GeneratedStructure, bool> filter)
        {
            var list = new List<GeneratedStructure>();
            int rs = sapi.WorldManager.RegionSize;
            int rx0 = Math.Max(0, (int)(pos.X - radius) / rs), rx1 = (int)(pos.X + radius) / rs;
            int rz0 = Math.Max(0, (int)(pos.Z - radius) / rs), rz1 = (int)(pos.Z + radius) / rs;
            for (int rx = rx0; rx <= rx1; rx++)
                for (int rz = rz0; rz <= rz1; rz++)
                {
                    var region = sapi.World.BlockAccessor.GetMapRegion(rx, rz);
                    if (region?.GeneratedStructures == null) continue;
                    foreach (var g in region.GeneratedStructures)
                    {
                        double dx = g.Location.Center.X - pos.X, dz = g.Location.Center.Z - pos.Z;
                        if (dx * dx + dz * dz <= (double)radius * radius && filter(g)) list.Add(g);
                    }
                }
            return list.OrderBy(g => Dist(g, pos)).ToList();
        }

        static double Dist(GeneratedStructure g, Vec3d pos)
        {
            double dx = g.Location.Center.X - pos.X, dz = g.Location.Center.Z - pos.Z;
            return Math.Sqrt(dx * dx + dz * dz);
        }

        /// <summary>The share of chunk columns within a radius that are generated, and their area (km²).</summary>
        double GeneratedKm2(Vec3d pos, int radius)
        {
            int c0x = (int)(pos.X - radius) / 32, c1x = (int)(pos.X + radius) / 32, c0z = (int)(pos.Z - radius) / 32, c1z = (int)(pos.Z + radius) / 32;
            long n = 0;
            for (int cx = c0x; cx <= c1x; cx++)
                for (int cz = c0z; cz <= c1z; cz++)
                {
                    double dx = cx * 32 + 16 - pos.X, dz = cz * 32 + 16 - pos.Z;
                    if (dx * dx + dz * dz > (double)radius * radius) continue;
                    if (sapi.WorldManager.GetMapChunk(cx, cz) != null) n++;
                }
            return n * 1024 / 1e6;
        }

        string Traders(Vec3d pos, int radius)
        {
            if (pos == null) return "No position.";
            var list = StructuresNear(pos, radius, g => g.Group == "trader");
            double km2 = GeneratedKm2(pos, radius);
            var sb = new StringBuilder(FormattableString.Invariant($"{list.Count} trader camps within {radius} blocks ({km2:0.00} km² generated there: {(km2 > 0 ? list.Count / km2 : 0):0.00} per km²). "));
            sb.Append(string.Join("; ", list.Take(12).Select(g =>
            {
                double dx = g.Location.Center.X - pos.X, dz = g.Location.Center.Z - pos.Z;
                int ground = Ground(g.Location.Center.X, g.Location.Center.Z);
                return FormattableString.Invariant($"{g.Code.Split('/').Last()} {Math.Sqrt(dx * dx + dz * dz):0} m {Places.Compass(dx, dz)} ({g.Location.Center.X}, {g.Location.Center.Z}; y {g.Location.Y1}, ground {ground}, {Near(g)})");
            })));
            sb.Append(". ").Append(TraderPlacement.Stats());
            return sb.ToString();
        }

        string Near(GeneratedStructure g)
        {
            int cx = g.Location.Center.X, cz = g.Location.Center.Z;
            double road = check.RoadDistance(cx, cz, 240), bld = check.BuildingDistance(cx, cz, 300);
            return $"road {(double.IsInfinity(road) ? "over 240" : road.ToString("0"))} m, buildings {(double.IsInfinity(bld) ? "over 300" : bld.ToString("0"))} m";
        }

        TextCommandResult TpTrader(TextCommandCallingArgs args, int n, double dist, double up)
        {
            if (args.Caller.Player is not IServerPlayer plr) return TextCommandResult.Error("Players only.");
            var list = StructuresNear(args.Caller.Pos, 6000, g => g.Group == "trader");
            if (list.Count == 0) return TextCommandResult.Error("No trader camp generated within 6 km.");
            var g = list[Math.Clamp(n, 1, list.Count) - 1];
            return Teleport(plr, g.Location.Center.X + 0.5, g.Location.Z2 + Math.Max(1, dist) + 0.5, up, FormattableString.Invariant($"trader camp {g.Code.Split('/').Last()}: looking north at it from {dist:0} m south, {up:0} m up; {Near(g)}"));
        }

        string Structures(Vec3d pos, int radius)
        {
            if (pos == null) return "No position.";
            var list = StructuresNear(pos, radius, g => true);
            var sb = new StringBuilder(FormattableString.Invariant($"{list.Count} structures within {radius} blocks ({GeneratedKm2(pos, radius):0.00} km² generated):"));
            foreach (var grp in list.GroupBy(g => Kind(g)).OrderByDescending(x => x.Count()))
            {
                int buried = 0, floating = 0, surface = 0;
                foreach (var g in grp)
                {
                    if (!IsSurface(g)) continue;
                    surface++;
                    int ground = Ground(g.Location.Center.X, g.Location.Center.Z);
                    if (g.Location.Y1 > ground + 1) floating++;
                    if (g.Location.Y2 < ground) buried++;
                }
                sb.Append($" {grp.Key}: {grp.Count()}");
                if (surface > 0) sb.Append($" ({floating} above the ground, {buried} under it)");
                sb.Append(';');
            }
            return sb.ToString().TrimEnd(';');
        }

        static string Kind(GeneratedStructure g)
        {
            if (!string.IsNullOrEmpty(g.Group)) return g.Group;
            string c = g.Code ?? "?";
            int slash = c.LastIndexOf('/');
            return slash >= 0 ? c.Substring(slash + 1) : c;
        }

        static bool IsSurface(GeneratedStructure g)
        {
            string c = (g.Code ?? "") + " " + (g.Group ?? "");
            return c.Contains("trader") || c.Contains("surface") || c.Contains("surrface") || c.Contains("village");
        }

        TextCommandResult SpawnPick(TextCommandCallingArgs args, int seed, bool tp)
        {
            var classes = VegetationPlacement.Classes ?? VegetationClasses.Load(sapi, null);
            var pick = Spawn.Find(rw.Model, seed, check, rw.Vegetation, classes);
            rw.Model.ToGeo(pick.X + 0.5, pick.Z + 0.5, out double lat, out double lon);
            string msg = string.Format(CultureInfo.InvariantCulture, "seed {0}: spawn {1} ({2:0.#####}, {3:0.#####})", seed, pick, lat, lon);
            sapi.Logger.Notification("Real World: spawn pick, " + msg);
            if (tp && args.Caller.Player is IServerPlayer plr)
            {
                plr.Entity.TeleportToDouble(pick.X + 0.5, Math.Max(pick.Y, Ground(pick.X, pick.Z) + 1), pick.Z + 0.5);
            }
            return TextCommandResult.Success(msg);
        }
    }
}
