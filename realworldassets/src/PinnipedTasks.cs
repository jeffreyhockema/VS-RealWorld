using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets
{
    /// <summary>
    /// Shore and water search shared by the two pinniped AI tasks: a column of water within a radius, a spot on the shore
    /// (solid below, nothing above, water beside it). Offsets are sorted by distance once, so a search stops at the nearest.
    /// </summary>
    static class ShoreSearch
    {
        static readonly Dictionary<int, (int dx, int dz)[]> Rings = new Dictionary<int, (int, int)[]>();

        static (int dx, int dz)[] Offsets(int radius)
        {
            lock (Rings)
            {
                if (Rings.TryGetValue(radius, out var o)) return o;
                var list = new List<(int dx, int dz)>();
                for (int dx = -radius; dx <= radius; dx++)
                    for (int dz = -radius; dz <= radius; dz++)
                        if (dx * dx + dz * dz <= radius * radius) list.Add((dx, dz));
                list.Sort((a, b) => (a.dx * a.dx + a.dz * a.dz).CompareTo(b.dx * b.dx + b.dz * b.dz));
                return Rings[radius] = list.ToArray();
            }
        }

        static bool Wet(IBlockAccessor ba, BlockPos p)
        {
            Block f = ba.GetBlock(p, BlockLayersAccess.Fluid);
            return f != null && f.IsLiquid();
        }

        /// <summary>The nearest water (any liquid) within the radius, around the entity's height; the target is the surface block's centre.</summary>
        public static bool NearestWater(Entity e, int radius, Vec3d target)
        {
            IBlockAccessor ba = e.World.BlockAccessor;
            int ex = (int)e.Pos.X, ez = (int)e.Pos.Z, ey = (int)e.Pos.Y;
            var p = new BlockPos(ex, ey, ez, e.Pos.Dimension);
            foreach (var (dx, dz) in Offsets(radius))
            {
                p.X = ex + dx; p.Z = ez + dz;
                for (int y = ey + 2; y >= ey - 6; y--)
                {
                    p.Y = y;
                    if (!Wet(ba, p)) continue;
                    // the top of this column of water (the surface), then a block or two further in, so the animal ends up afloat
                    int top = y;
                    while (top < y + 4) { p.Y = top + 1; if (!Wet(ba, p)) break; top++; }
                    target.Set(p.X + 0.5, top + 0.5, p.Z + 0.5);
                    return true;
                }
            }
            return false;
        }

        /// <summary>The nearest spot on land beside water: the block above a solid one, nothing in it, water at its side.</summary>
        public static bool NearestShore(Entity e, int radius, Vec3d target)
        {
            IBlockAccessor ba = e.World.BlockAccessor;
            int ex = (int)e.Pos.X, ez = (int)e.Pos.Z, ey = (int)e.Pos.Y;
            var p = new BlockPos(ex, ey, ez, e.Pos.Dimension);
            var q = new BlockPos(0, 0, 0, e.Pos.Dimension);
            foreach (var (dx, dz) in Offsets(radius))
            {
                int x = ex + dx, z = ez + dz;
                for (int y = ey + 3; y >= ey - 3; y--)
                {
                    p.Set(x, y, z);
                    Block here = ba.GetBlock(p);
                    if (Wet(ba, p) || (here.Id != 0 && here.SideSolid[BlockFacing.UP.Index])) continue;
                    p.Y = y - 1;
                    Block below = ba.GetBlock(p);
                    if (!below.SideSolid[BlockFacing.UP.Index] || Wet(ba, p)) continue;
                    bool water = false;
                    foreach (var f in BlockFacing.HORIZONTALS)
                        for (int dy = -1; dy <= 0 && !water; dy++)
                        {
                            q.Set(x + f.Normali.X, y + dy, z + f.Normali.Z);
                            water = Wet(ba, q);
                        }
                    if (!water) continue;
                    target.Set(x + 0.5, y, z + 0.5);
                    return true;
                }
            }
            return false;
        }

        public static bool IsThreat(Entity t, float range, Vec3d from, bool ignoreGameMode)
        {
            if (!t.Alive) return false;
            if (t is EntityPlayer pl)
            {
                if (ignoreGameMode) return true;
                var mode = pl.Player?.WorldData?.CurrentGameMode;
                return mode == EnumGameMode.Survival || mode == EnumGameMode.Guest;
            }
            string path = t.Code?.Path;
            return path != null && (path.StartsWith("wolf-") || path.StartsWith("bear-") || path.StartsWith("hyena-"));
        }
    }

    /// <summary>
    /// "pinnipedtosea": a seal or sea lion ashore runs to the sea instead of straight away from a threat (a player, wolf or bear
    /// within seekingRange, or a hit), and a stray more than maxDistanceFromWater blocks from any water walks back to it. Ends once
    /// it is afloat (vanilla's swimming flee task takes over), stuck, or out of time. Without water in reach it does nothing, so
    /// vanilla's fleeentity still runs the animal away. Task settings: movespeed, seekingRange, waterRange, maxDistanceFromWater,
    /// strayMovespeed, ignoreGameMode (test rigs: creative players count as threats).
    /// </summary>
    public class AiTaskPinnipedToSea : AiTaskBase
    {
        readonly Vec3d target = new Vec3d();
        readonly Vec3d ownPos = new Vec3d();
        readonly float moveSpeed, strayMoveSpeed, seekingRange;
        readonly int waterRange, maxFromWater;
        readonly bool ignoreGameMode;
        bool done, stray, hurt;
        long startMs;

        public AiTaskPinnipedToSea(EntityAgent entity, JsonObject taskConfig, JsonObject aiConfig) : base(entity, taskConfig, aiConfig)
        {
            moveSpeed = taskConfig["movespeed"].AsFloat(0.02f);
            strayMoveSpeed = taskConfig["strayMovespeed"].AsFloat(moveSpeed * 0.5f);
            seekingRange = taskConfig["seekingRange"].AsFloat(8f);
            waterRange = taskConfig["waterRange"].AsInt(28);
            maxFromWater = taskConfig["maxDistanceFromWater"].AsInt(12);
            ignoreGameMode = taskConfig["ignoreGameMode"].AsBool(false);
        }

        protected override void SetDefaultValues()
        {
            base.SetDefaultValues();
            ExecutionChance = 0.25;
            WhenSwimming = false;
        }

        public override void OnEntityHurt(DamageSource source, float damage)
        {
            base.OnEntityHurt(source, damage);
            if (source.Type != EnumDamageType.Heal) hurt = true;
        }

        public override bool ShouldExecute()
        {
            if (entity.World.ElapsedMilliseconds < cooldownUntilMs) return false;
            if (!PreconditionsSatisfied()) return false;
            bool threatened = hurt;
            if (!threatened)
            {
                if (rand.NextDouble() > ExecutionChance) return false;
                ownPos.SetWithDimension(entity.Pos);
                Entity t = entity.World.GetNearestEntity(ownPos, seekingRange, 4, e => ShoreSearch.IsThreat(e, seekingRange, ownPos, ignoreGameMode));
                threatened = t != null;
            }
            stray = false;
            if (!threatened)
            {
                // a stray far from water (spawned or fled inland) walks back; one beside the sea is where it should be
                if (rand.NextDouble() > 0.2 || ShoreSearch.NearestWater(entity, maxFromWater, target)) return false;
                stray = true;
            }
            hurt = false;
            if (ShoreSearch.NearestWater(entity, stray ? waterRange * 2 : waterRange, target)) return true;
            cooldownUntilMs = entity.World.ElapsedMilliseconds + 5000;   // no water near: the search reads tens of thousands of blocks, so not again at once
            return false;
        }

        public override void StartExecute()
        {
            base.StartExecute();
            done = false;
            startMs = entity.World.ElapsedMilliseconds;
            pathTraverser.WalkTowards(target, stray ? strayMoveSpeed : moveSpeed, 0.6f, () => done = true, () => done = true);
        }

        public override bool ContinueExecute(float dt)
        {
            if (!base.ContinueExecute(dt)) return false;
            if (entity.Swimming) return false;
            return !done && entity.World.ElapsedMilliseconds - startMs < 25000 && pathTraverser.Active;
        }

        public override void FinishExecute(bool cancelled)
        {
            pathTraverser.Stop();
            base.FinishExecute(cancelled);
        }
    }

    /// <summary>
    /// "pinnipedhaulout": a seal or sea lion afloat, with nobody and nothing hostile within 24 blocks, swims to the nearest shore
    /// within shoreRange blocks and hauls out there. Vanilla's getoutofwater picks a random place up to 50 blocks off, which is as
    /// likely to be a dune as the beach beside it. Task settings: movespeed, shoreRange, quietRange.
    /// </summary>
    public class AiTaskPinnipedHaulOut : AiTaskBase
    {
        readonly Vec3d target = new Vec3d();
        readonly Vec3d ownPos = new Vec3d();
        readonly float moveSpeed, quietRange;
        readonly int shoreRange;
        bool done;
        long startMs;

        public AiTaskPinnipedHaulOut(EntityAgent entity, JsonObject taskConfig, JsonObject aiConfig) : base(entity, taskConfig, aiConfig)
        {
            moveSpeed = taskConfig["movespeed"].AsFloat(0.012f);
            shoreRange = taskConfig["shoreRange"].AsInt(12);
            quietRange = taskConfig["quietRange"].AsFloat(24f);
        }

        protected override void SetDefaultValues()
        {
            base.SetDefaultValues();
            ExecutionChance = 0.05;
            WhenSwimming = true;
        }

        public override bool ShouldExecute()
        {
            if (entity.World.ElapsedMilliseconds < cooldownUntilMs) return false;
            if (!PreconditionsSatisfied() || rand.NextDouble() > ExecutionChance) return false;
            ownPos.SetWithDimension(entity.Pos);
            // a zoo animal (rwzoo) hauls out with visitors watching: the zoo's animals act as if nobody were there
            if (!entity.WatchedAttributes.GetBool("rwzoo") && entity.World.GetNearestEntity(ownPos, quietRange, 8, e => ShoreSearch.IsThreat(e, quietRange, ownPos, false)) != null) return false;
            if (ShoreSearch.NearestShore(entity, shoreRange, target)) return true;
            cooldownUntilMs = entity.World.ElapsedMilliseconds + 4000;   // no shore near: the search reads thousands of blocks, so not again at once
            return false;
        }

        public override void StartExecute()
        {
            base.StartExecute();
            done = false;
            startMs = entity.World.ElapsedMilliseconds;
            pathTraverser.WalkTowards(target, moveSpeed, 0.6f, () => done = true, () => done = true);
        }

        public override bool ContinueExecute(float dt)
        {
            if (!base.ContinueExecute(dt)) return false;
            if (!done && !entity.Swimming && entity.World.ElapsedMilliseconds - startMs > 3000 && entity.OnGround) return false;   // ashore: the haul-out is done
            return !done && entity.World.ElapsedMilliseconds - startMs < 30000 && pathTraverser.Active;
        }

        public override void FinishExecute(bool cancelled)
        {
            pathTraverser.Stop();
            base.FinishExecute(cancelled);
        }
    }
}
