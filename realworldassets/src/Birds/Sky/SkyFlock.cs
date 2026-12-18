using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.Brain;
using RealWorldAssets.Birds.Entities;
using RealWorldAssets.Birds.Species;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Traffic
{
    /// <summary>
    /// A passing flock: one virtual leader that flies the path (a straight line, a gentle curve, a wheeling S for clouds, or a
    /// glide down to a pond) and slots around it that the members take. Every member computes its place from the leader's
    /// state, so a bird costs a few multiplications per tick, with no searches or checks, and a dead or unticked member
    /// never holds the others up. The leader is advanced once per server tick by whichever member ticks first.
    /// </summary>
    public class SkyFlock
    {
        static long nextId = 1;
        public readonly long Id = nextId++;
        public SpeciesDef Sp;
        public SkyDef Def;
        public string Formation = "v";
        public readonly List<EntityBird> Members = new List<EntityBird>();
        /// <summary>Members at the start (the slot numbers run 0..N-1).</summary>
        public int N;

        // virtual leader
        public double X, Z, Y, Yaw;
        public double Speed;
        public double SpeedMult = 1;
        public double Age;
        double dist;                    // path length flown
        double kappa, kappaAmp, phase;  // curvature (rad per m), wheeling amplitude
        public double BaseY;            // chosen altitude (absolute)
        public double MinClear = 28;
        public double Spacing = 3;
        public double CloudR = 6;
        long stampMs = long.MinValue;
        double probeIn;
        double groundY;
        readonly Random rand;

        // coming down to land on water near the player
        public bool Dropping;
        public Vec3d DropTarget;
        double dropD0, dropStartY;
        public bool Handover;
        public Birds.Flocking.Flock LandFlock;

        public bool Debug;              // a test flock from /rw birds sky: lives until it is 150 m away
        public string Kind = "";        // migrate, commute, test

        long callAtMs;

        /// <summary>One bird of the flock at a time, every 3 to 7 s (BirdsConfig.VoiceFrequency scales it).</summary>
        public bool MayCall(long nowMs, Random rand)
        {
            double often = Core.BirdsConfig.Current.VoiceFrequency;
            if (often <= 0 || nowMs < callAtMs) return false;
            callAtMs = nowMs + (long)((3 + rand.NextDouble() * 4) * 1000 / often);
            return true;
        }

        public SkyFlock(SpeciesDef sp, SkyDef def, string formation, int n, Random rand)
        {
            Sp = sp; Def = def; Formation = formation; N = n; this.rand = rand;
            Spacing = Math.Max(3.0, sp.LengthM * 3.5);
            CloudR = 2 + Math.Sqrt(n) * 1.5;
            phase = rand.NextDouble() * 6.28;
        }

        public void Start(double x, double z, double y, double yaw, double speed)
        {
            X = x; Z = z; Y = BaseY = groundY = y; Yaw = yaw; Speed = speed;
            if (Formation == "cloud") kappaAmp = 0.010 + rand.NextDouble() * 0.006;
            else kappa = (rand.NextDouble() - 0.5) * 2 / 1500.0;
        }

        /// <summary>Glide down to land at target: straight there, descending along the way.</summary>
        public void StartDrop(Vec3d target, double startX, double startZ, double startY, double speed)
        {
            Dropping = true; DropTarget = target;
            dropD0 = Math.Max(20, Math.Sqrt((target.X - startX) * (target.X - startX) + (target.Z - startZ) * (target.Z - startZ)));
            dropStartY = startY;
            Start(startX, startZ, startY, Math.Atan2(target.X - startX, target.Z - startZ), speed);
        }

        public void Startle() { SpeedMult = Math.Max(SpeedMult, 1.35); }

        /// <summary>Advance the leader to now (once per tick, whoever asks first).</summary>
        public void Update(long nowMs, IBlockAccessor ba)
        {
            if (stampMs != long.MinValue && nowMs - stampMs < 20) return;
            double dt = stampMs == long.MinValue ? 0 : Math.Min(0.3, (nowMs - stampMs) / 1000.0);
            if (nowMs < stampMs) dt = 0;
            stampMs = nowMs;
            Age += dt;
            if (SpeedMult > 1) SpeedMult = Math.Max(1, SpeedMult - dt * 0.06);
            double v = Speed * SpeedMult, ds = v * dt;
            dist += ds;

            if (Dropping)
            {
                double dx = DropTarget.X - X, dz = DropTarget.Z - Z;
                double want = Math.Atan2(dx, dz);
                Yaw += Math.Clamp(GameMath.AngleRadDistance((float)Yaw, (float)want), -0.6 * dt, 0.6 * dt);
                double left = Math.Sqrt(dx * dx + dz * dz);
                double prog = Math.Clamp(1 - left / dropD0, 0, 1);
                double wantY = dropStartY + (DropTarget.Y + 10 - dropStartY) * prog;
                Y += Math.Clamp(wantY - Y, -5 * dt, 3 * dt);
                if (prog >= 0.8) Handover = true;
                if (left < 12) Handover = true;
            }
            else
            {
                double k = kappaAmp > 0 ? kappaAmp * Math.Sin(dist * 0.021 + phase) : kappa;
                Yaw += k * ds;

                // keep clear of the ground ahead: the rain map is the tree tops; probed twice a second
                if ((probeIn -= dt) <= 0)
                {
                    probeIn = 0.5;
                    double g = double.NaN;
                    for (int i = 0; i < 2; i++)
                    {
                        int px = (int)Math.Floor(X + Math.Sin(Yaw) * 50 * i), pz = (int)Math.Floor(Z + Math.Cos(Yaw) * 50 * i);
                        if (ba.GetMapChunkAtBlockPos(new BlockPos(px, 1, pz)) == null) continue;
                        int h = ba.GetRainMapHeightAt(px, pz);
                        if (double.IsNaN(g) || h > g) g = h;
                    }
                    if (!double.IsNaN(g)) groundY = g;
                }
                double wantY = Math.Max(BaseY, groundY + MinClear);
                Y += Math.Clamp(wantY - Y, -2.5 * dt, 3.5 * dt);
            }
            X += Math.Sin(Yaw) * ds;
            Z += Math.Cos(Yaw) * ds;
        }

        // ------------------------------------------------------------------ slots

        static double Noise(int i, int k) { double s = Math.Sin(i * 12.9898 + k * 78.233) * 43758.5453; return s - Math.Floor(s); }

        /// <summary>Where slot i sits relative to the leader: lat to its right, back behind it, up over it (metres).</summary>
        public void Offset(int i, double t, out double lat, out double back, out double up)
        {
            double S = Spacing;
            switch (Formation)
            {
                case "line":
                    {
                        int rows = N > 16 ? 2 : 1;
                        int k = i / rows, row = i % rows;
                        back = k * S * 1.15;
                        lat = Math.Sin(k * 0.5 + t * 0.45) * S * 0.9 + (row - (rows - 1) * 0.5) * S * 1.6;
                        up = Math.Sin(k * 0.45 - t * 1.1) * S * 0.3;
                        break;
                    }
                case "cloud":
                    {
                        double R = CloudR * (1 + 0.22 * Math.Sin(t * 0.55 + i * 0.07));
                        lat = (Noise(i, 1) * 2 - 1) * R + Math.Sin(t * 1.3 + i) * 1.2;
                        back = (Noise(i, 2) * 2 - 1) * R * 1.5 + Math.Sin(t * 0.9 + i * 1.7) * 1.5;
                        up = (Noise(i, 3) * 2 - 1) * R * 0.45 + Math.Sin(t * 1.7 + i * 2.3) * 0.8;
                        break;
                    }
                default: // v
                    {
                        if (i == 0) { lat = back = up = 0; break; }
                        int side = (i & 1) == 1 ? -1 : 1, rank = (i + 1) / 2;
                        back = rank * S * 1.25;
                        lat = side * rank * S * 0.85 + Math.Sin(t * 0.7 + i * 2.1) * S * 0.12;
                        up = Math.Sin(t * 0.8 + i * 1.3) * 0.35;
                        break;
                    }
            }
        }

        /// <summary>World position and heading of slot i now.</summary>
        public void Slot(int i, out double x, out double y, out double z, out double yaw)
        {
            Offset(i, Age, out double lat, out double back, out double up);
            double s = Math.Sin(Yaw), c = Math.Cos(Yaw);
            x = X + c * lat - s * back;
            z = Z - s * lat - c * back;
            y = Y + up;
            yaw = Yaw;
            if (Formation == "cloud") yaw += Math.Sin(Age * 1.7 + i * 0.9) * 0.3;
        }
    }
}
