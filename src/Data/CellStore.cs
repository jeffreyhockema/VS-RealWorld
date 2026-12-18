using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Threading;
using Microsoft.Win32.SafeHandles;
using Newtonsoft.Json.Linq;

namespace RealWorld.Data
{
    /// <summary>
    /// Reads the baker's 1° data cells (docs/FORMAT.md) on demand: one file per cell, each an index of zlib tiles. Tiles are
    /// decoded when first sampled and kept in a bounded cache shared by every thread (world generation runs on its own
    /// threads; commands on the main one). A missing cell, an empty tile, a layer a cell lacks, and a tile that cannot be
    /// read (a truncated or damaged file) all read as nodata. With several data folders (<see cref="DataRegions"/>) a place
    /// is read from the folder that owns it; the tile cache is shared by them all.
    /// </summary>
    public sealed class CellStore : IDisposable
    {
        public const int SamplesPerDegree = 10800;
        public const short NoData = short.MinValue;
        /// <summary>The cell format this reader understands (docs/FORMAT.md).</summary>
        public const int Format = 1;
        /// <summary>A header longer than this is taken as a damaged file.</summary>
        public const int MaxHeaderBytes = 16 << 20;
        /// <summary>How many tile read failures are logged (each failed tile then reads as nodata).</summary>
        const int MaxLoggedFailures = 20;

        readonly DataRegions regions;
        readonly Action<string> log;
        /// <summary>The grid's samples per degree (<see cref="SamplesPerDegree"/> for <c>.rwc</c>, finer for the lidar
        /// detail's <c>.rwd</c>), and the files' extension.</summary>
        readonly int spd;
        readonly string ext;
        readonly ConcurrentDictionary<int, Cell> cells = new ConcurrentDictionary<int, Cell>();
        /// <summary>Cells that could not be read for a fault that may pass (<see cref="DataIo"/>), and when to try them again: never kept as empty.</summary>
        readonly ConcurrentDictionary<int, long> tryAgainAt = new ConcurrentDictionary<int, long>();
        readonly ConcurrentDictionary<long, Tile> tiles = new ConcurrentDictionary<long, Tile>();
        readonly int maxTiles;
        /// <summary>Tiles kept when a store is made without a count: ModConfig/realworld.json CacheTiles (DataConfig), set when the data release is prepared.</summary>
        public static int DefaultMaxTiles = 256;
        long clock;
        int failures;
        volatile bool disposed;
        /// <summary>Taken to add an opened cell and by Dispose, so no handle is added after Dispose has closed them.</summary>
        readonly object openGate = new object();
        // layer name → a small id for the tile cache key, handed out once per name (thread-safe: GetOrAdd may run the
        // factory twice for one name, which only wastes an id)
        readonly ConcurrentDictionary<string, int> layerIds = new ConcurrentDictionary<string, int>();
        int nextLayerId = -1;

        public string Directory => regions.Root;

        /// <summary>A message to the logger this store was made with (the mod's log), for callers that have no logger of their own.</summary>
        public void Log(string message) => log?.Invoke(message);

        public CellStore(DataRegions regions, Action<string> log, int maxTiles = 0, string extension = ".rwc", int samplesPerDegree = SamplesPerDegree)
        {
            this.regions = regions;
            this.log = log;
            this.maxTiles = maxTiles > 0 ? maxTiles : DefaultMaxTiles;
            ext = extension;
            spd = samplesPerDegree;
        }

        /// <summary>Whether any file of this store's kind is in any of its folders (a lidar detail store with nothing to read is not kept).</summary>
        public bool AnyFiles()
        {
            foreach (var f in regions.Folders)
            {
                if (!System.IO.Directory.Exists(f.Dir)) continue;
                using var e = System.IO.Directory.EnumerateFiles(f.Dir, "*" + ext).GetEnumerator();
                if (e.MoveNext()) return true;
            }
            return false;
        }

        sealed class Cell
        {
            public string Name;
            public SafeFileHandle Handle;
            public int TileSize, TilesPerSide;
            /// <summary>Per layer name: the tile index (offset, length) and the layer's scale, offset and nodata.</summary>
            public Dictionary<string, LayerIndex> Layers = new Dictionary<string, LayerIndex>();
            /// <summary>The same layers by layer id (<see cref="LayerHandle"/>), null where the cell lacks one: a lookup without hashing a name.</summary>
            public LayerIndex[] ById = Array.Empty<LayerIndex>();
            public LayerIndex Layer(int id) => (uint)id < (uint)ById.Length ? ById[id] : null;
        }

        sealed class LayerIndex
        {
            public long[] Offsets;
            /// <summary>Compressed length per tile: 0 all nodata, −1 an entry that points past the end of the file.</summary>
            public int[] Lengths;
            public double Scale, Offset;
            public short NoData;
            public int Id;
            /// <summary>Tiles stored as second differences ("delta2", docs/FORMAT.md "Tile encodings").</summary>
            public bool Delta2;
        }

        sealed class Tile
        {
            public short[] Samples; // null: all nodata
            public long LastUse;
            /// <summary>Set (after Samples) once the tile has been decoded; the first thread to need it decodes it under the tile's own lock.</summary>
            public volatile bool Loaded;
            /// <summary>After a read that failed for a fault that may pass: when to try again (the tile stays not Loaded).</summary>
            public long TryAgainAt;
        }

        static int CellKey(int latIndex, int lonIndex) => latIndex * 360 + lonIndex;

        public static string CellName(int lat0, int lon0) =>
            (lat0 >= 0 ? "n" : "s") + Math.Abs(lat0).ToString("00") + (lon0 >= 0 ? "e" : "w") + Math.Abs(lon0).ToString("000");

        int LayerId(string name) => layerIds.GetOrAdd(name, _ => Interlocked.Increment(ref nextLayerId));

        /// <summary>A layer's handle for <see cref="Sample(int, double, double, bool)"/>: look it up once (a field), not per sample.</summary>
        public int LayerHandle(string name) => LayerId(name);

        /// <summary>The cell of a data folder at a cell row (from the north pole) and column (from 180° W); one with no handle if it has no file.</summary>
        Cell GetCell(int folder, int cellRow, int cellCol)
        {
            int key = (folder << 16) | CellKey(cellRow, cellCol);
            if (cells.TryGetValue(key, out var c)) return c;
            // after Dispose (a world generation thread finishing late): no new handles that nothing would close
            if (disposed || TooSoon(key)) return new Cell { Name = CellName(89 - cellRow, cellCol - 180) };
            // one thread opens a cell (its file, its header, its log line); the others asking meanwhile wait for it
            lock (openGates[key & (openGates.Length - 1)])
            {
                if (cells.TryGetValue(key, out c)) return c;
                if (TooSoon(key)) return new Cell { Name = CellName(89 - cellRow, cellCol - 180) };
                return OpenAndAdd(key, folder, cellRow, cellCol);
            }
        }

        bool TooSoon(int key) => !tryAgainAt.IsEmpty && tryAgainAt.TryGetValue(key, out long at) && Environment.TickCount64 < at;

        readonly object[] openGates = NewGates();
        static object[] NewGates() { var g = new object[16]; for (int i = 0; i < g.Length; i++) g[i] = new object(); return g; }

        Cell OpenAndAdd(int key, int folder, int cellRow, int cellCol)
        {
            Cell c;
            try { c = Open(folder, 89 - cellRow, cellCol - 180); }
            catch (Exception e) when (DataIo.Passing(e))
            {
                string name = CellName(89 - cellRow, cellCol - 180);
                tryAgainAt[key] = Environment.TickCount64 + DataIo.AgainMs;
                log?.Invoke($"Real World: ERROR: data cell {name} could not be read ({e.Message}). Chunks generated there before it can be read again are open sea: check the disk that holds {Directory}.");
                return new Cell { Name = name };
            }
            tryAgainAt.TryRemove(key, out _);
            // Dispose may run while the file was being opened: adding and disposing under one lock means a handle is either
            // in the dictionary when Dispose closes them all, or is closed here, never left open (a locked .rwc)
            lock (openGate)
            {
                if (!disposed)
                {
                    var won = cells.GetOrAdd(key, c);
                    if (!ReferenceEquals(won, c)) c.Handle?.Dispose();
                    return won;
                }
            }
            c.Handle?.Dispose();
            return new Cell { Name = c.Name };
        }

        Cell Open(int folder, int lat0, int lon0)
        {
            string name = CellName(lat0, lon0);
            string path = Path.Combine(regions.Folders[folder].Dir, name + ext);
            if (!File.Exists(path)) return new Cell { Name = name };
            return DataIo.Read($"data cell {name}", log, () => OpenFile(name, path));
        }

        /// <summary>Opens a cell file and reads its index. A damaged file is an empty cell; a fault that may pass is thrown.</summary>
        Cell OpenFile(string name, string path)
        {
            SafeFileHandle handle = null;
            try
            {
                handle = File.OpenHandle(path, FileMode.Open, FileAccess.Read, FileShare.Read, FileOptions.RandomAccess);
                long fileLength = RandomAccess.GetLength(handle);
                var head = new byte[8];
                ReadExactly(handle, head, 0);
                if (Encoding.ASCII.GetString(head, 0, 4) != "RWC1") throw new InvalidDataException("not an RWC1 file");
                int jsonLen = BitConverter.ToInt32(head, 4);
                if (jsonLen <= 0 || jsonLen > MaxHeaderBytes || 8L + jsonLen > fileLength) throw new InvalidDataException("bad header length");
                var jsonBytes = new byte[jsonLen];
                ReadExactly(handle, jsonBytes, 8);
                var header = JObject.Parse(Encoding.UTF8.GetString(jsonBytes));
                int format = (int?)header["format"] ?? Format;
                if (format != Format) throw new InvalidDataException($"format {format}, but this version of Real World reads format {Format} (update the mod, or bake with a matching baker)");
                var cell = new Cell
                {
                    Name = name,
                    TileSize = (int?)header["tileSize"] ?? 0,
                    TilesPerSide = (int?)header["tilesPerSide"] ?? 0,
                };
                if ((int?)header["samplesPerDegree"] != spd || cell.TileSize <= 0 || cell.TileSize * cell.TilesPerSide != spd)
                    throw new InvalidDataException("unexpected grid");
                int n = cell.TilesPerSide * cell.TilesPerSide;
                long pos = 8 + jsonLen;
                int bad = 0;
                foreach (JObject layer in (JArray)header["layers"] ?? new JArray())
                {
                    // every layer has an index, in header order, whether this reader knows it or not
                    var buf = new byte[n * 12];
                    ReadExactly(handle, buf, pos);
                    pos += buf.Length;
                    string layerName = (string)layer["name"];
                    string encoding = (string)layer["encoding"];
                    // a layer this reader does not know, or stored in a way it cannot decode
                    if ((string)layer["type"] != "int16" || layerName == null || encoding != null && encoding != "delta2") continue;
                    var nd = layer["nodata"];
                    var li = new LayerIndex
                    {
                        Offsets = new long[n],
                        Lengths = new int[n],
                        Scale = (double?)layer["scale"] ?? 1,
                        Offset = (double?)layer["offset"] ?? 0,
                        NoData = nd != null && nd.Type == JTokenType.Integer && (long)nd >= short.MinValue && (long)nd <= short.MaxValue ? (short)(long)nd : NoData,
                        Id = LayerId(layerName),
                        Delta2 = encoding == "delta2",
                    };
                    for (int i = 0; i < n; i++)
                    {
                        long off = BitConverter.ToInt64(buf, i * 12);
                        int len = BitConverter.ToInt32(buf, i * 12 + 8);
                        if (len < 0 || len > 0 && (off < pos || off + len > fileLength)) { len = -1; bad++; }
                        li.Offsets[i] = off;
                        li.Lengths[i] = len;
                    }
                    cell.Layers[layerName] = li;
                }
                int maxId = -1;
                foreach (var l in cell.Layers.Values) maxId = Math.Max(maxId, l.Id);
                cell.ById = new LayerIndex[maxId + 1];
                foreach (var l in cell.Layers.Values) cell.ById[l.Id] = l;
                cell.Handle = handle;
                log?.Invoke($"Real World: opened data cell {name} ({string.Join(", ", cell.Layers.Keys)})");
                if (bad > 0) log?.Invoke($"Real World: data cell {path} has {bad} tile(s) past the end of the file (an interrupted bake?); they read as ocean. Bake it again to fix.");
                return cell;
            }
            catch (Exception e)
            {
                handle?.Dispose();
                if (DataIo.Passing(e)) throw;
                log?.Invoke($"Real World: could not read data cell {path}: {e.Message}; it reads as ocean");
                return new Cell { Name = name };
            }
        }

        static void ReadExactly(SafeFileHandle h, byte[] buf, long offset, int length = -1)
        {
            int done = 0;
            if (length < 0) length = buf.Length;
            while (done < length)
            {
                int n = RandomAccess.Read(h, buf.AsSpan(done, length - done), offset + done);
                if (n <= 0) throw new EndOfStreamException();
                done += n;
            }
        }

        int WrapJ(int J) => ((J % (360 * spd)) + 360 * spd) % (360 * spd);

        /// <summary>A raw stored sample of a layer at global indices, or <see cref="NoData"/>.</summary>
        public short Raw(string layer, int I, int J, out LayerScale scale) =>
            Raw(LayerId(layer), regions.Owner(90 - (I + 0.5) / spd, (J + 0.5) / spd - 180), I, J, out scale);

        short Raw(int layer, int folder, int I, int J, out LayerScale scale)
        {
            scale = default;
            if (I < 0 || I >= 180 * spd) return NoData;
            J = WrapJ(J);
            int cr = I / spd, cc = J / spd;
            var cell = GetCell(folder, cr, cc);
            var li = cell.Layer(layer);
            if (cell.Handle == null || li == null) return NoData;
            scale = new LayerScale(li.Scale, li.Offset, li.NoData);
            int i = I - cr * spd, j = J - cc * spd;
            int tr = i / cell.TileSize, tc = j / cell.TileSize;
            var tile = GetTile(cell, li, folder, cr, cc, tr * cell.TilesPerSide + tc);
            if (tile.Samples == null) return li.NoData;
            return tile.Samples[(i - tr * cell.TileSize) * cell.TileSize + (j - tc * cell.TileSize)];
        }

        public readonly struct LayerScale
        {
            public readonly double Scale, Offset;
            public readonly short NoData;
            public LayerScale(double s, double o, short nd) { Scale = s; Offset = o; NoData = nd; }
        }

        Tile GetTile(Cell cell, LayerIndex li, int folder, int cr, int cc, int tileIndex)
        {
            // folder < 2^7, cell key < 2^16, tile index < 2^28 (any grid that tiles 10800), layer id < 2^12
            long key = ((long)folder << 56) | ((long)CellKey(cr, cc) << 40) | ((long)tileIndex << 12) | (uint)(li.Id & 0xFFF);
            // the clock only moves when a tile is added: the last-use stamp is coarse (it orders tiles for eviction, nothing
            // else), so a sample costs no interlocked step and writes the stamp only when it is stale
            long now = Volatile.Read(ref clock);
            if (!tiles.TryGetValue(key, out var t))
            {
                now = Interlocked.Increment(ref clock);
                var fresh = new Tile { LastUse = now };
                t = tiles.GetOrAdd(key, fresh);
                if (ReferenceEquals(t, fresh) && tiles.Count > maxTiles) Evict();
            }
            else if (t.LastUse != now) t.LastUse = now;
            // one thread decodes a tile; another needing it meanwhile waits for it instead of decoding it again
            if (!t.Loaded)
            {
                lock (t)
                {
                    if (!t.Loaded && Environment.TickCount64 >= t.TryAgainAt)
                    {
                        if (Decode(t, cell, li, tileIndex)) t.Loaded = true;
                        else t.TryAgainAt = Environment.TickCount64 + DataIo.AgainMs;
                    }
                }
            }
            return t;
        }

        /// <summary>Reads and unpacks a tile. False when it could not be read for a fault that may pass: it is tried again later.</summary>
        bool Decode(Tile t, Cell cell, LayerIndex li, int tileIndex)
        {
            int len = li.Lengths[tileIndex];
            if (len > 0)
            {
                try
                {
                    // the compressed bytes come from the pool and the tile is unpacked straight into its samples: no large
                    // temporary arrays (they would land on the large object heap, as tiles are decoded again and again on a small cache)
                    var comp = System.Buffers.ArrayPool<byte>.Shared.Rent(len);
                    short[] s;
                    try
                    {
                        DataIo.Read($"data cell {cell.Name}", log, () => { ReadExactly(cell.Handle, comp, li.Offsets[tileIndex], len); return true; });
                        s = new short[cell.TileSize * cell.TileSize];
                        var bytes = System.Runtime.InteropServices.MemoryMarshal.AsBytes(s.AsSpan());   // little-endian, as every platform the game runs on
                        using var z = new ZLibStream(new MemoryStream(comp, 0, len), CompressionMode.Decompress);
                        int done = 0;
                        while (done < bytes.Length)
                        {
                            int n = z.Read(bytes.Slice(done));
                            if (n <= 0) throw new InvalidDataException("the tile is shorter than its size");
                            done += n;
                        }
                    }
                    finally { System.Buffers.ArrayPool<byte>.Shared.Return(comp); }
                    if (li.Delta2) UndoDelta2(s, cell.TileSize);
                    t.Samples = s;
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is InvalidDataException || e is ObjectDisposedException)
                {
                    if (DataIo.Passing(e))
                    {
                        if (Interlocked.Increment(ref failures) <= MaxLoggedFailures)
                            log?.Invoke($"Real World: ERROR: tile {tileIndex} of data cell {cell.Name} could not be read ({e.Message}). Chunks generated there before it can be read again are open sea: check the disk that holds {Directory}.");
                        return false;
                    }
                    // a damaged tile reads as nodata (ocean) rather than failing every chunk that touches it
                    if (Interlocked.Increment(ref failures) <= MaxLoggedFailures)
                        log?.Invoke($"Real World: could not read tile {tileIndex} of data cell {cell.Name}: {e.Message}; it reads as ocean");
                }
            }
            return true;
        }

        /// <summary>Decodes a "delta2" tile in place: sums down each column, then along each row, wrapping at 16 bits (the
        /// baker encodes in the same wrapping arithmetic, so this is exact).</summary>
        static void UndoDelta2(short[] s, int ts)
        {
            unchecked
            {
                for (int i = 1; i < ts; i++)
                {
                    int row = i * ts, prev = row - ts;
                    for (int j = 0; j < ts; j++) s[row + j] = (short)(s[row + j] + s[prev + j]);
                }
                for (int i = 0; i < ts; i++)
                {
                    int row = i * ts;
                    for (int j = 1; j < ts; j++) s[row + j] = (short)(s[row + j] + s[row + j - 1]);
                }
            }
        }

        readonly object evictGate = new object();

        void Evict()
        {
            if (!Monitor.TryEnter(evictGate)) return;
            try
            {
                if (tiles.Count <= maxTiles) return;
                // sort a snapshot of the last-use times: other threads keep updating them, and a comparison that changes
                // while List.Sort runs can make it throw
                var list = new List<(long key, long use)>(tiles.Count + 16);
                foreach (var kv in tiles) list.Add((kv.Key, kv.Value.LastUse));
                list.Sort((a, b) => a.use.CompareTo(b.use));
                int remove = list.Count - maxTiles * 3 / 4;
                for (int i = 0; i < remove; i++) tiles.TryRemove(list[i].key, out _);
            }
            finally { Monitor.Exit(evictGate); }
        }

        /// <summary>
        /// A layer's real value at a point, Catmull-Rom bicubic over the 4×4 samples around it (bilinear where any of the
        /// inner 2×2 neighbours' ring is nodata), NaN where the nearest samples are nodata. With bilinear, always bilinear: no
        /// overshoot past the samples (water levels, where a value just past a step flips a block).
        /// </summary>
        public double Sample(string layer, double lat, double lon, bool bilinear = false) => Sample(LayerId(layer), lat, lon, bilinear);

        /// <summary>As <see cref="Sample(string, double, double, bool)"/>, by a handle from <see cref="LayerHandle"/>.</summary>
        public double Sample(int layer, double lat, double lon, bool bilinear = false)
        {
            double u = (90 - lat) * spd - 0.5, v = (lon + 180) * spd - 0.5;
            // NaN or far off the globe (a bad coordinate): nothing there
            if (!(u > -4 && u < 180 * spd + 4 && v > -1e9 && v < 1e9)) return double.NaN;
            int i0 = (int)Math.Floor(u), j0 = (int)Math.Floor(v);
            double fu = u - i0, fv = v - j0;
            Span<double> g = stackalloc double[16];
            int folder = regions.Owner(lat, lon);
            if (!Window(layer, folder, i0 - 1, j0 - 1, g))
            {
                for (int a = 0; a < 4; a++)
                {
                    for (int b = 0; b < 4; b++)
                    {
                        short r = Raw(layer, folder, i0 - 1 + a, j0 - 1 + b, out var s);
                        g[a * 4 + b] = r == NoData || (s.Scale != 0 && r == s.NoData) ? double.NaN : r * s.Scale + s.Offset;
                    }
                }
            }
            bool all = true;
            for (int k = 0; k < 16; k++) if (double.IsNaN(g[k])) { all = false; break; }
            if (all && !bilinear)
            {
                Span<double> rows = stackalloc double[4];
                for (int a = 0; a < 4; a++) rows[a] = CatmullRom(g[a * 4], g[a * 4 + 1], g[a * 4 + 2], g[a * 4 + 3], fv);
                return CatmullRom(rows[0], rows[1], rows[2], rows[3], fu);
            }
            // bilinear over the inner four, using whichever are present
            double sum = 0, wsum = 0;
            for (int a = 1; a <= 2; a++)
            {
                for (int b = 1; b <= 2; b++)
                {
                    double val = g[a * 4 + b];
                    if (double.IsNaN(val)) continue;
                    double w = (a == 1 ? 1 - fu : fu) * (b == 1 ? 1 - fv : fv);
                    sum += val * w;
                    wsum += w;
                }
            }
            if (wsum < 0.5) return double.NaN;
            return sum / wsum;
        }

        /// <summary>
        /// The 4×4 real values from global sample (I, J) when they all lie in one tile (nearly always): one cell and tile
        /// lookup instead of sixteen. False when they straddle a tile, cell or the globe's edge (the caller reads them one by one).
        /// </summary>
        bool Window(int layer, int folder, int I, int J, Span<double> g)
        {
            if (I < 0 || I + 3 >= 180 * spd) return false;
            J = WrapJ(J);
            int cr = I / spd, cc = J / spd;
            if ((I + 3) / spd != cr || (J + 3) / spd != cc) return false;
            var cell = GetCell(folder, cr, cc);
            var li = cell.Layer(layer);
            if (cell.Handle == null || li == null)
            {
                g.Fill(double.NaN);
                return true;
            }
            int ts = cell.TileSize;
            int i = I - cr * spd, j = J - cc * spd;
            int tr = i / ts, tc = j / ts;
            if ((i + 3) / ts != tr || (j + 3) / ts != tc) return false;
            var tile = GetTile(cell, li, folder, cr, cc, tr * cell.TilesPerSide + tc);
            if (tile.Samples == null)
            {
                g.Fill(double.NaN);
                return true;
            }
            var samples = tile.Samples;
            int i1 = i - tr * ts, j1 = j - tc * ts;
            for (int a = 0; a < 4; a++)
            {
                int row = (i1 + a) * ts + j1;
                for (int b = 0; b < 4; b++)
                {
                    short r = samples[row + b];
                    g[a * 4 + b] = r == NoData || r == li.NoData ? double.NaN : r * li.Scale + li.Offset;
                }
            }
            return true;
        }

        static double CatmullRom(double p0, double p1, double p2, double p3, double t)
        {
            return p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)));
        }

        /// <summary>
        /// A layer's value at a point, bilinear over the four samples around it, with nodata (and a missing cell or tile)
        /// as 0: for an offset layer that is zero wherever it has nothing to add (the lidar detail, docs/FORMAT.md).
        /// </summary>
        public double SampleOffset(int layer, double lat, double lon)
        {
            double u = (90 - lat) * spd - 0.5, v = (lon + 180) * spd - 0.5;
            if (!(u > -2 && u < 180.0 * spd + 2 && v > -1e9 && v < 1e9)) return 0;
            int i0 = (int)Math.Floor(u), j0 = (int)Math.Floor(v);
            double fu = u - i0, fv = v - j0, sum = 0;
            int folder = regions.Owner(lat, lon);
            if (OffsetWindow(layer, folder, i0, j0, fu, fv, out sum)) return sum;
            sum = 0;
            for (int a = 0; a < 2; a++)
            {
                for (int b = 0; b < 2; b++)
                {
                    short r = Raw(layer, folder, i0 + a, j0 + b, out var s);
                    if (r == NoData || s.Scale == 0 || r == s.NoData) continue;
                    sum += (r * s.Scale + s.Offset) * (a == 0 ? 1 - fu : fu) * (b == 0 ? 1 - fv : fv);
                }
            }
            return sum;
        }

        /// <summary>
        /// <see cref="SampleOffset"/> when its 2×2 samples lie in one tile (nearly always): one cell and tile lookup instead of
        /// four of each, the same sum in the same order. False when they straddle a tile, cell or the globe's edge.
        /// </summary>
        bool OffsetWindow(int layer, int folder, int I, int J, double fu, double fv, out double sum)
        {
            sum = 0;
            if (I < 0 || I + 1 >= 180 * spd) return false;
            J = WrapJ(J);
            int cr = I / spd, cc = J / spd;
            if ((I + 1) / spd != cr || (J + 1) / spd != cc) return false;
            var cell = GetCell(folder, cr, cc);
            var li = cell.Layer(layer);
            if (cell.Handle == null || li == null || li.Scale == 0) return true;
            int ts = cell.TileSize;
            int i = I - cr * spd, j = J - cc * spd;
            int tr = i / ts, tc = j / ts;
            if ((i + 1) / ts != tr || (j + 1) / ts != tc) return false;
            var samples = GetTile(cell, li, folder, cr, cc, tr * cell.TilesPerSide + tc).Samples;
            if (samples == null) return true;
            int row = (i - tr * ts) * ts + (j - tc * ts);
            for (int a = 0; a < 2; a++)
            {
                for (int b = 0; b < 2; b++)
                {
                    short r = samples[row + a * ts + b];
                    if (r == NoData || r == li.NoData) continue;
                    sum += (r * li.Scale + li.Offset) * (a == 0 ? 1 - fu : fu) * (b == 0 ? 1 - fv : fv);
                }
            }
            return true;
        }

        /// <summary>The coverage summary (coverage.json; with several folders the joined one, <see cref="DataRegions.ReadCoverage"/>), or null.</summary>
        public JObject ReadCoverage() => regions.ReadCoverage();

        public void Dispose()
        {
            lock (openGate)
            {
                disposed = true;
                foreach (var c in cells.Values) c.Handle?.Dispose();
                cells.Clear();
            }
            tiles.Clear();
        }
    }
}
