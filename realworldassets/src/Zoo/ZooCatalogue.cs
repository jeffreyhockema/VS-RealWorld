using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>One habitat plot of config/zoo.json (tools/assets/make_zoo.py writes it).</summary>
    public sealed class ZooHabitat
    {
        public string Code, Name, Kind = "natural", Zone, SignName;
        public bool Yard => Kind == "yard";
        public int W = 28, D = 28;
        public double Lat, Lon;
        public string GroundTop, GroundUnder;
        public List<(string block, double share)> Patches = new();
        public string WaterKind = "none", WaterShape = "pond";   // salt | fresh | none; strip | pond
        public int WaterSize = 6;
        public List<(string species, string[] sizes, int count)> Trees = new();
        public List<(string species, int count)> Snags = new();
        public List<(string block, int count, string onBlock, bool nearWater)> Plants = new();
        public List<string> Blocks = new();
        public List<(string entity, int count)> Animals = new();
        /// <summary>Animals of an optional animal mod (Fauna of the Stone Age, docs/GAMEPLAY.md "Animal mods"): they join
        /// <see cref="Animals"/> when <see cref="ZooCatalogue.Load"/> finds the mod installed, and are left out otherwise.</summary>
        public List<(string entity, int count)> ModAnimals = new();
        public List<(string entity, int count)> Birds = new();
        public List<string> VanillaContext = new();
        /// <summary>Water animals (fish, turtles) for the habitat's pond or pool, and fliers that are not our birds for its
        /// aviary: both found at build time (<see cref="ZooFauna"/>).</summary>
        public List<(string entity, int count)> Aquatic = new(), AviaryGuests = new();
        /// <summary>The habitat's reference climate (zoo.json "clim"): yearly mean temperature (C), rain and forest (0..1),
        /// elevation (m). <see cref="ZooFauna"/> matches the spawn conditions against it.</summary>
        public double Temp, Rain, Forest, Elev;
        public bool HasClim;
        public bool HasWater => WaterKind == "salt" || WaterKind == "fresh";
    }

    /// <summary>A zone of the zoo (docs/zoo/DESIGN.md section 1): its habitats in loop order, where it lies (forecourt, loop or
    /// core) and its side trails' surface block.</summary>
    public sealed class ZooZone
    {
        public string Code, Name, Kind = "loop", Trail = "realworld:roadsurface-gravel";
        public List<string> Habitats = new();
        public ZooBorder Border = new();
    }

    /// <summary>The bank between a zone and its neighbours, on this zone's side (docs/zoo/DESIGN.md section 17): its height, whether it
    /// rises steeply (rock) or as a slope, its ground and core, the rocks that stand on it, and what grows on it: young trees
    /// and a dense mix of low plants.</summary>
    public sealed class ZooBorder
    {
        public int Height = 4;
        public bool Steep;
        public string Top = "game:soil-medium-normal", Rock;
        public List<string> Core = new(), Trees = new(), Plants = new();
        /// <summary>The share of the bank's cells that hold a plant, and the cells between two trees.</summary>
        public double Cover = 0.4;
        public int TreeGap = 6;
    }

    /// <summary>config/zoo.json read: the grid settings, the zones and the habitats.</summary>
    public sealed class ZooCatalogue
    {
        public int Gap = 5, Columns = 4;
        public List<ZooHabitat> Habitats = new();
        public List<ZooZone> Zones = new();
        public string Source;
        /// <summary>Butterflies for the Plant Conservatory (the butterfly house), found at build time (<see cref="ZooFauna"/>).</summary>
        public List<string> Butterflies = new();

        /// <summary>The catalogue: a file named by the REALWORLD_ZOO_JSON environment variable (development), else the asset
        /// config/zoo.json of this mod. Null with the reason in error if there is none or it does not parse.</summary>
        public static ZooCatalogue Load(ICoreServerAPI api, out string error)
        {
            error = null;
            string text, source;
            string env = Environment.GetEnvironmentVariable("REALWORLD_ZOO_JSON");
            if (!string.IsNullOrEmpty(env) && File.Exists(env))
            {
                text = File.ReadAllText(env); source = env;
                api.Logger.Notification("[zoo] REALWORLD_ZOO_JSON is set: the zoo catalogue is read from {0}, not the mod's zoo.json", env);
            }
            else
            {
                var asset = api.Assets.TryGet(new AssetLocation("realworldassets", "config/zoo.json"));
                if (asset == null) { error = "realworldassets:config/zoo.json is missing (tools/assets/make_zoo.py writes it)"; return null; }
                text = asset.ToText(); source = "realworldassets:config/zoo.json";
            }
            ZooCatalogue cat;
            try { cat = Parse(JObject.Parse(text), source); }
            catch (Exception e) { error = "zoo.json does not parse: " + e.Message; return null; }
            // an optional mod's animal stands in its habitat only when its entity type is loaded (the mod is installed)
            foreach (var h in cat.Habitats)
                foreach (var a in h.ModAnimals)
                    if (api.World.GetEntityType(new AssetLocation(a.entity)) != null) h.Animals.Add(a);
            // everything else that can spawn in the habitats in this world: vanilla's and the supported mods' animals
            try { ZooFauna.AddSpawnable(api, cat); }
            catch (Exception e) { api.Logger.Error("[zoo] the spawnable animals could not be gathered: {0}", e); }
            return cat;
        }

        public static ZooCatalogue Parse(JObject root, string source)
        {
            var c = new ZooCatalogue { Source = source, Gap = Math.Max(2, (int?)root["gap"] ?? 5), Columns = Math.Max(1, (int?)root["columns"] ?? 4) };
            foreach (var h in root["habitats"] as JArray ?? new JArray())
            {
                var z = new ZooHabitat { Code = ((string)h["code"] ?? "").ToLowerInvariant(), Name = (string)h["name"] };
                if (z.Code.Length == 0) continue;
                z.Name ??= z.Code;
                z.Zone = (string)h["zone"];
                z.SignName = (string)h["signName"] ?? z.Name;
                z.Kind = ((string)h["kind"] ?? "natural").ToLowerInvariant();
                if (h["size"] is JArray sz && sz.Count >= 2) { z.W = (int)sz[0]; z.D = (int)sz[1]; }
                if (h["clim"] is JObject cl)
                {
                    z.HasClim = true;
                    z.Temp = (double?)cl["temp"] ?? 10; z.Rain = (double?)cl["rain"] ?? 0.5; z.Forest = (double?)cl["forest"] ?? 0.5; z.Elev = (double?)cl["elev"] ?? 100;
                }
                z.Lat = (double?)h["ref"]?["lat"] ?? 0; z.Lon = (double?)h["ref"]?["lon"] ?? 0;
                z.GroundTop = (string)h["ground"]?["top"]; z.GroundUnder = (string)h["ground"]?["under"] ?? z.GroundTop;
                foreach (var p in h["ground"]?["patches"] as JArray ?? new JArray()) z.Patches.Add(((string)p["block"], (double?)p["share"] ?? 0.1));
                if (h["water"] is JObject w)
                {
                    z.WaterKind = ((string)w["kind"] ?? "none").ToLowerInvariant();
                    z.WaterShape = ((string)w["shape"] ?? "pond").ToLowerInvariant();
                    z.WaterSize = Math.Max(3, (int?)w["size"] ?? 6);
                }
                foreach (var t in h["trees"] as JArray ?? new JArray())
                    z.Trees.Add(((string)t["species"], (t["sizes"] as JArray)?.Select(s => (string)s).ToArray() ?? new[] { "mature" }, Math.Max(1, (int?)t["count"] ?? 1)));
                foreach (var t in h["snags"] as JArray ?? new JArray()) z.Snags.Add(((string)t["species"], Math.Max(1, (int?)t["count"] ?? 1)));
                foreach (var t in h["plants"] as JArray ?? new JArray()) z.Plants.Add(((string)t["block"], Math.Max(1, (int?)t["count"] ?? 1), (string)t["onBlock"], (bool?)t["nearWater"] ?? false));
                foreach (var t in h["blocks"] as JArray ?? new JArray()) z.Blocks.Add((string)t);
                foreach (var t in h["animals"] as JArray ?? new JArray()) z.Animals.Add(((string)t["entity"], Math.Max(1, (int?)t["count"] ?? 1)));
                foreach (var t in h["modAnimals"] as JArray ?? new JArray()) z.ModAnimals.Add(((string)t["entity"], Math.Max(1, (int?)t["count"] ?? 1)));
                foreach (var t in h["birds"] as JArray ?? new JArray()) z.Birds.Add(((string)t["entity"], Math.Max(1, (int?)t["count"] ?? 1)));
                foreach (var t in h["vanillaContext"] as JArray ?? new JArray()) z.VanillaContext.Add((string)t);
                c.Habitats.Add(z);
            }
            foreach (var zj in root["zones"] as JArray ?? new JArray())
            {
                var zone = new ZooZone { Code = (string)zj["code"], Name = (string)zj["name"] ?? (string)zj["code"], Kind = (string)zj["kind"] ?? "loop", Trail = (string)zj["trail"] ?? "realworld:roadsurface-gravel" };
                foreach (var hc in zj["habitats"] as JArray ?? new JArray()) zone.Habitats.Add((string)hc);
                if (zj["border"] is JObject bj)
                {
                    var b = zone.Border;
                    List<string> L(string k) => (bj[k] as JArray)?.Select(t => (string)t).ToList() ?? new();
                    b.Height = (int?)bj["height"] ?? b.Height; b.Steep = (bool?)bj["steep"] ?? false;
                    b.Top = (string)bj["top"] ?? b.Top; b.Rock = (string)bj["rock"];
                    b.Cover = (double?)bj["cover"] ?? b.Cover; b.TreeGap = (int?)bj["treeGap"] ?? b.TreeGap;
                    b.Core = L("core"); b.Trees = L("trees"); b.Plants = L("plants");
                }
                if (!string.IsNullOrEmpty(zone.Code)) c.Zones.Add(zone);
            }
            return c;
        }

        public ZooHabitat Habitat(string code) => Habitats.FirstOrDefault(h => h.Code == code);

        /// <summary>The habitats a build selects: "all" (or none given) or one code.</summary>
        public List<ZooHabitat> Select(string what) =>
            string.IsNullOrEmpty(what) || what == "all" ? Habitats : Habitats.Where(h => h.Code == what.ToLowerInvariant()).ToList();
    }
}
