using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.Entities;
using RealWorldAssets.Birds.Flight;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>
    /// Small opt-in habits, each switched on by a tuning block: chasing the wash line (Sp.Surf: sanderling), low quartering flight
    /// over open ground (Sp.Quarter: northern harrier), climbing a trunk head first (Sp.Climb: red-breasted nuthatch), and the alarm
    /// that small birds raise when a raptor stoops (any bird with Sp.Prey).
    /// </summary>
    public partial class EntityBehaviorBirdBrain
    {
        string HabitDebug() =>
            (Sp.Surf != null ? $" surfRuns={surfRunsN}" : "") + (Sp.Quarter != null ? $" quarters={quarterN} pounces={quarterPouncesN}" : "")
            + (Sp.Climb != null ? $" climbs={climbN} climbDir={climbDir}" : "") + (Sp.Prey != null ? $" alarmed={alarmedN}" : "");

        // ------------------------------------------------------------------ chasing the wash line (Sp.Surf)

        struct SurfPt { public Vec3d P; public byte Kind; }   // Kind: 0 walk, 1 run down and probe there, 2 run back up
        readonly List<SurfPt> surfPts = new List<SurfPt>();
        int surfI, surfRunsN;
        double surfPause, surfQueuedIn = -1;
        long surfNextMs;

        /// <summary>A flock mate has started a run: start one of your own in a moment.</summary>
        void QueueSurf(double delay) { if (surfQueuedIn < 0) surfQueuedIn = delay; }

        /// <summary>An idle moment on the sand: maybe a run at the water's edge. False = nothing chosen.</summary>
        bool SurfActivity()
        {
            if (Captive) return false;
            long now = entity.World.ElapsedMilliseconds;
            if (now < surfNextMs || rand.NextDouble() >= Sp.Surf.Chance) return false;
            return StartSurf(true);
        }

        /// <summary>Is there water (any depth) at this column near the bird's level?</summary>
        bool WetAt(IBlockAccessor ba, double x, double yRef, double z) => !double.IsNaN(WaterSurface(ba, x, yRef, z));

        /// <summary>
        /// A down-and-up run along the line at <paramref name="ang"/> from (x, z): d = the point at the edge (just in the shallows), r = the
        /// point it runs back to. The edge is where wet becomes dry (or the reverse, for a bird standing in the shallows).
        /// </summary>
        bool WashLine(IBlockAccessor ba, double x, double y, double z, double ang, out Vec3d d, out Vec3d r, out double edgeDist)
        {
            d = r = null; edgeDist = 0;
            var sd = Sp.Surf;
            double sx = Math.Sin(ang), sz = Math.Cos(ang);
            bool startWet = WetAt(ba, x, y, z);
            int n = (int)(sd.Scan * 2), k = 1;
            for (; k <= n; k++) if (WetAt(ba, x + sx * k * 0.5, y, z + sz * k * 0.5) != startWet) break;
            if (k > n) return false;
            double edge = k * 0.5, retreat = Lerp(sd.Retreat);
            double dDist = startWet ? 0 : edge + 0.5, rDist = startWet ? edge + retreat : edge - 0.5 - retreat;
            double dx = x + sx * dDist, dz = z + sz * dDist, rx = x + sx * rDist, rz = z + sz * rDist;
            double dy = Terrain.SurfaceBelow(ba, dx, y + 0.6, dz, 3, water: false), ry = Terrain.SurfaceBelow(ba, rx, y + 0.6, rz, 3, water: false);
            if (double.IsNaN(dy) || double.IsNaN(ry) || Math.Abs(dy - y) > 1.1 || Math.Abs(ry - y) > 1.1) return false;
            // ankle-deep at most at the edge; the high point of the run dry
            double surf = WaterSurface(ba, dx, y, dz);
            if (!double.IsNaN(surf) && WaterDepth(ba, dx, surf, dz) > 1) return false;
            if (WetAt(ba, rx, y, rz) && !startWet) return false;
            if (Math.Sqrt((dx - x) * (dx - x) + (dz - z) * (dz - z)) > 0.1 && !WalkOk(ba, x, y, z, dx, dz)) return false;
            if (!WalkOk(ba, dx, dy, dz, rx, rz)) return false;
            d = new Vec3d(dx, dy, dz); r = new Vec3d(rx, ry, rz);
            edgeDist = edge;
            return true;
        }

        bool StartSurf(bool propagate)
        {
            var sd = Sp.Surf;
            var ba = entity.World.BlockAccessor;
            var p = entity.Pos;
            surfNextMs = entity.World.ElapsedMilliseconds + (long)(Lerp(sd.Cooldown) * 1000);   // also after a failed look: no scans every second inland
            // the nearest water in 12 directions
            double bestAng = 0, bestEdge = double.MaxValue; Vec3d bd = null, br = null;
            double a0 = rand.NextDouble() * Math.PI * 2;
            for (int i = 0; i < 12; i++)
            {
                double ang = a0 + i * Math.PI / 6;
                if (WashLine(ba, p.X, p.Y, p.Z, ang, out var d, out var r, out double edge) && edge < bestEdge) { bestEdge = edge; bestAng = ang; bd = d; br = r; }
            }
            if (bd == null) return false;
            surfPts.Clear();
            int cycles = Math.Max(1, rand.Next(sd.Cycles[0], sd.Cycles[Math.Min(1, sd.Cycles.Length - 1)] + 1));
            surfPts.Add(new SurfPt { P = bd, Kind = 1 });
            surfPts.Add(new SurfPt { P = br, Kind = 2 });
            Vec3d at = br;
            for (int c = 1; c < cycles; c++)
            {
                // a little along the beach, then down again along (nearly) the same line
                double side = bestAng + (rand.NextDouble() < 0.5 ? Math.PI / 2 : -Math.PI / 2), shift = 0.8 + rand.NextDouble() * 1.6;
                double sx = at.X + Math.Sin(side) * shift, sz = at.Z + Math.Cos(side) * shift;
                double sy = Terrain.SurfaceBelow(ba, sx, at.Y + 0.6, sz, 3, water: false);
                if (double.IsNaN(sy) || WetAt(ba, sx, at.Y, sz) || !WalkOk(ba, at.X, at.Y, at.Z, sx, sz)) break;
                if (!WashLine(ba, sx, sy, sz, bestAng + (rand.NextDouble() - 0.5) * 0.5, out var d, out var r, out _)) break;
                surfPts.Add(new SurfPt { P = new Vec3d(sx, sy, sz), Kind = 0 });
                surfPts.Add(new SurfPt { P = d, Kind = 1 });
                surfPts.Add(new SurfPt { P = r, Kind = 2 });
                at = r;
            }
            surfI = 0; surfPause = 0; moveTo = null;
            surfRunsN++;
            Enter(BirdState.Surf);
            if (propagate && sd.Group && Flock != null)
                foreach (var m in Flock.Members)
                    if (m != this && m.entity.Alive && m.Sp?.Surf != null && m.State == BirdState.Ground) m.QueueSurf(0.2 + rand.NextDouble() * 1.8);
            return true;
        }

        void TickSurf(double dt)
        {
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            if (surfPause > 0) { surfPause -= dt; if (surfPause <= 0) Anim("idle"); return; }
            if (surfI >= surfPts.Count) { EndSurf(); return; }
            var pt = surfPts[surfI];
            double dx = pt.P.X - p.X, dz = pt.P.Z - p.Z, d = Math.Sqrt(dx * dx + dz * dz);
            if (d < 0.12)
            {
                surfI++;
                if (pt.Kind == 1) { Anim("peck"); surfPause = Lerp(Sp.Surf.Probe); }   // probes the wet sand where the water has just left it
                return;
            }
            double speed = Sp.Surf.Speed * (pt.Kind == 2 ? 1.4 : 1);
            Anim("walk", (float)Math.Clamp(speed / 1.2, 0.5, 3.4));
            double step = Math.Min(d, speed * dt);
            double nx = p.X + dx / d * step, nz = p.Z + dz / d * step;
            double sy = Terrain.SurfaceBelow(ba, nx, p.Y + 0.6, nz, 3, water: false);
            double surf = WaterSurface(ba, nx, p.Y, nz);
            if (double.IsNaN(sy) || Math.Abs(sy - p.Y) > 1.1 || Terrain.InsideCollision(ba, nx, sy + 0.1, nz) || (!double.IsNaN(surf) && WaterDepth(ba, nx, surf, nz) > 1)) { EndSurf(); return; }
            p.X = nx; p.Z = nz; p.Y = sy;
            p.Yaw = (float)Math.Atan2(dx, dz);
        }

        void EndSurf()
        {
            groundAnchor = entity.Pos.XYZ.Clone();
            Enter(BirdState.Ground);
            activityIn = 1 + rand.NextDouble() * 2.5;
        }

        // ------------------------------------------------------------------ low quartering flight (Sp.Quarter)

        double qLeft, qClock, qPhase, qPeriod, qAlt, qPounceIn, qTurnCool, qDir;
        int quarterN, quarterPouncesN;
        bool quarterPending;

        /// <summary>From a perch or the ground: take off and start quartering.</summary>
        void TakeOffQuarter()
        {
            if (Captive || Sp.Quarter == null) return;
            perch = default;
            Purpose = Purpose.Forage;
            body.Launch(entity.Pos.Yaw, 0.5, 0);
            Enter(BirdState.TakeOff);
            quarterPending = true;
        }

        void BeginQuarter(bool fresh)
        {
            var qd = Sp.Quarter;
            quarterN++;
            qDir = body.Yaw;
            if (fresh)
            {
                qLeft = Lerp(qd.Time); qClock = 0; qPounceIn = 8 + rand.NextDouble() * 8;
            }
            qPhase = rand.NextDouble() * Math.PI * 2;
            qPeriod = Lerp(qd.Leg) * 2;
            qAlt = Lerp(qd.Height);
            qTurnCool = 0;
            Purpose = Purpose.Forage;
            hunt = false;
            Enter(BirdState.Quarter);
        }

        /// <summary>After a pounce (or a hover with nothing seen): back to quartering if there is time left. False = no.</summary>
        bool ResumeQuarter()
        {
            if (Sp.Quarter == null || qLeft < 8 || RainHeavy()) return false;
            if (State != BirdState.Fly) body.Launch(body.Yaw, Sp.Flight.Cruise * 0.6, Sp.Flight.Climb * 0.5);
            BeginQuarter(false);
            return true;
        }

        void TickQuarter(double dt)
        {
            var qd = Sp.Quarter;
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            qLeft -= dt; qClock += dt; qTurnCool -= dt; qPounceIn -= dt;
            if (qLeft <= 0 || RestingNow() || RainHeavy() || body.StuckFor > 1.5) { QuarterEnd(); return; }

            // course: a slow sine either side of the general direction, so it tilts through the turns
            double heading = qDir + Math.Sin(qClock / qPeriod * Math.PI * 2 + qPhase) * qd.Swing * GameMath.DEG2RAD;
            double hx = Math.Sin(heading), hz = Math.Cos(heading);
            double ax = p.X + hx * 14, az = p.Z + hz * 14;
            int here = Terrain.RainTop(ba, p.X, p.Z), ahead = Terrain.RainTop(ba, ax, az), mid = Terrain.RainTop(ba, p.X + hx * 7, p.Z + hz * 7);
            int rise = Math.Max(ahead, mid);
            if (qTurnCool <= 0 && (rise > here + 4 || rise <= 1 || rise > ba.MapSizeY - 20))
            {
                // trees or a ridge ahead: swing round to open ground
                qDir += (rand.NextDouble() < 0.5 ? 1 : -1) * (Math.PI * 0.55 + rand.NextDouble() * 0.7);
                qTurnCool = 3;
                heading = qDir; ax = p.X + Math.Sin(heading) * 14; az = p.Z + Math.Cos(heading) * 14;
                ahead = Terrain.RainTop(ba, ax, az);
            }
            double aimY = Math.Max(ahead, here) + 1 + qAlt;
            var aim = new Vec3d(ax, Math.Min(aimY, ba.MapSizeY - FlightBody.CeilingMargin), az);
            body.Step(p, aim, Sp.Flight.Cruise * qd.SpeedMult, dt, Sp, ba, false, 1.6);
            WingAnim();
            if (rand.NextDouble() < dt * 0.01) Voice(VoiceKind.Call);

            if (qPounceIn <= 0)
            {
                qPounceIn = 9 + rand.NextDouble() * 11;
                if (Sp.Dive != null && Sp.Dive.Target == "ground" && rand.NextDouble() < qd.Pounce
                    && FindHuntSpot(p.XYZ, 4, 16, out var hoverAt, out var target))
                {
                    // the pounce is the dive: a moment's hover (Enter(Hover) keeps it short for a quartering bird), then the drop onto the ground
                    quarterPouncesN++;
                    BeginHunt(hoverAt, target);
                    Enter(BirdState.Fly);
                }
            }
        }

        /// <summary>The flight is over: on to a perch nearby, still in the air.</summary>
        void QuarterEnd()
        {
            var p = entity.Pos.XYZ;
            var np = finder.Find(p, 6, 50, Sp, KindsFor(Purpose.Relocate), entity.EntityId);
            if (np.Valid) { perch = np; Purpose = Purpose.Relocate; finder.Claim(np.Pos, entity.EntityId, 60); }
            else { perch = new Perch { Pos = FarPoint(p, null), Kind = PerchKind.None }; Purpose = Purpose.Leave; }
            Enter(BirdState.Fly);
        }

        // ------------------------------------------------------------------ trunk climbing (Sp.Climb)

        int climbN, climbDir;
        double climbLeft;
        int climbSent;

        /// <summary>Tell the client how to pitch the body on the trunk: +1 head up, -1 head down, 0 level.</summary>
        void SetClimbPose(int dir)
        {
            if (dir == climbSent) return;
            climbSent = dir;
            entity.WatchedAttributes.SetInt("birdsClimb", dir);
        }

        /// <summary>An activity on a trunk: a climb (up, or head first down) or a pause with a peck. False = nothing chosen.</summary>
        bool ClimbActivity()
        {
            var cd = Sp.Climb;
            if (Captive || rand.NextDouble() >= cd.Chance) { SetClimbPose(0); return false; }
            int dir = rand.NextDouble() < cd.Down ? -1 : 1;
            if (climbDir != 0 && rand.NextDouble() < 0.5) dir = climbDir;   // keeps going the way it was going
            climbDir = dir;
            climbLeft = Lerp(cd.Length);
            climbN++;
            SetClimbPose(dir);
            activityIn = climbLeft / Math.Max(0.1, cd.Speed) + 0.3;
            return true;
        }

        /// <summary>Creep along the trunk while the climb lasts (called every tick of a perched bird on a trunk).</summary>
        void ClimbTick(double dt)
        {
            var cd = Sp.Climb;
            if (climbLeft <= 0) { if (anim == "hop") Anim("cling"); return; }
            var ba = entity.World.BlockAccessor;
            double step = Math.Min(climbLeft, cd.Speed * dt);
            double ny = perch.Pos.Y + climbDir * step;
            int bx = (int)Math.Floor(perch.Pos.X + Math.Sin(perch.FaceYaw) * 0.6), bz = (int)Math.Floor(perch.Pos.Z + Math.Cos(perch.FaceYaw) * 0.6);
            var b = ba.GetBlockRaw(bx, (int)Math.Floor(ny), bz, BlockLayersAccess.Solid);
            bool wood = b != null && b.BlockMaterial == EnumBlockMaterial.Wood;
            // up: the trunk goes on and nothing blocks the bird; down: not below the ground
            if (!wood || Terrain.InsideCollision(ba, perch.Pos.X, ny + 0.3, perch.Pos.Z) || (climbDir < 0 && Terrain.SurfaceBelow(ba, perch.Pos.X, ny + 0.2, perch.Pos.Z, 1, water: false) > ny - 0.25))
            {
                climbLeft = 0;
                SetClimbPose(0);
                activityIn = 0.3;
                return;
            }
            perch.Pos = new Vec3d(perch.Pos.X, ny, perch.Pos.Z);
            climbLeft -= step;
            Anim("hop", (float)(cd.Speed / 0.4));
            if (climbLeft <= 0) { SetClimbPose(0); Anim("cling"); activityIn = 0.4 + rand.NextDouble() * 1.5; }
        }

        // ------------------------------------------------------------------ prey alarm

        int alarmedN;

        /// <summary>A raptor has started a stoop: small birds within about 20 m notice and flush (with a short, distance-based delay).</summary>
        void RaiseAlarm(double radius)
        {
            var from = entity.Pos.XYZ;
            var near = entity.World.GetEntitiesAround(from, (float)radius, (float)radius, e => e is EntityBird);
            foreach (var e in near)
            {
                var b = (e as EntityBird)?.Brain;
                if (b == null || b == this || !e.Alive || b.Captive || b.Sp == null || b.Sp.Prey != null || b.Sp.MassG > 900) continue;
                if (b.State == BirdState.Posed || b.State == BirdState.Transit || b.State == BirdState.Under || b.State == BirdState.Dead) continue;
                if (rand.NextDouble() > 0.85) continue;
                double d = e.Pos.DistanceTo(from);
                b.QueueFlush(from, 0.15 + Math.Min(1.0, d * 0.04) + rand.NextDouble() * 0.4);
                alarmedN++;
            }
        }
    }
}
