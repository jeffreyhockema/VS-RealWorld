using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using RealWorld;
using RealWorld.Data;
using RealWorld.Terrain;

/// <summary>How a world starts: its saved settings, a download the player cancels, the search for its spawn.</summary>
static class StartTests
{
    public static void Run(Action<bool, string> check)
    {
        SavedSettings(check); StoppedDownload(check); SpawnSearch(check);
    }

    static void SavedSettings(Action<bool, string> check)
    {
        // a save of the first version: no format, none of the fields added since
        var old = WorldParams.FromSave("{\"CenterLat\":45.5,\"CenterLon\":-122.6,\"RadiusKm\":100.0,\"MapSizeX\":200704,\"MapSizeY\":4736,\"MapSizeZ\":200704}");
        check(old.Format == 0 && old.RuinKeys == 0 && old.SeaRules == 0 && old.HeightRules == 0 && old.StreamRules == 0 && !old.Pending, "a save without a format is an old world's, not this version's");
        check(!old.Roads && !old.Railways && !old.Ruins, "an old world gains no roads or ruins");
        check(old.MapSizeX == 200704 && old.CenterLat == 45.5, "and keeps what it saved");
        var made = new WorldParams { Format = 2, SeaRules = 1, RuinKeys = 1, Roads = true, MapSizeY = 1600, SeaDatumM = 1.0 };
        string json = JsonConvert.SerializeObject(made);
        check(JsonConvert.SerializeObject(WorldParams.FromSave(json)) == json, "a save reads back as it was written");
        foreach (string bad in new[] { "{\"MapSizeX\":20", "", "not json", "{\"MapSizeX\":\"wide\"}" })
        {
            bool refused;
            try { refused = WorldParams.FromSave(bad).MapSizeX <= 0; } catch (JsonException) { refused = true; }
            check(refused, "a damaged save is not taken for a world: " + bad);
        }
        // a field the save lacks keeps the class's default, so a new field changes every older world unless its default is what
        // they did without it. Adding one here is the reminder to check that (see WorldParams.FromSave)
        var known = ("CenterLat CenterLon CompressAboveM CompressFactor DeepSeaM DerivedStreams EdgeRampM ElevMax Format HeightRules MapSizeX MapSizeY MapSizeZ " +
            "OpenSeaDepthM Pending RadiusKm Railways RealRockDepthM Roads RuinKeys Ruins SeaDatumM SeaLevel SeaRules SpawnRadiusKm StreamRules Vertical").Split(' ');
        var now = typeof(WorldParams).GetFields(BindingFlags.Instance | BindingFlags.Public).Select(f => f.Name).OrderBy(n => n, StringComparer.Ordinal).ToArray();
        check(now.SequenceEqual(known), "the saved settings' fields: new " + string.Join(", ", now.Except(known)) + "; gone " + string.Join(", ", known.Except(now)));
    }

    /// <summary>A server that answers the manifest (or nothing at all), sends the start of the archive and then no more.</summary>
    static TcpListener Server(string manifest, CancellationToken end, Action asked)
    {
        var l = new TcpListener(IPAddress.Loopback, 0);
        l.Start();
        _ = Task.Run(async () =>
        {
            var held = new List<TcpClient>();
            try
            {
                while (true)
                {
                    var c = await l.AcceptTcpClientAsync(end);
                    held.Add(c);
                    var buf = new byte[4096];
                    int n = await c.GetStream().ReadAsync(buf, end);
                    string req = Encoding.ASCII.GetString(buf, 0, n);
                    if (manifest != null && req.Contains("manifest.json"))
                    {
                        var body = Encoding.UTF8.GetBytes(manifest);
                        await c.GetStream().WriteAsync(Encoding.ASCII.GetBytes($"HTTP/1.1 200 OK\r\nContent-Length: {body.Length}\r\nConnection: close\r\n\r\n"), end);
                        await c.GetStream().WriteAsync(body, end);
                        c.Client.Shutdown(SocketShutdown.Send);
                        continue;
                    }
                    if (manifest != null)
                        await c.GetStream().WriteAsync(Encoding.ASCII.GetBytes("HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n0123456789"), end);
                    asked();
                }
            }
            catch (Exception) { }
            foreach (var c in held) c.Dispose();
        });
        return l;
    }

    static void StoppedDownload(Action<bool, string> check)
    {
        string manifest = new JObject
        {
            ["manifest"] = 1, ["format"] = 1, ["dataVersion"] = "test",
            ["cells"] = new JArray(new JObject { ["name"] = "n44w124", ["file"] = "n44w124.zip", ["bytes"] = 1000, ["sha256"] = new string('a', 64), ["files"] = new JArray() }),
        }.ToString();
        foreach (var (what, text, port) in new[] { ("a server that never answers", null, true), ("an archive that stops half way", manifest, true), ("the wait before the next try", (string)null, false) })
        {
            string dir = Path.Combine(Path.GetTempPath(), "rw-starttests-" + Guid.NewGuid().ToString("N"));
            using var end = new CancellationTokenSource();
            bool stopNow = false;
            var l = Server(text, end.Token, () => Volatile.Write(ref stopNow, true));
            int at = ((IPEndPoint)l.LocalEndpoint).Port;
            // nobody listens: the connection is refused at once and the next try waits
            if (!port) { l.Stop(); Task.Delay(500).ContinueWith(_ => Volatile.Write(ref stopNow, true)); }
            try
            {
                var errors = new List<string>(); var infos = new List<string>();
                var r = new DataRelease(dir, new DataConfig { DataBaseUrls = new List<string> { $"http://127.0.0.1:{at}/" }, Attempts = 8, TimeoutSeconds = 60 },
                    s => { lock (infos) infos.Add(s); }, s => { }, s => { lock (errors) errors.Add(s); }) { Stopping = () => Volatile.Read(ref stopNow) };
                var run = Task.Run(() => r.Ensure(new List<string> { "n44w124" }, true));
                bool ended = run.Wait(20000);
                check(ended, "a cancelled download ends: " + what);
                if (!ended) continue;
                check(r.Stopped && errors.Count == 0 && r.Problems.Count == 0, $"and is no error: {what}: {string.Join(" | ", errors)}");
                check(infos.Any(s => s.Contains("was stopped")), "and says so: " + what);
                if (text != null) check(Directory.GetFiles(dir, "*.part", SearchOption.AllDirectories).Any(f => new FileInfo(f).Length == 10), "what was fetched stays: " + what);
            }
            finally { end.Cancel(); l.Stop(); try { Directory.Delete(dir, true); } catch (Exception) { } }
        }
    }

    static void SpawnSearch(Action<bool, string> check)
    {
        string dir = Path.Combine(Path.GetTempPath(), "rw-starttests-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        try
        {
            // no data at all: open sea everywhere, so no spot is ever good enough to end the search early
            using var cells = new CellStore(DataRegions.Discover(dir, null), s => { });
            int Asked(double radiusKm, int stopAt, out Spawn.Pick pick)
            {
                var model = new TerrainModel(new WorldParams { RadiusKm = 5, SpawnRadiusKm = radiusKm, MapSizeX = 10240, MapSizeZ = 10240, MapSizeY = 1600 }, cells);
                int n = 0;
                pick = Spawn.Find(model, 1, stop: () => ++n >= stopAt);
                return n;
            }
            check(Asked(0, int.MaxValue, out _) == 1, "a spawn radius of 0 has one spot to look at");
            check(Asked(2, int.MaxValue, out _) > 100, "a wider one has many");
            check(Asked(2, 7, out var none) == 7 && none == null, "and the search ends when the world closes");
        }
        finally { try { Directory.Delete(dir, true); } catch (Exception) { } }
    }
}
