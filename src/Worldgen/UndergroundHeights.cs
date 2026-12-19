using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// The rest of the underground at vanilla's depth below the real ground (docs/GAMEPLAY.md, "Ores and minerals"), by the rule of
    /// <see cref="OreDepthSystem"/>: every column is a vanilla column lifted to the real ground. Worlds made from 2026-12-18 on
    /// (<see cref="WorldParams.HeightRules"/> 1); older ones keep what their chunks were made with. What vanilla ties to the world's
    /// total height or to fixed heights, and what is done here:
    /// <list type="bullet">
    /// <item>Caves start anywhere from y 8 to the top of the world: in a world 1,504 blocks tall a sixth, and in one 3,700 tall a
    /// fifteenth of vanilla's caves were within reach of the ground. They start in 256 blocks, lifted by the offset of the ground over
    /// their start, with vanilla's lava and basalt floor at the vanilla column's bottom (so no cave runs below it).</item>
    /// <item>Underground patches (stalactites, glowworms, locust nests, boulders and stones on cave floors) pick y between 0 and the
    /// ground (<see cref="GeneratePatch"/>, called by <see cref="SurfaceResources"/>), and the glowworms' and locust nests' own
    /// height limits move with them.</item>
    /// <item>Meteorites are refused above y 250, which is nearly all land.</item>
    /// <item>The tiled dungeon lies 20 to 40 blocks under the sea whatever the ground above it; its stairs give up after 40 pieces.</item>
    /// </list>
    /// </summary>
    public static class UndergroundHeights
    {
        const string HarmonyId = "realworld.underground";
        static Harmony harmony;
        static volatile bool active;
        static volatile TerrainModel model;
        static int worldTop = 256;

        /// <summary>This world's underground follows the ground (a Real World world with HeightRules 1).</summary>
        public static bool Active => active;

        /// <summary>How far what is being placed on this thread is lifted from its vanilla height (0: nothing is).</summary>
        [ThreadStatic] static int lift;

        /// <summary>The ground's model, as soon as there is one (nothing is generated before).</summary>
        public static TerrainModel Terrain { set => model = active ? value : null; }

        /// <summary>Before the deposits are read (<see cref="CavesLifted"/> decides saltpeter's tries): from <see cref="OreDepthSystem"/>.</summary>
        public static void Patch(WorldParams p, ILogger log)
        {
            if (harmony != null || p.HeightRules < 1) return;
            worldTop = p.MapSizeY;
            var h = harmony = new Harmony(HarmonyId);
            void P(string what, MethodBase m, string prefix = null, string transpiler = null, string finalizer = null)
            {
                HarmonyMethod H(string n) => n == null ? null : new HarmonyMethod(typeof(UndergroundHeights), n);
                if (m == null) throw new MissingMethodException(what);
                h.Patch(m, prefix: H(prefix), transpiler: H(transpiler), finalizer: H(finalizer));
            }
            void Try(string what, Action a)
            {
                try { a(); }
                catch (Exception e) { log.Warning("Real World: {0} keep vanilla's fixed heights: {1}", what, (e.InnerException ?? e).Message); }
            }
            Try("caves", () =>
            {
                var gen = AccessTools.Method(typeof(GenCaves), nameof(GenCaves.GeneratePartial));
                var set = AccessTools.Method(typeof(GenCaves), "SetBlocks");
                try
                {
                    P("GenCaves.GeneratePartial", gen, nameof(CavePrefix), nameof(CaveStartTranspiler), nameof(ResetLift));
                    P("GenCaves.SetBlocks", set, nameof(CaveBlocksPrefix), nameof(CaveBlocksTranspiler));
                }
                catch
                {
                    // one without the other would put lifted caves' lava at the world's floor, or low starts everywhere
                    if (gen != null) h.Unpatch(gen, HarmonyPatchType.All, HarmonyId);
                    if (set != null) h.Unpatch(set, HarmonyPatchType.All, HarmonyId);
                    CavesLifted = false;
                    throw;
                }
                CavesLifted = true;
            });
            Try("glowworms", () => P("BlockGlowworms", Placer(typeof(BlockGlowworms)), transpiler: nameof(GlowwormTranspiler)));
            Try("locust nests", () => P("BlockLocustNest", Placer(typeof(BlockLocustNest)), transpiler: nameof(NestTranspiler)));
            Try("locust nests' locusts", () => P("BlockEntityLocustNest", AccessTools.Method(typeof(BlockEntityLocustNest), "OnBlockPlaced"), transpiler: nameof(NestKindTranspiler)));
            Try("loose stones in caves", () =>
            {
                P("BlockLooseRock", Placer(typeof(BlockLooseRock)), transpiler: nameof(SeaTranspiler));
                P("BlockLooseRock.tryPlace", AccessTools.Method(typeof(BlockLooseRock), "tryPlace"), transpiler: nameof(SeaTranspiler));
            });
            Try("meteorites", () => P("BlockMeteorite", Placer(typeof(BlockMeteorite)), transpiler: nameof(MeteoriteTranspiler)));
            Try("tiled dungeons", () => P("ModSystemTiledDungeons.TryPregenerateTiledDungeon", AccessTools.Method(typeof(ModSystemTiledDungeons), "TryPregenerateTiledDungeon"), prefix: nameof(DungeonPrefix)));
            active = true;
        }

        public static void Unpatch()
        {
            active = false;
            CavesLifted = false;
            harmony?.UnpatchAll(HarmonyId);
            harmony = null;
            model = null;
        }

        static MethodBase Placer(Type t) => AccessTools.DeclaredMethod(t, "TryPlaceBlockForWorldGen",
            new[] { typeof(IBlockAccessor), typeof(BlockPos), typeof(BlockFacing), typeof(IRandom), typeof(BlockPatchAttributes) });

        // ------------------------------------------------------------------ what the patched code calls

        /// <summary>A vanilla height (a limit, the lava's level) where it is now.</summary>
        public static int Lifted(int vanillaY) => vanillaY + lift;
        /// <summary>The lowest y a cave may reach: vanilla's 1, lifted.</summary>
        public static double CaveFloor() => 1.0 + lift;
        /// <summary>The height caves start in.</summary>
        public static int CaveWorldHeight(GenPartial _) => OreDepthSystem.VanillaMapHeight;
        /// <summary>The highest ground a meteorite may hit: vanilla's 250 of 256.</summary>
        public static int MeteoriteTop() => worldTop - 6;

        static void ResetLift() => lift = 0;

        // ------------------------------------------------------------------ caves

        /// <summary>Whether the caves are lifted (then saltpeter needs vanilla's tries, not more for a taller world).</summary>
        public static volatile bool CavesLifted;

        /// <summary>Each thread's lifts of the last chunks asked: 121 cave starts per chunk, each asked for by 121 chunks.</summary>
        sealed class LiftCache
        {
            public const int Size = 2048;
            public TerrainModel Of;
            public readonly long[] Key = new long[Size];
            public readonly int[] Lift = new int[Size];
        }
        [ThreadStatic] static LiftCache liftCache;

        /// <summary>The lift of the caves that start in a chunk: its centre's. The model's ground, not a map chunk's, as every chunk a
        /// cave crosses must get the same.</summary>
        static int ChunkLift(int cx, int cz)
        {
            var m = model;
            if (m == null) return 0;
            var c = liftCache;
            if (c == null || c.Of != m)
            {
                liftCache = c = new LiftCache { Of = m };
                Array.Fill(c.Key, -1L);
            }
            long key = ((long)cx << 32) | (uint)cz;
            int i = (int)((uint)(cx * 64 + cz) % LiftCache.Size);
            if (c.Key[i] == key) return c.Lift[i];
            int l = OreDepthSystem.Offset(m.TopY(cx * 32 + 16, cz * 32 + 16));
            c.Key[i] = key;
            c.Lift[i] = l;
            return l;
        }

        static void CavePrefix(int __1, int __2, int __3, int __4) => lift = ChunkLift(__1 + __3, __2 + __4);

        static void CaveBlocksPrefix(ref double __4) => __4 += lift;

        static IEnumerable<CodeInstruction> CaveStartTranspiler(IEnumerable<CodeInstruction> code)
        {
            var field = AccessTools.Field(typeof(GenPartial), "worldheight");
            return Replace(code, "the caves' start height", 1, (l, i) => l[i].LoadsField(field), c => new[] { Call(nameof(CaveWorldHeight)) }, replace: true);
        }

        /// <summary>SetBlocks in the lifted column: its floor (1.0, four clamps), the lava and basalt level (11 in four places, 12 in one) and
        /// the height the geologic activity fills with lava (activity × 16 / 128).</summary>
        static IEnumerable<CodeInstruction> CaveBlocksTranspiler(IEnumerable<CodeInstruction> code)
        {
            var field = AccessTools.Field(typeof(GenPartial), "worldheight");
            var l1 = Replace(code, "the caves' floor", 4, (l, i) => l[i].opcode == OpCodes.Ldc_R8 && (double)l[i].operand == 1.0 && i + 2 < l.Count && l[i + 2].LoadsField(field),
                c => new[] { Call(nameof(CaveFloor)) }, replace: true);
            var l2 = Replace(l1, "the caves' lava level", -1, (l, i) => l[i].LoadsConstant(11) || l[i].LoadsConstant(12), c => new[] { Call(nameof(Lifted)) });
            return Replace(l2, "the caves' lava depth", 1, (l, i) => i > 0 && l[i].opcode == OpCodes.Div && l[i - 1].LoadsConstant(128), c => new[] { Call(nameof(Lifted)) });
        }

        // ------------------------------------------------------------------ what is in caves

        static IEnumerable<CodeInstruction> GlowwormTranspiler(IEnumerable<CodeInstruction> code) =>
            Replace(SeaTranspiler(code), "the glowworms' lowest height", 1, (l, i) => l[i].LoadsConstant(25), c => new[] { Call(nameof(Lifted)) });

        static IEnumerable<CodeInstruction> NestTranspiler(IEnumerable<CodeInstruction> code) =>
            Replace(code, "the nests' lowest height", 1, (l, i) => l[i].LoadsConstant(25), c => new[] { Call(nameof(Lifted)) });

        /// <summary>Every sea level the method reads is the lifted column's.</summary>
        static IEnumerable<CodeInstruction> SeaTranspiler(IEnumerable<CodeInstruction> code)
        {
            var sea = AccessTools.PropertyGetter(typeof(IWorldAccessor), nameof(IWorldAccessor.SeaLevel));
            return Replace(code, "the sea level", 1, (l, i) => l[i].Calls(sea), c => new[] { Call(nameof(Lifted)) });
        }

        /// <summary>A nest is corrupt by its height over the sea level: the nest's y in the vanilla column (also when placed by hand).</summary>
        static IEnumerable<CodeInstruction> NestKindTranspiler(IEnumerable<CodeInstruction> code)
        {
            var y = AccessTools.PropertyGetter(typeof(BlockPos), "Y");
            var yField = AccessTools.Field(typeof(BlockPos), "Y");
            var list = Replace(code, "the nest's height", 1, (l, i) => (yField != null && l[i].LoadsField(yField)) || (y != null && l[i].Calls(y)),
                c => new[] { new CodeInstruction(OpCodes.Ldarg_0), Call(nameof(NestY)) });
            return list;
        }

        public static int NestY(int y, BlockEntity nest) => active ? OreDepthSystem.VanillaY(nest.Api?.World?.BlockAccessor, nest.Pos) : y;

        static IEnumerable<CodeInstruction> MeteoriteTranspiler(IEnumerable<CodeInstruction> code) =>
            Replace(code, "the meteorites' highest ground", 1, (l, i) => l[i].LoadsConstant(250), c => new[] { Call(nameof(MeteoriteTop)) }, replace: true);

        /// <summary>
        /// Vanilla's BlockPatch.Generate (VSEssentials 1.22) for an Underground patch: y is drawn in the vanilla column and lifted with it,
        /// where vanilla draws it between 0 and the real ground.
        /// </summary>
        public static void GeneratePatch(BlockPatch p, IBlockAccessor ba, IRandom rnd, int posX, int posZ, int firstBlockId, ActionBoolReturn<int, int> intersects)
        {
            float n = p.Quantity.nextFloat(1f, rnd) + 1f;
            if (p.BlocksByRockType == null || !p.BlocksByRockType.TryGetValue(firstBlockId, out var blocks)) blocks = p.Blocks;
            if (blocks == null || blocks.Length == 0) return;
            var pos = new BlockPos(0);
            try
            {
                while (n-- > 0f && (n >= 1f || rnd.NextFloat() <= n))
                {
                    pos.X = posX + (int)p.OffsetX.nextFloat(1f, rnd);
                    pos.Z = posZ + (int)p.OffsetZ.nextFloat(1f, rnd);
                    pos.Y = 1;
                    if (!ba.IsValidPos(pos) || intersects != null && intersects(pos.X, pos.Z)) continue;
                    int k = GameMath.Mod((int)p.BlockCodeIndex.nextFloat(1f, rnd), blocks.Length);
                    var h = ba.GetChunk(pos.X / 32, 0, pos.Z / 32)?.MapChunk?.WorldGenTerrainHeightMap;
                    if (h == null) break;
                    int s = h[pos.Z % 32 * 32 + pos.X % 32];
                    lift = OreDepthSystem.Offset(s);
                    pos.Y = rnd.NextInt(Math.Max(1, OreDepthSystem.VanillaTop(s) - 1)) + lift;
                    blocks[k].TryPlaceBlockForWorldGen(ba, pos, BlockFacing.UP, rnd, p.Attributes);
                }
            }
            finally { lift = 0; }
        }

        // ------------------------------------------------------------------ tiled dungeons

        /// <summary>The spot last lifted: the generator tries one spot up to five times.</summary>
        [ThreadStatic] static BlockPos dungeonSpot;

        /// <summary>Half the size (blocks) of the area whose lowest ground a dungeon is placed under, and the steps of the look.</summary>
        const int DungeonHalf = 48, DungeonStep = 24;

        /// <summary>The dungeon as deep under the lowest ground above it as vanilla puts it under the sea's level.</summary>
        static void DungeonPrefix(BlockPos __3)
        {
            var m = model;
            if (m == null || __3 == null || ReferenceEquals(__3, dungeonSpot)) return;
            dungeonSpot = __3;
            int low = int.MaxValue;
            for (int dz = -DungeonHalf; dz <= DungeonHalf; dz += DungeonStep)
                for (int dx = -DungeonHalf; dx <= DungeonHalf; dx += DungeonStep)
                    low = Math.Min(low, m.TopY(__3.X + dx, __3.Z + dz));
            __3.Y += OreDepthSystem.Offset(low);
        }

        // ------------------------------------------------------------------ transpiler help

        static CodeInstruction Call(string name) => new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(UndergroundHeights), name));

        /// <summary>
        /// Puts <paramref name="add"/> after (or in the place of) every instruction that matches. Throws unless there are <paramref name="count"/>
        /// of them (-1: at least one), so a changed game is reported and left as it is, not patched blind.
        /// </summary>
        internal static List<CodeInstruction> Replace(IEnumerable<CodeInstruction> code, string what, int count, System.Func<List<CodeInstruction>, int, bool> match,
            System.Func<CodeInstruction, CodeInstruction[]> add, bool replace = false)
        {
            var list = new List<CodeInstruction>(code);
            var res = new List<CodeInstruction>(list.Count + 8);
            int found = 0;
            for (int i = 0; i < list.Count; i++)
            {
                if (!match(list, i)) { res.Add(list[i]); continue; }
                found++;
                var ins = add(list[i]);
                if (replace) ins[0].MoveLabelsFrom(list[i]).MoveBlocksFrom(list[i]);
                else res.Add(list[i]);
                res.AddRange(ins);
            }
            if (count < 0 ? found == 0 : found != count) throw new InvalidOperationException($"expected {(count < 0 ? "some" : count)} of {what}, found {found}");
            return res;
        }
    }
}
