using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Threading;
using HarmonyLib;
using RealWorld.ClimateRules;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Trees, shrubs and plants by vegetation class (docs/VEGETATION.md "Placement"), in Real World worlds that have
    /// vegetation data. Everything stays inside vanilla's vegetation pass (<see cref="GenVegetationAndPatches"/>), so the
    /// road and ruin passes' <see cref="IBlockPatchModifier"/>s, the forest floor and the slab pass work as before:
    /// <list type="bullet">
    /// <item><b>Trees:</b> vanilla's <c>genTrees</c> is replaced, chunk by chunk, where the chunk has class data: a fixed
    /// number of candidate spots, each kept with a chance from its own block's class (the class's trees per hectare, its
    /// age, and a gap noise), the species from the class's tree weights and the size class from its age, through
    /// <see cref="TreeRoster.Resolve"/>. Spots without data get vanilla's chance and the roster's climate pick.</item>
    /// <item><b>Region maps:</b> the forest and shrub density maps are set from the classes' treeDensity and shrubDensity,
    /// so everything vanilla decides by them (grass and flower patches, forest-floor soil and plants, the shrub count,
    /// creatures) follows the class too.</item>
    /// <item><b>Shrubs</b> (vanilla's small bushy trees): a share of them become young trees of the class's species (the
    /// understory trees: hemlock and cedar under the canopy, vine maple, willow); none where the class has no trees.</item>
    /// <item><b>Plants:</b> <see cref="UnderstoryPass.MixAt"/> gets the chunk's main class's understory weights scaled by its
    /// shrubDensity; the forest floor under each tree uses the tree's own class.</item>
    /// </list>
    /// Where a world has no vegetation data none of this runs, and the trial pick (TreeRoster) and the patches' own limits
    /// decide, as before.
    /// </summary>
    public static class VegetationPlacement
    {
        // ------------------------------------------------------------------ tuning (see also VegetationClasses)

        /// <summary>Candidate tree spots per chunk; each is kept with chance stems / Candidates (so up to 96 trees).</summary>
        public const int Candidates = 96;
        /// <summary>Vanilla's mean candidates per chunk (treengenproperties.json treesPerChunk), for spots without data.</summary>
        const float VanillaTreesPerChunk = 70;
        /// <summary>The share of vanilla's shrub spots that grow a young tree of the class (the rest grow nothing).</summary>
        public const double ShrubTreeShare = 0.15;
        /// <summary>An understory tree's size: this range times its species' smallest size.</summary>
        public const float ShrubScaleMin = 0.25f, ShrubScaleMax = 0.5f;

        // ------------------------------------------------------------------ state

        static Harmony harmony;
        static ICoreServerAPI sapi;
        static VegetationMap map;
        /// <summary>The fire mosaic (<c>.rwf</c>), set before <see cref="Enable"/>; null where the world has none.</summary>
        public static VegetationMap Fire;
        /// <summary>The pioneer species of young burns (config/fire-pioneers.json); null if the file is missing.</summary>
        public static FirePioneers Pioneers;
        /// <summary>Off by /rwveg pioneers off (QA: a burn without its pioneers, in chunks generated from then on).</summary>
        public static volatile bool UsePioneers = true;
        static VegetationClasses classes;
        static UnderstoryPass understory;
        static GenVegetationAndPatches veg;
        static volatile bool active;
        static int seed;

        /// <summary>Off: the class placement steps aside for newly generated chunks (for comparing, /rwveg classes off).</summary>
        public static volatile bool UseClasses = true;

        public static VegetationClasses Classes => classes;

        /// <summary>The id of the class `playa` (dry lake beds) in the vegetation data, 0 if the world has none.</summary>
        static int playaClass;

        /// <summary>Whether the block column (x, z) is a dry lake bed (LANDFIRE's playa class).</summary>
        public static bool OnPlaya(int x, int z) => playaClass > 0 && map != null && map.ClassAtBlock(x, z) == playaClass;

        // vanilla's private state of GenVegetationAndPatches
        static AccessTools.FieldRef<GenVegetationAndPatches, ushort[]> fHeightmap;
        static AccessTools.FieldRef<GenVegetationAndPatches, IWorldGenBlockAccessor> fBlockAccessor;
        static AccessTools.FieldRef<GenVegetationAndPatches, WgenTreeSupplier> fTreeSupplier;
        static AccessTools.FieldRef<GenVegetationAndPatches, int> fWorldheight, fForestUL, fForestUR, fForestBL, fForestBR, fClimUL, fClimUR, fClimBL, fClimBR;
        static AccessTools.FieldRef<GenVegetationAndPatches, float> fForestMod;
        static AccessTools.FieldRef<GenVegetationAndPatches, bool> fPreventBroadly;
        static AccessTools.FieldRef<GenVegetationAndPatches, IBlockPatchModifier[]> fPatchMod;
        static AccessTools.FieldRef<GenVegetationAndPatches, BlockPos> fTmpPos;
        static AccessTools.FieldRef<ForestFloorSystem, List<BlockPatch>> fUnderTree, fOnTree;

        // stats (/rwveg stats)
        static long classColumns, treeTicks, treesPlaced, shrubTrees, regionTicks, regions;
        /// <summary>The whole vegetation pass per column, [0] with the classes switched off, [1] on.</summary>
        static readonly long[] vegColumns = new long[2], vegTicks = new long[2];
        static int errorLogged;
        static long errors;
        static readonly ConcurrentDictionary<string, int> placedBySpecies = new(StringComparer.Ordinal);
        /// <summary>The understory trees by species (reported with " (understory)" after the name, built when asked, not per tree).</summary>
        static readonly ConcurrentDictionary<string, int> placedUnder = new(StringComparer.Ordinal);
        [ThreadStatic] static long vegStart;

        static readonly ConcurrentDictionary<int, BlockPatchConfig> configByClass = new();
        static readonly ConditionalWeakTable<BlockPatchConfig, TreePatchLists> treeLists = new();

        sealed class TreePatchLists
        {
            public List<BlockPatch> Under, On;
        }

        // ------------------------------------------------------------------ set up

        /// <summary>
        /// Turns class placement on for this world (call in the world generator's init, after the understory pass is made).
        /// Does nothing, and leaves the old behaviour, when there is no vegetation map or class table.
        /// </summary>
        public static void Enable(ICoreServerAPI api, VegetationMap vegetation, UnderstoryPass understoryPass)
        {
            sapi = api;
            // (/wgen regen comes here again: until the tables below are read anew, vanilla's own placement runs)
            active = false;
            // the last init's understory configs and fire mixes belong to its own pass and class objects
            configByClass.Clear();
            fireMix.Clear();
            fireMix2.Clear();
            // a new world (single player keeps these statics from the last one): classes on, counts from zero
            UseClasses = true;
            UsePioneers = true;
            ResetStats();
            DeadWood.Reset(api);
            playaClass = 0;
            if (vegetation != null)
                foreach (var kv in vegetation.Names) if (kv.Value == "playa" && kv.Key > 0 && kv.Key < 256) playaClass = kv.Key;
            if (vegetation == null) { api.Logger.Notification("Real World: no vegetation data; trees and plants keep the climate pick."); return; }
            classes = VegetationClasses.Load(api, s => api.Logger.Warning(s));
            if (classes == null) return;
            Pioneers = FirePioneers.Load(api, s => api.Logger.Warning(s));
            veg = api.ModLoader.GetModSystem<GenVegetationAndPatches>();
            if (veg == null) { api.Logger.Warning("Real World: vanilla's vegetation generator was not found; no class placement."); return; }
            map = vegetation;
            understory = understoryPass;
            seed = api.WorldManager.Seed;
            foreach (var (id, name) in map.Names)
                if (classes[id] == null || classes[id].Key != name)
                    api.Logger.Warning("Real World: vegetation class {0} is '{1}' in the data but '{2}' in config/vegetation-classes.json; rebake or update the table.", id, name, classes[id]?.Key ?? "missing");
            map.Overlays = BuildOverlays(api, classes);
            // a class only an overlay makes is not in the baked map's name list
            foreach (var c in classes.All) if (!map.Names.ContainsKey(c.Id)) map.Names[c.Id] = c.Key;
            map.DryLakeFrom = map.DryLakeTo = 0;
            if (playaClass > 0)
                foreach (var kv in map.Names)
                    if (kv.Value == "water" && kv.Key > 0 && kv.Key < 256) { map.DryLakeFrom = (byte)kv.Key; map.DryLakeTo = (byte)playaClass; }
            foreach (var o in map.Overlays ?? Array.Empty<VegetationMap.Overlay>())
                api.Logger.Notification("Real World: vegetation overlay {0}: {1} places become class {2}.", o.Name, o.Places.Length, map.NameOf(o.To));
            try
            {
                BindFields();
                // (/wgen regen runs this again: the patches are put on once per world, Disable takes them off)
                bool patched = harmony != null;
                harmony ??= new Harmony("realworld.vegetation");
                var t = typeof(GenVegetationAndPatches);
                if (!patched)
                {
                harmony.Patch(AccessTools.Method(t, "genTrees") ?? throw new MissingMethodException(t.FullName, "genTrees"),
                    prefix: new HarmonyMethod(typeof(VegetationPlacement), nameof(GenTreesPrefix)));
                harmony.Patch(AccessTools.Method(t, "OnChunkColumnGen") ?? throw new MissingMethodException(t.FullName, "OnChunkColumnGen"),
                    prefix: new HarmonyMethod(typeof(VegetationPlacement), nameof(VegPassStart)),
                    postfix: new HarmonyMethod(typeof(VegetationPlacement), nameof(VegPassEnd)));
                harmony.Patch(AccessTools.Method(typeof(WgenTreeSupplier), nameof(WgenTreeSupplier.GetRandomShrubGenForClimate)),
                    prefix: new HarmonyMethod(typeof(VegetationPlacement), nameof(ShrubPrefix)));
                var floor = AccessTools.Method(typeof(ForestFloorSystem), "GenPatches");
                if (floor != null && fUnderTree != null) harmony.Patch(floor, prefix: new HarmonyMethod(typeof(VegetationPlacement), nameof(ForestFloorPrefix)));
                else api.Logger.Warning("Real World: vanilla's forest floor could not be hooked; plants under trees follow the climate, not the class.");
                }
            }
            catch (Exception e)
            {
                api.Logger.Error("Real World: class placement could not hook vanilla's vegetation pass ({0}); trees and plants keep the climate pick.", e.Message);
                Disable();
                return;
            }
            if (understory != null) understory.MixAt = MixAt;
            active = true;
            api.Logger.Notification("Real World: trees, shrubs and plants placed by vegetation class ({0} classes).", classes.Count);
        }

        /// <summary>The table's runtime overlays with class keys turned into ids (an unknown key is logged and skipped); null for none.</summary>
        static VegetationMap.Overlay[] BuildOverlays(ICoreServerAPI api, VegetationClasses table)
        {
            if (table.Overlays.Count == 0) return null;
            var ids = new Dictionary<string, int>(StringComparer.Ordinal);
            foreach (var c in table.All) ids[c.Key] = c.Id;
            var list = new List<VegetationMap.Overlay>();
            foreach (var s in table.Overlays)
            {
                if (s.To == null || !ids.TryGetValue(s.To, out int to))
                {
                    api.Logger.Warning("Real World: vegetation overlay '{0}' turns places into class '{1}', which the table lacks; left out.", s.Name, s.To);
                    continue;
                }
                var o = new VegetationMap.Overlay { Name = s.Name, To = (byte)to, WaterReach = s.WaterReach, MaxElevation = s.MaxElevation, Places = s.Places };
                foreach (var (keys, into) in new[] { (s.From, o.From), (s.FromNearWater, o.FromNearWater) })
                    foreach (var k in keys)
                        if (ids.TryGetValue(k, out int id)) into[id] = true;
                        else api.Logger.Warning("Real World: vegetation overlay '{0}' names class '{1}', which the table lacks.", s.Name, k);
                list.Add(o);
            }
            return list.Count == 0 ? null : list.ToArray();
        }

        static void ResetStats()
        {
            classColumns = treeTicks = treesPlaced = shrubTrees = regionTicks = regions = errors = 0;
            vegColumns[0] = vegColumns[1] = vegTicks[0] = vegTicks[1] = 0;
            errorLogged = 0;
            placedBySpecies.Clear();
            placedUnder.Clear();
        }

        public static void Disable()
        {
            active = false;
            harmony?.UnpatchAll("realworld.vegetation");
            harmony = null;
            configByClass.Clear();
            fireMix.Clear();
            fireMix2.Clear();
            map = null; Fire = null; classes = null; understory = null; veg = null; Pioneers = null; sapi = null;
            DeadWood.Reset(null);
        }

        static void BindFields()
        {
            var g = typeof(GenVegetationAndPatches);
            fHeightmap = AccessTools.FieldRefAccess<GenVegetationAndPatches, ushort[]>("heightmap");
            fBlockAccessor = AccessTools.FieldRefAccess<GenVegetationAndPatches, IWorldGenBlockAccessor>("blockAccessor");
            fTreeSupplier = AccessTools.FieldRefAccess<GenVegetationAndPatches, WgenTreeSupplier>("treeSupplier");
            fWorldheight = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("worldheight");
            fForestUL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestUpLeft");
            fForestUR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestUpRight");
            fForestBL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestBotLeft");
            fForestBR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestBotRight");
            fClimUL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateUpLeft");
            fClimUR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateUpRight");
            fClimBL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateBotLeft");
            fClimBR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateBotRight");
            fForestMod = AccessTools.FieldRefAccess<GenVegetationAndPatches, float>("forestMod");
            fPreventBroadly = AccessTools.FieldRefAccess<GenVegetationAndPatches, bool>("preventBroadly");
            fPatchMod = AccessTools.FieldRefAccess<GenVegetationAndPatches, IBlockPatchModifier[]>("patchMod");
            fTmpPos = AccessTools.FieldRefAccess<GenVegetationAndPatches, BlockPos>("tmpPos");
            try
            {
                fUnderTree = AccessTools.FieldRefAccess<ForestFloorSystem, List<BlockPatch>>("underTreePatches");
                fOnTree = AccessTools.FieldRefAccess<ForestFloorSystem, List<BlockPatch>>("onTreePatches");
            }
            catch (Exception) { fUnderTree = fOnTree = null; }
        }

        // ------------------------------------------------------------------ trees

        static bool GenTreesPrefix(GenVegetationAndPatches __instance, int chunkX, int chunkZ)
        {
            if (!active || !UseClasses) return true;
            long t0 = Stopwatch.GetTimestamp();
            try
            {
                if (!ChunkHasClasses(chunkX, chunkZ)) return true;
                GenTrees(__instance, chunkX, chunkZ);
                Interlocked.Increment(ref classColumns);
                return false;
            }
            catch (Exception e)
            {
                // logged once in full; the rest are counted in /rwveg stats (the chunk keeps the trees placed so far)
                Interlocked.Increment(ref errors);
                if (Interlocked.Exchange(ref errorLogged, 1) == 0)
                    sapi?.Logger.Error("Real World: class tree placement failed in chunk {0},{1} (later failures are counted in /rwveg stats): {2}", chunkX, chunkZ, e);
                return false;
            }
            finally { Interlocked.Add(ref treeTicks, Stopwatch.GetTimestamp() - t0); }
        }

        static bool ChunkHasClasses(int chunkX, int chunkZ)
        {
            for (int i = 0; i < 3; i++)
                for (int j = 0; j < 3; j++)
                    if (map.ClassAtBlock(chunkX * 32 + 4 + 12 * i, chunkZ * 32 + 4 + 12 * j) != 0) return true;
            return false;
        }

        /// <summary>
        /// The tree part of vanilla's genTrees, with the chance and the pick by class. Kept from vanilla: the heightmap spot,
        /// no trees in water or on infertile ground, the patch modifiers (roads, ruins), stepping down from a replaceable
        /// block, the hemisphere, the forest floor, and the world's forestation setting.
        /// </summary>
        static void GenTrees(GenVegetationAndPatches v, int chunkX, int chunkZ)
        {
            ushort[] heightmap = fHeightmap(v);
            var ba = fBlockAccessor(v);
            var supplier = fTreeSupplier(v);
            int worldheight = fWorldheight(v);
            float forestMod = fForestMod(v);
            bool preventBroadly = fPreventBroadly(v);
            var mods = fPatchMod(v);
            if (forestMod <= -1f || heightmap == null) return;
            int fUL = fForestUL(v), fUR = fForestUR(v), fBL = fForestBL(v), fBR = fForestBR(v);
            int cUL = fClimUL(v), cUR = fClimUR(v), cBL = fClimBL(v), cBR = fClimBR(v);
            var rnd = new LCGRandom(seed - 87698 + 5113);
            rnd.InitPositionSeed(chunkX, chunkZ);
            var sa = sapi;
            if (sa == null) return;
            var hemisphere = sa.World.Calendar.GetHemisphere(new BlockPos(chunkX * 32 + 16, 0, chunkZ * 32 + 16));
            var pos = new BlockPos(0);
            int placed = 0;
            for (int i = 0; i < Candidates; i++)
            {
                int lx = rnd.NextInt(32), lz = rnd.NextInt(32);
                int x = chunkX * 32 + lx, z = chunkZ * 32 + lz;
                int y = heightmap[lz * 32 + lx];
                if (y <= 0 || y >= worldheight - 15) continue;
                var cls = classes[map.ClassAtBlock(x, z)];
                int fireClass = cls == null || Fire == null ? 0 : Fire.ClassAtBlock(x, z);
                var fx = FireEffects.Of(fireClass);
                if (fx.NoOldGrowth) cls = classes.WithoutOldGrowth(cls);
                double chance;
                float forest;
                if (cls == null)
                {
                    // no data here: vanilla's chance from the forest map, and the roster's climate pick below
                    forest = GameMath.Clamp(GameMath.BiLerp(fUL, fUR, fBL, fBR, lx / 32f, lz / 32f) + forestMod * 255f, 0, 255);
                    float f = forest / 255f;
                    chance = Math.Max(0.0025f, f * f) * VanillaTreesPerChunk / Candidates;
                }
                else
                {
                    if (!cls.HasTrees) continue;
                    forest = cls.TreeDensity;
                    chance = cls.StemsPerChunk * VegetationClasses.GapFactor(seed, x, z, cls, fx.GapAmp) * fx.Trees * (1 + forestMod) / Candidates;
                }
                if (rnd.NextDouble() >= chance) continue;
                pos.Set(x, y, z);
                if (ba.GetBlock(pos, BlockLayersAccess.Fluid).IsLiquid()) continue;
                var ground = ba.GetBlock(pos);
                if (ground.Fertility == 0) continue;
                if (preventBroadly && !CanGenerate(mods, x, z)) continue;
                int climate = GameMath.BiLerpRgbColor(lx / 32f, lz / 32f, cUL, cUR, cBL, cBR);
                // a class with trees never stays bare: if no roster entry of its species can be grown (no tree mod's
                // generator, not even the base's vanilla stand-ins), vanilla's climate pick stands in (ClassTree logs it)
                TreeGenInstance tree;
                string treeSpecies = null;
                if (cls == null) tree = supplier.GetRandomTreeGenForClimate(rnd, climate, (int)forest, y, false);
                else
                {
                    tree = ClassTree(cls, rnd, climate, y, false, fireClass);
                    if (tree != null) treeSpecies = lastClassSpecies;
                    tree ??= supplier.GetRandomTreeGenForClimate(rnd, climate, (int)forest, y, false);
                }
                if (tree == null) continue;
                if (ground.Replaceable >= 6000) pos.Y--;
                tree.skipForestFloor = false;
                tree.hemisphere = hemisphere;
                tree.treesInChunkGenerated = placed;
                tree.GrowTree(ba, pos, rnd);
                // a hemlock's nodding leader, an old subalpine larch's dead spike (DeadWood.AfterGrowth), from its own random so the
                // chunk's other draws stay as they were
                if (DeadWood.HasAfterGrowth(treeSpecies))
                {
                    var nrnd = new System.Random(x * 73856093 ^ z * 19349663 ^ seed);
                    DeadWood.AfterGrowth(treeSpecies, ba, pos, nrnd.Next);
                }
                placed++;
            }
            Interlocked.Add(ref treesPlaced, placed);
            // then the chunk's dead wood: snags, fallen logs, stumps (DeadWood), from its own random. It goes by the terrain's
            // height map: the rain map vanilla's pass reads has just been raised by the trees above, so the ground under a
            // canopy would read as its treetops and only the gaps would get any
            ushort[] terrain = ba.GetMapChunk(chunkX, chunkZ)?.WorldGenTerrainHeightMap ?? heightmap;
            var drnd = new LCGRandom(seed + 31337);
            drnd.InitPositionSeed(chunkX, chunkZ);
            int cx0 = chunkX * 32, cz0 = chunkZ * 32;
            int ClimateAt(int x, int z) => GameMath.BiLerpRgbColor(GameMath.Clamp((x - cx0) / 32f, 0, 1), GameMath.Clamp((z - cz0) / 32f, 0, 1), cUL, cUR, cBL, cBR);
            DeadWood.Place(new DeadWood.Context
            {
                Ba = ba, Heightmap = terrain, ChunkX = chunkX, ChunkZ = chunkZ, WorldHeight = worldheight, Hemisphere = hemisphere,
                ClassAt = (x, z) =>
                {
                    var c = classes[map.ClassAtBlock(x, z)];
                    return c != null && Fire != null && FireEffects.Of(Fire.ClassAtBlock(x, z)).NoOldGrowth ? classes.WithoutOldGrowth(c) : c;
                },
                FireAt = (x, z) => Fire == null ? 0 : Fire.ClassAtBlock(x, z),
                CanPlace = (x, z) => !preventBroadly || CanGenerate(mods, x, z),
                MossAt = (x, z) => Moss(ClimateAt(x, z), terrain[GameMath.Clamp(z - cz0, 0, 31) * 32 + GameMath.Clamp(x - cx0, 0, 31)]),
                Species = (cls, r) => { string want = cls.PickTree(r); if (want == null) return null; TreeRoster.Resolve(want, TreeRoster.Mature, out string used); return used; },
                Snag = (cls, r, x, z) => SnagTree(cls, r, Moss(ClimateAt(x, z), terrain[(z - cz0) * 32 + (x - cx0)])),
            }, drnd);
        }

        /// <summary>A snag of the class (a species by its tree weights, grown by its roster's <c>snag</c> size class); null if
        /// that species has none.</summary>
        static TreeGenInstance SnagTree(VegetationClasses.VegClass cls, LCGRandom rnd, float moss)
        {
            string want = cls.PickTree(rnd);
            if (want == null) return null;
            TreeRoster.Resolve(want, TreeRoster.Mature, out string used);
            var v = used == null ? null : TreeRoster.Variant(used, DeadWoodSnag);
            var gen = v == null ? null : TreeRoster.Generator(v.Generator);
            if (gen == null) return null;
            return new TreeGenInstance { treeGen = gen, size = v.MinSize + (float)rnd.NextDouble() * (v.MaxSize - v.MinSize), mossGrowthChance = moss };
        }

        /// <summary>The roster size class a species' snag is grown by.</summary>
        public const string DeadWoodSnag = "snag";

        static bool CanGenerate(IBlockPatchModifier[] mods, int x, int z)
        {
            if (mods == null) return true;
            foreach (var m in mods) if (m.PreventPlacementAt(x, z, ModStdWorldGen.TreesHashCode)) return false;
            return true;
        }

        /// <summary>A tree of the class: species by its tree weights, size class by its age (an understory tree: young and small).</summary>
        /// <summary>The species id of the last tree ClassTree picked on this thread (for steps after growth, e.g. NodLeader).</summary>
        [ThreadStatic] static string lastClassSpecies;

        static TreeGenInstance ClassTree(VegetationClasses.VegClass cls, LCGRandom rnd, int climate, int y, bool understoryTree, int fireClass = 0)
        {
            lastClassSpecies = null;
            string want = cls.PickTree(rnd);
            if (want == null) return null;
            // a young burn's pioneers (fire-pioneers.json) take their share of the stems
            var pioneers = Pioneers;
            if (fireClass is 1 or 2 && pioneers != null && UsePioneers) want = pioneers.Pick(cls.Key, fireClass, rnd) ?? want;
            string size = understoryTree ? TreeRoster.Young : PickSize(cls, rnd, FireEffects.Of(fireClass));
            var v = TreeRoster.Resolve(want, size, out string used);
            var gen = v == null ? null : TreeRoster.Generator(v.Generator);
            if (gen == null)
            {
                if (unresolved.TryAdd(want, 0))
                    sapi?.Logger.Warning("Real World: no tree can be grown for {0} (no roster entry of any species has a working generator); vanilla's own pick grows in its place.", want);
                return null;
            }
            float s = understoryTree
                ? v.MinSize * (ShrubScaleMin + (float)rnd.NextDouble() * (ShrubScaleMax - ShrubScaleMin))
                : v.MinSize + (float)rnd.NextDouble() * (v.MaxSize - v.MinSize);
            (understoryTree ? placedUnder : placedBySpecies).AddOrUpdate(used, 1, (_, n) => n + 1);
            lastClassSpecies = used;
            // resin logs: vanilla's per tree, not per trunk log (TreeShape.ResinChance)
            return new TreeGenInstance { treeGen = gen, size = s, mossGrowthChance = Moss(climate, y), vinesGrowthChance = Vines(climate, y), otherBlockChance = TreeShape.ResinChance(gen, s) };
        }

        /// <summary>A size class for a tree of the class: the class's own mix, or the fire's where it has one.</summary>
        static string PickSize(VegetationClasses.VegClass cls, LCGRandom rnd, FireEffects.Effect fx)
        {
            if (fx.Sizes is not { } w) return cls.PickSize(rnd);
            double r = rnd.NextDouble() * (w.young + w.mature + w.old);
            return r < w.young ? "young" : r < w.young + w.mature ? "mature" : "old";
        }

        /// <summary>Species ids that could not be grown at all, logged once each.</summary>
        static readonly System.Collections.Concurrent.ConcurrentDictionary<string, byte> unresolved = new(StringComparer.Ordinal);

        static AccessTools.FieldRef<WgenTreeSupplier, TreeGenProperties> fTreeProps;
        static volatile bool fTreePropsFailed;

        /// <summary>
        /// Vanilla's wild-vine chance from rain and warmth (WgenTreeSupplier.GetRandomGenForClimate; treengenproperties.json
        /// vinesMinRain 0.5, vinesMinTemp 15 C): none where the rain is under 0.5, a little in a mild wet climate, most where
        /// it is warm and wet. Vines were off here before (2026-12-04: "a warm-climate liana, not an Oregon plant"); vanilla
        /// parity (2026-12-05) puts them back, as vanilla would have them, for their rope. SurfaceResources gives our tree
        /// generators vanilla's vine blocks.
        /// </summary>
        static float Vines(int climate, int y)
        {
            TreeGenProperties props;
            try
            {
                if (fTreePropsFailed) return 0;
                if (fTreeProps == null)
                {
                    try { fTreeProps = AccessTools.FieldRefAccess<WgenTreeSupplier, TreeGenProperties>("treeGenProps"); }
                    catch (Exception e)
                    {
                        fTreePropsFailed = true;
                        sapi?.Logger.Warning("Real World: vanilla's tree generator properties could not be read ({0}); no wild vines.", e.Message);
                        return 0;
                    }
                }
                props = veg == null ? null : fTreeProps(fTreeSupplier(veg));
            }
            catch (Exception) { return 0; }
            if (props == null || props.vinesMinRain >= 1 || props.descVineMinTempRel >= 1) return 0;
            int rain = Climate.GetRainFall((climate >> 8) & 0xFF, y);
            int temp = Climate.GetScaledAdjustedTemperature((climate >> 16) & 0xFF, y - TerraGenConfig.seaLevel);
            float r = Math.Max(0f, (rain / 255f - props.vinesMinRain) / (1f - props.vinesMinRain));
            float t = Math.Max(0f, (Climate.DescaleTemperature(temp) / 255f - props.descVineMinTempRel) / (1f - props.descVineMinTempRel));
            return 1.5f * r * t + 0.5f * r * GameMath.Clamp((t + 0.33f) / 1.33f, 0f, 1f);
        }

        /// <summary>Vanilla's moss-on-trees chance from rain and temperature (WgenTreeSupplier.GetRandomGenForClimate).</summary>
        static float Moss(int climate, int y)
        {
            int rain = Climate.GetRainFall((climate >> 8) & 0xFF, y);
            int temp = Climate.GetScaledAdjustedTemperature((climate >> 16) & 0xFF, y - TerraGenConfig.seaLevel);
            float r = rain / 255f, t = Climate.DescaleTemperature(temp) / 255f;
            return GameMath.Clamp((float)(2.25 * r - 0.5 + Math.Sqrt(t) * 3.0 * Math.Max(-0.5, 0.5 - t)), 0f, 1f);
        }

        // ------------------------------------------------------------------ shrubs (vanilla's shrub pass)

        static bool ShrubPrefix(LCGRandom rnd, int climate, int forest, int y, ref TreeGenInstance __result)
        {
            if (!active || !UseClasses || veg == null) return true;
            var p = fTmpPos(veg);
            var cls = classes[map.ClassAtBlock(p.X, p.Z)];
            if (cls == null) return true;
            int fireClass = Fire == null ? 0 : Fire.ClassAtBlock(p.X, p.Z);
            var fx = FireEffects.Of(fireClass);
            if (fx.NoOldGrowth) cls = classes.WithoutOldGrowth(cls);
            if (!cls.HasTrees || rnd.NextDouble() >= ShrubTreeShare * fx.Saplings) { __result = null; return false; }
            __result = ClassTree(cls, rnd, climate, y, true, fireClass);
            if (__result != null) Interlocked.Increment(ref shrubTrees);
            // nothing of the class can be grown: vanilla's own shrub pick, as for its trees
            return __result == null;
        }

        // ------------------------------------------------------------------ plants

        /// <summary>The understory weights for a chunk: its main class's (null, every patch as written, where it has no data).</summary>
        static IReadOnlyDictionary<string, double> MixAt(int chunkX, int chunkZ)
        {
            if (!active || !UseClasses) return null;
            var main = MainClass(chunkX, chunkZ);
            if (main == null || Fire == null) return main?.Mix;
            var fx = FireEffects.Of(MainFire(chunkX, chunkZ));
            if (fx.NoOldGrowth) main = classes.WithoutOldGrowth(main);
            int fc = MainFire(chunkX, chunkZ);
            var pioneers = Pioneers;
            if ((fc == 1 || fc == 2) && pioneers != null)
                return fireMix2.GetOrAdd((main.Id, fc), k => pioneers.BoostMix(main.Key, k.Item2, fx.Shrubs == 1 ? main.Mix : ScaledMix(main, fx.Shrubs), VegetationClasses.MaxUnderstoryWeight)
                    ?? (fx.Shrubs == 1 ? main.Mix : ScaledMix(main, fx.Shrubs)));
            if (fx.Shrubs == 1) return main.Mix;
            return ScaledMix(main, fx.Shrubs);
        }

        static IReadOnlyDictionary<string, double> ScaledMix(VegetationClasses.VegClass main, double shrubs) =>
            fireMix.GetOrAdd((main.Id, shrubs), k => main.Mix.ToDictionary(kv => kv.Key, kv => Math.Round(Math.Min(VegetationClasses.MaxUnderstoryWeight, kv.Value * k.Item2), 3), StringComparer.Ordinal));

        static readonly ConcurrentDictionary<(int, int), IReadOnlyDictionary<string, double>> fireMix2 = new();

        static readonly ConcurrentDictionary<(int, double), IReadOnlyDictionary<string, double>> fireMix = new();

        /// <summary>The commonest fire class of 16 spots in a chunk (0 where it has none).</summary>
        static int MainFire(int chunkX, int chunkZ)
        {
            Span<int> n = stackalloc int[8];
            for (int i = 0; i < 16; i++)
            {
                int f = Fire.ClassAtBlock(chunkX * 32 + 4 + 8 * (i & 3), chunkZ * 32 + 4 + 8 * (i >> 2));
                if (f < 8) n[f]++;
            }
            int best = 0;
            for (int f = 1; f < 8; f++) if (n[f] > n[best]) best = f;
            return best;
        }

        /// <summary>The commonest class of 16 spots in a chunk (no data only if every spot has none).</summary>
        public static VegetationClasses.VegClass MainClass(int chunkX, int chunkZ)
        {
            Span<byte> ids = stackalloc byte[16];
            for (int i = 0; i < 16; i++) ids[i] = map.ClassAtBlock(chunkX * 32 + 4 + 8 * (i & 3), chunkZ * 32 + 4 + 8 * (i >> 2));
            int best = 0, bestN = 0;
            for (int i = 0; i < 16; i++)
            {
                if (ids[i] == 0) continue;
                int n = 0;
                for (int j = 0; j < 16; j++) if (ids[j] == ids[i]) n++;
                if (n > bestN) { bestN = n; best = ids[i]; }
            }
            return classes[best];
        }

        /// <summary>Vanilla's forest floor (the plants under a new tree) keeps one patch list: give it the tree's own class's.</summary>
        static void ForestFloorPrefix(ForestFloorSystem __instance, BlockPos pos)
        {
            if (!active || understory?.Default == null) return;
            var cls = UseClasses ? classes[map.ClassAtBlock(pos.X, pos.Z)] : null;
            var config = cls == null ? understory.Default : configByClass.GetOrAdd(cls.Id, _ => understory.ConfigFor(cls.Mix));
            var lists = treeLists.GetValue(config, c => new TreePatchLists
            {
                Under = c.Patches.Where(p => p.Placement == EnumBlockPatchPlacement.UnderTrees || p.Placement == EnumBlockPatchPlacement.OnSurfacePlusUnderTrees).ToList(),
                On = c.Patches.Where(p => p.Placement == EnumBlockPatchPlacement.OnTrees).ToList(),
            });
            fUnderTree(__instance) = lists.Under;
            fOnTree(__instance) = lists.On;
        }

        // ------------------------------------------------------------------ region maps

        /// <summary>
        /// Sets a new region's forest and shrub density maps from the classes (each point the mean over about its own cell
        /// of the treeDensity / shrubDensity of the samples that have data; points without data keep what they had).
        /// </summary>
        public static void FillRegionMaps(IMapRegion region, int regionX, int regionZ)
        {
            if (!active || !UseClasses || region == null) return;
            long t0 = Stopwatch.GetTimestamp();
            var sa = sapi;
            if (sa == null) return;
            int rs = sa.WorldManager.RegionSize;
            // the two maps' points and their neighbourhoods share sample places (every 8 blocks from the region's corner): each
            // is read once
            var seen = new Dictionary<long, (VegetationClasses.VegClass c, FireEffects.Effect fx)>();
            Fill(region.ForestMap, (c, fx) => c.TreeDensity * fx.Trees, rs, regionX, regionZ, 2, 8, seen);
            Fill(region.ShrubMap, (c, fx) => c.ShrubDensity * fx.Shrubs, rs, regionX, regionZ, 1, 8, seen);
            Interlocked.Add(ref regionTicks, Stopwatch.GetTimestamp() - t0);
            Interlocked.Increment(ref regions);
        }

        static void Fill(IntDataMap2D m, System.Func<VegetationClasses.VegClass, FireEffects.Effect, double> value, int regionSize, int regionX, int regionZ, int reach, int spacing,
            Dictionary<long, (VegetationClasses.VegClass c, FireEffects.Effect fx)> seen)
        {
            if (m?.Data == null || m.InnerSize <= 0) return;
            double step = (double)regionSize / m.InnerSize;
            // sample places are whole blocks when the map's step is (the key is the place itself; other steps read every one)
            bool whole = step == Math.Floor(step);
            for (int iz = 0; iz < m.Size; iz++)
                for (int ix = 0; ix < m.Size; ix++)
                {
                    double bx = regionX * (double)regionSize + (ix - m.TopLeftPadding) * step;
                    double bz = regionZ * (double)regionSize + (iz - m.TopLeftPadding) * step;
                    double sum = 0;
                    int n = 0;
                    for (int dz = -reach; dz <= reach; dz++)
                        for (int dx = -reach; dx <= reach; dx++)
                        {
                            double sx = bx + dx * spacing, sz = bz + dz * spacing;
                            long key = whole ? ((long)sx << 32) ^ (uint)(long)sz : 0;
                            if (!whole || !seen.TryGetValue(key, out var got))
                            {
                                var cls = classes[map.ClassAt(sx + 0.5, sz + 0.5)];
                                var eff = cls == null ? default : Fire == null ? FireEffects.None : FireEffects.Of(Fire.ClassAt(sx + 0.5, sz + 0.5));
                                if (cls != null && eff.NoOldGrowth) cls = classes.WithoutOldGrowth(cls);
                                got = (cls, eff);
                                if (whole) seen[key] = got;
                            }
                            var (c, fx) = got;
                            if (c == null) continue;
                            sum += value(c, fx);
                            n++;
                        }
                    int idx = iz * m.Size + ix;
                    if (n > 0 && idx < m.Data.Length) m.Data[idx] = GameMath.Clamp((int)Math.Round(sum / n), 0, 255);
                }
        }

        // ------------------------------------------------------------------ timing and /rwveg

        static void VegPassStart() => vegStart = Stopwatch.GetTimestamp();

        static void VegPassEnd()
        {
            if (vegStart == 0) return;
            int mode = active && UseClasses ? 1 : 0;
            Interlocked.Add(ref vegTicks[mode], Stopwatch.GetTimestamp() - vegStart);
            Interlocked.Increment(ref vegColumns[mode]);
            vegStart = 0;
        }

        public static string Stats()
        {
            double f = 1000.0 / Stopwatch.Frequency;
            long cc = Interlocked.Read(ref classColumns);
            string Pass(int m) => vegColumns[m] == 0 ? "none" : string.Format(System.Globalization.CultureInfo.InvariantCulture, "{0} columns, {1:0.00} ms each", vegColumns[m], vegTicks[m] * f / vegColumns[m]);
            string top = string.Join(", ", placedBySpecies.Concat(placedUnder.Select(kv => new KeyValuePair<string, int>(kv.Key + " (understory)", kv.Value))).OrderByDescending(kv => kv.Value).Take(14).Select(kv => kv.Key + " " + kv.Value));
            return string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "vegetation: {0} | pass by class {1} | pass by climate {2} | class trees in {3} columns, {4:0.00} ms each, {5:0.0} trees each, {6} understory trees | region maps {7}, {8:0.0} ms each | placed: {9}{10}",
                !active ? "class placement off (no data)" : UseClasses ? "by class" : "by climate (classes switched off)",
                Pass(1), Pass(0), cc, cc == 0 ? 0 : treeTicks * f / cc, cc == 0 ? 0 : (double)treesPlaced / cc,
                shrubTrees, regions, regions == 0 ? 0 : regionTicks * f / regions, top.Length == 0 ? "-" : top,
                errors == 0 ? "" : $" | {errors} chunks failed (see the log)") + " | " + DeadWood.Stats() + " | " + SurfaceResources.Stats();
        }

        /// <summary>The class at a place and what the placer does with it, for /rwveg here.</summary>
        public static string Describe(int x, int z)
        {
            if (map == null || classes == null) return "no vegetation data";
            int id = map.ClassAt(x + 0.5, z + 0.5);
            var c = classes[id];
            if (c == null) return $"class {id} {map.NameOf(id)}: no data, climate pick";
            var main = MainClass(x >> 5, z >> 5);
            return string.Format(System.Globalization.CultureInfo.InvariantCulture,
                "class {0} {1} ({2}): {3:0.0} trees per chunk here (gap factor {4:0.00}), trees {5} | understory {6} | chunk's main class {7} | fire class {8}",
                c.Id, c.Key, c.Age, c.StemsPerChunk * VegetationClasses.GapFactor(seed, x, z, c), VegetationClasses.GapFactor(seed, x, z, c),
                c.Trees.Length == 0 ? "-" : string.Join(", ", c.Trees.Select(t => { TreeRoster.Resolve(t, TreeRoster.Mature, out var u); return u == t ? t : $"{t}→{u ?? "none"}"; })),
                c.Mix.Count == 0 ? "-" : string.Join(", ", c.Mix.Select(kv => $"{kv.Key} ×{kv.Value:0.##}")), main?.Key ?? "none",
                Fire == null ? "none (no fire data)" : Fire.NameOf(Fire.ClassAt(x + 0.5, z + 0.5)));
        }

        public static void RegisterCommands(ICoreServerAPI api)
        {
            var p = api.ChatCommands.Parsers;
            api.ChatCommands.Create("rwveg")
                .WithDescription("Real World vegetation placement: stats, the class here, switch classes on or off for new chunks")
                .RequiresPrivilege(Privilege.controlserver)
                .BeginSubCommand("stats")
                    .WithDescription("Vegetation pass timings and what has been placed")
                    .HandleWith(_ => { var s = Stats(); api.Logger.Notification(s); return TextCommandResult.Success(s); })
                .EndSubCommand()
                .BeginSubCommand("here")
                    .WithDescription("The vegetation class where you stand and what grows in it")
                    .RequiresPlayer()
                    .HandleWith(args =>
                    {
                        var pos = args.Caller.Player.Entity.Pos;
                        var s = Describe((int)Math.Floor(pos.X), (int)Math.Floor(pos.Z));
                        api.Logger.Notification(s);
                        return TextCommandResult.Success(s);
                    })
                .EndSubCommand()
                .BeginSubCommand("deadwood")
                    .WithDescription("Go to the nearest snag, log or stump placed in this session (within 2 km): you stand on open ground 4 to 9 blocks south of it, so look north (rig: look 0)")
                    .RequiresPlayer()
                    .WithArgs(p.OptionalWord("kind"))
                    .HandleWith(args =>
                    {
                        string kind = args[0] as string; if (kind == "any") kind = null;
                        var pe = args.Caller.Player.Entity;
                        var n = DeadWood.Nearest(kind, pe.Pos.X, pe.Pos.Z, 2000);
                        if (n == null) return TextCommandResult.Error($"no {kind ?? "dead wood"} placed within 2 km in this session");
                        var v = n.Value;
                        // stand on real ground (not in a crown or a hillside) 4 to 9 blocks south, with room for the head
                        var ba = api.World.BlockAccessor;
                        var bp = new BlockPos(0);
                        int sx = v.x, sz = v.z + 7, sy = v.y;
                        foreach (int d in new[] { 7, 6, 8, 5, 9, 4 })
                        {
                            int ground = int.MinValue;
                            for (int y = v.y + 10; y > v.y - 12; y--)
                            {
                                var b = ba.GetBlock(bp.Set(v.x, y, v.z + d));
                                if (b.Replaceable < 6000 && b.BlockMaterial != EnumBlockMaterial.Leaves) { ground = y; break; }
                            }
                            if (ground == int.MinValue) continue;
                            if (ba.GetBlock(bp.Set(v.x, ground + 1, v.z + d)).Replaceable < 6000 || ba.GetBlock(bp.Set(v.x, ground + 2, v.z + d)).Replaceable < 6000) continue;
                            sz = v.z + d; sy = ground; break;
                        }
                        pe.TeleportToDouble(sx + 0.5, sy + 1, sz + 0.5);
                        string s = $"{v.kind} at {v.x},{v.y},{v.z}; you stand at {sx},{sy + 1},{sz}, {sz - v.z} blocks south of it";
                        api.Logger.Notification("[rwveg] " + s);
                        return TextCommandResult.Success(s);
                    })
                .EndSubCommand()
                .BeginSubCommand("pioneers")
                    .WithDescription("on or off: the pioneer species of young burns (config/fire-pioneers.json), in chunks generated from now on")
                    .WithArgs(p.Word("onoff"))
                    .HandleWith(args =>
                    {
                        UsePioneers = (string)args[0] != "off";
                        return TextCommandResult.Success("Young burns, new chunks: " + (UsePioneers ? "with pioneers" : "the class's own species"));
                    })
                .EndSubCommand()
                .BeginSubCommand("classes")
                    .WithDescription("on or off: place by class, or by climate as before, in chunks generated from now on")
                    .WithArgs(p.Word("onoff"))
                    .HandleWith(args =>
                    {
                        UseClasses = (string)args[0] != "off";
                        return TextCommandResult.Success("Vegetation for new chunks: " + (UseClasses ? "by class" : "by climate"));
                    })
                .EndSubCommand();
        }
    }
}
