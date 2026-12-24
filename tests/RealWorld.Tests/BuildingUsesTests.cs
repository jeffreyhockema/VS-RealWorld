using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using RealWorld.Terrain;

/// <summary>What the buildings were (docs/FORMAT.md "Building uses"): the reader, on a small file made here, and the three shipped ones.</summary>
static class BuildingUsesTests
{
    static byte[] File(string kinds, int count, params (sbyte la, short lo, (int u, int v, int k)[] pts)[] cells)
    {
        var ms = new MemoryStream(); var w = new BinaryWriter(ms);
        var head = Encoding.UTF8.GetBytes($"{{\"format\":1,\"units\":100000,\"kinds\":[{kinds}],\"count\":{count}}}");
        w.Write(Encoding.ASCII.GetBytes("RWU1")); w.Write(head.Length); w.Write(head); w.Flush();
        using (var z = new BinaryWriter(new ZLibStream(ms, CompressionLevel.Optimal, true)))
            foreach (var (la, lo, pts) in cells)
            {
                z.Write(la); z.Write(lo); z.Write((uint)pts.Length);
                int last = 0;
                foreach (var p in pts) { z.Write7BitEncodedInt(p.u - last); last = p.u; }
                foreach (var p in pts) { z.Write((byte)p.v); z.Write((byte)(p.v >> 8)); z.Write((byte)(p.v >> 16)); }
                foreach (var p in pts) z.Write7BitEncodedInt(p.k);
            }
        return ms.ToArray();
    }

    public static void Run(string root, Action<bool, string> check)
    {
        int Bit(string n) => 1 << Array.IndexOf(BuildingUses.Names, n);
        // the file has its own order of kinds, and one we do not know
        var file = File("\"school\",\"casino\",\"fuel\"", 5,
            (44, -124, new[] { (10, 99999, 1), (500, 20, 4), (500, 70000, 5), (99999, 50, 2) }), (45, -124, new[] { (0, 50, 4) }));
        var u = new BuildingUses(); u.Add(file);
        int At(double a, double b, double c, double d, Func<double, double, bool> f = null) => u.Of(a, b, c, d, f ?? ((_, _) => true));
        check(u.Count == 5, "building uses: every point is read");
        check(At(44.0049, -123.301, 44.0051, -123.299) == (Bit("school") | Bit("fuel")), "building uses: kinds go by the file's own names");
        check(At(44.0049, -124, 44.0051, -123.9) == Bit("fuel") && At(44.0051, -124, 44.9, -123.001) == 0, "building uses: only the points in the box");
        check(At(44.99, -123.9996, 45.0001, -123.999) == Bit("fuel"), "building uses: a box over two cells, and a kind we do not know counts for nothing");
        check(At(44, -124, 45.5, -123, (la, lo) => lo > -123.2) == Bit("school"), "building uses: only points in the footprint count");
        double sla = 0, slo = 0; At(44, -124, 44.0002, -123, (la, lo) => { sla = la; slo = lo; return true; });
        check(Math.Abs(sla - 44.000105) < 1e-9 && Math.Abs(slo + 123.000005) < 1e-9, "building uses: a point is the middle of its square");
        int bad = 0;
        for (int cut = 0; cut < file.Length - 6; cut++)
        {
            var v = new BuildingUses();
            try { v.Add(file.Take(cut).ToArray()); } catch (Exception e) when (e is not OutOfMemoryException) { if (v.Count == 0 && v.Of(44, -124, 46, -123, (_, _) => true) == 0) bad++; }
        }
        check(bad == file.Length - 6, "building uses: a file cut short is refused whole, wherever it is cut");

        // the shipped files, at places that have been there for years
        var all = new BuildingUses();
        var counts = new List<int>();
        foreach (var s in new[] { "oregon", "washington", "california", "nevada", "idaho" })
        {
            all.Add(System.IO.File.ReadAllBytes(Path.Combine(root, "assets/realworld/config/uses", s + ".rwu")));
            counts.Add(all.Count);
        }
        check(counts[0] > 50000 && counts[1] - counts[0] > 50000 && counts[2] - counts[1] > 200000 && counts[3] - counts[2] > 20000 && counts[4] - counts[3] > 5000, "building uses: the five states' files hold what they should: " + string.Join(", ", counts));
        bool Near(string kind, double la, double lo, double m = 150) => (all.Of(la - m / 111195, lo - m / 80000, la + m / 111195, lo + m / 80000, (_, _) => true) & Bit(kind)) != 0;
        check(Near("library", 45.51907, -122.68290), "building uses: Portland's Central Library");
        check(Near("library", 47.60672, -122.33250), "building uses: Seattle's Central Library");
        check(Near("library", 34.05050, -118.25500), "building uses: Los Angeles' Central Library");
        check(Near("hospital", 45.49915, -122.68660, 250), "building uses: the hospital on Portland's hill");
        check(Near("library", 39.52350, -119.81030, 200), "building uses: Reno's downtown library");
        check(Near("hospital", 39.52540, -119.79540, 300), "building uses: Reno's hospital");
        check(!Near("school", 42.94, -122.11, 3000), "building uses: no school in Crater Lake");
    }
}
