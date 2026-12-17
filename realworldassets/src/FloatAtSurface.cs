using System;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Datastructures;

namespace RealWorldAssets
{
    /// <summary>
    /// Holds a swimming animal at the water's surface (server side; list it in the entity's server behaviors only).
    /// Vanilla gives a Sea-habitat animal no lift: gravity stops once it swims, and the liquid physics push it up only on Jump
    /// or while a path moves it, so an idle sea otter stays wherever its fall took it, on the bottom (new-otters, run 25314).
    /// This is the reverse of the clamp vanilla's liquid module applies to Underwater animals: while the animal is alive,
    /// swimming and not being steered up or down, it is eased toward (surface - depth), where depth is how far its position
    /// (the feet) rides below the surface.
    /// Attributes: "depth" (blocks, default 0.5), "maxRise" (motion per tick, default 0.025).
    /// </summary>
    public class EntityBehaviorFloatAtSurface : EntityBehavior
    {
        float depth = 0.5f;
        float maxRise = 0.025f;

        public EntityBehaviorFloatAtSurface(Entity entity) : base(entity) { }

        public override string PropertyName() => "realworldassets.floatatsurface";

        public override void Initialize(EntityProperties properties, JsonObject attributes)
        {
            base.Initialize(properties, attributes);
            depth = attributes["depth"].AsFloat(depth);
            maxRise = attributes["maxRise"].AsFloat(maxRise);
        }

        public override void OnGameTick(float deltaTime)
        {
            if (entity.World.Side != EnumAppSide.Server || !entity.Alive || !entity.Swimming) return;
            if (entity is EntityAgent agent && agent.Controls.FlyVector.Y != 0) return; // a path or a task is moving it up or down

            // the top of this column of water: the highest liquid block at most 6 above the feet, and its fill level
            IBlockAccessor ba = entity.World.BlockAccessor;
            var p = entity.Pos.AsBlockPos;
            int start = p.Y;
            Block top = ba.GetBlock(p, BlockLayersAccess.Fluid);
            if (top == null || !top.IsLiquid()) return;
            while (p.Y < start + 6)
            {
                p.Y++;
                Block above = ba.GetBlock(p, BlockLayersAccess.Fluid);
                if (above == null || !above.IsLiquid()) { p.Y--; break; }
                top = above;
            }
            double surface = p.Y + Math.Max(1, top.LiquidLevel) / 8.0;
            double dy = surface - depth - entity.Pos.Y;
            var motion = entity.Pos.Motion;
            if (dy > 0.02)
            {
                // rise, faster when deep, never faster than maxRise
                motion.Y = Math.Max(motion.Y, Math.Min(maxRise, dy * 0.08));
            }
            else if (dy > -0.1 && motion.Y < 0)
            {
                // at the surface: damp any sinking so it bobs rather than slowly drowning under a land animal's reduced gravity
                motion.Y *= 0.5;
            }
        }
    }
}
