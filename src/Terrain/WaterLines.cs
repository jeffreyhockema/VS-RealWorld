using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace RealWorld.Terrain
{
    /// <summary>One cell's stream segments as chains (see <see cref="ChainStore"/>): per vertex the water surface, per run the
    /// channel's half width, depth and attributes (bit 0 artificial path, bit 1 flowing, bit 2 a dry wash).</summary>
    sealed class WaterStore : ChainStore
    {
        public float[] Vs;
        public float[] RunHalfW, RunDepth;
        public byte[] RunAttr;
        /// <summary>The keys (<see cref="WaterLines.PointKey"/>) of where this file's lines start, sorted.</summary>
        public long[] Starts = Array.Empty<long>();
        /// <summary>The segments (vertex numbers) whose line ends in this cell and may be carried on to the sea.</summary>
        public int[] MouthG = Array.Empty<int>();
        /// <summary>The mouths of this cell's lines (worked out when first asked for, from this cell and its neighbours).</summary>
        public WaterStore Mouth;
        public readonly object MouthLock = new object();
        /// <summary>The last segments of the lines that really end in this cell (not at the world's edge or where another folder's data goes
        /// on), in the order of <see cref="EndTile"/>: the tile (<see cref="WaterLines.JoinTile"/>) each ends in.</summary>
        public int[] EndG = Array.Empty<int>();
        public long[] EndTile = Array.Empty<long>();
        public override long Bytes => ChainBytes + 4L * Vs.Length + 9L * RunFirst.Length + 8L * Starts.Length + 4L * MouthG.Length + 12L * EndG.Length;

        public static WaterStore Empty() => new WaterStore
        {
            Vx = new float[0], Vz = new float[0], Sflag = new byte[0], RunFirst = new int[0], RunKey = new ulong[0], Vs = new float[0],
            RunHalfW = new float[0], RunDepth = new float[0], RunAttr = new byte[0],
            Buckets = new BucketIndex(0, (int i, out int a, out int b, out int c, out int d) => { a = b = c = d = 0; }),
        };
    }

    /// <summary>Which channels a lookup is about (<see cref="WaterSet.Nearest"/>).</summary>
    public enum Channels { All, Wet, Dry }

    /// <summary>
    /// The stream segments a query found, copied out of the cells' stores (so dropping a cell later does no harm), in the order the
    /// old whole-world index gave them. Indices into a set are what <see cref="WaterLines.Nearest"/> and the other lookups return.
    /// </summary>
    public sealed class WaterSet
    {
        public float[] Ax = new float[64], Az = new float[64], Bx = new float[64], Bz = new float[64];
        public float[] Sa = new float[64], Sb = new float[64], HalfW = new float[64], Depth = new float[64];
        public byte[] Attr = new byte[64];
        public ulong[] Key = new ulong[64];
        public int Count { get; private set; }

        public void Clear() => Count = 0;

        internal void Add(WaterStore s, int g, int r, ulong key)
        {
            if (Count == Ax.Length)
            {
                int n = Count * 2;
                Array.Resize(ref Ax, n); Array.Resize(ref Az, n); Array.Resize(ref Bx, n); Array.Resize(ref Bz, n);
                Array.Resize(ref Sa, n); Array.Resize(ref Sb, n); Array.Resize(ref HalfW, n); Array.Resize(ref Depth, n);
                Array.Resize(ref Attr, n); Array.Resize(ref Key, n);
            }
            int i = Count++;
            Ax[i] = s.Vx[g]; Az[i] = s.Vz[g]; Bx[i] = s.Vx[g + 1]; Bz[i] = s.Vz[g + 1];
            Sa[i] = s.Vs[g]; Sb[i] = s.Vs[g + 1];
            HalfW[i] = s.RunHalfW[r]; Depth[i] = s.RunDepth[r]; Attr[i] = s.RunAttr[r]; Key[i] = key;
        }

        public void CopyFrom(WaterSet o, int i)
        {
            if (Count == Ax.Length)
            {
                int n = Count * 2;
                Array.Resize(ref Ax, n); Array.Resize(ref Az, n); Array.Resize(ref Bx, n); Array.Resize(ref Bz, n);
                Array.Resize(ref Sa, n); Array.Resize(ref Sb, n); Array.Resize(ref HalfW, n); Array.Resize(ref Depth, n);
                Array.Resize(ref Attr, n); Array.Resize(ref Key, n);
            }
            int j = Count++;
            Ax[j] = o.Ax[i]; Az[j] = o.Az[i]; Bx[j] = o.Bx[i]; Bz[j] = o.Bz[i]; Sa[j] = o.Sa[i]; Sb[j] = o.Sb[i];
            HalfW[j] = o.HalfW[i]; Depth[j] = o.Depth[i]; Attr[j] = o.Attr[i]; Key[j] = o.Key[i];
        }

        /// <summary>Whether a segment's water runs (false: a path through a lake).</summary>
        public bool Flowing(int seg) => (Attr[seg] & 2) != 0;

        /// <summary>Whether a segment is a dry wash: a channel with no water (<see cref="WorldParams.StreamRules"/>).</summary>
        public bool Dry(int seg) => (Attr[seg] & WaterLines.AttrDry) != 0;

        /// <summary>A segment's downstream direction (unit vector; x east, z south). Lines run downstream, as NHD draws them.</summary>
        public void Direction(int seg, out double dx, out double dz)
        {
            dx = Bx[seg] - Ax[seg]; dz = Bz[seg] - Az[seg];
            double l = Math.Sqrt(dx * dx + dz * dz);
            if (l > 0) { dx /= l; dz /= l; }
        }

        /// <summary>How fast a segment's surface falls (m per block, never negative).</summary>
        public double Slope(int seg)
        {
            double dx = Bx[seg] - Ax[seg], dz = Bz[seg] - Az[seg];
            double l = Math.Sqrt(dx * dx + dz * dz);
            return l > 0 ? Math.Max(0, (Sa[seg] - Sb[seg]) / l) : 0;
        }

        /// <summary>
        /// The nearest channel to a point among the segments: how far inside its half width the point is (negative:
        /// outside, by that many blocks), its water surface (m) there and its depth (m) at that point of the cross-section.
        /// False when none comes within <paramref name="bank"/> blocks of its channel's edge. <paramref name="kind"/>: all channels, those with water, or
        /// the dry washes.
        /// </summary>
        public bool Nearest(double x, double z, double bank, bool skipArtificial,
            out double inside, out double surface, out double bedDepth, out double halfWidth, out int segment, Channels kind = Channels.All)
        {
            inside = double.NegativeInfinity; surface = 0; bedDepth = 0; halfWidth = 0; segment = -1;
            int best = -1; double bestT = 0, bestD = 0;
            for (int i = 0; i < Count; i++)
            {
                if (skipArtificial && (Attr[i] & 1) != 0) continue;
                if (kind != Channels.All && Dry(i) != (kind == Channels.Dry)) continue;
                double dx = Bx[i] - Ax[i], dz = Bz[i] - Az[i];
                double len2 = dx * dx + dz * dz;
                double t = len2 > 0 ? Math.Clamp(((x - Ax[i]) * dx + (z - Az[i]) * dz) / len2, 0, 1) : 0;
                double ex = Ax[i] + t * dx - x, ez = Az[i] + t * dz - z;
                double d = Math.Sqrt(ex * ex + ez * ez);
                double ins = HalfW[i] - d;
                if (ins > inside) { inside = ins; best = i; bestT = t; bestD = d; }
            }
            if (best < 0 || inside < -bank) return false;
            segment = best;
            surface = Sa[best] + (Sb[best] - Sa[best]) * bestT;
            halfWidth = HalfW[best];
            double rel = Math.Clamp(bestD / HalfW[best], 0, 1);
            bedDepth = Depth[best] * Math.Sqrt(1 - rel * rel);
            return true;
        }

        /// <summary>The nearest of another set's segments to a point, and how far it is; −1 when there are none. The index is into that set.</summary>
        public int NearestOf(double x, double z, out double distance)
        {
            int best = -1;
            double bestD2 = double.MaxValue;
            for (int i = 0; i < Count; i++)
            {
                double dx = Bx[i] - Ax[i], dz = Bz[i] - Az[i];
                double len2 = dx * dx + dz * dz;
                double t = len2 > 0 ? Math.Clamp(((x - Ax[i]) * dx + (z - Az[i]) * dz) / len2, 0, 1) : 0;
                double ex = Ax[i] + t * dx - x, ez = Az[i] + t * dz - z;
                double d2 = ex * ex + ez * ez;
                if (d2 < bestD2) { bestD2 = d2; best = i; }
            }
            distance = best < 0 ? double.MaxValue : Math.Sqrt(bestD2);
            return best;
        }
    }

    /// <summary>
    /// The streams and rivers drawn as lines (the per-cell .rwl files, docs/FORMAT.md), in world block coordinates. Read one 1°
    /// cell at a time, when a query touches it, and held in memory only while recently used (<see cref="FeatureCache"/>). Each
    /// segment carries its water surface at both ends (never rising downstream), its channel's half width and its depth.
    /// A query returns a <see cref="WaterSet"/>: the segments near a block rectangle, which is the same set, in the same order,
    /// whichever cells happened to be loaded before.
    /// </summary>
    public sealed partial class WaterLines
    {
        const int Bucket = 64;
        /// <summary>How far (m) a stream's water may sit below the ground at its line: narrow streams and wider ones.</summary>
        public const double NarrowCutM = 0, WideCutM = 0.5;
        /// <summary>A line through a lake or wide river (flag bit 1) whose surface falls less than this (m per m) from end
        /// to end is taken as running through a lake: its water stands still.</summary>
        public const double MinRiverSlope = 0.0002;
        /// <summary>A stream that only runs at times is a dry wash where less rain than this (mm a year) falls (<see cref="WorldParams.StreamRules"/> 1).
        /// The high desert has 200 to 350, the Mojave 100 to 200, the Willamette Valley 1,100.</summary>
        public const double DryRainMm = 400;
        /// <summary>The attribute bit of a dry wash.</summary>
        internal const byte AttrDry = 4;
        /// <summary>A stream that ends this close (blocks) to the sea, on dry ground, is carried on to it.</summary>
        public const double MouthReach = 300;
        /// <summary>The first, coarse look for a sea round a line's end: a point every so many blocks, and how far (m) above the sea the ground
        /// at one may be for the fine search to look round it. Over every coastal cell of the released data the mouths come out the same.</summary>
        const int MouthScan = 16, MouthScanCells = (int)MouthReach / MouthScan + 2;
        const double MouthScanLowM = 3;
        /// <summary>...when its water there is no higher than this (m, the data's datum): a stream ending high up is a sink.</summary>
        public const double MouthMaxSurfaceM = 15;
        /// <summary>...and the ground on the way rises no more than this (m) over the stream's end (a beach's berm, not a headland).</summary>
        public const double MouthMaxRiseM = 4;
        /// <summary>A mouth's channel, when it is this long or longer (<see cref="MouthBesideMinReachM"/>), that runs within this many blocks of another stream's channel edge (beyond the first <see cref="MouthBesideStartM"/> blocks) is no mouth: the end is a gap in the map beside a stream that goes on, and the channel would be a phantom parallel to it.</summary>
        public const double MouthBesideM = 8, MouthBesideStartM = 24, MouthBesideMinReachM = 100;
        /// <summary>How far past a query's rectangle (blocks) cells are looked into: a segment whose cell file does not hold the rectangle's cell
        /// but that comes within reach of it. Segments, their channels and the buckets reach at most about 100.</summary>
        const double Pad = 192;
        /// <summary>...and for the mouths: a mouth runs at most <see cref="MouthReach"/> + 4 from its line's end.</summary>
        const double MouthPad = MouthReach + 4 + 64 + 40 + 64;

        readonly CellFiles files;
        readonly Data.DataRegions regions;
        readonly TerrainModel model;
        readonly FeatureCache cache;
        readonly Action<string> log;
        /// <summary>Which file or files the lines came from (for the log and /rw data).</summary>
        public string Source { get; private set; }

        WaterLines(CellFiles files, Data.DataRegions regions, TerrainModel model, FeatureCache cache, Action<string> log)
        {
            this.files = files; this.regions = regions; this.model = model; this.cache = cache; this.log = log;
            Source = files.Describe;
        }

        /// <summary>The stream lines of the data folders, read on demand: each folder's per-cell .rwl files, or else its water-lines.rwl, keeping
        /// the parts of each line its folder owns (docs/FORMAT.md "Regions"); null when none has any.</summary>
        public static WaterLines Open(Data.DataRegions regions, TerrainModel model, FeatureCache cache, Action<string> log)
        {
            try
            {
                var files = CellFiles.Discover(regions, "water-lines.rwl", ".rwl", "RWL1", log);
                if (files == null) return null;
                var w = new WaterLines(files, regions, model, cache, log);
                log?.Invoke($"Real World: stream and river lines from {w.Source}: read cell by cell as chunks need them");
                return w;
            }
            catch (Exception e)
            {
                log?.Invoke($"Real World: could not read the stream lines in {regions.Root}: {e.Message}; no streams");
                return null;
            }
        }

        public static long PointKey(double x, double z) => ((long)Math.Round(z * 4) << 32) ^ (long)(uint)(int)Math.Round(x * 4);

        WaterStore GetStore(long key) => cache.Get(0, key, () => LoadStore(key));

        // ------------------------------------------------------------------------------------------------ loading one cell

        WaterStore LoadStore(long key) => FeatureLoad.Load(key, ReadStore, WaterStore.Empty, log, "the stream lines", "no streams there");

        WaterStore ReadStore(long key)
        {
            bool whole = key == CellFiles.WholeKey;
            int lat0 = 0, lon0 = 0;
            if (!whole) (lat0, lon0) = CellFiles.Unkey(key);
            const double delta = 0.001;
            double la0 = lat0 - delta, la1 = lat0 + 1 + delta, lo0 = lon0 - delta, lo1 = lon0 + 1 + delta;
            double radius = model.P.RadiusKm * 1000;
            bool filter = !regions.Single;
            bool derived = model.P.DerivedStreams;
            var marks = files.LakeMarks(regions.Count, log);
            // flat vertices (every run's, in order) with their exact block coordinates, for the ground lookup
            var dvx = new List<double>(); var dvz = new List<double>(); var fvs = new List<float>(); var fflag = new List<byte>();
            var rFirst = new List<int>(); var rKey = new List<ulong>(); var rWidth = new List<float>(); var rDep = new List<float>();
            var rFl = new List<uint>(); var rMoving = new List<bool>(); var rFolder = new List<byte>(); var rDry = new List<bool>();
            var starts = new List<long>(); var mouthG = new List<int>(); var endG = new List<int>();
            var tx = new double[64]; var tz = new double[64]; var ts = new float[64]; var tla = new double[64]; var tlo = new double[64]; var own = new bool[64];
            var pieces = new List<(int First, int Last)>();
            foreach (var f in files.FilesOf(key))
            {
                try
                {
                    using var br = new BinaryReader(new BufferedStream(Data.DataIo.OpenRead(f.Path, log), 1 << 20));
                    DataFile.ReadHeader(br, "RWL1", out int format);
                    var bs = br.BaseStream;
                    long end = bs.Length;
                    uint seq = 0;
                    while (bs.Position < end)
                    {
                        uint id; long recEnd = -1;
                        if (format == DataFile.CellFormat)
                        {
                            if (bs.Position + 8 > end) break;
                            id = br.ReadUInt32(); uint len = br.ReadUInt32();
                            recEnd = bs.Position + len;
                            if (recEnd > end) throw new InvalidDataException($"record {id} runs past the end of the file");
                        }
                        else id = seq++;
                        uint n = br.ReadUInt32();
                        float width = br.ReadSingle(), dep = br.ReadSingle();
                        uint fl = br.ReadUInt32();
                        // 20 bytes a vertex: a damaged count must not ask for gigabytes
                        if (20L * n > (recEnd >= 0 ? recEnd : end) - bs.Position) throw new InvalidDataException($"record {id} claims {n} vertices, more than it holds");
                        if ((fl & 4) != 0 && !derived)
                        {
                            bs.Position = recEnd >= 0 ? recEnd : bs.Position + 20L * n;
                            continue;
                        }
                        if (n > tx.Length) { int m = (int)n; tx = new double[m]; tz = new double[m]; ts = new float[m]; tla = new double[m]; tlo = new double[m]; own = new bool[m]; }
                        for (int i = 0; i < n; i++)
                        {
                            double lat = br.ReadDouble(), lon = br.ReadDouble();
                            ts[i] = br.ReadSingle();
                            tla[i] = lat; tlo[i] = lon;
                            model.ToBlock(lat, lon, out tx[i], out tz[i]);
                            if (filter) own[i] = regions.Owns(f.Folder, lat, lon);
                        }
                        pieces.Clear();
                        if (filter) Data.DataRegions.Pieces(own, (int)n, pieces);
                        else pieces.Add((0, (int)n - 1));
                        double length = 0;
                        for (int i = 1; i < n; i++) length += Math.Sqrt((tx[i] - tx[i - 1]) * (tx[i] - tx[i - 1]) + (tz[i] - tz[i - 1]) * (tz[i] - tz[i - 1]));
                        bool moving = (fl & 2) == 0 || (fl & 8) == 0 && n > 0 && (length > 0 && (ts[0] - ts[n - 1]) / length >= MinRiverSlope);
                        // intermittent (1) or traced on the terrain (4), not a path through a lake or river (2): one answer for the whole line,
                        // from the rain at its middle, so that every cell that holds it agrees
                        bool dry = model.P.StreamRules >= 1 && (fl & 2) == 0 && (fl & 5) != 0 && n > 0 && model.RainMm != null
                            && model.RainMm(tla[n / 2], tlo[n / 2]) < DryRainMm;
                        int pieceBase = 0;
                        foreach (var (a, b) in pieces)
                        {
                            bool startIn = whole || tla[a] >= la0 && tla[a] <= la1 && tlo[a] >= lo0 && tlo[a] <= lo1;
                            if (startIn) starts.Add(PointKey(tx[a], tz[a]));
                            bool inRun = false;
                            int lastI = -1, lastG = -1;
                            for (int i = a + 1; i <= b; i++)
                            {
                                bool radial = model.DistanceFromCenter(tx[i], tz[i]) < radius;
                                if (radial) { lastI = i; lastG = -1; }
                                bool kept = radial;
                                if (kept && !whole)
                                {
                                    double sa0 = Math.Min(tla[i - 1], tla[i]), sa1 = Math.Max(tla[i - 1], tla[i]);
                                    double so0 = Math.Min(tlo[i - 1], tlo[i]), so1 = Math.Max(tlo[i - 1], tlo[i]);
                                    kept = sa1 >= la0 && sa0 <= la1 && so1 >= lo0 && so0 <= lo1;
                                }
                                if (!kept) { inRun = false; continue; }
                                if (!inRun)
                                {
                                    rFirst.Add(dvx.Count); rKey.Add(ChainStore.Key(f.Folder, id, pieceBase + (i - 1 - a)));
                                    rWidth.Add(width); rDep.Add(dep); rFl.Add(fl); rMoving.Add(moving); rFolder.Add((byte)f.Folder); rDry.Add(dry);
                                    dvx.Add(tx[i - 1]); dvz.Add(tz[i - 1]); fvs.Add(ts[i - 1]); fflag.Add(1);
                                    inRun = true;
                                }
                                else fflag[fflag.Count - 1] = 1;
                                lastG = dvx.Count - 1;
                                dvx.Add(tx[i]); dvz.Add(tz[i]); fvs.Add(ts[i]); fflag.Add(0);
                            }
                            // the line's last segment in this world, when its end is in this cell: it may be carried on to the sea
                            if (lastI >= 0 && lastG >= 0 && (whole || (int)Math.Floor(tla[lastI]) == lat0 && (int)Math.Floor(tlo[lastI]) == lon0))
                            {
                                mouthG.Add(lastG);
                                if (lastI == n - 1) endG.Add(lastG);
                            }
                            pieceBase += b - a + 1;
                        }
                        if (recEnd >= 0) bs.Position = recEnd;
                    }
                }
                catch (Exception e) when (e is InvalidDataException || e is EndOfStreamException)
                {
                    log?.Invoke($"Real World: WARNING: {Path.GetFileName(f.Path)} is damaged ({e.Message}); the rest of that cell file is left out. Download or bake that cell again.");
                }
            }
            int m2 = dvx.Count;
            // the ground under every vertex, looked up in spatial order (by 4 km square, on all cores)
            var ground = new double[m2];
            var inside = new bool[m2];
            if (m2 > 0)
            {
                var order = new int[m2];
                var keys = new long[m2];
                for (int i = 0; i < m2; i++)
                {
                    order[i] = i;
                    keys[i] = ((long)Math.Floor(dvz[i] / 4096) << 32) + (long)Math.Floor(dvx[i] / 4096) + (1L << 31);
                }
                Array.Sort(keys, order);
                int parts = Math.Max(1, Math.Min(Environment.ProcessorCount, m2 / 4096));
                System.Threading.Tasks.Parallel.For(0, parts, p =>
                {
                    int lo = (int)((long)m2 * p / parts), hi = (int)((long)m2 * (p + 1) / parts);
                    for (int k = lo; k < hi; k++)
                    {
                        int i = order[k];
                        ground[i] = model.ElevationAt(dvx[i], dvz[i], out inside[i]);
                    }
                });
            }
            int runs = rFirst.Count;
            var st = new WaterStore
            {
                Vx = new float[m2], Vz = new float[m2], Vs = new float[m2], Sflag = fflag.ToArray(), RunFirst = rFirst.ToArray(), RunKey = rKey.ToArray(),
                RunHalfW = new float[runs], RunDepth = new float[runs], RunAttr = new byte[runs],
            };
            var runOfG = new int[m2];
            for (int r = 0; r < runs; r++)
            {
                int g0 = st.RunFirst[r], g1 = r + 1 < runs ? st.RunFirst[r + 1] : m2;
                float width = rWidth[r];
                for (int g = g0; g < g1; g++)
                {
                    runOfG[g] = r;
                    st.Vx[g] = (float)dvx[g]; st.Vz[g] = (float)dvz[g];
                    float s = fvs[g];
                    // the baker's surface never rises downstream, so where a line sits off the valley floor, or passes a
                    // culvert or road fill, it can be far below the ground. Lifted to just under the ground at the line
                    // itself: the stream's level then depends only on where along the line a block is, the same across
                    // the channel, and a small stream runs level with its banks rather than in a trench.
                    if (inside[g]) s = (float)Math.Max(s, ground[g] - (width < 5 ? NarrowCutM : WideCutM));
                    st.Vs[g] = s;
                }
                uint fl = rFl[r];
                st.RunHalfW[r] = Math.Max(0.5f, width / 2);
                st.RunDepth[r] = Math.Max(1, rDep[r]);
                // a path through a lake (flag bit 3, or in older bakes a level one) stands still; one through a river area runs
                bool flowing = marks[rFolder[r]] ? (fl & 2) == 0 || (fl & 8) == 0 : rMoving[r];
                st.RunAttr[r] = (byte)(((fl & 2) != 0 ? 1 : 0) | (flowing ? 2 : 0) | (rDry[r] ? AttrDry : 0));
            }
            starts.Sort();
            st.Starts = starts.Distinct().ToArray();
            var cand = new List<int>();
            foreach (int g in mouthG)
            {
                int r = runOfG[g];
                if ((st.RunAttr[r] & 1) != 0 || st.Vs[g + 1] > MouthMaxSurfaceM) continue;
                cand.Add(g);
            }
            st.MouthG = cand.ToArray();
            st.EndG = endG.Where(g => (st.RunAttr[runOfG[g]] & 1) == 0).ToArray();
            st.EndTile = Array.ConvertAll(st.EndG, g => JoinTileOf(st.Vx[g + 1], st.Vz[g + 1]));
            Array.Sort(st.EndTile, st.EndG);
            st.Buckets = new BucketIndex(m2, (int g, out int x0, out int x1, out int z0, out int z1) =>
            {
                if (st.Sflag[g] == 0) { x0 = z0 = 0; x1 = -1; z1 = 0; return; }
                float m = st.RunHalfW[runOfG[g]] + 3;
                x0 = (int)Math.Floor((Math.Min(st.Vx[g], st.Vx[g + 1]) - m) / Bucket); x1 = (int)Math.Floor((Math.Max(st.Vx[g], st.Vx[g + 1]) + m) / Bucket);
                z0 = (int)Math.Floor((Math.Min(st.Vz[g], st.Vz[g + 1]) - m) / Bucket); z1 = (int)Math.Floor((Math.Max(st.Vz[g], st.Vz[g + 1]) + m) / Bucket);
            });
            return st;
        }

        // ------------------------------------------------------------------------------------------------ mouths

        WaterStore MouthOf(WaterStore c, long key)
        {
            var m = c.Mouth;
            if (m != null) return m;
            lock (c.MouthLock)
            {
                if (c.Mouth == null)
                {
                    c.Mouth = BuildMouths(c);
                    cache.Grew(0, key, c, c.Mouth.Bytes);   // the cell's entry holds its mouths too
                }
                return c.Mouth;
            }
        }

        [ThreadStatic] static HashSet<ulong> seenTL;
        [ThreadStatic] static List<Gather.Item> tmpTL;

        /// <summary>The base segments (not the mouths) (nor the joins) near a rectangle, as a set, from the cells that rectangle (plus the reach) touches.</summary>
        void GatherBase(int x0, int z0, int x1, int z1, WaterSet into)
        {
            into.Clear();
            var stores = new List<ChainStore>();
            foreach (long k in files.Touching(model, x0, z0, x1, z1, Pad)) stores.Add(GetStore(k));
            Gather.Run(stores, x0, z0, x1, z1, seenTL ??= new HashSet<ulong>(), tmpTL ??= new List<Gather.Item>(), (s, g, r, key) => into.Add((WaterStore)s, g, r, key));
        }

        /// <summary>
        /// NHD draws a stream to the shoreline as it was mapped, often the top of the beach: in the game the creek stopped
        /// short of the water and the sand ran on. A line that ends on dry ground, low down, not at another line's start or
        /// beside another line, and not in a lake or river area, gets one more segment, straight to the nearest sea within
        /// <see cref="MouthReach"/> blocks (where the ground on the way rises no more than <see cref="MouthMaxRiseM"/>) and a
        /// few blocks into it, its surface falling to the sea's. Worked out per cell, for the lines that end in it, from the
        /// segments within reach (those of the neighbouring cells too): the same as working them out over the whole world.
        /// </summary>
        WaterStore BuildMouths(WaterStore c)
        {
            int nc = c.MouthG.Length;
            var added = new (float Ax, float Az, float Bx, float Bz, float Sa, float Sb, float Hw, float D, ulong Key, byte Attr)?[nc];
            var nearTL = new System.Threading.ThreadLocal<WaterSet>(() => new WaterSet());
            var lowTL = new System.Threading.ThreadLocal<bool[]>(() => new bool[(2 * MouthScanCells + 2) * (2 * MouthScanCells + 2)]);
            System.Threading.Tasks.Parallel.For(0, nc, k =>
            {
                int g = c.MouthG[k];
                int run = c.RunOf(g);
                ulong segKey = c.KeyOf(g, run);
                double ax0 = c.Vx[g], az0 = c.Vz[g];
                float sbSeg = c.Vs[g + 1], halfWSeg = c.RunHalfW[run], depthSeg = c.RunDepth[run];
                double x = c.Vx[g + 1], z = c.Vz[g + 1];
                if (Array.BinarySearch(c.Starts, PointKey(x, z)) >= 0) return;
                double ground = model.ElevationAt(x, z, out bool inData);
                if (!inData || model.Halves(ground) < 0 || model.WaterAreaAt(x, z)) return;
                var set = nearTL.Value;
                int reach = (int)(MouthReach + 8 + 16 + 2);
                GatherBase((int)x - reach, (int)z - reach, (int)x + reach, (int)z + reach, set);
                // a creek ending on another line (a derived creek meeting an NHD one between its vertices)
                for (int i = 0; i < set.Count; i++)
                {
                    if (set.Key[i] == segKey || (set.Bx[i] == ax0 && set.Bz[i] == az0)) continue;
                    double dx = set.Bx[i] - set.Ax[i], dz = set.Bz[i] - set.Az[i], len2 = dx * dx + dz * dz;
                    double t = len2 > 0 ? Math.Clamp(((x - set.Ax[i]) * dx + (z - set.Az[i]) * dz) / len2, 0, 1) : 0;
                    double ex = set.Ax[i] + t * dx - x, ez = set.Az[i] + t * dz - z;
                    if (ex * ex + ez * ez <= (set.HalfW[i] + 1) * (set.HalfW[i] + 1)) return;
                }
                double top = Math.Max(ground, sbSeg) + MouthMaxRiseM;
                double fx = c.Vx[g + 1] - c.Vx[g], fz = c.Vz[g + 1] - c.Vz[g];
                double fl = Math.Sqrt(fx * fx + fz * fz);
                if (fl > 0) { fx /= fl; fz /= fl; }
                bool Sea(double px, double pz)
                {
                    double h = model.ElevationAt(px, pz, out bool inside);
                    return !inside || model.Halves(h) < 0 && !model.InBasin(px, pz);
                }
                // the ground round the end every MouthScan blocks first: only near a place this low is there a sea to look for
                // (most ends are ditches and sloughs with none in reach, and each of the fine ring's 12,000 points is a projection)
                const int side = 2 * MouthScanCells + 1;
                var low = lowTL.Value;
                Array.Clear(low);
                bool any = false;
                for (int j = 0; j < side; j++)
                    for (int i = 0; i < side; i++)
                    {
                        double ox = (i - MouthScanCells) * MouthScan, oz = (j - MouthScanCells) * MouthScan;
                        if (ox * ox + oz * oz > (MouthReach + 2 * MouthScan) * (MouthReach + 2 * MouthScan)) continue;
                        if (model.ElevationAt(x + ox, z + oz, out _) >= model.P.SeaDatumM + MouthScanLowM) continue;
                        any = true;
                        // the four squares this point is a corner of
                        low[j * (side + 1) + i] = low[j * (side + 1) + i + 1] = low[(j + 1) * (side + 1) + i] = low[(j + 1) * (side + 1) + i + 1] = true;
                    }
                if (!any) return;
                bool Low(double ox, double oz) => low[((int)Math.Floor(oz / MouthScan) + MouthScanCells + 1) * (side + 1) + (int)Math.Floor(ox / MouthScan) + MouthScanCells + 1];
                var nearIdx = new List<int>();
                for (double r = 4; r <= MouthReach; r += 4)
                {
                    int n = Math.Max(8, (int)(2 * Math.PI * r / 4));
                    for (int a = 0; a < n; a++)
                    {
                        double ang = 2 * Math.PI * a / n;
                        double px = x + r * Math.Cos(ang), pz = z + r * Math.Sin(ang);
                        // onwards, not back up the valley; and the sea itself, not a low spot in the marsh: it goes on
                        double ux = (px - x) / r, uz = (pz - z) / r;
                        if (ux * fx + uz * fz < -0.3 || !Low(px - x, pz - z) || !Sea(px, pz)) continue;
                        if (!Sea(px + 8 * ux, pz + 8 * uz) || !Sea(px + 16 * ux, pz + 16 * uz) || !Sea(px + 32 * ux, pz + 32 * uz)) continue;
                        bool clear = true;
                        for (double s = 2; s < r && clear; s += 2)
                            clear = model.ElevationAt(x + (px - x) * s / r, z + (pz - z) * s / r, out _) <= top;
                        // a line whose way to the sea runs beside another stream is not at a mouth: its end is a gap
                        // in the map (or in the snapped stream), and a straight channel to the sea would cut a phantom creek
                        bool crosses = false;
                        if (clear && r >= MouthBesideMinReachM)
                        {
                            double cx0 = Math.Min(x, px) - 3, cz0 = Math.Min(z, pz) - 3, cx1 = Math.Max(x, px) + 3, cz1 = Math.Max(z, pz) + 3;
                            nearIdx.Clear();
                            for (int i = 0; i < set.Count; i++)
                            {
                                double m = set.HalfW[i] + MouthBesideM + 1;
                                if (Math.Max(set.Ax[i], set.Bx[i]) + m >= cx0 && Math.Min(set.Ax[i], set.Bx[i]) - m <= cx1
                                    && Math.Max(set.Az[i], set.Bz[i]) + m >= cz0 && Math.Min(set.Az[i], set.Bz[i]) - m <= cz1) nearIdx.Add(i);
                            }
                            for (double s = MouthBesideStartM; s < r && !crosses; s += 2)
                            {
                                double qx = x + ux * s, qz = z + uz * s;
                                foreach (int i in nearIdx)
                                {
                                    if (set.Key[i] == segKey) continue;
                                    double dx = set.Bx[i] - set.Ax[i], dz = set.Bz[i] - set.Az[i], len2 = dx * dx + dz * dz;
                                    double t = len2 > 0 ? Math.Clamp(((qx - set.Ax[i]) * dx + (qz - set.Az[i]) * dz) / len2, 0, 1) : 0;
                                    double ex = set.Ax[i] + t * dx - qx, ez = set.Az[i] + t * dz - qz;
                                    if (ex * ex + ez * ez <= (set.HalfW[i] + MouthBesideM) * (set.HalfW[i] + MouthBesideM)) { crosses = true; break; }
                                }
                            }
                        }
                        if (!clear) continue;
                        if (crosses) return;
                        added[k] = ((float)x, (float)z, (float)(px + 4 * ux), (float)(pz + 4 * uz), sbSeg,
                            (float)Math.Min(sbSeg, model.P.SeaDatumM), halfWSeg, depthSeg, (1UL << 63) | segKey, (byte)(2 | c.RunAttr[run] & AttrDry));
                        return;
                    }
                }
            });
            nearTL.Dispose(); lowTL.Dispose();
            int m = added.Count(a => a.HasValue);
            var ms = new WaterStore
            {
                Vx = new float[2 * m], Vz = new float[2 * m], Vs = new float[2 * m], Sflag = new byte[2 * m], RunFirst = new int[m], RunKey = new ulong[m],
                RunHalfW = new float[m], RunDepth = new float[m], RunAttr = new byte[m],
            };
            int j = 0;
            foreach (var a in added)
            {
                if (!a.HasValue) continue;
                var s = a.Value;
                ms.Vx[2 * j] = s.Ax; ms.Vz[2 * j] = s.Az; ms.Vx[2 * j + 1] = s.Bx; ms.Vz[2 * j + 1] = s.Bz;
                ms.Vs[2 * j] = s.Sa; ms.Vs[2 * j + 1] = s.Sb; ms.Sflag[2 * j] = 1;
                ms.RunFirst[j] = 2 * j; ms.RunKey[j] = s.Key; ms.RunHalfW[j] = s.Hw; ms.RunDepth[j] = s.D; ms.RunAttr[j] = s.Attr;
                j++;
            }
            ms.Buckets = new BucketIndex(2 * m, (int g, out int x0, out int x1, out int z0, out int z1) =>
            {
                if (ms.Sflag[g] == 0) { x0 = z0 = 0; x1 = -1; z1 = 0; return; }
                float mm = ms.RunHalfW[g / 2] + 3;
                x0 = (int)Math.Floor((Math.Min(ms.Vx[g], ms.Vx[g + 1]) - mm) / Bucket); x1 = (int)Math.Floor((Math.Max(ms.Vx[g], ms.Vx[g + 1]) + mm) / Bucket);
                z0 = (int)Math.Floor((Math.Min(ms.Vz[g], ms.Vz[g + 1]) - mm) / Bucket); z1 = (int)Math.Floor((Math.Max(ms.Vz[g], ms.Vz[g + 1]) + mm) / Bucket);
            });
            return ms;
        }

        // ------------------------------------------------------------------------------------------------ queries

        /// <summary>The segments whose channel or bank may reach into a block rectangle, with the mouths and joins (<see cref="JoinReach"/>) of the lines near it.</summary>
        public void Candidates(int x0, int z0, int x1, int z1, WaterSet into)
        {
            into.Clear();
            var stores = new List<ChainStore>();
            var baseKeys = files.Touching(model, x0, z0, x1, z1, Pad);
            foreach (long k in files.Touching(model, x0, z0, x1, z1, MouthPad))
            {
                var st = GetStore(k);
                if (baseKeys.Contains(k)) stores.Add(st);
                var m = MouthOf(st, k);
                if (m.RunFirst.Length > 0) stores.Add(m);
            }
            AddJoins(stores, x0, z0, x1, z1);
            Gather.Run(stores, x0, z0, x1, z1, seenTL ??= new HashSet<ulong>(), tmpTL ??= new List<Gather.Item>(), (s, g, r, key) => into.Add((WaterStore)s, g, r, key));
        }

        /// <summary>The paths through lakes and wide rivers (flag bit 1) among the segments that may reach a rectangle.</summary>
        public void ArtificialCandidates(int x0, int z0, int x1, int z1, WaterSet scratch, WaterSet into)
        {
            Candidates(x0, z0, x1, z1, scratch);
            into.Clear();
            for (int i = 0; i < scratch.Count; i++)
                if ((scratch.Attr[i] & 1) != 0) into.CopyFrom(scratch, i);
        }

    }
}
