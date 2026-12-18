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
        const double MaxWaitS = 30, MaxReviveS = 180, MaxArriveS = 8, OverheadPenalty = 6, MovedAway = 4;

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

        /// <summary>
        /// A player who joins or respawns: moved to the nearest clear spot round where they are only when they cannot be there,
        /// inside a solid block, leaves or a bush (and, at the world's spawn, in water). Anyone else is left alone, whether in a
        /// cellar, a mine, an upper floor, on a slab or a bed, or swimming: a base at their spawn point is where they want to be.
        /// A respawn is told before the player is moved (the engine loads the chunks, moves them, then revives them), so this waits
        /// until they are alive.
        /// </summary>
        public static void Rescue(ICoreServerAPI api, IServerPlayer plr)
        {
            if (plr?.Entity == null) return;
            double waited = 0;
            long id = 0;
            bool Step()
            {
                var e = plr.Entity;
                if (e == null || plr.ConnectionState == EnumClientState.Offline) return true;
                if (!e.Alive) return waited > MaxReviveS;
                var cur = e.Pos;
                int x = (int)Math.Floor(cur.X), y = (int)Math.Floor(cur.Y), z = (int)Math.Floor(cur.Z);
                var ba = api.World.BlockAccessor;
                if (!Ready(api, x, z) || ba.GetChunkAtBlockPos(new BlockPos(x, y, z)) == null) return waited > MaxReviveS;
                if (e.MountedOn != null) return true;   // in a bed, a boat, on a horse
                var sp = api.World.DefaultSpawnPosition;
                bool atWorldSpawn = sp != null && Math.Abs(cur.X - sp.X) < 3 && Math.Abs(cur.Z - sp.Z) < 3;
                bool wet = atWorldSpawn && ba.GetBlock(new BlockPos(x, y, z), BlockLayersAccess.Fluid).Id != 0;
                if (!wet && !BodyBlocked(ba, cur.X, cur.Y, cur.Z)) return true;
                // the nearest spot at their own height first; at the world's spawn, on the ground there
                bool found = TryFind(api, x, z, Radius, out double fx, out double fy, out double fz, cur.Y);
                if (!found && atWorldSpawn) found = TryFind(api, x, z, Radius, out fx, out fy, out fz);
                if (!found)
                {
                    api.Logger.Notification("Real World: arrival: {0} is {1} at {2}, {3}, {4}, with no clear spot within {5} blocks: left alone", plr.PlayerName, wet ? "in water" : "stuck", x, y, z, Radius);
                    return true;
                }
                api.Logger.Notification("Real World: arrival: {0} was {1} at {2:0.0}, {3:0.0}, {4:0.0}: moved to the clear spot {5:0.0}, {6:0.0}, {7:0.0}", plr.PlayerName, wet ? "in water" : "stuck", cur.X, cur.Y, cur.Z, fx, fy, fz);
                e.TeleportToDouble(fx, fy, fz);
                return true;
            }
            if (Step()) return;
            id = api.Event.RegisterGameTickListener(dt =>
            {
                waited += dt;
                if (Step()) api.Event.UnregisterGameTickListener(id);
            }, 250);
        }

        /// <summary>Whether a player standing at a point is inside something: leaves or a bush at feet or head (they cannot see), or
        /// a block's collision box through the middle of the body. What they stand on or beside (a slab, a bed, a ladder, a chest
        /// against the wall) does not count.</summary>
        static bool BodyBlocked(IBlockAccessor ba, double px, double py, double pz)
        {
            int x = (int)Math.Floor(px), z = (int)Math.Floor(pz);
            int y0 = (int)Math.Floor(py + BodyLow), y1 = (int)Math.Floor(py + BodyHigh);
            var pos = new BlockPos(0);
            for (int y = y0; y <= y1; y++)
            {
                pos.Set(x, y, z);
                var b = ba.GetBlock(pos);
                if (b.Id == 0) continue;
                if (b.BlockMaterial == EnumBlockMaterial.Leaves || IsBush(b)) return true;
                if (Overlaps(b.GetCollisionBoxes(ba, pos), px - x, py - y, pz - z)) return true;
            }
            return false;
        }

        /// <summary>The part of the body that must be free: above what a step or a soft floor covers, up to the eyes; the middle only.</summary>
        const double BodyLow = 0.15, BodyHigh = 1.6, BodyHalf = 0.12;

        /// <summary>Whether any of a block's collision boxes reaches into the body of a player standing at (x, y, z) relative to the block.</summary>
        public static bool Overlaps(Cuboidf[] boxes, double x, double y, double z)
        {
            if (boxes == null) return false;
            foreach (var c in boxes)
                if (c != null && c.X2 > x - BodyHalf && c.X1 < x + BodyHalf && c.Z2 > z - BodyHalf && c.Z1 < z + BodyHalf && c.Y2 > y + BodyLow && c.Y1 < y + BodyHigh)
                    return true;
            return false;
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
        /// collision box), or false when there is none in the loaded chunks. With <paramref name="nearY"/>, the spot nearest that
        /// height (within <see cref="NearHeight"/> blocks of it: a cellar, a cave, an upper floor); without, on the generated ground.
        /// </summary>
        public static bool TryFind(ICoreServerAPI api, int x, int z, int radius, out double fx, out double fy, out double fz, double? nearY = null)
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
                    if (nearY is double ny)
                    {
                        int y0 = (int)Math.Floor(ny) - 1;
                        for (int ys = Math.Max(1, y0 - NearHeight); ys <= Math.Min(maxY, y0 + NearHeight); ys++)
                        {
                            if (!StandOn(ba, pos, cx, ys, cz, out float top)) continue;
                            double dy = ys + top - ny, score = Math.Sqrt(d * d + dy * dy);
                            if (score >= best) continue;
                            best = score;
                            fx = cx + 0.5; fz = cz + 0.5; fy = ys + top + 0.02;
                        }
                        continue;
                    }
                    // the lowest standing spot from just under the generated ground to a few blocks above it (floors, slabs)
                    for (int ys = Math.Max(1, th - 1); ys <= Math.Min(maxY, th + 6); ys++)
                    {
                        if (!StandOn(ba, pos, cx, ys, cz, out float top)) continue;
                        double score = d;
                        for (int yo = ys + 3; yo <= Math.Min(maxY, ys + 10); yo++)
                        {
                            pos.Set(cx, yo, cz);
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

        /// <summary>How far above and below a player's own height a clear spot is looked for.</summary>
        const int NearHeight = 8;

        /// <summary>Whether a player can stand on the block at (x, y, z): solid to walk on, with the two cells above it free.</summary>
        static bool StandOn(IBlockAccessor ba, BlockPos pos, int x, int y, int z, out float top)
        {
            top = 0;
            pos.Set(x, y, z);
            var sup = ba.GetBlock(pos);
            if (sup.Id == 0 || sup.BlockMaterial == EnumBlockMaterial.Leaves || sup.BlockMaterial == EnumBlockMaterial.Plant || IsBush(sup)) return false;
            var boxes = sup.CollisionBoxes;
            if (boxes == null || boxes.Length == 0) return false;
            foreach (var c in boxes) top = Math.Max(top, c.Y2);
            if (top > 1.001f || top < 0.1f) return false;
            if (ba.GetBlock(pos, BlockLayersAccess.Fluid).Id != 0) return false;
            pos.Y = y + 1;
            if (!Free(ba, pos)) return false;
            pos.Y = y + 2;
            return Free(ba, pos);
        }
    }
}
