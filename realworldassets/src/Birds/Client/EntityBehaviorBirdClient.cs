using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.Species;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets.Birds.Client
{
    /// <summary>
    /// Client side of a bird: banks and pitches the model from its interpolated motion (the server only sends position and
    /// yaw), and plays its voice and wing sounds. Voice: the server bumps the watched int "birdsVoice" (counter*8 + kind: 1 song, 2 call, 3 alarm, 4 drum);
    /// the client picks one of the species' own recordings.
    /// </summary>
    public class EntityBehaviorBirdClient : EntityBehavior
    {
        // Renderer conventions (EntityShapeRenderer.loadModelMatrix, 1.22.7): after yaw, RotateX(xangle) turns about the
        // model's long axis (we face -X) = bank, RotateZ(zangle) about its lateral axis = nose pitch.
        const float BankSign = 1f, PitchSign = -1f;

        ICoreClientAPI capi;
        SpeciesDef sp;
        double lastX, lastY, lastZ, lastYaw;
        bool hasLast;
        float bank, pitch, yawRate;
        double teeterT;
        int lastVoice;
        bool wasTakeoff, wasLanding;
        static readonly Dictionary<string, bool> exists = new Dictionary<string, bool>();

        public EntityBehaviorBirdClient(Entity entity) : base(entity) { }

        public override string PropertyName() => "realworldassets.birdclient";

        public override void Initialize(EntityProperties properties, JsonObject attributes)
        {
            base.Initialize(properties, attributes);
            capi = entity.Api as ICoreClientAPI;
            sp = BirdsMod.Species?.ForEntityCode(entity.Code);
            lastVoice = entity.WatchedAttributes.GetInt("birdsVoice");
            entity.WatchedAttributes.RegisterModifiedListener("birdsVoice", OnVoice);
        }

        public override void OnGameTick(float dt)
        {
            if (capi == null || sp == null || dt <= 0) return;
            Pose(dt);
            WingSounds();
        }

        void Pose(float dt)
        {
            var p = entity.Pos;
            if (!hasLast) { lastX = p.X; lastY = p.Y; lastZ = p.Z; lastYaw = p.Yaw; hasLast = true; return; }
            double vx = (p.X - lastX) / dt, vy = (p.Y - lastY) / dt, vz = (p.Z - lastZ) / dt;
            double dyaw = GameMath.AngleRadDistance((float)lastYaw, p.Yaw) / dt;
            lastX = p.X; lastY = p.Y; lastZ = p.Z; lastYaw = p.Yaw;

            var am = entity.AnimManager;
            bool flying = entity.Alive && am != null && (am.IsAnimationActive("flap") || am.IsAnimationActive("glide") || am.IsAnimationActive("bound")
                                       || am.IsAnimationActive("soar"));
            double hs = Math.Sqrt(vx * vx + vz * vz);

            float k = Math.Min(1, dt * 6);
            yawRate += (float)((dyaw - yawRate) * k);
            float wantBank = 0, wantPitch = 0;
            if (flying && hs > 0.5)
            {
                // coordinated turn: bank angle ≈ atan(v * yawRate / g)
                wantBank = (float)Math.Clamp(Math.Atan(hs * yawRate / 9.8), -0.9, 0.9);
                wantPitch = (float)Math.Clamp(Math.Atan2(vy, Math.Max(1, hs)) * 0.7, -0.5, 0.45);
                if (sp.Flight.Teeter > 0 && (am.IsAnimationActive("glide") || am.IsAnimationActive("soar")))
                {
                    teeterT += dt;
                    wantBank += (float)(Math.Sin(teeterT * 1.7) * 0.6 + Math.Sin(teeterT * 3.1) * 0.4) * (float)(sp.Flight.Teeter * GameMath.DEG2RAD);
                }
            }
            else if (entity.Alive)
            {
                // clinging to a trunk and climbing (the nuthatch): head up while going up, head down while going down
                int climb = entity.WatchedAttributes.GetInt("birdsClimb");
                if (climb != 0) wantPitch = climb * 1.15f;
            }
            bank += (wantBank - bank) * k;
            pitch += (wantPitch - pitch) * k;

            if (entity.WatchedAttributes.GetBool("birdsPosed"))
            {
                // display pose from the server (screenshots): fixed bank and pitch
                bank = entity.WatchedAttributes.GetFloat("birdsPoseBank");
                pitch = entity.WatchedAttributes.GetFloat("birdsPosePitch");
            }
            if (entity.Properties.Client.Renderer is EntityShapeRenderer r)
            {
                r.xangle = BankSign * bank;
                r.zangle = PitchSign * pitch;
            }
        }

        void WingSounds()
        {
            var am = entity.AnimManager;
            if (am == null || !entity.Alive) return;
            bool takeoff = am.IsAnimationActive("takeoff");
            bool landing = am.IsAnimationActive("land");
            string wings = sp.Voice.Wings;
            if (takeoff && !wasTakeoff && wings != "none") Play($"realworldassets:sounds/bird/wing/{wings}-takeoff*", 24, 0.7f, true);
            if (landing && !wasLanding && wings != "none" && sp.MassG > 200) Play($"realworldassets:sounds/bird/wing/{wings}-land*", 20, 0.5f, true);
            wasTakeoff = takeoff; wasLanding = landing;
        }

        void OnVoice()
        {
            int v = entity.WatchedAttributes.GetInt("birdsVoice");
            if (v == lastVoice) return;
            lastVoice = v;
            if (!entity.Alive || sp == null) return;
            int kind = v & 7;
            var rnd = capi.World.Rand;
            string[] list = null;
            if (kind == 1) list = sp.Voice.Song.Length > 0 ? sp.Voice.Song : sp.Voice.Call;
            else if (kind == 2) list = sp.Voice.Call.Length > 0 ? sp.Voice.Call : null;
            else if (kind == 3) list = sp.Voice.Alarm.Length > 0 ? sp.Voice.Alarm : sp.Voice.Call;
            else if (kind == 4) list = sp.Voice.Drum;
            if (list == null || list.Length == 0) return;
            string path = list[rnd.Next(list.Length)];
            Play(path, (float)sp.Voice.Range, (float)sp.Voice.Volume, true);
        }

        void Play(string path, float range, float volume, bool randomPitch)
        {
            var loc = new AssetLocation(path);
            if (!path.EndsWith("*"))
            {
                string key = loc.ToString();
                if (!exists.TryGetValue(key, out bool ok))
                {
                    ok = capi.Assets.Exists(loc.Clone().WithPathAppendixOnce(".ogg"));
                    exists[key] = ok;
                    if (!ok) capi.Logger.Warning("[birds] sound not found: {0}", key);
                }
                if (!ok) return;
            }
            capi.World.PlaySoundAt(loc, entity, null, randomPitch, range, volume);
        }
    }
}
