using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using RealWorldAssets.Zoo;

/// <summary>The museum's plan: the same twice, every room and every label reached on foot from the doors, no display in a doorway's way,
/// and room for everything the catalogue shows.</summary>
static class MuseumTests
{
    public static void Run(string root, Action<bool, string> check)
    {
        string file = Path.Combine(root, "realworldassets", "assets", "realworldassets", "config", "zoo.json");
        if (!File.Exists(file)) { check(false, "zoo.json found for the museum test"); return; }
        var cat = ZooCatalogue.Parse(JObject.Parse(File.ReadAllText(file)), "test");
        var s = ZooSite.MakeMuseum(cat); var m = s.Mus;
        check(Digest(s) == Digest(ZooSite.MakeMuseum(cat)), "the museum's plan comes out the same twice");
        check(s.W <= 250 && s.D <= 150, $"the museum's site is at most 250 x 150: {s.W} x {s.D}");
        check(new Array[] { s.Inside, s.Front, s.ZoneOf, s.HabOf, s.PathKind, s.PathBlock, s.PathDist, s.Stream, s.Bridge, s.Border, s.BankH }.All(x => x != null && x.Length == s.W * s.D), "every grid the build reads is there");
        check(m.Rooms.All(r => r.R.U0 >= 4 && r.R.V0 >= 4 && r.R.U1 < s.W - 4 && r.R.V1 < s.D - 4), "every wing lies inside the site");

        // on foot from the middle doorway, over the floor between the displays
        var walk = m.Walk(s.W, s.D); var got = new bool[s.W, s.D]; var q = new Queue<(int u, int v)>();
        var d0 = m.Doors[0].R; got[d0.CU, d0.V0] = true; q.Enqueue((d0.CU, d0.V0));
        while (q.Count > 0)
        {
            var (u, v) = q.Dequeue();
            foreach (var (a, b) in new[] { (u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1) })
                if (s.In(a, b) && walk[a, b] && !got[a, b]) { got[a, b] = true; q.Enqueue((a, b)); }
        }
        foreach (var r in m.Rooms) check(Enumerable.Range(r.R.U0, r.R.W).Any(u => Enumerable.Range(r.R.V0, r.R.D).Any(v => r.Inner(u, v) && got[u, v])), $"the {r.Name} is reached from the entrance");
        check(m.Rows.All(r => r.Row.Aisle().All(c => got[c.u, c.v])), "every label is reached from the entrance: " + string.Join(", ", m.Rows.Where(r => r.Row.Aisle().Any(c => !got[c.u, c.v])).Select(r => r.Room + " " + r.Kind)));
        check(m.Doors.All(d => got[d.R.CU, d.R.CV]), "every doorway is reached");
        // every room but the hall has two ways in or more, so the visit is a loop
        check(m.Rooms.All(r => m.Doors.Count(d => d.Low == r.Code || d.High == r.Code) >= 2), "no room is a dead end");

        // the displays keep to their rooms, apart from each other and five cells clear of each doorway
        var taken = new Dictionary<(int, int), string>(); int clash = 0, strayed = 0;
        foreach (var r in m.Rows) foreach (var c in r.Row.Cells()) { if (!taken.TryAdd(c, r.Room)) clash++; if (m.At(c.u, c.v)?.Code != r.Room) strayed++; }
        check(clash == 0 && strayed == 0, $"no display stands in another or in a wall ({clash}, {strayed})");
        bool Clear(MuseumDoor d)
        {
            for (int u = d.R.U0; u <= d.R.U1; u++) for (int v = d.R.V0; v <= d.R.V1; v++)
                for (int k = -5; k <= 5; k++) if (taken.ContainsKey(d.AlongU ? (u, v + k) : (u + k, v))) return false;
            return true;
        }
        check(m.Doors.All(Clear), "every doorway opens on a walk: " + string.Join(", ", m.Doors.Where(d => !Clear(d)).Select(d => $"{d.Low}-{d.High}")));
        // the long view: nothing between the doors and the great scene
        var star = m.Rows.First(r => r.Kind == "star").Row;
        check(Enumerable.Range(d0.V0, star.V - d0.V0).All(v => Enumerable.Range(m.CU - 3, 7).All(u => v == d0.V0 || walk[u, v])), "the hall is open from the doors to its great scene");

        int plants = cat.Zones.SelectMany(z => z.Habitats).Select(cat.Habitat).Where(h => h != null).SelectMany(h => h.Plants).Select(p => p.block).Distinct().Count();
        int beds = m.Rows.Where(r => r.Kind == "bed").Sum(r => (r.Row.Len - 1) / 3), bays = m.Rows.Where(r => r.Kind == "wood").Sum(r => (r.Row.Len - 1) / 8), places = m.Rows.Where(r => r.Kind == "stone").Sum(r => r.Row.Len / 2);
        int woods = cat.Habitat("woodyard").Blocks.Select(c => c.Split('-')).Count(p => p[0].EndsWith(":planks")), stones = cat.Habitat("geology").Blocks.Count + 6;
        check(beds >= plants && beds <= plants * 1.25, $"a bed for every plant, few empty: {beds} for {plants}");
        check(bays >= woods, $"a bay for every wood: {bays} for {woods}");
        check(places >= stones, $"a place for every rock: {places} for {stones}");
    }

    static string Digest(ZooSite s)
    {
        var m = s.Mus;
        return $"{s.W},{s.D};" + string.Join(";", m.Rooms.Select(r => $"{r.Code} {r.R.U0} {r.R.V0} {r.R.U1} {r.R.V1} {r.WallH}")) + string.Join(";", m.Doors.Select(d => $"{d.R.U0} {d.R.V0} {d.R.U1} {d.R.V1}")) + string.Join(";", m.Rows.Select(r => r.ToString()));
    }
}
