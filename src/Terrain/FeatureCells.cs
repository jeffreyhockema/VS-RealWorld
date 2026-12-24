using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading;
using Newtonsoft.Json.Linq;

namespace RealWorld.Terrain
{
    /// <summary>A loaded piece of feature data that says how much memory it holds.</summary>
    interface ISized { long Bytes { get; } }

    /// <summary>One cell's store of a kind, read for <see cref="FeatureCache"/>.</summary>
    static class FeatureLoad
    {
        /// <summary>
        /// Reads a cell's store. An I/O error (the file held by another process: a bake or a data fetch writing it) is tried
        /// again twice, a moment apart; if it persists the query gets an empty store that the cache does not keep, so a later
        /// query reads the cell again. Any other failure gives an empty store that is kept (the file is damaged).
        /// </summary>
        public static T Load<T>(long key, Func<long, T> read, Func<T> empty, Action<string> log, string what, string without) where T : class
        {
            for (int attempt = 0; ; attempt++)
            {
                try { return read(key); }
                catch (IOException) when (attempt < 2) { Thread.Sleep(100 << (2 * attempt)); }
                catch (IOException e)
                {
                    log?.Invoke($"Real World: could not read {what} of cell {key}: {e.Message}; {without} for now (tried again later)");
                    throw new FeatureCache.NotCached(empty(), e);
                }
                catch (Exception e)
                {
                    log?.Invoke($"Real World: could not read {what} of cell {key}: {e.Message}; {without}");
                    return empty();
                }
            }
        }
    }

    /// <summary>
    /// The per-cell feature files of one kind (.rwl, .rwr, .rwb) of every data folder, found once at start (only their headers are
    /// read): which 1° cells have a file, in which folders. A folder with no per-cell files of the kind but a whole-bake file
    /// (format 1) is read whole, as one more "cell" (<see cref="WholeKey"/>) that every query includes.
    /// </summary>
    sealed class CellFiles
    {
        public struct F { public int Folder; public string Path; }

        public const long WholeKey = long.MinValue;
        static readonly Regex CellFile = new Regex(@"^([ns])(\d{2})([ew])(\d{3})$", RegexOptions.IgnoreCase);

        public readonly Dictionary<long, List<F>> Cells = new Dictionary<long, List<F>>();
        public readonly List<F> Whole = new List<F>();
        public readonly List<(int Folder, JObject Header)> Headers = new List<(int, JObject)>();
        public JObject Header { get; private set; }
        public string Describe { get; private set; }
        public bool Any => Cells.Count > 0 || Whole.Count > 0;

        public static long Key(int lat0, int lon0) => ((long)(lat0 + 200) << 16) | (long)(lon0 + 500);
        public static (int Lat0, int Lon0) Unkey(long k) => ((int)(k >> 16) - 200, (int)(k & 0xFFFF) - 500);

        public static CellFiles Discover(Data.DataRegions regions, string wholeName, string ext, string magic, Action<string> log)
        {
            var c = new CellFiles();
            int files = 0, wholes = 0;
            for (int f = 0; f < regions.Count; f++)
            {
                string dir = regions.Folders[f].Dir;
                if (!Directory.Exists(dir)) continue;
                int found = 0;
                // each data folder (a state's release) is a bake of its own, and ownership decides between folders: only cells of
                // different bakes in one folder are a problem
                string bake = null; bool mixed = false;
                var names = Directory.GetFiles(dir, "*" + ext).ToList();
                names.Sort(StringComparer.OrdinalIgnoreCase);
                foreach (var path in names)
                {
                    var m = CellFile.Match(System.IO.Path.GetFileNameWithoutExtension(path));
                    if (!m.Success || !string.Equals(System.IO.Path.GetExtension(path), ext, StringComparison.OrdinalIgnoreCase)) continue;
                    try
                    {
                        JObject h;
                        using (var br = new BinaryReader(Data.DataIo.OpenRead(path, log)))
                        {
                            h = DataFile.ReadHeader(br, magic, out int format);
                            if (format != DataFile.CellFormat) throw new InvalidDataException($"a cell file must be format {DataFile.CellFormat}, not {format}");
                        }
                        int lat0 = int.Parse(m.Groups[2].Value) * (char.ToLowerInvariant(m.Groups[1].Value[0]) == 's' ? -1 : 1);
                        int lon0 = int.Parse(m.Groups[4].Value) * (char.ToLowerInvariant(m.Groups[3].Value[0]) == 'w' ? -1 : 1);
                        long key = Key(lat0, lon0);
                        if (!c.Cells.TryGetValue(key, out var list)) c.Cells[key] = list = new List<F>();
                        list.Add(new F { Folder = f, Path = path });
                        c.Headers.Add((f, h));
                        c.Header ??= h;
                        string id = (string)h["bakeId"];
                        if (bake == null) bake = id; else if (id != bake) mixed = true;
                        found++; files++;
                    }
                    catch (Exception e)
                    {
                        log?.Invoke($"Real World: could not read {path}: {e.Message}; it is left out");
                    }
                }
                if (mixed)
                    log?.Invoke($"Real World: WARNING: the {ext} cell files in {dir} come from different bakes; features along the cells' edges may be doubled or missing. Install the cells of one data release (or one bake) only.");
                if (found > 0)
                {
                    string whole0 = System.IO.Path.Combine(dir, wholeName);
                    if (File.Exists(whole0)) log?.Invoke($"Real World: ignoring {wholeName} because per-cell files (*{ext}) are present in {dir}.");
                    continue;
                }
                string whole = System.IO.Path.Combine(dir, wholeName);
                if (!File.Exists(whole)) continue;
                try
                {
                    using var br = new BinaryReader(Data.DataIo.OpenRead(whole, log));
                    var h = DataFile.ReadHeader(br, magic, out int wf);
                    if (wf != DataFile.Format) throw new InvalidDataException($"{wholeName} must be format {DataFile.Format}, not {wf}");
                    c.Whole.Add(new F { Folder = f, Path = whole });
                    c.Headers.Add((f, h));
                    c.Header ??= h;
                    wholes++;
                }
                catch (Exception e) when (regions.Count > 1)
                {
                    log?.Invoke($"Real World: could not read the {ext} files in {dir}: {e.Message}; that folder's are left out");
                }
            }
            if (!c.Any) return null;
            c.Describe = (files > 0 ? $"{files} cell file(s) (*{ext})" : "") + (files > 0 && wholes > 0 ? " and " : "") + (wholes > 0 ? wholeName : "");
            return c;
        }

        /// <summary>
        /// The cells (with a file) whose degree square touches a block rectangle widened by <paramref name="pad"/> blocks, in
        /// ascending key order, and always the whole-file "cell" when there is one. The same rectangle gives the same cells.
        /// </summary>
        public List<long> Touching(TerrainModel model, double x0, double z0, double x1, double z1, double pad)
        {
            var res = new List<long>();
            if (Whole.Count > 0) res.Add(WholeKey);
            if (Cells.Count == 0) return res;
            x0 -= pad; z0 -= pad; x1 += pad; z1 += pad;
            double la0 = double.MaxValue, la1 = double.MinValue, lo0 = double.MaxValue, lo1 = double.MinValue;
            for (int i = 0; i < 9; i++)
            {
                model.ToGeo(x0 + (x1 - x0) * (i % 3) / 2, z0 + (z1 - z0) * (i / 3) / 2, out double lat, out double lon);
                la0 = Math.Min(la0, lat); la1 = Math.Max(la1, lat); lo0 = Math.Min(lo0, lon); lo1 = Math.Max(lo1, lon);
            }
            const double eps = 0.0015;
            int a0 = (int)Math.Floor(la0 - eps), a1 = (int)Math.Floor(la1 + eps), o0 = (int)Math.Floor(lo0 - eps), o1 = (int)Math.Floor(lo1 + eps);
            if ((long)(a1 - a0 + 1) * (o1 - o0 + 1) > Cells.Count)
            {
                foreach (long k in Cells.Keys)
                {
                    var (la, lo) = Unkey(k);
                    if (la >= a0 && la <= a1 && lo >= o0 && lo <= o1) res.Add(k);
                }
                res.Sort();
                return res;
            }
            for (int la = a0; la <= a1; la++)
                for (int lo = o0; lo <= o1; lo++)
                    if (Cells.ContainsKey(Key(la, lo))) res.Add(Key(la, lo));
            res.Sort();
            return res;
        }

        /// <summary>The files of one cell key (or the whole-file list for <see cref="WholeKey"/>); none when no file covers it.</summary>
        public IEnumerable<F> FilesOf(long key) => key == WholeKey ? Whole : Cells.TryGetValue(key, out var l) ? l : Enumerable.Empty<F>();

        bool[] marks;
        readonly object marksLock = new object();

        /// <summary>Per data folder: whether its bake marks lake paths (flag bit 3 on water lines), from its headers, or else from a
        /// scan of its records (a bake that does not say).</summary>
        public bool[] LakeMarks(int folders, Action<string> log = null)
        {
            lock (marksLock)
            {
                if (marks != null) return marks;
                var m = new bool[folders];
                foreach (var (f, h) in Headers) if ((bool?)h["lakeMarks"] == true) m[f] = true;
                var scan = new List<int>();
                for (int f = 0; f < folders; f++)
                    if (!m[f] && (Cells.Values.Any(l => l.Any(x => x.Folder == f)) || Whole.Any(x => x.Folder == f))) scan.Add(f);
                foreach (int f in scan)
                {
                    foreach (var file in Cells.Values.SelectMany(l => l).Where(x => x.Folder == f).Concat(Whole.Where(x => x.Folder == f)))
                    {
                        try
                        {
                            using var br = new BinaryReader(new BufferedStream(Data.DataIo.OpenRead(file.Path), 1 << 20));
                            DataFile.ReadHeader(br, "RWL1", out int format);
                            var bs = br.BaseStream;
                            while (bs.Position < bs.Length && !m[f])
                            {
                                if (format == DataFile.CellFormat) { br.ReadUInt32(); uint len = br.ReadUInt32(); long end = bs.Position + len; ReadFlags(br); bs.Position = end; }
                                else { uint n = br.ReadUInt32(); br.ReadSingle(); br.ReadSingle(); uint fl = br.ReadUInt32(); if ((fl & 8) != 0) m[f] = true; bs.Position += 20L * n; }
                            }
                            void ReadFlags(BinaryReader r) { r.ReadUInt32(); r.ReadSingle(); r.ReadSingle(); if ((r.ReadUInt32() & 8) != 0) m[f] = true; }
                        }
                        catch (Exception e)
                        {
                            // a damaged file reads as "no marks": every lake path in it then flows like a stream
                            log?.Invoke($"Real World: could not scan {file.Path} for lake-path marks: {e.Message}");
                        }
                        if (m[f]) break;
                    }
                }
                return marks = m;
            }
        }
    }

    /// <summary>
    /// The cells' data in memory, shared by the three kinds: each entry is loaded once, by whichever thread asks first (the others
    /// wait), and the least recently used are dropped when the total passes the budget. Entries are immutable and queries copy what
    /// they need, so dropping one never harms a reader; a dropped cell is read again, and reads the same.
    /// </summary>
    public sealed class FeatureCache
    {
        sealed class Entry
        {
            public object Value;
            public long Bytes;
            public long Stamp;
            public bool Loaded;
            /// <summary>Dropped from the cache (under the entry's lock): it no longer counts towards the total.</summary>
            public bool Gone;
            /// <summary>Loads that failed for now (<see cref="NotCached"/>), each tried again on a later query.</summary>
            public int Failures;
        }

        /// <summary>
        /// Thrown by a load that failed for a reason that may pass (the file held by another process, a sharing violation): the
        /// query gets <see cref="Fallback"/> (an empty store) and the cell is not kept, so a later query reads it again. After
        /// <see cref="MaxFailures"/> such failures the empty store is kept, as for a damaged file.
        /// </summary>
        internal sealed class NotCached : Exception
        {
            public readonly object Fallback;
            public NotCached(object fallback, Exception inner) : base(inner.Message, inner) { Fallback = fallback; }
        }
        const int MaxFailures = 3;

        readonly ConcurrentDictionary<(int Kind, long Key), Entry> map = new ConcurrentDictionary<(int, long), Entry>();
        long total;
        long budget;
        long loads, evictions, peak;
        readonly object trimLock = new object();
        /// <summary>How long (ms) an entry stays after its last use at least: a chunk's several queries must not reload each other.</summary>
        const long GraceMs = 20000;

        public FeatureCache(long budgetMb) { budget = Math.Max(64, budgetMb) << 20; }

        public long Budget => budget;
        public long Bytes => Interlocked.Read(ref total);
        public long Peak => Interlocked.Read(ref peak);
        public int Count => map.Count(e => e.Value.Loaded);
        public long Loads => Interlocked.Read(ref loads);
        public long Evictions => Interlocked.Read(ref evictions);

        /// <summary>The cell's data of a kind, loading it when it is not there.</summary>
        internal T Get<T>(int kind, long key, Func<T> load) where T : class, ISized
        {
            var e = map.GetOrAdd((kind, key), _ => new Entry());
            Volatile.Write(ref e.Stamp, Environment.TickCount64);
            if (Volatile.Read(ref e.Loaded)) return (T)e.Value;
            bool loaded = false;
            lock (e)
            {
                if (!e.Loaded)
                {
                    T v;
                    try { v = load(); }
                    catch (NotCached nc)
                    {
                        if (++e.Failures < MaxFailures) return (T)nc.Fallback;
                        v = (T)nc.Fallback;
                    }
                    e.Value = v;
                    e.Bytes = v.Bytes;
                    Volatile.Write(ref e.Loaded, true);
                    long t = Interlocked.Add(ref total, e.Bytes);
                    long p;
                    while (t > (p = Interlocked.Read(ref peak))) Interlocked.CompareExchange(ref peak, t, p);
                    Interlocked.Increment(ref loads);
                    loaded = true;
                }
            }
            Volatile.Write(ref e.Stamp, Environment.TickCount64);
            if (loaded) Trim();
            return (T)e.Value;
        }

        /// <summary>Adds bytes a cell's store grew by after loading (its derived mouths) to its entry and the total, together, so
        /// that dropping the entry takes them off again. Nothing when that store is no longer the entry's (dropped and read again).</summary>
        internal void Grew(int kind, long key, object store, long bytes)
        {
            if (bytes <= 0 || !map.TryGetValue((kind, key), out var e)) return;
            lock (e)
            {
                if (e.Gone || !e.Loaded || !ReferenceEquals(e.Value, store)) return;
                e.Bytes += bytes;
                long t = Interlocked.Add(ref total, bytes);
                long p;
                while (t > (p = Interlocked.Read(ref peak))) Interlocked.CompareExchange(ref peak, t, p);
            }
            Trim();   // outside the entry's lock (Trim takes entry locks itself)
        }

        void Trim()
        {
            if (Interlocked.Read(ref total) <= budget) return;
            if (!Monitor.TryEnter(trimLock)) return;
            try
            {
                long now = Environment.TickCount64;
                var old = map.Where(kv => kv.Value.Loaded && now - Volatile.Read(ref kv.Value.Stamp) > GraceMs)
                    .OrderBy(kv => Volatile.Read(ref kv.Value.Stamp)).ToList();
                foreach (var kv in old)
                {
                    if (Interlocked.Read(ref total) <= budget * 9 / 10) break;
                    if (map.TryRemove(kv.Key, out var e))
                    {
                        lock (e)
                        {
                            e.Gone = true;
                            Interlocked.Add(ref total, -e.Bytes);
                        }
                        Interlocked.Increment(ref evictions);
                    }
                }
            }
            finally { Monitor.Exit(trimLock); }
        }

        public string Describe()
        {
            var parts = new List<string>();
            foreach (var g in map.Where(kv => kv.Value.Loaded).GroupBy(kv => kv.Key.Kind).OrderBy(g => g.Key))
                parts.Add($"{KindName(g.Key)} {g.Count()} cells {g.Sum(kv => kv.Value.Bytes) >> 20} MB");
            return $"{(parts.Count == 0 ? "nothing loaded" : string.Join(", ", parts))}; budget {budget >> 20} MB, peak {Peak >> 20} MB, {Loads} loads, {Evictions} dropped";
        }

        public static string KindName(int k) => k == 0 ? "streams" : k == 1 ? "roads" : k == JoinKind ? "stream joins" : "footprints";
        /// <summary>The kind of the stream joins' tiles (<see cref="WaterLines"/>; 0 streams, 1 roads, 2 footprints).</summary>
        internal const int JoinKind = 3;
    }

    /// <summary>
    /// Lines held as chains: the vertices of each run of kept segments once (x, z), a flag per vertex for "a segment starts here"
    /// (segment g runs from vertex g to g + 1), and per run the key of its first segment. A key orders segments as the whole bake's
    /// file would (data folder, feature id, place along the feature); a feature that is in two cells' files has the same keys in both.
    /// </summary>
    abstract class ChainStore : ISized
    {
        public float[] Vx, Vz;
        public byte[] Sflag;
        public int[] RunFirst;
        public ulong[] RunKey;
        public BucketIndex Buckets;

        public int RunOf(int g) { int r = Array.BinarySearch(RunFirst, g); return r >= 0 ? r : ~r - 1; }
        public ulong KeyOf(int g, int r) => RunKey[r] + (ulong)(g - RunFirst[r]);
        public abstract long Bytes { get; }
        protected long ChainBytes => 8L * Vx.Length + Sflag.Length + 12L * RunFirst.Length + (Buckets?.Bytes ?? 0);

        /// <summary>The key of a feature's segment: its folder, id and place along the feature (below 2^63: the top bit is for mouths).</summary>
        public static ulong Key(int folder, uint id, int ord) => ((ulong)folder << 58) | ((ulong)id << 26) | (uint)ord;
    }

    static class Gather
    {
        public struct Item { public ulong Key; public ChainStore S; public int G; }

        /// <summary>
        /// The segments in the buckets over a block rectangle, from some cells' stores, in the order a single index over the
        /// whole bake gives: buckets by x then z, and within a bucket by key (a segment in two stores is taken once).
        /// </summary>
        public static void Run(List<ChainStore> stores, int x0, int z0, int x1, int z1, HashSet<ulong> seen, List<Item> tmp, Action<ChainStore, int, int, ulong> add)
        {
            seen.Clear();
            int bx0 = (int)Math.Floor((double)x0 / 64), bx1 = (int)Math.Floor((double)x1 / 64);
            int bz0 = (int)Math.Floor((double)z0 / 64), bz1 = (int)Math.Floor((double)z1 / 64);
            for (int bxi = bx0; bxi <= bx1; bxi++)
                for (int bzi = bz0; bzi <= bz1; bzi++)
                {
                    tmp.Clear();
                    foreach (var s in stores)
                        if (s.Buckets.TryGet(bxi, bzi, out int from, out int to))
                            for (int k = from; k < to; k++)
                            {
                                int g = s.Buckets.Items[k];
                                int r = s.RunOf(g);
                                tmp.Add(new Item { Key = s.KeyOf(g, r), S = s, G = g });
                            }
                    if (tmp.Count == 0) continue;
                    if (tmp.Count > 1) tmp.Sort((a, b) => a.Key.CompareTo(b.Key));
                    foreach (var it in tmp)
                        if (seen.Add(it.Key)) add(it.S, it.G, it.S.RunOf(it.G), it.Key);
                }
        }
    }
}
