using System;
using System.Collections.Generic;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Server;

namespace RealWorld.Terrain
{
    /// <summary>
    /// Outlines of the lakes that are dry most of the year (NHD waterbodies of FCode 39001, intermittent; the list is
    /// config/ephemeral-lakes.json, made by tools/baker/ephemeral_lakes.py). The baked data lays every lake 1 to 10 m deep, so
    /// Soda Lake, an alkali flat, came out a deep lake. Inside an outline <see cref="TerrainModel.ColumnAt"/> puts the bed at the
    /// lake's surface (dry) or one block under it (shallow, for the real shallow lakes), and the vegetation map turns the water
    /// class into playa. No re-bake (docs/VEGETATION.md "Ephemeral lakes").
    /// </summary>
    public sealed class EphemeralLakes
    {
        public const string AssetPath = "config/ephemeral-lakes.json";

        sealed class Lake
        {
            public string Name;
            public bool Shallow;
            public double MinLat, MaxLat, MinLon, MaxLon;
            public double[][] Rings;   // lon, lat pairs flattened: x0, y0, x1, y1...
        }

        readonly List<Lake> lakes = new List<Lake>();
        public int Count => lakes.Count;

        public static EphemeralLakes Load(ICoreServerAPI api, Action<string> log)
        {
            try
            {
                var asset = api.Assets.TryGet(new Vintagestory.API.Common.AssetLocation("realworld", AssetPath));
                if (asset == null) return null;
                return Parse(JObject.Parse(asset.ToText()), log);
            }
            catch (Exception e)
            {
                log?.Invoke("Real World: config/ephemeral-lakes.json could not be read (" + e.Message + "); lakes keep their baked depth.");
                return null;
            }
        }

        public static EphemeralLakes Parse(JObject root, Action<string> log = null)
        {
            var t = new EphemeralLakes();
            foreach (var j in root["lakes"] as JArray ?? new JArray())
            {
                var l = new Lake { Name = (string)j["name"], Shallow = (string)j["mode"] == "shallow", MinLat = 90, MinLon = 360, MaxLat = -90, MaxLon = -360 };
                var rings = new List<double[]>();
                foreach (var r in (JArray)j["rings"])
                {
                    var pts = new double[((JArray)r).Count * 2];
                    int i = 0;
                    foreach (var p in (JArray)r)
                    {
                        double lon = (double)p[0], lat = (double)p[1];
                        pts[i++] = lon; pts[i++] = lat;
                        l.MinLon = Math.Min(l.MinLon, lon); l.MaxLon = Math.Max(l.MaxLon, lon);
                        l.MinLat = Math.Min(l.MinLat, lat); l.MaxLat = Math.Max(l.MaxLat, lat);
                    }
                    rings.Add(pts);
                }
                l.Rings = rings.ToArray();
                t.lakes.Add(l);
            }
            log?.Invoke($"Real World: {t.lakes.Count} ephemeral lakes (dry beds or one block of water).");
            return t;
        }

        /// <summary>Whether a point lies inside an ephemeral lake's outline; <paramref name="shallow"/> says it keeps a block of water.</summary>
        public bool At(double lat, double lon, out bool shallow)
        {
            shallow = false;
            foreach (var l in lakes)
            {
                if (lat < l.MinLat || lat > l.MaxLat || lon < l.MinLon || lon > l.MaxLon) continue;
                foreach (var ring in l.Rings)
                {
                    if (!Inside(ring, lon, lat)) continue;
                    shallow = l.Shallow;
                    return true;
                }
            }
            return false;
        }

        static bool Inside(double[] ring, double x, double y)
        {
            bool inside = false;
            int n = ring.Length / 2;
            for (int i = 0, j = n - 1; i < n; j = i++)
            {
                double xi = ring[2 * i], yi = ring[2 * i + 1], xj = ring[2 * j], yj = ring[2 * j + 1];
                if ((yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
            }
            return inside;
        }
    }
}
