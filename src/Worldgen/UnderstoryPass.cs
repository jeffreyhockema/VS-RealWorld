using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// A content mod's understory and steppe plants (docs/VEGETATION.md, "Understory"; Real World Asset Pack's ferns, berry
    /// bushes, shrubs and grasses), placed by vanilla's own block-patch generator (<see cref="GenVegetationAndPatches"/>) in
    /// Real World worlds only.
    ///
    /// The patches are in vanilla's format in any domain's worldgen/rw-blockpatches/ (outside vanilla's own
    /// worldgen/blockpatches/, so vanilla worlds never load them), each with an extra "plant" field: the plant id the
    /// vegetation classes name. Real World alone has none, and keeps vanilla's whole understory.
    ///
    /// How vanilla uses a provider (GenVegetationAndPatches.GetNonTreePatches, VSEssentials 1.22): when a modifier answers
    /// <see cref="GetPatchProviderAt"/> with a handling other than PassThrough and a config, the chunk is generated with
    /// the config's patches INSTEAD of vanilla's (vanilla's are used only when nobody answers). So this pass hands back one
    /// config that holds vanilla's patches, minus the ones for plants we replace (ferns and berry bushes), plus ours. But
    /// every later provider that answers gets vanilla's own full list appended to the first answer, and only
    /// PreventSubsequent stops the loop (Handled and PreventDefault do not). In a story location vanilla's
    /// GenStoryStructures (registered before us) answers PreventDefault with the location's own list, so an answer from
    /// here would add vanilla's whole list, replaced ferns and berry bushes included. The list is therefore chosen in
    /// <see cref="SurfaceResources.NonTreePatches"/> (Real World's genPatches): another provider's answer wins, and this
    /// pass's config is used only where no other provider answers. (Without that hook, vanilla's own GetNonTreePatches
    /// would still append in story locations.) The forest-floor system (patches under trees) gets the same list.
    ///
    /// The entry point for choosing plants is <see cref="MixAt"/>: a function from chunk to a mix (species id to weight; a
    /// weight scales the patch's chance, 0 or a missing id leaves the plant out), which <see cref="VegetationPlacement"/>
    /// supplies from the vegetation classes. Where it answers null (no data, or not set), every patch is used as written
    /// and the climate, forest and shrub limits in the patch pick the plants. <see cref="ConfigFor"/> returns the config
    /// for any mix.
    /// </summary>
    public sealed class UnderstoryPass : IBlockPatchModifier
    {
        public const string PatchPath = "worldgen/rw-blockpatches/";

        /// <summary>Vanilla patches whose first block code starts with one of these are replaced by a content mod's own (its ferns
        /// and berry bushes), only when some domain has rw-blockpatches: without any, vanilla's stay. For berry bushes only the
        /// three our thickets stand in for (blueberry, blackberry, raspberry: a content mod's salal, huckleberry, salmonberry,
        /// thimbleberry, blackberry and Oregon grape give these fruits and their cuttings grow these bushes). The others
        /// (currants, wild strawberry, cranberry, cloudberry, beautyberry) have no counterpart in our plants, so vanilla's patches
        /// stay, with vanilla's own climate, forest and height limits: they were unobtainable in Real World worlds once all
        /// <c>fruitingbush-</c> patches were dropped (audit 2026-12-12).</summary>
        public static readonly string[] ReplacedVanilla = { "fern-", "tallfern", "fruitingbush-wild-blueberry", "fruitingbush-wild-blackberry", "fruitingbush-wild-raspberry" };

        /// <summary>
        /// Vanilla patches of plants (and other life) that would not be on the West Coast 100 years after people (docs/VEGETATION.md,
        /// "Vanilla's own patches": the user's rule that a Real World world holds natives and the invasives that persist, 2026-12-12).
        /// Dropped the same way, by the first block code. Only the clearly absent: tropical and Asian ornamentals, garden flowers that do not
        /// persist, a cactus of South America, termite mounds, glowworm caves, coral reefs, tropical and Asian mushrooms, and the two
        /// berries of the Arctic and the south-east. Vanilla plants that stand in for a real native or a persisting invader stay, and so
        /// does the only source of a seed, a fruit tree or paper (the table lists each).
        /// </summary>
        public static readonly string[] AbsentVanilla = {
            "fruitingbush-wild-cloudberry", "fruitingbush-wild-beautyberry",
            "flower-catmint", "flower-edelweiss", "flower-daffodil", "flower-rafflesia", "flower-croton",
            "mushroom-pinkoyster", "mushroom-shiitake", "mushroom-paddystraw",
            "silvertorchcactus", "glowworms", "termitemound", "reefblock" };

        /// <summary>
        /// Vanilla patches kept only inside a box of latitude and longitude, by the first block code: a native whose wild range
        /// in our states is a narrow strip (docs/VEGETATION.md, "Vanilla's own patches"). The saguaro grows in California only
        /// along the Colorado River (the Whipple Mountains to Picacho, east of about 114.9° W); vanilla's patch, gated by
        /// temperature and rain alone, would put it all over the Mojave and the Coachella Valley. Applied by chunk centre, only
        /// when some domain has rw-blockpatches (as <see cref="AbsentVanilla"/>).
        /// </summary>
        public static readonly (string Prefix, double MinLat, double MaxLat, double MinLon, double MaxLon)[] VanillaOnlyIn = {
            ("saguarocactus", 32.4, 35.2, -114.9, -100.0) };

        /// <summary>Every range box: vanilla's (<see cref="VanillaOnlyIn"/>), then Wildcraft: Fruits and Nuts' (<see cref="WildcraftPlants.OnlyIn"/>).</summary>
        static readonly (System.Func<BlockPatch, bool> Is, double MinLat, double MaxLat, double MinLon, double MaxLon)[] Ranges =
            VanillaOnlyIn.Select(r => ((System.Func<BlockPatch, bool>)(p => p.blockCodes?.Length > 0 && p.blockCodes[0].Path.StartsWith(r.Prefix, StringComparison.Ordinal)), r.MinLat, r.MaxLat, r.MinLon, r.MaxLon))
            .Concat(WildcraftPlants.OnlyIn.Select(r => ((System.Func<BlockPatch, bool>)(p => WildcraftPlants.IsOf(p, r.Type)), r.MinLat, r.MaxLat, r.MinLon, r.MaxLon))).ToArray();

        /// <summary>The ranges that hold a chunk, one bit each (only ranges with a patch in this world count: <see cref="allRanges"/>).</summary>
        int RangesAt(int chunkX, int chunkZ)
        {
            if (allRanges == 0) return 0;
            model.ToGeo(chunkX * 32 + 16, chunkZ * 32 + 16, out double lat, out double lon);
            int at = 0;
            for (int i = 0; i < Ranges.Length; i++)
            {
                var r = Ranges[i];
                if ((allRanges & 1 << i) != 0 && lat >= r.MinLat && lat <= r.MaxLat && lon >= r.MinLon && lon <= r.MaxLon) at |= 1 << i;
            }
            return at;
        }

        /// <summary><see cref="vanillaKept"/> less the patches whose range is not among <paramref name="ranges"/>.</summary>
        BlockPatch[] KeptIn(int ranges)
        {
            int gone = allRanges & ~ranges;
            return gone == 0 ? vanillaKept : vanillaKept.Where(p => { for (int i = 0; i < Ranges.Length; i++) if ((gone & 1 << i) != 0 && Ranges[i].Is(p)) return false; return true; }).ToArray();
        }

        static bool IsDropped(BlockPatch p, bool replacing) =>
            replacing && p.blockCodes?.Length > 0
            && (ReplacedVanilla.Any(r => p.blockCodes[0].Path.StartsWith(r, StringComparison.Ordinal))
                || AbsentVanilla.Any(r => p.blockCodes[0].Path.StartsWith(r, StringComparison.Ordinal)))
            || WildcraftPlants.IsDropped(p, replacing);

        readonly ICoreServerAPI sapi;
        readonly GenVegetationAndPatches veg;
        readonly Action<string> log;
        readonly object gate = new object();
        readonly Dictionary<string, BlockPatchConfig> cache = new Dictionary<string, BlockPatchConfig>();
        /// <summary>The config for each mix object asked for per chunk (the classes hand out one mix each), by the ranges that hold the
        /// chunk: no key to build and no lock for every chunk.</summary>
        readonly System.Collections.Concurrent.ConcurrentDictionary<IReadOnlyDictionary<string, double>, BlockPatchConfig>[] byMix =
            Enumerable.Range(0, 1 << Ranges.Length).Select(_ => new System.Collections.Concurrent.ConcurrentDictionary<IReadOnlyDictionary<string, double>, BlockPatchConfig>(ReferenceEqualityComparer.Instance)).ToArray();
        readonly RockStrataConfig rockStrata;
        BlockPatch[] vanillaKept;
        /// <summary>The <see cref="Ranges"/> that have a patch in this world, one bit each; 0 when nothing is regional.</summary>
        int allRanges;
        readonly Terrain.TerrainModel model;
        /// <summary>Pick-up items (stones, flint, sticks, shells, driftwood), vanilla's and ours: last, so plants do not
        /// overwrite them (<see cref="SurfaceResources.Prepare"/>).</summary>
        BlockPatch[] surface = new BlockPatch[0];
        /// <summary>Plants whose patch was left out for want of blocks, logged once each (every mix would log them again).</summary>
        readonly HashSet<string> reportedMissing = new HashSet<string>(StringComparer.Ordinal);

        /// <summary>The species mix for a chunk (chunk x, chunk z), or null for every patch as written.</summary>
        public System.Func<int, int, IReadOnlyDictionary<string, double>> MixAt;

        public BlockPatchConfig Default { get; private set; }
        public int PatchCount { get; private set; }

        public UnderstoryPass(ICoreServerAPI sapi, GenVegetationAndPatches veg, Action<string> log)
        {
            this.sapi = sapi;
            this.veg = veg;
            this.log = log;
            rockStrata = sapi.Assets.Get(new AssetLocation("worldgen/rockstrata.json")).ToObject<RockStrataConfig>();
            if (veg.bpc?.Patches == null) { log?.Invoke("Real World: vanilla's block patches are not loaded yet; the understory is left out."); return; }
            bool replacing = sapi.Assets.GetMany(PatchPath).Any(a => a.Name.EndsWith(".json", StringComparison.OrdinalIgnoreCase));
            vanillaKept = veg.bpc.Patches
                .Where(p => !IsDropped(p, replacing))
                .ToArray();
            int vanillaCount = vanillaKept.Length;
            int wildcraft = veg.bpc.Patches.Count(WildcraftPlants.Is), wildcraftKept = vanillaKept.Count(WildcraftPlants.Is);
            WildcraftPlants.LimitTrees(sapi, log);
            int sea = sapi.ModLoader.GetModSystem<RealWorldSystem>()?.Params?.SeaLevel ?? TerraGenConfig.seaLevel;
            surface = SurfaceResources.Prepare(sapi, ref vanillaKept, rockStrata, sea, log);
            model = sapi.ModLoader.GetModSystem<RealWorldSystem>()?.Model;
            // vanilla's own keep their climate alone without a content mod, as the rest of its understory does
            for (int i = replacing ? 0 : VanillaOnlyIn.Length; model != null && i < Ranges.Length; i++) if (vanillaKept.Any(Ranges[i].Is)) allRanges |= 1 << i;
            Default = ConfigFor(null);
            if (allRanges != 0)
                log?.Invoke("Real World: understory: " + string.Join(", ", VanillaOnlyIn.Select(r => "vanilla's " + r.Prefix).Concat(WildcraftPlants.OnlyIn.Select(r => "Wildcraft's " + r.Type)).Where((_, i) => (allRanges & 1 << i) != 0)) + " kept only inside its range box.");
            // (Prepare moved vanilla's pick-up items out of vanillaKept into surface)
            PatchCount = Default.Patches.Length - vanillaKept.Length - surface.Length;
            SetForestFloor(Default);
            log?.Invoke($"Real World: understory: {PatchCount} patches of content mods' plants, {veg.bpc.Patches.Length - vanillaCount - (wildcraft - wildcraftKept)} of vanilla's ferns, blueberry, blackberry and raspberry bushes replaced and plants not native to the West Coast left out.");
            if (wildcraft > 0) log?.Invoke($"Real World: understory: Wildcraft: Fruits and Nuts: {wildcraftKept} of its {wildcraft} plant patches stay (natives, stand-ins and introduced plants that persist); its other plants do not grow wild on the West Coast.");
        }

        /// <summary>The plant ids some domain has a block patch for (rw-blockpatches' "plant" fields), read once.</summary>
        HashSet<string> withPatch;
        /// <summary>Every domain's patch files in a fixed order, read once: their text and its JSON (the "plant" and block-code fields are
        /// read from it for every mix; the patches themselves are made fresh per mix, as each mix changes them). The text, not the
        /// asset: the game drops the assets' data once the world runs.</summary>
        List<(AssetLocation At, string Text, JArray Raw)> patchFiles;
        readonly object filesGate = new object();
        bool reportedNoPlants;

        List<(AssetLocation At, string Text, JArray Raw)> PatchFiles()
        {
            lock (filesGate)
                return patchFiles ??= sapi.Assets.GetMany(PatchPath)
                    .OrderBy(a => a.Location.ToString(), StringComparer.Ordinal)
                    .Select(a => { string text = a.ToText(); return (a.Location, text, JArray.Parse(text)); }).ToList();
        }

        /// <summary>Plants grown as a stand-in, logged once each.</summary>
        readonly HashSet<string> reportedStandIn = new HashSet<string>(StringComparer.Ordinal);

        /// <summary>
        /// The mix with every plant that has no block patch handed to its nearest plant that has one (rw-species.json
        /// understoryNearest, followed through breadth first), so the classes can name plants before their assets exist: Washington's
        /// heather grows as huckleberry, California's creosote as bitterbrush, until they have plants. A plant with no patch and no
        /// stand-in is left out. The same mix object comes back when nothing changes.
        /// </summary>
        bool BlockExists(string code)
        {
            if (string.IsNullOrEmpty(code)) return false;
            var loc = new AssetLocation(code);
            return code.Contains('*') ? sapi.World.SearchBlocks(loc).Length > 0 : sapi.World.GetBlock(loc) != null;
        }

        IReadOnlyDictionary<string, double> StandIns(IReadOnlyDictionary<string, double> mix)
        {
            if (mix == null) return null;
            if (withPatch == null)
            {
                var set = new HashSet<string>(StringComparer.Ordinal);
                // a plant counts only if its patch names a block that exists (ConfigFor drops a patch with none, and a typo
                // must not silently remove the species instead of falling back to its stand-in)
                foreach (var (_, _, raw) in PatchFiles())
                    foreach (var p in raw)
                        if ((string)p["plant"] is string id && p["blockCodes"] is JArray codes && codes.Any(c => BlockExists((string)c)))
                            set.Add(id);
                withPatch = set;
            }
            if (mix.Keys.All(withPatch.Contains)) return mix;
            var near = RealWorld.ClimateRules.TreeRoster.SpeciesVocabulary.UnderstoryNearest;
            var outMix = new Dictionary<string, double>(StringComparer.Ordinal);
            foreach (var kv in mix)
            {
                string got = null;
                if (withPatch.Contains(kv.Key)) got = kv.Key;
                else
                {
                    var seen = new HashSet<string>(StringComparer.Ordinal) { kv.Key };
                    var queue = new Queue<string>();
                    queue.Enqueue(kv.Key);
                    while (got == null && queue.Count > 0)
                    {
                        if (!near.TryGetValue(queue.Dequeue(), out var next)) continue;
                        foreach (var n in next)
                        {
                            if (!seen.Add(n)) continue;
                            if (withPatch.Contains(n)) { got = n; break; }
                            queue.Enqueue(n);
                        }
                    }
                    lock (reportedStandIn)
                        if (withPatch.Count == 0)
                        {
                            // no content mod: every plant of every class would be a line of its own
                            if (!reportedNoPlants)
                            {
                                reportedNoPlants = true;
                                log?.Invoke("Real World: understory: no content mod has plant patches (rw-blockpatches); the classes' own plants are left out and vanilla's patches stay as they are.");
                            }
                        }
                        else if (reportedStandIn.Add(kv.Key))
                            log?.Invoke(got == null ? $"Real World: understory: no plant for {kv.Key} and no stand-in; left out."
                                                    : $"Real World: understory: {kv.Key} has no plant yet; grown as {got}.");
                }
                if (got != null) outMix[got] = (outMix.TryGetValue(got, out var w) ? w : 0) + kv.Value;
            }
            return outMix;
        }

        /// <summary>
        /// The block-patch config for a mix of plants: vanilla's kept patches and ours, scaled by the mix's weights. A plant
        /// the mix calls for (weight above 0) is freed of its patch's rain, forest, shrub and upper fertility limits, and its
        /// temperature limits are widened by <see cref="MixTempSlack"/> °C: the vegetation class already says it grows
        /// there (steppe plants in a steppe class, blackberry in a young forest), and the climate map may not know (the test
        /// world's is uniform). Its lower fertility, height and placement limits stay.
        /// </summary>
        public BlockPatchConfig ConfigFor(IReadOnlyDictionary<string, double> mix) => ConfigFor(mix, allRanges);

        /// <summary><see cref="ConfigFor(IReadOnlyDictionary{string, double})"/>, less the patches whose range is not among
        /// <paramref name="ranges"/> (the ranges that hold the chunk, <see cref="RangesAt"/>).</summary>
        BlockPatchConfig ConfigFor(IReadOnlyDictionary<string, double> mix, int ranges)
        {
            mix = StandIns(mix);
            string key = ranges + "|" + (mix == null ? "*" : string.Join(",", mix.OrderBy(k => k.Key, StringComparer.Ordinal).Select(k => k.Key + "=" + k.Value.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture))));
            lock (gate)
            {
                if (cache.TryGetValue(key, out var c)) return c;
                if (cache.Count > 256) cache.Clear();
                var vanilla = KeptIn(ranges);
                var mine = new List<BlockPatch>();
                var rnd = new LCGRandom(sapi.WorldManager.Seed + 4711);
                foreach (var (at, text, raw) in PatchFiles())
                {
                    var patches = JsonUtil.ToObject<BlockPatch[]>(text, at.Domain);
                    for (int i = 0; i < patches.Length; i++)
                    {
                        string plant = (string)raw[i]["plant"];
                        double w = mix == null ? 1 : plant != null && mix.TryGetValue(plant, out var x) ? x : 0;
                        if (w <= 0) continue;
                        patches[i].Chance *= (float)w;
                        if (mix != null) Relax(patches[i]);
                        patches[i].Init(sapi, rockStrata, rnd, vanilla.Length + mine.Count);
                        if (patches[i].Blocks.Length == 0)
                        {
                            if (reportedMissing.Add(plant ?? at.ToString()))
                                log?.Invoke($"Real World: understory patch for {plant} has no blocks that exist; left out.");
                            continue;
                        }
                        mine.Add(patches[i]);
                    }
                }
                var all = vanilla.Concat(mine).Concat(surface).ToArray();
                c = new BlockPatchConfig
                {
                    ChanceMultiplier = veg.bpc.ChanceMultiplier,
                    Patches = all,
                    PatchesNonTree = all.Where(p => p.Placement != EnumBlockPatchPlacement.OnTrees && p.Placement != EnumBlockPatchPlacement.UnderTrees).ToArray()
                };
                cache[key] = c;
                return c;
            }
        }

        /// <summary>How far (°C) a class-called plant's temperature limits are widened.</summary>
        public const int MixTempSlack = 10;

        static void Relax(BlockPatch p)
        {
            p.MinRain = 0; p.MaxRain = 1;
            p.MinForest = 0; p.MaxForest = 1;
            // vanilla compares the forest density with MaxShrub too (a slip in IsPatchSuitableAt): open both
            p.MinShrub = 0; p.MaxShrub = 1;
            p.MaxFertility = 1;
            p.MinTemp -= MixTempSlack; p.MaxTemp += MixTempSlack;
        }

        /// <summary>Vanilla's forest-floor system keeps its own copy of the under-tree patches: give it ours.</summary>
        void SetForestFloor(BlockPatchConfig config)
        {
            try
            {
                const BindingFlags F = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
                object supplier = typeof(GenVegetationAndPatches).GetField("treeSupplier", F).GetValue(veg);
                object gens = supplier.GetType().GetField("treeGenerators", F).GetValue(supplier);
                object floor = gens.GetType().GetField("forestFloorSystem", F).GetValue(gens);
                floor.GetType().GetMethod("SetBlockPatches", F).Invoke(floor, new object[] { config });
            }
            catch (Exception e)
            {
                log?.Invoke("Real World: the understory could not be given to vanilla's forest floor (" + e.Message + "); it grows in the open only.");
            }
        }

        public BlockPatchConfig GetPatchProviderAt(int chunkX, int chunkZ, ref EnumHandling handling)
        {
            if (Default == null) return null;
            var mix = MixAt?.Invoke(chunkX, chunkZ);
            handling = EnumHandling.Handled;
            int ranges = RangesAt(chunkX, chunkZ);
            if (mix == null) return ranges == allRanges ? Default : ConfigFor(null, ranges);
            var dict = byMix[ranges];
            if (dict.TryGetValue(mix, out var config)) return config;
            // a supplier that makes a new mix every call would grow this without end
            if (dict.Count > 512) dict.Clear();
            return dict[mix] = ConfigFor(mix, ranges);
        }

        // this pass keeps nothing out; the road and ruin passes do
        public bool PreventPlacementAt(int x, int z, int category) => false;
        public bool PreventPlacementBroadlyAt(int chunkX, int chunkZ) => false;
    }
}
