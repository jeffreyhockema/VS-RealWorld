using System;
using HarmonyLib;
using RealWorld.ClimateRules;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Fruiting wild berry bushes at vanilla's rate (docs/GAMEPLAY.md "Surface resources", the user's "per-plant parity").
    /// Our understory thickets (salal, huckleberry, salmonberry, thimbleberry, blackberry, Oregon grape) stay as dense as
    /// they are, about 30,000 bushes a km2, but only <see cref="FruitingShare"/> of them bear: the rest are vanilla's
    /// "barren" wild bush, leafy, never showing berries and giving none when picked (BEBehaviorFruitingBush's health state
    /// Barren: drop rate 0, berries hidden in the mesh).
    /// <para>The state is set once, when worldgen places the bush (the block entity's first OnBlockPlaced, with no item
    /// stack), from a hash of the position, and it stays: vanilla keeps a wild bush's health state for good (it is saved
    /// as "wildBushState" and only a bush grown from a cutting loses it). A bush the player places, or grows from a cutting
    /// of a barren one, behaves as vanilla's.</para>
    /// </summary>
    public class WildBushesSystem : ModSystem
    {
        public override void Start(ICoreAPI api)
        {
            api.RegisterBlockEntityBehaviorClass(WildBushes.BehaviorName, typeof(BEBehaviorRealWorldWildBush));
        }
    }

    public static class WildBushes
    {
        /// <summary>The block entity behaviour for a content mod's fruitingbush blocktype, listed after vanilla's FruitingBush
        /// (Real World Asset Pack's salal, huckleberry, salmonberry, ...).</summary>
        public const string BehaviorName = "RealWorldWildBush";

        /// <summary>
        /// The share of our wild bushes that bear fruit. Vanilla's berry patches (worldgen/blockpatches/berrybush.json, times
        /// the patch chance multiplier 2.5) in a temperate forest, forest 0.6 or more: blueberry 0.25 patches a chunk of about
        /// 6.8 bushes, blackberry 0.2 of 8.1, wild strawberry 0.2 of 12.8, about 5.9 bushes a chunk if every one finds fertile
        /// ground, about 3 a chunk (2,800 a km2) with half of them lost to rock, water, the slope and other plants. Our
        /// understory places about 30,000 a km2 (progression checklist, seeds 1001 to 1004), so 0.09 of them bear.
        /// </summary>
        public const float FruitingShare = 0.09f;

        /// <summary>Whether a worldgen-placed wild bush at this position bears fruit (fixed per position).</summary>
        public static bool Bears(int x, int y, int z) => GameMath.MurmurHash3Mod(x + 7919, y - 4241, z + 104729, 10000) < FruitingShare * 10000;

        /// <summary>
        /// How far back a barren bush of ours catches up after a long gap (game days): enough to settle dormant or leafy, the
        /// only thing that shows on a barren bush (its berries are hidden in every state).
        /// </summary>
        public const double BarrenCatchUpDays = 2;

        /// <summary>How far back a fruiting bush of ours catches up after a long gap (game months): its last flowering and ripening.</summary>
        public const double FruitingCatchUpMonths = 2;

        static Harmony harmony, clientHarmony;
        /// <summary>The bush whose update is running (server main thread), and what it asked of MarkDirty meanwhile.</summary>
        [ThreadStatic] static BlockEntity deferring;
        [ThreadStatic] static bool deferredDirty, deferredRedraw;
        [ThreadStatic] static int shownBefore;

        /// <summary>
        /// Time jumps with our wild bushes (Real World worlds only). Vanilla's BlockEntityFastForwardGrowth.Update replays
        /// every 3 to 4 game hours since a bush last ran, up to a year, and a wild bush's step calls MarkDirty(true) almost
        /// every time: each call queues a block redraw that the server sends as its own packet (DirtyBlocks is a queue, not a
        /// set), and the client redraws the chunk for each. Vanilla's wild bushes are about 3 a chunk; our thickets are about
        /// 30 a chunk (about 53,000 bushes loaded at view distance 768), so the menu's month (an earlier month is 11 months
        /// ahead) stopped the server for minutes: 155 s at view distance 768 and 118 s at 512 after a 99-day jump, four fifths
        /// of it sending those packets. Two changes, on our own bushes only (vanilla's blocks and vanilla worlds are
        /// untouched):
        /// <list type="bullet">
        /// <item>The MarkDirty calls of one update are held and made once at its end. The client gets the same final state
        /// as from vanilla's last call. The redraw goes with it only when what the bush shows changed (growth state, wild
        /// state or health): vanilla asks for one at nearly every step, so every chunk with bushes was redrawn every few
        /// seconds at view distance 768 (about 30 bushes a chunk, each updating every 3 to 4 game hours). A changed bush
        /// still redraws on the client by itself too (its mesh behaviour rebuilds when the packet changes its state).</item>
        /// <item>A bush further behind than its cap starts its catch-up at the cap: a barren one <see cref="BarrenCatchUpDays"/>,
        /// a fruiting one <see cref="FruitingCatchUpMonths"/>. Its state then follows the recent weather as vanilla's would;
        /// only the older part of the replay, which a year's cycle has overwritten anyway, is skipped.</item>
        /// </list>
        /// </summary>
        public static void Patch(ILogger log)
        {
            if (harmony != null) return;
            var update = AccessTools.Method(typeof(BlockEntityFastForwardGrowth), "Update", new[] { typeof(float) });
            var dirty = AccessTools.Method(typeof(BlockEntity), nameof(BlockEntity.MarkDirty), new[] { typeof(bool), typeof(IPlayer) });
            if (update == null || dirty == null) { log.Warning("Real World: BlockEntityFastForwardGrowth.Update or BlockEntity.MarkDirty was not found; a time jump makes every wild bush catch up in full"); return; }
            harmony = new Harmony("realworld.bushes");
            try
            {
                harmony.Patch(update, prefix: new HarmonyMethod(typeof(WildBushes), nameof(UpdatePrefix)), finalizer: new HarmonyMethod(typeof(WildBushes), nameof(UpdateFinalizer)));
                harmony.Patch(dirty, prefix: new HarmonyMethod(typeof(WildBushes), nameof(MarkDirtyPrefix)));
            }
            catch (Exception e)
            {
                // a game update that renames what the prefix injects (___totalHoursLastUpdate) must not stop the world loading
                log.Error("Real World: could not patch wild bushes' catch-up ({0}); a time jump makes every wild bush catch up in full", e.Message);
                harmony.UnpatchAll("realworld.bushes");
                harmony = null;
            }
        }

        /// <summary>
        /// The client's side of the same flood (Real World worlds only). Vanilla's FruitingBushState.FromTreeAttributes
        /// sets the wild state to none and then back to the saved one, and that setter marks the mesh dirty whenever the
        /// value differs, so every block entity packet for a wild bush, even one that changed nothing shown, rebuilt the
        /// bush's mesh and redrew its chunk (BEBehaviorFruitingBushMesh). Each bush sends one every 3 to 4 game hours, so
        /// at view distance 768 (about 53,000 of ours) the client re-meshed 250 to 360 chunks every 5 s for minutes on
        /// end, from about 3 game hours into a session, at about 1 GB of allocations every 5 s, and its memory grew by
        /// about 2 GB. After our bushes read a packet, the mesh stays as it is unless their growth state or wild state
        /// changed: for a wild bush those are all its mesh shows (its health is its wild state).
        /// </summary>
        public static void PatchClient(ILogger log)
        {
            if (clientHarmony != null) return;
            var read = AccessTools.Method(typeof(BEBehaviorFruitingBush), nameof(BEBehaviorFruitingBush.FromTreeAttributes), new[] { typeof(ITreeAttribute), typeof(IWorldAccessor) });
            if (read == null) { log.Warning("Real World: BEBehaviorFruitingBush.FromTreeAttributes was not found; wild bushes redraw their chunk on every update"); return; }
            clientHarmony = new Harmony("realworld.bushes.client");
            try
            {
                clientHarmony.Patch(read, prefix: new HarmonyMethod(typeof(WildBushes), nameof(ReadPrefix)), postfix: new HarmonyMethod(typeof(WildBushes), nameof(ReadPostfix)));
            }
            catch (Exception e)
            {
                log.Error("Real World: could not patch wild bushes' redraw ({0}); wild bushes redraw their chunk on every update", e.Message);
                clientHarmony.UnpatchAll("realworld.bushes.client");
                clientHarmony = null;
            }
        }

        public static void Unpatch()
        {
            harmony?.UnpatchAll("realworld.bushes");
            harmony = null;
            deferring = null;
            clientHarmony?.UnpatchAll("realworld.bushes.client");
            clientHarmony = null;
        }

        /// <summary>
        /// Whether a bush is one of the thicket bushes this applies to: its blocktype lists our behaviour
        /// (<see cref="BehaviorName"/>), whichever mod's domain it is in (Real World Asset Pack's fruitingbush.json). Vanilla's own
        /// bushes do not, and stay as vanilla has them.
        /// </summary>
        static bool IsOurs(BlockEntity be) => be?.GetBehavior<BEBehaviorRealWorldWildBush>() != null;

        static void ReadPrefix(BEBehaviorFruitingBush __instance, IWorldAccessor worldAccessForResolve, out int __state)
        {
            var st = __instance.BState;
            __state = worldAccessForResolve?.Side == EnumAppSide.Client && st != null && st.WildBushState != null && !st.MeshDirty
                && IsOurs(__instance.Blockentity) ? (int)st.Growthstate | ((int)st.WildBushState.Value << 4) : -1;
        }

        static void ReadPostfix(BEBehaviorFruitingBush __instance, int __state)
        {
            var st = __instance.BState;
            if (__state < 0 || st?.WildBushState == null) return;
            if (((int)st.Growthstate | ((int)st.WildBushState.Value << 4)) == __state) st.MeshDirty = false;
        }

        static void UpdatePrefix(BlockEntityFastForwardGrowth __instance, ref double ___totalHoursLastUpdate, out bool __state)
        {
            __state = false;
            if (!ClimatePatches.Active || __instance is not BlockEntityWildFruitingBush || !IsOurs(__instance)) return;
            var cal = __instance.Api?.World?.Calendar;
            if (cal == null) return;
            bool barren = __instance.GetBehavior<BEBehaviorFruitingBush>()?.BState?.WildBushState == EnumFruitingBushHealthState.Barren;
            double capHours = (barren ? BarrenCatchUpDays : FruitingCatchUpMonths * cal.DaysPerMonth) * cal.HoursPerDay;
            double now = cal.TotalHours;
            if (now - ___totalHoursLastUpdate > capHours) ___totalHoursLastUpdate = now - capHours;
            deferring = __instance;
            deferredDirty = deferredRedraw = false;
            shownBefore = Shown(__instance);
            __state = true;
        }

        static Exception UpdateFinalizer(BlockEntityFastForwardGrowth __instance, bool __state, Exception __exception)
        {
            if (!__state || !ReferenceEquals(deferring, __instance)) return __exception;
            deferring = null;
            if (LeafOnly(__instance.GetBehavior<BEBehaviorFruitingBush>())) deferredDirty = true;
            if (deferredDirty) __instance.MarkDirty(deferredRedraw && Shown(__instance) != shownBefore);
            return __exception;
        }

        /// <summary>
        /// A barren wild bush stays in leaf. Vanilla runs it through flowering, ripening and ripe all the same, only without
        /// showing it: nine in ten of our bushes said "Fresh fruit for about 5 days" under the crosshair, could be picked for
        /// nothing, and drew animals looking for berries. Every one of those asks for the growth state, so it goes back to
        /// mature; winter's dormancy stays. Bushes of older worlds settle in the first seconds after they load (UpdateFinalizer).
        /// True if it changed anything.
        /// </summary>
        public static bool LeafOnly(BEBehaviorFruitingBush bush)
        {
            var st = bush?.BState;
            if (st?.WildBushState != EnumFruitingBushHealthState.Barren) return false;
            if (st.Growthstate != EnumFruitingBushGrowthState.Flowering && st.Growthstate != EnumFruitingBushGrowthState.Ripening && st.Growthstate != EnumFruitingBushGrowthState.Ripe) return false;
            st.Growthstate = EnumFruitingBushGrowthState.Mature;
            st.TransitionHoursLeft = bush.GetHoursForNextStage();
            return true;
        }

        /// <summary>What decides a bush's mesh (BEBehaviorFruitingBushMesh): growth state, wild state and health, in one number.</summary>
        static int Shown(BlockEntity be)
        {
            var bush = be.GetBehavior<BEBehaviorFruitingBush>();
            var st = bush?.BState;
            if (st == null) return -1;
            return (int)st.Growthstate | ((int)(st.WildBushState ?? (EnumFruitingBushHealthState)15) << 4) | ((int)bush.GetHealthState() << 8);
        }

        static bool MarkDirtyPrefix(BlockEntity __instance, bool redrawOnClient)
        {
            if (deferring == null || !ReferenceEquals(__instance, deferring)) return true;
            deferredDirty = true;
            deferredRedraw |= redrawOnClient;
            return false;
        }
    }

    /// <summary>Makes most worldgen-placed wild bushes barren (see <see cref="WildBushes"/>); listed after vanilla's FruitingBush.</summary>
    public class BEBehaviorRealWorldWildBush : BlockEntityBehavior
    {
        public BEBehaviorRealWorldWildBush(BlockEntity blockentity) : base(blockentity) { }

        public override void OnBlockPlaced(ItemStack byItemStack = null)
        {
            base.OnBlockPlaced(byItemStack);
            // an ordinary world's bushes are as few as vanilla's, and all bear (Real World: Flora & Fauna places them there)
            if (byItemStack != null || Api?.Side != EnumAppSide.Server || !ClimatePatches.Active || Block?.Variant["state"] != "wild") return;
            var bush = Blockentity.GetBehavior<BEBehaviorFruitingBush>();
            if (bush?.BState == null || WildBushes.Bears(Pos.X, Pos.Y, Pos.Z)) return;
            bush.BState.WildBushState = EnumFruitingBushHealthState.Barren;
            WildBushes.LeafOnly(bush);
            Blockentity.MarkDirty(true);
        }
    }
}
