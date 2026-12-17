using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>
    /// Species quirks that need a state or a few helpers of their own:
    /// wading (Sp.Wade, the American dipper): from its rock or the bank it walks into a stream no deeper than Wade.MaxDepth, forages
    /// along the bottom under water and walks back out, with runs of body-bobbing between; and night song
    /// (Sp.Activity.NightSong, the northern mockingbird: some males sing all night in spring and early summer).
    /// </summary>
    public partial class EntityBehaviorBirdBrain
    {
        // ------------------------------------------------------------------ wading (Sp.Wade)

        int bobLeft;
        readonly List<Vec3d> wadePts = new List<Vec3d>();
        int wadeI;
        double wadePause;
        bool wadeFromGround;
        Vec3d wadeStart;

        /// <summary>An idle moment on a rock or the bank: a run of bobs (alert / idle every third of a second), or a wade. False = nothing chosen.</summary>
        bool WadeActivity()
        {
            var wd = Sp.Wade;
            if (Captive) return false;
            if (bobLeft > 0)
            {
                bobLeft--;
                Anim(bobLeft % 2 == 0 ? "alert" : "idle");
                activityIn = 0.25 + rand.NextDouble() * 0.2;
                return true;
            }
            double r = rand.NextDouble();
            if (r < wd.Chance) return StartWade();
            if (r < wd.Chance + wd.Bob) { bobLeft = 4 + rand.Next(6); return WadeActivity(); }
            return false;
        }

        /// <summary>Water here: surface block's depth in 1..MaxDepth, a bed under it. bed = the height the bird walks at.</summary>
        bool WadeCell(IBlockAccessor ba, double x, double yRef, double z, out double bed)
        {
            bed = 0;
            double surf = WaterSurface(ba, x, yRef, z);
            if (double.IsNaN(surf)) return false;
            int depth = WaterDepth(ba, x, surf, z);
            if (depth < 1 || depth > Sp.Wade.MaxDepth) return false;
            bed = Terrain.SurfaceBelow(ba, x, surf, z, depth + 1, water: false);
            return !double.IsNaN(bed) && bed >= surf - depth - 0.2 && !Terrain.InsideCollision(ba, x, bed + 0.1, z);
        }

        /// <summary>A walk in a straight line over ground and stream bed: no step over a block high, nothing in the way.</summary>
        static bool WalkOk(IBlockAccessor ba, double x0, double y0, double z0, double x1, double z1)
        {
            double dx = x1 - x0, dz = z1 - z0, d = Math.Sqrt(dx * dx + dz * dz);
            int n = Math.Max(1, (int)Math.Ceiling(d / 0.5));
            double cy = y0;
            for (int i = 1; i <= n; i++)
            {
                double x = x0 + dx * i / n, z = z0 + dz * i / n;
                double sy = Terrain.SurfaceBelow(ba, x, cy + 0.6, z, 3, water: false);
                if (double.IsNaN(sy) || Math.Abs(sy - cy) > 1.05 || Terrain.InsideCollision(ba, x, sy + 0.1, z)) return false;
                cy = sy;
            }
            return true;
        }

        bool StartWade()
        {
            var wd = Sp.Wade;
            var ba = entity.World.BlockAccessor;
            var p = entity.Pos;
            for (int i = 0; i < 16; i++)
            {
                double a = rand.NextDouble() * Math.PI * 2, d = Lerp(wd.Distance);
                double x = p.X + Math.Sin(a) * d, z = p.Z + Math.Cos(a) * d;
                if (!WadeCell(ba, x, p.Y, z, out double by) || !WalkOk(ba, p.X, p.Y, p.Z, x, z)) continue;
                var pts = new List<Vec3d> { new Vec3d(x, by, z) };
                double budget = Lerp(wd.Time) * wd.Speed, cx = x, cz = z, cy = by, dir = a;
                while (budget > 0 && pts.Count < 9)
                {
                    double leg = 0.8 + rand.NextDouble() * 1.6;
                    bool ok = false;
                    for (int k = 0; k < 4 && !ok; k++)
                    {
                        double ang = dir + (rand.NextDouble() - 0.5) * 2.4, nx = cx + Math.Sin(ang) * leg, nz = cz + Math.Cos(ang) * leg;
                        if (!WadeCell(ba, nx, cy, nz, out double nb) || !WalkOk(ba, cx, cy, cz, nx, nz)) continue;
                        pts.Add(new Vec3d(nx, nb, nz)); cx = nx; cz = nz; cy = nb; dir = ang; ok = true;
                    }
                    if (!ok) break;
                    budget -= leg;
                }
                // back out the way it came, to where it stood
                if (!WalkOk(ba, cx, cy, cz, p.X, p.Z)) pts.RemoveRange(1, pts.Count - 1);
                wadePts.Clear(); wadePts.AddRange(pts);
                wadePts.Add(p.XYZ.Clone());
                wadeStart = p.XYZ.Clone();
                wadeFromGround = State == BirdState.Ground;
                wadeI = 0; wadePause = 0; moveTo = null;
                Enter(BirdState.Wade);
                return true;
            }
            return false;
        }

        void TickWade(double dt)
        {
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            if (wadePause > 0) { wadePause -= dt; return; }
            if (wadeI >= wadePts.Count) { EndWade(false); return; }
            var t = wadePts[wadeI];
            double dx = t.X - p.X, dz = t.Z - p.Z, d = Math.Sqrt(dx * dx + dz * dz);
            if (d < 0.12)
            {
                wadeI++;
                // pause at the bottom points (not the last, the way out) to pick at the stones
                if (wadeI < wadePts.Count && rand.NextDouble() < 0.7) { Anim("peck"); wadePause = 0.35 + rand.NextDouble() * 0.7; }
                return;
            }
            Anim("walk", (float)Math.Max(0.5, Sp.Wade.Speed / 1.2));
            double step = Math.Min(d, Sp.Wade.Speed * dt);
            double nx = p.X + dx / d * step, nz = p.Z + dz / d * step;
            double sy = Terrain.SurfaceBelow(ba, nx, p.Y + 0.6, nz, 3, water: false);
            if (double.IsNaN(sy) || Math.Abs(sy - p.Y) > 1.1 || Terrain.InsideCollision(ba, nx, sy + 0.1, nz)) { EndWade(true); return; }
            p.X = nx; p.Z = nz; p.Y = sy;
            p.Yaw = (float)Math.Atan2(dx, dz);
        }

        /// <summary>Back on the spot it started from (stopped short: it flies back to it).</summary>
        void EndWade(bool aborted)
        {
            if (aborted && entity.Pos.DistanceTo(wadeStart) > 1.5 && perch.Valid)
            {
                TakeOffTo(perch, Purpose.Relocate);
                return;
            }
            if (wadeFromGround) { entity.Pos.SetPos(wadeStart); Enter(BirdState.Ground); }
            else StartPerched(perch);
            activityIn = 0.5 + rand.NextDouble() * 1.5;
        }

        // ------------------------------------------------------------------ night song (Sp.Activity.NightSong)

        bool nightSingerKnown, nightSinger;

        /// <summary>Is this bird one that sings at night, and is it the season? (Which birds: a fixed share, by entity id.)</summary>
        bool NightSongActive()
        {
            var ns = Sp.Activity.NightSong;
            if (ns == null) return false;
            if (!nightSingerKnown)
            {
                nightSingerKnown = true;
                nightSinger = ((ulong)entity.EntityId * 2654435761UL >> 9) % 100UL < (ulong)(ns.Share * 100);
            }
            if (!nightSinger) return false;
            float rel = entity.World.Calendar.GetSeasonRel(entity.Pos.AsBlockPos);
            return ns.Active((int)(rel * 12) % 12 + 1);
        }

        /// <summary>Perched and singing through the night: it neither sleeps nor moves on.</summary>
        bool NightSinging() => State == BirdState.Perched && Sp.Activity.NightSong != null && Light() < 0.25f && NightSongActive();
    }
}
