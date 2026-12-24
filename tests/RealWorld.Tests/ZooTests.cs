using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Newtonsoft.Json.Linq;
using RealWorldAssets.Zoo;

/// <summary>The zoo's site plan: the same plan every time, and the same plan whichever way the lookups are made.</summary>
static class ZooTests
{
    /// <summary>The plan's digest from the catalogue of 2026-12-21 (21ddcea4: homes for the round 2 animals and birds), the zoo without
    /// the halls (the museum has its own site). Set from the test on 2026-12-22 in the code review; this plan has not yet been looked at
    /// in the game (the one of 2026-12-18, 015F7E17C9E69288, was).</summary>
    const string PlanDigest = "BA9796969CB16C7B";

    public static void Run(string root, Action<bool, string> check)
    {
        string file = Path.Combine(root, "realworldassets", "assets", "realworldassets", "config", "zoo.json");
        if (!File.Exists(file)) { check(false, "zoo.json found for the plan test"); return; }
        var cat = ZooCatalogue.Parse(JObject.Parse(File.ReadAllText(file)), "test");
        var sw = Stopwatch.StartNew();
        var plan = ZooSite.Make(cat);
        long ms = sw.ElapsedMilliseconds;
        Console.WriteLine($"  zoo site planning: {ms} ms ({plan.W} x {plan.D} cells)");
        string d1 = Digest(plan), d2 = Digest(ZooSite.Make(cat));
        check(d1 == d2, "the site plan comes out the same twice");
        check(d1 == PlanDigest, "the site plan is the one last looked at in the game (change the digest with the plan): " + d1);
        check(plan.HallAnimals == null && plan.HallPlants == null && plan.HallWood == null && plan.HallBirds == null && !plan.HasRail, "the zoo's plan has no halls and no rail spur");
        check(plan.W <= 500 && plan.D <= 500, $"the zoo's site stays compact ({plan.W} x {plan.D})");
        check(plan.Problems.Count == 0, "the plan has no problems: " + string.Join("; ", plan.Problems));
        Layout(cat, plan, check);
    }

    static (double, double) Foot(string e)
    {
        foreach (var w in new[] { "bear", "elk", "horse", "moose", "burro", "bison" }) if (e.Contains(w)) return (1.6, 1.6);
        foreach (var w in new[] { "deer", "wolf", "cougar", "pronghorn", "sheep", "goat", "panther" }) if (e.Contains(w)) return (1.2, 1.2);
        foreach (var w in new[] { "cottontail", "hare", "lizard", "snake", "tortoise", "turtle", "marmot", "squirrel", "pika", "frog", "newt", "mouse" }) if (e.Contains(w)) return (0.55, 0.5);
        return (0.8, 0.8);
    }

    /// <summary>The second plan over the zoo's site: every species has its pen once, every pen its enclosure, nothing warns, and the guide
    /// map's picture and places are there.</summary>
    static void Layout(ZooCatalogue cat, ZooSite s, Action<bool, string> check)
    {
        var warns = new System.Collections.Generic.List<string>();
        var L = new ZooLayout(s, warns.Add);
        int pensPlanned = 0, pensFitted = 0, aviaries = 0, twice = 0, missing = 0;
        for (int k = 0; k < s.Habs.Count; k++)
        {
            var h = s.Habs[k];
            var plan = ZooPlan.Make(h, true, Foot, e => e.Contains("pinniped"), Array.Empty<string>());
            var pens = new System.Collections.Generic.List<(PenSlot, string, bool)>();
            int z = s.HabZone[k];
            var zh = Enumerable.Range(0, s.Habs.Count).Where(i => s.HabZone[i] == z).Select(i => s.Habs[i]).ToList();
            if (zh.Any(x => x.Birds.Count > 0) && zh.OrderByDescending(x => x.Birds.Count + x.AviaryGuests.Count).First() == h) { pens.Add((new PenSlot { Aviary = true, Label = "aviary", W = 22, D = 30, Inner = 20 }, "Walk-through aviary", false)); aviaries++; }
            var water = plan.Pens.Where(p => p.Water).ToList();
            if (water.Count > 0)
            {
                var pool = new PenSlot { Water = true, Label = "pool", FenceH = 2 };
                foreach (var p in water) pool.Entities.AddRange(p.Entities);
                pool.Inner = Math.Clamp((int)Math.Ceiling(Math.Sqrt(water.Sum(p => p.Inner * p.Inner))), 14, 22); pool.W = pool.D = pool.Inner + 2;
                pens.Add((pool, "Sea Lion Cove", true));
            }
            foreach (var p in plan.Pens.Where(p => !p.Water)) pens.Add((p, p.Entities[0].entity, false));
            // every species of the habitat in exactly one pen (or the aviary, for the birds)
            var kept = pens.Where(p => !p.Item1.Aviary).SelectMany(p => p.Item1.Entities.Select(e => ZooPlan.SpeciesKey(e.entity)).Distinct()).ToList();
            twice += kept.GroupBy(x => x).Count(g => g.Count() > 1);
            missing += h.Animals.Select(a => ZooPlan.SpeciesKey(a.entity)).Distinct().Count(sp => !kept.Contains(sp));
            var hl = L.PlanHabitat(k, pens);
            pensPlanned += pens.Count; pensFitted += hl.Encls.Count;
        }
        check(twice == 0, $"no species is in two pens of one habitat ({twice})");
        check(missing == 0, $"every animal species of every habitat has a pen ({missing} without)");
        check(pensPlanned == pensFitted && aviaries == s.Zones.Count, $"every pen has its enclosure ({pensFitted} of {pensPlanned}), one aviary in each of the {s.Zones.Count} areas ({aviaries})");
        L.PlanLamps(); L.PlanBorder(); L.PlanVerge(); L.PlanTerrain();
        check(warns.Count == 0, "the layout has no warnings: " + string.Join("; ", warns));
        // the guide map
        var pic = ZooGuideData.Picture(s, L);
        var count = new int[256];
        for (int u = 0; u < s.W; u++) for (int v = 0; v < s.D; v++) count[pic[u, v]]++;
        check(Enumerable.Range(0, s.Zones.Count).All(z => count[GuideCell.Area0 + z] > 2000), "the guide picture has every area in its colour");
        check(count[GuideCell.Doorway] > 0 && count[GuideCell.Building] > 0 && count[GuideCell.Wall] > 1000 && count[GuideCell.Water] > 0 && count[GuideCell.Enclosure] > 1000 && count[GuideCell.Aviary] > 6 * 200 && count[GuideCell.Path] > 0 && count[GuideCell.Trail] > 0,
            "the guide picture has the gate, the wall, the water, the enclosures and the aviaries");
        var places = ZooGuideData.Places(s, L, out var av);
        check(places.Take(s.Zones.Count).Select((p, i) => p.Type == "area" && p.Number == i + 1 && p.Area == i && s.ZoneOf[p.U, p.V] == i).All(x => x), "the guide's first places are the areas, numbered as on the carved map, each standing in its own area");
        check(av.All(i => i >= 0) && places.Count(p => p.Type == "aviary") == s.Zones.Count, "each area has an aviary on the guide map");
    }

    static string Digest(ZooSite s)
    {
        var sb = new StringBuilder();
        sb.Append(s.W).Append(',').Append(s.D).Append(';');
        for (int u = 0; u < s.W; u++)
            for (int v = 0; v < s.D; v++)
                sb.Append(s.ZoneOf[u, v]).Append('.').Append(s.HabOf[u, v]).Append('.').Append(s.PathKind[u, v]).Append(s.Stream[u, v] ? 's' : '-').Append(s.Bridge[u, v] ? 'b' : '-').Append(s.Inside[u, v] ? 'i' : '-').Append(' ');
        foreach (var p in s.Ponds) { sb.Append(p.H.Code).Append(p.Salt); foreach (var c in p.Cells) sb.Append(c); foreach (var c in p.Boardwalk) sb.Append(c); }
        foreach (var c in s.WallCells) sb.Append(c);
        foreach (var g in s.Signs) sb.Append(g.U).Append(',').Append(g.V).Append(g.Text).Append(g.Reader);
        foreach (var m in s.Monuments) sb.Append(m.U).Append(',').Append(m.V);
        foreach (var f in s.Fingerposts) { sb.Append(f.U).Append(',').Append(f.V); foreach (var a in f.Arms) sb.Append(a); }
        foreach (var z in s.ZoneSpots) sb.Append(z.zone.Code).Append(z.u).Append(z.v);
        foreach (var h in s.HabSpots) sb.Append(h.h.Code).Append(h.u).Append(h.v);
        return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(sb.ToString())))[..16];
    }
}
