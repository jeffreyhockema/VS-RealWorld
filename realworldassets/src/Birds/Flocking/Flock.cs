using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.Brain;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Flocking
{
    /// <summary>
    /// A group of birds of one species that moves as one: the leader decides where to go, the others follow with small
    /// delays and pick their own spot near the leader's; one bird's alarm spooks them all. Server only, not persisted
    /// (birds are not stored with chunks).
    /// </summary>
    public class Flock
    {
        static long nextId = 1;
        public readonly long Id = nextId++;
        public readonly List<EntityBehaviorBirdBrain> Members = new List<EntityBehaviorBirdBrain>();
        public double Spacing = 1.5;
        public bool Tight;   // true flockers (juncos, blackbirds, crows, mallards); false = loose family group

        long lastAlarmMs = -100000;

        public EntityBehaviorBirdBrain Leader
        {
            get
            {
                foreach (var m in Members) if (m.entity.Alive && m.entity.State != Vintagestory.API.Common.EnumEntityState.Despawned) return m;
                return null;
            }
        }

        public void Add(EntityBehaviorBirdBrain b)
        {
            if (!Members.Contains(b)) Members.Add(b);
            b.Flock = this;
        }

        public void Remove(EntityBehaviorBirdBrain b)
        {
            Members.Remove(b);
            if (b.Flock == this) b.Flock = null;
        }

        public bool IsLeader(EntityBehaviorBirdBrain b) => Leader == b;

        /// <summary>Spread an alarm: every member flushes after a short, distance-based reaction delay.</summary>
        public void Alarm(EntityBehaviorBirdBrain from, Vec3d threat, long nowMs, Random rand)
        {
            if (nowMs - lastAlarmMs < 1500) return;
            lastAlarmMs = nowMs;
            foreach (var m in Members)
            {
                if (m == from || !m.entity.Alive) continue;
                double d = m.entity.Pos.DistanceTo(from.entity.Pos.XYZ);
                double delay = 0.08 + Math.Min(1.2, d * 0.05) + rand.NextDouble() * 0.25;
                m.QueueFlush(threat, delay, true);
            }
        }

        /// <summary>The leader is leaving for <paramref name="dest"/>: members follow.</summary>
        public void Follow(EntityBehaviorBirdBrain leader, Vec3d dest, string purpose, Random rand)
        {
            int i = 0;
            foreach (var m in Members)
            {
                if (m == leader || !m.entity.Alive) continue;
                double delay = (Tight ? 0.15 : 0.6) + i++ * (Tight ? 0.08 : 0.5) + rand.NextDouble() * (Tight ? 0.3 : 2.0);
                m.QueueFollow(dest, purpose, delay);
            }
        }

        /// <summary>Horizontal separation push (m/s) away from close flock mates, written into <paramref name="result"/> (no allocation).</summary>
        public Vec3d Separation(EntityBehaviorBirdBrain me, Vec3d result)
        {
            double sx = 0, sz = 0, sy = 0;
            var p = me.entity.Pos;
            double r = Spacing * 1.4;
            foreach (var m in Members)
            {
                if (m == me || !m.entity.Alive) continue;
                var q = m.entity.Pos;
                double dx = p.X - q.X, dy = p.Y - q.Y, dz = p.Z - q.Z;
                double d2 = dx * dx + dy * dy + dz * dz;
                if (d2 > r * r || d2 < 1e-6) continue;
                double d = Math.Sqrt(d2);
                double k = (r - d) / r * 3.0 / d;
                sx += dx * k; sz += dz * k; sy += dy * k;
            }
            return result.Set(sx, sy, sz);
        }

        public Vec3d Center()
        {
            double x = 0, y = 0, z = 0; int n = 0;
            foreach (var m in Members)
            {
                if (!m.entity.Alive) continue;
                x += m.entity.Pos.X; y += m.entity.Pos.Y; z += m.entity.Pos.Z; n++;
            }
            return n == 0 ? null : new Vec3d(x / n, y / n, z / n);
        }
    }
}
