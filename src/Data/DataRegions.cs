using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using Newtonsoft.Json.Linq;
using RealWorld.Terrain;

namespace RealWorld.Data
{
    /// <summary>
    /// The data folders of a game and which of them owns a place (docs/FORMAT.md "Regions"). The data root
    /// (<c>ModData/realworld/cells/</c>) is a folder of its own when it has a coverage.json (a bake of one's own, or the
    /// layout before regions), and so is each subfolder <c>cells/&lt;region id&gt;/</c> with a coverage.json; the root
    /// comes first, then the subfolders by name. Every reader of per-place data (cells, vegetation, climate and the rest)
    /// asks <see cref="Owner"/> which folder to take a place from; the feature files keep what their folder owns.
    /// <para>With one folder, <see cref="Owner"/> is a constant 0: nothing is looked up. With several, a 1° cell that only one
    /// folder has a <c>.rwc</c> for is answered from a per-cell cache (an array read); only a cell several folders have reads
    /// the ownership files (<c>.rwa</c>, 3,600 samples per degree) at the place itself. Safe to call from any thread.</para>
    /// </summary>
    public sealed class DataRegions : IDisposable
    {
        public sealed class Folder
        {
            /// <summary>The folder's own name under the root, or null for the root itself.</summary>
            public string Name;
            public string Dir;
            /// <summary>The folder's coverage.json (null for a folder without one, which only the fallback root can be).</summary>
            public JObject Coverage;
            /// <summary>Whether coverage.json has an ownership entry (<c>.rwa</c> files and the list of cells owned throughout).</summary>
            public bool HasOwnership;
            public HashSet<string> AllOwned = new HashSet<string>();
            /// <summary>The folder's ownership files, or null when it has none.</summary>
            internal VegetationMap Rwa;
            /// <summary>What to call it in messages and /rw column.</summary>
            public string Label => Name ?? "own bake";
        }

        const long Known = 1L << 62;
        const int MaxFolders = 30;

        public readonly string Root;
        public readonly IReadOnlyList<Folder> Folders;
        readonly Folder[] folders;
        readonly Action<string> log;
        /// <summary>Per 1° cell (row from the north pole × 360 + column from 180° W; none while a single folder): the folders
        /// that have a <c>.rwc</c> for it (bits 0 to 29), those among them that own it throughout (bits 32 to 61) and the
        /// <see cref="Known"/> bit, so 0 means "not looked at yet".</summary>
        readonly long[] cellInfo;

        public bool Single => folders.Length == 1;
        public int Count => folders.Length;

        DataRegions(string root, List<Folder> list, Action<string> log)
        {
            Root = root;
            folders = list.ToArray();
            Folders = folders;
            this.log = log;
            if (folders.Length > 1) cellInfo = new long[180 * 360];
        }

        /// <summary>A world's choice of release for one region (its data pins, saved with the world): the release's data version
        /// and address. A new release of a state installs beside the old one (<c>cells/&lt;region id&gt;@&lt;data version&gt;/</c>),
        /// and each world keeps reading the one it was made with, so its new chunks meet its old ones without a seam.</summary>
        public sealed class Pin
        {
            public string DataVersion;
            public string BaseUrl;
        }

        /// <summary>A region folder under the data root, known from its coverage.json alone.</summary>
        public sealed class Candidate
        {
            public string Name, Dir, RegionId, DataVersion, BaseUrl;
        }

        static string NormalizeUrl(string url) => string.IsNullOrWhiteSpace(url) ? null : url.Trim().TrimEnd('/') + "/";

        /// <summary>The subfolders of a data root whose coverage.json has a "region" or "release" entry (names starting with "."
        /// are not data), by name.</summary>
        public static List<Candidate> Candidates(string root, Action<string> log)
        {
            var list = new List<Candidate>();
            if (!Directory.Exists(root)) return list;
            var subs = Directory.GetDirectories(root).Select(Path.GetFileName).Where(n => !n.StartsWith('.')).ToList();
            subs.Sort(StringComparer.Ordinal);
            foreach (var n in subs)
            {
                string d = Path.Combine(root, n), path = Path.Combine(d, "coverage.json");
                if (!File.Exists(path)) continue;
                JObject cov;
                try { cov = JObject.Parse(File.ReadAllText(path)); }
                catch (Exception e) { log?.Invoke($"Real World: could not read {path}: {e.Message}"); continue; }
                // a region (or a release's own folder), not a stray bake or backup that happens to sit under cells/
                if (cov["region"] == null && cov["release"] == null)
                {
                    log?.Invoke($"Real World: ignoring the folder {d}: its coverage.json has no \"region\" or \"release\" entry, so it is not a region (a backup or a bake of your own belongs in the cells folder itself).");
                    continue;
                }
                list.Add(new Candidate
                {
                    Name = n, Dir = d, RegionId = (string)cov["region"]?["id"],
                    DataVersion = (string)cov["release"]?["dataVersion"], BaseUrl = NormalizeUrl((string)cov["release"]?["baseUrl"]),
                });
            }
            return list;
        }

        /// <summary>
        /// The folder a world reads for each region, where several releases of one region are installed side by side. A pinned
        /// region: the folder of the pinned data version, or none when it is not installed (never another release's cells: their
        /// edges would not meet the chunks made from the pinned one). A region not pinned yet: with <paramref name="preferOldest"/>
        /// (a world made before data pins existed) the folder named by the region id alone, where every older version of the mod
        /// installed; otherwise the folder from one of <paramref name="currentUrls"/> (the releases the server is set to download),
        /// then the one named by the region id, then the first by name. A folder without a region id is always read.
        /// </summary>
        public static List<Candidate> Choose(List<Candidate> all, IReadOnlyDictionary<string, Pin> pins, ICollection<string> currentUrls, bool preferOldest)
        {
            var current = new HashSet<string>((currentUrls ?? Array.Empty<string>()).Select(NormalizeUrl).Where(u => u != null), StringComparer.Ordinal);
            var chosen = new List<Candidate>();
            foreach (var group in all.GroupBy(c => c.RegionId ?? "\0" + c.Name))
            {
                var g = group.ToList();
                var first = g[0];
                if (first.RegionId == null) { chosen.AddRange(g); continue; }
                Candidate pick;
                if (pins != null && pins.TryGetValue(first.RegionId, out var pin) && pin?.DataVersion != null)
                    pick = g.FirstOrDefault(c => c.DataVersion == pin.DataVersion);
                else
                {
                    var legacy = g.FirstOrDefault(c => c.Name == c.RegionId);
                    var fromCurrent = g.FirstOrDefault(c => c.BaseUrl != null && current.Contains(c.BaseUrl));
                    pick = preferOldest ? legacy ?? fromCurrent ?? first : fromCurrent ?? legacy ?? first;
                }
                if (pick != null) chosen.Add(pick);
            }
            return chosen.OrderBy(c => c.Name, StringComparer.Ordinal).ToList();
        }

        /// <summary>The pins a world keeps: its own (<paramref name="pins"/>, kept as they are), and for each region not pinned yet
        /// the release of the folder <see cref="Choose"/> picks for it. True when a pin was added.</summary>
        public static bool PinChosen(string root, Dictionary<string, Pin> pins, ICollection<string> currentUrls, bool preferOldest, Action<string> log)
        {
            bool added = false;
            foreach (var c in Choose(Candidates(root, null), pins, currentUrls, preferOldest))
            {
                if (c.RegionId == null || c.DataVersion == null || pins.ContainsKey(c.RegionId)) continue;
                pins[c.RegionId] = new Pin { DataVersion = c.DataVersion, BaseUrl = c.BaseUrl };
                added = true;
                log?.Invoke($"Real World: this world reads {c.RegionId} from release {c.DataVersion} (cells/{c.Name}) from now on.");
            }
            return added;
        }

        /// <summary>The folders under a data root: the root itself when it has a coverage.json, then each subfolder whose coverage.json has a "region" or "release" entry
        /// (names starting with "." are not data), one per region by the world's data pins (<see cref="Choose"/>). With none of them, the root alone, as it was before regions: its files are
        /// read, and the missing coverage.json is reported by the callers.</summary>
        public static DataRegions Discover(string root, Action<string> log, IReadOnlyDictionary<string, Pin> pins = null, ICollection<string> currentUrls = null)
        {
            var list = new List<Folder>();
            if (Directory.Exists(root))
            {
                if (File.Exists(Path.Combine(root, "coverage.json"))) list.Add(MakeFolder(null, root, log));
                var all = Candidates(root, log);
                var chosen = Choose(all, pins, currentUrls, preferOldest: false);
                foreach (var c in all.Except(chosen))
                    log?.Invoke($"Real World: not reading {c.Dir} (release {c.DataVersion ?? "?"}): this world reads {c.RegionId} from another release.");
                foreach (var c in chosen)
                {
                    if (list.Count >= MaxFolders) break;
                    list.Add(MakeFolder(c.Name, c.Dir, log));
                }
            }
            if (list.Count == 0) list.Add(new Folder { Dir = root });
            var r = new DataRegions(root, list, log);
            if (list.Count > 1)
                log?.Invoke("Real World: data folders: " + string.Join(", ", list.Select(f => f.Label + (f.HasOwnership ? "" : " (no ownership data: counts as 128)"))));
            return r;
        }

        static Folder MakeFolder(string name, string dir, Action<string> log)
        {
            var f = new Folder { Name = name, Dir = dir };
            string path = Path.Combine(dir, "coverage.json");
            try
            {
                f.Coverage = JObject.Parse(File.ReadAllText(path));
                if (f.Coverage["ownership"] is JObject own)
                {
                    f.HasOwnership = true;
                    if (own["allOwned"] is JArray all)
                        foreach (var t in all) f.AllOwned.Add(((string)t ?? "").ToLowerInvariant());
                    f.Rwa = VegetationMap.LoadOwnership(dir, log);
                }
            }
            catch (Exception e)
            {
                log?.Invoke($"Real World: could not read {path}: {e.Message}");
            }
            return f;
        }

        /// <summary>The folder's label for folder <paramref name="index"/> (as /rw column prints it).</summary>
        public string LabelOf(int index) => (uint)index < (uint)folders.Length ? folders[index].Label : "none";

        /// <summary>The index of the folder that owns a place: the one with the highest ownership value among those with a
        /// <c>.rwc</c> for the place's cell (a tie goes to the earlier folder). 0 where no folder has the cell.</summary>
        public int Owner(double lat, double lon)
        {
            if (cellInfo == null) return 0;
            double r = 90 - lat;
            if (!(r >= 0 && r < 180)) return 0;
            double c = lon + 180;
            if (!(c > -1e9 && c < 1e9)) return 0;
            c -= Math.Floor(c / 360) * 360;
            int cr = (int)r, cc = Math.Clamp((int)c, 0, 359);
            long info = cellInfo[cr * 360 + cc];
            if (info == 0) info = Look(cr, cc);
            int have = (int)(info & 0x3FFFFFFF);
            if ((have & (have - 1)) == 0) return have == 0 ? 0 : System.Numerics.BitOperations.TrailingZeroCount(have);
            int all = (int)((info >> 32) & 0x3FFFFFFF);
            int best = -1, bestValue = -1;
            for (int f = 0; f < folders.Length; f++)
            {
                if ((have >> f & 1) == 0) continue;
                int v;
                if ((all >> f & 1) != 0) v = 255;
                else if (!folders[f].HasOwnership) v = 128;
                else { var rwa = folders[f].Rwa; v = rwa == null ? 0 : rwa.ClassAtGeo(lat, lon); }
                if (v > bestValue) { bestValue = v; best = f; }
            }
            return Math.Max(best, 0);
        }

        /// <summary>Whether folder <paramref name="folder"/> owns a place (for the feature files).</summary>
        public bool Owns(int folder, double lat, double lon) => cellInfo == null || Owner(lat, lon) == folder;

        long Look(int cr, int cc)
        {
            string name = CellStore.CellName(89 - cr, cc - 180);
            long info = Known;
            for (int f = 0; f < folders.Length; f++)
            {
                if (!File.Exists(Path.Combine(folders[f].Dir, name + ".rwc"))) continue;
                info |= 1L << f;
                if (folders[f].AllOwned.Contains(name)) info |= 1L << (32 + f);
            }
            Volatile.Write(ref cellInfo[cr * 360 + cc], info);
            return info;
        }

        /// <summary>
        /// The pieces of a line a folder keeps, as inclusive vertex ranges: each run of vertices the folder owns, widened by one
        /// vertex at each end that the line has, so that the pieces of two regions meet. A piece has at least two vertices.
        /// </summary>
        public static void Pieces(bool[] owned, int n, List<(int First, int Last)> into)
        {
            into.Clear();
            int i = 0;
            while (i < n)
            {
                if (!owned[i]) { i++; continue; }
                int a = i;
                while (i < n && owned[i]) i++;
                int first = Math.Max(0, a - 1), last = Math.Min(n - 1, i);
                if (last > first) into.Add((first, last));
            }
        }

        /// <summary>
        /// The coverage of everything: the one folder's coverage.json as it is, or with several the first one's with the bounds
        /// joined, the highest <c>elevMax</c> (lowest <c>elevMin</c>), the deepest <c>openSeaDepthM</c> and every
        /// <c>lakeBathymetry</c> entry. Null when no folder has a coverage.json.
        /// </summary>
        public JObject ReadCoverage()
        {
            if (folders.Length == 1) return Reload(folders[0]);
            JObject merged = null;
            foreach (var f in folders)
            {
                var c = Reload(f);
                if (c == null) continue;
                if (merged == null) { merged = (JObject)c.DeepClone(); continue; }
                Join(merged, c, "elevMax", Math.Max);
                Join(merged, c, "elevMin", Math.Min);
                Join(merged, c, "openSeaDepthM", Math.Max);
                if (merged["bounds"] is JObject mb && c["bounds"] is JObject cb)
                {
                    Join(mb, cb, "south", Math.Min); Join(mb, cb, "west", Math.Min);
                    Join(mb, cb, "north", Math.Max); Join(mb, cb, "east", Math.Max);
                }
                else if (merged["bounds"] == null && c["bounds"] != null) merged["bounds"] = c["bounds"].DeepClone();
                if (c["lakeBathymetry"] is JArray lakes)
                {
                    if (merged["lakeBathymetry"] is JArray ml) foreach (var l in lakes) ml.Add(l.DeepClone());
                    else merged["lakeBathymetry"] = lakes.DeepClone();
                }
            }
            return merged;
        }

        /// <summary>The highest ground (m) in the named 1° cells, over every folder (each coverage.json's per-cell
        /// <c>elevMax</c>), or null when no folder has any of them.</summary>
        public double? ElevMaxIn(ICollection<string> cellNames)
        {
            double? best = null;
            foreach (var f in folders)
            {
                if (!(Reload(f)?["cells"] is JArray cells)) continue;
                foreach (var c in cells)
                {
                    string name = (string)c["name"];
                    double? e = (double?)c["elevMax"];
                    if (name == null || e == null || !cellNames.Contains(name)) continue;
                    best = best == null ? e : Math.Max(best.Value, e.Value);
                }
            }
            return best;
        }

        static void Join(JObject into, JObject from, string key, Func<double, double, double> pick)
        {
            double? b = (double?)from[key];
            if (b == null) return;
            double? a = (double?)into[key];
            into[key] = a == null ? b : pick(a.Value, b.Value);
        }

        JObject Reload(Folder f)
        {
            string path = Path.Combine(f.Dir, "coverage.json");
            if (!File.Exists(path)) return null;
            try { return JObject.Parse(File.ReadAllText(path)); }
            catch (Exception e)
            {
                log?.Invoke($"Real World: could not read {path}: {e.Message}");
                return null;
            }
        }

        public void Dispose()
        {
            foreach (var f in folders) { f.Rwa?.Dispose(); f.Rwa = null; }
        }
    }
}
