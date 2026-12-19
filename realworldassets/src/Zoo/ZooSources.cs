using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// Which mod a thing in the museum comes from (docs/zoo/MUSEUM.md): a short name on its label, and on the key
    /// board in the museum's entrance the full name and the makers of every mod shown. Outdoors no sign names a mod.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        sealed record ModSource(string Short, string Full, string By);

        Dictionary<string, ModSource> sources;
        /// <summary>The mods the labels name; filled as the labels are written.</summary>
        readonly HashSet<ModSource> shownSources = new();

        ModSource SourceOf(string code)
        {
            string domain = new AssetLocation(code).Domain;
            if (sources == null)
            {
                sources = new();
                try
                {
                    var j = JObject.Parse(api.Assets.TryGet(new AssetLocation("realworldassets", "config/zoo/sources.json")).ToText());
                    foreach (var s in (JArray)j["sources"])
                    {
                        var m = new ModSource((string)s["short"], (string)s["full"], (string)s["by"]);
                        foreach (var d in (JArray)s["domains"]) sources[(string)d] = m;
                    }
                }
                catch (Exception e) { Warn("config/zoo/sources.json could not be read: " + e.Message); }
            }
            if (sources.TryGetValue(domain, out var known)) return known;
            var info = api.ModLoader.GetMod(domain)?.Info;
            string name = info?.Name ?? Pretty(domain);
            api.Logger.Notification("[zoo] the mod {0} is not in config/zoo/sources.json; the labels call it {1}", domain, name);
            return sources[domain] = new ModSource(name, name, info?.Authors is { Count: > 0 } au ? string.Join(", ", au) : "");
        }

        /// <summary>An indoor label's text: the name, and the mod under it (noted for the mod key).</summary>
        string WithSource(string name, string code)
        {
            var s = SourceOf(code);
            shownSources.Add(s);
            return name + "\n" + s.Short;
        }

        /// <summary>The mod key's panels on a board, two to a row: each mod's short name, its full name and its makers.</summary>
        /// <param name="u">The middle column, in the cells before the board; the reader stands north of it in the plan.</param>
        void KeyPanels(int u, int top, int v, int rows)
        {
            if (shownSources.Count == 0) return;
            var order = sources.Values.Distinct().ToList();
            var list = shownSources.OrderBy(order.IndexOf).ToList();
            for (int i = 0; i < list.Count; i++)
            {
                if (i / 2 >= rows) { Warn($"mod key: no room for {list[i].Short}"); break; }
                var s = list[i];
                OnWall("realworldassets:zoopanel-list-wall", u + (i % 2 == 0 ? 1 : -1), top - i / 2, v, "south",
                    s.Short.ToUpperInvariant() + "\n" + s.Full + (s.By.Length > 0 ? "\nby " + s.By : ""), ListBox);
            }
        }
    }
}
