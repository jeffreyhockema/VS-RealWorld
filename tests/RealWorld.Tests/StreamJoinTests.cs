using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;
using Newtonsoft.Json.Linq;
using RealWorld;
using RealWorld.Data;
using RealWorld.Terrain;

/// <summary>Streams carried on from a loose end to the next water (WaterLines.FindJoin), on one made-up cell: an even slope down to the south.</summary>
static class StreamJoinTests
{
    internal const double Lat = 44.5, Lon = -123.5;
    internal static readonly double PerLat = 1 / 111195.0, PerLon = 1 / (111195.0 * Math.Cos(Lat * Math.PI / 180));

    /// <summary>One line: places as metres east and south of the centre, with the water's surface (m).</summary>
    internal static byte[] Line(uint id, uint flags, params (double E, double S, double Surface)[] v)
    {
        var ms = new MemoryStream();
        using var w = new BinaryWriter(ms);
        w.Write(id); w.Write(16 + 20 * v.Length);
        w.Write(v.Length); w.Write(2f); w.Write(1f); w.Write(flags);
        foreach (var (e, s, h) in v) { w.Write(Lat - s * PerLat); w.Write(Lon + e * PerLon); w.Write((float)h); }
        w.Flush();
        return ms.ToArray();
    }

    internal static void WriteCell(string dir, Func<double, double> heightAtLat, params byte[][] lines)
    {
        const int spd = 8;
        var samples = new byte[spd * spd * 2];
        for (int r = 0; r < spd; r++)
            for (int c = 0; c < spd; c++)
                BitConverter.GetBytes((short)Math.Round(heightAtLat(45 - (r + 0.5) / spd) * 2)).CopyTo(samples, 2 * (r * spd + c));
        var json = Encoding.UTF8.GetBytes("{\"format\":1,\"tileSize\":8,\"tilesPerSide\":1,\"samplesPerDegree\":8,\"layers\":[{\"name\":\"elev\",\"type\":\"int16\",\"scale\":0.5}]}");
        var packed = new MemoryStream();
        using (var z = new ZLibStream(packed, CompressionLevel.Fastest, true)) z.Write(samples);
        using (var w = new BinaryWriter(File.Create(Path.Combine(dir, "n44w124.rwc"))))
        {
            w.Write(Encoding.ASCII.GetBytes("RWC1")); w.Write(json.Length); w.Write(json);
            w.Write((long)(8 + json.Length + 12)); w.Write((int)packed.Length); w.Write(packed.ToArray());
        }
        var head = Encoding.UTF8.GetBytes("{\"format\":2}");
        using (var w = new BinaryWriter(File.Create(Path.Combine(dir, "n44w124.rwl"))))
        {
            w.Write(Encoding.ASCII.GetBytes("RWL1")); w.Write(head.Length); w.Write(head);
            foreach (var l in lines) w.Write(l);
        }
    }

    internal static (TerrainModel Model, WaterLines Lines, CellStore Cells) Open(string dir, int streamRules = 0)
    {
        var regions = DataRegions.Discover(dir, null);
        var cells = new CellStore(regions, s => { }, 0, ".rwc", 8);
        var model = new TerrainModel(new WorldParams { StreamRules = streamRules, CenterLat = Lat, CenterLon = Lon, RadiusKm = 5, MapSizeX = 10240, MapSizeZ = 10240, MapSizeY = 1600 }, cells);
        return (model, WaterLines.Open(regions, model, new FeatureCache(64), s => { }), cells);
    }

    /// <summary>The joins (top bit and the join bit of the key) among the segments round the centre, in order along each.</summary>
    static List<(double Ax, double Az, double Bx, double Bz, double Sa, double Sb)> Joins(TerrainModel m, WaterLines w, int half = 500)
    {
        m.ToBlock(Lat, Lon, out double cx, out double cz);
        var set = new WaterSet();
        w.Candidates((int)cx - half, (int)cz - half, (int)cx + half, (int)cz + half, set);
        var found = new List<(ulong Key, int I)>();
        for (int i = 0; i < set.Count; i++) if (set.Key[i] >> 63 == 1) found.Add((set.Key[i], i));
        found.Sort();
        var res = new List<(double, double, double, double, double, double)>();
        foreach (var (_, i) in found) res.Add((set.Ax[i] - cx, set.Az[i] - cz, set.Bx[i] - cx, set.Bz[i] - cz, set.Sa[i], set.Sb[i]));
        return res;
    }

    public static void Run(Action<bool, string> check)
    {
        string dir = Path.Combine(Path.GetTempPath(), "rw-jointests-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        bool was = WaterLines.JoinsEnabled;
        try
        {
            // 5 m down for every 100 m south: 500 m up at the centre
            double H(double s) => 500 - 0.05 * s;
            double AtLat(double lat) => H((Lat - lat) / PerLat);
            Func<double, double> land = AtLat;
            void Case(string what, Func<List<(double Ax, double Az, double Bx, double Bz, double Sa, double Sb)>, bool> good, params byte[][] lines)
            {
                WriteCell(dir, land, lines);
                var (m, w, cells) = Open(dir);
                using (cells)
                {
                    if (w == null) { check(false, "no stream lines: " + what); return; }
                    var j = Joins(m, w);
                    check(good(j), $"{what}: {j.Count} segments {(j.Count > 0 ? $"({j[0].Ax:0},{j[0].Az:0}) to ({j[^1].Bx:0},{j[^1].Bz:0}), water {j[0].Sa:0.0} to {j[^1].Sb:0.0}" : "")}");
                }
            }
            var up = Line(1, 4, (0, -200, H(-200)), (0, -100, H(-100)), (0, 0, H(0)));
            var down = Line(2, 4, (15, 60, H(60)), (15, 160, H(160)), (15, 300, H(300)));

            Case("a creek in two pieces is joined", j =>
            {
                if (j.Count < 3 || Math.Abs(j[0].Ax) > 1 || Math.Abs(j[0].Az) > 1) return false;
                for (int i = 0; i < j.Count; i++)
                    if (j[i].Sb > j[i].Sa + 1e-3 || i > 0 && (j[i].Ax != j[i - 1].Bx || j[i].Az != j[i - 1].Bz || j[i].Sa != j[i - 1].Sb)) return false;
                return Math.Abs(j[^1].Bx - 15) < 3 && j[^1].Bz > 55 && j[^1].Bz < 100;
            }, up, down);
            WaterLines.JoinsEnabled = false;
            Case("and is left as the data has it with joins off", j => j.Count == 0, up, down);
            WaterLines.JoinsEnabled = true;
            Case("a creek with nothing in reach just ends", j => j.Count == 0, up, Line(2, 4, (0, 320, H(320)), (0, 420, H(420))));
            Case("a creek never runs up to a higher one (that one runs down to it)", j => j.Count > 1 && Math.Abs(j[0].Ax - 60) < 1 && Math.Abs(j[^1].Bx) < 3 && Math.Abs(j[^1].Bz) < 3, up, Line(2, 4, (60, -190, H(-190)), (60, -60, H(-60))));
            Case("a creek that ends on another needs no join", j => j.Count == 0, up, Line(2, 4, (-100, 0, H(0) - 0.1), (0.5, 0.5, H(0) - 0.2), (1, 240, H(240)), (1, 700, H(700))));
            Case("a creek meeting another's side is led onto it", j => j.Count > 1 && j[^1].Bz > 25 && j[^1].Bz < 45, up, Line(2, 4, (-300, 20, H(40)), (0, 36, H(40) - 0.2), (300, 50, H(52))));

            // down a beach into the sea: the water keeps to the ground, it does not stand at the creek's height to the shore (Umpqua, 2026-12-19)
            double Shore(double s) => 19 - 0.1 * s;   // the sea some 175 m off: past the reach of WaterLines' own creek mouths
            land = lat => Shore((Lat - lat) / PerLat);
            Case("a creek led to the sea follows the ground down to it", j =>
            {
                if (j.Count < 3 || j[^1].Bz < 160 || Math.Abs(j[^1].Sb - new WorldParams().SeaDatumM) > 0.01) return false;
                foreach (var q in j) if (q.Bz < 170 && q.Sb > Shore(q.Bz) + 0.6) return false;
                return true;
            }, Line(1, 4, (0, -200, Shore(-200)), (0, -100, Shore(-100)), (0, 0, Shore(0))));
            // a valley between the two, lower than the water it would run to: no channel on a dam across it
            land = AtLat;
            Case("a creek is not led over a valley on a dam", j => j.Count == 0, up, Line(2, 4, (-300, 190, H(0) - 1), (0, 190, H(0) - 1), (300, 190, H(0) - 1)));

            // the same joins however the world is asked: all at once, or chunk by chunk
            WriteCell(dir, AtLat, up, down);
            var (m1, w1, c1) = Open(dir);
            using (c1)
            {
                var all = Joins(m1, w1);
                var (m2, w2, c2) = Open(dir);
                using (c2)
                {
                    m2.ToBlock(Lat, Lon, out double cx, out double cz);
                    var seen = new HashSet<ulong>(); var set = new WaterSet();
                    for (int z = 480; z >= -512; z -= 32)
                        for (int x = -512; x < 512; x += 32)
                        {
                            w2.Candidates((int)cx + x - 3, (int)cz + z - 3, (int)cx + x + 35, (int)cz + z + 35, set);
                            for (int i = 0; i < set.Count; i++) if (set.Key[i] >> 63 == 1) seen.Add(set.Key[i]);
                        }
                    check(all.Count > 0 && seen.Count == all.Count, $"chunk by chunk gives the same joins: {seen.Count} of {all.Count}");
                }
            }
        }
        finally { WaterLines.JoinsEnabled = was; try { Directory.Delete(dir, true); } catch (Exception) { } }
    }
}
