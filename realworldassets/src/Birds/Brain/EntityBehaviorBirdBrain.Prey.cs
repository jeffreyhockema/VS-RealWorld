using System;
using RealWorldAssets.Birds.Core;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Util;
using Vintagestory.GameContent;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>
    /// Raptors that hunt live animals (Sp.Prey): from a perch or while soaring the bird looks about every few seconds for an animal
    /// in the open within its search distance (line of sight, no canopy over it), stoops at it (Stoop), rolls Catch on contact, and
    /// on a kill mantles over it (Mantle) and flies off to a perch, carrying small prey away (the corpse is removed) and leaving
    /// heavy prey lying. A miss scratches the prey, which makes vanilla's flee AI run, and the bird climbs away. Never takes players,
    /// named / owned / domesticated animals, zoo animals, anything in the zoo's wild-free zone, or what BirdsConfig.RaptorSpareCodes lists.
    /// </summary>
    public partial class EntityBehaviorBirdBrain
    {
        // tallies for /rw birds near: hunts begun (stoops), kills
        int preyHuntsN, preyCatchesN;
        double preyScanIn = 2, preyCooldownIn, preyForceFor, preyMantleFor;
        bool preyForce, preyCarry, preyKilled;
        Entity preyTarget;
        double preySpeed;
        AssetLocation[] preyCodes, preySpare;
        string[] preySpareSrc;

        string PreyDebug() => Sp.Prey == null ? "" : $" preyHunts={preyHuntsN} preyCatches={preyCatchesN}";

        /// <summary>Go for the nearest valid prey at the next look, whatever the chance, cooldown or hour (spawn mode prey, /rw birds prey). Lasts 2 minutes.</summary>
        public bool ForcePrey()
        {
            if (Sp.Prey == null || Captive) return false;
            preyForce = true; preyForceFor = 120; preyScanIn = 0; preyCooldownIn = 0;
            return true;
        }

        bool PreyScan(double dt, bool soaring)
        {
            var pd = Sp.Prey;
            if (pd == null || Captive) return false;
            var cfg = BirdsConfig.Current;
            if (!cfg.RaptorsHuntAnimals) return false;
            if (preyCooldownIn > 0) preyCooldownIn -= dt;
            if (preyForce && (preyForceFor -= dt) <= 0) preyForce = false;
            if ((preyScanIn -= dt) > 0) return false;
            preyScanIn = preyForce ? 1 : 2 + rand.NextDouble() * 2;
            if (!preyForce)
            {
                if (preyCooldownIn > 0 || cfg.RaptorHuntMult <= 0 || RestingNow() || RainHeavy()) return false;
                if (Array.IndexOf(pd.From, soaring ? "soar" : "perch") < 0) return false;
            }
            if (!soaring && perch.Kind == PerchKind.Trunk) return false;
            var target = FindPrey(pd);
            if (target == null) return false;
            if (!preyForce && rand.NextDouble() >= pd.Chance * cfg.RaptorHuntMult) return false;
            preyForce = false;
            BeginStoop(target, pd);
            return true;
        }

        void InitPreyCodes()
        {
            if (preyCodes == null)
            {
                preyCodes = new AssetLocation[Sp.Prey.Codes.Length];
                for (int i = 0; i < preyCodes.Length; i++) preyCodes[i] = new AssetLocation(Sp.Prey.Codes[i]);
            }
            var spare = BirdsConfig.Current.RaptorSpareCodes;
            if (preySpare == null || preySpareSrc.Length != spare.Count)
            {
                preySpareSrc = spare.ToArray();
                preySpare = new AssetLocation[spare.Count];
                for (int i = 0; i < preySpare.Length; i++) preySpare[i] = new AssetLocation(spare[i]);
            }
        }

        static bool CodeMatches(AssetLocation[] patterns, AssetLocation code)
        {
            foreach (var p in patterns) if (WildcardUtil.Match(p, code)) return true;
            return false;
        }

        /// <summary>Could this entity be prey at all (species list, weight, not tamed or zoo)? Cheap: runs on every entity near the bird.</summary>
        bool PreyOk(Entity e, PreyDef pd)
        {
            if (e == entity || !e.Alive || !(e is EntityAgent) || e is EntityPlayer || e is Entities.EntityBird || e.Code == null) return false;
            if (!CodeMatches(preyCodes, e.Code) || CodeMatches(preySpare, e.Code)) return false;
            if (e.Properties.Weight > pd.MaxKg) return false;
            if (e.GetBehavior("taskai") == null) return false;   // frozen or scripted (screenshot rigs, other mods' set pieces): leave it alone
            var wa = e.WatchedAttributes;
            if (wa.GetBool("rwzoo") || wa.HasAttribute("rwzoopen") || wa.HasAttribute("domesticationstatus") || wa.HasAttribute("nametag") || wa.HasAttribute("ownedby")) return false;
            return true;
        }

        Entity FindPrey(PreyDef pd)
        {
            InitPreyCodes();
            var from = entity.Pos.XYZ;
            float r = (float)pd.Search[1];
            var found = entity.World.GetEntitiesAround(from, r, Math.Min(r, 40f), e => PreyOk(e, pd));
            if (found.Length == 0) return null;
            Array.Sort(found, (a, b) => a.Pos.SquareDistanceTo(from).CompareTo(b.Pos.SquareDistanceTo(from)));
            var ba = entity.World.BlockAccessor;
            int looked = 0;
            foreach (var e in found)
            {
                double d = e.Pos.DistanceTo(from);
                if (d < pd.Search[0]) continue;
                if (++looked > 4) break;
                if (RealWorldAssets.Zoo.ZooBuilder.InWildFreeZone(e.Pos.X, e.Pos.Z)) continue;
                if (!Exposed(ba, e) || !LineClear(ba, from.X, from.Y + 0.3, from.Z, e.Pos.X, e.Pos.Y + 0.25, e.Pos.Z)) continue;
                return e;
            }
            return null;
        }

        /// <summary>In the open: on dry ground with nothing over it that stops rain (no canopy, roof or overhang).</summary>
        static bool Exposed(IBlockAccessor ba, Entity e)
        {
            int x = (int)Math.Floor(e.Pos.X), y = (int)Math.Floor(e.Pos.Y), z = (int)Math.Floor(e.Pos.Z);
            if (Terrain.IsAnyLiquid(ba, x, y, z) || Terrain.IsAnyLiquid(ba, x, y - 1, z)) return false;
            return Terrain.RainTop(ba, e.Pos.X, e.Pos.Z) <= y + 1;
        }

        /// <summary>No block with a collision box on the straight line (the end points' own blocks aside).</summary>
        static bool LineClear(IBlockAccessor ba, double x0, double y0, double z0, double x1, double y1, double z1)
        {
            double dx = x1 - x0, dy = y1 - y0, dz = z1 - z0, d = Math.Sqrt(dx * dx + dy * dy + dz * dz);
            int n = (int)Math.Ceiling(d / 0.7);
            for (int i = 1; i < n; i++)
            {
                double f = i / (double)n;
                if (d - d * f < 0.9) break;
                if (Terrain.Blocks(ba, x0 + dx * f, y0 + dy * f, z0 + dz * f)) return false;
            }
            return true;
        }

        void BeginStoop(Entity target, PreyDef pd)
        {
            preyTarget = target; preyKilled = false; preyCarry = false;
            preyHuntsN++;
            preySpeed = pd.Speed > 0 ? pd.Speed : Sp.Flight.Max;
            double yaw = Math.Atan2(target.Pos.X - entity.Pos.X, target.Pos.Z - entity.Pos.Z);
            Purpose = Purpose.Forage;
            hunt = false;
            body.Launch(yaw, 3, 0);
            entity.Pos.Yaw = (float)yaw;
            Enter(BirdState.Stoop);
            RaiseAlarm(20);   // small birds nearby notice the attack and flush
        }

        /// <summary>The stoop: a straight, accelerating drop-and-glide at the prey's (led) position; the bird is hit-proof to scares until contact.</summary>
        void TickStoop(double dt)
        {
            var p = entity.Pos;
            var t = preyTarget;
            if (t == null || !t.Alive || stateT > 8) { PreyBreakOff(false); return; }
            double h = (t.Properties.CollisionBoxSize?.Y ?? 0.3) * 0.5;
            var m = t.Pos.Motion;
            double lead = Math.Min(0.4, stateT * 0.15);
            double ax = t.Pos.X + (m?.X ?? 0) * lead * 20, ay = t.Pos.Y + h, az = t.Pos.Z + (m?.Z ?? 0) * lead * 20;
            double dx = ax - p.X, dy = ay - p.Y, dz = az - p.Z;
            double d = Math.Sqrt(dx * dx + dy * dy + dz * dz);
            if (d > Sp.Prey.Search[1] * 1.8) { PreyBreakOff(false); return; }
            double sp = Math.Min(preySpeed, 3 + stateT * preySpeed * 0.8);
            double step = sp * dt;
            double yaw = Math.Atan2(dx, dz);
            p.Yaw = (float)yaw; body.Yaw = yaw;
            Anim(d < 6 ? "strike" : "glide");
            if (d <= step + 1.0) { PreyContact(); return; }
            double nx = p.X + dx / d * step, ny = p.Y + dy / d * step, nz = p.Z + dz / d * step;
            if (Terrain.InsideCollision(entity.World.BlockAccessor, nx, ny, nz)) { PreyBreakOff(false); return; }
            p.X = nx; p.Y = ny; p.Z = nz;
            body.Speed = sp;
            body.Vel.Set(dx / d * sp, dy / d * sp, dz / d * sp);
        }

        DamageSource PreyDamage(EnumDamageType type) => new DamageSource { Source = EnumDamageSource.Entity, SourceEntity = entity, CauseEntity = entity, Type = type, SourcePos = entity.Pos.XYZ };

        void PreyContact()
        {
            var t = preyTarget;
            var p = entity.Pos;
            body.Speed = 0; body.Vel.Set(0, 0, 0);
            if (rand.NextDouble() < Sp.Prey.Catch)
            {
                // the kill: lethal damage with the bird as the cause, so other mods see a kill by this entity
                var hb = t.GetBehavior<EntityBehaviorHealth>();
                t.ReceiveDamage(PreyDamage(EnumDamageType.PiercingAttack), (hb?.Health ?? 10f) + 1f);
                if (t.Alive) t.Die(EnumDespawnReason.Death, PreyDamage(EnumDamageType.PiercingAttack));
                if (!t.Alive)
                {
                    preyCatchesN++;
                    preyKilled = true;
                    preyCarry = t.Properties.Weight <= Sp.Prey.CarryKg;
                    preyMantleFor = Lerp(Sp.Prey.Mantle);
                    double gy = Terrain.SurfaceBelow(entity.World.BlockAccessor, t.Pos.X, t.Pos.Y + 0.5, t.Pos.Z, 3, false);
                    p.SetPos(t.Pos.X, double.IsNaN(gy) ? t.Pos.Y : gy, t.Pos.Z);
                    Enter(BirdState.Mantle);
                    return;
                }
            }
            // a miss: the claws score it, which sets vanilla's flee AI running, and the bird flies on
            var hb2 = t.GetBehavior<EntityBehaviorHealth>();
            if (hb2 != null && t.Alive) t.ReceiveDamage(PreyDamage(EnumDamageType.SlashingAttack), Math.Min(0.4f, hb2.Health * 0.25f));
            PreyBreakOff(true);
        }

        /// <summary>Over the kill: wings half open and pecking for a few seconds, then off with it (small prey) or without it.</summary>
        void TickMantle(double dt)
        {
            if (stateT < 0.7) { Anim("alert"); return; }
            if ((activityIn -= dt) <= 0)
            {
                if (rand.NextDouble() < 0.7) { Anim("peck"); activityIn = 1 + rand.NextDouble() * 1.8; }
                else { Anim("look"); activityIn = 0.5 + rand.NextDouble(); }
            }
            if (stateT < preyMantleFor) return;
            var t = preyTarget;
            if (preyCarry && t != null && !t.Alive)
            {
                // carried off: the corpse goes with the bird (nothing to harvest)
                sapi.World.DespawnEntity(t, new EntityDespawnData { Reason = EnumDespawnReason.Removed });
            }
            var p = entity.Pos.XYZ;
            var np = finder.Find(p, 6, 40, Sp, KindsFor(Purpose.Relocate), entity.EntityId);
            if (np.Valid) { finder.Claim(np.Pos, entity.EntityId, 60); TakeOffTo(np, Purpose.Relocate); }
            else TakeOffTo(new Perch { Pos = FarPoint(p, null), Kind = PerchKind.None }, Purpose.Leave);
        }

        /// <summary>Leave the stoop in the air: climb away to a perch nearby.</summary>
        void PreyBreakOff(bool contact)
        {
            var p = entity.Pos.XYZ;
            var np = finder.Find(p, 4, 40, Sp, KindsFor(Purpose.Relocate), entity.EntityId);
            if (np.Valid) { perch = np; Purpose = Purpose.Relocate; finder.Claim(np.Pos, entity.EntityId, 60); }
            else { perch = new Perch { Pos = FarPoint(p, null), Kind = PerchKind.None }; Purpose = Purpose.Leave; }
            body.Launch(body.Yaw, Sp.Flight.Cruise, Sp.Flight.Climb * 0.5);
            Enter(BirdState.Fly);
        }

        /// <summary>The hunt is over (any way out of Stoop / Mantle): quiet for a while, twice as long after a kill.</summary>
        void PreyEnd()
        {
            double mult = Math.Max(0.05, BirdsConfig.Current.RaptorHuntMult);
            preyCooldownIn = Lerp(Sp.Prey.Cooldown) / mult * (preyKilled ? 2 : 1);
            preyTarget = null;
        }
    }
}
