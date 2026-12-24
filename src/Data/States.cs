using System;
using System.Collections.Generic;

namespace RealWorld.Data
{
    /// <summary>
    /// The states Real World has map data and place names for: the one list to add a state to (with its places file, its names in
    /// gnis-names.tsv and its data release). The order is the preference when a name is in several states.
    /// </summary>
    public static class States
    {
        public sealed class State
        {
            public string Code, Name;
            /// <summary>Other ways people write it in the location box.</summary>
            public string[] Aliases = Array.Empty<string>();
        }

        public static readonly State[] All =
        {
            new State { Code = "OR", Name = "Oregon", Aliases = new[] { "Ore" } },
            new State { Code = "WA", Name = "Washington", Aliases = new[] { "Wash" } },
            new State { Code = "CA", Name = "California", Aliases = new[] { "Calif" } },
            new State { Code = "NV", Name = "Nevada", Aliases = new[] { "Nev" } },
            new State { Code = "ID", Name = "Idaho", Aliases = new[] { "Ida" } },
        };

        static readonly Dictionary<string, int> index = Build();

        static Dictionary<string, int> Build()
        {
            var d = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
            for (int i = 0; i < All.Length; i++)
            {
                d[All[i].Code] = i;
                d[All[i].Name] = i;
                foreach (var a in All[i].Aliases) d[a] = i;
            }
            return d;
        }

        /// <summary>The two letters of a state written as its code, its name or a short form; null for anything else.</summary>
        public static string CodeOf(string text) => text != null && index.TryGetValue(text.Trim(), out int i) ? All[i].Code : null;

        /// <summary>The state's place in <see cref="All"/>; one past the end for a state that is not in it.</summary>
        public static int Rank(string code) => code != null && index.TryGetValue(code, out int i) ? i : All.Length;

        /// <summary>"Oregon, Washington, California, Nevada and Idaho".</summary>
        public static string List()
        {
            var names = Array.ConvertAll(All, s => s.Name);
            return names.Length < 2 ? string.Concat(names) : string.Join(", ", names, 0, names.Length - 1) + " and " + names[^1];
        }
    }
}
