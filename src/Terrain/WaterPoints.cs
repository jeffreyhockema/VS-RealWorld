using System;
using System.Collections.Generic;
using System.IO;

namespace RealWorld.Terrain
{
    /// <summary>
    /// Mapped waterfalls and rapids (water-points.rwp, docs/FORMAT.md) in block coordinates, bucketed every 64 blocks.
    /// The terrain pass turns the water near them into white water.
    /// </summary>
    public sealed class WaterPoints
    {
        const int Bucket = 64;
        /// <summary>The kinds as this reader numbers them (the file's own numbering is mapped by name from its header).</summary>
        public const byte KindWaterfall = 0, KindRapids = 1, KindOther = 255;
        /// <summary>How far (blocks) from a point its water is white water.</summary>
        public const double Reach = 8;
        /// <summary>How far (blocks, up and down the stream) a mapped waterfall gathers the stream's fall into one step.</summary>
        public const double FallReach = 15;
        const double Margin = FallReach + 1;

        readonly List<float> px = new List<float>(), pz = new List<float>();
        readonly List<byte> kinds = new List<byte>();
        readonly Dictionary<long, List<int>> buckets = new Dictionary<long, List<int>>();
        public int Count => px.Count;

        /// <summary>A fingerprint of the points as loaded (for /rw data).</summary>
        public ulong Fingerprint()
        {
            ulong h = DataFile.HashSeed;
            DataFile.Hash(ref h, px.ToArray()); DataFile.Hash(ref h, pz.ToArray()); DataFile.Hash(ref h, kinds.ToArray());
            return h;
        }

        static long Key(int bxi, int bzi) => ((long)bxi << 32) ^ (uint)bzi;

        /// <summary>The points of the data folders: each one's per-cell .rwp files, or else its water-points.rwp, keeping the points
        /// its folder owns (docs/FORMAT.md "Regions"); null when none has any.</summary>
        public static WaterPoints Load(Data.DataRegions regions, TerrainModel model, Action<string> log)
        {
            string dir = regions.Root;
            var w = new WaterPoints();
            try
            {
                using var rd = FeatureSet.Open(regions, "water-points.rwp", ".rwp", "RWP1", 24, log);
                if (rd == null) return null;
                var header = rd.Header;
                // the header names the kinds by index ("waterfall", "rapids"); without the list, the documented order
                var kindNames = (header["kinds"] as Newtonsoft.Json.Linq.JArray)?.ToObject<string[]>() ?? new[] { "waterfall", "rapids" };
                var kindMap = new byte[256];
                for (int k = 0; k < 256; k++)
                {
                    string kn = k < kindNames.Length ? kindNames[k] : null;
                    kindMap[k] = kn == "waterfall" ? KindWaterfall : kn == "rapids" ? KindRapids : KindOther;
                }
                double radius = model.P.RadiusKm * 1000;
                while (rd.Next())
                {
                    var br = rd.R;
                    byte kind = kindMap[br.ReadByte()];
                    br.ReadByte(); br.ReadUInt16();
                    double lat = br.ReadDouble(), lon = br.ReadDouble();
                    br.ReadSingle();
                    if (!regions.Owns(rd.Folder, lat, lon)) continue;
                    model.ToBlock(lat, lon, out double x, out double z);
                    if (model.DistanceFromCenter(x, z) >= radius) continue;
                    int i = w.px.Count;
                    w.px.Add((float)x); w.pz.Add((float)z); w.kinds.Add(kind);
                    for (int bxi = (int)Math.Floor((x - Margin) / Bucket); bxi <= (int)Math.Floor((x + Margin) / Bucket); bxi++)
                        for (int bzi = (int)Math.Floor((z - Margin) / Bucket); bzi <= (int)Math.Floor((z + Margin) / Bucket); bzi++)
                        {
                            long k = Key(bxi, bzi);
                            if (!w.buckets.TryGetValue(k, out var list)) w.buckets[k] = list = new List<int>();
                            list.Add(i);
                        }
                }
                log?.Invoke($"Real World: {w.Count} mapped waterfalls and rapids in this world, from {rd.Describe}");
                return w;
            }
            catch (Exception e)
            {
                log?.Invoke($"Real World: could not read the waterfalls and rapids in {dir}: {e.Message}; no mapped waterfalls or rapids");
                return null;
            }
        }

        /// <summary>The points whose reach may touch a rectangle.</summary>
        public void Candidates(int x0, int z0, int x1, int z1, List<int> into)
        {
            into.Clear();
            for (int bxi = (int)Math.Floor((double)x0 / Bucket); bxi <= (int)Math.Floor((double)x1 / Bucket); bxi++)
                for (int bzi = (int)Math.Floor((double)z0 / Bucket); bzi <= (int)Math.Floor((double)z1 / Bucket); bzi++)
                    if (buckets.TryGetValue(Key(bxi, bzi), out var list))
                        foreach (int i in list)
                            if (!into.Contains(i)) into.Add(i);
        }

        /// <summary>Whether a point is within <see cref="Reach"/> of one of the candidates.</summary>
        public bool Near(double x, double z, List<int> candidates)
        {
            foreach (int i in candidates)
            {
                double dx = px[i] - x, dz = pz[i] - z;
                if (dx * dx + dz * dz <= Reach * Reach) return true;
            }
            return false;
        }
    
        /// <summary>The nearest mapped waterfall within <see cref="FallReach"/> of a point.</summary>
        public bool NearestFall(double x, double z, out double fx, out double fz)
        {
            fx = fz = 0;
            if (!buckets.TryGetValue(Key((int)Math.Floor(x / Bucket), (int)Math.Floor(z / Bucket)), out var list)) return false;
            double best = FallReach * FallReach;
            bool found = false;
            foreach (int i in list)
            {
                if (kinds[i] != KindWaterfall) continue;
                double dx = px[i] - x, dz = pz[i] - z, d2 = dx * dx + dz * dz;
                if (d2 <= best) { best = d2; fx = px[i]; fz = pz[i]; found = true; }
            }
            return found;
        }
    }
}
