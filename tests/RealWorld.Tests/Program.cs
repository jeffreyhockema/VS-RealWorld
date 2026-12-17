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

    static int Main()
    {
        Root = AppContext.BaseDirectory;
        while (Root != null && !File.Exists(Path.Combine(Root, "worldconfig.json"))) Root = Path.GetDirectoryName(Root);
        if (Root == null) { Console.WriteLine("repository root (worldconfig.json) not found"); return 2; }
        Coordinates(); Keys(); Dropdown(); Names(); Resolver(); Census(); Auto(); FormOptions(); OwnFiles(); EphemeralLakesTests(); SurfaceIsletTests();
        BirdTests.Run(Root, Check);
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
        PlaceLookup.SplitState("Bend, Idaho", out n, out s); Check(s == null && n == "Bend, Idaho", "other states are not a suffix");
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
        Check(places.All.Count == 356, "356 curated places, found " + places.All.Count);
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
        Check(!req.RadiusAuto && problem != null && p.RadiusKm == 610, "an unreadable radius is the old default with a problem");
    }

    static void OwnFiles()
    {
        var own = new PlaceLookup.OwnFiles(Root, false);
        Check(own.List(PlaceLookup.PlacesFolder, ".json").Count == 3, "three place files");
        Check(own.ReadText(PlaceLookup.NamesAsset) != null && own.ReadText("assets/nope.txt") == null, "read own files");
        string zip = Path.Combine(Path.GetTempPath(), "rw-test-" + Guid.NewGuid().ToString("N") + ".zip");
        try
        {
            using (var z = System.IO.Compression.ZipFile.Open(zip, System.IO.Compression.ZipArchiveMode.Create))
            {
                foreach (var f in own.List(PlaceLookup.PlacesFolder, ".json")) System.IO.Compression.ZipFileExtensions.CreateEntryFromFile(z, Path.Combine(Root, f.Replace('/', Path.DirectorySeparatorChar)), f);
            }
            var oz = new PlaceLookup.OwnFiles(zip, true);
            Check(PlaceLookup.LoadCurated(oz, null).All.Count == 356, "places read from a zip mod");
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
