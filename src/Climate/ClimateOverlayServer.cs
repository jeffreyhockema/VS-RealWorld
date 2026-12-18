using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Threading.Tasks;
using RealWorld.Net;
using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// The server's half of the world map's climate overlay (the client's is src/Client/ClimateOverlay.cs): the real
    /// climate (mean temperature and precipitation, ClimateMap.Sample) over the world as a raster of at most 1,024 ×
    /// 1,024 pixels (one pixel is a multiple of 64 blocks, 256 or more), worked out once off the main thread, deflated
    /// (ClimateRaster) and sent to each player who joins. Real World worlds with climate files only.
    /// </summary>
    public class ClimateOverlayServer : ModSystem
    {
        public const string Channel = "realworld-climate";
        public const int MaxSide = 1024, MinCell = 256;
        public const int NoData = 65535, TempOffset = 300;

        // after RealWorldSystem (0.7) and RealClimate (0.71), which load the climate
        public override double ExecuteOrder() => 0.8;

        public override void Start(ICoreAPI api)
        {
            api.Network.RegisterChannel(Channel).RegisterMessageType<ClimateRaster>();
        }

        ICoreServerAPI sapi;
        ClimateRaster raster;
        bool failed;
        readonly List<string> waiting = new List<string>();
        readonly object gate = new object();

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            var rw = api.ModLoader.GetModSystem<RealWorldSystem>();
            var map = api.ModLoader.GetModSystem<RealClimate>()?.Map;
            if (rw == null || !rw.Active || rw.Model == null || map == null) return;
            int sizeX = rw.Params.MapSizeX, sizeZ = rw.Params.MapSizeZ;
            api.Event.PlayerNowPlaying += OnPlaying;
            Task.Run(() =>
            {
                try
                {
                    var r = Build(map, rw.Model, sizeX, sizeZ);
                    lock (gate) { raster = r; }
                    api.Event.EnqueueMainThreadTask(() =>
                    {
                        Mod.Logger.Notification("Real World: climate overlay raster {0} × {1} pixels of {2} blocks, {3} KB.", r.Width, r.Height, r.CellBlocks, r.Data.Length / 1024);
                        string[] uids;
                        lock (gate) { uids = waiting.ToArray(); waiting.Clear(); }
                        foreach (var uid in uids)
                            if (api.World.PlayerByUid(uid) is IServerPlayer p) Send(p);
                    }, "realworld-climate-overlay");
                }
                catch (Exception e)
                {
                    failed = true;
                    Mod.Logger.Warning("Real World: the climate overlay for the world map is off ({0}).", e.Message);
                }
            });
        }

        void OnPlaying(IServerPlayer player)
        {
            lock (gate)
            {
                if (raster == null) { if (!failed) waiting.Add(player.PlayerUID); return; }
            }
            Send(player);
        }

        void Send(IServerPlayer p)
        {
            ClimateRaster r;
            lock (gate) r = raster;
            if (r != null) sapi.Network.GetChannel(Channel).SendPacket(r, p);
        }

        static ClimateRaster Build(ClimateMap map, Terrain.TerrainModel model, int sizeX, int sizeZ)
        {
            int cell = Math.Max(MinCell, (int)Math.Ceiling(Math.Max(sizeX, sizeZ) / (double)MaxSide / 64.0) * 64);
            int w = (sizeX + cell - 1) / cell, h = (sizeZ + cell - 1) / cell;
            var t = new ushort[w * h];
            var p = new ushort[w * h];
            Parallel.For(0, h, j =>
            {
                for (int i = 0; i < w; i++)
                {
                    model.ToGeo((i + 0.5) * cell, (j + 0.5) * cell, out double lat, out double lon);
                    var v = map.Sample(lat, lon);
                    int k = j * w + i;
                    if (!v.InData || double.IsNaN(v.TMean) || double.IsNaN(v.Ppt)) { t[k] = p[k] = NoData; continue; }
                    t[k] = (ushort)Math.Clamp((int)Math.Round(v.TMean * 10) + TempOffset, 0, 65534);
                    p[k] = (ushort)Math.Clamp((int)Math.Round(v.Ppt), 0, 65534);
                }
            });
            using var ms = new MemoryStream();
            using (var z = new DeflateStream(ms, CompressionLevel.SmallestSize, true))
            {
                foreach (var plane in new[] { t, p })
                {
                    var bytes = new byte[plane.Length * 2];
                    for (int j = 0; j < h; j++)
                    {
                        int prev = 0;
                        for (int i = 0; i < w; i++)
                        {
                            int k = j * w + i;
                            ushort d = unchecked((ushort)(plane[k] - prev));
                            prev = plane[k];
                            bytes[2 * k] = (byte)d; bytes[2 * k + 1] = (byte)(d >> 8);
                        }
                    }
                    z.Write(bytes, 0, bytes.Length);
                }
            }
            return new ClimateRaster { Width = w, Height = h, CellBlocks = cell, Data = ms.ToArray() };
        }
    }
}
