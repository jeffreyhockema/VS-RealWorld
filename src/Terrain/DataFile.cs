using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using Newtonsoft.Json.Linq;

namespace RealWorld.Terrain
{
    /// <summary>
    /// The common start of the baker's line, point and footprint files (docs/FORMAT.md): a 4-byte magic, a uint32 header
    /// length and a UTF-8 JSON header whose "format" this version reads: 1 (one file for the whole bake) or 2 (one file per
    /// 1° cell, each record led by its feature id and length).
    /// </summary>
    static class DataFile
    {
        public const int Format = 1;
        /// <summary>The per-cell files' format (docs/FORMAT.md "Per-cell feature files").</summary>
        public const int CellFormat = 2;

        public static JObject ReadHeader(BinaryReader br, string magic) => ReadHeader(br, magic, out _);

        public static JObject ReadHeader(BinaryReader br, string magic, out int format)
        {
            if (Encoding.ASCII.GetString(br.ReadBytes(4)) != magic) throw new InvalidDataException($"not an {magic} file");
            int hlen = br.ReadInt32();
            if (hlen <= 0 || hlen > Data.CellStore.MaxHeaderBytes) throw new InvalidDataException("bad header length");
            var bytes = br.ReadBytes(hlen);
            if (bytes.Length != hlen) throw new EndOfStreamException();
            JObject header;
            try { header = JObject.Parse(Encoding.UTF8.GetString(bytes)); }
            catch (Newtonsoft.Json.JsonException e) { throw new InvalidDataException("unreadable header: " + e.Message); }
            format = (int?)header["format"] ?? Format;
            if (format != Format && format != CellFormat)
                throw new InvalidDataException($"format {format}, but this version of Real World reads formats {Format} and {CellFormat} (update the mod, or bake with a matching baker)");
            return header;
        }

        public const ulong HashSeed = 14695981039346656037UL;

        /// <summary>FNV-1a over an array's bytes, folded into <paramref name="h"/>: a fingerprint of loaded data for /rw data.</summary>
        public static void Hash<T>(ref ulong h, T[] a) where T : struct
        {
            if (a == null) return;
            foreach (byte b in MemoryMarshal.AsBytes(a.AsSpan()))
            {
                h ^= b;
                h *= 1099511628211UL;
            }
        }
    }

    /// <summary>
    /// The records of one kind of feature file, in the order of the whole bake's file: either that single file (format 1,
    /// e.g. water-lines.rwl) or every per-cell file of the kind in the folder (format 2, e.g. n44w124.rwl), merged by
    /// feature id. A feature that crosses cell edges is in each cell it touches; it is read once, from whichever file has it
    /// first, so the loaders see exactly the sequence of the whole file, less the features no installed cell holds.
    /// Per-cell files win when the folder has any.
    /// </summary>
    sealed class FeatureReader : IDisposable
    {
        static readonly Regex CellFile = new Regex(@"^[ns]\d{2}[ew]\d{3}$", RegexOptions.IgnoreCase);

        sealed class Source
        {
            public string Name;
            public int Index;
            public BinaryReader R;
            public long End, RecEnd;
            public uint Id;
        }

        readonly List<Source> sources = new List<Source>();
        readonly PriorityQueue<Source, ulong> queue = new PriorityQueue<Source, ulong>();
        readonly int fixedSize;
        Source current;
        Action<string> log;
        bool any;
        uint lastId;
        uint wholeId;

        /// <summary>The current record's feature id: its place in the whole bake's file (a per-cell file says it; a whole file's
        /// records are counted).</summary>
        public uint CurrentId => PerCell ? current.Id : wholeId - 1;

        /// <summary>The first file's header (per-cell files carry the whole bake's header fields).</summary>
        public JObject Header { get; private set; }
        /// <summary>Every file's header, for fields that are per file.</summary>
        public readonly List<JObject> Headers = new List<JObject>();
        /// <summary>The reader at the current record's first byte (after its id and length in a per-cell file).</summary>
        public BinaryReader R => current.R;
        public bool PerCell { get; private set; }
        public int Files => sources.Count;
        /// <summary>What was read, for the log: the file name, or the number of cell files.</summary>
        public string Describe { get; private set; }
        /// <summary>Records met again in another cell's file (a feature across a cell edge) and skipped.</summary>
        public int Duplicates { get; private set; }

        FeatureReader(int fixedSize) { this.fixedSize = fixedSize; }

        /// <summary>
        /// The reader over a folder's per-cell files with extension <paramref name="ext"/> (".rwl"), or else its whole-bake file
        /// <paramref name="wholeName"/>; null when it has neither. <paramref name="fixedSize"/> is the record size of a file
        /// of fixed-size records (water points), 0 for records that say their own length. A cell file that cannot be read
        /// is left out (said in the log); a whole file that cannot be read throws.
        /// </summary>
        public static FeatureReader Open(string dir, string wholeName, string ext, string magic, int fixedSize, Action<string> log)
        {
            if (!Directory.Exists(dir)) return null;
            var cellFiles = new List<string>();
            foreach (var f in Directory.GetFiles(dir, "*" + ext))
                if (CellFile.IsMatch(Path.GetFileNameWithoutExtension(f)) && string.Equals(Path.GetExtension(f), ext, StringComparison.OrdinalIgnoreCase)) cellFiles.Add(f);
            cellFiles.Sort(StringComparer.OrdinalIgnoreCase);
            var r = new FeatureReader(fixedSize) { log = log };
            try
            {
                if (cellFiles.Count > 0)
                {
                    // (a cell file beside a whole-bake file wins; the whole one is not read)
                    if (File.Exists(Path.Combine(dir, wholeName)))
                        log?.Invoke($"Real World: ignoring {wholeName} because per-cell files (*{ext}) are present in {dir}.");
                    r.PerCell = true;
                    string bake = null;
                    bool mixed = false;
                    foreach (var f in cellFiles)
                    {
                        Source s = null;
                        try
                        {
                            // (inside the try: one cell file that cannot be opened is left out, not the whole kind)
                            // a small buffer: every cell file stays open through the merge, and there can be hundreds
                            s = OpenFile(f, 64 << 10);
                            var h = DataFile.ReadHeader(s.R, magic, out int format);
                            if (format != DataFile.CellFormat) throw new InvalidDataException($"a cell file must be format {DataFile.CellFormat}, not {format}");
                            s.End = s.R.BaseStream.Length;
                            s.RecEnd = s.R.BaseStream.Position;
                            s.Index = r.sources.Count;
                            r.sources.Add(s);
                            r.Advance(s);
                            r.Headers.Add(h);
                            r.Header ??= h;
                            string id = (string)h["bakeId"];
                            if (bake == null) bake = id;
                            else if (id != bake) mixed = true;
                        }
                        catch (Exception e)
                        {
                            if (r.sources.Count > 0 && r.sources[^1] == s)
                            {
                                // (Advance threw after it was added: take it out of the merge again)
                                r.sources.RemoveAt(r.sources.Count - 1);
                                r.RebuildQueue();
                            }
                            s?.R.Dispose();
                            log?.Invoke($"Real World: could not read {f}: {e.Message}; it is left out");
                        }
                    }
                    if (r.sources.Count == 0) { r.Dispose(); return null; }
                    if (mixed)
                        log?.Invoke($"Real World: WARNING: the {ext} cell files in {dir} come from different bakes; features along the cells' edges may be doubled or missing. Install the cells of one data release (or one bake) only.");
                    r.Describe = $"{r.sources.Count} cell file(s) (*{ext})";
                    return r;
                }
                string whole = Path.Combine(dir, wholeName);
                if (!File.Exists(whole)) { r.Dispose(); return null; }
                var w = OpenFile(whole);
                r.sources.Add(w);
                var header = DataFile.ReadHeader(w.R, magic, out int wf);
                if (wf != DataFile.Format) throw new InvalidDataException($"{wholeName} must be format {DataFile.Format}, not {wf}");
                r.Header = header;
                r.Headers.Add(header);
                w.End = w.R.BaseStream.Length;
                r.Describe = wholeName;
                return r;
            }
            catch
            {
                r.Dispose();
                throw;
            }
        }

        static Source OpenFile(string path, int buffer = 1 << 20)
        {
            var fs = new BufferedStream(File.OpenRead(path), buffer);
            return new Source { Name = Path.GetFileName(path), R = new BinaryReader(fs) };
        }

        /// <summary>A per-cell source's next record into the queue: by id, then by file, so equal ids come out in a fixed order.</summary>
        void Advance(Source s)
        {
            var bs = s.R.BaseStream;
            if (bs.Position != s.RecEnd) bs.Position = s.RecEnd;
            if (bs.Position + 8 > s.End) return;
            uint id = s.R.ReadUInt32();
            uint len = s.R.ReadUInt32();
            long end = bs.Position + len;
            if (end > s.End || fixedSize > 0 && len != fixedSize)
                throw new InvalidDataException($"{s.Name}: record {id} runs past the end of the file or has the wrong size");
            s.Id = id;
            s.RecEnd = end;
            queue.Enqueue(s, ((ulong)id << 20) | (uint)s.Index);
        }

        /// <summary>
        /// <see cref="Advance"/>, but a damaged record (a cut-off download) only costs that cell file's remaining features:
        /// the source is dropped and named in the log, and the other cells' features still load.
        /// </summary>
        void TryAdvance(Source s)
        {
            try { Advance(s); }
            catch (InvalidDataException e) { Drop(s, e.Message); }
            catch (EndOfStreamException e) { Drop(s, e.Message); }
        }

        void Drop(Source s, string why) =>
            log?.Invoke($"Real World: WARNING: {s.Name} is damaged ({why}); the rest of that cell file is left out. Download or bake that cell again.");

        void RebuildQueue()
        {
            var keep = new List<(Source, ulong)>();
            while (queue.TryDequeue(out var s, out ulong p))
                if (s.Index < sources.Count && sources[s.Index] == s) keep.Add((s, p));
            foreach (var (s, p) in keep) queue.Enqueue(s, p);
        }

        /// <summary>Moves to the next record; false at the end.</summary>
        public bool Next()
        {
            if (!PerCell)
            {
                var w = sources[0];
                current = w;
                long pos = w.R.BaseStream.Position;
                bool more = fixedSize > 0 ? pos + fixedSize <= w.End : pos < w.End;
                if (more) wholeId++;
                return more;
            }
            if (current != null) TryAdvance(current);
            current = null;
            while (queue.TryDequeue(out var s, out _))
            {
                if (any && s.Id <= lastId)
                {
                    if (s.Id < lastId) { Drop(s, "feature ids out of order"); continue; }
                    // the same feature from another cell's file (it crosses the edge): already read
                    Duplicates++;
                    TryAdvance(s);
                    continue;
                }
                current = s;
                lastId = s.Id;
                any = true;
                return true;
            }
            return false;
        }

        /// <summary>Skips bytes of the current record (in a cell file, <see cref="Next"/> skips whatever is left of it anyway).</summary>
        public void Skip(long bytes) => current.R.BaseStream.Seek(bytes, SeekOrigin.Current);

        public void Dispose()
        {
            foreach (var s in sources) s.R.Dispose();
            sources.Clear();
        }
    }
    /// <summary>
    /// The feature records of every data folder (docs/FORMAT.md "Regions"): each folder's <see cref="FeatureReader"/> in turn
    /// (the root first), with <see cref="Folder"/> saying whose record is current, so a loader can keep only what that
    /// folder owns. Ids are per bake, so records of different folders are never merged.
    /// </summary>
    sealed class FeatureSet : IDisposable
    {
        readonly List<(int Folder, FeatureReader Reader)> readers = new List<(int, FeatureReader)>();
        int at;

        /// <summary>The first folder's first header.</summary>
        public JObject Header => readers[0].Reader.Header;
        /// <summary>The folder (index into the regions) of the current record.</summary>
        public int Folder => readers[at].Folder;
        public BinaryReader R => readers[at].Reader.R;
        /// <summary>The current record's feature id (per bake: records of different folders can share one).</summary>
        public uint Id => readers[at].Reader.CurrentId;
        public string Describe { get; private set; }

        /// <summary>Every header with the folder it came from.</summary>
        public IEnumerable<(int Folder, JObject Header)> FolderHeaders
        {
            get { foreach (var (f, r) in readers) foreach (var h in r.Headers) yield return (f, h); }
        }

        public IEnumerable<JObject> Headers
        {
            get { foreach (var (_, r) in readers) foreach (var h in r.Headers) yield return h; }
        }

        /// <summary>
        /// The feature files of each folder, or null when none has any. With one folder a file that cannot be read throws, as
        /// <see cref="FeatureReader.Open"/> does; with several it is said in the log and that folder is left out.
        /// </summary>
        public static FeatureSet Open(Data.DataRegions regions, string wholeName, string ext, string magic, int fixedSize, Action<string> log)
        {
            var set = new FeatureSet();
            var described = new List<string>();
            try
            {
                for (int f = 0; f < regions.Count; f++)
                {
                    FeatureReader r;
                    try { r = FeatureReader.Open(regions.Folders[f].Dir, wholeName, ext, magic, fixedSize, log); }
                    catch (Exception e) when (regions.Count > 1)
                    {
                        log?.Invoke($"Real World: could not read the {ext} files in {regions.Folders[f].Dir}: {e.Message}; that folder's are left out");
                        continue;
                    }
                    if (r == null) continue;
                    set.readers.Add((f, r));
                    described.Add(regions.Count > 1 ? $"{regions.Folders[f].Label}: {r.Describe}" : r.Describe);
                }
            }
            catch
            {
                set.Dispose();
                throw;
            }
            if (set.readers.Count == 0) return null;
            set.Describe = string.Join("; ", described);
            return set;
        }

        /// <summary>Moves to the next record of this folder, then of the next folder; false at the end of the last.</summary>
        public bool Next()
        {
            while (at < readers.Count)
            {
                if (readers[at].Reader.Next()) return true;
                at++;
            }
            at = readers.Count - 1;
            return false;
        }

        public void Skip(long bytes) => readers[at].Reader.Skip(bytes);

        public void Dispose()
        {
            foreach (var (_, r) in readers) r.Dispose();
            readers.Clear();
        }
    }
}
