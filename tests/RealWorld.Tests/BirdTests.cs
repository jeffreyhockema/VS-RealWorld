using System;
using System.IO;
using Newtonsoft.Json;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using BirdHabitat = RealWorldAssets.Birds.World.Habitat;

// Tests of the birds in Real World Asset Pack: habitat scoring and the species files. Called from Program.Main.
static class BirdTests
{
    public static void Run(string root, Action<bool, string> check)
    {
        HabitatTests(check);
        SpeciesFiles(root, check);
    }

    static HabitatSample Here(double temp) => new HabitatSample
    {
        Temp = temp, Rain = 0.5, Forest = 0.5, Daylight = 1, ElevationM = 100, Hour = 12, Month = 6, Lat = double.NaN,
    };

    static SpeciesDef Bird(double[] tol, double[] opt) => new SpeciesDef
    {
        Habitat = new HabitatDef { Temp = tol, TempOpt = opt, Rain = null, Forest = null, Elevation = null, Months = null, Water = "none", Abundance = 1 },
    };

    static void HabitatTests(Action<bool, string> check)
    {
        var sp = Bird(new[] { 0.0, 30.0 }, new[] { 10.0, 20.0 });
        check(Math.Abs(BirdHabitat.Score(sp, Here(15)) - 1) < 1e-9, "bird: optimum temperature scores 1");
        check(BirdHabitat.Score(sp, Here(-5)) == 0 && BirdHabitat.Score(sp, Here(35)) == 0, "bird: outside the tolerated temperature scores 0");
        double edge = BirdHabitat.Score(sp, Here(5));
        check(edge > 0.35 && edge < 1, "bird: between tolerance and optimum fades, " + edge);
        check(Math.Abs(BirdHabitat.Score(Bird(new[] { 0.0, 30.0 }, null), Here(5)) - 1) < 1e-9, "bird: no optimum band scores 1 inside the range");
        // the null-tolerance case: an optimum without a tolerated range used to throw
        double v = -1;
        try { v = BirdHabitat.Score(Bird(null, new[] { 10.0, 20.0 }), Here(5)); } catch (Exception e) { check(false, "bird: null tolerance threw " + e.GetType().Name); }
        check(v == 1, "bird: optimum without tolerance does not throw and scores 1, " + v);
        var water = Bird(new[] { 0.0, 30.0 }, null); water.Habitat.Water = "required";
        check(BirdHabitat.Score(water, Here(15)) == 0, "bird: water-required species does not live away from water");
        var noct = Bird(new[] { 0.0, 30.0 }, null); noct.Activity.Cycle = "nocturnal";
        check(BirdHabitat.Score(noct, Here(15)) < 0.1, "bird: a nocturnal species is rare by day");
        var lat = Bird(new[] { 0.0, 30.0 }, null); lat.Habitat.Lat = new[] { 42.0, 49.0 };
        var south = Here(15); south.Lat = 38;
        var north = Here(15); north.Lat = 45;
        check(BirdHabitat.Score(lat, south) == 0 && BirdHabitat.Score(lat, north) == 1, "bird: latitude band");
        // an ordinary world has no latitude: the year's mean climate keeps a species to its own country
        var meadow = Bird(new[] { -10.0, 34.0 }, new[] { 4.0, 24.0 });
        HabitatSample Year(double annual) { var h = Here(15); h.AnnualTemp = annual; h.HasAnnualTemp = true; return h; }
        check(BirdHabitat.Score(meadow, Year(10)) == 1 && BirdHabitat.Score(meadow, Year(-2)) == 1, "bird: a mild or cool year's mean suits a meadow bird");
        check(BirdHabitat.Score(meadow, Year(-15)) == 0, "bird: an arctic year's mean does not (a warm summer day alone would)");
        check(BirdHabitat.Score(meadow, Year(30)) == 0 && BirdHabitat.Score(meadow, Year(26)) > 0 && BirdHabitat.Score(meadow, Year(26)) < 1, "bird: a hot year's mean does not, a warm one fades");
        var realWorld = Year(-15); realWorld.Lat = 40;
        check(BirdHabitat.Score(meadow, realWorld) == 1, "bird: where there is a latitude (a Real World world) the year's mean is not used");
        check(BirdHabitat.Score(meadow, Here(15)) == 1, "bird: a spot whose year's mean was not read is not held to it");
    }

    static void SpeciesFiles(string root, Action<bool, string> check)
    {
        string dir = Path.Combine(root, "realworldassets", "assets", "realworldassets", "config", "birds");
        var files = Directory.GetFiles(dir, "*.json");
        check(files.Length >= 20, "bird: species files found, " + files.Length);
        var ids = new System.Collections.Generic.HashSet<string>();
        foreach (var f in files)
        {
            string name = Path.GetFileNameWithoutExtension(f);
            SpeciesDef d = null;
            try { d = JsonConvert.DeserializeObject<SpeciesDef>(File.ReadAllText(f)); }
            catch (Exception e) { check(false, $"bird: {name}.json parses: {e.Message}"); continue; }
            check(d != null && d.Id == name, $"bird: {name}.json has id '{d?.Id}'");
            if (d == null) continue;
            check(ids.Add(d.Id), $"bird: {name} id is unique");
            check(d.Forms != null && d.Forms.Length > 0, $"bird: {name} has forms");
            check(d.Flight != null && d.Flight.Cruise > 0 && d.Flight.Max >= d.Flight.Cruise, $"bird: {name} flight speeds");
            check(d.Flight?.SoarHeight != null && d.Flight.SoarHeight.Length == 2 && d.Flight.Altitude != null && d.Flight.Altitude.Length == 2, $"bird: {name} flight ranges");
            var h = d.Habitat;
            check(h != null && h.Temp != null && h.Temp.Length == 2 && h.Temp[0] < h.Temp[1], $"bird: {name} temperature range");
            check(h != null && (h.Months == null || h.Months.Length == 12), $"bird: {name} 12 months");
            check(h != null && h.Abundance > 0, $"bird: {name} abundance");
            var s = Here(15);
            check(h == null || BirdHabitat.Score(d, s) >= 0, $"bird: {name} scores without throwing");
        }
    }
}
