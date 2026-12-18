using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.Core;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>
    /// Keeps the birds of one place from all singing at once: a bird may only start a song or call when none near it has just
    /// started one, longer for its own species (a neighbour answers, it does not talk over) and over as far as that species
    /// carries: the crows of a whole valley do not all call at once. Wide gaps by night, short ones in
    /// the dawn chorus. Alarms only keep a flock from shouting as one. Server main thread only.
    /// </summary>
    public static class Soundscape
    {
        public const double Radius = 60;

        struct Held { public double X, Z; public long Bird, Until, SpeciesUntil; public string Species; }
        static readonly List<Held> voices = new List<Held>(), alarms = new List<Held>();

        public static void Clear() { voices.Clear(); alarms.Clear(); }

        /// <summary>Mean seconds between the starts of two songs in one place, by light (<see cref="World.Daylight"/>).</summary>
        public static double SongGapS(double light, bool morning)
        {
            if (light < 0.25) return 75;                       // night: an owl now and then
            if (light < 0.85) return morning ? 9 : 18;         // the dawn chorus; a thinner one at dusk
            return 22;
        }

        /// <summary>May this bird start a song (or, shorter, a call) now? Takes the turn when it may.</summary>
        public static bool Take(long bird, string species, double range, Vec3d at, bool song, double light, bool morning, long nowMs, Random rand)
        {
            double often = BirdsConfig.Current.VoiceFrequency;
            if (often <= 0 || !Free(voices, bird, species, at, Radius, Math.Max(Radius, range), nowMs)) return false;
            double gap = SongGapS(light, morning) * (song ? 1 : 0.5) / often * (0.6 + rand.NextDouble() * 0.9);
            voices.Add(new Held { X = at.X, Z = at.Z, Bird = bird, Species = species, Until = nowMs + (long)(gap * 1000), SpeciesUntil = nowMs + (long)(gap * 2500) });
            return true;
        }

        /// <summary>May this bird give an alarm now? One per species every few seconds within earshot of each other.</summary>
        public static bool TakeAlarm(long bird, string species, Vec3d at, long nowMs, Random rand)
        {
            if (!Free(alarms, 0, species, at, 40, 40, nowMs)) return false;
            alarms.Add(new Held { X = at.X, Z = at.Z, Bird = bird, Species = species, Until = nowMs + 700, SpeciesUntil = nowMs + 4000 + rand.Next(3000) });
            return true;
        }

        static bool Free(List<Held> held, long bird, string species, Vec3d at, double radius, double ownRadius, long nowMs)
        {
            bool free = true;
            for (int i = held.Count - 1; i >= 0; i--)
            {
                var h = held[i];
                if (h.SpeciesUntil <= nowMs) { held.RemoveAt(i); continue; }
                if (!free || h.Bird == bird && bird != 0) continue;
                double dx = h.X - at.X, dz = h.Z - at.Z;
                double near = h.Species == species ? ownRadius : radius;
                if (dx * dx + dz * dz > near * near) continue;
                if (h.Until > nowMs || h.Species == species) free = false;
            }
            return free;
        }
    }
}
