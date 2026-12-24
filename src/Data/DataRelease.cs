using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using RealWorld.Geo;

namespace RealWorld.Data
{
    /// <summary>Real World's server settings (ModConfig/realworld.json).</summary>
    public sealed class DataConfig
    {
        /// <summary>A data release: the address of the folder that holds manifest.json and one archive per 1° cell
        /// (tools/release/package_data.py makes them). Ends with a slash. The one-release setting: it is used together
        /// with <see cref="DataBaseUrls"/>. Blank (the default) with an empty list: the published releases,
        /// <see cref="DataRelease.DefaultBaseUrls"/>.</summary>
        public string DataBaseUrl = "";
        /// <summary>Several data releases, one address each, for example one per state (Oregon, Washington). A release whose
        /// manifest names a region installs into <c>cells/&lt;region id&gt;/</c> with its own coverage.json; a release
        /// without a region installs into <c>cells/</c> itself. A world downloads from each release the cells under its map.</summary>
        public List<string> DataBaseUrls = new List<string>();
        /// <summary>Download the cells a Real World world needs when it starts. Off: only <c>/rw data fetch</c> downloads.</summary>
        public bool AutoDownload = true;
        /// <summary>Tries per file before a cell is given up for this start (a partial download is resumed where the server allows it).</summary>
        public int Attempts = 4;
        /// <summary>Seconds without a byte from the server before an attempt is given up.</summary>
        public int TimeoutSeconds = 60;
        /// <summary>Memory (MB) the streams, roads and building footprints around the players may use. They are read from the
        /// map's cells as chunks are made and the least recently used are dropped past this; a bigger number only saves
        /// reading cells again. Several players far apart each need their own cells (about 30 to 90 MB each).</summary>
        public int FeatureCacheMb = 1536;
        /// <summary>The most (MB) a world's start downloads by itself. A start that would need more does not download: it says
        /// how much is needed (in the log and to the players who join) and <c>/rw data fetch</c> does it on purpose. 0 = no
        /// limit (the default). Per data release; the full 610 km Oregon world is about 4,500 MB.</summary>
        public int MaxAutoDownloadMB = 0;
        /// <summary>How many 1/6 degree map tiles are kept in memory (about 0.6 MB each, so 256 are about 150 MB). Lower it
        /// (64 to 128) on a small PC: tiles are read again from disk when they are needed after being dropped. Takes effect
        /// at the next start. Range 16 to 4096.</summary>
        public int CacheTiles = 256;
    }

    /// <summary>
    /// The baked data as releases (docs/PLAN.md "Data distribution"): each a manifest and one zip per 1° cell with all of
    /// that cell's files, at an address of <see cref="DataConfig.DataBaseUrl"/> or <see cref="DataConfig.DataBaseUrls"/>.
    /// The server (or single player) works out the cells under the world's map and, for each release, downloads the ones
    /// that are missing, checks each archive and each file in it against the manifest's SHA-256, and moves them into the
    /// release's folder: <c>cells/&lt;region id&gt;/</c> for a release with a region (several can be installed side by side;
    /// the reading side takes each place from the region that owns it), the cells folder itself for one without. coverage.json
    /// in that folder then lists what is installed. Clients download nothing. A folder with a bake of one's own (a
    /// coverage.json the baker wrote, without a "release" entry) is never touched, and a cell is only listed as installed
    /// once all of its files are in place, so an interrupted download leaves nothing half there: the next start resumes it.
    /// </summary>
    public sealed class DataRelease
    {
        /// <summary>The published releases (github.com/jeffreyhockema/VS-RealWorld-Data, one per state), used when
        /// ModConfig/realworld.json names none. A world downloads from each only the cells under its map. The v1 releases of
        /// Oregon, Washington and California (2026-12-16) stay published: worlds made with them are pinned to them and keep
        /// downloading from them (<see cref="Pins"/>).</summary>
        public static readonly string[] DefaultBaseUrls =
        {
            "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-or-v2/",
            "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-wa-v2/",
            "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-ca-v2/",
            "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-nv-v1/",
            "https://github.com/jeffreyhockema/VS-RealWorld-Data/releases/download/data-us-id-v1/",
        };
        /// <summary>The address configs written before the releases existed carry ("TODO-owner"): treated as not set.</summary>
        public static bool IsPlaceholder(string url) => url == null || url.Contains("TODO-owner", StringComparison.Ordinal);

        /// <summary>The manifest version this reader understands (docs/FORMAT.md "Data release").</summary>
        public const int ManifestVersion = 1;
        public const string ManifestName = "manifest.json", CachedManifestName = "release-manifest.json", StagingName = ".download";
        /// <summary>How far past the world's map (m) cells still count as needed: any read near the map's edge stays inside.</summary>
        public const double MarginM = 4000;

        readonly string root;
        readonly DataConfig cfg;
        readonly Action<string> info, warn, error;
        readonly List<Source> sources = new List<Source>();
        static readonly object busy = new object();
        readonly object problemLock = new object();

        /// <summary>Asked four times a second while a download runs: true (the server is stopping; in single player, Cancel on the
        /// loading screen) ends it at once, waits included. What was fetched stays on disk and the next start goes on from there.</summary>
        public Func<bool> Stopping { get; set; }
        /// <summary>The last <see cref="Ensure"/> was ended by <see cref="Stopping"/>.</summary>
        public bool Stopped => stop.IsCancellationRequested;
        readonly CancellationTokenSource stop = new CancellationTokenSource();

        void Pause(int ms)
        {
            if (stop.Token.WaitHandle.WaitOne(ms)) throw new OperationCanceledException(stop.Token);
        }
        readonly List<string> problems = new List<string>();
        readonly List<string> summaries = new List<string>();

        /// <summary>What went wrong in the last <see cref="Ensure"/>, in words for players (empty when nothing did). A copy:
        /// the download runs on its own thread (/rw data fetch) while the main thread reads this.</summary>
        public List<string> Problems { get { lock (problemLock) return new List<string>(problems); } }
        /// <summary>One line on what the last <see cref="Ensure"/> downloaded (null when it downloaded nothing).</summary>
        public string Summary { get { lock (problemLock) return summaries.Count == 0 ? null : string.Join(" ", summaries); } }

        /// <summary>
        /// Short lines for the player while a download runs, besides the log: the single-player loading screen shows only the
        /// server's story events (and errors), so without these it stays on its first line ("It begins...") for the whole
        /// download. That screen stops updating past 10 000 characters, so few lines: one per tenth of the download, one at
        /// most every 30 s in between, and no more than <see cref="StoryLineCap"/> in all.
        /// </summary>
        public Action<string> Story { get; set; }
        const int StoryLineCap = 20;
        int storyLines;
        DateTime storyLast;

        void Tell(string line, bool always = false)
        {
            if (Story == null) return;
            var now = DateTime.UtcNow;
            if (!always && storyLines >= StoryLineCap) return;
            storyLines++;
            storyLast = now;
            try { Story(line); } catch (Exception) { }
        }

        // the player's progress over the whole download (every release this world needs): its bytes, those of the releases done
        // before the one downloading, its start, bytes fetched since then (for the rate), the next tenth to tell
        long storyTotal, storyBase, storyBytes;
        DateTime storyT0;
        int storyNextPct;
        bool storyDone;

        /// <summary>Tells the player how far the download is, at each tenth and at most every 30 s in between (the latter
        /// under <see cref="StoryLineCap"/>). <paramref name="sourceBytes"/>: bytes done of the release downloading.</summary>
        void StoryProgress(long sourceBytes, int read)
        {
            storyBytes += read;
            if (Story == null || storyTotal <= 0 || storyDone) return;
            long doneBytes = storyBase + sourceBytes;
            var now = DateTime.UtcNow;
            int pct = (int)Math.Min(100, 100 * doneBytes / storyTotal);
            if (pct >= 100)
            {
                storyDone = true;
                Tell("Map data downloaded; checking and unpacking it...", always: true);
                return;
            }
            bool tenth = pct >= storyNextPct;
            if (!tenth && (now - storyLast).TotalSeconds < 30) return;
            if (tenth) storyNextPct = pct / 10 * 10 + 10;
            double secs = (now - storyT0).TotalSeconds;
            string tail = "";
            if (secs >= 2 && storyBytes > 0)
            {
                double rate = storyBytes / secs;
                tail = $", {Mb((long)rate)}/s, about {Duration((storyTotal - doneBytes) / rate)} left";
            }
            Tell($"Map data progress: {pct}% ({Size(doneBytes)} of {Size(storyTotal)}{tail})", always: tenth);
        }

        /// <summary>A size for players: GB past one, else MB.</summary>
        public static string Size(long bytes) => bytes >= 1L << 30
            ? string.Format(CultureInfo.InvariantCulture, "{0:0.0} GB", bytes / 1073741824.0) : Mb(bytes);

        static string Duration(double s) => s < 90 ? $"{Math.Max(1, (int)Math.Round(s))} s"
            : s < 5400 ? $"{(int)Math.Round(s / 60)} min" : string.Format(CultureInfo.InvariantCulture, "{0:0.0} h", s / 3600);

        public DataRelease(string cellsDir, DataConfig cfg, Action<string> info, Action<string> warn, Action<string> error)
        {
            root = cellsDir;
            this.cfg = cfg ?? new DataConfig();
            CellStore.DefaultMaxTiles = Math.Clamp(this.cfg.CacheTiles <= 0 ? 256 : this.cfg.CacheTiles, 16, 4096);
            this.info = info; this.warn = warn; this.error = error;
            foreach (var u in Urls) sources.Add(new Source(this, u));
        }

        IReadOnlyDictionary<string, DataRegions.Pin> pins = new Dictionary<string, DataRegions.Pin>();
        /// <summary>The world's data pins (<see cref="DataRegions.Pin"/>): a region pinned to a release is downloaded from that
        /// release's address only (added to the releases when the configuration no longer names it), and a configured release of
        /// the same region with another data version is left alone for this world. Set before <see cref="Ensure"/>.</summary>
        public IReadOnlyDictionary<string, DataRegions.Pin> Pins
        {
            get => pins;
            set
            {
                pins = value ?? new Dictionary<string, DataRegions.Pin>();
                foreach (var p in pins.Values)
                    if (p?.BaseUrl != null && !IsPlaceholder(p.BaseUrl) && !sources.Any(s => s.Url == Normalize(p.BaseUrl)))
                        sources.Add(new Source(this, Normalize(p.BaseUrl)));
            }
        }

        /// <summary>Whether a release (its manifest) is of a region this world reads from another release.</summary>
        bool PinnedAway(JObject manifest)
        {
            string rid = (string)(manifest?["region"] as JObject)?["id"];
            return rid != null && pins.TryGetValue(rid, out var p) && p?.DataVersion != null && p.DataVersion != (string)manifest["dataVersion"];
        }

        /// <summary>The folder a release of a region installs into: <c>cells/&lt;region id&gt;/</c> unless another release's cells
        /// are installed there, then <c>cells/&lt;region id&gt;@&lt;data version&gt;/</c> beside it.</summary>
        string RegionDir(string rid, string version)
        {
            string plain = Path.Combine(root, rid);
            var cov = ReadJson(Path.Combine(plain, "coverage.json"));
            string have = (string)cov?["release"]?["dataVersion"];
            if (have == null || have == version || InstalledNames(cov).Count == 0 || version == null || !SafeName(rid + "@" + version)) return plain;
            return Path.Combine(root, rid + "@" + version);
        }

        static string Normalize(string url) => (url ?? "").Trim().TrimEnd('/') + "/";

        /// <summary>The releases to use: <c>DataBaseUrls</c>, then <c>DataBaseUrl</c> (when set and not the old placeholder),
        /// each once, each ending with a slash. Never empty: the published releases (<see cref="DefaultBaseUrls"/>) stand in
        /// when nothing is set.</summary>
        public List<string> Urls
        {
            get
            {
                var list = new List<string>();
                foreach (var u in cfg.DataBaseUrls ?? new List<string>())
                    if (!string.IsNullOrWhiteSpace(u) && !list.Contains(Normalize(u))) list.Add(Normalize(u));
                // a blank DataBaseUrl is "not set", not the relative address "/"
                bool single = !string.IsNullOrWhiteSpace(cfg.DataBaseUrl) && !IsPlaceholder(cfg.DataBaseUrl);
                if (single && !list.Contains(Normalize(cfg.DataBaseUrl))) list.Add(Normalize(cfg.DataBaseUrl));
                if (list.Count == 0)
                    foreach (var u in DefaultBaseUrls) list.Add(Normalize(u));
                return list;
            }
        }

        // ------------------------------------------------------------ the cells a world needs

        /// <summary>
        /// The 1° cells (by name) under a world's map: the square of <paramref name="halfSizeM"/> around its centre in the
        /// world's own projection, plus <see cref="MarginM"/>. The terrain, the lines and the ruins only read inside the
        /// radius, but the climate and forest maps are written for every region of the map, so the whole square is needed
        /// for a world identical to one made with every cell installed.
        /// </summary>
        public static List<string> NeededCells(double centerLat, double centerLon, double halfSizeM)
        {
            var tm = new TransverseMercator(centerLat, centerLon);
            double h = halfSizeM + MarginM;
            // the square's outline in latitude and longitude gives the cells to try
            double s = 90, n = -90, w = 180, e = -180;
            const int edge = 64;
            for (int k = 0; k <= edge; k++)
            {
                double t = -h + 2 * h * k / edge;
                foreach (var (x, y) in new[] { (t, -h), (t, h), (-h, t), (h, t) })
                {
                    tm.Inverse(x, y, out double lat, out double lon);
                    s = Math.Min(s, lat); n = Math.Max(n, lat); w = Math.Min(w, lon); e = Math.Max(e, lon);
                }
            }
            var list = new List<string>();
            // a sample every 1/40° (under 2.8 km) inside each cell: a cell that reaches into the square by any amount has a
            // sample within 2 km of it, and the test allows that much (the margin is bigger)
            const int g = 40;
            double slack = MarginM / 2;
            for (int lat0 = (int)Math.Floor(s) - 1; lat0 <= (int)Math.Floor(n) + 1; lat0++)
            {
                if (lat0 < -90 || lat0 > 89) continue;
                for (int lon0 = (int)Math.Floor(w) - 1; lon0 <= (int)Math.Floor(e) + 1; lon0++)
                {
                    bool hit = false;
                    for (int i = 0; i <= g && !hit; i++)
                        for (int j = 0; j <= g && !hit; j++)
                        {
                            tm.Forward(lat0 + (double)i / g, lon0 + (double)j / g, out double x, out double y);
                            hit = Math.Abs(x) <= h + slack && Math.Abs(y) <= h + slack;
                        }
                    if (hit) list.Add(CellStore.CellName(lat0, ((lon0 + 180) % 360 + 360) % 360 - 180));
                }
            }
            list.Sort(StringComparer.Ordinal);
            return list;
        }

        // ------------------------------------------------------------ what is there

        /// <summary>What the data folders hold against what a world needs. The top-level lists put all folders together (a
        /// cell is installed when any folder has it; a cell a release has and its folder lacks is missing, once per release);
        /// <see cref="Folders"/> has one entry per configured release and per other data folder.</summary>
        public sealed class Status
        {
            /// <summary>A bake of one's own (coverage.json not from a release): never downloaded into.</summary>
            public bool LocalBake;
            /// <summary>No coverage.json at all.</summary>
            public bool Empty;
            public string DataVersion, InstalledFrom;
            /// <summary>For a release: its region is one this world reads from another release (its data pins), so it is left alone.</summary>
            public bool PinnedAway;
            /// <summary>For a folder: the release address behind it (null for a bake of one's own or a folder put there by hand).</summary>
            public string Url;
            /// <summary>For a folder: its path (null when a release has not been downloaded yet), and the region (id, name,
            /// state) its coverage.json or manifest names (null when none).</summary>
            public string Dir, RegionId, RegionName, RegionState;
            public List<string> Needed = new List<string>();
            /// <summary>Needed cells that are in place: name and bytes on disk.</summary>
            public List<(string Name, long Bytes)> Installed = new List<(string, long)>();
            /// <summary>Needed cells the release has and the folder lacks: name and archive bytes.</summary>
            public List<(string Name, long Bytes)> Missing = new List<(string, long)>();
            /// <summary>Needed cells the release does not have (open sea, or outside the area it covers).</summary>
            public List<string> NotInRelease = new List<string>();
            /// <summary>Needed cells not installed whose availability is unknown (no manifest at hand).</summary>
            public List<string> Unknown = new List<string>();
            public JObject Manifest;
            /// <summary>One entry per configured release and per other data folder (the same lists, for that folder alone).</summary>
            public List<Status> Folders = new List<Status>();
        }

        static JObject ReadJson(string path)
        {
            try { return File.Exists(path) ? JObject.Parse(File.ReadAllText(path)) : null; }
            catch (Exception) { return null; }
        }

        static Dictionary<string, JObject> CellsOf(JObject manifest)
        {
            var d = new Dictionary<string, JObject>(StringComparer.Ordinal);
            if (manifest?["cells"] is JArray a)
                foreach (JObject c in a.OfType<JObject>())
                    if ((string)c["name"] is string n && SafeName(n)) d[n] = c;
            return d;
        }

        static HashSet<string> InstalledNames(JObject coverage)
        {
            var set = new HashSet<string>(StringComparer.Ordinal);
            if (coverage?["release"]?["cells"] is JArray a)
                foreach (var c in a) if ((string)c is string n) set.Add(n);
            return set;
        }

        /// <summary>The region folders under the cells folder: subfolders whose name does not start with a dot.</summary>
        List<string> RegionFolders()
        {
            var list = new List<string>();
            try
            {
                if (Directory.Exists(root))
                    foreach (var d in Directory.GetDirectories(root))
                        if (!Path.GetFileName(d).StartsWith(".", StringComparison.Ordinal)) list.Add(d);
            }
            catch (Exception) { }
            list.Sort(StringComparer.Ordinal);
            return list;
        }

        public JObject ReadCoverage() => ReadJson(Path.Combine(root, "coverage.json"));

        /// <summary>The bytes of a cell's files in a folder (0: none).</summary>
        static long CellBytes(string dir, string name)
        {
            long bytes = 0;
            foreach (var f in Directory.Exists(dir) ? Directory.GetFiles(dir, name + ".*") : Array.Empty<string>())
                if (!f.EndsWith(".part", StringComparison.Ordinal) && !f.EndsWith(".tmp", StringComparison.Ordinal)) bytes += new FileInfo(f).Length;
            return bytes;
        }

        /// <summary>Whether a data folder (the root or a region folder) has files for every cell.</summary>
        bool AllHaveFiles(List<string> needed)
        {
            var dirs = new List<string> { root };
            dirs.AddRange(RegionFolders());
            return needed.All(n => dirs.Any(d => ReadJson(Path.Combine(d, "coverage.json")) != null && CellBytes(d, n) > 0));
        }

        /// <summary>The folders against the cells a world needs, without the network (the manifests cached at the last downloads).</summary>
        public Status Check(List<string> needed)
        {
            var agg = new Status { Needed = needed };
            var rootCov = ReadCoverage();
            var shown = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            // each configured release, in its folder (or not downloaded yet)
            foreach (var s in sources)
            {
                var st = s.Check(needed);
                if (st.Dir != null) shown.Add(Path.GetFullPath(st.Dir));
                // a release of a region this world reads from another release: not this world's data
                if (st.PinnedAway) continue;
                agg.Folders.Add(st);
            }
            // a bake of one's own in the root, and folders no configured release fills (put there by hand, or by an earlier address)
            var others = new List<string>();
            if (rootCov != null && rootCov["release"] == null) others.Add(root);
            foreach (var d in RegionFolders())
            {
                if (shown.Contains(Path.GetFullPath(d))) continue;
                var c = ReadJson(Path.Combine(d, "coverage.json"));
                if (c == null) continue;
                // another release of a region this world is pinned to: not this world's data either
                string rid = (string)c["region"]?["id"], v = (string)c["release"]?["dataVersion"];
                if (rid != null && v != null && pins.TryGetValue(rid, out var pin) && pin?.DataVersion != null && pin.DataVersion != v) continue;
                others.Add(d);
            }
            foreach (var d in others)
            {
                var cov = ReadJson(Path.Combine(d, "coverage.json"));
                var st = new Status { Needed = needed, Dir = d, LocalBake = cov["release"] == null };
                st.DataVersion = (string)cov["release"]?["dataVersion"];
                st.InstalledFrom = (string)cov["release"]?["baseUrl"];
                if (cov["region"] is JObject r) { st.RegionId = (string)r["id"]; st.RegionName = (string)r["name"]; st.RegionState = (string)r["state"]; }
                foreach (var name in needed)
                {
                    long bytes = CellBytes(d, name);
                    if (bytes > 0) st.Installed.Add((name, bytes)); else st.NotInRelease.Add(name);
                }
                agg.Folders.Add(st);
            }
            agg.Empty = rootCov == null && agg.Folders.All(f => f.Dir == null || f.Empty);
            agg.LocalBake = rootCov != null && rootCov["release"] == null && RegionFolders().Count == 0;
            var first = agg.Folders.FirstOrDefault(f => f.DataVersion != null);
            agg.DataVersion = first?.DataVersion;
            agg.InstalledFrom = first?.InstalledFrom;
            agg.Manifest = agg.Folders.Select(f => f.Manifest).FirstOrDefault(m => m != null);
            var bytesOf = new Dictionary<string, long>(StringComparer.Ordinal);
            foreach (var f in agg.Folders)
                foreach (var (n, b) in f.Installed) bytesOf[n] = bytesOf.GetValueOrDefault(n) + b;
            foreach (var name in needed)
                if (bytesOf.TryGetValue(name, out long b)) agg.Installed.Add((name, b));
            foreach (var f in agg.Folders) agg.Missing.AddRange(f.Missing);
            foreach (var name in needed)
            {
                if (bytesOf.ContainsKey(name) || agg.Missing.Any(m => m.Name == name)) continue;
                if (agg.Folders.Any(f => f.Unknown.Contains(name))) agg.Unknown.Add(name);
                else agg.NotInRelease.Add(name);
            }
            return agg;
        }

        /// <summary>The highest ground a world may need room for (<see cref="HighestGround"/>) when nothing says how high it is.</summary>
        public const double HighestGround = 4500;

        /// <summary>
        /// The highest ground in the cells a world needs and lacks (<see cref="Check(List{string})"/>): by their releases'
        /// manifests, or <see cref="HighestGround"/> where those do not say or were never fetched. Null when none is missing. A
        /// bake of one's own does not count cells of unknown releases: it is the whole of its data.
        /// </summary>
        public static double? MissingElevMax(Status st)
        {
            double? best = null;
            void Add(double e) => best = best == null ? e : Math.Max(best.Value, e);
            foreach (var f in st.Folders)
            {
                if (f.Missing.Count == 0) continue;
                var cells = CellsOf(f.Manifest);
                foreach (var (name, _) in f.Missing)
                    Add(cells.TryGetValue(name, out var c) && (double?)c["elevMax"] is double e ? e : HighestGround);
            }
            if (st.Unknown.Count > 0 && !st.LocalBake && !st.Folders.Any(f => f.LocalBake)) Add(HighestGround);
            return best;
        }

        // ------------------------------------------------------------ download and install

        /// <summary>
        /// Makes sure the cells a world needs are in the folders: downloads and installs the missing ones from each release
        /// (blocking; progress goes to the log). <paramref name="automatic"/>: on a world's start, where
        /// <see cref="DataConfig.AutoDownload"/> decides; otherwise asked for (<c>/rw data fetch</c>). Problems are logged and
        /// kept in <see cref="Problems"/>; nothing already installed is changed.
        /// </summary>
        public Status Ensure(List<string> needed, bool automatic)
        {
            lock (busy)
            {
                lock (problemLock) { problems.Clear(); summaries.Clear(); }
                FileStream processLock = null;
                using var watch = Stopping == null ? null : new Timer(_ => { if (Stopping()) stop.Cancel(); }, null, 0, 250);
                try
                {
                    processLock = AcquireProcessLock();
                    EnsureLocked(needed, automatic);
                }
                catch (Exception) when (Stopped)
                {
                    info("Real World: data: the download was stopped; the next start goes on from here.");
                }
                catch (Exception e)
                {
                    Fail($"the data download stopped: {e.Message}", e.ToString());
                }
                finally { processLock?.Dispose(); }
                return Check(needed);
            }
        }

        /// <summary>
        /// One download at a time across processes too (a dedicated server and a single-player game, or two servers, on one
        /// machine share the cells folder): the lock file is held while Ensure runs, and a second process waits for it
        /// (its own Check then finds what the first one installed). Null when the folder cannot take a lock file: go on
        /// without one.
        /// </summary>
        FileStream AcquireProcessLock()
        {
            string path = Path.Combine(root, ".download.lock");
            var started = DateTime.UtcNow;
            var lastSaid = started;
            while (true)
            {
                try
                {
                    Directory.CreateDirectory(root);
                    return new FileStream(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose);
                }
                // held by another process: the lock file is there (it is deleted when its holder closes it); any other I/O
                // error (a path too long, a disk error) goes on without a lock below rather than waiting an hour for nothing
                catch (IOException) when (File.Exists(path))
                {
                    var now = DateTime.UtcNow;
                    if ((now - started).TotalMinutes > 60) throw new IOException("another Real World process has been downloading into the same folder for over an hour");
                    if ((now - lastSaid).TotalSeconds >= 30)
                    {
                        info($"Real World: data: waiting for another Real World process that is downloading into {root}.");
                        Tell("Waiting for another Real World game or server on this computer to finish downloading map data...");
                        lastSaid = now;
                    }
                    Pause(2000);
                }
                catch (Exception) { return null; }
            }
        }

        void EnsureLocked(List<string> needed, bool automatic)
        {
            Directory.CreateDirectory(root);
            var rootCov = ReadCoverage();
            bool rootLocal = rootCov != null && rootCov["release"] == null;
            if (rootLocal)
            {
                var st0 = Check(needed);
                info($"Real World: using the data baked in {root} (coverage.json is the baker's own, so nothing is downloaded into it): {st0.Installed.Count} of the {needed.Count} cells this world covers have files.");
            }
            // with a bake of one's own that has every cell, a release that is not installed is not even asked for (no network
            // is needed to run on one's own bake)
            bool localCovers = rootLocal && AllHaveFiles(needed);
            // every release first says what it lacks (manifest, checks, disk space), then all download as one: a world on a
            // state line is one download for the player, not one per state
            var ready = new List<Source>();
            foreach (var s in sources)
                if (s.Prepare(needed, automatic, localCovers)) ready.Add(s);
            if (ready.Count > 0)
            {
                long total = ready.Sum(s => s.PlanTotal);
                int parts = ready.Sum(s => s.PlanParts);
                storyTotal = total; storyBase = 0; storyBytes = 0; storyNextPct = 10; storyDone = false;
                storyT0 = DateTime.UtcNow;
                Tell($"Downloading Real World map data: {Size(total)} in {parts} part{(parts == 1 ? "" : "s")}. This only happens once for this area.", always: true);
                int done = 0, failed = 0;
                long got = 0;
                foreach (var s in ready)
                {
                    var (d, f, g) = s.Install();
                    done += d; failed += f; got += g;
                    storyBase += s.PlanTotal;
                }
                double secs = Math.Max(0.1, (DateTime.UtcNow - storyT0).TotalSeconds);
                if (done - failed > 0)
                    Tell(failed > 0 ? $"Real World map data: {done - failed} of {done} parts installed, {failed} failed (see the log)."
                        : $"Real World map data installed ({Size(got)} in {Duration(secs)}).", always: true);
            }
            foreach (var s in sources)
                if (s.Summary != null) lock (problemLock) summaries.Add(s.Summary);
            var st = Check(needed);
            if (st.Installed.Count == 0 && st.NotInRelease.Count > 0)
            {
                var m = sources.Select(s => s.LastManifest).FirstOrDefault(x => x != null);
                if (m != null || rootLocal) NoDataHere(st, m);
            }
        }

        /// <summary>None of the cells under the world's map has data: its centre is outside the area the data covers, so the
        /// world is open sea. Said to the players (they chose the centre), not only in the log.</summary>
        void NoDataHere(Status st, JObject manifest)
        {
            var b = manifest?["coverage"]?["bounds"];
            string area = "";
            if (b != null && (double?)b["south"] is double s && (double?)b["north"] is double n && (double?)b["west"] is double w && (double?)b["east"] is double e)
                area = string.Format(CultureInfo.InvariantCulture, " ({0:0.#} to {1:0.#} N, {2:0.#} to {3:0.#} E)", s, n, w, e);
            Fail($"there is no map data under this world: its centre is outside the area the data covers{area}, so the whole world is open sea. Make the world again with a centre inside that area");
        }


        /// <summary>One release (one address): the folder it installs into, what of it is there, and its download.</summary>
        sealed class Source
        {
            readonly DataRelease o;
            public readonly string Url;
            /// <summary>The folder this release installs into, once known: from the manifest cached at the last download, or
            /// from the manifest just fetched (its region id decides). Null before that.</summary>
            public string Dir;
            public string Summary;
            /// <summary>The newest manifest this run had for the release (cached or fetched), or null.</summary>
            public JObject LastManifest;

            public Source(DataRelease owner, string url) { o = owner; Url = url; }

            // the outer class's settings and log, under the names the code below uses
            DataConfig cfg => o.cfg;
            Action<string> info => o.info;
            Action<string> warn => o.warn;
            string dir => Dir;
            void Fail(string message, string detail = null) => o.Fail(message, detail);
            void Retrying(string what, int attempt, string why) => o.Retrying(what, attempt, why);

            /// <summary>The cached manifest of this address and its folder: the root, or the region folder that holds it.</summary>
            (string Dir, JObject Manifest) FindCached()
            {
                var dirs = new List<string>(o.RegionFolders());
                dirs.Add(o.root);
                (string, JObject) found = (null, null);
                foreach (var d in dirs)
                {
                    var m = ReadJson(Path.Combine(d, CachedManifestName));
                    if (m == null || (string)m["baseUrl"] != Url) continue;
                    if (found.Item1 == null) found = (d, m);
                    else warn($"Real World: data: {d} and {found.Item1} both hold a manifest cached from {Url}; using {found.Item1}.");
                }
                return found;
            }

            /// <summary>Whether all of a cell's files (by the manifest) are in the folder with their sizes.</summary>
            bool FilesInPlace(JObject cell)
            {
                if (cell?["files"] is not JArray files) return false;
                foreach (JObject f in files.OfType<JObject>())
                {
                    var p = Path.Combine(dir, (string)f["name"] ?? "");
                    if (!File.Exists(p) || new FileInfo(p).Length != ((long?)f["bytes"] ?? -1)) return false;
                }
                return true;
            }

            /// <summary>This release's folder against the cells a world needs, without the network (the cached manifest, or
            /// the one just fetched).</summary>
            public Status Check(List<string> needed, JObject manifest = null)
            {
                var st = new Status { Needed = needed, Url = Url };
                if (manifest == null)
                {
                    var (d, m) = FindCached();
                    if (m != null) { Dir = d; manifest = m; }
                }
                st.Dir = Dir;
                if (manifest != null && o.PinnedAway(manifest))
                {
                    st.PinnedAway = true;
                    st.Manifest = manifest;
                    return st;
                }
                if (manifest == null)
                {
                    st.Empty = true;
                    st.Unknown.AddRange(needed);
                    return st;
                }
                var cov = ReadJson(Path.Combine(dir, "coverage.json"));
                st.Empty = cov == null;
                st.LocalBake = cov != null && cov["release"] == null;
                st.DataVersion = (string)cov?["release"]?["dataVersion"];
                st.InstalledFrom = (string)cov?["release"]?["baseUrl"];
                st.Manifest = manifest;
                if (manifest["region"] is JObject r) { st.RegionId = (string)r["id"]; st.RegionName = (string)r["name"]; st.RegionState = (string)r["state"]; }
                var avail = CellsOf(manifest);
                var installed = InstalledNames(cov);
                foreach (var name in needed)
                {
                    avail.TryGetValue(name, out var cell);
                    if (installed.Contains(name) && (cell == null || FilesInPlace(cell))) st.Installed.Add((name, CellBytes(dir, name)));
                    else if (cell != null && !st.LocalBake) st.Missing.Add((name, (long?)cell["bytes"] ?? 0));
                    else st.NotInRelease.Add(name);
                }
                return st;
            }

            static string Label(JObject manifest)
            {
                var r = manifest?["region"] as JObject;
                string v = (string)manifest?["dataVersion"];
                return r == null ? "release " + v : $"release {v} ({(string)r["name"] ?? (string)r["id"]})";
            }

            /// <summary>What <see cref="Prepare"/> found to download: the cells, their manifest, their bytes, the staging folder.</summary>
            Status plan;
            JObject planManifest;
            string planStaging;
            public long PlanTotal;
            public int PlanParts => plan?.Missing.Count ?? 0;

            /// <summary>Gets this release ready to install its missing cells among the needed ones (manifest, folder, limits, disk
            /// space): true when there is something to download, which <see cref="Install"/> then does.</summary>
            public bool Prepare(List<string> needed, bool automatic, bool localCovers)
            {
                plan = null;
                Summary = null;
                var st = Check(needed);
                if (st.PinnedAway) return false;
                LastManifest = st.Manifest;
                if (st.Manifest != null && st.Missing.Count == 0)
                {
                    info($"Real World: data: {Label(st.Manifest)}: all {st.Installed.Count} cells of this world that it has are installed; nothing to download.");
                    return false;
                }
                // no manifest cached and the world sits on a bake of one's own: do not even ask the network
                if (st.Manifest == null && localCovers) return false;
                // only the built-in placeholder address: there is no release to download from, which is no problem for the players
                // (a bake of one's own, or no data yet: the cells outside the data are open sea); said once in the log
                if (IsPlaceholder(Url))
                {
                    var all = o.Check(needed);
                    var outside = needed.Where(n => !all.Installed.Any(c => c.Name == n)).ToList();
                    if (outside.Count > 0)
                        info($"Real World: data: no data release address is configured (DataBaseUrl in ModConfig/realworld.json), so nothing is downloaded; {outside.Count} of the {needed.Count} cells under this world have no installed data and are open sea: {string.Join(", ", outside.Take(20))}{(outside.Count > 20 ? ", ..." : "")}.");
                    return false;
                }
                if (automatic && !cfg.AutoDownload)
                {
                    Fail($"this world needs map data from {Url} ({(st.Manifest != null ? st.Missing.Count + " cell(s)" : "not downloaded yet")}) that is not installed, and this server does not download it by itself", "AutoDownload is off in ModConfig/realworld.json: use /rw data fetch, then restart the world.");
                    return false;
                }
                using var http = NewClient();
                // a fresh manifest whenever something is to be downloaded (the cached one only decides that nothing is)
                var manifest = FetchManifest(http);
                if (manifest == null) return false;
                if (o.PinnedAway(manifest))
                {
                    info($"Real World: data: {Label(manifest)} at {Url} is not used by this world: it reads that region from the release it was made with.");
                    return false;
                }
                LastManifest = manifest;
                int mv = (int?)manifest["manifest"] ?? 0, mf = (int?)manifest["format"] ?? 0;
                if (mv != ManifestVersion || mf > RealWorld.Terrain.DataFile.CellFormat)
                {
                    Fail($"the data release at {Url} is manifest {mv}, format {mf}; this version of Real World reads manifest {ManifestVersion}, format {RealWorld.Terrain.DataFile.CellFormat} or older. Update the mod.");
                    return false;
                }
                string version = (string)manifest["dataVersion"];
                // the folder: a region's own subfolder, or the root for a release without a region
                string rid = (string)(manifest["region"] as JObject)?["id"];
                if (manifest["region"] != null && (!SafeName(rid) || rid.StartsWith(".", StringComparison.Ordinal)))
                {
                    Fail($"the data release at {Url} names a region id '{rid}' that is not a plain folder name.");
                    return false;
                }
                string target = rid != null ? o.RegionDir(rid, version) : o.root;
                var cov0 = ReadJson(Path.Combine(target, "coverage.json"));
                // a coverage.json that exists but cannot be read, or cells with no release record (and no manifest this download
                // left there), are somebody's bake: never installed into
                bool unreadable = cov0 == null && File.Exists(Path.Combine(target, "coverage.json"));
                bool strayCells = cov0 == null && !unreadable && Directory.Exists(target) && !File.Exists(Path.Combine(target, CachedManifestName))
                    && Directory.EnumerateFiles(target, "*.rwc").Any();
                if (unreadable || strayCells)
                {
                    info($"Real World: data: {target} {(unreadable ? "has a coverage.json that cannot be read" : "holds data cells with no release record")}, so it is taken for a bake of your own and {Label(manifest)} from {Url} is not downloaded into it.");
                    return false;
                }
                if (cov0 != null && cov0["release"] == null)
                {
                    info($"Real World: data: {target} holds a bake of your own (its coverage.json is the baker's), so {Label(manifest)} from {Url} is not downloaded into it.");
                    return false;
                }
                Dir = target;
                Directory.CreateDirectory(Dir);
                string have0 = (string)cov0?["release"]?["dataVersion"];
                if (have0 != null && have0 != version && InstalledNames(cov0).Count > 0)
                {
                    Fail($"the map data installed in {target} is from a different release than the one the server is set to download from {Url}, so nothing is downloaded (mixing them would leave seams at the cells' edges)", $"Installed release {have0}, but {Url} has release {version}: point the address back at release {have0}, or move {target} aside to start again with {version}.");
                    return false;
                }
                manifest["baseUrl"] = Url;
                WriteAtomic(Path.Combine(Dir, CachedManifestName), manifest.ToString(Formatting.Indented));
                st = Check(needed, manifest);
                if (st.Missing.Count == 0)
                {
                    info($"Real World: data: {Label(manifest)}: all {st.Installed.Count} cells of this world that it has are installed ({st.NotInRelease.Count} are open sea or outside it); nothing to download.");
                    WriteCoverage(manifest, InstalledNames(ReadJson(Path.Combine(Dir, "coverage.json"))));
                    return false;
                }
                long total = st.Missing.Sum(m => m.Bytes);
                info($"Real World: data {Label(manifest)} at {Url}: this world needs {needed.Count} cells; {st.Installed.Count} installed, {st.Missing.Count} to download ({Mb(total)}), {st.NotInRelease.Count} open sea or outside the release. Installing into {Dir}.");
                if (automatic && cfg.MaxAutoDownloadMB > 0 && total > (long)cfg.MaxAutoDownloadMB * 1024 * 1024)
                {
                    Fail($"this world needs {Mb(total)} of map data ({st.Missing.Count} cells), more than the {cfg.MaxAutoDownloadMB} MB this server downloads by itself, so nothing was downloaded; an admin can allow it with /rw data fetch (then restart the world) or raise MaxAutoDownloadMB in ModConfig/realworld.json",
                        $"MaxAutoDownloadMB = {cfg.MaxAutoDownloadMB} in ModConfig/realworld.json is below the {Mb(total)} this world needs from {Url}: run /rw data fetch (it ignores the limit), or raise the limit, then restart the world.");
                    return false;
                }
                var staging = Path.Combine(dir, StagingName);
                Directory.CreateDirectory(staging);
                CleanStaging(staging, manifest);
                try
                {
                    // Windows: the drive's root; elsewhere the path itself, so the mount that holds it is measured, not "/"
                    long free = new DriveInfo(OperatingSystem.IsWindows() ? Path.GetPathRoot(Path.GetFullPath(dir)) : Path.GetFullPath(dir)).AvailableFreeSpace;
                    // each archive is deleted once unpacked, so the peak is everything installed plus the biggest archive and its
                    // unpacked copy side by side, plus room to spare; part files already on disk are already counted in 'free'
                    long largest = st.Missing.Max(m => m.Bytes);
                    long have = 0;
                    foreach (var f in Directory.GetFiles(staging, "*.part")) have += new FileInfo(f).Length;
                    long need = Math.Max(0, total - have) + 2 * largest + (256L << 20);
                    if (free < need)
                    {
                        Fail($"not enough disk space for the data: {Mb(total)} to download needs about {Mb(need)} free on the drive of {dir}, and it has {Mb(free)}.");
                        return false;
                    }
                }
                catch (Exception) { /* (a drive that cannot say: try anyway) */ }
                plan = st; planManifest = manifest; planStaging = staging; PlanTotal = total;
                return true;
            }

            /// <summary>Downloads and installs the cells <see cref="Prepare"/> found missing: (cells tried, failed, bytes installed).</summary>
            public (int Done, int Failed, long Got) Install()
            {
                var st = plan; var manifest = planManifest; var staging = planStaging; long total = PlanTotal;
                using var http = NewClient();
                var cells = CellsOf(manifest);
                var installed = InstalledNames(ReadJson(Path.Combine(Dir, "coverage.json")));
                int done = 0, failed = 0;
                long got = 0, tried = 0;
                var t0 = DateTime.UtcNow;
                foreach (var (name, bytes) in st.Missing)
                {
                    done++;
                    try
                    {
                        progressBytes = got; progressTotal = total; storyBefore = tried;
                        tried += bytes;
                        InstallCell(http, cells[name], staging, done, st.Missing.Count);
                        installed.Add(name);
                        WriteCoverage(manifest, installed);
                        got += bytes;
                    }
                    catch (Exception e) when (!o.Stopped)
                    {
                        failed++;
                        Fail($"data cell {name} ({Label(manifest)}) could not be installed: {e.Message}");
                    }
                }
                try { if (!Directory.EnumerateFileSystemEntries(staging).Any()) Directory.Delete(staging); } catch (Exception) { }
                double secs = Math.Max(0.1, (DateTime.UtcNow - t0).TotalSeconds);
                if (done - failed > 0)
                {
                    Summary = failed > 0 ? $"map data download finished with problems: {done - failed} of {done} cell(s) downloaded ({Mb(got)}), {failed} failed (see /rw data)."
                        : $"map data downloaded: {done} cell(s), {Mb(got)}, from {Label(manifest)}. Done.";
                    info($"Real World: data: {Summary} ({secs.ToString("0", CultureInfo.InvariantCulture)} s, {Mb((long)(got / secs))}/s)");
                }
                return (done, failed, got);
            }

            long progressBytes, progressTotal;
            /// <summary>Bytes of this release's cells before the one downloading (tried, installed or not), for the player's progress.</summary>
            long storyBefore;
            static string Pct(long done, long total) => total <= 0 ? "0" : Math.Min(100, 100.0 * done / total).ToString("0", CultureInfo.InvariantCulture);

            HttpClient NewClient()
            {
                var h = new HttpClient(new HttpClientHandler { AllowAutoRedirect = true, AutomaticDecompression = DecompressionMethods.None })
                {
                    // the body has its own idle timeout (Download); this bounds the wait for headers
                    Timeout = TimeSpan.FromSeconds(Math.Max(5, cfg.TimeoutSeconds)),
                };
                h.DefaultRequestHeaders.UserAgent.ParseAdd("RealWorld-VintageStory-mod");
                return h;
            }

            JObject FetchManifest(HttpClient http)
            {
                string url = Url + ManifestName;
                Exception last = null;
                for (int attempt = 1; attempt <= Math.Max(1, cfg.Attempts); attempt++)
                {
                    try
                    {
                        using var resp = http.GetAsync(url, o.stop.Token).GetAwaiter().GetResult();
                        if (!resp.IsSuccessStatusCode)
                        {
                            var ex = new HttpRequestException($"HTTP {(int)resp.StatusCode} {resp.ReasonPhrase}");
                            if (!Retryable(resp.StatusCode)) throw new NotRetryable(ex.Message);
                            throw ex;
                        }
                        var m = JObject.Parse(resp.Content.ReadAsStringAsync(o.stop.Token).GetAwaiter().GetResult());
                        if (m["cells"] is not JArray) throw new NotRetryable("it has no cell list");
                        return m;
                    }
                    catch (NotRetryable e) { last = e; break; }
                    catch (Exception e) when (!o.Stopped && (e is HttpRequestException || e is TaskCanceledException || e is IOException || e is JsonException))
                    {
                        last = e;
                        if (attempt < cfg.Attempts) Retrying("the manifest", attempt, e.Message);
                    }
                }
                Fail($"could not get the data release's manifest from {url}: {Reason(last)}. Check DataBaseUrl (or DataBaseUrls) in ModConfig/realworld.json and the network; the data already installed is unchanged.");
                return null;
            }

            void InstallCell(HttpClient http, JObject cell, string staging, int k, int n)
            {
                string name = (string)cell["name"], file = (string)cell["file"] ?? name + ".zip", sha = ((string)cell["sha256"])?.ToLowerInvariant();
                long size = (long?)cell["bytes"] ?? -1;
                if (!SafeName(name) || !SafeName(file) || sha == null || size < 0) throw new InvalidDataException("its manifest entry is incomplete");
                if (!IsSha256(sha)) throw new InvalidDataException("its manifest entry's sha256 is not a SHA-256");
                // the part file carries the archive's checksum, so a different release never resumes it
                string part = Path.Combine(staging, $"{name}-{sha.Substring(0, 12)}.zip.part");
                info($"Real World: downloading map data: cell {name} ({k} of {n}, {Pct(progressBytes, progressTotal)}% of {Mb(progressTotal)} done): {file}, {Mb(size)}.");
                Exception last = null;
                bool ok = false;
                for (int attempt = 1; attempt <= Math.Max(1, cfg.Attempts) && !ok; attempt++)
                {
                    try
                    {
                        Download(http, Url + Uri.EscapeDataString(file), part, size, name);
                        string got = Sha256File(part);
                        if (got != sha)
                        {
                            File.Delete(part);
                            throw new IOException($"checksum mismatch (SHA-256 {got.Substring(0, 12)}…, the manifest says {sha.Substring(0, 12)}…)");
                        }
                        ok = true;
                    }
                    catch (NotRetryable e) { last = e; break; }
                    catch (Exception e) when (!o.Stopped && (e is HttpRequestException || e is OperationCanceledException || e is IOException))
                    {
                        last = e;
                        if (attempt < cfg.Attempts) Retrying($"data cell {name}", attempt, e.Message);
                    }
                }
                if (!ok) throw new IOException($"{Reason(last)} (after {Math.Max(1, cfg.Attempts)} attempt(s); nothing of it was installed)");
                Unpack(cell, part, staging);
                File.Delete(part);
                info($"Real World: downloading map data: cell {name} ({k} of {n}) installed, checksums match ({Pct(progressBytes + size, progressTotal)}% of {Mb(progressTotal)} done).");
            }

            void Download(HttpClient http, string url, string part, long size, string name)
            {
                long have = File.Exists(part) ? new FileInfo(part).Length : 0;
                if (have > size) { File.Delete(part); have = 0; }
                if (have == size && size > 0) return;
                var req = new HttpRequestMessage(HttpMethod.Get, url);
                if (have > 0) req.Headers.Range = new RangeHeaderValue(have, null);
                using var resp = http.SendAsync(req, HttpCompletionOption.ResponseHeadersRead, o.stop.Token).GetAwaiter().GetResult();
                if (resp.StatusCode == HttpStatusCode.RequestedRangeNotSatisfiable)
                {
                    File.Delete(part);
                    throw new IOException("the server would not resume the download; starting again");
                }
                if (!resp.IsSuccessStatusCode)
                {
                    string msg = $"HTTP {(int)resp.StatusCode} {resp.ReasonPhrase} for {url}";
                    if (!Retryable(resp.StatusCode)) throw new NotRetryable(msg);
                    throw new HttpRequestException(msg);
                }
                bool append = have > 0 && resp.StatusCode == HttpStatusCode.PartialContent;
                if (have > 0) info(append ? $"Real World: data cell {name}: resuming at {Mb(have)}." : $"Real World: data cell {name}: the server does not resume downloads; starting again.");
                if (!append) have = 0;
                using var body = resp.Content.ReadAsStream();
                using var fs = new FileStream(part, append ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20);
                var buf = new byte[1 << 20];
                var lastLog = DateTime.UtcNow;
                long since = have;
                using var idle = CancellationTokenSource.CreateLinkedTokenSource(o.stop.Token);
                while (true)
                {
                    idle.CancelAfter(TimeSpan.FromSeconds(Math.Max(5, cfg.TimeoutSeconds)));
                    int r;
                    try { r = body.ReadAsync(buf, 0, buf.Length, idle.Token).GetAwaiter().GetResult(); }
                    catch (OperationCanceledException) when (!o.Stopped) { throw new IOException($"no data from the server for {cfg.TimeoutSeconds} s"); }
                    if (r <= 0) break;
                    if (have + r > size) throw new IOException("the server sent more bytes than the manifest says the archive has");
                    fs.Write(buf, 0, r);
                    have += r;
                    o.StoryProgress(storyBefore + have, r);
                    var now = DateTime.UtcNow;
                    if ((now - lastLog).TotalSeconds >= 5)
                    {
                        double rate = (have - since) / (now - lastLog).TotalSeconds;
                        info($"Real World: downloading map data: cell {name}: {Mb(have)} of {Mb(size)} ({(100.0 * have / size).ToString("0", CultureInfo.InvariantCulture)}%), {Mb((long)rate)}/s; all cells {Pct(progressBytes + have, progressTotal)}%.");
                        lastLog = now; since = have;
                    }
                }
                fs.Flush(true);
                if (have != size) throw new IOException($"the download ended after {Mb(have)} of {Mb(size)}");
            }

            /// <summary>
            /// Unpacks a checked archive: every file the manifest lists for the cell, to the staging folder, each checked against
            /// its own SHA-256; only when all match are they moved into the cells folder (replacing older copies).
            /// </summary>
            void Unpack(JObject cell, string archive, string staging)
            {
                string name = (string)cell["name"];
                if (!SafeName(name)) throw new InvalidDataException($"the manifest names a cell '{name}' that is not a plain name");
                string into = Path.Combine(staging, name);
                if (Directory.Exists(into)) Directory.Delete(into, true);
                Directory.CreateDirectory(into);
                var files = (cell["files"] as JArray)?.OfType<JObject>().ToList() ?? new List<JObject>();
                if (files.Count == 0) throw new InvalidDataException("the manifest lists no files for it");
                using (var zip = ZipFile.OpenRead(archive))
                {
                    foreach (var f in files)
                    {
                        string fn = (string)f["name"];
                        if (!SafeName(fn)) throw new InvalidDataException($"the manifest names a file '{fn}' that is not a plain file name");
                        var entry = zip.GetEntry(fn) ?? throw new InvalidDataException($"the archive has no {fn}");
                        string target = Path.Combine(into, fn);
                        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
                        long n = 0;
                        using (var src = entry.Open())
                        using (var dst = new FileStream(target, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
                        {
                            var buf = new byte[1 << 20];
                            int r;
                            long expected = (long?)f["bytes"] ?? -1;
                            while ((r = src.Read(buf, 0, buf.Length)) > 0)
                            {
                                o.stop.Token.ThrowIfCancellationRequested();
                                hash.AppendData(buf, 0, r);
                                dst.Write(buf, 0, r);
                                n += r;
                                // never write more than the manifest says the file holds
                                if (n > expected) throw new InvalidDataException($"{fn} in the archive is larger than the manifest says");
                            }
                        }
                        string got = Convert.ToHexString(hash.GetHashAndReset()).ToLowerInvariant();
                        if (n != ((long?)f["bytes"] ?? -1) || got != ((string)f["sha256"])?.ToLowerInvariant())
                            throw new InvalidDataException($"{fn} in the archive does not match the manifest (size or SHA-256)");
                    }
                }
                foreach (var f in files)
                {
                    string fn = (string)f["name"];
                    File.Move(Path.Combine(into, fn), Path.Combine(dir, fn), true);
                }
                Directory.Delete(into, true);
            }

            /// <summary>Leftovers of an earlier start: unpacking folders, and part files no missing cell of this release will resume.</summary>
            void CleanStaging(string staging, JObject manifest)
            {
                var keep = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var c in CellsOf(manifest).Values)
                    if ((string)c["sha256"] is string sha && IsSha256(sha.ToLowerInvariant())) keep.Add($"{(string)c["name"]}-{sha.Substring(0, 12).ToLowerInvariant()}.zip.part");
                foreach (var d in Directory.GetDirectories(staging))
                    try { Directory.Delete(d, true); } catch (Exception) { }
                foreach (var f in Directory.GetFiles(staging))
                    if (!keep.Contains(Path.GetFileName(f)))
                        try { File.Delete(f); } catch (Exception) { }
            }

            /// <summary>
            /// coverage.json for a release install (in the release's own folder): the dataset's own fields from the manifest (bounds, highest elevation, open
            /// sea depth, bathymetry, the vegetation, climate and licence notes) and the installed cells' files, in the shape
            /// the baker writes (docs/FORMAT.md), plus a "release" entry. Written atomically.
            /// </summary>
            void WriteCoverage(JObject manifest, HashSet<string> installed)
            {
                var cov = new JObject();
                var dataset = manifest["coverage"] as JObject ?? new JObject();
                cov["format"] = 1;
                cov["description"] = (string)manifest["description"] ?? "Real World data release " + (string)manifest["dataVersion"];
                var rwc = new JArray();
                var lists = new Dictionary<string, JArray>();
                var cells = CellsOf(manifest);
                foreach (var name in installed.OrderBy(x => x, StringComparer.Ordinal))
                {
                    if (!cells.TryGetValue(name, out var cell)) continue;
                    foreach (JObject f in (cell["files"] as JArray)?.OfType<JObject>() ?? Enumerable.Empty<JObject>())
                    {
                        string layer = (string)f["layer"];
                        if (layer == null || layer == "notice") continue;
                        var e = new JObject { ["name"] = name, ["bytes"] = f["bytes"], ["sha256"] = f["sha256"] };
                        if (layer == "cells")
                        {
                            e["elevMin"] = cell["elevMin"];
                            e["elevMax"] = cell["elevMax"];
                            rwc.Add(e);
                            continue;
                        }
                        if (f["count"] != null) e["count"] = f["count"];
                        if (!lists.TryGetValue(layer, out var list)) lists[layer] = list = new JArray();
                        list.Add(e);
                    }
                }
                cov["cells"] = rwc;
                foreach (var key in new[] { "region", "bounds", "elevMin", "elevMax", "openSeaDepthM", "bathymetry", "lakeBathymetry" })
                    if (dataset[key] != null) cov[key] = dataset[key].DeepClone();
                foreach (var kv in lists)
                {
                    var entry = dataset[kv.Key] is JObject d ? (JObject)d.DeepClone() : new JObject();
                    entry["cells"] = kv.Value;
                    cov[kv.Key] = entry;
                }
                // the ownership entry always goes in (a region whose cells are all owned throughout has no .rwa files, and
                // without the entry would count as 128 everywhere), with the cells that have an ownership file
                if (cov["ownership"] == null && dataset["ownership"] is JObject own)
                {
                    var oe = (JObject)own.DeepClone();
                    oe["cells"] = new JArray();
                    cov["ownership"] = oe;
                }
                cov["release"] = new JObject
                {
                    ["dataVersion"] = manifest["dataVersion"],
                    ["baseUrl"] = Url,
                    ["format"] = manifest["format"],
                    ["installed"] = DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture),
                    ["cells"] = new JArray(installed.OrderBy(x => x, StringComparer.Ordinal)),
                };
                WriteAtomic(Path.Combine(dir, "coverage.json"), cov.ToString(Formatting.Indented));
            }
        }

        static void WriteAtomic(string path, string text)
        {
            string tmp = path + ".tmp";
            File.WriteAllText(tmp, text, new UTF8Encoding(false));
            File.Move(tmp, path, true);
        }

        // ------------------------------------------------------------ small things

        sealed class NotRetryable : Exception { public NotRetryable(string m) : base(m) { } }

        static bool Retryable(HttpStatusCode c) => (int)c >= 500 || c == HttpStatusCode.RequestTimeout || (int)c == 429;

        static bool IsSha256(string s) => s.Length == 64 && s.All(c => c is >= '0' and <= '9' or >= 'a' and <= 'f');

        static bool SafeName(string n) => !string.IsNullOrEmpty(n) && n.IndexOfAny(new[] { '/', '\\', ':' }) < 0 && n != "." && n != ".." && n == Path.GetFileName(n);

        static string Reason(Exception e)
        {
            if (e == null) return "unknown error";
            var inner = e;
            while (inner.InnerException != null) inner = inner.InnerException;
            return inner == e || e.Message.Contains(inner.Message, StringComparison.Ordinal) ? e.Message : $"{e.Message} ({inner.Message})";
        }

        void Retrying(string what, int attempt, string why)
        {
            int wait = Math.Min(30, 2 << (attempt - 1));
            warn($"Real World: {what}: attempt {attempt} of {cfg.Attempts} failed ({why}); trying again in {wait} s.");
            Pause(wait * 1000);
        }

        void Fail(string message, string detail = null)
        {
            // (sentences: the chat message strings them together)
            if (!message.EndsWith(".", StringComparison.Ordinal)) message += ".";
            lock (problemLock) problems.Add(message);
            error("Real World: data: " + message + (detail != null ? " " + detail : ""));
        }

        static string Sha256File(string path)
        {
            using var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20);
            return Convert.ToHexString(SHA256.HashData(fs)).ToLowerInvariant();
        }

        public static string Mb(long bytes) => bytes >= 10L << 20 ? string.Format(CultureInfo.InvariantCulture, "{0:0} MB", bytes / 1048576.0) : bytes >= 1 << 20 ? string.Format(CultureInfo.InvariantCulture, "{0:0.0} MB", bytes / 1048576.0) : string.Format(CultureInfo.InvariantCulture, "{0:0} kB", bytes / 1024.0);
    }
}
