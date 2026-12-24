using System;
using System.Collections.Generic;
using RealWorldAssets.Birds.Species;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.World
{
    public struct Perch
    {
        public Vec3d Pos;        // where the bird's feet go
        public PerchKind Kind;
        public float FaceYaw;    // trunk perches: the yaw that faces the trunk; NaN = free
        public double Height;    // above the terrain surface

        public bool Valid => Pos != null && Kind != PerchKind.None;
    }

    /// <summary>
    /// Finds places to perch, forage or swim around a point. Samples random columns (the rain map gives the top block), then
    /// walks each column down looking for ledges (a block with room above) of the kinds the species likes.
    /// </summary>
    public class PerchFinder
    {
        readonly IWorldAccessor world;
        readonly Random rand;
        /// <summary>Spots taken by a bird (block index -> entity id, expiry ms), so two birds don't sit in one place.</summary>
        readonly Dictionary<long, (long id, long until)> claims = new Dictionary<long, (long, long)>();

        public PerchFinder(IWorldAccessor world)
        {
            this.world = world;
            rand = new Random(world.Seed ^ 0x5eed);
        }

        static long Key(int x, int y, int z) => ((long)(x & 0x3FFFFFF) << 38) | ((long)(z & 0x3FFFFFF) << 12) | (long)(y & 0xFFF);

        public bool IsClaimed(Vec3d p, long byOther)
        {
            long k = Key((int)Math.Floor(p.X), (int)Math.Floor(p.Y - 0.1), (int)Math.Floor(p.Z));
            if (!claims.TryGetValue(k, out var c)) return false;
            if (c.until < world.ElapsedMilliseconds) { claims.Remove(k); return false; }
            return c.id != byOther;
        }

        public void Claim(Vec3d p, long entityId, double seconds)
        {
            long k = Key((int)Math.Floor(p.X), (int)Math.Floor(p.Y - 0.1), (int)Math.Floor(p.Z));
            claims[k] = (entityId, world.ElapsedMilliseconds + (long)(seconds * 1000));
            if (claims.Count > 4096) Prune();
        }

        void Prune()
        {
            long now = world.ElapsedMilliseconds;
            var dead = new List<long>();
            foreach (var kv in claims) if (kv.Value.until < now) dead.Add(kv.Key);
            foreach (var k in dead) claims.Remove(k);
        }

        bool Loaded(int x, int z) => world.BlockAccessor.GetMapChunkAtBlockPos(new BlockPos(x, 1, z)) != null;

        /// <summary>
        /// Best perch of the allowed kinds within [minR, maxR] of center. awayFrom (optional) biases away from a threat.
        /// </summary>
        public Perch Find(Vec3d center, double minR, double maxR, SpeciesDef sp, PerchKind[] kinds, long entityId,
                          int samples = 28, Vec3d awayFrom = null, double maxAbove = 200)
        {
            IBlockAccessor ba = world.BlockAccessor;
            Perch best = default;
            double bestScore = 0;
            for (int i = 0; i < samples; i++)
            {
                double ang = rand.NextDouble() * Math.PI * 2;
                if (awayFrom != null)
                {
                    double away = Math.Atan2(center.X - awayFrom.X, center.Z - awayFrom.Z);
                    ang = away + (rand.NextDouble() - 0.5) * Math.PI * 0.9;   // within ±80° of straight away
                }
                double r = minR + Math.Sqrt(rand.NextDouble()) * (maxR - minR);
                int x = (int)Math.Floor(center.X + Math.Sin(ang) * r);
                int z = (int)Math.Floor(center.Z + Math.Cos(ang) * r);
                if (!Loaded(x, z)) continue;
                ScanColumn(ba, x, z, center.Y + maxAbove, sp, kinds, entityId, ref best, ref bestScore);
            }
            return best;
        }

        void ScanColumn(IBlockAccessor ba, int x, int z, double maxY, SpeciesDef sp, PerchKind[] kinds, long entityId,
                        ref Perch best, ref double bestScore)
        {
            int top = ba.GetRainMapHeightAt(x, z);
            if (top <= 0) return;
            int ground = ba.GetTerrainMapheightAt(new BlockPos(x, top, z));
            if (ground <= 0 || ground > top) ground = top;
            if (top > maxY) top = (int)maxY;
            double[] hpref = sp.Perch.Height ?? new double[] { 0, 20 };

            // a bird that neither swims nor wades has nothing to do with the water, or the bed under it
            bool dry = !Allowed(kinds, PerchKind.Water) && !Allowed(kinds, PerchKind.Shallows);
            int bottom = Math.Max(1, ground - 2);
            for (int y = top; y >= bottom; y--)
            {
                // room above for the bird?
                if (Terrain.Blocks(ba, x, y + 1, z)) continue;

                PerchKind kind;
                double surfaceY;
                if (Terrain.IsAnyLiquid(ba, x, y, z))
                {
                    if (dry) break;
                    if (Terrain.IsAnyLiquid(ba, x, y + 1, z)) continue;
                    // (never the bed under it: a bird that can neither stand nor swim here looks elsewhere)
                    // water surface; shallow if solid ground right below
                    bool shallow = !Terrain.IsAnyLiquid(ba, x, y - 1, z) && Terrain.Blocks(ba, x, y - 1, z);
                    if (shallow && sp.StandsInWater && Allowed(kinds, PerchKind.Shallows)) kind = PerchKind.Shallows;
                    else if (Allowed(kinds, PerchKind.Water)) kind = PerchKind.Water;
                    else break;
                    surfaceY = kind == PerchKind.Shallows ? Terrain.TopOf(ba, x, y - 1, z) : y + 0.88;
                    if (double.IsNaN(surfaceY)) surfaceY = y;
                }
                else
                {
                    Block b = ba.GetBlockRaw(x, y, z, BlockLayersAccess.Solid);
                    kind = Terrain.KindOf(b);
                    if (kind == PerchKind.None) continue;
                    surfaceY = Terrain.TopOf(ba, x, y, z);
                    if (double.IsNaN(surfaceY))
                    {
                        if (kind != PerchKind.Reed) continue;
                        surfaceY = y + 0.8;   // reeds have no collision: sit on the plant top
                    }
                    double hAbove = y - ground;
                    if ((kind == PerchKind.Canopy || kind == PerchKind.Branch) && hAbove <= 2.5) kind = PerchKind.Shrub;
                    if (kind == PerchKind.Ground && y < ground - 0.5) continue;
                }
                if (!Allowed(kinds, kind)) continue;

                double h = surfaceY - ground;
                var p = new Vec3d(x + 0.25 + rand.NextDouble() * 0.5, surfaceY, z + 0.25 + rand.NextDouble() * 0.5);
                if (IsClaimed(p, entityId)) continue;

                bool low = kind == PerchKind.Ground || kind == PerchKind.Water || kind == PerchKind.Shallows;
                // a small wader keeps to the water's edge (a duck, which likes the water better than the shallows, floats)
                var liking = kind == PerchKind.Ground && !sp.StandsInWater && KindScore(kinds, PerchKind.Shallows) > KindScore(kinds, PerchKind.Water)
                             && AtWatersEdge(ba, x, y, z) ? PerchKind.Shallows : kind;
                double score = KindScore(kinds, liking) * (low ? 1 : HeightFit(h, hpref, sp.Perch.Exposed)) * (0.6 + 0.4 * rand.NextDouble());
                if (liking != kind) score *= 2;
                if (score > bestScore)
                {
                    bestScore = score;
                    best = new Perch { Pos = p, Kind = kind, FaceYaw = float.NaN, Height = h };
                }
                // ground/water: nothing interesting below
                if (kind == PerchKind.Ground || kind == PerchKind.Water || kind == PerchKind.Shallows) break;
            }

            if (Allowed(kinds, PerchKind.Trunk)) ScanTrunk(ba, x, z, ground, top, hpref, kinds, entityId, ref best, ref bestScore);
        }

        void ScanTrunk(IBlockAccessor ba, int x, int z, int ground, int top, double[] hpref, PerchKind[] kinds, long entityId,
                       ref Perch best, ref double bestScore)
        {
            // walk up a log column; perch on a side face that has air next to it
            for (int y = ground + 1; y <= Math.Min(top, ground + 14); y++)
            {
                Block b = ba.GetBlockRaw(x, y, z, BlockLayersAccess.Solid);
                if (b == null || b.BlockMaterial != EnumBlockMaterial.Wood || !(b.Code?.Path ?? "").Contains("log")) continue;
                int dir = rand.Next(4);
                for (int k = 0; k < 4; k++)
                {
                    int d = (dir + k) & 3;
                    int dx = d == 0 ? 1 : d == 1 ? -1 : 0, dz = d == 2 ? 1 : d == 3 ? -1 : 0;
                    if (Terrain.Blocks(ba, x + dx, y, z + dz)) continue;
                    double h = y - ground;
                    // the bird clings 0.1 off the face, facing the trunk (yaw toward -dx,-dz)
                    var p = new Vec3d(x + 0.5 + dx * 0.62, y + 0.3, z + 0.5 + dz * 0.62);
                    if (IsClaimed(p, entityId)) continue;
                    double score = KindScore(kinds, PerchKind.Trunk) * HeightFit(h, hpref, false) * (0.6 + 0.4 * rand.NextDouble());
                    if (score > bestScore)
                    {
                        bestScore = score;
                        best = new Perch { Pos = p, Kind = PerchKind.Trunk, FaceYaw = (float)Math.Atan2(-dx, -dz), Height = h };
                    }
                    break;
                }
            }
        }

        /// <summary>Water beside this ground, at its height or one block lower.</summary>
        static bool AtWatersEdge(IBlockAccessor ba, int x, int y, int z)
        {
            for (int d = 0; d < 4; d++)
            {
                int nx = x + (d == 0 ? 1 : d == 1 ? -1 : 0), nz = z + (d == 2 ? 1 : d == 3 ? -1 : 0);
                if (Terrain.IsWater(ba, nx, y, nz) || Terrain.IsWater(ba, nx, y - 1, nz) && !Terrain.Blocks(ba, nx, y, nz)) return true;
            }
            return false;
        }

        static bool Allowed(PerchKind[] kinds, PerchKind k)
        {
            foreach (var x in kinds) if (x == k) return true;
            // a snag/fence/rock is acceptable to anything that perches on canopy or branches when nothing else is around
            return false;
        }

        static double KindScore(PerchKind[] kinds, PerchKind k)
        {
            for (int i = 0; i < kinds.Length; i++) if (kinds[i] == k) return 1.0 - 0.12 * i;
            return 0;
        }

        static double HeightFit(double h, double[] pref, bool exposed)
        {
            double lo = pref[0], hi = pref.Length > 1 ? pref[1] : pref[0] + 10;
            double fit;
            if (h < lo) fit = Math.Max(0.05, 1 - (lo - h) / Math.Max(2, lo));
            else if (h > hi) fit = Math.Max(0.05, 1 - (h - hi) / Math.Max(4, hi));
            else fit = 1;
            if (exposed) fit *= 0.5 + 0.5 * Math.Clamp(h / Math.Max(1, hi), 0, 1.5);
            return fit;
        }
    }
}
