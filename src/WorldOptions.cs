using System;
using System.Globalization;
using System.Text.RegularExpressions;
using Vintagestory.API.Datastructures;

namespace RealWorld
{
    /// <summary>
    /// A Real World world's settings: read from the world configuration when the world is made, then kept in the save
    /// (<see cref="RealWorldSystem.ParamsKey"/>) so the world generates the same way for its whole life, whatever the
    /// configuration says later.
    /// </summary>
    public sealed class WorldParams
    {
        /// <summary>The settings format: 1 the first worlds; 2 (2026-12-15) worlds whose ruin and loot choices are keyed by the building's
        /// own feature id (<see cref="RuinKeys"/>).</summary>
        public int Format = 2;
        /// <summary>
        /// How ruin walls, chimneys and loot are chosen. 1 (worlds made from Format 2): a hash of the building's stable feature id
        /// (BuildingLines.Seed), so a regenerated chunk or one made after more data was installed agrees with the old ones. 0 (worlds
        /// made before): the same code runs, so their chunks not yet generated follow the stable key and can differ from those
        /// already generated (the log says so at start).
        /// </summary>
        public int RuinKeys;
        /// <summary>
        /// The world was made with no map data installed (so sized for 4,500 m and with no spawn picked). While no chunk has been
        /// generated, each start sizes it again from the data once there is some and clears this (RealWorldSystem.TryResolvePending).
        /// </summary>
        public bool Pending;
        public double CenterLat = 44.38139, CenterLon = -123.59639;
        public double RadiusKm = 610, SpawnRadiusKm = 0;
        /// <summary>"true" (1:1 heights) or "compressed" (1:1 up to <see cref="CompressAboveM"/>, then <see cref="CompressFactor"/>).</summary>
        public string Vertical = "true";
        public double CompressAboveM = 1500, CompressFactor = 0.5;
        public int SeaLevel = 110;
        public int MapSizeX, MapSizeY, MapSizeZ;
        /// <summary>The highest data elevation (m) the height was sized for.</summary>
        public double ElevMax;
        /// <summary>Depth (m) of the open sea outside the data and the radius.</summary>
        public double OpenSeaDepthM = 20;
        /// <summary>Width (m) of the slope down to the open sea inside the radius' edge.</summary>
        public double EdgeRampM = 1500;
        /// <summary>
        /// The sea floor's rules. 0 (worlds made before real bathymetry): depths 1:1 down to the world's floor, and the
        /// radius' edge only lowers ground that is above the open sea's floor. 1 (new worlds): depths past
        /// <see cref="DeepSeaM"/> are compressed so the deepest water still fits above the world's bottom, and the radius'
        /// edge brings deeper sea floor up to the open sea's floor too, so the sea has no wall where the data ends.
        /// </summary>
        public int SeaRules;
        /// <summary>
        /// What is underground besides ores and strata: caves, what is in them, meteorites, tiled dungeons, the climate height limits of surface
        /// deposits. 0 (worlds made before 2026-12-18): at vanilla's heights or shares of the world's total height. 1 (new worlds): at vanilla's
        /// depth below the real ground, whatever the world's height (<see cref="Worldgen.UndergroundHeights"/>).
        /// </summary>
        public int HeightRules;
        /// <summary>
        /// The small streams of dry country. 0 (worlds made before 2026-12-21): every mapped stream holds water. 1 (new worlds): one that only
        /// runs at times (NHD's intermittent streams, and the small channels traced on the terrain) is a dry wash where less than
        /// <see cref="Terrain.WaterLines.DryRainMm"/> of rain falls in a year: its channel with a bed of sand and gravel, and no water.
        /// </summary>
        public int StreamRules;
        /// <summary>Depth (m below the sea's surface) from which a new world's sea floor is compressed (<see cref="SeaRules"/> 1).</summary>
        public double DeepSeaM = 40;
        public int RealRockDepthM = 10;
        /// <summary>
        /// The data elevation (m, NAVD88) that is the sea's surface (docs/FORMAT.md "Sea level"). New worlds: 1.6 m, mid to
        /// high tide on the Oregon coast (mean tide level +1.14, mean high water +2.10 at South Beach, Newport). Worlds made
        /// before keep the 1.0 m (about mean sea level) stored in their save.
        /// </summary>
        public double SeaDatumM = 1.6;
        /// <summary>Small creeks worked out from the terrain and confirmed by the wetlands map (baker's flag 4), as well as
        /// the mapped streams.</summary>
        public bool DerivedStreams = true;
        /// <summary>Roads from OpenStreetMap (ODbL: docs/DATA-LICENSES.md), with their real surfaces. A new world has them unless its form says no
        /// (<see cref="FromConfig"/>).</summary>
        public bool Roads;
        /// <summary>Railways from OpenStreetMap: ballast and rails. As <see cref="Roads"/>.</summary>
        public bool Railways;
        /// <summary>Ruins where real buildings stand (OpenStreetMap footprints, ODbL). As <see cref="Roads"/>.</summary>
        public bool Ruins;

        /// <summary>
        /// A saved world's settings. A field the save lacks keeps the default above, so a field added later must have as its default
        /// what the worlds made before it did (as <see cref="SeaRules"/>, <see cref="HeightRules"/>, <see cref="StreamRules"/> and <see cref="RuinKeys"/>), with the new worlds' value set
        /// in RealWorldSystem.CreateParams. A save without a format is from before they were numbered: 0, not this version's.
        /// </summary>
        public static WorldParams FromSave(string json)
        {
            var p = new WorldParams { Format = 0 };
            Newtonsoft.Json.JsonConvert.PopulateObject(json, p);
            return p;
        }

        /// <summary>What a new world's form asked for that needs working out at the first start (<see cref="FromConfig"/>): where
        /// (a "Start at" place, a name or an address in the location box) and how big (Auto).</summary>
        public sealed class StartRequest
        {
            /// <summary>The "Start at" dropdown's value ("custom": none).</summary>
            public string PlaceId = "custom";
            /// <summary>The location box's text when it is not coordinates (null when it was).</summary>
            public string CenterText;
            public bool AddressLookup;
            /// <summary>The radius is "auto": the first start picks it from the data that is installed.</summary>
            public bool RadiusAuto;
            public double RequestedSpawnKm;
        }

        public const string PlaceKey = "realworldPlace", AddressLookupKey = "realworldAddressLookup", ResolvedKey = "realworldResolved";
        public const string PlayStyleCode = "realworld";
        public const string CenterKey = "realworldCenter", RadiusKey = "realworldRadiusKm", SpawnRadiusKey = "realworldSpawnRadiusKm",
            VerticalKey = "realworldVertical", DerivedStreamsKey = "realworldDerivedStreams", RoadsKey = "realworldRoads", RailwaysKey = "realworldRailways", RuinsKey = "realworldRuins", RealRockDepthKey = "realworldRealRockDepth", ActiveKey = "realworldActive";

        /// <summary>
        /// Takes double quotes, backslashes and line breaks out of our settings in a world's configuration. The game writes these
        /// strings into JSON without escaping them (StringAttribute.ToJsonToken) when the single player Edit screen opens, so one
        /// such character crashes it. Worlds saved up to 0.900.0-pre.1 hold the season curve in double quotes; typed text can too.
        /// </summary>
        /// <returns>How many settings were changed.</returns>
        public static int MakeJsonSafe(ITreeAttribute wc)
        {
            if (wc == null) return 0;
            var fixes = new System.Collections.Generic.List<(string Key, string Value)>();
            foreach (var kv in wc)
            {
                if (!kv.Key.StartsWith("realworld", StringComparison.Ordinal) || kv.Value is not StringAttribute s || s.value == null) continue;
                string safe = s.value.Replace('"', '\'').Replace('\\', '/').Replace('\r', ' ').Replace('\n', ' ');
                if (safe != s.value) fixes.Add((kv.Key, safe));
            }
            foreach (var (key, value) in fixes) wc.SetString(key, value);
            return fixes.Count;
        }

        /// <summary>A new world's width and length (blocks) for a radius: the circle plus 4 km of open sea each way, in whole regions.</summary>
        public static int MapSizeFor(double radiusKm) => (int)Math.Ceiling((2 * radiusKm * 1000 + 8192) / 512.0) * 512;

        /// <summary>The radius range of the world form (worldconfig.json), km.</summary>
        public const double MinRadiusKm = 5, MaxRadiusKm = 1000;

        /// <param name="problem">What was unreadable or out of range and was fixed up (null when nothing was); the world
        /// then uses the fixed value, so players are told (RealWorldSystem.TellDataStatus).</param>
        /// <param name="req">What is left to resolve at the first start: a place, name or address for the centre, and Auto for the
        /// radius (the parameters then hold the defaults, 100 km, until the system fills them in). A coordinate centre and a numeric
        /// radius are read here, exactly as before.</param>
        public static WorldParams FromConfig(ITreeAttribute wc, out string problem, out StartRequest req)
        {
            var problems = new System.Collections.Generic.List<string>();
            var p = new WorldParams();
            req = new StartRequest();
            string place = wc?.GetString(PlaceKey, null);
            if (!string.IsNullOrWhiteSpace(place)) req.PlaceId = place.Trim();
            req.AddressLookup = wc?.GetAsBool(AddressLookupKey, false) ?? false;
            string center = wc?.GetString(CenterKey, null);
            if (!string.IsNullOrWhiteSpace(center))
            {
                if (TryParseLatLon(center, out double lat, out double lon)) { p.CenterLat = lat; p.CenterLon = lon; }
                else req.CenterText = center.Trim();
            }
            string rad = wc != null && wc.HasAttribute(RadiusKey) ? Convert.ToString(wc[RadiusKey]?.GetValue(), CultureInfo.InvariantCulture) : null;
            bool auto = string.IsNullOrWhiteSpace(rad) || rad.Trim().Equals("auto", StringComparison.OrdinalIgnoreCase);
            if (!auto && !(double.TryParse(rad, NumberStyles.Float, CultureInfo.InvariantCulture, out double km) && double.IsFinite(km)))
            {
                // not this class's 610 km: that is most of the data there is, for a slip of the pen in serverconfig.json
                problems.Add($"Could not read the radius '{rad}'; using auto.");
                auto = true;
            }
            if (auto)
            {
                req.RadiusAuto = true;
                p.RadiusKm = 100;
            }
            else p.RadiusKm = Num(wc, RadiusKey, p.RadiusKm, MinRadiusKm, MaxRadiusKm, "radius", problems);
            p.SpawnRadiusKm = Num(wc, SpawnRadiusKey, p.SpawnRadiusKm, 0, req.RadiusAuto ? MaxRadiusKm : p.RadiusKm, "spawn radius", problems);
            req.RequestedSpawnKm = p.SpawnRadiusKm;
            p.RealRockDepthM = (int)Num(wc, RealRockDepthKey, p.RealRockDepthM, 0, 1000, "real rock depth", problems);
            string v = wc?.GetString(VerticalKey, "true")?.Trim().ToLowerInvariant();
            p.Vertical = v == "compressed" ? "compressed" : "true";
            p.DerivedStreams = wc?.GetAsBool(DerivedStreamsKey, true) ?? true;
            p.Roads = wc?.GetAsBool(RoadsKey, true) ?? true;
            p.Railways = wc?.GetAsBool(RailwaysKey, true) ?? true;
            p.Ruins = wc?.GetAsBool(RuinsKey, true) ?? true;
            problem = problems.Count == 0 ? null : string.Join(" ", problems);
            return p;
        }

        /// <summary>A numeric setting: its default when absent; the default (and a problem) when unreadable or not finite;
        /// clamped to the range (and a problem) when outside it.</summary>
        static double Num(ITreeAttribute wc, string key, double def, double min, double max, string what, System.Collections.Generic.List<string> problems)
        {
            if (wc == null || !wc.HasAttribute(key)) return def;
            var a = wc[key];
            string s = Convert.ToString(a?.GetValue(), CultureInfo.InvariantCulture);   // a number from serverconfig.json, in any locale
            if (!double.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out double d) || !double.IsFinite(d))
            {
                problems.Add(FormattableString.Invariant($"Could not read the {what} '{s}'; using {def:0.##}."));
                return def;
            }
            double c = Math.Clamp(d, min, max);
            if (c != d) problems.Add(FormattableString.Invariant($"The {what} {d:0.##} is outside {min:0.##} to {max:0.##}; using {c:0.##}."));
            return c;
        }

        /// <summary>
        /// Reads "44.38139, -123.59639" (what Google Maps shows when you click a place), "44.38139 -123.59639", "44.381 N 123.596 W"
        /// (letters before or after each number), a comma as the decimal mark ("44,37918 -123,73047"), or degrees, minutes and
        /// seconds ("44°22'45.0\"N 123°43'49.7\"W").
        /// </summary>
        public static bool TryParseLatLon(string s, out double lat, out double lon)
        {
            lat = lon = 0;
            if (string.IsNullOrWhiteSpace(s)) return false;
            // the minus signs web pages put in copied coordinates (U+2212, U+2012, U+2013): without this "−123.59" read as +123.59
            s = s.Replace('\u2212', '-').Replace('\u2012', '-').Replace('\u2013', '-');
            s = s.Trim();
            var dms = Regex.Matches(s, @"(\d+(?:\.\d+)?)\s*°\s*(?:(\d+(?:\.\d+)?)\s*['′]\s*)?(?:(\d+(?:\.\d+)?)\s*(?:""|″|'')\s*)?([NSEWnsew])");
            if (dms.Count != 2 && Regex.IsMatch(s, @"^\s*[NSEWnsew]\s*\d"))
            {
                // the letter first ("N44°22'45\" W123°43'49\""): the same with each letter moved after its degrees
                string moved = Regex.Replace(s, @"([NSEWnsew])\s*(\d+(?:\.\d+)?\s*°(?:\s*\d+(?:\.\d+)?\s*['′])?(?:\s*\d+(?:\.\d+)?\s*(?:""|″|''))?)", "$2$1");
                var dms2 = Regex.Matches(moved, @"(\d+(?:\.\d+)?)\s*°\s*(?:(\d+(?:\.\d+)?)\s*['′]\s*)?(?:(\d+(?:\.\d+)?)\s*(?:""|″|'')\s*)?([NSEWnsew])");
                if (dms2.Count == 2) dms = dms2;
            }
            if (dms.Count == 2)
            {
                double[] vals = new double[2];
                bool latFirst = char.ToUpperInvariant(dms[0].Groups[4].Value[0]) is 'N' or 'S';
                for (int k = 0; k < 2; k++)
                {
                    var m = dms[k];
                    double d = double.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture);
                    if (m.Groups[2].Success) d += double.Parse(m.Groups[2].Value, CultureInfo.InvariantCulture) / 60;
                    if (m.Groups[3].Success) d += double.Parse(m.Groups[3].Value, CultureInfo.InvariantCulture) / 3600;
                    char h = char.ToUpperInvariant(m.Groups[4].Value[0]);
                    if (h == 'S' || h == 'W') d = -d;
                    vals[k] = d;
                }
                lat = latFirst ? vals[0] : vals[1];
                lon = latFirst ? vals[1] : vals[0];
                return Math.Abs(lat) <= 90 && Math.Abs(lon) <= 180;
            }
            // a comma as the decimal mark ("44,37918 -123,73047"): only for two whitespace-separated numbers and no point
            if (s.IndexOf('.') < 0 && Regex.IsMatch(s, @"\d,\d") && Regex.Split(s, @"\s+").Length == 2)
                s = Regex.Replace(s, @"(\d),(\d)", "$1.$2");
            // plain numbers, each with an optional N/S/E/W letter before or after it ("44.379 N, 123.730 W")
            var toks = Regex.Matches(s, @"(?<![A-Za-z])[NSEWnsew](?![A-Za-z])|[-+]?\d+(?:\.\d+)?");
            var vals2 = new System.Collections.Generic.List<double>();
            var hemis = new System.Collections.Generic.List<char>();
            var claimed = new bool[toks.Count];
            for (int i = 0; i < toks.Count; i++)
            {
                string t = toks[i].Value;
                if (char.IsLetter(t[0])) continue;
                char h = '\0';
                if (i > 0 && char.IsLetter(toks[i - 1].Value[0]) && !claimed[i - 1]) { claimed[i - 1] = true; h = char.ToUpperInvariant(toks[i - 1].Value[0]); }
                else if (i + 1 < toks.Count && char.IsLetter(toks[i + 1].Value[0]) && !claimed[i + 1]) { claimed[i + 1] = true; h = char.ToUpperInvariant(toks[i + 1].Value[0]); }
                double d = double.Parse(t, CultureInfo.InvariantCulture);
                if (h == 'S' || h == 'W') d = -Math.Abs(d);
                vals2.Add(d);
                hemis.Add(h);
            }
            if (vals2.Count != 2) return false;
            int letters = (hemis[0] != '\0' ? 1 : 0) + (hemis[1] != '\0' ? 1 : 0);
            for (int i = 0; i < claimed.Length; i++)
                if (char.IsLetter(toks[i].Value[0]) && !claimed[i]) return false;
            if (letters == 0) { lat = vals2[0]; lon = vals2[1]; }
            else if (letters == 2)
            {
                bool firstIsLat = hemis[0] is 'N' or 'S';
                if (firstIsLat == (hemis[1] is 'N' or 'S')) return false;
                lat = firstIsLat ? vals2[0] : vals2[1];
                lon = firstIsLat ? vals2[1] : vals2[0];
            }
            else return false;
            return Math.Abs(lat) <= 90 && Math.Abs(lon) <= 180;
        }
    }
}
