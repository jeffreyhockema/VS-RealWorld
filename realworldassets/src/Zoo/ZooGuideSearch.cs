using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

namespace RealWorldAssets.Zoo
{
    /// <summary>Looking things up on a guide map: what the list beside it shows, and which way and how far a thing is.</summary>
    public static class GuideSearch
    {
        /// <summary>The groups of things in the order of their tabs.</summary>
        public static readonly string[] Groups = { "animals", "birds", "plants", "trees", "woods", "stone" };

        /// <summary>The groups a map has things of.</summary>
        public static List<string> GroupsOf(GuideMap map)
        {
            var has = map.Entries.Select(e => e.Group).ToHashSet();
            return Groups.Where(has.Contains).ToList();
        }

        /// <summary>The things (indexes into the map's entries) whose names hold every word of the text: names that start with it
        /// first, then names with a word that does, then the rest, each by name. A group and a place narrow it (null, -1: all).</summary>
        public static List<int> Find(GuideMap map, string text, string group = null, int place = -1)
        {
            var words = Words(text); var hits = new List<(int rank, int i)>();
            for (int i = 0; i < map.Entries.Count; i++)
            {
                var e = map.Entries[i];
                if ((group != null && e.Group != group) || (place >= 0 && e.Place != place)) continue;
                int r = Rank(e.Name, words); if (r >= 0) hits.Add((r, i));
            }
            return hits.OrderBy(h => h.rank).ThenBy(h => map.Entries[h.i].Name, StringComparer.CurrentCultureIgnoreCase).Select(h => h.i).ToList();
        }

        /// <summary>The places whose names or notes hold every word of the text, in the map's order: the numbered ones first.</summary>
        public static List<int> FindPlaces(GuideMap map, string text)
        {
            var words = Words(text);
            return Enumerable.Range(0, map.Places.Count).Where(i => !string.IsNullOrEmpty(map.Places[i].Name) && Rank(map.Places[i].Name + " " + map.Places[i].Note, words) >= 0)
                .OrderBy(i => map.Places[i].Number > 0 ? map.Places[i].Number : int.MaxValue).ToList();
        }

        static string[] Words(string text) => Plain(text).Split(' ', StringSplitOptions.RemoveEmptyEntries);

        static int Rank(string name, string[] words)
        {
            if (words.Length == 0) return 0;
            string n = Plain(name);
            foreach (string w in words) if (!n.Contains(w)) return -1;
            return n.StartsWith(words[0]) ? 0 : (" " + n).Contains(" " + words[0]) ? 1 : 2;
        }

        /// <summary>Lower case, accents and punctuation dropped, so "stellers" finds "Steller's jay".</summary>
        static string Plain(string s)
        {
            var b = new StringBuilder();
            foreach (char c in (s ?? "").Normalize(NormalizationForm.FormD))
                if (char.IsLetterOrDigit(c)) b.Append(char.ToLowerInvariant(c));
                else if (c is '\'' or '\u2019' || CharUnicodeInfo.GetUnicodeCategory(c) == UnicodeCategory.NonSpacingMark) continue;
                else b.Append(' ');
            return b.ToString();
        }

        /// <summary>The compass direction of a step east and south: 0 north, then clockwise by eighths to 7 north-west.</summary>
        public static int Direction(double east, double south) => ((int)Math.Round(Math.Atan2(east, -south) / (Math.PI / 4)) + 8) % 8;

        /// <summary>A distance as a visitor is told it: to the block when near, to the ten when far.</summary>
        public static int Blocks(double east, double south)
        {
            double d = Math.Sqrt(east * east + south * south);
            return d < 30 ? (int)Math.Round(d) : (int)Math.Round(d / 10) * 10;
        }
    }
}
