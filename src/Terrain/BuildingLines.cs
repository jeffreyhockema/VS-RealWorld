using System;
using System.Collections.Generic;
using System.IO;

namespace RealWorld.Terrain
{
    /// <summary>A footprint found by a query: its cell's store and its place there. Holds its store, so it stays valid however long it is
    /// kept; it names the same building (<see cref="Id"/>) whichever cells were loaded.</summary>
    public readonly struct Bldg : IEquatable<Bldg>
    {
        internal readonly BuildingStore S;
        internal readonly int K;
        internal Bldg(BuildingStore s, int k) { S = s; K = k; }
        public bool IsNone => S == null;
        public static readonly Bldg None = default;
        /// <summary>The footprint's data folder and feature id as one number: the same for the same building in any cell.</summary>
        public ulong Id => S.Key[K];
        public bool Equals(Bldg o) => S != null && o.S != null && Id == o.Id;
        public override bool Equals(object o) => o is Bldg b && Equals(b);
        public override int GetHashCode() => S == null ? 0 : Id.GetHashCode();
        public static bool operator ==(Bldg a, Bldg b) => a.Equals(b) || a.S == null && b.S == null;
        public static bool operator !=(Bldg a, Bldg b) => !(a == b);
    }

    /// <summary>One cell's footprints: outlines (all vertices in one array), their boxes, class, levels, height, and a floor height
    /// worked out once, on first use, from the ground under the footprint.</summary>
    sealed class BuildingStore : ISized
    {
        public int Count;
        public int[] Start;
        public float[] Vx, Vz, MinX, MinZ, MaxX, MaxZ, Area, Height;
        public byte[] Cls, Levels;
        public ushort[] Flags;
        public ulong[] Key;
        public int[] Floor;
        public BucketIndex Buckets;
        public long Bytes => 8L * Vx.Length + 62L * Count + (Buckets?.Bytes ?? 0);
        long ISized.Bytes => Bytes;
    }

    /// <summary>
    /// Building footprints (the baker's per-cell .rwb files, RWB1, from OpenStreetMap: ODbL, see docs/DATA-LICENSES.md) as
    /// polygons in block coordinates, bucketed every 64 blocks. Read one 1° cell at a time when a query touches it, and held
    /// while recently used (<see cref="FeatureCache"/>). Each has its class, levels and height (0 when unknown), and a floor height
    /// worked out once, on first use, from the ground under it.
    /// </summary>
    public sealed class BuildingLines
    {
        const int Bucket = 64;
        public const byte ClassHouse = 0, ClassApartments = 1, ClassCommercial = 2, ClassIndustrial = 3, ClassFarm = 4,
            ClassCivic = 5, ClassOther = 6;
        /// <summary>Floor sentinel: not worked out yet, or the building is left out (on a slope steeper than the data can
        /// be trusted for, or in water).</summary>
        const int FloorUnknown = int.MinValue, FloorSkip = int.MaxValue;
        /// <summary>Ground more uneven than this (blocks) under a footprint: the outline and the terrain disagree; no ruin.</summary>
        public const int MaxGroundRange = 8;
        /// <summary>The most a big footprint may span: 12% of its diagonal, up to this.</summary>
        public const int MaxGroundRangeBig = 16;
        public const double CornerTurnDeg = 30;
        /// <summary>How far past a query's rectangle (blocks) cells are looked into (a footprint's box can be a few hundred blocks wide).</summary>
        const double Pad = 320;

        readonly CellFiles files;
        readonly Data.DataRegions regions;
        readonly TerrainModel model;
        readonly FeatureCache cache;
        readonly Action<string> log;
        public string Attribution { get; private set; } = "© OpenStreetMap contributors";
        /// <summary>Which file or files the footprints came from (for the log and /rw data).</summary>
        public string Source { get; private set; }

        BuildingLines(CellFiles files, Data.DataRegions regions, TerrainModel model, FeatureCache cache, Action<string> log)
        {
            this.files = files; this.regions = regions; this.model = model; this.cache = cache; this.log = log;
            Source = files.Describe;
            string a = (string)files.Header["attribution"];
            if (!string.IsNullOrEmpty(a)) Attribution = a;
        }

        public static int StableSeed(int folder, uint id) => unchecked((int)(id ^ (uint)folder * 0x7F4A7C15u));

        /// <summary>A number that names footprint i for the generation's repeatable choices: its feature id in its bake's file
        /// (mixed with the data folder's number), so it does not depend on which other footprints a world loads.</summary>
        public int Seed(Bldg b) { ulong k = b.S.Key[b.K]; return StableSeed((int)(k >> 32), (uint)k); }
        public byte Class(Bldg b) => b.S.Cls[b.K];
        public int Levels(Bldg b) => b.S.Levels[b.K];
        public float Height(Bldg b) => b.S.Height[b.K];
        public float Area(Bldg b) => b.S.Area[b.K];
        /// <summary>An outline from Microsoft US Building Footprints, filling a gap in OpenStreetMap (flag 8).</summary>
        public bool FromMicrosoft(Bldg b) => (b.S.Flags[b.K] & 8) != 0;
        public int VertexCount(Bldg b) => b.S.Start[b.K + 1] - b.S.Start[b.K];
        public void Vertex(Bldg b, int k, out float x, out float z) { x = b.S.Vx[b.S.Start[b.K] + k]; z = b.S.Vz[b.S.Start[b.K] + k]; }

        /// <summary>The footprints of the data folders, read on demand: each one's per-cell .rwb files, or else its buildings.rwb, keeping the
        /// buildings its folder owns by their first vertex (docs/FORMAT.md "Regions"); null when none has any.</summary>
        public static BuildingLines Open(Data.DataRegions regions, TerrainModel model, FeatureCache cache, Action<string> log)
        {
            try
            {
                var files = CellFiles.Discover(regions, "buildings.rwb", ".rwb", "RWB1", log);
                if (files == null) { log?.Invoke($"Real World: ruins are on, but there is no buildings.rwb (or per-cell .rwb files) in {regions.Root}; bake with buildings first."); return null; }
                var w = new BuildingLines(files, regions, model, cache, log);
                log?.Invoke($"Real World: building footprints from {w.Source} ({w.Attribution}): read cell by cell as chunks need them");
                return w;
            }
            catch (Exception e)
            {
                log?.Invoke($"Real World: could not read the building footprints in {regions.Root}: {e.Message}; no ruins");
                return null;
            }
        }

        BuildingStore GetStore(long key) => cache.Get(2, key, () => LoadStore(key));

        BuildingStore LoadStore(long key) => FeatureLoad.Load(key, ReadStore,
            () => Build(new List<int>(), new List<float>(), new List<float>(), new List<byte>(), new List<byte>(), new List<ushort>(), new List<float>(), new List<ulong>()),
            log, "the building footprints", "no ruins there");

        BuildingStore ReadStore(long key)
        {
            bool whole = key == CellFiles.WholeKey;
            int lat0 = 0, lon0 = 0;
            if (!whole) (lat0, lon0) = CellFiles.Unkey(key);
            const double delta = 0.001;
            double la0 = lat0 - delta, la1 = lat0 + 1 + delta, lo0 = lon0 - delta, lo1 = lon0 + 1 + delta;
            double radius = model.P.RadiusKm * 1000;
            var lstart = new List<int>(); var lvx = new List<float>(); var lvz = new List<float>();
            var lc = new List<byte>(); var llev = new List<byte>(); var lf = new List<ushort>(); var lh = new List<float>(); var lkey = new List<ulong>();
            foreach (var f in files.FilesOf(key))
            {
                int committed = lvx.Count;   // the vertices of the records read whole so far
                try
                {
                    using var br = new BinaryReader(new BufferedStream(Data.DataIo.OpenRead(f.Path, log), 1 << 20));
                    DataFile.ReadHeader(br, "RWB1", out int format);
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
                        byte c = br.ReadByte(), lev = br.ReadByte();
                        ushort fl = br.ReadUInt16();
                        float h = br.ReadSingle();
                        // 16 bytes a vertex: a damaged count must not ask for gigabytes
                        if (16L * n > (recEnd >= 0 ? recEnd : end) - bs.Position) throw new InvalidDataException($"record {id} claims {n} vertices, more than it holds");
                        int s = lvx.Count;
                        bool inside = true;
                        double a0 = double.MaxValue, a1 = double.MinValue, o0 = double.MaxValue, o1 = double.MinValue;
                        for (int i = 0; i < n; i++)
                        {
                            double lat = br.ReadDouble(), lon = br.ReadDouble();
                            if (i == 0 && !regions.Owns(f.Folder, lat, lon)) inside = false;
                            model.ToBlock(lat, lon, out double x, out double z);
                            if (model.DistanceFromCenter(x, z) >= radius) inside = false;
                            a0 = Math.Min(a0, lat); a1 = Math.Max(a1, lat); o0 = Math.Min(o0, lon); o1 = Math.Max(o1, lon);
                            lvx.Add((float)x); lvz.Add((float)z);
                        }
                        if (!inside || n < 3 || !whole && !(a1 >= la0 && a0 <= la1 && o1 >= lo0 && o0 <= lo1))
                        {
                            lvx.RemoveRange(s, lvx.Count - s); lvz.RemoveRange(s, lvz.Count - s);
                        }
                        else
                        {
                            lstart.Add(s); lc.Add(c); llev.Add(lev); lf.Add(fl); lh.Add(h); lkey.Add(((ulong)f.Folder << 32) | id);
                        }
                        committed = lvx.Count;
                        if (recEnd >= 0) bs.Position = recEnd;
                    }
                }
                catch (Exception e) when (e is InvalidDataException || e is EndOfStreamException)
                {
                    // a record cut short leaves its vertices read so far: drop them, or they join the last whole building's outline
                    lvx.RemoveRange(committed, lvx.Count - committed); lvz.RemoveRange(committed, lvz.Count - committed);
                    log?.Invoke($"Real World: WARNING: {Path.GetFileName(f.Path)} is damaged ({e.Message}); the rest of that cell file is left out. Download or bake that cell again.");
                }
            }
            return Build(lstart, lvx, lvz, lc, llev, lf, lh, lkey);
        }

        static BuildingStore Build(List<int> lstart, List<float> lvx, List<float> lvz, List<byte> lc, List<byte> llev, List<ushort> lf, List<float> lh, List<ulong> lkey)
        {
            int nb = lstart.Count;
            var w = new BuildingStore { Count = nb, Vx = lvx.ToArray(), Vz = lvz.ToArray(), Cls = lc.ToArray(), Levels = llev.ToArray(), Flags = lf.ToArray(), Height = lh.ToArray(), Key = lkey.ToArray() };
            w.Start = new int[nb + 1];
            for (int b = 0; b < nb; b++) w.Start[b] = lstart[b];
            w.Start[nb] = w.Vx.Length;
            w.MinX = new float[nb]; w.MinZ = new float[nb]; w.MaxX = new float[nb]; w.MaxZ = new float[nb]; w.Area = new float[nb];
            w.Floor = new int[nb];
            for (int b = 0; b < nb; b++)
            {
                float x0 = float.MaxValue, z0 = float.MaxValue, x1 = float.MinValue, z1 = float.MinValue;
                double a2 = 0;
                int s = w.Start[b], n = w.Start[b + 1] - s;
                for (int k = 0; k < n; k++)
                {
                    float px = w.Vx[s + k], pz = w.Vz[s + k];
                    x0 = Math.Min(x0, px); z0 = Math.Min(z0, pz); x1 = Math.Max(x1, px); z1 = Math.Max(z1, pz);
                    int k2 = (k + 1) % n;
                    a2 += (double)px * w.Vz[s + k2] - (double)w.Vx[s + k2] * pz;
                }
                w.MinX[b] = x0; w.MinZ[b] = z0; w.MaxX[b] = x1; w.MaxZ[b] = z1; w.Area[b] = (float)Math.Abs(a2 / 2);
                w.Floor[b] = FloorUnknown;
            }
            w.Buckets = new BucketIndex(nb, (int b, out int bx0, out int bx1, out int bz0, out int bz1) =>
            {
                bx0 = (int)Math.Floor((w.MinX[b] - 2) / Bucket); bx1 = (int)Math.Floor((w.MaxX[b] + 2) / Bucket);
                bz0 = (int)Math.Floor((w.MinZ[b] - 2) / Bucket); bz1 = (int)Math.Floor((w.MaxZ[b] + 2) / Bucket);
            });
            return w;
        }

        [ThreadStatic] static HashSet<ulong> seenTL;
        [ThreadStatic] static List<(ulong Key, BuildingStore S, int K)> tmpTL;

        /// <summary>The footprints whose box touches a block rectangle (with 2 blocks to spare), in bucket order and then by feature id:
        /// the same list, in the same order, whichever cells were loaded before.</summary>
        public void Candidates(int x0, int z0, int x1, int z1, List<Bldg> into)
        {
            into.Clear();
            var stores = new List<BuildingStore>();
            foreach (long k in files.Touching(model, x0, z0, x1, z1, Pad)) stores.Add(GetStore(k));
            var seen = seenTL ??= new HashSet<ulong>();
            var tmp = tmpTL ??= new List<(ulong, BuildingStore, int)>();
            seen.Clear();
            for (int bxi = (int)Math.Floor((double)x0 / Bucket); bxi <= (int)Math.Floor((double)x1 / Bucket); bxi++)
                for (int bzi = (int)Math.Floor((double)z0 / Bucket); bzi <= (int)Math.Floor((double)z1 / Bucket); bzi++)
                {
                    tmp.Clear();
                    foreach (var st in stores)
                        if (st.Buckets.TryGet(bxi, bzi, out int from, out int to))
                            for (int k = from; k < to; k++)
                            {
                                int i = st.Buckets.Items[k];
                                if (st.MaxX[i] >= x0 - 2 && st.MinX[i] <= x1 + 2 && st.MaxZ[i] >= z0 - 2 && st.MinZ[i] <= z1 + 2) tmp.Add((st.Key[i], st, i));
                            }
                    if (tmp.Count > 1) tmp.Sort((a, b) => a.Key.CompareTo(b.Key));
                    foreach (var (key, st, i) in tmp)
                        if (seen.Add(key)) into.Add(new Bldg(st, i));
                }
        }

        public void Box(Bldg bl, out float x0, out float z0, out float x1, out float z1)
        {
            var s = bl.S; int i = bl.K;
            x0 = s.MinX[i]; z0 = s.MinZ[i]; x1 = s.MaxX[i]; z1 = s.MaxZ[i];
        }

        public bool InBox(Bldg b, double x, double z, double margin = 0)
            => x >= b.S.MinX[b.K] - margin && x <= b.S.MaxX[b.K] + margin && z >= b.S.MinZ[b.K] - margin && z <= b.S.MaxZ[b.K] + margin;

        /// <summary>Whether a point is inside the footprint (even-odd rule).</summary>
        public bool Inside(Bldg b, double x, double z)
        {
            var st = b.S; int s = st.Start[b.K], n = st.Start[b.K + 1] - s;
            var vx = st.Vx; var vz = st.Vz;
            bool inside = false;
            for (int k = 0, j = n - 1; k < n; j = k++)
            {
                double xi = vx[s + k], zi = vz[s + k], xj = vx[s + j], zj = vz[s + j];
                if ((zi > z) != (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) inside = !inside;
            }
            return inside;
        }

        /// <summary>Distance (blocks) from a point to the footprint's outline, which edge is nearest, and how far the nearest corner
        /// (a vertex where the outline turns more than <see cref="CornerTurnDeg"/>: a real corner, not one of the many points some
        /// outlines have along a straight or gently curved wall) is.</summary>
        public double EdgeDistance(Bldg b, double x, double z, out int edge, out double corner)
        {
            var st = b.S; int s = st.Start[b.K], n = st.Start[b.K + 1] - s;
            var vx = st.Vx; var vz = st.Vz;
            double cosMax = Math.Cos(CornerTurnDeg * Math.PI / 180);
            double best = double.MaxValue;
            corner = double.MaxValue;
            edge = 0;
            for (int k = 0; k < n; k++)
            {
                int k2 = (k + 1) % n;
                double ax = vx[s + k], az = vz[s + k], dx = vx[s + k2] - ax, dz = vz[s + k2] - az;
                double len2 = dx * dx + dz * dz;
                double t = len2 > 0 ? Math.Clamp(((x - ax) * dx + (z - az) * dz) / len2, 0, 1) : 0;
                double ex = ax + t * dx - x, ez = az + t * dz - z;
                double d = Math.Sqrt(ex * ex + ez * ez);
                if (d < best) { best = d; edge = k; }
                // whether the outline turns at vertex k
                int kp = s + (k + n - 1) % n, kk = s + k, kn = s + k2;
                double pax = vx[kk] - vx[kp], paz = vz[kk] - vz[kp], pbx = vx[kn] - vx[kk], pbz = vz[kn] - vz[kk];
                double la = Math.Sqrt(pax * pax + paz * paz), lb = Math.Sqrt(pbx * pbx + pbz * pbz);
                if (!(la > 0 && lb > 0 && (pax * pbx + paz * pbz) / (la * lb) < cosMax)) continue;
                double cd = Math.Sqrt((ax - x) * (ax - x) + (az - z) * (az - z));
                if (cd < corner) corner = cd;
            }
            return best;
        }

        /// <summary>Whether edge k of the footprint runs more east-west than north-south.</summary>
        public bool EdgeRunsEastWest(Bldg b, int k)
        {
            var st = b.S; int s = st.Start[b.K], n = st.Start[b.K + 1] - s, k2 = (k + 1) % n;
            return Math.Abs(st.Vx[s + k2] - st.Vx[s + k]) > Math.Abs(st.Vz[s + k2] - st.Vz[s + k]);
        }

        /// <summary>
        /// The block y of the footprint's floor: the middle of the ground heights at its corners and its centre, the same
        /// whichever chunk asks first. False when the building is left out (uneven ground, or water at its centre).
        /// </summary>
        public bool Floor(Bldg bl, TerrainModel model, out int y)
        {
            var st = bl.S; int i = bl.K;
            y = System.Threading.Volatile.Read(ref st.Floor[i]);
            if (y == FloorUnknown)
            {
                int s = st.Start[i], n = st.Start[i + 1] - s;
                var ys = new List<int>(n + 1);
                for (int k = 0; k < n; k++) ys.Add(model.TopY(st.Vx[s + k], st.Vz[s + k]));
                double cx = (st.MinX[i] + st.MaxX[i]) / 2, cz = (st.MinZ[i] + st.MaxZ[i]) / 2;
                ys.Add(model.TopY(cx, cz));
                ys.Sort();
                int range = ys[ys.Count - 1] - ys[0];
                // a big building (a school, a factory) on a gentle slope spans more height than a house: allow it a range
                // in step with its size, so it still stands as a shell on its cut and its foundation
                double diag = Math.Sqrt((st.MaxX[i] - st.MinX[i]) * (st.MaxX[i] - st.MinX[i]) + (st.MaxZ[i] - st.MinZ[i]) * (st.MaxZ[i] - st.MinZ[i]));
                double allowed = Math.Max(MaxGroundRange, Math.Min(MaxGroundRangeBig, diag * 0.12));
                y = range > allowed || model.WaterAreaAt(cx, cz) ? FloorSkip : ys[ys.Count / 2];
                System.Threading.Volatile.Write(ref st.Floor[i], y);
            }
            return y != FloorSkip;
        }

        /// <summary>Whether the footprint's floor (<paramref name="floor"/>, a block y) is under the sea's level in the world: the sea floor,
        /// where nothing is built. Not so in a basin below sea level that the sea does not reach (docs/FORMAT.md "Basins"): Brawley's
        /// ruins stand at their real height there.</summary>
        public bool BelowSea(Bldg b, TerrainModel model, int floor)
            => floor < model.SeaLevel && !model.InBasin((b.S.MinX[b.K] + b.S.MaxX[b.K]) / 2, (b.S.MinZ[b.K] + b.S.MaxZ[b.K]) / 2);

        public enum Skip { None, Uneven, Water }

        /// <summary>For /rw townqa: whether the footprint is left out, and why; its floor when it is not.</summary>
        public Skip SkipReason(Bldg b, TerrainModel model, out int y)
        {
            if (Floor(b, model, out y)) return Skip.None;
            double cx = (b.S.MinX[b.K] + b.S.MaxX[b.K]) / 2, cz = (b.S.MinZ[b.K] + b.S.MaxZ[b.K]) / 2;
            return model.WaterAreaAt(cx, cz) ? Skip.Water : Skip.Uneven;
        }

        /// <summary>For /rw data: what is in memory.</summary>
        public string Resident => cache.Describe();
    }
}
