using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;
using RealWorld.Data;

/// <summary>Two releases of one region side by side, and each world reading (and downloading from) the one it is pinned to.</summary>
static class DataPinTests
{
    public static void Run(Action<bool, string> check)
    {
        Choose(check);
        SideBySide(check);
    }

    static DataRegions.Candidate C(string name, string rid, string v, string url) =>
        new DataRegions.Candidate { Name = name, Dir = name, RegionId = rid, DataVersion = v, BaseUrl = url };

    static void Choose(Action<bool, string> check)
    {
        var all = new List<DataRegions.Candidate>
        {
            C("us-ca", "us-ca", "ca-1", "http://x/ca1/"), C("us-or", "us-or", "or-1", "http://x/or1/"), C("us-or@or-2", "us-or", "or-2", "http://x/or2/"),
        };
        var cur = new[] { "http://x/or2", "http://x/ca1/" };
        string Pick(IReadOnlyDictionary<string, DataRegions.Pin> pins, bool oldest) =>
            string.Join(",", DataRegions.Choose(all, pins, cur, oldest).Select(c => c.Name));
        check(Pick(null, false) == "us-ca,us-or@or-2", "a new world reads the release the server downloads from: " + Pick(null, false));
        check(Pick(null, true) == "us-ca,us-or", "a world made before pins reads the folder older versions installed: " + Pick(null, true));
        var p1 = new Dictionary<string, DataRegions.Pin> { ["us-or"] = new DataRegions.Pin { DataVersion = "or-1" } };
        check(Pick(p1, false) == "us-ca,us-or", "a world pinned to the old release keeps it");
        var p3 = new Dictionary<string, DataRegions.Pin> { ["us-or"] = new DataRegions.Pin { DataVersion = "or-3" } };
        check(Pick(p3, false) == "us-ca", "a pinned release that is not installed: none of the region's other releases is read");
        check(DataRegions.Choose(new List<DataRegions.Candidate> { C("x", null, null, null), C("y", null, null, null) }, null, cur, false).Count == 2,
            "folders without a region id are all read");
    }

    static string Sha(byte[] b) => Convert.ToHexString(SHA256.HashData(b)).ToLowerInvariant();

    /// <summary>A release of region "us-tt": its manifest and one archive per cell, each holding a .rwc of a few bytes.</summary>
    static Dictionary<string, byte[]> Release(string version, params string[] cells)
    {
        var files = new Dictionary<string, byte[]>();
        var list = new JArray();
        foreach (var name in cells)
        {
            byte[] rwc = Encoding.UTF8.GetBytes($"{version} {name}");
            using var ms = new MemoryStream();
            using (var z = new ZipArchive(ms, ZipArchiveMode.Create, true))
            using (var s = z.CreateEntry(name + ".rwc").Open()) s.Write(rwc);
            byte[] zip = ms.ToArray();
            files[name + ".zip"] = zip;
            list.Add(new JObject
            {
                ["name"] = name, ["file"] = name + ".zip", ["bytes"] = zip.Length, ["sha256"] = Sha(zip), ["layers"] = new JArray("cells"),
                ["files"] = new JArray(new JObject { ["name"] = name + ".rwc", ["layer"] = "cells", ["bytes"] = rwc.Length, ["sha256"] = Sha(rwc) }),
            });
        }
        files["manifest.json"] = Encoding.UTF8.GetBytes(new JObject
        {
            ["manifest"] = 1, ["format"] = 1, ["dataVersion"] = version,
            ["region"] = new JObject { ["id"] = "us-tt", ["name"] = "Testland", ["state"] = "TT", ["bufferKm"] = 15 },
            // as package_data.py writes it: the region in the coverage too (it becomes the installed folder's coverage.json)
            ["coverage"] = new JObject { ["elevMax"] = 100, ["region"] = new JObject { ["id"] = "us-tt", ["name"] = "Testland", ["state"] = "TT", ["bufferKm"] = 15 } }, ["cells"] = list,
        }.ToString());
        return files;
    }

    /// <summary>A plain HTTP server for /&lt;release&gt;/&lt;file&gt;.</summary>
    static TcpListener Serve(Dictionary<string, Dictionary<string, byte[]>> releases, CancellationToken end)
    {
        var l = new TcpListener(IPAddress.Loopback, 0);
        l.Start();
        _ = Task.Run(async () =>
        {
            try
            {
                while (true)
                {
                    var c = await l.AcceptTcpClientAsync(end);
                    _ = Task.Run(async () =>
                    {
                        using (c)
                        {
                            var buf = new byte[8192];
                            int n = await c.GetStream().ReadAsync(buf, end);
                            string path = Encoding.ASCII.GetString(buf, 0, n).Split(' ').ElementAtOrDefault(1) ?? "";
                            var parts = path.Trim('/').Split('/');
                            byte[] body = parts.Length == 2 && releases.TryGetValue(parts[0], out var r) && r.TryGetValue(parts[1], out var b) ? b : null;
                            string head = body == null ? "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
                                : $"HTTP/1.1 200 OK\r\nContent-Length: {body.Length}\r\nConnection: close\r\n\r\n";
                            await c.GetStream().WriteAsync(Encoding.ASCII.GetBytes(head), end);
                            if (body != null) await c.GetStream().WriteAsync(body, end);
                        }
                    });
                }
            }
            catch (Exception) { }
        });
        return l;
    }

    static void SideBySide(Action<bool, string> check)
    {
        string dir = Path.Combine(Path.GetTempPath(), "rw-datapins-" + Guid.NewGuid().ToString("N"));
        using var end = new CancellationTokenSource();
        var l = Serve(new Dictionary<string, Dictionary<string, byte[]>>
        {
            ["v1"] = Release("tt-1", "n44w124", "n45w124"), ["v2"] = Release("tt-2", "n44w124", "n45w124"),
        }, end.Token);
        int port = ((IPEndPoint)l.LocalEndpoint).Port;
        string u1 = $"http://127.0.0.1:{port}/v1/", u2 = $"http://127.0.0.1:{port}/v2/";
        var errors = new List<string>();
        DataRelease R(string url, Dictionary<string, DataRegions.Pin> pins = null)
        {
            var r = new DataRelease(dir, new DataConfig { DataBaseUrls = new List<string> { url }, Attempts = 2, TimeoutSeconds = 20 }, s => { }, s => { }, s => { lock (errors) errors.Add(s); });
            if (pins != null) r.Pins = pins;
            return r;
        }
        string Text(string folder, string cell) => File.Exists(Path.Combine(dir, folder, cell + ".rwc")) ? File.ReadAllText(Path.Combine(dir, folder, cell + ".rwc")) : null;
        try
        {
            // an old world's download: release 1 into cells/us-tt (where every version of the mod put it)
            R(u1).Ensure(new List<string> { "n44w124" }, true);
            check(Text("us-tt", "n44w124") == "tt-1 n44w124", "release 1 installs into the region's folder");
            // the server now names release 2: a new world's cells go beside it, nothing refused
            R(u2).Ensure(new List<string> { "n44w124" }, true);
            check(errors.Count == 0, "a second release of the region is no error: " + string.Join(" | ", errors));
            check(Text("us-tt@tt-2", "n44w124") == "tt-2 n44w124" && Text("us-tt", "n44w124") == "tt-1 n44w124", "release 2 installs beside release 1, which stays");
            // the old world, pinned to release 1, needs another cell: it comes from release 1's address, into release 1's folder
            var pin1 = new Dictionary<string, DataRegions.Pin> { ["us-tt"] = new DataRegions.Pin { DataVersion = "tt-1", BaseUrl = u1 } };
            var st = R(u2, pin1).Ensure(new List<string> { "n44w124", "n45w124" }, true);
            check(Text("us-tt", "n45w124") == "tt-1 n45w124" && Text("us-tt@tt-2", "n45w124") == null, "a pinned world downloads from its own release only");
            check(st.Missing.Count == 0 && st.Installed.Count == 2, $"and finds all its cells there ({st.Installed.Count} installed, {st.Missing.Count} missing)");
            // what each world reads
            string Read(Dictionary<string, DataRegions.Pin> pins, ICollection<string> urls)
            {
                using var reg = DataRegions.Discover(dir, null, pins, urls);
                return string.Join(",", reg.Folders.Select(f => f.Name));
            }
            check(Read(pin1, new[] { u2 }) == "us-tt", "the pinned world reads release 1: " + Read(pin1, new[] { u2 }));
            check(Read(new Dictionary<string, DataRegions.Pin>(), new[] { u2 }) == "us-tt@tt-2", "a new world reads the server's release 2");
            var old = new Dictionary<string, DataRegions.Pin>();
            DataRegions.PinChosen(dir, old, new[] { u2 }, preferOldest: true, null);
            check(old.TryGetValue("us-tt", out var p) && p.DataVersion == "tt-1" && p.BaseUrl == u1, "a world made before pins is pinned to the release it was made with");
            var fresh = new Dictionary<string, DataRegions.Pin>();
            DataRegions.PinChosen(dir, fresh, new[] { u2 }, preferOldest: false, null);
            check(fresh.TryGetValue("us-tt", out var q) && q.DataVersion == "tt-2", "a new world is pinned to the server's release");
        }
        finally { end.Cancel(); l.Stop(); try { Directory.Delete(dir, true); } catch (Exception) { } }
    }
}
