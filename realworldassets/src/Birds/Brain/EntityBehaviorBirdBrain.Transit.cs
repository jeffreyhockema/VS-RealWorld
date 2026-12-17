using System;
using RealWorldAssets.Birds.Core;
using RealWorldAssets.Birds.Flocking;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.Traffic;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>
    /// BirdState.Transit: a bird of a passing sky flock (Sky/SkyTraffic.cs). It follows its slot around the flock's virtual
    /// leader, high up, and never looks for a perch or checks for threats; it calls now and then, and a noise (a shot) only
    /// startles the flock into a faster flight. At a drop-in flock's end it turns into an ordinary bird again and lands.
    /// </summary>
    public partial class EntityBehaviorBirdBrain
    {
        SkyFlock sky;
        int skySlot;
        double skyVoiceIn, skyWingT, skyHandIn = -1;
        bool skyCaller, skyGlide;

        /// <summary>A bird of a passing sky flock: not counted in the ground budget, despawned by the sky traffic.</summary>
        public bool IsTransit => State == BirdState.Transit;
        public SkyFlock SkyFlock => sky;
        public int SkySlot => skySlot;

        /// <summary>Joins a sky flock in its slot (the spawner has put the bird there).</summary>
        public void StartTransit(SkyFlock fl, int slot)
        {
            sky = fl; skySlot = slot;
            Flock?.Remove(this); Flock = null;
            perch = default;
            Purpose = Purpose.Relocate;
            Enter(BirdState.Transit);
            int callers = Math.Max(1, fl.N / 6);
            skyCaller = slot % callers == 0 && (Sp.Voice.Call.Length > 0 || Sp.Voice.Song.Length > 0);
            skyVoiceIn = rand.NextDouble() * 6;
            skyWingT = rand.NextDouble() * 1.5; skyGlide = false;
            skyHandIn = rand.NextDouble() * 2.5;
            entity.Pos.Yaw = (float)fl.Yaw;
            Anim("flap", (float)(Sp.Flight.FlapHz * (0.92 + rand.NextDouble() * 0.16)));
        }

        void TickTransit(double dt)
        {
            var fl = sky;
            if (fl == null) { Gone = true; return; }
            var ba = entity.World.BlockAccessor;
            if (queuedFlushIn >= 0 && (queuedFlushIn -= dt) < 0) { queuedFlushIn = -1; TransitStartle(); }
            queuedFollowIn = -1;

            fl.Update(entity.World.ElapsedMilliseconds, ba);
            fl.Slot(skySlot, out double x, out double y, out double z, out double yaw);
            var p = entity.Pos;
            p.SetPos(x, y, z);
            p.Yaw = (float)yaw;
            body.Yaw = yaw; body.Speed = fl.Speed * fl.SpeedMult;
            body.Vel.Set(Math.Sin(fl.Yaw) * body.Speed, 0, Math.Cos(fl.Yaw) * body.Speed);
            entity.OnGround = false;

            // wings
            if ((skyWingT -= dt) <= 0)
            {
                var fd = Sp.Flight;
                if (fd.Style == "bounding")
                {
                    skyGlide = !skyGlide;
                    skyWingT = (skyGlide ? fd.BoundS : fd.BurstS) * (0.8 + 0.4 * rand.NextDouble());
                    if (skyGlide) Anim("bound"); else Anim("flap", (float)fd.FlapHz);
                }
                else
                {
                    double share = fl.Formation == "line" ? Math.Max(fd.GlideShare, 0.3) : fd.GlideShare;
                    skyGlide = !skyGlide && rand.NextDouble() < share;
                    skyWingT = skyGlide ? 1 + rand.NextDouble() * (fd.Style == "flapglide" ? 2.5 : 1.2) : 1.5 + rand.NextDouble() * 2.5;
                    if (skyGlide) Anim("glide"); else Anim("flap", (float)(fd.FlapHz * (0.92 + rand.NextDouble() * 0.16)));
                }
            }

            // a few birds of the flock call (geese honk, cranes bugle); a flock never shouts all at once
            if (skyCaller && (skyVoiceIn -= dt) <= 0)
            {
                skyVoiceIn = 3 + rand.NextDouble() * 7;
                Voice(Sp.Voice.Call.Length > 0 ? VoiceKind.Call : VoiceKind.Song);
            }

            // the end of a drop-in flight: an ordinary bird again, in a flock, flying onto the water
            if (fl.Handover && (skyHandIn -= dt) <= 0) HandOverToGround(fl);
        }

        void HandOverToGround(SkyFlock fl)
        {
            fl.LandFlock ??= new Flock { Spacing = Sp.Social.Spacing, Tight = Sp.Social.Flocks };
            fl.LandFlock.Add(this);
            sky = null;
            Purpose = Purpose.Relocate;
            StartFlying(fl.DropTarget, Purpose.Relocate, airborne: true);
        }

        /// <summary>A shot, a hit: the flock speeds up and calls; it does not scatter or land.</summary>
        void TransitStartle()
        {
            sky?.Startle();
            if (Sp.Voice.Alarm.Length > 0 || Sp.Voice.Call.Length > 0) Voice(VoiceKind.Alarm);
        }

        string TransitDebug()
        {
            if (sky == null) return "Transit/-";
            return $"Transit {sky.Formation} f{sky.Id} #{skySlot}/{sky.N} {sky.Kind} y={entity.Pos.Y:0} hdg={(GameMath.Mod(180 - sky.Yaw * GameMath.RAD2DEG, 360)):0}{(sky.Dropping ? " drop" : "")}";
        }
    }
}
