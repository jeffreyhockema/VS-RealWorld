using System;
using RealWorldAssets.Birds.Core;
using RealWorldAssets.Birds.World;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>
    /// When a bird sings and calls. The species' DawnSong and DaySong (and NightSong.Rate) are song bouts in six minutes of
    /// play (an owl's in half an hour): each bird saves up toward its next bout at that rate, scaled by the season and the weather, and then sings two to
    /// four songs if its neighbours leave it the turn (<see cref="Soundscape"/>). Calls keep a minute or more between them. A
    /// resting bird is silent but for an alarm.
    /// </summary>
    public partial class EntityBehaviorBirdBrain
    {
        public enum VoiceKind { Song = 1, Call = 2, Alarm = 3, Drum = 4 }

        /// <summary>Seconds in which a species with a rate of 1 sings one bout; an owl's and a night singer's nights run slower.</summary>
        const double BoutBaseS = 360, NightBoutBaseS = 1800;

        int voiceCounter;
        double lightAtMs = double.MinValue, lightCached, songPerS, rainCached;
        /// <summary>Each bird's own recompute interval, 2 to 2.4 s, so the birds' recomputes do not all land on the same tick.</summary>
        double lightEveryMs = 2000;
        double songDue = double.NaN;    // bouts saved up (a bout is due at 1)
        int songsLeft;                  // of the bout going on
        double callAtMs = double.NaN;   // the next call is not before this

        /// <summary>The sun's light at the bird and what follows from it, at most every 2 s (it changes over game minutes).</summary>
        double Light()
        {
            double now = entity.World.ElapsedMilliseconds;
            if (now - lightAtMs >= lightEveryMs || now < lightAtMs)
            {
                lightAtMs = now;
                lightEveryMs = 2000 + rand.Next(400);
                lightCached = Daylight.At(entity.World, entity.Pos.X, entity.Pos.Z);
                var ws = BirdsMod.Weather;
                try { rainCached = ws == null ? 0 : ws.GetPrecipitation(entity.Pos.XYZ); } catch { rainCached = 0; }
                songPerS = SongRate(lightCached);
            }
            return lightCached;
        }

        bool RainHeavy() { Light(); return rainCached > 0.55; }

        bool Morning => entity.World.Calendar.HourOfDay < entity.World.Calendar.HoursPerDay / 2;

        bool RestingNow()
        {
            double light = Light();
            switch (Sp.Activity.Cycle)
            {
                case "nocturnal": return light > 0.45;
                case "crepuscular": return light > 0.85 || light < 0.08;
                default: return light < 0.25 && !NightSongActive();
            }
        }

        /// <summary>Song bouts a second now.</summary>
        double SongRate(double light)
        {
            var act = Sp.Activity;
            bool night = light < 0.25;
            double rate;
            if (act.Cycle == "nocturnal") rate = night ? act.DawnSong / NightBoutBaseS : 0;     // the owls keep no spring peak
            else if (night) rate = NightSongActive() ? act.NightSong.Rate / NightBoutBaseS : 0;
            else
            {
                rate = act.DaySong;
                if (light < 0.85) rate = Morning ? act.DawnSong : Math.Max(act.DaySong, act.DawnSong * 0.4);   // the dawn chorus, and a thinner one at dusk
                rate *= SongByMonth[SeasonMonth()] / BoutBaseS;
            }
            // never a bout more often than every 45 s, or four minutes by night
            return Math.Min(rate, 1.0 / (night ? 240 : 45)) * RainHush() * BirdsConfig.Current.VoiceFrequency;
        }

        /// <summary>Birds sing less in drizzle and hardly at all in steady rain.</summary>
        double RainHush() => rainCached > 0.3 ? 0.1 : rainCached > 0.03 ? 0.4 : 1;

        int SeasonMonth() => (int)(entity.World.Calendar.GetSeasonRel(entity.Pos.AsBlockPos) * 12) % 12;   // 0..11 from January (northern)

        // breeding season song peak Mar..Jul, little in late summer/fall, some winter song for residents
        static readonly double[] SongByMonth = { 0.25, 0.35, 0.7, 1, 1, 1, 0.8, 0.35, 0.25, 0.25, 0.2, 0.2 };

        /// <summary>Saves up toward the next bout. Every tick of a living bird.</summary>
        void VoiceTick(double dt)
        {
            Light();
            if (double.IsNaN(songDue)) songDue = rand.NextDouble();   // birds placed together are not in step
            if (songDue < 1) songDue += songPerS * dt;
        }

        bool Turn(bool song) => Soundscape.Take(entity.EntityId, Sp.Id, Sp.Voice.Range, entity.Pos.XYZ, song, Light(), Morning, entity.World.ElapsedMilliseconds, rand);

        /// <summary>Is a bout of song due, and has the bird the turn? Then it sings <see cref="songsLeft"/> songs.</summary>
        bool StartBout()
        {
            if (songDue < 1 || Sp.Voice.Clips((int)VoiceKind.Song).Length == 0 || RestingNow()) return false;
            if (!Turn(true)) { songDue = 0.8 + rand.NextDouble() * 0.15; return false; }   // a neighbour has it: a little later
            songDue = -0.3 + rand.NextDouble() * 0.6;
            songsLeft = Sp.Voice.Song.Length > 0 ? 2 + rand.Next(3) : 1 + rand.Next(2);       // a species without a song only calls
            return true;
        }

        /// <summary>The bout goes on while the bird sits in its singing pose; ends the pose after the last song.</summary>
        void SingTick(double dt)
        {
            if (songsLeft <= 0 || (voiceIn -= dt) > 0) return;
            Voice(VoiceKind.Song);
            songsLeft--;
            voiceIn = Lerp(Sp.Voice.SongGap) * 1.5;
            if (songsLeft == 0) activityIn = 1.5 + rand.NextDouble();
        }

        /// <summary>
        /// A bout is due while the bird feeds on the ground: the gamebirds, the shorebirds and the species that only call do it there;
        /// a songbird flies up to a perch first, and sings when it has landed. False: nothing came of it.
        /// </summary>
        bool GoSing()
        {
            if (Sp.Game || Sp.Voice.Song.Length == 0 || Captive)
            {
                songsLeft = 0;
                if (!StartBout()) return false;
                moveTo = null; Anim("sing"); activityIn = 120; voiceIn = 0.2 + rand.NextDouble() * 0.6;   // SingTick ends it
                return true;
            }
            if (rand.NextDouble() > 0.3 || RestingNow()) return false;
            var to = finder.Find(entity.Pos.XYZ, 1, Math.Max(12, Sp.Flight.HopFlight[0]), Sp, SongPerches, entity.EntityId);
            if (!to.Valid) return false;
            finder.Claim(to.Pos, entity.EntityId, 60);
            TakeOffTo(to, Purpose.Relocate);
            return true;
        }
        static readonly PerchKind[] SongPerches = { PerchKind.Canopy, PerchKind.Branch, PerchKind.Snag, PerchKind.Fence, PerchKind.Shrub, PerchKind.Reed };

        /// <summary>One song on the wing, when a bout is due.</summary>
        void FlightSong()
        {
            if (!StartBout()) return;
            songsLeft = 0;
            Voice(VoiceKind.Song);
        }

        /// <summary>A contact call (or a drum roll) if the bird has not called for a while and has the turn.</summary>
        bool TryCall(VoiceKind kind = VoiceKind.Call)
        {
            if (Sp.Voice.Clips((int)kind).Length == 0 || RestingNow()) return false;
            double now = entity.World.ElapsedMilliseconds, often = BirdsConfig.Current.VoiceFrequency;
            if (often <= 0) return false;
            if (double.IsNaN(callAtMs)) callAtMs = now + rand.NextDouble() * 90000 / often;
            if (now < callAtMs || rand.NextDouble() > RainHush()) return false;
            callAtMs = now + (20 + rand.NextDouble() * 20) * 1000;      // refused: a little later
            if (!Turn(false)) return false;
            callAtMs = now + (90 + rand.NextDouble() * 150) * (Light() < 0.25 ? 2 : 1) * 1000 / often;
            Voice(kind);
            return true;
        }

        /// <summary>An alarm on taking flight: one per flock, and mostly silent flight by night.</summary>
        void TryAlarm()
        {
            if (Sp.Voice.Clips((int)VoiceKind.Alarm).Length == 0) return;
            if (Light() < 0.25 && rand.NextDouble() > 0.3) return;
            if (Soundscape.TakeAlarm(entity.EntityId, Sp.Id, entity.Pos.XYZ, entity.World.ElapsedMilliseconds, rand)) Voice(VoiceKind.Alarm);
        }

        /// <summary>Tell clients to voice something (the clients pick the actual recording).</summary>
        void Voice(VoiceKind kind)
        {
            if (Sp.Voice.Clips((int)kind).Length == 0) return;
            voiceCounter = (voiceCounter + 1) & 0x7FFFFF;
            VoiceStats.Count(entity, Sp.Id, (int)kind, Sp.Voice.Range);
            entity.WatchedAttributes.SetInt("birdsVoice", voiceCounter * 8 + (int)kind);
        }

        // ------------------------------------------------------------------ going to roost

        int roostTries;

        /// <summary>
        /// To a roost within reach, if the species uses one and there is one. False: it sleeps where it is (a meadowlark or a
        /// killdeer on the ground). Two tries a night, so a bird that finds none does not take off again and again.
        /// </summary>
        bool GoRoost()
        {
            if (Captive || roostTries >= 2) return false;
            roostTries++;
            bool any = false;
            foreach (var k in Sp.Perch.Kinds) any |= IsRoostPerch(Terrain.ParseKind(k));
            if (!any && !Sp.Ground.Swims) return false;
            var kinds = KindsFor(Purpose.Roost);
            var to = finder.Find(entity.Pos.XYZ, 0, Math.Max(6, Sp.Flight.HopFlight[0]), Sp, kinds, entity.EntityId);
            if (!to.Valid) to = finder.Find(entity.Pos.XYZ, 0, 24, Sp, kinds, entity.EntityId);
            if (!to.Valid || !IsRoostPerch(to.Kind)) return false;
            finder.Claim(to.Pos, entity.EntityId, 60);
            TakeOffTo(to, Purpose.Roost);
            return true;
        }
    }
}
