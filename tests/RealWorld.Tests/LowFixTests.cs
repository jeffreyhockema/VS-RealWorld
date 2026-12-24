using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using RealWorld.ClimateRules;

/// <summary>The lower-ranked review fixes: a climate sample with nodata in any layer it reads is skipped; the overlay's
/// temperature offset reaches summit climates.</summary>
static class LowFixTests
{
    const BindingFlags Any = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

    public static void Run(Action<bool, string> check)
    {
        var t = typeof(ClimateMap);
        var cellType = t.GetNestedType("Cell", Any);
        var complete = t.GetMethod("Complete", Any);
        object Cell(float tmean, float ppt, float tcold)
        {
            var c = Activator.CreateInstance(cellType);
            void Set(string f, float v) => cellType.GetField(f).SetValue(c, new[] { v });
            Set("TMean", tmean); Set("Ppt", ppt); Set("TCold", tcold);
            return c;
        }
        bool Ok(object c) => (bool)complete.Invoke(null, new[] { c, 0 });
        check(Ok(Cell(8f, 1200f, 2f)), "a sample with every layer is used");
        check(!Ok(Cell(8f, float.NaN, 2f)), "nodata rain skips the sample, not 'wettest'");
        check(!Ok(Cell(8f, 1200f, float.NaN)), "nodata in the cold month's layer skips the sample");
        check(!Ok(Cell(float.NaN, 1200f, 2f)), "nodata temperature skips the sample");
        // the overlay stores tenths of °C above the offset in a ushort: Rainier's summit (about -20 °C) and the coldest ground still fit
        int off = ClimateOverlayServer.TempOffset;
        check(off + (int)Math.Round(-25.0 * 10) >= 0 && off + 400 < ushort.MaxValue, "the overlay keeps -25 °C unclamped");
        LazyClimate(check);
    }

    /// <summary>The climate map reads only headers at start and a cell's layers when a place in it is first asked for; a damaged
    /// cell is left out without harm to the others.</summary>
    static void LazyClimate(Action<bool, string> check)
    {
        string dir = Path.Combine(Path.GetTempPath(), "rw-climate-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        try
        {
            static byte[] Rwk(int lat0, int lon0, short tmean, short ppt, bool damaged)
            {
                string header = $"{{\"samplesPerDegree\":120,\"lat0\":{lat0},\"lon0\":{lon0},\"citation\":\"test\",\"layers\":[{{\"name\":\"tmean\",\"scale\":0.1}},{{\"name\":\"ppt\"}}]}}";
                var ms = new MemoryStream();
                var hb = Encoding.UTF8.GetBytes(header);
                ms.Write(Encoding.ASCII.GetBytes("RWK1")); ms.Write(BitConverter.GetBytes(hb.Length)); ms.Write(hb);
                foreach (short v in new[] { tmean, ppt })
                {
                    var raw = new byte[120 * 120 * 2];
                    for (int i = 0; i < 120 * 120; i++) BitConverter.TryWriteBytes(raw.AsSpan(2 * i), v);
                    var z = new MemoryStream();
                    using (var zs = new ZLibStream(z, CompressionLevel.Fastest, true)) zs.Write(raw);
                    var zb = z.ToArray();
                    ms.Write(BitConverter.GetBytes(zb.Length)); ms.Write(zb, 0, damaged ? zb.Length / 3 : zb.Length);
                    if (damaged) break;
                }
                return ms.ToArray();
            }
            File.WriteAllBytes(Path.Combine(dir, "n44w124.rwk"), Rwk(44, -124, 105, 1800, false));
            File.WriteAllBytes(Path.Combine(dir, "n44w123.rwk"), Rwk(44, -123, 120, 1100, true));
            var log = new List<string>();
            var regions = RealWorld.Data.DataRegions.Discover(dir, null);
            var map = ClimateMap.Load(regions, s => log.Add(s));
            check(map != null && map.Citation == "test", "the climate map finds its cells from their headers");
            var cells = (Array)typeof(ClimateMap).GetField("cells", Any).GetValue(map);
            int Loaded() => ((ICollection)cells.GetValue(0)).Count;
            check(Loaded() == 0, "no climate cell is read at start");
            var v = map.Sample(44.5, -123.5);
            check(v.InData && Math.Abs(v.TMean - 10.5) < 1e-4 && Math.Abs(v.Ppt - 1800) < 1e-3 && Loaded() == 1, $"a cell is read when first asked for: {v.TMean} °C, {v.Ppt} mm, {Loaded()} cell(s)");
            var d = map.Sample(44.5, -122.5);
            check(!d.InData && log.Exists(s => s.Contains("n44w123.rwk")), "a damaged climate cell answers no data and is reported");
            check(!map.Sample(40.5, -100.5).InData, "outside the files there is no climate data");
            check(map.Sample(44.2, -123.9).InData, "the good cell still answers after the damaged one");
            regions.Dispose();
        }
        finally { try { Directory.Delete(dir, true); } catch (IOException) { } }
    }
}
