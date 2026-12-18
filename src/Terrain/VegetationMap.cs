using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Threading;
using Microsoft.Win32.SafeHandles;
using Newtonsoft.Json.Linq;

namespace RealWorld.Terrain
{
    /// <summary>
    /// The vegetation class of a place, about 100 years after people (docs/VEGETATION.md "Classes"): one uint8 class per
    /// 1/3600° (about 30 m) sample, from the baker's <c>.rwv</c> files (docs/FORMAT.md "Vegetation"). Class 0 means no data
    /// (outside LANDFIRE's coverage, or a place the baker left out). Files are opened on first use and their zlib tiles
    /// decoded on demand into a small shared cache (each tile is 360 × 360 bytes), so a world costs a few megabytes however
    /// large it is. Safe to call from the world generation threads. A damaged tile reads as no data. Dispose closes the files.
    /// <para>The coastal surface (<c>.rws</c>, docs/FORMAT.md "Surface") has the same layout on the cells' own 1/10800°
    /// grid and is read by the same class (<see cref="LoadSurface"/>).</para>
    /// </summary>
    public sealed class VegetationMap : IDisposable
    {
        public const int SamplesPerDegree = 3600;
        const int MaxTiles = 128;

        readonly int spd;
        readonly string ext, kind;
        /// <summary>The data folders (one per region, docs/FORMAT.md "Regions") and which owns a place; null for a map over one folder.</summary>
        readonly string[] dirs;
        readonly Data.DataRegions regions;
        readonly TerrainModel model;
        readonly Action<string> log;
        readonly ConcurrentDictionary<int, Cell> cells = new ConcurrentDictionary<int, Cell>();
        /// <summary>Cells that could not be read for a fault that may pass (<see cref="Data.DataIo"/>), and when to try them again.</summary>
        readonly ConcurrentDictionary<int, long> tryAgainAt = new ConcurrentDictionary<int, long>();
        readonly ConcurrentDictionary<long, Tile> tiles = new ConcurrentDictionary<long, Tile>();
        readonly object evictGate = new object();
        long clock;
        readonly object[] openGates = NewGates();
        static object[] NewGates() { var g = new object[16]; for (int i = 0; i < g.Length; i++) g[i] = new object(); return g; }
        int failures;
        volatile bool disposed;

        /// <summary>Class id → short name (the id used in assets/realworld/config/vegetation-classes.json), from the files' headers.</summary>
        public readonly Dictionary<int, string> Names = new Dictionary<int, string>();

        sealed class Cell
        {
            public string Name;
            public SafeFileHandle Handle;
            public int TileSize, TilesPerSide;
            public long[] Offsets;
            public int[] Lengths;
        }

        sealed class Tile
        {
            public byte[] Samples; // null: all no data
            public long LastUse;
            public volatile bool Loaded;
            /// <summary>After a read that failed for a fault that may pass: when to try again (the tile stays not Loaded).</summary>
            public long TryAgainAt;
        }

        VegetationMap(string[] dirs, Data.DataRegions regions, TerrainModel model, Action<string> log, string ext, int spd, string kind)
        {
            this.dirs = dirs;
            this.regions = regions;
            this.model = model;
            this.log = log;
            this.ext = ext;
            this.spd = spd;
            this.kind = kind;
        }

        /// <summary>The map over the data folders' <c>.rwv</c> files, or null when it holds none.</summary>
        public static VegetationMap Load(Data.DataRegions regions, TerrainModel model, Action<string> log) =>
            Load(regions, model, log, ".rwv", SamplesPerDegree, "vegetation", "vegetation classes");

        /// <summary>The coastal surface (sand, bare rock) over a folder of <c>.rws</c> files, or null when it holds none.</summary>
        public static VegetationMap LoadSurface(Data.DataRegions regions, TerrainModel model, Action<string> log) =>
            Load(regions, model, log, ".rws", Data.CellStore.SamplesPerDegree, "surface", "coastal surface");

        /// <summary>The real rock (a VS rock code per class) over a folder of <c>.rwg</c> files (docs/FORMAT.md "Geology"), or null when it holds none.</summary>
        public static VegetationMap LoadGeology(Data.DataRegions regions, TerrainModel model, Action<string> log) =>
            Load(regions, model, log, ".rwg", SamplesPerDegree, "geology", "rock classes");

        /// <summary>The fire mosaic (<c>.rwf</c> files, docs/FORMAT.md "Fire"), or null when the folder holds none.</summary>
        public static VegetationMap LoadFire(Data.DataRegions regions, TerrainModel model, Action<string> log) =>
            Load(regions, model, log, ".rwf", SamplesPerDegree, "fire", "fire mosaic");

        /// <summary>The basins below sea level that the sea does not reach (<c>.rwn</c> files, docs/FORMAT.md "Basins"), or null when
        /// no folder holds any. Read per folder through the same ownership as every other per-place layer: a place is a basin
        /// only if the region that owns it says so.</summary>
        public static VegetationMap LoadBasins(Data.DataRegions regions, TerrainModel model, Action<string> log) =>
            Load(regions, model, log, ".rwn", SamplesPerDegree, "basins", "basins below sea level");

        /// <summary>The soil (texture and fertility, <c>.rwo</c> files, docs/FORMAT.md "Soil") over a folder, or null when it holds none.</summary>
        public static VegetationMap LoadSoil(Data.DataRegions regions, TerrainModel model, Action<string> log) =>
            Load(regions, model, log, ".rwo", SamplesPerDegree, "soil", "soil");

        static VegetationMap Load(Data.DataRegions regions, TerrainModel model, Action<string> log, string ext, int spd, string kind, string what)
        {
            var dirs = new string[regions.Count];
            var files = new List<string>();
            for (int f = 0; f < dirs.Length; f++)
            {
                dirs[f] = regions.Folders[f].Dir;
                if (Directory.Exists(dirs[f])) files.AddRange(Directory.GetFiles(dirs[f], "*" + ext));
            }
            if (files.Count == 0) return null;
            var m = new VegetationMap(dirs, regions, model, log, ext, spd, kind);
            foreach (var f in files) m.ReadNames(f);
            // a layer of marks (basins: 1 or 0) has no class table: no "0 classes"
            log?.Invoke($"Real World: {what} for {files.Count} data cell(s)" + (m.Names.Count > 0 ? $", {m.Names.Count} classes" : ""));
            return m;
        }

        /// <summary>A folder's ownership files (<c>.rwa</c>, docs/FORMAT.md "Regions"): the same layout as <c>.rwv</c>, read by
        /// <see cref="ClassAtGeo"/>. Null when the folder holds none.</summary>
        public static VegetationMap LoadOwnership(string dir, Action<string> log)
        {
            if (!Directory.Exists(dir) || Directory.GetFiles(dir, "*.rwa").Length == 0) return null;
            return new VegetationMap(new[] { dir }, null, null, log, ".rwa", SamplesPerDegree, "ownership");
        }

        int FolderAt(double lat, double lon) => regions == null ? 0 : regions.Owner(lat, lon);

        void ReadNames(string path)
        {
            try
            {
                using var h = Data.DataIo.Read(Path.GetFileName(path), log, () => File.OpenHandle(path, FileMode.Open, FileAccess.Read, FileShare.Read));
                var head = new byte[8];
                ReadExactly(h, head, 0);
                // the same checks as Open: a damaged file must not ask for a huge header
                if (Encoding.ASCII.GetString(head, 0, 4) != "RWV1") throw new InvalidDataException("not an RWV1 file");
                int len = BitConverter.ToInt32(head, 4);
                if (len <= 0 || len > Data.CellStore.MaxHeaderBytes || 8L + len > RandomAccess.GetLength(h)) throw new InvalidDataException("bad header length");
                var json = new byte[len];
                ReadExactly(h, json, 8);
                var classes = JObject.Parse(Encoding.UTF8.GetString(json))["classes"] as JObject;
                if (classes != null)
                    foreach (var p in classes) Names[int.Parse(p.Key)] = (string)p.Value;
            }
            catch (Exception e)
            {
                log?.Invoke($"Real World: could not read {kind} names from {path}: {e.Message}");
            }
        }

        /// <summary>The class name for an id ("none" for 0, "class N" for one the files do not name).</summary>
        public string NameOf(int id) => id == 0 ? "none" : Names.TryGetValue(id, out var n) ? n : "class " + id;

        /// <summary>The class at a block column's centre (x east, z south; 0 for none), after <see cref="Overlays"/>.</summary>
        public byte ClassAt(double x, double z)
        {
            model.ToGeo(x, z, out double lat, out double lon);
            byte c = ClassAtGeo(lat, lon);
            // a lake that is dry most of the year (TerrainModel.Ephemeral) is playa, not open water
            if (DryLakeFrom != 0 && c == DryLakeFrom && model.Ephemeral != null && model.Ephemeral.At(lat, lon, out bool shallow) && !shallow)
                return DryLakeTo;
            var ovs = Overlays;
            if (ovs == null || c == 0) return c;
            foreach (var o in ovs)
                if (o.Applies(this, c, x, z, lat, lon)) return o.To;
            return c;
        }

        /// <summary>
        /// A re-classing the mod applies when it reads the map (vegetation-classes.json "runtimeOverlays", docs/VEGETATION.md
        /// "Overlays"): inside one of its places (circles), below its highest elevation, a sample of a <see cref="From"/> class
        /// becomes <see cref="To"/>, and one of a <see cref="FromNearWater"/> class does too when it lies within
        /// <see cref="WaterReach"/> blocks of a mapped stream's bank. For small stands the baked class map misses (the fan palm
        /// oases: a canyon's grove along its creek or seep is a few tens of metres wide). Same answer on every thread and run.
        /// </summary>
        public sealed class Overlay
        {
            public string Name;
            public byte To;
            public readonly bool[] From = new bool[256], FromNearWater = new bool[256];
            public double WaterReach = 8, MaxElevation = double.MaxValue;
            public (double Lat, double Lon, double Km)[] Places = Array.Empty<(double, double, double)>();

            internal bool Applies(VegetationMap m, byte c, double x, double z, double lat, double lon)
            {
                bool any = From[c], wet = FromNearWater[c];
                if (!any && !wet) return false;
                bool inside = false;
                foreach (var p in Places)
                {
                    double dn = (lat - p.Lat) * 110.57, de = (lon - p.Lon) * 111.32 * Math.Cos(p.Lat * Math.PI / 180);
                    if (dn * dn + de * de <= p.Km * p.Km) { inside = true; break; }
                }
                if (!inside) return false;
                if (MaxElevation < double.MaxValue && m.model.ElevationAt(x, z, out _) > MaxElevation) return false;
                return any || m.NearWater(x, z, WaterReach);
            }
        }

        /// <summary>The class ids of open water and of playa when this is the vegetation map and the world has ephemeral lakes
        /// (set by VegetationPlacement.Enable; 0 for none): water inside a dry lake's outline reads as playa.</summary>
        public byte DryLakeFrom, DryLakeTo;

        /// <summary>The overlays applied by <see cref="ClassAt"/> (set once, before world generation); null for none.</summary>
        public Overlay[] Overlays;

        /// <summary>A chunk's mapped stream segments (with a margin), kept for the calling thread.</summary>
        sealed class ChunkWater
        {
            public int Cx = int.MinValue, Cz = int.MinValue;
            public readonly WaterSet Set = new WaterSet();
        }
        readonly ThreadLocal<ChunkWater> chunkWater = new ThreadLocal<ChunkWater>(() => new ChunkWater());
        /// <summary>The farthest <see cref="Overlay.WaterReach"/> plus a channel's half width the chunk's segments cover.</summary>
        const int WaterMargin = 48;

        /// <summary>Whether (x, z) lies within <paramref name="reach"/> blocks of a mapped stream's bank (its line's half width
        /// out from the centre line); paths through lakes count too.</summary>
        bool NearWater(double x, double z, double reach)
        {
            var lines = model.Lines;
            if (lines == null) return false;
            var w = chunkWater.Value;
            int cx = (int)Math.Floor(x) >> 5, cz = (int)Math.Floor(z) >> 5;
            if (w.Cx != cx || w.Cz != cz)
            {
                lines.Candidates(cx * 32 - WaterMargin, cz * 32 - WaterMargin, cx * 32 + 32 + WaterMargin, cz * 32 + 32 + WaterMargin, w.Set);
                w.Cx = cx; w.Cz = cz;
            }
            var s = w.Set;
            for (int i = 0; i < s.Count; i++)
            {
                double ax = s.Ax[i], az = s.Az[i], bx = s.Bx[i] - ax, bz = s.Bz[i] - az;
                double len2 = bx * bx + bz * bz;
                double t = len2 <= 0 ? 0 : Math.Clamp(((x - ax) * bx + (z - az) * bz) / len2, 0, 1);
                double dx = x - (ax + t * bx), dz = z - (az + t * bz);
                double r = reach + s.HalfW[i];
                if (dx * dx + dz * dz <= r * r) return true;
            }
            return false;
        }

        /// <summary>One chunk's classes at block centres, filled as asked (see <see cref="ClassAtBlock"/>).</summary>
        sealed class ChunkClasses
        {
            public int Cx = int.MinValue, Cz = int.MinValue;
            public readonly byte[] Class = new byte[1024];
            public readonly ulong[] Known = new ulong[16];
        }
        readonly ThreadLocal<ChunkClasses> chunkCache = new ThreadLocal<ChunkClasses>(() => new ChunkClasses());

        /// <summary>
        /// The class at the centre of block column (x, z): exactly <c>ClassAt(x + 0.5, z + 0.5)</c>, kept per chunk for the
        /// calling thread (world generation asks about 100 columns of one chunk, each otherwise a full inverse projection).
        /// </summary>
        public byte ClassAtBlock(int x, int z)
        {
            var c = chunkCache.Value;
            int cx = x >> 5, cz = z >> 5;
            if (c.Cx != cx || c.Cz != cz)
            {
                c.Cx = cx; c.Cz = cz;
                Array.Clear(c.Known);
            }
            int k = (z & 31) * 32 + (x & 31);
            ulong bit = 1UL << (k & 63);
            if ((c.Known[k >> 6] & bit) == 0)
            {
                c.Class[k] = ClassAt(x + 0.5, z + 0.5);
                c.Known[k >> 6] |= bit;
            }
            return c.Class[k];
        }

        /// <summary>
        /// Whether anything but 0 can lie between two block positions (x east, z south): false when the tiles under the
        /// box's four corners are all empty or missing. Only for boxes much smaller than a tile (a chunk: a tile is
        /// kilometres across), whose corners then touch every tile they do.
        /// </summary>
        public bool AnyIn(double x0, double z0, double x1, double z1)
        {
            return TileHasData(x0, z0) || TileHasData(x1, z0) || TileHasData(x0, z1) || TileHasData(x1, z1);
        }

        bool TileHasData(double x, double z)
        {
            model.ToGeo(x, z, out double lat, out double lon);
            int I = (int)Math.Floor((90 - lat) * spd), J = (int)Math.Floor((lon + 180) * spd);
            if (I < 0 || I >= 180 * spd) return false;
            J = ((J % (360 * spd)) + 360 * spd) % (360 * spd);
            int cr = I / spd, cc = J / spd;
            var cell = GetCell(FolderAt(lat, lon), cr, cc);
            if (cell == null) return false;
            int i = I - cr * spd, j = J - cc * spd;
            return cell.Lengths[(i / cell.TileSize) * cell.TilesPerSide + j / cell.TileSize] > 0;
        }

        /// <summary>The class at a latitude and longitude (0 for none).</summary>
        public byte ClassAtGeo(double lat, double lon)
        {
            int I = (int)Math.Floor((90 - lat) * spd), J = (int)Math.Floor((lon + 180) * spd);
            if (I < 0 || I >= 180 * spd) return 0;
            J = ((J % (360 * spd)) + 360 * spd) % (360 * spd);
            int cr = I / spd, cc = J / spd;
            int f = FolderAt(lat, lon);
            var cell = GetCell(f, cr, cc);
            if (cell == null) return 0;
            int i = I - cr * spd, j = J - cc * spd;
            int tr = i / cell.TileSize, tc = j / cell.TileSize;
            var tile = GetTile(cell, f, cr, cc, tr * cell.TilesPerSide + tc);
            return tile.Samples == null ? (byte)0 : tile.Samples[(i - tr * cell.TileSize) * cell.TileSize + (j - tc * cell.TileSize)];
        }

        Cell GetCell(int folder, int cellRow, int cellCol)
        {
            int key = (folder << 16) | (cellRow * 360 + cellCol);
            if (cells.TryGetValue(key, out var c)) return c;
            if (disposed || TooSoon(key)) return null;
            Cell won;
            // one thread opens a cell (its file, its header, its log line); the others asking meanwhile wait for it
            lock (openGates[key & (openGates.Length - 1)])
            {
                if (cells.TryGetValue(key, out c)) return c;
                if (TooSoon(key)) return null;
                try { c = Open(folder, 89 - cellRow, cellCol - 180); }
                catch (Exception e) when (Data.DataIo.Passing(e))
                {
                    tryAgainAt[key] = Environment.TickCount64 + Data.DataIo.AgainMs;
                    log?.Invoke($"Real World: ERROR: {kind} cell {Data.CellStore.CellName(89 - cellRow, cellCol - 180)} could not be read ({e.Message}); chunks generated there before it can be read again lack it: check the disk that holds {dirs[folder]}.");
                    return null;
                }
                tryAgainAt.TryRemove(key, out _);
                won = cells.GetOrAdd(key, c);
                if (!ReferenceEquals(won, c)) c?.Handle?.Dispose();
            }
            // disposed meanwhile (the world unloading while the chunk thread samples): Dispose may have cleared the cells
            // before this one went in, and nothing else would close its file
            if (disposed)
            {
                if (cells.TryRemove(key, out var late)) late?.Handle?.Dispose();
                return null;
            }
            return won;
        }

        bool TooSoon(int key) => !tryAgainAt.IsEmpty && tryAgainAt.TryGetValue(key, out long at) && Environment.TickCount64 < at;

        Cell Open(int folder, int lat0, int lon0)
        {
            string name = Data.CellStore.CellName(lat0, lon0);
            string path = Path.Combine(dirs[folder], name + ext);
            if (!File.Exists(path)) return null;
            return Data.DataIo.Read($"{kind} cell {name}", log, () => OpenFile(name, path));
        }

        /// <summary>Opens a cell file and reads its index. A damaged file is no cell; a fault that may pass is thrown.</summary>
        Cell OpenFile(string name, string path)
        {
            SafeFileHandle handle = null;
            try
            {
                handle = File.OpenHandle(path, FileMode.Open, FileAccess.Read, FileShare.Read, FileOptions.RandomAccess);
                long fileLength = RandomAccess.GetLength(handle);
                var head = new byte[8];
                ReadExactly(handle, head, 0);
                if (Encoding.ASCII.GetString(head, 0, 4) != "RWV1") throw new InvalidDataException("not an RWV1 file");
                int jsonLen = BitConverter.ToInt32(head, 4);
                if (jsonLen <= 0 || jsonLen > Data.CellStore.MaxHeaderBytes || 8L + jsonLen > fileLength) throw new InvalidDataException("bad header length");
                var jsonBytes = new byte[jsonLen];
                ReadExactly(handle, jsonBytes, 8);
                var header = JObject.Parse(Encoding.UTF8.GetString(jsonBytes));
                int format = (int?)header["format"] ?? 1;
                if (format != 1) throw new InvalidDataException($"format {format}, but this version of Real World reads format 1");
                var cell = new Cell { Name = name, TileSize = (int?)header["tileSize"] ?? 0, TilesPerSide = (int?)header["tilesPerSide"] ?? 0 };
                if ((int?)header["samplesPerDegree"] != spd || cell.TileSize <= 0 || cell.TileSize * cell.TilesPerSide != spd)
                    throw new InvalidDataException("unexpected grid");
                int n = cell.TilesPerSide * cell.TilesPerSide;
                var buf = new byte[n * 12];
                ReadExactly(handle, buf, 8 + jsonLen);
                cell.Offsets = new long[n];
                cell.Lengths = new int[n];
                for (int i = 0; i < n; i++)
                {
                    long off = BitConverter.ToInt64(buf, i * 12);
                    int len = BitConverter.ToInt32(buf, i * 12 + 8);
                    // an entry past the end of the file (an interrupted bake): that tile reads as no data
                    if (len < 0 || len > 0 && (off < 0 || off + len > fileLength)) len = 0;
                    cell.Offsets[i] = off;
                    cell.Lengths[i] = len;
                }
                cell.Handle = handle;
                return cell;
            }
            catch (Exception e)
            {
                handle?.Dispose();
                if (Data.DataIo.Passing(e)) throw;
                log?.Invoke($"Real World: could not read {kind} cell {path}: {e.Message}; it reads as no data");
                return null;
            }
        }

        static void ReadExactly(SafeFileHandle h, byte[] buf, long offset)
        {
            int done = 0;
            while (done < buf.Length)
            {
                int n = RandomAccess.Read(h, buf.AsSpan(done), offset + done);
                if (n <= 0) throw new EndOfStreamException();
                done += n;
            }
        }

        Tile GetTile(Cell cell, int folder, int cr, int cc, int tileIndex)
        {
            // folder < 2^5, cell key < 2^16, tile index < 2^24 (any grid that tiles 3600 or 10800)
            long key = ((long)((folder << 16) | (cr * 360 + cc)) << 32) | (uint)tileIndex;
            // as CellStore: the clock moves only when a tile is added (a coarse last-use stamp, which only orders tiles for
            // eviction), so a lookup costs no interlocked step shared by every worldgen thread
            long now = Volatile.Read(ref clock);
            if (!tiles.TryGetValue(key, out var t))
            {
                now = Interlocked.Increment(ref clock);
                var fresh = new Tile { LastUse = now };
                t = tiles.GetOrAdd(key, fresh);
                if (ReferenceEquals(t, fresh) && tiles.Count > MaxTiles) Evict();
            }
            else if (t.LastUse != now) t.LastUse = now;
            // one thread decodes a tile; another needing it meanwhile waits for it instead of decoding it again
            if (!t.Loaded)
            {
                lock (t)
                {
                    if (!t.Loaded && Environment.TickCount64 >= t.TryAgainAt)
                    {
                        if (Decode(t, cell, tileIndex)) t.Loaded = true;
                        else t.TryAgainAt = Environment.TickCount64 + Data.DataIo.AgainMs;
                    }
                }
            }
            return t;
        }

        /// <summary>Reads and unpacks a tile. False when it could not be read for a fault that may pass: it is tried again later.</summary>
        bool Decode(Tile t, Cell cell, int tileIndex)
        {
            int len = cell.Lengths[tileIndex];
            if (len <= 0) return true;
            try
            {
                var comp = new byte[len];
                Data.DataIo.Read($"{kind} cell {cell.Name}", log, () => { ReadExactly(cell.Handle, comp, cell.Offsets[tileIndex]); return true; });
                var raw = new byte[cell.TileSize * cell.TileSize];
                using (var z = new ZLibStream(new MemoryStream(comp), CompressionMode.Decompress))
                {
                    int done = 0;
                    while (done < raw.Length)
                    {
                        int n = z.Read(raw, done, raw.Length - done);
                        if (n <= 0) throw new InvalidDataException("the tile is shorter than its size");
                        done += n;
                    }
                }
                t.Samples = raw;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is InvalidDataException || e is ObjectDisposedException)
            {
                bool passing = Data.DataIo.Passing(e);
                if (Interlocked.Increment(ref failures) <= 20)
                    log?.Invoke($"Real World: could not read {kind} tile {tileIndex} of {cell.Name}: {e.Message}; " + (passing ? "it is tried again later" : "it reads as no data"));
                return !passing;
            }
            return true;
        }

        void Evict()
        {
            if (!Monitor.TryEnter(evictGate)) return;
            try
            {
                if (tiles.Count <= MaxTiles) return;
                // sort a snapshot: other threads keep updating the last-use times, which can make List.Sort throw
                var list = new List<(long key, long use)>(tiles.Count + 16);
                foreach (var kv in tiles) list.Add((kv.Key, kv.Value.LastUse));
                list.Sort((a, b) => a.use.CompareTo(b.use));
                int remove = list.Count - MaxTiles * 3 / 4;
                for (int i = 0; i < remove; i++) tiles.TryRemove(list[i].key, out _);
            }
            finally { Monitor.Exit(evictGate); }
        }

        /// <summary>Closes the files (on world unload); later lookups read as no data.</summary>
        public void Dispose()
        {
            disposed = true;
            foreach (var c in cells.Values) c?.Handle?.Dispose();
            cells.Clear();
            tiles.Clear();
        }
    }
}
