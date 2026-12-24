using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;

namespace RealWorld.Data
{
    /// <summary>
    /// The named places of every file in any domain's config/places/ (one per state: Real World ships Oregon's and
    /// Washington's), and of a config/places.json if a mod still has one: well-known public towns and landmarks, for the
    /// coordinate box's "near ..." and the cheat menu's teleport list. Read on both sides (the assets reach the client too),
    /// in the same order on both (by domain, then path; the server sends one flag per place, in this order).
    /// </summary>
    public sealed class Places
    {
        public sealed class Place
        {
            public string Name, Type, Source;
            /// <summary>The state's two letters (OR, WA, CA) from the file's name (config/places/oregon.json); null for a file of another name.</summary>
            public string State;
            public double Lat, Lon;
            /// <summary>Where the teleport puts you (places.json "arrive": {lat, lon, note}): a viewpoint for a place whose own
            /// point is no place to stand, such as a lake's middle. The place's own point when not given.</summary>
            public double ArriveLat, ArriveLon;
            public string ArriveNote;
        }

        public static readonly string[] Types = { "city", "town", "landmark", "peak", "bay", "lake", "park" };

        public readonly List<Place> All = new List<Place>();

        /// <summary>A hash of the place names in order (FNV-1a over their UTF-8 bytes; never 0), the same on every machine and run, to
        /// tell whether two sides hold the same list.</summary>
        public static long ListHash(IEnumerable<string> names)
        {
            ulong h = 14695981039346656037;
            foreach (var name in names)
            {
                foreach (byte b in System.Text.Encoding.UTF8.GetBytes(name ?? "")) { h ^= b; h *= 1099511628211; }
                h ^= 0xFF; h *= 1099511628211;   // the end of a name: ("ab","c") and ("a","bc") differ
            }
            long r = unchecked((long)h);
            return r == 0 ? 1 : r;
        }

        public long Hash => ListHash(All.Select(p => p.Name));

        public static Places Load(ICoreAPI api)
        {
            var places = new Places();
            var assets = api.Assets.GetMany(FolderPath)
                .Where(a => a.Location.Path.EndsWith(".json", StringComparison.Ordinal))
                .Concat(api.Assets.GetMany(AssetPath).Where(a => a.Location.Path == AssetPath))
                .GroupBy(a => a.Location.ToString()).Select(g => g.First())
                .OrderBy(a => a.Location.Domain, StringComparer.Ordinal).ThenBy(a => a.Location.Path, StringComparer.Ordinal).ToList();
            if (assets.Count == 0) api.Logger.Notification("Real World: no config/places/ files; no named places.");
            foreach (var asset in assets) Read(api, asset, places);
            return places;
        }

        /// <summary>The folder of the per-state place files.</summary>
        public const string FolderPath = "config/places/";
        /// <summary>The single place file a mod may still have (the older layout).</summary>
        public const string AssetPath = "config/places.json";

        /// <summary>The state letters of a place file by its name (<c>oregon.json</c> gives OR), null for any other file.</summary>
        public static string StateOfFile(string path)
        {
            string name = System.IO.Path.GetFileNameWithoutExtension(path ?? "").Replace('-', ' ');
            string code = States.CodeOf(name);
            // the full name only: "or.json" or "wash.json" is not a state's file
            return code != null && string.Equals(States.All[States.Rank(code)].Name, name, StringComparison.OrdinalIgnoreCase) ? code : null;
        }

        static void Read(ICoreAPI api, IAsset asset, Places places)
        {
            try { ParseJson(asset.ToText(), StateOfFile(asset.Location.Path), places); }
            catch (Exception e)
            {
                api.Logger.Error("Real World: could not read {0}: {1}", asset.Location, e.Message);
            }
        }

        /// <summary>Adds the places of one file's text (used by the game's asset loading and by the world's first start, which
        /// reads the mod's own files before assets are loaded).</summary>
        public static void ParseJson(string json, string state, Places places)
        {
            {
                var root = JObject.Parse(json);
                foreach (var t in (JArray)root["places"] ?? new JArray())
                {
                    var p = new Place
                    {
                        Name = (string)t["name"],
                        Type = (string)t["type"] ?? "landmark",
                        Source = (string)t["source"],
                        State = state,
                        Lat = (double?)t["lat"] ?? double.NaN,
                        Lon = (double?)t["lon"] ?? double.NaN,
                    };
                    if (string.IsNullOrWhiteSpace(p.Name) || double.IsNaN(p.Lat) || double.IsNaN(p.Lon)) continue;
                    p.ArriveLat = p.Lat; p.ArriveLon = p.Lon;
                    if (t["arrive"] is JObject arrive && (double?)arrive["lat"] is double alat && (double?)arrive["lon"] is double alon)
                    {
                        p.ArriveLat = alat; p.ArriveLon = alon;
                        p.ArriveNote = (string)arrive["note"];
                    }
                    places.All.Add(p);
                }
            }
        }

        /// <summary>The eight-point compass direction of a vector (x east, z south) such as "NW".</summary>
        public static string Compass(double dx, double dz)
        {
            string[] names = { "N", "NE", "E", "SE", "S", "SW", "W", "NW" };
            double deg = Math.Atan2(dx, -dz) * 180 / Math.PI;
            int i = (int)Math.Round(((deg % 360) + 360) % 360 / 45) % 8;
            return names[i];
        }
    }
}
