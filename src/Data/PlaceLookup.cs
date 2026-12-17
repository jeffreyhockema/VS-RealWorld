using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace RealWorld.Data
{
    /// <summary>
    /// Turns what a player typed in the world form's location box into a place, offline: first the curated place lists
    /// (assets/realworld/config/places/*.json, the same places as the "Start at" dropdown), then the compact GNIS name index
    /// (assets/realworld/config/names/gnis-names.tsv, built by tools/places/build_gnis_index.py from the USGS Geographic Names
    /// Information System, public domain). Pure logic, no game API: unit-tested in tests/RealWorld.Tests.
    /// </summary>
    public static class PlaceLookup
    {
        public const string NamesAsset = "assets/realworld/config/names/gnis-names.tsv";
        public const string PlacesFolder = "assets/realworld/config/places";
        public static readonly string[] StateCodes = { "OR", "WA", "CA" };
        static readonly Dictionary<string, string> StateNames = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            ["OR"] = "OR", ["ORE"] = "OR", ["OREGON"] = "OR", ["WA"] = "WA", ["WASH"] = "WA", ["WASHINGTON"] = "WA", ["CA"] = "CA", ["CALIF"] = "CA", ["CALIFORNIA"] = "CA",
        };

        /// <summary>The stable id of a place in the "Start at" dropdown: the state's letters and the name as a lower-case slug
        /// ("or-crater-lake"). The same rule as tools/places/gen_place_options.py (slug); the first of two equal ids is the plain one.</summary>
        public static string Slug(string state, string name)
        {
            string ascii = Fold(name).ToLowerInvariant();
            var sb = new StringBuilder();
            bool dash = false;
            foreach (char c in ascii)
            {
                if (c < 128 && char.IsLetterOrDigit(c)) { if (dash && sb.Length > 0) sb.Append('-'); sb.Append(c); dash = false; }
                else dash = true;
            }
            return state.ToLowerInvariant() + "-" + sb;
        }

        /// <summary>The dropdown's entries as the generator writes them: every place sorted by state, then name, with its id.</summary>
        public static List<(string Id, Places.Place Place)> DropdownEntries(Places places)
        {
            var list = places.All.Where(p => p.State != null)
                .OrderBy(p => p.State, StringComparer.Ordinal).ThenBy(p => p.Name, StringComparer.OrdinalIgnoreCase).ThenBy(p => p.Name, StringComparer.Ordinal).ToList();
            var seen = new HashSet<string>(StringComparer.Ordinal);
            var res = new List<(string, Places.Place)>();
            foreach (var p in list)
            {
                string id = Slug(p.State, p.Name), b = id;
                for (int n = 2; !seen.Add(id); n++) id = b + "-" + n.ToString(CultureInfo.InvariantCulture);
                res.Add((id, p));
            }
            return res;
        }

        static string Fold(string s)
        {
            s ??= "";
            // Normalize throws on a lone surrogate (pasted text can carry one): such text is matched as it was typed
            if (!CanNormalize(s)) return s;
            var d = s.Normalize(NormalizationForm.FormD);
            var sb = new StringBuilder(d.Length);
            foreach (char c in d)
                if (CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark) sb.Append(c);
            return sb.ToString().Normalize(NormalizationForm.FormC);
        }

        static bool CanNormalize(string s)
        {
            for (int i = 0; i < s.Length; i++)
            {
                if (char.IsHighSurrogate(s[i]) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1])) { i++; continue; }
                if (char.IsSurrogate(s[i])) return false;
            }
            return true;
        }

        /// <summary>A name for comparing: no case, accents or punctuation; "Saint", "Mount" and "Fort" as St, Mt and Ft.</summary>
        public static string Key(string name)
        {
            string s = Fold(name).ToLowerInvariant().Replace("&", " and ");
            var sb = new StringBuilder(s.Length);
            foreach (char c in s)
            {
                if (c == '\'' || c == '’' || c == '.') continue;
                sb.Append(char.IsLetterOrDigit(c) ? c : ' ');
            }
            var words = sb.ToString().Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            for (int i = 0; i < words.Length; i++)
                words[i] = words[i] switch { "saint" => "st", "mount" => "mt", "fort" => "ft", _ => words[i] };
            return string.Join(" ", words);
        }

        /// <summary>Splits "Bend, OR", "Bend OR"-style suffixes and "Alsea (OR)": the name and the state letters (null when none).</summary>
        public static void SplitState(string text, out string name, out string state)
        {
            name = (text ?? "").Trim(); state = null;
            var m = Regex.Match(name, @"^(.*\S)\s*\(\s*([A-Za-z]+)\s*\)$");
            if (m.Success && StateNames.TryGetValue(m.Groups[2].Value, out string st1)) { name = m.Groups[1].Value.Trim(); state = st1; return; }
            // ", OR" / ", Oregon" / ", Oregon, USA" / ", OR, United States"
            name = Regex.Replace(name, @"\s*,\s*(?:USA|US|U\.S\.A?\.?|United States(?: of America)?)$", "", RegexOptions.IgnoreCase);
            m = Regex.Match(name, @"^(.*\S)\s*,\s*([A-Za-z]+)$");
            if (m.Success && StateNames.TryGetValue(m.Groups[2].Value, out string st2)) { name = m.Groups[1].Value.Trim(); state = st2; }
        }

        public enum Source { Curated, Gnis }

        public sealed class Match
        {
            public Source From;
            public string Name, State, Kind;
            public double Lat, Lon;
            /// <summary>How many places of that name there were to choose from (1: no ambiguity).</summary>
            public int Candidates;
            /// <summary>For a curated place: where the arrival point is (its own point when it has none).</summary>
            public string Note;
            public override string ToString() =>
                FormattableString.Invariant($"{(From == Source.Curated ? "the curated place" : "the GNIS " + Kind)} '{Name}'{(State != null ? " (" + State + ")" : "")} at {Lat:0.#####}, {Lon:0.#####}{(Candidates > 1 ? $", first of {Candidates} matches" : "")}");
        }

        /// <summary>Finds the text as a curated place, then as a GNIS name (preferring a populated place); null when neither has it.</summary>
        public static Match Find(string text, Places curated, NameIndex names)
        {
            SplitState(text, out string name, out string state);
            string key = Key(name);
            if (key.Length == 0) return null;
            if (curated != null)
            {
                var hits = curated.All.Where(p => Key(p.Name) == key && (state == null || p.State == state))
                    .OrderBy(p => StateRank(p.State)).ToList();
                if (hits.Count > 0)
                {
                    var p = hits[0];
                    return new Match { From = Source.Curated, Name = p.Name, State = p.State, Kind = p.Type, Lat = p.ArriveLat, Lon = p.ArriveLon, Candidates = hits.Count, Note = p.ArriveNote };
                }
            }
            var g = names?.Find(key, state);
            if (g != null) return g;
            // "Bend, Oregon" typed with a comma and no known state is tried whole above; a name with a comma inside is not otherwise cut
            return null;
        }

        public static int StateRank(string state) => state == "OR" ? 0 : state == "WA" ? 1 : state == "CA" ? 2 : 3;

        // ------------------------------------------------------------ the mod's own files, before assets are loaded

        /// <summary>Reads files of the mod itself (its folder or its .zip), for the world's first start, which runs before the
        /// game has loaded any assets (ModSystem.StartPre).</summary>
        public sealed class OwnFiles
        {
            readonly string path;
            readonly bool zip;
            public OwnFiles(string sourcePath, bool isZip) { path = sourcePath; zip = isZip; }

            public string ReadText(string rel)
            {
                if (!zip)
                {
                    string f = Path.Combine(path, rel.Replace('/', Path.DirectorySeparatorChar));
                    return File.Exists(f) ? File.ReadAllText(f, Encoding.UTF8) : null;
                }
                using var z = ZipFile.OpenRead(path);
                var e = z.GetEntry(rel);
                if (e == null) return null;
                using var r = new StreamReader(e.Open(), Encoding.UTF8);
                return r.ReadToEnd();
            }

            public List<string> List(string relFolder, string ext)
            {
                var res = new List<string>();
                relFolder = relFolder.TrimEnd('/') + "/";
                if (!zip)
                {
                    string d = Path.Combine(path, relFolder.Replace('/', Path.DirectorySeparatorChar));
                    if (Directory.Exists(d))
                        foreach (var f in Directory.GetFiles(d, "*" + ext)) res.Add(relFolder + Path.GetFileName(f));
                }
                else
                {
                    using var z = ZipFile.OpenRead(path);
                    foreach (var e in z.Entries)
                        if (e.FullName.StartsWith(relFolder, StringComparison.Ordinal) && e.FullName.EndsWith(ext, StringComparison.Ordinal) && e.FullName.IndexOf('/', relFolder.Length) < 0) res.Add(e.FullName);
                }
                res.Sort(StringComparer.Ordinal);
                return res;
            }
        }

        public static Places LoadCurated(OwnFiles files, Action<string> warn)
        {
            var places = new Places();
            foreach (var f in files.List(PlacesFolder, ".json"))
            {
                try { Places.ParseJson(files.ReadText(f), Places.StateOfFile(f), places); }
                catch (Exception e) { warn?.Invoke($"could not read {f}: {e.Message}"); }
            }
            return places;
        }
    }

    /// <summary>The GNIS names (assets/realworld/config/names/gnis-names.tsv): name, state, class letter, latitude, longitude.</summary>
    public sealed class NameIndex
    {
        sealed class Entry { public string Name, State; public char Class; public double Lat, Lon; }

        /// <summary>The class letters (tools/places/build_gnis_index.py) in the order a name's matches are preferred: a populated place first.</summary>
        public const string ClassOrder = "PSLFBCINRZTHVKAWDGE";
        static readonly Dictionary<char, string> ClassNames = new Dictionary<char, string>
        {
            ['P'] = "populated place", ['S'] = "summit", ['L'] = "lake", ['F'] = "falls", ['B'] = "bay", ['C'] = "cape", ['I'] = "island", ['N'] = "range",
            ['R'] = "reservoir", ['Z'] = "glacier", ['T'] = "crater", ['H'] = "beach", ['V'] = "valley", ['K'] = "pillar", ['A'] = "arch", ['W'] = "cliff",
            ['D'] = "rapids", ['G'] = "gap", ['E'] = "ridge",
        };

        readonly Dictionary<string, List<Entry>> byKey = new Dictionary<string, List<Entry>>(StringComparer.Ordinal);
        public int Count { get; private set; }

        public static NameIndex Parse(string text)
        {
            var idx = new NameIndex();
            if (text == null) return idx;
            foreach (var raw in text.Split('\n'))
            {
                var line = raw.TrimEnd('\r');
                if (line.Length == 0 || line[0] == '#') continue;
                var f = line.Split('\t');
                if (f.Length < 5 || f[2].Length != 1) continue;
                if (!double.TryParse(f[3], NumberStyles.Float, CultureInfo.InvariantCulture, out double lat) || !double.TryParse(f[4], NumberStyles.Float, CultureInfo.InvariantCulture, out double lon)) continue;
                string key = PlaceLookup.Key(f[0]);
                if (key.Length == 0) continue;
                if (!idx.byKey.TryGetValue(key, out var list)) idx.byKey[key] = list = new List<Entry>(1);
                list.Add(new Entry { Name = f[0], State = f[1], Class = f[2][0], Lat = lat, Lon = lon });
                idx.Count++;
            }
            return idx;
        }

        /// <summary>The best match of a (PlaceLookup.Key) name: in the state when one is given; a populated place before
        /// other kinds, then the kinds in <see cref="ClassOrder"/>, then Oregon before Washington before California.</summary>
        public PlaceLookup.Match Find(string key, string state)
        {
            if (!byKey.TryGetValue(key, out var list)) return null;
            var hits = list.Where(e => state == null || e.State == state)
                .OrderBy(e => ClassOrder.IndexOf(e.Class) is int i && i >= 0 ? i : 99).ThenBy(e => PlaceLookup.StateRank(e.State)).ToList();
            if (hits.Count == 0) return null;
            var h = hits[0];
            return new PlaceLookup.Match { From = PlaceLookup.Source.Gnis, Name = h.Name, State = h.State, Kind = ClassNames.GetValueOrDefault(h.Class, "feature"), Lat = h.Lat, Lon = h.Lon, Candidates = hits.Count };
        }
    }
}
