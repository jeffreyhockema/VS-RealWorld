using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;
using RealWorld.Data;
using Vintagestory.API.MathTools;

/// <summary>The code review's fixes of 2026-12-18: passing read faults, the height of cells not downloaded, the lapse below sea
/// level, who counts as stuck on arrival.</summary>
static class FixTests
{
    const BindingFlags Any = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

    public static void Run(Action<bool, string> check)
    {
        ReadFaults(check); MissingHeights(check); Lapse(check); Stuck(check);
    }

    /// <summary>A tiled data file: the magic, a JSON header, one index entry per tile and the tiles (the first tile holds data).</summary>
    static byte[] TileFile(string magic, JObject header, int tiles, byte[] firstTile)
    {
        var json = Encoding.UTF8.GetBytes(header.ToString(Newtonsoft.Json.Formatting.None));
        var packed = new MemoryStream();
        using (var z = new ZLibStream(packed, CompressionLevel.Fastest, true)) z.Write(firstTile);
        var ms = new MemoryStream();
        using var w = new BinaryWriter(ms);
        w.Write(Encoding.ASCII.GetBytes(magic)); w.Write(json.Length); w.Write(json);
        long data = 8 + json.Length + 12L * tiles;
        for (int i = 0; i < tiles; i++) { w.Write(i == 0 ? data : 0L); w.Write(i == 0 ? (int)packed.Length : 0); }
        w.Write(packed.ToArray());
        w.Flush();
        return ms.ToArray();
    }

    static void ReadFaults(Action<bool, string> check)
    {
        int wait = DataIo.MaxWaitMs, again = DataIo.AgainMs;
        string dir = Path.Combine(Path.GetTempPath(), "rw-fixtests-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        try
        {
            check(DataIo.Passing(new IOException("sharing violation")) && DataIo.Passing(new UnauthorizedAccessException()), "a held file is a passing fault");
            check(!DataIo.Passing(new FileNotFoundException()) && !DataIo.Passing(new EndOfStreamException()) && !DataIo.Passing(new InvalidDataException()), "a missing, cut-off or damaged file is not");
            // n44w124 in a grid of 4 samples a degree, one tile, every sample 100 (elevation 50 m at scale 0.5)
            var samples = new byte[4 * 4 * 2];
            for (int i = 0; i < 16; i++) BitConverter.GetBytes((short)100).CopyTo(samples, 2 * i);
            string cell = Path.Combine(dir, "n44w124.rwc");
            var good = TileFile("RWC1", JObject.Parse("{\"format\":1,\"tileSize\":4,\"tilesPerSide\":1,\"samplesPerDegree\":4,\"layers\":[{\"name\":\"elev\",\"type\":\"int16\",\"scale\":0.5}]}"), 1, samples);
            File.WriteAllBytes(cell, good);
            CellStore Store(List<string> log) => new CellStore(DataRegions.Discover(dir, null), s => { lock (log) log.Add(s); }, 0, ".rwc", 4);
            double At(CellStore s) => s.Sample("elev", 44.5, -123.5);

            var l0 = new List<string>();
            using (var s = Store(l0)) check(At(s) == 50, "a cell reads: " + At(s));

            // held for a moment by another program: the read waits for it
            DataIo.MaxWaitMs = 5000; DataIo.AgainMs = 100;
            var l1 = new List<string>();
            using (var s = Store(l1))
            {
                var hold = new FileStream(cell, FileMode.Open, FileAccess.Read, FileShare.None);
                var free = Task.Run(() => { Thread.Sleep(300); hold.Dispose(); });
                check(At(s) == 50, "a cell held for a moment is waited for");
                free.Wait();
            }
            // held for longer than the wait: no data meanwhile, and read once it is free (it was kept as open sea for the session)
            DataIo.MaxWaitMs = 100;
            var l2 = new List<string>();
            using (var s = Store(l2))
            {
                using (new FileStream(cell, FileMode.Open, FileAccess.Read, FileShare.None))
                    check(double.IsNaN(At(s)) && l2.Any(x => x.Contains("ERROR")), "a cell held too long has no data, and says so");
                Thread.Sleep(150);
                check(At(s) == 50, "and is read when it is free again: " + At(s));
            }
            // a damaged file is told once and stays empty
            File.WriteAllBytes(cell, good.Take(60).ToArray());
            var l3 = new List<string>();
            using (var s = Store(l3))
            {
                long t = Environment.TickCount64;
                check(double.IsNaN(At(s)) && double.IsNaN(At(s)) && l3.Count(x => x.Contains("could not read")) == 1, "a cut-off cell is told once: " + string.Join(" | ", l3));
                check(Environment.TickCount64 - t < 90, "and not waited for");
            }

            // the class maps' reader is its own: the same through an ownership file (3,600 samples a degree, tiles of 360)
            int spd = RealWorld.Terrain.VegetationMap.SamplesPerDegree;
            var classes = new byte[360 * 360]; Array.Fill(classes, (byte)7);
            string own = Path.Combine(dir, "n44w124.rwa");
            File.WriteAllBytes(own, TileFile("RWV1", JObject.Parse($"{{\"format\":1,\"tileSize\":360,\"tilesPerSide\":{spd / 360},\"samplesPerDegree\":{spd}}}"), spd / 360 * (spd / 360), classes));
            using (var m = RealWorld.Terrain.VegetationMap.LoadOwnership(dir, null))
            {
                using (new FileStream(own, FileMode.Open, FileAccess.Read, FileShare.None)) check(m.ClassAtGeo(44.99, -123.99) == 0, "a class cell held too long has no class");
                Thread.Sleep(150);
                check(m.ClassAtGeo(44.99, -123.99) == 7, "and is read when it is free again");
            }
        }
        finally
        {
            DataIo.MaxWaitMs = wait; DataIo.AgainMs = again;
            try { Directory.Delete(dir, true); } catch (Exception) { }
        }
    }

    static void MissingHeights(Action<bool, string> check)
    {
        var manifest = JObject.Parse("{\"cells\":[{\"name\":\"n46w122\",\"elevMax\":4385.5},{\"name\":\"n44w124\",\"elevMax\":1249},{\"name\":\"n45w123\"}]}");
        DataRelease.Status St(params string[] missing)
        {
            var f = new DataRelease.Status { Manifest = manifest };
            foreach (var m in missing) f.Missing.Add((m, 1));
            var st = new DataRelease.Status();
            st.Folders.Add(f); st.Missing.AddRange(f.Missing);
            return st;
        }
        check(DataRelease.MissingElevMax(St()) == null, "nothing missing: the installed cells' height");
        check(DataRelease.MissingElevMax(St("n44w124", "n46w122")) == 4385.5, "the highest of the missing cells, from the manifest");
        check(DataRelease.MissingElevMax(St("n44w124")) == 1249, "a low missing cell keeps the world low");
        check(DataRelease.MissingElevMax(St("n45w123")) == DataRelease.HighestGround, "a missing cell of unknown height: room for any");
        var unknown = St(); unknown.Unknown.Add("n46w122");
        check(DataRelease.MissingElevMax(unknown) == DataRelease.HighestGround, "a release never fetched: room for any");
        unknown.Folders.Add(new DataRelease.Status { LocalBake = true });
        check(DataRelease.MissingElevMax(unknown) == null, "a bake of one's own is the whole of its data");
    }

    static void Lapse(Action<bool, string> check)
    {
        var t = typeof(RealWorld.ClimateRules.ClimatePatches);
        var m = t.GetMethod("ScaleDist", Any);
        int Scaled(int d) { var a = new object[] { d }; m.Invoke(null, a); return (int)a[0]; }
        bool was = RealWorld.ClimateRules.ClimatePatches.Active;
        RealWorld.ClimateRules.ClimatePatches.Active = true;
        try
        {
            // the engine's °C for a height: (units - dist / 1.5) / 4.25 - 20
            double Degrees(int d) => -Scaled(d) / 1.5 / 4.25;
            check(Math.Abs(Degrees(1000) + 6.5) < 0.1, "1,000 m up is 6.5 °C colder: " + Degrees(1000));
            check(Math.Abs(Degrees(-86) - 0.56) < 0.1, "Badwater, 86 m down, is half a degree warmer, not 13: " + Degrees(-86));
            check(Scaled(0) == 0, "sea level is unchanged");
        }
        finally { RealWorld.ClimateRules.ClimatePatches.Active = was; }
        check(Scaled(-86) == -86, "a vanilla world is unchanged");
    }

    static void Stuck(Action<bool, string> check)
    {
        var m = typeof(CellStore).Assembly.GetType("RealWorld.ClearArrival").GetMethod("Overlaps", Any);
        bool In(double x, double y, double z, params Cuboidf[] boxes) => (bool)m.Invoke(null, new object[] { boxes, x, y, z });
        var full = new Cuboidf(0, 0, 0, 1, 1, 1); var slab = new Cuboidf(0, 0, 0, 1, 0.5f, 1); var bed = new Cuboidf(0, 0, 0, 1, 0.5625f, 1);
        check(In(0.5, 0, 0.5, full), "feet in a full block: stuck");
        check(In(0.5, -1, 0.5, full), "head in a full block: stuck");
        check(!In(0.5, 0.5, 0.5, slab), "standing on a slab: not stuck");
        check(!In(0.5, 0.5625, 0.5, bed), "standing on a bed: not stuck");
        check(In(0.5, 0, 0.5, slab), "feet inside a slab: stuck");
        check(!In(0.5, 0, 0.5, new Cuboidf(0, 0, 0, 1, 0.125f, 1)), "a thin carpet or snow layer: not stuck");
        check(!In(0.5, 0, 0.5, new Cuboidf(0, 0, 0, 0.125f, 1, 1)), "a ladder or an open door at the side: not stuck");
        check(!In(0.5, 0, 0.5, null), "no boxes: not stuck");
        check(!In(0.5, -1.7, 0.5, full), "a ceiling above the eyes: not stuck");
    }
}
