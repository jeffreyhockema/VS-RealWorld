using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorld.Terrain
{
    /// <summary>
    /// Pioneer species on young burns (config/fire-pioneers.json, docs/VEGETATION.md "Fire pioneers"). On fire classes 1 and 2
    /// a share of the stems is drawn from the vegetation class's group of pioneers instead of the class's own species mix;
    /// the group may also boost understory plants (ceanothus). Deterministic: the draw uses the caller's position-seeded random.
    /// </summary>
    public sealed class FirePioneers
    {
        sealed class Group
        {
            public string Name;
            public double Share1, Share2;
            public string[] Trees;
            public double[] Cumulative;
            public (string plant, double mult, double min)[] Plants = Array.Empty<(string, double, double)>();
        }

        readonly Dictionary<string, Group> byClass = new(StringComparer.Ordinal);
        public int Groups { get; private set; }

        /// <summary>Reads the table from the assets; null (and a log line) if it is missing or unreadable (the classes' own mixes stand).</summary>
        public static FirePioneers Load(ICoreAPI api, Action<string> log)
        {
            var asset = api.Assets.TryGet(new AssetLocation("realworld", "config/fire-pioneers.json"));
            if (asset == null) { log?.Invoke("Real World: config/fire-pioneers.json is missing; young burns keep their class's species."); return null; }
            try { return Parse(JObject.Parse(asset.ToText())); }
            catch (Exception e) { log?.Invoke("Real World: config/fire-pioneers.json could not be read (" + e.Message + "); young burns keep their class's species."); return null; }
        }

        public static FirePioneers Parse(JObject root)
        {
            var t = new FirePioneers();
            foreach (var j in root["groups"] as JArray ?? new JArray())
            {
                var trees = (j["trees"] as JObject)?.Properties().Select(p => (p.Name, w: (double)p.Value)).Where(p => p.w > 0).ToList() ?? new();
                if (trees.Count == 0) continue;
                double sum = trees.Sum(p => p.w), acc = 0;
                var g = new Group
                {
                    Name = (string)j["name"],
                    Share1 = (double?)j["share"]?["1"] ?? 0,
                    Share2 = (double?)j["share"]?["2"] ?? 0,
                    Trees = trees.Select(p => p.Name).ToArray(),
                    Cumulative = trees.Select(p => (acc += p.w) / sum).ToArray(),
                    Plants = (j["plants"] as JObject)?.Properties()
                        .Select(p => (p.Name, (double?)p.Value["mult"] ?? 1, (double?)p.Value["min"] ?? 0)).ToArray() ?? Array.Empty<(string, double, double)>(),
                };
                foreach (var key in (j["classes"] as JArray) ?? new JArray())
                {
                    string k = (string)key;
                    t.byClass[k] = g;
                    t.byClass[k + "_old"] = g;
                }
                t.Groups++;
            }
            return t;
        }

        /// <summary>A pioneer species for a stem of the class on the fire class, or null (the class's own pick stands).</summary>
        public string Pick(string classKey, int fireClass, IRandom rnd)
        {
            if (fireClass != 1 && fireClass != 2) return null;
            if (!byClass.TryGetValue(classKey, out var g)) return null;
            double share = fireClass == 1 ? g.Share1 : g.Share2;
            if (share <= 0 || rnd.NextDouble() >= share) return null;
            double r = rnd.NextDouble();
            for (int i = 0; i < g.Trees.Length; i++) if (r < g.Cumulative[i]) return g.Trees[i];
            return g.Trees[g.Trees.Length - 1];
        }

        /// <summary>The understory weights of a class on a young burn: the plants the group boosts (null if none).</summary>
        public Dictionary<string, double> BoostMix(string classKey, int fireClass, IReadOnlyDictionary<string, double> mix, double maxWeight)
        {
            if (fireClass != 1 && fireClass != 2) return null;
            if (!byClass.TryGetValue(classKey, out var g) || g.Plants.Length == 0) return null;
            var m = new Dictionary<string, double>(mix, StringComparer.Ordinal);
            // the second class gets half the boost
            double f = fireClass == 1 ? 1 : 0.5;
            foreach (var (plant, mult, min) in g.Plants)
            {
                m.TryGetValue(plant, out double w);
                double nw = Math.Max(w * (1 + (mult - 1) * f), min * f);
                m[plant] = Math.Round(Math.Min(maxWeight, nw), 3);
            }
            return m;
        }
    }
}
