using System;
using System.Collections.Generic;
using System.IO;

namespace RealWorld.Terrain
{
    /// <summary>
    /// Roads and railways (the baker's roads.rwr, RWR1, from OpenStreetMap: ODbL, see docs/DATA-LICENSES.md) as segments in
    /// block coordinates, bucketed like <see cref="WaterLines"/>. Each segment has its road's class, surface, half width and
    /// the smoothed road height (m) at both ends.
    /// </summary>
    public sealed class RoadLines
    {
        const int Bucket = 64;
        public const byte ClassTrack = 9, ClassRail = 10;
        public const ushort FlagBridge = 1, FlagTunnel = 2, FlagApproach = 64;
        public const byte SurfaceAsphalt = 0, SurfaceConcrete = 1, SurfacePaving = 2, SurfaceGravel = 3, SurfaceDirt = 4,
            SurfaceGrass = 5, SurfaceBallast = 6;
        /// <summary>How far past a road's edge a query still answers (for shoulders and keeping trees back).</summary>
        public const double Reach = 8;


        readonly CellFiles files;
        readonly Data.DataRegions regions;
        readonly TerrainModel model;
        readonly FeatureCache cache;
        readonly Action<string> log;
        readonly bool wantRoads, wantRails;
        /// <summary>Same cells as <see cref="WaterLines"/>: a road's reach (its half width and <see cref="Reach"/>) and the buckets are about 100 at most.</summary>
        const double Pad = 192;
        public string Attribution { get; private set; } = "© OpenStreetMap contributors";
        /// <summary>Which file or files the roads came from (for the log and /rw data).</summary>
        public string Source { get; private set; }

        /// <summary>Which roads a query looks at: those on the ground, bridges, or tunnels.</summary>
        public enum Kind { Ground, Bridge, Tunnel }

        public struct Hit
        {
            /// <summary>Distance (blocks) from the centre line.</summary>
            public double D;
            public double HalfWidth;
            /// <summary>The road's height (m) there.</summary>
            public double Z;
            public byte Class, Surface;
            public ushort Flags;
            /// <summary>Whether the road runs more east-west than north-south there.</summary>
            public bool EastWest;
            /// <summary>Distance (blocks) along the way from its first vertex.</summary>
            public double Along;
            /// <summary>Past the first or last vertex of its way (the round cap at a way's end).</summary>
            public bool AtWayEnd;
            public bool Bridge => (Flags & FlagBridge) != 0;
            public bool Tunnel => (Flags & FlagTunnel) != 0;
            public bool Inside => D <= HalfWidth;
        }

        RoadLines(CellFiles files, Data.DataRegions regions, TerrainModel model, FeatureCache cache, bool roads, bool railways, Action<string> log)
        {
            this.files = files; this.regions = regions; this.model = model; this.cache = cache; this.log = log;
            wantRoads = roads; wantRails = railways;
            Source = files.Describe;
            string a = (string)files.Header["attribution"];
            if (!string.IsNullOrEmpty(a)) Attribution = a;
            // each file's own surface list maps its numbers (folders may be baked by different versions); said here once per folder
            foreach (var (_, h) in files.Headers) SurfaceMap(h["surfaces"] as Newtonsoft.Json.Linq.JArray, log);
        }

        /// <summary>The roads of the data folders, read on demand: each one's per-cell .rwr files, or else its roads.rwr, keeping the parts of each
        /// way its folder owns (docs/FORMAT.md "Regions"); null when none has any.</summary>
        public static RoadLines Open(Data.DataRegions regions, TerrainModel model, FeatureCache cache, bool roads, bool railways, Action<string> log)
        {
            try
            {
                var files = CellFiles.Discover(regions, "roads.rwr", ".rwr", "RWR1", log);
                if (files == null) { log?.Invoke($"Real World: roads are on, but there is no roads.rwr (or per-cell .rwr files) in {regions.Root}; bake with roads first."); return null; }
                var w = new RoadLines(files, regions, model, cache, roads, railways, log);
                log?.Invoke($"Real World: roads and railways from {w.Source} ({w.Attribution}): read cell by cell as chunks need them");
                return w;
            }
            catch (Exception e)
            {
                log?.Invoke($"Real World: could not read the roads in {regions.Root}: {e.Message}; no roads");
                return null;
            }
        }

        RoadStore GetStore(long key) => cache.Get(1, key, () => LoadStore(key));

        RoadStore LoadStore(long key) => FeatureLoad.Load(key, ReadStore, RoadStore.Empty, log, "the roads", "no roads there");

        RoadStore ReadStore(long key)
        {
            bool whole = key == CellFiles.WholeKey;
            int lat0 = 0, lon0 = 0;
            if (!whole) (lat0, lon0) = CellFiles.Unkey(key);
            const double delta = 0.001;
            double la0 = lat0 - delta, la1 = lat0 + 1 + delta, lo0 = lon0 - delta, lo1 = lon0 + 1 + delta;
            double radius = model.P.RadiusKm * 1000;
            bool filter = !regions.Single;
            var vx = new List<float>(); var vz = new List<float>(); var vh = new List<float>(); var val = new List<float>(); var sflag = new List<byte>();
            var rFirst = new List<int>(); var rKey = new List<ulong>(); var rHw = new List<float>(); var rCls = new List<byte>(); var rSurf = new List<byte>(); var rFl = new List<ushort>();
            var tx = new double[64]; var tz = new double[64]; var tv = new float[64]; var tla = new double[64]; var tlo = new double[64]; var own = new bool[64];
            var pieces = new List<(int First, int Last)>();
            foreach (var f in files.FilesOf(key))
            {
                try
                {
                    using var br = new BinaryReader(new BufferedStream(Data.DataIo.OpenRead(f.Path, log), 1 << 20));
                    var surfaceMap = SurfaceMap(DataFile.ReadHeader(br, "RWR1", out int format)["surfaces"] as Newtonsoft.Json.Linq.JArray, null);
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
                        byte c = br.ReadByte(), s = surfaceMap[br.ReadByte()];
                        ushort fl = br.ReadUInt16();
                        float width = br.ReadSingle();
                        // 20 bytes a vertex: a damaged count must not ask for gigabytes
                        if (20L * n > (recEnd >= 0 ? recEnd : end) - bs.Position) throw new InvalidDataException($"record {id} claims {n} vertices, more than it holds");
                        bool want = c == ClassRail ? wantRails : wantRoads;
                        if (!want)
                        {
                            bs.Position = recEnd >= 0 ? recEnd : bs.Position + 20L * n;
                            continue;
                        }
                        if (n > tx.Length) { int m = (int)n; tx = new double[m]; tz = new double[m]; tv = new float[m]; tla = new double[m]; tlo = new double[m]; own = new bool[m]; }
                        for (int i = 0; i < n; i++)
                        {
                            double lat = br.ReadDouble(), lon = br.ReadDouble();
                            tv[i] = br.ReadSingle();
                            tla[i] = lat; tlo[i] = lon;
                            model.ToBlock(lat, lon, out tx[i], out tz[i]);
                            if (filter) own[i] = regions.Owns(f.Folder, lat, lon);
                        }
                        pieces.Clear();
                        if (filter) Data.DataRegions.Pieces(own, (int)n, pieces);
                        else pieces.Add((0, (int)n - 1));
                        int pieceBase = 0;
                        foreach (var (p0, p1) in pieces)
                        {
                            int m = p1 - p0 + 1;
                            double px = 0, pz = 0, dist = 0;
                            bool inRun = false;
                            for (int i = 0; i < m; i++)
                            {
                                double x = tx[p0 + i], z = tz[p0 + i];
                                if (i > 0)
                                {
                                    bool kept = model.DistanceFromCenter(x, z) < radius;
                                    if (kept && !whole)
                                    {
                                        double sa0 = Math.Min(tla[p0 + i - 1], tla[p0 + i]), sa1 = Math.Max(tla[p0 + i - 1], tla[p0 + i]);
                                        double so0 = Math.Min(tlo[p0 + i - 1], tlo[p0 + i]), so1 = Math.Max(tlo[p0 + i - 1], tlo[p0 + i]);
                                        kept = sa1 >= la0 && sa0 <= la1 && so1 >= lo0 && so0 <= lo1;
                                    }
                                    if (kept)
                                    {
                                        byte ends = (byte)((i == 1 ? 1 : 0) | (i == m - 1 ? 2 : 0));
                                        if (!inRun)
                                        {
                                            rFirst.Add(vx.Count); rKey.Add(ChainStore.Key(f.Folder, id, pieceBase + (i - 1)));
                                            rHw.Add(Math.Max(0.75f, width / 2)); rCls.Add(c); rSurf.Add(s); rFl.Add(fl);
                                            vx.Add((float)px); vz.Add((float)pz); vh.Add(tv[p0 + i - 1]); val.Add((float)(dist)); sflag.Add(0);
                                            inRun = true;
                                        }
                                        sflag[sflag.Count - 1] = (byte)(1 | (ends << 1));
                                        vx.Add((float)x); vz.Add((float)z); vh.Add(tv[p0 + i]); val.Add(0); sflag.Add(0);
                                    }
                                    else inRun = false;
                                    dist += Math.Sqrt((x - px) * (x - px) + (z - pz) * (z - pz));
                                    // the next segment (if kept and continuing this run) starts at this vertex: its along is the distance so far
                                    if (kept) val[val.Count - 1] = (float)dist;
                                }
                                px = x; pz = z;
                            }
                            pieceBase += m;
                        }
                        if (recEnd >= 0) bs.Position = recEnd;
                    }
                }
                catch (Exception e) when (e is InvalidDataException || e is EndOfStreamException)
                {
                    log?.Invoke($"Real World: WARNING: {Path.GetFileName(f.Path)} is damaged ({e.Message}); the rest of that cell file is left out. Download or bake that cell again.");
                }
            }
            var st = new RoadStore
            {
                Vx = vx.ToArray(), Vz = vz.ToArray(), Vh = vh.ToArray(), Valong = val.ToArray(), Sflag = sflag.ToArray(),
                RunFirst = rFirst.ToArray(), RunKey = rKey.ToArray(), RunHalfW = rHw.ToArray(), RunCls = rCls.ToArray(), RunSurf = rSurf.ToArray(), RunFlags = rFl.ToArray(),
            };
            int n2 = st.Vx.Length, runs = st.RunFirst.Length;
            var runOfG = new int[n2];
            for (int r = 0; r < runs; r++)
            {
                int g1 = r + 1 < runs ? st.RunFirst[r + 1] : n2;
                for (int g = st.RunFirst[r]; g < g1; g++) runOfG[g] = r;
            }
            st.Buckets = new BucketIndex(n2, (int g, out int x0, out int x1, out int z0, out int z1) =>
            {
                if ((st.Sflag[g] & 1) == 0) { x0 = z0 = 0; x1 = -1; z1 = 0; return; }
                double m = st.RunHalfW[runOfG[g]] + Reach;
                x0 = (int)Math.Floor((Math.Min(st.Vx[g], st.Vx[g + 1]) - m) / Bucket); x1 = (int)Math.Floor((Math.Max(st.Vx[g], st.Vx[g + 1]) + m) / Bucket);
                z0 = (int)Math.Floor((Math.Min(st.Vz[g], st.Vz[g + 1]) - m) / Bucket); z1 = (int)Math.Floor((Math.Max(st.Vz[g], st.Vz[g + 1]) + m) / Bucket);
            });
            return st;
        }

        /// <summary>The reader's surface names, by its surface ids (the baker's SURFACES, tools/baker/roads.py).</summary>
        public static readonly string[] SurfaceNames = { "asphalt", "concrete", "paving", "gravel", "dirt", "grass", "ballast" };

        /// <summary>
        /// The file's surface numbers to this reader's, by the names in its header (as <see cref="WaterPoints"/> maps its
        /// kinds): a newer bake may add surfaces or reorder them. A name this version does not know reads as gravel (said
        /// once at load); without a list, the documented order.
        /// </summary>
        static byte[] SurfaceMap(Newtonsoft.Json.Linq.JArray names, Action<string> log)
        {
            var map = new byte[256];
            string[] file = names?.ToObject<string[]>() ?? SurfaceNames;
            var unknown = new List<string>();
            for (int k = 0; k < 256; k++)
            {
                string n = k < file.Length ? file[k] : null;
                int id = n == null ? -1 : Array.IndexOf(SurfaceNames, n);
                if (id < 0 && n != null) unknown.Add(n);
                map[k] = id >= 0 ? (byte)id : SurfaceGravel;
            }
            if (unknown.Count > 0)
                log?.Invoke($"Real World: roads.rwr has surfaces this version does not know ({string.Join(", ", unknown)}); they are laid as gravel. Update the mod for them.");
            return map;
        }

        [ThreadStatic] static HashSet<ulong> seenTL;
        [ThreadStatic] static List<Gather.Item> tmpTL;

        /// <summary>The road segments in the buckets over a block rectangle, from the cells it touches: the same set, in the same order, whatever was loaded before.</summary>
        public void Candidates(int x0, int z0, int x1, int z1, RoadSet into)
        {
            into.Clear();
            var stores = new List<ChainStore>();
            foreach (long k in files.Touching(model, x0, z0, x1, z1, Pad)) stores.Add(GetStore(k));
            Gather.Run(stores, x0, z0, x1, z1, seenTL ??= new HashSet<ulong>(), tmpTL ??= new List<Gather.Item>(), (s, g, r, key) => into.Add((RoadStore)s, g, r, key));
        }

        /// <summary>
        /// The road that matters at a point: the one the point is furthest inside (or least outside), the higher class on a
        /// near tie (junctions). False when none comes within <see cref="Reach"/> of its edge. <paramref name="kind"/> picks
        /// roads on the ground, bridges or tunnels (a way that is both a bridge and a tunnel counts as neither).
        /// The pick does not depend on the order of the candidates (chunks that build their sets from other buckets agree):
        /// within half a block of the furthest-inside road, the higher class wins, then the further inside, then the lower
        /// segment number.
        /// </summary>
        public bool Query(double x, double z, RoadSet candidates, out Hit hit, Kind kind = Kind.Ground)
        {
            hit = default;
            ushort want = kind == Kind.Bridge ? FlagBridge : kind == Kind.Tunnel ? FlagTunnel : (ushort)0;
            var buf = scratch ??= new List<(int i, double ins, double t, double d)>();
            buf.Clear();
            double maxIns = double.NegativeInfinity;
            var c = candidates;
            for (int i = 0; i < c.Count; i++)
            {
                if ((c.Flags[i] & (FlagBridge | FlagTunnel)) != want) continue;
                double dx = c.Bx[i] - c.Ax[i], dz = c.Bz[i] - c.Az[i];
                double len2 = dx * dx + dz * dz;
                double t = len2 > 0 ? Math.Clamp(((x - c.Ax[i]) * dx + (z - c.Az[i]) * dz) / len2, 0, 1) : 0;
                double ex = c.Ax[i] + t * dx - x, ez = c.Az[i] + t * dz - z;
                double d = Math.Sqrt(ex * ex + ez * ez);
                double ins = c.HalfW[i] - d;
                if (ins < -Reach - 0.5) continue;
                buf.Add((i, ins, t, d));
                if (ins > maxIns) maxIns = ins;
            }
            if (buf.Count == 0 || maxIns < -Reach) return false;
            // a junction (the point inside or about inside the road): the higher class (lower number) sets the height;
            // rail never beats a road
            bool junction = maxIns > -0.5;
            int best = -1; double bestIns = 0, bestT = 0, bestD = 0;
            foreach (var (i, ins, t, d) in buf)
            {
                if (junction ? ins <= maxIns - 0.5 || ins <= -0.5 : ins < maxIns) continue;
                if (best >= 0)
                {
                    int r = junction ? Rank(c, i).CompareTo(Rank(c, best)) : 0;
                    if (r > 0 || r == 0 && (ins < bestIns || ins == bestIns && c.Key[i] > c.Key[best])) continue;
                }
                bestIns = ins; best = i; bestT = t; bestD = d;
            }
            if (best < 0) return false;
            hit.D = bestD;
            hit.HalfWidth = c.HalfW[best];
            hit.Z = c.Za[best] + (c.Zb[best] - c.Za[best]) * bestT;
            hit.Class = c.Cls[best];
            hit.Surface = c.Surf[best];
            hit.Flags = c.Flags[best];
            hit.EastWest = Math.Abs(c.Bx[best] - c.Ax[best]) > Math.Abs(c.Bz[best] - c.Az[best]);
            double sl = Math.Sqrt((c.Bx[best] - c.Ax[best]) * (c.Bx[best] - c.Ax[best]) + (c.Bz[best] - c.Az[best]) * (c.Bz[best] - c.Az[best]));
            hit.Along = c.Along[best] + bestT * sl;
            hit.AtWayEnd = bestT <= 0 && (c.Ends[best] & 1) != 0 || bestT >= 1 && (c.Ends[best] & 2) != 0;
            return true;
        }

        static int Rank(RoadSet c, int i) => c.Cls[i] == ClassRail ? 100 : c.Cls[i];

        [ThreadStatic] static List<(int i, double ins, double t, double d)> scratch;
    }

    /// <summary>One cell's road segments as chains (see <see cref="ChainStore"/>): per vertex the road's height and its distance along
    /// the way; per run the class, surface, flags and half width. Bits of <c>Sflag</c>: 1 a segment starts here; 2 and 4 its end vertex
    /// is the first and the last of its way.</summary>
    sealed class RoadStore : ChainStore
    {
        public float[] Vh, Valong, RunHalfW;
        public byte[] RunCls, RunSurf;
        public ushort[] RunFlags;
        public override long Bytes => ChainBytes + 8L * Vh.Length + 8L * RunFirst.Length;

        public static RoadStore Empty() => new RoadStore
        {
            Vx = new float[0], Vz = new float[0], Vh = new float[0], Valong = new float[0], Sflag = new byte[0], RunFirst = new int[0], RunKey = new ulong[0],
            RunHalfW = new float[0], RunCls = new byte[0], RunSurf = new byte[0], RunFlags = new ushort[0],
            Buckets = new BucketIndex(0, (int i, out int a, out int b, out int c, out int d) => { a = b = c = d = 0; }),
        };
    }

    /// <summary>The road segments a query found, copied out of the cells' stores, in the order the old whole-world index gave them.</summary>
    public sealed class RoadSet
    {
        public float[] Ax = new float[64], Az = new float[64], Bx = new float[64], Bz = new float[64], Za = new float[64], Zb = new float[64], HalfW = new float[64], Along = new float[64];
        public byte[] Cls = new byte[64], Surf = new byte[64], Ends = new byte[64];
        public ushort[] Flags = new ushort[64];
        public ulong[] Key = new ulong[64];
        public int Count { get; private set; }

        public void Clear() => Count = 0;

        internal void Add(RoadStore s, int g, int r, ulong key)
        {
            if (Count == Ax.Length)
            {
                int n = Count * 2;
                Array.Resize(ref Ax, n); Array.Resize(ref Az, n); Array.Resize(ref Bx, n); Array.Resize(ref Bz, n); Array.Resize(ref Za, n);
                Array.Resize(ref Zb, n); Array.Resize(ref HalfW, n); Array.Resize(ref Along, n); Array.Resize(ref Cls, n); Array.Resize(ref Surf, n);
                Array.Resize(ref Ends, n); Array.Resize(ref Flags, n); Array.Resize(ref Key, n);
            }
            int i = Count++;
            Ax[i] = s.Vx[g]; Az[i] = s.Vz[g]; Bx[i] = s.Vx[g + 1]; Bz[i] = s.Vz[g + 1];
            Za[i] = s.Vh[g]; Zb[i] = s.Vh[g + 1]; HalfW[i] = s.RunHalfW[r]; Along[i] = s.Valong[g];
            Cls[i] = s.RunCls[r]; Surf[i] = s.RunSurf[r]; Flags[i] = s.RunFlags[r]; Ends[i] = (byte)((s.Sflag[g] >> 1) & 3); Key[i] = key;
        }
    }

}
