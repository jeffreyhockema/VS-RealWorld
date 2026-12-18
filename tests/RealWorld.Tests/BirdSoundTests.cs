using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using RealWorldAssets.Birds.Species;

// Every sound a bird species names is a recording that exists (a missing one is a warning in the client log at every call), and the
// data uses only values the brain knows. Called from Program.Main.
static class BirdSoundTests
{
    public static void Run(string root, Action<bool, string> check)
    {
        string assets = Path.Combine(root, "realworldassets", "assets", "realworldassets");
        var species = Directory.GetFiles(Path.Combine(assets, "config", "birds"), "*.json")
            .Select(f => (name: Path.GetFileNameWithoutExtension(f), def: JsonConvert.DeserializeObject<SpeciesDef>(File.ReadAllText(f)))).ToList();
        int missing = 0;
        foreach (var (name, def) in species)
        {
            var v = def.Voice;
            foreach (var path in v.Song.Concat(v.Call).Concat(v.Alarm).Concat(v.Drum))
                if (!HasOgg(assets, path)) { missing++; check(false, $"bird sounds: {name} voice {path} has no ogg"); }
            if (v.Wings != "none")
                foreach (var w in new[] { "takeoff", "land" })
                    if (!HasOgg(assets, $"realworldassets:sounds/bird/wing/{v.Wings}-{w}*")) { missing++; check(false, $"bird sounds: {name} wings {v.Wings}-{w} has no ogg"); }
            check(new[] { "cover", "far", "up", "water" }.Contains(def.Flush.FleeTo), $"bird data: {name} flush.fleeTo {def.Flush.FleeTo} is one the brain knows");
            check(new[] { "hop", "walk", "none" }.Contains(def.Ground.Gait), $"bird data: {name} ground.gait {def.Ground.Gait} is one the brain knows");
        }
        check(missing == 0 && species.Count > 20, "bird sounds: every voice and wing path has at least one ogg");
    }

    /// <summary>A path "domain:dir/name" is the file name.ogg; one ending in * is any file of the folder that starts with name.</summary>
    static bool HasOgg(string assets, string path)
    {
        string p = path.Contains(':') ? path.Substring(path.IndexOf(':') + 1) : path;
        bool wild = p.EndsWith("*");
        if (wild) p = p.Substring(0, p.Length - 1);
        string full = Path.Combine(assets, p.Replace('/', Path.DirectorySeparatorChar));
        if (!wild) return File.Exists(full + ".ogg");
        string dir = Path.GetDirectoryName(full), stem = Path.GetFileName(full);
        return Directory.Exists(dir) && Directory.GetFiles(dir, stem + "*.ogg").Length > 0;
    }
}
