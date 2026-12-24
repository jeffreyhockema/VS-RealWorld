using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading;
using Newtonsoft.Json.Linq;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// What other mods ask to have put in the ruins (docs/RUINLOOT-CONTRACT.md): each ships
    /// <c>assets/&lt;domain&gt;/config/realworld-ruinloot.json</c> with item codes, the kinds of building and a chance per building.
    /// Read once, when the world generator starts; <see cref="RuinLoot"/> places what <see cref="Roll"/> gives. Neither mod
    /// refers to the other's code, and a code that does not exist is skipped.
    /// </summary>
    public sealed class ModRuinLoot
    {
        public const string AssetPath = "config/realworld-ruinloot.json";
        /// <summary>The world setting that multiplies every other mod's chances (0: none of their loot).</summary>
        public const string WorldKey = "realworldModLoot";
        public const int Version = 1;

        const int House = 1, Apartments = 2, Small = 4, Big = 8, Commercial = 16, Industrial = 32, Farm = 64, Civic = 128;
        static readonly Dictionary<string, int> KindBits = new(StringComparer.Ordinal)
        {
            ["home"] = House | Apartments | Small, ["house"] = House, ["apartments"] = Apartments, ["small"] = Small, ["big"] = Big,
            ["commercial"] = Commercial, ["industrial"] = Industrial, ["farm"] = Farm, ["civic"] = Civic,
        };
        /// <summary>The bits over the classes': what the building was (<see cref="BuildingUses.Names"/>), beside its class.</summary>
        const int UseShift = 8;

        static ModRuinLoot()
        {
            for (int k = 0; k < BuildingUses.Names.Length; k++) KindBits[BuildingUses.Names[k]] = 1 << (UseShift + k);
        }

        /// <summary>Whether any entry asks for a building by its use, so that the uses are needed.</summary>
        public bool NeedsUses => Entries.Exists(e => e.Kinds >> UseShift != 0);

        /// <summary>The kinds a footprint is, as bits, from its class, its area (m²) and its uses.</summary>
        public static int KindsOf(byte cls, double area, int uses = 0) => uses << UseShift | cls switch
        {
            BuildingLines.ClassHouse => House,
            BuildingLines.ClassApartments => Apartments,
            BuildingLines.ClassCommercial => Commercial,
            BuildingLines.ClassIndustrial => Industrial,
            BuildingLines.ClassFarm => Farm,
            BuildingLines.ClassCivic => Civic,
            _ => area > 400 ? Big : Small,
        };

        /// <summary>One stack attribute: always the same value, or a number between two.</summary>
        public sealed class Attr
        {
            public string Key;
            public IAttribute Fixed;
            public double Min, Max;
            public bool Whole;
        }

        public sealed class Entry
        {
            public string Domain, Code, Group;
            /// <summary>The entry's own number for the hash: its mod and its place in the file.</summary>
            public int Key;
            public int Kinds;
            public double Chance;
            /// <summary><see cref="Chance"/> times the settings, 0 to 1 (<see cref="ApplySettings"/>).</summary>
            public double Scaled;
            public int Min = 1, Max = 1;
            public readonly List<string> ScaleBy = new();
            public readonly List<Attr> Attributes = new();
            /// <summary>What may lie beside this one when it is found, such as a gun's rounds; each has a chance of its own.</summary>
            public readonly List<Entry> With = new();
            public CollectibleObject Item;
            public long Placed;
        }

        /// <summary>One thing a building holds.</summary>
        public readonly struct Find
        {
            public readonly Entry Entry;
            public readonly int Seed;
            internal Find(Entry e, int seed) { Entry = e; Seed = seed; }

            /// <summary>How many, from the building's hash.</summary>
            public int Size => Between(Entry.Min, Entry.Max, WorldgenHash.Unit(Seed, Entry.Key, 0, 951));

            /// <summary>Sets the entry's stack attributes, the numbers between two values from the building's hash.</summary>
            public void SetAttributes(ITreeAttribute to)
            {
                for (int k = 0; k < Entry.Attributes.Count; k++)
                {
                    var a = Entry.Attributes[k];
                    if (a.Fixed != null) { to[a.Key] = a.Fixed.Clone(); continue; }
                    double u = WorldgenHash.Unit(Seed, Entry.Key, k, 952);
                    if (a.Whole) to.SetInt(a.Key, Between((int)a.Min, (int)a.Max, u));
                    else to.SetFloat(a.Key, (float)(a.Min + (a.Max - a.Min) * u));
                }
            }

            static int Between(int min, int max, double u) => (int)Math.Min(max, min + Math.Floor(u * ((double)max - min + 1)));

            /// <summary>The stack to put in a chest (null when the item does not exist).</summary>
            public ItemStack Stack()
            {
                if (Entry.Item == null) return null;
                var st = new ItemStack(Entry.Item);
                st.StackSize = Math.Clamp(Size, 1, Math.Max(1, Entry.Item.MaxStackSize));
                SetAttributes(st.Attributes);
                return st;
            }
        }

        public readonly List<Entry> Entries;
        public long Finds, Lost;

        public ModRuinLoot(List<Entry> entries) => Entries = entries;

        /// <summary>Every installed mod's file, its items looked up and its settings applied, with a line in the log for each.</summary>
        public static ModRuinLoot Load(ICoreAPI api)
        {
            var log = api.Logger;
            var all = new List<Entry>();
            foreach (var asset in api.Assets.GetMany(AssetPath).Where(a => a.Location.Path == AssetPath).OrderBy(a => a.Location.Domain, StringComparer.Ordinal))
            {
                string domain = asset.Location.Domain;
                var problems = new List<string>();
                var list = Parse(domain, asset.ToText(), problems);
                foreach (var e in list.SelectMany(e => e.With.Prepend(e)))
                {
                    var code = new AssetLocation(e.Code);
                    e.Item = api.World.GetItem(code);
                    if (e.Item == null && api.World.GetBlock(code) is { Id: not 0 } bl) e.Item = bl;
                }
                var missing = list.SelectMany(e => e.With.Prepend(e)).Where(e => e.Item == null).Select(e => e.Code).Distinct().ToList();
                if (missing.Count > 0) problems.Add("no such item or block: " + string.Join(", ", missing));
                list.RemoveAll(e => e.Item == null);
                foreach (var e in list) e.With.RemoveAll(w => w.Item == null);
                all.AddRange(list);
                log.Notification("Real World: ruin loot: {0} entries from {1}.", list.Count, domain);
                foreach (var p in problems) log.Warning("Real World: ruin loot: {0}: {1}", asset.Location, p);
            }
            var loot = new ModRuinLoot(all);
            loot.ApplySettings(api.World.Config);
            if (all.Count > 0 && all.All(e => e.Scaled <= 0)) log.Notification("Real World: ruin loot: other mods' loot is turned off by the settings.");
            return loot;
        }

        /// <summary>Works out each entry's chance from this world's settings: ours for all of them, and those the entry names.</summary>
        public void ApplySettings(ITreeAttribute config)
        {
            double all = Number(config, WorldKey);
            foreach (var e in Entries)
            {
                double c = e.Chance * all;
                foreach (var key in e.ScaleBy) c *= Number(config, key);
                e.Scaled = Math.Clamp(c, 0, 1);
                // beside a find: our setting has already counted for the find itself
                foreach (var w in e.With) w.Scaled = Math.Clamp(w.ScaleBy.Aggregate(w.Chance, (x, k) => x * Number(config, k)), 0, 1);
            }
        }

        /// <summary>A multiplier in the world's configuration, whichever type it was saved as: 1 when it is absent or unreadable, never under 0.</summary>
        static double Number(ITreeAttribute config, string key)
        {
            if (config == null || !config.HasAttribute(key)) return 1;
            string s = Convert.ToString(config[key]?.GetValue(), CultureInfo.InvariantCulture);
            if (bool.TryParse(s, out bool on)) return on ? 1 : 0;
            return double.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out double d) && double.IsFinite(d) ? Math.Max(0, d) : 1;
        }

        /// <summary>What a building of these kinds holds, from its hash; null when nothing, as nearly always. Of one mod's entries in the
        /// same group, the first that wins; what comes with a find takes the place of a loose one of its group, so that a gun has its own
        /// rounds beside it and no others.</summary>
        public List<Find> Roll(int seed, int kinds)
        {
            List<Find> won = null;
            foreach (var e in Entries)
            {
                if ((e.Kinds & kinds) == 0 || e.Scaled <= 0 || WorldgenHash.Unit(seed, e.Key, 0, 950) >= e.Scaled) continue;
                if (won != null && e.Group != null && won.Exists(w => w.Entry.Group == e.Group && w.Entry.Domain == e.Domain)) continue;
                (won ??= new List<Find>()).Add(new Find(e, seed));
            }
            if (won == null || !won.Exists(f => f.Entry.With.Count > 0)) return won;
            // a gun and its rounds go first, so that a full chest leaves out something else
            var first = new List<Find>(); var beside = new List<Find>();
            foreach (var f in won)
            {
                if (f.Entry.With.Count > 0) first.Add(f);
                foreach (var w in f.Entry.With)
                {
                    if (w.Scaled <= 0 || WorldgenHash.Unit(seed, w.Key, 0, 950) >= w.Scaled) continue;
                    if (w.Group != null && beside.Exists(o => SameGroup(o.Entry, w))) continue;
                    var b = new Find(w, seed);
                    beside.Add(b); first.Add(b);
                }
            }
            first.AddRange(won.Where(f => f.Entry.With.Count == 0 && !beside.Exists(o => SameGroup(o.Entry, f.Entry))));
            return first;
        }

        static bool SameGroup(Entry a, Entry b) => a.Group != null && a.Group == b.Group && a.Domain == b.Domain;

        /// <summary>For /rw stats: what was placed, by mod.</summary>
        public string Describe()
        {
            if (Entries.Count == 0) return "none asked for";
            var by = Entries.GroupBy(e => e.Domain).Select(g => $"{g.Key} {g.Sum(e => Interlocked.Read(ref e.Placed) + e.With.Sum(w => Interlocked.Read(ref w.Placed)))}");
            return $"{Interlocked.Read(ref Finds)} finds ({string.Join(", ", by)}), {Interlocked.Read(ref Lost)} with no room";
        }

        // ------------------------------------------------------------------ reading

        /// <summary>One mod's file. An entry that cannot be used is left out, and said so in <paramref name="problems"/>.</summary>
        public static List<Entry> Parse(string domain, string json, List<string> problems)
        {
            var list = new List<Entry>();
            JObject root;
            try { root = JObject.Parse(json.TrimStart('\uFEFF')); }
            catch (Exception e) { problems.Add("not readable as JSON, so nothing is taken from it: " + e.Message); return list; }
            int? version = root["version"] is JValue { Type: JTokenType.Integer } v ? (int)v : null;
            if (version != Version)
            {
                problems.Add($"it has version {root["version"]?.ToString() ?? "(none)"}, and this Real World reads version {Version}, so nothing is taken from it");
                return list;
            }
            if (root["entries"] is not JArray entries) { problems.Add("it has no list of entries"); return list; }
            var unknown = new SortedSet<string>(StringComparer.Ordinal);
            for (int k = 0; k < entries.Count; k++)
            {
                try
                {
                    if (entries[k] is not JObject o) throw new FormatException("it is not an object");
                    list.Add(ReadEntry(domain, k, o, unknown));
                }
                catch (Exception e) { problems.Add($"entry {k + 1} is left out: {e.Message}"); }
            }
            if (unknown.Count > 0) problems.Add("unknown kinds of building, which match nothing: " + string.Join(", ", unknown));
            return list;
        }

        static Entry ReadEntry(string domain, int index, JObject o, SortedSet<string> unknown)
        {
            var e = ReadThing(domain, KeyOf(domain, index), o);
            if (o["kinds"] is not JArray kinds || kinds.Count == 0) throw new FormatException("it has no kinds");
            foreach (var t in kinds)
            {
                string kind = Text(t) ?? "?";
                if (KindBits.TryGetValue(kind, out int bits)) e.Kinds |= bits;
                else unknown.Add(kind);
            }
            if (o["with"] == null) return e;
            if (o["with"] is not JArray with) throw new FormatException("its with is not a list");
            for (int k = 0; k < with.Count; k++)
            {
                if (with[k] is not JObject w) throw new FormatException("its with holds something that is not an object");
                try { e.With.Add(ReadThing(domain, KeyOf(domain + "/with/" + index, k), w)); }
                catch (FormatException x) { throw new FormatException($"in its with, number {k + 1}: {x.Message}"); }
            }
            return e;
        }

        /// <summary>What an entry and the things in its "with" have in common.</summary>
        static Entry ReadThing(string domain, int number, JObject o)
        {
            var e = new Entry { Domain = domain, Key = number, Code = Text(o["code"]), Group = Text(o["group"]) };
            if (e.Code == null) throw new FormatException("it has no code");
            if (!e.Code.Contains(':')) e.Code = domain + ":" + e.Code;
            e.Chance = Num(o["chance"], "chance");
            if (e.Chance < 0 || e.Chance > 1) throw new FormatException("its chance is not between 0 and 1");
            e.Min = o["min"] == null ? 1 : (int)Num(o["min"], "min");
            e.Max = o["max"] == null ? Math.Max(1, e.Min) : (int)Num(o["max"], "max");
            if (e.Min < 1 || e.Max < e.Min) throw new FormatException("its min and max are not a stack size");
            if (o["scaleBy"] is JArray keys) e.ScaleBy.AddRange(keys.Select(Text).Where(s => s != null));
            else if (Text(o["scaleBy"]) is string key) e.ScaleBy.Add(key);
            if (o["attributes"] is JObject attrs)
                foreach (var p in attrs.Properties()) e.Attributes.Add(ReadAttr(p));
            return e;
        }

        static Attr ReadAttr(JProperty p)
        {
            var a = new Attr { Key = p.Name };
            switch (p.Value.Type)
            {
                case JTokenType.Integer: a.Fixed = new IntAttribute((int)p.Value); break;
                case JTokenType.Float: a.Fixed = new FloatAttribute((float)p.Value); break;
                case JTokenType.String: a.Fixed = new StringAttribute((string)p.Value); break;
                case JTokenType.Boolean: a.Fixed = new BoolAttribute((bool)p.Value); break;
                case JTokenType.Object:
                    a.Min = Num(p.Value["min"], p.Name + ".min");
                    a.Max = Num(p.Value["max"], p.Name + ".max");
                    a.Whole = p.Value["int"] is JValue { Type: JTokenType.Boolean } w && (bool)w;
                    if (a.Max < a.Min) throw new FormatException($"attribute {p.Name}: max is under min");
                    break;
                default: throw new FormatException($"attribute {p.Name} is not a number, text, true or false, or a min and max");
            }
            return a;
        }

        static string Text(JToken t) => t is JValue { Type: JTokenType.String } v && !string.IsNullOrWhiteSpace((string)v) ? ((string)v).Trim() : null;

        static double Num(JToken t, string what)
        {
            if (t is JValue { Type: JTokenType.Integer or JTokenType.Float } v && double.IsFinite((double)v)) return (double)v;
            throw new FormatException($"its {what} is not a number");
        }

        /// <summary>The same on every machine and in every session (string.GetHashCode is not).</summary>
        static int KeyOf(string domain, int index)
        {
            unchecked
            {
                uint h = 2166136261;
                foreach (char c in domain) h = (h ^ c) * 16777619;
                return (int)((h ^ (uint)index) * 16777619);
            }
        }
    }
}
