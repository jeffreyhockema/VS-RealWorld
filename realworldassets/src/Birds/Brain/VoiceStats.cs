using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>Counts what the birds voice (/rw birds voices): all of it, and what a player was near enough to hear. Server main thread only.</summary>
    public static class VoiceStats
    {
        static readonly Dictionary<string, int> heard = new Dictionary<string, int>();
        static readonly int[] all = new int[5], near = new int[5];
        static long sinceMs = -1;

        public static void Reset(long nowMs)
        {
            heard.Clear(); Array.Clear(all); Array.Clear(near); sinceMs = nowMs;
        }

        public static void Count(Entity e, string species, int kind, double range)
        {
            if (sinceMs < 0) sinceMs = e.World.ElapsedMilliseconds;
            all[kind]++;
            foreach (var p in PlayerCache.Get(e.World))
            {
                if (p.Entity == null || p.Entity.Pos.DistanceTo(e.Pos.XYZ) > range) continue;
                near[kind]++;
                heard[species] = (heard.TryGetValue(species, out int n) ? n : 0) + 1;
                break;
            }
        }

        public static string Report(long nowMs)
        {
            double min = sinceMs < 0 ? 0 : (nowMs - sinceMs) / 60000.0;
            if (min <= 0) return "Bird voices: nothing counted yet.";
            var sb = new StringBuilder();
            sb.AppendFormat(System.Globalization.CultureInfo.InvariantCulture, "Bird voices in {0:0.0} min: heard {1:0.0} a minute (songs {2}, calls {3}, alarms {4}, drums {5}), all {6:0.0} a minute. Heard:",
                min, near.Sum() / min, near[1], near[2], near[3], near[4], all.Sum() / min);
            foreach (var kv in heard.OrderByDescending(k => k.Value).Take(12)) sb.Append(' ').Append(kv.Key).Append(' ').Append(kv.Value);
            return sb.ToString();
        }
    }
}
