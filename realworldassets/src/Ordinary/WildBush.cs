using Vintagestory.API.Common;

namespace RealWorldAssets.Ordinary
{
    /// <summary>
    /// The wild bushes' block entity behaviour, "RealWorldWildBush", where Real World is not installed to bring it. Real World's
    /// thickets hold ten times vanilla's bushes, so there it leaves nine in ten without berries (src/Worldgen/WildBushes.cs); an
    /// ordinary world has as few of them as of vanilla's own, so here it does nothing and every bush bears.
    /// </summary>
    public class BEBehaviorWildBush : BlockEntityBehavior
    {
        public BEBehaviorWildBush(BlockEntity blockentity) : base(blockentity) { }
    }

    /// <summary>Registers what the blocktypes name of Real World's, on both sides, where Real World is not there to do it.</summary>
    public class OrdinaryRegistrations : ModSystem
    {
        public override void Start(ICoreAPI api)
        {
            if (!Land.RealWorldInstalled(api)) api.RegisterBlockEntityBehaviorClass("RealWorldWildBush", typeof(BEBehaviorWildBush));
        }
    }
}
