using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.Core;
using RealWorldAssets.Birds.Flight;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets.Birds.Brain
{
    public enum BirdState : byte { Perched, Ground, Swim, TakeOff, Fly, Land, Soar, Hover, Dead, Posed, Dive, Under, Stoop, Mantle, Wade, Transit, Surf, Quarter }

    /// <summary>Why the bird is flying.</summary>
    public enum Purpose : byte { Relocate, Forage, Flee, Leave, Roost, Follow, Approach }

    /// <summary>
    /// The whole behaviour of one bird (server side): a state machine over perching, ground foraging, swimming, take-off,
    /// flight, landing, soaring and hovering, with flushing, flocking, day/night and weather. It moves the entity itself
    /// (no physics behaviour): positions are synced to clients by the engine and interpolated there.
    /// </summary>
    public partial class EntityBehaviorBirdBrain : EntityBehavior
    {
        public SpeciesDef Sp;
        public BirdState State { get; private set; } = BirdState.Perched;
        public Purpose Purpose { get; private set; }
        public Birds.Flocking.Flock Flock;

        readonly Random rand;
        FlightBody body;
        PerchFinder finder;
        ICoreServerAPI sapi;

        Perch perch;              // current perch (Perched/Ground/Swim) or destination (Fly/Land)
        Vec3d groundAnchor;       // centre of the current foraging patch
        Vec3d moveTo;             // ground/water micro-target
        Vec3d threatPos;
        Vec3d soarCenter;
        double soarAngle, soarAlt;
        Vec3d landFrom;
        double stateT, decideIn, activityIn, hopT, threatT, voiceIn, flightT, maxFlightT;
        double queuedFlushIn = -1; Vec3d queuedThreat; bool queuedFromFlock;
        double queuedFollowIn = -1; Vec3d queuedDest; string queuedPurpose;
        string anim; float animSpeed;
        int voiceCounter;
        bool sleeping;
        double deadVy;
        bool deadLanded;
        // hunting (Sp.Dive): flying to / hovering at perch.Pos over diveTarget, then the drop; diveHit = seconds since impact, -1 falling
        bool hunt;
        Vec3d diveTarget;
        double diveHit = -1, huntHoverFor;
        // under water (Sp.SwimDive): from / to, depth below the surface, time for the swim
        Vec3d underFrom, underTo; double underDepth, underFor;

        public double DeadFor;
        const double CorpseMinS = 25, CorpseMaxS = 180, CorpseKeepDist = 48;
        readonly Vec3d sepBuf = new Vec3d();
        double corpseCheckIn;
        bool corpseWatched;

        /// <summary>A corpse lies at least 25 s, and while a player is within 48 m (bow range: walking over to harvest it) up to 3 minutes.</summary>
        public bool CorpseExpired
        {
            get
            {
                if (DeadFor <= CorpseMinS) return false;
                if (DeadFor >= corpseCheckIn) { corpseCheckIn = DeadFor + 1; corpseWatched = sapi != null && NearestPlayerDist() < CorpseKeepDist; }
                bool gone = DeadFor > CorpseMaxS || !corpseWatched;
                if (gone) sapi?.Logger.Notification("[birds] corpse of {0} removed after {1:0} s", Sp?.Id, DeadFor);
                return gone;
            }
        }
        public bool Gone;         // flew off and should be despawned

        /// <summary>A captive bird (the zoo's aviary, /rw zoo): never flushed, never relocates or leaves, and stays inside Cage
        /// (minX, minZ, maxX, maxZ) when it walks or swims. Placed with <see cref="StartCaptive"/>.</summary>
        public bool Captive;
        public double[] Cage;
        Perch captiveHome;

        /// <summary>A captive never flies: whatever would send it into the air (no water under it, a missing perch) puts it back on its home spot, standing.</summary>
        void ReturnHome()
        {
            body.Vel.Set(0, 0, 0);
            moveTo = null;
            entity.Pos.SetPos(captiveHome.Pos);
            entity.Pos.Pitch = 0; entity.Pos.Roll = 0;
            var p = captiveHome;
            Enter(p.Kind == PerchKind.Ground || p.Kind == PerchKind.Shallows ? BirdState.Ground
                : p.Kind == PerchKind.Water ? BirdState.Swim : BirdState.Perched);
        }

        public EntityBehaviorBirdBrain(Entity entity) : base(entity)
        {
            rand = new Random((int)(entity.EntityId * 7919 % int.MaxValue) ^ Environment.TickCount);
        }

        public override string PropertyName() => "realworldassets.birdbrain";

        public override void Initialize(EntityProperties properties, JsonObject attributes)
        {
            base.Initialize(properties, attributes);
            sapi = entity.Api as ICoreServerAPI;
            Sp = BirdsMod.Species?.ForEntityCode(entity.Code);
            body = new FlightBody(rand);
            finder = BirdsMod.Perches;
        }

        public override void AfterInitialized(bool onFirstSpawn)
        {
            base.AfterInitialized(onFirstSpawn);
            if (Sp == null)
            {
                entity.Api.Logger.Warning("[birds] no species data for {0}; it will despawn", entity.Code);
                Gone = true;
                return;
            }
            // Birds only run where the bird system started (a Real World world without the standalone Birds mod): one
            // summoned anywhere else has no perch finder, and stays put rather than throw on every tick.
            if (finder == null) return;
            body.Yaw = entity.Pos.Yaw;
            // A bird that appears without being placed (summoned, /entity spawn) looks for somewhere to sit on its first tick:
            // the spawner (SpawnEntity calls this synchronously) places its birds right after, and a search here would be wasted
            // and leave a stray perch claim.
        }

        // ------------------------------------------------------------------ placement API (spawner, commands)

        public void StartPerched(Perch p)
        {
            perch = p;
            entity.Pos.SetPos(p.Pos);
            if (!float.IsNaN(p.FaceYaw)) entity.Pos.Yaw = p.FaceYaw;
            Enter(p.Kind == PerchKind.Ground || p.Kind == PerchKind.Shallows ? BirdState.Ground
                : p.Kind == PerchKind.Water ? BirdState.Swim : BirdState.Perched);
            if (State == BirdState.Ground) groundAnchor = p.Pos.Clone();
            finder?.Claim(p.Pos, entity.EntityId, 120);
        }

        /// <summary>Places the bird as a captive on a perch (the zoo): it stays there or wanders inside cage (minX, minZ, maxX, maxZ).</summary>
        public void StartCaptive(Perch p, double[] cage)
        {
            Captive = true; Cage = cage; captiveHome = p;
            StartPerched(p);
        }

        /// <summary>Fly toward (near) a point; with airborne the bird is already in the air (arrives from afar).</summary>
        public void StartFlying(Vec3d near, Purpose why, bool airborne)
        {
            if (Captive) { ReturnHome(); return; }
            Purpose = why;
            var kinds = KindsFor(why);
            perch = finder.Find(near, 0, Math.Max(6, Sp.Flight.HopFlight[0]), Sp, kinds, entity.EntityId);
            if (!perch.Valid) perch = finder.Find(near, 0, 24, Sp, kinds, entity.EntityId);
            if (!perch.Valid) { Purpose = Purpose.Leave; perch = new Perch { Pos = FarPoint(entity.Pos.XYZ, null), Kind = PerchKind.None }; }
            else finder.Claim(perch.Pos, entity.EntityId, 60);
            if (airborne)
            {
                body.Launch(Math.Atan2(perch.Pos.X - entity.Pos.X, perch.Pos.Z - entity.Pos.Z), Sp.Flight.Cruise, 0);
                Enter(BirdState.Fly);
            }
            else TakeOffTo(perch, Purpose);
        }

        /// <summary>Straight into a hunting flight to open water or ground nearby (Sp.Dive; /rw birds spawn ... hunt). False if none.</summary>
        public bool StartHunting()
        {
            if (Sp.Dive == null || Captive || finder == null) return false;
            if (!FindHuntSpot(entity.Pos.XYZ, 0, Sp.Dive.Search[1] * 1.5, out var hoverAt, out var target)) return false;
            BeginHunt(hoverAt, target);
            body.Launch(Math.Atan2(hoverAt.X - entity.Pos.X, hoverAt.Z - entity.Pos.Z), Sp.Flight.Cruise, 0);
            Enter(BirdState.Fly);
            return true;
        }

        public void StartSoaring()
        {
            var p = entity.Pos;
            soarCenter = p.XYZ.Clone();
            soarAlt = Math.Min(Terrain.RainTop(entity.World.BlockAccessor, p.X, p.Z) + Lerp(Sp.Flight.SoarHeight), entity.World.BlockAccessor.MapSizeY - FlightBody.CeilingMargin);
            soarAngle = rand.NextDouble() * Math.PI * 2;
            body.Launch(p.Yaw, Sp.Flight.Cruise, 0);
            Enter(BirdState.Soar);
        }

        // ------------------------------------------------------------------ display pose (screenshots, documentation)

        Vec3d posedAt;

        /// <summary>
        /// Hold the bird still at a point, playing one animation, ignoring threats and the population system: for screenshots
        /// and the field-guide pictures. Bank and pitch (radians) are sent to clients, which apply them instead of the motion pose.
        /// </summary>
        public void Pose(Vec3d at, float yaw, string animCode, float animSpeed, float bank, float pitch)
        {
            Flock?.Remove(this); Flock = null;
            posedAt = at.Clone();
            entity.Pos.SetPos(at);
            entity.Pos.Yaw = yaw;
            State = BirdState.Posed; stateT = 0;
            anim = null;
            Anim(animCode, animSpeed);
            entity.WatchedAttributes.SetBool("birdsPosed", true);
            entity.WatchedAttributes.SetFloat("birdsPoseBank", bank);
            entity.WatchedAttributes.SetFloat("birdsPosePitch", pitch);
        }

        public bool Posed => State == BirdState.Posed;

        // ------------------------------------------------------------------ flush / follow requests

        /// <summary>Spook the bird now (hit, gunshot) or after a reaction delay.</summary>
        public void QueueFlush(Vec3d from, double delay, bool fromFlock = false)
        {
            if (!entity.Alive) return;
            if (State == BirdState.Fly && Purpose == Purpose.Flee) return;
            if (queuedFlushIn >= 0 && queuedFlushIn <= delay) return;
            queuedFlushIn = delay; queuedThreat = from?.Clone(); queuedFromFlock = fromFlock;
        }

        public void QueueFollow(Vec3d dest, string purpose, double delay)
        {
            if (State == BirdState.Fly && Purpose == Purpose.Flee) return;
            queuedFollowIn = delay; queuedDest = dest.Clone(); queuedPurpose = purpose;
        }

        public override void OnEntityReceiveDamage(DamageSource damageSource, ref float damage)
        {
            if (BirdsConfig.Current.Invulnerable) damage = 0;
            if (!entity.Alive || State == BirdState.Posed) return;
            var src = damageSource?.GetCauseEntity()?.Pos?.XYZ ?? damageSource?.SourcePos ?? entity.Pos.XYZ.AddCopy(rand.NextDouble() - 0.5, 0, rand.NextDouble() - 0.5);
            Flush(src, false);
        }

        public override void OnEntityDeath(DamageSource damageSourceForDeath)
        {
            Flock?.Remove(this);
            State = BirdState.Dead;
            deadVy = Math.Min(0, body.Vel.Y);
        }

        public override void OnEntityDespawn(EntityDespawnData despawn)
        {
            Flock?.Remove(this);
            base.OnEntityDespawn(despawn);
        }

        // ------------------------------------------------------------------ main tick

        public override void OnGameTick(float deltaTime)
        {
            if (sapi == null || Sp == null || finder == null) return;
            double dt = Math.Min(deltaTime, 0.25);
            if (!entity.Alive) { DeadTick(dt); return; }
            stateT += dt;
            if (State == BirdState.Posed) { entity.Pos.SetPos(posedAt); entity.OnGround = true; return; }
            if (State == BirdState.Transit) { TickTransit(dt); return; }   // a passing sky flock (Brain/EntityBehaviorBirdBrain.Transit.cs)
            // not placed by the spawner or a command (summoned, /entity spawn): find somewhere to sit
            if (State == BirdState.Perched && !perch.Valid) { StartFlying(entity.Pos.XYZ, Purpose.Relocate, airborne: true); return; }

            if (queuedFlushIn >= 0 && (queuedFlushIn -= dt) < 0) { queuedFlushIn = -1; Flush(queuedThreat ?? entity.Pos.XYZ, queuedFromFlock); }
            if (queuedFollowIn >= 0 && (queuedFollowIn -= dt) < 0) { queuedFollowIn = -1; FollowTo(queuedDest, queuedPurpose); }

            if ((threatT -= dt) <= 0)
            {
                threatT = 0.3 + rand.NextDouble() * 0.15;
                CheckThreats();
            }

            switch (State)
            {
                case BirdState.Perched: TickPerched(dt); break;
                case BirdState.Ground: TickGround(dt); break;
                case BirdState.Swim: TickSwim(dt); break;
                case BirdState.TakeOff: TickTakeOff(dt); break;
                case BirdState.Fly: TickFly(dt); break;
                case BirdState.Land: TickLand(dt); break;
                case BirdState.Soar: TickSoar(dt); break;
                case BirdState.Hover: TickHover(dt); break;
                case BirdState.Dive: TickDive(dt); break;
                case BirdState.Under: TickUnder(dt); break;
                case BirdState.Stoop: TickStoop(dt); break;
                case BirdState.Mantle: TickMantle(dt); break;
                case BirdState.Wade: TickWade(dt); break;
                case BirdState.Surf: TickSurf(dt); break;
                case BirdState.Quarter: TickQuarter(dt); break;
            }

            entity.OnGround = State == BirdState.Perched || State == BirdState.Ground;
        }

        void Enter(BirdState s)
        {
            State = s;
            stateT = 0;
            activityIn = 0;
            decideIn = DecideDelay();
            sleeping = false;
            if (s != BirdState.Fly && s != BirdState.Hover && s != BirdState.Dive && s != BirdState.TakeOff) hunt = false;
            if (s != BirdState.Stoop && s != BirdState.Mantle && preyTarget != null) PreyEnd();
            if (s != BirdState.Perched && climbSent != 0) SetClimbPose(0);
            switch (s)
            {
                case BirdState.Perched: Anim(perch.Kind == PerchKind.Trunk ? "cling" : "idle"); break;
                case BirdState.Ground: Anim("idle"); moveTo = null; break;
                case BirdState.Swim: Anim("swim"); moveTo = null; break;
                case BirdState.TakeOff: Anim("takeoff"); break;
                case BirdState.Fly: flightT = 0; maxFlightT = 25 + rand.NextDouble() * 20; break;
                case BirdState.Land: Anim("land"); landFrom = entity.Pos.XYZ.Clone(); break;
                case BirdState.Soar: flightT = 0; maxFlightT = 60 + rand.NextDouble() * 180; break;
                case BirdState.Hover: HoverAnim(); huntHoverFor = Sp.Quarter != null ? 0.3 + rand.NextDouble() * 0.7 : 2.5 + rand.NextDouble() * 4; break;
                case BirdState.Quarter: flightT = 0; break;
                case BirdState.Dive: Anim("strike"); diveHit = -1; break;
            }
        }

        double DecideDelay()
        {
            // small restless birds decide often, big birds rarely
            double baseS = Sp.MassG < 30 ? 6 : Sp.MassG < 150 ? 12 : Sp.MassG < 600 ? 25 : 45;
            return baseS * (0.5 + rand.NextDouble());
        }

        // ------------------------------------------------------------------ perched

        void TickPerched(double dt)
        {
            if (Sp.Climb != null && perch.Kind == PerchKind.Trunk) ClimbTick(dt);
            entity.Pos.SetPos(perch.Pos);
            // the perch (a branch, a felled trunk) can go: check about once a second, not every tick
            if ((perchCheckIn -= dt) <= 0)
            {
                perchCheckIn = 0.8 + rand.NextDouble() * 0.4;
                if (!PerchStillThere()) { StartFlying(entity.Pos.XYZ, Purpose.Relocate, airborne: false); return; }
            }

            if (RestingNow())
            {
                if (!sleeping) { sleeping = true; Anim("sleep"); if (Sp.Climb != null) { climbLeft = 0; SetClimbPose(0); } }
                if ((decideIn -= dt) <= 0)
                {
                    decideIn = 30 + rand.NextDouble() * 60;
                    if (!Captive && !IsRoostPerch(perch.Kind)) StartFlying(entity.Pos.XYZ, Purpose.Roost, false);
                }
                return;
            }
            if (sleeping) { sleeping = false; Anim("idle"); }

            if (PreyScan(dt, false)) return;
            if ((activityIn -= dt) <= 0) PickPerchActivity();
            if (anim == "sing" && (voiceIn -= dt) <= 0) { Voice(VoiceKind.Song); voiceIn = Lerp(Sp.Voice.SongGap); }

            if ((decideIn -= dt) <= 0)
            {
                decideIn = DecideDelay();
                if (Flock != null && !Flock.IsLeader(this)) return;   // followers wait for the leader
                Decide();
            }
        }

        void PickPerchActivity()
        {
            if (Sp.Wade != null && WadeActivity()) return;
            bool trunk = perch.Kind == PerchKind.Trunk;
            if (trunk && Sp.Climb != null && ClimbActivity()) return;
            double sing = SingWeight();
            double r = rand.NextDouble() * (1 + sing + 0.5 + 0.25);
            if (trunk)
            {
                if (r < 0.45) { Anim("cling"); activityIn = 2 + rand.NextDouble() * 4; }
                else if (r < 0.75) { Anim("drum"); activityIn = 0.8 + rand.NextDouble() * 1.5; Voice(Sp.Voice.Drum.Length > 0 ? VoiceKind.Drum : VoiceKind.Call); }
                else { Anim("peck"); activityIn = 1.5 + rand.NextDouble() * 3; HitchOnTrunk(); }
                return;
            }
            if (r < 1) { Anim(rand.NextDouble() < 0.55 ? "idle" : "look"); activityIn = 1.5 + rand.NextDouble() * 4; MaybeTurn(); }
            else if (r < 1 + sing) { Anim("sing"); activityIn = 4 + rand.NextDouble() * 10; voiceIn = 0.2 + rand.NextDouble() * 0.6; }
            else if (r < 1 + sing + 0.5) { Anim("preen"); activityIn = 2 + rand.NextDouble() * 4; }
            else { Anim("alert"); activityIn = 0.8 + rand.NextDouble() * 1.5; if (rand.NextDouble() < 0.3) Voice(VoiceKind.Call); }
        }

        void MaybeTurn()
        {
            if (rand.NextDouble() < 0.35) entity.Pos.Yaw = (float)GameMath.Mod(entity.Pos.Yaw + (rand.NextDouble() - 0.5) * 2.4, GameMath.TWOPI);
        }

        void HitchOnTrunk()
        {
            // woodpecker hitches up the trunk while the log continues
            var ba = entity.World.BlockAccessor;
            double ny = perch.Pos.Y + 0.35;
            int bx = (int)Math.Floor(perch.Pos.X + Math.Sin(perch.FaceYaw) * 0.6), bz = (int)Math.Floor(perch.Pos.Z + Math.Cos(perch.FaceYaw) * 0.6);
            var b = ba.GetBlockRaw(bx, (int)Math.Floor(ny), bz, BlockLayersAccess.Solid);
            if (b != null && b.BlockMaterial == EnumBlockMaterial.Wood && !Terrain.Blocks(ba, perch.Pos.X, ny + 0.3, perch.Pos.Z))
                perch.Pos = new Vec3d(perch.Pos.X, ny, perch.Pos.Z);
        }

        double perchCheckIn;

        bool PerchStillThere()
        {
            if (Captive) return true;
            if (perch.Kind == PerchKind.Water || perch.Kind == PerchKind.Reed) return true;
            var p = perch.Pos;
            var ba = entity.World.BlockAccessor;
            if (perch.Kind == PerchKind.Trunk)
            {
                // a woodpecker clings to the side of the log behind it (the block HitchOnTrunk climbs)
                int bx = (int)Math.Floor(p.X + Math.Sin(perch.FaceYaw) * 0.6), bz = (int)Math.Floor(p.Z + Math.Cos(perch.FaceYaw) * 0.6);
                var b = ba.GetBlockRaw(bx, (int)Math.Floor(p.Y), bz, BlockLayersAccess.Solid);
                return b != null && b.BlockMaterial == EnumBlockMaterial.Wood;
            }
            return Terrain.InsideCollision(ba, p.X, p.Y - 0.06, p.Z) && !Terrain.InsideCollision(ba, p.X, p.Y + 0.15, p.Z);
        }

        /// <summary>What next, from a perch or the ground: weights from the species data.</summary>
        void Decide()
        {
            if (Captive || NightSinging()) return;
            double wStay = Sp.Weight("stay") + 0.5, wRel = Sp.Weight("relocate"), wFor = Sp.Weight("forage"),
                   wSoar = Sp.Weight("soar"), wLeave = Sp.Weight("leave"), wSwim = Sp.Weight("swim"), wHover = Sp.Weight("hover"), wQuarter = Sp.Quarter != null ? Sp.Weight("quarter") : 0;
            if (State == BirdState.Ground) { wFor *= 0.3; wRel *= 1.5; }
            if (State == BirdState.Swim) { wSwim *= 0.2; }
            if (RainHeavy()) { wStay *= 3; wSoar = 0; wFor *= 0.4; }
            double r = rand.NextDouble() * (wStay + wRel + wFor + wSoar + wLeave + wSwim + wHover + wQuarter);
            if ((r -= wStay) < 0) return;
            if ((r -= wRel) < 0) { LeadFlight(Purpose.Relocate); return; }
            if ((r -= wFor) < 0) { LeadFlight(Purpose.Forage); return; }
            if ((r -= wSoar) < 0) { TakeOffSoar(); return; }
            if ((r -= wLeave) < 0) { LeadFlight(Purpose.Leave); return; }
            if ((r -= wSwim) < 0) { LeadFlight(Purpose.Forage); return; }
            if ((r -= wQuarter) < 0) { TakeOffQuarter(); return; }
            StartHoverNearby();
        }

        void LeadFlight(Purpose why)
        {
            var kinds = KindsFor(why);
            Perch dest;
            if (why == Purpose.Leave) dest = new Perch { Pos = FarPoint(entity.Pos.XYZ, null), Kind = PerchKind.None };
            else
            {
                double minR = Sp.Flight.HopFlight[0], maxR = Sp.Flight.HopFlight[1];
                dest = finder.Find(entity.Pos.XYZ, minR, maxR, Sp, kinds, entity.EntityId);
                if (!dest.Valid) return;
            }
            if (dest.Valid) finder.Claim(dest.Pos, entity.EntityId, 60);
            TakeOffTo(dest, why);
            if (Flock != null && Flock.IsLeader(this)) Flock.Follow(this, dest.Pos, why.ToString(), rand);
        }

        void FollowTo(Vec3d dest, string purpose)
        {
            if (dest == null) return;
            // the follow was queued a moment ago: a bird that has since fled, started soaring or been posed keeps doing that
            if ((State == BirdState.Fly && Purpose == Purpose.Flee) || State == BirdState.Soar || State == BirdState.Quarter || State == BirdState.Posed || State == BirdState.Under || State == BirdState.Dive) return;
            Enum.TryParse(purpose, out Purpose why);
            if (why == Purpose.Leave)
            {
                TakeOffTo(new Perch { Pos = dest.AddCopy((rand.NextDouble() - 0.5) * 8, rand.NextDouble() * 4, (rand.NextDouble() - 0.5) * 8), Kind = PerchKind.None }, Purpose.Leave);
                return;
            }
            var kinds = KindsFor(why);
            double r = (Flock?.Spacing ?? 1.5) * 4;
            var p = finder.Find(dest, 0.5, r, Sp, kinds, entity.EntityId, 20);
            if (!p.Valid) p = finder.Find(dest, 0.5, r * 2.5, Sp, kinds, entity.EntityId, 20);
            if (!p.Valid) return;
            finder.Claim(p.Pos, entity.EntityId, 60);
            TakeOffTo(p, Purpose.Follow);
        }

        PerchKind[] KindsFor(Purpose why)
        {
            var kinds = new List<PerchKind>();
            foreach (var k in Sp.Perch.Kinds) kinds.Add(Terrain.ParseKind(k));
            switch (why)
            {
                case Purpose.Forage:
                    // forage on the ground (or water for swimmers / shallows for waders), else gleaning in shrubs
                    var f = new List<PerchKind>();
                    if (Sp.Ground.Swims) f.Add(PerchKind.Water);
                    if (Sp.Ground.Wades) f.Add(PerchKind.Shallows);
                    if (kinds.Contains(PerchKind.Ground)) f.Add(PerchKind.Ground);
                    if (kinds.Contains(PerchKind.Trunk)) f.Add(PerchKind.Trunk);
                    if (f.Count == 0) f.AddRange(kinds);
                    return f.ToArray();
                case Purpose.Roost:
                    var r = new List<PerchKind>();
                    foreach (var k in kinds) if (IsRoostPerch(k)) r.Add(k);
                    if (r.Count == 0) r.AddRange(kinds);
                    return r.ToArray();
                case Purpose.Flee:
                    // fleeing: cover first (trees), water for swimmers
                    var c = new List<PerchKind>();
                    foreach (var k in kinds) if (k != PerchKind.Ground) c.Add(k);
                    if (c.Count == 0) c.AddRange(kinds);
                    return c.ToArray();
                default:
                    if (Sp.Ground.Swims && !kinds.Contains(PerchKind.Water)) kinds.Add(PerchKind.Water);
                    return kinds.ToArray();
            }
        }

        bool IsRoostPerch(PerchKind k) => k == PerchKind.Canopy || k == PerchKind.Branch || k == PerchKind.Trunk || k == PerchKind.Reed
                                        || k == PerchKind.Water || (Sp.Rig == "heron" && k == PerchKind.Shallows) || k == PerchKind.Snag;

        // ------------------------------------------------------------------ ground

        void TickGround(double dt)
        {
            var ba = entity.World.BlockAccessor;
            if (!Captive && RestingNow() && Sp.Activity.Cycle != "nocturnal") { StartFlying(entity.Pos.XYZ, Purpose.Roost, false); return; }

            if (surfQueuedIn >= 0 && (surfQueuedIn -= dt) < 0)
            {
                surfQueuedIn = -1;
                if (Sp.Surf != null && !Captive && StartSurf(false)) return;
            }
            if (moveTo == null)
            {
                if ((activityIn -= dt) <= 0)
                {
                    if (Sp.Wade != null && WadeActivity()) return;
                    if (Sp.Surf != null && SurfActivity()) return;
                    double r = rand.NextDouble();
                    if (r < 0.45)
                    {
                        // next foraging step
                        double rad = Sp.Ground.Gait == "walk" ? 3.5 : 2.2;
                        double a = rand.NextDouble() * Math.PI * 2, d = 0.4 + rand.NextDouble() * rad;
                        var c = groundAnchor ?? entity.Pos.XYZ;
                        if ((entity.Pos.X - c.X) * (entity.Pos.X - c.X) + (entity.Pos.Z - c.Z) * (entity.Pos.Z - c.Z) > 36) a = Math.Atan2(c.X - entity.Pos.X, c.Z - entity.Pos.Z);
                        moveTo = new Vec3d(entity.Pos.X + Math.Sin(a) * d, entity.Pos.Y, entity.Pos.Z + Math.Cos(a) * d);
                        entity.Pos.Yaw = (float)Math.Atan2(moveTo.X - entity.Pos.X, moveTo.Z - entity.Pos.Z);
                        hopT = 0;
                    }
                    else if (r < 0.75) { Anim(Sp.Rig == "heron" ? "strike" : "peck"); activityIn = 0.8 + rand.NextDouble() * 2.5; }
                    else if (r < 0.85 && HasAnim("scratch")) { Anim("scratch"); activityIn = 0.6 + rand.NextDouble() * 1.2; }
                    else { Anim(rand.NextDouble() < 0.5 ? "look" : "idle"); activityIn = 1 + rand.NextDouble() * 3; if (rand.NextDouble() < 0.12) Voice(VoiceKind.Call); }
                }
            }
            else GroundMove(dt, ba);

            if ((decideIn -= dt) <= 0)
            {
                decideIn = DecideDelay();
                if (Flock != null && !Flock.IsLeader(this)) return;
                Decide();
            }
        }

        void GroundMove(double dt, IBlockAccessor ba)
        {
            var p = entity.Pos;
            double dx = moveTo.X - p.X, dz = moveTo.Z - p.Z;
            double d = Math.Sqrt(dx * dx + dz * dz);
            if (d < 0.08) { moveTo = null; activityIn = 0.2 + rand.NextDouble(); Anim("idle"); return; }
            bool hopper = Sp.Ground.Gait == "hop";
            double step;
            if (hopper)
            {
                Anim("hop", (float)(0.35 / Math.Max(0.15, Sp.Ground.HopEvery)));
                hopT += dt;
                if (hopT < Sp.Ground.HopEvery) return;
                hopT = 0;
                step = Math.Min(d, Sp.Ground.HopLen);
            }
            else
            {
                Anim(Sp.Rig == "heron" ? "stalk" : "walk", (float)Math.Max(0.4, Sp.Ground.Speed / 1.2));
                step = Math.Min(d, Sp.Ground.Speed * dt);
            }
            double nx = p.X + dx / d * step, nz = p.Z + dz / d * step;
            if (Cage != null && (nx < Cage[0] || nx > Cage[2] || nz < Cage[1] || nz > Cage[3])) { moveTo = null; activityIn = 0.3; Anim("idle"); return; }
            double sy = Terrain.SurfaceBelow(ba, nx, p.Y + 0.6, nz, 2, water: false);
            bool wet = Terrain.IsAnyLiquid(ba, (int)Math.Floor(nx), (int)Math.Floor(p.Y + 0.1), (int)Math.Floor(nz));
            if (double.IsNaN(sy) || Math.Abs(sy - p.Y) > 0.65 || (wet && !Sp.Ground.Wades) || Terrain.InsideCollision(ba, nx, sy + 0.1, nz))
            {
                moveTo = null; activityIn = 0.3; Anim("idle"); return;   // can't go there
            }
            p.X = nx; p.Z = nz; p.Y = sy;
            p.Yaw = (float)Math.Atan2(dx, dz);
        }

        // ------------------------------------------------------------------ water

        void TickSwim(double dt)
        {
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            double surface = WaterSurface(ba, p.X, p.Y, p.Z);
            if (double.IsNaN(surface)) { StartFlying(p.XYZ, Purpose.Relocate, false); return; }

            if (moveTo == null)
            {
                if ((activityIn -= dt) <= 0)
                {
                    double r = rand.NextDouble();
                    if (r < 0.5)
                    {
                        double a = rand.NextDouble() * Math.PI * 2, d = 0.8 + rand.NextDouble() * 3;
                        moveTo = new Vec3d(p.X + Math.Sin(a) * d, surface, p.Z + Math.Cos(a) * d);
                    }
                    else if (Sp.SwimDive != null && r < 0.5 + 0.25 * Sp.SwimDive.Chance && StartUnder(null)) { }
                    else if (r < 0.75) { string dab = rand.NextDouble() < 0.6 ? "dabble" : "upend"; Anim(HasAnim(dab) ? dab : "swim"); activityIn = 1.5 + rand.NextDouble() * 3; }   // a rig without it must not fall back to a standing peck (no root sink: the bird rises out of the water and tips)
                    else { Anim(HasAnim("dabble") && rand.NextDouble() < 0.5 ? "preen" : "swim");   // ducks and geese preen afloat; the gull rigs' preen has no root sink (it lifts them out of the water)
                     activityIn = 2 + rand.NextDouble() * 4; if (rand.NextDouble() < 0.15) Voice(VoiceKind.Call); }
                }
            }
            else
            {
                Anim("swim");
                double dx = moveTo.X - p.X, dz = moveTo.Z - p.Z, d = Math.Sqrt(dx * dx + dz * dz);
                if (d < 0.1) { moveTo = null; activityIn = 0.5 + rand.NextDouble() * 2; }
                else
                {
                    double step = Math.Min(d, 0.45 * dt);
                    double nx = p.X + dx / d * step, nz = p.Z + dz / d * step;
                    double ns = WaterSurface(ba, nx, p.Y, nz);
                    if (Cage != null && (nx < Cage[0] || nx > Cage[2] || nz < Cage[1] || nz > Cage[3])) moveTo = null;
                    else if (double.IsNaN(ns) || Terrain.InsideCollision(ba, nx, ns + 0.1, nz)) moveTo = null;
                    else { p.X = nx; p.Z = nz; p.Yaw = (float)Math.Atan2(dx, dz); surface = ns; }
                }
            }
            p.Y = surface;
            perch.Pos = p.XYZ;
            if ((decideIn -= dt) <= 0)
            {
                decideIn = DecideDelay();
                if (Flock != null && !Flock.IsLeader(this)) return;
                Decide();
            }
        }

        /// <summary>Liquid blocks below the surface block at x, z (the surface block counted), up to 8.</summary>
        static int WaterDepth(IBlockAccessor ba, double x, double surface, double z)
        {
            int bx = (int)Math.Floor(x), bz = (int)Math.Floor(z), by = (int)Math.Floor(surface);
            int n = 0;
            while (n < 8 && Terrain.IsAnyLiquid(ba, bx, by - n, bz) && !Terrain.Blocks(ba, bx, by - n, bz)) n++;
            return n;
        }

        /// <summary>Dive here and come up somewhere else (away from <paramref name="awayFrom"/> when fleeing). False if the water is too shallow.</summary>
        bool StartUnder(Vec3d awayFrom)
        {
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            double surface = WaterSurface(ba, p.X, p.Y, p.Z);
            if (double.IsNaN(surface) || WaterDepth(ba, p.X, surface, p.Z) < 2) return false;
            var sd = Sp.SwimDive;
            for (int i = 0; i < 8; i++)
            {
                double a = awayFrom != null ? Math.Atan2(p.X - awayFrom.X, p.Z - awayFrom.Z) + (rand.NextDouble() - 0.5) * 1.4 : rand.NextDouble() * Math.PI * 2;
                double d = Lerp(sd.Distance);
                double tx = p.X + Math.Sin(a) * d, tz = p.Z + Math.Cos(a) * d;
                if (Cage != null && (tx < Cage[0] || tx > Cage[2] || tz < Cage[1] || tz > Cage[3])) continue;
                double ts = WaterSurface(ba, tx, surface, tz);
                if (double.IsNaN(ts) || Math.Abs(ts - surface) > 0.5 || WaterDepth(ba, tx, ts, tz) < 2) continue;
                // the straight swim between must stay in water, one block down
                bool clear = true;
                int steps = (int)Math.Ceiling(d);
                for (int k = 1; k < steps && clear; k++)
                {
                    double f = k / (double)steps, x = p.X + (tx - p.X) * f, z = p.Z + (tz - p.Z) * f;
                    clear = Terrain.IsAnyLiquid(ba, (int)Math.Floor(x), (int)Math.Floor(surface) - 1, (int)Math.Floor(z)) && !Terrain.Blocks(ba, (int)Math.Floor(x), (int)Math.Floor(surface) - 1, (int)Math.Floor(z));
                }
                if (!clear) continue;
                underFrom = p.XYZ.Clone();
                underTo = new Vec3d(tx, ts, tz);
                underDepth = Lerp(sd.Depth);
                underFor = Lerp(sd.Time) * (awayFrom != null ? 0.7 : 1);
                moveTo = null;
                p.Yaw = (float)a;
                Enter(BirdState.Under);
                return true;
            }
            return false;
        }

        /// <summary>Tip forward (upend) for half a second, then swim to underTo below the surface, then pop up there.</summary>
        void TickUnder(double dt)
        {
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            const double tip = 0.5;
            if (stateT < tip) { Anim(HasAnim("upend") ? "upend" : "swim"); return; }
            double t = Math.Min(1, (stateT - tip) / Math.Max(1, underFor));
            double x = underFrom.X + (underTo.X - underFrom.X) * t, z = underFrom.Z + (underTo.Z - underFrom.Z) * t;
            double surf = underFrom.Y + (underTo.Y - underFrom.Y) * t;
            // go down quickly, come up at the end; never deeper than the water allows
            double maxD = Math.Max(0.6, WaterDepth(ba, x, surf, z) - 0.6);
            double depth = Math.Min(underDepth, maxD) * Math.Min(1, Math.Min(t * 8, (1 - t) * 8));
            double ny = surf - 0.3 - depth;
            if (!Terrain.IsAnyLiquid(ba, (int)Math.Floor(x), (int)Math.Floor(ny + 0.2), (int)Math.Floor(z)) || Terrain.InsideCollision(ba, x, ny + 0.2, z)) t = 1;
            else { p.X = x; p.Y = ny; p.Z = z; Anim("swim"); }
            if (t < 1) return;
            double s = WaterSurface(ba, p.X, Math.Max(p.Y, surf), p.Z);
            if (double.IsNaN(s)) s = surf;
            p.Y = s;
            perch = new Perch { Pos = p.XYZ, Kind = PerchKind.Water, FaceYaw = float.NaN };
            Enter(BirdState.Swim);
            activityIn = 1 + rand.NextDouble() * 2;
        }

        static double WaterSurface(IBlockAccessor ba, double x, double y, double z)
        {
            int bx = (int)Math.Floor(x), bz = (int)Math.Floor(z), by = (int)Math.Floor(y + 0.3);
            for (int i = 0; i < 3; i++, by--)
            {
                if (Terrain.IsAnyLiquid(ba, bx, by, bz) && !Terrain.IsAnyLiquid(ba, bx, by + 1, bz) && !Terrain.Blocks(ba, bx, by + 1, bz)) return by + 0.88;
            }
            return double.NaN;
        }

        // ------------------------------------------------------------------ flight

        void TakeOffTo(Perch dest, Purpose why)
        {
            quarterPending = false;
            soarPending = false;   // a flush or follow during a soar take-off wins over the soar
            perch = dest;
            Purpose = why;
            double yaw = Math.Atan2(dest.Pos.X - entity.Pos.X, dest.Pos.Z - entity.Pos.Z);
            body.Launch(yaw, 0.5, 0);
            entity.Pos.Yaw = (float)yaw;
            Enter(BirdState.TakeOff);
            if (why == Purpose.Flee) Voice(VoiceKind.Alarm);
            else if (rand.NextDouble() < 0.15) Voice(VoiceKind.Call);
        }

        void TakeOffSoar()
        {
            perch = default;
            Purpose = Purpose.Relocate;
            body.Launch(entity.Pos.Yaw, 0.5, 0);
            Enter(BirdState.TakeOff);
            soarPending = true;
        }
        bool soarPending;

        void TickTakeOff(double dt)
        {
            var p = entity.Pos;
            double dur = Sp.MassG > 500 ? 0.6 : Sp.MassG > 100 ? 0.4 : 0.25;
            double climb = Sp.Flight.Climb * (Sp.Flight.Style == "waterfowl" ? 1.6 : 1.1);
            // spring up and forward; clear the perch first
            double ny = p.Y + climb * dt * 1.3;
            if (!Terrain.InsideCollision(entity.World.BlockAccessor, p.X, ny + 0.2, p.Z)) p.Y = ny;
            body.Speed = Math.Min(Sp.Flight.Cruise * 0.6, body.Speed + 12 * dt);
            double nx = p.X + Math.Sin(body.Yaw) * body.Speed * dt, nz = p.Z + Math.Cos(body.Yaw) * body.Speed * dt;
            if (!Terrain.InsideCollision(entity.World.BlockAccessor, nx, p.Y + 0.1, nz)) { p.X = nx; p.Z = nz; }
            body.Vel.Set(Math.Sin(body.Yaw) * body.Speed, climb, Math.Cos(body.Yaw) * body.Speed);
            if (stateT >= dur)
            {
                if (soarPending) { soarPending = false; StartSoaring(); return; }
                if (quarterPending) { quarterPending = false; BeginQuarter(true); return; }
                Enter(BirdState.Fly);
            }
        }

        void TickFly(double dt)
        {
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            flightT += dt;

            double speed = Purpose == Purpose.Flee ? Sp.Flight.Max : Sp.Flight.Cruise;
            Vec3d dest = perch.Pos;
            double dh = Math.Sqrt((dest.X - p.X) * (dest.X - p.X) + (dest.Z - p.Z) * (dest.Z - p.Z));

            // long flights go up to cruising altitude first; the last stretch descends onto the perch
            Vec3d aim = dest;
            bool arrive = (perch.Kind != PerchKind.None || hunt) && dh < Math.Max(8, speed * 1.6);
            if (!arrive && dh > 10)
            {
                double ground = Terrain.RainTop(ba, p.X, p.Z);
                double alt = Math.Max(dest.Y + 2, ground + Sp.Flight.Altitude[0] + (Sp.Flight.Altitude[1] - Sp.Flight.Altitude[0]) * Math.Min(1, dh / 60));
                aim = new Vec3d(dest.X, alt, dest.Z);
            }
            else if (arrive && perch.Kind != PerchKind.None)
            {
                // approach from slightly above and behind so the bird drops onto the perch
                aim = dest.AddCopy(0, Math.Min(1.0, dh * 0.15), 0);
            }

            Vec3d sep = Flock?.Separation(this, sepBuf);
            double left = body.Step(p, aim, speed, dt, Sp, ba, arrive, arrive ? 0 : 1.5, sep);
            WingAnim();

            if (rand.NextDouble() < dt * 0.05 && Sp.Activity.SingsInFlight) Voice(VoiceKind.Song);

            if (hunt)
            {
                if (p.DistanceTo(dest) < 1.5 || (p.DistanceTo(dest) < 2.5 && body.Speed < 1.5)) { Enter(BirdState.Hover); return; }
                if (body.StuckFor > 1.5 || flightT > 25) EndHunt();
                return;
            }

            if (perch.Kind == PerchKind.None)
            {
                // leaving, or fleeing with nowhere to land: despawn once far from every player
                if ((Purpose == Purpose.Leave || Purpose == Purpose.Flee) && (flightT > 8 && NearestPlayerDist() > BirdsConfig.Current.DespawnDistance * 0.6 || flightT > 60)) { Gone = true; }
                else if (dh < 4) { perch.Pos = FarPoint(p.XYZ, null); }
                return;
            }

            double dist3 = p.DistanceTo(dest);
            if (dist3 < 1.2 || (dist3 < 2.0 && body.Speed < 1.2)) { Enter(BirdState.Land); return; }

            if (body.StuckFor > 1.5 || flightT > maxFlightT)
            {
                // give up this destination
                var k = KindsFor(Purpose == Purpose.Flee ? Purpose.Flee : Purpose.Relocate);
                var np = finder.Find(p.XYZ, 3, 25, Sp, k, entity.EntityId);
                if (np.Valid) { perch = np; finder.Claim(np.Pos, entity.EntityId, 60); flightT = 0; maxFlightT = 20; }
                else { perch = new Perch { Pos = FarPoint(p.XYZ, null) }; Purpose = Purpose.Leave; }
            }
        }

        void TickLand(double dt)
        {
            var p = entity.Pos;
            double dur = Sp.MassG > 500 ? 0.7 : 0.35;
            double t = Math.Min(1, stateT / dur);
            double e = 1 - (1 - t) * (1 - t);
            p.X = landFrom.X + (perch.Pos.X - landFrom.X) * e;
            p.Y = landFrom.Y + (perch.Pos.Y - landFrom.Y) * e;
            p.Z = landFrom.Z + (perch.Pos.Z - landFrom.Z) * e;
            if (t < 1 && perch.Kind != PerchKind.Trunk)
            {
                // the straight glide-in must not cut through a slope or a branch: ride over it
                var ba = entity.World.BlockAccessor;
                if (Terrain.InsideCollision(ba, p.X, p.Y + 0.05, p.Z))
                {
                    double top = Terrain.TopOf(ba, (int)Math.Floor(p.X), (int)Math.Floor(p.Y + 0.05), (int)Math.Floor(p.Z));
                    if (!double.IsNaN(top) && !Terrain.InsideCollision(ba, p.X, top + 0.05, p.Z)) p.Y = top;
                }
            }
            if (!float.IsNaN(perch.FaceYaw) && t > 0.5) p.Yaw = perch.FaceYaw;
            if (t < 1) return;

            body.Speed = 0; body.Vel.Set(0, 0, 0);
            finder.Claim(perch.Pos, entity.EntityId, 300);
            if (Sp.Flight.Style == "hover" && Purpose == Purpose.Forage && perch.Kind != PerchKind.Ground) { Enter(BirdState.Hover); return; }
            StartPerched(perch);
            if (Purpose == Purpose.Flee) { Anim("alert"); activityIn = 2 + rand.NextDouble() * 3; }
            Purpose = Purpose.Relocate;
        }

        void TickSoar(double dt)
        {
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            flightT += dt;
            double R = Sp.Flight.CircleRadius;
            // circle with the thermal drifting slowly
            soarAngle += Sp.Flight.Cruise / R * dt;
            soarCenter.X += Math.Sin(flightT * 0.05) * 0.4 * dt;
            soarCenter.Z += Math.Cos(flightT * 0.037) * 0.4 * dt;
            double ground = Terrain.RainTop(ba, soarCenter.X, soarCenter.Z);
            soarAlt = Math.Min(Math.Max(soarAlt, ground + Sp.Flight.SoarHeight[0] * 0.5), ba.MapSizeY - FlightBody.CeilingMargin);
            var aim = new Vec3d(soarCenter.X + Math.Sin(soarAngle + 0.6) * R, soarAlt, soarCenter.Z + Math.Cos(soarAngle + 0.6) * R);
            body.Step(p, aim, Sp.Flight.Cruise, dt, Sp, ba, false, 6);
            WingAnim();
            if (rand.NextDouble() < dt * 0.02) Voice(VoiceKind.Call);

            if (PreyScan(dt, true)) return;
            if (Sp.Dive != null && Sp.Dive.FromSoar && flightT > 20 && rand.NextDouble() < dt * 0.04 && !RainHeavy()
                && FindHuntSpot(p.XYZ, 0, 40, out var hoverAt, out var target))
            {
                BeginHunt(hoverAt, target);
                Enter(BirdState.Fly);
                return;
            }

            if (flightT > maxFlightT || (RestingNow() && Sp.Activity.Cycle == "diurnal"))
            {
                double r = rand.NextDouble();
                if (r < 0.15) { Purpose = Purpose.Leave; perch = new Perch { Pos = FarPoint(p.XYZ, null) }; Enter(BirdState.Fly); return; }
                var dest = finder.Find(p.XYZ, 10, 80, Sp, KindsFor(Purpose.Relocate), entity.EntityId, 32, null, 400);
                if (dest.Valid) { perch = dest; Purpose = Purpose.Relocate; finder.Claim(dest.Pos, entity.EntityId, 60); Enter(BirdState.Fly); }
                else { flightT = 0; soarCenter = p.XYZ.AddCopy((rand.NextDouble() - 0.5) * 60, 0, (rand.NextDouble() - 0.5) * 60); }
            }
        }

        void StartHoverNearby()
        {
            if (Sp.Dive != null)
            {
                if (!FindHuntSpot(entity.Pos.XYZ, Sp.Dive.Search[0], Sp.Dive.Search[1], out var hoverAt, out var target)) return;
                TakeOffTo(new Perch { Pos = hoverAt, Kind = PerchKind.None }, Purpose.Forage);
                BeginHunt(hoverAt, target);
                return;
            }
            var dest = finder.Find(entity.Pos.XYZ, 2, 14, Sp, new[] { PerchKind.Shrub, PerchKind.Canopy, PerchKind.Branch, PerchKind.Reed }, entity.EntityId);
            if (!dest.Valid) return;
            dest.Pos = dest.Pos.AddCopy(0, 0.6, 0);
            TakeOffTo(dest, Purpose.Forage);
        }

        void TickHover(double dt)
        {
            var p = entity.Pos;
            if (hunt) { TickHuntHover(dt); return; }
            if (moveTo == null || rand.NextDouble() < dt * 0.6)
                moveTo = perch.Pos.AddCopy((rand.NextDouble() - 0.5) * 1.2, rand.NextDouble() * 0.6, (rand.NextDouble() - 0.5) * 1.2);
            body.HoverStep(p, moveTo, dt, 2.5, entity.World.BlockAccessor);
            if (body.Speed > 0.2) p.Yaw = (float)Math.Atan2(body.Vel.X, body.Vel.Z);
            HoverAnim();
            if (stateT > 3 + rand.NextDouble() * 6)
            {
                if (rand.NextDouble() < 0.5) StartHoverNearby();
                else LeadFlight(Purpose.Relocate);
            }
        }

        void WingAnim()
        {
            switch (body.Wings)
            {
                case WingMode.Flap: Anim("flap", (float)Sp.Flight.FlapHz); break;
                case WingMode.Glide: Anim("glide"); break;
                case WingMode.Bound: Anim("bound"); break;
                case WingMode.Soar: Anim("soar"); break;
                case WingMode.Hover: HoverAnim(); break;
            }
        }

        /// <summary>Hover wingbeat: the rig's hover at a quarter of the flap rate, or (no hover animation: osprey) full-rate flapping.</summary>
        void HoverAnim()
        {
            if (HasAnim("hover")) Anim("hover", (float)(Sp.Flight.FlapHz / 4));
            else Anim("flap", (float)Sp.Flight.FlapHz);
        }

        // ------------------------------------------------------------------ hunting dive (Sp.Dive)

        /// <summary>
        /// A spot to hunt over: a column with open sky down to water (or bare ground) within [minR, maxR], the hover point above
        /// it at Dive.HoverHeight and the surface the bird drops onto. The rain map guarantees nothing above the surface that
        /// blocks the drop (leaves and branches count as rain-blocking).
        /// </summary>
        bool FindHuntSpot(Vec3d from, double minR, double maxR, out Vec3d hoverAt, out Vec3d target)
        {
            hoverAt = target = null;
            var ba = entity.World.BlockAccessor;
            bool water = Sp.Dive.Target != "ground";
            for (int i = 0; i < 24; i++)
            {
                double a = rand.NextDouble() * Math.PI * 2, d = minR + rand.NextDouble() * Math.Max(0, maxR - minR);
                double x = from.X + Math.Sin(a) * d, z = from.Z + Math.Cos(a) * d;
                int bx = (int)Math.Floor(x), bz = (int)Math.Floor(z);
                int top = Terrain.RainTop(ba, x, z);
                if (top <= 1) continue;   // outside the world or an unloaded column
                double sy;
                if (water)
                {
                    if (!Terrain.IsWater(ba, bx, top, bz) || Terrain.IsAnyLiquid(ba, bx, top + 1, bz)) continue;
                    sy = top + 0.9;
                }
                else
                {
                    if (Terrain.IsAnyLiquid(ba, bx, top, bz) || Terrain.IsAnyLiquid(ba, bx, top + 1, bz)) continue;
                    var b = ba.GetBlockRaw(bx, top, bz, BlockLayersAccess.Solid);
                    if (b == null || b.Id == 0 || b.BlockMaterial == EnumBlockMaterial.Leaves || b.BlockMaterial == EnumBlockMaterial.Wood) continue;
                    double t = Terrain.TopOf(ba, bx, top, bz);
                    if (double.IsNaN(t)) continue;
                    sy = t;
                }
                double hy = Math.Min(sy + Lerp(Sp.Dive.HoverHeight), ba.MapSizeY - FlightBody.CeilingMargin);
                if (hy < sy + 1.5) continue;
                hoverAt = new Vec3d(x, hy, z);
                target = new Vec3d(x, sy, z);
                return true;
            }
            return false;
        }

        // hunt tallies for /rw birds near (hunts begun, dives, hits): proof of the behaviour between samples
        int huntsN, divesN, hitsN;

        void BeginHunt(Vec3d hoverAt, Vec3d target)
        {
            huntsN++;
            hunt = true;
            perch = new Perch { Pos = hoverAt, Kind = PerchKind.None };
            diveTarget = target;
            Purpose = Purpose.Forage;
        }

        /// <summary>Stop hunting: back to a perch nearby, or away.</summary>
        void EndHunt()
        {
            hunt = false;
            var p = entity.Pos.XYZ;
            var np = finder.Find(p, 3, 40, Sp, KindsFor(Purpose.Relocate), entity.EntityId);
            if (State == BirdState.Fly)
            {
                if (np.Valid) { perch = np; Purpose = Purpose.Relocate; finder.Claim(np.Pos, entity.EntityId, 60); flightT = 0; maxFlightT = 25; }
                else { perch = new Perch { Pos = FarPoint(p, null), Kind = PerchKind.None }; Purpose = Purpose.Leave; }
                return;
            }
            if (np.Valid) { finder.Claim(np.Pos, entity.EntityId, 60); TakeOffTo(np, Purpose.Relocate); }
            else TakeOffTo(new Perch { Pos = FarPoint(p, null), Kind = PerchKind.None }, Purpose.Leave);
        }

        void TickHuntHover(double dt)
        {
            var p = entity.Pos;
            if (moveTo == null || rand.NextDouble() < dt * 0.8)
                moveTo = perch.Pos.AddCopy((rand.NextDouble() - 0.5) * 0.6, (rand.NextDouble() - 0.5) * 0.4, (rand.NextDouble() - 0.5) * 0.6);
            body.HoverStep(p, moveTo, dt, 2.5, entity.World.BlockAccessor);
            HoverAnim();
            if (stateT < huntHoverFor) return;
            double r = rand.NextDouble();
            if (r < Sp.Dive.Chance) { divesN++; Enter(BirdState.Dive); return; }
            if (ResumeQuarter()) return;
            // nothing seen here: hover over another spot nearby, or give up
            if (r < Sp.Dive.Chance + (1 - Sp.Dive.Chance) * 0.5 && FindHuntSpot(p.XYZ, 3, Sp.Dive.Search[1], out var hoverAt, out var target))
            {
                BeginHunt(hoverAt, target);
                Enter(BirdState.Fly);
                return;
            }
            EndHunt();
        }

        void TickDive(double dt)
        {
            var p = entity.Pos;
            if (diveHit < 0)
            {
                double dx = diveTarget.X - p.X, dy = diveTarget.Y - p.Y, dz = diveTarget.Z - p.Z;
                double d = Math.Sqrt(dx * dx + dy * dy + dz * dz);
                double sp = Math.Min(Sp.Dive.Speed, 3 + stateT * 30);   // folds its wings and accelerates into the drop
                double step = sp * dt;
                if (d <= step + 0.05 || stateT > 6) { p.SetPos(diveTarget); DiveImpact(); return; }
                double nx = p.X + dx / d * step, ny = p.Y + dy / d * step, nz = p.Z + dz / d * step;
                if (Terrain.InsideCollision(entity.World.BlockAccessor, nx, ny, nz)) { DiveImpact(); return; }
                p.X = nx; p.Y = ny; p.Z = nz;
                body.Speed = sp;
                body.Vel.Set(dx / d * sp, dy / d * sp, dz / d * sp);
                return;
            }
            diveHit += dt;
            if (diveHit < (Sp.Dive.Target == "ground" ? 1.4 : 0.8)) return;
            // most plunges miss: often it climbs straight back up and hovers again nearby (run 3 of the dive check: every hunter left after one dive)
            if (rand.NextDouble() < 0.55 && !RainHeavy() && FindHuntSpot(p.XYZ, 0, Math.Max(Sp.Dive.Search[0] * 2, Sp.Dive.Search[1] * 0.5), out var hoverAt, out var target))
            {
                TakeOffTo(new Perch { Pos = hoverAt, Kind = PerchKind.None }, Purpose.Forage);
                BeginHunt(hoverAt, target);
                return;
            }
            if (ResumeQuarter()) return;
            EndHunt();
        }

        void DiveImpact()
        {
            hitsN++;
            diveHit = 0;
            body.Speed = 0;
            body.Vel.Set(0, 0, 0);
            if (Sp.Dive.Target == "ground") { Anim("peck"); return; }
            Anim("swim");
            Splash();
        }

        /// <summary>Spray and a splash sound where a diving bird hits the water, scaled on its mass.</summary>
        void Splash()
        {
            var w = entity.World;
            var at = entity.Pos.XYZ;
            bool big = Sp.MassG > 600;
            w.PlaySoundAt(new AssetLocation(big ? "game:sounds/environment/mediumsplash" : "game:sounds/environment/smallsplash"), at.X, at.Y, at.Z, null, true, big ? 40 : 24, 0.8f);
            float r = big ? 0.5f : 0.25f;
            var props = new SimpleParticleProperties(big ? 30 : 12, big ? 45 : 18, ColorUtil.ToRgba(170, 215, 230, 245),
                at.AddCopy(-r, 0, -r), at.AddCopy(r, 0.15, r), new Vec3f(-1.6f, 2f, -1.6f), new Vec3f(1.6f, big ? 5f : 3.5f, 1.6f),
                1.2f, 1f, 0.12f, big ? 0.4f : 0.28f, EnumParticleModel.Quad);
            props.ShouldDieInLiquid = false;
            w.SpawnParticles(props);
        }

        // ------------------------------------------------------------------ threats

        void CheckThreats()
        {
            if (Captive) return;
            if (State == BirdState.Fly && Purpose == Purpose.Flee) return;
            if (State == BirdState.Soar || State == BirdState.TakeOff || State == BirdState.Land || (State == BirdState.Dive && diveHit < 0) || State == BirdState.Under || State == BirdState.Stoop) return;
            double baseD = Sp.Flush.Distance * BirdsConfig.Current.FlushMult;
            if (sleeping) baseD *= 0.6;
            if (State == BirdState.Fly) baseD *= 0.5;
            if (baseD <= 0) return;
            var pos = entity.Pos;
            IPlayer closest = null; double closestD = double.MaxValue;
            foreach (IPlayer plr in sapi.World.AllOnlinePlayers)
            {
                var e = plr.Entity;
                if (e == null || !e.Alive || plr.WorldData?.CurrentGameMode == EnumGameMode.Spectator) continue;
                double d = e.Pos.DistanceTo(pos);
                double lim = baseD * (e.Controls.Sneak ? Sp.Flush.SneakMult : 1) * (e.Controls.Sprint ? 1.3 : 1);
                if (d < lim && d < closestD) { closest = plr; closestD = d; }
            }
            if (closest == null) return;
            if (Sp.Flush.Bold > 0 && rand.NextDouble() < Sp.Flush.Bold && State == BirdState.Perched)
            {
                // a bold bird (Canada jay) checks the player out instead of fleeing
                if (rand.NextDouble() < 0.3) Voice(VoiceKind.Call);
                Anim("alert");
                return;
            }
            Flush(closest.Entity.Pos.XYZ, false);
        }

        /// <summary>Flee from a threat now.</summary>
        public void Flush(Vec3d from, bool fromFlock)
        {
            if (State == BirdState.Transit) { if (entity.Alive) TransitStartle(); return; }
            if (Captive || !entity.Alive || State == BirdState.Posed || (State == BirdState.Fly && Purpose == Purpose.Flee)) return;
            threatPos = from;
            hunt = false;
            if (!fromFlock && Flock != null) Flock.Alarm(this, from, entity.World.ElapsedMilliseconds, rand);
            var p = entity.Pos.XYZ;

            if (State == BirdState.Soar) { soarAlt += 10; return; }   // soarers just climb away
            if (State == BirdState.Under) return;                      // already gone under
            if (State == BirdState.Swim && Sp.SwimDive != null && rand.NextDouble() < Sp.SwimDive.Escape && StartUnder(from)) return;

            Perch dest;
            string flee = Sp.Flush.FleeTo ?? "cover";
            double minR = Sp.Flush.FleeDist[0], maxR = Sp.Flush.FleeDist[1];
            if (flee == "far" || (flee == "water" && State != BirdState.Swim))
            {
                dest = finder.Find(p, maxR, maxR * 2.5, Sp, KindsFor(Purpose.Flee), entity.EntityId, 24, from);
                if (!dest.Valid) dest = new Perch { Pos = FarPoint(p, from), Kind = PerchKind.None };
            }
            else if (flee == "up" && State == BirdState.Ground)
            {
                dest = finder.Find(p, 1, Math.Max(6, minR), Sp, new[] { PerchKind.Canopy, PerchKind.Branch, PerchKind.Shrub, PerchKind.Snag, PerchKind.Fence }, entity.EntityId, 24, from);
            }
            else
            {
                dest = finder.Find(p, minR, maxR, Sp, KindsFor(Purpose.Flee), entity.EntityId, 28, from);
            }
            if (!dest.Valid) dest = new Perch { Pos = FarPoint(p, from), Kind = PerchKind.None };
            else finder.Claim(dest.Pos, entity.EntityId, 60);
            if (State == BirdState.Fly || State == BirdState.Hover || State == BirdState.Stoop || State == BirdState.Quarter || (State == BirdState.Dive && diveHit < 0))
            {
                // already in the air: turn for the new destination at speed, no take-off from a standstill in mid-air
                soarPending = false; quarterPending = false;
                perch = dest;
                Purpose = Purpose.Flee;
                Enter(BirdState.Fly);
                body.Speed = Math.Max(body.Speed, Sp.Flight.Max * 0.4);
                Voice(VoiceKind.Alarm);
                return;
            }
            TakeOffTo(dest, Purpose.Flee);
            body.Speed = Sp.Flight.Max * 0.4;
        }

        // ------------------------------------------------------------------ death

        void DeadTick(double dt)
        {
            DeadFor += dt;
            if (deadLanded) return;
            var p = entity.Pos;
            var ba = entity.World.BlockAccessor;
            deadVy = Math.Max(-20, deadVy - 9.8 * dt);
            double ny = p.Y + deadVy * dt;
            // look as far down as this step falls (up to 5 m on a lagging server), or the body drops through the ground
            int scan = (int)Math.Ceiling(-deadVy * dt) + 3;
            double surface = Terrain.SurfaceBelow(ba, p.X, p.Y, p.Z, scan, water: true);
            if (!double.IsNaN(surface) && ny <= surface) { p.Y = surface; deadLanded = true; return; }
            p.Y = ny;
            if (p.Y < -10) deadLanded = true;
        }

        // ------------------------------------------------------------------ helpers

        Vec3d FarPoint(Vec3d from, Vec3d awayFrom)
        {
            double a = awayFrom != null ? Math.Atan2(from.X - awayFrom.X, from.Z - awayFrom.Z) + (rand.NextDouble() - 0.5) * 1.2
                                        : rand.NextDouble() * Math.PI * 2;
            double d = 140 + rand.NextDouble() * 60;
            double ground = Terrain.RainTop(entity.World.BlockAccessor, from.X, from.Z);
            return new Vec3d(from.X + Math.Sin(a) * d, Math.Max(from.Y, ground) + Lerp(Sp.Flight.Altitude) + 6, from.Z + Math.Cos(a) * d);
        }

        double NearestPlayerDist()
        {
            double best = double.MaxValue;
            foreach (IPlayer plr in sapi.World.AllOnlinePlayers)
                if (plr.Entity != null) best = Math.Min(best, plr.Entity.Pos.DistanceTo(entity.Pos));
            return best;
        }

        double lightAtMs = double.MinValue; float lightCached;

        /// <summary>Daylight at the bird, recomputed at most every 2 s (it changes over game minutes).</summary>
        float Light()
        {
            double now = entity.World.ElapsedMilliseconds;
            if (now - lightAtMs >= 2000 || now < lightAtMs)
            {
                lightAtMs = now;
                lightCached = entity.World.Calendar.GetDayLightStrength(entity.Pos.X, entity.Pos.Z);
            }
            return lightCached;
        }

        bool RestingNow()
        {
            float light = Light();
            switch (Sp.Activity.Cycle)
            {
                case "nocturnal": return light > 0.45;
                case "crepuscular": return light > 0.85 || light < 0.08;
                default: return light < 0.25 && !NightSongActive();
            }
        }

        double SingWeight()
        {
            if (RainHeavy()) return 0.05;
            float light = Light();
            float hour = entity.World.Calendar.HourOfDay;
            double perHour = Sp.Activity.DaySong;
            // dawn chorus: the hours around sunrise (light rising through 0.3..0.8 in the morning)
            if (hour < 12 && light > 0.2 && light < 0.85) perHour = Sp.Activity.DawnSong;
            if (Sp.Activity.Cycle == "nocturnal") perHour = light < 0.3 ? Sp.Activity.DawnSong : 0;
            if (light < 0.25f && NightSongActive()) perHour = Math.Max(perHour, Sp.Activity.NightSong.Rate);
            double season = SeasonSongFactor();
            return Math.Clamp(perHour / 6.0, 0, 2.5) * season;
        }

        double SeasonSongFactor()
        {
            float rel = entity.World.Calendar.GetSeasonRel(entity.Pos.AsBlockPos);   // 0..1 from Jan 1 (northern)
            int m = (int)(rel * 12) % 12;
            return SongByMonth[m];
        }

        // breeding season song peak Mar..Jul, little in late summer/fall, some winter song for residents
        static readonly double[] SongByMonth = { 0.25, 0.35, 0.7, 1, 1, 1, 0.8, 0.35, 0.25, 0.25, 0.2, 0.2 };

        bool RainHeavy()
        {
            var ws = BirdsMod.Weather;
            if (ws == null) return false;
            try { return ws.GetPrecipitation(entity.Pos.XYZ) > 0.55f; } catch { return false; }
        }

        double Lerp(double[] range) => range == null || range.Length == 0 ? 0 : range.Length == 1 ? range[0] : range[0] + rand.NextDouble() * (range[1] - range[0]);

        bool HasAnim(string code) => entity.Properties.Client?.AnimationsByMetaCode?.ContainsKey(code) == true;

        static readonly Dictionary<string, string[]> Fallbacks = new Dictionary<string, string[]>
        {
            ["scratch"] = new[] { "peck" }, ["drum"] = new[] { "peck" }, ["cling"] = new[] { "idle" }, ["stalk"] = new[] { "walk", "hop" },
            ["strike"] = new[] { "peck" }, ["walk"] = new[] { "hop" }, ["hop"] = new[] { "walk" }, ["soar"] = new[] { "glide" },
            ["hover"] = new[] { "flap" }, ["swim"] = new[] { "idle" }, ["dabble"] = new[] { "peck" }, ["upend"] = new[] { "dabble", "peck" },
            ["sleep"] = new[] { "idle" }, ["alert"] = new[] { "look", "idle" }, ["sing"] = new[] { "idle" }, ["preen"] = new[] { "look", "idle" },
            ["bound"] = new[] { "glide" }, ["look"] = new[] { "idle" }, ["takeoff"] = new[] { "flap" }, ["land"] = new[] { "glide" },
        };

        /// <summary>Switch the bird's one active animation (with fallbacks for codes this rig lacks).</summary>
        void Anim(string code, float speed = 1)
        {
            if (!HasAnim(code) && Fallbacks.TryGetValue(code, out var alts))
            {
                foreach (var a in alts) if (HasAnim(a)) { code = a; break; }
            }
            if (code == anim && Math.Abs(speed - animSpeed) < 0.05f) return;
            var am = entity.AnimManager;
            if (am == null) return;
            if (anim != null && anim != code) am.StopAnimation(anim);
            var metas = entity.Properties.Client?.AnimationsByMetaCode;
            if (metas != null && metas.TryGetValue(code, out var meta))
            {
                if (Math.Abs(meta.AnimationSpeed - speed) > 0.001f && speed != 1)
                {
                    meta = meta.Clone();
                    meta.AnimationSpeed = speed;
                }
                if (code == anim) am.StopAnimation(code);
                am.StartAnimation(meta);
            }
            anim = code; animSpeed = speed;
        }

        public enum VoiceKind { Song = 1, Call = 2, Alarm = 3, Drum = 4 }

        /// <summary>Tell clients to voice something (the clients pick the actual recording).</summary>
        void Voice(VoiceKind kind)
        {
            voiceCounter = (voiceCounter + 1) & 0x7FFFFF;
            entity.WatchedAttributes.SetInt("birdsVoice", voiceCounter * 8 + (int)kind);
        }

        public string DebugState() => State == BirdState.Transit ? TransitDebug() : $"{State}/{Purpose} anim={anim} perch={perch.Kind}@{perch.Pos} flock={(Flock == null ? "-" : Flock.Id + (Flock.IsLeader(this) ? "L" : ""))}{(Sp.Dive == null ? "" : $" hunts={huntsN} dives={divesN} hits={hitsN}")}{PreyDebug()}{HabitDebug()}";
    }
}
