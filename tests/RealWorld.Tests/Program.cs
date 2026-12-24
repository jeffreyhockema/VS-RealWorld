using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using RealWorld;
using RealWorld.Data;
using Vintagestory.API.Datastructures;

static class Program
{
    static int failed, passed;
    static string Root;

    static void Check(bool ok, string what)
    {
        if (ok) passed++; else { failed++; Console.WriteLine("FAIL: " + what); }
    }
    static void Near(double a, double b, string what, double tol = 1e-6) => Check(Math.Abs(a - b) <= tol, $"{what}: {a} vs {b}");

    /// <summary>The climate layers' place in the map's registry (the game makes and draws the layers in its order).</summary>
    static void MapLayerOrder()
    {
        var reg = new Vintagestory.GameContent.WorldMapManager();
        reg.RegisterDefaultMapLayers();
        var vanilla = reg.MapLayerRegistry.Keys.ToList();
        reg.RegisterMapLayer<RealWorld.Client.ClimateOverlay.TempLayer>(RealWorld.Client.ClimateOverlay.TempCode, 0.91);
        reg.RegisterMapLayer<RealWorld.Client.ClimateOverlay.PrecipLayer>(RealWorld.Client.ClimateOverlay.PrecipCode, 0.92);
        RealWorld.Client.ClimateOverlay.DrawAfterChunks(reg.MapLayerRegistry);
        string order = string.Join(",", reg.MapLayerRegistry.Keys);
        Check(order == "chunks," + RealWorld.Client.ClimateOverlay.TempCode + "," + RealWorld.Client.ClimateOverlay.PrecipCode + ",players,entities,waypoints", "climate layers after the chunks: " + order);
        Check(vanilla.All(reg.MapLayerRegistry.ContainsKey) && reg.MapLayers.Count == 0, "every vanilla layer kept, no layer made yet");
    }

    /// <summary>The rain's seasons: a place keeps its yearly rain and its June-August share, and gets the wet hours of the month.</summary>
    static void RainSeasons()
    {
        foreach (double mm in new[] { 150.0, 286, 700, 1060, 1875, 3000, 4500 })
            Check(Math.Abs(RealWorld.ClimateRules.ClimateMap.RainMm(RealWorld.ClimateRules.ClimateMap.RainUnits(mm)) - mm) < 0.05 * mm + 10, "rain units read backwards: " + mm);
        foreach (double share in new[] { 0.0, 0.04, 0.14, 0.25, 0.4 })
        {
            double year = 0, summer = 0;
            for (int i = 0; i < 1200; i++) { double f = RealWorld.ClimateRules.RainSeason.Factor(share, i / 100.0); year += f / 1200; if (i >= 500 && i < 800) summer += f / 1200; }
            Check(Math.Abs(year - 1) < 0.03 && Math.Abs(summer - share) < 0.03, $"summer share {share}: the year {year:0.000} of itself, June-August {summer:0.000}");
        }
        static double Wet(double mm, double share, double month) => RealWorld.ClimateRules.RainSeason.WetShare(mm * RealWorld.ClimateRules.RainSeason.Factor(share, month));
        double dec = Wet(1875, 0.04, 11.5), may = Wet(1875, 0.04, 4.1), jul = Wet(1875, 0.04, 6.5), bend = Wet(286, 0.14, 6.5);
        Check(dec > 0.28 && dec < 0.4 && may > 0.1 && may < 0.18 && jul < 0.03 && bend < 0.05, $"wet hours: Coast Range December {dec:0.00}, 1 May {may:0.00}, July {jul:0.00}; Bend July {bend:0.00}");
        double last = -3;
        for (double s = 0; s < 0.6; s += 0.001) { double w = RealWorld.ClimateRules.RainSeason.Wetness(s); Check(w >= last && w >= -2 && w <= 0.8, "wetter hours, wetter term at " + s); last = w; }
        Check(Math.Abs(RealWorld.ClimateRules.RainSeason.Wetness(0.2337)) < 1e-9 && RealWorld.ClimateRules.RainSeason.Wetness(double.NaN) == -2, "vanilla's middle");
        Check(RealWorld.ClimateRules.RainSeason.PackShare(0) == 1 && RealWorld.ClimateRules.RainSeason.PackShare(1) == 255, "a dry summer is data, not none");
    }

    /// <summary>Fog only where it is to be expected: clear valleys in rain, mist at dawn and on the coast, cloud on the summits.</summary>
    static void RainFogs()
    {
        // what the shader shows of the fog at a distance and a height over the sea (game/shaderincludes/fogandlight.vsh)
        static double Seen(double hour, double month, double marine, double viewer, double rain, double pattern, double depth, double at, bool snow = false)
        {
            double e = RealWorld.ClimateRules.RainFog.Expected(hour, month, marine, viewer, rain);
            RealWorld.ClimateRules.RainFog.Flat(0, 0, rain, e, viewer, out double flat, out double y);
            double d = RealWorld.ClimateRules.RainFog.Density(pattern, rain, e, snow);
            return Math.Max(1 - Math.Exp(-Math.Min(250, depth) * d), 1 - Math.Exp(-(at - y) * flat));
        }
        double noon = Seen(13, 11, 0, 90, 0.5, 0.01, 200, 110), dawn = Seen(7, 11, 0, 90, 0.5, 0.01, 200, 110), vanilla = 1 - Math.Exp(-(110 - 11) * 0.5 * 11 / 250.0);
        Check(noon < 0.5 && dawn > 0.8 && vanilla > 0.85, $"rain in the Coast Range, 200 blocks off: noon {noon:0.00}, dawn {dawn:0.00} (vanilla's by height alone {vanilla:0.00})");
        double coast = Seen(13, 6.5, 1, 20, 0, 0.02, 200, 20), inland = Seen(13, 6.5, 0, 90, 0, 0.02, 200, 90);
        Check(coast > inland + 0.25, $"a July haze: the coast {coast:0.00}, inland {inland:0.00}");
        double summit = Seen(13, 11, 0, 90, 0.6, 0.003, 200, 900), pass = Seen(13, 11, 0, 1700, 0.6, 0.003, 200, 1700);
        Check(summit > 0.95 && pass > noon, $"in rain a summit is in the cloud ({summit:0.00}) and so is a high pass ({pass:0.00})");
        Check(RealWorld.ClimateRules.RainFog.Marine(3.7) > 0.9 && RealWorld.ClimateRules.RainFog.Marine(7) == 0, "the sea's air: Newport, not Alsea");
        for (double h = 0; h < 24; h += 0.05)
            Check(Math.Abs(RealWorld.ClimateRules.RainFog.Expected(h, 11, 0.5, 90, 0.5) - RealWorld.ClimateRules.RainFog.Expected((h + 0.05) % 24, 11, 0.5, 90, 0.5)) < 0.06, "no jump in the fog at " + h);
        double was = 0;
        for (double r = 0; r <= 1; r += 0.01) { double d = RealWorld.ClimateRules.RainFog.Density(0.004, r, 0, false); Check(d >= was && d <= 0.0045, "more rain, more haze, never thick: " + r); was = d; }
    }

    /// <summary>The game writes configuration strings into JSON unescaped (the single player Edit screen): ours must survive that.</summary>
    static void WorldConfigJson()
    {
        static Newtonsoft.Json.Linq.JToken AsTheEditScreen(TreeAttribute t) => Newtonsoft.Json.Linq.JToken.Parse(t.ToJsonToken());
        static bool Opens(TreeAttribute t) { try { AsTheEditScreen(t); return true; } catch (Newtonsoft.Json.JsonException) { return false; } }
        const string old = "{\"halfRefC\":10.0,\"temperature\":[[1,-0.904193,-0.368084],[2,-0.018754,0.188438],[3,-0.00178,-0.008754]]," +
            "\"temperaturePerHalfC\":[[1,-0.004878,0.026763],[2,0.001537,-0.003117],[3,-0.004365,-0.011359]]," +
            "\"dayRange\":[[1,-0.337662,-0.113563],[2,-0.061352,0.08073]]}";
        const string key = RealWorld.ClimateRules.SeasonCurve.ConfigKey;
        var def = RealWorld.ClimateRules.SeasonCurve.Default;
        var made = new TreeAttribute(); made.SetString(key, def.ConfigText);
        Check(Opens(made), "a new world's season curve opens in the Edit screen");
        var saved = new TreeAttribute(); saved.SetString(key, old); saved.SetString("realworldCenter", "44\u00b022'45.0\"N 123\u00b043'49.7\"W \\ x\r\ny");
        saved.SetString("someoneElses", "a"); saved.SetBool("realworldActive", true);
        Check(!Opens(saved), "a world saved by 0.900.0-pre.1 crashes the Edit screen (if not, the game now escapes and this can go)");
        Check(WorldParams.MakeJsonSafe(saved) == 2 && Opens(saved), "and opens once it is repaired");
        Check(WorldParams.MakeJsonSafe(saved) == 0 && saved.GetBool("realworldActive"), "the repair changes nothing twice, and nothing else");
        Check(WorldParams.MakeJsonSafe(null) == 0, "no configuration");
        foreach (string text in new[] { def.ConfigText, saved.GetString(key), (string)AsTheEditScreen(saved)[key], old })
        {
            var c = RealWorld.ClimateRules.SeasonCurve.Parse(text);
            Check(c != null, "the curve reads back: " + text.Substring(0, 12));
            for (double m = 0; c != null && m < 12; m += 0.5)
                Check(c.Temperature(8, m) == def.Temperature(8, m) && c.DayRangeFactor(m) == def.DayRangeFactor(m), "the same curve at month " + m);
        }
    }

    static int Main()
    {
        WorldConfigJson(); RainSeasons(); RainFogs(); MapLayerOrder();
        Root = AppContext.BaseDirectory;
        while (Root != null && !File.Exists(Path.Combine(Root, "worldconfig.json"))) Root = Path.GetDirectoryName(Root);
        if (Root == null) { Console.WriteLine("repository root (worldconfig.json) not found"); return 2; }
        Coordinates(); Keys(); Dropdown(); Names(); Resolver(); Census(); Auto(); FormOptions(); OwnFiles(); EphemeralLakesTests(); SurfaceIsletTests();
        BirdTests.Run(Root, Check); BirdSoundTests.Run(Root, Check); FixTests.Run(Check); LowFixTests.Run(Check);
        NetTests.Run(Check); VegetationTests.Run(Root, Check); ZooTests.Run(Root, Check); ZooReuseTests.Run(Root, Check); MuseumTests.Run(Root, Check); GuideTests.Run(Check); StartTests.Run(Check); DataPinTests.Run(Check); HeightTests.Run(Check); StreamJoinTests.Run(Check); DryWashTests.Run(Check); ModRuinLootTests.Run(Check); BuildingUsesTests.Run(Root, Check);
        Console.WriteLine($"{passed} checks passed, {failed} failed");
        return failed == 0 ? 0 : 1;
    }

    static void Coordinates()
    {
        Check(WorldParams.TryParseLatLon("44.38139, -123.59639", out double la, out double lo) && Math.Abs(la - 44.38139) < 1e-9 && Math.Abs(lo + 123.59639) < 1e-9, "decimal pair");
        Check(WorldParams.TryParseLatLon("44.381 N 123.596 W", out la, out lo) && lo < 0, "letters");
        Check(WorldParams.TryParseLatLon("44.38139, \u2212123.59639", out la, out lo) && Math.Abs(lo + 123.59639) < 1e-9, "a copied Unicode minus sign");
        Check(WorldParams.TryParseLatLon("44°22'45.0\"N 123°43'49.7\"W", out la, out lo) && Math.Abs(la - 44.3792) < 1e-3, "dms");
        Check(WorldParams.TryParseLatLon("N44°22'45.0\" W123°43'49.7\"", out la, out lo) && Math.Abs(la - 44.3792) < 1e-3 && lo < -123.7, "dms, the letter first");
        Check(!WorldParams.TryParseLatLon("Multnomah Falls", out _, out _), "a name is not coordinates");
        Check(!WorldParams.TryParseLatLon("900 Court St NE, Salem, OR 97301", out _, out _), "an address is not coordinates");
        Check(!WorldParams.TryParseLatLon("Bend, OR", out _, out _), "Bend, OR is not coordinates");
    }

    static void Keys()
    {
        Check(PlaceLookup.Key("Mt. Hood") == PlaceLookup.Key("Mount Hood"), "Mt. = Mount");
        Check(PlaceLookup.Key("St. Helens") == PlaceLookup.Key("saint helens"), "St = Saint");
        Check(PlaceLookup.Key("O'Brien") == "obrien", "apostrophe");
        Check(PlaceLookup.Key("  Crater   LAKE ") == "crater lake", "spaces and case");
        PlaceLookup.SplitState("Bend, OR", out string n, out string s); Check(n == "Bend" && s == "OR", "Bend, OR");
        PlaceLookup.SplitState("Bend , Oregon", out n, out s); Check(n == "Bend" && s == "OR", "Oregon spelled out");
        PlaceLookup.SplitState("Alsea (OR)", out n, out s); Check(n == "Alsea" && s == "OR", "dropdown label form");
        PlaceLookup.SplitState("Bend, Oregon, USA", out n, out s); Check(n == "Bend" && s == "OR", "USA suffix");
        PlaceLookup.SplitState("Springfield, WA", out n, out s); Check(n == "Springfield" && s == "WA", "WA");
        PlaceLookup.SplitState("Yosemite Valley, CA", out n, out s); Check(n == "Yosemite Valley" && s == "CA", "CA");
        PlaceLookup.SplitState("Bozeman, Montana", out n, out s); Check(s == null && n == "Bozeman, Montana", "other states are not a suffix");
        PlaceLookup.SplitState("Boise, Idaho", out n, out s); Check(n == "Boise" && s == "ID", "Idaho spelled out");
        PlaceLookup.SplitState("Reno, NV", out n, out s); Check(n == "Reno" && s == "NV", "NV");
        PlaceLookup.SplitState("Las Vegas, Nevada, USA", out n, out s); Check(n == "Las Vegas" && s == "NV", "Nevada spelled out");
        PlaceLookup.SplitState("Moab, New Mexico", out n, out s); Check(s == null && n == "Moab, New Mexico", "a state of two words that is not in the list");
        PlaceLookup.SplitState("Ely (nev.)", out n, out s); Check(n == "Ely" && s == "NV", "a short form with a dot: " + n + "|" + s);
        Check(States.All.Select(x => x.Code).SequenceEqual(new[] { "OR", "WA", "CA", "NV", "ID" }) && States.List() == "Oregon, Washington, California, Nevada and Idaho", "the states: " + States.List());
        PlaceLookup.SplitState("Alsea", out n, out s); Check(n == "Alsea" && s == null, "no suffix");
        Check(PlaceLookup.Slug("OR", "Crater Lake") == "or-crater-lake", "slug");
        Check(PlaceLookup.Slug("CA", "Coeur d'Alene (Café)") == "ca-coeur-d-alene-cafe", "slug with accent and apostrophe: " + PlaceLookup.Slug("CA", "Coeur d'Alene (Café)"));
    }

    static Places Curated()
    {
        var own = new PlaceLookup.OwnFiles(Root, false);
        return PlaceLookup.LoadCurated(own, s => Console.WriteLine("warn " + s));
    }

    static void Dropdown()
    {
        var places = Curated();
        Check(places.All.Count == 555, "555 curated places, found " + places.All.Count);
        Check(places.All.All(p => p.State != null), "every place has a state from its file");
        var entries = PlaceLookup.DropdownEntries(places);
        var cfg = JObject.Parse(File.ReadAllText(Path.Combine(Root, "worldconfig.json")));
        var attr = ((JArray)cfg["worldConfigAttributes"]).Cast<JObject>().First(a => (string)a["code"] == "realworldPlace");
        var values = attr["values"].Select(v => (string)v).ToList();
        Check(values[0] == "custom" && (string)attr["default"] == "custom", "first value is custom and the default");
        Check(values.Skip(1).SequenceEqual(entries.Select(e => e.Id)), "worldconfig.json realworldPlace values equal the places' ids, in order (re-run tools/places/gen_place_options.py)");
        Check(values.Distinct().Count() == values.Count, "ids are unique");
        var lang = JObject.Parse(File.ReadAllText(Path.Combine(Root, "assets", "game", "lang", "worldconfig-en.json")));
        Check(entries.All(e => (string)lang["worldconfig-realworldPlace-" + e.Id] == $"{e.Place.Name} ({e.Place.State})"), "every place has its label 'Name (ST)'");
        Check((string)lang["worldconfig-realworldPlace-custom"] == "Custom: use the coordinates below", "custom label");
        Check(entries.Select(e => e.Place.State).SequenceEqual(entries.Select(e => e.Place.State).OrderBy(x => x, StringComparer.Ordinal)), "sorted by state");
        Check(entries.Any(e => e.Id == "or-alsea") && entries.Any(e => e.Id == "or-crater-lake"), "Alsea and Crater Lake ids");
        // every other attribute of the radius dropdown has a label too
        var rad = ((JArray)cfg["worldConfigAttributes"]).Cast<JObject>().First(a => (string)a["code"] == "realworldRadiusKm");
        Check((string)rad["default"] == "auto" && rad["values"].Select(v => (string)v).SequenceEqual(new[] { "auto", "25", "50", "100", "250", "500", "1000" }), "radius dropdown values");
        foreach (var v in rad["values"]) Check(lang["worldconfig-realworldRadiusKm-" + (string)v] != null, "radius label " + v);
    }

    static NameIndex Index()
    {
        var idx = NameIndex.Parse(File.ReadAllText(Path.Combine(Root, PlaceLookup.NamesAsset.Replace('/', Path.DirectorySeparatorChar))));
        return idx;
    }

    static void Names()
    {
        var places = Curated(); var idx = Index();
        Check(idx.Count > 50000, "name index has " + idx.Count + " names");
        var m = PlaceLookup.Find("Alsea", places, idx);
        Check(m != null && m.From == PlaceLookup.Source.Curated && m.State == "OR", "Alsea is the curated place");
        m = PlaceLookup.Find("Multnomah Falls", places, idx);
        Check(m != null && Math.Abs(m.Lat - 45.576) < 0.05 && Math.Abs(m.Lon + 122.115) < 0.05, "Multnomah Falls near 45.576, -122.115: " + m);
        m = PlaceLookup.Find("multnomah falls, or", places, idx);
        Check(m != null && m.State == "OR", "state suffix and case");
        m = PlaceLookup.Find("Multnomah Falls, WA", places, idx);
        Check(m != null && m.State == "WA" && m.Lat > 47, "the other Multnomah Falls in WA: " + m);
        m = PlaceLookup.Find("Bend, OR", places, idx);
        Check(m != null && m.State == "OR" && Math.Abs(m.Lat - 44.06) < 0.1, "Bend, OR");
        m = PlaceLookup.Find("Bend, CA", places, idx);
        Check(m != null && m.State == "CA" && m.Lat < 41, "Bend, CA is the town in California: " + m);
        m = PlaceLookup.Find("Bend", null, idx);
        Check(m != null && m.State == "OR" && m.Kind == "populated place", "Bend with no state: Oregon first: " + m);
        m = PlaceLookup.Find("Crater Lake", places, idx);
        Check(m != null && m.From == PlaceLookup.Source.Curated && Math.Abs(m.Lat - 42.9106) < 1e-4, "Crater Lake uses its arrival point: " + m);
        m = PlaceLookup.Find("Mount Hood", places, idx);
        Check(m != null && Math.Abs(m.Lat - 45.37) < 0.05, "Mount Hood: " + m);
        m = PlaceLookup.Find("Mt. Hood", places, idx);
        Check(m != null && Math.Abs(m.Lat - 45.37) < 0.05, "Mt. Hood: " + m);
        m = PlaceLookup.Find("Saint Helens", null, idx);
        Check(m != null, "Saint Helens ~ St. Helens: " + m);
        m = PlaceLookup.Find("Alsea (OR)", places, idx);
        Check(m != null && m.State == "OR", "label form");
        Check(PlaceLookup.Find("Qwertyville Nowhere", places, idx) == null, "unknown name");
        Check(PlaceLookup.Find("900 Court St NE, Salem, OR 97301", places, idx) == null, "an address is no name");
        Check(PlaceLookup.Find("", places, idx) == null && PlaceLookup.Find("   ", places, idx) == null, "empty text");
        foreach (var (text, lat, lon) in new[] { ("Reno, NV", 39.53, -119.81), ("Las Vegas, Nevada", 36.17, -115.14), ("Wheeler Peak, NV", 38.99, -114.31), ("Hoover Dam", 36.02, -114.74), ("Tonopah", 38.07, -117.23) })
        {
            m = PlaceLookup.Find(text, places, idx);
            Check(m != null && m.State == "NV" && Math.Abs(m.Lat - lat) < 0.1 && Math.Abs(m.Lon - lon) < 0.1, text + " is in Nevada: " + m);
        }
        foreach (var (text, lat, lon) in new[] { ("Boise, ID", 43.61, -116.20), ("Coeur d'Alene, Idaho", 47.68, -116.78), ("Borah Peak", 44.14, -113.78), ("Stanley, ID", 44.22, -114.94) })
        {
            m = PlaceLookup.Find(text, places, idx);
            Check(m != null && m.State == "ID" && Math.Abs(m.Lat - lat) < 0.1 && Math.Abs(m.Lon - lon) < 0.1, text + " is in Idaho: " + m);
        }
        // a feature only the GNIS has, ambiguity prefers the populated place
        m = PlaceLookup.Find("Springfield", null, idx);
        Check(m != null && m.Kind == "populated place" && m.State == "OR", "Springfield with the GNIS alone: Oregon populated place: " + m);
    }

    static void Resolver()
    {
        var places = Curated(); var idx = Index();
        var def = new WorldParams();
        StartResolver.GeocodeDelegate never = (string a, out double la, out double lo, out string mt, out string why) => { la = lo = 0; mt = null; why = null; throw new Exception("must not be called"); };
        var r = StartResolver.Resolve("or-crater-lake", "garbage", false, def.CenterLat, def.CenterLon, places, idx, never);
        Check(r.Kind == "place" && Math.Abs(r.Lat - 42.9106) < 1e-4 && r.Problem == null, "dropdown place overrides the box and uses its arrival point");
        r = StartResolver.Resolve("custom", "42.5, -122.5", false, def.CenterLat, def.CenterLon, places, idx, never);
        Check(r.Kind == "coordinates", "custom with coordinates");
        r = StartResolver.Resolve("custom", "Multnomah Falls", false, def.CenterLat, def.CenterLon, places, idx, never);
        Check(r.Kind == "name" && Math.Abs(r.Lat - 45.576) < 0.05, "name: " + r.How);
        r = StartResolver.Resolve("custom", "Nowhere Land", false, def.CenterLat, def.CenterLon, places, idx, never);
        Check(r.Kind == "default" && r.Lat == def.CenterLat && r.Problem != null && r.Problem.Contains("Nowhere Land"), "unknown text, lookup off: default with a message");
        r = StartResolver.Resolve("custom", "900 Court St NE, Salem, OR 97301", false, def.CenterLat, def.CenterLon, places, idx, never);
        Check(r.Kind == "default" && r.Problem.Contains("Street address lookup"), "address with the lookup off never calls the geocoder");
        string asked = null;
        StartResolver.GeocodeDelegate fake = (string a, out double la, out double lo, out string mt, out string why) => { asked = a; la = 44.9; lo = -123.0; mt = "900 COURT ST NE, SALEM, OR, 97301"; why = null; return true; };
        r = StartResolver.Resolve("custom", "900 Court St NE, Salem, OR 97301", true, def.CenterLat, def.CenterLon, places, idx, fake);
        Check(r.Kind == "address" && asked == "900 Court St NE, Salem, OR 97301" && r.Lat == 44.9, "address goes to the geocoder");
        asked = null;
        r = StartResolver.Resolve("custom", "Multnomah Falls", true, def.CenterLat, def.CenterLon, places, idx, fake);
        Check(r.Kind == "name" && asked == null, "a matched name is never sent out, even with the lookup on");
        r = StartResolver.Resolve("custom", "44.0, -123.0", true, def.CenterLat, def.CenterLon, places, idx, fake);
        Check(r.Kind == "coordinates" && asked == null, "coordinates are never sent out");
        StartResolver.GeocodeDelegate none = (string a, out double la, out double lo, out string mt, out string why) => { la = lo = 0; mt = null; why = "the Census geocoder found no match"; return false; };
        r = StartResolver.Resolve("custom", "1 Nowhere Rd", true, def.CenterLat, def.CenterLon, places, idx, none);
        Check(r.Kind == "default" && r.Lat == def.CenterLat && r.Problem.Contains("no match") && r.Problem.Contains("default"), "no match: default centre and a message: " + r.Problem);
        r = StartResolver.Resolve("or-no-such-place", "44.0, -123.0", false, def.CenterLat, def.CenterLon, places, idx, never);
        Check(r.Kind == "coordinates" && r.Problem != null && r.Problem.Contains("or-no-such-place"), "a place id that left the lists falls back to the box and says so");
        r = StartResolver.Resolve("custom", "", false, def.CenterLat, def.CenterLon, places, idx, never);
        Check(r.Kind == "default" && r.Lat == def.CenterLat, "empty box: default");
    }

    static void Census()
    {
        string json = "{\"result\":{\"input\":{},\"addressMatches\":[{\"matchedAddress\":\"900 COURT ST NE, SALEM, OR, 97301\",\"coordinates\":{\"x\":-123.0431,\"y\":44.9382},\"tigerLine\":{}},{\"matchedAddress\":\"other\",\"coordinates\":{\"x\":1,\"y\":2}}]}}";
        Check(CensusGeocoder.ParseResponse(json, out double lat, out double lon, out string m) && Math.Abs(lat - 44.9382) < 1e-9 && Math.Abs(lon + 123.0431) < 1e-9 && m.StartsWith("900 COURT"), "first match, x is longitude");
        Check(!CensusGeocoder.ParseResponse("{\"result\":{\"addressMatches\":[]}}", out _, out _, out _), "no matches");
        Check(!CensusGeocoder.ParseResponse("<html>error</html>", out _, out _, out _), "not json");
        Check(!CensusGeocoder.ParseResponse("{\"errors\":[\"x\"]}", out _, out _, out _), "an error object");
        string url = CensusGeocoder.BuildUrl("900 Court St NE, Salem, OR 97301");
        Check(url.StartsWith("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=900%20Court%20St%20NE%2C%20Salem%2C%20OR%2097301&benchmark=Public_AR_Current&format=json"), "url: " + url);
    }

    static void Auto()
    {
        double lat = 44.38139, lon = -123.59639;
        var near = new HashSet<string>(AutoRadius.CellsFor(lat, lon, 300));
        // everything within 300 km installed, the rest not offered by any release: as big as possible
        Func<string, AutoRadius.Cell> allOk = c => near.Contains(c) ? AutoRadius.Cell.Installed : AutoRadius.Cell.NotOffered;
        double r = AutoRadius.Choose(lat, lon, allOk, 1000, out string why);
        Near(r, 1000, "all installed or not offered gives the cap");
        // a cell a release has but that is not installed, 500 km out, stops the growth
        var ring = AutoRadius.CellsFor(lat, lon, 520).Except(AutoRadius.CellsFor(lat, lon, 480)).ToList();
        string blocker = ring.First(c => !near.Contains(c));
        Func<string, AutoRadius.Cell> oneMissing = c => c == blocker ? AutoRadius.Cell.Blocking : allOk(c);
        r = AutoRadius.Choose(lat, lon, oneMissing, 1000, out why);
        Check(r >= 475 && r < 525 && r % 5 == 0, "one missing cell stops the growth near 500 km: " + r + " (" + why + ")");
        Check(!AutoRadius.CellsFor(lat, lon, r).Contains(blocker), "the chosen world does not include the missing cell");
        Check(AutoRadius.CellsFor(lat, lon, r + 5).Contains(blocker), "the next 5 km would");
        // unknown availability (no cached manifest) counts as missing: that is Cell.Blocking by FromStatus
        var st = new DataRelease.Status();
        foreach (var c in near) st.Installed.Add((c, 1000));
        foreach (var c in AutoRadius.CellsFor(lat, lon, 1000).Except(near)) st.Unknown.Add(c);
        r = AutoRadius.Choose(lat, lon, AutoRadius.FromStatus(st), 1000, out why);
        Check(r >= 250 && r <= 330, "unknown cells beyond 300 km stop it there: " + r + " (" + why + ")");
        // the same status with the cells known to be absent from every release
        st.NotInRelease.AddRange(st.Unknown); st.Unknown.Clear();
        Near(AutoRadius.Choose(lat, lon, AutoRadius.FromStatus(st), 1000, out _), 1000, "absent cells do not stop it");
        // no release configured: unknown cells cannot be downloaded, so they do not stop it
        var st0 = new DataRelease.Status();
        foreach (var c in near) st0.Installed.Add((c, 1000));
        st0.Unknown.AddRange(AutoRadius.CellsFor(lat, lon, 1000).Except(near));
        Near(AutoRadius.Choose(lat, lon, AutoRadius.FromStatus(st0, true), 1000, out _), 1000, "no release configured: unknown is not offered");
        // a release has them but they are not installed
        st.NotInRelease.Clear(); st.Missing.AddRange(AutoRadius.CellsFor(lat, lon, 1000).Except(near).Select(c => (c, 5000L)));
        r = AutoRadius.Choose(lat, lon, AutoRadius.FromStatus(st), 1000, out _);
        Check(r >= 250 && r <= 330, "missing cells stop it: " + r);
        // nothing installed: the usual 100 km
        Near(AutoRadius.Choose(lat, lon, c => AutoRadius.Cell.NotOffered, 1000, out why), 100, "nothing installed at all");
        Near(AutoRadius.Choose(lat, lon, c => AutoRadius.Cell.Blocking, 1000, out why), 100, "nothing installed, all downloadable");
        // the centre's own cell is missing but other data is installed: the usual 100 km, not a 5 km world
        var centre = AutoRadius.CellsFor(lat, lon, 5);
        Near(AutoRadius.Choose(lat, lon, c => centre.Contains(c) ? AutoRadius.Cell.Blocking : AutoRadius.Cell.Installed, 1000, out why), 100, "centre not installed");
        Check(AutoRadius.CellsFor(lat, lon, 25).Count <= AutoRadius.CellsFor(lat, lon, 100).Count, "more radius, more cells");
    }

    static TreeAttribute Wc(params string[] kv)
    {
        var t = new TreeAttribute();
        for (int i = 0; i < kv.Length; i += 2) t.SetString(kv[i], kv[i + 1]);
        return t;
    }

    static void FormOptions()
    {
        // an existing world's kind of form: a numeric radius and a coordinate centre read exactly as before
        var p = WorldParams.FromConfig(Wc("realworldCenter", "44.5, -123.2", "realworldRadiusKm", "610", "realworldSpawnRadiusKm", "10"), out string problem, out var req);
        Near(p.CenterLat, 44.5, "lat"); Near(p.CenterLon, -123.2, "lon"); Near(p.RadiusKm, 610, "radius"); Near(p.SpawnRadiusKm, 10, "spawn");
        Check(problem == null && !req.RadiusAuto && req.CenterText == null && req.PlaceId == "custom" && !req.AddressLookup, "numeric form needs no resolving");
        p = WorldParams.FromConfig(Wc("realworldCenter", "44.5, -123.2", "realworldRadiusKm", "5", "realworldSpawnRadiusKm", "10"), out problem, out req);
        Near(p.SpawnRadiusKm, 5, "spawn clamped to a small radius as before"); Check(problem != null, "and reported as before");
        p = WorldParams.FromConfig(Wc("realworldCenter", "44.5, -123.2", "realworldRadiusKm", "5000"), out problem, out req);
        Near(p.RadiusKm, 1000, "radius clamped as before"); Check(problem != null, "clamping reported");
        p = WorldParams.FromConfig(Wc("realworldRadiusKm", "auto"), out problem, out req);
        Check(req.RadiusAuto && problem == null, "auto"); p = WorldParams.FromConfig(Wc("realworldRadiusKm", "AUTO "), out problem, out req); Check(req.RadiusAuto, "Auto in any case");
        p = WorldParams.FromConfig(new TreeAttribute(), out problem, out req);
        Check(req.RadiusAuto && Math.Abs(p.CenterLat - 44.38139) < 1e-9, "nothing set: auto and the default centre");
        p = WorldParams.FromConfig(Wc("realworldCenter", "Multnomah Falls", "realworldPlace", "or-alsea", "realworldAddressLookup", "true"), out problem, out req);
        Check(req.CenterText == "Multnomah Falls" && req.PlaceId == "or-alsea" && req.AddressLookup && problem == null, "text and place are left for the first start");
        p = WorldParams.FromConfig(Wc("realworldRadiusKm", "abc"), out problem, out req);
        Check(req.RadiusAuto && problem != null && p.RadiusKm == 100, "an unreadable radius is auto with a problem");
    }

    static void OwnFiles()
    {
        var own = new PlaceLookup.OwnFiles(Root, false);
        Check(own.List(PlaceLookup.PlacesFolder, ".json").Count == States.All.Length, "a places file for every state");
        Check(own.ReadText(PlaceLookup.NamesAsset) != null && own.ReadText("assets/nope.txt") == null, "read own files");
        string zip = Path.Combine(Path.GetTempPath(), "rw-test-" + Guid.NewGuid().ToString("N") + ".zip");
        try
        {
            using (var z = System.IO.Compression.ZipFile.Open(zip, System.IO.Compression.ZipArchiveMode.Create))
            {
                foreach (var f in own.List(PlaceLookup.PlacesFolder, ".json")) System.IO.Compression.ZipFileExtensions.CreateEntryFromFile(z, Path.Combine(Root, f.Replace('/', Path.DirectorySeparatorChar)), f);
            }
            var oz = new PlaceLookup.OwnFiles(zip, true);
            Check(PlaceLookup.LoadCurated(oz, null).All.Count == 555, "places read from a zip mod");
        }
        finally { try { File.Delete(zip); } catch (Exception) { } }
    }

    static void SurfaceIsletTests()
    {
        // a synthetic coast (x east, z south, blocks): sea everywhere; cliff (2) for x >= 300; a 30 x 30 m flat of low land (1) at
        // 30..60, a low shelf joined to the cliff at 240..300, a big low flat (200 m) at z 400..600, a flat with a rock (2) in it
        int Zone(double x, double z)
        {
            if (x >= 300) return 2;
            if (x >= 240 && x < 300 && z >= 0 && z < 30) return 1;
            if (x >= 30 && x < 60 && z >= 0 && z < 30) return 1;
            if (x >= 30 && x < 230 && z >= 400 && z < 600) return 1;
            if (x >= 30 && x < 60 && z >= 100 && z < 130) return x >= 45 && z >= 115 ? 2 : 1;
            if (x >= 90 && x < 93 && z >= 0 && z < 3) return 1;   // a single lattice cell
            return 0;
        }
        var isl = new RealWorld.Terrain.SurfaceIslets(Zone);
        Check(isl.IsIslet(45, 15, false), "a small flat ringed by sea is an islet");
        Check(isl.IsIslet(31, 1, false) && isl.IsIslet(58, 28, false), "its corners too");
        Check(!isl.IsIslet(270, 15, false), "a shelf joined to the cliff is not");
        Check(!isl.IsIslet(100, 500, false), "a big flat (over two hectares) is not");
        Check(!isl.IsIslet(100, 500, false), "and again, from the cache");
        Check(!isl.IsIslet(35, 105, false), "a flat with a rock in it (higher ground) is not");
        Check(isl.IsIslet(91, 1, false), "a single lattice cell is an islet");
        Check(isl.IsIslet(61.5, 15, false), "a column at an islet's edge, over a sea cell, goes with it");
        Check(!isl.IsIslet(299, 50, false), "a column over a sea cell beside the cliff stays");
        Check(!isl.IsIslet(45, 15, true), "a basin's ground is never an islet");
        var small = new RealWorld.Terrain.SurfaceIslets(Zone, 10);
        Check(!small.IsIslet(45, 15, false) && small.IsIslet(91, 1, false), "with a lower limit (the sea rocks') only the smallest pieces count");
        Check(RealWorld.Worldgen.SurfacePass.Washed(RealWorld.Worldgen.SurfacePass.RockTop, 4) == RealWorld.Worldgen.SurfacePass.ShoreRock, "a sea rock's top 4 blocks up is washed bare");
        Check(RealWorld.Worldgen.SurfacePass.Washed(RealWorld.Worldgen.SurfacePass.RockTop, 20) == RealWorld.Worldgen.SurfacePass.RockTop, "a stack's top 20 blocks up keeps its grass");
        Check(RealWorld.Worldgen.SurfacePass.Washed(RealWorld.Worldgen.SurfacePass.Sand, 4) == RealWorld.Worldgen.SurfacePass.Sand, "sand stays sand");
        // the wait for a forced chunk column (more than one worldgen thread): how long it may stand still
        Check(RealWorld.Worldgen.ForcedLoadGuard.Working(0, 11000) && !RealWorld.Worldgen.ForcedLoadGuard.Working(0, 13000), "with no thread in a pass, worldgen is stuck after the game's own 12 seconds");
        Check(RealWorld.Worldgen.ForcedLoadGuard.Working(1, 60000), "a pass that takes a minute is slow, not stuck");
        Check(!RealWorld.Worldgen.ForcedLoadGuard.Working(1, 6 * 60000), "a pass that takes over five minutes is stuck");
        // the waiting thread asks all the time, also in the instant a long pass ends: never "nothing has happened for 20 seconds"
        {
            var any = System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic;
            var guard = typeof(RealWorld.Worldgen.ForcedLoadGuard);
            var last = guard.GetField("lastStep", any); var count = guard.GetField("running", any);
            var passEnd = guard.GetMethod("PassEnd", any).CreateDelegate<Action<bool>>();
            int go = 0, seen = 0, stop = 0; const int rounds = 200000;
            var ender = new System.Threading.Thread(() =>
            {
                for (int i = 1; i <= rounds; i++)
                {
                    while (System.Threading.Volatile.Read(ref go) < i) if (System.Threading.Volatile.Read(ref stop) != 0) return;
                    passEnd(true);
                    System.Threading.Volatile.Write(ref seen, i);
                }
            });
            ender.Start();
            int early = 0;
            for (int i = 1; i <= rounds; i++)
            {
                last.SetValue(null, Environment.TickCount64 - 20000); count.SetValue(null, 1);
                System.Threading.Volatile.Write(ref go, i);
                while (System.Threading.Volatile.Read(ref seen) < i) if (RealWorld.Worldgen.ForcedLoadGuard.Now() != int.MinValue) early++;
            }
            stop = 1; ender.Join();
            Check(early == 0, $"the end of a long pass never looks like a stuck one (seen {early} times)");
        }
    }

    static void EphemeralLakesTests()
    {
        var sq = RealWorld.Terrain.EphemeralLakes.Parse(JObject.Parse("{\"lakes\":[{\"name\":\"a\",\"mode\":\"dry\",\"rings\":[[[0,0],[2,0],[2,2],[0,2],[0,0]]]},{\"name\":\"b\",\"mode\":\"shallow\",\"rings\":[[[10,10],[12,10],[12,12],[10,12],[10,10]]]}]}"));
        Check(sq.At(1, 1, out bool sh) && !sh, "ephemeral: inside a dry outline");
        Check(sq.At(11, 11, out sh) && sh, "ephemeral: inside a shallow outline");
        Check(!sq.At(5, 5, out _) && !sq.At(3, 1, out _), "ephemeral: outside");
        var real = RealWorld.Terrain.EphemeralLakes.Parse(JObject.Parse(File.ReadAllText(Path.Combine(Root, "assets", "realworld", "config", "ephemeral-lakes.json"))));
        Check(real.At(35.237, -119.896, out sh) && !sh, "Soda Lake (Carrizo) is a dry bed");
        Check(real.At(42.379, -118.605, out sh) && !sh, "Alvord Lake is a dry bed");
        Check(real.At(42.82, -120.74, out sh) && sh, "Summer Lake keeps a sheet of water");
        Check(!real.At(42.65, -120.22, out _), "Lake Abert (perennial) is not listed");
        Check(!real.At(42.945, -122.11, out _), "Crater Lake is not listed");
    }
}
