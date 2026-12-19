using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.API.Util;
using Vintagestory.GameContent;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// What a player picks up off the ground (docs/GAMEPLAY.md, "Surface resources"; decided 2026-12-05: vanilla parity), in
    /// Real World worlds only. Three parts:
    /// <list type="bullet">
    /// <item><b>The patch list</b> (<see cref="Prepare"/>, called by <see cref="UnderstoryPass"/>, whose config is every Real
    /// World chunk's patch list): loose stones, flint, sticks, shells and driftwood go last, after our understory, so ferns
    /// and berry bushes no longer overwrite them (a loose stone or stick is replaceable 6500, our plants 3000-6000). Vanilla's
    /// stone and boulder height limits are read as heights above sea level in a 256-block vanilla world (vanilla's mountain
    /// stones start about 105 blocks above the sea), not as a share of our 1,500-block height (y 1114, which no ground
    /// reaches). The wild crops' forest limit is read in our squeezed forest scale (the forest map is 170-255 where vanilla's
    /// is 0-255). Our own surface patches (assets/realworld/worldgen/rw-surfacepatches/) add the Oregon touches.</item>
    /// <item><b>The open-ground patches</b> (vanilla's <c>GenVegetationAndPatches.genPatches</c>, replaced in Real World worlds by
    /// a port of it): vanilla hands <see cref="BlockPatch.Generate"/> its placement check with the meaning turned round
    /// ("may place here" where Generate wants "intersects"), so in every chunk a modifier flags with
    /// <c>PreventPlacementBroadlyAt</c> (our roads and ruins flag every chunk they touch) a patch only placed blocks where
    /// placement was forbidden. The port checks every block the right way round, always, and keeps patches off ruin walls;
    /// inside a ruin only grass and loose stones grow, on its grassed floor, clear of its loot (<see cref="RuinAt"/>). The road and ruin passes still answer <c>PreventPlacementBroadlyAt</c>: vanilla
    /// keeps shrubs and trees off roads only in such chunks. Water plants, shells and driftwood (vanilla's <c>NearWater</c>
    /// and <c>NearSeaWater</c> patches, whose random spot must itself be water) get their spot on a shore of the chunk's
    /// water, with a chance that grows with the length of shore (<see cref="ShoreBoost"/>): our streams are narrow and
    /// vanilla's ponds are gone. In wet vegetation classes reeds also grow away from open water (<see cref="WetGroundChance"/>).</item>
    /// <item><b>Clay</b>: vanilla's forest floor replaces any soil-type top block under a new tree, clay deposits included.
    /// In a world that is forest nearly everywhere that hides nearly all clay one block down, so the forest floor leaves
    /// soil deposits (raw clay, peat) alone.</item>
    /// </list>
    /// </summary>
    public static class SurfaceResources
    {
        public const string PatchPath = "worldgen/rw-surfacepatches/";
        /// <summary>A vanilla world's height and sea level, for vanilla's relative patch heights.</summary>
        const int VanillaHeight = 256, VanillaSea = 110;
        /// <summary>Our forest map is vanilla's noise squeezed into 170..255 (RealWorldSystem.OnMapRegion).</summary>
        const float ForestFloor = 170f / 255f, ForestSpan = 85f / 255f;
        /// <summary>
        /// A water patch's spot is on the chunk's shore with chance <c>ShoreBoost × shore columns / 1024</c> (at most 1),
        /// else vanilla's random spot. A vanilla lake filling a third of a chunk has about 60 shore columns and is hit 0.3 of
        /// the time; a creek across a chunk has about 60 too, and is hit as often here instead of 0.06.
        /// </summary>
        public const double ShoreBoost = 5;
        /// <summary>In a wet class's chunk (marsh, wet meadow, swamp, bottomland, riparian), the chance a reed patch try off
        /// the shore grows on the open ground anyway.</summary>
        public const double WetGroundChance = 0.25;
        /// <summary>
        /// Vanilla's two everywhere stone patches, times this. Our understory is several times denser than vanilla's (1,300 to
        /// 1,700 ferns per 128-block box) and the forest floor's plants, placed with each tree after the stones, take the
        /// place of stones they land on (a loose stone is replaceable 6500, the plants 3000). Measured in game
        /// (docs/GAMEPLAY.md): about 5.8 stones per lowland chunk without this, against vanilla's 9 to 10 if nothing is lost.
        /// </summary>
        public const float LowlandStoneBoost = 1.6f;
        /// <summary>How far (blocks) either side of a ruin's outline its walls count (patches stay off them). Inside, only
        /// grass and loose stones grow, on grassed ground, and not next to a block entity (the ruins' loot containers).</summary>
        public const double RuinMargin = 1.0;
        /// <summary>The share of loose stone patch tries kept on a dry lake bed (boulders and flint none): a playa is bare, with only
        /// a scattering of stones (the Racetrack's sliding stones). Vanilla's patches lay them thick on every playa (2026-12-12).</summary>
        public const double PlayaStoneShare = 0.03;
        /// <summary>Vanilla's tule patches, times this: the shore spots made them thick along every river and in bottomland.</summary>
        public const float TuleShare = 0.4f;
        /// <summary>
        /// Blue clay: vanilla's lies at or below sea level (deposits/soil/clay.json, 0.004 discs per chunk), on beaches, lake beds
        /// and low river banks, which our real terrain barely has. A chunk with a fresh water shore gets a small disc on its bank
        /// with this chance (about one river or lake chunk in ten, so about vanilla's rate over all land).
        /// </summary>
        public const double BlueClayChance = 0.04;
        /// <summary>
        /// Vanilla's wild hive patch (blockpatches/other.json: 0.35 a chunk, forest 0.25 or more), times this, for about
        /// vanilla's hives per tree. The patch is per chunk, not per tree, and finds far more hanging places in our crowns:
        /// the progression checklist (seeds 1001 to 1004 against 2001 to 2004) had 111 hives on 23,391 log columns here
        /// against 3 on 4,371 in vanilla (6.9 times as many per tree column; 3.7 times per log block).
        /// </summary>
        public const float HiveShare = 0.2f;
        /// <summary>
        /// A vanilla resin tree's trunk in <see cref="ResinChance"/>'s units (trunk steps of TreeGen.growBranch): Scots pine
        /// about 16, fir about 9 (treegen/scotspine.json, fir.json: widthloss 0.044, size 0.2 to 1 plus the suitability bonus,
        /// fir 0.8 of that). A step is about half a block: the checklist's vanilla worlds have 5.75 pine log blocks a column
        /// (0.058 resin logs a tree at otherLogChance 0.01), and our trees 15 log blocks a column where the estimate says 33.
        /// </summary>
        public const float VanillaTrunkLogs = 12.5f;

        static readonly HashSet<string> WetClasses = new HashSet<string>(StringComparer.Ordinal)
        {
            "wet_meadow", "tidal_marsh", "wooded_swamp", "westside_bottomland", "westside_montane_riparian",
            "eastside_riparian", "eastside_riparian_wa", "westside_young_wet_alder", "ca_valley_riparian", "ca_desert_riparian_bosque",
            "ca_fan_palm_oasis",
        };

        /// <summary>First block codes of the patches that go last (pick-up items).</summary>
        static readonly string[] SurfaceItems = { "loosestones-", "looseboulders-", "looseflints-", "loosestick", "seashell-", "flotsam-" };

        static Harmony harmony;
        static volatile bool active;
        static ICoreServerAPI sapi;
        static BuildingLines buildings;
        static Block waterBlock;
        static int errorLogged;
        public static long Errors, ShoreSpots, WetSpots, ClayKept, BlueClayDiscs, VineTrees;
        /// <summary>Patches placed on the ground after the trees and the forest floor (our "afterTrees" patches: sticks).</summary>
        static HashSet<BlockPatch> afterTrees = new HashSet<BlockPatch>();
        /// <summary>Patches that may grow inside a ruin's walls (vanilla's grass, loose stones).</summary>
        static HashSet<BlockPatch> inRuins = new HashSet<BlockPatch>();
        /// <summary>Pick-up patches (shells, driftwood, stones, flint, sticks): the only ones on open sand and bare rock.</summary>
        static HashSet<BlockPatch> pickups = new HashSet<BlockPatch>();
        /// <summary>Vanilla's shared patch objects already adjusted once (Prepare runs again on every /wgen regen: no compounding).</summary>
        static readonly System.Runtime.CompilerServices.ConditionalWeakTable<BlockPatch, object> adjusted = new System.Runtime.CompilerServices.ConditionalWeakTable<BlockPatch, object>();
        /// <summary>The coast's sand and rock (<see cref="SurfacePass"/>), or null where the world has none.</summary>
        public static volatile SurfacePass Surface;
        static int blueNone, blueSparse;

        static AccessTools.FieldRef<GenVegetationAndPatches, ushort[]> fHeightmap;
        static AccessTools.FieldRef<GenVegetationAndPatches, IWorldGenBlockAccessor> fBlockAccessor;
        static AccessTools.FieldRef<GenVegetationAndPatches, int> fWorldheight, fRegionSize,
            fForestUL, fForestUR, fForestBL, fForestBR, fShrubUL, fShrubUR, fShrubBL, fShrubBR, fClimUL, fClimUR, fClimBL, fClimBR;
        static AccessTools.FieldRef<GenVegetationAndPatches, float> fForestMod, fShrubMod;
        static AccessTools.FieldRef<GenVegetationAndPatches, IBlockPatchModifier[]> fPatchMod;
        static AccessTools.FieldRef<ForestFloorSystem, IBlockAccessor> fFloorApi;

        // ------------------------------------------------------------------ the patch list

        /// <summary>
        /// Takes the pick-up patches out of <paramref name="vanillaKept"/> (they go last, after the understory) and returns them
        /// followed by our own surface patches; adjusts the stone heights and the crops' forest limit. Call once per world.
        /// </summary>
        public static BlockPatch[] Prepare(ICoreServerAPI api, ref BlockPatch[] vanillaKept, RockStrataConfig rockStrata, int seaLevel, Action<string> log)
        {
            int mapY = api.WorldManager.MapSizeY;
            // a vanilla relative height (of a 256-block world) as the same height above sea level here
            float Rescale(float rel) => rel <= 0 || rel >= 1 ? rel : rel * (VanillaHeight - VanillaSea) / Math.Max(1f, mapY - seaLevel);
            var surface = new List<BlockPatch>();
            var rest = new List<BlockPatch>();
            int crops = 0;
            // new sets, swapped in at the end: worldgen threads may still be reading the old ones
            var afterTrees = new HashSet<BlockPatch>();
            var inRuins = new HashSet<BlockPatch>();
            var pickups = new HashSet<BlockPatch>();
            foreach (var p in vanillaKept)
            {
                string first = p.blockCodes?.Length > 0 ? p.blockCodes[0].Path : "";
                // vanilla's patch objects are shared and outlive a /wgen regen: change each one only once
                bool fresh = !adjusted.TryGetValue(p, out _);
                if (fresh) adjusted.Add(p, null);
                if (first.StartsWith("tallgrass-", StringComparison.Ordinal) || first.StartsWith("loosestones-", StringComparison.Ordinal)) inRuins.Add(p);
                if (fresh && first.StartsWith("tallplant-tule", StringComparison.Ordinal)) p.Chance *= TuleShare;
                if (fresh && first.StartsWith("wildbeehive-", StringComparison.Ordinal)) p.Chance *= HiveShare;
                bool item = p.Placement != EnumBlockPatchPlacement.Underground && SurfaceItems.Any(s => first.StartsWith(s, StringComparison.Ordinal));
                if (item)
                {
                    if (fresh && first.StartsWith("loose", StringComparison.Ordinal) && !first.StartsWith("loosestick", StringComparison.Ordinal))
                    {
                        p.MinY = Rescale(p.MinY);
                        p.MaxY = Rescale(p.MaxY);
                        if (first.StartsWith("loosestones-", StringComparison.Ordinal) && p.MinY <= 0) p.Chance *= LowlandStoneBoost;
                    }
                    surface.Add(p);
                    pickups.Add(p);
                    continue;
                }
                if (first.StartsWith("crop-", StringComparison.Ordinal) && p.MaxForest < 1)
                {
                    if (fresh) p.MaxForest = ForestFloor + p.MaxForest * ForestSpan;
                    crops++;
                }
                rest.Add(p);
            }
            vanillaKept = rest.ToArray();
            int own = 0;
            var rnd = new LCGRandom(api.WorldManager.Seed + 4712);
            foreach (var asset in api.Assets.GetMany(PatchPath).OrderBy(a => a.Location.ToString(), StringComparer.Ordinal))
            {
                var patches = asset.ToObject<BlockPatch[]>();
                var raw = JArray.Parse(asset.ToText());
                for (int i = 0; i < patches.Length; i++)
                {
                    var p = patches[i];
                    if ((bool?)raw[i]["vanillaHeights"] == true) { p.MinY = Rescale(p.MinY); p.MaxY = Rescale(p.MaxY); }
                    if ((bool?)raw[i]["afterTrees"] == true) { p.PostPass = true; afterTrees.Add(p); }
                    p.Init(api, rockStrata, rnd, 10000 + own);
                    if (p.Blocks.Length == 0 && p.BlocksByRockType == null)
                    {
                        log?.Invoke($"Real World: surface patch {i} of {asset.Location} has no blocks that exist; left out.");
                        continue;
                    }
                    surface.Add(p);
                    string ownFirst = p.blockCodes?.Length > 0 ? p.blockCodes[0].Path : "";
                    if (SurfaceItems.Any(s => ownFirst.StartsWith(s, StringComparison.Ordinal))) pickups.Add(p);
                    own++;
                }
            }
            SurfaceResources.afterTrees = afterTrees;
            SurfaceResources.inRuins = inRuins;
            SurfaceResources.pickups = pickups;
            log?.Invoke($"Real World: surface resources: {surface.Count - own} of vanilla's pick-up patches placed last, {own} of our own, {crops} wild crops' forest limits rescaled.");
            return surface.ToArray();
        }

        // ------------------------------------------------------------------ set up

        /// <summary>Hooks vanilla's open-ground patches and forest floor for this world (call when the world generator starts).</summary>
        public static void Enable(ICoreServerAPI api, BuildingLines ruins)
        {
            sapi = api;
            buildings = ruins;
            Errors = ShoreSpots = WetSpots = ClayKept = 0;
            errorLogged = 0;
            waterBlock = api.World.GetBlock(new AssetLocation("game:water-still-7"));
            blueNone = api.World.GetBlock(new AssetLocation("game:rawclay-blue-none"))?.Id ?? 0;
            blueSparse = api.World.GetBlock(new AssetLocation("game:rawclay-blue-verysparse"))?.Id ?? blueNone;
            BlueClayDiscs = VineTrees = 0;
            GiveVines(api);
            StablePatchMaps(api);
            try
            {
                var g = typeof(GenVegetationAndPatches);
                fHeightmap = AccessTools.FieldRefAccess<GenVegetationAndPatches, ushort[]>("heightmap");
                fBlockAccessor = AccessTools.FieldRefAccess<GenVegetationAndPatches, IWorldGenBlockAccessor>("blockAccessor");
                fWorldheight = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("worldheight");
                fRegionSize = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("regionSize");
                fForestUL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestUpLeft");
                fForestUR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestUpRight");
                fForestBL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestBotLeft");
                fForestBR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("forestBotRight");
                fShrubUL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("shrubUpLeft");
                fShrubUR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("shrubUpRight");
                fShrubBL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("shrubBotLeft");
                fShrubBR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("shrubBotRight");
                fClimUL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateUpLeft");
                fClimUR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateUpRight");
                fClimBL = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateBotLeft");
                fClimBR = AccessTools.FieldRefAccess<GenVegetationAndPatches, int>("climateBotRight");
                fForestMod = AccessTools.FieldRefAccess<GenVegetationAndPatches, float>("forestMod");
                fShrubMod = AccessTools.FieldRefAccess<GenVegetationAndPatches, float>("shrubMod");
                fPatchMod = AccessTools.FieldRefAccess<GenVegetationAndPatches, IBlockPatchModifier[]>("patchMod");
                // (/wgen regen runs this again: the patches are put on once per world, Disable takes them off)
                bool patched = harmony != null;
                harmony ??= new Harmony("realworld.surface");
                if (!patched)
                {
                harmony.Patch(AccessTools.Method(g, "genPatches") ?? throw new MissingMethodException(g.FullName, "genPatches"),
                    prefix: new HarmonyMethod(typeof(SurfaceResources), nameof(GenPatchesPrefix)));
                var floor = AccessTools.Method(typeof(ForestFloorSystem), "CheckAndReplaceForestFloor");
                if (floor != null)
                {
                    fFloorApi = AccessTools.FieldRefAccess<ForestFloorSystem, IBlockAccessor>("api");
                    harmony.Patch(floor, prefix: new HarmonyMethod(typeof(SurfaceResources), nameof(ForestFloorPrefix)));
                }
                else api.Logger.Warning("Real World: vanilla's forest floor could not be hooked; it will hide clay under trees.");
                }
            }
            catch (Exception e)
            {
                api.Logger.Error("Real World: surface resources could not hook vanilla's patch generator ({0}); patches near roads and ruins stay as vanilla makes them.", e.Message);
                Disable();
                return;
            }
            active = true;
            api.Logger.Notification("Real World: surface resources on (open-ground patches checked block by block, water plants on shores, clay kept clear of the forest floor).");
        }

        /// <summary>
        /// The seeds of vanilla's patch density maps, made repeatable. GenVegetationAndPatches.initWorldGen seeds each map from
        /// its map code's string.GetHashCode(), which .NET randomises for every process: the same world seed gave different
        /// density maps (reeds, water plants, flowers) on every start, and a chunk's patches, then its trees (their draws
        /// follow the patches and the forest floor), differed between two runs of one seed. The maps are rebuilt with the
        /// non-randomised hash. Real World worlds only; a vanilla world keeps vanilla's seeds.
        /// </summary>
        static void StablePatchMaps(ICoreServerAPI api)
        {
            try
            {
                var gens = api.ModLoader.GetModSystem<GenVegetationAndPatches>()?.blockPatchMapGens;
                if (gens == null) return;
                foreach (var code in gens.Keys.ToArray())
                    gens[code] = new MapLayerWobbled(api.World.Seed + 112897 + code.GetNonRandomizedHashCode(), 2, 0.9f, TerraGenConfig.forestMapScale, 4000f, -2500);
            }
            catch (Exception e) { api.Logger.Warning("Real World: the patch density maps could not be made repeatable ({0}).", e.Message); }
        }

        /// <summary>
        /// Vanilla's temperate trees (fir, pine, larch, birch, maple, oak) carry wild vines, grown with a chance from rain and
        /// warmth (WgenTreeSupplier: none under rain 0.5, a little in our 11 C coast climate, more where it is warm). A content
        /// mod's tree generators (Real World Asset Pack's) name no vine block, so none grew: give them vanilla's. Those are the
        /// generators in the domains of the tree roster's own trees (every domain but game that a roster entry names, so their
        /// sapling generators too); other mods' trees are left as they are.
        /// </summary>
        static void GiveVines(ICoreServerAPI api)
        {
            var vine = api.World.GetBlock(new AssetLocation("game:wildvine-section-north"));
            var end = api.World.GetBlock(new AssetLocation("game:wildvine-end-north"));
            if (vine == null) return;
            try
            {
                var fConfig = AccessTools.Field(typeof(TreeGen), "config");
                var domains = new HashSet<string>(RealWorld.ClimateRules.TreeRoster.All.Values
                    .SelectMany(s => s.Sizes.Values).Select(sc => sc.Generator?.Domain).Where(d => d != null && d != "game"), StringComparer.Ordinal);
                foreach (var kv in api.World.TreeGenerators)
                {
                    if (!domains.Contains(kv.Key.Domain) || kv.Value is not TreeGen tg) continue;
                    var blocks = (fConfig?.GetValue(tg) as TreeGenConfig)?.treeBlocks;
                    if (blocks == null || blocks.vinesBlock != null) continue;
                    blocks.vinesBlock = vine;
                    blocks.vinesEndBlock = end;
                    VineTrees++;
                }
            }
            catch (Exception e) { api.Logger.Warning("Real World: wild vines could not be given to our trees ({0}).", e.Message); }
        }

        static System.Reflection.FieldInfo fTreeConfig;
        static readonly System.Collections.Concurrent.ConcurrentDictionary<TreeGen, (float sizeMul, float sizeVar, (float width, float loss)[] trunks)> trunkShapes =
            new System.Collections.Concurrent.ConcurrentDictionary<TreeGen, (float, float, (float, float)[])>();

        /// <summary>
        /// The TreeGenParams.otherBlockChance that gives a tree of this generator and size vanilla's resin logs per tree:
        /// vanilla's chance is per trunk log, and our trunks are several times as long as vanilla's. The trunk is estimated
        /// as TreeGen grows it: each trunk loses its widthloss a step and is log while at least 0.3 wide
        /// (TreeGenBranch.getBlockId); compared with <see cref="VanillaTrunkLogs"/>, vanilla's in the same units. 1 for trees
        /// without resin logs or as small as vanilla's.
        /// </summary>
        public static float ResinChance(ITreeGenerator gen, float size)
        {
            if (gen is not TreeGen tg) return 1;
            var shape = trunkShapes.GetOrAdd(tg, t =>
            {
                try
                {
                    fTreeConfig ??= AccessTools.Field(typeof(TreeGen), "config");
                    var cfg = fTreeConfig?.GetValue(t) as TreeGenConfig;
                    if (cfg?.trunks == null || cfg.treeBlocks?.otherLogBlockCode == null) return (0, 0, null);
                    var trunks = cfg.trunks.Select(tr => (tr.widthMultiplier, tr.randomWidthLoss != null ? tr.randomWidthLoss.avg : tr.widthloss)).ToArray();
                    return (cfg.sizeMultiplier, cfg.sizeVar?.avg ?? 0, trunks);
                }
                catch (Exception) { return (0, 0, null); }
            });
            if (shape.trunks == null) return 1;
            float logs = 0, width = size * shape.sizeMul + shape.sizeVar;
            foreach (var (w, loss) in shape.trunks) if (loss > 0) logs += Math.Max(0, width * w - 0.3f) / loss;
            return logs <= VanillaTrunkLogs ? 1 : VanillaTrunkLogs / logs;
        }

        public static void Disable()
        {
            active = false;
            harmony?.UnpatchAll("realworld.surface");
            harmony = null;
            buildings = null;
            sapi = null;
            // keyed by this world's tree generators: in single player the statics outlive the world
            trunkShapes.Clear();
        }

        public static string Stats() =>
            $"surface: {(active ? "on" : "off")}, {VineTrees} tree generators given vines, {Interlocked.Read(ref BlueClayDiscs)} blue clay discs, {Interlocked.Read(ref ShoreSpots)} water patch spots moved to a shore, {Interlocked.Read(ref WetSpots)} reed spots on wet ground, {Interlocked.Read(ref ClayKept)} clay or peat blocks kept clear of the forest floor{(Errors > 0 ? $", {Errors} chunks failed (see the log)" : "")}";

        // ------------------------------------------------------------------ clay

        static bool ForestFloorPrefix(ForestFloorSystem __instance, BlockPos pos)
        {
            if (!active) return true;
            var ba = fFloorApi(__instance);
            if (ba?.GetBlock(pos) is BlockSoilDeposit) { Interlocked.Increment(ref ClayKept); return false; }
            return true;
        }

        // ------------------------------------------------------------------ open-ground patches

        static bool GenPatchesPrefix(GenVegetationAndPatches __instance, int chunkX, int chunkZ, bool postPass)
        {
            if (!active) return true;
            try { GenPatches(__instance, chunkX, chunkZ, postPass); }
            catch (Exception e)
            {
                // the chunk keeps the patches placed so far; logged once in full
                Interlocked.Increment(ref Errors);
                if (Interlocked.Exchange(ref errorLogged, 1) == 0)
                    sapi?.Logger.Error("Real World: open-ground patches failed in chunk {0},{1} (later failures are counted): {2}", chunkX, chunkZ, e);
            }
            return false;
        }

        /// <summary>
        /// The open-ground patch list for a chunk: vanilla's GetNonTreePatches (VSEssentials 1.22), except that Real World's
        /// understory (<see cref="UnderstoryPass"/>, which holds vanilla's patches less the plants it replaces, plus ours)
        /// answers only where no other provider does. Vanilla appends its own full list whenever a second provider answers,
        /// so in a story location (GenStoryStructures answers PreventDefault with the location's own list) our answer would
        /// have added vanilla's ferns, berry bushes, grass and pick-up items to the location's list. There the other
        /// providers' answers are used as vanilla combines them, and the location gets only its own list, as in vanilla.
        /// </summary>
        internal static BlockPatch[] NonTreePatches(GenVegetationAndPatches v, IBlockPatchModifier[] mods, int chunkX, int chunkZ)
        {
            BlockPatch[] list = null;
            var answered = EnumHandling.PassThrough;
            UnderstoryPass understory = null;
            foreach (var m in mods)
            {
                if (m is UnderstoryPass u) { understory = u; continue; }
                var handling = EnumHandling.PassThrough;
                var config = m.GetPatchProviderAt(chunkX, chunkZ, ref handling);
                if (handling == EnumHandling.PassThrough) continue;
                answered = handling;
                if (config == null) continue;
                list = list == null ? config.PatchesNonTree : ArrayExtensions.Append(list, v.bpc.PatchesNonTree);
                if (handling == EnumHandling.PreventSubsequent) break;
            }
            if (answered != EnumHandling.PassThrough) return list;
            if (understory != null)
            {
                var handling = EnumHandling.PassThrough;
                var config = understory.GetPatchProviderAt(chunkX, chunkZ, ref handling);
                if (handling != EnumHandling.PassThrough && config != null) return config.PatchesNonTree;
            }
            return v.bpc.PatchesNonTree;
        }

        /// <summary>
        /// Vanilla's genPatches (VSEssentials 1.22, decompiled), with the same random sequence, except: every patch block is
        /// checked against the modifiers (and ruins) the right way round; the patch list is <see cref="NonTreePatches"/>; water patches get a shore spot (<see cref="ShoreBoost"/>);
        /// reeds grow on wet ground in wet classes; where the rock lookup under a stone patch finds no rock in 4 blocks, the
        /// chunk's top rock there is used.
        /// </summary>
        static void GenPatches(GenVegetationAndPatches v, int chunkX, int chunkZ, bool postPass)
        {
            var ba = fBlockAccessor(v);
            ushort[] heightmap = fHeightmap(v);
            if (ba == null || heightmap == null) return;
            int mapSizeY = ba.MapSizeY, worldheight = fWorldheight(v), regionSize = fRegionSize(v);
            int seed = sapi.WorldManager.Seed;
            var rnd = new LCGRandom();
            var rnd2 = new LCGRandom();
            rnd.SetWorldSeed(seed - 87698);
            rnd.InitPositionSeed(chunkX, chunkZ);
            var mods = fPatchMod(v);
            BlockPatch[] patches = NonTreePatches(v, mods, chunkX, chunkZ);
            if (patches == null) return;
            var mapregion = sapi.WorldManager.GetMapRegion(chunkX * 32 / regionSize, chunkZ * 32 / regionSize);
            int fUL = fForestUL(v), fUR = fForestUR(v), fBL = fForestBL(v), fBR = fForestBR(v);
            int sUL = fShrubUL(v), sUR = fShrubUR(v), sBL = fShrubBL(v), sBR = fShrubBR(v);
            int cUL = fClimUL(v), cUR = fClimUR(v), cBL = fClimBL(v), cBR = fClimBR(v);
            float forestMod = fForestMod(v), shrubMod = fShrubMod(v);
            var bpc = v.bpc;
            var pos = new BlockPos(0);
            Shore shore = null;
            int wet = -1;
            var srnd = new LCGRandom(seed + 31337);
            srnd.InitPositionSeed(chunkX, chunkZ);
            ActionBoolReturn<int, int> blocked = (tx, tz) => !CanPlace(ba, mods, tx, tz, ModStdWorldGen.PatchesHashCode, false);
            ActionBoolReturn<int, int> blockedRuinOk = (tx, tz) => !CanPlace(ba, mods, tx, tz, ModStdWorldGen.PatchesHashCode, true);
            // plants: also none on open sand or bare rock, where a patch spreads from ground beside it (the beach's edge)
            var coastMap = Surface;
            ActionBoolReturn<int, int> blockedPlant = coastMap == null ? blocked : (tx, tz) => blocked(tx, tz) || BareCoast(coastMap, tx, tz);
            ActionBoolReturn<int, int> blockedPlantRuinOk = coastMap == null ? blockedRuinOk : (tx, tz) => blockedRuinOk(tx, tz) || BareCoast(coastMap, tx, tz);
            int[] topRock = null;
            if (!postPass && blueNone != 0 && srnd.NextDouble() < BlueClayChance)
            {
                shore ??= Shore.Scan(ba, heightmap, chunkX, chunkZ);
                if (shore.Fresh.Count > 0) BlueClay(ba, chunkX, chunkZ, shore.Fresh[srnd.NextInt(shore.Fresh.Count)], srnd);
            }

            for (int i = 0; i < patches.Length; i++)
            {
                BlockPatch p = patches[i];
                if (p.PostPass != postPass) continue;
                rnd.SetWorldSeed(seed - 87698 + i);
                rnd.InitPositionSeed(chunkX, chunkZ);
                float num = p.Chance * bpc.ChanceMultiplier.nextFloat(1f, rnd);
                bool ruinOk = inRuins.Contains(p);
                bool plant = !pickups.Contains(p);
                var spread = plant ? (ruinOk ? blockedPlantRuinOk : blockedPlant) : (ruinOk ? blockedRuinOk : blocked);
                if (afterTrees.Contains(p))
                {
                    OnGroundAfterTrees(v, ba, p, rnd, num, chunkX, chunkZ, mods, spread,
                        (fUL, fUR, fBL, fBR), (sUL, sUR, sBL, sBR), (cUL, cUR, cBL, cBR), forestMod, shrubMod, worldheight);
                    continue;
                }
                bool fresh = p.Placement == EnumBlockPatchPlacement.NearWater, salt = p.Placement == EnumBlockPatchPlacement.NearSeaWater;
                var coast = pickups.Contains(p) ? null : Surface;
                // loose stones, boulders and flint: nearly none on a dry lake bed, and no patch spreads onto one
                bool rocky = p.blockCodes?.Length > 0 && (p.blockCodes[0].Path.StartsWith("loosestones-", StringComparison.Ordinal)
                    || p.blockCodes[0].Path.StartsWith("looseboulders-", StringComparison.Ordinal) || p.blockCodes[0].Path.StartsWith("looseflints-", StringComparison.Ordinal));
                if (rocky)
                {
                    var inner = spread;
                    spread = (tx, tz) => inner(tx, tz) || VegetationPlacement.OnPlaya(tx, tz);
                }
                bool reed = fresh && p.Blocks?.Length > 0 && p.Blocks[0].Code.Path.StartsWith("tallplant-", StringComparison.Ordinal);
                while (num-- > rnd.NextFloat())
                {
                    int lx = rnd.NextInt(32), lz = rnd.NextInt(32);
                    bool wetGround = false;
                    if (fresh || salt)
                    {
                        shore ??= Shore.Scan(ba, heightmap, chunkX, chunkZ);
                        var list = salt ? shore.Salt : shore.Fresh;
                        if (list.Count > 0 && srnd.NextDouble() < Math.Min(1, ShoreBoost * list.Count / 1024.0))
                        {
                            int c = list[srnd.NextInt(list.Count)];
                            lx = c & 31; lz = c >> 5;
                            Interlocked.Increment(ref ShoreSpots);
                        }
                        else if (reed)
                        {
                            if (wet < 0) wet = WetChunk(chunkX, chunkZ) ? 1 : 0;
                            wetGround = wet == 1 && srnd.NextDouble() < WetGroundChance;
                        }
                    }
                    int x = lx + chunkX * 32, z = lz + chunkZ * 32;
                    int y = heightmap[lz * 32 + lx];
                    if (y <= 0 || y >= worldheight - 15) continue;
                    // open sand and bare rock grow nothing; shells, driftwood and stones still lie on them
                    if (coast != null && (SurfacePass.IsSand(coast.At(x, z)) || SurfacePass.IsRock(coast.At(x, z)))) continue;
                    if (rocky && VegetationPlacement.OnPlaya(x, z)
                        && !(p.blockCodes[0].Path.StartsWith("loosestones-", StringComparison.Ordinal) && srnd.NextDouble() < PlayaStoneShare)) continue;
                    pos.Set(x, y, z);
                    Block block = ba.GetBlock(pos, BlockLayersAccess.Fluid);
                    if (wetGround)
                    {
                        // on dry ground: the patch's own water test is passed with a water block; not on open water itself
                        if (block.IsLiquid() || waterBlock == null) continue;
                        block = waterBlock;
                        Interlocked.Increment(ref WetSpots);
                    }
                    float forest = GameMath.Clamp(GameMath.BiLerp(fUL, fUR, fBL, fBR, lx / 32f, lz / 32f) / 255f + forestMod, 0f, 1f);
                    float shrub = GameMath.Clamp(GameMath.BiLerp(sUL, sUR, sBL, sBR, lx / 32f, lz / 32f) / 255f + shrubMod, 0f, 1f);
                    int climate = GameMath.BiLerpRgbColor(lx / 32f, lz / 32f, cUL, cUR, cBL, cBR);
                    if (!bpc.IsPatchSuitableAt(p, block, mapSizeY, climate, y, forest, shrub)
                        || !CanPlace(ba, mods, x, z, p.CategoryHashCode, ruinOk)
                        || (p.MapCode != null && rnd.NextInt(255) > v.GetPatchDensity(p.MapCode, x, z, mapregion)))
                        continue;
                    int rockId = 0;
                    bool ok = true;
                    if (p.BlocksByRockType != null)
                    {
                        ok = false;
                        for (int j = 1; j < 5 && y - j > 0; j++)
                        {
                            string key = ba.GetBlockBelow(pos, j, BlockLayersAccess.SolidBlocks).LastCodePart();
                            if (v.RockBlockIdsByType.TryGetValue(key, out rockId)) { ok = true; break; }
                        }
                        if (!ok)
                        {
                            // deep soil: the rock under it (the top rock of the column), so the stone still matches the ground
                            topRock ??= ba.GetMapChunk(chunkX, chunkZ)?.TopRockIdMap;
                            int r = topRock != null ? topRock[lz * 32 + lx] : 0;
                            if (r != 0 && p.BlocksByRockType.ContainsKey(r)) { rockId = r; ok = true; }
                        }
                    }
                    if (!ok) continue;
                    rnd2.SetWorldSeed(seed - 87698 + i);
                    rnd2.InitPositionSeed(x, z);
                    if (p.Placement == EnumBlockPatchPlacement.Underground && UndergroundHeights.Active) UndergroundHeights.GeneratePatch(p, ba, rnd, x, z, rockId, spread);
                    else p.Generate(ba, rnd, x, y, z, rockId, spread);
                }
            }
        }

        static bool BareCoast(SurfacePass coast, int x, int z)
        {
            byte c = coast.At(x, z);
            return SurfacePass.IsSand(c) || SurfacePass.IsRock(c);
        }

        static bool CanPlace(IBlockAccessor ba, IBlockPatchModifier[] mods, int x, int z, int category, bool ruinOk)
        {
            if (mods != null)
                foreach (var m in mods)
                    if (m.PreventPlacementAt(x, z, category)) return false;
            int r = RuinAt(x, z, out Bldg building);
            if (r == 0) return true;
            return r == 1 && ruinOk && GrassedFloor(ba, x, z) && !NearLoot(building, x, z);
        }

        /// <summary>
        /// Within a block of one of the ruin's loot spots. The ruins' loot (RealWorldSystem.RuinLoot, placed after the
        /// vegetation pass) picks its spots from the footprint alone, so they are known before the loot is there.
        /// </summary>
        static bool NearLoot(Bldg building, int x, int z)
        {
            if (building.IsNone) return false;
            var loot = sapi?.ModLoader.GetModSystem<RealWorldSystem>()?.RuinLoot;
            if (loot == null) return false;
            List<(int x, int z)> spots;
            try { spots = loot.Spots(building); } catch (Exception) { return false; }
            if (spots == null) return false;
            foreach (var (sx, sz) in spots)
                if (Math.Abs(sx - x) <= 1 && Math.Abs(sz - z) <= 1) return true;
            return false;
        }

        static readonly ThreadLocal<BlockPos> tmpRuinPos = new ThreadLocal<BlockPos>(() => new BlockPos(0));

        /// <summary>Inside a ruin: the column's top is grassed ground (not the floor slab, rubble or a wall), and no block
        /// entity (a loot container) stands within a block of it.</summary>
        static bool GrassedFloor(IBlockAccessor ba, int x, int z)
        {
            var pos = tmpRuinPos.Value;
            int y = ba.GetRainMapHeightAt(x, z);
            pos.Set(x, y, z);
            var top = ba.GetBlock(pos);
            if (!(top is IBlockSoil || top is IBlockForestFloor)) return false;
            for (int dx = -1; dx <= 1; dx++)
                for (int dz = -1; dz <= 1; dz++)
                    for (int dy = 0; dy <= 2; dy++)
                    {
                        pos.Set(x + dx, y + dy, z + dz);
                        if (ba.GetBlock(pos).EntityClass != null) return false;
                    }
            return true;
        }

        static bool WetChunk(int chunkX, int chunkZ)
        {
            if (VegetationPlacement.Classes == null || !VegetationPlacement.UseClasses) return false;
            try { var c = VegetationPlacement.MainClass(chunkX, chunkZ); return c != null && WetClasses.Contains(c.Key); }
            catch (NullReferenceException) { return false; }
        }

        // ------------------------------------------------------------------ ruins

        /// <summary>Each thread's last chunk of ruin candidates, kept with the footprints it came from: a world change (single
        /// player keeps the statics and the worldgen threads) brings new footprints, and the old world's list must not answer.</summary>
        sealed class RuinCache { public BuildingLines Of; public long Key = long.MinValue; public readonly List<Bldg> List = new List<Bldg>(); }
        static readonly ThreadLocal<RuinCache> ruinCache = new ThreadLocal<RuinCache>(() => new RuinCache());

        /// <summary>0 outside every ruin; 1 inside a ruin's walls; 2 on its walls (within <see cref="RuinMargin"/> of the
        /// outline, either side).</summary>
        public static int RuinAt(int x, int z, out Bldg building)
        {
            building = Bldg.None;
            var b = buildings;
            if (b == null) return 0;
            int cx = x >> 5, cz = z >> 5;
            long key = ((long)cx << 32) ^ (uint)cz;
            var c = ruinCache.Value;
            if (c.Key != key || !ReferenceEquals(c.Of, b))
            {
                b.Candidates(cx * 32 - 2, cz * 32 - 2, cx * 32 + 33, cz * 32 + 33, c.List);
                c.Key = key;
                c.Of = b;
            }
            if (c.List.Count == 0) return 0;
            double px = x + 0.5, pz = z + 0.5;
            int found = 0;
            foreach (var i in c.List)
            {
                if (!b.InBox(i, px, pz, RuinMargin)) continue;
                if (b.EdgeDistance(i, px, pz, out _, out _) < RuinMargin) { building = i; return 2; }
                if (b.Inside(i, px, pz)) { found = 1; building = i; }
            }
            return found;
        }

        // ------------------------------------------------------------------ after the trees

        /// <summary>
        /// An "afterTrees" patch (sticks), in the post pass: like vanilla's, but each block goes on the ground (the terrain
        /// height) rather than on the top of whatever stands there, so under the trees too, and after the forest floor's
        /// plants, which would otherwise take its place. The spot's climate and forest are checked as vanilla does.
        /// </summary>
        static void OnGroundAfterTrees(GenVegetationAndPatches v, IBlockAccessor ba, BlockPatch p, LCGRandom rnd, float num, int chunkX, int chunkZ,
            IBlockPatchModifier[] mods, ActionBoolReturn<int, int> blocked, (int, int, int, int) f, (int, int, int, int) sh, (int, int, int, int) cl,
            float forestMod, float shrubMod, int worldheight)
        {
            var mapChunk = ba.GetMapChunk(chunkX, chunkZ);
            ushort[] terrain = mapChunk?.WorldGenTerrainHeightMap;
            if (terrain == null || p.Blocks == null || p.Blocks.Length == 0) return;
            int mapSizeY = ba.MapSizeY;
            var pos = new BlockPos(0);
            var at = new BlockPos(0);
            while (num-- > rnd.NextFloat())
            {
                int lx = rnd.NextInt(32), lz = rnd.NextInt(32);
                int x = chunkX * 32 + lx, z = chunkZ * 32 + lz;
                int y = terrain[lz * 32 + lx];
                if (y <= 0 || y >= worldheight - 15) continue;
                pos.Set(x, y, z);
                float forest = GameMath.Clamp(GameMath.BiLerp(f.Item1, f.Item2, f.Item3, f.Item4, lx / 32f, lz / 32f) / 255f + forestMod, 0f, 1f);
                float shrub = GameMath.Clamp(GameMath.BiLerp(sh.Item1, sh.Item2, sh.Item3, sh.Item4, lx / 32f, lz / 32f) / 255f + shrubMod, 0f, 1f);
                int climate = GameMath.BiLerpRgbColor(lx / 32f, lz / 32f, cl.Item1, cl.Item2, cl.Item3, cl.Item4);
                if (!v.bpc.IsPatchSuitableAt(p, ba.GetBlock(pos, BlockLayersAccess.Fluid), mapSizeY, climate, y, forest, shrub)) continue;
                // vanilla's quantity loop (BlockPatch.Generate)
                float q = p.Quantity.nextFloat(1f, rnd) + 1f;
                while (q-- > 0f && (!(q < 1f) || !(rnd.NextFloat() > q)))
                {
                    at.X = x + (int)p.OffsetX.nextFloat(1f, rnd);
                    at.Z = z + (int)p.OffsetZ.nextFloat(1f, rnd);
                    if (!ba.IsValidPos(at) || blocked(at.X, at.Z)) continue;
                    var block = p.Blocks[GameMath.Mod((int)p.BlockCodeIndex.nextFloat(1f, rnd), p.Blocks.Length)];
                    at.Y = ba.GetTerrainMapheightAt(at) + 1;
                    if (Math.Abs(at.Y - 1 - y) > p.MaxHeightDifferential || at.Y >= mapSizeY - 1) continue;
                    block.TryPlaceBlockForWorldGen(ba, at, BlockFacing.UP, rnd, p.Attributes);
                }
            }
        }

        // ------------------------------------------------------------------ blue clay

        /// <summary>A small disc of blue clay on a river or lake bank around a shore column (index lz * 32 + lx), in this
        /// chunk: the soil top blocks within 2 blocks of the water's height, 2 to 3 deep (vanilla's clay keeps the grass cover
        /// state: none stays none, any grass becomes very sparse).</summary>
        static void BlueClay(IBlockAccessor ba, int chunkX, int chunkZ, int shoreIndex, LCGRandom rnd)
        {
            var mapChunk = ba.GetMapChunk(chunkX, chunkZ);
            ushort[] terrain = mapChunk?.WorldGenTerrainHeightMap;
            if (terrain == null) return;
            int cx = shoreIndex & 31, cz = shoreIndex >> 5;
            int y0 = terrain[shoreIndex];
            double radius = 3 + rnd.NextDouble() * 5;
            int depth = 2 + rnd.NextInt(2);
            var pos = new BlockPos(0);
            bool any = false;
            for (int lz = Math.Max(0, cz - 8); lz <= Math.Min(31, cz + 8); lz++)
                for (int lx = Math.Max(0, cx - 8); lx <= Math.Min(31, cx + 8); lx++)
                {
                    if ((lx - cx) * (lx - cx) + (lz - cz) * (lz - cz) > radius * radius) continue;
                    int y = terrain[lz * 32 + lx];
                    if (Math.Abs(y - y0) > 2) continue;
                    for (int k = 0; k < depth; k++)
                    {
                        pos.Set(chunkX * 32 + lx, y - k, chunkZ * 32 + lz);
                        var b = ba.GetBlock(pos);
                        string path = b.Code?.Path;
                        if (path == null || !path.StartsWith("soil-", StringComparison.Ordinal)) break;
                        ba.SetBlock(path.EndsWith("-none", StringComparison.Ordinal) ? blueNone : blueSparse, pos);
                        any = true;
                    }
                }
            if (any) Interlocked.Increment(ref BlueClayDiscs);
        }

        // ------------------------------------------------------------------ shores

        /// <summary>A chunk's water columns (surface in the heightmap) that touch land: fresh and salt, as lz * 32 + lx.</summary>
        sealed class Shore
        {
            public readonly List<int> Fresh = new List<int>(), Salt = new List<int>();

            public static Shore Scan(IBlockAccessor ba, ushort[] heightmap, int chunkX, int chunkZ)
            {
                var s = new Shore();
                Span<byte> kind = stackalloc byte[1024];
                var pos = new BlockPos(0);
                for (int i = 0; i < 1024; i++)
                {
                    int y = heightmap[i];
                    if (y <= 0) continue;
                    pos.Set(chunkX * 32 + (i & 31), y, chunkZ * 32 + (i >> 5));
                    string code = ba.GetBlock(pos, BlockLayersAccess.Fluid).LiquidCode;
                    kind[i] = code == "water" ? (byte)1 : code == "saltwater" ? (byte)2 : (byte)0;
                }
                for (int i = 0; i < 1024; i++)
                {
                    if (kind[i] == 0) continue;
                    int lx = i & 31, lz = i >> 5;
                    bool land = lx > 0 && kind[i - 1] == 0 || lx < 31 && kind[i + 1] == 0
                        || lz > 0 && kind[i - 32] == 0 || lz < 31 && kind[i + 32] == 0;
                    if (!land) continue;
                    (kind[i] == 1 ? s.Fresh : s.Salt).Add(i);
                }
                return s;
            }
        }
    }
}
