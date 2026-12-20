using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using HarmonyLib;
using Newtonsoft.Json;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

#if FLORA_PACK
namespace RealWorldAssets.Trees
#else
using RealWorld.Worldgen;

namespace RealWorld.ClimateRules
#endif
{
    /// <summary>
    /// The trees of Real World worlds (docs/VEGETATION.md, "Adding a tree"). Each species id of the vegetation class table has
    /// a roster entry, worldgen/rw-trees/&lt;id&gt;.json in any domain: its size classes (young, mature, old, ...), each a tree
    /// generator and the range of sizes it is grown at, and optionally a trial climate envelope. The base mod has one for
    /// every id, a vanilla stand-in (game:fir for douglasfir, priority 0), so Real World alone grows vanilla's trees on the
    /// classes' forests; a content mod gives its own trees a higher priority (Real World Asset Pack: realworldassets:&lt;id&gt;-&lt;size&gt;,
    /// priority 10), and per species the highest priority wins. What counts as a conifer and which species stand in for
    /// one without a working generator is data too (config/rw-species.json, <see cref="Vocabulary"/>).
    ///
    /// Two ways in:
    /// <list type="bullet">
    /// <item><see cref="Instance"/> / <see cref="Variant"/> / <see cref="Resolve"/>: a tree of a given species and size
    /// class, for the placer that knows what grows where (src/Worldgen/VegetationPlacement.cs, from the vegetation
    /// classes). <see cref="Resolve"/> stands in the nearest species and size class that exist for ones that do not
    /// have assets yet.</item>
    /// <item>The trial pick, retired to a fallback: where a Real World world has no vegetation data (no .rwv for the
    /// cell), vanilla's pick by climate, forest and height runs over the roster's species (every size class a variant,
    /// weighted by the entry's trial weight and size weights) instead of vanilla's whole list. Where there are classes
    /// the placer never calls it. Vanilla worlds are untouched: nothing here is in vanilla's treengenproperties.json.</item>
    /// </list>
    /// /rwtree grow|lineup|show|build|sapling|hive|list grows and shows them in game (server admins).
    /// This file is compiled into both mods: Real World: Flora &amp; Fauna has its own copy (FLORA_PACK), which reads the same
    /// files, for its zoo and for ordinary worlds without Real World (its worldgen there is src/Ordinary).
    /// </summary>
    public static class TreeRoster
    {
        public const string Young = "young", Mature = "mature", Old = "old";

        /// <summary>One size class of a species: its generator and the range of the size it is grown at.</summary>
        public sealed class SizeClass
        {
            [JsonProperty] public AssetLocation Generator;
            [JsonProperty] public float MinSize = 0.8f;
            [JsonProperty] public float MaxSize = 1.2f;
        }

        /// <summary>The climate pick (vanilla's units: °C, rain 0-255, height as a fraction of the world height), used only
        /// where there is no vegetation data. Its size weights are also <see cref="PickSize"/>'s.</summary>
        public sealed class TrialPick
        {
            [JsonProperty] public float Weight;
            [JsonProperty] public int MinTemp = -40, MaxTemp = 40, MinRain, MaxRain = 255, MinForest, MaxForest = 255;
            [JsonProperty] public float MinHeight, MaxHeight = 1f;
            [JsonProperty] public Dictionary<string, float> SizeWeights;
        }

        /// <summary>A species' roster entry (worldgen/rw-trees/&lt;id&gt;.json).</summary>
        public sealed class Species
        {
            [JsonProperty("species")] public string Id;
            /// <summary>Which entry wins when several domains have one for the same species: the highest (the base's
            /// vanilla stand-ins 0, a content mod's own trees 10).</summary>
            [JsonProperty] public int Priority;
            [JsonProperty] public Dictionary<string, SizeClass> Sizes = new();
            [JsonProperty] public TrialPick Trial;
            /// <summary>Where the species grows in an ordinary world (Real World: Flora &amp; Fauna, src/Ordinary/OrdinaryFlora.cs), in
            /// the trial's terms; Real World itself does not read it.</summary>
            [JsonProperty] public TrialPick Ordinary;
            /// <summary>The domain of the asset the entry came from (realworld for a stand-in, the content mod's otherwise).</summary>
            [JsonIgnore] public string Domain;
        }

#if FLORA_PACK
        const string Log = "Flora & Fauna";
#else
        const string Log = "Real World";
#endif
        static Harmony harmony;
        // per server (world): set by Patch, cleared by Unpatch, so nothing of one world's server outlives it in a game session
        static volatile ICoreServerAPI sapi;
        static volatile Dictionary<string, Species> species;
        static volatile TreeVariant[] trial;
        // read without the lock by every worldgen thread for every tree; written under the gate
        static readonly ConcurrentDictionary<(string, string), TreeVariant> variants = new();
        static readonly object gate = new object();

#if FLORA_PACK
        /// <summary>
        /// The pack's own start, in every world: takes this server's API and drops what an earlier world left. In an ordinary
        /// world (<paramref name="ordinary"/>) also the beehive guard and /rwtree; a Real World world has Real World's own.
        /// </summary>
        public static void Init(ICoreServerAPI api, bool ordinary)
        {
            lock (gate)
            {
                sapi = api;
                species = null; vocabulary = null; trial = null; woods.Clear(); variants.Clear(); resolved.Clear(); reported.Clear();
            }
            if (!ordinary) return;
            if (harmony == null)
            {
                harmony = new Harmony("realworldassets.trees");
                var hive = AccessTools.Method(typeof(Vintagestory.GameContent.BlockBeehive), nameof(Vintagestory.GameContent.BlockBeehive.TryPlaceBlockForWorldGen));
                if (hive == null) api.Logger.Warning("Flora & Fauna: BlockBeehive.TryPlaceBlockForWorldGen was not found; wild beehives may break worldgen on our logs");
                else harmony.Patch(hive, prefix: new HarmonyMethod(typeof(BeehiveGuard), nameof(BeehiveGuard.Prefix)));
            }
            if (api.ChatCommands.Get("rwtree") == null) RegisterCommands(api);
        }
#else
        /// <summary>
        /// Called by each server as it starts (every world, in single player too): takes this server's API, drops whatever
        /// an earlier world left cached, patches vanilla's tree picker once per game session and registers /rwtree.
        /// </summary>
        public static void Patch(ICoreServerAPI api)
        {
            lock (gate)
            {
                sapi = api;
                species = null; vocabulary = null; trial = null; woods.Clear(); variants.Clear(); resolved.Clear(); reported.Clear();
            }
            if (harmony == null)
            {
                harmony = new Harmony("realworld.trees");
                var m = AccessTools.Method(typeof(WgenTreeSupplier), nameof(WgenTreeSupplier.GetRandomTreeGenForClimate));
                if (m == null) api.Logger.Warning("Real World: vanilla's tree picker was not found; forests stay vanilla's");
                else harmony.Patch(m, prefix: new HarmonyMethod(typeof(TreeRoster), nameof(Prefix)));
                // vanilla's wild beehive patch throws on logs of woods it has no in-log hive for (ours): see BeehiveGuard
                var hive = AccessTools.Method(typeof(Vintagestory.GameContent.BlockBeehive), nameof(Vintagestory.GameContent.BlockBeehive.TryPlaceBlockForWorldGen));
                if (hive == null) api.Logger.Warning("Real World: BlockBeehive.TryPlaceBlockForWorldGen was not found; wild beehives may break worldgen on our logs");
                else harmony.Patch(hive, prefix: new HarmonyMethod(typeof(BeehiveGuard), nameof(BeehiveGuard.Prefix)));
            }
            RegisterCommands(api);
        }
#endif

        /// <summary>On the server's shutdown: removes the patch and forgets the server and its caches.</summary>
        public static void Unpatch()
        {
            harmony?.UnpatchAll(harmony.Id);
            harmony = null;
            lock (gate) { sapi = null; species = null; vocabulary = null; trial = null; woods.Clear(); variants.Clear(); resolved.Clear(); reported.Clear(); }
        }

        // ------------------------------------------------------------------ stand-ins for species without assets

        /// <summary>
        /// The species vocabulary of config/rw-species.json (every domain's, the base's first): which species are conifers,
        /// each species' nearest others, and the last-resort species of each kind. The ids are the vegetation class table's.
        /// </summary>
        public sealed class Vocabulary
        {
            public readonly HashSet<string> Conifers = new(StringComparer.Ordinal);
            /// <summary>For each species the nearest others, by form and habitat, nearest first.</summary>
            public readonly Dictionary<string, string[]> Nearest = new(StringComparer.Ordinal);
            public string[] FallbackConifer = Array.Empty<string>(), FallbackBroadleaf = Array.Empty<string>();
            /// <summary>For each understory plant id the nearest others (understoryNearest): a plant no domain has a block
            /// patch for is grown as the first of these that has one (<see cref="UnderstoryPass"/>).</summary>
            public readonly Dictionary<string, string[]> UnderstoryNearest = new(StringComparer.Ordinal);

            public const string AssetPath = "config/rw-species.json";

            /// <summary>Reads every domain's config/rw-species.json (on either side: assets reach the client too). Conifers
            /// are joined; a later file's nearest and fallback lists replace an earlier one's for the same keys.</summary>
            public static Vocabulary Load(ICoreAPI api)
            {
                var v = new Vocabulary();
                var assets = api.Assets.GetMany(AssetPath)
                    .Where(a => a.Location.Path == AssetPath)
                    .OrderBy(a => a.Location.Domain == "realworld" ? 0 : 1).ThenBy(a => a.Location.Domain, StringComparer.Ordinal);
                foreach (var asset in assets)
                {
                    try
                    {
                        var o = Newtonsoft.Json.Linq.JObject.Parse(asset.ToText());
                        foreach (var c in o["conifers"] ?? new Newtonsoft.Json.Linq.JArray()) v.Conifers.Add((string)c);
                        if (o["nearest"] is Newtonsoft.Json.Linq.JObject near)
                            foreach (var kv in near) v.Nearest[kv.Key] = kv.Value.ToObject<string[]>() ?? Array.Empty<string>();
                        if (o["understoryNearest"] is Newtonsoft.Json.Linq.JObject unear)
                            foreach (var kv in unear) v.UnderstoryNearest[kv.Key] = kv.Value.ToObject<string[]>() ?? Array.Empty<string>();
                        v.FallbackConifer = o["fallback"]?["conifer"]?.ToObject<string[]>() ?? v.FallbackConifer;
                        v.FallbackBroadleaf = o["fallback"]?["broadleaf"]?.ToObject<string[]>() ?? v.FallbackBroadleaf;
                    }
                    catch (Exception e)
                    {
                        api.Logger.Error(Log + ": species vocabulary {0} could not be read: {1}", asset.Location, e.Message);
                    }
                }
                return v;
            }
        }

        static volatile Vocabulary vocabulary;

        /// <summary>This server's species vocabulary (empty without a server).</summary>
        public static Vocabulary SpeciesVocabulary => vocabulary ??= sapi == null ? new Vocabulary() : Vocabulary.Load(sapi);

        static readonly string[] SizeOrderYoung = { Young, Mature, Old }, SizeOrderMature = { Mature, Young, Old }, SizeOrderOld = { Old, Mature, Young };
        static readonly ConcurrentDictionary<(string, string), (string sp, string size)> resolved = new();
        static readonly HashSet<string> reported = new(StringComparer.Ordinal);

        /// <summary>Whether a species has a size class whose generator exists (so it can be grown).</summary>
        public static bool Available(string speciesId) => Load().TryGetValue(speciesId, out var sp) && sp.Sizes.Values.Any(sc => Generator(sc.Generator) != null);

        /// <summary>
        /// The tree variant to grow for a species and size class: the species itself if it has a working generator (its
        /// nearest size class if it lacks the one asked for), else the nearest species that has one (the vocabulary's
        /// nearest, then its fallbacks of the same kind, then any of the same kind). Each stand-in is logged once. Null only if the roster has no working generator at all.
        /// </summary>
        public static TreeVariant Resolve(string speciesId, string sizeClass, out string usedSpecies)
        {
            usedSpecies = null;
            // known pairs (every tree after the first of its kind) need no lock: worldgen threads resolve a tree each
            if (!resolved.TryGetValue((speciesId, sizeClass), out var r))
            lock (gate)
            {
                if (!resolved.TryGetValue((speciesId, sizeClass), out r))
                {
                    r = (null, null);
                    string sp = NearestAvailable(speciesId);
                    if (sp != null && Load().TryGetValue(sp, out var entry))
                    {
                        var order = sizeClass == Young ? SizeOrderYoung : sizeClass == Old ? SizeOrderOld : SizeOrderMature;
                        string size = order.FirstOrDefault(s => entry.Sizes.TryGetValue(s, out var sc) && Generator(sc.Generator) != null)
                            ?? entry.Sizes.FirstOrDefault(kv => Generator(kv.Value.Generator) != null).Key;
                        r = (sp, size);
                    }
                    resolved[(speciesId, sizeClass)] = r;
                    if (sp != speciesId && reported.Add(speciesId))
                        sapi?.Logger.Notification(Log + ": no tree asset for {0} yet; growing {1} in its place.", speciesId, sp ?? "nothing");
                }
            }
            if (r.sp == null || r.size == null) return null;
            usedSpecies = r.sp;
            return Variant(r.sp, r.size);
        }

        static string NearestAvailable(string speciesId)
        {
            if (Available(speciesId)) return speciesId;
            var words = SpeciesVocabulary;
            var seen = new HashSet<string>(StringComparer.Ordinal) { speciesId };
            var queue = new Queue<string>();
            queue.Enqueue(speciesId);
            while (queue.Count > 0)
            {
                string s = queue.Dequeue();
                if (!words.Nearest.TryGetValue(s, out var next)) continue;
                foreach (var n in next)
                {
                    if (!seen.Add(n)) continue;
                    if (Available(n)) return n;
                    queue.Enqueue(n);
                }
            }
            bool conifer = words.Conifers.Contains(speciesId);
            foreach (var s in conifer ? words.FallbackConifer : words.FallbackBroadleaf)
                if (Available(s)) return s;
            var all = Load().Keys.OrderBy(k => k, StringComparer.Ordinal).ToList();
            return all.FirstOrDefault(s => words.Conifers.Contains(s) == conifer && Available(s)) ?? all.FirstOrDefault(Available);
        }

        // ------------------------------------------------------------------ the entry points

        /// <summary>Every species with a roster entry, by id.</summary>
        public static IReadOnlyDictionary<string, Species> All => Load();

        /// <summary>The tree variant for a species and size class (null if there is none). Its climate fields are the
        /// trial envelope; Generator, MinSize and MaxSize are what a placer needs.</summary>
        public static TreeVariant Variant(string speciesId, string sizeClass)
        {
            var all = Load();
            if (!all.TryGetValue(speciesId, out var sp) || !sp.Sizes.TryGetValue(sizeClass, out var sc)) return null;
            if (variants.TryGetValue((speciesId, sizeClass), out var known)) return known;
            lock (gate)
            {
                if (variants.TryGetValue((speciesId, sizeClass), out var v)) return v;
                v = MakeVariant(sc, sp.Trial, 1f);
                variants[(speciesId, sizeClass)] = v;
                return v;
            }
        }

        /// <summary>A tree ready to grow (<c>Instance(...).GrowTree(blockAccessor, groundPos, rnd)</c>) of a species and size
        /// class, at a size picked in the class's range; null if the species, class or generator does not exist.</summary>
        public static TreeGenInstance Instance(string speciesId, string sizeClass, IRandom rnd, float mossGrowthChance = 0f, float vinesGrowthChance = 0f)
        {
            var v = Variant(speciesId, sizeClass);
            var gen = v == null ? null : Generator(v.Generator);
            if (gen == null) return null;
            return new TreeGenInstance
            {
                treeGen = gen,
                size = v.MinSize + (float)rnd.NextDouble() * (v.MaxSize - v.MinSize),
                mossGrowthChance = mossGrowthChance,
                vinesGrowthChance = vinesGrowthChance,
            };
        }

        /// <summary>A size class picked by the species' trial size weights (its first class if it has none).</summary>
        public static string PickSize(string speciesId, IRandom rnd)
        {
            if (!Load().TryGetValue(speciesId, out var sp) || sp.Sizes.Count == 0) return null;
            var w = sp.Trial?.SizeWeights;
            if (w == null || w.Count == 0) return sp.Sizes.Keys.First();
            double total = w.Where(kv => sp.Sizes.ContainsKey(kv.Key)).Sum(kv => kv.Value), r = rnd.NextDouble() * total;
            foreach (var kv in w)
            {
                if (!sp.Sizes.ContainsKey(kv.Key)) continue;
                r -= kv.Value;
                if (r <= 0) return kv.Key;
            }
            return sp.Sizes.Keys.First();
        }

        static readonly Dictionary<string, (string, string)> woods = new(StringComparer.Ordinal);

        /// <summary>
        /// The wood a species' trees are made of, for its saplings, logs and planks (/rwtree, the cheat menu): the domain and
        /// "wood" variant of the log block its mature (else any) generator grows, read from the generator's file
        /// (worldgen/treegen/&lt;name&gt;.json in its domain). Real World Asset Pack's Douglas-fir gives (realworldassets, douglasfir),
        /// the base's vanilla fir stand-in (game, pine). Null where there is no generator or its log has no wood variant.
        /// </summary>
        public static (string domain, string wood)? WoodOf(string speciesId)
        {
            var api = sapi;
            if (api == null || !Load().TryGetValue(speciesId, out var sp)) return null;
            lock (gate) if (woods.TryGetValue(speciesId, out var known)) return known.Item1 == null ? null : known;
            (string, string) found = (null, null);
            var sc = sp.Sizes.TryGetValue(Mature, out var m) ? m : sp.Sizes.Values.FirstOrDefault();
            if (sc?.Generator != null)
            {
                try
                {
                    var asset = api.Assets.TryGet(new AssetLocation(sc.Generator.Domain, "worldgen/treegen/" + sc.Generator.Path + ".json"));
                    string log = asset == null ? null : (string)Newtonsoft.Json.Linq.JObject.Parse(asset.ToText())["treeBlocks"]?["logBlockCode"];
                    // a code without a domain is the generator's own domain's (vanilla's files name no domain)
                    var block = log == null ? null : api.World.GetBlock(log.Contains(':') ? new AssetLocation(log) : new AssetLocation(sc.Generator.Domain, log));
                    string wood = block?.Variant?["wood"];
                    if (wood != null) found = (block.Code.Domain, wood);
                }
                catch (Exception e) { api.Logger.Warning(Log + ": the wood of {0}'s generator {1} could not be read ({2}).", speciesId, sc.Generator, e.Message); }
            }
            lock (gate) woods[speciesId] = found;
            return found.Item1 == null ? null : found;
        }

        /// <summary>A block of a species' wood, by its code with the wood in place of {wood} ("sapling-{wood}-free"): in the
        /// wood's own domain, else vanilla's (for a content tree whose blocks reuse a vanilla wood). Null if neither exists.</summary>
        public static Block WoodBlock(string speciesId, string codeTemplate)
        {
            var w = WoodOf(speciesId);
            if (w == null || sapi == null) return null;
            string path = codeTemplate.Replace("{wood}", w.Value.wood);
            return sapi.World.GetBlock(new AssetLocation(w.Value.domain, path)) ?? sapi.World.GetBlock(new AssetLocation("game", path));
        }

        public static ITreeGenerator Generator(AssetLocation code)
        {
            var api = sapi;
            if (code == null || api == null) return null;
            return api.World.TreeGenerators.TryGetValue(code, out var gen) ? gen : null;
        }

        // ------------------------------------------------------------------ the trial pick (fallback where there are no classes)

#if !FLORA_PACK
        static bool Prefix(WgenTreeSupplier __instance, LCGRandom rnd, int climate, int forest, int y, bool isUnderwater, ref TreeGenInstance __result)
        {
            if (!ClimatePatches.Active) return true;
            var gens = Trial(__instance);
            if (gens == null) return true;
            __result = __instance.GetRandomGenForClimate(rnd, gens, climate, forest, y, isUnderwater);
            return false;
        }
#endif

        static TreeVariant[] Trial(WgenTreeSupplier supplier)
        {
            if (trial != null) return trial;
            var all = Load();
            lock (gate)
            {
                if (trial != null) return trial;
                // vanilla stand-ins keep vanilla's own habitat, sapling and growth figures
                var props = AccessTools.Field(typeof(WgenTreeSupplier), "treeGenProps")?.GetValue(supplier) as TreeGenProperties;
                var vanilla = new Dictionary<AssetLocation, TreeVariant>();
                foreach (var v in props?.TreeGens ?? Array.Empty<TreeVariant>())
                    if (v.Generator != null && !vanilla.ContainsKey(v.Generator)) vanilla[v.Generator] = v;
                var list = new List<TreeVariant>();
                foreach (var sp in all.Values.OrderBy(s => s.Id, StringComparer.Ordinal))
                {
                    if (sp.Trial == null || sp.Trial.Weight <= 0) continue;
                    var w = sp.Trial.SizeWeights;
                    float total = w == null ? sp.Sizes.Count : w.Where(kv => sp.Sizes.ContainsKey(kv.Key)).Sum(kv => kv.Value);
                    if (total <= 0) continue;
                    foreach (var (name, sc) in sp.Sizes)
                    {
                        float share = w == null ? 1f : (w.TryGetValue(name, out var x) ? x : 0f);
                        if (share <= 0) continue;
                        if (Generator(sc.Generator) == null)
                        {
                            sapi.Logger.Warning(Log + ": tree roster {0} {1}: no tree generator {2}", sp.Id, name, sc.Generator);
                            continue;
                        }
                        var v = MakeVariant(sc, sp.Trial, sp.Trial.Weight * share / total);
                        if (vanilla.TryGetValue(sc.Generator, out var src))
                        {
                            v.Habitat = src.Habitat;
                            v.SuitabilitySizeBonus = src.SuitabilitySizeBonus;
                            v.SaplingDropRate = src.SaplingDropRate;
                            v.GrowthSpeed = src.GrowthSpeed;
                            v.JankaHardness = src.JankaHardness;
                        }
                        list.Add(v);
                    }
                }
                if (list.Count == 0) return null;
                sapi.Logger.Notification(Log + ": tree roster: {0} species, {1} variants", all.Count, list.Count);
                trial = list.ToArray();
                return trial;
            }
        }

        static TreeVariant MakeVariant(SizeClass sc, TrialPick t, float weight)
        {
            t ??= new TrialPick();
            var v = new TreeVariant
            {
                Generator = sc.Generator,
                Weight = weight,
                Habitat = EnumTreeHabitat.Land,
                MinSize = sc.MinSize,
                MaxSize = sc.MaxSize,
                // our generators are tuned to real heights: no bonus size for a well-suited place
                SuitabilitySizeBonus = sc.Generator?.Domain == "game" ? 0.5f : 0f,
                MinTemp = t.MinTemp, MaxTemp = t.MaxTemp,
                MinRain = t.MinRain, MaxRain = t.MaxRain,
                MinFert = 0, MaxFert = 255,
                MinForest = t.MinForest, MaxForest = t.MaxForest,
                MinHeight = t.MinHeight, MaxHeight = t.MaxHeight,
            };
            v.AfterDeserialization(default);
            return v;
        }

#if FLORA_PACK
        /// <summary>Each species' size classes as vanilla's tree picker takes them, by its climate in an ordinary world (its file's
        /// "ordinary"); the size classes share its weight by their size weights.</summary>
        public static IEnumerable<(Species species, string size, TreeVariant variant)> OrdinaryVariants()
        {
            foreach (var sp in Load().Values.OrderBy(s => s.Id, StringComparer.Ordinal))
            {
                var o = sp.Ordinary;
                if (o == null || o.Weight <= 0) continue;
                var w = (o.SizeWeights ?? new Dictionary<string, float> { [Young] = 1, [Mature] = 1 }).Where(kv => kv.Value > 0 && sp.Sizes.ContainsKey(kv.Key)).ToList();
                float total = w.Sum(kv => kv.Value);
                foreach (var (size, share) in w) yield return (sp, size, MakeVariant(sp.Sizes[size], o, o.Weight * share / total));
            }
        }
#endif

        static Dictionary<string, Species> Load()
        {
            if (species != null) return species;
            lock (gate)
            {
                if (species != null) return species;
                var map = new Dictionary<string, Species>(StringComparer.Ordinal);
                var from = new Dictionary<string, AssetLocation>(StringComparer.Ordinal);
                var api = sapi;
                // no server (yet, or any more): nothing to read, and nothing cached that would hide the next server's roster
                if (api == null) return map;
                // every domain's entries (the base's vanilla stand-ins and any content mod's own trees); per species the
                // highest priority wins, and between equal priorities the asset last by location, so the pick never
                // depends on the order the mods were loaded in
                foreach (var asset in api.Assets.GetMany("worldgen/rw-trees/").OrderBy(a => a.Location.ToString(), StringComparer.Ordinal))
                {
                    if (!asset.Name.EndsWith(".json", StringComparison.OrdinalIgnoreCase)) continue;
                    try
                    {
                        var sp = JsonUtil.ToObject<Species>(asset.ToText(), asset.Location.Domain);
                        if (sp?.Id == null) { api.Logger.Warning(Log + ": tree roster {0} has no species id", asset.Location); continue; }
                        sp.Sizes ??= new Dictionary<string, SizeClass>();
                        sp.Domain = asset.Location.Domain;
                        if (map.TryGetValue(sp.Id, out var had))
                        {
                            if (had.Priority > sp.Priority) continue;
                            if (had.Priority == sp.Priority)
                                api.Logger.Warning(Log + ": tree roster: {0} and {1} both have species {2} at priority {3}; {1} is used.", from[sp.Id], asset.Location, sp.Id, sp.Priority);
                        }
                        map[sp.Id] = sp;
                        from[sp.Id] = asset.Location;
                    }
                    catch (Exception e)
                    {
                        api.Logger.Error(Log + ": tree roster {0} could not be read: {1}", asset.Location, e.Message);
                    }
                }
                int own = map.Values.Count(s => s.Priority > 0);
                api.Logger.Notification(Log + ": tree roster: {0} species, {1} of them a content mod's own trees ({2}), {3} vanilla stand-ins.",
                    map.Count, own, string.Join(", ", map.Values.Where(s => s.Priority > 0).Select(s => s.Domain).Distinct().OrderBy(d => d)), map.Count - own);
                species = map;
                return species;
            }
        }

        // ------------------------------------------------------------------ /rwtree

        static void RegisterCommands(ICoreServerAPI api)
        {
            var p = api.ChatCommands.Parsers;
            api.ChatCommands.Create("rwtree")
                .WithDescription("Real World trees: grow and show the roster's species")
                .RequiresPrivilege(Privilege.controlserver)
                .RequiresPlayer()
                .BeginSubCommand("list")
                    .WithDescription("The roster's species and their size classes")
                    .HandleWith(_ => TextCommandResult.Success(string.Join("\n", Load().Values.OrderBy(s => s.Id)
                        .Select(s => s.Id + ": " + string.Join(", ", s.Sizes.Select(kv => kv.Key + " = " + kv.Value.Generator))))))
                .EndSubCommand()
                .BeginSubCommand("grow")
                    .WithDescription("Grow a tree of a species and size class, some blocks ahead (clears trees in the way)")
                    .WithArgs(p.Word("species"), p.OptionalWord("size"), p.OptionalFloat("scale", -1), p.OptionalFloat("ahead", 8))
                    .HandleWith(args =>
                    {
                        var plr = (IServerPlayer)args.Caller.Player;
                        string sp = (string)args[0], size = (string)args[1] ?? Mature;
                        float scale = (float)args[2];
                        var (ahead, _) = Axes(plr);
                        var pos = plr.Entity.Pos.AsBlockPos.AddCopy((int)Math.Round(ahead.X * (float)args[3]), 0, (int)Math.Round(ahead.Z * (float)args[3]));
                        WhenLoaded(pos, 16, () => Tell(plr, Grow(sp, size, scale, pos, 12345)));
                        return TextCommandResult.Success();
                    })
                .EndSubCommand()
                .BeginSubCommand("lineup")
                    .WithDescription("Grow every size class of a species side by side, some blocks ahead, and optionally a vanilla tree for comparison")
                    .WithArgs(p.Word("species"), p.OptionalFloat("ahead", 40), p.OptionalWord("vanillagenerator"))
                    .HandleWith(args =>
                    {
                        var plr = (IServerPlayer)args.Caller.Player;
                        string sp = (string)args[0], vg = (string)args[2];
                        if (!Load().TryGetValue(sp, out var entry)) return TextCommandResult.Error("No roster entry for " + sp);
                        var (ahead, side) = Axes(plr);
                        var at = plr.Entity.Pos.AsBlockPos.AddCopy((int)Math.Round(ahead.X * (float)args[1]), 0, (int)Math.Round(ahead.Z * (float)args[1]));
                        var names = entry.Sizes.Keys.ToList();
                        int n = names.Count + (vg != null ? 1 : 0);
                        var me = plr.Entity.Pos.AsBlockPos;
                        WhenLoaded(at, 22 * n / 2 + 16, () =>
                        {
                            // clear the view: trees between the player and the line, and around it
                            int half = 22 * n / 2 + 12;
                            var c1 = me.AddCopy(-side.X * half - ahead.X * 2, 0, -side.Z * half - ahead.Z * 2);
                            var c2 = at.AddCopy(side.X * half + ahead.X * 40, 0, side.Z * half + ahead.Z * 40);
                            ClearBox(Math.Min(c1.X, c2.X), Math.Min(c1.Z, c2.Z), Math.Max(c1.X, c2.X), Math.Max(c1.Z, c2.Z), me.Y - 40, me.Y + 110);
                            var lines = new List<string>();
                            for (int i = 0; i < n; i++)
                            {
                                int off = (int)((i - (n - 1) / 2.0) * 22);
                                var pos = at.AddCopy(side.X * off, 0, side.Z * off);
                                lines.Add(i < names.Count ? Grow(sp, names[i], -1, pos, 777 + i)
                                    : GrowGenerator(new AssetLocation(vg), 1f, pos, 999, vg));
                            }
                            Tell(plr, string.Join(" / ", lines));
                        });
                        return TextCommandResult.Success();
                    })
                .EndSubCommand()
                .BeginSubCommand("show")
                    .WithDescription("Place a species' blocks in a row some blocks ahead (logs, planks, leaves, sapling)")
                    .WithArgs(p.Word("species"), p.OptionalFloat("ahead", 4))
                    .HandleWith(args =>
                    {
                        var plr = (IServerPlayer)args.Caller.Player;
                        var (ahead, side) = Axes(plr);
                        var at = plr.Entity.Pos.AsBlockPos.AddCopy((int)Math.Round(ahead.X * (float)args[1]), 0, (int)Math.Round(ahead.Z * (float)args[1]));
                        string sp = (string)args[0];
                        WhenLoaded(at, 8, () => Tell(plr, Show(sp, at, side)));
                        return TextCommandResult.Success();
                    })
                .EndSubCommand()
                .BeginSubCommand("build")
                    .WithDescription("Place a species' building blocks in a row some blocks ahead (debarked logs, slab, stairs, fence, gate, log section)")
                    .WithArgs(p.Word("species"), p.OptionalFloat("ahead", 4))
                    .HandleWith(args =>
                    {
                        var plr = (IServerPlayer)args.Caller.Player;
                        var (ahead, side) = Axes(plr);
                        var at = plr.Entity.Pos.AsBlockPos.AddCopy((int)Math.Round(ahead.X * (float)args[1]), 0, (int)Math.Round(ahead.Z * (float)args[1]));
                        string sp = (string)args[0], facing = BlockFacing.HorizontalFromYaw(plr.Entity.Pos.Yaw).Code;
                        WhenLoaded(at, 10, () => Tell(plr, Build(sp, at, side, facing)));
                        return TextCommandResult.Success();
                    })
                .EndSubCommand()
                .BeginSubCommand("sapling")
                    .WithDescription("Plant saplings of species (comma-separated) in a row some blocks ahead and make them due now: "
                        + "each grows as a planted sapling does (its block's treeGen, BlockEntitySapling) within a few seconds if it is 5 °C or warmer")
                    .WithArgs(p.Word("species"), p.OptionalFloat("ahead", 16), p.OptionalInt("spacing", 12))
                    .HandleWith(args =>
                    {
                        var plr = (IServerPlayer)args.Caller.Player;
                        var (ahead, side) = Axes(plr);
                        var at = plr.Entity.Pos.AsBlockPos.AddCopy((int)Math.Round(ahead.X * (float)args[1]), 0, (int)Math.Round(ahead.Z * (float)args[1]));
                        var ids = ((string)args[0]).Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
                        int spacing = Math.Max(4, (int)args[2]);
                        WhenLoaded(at, spacing * ids.Length / 2 + 40, () => Tell(plr, PlantSaplings(plr, ids, at, side, spacing)));
                        return TextCommandResult.Success();
                    })
                .EndSubCommand()
                .BeginSubCommand("hive")
                    .WithDescription("Run vanilla's wild beehive worldgen placement on a column of logs some blocks ahead "
                        + "(e.g. game:log-grown-oak-ud: hive in the trunk; realworldassets:log-grown-douglasfir-ud: the wood's own in-log hive, BeehiveGuard)")
                    .WithArgs(p.Word("log"), p.OptionalFloat("ahead", 4))
                    .HandleWith(args =>
                    {
                        var plr = (IServerPlayer)args.Caller.Player;
                        var (ahead, _) = Axes(plr);
                        var at = plr.Entity.Pos.AsBlockPos.AddCopy((int)Math.Round(ahead.X * (float)args[1]), 0, (int)Math.Round(ahead.Z * (float)args[1]));
                        string code = (string)args[0];
                        WhenLoaded(at, 8, () => Tell(plr, Hive(code, at)));
                        return TextCommandResult.Success();
                    })
                .EndSubCommand();
        }

        /// <summary>/rwtree build: the building blocks made from a species' wood, in a row across the view.</summary>
        static string Build(string speciesId, BlockPos at, Vec3i side, string facing)
        {
            if (WoodOf(speciesId) == null) return $"{speciesId}: no roster entry, or its generator's log has no wood";
            bool alongX = side.X != 0;
            var rows = new (string code, int height)[]
            {
                ($"debarkedlog-{{wood}}-ud", 2),
                ($"debarkedlog-{{wood}}-" + (alongX ? "we" : "ns"), 1),
                ($"plankslab-{{wood}}-down-free", 1),
                ($"plankstairs-{{wood}}-up-{facing}-free", 1),
                ($"woodenfence-{{wood}}-" + (alongX ? "ew" : "ns") + "-free", 1),
                ($"woodenfencegate-{{wood}}-" + (alongX ? "n" : "w") + "-closed-left-free", 1),
                ($"logsection-placed-{{wood}}-ne-ud", 2),
            };
            var ba = sapi.World.GetBlockAccessorBulkUpdate(true, true);
            var missing = new List<string>();
            int placed = 0;
            for (int i = 0; i < rows.Length; i++)
            {
                var block = WoodBlock(speciesId, rows[i].code);
                if (block == null)
                {
                    if (!rows[i].code.StartsWith("logsection")) missing.Add(rows[i].code.Replace("{wood}", WoodOf(speciesId)?.wood));  // (only 2 x 2 trunks have sections)
                    continue;
                }
                int off = 2 * i - (rows.Length - 1);
                var g = Ground(at.AddCopy(side.X * off, 0, side.Z * off));
                Clear(g, 1, 4);
                for (int k = 1; k <= rows[i].height; k++) ba.SetBlock(block.BlockId, g.UpCopy(k));
                placed++;
            }
            ba.Commit();
            return missing.Count == 0 ? $"{speciesId}: {placed} building blocks placed" : $"{speciesId}: no block " + string.Join(", ", missing);
        }

        /// <summary>/rwtree hive: five upright logs, then BlockBeehive.TryPlaceBlockForWorldGen as vanilla's patch calls it
        /// from two blocks above their top; reports its result and the block now in the trunk (a hive in a vanilla log).</summary>
        static string Hive(string logCode, BlockPos at)
        {
            var world = sapi.World;
            var log = world.GetBlock(new AssetLocation(logCode));
            if (log == null) return $"hive: no block {logCode}";
            if (world.GetBlock(new AssetLocation("game:wildbeehive-medium")) is not Vintagestory.GameContent.BlockBeehive hive) return "hive: no block game:wildbeehive-medium";
            var g = Ground(at);
            Clear(g, 1, 10);
            for (int k = 1; k <= 5; k++) world.BlockAccessor.SetBlock(log.BlockId, g.UpCopy(k));
            string res;
            try { res = hive.TryPlaceBlockForWorldGen(world.BlockAccessor, g.UpCopy(7), BlockFacing.UP, new NormalRandom(1)) ? "placed" : "not placed"; }
            catch (Exception e) { res = "threw " + e.GetType().Name; }
            return $"hive on {logCode}: {res}; trunk block {world.BlockAccessor.GetBlock(g.UpCopy(4)).Code}";
        }

        /// <summary>/rwtree sapling: plants each species' sapling block (so its BlockEntitySapling is made), sets the
        /// entity's growth time to now, and reports a few seconds later what the entity's own tick grew.</summary>
        static string PlantSaplings(IServerPlayer plr, string[] ids, BlockPos at, Vec3i side, int spacing)
        {
            var world = sapi.World;
            var lines = new List<string>();
            var planted = new List<(string id, BlockPos ground, int saplingId)>();
            for (int i = 0; i < ids.Length; i++)
            {
                string id = ids[i];
                var block = WoodBlock(id, "sapling-{wood}-free");
                if (block == null) { lines.Add($"{id}: no sapling (" + (WoodOf(id) is { } w ? $"{w.domain}:sapling-{w.wood}-free" : "no roster entry or wood") + ")"); continue; }
                int off = (int)Math.Round((i - (ids.Length - 1) / 2.0) * spacing);
                var g = Ground(at.AddCopy(side.X * off, 0, side.Z * off));
                Clear(g, Math.Max(2, spacing / 2), 60);
                var pos = g.UpCopy();
                world.BlockAccessor.SetBlock(block.BlockId, pos);
                var be = world.BlockAccessor.GetBlockEntity(pos);
                if (be != null)
                {
                    var tree = new Vintagestory.API.Datastructures.TreeAttribute();
                    be.ToTreeAttributes(tree);
                    tree.SetInt("growthStage", 1);  // EnumTreeGrowthStage.Sapling
                    tree.SetDouble("totalHoursTillGrowth", world.Calendar.TotalHours - 1);
                    be.FromTreeAttributes(tree, world);
                    be.MarkDirty();
                }
                string gen = block.Attributes?["treeGen"].AsString();
                bool found = gen != null && world.TreeGenerators.TryGetValue(new AssetLocation(gen), out _);
                float temp = world.BlockAccessor.GetClimateAt(pos, EnumGetClimateMode.NowValues)?.Temperature ?? float.NaN;
                lines.Add($"{id}: sapling at {pos.X} {pos.Y} {pos.Z} on {world.BlockAccessor.GetBlock(g).Code}, treeGen {gen} "
                    + (found ? "found" : "NOT FOUND") + $", {temp:0} °C" + (be == null ? ", NO block entity" : ""));
                planted.Add((id, g, block.BlockId));
            }
            sapi.Event.RegisterCallback(_ =>
            {
                var res = planted.Select(t =>
                {
                    var now = world.BlockAccessor.GetBlock(t.ground.UpCopy());
                    if (now.BlockId == t.saplingId) return $"{t.id}: still a sapling";
                    return $"{t.id}: grew {Top(t.ground, Math.Max(2, spacing / 2), 60) - t.ground.Y} m";
                });
                Tell(plr, "saplings: " + string.Join(" / ", res));
            }, 7000);
            return string.Join(" / ", lines);
        }

        /// <summary>What <see cref="GrowAt"/> writes with on this thread, while a builder wants the blocks to go its own way (the zoo and
        /// the museum); null: the game's accessors.</summary>
        [ThreadStatic] public static (Func<IBulkBlockAccessor> bulk, IBlockAccessor single)? GrowWith;

        /// <summary>The generator again, for this thread alone: a TreeGen keeps the tree it grows in its fields, and the world generator
        /// may be growing one with it on its own thread.</summary>
        public static ITreeGenerator Own(ITreeGenerator gen)
        {
            if (gen is not TreeGen tg) return gen;
            owned ??= new();
            return owned.GetValue(tg, t => new TreeGen(AccessTools.Field(typeof(TreeGen), "config").GetValue(t) as TreeGenConfig, 0,
                AccessTools.Field(typeof(TreeGen), "forestFloor").GetValue(t) as ForestFloorSystem));
        }
        [ThreadStatic] static System.Runtime.CompilerServices.ConditionalWeakTable<TreeGen, TreeGen> owned;

        /// <summary>
        /// Grows one tree of a species and size class on a ground block (the tree's base goes on the block above it), as
        /// /rwtree lineup does but without clearing the trees around it, so a placer can set trees side by side (the zoo,
        /// /rw zoo). Returns null on success (topY = the highest log or leaf block of the tree), else why it did not grow.
        /// </summary>
        public static string GrowAt(string speciesId, string sizeClass, BlockPos ground, int seed, out int topY)
        {
            topY = ground.Y;
            var api = sapi;
            if (api == null) return "no server";
            var v = Variant(speciesId, sizeClass) ?? Resolve(speciesId, sizeClass, out _);   // a species without assets grows its stand-in
            if (v == null) return $"{speciesId} has no size class {sizeClass}";
            var gen = Own(Generator(v.Generator));
            if (gen == null) return $"no tree generator {v.Generator}";
            var ba = GrowWith?.bulk() ?? api.World.GetBlockAccessorBulkUpdate(true, true);
            float size = (v.MinSize + v.MaxSize) / 2f;
            gen.GrowTree(ba, ground.Copy(), new TreeGenParams { size = size, skipForestFloor = true, otherBlockChance = 1, mossGrowthChance = 0.3f }, new NormalRandom(seed));
            ba.Commit();
            if (sizeClass == "snag") SplinterSnag(ground, seed);
            else if (sizeClass != "sapling" && DeadWood.HasAfterGrowth(speciesId)) AfterGrowth(speciesId, ground, seed);
            topY = Top(ground, 13, 110);
            return null;
        }

        /// <summary>The block axes the player faces: ahead and to the side (each one of the four directions).</summary>
        static (Vec3i ahead, Vec3i side) Axes(IServerPlayer plr)
        {
            var f = BlockFacing.HorizontalFromYaw(plr.Entity.Pos.Yaw);
            var a = f.Normali;
            return (a, new Vec3i(-a.Z, 0, a.X));
        }

        static string Grow(string speciesId, string size, float scale, BlockPos at, int seed)
        {
            var v = Variant(speciesId, size);
            if (v == null) return $"{speciesId} has no size class {size}";
            float s = scale > 0 ? scale : (v.MinSize + v.MaxSize) / 2f;
            return GrowGenerator(v.Generator, s, at, seed, $"{speciesId} {size}");
        }

        static string GrowGenerator(AssetLocation code, float size, BlockPos at, int seed, string label)
        {
            var gen = Generator(code);
            if (gen == null) return $"{label}: no tree generator {code}";
            var ba = sapi.World.GetBlockAccessorBulkUpdate(true, true);
            var ground = Ground(at);
            if (ground.Y <= 2)
            {
                var read = sapi.World.BlockAccessor;
                return $"{label}: no ground found at {at.X} {at.Y} {at.Z} (terrain height {read.GetTerrainMapheightAt(at)}, "
                    + $"chunk {(read.GetChunkAtBlockPos(at) == null ? "not loaded" : "loaded")}, block there {read.GetBlock(at).Code})";
            }
            Clear(ground, 13, 100);
            gen.GrowTree(ba, ground.Copy(), new TreeGenParams { size = size, skipForestFloor = true, otherBlockChance = 1, mossGrowthChance = 0.3f }, new NormalRandom(seed));
            ba.Commit();
            if (code.Path.EndsWith("-snag")) SplinterSnag(ground, seed);
            else if (!code.Path.EndsWith("-sapling") && code.Path.LastIndexOf('-') is int dash and > 0
                     && DeadWood.HasAfterGrowth(code.Path.Substring(0, dash))) AfterGrowth(code.Path.Substring(0, dash), ground, seed);
            int top = Top(ground, 13, 110);
            // worldgen's own parameters (otherBlockChance 1): resinous conifers get resin logs (treeBlocks.otherLogBlockCode); count them
            int resin = 0;
            string firstResin = "";
            var read2 = sapi.World.BlockAccessor;
            var mp = new BlockPos(0);
            for (int dx = -13; dx <= 13; dx++)
                for (int dz = -13; dz <= 13; dz++)
                    for (int y = ground.Y; y <= top; y++)
                    {
                        mp.Set(ground.X + dx, y, ground.Z + dz);
                        if (read2.GetBlock(mp).Code?.Path.StartsWith("logresin-") == true && resin++ == 0) firstResin = $"{mp.X} {mp.Y} {mp.Z}";
                    }
            return $"{label}: {code} size {size:0.00}, {top - ground.Y} m tall at {ground.X} {ground.Y} {ground.Z}"
                + (resin > 0 ? $", {resin} resin logs (first at {firstResin})" : "");
        }

        static void Tell(IServerPlayer plr, string msg) => plr.SendMessage(GlobalConstants.GeneralChatGroup, msg, EnumChatType.CommandSuccess);

        /// <summary>Runs a when every chunk column within r blocks of at is loaded (loading them first if need be).</summary>
        static void WhenLoaded(BlockPos at, int r, Action a)
        {
            int cs = GlobalConstants.ChunkSize;
            // floor division (not / , which rounds toward zero below 0), and only chunk columns on the map: one past the
            // edge never loads, so the action would never run
            int maxX = sapi.WorldManager.MapSizeX / cs - 1, maxZ = sapi.WorldManager.MapSizeZ / cs - 1;
            int x0 = Math.Max(0, (int)Math.Floor((at.X - r) / (double)cs)), x1 = Math.Min(maxX, (int)Math.Floor((at.X + r) / (double)cs));
            int z0 = Math.Max(0, (int)Math.Floor((at.Z - r) / (double)cs)), z1 = Math.Min(maxZ, (int)Math.Floor((at.Z + r) / (double)cs));
            int pending = 0;
            for (int cx = x0; cx <= x1; cx++)
                for (int cz = z0; cz <= z1; cz++)
                    if (sapi.WorldManager.GetMapChunk(cx, cz) == null) pending++;
            if (pending == 0) { a(); return; }
            int left = pending;
            for (int cx = x0; cx <= x1; cx++)
                for (int cz = z0; cz <= z1; cz++)
                    if (sapi.WorldManager.GetMapChunk(cx, cz) == null)
                        sapi.WorldManager.LoadChunkColumnPriority(cx, cz, new ChunkLoadOptions { OnLoaded = () => { if (Interlocked.Decrement(ref left) == 0) a(); } });
        }

        static string Show(string speciesId, BlockPos at, Vec3i side)
        {
            if (WoodOf(speciesId) == null) return $"{speciesId}: no roster entry, or its generator's log has no wood";
            var rows = new (string code, int height)[]
            {
                ($"log-placed-{{wood}}-ud", 2),
                ($"log-placed-{{wood}}-" + (side.X != 0 ? "we" : "ns"), 1),
                ($"planks-{{wood}}-ud", 2),
                ($"leaves-placed-{{wood}}", 2),
                ($"leavesbranchy-placed-{{wood}}", 2),
                ($"sapling-{{wood}}-free", 1),
            };
            var ba = sapi.World.GetBlockAccessorBulkUpdate(true, true);
            var missing = new List<string>();
            for (int i = 0; i < rows.Length; i++)
            {
                var block = WoodBlock(speciesId, rows[i].code);
                if (block == null) { missing.Add(rows[i].code.Replace("{wood}", WoodOf(speciesId)?.wood)); continue; }
                int off = 2 * i - (rows.Length - 1);
                var g = Ground(at.AddCopy(side.X * off, 0, side.Z * off));
                Clear(g, 1, 4);
                for (int k = 1; k <= rows[i].height; k++) ba.SetBlock(block.BlockId, g.UpCopy(k));
            }
            ba.Commit();
            return missing.Count == 0 ? $"{speciesId}: {rows.Length} blocks placed" : $"{speciesId}: no block " + string.Join(", ", missing);
        }

        static bool IsTreeOrPlant(Block b) => b.BlockMaterial is EnumBlockMaterial.Wood or EnumBlockMaterial.Leaves or EnumBlockMaterial.Plant or EnumBlockMaterial.Snow;

        /// <summary>The ground block under a position: from the terrain height map, then down past any trees, plants or air
        /// (and up through any terrain above it), so it is the top block that is not a tree or plant.</summary>
        static BlockPos Ground(BlockPos at)
        {
            var ba = sapi.World.BlockAccessor;
            var pos = at.Copy();
            pos.Y = Math.Clamp(ba.GetTerrainMapheightAt(pos), 2, sapi.WorldManager.MapSizeY - 2);
            bool Solid(BlockPos q) { var b = ba.GetBlock(q); return b.Id != 0 && !IsTreeOrPlant(b); }
            while (pos.Y < sapi.WorldManager.MapSizeY - 2 && Solid(pos.UpCopy())) pos.Y++;
            while (pos.Y > 1 && !Solid(pos)) pos.Y--;
            return pos;
        }

        /// <summary>Removes trees and plants in a box over the ground (radius r, height h), so a grown tree stands alone.</summary>
        static void Clear(BlockPos ground, int r, int h)
        {
            var read = sapi.World.BlockAccessor;
            var ba = sapi.World.GetBlockAccessorBulkUpdate(true, true);
            var p = new BlockPos(ground.dimension);
            for (int dx = -r; dx <= r; dx++)
                for (int dz = -r; dz <= r; dz++)
                    for (int dy = -6; dy <= h; dy++)
                    {
                        p.Set(ground.X + dx, ground.Y + dy, ground.Z + dz);
                        var b = read.GetBlock(p);
                        if (b.Id != 0 && IsTreeOrPlant(b)) ba.SetBlock(0, p);
                    }
            ba.Commit();
            PruneOrphanLeaves(ground.X - r, ground.Z - r, ground.X + r, ground.Z + r, ground.Y - 6, ground.Y + h);
        }

        static void ClearBox(int x1, int z1, int x2, int z2, int y1, int y2)
        {
            var read = sapi.World.BlockAccessor;
            var ba = sapi.World.GetBlockAccessorBulkUpdate(true, true);
            var p = new BlockPos(0);
            y1 = Math.Max(1, y1); y2 = Math.Min(sapi.WorldManager.MapSizeY - 1, y2);
            for (int x = x1; x <= x2; x++)
                for (int z = z1; z <= z2; z++)
                    for (int y = y1; y <= y2; y++)
                    {
                        p.Set(x, y, z);
                        var b = read.GetBlock(p);
                        if (b.Id != 0 && IsTreeOrPlant(b)) ba.SetBlock(0, p);
                    }
            ba.Commit();
            PruneOrphanLeaves(x1, z1, x2, z2, y1, y2);
        }

        /// <summary>
        /// After a clear: a tree whose trunk stood inside the box but whose crown reached past its walls left that part of the
        /// crown hanging in the air, cut flat by the box (the floating leaf clumps in rig shots, graphics r3g). In a ring
        /// <paramref name="margin"/> blocks wide round the box, every clump of leaves (blocks of leaves material, joined at faces,
        /// edges or corners) that touches nothing else (no log, ground or other block, at a face, edge or corner) is removed.
        /// A clump that runs out of the ring is kept.
        /// </summary>
        static void PruneOrphanLeaves(int x1, int z1, int x2, int z2, int y1, int y2, int margin = 14)
        {
            var read = sapi.World.BlockAccessor;
            int X1 = x1 - margin, Z1 = z1 - margin, X2 = x2 + margin, Z2 = z2 + margin;
            y1 = Math.Max(1, y1); y2 = Math.Min(sapi.WorldManager.MapSizeY - 2, y2 + margin);
            var p = new BlockPos(0);
            var state = new Dictionary<(int, int, int), bool>();   // leaf -> visited
            bool Leaf(int x, int y, int z) { p.Set(x, y, z); var b = read.GetBlock(p); return b.Id != 0 && b.BlockMaterial == EnumBlockMaterial.Leaves; }
            bool Other(int x, int y, int z) { p.Set(x, y, z); var b = read.GetBlock(p); return b.Id != 0 && b.BlockMaterial != EnumBlockMaterial.Leaves; }
            bool InRing(int x, int z) => x >= X1 && x <= X2 && z >= Z1 && z <= Z2;
            var orphans = new List<(int, int, int)>();
            for (int x = X1; x <= X2; x++)
                for (int z = Z1; z <= Z2; z++)
                {
                    if (x >= x1 && x <= x2 && z >= z1 && z <= z2) continue;    // inside the box everything was cleared
                    for (int y = y1; y <= y2; y++)
                    {
                        if (state.ContainsKey((x, y, z)) || !Leaf(x, y, z)) continue;
                        var comp = new List<(int, int, int)>();
                        var q = new Queue<(int, int, int)>();
                        q.Enqueue((x, y, z)); state[(x, y, z)] = true;
                        bool anchored = false;
                        while (q.Count > 0 && comp.Count < 20000)
                        {
                            var (cx, cy, cz) = q.Dequeue();
                            comp.Add((cx, cy, cz));
                            for (int dx = -1; dx <= 1; dx++)
                                for (int dy = -1; dy <= 1; dy++)
                                    for (int dz = -1; dz <= 1; dz++)
                                    {
                                        if (dx == 0 && dy == 0 && dz == 0) continue;
                                        int nx = cx + dx, ny = cy + dy, nz = cz + dz;
                                        if (!InRing(nx, nz) || ny < y1 || ny > y2) { anchored = true; continue; }
                                        if (Leaf(nx, ny, nz)) { if (!state.ContainsKey((nx, ny, nz))) { state[(nx, ny, nz)] = true; q.Enqueue((nx, ny, nz)); } }
                                        else if (Other(nx, ny, nz)) anchored = true;
                                    }
                        }
                        if (q.Count > 0) anchored = true;                   // too big to judge: keep it
                        if (!anchored) orphans.AddRange(comp);
                    }
                }
            if (orphans.Count == 0) return;
            var ba = sapi.World.GetBlockAccessorBulkUpdate(true, true);
            foreach (var (x, y, z) in orphans) ba.SetBlock(0, p.Set(x, y, z));
            ba.Commit();
        }

        /// <summary>A snag's jagged top, as dead wood's worldgen makes it (DeadWood.SplinterTop).</summary>
        static void SplinterSnag(BlockPos ground, int seed)
        {
            var rnd = new System.Random(seed);
            DeadWood.SplinterTop(GrowWith?.single ?? sapi.World.BlockAccessor, ground, rnd.Next);
        }

        /// <summary>A hemlock's nodding leader or an old subalpine larch's dead spike, as worldgen makes them (DeadWood.AfterGrowth).</summary>
        static void AfterGrowth(string species, BlockPos ground, int seed)
        {
            var rnd = new System.Random(seed ^ 0x5eed);
            DeadWood.AfterGrowth(species, GrowWith?.single ?? sapi.World.BlockAccessor, ground, rnd.Next);
        }

        static int Top(BlockPos ground, int r, int h)
        {
            var read = sapi.World.BlockAccessor;
            var p = new BlockPos(ground.dimension);
            for (int dy = h; dy > 0; dy--)
                for (int dx = -r; dx <= r; dx++)
                    for (int dz = -r; dz <= r; dz++)
                    {
                        p.Set(ground.X + dx, ground.Y + dy, ground.Z + dz);
                        var b = read.GetBlock(p);
                        if (b.Id != 0 && b.BlockMaterial is EnumBlockMaterial.Wood or EnumBlockMaterial.Leaves) return ground.Y + dy;
                    }
            return ground.Y;
        }
    }
}
