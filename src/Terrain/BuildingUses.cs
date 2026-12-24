using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;

namespace RealWorld.Terrain
{
    /// <summary>
    /// What some buildings were: petrol stations, supermarkets, schools and so on (docs/FORMAT.md "Building uses"). The footprints
    /// only have seven classes; these files, one per state, shipped with the mod, hold a point inside each building whose use
    /// OpenStreetMap knows. A point is looked up by the footprint it lies in, so the files fit any bake of the footprints.
    /// </summary>
    public sealed class BuildingUses
    {
        public const string FolderPath = "config/uses/";
        /// <summary>The uses, by bit. A file names its own, so its order may differ and names we do not know are left out.</summary>
        public static readonly string[] Names = { "fuel", "supermarket", "convenience", "pharmacy", "hardware", "gunshop", "outdoor", "carrepair",
            "garage", "police", "firestation", "hospital", "school", "library", "church", "military" };

        /// <summary>One file's points in one 1° cell, by rising latitude.</summary>
        sealed class Cell { public double Units; public int[] Lat, Lon, Uses; }

        readonly Dictionary<long, List<Cell>> cells = new();
        public int Count { get; private set; }

        public static BuildingUses Load(ICoreAPI api)
        {
            var uses = new BuildingUses();
            foreach (var asset in api.Assets.GetMany(FolderPath).Where(a => a.Location.Path.EndsWith(".rwu", StringComparison.Ordinal)).OrderBy(a => a.Location.ToString(), StringComparer.Ordinal))
            {
                try { uses.Add(asset.Data); }
                catch (Exception e) { api.Logger.Warning("Real World: {0} could not be read ({1}); the uses of its buildings are not known.", asset.Location, e.Message); }
            }
            api.Logger.Notification("Real World: the uses of {0} buildings are known (© OpenStreetMap contributors, ODbL 1.0).", uses.Count);
            return uses;
        }

        /// <summary>Adds a file's points; nothing of a damaged file is kept.</summary>
        public void Add(byte[] file)
        {
            using var br = new BinaryReader(new MemoryStream(file));
            if (Encoding.ASCII.GetString(br.ReadBytes(4)) != "RWU1") throw new InvalidDataException("not a building uses file");
            int length = br.ReadInt32();
            if (length <= 0 || length > file.Length - 8) throw new InvalidDataException("its header is damaged");
            var head = JObject.Parse(Encoding.UTF8.GetString(br.ReadBytes(length)));
            if ((int?)head["format"] != 1) throw new InvalidDataException($"format {head["format"]} is not one this version reads");
            double units = (double)head["units"];
            var bits = head["kinds"].Select(k => { int at = Array.IndexOf(Names, (string)k); return at < 0 ? 0 : 1 << at; }).ToArray();
            int total = (int)head["count"], left = total;
            var read = new List<(long key, Cell cell)>();
            using var z = new BinaryReader(new BufferedStream(new ZLibStream(br.BaseStream, CompressionMode.Decompress), 1 << 16));
            while (left > 0)
            {
                int lat0 = z.ReadSByte(), lon0 = z.ReadInt16();
                uint claimed = z.ReadUInt32();
                if (claimed > left) throw new InvalidDataException("a cell holds more buildings than the whole file");
                int n = (int)claimed, lat = 0;
                var c = new Cell { Units = units, Lat = new int[n], Lon = new int[n], Uses = new int[n] };
                for (int i = 0; i < n; i++) c.Lat[i] = lat += z.Read7BitEncodedInt();
                for (int i = 0; i < n; i++) c.Lon[i] = z.ReadUInt16() | z.ReadByte() << 16;
                for (int i = 0; i < n; i++)
                {
                    int raw = z.Read7BitEncodedInt();
                    for (int k = 0; k < bits.Length; k++) if ((raw >> k & 1) != 0) c.Uses[i] |= bits[k];
                }
                read.Add((CellFiles.Key(lat0, lon0), c));
                left -= n;
            }
            foreach (var (key, c) in read)
            {
                if (!cells.TryGetValue(key, out var list)) cells[key] = list = new List<Cell>();
                list.Add(c);
            }
            Count += total;
        }

        /// <summary>The uses (bits of <see cref="Names"/>) of the points in a box of latitude and longitude that <paramref name="inside"/>
        /// accepts, given their latitude and longitude.</summary>
        public int Of(double latA, double lonA, double latB, double lonB, System.Func<double, double, bool> inside)
        {
            int found = 0;
            for (int la = (int)Math.Floor(latA); la <= (int)Math.Floor(latB); la++)
                for (int lo = (int)Math.Floor(lonA); lo <= (int)Math.Floor(lonB); lo++)
                {
                    if (!cells.TryGetValue(CellFiles.Key(la, lo), out var list)) continue;
                    foreach (var c in list)
                    {
                        // a point is the middle of its square of the grid
                        int from = (int)Math.Ceiling(Math.Max(0, latA - la) * c.Units - 0.5);
                        int i = Array.BinarySearch(c.Lat, from);
                        if (i < 0) i = ~i;
                        while (i > 0 && c.Lat[i - 1] >= from) i--;
                        for (; i < c.Lat.Length; i++)
                        {
                            double lat = la + (c.Lat[i] + 0.5) / c.Units;
                            if (lat > latB) break;
                            double lon = lo + (c.Lon[i] + 0.5) / c.Units;
                            if (lon >= lonA && lon <= lonB && (c.Uses[i] & ~found) != 0 && inside(lat, lon)) found |= c.Uses[i];
                        }
                    }
                }
            return found;
        }

        /// <summary>What a footprint was, as bits of <see cref="Names"/>; 0 when not known, as for most.</summary>
        public int Of(BuildingLines b, Bldg i, TerrainModel model)
        {
            if (Count == 0) return 0;
            b.Box(i, out float x0, out float z0, out float x1, out float z1);
            double latA = 90, latB = -90, lonA = 180, lonB = -180;
            for (int k = 0; k < 4; k++)
            {
                // the map's north is not quite the world's, so the box of the four corners, and a little to spare
                model.ToGeo((k & 1) == 0 ? x0 : x1, (k & 2) == 0 ? z0 : z1, out double lat, out double lon);
                latA = Math.Min(latA, lat); latB = Math.Max(latB, lat); lonA = Math.Min(lonA, lon); lonB = Math.Max(lonB, lon);
            }
            const double spare = 1e-5;
            return Of(latA - spare, lonA - spare, latB + spare, lonB + spare, (lat, lon) =>
            {
                model.ToBlock(lat, lon, out double x, out double z);
                return b.Inside(i, x, z);
            });
        }

        /// <summary>The names of a set of uses.</summary>
        public static IEnumerable<string> NamesOf(int uses) => Names.Where((_, k) => (uses >> k & 1) != 0);
    }
}
