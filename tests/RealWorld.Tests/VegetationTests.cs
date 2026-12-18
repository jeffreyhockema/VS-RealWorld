using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using RealWorld.Worldgen;

/// <summary>The class table's old-growth lookup (what a burn leaves where a class is old growth).</summary>
static class VegetationTests
{
    public static void Run(string root, Action<bool, string> check)
    {
        var table = VegetationClasses.Parse(JObject.Parse(File.ReadAllText(Path.Combine(root, "assets", "realworld", "config", "vegetation-classes.json"))));
        var olds = table.All.Where(c => c.OldVariantOf != null).ToList();
        check(olds.Count > 0, "vegetation classes: some class is an old-growth variant");
        foreach (var o in olds)
        {
            var want = table.All.FirstOrDefault(c => c.Key == o.OldVariantOf);
            check(want != null && ReferenceEquals(table.WithoutOldGrowth(o), want), $"vegetation classes: {o.Key} without old growth is {o.OldVariantOf}");
        }
        var plain = table.All.First(c => c.OldVariantOf == null);
        check(ReferenceEquals(table.WithoutOldGrowth(plain), plain), "vegetation classes: a class that is no variant stays itself");
        check(table.WithoutOldGrowth(null) == null, "vegetation classes: no class stays none");
    }
}
