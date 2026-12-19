using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using ProtoBuf;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Server;
using Vintagestory.Client.NoObf;
using Vintagestory.Common;

namespace RealWorldAssets.Zoo
{
    /// <summary>The light of one chunk: its values, and for each cell which of them (two bytes, all low bytes first, compressed;
    /// none when the whole chunk has the first value).</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public sealed class ChunkLight
    {
        public int X, Y, Z;
        public int[] Values;
        public byte[] Cells;
    }

    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public sealed class ChunkLights
    {
        public List<ChunkLight> Chunks = new();
    }

    /// <summary>
    /// Takes the server's light of a built chunk to the clients (ZooWrites.cs says why they do not work it out themselves). Sending
    /// the chunk whole would do, but the client throws the old picture of a chunk away before it has drawn the new one, so the
    /// zoo blinked, and some chunks stayed away. Here only the light changes, in place, and the chunk is drawn again as after any
    /// block change.
    /// </summary>
    public class ZooLight : ModSystem
    {
        const string Channel = "realworldassets.light";
        const int Cells = GlobalConstants.ChunkSize * GlobalConstants.ChunkSize * GlobalConstants.ChunkSize, ClientTickMs = 4;

        static IServerNetworkChannel toClients;
        ICoreClientAPI capi;
        readonly Queue<ChunkLight> arrived = new();

        public override void Start(ICoreAPI api) => api.Network.RegisterChannel(Channel).RegisterMessageType<ChunkLights>();

        public override void StartServerSide(ICoreServerAPI api) => toClients = api.Network.GetChannel(Channel);

        public override void StartClientSide(ICoreClientAPI api)
        {
            capi = api;
            api.Network.GetChannel(Channel).SetMessageHandler<ChunkLights>(m => { foreach (var c in m.Chunks) arrived.Enqueue(c); });
            api.Event.RegisterGameTickListener(Take, 10);
        }

        /// <summary>Sends the light of chunks to the players who have them.</summary>
        internal static void Send(ICoreServerAPI api, List<(int x, int y, int z)> chunks)
        {
            var players = api.World.AllOnlinePlayers.OfType<IServerPlayer>().Where(p => p.ConnectionState == EnumClientState.Playing).ToList();
            if (players.Count == 0) return;
            var all = chunks.Select(c => Read(api, c.x, c.y, c.z)).Where(c => c != null).ToList();
            foreach (var p in players)
            {
                var m = new ChunkLights { Chunks = all.Where(c => api.WorldManager.HasChunk(c.X, c.Y, c.Z, p)).ToList() };
                if (m.Chunks.Count > 0) toClients.SendPacket(m, p);
            }
        }

        [ThreadStatic] static byte[] buffer;

        static ChunkLight Read(ICoreServerAPI api, int x, int y, int z)
        {
            if (api.WorldManager.GetChunk(x, y, z) is not WorldChunk ch) return null;
            ch.Unpack_ReadOnly();
            var light = (ch.Data as ChunkData)?.lightLayer;
            var m = new ChunkLight { X = x, Y = y, Z = z };
            if (light == null) { m.Values = new[] { 0 }; return m; }
            var which = new Dictionary<int, int>(); var values = new List<int>();
            buffer ??= new byte[2 * Cells];
            int last = -1, k = 0;
            for (int i = 0; i < Cells; i++)
            {
                int v = light.Get(i);
                if (v != last || i == 0)
                {
                    if (!which.TryGetValue(v, out k)) { which[v] = k = values.Count; values.Add(v); }
                    last = v;
                }
                buffer[i] = (byte)k; buffer[Cells + i] = (byte)(k >> 8);
            }
            m.Values = values.ToArray();
            if (values.Count > 1) m.Cells = Compression.Compress(buffer);
            return m;
        }

        void Take(float dt)
        {
            if (arrived.Count == 0) return;
            var sw = Stopwatch.StartNew();
            do
            {
                var c = arrived.Dequeue();
                try { Write(c); }
                catch (Exception e) { Mod.Logger.Warning("the light of chunk {0} {1} {2} could not be set: {3}", c.X, c.Y, c.Z, e.Message); }
            }
            while (arrived.Count > 0 && sw.ElapsedMilliseconds < ClientTickMs);
        }

        void Write(ChunkLight m)
        {
            var map = ((ClientMain)capi.World).WorldMap;
            if (capi.World.BlockAccessor.GetChunk(m.X, m.Y, m.Z) is not WorldChunk ch) return;   // it comes with its light when it comes
            ch.Unpack();
            if (ch.Data is not ChunkData data) return;
            byte[] cells = m.Cells == null ? null : Compression.Decompress(m.Cells);
            bool any = false; int sides = 0;
            var old = data.lightLayer;
            for (int i = 0; i < Cells; i++)
            {
                int v = cells == null ? m.Values[0] : m.Values[cells[i] | cells[Cells + i] << 8];
                if ((old?.Get(i) ?? 0) == v) continue;
                data.SetLight(i, (uint)v);
                old ??= data.lightLayer;
                any = true;
                int x = i & 31, z = i >> 5 & 31, y = i >> 10;
                sides |= (x == 0 ? 1 : 0) | (x == 31 ? 2 : 0) | (y == 0 ? 4 : 0) | (y == 31 ? 8 : 0) | (z == 0 ? 16 : 0) | (z == 31 ? 32 : 0);
            }
            if (!any) return;
            ch.FinishLightDoubleBuffering();
            map.MarkChunkDirty(m.X, m.Y, m.Z, true);
            // the neighbours' edges are drawn with this chunk's light
            for (int dx = -(sides & 1); dx <= (sides >> 1 & 1); dx++)
                for (int dy = -(sides >> 2 & 1); dy <= (sides >> 3 & 1); dy++)
                    for (int dz = -(sides >> 4 & 1); dz <= (sides >> 5 & 1); dz++)
                        if (dx != 0 || dy != 0 || dz != 0) map.MarkChunkDirty(m.X + dx, m.Y + dy, m.Z + dz, false, false, null, false, true);
        }

        public override void Dispose() { arrived.Clear(); toClients = null; }
    }
}
