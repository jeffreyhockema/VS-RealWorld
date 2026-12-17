using RealWorldAssets.Birds.Brain;
using RealWorldAssets.Birds.Core;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.Entities
{
    /// <summary>
    /// A wild bird. Not stored with chunks (the population system keeps the world stocked around players), moved by its
    /// brain behaviour instead of a physics behaviour, and its corpse falls before it despawns.
    /// </summary>
    public class EntityBird : EntityAgent
    {
        EntityBehaviorBirdBrain brain;

        public override bool StoreWithChunk => false;

        /// <summary>Birds have no pitch-step: the client behaviour poses them in flight.</summary>
        public override bool CanStepPitch => false;

        public override bool ApplyGravity => false;

        public EntityBehaviorBirdBrain Brain => brain ??= GetBehavior<EntityBehaviorBirdBrain>();

        public override bool ShouldDespawn
        {
            get
            {
                // a killed bird's corpse falls and lies a while; one removed by a command (Die(Removed)) goes at once
                if (!Alive) return Brain == null || (DespawnReason != null && DespawnReason.Reason != EnumDespawnReason.Death) || Brain.CorpseExpired;
                if (Brain != null && Brain.Gone)
                {
                    DespawnReason ??= new EntityDespawnData { Reason = EnumDespawnReason.Expire };
                    return true;
                }
                return false;
            }
        }

        public override void OnGameTick(float dt)
        {
            base.OnGameTick(dt);
            // never let the engine's fall/liquid bookkeeping think a perched bird is falling
            if (Api.Side == EnumAppSide.Server) PositionBeforeFalling.Set(Pos.X, Pos.Y, Pos.Z);
        }

        public override bool ReceiveDamage(DamageSource damageSource, float damage)
        {
            if (BirdsConfig.Current.Invulnerable && damageSource.Type != EnumDamageType.Heal)
            {
                // still spooks the bird
                if (Api.Side == EnumAppSide.Server) Brain?.Flush(damageSource.GetCauseEntity()?.Pos?.XYZ ?? Pos.XYZ, false);
                return false;
            }
            return base.ReceiveDamage(damageSource, damage);
        }
    }
}
