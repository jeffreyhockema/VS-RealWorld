using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using RealWorld.Worldgen;
using Vintagestory.API.Common;
using Vintagestory.ServerMods.NoObf;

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
        Wildcraft(check);
        ColorMaps(root, check);
    }

    /// <summary>Our colour maps make room for other mods' (the game crashes with more than 40).</summary>
    static void ColorMaps(string root, Action<bool, string> check)
    {
        string patches = Path.Combine(root, "realworldassets", "assets", "realworldassets", "patches");
        var ours = Directory.GetFiles(patches, "colormap-*.json").Select(f => JArray.Parse(File.ReadAllText(f))[0]["value"]).ToList();
        bool Deciduous(string code) => ours.FirstOrDefault(v => (string)v["code"] == code) is JToken v ? (bool?)v["realworldDeciduous"] == true : code == "seasonalOak";
        ColorMap[] Maps(int others) => new[] { "climatePlantTint", "seasonalNeedles", "seasonalOak" }.Concat(ours.Select(v => (string)v["code"])).Concat(Enumerable.Range(0, others).Select(i => "other" + i))
            .Select(c => new ColorMap { Code = c, LoadIntoBlockTextureAtlas = true, ExtraFlags = Deciduous(c) ? 2 : 0, Texture = new Vintagestory.API.Client.CompositeTexture(new AssetLocation(c)) }).ToArray();
        int full = 40 - 3 - ours.Count;
        foreach (var (code, with) in RealWorldAssets.ColorMapRoom.Shares)
        {
            check(ours.Any(v => (string)v["code"] == code), $"colour maps: {code} is ours");
            check(Deciduous(code) == Deciduous(with), $"colour maps: {code} and {with} are of the same kind");
        }
        check(RealWorldAssets.ColorMapRoom.MakeRoom(Maps(full)).Count == 0, "colour maps: with 40 nothing shares");
        foreach (int over in new[] { 1, 4, RealWorldAssets.ColorMapRoom.Shares.Length })
        {
            var maps = Maps(full + over);
            var given = RealWorldAssets.ColorMapRoom.MakeRoom(maps);
            var laid = maps.Where(m => m.LoadIntoBlockTextureAtlas).ToList();
            check(given.Count == over && laid.Count == 40, $"colour maps: {over} too many, {over} share");
            check(given.All(c => { var m = maps.First(x => x.Code == c); var on = laid[m.RectIndex & 0x3f]; return m.Texture == on.Texture && m.RectIndex >> 6 == on.ExtraFlags; }),
                $"colour maps: {over} too many, each points at the map it shares");
        }
    }

    /// <summary>Which of Wildcraft: Fruits and Nuts' plants stay in a Real World world.</summary>
    static void Wildcraft(Action<bool, string> check)
    {
        static BlockPatch P(params string[] codes) => new BlockPatch { blockCodes = codes.Select(c => new AssetLocation(c)).ToArray() };
        foreach (var c in new[] { "berrybush-huckleberry-empty", "fruitvine-ivy-empty-north", "cactus-topsaguaro-empty", "crop-sugarcane-3", "fruittree-branch" })
            check(!WildcraftPlants.IsDropped(P("wildcraftfruit:" + c), true), $"wildcraft: {c} stays");
        foreach (var c in new[] { "shrubberrybush-belladonna-ripe", "pricklyberrybush-sloe-empty", "fruitvine-cucumber-empty-north", "berrybush-somethingnew-empty" })
            check(WildcraftPlants.IsDropped(P("wildcraftfruit:" + c), true), $"wildcraft: {c} goes");
        check(WildcraftPlants.IsDropped(P("wildcraftfruit:shortberrybush-blueberry-empty"), true), "wildcraft: its blueberry gives way to our thickets");
        check(!WildcraftPlants.IsDropped(P("wildcraftfruit:shortberrybush-blueberry-empty"), false), "wildcraft: its blueberry stays without a content mod");
        check(WildcraftPlants.IsDropped(P("wildcraftfruit:berrybush-blackcurrant-empty", "wildcraftfruit:berrybush-josta-empty"), true), "wildcraft: a patch with a hybrid goes");
        check(!WildcraftPlants.IsDropped(P("game:flower-belladonna"), true), "wildcraft: another mod's or vanilla's block is not its business");
        check(WildcraftPlants.IsOf(P("wildcraftfruit:cactus-youngsaguaro-empty"), "saguaro"), "wildcraft: a saguaro is known for its range");
        check(WildcraftPlants.IsDropped(new BlockPatch { blockCodes = new[] { new AssetLocation("wildcraftfruit:berrybush-juniper-empty") }, MinTemp = 20 }, true), "wildcraft: the hot lands' juniper goes");
        foreach (var r in WildcraftPlants.OnlyIn) check(WildcraftPlants.Kept.Any(k => k.EndsWith(r.Type)), $"wildcraft: {r.Type} has a range and stays");
    }
}
