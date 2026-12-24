using System;
using RealWorldAssets.Birds.Core;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Birds.Integration
{
    /// <summary>
    /// Modern Arsenal broadcasts every shot and explosion on the event bus as "modernarsenal:noise" (contract bridge = 1:
    /// x, y, z (double), radius (float, blocks), suppressed (bool), kind (shot|launch|explosion|flash), entityId, item).
    /// Birds inside the radius flush, the nearer ones first (sound travels 343 m/s, plus a reaction time). No assembly
    /// reference: when Modern Arsenal is not installed nothing ever arrives.
    /// </summary>
    public static class ArsenalNoise
    {
        public const string EventName = "modernarsenal:noise";
        static ICoreServerAPI sapi;
        static long lastWarnMs;

        public static void Register(ICoreServerAPI api)
        {
            sapi = api;
            api.Event.RegisterEventBusListener(OnNoise, 0.5, EventName);
        }

        /// <summary>Lets go of the server at world close (single player keeps statics into the next world).</summary>
        public static void Release() => sapi = null;

        static void OnNoise(string eventName, ref EnumHandling handling, IAttribute data)
        {
            handling = EnumHandling.PassThrough;
            try
            {
                if (!BirdsConfig.Current.ArsenalNoiseFlush || data is not ITreeAttribute t || BirdsMod.Population == null) return;
                var origin = new Vec3d(t.GetDouble("x"), t.GetDouble("y"), t.GetDouble("z"));
                double radius = t.GetFloat("radius", 48);
                string kind = t.GetString("kind", "shot");
                bool suppressed = t.GetBool("suppressed");
                Flush(origin, radius, kind, suppressed);
            }
            catch (Exception e)
            {
                long now = Environment.TickCount64;
                if (now - lastWarnMs > 10000) { lastWarnMs = now; sapi?.Logger.Warning("[birds] modernarsenal:noise handler failed: {0}", e.Message); }
            }
        }

        /// <summary>Flush every bird that hears a noise. Also used by /rw birds noise for testing.</summary>
        public static int Flush(Vec3d origin, double radius, string kind, bool suppressed)
        {
            // birds hear (and fear) gunfire further than creatures notice it: a shot carries far in open country
            double r = radius * (kind == "explosion" ? 1.6 : 1.25) * (suppressed ? 0.33 : 1);
            int n = 0;
            var rand = sapi?.World.Rand;
            if (rand == null || BirdsMod.Population == null) return 0;
            foreach (var b in BirdsMod.Population.Live)
            {
                if (!b.Alive || b.Brain == null || b.Brain.Sp == null) continue;
                double d = b.Pos.DistanceTo(origin);
                if (d > r * b.Brain.Sp.Flush.NoiseSensitivity) continue;
                double delay = d / 343.0 + 0.05 + rand.NextDouble() * 0.25;
                b.Brain.QueueFlush(origin, delay);
                n++;
            }
            return n;
        }
    }
}
