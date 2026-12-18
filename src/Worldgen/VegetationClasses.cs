using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// The vegetation class table (assets/realworld/config/vegetation-classes.json, docs/VEGETATION.md "Classes") as the
    /// placer uses it: per class its age, tree and shrub density, tree mix and understory mix, and the figures the placer
    /// works out from them (stems per chunk, the size-class weights, the understory weights for <see cref="UnderstoryPass"/>).
    /// The tuning constants are here, at the top (docs/VEGETATION.md "Placement").
    /// </summary>
    public sealed class VegetationClasses
    {
        // ------------------------------------------------------------------ tuning

        /// <summary>Trees placed per hectare for each density point when a class has no treesPerHa (the table's design scale).</summary>
        public const double TreesPerHaPerPoint = 2.0;

        /// <summary>
        /// Stems per age, as a share of the class's treesPerHa: old forest has fewer, far bigger trees (and the gaps between
        /// them), young forest the full count of thin ones.
        /// </summary>
        public static readonly Dictionary<string, double> StemShare = new()
        {
            ["young"] = 1.0, ["mature"] = 0.8, ["old"] = 0.55, ["none"] = 1.0,
        };

        /// <summary>The size classes grown in a class of each age (weights young / mature / old).</summary>
        public static readonly Dictionary<string, (double young, double mature, double old)> SizeWeights = new()
        {
            ["young"] = (75, 25, 0),
            ["mature"] = (20, 65, 15),
            ["old"] = (15, 35, 50),
            ["none"] = (60, 40, 0),
        };

        /// <summary>
        /// How patchy the canopy is, per age: the amplitude of a noise (about 40 blocks across) that scales the local tree
        /// density between 0 and 2. Old forest has real gaps; young stands are even.
        /// </summary>
        public static readonly Dictionary<string, double> GapAmplitude = new()
        {
            ["young"] = 0.3, ["mature"] = 0.55, ["old"] = 0.95, ["none"] = 0.6,
        };

        /// <summary>
        /// Understory: a plant's weight in <see cref="UnderstoryPass.MixAt"/> is its share in the class × this × the class's
        /// shrubDensity / <see cref="ShrubReference"/>, so a plant with an even share (one of five) in a typical westside
        /// forest (shrub 150) is placed at its patch's own chance.
        /// </summary>
        public const double UnderstoryShareScale = 5.0, ShrubReference = 150.0, MaxUnderstoryWeight = 3.0;

        // ------------------------------------------------------------------ the table

        public sealed class VegClass
        {
            public int Id;
            public string Key, Name, Age;
            /// <summary>For an old-growth variant, the key of the class it is the variant of (the fire layer swaps back to it).</summary>
            public string OldVariantOf;
            /// <summary>The class <see cref="OldVariantOf"/> names (null if it names none the table has), found once when the table is read.</summary>
            public VegClass NonOld;
            public int TreeDensity, ShrubDensity;
            public double TreesPerHa;
            /// <summary>Species ids and their cumulative weights (0..1], for a weighted pick.</summary>
            public string[] Trees = Array.Empty<string>();
            public double[] TreeCumulative = Array.Empty<double>();
            public Dictionary<string, double> TreeWeights = new();
            public Dictionary<string, double> Understory = new();
            /// <summary>Trees aimed for in a 32 × 32 chunk (before the gap noise).</summary>
            public double StemsPerChunk;
            /// <summary>The plant weights handed to UnderstoryPass (species id → chance multiplier).</summary>
            public IReadOnlyDictionary<string, double> Mix;
            public bool HasTrees => Trees.Length > 0 && StemsPerChunk > 0;

            public string PickTree(IRandom rnd)
            {
                if (Trees.Length == 0) return null;
                double r = rnd.NextDouble();
                for (int i = 0; i < Trees.Length; i++) if (r < TreeCumulative[i]) return Trees[i];
                return Trees[Trees.Length - 1];
            }

            /// <summary>Optional per-class size weights (young / mature / old) that replace the age's; null = the age's.</summary>
            public (double young, double mature, double old)? SizeMix;
            /// <summary>Optional dead wood per hectare (snags, logs, stumps) that replaces the age's (<see cref="DeadWood"/>); null = the age's.</summary>
            public (double snags, double logs, double stumps)? DeadWood;
            /// <summary>Optional canopy-gap amplitude that replaces the age's; negative = the age's.</summary>
            public double GapAmpOverride = -1;

            public string PickSize(IRandom rnd)
            {
                var (y, m, o) = SizeMix ?? (SizeWeights.TryGetValue(Age ?? "mature", out var w) ? w : SizeWeights["mature"]);
                double r = rnd.NextDouble() * (y + m + o);
                return r < y ? "young" : r < y + m ? "mature" : "old";
            }

            public double GapAmp => GapAmpOverride >= 0 ? GapAmpOverride : GapAmplitude.TryGetValue(Age ?? "mature", out var a) ? a : 0.5;
        }

        readonly VegClass[] byId = new VegClass[256];
        public int Count { get; private set; }
        public IEnumerable<VegClass> All => byId.Where(c => c != null);

        /// <summary>The class for an id (null for 0 = no data, or an id the table does not have).</summary>
        public VegClass this[int id] => id > 0 && id < 256 ? byId[id] : null;

        /// <summary>The class a burn leaves where this one is old growth (the class it is the variant of), else the class itself.</summary>
        public VegClass WithoutOldGrowth(VegClass c)
        {
            return c?.NonOld ?? c;
        }

        /// <summary>Reads the table from the assets; null (and a log line) if it cannot be read.</summary>
        public static VegetationClasses Load(ICoreAPI api, Action<string> log)
        {
            var asset = api.Assets.TryGet(new AssetLocation("realworld", "config/vegetation-classes.json"));
            if (asset == null) { log?.Invoke("Real World: config/vegetation-classes.json is missing; trees and plants keep the climate pick."); return null; }
            try { return Parse(JObject.Parse(asset.ToText())); }
            catch (Exception e)
            {
                log?.Invoke("Real World: config/vegetation-classes.json could not be read (" + e.Message + "); trees and plants keep the climate pick.");
                return null;
            }
        }

        /// <summary>A re-classing applied when the map is read ("runtimeOverlays"; <see cref="Terrain.VegetationMap.Overlay"/>), by class keys.</summary>
        public sealed class OverlaySpec
        {
            public string Name, To;
            public string[] From = Array.Empty<string>(), FromNearWater = Array.Empty<string>();
            public double WaterReach = 8, MaxElevation = double.MaxValue;
            public (double Lat, double Lon, double Km)[] Places = Array.Empty<(double, double, double)>();
        }

        public readonly List<OverlaySpec> Overlays = new List<OverlaySpec>();

        public static VegetationClasses Parse(JObject root)
        {
            var t = new VegetationClasses();
            foreach (var o in root["runtimeOverlays"] as JArray ?? new JArray())
                t.Overlays.Add(new OverlaySpec
                {
                    Name = (string)o["name"],
                    To = (string)o["to"],
                    From = (o["from"] as JArray)?.Select(v => (string)v).ToArray() ?? Array.Empty<string>(),
                    FromNearWater = (o["fromNearWater"] as JArray)?.Select(v => (string)v).ToArray() ?? Array.Empty<string>(),
                    WaterReach = (double?)o["waterReach"] ?? 8,
                    MaxElevation = (double?)o["maxElevation"] ?? double.MaxValue,
                    Places = (o["places"] as JArray)?.Select(p => ((double)p["lat"], (double)p["lon"], (double)p["km"])).ToArray()
                             ?? Array.Empty<(double, double, double)>(),
                });
            foreach (var j in root["classes"] as JArray ?? new JArray())
            {
                var c = new VegClass
                {
                    Id = (int)j["id"],
                    Key = (string)j["key"],
                    Name = (string)j["name"],
                    Age = ((string)j["age"] ?? "mature").ToLowerInvariant(),
                    TreeDensity = (int?)j["treeDensity"] ?? 0,
                    ShrubDensity = (int?)j["shrubDensity"] ?? 0,
                };
                c.TreesPerHa = (double?)j["treesPerHa"] ?? c.TreeDensity * TreesPerHaPerPoint;
                if (j["sizeMix"] is JObject sm)
                {
                    double sy = (double?)sm["young"] ?? 0, sma = (double?)sm["mature"] ?? 0, so = (double?)sm["old"] ?? 0;
                    if (sy + sma + so > 0) c.SizeMix = (sy, sma, so);
                }
                c.GapAmpOverride = (double?)j["gapAmplitude"] ?? -1;
                c.DeadWood = Worldgen.DeadWood.Override(j["deadWood"]);
                c.OldVariantOf = (string)j["oldVariantOf"];
                if (c.Id <= 0 || c.Id > 255) continue;
                var trees = (j["trees"] as JObject)?.Properties().Select(p => (p.Name, w: (double)p.Value)).Where(p => p.w > 0).ToList() ?? new();
                double sum = trees.Sum(p => p.w), acc = 0;
                c.Trees = trees.Select(p => p.Name).ToArray();
                c.TreeCumulative = trees.Select(p => (acc += p.w) / sum).ToArray();
                foreach (var p in trees) c.TreeWeights[p.Name] = p.w / sum;
                foreach (var p in (j["understory"] as JObject)?.Properties() ?? Enumerable.Empty<JProperty>())
                    if ((double)p.Value > 0) c.Understory[p.Name] = (double)p.Value;
                double stemShare = StemShare.TryGetValue(c.Age, out var s) ? s : 0.8;
                // a chunk is 32 × 32 m = 0.1024 ha
                c.StemsPerChunk = c.Trees.Length == 0 ? 0 : c.TreesPerHa * 0.1024 * stemShare;
                double uSum = c.Understory.Values.Sum();
                var mix = new Dictionary<string, double>(StringComparer.Ordinal);
                foreach (var (plant, w) in c.Understory)
                    mix[plant] = Math.Round(Math.Min(MaxUnderstoryWeight, w / uSum * UnderstoryShareScale * c.ShrubDensity / ShrubReference), 3);
                c.Mix = mix;
                if (t.byId[c.Id] == null) t.Count++;
                t.byId[c.Id] = c;
            }
            foreach (var c in t.All)
                if (c.OldVariantOf != null) c.NonOld = t.All.FirstOrDefault(o => o.Key == c.OldVariantOf);
            return t;
        }

        /// <summary>
        /// A smooth noise in 0..1 about <paramref name="cell"/> blocks across (value noise on a grid, eased), for the canopy
        /// gaps. Deterministic for a seed and position.
        /// </summary>
        public static double Noise(int seed, double x, double z, double cell)
        {
            double gx = x / cell, gz = z / cell;
            int ix = (int)Math.Floor(gx), iz = (int)Math.Floor(gz);
            double fx = gx - ix, fz = gz - iz;
            fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz);
            double a = Hash(seed, ix, iz), b = Hash(seed, ix + 1, iz), c = Hash(seed, ix, iz + 1), d = Hash(seed, ix + 1, iz + 1);
            return (a + (b - a) * fx) * (1 - fz) + (c + (d - c) * fx) * fz;
        }

        static double Hash(int seed, int x, int z) => WorldgenHash.Unit(seed, x, z, 0);

        /// <summary>The local tree density factor (0..2, mean about 1) at a block for a class: the canopy gaps.</summary>
        public static double GapFactor(int seed, double x, double z, VegClass c, double amplitude = -1)
        {
            // two octaves: 48-block patches and 16-block holes
            double n = 0.7 * Noise(seed, x, z, 48) + 0.3 * Noise(seed + 101, x, z, 16);
            return Math.Clamp(1 + (amplitude >= 0 ? amplitude : c.GapAmp) * (2 * n - 1) * 2.2, 0, 2);
        }
    }
}
