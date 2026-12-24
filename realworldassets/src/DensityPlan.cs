using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using static RealWorldAssets.ModFauna;

namespace RealWorldAssets
{
    /// <summary>
    /// The wildlife density plan (user decision 2026-12-16; docs/reviews/graphics/density/PLAN.md). ONE place for every density
    /// factor, so the numbers can be tuned after a re-measurement. Everything is applied in memory, once, in Real World worlds only,
    /// at the end of <see cref="Wildlife.Apply"/> (after the climate edits, our rows, the mods' rows and the shut-outs), to every
    /// land species that can spawn: vanilla's allowed species, our own, and the supported mods'.
    /// <list type="number">
    /// <item><b>Species factor</b> m = size class x guild x the row's own factor. Worldgen TriesPerChunk and runtime Chance are
    /// multiplied by m x <see cref="K"/> x <see cref="TierMax"/>; the runtime MaxQuantity of each code by m (rounded, at least 1).</item>
    /// <item><b>Habitat tier</b> by position: every spawn try of a scaled species (OnTrySpawnEntity, worldgen and runtime alike, for
    /// vanilla species too) is kept with probability tierWeight / <see cref="TierMax"/>. Rich lowland keeps all, typical land keeps
    /// 1/<see cref="TierMax"/> x 1.0, dry land keeps 0.8/<see cref="TierMax"/>, alpine land 0.85 (elk and deer 1.3, marmots and pika 0.55). So expected density = m x K x tierWeight.
    /// The decision is made once per herd (a hash of the herd id), so herds are not split.</item>
    /// <item><b>Ranges</b> of mountain goat and bighorn (real populations only, <see cref="Ranges"/>); a try outside is refused.</item>
    /// <item><b>Feral chickens</b>: vanilla's chicken back at <see cref="ChickenShare"/> of its density on mild, low, open valley
    /// farmland only (<see cref="ChickenRange"/>).</item>
    /// <item><b>Mod niches</b> capped so that a mod's species do not stack on ours (<see cref="NicheCaps"/>).</item>
    /// </list>
    /// Fish, birds, seals, whales, sea otters and sea turtles are not touched.
    /// </summary>
    public static class DensityPlan
    {
        // ------------------------------------------------------------------ the factors (tune here)

        /// <summary>Size-class factors (user decision 2026-12-16).</summary>
        public const double Small = 0.58, Medium = 1.0, Large = 0.65;
        /// <summary>The dry/open guild (STATIC.md section 6): species whose worldgen tries covered the steppe and desert 3x to 30x vanilla.</summary>
        public const double DryGuild = 0.45;
        /// <summary>Global calibration so that typical forest and foothills land at about 1.25x vanilla (measured Alsea after the class factors: 1.05x).</summary>
        public const double K = 1.0;
        /// <summary>Habitat tier weights relative to typical land (typical x K = 1.25x vanilla): rich lowland, typical, harsh (high desert, alpine; = vanilla level).</summary>
        public const double TierRich = 1.2, TierTypical = 1.0, TierHarsh = 0.8, TierAlpine = 0.85;
        /// <summary>Alpine and subalpine (above HarshM or under HarshTemp, not dry): no harsh discount, and the natives that use the high country in summer get an extra weight (vanilla's exotic goats are shut out there).</summary>
        public const double AlpineLarge = 1.3, AlpineSmall = 0.55;
        public const double TierMax = AlpineLarge;   // the largest weight any species can get: tries are inflated by it, tries outside are discarded
        /// <summary>Tier thresholds: rich = at most this many real metres above the sea, rain from RichRain and temperature from RichTemp;
        /// harsh = dry (rain below HarshRain); alpine = above HarshM or under HarshTemp. Climate is the worldgen annual mean.</summary>
        public const double RichM = 300, HarshM = 1500;
        public const float RichRain = 0.30f, RichTemp = 7f, HarshRain = 0.22f, HarshTemp = 3f;
        /// <summary>Feral chickens: share of vanilla's chicken density, and the farmland they may live on.</summary>
        public const double ChickenShare = 0.10, ChickenMaxM = 300, ChickenMinTemp = 9, ChickenMaxForest = 0.45;
        /// <summary>Extra factor inside their real range for the two species whose range is now tight (alpine and Sierra food back to about vanilla).</summary>
        /// <summary>Marmots need at least this much rain (no yellow-bellied marmots on open sagebrush flats).</summary>
        public const float MarmotMinRain = 0.30f;
        public const double MountainGoatInRange = 0.8, BighornInRange = 1.5;

        enum Size { Small, Medium, Large }

        sealed class Rule
        {
            public string Prefix;      // path prefix (or, for mods, a token contained in the path)
            public string Domain;      // null: vanilla and ours
            public Size Size;
            public bool Dry;
            public double Mul = 1;     // multiplies the class factor
            public double Alpine = 0;  // absolute tier weight in the alpine tier (0: TierAlpine x AlpineScale)
            public double AlpineScale = 1;  // 0 removes the species from the alpine tier
            public float MinRain;      // spawn only where the worldgen rain is at least this (marmots: not on open steppe)
            public string Niche;       // mods: the niche capped against ours
            public Box[] Range;        // real range (a try outside is refused)
            public (Box box, double w)[] Weighted;   // ranges with a share each (feral pigs: widest in California, patchy in Oregon); a try outside all is refused
            public double ColdestMax = double.NaN;   // moose: the coldest month must be at or below this (cold, snowy winters)
            public double MaxM = double.PositiveInfinity;   // no spawn above this height above the sea (feral goats and horses: the alpine tier is no place for them)
            public double MinLat;                    // and the spot at or north of this latitude
        }

        static Rule R(string p, Size s, bool dry = false, double mul = 1, Box[] range = null) => new Rule { Prefix = p, Size = s, Dry = dry, Mul = mul, Range = range };
        static Rule A(Rule r, double alpine) { r.Alpine = alpine; return r; }
        static Rule S(Rule r, double alpineScale) { r.AlpineScale = alpineScale; return r; }
        static Rule W(Rule r, params (Box, double)[] w) { r.Weighted = w; return r; }
        static Rule Hi(Rule r, double maxM) { r.MaxM = maxM; return r; }
        static Rule Rn(Rule r, float minRain) { r.MinRain = minRain; return r; }
        static Rule Cold(Rule r, double coldestMax, double minLat) { r.ColdestMax = coldestMax; r.MinLat = minLat; return r; }
        static Rule M(string dom, string tok, Size s, string niche = null, bool dry = false) => new Rule { Domain = dom, Prefix = tok, Size = s, Dry = dry, Niche = niche };

        // Real ranges (user, 2026-12-16): mountain goat in the Washington Cascades and Olympics, NE Oregon (Wallowas, Elkhorns) and
        // the small reintroduced band at Mount Jefferson; bighorn: Sierra Nevada crest, southern California ranges, Hart Mountain and
        // Steens (SE Oregon), Hells Canyon and the Wallowas. Nothing else.
        static readonly Box[] GoatRange =
        {
            B(47.35, 48.20, -124.10, -123.10),   // Olympics
            B(45.90, 49.00, -122.40, -120.60),   // Washington Cascades (Mount Adams to the Canadian line)
            B(44.95, 45.55, -117.90, -116.95),   // Wallowas
            B(44.55, 45.00, -118.65, -117.95),   // Elkhorns
            B(44.50, 44.85, -122.05, -121.55),   // Mount Jefferson (reintroduced)
        };
        static readonly Box[] BighornRange =
        {
            B(36.30, 38.60, -119.50, -118.10),   // Sierra Nevada crest
            B(32.60, 35.60, -118.20, -114.40),   // desert bighorn, southern California ranges (Peninsular, San Gabriel, San Bernardino, Mojave edge)
            B(41.90, 43.10, -120.30, -118.10),   // California bighorn: Hart Mountain, Steens
            B(44.80, 46.00, -117.60, -116.40),   // Rocky Mountain bighorn: Hells Canyon, Wallowas
        };
        /// <summary>Where feral chickens may live: the Willamette, Umpqua and Rogue valleys and California's Central Valley.</summary>
        static readonly Box[] ChickenRange =
        {
            B(43.55, 45.75, -123.65, -122.50),   // Willamette Valley
            B(42.95, 43.70, -123.65, -123.00),   // Umpqua
            B(42.20, 42.70, -123.30, -122.50),   // Rogue
            B(35.00, 40.60, -122.60, -118.80),   // Central Valley
        };

        /// <summary>Moose live where winters are cold and snowy: the coldest month at or below this, and north of the Oregon Cascades and the Sierra
        /// (annual means alone put moose in the Sierra's high country, which has none). Checked: NE Washington (Selkirks, Okanogan) and the Wallowas and
        /// Blues, with half-ranges of 11 to 13 C, come out at -5 to -7; the Oregon Cascades and Coast Range, 8 to 9 C, at -2 to -4.</summary>
        /// <summary>Feral pigs at about half of vanilla's 32 to 42 a square kilometre where they occur (they ran 58 to 134 in the Willamette): the class factor
        /// times this, then a share by region (California 1, SW Oregon 0.6, the Willamette and west Oregon valleys 0.3).</summary>
        const double PigMul = 0.28;

        /// <summary>Feral goats (angora, valais) and wild horses ran 35-45 + 14-16 and 16-21 a square kilometre at Fort Rock (round 7); real ones are rare and
        /// patchy (goats in rugged canyon and rimrock, horses in a few scattered herds). A third and a half of the class factor, and none above
        /// <see cref="FeralMaxM"/> above the sea. GoatMul 0 shuts the feral goats out altogether (the user may decide that).</summary>
        const double GoatMul = 0.2 / Medium, HorseMul = 0.5;
        const double FeralMaxM = 1500;

        const double MooseColdestMonth = -4.5, MooseMinLat = 44.5;

        static readonly Rule[] Rules =
        {
            // small x0.58
            S(R("raccoon-", Size.Small, false, 0.75), 0), S(R("fox-red-", Size.Small, false, 0.6), 0.5), R("cottontail-brush-", Size.Small), R("snowshoehare-", Size.Small),
            R("skunk-", Size.Small), R("opossum-", Size.Small), R("mountainbeaver-", Size.Small, false, 0.5), R("pondturtle-", Size.Small),
            // the alpine small animals are no longer in the dry guild: they live above the trees, and lift alpine food
            Rn(A(R("marmot-", Size.Small), AlpineSmall), MarmotMinRain), A(R("pika-", Size.Small), AlpineSmall),
            // small, dry/open guild
            R("hare-jackblack-", Size.Small, true), R("cottontail-desert-", Size.Small, true), R("cottontail-mountain-", Size.Small, true),
            R("groundsquirrel-", Size.Small, true, 0.5), R("deserttortoise-", Size.Small, true), R("fencelizard-", Size.Small, true),
            R("hornedlizard-", Size.Small, true), R("rattlesnake-", Size.Small, true),
            R("desertiguana-", Size.Small, true), R("chuckwalla-", Size.Small, true), R("alligatorlizard-", Size.Small, false, 0.6),
            // fauna round 2: a badger holds a square kilometre alone, a ringtail hides by day, the squirrel is the forest's common one
            R("badger-", Size.Medium, true, 0.5), R("ringtail-", Size.Small, false, 0.5), R("douglassquirrel-", Size.Small),
            R("flyingsquirrel-", Size.Small, false, 0.6), R("porcupine-", Size.Medium, false, 0.5), R("kangaroorat-", Size.Small, true),
            // the snakes: seldom seen, as the rattlesnakes
            R("gophersnake-", Size.Small, true, 0.5), R("gartersnake-", Size.Small, false, 0.4), R("kingsnake-", Size.Small, true, 0.35), R("rosyboa-", Size.Small, true, 0.4),
            // medium x1.0 (wolf x0.5 in all: 50 per km2 measured against vanilla's 35)
            W(R("pig-eurasian-", Size.Medium, false, PigMul), (B(32.0, 42.0, -124.6, -114.0), 1.0), (B(42.0, 43.6, -124.2, -121.5), 0.3), (B(43.6, 46.3, -123.9, -122.2), 0.08)), R("wolf-eurasian-", Size.Medium, false, 0.5 / Medium), R("cougar-", Size.Medium), R("beaver-", Size.Medium),
            R("riverotter-", Size.Medium), R("fisher-", Size.Medium), R("marten-", Size.Medium), R("wolverine-", Size.Medium),
            Hi(R("goat-angora-", Size.Medium, true, GoatMul), FeralMaxM), Hi(R("goat-valais-", Size.Medium, true, GoatMul), FeralMaxM),
            R("goat-mountain-", Size.Medium, false, MountainGoatInRange, GoatRange),
            // large x0.65
            A(R("deer-elk-", Size.Large), AlpineLarge), A(R("deer-whitetail-", Size.Large), AlpineLarge), Cold(R("deer-moose-", Size.Large), MooseColdestMonth, MooseMinLat), R("bear-black-", Size.Large), R("bear-brown-", Size.Large),
            R("sheep-bighorn-", Size.Large, false, BighornInRange, BighornRange),
            R("pronghorn-", Size.Large, true, 2), Hi(R("horse-", Size.Large, true, HorseMul), FeralMaxM), Hi(R("burro-", Size.Large, true), FeralMaxM),
            // supported mods (domain, token): the same classes, niche-capped
            M("capreolinae", "odocoileus", Size.Large, "deer"), Cold(M("capreolinae", "alces", Size.Large, "moose"), MooseColdestMonth, MooseMinLat),
            M("caninae", "canis-lupus", Size.Medium, "canid"), M("caninae", "canis-latrans", Size.Medium, "canid"),
            M("caninae", "vulpes-macrotis", Size.Small, "canid", true), M("caninae", "vulpes", Size.Small, "canid"), M("caninae", "urocyon", Size.Small, "canid"),
            M("felinae", "lynx", Size.Medium, "felid"),
            M("ensatinas", "", Size.Small), M("pacificnewts", "", Size.Small), M("pondfrogsiii", "", Size.Small),
            M("bandedgeckos", "", Size.Small, null, true),
            M("thecritterpack", "squirrel", Size.Small), M("thecritterpack", "chipmunk", Size.Small), M("thecritterpack", "fieldmus", Size.Small),
            M("thecritterpack", "crab", Size.Small), M("thecritterpack", "snail", Size.Small), M("thecritterpack", "isopod", Size.Small),
        };

        /// <summary>Niche ceilings in animals per chunk (tries x herd) after the factors: the most that all mod species of a niche together may add.
        /// They equal our own target for the niche (deer: vanilla whitetail 0.006 x 2.78 x large 2.0; moose 0.003 x 2 x 2.0; canids: wolf
        /// 0.07 x 2.01 x 0.7 plus fox 0.075 x 2 x 0.65; felids: cougar 0.0085 x 0.9). FotSA's own tries are far below (STATIC item 11), so
        /// this guard does not cut today; it keeps a future module update from stacking.</summary>
        static readonly Dictionary<string, double> NicheCaps = new Dictionary<string, double>
        { ["deer"] = 0.021, ["moose"] = 0.008, ["canid"] = 0.14, ["felid"] = 0.0077 };

        // ------------------------------------------------------------------ state

        sealed class Scaled
        {
            public double Factor;
            public Rule Rule;
            // the species' own annual-mean temperature limits, taken from its spawn conditions (the engine's check is then opened and ours
            // reads the real, lapse-adjusted temperature at the spawn spot: the engine compares a sea-level-equivalent one, 2026-12-16).
            // One per entity type, not per rule: a rule covers several species (a sidewinder is not a northern Pacific rattlesnake)
            public float MinT = float.NegativeInfinity, MaxT = float.PositiveInfinity;
            public bool TempSet;
            /// <summary>Widens the limits to take in another type's (young that come along with several kinds of adult).</summary>
            public void Take(Scaled o)
            {
                if (!o.TempSet) return;
                MinT = TempSet ? Math.Min(MinT, o.MinT) : o.MinT;
                MaxT = TempSet ? Math.Max(MaxT, o.MaxT) : o.MaxT;
                TempSet = true;
            }
        }
        static readonly Dictionary<AssetLocation, Scaled> scaled = new Dictionary<AssetLocation, Scaled>();
        static readonly HashSet<AssetLocation> chickens = new HashSet<AssetLocation>();
        static ICoreServerAPI hooked, sapi;
        static Land.Geo model;
        static int seaLevel;

        /// <summary>Lets go of the server and the terrain model when the world closes, so they can be collected.</summary>
        internal static void Release()
        {
            scaled.Clear(); chickens.Clear();
            sapi = null; hooked = null; model = null;
            ResetCounts();
        }

        static double ClassFactor(Size s) => s == Size.Small ? Small : s == Size.Medium ? Medium : Large;

        static Rule Find(EntityProperties t)
        {
            string path = t.Code?.Path, dom = t.Code?.Domain;
            if (path == null) return null;
            foreach (var r in Rules)
            {
                if (r.Domain == null) { if (dom != "game" && dom != "survival" && dom != "realworldassets") continue; if (path.StartsWith(r.Prefix)) return r; }
                else if (dom == r.Domain && (r.Prefix.Length == 0 || path.Contains(r.Prefix))) return r;
            }
            return null;
        }

        /// <summary>The 10-percent-ish reporting line per rule is in PLAN.md; this returns how many entity types were changed.</summary>
        public static int Apply(ICoreServerAPI api, Land land)
        {
            sapi = api; seaLevel = land.Sea;
            model = land.Model;
            scaled.Clear(); chickens.Clear();
            ResetCounts();
            int n = 0;
            var nicheSum = new Dictionary<string, double>();
            var nicheTypes = new List<(EntityProperties t, double animals, string niche)>();
            var limits = new SortedDictionary<string, List<string>>(StringComparer.Ordinal);   // for the log: the types with each rule's limits
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                var sc = type.Server?.SpawnConditions;
                if (type.Code == null) continue;
                string path = type.Code.Path;
                if ((type.Code.Domain == "game" || type.Code.Domain == "survival") && path.StartsWith("chicken-"))
                {
                    // feral chickens: rare, only on mild open valley farmland (the handler checks where). Hens and chicks have no spawn
                    // conditions of their own but come through the same handler as companions, so they are checked too
                    chickens.Add(type.Code);
                    if (sc == null || (sc.Worldgen == null && sc.Runtime == null)) continue;
                    if (sc.Worldgen != null) sc.Worldgen.TriesPerChunk = NatFloat.createUniform((float)(sc.Worldgen.TriesPerChunk.avg * ChickenShare), (float)(sc.Worldgen.TriesPerChunk.var * ChickenShare));
                    if (sc.Runtime != null) sc.Runtime.Chance = (float)(sc.Runtime.Chance * ChickenShare);
                    n += Wildlife.Edit(sc, c => c.MaxForest = (float)ChickenMaxForest);
                    if (sc.Worldgen != null) sc.Worldgen.MinTemp = (float)ChickenMinTemp;   // the annual mean (the runtime spawner reads today's temperature: left)
                    n++;
                    continue;
                }
                Rule r = Find(type);
                if (r == null) continue;
                if (r.Domain != null && !ModFauna.IsAllowed(type.Code)) continue;   // shut-out mod types stay at zero
                // young and mates without spawn conditions (lambs, kids) come along as companions and pass through the handler one by one:
                // they get the adults' rule (range, tier), or a herd whose leader was refused would spawn as young only
                if (sc == null || (sc.Worldgen == null && sc.Runtime == null)) { scaled[type.Code] = new Scaled { Factor = 0, Rule = r }; continue; }
                double f = ClassFactor(r.Size) * (r.Dry ? DryGuild : 1) * r.Mul;
                double scale = f * K * TierMax;
                var entry = new Scaled { Factor = f, Rule = r };
                OpenTemperature(sc, entry);
                if (entry.TempSet)
                {
                    string key = FormattableString.Invariant($"{(r.Domain != null ? r.Domain + ":" : "")}{r.Prefix}: {entry.MinT} to {entry.MaxT} C");
                    if (!limits.TryGetValue(key, out var types)) limits[key] = types = new List<string>();
                    types.Add(path);
                }
                if (sc.Worldgen != null)
                {
                    var t = sc.Worldgen.TriesPerChunk;
                    sc.Worldgen.TriesPerChunk = NatFloat.createUniform((float)(t.avg * scale), (float)(t.var * scale));
                    if (r.Niche != null) nicheTypes.Add((type, t.avg * f * (sc.Worldgen.HerdSize?.avg ?? 1), r.Niche));
                }
                if (sc.Runtime != null)
                {
                    sc.Runtime.Chance = (float)(sc.Runtime.Chance * scale);
                    if (sc.Runtime.MaxQuantity > 0) sc.Runtime.MaxQuantity = Math.Max(1, (int)Math.Round(sc.Runtime.MaxQuantity * f));
                }
                if (WantsUnderstory(r, path)) n += DeerCells(sc);
                scaled[type.Code] = entry;
                n++;
            }
            foreach (var kv in limits) api.Logger.Notification("Real World: temperature limits (annual mean at the spot) of {0} ({1})", kv.Key, string.Join(", ", kv.Value));
            ShareTemperature(api);
            // niche caps for the mods
            foreach (var x in nicheTypes) nicheSum[x.niche] = nicheSum.GetValueOrDefault(x.niche) + x.animals;
            foreach (var kv in nicheSum)
            {
                if (!NicheCaps.TryGetValue(kv.Key, out double cap) || kv.Value <= cap) continue;
                double s = cap / kv.Value;
                foreach (var x in nicheTypes)
                {
                    if (x.niche != kv.Key) continue;
                    var sc = x.t.Server.SpawnConditions;
                    if (sc.Worldgen != null) { var t = sc.Worldgen.TriesPerChunk; sc.Worldgen.TriesPerChunk = NatFloat.createUniform((float)(t.avg * s), (float)(t.var * s)); }
                    if (sc.Runtime != null) sc.Runtime.Chance = (float)(sc.Runtime.Chance * s);
                }
                api.Logger.Notification("Real World: density niche '{0}' of the animal mods capped to {1:0.##} of their rows", kv.Key, s);
            }
            if ((scaled.Count > 0 || chickens.Count > 0) && !ReferenceEquals(hooked, api)) { api.Event.OnTrySpawnEntity += OnTry; hooked = api; }
            api.Logger.Notification("Real World: density plan applied to {0} entity types, {1} feral chicken types", scaled.Count, chickens.Count);
            return n;
        }

        /// <summary>Deer and elk may spawn in vanilla's cells (air, tallgrass, flower) only; a Coast Range forest floor is ferns, shrubs and tall plants, none of
        /// which are in the list, so they found no cell there (the Alsea had no deer or elk in rounds 3 to 5). Our understory families and vanilla's ferns are added.</summary>
        /// <summary>Takes the species' temperature limits for our own check and opens the engine's. Worldgen reads the annual mean at a fixed nine blocks
        /// of altitude and the runtime spawner a sea-level-equivalent one (both un-lapsed here), so at Fort Rock (7.1 C) a burro limit of 12 to 28 was met
        /// and a horse limit of 4 to 14 missed. Runtime limits that differ from worldgen's (an activity band: reptiles) stay.</summary>
        static void OpenTemperature(SpawnConditions sc, Scaled s)
        {
            var w = sc.Worldgen; var rt = sc.Runtime;
            if (w != null || rt != null)
            {
                s.MinT = w != null ? w.MinTemp : rt.MinTemp; s.MaxT = w != null ? w.MaxTemp : rt.MaxTemp; s.TempSet = true;
            }
            bool same = w != null && rt != null && rt.MinTemp == w.MinTemp && rt.MaxTemp == w.MaxTemp;
            if (w != null) { w.MinTemp = -100; w.MaxTemp = 100; }
            if (rt != null && (same || w == null)) { rt.MinTemp = -100; rt.MaxTemp = 100; }
        }

        /// <summary>The types without spawn conditions of their own (young, mates) get the limits of the types they come along with, or,
        /// when none names them, the widest of their rule's.</summary>
        static void ShareTemperature(ICoreServerAPI api)
        {
            var byRule = new Dictionary<Rule, Scaled>();
            foreach (var s in scaled.Values)
            {
                if (!s.TempSet) continue;
                if (!byRule.TryGetValue(s.Rule, out var all)) byRule[s.Rule] = all = new Scaled();
                all.Take(s);
            }
            var own = new HashSet<AssetLocation>();
            foreach (var kv in scaled) if (kv.Value.TempSet) own.Add(kv.Key);
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                if (type.Code == null || !own.Contains(type.Code)) continue;
                var sc = type.Server?.SpawnConditions;
                foreach (BaseSpawnConditions b in new BaseSpawnConditions[] { sc?.Worldgen, sc?.Runtime })
                    foreach (var c in b?.Companions ?? Array.Empty<AssetLocation>())
                        if (c != null && !own.Contains(c) && scaled.TryGetValue(c, out var mate)) mate.Take(scaled[type.Code]);
            }
            foreach (var s in scaled.Values) if (!s.TempSet && byRule.TryGetValue(s.Rule, out var all)) s.Take(all);
        }

        /// <summary>Species that move through understory and found no cell in a forest floor of ferns and shrubs: deer, elk, the bears, the wolf, the mod deer, the reptiles of shrubland.</summary>
        static bool WantsUnderstory(Rule r, string path) =>
            r.Domain == null ? (path.StartsWith("deer-elk-") || path.StartsWith("deer-whitetail-") || path.StartsWith("bear-black-") || path.StartsWith("bear-brown-") || path.StartsWith("wolf-eurasian-"))
                             : (r.Domain == "capreolinae" && r.Prefix == "odocoileus");

        static int DeerCells(SpawnConditions sc)
        {
            string[] ours = { "fern-*", "shrub-*", "tallplant-*", "fruitingbush-*", "heather-*" };
            bool changed = false;
            foreach (BaseSpawnConditions b in new BaseSpawnConditions[] { sc.Worldgen, sc.Runtime })
            {
                if (b?.InsideBlockCodes == null) continue;
                var codes = new List<AssetLocation>(b.InsideBlockCodes);
                void Add(AssetLocation l) { if (!codes.Exists(x => x.Equals(l))) { codes.Add(l); changed = true; } }
                Add(new AssetLocation("game", "fern-*"));
                foreach (string o in ours) Add(new AssetLocation("realworldassets", o));
                b.InsideBlockCodes = codes.ToArray();
            }
            return changed ? 1 : 0;
        }

        // ------------------------------------------------------------------ per try

        internal static double Uniform(long herdId)
        {
            if (herdId == 0) return Random.Shared.NextDouble();
            ulong h = (ulong)herdId * 0x9E3779B97F4A7C15UL; h ^= h >> 29; h *= 0xBF58476D1CE4E5B9UL; h ^= h >> 32;
            return (h >> 11) / (double)(1UL << 53);
        }

        static bool InBoxes(Box[] boxes, double lat, double lon)
        {
            foreach (var b in boxes) if (b.Has(lat, lon)) return true;
            return false;
        }

        /// <summary>Tier weight at a position (relative to typical land): rich lowland, typical, harsh. Falls back to typical if the climate is unreadable.</summary>
        static double TierAt(IBlockAccessor ba, Vec3d pos, Scaled s, string code, out bool rainOk)
        {
            var rule = s.Rule;
            rainOk = true;
            double m = pos.Y - seaLevel;
            try
            {
                var c = ba.GetClimateAt(new BlockPos((int)pos.X, (int)pos.Y, (int)pos.Z), EnumGetClimateMode.WorldGenValues);
                if (c == null) { System.Threading.Interlocked.Increment(ref climateUnreadable); return TierTypical; }
                double rain = c.WorldgenRainfall, temp = c.WorldGenTemperature;
                if (rain < rule.MinRain) rainOk = false;
                if (s.TempSet && (temp < s.MinT || temp > s.MaxT)) { rainOk = false; Note(tempRefusedBy, code); }
                if (rainOk && !double.IsNaN(rule.ColdestMax) && !ColdWinter(rule, ba, pos, temp)) { rainOk = false; Note(tempRefusedBy, code); }
                if (rain < HarshRain) return TierHarsh;
                if (m > HarshM || temp < HarshTemp) return rule.Alpine > 0 ? rule.Alpine : TierAlpine * rule.AlpineScale;
                if (m <= RichM && rain >= RichRain && temp >= RichTemp) return TierRich;
            }
            catch (Exception) { }
            return TierTypical;
        }

        static bool OnTry(IBlockAccessor ba, ref EntityProperties properties, Vec3d pos, long herdId)
        {
            if (properties?.Code == null || pos == null) return true;
            if (chickens.Contains(properties.Code)) return ChickenOk(ba, pos);
            if (!scaled.TryGetValue(properties.Code, out var s)) return true;
            if (s.Rule.Range != null && model != null)
            {
                model.ToGeo(pos.X, pos.Z, out double lat, out double lon);
                if (!InBoxes(s.Rule.Range, lat, lon)) { System.Threading.Interlocked.Increment(ref rangeRefused); return false; }
            }
            if (s.Rule.MaxM < double.PositiveInfinity && pos.Y - seaLevel > s.Rule.MaxM) { System.Threading.Interlocked.Increment(ref rangeRefused); return false; }
            double share = 1;
            if (s.Rule.Weighted != null && model != null)
            {
                model.ToGeo(pos.X, pos.Z, out double lat, out double lon);
                share = -1;
                foreach (var (box, bw) in s.Rule.Weighted) if (box.Has(lat, lon)) { share = bw; break; }
                if (share < 0) { System.Threading.Interlocked.Increment(ref rangeRefused); return false; }
            }
            double w = TierAt(ba, pos, s, properties.Code.Path, out bool rainOk) * share;
            System.Threading.Interlocked.Increment(ref tierTries);
            bool keep = rainOk && Uniform(herdId) < w / TierMax;
            if (keep) System.Threading.Interlocked.Increment(ref tierKept);
            return keep;
        }

        static readonly System.Collections.Concurrent.ConcurrentDictionary<string, int> tempRefusedBy = new System.Collections.Concurrent.ConcurrentDictionary<string, int>();
        static void Note(System.Collections.Concurrent.ConcurrentDictionary<string, int> d, string code) { if (code != null) d.AddOrUpdate(code, 1, (k, v) => v + 1); }

        /// <summary>Moose: cold, snowy winters (the coldest month, from the annual mean less the half-range of the year's swing), in the north.</summary>
        static bool ColdWinter(Rule rule, IBlockAccessor ba, Vec3d pos, double annual)
        {
            try
            {
                if (model == null || sapi == null) return false;
                model.ToGeo(pos.X, pos.Z, out double lat, out double lon);
                if (lat < rule.MinLat) return false;
                double half = Land.Of(sapi).HalfRangeAt(ba, (int)pos.X, (int)pos.Z);
                if (double.IsNaN(half)) return false;
                return annual - half <= rule.ColdestMax;
            }
            catch (Exception) { return false; }
        }

        static long chickenSeen, chickenBox, chickenElev, chickenClimate, chickenOkN, climateUnreadable, tierTries, tierKept, rangeRefused;

        /// <summary>The counts /rw wildlife reports start at zero with each world (single player keeps statics into the next one).</summary>
        static void ResetCounts()
        {
            chickenSeen = chickenBox = chickenElev = chickenClimate = chickenOkN = climateUnreadable = tierTries = tierKept = rangeRefused = 0;
            tempRefusedBy.Clear();
        }

        static bool ChickenOk(IBlockAccessor ba, Vec3d pos)
        {
            System.Threading.Interlocked.Increment(ref chickenSeen);
            if (model == null || pos.Y - seaLevel > ChickenMaxM) { System.Threading.Interlocked.Increment(ref chickenElev); return false; }
            model.ToGeo(pos.X, pos.Z, out double lat, out double lon);
            if (!InBoxes(ChickenRange, lat, lon)) { System.Threading.Interlocked.Increment(ref chickenBox); return false; }
            // the spawner already tested forest (<= ChickenMaxForest, edited into the conditions), rain and shrubs from the same maps; the
            // annual mean temperature is tested here only when the climate can be read (the world-gen block accessor may not give it:
            // an unreadable climate must not veto every chicken, as it did in rounds 2 and 3)
            try
            {
                var c = ba.GetClimateAt(new BlockPos((int)pos.X, (int)pos.Y, (int)pos.Z), EnumGetClimateMode.WorldGenValues);
                if (c == null) System.Threading.Interlocked.Increment(ref climateUnreadable);
                else if (c.WorldGenTemperature < ChickenMinTemp) { System.Threading.Interlocked.Increment(ref chickenClimate); return false; }
            }
            catch (Exception) { System.Threading.Interlocked.Increment(ref climateUnreadable); }
            System.Threading.Interlocked.Increment(ref chickenOkN);
            return true;
        }

        static string TempRefusedText()
        {
            var parts = new List<string>();
            foreach (var kv in tempRefusedBy) parts.Add(kv.Key + " " + kv.Value);
            parts.Sort();
            return parts.Count == 0 ? "0" : string.Join(", ", parts);
        }

        /// <summary>For /rw wildlife: how the plan's try handler has decided since the world loaded (a check that feral chickens reach it and why they pass or not).</summary>
        public static string Summary() =>
            $"density plan: tries seen by the tier filter {tierTries}, kept {tierKept}, refused by range {rangeRefused}, by temperature (annual mean at the spot, moose: winter) {TempRefusedText()}; climate unreadable {climateUnreadable}; " +
            $"feral chicken tries seen {chickenSeen}: out (too high {chickenElev}, outside the valley boxes {chickenBox}, too cold {chickenClimate}), allowed {chickenOkN}; " +
            $"{chickens.Count} chicken types, {scaled.Count} scaled types";
    }
}
