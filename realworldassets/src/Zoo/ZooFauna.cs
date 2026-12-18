using System;
using System.Collections.Generic;
using System.Linq;
using RealWorld;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// Every animal that can spawn in the zoo's habitats, found at build time from the spawn conditions as they stand in this
    /// world (docs/zoo/DESIGN.md section 1, "Who lives in the zoo"): vanilla's animals with the conditions <see cref="Wildlife"/>
    /// left them, and the supported animal mods' species that <see cref="ModFauna"/> lets in. Ours are in zoo.json already
    /// (make_zoo.py) and our birds come from the bird system. Each species is shown once, in the habitat whose reference climate
    /// (zoo.json "clim") suits it best; a species zoo.json already places (its vanillaContext and modAnimals) stays there.
    /// <list type="bullet">
    /// <item>land animals join the habitat's enclosures (vanilla ones as <see cref="ZooHabitat.VanillaContext"/>, the mods' as
    /// <see cref="ZooHabitat.Animals"/>: their signs carry no source line);</item>
    /// <item>water animals (their spawn conditions want water) swim in a habitat's pond or pool of the right water;</item>
    /// <item>birds that are not ours (a flying AI task, or a bird by name: the Critters Pack's swans and waxwing walk) live in
    /// the habitat's aviary, where they cannot wander off;</item>
    /// <item>a crab lives at the coast;</item>
    /// <item>butterflies live in the Plant Conservatory, the zoo's butterfly house.</item>
    /// </list>
    /// Monsters (spawned only in the dark), animals with no spawn conditions, tamed variants and reef fish (they spawn only in
    /// coral, which Real World worlds do not have) are left out. A vanilla fish must fit its water's height as well as its
    /// temperature: vanilla's own fish spawn only in water at or below the sea.
    /// </summary>
    public static class ZooFauna
    {
        static readonly HashSet<string> OwnDomains = new() { "realworldassets", "realworld" };

        /// <summary>What the last call added, for the build report: species per kind.</summary>
        public static readonly List<string> Report = new();

        public static void AddSpawnable(ICoreServerAPI api, ZooCatalogue cat)
        {
            Report.Clear();
            // only the habitats with an exhibit of their own (the loop's and the core's; the forecourt has no enclosures)
            var shown = new HashSet<string>(cat.Zones.Where(z => z.Kind != "forecourt").SelectMany(z => z.Habitats));
            var habs = cat.Habitats.Where(h => !h.Yard && h.HasClim && shown.Contains(h.Code)).ToList();
            if (habs.Count == 0) { Report.Add("zoo.json has no habitat climates (make_zoo.py writes \"clim\"): only zoo.json's animals"); return; }
            var wp = api.ModLoader.GetModSystem<RealWorldSystem>()?.Params;
            int sea = wp != null && wp.SeaLevel > 0 ? wp.SeaLevel : api.World.SeaLevel;
            int top = wp != null && wp.MapSizeY > 0 ? wp.MapSizeY : api.WorldManager.MapSizeY;
            double RelY(double m) => Wildlife.RelativeY(Math.Max(0, m), wp, sea, top);

            // the species zoo.json already places, anywhere
            var placed = new HashSet<string>();
            foreach (var h in cat.Habitats)
            {
                foreach (var a in h.Animals) placed.Add(ZooPlan.SpeciesKey(a.entity));
                foreach (var a in h.ModAnimals) placed.Add(ZooPlan.SpeciesKey(a.entity));
                foreach (var c in h.VanillaContext) placed.Add(ZooPlan.SpeciesKey(c));
            }

            // every candidate type, grouped by species
            var bySpecies = new Dictionary<string, List<EntityProperties>>();
            foreach (EntityProperties t in api.World.EntityTypes)
            {
                if (t?.Code == null || OwnDomains.Contains(t.Code.Domain)) continue;
                var sc = t.Server?.SpawnConditions;
                if (sc == null) continue;
                bool game = t.Code.Domain == "game";
                bool mod = ModFauna.IsAllowed(t.Code);
                if (!game && !mod) continue;
                if (game && !Spawns(sc)) continue;
                // a tamed or semi-tamed variant (a mod's camp wolf) is a kept animal, not wildlife
                if (t.Code.Path.Contains("tamed") || t.Code.Path.Contains("domestic")) continue;
                // spawns only inside coral: Real World worlds have no reefs (UnderstoryPass drops vanilla's reef patches)
                if (Conds(sc).Any(c => c.InsideBlockCodes?.Any(b => b?.Path?.Contains("coral") == true) == true)) continue;
                string key = ZooPlan.SpeciesKey(t.Code.ToString());
                if (placed.Contains(key)) continue;
                if (!bySpecies.TryGetValue(key, out var list)) bySpecies[key] = list = new List<EntityProperties>();
                list.Add(t);
            }

            int land = 0, water = 0, fly = 0, bfly = 0;
            var load = habs.ToDictionary(h => h, h => h.VanillaContext.Select(ZooPlan.SpeciesKey).Distinct().Count() + h.Animals.Select(a => ZooPlan.SpeciesKey(a.entity)).Distinct().Count());
            foreach (var (key, types) in bySpecies.OrderBy(k => k.Key, StringComparer.Ordinal))
            {
                var t0 = types[0];
                bool mod = t0.Code.Domain != "game";
                var conds = Conds(t0.Server.SpawnConditions).ToList();
                string waterKind = WaterKind(conds);
                bool butterfly = t0.Code.Path.StartsWith("butterfly");
                bool flier = !butterfly && (Flies(t0) || IsBird(t0.Code.Path));
                string swims = flier ? waterKind : null;
                if (flier) waterKind = null;   // a swan or duck swims but walks off; the aviary holds it
                var codes = Pick(types);
                if (butterfly)
                {
                    // the butterfly house: only those that fly in one of the zoo's climates
                    if (!habs.Any(h => conds.Any(c => Fits(c, h, RelY(h.Elev), false)))) continue;
                    foreach (var c in codes.Take(1)) cat.Butterflies.Add(c);
                    bfly++;
                    continue;
                }
                var cands = waterKind == null ? habs : habs.Where(h => h.WaterKind == waterKind).ToList();
                // a water bird's aviary is by the water of its kind (the swan at the wetland)
                if (swims != null && habs.Any(h => h.WaterKind == swims)) cands = habs.Where(h => h.WaterKind == swims).ToList();
                if (waterKind == null && !flier && Shore(t0.Code.Path) && habs.Any(h => h.WaterKind == "salt")) cands = habs.Where(h => h.WaterKind == "salt").ToList();
                if (cands.Count == 0) continue;
                var fit = cands.Where(h => conds.Any(c => Fits(c, h, RelY(h.Elev), waterKind != null))).ToList();
                // a vanilla animal must really spawn in one of the habitats; a mod's species is let in somewhere on the West
                // Coast by ModFauna's rows, so it goes to the closest climate even when none passes outright
                if (fit.Count == 0 && !mod) continue;
                var pool = fit.Count > 0 ? fit : cands;
                var best = pool.OrderBy(h => conds.Min(c => Distance(c, h, RelY(h.Elev), waterKind != null)) + 0.15 * load[h]).First();
                load[best]++;
                if (waterKind != null) { foreach (var c in codes) best.Aquatic.Add((c, 1)); water++; }
                else if (flier) { foreach (var c in codes) best.AviaryGuests.Add((c, 1)); fly++; }
                else if (mod) { foreach (var c in codes) best.Animals.Add((c, 1)); land++; }
                else { foreach (var c in codes) best.VanillaContext.Add(c); land++; }
                Report.Add($"{key} -> {best.Code}" + (waterKind != null ? " (water)" : flier ? " (aviary)" : "") + (fit.Count == 0 ? " (closest climate)" : ""));
            }
            Report.Insert(0, $"spawnable here, added from the live spawn conditions: {land} land, {water} water, {fly} flying, {bfly} butterfly species");
        }

        /// <summary>Whether a vanilla type spawns at all: worldgen tries or a runtime chance, and not only in the dark (monsters).</summary>
        static bool Spawns(SpawnConditions sc)
        {
            bool wg = sc.Worldgen != null && sc.Worldgen.TriesPerChunk != null && sc.Worldgen.TriesPerChunk.avg + sc.Worldgen.TriesPerChunk.var > 0;
            bool rt = sc.Runtime != null && sc.Runtime.Chance > 0 && sc.Runtime.MaxQuantity > 0 && sc.Runtime.MaxLightLevel >= 8;
            return wg || rt;
        }

        static IEnumerable<BaseSpawnConditions> Conds(SpawnConditions sc)
        {
            if (sc.Worldgen != null) yield return sc.Worldgen;
            if (sc.Runtime != null) yield return sc.Runtime;
        }

        /// <summary>"salt" or "fresh" for a water animal (it spawns inside water), else null.</summary>
        static string WaterKind(List<BaseSpawnConditions> conds)
        {
            foreach (var c in conds)
                foreach (var b in c.InsideBlockCodes ?? Array.Empty<AssetLocation>())
                {
                    string p = b?.Path ?? "";
                    if (p.Contains("saltwater")) return "salt";
                    if (p.Contains("water")) return "fresh";
                }
            return null;
        }

        static readonly string[] BirdWords = { "swan", "duck", "goose", "waxwing", "sparrow", "robin", "owl", "crow", "raven", "jay", "finch",
            "heron", "egret", "gull", "pigeon", "dove", "quail", "grouse", "pheasant", "turkey", "pelican", "cormorant", "hawk", "eagle" };

        /// <summary>A bird by its code (the mods' walking birds have no flight task: the Critters Pack's swans and waxwing).</summary>
        static bool IsBird(string path) => BirdWords.Any(w => path.Contains(w));

        /// <summary>A shore animal shown at the coast whatever its climate fit (a crab).</summary>
        static bool Shore(string path) => path.Contains("crab");

        /// <summary>A flying animal: an AI task whose code names flight (vanilla's butterflies and the mods' birds).</summary>
        static bool Flies(EntityProperties t)
        {
            foreach (var b in t.Server?.BehaviorsAsJsonObj ?? Array.Empty<Vintagestory.API.Datastructures.JsonObject>())
            {
                if (b?["code"]?.AsString() != "taskai") continue;
                foreach (var task in b["aitasks"]?.AsArray() ?? Array.Empty<Vintagestory.API.Datastructures.JsonObject>())
                {
                    string code = task?["code"]?.AsString() ?? "";
                    if (code.Contains("fly") || code.Contains("flight") || code.Contains("glide")) return true;
                }
            }
            return false;
        }

        /// <summary>The codes to show of a species: an adult male and female where the codes say so, else the adults, else the
        /// first one or two.</summary>
        static List<string> Pick(List<EntityProperties> types)
        {
            var codes = types.Select(t => t.Code.ToString()).OrderBy(c => c, StringComparer.Ordinal).ToList();
            var adults = codes.Where(c => c.Contains("adult")).ToList();
            var pool = adults.Count > 0 ? adults : codes.Where(c => !c.Contains("baby") && !c.Contains("juvenile")).DefaultIfEmpty(codes[0]).ToList();
            var male = pool.FirstOrDefault(c => c.Contains("-male")); var female = pool.FirstOrDefault(c => c.Contains("female"));
            var pick = new List<string>();
            if (male != null) pick.Add(male);
            if (female != null) pick.Add(female);
            if (pick.Count == 0) pick.AddRange(pool.Take(2));
            return pick;
        }

        static bool Fits(BaseSpawnConditions c, ZooHabitat h, double relY, bool water)
        {
            if (h.Temp < c.MinTemp - 0.5 || h.Temp > c.MaxTemp + 0.5) return false;
            if (relY < c.MinY - 0.01 || relY > c.MaxY + 0.01) return false;   // vanilla's fish: water at or below the sea
            if (water) return true;   // a fish needs its water's temperature and height, not the land's rain and forest
            if (h.Rain < c.MinRain - 0.02 || h.Rain > c.MaxRain + 0.02) return false;
            if (h.Forest < c.MinForest - 0.05 || h.Forest > c.MaxForest + 0.05) return false;
            return true;
        }

        /// <summary>How far a habitat's climate lies from the middle of a species' conditions (0: the middle; 1: at an edge).</summary>
        static double Distance(BaseSpawnConditions c, ZooHabitat h, double relY, bool water)
        {
            static double D(double x, double lo, double hi, double minRange)
            {
                double mid = (lo + hi) / 2, half = Math.Max(minRange, (hi - lo) / 2);
                return Math.Abs(x - mid) / half;
            }
            double d = D(h.Temp, Math.Max(-30, c.MinTemp), Math.Min(40, c.MaxTemp), 3);
            if (water) return d;
            d += D(h.Rain, c.MinRain, c.MaxRain, 0.1) * 0.7 + D(h.Forest, c.MinForest, c.MaxForest, 0.15) * 0.7;
            d += D(relY, c.MinY, Math.Min(c.MaxY, 2.5f), 0.1) * 0.4;
            return d;
        }
    }
}
