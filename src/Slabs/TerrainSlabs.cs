using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using RealWorld.Worldgen;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.Client.NoObf;
using Vintagestory.GameContent;
using Vintagestory.GameContent.Mechanics;
using Vintagestory.ServerMods;

namespace RealWorld.Blocks
{
    /// <summary>A half-height ground block (assets/realworld/blocktypes/*slab.json).</summary>
    public interface ITerrainSlab { }

    /// <summary>What every terrain slab does alike: faces and what can stand on it.</summary>
    static class SlabFaces
    {
        /// <summary>
        /// Whether a face is hidden (face cull mode Callback). Sides against another terrain slab (the same height) are
        /// hidden whatever its kind, so two different slabs side by side don't draw their touching faces into each
        /// other; otherwise a face is hidden only behind an opaque face. The top is always drawn unless covered.
        /// </summary>
        public static bool Merge(int facing, Block neighbour)
        {
            if (neighbour == null) return false;
            int opposite = BlockFacing.ALLFACES[facing].Opposite.Index;
            if (facing != BlockFacing.UP.Index && facing != BlockFacing.DOWN.Index && neighbour is ITerrainSlab) return true;
            return neighbour.SideOpaque[opposite] && neighbour.SideSolid[opposite];
        }
    }

    public class BlockTerrainSlab : Block, ITerrainSlab
    {
        public override bool ShouldMergeFace(int facingIndex, Block neighbourBlock, int intraChunkIndex3d)
            => SlabFaces.Merge(facingIndex, neighbourBlock);

        public override bool CanAttachBlockAt(IBlockAccessor blockAccessor, Block block, BlockPos pos, BlockFacing blockFace, Cuboidi attachmentArea = null)
            => blockFace == BlockFacing.UP || base.CanAttachBlockAt(blockAccessor, block, pos, blockFace, attachmentArea);
    }

    /// <summary>Soil slab: grows and loses its grass like vanilla's soil, and grows tall grass on top.</summary>
    public class BlockSoilSlab : BlockSoil, ITerrainSlab
    {
        public override bool ShouldMergeFace(int facingIndex, Block neighbourBlock, int intraChunkIndex3d)
            => SlabFaces.Merge(facingIndex, neighbourBlock);

        public override bool CanAttachBlockAt(IBlockAccessor blockAccessor, Block block, BlockPos pos, BlockFacing blockFace, Cuboidi attachmentArea = null)
            => blockFace == BlockFacing.UP || base.CanAttachBlockAt(blockAccessor, block, pos, blockFace, attachmentArea);
    }

    /// <summary>Forest floor slab: as vanilla's forest floor.</summary>
    public class BlockForestFloorSlab : BlockForestFloor, ITerrainSlab
    {
        public override bool ShouldMergeFace(int facingIndex, Block neighbourBlock, int intraChunkIndex3d)
            => SlabFaces.Merge(facingIndex, neighbourBlock);

        public override bool CanAttachBlockAt(IBlockAccessor blockAccessor, Block block, BlockPos pos, BlockFacing blockFace, Cuboidi attachmentArea = null)
            => blockFace == BlockFacing.UP || base.CanAttachBlockAt(blockAccessor, block, pos, blockFace, attachmentArea);
    }

    /// <summary>
    /// Things standing on a terrain slab sit on its top, half a block down: plants, grass, flowers, mushrooms, berry
    /// bushes, saplings, loose stones, snow, campfires, chests, beds, lanterns, torches, ground storage, and anything else
    /// without a solid side (not doors, ladders or things hung on walls). They are drawn half a block lower (a patch on
    /// the chunk mesher, after vanilla's own farmland adjustment), their selection and collision boxes move with them, and
    /// so do what their block entities draw, their particles, their cracks and debris, and someone lying in a bed (see
    /// <see cref="PatchClientFollowers"/>). Things stacked on them follow. A tree that grows from a sapling on a slab
    /// turns the slab back into its full block, so the trunk stands on it, and so does a solid block (a log, planks)
    /// placed on a slab while the game runs (see <see cref="PatchPlaced"/>).
    /// Slabs take their fertility from the block they stand for, so plants that need fertile ground take to them.
    /// </summary>
    public static class TerrainSlabs
    {
        const int Ext = 34, ExtLayer = Ext * Ext;
        const float Drop = -0.5f;
        /// <summary>How many things drawn lower may stand on each other on a slab (a two-high plant, piled ground storage).</summary>
        const int MaxStack = 4;
        static Harmony harmony;
        static ICoreClientAPI capi;
        /// <summary>In single player the server and the client share these statics: each side's patches go on once,
        /// whichever side comes first (the server, which has no mesher).</summary>
        static bool commonPatched, mesherPatched;
        static bool[] isSlab, offsets, attached;
        static int[] fullOf;
        [ThreadStatic] static int depth, placeDepth, tickDepth, decalDepth, debrisDepth;
        [ThreadStatic] static BlockPos below, probe;
        [ThreadStatic] static LoweredParticles loweredParticles;
        /// <summary>The server's main thread, once the game runs: the only place a slab is filled under a placed block.</summary>
        static volatile int serverThread = -1;

        public static void RegisterClasses(ICoreAPI api)
        {
            api.RegisterBlockClass("realworld.BlockTerrainSlab", typeof(BlockTerrainSlab));
            api.RegisterBlockClass("realworld.BlockSoilSlab", typeof(BlockSoilSlab));
            api.RegisterBlockClass("realworld.BlockForestFloorSlab", typeof(BlockForestFloorSlab));
        }

        /// <summary>Once the blocks are loaded: which are slabs and what may stand on them, and the slabs' fertility.</summary>
        public static void Setup(ICoreAPI api)
        {
            var world = api.World;
            var slabs = new Slabs(world);
            int n = world.Blocks.Count;
            var slab = new bool[n];
            var off = new bool[n];
            var full = new int[n];
            foreach (var b in world.Blocks)
            {
                if (b == null || b.BlockId <= 0 || b.BlockId >= n) continue;
                if (b is ITerrainSlab)
                {
                    slab[b.BlockId] = true;
                    full[b.BlockId] = slabs.FullOf(b.BlockId);
                    var f = full[b.BlockId] > 0 ? world.GetBlock(full[b.BlockId]) : null;
                    if (f != null) b.Fertility = f.Fertility;
                }
            }
            var att = new bool[n];
            foreach (var b in world.Blocks)
                if (b?.Code != null && b.BlockId > 0 && b.BlockId < n)
                {
                    off[b.BlockId] = !slab[b.BlockId] && StandsOn(b);
                    att[b.BlockId] = Attached(b);
                }
            isSlab = slab; offsets = off; fullOf = full; attached = att;
        }

        /// <summary>Whether a block sits on the block below like a plant does: no solid side, and not fixed to a wall.</summary>
        internal static bool StandsOn(Block b)
        {
            if (b.Code == null || b.DrawType == EnumDrawType.Empty || b.IsLiquid() || b.ForFluidsLayer) return false;
            for (int f = 0; f < 6; f++) if (b.SideSolid[f]) return false;
            if (Attached(b)) return false;
            // other blocks in several parts (two-high plants are plants: they follow their lower half; a bed's two
            // halves both stand on the ground)
            if (b is not BlockPlant && b is not BlockBed && b.Variant != null && b.Variant.ContainsKey("part")) return false;
            // things that join their neighbours, which are often on full ground: fences, palisades, wattle, narrow
            // logs, segments; mechanical power, chutes and hoppers; fruit tree parts, stalagmites
            if (b is BlockMPBase || b is IBlockItemFlow || b is BlockFruitTreePart || b is BlockStalagSection) return false;
            string path = b.Code.Path;
            if (path.Contains("fence") || path.StartsWith("palisade") || path.StartsWith("wattle") || path.StartsWith("lognarrow") || path.Contains("segment")) return false;
            if (path.StartsWith("chiseled") || path.StartsWith("microblock")) return false;
            return true;
        }

        /// <summary>
        /// Fixed to a wall, a ceiling or its neighbours rather than standing on the block below: doors, ladders, things
        /// hung on walls (toolracks, shelves, antler mounts, wall signs), wall torches and oil lamps, coatings and decors.
        /// Neither drawn lower nor a reason to fill the slab below.
        /// </summary>
        static bool Attached(Block b)
        {
            if (b is BlockBaseDoor || b is BlockAntlerMount || b is BlockFullCoating || b.DrawType == EnumDrawType.SurfaceLayer) return true;
            if (b.HasBehavior<BlockBehaviorHorizontalAttachable>() || b.HasBehavior<BlockBehaviorLadder>() || b.HasBehavior<BlockBehaviorDoor>()) return true;
            if (b.BlockEntityBehaviors != null) foreach (var be in b.BlockEntityBehaviors) if (be.Name == "Door") return true;
            string path = b.Code?.Path ?? "";
            if (b is BlockGroundAndSideAttachable && !path.EndsWith("-up")) return true;
            return path.Contains("ladder") || path.Contains("-wall");
        }

        public static void Patch(ICoreAPI api, ILogger log)
        {
            // each patch on its own: one that fails (a changed game method) is reported and the others still go on. The
            // flags are set once every patch has been tried: they keep the other side of a single player game from patching
            // the same methods twice (under a lock, should the two sides ever get here at once)
            lock (patchGate) PatchLocked(api, log);
        }

        static readonly object patchGate = new object();

        static void PatchLocked(ICoreAPI api, ILogger log)
        {
            harmony ??= new Harmony("realworld.slabs");
            if (!commonPatched)
            {
                Try(log, "trees grown on slabs", () =>
                {
                    var grow = AccessTools.Method(typeof(TreeGen), nameof(TreeGen.GrowTree));
                    if (grow != null) harmony.Patch(grow, prefix: new HarmonyMethod(typeof(TerrainSlabs), nameof(TreeOnSlab)));
                });
                Try(log, "boxes", () => PatchBoxes(api, log));
                Try(log, "placed blocks", () => PatchPlaced(api, log));
                Try(log, "beds", PatchBed);
                Try(log, "the hoe", PatchHoe);
                Try(log, "world particles", () => PatchWorldParticles(log));
                Try(log, "debris", () => PatchDebris(log));
                Try(log, "animals spawned on slabs", PatchSpawn);
                commonPatched = true;
            }
            if (api is ICoreServerAPI sapi)
                sapi.Event.ServerRunPhase(EnumServerRunPhase.RunGame, () => serverThread = Environment.CurrentManagedThreadId);
            if (api is ICoreClientAPI clientApi) capi = clientApi;
            if (api.Side == EnumAppSide.Client && !mesherPatched)
            {
                Try(log, "the mesher", () => PatchMesher(log));
                Try(log, "client followers", () => PatchClientFollowers(api, log));
                mesherPatched = true;
            }
        }

        static void Try(ILogger log, string what, Action patch)
        {
            try { patch(); }
            catch (Exception e)
            {
                log.Error("Real World: the slab patch for {0} failed ({1}); things standing on slabs there float half a block up.", what, e.Message);
            }
        }

        public static void Unpatch()
        {
            harmony?.UnpatchAll("realworld.slabs");
            harmony = null;
            commonPatched = mesherPatched = false;
            serverThread = -1;
            capi = null;
        }

        // ---- drawing

        static void PatchMesher(ILogger log)
        {
            var m = AccessTools.Method(typeof(ChunkTesselator), "TesselateBlock",
                new[] { typeof(Block), typeof(int), typeof(int), typeof(int), typeof(int), typeof(int) });
            if (m == null) { log.Warning("Real World: the chunk mesher was not found; things on slabs are drawn half a block up."); return; }
            harmony.Patch(m, transpiler: new HarmonyMethod(typeof(TerrainSlabs), nameof(MesherTranspiler)));
        }

        static IEnumerable<CodeInstruction> MesherTranspiler(IEnumerable<CodeInstruction> instructions)
        {
            var finalY = AccessTools.Field(typeof(TCTCache), nameof(TCTCache.finalY));
            var extIndex = AccessTools.Field(typeof(TCTCache), nameof(TCTCache.extIndex3d));
            var vars = AccessTools.Field(typeof(ChunkTesselator), "vars");
            var blocksExt = AccessTools.Field(typeof(ChunkTesselator), "currentChunkBlocksExt");
            var offset = AccessTools.Method(typeof(TerrainSlabs), nameof(DrawOffset));
            bool done = false;
            foreach (var ins in instructions)
            {
                yield return ins;
                if (done || !ins.StoresField(finalY)) continue;
                done = true;
                // vars.finalY += DrawOffset(currentChunkBlocksExt, vars.extIndex3d, block)
                yield return new CodeInstruction(OpCodes.Ldarg_0);
                yield return new CodeInstruction(OpCodes.Ldfld, vars);
                yield return new CodeInstruction(OpCodes.Dup);
                yield return new CodeInstruction(OpCodes.Ldfld, finalY);
                yield return new CodeInstruction(OpCodes.Ldarg_0);
                yield return new CodeInstruction(OpCodes.Ldfld, blocksExt);
                yield return new CodeInstruction(OpCodes.Ldarg_0);
                yield return new CodeInstruction(OpCodes.Ldfld, vars);
                yield return new CodeInstruction(OpCodes.Ldfld, extIndex);
                yield return new CodeInstruction(OpCodes.Ldarg_1);
                yield return new CodeInstruction(OpCodes.Call, offset);
                yield return new CodeInstruction(OpCodes.Add);
                yield return new CodeInstruction(OpCodes.Stfld, finalY);
                // AddSnowSides(vars, currentChunkBlocksExt, block)
                yield return new CodeInstruction(OpCodes.Ldarg_0);
                yield return new CodeInstruction(OpCodes.Ldfld, vars);
                yield return new CodeInstruction(OpCodes.Ldarg_0);
                yield return new CodeInstruction(OpCodes.Ldfld, blocksExt);
                yield return new CodeInstruction(OpCodes.Ldarg_1);
                yield return new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(TerrainSlabs), nameof(AddSnowSides)));
            }
            if (!done) throw new InvalidOperationException("TesselateBlock no longer sets vars.finalY");
        }

        /// <summary>How far to draw a block lower: half a block on a slab, or on a stack of things drawn lower that stands
        /// on one (a plant's upper half, piled ground storage).</summary>
        public static float DrawOffset(Block[] ext, int index, Block block)
        {
            var off = offsets;
            if (off == null || block == null || block.BlockId >= off.Length || !off[block.BlockId]) return 0;
            for (int i = index - ExtLayer, n = 0; i >= 0 && n < MaxStack; i -= ExtLayer, n++)
            {
                var b = ext[i];
                if (b == null || b.BlockId >= off.Length) return 0;
                if (isSlab[b.BlockId]) return Drop;
                if (!off[b.BlockId]) return 0;
            }
            return 0;
        }

        /// <summary>
        /// The mesher leaves out the side of a snow layer against snow as deep in the next column. Where that snow lies on a slab, and so is drawn
        /// half a block lower, the side is in plain sight: left out, the sky showed through every second step of a snowy slope.
        /// </summary>
        public static void AddSnowSides(TCTCache vars, Block[] ext, Block block)
        {
            if (offsets == null || block == null || block.FaceCullMode != EnumFaceCullMode.MergeSnowLayer) return;
            int index = vars.extIndex3d;
            if (DrawOffset(ext, index, block) != 0) return;
            for (int f = 0; f < 4; f++)
            {
                if ((vars.drawFaceFlags & 1 << f) != 0) continue;
                int beside = index + (f == 0 ? -Ext : f == 1 ? 1 : f == 2 ? Ext : -1);   // north, east, south, west
                if (beside >= 0 && beside < ext.Length && DrawOffset(ext, beside, ext[beside]) != 0) vars.drawFaceFlags |= 1 << f;
            }
        }

        // ---- boxes

        static void PatchBoxes(ICoreAPI api, ILogger log)
        {
            var args = new[] { typeof(IBlockAccessor), typeof(BlockPos) };
            var seen = new HashSet<MethodBase>();
            var enter = new HarmonyMethod(typeof(TerrainSlabs), nameof(BoxesEnter));
            var leave = new HarmonyMethod(typeof(TerrainSlabs), nameof(BoxesLeave));
            var types = BlockTypes(api);
            int patched = 0;
            foreach (var t in types)
                foreach (var name in new[] { nameof(Block.GetSelectionBoxes), nameof(Block.GetCollisionBoxes), nameof(Block.GetParticleCollisionBoxes) })
                {
                    var m = AccessTools.DeclaredMethod(t, name, args);
                    if (m == null || m.IsAbstract || !seen.Add(m)) continue;
                    harmony.Patch(m, prefix: enter, finalizer: leave);
                    patched++;
                }
            log.Notification("Real World: {0} box methods follow things standing on slabs.", patched);
        }

        static void BoxesEnter() => depth++;

        /// <summary>The outermost call (an override may call its base) moves the boxes of a block standing on a slab down.</summary>
        static void BoxesLeave(Block __instance, IBlockAccessor __0, BlockPos __1, ref Cuboidf[] __result)
        {
            if (--depth > 0) return;
            depth = 0;
            if (debrisDepth > 0) return;
            var off = offsets;
            var blockAccessor = __0; var pos = __1;
            if (__result == null || __result.Length == 0 || off == null || pos == null || blockAccessor == null) return;
            int id = __instance.BlockId;
            if (id <= 0 || id >= off.Length || !off[id] || !OnSlab(blockAccessor, pos)) return;
            var moved = new Cuboidf[__result.Length];
            for (int i = 0; i < moved.Length; i++) moved[i] = __result[i]?.OffsetCopy(0, Drop, 0);
            __result = moved;
        }

        static bool OnSlab(IBlockAccessor ba, BlockPos pos)
        {
            // box queries come by the thousand (physics, ray casts): one position per thread, not one per call
            var below = TerrainSlabs.below ??= new BlockPos(0);
            below.Set(pos.X, pos.Y - 1, pos.Z);
            below.dimension = pos.dimension;
            for (int n = 0; n < MaxStack; n++, below.Y--)
            {
                var b = ba.GetBlock(below);
                if (b == null || b.BlockId >= isSlab.Length) return false;
                if (isSlab[b.BlockId]) return true;
                if (!offsets[b.BlockId]) return false;
            }
            return false;
        }

        /// <summary>Whether the block at a position is drawn half a block lower.</summary>
        static bool Lowered(IBlockAccessor ba, BlockPos pos)
        {
            var off = offsets;
            if (off == null || ba == null || pos == null) return false;
            var b = ba.GetBlock(pos);
            return b != null && b.BlockId > 0 && b.BlockId < off.Length && off[b.BlockId] && OnSlab(ba, pos);
        }

        static bool Lowered(IBlockAccessor ba, double x, double y, double z)
        {
            var at = probe ??= new BlockPos(0);
            at.SetAndCorrectDimension((int)Math.Floor(x), (int)Math.Floor(y), (int)Math.Floor(z));
            return Lowered(ba, at);
        }

        // ---- what a block entity draws, emits or seats at its own position

        /// <summary>The Block class and every block class in use that derives from it.</summary>
        static HashSet<Type> BlockTypes(ICoreAPI api)
        {
            var types = new HashSet<Type> { typeof(Block) };
            foreach (var b in api.World.Blocks)
                for (var t = b?.GetType(); t != null && typeof(Block).IsAssignableFrom(t); t = t.BaseType) types.Add(t);
            return types;
        }

        /// <summary>
        /// The client side of a block drawn lower that the chunk mesh does not carry: the contents and work pieces vanilla
        /// draws with renderers of their own (a pot on a campfire, knapping, clay forming, molds, signs), animated block
        /// entities (a chest's lid), the particles a block emits (flames, smoke), and the cracks while breaking it.
        /// </summary>
        static void PatchClientFollowers(ICoreAPI api, ILogger log)
        {
            int renderers = 0, other = 0;
            var transpiler = new HarmonyMethod(typeof(TerrainSlabs), nameof(RendererTranspiler));
            foreach (var name in new[] { "FirepitContentsRenderer", "PotInFirepitRenderer", "KnappingRenderer", "ClayFormRenderer",
                "AnvilWorkItemRenderer", "ForgeContentsRenderer", "IngotMoldRenderer", "ToolMoldRenderer", "BlockEntitySignRenderer",
                "BlockEntitySignPostRenderer", "BloomeryContentsRenderer", "FruitpressContentsRenderer" })
            {
                var t = AccessTools.TypeByName("Vintagestory.GameContent." + name);
                if (t == null || AccessTools.Field(t, "pos")?.FieldType != typeof(BlockPos)) { log.Warning("Real World: {0} not found; what it draws stays half a block up on slabs.", name); continue; }
                foreach (var m in AccessTools.GetDeclaredMethods(t))
                    if ((m.Name == "OnRenderFrame" || m.Name == "RenderRecipeOutLine") && !m.IsAbstract)
                    {
                        harmony.Patch(m, transpiler: transpiler);
                        renderers++;
                    }
            }

            var anim = AccessTools.DeclaredMethod(typeof(AnimatableRenderer), nameof(AnimatableRenderer.OnRenderFrame));
            if (anim != null) { harmony.Patch(anim, transpiler: new HarmonyMethod(typeof(TerrainSlabs), nameof(AnimatableTranspiler))); other++; }

            var types = BlockTypes(api);
            var tickArgs = new[] { typeof(IAsyncParticleManager), typeof(BlockPos), typeof(float), typeof(float) };
            var tickEnter = new HarmonyMethod(typeof(TerrainSlabs), nameof(TickEnter));
            var tickLeave = new HarmonyMethod(typeof(TerrainSlabs), nameof(TickLeave));
            var decalArgs = new[] { typeof(IWorldAccessor), typeof(MeshData), typeof(BlockPos) };
            var decalEnter = new HarmonyMethod(typeof(TerrainSlabs), nameof(DecalEnter));
            var decalLeave = new HarmonyMethod(typeof(TerrainSlabs), nameof(DecalLeave));
            foreach (var t in types)
            {
                var tick = AccessTools.DeclaredMethod(t, nameof(Block.OnAsyncClientParticleTick), tickArgs);
                if (tick != null && !tick.IsAbstract) { harmony.Patch(tick, prefix: tickEnter, finalizer: tickLeave); other++; }
                var decal = AccessTools.DeclaredMethod(t, nameof(Block.OnDecalTesselation), decalArgs);
                if (decal != null && !decal.IsAbstract) { harmony.Patch(decal, prefix: decalEnter, finalizer: decalLeave); other++; }
            }
            log.Notification("Real World: {0} renderers and {1} particle, crack and animation methods follow things standing on slabs.", renderers, other);
        }

        /// <summary>After every Matrixf.Identity() and Matrixf.Set(..) in a renderer: move the model half a block down when
        /// the block at the renderer's position is drawn lower.</summary>
        static IEnumerable<CodeInstruction> RendererTranspiler(IEnumerable<CodeInstruction> instructions, MethodBase original)
        {
            var pos = AccessTools.Field(original.DeclaringType, "pos");
            var shift = AccessTools.Method(typeof(TerrainSlabs), nameof(ShiftMatrix));
            var targets = new HashSet<MethodInfo>
            {
                AccessTools.Method(typeof(Matrixf), nameof(Matrixf.Identity), Type.EmptyTypes),
                AccessTools.Method(typeof(Matrixf), nameof(Matrixf.Set), new[] { typeof(float[]) }),
                AccessTools.Method(typeof(Matrixf), nameof(Matrixf.Set), new[] { typeof(double[]) }),
            };
            foreach (var ins in instructions)
            {
                yield return ins;
                if (pos != null && (ins.opcode == OpCodes.Call || ins.opcode == OpCodes.Callvirt) && ins.operand is MethodInfo mi && targets.Contains(mi))
                {
                    // matrix on the stack: ShiftMatrix(matrix, this.pos)
                    yield return new CodeInstruction(OpCodes.Ldarg_0);
                    yield return new CodeInstruction(OpCodes.Ldfld, pos);
                    yield return new CodeInstruction(OpCodes.Call, shift);
                }
            }
        }

        public static Matrixf ShiftMatrix(Matrixf matrix, BlockPos pos)
        {
            var api = capi;
            if (matrix != null && api != null && Lowered(api.World.BlockAccessor, pos)) matrix.Translate(0f, Drop, 0f);
            return matrix;
        }

        static AccessTools.FieldRef<AnimatableRenderer, Vec3d> _animPos;

        static AccessTools.FieldRef<AnimatableRenderer, Vec3d> animPos => _animPos ??= AccessTools.FieldRefAccess<AnimatableRenderer, Vec3d>("pos");

        /// <summary>Mat4f.Identity(ModelMat) in AnimatableRenderer.OnRenderFrame becomes AnimatableIdentity(ModelMat, this).</summary>
        static IEnumerable<CodeInstruction> AnimatableTranspiler(IEnumerable<CodeInstruction> instructions)
        {
            var identity = AccessTools.Method(typeof(Mat4f), nameof(Mat4f.Identity), new[] { typeof(float[]) });
            var replace = AccessTools.Method(typeof(TerrainSlabs), nameof(AnimatableIdentity));
            bool done = false;
            foreach (var ins in instructions)
            {
                if (!done && ins.Calls(identity))
                {
                    done = true;
                    yield return new CodeInstruction(OpCodes.Ldarg_0).MoveLabelsFrom(ins);
                    yield return new CodeInstruction(OpCodes.Call, replace);
                    continue;
                }
                yield return ins;
            }
        }

        public static float[] AnimatableIdentity(float[] matrix, AnimatableRenderer renderer)
        {
            Mat4f.Identity(matrix);
            var api = capi;
            var at = renderer == null ? null : animPos(renderer);
            // the renderer's position is the block's corner (an animated block entity) or anything else: only a block
            // drawn lower at that very corner moves
            if (api != null && at != null && at.X == Math.Floor(at.X) && at.Y == Math.Floor(at.Y) && at.Z == Math.Floor(at.Z)
                && Lowered(api.World.BlockAccessor, at.X, at.Y, at.Z))
                Mat4f.Translate(matrix, matrix, 0f, Drop, 0f);
            return matrix;
        }

        /// <summary>A block's particle tick (the outermost call; overrides call their base): a block drawn lower spawns its
        /// particles through a manager that moves them down with it.</summary>
        static void TickEnter(ref IAsyncParticleManager __0, BlockPos __1)
        {
            if (tickDepth++ > 0 || __0 == null || __0 is LoweredParticles || !Lowered(__0.BlockAccess, __1)) return;
            var wrap = loweredParticles ??= new LoweredParticles();
            wrap.Inner = __0;
            __0 = wrap;
        }

        static void TickLeave()
        {
            if (--tickDepth < 0) tickDepth = 0;
        }

        /// <summary>The position a particle emitter spawns from, which every particle is placed relative to.</summary>
        static Vec3d EmitterBase(IParticlePropertiesProvider p)
            => p is AdvancedParticleProperties a ? a.basePos : p is SimpleParticleProperties s ? s.MinPos : null;

        sealed class LoweredParticles : IAsyncParticleManager
        {
            public IAsyncParticleManager Inner;
            public IBlockAccessor BlockAccess => Inner.BlockAccess;
            public int ParticlesAlive(EnumParticleModel model) => Inner.ParticlesAlive(model);

            // the particle thread spawns them at once (SystemRenderParticles.Spawn), so the emitter is put back after
            public int Spawn(IParticlePropertiesProvider particleProperties)
            {
                var at = EmitterBase(particleProperties);
                if (at == null) return Inner.Spawn(particleProperties);
                at.Y += Drop;
                try { return Inner.Spawn(particleProperties); }
                finally { at.Y -= Drop; }
            }
        }

        static void DecalEnter() => decalDepth++;

        /// <summary>The cracks on a block being broken (outermost call): moved down with a block drawn lower.</summary>
        static void DecalLeave(IWorldAccessor __0, MeshData __1, BlockPos __2)
        {
            if (--decalDepth > 0) return;
            decalDepth = 0;
            if (__1 != null && __0 != null && Lowered(__0.BlockAccessor, __2)) __1.Translate(0f, Drop, 0f);
        }

        /// <summary>
        /// Particles a block entity sends through the world (knapping chips, sparks off an anvil, embers off a coal pile):
        /// moved down when the emitter is in a block drawn lower. The server sends them out at once and the client mostly
        /// spawns them at once, so the emitter is put back after; the few the client queues for later are left where they
        /// are rather than moved for good.
        /// </summary>
        static void PatchWorldParticles(ILogger log)
        {
            var args = new[] { typeof(IParticlePropertiesProvider), typeof(IPlayer) };
            var enter = new HarmonyMethod(typeof(TerrainSlabs), nameof(WorldParticlesEnter));
            var leave = new HarmonyMethod(typeof(TerrainSlabs), nameof(WorldParticlesLeave));
            foreach (var name in new[] { "Vintagestory.Client.NoObf.ClientMain", "Vintagestory.Server.ServerMain" })
            {
                var m = AccessTools.TypeByName(name) is Type t ? AccessTools.DeclaredMethod(t, "SpawnParticles", args) : null;
                if (m == null) { log.Warning("Real World: {0}.SpawnParticles not found; some particles stay half a block up on slabs.", name); continue; }
                harmony.Patch(m, prefix: enter, finalizer: leave);
            }
        }

        static void WorldParticlesEnter(IWorldAccessor __instance, IParticlePropertiesProvider __0, out Vec3d __state)
        {
            __state = null;
            var at = EmitterBase(__0);
            if (at == null || __instance == null) return;
            if (__instance.Side == EnumAppSide.Client && __0.Async && Environment.CurrentManagedThreadId == RuntimeEnv.MainThreadId) return;
            if (!Lowered(__instance.BlockAccessor, at.X, at.Y, at.Z)) return;
            at.Y += Drop;
            __state = at;
        }

        static void WorldParticlesLeave(Vec3d __state)
        {
            if (__state != null) __state.Y -= Drop;
        }

        /// <summary>
        /// The debris of a block being hit or broken (BlockBreakingParticleProps, BlockBrokenParticleProps): each particle
        /// comes from CollectibleParticleProperties.RandomBlockPos, which takes its height from the block's position and
        /// partly from its boxes. While it runs the boxes stay where they are, and the position it returns moves down
        /// whole for a block drawn lower. The particles are made on the client, from the block that was there, so this
        /// works after the block is gone too (the slab under it is still there).
        /// </summary>
        static void PatchDebris(ILogger log)
        {
            var m = AccessTools.Method(typeof(CollectibleParticleProperties), nameof(CollectibleParticleProperties.RandomBlockPos));
            if (m == null) { log.Warning("Real World: CollectibleParticleProperties.RandomBlockPos not found; breaking debris stays half a block up on slabs."); return; }
            harmony.Patch(m, prefix: new HarmonyMethod(typeof(TerrainSlabs), nameof(DebrisEnter)), finalizer: new HarmonyMethod(typeof(TerrainSlabs), nameof(DebrisLeave)));
        }

        static void DebrisEnter() => debrisDepth++;

        static void DebrisLeave(IBlockAccessor __0, BlockPos __1, Block __2, Vec3d __result)
        {
            if (--debrisDepth > 0) return;
            debrisDepth = 0;
            var off = offsets;
            if (__result == null || __2 == null || off == null || __1 == null || __0 == null) return;
            int id = __2.BlockId;
            if (id > 0 && id < off.Length && off[id] && OnSlab(__0, __1)) __result.Y += Drop;
        }

        /// <summary>
        /// World-gen animals on a slab. GenCreatures takes the cell at the terrain height map + 1, which is the slab itself on Real World ground, and
        /// stands the animal at the cell's floor (y + 0.005): inside the slab's half-height collision box, so the box test refused the column.
        /// The runtime spawner raises the animal by the cell block's collision height (<c>MaxY % 1</c>); this does the same for a slab cell in
        /// world gen, so the animal stands on the slab. Whether a species may spawn in a slab cell is its spawn-cell list (asset pack, Wildlife.SlabCells).
        /// </summary>
        static void PatchSpawn()
        {
            var m = AccessTools.Method(typeof(Vintagestory.ServerMods.GenCreatures), "CanSpawnAtConditions");
            if (m != null) harmony.Patch(m, prefix: new HarmonyMethod(typeof(TerrainSlabs), nameof(SpawnOnSlab)),
                                         transpiler: new HarmonyMethod(typeof(TerrainSlabs), nameof(GenBoxTranspiler)));
            // the runtime spawner has the same box test (CanSpawnAt_offthread), and the same slope problem
            var rt = AccessTools.TypeByName("Vintagestory.Server.ServerSystemEntitySpawner");
            var m2 = rt == null ? null : AccessTools.Method(rt, "CanSpawnAt_offthread");
            if (m2 != null) harmony.Patch(m2, transpiler: new HarmonyMethod(typeof(TerrainSlabs), nameof(RuntimeBoxTranspiler)));
        }

        static IEnumerable<CodeInstruction> GenBoxTranspiler(IEnumerable<CodeInstruction> instructions)
        {
            var target = AccessTools.Method(typeof(Vintagestory.ServerMods.GenCreatures), "IsColliding", new[] { typeof(Cuboidf), typeof(Vec3d) });
            var ours = AccessTools.Method(typeof(TerrainSlabs), nameof(GenCollides));
            foreach (var ins in instructions)
            {
                if (target != null && ins.Calls(target)) { ins.opcode = OpCodes.Call; ins.operand = ours; }
                yield return ins;
            }
        }

        static IEnumerable<CodeInstruction> RuntimeBoxTranspiler(IEnumerable<CodeInstruction> instructions)
        {
            var target = AccessTools.Method(typeof(CollisionTester), "IsColliding", new[] { typeof(IBlockAccessor), typeof(Cuboidf), typeof(Vec3d), typeof(bool) });
            var ours = AccessTools.Method(typeof(TerrainSlabs), nameof(RuntimeCollides));
            foreach (var ins in instructions)
            {
                if (target != null && ins.Calls(target)) { ins.opcode = OpCodes.Call; ins.operand = ours; }
                yield return ins;
            }
        }

        static bool GenCollides(Vintagestory.ServerMods.GenCreatures g, Cuboidf box, Vec3d pos) => !TryLift(pos, () => g.IsColliding(box, pos));
        static bool RuntimeCollides(CollisionTester t, IBlockAccessor ba, Cuboidf box, Vec3d pos, bool touch) => !TryLift(pos, () => t.IsColliding(ba, box, pos, touch));

        /// <summary>
        /// A steep slope: the animal's box (about 1.3 wide for a deer, grown by 0.1) overlaps the neighbouring columns, whose ground is higher uphill,
        /// so the box collides where the animal would stand. If it collides, the animal is lifted in quarter blocks, up to the top of the cell (one
        /// block above the cell's floor, never more), to the first height where it fits, and settles onto the slope. <paramref name="pos"/> is changed
        /// in place (the spawner uses it as the spawn position); returns whether the box fits there, and leaves <paramref name="pos"/> alone if not.
        /// </summary>
        public static bool TryLift(Vec3d pos, Func<bool> colliding)
        {
            if (!colliding()) return true;
            // the heights worth trying, lowest first: quarter blocks, and exactly the tops a neighbouring column can have (a slab, half a block above the
            // cell floor; a full block, one above) just clear by 0.005. The old quarter steps from a slab's 0.505 reached only 0.755 and 1.0 (the cap),
            // never the 1.005 that clears a full block, which is why neighbouring forest floor kept refusing deer and elk (round 10)
            double y0 = pos.Y, fl = Math.Floor(y0 + 1e-6), cap = fl + 1.005;
            var tries = new List<double>();
            for (double y = y0 + 0.25; y < cap; y += 0.25) tries.Add(y);
            if (fl + 0.505 > y0 + 1e-6) tries.Add(fl + 0.505);
            tries.Add(cap);
            tries.Sort();
            foreach (double y in tries)
            {
                pos.Y = y;
                if (!colliding()) return true;
            }
            pos.Y = y0;
            return false;
        }

        static void SpawnOnSlab(IBlockAccessor blockAccessor, BlockPos pos, Vec3d posAsVec)
        {
            try
            {
                Block b = blockAccessor.GetBlock(pos);
                if (b is not ITerrainSlab) return;
                Cuboidf[] boxes = b.GetCollisionBoxes(blockAccessor, pos);
                if (boxes != null && boxes.Length > 0) posAsVec.Y = pos.Y + 0.005 + boxes[0].MaxY % 1f;
            }
            catch (Exception) { }
        }

        /// <summary>
        /// A hoe on a soil slab does nothing, and says so before the swing starts. Vanilla's ItemHoe.DoTill tills any block whose code starts with "soil" into
        /// a full farmland block, which would raise the ground half a block where the slab was (farmland has no slab
        /// form). The smallest safe fix is to leave the slab alone: the player tills the full soil beside it, or digs the
        /// slab away. Slabs exist only in Real World worlds, so vanilla worlds are untouched.
        /// </summary>
        static void PatchHoe()
        {
            var till = AccessTools.Method(typeof(ItemHoe), nameof(ItemHoe.DoTill));
            if (till != null) harmony.Patch(till, prefix: new HarmonyMethod(typeof(TerrainSlabs), nameof(HoeSkipsSlab)));
            var start = AccessTools.Method(typeof(ItemHoe), nameof(ItemHoe.OnHeldInteractStart));
            if (start != null) harmony.Patch(start, prefix: new HarmonyMethod(typeof(TerrainSlabs), nameof(HoeRefusesSlab)));
        }

        /// <summary>Refuses the hoe on a soil slab at the start (no arm swing, no tilling time), with a message on the client.</summary>
        static bool HoeRefusesSlab(ItemHoe __instance, EntityAgent byEntity, BlockSelection blockSel)
        {
            if (blockSel == null || byEntity?.World == null || byEntity.Controls.ShiftKey && byEntity.Controls.CtrlKey) return true;
            var block = byEntity.World.BlockAccessor.GetBlock(blockSel.Position);
            if (block is not ITerrainSlab || !block.Code.PathStartsWith("soil")) return true;
            (byEntity.World.Api as ICoreClientAPI)?.TriggerIngameError(__instance, "soilslab", Lang.Get("realworld:hoe-slab"));
            return false;
        }

        static bool HoeSkipsSlab(EntityAgent byEntity, BlockSelection blockSel)
        {
            if (blockSel == null || byEntity?.World == null) return true;
            return byEntity.World.BlockAccessor.GetBlock(blockSel.Position) is not ITerrainSlab;
        }

        /// <summary>Someone lying in a bed drawn lower lies lower too.</summary>
        static void PatchBed()
        {
            var getter = AccessTools.PropertyGetter(typeof(BlockEntityBed), nameof(BlockEntityBed.Position));
            if (getter != null) harmony.Patch(getter, postfix: new HarmonyMethod(typeof(TerrainSlabs), nameof(BedPosition)));
        }

        static void BedPosition(BlockEntityBed __instance, EntityPos __result)
        {
            if (__result != null && __instance?.Api != null && Lowered(__instance.Api.World.BlockAccessor, __instance.Pos)) __result.Y += Drop;
        }

        // ---- blocks placed on a slab

        /// <summary>
        /// Anything that is not drawn half a block lower (a solid block such as a log, or a fence, a door frame, a
        /// machine part) would float half a block above a slab, and a solid one would hide the slab's top. When such a
        /// block appears on a slab while the game runs, the slab becomes its full block, so the block stands on solid
        /// ground. Every way a block gets into
        /// the world at run time goes through Block.OnBlockPlaced (a player's placement, a bed's second half, a campfire
        /// built from firewood, ground storage, a falling block landing), so that is where it is caught; world
        /// generation (its own threads) is not touched.
        /// </summary>
        static void PatchPlaced(ICoreAPI api, ILogger log)
        {
            var args = new[] { typeof(IWorldAccessor), typeof(BlockPos), typeof(ItemStack) };
            var seen = new HashSet<MethodBase>();
            var enter = new HarmonyMethod(typeof(TerrainSlabs), nameof(PlacedEnter));
            var leave = new HarmonyMethod(typeof(TerrainSlabs), nameof(PlacedLeave));
            var types = BlockTypes(api);
            int patched = 0;
            foreach (var t in types)
            {
                var m = AccessTools.DeclaredMethod(t, nameof(Block.OnBlockPlaced), args);
                if (m == null || m.IsAbstract || !seen.Add(m)) continue;
                harmony.Patch(m, prefix: enter, finalizer: leave);
                patched++;
            }
            log.Notification("Real World: {0} block placement methods fill a slab under what cannot stand on it.", patched);
        }

        static void PlacedEnter() => placeDepth++;

        static void PlacedLeave(Block __instance, IWorldAccessor __0, BlockPos __1)
        {
            if (--placeDepth > 0) return;
            placeDepth = 0;
            if (__0 == null || __1 == null || __0.Side != EnumAppSide.Server || Environment.CurrentManagedThreadId != serverThread) return;
            FillUnder(__0.BlockAccessor, __1, __instance);
        }

        /// <summary>Whether a block placed on a slab needs the slab filled: it isn't drawn lower and it's something that
        /// stays (not air, water, tall grass, fire or snow, which anything replaces).</summary>
        static bool NeedsFullGround(Block b)
        {
            var off = offsets;
            int id = b?.BlockId ?? 0;
            if (off == null || id <= 0 || id >= off.Length || off[id] || isSlab[id] || attached[id]) return false;
            // (tall grass is 6000, fire 6001, snow 6100; a torch is 5001)
            return b.DrawType != EnumDrawType.Empty && !b.ForFluidsLayer && !b.IsLiquid() && b.Replaceable < 6000;
        }

        static void FillUnder(IBlockAccessor ba, BlockPos pos, Block placed)
        {
            if (!NeedsFullGround(placed)) return;
            var down = pos.DownCopy();
            var b = ba.GetBlock(down);
            if (b == null || b.BlockId >= isSlab.Length || !isSlab[b.BlockId] || fullOf[b.BlockId] <= 0) return;
            ba.SetBlock(fullOf[b.BlockId], down);
        }

        /// <summary>
        /// /rw placeqa: puts a log, a campfire under construction, a chest, a lantern, a hay bed (as a player places it), a
        /// torch and tall grass on slabs around the player, as the game would at run time, and says for each whether the
        /// slab under it became a full block (the log's should) or it stays on the slab, drawn lower (all the others).
        /// </summary>
        public static string PlaceQa(ICoreServerAPI api, IServerPlayer plr)
        {
            if (isSlab == null) return "placeqa: no slab tables (not a Real World world?)";
            var world = api.World;
            var ba = world.BlockAccessor;
            var at = plr.Entity.Pos.AsBlockPos;
            var spots = new List<BlockPos>();
            var used = new HashSet<(int, int)>();
            bool SlabWithAir(int x, int y, int z, out int top)
            {
                top = 0;
                for (int yy = y + 4; yy >= y - 6; yy--)
                {
                    var b = ba.GetBlock(new BlockPos(x, yy, z, at.dimension));
                    if (b.BlockId == 0 || (b.Replaceable >= 5000 && !isSlab[b.BlockId])) continue;
                    if (!isSlab[b.BlockId]) return false;
                    top = yy + 1;
                    return true;
                }
                return false;
            }
            for (int r = 2; r <= 10 && spots.Count < 7; r++)
                for (int dx = -r; dx <= r && spots.Count < 7; dx++)
                    for (int dz = -r; dz <= r && spots.Count < 7; dz++)
                    {
                        if (Math.Max(Math.Abs(dx), Math.Abs(dz)) != r) continue;
                        int x = at.X + dx, z = at.Z + dz;
                        bool free = true;
                        for (int ox = -1; ox <= 1 && free; ox++) for (int oz = -1; oz <= 1 && free; oz++) free = !used.Contains((x + ox, z + oz));
                        if (!free || !SlabWithAir(x, at.Y, z, out int top)) continue;
                        // all four sides on slabs at the same height too (the bed's head goes to one of them)
                        bool ok = true;
                        foreach (var f in BlockFacing.HORIZONTALS)
                            ok &= SlabWithAir(x + f.Normali.X, at.Y, z + f.Normali.Z, out int t2) && t2 == top;
                        if (!ok) continue;
                        for (int ox = -2; ox <= 2; ox++) for (int oz = -2; oz <= 2; oz++) used.Add((x + ox, z + oz));
                        spots.Add(new BlockPos(x, top, z, at.dimension));
                    }
            string[] codes = { "game:log-placed-oak-ud", "game:firepit-construct1", "game:chest-east", "game:lantern-large-up", "game:bed-hay-feet-north", "game:torch-basic-lit-up", "game:tallgrass-tall-free" };
            var lines = new List<string>();
            qaPlaced.Clear();
            for (int i = 0; i < codes.Length; i++)
            {
                if (i >= spots.Count) { lines.Add(codes[i] + ": no free slab spot"); continue; }
                var block = world.GetBlock(new AssetLocation(codes[i]));
                if (block == null) { lines.Add(codes[i] + ": no such block"); continue; }
                var pos = spots[i];
                var below = pos.DownCopy();
                string before = ba.GetBlock(below).Code.ToShortString();
                var placedAt = new List<BlockPos> { pos };
                if (block is BlockBed)
                {
                    string fail = "";
                    var sel = new BlockSelection { Position = pos.Copy(), Face = BlockFacing.UP, HitPosition = new Vec3d(0.5, 0, 0.5) };
                    if (!block.TryPlaceBlock(world, plr, new ItemStack(block), sel, ref fail)) { lines.Add(codes[i] + ": not placed (" + fail + ")"); continue; }
                    foreach (var f in BlockFacing.HORIZONTALS)
                        if (ba.GetBlock(pos.AddCopy(f)) is BlockBed) placedAt.Add(pos.AddCopy(f));
                }
                else ba.SetBlock(block.BlockId, pos);
                qaPlaced.AddRange(placedAt);
                foreach (var p in placedAt)
                {
                    var b = ba.GetBlock(p);
                    var u = ba.GetBlock(p.DownCopy());
                    lines.Add(string.Format("{0} at {1},{2},{3}: ground {4} -> {5}{6}", b.Code.ToShortString(), p.X, p.Y, p.Z,
                        p == pos ? before : "?", u.Code.ToShortString(), offsets[b.BlockId] ? " (drawn lower)" : ""));
                }
            }
            return "placeqa: " + string.Join(" | ", lines);
        }

        static readonly List<BlockPos> qaPlaced = new List<BlockPos>();

        /// <summary>
        /// /rw placeqa fall: a row of granite pillars 9 blocks north of the player, two blocks high and one apart, each topped with a
        /// sand, gravel, wet sand or muddy gravel slab and, as the control, vanilla sand. It breaks each pillar's upper
        /// granite as a player would (so the neighbours get their block update, which /setblock does not send) and 3 s later
        /// logs for each top block "[placeqa fall] CODE fell" (it left its place) or "CODE stayed".
        /// </summary>
        public static string FallQa(ICoreServerAPI api, IServerPlayer plr)
        {
            var world = api.World;
            var ba = world.BlockAccessor;
            var at = plr.Entity.Pos.AsBlockPos;
            var granite = world.GetBlock(new AssetLocation("game:rock-granite"));
            string[] codes = { "realworld:sandslab-limestone", "realworld:gravelslab-granite", "realworld:wetsandslab-limestone",
                               "realworld:muddygravelslab", "game:sand-limestone" };
            var tops = new List<(BlockPos pos, Block block)>();
            var lines = new List<string>();
            for (int i = 0; i < codes.Length; i++)
            {
                var block = world.GetBlock(new AssetLocation(codes[i]));
                if (block == null || granite == null) { lines.Add(codes[i] + ": no such block"); continue; }
                var foot = new BlockPos(at.X - 4 + 2 * i, at.Y, at.Z - 9, at.dimension);  // a gap between pillars: a block with a solid neighbour beside it counts as attached and does not fall
                ba.SetBlock(granite.BlockId, foot);
                ba.SetBlock(granite.BlockId, foot.UpCopy());
                ba.SetBlock(block.BlockId, foot.UpCopy(2));
                tops.Add((foot.UpCopy(2), block));
            }
            foreach (var (pos, _) in tops) ba.BreakBlock(pos.DownCopy(), null);
            api.Event.RegisterCallback(_ =>
            {
                foreach (var (pos, block) in tops)
                {
                    // it left its place: a block falling onto a pillar one block wide slides off it sideways (vanilla's falling
                    // block always may), so it lands on the ground beside the pillar, not on the granite left under it
                    bool fell = ba.GetBlock(pos).BlockId != block.BlockId;
                    api.Logger.Notification("[placeqa fall] {0} {1}", block.Code.ToString(), fell ? "fell" : "stayed");
                }
            }, 3000);
            // falling needs the world setting (vanilla reads it with a default of false), which the play style sets
            string setting = world.Config.HasAttribute("allowFallingBlocks") ? world.Config.GetAsString("allowFallingBlocks") : "unset";
            return $"placeqa fall: {tops.Count} pillars undermined, allowFallingBlocks {setting}{(lines.Count > 0 ? "; " + string.Join(" | ", lines) : "")}";
        }

        /// <summary>/rw placeqa break: breaks what the last /rw placeqa placed, as a player would (no player given, so
        /// every client is sent the debris), and says which of them were drawn lower.</summary>
        public static string BreakQa(ICoreServerAPI api)
        {
            if (qaPlaced.Count == 0) return "placeqa break: nothing placed yet (/rw placeqa first)";
            var world = api.World;
            var lines = new List<string>();
            foreach (var pos in qaPlaced)
            {
                var b = world.BlockAccessor.GetBlock(pos);
                if (b.BlockId == 0) continue;
                bool lower = Lowered(world.BlockAccessor, pos);
                // where its debris comes from, above the block's own position (as the clients will work it out)
                var debris = new BlockBrokenParticleProps { blockdamage = new BlockDamage { Facing = BlockFacing.UP } };
                debris.Init(api);
                debris.blockdamage.Block = b;
                debris.blockdamage.Position = pos;
                double lo = double.MaxValue, hi = double.MinValue;
                for (int i = 0; i < 64; i++) { double y = debris.Pos.Y - pos.Y; lo = Math.Min(lo, y); hi = Math.Max(hi, y); }
                b.OnBlockBroken(world, pos, null);
                lines.Add(string.Format(System.Globalization.CultureInfo.InvariantCulture, "{0} at {1},{2},{3}{4}, debris from {5:+0.00;-0.00} to {6:+0.00;-0.00}",
                    b.Code.ToShortString(), pos.X, pos.Y, pos.Z, lower ? " (drawn lower)" : "", lo, hi));
            }
            qaPlaced.Clear();
            return "placeqa break: " + string.Join(" | ", lines);
        }

        // ---- trees

        /// <summary>A tree grown on a slab (pos is the block under its trunk): the slab becomes its full block.</summary>
        static void TreeOnSlab(IBlockAccessor ba, BlockPos pos)
        {
            if (isSlab == null || ba == null || pos == null) return;
            var b = ba.GetBlock(pos);
            if (b == null || b.BlockId >= isSlab.Length || !isSlab[b.BlockId] || fullOf[b.BlockId] <= 0) return;
            ba.SetBlock(fullOf[b.BlockId], pos);
        }
    }
}
