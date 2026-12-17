using System;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld
{
    /// <summary>
    /// Where a player arrives (a new world's spawn, a respawn, /rw tp, the menu's teleports) the ground may hold a bush or
    /// the underside of a tree's leaves, and the player cannot see. This moves them to the nearest clear spot within
    /// <see cref="Radius"/> blocks: solid ground to stand on, the two blocks above it (body and head) free of solid
    /// blocks, leaves and bushes, water too; spots with no leaves overhead are preferred (a few blocks of walking are
    /// worth it). The chunks around an arrival may not exist yet when the player is sent, so the move waits for them
    /// (up to <see cref="MaxWaitS"/> s) and is dropped if the player has gone elsewhere by then. Real World worlds only:
    /// the callers are registered only there.
    /// </summary>
    static class ClearArrival
    {
        public const int Radius = 16;
        const double MaxWaitS = 30, MaxArriveS = 8, OverheadPenalty = 6, MovedAway = 4;

        /// <summary>Moves the player to the clear spot nearest (x, z) once the chunks there are loaded; not if they walked off.</summary>
        public static void Schedule(ICoreServerAPI api, IServerPlayer plr, double x, double z)
        {
            if (plr?.Entity == null) return;
            double waited = 0;
            bool arrived = false;
            long id = 0;
            bool Step()
            {
                var e = plr.Entity;
                if (e == null || plr.ConnectionState == EnumClientState.Offline) return true;
                var cur = e.Pos;
                double dx = cur.X - x, dz = cur.Z - z;
                bool near = dx * dx + dz * dz <= MovedAway * MovedAway;
                // a teleport shows in the player's position only after a moment: wait for them to be there, and give up when
                // they were there and walked off, or never got there
                if (near) arrived = true;
                else if (arrived || waited > MaxArriveS)
                {
                    api.Logger.Notification("Real World: arrival: {0} is {1:0} blocks from {2:0}, {3:0}: left alone", plr.PlayerName, Math.Sqrt(dx * dx + dz * dz), x, z);
                    return true;
                }
                else return false;
                if (!Ready(api, (int)Math.Floor(x), (int)Math.Floor(z)))
                {
                    if (waited > MaxWaitS) api.Logger.Notification("Real World: arrival: the chunks around {0:0}, {1:0} did not load in {2:0} s: left alone", x, z, MaxWaitS);
                    return waited > MaxWaitS;
                }
                bool found = TryFind(api, (int)Math.Floor(x), (int)Math.Floor(z), Radius, out double fx, out double fy, out double fz);
                if (!found) api.Logger.Notification("Real World: arrival: no clear spot within {0} blocks of {1:0}, {2:0}", Radius, x, z);
                if (found)
                {
                    // already clear where they stand: leave them
                    if (!(Math.Abs(cur.X - fx) < 1 && Math.Abs(cur.Z - fz) < 1 && Math.Abs(cur.Y - fy) < 0.75))
                    {
                        api.Logger.Notification("Real World: arrival: {0} moved from {1:0.0}, {2:0.0}, {3:0.0} to the clear spot {4:0.0}, {5:0.0}, {6:0.0}", plr.PlayerName, cur.X, cur.Y, cur.Z, fx, fy, fz);
                        e.TeleportToDouble(fx, fy, fz);
                    }
                }
                return true;
            }
            if (Step()) return;
            id = api.Event.RegisterGameTickListener(dt =>
            {
                waited += dt;
                if (Step()) api.Event.UnregisterGameTickListener(id);
            }, 250);
        }

        /// <summary>
        /// Teleports the player to (x, z) on the ground the world really has there: loads that chunk column first (generating it
        /// when it is not yet), and in the callback puts the player on the clear spot nearest (x, z) in it (<see cref="TryFind"/>),
        /// or, where there is none (open water, dense trees), at the model's standing height. Then <see cref="Schedule"/> refines
        /// it once the neighbouring columns are in. <paramref name="done"/> gets where the player was put (on the main thread, at
        /// once when the column was already loaded).
        /// </summary>
        public static void TeleportToGround(ICoreServerAPI api, IServerPlayer plr, double x, double z, Func<int> modelStandY, Action<double, double, double> done)
        {
            int ix = (int)Math.Floor(x), iz = (int)Math.Floor(z);
            bool placed = false;
            void Place()
            {
                if (placed) return;
                placed = true;
                var e = plr.Entity;
                if (e == null || plr.ConnectionState == EnumClientState.Offline) return;
                double fx = x, fy, fz = z;
                if (!TryFind(api, ix, iz, Radius, out fx, out fy, out fz))
                {
                    fx = x; fz = z;
                    fy = modelStandY() + 1;
                    api.Logger.Notification("Real World: arrival: no clear spot within {0} blocks of {1:0}, {2:0}; the model's height, {3:0}", Radius, x, z, fy);
                }
                e.TeleportToDouble(fx, fy, fz);
                var ba = api.World.BlockAccessor;
                int bx = (int)Math.Floor(fx), by = (int)Math.Floor(fy), bz = (int)Math.Floor(fz);
                api.Logger.Notification("Real World: arrival: {0} put at {1:0.0}, {2:0.0}, {3:0.0}: on {4}, feet {5}, head {6}{7}", plr.PlayerName, fx, fy, fz,
                    ba.GetBlock(new BlockPos(bx, by - 1, bz)).Code?.Path ?? "?", ba.GetBlock(new BlockPos(bx, by, bz)).Code?.Path ?? "air",
                    ba.GetBlock(new BlockPos(bx, by + 1, bz)).Code?.Path ?? "air", ba.GetBlock(new BlockPos(bx, by, bz), BlockLayersAccess.Fluid).Id != 0 ? ", IN WATER" : "");
                Schedule(api, plr, fx, fz);
                done?.Invoke(fx, fy, fz);
            }
            WhenLoaded(api, ix, iz, Place);
        }

        /// <summary>Runs <paramref name="then"/> on the main thread once the chunk column holding (x, z) is loaded: at once when it
        /// is, else after loading (and generating) it first.</summary>
        public static void WhenLoaded(ICoreServerAPI api, int x, int z, Action then)
        {
            if (x < 0 || z < 0 || x >= api.WorldManager.MapSizeX || z >= api.WorldManager.MapSizeZ || Loaded(api, x, z)) { then(); return; }
            api.WorldManager.LoadChunkColumnPriority(x >> 5, z >> 5, new ChunkLoadOptions
            {
                KeepLoaded = false,
                OnLoaded = () => api.Event.EnqueueMainThreadTask(then, "realworld-arrive"),
            });
        }

        /// <summary>Runs <paramref name="then"/> on the main thread once every chunk column within <paramref name="radius"/> blocks
        /// of (x, z) is loaded (generating those that are not yet).</summary>
        public static void WhenAreaLoaded(ICoreServerAPI api, int x, int z, int radius, Action then)
        {
            var cols = new System.Collections.Generic.List<(int, int)>();
            for (int cz = (z - radius) >> 5; cz <= (z + radius) >> 5; cz++)
                for (int cx = (x - radius) >> 5; cx <= (x + radius) >> 5; cx++)
                {
                    int bx = cx * 32 + 16, bz = cz * 32 + 16;
                    if (bx < 0 || bz < 0 || bx >= api.WorldManager.MapSizeX || bz >= api.WorldManager.MapSizeZ || Loaded(api, bx, bz)) continue;
                    cols.Add((cx, cz));
                }
            if (cols.Count == 0) { then(); return; }
            int left = cols.Count;
            foreach (var (cx, cz) in cols)
                api.WorldManager.LoadChunkColumnPriority(cx, cz, new ChunkLoadOptions
                {
                    KeepLoaded = false,
                    OnLoaded = () => api.Event.EnqueueMainThreadTask(() => { if (--left == 0) then(); }, "realworld-area"),
                });
        }

        /// <summary>True when the player's body or head cell holds a solid block, leaves or a bush.</summary>
        public static bool IsStuck(ICoreServerAPI api, IServerPlayer plr)
        {
            var p = plr.Entity?.Pos;
            if (p == null) return false;
            var ba = api.World.BlockAccessor;
            int x = (int)Math.Floor(p.X), z = (int)Math.Floor(p.Z), y = (int)Math.Floor(p.Y);
            if (!Loaded(api, x, z)) return false;
            return !Free(ba, new BlockPos(x, y, z)) || !Free(ba, new BlockPos(x, y + 1, z));
        }

        /// <summary>The columns around (x, z) at the reach of the search are loaded.</summary>
        static bool Ready(ICoreServerAPI api, int x, int z)
        {
            return Loaded(api, x, z) && Loaded(api, x - Radius, z - Radius) && Loaded(api, x + Radius, z - Radius)
                && Loaded(api, x - Radius, z + Radius) && Loaded(api, x + Radius, z + Radius);
        }

        static bool Loaded(ICoreServerAPI api, int x, int z)
        {
            if (x < 0 || z < 0 || x >= api.WorldManager.MapSizeX || z >= api.WorldManager.MapSizeZ) return true; // nothing there to wait for
            var mc = api.WorldManager.GetMapChunk(x >> 5, z >> 5);
            if (mc?.WorldGenTerrainHeightMap == null) return false;
            return api.World.BlockAccessor.GetChunkAtBlockPos(x, mc.WorldGenTerrainHeightMap[(z & 31) * 32 + (x & 31)], z) != null;
        }

        /// <summary>A cell a body can occupy: no collision, no leaves or bush, no water.</summary>
        static bool Free(IBlockAccessor ba, BlockPos pos)
        {
            var b = ba.GetBlock(pos);
            if (b.Id != 0)
            {
                if (b.BlockMaterial == EnumBlockMaterial.Leaves || IsBush(b)) return false;
                if (b.CollisionBoxes != null && b.CollisionBoxes.Length > 0) return false;
            }
            return ba.GetBlock(pos, BlockLayersAccess.Fluid).Id == 0;
        }

        static bool IsBush(Block b)
        {
            string path = b.Code?.Path;
            return path != null && (path.Contains("bush") || path.Contains("leaves") || path.Contains("branchy"));
        }

        /// <summary>
        /// The clear spot nearest (x, z) within <paramref name="radius"/> blocks: where to stand (the top of the ground's
        /// collision box), or false when there is none in the loaded chunks.
        /// </summary>
        public static bool TryFind(ICoreServerAPI api, int x, int z, int radius, out double fx, out double fy, out double fz)
        {
            fx = fy = fz = 0;
            var ba = api.World.BlockAccessor;
            var pos = new BlockPos(0);
            int maxY = api.WorldManager.MapSizeY - 4;
            double best = double.MaxValue;
            for (int dz = -radius; dz <= radius; dz++)
                for (int dx = -radius; dx <= radius; dx++)
                {
                    double d = Math.Sqrt(dx * dx + dz * dz);
                    if (d > radius || d >= best) continue;
                    int cx = x + dx, cz = z + dz;
                    if (cx < 0 || cz < 0) continue;
                    var mc = api.WorldManager.GetMapChunk(cx >> 5, cz >> 5);
                    if (mc?.WorldGenTerrainHeightMap == null) continue;
                    int th = mc.WorldGenTerrainHeightMap[(cz & 31) * 32 + (cx & 31)];
                    if (th < 1 || ba.GetChunkAtBlockPos(cx, th, cz) == null) continue;
                    // the lowest standing spot from just under the generated ground to a few blocks above it (floors, slabs)
                    for (int ys = Math.Max(1, th - 1); ys <= Math.Min(maxY, th + 6); ys++)
                    {
                        pos.Set(cx, ys, cz);
                        var sup = ba.GetBlock(pos);
                        if (sup.Id == 0 || sup.BlockMaterial == EnumBlockMaterial.Leaves || sup.BlockMaterial == EnumBlockMaterial.Plant || IsBush(sup)) continue;
                        var boxes = sup.CollisionBoxes;
                        if (boxes == null || boxes.Length == 0) continue;
                        float top = 0;
                        foreach (var c in boxes) top = Math.Max(top, c.Y2);
                        if (top > 1.001f || top < 0.1f) continue;
                        if (ba.GetBlock(pos, BlockLayersAccess.Fluid).Id != 0) continue;
                        pos.Y = ys + 1;
                        if (!Free(ba, pos)) continue;
                        pos.Y = ys + 2;
                        if (!Free(ba, pos)) continue;
                        double score = d;
                        for (int yo = ys + 3; yo <= Math.Min(maxY, ys + 10); yo++)
                        {
                            pos.Y = yo;
                            var o = ba.GetBlock(pos);
                            if (o.Id != 0 && (o.BlockMaterial == EnumBlockMaterial.Leaves || IsBush(o))) { score += OverheadPenalty; break; }
                        }
                        if (score < best)
                        {
                            best = score;
                            fx = cx + 0.5; fz = cz + 0.5; fy = ys + top + 0.02;
                        }
                        break;
                    }
                }
            return best < double.MaxValue;
        }
    }
}
