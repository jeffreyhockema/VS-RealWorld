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
    /// <summary>The plan's digest from the catalogue shipped on 2026-12-18 (before the pond lookup became a set).</summary>
    const string PlanDigest = "F9BE0CAB84D21D14";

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
        check(d1 == PlanDigest, "the site plan is the one planned before the pond lookup changed: " + d1);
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
