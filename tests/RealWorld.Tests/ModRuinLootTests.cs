using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using RealWorld.Terrain;
using RealWorld.Worldgen;
using Vintagestory.API.Datastructures;

/// <summary>Other mods' loot in the ruins (docs/RUINLOOT-CONTRACT.md): the file, the kinds of building, the settings and the rolls.</summary>
static class ModRuinLootTests
{
    const string File = @"{ ""version"": 1, ""entries"": [
        { ""code"": ""fuelmod:can"", ""kinds"": [""home""], ""chance"": 0.02, ""attributes"": { ""fill"": { ""min"": 2, ""max"": 12 } }, ""group"": ""can"", ""scaleBy"": ""fuelmod:mult"" },
        { ""code"": ""bigcan"", ""kinds"": [""farm"", ""garage"", ""house""], ""chance"": 1, ""min"": 2, ""max"": 5, ""group"": ""can"", ""scaleBy"": [""fuelmod:mult"", ""fuelmod:big""],
          ""attributes"": { ""a"": 5, ""b"": 5.0, ""c"": ""red"", ""d"": true, ""e"": { ""min"": 1, ""max"": 3, ""int"": true } } } ] }";

    public static void Run(Action<bool, string> check)
    {
        Reading(check); Kinds(check); Settings(check); Rolls(check); With(check);
    }

    static ModRuinLoot Loot(string json, out List<string> problems, string domain = "fuelmod")
    {
        problems = new List<string>();
        var l = new ModRuinLoot(ModRuinLoot.Parse(domain, json, problems));
        l.ApplySettings(new TreeAttribute());
        return l;
    }

    static void Reading(Action<bool, string> check)
    {
        var l = Loot(File, out var problems);
        check(problems.Count == 0 && l.Entries.Count == 2, "ruin loot: a good file is read without complaint: " + string.Join("; ", problems));
        check(l.Entries[1].Code == "fuelmod:bigcan" && l.Entries[1].ScaleBy.Count == 2 && l.Entries[0].Min == 1 && l.Entries[0].Max == 1, "ruin loot: a code without a domain is the mod's own, and the defaults hold");
        check(Loot("{ not json", out problems).Entries.Count == 0 && problems.Count == 1, "ruin loot: a broken file is named and ignored");
        check(Loot("{ \"version\": 2, \"entries\": [] }", out problems).Entries.Count == 0 && problems.Count == 1, "ruin loot: a newer version is not guessed at");
        check(Loot("{ \"entries\": [] }", out problems).Entries.Count == 0 && problems.Count == 1, "ruin loot: nor a missing one");
        l = Loot(@"{ ""version"": 1, ""entries"": [ { ""kinds"": [""home""], ""chance"": 0.1 }, { ""code"": ""x"", ""chance"": 0.1 }, { ""code"": ""x"", ""kinds"": [""home""], ""chance"": 3 },
            { ""code"": ""x"", ""kinds"": [""home""], ""chance"": 0.1, ""min"": 4, ""max"": 2 }, { ""code"": ""x"", ""kinds"": [""home""], ""chance"": ""often"" }, 7,
            { ""code"": ""x"", ""kinds"": [""home""], ""chance"": 0.1, ""attributes"": { ""y"": [1] } }, { ""code"": ""good"", ""kinds"": [""home"", ""castle"", ""fuel""], ""chance"": 0.1 } ] }", out problems);
        check(l.Entries.Count == 1 && l.Entries[0].Code == "fuelmod:good" && problems.Count == 8, "ruin loot: bad entries are left out one by one, the good one stays: " + string.Join("; ", problems));
        check(problems.Last().Contains("castle") && !problems.Last().Contains("fuel"), "ruin loot: an unknown kind is named, a known one is not");
    }

    static void Kinds(Action<bool, string> check)
    {
        bool Has(string kind, byte cls, double area, int uses = 0)
        {
            var l = Loot($"{{ \"version\": 1, \"entries\": [ {{ \"code\": \"x\", \"kinds\": [\"{kind}\"], \"chance\": 1 }} ] }}", out _);
            return l.Roll(1, ModRuinLoot.KindsOf(cls, area, uses)) != null;
        }
        check(Has("home", BuildingLines.ClassHouse, 900) && Has("home", BuildingLines.ClassApartments, 900) && Has("home", BuildingLines.ClassOther, 400) && !Has("home", BuildingLines.ClassOther, 401), "ruin loot: a home is a house, flats, or a small building of unknown use");
        check(Has("big", BuildingLines.ClassOther, 401) && !Has("big", BuildingLines.ClassIndustrial, 5000) && Has("small", BuildingLines.ClassOther, 50), "ruin loot: big and small are the untagged ones");
        check(Has("farm", BuildingLines.ClassFarm, 50) && Has("civic", BuildingLines.ClassCivic, 50) && Has("commercial", BuildingLines.ClassCommercial, 50) && Has("industrial", BuildingLines.ClassIndustrial, 50) && !Has("house", BuildingLines.ClassFarm, 50), "ruin loot: the tagged classes");
        int wrong = 0;
        for (int u = 0; u < BuildingUses.Names.Length; u++)
            for (int v = -1; v < BuildingUses.Names.Length; v++)
                if (Has(BuildingUses.Names[u], BuildingLines.ClassCommercial, 100, v < 0 ? 0 : 1 << v) != (u == v)) wrong++;
        check(wrong == 0, "ruin loot: a building's use matches its own kind and no other");
        check(Has("commercial", BuildingLines.ClassCommercial, 100, 1) && Has("farm", BuildingLines.ClassFarm, 40, 1 << 8), "ruin loot: a petrol station is still commercial and a garage still a farm building");
    }

    static void With(Action<bool, string> check)
    {
        const string guns = @"{ ""version"": 1, ""entries"": [
            { ""code"": ""round-a"", ""kinds"": [""home""], ""chance"": 0.5, ""group"": ""rounds"" },
            { ""code"": ""gun"", ""kinds"": [""home""], ""chance"": 0.4, ""group"": ""gun"", ""with"": [
                { ""code"": ""round-b-plain"", ""chance"": 1, ""group"": ""rounds"", ""scaleBy"": ""plain"" },
                { ""code"": ""round-b"", ""chance"": 0.8, ""min"": 2, ""max"": 5, ""group"": ""rounds"" }, { ""code"": ""case"", ""chance"": 0.25 } ] } ] }";
        var l = Loot(guns, out var problems);
        check(problems.Count == 0 && l.Entries.Count == 2 && l.Entries[1].With.Count == 3, "ruin loot, with: read");
        void Set(params (string key, float v)[] set) { var c = new TreeAttribute(); foreach (var (k, v) in set) c.SetFloat(k, v); l.ApplySettings(c); }
        Set(("plain", 0));
        int n = 100000, gun = 0, own = 0, cases = 0, loose = 0, wrong = 0; var sizes = new HashSet<int>();
        for (int k = 0; k < n; k++)
        {
            var f = l.Roll(k * 104729, 1) ?? new List<ModRuinLoot.Find>();
            bool Has(string c) => f.Exists(x => x.Entry.Code == "fuelmod:" + c);
            if (Has("round-b-plain") || Has("round-a") && Has("round-b") || !Has("gun") && (Has("round-b") || Has("case"))) wrong++;
            if (Has("round-a")) loose++;
            if (!Has("gun")) continue;
            gun++;
            if (f[0].Entry.Code != "fuelmod:gun" || Has("round-b") && f[1].Entry.Code != "fuelmod:round-b") wrong++;
            if (Has("round-b")) { own++; sizes.Add(f.Find(x => x.Entry.Code == "fuelmod:round-b").Size); }
            if (Has("case")) cases++;
        }
        bool About(double got, double want) => Math.Abs(got - want) < 0.01;
        check(wrong == 0, "ruin loot, with: only beside its find, first in the chest, and never with loose ones of the same group");
        check(About(gun / (double)n, 0.4) && About(own / (double)gun, 0.8) && About(cases / (double)gun, 0.25) && About(loose / (double)n, 0.5 * (1 - 0.4 * 0.8)) && sizes.SetEquals(new[] { 2, 3, 4, 5 }),
            $"ruin loot, with: at its own chances ({gun}, {own}, {cases}, {loose})");
        Set((ModRuinLoot.WorldKey, 0.5f), ("plain", 1));
        check(About(l.Entries[1].Scaled, 0.2) && l.Entries[1].With[1].Scaled == 0.8, "ruin loot, with: our setting counts once, for the find");
        gun = own = 0;
        for (int k = 0; k < 20000; k++) if (l.Roll(k * 104729, 1) is { } f && f.Exists(x => x.Entry.Code == "fuelmod:gun")) { gun++; if (f.Exists(x => x.Entry.Code == "fuelmod:round-b-plain") && f.Count(x => x.Entry.Group == "rounds") == 1) own++; }
        check(gun > 0 && gun == own, "ruin loot, with: of one group only the first, at chance 1 always");
        Loot(@"{ ""version"": 1, ""entries"": [ { ""code"": ""x"", ""kinds"": [""home""], ""chance"": 1, ""with"": [ { ""code"": ""y"" } ] }, { ""code"": ""x"", ""kinds"": [""home""], ""chance"": 1, ""with"": {} } ] }", out problems);
        check(problems.Count == 2 && problems[0].Contains("with"), "ruin loot, with: a bad one is named: " + string.Join("; ", problems));
    }

    static void Settings(Action<bool, string> check)
    {
        var l = Loot(File, out _);
        double Scaled(int entry, params (string key, IAttribute v)[] set)
        {
            var c = new TreeAttribute();
            foreach (var (k, v) in set) c[k] = v;
            l.ApplySettings(c);
            return l.Entries[entry].Scaled;
        }
        check(Scaled(0) == 0.02, "ruin loot: without settings the chance is the file's");
        check(Scaled(0, ("fuelmod:mult", new FloatAttribute(0))) == 0 && Scaled(1, ("fuelmod:mult", new FloatAttribute(1)), ("fuelmod:big", new IntAttribute(0))) == 0, "ruin loot: 0 in any of an entry's settings turns it off");
        check(Math.Abs(Scaled(0, ("fuelmod:mult", new FloatAttribute(2)), (ModRuinLoot.WorldKey, new StringAttribute("0.5"))) - 0.02) < 1e-9, "ruin loot: our setting is text, theirs a number, and both count");
        check(Scaled(0, (ModRuinLoot.WorldKey, new StringAttribute("0"))) == 0 && Scaled(1, (ModRuinLoot.WorldKey, new StringAttribute("4"))) == 1, "ruin loot: none, and never over certain");
        check(Scaled(0, ("fuelmod:mult", new FloatAttribute(-3))) == 0 && Scaled(0, ("fuelmod:mult", new FloatAttribute(float.NaN))) == 0.02, "ruin loot: a negative is 0, a number that is none is ignored");
        // the game writes a world's configuration as JSON when its Edit screen opens
        var t = new TreeAttribute(); t.SetFloat("outdoorpower:ruinLootMult", 0.5f); t.SetString(ModRuinLoot.WorldKey, "0.5");
        try { check((float)JObject.Parse(t.ToJsonToken())["outdoorpower:ruinLootMult"] == 0.5f, "ruin loot: a setting's name with a colon survives the Edit screen's JSON"); }
        catch (Exception e) { check(false, "ruin loot: a setting's name with a colon breaks the Edit screen's JSON: " + e.Message + " in " + t.ToJsonToken()); }
    }

    static void Rolls(Action<bool, string> check)
    {
        var l = Loot(File, out _);
        int home = ModRuinLoot.KindsOf(BuildingLines.ClassOther, 100), house = ModRuinLoot.KindsOf(BuildingLines.ClassHouse, 100), n = 200000, got = 0, both = 0;
        var rnd = new Random(7);
        double least = 99, most = 0, sum = 0;
        for (int k = 0; k < n; k++)
        {
            int seed = rnd.Next(int.MinValue, int.MaxValue);
            var f = l.Roll(seed, home);
            if (f != null)
            {
                got++;
                var t = new TreeAttribute(); f[0].SetAttributes(t);
                double fill = t.GetFloat("fill", -1); least = Math.Min(least, fill); most = Math.Max(most, fill); sum += fill;
            }
            if (l.Roll(seed, house).Count > 1) both++;
        }
        check(Math.Abs(got / (double)n - 0.02) < 0.002, $"ruin loot: a chance of 0.02 is 2 in 100 buildings ({got} of {n})");
        check(least >= 2 && least < 2.3 && most <= 12 && most > 11.7 && Math.Abs(sum / got - 7) < 0.3, $"ruin loot: the fill runs from least to most ({least:0.00} to {most:0.00}, mean {sum / got:0.00})");
        check(both == 0, "ruin loot: one of a group at most");
        var sizes = new HashSet<int>(); var whole = new HashSet<int>();
        for (int k = 0; k < 500; k++)
        {
            var f = l.Roll(k * 7919, ModRuinLoot.KindsOf(BuildingLines.ClassFarm, 100))[0];
            var t = new TreeAttribute(); f.SetAttributes(t);
            sizes.Add(f.Size); whole.Add(t.GetInt("e", -1));
            if (k == 0) check(t["a"] is IntAttribute && t["b"] is FloatAttribute && t.GetString("c") == "red" && t.GetBool("d"), "ruin loot: fixed attributes keep their type");
        }
        check(sizes.SetEquals(new[] { 2, 3, 4, 5 }) && whole.SetEquals(new[] { 1, 2, 3 }), "ruin loot: whole numbers run from min to max, both included");
        var a = l.Roll(12345, house)[0]; var b = Loot(File, out _).Roll(12345, house)[0];
        check(a.Entry.Code == b.Entry.Code && a.Size == b.Size, "ruin loot: the same building holds the same");
        // two mods with the same file do not find their things in the same houses
        var other = Loot(File, out _, "othermod"); int same = 0;
        for (int k = 0; k < n; k++) if (l.Roll(k * 104729, home) != null && other.Roll(k * 104729, home) != null) same++;
        check(same < n * 0.0008, $"ruin loot: two mods' finds do not follow each other ({same})");
    }
}
