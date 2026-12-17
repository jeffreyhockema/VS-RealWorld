using System;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Flight
{
    public enum WingMode : byte { Flap, Glide, Bound, Soar, Hover }

    /// <summary>
    /// Kinematic flight of one bird (server). Velocity in m/s; yaw in VS convention (forward = (sin yaw, cos yaw) in x/z).
    /// Steers toward a target with limited turn rate, climb and sink rates, avoids blocks by probing ahead, and runs the
    /// species' wing rhythm (direct flapping with glides, bounding bursts, flap-glide, soaring, hovering).
    /// </summary>
    public class FlightBody
    {
        /// <summary>Flight stays this far under the top of the world (blocks).</summary>
        public const double CeilingMargin = 8;

        public Vec3d Vel = new Vec3d();
        public double Yaw;
        public double Speed;            // horizontal speed
        public WingMode Wings = WingMode.Flap;
        public bool Blocked;            // last step could not move as wanted

        double rhythmT;                 // time inside the current wing phase
        double rhythmLen;               // length of the current wing phase
        double boundBob;                // vertical bias of the bounding rhythm (m/s)
        double avoidYaw;                // remembered avoidance offset (rad), decays
        double stuckT;

        readonly Random rand;

        public FlightBody(Random rand) { this.rand = rand; }

        public void Launch(double yaw, double speed, double climb)
        {
            Yaw = yaw;
            Speed = speed;
            Vel.Set(Math.Sin(yaw) * speed, climb, Math.Cos(yaw) * speed);
            rhythmT = 0; rhythmLen = 0.5; Wings = WingMode.Flap; avoidYaw = 0; stuckT = 0;
        }

        /// <summary>
        /// One step toward <paramref name="target"/>. Returns the distance left. <paramref name="arrive"/> slows down near the
        /// target (landing approach). <paramref name="minClear"/> keeps that much height above the ground unless arriving.
        /// <paramref name="extra"/> is an additional horizontal steering vector (flock separation), m/s.
        /// </summary>
        public double Step(EntityPos pos, Vec3d target, double desiredSpeed, double dt, SpeciesDef sp, IBlockAccessor ba,
                           bool arrive, double minClear, Vec3d extra = null, bool allowGlide = true)
        {
            var fl = sp.Flight;
            double dx = target.X - pos.X, dy = Math.Min(target.Y, ba.MapSizeY - CeilingMargin) - pos.Y, dz = target.Z - pos.Z;
            double dh = Math.Sqrt(dx * dx + dz * dz);
            double dist = Math.Sqrt(dh * dh + dy * dy);

            // ---- desired horizontal heading
            double wantYaw = dh > 0.05 ? Math.Atan2(dx, dz) : Yaw;
            if (extra != null && (extra.X != 0 || extra.Z != 0))
            {
                double fx = Math.Sin(wantYaw) * Math.Max(1, desiredSpeed) + extra.X;
                double fz = Math.Cos(wantYaw) * Math.Max(1, desiredSpeed) + extra.Z;
                wantYaw = Math.Atan2(fx, fz);
            }

            // ---- obstacle probing (ahead, at our level and at the level we're heading to)
            double look = Math.Max(1.5, Speed * 0.7);
            double climbBias = 0;
            if (!arrive || dist > 2.5)
            {
                if (Probe(ba, pos, Yaw + avoidYaw, look, Vel.Y))
                {
                    // try alternatives, alternating sides, wider and wider
                    double found = double.NaN;
                    for (int i = 1; i <= 6 && double.IsNaN(found); i++)
                    {
                        double off = i * 0.4 * (i % 2 == 0 ? -1 : 1);
                        if (!Probe(ba, pos, Yaw + avoidYaw + off, look, Vel.Y)) found = avoidYaw + off;
                    }
                    if (double.IsNaN(found)) { climbBias = fl.Climb * 1.5; avoidYaw *= 0.5; }
                    else avoidYaw = found;
                }
                else
                {
                    avoidYaw *= Math.Max(0, 1 - dt * 1.5);
                }
            }
            else avoidYaw = 0;

            double turnMax = fl.TurnRate * GameMath.DEG2RAD * dt * (arrive && dist < 4 ? 1.8 : 1);
            double dYaw = GameMath.AngleRadDistance((float)Yaw, (float)(wantYaw + avoidYaw));
            Yaw += Math.Clamp(dYaw, -turnMax, turnMax);
            Yaw = GameMath.Mod((float)Yaw, GameMath.TWOPI);

            // ---- speed
            double want = desiredSpeed;
            if (arrive)
            {
                // brake so we reach the target slowly: v = sqrt(2 a d) with a comfortable deceleration
                double brake = Math.Sqrt(2 * 3.0 * Math.Max(0, dist - 0.2)) + 0.4;
                want = Math.Min(want, brake);
            }
            // sharp turns cost speed
            want *= 1 - 0.35 * Math.Min(1, Math.Abs(dYaw) / Math.PI);
            double acc = want > Speed ? 5.0 : 7.0;
            Speed += Math.Clamp(want - Speed, -acc * dt, acc * dt);

            // ---- vertical: aim at the target height along the remaining distance, respect ground clearance
            double vyWant;
            if (arrive) vyWant = dy / Math.Max(0.25, dist / Math.Max(0.5, Speed + 0.5));
            else vyWant = dy * 0.9;
            if (minClear > 0 && !(arrive && dist < 6))
            {
                int gx = (int)Math.Floor(pos.X + Math.Sin(Yaw) * look), gz = (int)Math.Floor(pos.Z + Math.Cos(Yaw) * look);
                double groundAhead = Math.Max(ba.GetRainMapHeightAt(gx, gz), ba.GetRainMapHeightAt((int)Math.Floor(pos.X), (int)Math.Floor(pos.Z))) + 1;
                double clear = pos.Y - groundAhead;
                if (clear < minClear) vyWant = Math.Max(vyWant, (minClear - clear) * 1.5 + 0.5);
            }
            vyWant += climbBias;

            // ---- wing rhythm
            UpdateRhythm(dt, sp, vyWant, allowGlide && !arrive);
            vyWant += boundBob;

            double climb = fl.Climb * (Wings == WingMode.Flap || Wings == WingMode.Hover ? 1 : 0.4);
            double sink = fl.Sink * (Wings == WingMode.Bound ? 1.6 : 1);
            vyWant = Math.Clamp(vyWant, -sink, climb + climbBias);
            Vel.Y += Math.Clamp(vyWant - Vel.Y, -6 * dt, 6 * dt);
            Vel.X = Math.Sin(Yaw) * Speed;
            Vel.Z = Math.Cos(Yaw) * Speed;

            // ---- integrate with collision: never enter a collision box
            double nx = pos.X + Vel.X * dt, ny = pos.Y + Vel.Y * dt, nz = pos.Z + Vel.Z * dt;
            Blocked = false;
            if (Terrain.InsideCollision(ba, pos.X, pos.Y + 0.05, pos.Z))
            {
                // already inside something (placed in, or the world changed around us): pop out upward
                Blocked = true;
                nx = pos.X; nz = pos.Z; ny = Math.Max(pos.Y, Terrain.RainTop(ba, pos.X, pos.Z) + 1.05);
                for (int i = 1; i <= 6; i++)
                    if (!Terrain.InsideCollision(ba, pos.X, Math.Floor(pos.Y) + i + 0.05, pos.Z)) { ny = Math.Floor(pos.Y) + i + 0.05; break; }
            }
            else if (!Terrain.InsideCollision(ba, nx, ny + 0.05, nz) && SweptHit(ba, pos, nx, ny, nz, out double sx2, out double sy2, out double sz2))
            {
                // fast step: the end point is clear but something thin (a one-block leaf wall) lies between; stop before it
                Blocked = true;
                nx = sx2; ny = sy2; nz = sz2; Speed *= 0.3;
                avoidYaw += (rand.NextDouble() < 0.5 ? -1 : 1) * Math.PI * 0.5;
            }
            else if (Terrain.InsideCollision(ba, nx, ny + 0.05, nz))
            {
                Blocked = true;
                if (!Terrain.InsideCollision(ba, pos.X, ny + 0.05, pos.Z)) { nx = pos.X; nz = pos.Z; Speed *= 0.5; }
                else if (!Terrain.InsideCollision(ba, nx, pos.Y + 0.05, nz)) { ny = pos.Y; Vel.Y = 0; }
                else
                {
                    // boxed in ahead: stop, turn away, and go up (or down) only where there is room
                    nx = pos.X; nz = pos.Z; Speed *= 0.3;
                    double up = pos.Y + Math.Max(0.5, fl.Climb) * dt, down = pos.Y - Math.Max(0.5, fl.Sink) * dt;
                    if (!Terrain.InsideCollision(ba, pos.X, up + 0.25, pos.Z)) { ny = up; Vel.Y = fl.Climb; }
                    else if (!Terrain.InsideCollision(ba, pos.X, down + 0.05, pos.Z)) { ny = down; Vel.Y = -fl.Sink; }
                    else { ny = pos.Y; Vel.Y = 0; }
                    avoidYaw += (rand.NextDouble() < 0.5 ? -1 : 1) * Math.PI * 0.5;
                }
            }
            stuckT = Blocked ? stuckT + dt : 0;
            pos.X = nx; pos.Y = ny; pos.Z = nz;
            pos.Yaw = (float)Yaw;
            return dist;
        }

        /// <summary>Seconds we have been blocked in a row (used to give up a target).</summary>
        public double StuckFor => stuckT;

        /// <summary>Samples the move every 0.4 m; true when a sample is inside a collision box (hit = the last free point before it).</summary>
        static bool SweptHit(IBlockAccessor ba, EntityPos pos, double nx, double ny, double nz, out double hx, out double hy, out double hz)
        {
            hx = nx; hy = ny; hz = nz;
            double dx = nx - pos.X, dy = ny - pos.Y, dz = nz - pos.Z;
            double len = Math.Sqrt(dx * dx + dy * dy + dz * dz);
            if (len <= 0.8) return false;
            int n = (int)Math.Ceiling(len / 0.4);
            for (int i = 1; i < n; i++)
            {
                double f = i / (double)n;
                if (Terrain.InsideCollision(ba, pos.X + dx * f, pos.Y + dy * f + 0.05, pos.Z + dz * f))
                {
                    double g = (i - 1) / (double)n;
                    hx = pos.X + dx * g; hy = pos.Y + dy * g; hz = pos.Z + dz * g;
                    return true;
                }
            }
            return false;
        }

        bool Probe(IBlockAccessor ba, EntityPos pos, double yaw, double look, double vy)
        {
            double sx = Math.Sin(yaw), sz = Math.Cos(yaw);
            double t = look / Math.Max(1, Speed);
            for (double f = 0.5; f <= 1.01; f += 0.5)
            {
                double px = pos.X + sx * look * f, pz = pos.Z + sz * look * f;
                double py = pos.Y + 0.15 + vy * t * f;
                if (Terrain.Blocks(ba, px, py, pz)) return true;
            }
            return false;
        }

        void UpdateRhythm(double dt, SpeciesDef sp, double vyWant, bool allowGlide)
        {
            var fl = sp.Flight;
            rhythmT += dt;
            boundBob = 0;
            switch (fl.Style)
            {
                case "bounding":
                    if (rhythmT >= rhythmLen)
                    {
                        rhythmT = 0;
                        bool toBound = Wings == WingMode.Flap && vyWant < fl.Climb * 0.8;
                        Wings = toBound ? WingMode.Bound : WingMode.Flap;
                        rhythmLen = (toBound ? fl.BoundS : fl.BurstS) * (0.8 + 0.4 * rand.NextDouble());
                    }
                    boundBob = Wings == WingMode.Flap ? 1.2 : -1.4;
                    break;

                case "soar":
                    // soarers flap only to climb out of a stall; otherwise glide/soar
                    if (rhythmT >= rhythmLen)
                    {
                        rhythmT = 0;
                        bool needFlap = vyWant > 0.8 && Speed < sp.Flight.Cruise * 0.9;
                        Wings = needFlap ? WingMode.Flap : (Speed > sp.Flight.Cruise * 1.1 ? WingMode.Glide : WingMode.Soar);
                        rhythmLen = needFlap ? 0.8 + rand.NextDouble() : 1.5 + rand.NextDouble() * 2;
                    }
                    break;

                case "hover":
                    Wings = WingMode.Hover;
                    break;

                default: // direct, flapglide, waterfowl
                    if (rhythmT >= rhythmLen)
                    {
                        rhythmT = 0;
                        double glideShare = fl.Style == "flapglide" ? Math.Max(0.35, fl.GlideShare) : fl.GlideShare;
                        bool glide = allowGlide && vyWant < 0.5 && rand.NextDouble() < glideShare;
                        Wings = glide ? WingMode.Glide : WingMode.Flap;
                        rhythmLen = glide ? 0.6 + rand.NextDouble() * (fl.Style == "flapglide" ? 2.0 : 0.8)
                                          : 0.8 + rand.NextDouble() * 1.6;
                    }
                    break;
            }
        }

        /// <summary>Hold position in the air (hummingbird hover / heron hang) drifting toward a point.</summary>
        public void HoverStep(EntityPos pos, Vec3d at, double dt, double maxSpeed, IBlockAccessor ba)
        {
            double dx = at.X - pos.X, dy = at.Y - pos.Y, dz = at.Z - pos.Z;
            double k = Math.Min(1, dt * 3);
            Vel.X += (Math.Clamp(dx * 2, -maxSpeed, maxSpeed) - Vel.X) * k;
            Vel.Y += (Math.Clamp(dy * 2, -maxSpeed, maxSpeed) - Vel.Y) * k;
            Vel.Z += (Math.Clamp(dz * 2, -maxSpeed, maxSpeed) - Vel.Z) * k;
            double nx = pos.X + Vel.X * dt, ny = pos.Y + Vel.Y * dt, nz = pos.Z + Vel.Z * dt;
            if (!Terrain.InsideCollision(ba, nx, ny + 0.05, nz)) { pos.X = nx; pos.Y = ny; pos.Z = nz; }
            Speed = Math.Sqrt(Vel.X * Vel.X + Vel.Z * Vel.Z);
            Wings = WingMode.Hover;
        }
    }
}
