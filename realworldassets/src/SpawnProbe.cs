using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets
{
    /// <summary>
    /// A diagnostic for /rw wildlife: where do the spawner's own tests (GenCreatures.TrySpawnGroupAt / CanSpawnAtPosition / CanSpawnAtConditions) fail for one
    /// species around the player? It draws random columns within a radius, takes the cell at the terrain height map + 1 as worldgen does, and counts the first
    /// test each column fails: the cell block (named), the ground, the climate numbers, the height, the box fit (the spawn collision box against block
    /// collision boxes). Round 7 left black-tailed deer and elk thin at the Alsea and the reptiles at 0 everywhere; this shows which test decides it.
    /// </summary>
    static class SpawnProbe
    {
        const int Samples = 400, Radius = 160;

        public static string Run(ICoreServerAPI api, Vec3d from, string codeStart)
        {
            try { return RunInner(api, from, codeStart); }
            catch (Exception e) { return "spawn probe " + codeStart + ": failed (" + e.Message + ")"; }
        }

        static string RunInner(ICoreServerAPI api, Vec3d from, string codeStart)
        {
            if (from == null) return "";
            EntityProperties type = null;
            foreach (var t in api.World.EntityTypes)
                if (t.Code.Path.StartsWith(codeStart) && t.Server?.SpawnConditions?.Worldgen != null && t.Server.SpawnConditions.Worldgen.TriesPerChunk.avg > 0) { type = t; break; }
            if (type == null) return "spawn probe " + codeStart + ": no type with worldgen tries";
            var sc = type.Server.SpawnConditions.Worldgen;
            var ba = api.World.BlockAccessor;
            var rnd = new Random(12345);
            var fail = new SortedDictionary<string, int>();
            var cells = new Dictionary<string, int>();
            var blockers = new Dictionary<string, int>();
            var lifted = new Dictionary<string, int>();
            var steps = new Dictionary<string, int>();
            int ok = 0, n = 0;
            var box = type.SpawnCollisionBox.OmniNotDownGrowBy(0.1f);
            for (int i = 0; i < Samples; i++)
            {
                int x = (int)from.X + rnd.Next(-Radius, Radius + 1), z = (int)from.Z + rnd.Next(-Radius, Radius + 1);
                if (ba.GetChunkAtBlockPos(x, 100, z) == null) continue;
                n++;
                int y = ba.GetTerrainMapheightAt(new BlockPos(x, 0, z)) + 1;
                var pos = new BlockPos(x, y, z);
                var cell = ba.GetBlock(pos);
                string key = cell.Code?.ToShortString() ?? "?";
                if (!sc.CanSpawnInside(cell)) { Bump(fail, "cell"); Bump(cells, key); continue; }
                var below = pos.DownCopy();
                if (!ba.GetBlock(below).CanCreatureSpawnOn(ba, below, type, sc)) { Bump(fail, "ground (" + (ba.GetBlock(below).Code?.ToShortString() ?? "?") + ")"); continue; }
                var c = ba.GetClimateAt(pos, EnumGetClimateMode.WorldGenValues);
                if (c == null) { Bump(fail, "climate unreadable"); continue; }
                float rel = (float)(pos.Y > api.World.SeaLevel ? 1.0 + (pos.Y - api.World.SeaLevel) / (double)(ba.MapSizeY - api.World.SeaLevel) : pos.Y / (double)api.World.SeaLevel);
                float forest = c.ForestDensity, shrubs = c.ShrubDensity, rain = c.WorldgenRainfall;
                if (rain < sc.MinRain || rain > sc.MaxRain) { Bump(fail, "rain"); continue; }
                if (forest < sc.MinForest || forest > sc.MaxForest) { Bump(fail, "forest"); continue; }
                if (shrubs < sc.MinShrubs || shrubs > sc.MaxShrubs) { Bump(fail, "shrubs"); continue; }
                if (Math.Max(forest, shrubs) < sc.MinForestOrShrubs) { Bump(fail, "forest-or-shrubs"); continue; }
                if (rel < sc.MinY || rel > sc.MaxY) { Bump(fail, "height"); continue; }
                // a cell with a collision box (a terrain slab, snow) lifts the animal onto it, as the runtime spawner does and the slab patch does in world gen
                var cellBoxes = cell.GetCollisionBoxes(ba, pos);
                double lift = cellBoxes != null && cellBoxes.Length > 0 ? cellBoxes[0].MaxY % 1f : 0;
                if (lift > 0) Bump(lifted, key);
                string blocker = Colliding(api, ba, box, pos, lift);
                if (blocker != null)
                {
                    // the spawner lifts the animal in quarter blocks, up to one block, to the first height where the box fits (TerrainSlabs.TryLift)
                    var at = new Vec3d(pos.X + 0.5, pos.Y + 0.005 + lift, pos.Z + 0.5);
                    if (RealWorld.Blocks.TerrainSlabs.TryLift(at, () => Colliding(api, ba, box, pos, at.Y - pos.Y - 0.005) != null)) { Bump(steps, ((at.Y - pos.Y - 0.005 - lift) * 4).ToString("0") + "/4"); blocker = null; }
                }
                if (blocker != null) { Bump(fail, "box does not fit"); Bump(blockers, blocker); continue; }
                ok++;
            }
            string Top(Dictionary<string, int> d) => string.Join(", ", d.OrderByDescending(k => k.Value).Take(4).Select(k => k.Key + " " + k.Value));
            return $"spawn probe {type.Code.Path}: {ok} of {n} columns pass every test ({(n > 0 ? 100.0 * ok / n : 0):0}%); failing first at: " + string.Join(", ", fail.Select(k => k.Key + " " + k.Value)) +
                   (cells.Count > 0 ? "; cell blocks: " + Top(cells) : "") + (blockers.Count > 0 ? "; blocking the box: " + Top(blockers) : "") +
                   (steps.Count > 0 ? "; slope lift (quarter blocks): " + Top(steps) : "") + (lifted.Count > 0 ? "; standing on a slab or layer in " + lifted.Values.Sum() + " columns (" + Top(lifted) + ")" : "");
        }

        static void Bump(IDictionary<string, int> d, string k) { d.TryGetValue(k, out int v); d[k] = v + 1; }

        /// <summary>GenCreatures.IsColliding: the first block whose collision box meets the entity's, or null.</summary>
        static string Colliding(ICoreServerAPI api, IBlockAccessor ba, Cuboidf boxRel, BlockPos at, double lift)
        {
            double px = at.X + 0.5, py = at.Y + 0.005 + lift, pz = at.Z + 0.5;
            var box = boxRel.ToDouble().Translate(px, py, pz);
            var p = new BlockPos(0);
            var o = new Vec3d();
            for (int j = (int)(boxRel.Y1 + py); j <= (int)Math.Ceiling(boxRel.Y2 + py); j++)
                for (int i = (int)(boxRel.X1 + px); i <= (int)Math.Ceiling(boxRel.X2 + px); i++)
                    for (int k = (int)(boxRel.Z1 + pz); k <= (int)Math.Ceiling(boxRel.Z2 + pz); k++)
                    {
                        p.Set(i, j, k);
                        var b = ba.GetBlock(p);
                        var boxes = b.GetCollisionBoxes(ba, p);
                        if (boxes == null) continue;
                        o.Set(i, j, k);
                        foreach (var cb in boxes) if (cb != null && box.Intersects(cb, o)) return b.Code?.ToShortString() ?? "?";
                    }
            return null;
        }
    }
}
