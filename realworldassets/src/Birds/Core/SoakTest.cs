using System;
using System.Collections.Generic;
using System.Linq;
using RealWorldAssets.Birds.Brain;
using RealWorldAssets.Birds.Entities;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Birds.Core
{
    /// <summary>
    /// Headless behaviour test, only when the environment variable BIRDS_SOAK is set (seconds, e.g. 60): at GameReady it
    /// loads the land around the world spawn, places every species there perched and in flight (soaring for soarers),
    /// keeps them active without a player, and after the time logs what each bird did ("Birds: soak OK" when all is well).
    /// Real World worlds only, like the birds themselves.
    /// </summary>
    public class SoakTest
    {
        class Track
        {
            public EntityBird Bird; public string Label; public Vec3d Start; public double Path; public Vec3d Last;
            public HashSet<BirdState> States = new HashSet<BirdState>(); public int Changes; public BirdState Prev;
            public int Inside;   // samples spent inside a solid collision box
            public int Leaf;     // samples inside foliage
            public bool Bad;     // NaN position or fell out of the world
        }

        readonly ICoreServerAPI sapi;
        readonly double seconds;
        readonly List<Track> tracks = new List<Track>();
        double clock;
        long listener;

        public static void MaybeStart(ICoreServerAPI sapi)
        {
            var v = Environment.GetEnvironmentVariable("BIRDS_SOAK");
            if (string.IsNullOrEmpty(v) || !double.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out double s) || s <= 0) return;
            sapi.Event.RegisterCallback(_ => new SoakTest(sapi, s).Begin(), 3000);
        }

        SoakTest(ICoreServerAPI sapi, double seconds) { this.sapi = sapi; this.seconds = seconds; }

        /// <summary>The soak's test woodland (trees, pond, fence, reeds) around c, for /rw birds arena. Returns the pond centre.</summary>
        internal static Vec3d Arena(ICoreServerAPI sapi, Vec3d c)
        {
            c = c.Clone();
            c.Y = sapi.World.BlockAccessor.GetRainMapHeightAt((int)c.X, (int)c.Z) + 1;
            return new SoakTest(sapi, 0).BuildArena(c);
        }

        void Begin()
        {
            Vec3d sp;
            try { sp = sapi.World.DefaultSpawnPosition.XYZ; }
            catch (NullReferenceException) { sp = new Vec3d(sapi.WorldManager.MapSizeX / 2.0, 0, sapi.WorldManager.MapSizeZ / 2.0); }
            int cs = GlobalConstants.ChunkSize;
            int cx = (int)sp.X / cs, cz = (int)sp.Z / cs, r = 3, pending = (2 * r + 1) * (2 * r + 1);
            sapi.Logger.Notification("Birds: soak starting at {0} for {1}s", sp.AsBlockPos, seconds);
            for (int x = cx - r; x <= cx + r; x++)
                for (int z = cz - r; z <= cz + r; z++)
                    sapi.WorldManager.LoadChunkColumnPriority(x, z, new ChunkLoadOptions
                    {
                        KeepLoaded = true,
                        OnLoaded = () => { if (--pending == 0) sapi.Event.EnqueueMainThreadTask(() => Spawn(sp), "birds-soak"); }
                    });
        }

        void Spawn(Vec3d center)
        {
            var ba = sapi.World.BlockAccessor;
            center.Y = ba.GetRainMapHeightAt((int)center.X, (int)center.Z) + 1;
            var pond = BuildArena(center);
            Census(center);
            var pop = BirdsMod.Population;
            int i = 0;
            foreach (var sp in BirdsMod.Species.All)
            {
                // each species gets its own patch so they don't fight over perches
                double a = i++ * 2.399963, d = 8 + 2 * i;
                var spot = sp.Ground.Swims || sp.Ground.Wades ? pond.Clone() : center.AddCopy(Math.Sin(a) * d, 0, Math.Cos(a) * d);
                spot.Y = ba.GetRainMapHeightAt((int)spot.X, (int)spot.Z) + 1;
                var h = Habitat.Sample(sapi.World, spot);
                foreach (var mode in new[] { "perch", sp.Flight.Style == "soar" ? "soar" : "fly" })
                {
                    var before = pop.Live.ToHashSet();
                    int made = pop.SpawnGroup(sp, spot, h, 2, mode);
                    if (made == 0 && mode == "perch")
                    {
                        var kinds = sp.Perch.Kinds.Select(Terrain.ParseKind).ToArray();
                        var probe = BirdsMod.Perches.Find(spot, 0, 24, sp, kinds, 0, 40);
                        sapi.Logger.Notification("Birds: soak {0}: no perch near {1} (kinds {2}); probe 24 m: {3} {4}", sp.Id, spot.AsBlockPos,
                            string.Join("/", kinds), probe.Kind, probe.Pos?.AsBlockPos);
                        if (!probe.Valid) Census(spot, 24, 2);
                        made = pop.SpawnGroup(sp, spot, h, 2, "fly");
                    }
                    foreach (var b in pop.Live.Where(b => !before.Contains(b)))
                    {
                        b.AlwaysActive = true;
                        b.State = EnumEntityState.Active;
                        tracks.Add(new Track { Bird = b, Label = sp.Id + "/" + mode, Start = b.Pos.XYZ, Last = b.Pos.XYZ });
                    }
                    if (made == 0) sapi.Logger.Warning("Birds: soak could not place {0} ({1})", sp.Id, mode);
                }
            }
            sapi.Logger.Notification("Birds: soak placed {0} birds", tracks.Count);
            listener = sapi.Event.RegisterGameTickListener(Sample, 250);
        }

        Block FindBlock(System.Func<string, bool> match)
        {
            foreach (var b in sapi.World.Blocks)
                if (b?.Code != null && b.Code.Domain == "game" && match(b.Code.Path)) return b;
            return null;
        }

        /// <summary>
        /// Turns the test site into open woodland so every kind of perch exists: trees (log trunk + leaf crown) every ~7 m,
        /// a pond with shallows, a fence line, reeds. Scratch world only. Returns the pond centre.
        /// </summary>
        internal Vec3d BuildArena(Vec3d c)
        {
            var ba = sapi.World.BlockAccessor;
            var log = FindBlock(p => p.StartsWith("log-grown-oak-ud")) ?? FindBlock(p => p.StartsWith("log-grown-") && p.EndsWith("-ud"));
            var leaves = FindBlock(p => p.StartsWith("leaves-grown") && p.Contains("oak")) ?? FindBlock(p => p.StartsWith("leaves-grown"));
            var water = FindBlock(p => p == "water-still-7");
            var fence = FindBlock(p => p.StartsWith("woodenfence-oak")) ?? FindBlock(p => p.Contains("fence") && !p.Contains("gate"));
            var soil = FindBlock(p => p.StartsWith("soil-medium-normal")) ?? FindBlock(p => p.StartsWith("soil-"));
            var reed = FindBlock(p => p.StartsWith("tallplant-coopersreed")) ?? FindBlock(p => p.StartsWith("tallplant-"));
            sapi.Logger.Notification("Birds: soak arena blocks log={0} leaves={1} water={2} fence={3} soil={4} reed={5}", log?.Code, leaves?.Code, water?.Code, fence?.Code, soil?.Code, reed?.Code);
            var rnd = new Random(1234);
            int cx = (int)c.X, cz = (int)c.Z;
            int Top(int x, int z) => ba.GetRainMapHeightAt(x, z);
            void Set(Block b, int x, int y, int z)
            {
                if (b == null) return;
                ba.SetBlock(b.BlockId, new BlockPos(x, y, z, 0));
                // SetBlock does not move the rain map; the perch finder reads it
                var mc = ba.GetMapChunkAtBlockPos(new BlockPos(x, y, z, 0));
                int cs = GlobalConstants.ChunkSize, i = GameMath.Mod(z, cs) * cs + GameMath.Mod(x, cs);
                if (mc != null && b.Id != 0 && y > mc.RainHeightMap[i]) mc.RainHeightMap[i] = (ushort)y;
            }

            // pond 12 x 9 at +22,+0: two deep in the middle, shallows round the edge, reeds on one side
            int px = cx + 22, pz = cz, py = Top(px, pz);
            for (int dx = -6; dx < 6; dx++)
                for (int dz = -4; dz < 5; dz++)
                {
                    int x = px + dx, z = pz + dz;
                    bool edge = dx == -6 || dx == 5 || dz == -4 || dz == 4;
                    for (int y = py + 3; y > py; y--) Set(sapi.World.GetBlock(0), x, y, z);
                    Set(soil, x, py - (edge ? 1 : 2), z);
                    Set(sapi.World.GetBlock(0), x, py, z);
                    if (!edge) Set(sapi.World.GetBlock(0), x, py - 1, z);
                    if (water != null)
                    {
                        ba.SetBlock(water.BlockId, new BlockPos(x, py, z, 0), BlockLayersAccess.Fluid);
                        if (!edge) ba.SetBlock(water.BlockId, new BlockPos(x, py - 1, z, 0), BlockLayersAccess.Fluid);
                    }
                }
            for (int dz = -4; dz < 5; dz++) Set(reed, px + 6, py + 1, pz + dz);

            // fence line west of the centre
            for (int dz = -10; dz <= 10; dz++) { int x = cx - 14, z = cz + dz; Set(fence, x, Top(x, z) + 1, z); }

            // trees
            int trees = 0;
            for (int gx = -42; gx <= 42; gx += 7)
                for (int gz = -42; gz <= 42; gz += 7)
                {
                    if (rnd.NextDouble() < 0.35) continue;
                    int x = cx + gx + rnd.Next(-2, 3), z = cz + gz + rnd.Next(-2, 3);
                    if (Math.Abs(x - px) < 10 && Math.Abs(z - pz) < 8) continue;
                    if (Math.Abs(x - (cx - 14)) < 3) continue;
                    int y0 = Top(x, z) + 1, hgt = 4 + rnd.Next(5);
                    bool small = rnd.NextDouble() < 0.25;   // bushes
                    if (small) hgt = 0;
                    for (int y = y0; y < y0 + hgt; y++) Set(log, x, y, z);
                    int r = small ? 1 : 2, crownY = y0 + hgt - 1;
                    for (int dx = -r; dx <= r; dx++)
                        for (int dz = -r; dz <= r; dz++)
                            for (int dy = 0; dy <= (small ? 1 : 2); dy++)
                            {
                                if (dx * dx + dz * dz + dy * dy > r * r + 1) continue;
                                int bx = x + dx, by = crownY + dy, bz = z + dz;
                                if (ba.GetBlock(new BlockPos(bx, by, bz, 0)).Id == 0) Set(leaves, bx, by, bz);
                            }
                    trees++;
                }
            sapi.Logger.Notification("Birds: soak arena: {0} trees/bushes, pond at {1},{2},{3}", trees, px, py, pz);
            return new Vec3d(px + 0.5, py + 1, pz + 0.5);
        }

        /// <summary>What the land around the test site is made of (top perchable block of 900 columns within 45 m).</summary>
        void Census(Vec3d c, int R = 45, int step = 3)
        {
            var ba = sapi.World.BlockAccessor;
            var kinds = new Dictionary<string, int>();
            var codes = new Dictionary<string, int>();
            for (int dx = -R; dx < R; dx += step)
                for (int dz = -R; dz < R; dz += step)
                {
                    int x = (int)c.X + dx, z = (int)c.Z + dz, top = ba.GetRainMapHeightAt(x, z);
                    string k = "none", code = "?";
                    for (int y = top; y > top - 4; y--)
                    {
                        var b = ba.GetBlockRaw(x, y, z, BlockLayersAccess.Solid);
                        if (Terrain.IsAnyLiquid(ba, x, y, z)) { k = "water"; code = "water"; break; }
                        var kk = Terrain.KindOf(b);
                        if (kk == PerchKind.None) continue;
                        k = Terrain.KindName(kk); code = b.Code?.ToShortString() ?? "?";
                        break;
                    }
                    kinds[k] = kinds.GetValueOrDefault(k) + 1;
                    codes[code] = codes.GetValueOrDefault(code) + 1;
                }
            sapi.Logger.Notification("Birds: soak site kinds: {0}", string.Join(", ", kinds.OrderByDescending(kv => kv.Value).Select(kv => kv.Key + "=" + kv.Value)));
            sapi.Logger.Notification("Birds: soak site blocks: {0}", string.Join(", ", codes.OrderByDescending(kv => kv.Value).Take(12).Select(kv => kv.Key + "=" + kv.Value)));
        }

        void Sample(float dt)
        {
            clock += dt;
            var ba = sapi.World.BlockAccessor;
            foreach (var t in tracks)
            {
                var b = t.Bird;
                if (b.Brain == null || !b.Alive) continue;
                var p = b.Pos.XYZ;
                if (double.IsNaN(p.X + p.Y + p.Z) || p.Y < 0) { t.Bad = true; continue; }
                t.Path += p.DistanceTo(t.Last); t.Last = p;
                var s = b.Brain.State;
                t.States.Add(s);
                if (s != t.Prev) { t.Changes++; t.Prev = s; }
                // a bird should never sit inside a solid block (sample a little above its feet)
                if (Terrain.InsideCollision(ba, p.X, p.Y + 0.1, p.Z))
                {
                    // slipping through foliage is fine (birds do); being inside rock, soil or wood is not
                    var blk = ba.GetBlockRaw((int)Math.Floor(p.X), (int)Math.Floor(p.Y + 0.1), (int)Math.Floor(p.Z), BlockLayersAccess.Solid);
                    if (blk?.BlockMaterial == EnumBlockMaterial.Leaves) { t.Leaf++; continue; }
                    if (t.Inside++ == 0)
                        sapi.Logger.Notification("Birds: soak {0} inside {1} at {2:0.00},{3:0.00},{4:0.00}: {5}", t.Label, blk?.Code, p.X, p.Y, p.Z, b.Brain.DebugState());
                }
            }
            if (clock < seconds) return;
            sapi.Event.UnregisterGameTickListener(listener);
            Report();
        }

        void Report()
        {
            int bad = 0;
            foreach (var t in tracks)
            {
                var b = t.Bird;
                string end = b.Brain?.Gone == true ? "gone" : !b.Alive ? "dead" : b.Brain?.DebugState();
                bool problem = t.Bad || t.Inside > 8;
                if (problem) bad++;
                sapi.Logger.Notification("Birds: soak {0,-32} path={1,6:0.0}m net={2,5:0.0}m changes={3,3} states=[{4}] inside={5} leaf={8}{6} | {7}",
                    t.Label, t.Path, t.Last.DistanceTo(t.Start), t.Changes, string.Join(",", t.States), t.Inside, problem ? " PROBLEM" : "", end, t.Leaf);
            }
            int idle = tracks.Count(t => t.Changes <= 1 && t.Path < 0.5);
            if (tracks.Count > 0 && bad == 0)
                sapi.Logger.Notification("Birds: soak OK ({0} birds, {1} never moved)", tracks.Count, idle);
            else
                sapi.Logger.Error("Birds: soak FAILED ({0} birds, {1} with problems)", tracks.Count, bad);
        }
    }
}
