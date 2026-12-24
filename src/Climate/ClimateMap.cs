using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;
using Newtonsoft.Json.Linq;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// The real climate: PRISM 1991–2020 normals from the baker's <c>.rwk</c> files (docs/FORMAT.md "Climate"), one per
    /// 1° cell, 120 × 120 samples (30″, about 0.9 km). Only the files' headers are read at start; a cell's layers (about
    /// 400 kB decoded) are read the first time a place in it is asked for, so a world pays only for the cells it touches,
    /// however many states the data folders hold. <see cref="Sample"/> interpolates bilinearly; outside the files it answers
    /// no data. Thread safe.
    /// </summary>
    public sealed class ClimateMap
    {
        public const int SamplesPerDegree = 120;
        /// <summary>The real lapse rate (°C per metre), as ClimatePatches gives vanilla's climate.</summary>
        public const double LapseRate = 0.0065;

        sealed class Cell
        {
            public float[] TMean, TCold, TWarm, Ppt, PJja, Dtr, ZRef;
        }

        /// <summary>The <c>.rwk</c> file of each cell, per data folder (index as in <see cref="Data.DataRegions"/>).</summary>
        Dictionary<int, string>[] files;
        /// <summary>The cells read so far, per data folder; <see cref="Unreadable"/> for a file that cannot be read.</summary>
        System.Collections.Concurrent.ConcurrentDictionary<int, Cell>[] cells;
        static readonly Cell Unreadable = new Cell();
        /// <summary>When a cell whose file could not be read for a passing fault (<see cref="Data.DataIo.Passing"/>) is tried again.</summary>
        readonly System.Collections.Concurrent.ConcurrentDictionary<(int, int), long> retryAt = new();
        readonly object readLock = new object();
        Data.DataRegions regions;
        Action<string> log;
        int cellCount;
        public string Citation { get; private set; }
        /// <summary>The course of the year the baker fitted (climate 1.1), or null for older data.</summary>
        public SeasonCurve Seasons { get; private set; }

        /// <summary>The climate at one place. Temperatures are the normals at the elevation <see cref="ZRef"/>.</summary>
        public struct Values
        {
            public bool InData;
            public double TMean, TCold, TWarm, Ppt, PJja, ZRef;
            /// <summary>The mean day-night range (°C, tmax − tmin over the year), or NaN where the data has none (climate 1.0).</summary>
            public double Dtr;
            /// <summary>The annual mean brought down to sea level at the real lapse rate: what vanilla's climate map holds.</summary>
            public double TSea => TMean + LapseRate * ZRef;
            /// <summary>Half the year's swing, warmest month to coldest.</summary>
            public double HalfRange => Math.Max(0, (TWarm - TCold) / 2);
            /// <summary>The share of the year's rain that falls in June to August.</summary>
            public double SummerShare => Ppt > 0 ? PJja / Ppt : 0;
        }

        /// <summary>The map over the data folders' <c>.rwk</c> files (a place from the folder that owns it), or null when they hold none.</summary>
        public static ClimateMap Load(Data.DataRegions regions, Action<string> log)
        {
            var m = new ClimateMap
            {
                regions = regions, log = log,
                files = new Dictionary<int, string>[regions.Count],
                cells = new System.Collections.Concurrent.ConcurrentDictionary<int, Cell>[regions.Count],
            };
            for (int d = 0; d < regions.Count; d++)
            {
                m.files[d] = new Dictionary<int, string>();
                m.cells[d] = new System.Collections.Concurrent.ConcurrentDictionary<int, Cell>();
                string dir = regions.Folders[d].Dir;
                if (!Directory.Exists(dir)) continue;
                foreach (var f in Directory.GetFiles(dir, "*.rwk"))
                {
                    try
                    {
                        var header = ReadHeader(f, log, out _);
                        m.Citation ??= (string)header["citation"];
                        if (m.Seasons == null && header["seasons"] is JObject so) m.Seasons = SeasonCurve.Parse(so.ToString());
                        m.files[d][Key((int)header["lat0"], (int)header["lon0"])] = f;
                    }
                    catch (Exception e) { log?.Invoke($"Real World: climate file {Path.GetFileName(f)} could not be read ({e.Message}); it is left out."); }
                }
                m.cellCount += m.files[d].Count;
            }
            if (m.cellCount == 0) return null;
            log?.Invoke($"Real World: real climate for {m.cellCount} data cell(s), each read when first needed ({m.Citation}).");
            return m;
        }

        /// <summary>A <c>.rwk</c> file's header (and where its layers start), without reading the layers.</summary>
        static JObject ReadHeader(string path, Action<string> log, out int layersAt)
        {
            using var fs = Data.DataIo.OpenRead(path, log);
            var head = new byte[8];
            if (fs.Read(head, 0, 8) != 8 || Encoding.ASCII.GetString(head, 0, 4) != "RWK1") throw new InvalidDataException("not an RWK1 file");
            int hl = BitConverter.ToInt32(head, 4);
            if (hl <= 0 || hl > 1 << 20) throw new InvalidDataException("bad header length");
            var hb = new byte[hl];
            int got = 0;
            while (got < hl) { int r = fs.Read(hb, got, hl - got); if (r <= 0) throw new InvalidDataException("short header"); got += r; }
            var header = JObject.Parse(Encoding.UTF8.GetString(hb));
            if ((int?)header["samplesPerDegree"] != SamplesPerDegree) throw new InvalidDataException("unexpected samplesPerDegree");
            layersAt = 8 + hl;
            return header;
        }

        /// <summary>A cell of a folder, read the first time it is asked for; null where there is no file or it cannot be read.</summary>
        Cell CellOf(int folder, int key)
        {
            var have = cells[folder];
            if (have.TryGetValue(key, out var c)) return c == Unreadable ? null : c;
            if (!files[folder].TryGetValue(key, out string path)) return null;
            if (retryAt.TryGetValue((folder, key), out long at) && Environment.TickCount64 < at) return null;
            lock (readLock)
            {
                if (have.TryGetValue(key, out c)) return c == Unreadable ? null : c;
                try
                {
                    c = Read(path, log);
                    retryAt.TryRemove((folder, key), out _);
                }
                catch (Exception e) when (Data.DataIo.Passing(e))
                {
                    // held by another program for longer than the reads wait: no data for now (vanilla's climate), not remembered
                    retryAt[(folder, key)] = Environment.TickCount64 + Data.DataIo.AgainMs;
                    log?.Invoke($"Real World: climate file {Path.GetFileName(path)} cannot be read just now ({e.Message}); trying again later.");
                    return null;
                }
                catch (Exception e)
                {
                    log?.Invoke($"Real World: climate file {Path.GetFileName(path)} could not be read ({e.Message}); it is left out.");
                    c = Unreadable;
                }
                have[key] = c;
                return c == Unreadable ? null : c;
            }
        }

        static int Key(int lat0, int lon0) => (lat0 + 90) * 360 + (lon0 + 180);

        static Cell Read(string path, Action<string> log)
        {
            byte[] data = Data.DataIo.Read(Path.GetFileName(path), log, () => File.ReadAllBytes(path));
            if (data.Length < 8 || Encoding.ASCII.GetString(data, 0, 4) != "RWK1") throw new InvalidDataException("not an RWK1 file");
            int hl = BitConverter.ToInt32(data, 4);
            var header = JObject.Parse(Encoding.UTF8.GetString(data, 8, hl));
            if ((int?)header["samplesPerDegree"] != SamplesPerDegree) throw new InvalidDataException("unexpected samplesPerDegree");
            int n = SamplesPerDegree * SamplesPerDegree;
            var cell = new Cell();
            int pos = 8 + hl;
            foreach (JObject lay in (JArray)header["layers"])
            {
                int len = BitConverter.ToInt32(data, pos);
                pos += 4;
                var raw = new byte[n * 2];
                using (var z = new ZLibStream(new MemoryStream(data, pos, len), CompressionMode.Decompress))
                {
                    int got = 0;
                    while (got < raw.Length)
                    {
                        int r = z.Read(raw, got, raw.Length - got);
                        if (r <= 0) throw new InvalidDataException("short layer");
                        got += r;
                    }
                }
                pos += len;
                double scale = (double?)lay["scale"] ?? 1, offset = (double?)lay["offset"] ?? 0;
                int nodata = (int?)lay["nodata"] ?? -32768;
                var v = new float[n];
                for (int i = 0; i < n; i++)
                {
                    short s = BitConverter.ToInt16(raw, 2 * i);
                    v[i] = s == nodata ? float.NaN : (float)(s * scale + offset);
                }
                switch ((string)lay["name"])
                {
                    case "tmean": cell.TMean = v; break;
                    case "tcold": cell.TCold = v; break;
                    case "twarm": cell.TWarm = v; break;
                    case "ppt": cell.Ppt = v; break;
                    case "pjja": cell.PJja = v; break;
                    case "dtr": cell.Dtr = v; break;
                    case "zref": cell.ZRef = v; break;
                }
            }
            if (cell.TMean == null || cell.Ppt == null) throw new InvalidDataException("no tmean or ppt layer");
            return cell;
        }

        /// <summary>The climate at a latitude and longitude, bilinear between the four nearest samples (across cell edges).</summary>
        public Values Sample(double lat, double lon)
        {
            // sample (I, J) on the global grid has its centre at lat = 90 − (I + 0.5)/120, lon = −180 + (J + 0.5)/120
            double fi = (90 - lat) * SamplesPerDegree - 0.5, fj = (lon + 180) * SamplesPerDegree - 0.5;
            int i0 = (int)Math.Floor(fi), j0 = (int)Math.Floor(fj);
            double ti = fi - i0, tj = fj - j0;
            var r = new Values();
            int folder = regions.Owner(lat, lon);
            double wsum = 0, dsum = 0;
            for (int k = 0; k < 4; k++)
            {
                int I = i0 + (k >> 1), J = j0 + (k & 1);
                double w = ((k >> 1) == 1 ? ti : 1 - ti) * ((k & 1) == 1 ? tj : 1 - tj);
                if (w <= 0 || !TryGet(folder, I, J, out var c, out int idx) || !Complete(c, idx)) continue;
                wsum += w;
                r.TMean += w * c.TMean[idx];
                r.TCold += w * (c.TCold?[idx] ?? c.TMean[idx]);
                r.TWarm += w * (c.TWarm?[idx] ?? c.TMean[idx]);
                r.Ppt += w * c.Ppt[idx];
                r.PJja += w * (c.PJja?[idx] ?? 0);
                r.ZRef += w * (c.ZRef?[idx] ?? 0);
                if (c.Dtr != null && !float.IsNaN(c.Dtr[idx])) { r.Dtr += w * c.Dtr[idx]; dsum += w; }
            }
            if (wsum < 1e-6) return r;
            r.InData = true;
            r.TMean /= wsum; r.TCold /= wsum; r.TWarm /= wsum; r.Ppt /= wsum; r.PJja /= wsum; r.ZRef /= wsum;
            r.Dtr = dsum > 1e-6 ? r.Dtr / dsum : double.NaN;
            return r;
        }

        /// <summary>Whether every layer a sample reads has data at the pixel (a nodata pixel in one layer would poison the averages).</summary>
        static bool Complete(Cell c, int idx) =>
            !float.IsNaN(c.TMean[idx]) && !float.IsNaN(c.Ppt[idx]) && !(c.TCold != null && float.IsNaN(c.TCold[idx]))
            && !(c.TWarm != null && float.IsNaN(c.TWarm[idx])) && !(c.PJja != null && float.IsNaN(c.PJja[idx])) && !(c.ZRef != null && float.IsNaN(c.ZRef[idx]));

        bool TryGet(int folder, int I, int J, out Cell c, out int idx)
        {
            int lat0 = 89 - Math.DivRem(I, SamplesPerDegree, out int ri);
            if (ri < 0) { lat0++; ri += SamplesPerDegree; }
            int lon0 = -180 + (int)Math.Floor(J / (double)SamplesPerDegree);
            int rj = J - (lon0 + 180) * SamplesPerDegree;
            idx = ri * SamplesPerDegree + rj;
            c = CellOf(folder, Key(lat0, lon0));
            return c != null;
        }

        // ------------------------------------------------------------ vanilla's units

        /// <summary>A temperature (°C) in vanilla's climate map units (0–255, 4.25 a degree from −20 °C), rounded.</summary>
        public static int TemperatureUnits(double celsius) => Math.Clamp((int)Math.Round((celsius + 20) * 4.25), 0, 255);

        /// <summary>
        /// Annual precipitation (mm) to vanilla's rain (0–255), piecewise linear between these points. Anchored on vanilla's
        /// own climate envelopes (treengenproperties.json: bristlecone pine 40–80, acacia savanna 80–140, English oak 95–170,
        /// redwood and river birch 180+, kapok rainforest 185+) and on its grass and leaf tint map, which is greenest at
        /// 170–195 and turns olive and brown above about 200 at temperate temperatures. So the wettest places in Oregon (the
        /// Coast Range's 3–4.5 m a year) top out near 200, a temperate valley (Willamette, 1.1 m) is 170, and the high
        /// desert (250–300 mm) is 50–65. docs/FORMAT.md "Climate" has the table and the reasoning.
        /// </summary>
        public static readonly (double mm, double rain)[] RainTable =
        {
            (0, 0), (200, 40), (300, 65), (500, 100), (800, 145), (1100, 170), (2000, 188), (3500, 200), (5000, 205),
        };

        public static int RainUnits(double mm)
        {
            var t = RainTable;
            if (mm <= t[0].mm) return (int)t[0].rain;
            for (int i = 1; i < t.Length; i++)
                if (mm <= t[i].mm)
                {
                    double f = (mm - t[i - 1].mm) / (t[i].mm - t[i - 1].mm);
                    return (int)Math.Round(t[i - 1].rain + f * (t[i].rain - t[i - 1].rain));
                }
            return (int)t[^1].rain;
        }

        /// <summary>The annual precipitation (mm) of a rain unit: <see cref="RainUnits"/> read backwards (at most 5,000).</summary>
        public static double RainMm(double units)
        {
            var t = RainTable;
            for (int i = 1; i < t.Length; i++)
                if (units <= t[i].rain)
                    return t[i - 1].mm + Math.Max(0, units - t[i - 1].rain) / (t[i].rain - t[i - 1].rain) * (t[i].mm - t[i - 1].mm);
            return t[^1].mm;
        }
    }
}
