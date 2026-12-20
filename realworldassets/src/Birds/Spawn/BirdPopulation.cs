using System;
using System.Collections.Generic;
using System.Linq;
using RealWorldAssets.Birds.Brain;
using RealWorldAssets.Birds.Core;
using RealWorldAssets.Birds.Entities;
using RealWorldAssets.Birds.Flocking;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Birds.Spawn
{
    /// <summary>
    /// Keeps a budget of birds around every player: picks a spot out of sight, reads its climate, season and hour, chooses a
    /// species that fits, and places a group perched, foraging, swimming, soaring or arriving in flight. Removes birds that
    /// are far from everyone. Birds are not saved with chunks, so the world never fills up.
    /// </summary>
    public class BirdPopulation
    {
        readonly ICoreServerAPI sapi;
        readonly Random rand = new Random();
        readonly HashSet<EntityBird> live = new HashSet<EntityBird>();
        readonly Dictionary<string, double> nextTryFor = new Dictionary<string, double>();
        double clock;

        public IReadOnlyCollection<EntityBird> Live => live;

        public BirdPopulation(ICoreServerAPI sapi)
        {
            this.sapi = sapi;
            sapi.Event.OnEntitySpawn += OnSpawn;
            sapi.Event.OnEntityLoaded += OnSpawn;
            sapi.Event.OnEntityDespawn += (e, d) => { if (e is EntityBird b) live.Remove(b); };
            sapi.Event.RegisterGameTickListener(Tick, 1000, 2000);
        }

        void OnSpawn(Entity e) { if (e is EntityBird b) live.Add(b); }

        void Tick(float dt)
        {
            clock += dt;
            var cfg = BirdsConfig.Current;
            var players = sapi.World.AllOnlinePlayers.OfType<IServerPlayer>()
                              .Where(p => p.ConnectionState == EnumClientState.Playing && p.Entity != null).ToList();

            if (players.Count == 0) return;   // nobody here (also: the headless soak test keeps its birds)

            // despawn the far ones
            double far = cfg.DespawnDistance;
            foreach (var b in live)
            {
                if (!b.Alive || b.Brain == null || b.Brain.Gone || b.Brain.Posed || b.Brain.Captive || b.Brain.IsTransit) continue;   // sky flocks have their own range check (Sky/SkyTraffic.cs)
                bool near = false;
                foreach (var p in players) if (p.Entity.Pos.DistanceTo(b.Pos.XYZ) < far) { near = true; break; }
                if (!near) b.Brain.Gone = true;
            }

            if (!cfg.Spawning || BirdsMod.Species.All.Count == 0) return;
            GamebirdTick(players, cfg);
            int budget = (int)Math.Round(cfg.BirdsPerPlayer * cfg.DensityMult);
            if (budget <= 0) return;

            foreach (var plr in players)
            {
                if (nextTryFor.TryGetValue(plr.PlayerUID, out double t) && t > clock) continue;
                var ppos = plr.Entity.Pos.XYZ;
                int count = 0;
                foreach (var b in live) if (b.Alive && b.Pos.DistanceTo(ppos) < 96 && !(b.Brain != null && (b.Brain.IsTransit || b.Brain.Captive || b.Brain.Posed || b.Brain.Sp?.Game == true))) count++;
                if (count >= budget) { nextTryFor[plr.PlayerUID] = clock + 8; continue; }
                // fill faster when nearly empty (just arrived), slower when nearly full
                double fill = count / (double)budget;
                nextTryFor[plr.PlayerUID] = clock + 2 + fill * 10 + rand.NextDouble() * 3;
                try { TrySpawnNear(plr, budget - count); }
                catch (Exception e) { sapi.Logger.Warning("[birds] spawn attempt failed: {0}", e.Message); }
            }
        }

        /// <summary>Radius around a player the gamebird density is counted and kept in, m (the same 96 m as the ambient budget).</summary>
        const double GameRadius = 96;
        readonly Dictionary<string, double> nextGameTry = new Dictionary<string, double>();

        /// <summary>
        /// Ground gamebirds (SpeciesDef.Game: quail, grouse, chukar, pheasant, turkey) fill the wild chicken's role: they are not
        /// part of the 24-bird ambient budget but have their own, a density per km2 that follows the habitat. The target inside
        /// 96 m is GamebirdsPerKm2 x area x fit, fit = the best species' climate/forest/elevation fit at the spawn spot (0..1,
        /// abundance divided out), capped at GamebirdsMaxPerPlayer. The species is drawn by abundance x fit.
        /// </summary>
        void GamebirdTick(List<IServerPlayer> players, BirdsConfig cfg)
        {
            double perKm2 = cfg.GamebirdsPerKm2 * cfg.DensityMult;
            if (perKm2 <= 0) return;
            foreach (var plr in players)
            {
                if (nextGameTry.TryGetValue(plr.PlayerUID, out double t) && t > clock) continue;
                var ppos = plr.Entity.Pos.XYZ;
                int count = 0;
                foreach (var b in live) if (b.Alive && b.Brain != null && b.Brain.Sp?.Game == true && b.Pos.DistanceTo(ppos) < GameRadius) count++;
                int cap = cfg.GamebirdsMaxPerPlayer;
                nextGameTry[plr.PlayerUID] = clock + 3 + rand.NextDouble() * 3;
                if (count >= cap) continue;
                try { TrySpawnGame(plr, perKm2, count, cap); }
                catch (Exception e) { sapi.Logger.Warning("[birds] gamebird spawn attempt failed: {0}", e.Message); }
            }
        }

        void TrySpawnGame(IServerPlayer plr, double perKm2, int count, int cap)
        {
            var pe = plr.Entity;
            double ang = rand.NextDouble() * Math.PI * 2;
            double dist = 30 + Math.Sqrt(rand.NextDouble()) * (BirdsConfig.GameSpawnMax - 30);   // 30-85 m, nearer in proportion to the area
            var spot = new Vec3d(pe.Pos.X + Math.Sin(ang) * dist, pe.Pos.Y, pe.Pos.Z + Math.Cos(ang) * dist);
            // not in the player's view cone
            double dx = spot.X - pe.Pos.X, dz = spot.Z - pe.Pos.Z;
            double rel = Math.Abs(Math.IEEERemainder(Math.Atan2(dx, dz) - pe.Pos.Yaw, Math.PI * 2));
            if (rel < 0.9 && dist < 60) return;
            var ba = sapi.World.BlockAccessor;
            if (ba.GetMapChunkAtBlockPos(spot.AsBlockPos) == null) return;
            if (RealWorldAssets.Zoo.ZooBuilder.InWildFreeZone(spot.X, spot.Z)) return;
            spot.Y = ba.GetRainMapHeightAt((int)spot.X, (int)spot.Z) + 1;
            var hab = Habitat.Sample(sapi.World, spot);

            double total = 0, fit = 0;
            var all = BirdsMod.Species.All;
            var weights = new double[all.Count];
            for (int i = 0; i < weights.Length; i++)
            {
                var sp = all[i];
                if (!sp.Game || !AllowedAt(sp, spot)) continue;
                double w = Habitat.Score(sp, hab);
                weights[i] = w; total += w;
                fit = Math.Max(fit, w / Math.Max(0.01, sp.Habitat.Abundance));
            }
            if (total <= 0) return;
            double target = Math.Min(cap, perKm2 * Math.PI * GameRadius * GameRadius / 1e6 * Math.Min(1, fit));
            // a fractional target is met by chance, so a poor habitat holds a bird now and then instead of none
            int room = (int)Math.Floor(target - count + rand.NextDouble());
            if (room <= 0) return;
            double r = rand.NextDouble() * total;
            SpeciesDef pick = null;
            for (int i = 0; i < weights.Length; i++) { if ((r -= weights[i]) < 0) { pick = all[i]; break; } }
            if (pick == null) return;
            SpawnGroup(pick, spot, hab, room, "perch");
        }

        void TrySpawnNear(IServerPlayer plr, int room)
        {
            var cfg = BirdsConfig.Current;
            var pe = plr.Entity;
            // out of the player's view: behind or to the side, at distance
            double look = pe.Pos.Yaw;   // yaw where the player faces
            double ang = look + Math.PI + (rand.NextDouble() - 0.5) * Math.PI * 1.4;
            double dist = cfg.SpawnMin + rand.NextDouble() * (cfg.SpawnMax - cfg.SpawnMin);
            var spot = new Vec3d(pe.Pos.X + Math.Sin(ang) * dist, pe.Pos.Y, pe.Pos.Z + Math.Cos(ang) * dist);
            var ba = sapi.World.BlockAccessor;
            if (ba.GetMapChunkAtBlockPos(spot.AsBlockPos) == null) return;
            if (RealWorldAssets.Zoo.ZooBuilder.InWildFreeZone(spot.X, spot.Z)) return;   // the zoo clears wild animals around it
            spot.Y = ba.GetRainMapHeightAt((int)spot.X, (int)spot.Z) + 1;

            var hab = Habitat.Sample(sapi.World, spot);
            SpeciesDef sp = Choose(hab, pe.Pos.XYZ, spot);
            if (sp == null) return;
            SpawnGroup(sp, spot, hab, room, null);
        }

        /// <summary>Most owls around one player: a pair's territory is far wider than the 96 m the birds are counted in.</summary>
        const int OwlsMax = 2;

        SpeciesDef Choose(HabitatSample hab, Vec3d player, Vec3d spot)
        {
            double total = 0;
            bool owlsFull = live.Count(b => b.Alive && b.Brain?.Captive != true && b.Brain?.Sp?.Activity.Cycle == "nocturnal" && b.Pos.DistanceTo(player) < 96) >= OwlsMax;
            var weights = new double[BirdsMod.Species.All.Count];
            for (int i = 0; i < weights.Length; i++)
            {
                var sp = BirdsMod.Species.All[i];
                if (!AllowedAt(sp, spot) || sp.Game) continue;   // the gamebirds have their own density (GamebirdTick)
                if (owlsFull && sp.Activity.Cycle == "nocturnal") continue;
                double w = Habitat.Score(sp, hab);
                weights[i] = w; total += w;
            }
            if (total <= 0) return null;
            double r = rand.NextDouble() * total;
            for (int i = 0; i < weights.Length; i++) { if ((r -= weights[i]) < 0) return BirdsMod.Species.All[i]; }
            return null;
        }

        /// <summary>Whether a species may be drawn at a spot: <see cref="Allowed"/>, and, in an ordinary world with the Biomes mod, the spot's realm is one the species lived in (<see cref="BiomesGate"/>).</summary>
        public bool AllowedAt(SpeciesDef sp, Vec3d spot) => Allowed(sp) && BiomesGate.Allows(sp, spot);

        public bool Allowed(SpeciesDef sp)
        {
            var cfg = BirdsConfig.Current;
            if (cfg.DisabledSpecies.Contains(sp.Id)) return false;
            if (cfg.YieldToMods.TryGetValue(sp.Id, out var mods) && mods != null)
                foreach (var m in mods) if (sapi.ModLoader.IsModEnabled(m)) return false;
            return true;
        }

        /// <summary>Spawn a group of a species around a spot. Returns the number spawned. forceMode: perch, fly, soar or null (auto).</summary>
        public int SpawnGroup(SpeciesDef sp, Vec3d spot, HabitatSample hab, int max, string forceMode, string form = null)
        {
            var cfg = BirdsConfig.Current;
            bool winter = hab.Month >= 11 || hab.Month <= 2;
            int[] g = winter ? sp.Social.WinterGroup : sp.Social.Group;
            int n = Math.Max(1, (int)Math.Round((g[0] + rand.Next(Math.Max(1, g[1] - g[0] + 1))) * Math.Min(1.5, cfg.DensityMult)));
            n = Math.Min(n, Math.Max(1, max));

            string mode = forceMode;
            if (mode == null)
            {
                if (sp.Flight.Style == "soar" && hab.Daylight > 0.5 && rand.NextDouble() < 0.6) mode = "soar";
                else if (sp.Social.Flocks && n > 2 && hab.Daylight >= 0.25 && rand.NextDouble() < 0.5) mode = "fly";
                else mode = "perch";
            }

            Flock flock = n > 1 ? new Flock { Spacing = sp.Social.Spacing, Tight = sp.Social.Flocks } : null;
            int made = 0;
            var finder = BirdsMod.Perches;
            var kinds = sp.Perch.Kinds.Select(Terrain.ParseKind).Where(k => k != PerchKind.None).ToList();
            if (sp.Ground.Swims) kinds.Add(PerchKind.Water);
            var kindArr = kinds.ToArray();
            Vec3d groupCenter = null;

            for (int i = 0; i < n; i++)
            {
                EntityBird bird = Create(sp, form, hab.Month);
                if (bird == null) return made;
                Perch p = default;
                if (mode == "perch")
                {
                    var c = groupCenter ?? spot;
                    p = finder.Find(c, 0, groupCenter == null ? 14 : 3 + sp.Social.Spacing * 3, sp, kindArr, 0, 24);
                    if (!p.Valid) { if (groupCenter == null) { bird = null; return made; } continue; }
                    groupCenter ??= p.Pos.Clone();
                    bird.Pos.SetPos(p.Pos);
                    bird.Pos.Yaw = (float)(rand.NextDouble() * Math.PI * 2);
                }
                else
                {
                    // in the air, a little above canopy height, spread out
                    double bx = spot.X + (rand.NextDouble() - 0.5) * sp.Social.Spacing * 4, bz = spot.Z + (rand.NextDouble() - 0.5) * sp.Social.Spacing * 4;
                    var ba = sapi.World.BlockAccessor;
                    double ground = Math.Max(ba.GetRainMapHeightAt((int)Math.Floor(spot.X), (int)Math.Floor(spot.Z)), ba.GetRainMapHeightAt((int)Math.Floor(bx), (int)Math.Floor(bz)));
                    double alt = mode == "soar" ? ground + sp.Flight.SoarHeight[0] : ground + Math.Max(4, sp.Flight.Altitude[0] + 2);
                    bird.Pos.SetPos(bx, alt + rand.NextDouble() * 2, bz);
                    bird.Pos.Yaw = (float)(rand.NextDouble() * Math.PI * 2);
                }
                sapi.World.SpawnEntity(bird);
                var brain = bird.Brain;
                if (brain == null) continue;
                flock?.Add(brain);
                if (mode == "perch") brain.StartPerched(p);
                else if (mode == "soar") brain.StartSoaring();
                else if (mode == "hunt" && brain.StartHunting()) { }
                else brain.StartFlying(spot, Purpose.Relocate, airborne: true);
                made++;
            }
            if (cfg.DebugLog) sapi.Logger.Notification("[birds] spawned {0}x {1} ({2}) at {3} | {4}", made, sp.Id, mode, spot.AsBlockPos, hab);
            return made;
        }

        /// <summary>A captive bird (the zoo's aviary): an entity of this code placed on the perch, tagged for /rw zoo clear, bound to cage.</summary>
        public EntityBird SpawnCaptive(AssetLocation code, Perch perch, double[] cage)
        {
            var type = sapi.World.GetEntityType(code);
            if (type == null) return null;
            var bird = sapi.World.ClassRegistry.CreateEntity(type) as EntityBird;
            if (bird == null) return null;
            bird.Pos.SetPos(perch.Pos);
            bird.Pos.Yaw = (float)(rand.NextDouble() * Math.PI * 2);
            bird.WatchedAttributes.SetBool("rwzoo", true);
            sapi.World.SpawnEntity(bird);
            if (bird.Brain == null) return bird;
            bird.Brain.StartCaptive(perch, cage);
            return bird;
        }

        /// <summary>A bird of a species and form (or a random form) that is not yet in the world.</summary>
        public EntityBird CreateBird(SpeciesDef sp, string form) => Create(sp, form);

        /// <summary>month 1..12 weights the forms by their own month curve (the goldfinch's winter plumage); 0 = ignore the season.</summary>
        EntityBird Create(SpeciesDef sp, string form, int month = 0)
        {
            if (form == null)
            {
                double W(FormDef f) => f.Weight * (month >= 1 && month <= 12 && f.Months != null && f.Months.Length == 12 ? f.Months[month - 1] : 1);
                double tw = sp.Forms.Sum(W), r = rand.NextDouble() * tw;
                form = sp.Forms.Length > 0 ? sp.Forms[0].Code : "adult";
                if (tw > 0) foreach (var f in sp.Forms) { if ((r -= W(f)) < 0) { form = f.Code; break; } }
            }
            var type = sapi.World.GetEntityType(new AssetLocation(BirdsMod.Domain, sp.Id + "-" + form));
            if (type == null) { sapi.Logger.Warning("[birds] no entity type birds:{0}-{1}", sp.Id, form); return null; }
            return sapi.World.ClassRegistry.CreateEntity(type) as EntityBird;
        }

        public int CountNear(Vec3d pos, double r) => live.Count(b => b.Alive && b.Pos.DistanceTo(pos) < r);
    }
}
