using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.Common;
using Vintagestory.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// How a build's blocks reach the players.
    /// <para>The game's own way has the client light every changed block by itself, and loses chunks doing so: while it takes in a
    /// bulk update with light (ClientWorldMap.UpdateLightingBulk) it holds its chunk drawing thread (ShouldTesselateTerrain), and
    /// that thread, finding itself held just after it took a chunk from its list, drops that chunk with its "already on the
    /// list" mark still set (ChunkTesselatorManager.OnSeperateThreadGameTick, 1.22). From then on no block change gets the chunk
    /// drawn again: a hole, or an old picture, until it is loaded anew. One plot never showed it; a site's hundreds of updates do.</para>
    /// <para>So the server does the light alone. Each tick's blocks go out in one packet of the kind that leaves the light be
    /// (the client draws them at once), and the light of a chunk follows (ZooLight.cs) when the server's light thread is through
    /// with it and nothing was written there for a while. That also costs both sides much less.</para>
    /// <para>And it keeps what it wrote (<see cref="Hold"/>).</para>
    /// </summary>
    public sealed class SiteWrites
    {
        /// <summary>How long a chunk has to be left alone before its light is sent; how many go out in a tick; how far light reaches.</summary>
        const int QuietMs = 800, ChunksPerTick = 8, LightReach = 14;

        readonly ServerMain server;
        readonly ICoreServerAPI api;
        readonly List<BlockPos> blocks = new();
        /// <summary>This tick's chunks whose light changes, with the neighbours it may reach (six bits: west, east, below, above, north, south).</summary>
        readonly Dictionary<(int x, int y, int z), int> touched = new();
        /// <summary>The chunks whose light is to be sent: the number of the last light job that may change them, and when that was given.</summary>
        readonly Dictionary<(int x, int y, int z), (long job, long ms)> unsent = new();
        readonly HashSet<(int x, int y, int z)> written = new();
        long jobs;
        int idle;

        public IBlockAccessor Blocks { get; }
        /// <summary>The site's ground, as a chunk's height: the sun reaches down to it past any number of chunks.</summary>
        public int Floor;
        public int BlocksSent, ChunksSent, Packets;
        public long Jobs => jobs;
        public double SendMs;
        /// <summary>Runs from the build's end.</summary>
        public System.Diagnostics.Stopwatch SinceEnd;

        public SiteWrites(ICoreServerAPI api)
        {
            this.api = api; server = (ServerMain)api.World;
            Blocks = new Single(this, server);
        }

        public IBulkBlockAccessor Bulk(bool light) => new Bulky(this, server, light);

        /// <summary>The light jobs the server has not done yet (those of others with them).</summary>
        public int LightLeft => server.WorldMap.LightingTasks.Count;
        public int Unsent => unsent.Count;
        /// <summary>Has the light of a chunk sent with the next ones.</summary>
        public void SendLater(int cx, int cy, int cz) => unsent[(cx, cy, cz)] = (0, 0);

        /// <summary>Drops a packed copy of a chunk made before it was written to. The server packs chunks at rest on a thread, and puts
        /// the copies in the chunks' place only when its whole list is through (ServerSystemCompressChunks, 1.22), asking no more than
        /// whether a chunk was left alone for 15 s. With a wide view that list is thousands of chunks long: a chunk packed in the middle
        /// of a build and done soon after went back to the copy, without its last plants and trees, when the players were far on.</summary>
        public static void Hold(WorldChunk c) => c?.TryCommitPackAndFree(int.MaxValue);   // (never left alone that long: the copy is dropped, under the chunk's lock)

        void Wrote(BlockPos p, bool light)
        {
            blocks.Add(p.Copy());
            if (!light) return;
            jobs++;
            var c = (p.X >> 5, p.Y >> 5, p.Z >> 5);
            int x = p.X & 31, y = p.Y & 31, z = p.Z & 31;
            int near = (x < LightReach ? 1 : 0) | (x > 31 - LightReach ? 2 : 0) | (y < LightReach ? 4 : 0) | (y > 31 - LightReach ? 8 : 0) | (z < LightReach ? 16 : 0) | (z > 31 - LightReach ? 32 : 0);
            touched.TryGetValue(c, out int was);
            touched[c] = was | near;
        }

        /// <summary>Sends the blocks written since the last time; the clients draw them with the light they have.</summary>
        public void SendBlocks()
        {
            if (blocks.Count > 0)
            {
                server.SendSetBlocksPacket(blocks, 63);
                BlocksSent += blocks.Count; Packets++;
                foreach (var p in blocks) written.Add((p.X >> 5, p.Y >> 5, p.Z >> 5));
                foreach (var (x, y, z) in written) Hold(server.WorldMap.GetChunk(x, y, z) as WorldChunk);
                written.Clear();
                blocks.Clear();
            }
            if (touched.Count == 0) return;
            long now = api.World.ElapsedMilliseconds;
            int top = api.WorldManager.MapSizeY / GlobalConstants.ChunkSize;
            foreach (var ((x, y, z), near) in touched)
                for (int dx = -(near & 1); dx <= (near >> 1 & 1); dx++)
                    for (int dy = Math.Min(-(near >> 2 & 1), Floor - y); dy <= (near >> 3 & 1); dy++)
                        for (int dz = -(near >> 4 & 1); dz <= (near >> 5 & 1); dz++)
                            if (y + dy >= 0 && y + dy < top) unsent[(x + dx, y + dy, z + dz)] = (jobs, now);
            touched.Clear();
        }

        /// <summary>Sends the light of the chunks that are lit and at rest, a few a tick; true when none is left.</summary>
        public bool SendLit()
        {
            if (unsent.Count == 0) return true;
            int left = LightLeft;
            idle = left == 0 ? idle + 1 : 0;   // an empty queue's last job may still be in hand: wait a few ticks
            long now = api.World.ElapsedMilliseconds, done = idle > 3 ? long.MaxValue : jobs - left - 1000;
            var due = unsent.Where(u => u.Value.job <= done && now - u.Value.ms >= QuietMs).OrderBy(u => u.Value.ms).Take(ChunksPerTick).Select(u => u.Key).ToList();
            if (due.Count == 0) return false;
            foreach (var c in due) { unsent.Remove(c); Hold(server.WorldMap.GetChunk(c.x, c.y, c.z) as WorldChunk); }   // its light was written since
            ZooLight.Send(api, due);
            ChunksSent += due.Count;
            return unsent.Count == 0;
        }

        static bool Lights(Block a, Block b) => a.LightAbsorption != b.LightAbsorption || a.LightHsv[2] > 0 || b.LightHsv[2] > 0 || a.EntityClass != null || b.EntityClass != null;

        /// <summary>Block by block, as World.BlockAccessor does it; a light job only where the light changes.</summary>
        sealed class Single : BlockAccessorRelaxed
        {
            readonly SiteWrites to;
            readonly ServerWorldMap map;
            public Single(SiteWrites to, ServerMain server) : base(server.WorldMap, server, false, true) { this.to = to; map = server.WorldMap; }

            public override void SetBlock(int blockId, BlockPos pos, ItemStack byItemstack = null)
            {
                if (!Changes(blockId, pos, 0)) return;
                base.SetBlock(blockId, pos, byItemstack);
                to.Wrote(pos, relight);
            }

            public override void SetBlock(int blockId, BlockPos pos, int layer)
            {
                if (!Changes(blockId, pos, layer)) return;
                base.SetBlock(blockId, pos, layer);
                to.Wrote(pos, relight);
            }

            public override void ExchangeBlock(int blockId, BlockPos pos)
            {
                if (!Changes(blockId, pos, 0)) return;
                base.ExchangeBlock(blockId, pos);
                to.Wrote(pos, relight);
            }

            /// <summary>Whether there is anything to do; sets <c>relight</c> for it.</summary>
            bool Changes(int blockId, BlockPos pos, int layer)
            {
                if (map.GetChunk(pos) == null) return false;
                int solid = GetBlockId(pos, BlockLayersAccess.SolidBlocks), fluid = GetBlockId(pos, BlockLayersAccess.Fluid);
                var b = map.Blocks[blockId];
                if (layer == BlockLayersAccess.Fluid || layer == 0 && b.ForFluidsLayer)
                {
                    bool also = layer == 0 && solid != 0;
                    relight = also && Lights(map.Blocks[solid], map.Blocks[0]);
                    return also || fluid != blockId;
                }
                relight = Lights(map.Blocks[solid], b);
                return solid != blockId;
            }
        }

        sealed class Bulky : BlockAccessorRelaxedBulkUpdate
        {
            readonly SiteWrites to;
            readonly bool light;
            public Bulky(SiteWrites to, ServerMain server, bool light) : base(server.WorldMap, server, false, light, false) { this.to = to; this.light = light; }

            public override List<BlockUpdate> Commit()
            {
                List<BlockPos> decors = null;   // the moss on trunks: the base sends it only with the blocks
                foreach (var u in StagedBlocks) if (u.Value.Decors != null) (decors ??= new()).Add(u.Key.Copy());
                var l = base.Commit();
                foreach (var u in l) to.Wrote(u.Pos, light);
                if (decors != null) to.server.WorldMap.SendDecorUpdateBulk(decors);
                return l;
            }
        }
    }
}
