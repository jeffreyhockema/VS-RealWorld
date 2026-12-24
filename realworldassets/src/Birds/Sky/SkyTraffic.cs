using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using RealWorldAssets.Birds.Core;
using RealWorldAssets.Birds.Entities;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Birds.Traffic
{
    /// <summary>
    /// Flocks passing over: groups of real bird entities that fly across the sky at height in a formation (v, line, cloud)
    /// and never land near the player, then despawn far off. Two kinds: migration (spring northward, fall southward, each
    /// species by its own months and heading, mostly at dawn and dusk) and commutes (crows, blackbirds and starlings to a
    /// roost at dusk and out at dawn, gulls, cormorants and pelicans along the water). Some migrants at dusk come down to
    /// land on water near the player (SkyDef.DropIn), then they are ordinary birds. A budget of its own (BirdsConfig.Sky*),
    /// apart from the ground birds. Flocks start about 100 m out (the server tracks entities to 128 m) and are removed past 140 m.
    /// </summary>
    public class SkyTraffic
    {
        const double SpawnDist3D = 112, RemoveDist = 140;

        readonly ICoreServerAPI sapi;
        readonly Random rand = new Random();
        readonly List<SkyFlock> flocks = new List<SkyFlock>();
        double clock;

        public IReadOnlyList<SkyFlock> Flocks => flocks;

        public SkyTraffic(ICoreServerAPI sapi)
        {
            this.sapi = sapi;
            sapi.Event.RegisterGameTickListener(Tick, 2000, 700);
        }

        struct Candidate { public SpeciesDef Sp; public double Heading; public double W; public string Kind; }

        void Tick(float dt)
        {
            clock += dt;
            var cfg = BirdsConfig.Current;
            var players = sapi.World.AllOnlinePlayers.OfType<IServerPlayer>()
                              .Where(p => p.ConnectionState == EnumClientState.Playing && p.Entity != null).ToList();
            Prune(players);
            if (players.Count == 0 || !cfg.SkyFlocksEnabled || !cfg.Spawning || BirdsMod.Species.All.Count == 0) return;
            foreach (var plr in players)
            {
                try { TryNaturalFlock(plr); }
                catch (Exception e) { sapi.Logger.Warning("[birds] sky flock attempt failed: {0}", e.Message); }
            }
        }

        /// <summary>Drop flocks whose birds are all gone; remove birds that have flown out of range (or a flock that is too old).</summary>
        void Prune(List<IServerPlayer> players)
        {
            for (int i = flocks.Count - 1; i >= 0; i--)
            {
                var f = flocks[i];
                f.Members.RemoveAll(b => b == null || !b.Alive || b.State == EnumEntityState.Despawned || b.Brain == null || b.Brain.SkyFlock != f);
                if (f.Members.Count == 0) { flocks.RemoveAt(i); continue; }
                if (f.Handover && f.Members.Count > 0 && f.Members.All(b => b.Brain.SkyFlock == null)) { flocks.RemoveAt(i); continue; }
                bool old = f.Age > (f.Dropping ? 90 : 240);
                foreach (var b in f.Members.ToList())
                {
                    if (players.Count == 0) break;
                    double best = double.MaxValue;
                    foreach (var p in players) best = Math.Min(best, p.Entity.Pos.DistanceTo(b.Pos.XYZ));
                    if (old || best > RemoveDist) { b.Die(EnumDespawnReason.Removed); f.Members.Remove(b); }
                }
            }
        }

        public int BirdsNear(Vec3d pos, double r)
        {
            int n = 0;
            foreach (var f in flocks) foreach (var b in f.Members) if (b.Alive && b.Pos.DistanceTo(pos) < r) n++;
            return n;
        }

        // ------------------------------------------------------------------ natural flocks

        void TryNaturalFlock(IServerPlayer plr)
        {
            var cfg = BirdsConfig.Current;
            var pe = plr.Entity;
            var ba = sapi.World.BlockAccessor;
            var ppos = pe.Pos.XYZ;
            int budget = (int)Math.Round(cfg.SkyBirdsPerPlayer * cfg.DensityMult);
            int room = budget - BirdsNear(ppos, 160);
            if (room < 4) return;
            // not under a roof or in a cave
            if (ba.GetRainMapHeightAt((int)Math.Floor(ppos.X), (int)Math.Floor(ppos.Z)) > ppos.Y + 12) return;
            var ws = BirdsMod.Weather;
            try { if (ws != null && ws.GetPrecipitation(ppos) > 0.5f) return; } catch { }

            var hab = Habitat.Sample(sapi.World, ppos);
            var cands = Candidates(hab, ppos);
            double total = 0;
            foreach (var c in cands) total += c.W;
            if (total <= 0) return;
            // SkyFlockChance: flocks per minute per player at weight 1; one attempt every 2 s
            double p = Math.Min(1, cfg.SkyFlockChance * total * 2.0 / 60.0);
            if (rand.NextDouble() >= p) return;
            double r = rand.NextDouble() * total;
            Candidate pick = cands[0];
            foreach (var c in cands) { if ((r -= c.W) < 0) { pick = c; break; } }

            var sk = pick.Sp.Sky;
            int n = (int)Math.Round((sk.Group[0] + rand.Next(Math.Max(1, sk.Group[1] - sk.Group[0] + 1))) * Math.Min(1.5, cfg.DensityMult));
            n = Math.Min(Math.Min(n, cfg.SkyMaxFlock), room);
            if (n < 2) return;
            bool dusk = hab.Hour >= 12 && hab.Daylight < 0.7;
            bool drop = pick.Kind == "migrate" && dusk && sk.DropIn > 0 && rand.NextDouble() < sk.DropIn && (pick.Sp.Ground.Swims || pick.Sp.Ground.Wades);
            SpawnNatural(pick, n, pe, drop);
        }

        List<Candidate> Candidates(HabitatSample hab, Vec3d at)
        {
            var list = new List<Candidate>();
            double light = hab.Daylight;
            bool dusk = hab.Hour >= 12 && light > 0.04 && light < 0.7, dawn = hab.Hour < 12 && light > 0.04 && light < 0.7;
            bool day = light >= 0.7;
            if (!day && !dusk && !dawn) return list;
            var pop = BirdsMod.Population;
            foreach (var sp in BirdsMod.Species.All)
            {
                var sk = sp.Sky;
                if (sk == null || !pop.AllowedAt(sp, at)) continue;
                if (sk.Habitat && Habitat.Score(sp, hab) <= 0) continue;
                double tm = day ? 1 : sk.DawnDusk;
                var passage = sk.Spring != null && sk.Spring.Has(hab.Month) ? sk.Spring : sk.Fall != null && sk.Fall.Has(hab.Month) ? sk.Fall : null;
                if (passage != null && sk.Weight > 0)
                    list.Add(new Candidate { Sp = sp, Heading = passage.Heading, W = sk.Weight * tm, Kind = "migrate" });
                if (sk.Commute > 0 && (dusk || dawn) && Habitat.Score(sp, hab) > 0)
                {
                    double bearing = RoostBearing(at, sp);
                    list.Add(new Candidate { Sp = sp, Heading = dawn ? bearing + 180 : bearing, W = sk.Commute * sk.DawnDusk, Kind = "commute" });
                }
            }
            return list;
        }

        /// <summary>The roost of a district lies the same way for every flock in it (3 km cells; the corvids, blackbirds and starlings share one by rig).</summary>
        static double RoostBearing(Vec3d at, SpeciesDef sp)
        {
            int cx = (int)Math.Floor(at.X / 3000), cz = (int)Math.Floor(at.Z / 3000);
            int salt = sp.Rig == "passerine" ? 1 : sp.Rig == "corvid" ? 1 : sp.Rig == "duck" ? 2 : 3;
            uint h = (uint)(cx * 73856093) ^ (uint)(cz * 19349663) ^ (uint)(salt * 83492791);
            h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
            return h % 3600 / 10.0;
        }

        void SpawnNatural(Candidate c, int n, EntityPlayer pe, bool drop)
        {
            var sp = c.Sp; var sk = sp.Sky;
            var ba = sapi.World.BlockAccessor;
            double speed = sk.Speed > 0 ? sk.Speed : sp.Flight.Cruise;
            double jit = (rand.NextDouble() * 2 - 1) * sk.Jitter;
            double hdg = (c.Heading + jit) * GameMath.DEG2RAD;
            double dx = Math.Sin(hdg), dz = -Math.Cos(hdg);       // north is -Z, east +X
            double yaw = Math.Atan2(dx, dz);
            double lat = (rand.NextDouble() * 2 - 1) * 55;
            double ground = Math.Max(pe.Pos.Y, Terrain.RainTop(ba, pe.Pos.X, pe.Pos.Z));
            double alt = sk.Altitude[0] + rand.NextDouble() * (sk.Altitude[1] - sk.Altitude[0]);
            double y = ground + alt;
            y = Math.Min(y, ba.MapSizeY - Flight.FlightBody.CeilingMargin);
            double hor = Math.Sqrt(Math.Max(900, SpawnDist3D * SpawnDist3D - (y - pe.Pos.Y) * (y - pe.Pos.Y)));
            double back = Math.Sqrt(Math.Max(100, hor * hor - lat * lat));
            double sx = pe.Pos.X - dx * back + dz * lat, sz = pe.Pos.Z - dz * back - dx * lat;   // right of the heading is (dz, -dx)
            Vec3d target = null;
            double sy = y;
            if (drop)
            {
                target = FindWater(sp, pe.Pos.XYZ);
                if (target != null)
                {
                    // come in along the heading, over the pond, 45 m up and about 60 m out (within tracking range of the player)
                    double d = 60;
                    sx = target.X - dx * d; sz = target.Z - dz * d; sy = target.Y + 45;
                    if (new Vec3d(sx, sy, sz).DistanceTo(pe.Pos.XYZ) > 122) { d = 40; sx = target.X - dx * d; sz = target.Z - dz * d; sy = target.Y + 30; }
                    if (new Vec3d(sx, sy, sz).DistanceTo(pe.Pos.XYZ) > 125) target = null;
                }
                if (target == null) { drop = false; sx = pe.Pos.X - dx * back + dz * lat; sz = pe.Pos.Z - dz * back - dx * lat; sy = y; }
            }
            if (ba.GetMapChunkAtBlockPos(new BlockPos((int)sx, 1, (int)sz)) == null) return;
            var fl = Make(sp, sk, n, c.Kind);
            if (fl == null) return;
            if (drop) fl.StartDrop(target, sx, sz, sy, speed * 0.85);
            else fl.Start(sx, sz, y, yaw, speed);
            fl.MinClear = sk.MinClear;
            if (!Populate(fl)) return;
            flocks.Add(fl);
            if (BirdsConfig.Current.DebugLog)
                sapi.Logger.Notification("[birds] sky flock {0}x {1} {2} {3} heading {4:0} from {5:0},{6:0},{7:0}{8}", fl.Members.Count, sp.Id, fl.Formation, c.Kind, c.Heading + jit, sx, y, sz, drop ? " dropping in" : "");
        }

        /// <summary>Open water 40..100 m from the player where a flock can come down (not in the zoo's wild-free zone).</summary>
        Vec3d FindWater(SpeciesDef sp, Vec3d near)
        {
            var kinds = sp.Ground.Swims ? new[] { PerchKind.Water, PerchKind.Shallows } : new[] { PerchKind.Shallows, PerchKind.Ground };
            var pf = BirdsMod.Perches;
            if (pf == null) return null;
            var p = pf.Find(near, 40, 95, sp, kinds, 0, 30);
            if (!p.Valid) return null;
            if (RealWorldAssets.Zoo.ZooBuilder.InWildFreeZone(p.Pos.X, p.Pos.Z)) return null;
            return p.Pos;
        }

        SkyFlock Make(SpeciesDef sp, SkyDef sk, int n, string kind)
        {
            string f = sk.Formation ?? "v";
            if (f != "v" && f != "line" && f != "cloud") f = "v";
            return new SkyFlock(sp, sk, f, n, rand) { Kind = kind };
        }

        /// <summary>Creates and spawns the birds of a flock in their slots. False if nothing could be made.</summary>
        bool Populate(SkyFlock fl)
        {
            for (int i = 0; i < fl.N; i++)
            {
                var bird = BirdsMod.Population.CreateBird(fl.Sp, null);
                if (bird == null) break;
                fl.Slot(i, out double x, out double y, out double z, out double yaw);
                bird.Pos.SetPos(x, y, z);
                bird.Pos.Yaw = (float)yaw;
                sapi.World.SpawnEntity(bird);
                if (bird.Brain == null) { bird.Die(EnumDespawnReason.Removed); continue; }
                bird.Brain.StartTransit(fl, i);
                fl.Members.Add(bird);
            }
            return fl.Members.Count > 0;
        }

        // ------------------------------------------------------------------ test flock (/rw birds sky)

        /// <summary>A flock in front of the player, crossing the view from left to right, 40..50 m up; drop = glide down to water nearby.</summary>
        public SkyFlock SpawnTest(SpeciesDef sp, string formation, int count, EntityPlayer pe, bool drop, out string error)
        {
            error = null;
            var sk = sp.Sky ?? DefaultFor(sp);
            string f = formation ?? sk.Formation ?? "v";
            if (f != "v" && f != "line" && f != "cloud") { error = "formation: v, line or cloud"; return null; }
            int n = count > 0 ? count : (int)Math.Round(sk.Group[0] + rand.NextDouble() * (sk.Group[1] - sk.Group[0]));
            n = Math.Clamp(n, 1, BirdsConfig.Current.SkyMaxFlock);
            double speed = sk.Speed > 0 ? sk.Speed : sp.Flight.Cruise;
            double look = pe.Pos.Yaw;
            double fx = Math.Sin(look), fz = Math.Cos(look), rx = Math.Cos(look), rz = -Math.Sin(look);   // forward, right (see SkyFlock.Slot)
            var ba = sapi.World.BlockAccessor;
            double ground = Math.Max(pe.Pos.Y, Terrain.RainTop(ba, pe.Pos.X, pe.Pos.Z));
            var fl = new SkyFlock(sp, sk, f, n, rand) { Kind = "test", Debug = true, MinClear = sk.MinClear };
            if (drop)
            {
                var target = FindWater(sp, pe.Pos.XYZ);
                if (target == null) { error = "no open water 40..100 m from you"; return null; }
                // come in from the side over the water: 60 m out, perpendicular to the line player -> pond
                double tx = target.X - pe.Pos.X, tz = target.Z - pe.Pos.Z, tl = Math.Max(1, Math.Sqrt(tx * tx + tz * tz));
                double ex = target.X + tz / tl * 60, ez = target.Z - tx / tl * 60;
                fl.StartDrop(target, ex, ez, target.Y + 40, speed * 0.85);
            }
            else
            {
                double sx = pe.Pos.X + fx * 45 - rx * 105, sz = pe.Pos.Z + fz * 45 - rz * 105;
                fl.Start(sx, sz, ground + 42, Math.Atan2(rx, rz), speed);
            }
            if (!Populate(fl)) { error = "no birds could be made"; return null; }
            flocks.Add(fl);
            return fl;
        }

        static SkyDef DefaultFor(SpeciesDef sp)
        {
            var d = new SkyDef();
            if (sp.Rig == "passerine" || sp.Rig == "corvid" && sp.MassG < 600) { d.Formation = "cloud"; d.Group = new[] { 12, 40 }; }
            else if (sp.Rig == "gull" || sp.Rig == "pelican") d.Formation = "line";
            return d;
        }

        // ------------------------------------------------------------------ /rw birds near

        /// <summary>One line per flock with a bird near (within r of pos); only = species id or empty.</summary>
        public string DescribeNear(Vec3d pos, double r, string only)
        {
            var sb = new StringBuilder();
            foreach (var f in flocks)
            {
                if (only.Length > 0 && f.Sp.Id != only) continue;
                int n = 0; double dmin = double.MaxValue, dmax = 0, ymin = double.MaxValue, ymax = double.MinValue;
                foreach (var b in f.Members)
                {
                    if (!b.Alive || b.Brain == null || !b.Brain.IsTransit) continue;
                    double d = b.Pos.DistanceTo(pos);
                    if (d > r) continue;
                    n++; dmin = Math.Min(dmin, d); dmax = Math.Max(dmax, d); ymin = Math.Min(ymin, b.Pos.Y); ymax = Math.Max(ymax, b.Pos.Y);
                }
                if (n == 0) continue;
                double hdg = GameMath.Mod(180 - f.Yaw * GameMath.RAD2DEG, 360);
                sb.AppendLine($"Transit {f.Sp.Id} {f.Formation} f{f.Id} {n}/{f.N} {f.Kind} {dmin:0}-{dmax:0}m y={ymin:0}-{ymax:0} hdg={hdg:0}{(f.Dropping ? " drop" : "")}");
            }
            return sb.ToString();
        }
    }
}
