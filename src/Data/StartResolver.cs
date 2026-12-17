using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Net.Http;
using System.Threading;
using Newtonsoft.Json.Linq;

namespace RealWorld.Data
{
    /// <summary>What a new world's centre came to, and how (one log line), and what to tell the players when it fell back.</summary>
    public sealed class StartResolution
    {
        public double Lat, Lon;
        /// <summary>"place", "name", "address", "coordinates" or "default".</summary>
        public string Kind;
        /// <summary>For the log: what was matched.</summary>
        public string How;
        /// <summary>Set when the centre fell back to the default: what the player must be told.</summary>
        public string Problem;
    }

    /// <summary>
    /// The new world's centre from the form: the "Start at" place, else coordinates, else a place name (offline), else an address
    /// (US Census Bureau, online, only when the player asked), else the default centre. Runs once, when the world is made; the
    /// result is saved with the world and never worked out again.
    /// </summary>
    public static class StartResolver
    {
        public const string CustomPlace = "custom";

        /// <param name="geocode">Looks an address up online (null: no lookup); returns false when nothing matched or it failed, with the reason in <c>why</c>.</param>
        public static StartResolution Resolve(string placeId, string centerText, bool addressLookup, double defLat, double defLon,
            Places curated, NameIndex names, GeocodeDelegate geocode)
        {
            placeId = (placeId ?? CustomPlace).Trim();
            if (placeId.Length > 0 && !placeId.Equals(CustomPlace, StringComparison.OrdinalIgnoreCase))
            {
                var hit = PlaceLookup.DropdownEntries(curated ?? new Places()).FirstOrDefault(e => e.Id == placeId);
                if (hit.Place != null)
                    return new StartResolution { Lat = hit.Place.ArriveLat, Lon = hit.Place.ArriveLon, Kind = "place",
                        How = FormattableString.Invariant($"the 'Start at' place '{hit.Place.Name}' ({hit.Place.State}), {(hit.Place.ArriveNote != null ? "its arrival point (" + hit.Place.ArriveNote + ")" : "its point")}") };
                // a place that is no longer in the lists: say so, and go on with the box below
            }
            string unknownPlace = placeId.Length > 0 && !placeId.Equals(CustomPlace, StringComparison.OrdinalIgnoreCase)
                ? $"The start place '{placeId}' is not in the place lists; using the location box instead. " : "";
            if (string.IsNullOrWhiteSpace(centerText))
                return new StartResolution { Lat = defLat, Lon = defLon, Kind = "default", How = "the default centre (the location box was empty)", Problem = unknownPlace.Length > 0 ? unknownPlace.Trim() : null };
            if (WorldParams.TryParseLatLon(centerText, out double lat, out double lon))
                return new StartResolution { Lat = lat, Lon = lon, Kind = "coordinates", How = "coordinates", Problem = unknownPlace.Length > 0 ? unknownPlace.Trim() : null };
            string text = centerText.Trim();
            var m = PlaceLookup.Find(text, curated, names);
            if (m != null)
                return new StartResolution { Lat = m.Lat, Lon = m.Lon, Kind = "name", How = "the name '" + text + "': " + m + (m.Note != null ? " (" + m.Note + ")" : ""), Problem = unknownPlace.Length > 0 ? unknownPlace.Trim() : null };
            string fallback = FormattableString.Invariant($"{defLat:0.#####}, {defLon:0.#####}");
            if (!addressLookup)
                return new StartResolution { Lat = defLat, Lon = defLon, Kind = "default", How = $"the default centre ({fallback}): '{text}' is neither coordinates nor a known place name, and street address lookup is off",
                    Problem = unknownPlace + $"Could not read the centre '{text}': it is not coordinates and not a place name Real World knows (Oregon, Washington and California). Using the default centre, {fallback}. Street addresses need the \"Street address lookup\" option." };
            double alat = 0, alon = 0; string matched = null, why = null;
            if (geocode == null || !geocode(text, out alat, out alon, out matched, out why))
                return new StartResolution { Lat = defLat, Lon = defLon, Kind = "default", How = $"the default centre ({fallback}): the address lookup found nothing ({why ?? "no lookup available"})",
                    Problem = unknownPlace + $"The address '{text}' could not be found ({why ?? "no lookup available"}), so the world is centred on the default place, {fallback}, and not where you asked. The lookup is made only once, when the world is first started." };
            return new StartResolution { Lat = alat, Lon = alon, Kind = "address", How = $"the address (US Census Bureau geocoder), matched '{matched}'", Problem = unknownPlace.Length > 0 ? unknownPlace.Trim() : null };
        }

        public delegate bool GeocodeDelegate(string address, out double lat, out double lon, out string matched, out string why);
    }

    /// <summary>The US Census Bureau's address geocoder (the only thing in Real World that leaves the computer for a person's text,
    /// and only when the player turned "Street address lookup" on).</summary>
    public static class CensusGeocoder
    {
        public const string Endpoint = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress";
        public const string Benchmark = "Public_AR_Current";

        public static string BuildUrl(string address) =>
            Endpoint + "?address=" + Uri.EscapeDataString(address) + "&benchmark=" + Benchmark + "&format=json";

        /// <summary>The first match of a response (result.addressMatches[0]: matchedAddress, coordinates.x = longitude, .y = latitude).</summary>
        public static bool ParseResponse(string json, out double lat, out double lon, out string matched)
        {
            lat = lon = 0; matched = null;
            try
            {
                var a = JObject.Parse(json)["result"]?["addressMatches"] as JArray;
                var first = a?.FirstOrDefault() as JObject;
                if (first?["coordinates"] is not JObject c) return false;
                double? x = (double?)c["x"], y = (double?)c["y"];
                if (x == null || y == null || Math.Abs(y.Value) > 90 || Math.Abs(x.Value) > 180) return false;
                lat = y.Value; lon = x.Value; matched = (string)first["matchedAddress"];
                return true;
            }
            catch (Exception) { return false; }
        }

        /// <summary>Asks the Census geocoder (about 10 s at most, a generic user agent, nothing about the person or the machine).</summary>
        public static bool Lookup(string address, out double lat, out double lon, out string matched, out string why)
        {
            lat = lon = 0; matched = null; why = null;
            try
            {
                using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(10) };
                http.DefaultRequestHeaders.UserAgent.ParseAdd("RealWorldMod/1.0");
                using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(12));
                using var resp = http.GetAsync(BuildUrl(address), cts.Token).GetAwaiter().GetResult();
                if (!resp.IsSuccessStatusCode) { why = "the Census geocoder answered HTTP " + (int)resp.StatusCode; return false; }
                string body = resp.Content.ReadAsStringAsync(cts.Token).GetAwaiter().GetResult();
                if (ParseResponse(body, out lat, out lon, out matched)) return true;
                why = "the Census geocoder found no match";
                return false;
            }
            catch (Exception e)
            {
                why = "no answer from the Census geocoder: " + (e is OperationCanceledException ? "timed out" : e.Message);
                return false;
            }
        }
    }

    /// <summary>The "Auto" radius: the largest world whose map data needs nothing downloaded.</summary>
    public static class AutoRadius
    {
        public const double FallbackKm = 100, StepKm = 5;

        public enum Cell { Installed, NotOffered, Blocking }

        /// <summary>The cells of a world map of this radius (the same square the first start's data check uses).</summary>
        public static List<string> CellsFor(double lat, double lon, double radiusKm) =>
            DataRelease.NeededCells(lat, lon, WorldParams.MapSizeFor(radiusKm) / 2.0);

        /// <summary>A cell's state from a data status: in place, not offered by any release (open sea or outside the data), or
        /// something that would have to be downloaded or whose availability is unknown (no manifest cached).</summary>
        /// <param name="noRelease">No data release is configured (only the built-in placeholder address): nothing can be downloaded,
        /// so a cell that is not installed is not offered, whether or not a manifest is cached.</param>
        public static Func<string, Cell> FromStatus(DataRelease.Status st, bool noRelease = false)
        {
            var installed = new HashSet<string>(st.Installed.Select(i => i.Name), StringComparer.Ordinal);
            var absent = new HashSet<string>(st.NotInRelease, StringComparer.Ordinal);
            if (noRelease) { absent.UnionWith(st.Unknown); absent.UnionWith(st.Missing.Select(m => m.Name)); }
            return name => installed.Contains(name) ? Cell.Installed : absent.Contains(name) ? Cell.NotOffered : Cell.Blocking;
        }

        /// <summary>
        /// The largest radius, to <see cref="StepKm"/> and at most <paramref name="maxKm"/>, for which every needed cell is
        /// installed or not offered. 100 km when nothing is installed under the largest world, or when even the smallest
        /// world's cells would need a download (the first start then downloads as usual).
        /// </summary>
        public static double Choose(double lat, double lon, Func<string, Cell> cellState, double maxKm, out string why)
        {
            bool Ok(double r) => CellsFor(lat, lon, r).All(c => cellState(c) != Cell.Blocking);
            var all = CellsFor(lat, lon, maxKm);
            int installed = all.Count(c => cellState(c) == Cell.Installed);
            if (installed == 0) { why = "no map data is installed here, so the usual download size"; return FallbackKm; }
            int lo = 1, hi = (int)Math.Floor(maxKm / StepKm);
            if (!Ok(lo * StepKm)) { why = "the data under even the smallest world is not installed, so the usual download size"; return FallbackKm; }
            if (Ok(hi * StepKm)) { why = $"every cell under a {hi * StepKm:0} km world is installed or not offered by any release"; return hi * StepKm; }
            while (hi - lo > 1)
            {
                int mid = (lo + hi) / 2;
                if (Ok(mid * StepKm)) lo = mid; else hi = mid;
            }
            var stop = CellsFor(lat, lon, hi * StepKm).First(c => cellState(c) == Cell.Blocking);
            why = $"{hi * StepKm:0} km would need cell {stop}, which is not installed and may be downloadable";
            return lo * StepKm;
        }
    }
}
